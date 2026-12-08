"""The shared search phases and the production entry point for decision 17.

A search emits the four-phase configuration in schemas section 5 after E4 fixes its
variables. The normal entry coordinates E1's ledger, the five COBYQA subproblems
and densification over the full feasible search archive. The analytical
single-objective harness keeps its qLogNEI algorithm.
"""

from __future__ import annotations

import hashlib
import json
import re
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any

import numpy as np
from pydantic import ValidationError

from sketch2sim.optim.engine import backbone
from sketch2sim.optim.engine.config import (
    ABLATIONS,
    NO_BACKBONE,
    NO_INITIAL_DESIGN,
    AblatedConfig,
    ConfigError,
    E4Fields,
    OptimizerConfig,
    OptimizerSettings,
    build_config,
    check_ablation,
    check_runnable,
    default_e4,
    require_process_objectives,
    require_settings_sha256,
)
from sketch2sim.optim.engine.designs import morris_trajectories, sobol_points
from sketch2sim.optim.engine.feasibility import is_null
from sketch2sim.optim.engine.hypervolume import plateau
from sketch2sim.optim.engine.record import (
    CONFIG_JSON,
    SCREENING_JSON,
    RecordError,
    SearchRecord,
    read_json,
)
from sketch2sim.optim.engine.reference import (
    A15_MIN_FEASIBLE,
    FRAME_MIN_FEASIBLE,
    REFERENCE_MARGIN,
    Frame,
    ReferencePoint,
    from_rows,
    measured_feasible,
    objective_value,
    search_reference,
)
from sketch2sim.optim.engine.rows import converged, search_rows
from sketch2sim.optim.engine.screening import (
    RECORDED_EXTRAS,
    SCREENING_METRICS,
    Metric,
    ScreeningResult,
    one_signed,
    screen,
    screening_metrics,
)
from sketch2sim.optim.engine.space import ObjectiveSpec, SearchSpec, Space, stream_seed
from sketch2sim.optim.engine.trust_region import (
    DensifyGeometry,
    TrustRegion,
    box,
    choose_centre,
    eligible_rows,
)
from sketch2sim.optim.evaluator import (
    OPTIMIZATION_ORIGINS,
    REFERENCE_ORIGINS,
    SEARCH_ORIGINS,
    BudgetSpent,
    Evaluation,
    Evaluator,
    Request,
    SearchIdentity,
    reference_cutoff,
)

__all__ = [
    "DRIFT_EVERY",
    "OBJECTIVE_GAP",
    "STOP_BUDGET",
    "STOP_COLLAPSE",
    "STOP_PLATEAU",
    "ObjectiveMissing",
    "Search",
    "SearchResult",
    "SearchHistory",
    "inspect_search_history",
    "random_proposer",
    "run_search",
]

STOP_BUDGET = "solve_budget"
STOP_PLATEAU = "plateau"
STOP_COLLAPSE = "collapse with no new row"
"""The three stops (plan 7.1, "Stopping"; the M2 cell), recorded in ``search.json``."""

DRIFT_EVERY = 25
"""A drift check after every 25th newly stored optimization row (plan 7.1, "Warm-start drift")."""

UNRESOLVED_BACKBONE_RUN = "numerical_identity_unresolved"
"""The one reason of an incomplete backbone run after which phase 3 may still start (the
advising session's word of 2 December 2026, about 20:54), for a caller that opts in
(``densify_after_unresolved``). Such a run ends where the solver re-read a point that the
backbone cannot tie to one measured request, and the runs after it never start. A run
that ends for any other reason, a cap held for review among them, still ends the search
before phase 3; without the opt-in every incomplete backbone does, as before."""

DENSIFY_AFTER_UNRESOLVED = "densify_after_unresolved_backbone"
"""The key of ``search.json`` written when phase 3 starts after such a backbone: the reason,
each run that ended on it (its subproblem number, name, calls, and the identity's context,
candidate rows and own reason) and the subproblem numbers of the runs that never started.
A resume compares it with the replayed backbone and stops by name on a difference."""

UNAUTHENTICATED_SOLVER = "unauthenticated source for the "
"""The start of the identity's own reason when the solver is not the audited SciPy: the
backbone ties a re-read to a measured row only for its native solver. The opt-in never
applies to it, so a search on another solver stops before phase 3 as before (the advising
session's reviewer, 2 December 2026)."""

_MISSING = object()
_SHA256 = re.compile(r"[0-9a-f]{64}")

Row = Mapping[str, Any]

OBJECTIVE_GAP = (
    "the search does not run on a null objective: a converged row without {objective} is "
    "a settings gap (the metrics engine computes no {objective}), not a search condition"
)
"""The refusal of a null objective (the orchestrator's request of 2026-11-28, 22:02, from
``orch_decisions_k_e2_part2.md``): the run reaches the error exit, naming the metric."""


class ObjectiveMissing(ValueError):
    """The objective is null on a converged row, or the metrics engine names it among its
    gaps: the error exit, never a search on nulls. A row that failed stage 1 carries no
    objective by design and does not count (the feasibility-only search of A13 and B5)."""


def _named(missing: Any, metric: str) -> list[str]:
    """What the metrics engine's ``missing`` says of ``metric``: a mapping keyed by metric
    id, or an iterable of metric ids or of "metric: reason" strings."""
    if missing is None:
        return []
    if isinstance(missing, Mapping):
        if metric not in missing:
            return []
        reasons = missing[metric]
        if isinstance(reasons, (tuple, list)):
            return [f"{metric}: {reason}" for reason in reasons]
        return [f"{metric}: {reasons}"]
    if isinstance(missing, str):
        missing = [missing]
    return [str(m) for m in missing if str(m).split(":", 1)[0].strip() == metric]


SPEC_EDITS = "spec_edits.jsonl"
"""A4's bound shrinks of one search (stream A-S3, tier 2): ``<search folder>/
spec_edits.jsonl``, written before E4 and applied to every phase after it. The variables
file is never edited (its hash is part of the search identity)."""

SPEC_EDITS_SHA256 = "spec_edits_sha256"
"""The key of ``search.json`` that freezes the bound shrinks E4 applied: the SHA-256 of
``spec_edits.jsonl`` as E4 read it, written with ``e4``, and only when the file held a
shrink. After E4 the file must stay as it was: a change is refused, never applied to the
rest of the search (delta review of 2 December, should-fix 2)."""

SHRINK_MIN_WIDTH = 0.5
"""A shrink keeps at least half of a variable's interval (``BRIEF_A-S3_self_correction``,
step 3; A4's own check, ``agents.a4_correction.MIN_SHRUNK_WIDTH``, is the same rule)."""


def _spec_edits(record: SearchRecord) -> tuple[dict[str, Any], ...]:
    """The bound shrinks stored beside the record, checked; () without a folder or file."""
    return _spec_edits_read(record)[0]


def _spec_edits_read(
    record: SearchRecord,
) -> tuple[tuple[dict[str, Any], ...], str | None]:
    """The checked bound shrinks stored beside the record, and the SHA-256 of the file's
    bytes when it holds at least one (else None)."""
    folder = record.folder
    if folder is None or not (folder / SPEC_EDITS).exists():
        return (), None
    edits: list[dict[str, Any]] = []
    seen: set[str] = set()
    data = (folder / SPEC_EDITS).read_bytes()
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ConfigError(f"{SPEC_EDITS}: {error}") from None
    for number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            edit = json.loads(line)
        except ValueError as error:
            raise ConfigError(f"{SPEC_EDITS}, line {number}: {error}") from None
        new = edit.get("new_u") if isinstance(edit, dict) else None
        if (
            not isinstance(edit, dict)
            or edit.get("boundary") != "after_screening"
            or not isinstance(edit.get("variable_id"), str)
            or not isinstance(new, list)
            or len(new) != 2
            or not all(
                isinstance(u, (int, float)) and not isinstance(u, bool) for u in new
            )
            or not 0.0 <= new[0] < new[1] <= 1.0
        ):
            raise ConfigError(f"{SPEC_EDITS}, line {number}: not a bound shrink")
        if edit["variable_id"] in seen:
            raise ConfigError(
                f"{SPEC_EDITS}, line {number}: {edit['variable_id']} is shrunk twice"
            )
        seen.add(edit["variable_id"])
        edits.append(edit)
    return tuple(edits), (hashlib.sha256(data).hexdigest() if edits else None)


