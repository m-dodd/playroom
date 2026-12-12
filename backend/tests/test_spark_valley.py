"""Spark Valley: map, auction, fuel, wiring, pay day, and whole random games."""

from __future__ import annotations

import random
from dataclasses import replace

import pytest

from playroom.games.spark_valley.board import TOWNS, VALLEY, cheapest_costs
from playroom.games.spark_valley.rules import (
    INCOME,
    SLOTS,
    State,
    best_pay_day,
    buyable,
    fuel_price,
    legal_moves,
    new_game,
    play,
    towns_of,
    wiring_costs,
)


def game(players: int = 4) -> State:
    return new_game(players, first_player=0, seed=5)


def test_the_map_is_one_connected_valley():
    costs = cheapest_costs({0})
    assert max(costs) < 10**6
    assert TOWNS == 30 and len(VALLEY.lines) > TOWNS


def test_first_town_costs_only_the_spot():
    state = replace(game(), phase="wiring", to_move=0)
    assert set(wiring_costs(state, 0).values()) == {10}


def test_second_town_pays_for_the_line_too():
    state = replace(game(), phase="wiring", to_move=0)
    state = play(state, ("city", 0))[0]
    costs = wiring_costs(state, 0)
    assert 0 not in costs
    neighbour, line = VALLEY.neighbours[0][0]
    assert costs[neighbour] == 10 + line


def test_fuel_gets_dearer_as_the_market_empties():
    state = game()
    full = fuel_price(state, 0, 1)  # coal: 24 in stock, cheapest slot is 1
    assert full == 1
    scarce = replace(state, stock=(1, 0, 0, 0))
    assert fuel_price(scarce, 0, 1) == SLOTS[0][0]  # the last unit sits in the dearest slot
    assert fuel_price(scarce, 0, 2) is None


def test_auction_one_bidder_pays_the_opening_price():
    state = game()
    state = play(state, ("pick", 5))[0]  # seat 0 opens at 5; the others may bid
    for _ in range(3):
        assert state.station == 5
        state = play(state, ("fold",))[0]
    assert state.stations[0] == (5,) and state.money[0] == 45
    assert state.to_move == 1 and 5 not in state.market


def test_auction_outbid_takes_the_station():
    state = play(game(), ("pick", 5))[0]
    state = play(state, ("bid", 9))[0]  # seat 1
    for _ in range(3):
        state = play(state, ("fold",))[0] if state.station else state
    assert state.stations[1] == (5,) and state.money[1] == 41


def test_cannot_pass_in_the_first_round():
    assert ("pass",) not in legal_moves(game())


def test_pay_day_lights_what_fuel_allows():
    # Station 4 burns 2 coal for 1 town; with one coal it can't run.
    assert best_pay_day((4,), (1, 0, 0, 0), 3) == (0, (0, 0, 0, 0))
    assert best_pay_day((4, 13), (2, 0, 0, 0), 3) == (2, (2, 0, 0, 0))
    # Prefers the plan that burns less fuel for the same lit towns.
    lit, burned = best_pay_day((4, 13), (2, 0, 0, 0), 1)
    assert lit == 1 and burned == (0, 0, 0, 0)


def test_bidding_ends_when_rivals_cannot_afford_a_raise():
    state = game()
    state = replace(state, money=(50, 5, 5, 5))
    state = play(state, ("pick", 5))[0]
    assert state.stations[0] == (5,)  # nobody has more than 5, so it is sold at once


def test_full_set_of_stations_drops_the_lowest():
    state = replace(game(), stations=((3, 4, 5), (), (), ()))
    state = play(state, ("pick", 6))[0]
    for _ in range(3):
        state = play(state, ("fold",))[0]
    assert state.stations[0] == (4, 5, 6)


def _random_game(seed: int, players: int) -> State:
    rng = random.Random(seed)
    state = new_game(players, first_player=seed % players, seed=seed)
    for _ in range(20000):
        if state.winner is not None:
            return state
        moves = legal_moves(state)
        assert moves, state.phase
        state = play(state, rng.choice(moves))[0]
        _check(state)
    raise AssertionError("game never ended")


