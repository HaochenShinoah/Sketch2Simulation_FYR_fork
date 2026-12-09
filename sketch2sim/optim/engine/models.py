"""Surrogate fits for decision-17 densification and its scalar analytical predecessor.

Phase 3 fits one SingleTaskGP per observed objective or eligible scaled slack, using
its own finite readings from converged search rows. The Bernoulli GP classifier
uses all current-base search rows, including stage-1 failures. Inputs use the
declared variable bounds. The objective targets and physical reference are mapped
to the same frozen phase-3 frame and negated for BoTorch maximization. Check rows
are excluded. The scalar harness retains its single-objective fit and baseline.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from numbers import Integral

import numpy as np
import torch
from botorch.fit import fit_gpytorch_mll
from botorch.models import SingleTaskGP
from gpytorch.distributions import MultivariateNormal
from gpytorch.kernels import RBFKernel, ScaleKernel
from gpytorch.likelihoods import BernoulliLikelihood
from gpytorch.means import ConstantMean
from gpytorch.mlls import ExactMarginalLogLikelihood, VariationalELBO
from gpytorch.models import ApproximateGP
from gpytorch.variational import CholeskyVariationalDistribution, VariationalStrategy

from sketch2sim.optim.engine.config import (
    _PROCESS_OBJECTIVES,
    require_process_objectives,
)
from sketch2sim.optim.engine.feasibility import is_null, measured_scaled_slack
from sketch2sim.optim.engine.loop import ObjectiveMissing
from sketch2sim.optim.engine.reference import (
    Frame,
    ReferencePoint,
    minimized,
    objective_value,
)
from sketch2sim.optim.engine.rows import Row, search_rows, stage1_label
from sketch2sim.optim.engine.space import ObjectiveSpec, Space

__all__ = [
    "DensifyModels",
    "densify_lengthscales",
    "fit_densify_models",
    "DTYPE",
    "MIN_GP_ROWS",
    "FeasibilityClassifier",
    "Models",
    "fit_classifier",
    "fit_gp",
    "fit_models",
    "lengthscales",
    "log_p_feasible",
]

DTYPE = torch.double
"""All models work in double precision."""

MIN_GP_ROWS = 2
"""An output is modelled only with at least two rows that carry it."""


def _tensor(values: np.ndarray) -> torch.Tensor:
    return torch.as_tensor(np.asarray(values, dtype=float), dtype=DTYPE)


def fit_gp(train_x: np.ndarray, train_y: np.ndarray) -> SingleTaskGP:
    """One ``SingleTaskGP`` on BoTorch's defaults, fitted by its marginal likelihood."""
    x, y = _tensor(train_x), _tensor(train_y).reshape(-1, 1)
    model = SingleTaskGP(x, y)
    fit_gpytorch_mll(ExactMarginalLogLikelihood(model.likelihood, model))
    model.eval()
    return model


class FeasibilityClassifier(ApproximateGP):
    """A variational GP over the stage-1 labels, its inducing points the inputs."""

    def __init__(self, inducing_points: torch.Tensor) -> None:
        distribution = CholeskyVariationalDistribution(inducing_points.size(0))
        strategy = VariationalStrategy(
            self, inducing_points, distribution, learn_inducing_locations=False
        )
        super().__init__(strategy)
        self.mean_module = ConstantMean()
        self.covar_module = ScaleKernel(
            RBFKernel(ard_num_dims=inducing_points.size(-1))
        )

    def forward(self, x: torch.Tensor) -> MultivariateNormal:
        return MultivariateNormal(self.mean_module(x), self.covar_module(x))


