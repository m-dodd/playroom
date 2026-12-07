# 6. The map to Sutton & Barto (2nd edition)

If you have the book, this is the reading list for this codebase.

## The short answer

**This is the tic-tac-toe example from §1.5, scaled up with a neural network
(chapter 9) and lambda-returns (chapter 12). That combination is TD-Gammon
(§16.1).**

Read §1.5 first: it describes, with a lookup table, the exact loop in `train()`:
a value per state, greedy moves with occasional exploratory ones, and pulling
each state's value toward the next state's value.

## Section by section

| Code | What it does | Read |
|---|---|---|
| `train()` overall | Learn V from self-play, play greedily on it, explore a little | **§1.5** An Extended Example: Tic-Tac-Toe |
| `_pick_training_move` | Score each move by the value of the state it leads to | **§6.8** Games, Afterstates, and Other Special Cases |
| epsilon schedule | Explore with probability epsilon | **§2.2** Action-value Methods (epsilon-greedy) |
| Learning V of the current policy, policy greedy in V | Evaluation and improvement interleaved | **§4.6** Generalized Policy Iteration |
| `ValueNet` + `train_step` | Function approximation by gradient descent | **§9.3** Stochastic-gradient and Semi-gradient Methods |
| `features()` hand-made features | Feature engineering | **§9.5** Feature Construction for Linear Methods |
| The 38-64-1 network | Nonlinear approximator | **§9.7** Nonlinear Function Approximation: ANNs |
| TD(0) as a special case | One-step bootstrapping | **§6.1** TD Prediction |
| n-step targets as building blocks | Between TD(0) and Monte Carlo | **§7.1** n-step TD Prediction |
| `lambda_returns()` + one update per game | The offline lambda-return algorithm | **§12.1** The λ-return |
| (alternative not used) | Online TD(λ) with eligibility traces | **§12.2** TD(λ) |
| Bunny's temperature | Soft-max action selection | **§2.8** Gradient Bandit Algorithms, **§13.1** |
| Owl and Lion: 2- and 4-move search with V at the leaves | Planning at decision time | **§8.8** Planning at Decision Time, **§8.9** Heuristic Search |
| The whole system | Self-play TD(λ) with a neural net | **§16.1** TD-Gammon |

## Where this code goes beyond the book's examples

1. **Two players, one value function.** The book's algorithms are mostly
   single-agent. Here the "environment" includes an opponent who is the agent
   itself. The fix is to always value positions from the mover's side and flip
   the sign whenever the turn passes (negamax). See chapters 4 and 5.
2. **Turns do not strictly alternate.** Free turns mean the sign flips only
   *sometimes*. A two-player textbook recursion that flips every step would be
   wrong here.
3. **Adam on a batch of one game** instead of per-state SGD. Same objective,
   different optimiser.

## On-policy, model-based, value-based

Classify the method on the usual axes:

| Axis | This code | Why |
|---|---|---|
| Model-free vs model-based | **Uses the model for acting**, learns no model | `step` is the true model; moves are chosen by simulating it |
| Value-based vs policy-based | **Value-based** | Only V is learned; the policy is derived from V |
| On-policy vs off-policy | **On-policy** | Targets come from the epsilon-greedy policy actually played, exploratory moves included |
| Prediction vs control | **Control, via GPI** | Each update improves V for the current policy; the greedy policy improves as V does |
| Tabular vs approximate | **Approximate** | Far too many positions for a table; a 2,561-weight net generalises across them |

## Why not CFR, Q-learning, or policy gradients?

- **CFR** (counterfactual regret minimisation) is built for *imperfect*
  information (poker): it handles hidden cards by averaging strategies over
  information sets. Kalah has nothing hidden, so minimax/alpha-beta search is
  already optimal given enough depth, and RL is a cheap way to get good
  evaluations at every strength.
- **Q-learning** learns Q(s, a). Not needed when the model gives you s' for
  free: V(s') carries the same information with one output instead of six.
- **Policy gradients** (chapter 13) would work, but have higher variance and
  throw away the known model.
- **AlphaZero** (policy + value net + Monte Carlo tree search) is the natural
  next step up. Overkill for a game this size, but a great project: see
  chapter 8, stretch goals.
