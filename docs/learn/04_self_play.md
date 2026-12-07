# 4. Self-play and the policy

This chapter is about how an episode is generated: who picks the moves, and how.

## `self_play_game(net, exploration, rocks)` — [train.py:64](../../backend/src/playroom/games/pockets/train.py#L64)

```python
start = new_game(rocks, random.randint(0, 1))      # random first player
board, player = start.board, start.to_move
boards, movers = [], []
while not board_is_over(board):
    boards.append(board)                           # record the state
    movers.append(player)                          # and whose turn it was
    pocket = _pick_training_move(net, board, player, exploration)
    board, player = step(board, player, pocket)
boards.append(board)                               # the final position too
movers.append(player)
return boards, movers, outcome_for(board, 0)       # result from player 0's side
```

The **same net picks moves for both players**. That is self-play: the opponent
improves exactly as fast as the learner, so the difficulty keeps up.

The output for a typical game:

```
boards  = [s0, s1, s2, ..., sT]       # T+1 positions, sT is finished
movers  = [0,  0,  1,  ..., x ]       # note the repeated 0: a free turn
result  = 0.81                        # player 0 won 25-23
```

Note what is **not** recorded: the moves themselves. Because the model is known
and deterministic, the sequence of states is all the learner needs.

---

## The policy: `_pick_training_move(net, board, player, exploration)` — [train.py:95](../../backend/src/playroom/games/pockets/train.py#L95)

```python
moves = [legal pockets]
if random.random() < exploration:
    return random.choice(moves)                     # explore
children = [step(board, player, m) for m in moves]  # simulate every move
values = _child_values(net, children, player)       # score each result
return moves[argmax(values)]                        # exploit
```

**Epsilon-greedy over a one-step look-ahead.** The agent never learns "how good
is move a in state s" (a Q-value). It learns only "how good is a state", and
picks moves by asking: *which move leads to the best state?* That works only
because we can call `step` to see where each move leads (chapter 2). In Sutton &
Barto this is the **afterstate** idea (§6.8).

### Why exploration is needed

Kalah is deterministic. A purely greedy self-play net would play the same game
over and over and never learn what happens after moves it does not currently
like. Epsilon-greedy forces it to visit other lines.

TD-Gammon did not need this: backgammon's dice explored for it.

### The schedule

```python
exploration = max(0.03, 0.3 * (1 - game_index / (0.5 * game_count)))
```

| Game (of 30,000) | epsilon |
|---|---|
| 1 | 0.30 |
| 7,500 | 0.15 |
| 15,000 onward | 0.03 |

Explore a lot while V is garbage, settle down once it is useful.

---

## The zero-sum sign rule: `_child_values(net, children, player)` — [train.py:114](../../backend/src/playroom/games/pockets/train.py#L114)

This is the single most important idea for two-player RL with one value
function. Read it slowly.

V(s) is always "value for **whoever moves next in s**" (chapter 3, rotation).
I am `player`. For each child position:

- If **I move next** in the child (I earned a free turn), V(child) is already from my side. Use **+V(child)**.
- If **my opponent moves next**, V(child) is from *their* side. The game is
  zero-sum, so my value is the negative. Use **-V(child)**.

```python
values = net.value(features(child_boards, child_movers))
values = np.where(child_movers == player, values, -values)
```

Then games that just ended get the exact result instead of an estimate:

```python
if board_is_over(child_board):
    values[k] = 2.0 * outcome_for(child_board, player)
```

The `2.0` puts certain outcomes outside the net's [-1, 1] range, so a certain
win always outranks a guessed one.

This +/- rule is **negamax**, the standard trick from game-tree search. It
appears three times in the codebase: here, in the TD targets (chapter 5), and
in the opponents' search (chapter 7). Get it right once, recognise it everywhere.

### A worked example

I am player 0. Three legal moves:

| Move | Child mover | Net output V(child) | My value |
|---|---|---|---|
| pocket 2 | 0 (free turn) | +0.30 | **+0.30** |
| pocket 3 | 1 | +0.10 (good for *them*) | **-0.10** |
| pocket 5 | 1 | -0.40 (bad for *them*) | **+0.40** |

Greedy picks pocket 5, even though pocket 2 earns a free turn: the net judges
that leaving the opponent in a bad spot beats moving again.

---

## Exercises

1. Set `exploration = 0` from the start and train 4,000 games. What happens to
   `vs_random`? (Expect training to stall: the net keeps replaying the same few games.)
2. Change the policy to use a 2-ply search (score moves with `Search(RULES, net_evaluator(net)).move_values(state, 2)`)
   during training. Training gets slower per game; does it need fewer games?
3. Break the sign rule on purpose (always use +V). Train 2,000 games and watch it
   learn nonsense. This is the most common bug in two-player RL code.
