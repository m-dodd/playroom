"""Saltwind: settle an island, trade, build, and be first to 10 points.

A turn is many small moves: roll, then build, buy, play cards and trade in any
order, then end the turn. Every move is one step, so the browser can animate
each one and the computer players are asked for one step at a time.

The game in one paragraph: tiles pay out when their number is rolled, to every
village (1) or town (2) on their corners. Trails (timber + clay) lead to new
village spots; villages (timber, clay, fish, grain) score 1; towns (2 grain,
3 stone) replace a village and score 2. Charts (fish, grain, stone) are cards:
captains move the storm and steal, others give trails, resources or points.
A 7 brings the storm: anyone holding more than 7 cards throws half away, and
the roller moves the storm onto a tile (it pays nothing while there) and steals
a card from someone beside it. The longest trail (5+) and the biggest fleet
(3+ captains) are worth 2 points each.

Players are seats 0..n-1; the browser's human is seat 0. A position is a
frozen dataclass of tuples, like every playroom game; dice and the chart deck
are the only randomness (`roll` and `draw` take them as arguments for tests).
"""

from __future__ import annotations

import random
from dataclasses import dataclass, replace
from functools import cache

from playroom.games.saltwind.board import (
    ANY,
    LAGOON,
    PIPS,
    RESOURCES,
    Board,
    build_board,
    deal_island,
)

# ---------------------------------------------------------------- the box

WIN_POINTS = 10
TRAIL_PIECES, VILLAGE_PIECES, TOWN_PIECES = 15, 5, 4
BANK_EACH = 19  # cards of each resource in the bank
HAND_LIMIT = 7  # hold more than this when a 7 is rolled and you lose half
LONGEST_TRAIL_MIN, FLEET_MIN = 5, 3

# Resource order everywhere: timber, clay, fish, grain, stone.
TRAIL_COST = (1, 1, 0, 0, 0)
VILLAGE_COST = (1, 1, 1, 1, 0)
TOWN_COST = (0, 0, 0, 2, 3)
CHART_COST = (0, 0, 1, 1, 1)
COSTS = {"trail": TRAIL_COST, "village": VILLAGE_COST, "town": TOWN_COST, "buy": CHART_COST}

CAPTAIN, TRAILBLAZER, BOUNTY, EMBARGO, TREASURE = range(5)
CHART_KINDS = 5
CHART_DECK = [CAPTAIN] * 14 + [TRAILBLAZER] * 2 + [BOUNTY] * 2 + [EMBARGO] * 2 + [TREASURE] * 5
CHART_NAMES = ("captain", "trailblazer", "bounty", "embargo", "treasure")

# Phases: what the player to move is being asked to do.
SETUP_VILLAGE = "setup_village"  # place a starting village (anywhere, two corners from others)
SETUP_TRAIL = "setup_trail"  # and a trail touching it
ROLL = "roll"  # start of a turn: roll (or play a chart first)
MAIN = "main"  # build, buy, play, trade, end the turn
DISCARD = "discard"  # a 7: throw away half your cards
STORM = "storm"  # move the storm and steal
FREE_TRAILS = "free_trails"  # a trailblazer: place up to two trails for free
ANSWER = "answer"  # someone offered a trade: yes or no
PARTNER = "partner"  # the offer's answers are in: pick who to trade with
OVER = "over"

MAX_OFFERS_PER_TURN = 3  # so nobody can stall the game with endless offers

Hand = tuple[int, ...]  # one count per resource
Move = tuple  # ("roll",), ("trail", edge), ("offer", give, get), ...