def _shrunk(spec: SearchSpec, edits: Sequence[Mapping[str, Any]]) -> SearchSpec:
    """A copy of ``spec`` whose shrunk candidates have their new bounds, each a fraction
    of the original interval (0 and 1 keep the original bound exactly); ``spec`` itself
    when there is no edit. A shrink keeps at least half of the width and the base point
    strictly inside, as A4's check does (a variable's class is not in the spec: A4's
    check refuses a hard one)."""
    if not edits:
        return spec
    by_id = {edit["variable_id"]: edit["new_u"] for edit in edits}
    candidates = []
    for c in spec.candidates:
        if c.id in by_id:
            if not c.searched:
                raise ConfigError(f"{SPEC_EDITS}: {c.id} is not a searched candidate")
            lo, hi = by_id.pop(c.id)
            span = c.upper - c.lower
            if hi - lo < SHRINK_MIN_WIDTH:
                raise ConfigError(
                    f"{SPEC_EDITS}: {c.id} keeps {hi - lo:.3f} of its interval; at "
                    f"least {SHRINK_MIN_WIDTH} of its width must stay"
                )
            base_u = (c.initial - c.lower) / span
            if not lo < base_u < hi:
                raise ConfigError(
                    f"{SPEC_EDITS}: the new interval of {c.id} must hold the base point "
                    "strictly inside"
                )
            c = replace(
                c,
                lower=c.lower if lo == 0 else c.lower + lo * span,
                upper=c.upper if hi == 1 else c.lower + hi * span,
            )
        candidates.append(c)
    if by_id:
        raise ConfigError(f"{SPEC_EDITS}: {sorted(by_id)} are not candidates")
    return replace(spec, candidates=tuple(candidates))


def _chosen_e4(e4: Any) -> E4Fields:
    """An ``e4_chooser``'s fields as a resume will read them back from ``search.json``,
    refused before any write when they are not E4's two fields in readable form."""
    if not isinstance(e4, E4Fields):
        raise ConfigError(
            f"the E4 chooser returned {type(e4).__name__}, not E4's fields"
        )
    try:
        data = e4.as_json()
    except (TypeError, ValueError) as error:
        raise ConfigError(
            f"the E4 chooser's fields are not readable: {error}"
        ) from error
    return E4Fields.from_json(data)


@dataclass
class SearchResult:
    """How a search ended, and what it recorded."""

    stop_rule: str | None
    entered: bool
    e4: E4Fields | None = None
    reference: ReferencePoint | None = None
    frame: Frame | None = None
    events: list[dict[str, Any]] = field(default_factory=list)
    backbone: backbone.BackboneResult | None = None
    densify_frame: Frame | None = None


