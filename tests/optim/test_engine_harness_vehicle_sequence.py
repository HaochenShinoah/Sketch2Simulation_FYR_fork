"""Temporary analytical checks for the separate four-phase VehicleSafety command."""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import replace
from types import SimpleNamespace

import pytest

from sketch2sim.optim.engine import backbone, loop
from sketch2sim.optim.engine.harness import __main__ as cli
from sketch2sim.optim.engine.harness import vehicle_sequence as sequence
from sketch2sim.optim.engine.harness.provenance import validate_provenance
from sketch2sim.optim.engine.harness.results import BenchmarkRun, compare_multiobjective
from sketch2sim.optim.engine.harness.runner import harness_settings
from sketch2sim.optim.engine.rows import search_rows
from sketch2sim.optim.evaluator import Request, search_identity
from sketch2sim.optim.settings import settings_sha256
from sketch2sim.optim.settings.loader import canonical_json


@pytest.fixture
def native_methods():
    import scipy.optimize

    return loop._FourPhaseSearch._proposal, scipy.optimize.minimize


@pytest.fixture
def tiny(monkeypatch, native_methods):
    """Keep the real 400 ceiling and phase controls. Use a short design and a two-call solver."""
    import scipy.optimize

    monkeypatch.setattr(
        sequence,
        "harness_settings",
        lambda d, budget, seed: replace(
            harness_settings(d, budget, seed), morris_r=2, sobol_factor=1
        ),
    )

    def radius_exit(fun, start, *, constraints, callback, **kwargs):
        assert kwargs["method"] == "COBYQA" and kwargs["options"]["maxfev"] in (
            11,
            25,
            50,
        )
        fun(start)
        slacks = constraints[0].fun(start) if constraints else []
        callback(start)
        trial = start + 1e-5 * (0.5 - start)
        fun(trial)
        if constraints:
            constraints[0].fun(trial)
        callback(trial)
        return SimpleNamespace(
            status=0,
            success=True,
            message="fixture final radius",
            maxcv=max(0.0, -min(slacks, default=0)),
            x=start,
        )

    monkeypatch.setattr(scipy.optimize, "minimize", radius_exit)
    monkeypatch.setattr(
        backbone, "_authenticated_native", lambda solver, _: solver is radius_exit
    )
    calls = []

    def small_proposals(search, current, centre, region, frame, required, seed):
        # One fresh point inside the failure mask, then only cache hits until a genuine collapse.
        calls.append(seed)
        return (
            {key: 2.0 for key in search.spec.held}
            if len(calls) == 1
            else dict(centre["x"])
        ), {}

    monkeypatch.setattr(loop._FourPhaseSearch, "_proposal", small_proposals)
    return calls


