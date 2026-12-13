"""Clippy's brain, in PyTorch. Read this file to see the whole model.

Two small networks, both plain stacks of linear layers with ReLU between them:

  ClippyBrain.scorer   68 numbers about (position, one legal move)
                         -> Linear 68 -> 128 -> ReLU
                         -> Linear 128 -> 128 -> ReLU
                         -> Linear 128 -> 1          one score for that move
  The scores of all legal moves go through a softmax: a probability for each move.

  ClippyBrain.critic   34 numbers about the position
                         -> Linear 34 -> 64 -> ReLU -> Linear 64 -> 1
  "How well do I usually do from here?" Only used while training, as the baseline
  that tells a move whether it did better or worse than expected.

No dropout, on purpose. PPO compares a move's probability before and after an
update; dropout adds random noise to both and spoils that comparison. And
dropout fights overfitting to a fixed data set, while self-play makes fresh games
forever. (If training ever wobbles, LayerNorm between layers is the usual fix.)

The game itself plays with a numpy copy of `scorer` (clippy.py `Net`): the same
arithmetic, so the web server doesn't need to import torch.
"""

from __future__ import annotations

from itertools import pairwise

import numpy as np
import torch
from torch import nn

from playroom.games.spark_valley.clippy import HIDDEN_DIMS, INPUT_DIM, STATE_DIM, Net

CRITIC_HIDDEN = 64
OUTPUT_START_SCALE = 0.05  # begin with nearly equal scores, so early play is close to random


class ClippyBrain(nn.Module):
    """The move scorer and the position critic, together."""

    def __init__(self, hidden: tuple[int, ...] = HIDDEN_DIMS) -> None:
        super().__init__()
        sizes = (INPUT_DIM, *hidden)
        layers: list[nn.Module] = []
        for inputs, outputs in pairwise(sizes):
            layers += [nn.Linear(inputs, outputs), nn.ReLU()]
        layers.append(nn.Linear(sizes[-1], 1))
        self.scorer = nn.Sequential(*layers)
        self.critic = nn.Sequential(
            nn.Linear(STATE_DIM, CRITIC_HIDDEN), nn.ReLU(), nn.Linear(CRITIC_HIDDEN, 1)
        )
        with torch.no_grad():
            self.scorer[-1].weight.mul_(OUTPUT_START_SCALE)

    def move_scores(self, rows: torch.Tensor) -> torch.Tensor:
        """One score per row (each row: position facts + one move's facts)."""
        return self.scorer(rows).squeeze(1)

    def position_value(self, state_rows: torch.Tensor) -> torch.Tensor:
        """The critic's guess at the return from each position."""
        return self.critic(state_rows).squeeze(1)

    def to_numpy_net(self) -> Net:
        """A numpy copy of the scorer, for playing without torch."""
        linear = [m for m in self.scorer if isinstance(m, nn.Linear)]
        return Net([(m.weight.detach().numpy().T.copy(), m.bias.detach().numpy().copy()) for m in linear])

    def load_numpy_net(self, net: Net) -> None:
        """Start from saved weights (training can be resumed)."""
        linear = [m for m in self.scorer if isinstance(m, nn.Linear)]
        with torch.no_grad():
            for module, (weights, bias) in zip(linear, net.layers, strict=True):
                module.weight.copy_(torch.from_numpy(weights.T.copy()))
                module.bias.copy_(torch.from_numpy(bias))


def segment_log_softmax(scores: torch.Tensor, segment_ids: torch.Tensor, segments: int) -> torch.Tensor:
    """Log-softmax inside each decision's own group of candidate moves.

    `scores` holds every decision's candidate scores end to end; `segment_ids[i]`
    says which decision row i belongs to. (Decisions have different numbers of
    legal moves, so this avoids padding.)
    """
    peak = torch.full((segments,), -1e30).scatter_reduce(0, segment_ids, scores, reduce="amax")
    shifted = scores - peak[segment_ids]
    total = torch.zeros(segments).index_add(0, segment_ids, shifted.exp())
    return shifted - total.log()[segment_ids]


def describe() -> str:
    """The model as text: layers and parameter counts."""
    brain = ClippyBrain()
    count = sum(p.numel() for p in brain.parameters())
    return f"{brain}\n{count:,} parameters"


if __name__ == "__main__":
    print(describe())
    assert np.isfinite(ClippyBrain().to_numpy_net().layers[0][0]).all()