class Search:
    """One search over one base case: the phases as methods, the state between them."""

    def __init__(
        self,
        evaluate: Callable[[Request], Evaluation],
        rows: Callable[[], Sequence[Row]],
        *,
        base_case_id: str,
        spec: SearchSpec,
        settings: OptimizerSettings,
        objective: ObjectiveSpec | None = None,
        record: SearchRecord,
        search_id: str | None = None,
        settings_sha256: str = "…",
        screening_metric_ids: Sequence[str] = SCREENING_METRICS,
        clock: Callable[[], float] = time.perf_counter,
        acquire: Callable[..., tuple[np.ndarray, float]] | None = None,
        proposer: Callable[[Search, int], tuple[dict[str, float], dict[str, Any]]]
        | None = None,
        e4_chooser: Callable[[ScreeningResult | None, SearchSpec], E4Fields]
        | None = None,
        densify_after_unresolved: bool = False,
        ablation: str | None = None,
    ) -> None:
        if objective is not None and objective.id not in [
            o.id for o in spec.objectives
        ]:
            raise ValueError(f"{objective.id!r} is not an objective of the search")
        self._validate_spec(spec)
        if search_id is not None and (
            not isinstance(search_id, str) or not _SHA256.fullmatch(search_id)
        ):
            raise ConfigError(
                "search_id must be the calculated search identity (64 lowercase hexadecimal digits)"
            )
        self.search_id = search_id
        self._evaluate = evaluate
        self._rows = rows
        self.base_case_id = base_case_id
        self.spec = spec
        self.settings = settings
        self.objective = objective or spec.objectives[0]
        self.record = record
        self.settings_sha256 = settings_sha256
        self.screening_metric_ids = tuple(screening_metric_ids)
        self.clock = clock
        self.acquire = acquire
        self.proposer = proposer
        self.e4_chooser = e4_chooser
        self.densify_after_unresolved = densify_after_unresolved is True
        self.ablation = check_ablation(ablation)
        self.space = Space(spec)
        self.e4: E4Fields | None = None
        self.reference: ReferencePoint | None = None
        self.frame: Frame | None = None
        self.events: list[dict[str, Any]] = []

    @staticmethod
    def _validate_spec(spec: SearchSpec) -> None:
        _process_objectives(spec)

    def _validate_e1_access(self) -> None:
        self._validate_spec(self.spec)
        self._checked_search_id()

    # -- the base row and phase 0 ---------------------------------------------------------

    def rows(self) -> Sequence[Row]:
        """Read the E1 ledger only while this search's objective roles remain valid."""
        self._validate_e1_access()
        return self._rows()

    def evaluate(self, request: Request) -> Evaluation:
        """Guard every E1 dispatch. Only converged search rows require the objectives."""
        self._validate_e1_access()
        evaluation = self._evaluate(request)
        row = evaluation.row
        if not request.is_check:
            self._check_row_objectives(row)
        return evaluation

    def _check_row_objectives(self, row: Row) -> None:
        if converged(row):
            for objective in self.spec.objectives:
                if objective_value(row, objective.id) is None:
                    raise ObjectiveMissing(
                        f"row {row.get('eval_id')} ({row.get('origin')}): "
                        + OBJECTIVE_GAP.format(objective=objective.id)
                    )

    def base_row(self) -> Row:
        """The base row: every candidate at its ``initial`` (A13a)."""
        return self.evaluate(Request(x=self.spec.held, origin="base")).row

    def _morris_design(self):
        linear = Space(self.spec)
        trajectories = morris_trajectories(
            len(self.spec.searched),
            self.settings.morris_r,
            stream_seed(self.settings.seed, "morris"),
        )
        return trajectories, [
            [
                linear.x_from_unit(point, ids=self.spec.searched)
                for point in trajectory.points
            ]
            for trajectory in trajectories
        ]

    def screening(self) -> ScreeningResult:
        """Phase 0: r Morris trajectories over the searched candidates (point 6)."""
        trajectories, design = self._morris_design()
        rows = [
            [self.evaluate(Request(x=x, origin="screening")).row for x in path]
            for path in design
        ]
        return self._screening_result(trajectories, rows)

    def _screening_result(self, trajectories, rows) -> ScreeningResult:
        metrics = screening_metrics(self.spec.purity_min, self.screening_metric_ids)
        extras = [Metric(m) for m in RECORDED_EXTRAS] + [
            Metric(o.id) for o in self.spec.objectives
        ]
        return screen(trajectories, rows, self.spec.searched, metrics, extras)

    def choose_kept(self, result: ScreeningResult) -> E4Fields:
        """Choose or reuse E4's fields after the production Morris design."""
        if result is None:
            raise ConfigError("the four-phase search needs its Morris screening result")
        return self._choose_kept(result)

    def _choose_kept(self, result: ScreeningResult | None) -> E4Fields:
        """Persist E4, screening and the config only after the shape and variables validate.

        A stored ``e4`` always wins, so a resume and F1's replay reuse the first choice.
        Otherwise the ``e4_chooser`` (agent A2 through the launcher) chooses, and without
        one ``default_e4`` does, as before the keyword existed."""
        stored = self.record.get("e4", _MISSING)
        e4 = (
            (self.e4_chooser or default_e4)(result, self.spec)
            if stored is _MISSING
            else E4Fields.from_json(stored)
        )
        if stored is _MISSING and self.e4_chooser is not None:
            e4 = _chosen_e4(e4)
        config = self._config(e4)
        space = Space(
            self.post_e4_spec(),
            kept=e4.active_variables,
            log=frozenset(k for k, v in e4.scaling.items() if v == "log"),
        )
        screening = self._screening_json(result, e4, space)
        self._write_design(e4, screening, config)
        self.space, self.e4 = space, e4
        return e4

    def post_e4_spec(self) -> SearchSpec:
        """The spec of every phase after E4: the variables file's, with A4's bound
        shrinks of ``spec_edits.jsonl`` applied (stream A-S3, tier 2). The Morris design
        and its replay keep the original spec. Once the record holds ``e4``, the file
        must be the one E4 applied (``SPEC_EDITS_SHA256``; none when it applied none):
        a line added or removed since, or the file removed, is refused before anything
        is written, on a resume and in F1's replay alike."""
        edits, digest = _spec_edits_read(self.record)
        if self.record.get("e4", _MISSING) is not _MISSING:
            frozen = self.record.get(SPEC_EDITS_SHA256)
            if digest != frozen:
                raise ConfigError(
                    f"{SPEC_EDITS} differs from the bound shrinks that E4 applied "
                    f"({'none' if frozen is None else 'SHA-256 ' + str(frozen)[:12]}; "
                    f"now {'none' if digest is None else 'SHA-256 ' + digest[:12]}): "
                    "a shrink changes the search only at E4"
                )
        return _shrunk(self.spec, edits)

    def _write_design(self, e4: E4Fields, screening: dict, config: dict) -> None:
        if (
            self.search_id is not None
            and self.record.get("search_id") != self.search_id
        ):
            self.record.set("search_id", self.search_id)
        if self.record.get("seed") != self.settings.seed:
            self.record.set("seed", self.settings.seed)
        fields: dict[str, Any] = {"e4": e4.as_json()}
        if "e4" not in self.record.data:  # E4's first write freezes the shrinks it applied
            digest = _spec_edits_read(self.record)[1]
            if digest is not None:
                fields[SPEC_EDITS_SHA256] = digest
        self.record.update(fields)
        # A retry can rebuild screening once the archived algorithm identifies these fields.
        self.record.write_config(config)
        self.record.write_screening(screening)

    def _config(self, e4: E4Fields) -> dict[str, Any]:
        require_settings_sha256(self.settings_sha256)
        config = build_config(
            self.settings,
            e4,
            _process_objectives(self.spec),
            self.spec.gp_slacks,
            self.settings_sha256,
            ablation=self.ablation,
        )
        candidate = config.model_dump(mode="json")
        self._check_replay(candidate)
        return candidate

    def _checked_search_id(self) -> str | None:
        saved = self.record.get("search_id", _MISSING)
        if saved is not _MISSING and (
            not isinstance(saved, str) or not _SHA256.fullmatch(saved)
        ):
            raise ConfigError("the stored search_id is not a valid search identity")
        folder = self.record.folder
        if (
            folder is not None
            and folder.parent.name.casefold() == "search"
            and _SHA256.fullmatch(folder.name)
        ):
            if saved is not _MISSING and saved != folder.name:
                raise ConfigError(
                    "the stored search_id disagrees with the search folder"
                )
            saved = folder.name
        if saved is _MISSING:
            return None
        if self.search_id is None:
            raise ConfigError(
                "replaying an identified search needs its calculated search_id"
            )
        if saved != self.search_id:
            raise ConfigError(
                "the stored search_id differs from the calculated search identity"
            )
        return saved

    def _stored_config(self) -> dict[str, Any] | None:
        folder = self.record.folder
        if folder is None:
            return self.record.memory_config
        if any(
            (folder / name).exists()
            for name in ("rows.jsonl", "summary.json", "run.json")
        ):
            raise ConfigError("the destination contains a predecessor harness record")
        path = folder / CONFIG_JSON
        if not path.exists():
            return None
        try:
            prior = read_json(path)
        except RecordError as error:
            raise ConfigError(str(error)) from error
        if not isinstance(prior, dict):
            raise ConfigError(
                "the stored optimizer_config.json is not a configuration object"
            )
        return prior

    def _check_replay(
        self, candidate: dict[str, Any], *, inspect_rows: bool = True
    ) -> None:
        """Check the archived algorithm and A11b identity before any E4 output changes."""
        saved_id = self._checked_search_id()
        seed = self.record.get("seed", _MISSING)
        if seed is not _MISSING and (
            type(seed) is not int or seed != self.settings.seed
        ):
            raise ConfigError("the stored seed differs from the current search")

        prior = self._stored_config()
        has_e4 = "e4" in self.record.data
        if prior is None:
            folder = self.record.folder
            later_state = any(
                self.record.get(key) is not None
                for key in ("stop_rule", "reference_point", "frame")
            )
            # A5 may have supplied its two fields before this first serialization.
            # A matching search id identifies that fresh record without a prior config.
            unidentified_e4 = has_e4 and (
                self.search_id is None or saved_id != self.search_id
            )
            if (
                unidentified_e4
                or later_state
                or (folder is not None and (folder / SCREENING_JSON).exists())
            ):
                raise ConfigError(
                    "the stored search has no optimizer_config.json to identify its algorithm"
                )
            if inspect_rows and any(
                row.get("origin") not in ("base", "screening") for row in self.rows()
            ):
                raise ConfigError(
                    "post-screening rows have no identifying optimizer_config.json"
                )
            return
        if not has_e4:
            raise ConfigError("the stored configuration has no corresponding E4 record")
        # A file with the ablation switch is read as AblatedConfig, one without as before.
        model = AblatedConfig if "ablation" in prior else OptimizerConfig
        try:
            previous = model.model_validate(prior)
        except ValidationError as error:
            raise ConfigError(
                "the stored optimizer_config.json is not a valid four-phase configuration"
            ) from error
        stored_ablation = getattr(previous, "ablation", None)
        if stored_ablation != self.ablation:
            raise ConfigError(
                "the stored four-phase configuration disagrees on the ablation switch "
                f"(stored {stored_ablation or 'none'}, given {self.ablation or 'none'})"
            )
        require_settings_sha256(previous.settings_sha256)
        for key, value in previous.model_dump(mode="json").items():
            if (
                key not in ("settings_sha256", "solve_budget", "stopping")
                and value != candidate[key]
            ):
                raise ConfigError(
                    f"the stored four-phase configuration disagrees on {key}"
                )
        if previous.settings_sha256 != self.settings_sha256 and (
            self.search_id is None or saved_id != self.search_id
        ):
            raise ConfigError(
                "a changed settings_sha256 needs the same calculated and stored search_id"
            )

        if inspect_rows and any(row.get("origin") == "bayes" for row in self.rows()):
            raise ConfigError(
                "predecessor bayes rows cannot be relabelled as a four-phase search"
            )

    def _screening_json(
        self, result: ScreeningResult | None, e4: E4Fields, space: Space
    ) -> dict[str, Any]:
        out: dict[str, Any] = {
            "not_searched": list(self.spec.not_searched),
            "kept": list(space.kept),
            "rules": dict(e4.rules),
        }
        if result is None:
            out["phase_0"] = "empty (harness)"
            return out
        flags = {}
        for v in space.kept:
            value, reason = one_signed(result, v, self.spec.objectives)
            flags[v] = {"one_signed": value, "reason": reason}
        out.update(
            {
                "r": result.r,
                "metrics_used": list(result.usable),
                "metrics_skipped": dict(result.skipped),
                "ranges": dict(result.ranges),
                "variables": {
                    v: {
                        "effects_survived": result.survived[v],
                        "effects_survived_by_metric": {
                            name: sum(value is not None for value in effects)
                            for name, effects in result.effects[v].items()
                        },
                        "mu_star": dict(result.mu_star[v]),
                        "normalized_mu_star": dict(result.normalized[v]),
                        "score": result.score[v],
                        "kept": v in space.kept,
                        **flags.get(v, {}),
                    }
                    for v in result.variables
                },
                "trajectories": [list(ids) for ids in result.trajectory_eval_ids],
            }
        )
        return out

    # -- phase 1, the check rows after it, and the frozen point ---------------------------

    def initial_design(self) -> list[Row]:
        """Phase 1: ``sobol_factor`` x (d + 1) Sobol points over the kept variables."""
        return [
            self.evaluate(Request(x=x, origin="init")).row
            for x in self._sobol_design(self.space)
        ]

    def _sobol_design(self, space: Space) -> list[dict[str, float]]:
        d = len(space.kept)
        points = sobol_points(
            self.settings.sobol_factor * (d + 1),
            d,
            stream_seed(self.settings.seed, "sobol"),
        )
        return [space.x_from_unit(point) for point in points]

    def _phase_rows(self) -> list[Row]:
        rows = list(self.rows())
        cut = reference_cutoff(rows)
        return [
            r
            for r in search_rows(rows, self.base_case_id, REFERENCE_ORIGINS)
            if r["eval_id"] < cut
        ]

    def eps_pairs(self) -> None:
        """One ``eps_pair`` row per converged row of phases 0 and 1 and the base row, in
        ``eval_id`` order (B6; point 12)."""
        for row in sorted(self._phase_rows(), key=lambda r: r["eval_id"]):
            if converged(row):
                self.evaluate(
                    Request(x=row["x"], origin="eps_pair", verifies=row["eval_id"])
                )

    def freeze_reference(self) -> None:
        """The reference point and the frame when phase 1 ends (point 13). With no
        converged row of phases 0 and 1, a re-entered search keeps the point its phase 2
        set: the first converged backbone or densification row sets both, as it did."""
        rows = self.rows()
        point, frame = search_reference(rows, self.base_case_id, self.spec.objectives)
        if point is None:
            stored = [
                r
                for r in search_rows(rows, self.base_case_id, OPTIMIZATION_ORIGINS)
                if converged(r)
            ]
            if stored:
                first = min(stored, key=lambda r: r["eval_id"])
                point, frame = from_rows(first, self.spec.objectives)
        self._set_reference(point, frame)

    def _set_reference(self, point: ReferencePoint | None, frame: Frame | None) -> None:
        self.reference, self.frame = point, frame
        absent = {"absent": "no converged row"}
        self.record.update(
            {
                "reference_point": point.as_json() if point else absent,
                "frame": frame.as_json() if frame else absent,
            }
        )

    @property
    def reference_value(self) -> float | None:
        return (
            None if self.reference is None else self.reference.values[self.objective.id]
        )

    # -- the trust region shared with the analytical harness ------------------------------

    def region_box(self) -> tuple[Mapping[str, Any], np.ndarray, np.ndarray]:
        """The current centre row and the trust region's box over the kept variables,
        without lengthscales (the random proposer's box)."""
        rows = self.rows()
        centre = choose_centre(eligible_rows(rows, self.base_case_id), self.objective)
        centre_u = self.space.unit_inputs(centre["x"])[self.space.kept_indices()]
        lo, up = box(centre_u, self._region.length)
        return centre, lo, up

    def bayes(self) -> str:
        """The single-objective prototype is available only in its analytic harness."""
        check_runnable()


