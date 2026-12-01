"""Decision 11's analytical search-space partition, in minimization coordinates."""

from __future__ import annotations

import math
import time
from dataclasses import dataclass
from fractions import Fraction
from typing import Any

import numpy as np

from sketch2sim.optim.engine.hypervolume import exact_hypervolume_contributions


def dominance_numbers(points: np.ndarray) -> np.ndarray:
    """Count observed tuples that Pareto-dominate each row (strict on at least one axis).

    One row is one paid observation. Repeated measurements therefore carry their
    multiplicity as dominators of other rows. Identical tuples do not dominate one
    another. The caller selects complete measured outcomes and supplies the objective
    directions in minimization convention before calling this function.
    """
    values = np.asarray(points)
    if values.ndim != 2 or values.shape[1] not in (2, 3):
        raise ValueError("dominance numbers need a matrix of two or three objectives")
    if values.dtype.kind not in "iuf" or not np.isfinite(values).all():
        raise ValueError("dominance numbers require finite real objective values")
    counts = np.empty(len(values), dtype=np.intp)
    for index, point in enumerate(values):
        weakly_better = np.all(values <= point, axis=1)
        strictly_better = np.any(values < point, axis=1)
        counts[index] = np.count_nonzero(weakly_better & strictly_better)
    return counts


def exact_covered_volume(points: np.ndarray, reference: np.ndarray) -> Fraction:
    """Exact union of boxes in the original binary64 minimization units.

    The reference and each complete point have the same two or three finite axes.
    A box reaching beyond the reference in any axis has zero volume.
    """
    points, reference = np.asarray(points), np.asarray(reference)
    if reference.ndim != 1 or len(reference) not in (2, 3):
        raise ValueError("the reference must specify two or three finite objectives")
    if points.ndim == 1 and not points.size:
        points = points.reshape(0, len(reference))
    if points.ndim != 2 or points.shape[1] != len(reference):
        raise ValueError("objective tuples must match the reference width")
    if any(a.dtype.kind not in "iuf" for a in (points, reference)):
        raise ValueError("objective tuples and reference must use finite real values")
    points, reference = (
        points.astype(float, copy=False),
        reference.astype(float, copy=False),
    )
    if not np.isfinite(points).all() or not np.isfinite(reference).all():
        raise ValueError("objective tuples and reference must use finite real values")
    inside = points[np.all(points < reference, axis=1)]
    if not len(inside):
        return Fraction()
    lower = inside.min(axis=0)
    box_volume = math.prod(
        Fraction(float(hi)) - Fraction(float(lo))
        for lo, hi in zip(lower, reference, strict=True)
    )
    # The auxiliary box encloses every observed box. Its exclusive part is precisely
    # the complement of the observed union, including the case of duplicate corners.
    complement = exact_hypervolume_contributions(np.vstack((lower, inside)), reference)[
        0
    ]
    return box_volume - complement


@dataclass
class Leaf:
    path: str
    boundaries: tuple
    indices: np.ndarray
    labelled: int
    reason: str
    reward: Fraction
    bonus: float

    @property
    def score(self) -> Fraction:
        return self.reward + Fraction(self.bonus)

    def contains(self, points: np.ndarray) -> np.ndarray:
        """A zero decision belongs to the positive child, for training and spending."""
        accepted = np.ones(len(points), dtype=bool)
        for svm, positive in self.boundaries:
            accepted &= (svm.decision_function(points) >= 0) == positive
        return accepted

    def evidence(self) -> dict[str, Any]:
        return {
            "path": self.path,
            "visits": len(self.indices),
            "labelled": self.labelled,
            "reason": self.reason,
            "reward": float(self.reward),
            "reward_fraction": [
                str(self.reward.numerator),
                str(self.reward.denominator),
            ],
            "exploration": self.bonus,
            "score": float(self.score),
        }


