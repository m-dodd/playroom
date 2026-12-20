"""Clippy as a player: the trained net, picking moves."""

from __future__ import annotations

import random
from pathlib import Path

import numpy as np

from playroom.games.saltwind.clippy.features import encode
from playroom.games.saltwind.clippy.net import WEIGHTS_DIR, Net, softmax
from playroom.games.saltwind.rules import Move, State, is_legal, legal_moves

DEFAULT_WEIGHTS = WEIGHTS_DIR / "clippy.npz"


class ClippyPlayer:
    """Plays the move its net likes best (or samples, with a temperature, to vary its play)."""

    def __init__(
        self,
        net: Net | None = None,
        weights: Path | str | None = None,
        temperature: float = 0.0,
        seed: int | None = None,
    ):
        self.net = net or Net.load(weights or DEFAULT_WEIGHTS)
        self.temperature = temperature
        self.rng = random.Random(seed)

    def choose(self, state: State) -> Move:
        state_vec, rows, moves = encode(state)
        if len(moves) == 1:
            return moves[0]
        logits, _ = self.net.scores(state_vec, rows)
        if self.temperature > 0:
            probs = softmax(logits / self.temperature)
            index = int(np.searchsorted(np.cumsum(probs), self.rng.random()))
            move = moves[min(index, len(moves) - 1)]
        else:
            move = moves[int(np.argmax(logits))]
        return move if is_legal(state, move) else legal_moves(state)[0]
