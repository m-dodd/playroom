# 7. From a trained net to four opponents

Training produced two weight files. [`agents.py`](../../backend/src/pockets/agents.py)
turns them into four difficulty levels.

## `get_player(level)` — [agents.py:284](../../backend/src/pockets/agents.py#L284)

Called by the web server the first time someone picks a level. `@lru_cache`
means each opponent is built (and its weights loaded from disk) once.

| Level | Weights | Look-ahead | Move choice |
|---|---|---|---|
| Easy (Bunny) | `early.npz` (game 300) | 1 move | softmax, temperature 0.15 |
| Medium (Fox) | `final.npz` (game 30,000) | 1 move | greedy |
| Hard (Owl) | `final.npz` | 4 moves (alpha-beta) | greedy |
| Perfect (Dragon) | none | as deep as 1.5 s allows | greedy on store difference |

Three knobs set the strength: **how long the net trained**, **how far it looks
ahead**, and **how much randomness** is in its choices.

## `class NetPlayer` — [agents.py:46](../../backend/src/pockets/agents.py#L46)

### `choose(state)` — [:63](../../backend/src/pockets/agents.py#L63)

```python
moves = ordered_moves(state.board, state.to_move)
scores = [self._score_move(board, player, m) for m in moves]
if self.temperature > 0:
    return _softmax_pick(moves, scores, self.temperature)
return moves[argmax(scores)]
```

### `_score_move(board, player, pocket)` — [:73](../../backend/src/pockets/agents.py#L73)

Plays the move with `step`, searches below it to `search_depth - 1`, and applies
the sign rule once more. With `search_depth=1` this is *exactly* the training
policy from chapter 4, minus the epsilon.

### `_search(board, player, depth, alpha, beta)` — [:84](../../backend/src/pockets/agents.py#L84)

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

### `_softmax_pick(moves, scores, temperature)` — [:133](../../backend/src/pockets/agents.py#L133)

```python
weights = exp((score - max_score) / temperature)
return random.choices(moves, weights)
```

Scores range over [-1, 1]. At temperature 0.15, a move scoring 0.3 below the best
is e^2 ≈ 7 times less likely. So Easy usually plays a decent move, sometimes a
silly one. That feels more human than "random move 20% of the time".

## `class PerfectPlayer` — [agents.py:149](../../backend/src/pockets/agents.py#L149)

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

Results from the first training run (30 games per pairing, Perfect at 0.3 s):

```
      easy vs random    0.72
    medium vs easy      0.97
      hard vs medium    0.90
   perfect vs hard      0.67
```

Monotone: each level beats the one below it.

## Exercises

1. Plot Easy's strength against temperature (0, 0.05, 0.15, 0.3, 1.0) by playing
   each against Medium. Where does it become "fun to beat" for a child?
2. Run the ladder with Hard at depth 2, 4 and 6. How much does search add on top
   of the same net?
3. Swap the Perfect player's evaluation from store difference to the net's value
   (scaled). Is it stronger at the same time budget?
