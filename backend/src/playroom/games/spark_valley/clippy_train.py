"""Train Clippy by self-play with PPO (PyTorch): `uv run --extra train clippy-train --minutes 30`.

Workers play whole games on the CPU with the current net (numpy, fast). In half of
them four copies of Clippy sit at the table, sampling moves from the net's
probabilities; in the rest one Clippy sits with three animals, so he can't drift
into a private language. A seat's *return* is a win (+1) plus a little per town lit.

The learner (torch) then improves two nets from those games:
  * the policy, which scores each legal move, via PPO's clipped objective
    (Schulman et al. 2017): make good moves likelier, but never change a move's
    probability by more than ~20% in one update;
  * a value net V(position) that predicts the return, used as the baseline, so a
    move is judged by "did this go better than usual from here?" (advantage).

Every few updates Clippy (best move, no sampling) plays three Puppies and three
Foxes; the best net so far is saved as plain numpy arrays for the game to use.
"""

from __future__ import annotations

import argparse
import random
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from playroom.games.spark_valley.clippy import (
    HIDDEN_DIMS,
    STATE_DIM,
    WEIGHTS_PATH,
    ClippyPlayer,
    Net,
)
from playroom.games.spark_valley.clippy_model import ClippyBrain, segment_log_softmax
from playroom.games.spark_valley.players import SKILLS, GridPlayer
from playroom.games.spark_valley.rules import State as GameState
from playroom.games.spark_valley.rules import apply, new_game

TRAINING_ANIMALS = ("kitty", "puppy", "fox", "owl")
WIN_REWARD = 1.0
LIT_REWARD = 0.05  # per town lit: a little signal even in a game he didn't win
ENTROPY_BONUS = 0.01
LEARNING_RATE = 3e-4
CLIP = 0.2  # PPO: the most a move's probability may change per update, as a ratio
EPOCHS = 4
MINIBATCHES = 4
VALUE_WEIGHT = 0.5
GAMES_PER_WORKER = 12
WORKERS = 6
MAX_MOVES = 5000


def _scores(state: GameState) -> list[float]:
    """Each seat's return for the finished game."""
    return [
        LIT_REWARD * state.lit[s] + (WIN_REWARD if state.winner == s else 0.0) for s in range(state.players)
    ]


def _play_training_game(net: Net, seed: int) -> list[dict]:
    """One game; returns one record per Clippy seat's decisions (rows, choice, log-prob, return)."""
    rng = random.Random(seed)
    players = rng.choice((3, 4)) if rng.random() < 0.3 else 4
    state = new_game(players, first_player=rng.randrange(players), seed=seed)
    clippy_seats = list(range(players)) if rng.random() < 0.5 else [rng.randrange(players)]
    seats: dict[int, ClippyPlayer | GridPlayer] = {}
    for seat in range(players):
        if seat in clippy_seats:
            seats[seat] = ClippyPlayer(net, explore=True, seed=seed * 7 + seat)
        else:
            seats[seat] = GridPlayer(SKILLS[rng.choice(TRAINING_ANIMALS)], seed=seed * 7 + seat)
    decisions: dict[int, list[tuple[np.ndarray, int, float]]] = {seat: [] for seat in clippy_seats}
    for _ in range(MAX_MOVES):
        if state.winner is not None:
            break
        seat = state.to_move
        player = seats[seat]
        if isinstance(player, ClippyPlayer):
            move, inputs, index, log_prob = player.decide(state)
            decisions[seat].append((inputs, index, log_prob))
        else:
            move = player.choose(state)
        state = apply(state, move)
    returns = _scores(state)
    return [{"decisions": decisions[s], "ret": returns[s]} for s in clippy_seats]


def collect(args: tuple[list[tuple[np.ndarray, np.ndarray]], int, int]) -> dict[str, np.ndarray]:
    """Play games with the net; return every decision flattened into arrays (rows, segment lengths...)."""
    layers, seed, games = args
    net = Net(layers)
    rows, lengths, chosen, log_probs, returns = [], [], [], [], []
    for game in range(games):
        for record in _play_training_game(net, seed + game):
            for inputs, index, log_prob in record["decisions"]:
                rows.append(inputs)
                lengths.append(len(inputs))
                chosen.append(index)
                log_probs.append(log_prob)
                returns.append(record["ret"])
    return {
        "rows": np.concatenate(rows).astype(np.float32),
        "lengths": np.array(lengths, dtype=np.int64),
        "chosen": np.array(chosen, dtype=np.int64),
        "log_probs": np.array(log_probs, dtype=np.float32),
        "returns": np.array(returns, dtype=np.float32),
    }


