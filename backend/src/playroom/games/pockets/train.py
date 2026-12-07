"""Teach the value net by self-play with TD(lambda) (Sutton 1988; TD-Gammon style).

The big picture (course: docs/learn/README.md):

    for each game:
        1. play the game, net vs itself, epsilon-greedy      -> self_play_game()
        2. give every position a target (lambda-return)      -> lambda_returns()
        3. nudge V(position) toward its target (one Adam step) -> ValueNet.train_step()

The net learns V(s) = "how good is position s for the player about to move",
in [-1, 1]. Snapshots taken during training become the weaker opponents.

    uv run pockets-train --games 30000

Sutton & Barto (2nd ed.): §1.5 (tic-tac-toe, the same loop with a table),
§6.8 (afterstates), §9.3 (semi-gradient), §12.1 (lambda-return), §16.1 (TD-Gammon).
"""

from __future__ import annotations

import argparse
import random
import time

import numpy as np
from loguru import logger

from playroom.core.players import DeepSearchPlayer, SearchPlayer
from playroom.games.pockets.net import ValueNet, features
from playroom.games.pockets.players import WEIGHTS_DIR, net_evaluator
from playroom.games.pockets.rules import RULES, State, board_is_over, new_game, step, winner

# How far credit for the final result reaches back (chapter 5).
# 0 = learn only from the net's next estimate (TD(0)); 1 = only from the result (Monte Carlo).
LAMBDA = 0.7
# Adam step size. One step is taken per game.
LEARNING_RATE = 1e-3
# The net after this many games becomes the Bunny opponent: it knows a little, not a lot.
EARLY_CHECKPOINT_GAME = 300


def outcome_for(board: tuple[int, ...], player: int) -> float:
    """The reward: how the finished game went for `player`, in [-1, 1].

    This is the only reward in the whole game; every move before the end
    gets reward 0. Mostly win/lose (0.8), plus a little for the margin (0.2)
    so that, in positions already won or lost, bigger wins still score higher
    and the net has something to learn.

    Args:
        board: a finished board (all rocks in the two stores).
        player: 0 or 1, whose point of view to score from.

    Returns:
        e.g. +0.808 for a 25-23 win, -0.808 for the loss, 0 for a tie.
        Zero-sum: outcome_for(b, 0) == -outcome_for(b, 1).
    """
    total = max(sum(board), 1)
    margin = board[6] - board[13] if player == 0 else board[13] - board[6]
    sign = 1.0 if margin > 0 else -1.0 if margin < 0 else 0.0
    return 0.8 * sign + 0.2 * margin / total


def self_play_game(net: ValueNet, exploration: float, rocks: int) -> tuple[list, list, float]:
    """Generate one episode: the net plays BOTH sides of one game (chapter 4).

    Args:
        net: the current value net. It picks the moves for both players,
            so the opponent gets stronger exactly as fast as the learner.
        exploration: epsilon, the chance of a random move instead of the best one.
        rocks: rocks per pocket at the start.

    Returns:
        boards: every position in order, s0 .. sT. The last one is finished.
        movers: who was to move at each position. A repeated value means a
            free turn (e.g. [0, 0, 1, ...]), which matters for the targets.
        result: the final outcome from player 0's point of view.

    The moves themselves are not recorded: with a known, deterministic model,
    the sequence of positions is all the learner needs.
    """
    start = new_game(rocks, random.randint(0, 1))  # random first player: learn both seats
    board, player = start.board, start.to_move
    boards, movers = [], []
    while not board_is_over(board):
        boards.append(board)
        movers.append(player)
        pocket = _pick_training_move(net, board, player, exploration)
        board, player = step(board, player, pocket)
    boards.append(board)  # the final position: needed to know who moved last
    movers.append(player)
    return boards, movers, outcome_for(board, 0)


def _pick_training_move(net: ValueNet, board: tuple[int, ...], player: int, exploration: float) -> int:
    """The behaviour policy: epsilon-greedy over a one-move look-ahead.

    The net never learns "how good is move a" (a Q-value). It only knows "how
    good is a position". So to choose, try every legal move with the real
    rules (`step`), score each resulting position with the net, and take the
    best. Sutton & Barto §6.8 call these resulting positions "afterstates".
    """
    start = 0 if player == 0 else 7
    moves = [i for i in range(start, start + 6) if board[i]]
    if random.random() < exploration:
        # Explore. Kalah has no dice, so without this a greedy net would replay
        # the same game forever and never learn about moves it currently dislikes.
        return random.choice(moves)
    children = [step(board, player, m) for m in moves]
    values = _child_values(net, children, player)
    return moves[int(np.argmax(values))]


def _child_values(net: ValueNet, children: list, player: int) -> np.ndarray:
    """Score each child position from `player`'s point of view.

    THE ZERO-SUM SIGN RULE (the most important idea in two-player RL with one
    value function). The net's output is always "value for whoever moves next":

        I move next in the child (I earned a free turn)  -> my value is +V(child)
        my opponent moves next                            -> my value is -V(child)

    Games that just ended use the exact result instead of the net's guess,
    doubled so it sits outside the net's [-1, 1] range: a certain win always
    beats an estimated one.

    Args:
        net: the value net.
        children: (board, next_player) pairs, one per legal move.
        player: the player choosing the move.

    Returns:
        One score per child; higher is better for `player`.
    """
    child_boards = np.array([c[0] for c in children])
    child_movers = np.array([c[1] for c in children])
    values = net.value(features(child_boards, child_movers))  # all children in one batch
    values = np.where(child_movers == player, values, -values)  # the sign rule
    for k, (child_board, _) in enumerate(children):
        if board_is_over(child_board):
            values[k] = 2.0 * outcome_for(child_board, player)
    return values


