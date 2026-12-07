"""Game-tree search that works for any game in the playroom.

Negamax alpha-beta with a transposition table, plus iterative deepening for
"think for N seconds". This is the classic way to play a perfect-information
game well, and the engine behind every computer opponent above beginner level.
Sutton & Barto call it decision-time planning (§8.8) with heuristic search (§8.9).

Three ideas, each a few lines below:

negamax     Every value is from the point of view of the player to move, so
            one "take the max" covers both players. When the turn passes, the
            child's value is negated: my gain is your loss (zero-sum).
            When the same player moves again (a free turn in Pockets), it is
            not negated.
alpha-beta  Stop exploring a move once it is clear the opponent would never
            allow it. Same answer as plain minimax, far fewer positions.
table       Remember positions already searched (they recur through different
            move orders), and try their best move first next time.
"""

from __future__ import annotations

import math
import random
import time
from collections.abc import Callable, Hashable
from typing import Any

from playroom.core.game import DRAW, Rules

WIN = 1_000_000.0  # outranks any score a game's `score` can give

# (state, player) -> value for `player`. Defaults to rules.score; Pockets'
# learned players pass the trained value net instead.
Evaluator = Callable[[Any, int], float]

EXACT, LOWER, UPPER = 0, 1, 2  # what a table entry's value means


class OutOfTime(Exception):
    """Raised inside a search when its deadline passes."""


class Search:
    """Alpha-beta search over any `Rules`."""

    def __init__(self, rules: Rules, evaluate: Evaluator | None = None, vary: bool = True) -> None:
        """Search `rules`, scoring positions at the depth limit with `evaluate`.

        vary: shuffle the first move list, so when several moves are equally
        good a different one is played each game (children notice repeats).
        """
        self.rules = rules
        self.evaluate = evaluate or rules.score
        self.vary = vary
        self.table: dict[Hashable, tuple[int, float, int, Any]] = {}
        self.deadline = math.inf
        self.nodes = 0

    # ------------------------------------------------------------------ entry points

    def move_values(self, state: Any, depth: int) -> list[tuple[Any, float]]:
        """Every legal move with its exact value, `depth` moves deep.

        No pruning across root moves, so the values can be compared (softmax
        players need that). Slower than `best_move`.
        """
        player = self.rules.to_move(state)
        values = []
        for move in self.rules.legal_moves(state):
            child = self.rules.apply(state, move)
            values.append((move, self._child_value(child, player, depth - 1, -math.inf, math.inf, ply=1)))
        return values

    def best_move(self, state: Any, depth: int) -> tuple[Any, float]:
        """The best move `depth` moves deep, and its value for the player to move."""
        player = self.rules.to_move(state)
        moves = list(self.rules.legal_moves(state))
        if self.vary:
            random.shuffle(moves)  # ties go to whichever comes first: now a random one
        moves = self._ordered(state, moves)
        best_move, best_value, alpha = moves[0], -math.inf, -math.inf
        for move in moves:
            child = self.rules.apply(state, move)
            value = self._child_value(child, player, depth - 1, alpha, math.inf, ply=1)
            if value > best_value:
                best_move, best_value = move, value
            alpha = max(alpha, value)
        self.table[state] = (depth, best_value, EXACT, best_move)
        return best_move, best_value

    def deepen(self, state: Any, seconds: float, max_depth: int = 60) -> Any:
        """Iterative deepening: search 1, 2, 3... moves deep until time runs out.

        Each finished depth's best move is kept; the table makes every new
        round faster, because last round's best moves are tried first.
        """
        self.deadline = time.perf_counter() + seconds
        best_move = None
        try:
            for depth in range(1, max_depth + 1):
                best_move, value = self.best_move(state, depth)
                if abs(value) >= WIN / 2:
                    break  # a forced win or loss is already found; deeper changes nothing
        except OutOfTime:
            pass
        finally:
            self.deadline = math.inf
        return best_move if best_move is not None else self.rules.legal_moves(state)[0]

    # ------------------------------------------------------------------ the search itself

    def _child_value(self, child: Any, player: int, depth: int, alpha: float, beta: float, ply: int) -> float:
        """Value of `child` for `player`, who just moved. The negamax sign rule lives here."""
        if self.rules.to_move(child) == player:
            # Same player moves again: same point of view, same window.
            return self._negamax(child, depth, alpha, beta, ply)
        # The turn passed: their best is my worst. Flip the value and the window.
        return -self._negamax(child, depth, -beta, -alpha, ply)

    def _negamax(self, state: Any, depth: int, alpha: float, beta: float, ply: int) -> float:
        """Value of `state` for the player to move, looking `depth` moves ahead."""
        self._tick()
        player = self.rules.to_move(state)
        result = self.rules.winner(state)
        if result is not None:
            return self._final_value(state, player, result, ply)
        if depth <= 0:
            return self.evaluate(state, player)

        original_alpha = alpha
        entry = self.table.get(state)
        if entry is not None and entry[0] >= depth:
            _, value, kind, _ = entry
            if kind == EXACT:
                return value
            if kind == LOWER:
                alpha = max(alpha, value)
            else:
                beta = min(beta, value)
            if alpha >= beta:
                return value

        best_value, best_move = -math.inf, None
        for move in self._ordered(state, self.rules.legal_moves(state)):
            child = self.rules.apply(state, move)
            value = self._child_value(child, player, depth - 1, alpha, beta, ply + 1)
            if value > best_value:
                best_value, best_move = value, move
            alpha = max(alpha, value)
            if alpha >= beta:
                break  # the opponent will never let the game get here

        kind = LOWER if best_value >= beta else UPPER if best_value <= original_alpha else EXACT
        self.table[state] = (depth, best_value, kind, best_move)
        return best_value

    def _final_value(self, state: Any, player: int, result: int, ply: int) -> float:
        """A finished game. Wins sooner and by more beat wins later and by less."""
        if result == DRAW:
            return 0.0
        margin = self.rules.score(state, player)
        if result == player:
            return WIN - ply + margin
        return -WIN + ply + margin

    def _ordered(self, state: Any, moves: Any) -> list:
        """The game's move order, but last search's best move first."""
        moves = list(moves)
        entry = self.table.get(state)
        if entry is not None and entry[3] in moves:
            moves.remove(entry[3])
            moves.insert(0, entry[3])
        return moves

    def _tick(self) -> None:
        """Count a position; every 1,024 check the clock (checking every time is slow)."""
        self.nodes += 1
        if self.nodes & 1023 == 0 and time.perf_counter() > self.deadline:
            raise OutOfTime
