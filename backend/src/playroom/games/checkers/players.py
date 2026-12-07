"""Checkers' beginner players. The stronger ones are the shared search players.

A RulePlayer narrows its choices through a funnel of tricks, then picks at
random from whatever is left. Each level knows one more trick, and they are
the tricks the helpers teach: take the biggest jump, get a king, don't leave a
piece where it can be jumped.
"""

from __future__ import annotations

import random

from playroom.games.checkers.rules import (
    State,
    apply_move,
    is_jump,
    jumped_squares,
    legal_moves,
    was_crowned,
)


class RulePlayer:
    """Plays by a few simple rules of thumb."""

    def __init__(self, big_jumps: bool = True, crowns: bool = False, safety: bool = False) -> None:
        """Choose which tricks this player knows.

        big_jumps  when it can jump, take the jump that captures the most
        crowns     move a man onto the far row when it can
        safety     avoid moves that leave a piece to be jumped
        """
        self.big_jumps = big_jumps
        self.crowns = crowns
        self.safety = safety

    def choose(self, state: State) -> tuple[int, ...]:
        """Narrow the moves trick by trick, then pick one at random."""
        candidates = list(legal_moves(state))
        if self.big_jumps:
            candidates = _keep_best(candidates, lambda move: len(jumped_squares(move)))
        if self.crowns:
            candidates = _keep_best(candidates, lambda move: was_crowned(state, move))
        if self.safety:
            candidates = _keep_best(candidates, lambda move: not _gives_a_jump(state, move))
        return random.choice(candidates)


def _keep_best(moves: list, rating) -> list:
    """The moves that rate highest (all of them, if they all rate the same)."""
    best = max(rating(move) for move in moves)
    return [move for move in moves if rating(move) == best]


def _gives_a_jump(state: State, move: tuple[int, ...]) -> bool:
    """After this move, could the opponent jump something?"""
    after = apply_move(state, move)
    return any(is_jump(reply) for reply in legal_moves(after))
