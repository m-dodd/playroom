"""Saltwind's rules, one test per rule. Positions are built by hand on the round island."""

from __future__ import annotations

import random
from dataclasses import replace

import pytest

from playroom.games.saltwind.board import (
    CLAY,
    FISH,
    GRAIN,
    LAGOON,
    STONE,
    TIMBER,
    build_board,
    deal_island,
    island_shape,
)
from playroom.games.saltwind.definition import GAME
from playroom.games.saltwind.players import SKILLS, STYLES, IslandPlayer
from playroom.games.saltwind.rules import (
    ANSWER,
    CAPTAIN,
    DISCARD,
    MAIN,
    PARTNER,
    ROLL,
    SETUP_TRAIL,
    SETUP_VILLAGE,
    STORM,
    TREASURE,
    apply,
    board,
    is_legal,
    legal_moves,
    longest_trail,
    move_storm,
    new_game,
    one_of,
    play,
    points,
    roll,
    setup_order,
    trade_rate,
    trail_spots,
    village_spots,
)


def fresh(players: int = 4) -> object:
    return new_game(players, first_player=0, shape="round", seed=7)


def main_phase(state, hands=None):
    """Skip setup: the current player (0) has rolled and may build."""
    state = replace(state, phase=MAIN, rolled=True, setup_step=2 * state.players, current=0, to_move=0)
    return replace(state, hands=hands) if hands is not None else state


def with_buildings(state, **placed):
    """owner=[(vertex, player)], town=[vertex], trail=[(edge, player)]."""
    owner, town, trail = list(state.owner), list(state.town), list(state.trail)
    for vertex, player in placed.get("owner", []):
        owner[vertex] = player
    for vertex in placed.get("town", []):
        town[vertex] = True
    for edge, player in placed.get("trail", []):
        trail[edge] = player
    return replace(state, owner=tuple(owner), town=tuple(town), trail=tuple(trail))


def hands(*first, players=4):
    empty = (0, 0, 0, 0, 0)
    return (tuple(first) if first else empty,) + (empty,) * (players - 1)


# ---------------------------------------------------------------- the island


def test_round_island_has_classic_counts():
    shape = build_board(tuple(island_shape("round", random.Random(0))))
    assert (len(shape.hex_xy), len(shape.vertex_xy), len(shape.edges)) == (19, 54, 72)
    assert len(shape.coast) == 30


@pytest.mark.parametrize("seed", range(20))
def test_wild_islands_deal_everything(seed):
    hexes, harbors = deal_island("wild", random.Random(seed))
    assert len(hexes) == 19
    assert sum(1 for tile in hexes if tile[2] == LAGOON) == 1
    assert len(harbors) == 9
    shape = build_board(tuple((q, r) for q, r, _, _ in hexes))
    corners = [v for edge, _ in harbors for v in shape.edges[edge]]
    assert len(corners) == len(set(corners)), "two harbors share a corner"


@pytest.mark.parametrize("seed", range(20))
def test_red_numbers_never_touch(seed):
    hexes, _ = deal_island("wild", random.Random(seed))
    shape = build_board(tuple((q, r) for q, r, _, _ in hexes))
    for tile, (_, _, _, number) in enumerate(hexes):
        if number in (6, 8):
            assert all(hexes[other][3] not in (6, 8) for other in shape.hex_neighbours[tile])


# ---------------------------------------------------------------- setup


def test_setup_goes_round_and_back():
    state = new_game(4, first_player=2, shape="round", seed=1)
    assert setup_order(state) == [2, 3, 0, 1, 1, 0, 3, 2]


def test_setup_villages_keep_two_sides_apart():
    state = fresh()
    first = village_spots(state, 0, setup=True)[0]
    state = apply(state, ("village", first))
    assert state.phase == SETUP_TRAIL
    neighbours = board(state).vertex_neighbours[first]
    state = apply(state, legal_moves(state)[0])
    spots = village_spots(state, 1, setup=True)
    assert first not in spots and not set(neighbours) & set(spots)


def test_second_setup_village_pays_its_tiles():
    state = fresh()
    for _ in range(4):  # first round: no pay
        state = apply(state, ("village", village_spots(state, state.to_move, setup=True)[0]))
        state = apply(state, legal_moves(state)[0])
    assert all(sum(hand) == 0 for hand in state.hands)
    player = state.to_move
    vertex = village_spots(state, player, setup=True)[0]
    tiles = [state.hexes[t][2] for t in board(state).vertex_hexes[vertex] if state.hexes[t][2] != LAGOON]
    state = apply(state, ("village", vertex))
    assert sum(state.hands[player]) == len(tiles)


