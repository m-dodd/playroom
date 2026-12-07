"""Computer opponents.

Nine levels, so a child can climb one step at a time (see LEVELS):

    Chick              random moves
    Turtle..Puppy      rule players: they know one, two, then three tricks
    Bunny, Fox..Lion   reinforcement-learning players: the same value net at
                       different stages of self-play training, with more or
                       less look-ahead
    Dragon             a classic alpha-beta search; for a game with no hidden
                       information, search (not CFR) is the right tool for best play

Each level scores roughly 0.6-0.8 against the one below it (pockets-ladder).
"""

from __future__ import annotations

import math
import random
import time
from dataclasses import dataclass
from functools import cache
from pathlib import Path

import numpy as np

from pockets.game import STORE, State, board_is_over, play, pockets_in_danger, step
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
# Beginner players: simple rules a child learns one at a time
# --------------------------------------------------------------------------


class RandomPlayer:
    """Picks any legal pocket. The very first rung of the ladder."""

    def choose(self, state: State) -> int:
        """Uniform random legal move."""
        return random.choice(state.legal_moves())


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


# --------------------------------------------------------------------------
# Reinforcement-learning players
# --------------------------------------------------------------------------


class NetPlayer:
    """Plays from a learned value net, optionally with a shallow search (course chapter 7).

    Four knobs set the strength:
        net           which checkpoint: early.npz (300 games) or final.npz (30,000)
        search_depth  1 = score each move's result with the net (the training
                      policy without epsilon); 4 = look 4 moves ahead first
        temperature   0 = always the best-looking move; > 0 = sample moves,
                      better ones more often (feels human rather than robotic)
        mistake_rate  chance of playing a random pocket instead: epsilon from
                      training (course chapter 4), here used to weaken on purpose
    """

    def __init__(
        self, net: ValueNet, search_depth: int = 1, temperature: float = 0.0, mistake_rate: float = 0.0
    ) -> None:
        """Wrap a trained net; see the class docstring for the knobs."""
        self.net = net
        self.search_depth = search_depth
        self.temperature = temperature
        self.mistake_rate = mistake_rate

    def choose(self, state: State) -> int:
        """Pick a pocket for the player to move: score every legal move, take the best (or sample)."""
        moves = ordered_moves(state.board, state.to_move)
        if len(moves) == 1:
            return moves[0]
        if random.random() < self.mistake_rate:
            return random.choice(moves)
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

    Scores are in [-1, 1]. At temperature 0.15 (Bunny), a move scoring 0.3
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
    """A difficulty the player can pick, weakest first in LEVELS."""

    key: str
    name: str
    blurb: str


# Score of each level against the one before it, from `pockets-ladder`
# (200 games a pairing, seats swapped): 0.69, 0.81, 0.71, 0.56, 0.64, 0.63, 0.63.
LEVELS = [
    Level("chick", "Chick", "Picks any pocket."),
    Level("bunny", "Bunny", "Just learning. Makes lots of mistakes."),
    Level("turtle", "Turtle", "Always takes a free turn."),
    Level("kitty", "Kitty", "Takes free turns and loves to steal."),
    Level("puppy", "Puppy", "Steals, and guards its own rocks too."),
    Level("fox", "Fox", "Has played 30,000 games."),
    Level("owl", "Owl", "Thinks 2 moves ahead."),
    Level("lion", "Lion", "Thinks 4 moves ahead."),
    Level("dragon", "Dragon", "Thinks very far ahead. Good luck!"),
]
LEVEL_KEYS = [level.key for level in LEVELS]


def build_player(level: str, perfect_seconds: float = 1.5):
    """Make the opponent for a difficulty level (the ladder makes its own copies).

    chick   any legal pocket
    bunny   early.npz (game 300), 1-move look-ahead, temperature 0.15
    turtle  rule player: free turns
    kitty   rule player: free turns, steals
    puppy   rule player: free turns, steals, guards
    fox     final.npz, 1-move look-ahead, greedy
    owl     final.npz, 2-move alpha-beta
    lion    final.npz, 4-move alpha-beta
    dragon  no net: deep alpha-beta on the store difference
    """
    if level == "chick":
        return RandomPlayer()
    if level == "bunny":
        return NetPlayer(ValueNet.load(WEIGHTS_DIR / "early.npz"), search_depth=1, temperature=0.15)
    if level == "turtle":
        return RulePlayer(free_turns=True)
    if level == "kitty":
        return RulePlayer(free_turns=True, steals=True)
    if level == "puppy":
        return RulePlayer(free_turns=True, steals=True, guard=True)
    if level in ("fox", "owl", "lion"):
        depth = {"fox": 1, "owl": 2, "lion": 4}[level]
        return NetPlayer(ValueNet.load(WEIGHTS_DIR / "final.npz"), search_depth=depth)
    if level == "dragon":
        return PerfectPlayer(time_budget_seconds=perfect_seconds)
    raise ValueError(f"unknown level {level!r}")


@cache
def get_player(level: str) -> RandomPlayer | RulePlayer | NetPlayer | PerfectPlayer:
    """The game's opponent for a level, built once and then reused.

    This is where the game loads the trained nets: the first time someone
    picks a level, its weights are read from disk.
    """
    return build_player(level)
