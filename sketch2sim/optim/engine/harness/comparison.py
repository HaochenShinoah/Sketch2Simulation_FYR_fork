"""Bounded analytical diagnostics for the two decision-11 BO arms.

One registered analytical problem is evaluated through the harness stand-in. Population
choices are explicit experimental inputs. Each arm starts from its own paid design.
Post-run pooling is the responsibility of harness.results.compare_multiobjective.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import struct
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from statistics import median

import numpy as np

from sketch2sim.optim.engine.config import OptimizerSettings, default_e4
from sketch2sim.optim.engine.feasibility import measured_scaled_slack
from sketch2sim.optim.engine.harness import nsga2
from sketch2sim.optim.engine.harness.multiobjective import (
    BRANIN_CURRIN,
    C2DTLZ2,
    VEHICLE_SAFETY,
)
from sketch2sim.optim.engine.harness.partition import (
    NoLeafCandidate,
    constrained_candidate,
    fit_leaves,
)
from sketch2sim.optim.engine.harness.provenance import (
    _problem_inputs,
    begin_harness_run,
)
from sketch2sim.optim.engine.harness.results import BenchmarkRun, compare_multiobjective
from sketch2sim.optim.engine.harness.standin import StandInEvaluator
from sketch2sim.optim.engine.loop import (
    STOP_BUDGET,
    Search,
    _DensifyPopulations,
    _FourPhaseSearch,
)
from sketch2sim.optim.engine.record import SearchRecord
from sketch2sim.optim.engine.reference import (
    minimized,
    objective_value,
    search_reference,
)
from sketch2sim.optim.engine.rows import converged, search_rows
from sketch2sim.optim.engine.space import Space, to_u
from sketch2sim.optim.engine.trust_region import box
from sketch2sim.optim.evaluator import (
    REFERENCE_ORIGINS,
    SEARCH_ORIGINS,
    BudgetSpent,
    Evaluation,
)
from sketch2sim.optim.settings.loader import canonical_json

PROBLEMS = {p.name: p for p in (BRANIN_CURRIN, VEHICLE_SAFETY, C2DTLZ2)}
PLAIN = "qlognehvi"
PARTITION = "lamoo_qlognehvi"

DECISION11_SEEDS = (0, 1, 2, 3, 4)
DECISION11_BUDGET = 1000
_DECISION11_ARMS = (PLAIN, PARTITION, "nsga2")
_COMPARATORS = (PLAIN, "nsga2")


def _decision11_endpoint(item, record, summaries):
    """Keep a source's measured coverage distinct from an available scientific HV."""
    verified = item["status"] == "complete"
    paid = len(item["paid_eval_ids"]) if verified else None
    reached = paid == DECISION11_BUDGET
    pooled = item["pooled_hv"]
    published = item["published_hv"]
    terminal = record.get("terminal") if verified else None
    source = item.get("source_run_id")
    if verified and source in summaries:
        summary = summaries[source]
        digest = hashlib.sha256(canonical_json(summary) + b"\n").hexdigest()
        if digest != record["artifact_sha256"]["summary.json"]:
            raise ValueError(f"summary differs from sealed artifact for {source}")
        stop = summary.get("stop_rule")
        if terminal is not None and stop is not None and terminal != stop:
            raise ValueError(f"summary and record disagree on stop rule for {source}")
        if terminal is None:
            terminal = stop
    reason = None
    if not verified:
        status = "missing" if item["status"] == "missing" else "unverified"
        reason = f"source {item['status']}; paid count and endpoint unavailable"
    elif not reached:
        status = "short"
        reason = f"{paid} of {DECISION11_BUDGET} paid; " + (
            terminal or "stop rule unavailable from supplied evidence"
        )
    else:
        status = "measured" if pooled is not None else "reference_unavailable"
        if pooled is None:
            reason = item.get("design_issue") or "pooled design reference unavailable"
    return {
        "source_status": item["status"],
        "endpoint_status": status,
        "endpoint_reason": reason,
        "source_run_id": item.get("source_run_id"),
        "input_sha256": item["input_sha256"],
        "settings_sha256": record["provenance"]["settings_sha256"]
        if verified
        else None,
        "design_complete": item["prefix_complete"],
        "design_issue": item.get("design_issue"),
        "record_seal_present": isinstance(record.get("record_sha256"), str),
        "last_observed": {
            "paid": paid,
            "pooled_hv": pooled[-1] if pooled else None,
            "published_hv": published[-1] if published else None,
        }
        if verified and paid
        else None,
        "paid": paid,
        "terminal": terminal,
        "unverified_retained_rows": item.get("unverified_retained_rows"),
        "pooled_hv_at_budget": pooled[-1] if reached and pooled is not None else None,
        "published_hv_at_budget": published[-1]
        if reached and published is not None
        else None,
    }


