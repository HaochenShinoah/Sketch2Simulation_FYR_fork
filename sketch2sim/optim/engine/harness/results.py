"""What the harness reports after its runs (point 13 of ``orch_decisions_m_optimizer.md``:
"reported hypervolume curves are computed after the runs from the stored rows. They use
one pooled A15 point per problem, taken over the base and initial-design rows of all
seeds and arms, in one named harness function"; point 1: "The harness's multi-objective
hypervolume sits in one named function: it uses BoTorch's exact ``Hypervolume`` until
moocore is installed, then moocore"; moocore 0.3.2 was installed on 2026-11-28).
"""

from __future__ import annotations

import json
import math
import re
import sys
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Any, NamedTuple

import numpy as np

from sketch2sim.optim.engine.feasibility import is_feasible
from sketch2sim.optim.engine.hypervolume import hypervolume_1d
from sketch2sim.optim.engine.reference import (
    A15_MIN_FEASIBLE,
    REFERENCE_MARGIN,
    ReferencePoint,
    measured_feasible,
    minimized,
    objective_value,
    reference_from_rows,
    search_reference,
)
from sketch2sim.optim.engine.rows import converged
from sketch2sim.optim.engine.space import ObjectiveSpec
from sketch2sim.optim.evaluator import CHECK_ORIGINS, REFERENCE_ORIGINS, SEARCH_ORIGINS

REPORT_SEARCH_ORIGINS = (*SEARCH_ORIGINS, "bayes")
"""Include the decision-14 origin when summarizing archived harness rows."""

__all__ = [
    "REPORT_SEARCH_ORIGINS",
    "BenchmarkRun",
    "compare_multiobjective",
    "hypervolume_curve",
    "load_rows",
    "multi_objective_hypervolume",
    "pooled_reference",
]


def load_rows(folder: str | Path) -> list[dict[str, Any]]:
    """The rows of one run folder's ``rows.jsonl``."""
    path = Path(folder) / "rows.jsonl"
    return [
        json.loads(line)
        for line in path.read_text(encoding="utf-8").splitlines()
        if line
    ]


def pooled_reference(
    runs: Iterable[Sequence[dict[str, Any]]], objective_id: str
) -> float | None:
    """The one pooled A15 point of a problem (minimized objective): over the base and
    initial-design rows of every run, the worst feasible value plus 10 % of the range,
    from the converged rows when fewer than 10 are feasible; None with no value."""
    pool = [
        r
        for rows in runs
        for r in rows
        if r.get("origin") in ("base", "init") and converged(r)
    ]
    feasible = [r for r in pool if is_feasible(r)]
    chosen = feasible if len(feasible) >= A15_MIN_FEASIBLE else pool
    values = [
        v for v in (objective_value(r, objective_id) for r in chosen) if v is not None
    ]
    if not values:
        return None
    worst, best = max(values), min(values)
    return worst + REFERENCE_MARGIN * (worst - best)


def hypervolume_curve(
    rows: Sequence[dict[str, Any]], objective_id: str, reference: float
) -> list[float]:
    """The 1-D hypervolume of the feasible search rows so far, after each search row."""
    best, curve = math.inf, []
    for r in rows:
        if r.get("origin") not in REPORT_SEARCH_ORIGINS:
            continue
        value = objective_value(r, objective_id)
        if is_feasible(r) and value is not None:
            best = min(best, value)
        curve.append(hypervolume_1d([] if best == math.inf else [best], reference))
    return curve