def test_setup_ends_with_first_player_to_roll():
    state = fresh()
    while state.phase in (SETUP_VILLAGE, SETUP_TRAIL):
        state = apply(state, legal_moves(state)[0])
    assert (state.phase, state.to_move) == (ROLL, 0)


# ---------------------------------------------------------------- building


def test_village_needs_your_trail_and_two_sides_gap():
    state = main_phase(fresh())
    shape = board(state)
    home = 20
    out = shape.vertex_neighbours[home][0]
    beyond = next(v for v in shape.vertex_neighbours[out] if v != home)
    state = with_buildings(state, owner=[(home, 0)], trail=[(shape.edge_between(home, out), 0)])
    assert village_spots(state, 0) == []  # `out` is next to home
    state = with_buildings(state, trail=[(shape.edge_between(out, beyond), 0)])
    assert village_spots(state, 0) == [beyond]


def test_rival_village_cuts_your_trail():
    state = main_phase(fresh())
    shape = board(state)
    home = 20
    out = shape.vertex_neighbours[home][0]
    first = shape.edge_between(home, out)
    state = with_buildings(state, owner=[(home, 0), (out, 1)], trail=[(first, 0)])
    onward = [e for e in shape.vertex_edges[out] if e != first]
    assert not set(onward) & set(trail_spots(state, 0))


def test_town_costs_two_grain_three_stone_and_scores_two():
    state = main_phase(fresh(), hands(0, 0, 0, 2, 3))
    state = with_buildings(state, owner=[(20, 0)])
    assert ("town", 20) in legal_moves(state)
    after = apply(state, ("town", 20))
    assert after.hands[0] == (0, 0, 0, 0, 0)
    assert points(after, 0) == 2


def test_cannot_build_without_the_cards():
    state = main_phase(fresh(), hands(1, 0, 1, 1, 0))
    state = with_buildings(state, owner=[(20, 0)])
    assert not [m for m in legal_moves(state) if m[0] in ("village", "trail", "town", "buy")]


# ---------------------------------------------------------------- dice


def test_roll_pays_villages_one_and_towns_two():
    state = replace(main_phase(fresh()), phase=ROLL, rolled=False)
    shape = board(state)
    tile = next(t for t, h in enumerate(state.hexes) if h[2] != LAGOON and h[3] == 8 and t != state.storm)
    corner_a, corner_b = shape.hex_vertices[tile][0], shape.hex_vertices[tile][3]
    state = with_buildings(state, owner=[(corner_a, 0), (corner_b, 1)], town=[corner_b])
    resource = state.hexes[tile][2]
    after, _happened = roll(state, (4, 4))
    assert after.hands[0][resource] >= 1
    assert after.hands[1][resource] >= 2
    assert after.phase == MAIN


def test_storm_tile_pays_nothing():
    state = replace(main_phase(fresh()), phase=ROLL, rolled=False)
    shape = board(state)
    tile = next(t for t, h in enumerate(state.hexes) if h[3] == 5)
    state = with_buildings(replace(state, storm=tile), owner=[(shape.hex_vertices[tile][0], 0)])
    others = [t for t, h in enumerate(state.hexes) if h[3] == 5 and t != tile]
    after, _ = roll(state, (2, 3))
    gained_from_storm = sum(after.hands[0]) - sum(
        1 for t in others if shape.hex_vertices[tile][0] in shape.hex_vertices[t]
    )
    assert gained_from_storm == 0


def test_seven_makes_big_hands_throw_half():
    state = replace(main_phase(fresh(), hands(3, 3, 3, 0, 0)), phase=ROLL, rolled=False)
    after, _ = roll(state, (3, 4))
    assert after.phase == DISCARD and after.owed[0] == 4
    assert not is_legal(after, ("discard", (1, 1, 1, 0, 0)))  # three is not half
    assert is_legal(after, ("discard", (2, 1, 1, 0, 0)))
    after = apply(after, ("discard", (2, 1, 1, 0, 0)))
    assert after.phase == STORM and sum(after.hands[0]) == 5


