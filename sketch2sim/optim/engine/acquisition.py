"""The acquisition of phase 2 and the proposal inside the trust region (point 11 of
``orch_decisions_m_optimizer.md``, 2026-11-28, auto mode, for Haochen's confirmation; the
M2 cell: "BoTorch qLogNEI minimizing OpEx, with the measurable slacks as GP outputs, the
feasibility classifier and the trust region of phase 2").

* :class:`LogNEIWithFeasibility` is the one wrapper ``AcquisitionFunction``: qLogNEI(x) +
  log P(feasible | x) at q = 1, with qLogNEI's defaults (``eta`` 1e-3 on the scaled slacks,
  ``fat`` True, ``prune_baseline`` True, ``tau_max`` 1e-2, ``tau_relu`` 1e-6),
  ``X_baseline`` the converged search rows, and one constraint per GP-output slack,
  ``-Z[..., j]`` (BoTorch counts a value below 0 as met). A wrapper, not a subclass:
  qLogNEI's subclasses must not override ``forward``. With no objective model (no
  converged row yet, point 13) it is the classifier term alone.
* :func:`propose` maximizes it with ``optimize_acqf(q=1, num_restarts=10,
  raw_samples=512)`` (:data:`NUM_RESTARTS`, :data:`RAW_SAMPLES`, BoTorch's TuRBO
  tutorial), the kept variables inside the trust region's box and the others fixed at
  their held unit coordinates; it seeds torch's global generator and the raw samples
  with the same int (the sampler, the raw samples, the restarts' pick and the fit's
  retries all draw from them).
"""

from __future__ import annotations

from collections.abc import Mapping

import numpy as np
import torch
from botorch.acquisition import AcquisitionFunction
from botorch.acquisition.logei import qLogNoisyExpectedImprovement
from botorch.acquisition.objective import GenericMCObjective
from botorch.models import ModelListGP
from botorch.optim import optimize_acqf

from sketch2sim.optim.engine.models import DTYPE, Models, log_p_feasible

__all__ = [
    "NUM_RESTARTS",
    "RAW_SAMPLES",
    "LogNEIWithFeasibility",
    "propose",
]

NUM_RESTARTS = 10
RAW_SAMPLES = 512
"""``optimize_acqf``'s restarts and raw samples (BoTorch's TuRBO tutorial; point 11)."""


def _objective(samples: torch.Tensor, X: torch.Tensor | None = None) -> torch.Tensor:
    return samples[..., 0]


def _constraint(index: int):
    def constraint(samples: torch.Tensor) -> torch.Tensor:
        return -samples[..., index]

    return constraint


class LogNEIWithFeasibility(AcquisitionFunction):
    """qLogNEI + log P(feasible | x) at q = 1, or log P alone with no objective model."""

    def __init__(self, models: Models) -> None:
        if models.objective is None or len(models.baseline_x) == 0:
            super().__init__(model=models.classifier)
            self.classifier = models.classifier
            self.slack_ids = tuple(models.slacks)
            self.qlognei = None
            return
        gps = [models.objective, *models.slacks.values()]
        model = ModelListGP(*gps)
        super().__init__(model=model)
        self.classifier = models.classifier
        self.slack_ids = tuple(models.slacks)
        constraints = [_constraint(j) for j in range(1, len(gps))] or None
        self.qlognei = qLogNoisyExpectedImprovement(
            model=model,
            X_baseline=torch.as_tensor(models.baseline_x, dtype=DTYPE),
            objective=GenericMCObjective(_objective),
            constraints=constraints,
        )

    def forward(self, X: torch.Tensor) -> torch.Tensor:
        log_p = log_p_feasible(self.classifier, X).sum(dim=-1)
        if self.qlognei is None:
            return log_p
        return self.qlognei(X) + log_p


def propose(
    models: Models,
    lower: np.ndarray,
    upper: np.ndarray,
    fixed: Mapping[int, float],
    seed: int,
) -> tuple[np.ndarray, float]:
    """One candidate (unit coordinates of every searched candidate) and its acquisition
    value. ``lower`` and ``upper`` bound every input (the trust region's box on the kept
    ones); ``fixed`` holds the inputs pinned at their held coordinates."""
    lo = np.asarray(lower, dtype=float)
    up = np.asarray(upper, dtype=float)
    if lo.shape != up.shape or lo.ndim != 1 or np.any(lo > up):
        raise ValueError(
            "lower and upper must be vectors of one length with lower <= upper"
        )
    torch.manual_seed(int(seed))
    acquisition = LogNEIWithFeasibility(models)
    bounds = torch.as_tensor(np.stack([lo, up]), dtype=DTYPE)
    candidate, value = optimize_acqf(
        acquisition,
        bounds=bounds,
        q=1,
        num_restarts=NUM_RESTARTS,
        raw_samples=RAW_SAMPLES,
        fixed_features=dict(fixed) or None,
        options={"seed": int(seed)},
    )
    x = candidate.detach().reshape(-1).cpu().numpy().astype(float)
    for index, held in fixed.items():
        x[index] = held
    return np.clip(x, lo, up), float(value.detach().reshape(-1)[0])
