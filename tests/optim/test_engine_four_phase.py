"""The four-phase entry over guarded analytical ports and fake E1's ordinary ledger."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, replace
from types import SimpleNamespace

import numpy as np
import pytest

from sketch2sim.optim.engine import backbone, loop
from sketch2sim.optim.engine.config import ConfigError, OptimizerSettings
from sketch2sim.optim.engine.harness.standin import StandInEvaluator
from sketch2sim.optim.engine.record import SearchRecord
from sketch2sim.optim.engine.reference import search_reference
from sketch2sim.optim.engine.space import SearchSpec, stream_seed
from sketch2sim.optim.evaluator import SEARCH_ORIGINS, Ledger

from .fake_hysys import no_real_hysys  # noqa: F401 (autouse native-dispatch guard)
from .test_engine_backbone import IDS, _install_scripted_solver, _Problem

SETTINGS = OptimizerSettings(80, 2, 1, 1.0, 30, 0, backbone_evals_per_run=1)
CONTRIBUTORS = ("base", "init", "backbone", "densify")


@pytest.fixture
def experiment(no_real_hysys):  # noqa: F811
    """Run the ordinary four-phase policy over a guarded stand-in."""
    return loop._densify_populations()


def analytical_sources(port, settings):
    from .test_evaluator import cs4_json

    # The variables and all eleven workbook inputs describe this particular synthetic port.
    source = cs4_json()
    templates = source["variables"]
    variables = []
    for candidate, template in zip(port.spec.candidates, templates, strict=False):
        variables.append(
            {
                **template,
                "id": candidate.id,
                "lower": candidate.lower,
                "upper": candidate.upper,
                "initial": candidate.initial,
                "opposed_by": ["analytical test"] if candidate.searched else [],
                "note": "Synthetic analytical input with a fake handle",
                "hysys_handle": {**template["hysys_handle"], "name": candidate.id},
            }
        )
    outcome = next(c for c in source["constraints"] if c.get("type") == "upper_limit")
    required = (
        port.spec.required_slacks
        if port.spec.required_slacks is not None
        else port.spec.gp_slacks
    )
    data = {
        **source,
        "variables": variables,
        "structural_tier": [],
        "constraints": [{**outcome, "id": name} for name in required],
    }
    return data, resolved_for(settings)


def resolved_for(settings):
    from sketch2sim.optim.settings import settings_sha256

    from .test_evaluator import settings as frozen_settings

    frozen = frozen_settings(budget=settings.solve_budget)
    block = frozen["optimizer"]
    for name, value in asdict(settings).items():
        group = (
            block.setdefault("stopping", {})
            if name in ("hv_window", "hv_plateau_pct")
            else block
        )
        group[name] = {"value": value, "unit": "-"}
    frozen["sha256"] = settings_sha256(frozen)
    return frozen


def settings_for(port, settings):
    from sketch2sim.optim.evaluator import search_id, search_identity

    port.solve_budget = settings.solve_budget
    data, frozen = analytical_sources(port, settings)
    manifest = hashlib.sha256(b"X14 in-process analytic case, revision 1").hexdigest()
    return dict(
        base_case_id=port.base_case_id,
        spec=port.spec,
        settings=settings,
        record=SearchRecord(None),
        search_id=search_id(manifest, data, frozen),
        search_identity=search_identity(manifest, data, frozen),
        settings_sha256=frozen["sha256"],
        screening_metric_ids=IDS,
    )


def dispatch(port, record, settings=SETTINGS, *, evaluate=None, rows=None, **kwargs):
    authenticated = settings_for(port, settings)
    arguments = {**authenticated, "record": record, **kwargs}
    original = evaluate or port.evaluate
    ledger = None

    def analytical_e1(request):
        nonlocal ledger
        result = original(request)
        if not result.served and record.folder is not None:
            if ledger is None:
                ledger = Ledger(record.folder)
            ledger.append(result.row)
        return result

    analytical_e1.search_identity = authenticated["search_identity"]
    analytical_e1.base_case_id = port.base_case_id
    return loop.run_search(analytical_e1, rows or (lambda: port.rows), **arguments)


def untouched(*args, **kwargs):
    pytest.fail("a forbidden callback was reached")


def bytes_in(folder):
    return {p.name: p.read_bytes() for p in folder.iterdir() if p.is_file()}


def replace_ledger(folder, rows):
    (folder / "evaluations.jsonl").write_bytes(
        b"".join(
            json.dumps(row, separators=(",", ":")).encode("ascii") + b"\n"
            for row in rows
        )
    )


def scripted(monkeypatch, fn):
    """Supply deterministic points only for ledger, counting and failure-path tests."""
    calls = []

    def proposal(self, rows, centre, region, frame, required, seed):
        calls.append(
            (
                tuple(row["eval_id"] for row in rows),
                centre["eval_id"],
                region.length,
                seed,
            )
        )
        return fn(len(calls) - 1, self), {}

    monkeypatch.setattr(loop._FourPhaseSearch, "_proposal", proposal)
    return calls


def test_phase_boundary_update_stays_atomic_on_refused_write(tmp_path, monkeypatch):
    record = SearchRecord(tmp_path)
    record.set("seed", 0)
    before = bytes_in(tmp_path)

    def refused(name, fields):
        assert (
            name == "search.json" and "reference_point" in fields and "frame" in fields
        )
        raise OSError("test write failed")

    monkeypatch.setattr(record, "_write", refused)
    with pytest.raises(OSError, match="test write failed"):
        record.update({"reference_point": {}, "frame": {}})
    assert bytes_in(tmp_path) == before and record.data == {"seed": 0}


def test_ordinary_dispatch_uses_the_full_archive_and_refuses_a_foreign_proposer(
    tmp_path,
):
    port = StandInEvaluator(_Problem(), solve_budget=10)
    record = SearchRecord(tmp_path)
    populations = loop._densify_populations()
    assert populations.contribution == populations.measured == SEARCH_ORIGINS
    with pytest.raises(ConfigError, match="configured qLogNEHVI acquisition"):
        dispatch(port, record, evaluate=untouched, rows=untouched, proposer=untouched)
    assert record.data == {} and bytes_in(tmp_path) == {}


@pytest.mark.parametrize("changes", [{"search_id": None}, {"base_case_id": " "}])
def test_normal_entry_requires_both_identities_without_io(tmp_path, changes):
    port = StandInEvaluator(_Problem(), solve_budget=10)
    with pytest.raises(ConfigError):
        dispatch(
            port, SearchRecord(tmp_path), evaluate=untouched, rows=untouched, **changes
        )
    assert bytes_in(tmp_path) == {}


@pytest.mark.parametrize("key", IDS)
def test_each_physical_metric_has_typed_preflight_without_io(tmp_path, key):
    port = StandInEvaluator(_Problem(), solve_budget=10)
    with pytest.raises(loop.ObjectiveMissing, match=key + ": equipment input"):
        dispatch(
            port,
            SearchRecord(tmp_path),
            evaluate=untouched,
            rows=untouched,
            missing={key: ("equipment input",)},
        )
    assert bytes_in(tmp_path) == {}


def test_actual_cs4_workbook_and_e2_map_stop_before_io(cs4_workbook, tmp_path):
    from sketch2sim.optim.metrics_engine import MetricsEngine
    from sketch2sim.optim.settings import load_settings, settings_sha256

    from .conftest import FIXED_NOW
    from .test_metrics_engine import MANIFEST, _plan

    data = load_settings(cs4_workbook, now=FIXED_NOW).data
    data["sha256"] = settings_sha256(data)
    plan = _plan(
        json.loads(MANIFEST.read_text(encoding="utf-8")), credited=["S16", "S17", "S19"]
    )
    engine = MetricsEngine(settings=data, plan=plan)
    assert set(engine.missing_by_objective) == {"capex_MUSD"}
    before = bytes_in(tmp_path)
    with pytest.raises(loop.ObjectiveMissing, match="Pumps: Centrifugal"):
        dispatch(
            StandInEvaluator(_Problem(), solve_budget=10),
            SearchRecord(tmp_path),
            evaluate=untouched,
            rows=untouched,
            missing=engine.missing_by_objective,
        )
    assert bytes_in(tmp_path) == before


def test_five_subproblems_precede_densify_and_preserve_both_boundaries(
    experiment, monkeypatch, tmp_path
):
    problem = _Problem(
        values=lambda x: tuple(1 + (x[0] - c) ** 2 for c in (0.23, 0.79, 0.49))
    )
    port = StandInEvaluator(problem, solve_budget=100)
    settings = replace(
        SETTINGS, hv_window=3, hv_plateau_pct=1e8, backbone_evals_per_run=3
    )
    calls = scripted(monkeypatch, lambda i, _: {"x": 0.321 + i * 0.001})
    record = SearchRecord(tmp_path)
    result = dispatch(port, record, settings)
    assert result.stop_rule == loop.STOP_PLATEAU and result.backbone.completed
    assert len(result.backbone.runs) == 5 and len(calls) == 3
    assert [event["seed"] for event in result.events if "proposal_index" in event] == [
        stream_seed(settings.seed, "densify", index) for index in range(3)
    ]
    prefix = [
        row for row in port.rows if row["origin"] in ("base", "screening", "init")
    ]
    point, frame = search_reference(prefix, port.base_case_id, port.spec.objectives)
    assert result.reference == point and result.frame == frame
    assert record.get("reference_point") == point.as_json()
    assert record.get("frame") == frame.as_json()
    assert result.densify_frame == backbone.archive_frame(
        result.backbone.archive, port.spec.objectives
    )
    # The capped runs improve the physical OpEx ideal after the three anchors.
    assert (
        result.densify_frame.ideal[IDS[1]]
        < result.backbone.refreshed_frame.ideal[IDS[1]]
    )
    assert set(row["verifies"] for row in port.rows if row["origin"] == "eps_pair") == {
        row["eval_id"] for row in prefix
    }
    before = bytes_in(tmp_path)
    monkeypatch.setattr(loop, "_densify_populations", untouched)
    # The later anchors change an extreme. The stop still holds under every B5
    # frame compatible with the archived rows, without entering the evaluator.
    assert frame.ideal != result.densify_frame.ideal
    restored = dispatch(
        port, SearchRecord(tmp_path), settings, evaluate=untouched, rows=untouched
    )
    assert restored.stop_rule == loop.STOP_PLATEAU and not restored.entered
    assert bytes_in(tmp_path) == before


def test_a_start_set_aside_in_the_backbone_still_completes_it_and_phase_3_starts(
    experiment, monkeypatch, tmp_path
):
    """(f) Amendment 175: the first new backbone row fails, inside run 1's initial set.
    Every objective rises with x, so run 1's start ranks first in the next subproblem: run
    2 passes over it, and no later run takes it (a later run that found a lower row before
    it needs no pass). The backbone still counts as complete, and phase 3 starts through
    ``completed``, with no densify key in ``search.json``."""
    failing = {}
    problem = _Problem(
        values=lambda x: (2 + x[0], 1 + x[0], 3 + x[0]),
        crash=lambda x: failing.get("x") == tuple(x),
    )
    port = StandInEvaluator(problem, solve_budget=100)
    names = [candidate.id for candidate in port.spec.candidates]

    def evaluate(request):
        if request.origin == "backbone" and not failing and port._find(request) is None:
            failing["x"] = tuple(request.x[name] for name in names)
        return port.evaluate(request)

    settings = replace(
        SETTINGS, hv_window=3, hv_plateau_pct=1e8, backbone_evals_per_run=4
    )
    scripted(monkeypatch, lambda i, _: {"x": 0.321 + i * 0.001})
    result = dispatch(port, SearchRecord(tmp_path), settings, evaluate=evaluate)
    first = result.backbone.runs[0]
    assert first.reason == "hidden_failure"
    assert first.objective_calls <= 2 * len(first.start_unit) + 1
    assert tuple(first.failure_row["x"][name] for name in names) == failing["x"]
    start = first.selected_start["eval_id"]
    reports = [event for event in result.events if "backbone_run" in event]
    assert [report["backbone_run"] for report in reports] == [1, 2, 3, 4, 5]
    assert "skipped_start_eval_ids" not in reports[0]
    assert reports[1]["skipped_start_eval_ids"] == [start]
    for report in reports[1:]:
        assert report["selected_start_eval_id"] != start
        assert report.get("skipped_start_eval_ids", [start]) == [start]
    assert result.backbone.completed and result.densify_frame is not None
    assert result.stop_rule == loop.STOP_PLATEAU
    assert any(row["origin"] == "densify" for row in port.rows)
    record = json.loads((tmp_path / "search.json").read_text(encoding="utf-8"))
    assert loop.DENSIFY_AFTER_UNRESOLVED not in record


def test_interrupted_screening_write_can_reenter_after_identifying_config(
    experiment, monkeypatch, tmp_path
):
    port = StandInEvaluator(_Problem(), solve_budget=80)
    record = SearchRecord(tmp_path)

    def interrupted(fields):
        raise OSError("lost power before screening.json")

    monkeypatch.setattr(record, "write_screening", interrupted)
    with pytest.raises(OSError, match="lost power"):
        dispatch(port, record)
    assert (tmp_path / "optimizer_config.json").is_file()
    assert not (tmp_path / "screening.json").exists()
    prefix = list(port.rows)
    scripted(monkeypatch, lambda i, _: {"x": 0.2985})
    result = dispatch(
        port, SearchRecord(tmp_path), replace(SETTINGS, hv_window=1, hv_plateau_pct=1e8)
    )
    assert (
        result.stop_rule == loop.STOP_PLATEAU
        and (tmp_path / "screening.json").is_file()
    )
    assert port.rows[: len(prefix)] == prefix


def test_early_budget_cannot_claim_zero_callback_completion_and_can_resume(
    experiment, monkeypatch, tmp_path
):
    port = StandInEvaluator(_Problem(), solve_budget=1)
    record = SearchRecord(tmp_path)
    first = dispatch(port, record, replace(SETTINGS, solve_budget=1))
    assert first.stop_rule == loop.STOP_BUDGET and "e4" not in record.data
    monkeypatch.setattr(
        loop, "_densify_populations", lambda: (_ for _ in ()).throw(ConfigError("held"))
    )
    with pytest.raises(ConfigError, match="held"):
        dispatch(
            port,
            SearchRecord(tmp_path),
            replace(SETTINGS, solve_budget=1),
            evaluate=untouched,
            rows=untouched,
        )
    monkeypatch.setattr(loop, "_densify_populations", lambda: experiment)
    calls = scripted(monkeypatch, lambda i, _: {"x": 0.203 + i * 0.001})
    result = dispatch(
        port, SearchRecord(tmp_path), replace(SETTINGS, hv_window=1, hv_plateau_pct=1e8)
    )
    assert result.entered and result.stop_rule == loop.STOP_PLATEAU and len(calls) == 1


def test_incomplete_phase_two_carries_disposition_without_dependent_proposal(
    experiment, monkeypatch, tmp_path
):
    port = StandInEvaluator(_Problem(crash=lambda _: True), solve_budget=100)
    monkeypatch.setattr(loop._FourPhaseSearch, "_proposal", untouched)
    result = dispatch(port, SearchRecord(tmp_path))
    assert result.entered and result.stop_rule is None and not result.backbone.completed
    assert (
        result.densify_frame is None and result.events[-1]["backbone"] == "incomplete"
    )
    assert all(row["origin"] != "densify" for row in port.rows)


def test_reentry_uses_saved_window_and_resets_actual_proposal_index(
    experiment, monkeypatch, tmp_path
):
    port = StandInEvaluator(_Problem(), solve_budget=80)
    calls = scripted(monkeypatch, lambda i, _: {"x": 0.3331 + i * 0.0001})
    record = SearchRecord(tmp_path)
    first = dispatch(port, record, replace(SETTINGS, hv_window=2, hv_plateau_pct=1e8))
    assert first.stop_rule == loop.STOP_PLATEAU and len(calls) == 2
    historic = [row["eval_id"] for row in port.rows if row["origin"] == "densify"]
    second = dispatch(
        port, SearchRecord(tmp_path), replace(SETTINGS, hv_window=3, hv_plateau_pct=1e8)
    )
    assert second.stop_rule == loop.STOP_PLATEAU and len(calls) == 3
    attempts = [e for e in second.events if "proposal_index" in e]
    assert len(attempts) == 1 and attempts[0]["proposal_index"] == 0
    assert set(historic) <= set(calls[-1][0])
    assert not set(historic) & {row["eval_id"] for row in second.backbone.archive}
    assert first.densify_frame == second.densify_frame


@pytest.mark.parametrize("checkpoint_kind", ["failed", "unmeasured"])
def test_drift_after_failed_25th_search_row_repaired_before_budget_and_reused(
    experiment, monkeypatch, tmp_path, checkpoint_kind
):
    outlet = "measured_outlet"
    problem = _Problem(slacks=lambda x: {outlet: 1.0})
    port = StandInEvaluator(problem, solve_budget=80)
    port.spec = replace(port.spec, required_slacks=(outlet,))
    scripted(monkeypatch, lambda i, _: {"x": 0.2121 + i * 0.00001})
    requests = []
    opt = ("backbone", "densify")

    def interrupted(request):
        count = sum(row["origin"] in opt for row in port.rows)
        if request.origin == "drift_check":
            requests.append(request)
            raise RuntimeError("lost power between search row and drift check")
        if request.origin == "densify" and count == 24:
            if checkpoint_kind == "unmeasured":
                measured = port.evaluate(request)
                assert not measured.served
                port.rows[-1]["gate"].update(slacks={}, scaled_slacks={})
                return replace(measured, row=port.rows[-1].copy())
            problem.crash = lambda _: True
            try:
                return port.evaluate(request)
            finally:
                problem.crash = lambda _: False
        return port.evaluate(request)

    with pytest.raises(RuntimeError, match="lost power"):
        dispatch(port, SearchRecord(tmp_path), evaluate=interrupted)
    assert len(requests) == 1
    checkpoint = port.rows[-1]
    assert checkpoint["origin"] == "densify"
    if checkpoint_kind == "failed":
        assert checkpoint["gate"]["status"] == "failed"
    else:
        assert checkpoint["gate"]["status"] == "ok" and not checkpoint["gate"]["slacks"]
    assert sum(r["origin"] in opt for r in port.rows) == 25
    assert not any(r["origin"] == "drift_check" for r in port.rows)
    count = sum(r["origin"] in SEARCH_ORIGINS for r in port.rows)
    smaller = replace(SETTINGS, solve_budget=count)
    result = dispatch(port, SearchRecord(tmp_path), smaller)
    assert result.stop_rule == loop.STOP_BUDGET
    check = port.rows[-1]
    event = next(e for e in result.events if "drift_check" in e)
    assert event["evidence"] == "new" and event["ordinal"] == 25
    assert result.events[0]["drift_check_counts"] == {"fresh": 1, "served": 0}
    assert event["checkpoint_eval_id"] == checkpoint["eval_id"]
    assert event["verifies"] == check["verifies"] == requests[0].verifies
    assert check["origin"] == "drift_check" and check["x"] == requests[0].x
    length = len(port.rows)
    replay = dispatch(port, SearchRecord(tmp_path), replace(smaller, hv_window=31))
    assert replay.stop_rule == loop.STOP_BUDGET and len(port.rows) == length
    assert next(e for e in replay.events if "drift_check" in e)["evidence"] == "reused"
    assert replay.events[0]["drift_check_counts"] == {"fresh": 0, "served": 1}


def test_served_proposals_spend_no_budget_and_reach_empty_collapse(
    experiment, monkeypatch, tmp_path
):
    port = StandInEvaluator(_Problem(), solve_budget=80)
    scripted(monkeypatch, lambda i, search: search.spec.held)
    result = dispatch(port, SearchRecord(tmp_path))
    assert result.stop_rule == loop.STOP_COLLAPSE
    events = [e for e in result.events if "proposal_index" in e]
    assert len(events) > 1 and all(e["served"] and not e["success"] for e in events)
    assert [e["proposal_index"] for e in events] == list(range(len(events)))
    assert not any(row["origin"] == "densify" for row in port.rows)


@pytest.mark.parametrize(
    "damage",
    [
        "identity",
        "seed",
        "e4",
        "algorithm",
        "label",
        "limits",
        "rule",
        "flat",
        "absent",
        "numeric",
    ],
)
def test_bad_stopped_metadata_refuses_without_callbacks_or_overwrite(
    experiment, monkeypatch, tmp_path, damage
):
    port = StandInEvaluator(_Problem(), solve_budget=80)
    settings = replace(SETTINGS, hv_window=1, hv_plateau_pct=1e8)
    scripted(monkeypatch, lambda i, _: {"x": 0.23259})
    record = SearchRecord(tmp_path)
    assert dispatch(port, record, settings).stop_rule == loop.STOP_PLATEAU
    if damage == "algorithm":
        path = tmp_path / "optimizer_config.json"
        data = json.loads(path.read_text())
        data["phases"][-1]["name"] = "bayes"
        path.write_text(json.dumps(data), encoding="ascii")
    elif damage == "absent":
        record.update(
            dict.fromkeys(("frame", "reference_point"), {"absent": "no converged row"})
        )
    else:
        key, value = {
            "identity": ("search_id", "a" * 64),
            "seed": ("seed", 4),
            "numeric": (
                "reference_point",
                {**record.get("reference_point"), "values": dict.fromkeys(IDS, 0.0)},
            ),
            "e4": ("e4", {**record.get("e4"), "scaling": {"x": "log"}}),
            "label": ("stop_rule", "done"),
            "limits": ("stop_limits", {**settings.stop_limits(), "solve_budget": True}),
            "rule": (
                "reference_point",
                {**record.get("reference_point"), "rule": "invented"},
            ),
            "flat": ("frame", {**record.get("frame"), "flat": [IDS[0], IDS[0]]}),
        }[damage]
        record.set(key, value)
    before = bytes_in(tmp_path)
    with pytest.raises(ValueError):
        dispatch(
            port, SearchRecord(tmp_path), settings, evaluate=untouched, rows=untouched
        )
    assert bytes_in(tmp_path) == before


def test_replayed_observed_reference_disagreement_is_not_replaced(
    experiment, monkeypatch, tmp_path
):
    port = StandInEvaluator(_Problem(), solve_budget=80)
    scripted(monkeypatch, lambda i, _: {"x": 0.214 + i * 0.001})
    settings = replace(SETTINGS, hv_window=1, hv_plateau_pct=1e8)
    record = SearchRecord(tmp_path)
    dispatch(port, record, settings)
    point = record.get("reference_point")
    frame = record.get("frame")
    key = IDS[0]
    lo, hi = frame["ideal"][key] + 0.5, frame["nadir"][key] + 0.5
    shifted = {
        **frame,
        "ideal": {**frame["ideal"], key: lo},
        "nadir": {**frame["nadir"], key: hi},
    }
    wrong = {
        **point,
        "values": {**point["values"], key: hi + loop.REFERENCE_MARGIN * (hi - lo)},
    }
    record.update({"reference_point": wrong, "frame": shifted})
    original_count = len(port.rows)
    before = bytes_in(tmp_path)
    with pytest.raises(ConfigError, match="differs from its returned"):
        dispatch(port, SearchRecord(tmp_path), replace(settings, hv_window=2))
    assert bytes_in(tmp_path) == before and len(port.rows) == original_count


def test_same_best_at_two_densify_checkpoints_reuses_one_cold_row_and_counts_it(
    experiment, monkeypatch, tmp_path
):
    problem = _Problem(values=lambda x: (1 + (x[0] - 0.5) ** 2,) * 3)
    port = StandInEvaluator(problem, solve_budget=60)
    settings = replace(SETTINGS, solve_budget=60, hv_window=200)
    scripted(monkeypatch, lambda i, _: {"x": 0.3717 + 0.0001 * i})
    result = dispatch(port, SearchRecord(tmp_path), settings)
    assert result.stop_rule == loop.STOP_BUDGET
    checks = [e for e in result.events if "drift_check" in e]
    assert [e["ordinal"] for e in checks] == [25, 50]
    assert [e["evidence"] for e in checks] == ["new", "reused"]
    assert checks[0]["verifies"] == checks[1]["verifies"] == port.rows[0]["eval_id"]
    assert checks[0]["drift_check"] == checks[1]["drift_check"]
    assert sum(r["origin"] == "drift_check" for r in Ledger(tmp_path).rows) == 1
    assert result.events[0]["drift_check_counts"] == {"fresh": 1, "served": 1}
    count = len(port.rows)
    again = dispatch(port, SearchRecord(tmp_path), replace(settings, hv_window=201))
    assert len(port.rows) == count and again.events[0]["drift_check_counts"] == {
        "fresh": 0,
        "served": 2,
    }


def test_normal_entry_uses_the_full_archive_when_the_restricted_centre_differs(
    experiment, monkeypatch, tmp_path
):
    port = StandInEvaluator(_Problem(), solve_budget=80)
    scripted(monkeypatch, lambda i, _: {"x": 0.33511 + 0.0001 * i})
    origins = {}

    def observations(request):
        result = port.evaluate(request)
        if result.served or request.origin not in SEARCH_ORIGINS:
            return result
        origin = request.origin
        origins[origin] = origins.get(origin, 0) + 1
        if origin == "base":
            values = (1, 4, 1)
        elif origin == "screening":
            values = (0.1, 0.1, 0.1) if origins[origin] == 1 else (8, 8, 8)
        elif origin == "init" and origins[origin] == 1:
            values = (5, 1, 1)
        else:
            values = (1.1, 4.1, 1)
        port.rows[-1]["metrics"] = dict(zip(IDS, values, strict=True))
        return replace(result, row=port.rows[-1].copy())

    settings = replace(SETTINGS, hv_window=1, hv_plateau_pct=0.1)
    result = dispatch(port, SearchRecord(tmp_path), settings, evaluate=observations)
    proposal = next(e for e in result.events if "proposal_index" in e)
    archive = [
        r
        for r in port.rows
        if r["origin"] in SEARCH_ORIGINS and r["eval_id"] < proposal["eval_id"]
    ]
    geometry = loop.DensifyGeometry(
        port.base_case_id, port.spec.objectives, result.densify_frame, result.reference
    )
    full = geometry.centre(archive)
    # This restricted population is an analytical comparison only.
    restricted = geometry.centre([r for r in archive if r["origin"] in CONTRIBUTORS])
    assert full["origin"] == "base" and restricted["origin"] == "init"
    assert proposal["centre"] == full["eval_id"] != restricted["eval_id"]


def test_dominating_morris_row_affects_measured_hv_and_the_full_archive_centre(
    experiment, monkeypatch, tmp_path
):
    port = StandInEvaluator(_Problem(), solve_budget=80)
    scripted(monkeypatch, lambda i, _: {"x": 0.335 + 0.001 * i})

    def evaluations(request):
        result = port.evaluate(request)
        if not result.served and request.origin in ("screening", "densify"):
            # The Morris point dominates the new candidate. The new candidate
            # still dominates every base/init/backbone point of this fixture.
            value = 0.01 if request.origin == "screening" else 0.5
            port.rows[-1]["metrics"] = dict.fromkeys(IDS, value)
            return replace(result, row=port.rows[-1].copy())
        return result

    configured = replace(SETTINGS, hv_window=1, hv_plateau_pct=0.01)
    result = dispatch(port, SearchRecord(tmp_path), configured, evaluate=evaluations)
    (event,) = [e for e in result.events if "proposal_index" in e]
    assert result.backbone.completed and result.stop_rule == loop.STOP_PLATEAU
    assert not event["served"] and not event["success"]
    geometry = loop.DensifyGeometry(
        port.base_case_id,
        port.spec.objectives,
        result.densify_frame,
        result.reference,
        required_slacks=(),
    )
    eligible = [
        r
        for r in port.rows
        if r["origin"] in CONTRIBUTORS and r["eval_id"] < event["eval_id"]
    ]
    new = next(r for r in port.rows if r["eval_id"] == event["eval_id"])
    full_archive = [
        r
        for r in port.rows
        if r["origin"] in SEARCH_ORIGINS and r["eval_id"] < event["eval_id"]
    ]
    assert geometry.centre(full_archive)["eval_id"] == event["centre"]
    assert event["centre"] in {r["eval_id"] for r in eligible}
    assert geometry.success(
        geometry.incumbent(eligible), geometry.incumbent([*eligible, new]), served=False
    )
    # The eligible-only population improves. Under the approved full population,
    # Morris dominates the candidate and the immutable ledger proves the plateau.
    before = bytes_in(tmp_path)
    monkeypatch.setattr(loop, "_densify_populations", untouched)
    assert not dispatch(
        port, SearchRecord(tmp_path), configured, evaluate=untouched, rows=untouched
    ).entered
    assert bytes_in(tmp_path) == before


def test_later_screening_gain_disproves_a_plateau_even_when_eligible_rows_are_flat(
    tmp_path, monkeypatch
):
    port = StandInEvaluator(_Problem(), solve_budget=80)
    configured = replace(SETTINGS, hv_window=2, hv_plateau_pct=0.1)
    scripted(monkeypatch, lambda i, _: {"x": 0.29561 + i * 0.0001})

    def plateau_rows(request):
        result = port.evaluate(request)
        if request.origin == "densify" and not result.served:
            port.rows[-1]["metrics"] = dict.fromkeys(IDS, 10.0)
            return replace(result, row=port.rows[-1].copy())
        return result

    result = dispatch(port, SearchRecord(tmp_path), configured, evaluate=plateau_rows)
    assert result.stop_rule == loop.STOP_PLATEAU
    rows = Ledger(tmp_path).rows
    assert [row["origin"] for row in rows[-2:]] == ["densify", "densify"]
    # This historical row is outside the returned Morris design. It belongs to
    # the full archive between the two paid samples but adds no sample itself.
    screening = {
        **rows[-1],
        "origin": "screening",
        "x": {"x": 0.4987654},
        "metrics": dict.fromkeys(IDS, -20.0),
    }
    rows[-1] = {**rows[-1], "eval_id": rows[-1]["eval_id"] + 1}
    rows.insert(-1, screening)
    geometry = loop.DensifyGeometry(
        port.base_case_id, port.spec.objectives, result.densify_frame, result.reference
    )
    before = rows[:-3]

    def eligible(data):
        return [row for row in data if row["origin"] in CONTRIBUTORS]

    assert (
        geometry.incumbent(eligible(rows)).hypervolume
        == geometry.incumbent(eligible(before)).hypervolume
    )
    assert (
        geometry.incumbent(rows).hypervolume
        > 2 * geometry.incumbent(before).hypervolume
    )
    replace_ledger(tmp_path, rows)
    retained = bytes_in(tmp_path)
    for settings in (configured, replace(configured, hv_window=3)):
        with pytest.raises(ConfigError, match="full.*archive.*contradict"):
            dispatch(
                port,
                SearchRecord(tmp_path),
                settings,
                evaluate=untouched,
                rows=untouched,
            )
        assert bytes_in(tmp_path) == retained


def test_served_densify_changes_the_live_frame_at_one_percent_and_leaves_historical_ambiguity(
    monkeypatch, tmp_path
):
    from sketch2sim.optim.evaluator import Request

    old_x, new_x = 0.33429, 0.781234

    def metrics(x):
        return {0.5: (1, 1, 1), old_x: (4, 2, 2), new_x: (0.989, 1, 1)}.get(
            x[0], (2, 2, 2)
        )

    def solve(fun, x0, *, constraints, callback, **kwargs):
        x = np.array([old_x])
        fun(x)
        maxcv = max(0.0, -min(constraints[0].fun(x))) if constraints else 0.0
        callback(x)
        return SimpleNamespace(
            status=0, success=maxcv == 0, message="final radius", x=x, maxcv=maxcv
        )

    _install_scripted_solver(monkeypatch, solve)
    port = StandInEvaluator(_Problem(values=metrics), solve_budget=80)
    configured = replace(SETTINGS, hv_window=2, hv_plateau_pct=1.0)

    def interrupt(request):
        if request.origin == "backbone":
            raise RuntimeError("interrupt before the first backbone return")
        return port.evaluate(request)

    with pytest.raises(RuntimeError, match="interrupt before"):
        dispatch(port, SearchRecord(tmp_path), configured, evaluate=interrupt)
    earlier = port.evaluate(Request(x={"x": old_x}, origin="densify"))
    assert not earlier.served
    Ledger(tmp_path).append(earlier.row)
    proposals = scripted(monkeypatch, lambda i, _: {"x": new_x})
    result = dispatch(port, SearchRecord(tmp_path), configured)
    assert result.stop_rule == loop.STOP_PLATEAU and len(proposals) == 1
    assert earlier.row["eval_id"] in {
        row["eval_id"] for row in result.backbone.archive if row["origin"] == "densify"
    }
    assert result.frame.nadir[IDS[0]] == 2 and result.densify_frame.nadir[IDS[0]] == 4
    assert result.reference.values == dict.fromkeys(IDS, 2.1)
    rows = Ledger(tmp_path).rows
    before = [row for row in rows if row["eval_id"] < earlier.row["eval_id"]]

    def relative_rise(frame):
        geometry = loop.DensifyGeometry(
            port.base_case_id, port.spec.objectives, frame, result.reference
        )
        start = geometry.incumbent(before).hypervolume
        return (geometry.incumbent(rows).hypervolume - start) / start

    assert relative_rise(result.densify_frame) < 0.01 <= relative_rise(result.frame)
    # A historical implementation discarded returned densify rows from its frame.
    # Neither the persisted phase-1 frame nor the ledger identifies that version.
    stored = bytes_in(tmp_path)
    solves = port.solves
    for settings in (configured, replace(configured, hv_window=3)):
        with pytest.raises(ConfigError, match="plateau is indeterminate"):
            dispatch(
                port,
                SearchRecord(tmp_path),
                settings,
                evaluate=untouched,
                rows=untouched,
            )
        assert bytes_in(tmp_path) == stored and port.solves == solves


def test_historical_frame_proof_checks_512_extrema_states_and_preserves_larger_evidence(
    tmp_path, monkeypatch
):
    port = StandInEvaluator(_Problem(), solve_budget=80)
    settings = replace(SETTINGS, hv_window=1, hv_plateau_pct=1e8)
    scripted(monkeypatch, lambda i, _: {"x": 0.29814})
    assert (
        dispatch(port, SearchRecord(tmp_path), settings).stop_rule == loop.STOP_PLATEAU
    )
    ledger = Ledger(tmp_path).rows
    assert ledger[-1]["origin"] == "densify"
    prefix = [row for row in ledger if row["origin"] in ("base", "screening", "init")]
    search = loop._FourPhaseSearch.__new__(loop._FourPhaseSearch)
    search.spec = port.spec
    alternatives = []
    for key in IDS:
        for value in range(10, 17):
            number = len(ledger) + len(alternatives)
            alternatives.append(
                {
                    **prefix[0],
                    "eval_id": number,
                    "origin": "backbone",
                    "x": {"x": 0.705 + number * 1e-5},
                    "metrics": {**prefix[0]["metrics"], key: value},
                }
            )
    # Seven optional higher maxima on each of three axes, plus its original.
    frames = search._possible_plateau_frames(prefix, [*prefix, *alternatives], ())
    assert len(list(frames)) == 8**3
    extra = {
        **alternatives[-1],
        "eval_id": alternatives[-1]["eval_id"] + 1,
        "x": {"x": 0.82189},
        "metrics": {**alternatives[-1]["metrics"], IDS[-1]: 17},
    }
    final = {**ledger[-1], "eval_id": extra["eval_id"] + 1}
    replace_ledger(tmp_path, [*ledger[:-1], *alternatives, extra, final])
    stored = bytes_in(tmp_path)
    solves = port.solves
    with pytest.raises(ConfigError, match="proof-work limit of 512"):
        dispatch(
            port, SearchRecord(tmp_path), settings, evaluate=untouched, rows=untouched
        )
    assert bytes_in(tmp_path) == stored and port.solves == solves


@pytest.mark.parametrize(
    "window,damage",
    [
        (1, "lost"),
        (2, "lost"),
        (2, "failed"),
        (2, "infeasible"),
        (2, "missing_outcome"),
        (2, "check"),
        (2, "foreign"),
    ],
)
def test_stopped_plateau_needs_a_full_window_of_retained_paid_feasible_densify_rows(
    experiment, tmp_path, monkeypatch, window, damage
):
    outlet = "measured_outlet"
    port = StandInEvaluator(_Problem(slacks=lambda x: {outlet: 1.0}), solve_budget=80)
    port.spec = replace(port.spec, required_slacks=(outlet,))
    configured = replace(SETTINGS, hv_window=window, hv_plateau_pct=1e8)
    scripted(monkeypatch, lambda i, _: {"x": 0.29176 + i * 0.0001})
    assert (
        dispatch(port, SearchRecord(tmp_path), configured).stop_rule
        == loop.STOP_PLATEAU
    )
    monkeypatch.setattr(loop, "_densify_populations", untouched)
    initial = bytes_in(tmp_path)
    assert not dispatch(
        port, SearchRecord(tmp_path), configured, evaluate=untouched, rows=untouched
    ).entered
    assert bytes_in(tmp_path) == initial
    retained = Ledger(tmp_path).rows
    assert [r["eval_id"] for r in retained if r["origin"] == "densify"] == list(
        range(15, 15 + window)
    )
    last = retained[-1]
    if damage == "lost":
        retained.pop()
    elif damage == "failed":
        last["gate"].update(
            status="failed", failure_label="timeout", slacks=None, scaled_slacks=None
        )
        last["metrics"] = None
    elif damage == "infeasible":
        last["gate"].update(slacks={outlet: -5e-324}, scaled_slacks={outlet: -0.0})
    elif damage == "missing_outcome":
        last["gate"].update(slacks={}, scaled_slacks={})
    elif damage == "check":
        last.update(origin="drift_check", verifies=retained[0]["eval_id"])
        last["x"] = retained[0]["x"]
    else:
        last["base_case_id"] = "foreign-case"
    replace_ledger(tmp_path, retained)
    before = bytes_in(tmp_path)
    with pytest.raises(ValueError, match="paid densify rows|producing base"):
        dispatch(
            port, SearchRecord(tmp_path), configured, evaluate=untouched, rows=untouched
        )
    assert bytes_in(tmp_path) == before


def test_served_only_collapse_cannot_be_relabelled_as_a_31_observation_plateau(
    experiment, tmp_path, monkeypatch
):
    port = StandInEvaluator(_Problem(), solve_budget=80)
    configured = replace(SETTINGS, hv_window=31)
    scripted(monkeypatch, lambda i, search: search.spec.held)
    record = SearchRecord(tmp_path)
    assert dispatch(port, record, configured).stop_rule == loop.STOP_COLLAPSE
    assert sum(r["origin"] in SEARCH_ORIGINS for r in Ledger(tmp_path).rows) == 7
    assert not dispatch(
        port, SearchRecord(tmp_path), configured, evaluate=untouched, rows=untouched
    ).entered
    record.set("stop_rule", loop.STOP_PLATEAU)
    before = bytes_in(tmp_path)
    with pytest.raises(ConfigError, match="needs 31.*has 0"):
        dispatch(
            port, SearchRecord(tmp_path), configured, evaluate=untouched, rows=untouched
        )
    assert bytes_in(tmp_path) == before


def test_corroborated_phase_three_scale_rejects_a_full_archive_hypervolume_rise(
    experiment, tmp_path, monkeypatch
):
    port = StandInEvaluator(_Problem(), solve_budget=80)
    configured = replace(SETTINGS, hv_window=2, hv_plateau_pct=1e8)
    scripted(monkeypatch, lambda i, _: {"x": 0.294716 + i * 0.0001})
    result = dispatch(port, SearchRecord(tmp_path), configured)
    assert result.stop_rule == loop.STOP_PLATEAU
    retained = Ledger(tmp_path).rows
    assert retained[-1]["origin"] == "densify"
    assert (
        result.frame.ideal == result.densify_frame.ideal
        and result.frame.nadir == result.densify_frame.nadir
    )
    retained[-1]["metrics"].update(dict.fromkeys(IDS, -1e6))
    replace_ledger(tmp_path, retained)
    before = bytes_in(tmp_path)
    with pytest.raises(ConfigError, match="full current-base archive contradicts"):
        dispatch(
            port, SearchRecord(tmp_path), configured, evaluate=untouched, rows=untouched
        )
    assert bytes_in(tmp_path) == before


def test_lost_terminal_row_refuses_a_prior_paid_window_that_was_still_improving(
    experiment, tmp_path, monkeypatch
):
    # The first feasible paid point greatly improves the full archive. Its duplicate
    # objective triple at a different x creates the genuine one-observation plateau.
    points = (0.289731, 0.289732)
    problem = _Problem(
        values=lambda x: (
            (-100.0,) * 3 if x[0] in points else (2 + x[0], 2 - x[0], 2 + x[0] ** 2)
        )
    )
    port = StandInEvaluator(problem, solve_budget=80)
    configured = replace(SETTINGS, hv_window=1, hv_plateau_pct=0.01)
    scripted(monkeypatch, lambda i, _: {"x": points[i]})
    result = dispatch(port, SearchRecord(tmp_path), configured)
    assert result.stop_rule == loop.STOP_PLATEAU
    rows = Ledger(tmp_path).rows
    assert [r["x"]["x"] for r in rows if r["origin"] == "densify"] == list(points)
    assert rows.pop()["x"]["x"] == points[-1]
    replace_ledger(tmp_path, rows)
    before = bytes_in(tmp_path)
    with pytest.raises(ConfigError, match="full current-base archive contradicts"):
        dispatch(
            port, SearchRecord(tmp_path), configured, evaluate=untouched, rows=untouched
        )
    assert bytes_in(tmp_path) == before


def test_morris_each_mu_star_has_its_observed_denominator_and_old_record_stays_immutable(
    experiment, monkeypatch, tmp_path
):
    port = StandInEvaluator(_Problem(), solve_budget=80)
    settings = replace(SETTINGS, morris_r=4, hv_window=1, hv_plateau_pct=1e8)
    scripted(monkeypatch, lambda i, _: {"x": 0.3197 + i * 0.0001})

    def reports(req):
        result = port.evaluate(req)
        if not result.served and not req.is_check:
            row = port.rows[-1]
            row["metrics"]["recovery"] = req.x["x"] if req.x["x"] < 0.99 else None
            return replace(result, row=row.copy())
        return result

    record = SearchRecord(tmp_path)
    assert (
        dispatch(port, record, settings, evaluate=reports).stop_rule
        == loop.STOP_PLATEAU
    )
    path = tmp_path / "screening.json"
    report = json.loads(path.read_text())
    item = report["variables"]["x"]
    counts = item["effects_survived_by_metric"]
    assert item["effects_survived"] == 4 and all(counts[key] == 4 for key in IDS)
    assert 0 < counts["recovery"] < 4 and counts["co2e_annual_t_y"] == 0
    assert item["mu_star"]["co2e_annual_t_y"] is None
    assert counts.keys() == item["mu_star"].keys()
    del item["effects_survived_by_metric"]
    path.write_text(json.dumps(report, indent=4), encoding="ascii")
    earlier = path.read_bytes()
    assert dispatch(
        port, SearchRecord(tmp_path), replace(settings, hv_window=2), evaluate=reports
    ).entered
    assert path.read_bytes() == earlier


def test_active_replay_keeps_contradicted_morris_measurements_intact(
    experiment, monkeypatch, tmp_path
):
    port = StandInEvaluator(_Problem(), solve_budget=80)
    setup = replace(SETTINGS, hv_window=1, hv_plateau_pct=1e8)
    scripted(monkeypatch, lambda i, _: {"x": 0.29337 + 0.0001 * i})
    assert dispatch(port, SearchRecord(tmp_path), setup).stop_rule == loop.STOP_PLATEAU
    path = tmp_path / "screening.json"
    reported = json.loads(path.read_text())
    reported["variables"]["x"]["effects_survived_by_metric"][IDS[0]] = 100
    path.write_text(json.dumps(reported), encoding="ascii")
    before = bytes_in(tmp_path)
    with pytest.raises(ConfigError, match="stored Morris report"):
        dispatch(port, SearchRecord(tmp_path), replace(setup, hv_window=2))
    assert bytes_in(tmp_path) == before


def test_process_phase_one_and_quiet_replay_use_canonical_outlet_measurements(
    experiment, monkeypatch, tmp_path
):
    outlet = "outlet__Benzene"
    problem = _Problem(
        values=lambda x: (2.0 if x[0] < 0.5 else 3.0, 1 + x[0], 3 - x[0]),
        slacks=lambda x: {outlet: 1.0},
    )
    port = StandInEvaluator(problem, solve_budget=80)
    port.spec = replace(port.spec, required_slacks=(outlet,))
    broken = []

    def with_outlier(req):
        result = port.evaluate(req)
        if req.origin == "init" and not result.served and not broken:
            row = port.rows[-1]
            row["metrics"][IDS[0]] = 1000.0
            row["gate"].update(slacks={}, scaled_slacks={})
            broken.append(row["eval_id"])
            return replace(result, row=row.copy())
        return result

    settings = replace(SETTINGS, sobol_factor=8, hv_window=1, hv_plateau_pct=1e8)
    scripted(monkeypatch, lambda i, _: {"x": 0.39871})
    record = SearchRecord(tmp_path)
    result = dispatch(port, record, settings, evaluate=with_outlier)
    assert len(broken) == 1 and result.stop_rule == loop.STOP_PLATEAU
    assert result.reference.values[IDS[0]] == pytest.approx(3.1)
    assert result.frame.nadir[IDS[0]] == 3.0 and result.frame.n_rows >= 10
    assert not dispatch(
        port, SearchRecord(tmp_path), settings, evaluate=untouched, rows=untouched
    ).entered
    old_point, old_frame = search_reference(
        port.rows, port.base_case_id, port.spec.objectives
    )
    assert old_point.values[IDS[0]] == pytest.approx(1099.8)
    record.update(
        {"reference_point": old_point.as_json(), "frame": old_frame.as_json()}
    )
    before = bytes_in(tmp_path)
    with pytest.raises(ConfigError, match="differs from its returned"):
        dispatch(
            port, SearchRecord(tmp_path), settings, evaluate=untouched, rows=untouched
        )
    assert bytes_in(tmp_path) == before


def test_exhausted_budget_still_looks_up_each_served_proposal_then_refuses_actual_miss(
    experiment, monkeypatch, tmp_path
):
    port = StandInEvaluator(_Problem(), solve_budget=80)
    scripted(monkeypatch, lambda i, search: search.spec.held)
    first = dispatch(port, SearchRecord(tmp_path))
    assert first.stop_rule == loop.STOP_COLLAPSE
    count = sum(r["origin"] in SEARCH_ORIGINS for r in port.rows)
    assert count == 7
    solves, ledger_bytes = port.solves, (tmp_path / "evaluations.jsonl").read_bytes()
    exact = replace(SETTINGS, solve_budget=count)
    exhausted = dispatch(port, SearchRecord(tmp_path), exact)
    events = [e for e in exhausted.events if "proposal_index" in e]
    assert exhausted.stop_rule == loop.STOP_COLLAPSE and len(events) == 28
    assert all(e["served"] for e in events) and port.solves == solves
    assert (tmp_path / "evaluations.jsonl").read_bytes() == ledger_bytes
    scripted(monkeypatch, lambda i, search: {"x": 0.337811})
    missed = dispatch(port, SearchRecord(tmp_path), replace(exact, hv_window=31))
    assert missed.stop_rule == loop.STOP_BUDGET
    assert missed.events[-1]["budget_miss"] == 0 and missed.events[-1]["x"] == {
        "x": 0.337811
    }
    assert (
        port.solves == solves
        and (tmp_path / "evaluations.jsonl").read_bytes() == ledger_bytes
    )


@pytest.mark.parametrize(
    "history", ["foreign", "mixed", "empty", "truncated", "missing_id"]
)
@pytest.mark.parametrize("window", [1, 2])
def test_stopped_search_cannot_be_attributed_to_empty_foreign_or_ambiguous_base(
    experiment, monkeypatch, tmp_path, history, window
):
    port = StandInEvaluator(_Problem(), solve_budget=80, base_case_id="A")
    settings = replace(SETTINGS, hv_window=1, hv_plateau_pct=1e8)
    scripted(monkeypatch, lambda i, _: {"x": 0.314159})
    assert (
        dispatch(port, SearchRecord(tmp_path), settings).stop_rule == loop.STOP_PLATEAU
    )
    original = Ledger(tmp_path)
    if history == "mixed":
        original.append(
            {**port.rows[0], "eval_id": original.next_eval_id(), "base_case_id": "B"}
        )
    elif history == "empty":
        original.path.write_bytes(b"")
    elif history == "truncated":
        with original.path.open("ab") as stream:
            stream.write(b"{")
    elif history == "missing_id":
        original.path.write_text(
            "".join(
                json.dumps({**r, "eval_id": r["eval_id"] + 1}) + "\n"
                for r in original.rows
            ),
            encoding="ascii",
        )
    candidate_base = "B" if history == "foreign" else "A"
    if history == "foreign":
        port = StandInEvaluator(_Problem(), solve_budget=80, base_case_id="B")
    before = bytes_in(tmp_path)
    with pytest.raises(ValueError, match="ledger|producing base|base row"):
        dispatch(
            port,
            SearchRecord(tmp_path),
            replace(settings, hv_window=window),
            evaluate=untouched,
            rows=untouched,
            base_case_id=candidate_base,
        )
    assert bytes_in(tmp_path) == before


@pytest.mark.parametrize("header_survived", [True, False])
def test_pre_e4_interruption_with_a_durable_original_refuses_a_foreign_base(
    experiment, tmp_path, header_survived
):
    first_port = StandInEvaluator(_Problem(), solve_budget=80, base_case_id="A")

    def interrupted(req):
        if req.origin == "screening":
            raise RuntimeError("power lost before the first screening row")
        return first_port.evaluate(req)

    with pytest.raises(RuntimeError, match="power lost"):
        dispatch(first_port, SearchRecord(tmp_path), evaluate=interrupted)
    assert SearchRecord(tmp_path).get("stop_rule") is None
    assert [row["origin"] for row in Ledger(tmp_path).rows] == ["base"]
    if not header_survived:
        (tmp_path / "search.json").unlink()
    before = bytes_in(tmp_path)
    other = StandInEvaluator(_Problem(), solve_budget=80, base_case_id="B")
    with pytest.raises(ValueError, match="producing base"):
        dispatch(other, SearchRecord(tmp_path), evaluate=untouched, rows=untouched)
    assert bytes_in(tmp_path) == before


@pytest.mark.parametrize(
    "canonical,seed,accepted",
    [(False, 37, False), (False, 0, False), (True, 37, False), (True, 0, True)],
)
def test_lost_search_header_needs_an_independent_original_identity_anchor(
    experiment, tmp_path, monkeypatch, canonical, seed, accepted
):
    port = StandInEvaluator(_Problem(), solve_budget=80, base_case_id="same-base")
    authentic = settings_for(port, SETTINGS)["search_id"]
    folder = tmp_path / "search" / authentic if canonical else tmp_path / "analysis"
    folder.mkdir(parents=True)

    def interrupted(request):
        if request.origin == "screening":
            raise RuntimeError("power lost with only the original base row")
        return port.evaluate(request)

    with pytest.raises(RuntimeError, match="power lost"):
        dispatch(port, SearchRecord(folder), evaluate=interrupted)
    (folder / "search.json").unlink()
    assert [r["origin"] for r in Ledger(folder).rows] == ["base"]
    before = bytes_in(folder)
    configured = replace(SETTINGS, seed=seed, hv_window=1, hv_plateau_pct=1e8)
    if seed != SETTINGS.seed:
        assert settings_for(port, configured)["search_id"] != authentic
    if not accepted:
        with pytest.raises(
            ConfigError,
            match="original A11b search identity|differs from the calculated",
        ):
            dispatch(
                port,
                SearchRecord(folder),
                configured,
                evaluate=untouched,
                rows=untouched,
            )
        assert bytes_in(folder) == before
        return
    scripted(monkeypatch, lambda i, _: {"x": 0.39476 + i * 0.0001})
    served = []

    def track(request):
        result = port.evaluate(request)
        served.append((request.origin, result.served))
        return result

    result = dispatch(port, SearchRecord(folder), configured, evaluate=track)
    assert result.stop_rule == loop.STOP_PLATEAU and served[0] == ("base", True)
    assert (
        (folder / "evaluations.jsonl")
        .read_bytes()
        .startswith(before["evaluations.jsonl"])
    )
    expected = settings_for(port, configured)["search_identity"]
    record = SearchRecord(folder)
    assert record.get("search_id") == authentic == expected.search_id
    assert {key: record.get(key) for key in expected.as_dict()} == expected.as_dict()


def test_noncanonical_interruption_can_bind_to_all_four_surviving_original_components(
    experiment, tmp_path, monkeypatch
):
    port = StandInEvaluator(_Problem(), solve_budget=1)
    short = replace(SETTINGS, solve_budget=1)
    record = SearchRecord(tmp_path)
    assert dispatch(port, record, short).stop_rule == loop.STOP_BUDGET
    original = {k: v for k, v in record.data.items() if k != "search_id"}
    original["stop_rule"] = None
    (tmp_path / "search.json").write_text(json.dumps(original), encoding="ascii")
    frozen = settings_for(port, short)["search_identity"]
    assert {k: original[k] for k in frozen.as_dict()} == frozen.as_dict()
    scripted(monkeypatch, lambda i, _: {"x": 0.32947})
    resumed = replace(SETTINGS, hv_window=1, hv_plateau_pct=1e8)
    assert (
        dispatch(port, SearchRecord(tmp_path), resumed).stop_rule == loop.STOP_PLATEAU
    )
    assert SearchRecord(tmp_path).get("search_id") == frozen.search_id


@pytest.mark.parametrize("saved_stop", [True, False])
def test_preboundary_morris_damage_preserves_every_file_before_changed_budget(
    experiment, tmp_path, monkeypatch, saved_stop
):
    port = StandInEvaluator(_Problem(), solve_budget=5)
    short = replace(SETTINGS, solve_budget=5)
    record = SearchRecord(tmp_path)
    assert dispatch(port, record, short).stop_rule == loop.STOP_BUDGET
    assert record.get("e4") and record.get("reference_point") is None
    assert sum(r["origin"] in SEARCH_ORIGINS for r in port.rows) == 5
    assert set(bytes_in(tmp_path)) == {
        "search.json",
        "optimizer_config.json",
        "screening.json",
        "evaluations.jsonl",
    }
    if not saved_stop:
        record.set("stop_rule", None)
    path = tmp_path / "screening.json"
    correct = path.read_bytes()
    measured = json.loads(correct)
    measured["variables"]["x"]["effects_survived_by_metric"][IDS[0]] += 1
    path.write_text(json.dumps(measured), encoding="ascii")
    before = bytes_in(tmp_path)
    if saved_stop:
        # An unchanged quiet budget certifies its paid count; it does not claim
        # a fresh comparison of each optional Morris diagnostic.
        assert not dispatch(
            port, SearchRecord(tmp_path), short, evaluate=untouched, rows=untouched
        ).entered
    longer = replace(SETTINGS, hv_window=1, hv_plateau_pct=1e8)
    with pytest.raises(ConfigError, match="stored Morris report"):
        dispatch(
            port, SearchRecord(tmp_path), longer, evaluate=untouched, rows=untouched
        )
    assert bytes_in(tmp_path) == before
    path.write_bytes(correct)
    prefix = tuple(port.rows)
    scripted(monkeypatch, lambda i, _: {"x": 0.38257 + i * 0.0001})
    calls = []

    def track(request):
        result = port.evaluate(request)
        calls.append((request.origin, result.served))
        return result

    result = dispatch(port, SearchRecord(tmp_path), longer, evaluate=track)
    assert (
        result.stop_rule == loop.STOP_PLATEAU
        and tuple(port.rows[: len(prefix)]) == prefix
    )
    assert calls[0] == ("base", True)
    first_new = next(origin for origin, served in calls if not served)
    assert first_new == "init" and all(
        served for origin, served in calls if origin in ("base", "screening")
    )


def test_verified_a11b_inputs_persist_and_stop_only_reentry_changes_only_the_full_digest(
    experiment, monkeypatch, tmp_path
):
    port = StandInEvaluator(_Problem(), solve_budget=80)
    scripted(monkeypatch, lambda i, _: {"x": 0.3845 + 0.0001 * i})
    settings = replace(SETTINGS, hv_window=1, hv_plateau_pct=1e8)
    promised = settings_for(port, settings)
    record = SearchRecord(tmp_path)
    assert dispatch(port, record, settings).stop_rule == loop.STOP_PLATEAU
    identity = promised["search_identity"]
    assert {key: record.get(key) for key in identity.as_dict()} == identity.as_dict()
    assert record.get("search_id") == identity.search_id == promised["search_id"]
    larger = replace(settings, hv_window=2)
    next_inputs = settings_for(port, larger)
    assert next_inputs["search_identity"].as_dict() == identity.as_dict()
    assert next_inputs["settings_sha256"] != promised["settings_sha256"]
    assert dispatch(port, SearchRecord(tmp_path), larger).entered
    assert (
        json.loads((tmp_path / "optimizer_config.json").read_text())["settings_sha256"]
        == next_inputs["settings_sha256"]
    )


@pytest.mark.parametrize(
    "which", ["aggregate", "typed", "stored", "partial", "mapping", "unbound"]
)
def test_mismatched_or_unsupported_identity_cannot_dispatch_or_mutate(
    experiment, monkeypatch, tmp_path, which
):
    from sketch2sim.optim.evaluator import search_identity

    port = StandInEvaluator(_Problem(), solve_budget=80)
    settings = replace(SETTINGS, hv_window=1, hv_plateau_pct=1e8)
    scripted(monkeypatch, lambda i, _: {"x": 0.294151})
    record = SearchRecord(tmp_path)
    if which in ("stored", "partial"):
        assert dispatch(port, record, settings).stop_rule == loop.STOP_PLATEAU
        if which == "stored":
            record.set("variables_sha256", "1" * 64)
        else:
            data = {
                k: v for k, v in record.data.items() if k != "evaluation_code_version"
            }
            (tmp_path / "search.json").write_text(json.dumps(data), encoding="ascii")
    args = settings_for(port, settings)
    parts = args["search_identity"]
    data, frozen = analytical_sources(port, settings)
    other = search_identity("a" * 64, data, frozen)
    before = bytes_in(tmp_path)
    with pytest.raises(ConfigError, match="identity|search_id|A11b"):
        if which == "unbound":
            args.pop("search_identity")
            loop.run_search(
                untouched, untouched, **{**args, "record": SearchRecord(tmp_path)}
            )
        else:
            changed = {}
            if which == "aggregate":
                changed["search_id"] = other.search_id
            elif which == "typed":
                changed.update(search_identity=other, search_id=other.search_id)
            elif which == "mapping":
                changed["search_identity"] = parts.as_dict()
            dispatch(
                port,
                SearchRecord(tmp_path),
                settings,
                evaluate=untouched,
                rows=untouched,
                **changed,
            )
    assert bytes_in(tmp_path) == before


def test_legacy_bare_id_cannot_backfill_without_authenticated_originals(
    experiment, monkeypatch, tmp_path
):
    port = StandInEvaluator(_Problem(), solve_budget=80)
    settings = replace(SETTINGS, hv_window=1, hv_plateau_pct=1e8)
    scripted(monkeypatch, lambda i, _: {"x": 0.249104})
    record = SearchRecord(tmp_path)
    assert dispatch(port, record, settings).stop_rule == loop.STOP_PLATEAU
    args = settings_for(port, settings)
    original = args.pop("search_identity")
    path = tmp_path / "search.json"
    bare = {k: v for k, v in record.data.items() if k not in original.as_dict()}
    path.write_text(json.dumps(bare, indent=4), encoding="ascii")
    before = bytes_in(tmp_path)
    args["record"] = SearchRecord(tmp_path)
    with pytest.raises(ConfigError, match="authenticated A11b"):
        loop.run_search(untouched, untouched, **args)
    assert bytes_in(tmp_path) == before
    quiet = loop.run_search(untouched, untouched, search_identity=original, **args)
    assert not quiet.entered and bytes_in(tmp_path) == before


@pytest.mark.parametrize(
    "damage", ["missing_limits", "wrong_budget", "missing_id", "seed"]
)
def test_interrupted_pre_e4_requires_original_identifying_evidence(
    experiment, tmp_path, damage
):
    port = StandInEvaluator(_Problem(), solve_budget=1)
    settings = replace(SETTINGS, solve_budget=1)
    assert (
        dispatch(port, SearchRecord(tmp_path), settings).stop_rule == loop.STOP_BUDGET
    )
    path = tmp_path / "search.json"
    data = json.loads(path.read_text())
    if damage == "missing_limits":
        del data["stop_limits"]
    elif damage == "wrong_budget":
        data["stop_limits"]["solve_budget"] = 9
    elif damage == "missing_id":
        del data["search_id"]
    else:
        data["seed"] = True
    path.write_text(json.dumps(data), encoding="ascii")
    before = bytes_in(tmp_path)
    with pytest.raises(ValueError):
        dispatch(
            port, SearchRecord(tmp_path), settings, evaluate=untouched, rows=untouched
        )
    assert bytes_in(tmp_path) == before


@pytest.mark.parametrize(
    "point_n,frame_n,frame_rule", [(11, 9, "converged"), (11, 10, "feasible")]
)
def test_impossible_rule_counts_do_not_reach_ports_or_overwrite_evidence(
    experiment, monkeypatch, tmp_path, point_n, frame_n, frame_rule
):
    port = StandInEvaluator(_Problem(), solve_budget=80)
    settings = replace(SETTINGS, hv_window=1, hv_plateau_pct=1e8)
    scripted(monkeypatch, lambda i, _: {"x": 0.314151})
    record = SearchRecord(tmp_path)
    assert dispatch(port, record, settings).stop_rule == loop.STOP_PLATEAU
    record.update(
        {
            "reference_point": {
                **record.get("reference_point"),
                "rule": "converged",
                "n_rows": point_n,
            },
            "frame": {**record.get("frame"), "rule": frame_rule, "n_rows": frame_n},
        }
    )
    before = bytes_in(tmp_path)
    with pytest.raises(ConfigError, match="inconsistent"):
        dispatch(
            port, SearchRecord(tmp_path), settings, evaluate=untouched, rows=untouched
        )
    assert bytes_in(tmp_path) == before


def test_stored_budget_stop_after_e4_requires_enough_durable_search_rows(
    experiment, monkeypatch, tmp_path
):
    port = StandInEvaluator(_Problem(), solve_budget=80)
    settings = replace(SETTINGS, hv_window=1, hv_plateau_pct=1e8)
    scripted(monkeypatch, lambda i, _: {"x": 0.29131 + 0.001 * i})
    record = SearchRecord(tmp_path)
    assert dispatch(port, record, settings).stop_rule == loop.STOP_PLATEAU
    assert sum(r["origin"] in SEARCH_ORIGINS for r in port.rows) < settings.solve_budget
    record.set("stop_rule", loop.STOP_BUDGET)
    before = bytes_in(tmp_path)
    with pytest.raises(ConfigError, match="corroborate the original budget stop"):
        dispatch(
            port, SearchRecord(tmp_path), settings, evaluate=untouched, rows=untouched
        )
    assert bytes_in(tmp_path) == before


def test_report_names_unsupported_fourth_cap_stops_for_review_and_skips_fifth(
    experiment, monkeypatch, tmp_path
):
    problem = _Problem(values=lambda x: (-0.5 + 4 * x[0], 2 - x[0], 4 - x[0]))
    port = StandInEvaluator(problem, solve_budget=80)
    monkeypatch.setattr(loop._FourPhaseSearch, "_proposal", untouched)
    result = dispatch(
        port,
        SearchRecord(tmp_path),
        replace(SETTINGS, cap_fraction_capex=0.1, backbone_evals_per_run=2),
    )
    runs = result.backbone.runs
    assert len(runs) == 4 and runs[3].reason == "unsupported_nonpositive_cap"
    unsupported = runs[3].caps[IDS[0]]
    assert unsupported < 0
    assert result.events[-1]["blocking_runs"] == [
        {
            "subproblem": 4,
            "name": runs[3].name,
            "reason": runs[3].reason,
            "unsupported_caps": {IDS[0]: unsupported},
            "awaiting_review": "Haochen",
        }
    ]
    event = next(e for e in result.events if e.get("backbone_run") == 4)
    assert event["objective_calls"] == event["new_rows"] == event["served_calls"] == 0
    assert event["unsupported_caps"] == {IDS[0]: unsupported}
    assert result.stop_rule is None and result.densify_frame is None


def test_early_final_radius_continues_through_fifth_and_spends_remaining_global_rows_in_densify(
    experiment, monkeypatch, tmp_path
):
    port = StandInEvaluator(_Problem(), solve_budget=20)
    settings = replace(
        SETTINGS, solve_budget=20, backbone_evals_per_run=30, hv_window=50
    )
    solver_calls = 0

    def native_exit(fun, x0, *, constraints, callback, options, **kwargs):
        nonlocal solver_calls
        solver_calls += 1
        assert options["maxfev"] == 30
        # A guarded one-call native exit. Run four moves to a point above the cap.
        x = np.array([0.9973]) if solver_calls == 4 else x0
        fun(x)
        maxcv = max(0.0, -min(constraints[0].fun(x))) if constraints else 0.0
        callback(x)
        return SimpleNamespace(
            status=0, success=maxcv == 0, message="final radius", x=x, maxcv=maxcv
        )

    _install_scripted_solver(monkeypatch, native_exit)
    proposals = scripted(monkeypatch, lambda i, _: {"x": 0.3717 + 0.0001 * i})
    result = dispatch(port, SearchRecord(tmp_path), settings)
    assert (
        result.stop_rule == loop.STOP_BUDGET
        and result.backbone.completed
        and solver_calls == 5
    )
    event = next(e for e in result.events if e.get("backbone_run") == 4)
    assert event["reason"] == "native_radius_exit_without_feasible_point"
    assert (event["objective_calls"], event["remaining_calls"]) == (1, 29)
    assert event["solver_status"] == 0 and event["solver_success"] is False
    assert (
        event["cap_outcome"]
        == "no cap-feasible point found, not proof that the caps cannot be met"
    )
    assert event["solver_maxcv"] == event["least_violating_maxcv"] > 0
    assert (
        event["least_violating_eval_id"]
        == event["solver_eval_id"]
        == event["first_eval_id"]
    )
    saved = Ledger(tmp_path).rows
    assert event["selected_start_x"] == saved[event["selected_start_eval_id"] - 1]["x"]
    assert (
        event["first_x"]
        == saved[event["first_eval_id"] - 1]["x"]
        != event["selected_start_x"]
    )
    assert sum(row["origin"] in SEARCH_ORIGINS for row in saved) == 20
    assert len(proposals) == sum(row["origin"] == "densify" for row in saved) + 1


def test_global_budget_during_backbone_preserves_partial_without_phase3(
    experiment, monkeypatch, tmp_path
):
    port = StandInEvaluator(_Problem(), solve_budget=80)
    monkeypatch.setattr(loop._FourPhaseSearch, "_proposal", untouched)
    cutoff = replace(SETTINGS, solve_budget=7, backbone_evals_per_run=3)
    result = dispatch(port, SearchRecord(tmp_path), cutoff)
    assert result.stop_rule == loop.STOP_BUDGET and result.reference is not None
    assert (
        result.backbone
        and not result.backbone.completed
        and result.densify_frame is None
    )
    assert result.backbone.runs[-1].reason == "solve_budget"
    report = next(e for e in result.events if e.get("reason") == "solve_budget")
    assert report["solver_status"] is None and report["remaining_calls"] >= 0
    assert sum(r["origin"] in SEARCH_ORIGINS for r in port.rows) == cutoff.solve_budget


def test_missing_fixed_completion_constraint_cannot_win_or_advance_plateau(
    experiment, monkeypatch, tmp_path
):
    # Only the first densification point silently omits the required outlet in BOTH maps.
    # Its seductive objective triple would otherwise be a strict HV improvement.
    outlet = "outlet__Benzene"
    bad = 0.31151
    problem = _Problem(
        values=lambda x: (
            (0.1, 0.1, 0.1)
            if x[0] == bad
            else (2 + x[0], 1 + (x[0] - 0.5) ** 2, 3 - x[0])
        ),
        slacks=lambda x: {} if x[0] == bad else {outlet: 1.0},
    )
    port = StandInEvaluator(problem, solve_budget=80)
    port.spec = replace(port.spec, required_slacks=(outlet,))
    scripted(monkeypatch, lambda i, _: {"x": bad if i == 0 else 0.315 + i * 0.0001})
    result = dispatch(
        port, SearchRecord(tmp_path), replace(SETTINGS, hv_window=1, hv_plateau_pct=1e8)
    )
    events = [e for e in result.events if "proposal_index" in e]
    assert result.stop_rule == loop.STOP_PLATEAU and len(events) == 2
    assert not events[0]["success"] and events[1]["centre"] != events[0]["eval_id"]


def test_observed_converged_row_missing_any_one_physical_output_stays_in_ledger(
    experiment, monkeypatch, tmp_path
):
    port = StandInEvaluator(_Problem(), solve_budget=80)
    scripted(monkeypatch, lambda i, _: {"x": 0.31243})

    def missing_on_densify(request):
        result = port.evaluate(request)
        if request.origin == "densify":
            port.rows[-1]["metrics"].pop(IDS[2])
            return replace(result, row=port.rows[-1].copy())
        return result

    with pytest.raises(loop.ObjectiveMissing, match="co2e_kg_t"):
        dispatch(port, SearchRecord(tmp_path), evaluate=missing_on_densify)
    assert (
        port.rows[-1]["origin"] == "densify"
        and port.rows[-1]["metrics"].get(IDS[2]) is None
    )
    assert SearchRecord(tmp_path).get("stop_rule") is None
    before = bytes_in(tmp_path)
    with pytest.raises(loop.ObjectiveMissing, match="co2e_kg_t"):
        dispatch(
            port,
            SearchRecord(tmp_path),
            replace(SETTINGS, hv_window=6),
            evaluate=untouched,
            rows=untouched,
        )
    assert bytes_in(tmp_path) == before


def test_real_e1_and_fake_case_use_normal_request_and_write_only_e1_ledger(
    experiment, monkeypatch, tmp_path
):
    from sketch2sim.optim.evaluator import search_id, search_identity
    from sketch2sim.optim.variables import parse_variables

    from .test_evaluator import StubEngine, build, cs4_json

    class FixtureMetrics(StubEngine):
        def __call__(self, **kwargs):
            out = super().__call__(**kwargs)
            out["metrics"]["co2e_kg_t"] = 3.0
            return out

    data = cs4_json()
    configured = replace(SETTINGS, hv_window=1, hv_plateau_pct=1e8)
    frozen = resolved_for(configured)
    backend, evaluator = build(
        tmp_path, data=data, settings_data=frozen, metrics_engine=FixtureMetrics()
    )
    with evaluator:
        scripted(
            monkeypatch,
            lambda i, search: search.space.x_from_unit(
                [0.53123 + 0.0001 * i] * len(search.space.kept)
            ),
        )
        spec = SearchSpec.from_variables(parse_variables(data))
        record = SearchRecord(evaluator.ledger.path.parent)
        args = dict(
            base_case_id=evaluator.base_case_id,
            spec=spec,
            settings=configured,
            record=record,
            search_id=search_id(evaluator.manifest_sha256, data, frozen),
            settings_sha256=evaluator.settings_sha256,
        )
        other = search_identity("a" * 64, data, frozen)
        for conflict in (
            {"search_identity": other, "search_id": other.search_id},
            {"settings_sha256": "0" * 64},
            {"record": SearchRecord(tmp_path)},
        ):
            with pytest.raises(ConfigError, match="disagree|different"):
                loop.run_search(evaluator.evaluate, untouched, **{**args, **conflict})
            assert not evaluator.ledger.rows and not record.data
        result = loop.run_search(
            evaluator.evaluate, lambda: evaluator.ledger.rows, **args
        )
        assert result.backbone.completed and result.stop_rule in (
            loop.STOP_BUDGET,
            loop.STOP_PLATEAU,
        )
        saved = [
            json.loads(line) for line in evaluator.ledger.path.read_text().splitlines()
        ]
        assert saved == evaluator.ledger.rows and backend.calls
        assert {"base", "screening", "init", "densify", "eps_pair"} <= {
            row["origin"] for row in saved
        }
        assert all(row["base_case_id"] == evaluator.base_case_id for row in saved)
        evaluator.close()
        before = bytes_in(record.folder)
        quiet = loop.run_search(
            untouched,
            untouched,
            base_case_id=evaluator.base_case_id,
            spec=spec,
            settings=configured,
            record=SearchRecord(record.folder),
            search_id=search_id(evaluator.manifest_sha256, data, frozen),
            settings_sha256=evaluator.settings_sha256,
            search_identity=evaluator.search_identity,
        )
        assert (
            not quiet.entered
            and quiet.stop_rule == result.stop_rule
            and bytes_in(record.folder) == before
        )


def test_true_qlognehvi_proposes_at_least_three_times_through_normal_entry(
    experiment, tmp_path, monkeypatch
):
    monkeypatch.setenv("TORCH_EXTENSIONS_DIR", str(tmp_path / "extensions"))
    torch = pytest.importorskip("torch")
    pytest.importorskip("botorch")
    original_threads = torch.get_num_threads()
    torch.set_num_threads(1)
    try:
        # The analytical problem supplies all three physical objective slots as fixtures.
        port = StandInEvaluator(_Problem(crash=lambda x: x[0] < 0.03), solve_budget=80)
        settings = replace(SETTINGS, hv_window=3, hv_plateau_pct=1e8)
        result = dispatch(port, SearchRecord(None), settings)
    finally:
        torch.set_num_threads(original_threads)
    proposals = [event for event in result.events if "proposal_index" in event]
    assert result.backbone.completed and result.stop_rule == loop.STOP_PLATEAU
    assert len(proposals) >= 3 and sum(not event["served"] for event in proposals) >= 3
    assert all(
        event["classifier_only_reason"] is None and event["baseline_eval_ids"]
        for event in proposals
    )
    assert [event["seed"] for event in proposals] == [
        stream_seed(settings.seed, "densify", i) for i in range(len(proposals))
    ]
    assert all(e["acq_s"] > 0 for e in proposals)
    print(
        "qLogNEHVI", [(e["seed"], round(e["acq_s"], 3), e["served"]) for e in proposals]
    )
