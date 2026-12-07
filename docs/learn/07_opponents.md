# 7. From a trained net to nine opponents

Training produced two weight files. Pockets' list of levels,
[`games/pockets/definition.py`](../../backend/src/playroom/games/pockets/definition.py#L28),
turns them, plus a few hand-written players, into nine difficulty levels.

Since Pockets became one game of the Playroom suite, the pieces live in two places:

- **Shared by every game** (in [`core/`](../../backend/src/playroom/core/)): the
  alpha-beta search, and players built on it. Checkers uses the very same code.
- **Pockets only** (in [`games/pockets/`](../../backend/src/playroom/games/pockets/)):
  the rule players, and the bridge from the trained net to the search.

## The level list — [definition.py:28](../../backend/src/playroom/games/pockets/definition.py#L28)

Each `Level` has a key, a note on how it plays, and a function that builds the
player. The web server builds a level the first time someone picks it, and keeps
it ([`player_for`, web.py:57](../../backend/src/playroom/core/web.py#L57), `@cache`),
so the weights are loaded from disk once.

| # | Level | Player | How it plays |
|---|---|---|---|
| 1 | Chick 🐣 | `RandomPlayer` | any legal pocket |
| 2 | Bunny 🐰 | `SearchPlayer` + `early.npz` net (game 300) | 1 move, softmax at temperature 0.15 |
| 3 | Turtle 🐢 | `RulePlayer` | takes free turns, else random |
| 4 | Kitty 🐱 | `RulePlayer` | + takes the biggest steal |
| 5 | Puppy 🐶 | `RulePlayer` | + moves rocks out of danger |
| 6 | Fox 🦊 | `SearchPlayer` + `final.npz` net (game 30,000) | 1 move, greedy |
| 7 | Owl 🦉 | `SearchPlayer` + `final.npz` net | 2 moves (alpha-beta), greedy |
| 8 | Lion 🦁 | `SearchPlayer` + `final.npz` net | 4 moves (alpha-beta), greedy |
| 9 | Dragon 🐉 | `DeepSearchPlayer` | as deep as 1.5 s allows, on store difference |

For the net players, three knobs set the strength: **how long the net trained**,
**how far it looks ahead**, and **how much randomness** is in its choices.

## The beginner players — [pockets/players.py:22](../../backend/src/playroom/games/pockets/players.py#L22)

The first version had four levels, and the second one (the greedy net) already
beat an adult. A child needs small steps: each level should win about 60-80%
against the one before it.

The obvious way to weaken the net is epsilon: play a random move some of the
time (`mistake_rate`, the same epsilon as in training). It works, but it makes a
poor ladder for Pockets, because the mistakes are random blunders, not the
mistakes a learner makes. The measurements show it: a player that only knows
two rules (take free turns, take steals) beats the trained net with 50% random
moves 74% of the time.

So the bottom of the ladder is **rule players** (`RulePlayer`), each knowing one
more trick than the last. These are the same tricks the game's helpers point
out (⭐ free turns, 💥 steals, ⚠️ danger), so a child beats each level by
learning the next trick. Surprisingly, Puppy's three rules get within reach of
the trained net: Fox scores only 0.66 against it.

(Checkers went the other way. Its one rule that matters most, "keep your
pieces safe", beat the other rule players 100% of the time. So the bottom
of the checkers ladder is that careful player making 70%, 45%, 20% and 0%
random moves (`SloppyPlayer` in core), in even steps of 0.71-0.79.
Which recipe gives even steps depends on the game; only the ladder can tell.)

## The net as a search evaluator — [net_evaluator, pockets/players.py:67](../../backend/src/playroom/games/pockets/players.py#L67)

A trained Pockets level is the shared `SearchPlayer`, given the net as its
judge of positions:

```python
def _learned(net_name, depth, temperature=0.0):
    return SearchPlayer(RULES, depth, evaluate=net_evaluator(load_net(net_name)), temperature=temperature)
```

The search asks "how good is this position for `player`?" wherever it stops
looking ahead. Without a net, the answer is a hand-written score (for Pockets,
store difference). `net_evaluator` answers with V(s) instead, flipping the sign
when the player asking is not the one to move.

This is the **TD-Gammon / AlphaZero pattern**: a learned evaluation at the edge
of a search. Sutton & Barto §8.8-8.9 call it decision-time planning with
heuristic search. Errors in V get partly corrected by looking ahead: a
4-move search catches tactics the net misjudges.

With `depth=1` it is *exactly* the training policy from chapter 4 (try each
move with the rules, score the result with V), minus the epsilon.

## `class SearchPlayer` — [core/players.py:64](../../backend/src/playroom/core/players.py#L64)

### `choose(state)` — [:91](../../backend/src/playroom/core/players.py#L91)

```python
if random.random() < self.mistake_rate:
    return random.choice(moves)
search = Search(self.rules, self.evaluate)
if self.temperature > 0:
    return softmax_pick(search.move_values(state, self.depth), self.temperature)
best_move, _ = search.best_move(state, self.depth)
```

### The search — [core/search.py](../../backend/src/playroom/core/search.py)

Negamax with alpha-beta pruning: the chapter 4 sign rule applied recursively.
It works for any game that follows the `Rules` contract
([core/game.py](../../backend/src/playroom/core/game.py)).

[`_negamax`, search.py:121](../../backend/src/playroom/core/search.py#L121):

```python
if game over:   return exact result (a big win or loss, see _final_value)
if depth <= 0:  return self.evaluate(state, player)   # the learned V, for net players
for each move:
    child = rules.apply(state, move)
    value = self._child_value(child, player, depth - 1, alpha, beta, ply + 1)
    keep the best; stop early if alpha >= beta     # opponent would never allow this line
```

[`_child_value`, search.py:113](../../backend/src/playroom/core/search.py#L113)
is the sign rule, in one place:

```python
if self.rules.to_move(child) == player:          # a free turn: same point of view
    return self._negamax(child, depth, alpha, beta, ply)
return -self._negamax(child, depth, -beta, -alpha, ply)   # their best is my worst
```

Asking "whose turn is it now?" instead of assuming turns alternate is what lets
one search serve Pockets (free turns) and checkers (turns always pass).

Two details worth noticing:

- **The transposition table** (`self.table`) remembers positions already
  searched. Different move orders often reach the same position.
- **[`_final_value`, search.py:158](../../backend/src/playroom/core/search.py#L158)**
  scores a win as `WIN - ply + margin`: a win sooner, and by more, beats a win
  later. Without the `- ply`, a player with a won game can wander forever,
  because every winning move looks equally good.

### `softmax_pick(move_values, temperature)` — [core/players.py:126](../../backend/src/playroom/core/players.py#L126)

```python
weights = exp((value - top) / temperature)
return random.choices(moves, weights)
```

Net values range over [-1, 1]. At temperature 0.15, a move scoring 0.3 below the best
is e^2 ≈ 7 times less likely. So Bunny usually plays a decent move, sometimes a
silly one. That feels more human than "random move 20% of the time".

## `class DeepSearchPlayer` — [core/players.py:105](../../backend/src/playroom/core/players.py#L105)

No learning at all: the same `Search`, with no net, run by
[`deepen`, search.py:92](../../backend/src/playroom/core/search.py#L92). It
searches depth 1, 2, 3, ... until its time runs out, and keeps the best move
from the deepest finished search. The transposition table carries over between
depths, so each deeper search starts with good move ordering.

Why include it in an RL course: it is the **benchmark**. A learned evaluation is
only as good as how it does against search, and the ladder measures exactly that.

## Measuring strength: [`ladder.py`](../../backend/src/playroom/ladder.py)

`match()` plays two levels against each other. The key detail is in the loop:

```python
for _ in range(games // 2):
    opening = _random_opening(game, plies=2)           # 2 random moves from the start
    for seats in ((high, low), (low, high)):           # play it from both sides
        ...
```

Greedy players are deterministic: without random openings, "30 games" would be
the same game 15 times per seat. Paired openings with swapped seats also cancel
out any advantage the opening gives one side. It is the same idea as a paired
experimental design.

`playroom-ladder pockets` plays each level against the one below it
(`--all` plays every pairing; any game works, e.g. `playroom-ladder checkers`).
Results, 200 games per pairing:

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
Medium. Dragon is slow to measure (it thinks on every move). After the move
to the shared search, a 40-game recheck of the top gave fox 0.66, owl 0.69,
lion 0.65 and dragon 0.64 against the level below.

## Exercises

1. Plot Bunny's strength against temperature (0, 0.05, 0.15, 0.3, 1.0) by playing
   each against Fox. Where does it become "fun to beat" for a child?
2. Run the ladder with Lion at depth 4, 6 and 8. How much does search add on top
   of the same net?
3. Plot Fox's score against Puppy as `mistake_rate` goes from 0 to 0.5. Why do
   random mistakes hurt so much more than a missing rule?
4. Give Dragon the net as its evaluation (`DeepSearchPlayer(RULES, 1.5,
   evaluate=net_evaluator(load_net("final")))`). Is it stronger at the same time
   budget?
5. Train a value net for checkers. The search, the players and the ladder are
   already shared; what does a checkers `features()` need to know?
