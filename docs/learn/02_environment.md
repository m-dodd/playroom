# 2. The environment

RL needs an environment: states, actions, transitions, rewards, and an end.
Here it is [`rules.py`](../../backend/src/playroom/games/pockets/rules.py).

## The state

A board is a tuple of 14 integers plus whose turn it is:

```
index:   12 11 10  9  8  7          <- player 1's pockets (top row)
    13                       6      <- stores: 13 is player 1's, 6 is player 0's
          0  1  2  3  4  5          <- player 0's pockets (bottom row)
```

Rocks travel counter-clockwise: 0 -> 1 -> ... -> 5 -> 6 (store) -> 7 -> ... -> 12 -> 13 -> 0.

## The action

A pocket index on the mover's side that has rocks. At most 6 actions, often fewer.

## The transition: `step(board, player, pocket)` — [rules.py:111](../../backend/src/playroom/games/pockets/rules.py#L111)

Input: a board, the player to move, the pocket picked.
Output: `(next_board, next_player)`.

What it does, in order:

1. **Sow.** Pick up all rocks in the pocket, drop one in each following slot,
   skipping the opponent's store.
2. **Capture.** If the last rock landed in an empty pocket on the mover's side
   and the pocket across has rocks, move both into the mover's store.
3. **End check.** If either row is empty, each player banks the rocks left on
   their own side.
4. **Next player.** If the last rock landed in the mover's own store, the mover
   goes again (**free turn**). Otherwise the turn passes.

Two things make this environment special in RL terms:

- **It is deterministic.** One action leads to exactly one next state. No dice,
  no hidden cards.
- **We have the model.** The agent can call `step` on any state to see what a
  move would do, without actually playing it. Chapter 4 relies on this: the
  agent picks moves by *simulating* each one.

And one thing that matters for the sign bookkeeping in chapters 4 and 5:

- **`next_player` can equal `player`.** Turns do not strictly alternate.

`step` is deliberately written as one fused function (not split into helpers)
because the Perfect search calls it millions of times. The readable,
traced version used by the web game is [`play()` rules.py:74](../../backend/src/playroom/games/pockets/rules.py#L74),
which also returns the sowing path so the frontend can animate it. A test
checks that the two always agree ([test_pockets.py](../../backend/tests/test_pockets.py)).

## The end of an episode: `board_is_over(board)` — [rules.py:167](../../backend/src/playroom/games/pockets/rules.py#L167)

```python
return board[6] + board[13] == sum(board)
```

After `step` sweeps leftovers into the stores, a finished game has every rock in
a store. One line, no loops, cheap.

## The reward: `outcome_for(board, player)` — [train.py:42](../../backend/src/playroom/games/pockets/train.py#L42)

There is no reward during the game. At the end:

```python
margin = my_store - their_store
z = 0.8 * sign(margin) + 0.2 * margin / total_rocks
```

| Final score (4 rocks, 48 total) | z for the winner | z for the loser |
|---|---|---|
| 25 - 23 | 0.8 + 0.2 * 2/48 = **0.808** | **-0.808** |
| 36 - 12 | 0.8 + 0.2 * 24/48 = **0.900** | **-0.900** |
| 24 - 24 | **0** | **0** |

Mostly "did you win", plus a small bonus for winning big. The bonus gives the
net a gradient in positions that are already won or lost (otherwise every move
in a won position looks equally good). z stays within [-1, 1], matching the
net's tanh output.

Note `z` is always computed **from a named player's point of view**. Player 1's
z is the negative of player 0's: the game is **zero-sum**.

## Exercise

1. In a Python shell:
   ```python
   from playroom.games.pockets.rules import new_game, step
   s = new_game(4)
   step(s.board, 0, 2)    # 4 rocks from pocket 2 land in store 6 -> free turn
   step(s.board, 0, 3)    # 4 rocks from pocket 3 -> turn passes
   ```
   Check the second element of each result (the next player).
2. Play a random game to the end with `step` and assert `sum(board)` never changes.