def fit_leaves(
    inputs: np.ndarray,
    observations: np.ndarray,
    reference: np.ndarray,
    *,
    kept_count: int,
) -> tuple[list[Leaf], list[dict]]:
    """Fit a decision-11 tree on charged coordinates. All-NaN tuples are ineligible.

    Labels measure strict dominance within a node. The SVM decides actual membership
    of both its training examples and every observation without a dominance label.
    """
    from sklearn.svm import SVC

    x, y, ref = (np.asarray(a, dtype=float) for a in (inputs, observations, reference))
    if (
        x.ndim != 2
        or not len(x)
        or not 1 <= kept_count <= x.shape[1]
        or not np.isfinite(x).all()
        or np.any((x < 0) | (x > 1))
        or y.ndim != 2
        or y.shape[0] != len(x)
        or y.shape[1] not in (2, 3)
        or ref.shape != (y.shape[1],)
        or not np.isfinite(ref).all()
    ):
        raise ValueError(
            "partition needs finite unit observations and a matching reference"
        )
    labelled = np.isfinite(y).all(axis=1)
    if not np.all(labelled | np.isnan(y).all(axis=1)):
        raise ValueError("each partition tuple must be complete or wholly excluded")
    volume = exact_covered_volume(y[labelled], ref)
    minimum = kept_count + 1
    leaves: list[Leaf] = []
    splits: list[dict] = []

    def grow(indices: np.ndarray, path: str, boundaries: tuple) -> None:
        measured = indices[labelled[indices]]
        reason = "insufficient measured outcomes"
        if len(measured) >= 2 * minimum:
            ranks = dominance_numbers(y[measured])
            thresholds, counts = np.unique(ranks, return_counts=True)
            reason = "all dominance numbers tied"
            if len(thresholds) > 1:
                cumulative = np.cumsum(counts)[:-1]
                gap = np.argmin(np.abs(2 * cumulative - len(ranks)))
                threshold = int(thresholds[gap])
                group = ranks > threshold
                started = time.perf_counter()
                svm = SVC(C=1, kernel="rbf", gamma="scale").fit(x[measured], group)
                routed = svm.decision_function(x[indices]) >= 0
                low, high = indices[~routed], indices[routed]
                supports = [int(labelled[low].sum()), int(labelled[high].sum())]
                splits.append(
                    {
                        "path": path,
                        "threshold": threshold,
                        "spatial_label_counts": supports,
                        "rank_label_counts": [int((~group).sum()), int(group.sum())],
                        "fit_s": time.perf_counter() - started,
                    }
                )
                if min(supports) >= minimum:
                    grow(low, path + "0", (*boundaries, (svm, False)))
                    grow(high, path + "1", (*boundaries, (svm, True)))
                    return
                reason = "insufficient spatial support after SVM routing"
        leaf_volume = exact_covered_volume(y[measured], ref) if volume else Fraction()
        reward = leaf_volume / volume if volume else Fraction()
        leaves.append(
            Leaf(
                path,
                boundaries,
                indices,
                len(measured),
                reason,
                reward,
                math.sqrt(2 * math.log(len(x)) / len(indices)),
            )
        )

    grow(np.arange(len(x)), "", ())
    leaves.sort(key=lambda leaf: (-leaf.score, leaf.path))
    return leaves, splits


def _tensor_boundary(svm, positive, *, dtype):
    """A differentiable sklearn binary RBF decision for BoTorch's x -> g(x) >= 0."""
    import torch

    vectors = torch.as_tensor(svm.support_vectors_, dtype=dtype)
    coefficients = torch.as_tensor(svm.dual_coef_[0], dtype=dtype)
    intercept = float(svm.intercept_[0])
    gamma = float(svm._gamma)

    def boundary(x):
        exponent = -gamma * (vectors - x).square().sum(dim=-1)
        value = (coefficients * exponent.exp()).sum(dim=-1) + intercept
        return value if positive else -value

    return boundary


class NoLeafCandidate(RuntimeError):
    """No leaf yielded a certified candidate in the current trust box."""

    def __init__(self, attempts, reason=None):
        super().__init__(
            reason or "no certified candidate in any ranked leaf of the trust region"
        )
        self.attempts = attempts


