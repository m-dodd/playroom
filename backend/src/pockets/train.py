"""Teach the value net by self-play with TD(lambda) (Sutton 1988; TD-Gammon style).

The net plays both sides. After each game every position gets a lambda-return
target: a blend of what the net thought one move later and the final result.
Checkpoints along the way become the weaker opponents.

    uv run pockets-train --games 20000
"""

from __future__ import annotations

import argparse
import random
import time

import numpy as np
from loguru import logger

from pockets.agents import WEIGHTS_DIR, NetPlayer, PerfectPlayer
from pockets.game import State, board_is_over, new_game, step, winner
from pockets.net import ValueNet, features

LAMBDA = 0.7
LEARNING_RATE = 1e-3
EARLY_CHECKPOINT_GAME = 300


def outcome_for(board: tuple[int, ...], player: int) -> float:
    """Training target at the end of a game: mostly win/lose, a little margin."""
    total = max(sum(board), 1)
    margin = board[6] - board[13] if player == 0 else board[13] - board[6]
    sign = 1.0 if margin > 0 else -1.0 if margin < 0 else 0.0
    return 0.8 * sign + 0.2 * margin / total


def self_play_game(net: ValueNet, exploration: float, rocks: int) -> tuple[list, list, float]:
    """Play one game against itself.

    Returns the boards and movers seen, and the final result from player 0's side.
    """
    start = new_game(rocks, random.randint(0, 1))
    board, player = start.board, start.to_move
    boards, movers = [], []
    while not board_is_over(board):
        boards.append(board)
        movers.append(player)
        pocket = _pick_training_move(net, board, player, exploration)
        board, player = step(board, player, pocket)
    boards.append(board)
    movers.append(player)
    return boards, movers, outcome_for(board, 0)


def _pick_training_move(net: ValueNet, board: tuple[int, ...], player: int, exploration: float) -> int:
    """Greedy on the net's one-move look-ahead, random with probability `exploration`."""
    start = 0 if player == 0 else 7
    moves = [i for i in range(start, start + 6) if board[i]]
    if random.random() < exploration:
        return random.choice(moves)
    children = [step(board, player, m) for m in moves]
    values = _child_values(net, children, player)
    return moves[int(np.argmax(values))]


def _child_values(net: ValueNet, children: list, player: int) -> np.ndarray:
    """Value of each child position for `player` (exact for finished games)."""
    child_boards = np.array([c[0] for c in children])
    child_movers = np.array([c[1] for c in children])
    values = net.value(features(child_boards, child_movers))
    values = np.where(child_movers == player, values, -values)
    for k, (child_board, _) in enumerate(children):
        if board_is_over(child_board):
            values[k] = 2.0 * outcome_for(child_board, player)  # a sure win beats any guess
    return values


def lambda_returns(net: ValueNet, boards: list, movers: list, result_p0: float) -> np.ndarray:
    """TD(lambda) targets, each from the point of view of that position's mover.

    G_t = (1 - lambda) * V(s_t+1) + lambda * G_t+1, flipping sign whenever the
    turn passes to the other player (free turns keep the same mover).
    """
    count = len(boards) - 1
    values = net.value(features(np.array(boards[:count]), np.array(movers[:count])))
    targets = np.zeros(count, dtype=np.float32)
    final_mover_view = result_p0 if movers[count - 1] == 0 else -result_p0
    following = final_mover_view
    for t in range(count - 1, -1, -1):
        if t == count - 1:
            targets[t] = final_mover_view
        else:
            sign = 1.0 if movers[t + 1] == movers[t] else -1.0
            targets[t] = sign * ((1 - LAMBDA) * values[t + 1] + LAMBDA * following)
        following = targets[t]
    return targets


def evaluate(net: ValueNet, games: int = 40) -> dict[str, float]:
    """Win rates of the greedy net against a random player and a 0.1 s searcher."""
    me = NetPlayer(net, search_depth=1)
    rates = {
        "vs_random": _win_rate(me, _RandomPlayer(), games),
        "vs_search": _win_rate(me, PerfectPlayer(time_budget_seconds=0.02), games // 2),
    }
    return rates


def _win_rate(player_a, player_b, games: int) -> float:
    """Share of points player_a scores (win 1, tie 0.5), alternating who starts."""
    points = 0.0
    for game_index in range(games):
        state = new_game(4, game_index % 2)
        seats = (player_a, player_b) if game_index % 4 < 2 else (player_b, player_a)
        while not state.is_over:
            pocket = seats[state.to_move].choose(state)
            board, nxt = step(state.board, state.to_move, pocket)
            state = State(board, nxt)
        result = winner(state)
        a_seat = 0 if seats[0] is player_a else 1
        points += 1.0 if result == a_seat else 0.5 if result == -1 else 0.0
    return points / games


class _RandomPlayer:
    """Picks any legal pocket."""

    def choose(self, state: State) -> int:
        """Uniform random legal move."""
        return random.choice(state.legal_moves())


def train(game_count: int, seed: int) -> None:
    """Self-play training loop with checkpoints."""
    random.seed(seed)
    np.random.seed(seed)
    net = ValueNet(seed)
    started = time.perf_counter()
    for game_index in range(1, game_count + 1):
        exploration = max(0.03, 0.3 * (1 - game_index / (0.5 * game_count)))
        rocks = random.choice((3, 4, 4, 4, 5, 6))
        boards, movers, result = self_play_game(net, exploration, rocks)
        targets = lambda_returns(net, boards, movers, result)
        inputs = features(np.array(boards[:-1]), np.array(movers[:-1]))
        net.train_step(inputs, targets, LEARNING_RATE)

        if game_index == EARLY_CHECKPOINT_GAME:
            net.save(WEIGHTS_DIR / "early.npz")
            logger.info("saved early checkpoint at game {}", game_index)
        if game_index % 2000 == 0:
            rates = evaluate(net)
            elapsed = time.perf_counter() - started
            logger.info("game {:>6}  {:.0f}s  {}", game_index, elapsed, rates)
            net.save(WEIGHTS_DIR / "final.npz")
    net.save(WEIGHTS_DIR / "final.npz")
    logger.info("saved final weights to {}", WEIGHTS_DIR)


def main() -> None:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description="Train the Pockets opponents by self-play.")
    parser.add_argument("--games", type=int, default=20000)
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()
    train(args.games, args.seed)


if __name__ == "__main__":
    main()