def multi_objective_hypervolume(
    points: np.ndarray, reference: Sequence[float]
) -> float:
    """The exact hypervolume of minimized points against a reference point, with moocore
    (plan 7.1, "Toolchain to pin": "moocore (exact hypervolume ...)"; point 1: BoTorch's
    ``Hypervolume`` served until moocore was installed on 2026-11-28, point 15)."""
    import moocore

    p = np.asarray(points, dtype=float)
    ref = np.asarray(reference, dtype=float)
    if p.ndim != 2 or ref.ndim != 1 or p.shape[1] != ref.shape[0]:
        raise ValueError("points must be (n, m) with an m-vector reference")
    if not len(ref) or not np.isfinite(ref).all() or not np.isfinite(p).all():
        raise ValueError("hypervolume needs finite coordinates and reference")
    inside = p[np.all(p < ref, axis=1)]
    if not len(inside):
        return 0.0
    if len(ref) == 1:
        exact = Fraction(float(ref[0])) - Fraction(float(inside[:, 0].min()))
    elif len(ref) in (2, 3):
        # Use separate power-of-two units. All scaled coordinates have absolute
        # value <= 1. The difference between two distinct binary64 coordinates
        # is at least one unit of their axis's smallest binary lattice.
        coordinates = np.vstack((inside, ref))
        _, exponents = np.frexp(np.abs(coordinates).max(axis=0))
        with np.errstate(under="ignore"):
            scaled = np.ldexp(coordinates, -exponents)
        # Subnormal or lost coordinates take the exact path. For the ordinary
        # range, even a product of the smallest grid widths stays normal.
        smallest = np.where(scaled != 0, np.abs(scaled), np.inf).min(axis=0)
        _, least_exponents = np.frexp(smallest)
        safe_grid = sum(int(e) - sys.float_info.mant_dig for e in least_exponents)
        if safe_grid >= sys.float_info.min_exp - 1 and not np.any(
            (coordinates != 0) & (scaled == 0)
        ):
            volume = float(moocore.hypervolume(scaled[:-1], ref=scaled[-1]))
            if math.isfinite(volume) and volume > 0:
                shift = int(exponents.sum())
                physical_exp = math.frexp(volume)[1] + shift
                if sys.float_info.min_exp < physical_exp < sys.float_info.max_exp:
                    return math.ldexp(volume, shift)
        from sketch2sim.optim.engine.harness.partition import exact_covered_volume

        exact = exact_covered_volume(inside, ref)
    else:
        return float(moocore.hypervolume(inside, ref=ref))

    if exact and (exact < math.ulp(0.0) or exact > sys.float_info.max):
        raise ValueError(
            "positive physical hypervolume is outside the binary64 reporting range"
        )
    return float(exact)


@dataclass(frozen=True)
class BenchmarkRun:
    """One stored harness ledger and its pre-run identity.

    The caller obtains `prefix_complete` from the arm's observed design boundary.
    A legitimate terminal disposition may occur before that boundary or the budget.
    """

    run_record: Mapping[str, Any]
    rows: Sequence[Mapping[str, Any]]
    prefix_complete: bool


class _Source(NamedTuple):
    source_run_id: str
    input_sha256: str
    eval_id: int


@dataclass
class _Observation:
    row: Mapping[str, Any]
    local: _Source
    source: _Source
    design: bool
    point: tuple[float, ...] | None
    feasible: bool


def _integer(value: Any, minimum: int, field: str) -> int:
    if type(value) is not int or value < minimum:
        raise ValueError(f"{field} must be an integer >= {minimum}")
    return value


def _digest(value: Any) -> str:
    if not isinstance(value, str) or re.fullmatch("[0-9a-f]{64}", value) is None:
        raise ValueError("invalid SHA-256 fingerprint")
    return value


def _source(run_id: Any, fingerprint: Any, eval_id: Any) -> _Source:
    if not isinstance(run_id, str) or re.fullmatch("[0-9a-f]{32}", run_id) is None:
        raise ValueError("invalid source_run_id")
    return _Source(run_id, _digest(fingerprint), _integer(eval_id, 1, "eval_id"))


def _axes(problem: Mapping[str, Any]) -> tuple[ObjectiveSpec, ...]:
    axes = problem["objectives"]
    if len(axes) not in (2, 3):
        raise ValueError("a benchmark comparison needs two or three ordered axes")
    objectives = []
    for axis in axes:
        name, unit = axis["id"], axis["unit"]
        if not isinstance(name, str) or not name.strip():
            raise ValueError("empty objective ID")
        if unit is not None and (not isinstance(unit, str) or not unit.strip()):
            raise ValueError(f"invalid unit for {name}")
        objectives.append(ObjectiveSpec(name, axis["direction"]))
    if len({objective.id for objective in objectives}) != len(objectives):
        raise ValueError("duplicate objective IDs")
    return tuple(objectives)


