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
* **The file.** Decision 17 fixes four phases. E4 chooses only the active variables and
  their log-scaling flags. The workbook and the approved sequence supply all other fields.
* **The ablation switch** (amendment 240, 240.5; X-S1): one of :data:`ABLATIONS`, which
  removes one phase for an experiment and is never part of a run of record.
  :data:`NO_BACKBONE` skips phase 2; :data:`NO_INITIAL_DESIGN` skips phase 1. Only a search
  with the switch set writes :class:`AblatedConfig` (the file and ``ablation``); a search
  without one writes :class:`OptimizerConfig` as before the switch existed.
"""

from __future__ import annotations

import math
import numbers
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Any, Literal, NoReturn, get_args

from pydantic import BaseModel, ConfigDict, Field, model_validator

from sketch2sim.optim.engine.screening import ScreeningResult
from sketch2sim.optim.engine.space import SearchSpec

__all__ = [
    "ABLATIONS",
    "E4_OFFER",
    "ENGINE",
    "FROM_WORKBOOK",
    "KEEP_DEFAULT",
    "LOG_RATIO",
    "NO_BACKBONE",
    "NO_INITIAL_DESIGN",
    "NO_METRIC_RULE",
    "NO_MU_RULE",
    "FOUR_PHASE_UNAVAILABLE",
    "AblatedConfig",
    "Ablation",
    "ConfigError",
    "E4Fields",
    "OptimizerConfig",
    "OptimizerSettings",
    "build_config",
    "check_ablation",
    "check_runnable",
    "default_e4",
    "log_flags",
    "optimizer_settings",
    "require_process_objectives",
    "require_settings_sha256",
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

ENGINE = (
    "screening -> sobol -> epsilon_constraint_cobyqa -> trust_region_qlognehvi (the one "
    "fixed sequence; decided)"
)

FOUR_PHASE_UNAVAILABLE = (
    "Use run_search for production. It checks the four-phase dependencies and blocks "
    "dispatch on unresolved decisions. Scalar qLogNEI is available only through the "
    "analytical harness."
)

Ablation = Literal["no_backbone", "no_initial_design"]
"""The engine's one optional ablation switch (amendment 240, 240.5): a search takes at most
one, and none in a run of record."""

NO_BACKBONE: Ablation = "no_backbone"
"""C10: phase 2 is skipped. Phase 3 takes its frame and its required slacks from the rows of
phases 0 and 1 (the base, screening and init rows returned to their requests) and the rest
of the budget."""

NO_INITIAL_DESIGN: Ablation = "no_initial_design"
"""C11: phase 1 is skipped. The boundary step freezes the reference point and the frame
after phase 0; the backbone keeps its own rule for its starts (no screening row is one)."""

ABLATIONS: tuple[str, ...] = get_args(Ablation)
"""The values of the switch, in the order of :data:`Ablation`."""

_PROCESS_OBJECTIVES = ("capex_MUSD", "opex_MUSD_y", "co2e_kg_t")
_CAP_PREFIX = "min opex_MUSD_y | capex_MUSD <= ideal + "


def require_process_objectives(objectives: Sequence[str]) -> None:
    if tuple(objectives) != _PROCESS_OBJECTIVES:
        raise ConfigError(
            "the four-phase search requires these objectives in order: "
            + ", ".join(_PROCESS_OBJECTIVES)
        )


def require_settings_sha256(digest: str) -> None:
    """A persisted production search points at the full frozen settings digest."""
    if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", digest):
        raise ConfigError(
            "the four-phase search needs the frozen settings_sha256 (64 hexadecimal digits)"
        )


def _subproblems(cap_fraction: str) -> tuple[str, str, str, str, str]:
    return (
        "min capex_MUSD (augmented)",
        "min opex_MUSD_y (augmented)",
        "min co2e_kg_t (augmented)",
        f"{_CAP_PREFIX}{cap_fraction} range",
        "min opex_MUSD_y | capex_MUSD <= cap_a, co2e_kg_t <= cap_b "
        "(largest gap of the archive front)",
    )


FROM_WORKBOOK: tuple[str, ...] = (
    "solve_budget",
    "morris_r",
    "sobol_factor",
    "backbone_evals_per_run",
    "augmentation_delta",
    "cap_fraction_capex",
    "cobyqa_radius_init",
    "cobyqa_radius_final",
    "hv_plateau_pct",
    "hv_window",
    "seed",
)
"""The ``from_workbook`` keys of schemas section 5's example."""