@dataclass(frozen=True)
class _DensifyPopulations:
    """The centre contribution and the independently defined B4/A14a measurement."""

    contribution: tuple[str, ...]
    measured: tuple[str, ...]


def _densify_populations() -> _DensifyPopulations:
    # DensifyGeometry separately restricts which rows can be the actual centre.
    return _DensifyPopulations(SEARCH_ORIGINS, SEARCH_ORIGINS)


def _stored_boundary(record: SearchRecord, objectives: tuple[str, ...]) -> None:
    """Validate the atomic phase-1 pair without touching either evaluator port."""
    point = record.get("reference_point", _MISSING)
    frame = record.get("frame", _MISSING)
    if point is _MISSING and frame is _MISSING:
        return
    absent = {"absent": "no converged row"}
    if point == absent and frame == absent:
        return

    def finite_map(data: Any) -> bool:
        return (
            isinstance(data, dict)
            and set(data) == set(objectives)
            and all(not is_null(value) for value in data.values())
        )

    def lineage(data: Any, keys: set[str]) -> bool:
        return (
            isinstance(data, dict)
            and set(data) == keys
            and data["rule"] in ("feasible", "converged", "first converged row")
            and type(data["n_rows"]) is int
            and data["n_rows"] > 0
        )

    if not (
        lineage(point, {"values", "rule", "n_rows"})
        and lineage(frame, {"ideal", "nadir", "rule", "n_rows", "flat"})
        and finite_map(point["values"])
        and finite_map(frame["ideal"])
        and finite_map(frame["nadir"])
        and all(frame["ideal"][key] <= frame["nadir"][key] for key in objectives)
        and frame["flat"]
        == [key for key in objectives if frame["ideal"][key] == frame["nadir"][key]]
        and frame["n_rows"] <= point["n_rows"]
        and (frame["rule"] != "converged" or frame["n_rows"] == point["n_rows"])
        and (
            point["rule"] != "converged"
            or frame["rule"] != "feasible"
            or frame["n_rows"] < A15_MIN_FEASIBLE
        )
        and (point["rule"] != "feasible" or point["n_rows"] >= A15_MIN_FEASIBLE)
        and (frame["rule"] != "feasible" or frame["n_rows"] >= FRAME_MIN_FEASIBLE)
        and (point["rule"] != "first converged row" or point["n_rows"] == 1)
        and (frame["rule"] == "first converged row")
        == (point["rule"] == "first converged row")
        and (frame["n_rows"] != 1 or len(frame["flat"]) == len(objectives))
        and (
            point["rule"] != "feasible"
            or (frame["rule"] == "feasible" and frame["n_rows"] == point["n_rows"])
        )
        and all(point["values"][k] >= frame["nadir"][k] for k in objectives)
        and (
            frame["n_rows"] != point["n_rows"]
            or all(
                point["values"][k]
                == frame["nadir"][k]
                + REFERENCE_MARGIN * (frame["nadir"][k] - frame["ideal"][k])
                for k in objectives
            )
        )
    ):
        raise ConfigError(
            "the stored phase-1 reference point and frame are inconsistent"
        )