@dataclass(frozen=True)
class State:
    """A whole game. Tile layout and harbors never change; the rest does."""

    hexes: tuple[tuple[int, int, int, int], ...]  # (q, r, terrain, number)
    harbors: tuple[tuple[int, int], ...]  # (edge, kind): kind is a resource, or ANY for 3:1
    players: int
    owner: tuple[int, ...]  # per corner: who built there, or -1
    town: tuple[bool, ...]  # per corner: is the building a town?
    trail: tuple[int, ...]  # per side: whose trail, or -1
    storm: int  # the tile the storm sits on
    hands: tuple[Hand, ...]  # resources per player
    charts: tuple[tuple[int, ...], ...]  # chart cards per player, by kind, that can be played
    fresh: tuple[tuple[int, ...], ...]  # charts bought this turn: playable from next turn
    captains: tuple[int, ...]  # captains each player has played
    deck: tuple[int, ...]  # charts left, top first
    current: int  # whose turn it is
    to_move: int  # who must act now (differs from current while discarding or answering)
    phase: str
    setup_step: int = 0
    first_player: int = 0
    dice: tuple[int, int] = (0, 0)
    rolled: bool = False
    played_chart: bool = False  # one chart per turn (treasures aren't played)
    free_trails: int = 0
    owed: tuple[int, ...] = ()  # cards each player must still throw away
    offer: tuple[Hand, Hand] | None = None  # (current gives, current gets)
    answers: tuple[int, ...] = ()  # per player: -1 not asked yet, 0 no, 1 yes
    offers_made: int = 0
    trail_holder: int = -1  # who holds the longest trail award
    fleet_holder: int = -1
    last_village: int = -1  # in setup: the village the next trail must touch
    turns: int = 0  # turns ended so far
    winner: int | None = None


@cache
def board_of(hexes: tuple[tuple[int, int, int, int], ...]) -> Board:
    """The island's shape (cached: positions share it)."""
    return build_board(tuple((q, r) for q, r, _, _ in hexes))


def board(state: State) -> Board:
    return board_of(state.hexes)


# ---------------------------------------------------------------- a new game


def new_game(players: int = 4, first_player: int = 0, shape: str = "wild", seed: int | None = None) -> State:
    """A fresh island and an empty table."""
    if players not in (3, 4):
        raise ValueError("Saltwind is for 3 or 4 players")
    rng = random.Random(seed)
    hexes, harbors = deal_island(shape, rng)
    shape_board = board_of(hexes)
    deck = CHART_DECK[:]
    rng.shuffle(deck)
    lagoon = next(i for i, tile in enumerate(hexes) if tile[2] == LAGOON)
    empty = (0,) * RESOURCES
    return State(
        hexes=hexes,
        harbors=harbors,
        players=players,
        owner=(-1,) * len(shape_board.vertex_xy),
        town=(False,) * len(shape_board.vertex_xy),
        trail=(-1,) * len(shape_board.edges),
        storm=lagoon,
        hands=(empty,) * players,
        charts=((0,) * CHART_KINDS,) * players,
        fresh=((0,) * CHART_KINDS,) * players,
        captains=(0,) * players,
        deck=tuple(deck),
        current=first_player,
        to_move=first_player,
        phase=SETUP_VILLAGE,
        first_player=first_player,
        answers=(-1,) * players,
        owed=(0,) * players,
    )


def setup_order(state: State) -> list[int]:
    """Who places in setup: round the table, then back again (the last to place gets two in a row)."""
    order = [(state.first_player + i) % state.players for i in range(state.players)]
    return order + order[::-1]


# ---------------------------------------------------------------- small helpers


def add(hand: Hand, other: Hand) -> Hand:
    return tuple(a + b for a, b in zip(hand, other, strict=True))


def subtract(hand: Hand, other: Hand) -> Hand:
    return tuple(a - b for a, b in zip(hand, other, strict=True))


def covers(hand: Hand, cost: Hand) -> bool:
    """Can this hand pay `cost`?"""
    return all(have >= need for have, need in zip(hand, cost, strict=True))


def one_of(resource: int, count: int = 1) -> Hand:
    return tuple(count if r == resource else 0 for r in range(RESOURCES))


def _set(items: tuple, index: int, value) -> tuple:
    return items[:index] + (value,) + items[index + 1 :]