def _decision11_contrast(endpoints, comparator, difference_key):
    """Each of the five registered replicate slots supplies one difference or a gap."""
    differences = []
    both_paid = 0
    for endpoint in endpoints:
        arms = endpoint["arms"]
        partition, other = arms[PARTITION], arms[comparator]
        both_paid += int(partition["paid"] == other["paid"] == DECISION11_BUDGET)
        a, b = partition["pooled_hv_at_budget"], other["pooled_hv_at_budget"]
        difference = None if a is None or b is None else a - b
        endpoint[difference_key] = difference
        if difference is not None:
            differences.append(difference)
    middle = median(differences) if len(differences) == len(DECISION11_SEEDS) else None
    if middle is None:
        vote = "incomplete"
    elif middle == 0.0:
        vote = "tie"
    else:
        vote = PARTITION if middle > 0.0 else comparator
    return {
        "pairs_paid_to_budget": both_paid,
        "pairs_with_endpoint": len(differences),
        "median_difference": middle,
        "vote": vote,
    }


def _decision11_problem(report, records, summaries):
    """Reduce the two contrasts against the same authenticated physical reference."""
    by_slot = {(item["arm"], item["seed"]): item for item in report["runs"]}
    coverage = {
        arm: {"scheduled": len(DECISION11_SEEDS), "paid_to_budget": 0, "measured_hv": 0}
        for arm in _DECISION11_ARMS
    }
    endpoints = []
    # The registered BO sequence bypasses the backbone. These are its actual origins.
    design_and_search = {*REFERENCE_ORIGINS, "densify"}
    population_scope = None
    for seed in DECISION11_SEEDS:
        arms = {}
        for arm in _DECISION11_ARMS:
            item = by_slot[arm, seed]
            record = records.get((arm, seed), {})
            endpoint = _decision11_endpoint(item, record, summaries)
            arms[arm] = endpoint
            coverage[arm]["paid_to_budget"] += int(
                endpoint["paid"] == DECISION11_BUDGET
            )
            coverage[arm]["measured_hv"] += int(
                endpoint["pooled_hv_at_budget"] is not None
            )
            if arm in (PLAIN, PARTITION) and item["status"] == "complete":
                controls = record["provenance"]["settings"]
                if any(
                    not design_and_search.issubset(controls[key])
                    for key in ("contribution_origins", "measured_origins")
                ):
                    population_scope = "restricted analytical alternative"
                elif population_scope is None:
                    population_scope = "plan"
        prefix = None
        if any(
            arms[a]["pooled_hv_at_budget"] is None for a in (PARTITION, PLAIN)
        ) and all(by_slot[a, seed]["pooled_hv"] for a in (PARTITION, PLAIN)):
            count = min(arms[PLAIN]["paid"], arms[PARTITION]["paid"])
            prefix = {
                "paid": count,
                "pooled_hv": {
                    a: by_slot[a, seed]["pooled_hv"][count - 1]
                    for a in (PLAIN, PARTITION)
                },
            }
        endpoints.append(
            {"seed": seed, "arms": arms, "common_prefix_diagnostic": prefix}
        )
    plain = _decision11_contrast(endpoints, PLAIN, "partition_minus_plain_hv")
    native = _decision11_contrast(endpoints, "nsga2", "partition_minus_nsga2_hv")
    return {
        "problem_sha256": report["problem_sha256"],
        "objectives": report["objectives"],
        "paired_bo": report["paired_bo"],
        "reference": report["reference"],
        "reference_sources": report["reference_sources"],
        "published_reference": report["published_reference"],
        "all_designs_complete": report["all_designs_complete"],
        "population_scope": population_scope,
        "arms": coverage,
        "seeds": endpoints,
        "comparisons": {PLAIN: plain, "nsga2": native},
        # Preserve the plain-BO diagnostics in reports read by existing callers.
        "bo_pairs_paid_to_budget": plain["pairs_paid_to_budget"],
        "bo_pairs_with_endpoint": plain["pairs_with_endpoint"],
        "median_partition_minus_plain_hv": plain["median_difference"],
        "vote": plain["vote"],
    }


