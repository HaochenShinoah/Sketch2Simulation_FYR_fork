"""The configuration of a search: the optimizer settings, E4's deterministic default and
``optimizer_config.json`` (schemas section 5; points 4 and 5 of
``orch_decisions_m_optimizer.md``, 2026-11-28, auto mode, for Haochen's confirmation).

* **Settings.** :func:`optimizer_settings` reads the ``optimizer`` block of the frozen
  ``settings_resolved.json`` (each leaf a setting ``{value, unit, ...}``, as E1 reads
  them). E3 reads the three stop limits only to decide where the search ends.
* **E4's default** (point 5): rank the searched candidates by their largest normalized
  mu*; keep the :data:`KEEP_DEFAULT` highest (with d <= 6, all), ties by the order of
  ``variables.json`` among the variables that have a mu*; keep as well every variable left
  with fewer than half of its r effects, so the count can exceed 6; when no screening
  metric is usable, keep every candidate (:data:`NO_METRIC_RULE`). A variable that has no
  mu* on any usable metric although enough of its effects survived is kept too, since the
  evidence cannot screen it out (:data:`NO_MU_RULE`; session M's rendering). Log flag:
  lower > 0 and upper >= :data:`LOG_RATIO` x lower. For M3, E4 may keep 6, 7 or 8 of the
  default's ranked first :data:`E4_OFFER`, always with the under-sampled ones.
* **The file** (point 4): one model of section 5 that accepts the section's example as
  shown (M4's form included); M2 writes its own values (:data:`ENGINE_M2`, one objective,
  qLogNEI), and :func:`check_runnable` refuses at run time a file that names qLogNEHVI
  (:data:`QLOGNEHVI_REFUSAL`).
"""

from __future__ import annotations

import math
import numbers
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from sketch2sim.optim.engine.screening import ScreeningResult
from sketch2sim.optim.engine.space import SearchSpec

__all__ = [
    "E4_OFFER",
    "ENGINE_M2",
    "FROM_WORKBOOK",
    "KEEP_DEFAULT",
    "LOG_RATIO",
    "NO_METRIC_RULE",
    "NO_MU_RULE",
    "QLOGNEHVI_REFUSAL",
    "ConfigError",
    "E4Fields",
    "OptimizerConfig",
    "OptimizerSettings",
    "build_config",
    "check_runnable",
    "default_e4",
    "log_flags",
    "optimizer_settings",
]

KEEP_DEFAULT = 6
"""The kept count of E4's default (point 5): every worked count of the approved texts
keeps 6."""

E4_OFFER = 8
"""For M3: E4 may keep 6, 7 or 8 of the default's ranked first 8 (point 5)."""

NO_METRIC_RULE = "no usable metric: nothing screened out"
"""What the default records when no screening metric is usable (point 5)."""

NO_MU_RULE = "no mu* on any usable metric: kept, the evidence cannot screen it out"
"""What the default records for a variable with enough effects but no mu*."""

LOG_RATIO = 10.0
"""A kept variable is log-scaled when lower > 0 and upper >= 10 x lower (point 5)."""

ENGINE_M2 = (
    "screening -> sobol -> trust_region_qlognei (the one fixed sequence; decided)"
)
"""M2's ``engine`` (point 4)."""

QLOGNEHVI_REFUSAL = (
    "qLogNEHVI is M4's phase 2 (decision 14): M2's engine runs qLogNEI on one objective"
)
"""The run-time refusal of a file whose phase 2 names qLogNEHVI (point 4)."""

FROM_WORKBOOK: tuple[str, ...] = (
    "solve_budget",
    "morris_r",
    "sobol_factor",
    "hv_plateau_pct",
    "hv_window",
    "seed",
)
"""The ``from_workbook`` keys of schemas section 5's example."""

_PATHS = {
    "solve_budget": "optimizer.solve_budget",
    "morris_r": "optimizer.morris_r",
    "sobol_factor": "optimizer.sobol_factor",
    "hv_plateau_pct": "optimizer.stopping.hv_plateau_pct",
    "hv_window": "optimizer.stopping.hv_window",
    "seed": "optimizer.seed",
}

_FAILED_ENDPOINTS = (
    "effects dropped; mu* over the surviving effects, normalized by each metric's range"
)
_CLASSIFIER = (
    "always on: one variational GP classifier; log P(feasible | x) added to the log "
    "acquisition"
)
_NORMALIZATION = (
    "ideal-nadir frame of the archive over the base row and the rows of phases 0 and 1 "
    "(from the converged rows when fewer than two of them are feasible; B5), frozen when "
    "this phase starts; objectives and the reference point of search.json (objective "
    "units) mapped into it and negated for BoTorch; slacks divided by their slack_scale; "
    "TAC never in the loop"
)


class ConfigError(ValueError):
    """Settings, fields or a configuration the engine refuses."""