class _FourPhaseSearch(Search):
    """A single normal algorithm over E1's request and ledger interfaces."""

    def evaluate(self, request: Request) -> Evaluation:
        # Replaying an established phase-1 boundary may only look up existing design rows.
        if self._replaying_boundary and request.origin in REFERENCE_ORIGINS:
            if not any(row["x"] == request.x for row in self._prior_search_rows):
                raise ConfigError(
                    "an established phase-1 boundary has no ledger row for its design"
                )
        result = super().evaluate(request)
        row = result.row
        if row.get("base_case_id") != self.base_case_id or row.get("x") != request.x:
            raise ConfigError("returned E1 row has a different base or requested x")
        if request.is_check:
            if (row.get("origin"), row.get("verifies")) != (
                request.origin,
                request.verifies,
            ):
                raise ConfigError("returned check row has the wrong origin or subject")
        elif row.get("origin") not in SEARCH_ORIGINS or (
            not result.served and row.get("origin") != request.origin
        ):
            raise ConfigError("returned E1 search row has an invalid origin")
        if request.origin in REFERENCE_ORIGINS:
            self.prefix[row["eval_id"]] = row
        return result

    def _preflight(self) -> tuple[bool, bool]:
        """Return (stopped, interrupted before E4), using metadata only."""
        ids = _process_objectives(self.spec)
        require_settings_sha256(self.settings_sha256)
        if self.search_id is None:
            raise ConfigError(
                "the normal four-phase search needs its calculated search_id"
            )
        if not isinstance(self.base_case_id, str) or not self.base_case_id.strip():
            raise ConfigError(
                "the normal four-phase search needs its base-case identity"
            )
        saved_id = self._checked_search_id()
        prior = self._stored_config()
        stored_e4 = self.record.get("e4", _MISSING)
        stop = self.record.get("stop_rule")
        if stop is not None and stop not in (STOP_BUDGET, STOP_PLATEAU, STOP_COLLAPSE):
            raise ConfigError("the stored stop rule is not a four-phase disposition")
        seed = self.record.get("seed", _MISSING)
        if seed is not _MISSING and (
            type(seed) is not int or seed != self.settings.seed
        ):
            raise ConfigError("the stored seed differs from the current search")
        _stored_boundary(self.record, ids)
        limits = self.record.get("stop_limits")
        if stop is not None and (
            self.record.get("search_id") != saved_id
            or saved_id is None
            or seed is _MISSING
        ):
            raise ConfigError(
                "a stopped search needs its calculated identity and recorded seed"
            )
        if stop is not None and (
            not isinstance(limits, dict)
            or set(limits) != {"solve_budget", "hv_window", "hv_plateau_pct"}
            or type(limits["solve_budget"]) is not int
            or limits["solve_budget"] < 1
            or type(limits["hv_window"]) is not int
            or limits["hv_window"] < 1
            or is_null(limits["hv_plateau_pct"])
            or limits["hv_plateau_pct"] <= 0
        ):
            raise ConfigError(
                "the recorded four-phase stop needs its valid original stop limits"
            )
        early = stop == STOP_BUDGET and prior is None and stored_e4 is _MISSING
        if early:
            if any(k in self.record.data for k in ("reference_point", "frame")) or (
                self.record.folder and (self.record.folder / SCREENING_JSON).exists()
            ):
                raise ConfigError(
                    "the interrupted search has later state without its four-phase configuration"
                )
            return False, True
        if stored_e4 is _MISSING:
            if (
                prior is not None
                or stop is not None
                or "reference_point" in self.record.data
                or (
                    self.record.folder
                    and (self.record.folder / SCREENING_JSON).exists()
                )
            ):
                raise ConfigError(
                    "the stored configuration or stop has no corresponding E4 record"
                )
            return False, False
        e4 = E4Fields.from_json(stored_e4)
        Space(
            self.post_e4_spec(),
            kept=e4.active_variables,
            log=frozenset(k for k, v in e4.scaling.items() if v == "log"),
        )
        candidate = build_config(
            self.settings,
            e4,
            ids,
            self.spec.gp_slacks,
            self.settings_sha256,
            ablation=self.ablation,
        ).model_dump(mode="json")
        self._check_replay(candidate, inspect_rows=False)
        if stop is None:
            return False, False
        if prior is None:
            raise ConfigError("a stopped search needs its four-phase configuration")
        if limits != {"solve_budget": prior["solve_budget"], **prior["stopping"]}:
            raise ConfigError(
                "the stored stop limits differ from the four-phase configuration"
            )
        if stop != STOP_BUDGET and "values" not in self.record.get(
            "reference_point", {}
        ):
            raise ConfigError("a phase-3 stop needs the frozen phase-1 boundary")
        return limits == self.settings.stop_limits(), False

    def _write_design(self, e4: E4Fields, screening: dict, config: dict) -> None:
        if self.record.screening_matches(screening) is False:
            raise ConfigError(
                "the stored Morris report differs from the returned effects"
            )
        if self._replaying_boundary:
            self._pending_design = (e4, screening, config)
        else:
            super()._write_design(e4, screening, config)

    def _boundary(self, rows: Sequence[Row], space: Space):
        return search_reference(
            rows,
            self.base_case_id,
            self.spec.objectives,
            required_slacks=backbone.required_slack_ids(rows, space),
        )

    def _compare_boundary(self, point: ReferencePoint | None, frame: Frame | None):
        absent = {"absent": "no converged row"}
        pair = {
            "reference_point": point.as_json() if point else absent,
            "frame": frame.as_json() if frame else absent,
        }
        if "reference_point" in self.record.data and any(
            self.record.get(k) != v for k, v in pair.items()
        ):
            raise ConfigError(
                "the stored phase-1 boundary differs from its returned reference point and frame"
            )
        return pair

    def _check_history(
        self, *, early: bool, quiet: bool, missing_objectives: list[int] | None = None
    ) -> tuple[int, ...]:
        rows = self.record.producing_rows(self.base_case_id, self.spec.held)
        if (
            self._checked_search_id() is None
            and not self._identity_parts.keys() <= self.record.data.keys()
        ):
            raise ConfigError(
                "the existing ledger has no independent original A11b search identity"
            )
        current = search_rows(rows, self.base_case_id)
        if any(
            "manifest_sha256" in row
            and row["manifest_sha256"] != self._identity_parts["manifest_sha256"]
            for row in rows
        ):
            raise ConfigError(
                "the durable ledger belongs to a different gated manifest"
            )
        for row in current:
            try:
                self._check_row_objectives(row)
            except ObjectiveMissing:
                if missing_objectives is None:
                    raise
                missing_objectives.append(row["eval_id"])
        if self.record.get("stop_rule") == STOP_BUDGET and (
            len(current) < self.record.get("stop_limits")["solve_budget"]
            or (early and any(r["origin"] not in ("base", "screening") for r in rows))
        ):
            raise ConfigError(
                "the ledger does not corroborate the original budget stop"
            )
        has_boundary = "reference_point" in self.record.data
        check_screening = (
            not quiet
            and self.record.folder is not None
            and (self.record.folder / SCREENING_JSON).exists()
        )
        if not (has_boundary or check_screening):
            return ()

        e4 = E4Fields.from_json(self.record.get("e4"))
        space = Space(
            self.post_e4_spec(),
            kept=e4.active_variables,
            log=frozenset(k for k, v in e4.scaling.items() if v == "log"),
        )
        # E1 returns the earliest stored search-family row at an identical x.
        lookup = {}
        for row in current:
            if not isinstance(row.get("x"), Mapping):
                raise ConfigError("an established search row has no decision vector")
            lookup.setdefault(tuple(sorted(row["x"].items())), row)

        def observed(x):
            row = lookup.get(tuple(sorted(x.items())))
            if row is None:
                raise ConfigError(
                    "the established design has no ledger row for its coordinates"
                )
            return row

        trajectories, design = self._morris_design()
        morris = [[observed(x) for x in path] for path in design]
        if check_screening:
            result = self._screening_result(trajectories, morris)
            if (
                self.record.screening_matches(self._screening_json(result, e4, space))
                is False
            ):
                raise ConfigError(
                    "the stored Morris report differs from the returned effects"
                )
        if has_boundary:
            returned = [
                observed(self.spec.held),
                *(row for path in morris for row in path),
            ]
            if self.ablation != NO_INITIAL_DESIGN:  # C11 froze it with no Sobol rows
                returned.extend(observed(x) for x in self._sobol_design(space))
            prefix = list({row["eval_id"]: row for row in returned}.values())
            point, frame = self._boundary(prefix, space)
            self._compare_boundary(point, frame)
            if self.record.get("stop_rule") == STOP_PLATEAU:
                self._check_plateau(current, prefix, space, point)
            return tuple(sorted(row["eval_id"] for row in prefix))
        return ()

    def _check_plateau(
        self,
        current: Sequence[Row],
        prefix: Sequence[Row],
        space: Space,
        point: ReferencePoint,
    ) -> None:
        """Corroborate the paid A14a window against its full current-base archive."""
        from sketch2sim.optim.engine.hypervolume import HypervolumeError
        from sketch2sim.optim.engine.trust_region import TrustRegionError

        limits = self.record.get("stop_limits")
        window = limits["hv_window"]
        # A returned phase-0/1 point retains its original E1 origin. The earlier
        # analytical implementation omitted returned densify rows from the B5
        # frame. A search.json alone cannot distinguish the two implementations.
        mandatory = [row for row in prefix if row["origin"] != "densify"]
        fixed_ids = {row["eval_id"] for row in prefix}
        held = (*space.dropped, *space.spec.not_searched)
        possible = [
            row
            for row in current
            if row["eval_id"] in fixed_ids
            or all(row["x"].get(key) == space.spec.held[key] for key in held)
        ]
        required = backbone.required_slack_ids(mandatory, space)
        paid = [
            row["eval_id"]
            for row in current
            if row["origin"] == "densify" and measured_feasible(row, required)
        ]
        if len(paid) < window:
            raise ConfigError(
                f"the stored plateau needs {window} complete feasible paid densify rows; the ledger has {len(paid)}"
            )
        if required != backbone.required_slack_ids(possible, space):
            raise ConfigError(
                "the stored plateau is indeterminate: the original analytical constraint set is unknown"
            )

        previous = paid[-window - 1] if len(paid) > window else paid[0] - 1
        before = [row for row in current if row["eval_id"] <= previous]
        after = [row for row in current if row["eval_id"] <= paid[-1]]
        verdicts = set()
        for frame in self._possible_plateau_frames(mandatory, possible, required):
            try:
                geometry = DensifyGeometry(
                    self.base_case_id,
                    self.spec.objectives,
                    frame,
                    point,
                    required_slacks=required,
                )
                # The paid window is established above. A14a compares only the
                # volumes before its first sample and after its last sample.
                start_hv = geometry.incumbent(before).hypervolume
                end_hv = geometry.incumbent(after).hypervolume
                verdicts.add(plateau([end_hv], start_hv, 1, limits["hv_plateau_pct"]))
            except (HypervolumeError, TrustRegionError, OverflowError) as exc:
                raise ConfigError(
                    "the stored plateau is indeterminate: incomplete or nonfinite phase-3 measurements"
                ) from exc
            if len(verdicts) > 1:
                break
        if verdicts == {False}:
            raise ConfigError(
                "the full current-base archive contradicts the stored plateau"
            )
        if verdicts != {True}:
            raise ConfigError(
                "the stored plateau is indeterminate across possible original phase-3 frames"
            )

    def _possible_plateau_frames(self, mandatory, possible, required):
        """Enumerate distinct B5 transforms of possible returned cohorts, without E1.

        The uncertain memberships form a superset: any extra combination can
        prevent certification, but cannot justify an incorrect binary64 stop.
        """
        proof_state_limit = 512
        ids = tuple(obj.id for obj in self.spec.objectives)
        fixed = {row["eval_id"] for row in mandatory}
        rows = [
            (
                row["eval_id"],
                tuple(objective_value(row, key) for key in ids),
                measured_feasible(row, required),
            )
            for row in possible
            if converged(row)
        ]
        if any(None in values for _, values, _ in rows):
            raise ConfigError(
                "the stored plateau is indeterminate: a possible returned row lacks an objective"
            )
        rows.sort(key=lambda item: item[0] not in fixed)
        # With a fixed B5 pool rule, expanding a cohort can only extend each
        # extreme. Equal endpoints therefore certify the transform immediately.
        # Otherwise disagreeing endpoint verdicts can stop the proof early.
        tested = set()
        for cohort in (mandatory, possible):
            frame = backbone.archive_frame(cohort, self.spec.objectives, required)
            if frame is not None:
                bounds = (
                    tuple(frame.ideal[key] for key in ids),
                    tuple(frame.nadir[key] for key in ids),
                    frame.rule,
                )
                if bounds in tested:
                    return
                tested.add(bounds)
                yield frame
        n_fixed = sum(ok for row_id, _, ok in rows if row_id in fixed)
        n_possible = sum(ok for _, _, ok in rows)
        for feasible_pool in (True, False):
            if (feasible_pool and n_possible < FRAME_MIN_FEASIBLE) or (
                not feasible_pool and n_fixed >= FRAME_MIN_FEASIBLE
            ):
                continue
            # For each pool rule, only the min and max on each physical axis
            # and whether two feasible rows exist affect the original transform.
            states = {((), (), 0)}
            for row_id, values, feasible in rows:
                if feasible_pool and not feasible:
                    continue
                expanded = set() if row_id in fixed else set(states)
                for lower, upper, count in states:
                    total = min(FRAME_MIN_FEASIBLE, count + feasible)
                    if not feasible_pool and total >= FRAME_MIN_FEASIBLE:
                        continue
                    lo = tuple(map(min, lower, values)) if lower else values
                    hi = tuple(map(max, upper, values)) if upper else values
                    expanded.add((lo, hi, total))
                states = expanded
                # This is an offline proof-work bound. Exhaustion reports missing
                # evidence, never a physical rejection or a replacement frame.
                if len(states) > proof_state_limit:
                    raise ConfigError(
                        f"the stored plateau is indeterminate: the proof-work limit of {proof_state_limit} distinct B5 states was exceeded"
                    )
            for lo, hi, count in states:
                if not lo or (feasible_pool and count < FRAME_MIN_FEASIBLE):
                    continue
                rule = "feasible" if feasible_pool else "converged"
                if (lo, hi, rule) in tested:
                    continue
                # The four-phase entry requires the three minimized objectives.
                # Only the physical bounds are used. No cohort count is reported.
                yield Frame(
                    dict(zip(ids, lo, strict=True)),
                    dict(zip(ids, hi, strict=True)),
                    rule,
                    0,
                    tuple(key for key, a, b in zip(ids, lo, hi, strict=True) if a == b),
                )

    def _freeze_boundary(self) -> None:
        point, frame = self._boundary(tuple(self.prefix.values()), self.space)
        pair = self._compare_boundary(point, frame)
        if "reference_point" not in self.record.data:
            self.record.update(pair)
        if self._replaying_boundary:
            self.record.update(self._entry_fields)
            super()._write_design(*self._pending_design)
            self._replaying_boundary = False
        self.reference, self.frame = point, frame
        # E1 permits epsilon checks of the base, screening and init families only.
        for row in sorted(self.prefix.values(), key=lambda r: r["eval_id"]):
            if row["origin"] in REFERENCE_ORIGINS and converged(row):
                self.evaluate(
                    Request(x=row["x"], origin="eps_pair", verifies=row["eval_id"])
                )

    def _prefix_frame(self) -> tuple[Frame | None, tuple[str, ...]]:
        """C10 (:data:`NO_BACKBONE`): phase 3's frame and required slacks from the rows of
        phases 0 and 1 returned to their requests, read back from E1's ledger as
        ``run_backbone`` reads them, in place of the archive after phase 2."""
        archive = list(
            backbone._validated_prefix(
                tuple(self.prefix.values()), self.rows(), self.base_case_id
            ).values()
        )
        required = backbone.required_slack_ids(archive, self.space)
        return backbone.archive_frame(archive, self.spec.objectives, required), required

    def _proposal(
        self,
        current: Sequence[Row],
        centre: Row,
        region: TrustRegion,
        frame: Frame,
        required: tuple[str, ...],
        seed: int,
    ):
        # Keep optional fitting and acquisition dependencies out of preflight and phase 2.
        from sketch2sim.optim.engine.acquisition import propose_densify
        from sketch2sim.optim.engine.models import (
            densify_lengthscales,
            fit_densify_models,
        )

        models = fit_densify_models(
            current,
            base_case_id=self.base_case_id,
            space=self.space,
            frame=frame,
            reference=self.reference,
            required_slacks=required,
            seed=seed,
        )
        kept = self.space.kept_indices()
        centre_u = self.space.unit_inputs(centre["x"])
        lo, hi = box(centre_u[kept], region.length, densify_lengthscales(models, kept))
        lower = self.space.unit_inputs(self.spec.held)
        upper = lower.copy()
        fixed = {i: float(x) for i, x in enumerate(lower) if i not in kept}
        lower[kept], upper[kept] = lo, hi
        point, value = propose_densify(models, lower, upper, fixed, seed)
        return self.space.x_from_unit(point[kept]), {
            "acquisition": value,
            "classifier_only_reason": models.classifier_only_reason,
            "models_left_out": dict(models.left_out),
            "baseline_eval_ids": models.baseline_eval_ids,
        }

    def _densify(
        self,
        populations: _DensifyPopulations,
        frame: Frame | None,
        required: tuple[str, ...],
    ) -> str | None:
        if self.reference is None or frame is None:
            self.events.append({"densify": "no measured boundary for phase 3"})
            return None
        geometry = DensifyGeometry(
            self.base_case_id,
            self.spec.objectives,
            frame,
            self.reference,
            required_slacks=required,
        )
        region = TrustRegion(d=len(self.space.kept))
        current = []
        history = []
        start_hv = 0.0
        ordinal = 0
        index = 0

        def contribution():
            return [row for row in current if row["origin"] in populations.contribution]

        def measured():
            return geometry.incumbent(
                [row for row in current if row["origin"] in populations.measured]
            )

        def observe(row: Row) -> None:
            nonlocal ordinal, start_hv
            origin = row["origin"]
            qualifying = (
                origin == "densify"
                and origin in populations.measured
                and geometry.incumbent([row]).any_feasible
            )
            if qualifying and not history:
                start_hv = measured().hypervolume
            current.append(row)
            if qualifying:
                history.append(measured().hypervolume)
            if origin in OPTIMIZATION_ORIGINS:
                ordinal += 1
                if ordinal % DRIFT_EVERY == 0 and origin == "densify":
                    subject = geometry.centre(contribution())
                    self._drift_at(row, ordinal, subject)

        all_rows = self.rows()
        for row in sorted(
            search_rows(all_rows, self.base_case_id), key=lambda r: r["eval_id"]
        ):
            observe(row)
        while True:
            if plateau(
                history, start_hv, self.settings.hv_window, self.settings.hv_plateau_pct
            ):
                return STOP_PLATEAU
            centre = geometry.centre(contribution())
            if centre is None:
                self.events.append({"densify": "no converged centre"})
                return None
            before = measured()
            started = self.clock()
            seed = stream_seed(self.settings.seed, "densify", index)
            x, info = self._proposal(current, centre, region, frame, required, seed)
            elapsed = max(0.0, self.clock() - started)
            try:
                # E1 looks up an existing point before charging a new search row.
                result = self.evaluate(Request(x=x, origin="densify", acq_s=elapsed))
            except BudgetSpent:
                self.events.append(
                    {"budget_miss": index, "seed": seed, "x": dict(x), "acq_s": elapsed}
                )
                return STOP_BUDGET
            row = result.row
            if not result.served:
                observe(row)
            success = geometry.success(before, measured(), served=result.served)
            event = region.record(success, result.served)
            self.events.append(
                {
                    "eval_id": row["eval_id"],
                    "proposal_index": index,
                    "seed": seed,
                    "centre": centre["eval_id"],
                    "served": result.served,
                    "success": success,
                    "event": event,
                    "acq_s": elapsed,
                    **info,
                }
            )
            index += 1
            if event == "stop":
                return STOP_COLLAPSE

    def _report_backbone(self, result: backbone.BackboneResult) -> None:
        for index, run in enumerate(result.runs, 1):
            self.events.append(run.report(index))
            for check in run.drift:
                event = {
                    "subproblem": index,
                    "checkpoint_eval_id": check.checkpoint_eval_id,
                    "ordinal": check.ordinal,
                    "verifies": check.subject_eval_id,
                    "drift_check": check.check_eval_id,
                }
                if check.check_eval_id is None:
                    event["drift_check"] = check.evidence
                else:
                    event["evidence"] = (
                        "reused" if check.evidence == "reused E1 evidence" else "new"
                    )
                self.events.append(event)

    def _drift_at(self, row: Row, ordinal: int, subject: Row | None) -> None:
        event = {"checkpoint_eval_id": row["eval_id"], "ordinal": ordinal}
        if subject is None:
            self.events.append({**event, "drift_check": "skipped: no converged centre"})
            return
        check = self.evaluate(
            Request(x=subject["x"], origin="drift_check", verifies=subject["eval_id"])
        )
        self.events.append(
            {
                **event,
                "drift_check": check.row["eval_id"],
                "verifies": subject["eval_id"],
                "evidence": "reused" if check.served else "new",
                "warm_start_noise": check.row.get("warm_start_noise"),
            }
        )

    def _identity_inputs(self, supplied: SearchIdentity | None) -> dict[str, str]:
        """Match the independent A11b digest to authenticated originals and any bound E1."""
        for port in (self._evaluate, self._rows):
            owner = getattr(port, "__self__", port)
            bound = getattr(owner, "search_identity", None)
            if bound is not None:
                if not isinstance(bound, SearchIdentity):
                    raise ConfigError(
                        "the E1 port does not provide authenticated search identity inputs"
                    )
                if supplied is not None and (
                    not isinstance(supplied, SearchIdentity)
                    or supplied.as_dict() != bound.as_dict()
                ):
                    raise ConfigError(
                        "the E1 port and the supplied search identity inputs disagree"
                    )
                supplied = bound
            if isinstance(owner, Evaluator) and (
                owner.settings_sha256 != self.settings_sha256
                or self.record.folder is None
                or owner.ledger.folder.resolve() != self.record.folder.resolve()
            ):
                raise ConfigError(
                    "the bound E1 uses a different search folder or frozen settings"
                )
        if (
            not isinstance(supplied, SearchIdentity)
            or supplied.search_id != self.search_id
        ):
            raise ConfigError(
                "the calculated search_id needs its matching authenticated A11b inputs"
            )
        parts = supplied.as_dict()
        present = set(parts).intersection(self.record.data)
        if present and (
            present != set(parts)
            or any(self.record.get(k) != v for k, v in parts.items())
        ):
            raise ConfigError(
                "the stored A11b search identity inputs disagree with the authenticated originals"
            )
        return parts

    def run(
        self,
        missing: Any,
        identity: SearchIdentity | None,
        *,
        _vehicle_constraint_witness: backbone.VehicleConstraintWitness | None = None,
    ) -> SearchResult:
        if (
            _vehicle_constraint_witness is not None
            and self.base_case_id != "vehicle_safety"
        ):
            raise ConfigError(
                "the constraint-vector continuation requires VehicleSafety"
            )
        if missing is not None and not isinstance(missing, (str, Mapping)):
            missing = tuple(missing)
        gaps = [
            gap
            for key in _process_objectives(self.spec)
            for gap in _named(missing, key)
        ]
        if gaps:
            raise ObjectiveMissing(
                "missing required objective inputs: " + ", ".join(gaps)
            )
        for port in (self._evaluate, self._rows):
            if (
                getattr(
                    getattr(port, "__self__", port), "base_case_id", self.base_case_id
                )
                != self.base_case_id
            ):
                raise ConfigError("the E1 port belongs to a different base case")
        stopped, early = self._preflight()
        self._identity_parts = self._identity_inputs(identity)
        if (
            self.record.get("stop_rule") is not None
            or self._stored_config() is not None
            or self.record.has_ledger_data()
        ):
            self._check_history(early=early, quiet=stopped)
        if stopped:
            return SearchResult(self.record.get("stop_rule"), False)
        populations = _densify_populations()
        if self.proposer is not None or self.acquire is not None:
            raise ConfigError(
                "the four-phase search uses its configured qLogNEHVI acquisition"
            )
        stored = self.rows()
        if any(row.get("origin") == "bayes" for row in stored):
            raise ConfigError(
                "predecessor bayes rows cannot be relabelled as a four-phase search"
            )
        if self._stored_config() is None and any(
            row.get("origin") not in ("base", "screening") for row in stored
        ):
            raise ConfigError(
                "post-screening rows have no identifying optimizer_config.json"
            )
        for row in search_rows(stored, self.base_case_id):
            self._check_row_objectives(row)
        if early:
            self.events.append({"replay": "re-entering interrupted pre-E4 design"})
        fields = {
            **self._identity_parts,
            "seed": self.settings.seed,
            "stop_rule": None,
            "stop_limits": self.settings.stop_limits(),
        }
        if self.search_id is not None:
            fields["search_id"] = self.search_id
        self._entry_fields = fields
        self._replaying_boundary = "reference_point" in self.record.data
        self._prior_search_rows = (
            search_rows(stored, self.base_case_id) if self._replaying_boundary else []
        )
        if not self._replaying_boundary:
            self.record.update(fields)
        self.prefix: dict[int, Row] = {}
        backbone_result = None
        densify_frame = None
        stop = None
        try:
            self.base_row()
            self.choose_kept(self.screening())
            if self.ablation != NO_INITIAL_DESIGN:
                self.initial_design()
            self._freeze_boundary()
            if self.ablation == NO_BACKBONE:
                # C10: phase 2 never starts, so no backbone event is written (its readers
                # take {"backbone": "incomplete"} for a search that stopped after phase 2);
                # phase 3 takes the frame of phases 0 and 1 and the rest of the budget.
                densify_frame, required = self._prefix_frame()
                stop = self._densify(populations, densify_frame, required)
            else:
                backbone_result = backbone.run_backbone(
                    self.evaluate,
                    self.rows,
                    base_case_id=self.base_case_id,
                    space=self.space,
                    settings=self.settings,
                    returned_rows=tuple(self.prefix.values()),
                    **(
                        {"_vehicle_constraint_witness": _vehicle_constraint_witness}
                        if _vehicle_constraint_witness is not None
                        else {}
                    ),
                )
                self._report_backbone(backbone_result)
                stored = self.record.get(DENSIFY_AFTER_UNRESOLVED, _MISSING)
                unresolved = (
                    _unresolved_backbone(backbone_result)
                    if self.densify_after_unresolved or stored is not _MISSING
                    else None
                )
                if stored is not _MISSING and not _same_unresolved(stored, unresolved):
                    raise ConfigError(
                        f"the stored {DENSIFY_AFTER_UNRESOLVED} "
                        + (
                            "is not reproduced: the replayed backbone allows no phase 3 "
                            "(it completed, a run ended for another reason, or the solver "
                            "is not the audited one)"
                            if unresolved is None
                            else "differs from the replayed backbone"
                        )
                        + "; the search stops before phase 3"
                    )
                if unresolved is not None and stored is _MISSING:
                    # No {"backbone": "incomplete"} event: its readers take it for a search
                    # that stopped after its backbone (base_store_evidence, search_evidence).
                    self.record.set(DENSIFY_AFTER_UNRESOLVED, unresolved)
                if backbone_result.completed or unresolved is not None:
                    archive = backbone_result.archive
                    required = backbone.required_slack_ids(archive, self.space)
                    densify_frame = backbone.archive_frame(
                        archive, self.spec.objectives, required
                    )
                    stop = self._densify(populations, densify_frame, required)
                else:
                    blocking = []
                    for index, run in enumerate(backbone_result.runs, 1):
                        if not run.completed:
                            item = {
                                "subproblem": index,
                                "name": run.name,
                                "reason": run.reason,
                            }
                            if run.unsupported_caps:
                                item.update(
                                    unsupported_caps=run.unsupported_caps,
                                    awaiting_review="Haochen",
                                )
                            blocking.append(item)
                    self.events.append(
                        {"backbone": "incomplete", "blocking_runs": blocking}
                    )
        except backbone.BackboneBudgetSpent as error:
            backbone_result = error.partial
            self._report_backbone(backbone_result)
            stop = STOP_BUDGET
        except BudgetSpent:
            stop = STOP_BUDGET
        drift = [
            event.get("evidence") for event in self.events if "drift_check" in event
        ]
        self.events.insert(
            0,
            {
                "drift_check_counts": {
                    "fresh": drift.count("new"),
                    "served": drift.count("reused"),
                }
            },
        )
        if stop is not None:
            self.record.set("stop_rule", stop)
        return SearchResult(
            stop,
            True,
            self.e4,
            self.reference,
            self.frame,
            self.events,
            backbone_result,
            densify_frame,
        )