def _decision11_outcome(votes):
    if any(counts["incomplete"] for counts in votes.values()):
        return "inconclusive_incomplete"
    if all(
        counts[PARTITION] >= 2 and counts[arm] == 0 for arm, counts in votes.items()
    ):
        return "winner"
    return "no_replacement"


def _native_controls(problem, budget, supplied_reference=None):
    """The fixed native method. The optional passed point only serves native reporting."""
    if supplied_reference is not None and (
        not isinstance(supplied_reference, list)
        or len(supplied_reference) != len(problem.objective_ids)
        or not all(
            type(x) in (float, int) and math.isfinite(x) for x in supplied_reference
        )
    ):
        raise ValueError("invalid native reporting reference")
    return {
        "pop_size": nsga2.POP_SIZE,
        "n_offsprings": nsga2.POP_SIZE,
        "n_evals": budget,
        "base_first": nsga2.BASE_FIRST,
        "operators": {
            "sampling": "FloatRandomSampling, the base point first",
            "selection": "binary tournament (pymoo NSGA2 default)",
            "crossover": {"name": "SBX", "eta": nsga2.SBX_ETA, "prob": nsga2.SBX_PROB},
            "mutation": {"name": "PM", "eta": nsga2.PM_ETA},
            "survival": "RankAndCrowding, feasible first (pymoo NSGA2 default)",
            "eliminate_duplicates": True,
        },
        "failed_violation": nsga2.FAILED_VIOLATION,
        "failed_objective": nsga2.FAILED_OBJECTIVE,
        "reference_published": list(problem.literature_ref_point),
        "reference_passed": supplied_reference,
    }


def _registered_settings(evidence, problem):
    controls = evidence["settings"]
    arm = evidence["arm"]
    budget = controls.get("n_evals" if arm == "nsga2" else "solve_budget")
    if budget != DECISION11_BUDGET:
        raise ValueError(
            "the frozen evaluation limit differs from the decision-11 budget"
        )
    if arm == "nsga2":
        expected = _native_controls(problem, budget, controls.get("reference_passed"))
        settings = None
    else:
        settings = OptimizerSettings(
            solve_budget=budget,
            morris_r=10,
            sobol_factor=2,
            hv_window=30,
            hv_plateau_pct=1.0,
            seed=evidence["seed"],
        )
        try:
            populations = _DensifyPopulations(
                _origins(controls["contribution_origins"]),
                _origins(controls["measured_origins"]),
            )
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError("invalid decision-11 BO population settings") from error
        expected = _bo_controls(settings, populations, arm)
    if canonical_json(controls) != canonical_json(expected):
        raise ValueError(
            f"{arm} controls differ from the registered decision-11 method"
        )
    return settings


def _design_disposition(run, problem, settings):
    """Replay design requests against immutable rows. No objective is called here."""
    if not run.prefix_complete:
        return "the source reports an unfinished design"
    if settings is None:
        if not run.rows or run.rows[0].get("design_role") != "base":
            return "the native arm has no observed initial base"
        return None  # X17 checks base coordinates, role, origin and ledger seal.
    record = run.run_record
    design = [row for row in run.rows if row.get("origin") in REFERENCE_ORIGINS]
    observed = {}
    base_id = record["provenance"]["problem_sha256"]
    axes = tuple(c.id for c in problem.spec().candidates)

    def lookup(request):
        key = tuple(request.x[name] for name in axes)
        if key in observed:
            return Evaluation(observed[key], served=True)
        pos = len(observed)
        if pos == len(design):
            raise ValueError("the stored design ends before the required request")
        row = design[pos]
        if (row.get("origin"), row.get("x"), row.get("base_case_id")) != (
            request.origin,
            request.x,
            base_id,
        ):
            raise ValueError(
                "the next stored design row has the wrong origin, coordinates or base"
            )
        observed[key] = row
        return Evaluation(row, served=False)

    replay = _AnalyticalDesign(
        lookup,
        lambda: design,
        base_case_id=base_id,
        spec=problem.spec(),
        settings=settings,
        record=SearchRecord(None),
        screening_metric_ids=problem.objective_ids,
    )
    try:
        replay.build_design()
    except (KeyError, ValueError) as error:
        return f"registered base/Morris/Sobol design: {error}"
    if (
        len(observed) != len(design)
        or not design
        or record.get("design_prefix_end_eval_id") != design[-1]["eval_id"]
    ):
        return "the observed design boundary differs from the registered recipe"
    if replay.e4.as_json() != record.get("e4"):
        return "the sealed E4 differs from the registered design reconstruction"
    return None