def fit_classifier(
    train_x: np.ndarray, labels: np.ndarray, seed: int
) -> FeasibilityClassifier:
    """The classifier fitted on 0/1 labels: ``VariationalELBO`` maximized with BoTorch's
    ``fit_gpytorch_mll`` (point 11; seeded). The model carries ``train_inputs`` and
    ``train_targets``, which BoTorch's fit reads."""
    x = _tensor(train_x)
    y = _tensor(labels).reshape(-1)
    torch.manual_seed(int(seed))
    model = FeasibilityClassifier(x).to(DTYPE)
    likelihood = BernoulliLikelihood().to(DTYPE)
    model.train_inputs = (x,)
    model.train_targets = y
    fit_gpytorch_mll(VariationalELBO(likelihood, model, num_data=y.numel()))
    model.eval()
    likelihood.eval()
    return model


def log_p_feasible(classifier: FeasibilityClassifier, x: torch.Tensor) -> torch.Tensor:
    """``log P(feasible | x) = log_ndtr(mu / sqrt(1 + sigma^2))`` over the last dim of x."""
    latent = classifier(x)
    mean, variance = latent.mean, latent.variance.clamp_min(0.0)
    return torch.special.log_ndtr(mean / torch.sqrt(1.0 + variance))


def lengthscales(model: SingleTaskGP, dims: Sequence[int]) -> np.ndarray:
    """The ARD lengthscales of a fitted GP over the given input dims (the trust region's
    weights, point 10)."""
    kernel = model.covar_module
    while not hasattr(kernel, "lengthscale") or kernel.lengthscale is None:
        kernel = kernel.base_kernel
    values = kernel.lengthscale.detach().reshape(-1).cpu().numpy()
    return np.asarray([values[i] for i in dims], dtype=float)


@dataclass
class Models:
    """The fitted models of one proposal: the objective GP and the slack GPs (``None``
    where an output has fewer than :data:`MIN_GP_ROWS` rows), and the classifier."""

    objective: SingleTaskGP | None
    slacks: Mapping[str, SingleTaskGP]
    classifier: FeasibilityClassifier
    baseline_x: np.ndarray
    left_out: Mapping[str, str]


def fit_models(
    search_x: np.ndarray,
    labels: np.ndarray,
    objective: np.ndarray,
    slacks: Mapping[str, np.ndarray],
    seed: int,
) -> Models:
    """Fit every model of one proposal. ``search_x`` holds one input row per search row,
    ``labels`` their stage-1 labels; ``objective`` and each ``slacks`` array hold one value
    per search row, ``nan`` where the row failed or the value is ``null``."""
    x = np.asarray(search_x, dtype=float)
    torch.manual_seed(int(seed))
    left_out: dict[str, str] = {}
    obj = np.asarray(objective, dtype=float)
    rows = np.isfinite(obj)
    objective_gp = _fit_outputs(x, {"objective": obj}, left_out).get("objective")
    targets = {key: np.asarray(values, dtype=float) for key, values in slacks.items()}
    slack_gps = _fit_outputs(x, targets, left_out)
    classifier = fit_classifier(x, np.asarray(labels, dtype=float), seed)
    baseline = x[rows] if rows.any() else x[:0]
    return Models(objective_gp, slack_gps, classifier, baseline, left_out)


@dataclass
class DensifyModels:
    """One fit on a current-base search ledger, in the frozen phase-3 coordinates."""

    objective_ids: tuple[str, ...]
    objectives: Mapping[str, SingleTaskGP]
    slacks: Mapping[str, SingleTaskGP]
    classifier: FeasibilityClassifier
    baseline_x: np.ndarray
    baseline_eval_ids: tuple[int, ...]
    ref_point: np.ndarray | None
    left_out: Mapping[str, str]
    classifier_only_reason: str | None


def _baseline_slacks(
    row: Row, required: set[str], modelled: Mapping[str, SingleTaskGP]
) -> bool:
    """Whether the two recorded slack maps support this row as a baseline input.

    Modelled constraints are sampled by qLogNEHVI, including at inputs with a null
    reading. Every constraint without a GP must have a measured nonnegative slack.
    """
    gate = row["gate"]
    signed, scaled = gate.get("slacks"), gate.get("scaled_slacks")
    if not isinstance(signed, Mapping) or not isinstance(scaled, Mapping):
        return False
    if set(signed) != required or set(scaled) != required:
        return False
    for name in required:
        if name in modelled and signed[name] is None and scaled[name] is None:
            continue
        value = measured_scaled_slack(row, name)
        if value is None or (name not in modelled and signed[name] < 0):
            return False
    return True