def _reference_vector(
    reference: Mapping[str, float], objectives: Sequence[ObjectiveSpec]
) -> tuple[float, ...]:
    if set(reference) != {obj.id for obj in objectives}:
        raise ValueError("reference axes do not match the frozen objective IDs")
    values = []
    for obj in objectives:
        value = objective_value({"metrics": reference}, obj.id)
        if value is None:
            raise ValueError(f"non-finite reference for {obj.id}")
        values.append(minimized(value, obj))
    return tuple(values)


def _paid_observations(
    run: BenchmarkRun,
    evidence: Mapping[str, Any],
    objectives: Sequence[ObjectiveSpec],
) -> list[_Observation]:
    required = evidence["problem"]["required_slacks"]
    candidates = {c["id"]: c for c in evidence["problem"]["candidates"]}
    initial = {name: c["initial"] for name, c in candidates.items()}
    native = evidence["arm"] == "nsga2"
    if native:
        base_first = evidence["settings"].get("base_first")
        if type(base_first) is not bool:
            raise ValueError("native NSGA-II needs its frozen base_first setting")
    paid: list[_Observation] = []
    previous_id, phase = 0, -1
    for row in run.rows:
        local = _source(
            evidence["source_run_id"], evidence["input_sha256"], row["eval_id"]
        )
        if local.eval_id <= previous_id:
            raise ValueError("ledger eval_id values must increase strictly")
        previous_id = local.eval_id
        origin = row.get("origin")
        if origin in CHECK_ORIGINS:
            if native or row.get("observation_source") or row.get("design_role"):
                raise ValueError("invalid provenance on a check row")
            continue
        x = row.get("x")
        if not isinstance(x, Mapping) or x.keys() != candidates.keys():
            raise ValueError("row coordinates do not match the frozen problem")
        for name, candidate in candidates.items():
            value = x[name]
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not candidate["lower"] <= value <= candidate["upper"]
            ):
                raise ValueError(
                    f"invalid or out-of-bounds observation coordinate {name}"
                )
        if native:
            if origin != "nsga2":
                raise ValueError("native NSGA-II ledger contains another arm's origin")
            design = row.get("design_role") == "base"
            expected_base = base_first and not paid
            if (
                row.get("design_role") not in (None, "base")
                or design != expected_base
                or (expected_base and x != initial)
            ):
                raise ValueError(
                    "native base provenance contradicts the observed ledger"
                )
        else:
            if origin not in SEARCH_ORIGINS:
                raise ValueError(f"unknown charged search origin {origin!r}")
            next_phase = {"base": 0, "screening": 1, "init": 2}.get(origin, 3)
            if origin == "base" and x != initial:
                raise ValueError(
                    "base coordinates differ from the frozen initial point"
                )
            if next_phase < phase or (origin == "base" and paid):
                raise ValueError("design row arrived after its phase boundary")
            phase = next_phase
            design = origin in REFERENCE_ORIGINS
        receipt = row.get("observation_source")
        source = local
        if receipt is not None:
            if (
                native
                or not design
                or not isinstance(receipt, Mapping)
                or set(receipt) != set(_Source._fields)
            ):
                raise ValueError("invalid shared design observation receipt")
            source = _source(
                receipt["source_run_id"], receipt["input_sha256"], receipt["eval_id"]
            )
            if source.source_run_id == local.source_run_id:
                raise ValueError(
                    "a shared observation must identify its original execution"
                )
        point = None
        if converged(row):
            observed = [objective_value(row, obj.id) for obj in objectives]
            if all(value is not None for value in observed):
                point = tuple(
                    minimized(value, obj)
                    for value, obj in zip(observed, objectives, strict=True)
                )
        paid.append(
            _Observation(
                row,
                local,
                source,
                design,
                point,
                point is not None and measured_feasible(row, required),
            )
        )
    if native and run.prefix_complete and base_first and not paid:
        raise ValueError(
            "the completed native design is missing its paid base observation"
        )
    if (
        run.prefix_complete
        and not native
        and (not paid or paid[0].row["origin"] != "base")
    ):
        raise ValueError("a completed design must start with its observed base")
    return paid