# -- settings ---------------------------------------------------------------------------------


@dataclass(frozen=True)
class OptimizerSettings:
    """The ``optimizer`` block of ``settings_resolved.json``."""

    solve_budget: int
    morris_r: int
    sobol_factor: int
    hv_plateau_pct: float
    hv_window: int
    seed: int

    def stop_limits(self) -> dict[str, Any]:
        """The three stop limits: a changed one lets a finished search be entered again
        (A12c)."""
        return {
            "solve_budget": self.solve_budget,
            "hv_plateau_pct": self.hv_plateau_pct,
            "hv_window": self.hv_window,
        }


def _leaf(settings: Mapping[str, Any], path: str) -> Any:
    node: Any = settings
    for part in path.split("."):
        if not isinstance(node, Mapping) or part not in node:
            raise ConfigError(f"the settings have no {path}")
        node = node[part]
    if not isinstance(node, Mapping) or "value" not in node or "unit" not in node:
        raise ConfigError(f"{path} is not a setting {{value, unit, ...}}: {node!r}")
    return node["value"]


def _integer(value: Any, path: str, minimum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, numbers.Real):
        raise ConfigError(f"{path} must be a whole number, not {value!r}")
    if not isinstance(value, numbers.Integral):
        number = float(value)
        if not math.isfinite(number) or number != int(number):
            raise ConfigError(f"{path} must be a whole number, not {value!r}")
        value = int(number)
    if int(value) < minimum:
        raise ConfigError(f"{path} must be a whole number of at least {minimum}")
    return int(value)


def optimizer_settings(settings: Mapping[str, Any]) -> OptimizerSettings:
    """The optimizer block of the frozen ``settings_resolved.json``."""
    pct = _leaf(settings, _PATHS["hv_plateau_pct"])
    if (
        isinstance(pct, bool)
        or not isinstance(pct, numbers.Real)
        or not math.isfinite(float(pct))
        or not pct > 0
    ):
        raise ConfigError(
            f"optimizer.stopping.hv_plateau_pct must be above 0, not {pct!r}"
        )
    return OptimizerSettings(
        solve_budget=_integer(
            _leaf(settings, _PATHS["solve_budget"]), "solve_budget", 1
        ),
        morris_r=_integer(_leaf(settings, _PATHS["morris_r"]), "morris_r", 2),
        sobol_factor=_integer(
            _leaf(settings, _PATHS["sobol_factor"]), "sobol_factor", 1
        ),
        hv_plateau_pct=float(pct),
        hv_window=_integer(_leaf(settings, _PATHS["hv_window"]), "hv_window", 1),
        seed=_integer(_leaf(settings, _PATHS["seed"]), "seed", 0),
    )


# -- E4's deterministic default (point 5) -----------------------------------------------------


@dataclass(frozen=True)
class E4Fields:
    """E4's two fields, or the default that replaced them, with what decided them."""

    active_variables: tuple[str, ...]
    scaling: Mapping[str, str]
    source: str = "default"
    rules: Mapping[str, str] = field(default_factory=dict)

    def as_json(self) -> dict[str, Any]:
        return {
            "active_variables": list(self.active_variables),
            "scaling": dict(self.scaling),
            "source": self.source,
            "rules": dict(self.rules),
        }

    @classmethod
    def from_json(cls, data: Mapping[str, Any]) -> E4Fields:
        if not isinstance(data, Mapping):
            raise ConfigError("stored E4 fields are not readable: not one JSON object")
        active = data.get("active_variables")
        scaling = data.get("scaling", {})
        rules = data.get("rules", {})
        if (
            not isinstance(active, (list, tuple))
            or not active
            or not all(isinstance(a, str) and a for a in active)
            or not isinstance(scaling, Mapping)
            or not all(
                isinstance(k, str) and v in ("log", "linear")
                for k, v in scaling.items()
            )
            or not isinstance(rules, Mapping)
            or not isinstance(data.get("source", "default"), str)
        ):
            raise ConfigError(f"stored E4 fields are not readable: {data!r}")
        return cls(
            tuple(active),
            dict(scaling),
            str(data.get("source", "default")),
            {str(k): str(v) for k, v in rules.items()},
        )


def log_flags(spec: SearchSpec, kept: Sequence[str]) -> dict[str, str]:
    """The log flags of the default: a kept variable spanning a decade or more."""
    flags = {}
    for variable_id in kept:
        c = spec.candidate(variable_id)
        if c.lower > 0 and c.upper >= LOG_RATIO * c.lower:
            flags[variable_id] = "log"
    return flags