def _normal_reference(
    frame: Frame | None,
    reference: ReferencePoint | None,
    objectives: Sequence[ObjectiveSpec],
    complete_observation: bool,
) -> np.ndarray | None:
    """Map the frozen physical reference with the exact same transform as the GP targets."""
    if frame is None and reference is None and not complete_observation:
        return None
    if frame is None or reference is None:
        raise ValueError(
            "the frozen phase-3 frame and physical reference are required together"
        )
    names = {objective.id for objective in objectives}
    if any(
        not isinstance(mapping, Mapping) or set(mapping) != names
        for mapping in (frame.ideal, frame.nadir, reference.values)
    ):
        raise ValueError("the frozen frame or reference has different objective IDs")
    if any(
        isinstance(item.n_rows, bool)
        or not isinstance(item.n_rows, Integral)
        or item.n_rows < 1
        for item in (frame, reference)
    ):
        raise ValueError(
            "the frozen frame and reference each require a positive row count"
        )
    if not set(frame.flat) <= names:
        raise ValueError("the frozen frame contains an unknown flat objective")
    values = []
    for objective in objectives:
        name = objective.id
        lo, hi, ref = frame.ideal[name], frame.nadir[name], reference.values[name]
        if any(is_null(v) for v in (lo, hi, ref)):
            raise ValueError(
                f"the frozen frame or reference contains an invalid {name}"
            )
        span = minimized(hi, objective) - minimized(lo, objective)
        if not np.isfinite(span) or span < 0 or (span != 0 and name in frame.flat):
            raise ValueError(f"the frozen frame has an inconsistent range for {name}")
        value = -frame.normalize(ref, objective)
        if not np.isfinite(value):
            raise ValueError(
                f"the normalized frozen reference is not finite for {name}"
            )
        values.append(value)
    return np.asarray(values, dtype=float)


def _fit_outputs(
    x: np.ndarray, targets: Mapping[str, np.ndarray], omitted: dict[str, str]
) -> dict[str, SingleTaskGP]:
    """Use each output's own observed rows; NaNs mark failed or unmeasured readings."""
    gps = {}
    for name, target in targets.items():
        observed = np.isfinite(target)
        if observed.sum() < MIN_GP_ROWS:
            omitted[name] = f"fewer than {MIN_GP_ROWS} rows carry it"
        else:
            gps[name] = fit_gp(x[observed], target[observed])
    return gps