def _unresolved_backbone(result: backbone.BackboneResult) -> dict[str, Any] | None:
    """The record of an incomplete backbone whose only incomplete runs ended on
    ``UNRESOLVED_BACKBONE_RUN`` with an identity of the audited solver, or None (a
    completed backbone, or one that phase 3 must not follow). The runs after such a run
    never started: ``run_backbone`` returns there."""
    if result.completed:
        return None
    ended = [
        (index, run) for index, run in enumerate(result.runs, 1) if not run.completed
    ]
    if not ended or any(
        run.reason != UNRESOLVED_BACKBONE_RUN
        or run.unsupported_caps
        or run.numerical_identity is None
        or run.numerical_identity.reason.startswith(UNAUTHENTICATED_SOLVER)
        for _, run in ended
    ):
        return None
    if not _audited_solver():
        # another solver can also end on another identity reason first (a nonfinite or
        # wrong-dimensional re-read is checked before the solver's audit)
        return None
    runs = []
    for index, run in ended:
        identity = run.numerical_identity
        runs.append(
            {
                "subproblem": index,
                "name": run.name,
                "reason": run.reason,
                "objective_calls": run.objective_calls,
                "context": identity.context,
                "candidate_eval_ids": [
                    int(eval_id) for eval_id in identity.candidate_eval_ids
                ],
                "identity_reason": identity.reason,
            }
        )
    return {
        "reason": UNRESOLVED_BACKBONE_RUN,
        "runs": runs,
        # five subproblems, as BackboneResult.completed counts them
        "not_started": list(range(len(result.runs) + 1, 6)),
    }