def test_four_phase_entry_preserves_source_resource_counts_and_native_measures(
    tmp_path, tiny
):
    folder = tmp_path / "slot"
    rows, summary, record = sequence.run_vehicle_sequence(
        seed=4, calls_per_subproblem=11, out=folder
    )
    ev = validate_provenance(record, rows=rows)
    execution = json.loads((folder / "execution.json").read_bytes())
    assert execution["worker_pid"] == record["worker_pid"] == os.getpid()
    assert execution["source_run_id"] == ev["source_run_id"]
    assert execution["input_sha256"] == ev["input_sha256"]
    assert execution["problem_sha256"] == ev["problem_sha256"]
    assert execution["phase_range"] == ev["settings"]["phase_range"] == [0, 3]
    assert (execution["seed"], execution["calls_per_subproblem"]) == (4, 11)
    assert (ev["arm"], ev["seed"]) == ("vehicle_sequence_11", 4)
    assert (
        ev["settings"]["optimizer"]["solve_budget"]
        == ev["settings"]["solve_budget"]
        == 400
    )
    assert all(row["run_id"] == ev["source_run_id"] for row in rows)
    assert [c["id"] for c in record["variables"]["variables"]] == [
        "x1",
        "x2",
        "x3",
        "x4",
        "x5",
    ]
    native, roles = zip(*record["binding"]["roles"], strict=True)
    assert native == ("f1", "f2", "f3")
    catalogue = record["variables"]
    assert [objective["id"] for objective in catalogue["objectives"]] == list(roles)
    assert all(c["opposed_by"] == list(roles) for c in catalogue["variables"])
    data = {**ev["settings"], "sha256": settings_sha256(ev["settings"])}
    identity = search_identity(ev["problem_sha256"], record["variables"], data)
    assert record["search"]["search_id"] == identity.search_id
    assert record["optimizer_config"]["settings_sha256"] == data["sha256"]
    assert summary["phase_2_completed"] and summary["complete_four_phase_sequence"]
    assert summary["last_phase"] == 3 and summary["stop_rule"] == loop.STOP_COLLAPSE
    assert summary["exact_400_endpoint"] is None and summary["paid"] < 400
    assert len(summary["runs"]) == 5 and all(
        r["allowance"] == 11 for r in summary["runs"]
    )
    assert ev["problem"]["objectives"] and set(summary["phase_1_reference"]) == {
        "f1",
        "f2",
        "f3",
    }
    assert {"base", "screening", "init", "backbone", "densify"} == set(
        summary["search_rows_by_origin"]
    )
    assert all(tuple(r["metrics"]) == ("f1", "f2", "f3") for r in rows if r["metrics"])
    trajectory = summary["trajectory"]
    assert [t["paid"] for t in trajectory] == list(range(1, summary["paid"] + 1))
    assert [t["eval_id"] for t in trajectory] == [
        r["eval_id"] for r in rows if r["origin"] in summary["search_rows_by_origin"]
    ]
    assert len(rows) == summary["paid"] + summary["checks"] and summary["checks"] > 0
    assert trajectory[-1]["eval_id"] in summary["failed_paid_eval_ids"]
    assert trajectory[-1]["published_hv"] == trajectory[-2]["published_hv"]
    assert summary["acquisition"][0]["disposition"] == "paid"
    assert [a["disposition"] for a in summary["acquisition"][1:]] == ["served"] * (
        len(tiny) - 1
    )
    assert summary["served_by_origin"]["densify"] == len(tiny) - 1
    for index, sample in enumerate(summary["acquisition"]):
        assert sample["proposal_index"] == index and sample["acq_s"] >= 0
        assert sample["paid_before"] == summary["paid"] - (index == 0)
    report = compare_multiobjective(
        [BenchmarkRun(record, rows, summary["prefix_complete"])],
        expected={(ev["arm"], 4): ev["input_sha256"]},
        budget=400,
    )
    assert report["common_paid_evaluations"] == summary["paid"]
    assert report["runs"][0]["published_hv"] == pytest.approx(
        [t["published_hv"] for t in trajectory]
    )
    assert not report["budget_reached_by_all"]
    originals = {p.name: p.read_bytes() for p in folder.iterdir()}
    replay_rows, replay_summary, replay = sequence.run_vehicle_sequence(
        seed=4, calls_per_subproblem=11, out=folder
    )
    assert replay_rows == rows and replay_summary["stop_rule"] == summary["stop_rule"]
    assert replay["record_sha256"] == record["record_sha256"]
    assert originals == {p.name: p.read_bytes() for p in folder.iterdir()}
    with pytest.raises(FileExistsError):
        sequence.run_vehicle_sequence(seed=3, calls_per_subproblem=11, out=folder)
    with pytest.raises(FileExistsError):
        sequence.run_vehicle_sequence(seed=4, calls_per_subproblem=25, out=folder)


def test_one_genuine_phase_three_acquisition_in_a_small_analytical_run(
    tmp_path, tiny, native_methods, monkeypatch
):
    monkeypatch.setenv("TORCH_EXTENSIONS_DIR", str(tmp_path / "extensions"))
    monkeypatch.setenv("MPLCONFIGDIR", str(tmp_path / "matplotlib"))
    import scipy.optimize
    import torch

    native_proposal, native_minimize = native_methods
    observed = []

    def first_native(search, rows, centre, region, frame, required, seed):
        if observed:
            return dict(centre["x"]), {}
        with monkeypatch.context() as native:
            native.setattr(scipy.optimize, "minimize", native_minimize)
            candidate, evidence = native_proposal(
                search, rows, centre, region, frame, required, seed
            )
        observed.append((candidate, evidence))
        return candidate, evidence

    monkeypatch.setattr(loop._FourPhaseSearch, "_proposal", first_native)
    threads = torch.get_num_threads()
    try:
        torch.set_num_threads(1)
        rows, summary, record = sequence.run_vehicle_sequence(
            seed=4, calls_per_subproblem=11, out=tmp_path / "slot"
        )
    finally:
        torch.set_num_threads(threads)
    assert len(observed) == 1
    assert (
        summary["complete_four_phase_sequence"]
        and summary["exact_400_endpoint"] is None
    )
    event = next(e for e in record["events"] if e.get("proposal_index") == 0)
    point, evidence = observed[0]
    by_id = {row["eval_id"]: row for row in rows}
    assert by_id[event["eval_id"]]["x"] == point
    assert {by_id[i]["origin"] for i in evidence["baseline_eval_ids"]} >= {
        "screening",
        "init",
    }
    assert summary["acquisition"][0]["eval_id"] == event["eval_id"]
    assert summary["acquisition"][0]["acq_s"] == event["acq_s"] > 0
    assert len(point) == 5


