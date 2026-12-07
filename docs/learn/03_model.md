# 3. The model

The model is a function V(s) -> [-1, 1]: "how good is this position **for the
player about to move**". -1 means a sure loss, +1 a sure win.

It has two parts: a fixed feature map, and a small neural net. Both are in
[`net.py`](../../backend/src/playroom/games/pockets/net.py), plain numpy, no framework.

---

## Part 1: features — `features(boards, movers)` — [net.py:21](../../backend/src/playroom/games/pockets/net.py#L21)

Input: `boards` shape (n, 14), `movers` shape (n,).
Output: shape (n, 38), one feature row per position.

### Step 1: rotate so the mover is always "player 0"

```python
rotated = np.where(movers[:, None] == 0, boards, np.roll(boards, 7, axis=1))
```

`np.roll(board, 7)` shifts every slot 7 places, which swaps the two halves:
player 1's pockets land in slots 0-5 and their store in slot 6.

After rotation, slots 0-5 are always *my* pockets and slot 6 is always *my*
store, whoever "I" am. That gives two big wins:

- **One net plays both seats.** It never needs to know which colour it is.
- **Every position is training data from the mover's side.** Twice the useful
  data per game compared with learning "value for player 0" only.

It also fixes the meaning of the output: V is *always* from the mover's side.
Chapters 4 and 5 depend on that.

### Step 2: scale by total rocks

```python
total = rotated.sum(axis=1, keepdims=True)
rotated / total            # 14 features
```

A 3-rock game and a 6-rock game then look similar to the net.

### Step 3: hand-made tactic features