def provisional_decision11(
    runs: Sequence[BenchmarkRun],
    *,
    expected: Mapping[str, Mapping[tuple[str, int], str]],
    summaries: Mapping[str, Mapping] | None = None,
) -> dict:
    """Score already-recorded evidence under the provisional, 1,000-call win rule.

    Declare all 45 input fingerprints from the roster frozen before measurement.
    Omit missing executions from `runs`, never from `expected`. The three problems
    have separate physical references. Each comparator needs five measured pairs to
    cast one problem vote. Supply original summaries by source_run_id for stop rules
    recorded only there, including native NSGA-II. Their seals are verified before
    use. The result reports analytical evidence and never starts or adopts a method.
    """
    summaries = {} if summaries is None else summaries
    slots = {(arm, seed) for arm in _DECISION11_ARMS for seed in DECISION11_SEEDS}
    if set(expected) != set(PROBLEMS) or any(
        set(roster) != slots or any(type(seed) is not int for _, seed in roster)
        for roster in expected.values()
    ):
        raise ValueError(
            "declare all three arms and seeds 0 to 4 on each decision-11 problem"
        )
    grouped = {name: [] for name in PROBLEMS}
    source_ids = set()
    design_issues = {}
    registered = {name: _problem_inputs(problem) for name, problem in PROBLEMS.items()}
    evidence_kinds = set()
    for run in runs:
        evidence = run.run_record["provenance"]
        name = evidence["problem"]["name"]
        if name not in grouped:
            raise ValueError(f"unregistered decision-11 problem {name!r}")
        source_id = evidence["source_run_id"]
        if source_id in source_ids:
            raise ValueError("one source_run_id claims multiple scheduled executions")
        source_ids.add(source_id)
        arm, seed = evidence["arm"], evidence["seed"]
        if (arm, seed) not in expected[name] or evidence["input_sha256"] != expected[
            name
        ][arm, seed]:
            raise ValueError("run differs from its predeclared slot and input SHA-256")
        if evidence["status"] == "complete":
            if canonical_json(evidence["problem"]) != canonical_json(registered[name]):
                raise ValueError(
                    f"{name} differs from its registered scientific definition"
                )
            settings = _registered_settings(evidence, PROBLEMS[name])
            issue = _design_disposition(run, PROBLEMS[name], settings)
            if issue:
                design_issues[name, arm, seed] = issue
                run = BenchmarkRun(run.run_record, run.rows, False)
            evidence_kinds.add(
                run.run_record.get("evidence_kind", "recorded analytical observations")
            )
        grouped[name].append(run)
    if not set(summaries) <= source_ids:
        raise ValueError("summary supplied for a source outside the observed roster")
    if len(evidence_kinds) > 1:
        raise ValueError(
            "cannot combine explicitly scripted fixtures with measured analytical sources"
        )

    problems = {}
    software = None
    known_controls = {}
    settings_by_sha256 = {}
    for name, cohort in grouped.items():
        report = compare_multiobjective(
            cohort, expected=expected[name], budget=DECISION11_BUDGET
        )
        records = {}
        for run in cohort:
            evidence = run.run_record["provenance"]
            arm, seed = evidence["arm"], evidence["seed"]
            records[arm, seed] = run.run_record
            if evidence["status"] != "complete":
                continue
            settings_by_sha256[evidence["settings_sha256"]] = evidence["settings"]
            execution = {k: evidence[k] for k in ("code_sha256", "python", "packages")}
            if software is None:
                software = execution
            elif execution != software:
                raise ValueError(
                    "decision-11 runs have different source code or software"
                )

            if arm in (PLAIN, PARTITION) and report["paired_bo"]["status"] != "matched":
                continue
            controls = evidence["settings"]
            # Reference coordinates reported by native NSGA-II belong to its problem.
            # The fixed operators and budget remain comparable across all three.
            if arm == "nsga2":
                if controls != known_controls.setdefault((name, arm), controls):
                    raise ValueError("native NSGA-II controls differ between seeds")
                controls = {
                    k: v
                    for k, v in controls.items()
                    if k not in ("reference_published", "reference_passed")
                }
            if controls != known_controls.setdefault(arm, controls):
                raise ValueError(f"{arm} controls differ across decision-11 problems")
        for item in report["runs"]:
            item["design_issue"] = design_issues.get((name, item["arm"], item["seed"]))
        problems[name] = _decision11_problem(report, records, summaries)

    votes = {}
    comparisons = {}
    scheduled_pairs = len(PROBLEMS) * len(DECISION11_SEEDS)
    for arm in _COMPARATORS:
        contrasts = [p["comparisons"][arm] for p in problems.values()]
        votes[arm] = {
            vote: sum(contrast["vote"] == vote for contrast in contrasts)
            for vote in (PARTITION, arm, "tie", "incomplete")
        }
        comparisons[arm] = {
            "vote_counts": votes[arm],
            "pairs_with_endpoint": sum(c["pairs_with_endpoint"] for c in contrasts),
            "pairs_scheduled": scheduled_pairs,
        }
    restricted = any(
        p["population_scope"] == "restricted analytical alternative"
        for p in problems.values()
    )
    outcome = "analytical_alternative" if restricted else _decision11_outcome(votes)
    return {
        "protocol": "decision11_win_rule_provisional_v2",
        "provisional": True,
        "requires_owner_review": True,
        "evidence_basis": next(iter(evidence_kinds), None),
        "paid_budget": DECISION11_BUDGET,
        "seeds": list(DECISION11_SEEDS),
        "primary_arms": [PARTITION, PLAIN, "nsga2"],
        "seed_pairing": {
            PLAIN: "matched BO seeds and independently paid starting designs",
            "nsga2": "NSGA-II seeds are not paired with the BO arms by design; "
            "compare the registered replicate slots at equal evaluations",
        },
        "software": software,
        "settings_by_sha256": settings_by_sha256,
        "problems": problems,
        "comparisons": comparisons,
        "outcome": outcome,
        "winner": PARTITION if outcome == "winner" else None,
        "vote_counts": votes[PLAIN],
        "bo_pairs_with_endpoint": comparisons[PLAIN]["pairs_with_endpoint"],
        "bo_pairs_scheduled": scheduled_pairs,
        "roster_coverage": {
            field: sum(
                arm[field] for p in problems.values() for arm in p["arms"].values()
            )
            for field in ("scheduled", "paid_to_budget", "measured_hv")
        },
        "entire_roster_has_endpoints": all(
            arm["measured_hv"] == arm["scheduled"]
            for p in problems.values()
            for arm in p["arms"].values()
        ),
    }


