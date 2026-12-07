"""Computer players that work for any game in the playroom.

Every player has one method, `choose(state) -> move`. That is the whole
interface: the server, the ladder and the training loops only ever call it.

    RandomPlayer       any legal move: the bottom rung of every ladder
    SearchPlayer       looks a fixed number of moves ahead
    DeepSearchPlayer   looks as far ahead as its thinking time allows

Each game adds its own beginner players (rule players that know a trick or
two) and, for Pockets, players driven by a learned value net.
"""

from __future__ import annotations

import math
import random
from typing import Any, Protocol

from playroom.core.game import Rules
from playroom.core.search import Evaluator, Search


class Player(Protocol):
    """Anything that can pick a move."""

    def choose(self, state: Any) -> Any:
        """The move to play in `state` (the game must not be over)."""
        ...


class RandomPlayer:
    """Picks any legal move."""

    def __init__(self, rules: Rules) -> None:
        """Play `rules` at random."""
        self.rules = rules

    def choose(self, state: Any) -> Any:
        """A uniformly random legal move."""
        return random.choice(list(self.rules.legal_moves(state)))


class SloppyPlayer:
    """Plays like another player, but sometimes picks any legal move instead.

    The simplest way to make an opponent weaker in small, even steps: a
    player that is 30% sloppy is somewhere between itself and a coin toss.
    """

    def __init__(self, rules: Rules, player: Player, mistake_rate: float) -> None:
        """Play like `player`, except a `mistake_rate` share of moves are random."""
        self.rules = rules
        self.player = player
        self.mistake_rate = mistake_rate

    def choose(self, state: Any) -> Any:
        """Usually the wrapped player's move; now and then a random one."""
        if random.random() < self.mistake_rate:
            return random.choice(list(self.rules.legal_moves(state)))
        return self.player.choose(state)


class SearchPlayer:
    """Looks `depth` moves ahead and plays the best-looking move.

    Knobs that set the strength:
        depth         1 = judge each move only by the position it leads to
        evaluate      how positions are judged at the depth limit
                      (default: the game's hand-written score)
        temperature   0 = always the best-looking move; > 0 = sample moves,
                      better ones more often. Feels human, not robotic.
        mistake_rate  chance of a random move instead (epsilon, as in training)
    """

    def __init__(
        self,
        rules: Rules,
        depth: int,
        evaluate: Evaluator | None = None,
        temperature: float = 0.0,
        mistake_rate: float = 0.0,
    ) -> None:
        """See the class docstring for the knobs."""
        self.rules = rules
        self.depth = depth
        self.evaluate = evaluate
        self.temperature = temperature
        self.mistake_rate = mistake_rate

    def choose(self, state: Any) -> Any:
        """Search, then pick: best move, a sampled one, or (rarely) a random one."""
        moves = list(self.rules.legal_moves(state))
        if len(moves) == 1:
            return moves[0]
        if random.random() < self.mistake_rate:
            return random.choice(moves)
        search = Search(self.rules, self.evaluate)  # a fresh table each move keeps memory small
        if self.temperature > 0:
            return softmax_pick(search.move_values(state, self.depth), self.temperature)
        best_move, _ = search.best_move(state, self.depth)
        return best_move


class DeepSearchPlayer:
    """Thinks for a fixed time, searching deeper and deeper (iterative deepening).

    With a good enough `score`, this is the strongest player for any game here:
    late in a game it sees every line to the end.
    """

    def __init__(self, rules: Rules, seconds: float, evaluate: Evaluator | None = None) -> None:
        """Think for `seconds` per move."""
        self.rules = rules
        self.seconds = seconds
        self.evaluate = evaluate

    def choose(self, state: Any) -> Any:
        """The best move found in the time budget."""
        moves = list(self.rules.legal_moves(state))
        if len(moves) == 1:
            return moves[0]
        return Search(self.rules, self.evaluate).deepen(state, self.seconds)


def softmax_pick(move_values: list[tuple[Any, float]], temperature: float) -> Any:
    """Sample a move with probability proportional to exp(value / temperature).

    Sutton & Barto §2.8 / §13.1. Values from a value net are in [-1, 1]: at
    temperature 0.15 a move 0.3 worse than the best is e^2 ~ 7 times less likely.
    A won game (value ~ WIN) is always taken.
    """
    top = max(value for _, value in move_values)  # subtract the max: no overflow, same odds
    weights = [math.exp(max((value - top) / temperature, -700)) for _, value in move_values]
    return random.choices([move for move, _ in move_values], weights=weights)[0]
