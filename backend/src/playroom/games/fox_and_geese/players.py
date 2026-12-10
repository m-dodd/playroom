"""Fox and Geese rule players: the low rungs of the ladder, before search takes over.

A child learns the game in the same order these get better:
the fox learns to jump when it can and keep room to run; the geese learn to
march down together and never leave a goose where the fox can jump it.
"""

from __future__ import annotations

import random

from playroom.core.players import Player
from playroom.games.fox_and_geese.rules import (
    DOWN,
    NEXT,
    POINTS,
    Move,
    State,
    apply,
    fox_freedom,
    fox_moves,
    is_fox_turn,
    legal_moves,
    score,
)


class RulePlayer:
    """Plays by a few simple rules.

    Args:
        careful: the fox keeps the most room to move; the geese never leave a
            goose to be jumped, and pick the move the game's `score` likes best
            (close in from above, leave the fox little room).
    """

    def __init__(self, careful: bool):
        self.careful = careful

    def choose(self, state: State) -> Move:
        if is_fox_turn(state):
            return self._fox(state)
        return self._geese(state)

    def _fox(self, state: State) -> Move:
        """Always jump (the longest jump); otherwise step, to the roomiest point if careful."""
        moves = legal_moves(state)
        jumps = [move for move in moves if len(move) > 2 or _is_jump(move)]
        if jumps:
            return max(jumps, key=len)
        if not self.careful:
            return random.choice(moves)
        return _best(moves, lambda move: fox_freedom(apply(state, move)))

    def _geese(self, state: State) -> Move:
        """March down; if careful, never give the fox a jump, and leave it the least room."""
        moves = legal_moves(state)
        if not self.careful:
            downs = [move for move in moves if NEXT[move[0]][DOWN] == move[1]]
            return random.choice(downs or moves)
        safe = [move for move in moves if not _fox_can_jump(apply(state, move))]
        return _best(safe or moves, lambda move: score(apply(state, move), state.to_move))


def _is_jump(move: Move) -> bool:
    """A two-point fox move that covers two points is a jump."""
    (start_row, start_col), (end_row, end_col) = POINTS[move[0]], POINTS[move[1]]
    return abs(start_row - end_row) + abs(start_col - end_col) == 2


def _fox_can_jump(state: State) -> bool:
    return any(_is_jump(move) for move in fox_moves(state))


def _best(moves: list[Move], value) -> Move:
    """The move with the highest value; ties broken at random."""
    best_value = max(value(move) for move in moves)
    return random.choice([move for move in moves if value(move) == best_value])


class SidePlayer:
    """One player for the fox and another for the geese.

    The geese are the harder side: weak geese lose to any fox, so a level gets
    stronger mostly through its geese, and its fox follows a step behind.
    """

    def __init__(self, fox: Player, geese: Player):
        self.fox = fox
        self.geese = geese

    def choose(self, state: State) -> Move:
        return (self.fox if is_fox_turn(state) else self.geese).choose(state)