@dataclass
class ComparisonRun:
    rows: list[dict]
    summary: dict
    run_record: dict

    def benchmark_run(self) -> BenchmarkRun:
        """An observed run for the separate, post-run pooled reference reducer."""
        return BenchmarkRun(
            self.run_record, self.rows, prefix_complete=self.summary["prefix_complete"]
        )


def _origins(values: Sequence[str]) -> tuple[str, ...]:
    if isinstance(values, str) or not values:
        raise ValueError(
            "the experimental population needs an explicit sequence of search origins"
        )
    if not set(values) <= set(SEARCH_ORIGINS) or len(set(values)) != len(values):
        raise ValueError("population origins must be distinct search origins")
    return tuple(origin for origin in SEARCH_ORIGINS if origin in values)


def _measured_points(rows, objectives, required):
    """Feasible complete tuples in original units, with all other rows retained as visits."""
    array = np.full((len(rows), len(objectives)), np.nan)
    for index, row in enumerate(rows):
        if not converged(row):
            continue
        if any(
            measured_scaled_slack(row, name) is None or row["gate"]["slacks"][name] < 0
            for name in required
        ):
            continue
        values = [objective_value(row, o.id) for o in objectives]
        if all(v is not None for v in values):
            array[index] = [
                minimized(v, o) for v, o in zip(values, objectives, strict=True)
            ]
    return array


