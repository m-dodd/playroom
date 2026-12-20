"""What Clippy sees: the position as numbers, and every move it could make as numbers.

Clippy learns by playing (see train.py), so these features are its eyes and
nothing else: no rule of thumb about what is good, only facts about the
position. Whether a corner with 11 pips is worth a trail is for the net to find out.

Two kinds of numbers come out of `encode`:

* a *state* vector: my cards, my buildings, what each rival shows, the phase;
* an *action* matrix with one row per candidate move: what kind of move it is,
  and the facts that matter to it (the corner's pips, the cards swapped, who
  would be robbed...).

The net scores each row against the state vector. Scoring rows instead of
picking from a fixed list of buttons is what lets one net play every island
(corner numbers differ each game) and make trade offers (too many to list).

Everything is seen from the player to move: rivals come in turn order after me,
so the same net plays every seat.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from functools import cache
from itertools import combinations_with_replacement

import numpy as np

from playroom.games.saltwind.board import LAGOON, PIPS, RESOURCES, Board
from playroom.games.saltwind.rules import (
    ANSWER,
    DISCARD,
    FREE_TRAILS,
    MAIN,
    MAX_OFFERS_PER_TURN,
    PARTNER,
    ROLL,
    SETUP_TRAIL,
    SETUP_VILLAGE,
    STORM,
    TOWN_PIECES,
    TRAIL_COST,
    TRAIL_PIECES,
    VILLAGE_COST,
    VILLAGE_PIECES,
    WIN_POINTS,
    Hand,
    Move,
    State,
    board_of,
    covers,
    legal_moves,
    longest_trail,
    one_of,
    points,
    production,
    public_points,
    subtract,
    towns,
    trade_rate,
    trails,
    villages,
)

PHASES = (SETUP_VILLAGE, SETUP_TRAIL, ROLL, MAIN, DISCARD, STORM, FREE_TRAILS, ANSWER, PARTNER, "over")
KINDS = (
    "roll", "village", "town", "trail", "buy", "captain", "trailblazer", "bounty", "embargo", "bank",
    "offer", "yes", "no", "partner", "cancel", "discard", "storm", "skip", "end",
)  # fmt: skip
KIND_INDEX = {name: i for i, name in enumerate(KINDS)}
MAX_DISCARD_CHOICES = 300  # discards to consider when a 7 halves a big hand

# Column layout of an action row.
_TYPE = 0
_VPIPS = len(KINDS)  # 5: pips per resource at the corner
_TOTAL = _VPIPS + 5
_DISTINCT = _TOTAL + 1
_NEW = _DISTINCT + 1  # 5: resources I make none of that this corner would add
_HARBOR = _NEW + 5  # 6: a harbor here (5 resource kinds, then 3:1)
_EXPAND = _HARBOR + 6
_TRAIL_GAIN = _EXPAND + 1
_TARGET_NEAR = _TRAIL_GAIN + 1
_HAS_TARGET = _TARGET_NEAR + 1
_GIVE = _HAS_TARGET + 1  # 5
_GET = _GIVE + 5  # 5
_RATE = _GET + 5
_TILE_PIPS = _RATE + 1
_MINE_ON_TILE = _TILE_PIPS + 1
_RIVAL_ON_TILE = _MINE_ON_TILE + 1
_VICTIM_HAND = _RIVAL_ON_TILE + 1
_VICTIM_POINTS = _VICTIM_HAND + 1
_NO_VICTIM = _VICTIM_POINTS + 1
_WHO = _NO_VICTIM + 1  # 3: the rival, by turn order after me
_LEAD = _WHO + 3  # how far the rival is ahead of me, in points
_LEFTOVER = _LEAD + 1  # cards left in hand after paying
ACTION_DIM = _LEFTOVER + 1

SEATS_SHOWN = 3  # rivals in the state vector (a three-seat table pads one with zeros)


@dataclass(frozen=True)
class Island:
    """Facts about one island that never change in a game (cached per island)."""

    shape: Board
    vertex_pips: np.ndarray  # (vertices, 5) pips per resource at each corner
    harbor: np.ndarray  # (vertices, 6) which harbor kind touches each corner
    tile_pips: np.ndarray  # (tiles,) pips of each tile
    tile_terrain: np.ndarray  # (tiles,) resource each tile makes, or LAGOON


@cache
def island(hexes: tuple, harbors: tuple) -> Island:
    shape = board_of(hexes)
    vertex_pips = np.zeros((len(shape.vertex_xy), RESOURCES), dtype=np.float32)
    for vertex, tiles in enumerate(shape.vertex_hexes):
        for tile in tiles:
            terrain, number = hexes[tile][2], hexes[tile][3]
            if terrain != LAGOON:
                vertex_pips[vertex, terrain] += PIPS[number]
    harbor = np.zeros((len(shape.vertex_xy), 6), dtype=np.float32)
    for edge, kind in harbors:
        for vertex in shape.edges[edge]:
            harbor[vertex, kind] = 1.0
    tile_terrain = np.array([h[2] for h in hexes])
    tile_pips = np.array([PIPS[h[3]] if h[2] != LAGOON else 0 for h in hexes], dtype=np.float32)
    return Island(shape, vertex_pips, harbor, tile_pips, tile_terrain)


def clear_caches() -> None:
    """Drop per-island caches (training sees thousands of islands)."""
    island.cache_clear()


# ---------------------------------------------------------------- which moves to consider


def candidates(state: State) -> list[Move]:
    """The moves Clippy chooses between: the legal list, plus offers and real discards."""
    if state.phase == DISCARD:
        return _discard_choices(state.hands[state.to_move], state.owed[state.to_move])
    moves = list(legal_moves(state))
    if state.phase == MAIN and state.offers_made < MAX_OFFERS_PER_TURN:
        moves += _offer_choices(state.hands[state.current])
    return moves


def _offer_choices(hand: Hand) -> list[Move]:
    """Swap 1 or 2 of what I hold for 1 or 2 of something else (not 2-for-2)."""
    offers = []
    for give in range(RESOURCES):
        for give_count, get_count in ((1, 1), (2, 1), (1, 2)):
            if hand[give] < give_count:
                continue
            offers += [
                ("offer", one_of(give, give_count), one_of(get, get_count))
                for get in range(RESOURCES)
                if get != give
            ]
    return offers


def _discard_choices(hand: Hand, owed: int) -> list[Move]:
    """Every way to throw away `owed` cards from `hand` (capped, for the very biggest hands)."""
    seen = []
    for combo in combinations_with_replacement(range(RESOURCES), owed):
        thrown = [0] * RESOURCES
        for resource in combo:
            thrown[resource] += 1
        if all(t <= h for t, h in zip(thrown, hand, strict=True)):
            seen.append(("discard", tuple(thrown)))
            if len(seen) >= MAX_DISCARD_CHOICES:
                break
    return seen


# ---------------------------------------------------------------- the state vector


def _rival_block(state: State, rival: int | None) -> list[float]:
    if rival is None:
        return [0.0] * 10
    prod = production(state, rival)
    return [
        1.0,
        public_points(state, rival) / WIN_POINTS,
        sum(state.hands[rival]) / 10,
        villages(state, rival) / VILLAGE_PIECES,
        towns(state, rival) / TOWN_PIECES,
        longest_trail(state, rival) / 10,
        float(state.trail_holder == rival),
        float(state.fleet_holder == rival),
        state.captains[rival] / 3,
        sum(prod) / 30,
    ]


def state_vector(state: State, me: int) -> np.ndarray:
    """The position, as seen by `me`."""
    isl = island(state.hexes, state.harbors)
    players = state.players
    order = [(me + k) % players for k in range(1, players)]
    out: list[float] = []
    # me
    out += [h / 6 for h in state.hands[me]]
    out.append(sum(state.hands[me]) / 10)
    out += [c / 2 for c in state.charts[me]]
    out += [c / 2 for c in state.fresh[me]]
    out += [p / 12 for p in production(state, me)]
    out += [points(state, me) / WIN_POINTS, public_points(state, me) / WIN_POINTS]
    out += [
        (VILLAGE_PIECES - villages(state, me)) / VILLAGE_PIECES,
        (TOWN_PIECES - towns(state, me)) / TOWN_PIECES,
        (TRAIL_PIECES - trails(state, me)) / TRAIL_PIECES,
        longest_trail(state, me) / 10,
        float(state.trail_holder == me),
        float(state.fleet_holder == me),
        state.captains[me] / 3,
    ]
    out += [trade_rate(state, me, r) / 4 for r in range(RESOURCES)]
    # rivals, in turn order after me
    for slot in range(SEATS_SHOWN):
        out += _rival_block(state, order[slot] if slot < len(order) else None)
    # the table
    out += [float(state.phase == name) for name in PHASES]
    out += [float((state.current - me) % players == k) for k in range(4)]
    out += [
        sum(state.dice) / 12 if state.rolled else 0.0,
        float(state.rolled),
        state.offers_made / MAX_OFFERS_PER_TURN,
        state.free_trails / 2,
        (state.owed[me] if state.owed else 0) / 6,
        float(state.played_chart),
        len(state.deck) / 25,
        min(state.turns, 200) / 100,
        isl.tile_pips[state.storm] / 5,
        state.setup_step / 8,
    ]
    out += [(19 - _bank_left(state, r)) / 19 for r in range(RESOURCES)]
    if state.offer is not None:  # what I would receive, and what I would pay
        out += [x / 3 for x in state.offer[0]] + [x / 3 for x in state.offer[1]]
    else:
        out += [0.0] * 10
    return np.array(out, dtype=np.float32)


def _bank_left(state: State, resource: int) -> int:
    return 19 - sum(hand[resource] for hand in state.hands)


STATE_DIM = 35 + 10 * SEATS_SHOWN + len(PHASES) + 4 + 10 + RESOURCES + 10


# ---------------------------------------------------------------- the action matrix


class _Context:
    """Per-position facts that many candidate rows share."""

    def __init__(self, state: State, me: int):
        self.state = state
        self.me = me
        self.isl = island(state.hexes, state.harbors)
        self.shape = self.isl.shape
        self.producing = production(state, me)
        self.hand = state.hands[me]
        self.longest = longest_trail(state, me)
        self.rival_points = {p: public_points(state, p) for p in range(state.players) if p != me}
        self.my_points = points(state, me)

    def corner_pips(self, vertex: int) -> np.ndarray:
        """Pips per resource at a corner, without the tile the storm sits on."""
        pips = self.isl.vertex_pips[vertex].copy()
        storm = self.state.storm
        if vertex in self.shape.hex_vertices[storm]:
            terrain = self.isl.tile_terrain[storm]
            if terrain != LAGOON:
                pips[terrain] -= self.isl.tile_pips[storm]
        return pips

    def is_open(self, vertex: int) -> bool:
        """A village could stand here once a trail arrives."""
        owner = self.state.owner
        return owner[vertex] == -1 and all(owner[n] == -1 for n in self.shape.vertex_neighbours[vertex])

    def in_my_network(self, vertex: int) -> bool:
        s = self.state
        return s.owner[vertex] == self.me or any(
            s.trail[e] == self.me for e in self.shape.vertex_edges[vertex]
        )

    def rel(self, player: int) -> int:
        return (player - self.me) % self.state.players - 1


def _fill_corner(row: np.ndarray, ctx: _Context, vertex: int) -> None:
    pips = ctx.corner_pips(vertex)
    row[_VPIPS : _VPIPS + 5] = pips / 6
    row[_TOTAL] = pips.sum() / 15
    row[_DISTINCT] = (pips > 0).sum() / 3
    for resource in range(RESOURCES):
        if pips[resource] > 0 and ctx.producing[resource] == 0:
            row[_NEW + resource] = 1.0
    row[_HARBOR : _HARBOR + 6] = ctx.isl.harbor[vertex]


def _expansion(ctx: _Context, vertex: int) -> float:
    """Open corners within two sides of this one: room to grow from here."""
    near = set(ctx.shape.vertex_neighbours[vertex])
    two = {m for n in near for m in ctx.shape.vertex_neighbours[n]} - near - {vertex}
    return sum(ctx.is_open(c) and c not in near for c in two) / 6


def _fill_trail(row: np.ndarray, ctx: _Context, edge: int) -> None:
    """A trail: the best corner it leads to (the far end, or one past it), and what it does to my longest trail."""
    state, shape = ctx.state, ctx.shape
    ends = [v for v in shape.edges[edge] if not ctx.in_my_network(v)] or list(shape.edges[edge])
    best: tuple[float, int, bool] | None = None
    for far in ends:
        for corner in (far, *shape.vertex_neighbours[far]):
            if corner in shape.edges[edge] and ctx.in_my_network(corner):
                continue
            if not ctx.is_open(corner):
                continue
            total = float(ctx.corner_pips(corner).sum())
            if best is None or total > best[0]:
                best = (total, corner, corner == far)
    if best is not None:
        _fill_corner(row, ctx, best[1])
        row[_HAS_TARGET] = 1.0
        row[_TARGET_NEAR] = float(best[2])
        row[_EXPAND] = _expansion(ctx, best[1])
    if trails(state, ctx.me):
        longer = longest_trail(
            replace(state, trail=state.trail[:edge] + (ctx.me,) + state.trail[edge + 1 :]), ctx.me
        )
        row[_TRAIL_GAIN] = (longer - ctx.longest) / 3


def _leftover(ctx: _Context, cost: Hand) -> float:
    return sum(subtract(ctx.hand, cost)) / 10 if covers(ctx.hand, cost) else 0.0


def _fill_storm(row: np.ndarray, ctx: _Context, tile: int, victim: int) -> None:
    state = ctx.state
    row[_TILE_PIPS] = ctx.isl.tile_pips[tile] / 5
    terrain = ctx.isl.tile_terrain[tile]
    if terrain != LAGOON:
        row[_GET + terrain] = 1.0
    mine = rivals = 0.0
    for vertex in ctx.shape.hex_vertices[tile]:
        who = state.owner[vertex]
        if who == -1:
            continue
        size = 2 if state.town[vertex] else 1
        if who == ctx.me:
            mine += size
        else:
            rivals += size * (1 + ctx.rival_points[who] / WIN_POINTS)
    row[_MINE_ON_TILE] = mine / 4
    row[_RIVAL_ON_TILE] = rivals / 6
    if victim == -1:
        row[_NO_VICTIM] = 1.0
    else:
        row[_VICTIM_HAND] = sum(state.hands[victim]) / 10
        row[_VICTIM_POINTS] = ctx.rival_points[victim] / WIN_POINTS
        _fill_who(row, ctx, victim)


def _fill_who(row: np.ndarray, ctx: _Context, rival: int) -> None:
    slot = ctx.rel(rival)
    if 0 <= slot < 3:
        row[_WHO + slot] = 1.0
    row[_LEAD] = (ctx.rival_points[rival] - ctx.my_points) / WIN_POINTS


def _fill_row(row: np.ndarray, ctx: _Context, move: Move) -> None:
    kind = move[0]
    if kind == "play":
        kind = move[1]
    row[KIND_INDEX[kind]] = 1.0
    if kind in ("village", "town"):
        _fill_corner(row, ctx, move[1])
        row[_EXPAND] = _expansion(ctx, move[1]) if kind == "village" else 0.0
        row[_LEFTOVER] = _leftover(ctx, VILLAGE_COST if kind == "village" else (0, 0, 0, 2, 3))
    elif kind == "trail":
        _fill_trail(row, ctx, move[1])
        row[_LEFTOVER] = _leftover(ctx, TRAIL_COST) if ctx.state.phase == MAIN else 0.0
    elif kind == "buy":
        row[_LEFTOVER] = _leftover(ctx, (0, 0, 1, 1, 1))
    elif kind == "bank":
        row[_GIVE + move[1]] = 1.0
        row[_GET + move[2]] = 1.0
        row[_RATE] = trade_rate(ctx.state, ctx.me, move[1]) / 4
    elif kind == "offer":
        row[_GIVE : _GIVE + 5] = [x / 2 for x in move[1]]
        row[_GET : _GET + 5] = [x / 2 for x in move[2]]
    elif kind == "bounty":
        row[_GET + move[2]] += 0.5
        row[_GET + move[3]] += 0.5
    elif kind == "embargo":
        row[_GET + move[2]] = 1.0
        others = sum(ctx.state.hands[p][move[2]] for p in ctx.rival_points)
        row[_VICTIM_HAND] = others / 10
    elif kind == "discard":
        row[_GIVE : _GIVE + 5] = [x / 6 for x in move[1]]
        row[_GET : _GET + 5] = [(h - x) / 6 for h, x in zip(ctx.hand, move[1], strict=True)]
    elif kind == "storm":
        _fill_storm(row, ctx, move[1], move[2])
    elif kind == "partner":
        _fill_who(row, ctx, move[1])
        row[_VICTIM_HAND] = sum(ctx.state.hands[move[1]]) / 10
        row[_VICTIM_POINTS] = ctx.rival_points[move[1]] / WIN_POINTS


def encode(state: State, moves: list[Move] | None = None) -> tuple[np.ndarray, np.ndarray, list[Move]]:
    """(state vector, one row per candidate move, the moves) for whoever is to move."""
    me = state.to_move
    moves = candidates(state) if moves is None else moves
    ctx = _Context(state, me)
    rows = np.zeros((len(moves), ACTION_DIM), dtype=np.float32)
    for row, move in zip(rows, moves, strict=True):
        _fill_row(row, ctx, move)
    return state_vector(state, me), rows, moves
