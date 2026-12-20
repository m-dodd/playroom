"""Playing games for training: Clippy (and rule-based rivals) at a table, recording what Clippy did.

This runs in worker processes with the numpy net, so the learner (torch) can
sit idle-free on the main process. One game gives each learning seat a
trajectory: (state, candidate rows, choice, probability, value, reward) per decision.

Reward, in words: +1 for winning, plus a small amount for every point scored
(and a little taken away for every point lost), so Clippy gets a hint long
before the first win. The points hint can't change which play is best
(it adds up to the same total however you reach it), it only makes learning faster.
"""

from __future__ import annotations

import os
import random
import sys
from dataclasses import dataclass, field

import numpy as np

from playroom.games.saltwind.board import build_board
from playroom.games.saltwind.clippy.features import clear_caches, encode
from playroom.games.saltwind.clippy.net import Net, softmax
from playroom.games.saltwind.players import SKILLS, STYLES, IslandPlayer
from playroom.games.saltwind.rules import apply, board_of, new_game, points

MAX_MOVES = 8000  # a game that has not ended by now counts as no win for anyone
GAMMA = 0.997
LAMBDA = 0.95
# The rule-based rivals Clippy trains against, with how often each is picked.
LEAGUE = (("puppy", 1), ("fox", 2), ("owl", 3), ("lion", 3), ("dragon", 2))


def _forget_islands() -> None:
    """Training sees thousands of islands: drop the per-island caches after each game."""
    clear_caches()
    build_board.cache_clear()
    board_of.cache_clear()


def lower_priority() -> None:
    """Workers run below normal priority so the laptop stays usable."""
    if sys.platform == "win32":
        import ctypes

        ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(), 0x4000)
    else:
        os.nice(10)


@dataclass
class Trajectory:
    states: list = field(default_factory=list)
    rows: list = field(default_factory=list)
    choice: list = field(default_factory=list)
    logp: list = field(default_factory=list)
    value: list = field(default_factory=list)
    reward: list = field(default_factory=list)

    def add_reward(self, amount: float) -> None:
        if self.reward:
            self.reward[-1] += amount


def _bots(kinds: list, rng: random.Random, seed: int) -> dict[int, IslandPlayer]:
    bots = {}
    for seat, kind in enumerate(kinds):
        if kind == "clippy":
            continue
        level, style = kind
        bots[seat] = IslandPlayer(SKILLS[level], seed=seed * 7 + seat, style=STYLES[style])
    return bots


def play_game(
    net: Net,
    seed: int,
    kinds: list,
    learners: set[int],
    shaping: float,
    first: int,
    shape: str,
    rng: random.Random,
    greedy: bool = False,
):
    """One game. `kinds[seat]` is "clippy" or (level, style). Returns (trajectories, final state)."""
    random.seed(seed)
    bots = _bots(kinds, rng, seed)
    state = new_game(len(kinds), first_player=first, shape=shape, seed=seed)
    trajectories = {seat: Trajectory() for seat in learners}
    pending = dict.fromkeys(learners, 0.0)
    for _ in range(MAX_MOVES):
        if state.winner is not None:
            break
        seat = state.to_move
        if seat in bots:
            move = bots[seat].choose(state)
        else:
            state_vec, rows, moves = encode(state)
            if len(moves) == 1:
                move = moves[0]
            else:
                logits, value = net.scores(state_vec, rows)
                probs = softmax(logits)
                index = (
                    int(np.argmax(probs))
                    if greedy
                    else min(int(np.searchsorted(np.cumsum(probs), rng.random())), len(moves) - 1)
                )
                if seat in learners:
                    traj = trajectories[seat]
                    traj.add_reward(pending[seat])
                    pending[seat] = 0.0
                    traj.states.append(state_vec)
                    traj.rows.append(rows)
                    traj.choice.append(index)
                    traj.logp.append(float(np.log(probs[index] + 1e-12)))
                    traj.value.append(value)
                    traj.reward.append(0.0)
                move = moves[index]
        before = {p: points(state, p) for p in learners}
        state = apply(state, move)
        for p in learners:
            pending[p] += shaping * (points(state, p) - before[p])
    for p in learners:
        trajectories[p].add_reward(pending[p] + (1.0 if state.winner == p else 0.0))
    return trajectories, state