**`_lands_in_store(pockets)` — [net.py:64](../../backend/src/playroom/games/pockets/net.py#L64)**: 6 flags per side.
Pocket `i` is `6 - i` steps from the store, so it gives a free turn exactly when
it holds `6 - i` rocks:

```python
distance_to_store = np.arange(6, 0, -1)   # [6, 5, 4, 3, 2, 1]
(pockets == distance_to_store)
```

**`_capture_sizes(pockets, across)` — [net.py:74](../../backend/src/playroom/games/pockets/net.py#L74)**: 6 numbers per side.
For each pocket: if you played it, would the last rock land in an empty pocket on
your side facing rocks? If so, how many rocks would you take (opposite + 1)?
Only sowings that stay on your side are counted; wrap-arounds are rare and left
for search to find.

Both are computed for **my** side and for **the opponent's** side (their free
turns and captures are threats).

Total: 14 + 6 + 6 + 6 + 6 = **38**.

### Worked example: the starting position, 4 rocks

```
rotated / 48:   [.083 .083 .083 .083 .083 .083  0   .083 ... .083  0]   (14)
my store flags: [0 0 1 0 0 0]     pocket 2 holds 4 = distance 4
their flags:    [0 0 1 0 0 0]
my captures:    [0 0 0 0 0 0]     no empty pockets yet
their captures: [0 0 0 0 0 0]
```

### Why hand-make features at all?

A big enough net could learn "pocket i with 6-i rocks is good" on its own. A
64-unit net trained on 30,000 games learns much faster when handed the two
tactics that dominate Kalah. This is classic feature engineering (Sutton & Barto
§9.5). Step 9 of [chapter 8](08_build_it_yourself.md) measures how much it helps.

---

## Part 2: the network — `class ValueNet` — [net.py:96](../../backend/src/playroom/games/pockets/net.py#L96)

```
x (38) --[w1 (38x64), b1]--> ReLU --> h (64) --[w2 (64), b2]--> tanh --> v (scalar)
```

38 * 64 + 64 + 64 + 1 = **2,561 parameters**.

### `__init__(seed)` — [net.py:104](../../backend/src/playroom/games/pockets/net.py#L104)

```python
self.w1 = rng.normal(0, np.sqrt(2 / 38), (38, 64))   # He init: right scale for ReLU
self.b1 = np.zeros(64)
self.w2 = rng.normal(0, 0.1, (64,))                  # small, so early outputs sit near 0
self.b2 = 0.0
self._adam_state = {}                                 # per-parameter (m, v) moments
self._adam_steps = 0
```

Starting outputs near 0 means "no idea who is winning", the honest prior.

### `value(inputs)` — [net.py:117](../../backend/src/playroom/games/pockets/net.py#L117): forward pass

```python
hidden = np.maximum(inputs @ self.w1 + self.b1, 0.0)
return np.tanh(hidden @ self.w2 + self.b2)
```

Works on a batch: `inputs` (n, 38) -> output (n,).

### `train_step(inputs, targets, learning_rate)` — [net.py:122](../../backend/src/playroom/games/pockets/net.py#L122)

One gradient step on mean squared error. Forward pass again (keeping the
intermediates), then backprop by hand:

```python
hidden_pre = inputs @ self.w1 + self.b1            # (n, 64)  z1
hidden = np.maximum(hidden_pre, 0.0)               # (n, 64)  h = relu(z1)
output = np.tanh(hidden @ self.w2 + self.b2)       # (n,)     v = tanh(z2)
error = output - targets                           # (n,)
loss = mean(error ** 2)
```

The derivation, one link of the chain rule at a time:

| Quantity | Formula | Code |
|---|---|---|
| dL/dv | 2(v - y)/n | `2 * error / n` |
| dL/dz2 | dL/dv * (1 - v^2) (tanh' = 1 - tanh^2) | `grad_out = 2 * error * (1 - output**2) / n` |
| dL/dw2 | h^T dL/dz2 | `hidden.T @ grad_out` |
| dL/db2 | sum dL/dz2 | `np.sum(grad_out)` |
| dL/dh | dL/dz2 w2^T (outer product per row) | `np.outer(grad_out, self.w2)` |
| dL/dz1 | dL/dh * 1[z1 > 0] (ReLU' is 0 or 1) | `... * (hidden_pre > 0)` |
| dL/dw1 | x^T dL/dz1 | `inputs.T @ grad_hidden` |
| dL/db1 | sum over rows of dL/dz1 | `grad_hidden.sum(axis=0)` |

**The targets are constants here.** No gradient flows through them, even though
chapter 5 computes them from the same net. That is what Sutton & Barto call a
**semi-gradient** method (§9.3).

### `_adam(grads, learning_rate)` — [net.py:155](../../backend/src/playroom/games/pockets/net.py#L155)

Standard Adam (Kingma & Ba 2015) for each parameter by name:

```python
m = 0.9 * m + 0.1 * g                  # running mean of gradients
v = 0.999 * v + 0.001 * g**2           # running mean of squared gradients
m_hat = m / (1 - 0.9**t)               # bias correction for the zero start
v_hat = v / (1 - 0.999**t)
param -= lr * m_hat / (sqrt(v_hat) + 1e-8)
```

Plain SGD (`param -= lr * g`) would also work; Adam just needs less tuning.

### `save` / `load` — [net.py:174](../../backend/src/playroom/games/pockets/net.py#L174), [:180](../../backend/src/playroom/games/pockets/net.py#L180)

`np.savez` of the four arrays. `load` builds a fresh net (random weights) then
overwrites the four arrays. Adam state is not saved: loaded nets are for
playing, not for continuing training.

---

## Exercises

1. **Gradient check.** Pick a random batch, compute `grads` as in `train_step`,
   then perturb one entry of `w1` by +/-1e-4 and compare the change in loss with
   the analytic gradient. They should agree to about 3 significant figures
   (use float64 for the check).
2. **Overfit test.** Make 10 random feature rows with random targets in
   [-0.9, 0.9]. Call `train_step` 2,000 times. The loss should approach 0. If it
   does not, the backprop has a bug.
3. Print `features(...)` for a position where you have a capture available and
   find the non-zero entry.