def bank(state: State) -> Hand:
    """Cards of each resource still in the bank."""
    return tuple(BANK_EACH - sum(hand[r] for hand in state.hands) for r in range(RESOURCES))


def villages(state: State, player: int) -> int:
    return sum(1 for v, who in enumerate(state.owner) if who == player and not state.town[v])


def towns(state: State, player: int) -> int:
    return sum(1 for v, who in enumerate(state.owner) if who == player and state.town[v])


def trails(state: State, player: int) -> int:
    return state.trail.count(player)


def public_points(state: State, player: int) -> int:
    """Points everyone can see: buildings and awards."""
    return (
        villages(state, player)
        + 2 * towns(state, player)
        + 2 * (state.trail_holder == player)
        + 2 * (state.fleet_holder == player)
    )


def points(state: State, player: int) -> int:
    """All points, including treasure charts kept hidden in hand."""
    hidden = state.charts[player][TREASURE] + state.fresh[player][TREASURE]
    return public_points(state, player) + hidden


def trade_rate(state: State, player: int, resource: int) -> int:
    """How many of `resource` the bank wants for one card: 4, or 3/2 with a harbor."""
    shape = board(state)
    rate = 4
    for edge, kind in state.harbors:
        if any(state.owner[v] == player for v in shape.edges[edge]):
            if kind == resource:
                return 2
            if kind == ANY:
                rate = 3
    return rate


def production(state: State, player: int) -> list[int]:
    """Pips (rolls in 36 that pay) per resource for a player's buildings, ignoring the storm."""
    shape = board(state)
    pips = [0] * RESOURCES
    for v, who in enumerate(state.owner):
        if who != player:
            continue
        for tile in shape.vertex_hexes[v]:
            _, _, terrain, number = state.hexes[tile]
            if terrain != LAGOON:
                pips[terrain] += PIPS[number] * (2 if state.town[v] else 1)
    return pips


# ---------------------------------------------------------------- where things can go


def village_spots(state: State, player: int, setup: bool = False) -> list[int]:
    """Empty corners two sides from any building; outside setup, also on one of your trails."""
    shape = board(state)
    spots = []
    for v, who in enumerate(state.owner):
        if who != -1 or any(state.owner[n] != -1 for n in shape.vertex_neighbours[v]):
            continue
        if setup or any(state.trail[e] == player for e in shape.vertex_edges[v]):
            spots.append(v)
    return spots


def trail_spots(state: State, player: int) -> list[int]:
    """Empty sides joined to your building, or to your trail through a corner no rival has built on."""
    shape = board(state)
    spots = []
    for e, who in enumerate(state.trail):
        if who != -1:
            continue
        if any(_reaches(state, shape, player, v, e) for v in shape.edges[e]):
            spots.append(e)
    return spots


def _reaches(state: State, shape: Board, player: int, vertex: int, edge: int) -> bool:
    """Does the player's network reach `vertex` (to extend along `edge`)?"""
    if state.owner[vertex] == player:
        return True
    if state.owner[vertex] != -1:
        return False  # a rival's building cuts the trail
    return any(state.trail[other] == player for other in shape.vertex_edges[vertex] if other != edge)


def town_spots(state: State, player: int) -> list[int]:
    return [v for v, who in enumerate(state.owner) if who == player and not state.town[v]]


def storm_victims(state: State, tile: int) -> list[int]:
    """Players other than the mover with a building by `tile` and a card to steal."""
    shape = board(state)
    victims = {state.owner[v] for v in shape.hex_vertices[tile]}
    return sorted(p for p in victims if p not in (-1, state.current) and sum(state.hands[p]) > 0)


# ---------------------------------------------------------------- longest trail


