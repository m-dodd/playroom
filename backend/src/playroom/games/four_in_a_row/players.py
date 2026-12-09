"""Four in a Row's beginner players. The stronger ones are the shared search players.

A RulePlayer narrows its choices through a funnel of tricks, then picks at
random from whatever is left. The tricks are the ones the helpers teach:
make four when you can, block their four, don't give them a four by filling
the cell under it, and play near the middle.
"""

from __future__ import annotations

import random

from playroom.games.four_in_a_row.rules import (
    COLS,
    State,
    drop,
    legal_moves,
    winning_columns,
)


class RulePlayer:
    """Plays by a few simple rules of thumb."""

    def __init__(
        self, win: bool = True, block: bool = False, safe: bool = False, middle: bool = False
    ) -> None:
        """Choose which tricks this player knows.

        win     make four in a row when it can
        block   drop where the other player would make four
        safe    don't drop under a cell where they would make four
        middle  prefer columns near the middle
        """
        self.win = win
        self.block = block
        self.safe = safe
        self.middle = middle

    def choose(self, state: State) -> int:
        """Narrow the columns trick by trick, then pick one at random."""
        me, them = state.to_move, 1 - state.to_move
        candidates = legal_moves(state)
        if self.win and (wins := winning_columns(state, me)):
            return random.choice(wins)
        if self.block and (blocks := winning_columns(state, them)):
            return random.choice(blocks)
        if self.safe:
            candidates = _keep_best(candidates, lambda column: not _sets_them_up(state, column))
        if self.middle:
            candidates = _keep_best(candidates, lambda column: -abs(column - COLS // 2))
        return random.choice(candidates)


def _keep_best(moves: list, rating) -> list:
    """The moves that rate highest (all of them, if they all rate the same)."""
    best = max(rating(move) for move in moves)
    return [move for move in moves if rating(move) == best]


def _sets_them_up(state: State, column: int) -> bool:
    """After this drop, could the other player make four straight away?"""
    after = drop(state, column)
    return bool(winning_columns(after, after.to_move))
