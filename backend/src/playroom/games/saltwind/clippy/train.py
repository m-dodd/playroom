"""Teach Clippy by playing: PPO self-play (Schulman et al. 2017).

    uv run --no-sync saltwind-clippy-train --iters 400

Each iteration, worker processes play games with the current net and record
every decision. The learner then nudges the net so moves that worked out
better than expected become likelier (and the value head learns to predict how
a position ends). Clippy starts knowing nothing but the rules (its legal moves).

Some games are Clippy against itself, some against the rule-based players, so
it keeps meeting styles it did not invent. Every few iterations it is tested,
greedy, against three Lions and three Owls.

Needs torch (uv sync --group train). Playing does not: see player.py.
"""

from __future__ import annotations

import argparse
import os
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from loguru import logger

from playroom.games.saltwind.clippy.features import ACTION_DIM, STATE_DIM
from playroom.games.saltwind.clippy.net import HIDDEN, WEIGHTS_DIR, Net, random_weights
from playroom.games.saltwind.clippy.rollout import evaluate, lower_priority, rollout


def build_model():
    import torch
    from torch import nn

    class Model(nn.Module):
        """Same maths as net.Net, with gradients."""

        def __init__(self):
            super().__init__()
            self.s1, self.s2 = nn.Linear(STATE_DIM, HIDDEN), nn.Linear(HIDDEN, HIDDEN)
            self.a = nn.Linear(ACTION_DIM, HIDDEN)
            self.sa = nn.Linear(HIDDEN, HIDDEN, bias=False)
            self.m, self.o = nn.Linear(HIDDEN, 64), nn.Linear(64, 1)
            self.v1, self.v2 = nn.Linear(HIDDEN, 64), nn.Linear(64, 1)

        def forward(self, state, actions, mask):
            e = torch.relu(self.s2(torch.relu(self.s1(state))))
            z = torch.relu(self.a(actions) + self.sa(e).unsqueeze(1))
            logits = self.o(torch.relu(self.m(z))).squeeze(-1).masked_fill(~mask, -1e9)
            value = self.v2(torch.relu(self.v1(e))).squeeze(-1)
            return logits, value

        def export(self) -> dict[str, np.ndarray]:
            out = {}
            for key, layer in (
                ("s1", self.s1),
                ("s2", self.s2),
                ("a", self.a),
                ("sa", self.sa),
                ("m", self.m),
                ("o", self.o),
                ("v1", self.v1),
                ("v2", self.v2),
            ):
                out[f"{key}_w"] = layer.weight.detach().numpy().T.copy()
                if layer.bias is not None:
                    out[f"{key}_b"] = layer.bias.detach().numpy().copy()
            return out

        def load(self, weights: dict[str, np.ndarray]) -> None:
            for key, layer in (
                ("s1", self.s1),
                ("s2", self.s2),
                ("a", self.a),
                ("sa", self.sa),
                ("m", self.m),
                ("o", self.o),
                ("v1", self.v1),
                ("v2", self.v2),
            ):
                layer.weight.data = torch.tensor(weights[f"{key}_w"].T.copy())
                if layer.bias is not None:
                    layer.bias.data = torch.tensor(weights[f"{key}_b"].copy())

    return Model()


def merge(results: list[dict]) -> dict:
    """Join the workers' batches into one."""
    keys = ("states", "rows", "counts", "choice", "logp", "adv", "ret")
    merged = {k: np.concatenate([r[k] for r in results]) for k in keys}
    stats: dict = {}
    for r in results:
        for k, v in r["stats"].items():
            stats[k] = stats.get(k, 0) + v
    merged["stats"] = stats
    return merged


def padded_batches(data: dict, size: int, rng: np.random.Generator):
    """Batches of decisions with a similar number of candidates, padded to the largest."""
    import torch

    counts = data["counts"]
    offsets = np.concatenate([[0], np.cumsum(counts)])
    order = np.argsort(counts, kind="stable")
    chunks = [order[i : i + size] for i in range(0, len(order), size)]
    rng.shuffle(chunks)
    for idx in chunks:
        most = int(counts[idx].max())
        rows = np.zeros((len(idx), most, ACTION_DIM), dtype=np.float32)
        mask = np.zeros((len(idx), most), dtype=bool)
        for i, j in enumerate(idx):
            rows[i, : counts[j]] = data["rows"][offsets[j] : offsets[j + 1]]
            mask[i, : counts[j]] = True
        yield {
            "state": torch.from_numpy(data["states"][idx]),
            "rows": torch.from_numpy(rows),
            "mask": torch.from_numpy(mask),
            "choice": torch.from_numpy(data["choice"][idx]).long(),
            "logp": torch.from_numpy(data["logp"][idx]),
            "adv": torch.from_numpy(data["adv"][idx]),
            "ret": torch.from_numpy(data["ret"][idx]),
        }