def longest_trail(state: State, player: int) -> int:
    """The most sides in one unbroken trail (a rival's building splits a trail)."""
    shape = board(state)
    mine = [e for e, who in enumerate(state.trail) if who == player]
    if not mine:
        return 0
    links: dict[int, list[tuple[int, int]]] = {}
    for e in mine:
        first, second = shape.edges[e]
        links.setdefault(first, []).append((e, second))
        links.setdefault(second, []).append((e, first))

    def walk(vertex: int, used: frozenset[int], is_start: bool) -> int:
        if not is_start and state.owner[vertex] not in (-1, player):
            return 0
        best = 0
        for edge, onward in links.get(vertex, ()):
            if edge not in used:
                best = max(best, 1 + walk(onward, used | {edge}, False))
        return best

    return max(walk(v, frozenset(), True) for v in links)


def _update_awards(state: State) -> State:
    """Pass the longest-trail and biggest-fleet awards to whoever earns them now."""
    lengths = [longest_trail(state, p) for p in range(state.players)]
    holder = state.trail_holder
    longest = max(lengths)
    if holder == -1 or lengths[holder] < longest or lengths[holder] < LONGEST_TRAIL_MIN:
        leaders = [p for p in range(state.players) if lengths[p] == longest]
        holder = leaders[0] if longest >= LONGEST_TRAIL_MIN and len(leaders) == 1 else -1
    fleet = state.fleet_holder
    for p in range(state.players):
        held = state.captains[fleet] if fleet != -1 else FLEET_MIN - 1
        if state.captains[p] > held:
            fleet = p
    return replace(state, trail_holder=holder, fleet_holder=fleet)


# ---------------------------------------------------------------- legal moves


def legal_moves(state: State) -> list[Move]:
    """Every move the player to move may make, except trade offers and discards
    (too many to list: `is_legal` checks those) where a few typical ones stand in."""
    if state.winner is not None:
        return []
    player = state.to_move
    if state.phase == SETUP_VILLAGE:
        return [("village", v) for v in village_spots(state, player, setup=True)]
    if state.phase == SETUP_TRAIL:
        shape = board(state)
        return [("trail", e) for e in shape.vertex_edges[state.last_village] if state.trail[e] == -1]
    if state.phase == DISCARD:
        return [("discard", _simple_discard(state.hands[player], state.owed[player]))]
    if state.phase == STORM:
        return _storm_moves(state)
    if state.phase == FREE_TRAILS:
        return [("trail", e) for e in trail_spots(state, player)] + [("skip",)]
    if state.phase == ANSWER:
        can_pay = state.offer is not None and covers(state.hands[player], state.offer[1])
        return ([("yes",)] if can_pay else []) + [("no",)]
    if state.phase == PARTNER:
        return [("partner", p) for p in range(state.players) if state.answers[p] == 1] + [("cancel",)]
    moves = _chart_moves(state)
    if state.phase == ROLL:
        return [("roll",), *moves]
    return _build_moves(state) + moves + _bank_moves(state) + [("end",)]


def _storm_moves(state: State) -> list[Move]:
    moves = []
    for tile in range(len(state.hexes)):
        if tile == state.storm:
            continue
        victims = storm_victims(state, tile)
        moves.extend(("storm", tile, victim) for victim in victims or [-1])
    return moves


def _build_moves(state: State) -> list[Move]:
    player = state.current
    hand = state.hands[player]
    moves: list[Move] = []
    if covers(hand, TOWN_COST) and towns(state, player) < TOWN_PIECES:
        moves += [("town", v) for v in town_spots(state, player)]
    if covers(hand, VILLAGE_COST) and villages(state, player) < VILLAGE_PIECES:
        moves += [("village", v) for v in village_spots(state, player)]
    if covers(hand, TRAIL_COST) and trails(state, player) < TRAIL_PIECES:
        moves += [("trail", e) for e in trail_spots(state, player)]
    if covers(hand, CHART_COST) and state.deck:
        moves.append(("buy",))
    return moves


