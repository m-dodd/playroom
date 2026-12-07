# 7. From a trained net to nine opponents

Training produced two weight files. [`agents.py`](../../backend/src/pockets/agents.py)
turns them, plus a few hand-written players, into nine difficulty levels.

## `build_player(level)` — [agents.py:357](../../backend/src/pockets/agents.py#L357)

`get_player` ([:389](../../backend/src/pockets/agents.py#L389)) is what the web
server calls the first time someone picks a level. `@cache` means each opponent
is built (and its weights loaded from disk) once.

| # | Level | Player | How it plays |
|---|---|---|---|
| 1 | Chick 🐣 | `RandomPlayer` | any legal pocket |
| 2 | Bunny 🐰 | `NetPlayer`, `early.npz` (game 300) | 1 move, softmax at temperature 0.15 |
| 3 | Turtle 🐢 | `RulePlayer` | takes free turns, else random |
| 4 | Kitty 🐱 | `RulePlayer` | + takes the biggest steal |
| 5 | Puppy 🐶 | `RulePlayer` | + moves rocks out of danger |
| 6 | Fox 🦊 | `NetPlayer`, `final.npz` (game 30,000) | 1 move, greedy |
| 7 | Owl 🦉 | `NetPlayer`, `final.npz` | 2 moves (alpha-beta), greedy |
| 8 | Lion 🦁 | `NetPlayer`, `final.npz` | 4 moves (alpha-beta), greedy |
| 9 | Dragon 🐉 | `PerfectPlayer` | as deep as 1.5 s allows, on store difference |

For the net players, three knobs set the strength: **how long the net trained**,
**how far it looks ahead**, and **how much randomness** is in its choices.

## The beginner players — [agents.py:53](../../backend/src/pockets/agents.py#L53)

The first version had four levels, and the second one (the greedy net) already
beat an adult. A child needs small steps: each level should win about 60-80%
against the one before it.

The obvious way to weaken the net is epsilon: play a random move some of the
time (`NetPlayer(mistake_rate=...)`, the same epsilon as in training). It
works, but it makes a poor ladder, because the mistakes are random blunders,
not the mistakes a learner makes. The measurements show it: a player that only
knows two rules (take free turns, take steals) beats the trained net with 50%
random moves 74% of the time.

So the bottom of the ladder is **rule players** (`RulePlayer`), each knowing one
more trick than the last. These are the same tricks the game's helpers point
out (⭐ free turns, 💥 steals, ⚠️ danger), so a child beats each level by
learning the next trick. Surprisingly, Puppy's three rules get within reach of
the trained net: Fox scores only 0.64 against it.

## `class NetPlayer` — [agents.py:105](../../backend/src/pockets/agents.py#L105)

### `choose(state)` — [:127](../../backend/src/pockets/agents.py#L127)

```python
moves = ordered_moves(state.board, state.to_move)
scores = [self._score_move(board, player, m) for m in moves]
if self.temperature > 0:
    return _softmax_pick(moves, scores, self.temperature)
return moves[argmax(scores)]
```

### `_score_move(board, player, pocket)` — [:139](../../backend/src/pockets/agents.py#L139)

Plays the move with `step`, searches below it to `search_depth - 1`, and applies
the sign rule once more. With `search_depth=1` this is *exactly* the training
policy from chapter 4, minus the epsilon.

### `_search(board, player, depth, alpha, beta)` — [:150](../../backend/src/pockets/agents.py#L150)

Negamax with alpha-beta pruning: the chapter 4 sign rule applied recursively.

```python
if game over:   return exact result (+1 / 0 / -1)
if depth <= 0:  return net value          # _leaf_value: the learned V
for each move:
    child = step(...)
    if same player moves next:  value =  _search(child, depth-1,  alpha,  beta)
    else:                       value = -_search(child, depth-1, -beta, -alpha)
    keep the best; stop early if alpha >= beta     # opponent would never allow this line
```

This is the **TD-Gammon / AlphaZero pattern**: a learned evaluation at the edge
of a search. Sutton & Barto §8.8-8.9 call it decision-time planning with
heuristic search. Errors in V get partly corrected by looking ahead: a
4-move search catches tactics the net misjudges.

### `_softmax_pick(moves, scores, temperature)` — [:199](../../backend/src/pockets/agents.py#L199)

```python
weights = exp((score - max_score) / temperature)
return random.choices(moves, weights)
```

Scores range over [-1, 1]. At temperature 0.15, a move scoring 0.3 below the best
is e^2 ≈ 7 times less likely. So Bunny usually plays a decent move, sometimes a
silly one. That feels more human than "random move 20% of the time".

## `class PerfectPlayer` — [agents.py:215](../../backend/src/pockets/agents.py#L215)

No learning at all. Iterative-deepening alpha-beta on `my store - their store`,
with a transposition table (a dict caching already-searched positions). It
searches depth 2, 3, 4, ... until 1.5 seconds run out, and keeps the best move
from the deepest finished search. Positions where one player has banked more
than half the rocks are scored as decided, which prunes a lot late in the game.

Why include it in an RL course: it is the **benchmark**. A learned evaluation is
only as good as how it does against search, and the ladder measures exactly that.

## Measuring strength: [`ladder.py`](../../backend/src/pockets/ladder.py)

`match()` plays two levels against each other. The key detail is in the loop:

```python
for _ in range(games // 2):
    opening = _random_opening(plies=2)                 # 2 random moves from the start
    for seats in ((high, low), (low, high)):           # play it from both sides
        ...
```

Greedy players are deterministic: without random openings, "30 games" would be
the same game 15 times per seat. Paired openings with swapped seats also cancel
out any advantage the opening gives one side. It is the same idea as a paired
experimental design.

By default it plays each level against the one below it
(`--all` plays every pairing). Results, 200 games per pairing:

```
     bunny vs chick     0.69
    turtle vs bunny     0.81
     kitty vs turtle    0.71
     puppy vs kitty     0.56
       fox vs puppy     0.64
       owl vs fox       0.63
      lion vs owl       0.63
```

Monotone, in steps of 0.56-0.81. The first four-level version stepped
0.97 and 0.90 between neighbours: beating Easy told you nothing about
Medium. Dragon against Lion is slow to measure (Dragon thinks on every move)
and was 0.67 in a 30-game run.

## Exercises

1. Plot Bunny's strength against temperature (0, 0.05, 0.15, 0.3, 1.0) by playing
   each against Fox. Where does it become "fun to beat" for a child?
2. Run the ladder with Lion at depth 4, 6 and 8. How much does search add on top
   of the same net?
3. Plot Fox's score against Puppy as `mistake_rate` goes from 0 to 0.5. Why do
   random mistakes hurt so much more than a missing rule?
4. Swap the Perfect player's evaluation from store difference to the net's value
   (scaled). Is it stronger at the same time budget?
