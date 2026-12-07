"""Pockets' own computer players. The shared ones live in playroom.core.players.

RulePlayer      knows one, two or three of the tricks the helpers teach
net_evaluator   turns the trained value net into a position judge, so the
                shared SearchPlayer becomes a reinforcement-learning player
"""

from __future__ import annotations

import random
from functools import cache
from pathlib import Path

import numpy as np

from playroom.games.pockets.net import ValueNet, features
from playroom.games.pockets.rules import State, play, pockets_in_danger

WEIGHTS_DIR = Path(__file__).parent / "weights"


class RulePlayer:
    """Knows a trick or two, and otherwise plays any pocket.

    These are the tricks the game's helpers teach, so each level is beaten by
    the next thing a child learns:
        free turns  play a pocket whose last rock lands in the store
        steals      play the pocket that steals the most rocks
        guard       move rocks out of a pocket the opponent could steal

    Free turns are played nearest-the-store first: playing a far one first
    would drop a rock into the near one and spoil it.
    """

    def __init__(self, free_turns: bool = True, steals: bool = False, guard: bool = False) -> None:
        """Choose which tricks this player knows."""
        self.free_turns = free_turns
        self.steals = steals
        self.guard = guard

    def choose(self, state: State) -> int:
        """The first trick that applies, else a random move."""
        moves = state.legal_moves()
        results = {pocket: play(state, pocket) for pocket in moves}
        if self.free_turns:
            free = [p for p in moves if results[p].extra_turn]
            if free:
                return max(free, key=lambda p: p % 7)  # nearest the store first
        if self.steals:
            steals = [p for p in moves if results[p].capture]
            if steals:
                return max(steals, key=lambda p: results[p].capture["rocks"])
        if self.guard:
            in_danger = {spot["pocket"] for spot in pockets_in_danger(state)}
            rescues = [p for p in moves if p in in_danger]
            if rescues:
                return max(rescues, key=lambda p: state.board[p])  # save the biggest pile
        return random.choice(moves)


@cache
def load_net(name: str) -> ValueNet:
    """A trained checkpoint from weights/: "early" (game 300) or "final" (game 30,000)."""
    return ValueNet.load(WEIGHTS_DIR / f"{name}.npz")


def net_evaluator(net: ValueNet):
    """The learned V(s) as a search evaluator (course chapter 7).

    The shared search asks "how good is this position for `player`?" where it
    stops looking ahead. A hand-written answer would be the store difference;
    here the net answers instead. This is the TD-Gammon / AlphaZero pattern:
    a learned evaluation at the edge of a search (Sutton & Barto §8.8-8.9).
    The net scores from the mover's side, so flip it for the other player.
    """

    def evaluate(state: State, player: int) -> float:
        inputs = features(np.array([state.board]), np.array([state.to_move]))
        value = float(net.value(inputs)[0])
        return value if player == state.to_move else -value

    return evaluate