def _chart_moves(state: State) -> list[Move]:
    """Charts the player could play now: one a turn, not one bought this turn."""
    if state.played_chart:
        return []
    held = state.charts[state.current]
    moves: list[Move] = []
    if held[CAPTAIN]:
        moves.append(("play", "captain"))
    if (
        held[TRAILBLAZER]
        and trail_spots(state, state.current)
        and trails(state, state.current) < TRAIL_PIECES
    ):
        moves.append(("play", "trailblazer"))
    if held[BOUNTY]:
        supply = bank(state)
        moves += [
            ("play", "bounty", a, b)
            for a in range(RESOURCES)
            for b in range(a, RESOURCES)
            if supply[a] >= 1 + (a == b) and supply[b] >= 1
        ]
    if held[EMBARGO]:
        moves += [("play", "embargo", r) for r in range(RESOURCES)]
    return moves


def _bank_moves(state: State) -> list[Move]:
    player = state.current
    hand = state.hands[player]
    supply = bank(state)
    return [
        ("bank", give, get)
        for give in range(RESOURCES)
        if hand[give] >= trade_rate(state, player, give)
        for get in range(RESOURCES)
        if get != give and supply[get] > 0
    ]


def _simple_discard(hand: Hand, owed: int) -> Hand:
    """A stand-in discard for the move list: one at a time from the biggest pile."""
    left = list(hand)
    thrown = [0] * RESOURCES
    for _ in range(owed):
        biggest = max(range(RESOURCES), key=lambda r: left[r])
        left[biggest] -= 1
        thrown[biggest] += 1
    return tuple(thrown)


def is_legal(state: State, move: Move) -> bool:
    """Full check, including offers and discards that `legal_moves` doesn't list."""
    if state.winner is not None or not move:
        return False
    if move[0] == "offer":
        return _is_fair_offer(state, move)
    if move[0] == "discard":
        return (
            state.phase == DISCARD
            and len(move) == 2
            and _is_hand(move[1])
            and sum(move[1]) == state.owed[state.to_move]
            and covers(state.hands[state.to_move], move[1])
        )
    return move in legal_moves(state)


def _is_fair_offer(state: State, move: Move) -> bool:
    """An offer: in your main phase, something for something different, from your own hand."""
    if state.phase != MAIN or len(move) != 3 or not (_is_hand(move[1]) and _is_hand(move[2])):
        return False
    give, get = move[1], move[2]
    no_overlap = all(not (g and w) for g, w in zip(give, get, strict=True))
    return (
        state.offers_made < MAX_OFFERS_PER_TURN
        and sum(give) > 0
        and sum(get) > 0
        and no_overlap
        and covers(state.hands[state.current], give)
    )


def _is_hand(value) -> bool:
    return (
        isinstance(value, tuple)
        and len(value) == RESOURCES
        and all(isinstance(n, int) and 0 <= n <= BANK_EACH for n in value)
    )


# ---------------------------------------------------------------- playing a move


def apply(state: State, move: Move) -> State:
    """The position after `move`. Rolls, steals and chart draws are random."""
    return play(state, move, random)[0]


def play(state: State, move: Move, rng) -> tuple[State, dict]:
    """The position after `move`, and what happened (for the animation and the log)."""
    kind = move[0]
    handler = _HANDLERS.get(kind)
    if handler is None:
        raise ValueError(f"unknown move {move!r}")
    after, happened = handler(state, move, rng)
    return _check_winner(after), happened


def _check_winner(state: State) -> State:
    if state.phase not in (SETUP_VILLAGE, SETUP_TRAIL) and points(state, state.current) >= WIN_POINTS:
        return replace(state, winner=state.current, phase=OVER)
    return state


def _pay(state: State, player: int, cost: Hand) -> State:
    return replace(state, hands=_set(state.hands, player, subtract(state.hands[player], cost)))


def _give(state: State, player: int, gain: Hand) -> State:
    return replace(state, hands=_set(state.hands, player, add(state.hands[player], gain)))


# --- setup