def fit_densify_models(
    rows: Sequence[Row],
    *,
    base_case_id: str,
    space: Space,
    frame: Frame | None,
    reference: ReferencePoint | None,
    required_slacks: Sequence[str],
    seed: int,
    missing_inputs: Sequence[str] = (),
) -> DensifyModels:
    """Fit phase 3 on the current base's search rows and keep the baseline selection.

    ``required_slacks`` names the complete gate, including completion-outlet checks.
    The caller supplies known objective input gaps in ``missing_inputs`` before any fit.
    The physical objective triple must be complete on every converged process row.
    Per-output observations in a general analytical dataset may be sparse.
    """
    if missing_inputs:
        raise ObjectiveMissing(
            "missing required objective inputs: " + ", ".join(missing_inputs)
        )
    specs = space.spec.objectives
    names = tuple(o.id for o in specs)
    slack_names = tuple(space.spec.gp_slacks)
    required = set(required_slacks)
    if (
        len(names) < 2
        or len(set(names)) != len(names)
        or any(not isinstance(name, str) or not name for name in names)
    ):
        raise ValueError("densification needs at least two distinct objective IDs")
    if (
        isinstance(required_slacks, str)
        or len(required) != len(required_slacks)
        or any(not isinstance(k, str) or not k for k in required)
    ):
        raise ValueError("the required slack IDs must be distinct nonempty strings")
    if (
        len(set(slack_names)) != len(slack_names)
        or not set(slack_names) <= required
        or set(names) & required
    ):
        raise ValueError(
            "each GP slack must be a distinct required constraint, separate from the objectives"
        )
    physical = bool(set(names).intersection(_PROCESS_OBJECTIVES))
    if physical:
        require_process_objectives(names)
        if any(o.direction != "min" for o in specs):
            raise ValueError("the three physical objectives must all be minimized")
    current = search_rows(rows, base_case_id)
    if not current:
        raise ValueError(
            "no current-base search rows are available to fit the classifier"
        )
    labels = np.asarray([stage1_label(row) for row in current], dtype=float)
    x = space.unit_matrix(row["x"] for row in current)
    targets = {name: np.full(len(current), np.nan) for name in names}
    for i, row in enumerate(current):
        if not labels[i]:
            continue
        for name in names:
            value = objective_value(row, name)
            if value is None:
                if physical:
                    raise ObjectiveMissing(
                        f"row {row['eval_id']}: required objective {name} is null"
                    )
            else:
                targets[name][i] = value
    complete = np.isfinite(np.column_stack(tuple(targets.values()))).all(axis=1)
    ref = _normal_reference(frame, reference, specs, bool(complete.any()))
    for objective in specs:
        values = targets[objective.id]
        for i in np.flatnonzero(np.isfinite(values)):
            values[i] = (
                -frame.normalize(values[i], objective) if frame is not None else np.nan
            )
            if frame is not None and not np.isfinite(values[i]):
                raise ValueError(
                    f"nonfinite normalized objective {objective.id} in row {current[i]['eval_id']}"
                )
    slack_targets = {
        name: np.asarray(
            [
                measured_scaled_slack(row, name) if labels[i] else None
                for i, row in enumerate(current)
            ],
            dtype=float,
        )
        for name in slack_names
    }
    torch.manual_seed(int(seed))
    omitted: dict[str, str] = {}
    objectives = _fit_outputs(x, targets, omitted)
    slacks = _fit_outputs(x, slack_targets, omitted)
    ids = [
        i
        for i, row in enumerate(current)
        if complete[i] and _baseline_slacks(row, required, slacks)
    ]
    reason = None
    if ref is None:
        reason = "no frozen reference at sparse startup"
    elif len(objectives) < len(names):
        reason = "insufficient observations for: " + ", ".join(
            n for n in names if n not in objectives
        )
    elif not ids:
        reason = "no eligible complete baseline observation"
    return DensifyModels(
        names,
        objectives,
        slacks,
        fit_classifier(x, labels, seed),
        x[ids],
        tuple(current[i]["eval_id"] for i in ids),
        ref,
        omitted,
        reason,
    )


def densify_lengthscales(
    models: DensifyModels, dims: Sequence[int]
) -> np.ndarray | None:
    """Geometric ARD shape over all objective models, or an isotropic classifier-only box."""
    if models.classifier_only_reason is not None:
        return None
    if (
        len(dims) == 0
        or len(set(dims)) != len(dims)
        or any(
            isinstance(i, bool) or not isinstance(i, Integral) or i < 0 for i in dims
        )
    ):
        raise ValueError("kept ARD dimensions must be distinct nonnegative indices")
    try:
        scales = np.stack(
            [
                lengthscales(models.objectives[name], dims)
                for name in models.objective_ids
            ]
        )
    except IndexError as exc:
        raise ValueError(
            "a kept dimension exceeds the objective GP input width"
        ) from exc
    if (
        scales.ndim != 2
        or scales.shape[1] != len(dims)
        or not np.isfinite(scales).all()
        or np.any(scales <= 0)
    ):
        raise ValueError(
            "objective ARD lengthscales must be positive and finite on kept axes"
        )
    logs = np.mean(np.log(scales), axis=0)
    weights = np.exp(logs - logs.mean())
    if not np.isfinite(weights).all() or np.any(weights <= 0):
        raise ValueError("objective ARD box weights must be positive and finite")
    return weights