def default_e4(result: ScreeningResult | None, spec: SearchSpec) -> E4Fields:
    """E4's deterministic default over phase 0's result (point 5); ``None`` (an empty
    phase 0, the harness's single-objective runs only) keeps every searched candidate."""
    searched = spec.searched
    rules: dict[str, str] = {}
    if result is None:
        kept = list(searched)
        rules["kept"] = "phase 0 empty (harness): every searched candidate kept"
    elif not result.usable:
        kept = list(searched)
        rules["kept"] = NO_METRIC_RULE
    elif len(searched) <= KEEP_DEFAULT:
        kept = list(searched)
        rules["kept"] = f"d <= {KEEP_DEFAULT}: every searched candidate kept"
    else:
        order = {v: i for i, v in enumerate(searched)}
        ranked = sorted(
            (v for v in searched if result.score.get(v) is not None),
            key=lambda v: (-result.score[v], order[v]),
        )
        chosen = set(ranked[:KEEP_DEFAULT])
        rules["kept"] = f"the {KEEP_DEFAULT} highest normalized mu*"
        for v in searched:
            if v in chosen:
                continue
            if result.undersampled(v):
                chosen.add(v)
                rules[v] = "fewer than half of its r effects: kept"
            elif result.score.get(v) is None:
                chosen.add(v)
                rules[v] = NO_MU_RULE
        kept = [v for v in searched if v in chosen]
    return E4Fields(tuple(kept), log_flags(spec, kept), "default", rules)


# -- optimizer_config.json (point 4) ----------------------------------------------------------


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class ScreeningPhase(_Model):
    name: Literal["screening"]
    design: Literal["morris"]
    morris_r: int = Field(ge=2)
    failed_endpoints: str


class InitPhase(_Model):
    name: Literal["init"]
    design: Literal["sobol"]
    points: int = Field(ge=1)
    rule: str


class BayesPhase(_Model):
    name: Literal["bayes"]
    acquisition: Literal["qLogNEI", "qLogNEHVI"]
    classifier: str
    trust_region: str
    q: Literal[1]
    budget_solves: str
    normalization: str


class Stopping(_Model):
    hv_plateau_pct: float = Field(gt=0)
    hv_window: int = Field(ge=1)


class OptimizerConfig(_Model):
    """``optimizer_config.json`` (schemas section 5); accepts the section's example."""

    engine: str
    sequential: Literal[True]
    active_variables: tuple[str, ...] = Field(min_length=1)
    scaling: dict[str, Literal["log"]]
    objectives: tuple[str, ...] = Field(min_length=1)
    outcome_constraints: tuple[str, ...]
    phases: tuple[ScreeningPhase, InitPhase, BayesPhase]
    solve_budget: int = Field(ge=1)
    from_workbook: tuple[str, ...]
    settings_sha256: str
    benchmark_baselines: tuple[str, ...]
    stopping: Stopping
    reference_point: str

    @model_validator(mode="after")
    def _scaling_on_kept(self) -> OptimizerConfig:
        unknown = sorted(set(self.scaling) - set(self.active_variables))
        if unknown:
            raise ValueError(f"scaling names variables that are not active: {unknown}")
        if len(set(self.active_variables)) != len(self.active_variables):
            raise ValueError("active_variables repeat")
        return self


def build_config(
    settings: OptimizerSettings,
    e4: E4Fields,
    objectives: Sequence[str],
    outcome_constraints: Sequence[str],
    settings_sha256: str,
) -> OptimizerConfig:
    """M2's file (point 4): code fills every field but E4's two."""
    d = len(e4.active_variables)
    return OptimizerConfig(
        engine=ENGINE_M2,
        sequential=True,
        active_variables=tuple(e4.active_variables),
        scaling={k: "log" for k, v in e4.scaling.items() if v == "log"},
        objectives=tuple(objectives),
        outcome_constraints=tuple(outcome_constraints),
        phases=(
            ScreeningPhase(
                name="screening",
                design="morris",
                morris_r=settings.morris_r,
                failed_endpoints=_FAILED_ENDPOINTS,
            ),
            InitPhase(
                name="init",
                design="sobol",
                points=settings.sobol_factor * (d + 1),
                rule=f"sobol_factor x (d + 1), d = {d} kept variables",
            ),
            BayesPhase(
                name="bayes",
                acquisition="qLogNEI",
                classifier=_CLASSIFIER,
                trust_region="SCBO",
                q=1,
                budget_solves="remainder",
                normalization=_NORMALIZATION,
            ),
        ),
        solve_budget=settings.solve_budget,
        from_workbook=FROM_WORKBOOK,
        settings_sha256=settings_sha256,
        benchmark_baselines=("nsga2", "random"),
        stopping=Stopping(
            hv_plateau_pct=settings.hv_plateau_pct, hv_window=settings.hv_window
        ),
        reference_point="from search.json",
    )


def check_runnable(config: OptimizerConfig) -> None:
    """Refuse at run time what M2's engine does not run (point 4)."""
    bayes = config.phases[2]
    if bayes.acquisition != "qLogNEI" or len(config.objectives) != 1:
        raise ConfigError(QLOGNEHVI_REFUSAL)