def lambda_returns(net: ValueNet, boards: list, movers: list, result_p0: float) -> np.ndarray:
    """TD(lambda) targets: what V should have said at each position (chapter 5).

    Each target is from that position's own mover's point of view, built
    backwards from the end of the game:

        G[last] = the real result
        G[t]    = sign * ((1 - LAMBDA) * V(s[t+1]) + LAMBDA * G[t+1])
        sign    = +1 if the same player moves at t+1 (free turn), else -1

    In words: mostly trust what the net thought one move later, partly trust
    what actually happened after that. This is Sutton & Barto's lambda-return
    (§12.1) with gamma = 1, no rewards before the end, and the zero-sum sign
    flip added for two players.

    Worked example (docs/learn/05_td_lambda.md): movers [0, 0, 1, 1], net values
    [0.10, 0.20, -0.30], result_p0 = 0.9  ->  targets [0.564, 0.72, -0.90].

    Args:
        net: the value net, used only to read V(s); not updated here.
        boards: positions s0 .. sT from self_play_game (sT is finished).
        movers: who moved at each position.
        result_p0: the final outcome from player 0's side.

    Returns:
        One target per non-final position (length T), float32.
    """
    count = len(boards) - 1  # the finished position needs no target
    # All estimates come from the net as it was BEFORE this game's update:
    # the "offline" lambda-return algorithm.
    values = net.value(features(np.array(boards[:count]), np.array(movers[:count])))
    targets = np.zeros(count, dtype=np.float32)

    # The last real move: no next estimate exists, so the target is the result itself,
    # turned to that mover's point of view.
    final_mover_view = result_p0 if movers[count - 1] == 0 else -result_p0
    following = final_mover_view  # G[t+1] as we walk backwards
    for t in range(count - 1, -1, -1):
        if t == count - 1:
            targets[t] = final_mover_view
        else:
            # values[t+1] and following are both from the mover at t+1;
            # flip unless that is the same player as at t.
            sign = 1.0 if movers[t + 1] == movers[t] else -1.0
            targets[t] = sign * ((1 - LAMBDA) * values[t + 1] + LAMBDA * following)
        following = targets[t]
    return targets


def evaluate(net: ValueNet, games: int = 40) -> dict[str, float]:
    """Quick progress check logged during training.

    vs_random is a sanity check (should approach 1.0 fast). vs_search is
    noisy: both players are deterministic, so the games repeat. Use
    `playroom-ladder pockets` (random paired openings) for real measurements.
    """
    me = SearchPlayer(RULES, 1, evaluate=net_evaluator(net))
    rates = {
        "vs_random": _win_rate(me, _RandomPlayer(), games),
        "vs_search": _win_rate(me, DeepSearchPlayer(RULES, 0.02), games // 2),
    }
    return rates


def _win_rate(player_a, player_b, games: int) -> float:
    """Share of points player_a scores (win 1, tie 0.5), alternating seats and starters."""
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
    """Picks any legal pocket: the weakest possible opponent."""

    def choose(self, state: State) -> int:
        """Uniform random legal move."""
        return random.choice(state.legal_moves())


def train(game_count: int, seed: int) -> None:
    """The training loop: play, label, learn, repeat (chapter 1).

    Args:
        game_count: number of self-play games (episodes).
        seed: makes runs repeatable (weights init, moves, exploration).
    """
    random.seed(seed)
    np.random.seed(seed)
    net = ValueNet(seed)  # the model is created once; the same object plays and learns
    started = time.perf_counter()
    for game_index in range(1, game_count + 1):
        # Epsilon: 0.30 at the start, falling linearly to 0.03 by the halfway point.
        # Explore while V is poor; mostly exploit once it is useful.
        exploration = max(0.03, 0.3 * (1 - game_index / (0.5 * game_count)))
        # Mostly the standard 4-rock game, sometimes others, so every menu setting plays well.
        rocks = random.choice((3, 4, 4, 4, 5, 6))

        boards, movers, result = self_play_game(net, exploration, rocks)  # 1. episode
        targets = lambda_returns(net, boards, movers, result)  # 2. targets
        inputs = features(np.array(boards[:-1]), np.array(movers[:-1]))  # 3. encode
        net.train_step(inputs, targets, LEARNING_RATE)  # 4. learn (one step)

        if game_index == EARLY_CHECKPOINT_GAME:
            net.save(WEIGHTS_DIR / "early.npz")  # -> Bunny
            logger.info("saved early checkpoint at game {}", game_index)
        if game_index % 2000 == 0:
            rates = evaluate(net)
            elapsed = time.perf_counter() - started
            logger.info("game {:>6}  {:.0f}s  {}", game_index, elapsed, rates)
            net.save(WEIGHTS_DIR / "final.npz")  # -> Fox, Owl and Lion
    net.save(WEIGHTS_DIR / "final.npz")
    logger.info("saved final weights to {}", WEIGHTS_DIR)


def main() -> None:
    """Command-line entry point (`uv run pockets-train`, wired in pyproject.toml)."""
    parser = argparse.ArgumentParser(description="Train the Pockets opponents by self-play.")
    parser.add_argument("--games", type=int, default=20000)
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()
    train(args.games, args.seed)


if __name__ == "__main__":
    main()