def test_storm_steals_from_a_neighbour():
    state = replace(main_phase(fresh(), hands(players=4)), phase=STORM)
    state = replace(state, hands=((0,) * 5, (0, 0, 2, 0, 0), (0,) * 5, (0,) * 5))
    shape = board(state)
    tile = next(t for t in range(19) if t != state.storm)
    state = with_buildings(state, owner=[(shape.hex_vertices[tile][0], 1)])
    assert ("storm", tile, 1) in legal_moves(state)
    after, _ = move_storm(state, tile, 1, FISH)
    assert after.hands[0][FISH] == 1 and after.hands[1][FISH] == 1 and after.storm == tile


# ---------------------------------------------------------------- charts


def test_chart_bought_this_turn_waits():
    state = main_phase(replace(fresh(), deck=(CAPTAIN, TREASURE)), hands(0, 0, 1, 1, 1))
    after = apply(state, ("buy",))
    assert ("play", "captain") not in legal_moves(after)
    after = apply(after, ("end",))
    assert after.charts[0][CAPTAIN] == 1


def test_treasure_counts_hidden():
    state = main_phase(replace(fresh(), deck=(TREASURE,)), hands(0, 0, 1, 1, 1))
    after = apply(state, ("buy",))
    assert points(after, 0) == 1


def test_three_captains_win_the_fleet():
    state = main_phase(fresh())
    charts = ((3, 0, 0, 0, 0),) + ((0,) * 5,) * 3
    state = replace(state, charts=charts)
    for _ in range(3):
        state = apply(state, ("play", "captain"))
        state = apply(state, legal_moves(state)[0])  # move the storm
        state = replace(state, played_chart=False)
    assert state.fleet_holder == 0 and points(state, 0) == 2


def test_embargo_takes_every_card_of_a_kind():
    state = main_phase(fresh())
    state = replace(
        state,
        charts=((0, 0, 0, 1, 0),) + ((0,) * 5,) * 3,
        hands=((0,) * 5, (0, 0, 0, 3, 0), (0, 0, 0, 1, 1), (0,) * 5),
    )
    after = apply(state, ("play", "embargo", GRAIN))
    assert after.hands[0][GRAIN] == 4 and after.hands[2] == (0, 0, 0, 0, 1)


# ---------------------------------------------------------------- awards


def _trail_of(state, length: int, player: int, start: int):
    """Lay `length` trail sides in a walk from `start`."""
    shape = board(state)
    vertex, used = start, []
    for _ in range(length):
        edge = next(e for e in shape.vertex_edges[vertex] if e not in used)
        used.append(edge)
        vertex = next(v for v in shape.edges[edge] if v != vertex)
    return with_buildings(state, trail=[(e, player) for e in used]), used


def test_longest_trail_award_needs_five():
    state = main_phase(fresh(), hands(1, 1, 0, 0, 0))
    state, _used = _trail_of(state, 4, 0, 0)
    assert longest_trail(state, 0) == 4
    end = [e for e in trail_spots(state, 0)]
    best = max(end, key=lambda e: longest_trail(with_buildings(state, trail=[(e, 0)]), 0))
    after = apply(state, ("trail", best))
    assert longest_trail(after, 0) == 5 and after.trail_holder == 0


# ---------------------------------------------------------------- trading


def test_bank_trade_four_for_one_or_harbor_rate():
    state = main_phase(fresh(), hands(4, 0, 0, 0, 0))
    assert trade_rate(state, 0, TIMBER) in (2, 3, 4)
    edge, kind = state.harbors[0]
    harbor_corner = board(state).edges[edge][0]
    state = with_buildings(state, owner=[(harbor_corner, 0)])
    expected = 2 if kind == TIMBER else 3 if kind == 5 else 4
    assert trade_rate(state, 0, TIMBER) == expected
    after = apply(state, ("bank", TIMBER, STONE))
    assert after.hands[0][STONE] == 1 and after.hands[0][TIMBER] == 4 - expected


def test_offer_goes_round_then_proposer_picks():
    state = main_phase(fresh())
    state = replace(state, hands=((2, 0, 0, 0, 0), (0, 0, 0, 1, 0), (0, 0, 0, 1, 0), (0,) * 5))
    move = ("offer", one_of(TIMBER), one_of(GRAIN))
    assert is_legal(state, move)
    state = apply(state, move)
    assert (state.phase, state.to_move) == (ANSWER, 1)
    state = apply(state, ("yes",))
    state = apply(state, ("no",))
    assert ("yes",) not in legal_moves(state)  # seat 3 has no grain
    state = apply(state, ("no",))
    assert state.phase == PARTNER and state.to_move == 0
    state = apply(state, ("partner", 1))
    assert state.hands[0] == (1, 0, 0, 1, 0) and state.hands[1] == (1, 0, 0, 0, 0)