def _completed_design(
    run: BenchmarkRun, observations: Sequence[_Observation], native: bool
) -> bool:
    """Check a claimed boundary against a paid post-design row or the sealed end ID."""
    end_id = run.run_record.get("design_prefix_end_eval_id")
    if end_id is not None:
        design_ids = [obs.local.eval_id for obs in observations if obs.design]
        if (
            not design_ids
            or _integer(end_id, 1, "design_prefix_end_eval_id") != design_ids[-1]
        ):
            raise ValueError("sealed design end disagrees with its measured rows")
    if not run.prefix_complete:
        return False
    return native or end_id is not None or any(not obs.design for obs in observations)


def _pool(
    ledgers: Sequence[Sequence[_Observation]],
) -> list[_Observation]:
    """Resolve receipts against the measured originals before applying A15's count."""
    originals = {
        obs.local: obs
        for ledger in ledgers
        for obs in ledger
        if obs.local == obs.source
    }
    unique: dict[_Source, _Observation] = {}
    for ledger in ledgers:
        charged: set[_Source] = set()
        for obs in ledger:
            if obs.source in charged:
                raise ValueError("one arm charged the same observation twice")
            charged.add(obs.source)
            if not obs.design:
                continue
            original = originals.get(obs.source)
            if original is None or not original.design:
                raise ValueError(
                    "shared design observation has no matching measured design source"
                )
            if obs.local != obs.source:
                # Compare the scientific evidence. Run-local numbering, timings and
                # the receiving arm's role are independent of the borrowed observation.
                fields = ("x", "gate", "metrics")
                claimed = [obs.row.get(key) for key in fields]
                measured = [original.row.get(key) for key in fields]
                if json.dumps(claimed, sort_keys=True) != json.dumps(
                    measured, sort_keys=True
                ):
                    raise ValueError(
                        "conflicting evidence for a shared source observation"
                    )
            if original.point is not None:
                unique[original.source] = original
    return list(unique.values())


def _physical_reference(
    selected: Sequence[_Observation], objectives: Sequence[ObjectiveSpec], rule: str
) -> ReferencePoint:
    point = reference_from_rows([obs.row for obs in selected], objectives, rule)
    # Every selected row has a complete tuple. A very wide finite signed range
    # can overflow the intermediate subtraction even when the A15 point fits.
    assert point is not None
    values = dict(point.values)
    for index, obj in enumerate(objectives):
        if math.isfinite(values[obj.id]):
            continue
        coords = [obs.point[index] for obs in selected]
        best, worst = Fraction(min(coords)), Fraction(max(coords))
        try:
            outer = float(worst + (worst - best) * Fraction(str(REFERENCE_MARGIN)))
        except OverflowError as exc:
            raise ValueError(
                f"A15 reference is outside the finite range for {obj.id}"
            ) from exc
        values[obj.id] = minimized(outer, obj)
    return ReferencePoint(values, rule, len(selected))


def _histories(
    observations: Sequence[_Observation],
    references: Mapping[str, tuple[float, ...] | None],
) -> dict[str, list[float] | None]:
    """Only a new non-dominated feasible point can change either measured history."""
    curves = {name: [] if ref is not None else None for name, ref in references.items()}
    front: list[tuple[float, ...]] = []
    volumes = dict.fromkeys(references, 0.0)
    for observation in observations:
        point = observation.point
        if (
            observation.feasible
            and point is not None
            and not any(
                all(a <= b for a, b in zip(known, point, strict=True))
                for known in front
            )
        ):
            front = [
                known
                for known in front
                if not all(a <= b for a, b in zip(point, known, strict=True))
            ]
            front.append(point)
            array = np.asarray(front)
            for name, ref in references.items():
                if ref is not None:
                    volume = multi_objective_hypervolume(array, ref)
                    if not math.isfinite(volume) or volume < 0:
                        raise ValueError(
                            "a measured hypervolume is outside the finite reporting range"
                        )
                    volumes[name] = volume
        for name, curve in curves.items():
            if curve is not None:
                curve.append(volumes[name])
    return curves


_PLAIN_BO = "qlognehvi"
_PARTITION_BO = "lamoo_qlognehvi"
_BO_PROTOCOL = "decision11_bounded_bo_v1"