def _audited_solver() -> bool:
    """Whether this process's COBYQA is the audited SciPy driver, asked as
    ``backbone._solve`` asks it: only then does the backbone tie a re-read to a measured
    row, and only then may phase 3 follow an unresolved run."""
    from scipy.optimize import NonlinearConstraint, minimize

    return backbone._authenticated_native(minimize, NonlinearConstraint)


def _same_unresolved(stored: Any, replayed: dict[str, Any] | None) -> bool:
    """Whether a stored ``DENSIFY_AFTER_UNRESOLVED`` equals the replayed backbone's. A key
    written before the identity's own reason was stored (``eb53977``) is compared without
    that field, so that such a search can resume."""
    if replayed is None or not isinstance(stored, dict):
        return False
    runs = stored.get("runs")
    if isinstance(runs, list) and any(
        isinstance(run, dict) and "identity_reason" not in run for run in runs
    ):
        replayed = {
            **replayed,
            "runs": [
                {k: v for k, v in run.items() if k != "identity_reason"}
                for run in replayed["runs"]
            ],
        }
    return stored == replayed


@dataclass(frozen=True)
class SearchHistory:
    """The stop accepted by E3's replay checks and the actual unique design subjects."""

    stop_rule: str | None
    phase1_complete: bool
    phase1_subject_ids: tuple[int, ...]
    incomplete_objectives: tuple[int, ...]


