# 1. The entry point and the training loop

## How `uv run pockets-train` finds the code

[`backend/pyproject.toml`](../../backend/pyproject.toml) maps command names to
Python functions:

```toml
[project.scripts]
playroom = "playroom.server:main"                     # play the games
playroom-ladder = "playroom.ladder:main"              # check the levels of any game
pockets-train = "playroom.games.pockets.train:main"   # train the Pockets opponents
```

`uv run pockets-train --games 30000` imports `playroom.games.pockets.train` and calls `main()`.

## `main()` — [train.py:268](../../backend/src/playroom/games/pockets/train.py#L268)

Parses `--games` (default 20,000) and `--seed` (default 7) and calls
`train(games, seed)`. Nothing else.

## `train(game_count, seed)` — [train.py:233](../../backend/src/playroom/games/pockets/train.py#L233)

This is the whole algorithm. Read it as a table of contents for the rest of
the course:

```python
def train(game_count: int, seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    net = ValueNet(seed)                                             # the model, created once
    for game_index in range(1, game_count + 1):
        exploration = max(0.03, 0.3 * (1 - game_index / (0.5 * game_count)))
        rocks = random.choice((3, 4, 4, 4, 5, 6))
        boards, movers, result = self_play_game(net, exploration, rocks)    # chapter 4
        targets = lambda_returns(net, boards, movers, result)               # chapter 5
        inputs = features(np.array(boards[:-1]), np.array(movers[:-1]))     # chapter 3
        net.train_step(inputs, targets, LEARNING_RATE)                      # chapter 3
        # checkpoints (below)
```

### Line by line

| Line | What it is | Why |
|------|-----------|-----|
| `net = ValueNet(seed)` | The **only** time the model is created during training | The same object plays every game and learns from every game |
| `exploration = ...` | Epsilon for epsilon-greedy | Starts at 0.30, falls linearly to 0.03 at the halfway point, stays there |
| `rocks = ...` | Rocks per pocket for this game | Mostly 4 (the standard game), sometimes 3/5/6, so the net sees varied positions and handles every setting in the menu |
| `self_play_game(...)` | Generate one **episode** | The net plays both sides; returns every position, who was to move, and the result |
| `lambda_returns(...)` | Compute a **target** for every position | The learning signal; the heart of TD(lambda) |
| `features(...)` | Encode positions as vectors | `boards[:-1]` drops the final position: a finished game needs no estimate |
| `net.train_step(...)` | **One** Adam step on MSE | All positions of one game form one mini-batch |

### Checkpoints

```python
if game_index == EARLY_CHECKPOINT_GAME:        # 300
    net.save(WEIGHTS_DIR / "early.npz")        # becomes the Bunny opponent
if game_index % 2000 == 0:
    rates = evaluate(net)                      # quick win-rate check
    net.save(WEIGHTS_DIR / "final.npz")        # becomes Fox, Owl and Lion
```

Saved weights live in `backend/src/playroom/games/pockets/weights/` and are committed, so the
game runs without training first.

### Constants at the top of train.py

```python
LAMBDA = 0.7                # the lambda in TD(lambda) — chapter 5
LEARNING_RATE = 1e-3        # Adam step size
EARLY_CHECKPOINT_GAME = 300 # when to snapshot the Bunny opponent
```

## What this loop is *not* doing

Worth noticing, because many RL codebases do these things:

- **No replay buffer.** Each game is used for exactly one gradient step, then
  discarded. Simple, on-policy, and wasteful of data (an obvious improvement).
- **No target network.** The targets come from the same net that is being
  trained (computed *before* the step). Fine at this scale.
- **No separate opponent.** Self-play: the opponent is the current net.
- **No reward shaping during the game.** The only reward is the final result.

## Exercise

1. Run `uv run pockets-train --games 4000`. Watch `vs_random` climb. How many
   games until the net beats random play almost every time?
2. Change `rocks` to always be 4. Does training get faster or slower to reach
   the same `vs_random`? Does the net still play well with 6 rocks?
