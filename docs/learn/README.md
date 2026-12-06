# Learn RL from Pockets

A short course on how the Pockets opponents were trained, read straight from
the code. Written for a data scientist who knows numpy and gradient descent
and has Sutton & Barto, *Reinforcement Learning: An Introduction* (2nd ed.)
on the desk.

The whole learning system is about 300 lines in three files:

| File | Role in RL terms |
|------|------------------|
| [`game.py`](../../backend/src/pockets/game.py) | The **environment**: states, actions, transitions, the end of an episode |
| [`net.py`](../../backend/src/pockets/net.py) | The **function approximator**: features + a small neural net for V(s) |
| [`train.py`](../../backend/src/pockets/train.py) | The **agent and learning loop**: self-play, TD(lambda) targets, updates |
| [`agents.py`](../../backend/src/pockets/agents.py) | Turning a trained V into opponents (greedy, softmax, search) |

## Chapters

1. [The entry point and the training loop](01_entry_and_loop.md) — where execution starts, the 15-line heart of training
2. [The environment](02_environment.md) — Kalah as an MDP: a known, deterministic model
3. [The model](03_model.md) — features, the network, hand-written backprop, Adam
4. [Self-play and the policy](04_self_play.md) — epsilon-greedy one-step lookahead and the zero-sum sign rule
5. [TD(lambda) targets](05_td_lambda.md) — the learning signal, with a worked example
6. [The map to Sutton & Barto](06_sutton_map.md) — which chapter each piece comes from
7. [From a trained net to four opponents](07_opponents.md) — checkpoints, temperature, search
8. [Build it yourself](08_build_it_yourself.md) — a step-by-step plan with a check at every step

## The one-paragraph version

A neural net learns V(s), "how good is this position for the player to move",
by playing against itself. It picks moves by trying each one with the known
rules and scoring the result with V. After each game, every position gets a
target that blends what V thought one move later with how the game actually
ended (a lambda-return), and the net takes one gradient step toward those
targets. Repeat 30,000 times. That is TD-Gammon's recipe (Sutton & Barto
§16.1) applied to mancala.

## Run it while you read

```
cd backend
uv run pockets-train --games 3000      # ~2 minutes, logs win rates every 2,000 games
uv run pockets-ladder --games 20       # pits every level against every other
uv run python                          # then poke at the pieces:
>>> from pockets.game import new_game, step
>>> from pockets.net import ValueNet, features
>>> import numpy as np
>>> s = new_game(4)
>>> features(np.array([s.board]), np.array([s.to_move])).round(3)
```

Line numbers in these notes are correct as of the first commit; if the code
moves, search for the function name.
