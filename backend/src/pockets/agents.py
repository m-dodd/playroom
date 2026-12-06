"""Computer opponents.

Easy, Medium and Hard are reinforcement-learning players: the same value net
at different stages of self-play training, with more or less look-ahead.
Perfect is a classic alpha-beta search; for a game with no hidden
information, search (not CFR) is the right tool for best play.
"""

from __future__ import annotations

import math
import random
import time
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import numpy as np

from pockets.game import STORE, State, board_is_over, step
from pockets.net import ValueNet, features

WEIGHTS_DIR = Path(__file__).parent / "weights"
WIN_SCORE = 1000.0


def ordered_moves(board: tuple[int, ...], player: int) -> list[int]:
    """Legal pockets, free-turn moves first (they make alpha-beta prune far more)."""
    start = 0 if player == 0 else 7
    store = STORE[player]
    moves = [i for i in range(start, start + 6) if board[i]]
    moves.sort(key=lambda i: 0 if i + board[i] == store else 1)
    return moves


def final_margin(board: tuple[int, ...], player: int) -> int:
    """Store difference from `player`'s point of view."""
    return board[STORE[player]] - board[STORE[1 - player]]


# --------------------------------------------------------------------------
# Reinforcement-learning players
# --------------------------------------------------------------------------


class NetPlayer:
    """Plays from a learned value net, optionally with a shallow search (course chapter 7).

    Three knobs set the strength:
        net           which checkpoint: early.npz (300 games) or final.npz (30,000)
        search_depth  1 = score each move's result with the net (the training
                      policy without epsilon); 4 = look 4 moves ahead first
        temperature   0 = always the best-looking move; > 0 = sample moves,
                      better ones more often (feels human rather than robotic)
    """

    def __init__(self, net: ValueNet, search_depth: int = 1, temperature: float = 0.0) -> None:
        """Wrap a trained net; see the class docstring for the knobs."""
        self.net = net
        self.search_depth = search_depth
        self.temperature = temperature

    def choose(self, state: State) -> int:
        """Pick a pocket for the player to move: score every legal move, take the best (or sample)."""
        moves = ordered_moves(state.board, state.to_move)
        if len(moves) == 1:
            return moves[0]
        scores = [self._score_move(state.board, state.to_move, m) for m in moves]
        if self.temperature > 0:
            return _softmax_pick(moves, scores, self.temperature)
        return moves[int(np.argmax(scores))]

    def _score_move(self, board: tuple[int, ...], player: int, pocket: int) -> float:
        """Value of playing `pocket`, from the mover's side.

        Same zero-sum sign rule as training (train._child_values): the search
        returns value for whoever moves next in the child, so keep it after a
        free turn and negate it when the turn passes.
        """
        child, next_player = step(board, player, pocket)
        value = self._search(child, next_player, self.search_depth - 1, -math.inf, math.inf)
        return value if next_player == player else -value

    def _search(self, board: tuple[int, ...], player: int, depth: int, alpha: float, beta: float) -> float:
        """Negamax alpha-beta with the learned net scoring the positions at the depth limit.

        Negamax: every value is from the side of the player to move, so one
        "maximise" covers both players. Alpha-beta: stop exploring a position
        once it is clear the opponent would never let the game reach it.
        This is "a learned evaluation at the edge of a search", the TD-Gammon /
        AlphaZero pattern (Sutton & Barto §8.8-8.9).

        Args:
            board, player: the position and who is to move.
            depth: moves left to look ahead.
            alpha: the best value the mover is already sure of elsewhere.
            beta: the most the opponent will allow (beyond it, they avoid this line).

        Returns:
            Value for `player`: exact (+1/0/-1) if the game is over, else best over moves.
        """
        if board_is_over(board):
            return _terminal_value(board, player)
        if depth <= 0:
            return self._leaf_value(board, player)  # stop looking ahead: ask the net
        best = -math.inf
        for pocket in ordered_moves(board, player):
            child, next_player = step(board, player, pocket)
            if next_player == player:
                # Free turn: still my move, same point of view, same window.
                value = self._search(child, next_player, depth - 1, alpha, beta)
            else:
                # Opponent's move: their best is my worst; flip the value and the window.
                value = -self._search(child, next_player, depth - 1, -beta, -alpha)
            best = max(best, value)
            alpha = max(alpha, value)
            if alpha >= beta:
                break  # the opponent will steer away from this line; skip the other moves
        return best

    def _leaf_value(self, board: tuple[int, ...], player: int) -> float:
        """Net value in [-1, 1] for the player to move: the learned V(s) at work."""
        inputs = features(np.array([board]), np.array([player]))
        return float(self.net.value(inputs)[0])


def _terminal_value(board: tuple[int, ...], player: int) -> float:
    """Exact result once the game is over: +1 win, -1 loss, 0 tie (net scale)."""
    margin = final_margin(board, player)
    return 1.0 if margin > 0 else -1.0 if margin < 0 else 0.0


def _softmax_pick(moves: list[int], scores: list[float], temperature: float) -> int:
    """Sample a move with probability proportional to exp(score / temperature).

    Scores are in [-1, 1]. At temperature 0.15 (Easy), a move scoring 0.3
    below the best is e^2 ~ 7 times less likely: mostly sensible, sometimes silly.
    """
    top = max(scores)  # subtract the max before exp: avoids overflow, same probabilities
    weights = [math.exp((s - top) / temperature) for s in scores]
    return random.choices(moves, weights=weights)[0]