def _place_village(state: State, move: Move, rng) -> tuple[State, dict]:
    vertex = move[1]
    if state.phase == SETUP_VILLAGE:
        return _setup_village(state, vertex)
    state = _pay(state, state.current, VILLAGE_COST)
    state = replace(state, owner=_set(state.owner, vertex, state.current))
    return _update_awards(state), {"built": "village", "at": vertex}


def _setup_village(state: State, vertex: int) -> tuple[State, dict]:
    """A starting village; the second one also pays one card per tile beside it."""
    player = state.to_move
    state = replace(state, owner=_set(state.owner, vertex, player), phase=SETUP_TRAIL, last_village=vertex)
    gain = (0,) * RESOURCES
    if state.setup_step >= state.players:
        for tile in board(state).vertex_hexes[vertex]:
            terrain = state.hexes[tile][2]
            if terrain != LAGOON:
                gain = add(gain, one_of(terrain))
        state = _give(state, player, gain)
    return state, {"built": "village", "at": vertex, "gains": {player: list(gain)} if any(gain) else {}}


def _place_trail(state: State, move: Move, rng) -> tuple[State, dict]:
    edge = move[1]
    player = state.to_move
    happened = {"built": "trail", "at": edge}
    if state.phase == SETUP_TRAIL:
        state = replace(state, trail=_set(state.trail, edge, player))
        return _next_setup(state), happened
    if state.phase == FREE_TRAILS:
        state = replace(state, trail=_set(state.trail, edge, player), free_trails=state.free_trails - 1)
        if state.free_trails == 0 or not trail_spots(state, player) or trails(state, player) >= TRAIL_PIECES:
            state = replace(state, phase=MAIN if state.rolled else ROLL, free_trails=0)
        return _update_awards(state), happened
    state = _pay(state, player, TRAIL_COST)
    state = replace(state, trail=_set(state.trail, edge, player))
    return _update_awards(state), happened


def _next_setup(state: State) -> State:
    """Move to the next player in setup, or start the first real turn."""
    step = state.setup_step + 1
    order = setup_order(state)
    if step < len(order):
        return replace(state, setup_step=step, to_move=order[step], current=order[step], phase=SETUP_VILLAGE)
    first = state.first_player
    return replace(state, setup_step=step, to_move=first, current=first, phase=ROLL, last_village=-1)


# --- building in a turn


def _build_town(state: State, move: Move, rng) -> tuple[State, dict]:
    vertex = move[1]
    state = _pay(state, state.current, TOWN_COST)
    return replace(state, town=_set(state.town, vertex, True)), {"built": "town", "at": vertex}


def _buy_chart(state: State, move: Move, rng) -> tuple[State, dict]:
    player = state.current
    card = state.deck[0]
    state = _pay(state, player, CHART_COST)
    fresh = _set(state.fresh, player, _set(state.fresh[player], card, state.fresh[player][card] + 1))
    return replace(state, deck=state.deck[1:], fresh=fresh), {"bought": CHART_NAMES[card]}


# --- the dice


def _roll(state: State, move: Move, rng) -> tuple[State, dict]:
    return roll(state, (rng.randint(1, 6), rng.randint(1, 6)))


def roll(state: State, dice: tuple[int, int]) -> tuple[State, dict]:
    """Roll these dice: pay every tile with the total, or bring the storm on a 7."""
    total = sum(dice)
    state = replace(state, dice=dice, rolled=True)
    if total == 7:
        return _storm_comes(state)
    gains = _payouts(state, total)
    for player, gain in gains.items():
        state = _give(state, player, tuple(gain))
    return replace(state, phase=MAIN), {"dice": list(dice), "gains": gains}