def inspect_search_history(
    record: SearchRecord,
    spec: SearchSpec,
    settings: OptimizerSettings,
    *,
    base_case_id: str,
    search_identity: SearchIdentity,
    settings_sha256: str,
) -> SearchHistory:
    """Check durable E3 evidence with its producing limits, without entering the search.

    This uses the same four-phase metadata, design, frame and terminal checks as replay.
    It never invokes an evaluator, fits a model or changes even a memory-only record.
    """

    def no_callback(*args):
        raise ConfigError("a read-only search history cannot invoke an E1 port")

    inspection = _FourPhaseSearch(
        no_callback,
        no_callback,
        base_case_id=base_case_id,
        spec=spec,
        settings=settings,
        record=record,
        search_id=search_identity.search_id,
        settings_sha256=settings_sha256,
    )
    # An ablated search is replayed with the switch its configuration names (amendment
    # 240, 240.5); a file that cannot be read is left to _preflight, which refuses it.
    try:
        stored = inspection._stored_config()
    except ConfigError:
        stored = None
    if isinstance(stored, dict) and stored.get("ablation") in ABLATIONS:
        inspection.ablation = stored["ablation"]
    _, early = inspection._preflight()
    inspection._identity_parts = inspection._identity_inputs(search_identity)
    if (
        record.get("stop_rule") is not None
        and record.get("stop_limits") != settings.stop_limits()
    ):
        raise ConfigError(
            "the historical E3 stop limits disagree with the producing C0 settings"
        )
    missing = []
    prefix = inspection._check_history(
        early=early, quiet=False, missing_objectives=missing
    )
    return SearchHistory(
        record.get("stop_rule"),
        "reference_point" in record.data,
        prefix,
        tuple(missing),
    )


def run_search(
    evaluate: Callable[[Request], Evaluation],
    rows: Callable[[], Sequence[Row]],
    *,
    base_case_id: str,
    spec: SearchSpec,
    settings: OptimizerSettings,
    objective: ObjectiveSpec | None = None,
    record: SearchRecord,
    search_id: str | None = None,
    settings_sha256: str = "…",
    screening_metric_ids: Sequence[str] = SCREENING_METRICS,
    clock: Callable[[], float] = time.perf_counter,
    acquire: Callable[..., tuple[np.ndarray, float]] | None = None,
    proposer: Callable[[Search, int], tuple[dict[str, float], dict[str, Any]]]
    | None = None,
    missing: Any = None,
    search_identity: SearchIdentity | None = None,
    _vehicle_constraint_witness: backbone.VehicleConstraintWitness | None = None,
    e4_chooser: Callable[[ScreeningResult | None, SearchSpec], E4Fields] | None = None,
    densify_after_unresolved: bool = False,
    ablation: str | None = None,
) -> SearchResult:
    """Run E3 against E1's sequential ports, or return its previously verified stop.

    Supply the independently calculated search ID and its original A11b inputs
    through a bound E1 or ``search_identity``, plus the full frozen settings
    digest. E2's sparse ``missing_by_objective`` map goes in ``missing``. Conditional gaps
    depend on an individual point and are resolved when E1 returns its result.
    ``e4_chooser`` replaces ``default_e4`` once, after the Morris rows, while the record
    holds no ``e4``; a stored ``e4`` is reused on a resume and never chosen again.
    ``densify_after_unresolved`` (an opt-in, off by default) lets phase 3 follow a
    backbone whose only incomplete runs ended on ``UNRESOLVED_BACKBONE_RUN``; the
    record then holds ``DENSIFY_AFTER_UNRESOLVED``, and a resume of that record goes
    the same way with or without the opt-in.
    ``ablation`` (amendment 240, 240.5; off by default, never in a run of record): one of
    ``ABLATIONS``. ``no_backbone`` skips phase 2, and phase 3 takes its frame and required
    slacks from the rows of phases 0 and 1; ``no_initial_design`` skips phase 1, and the
    reference point and the frame are frozen after phase 0. ``optimizer_config.json``
    records it, and a resume must give the same switch.
    """
    return _FourPhaseSearch(
        evaluate,
        rows,
        base_case_id=base_case_id,
        spec=spec,
        settings=settings,
        objective=objective,
        record=record,
        search_id=search_id,
        settings_sha256=settings_sha256,
        screening_metric_ids=screening_metric_ids,
        clock=clock,
        acquire=acquire,
        proposer=proposer,
        e4_chooser=e4_chooser,
        densify_after_unresolved=densify_after_unresolved,
        ablation=ablation,
    ).run(
        missing,
        search_identity,
        _vehicle_constraint_witness=_vehicle_constraint_witness,
    )


def _process_objectives(spec: SearchSpec) -> tuple[str, ...]:
    ids = tuple(objective.id for objective in spec.objectives)
    require_process_objectives(ids)
    if any(objective.direction != "min" for objective in spec.objectives):
        raise ConfigError(
            "the four-phase search minimizes all three physical objectives"
        )
    return ids


def random_proposer(
    search: Search, index: int
) -> tuple[dict[str, float], dict[str, Any]]:
    """A seeded random proposer inside the trust region's box (the brief's "harness
    runner with a seeded random proposer"): uniform over the box of the kept variables,
    the dropped ones held. A test and a baseline, never the engine's phase 2."""
    centre, lo, up = search.region_box()
    rng = np.random.default_rng(stream_seed(search.settings.seed, "densify", index))
    u = lo + rng.random(lo.shape) * (up - lo)
    coords = dict(zip(search.space.kept, (float(v) for v in u), strict=True))
    info = {
        "centre": centre["eval_id"],
        "length": search._region.length,
        "proposer": "random",
    }
    return search.space.x_from_unit(coords), info