class _UncertifiedCandidate(RuntimeError):
    """A plain proposal could not be mapped to an admissible physical point."""


def _ordered_float(value: float) -> int:
    """An integer key in the same order as a finite IEEE-754 double."""
    bits = struct.unpack(">Q", struct.pack(">d", value))[0]
    return bits ^ (0xFFFFFFFFFFFFFFFF if bits >> 63 else 0x8000000000000000)


def _from_ordered(key: int) -> float:
    bits = key ^ (0x8000000000000000 if key >> 63 else 0xFFFFFFFFFFFFFFFF)
    return struct.unpack(">d", struct.pack(">Q", bits))[0]


def _restore_in_box(space, point, lower, upper):
    """Restore kept variables and find the nearest attainable value inside each bound.

    The inverse map is monotone, including its constant intervals. When the initially
    rounded physical value crosses a unit bound, a binary search over the floating-
    point lattice finds the first representable physical value that crosses back.
    The caller checks both sides of the box, so an unrepresentable interval is refused.
    """
    physical = space.x_from_unit(point[space.kept_indices()])
    restored = space.unit_inputs(physical)
    for i in space.kept_indices():
        if lower[i] <= restored[i] <= upper[i]:
            continue
        name = space.searched[i]
        variable = space.spec.candidate(name)
        upward = restored[i] < lower[i]
        outside = _ordered_float(physical[name])
        inside = _ordered_float(variable.upper if upward else variable.lower)
        while abs(inside - outside) > 1:
            mid = (inside + outside) // 2
            unit = to_u(
                _from_ordered(mid), variable.lower, variable.upper, name in space.log
            )
            if unit >= lower[i] if upward else unit <= upper[i]:
                inside = mid
            else:
                outside = mid
        physical[name] = _from_ordered(inside)
    return physical, space.unit_inputs(physical)


class _AnalyticalDesign(Search):
    """The registered BO design, shared by the search and offline reconstruction."""

    @staticmethod
    def _validate_spec(spec):
        names = tuple(o.id for o in spec.objectives)
        if names not in (("f1", "f2"), ("f1", "f2", "f3")):
            raise ValueError(
                "the analytical comparison needs the registered native axes"
            )

    def build_design(self):
        self.base_row()
        self.e4 = default_e4(self.screening(), self.spec)
        self.space = Space(
            self.spec,
            kept=self.e4.active_variables,
            log=frozenset(
                name for name, kind in self.e4.scaling.items() if kind == "log"
            ),
        )
        self.initial_design()