def _paired_design(run: BenchmarkRun, paid: Sequence[_Observation]) -> list[dict]:
    """Authenticate the BO arm's own design geometry against its paid observations."""
    from sketch2sim.optim.engine.config import E4Fields

    record = run.run_record
    problem = record["provenance"]["problem"]
    observations = [obs for obs in paid if obs.design]
    if (
        not observations
        or record.get("design_prefix_end_eval_id") != observations[-1].local.eval_id
    ):
        raise ValueError("no sealed end for the actual paid design")
    if any(row["eval_id"] != index for index, row in enumerate(run.rows, start=1)):
        raise ValueError("local eval IDs have gaps unexplained by stored checks")
    if any(obs.local != obs.source for obs in observations):
        raise ValueError("the BO pair did not independently measure its paid design")

    e4 = E4Fields.from_json(record.get("e4"))
    candidates = problem["candidates"]
    searched = [c["id"] for c in candidates if c["search"]]
    kept = [name for name in searched if name in e4.active_variables]
    if set(kept) != set(e4.active_variables):
        raise ValueError("E4 kept a variable outside the frozen search")
    inputs = {
        "candidate_order": [c["id"] for c in candidates],
        "searched_order": searched,
        "kept_order": kept,
        "log_axes": [name for name in searched if e4.scaling.get(name) == "log"],
    }
    if record.get("design_inputs") != inputs:
        raise ValueError("sealed design axes disagree with the frozen problem and E4")
    rows = [obs.row for obs in observations]
    base_id = rows[0].get("base_case_id")
    if (
        not isinstance(base_id, str)
        or not base_id
        or any(row.get("base_case_id") != base_id for row in rows)
    ):
        raise ValueError("paid design does not have a consistent stored base case")
    reference, frame = search_reference(
        rows, base_id, _axes(problem), required_slacks=problem["required_slacks"]
    )
    for key, value in (("reference", reference), ("frame", frame)):
        if key not in record or record[key] != (
            value.as_json() if value is not None else None
        ):
            raise ValueError(f"sealed local {key} disagrees with the paid design")
    return [
        {key: row.get(key) for key in ("origin", "x", "gate", "metrics")}
        for row in rows
    ]


def _paired_bo_status(reports, verified, ledgers) -> dict[str, Any]:
    """Only the two bounded BO arms require matched controls and measured designs."""
    arms = {arm for arm, _ in reports}
    if not {_PLAIN_BO, _PARTITION_BO} <= arms:
        return {"status": "not_requested", "protocol": None, "issues": []}
    issues = []
    common_controls = None
    common_partition = None
    required_controls = {
        "paired_bo_protocol",
        "scope",
        "solve_budget",
        "morris_r",
        "sobol_factor",
        "hv_window",
        "hv_plateau_pct",
        "contribution_origins",
        "measured_origins",
        "prefix",
        "local_frame",
    }
    seeds = sorted({seed for arm, seed in reports if arm in (_PLAIN_BO, _PARTITION_BO)})
    for seed in seeds:
        pair = [(_PLAIN_BO, seed), (_PARTITION_BO, seed)]
        if not all(
            slot in verified and reports[slot]["prefix_complete"] for slot in pair
        ):
            issues.append(f"seed {seed} lacks both authenticated, completed BO designs")
            continue
        plain, partition = [verified[slot] for slot in pair]
        configs = [
            run.run_record["provenance"]["settings"] for run in (plain, partition)
        ]
        if any(config.get("paired_bo_protocol") != _BO_PROTOCOL for config in configs):
            issues.append(f"seed {seed} lacks the bounded BO protocol identity")
            continue
        if (
            "partition" not in configs[0]
            or configs[0]["partition"] is not None
            or not isinstance(configs[1].get("partition"), Mapping)
            or not configs[1]["partition"]
        ):
            issues.append(
                f"seed {seed} lacks the separate plain and partition method settings"
            )
            continue
        controls = [
            {k: v for k, v in config.items() if k != "partition"} for config in configs
        ]
        if not required_controls.issubset(controls[0]) or controls[0] != controls[1]:
            issues.append(f"seed {seed} has missing or different common BO controls")
            continue
        if common_controls is None:
            common_controls, common_partition = controls[0], configs[1]["partition"]
        elif (
            controls[0] != common_controls
            or configs[1]["partition"] != common_partition
        ):
            issues.append(
                f"seed {seed} changes the cohort's BO controls or partition method"
            )
            continue
        try:
            left, right = [
                _paired_design(verified[slot], ledgers[slot]) for slot in pair
            ]
        except (KeyError, TypeError, ValueError) as exc:
            issues.append(f"seed {seed}: {exc}")
            continue
        if left != right:
            issues.append(f"seed {seed} has different ordered paid design observations")
        elif any(
            plain.run_record[k] != partition.run_record[k]
            for k in ("e4", "design_inputs", "reference", "frame")
        ):
            issues.append(
                f"seed {seed} has different sealed E4, design inputs, local reference or frame"
            )
    return {
        "status": "unmatched" if issues else "matched",
        "protocol": _BO_PROTOCOL,
        "issues": issues,
    }


