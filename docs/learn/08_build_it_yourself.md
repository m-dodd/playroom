# 8. Build it yourself

A plan for rebuilding the trainer from an empty file, in a new folder, without
copying. Each step ends with a check that must pass before moving on. Peek at
the real code only when stuck.

Suggested layout:

```
my_kalah/
  game.py      steps 1
  model.py     steps 2-3
  selfplay.py  steps 4-7
  evaluate.py  step 8
```

---

## Step 1: the environment

Write:

- `new_board(rocks) -> tuple[int, ...]` (14 slots)
- `step(board, player, pocket) -> (board, next_player)` (sow, capture, end sweep, free turn)
- `is_over(board) -> bool`
- `legal_moves(board, player) -> list[int]`

**Checks:**
- From the 4-rock start, `step(board, 0, 2)` returns next_player 0 (free turn).
- 1,000 random games: total rocks never change, every game ends.
- A hand-built capture position captures the right count.

Reference: [rules.py](../../backend/src/playroom/games/pockets/rules.py), [test_pockets.py](../../backend/tests/test_pockets.py).

## Step 2: features

Write `features(boards (n,14), movers (n,)) -> (n, F)`. Start with **only** the
14 rotated, scaled counts. Add the tactic features later (step 9).

**Check:** a board with player 1 to move gives the same features as the mirrored
board (halves swapped) with player 0 to move.

## Step 3: the network

Write a class with `value(X) -> (n,)` and `train_step(X, y, lr) -> loss`. Use plain
SGD first.

**Checks:**
- Finite-difference gradient check on every parameter (float64).
- Overfits 10 random (x, y) pairs to near-zero loss.

Reference: [chapter 3](03_model.md).

## Step 4: the policy

Write `pick_move(net, board, player, epsilon)`: epsilon-greedy over the one-step
look-ahead, **with the +/-V sign rule**, and exact values for finished children.

**Check:** with a fake net that always returns 0, the policy should still always
take an immediately winning move (because finished games get exact values).

## Step 5: self-play episode

Write `play_episode(net, epsilon) -> (boards, movers, z_player0)`.

**Check:** `len(boards) == len(movers)`, the last board is finished, and some
episodes contain repeated movers (free turns).

## Step 6: Monte Carlo targets first

Simplest possible target: `G_t = z` from each mover's side. Write the loop:

```python
net = Net()
for game in range(N):
    boards, movers, z = play_episode(net, epsilon(game))
    targets = [z if m == 0 else -z for m in movers[:-1]]
    net.train_step(features(boards[:-1], movers[:-1]), targets, lr)
```

**Check:** every 1,000 games, play 100 games against a random player. The win
rate should climb past 90%.

This is already a working RL agent. Everything after this makes it better.

## Step 7: lambda-returns

Replace the targets with the backward recursion from [chapter 5](05_td_lambda.md).

**Checks:**
- With λ = 1 you get exactly the Monte Carlo targets from step 6.
- The worked example in chapter 5 gives `[0.564, 0.72, -0.90]`.
- Win rate vs random rises faster than with step 6.

## Step 8: honest evaluation

Write `match(player_a, player_b, n_pairs)` with random 2-move openings, each
played from both seats. Write a simple alpha-beta searcher to use as a fixed
benchmark.

**Check:** a player against itself scores 0.50 (within noise).

## Step 9: experiments

Now it is a lab. One change at a time, same seed, evaluated with step 8:

1. **λ sweep**: 0, 0.5, 0.7, 0.9, 1.0.
2. **Features**: raw 14 vs raw + tactic features (store landings, captures).
3. **Width**: 16, 64, 256 hidden units.
4. **Exploration**: constant 0.1 vs the decay schedule vs none.
5. **Sample efficiency**: keep the last 50 games in a replay buffer and train
   on several mini-batches per game. Is it still valid, given that the targets
   were computed with an older net? (Think about on-policy vs off-policy.)

Log a learning curve (strength vs games played) for each, not only the final number.

## Stretch goals

- **Online TD(λ) with eligibility traces** (Sutton & Barto §12.2): update after
  every move instead of every game. Compare with the offline version.
- **TD-Leaf**: train toward the value of a shallow *search* from each position
  instead of the raw next-state value. Often much stronger per game played.
- **AlphaZero-lite**: add a policy head (6 outputs, softmax), use Monte Carlo
  tree search during self-play, train the policy toward MCTS visit counts and
  the value toward the result.
- **PyTorch port**: replace the numpy net and see how much bigger nets help.

## When something goes wrong

| Symptom | Likely cause |
|---|---|
| Win rate vs random stuck near 50% | Sign rule wrong somewhere (policy or targets) |
| Learns, then collapses | Learning rate too high; or no exploration and stuck in one line |
| Plays well as player 0, badly as player 1 | Features not rotated to the mover's side |
| Loves free turns that lose the game | Free-turn sign handled as a flip in targets |
| Loss goes to 0 but play is weak | Overfitting a narrow set of games: more exploration or opening variety |
