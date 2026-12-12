"""Clippy: Spark Valley's reinforcement-learning player.

Unlike the nine animals, Clippy has no rules of thumb. He sees plain facts about
the position and about each legal move (what a station burns, what a town costs,
how much money he has...) and a small neural net turns those numbers into a score
for every move. He learned what the numbers mean by playing thousands of games
against himself and the animals, nudging the net towards moves that led to wins
(policy gradient, "REINFORCE": Sutton & Barto ch. 13). Training is in clippy_train.py.

    state facts (34) + move facts (34) --> two hidden layers (128 each) --> one score per move
    the scores go through a softmax: a probability for each legal move

No deep-learning framework, like Pockets' net: it is tiny and the backprop is a few lines.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import cache
from itertools import pairwise
from pathlib import Path

import numpy as np

from playroom.games.spark_valley.board import VALLEY
from playroom.games.spark_valley.rules import (
    AUCTION,
    FUEL,
    FUEL_KINDS,
    STATIONS,
    WIND,
    Move,
    State,
    end_towns,
    fuel_price,
    legal_moves,
    slot_price,
    station_capacity,
    towns_of,
    wiring_costs,
)

STATE_DIM = 34
MOVE_DIM = 34
INPUT_DIM = STATE_DIM + MOVE_DIM
HIDDEN_DIMS = (128, 128)
WEIGHTS_PATH = Path(__file__).parent / "weights" / "clippy.npz"
BID_RAISES = (1, 2, 3, 4, 6, 8, 12, 20)  # Clippy considers raising by these, and all-in
MOVE_TYPES = ("pick", "pass", "bid", "fold", "buy", "city", "done")


@dataclass
class Context:
    """Facts about the seat to move, worked out once per decision."""

    seat: int
    money: int
    towns: int
    capacity: int
    held: tuple[int, ...]
    needed: list[int]  # fuel each of its stations burns in one run, per kind
    costs: dict[int, int]  # towns it could wire, with the price


def _context(state: State) -> Context:
    seat = state.to_move
    needed = [0] * FUEL_KINDS
    for number in state.stations[seat]:
        kind, burn, _ = STATIONS[number]
        if kind != WIND:
            needed[kind] += burn
    costs = wiring_costs(state, seat) if state.phase == "wiring" else {}
    return Context(
        seat=seat,
        money=state.money[seat],
        towns=len(towns_of(state, seat)),
        capacity=station_capacity(state.stations[seat]),
        held=state.fuel[seat],
        needed=needed,
        costs=costs,
    )


def state_features(state: State, ctx: Context) -> np.ndarray:
    """Plain numbers about the position, from the mover's side, each roughly 0-1."""
    seat = ctx.seat
    rivals = [s for s in range(state.players) if s != seat]
    rival_towns = [len(towns_of(state, s)) for s in rivals]
    rival_capacity = [station_capacity(state.stations[s]) for s in rivals]
    end = end_towns(state)
    features = np.zeros(STATE_DIM, dtype=np.float32)
    if state.phase == AUCTION:
        features[1 if state.station else 0] = 1.0
    else:
        features[2 if state.phase == FUEL else 3] = 1.0
    can_light = min(ctx.towns, ctx.capacity)
    features[4:12] = (
        state.round / 15,
        state.step - 1,
        ctx.money / 100,
        ctx.towns / end,
        ctx.capacity / end,
        can_light / end,
        len(state.stations[seat]) / 3,
        state.order.index(seat) / (state.players - 1),
    )
    features[12:17] = (
        max(rival_towns) / end,
        max(rival_capacity) / end,
        sum(state.money[s] for s in rivals) / len(rivals) / 100,
        (ctx.towns - max(rival_towns)) / 5,
        (ctx.capacity - max(rival_capacity)) / 5,
    )
    for kind in range(FUEL_KINDS):
        price = fuel_price(state, kind, 1)
        features[17 + kind] = ctx.held[kind] / 6
        features[21 + kind] = (price or 0) / 16
        features[25 + kind] = state.stock[kind] / 24
        features[29 + kind] = ctx.needed[kind] / 6
    features[33] = max([ctx.towns, *rival_towns]) / end
    return features


def _station_block(features: np.ndarray, state: State, ctx: Context, number: int, price: int) -> None:
    """Facts about a station and what buying it at `price` would do."""
    kind, burn, lights = STATIONS[number]
    after = sorted((*state.stations[ctx.seat], number))[-3:]
    new_capacity = station_capacity(tuple(after))
    features[7] = number / 50
    features[8 + kind] = 1.0  # 8-12: coal, oil, junk, atoms, wind
    features[13] = burn / 3
    features[14] = lights / 7
    features[15] = price / 50
    features[16] = price / max(ctx.money, 1)
    features[17] = new_capacity / 13
    features[18] = (new_capacity - ctx.capacity) / 7
    features[19] = (min(new_capacity, ctx.towns + 2) - min(ctx.capacity, ctx.towns + 2)) / 3