def constrained_candidate(models, leaves, inputs, lower, upper, fixed, seed, restore):
    """Optimize the genuine acquisition on a selected leaf and test the physical map.

    Supplied archive points and a seeded Sobol cloud witness valid starts. Failure to
    find a start is reported as such; it does not establish that a leaf is empty.
    """
    import torch
    from botorch.exceptions.errors import (
        CandidateGenerationError,
        InfeasibilityError,
        OptimizationGradientError,
    )
    from botorch.optim import optimize_acqf

    from sketch2sim.optim.engine.acquisition import (
        NUM_RESTARTS,
        RAW_SAMPLES,
        LogNEHVIWithFeasibility,
    )
    from sketch2sim.optim.engine.designs import sobol_points
    from sketch2sim.optim.engine.models import DTYPE

    torch.manual_seed(int(seed))
    acquisition = LogNEHVIWithFeasibility(models)
    bounds = torch.as_tensor(np.stack([lower, upper]), dtype=DTYPE)
    raw = lower + (upper - lower) * sobol_points(RAW_SAMPLES, len(lower), seed)
    history = inputs[np.all((inputs >= lower) & (inputs <= upper), axis=1)]
    cloud = np.unique(np.vstack((raw, history)), axis=0)
    attempts = []
    for leaf in leaves:
        candidates = cloud[leaf.contains(cloud)]
        attempt = {"path": leaf.path, "feasible_starts": len(candidates)}
        attempts.append(attempt)
        if not len(candidates):
            attempt["reason"] = "no feasible start observed"
            continue
        points = torch.as_tensor(candidates, dtype=DTYPE).unsqueeze(1)
        with torch.no_grad():
            values = torch.cat([acquisition(chunk) for chunk in points.split(32)])
        finite = torch.isfinite(values)
        invalid = torch.nonzero(~finite, as_tuple=True)[0].tolist()
        attempt["invalid_starts"] = [
            {"unit": candidates[i].tolist(), "value": str(float(values[i]))}
            for i in invalid
        ]
        finite_indices = torch.nonzero(finite, as_tuple=True)[0]
        attempt["finite_starts"] = len(finite_indices)
        if not len(finite_indices):
            attempt["reason"] = "no finite acquisition at this leaf's candidate starts"
            continue
        order = finite_indices[
            torch.argsort(values[finite], descending=True, stable=True)[:NUM_RESTARTS]
        ]
        conditions = [
            (_tensor_boundary(svm, positive, dtype=DTYPE), True)
            for svm, positive in leaf.boundaries
        ]
        attempt["rejected_restarts"] = []
        best = None
        for index in order.tolist():
            try:
                candidate, result = optimize_acqf(
                    acquisition,
                    bounds=bounds,
                    q=1,
                    num_restarts=1,
                    batch_initial_conditions=points[index : index + 1],
                    nonlinear_inequality_constraints=conditions,
                    fixed_features=dict(fixed) or None,
                    return_best_only=True,
                    options={"batch_limit": 1, "seed": int(seed)},
                )
            except (
                CandidateGenerationError,
                InfeasibilityError,
                OptimizationGradientError,
            ) as exc:
                attempt["rejected_restarts"].append(
                    {
                        "start": candidates[index].tolist(),
                        "reason": f"{type(exc).__name__}: {exc}",
                    }
                )
                continue
            point = candidate.detach().reshape(-1).cpu().numpy()
            value = float(result.detach().item())
            if (
                not np.isfinite(point).all()
                or not math.isfinite(value)
                or np.any(point < lower)
                or np.any(point > upper)
                or not leaf.contains(point[None, :])[0]
            ):
                continue
            physical, restored = restore(point)
            if (
                np.isfinite(restored).all()
                and np.all(restored >= lower)
                and np.all(restored <= upper)
                and leaf.contains(restored[None, :])[0]
                and (best is None or value > best[0])
            ):
                best = (value, physical, point)
        if best is not None:
            value, physical, raw_point = best
            attempt["reason"] = "verified after restoring physical coordinates"
            attempt["optimizer_unit"] = raw_point.tolist()
            return physical, value, attempts
        attempt["reason"] = (
            "no returned candidate passed bounds and leaf after restoration"
        )
    if any(a["feasible_starts"] for a in attempts) and not any(
        a.get("finite_starts", 0) for a in attempts
    ):
        raise NoLeafCandidate(
            attempts,
            "no finite acquisition at any observed feasible start across ranked leaves",
        )
    raise NoLeafCandidate(attempts)
