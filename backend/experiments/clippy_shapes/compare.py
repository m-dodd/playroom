"""Does the shape of Clippy's scorer matter? Train each shape the same way and compare.

    cd backend && .venv/Scripts/python.exe experiments/clippy_shapes/compare.py

Every shape starts from scratch and plays the same number of games (updates),
then meets three of each strong animal over the same fresh deals. Weights, logs
and results.md are written beside this file.
"""

from __future__ import annotations

import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from playroom.games.spark_valley.clippy import Net
from playroom.games.spark_valley.clippy_train import versus_animals

HERE = Path(__file__).parent
SHAPES = ("128,128", "128,128,128", "256,256", "128,512,64")
UPDATES = 500  # 72 games each, so 36,000 games
ANIMALS = ("fox", "owl", "lion", "dragon")
GAMES_PER_JOB = 200
JOBS = 6  # 1,200 games per animal: about +-0.015


def train(shape: str, weights: Path, log: Path) -> float:
    """Train one shape; returns the minutes it took."""
    command = [
        sys.executable, "-u", "-m", "playroom.games.spark_valley.clippy_train",
        "--hidden", shape, "--updates", str(UPDATES), "--eval-every", "20", "--save-to", str(weights),
    ]  # fmt: skip
    started = time.time()
    with log.open("w") as out:
        subprocess.run(command, stdout=out, stderr=subprocess.DEVNULL, check=True)
    return (time.time() - started) / 60


def measure(weights: Path) -> list[float]:
    """Win share against three of each animal (0.25 = even)."""
    net = Net.load(weights)
    shares = []
    with ProcessPoolExecutor(JOBS) as pool:
        for animal in ANIMALS:
            jobs = [(net.layers, 900_000 + i * GAMES_PER_JOB, GAMES_PER_JOB, animal) for i in range(JOBS)]
            results = list(pool.map(versus_animals, jobs))
            shares.append(sum(w for w, _ in results) / sum(g for _, g in results))
    return shares


def main() -> None:
    table = HERE / "results.md"
    header = "| layers | parameters | minutes | " + " | ".join(ANIMALS) + " |\n"
    table.write_text(header + "|---" * (3 + len(ANIMALS)) + "|\n")
    for shape in SHAPES:
        name = shape.replace(",", "x")
        weights = HERE / f"{name}.npz"
        minutes = train(shape, weights, HERE / f"{name}.log")
        parameters = sum(w.size + b.size for w, b in Net.load(weights).layers)
        shares = " | ".join(f"{share:.3f}" for share in measure(weights))
        with table.open("a") as out:
            out.write(f"| {name} | {parameters:,} | {minutes:.0f} | {shares} |\n")
        print(f"done {name}", flush=True)


if __name__ == "__main__":
    main()
