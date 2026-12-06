"""Play the difficulty levels against each other to check they really get harder.

uv run pockets-ladder --games 40
"""

from __future__ import annotations

import argparse
import random
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations

from loguru import logger

from pockets.agents import WEIGHTS_DIR, NetPlayer, PerfectPlayer
from pockets.game import new_game, play, winner
from pockets.net import ValueNet

LEVEL_ORDER = ["random", "easy", "medium", "hard", "perfect"]


class RandomPlayer:
    """Picks any legal pocket: the floor of the ladder."""

    def choose(self, state) -> int:
        """Uniform random legal move."""
        return random.choice(state.legal_moves())


def build_player(level: str, perfect_seconds: float):
    """The same opponents the game uses, with a configurable Perfect time budget."""
    if level == "random":
        return RandomPlayer()
    if level == "easy":
        return NetPlayer(ValueNet.load(WEIGHTS_DIR / "early.npz"), search_depth=1, temperature=0.15)
    if level == "medium":
        return NetPlayer(ValueNet.load(WEIGHTS_DIR / "final.npz"), search_depth=1)
    if level == "hard":
        return NetPlayer(ValueNet.load(WEIGHTS_DIR / "final.npz"), search_depth=4)
    return PerfectPlayer(time_budget_seconds=perfect_seconds)


def match(args: tuple[str, str, int, float, int]) -> tuple[str, str, float]:
    """Points scored by the stronger-listed level `high` against `low` over `games`."""
    low, high, games, perfect_seconds, seed = args
    random.seed(seed)
    players = {low: build_player(low, perfect_seconds), high: build_player(high, perfect_seconds)}
    points = 0.0
    for _ in range(games // 2):
        opening = _random_opening(plies=2)
        for seats in ((high, low), (low, high)):  # same opening, both seats: fair
            state = opening
            while not state.is_over:
                state = play(state, players[seats[state.to_move]].choose(state)).state
            result = winner(state)
            points += 0.5 if result == -1 else 1.0 if seats[result] == high else 0.0
    return low, high, points / (2 * (games // 2))


def _random_opening(plies: int):
    """A start position a couple of random moves in, so deterministic players vary."""
    state = new_game(4, 0)
    for _ in range(plies):
        state = play(state, random.choice(state.legal_moves())).state
    return state


def main() -> None:
    """Run every pairing in parallel and print a table."""
    parser = argparse.ArgumentParser(description="Check the difficulty ladder.")
    parser.add_argument("--games", type=int, default=40)
    parser.add_argument("--perfect-seconds", type=float, default=0.3)
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()

    jobs = [
        (low, high, args.games, args.perfect_seconds, i)
        for i, (low, high) in enumerate(combinations(LEVEL_ORDER, 2))
    ]
    with ProcessPoolExecutor(args.workers) as pool:
        results = list(pool.map(match, jobs))
    logger.info("score of the stronger level (1.00 = wins every game), {} games each", args.games)
    for low, high, score in results:
        print(f"  {high:>8} vs {low:<8} {score:5.2f}")


if __name__ == "__main__":
    main()
