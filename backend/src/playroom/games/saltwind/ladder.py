"""Check Saltwind's levels get harder: each level plays three of the level below.

uv run saltwind-ladder                    # every step, 400 games each
uv run saltwind-ladder --games 2000 --levels owl lion dragon

The shared playroom-ladder is for two seats. Here a level sits at a table of
four with three copies of the level below, in every seat in turn; a level no
better than the others would win a quarter of the games (0.25). Dice make
this noisy: 400 games give about +-0.04.
"""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import pairwise

from playroom.games.saltwind.players import SKILLS, IslandPlayer
from playroom.games.saltwind.rules import apply, new_game, points

MAX_MOVES = 20000  # safety net: a game that never ends counts for the leader on points
CHUNK = 20


def table(args: tuple[str, str, int, int]) -> tuple[str, str, int, int]:
    """Games won by one `high` against three `low`, over `games` games from `seed`."""
    low, high, games, seed = args
    wins = 0
    for game in range(games):
        number = seed + game
        high_seat = number % 4
        seats = [IslandPlayer(SKILLS[high if s == high_seat else low], seed=number * 4 + s) for s in range(4)]
        state = new_game(4, first_player=(number // 4) % 4, shape="wild", seed=number)
        for _ in range(MAX_MOVES):
            if state.winner is not None:
                break
            state = apply(state, seats[state.to_move].choose(state))
        winner = state.winner if state.winner is not None else max(range(4), key=lambda p: points(state, p))
        wins += winner == high_seat
    return low, high, wins, games


def main() -> None:
    parser = argparse.ArgumentParser(description="Check Saltwind's difficulty ladder.")
    parser.add_argument("--games", type=int, default=400)
    parser.add_argument("--levels", nargs="*", default=list(SKILLS))
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()

    pairs = list(pairwise(args.levels))
    jobs = [(low, high, CHUNK, start) for low, high in pairs for start in range(0, args.games, CHUNK)]
    totals = {pair: [0, 0] for pair in pairs}
    with ProcessPoolExecutor(args.workers) as pool:
        for low, high, wins, games in pool.map(table, jobs):
            totals[(low, high)][0] += wins
            totals[(low, high)][1] += games
    print(f"{'level':>8} vs 3x {'below':<8} win share (fair 0.25)")
    for (low, high), (wins, games) in totals.items():
        print(f"{high:>8} vs 3x {low:<8} {wins / games:.2f}  ({games} games)")


if __name__ == "__main__":
    main()