def test_failed_callback_and_charged_partial_sequence_are_not_replayed(
    tmp_path, tiny, monkeypatch
):
    folder = tmp_path / "partial"

    def unresolved(evaluate, rows, *, base_case_id, space, settings, returned_rows):
        # A controlled ambiguity after two genuinely observed nearby callbacks.
        first = evaluate(
            Request(x={k: 1.10 for k in space.spec.held}, origin="backbone")
        ).row
        second = evaluate(
            Request(x={k: 1.1001 for k in space.spec.held}, origin="backbone")
        ).row
        sub = backbone.BackboneRun(
            "fixture",
            {},
            settings.backbone_evals_per_run,
            (0.3, 0.01),
            (0.3, 0.01),
            objective_calls=2,
            new_rows=2,
            reason="unresolved_numerical_identity",
            numerical_identity=backbone.NumericalIdentity(
                "callback",
                (0.050025,) * len(space.kept),
                (first["eval_id"], second["eval_id"]),
                "two charged observations have equal standing",
            ),
        )
        return backbone.BackboneResult(runs=[sub], archive=tuple(rows()))

    monkeypatch.setattr(backbone, "run_backbone", unresolved)
    rows, summary, record = sequence.run_vehicle_sequence(
        seed=0, calls_per_subproblem=25, out=folder
    )
    assert record["provenance"]["status"] == "incomplete"
    assert (
        summary["stop_rule"] is None
        and summary["reason"] == "unresolved_numerical_identity"
    )
    assert summary["last_phase"] == 2 and not summary["complete_four_phase_sequence"]
    assert not tiny and not summary["acquisition"]
    assert (
        summary["paid"] == len(summary["trajectory"]) < 400
        and summary["exact_400_endpoint"] is None
    )
    assert tuple(summary["runs"][0]["identity_failure"]["candidate_eval_ids"]) == tuple(
        row["eval_id"] for row in rows[-2:]
    )
    paid = search_rows(rows, sequence.VehicleSafetyRoles().problem.name)
    assert [entry["eval_id"] for entry in summary["trajectory"]] == [
        row["eval_id"] for row in paid
    ]
    assert all(
        tuple(row["metrics"]) == ("f1", "f2", "f3") for row in paid if row["metrics"]
    )
    assert (folder / "summary.json").read_bytes() == canonical_json(summary) + b"\n"
    for filename, digest in record["artifact_sha256"].items():
        assert hashlib.sha256((folder / filename).read_bytes()).hexdigest() == digest
    sealed = {k: v for k, v in record.items() if k != "record_sha256"}
    assert hashlib.sha256(canonical_json(sealed)).hexdigest() == record["record_sha256"]

    evidence = record["provenance"]
    report = compare_multiobjective(
        [BenchmarkRun(record, rows, summary["prefix_complete"])],
        expected={(evidence["arm"], evidence["seed"]): evidence["input_sha256"]},
        budget=400,
    )
    (slot,) = report["runs"]
    assert slot["status"] == "incomplete" and slot["unverified_retained_rows"] == len(
        rows
    )
    assert slot["paid_eval_ids"] == [] and slot["published_hv"] is None
    assert report["common_paid_evaluations"] == 0
    saved = {p.name: p.read_bytes() for p in folder.iterdir()}
    with pytest.raises(FileExistsError):
        sequence.run_vehicle_sequence(seed=0, calls_per_subproblem=25, out=folder)
    assert saved == {p.name: p.read_bytes() for p in folder.iterdir()}


@pytest.mark.parametrize("stop_rule", [loop.STOP_PLATEAU, loop.STOP_COLLAPSE])
def test_phase_three_stop_after_incomplete_backbone_cannot_publish_a_completed_arm(
    tmp_path, tiny, monkeypatch, stop_rule
):
    original_search = loop.run_search

    def incomplete(evaluate, rows, *, space, **kwargs):
        evaluate(Request(x={k: 1.125 for k in space.spec.held}, origin="backbone"))
        return backbone.BackboneResult(archive=tuple(rows()))

    def inconsistent(*args, **kwargs):
        result = original_search(*args, **kwargs)
        assert result.stop_rule is None and not result.backbone.completed
        return replace(result, stop_rule=stop_rule)

    monkeypatch.setattr(backbone, "run_backbone", incomplete)
    monkeypatch.setattr(loop, "run_search", inconsistent)
    folder = tmp_path / "slot"
    with pytest.raises(ValueError, match="phase-3 stop requires a completed backbone"):
        sequence.run_vehicle_sequence(seed=0, calls_per_subproblem=11, out=folder)

    record = json.loads((folder / "run.json").read_bytes())
    rows = [
        json.loads(line) for line in (folder / "rows.jsonl").read_bytes().splitlines()
    ]
    assert (
        record["provenance"]["status"] == "incomplete" and "record_sha256" not in record
    )
    assert (
        rows[-1]["origin"] == "backbone"
        and rows[-1]["run_id"] == record["provenance"]["source_run_id"]
    )
    assert not (folder / "summary.json").exists()


