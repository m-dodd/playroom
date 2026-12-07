"""The model: features plus a small numpy value network (course chapter 3).

V(s) = "how good is position s for the player about to move", in [-1, 1].

    board (14 ints) --features()--> x (38 floats) --ValueNet.value()--> v in [-1, 1]

No deep-learning framework on purpose: the net is tiny (2,561 weights), trains
in minutes on a laptop, and writing the backprop by hand shows every step.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

FEATURE_COUNT = 38  # 14 scaled slots + 6 + 6 store-landing flags + 6 + 6 capture sizes
HIDDEN_COUNT = 64


def features(boards: np.ndarray, movers: np.ndarray) -> np.ndarray:
    """Turn raw boards into net inputs, always seen from the mover's side.

    The rotation is the key trick. After it, slots 0-5 are always "my"
    pockets and slot 6 "my" store, whoever "I" am. So one net plays both
    seats, every position is training data, and the output always means
    "value for the player to move" (which the sign rule in train.py relies on).

    Args:
        boards: (n, 14) rock counts.
        movers: (n,) player to move for each board.

    Returns:
        (n, 38) features:
            [0:14]  the 14 slots, rotated to the mover, divided by total rocks
            [14:20] my pockets: 1 if sowing it ends in my store (free turn)
            [20:26] their pockets: same, for their store (their threats)
            [26:32] my pockets: rocks I would capture by sowing it, / total
            [32:38] their pockets: rocks they would capture, / total

    Example (start position, 4 rocks): slots all 4/48 = 0.083 except stores;
    store flag only on pocket 2 (4 rocks, 4 steps from the store); no captures.
    """
    boards = boards.astype(np.float32)
    # np.roll by 7 swaps the halves: player 1's pockets 7-12 move to 0-5, store 13 to 6.
    rotated = np.where(movers[:, None] == 0, boards, np.roll(boards, 7, axis=1))
    # Dividing by the total makes 3-rock and 6-rock games look alike to the net.
    total = np.maximum(rotated.sum(axis=1, keepdims=True), 1.0)

    own_pockets, opp_pockets = rotated[:, 0:6], rotated[:, 7:13]
    # Hand-made tactic features: the net could learn these alone, but far more
    # slowly. Free turns and captures are the two tactics that decide Kalah.
    own_store_flags = _lands_in_store(own_pockets)
    opp_store_flags = _lands_in_store(opp_pockets)
    own_captures = _capture_sizes(own_pockets, opp_pockets) / total
    opp_captures = _capture_sizes(opp_pockets, own_pockets) / total

    return np.concatenate(
        [rotated / total, own_store_flags, opp_store_flags, own_captures, opp_captures],
        axis=1,
    )


def _lands_in_store(pockets: np.ndarray) -> np.ndarray:
    """1 where a pocket holds exactly enough rocks to finish in its owner's store.

    Pocket i (0-5) is 6 - i steps from the store, so it earns a free turn
    exactly when it holds 6 - i rocks. Input (n, 6) -> output (n, 6) of 0/1.
    """
    distance_to_store = np.arange(6, 0, -1, dtype=np.float32)  # [6, 5, 4, 3, 2, 1]
    return (pockets == distance_to_store).astype(np.float32)


def _capture_sizes(pockets: np.ndarray, across: np.ndarray) -> np.ndarray:
    """Rocks captured by sowing each pocket, for sowings that stay on this side.

    A pocket with r rocks at position i lands on i + r. If that is still on
    our side, empty, and faces rocks, we would take the opposite pocket + 1.
    Wrap-around captures are rare and left to the search to find.
    """
    count = pockets.shape[0]
    sizes = np.zeros_like(pockets)
    for i in range(6):  # one pocket at a time, vectorised over all n boards
        landing = i + pockets[:, i].astype(np.int64)  # where the last rock would land
        on_side = (pockets[:, i] > 0) & (landing <= 5)
        landing_safe = np.minimum(landing, 5)  # keeps the indexing in range where on_side is False
        rows = np.arange(count)
        landing_empty = pockets[rows, landing_safe] == 0
        # My pocket j faces the other side's pocket 5 - j (in rotated coordinates).
        opposite_rocks = across[rows, 5 - landing_safe]
        hit = on_side & landing_empty & (opposite_rocks > 0)
        sizes[:, i] = np.where(hit, opposite_rocks + 1, 0)
    return sizes


class ValueNet:
    """V(s): one hidden ReLU layer, tanh output in [-1, 1] (sure loss .. sure win).

        x (n, 38) --w1 (38x64), b1--> ReLU --> h (n, 64) --w2 (64), b2--> tanh --> v (n,)

    38 * 64 + 64 + 64 + 1 = 2,561 parameters.
    """

    def __init__(self, seed: int = 0) -> None:
        """Random starting weights. Called once per training run, in train()."""
        rng = np.random.default_rng(seed)
        # He initialisation: std sqrt(2 / fan_in) keeps ReLU activations a sensible size.
        self.w1 = rng.normal(0, np.sqrt(2 / FEATURE_COUNT), (FEATURE_COUNT, HIDDEN_COUNT)).astype(np.float32)
        self.b1 = np.zeros(HIDDEN_COUNT, dtype=np.float32)
        # Small output weights: an untrained net says ~0, "no idea who is winning".
        self.w2 = rng.normal(0, 0.1, (HIDDEN_COUNT,)).astype(np.float32)
        self.b2 = np.float32(0.0)
        # Adam keeps two running averages per parameter, plus a step count for bias correction.
        self._adam_state: dict[str, tuple[np.ndarray, np.ndarray]] = {}
        self._adam_steps = 0

    def value(self, inputs: np.ndarray) -> np.ndarray:
        """Forward pass: (n, 38) features -> (n,) values in [-1, 1]."""
        hidden = np.maximum(inputs @ self.w1 + self.b1, 0.0)
        return np.tanh(hidden @ self.w2 + self.b2)

    def train_step(self, inputs: np.ndarray, targets: np.ndarray, learning_rate: float) -> float:
        """One Adam step on mean squared error toward `targets`; returns the loss.

        The targets (TD(lambda) returns from train.py) are treated as constants:
        no gradient flows through them even though the same net produced them.
        Sutton & Barto call this a semi-gradient method (§9.3).

        Args:
            inputs: (n, 38) features of one game's positions.
            targets: (n,) what V should have output for each.
            learning_rate: Adam step size.
        """
        # Forward pass, keeping intermediates for the backward pass.
        hidden_pre = inputs @ self.w1 + self.b1  # z1 (n, 64)
        hidden = np.maximum(hidden_pre, 0.0)  # h = relu(z1)
        output = np.tanh(hidden @ self.w2 + self.b2)  # v = tanh(z2), (n,)
        error = output - targets
        loss = float(np.mean(error**2))

        # Backward pass: the chain rule, one link at a time.
        # dL/dz2 = dL/dv * dv/dz2 = 2(v - y)/n * (1 - v^2)   [tanh' = 1 - tanh^2]
        grad_out = 2 * error * (1 - output**2) / len(targets)
        grads = {
            "w2": hidden.T @ grad_out,  # dL/dw2 = h^T dL/dz2
            "b2": np.sum(grad_out),  # dL/db2 = sum of dL/dz2
        }
        # dL/dz1 = (dL/dz2 outer w2) * relu'(z1); relu' is 1 where z1 > 0, else 0
        grad_hidden = np.outer(grad_out, self.w2) * (hidden_pre > 0)
        grads["w1"] = inputs.T @ grad_hidden  # dL/dw1 = x^T dL/dz1
        grads["b1"] = grad_hidden.sum(axis=0)  # dL/db1 = column sums of dL/dz1
        self._adam(grads, learning_rate)
        return loss

    def _adam(self, grads: dict[str, np.ndarray], learning_rate: float) -> None:
        """Adam update (Kingma & Ba 2015) with the usual defaults.

        Plain SGD (param -= lr * grad) would also work; Adam scales each
        parameter's step by its own gradient history, so it needs less tuning.
        """
        beta1, beta2, eps = 0.9, 0.999, 1e-8
        self._adam_steps += 1
        for name, grad in grads.items():
            first, second = self._adam_state.get(name, (np.zeros_like(grad), np.zeros_like(grad)))
            first = beta1 * first + (1 - beta1) * grad  # running mean of gradients (momentum)
            second = beta2 * second + (1 - beta2) * grad**2  # running mean of squared gradients
            self._adam_state[name] = (first, second)
            # Both averages start at zero, so early on they are too small: correct for that.
            first_hat = first / (1 - beta1**self._adam_steps)
            second_hat = second / (1 - beta2**self._adam_steps)
            update = learning_rate * first_hat / (np.sqrt(second_hat) + eps)
            setattr(self, name, (getattr(self, name) - update).astype(np.float32))

    def save(self, path: Path) -> None:
        """Write weights to an .npz file."""
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez(path, w1=self.w1, b1=self.b1, w2=self.w2, b2=np.array(self.b2))

    @classmethod
    def load(cls, path: Path) -> ValueNet:
        """Read weights written by `save`.

        This is how the game gets its opponents (players.load_net, used by the
        LEVELS in definition.py). It builds a random net, then replaces the
        four arrays. Adam state is not saved: loaded nets are for playing, not
        for continuing training.
        """
        data = np.load(path)
        net = cls()
        net.w1, net.b1, net.w2 = data["w1"], data["b1"], data["w2"]
        net.b2 = np.float32(data["b2"])
        return net