_PATHS = {
    "solve_budget": "optimizer.solve_budget",
    "morris_r": "optimizer.morris_r",
    "sobol_factor": "optimizer.sobol_factor",
    "backbone_evals_per_run": "optimizer.backbone_evals_per_run",
    "augmentation_delta": "optimizer.augmentation_delta",
    "cap_fraction_capex": "optimizer.cap_fraction_capex",
    "cobyqa_radius_init": "optimizer.cobyqa_radius_init",
    "cobyqa_radius_final": "optimizer.cobyqa_radius_final",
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
_BACKBONE_NORMALIZATION = (
    "ideal-nadir of the archive, refreshed after the anchors; caps dimensionless f/cap "
    "- 1 <= 0; measurable slacks divided by their slack_scale (variables.json); TAC "
    "never in the loop"
)
_WARM_START = (
    "among the rows of origin base, init, backbone and densify that phases 0 to 2 use "
    "(the base row and the rows returned to their own requests): the archive point best "
    "for the run's own subproblem (capped run: least violating, ties by lowest OpEx); "
    "with no feasible point, the least-violating converged row among them"
)
_DENSIFY_NORMALIZATION = (
    "ideal-nadir frame of the archive frozen when this phase starts; objectives and the "
    "reference point of search.json (objective units) mapped into it and negated for "
    "BoTorch; slacks divided by their slack_scale"
)


class ConfigError(ValueError):
    """Settings, fields or a configuration the engine refuses."""


def check_ablation(value: Any) -> str | None:
    """``value`` when it is None or one of :data:`ABLATIONS`; anything else is refused."""
    if value is None or (isinstance(value, str) and value in ABLATIONS):
        return value
    raise ConfigError(
        f"the ablation switch must be one of {', '.join(ABLATIONS)} or none, not {value!r}"
    )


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
    # The programmatic defaults reproduce the shipped workbook (schemas sections 5 and 10).
    # The workbook reader below still requires each row in the resolved settings.
    backbone_evals_per_run: int = 30
    augmentation_delta: float = 0.001
    cap_fraction_capex: float = 0.5
    cobyqa_radius_init: float = 0.1
    cobyqa_radius_final: float = 0.001

    def __post_init__(self) -> None:
        for name, minimum in (
            ("solve_budget", 1),
            ("morris_r", 2),
            ("sobol_factor", 1),
            ("backbone_evals_per_run", 1),
            ("hv_window", 1),
            ("seed", 0),
        ):
            value = _integer(getattr(self, name), _PATHS[name], minimum)
            object.__setattr__(self, name, value)
        for name in (
            "hv_plateau_pct",
            "augmentation_delta",
            "cap_fraction_capex",
            "cobyqa_radius_init",
            "cobyqa_radius_final",
        ):
            value = _positive(getattr(self, name), _PATHS[name])
            object.__setattr__(self, name, value)
        if self.cap_fraction_capex >= 1:
            raise ConfigError("optimizer.cap_fraction_capex must be below 1")
        if self.cobyqa_radius_init > 1:
            raise ConfigError("optimizer.cobyqa_radius_init must be at most 1")
        if self.cobyqa_radius_final >= self.cobyqa_radius_init:
            raise ConfigError(
                "optimizer.cobyqa_radius_final must be below optimizer.cobyqa_radius_init"
            )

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


def _positive(value: Any, path: str) -> float:
    if isinstance(value, numbers.Real) and not isinstance(value, bool):
        try:
            number = float(value)
        except OverflowError:
            pass
        else:
            if math.isfinite(number) and number > 0:
                return number
    raise ConfigError(f"{path} must be above 0 and finite, not {value!r}")


def optimizer_settings(settings: Mapping[str, Any]) -> OptimizerSettings:
    """The eleven search settings in the frozen optimizer block."""
    return OptimizerSettings(
        **{key: _leaf(settings, path) for key, path in _PATHS.items()}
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
    """Select positive spans of at least one decade in the parsed bounds' decimal form."""
    flags = {}
    ratio = Fraction(LOG_RATIO)
    for variable_id in kept:
        c = spec.candidate(variable_id)
        lower = float(c.lower)
        if lower <= 0:
            continue
        # The search space holds binary64 values. Their round-trip decimal spellings
        # preserve both the 0.07-to-0.7 decade and the distinction from adjacent floats.
        threshold = ratio * Fraction(str(lower))
        if Fraction(str(float(c.upper))) >= threshold:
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


class BackbonePhase(_Model):
    name: Literal["backbone"]
    solver: Literal["cobyqa"]
    runs: tuple[str, str, str, str, str]
    augmentation_delta: float = Field(gt=0, allow_inf_nan=False, strict=True)
    normalization: str
    backbone_evals_per_run: int = Field(ge=1, strict=True)
    warm_start: str
    on_hidden_failure: Literal["end_run_keep_best (COBYQA callback)"]

    @model_validator(mode="after")
    def _five_subproblems(self) -> BackbonePhase:
        fraction = self.runs[3].removeprefix(_CAP_PREFIX).removesuffix(" range")
        if self.runs != _subproblems(fraction):
            raise ValueError(
                "backbone runs must name the five decided subproblems in order"
            )
        try:
            inside = 0 < float(fraction) < 1
        except (ValueError, OverflowError):
            inside = False
        if not inside:
            raise ValueError(
                "the fourth backbone run must specify a CapEx fraction between 0 and 1"
            )
        return self


class DensifyPhase(_Model):
    name: Literal["densify"]
    acquisition: Literal["qLogNEHVI"]
    classifier: str
    trust_region: Literal["SCBO"]
    q: Literal[1]
    budget_solves: Literal["remainder"]
    normalization: str


class Stopping(_Model):
    hv_plateau_pct: float = Field(gt=0, allow_inf_nan=False, strict=True)
    hv_window: int = Field(ge=1)


class OptimizerConfig(_Model):
    """``optimizer_config.json`` (schemas section 5); accepts the section's example."""

    engine: str
    sequential: Literal[True]
    active_variables: tuple[str, ...] = Field(min_length=1)
    scaling: dict[str, Literal["log"]]
    objectives: tuple[str, ...] = Field(min_length=1)
    outcome_constraints: tuple[str, ...]
    phases: tuple[ScreeningPhase, InitPhase, BackbonePhase, DensifyPhase]
    solve_budget: int = Field(ge=1)
    from_workbook: tuple[str, ...]
    settings_sha256: str
    benchmark_baselines: tuple[str, ...]
    stopping: Stopping
    reference_point: str

    @model_validator(mode="after")
    def _decided_sequence(self) -> OptimizerConfig:
        require_process_objectives(self.objectives)
        if self.settings_sha256 != "…":  # schemas section 5's published example
            require_settings_sha256(self.settings_sha256)
        if self.engine != ENGINE:
            raise ValueError("engine must name the decided four-phase sequence")
        if self.from_workbook != FROM_WORKBOOK:
            raise ValueError(
                "from_workbook must list the eleven settings of schemas section 5"
            )
        unknown = sorted(set(self.scaling) - set(self.active_variables))
        if unknown:
            raise ValueError(f"scaling names variables that are not active: {unknown}")
        if any(not name.strip() for name in self.active_variables):
            raise ValueError("active_variables includes a blank ID")
        if len(set(self.active_variables)) != len(self.active_variables):
            raise ValueError("active_variables repeat")
        screening, init, backbone, densify = self.phases
        d = len(self.active_variables)
        if init.rule != _sobol_rule(d):
            raise ValueError("the Sobol rule must describe the actual kept dimension")
        if init.points % (d + 1):
            raise ValueError(
                "the Sobol point count must be a positive integer multiple of d + 1"
            )
        fixed = (
            ("failed_endpoints", screening.failed_endpoints, _FAILED_ENDPOINTS),
            ("backbone normalization", backbone.normalization, _BACKBONE_NORMALIZATION),
            ("warm_start", backbone.warm_start, _WARM_START),
            ("densify normalization", densify.normalization, _DENSIFY_NORMALIZATION),
            ("classifier", densify.classifier, _CLASSIFIER),
            ("benchmark_baselines", self.benchmark_baselines, ("nsga2", "random")),
            ("reference_point", self.reference_point, "from search.json"),
        )
        for name, actual, expected in fixed:
            if actual != expected:
                raise ValueError(
                    f"{name} differs from the fixed four-phase configuration"
                )
        return self


class AblatedConfig(OptimizerConfig):
    """``optimizer_config.json`` of a search with the ablation switch set (amendment 240,
    240.5): the four-phase configuration, its phases still listed, and ``ablation``, the
    phase the search skips. A search without the switch writes :class:`OptimizerConfig`,
    unchanged, so its file holds no ``ablation`` key."""

    ablation: Ablation


def _sobol_rule(d: int) -> str:
    return f"sobol_factor x (d + 1), d = {d} kept variables"


def _design_phases(
    settings: OptimizerSettings, d: int
) -> tuple[ScreeningPhase, InitPhase]:
    """The Morris and Sobol designs shared with the analytic predecessor harness."""
    return (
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
            rule=_sobol_rule(d),
        ),
    )


def _config_fields(
    settings: OptimizerSettings,
    e4: E4Fields,
    outcome_constraints: Sequence[str],
    settings_sha256: str,
) -> dict[str, Any]:
    if isinstance(outcome_constraints, (str, bytes)) or any(
        not isinstance(name, str) or not name.strip() for name in outcome_constraints
    ):
        raise ConfigError("outcome_constraints must be a sequence of constraint IDs")
    if not isinstance(e4.active_variables, (tuple, list)):
        raise ConfigError("E4 active_variables must be a sequence of variable IDs")
    if not isinstance(e4.scaling, Mapping) or any(
        key not in e4.active_variables or value not in ("linear", "log")
        for key, value in e4.scaling.items()
    ):
        raise ConfigError("E4 scaling must name active variables and use log or linear")
    return {
        "sequential": True,
        "active_variables": list(e4.active_variables),
        "scaling": {k: v for k, v in e4.scaling.items() if v == "log"},
        "outcome_constraints": list(outcome_constraints),
        "solve_budget": settings.solve_budget,
        "settings_sha256": settings_sha256,
        "benchmark_baselines": ["nsga2", "random"],
        "stopping": {
            "hv_plateau_pct": settings.hv_plateau_pct,
            "hv_window": settings.hv_window,
        },
        "reference_point": "from search.json",
    }


def build_config(
    settings: OptimizerSettings,
    e4: E4Fields,
    objectives: Sequence[str],
    outcome_constraints: Sequence[str],
    settings_sha256: str,
    ablation: str | None = None,
) -> OptimizerConfig:
    """Serialize decision 17's four-phase sequence using only E4's two chosen fields; with
    the ablation switch set, as :class:`AblatedConfig` (amendment 240, 240.5)."""
    ablation = check_ablation(ablation)
    config = OptimizerConfig(
        **_config_fields(settings, e4, outcome_constraints, settings_sha256),
        engine=ENGINE,
        objectives=tuple(objectives),
        phases=(
            *_design_phases(settings, len(e4.active_variables)),
            BackbonePhase(
                name="backbone",
                solver="cobyqa",
                runs=_subproblems(str(settings.cap_fraction_capex)),
                augmentation_delta=settings.augmentation_delta,
                normalization=_BACKBONE_NORMALIZATION,
                backbone_evals_per_run=settings.backbone_evals_per_run,
                warm_start=_WARM_START,
                on_hidden_failure="end_run_keep_best (COBYQA callback)",
            ),
            DensifyPhase(
                name="densify",
                acquisition="qLogNEHVI",
                classifier=_CLASSIFIER,
                trust_region="SCBO",
                q=1,
                budget_solves="remainder",
                normalization=_DENSIFY_NORMALIZATION,
            ),
        ),
        from_workbook=FROM_WORKBOOK,
    )
    if ablation is None:
        return config
    return AblatedConfig.model_validate({**config.model_dump(), "ablation": ablation})


def check_runnable(config: OptimizerConfig | None = None) -> NoReturn:
    """The legacy standalone check always raises. Production dispatch uses run_search."""
    raise ConfigError(FOUR_PHASE_UNAVAILABLE)
