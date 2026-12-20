"""How good is Clippy? Clippy against three of each level, in every seat in turn.

    uv run --no-sync python -m playroom.games.saltwind.clippy.arena --games 400
    ... --weights runs/clippy/clippy_it0300.npz --levels owl lion dragon

Four players, so a player no better than the rest wins 0.25. Dice make this
noisy: 400 games give about +-0.04. The last row is Clippy against one
of every style of Lion, which is closer to how you will meet it.
"""

from __future__ import annotations

import argparse
import random
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from playroom.games.saltwind.clippy.features import clear_caches
from playroom.games.saltwind.clippy.player import DEFAULT_WEIGHTS, ClippyPlayer
from playroom.games.saltwind.players import SKILLS, STYLES, IslandPlayer
from playroom.games.saltwind.rules import apply, new_game, points

MAX_MOVES = 20000
CHUNK = 20
LEVELS = ("chick", "turtle", "puppy", "fox", "owl", "lion", "dragon")


def table(args: tuple[str, str, int, int]) -> tuple[str, int, int]:
    """Clippy's wins in `games` games against three rivals; `rivals` is a level, or "mixed"."""
    weights, rivals, games, seed = args
    clippy_net = ClippyPlayer(weights=weights).net
    wins = 0
    for game in range(games):
        number = seed + game
        seat = number % 4
        rng = random.Random(number)
        random.seed(number)
        players = []
        for s in range(4):
            if s == seat:
                players.append(ClippyPlayer(net=clippy_net))
            elif rivals == "mixed":
                players.append(
                    IslandPlayer(SKILLS["lion"], seed=number * 4 + s, style=STYLES[rng.choice(list(STYLES))])
                )
            else:
                players.append(IslandPlayer(SKILLS[rivals], seed=number * 4 + s))
        state = new_game(4, first_player=(number // 4) % 4, shape="wild", seed=number)
        for _ in range(MAX_MOVES):
            if state.winner is not None:
                break
            state = apply(state, players[state.to_move].choose(state))
        winner = state.winner if state.winner is not None else max(range(4), key=lambda p: points(state, p))
        wins += winner == seat
        clear_caches()
    return rivals, wins, games


def main() -> None:
    parser = argparse.ArgumentParser(description="Clippy against three of each level.")
    parser.add_argument("--games", type=int, default=400)
    parser.add_argument("--levels", nargs="*", default=["fox", "owl", "lion", "dragon", "mixed"])
    parser.add_argument("--weights", type=Path, default=DEFAULT_WEIGHTS)
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()
    jobs = [
        (str(args.weights), level, CHUNK, 700000 + start)
        for level in args.levels
        for start in range(0, args.games, CHUNK)
    ]
    totals = {level: [0, 0] for level in args.levels}
    with ProcessPoolExecutor(args.workers) as pool:
        for level, wins, games in pool.map(table, jobs):
            totals[level][0] += wins
            totals[level][1] += games
    print(f"Clippy ({args.weights.name}) vs three of...   win share (fair 0.25)")
    for level, (wins, games) in totals.items():
        label = "one of each Lion style" if level == "mixed" else level
        print(f"{label:>24}  {wins / games:.2f}  ({games} games)")


if __name__ == "__main__":
    main()