def _payouts(state: State, total: int) -> dict[int, list[int]]:
    """What each player gets for a roll. If the bank runs short of a resource and
    two or more players want it, nobody gets it; if only one does, they get what's left."""
    shape = board(state)
    wanted = [[0] * RESOURCES for _ in range(state.players)]
    for tile, (_, _, terrain, number) in enumerate(state.hexes):
        if number != total or tile == state.storm or terrain == LAGOON:
            continue
        for v in shape.hex_vertices[tile]:
            if state.owner[v] != -1:
                wanted[state.owner[v]][terrain] += 2 if state.town[v] else 1
    supply = bank(state)
    for resource in range(RESOURCES):
        asking = [p for p in range(state.players) if wanted[p][resource]]
        if sum(wanted[p][resource] for p in asking) > supply[resource]:
            for p in asking:
                wanted[p][resource] = supply[resource] if len(asking) == 1 else 0
    return {p: gain for p, gain in enumerate(wanted) if any(gain)}


def _storm_comes(state: State) -> tuple[State, dict]:
    """A 7: everyone over the limit owes half their cards, then the roller moves the storm."""
    owed = tuple(sum(hand) // 2 if sum(hand) > HAND_LIMIT else 0 for hand in state.hands)
    state = replace(state, owed=owed)
    happened = {"dice": list(state.dice), "storm": True, "owed": list(owed)}
    return _next_discarder(state), happened


def _next_discarder(state: State) -> State:
    """The next player (from the roller round the table) who still owes cards, else the storm."""
    for i in range(state.players):
        player = (state.current + i) % state.players
        if state.owed[player]:
            return replace(state, phase=DISCARD, to_move=player)
    return replace(state, phase=STORM, to_move=state.current)


def _discard(state: State, move: Move, rng) -> tuple[State, dict]:
    player = state.to_move
    thrown = move[1]
    state = _pay(state, player, thrown)
    state = replace(state, owed=_set(state.owed, player, 0))
    return _next_discarder(state), {"discarded": {player: list(thrown)}}


def _move_storm(state: State, move: Move, rng) -> tuple[State, dict]:
    _, tile, victim = move
    card = None
    if victim != -1:
        hand = state.hands[victim]
        card = rng.choice([r for r in range(RESOURCES) for _ in range(hand[r])])
    return move_storm(state, tile, victim, card)


def move_storm(state: State, tile: int, victim: int, card: int | None) -> tuple[State, dict]:
    """Put the storm on `tile` and take `card` (a resource) from `victim` (-1: nobody)."""
    state = replace(state, storm=tile, phase=MAIN if state.rolled else ROLL, to_move=state.current)
    happened: dict = {"storm_to": tile, "victim": victim}
    if victim != -1 and card is not None:
        state = _pay(state, victim, one_of(card))
        state = _give(state, state.current, one_of(card))
        happened["stolen"] = card
    return state, happened


# --- charts


def _play_chart(state: State, move: Move, rng) -> tuple[State, dict]:
    name = move[1]
    kind = CHART_NAMES.index(name)
    player = state.current
    state = replace(
        state,
        charts=_set(state.charts, player, _set(state.charts[player], kind, state.charts[player][kind] - 1)),
        played_chart=True,
    )
    happened: dict = {"played": name}
    if kind == CAPTAIN:
        state = replace(state, captains=_set(state.captains, player, state.captains[player] + 1), phase=STORM)
        state = _update_awards(state)
    elif kind == TRAILBLAZER:
        free = min(2, TRAIL_PIECES - trails(state, player))
        state = replace(state, phase=FREE_TRAILS, free_trails=free)
    elif kind == BOUNTY:
        gain = add(one_of(move[2]), one_of(move[3]))
        state = _give(state, player, gain)
        happened["gains"] = {player: list(gain)}
    elif kind == EMBARGO:
        state, taken = _embargo(state, move[2])
        happened["taken"] = taken
        happened["resource"] = move[2]
    return state, happened


def _embargo(state: State, resource: int) -> tuple[State, dict[int, int]]:
    """Every other player hands over all their cards of `resource`."""
    taken: dict[int, int] = {}
    for p in range(state.players):
        if p != state.current and state.hands[p][resource]:
            count = state.hands[p][resource]
            taken[p] = count
            state = _pay(state, p, one_of(resource, count))
            state = _give(state, state.current, one_of(resource, count))
    return state, taken


def _skip(state: State, move: Move, rng) -> tuple[State, dict]:
    """Stop placing free trails."""
    return replace(state, phase=MAIN if state.rolled else ROLL, free_trails=0), {}


# --- trading


def _bank_trade(state: State, move: Move, rng) -> tuple[State, dict]:
    _, give, get = move
    player = state.current
    rate = trade_rate(state, player, give)
    state = _pay(state, player, one_of(give, rate))
    state = _give(state, player, one_of(get))
    return state, {"bank": [give, rate, get]}


def _make_offer(state: State, move: Move, rng) -> tuple[State, dict]:
    """Offer a trade to everyone; they answer in turn round the table."""
    _, give, get = move
    state = replace(
        state,
        offer=(give, get),
        answers=(-1,) * state.players,
        offers_made=state.offers_made + 1,
        phase=ANSWER,
    )
    return _next_answerer(state), {"offer": [list(give), list(get)]}


def _next_answerer(state: State) -> State:
    for i in range(1, state.players):
        player = (state.current + i) % state.players
        if state.answers[player] == -1:
            return replace(state, to_move=player)
    if 1 in state.answers:
        return replace(state, phase=PARTNER, to_move=state.current)
    return replace(state, phase=MAIN, to_move=state.current, offer=None)


def _answer(state: State, move: Move, rng) -> tuple[State, dict]:
    player = state.to_move
    said_yes = move[0] == "yes"
    state = replace(state, answers=_set(state.answers, player, 1 if said_yes else 0))
    return _next_answerer(state), {"answer": player, "yes": said_yes}


def _pick_partner(state: State, move: Move, rng) -> tuple[State, dict]:
    partner = move[1]
    give, get = state.offer
    state = _pay(state, state.current, give)
    state = _give(state, partner, give)
    state = _pay(state, partner, get)
    state = _give(state, state.current, get)
    state = replace(state, phase=MAIN, offer=None, answers=(-1,) * state.players)
    return state, {"traded_with": partner, "gave": list(give), "got": list(get)}


def _cancel(state: State, move: Move, rng) -> tuple[State, dict]:
    return replace(state, phase=MAIN, offer=None, answers=(-1,) * state.players), {"cancelled": True}


# --- end of turn


def _end_turn(state: State, move: Move, rng) -> tuple[State, dict]:
    """Charts bought this turn become playable; the next player rolls."""
    player = state.current
    charts = _set(state.charts, player, add(state.charts[player], state.fresh[player]))
    fresh = _set(state.fresh, player, (0,) * CHART_KINDS)
    following = (player + 1) % state.players
    return replace(
        state,
        charts=charts,
        fresh=fresh,
        current=following,
        to_move=following,
        phase=ROLL,
        rolled=False,
        played_chart=False,
        offers_made=0,
        dice=(0, 0),
        turns=state.turns + 1,
    ), {"ended": player}


_HANDLERS = {
    "village": _place_village,
    "trail": _place_trail,
    "town": _build_town,
    "buy": _buy_chart,
    "roll": _roll,
    "discard": _discard,
    "storm": _move_storm,
    "play": _play_chart,
    "skip": _skip,
    "bank": _bank_trade,
    "offer": _make_offer,
    "yes": _answer,
    "no": _answer,
    "partner": _pick_partner,
    "cancel": _cancel,
    "end": _end_turn,
}


# ---------------------------------------------------------------- the playroom contract


class SaltwindRules:
    """The playroom `Rules` contract, for the web routes (search can't play this game)."""

    def to_move(self, state: State) -> int:
        return state.to_move

    def legal_moves(self, state: State) -> list[Move]:
        return legal_moves(state)

    def apply(self, state: State, move: Move) -> State:
        return apply(state, move)

    def winner(self, state: State) -> int | None:
        return state.winner

    def score(self, state: State, player: int) -> float:
        return points(state, player) - max(points(state, p) for p in range(state.players) if p != player)


RULES = SaltwindRules()
