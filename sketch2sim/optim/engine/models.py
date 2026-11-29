"""The surrogate models of phase 2 (point 11 of ``orch_decisions_m_optimizer.md``,
2026-11-28, auto mode, for Haochen's confirmation; plan 7.1, the engine table, row 2, and
"Failure handling inside the loop").

* **The objective and the slacks**: one BoTorch ``SingleTaskGP`` per output, with BoTorch
  0.18.1's defaults (RBF with ARD and its LogNormal lengthscale prior, the noise prior,
  ``ConstantMean``, ``Standardize``), each fitted with ``fit_gpytorch_mll`` on the
  converged search rows where its output is not ``null``; a check row never trains a
  model (B2). The objective's target is -(normalized objective), maximized.
* **The classifier**: one variational GP classifier with a Bernoulli likelihood
  (GPyTorch), its inducing points all the search rows' inputs (fixed), fitted on every
  search row's 0/1 stage-1 label by ``VariationalELBO`` with ``fit_gpytorch_mll``
  (point 11, as approved; seeded). ``log P(feasible | x) =
  log_ndtr(mu / sqrt(1 + sigma^2))``, "computed in log space so that it stays finite
  where P is tiny". It is fitted whatever the labels ("always on": one behaviour).

Inputs are unit coordinates of every searched candidate (B3), in double precision. Only
this module and :mod:`sketch2sim.optim.engine.acquisition` import torch, GPyTorch and
BoTorch (point 1).
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass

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

__all__ = [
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
    objective_gp = None
    if rows.sum() >= MIN_GP_ROWS:
        objective_gp = fit_gp(x[rows], obj[rows])
    else:
        left_out["objective"] = f"fewer than {MIN_GP_ROWS} rows carry it"
    slack_gps = {}
    for slack_id, values in slacks.items():
        v = np.asarray(values, dtype=float)
        ok = np.isfinite(v)
        if ok.sum() >= MIN_GP_ROWS:
            slack_gps[slack_id] = fit_gp(x[ok], v[ok])
        else:
            left_out[slack_id] = f"fewer than {MIN_GP_ROWS} rows carry it"
    classifier = fit_classifier(x, np.asarray(labels, dtype=float), seed)
    baseline = x[rows] if rows.any() else x[:0]
    return Models(objective_gp, slack_gps, classifier, baseline, left_out)
