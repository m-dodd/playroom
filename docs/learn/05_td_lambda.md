# 5. TD(lambda) targets: the learning signal

Chapter 4 produced an episode: positions `s0 ... sT` and who moved at each.
Now every position needs a **target**: the number V(s_t) should have output.
That is the job of
[`lambda_returns(net, boards, movers, result_p0)` — train.py:145](../../backend/src/playroom/games/pockets/train.py#L145).

## Three possible targets

For position s_t, from its mover's side:

| Name | Target | Pros | Cons |
|---|---|---|---|
| **Monte Carlo** | the final result z | unbiased: it is what actually happened | noisy: one blunder at move 40 is blamed on every earlier move |
| **TD(0)** | +/-V(s_{t+1}) | low variance: one step of noise | biased: as wrong as the net currently is |
| **lambda-return** | blend of both | tunable middle ground | one extra hyperparameter |

TD stands for *temporal difference*: learn from the difference between your
guess now and your guess one step later. The lambda-return mixes every n-step
look-ahead, weighting further ones less.

## The recursion

With no rewards until the end and no discounting (gamma = 1), Sutton & Barto's
lambda-return (eq. 12.3, written recursively) becomes:

```
G_t = (1 - λ) · V(s_{t+1})  +  λ · G_{t+1}
```

"Mostly trust the next estimate, partly trust what happened after it", applied
recursively from the end of the game backwards. Unrolled, the final result gets
weight λ^(T-1-t): with λ = 0.7, a position 5 moves from the end gives the result
0.7^4 ≈ 24% of the weight; one 15 moves from the end gives it ≈ 0.7%.

In this game we need one more thing: **the sign rule** from chapter 4. Each
target is from its own mover's side, so:

```
G_t = sign_t · [ (1 - λ) · V(s_{t+1})  +  λ · G_{t+1} ]
sign_t = +1  if mover(t+1) == mover(t)     (free turn: same player)
         -1  otherwise                      (zero-sum flip)
```

## The code

```python
count = len(boards) - 1                         # positions that need a target (not the final one)
values = net.value(features(boards[:count], movers[:count]))    # V(s_t), all at once, BEFORE any update
targets = np.zeros(count)
final_mover_view = result_p0 if movers[count - 1] == 0 else -result_p0
following = final_mover_view
for t in range(count - 1, -1, -1):              # backwards
    if t == count - 1:
        targets[t] = final_mover_view           # last move: the real result
    else:
        sign = 1.0 if movers[t + 1] == movers[t] else -1.0
        targets[t] = sign * ((1 - LAMBDA) * values[t + 1] + LAMBDA * following)
    following = targets[t]
return targets
```

Notes:

- **The last non-final position** has no "next estimate", only the result. In
  the general formula V(terminal) = 0 and the reward is z, which gives exactly
  this.
- **`values` are computed before the gradient step.** All targets come from one
  frozen snapshot of the net. That is the "offline" lambda-return algorithm
  (§12.1); online TD(lambda) with eligibility traces (§12.2) updates during the
  episode instead. With updates only at game end, they are near-identical.

## A worked example, with a free turn

A short game. Player A moves twice in a row (free turn), then B, then the game
ends and A has won with z_A = +0.9.

| t | position | mover | V(s_t) from the net (mover's view) |
|---|---|---|---|
| 0 | s0 | A | 0.10 |
| 1 | s1 | A | 0.20 |
| 2 | s2 | B | -0.30 |
| 3 | s3 | (game over) | — |

`count = 3`, lambda = 0.7. Work backwards:

**t = 2** (last move, B's): target = z from B's side = **-0.90**.

**t = 1** (A's): the next mover is B, so sign = -1.
```
G_1 = -[ 0.3 · V(s2) + 0.7 · G_2 ]
    = -[ 0.3 · (-0.30) + 0.7 · (-0.90) ]
    = -[ -0.09 - 0.63 ] = +0.72
```

**t = 0** (A's): the next mover is A again (free turn), so sign = +1.
```
G_0 = +[ 0.3 · V(s1) + 0.7 · G_1 ]
    = 0.3 · 0.20 + 0.7 · 0.72
    = 0.06 + 0.504 = +0.564
```

Targets `[0.564, 0.72, -0.90]` vs current values `[0.10, 0.20, -0.30]`: every
estimate gets pulled toward "A wins", B's most strongly.

## The update

Back in `train()`:

```python
inputs = features(boards[:-1], movers[:-1])
net.train_step(inputs, targets, LEARNING_RATE)
```

Minimise `mean((V(s_t) - G_t)^2)` with the targets held constant (semi-gradient,
§9.3). In Sutton & Barto's notation, per state:

```
w <- w + α [ G_t^λ - v̂(S_t, w) ] ∇v̂(S_t, w)
```

Here batched over the game's ~30-50 positions, with Adam in place of plain α.

## Why lambda = 0.7?

A reasonable default from the TD-Gammon era, not tuned. Exercise 1 below is the
best single experiment in this course.

## Exercises

1. **Sweep lambda.** Train 6,000 games each at λ = 0, 0.5, 0.7, 0.9, 1.0 (same
   seed). Evaluate each against `DeepSearchPlayer(RULES, 0.05)` with
   the paired-opening method from `ladder.py`. Plot score vs λ.
2. Replace the recursion with plain Monte Carlo (`targets[t] = z` from each
   mover's side). Compare learning curves with λ = 0.7.
3. Verify the worked example above by calling `lambda_returns` with movers
   `[0, 0, 1, 1]`, result `0.9`, and a stub net
   whose `value()` returns `[0.10, 0.20, -0.30]`.