def test_interruption_preserves_payer_and_refuses_blind_retry(tmp_path, monkeypatch):
    folder = tmp_path / "interruption"

    def interrupted(evaluate, rows, **kwargs):
        evaluate(Request(x=kwargs["spec"].held, origin="base"))
        raise RuntimeError("interrupted")

    monkeypatch.setattr(loop, "run_search", interrupted)
    with pytest.raises(RuntimeError, match="interrupted"):
        sequence.run_vehicle_sequence(seed=2, calls_per_subproblem=50, out=folder)
    receipt = json.loads((folder / "execution.json").read_bytes())
    row = json.loads((folder / "rows.jsonl").read_bytes())
    evidence = json.loads((folder / "run.json").read_bytes())["provenance"]
    assert evidence["status"] == "incomplete"
    assert row["run_id"] == receipt["source_run_id"] == evidence["source_run_id"]
    assert (
        receipt["worker_pid"],
        receipt["seed"],
        receipt["calls_per_subproblem"],
    ) == (os.getpid(), 2, 50)
    assert (folder / (row["run_id"] + ".rows.partial")).read_bytes() == (
        folder / "rows.jsonl"
    ).read_bytes()
    with pytest.raises(FileExistsError):
        sequence.run_vehicle_sequence(seed=2, calls_per_subproblem=50, out=folder)


def test_foreign_worker_is_refused_before_first_evaluation(tmp_path, monkeypatch):
    real_pid = os.getpid()

    def foreign(evaluate, rows, **kwargs):
        monkeypatch.setattr(
            sequence, "os", SimpleNamespace(getpid=lambda: real_pid + 1)
        )
        evaluate(Request(x=kwargs["spec"].held, origin="base"))

    monkeypatch.setattr(loop, "run_search", foreign)
    with pytest.raises(ValueError, match="another process"):
        sequence.run_vehicle_sequence(seed=0, calls_per_subproblem=11, out=tmp_path)
    assert (
        json.loads((tmp_path / "execution.json").read_bytes())["worker_pid"] == real_pid
    )
    assert not (tmp_path / "rows.jsonl").exists()


@pytest.mark.parametrize(
    "seed,cap", [(True, 11), (-1, 25), (5, 50), (1, 30), (1, 11.0)]
)
def test_sequence_slot_contract_refuses_before_creating_output(tmp_path, seed, cap):
    destination = tmp_path / "unclaimed"
    with pytest.raises(ValueError):
        sequence.run_vehicle_sequence(
            seed=seed, calls_per_subproblem=cap, out=destination
        )
    assert not destination.exists()


def test_exact_endpoint_uses_only_the_actual_400th_observation():
    # Receipt arithmetic only. This fixture pays for no evaluations.
    prefix = [{"paid": i, "eval_id": 2 * i + 1} for i in range(1, 401)]
    assert sequence._budget_endpoint(prefix[:-1], loop.STOP_PLATEAU) == {
        "exact_400_endpoint": None,
        "missing_400_reason": loop.STOP_PLATEAU,
    }
    assert sequence._budget_endpoint(prefix, loop.STOP_BUDGET) == {
        "exact_400_endpoint": prefix[-1],
        "missing_400_reason": None,
    }
    with pytest.raises(ValueError, match="exceeded"):
        sequence._budget_endpoint(prefix + [prefix[-1]], loop.STOP_BUDGET)
    with pytest.raises(ValueError, match="no matching paid row count"):
        sequence._disposition(loop.SearchResult(loop.STOP_BUDGET, True), 399, False)
    assert sequence._disposition(
        loop.SearchResult(loop.STOP_BUDGET, True), 400, False
    ) == (0, loop.STOP_BUDGET)
    with pytest.raises(ValueError, match="unknown production stop rule"):
        sequence._disposition(loop.SearchResult("unknown", True), 400, False)


def test_cli_dispatches_exactly_one_slot(tmp_path, monkeypatch):
    calls = []

    def stub(**params):
        calls.append(params)
        return [], {"stop_rule": None, "reason": "unresolved callback"}, {}

    monkeypatch.setattr(cli, "run_vehicle_sequence", stub)
    assert (
        cli.main(
            [
                "vehicle-sequence",
                "--seed",
                "3",
                "--calls-per-subproblem",
                "50",
                "--out",
                str(tmp_path),
            ]
        )
        == 1
    )
    assert calls == [dict(seed=3, calls_per_subproblem=50, out=tmp_path)]
    with pytest.raises(SystemExit):
        cli.main(["vehicle-sequence", "--seed", "3", "--calls-per-subproblem", "50"])
    with pytest.raises(SystemExit):
        cli.main(
            [
                "vehicle-sequence",
                "--seed",
                "5",
                "--calls-per-subproblem",
                "50",
                "--out",
                str(tmp_path),
            ]
        )