class _AnalyticalSearch(_FourPhaseSearch, _AnalyticalDesign):
    """Run the matched analytical acquisition on its own stand-in observations."""

    def __init__(self, problem, store, arm, settings, populations):
        self.backend = StandInEvaluator(
            problem,
            solve_budget=settings.solve_budget,
            base_case_id=store.problem_sha256,
            run_id=store.source_run_id,
        )
        store.track(self.backend.rows)
        self.store = store
        super().__init__(
            self._measure,
            lambda: self.backend.rows,
            base_case_id=self.backend.base_case_id,
            spec=self.backend.spec,
            settings=settings,
            settings_sha256=store.settings_sha256,
            record=SearchRecord(None),
            screening_metric_ids=problem.objective_ids,
        )
        self.arm = arm
        self.populations = populations
        self.required = tuple(problem.slack_ids)
        self._replaying_boundary = False
        self.prefix = {}
        self.prefix_end = None
        self.served = 0
        self.check_served = 0
        self.proposals = []

    def _measure(self, request):
        evaluation = self.backend.evaluate(request)
        if not evaluation.served:
            self.store.observe(evaluation.row)
        elif request.is_check:
            self.check_served += 1
        else:
            self.served += 1
        return evaluation

    def execute(self):
        """Use the decided sequence for BO from the initial design alone."""
        try:
            self.build_design()
            self.prefix_end = max(self.prefix)
            self.reference, self.frame = search_reference(
                list(self.prefix.values()),
                self.base_case_id,
                self.spec.objectives,
                required_slacks=self.required,
            )
            self.eps_pairs()
            return self._densify(self.populations, self.frame, self.required)
        except BudgetSpent:
            return STOP_BUDGET
        except (NoLeafCandidate, _UncertifiedCandidate):
            return None

    def _proposal(self, current, centre, region, frame, required, seed):
        from sketch2sim.optim.engine.acquisition import propose_densify
        from sketch2sim.optim.engine.models import (
            densify_lengthscales,
            fit_densify_models,
        )

        start = time.perf_counter()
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
        fixed = {i: float(v) for i, v in enumerate(lower) if i not in kept}
        lower[kept], upper[kept] = lo, hi
        info = {
            "seed": seed,
            "fit_s": time.perf_counter() - start,
            "classifier_only_reason": models.classifier_only_reason,
            "baseline_eval_ids": list(models.baseline_eval_ids),
            "objective_models": list(models.objectives),
            "slack_models": list(models.slacks),
            "excluded_models": dict(models.left_out),
            "classifier_search_rows": len(current),
            "kept": list(self.space.kept),
            "lower": lower.tolist(),
            "upper": upper.tolist(),
        }
        self.proposals.append(info)
        leaves = []
        started = time.perf_counter()
        if self.arm == PARTITION:
            inputs = self.space.unit_matrix(row["x"] for row in current)
            observed = _measured_points(current, self.spec.objectives, required)
            ref = np.array(
                [
                    minimized(self.reference.values[o.id], o)
                    for o in self.spec.objectives
                ]
            )
            leaves, splits = fit_leaves(inputs, observed, ref, kept_count=len(kept))
            info["tree_s"] = time.perf_counter() - started
            info["splits"] = splits
            info["leaves"] = [
                {
                    **leaf.evidence(),
                    "eval_ids": [current[i]["eval_id"] for i in leaf.indices],
                }
                for leaf in leaves
            ]

        def restore(point):
            return _restore_in_box(self.space, point, lower, upper)

        started = time.perf_counter()
        try:
            if len(leaves) > 1:
                x, value, attempts = constrained_candidate(
                    models, leaves, inputs, lower, upper, fixed, seed, restore
                )
                info["attempts"] = attempts
                unit = np.asarray(attempts[-1]["optimizer_unit"])
            else:
                unit, value = propose_densify(models, lower, upper, fixed, seed)
                if (
                    not np.isfinite(unit).all()
                    or not math.isfinite(value)
                    or np.any(unit < lower)
                    or np.any(unit > upper)
                ):
                    raise _UncertifiedCandidate(
                        "returned acquisition or unit candidate is invalid"
                    )
                x, _ = restore(unit)
            restored = self.space.unit_inputs(x)
            initially_rounded = self.space.x_from_unit(unit[kept])
            info["optimizer_unit"] = unit.tolist()
            info["restored_unit"] = restored.tolist()
            info["inward_physical_adjustments"] = {
                key: {"rounded": initially_rounded[key], "adjusted": x[key]}
                for key in self.space.kept
                if initially_rounded[key] != x[key]
            }
            if (
                not np.isfinite(restored).all()
                or np.any(restored < lower)
                or np.any(restored > upper)
            ):
                raise _UncertifiedCandidate(
                    "no attainable physical candidate in the trust box"
                )
            info.update(x=x, acquisition=value, acquisition_at="optimizer_unit")
        except NoLeafCandidate as exc:
            info["attempts"] = exc.attempts
            info["disposition"] = str(exc)
            raise
        except _UncertifiedCandidate as exc:
            info["disposition"] = str(exc)
            raise
        finally:
            info["maximize_s"] = time.perf_counter() - started
        return x, {"comparison_proposal": len(self.proposals) - 1}