# --------------------------------------------------------------------------
# Perfect player: iterative-deepening alpha-beta
# --------------------------------------------------------------------------


class PerfectPlayer:
    """Deep alpha-beta search on the store difference.

    Searches deeper and deeper until the time budget runs out. Late in the
    game it reaches the end of every line and plays provably best moves.
    """

    def __init__(self, time_budget_seconds: float = 1.5) -> None:
        self.time_budget = time_budget_seconds

    def choose(self, state: State) -> int:
        """Pick the best pocket found within the time budget."""
        moves = ordered_moves(state.board, state.to_move)
        if len(moves) == 1:
            return moves[0]
        deadline = time.perf_counter() + self.time_budget
        table: dict = {}
        best_move = moves[0]
        for depth in range(2, 60):
            try:
                best_move, best_value = self._root(state, moves, depth, table, deadline)
            except _OutOfTime:
                break
            moves.remove(best_move)
            moves.insert(0, best_move)  # search the last best move first next time
            if abs(best_value) >= WIN_SCORE:  # result already decided
                break
        return best_move

    def _root(
        self, state: State, moves: list[int], depth: int, table: dict, deadline: float
    ) -> tuple[int, float]:
        """Search every root move to `depth`; returns (best move, its value)."""
        self._deadline = deadline
        self._nodes = 0
        player = state.to_move
        best_move, best_value = moves[0], -math.inf
        alpha = -math.inf
        for pocket in moves:
            child, next_player = step(state.board, player, pocket)
            if next_player == player:
                value = self._search(child, next_player, depth - 1, alpha, math.inf, table)
            else:
                value = -self._search(child, next_player, depth - 1, -math.inf, -alpha, table)
            if value > best_value:
                best_move, best_value = pocket, value
            alpha = max(alpha, value)
        return best_move, best_value

    def _search(
        self, board: tuple[int, ...], player: int, depth: int, alpha: float, beta: float, table: dict
    ) -> float:
        """Negamax alpha-beta with a transposition table. Fused for speed."""
        self._nodes += 1
        if self._nodes & 1023 == 0 and time.perf_counter() > self._deadline:
            raise _OutOfTime

        total = sum(board)
        own, other = board[STORE[player]], board[STORE[1 - player]]
        if own + other == total:
            return _decided_value(own - other)
        # More than half the rocks banked: the result can no longer change.
        if 2 * own > total or 2 * other > total:
            return _decided_value(own - other)
        if depth <= 0:
            return float(own - other)

        key = (board, player)
        entry = table.get(key)
        if entry is not None and entry[0] >= depth:
            _, stored_value, bound = entry
            if bound == 0:
                return stored_value
            if bound > 0:
                alpha = max(alpha, stored_value)
            else:
                beta = min(beta, stored_value)
            if alpha >= beta:
                return stored_value

        original_alpha = alpha
        best = -math.inf
        for pocket in ordered_moves(board, player):
            child, next_player = step(board, player, pocket)
            if next_player == player:
                value = self._search(child, next_player, depth - 1, alpha, beta, table)
            else:
                value = -self._search(child, next_player, depth - 1, -beta, -alpha, table)
            best = max(best, value)
            alpha = max(alpha, best)
            if alpha >= beta:
                break

        # bound: 0 exact, +1 lower bound (cut-off), -1 upper bound (no move raised alpha)
        bound = 1 if best >= beta else -1 if best <= original_alpha else 0
        table[key] = (depth, best, bound)
        return best


def _decided_value(margin: int) -> float:
    """A finished (or mathematically decided) game outranks any heuristic score."""
    if margin > 0:
        return WIN_SCORE + margin
    if margin < 0:
        return -WIN_SCORE + margin
    return 0.0


class _OutOfTime(Exception):
    """Raised inside the search when the time budget is spent."""


# --------------------------------------------------------------------------
# Levels
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class Level:
    """A difficulty the player can pick."""

    key: str
    name: str
    blurb: str


LEVELS = [
    Level("easy", "Easy", "Just learning. Makes lots of mistakes."),
    Level("medium", "Medium", "Has played thousands of games."),
    Level("hard", "Hard", "Thinks a few moves ahead."),
    Level("perfect", "Perfect", "Thinks very far ahead. Good luck!"),
]


@cache
def get_player(level: str) -> NetPlayer | PerfectPlayer:
    """Build (once, then cached) the opponent for a difficulty level.

    This is where the game loads the trained nets: the first time someone
    picks a level, its weights are read from disk.

        easy     early.npz (game 300), 1-move look-ahead, temperature 0.15
        medium   final.npz,            1-move look-ahead, greedy
        hard     final.npz,            4-move alpha-beta, greedy
        perfect  no net: deep alpha-beta on the store difference
    """
    if level == "easy":
        return NetPlayer(ValueNet.load(WEIGHTS_DIR / "early.npz"), search_depth=1, temperature=0.15)
    if level == "medium":
        return NetPlayer(ValueNet.load(WEIGHTS_DIR / "final.npz"), search_depth=1)
    if level == "hard":
        return NetPlayer(ValueNet.load(WEIGHTS_DIR / "final.npz"), search_depth=4)
    if level == "perfect":
        return PerfectPlayer()
    raise ValueError(f"unknown level {level!r}")
