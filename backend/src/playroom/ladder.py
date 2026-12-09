"""Play a game's difficulty levels against each other to check they really get harder.

uv run playroom-ladder pockets              # each level against the one below it
uv run playroom-ladder checkers --games 40 --all   # every pairing (slow at the top)

A good ladder for children climbs in small steps: each level should win
roughly 60-80% against the one before it. Much more and the next level feels
impossible; much less and beating it means little.
"""

from __future__ import annotations

import argparse
import random
from concurrent.futures import ProcessPoolExecutor
from itertools import combinations, pairwise

from loguru import logger

from playroom.core.game import DRAW, GameDefinition
from playroom.games import GAMES

MAX_PLIES = 1000  # safety net against a game that never ends


CHUNK_GAMES = 10  # games per job: a slow pairing spreads over every worker


def match(args: tuple[str, str, str, int, int]) -> tuple[str, str, float, int]:
    """Points scored by level `high` against level `low` (win 1, draw 0.5), and games played."""
    game_key, low, high, games, seed = args
    random.seed(seed)
    game = GAMES[game_key]
    players = {low: game.level(low).build(), high: game.level(high).build()}
    points = 0.0
    for _ in range(games // 2):
        opening = _random_opening(game, plies=game.opening_plies)
        for seats in ((high, low), (low, high)):  # same opening, both seats: fair
            result = _play_out(game, opening, seats, players)
            points += 0.5 if result in (DRAW, None) else 1.0 if seats[result] == high else 0.0
    return low, high, points, 2 * (games // 2)


def _play_out(game: GameDefinition, state, seats: tuple[str, str], players: dict) -> int | None:
    """Play to the end; returns the winner (None if it ran past MAX_PLIES)."""
    rules = game.rules
    for _ in range(MAX_PLIES):
        result = rules.winner(state)
        if result is not None:
            return result
        state = rules.apply(state, players[seats[rules.to_move(state)]].choose(state))
    return None


def _random_opening(game: GameDefinition, plies: int):
    """A start position a couple of random moves in, so deterministic players vary.

    Greedy players always play the same game from the same start; paired
    random openings with seats swapped are a paired experimental design.
    """
    state = game.new_game({})
    for _ in range(plies):
        state = game.rules.apply(state, random.choice(list(game.rules.legal_moves(state))))
    return state


def main() -> None:
    """Run the pairings in parallel and print a table."""
    parser = argparse.ArgumentParser(description="Check a game's difficulty ladder.")
    parser.add_argument("game", choices=sorted(GAMES))
    parser.add_argument("--games", type=int, default=200)
    parser.add_argument("--all", action="store_true", help="every pairing, not just neighbours")
    parser.add_argument("--levels", nargs="*", help="only these levels, in this order")
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()

    keys = args.levels or [level.key for level in GAMES[args.game].levels]
    pairs = list(combinations(keys, 2) if args.all else pairwise(keys))
    jobs = _chunked_jobs(args.game, pairs, args.games)
    totals = {pair: [0.0, 0] for pair in pairs}
    with ProcessPoolExecutor(args.workers) as pool:
        for low, high, points, games in pool.map(match, jobs):
            totals[low, high][0] += points
            totals[low, high][1] += games
    logger.info("score of the stronger level (1.00 = wins every game), {} games each", args.games)
    for (low, high), (points, games) in totals.items():
        print(f"  {high:>8} vs {low:<8} {points / games:5.2f}")


def _chunked_jobs(
    game_key: str, pairs: list[tuple[str, str]], games: int
) -> list[tuple[str, str, str, int, int]]:
    """Split each pairing's games into chunks, each with its own seed, slowest pairings first."""
    jobs = []
    for pair_index, (low, high) in reversed(list(enumerate(pairs))):
        for start in range(0, games, CHUNK_GAMES):
            chunk = min(CHUNK_GAMES, games - start)
            jobs.append((game_key, low, high, chunk, pair_index * 10_000 + start))
    return jobs


if __name__ == "__main__":
    main()