def versus_animals(args: tuple[list[tuple[np.ndarray, np.ndarray]], int, int, str]) -> tuple[int, int]:
    """Clippy (best move, no sampling) against three copies of an animal: games won, games."""
    layers, seed, games, animal = args
    net = Net(layers)
    wins = 0
    for game in range(games):
        number = seed + game
        clippy_seat = number % 4
        seats = {s: GridPlayer(SKILLS[animal], seed=number * 4 + s) for s in range(4) if s != clippy_seat}
        seats[clippy_seat] = ClippyPlayer(net)
        state = new_game(4, first_player=(number // 4) % 4, seed=number)
        for _ in range(MAX_MOVES):
            if state.winner is not None:
                break
            state = apply(state, seats[state.to_move].choose(state))
        wins += state.winner == clippy_seat
    return wins, games


def evaluate(pool: ProcessPoolExecutor, net: Net, animal: str, games: int, seed: int) -> float:
    """Clippy's win share against three of `animal` (0.25 = no better than them)."""
    chunk = games // WORKERS
    jobs = [(net.layers, seed + i * chunk, chunk, animal) for i in range(WORKERS)]
    results = list(pool.map(versus_animals, jobs))
    return sum(w for w, _ in results) / sum(g for _, g in results)


# ---------------------------------------------------------------- the learner (torch)


def _merge(batches: list[dict[str, np.ndarray]]) -> dict[str, np.ndarray]:
    return {key: np.concatenate([b[key] for b in batches]) for key in batches[0]}


def ppo_update(brain: ClippyBrain, optimiser, data: dict[str, np.ndarray]) -> tuple[float, float]:
    """Several epochs of PPO over one batch of games. Returns (policy loss, value loss) of the last step."""
    import torch

    rows = torch.from_numpy(data["rows"])
    lengths = data["lengths"]
    starts = np.concatenate([[0], np.cumsum(lengths)[:-1]])
    chosen_rows = starts + data["chosen"]
    returns = torch.from_numpy(data["returns"])
    old_log_probs = torch.from_numpy(data["log_probs"])
    state_rows = rows[torch.from_numpy(chosen_rows)][:, :STATE_DIM]
    with torch.no_grad():
        advantages = returns - brain.position_value(state_rows)
        advantages = (advantages - advantages.mean()) / (advantages.std() + 1e-6)
    count = len(lengths)
    policy_loss = value_loss = 0.0
    for _ in range(EPOCHS):
        order = np.random.permutation(count)
        for chunk in np.array_split(order, MINIBATCHES):
            chunk.sort()
            seg_lengths = lengths[chunk]
            offsets = np.repeat(
                starts[chunk] - np.concatenate([[0], np.cumsum(seg_lengths)[:-1]]), seg_lengths
            )
            row_ids = torch.from_numpy(offsets + np.arange(seg_lengths.sum()))
            segment_ids = torch.repeat_interleave(torch.arange(len(chunk)), torch.from_numpy(seg_lengths))
            scores = brain.move_scores(rows[row_ids])
            log_all = segment_log_softmax(scores, segment_ids, len(chunk))
            local_starts = np.concatenate([[0], np.cumsum(seg_lengths)[:-1]])
            picked = torch.from_numpy(local_starts + data["chosen"][chunk])
            log_prob = log_all[picked]
            entropy = -torch.zeros(len(chunk)).index_add(0, segment_ids, log_all.exp() * log_all)
            ratio = (log_prob - old_log_probs[chunk]).exp()
            advantage = advantages[chunk]
            surrogate = torch.minimum(ratio * advantage, ratio.clamp(1 - CLIP, 1 + CLIP) * advantage)
            predicted = brain.position_value(state_rows[chunk])
            value_error = ((predicted - returns[chunk]) ** 2).mean()
            loss = -surrogate.mean() + VALUE_WEIGHT * value_error - ENTROPY_BONUS * entropy.mean()
            optimiser.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(brain.parameters(), 0.5)
            optimiser.step()
            policy_loss, value_loss = float(-surrogate.mean().detach()), float(value_error.detach())
    return policy_loss, value_loss


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Train Clippy, Spark Valley's learning player (needs torch)."
    )
    parser.add_argument("--minutes", type=float, default=30)
    parser.add_argument(
        "--eval-every", type=int, default=20, help="updates between checks against the animals"
    )
    parser.add_argument("--eval-games", type=int, default=240)
    parser.add_argument("--resume", action="store_true", help="start from the saved weights")
    parser.add_argument("--save-to", default=str(WEIGHTS_PATH))
    parser.add_argument(
        "--hidden", default=",".join(map(str, HIDDEN_DIMS)), help="layer sizes, e.g. 128,128,128"
    )
    parser.add_argument("--updates", type=int, help="stop after this many updates (instead of --minutes)")
    args = parser.parse_args()

    import torch

    torch.set_num_threads(2)
    torch.manual_seed(1)
    brain = ClippyBrain(tuple(int(size) for size in args.hidden.split(",")))
    if args.resume:
        brain.load_numpy_net(Net.load())
    optimiser = torch.optim.Adam(brain.parameters(), lr=LEARNING_RATE)
    started = time.time()
    best = -1.0
    update = 0
    with ProcessPoolExecutor(WORKERS) as pool:
        while update < args.updates if args.updates else time.time() - started < args.minutes * 60:
            update += 1
            net = brain.to_numpy_net()
            seed = 1_000_000 + update * WORKERS * GAMES_PER_WORKER
            jobs = [(net.layers, seed + i * GAMES_PER_WORKER, GAMES_PER_WORKER) for i in range(WORKERS)]
            data = _merge(list(pool.map(collect, jobs)))
            ppo_update(brain, optimiser, data)
            if update % args.eval_every == 0:
                net = brain.to_numpy_net()
                fox = evaluate(pool, net, "fox", args.eval_games, seed=50_000)
                puppy = evaluate(pool, net, "puppy", args.eval_games, seed=60_000)
                mark = ""
                if fox + puppy > best:
                    best = fox + puppy
                    net.save(Path(args.save_to))
                    mark = " saved"
                minutes = (time.time() - started) / 60
                print(
                    f"update {update} ({minutes:.1f} min): vs 3 puppy {puppy:.2f}, vs 3 fox {fox:.2f}{mark}",
                    flush=True,
                )


if __name__ == "__main__":
    main()