def _bo_controls(settings, populations, arm):
    return {
        "paired_bo_protocol": "decision11_bounded_bo_v1",
        "scope": "bounded analytical diagnostic",
        "solve_budget": settings.solve_budget,
        "morris_r": settings.morris_r,
        "sobol_factor": settings.sobol_factor,
        "hv_window": settings.hv_window,
        "hv_plateau_pct": settings.hv_plateau_pct,
        "contribution_origins": list(populations.contribution),
        "measured_origins": list(populations.measured),
        "prefix": ["base", "screening", "init"],
        "local_frame": "frozen after phase 1",
        "partition": None
        if arm == PLAIN
        else {
            "rank": "strict dominators within node; complete physically feasible outcomes",
            "split": "nearest equal-size distinct rank gap; lower threshold wins ties",
            "kernel": "rbf",
            "C": 1,
            "gamma": "scale",
            "min_child_labelled": "d_kept+1",
            "unit_axes": "all searched",
            "boundary_zero": "positive child",
            "score": "leaf/root HV + sqrt(2 log(N_root)/n_leaf)",
        },
    }


def run_bounded_comparison(
    problem_name: str,
    arm: str,
    *,
    seed: int,
    budget: int,
    contribution_origins: Sequence[str],
    measured_origins: Sequence[str],
    out: str | Path | None = None,
    morris_r: int = 10,
    sobol_factor: int = 2,
    hv_window: int = 30,
    hv_plateau_pct: float = 1.0,
) -> ComparisonRun:
    """Run one declared diagnostic on a registered problem, with no physical evaluator port.

    The two origin populations are experiment inputs. The score, split, native axes and
    decision-11 design rules are fixed and recorded. A bounded run is not an official
    five-seed comparison even when the caller requests a budget of 1,000.
    """
    if problem_name not in PROBLEMS or arm not in (PLAIN, PARTITION):
        raise ValueError("choose a registered decision-11 failure problem and BO arm")
    problem = PROBLEMS[problem_name]
    settings = OptimizerSettings(
        solve_budget=budget,
        morris_r=morris_r,
        sobol_factor=sobol_factor,
        hv_window=hv_window,
        hv_plateau_pct=hv_plateau_pct,
        seed=seed,
    )
    populations = _DensifyPopulations(
        _origins(contribution_origins), _origins(measured_origins)
    )
    identity = _bo_controls(settings, populations, arm)
    with begin_harness_run(
        problem, arm=arm, seed=settings.seed, settings=identity, out=out
    ) as store:
        if store.replay is not None:
            return ComparisonRun(*store.replay)
        search = _AnalyticalSearch(problem, store, arm, settings, populations)
        started = time.perf_counter()
        stop = search.execute()
        rows = search.backend.rows
        paid = search_rows(rows, search.base_case_id)
        summary = {
            "scope": identity["scope"],
            "stop_rule": stop,
            "prefix_complete": search.prefix_end is not None,
            "paid": len(paid),
            "checks": len(rows) - len(paid),
            "served": search.served,
            "check_served": search.check_served,
            "stage1_failed": sum(not converged(r) for r in paid),
            "wall_s": time.perf_counter() - started,
        }
        details = {
            "terminal": stop,
            "events": search.events,
            "proposals": search.proposals,
            "e4": None if search.e4 is None else search.e4.as_json(),
            "reference": None
            if search.reference is None
            else search.reference.as_json(),
            "frame": None if search.frame is None else search.frame.as_json(),
        }
        if search.prefix_end is not None:
            details["design_prefix_end_eval_id"] = search.prefix_end
            details["design_inputs"] = {
                "candidate_order": [c.id for c in search.spec.candidates],
                "searched_order": list(search.space.searched),
                "kept_order": list(search.space.kept),
                "log_axes": [k for k in search.space.searched if k in search.space.log],
            }
        return ComparisonRun(
            *store.finish(rows, summary, details, complete=stop is not None)
        )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("problem", choices=sorted(PROBLEMS))
    parser.add_argument("arm", choices=(PLAIN, PARTITION))
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--budget", type=int, required=True)
    parser.add_argument(
        "--contribution-origins", nargs="+", choices=SEARCH_ORIGINS, required=True
    )
    parser.add_argument(
        "--measured-origins", nargs="+", choices=SEARCH_ORIGINS, required=True
    )
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    result = run_bounded_comparison(
        args.problem,
        args.arm,
        seed=args.seed,
        budget=args.budget,
        contribution_origins=args.contribution_origins,
        measured_origins=args.measured_origins,
        out=args.out,
    )
    print(json.dumps(result.summary))
    return 0 if result.summary["stop_rule"] is not None else 1


if __name__ == "__main__":
    raise SystemExit(main())