def move_features(state: State, ctx: Context, move: Move) -> np.ndarray:
    """Plain numbers about one legal move."""
    features = np.zeros(MOVE_DIM, dtype=np.float32)
    name = move[0]
    features[MOVE_TYPES.index(name)] = 1.0
    if name == "pick":
        _station_block(features, state, ctx, move[1], move[1])
    elif name in ("bid", "fold"):
        price = move[1] if name == "bid" else state.bid
        _station_block(features, state, ctx, state.station, price)
        features[20] = state.bid / 50
        features[21] = len([s for s in state.ring if s != state.bidder]) / 3
    elif name == "buy":
        kind, count = move[1], move[2]
        cost = fuel_price(state, kind, count) or 0
        features[22 + kind] = 1.0
        features[26] = count / 6
        features[27] = cost / 30
        features[28] = cost / max(ctx.money, 1)
        features[29] = max(0, ctx.needed[kind] - ctx.held[kind]) / 6
    elif name == "city":
        town = move[1]
        cost = ctx.costs[town]
        free_neighbours = sum(
            1 for other, _ in VALLEY.neighbours[town] if slot_price(state, other) is not None
        )
        features[30] = cost / 40
        features[31] = cost / max(ctx.money, 1)
        features[32] = free_neighbours / 5
        features[33] = 1.0 if ctx.towns == 0 else 0.0
    return features


def candidate_moves(state: State) -> list[Move]:
    """The legal moves Clippy weighs (a few bid raises instead of every amount)."""
    moves = legal_moves(state)
    if not (state.phase == AUCTION and state.station):
        return moves
    wanted = {state.bid + raise_by for raise_by in BID_RAISES} | {state.money[state.to_move]}
    return [m for m in moves if m[0] == "fold" or m[1] in wanted]


def build_inputs(state: State, moves: list[Move]) -> np.ndarray:
    """One row per candidate move: the state facts followed by that move's facts."""
    ctx = _context(state)
    shared = state_features(state, ctx)
    rows = np.empty((len(moves), INPUT_DIM), dtype=np.float32)
    rows[:, :STATE_DIM] = shared
    for row, move in enumerate(moves):
        rows[row, STATE_DIM:] = move_features(state, ctx, move)
    return rows


# ---------------------------------------------------------------- the net


@dataclass
class Net:
    """A small scorer: facts in, one score per move out (ReLU layers, then a single output).

    Trained with PyTorch (clippy_train.py) but played with plain numpy, so the game
    server doesn't need torch.
    """

    layers: list[tuple[np.ndarray, np.ndarray]]  # (weights, bias) per layer

    @classmethod
    def fresh(cls, seed: int = 0, hidden: tuple[int, ...] = HIDDEN_DIMS) -> Net:
        rng = np.random.default_rng(seed)
        sizes = (INPUT_DIM, *hidden, 1)
        layers = [
            ((rng.standard_normal((a, b)) * np.sqrt(2 / a)).astype(np.float32), np.zeros(b, dtype=np.float32))
            for a, b in pairwise(sizes)
        ]
        layers[-1] = (layers[-1][0] * 0.05, layers[-1][1])  # start near "all moves equal"
        return cls(layers)

    def scores(self, inputs: np.ndarray) -> np.ndarray:
        """A score for each row (each candidate move)."""
        x = inputs
        for number, (weights, bias) in enumerate(self.layers):
            x = x @ weights + bias
            if number < len(self.layers) - 1:
                x = np.maximum(x, 0.0)
        return x[:, 0]

    def save(self, path: Path = WEIGHTS_PATH) -> None:
        arrays = {}
        for number, (weights, bias) in enumerate(self.layers):
            arrays[f"w{number}"] = weights
            arrays[f"b{number}"] = bias
        np.savez(path, **arrays)

    @classmethod
    def load(cls, path: Path = WEIGHTS_PATH) -> Net:
        data = np.load(path)
        count = len([key for key in data.files if key.startswith("w")])
        return cls([(data[f"w{n}"], data[f"b{n}"]) for n in range(count)])


def softmax(scores: np.ndarray) -> np.ndarray:
    shifted = np.exp(scores - scores.max())
    return shifted / shifted.sum()


class ClippyPlayer:
    """Plays the move the net likes best (or samples from its probabilities when training)."""

    def __init__(self, net: Net, explore: bool = False, seed: int | None = None) -> None:
        self.net = net
        self.explore = explore
        self.rng = np.random.default_rng(seed)

    def decide(self, state: State) -> tuple[Move, np.ndarray, int, float]:
        """The move, the inputs it was chosen from, its row, and its probability (training needs all four)."""
        moves = candidate_moves(state)
        inputs = build_inputs(state, moves)
        probabilities = softmax(self.net.scores(inputs))
        index = (
            int(self.rng.choice(len(moves), p=probabilities)) if self.explore else int(probabilities.argmax())
        )
        return moves[index], inputs, index, float(np.log(probabilities[index] + 1e-12))

    def choose(self, state: State) -> Move:
        """The move this player makes in `state`."""
        return self.decide(state)[0]


@cache
def trained_net() -> Net:
    """The net that ships with the game."""
    return Net.load()


def clippy() -> ClippyPlayer:
    """Clippy, as the levels list builds him."""
    return ClippyPlayer(trained_net())