def ppo_update(model, optimizer, data: dict, args, entropy_coef: float, rng) -> dict:
    import torch

    adv = data["adv"]
    data["adv"] = (adv - adv.mean()) / (adv.std() + 1e-8)
    totals = {"policy": 0.0, "value": 0.0, "entropy": 0.0, "kl": 0.0, "clipped": 0.0, "n": 0}
    for _ in range(args.epochs):
        for batch in padded_batches(data, args.batch, rng):
            logits, value = model(batch["state"], batch["rows"], batch["mask"])
            logp_all = torch.log_softmax(logits, dim=-1)
            logp = logp_all.gather(1, batch["choice"].unsqueeze(1)).squeeze(1)
            ratio = torch.exp(logp - batch["logp"])
            clipped = torch.clamp(ratio, 1 - args.clip, 1 + args.clip)
            policy_loss = -torch.min(ratio * batch["adv"], clipped * batch["adv"]).mean()
            value_loss = ((value - batch["ret"]) ** 2).mean()
            probs = logp_all.exp()
            entropy = -(probs * logp_all.masked_fill(~batch["mask"], 0)).sum(-1).mean()
            loss = policy_loss + 0.5 * value_loss - entropy_coef * entropy
            optimizer.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 0.5)
            optimizer.step()
            n = len(batch["choice"])
            totals["n"] += n
            totals["policy"] += policy_loss.item() * n
            totals["value"] += value_loss.item() * n
            totals["entropy"] += entropy.item() * n
            totals["kl"] += (batch["logp"] - logp).mean().item() * n
            totals["clipped"] += ((ratio - 1).abs() > args.clip).float().mean().item() * n
    return {k: v / totals["n"] for k, v in totals.items() if k != "n"}


def run_eval(pool, weights, games: int, workers: int, seed: int, levels=("owl", "lion")) -> dict[str, float]:
    per = max(4, games // workers // 4 * 4)
    shares = {}
    for level in levels:
        jobs = [{"weights": weights, "seed": seed + i, "games": per, "level": level} for i in range(workers)]
        results = list(pool.map(evaluate, jobs))
        shares[level] = sum(r["wins"] for r in results) / sum(r["games"] for r in results)
    return shares


def main() -> None:
    import torch

    parser = argparse.ArgumentParser(description="Train Clippy by self-play (PPO).")
    parser.add_argument("--iters", type=int, default=400)
    parser.add_argument("--workers", type=int, default=8)
    parser.add_argument("--games", type=int, default=6, help="games per worker per iteration")
    parser.add_argument(
        "--self-play", type=float, default=0.5, help="share of games Clippy plays only itself"
    )
    parser.add_argument("--shaping", type=float, default=0.05, help="reward per point scored")
    parser.add_argument("--lr", type=float, default=3e-4)
    parser.add_argument("--epochs", type=int, default=3)
    parser.add_argument("--batch", type=int, default=512)
    parser.add_argument("--clip", type=float, default=0.2)
    parser.add_argument("--entropy", type=float, default=0.02)
    parser.add_argument(
        "--entropy-decay",
        type=int,
        default=0,
        help="iterations over which the exploration bonus fades to 15%% (default: the whole run)",
    )
    parser.add_argument("--eval-every", type=int, default=10)
    parser.add_argument("--eval-games", type=int, default=96)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--out", type=Path, default=WEIGHTS_DIR)
    parser.add_argument("--seed", type=int, default=1)
    args = parser.parse_args()

    torch.set_num_threads(6)
    # Workers do tiny matrix products: one thread each, or eight workers fight over the cores.
    for name in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[name] = "1"
    args.out.mkdir(parents=True, exist_ok=True)
    model = build_model()
    optimizer = torch.optim.Adam(model.parameters(), lr=args.lr)
    start = 0
    checkpoint = args.out / "clippy_latest.pt"
    if args.resume and checkpoint.exists():
        saved = torch.load(checkpoint)
        model.load_state_dict(saved["model"])
        optimizer.load_state_dict(saved["optimizer"])
        start = saved["iteration"]
        logger.info(f"resumed at iteration {start}")
    else:
        model.load(random_weights(args.seed))
    rng = np.random.default_rng(args.seed + start)
    started = time.time()

    with ProcessPoolExecutor(args.workers, initializer=lower_priority) as pool:
        for iteration in range(start + 1, start + args.iters + 1):
            weights = model.export()
            jobs = [
                {
                    "weights": weights,
                    "seed": args.seed * 100000 + iteration * 100 + i,
                    "games": args.games,
                    "self_play": args.self_play,
                    "shaping": args.shaping,
                }
                for i in range(args.workers)
            ]
            tick = time.time()
            data = merge(list(pool.map(rollout, jobs)))
            played = time.time() - tick
            entropy_coef = args.entropy * max(
                0.15, 1 - iteration / (args.entropy_decay or start + args.iters)
            )
            losses = ppo_update(model, optimizer, data, args, entropy_coef, rng)
            s = data["stats"]
            bot_share = s["bot_wins"] / max(1, s["bot_games"])
            logger.info(
                f"it {iteration:4d} | {s['games']} games ({played:.0f}s play, {time.time() - tick - played:.0f}s learn) | "
                f"steps {len(data['choice'])} | finished {s['finished']}/{s['games']} | pts {s['points'] / s['games']:.2f} | "
                f"vs bots {bot_share:.2f} | ent {losses['entropy']:.2f} kl {losses['kl']:.4f} val {losses['value']:.3f}"
            )
            latest = model.export()
            Net(latest).save(args.out / "clippy_latest.npz")
            if iteration % 5 == 0:
                torch.save(
                    {
                        "model": model.state_dict(),
                        "optimizer": optimizer.state_dict(),
                        "iteration": iteration,
                    },
                    checkpoint,
                )
            if iteration % args.eval_every == 0:
                shares = run_eval(pool, latest, args.eval_games, args.workers, seed=9_000_000 + iteration)
                logger.info(
                    f"EVAL it {iteration}: "
                    + "  ".join(f"vs 3x {k} {v:.2f}" for k, v in shares.items())
                    + "  (fair 0.25)"
                )
                Net(latest).save(args.out / f"clippy_it{iteration:04d}.npz")
    logger.info(f"done in {(time.time() - started) / 60:.1f} min")


if __name__ == "__main__":
    main()
