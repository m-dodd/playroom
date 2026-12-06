"""A small numpy value network: "how good is this position for the player to move?".

No deep-learning framework on purpose: the net is tiny (about 3k weights),
trains in a few minutes on a laptop, and keeps the install light.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

FEATURE_COUNT = 38
HIDDEN_COUNT = 64


def features(boards: np.ndarray, movers: np.ndarray) -> np.ndarray:
    """Turn raw boards into inputs, always seen from the mover's side.

    Args:
        boards: (n, 14) rock counts.
        movers: (n,) player to move for each board.

    Returns:
        (n, 38) features: the 14 slots rotated so the mover is "player 0" and
        scaled by total rocks, then for each side's pockets a "lands in own
        store" flag and the size of the capture that pocket would make.
    """
    boards = boards.astype(np.float32)
    rotated = np.where(movers[:, None] == 0, boards, np.roll(boards, 7, axis=1))
    total = np.maximum(rotated.sum(axis=1, keepdims=True), 1.0)

    own_pockets, opp_pockets = rotated[:, 0:6], rotated[:, 7:13]
    own_store_flags = _lands_in_store(own_pockets)
    opp_store_flags = _lands_in_store(opp_pockets)
    own_captures = _capture_sizes(own_pockets, opp_pockets) / total
    opp_captures = _capture_sizes(opp_pockets, own_pockets) / total

    return np.concatenate(
        [rotated / total, own_store_flags, opp_store_flags, own_captures, opp_captures],
        axis=1,
    )


def _lands_in_store(pockets: np.ndarray) -> np.ndarray:
    """1 where a pocket holds exactly enough rocks to finish in its owner's store."""
    distance_to_store = np.arange(6, 0, -1, dtype=np.float32)
    return (pockets == distance_to_store).astype(np.float32)


def _capture_sizes(pockets: np.ndarray, across: np.ndarray) -> np.ndarray:
    """Rocks captured by sowing each pocket, for sowings that stay on this side.

    A pocket with r rocks at position i lands on i + r. If that is still on
    our side, empty, and faces rocks, we would take the opposite pocket + 1.
    Wrap-around captures are rare and left to the search to find.
    """
    count = pockets.shape[0]
    sizes = np.zeros_like(pockets)
    for i in range(6):
        landing = i + pockets[:, i].astype(np.int64)
        on_side = (pockets[:, i] > 0) & (landing <= 5)
        landing_safe = np.minimum(landing, 5)
        rows = np.arange(count)
        landing_empty = pockets[rows, landing_safe] == 0
        opposite_rocks = across[rows, 5 - landing_safe]
        hit = on_side & landing_empty & (opposite_rocks > 0)
        sizes[:, i] = np.where(hit, opposite_rocks + 1, 0)
    return sizes


class ValueNet:
    """One hidden ReLU layer, tanh output in [-1, 1] (lose .. win)."""

    def __init__(self, seed: int = 0) -> None:
        rng = np.random.default_rng(seed)
        self.w1 = rng.normal(0, np.sqrt(2 / FEATURE_COUNT), (FEATURE_COUNT, HIDDEN_COUNT)).astype(np.float32)
        self.b1 = np.zeros(HIDDEN_COUNT, dtype=np.float32)
        self.w2 = rng.normal(0, 0.1, (HIDDEN_COUNT,)).astype(np.float32)
        self.b2 = np.float32(0.0)
        self._adam_state: dict[str, tuple[np.ndarray, np.ndarray]] = {}
        self._adam_steps = 0

    def value(self, inputs: np.ndarray) -> np.ndarray:
        """Forward pass on a batch of feature rows."""
        hidden = np.maximum(inputs @ self.w1 + self.b1, 0.0)
        return np.tanh(hidden @ self.w2 + self.b2)

    def train_step(self, inputs: np.ndarray, targets: np.ndarray, learning_rate: float) -> float:
        """One Adam step on mean squared error; returns the loss."""
        hidden_pre = inputs @ self.w1 + self.b1
        hidden = np.maximum(hidden_pre, 0.0)
        output = np.tanh(hidden @ self.w2 + self.b2)
        error = output - targets
        loss = float(np.mean(error**2))

        grad_out = 2 * error * (1 - output**2) / len(targets)
        grads = {
            "w2": hidden.T @ grad_out,
            "b2": np.sum(grad_out),
        }
        grad_hidden = np.outer(grad_out, self.w2) * (hidden_pre > 0)
        grads["w1"] = inputs.T @ grad_hidden
        grads["b1"] = grad_hidden.sum(axis=0)
        self._adam(grads, learning_rate)
        return loss

    def _adam(self, grads: dict[str, np.ndarray], learning_rate: float) -> None:
        """Adam update (Kingma & Ba 2015) with the usual defaults."""
        beta1, beta2, eps = 0.9, 0.999, 1e-8
        self._adam_steps += 1
        for name, grad in grads.items():
            first, second = self._adam_state.get(name, (np.zeros_like(grad), np.zeros_like(grad)))
            first = beta1 * first + (1 - beta1) * grad
            second = beta2 * second + (1 - beta2) * grad**2
            self._adam_state[name] = (first, second)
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
        """Read weights written by `save`."""
        data = np.load(path)
        net = cls()
        net.w1, net.b1, net.w2 = data["w1"], data["b1"], data["w2"]
        net.b2 = np.float32(data["b2"])
        return net