def compare_multiobjective(
    runs: Sequence[BenchmarkRun],
    *,
    expected: Mapping[tuple[str, int], str],
    budget: int,
    published_reference: Mapping[str, float] | None = None,
) -> dict[str, Any]:
    """Report one declared benchmark cohort from immutable, observed ledgers.

    `expected` maps each scheduled (arm, seed) to its pre-run input SHA-256.
    `budget` is the common paid-evaluation limit. Record seals and ledger hashes
    are checked before measuring either curve. To freeze A15 every scheduled
    arm needs a verified source and its completed phase-0/1 prefix. The optional
    published reference is in the original objectives' units. Registered problems
    that declare it supply the default. For a nonnative arm ending in the design
    itself, seal its final observed design ID as `design_prefix_end_eval_id`.

    A borrowed design row may carry an analytical-only `observation_source`
    receipt with the original execution's UUID, input SHA-256 and local eval ID.
    The original must be present and its measured values must agree. Two separate
    executions of the same inputs keep their distinct source UUIDs.

    A roster comprising both decision-11 BO arms receives an additional paired
    check on their shared controls and actual paid designs. If it fails, the
    published histories and observed common count remain available. The paired
    count is zero and the pooled scientific reference is withheld. Other cohorts
    are reported descriptively, including a single through-phase-2 diagnostic.
    """
    from sketch2sim.optim.engine.harness.provenance import validate_provenance

    _integer(budget, 1, "budget")
    if not expected:
        raise ValueError("declare the expected comparison arms and seeds")
    reports = {}
    for (arm, seed), fingerprint in expected.items():
        if not isinstance(arm, str) or not arm.strip():
            raise ValueError("empty expected arm")
        _integer(seed, 0, "seed")
        reports[(arm, seed)] = {
            "arm": arm,
            "seed": seed,
            "input_sha256": _digest(fingerprint),
            "status": "missing",
            "prefix_complete": False,
            "paid_eval_ids": [],
            "pooled_hv": None,
            "published_hv": None,
        }
    seen_ids: set[str] = set()
    ledgers: dict[tuple[str, int], list[_Observation]] = {}
    sources: dict[str, tuple[str, int]] = {}
    verified: dict[tuple[str, int], BenchmarkRun] = {}
    common = None
    problem = None
    objectives: tuple[ObjectiveSpec, ...] = ()
    for run in runs:
        if type(run.prefix_complete) is not bool:
            raise ValueError("prefix_complete must record a boolean design disposition")
        evidence = run.run_record.get("provenance", {})
        slot = (evidence.get("arm"), _integer(evidence.get("seed"), 0, "seed"))
        if slot not in reports or evidence.get("input_sha256") != expected[slot]:
            raise ValueError(
                "run does not match the expected arm, seed and input SHA-256"
            )
        report = reports[slot]
        if report["status"] != "missing":
            raise ValueError(f"duplicate arm and seed {slot!r}")
        run_id = evidence.get("source_run_id")
        _source(run_id, evidence["input_sha256"], 1)
        if run_id in seen_ids:
            raise ValueError("one source_run_id claims multiple executions")
        seen_ids.add(run_id)
        status = evidence.get("status")
        if status not in ("complete", "incomplete", "running"):
            raise ValueError("unknown harness provenance status")
        report.update(status=status, source_run_id=run_id)
        if status != "complete":
            # This identity has no complete ledger seal. Retained rows are
            # diagnostic only and cannot form or change either measured curve.
            report["unverified_retained_rows"] = len(run.rows)
            continue
        evidence = validate_provenance(run.run_record, rows=run.rows)
        shared = tuple(
            evidence[name]
            for name in ("problem_sha256", "code_sha256", "python", "packages")
        )
        if common is None:
            common = shared
            problem = evidence["problem"]
            objectives = _axes(problem)
        elif shared != common:
            raise ValueError("incompatible benchmark problem, source code or software")
        settings = evidence["settings"]
        optimizer = settings.get("optimizer", {})
        limits = [
            settings[name] for name in ("solve_budget", "n_evals") if name in settings
        ]
        if isinstance(optimizer, Mapping) and "solve_budget" in optimizer:
            limits.append(optimizer["solve_budget"])
        if not limits:
            raise ValueError("run has no frozen paid evaluation limit")
        for limit in limits:
            if _integer(limit, 1, "frozen evaluation limit") != budget:
                raise ValueError(
                    "the arm's frozen evaluation limit differs from the comparison budget"
                )
        observations = _paid_observations(run, evidence, objectives)
        if len(observations) > budget:
            raise ValueError("more charged observations than the comparison budget")
        ledgers[slot] = observations
        sources[run_id] = slot
        verified[slot] = run
        try:
            complete_design = _completed_design(
                run, observations, evidence["arm"] == "nsga2"
            )
        except ValueError as exc:
            # Contradictory design metadata invalidates the BO pairing while the
            # independently sealed observations still support a published curve.
            if evidence["arm"] not in (_PLAIN_BO, _PARTITION_BO):
                raise
            complete_design = False
            report["design_error"] = str(exc)
        report.update(
            prefix_complete=complete_design,
            paid_eval_ids=[obs.local.eval_id for obs in observations],
        )

    # Missing or partial source ledgers can contain the originals of receipts.
    # Their contents cannot authenticate a measurement. Refuse a dangling
    # receipt even for a published-point curve.
    observations = _pool(list(ledgers.values()))
    all_prefixes = all(report["prefix_complete"] for report in reports.values())
    paired = _paired_bo_status(reports, verified, ledgers)
    comparable = paired["status"] != "unmatched"
    reference = None
    reference_sources = []
    if comparable and all_prefixes and observations:
        feasible = [obs for obs in observations if obs.feasible]
        if len(feasible) >= A15_MIN_FEASIBLE:
            selected, rule = feasible, "feasible"
        else:
            selected, rule = observations, "converged"
        reference = _physical_reference(selected, objectives, rule)
        for obs in selected:
            arm, seed = sources[obs.source.source_run_id]
            reference_sources.append({"arm": arm, "seed": seed, **obs.source._asdict()})
    published_source = None if published_reference is None else "supplied to report"
    if problem is not None:
        declared = problem["definition"]["fields"].get("literature_ref_point")
        if declared is not None:
            stored_reference = dict(
                zip((obj.id for obj in objectives), declared, strict=True)
            )
            _reference_vector(stored_reference, objectives)
            if published_reference is not None and _reference_vector(
                published_reference, objectives
            ) != _reference_vector(stored_reference, objectives):
                raise ValueError(
                    "supplied published reference differs from the frozen problem"
                )
            published_reference = stored_reference
            published_source = "frozen problem"
    vectors = {
        "pooled_hv": None
        if reference is None
        else _reference_vector(reference.values, objectives),
        "published_hv": None
        if published_reference is None or not objectives
        else _reference_vector(published_reference, objectives),
    }
    for slot, paid in ledgers.items():
        reports[slot].update(_histories(paid, vectors))
    common_count = min(len(report["paid_eval_ids"]) for report in reports.values())
    return {
        "problem": None if problem is None else problem["name"],
        "problem_sha256": None if common is None else common[0],
        "objectives": None if problem is None else problem["objectives"],
        "budget": budget,
        "paired_bo": paired,
        "observed_common_paid_evaluations": common_count,
        "common_paid_evaluations": common_count if comparable else 0,
        "budget_reached_by_all": comparable and common_count == budget,
        "all_designs_complete": all_prefixes,
        "reference": None if reference is None else reference.as_json(),
        "reference_sources": reference_sources,
        "published_reference_source": published_source,
        "published_reference": None
        if published_reference is None
        else dict(published_reference),
        "runs": list(reports.values()),
    }