def _check(state: State) -> None:
    assert all(m >= 0 for m in state.money)
    assert all(len(owners) <= state.step for owners in state.owners)
    assert all(len(set(owners)) == len(owners) for owners in state.owners)
    assert all(0 <= s <= len(SLOTS[k]) for k, s in enumerate(state.stock))
    assert all(len(p) <= 3 for p in state.stations)
    assert state.lit is not None


@pytest.mark.parametrize("players", [3, 4])
def test_random_games_always_finish(players):
    for seed in range(6):
        final = _random_game(seed, players)
        assert final.phase == "over" and final.winner in range(players)


def test_income_table_matches_lit_towns():
    assert INCOME[0] == 10 and INCOME[7] > INCOME[6]


def test_market_always_shows_buyable_stations():
    state = game()
    assert len(buyable(state)) == 4 and buyable(state) == (3, 4, 5, 6)
    assert len(towns_of(state, 0)) == 0


# ---------------------------------------------------------------- players and the server layer


def test_every_level_finishes_a_game_and_only_makes_legal_moves():
    from playroom.games.spark_valley.players import SKILLS, GridPlayer
    from playroom.games.spark_valley.rules import is_legal

    for level in SKILLS:
        state = new_game(4, 0, seed=9)
        seats = [GridPlayer(SKILLS[level], seed=s) for s in range(4)]
        for _ in range(5000):
            if state.winner is not None:
                break
            move = seats[state.to_move].choose(state)
            assert is_legal(state, move), (level, state.phase, move)
            state = play(state, move)[0]
        assert state.winner is not None, level


def test_state_round_trips_through_json_and_rejects_nonsense():
    from playroom.games import GAMES

    spark = GAMES["spark"]
    state = new_game(3, 1, seed=2)
    state = play(state, ("pick", 4))[0]
    data = spark.state_to_json(state)
    assert spark.state_from_json(data) == state
    assert data["valley"]["names"][0] and len(data["valley"]["xy"]) == TOWNS
    data["owners"] = data["owners"][:5]
    with pytest.raises(ValueError):
        spark.state_from_json(data)


def test_a_bid_above_the_listed_ones_is_still_legal():
    from playroom.games import GAMES

    spark = GAMES["spark"]
    state = play(game(), ("pick", 5))[0]
    assert spark.allows(state, ("bid", 49))
    assert not spark.allows(state, ("bid", 51))  # more than you have
    assert not spark.allows(state, ("bid", 5))  # not above the last bid


def test_the_server_describes_what_a_move_did():
    from playroom.games import GAMES

    spark = GAMES["spark"]
    result = spark.describe_move(game(), ("pick", 6))
    assert result["picked"] == 6 and result["state"]["station"] == 6


# ---------------------------------------------------------------- Clippy (the learned player)


def test_clippy_only_makes_legal_moves_and_the_numpy_net_round_trips(tmp_path):
    from playroom.games.spark_valley.clippy import ClippyPlayer, Net
    from playroom.games.spark_valley.players import SKILLS, GridPlayer
    from playroom.games.spark_valley.rules import is_legal

    net = Net.fresh(seed=3)
    net.save(tmp_path / "net.npz")
    again = Net.load(tmp_path / "net.npz")
    state = new_game(4, 0, seed=4)
    seats = [
        ClippyPlayer(again, explore=(s == 0), seed=s) if s < 2 else GridPlayer(SKILLS["fox"], seed=s)
        for s in range(4)
    ]
    for _ in range(5000):
        if state.winner is not None:
            break
        move = seats[state.to_move].choose(state)
        assert is_legal(state, move), (state.phase, move)
        state = play(state, move)[0]
    assert state.winner is not None


def test_the_shipped_clippy_is_a_level():
    from playroom.games import GAMES

    level = GAMES["spark"].level("clippy")
    assert level.build().choose(new_game(4, 0, seed=1)) in legal_moves(new_game(4, 0, seed=1))