def test_offer_must_come_from_your_hand():
    state = main_phase(fresh(), hands(1, 0, 0, 0, 0))
    assert not is_legal(state, ("offer", one_of(TIMBER, 2), one_of(CLAY)))
    assert not is_legal(state, ("offer", one_of(TIMBER), one_of(TIMBER)))


# ---------------------------------------------------------------- winning and the web


def test_ten_points_wins_on_your_turn():
    state = main_phase(fresh(), hands(1, 1, 1, 1, 0))
    shape = board(state)
    towns = [0, 10, 30, 45]
    state = with_buildings(state, owner=[(v, 0) for v in towns], town=towns)  # 8 points
    spot = next(
        v
        for v in range(54)
        if all(state.owner[n] == -1 for n in shape.vertex_neighbours[v]) and state.owner[v] == -1
    )
    edge = shape.vertex_edges[spot][0]
    state = with_buildings(state, trail=[(edge, 0)])
    state = replace(state, charts=((0, 0, 0, 0, 1),) + ((0,) * 5,) * 3)  # a treasure: 9
    after = apply(state, ("village", spot))
    assert after.winner == 0


def test_json_round_trip_and_bad_positions():
    state = fresh()
    data = GAME.state_to_json(state)
    assert GAME.state_from_json(data) == state
    with pytest.raises(ValueError):
        GAME.state_from_json({**data, "owner": [-1, -1]})


def test_computer_plays_a_whole_game():
    state = new_game(3, first_player=1, shape="wild", seed=5)
    players = [IslandPlayer(SKILLS["owl"], seed=s) for s in range(3)]
    for _ in range(20000):
        if state.winner is not None:
            break
        move = players[state.to_move].choose(state)
        assert is_legal(state, move), (state.phase, move)
        state, _ = play(state, move, random.Random(len(state.deck)))
    assert state.winner is not None and points(state, state.winner) >= 10


def test_a_table_of_different_styles_plays_a_whole_game():
    """Every style at one table, each at its own level: all legal, and someone wins."""
    state = new_game(4, first_player=0, shape="round", seed=9)
    seats = [
        IslandPlayer(SKILLS[level], seed=seat, style=STYLES[style])
        for seat, (level, style) in enumerate(
            [("lion", "builder"), ("owl", "roadhog"), ("fox", "hoarder"), ("dragon", "pest")]
        )
    ]
    for _ in range(20000):
        if state.winner is not None:
            break
        move = seats[state.to_move].choose(state)
        assert is_legal(state, move), (state.phase, move)
        state, _ = play(state, move, random.Random(len(state.deck)))
    assert state.winner is not None


def test_styles_change_what_a_player_does():
    """With timber and clay in hand, a roadhog lays a trail; a hoarder with fish, grain and stone buys a chart."""
    state = with_buildings(main_phase(fresh(), hands(2, 2, 0, 0, 0)), owner=[(20, 0)])
    assert IslandPlayer(SKILLS["lion"], style=STYLES["roadhog"]).choose(state)[0] == "trail"
    state = with_buildings(main_phase(fresh(), hands(0, 0, 1, 1, 1)), owner=[(20, 0)])
    assert IslandPlayer(SKILLS["lion"], style=STYLES["hoarder"]).choose(state) == ("buy",)


def test_level_keys_can_carry_a_style():
    assert GAME.level("lion:builder").build().style is STYLES["builder"]
    assert GAME.level("lion").build().style is STYLES["balanced"]
    with pytest.raises(ValueError):
        GAME.level("lion:nonsense").build()
    with pytest.raises(ValueError):
        GAME.level("unicorn:builder")


def test_stone_only_hand_trades_for_a_village():
    """A careful player with nothing but stone trades at the bank toward its goal."""
    state = main_phase(fresh(), hands(0, 0, 0, 0, 8))
    state = with_buildings(state, owner=[(20, 0)])
    move = IslandPlayer(SKILLS["dragon"]).choose(state)
    assert move[0] == "bank" and move[1] == STONE