def gae(traj: Trajectory) -> tuple[np.ndarray, np.ndarray]:
    """Advantages and returns for one seat's decisions (generalised advantage estimation)."""
    reward = np.array(traj.reward, dtype=np.float32)
    value = np.array(traj.value + [0.0], dtype=np.float32)  # nothing after the game ends
    advantage = np.zeros_like(reward)
    running = 0.0
    for t in range(len(reward) - 1, -1, -1):
        delta = reward[t] + GAMMA * value[t + 1] - value[t]
        running = delta + GAMMA * LAMBDA * running
        advantage[t] = running
    return advantage, advantage + value[:-1]


def _pick_rivals(rng: random.Random, count: int) -> list:
    levels = [name for name, weight in LEAGUE for _ in range(weight)]
    styles = list(STYLES)
    return [(rng.choice(levels), rng.choice(styles)) for _ in range(count)]


def rollout(job: dict) -> dict:
    """Play `games` training games; return flat arrays and a few counts. Run in a worker."""
    net = Net(job["weights"])
    rng = random.Random(job["seed"])
    batch = {k: [] for k in ("states", "rows", "choice", "logp", "adv", "ret", "counts")}
    stats = {
        "games": 0,
        "self_games": 0,
        "bot_games": 0,
        "bot_wins": 0,
        "points": 0.0,
        "moves": 0,
        "finished": 0,
    }
    for g in range(job["games"]):
        seed = job["seed"] * 1000 + g
        players = 3 if rng.random() < 0.25 else 4
        shape = rng.choice(("wild", "wild", "round"))
        first = rng.randrange(players)
        if rng.random() < job["self_play"]:
            kinds, learners = ["clippy"] * players, set(range(players))
            stats["self_games"] += 1
        else:
            learner_count = rng.choice((1, 1, 2))
            learners = set(rng.sample(range(players), learner_count))
            rivals = iter(_pick_rivals(rng, players - learner_count))
            kinds = ["clippy" if s in learners else next(rivals) for s in range(players)]
            stats["bot_games"] += 1
        trajectories, final = play_game(net, seed, kinds, learners, job["shaping"], first, shape, rng)
        stats["games"] += 1
        stats["finished"] += final.winner is not None
        if "clippy" in kinds and kinds.count("clippy") < players:
            stats["bot_wins"] += final.winner in learners
        stats["points"] += sum(points(final, p) for p in learners) / len(learners)
        stats["moves"] += final.turns
        for traj in trajectories.values():
            if not traj.choice:
                continue
            adv, ret = gae(traj)
            batch["states"] += traj.states
            batch["rows"] += traj.rows
            batch["choice"] += traj.choice
            batch["logp"] += traj.logp
            batch["adv"] += adv.tolist()
            batch["ret"] += ret.tolist()
            batch["counts"] += [len(r) for r in traj.rows]
        clear_caches()
        _forget_islands()
    return {
        "states": np.array(batch["states"], dtype=np.float32),
        "rows": np.concatenate(batch["rows"]).astype(np.float32),
        "counts": np.array(batch["counts"], dtype=np.int32),
        "choice": np.array(batch["choice"], dtype=np.int32),
        "logp": np.array(batch["logp"], dtype=np.float32),
        "adv": np.array(batch["adv"], dtype=np.float32),
        "ret": np.array(batch["ret"], dtype=np.float32),
        "stats": stats,
    }


def evaluate(job: dict) -> dict:
    """Greedy Clippy in each seat in turn against three of `level`: wins and games."""
    net = Net(job["weights"])
    rng = random.Random(job["seed"])
    wins = 0
    for g in range(job["games"]):
        seed = job["seed"] * 1000 + g
        seat = g % 4
        kinds = [(job["level"], "balanced")] * 4
        kinds[seat] = "clippy"
        _, final = play_game(net, seed, kinds, {seat}, 0.0, (g // 4) % 4, "wild", rng, greedy=True)
        winner = final.winner if final.winner is not None else max(range(4), key=lambda p: points(final, p))
        wins += winner == seat
        clear_caches()
        _forget_islands()
    return {"level": job["level"], "wins": wins, "games": job["games"]}
