"""Sequential acquisitions for decision-17 densification and the scalar analytical harness.

Phase 3 combines qLogNEHVI with the log probability of passing stage 1. A
ModelListGP supplies the normalized objectives and measured slack models. Missing
startup evidence leaves the classifier term alone. The scalar predecessor uses
qLogNEI with its original defaults. Both use the same seeded, single-candidate
optimizer inside the supplied trust-region box with dropped inputs held.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from numbers import Integral

import numpy as np
import torch
from botorch.acquisition import AcquisitionFunction
from botorch.acquisition.logei import qLogNoisyExpectedImprovement
from botorch.acquisition.multi_objective.logei import (
    qLogNoisyExpectedHypervolumeImprovement,
)
from botorch.acquisition.multi_objective.objective import IdentityMCMultiOutputObjective
from botorch.acquisition.objective import GenericMCObjective
from botorch.models import ModelListGP
from botorch.optim import optimize_acqf

from sketch2sim.optim.engine.models import DTYPE, DensifyModels, Models, log_p_feasible

__all__ = [
    "NUM_RESTARTS",
    "RAW_SAMPLES",
    "LogNEIWithFeasibility",
    "LogNEHVIWithFeasibility",
    "propose_densify",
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
    return _maximize(lambda: LogNEIWithFeasibility(models), lower, upper, fixed, seed)


class LogNEHVIWithFeasibility(AcquisitionFunction):
    """Native constrained qLogNEHVI plus the stage-1 classifier at q=1."""

    def __init__(self, models: DensifyModels) -> None:
        self.slack_ids = tuple(models.slacks)
        if models.classifier_only_reason is not None:
            super().__init__(model=models.classifier)
            self.classifier = models.classifier
            self.qlognehvi = None
            return
        objective_gps = [models.objectives[name] for name in models.objective_ids]
        count = len(objective_gps)
        model = ModelListGP(*objective_gps, *models.slacks.values())
        super().__init__(model=model)
        self.classifier = models.classifier
        self.qlognehvi = qLogNoisyExpectedHypervolumeImprovement(
            model=model,
            ref_point=torch.as_tensor(models.ref_point, dtype=DTYPE),
            X_baseline=torch.as_tensor(models.baseline_x, dtype=DTYPE),
            objective=IdentityMCMultiOutputObjective(outcomes=list(range(count))),
            constraints=[_constraint(count + i) for i in range(len(self.slack_ids))]
            or None,
        )

    def forward(self, X: torch.Tensor) -> torch.Tensor:
        log_p = log_p_feasible(self.classifier, X).sum(dim=-1)
        if self.qlognehvi is None:
            return log_p
        return self.qlognehvi(X) + log_p


def propose_densify(
    models: DensifyModels,
    lower: np.ndarray,
    upper: np.ndarray,
    fixed: Mapping[int, float],
    seed: int,
) -> tuple[np.ndarray, float]:
    """Maximize one phase-3 proposal with the same seeded optimizer and held inputs.

    At first construction BoTorch can compile a local extension. The harness/run
    launcher sets TORCH_EXTENSIONS_DIR inside its work area before starting the process.
    """
    lo = np.asarray(lower, dtype=float)
    hi = np.asarray(upper, dtype=float)
    if (
        lo.ndim != 1
        or hi.shape != lo.shape
        or not lo.size
        or not np.isfinite(lo).all()
        or not np.isfinite(hi).all()
        or np.any(lo < 0)
        or np.any(hi > 1)
        or np.any(lo > hi)
    ):
        raise ValueError(
            "densification requires ordered finite unit bounds on each coordinate"
        )
    for index, value in fixed.items():
        if (
            isinstance(index, bool)
            or not isinstance(index, Integral)
            or not 0 <= index < len(lo)
            or not lo[index] <= value <= hi[index]
        ):
            raise ValueError(
                f"invalid held coordinate {index!r} or value {value!r} for the box"
            )
    return _maximize(lambda: LogNEHVIWithFeasibility(models), lo, hi, fixed, seed)


def _maximize(
    acquisition_factory: Callable[[], AcquisitionFunction],
    lower: np.ndarray,
    upper: np.ndarray,
    fixed: Mapping[int, float],
    seed: int,
) -> tuple[np.ndarray, float]:
    lo = np.asarray(lower, dtype=float)
    up = np.asarray(upper, dtype=float)
    if lo.shape != up.shape or lo.ndim != 1 or np.any(lo > up):
        raise ValueError(
            "lower and upper must be vectors of one length with lower <= upper"
        )
    torch.manual_seed(int(seed))
    acquisition = acquisition_factory()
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
