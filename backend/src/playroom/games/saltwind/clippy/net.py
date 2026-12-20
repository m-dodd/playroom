"""Clippy's brain: one small network that scores moves and judges positions.

    state vector --trunk--> e                      (what is going on)
    move row  --+ e -------> score  (one number per candidate move)
    e ---------------------> value  (how well am I doing, ~ chance to win)

The score of every candidate goes through a softmax: that is the policy. The
same weights are used to train (torch, in train.py) and to play (numpy, here),
so the game server never needs torch.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from playroom.games.saltwind.clippy.features import ACTION_DIM, STATE_DIM

HIDDEN = 128
WEIGHTS_DIR = Path(__file__).parent / "weights"

# name -> shape. Same names in the torch model (train.py).
SHAPES = {
    "s1_w": (STATE_DIM, HIDDEN), "s1_b": (HIDDEN,),
    "s2_w": (HIDDEN, HIDDEN), "s2_b": (HIDDEN,),
    "a_w": (ACTION_DIM, HIDDEN), "a_b": (HIDDEN,),
    "sa_w": (HIDDEN, HIDDEN),
    "m_w": (HIDDEN, 64), "m_b": (64,),
    "o_w": (64, 1), "o_b": (1,),
    "v1_w": (HIDDEN, 64), "v1_b": (64,),
    "v2_w": (64, 1), "v2_b": (1,),
}  # fmt: skip


class Net:
    """The forward pass in numpy."""

    def __init__(self, weights: dict[str, np.ndarray]):
        for name, shape in SHAPES.items():
            if weights[name].shape != shape:
                raise ValueError(f"{name}: expected {shape}, got {weights[name].shape}")
        self.w = {name: weights[name].astype(np.float32) for name in SHAPES}

    @classmethod
    def load(cls, path: Path | str) -> Net:
        with np.load(path) as data:
            return cls({name: data[name] for name in SHAPES})

    def save(self, path: Path | str) -> None:
        np.savez(path, **self.w)

    def trunk(self, state: np.ndarray) -> np.ndarray:
        w = self.w
        hidden = np.maximum(state @ w["s1_w"] + w["s1_b"], 0)
        return np.maximum(hidden @ w["s2_w"] + w["s2_b"], 0)

    def scores(self, state: np.ndarray, actions: np.ndarray) -> tuple[np.ndarray, float]:
        """(one score per candidate row, the value of the position)."""
        w = self.w
        e = self.trunk(state)
        z = np.maximum(actions @ w["a_w"] + w["a_b"] + e @ w["sa_w"], 0)
        z = np.maximum(z @ w["m_w"] + w["m_b"], 0)
        logits = (z @ w["o_w"] + w["o_b"])[:, 0]
        v = np.maximum(e @ w["v1_w"] + w["v1_b"], 0) @ w["v2_w"] + w["v2_b"]
        return logits, float(v[0])


def random_weights(seed: int = 0) -> dict[str, np.ndarray]:
    """Small random start (He-style): a brand-new Clippy knows nothing."""
    rng = np.random.default_rng(seed)
    weights = {}
    for name, shape in SHAPES.items():
        if name.endswith("_b"):
            weights[name] = np.zeros(shape, dtype=np.float32)
        else:
            scale = np.sqrt(2.0 / shape[0])
            weights[name] = (rng.standard_normal(shape) * scale).astype(np.float32)
    weights["o_w"] *= 0.01  # start with near-equal scores: close to random play
    weights["v2_w"] *= 0.01
    return weights


def softmax(logits: np.ndarray) -> np.ndarray:
    shifted = np.exp(logits - logits.max())
    return shifted / shifted.sum()
