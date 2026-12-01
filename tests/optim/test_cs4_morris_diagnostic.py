"""Exercise the offline diagnostic entirely on synthetic phase records."""

import copy
import json

import pytest

from sketch2sim.optim.engine import loop
from sketch2sim.optim.engine.record import write_json_atomic
from sketch2sim.optim.engine.space import stream_seed
from sketch2sim.optim.settings import settings_sha256
from tools.optim import cs4_morris_diagnostic as diagnostic

from . import test_pareto_verification as synthetic
from .fake_hysys import no_real_hysys  # noqa: F401


@pytest.fixture(autouse=True)
def isolate_numeric_caches(tmp_path, monkeypatch):
    for var in (
        "MPLCONFIGDIR",
        "TORCH_EXTENSIONS_DIR",
        "TORCHINDUCTOR_CACHE_DIR",
        "TRITON_CACHE_DIR",
        "NUMBA_CACHE_DIR",
        "XDG_CACHE_HOME",
    ):
        monkeypatch.setenv(var, str(tmp_path / var))


@pytest.fixture
def example(tmp_path, monkeypatch, request):
    # Produce ordinary E3-shaped test receipts with controlled finite measurements.
    original = synthetic.fixture_settings

    def settings(*args, **kwargs):
        frozen = original(*args, **kwargs)
        frozen["optimizer"]["morris_r"]["value"] = 10
        frozen["optimizer"]["sobol_factor"]["value"] = 1
        frozen["sha256"] = settings_sha256(frozen)
        return frozen

    monkeypatch.setattr(synthetic, "fixture_settings", settings)
    monkeypatch.setattr(synthetic.Nominal, "seal_budget", lambda self: None)
    # Four physical grid subjects, two Sobol subjects, one new backbone subject and one new densify subject.
    dropped = getattr(request, "param", False)
    case = synthetic.Nominal(tmp_path, budget=100 if dropped else 8, screened=dropped)
    if dropped:
        case.record.set(
            "e4",
            {
                "active_variables": [case.candidate],
                "scaling": {},
                "source": "A5 test selection",
            },
        )
    write_json_atomic(case.folder / "variables.json", case.variables.as_json())
    case.in_design = True
    case.all_failed = False
    case.last_failure = 1
    case.measured_feasible = 3
    design = loop.Search(
        case.evaluate, lambda: case.ledger.rows, **case.design_inputs()
    )
    base = design.base_row()
    result = design.screening()
    design.choose_kept(result)
    sobol = design.initial_design()
    phase1 = {
        r["eval_id"]: r
        for r in [
            base,
            *(
                case.ledger.row(eid)
                for path in result.trajectory_eval_ids
                for eid in path
            ),
            *sobol,
        ]
    }
    case.freeze(list(phase1.values()))
    case.row("eps_pair", [3, 4, 5], 2, subject=base)
    case.row("backbone", [7, 8, 9], 2, x=618.27)
    densify = case.row("densify", [2, 3, 7], 2, x=621.42)
    events = [
        {"backbone_run": i, "new_rows": int(i == 1), "reason": "solver_finished"}
        for i in range(1, 6)
    ]
    for i, (row, served) in enumerate(
        ((base, True), (densify, False), (densify, True))
    ):
        events.append(
            dict(
                proposal_index=i,
                seed=stream_seed(0, "densify", i),
                eval_id=row["eval_id"],
                served=served,
            )
        )
    receipt = dict(
        purpose="search",
        entered=True,
        search_id=case.folder.name,
        base_case_id=case.base_case_id,
        paid_before=0,
        paid_after=case.ledger.search_row_count(),
        paid_this_invocation=case.ledger.search_row_count(),
        events=events,
    )
    case.run_folder.update_invocation(
        search_id=case.folder.name, base_case_id=case.base_case_id, m2=receipt
    )
    return case, receipt


def seal_original(case, receipt):
    # The prior proposal exhausted its fresh-row allowance. E1 refuses a new x after checking the cache.
    limit = diagnostic.optimizer_settings(case.settings)
    assert case.ledger.search_row_count() == limit.solve_budget
    case.record.set("stop_rule", "solve_budget")
    event = dict(
        budget_miss=3,
        x={case.candidate: 623.117},
        seed=stream_seed(limit.seed, "densify", 3),
    )
    final = dict(
        receipt,
        disposition="complete",
        entered=True,
        stop_rule="solve_budget",
        events=[*receipt["events"], event],
        incomplete_subproblems=[],
    )
    final["terminal_generation_sha256"] = synthetic._paid_generation(case)
    case.run_folder.run_id = case.run_id
    case.run_folder.update_invocation(m2=final)
    return final


def paths(case):
    return {
        p.relative_to(case.run_folder.path): p.read_bytes()
        for p in case.run_folder.path.rglob("*")
        if p.is_file()
    }


def test_main_fits_production_models_on_same_observed_proposal(
    example, capsys, monkeypatch
):
    import torch

    case, receipt = example
    seal_original(case, receipt)
    before = paths(case)
    # No optimization of a simulator or acquisition. Only fit the two actual small GP stacks.
    orig_threads = torch.get_num_threads()
    torch.set_num_threads(1)
    try:
        result = diagnostic.main(
            [str(case.folder), "--run-id", case.run_id, "--proposal-index", "2"]
        )
    finally:
        torch.set_num_threads(orig_threads)
    report = json.loads(capsys.readouterr().out)
    assert result == 0, report
    assert report["terminal_evidence"]["status"] == "sealed"
    assert report["terminal_evidence"]["sealed_by"] == [case.run_id]
    assert paths(case) == before
    assert set(report["screening"]) == {"4", "6", "10"}
    ordered = report["screening"]["10"]["trajectory_eval_ids"]
    recorded = json.loads((case.folder / "screening.json").read_bytes())
    assert ordered == recorded["trajectories"]
    assert len(set(e for path in ordered for e in path)) < sum(map(len, ordered))
    assert 1 in [
        e for path in ordered for e in path
    ]  # Morris borrowed the original base
    assert report["screening"]["4"]["trajectory_eval_ids"] == ordered[:4]
    assert report["screening"]["6"]["trajectory_eval_ids"] == ordered[:6]
    assert report["screening"]["10"]["kept_by_default_e4"] == recorded["kept"]
    comparison = report["refit"]
    full = comparison["all_search_rows"]
    reduced = comparison["without_screening_rows"]
    endpoints = case.ledger.rows
    paid = [r for r in endpoints if r["origin"] != "eps_pair"]
    screened = {r["eval_id"] for r in paid if r["origin"] == "screening"}
    assert comparison["excluded_screening_eval_ids"] == sorted(screened)
    assert comparison["seed"] == receipt["events"][-1]["seed"]
    assert (
        comparison["proposal_x"]
        == case.ledger.row(receipt["events"][-1]["eval_id"])["x"]
    )
    assert comparison["frame_eval_ids"] == [
        r["eval_id"] for r in paid if r["origin"] != "densify"
    ]
    assert full["classifier_eval_ids"] == [r["eval_id"] for r in paid]
    assert reduced["classifier_eval_ids"] == [
        r["eval_id"] for r in paid if r["eval_id"] not in screened
    ]
    assert set(full["stage1_failed_eval_ids"]) and not reduced["stage1_failed_eval_ids"]
    assert set(full["gp_observation_eval_ids"][synthetic.IDS[0]]) == {
        r["eval_id"] for r in paid if r["gate"]["status"] == "ok"
    }
    for fit in (full, reduced):
        assert 0 <= fit["proposal_stage1_probability"] <= 1
        assert set(fit["proposal_model_means"]) == {*synthetic.IDS, case.constraint}


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ("wrong seed", "seed"),
        ("unsupported budget miss", "matching original budget"),
        ("wrong fresh row", "freshly paid row"),
        ("join new archive", "pre-existing"),
        ("backbone count", "five backbone"),
        ("no event", "no recorded"),
        ("unfinished backbone", "unrecognized"),
        ("missing fit", "missing phase-3"),
        ("no receipt", "entered"),
        ("mixed payments", "extent"),
    ],
)
def test_missing_or_contradictory_fit_keeps_morris_evidence(
    example, monkeypatch, change, reason
):
    case, raw = example
    receipt = copy.deepcopy(raw)
    if change == "wrong seed":
        receipt["events"][-1]["seed"] += 1
    elif change == "unsupported budget miss":
        receipt["events"][-1] = {
            "budget_miss": 2,
            "seed": stream_seed(0, "densify", 2),
            "x": {case.candidate: 623.117},
        }
    elif change == "wrong fresh row":
        receipt["events"][-2]["eval_id"] = 1
    elif change == "join new archive":
        receipt["paid_before"] = receipt["paid_after"] - 1
        receipt["paid_this_invocation"] = 1
        # Keep individual paid ownership consistent so the pre-existing backbone is what refuses the frame.
        monkeypatch.setattr(
            diagnostic, "checkpoint", _ambiguous_checkpoint(diagnostic.checkpoint)
        )
    elif change == "backbone count":
        receipt["events"][0]["new_rows"] += 1
    elif change == "no event":
        del receipt["events"][5:]
    elif change == "unfinished backbone":
        receipt["events"][1]["reason"] = "unsupported_nonpositive_cap"
    elif change == "missing fit":
        monkeypatch.setattr(diagnostic.backbone, "archive_frame", lambda *args: None)
    elif change == "no receipt":
        receipt.pop("entered")
    elif change == "mixed payments":
        receipt["paid_this_invocation"] += 1
    case.run_folder.update_invocation(m2=receipt)
    monkeypatch.setattr(
        diagnostic,
        "fit_summary",
        lambda *a, **k: pytest.fail("no fit without a proven checkpoint"),
    )
    result = diagnostic.diagnose(case.folder, case.run_id, 2)
    assert result["screening"]["10"]["status"] == "available"
    assert result["refit"]["status"] == "unavailable"
    assert reason in result["refit"]["reason"]


def _ambiguous_checkpoint(original):
    def call(run, index, receipt, rows, *args):
        altered = [
            {**r, "run_id": "earlier"} if i < receipt["paid_before"] else r
            for i, r in enumerate(rows)
        ]
        return original(run, index, receipt, altered, *args)

    return call


def test_earlier_served_proposal_excludes_future_training_rows(example, monkeypatch):
    case, receipt = example
    captures = []

    def fits(rows, point, **context):
        captures.append((diagnostic.ids(rows), point, context))
        return {}

    monkeypatch.setattr(diagnostic, "fit_summary", fits)
    result = diagnostic.diagnose(case.folder, case.run_id, 0)
    assert result["refit"]["served"] is True
    assert captures[0][1] == captures[1][1] == case.spec.held
    assert captures[0][2] == captures[1][2]
    assert receipt["events"][-2]["eval_id"] not in captures[0][0]
    assert 1 in captures[1][0]


def test_lost_recorded_morris_subject_is_refused(example, capsys):
    case, _ = example
    p = case.folder / "screening.json"
    data = json.loads(p.read_bytes())
    data["trajectories"][0][0] = 999
    write_json_atomic(p, data)
    assert diagnostic.main([str(case.folder), "--run-id", case.run_id]) == 1
    report = json.loads(capsys.readouterr().out)
    assert "stored Morris report differs" in report["reason"]


def test_incomplete_morris_design_cannot_fill_missing_coordinates(example):
    case, _ = example
    report = diagnostic.morris_comparison(
        case.spec, diagnostic.optimizer_settings(case.settings), [case.ledger.rows[0]]
    )
    assert all(item["status"] == "unavailable" for item in report.values())
    assert "complete ordered trajectories" in report["4"]["reason"]


def test_final_budget_miss_identifies_a_fitted_but_unpaid_proposal(example):
    from dataclasses import replace

    case, original = example
    receipt = copy.deepcopy(original)
    receipt["events"][-1] = {
        "budget_miss": 2,
        "seed": stream_seed(0, "densify", 2),
        "x": {case.candidate: 623.117},
    }
    receipt["stop_rule"] = "solve_budget"
    current = diagnostic.search_rows(case.ledger.rows, case.base_case_id)
    phase1 = [
        r["eval_id"] for r in current if r["origin"] in {"base", "screening", "init"}
    ]
    limits = replace(
        diagnostic.optimizer_settings(case.settings), solve_budget=len(current)
    )
    _, training, event, x = diagnostic.checkpoint(
        case.run_id, 2, receipt, current, phase1, limits
    )
    assert diagnostic.ids(training) == diagnostic.ids(current)
    assert event["budget_miss"] == 2 and x == {case.candidate: 623.117}


def test_unfitted_objective_reports_both_arms_even_when_the_classifiers_fit(
    example, monkeypatch
):
    case, _ = example

    def sparse(rows, point, **context):
        return {
            "proposal_model_means": {"opex_MUSD_y": 0.02},
            "models_left_out": {"capex_MUSD": "fewer than 2 rows carry it"},
        }

    monkeypatch.setattr(diagnostic, "fit_summary", sparse)
    report = diagnostic.diagnose(case.folder, case.run_id, 0)["refit"]
    assert report["status"] == "partial"
    assert report["shared_predicted_outputs"] == ["opex_MUSD_y"]
    assert report["outputs_without_a_paired_prediction"]["capex_MUSD"] == {
        label: "fewer than 2 rows carry it"
        for label in ("all_search_rows", "without_screening_rows")
    }


def test_foreign_receipt_invalidates_the_shared_physical_source(example, capsys):
    case, receipt = example
    case.run_folder.update_invocation(m2={**receipt, "search_id": "0" * 64})
    assert diagnostic.main([str(case.folder), "--run-id", case.run_id]) == 1
    assert "claims a different search" in json.loads(capsys.readouterr().out)["reason"]


def test_coordinate_reconstruction_distinguishes_unconfirmed_execution(example):
    case, _ = example
    report = diagnostic.morris_comparison(
        case.spec,
        diagnostic.optimizer_settings(case.settings),
        diagnostic.search_rows(case.ledger.rows, case.base_case_id),
    )
    assert {item["status"] for item in report.values()} == {"coordinates_only"}


def test_one_failed_refit_preserves_the_other_and_the_inputs(example, monkeypatch):
    case, _ = example

    def supported(rows, *args, **kwargs):
        if any(r["origin"] == "screening" for r in rows):
            return {"proposal_model_means": {"capex_MUSD": 0.25}}
        raise ValueError("unavailable synthetic model")

    monkeypatch.setattr(diagnostic, "fit_summary", supported)
    result = diagnostic.diagnose(case.folder, case.run_id, 2)["refit"]
    assert result["status"] == "partial"
    assert result["all_search_rows"]["status"] == "available"
    assert result["without_screening_rows"]["input_eval_ids"]
    assert result["without_screening_rows"]["reason"] == "unavailable synthetic model"
    assert result["shared_predicted_outputs"] == []
    assert result["outputs_without_a_paired_prediction"]["capex_MUSD"] == {
        "without_screening_rows": "unavailable synthetic model"
    }


def test_prefixes_recompute_ranking_and_denominators_from_their_own_rows():
    from sketch2sim.optim.engine.config import OptimizerSettings
    from sketch2sim.optim.engine.space import (
        Candidate,
        ObjectiveSpec,
        SearchSpec,
        Space,
    )

    spec = SearchSpec(
        tuple(Candidate(f"x{i}", 0, 1, 0.5) for i in range(7)),
        tuple(ObjectiveSpec(key) for key in synthetic.IDS),
    )
    opts = OptimizerSettings(400, 10, 1, 1.0, 30, 27)
    trajectories = diagnostic.morris_trajectories(7, 10, stream_seed(27, "morris"))
    rows = []
    for j, path in enumerate(trajectories):
        for point in path.points:
            x = Space(spec).x_from_unit(point)
            # A synthetic fixture with exposed coefficient changes at the two prefix boundaries.
            coeffs = (
                [1, 2, 3, 4, 5, 6, 0]
                if j < 4
                else ([0, 2, 3, 4, 5, 6, 14] if j < 6 else [10, 0, 3, 4, 5, 6, 14])
            )
            observed = sum(a * b for a, b in zip(coeffs, point, strict=True))
            rows.append(
                dict(
                    eval_id=len(rows) + 1,
                    x=x,
                    origin="screening",
                    gate={"status": "ok"},
                    metrics={"capex_MUSD": observed},
                )
            )
    results = diagnostic.morris_comparison(spec, opts, rows, phase_complete=True)
    assert set(results["4"]["kept_by_default_e4"]) == set(spec.searched) - {"x6"}
    assert set(results["6"]["kept_by_default_e4"]) == set(spec.searched) - {"x0"}
    assert set(results["10"]["kept_by_default_e4"]) == set(spec.searched) - {"x1"}
    partial = diagnostic.morris_comparison(spec, opts, rows[: 6 * 8])
    assert partial["4"]["status"] == partial["6"]["status"] == "coordinates_only"
    assert partial["10"]["status"] == "unavailable"


def replace_rows(case, rows):
    case.ledger.path.write_bytes(
        b"".join(json.dumps(row).encode("utf-8") + b"\n" for row in rows)
    )
    case.ledger = diagnostic.Ledger(case.folder)


def run_cli(case, capsys, index=2, run_id=None):
    before = paths(case)
    code = diagnostic.main(
        [
            str(case.folder),
            "--run-id",
            run_id or case.run_id,
            "--proposal-index",
            str(index),
        ]
    )
    result = json.loads(capsys.readouterr().out)
    assert paths(case) == before
    return code, result


def quick_models(rows, point, **context):
    return {
        "proposal_model_means": dict.fromkeys(
            (*synthetic.IDS, *context["space"].spec.gp_slacks), 0.32
        )
    }


def test_changed_paid_outcome_invalidates_original_terminal_receipt(
    example, capsys, monkeypatch
):
    case, receipt = example
    seal_original(case, receipt)
    rows = copy.deepcopy(case.ledger.rows)
    last = next(row for row in rows if row["origin"] == "densify")
    assert last["metrics"]["capex_MUSD"] == 2
    last["metrics"]["capex_MUSD"] = 2.25
    replace_rows(case, rows)
    monkeypatch.setattr(
        diagnostic,
        "fit_summary",
        lambda *a, **kw: pytest.fail("a changed generation cannot fit"),
    )
    code, report = run_cli(case, capsys)
    assert code == 1 and report["status"] == "unavailable"
    assert "protected terminal generation" in report["reason"]
    assert "screening" not in report and "refit" not in report


@pytest.mark.parametrize("sealed", [False, True])
@pytest.mark.parametrize(
    "damage",
    [
        "outside bounds",
        "fresh duplicate",
        "foreign inputs",
        "nonfinite",
        "missing coordinate",
    ],
)
def test_bad_model_subject_refuses_only_affected_diagnostic(
    example, capsys, monkeypatch, sealed, damage
):
    case, receipt = example
    rows = copy.deepcopy(case.ledger.rows)
    subject = next(
        r
        for r in rows
        if r["origin"] == ("densify" if damage == "fresh duplicate" else "backbone")
    )
    if damage == "outside bounds":
        subject["x"][case.candidate] = 650.0
    elif damage == "fresh duplicate":
        subject["x"] = rows[0]["x"].copy()
    elif damage == "foreign inputs":
        subject["evaluator_inputs_sha256"] = "e" * 64
    elif damage == "nonfinite":
        # Valid JSON, invalid as a finite E1 measurement.
        subject["x"][case.candidate] = None
    else:
        subject["x"] = {}
    replace_rows(case, rows)
    if sealed:
        seal_original(case, receipt)
    monkeypatch.setattr(
        diagnostic,
        "fit_summary",
        lambda *a, **kw: pytest.fail("no fit on false subjects"),
    )
    code, report = run_cli(case, capsys)
    assert code == 1
    assert report["screening"]["10"]["status"] == "available"
    assert report["refit"]["status"] == "unavailable"
    assert report["terminal_evidence"]["status"] == ("sealed" if sealed else "unsealed")


@pytest.mark.parametrize("example", [True], indirect=True)
def test_post_screening_rows_hold_dropped_inputs_and_screening_may_vary_them(
    example, capsys, monkeypatch
):
    case, receipt = example
    monkeypatch.setattr(diagnostic, "fit_summary", quick_models)
    code, report = run_cli(case, capsys)
    dropped = case.spec.searched[1]
    assert code == 1 and report["refit"]["status"] == "reconstructed_unsealed"
    assert any(
        r["x"][dropped] != case.spec.held[dropped]
        for r in case.ledger.rows
        if r["origin"] == "screening"
    )
    rows = copy.deepcopy(case.ledger.rows)
    subject = next(r for r in rows if r["origin"] == "backbone")
    subject["x"][dropped] = case.spec.candidate(dropped).lower
    assert subject["x"][dropped] != case.spec.held[dropped]
    replace_rows(case, rows)
    code, report = run_cli(case, capsys)
    assert code == 1 and report["screening"]["10"]["status"] == "available"
    assert "moved held" in report["refit"]["reason"]


def test_legacy_close_keeps_its_readable_morris_evidence_without_a_seal(
    example, capsys, monkeypatch
):
    case, receipt = example
    historical = seal_original(case, receipt)
    del historical["terminal_generation_sha256"]
    case.run_folder.update_invocation(m2=historical)
    monkeypatch.setattr(diagnostic, "fit_summary", quick_models)
    code, report = run_cli(case, capsys)
    assert code == 1
    assert report["terminal_evidence"]["source_run_ids"] == [case.run_id]
    assert report["refit"]["status"] == "reconstructed_unsealed"
    assert report["screening"]["6"]["status"] == "available"
    assert report["screening"]["6"]["terminal_evidence"] == "unsealed"


@pytest.mark.parametrize("duplicate", [False, True])
def test_first_physical_lookup_persists_across_invocations(
    example, capsys, monkeypatch, duplicate
):
    case, old = example
    first_id = "earlier-full-study-base"
    case.register_settings(case.settings, first_id)
    case.run_folder.update_invocation(
        search_id=case.folder.name,
        base_case_id=case.base_case_id,
        m2={
            "purpose": "search",
            "search_id": case.folder.name,
            "base_case_id": case.base_case_id,
            "paid_before": 0,
            "paid_after": 1,
            "paid_this_invocation": 1,
            "disposition": "incomplete",
        },
    )
    rows = copy.deepcopy(case.ledger.rows)
    rows[0]["run_id"] = first_id
    if duplicate:
        next(row for row in rows if row["origin"] == "densify")["x"] = rows[0][
            "x"
        ].copy()
    replace_rows(case, rows)
    receipt = {**old, "paid_before": 1, "paid_this_invocation": old["paid_after"] - 1}
    seal_original(case, receipt)
    monkeypatch.setattr(diagnostic, "fit_summary", quick_models)
    code, report = run_cli(case, capsys)
    assert report["terminal_evidence"]["sealed_by"] == [case.run_id]
    if duplicate:
        assert code == 1 and "earliest matching" in report["refit"]["reason"]
    else:
        assert code == 0 and report["refit"]["status"] == "available"
        assert report["refit"]["served"] is True
        assert report["screening"]["4"]["terminal_evidence"] == "sealed"


def register_witness(case, receipt):
    historical = seal_original(case, receipt)
    generation = historical.pop("terminal_generation_sha256")
    case.run_folder.update_invocation(m2=historical)
    return add_witness(
        case,
        "replay-witness",
        case.run_id,
        case.settings,
        historical["paid_after"],
        generation,
    )


def add_witness(case, witness, source_id, settings, size, generation):
    case.register_settings(settings, witness)
    case.run_folder.update_invocation(
        search_id=case.folder.name,
        base_case_id=case.base_case_id,
        m2=dict(
            purpose="search",
            base_case_id=case.base_case_id,
            search_id=case.folder.name,
            entered=False,
            disposition="complete",
            stop_rule="solve_budget",
            paid_before=size,
            paid_after=size,
            paid_this_invocation=0,
            events=[],
            incomplete_subproblems=[],
            observed_terminal=dict(
                stop_rule="solve_budget",
                source_run_ids=[source_id],
                generation_sha256=generation,
            ),
        ),
    )
    return witness


def test_zero_paid_witness_can_attest_an_original_legacy_closer(
    example, capsys, monkeypatch
):
    case, receipt = example
    witness = register_witness(case, receipt)
    monkeypatch.setattr(diagnostic, "fit_summary", quick_models)
    code, report = run_cli(case, capsys)
    assert code == 0 and report["terminal_evidence"]["sealed_by"] == []
    assert report["terminal_evidence"]["observed_by"] == [witness]
    assert report["terminal_evidence"]["source_run_ids"] == [case.run_id]


def change_stop(case, value):
    path = case.folder / diagnostic.SEARCH_JSON
    record = diagnostic.read_json(path)
    if value == "missing":
        del record["stop_rule"]
    else:
        record["stop_rule"] = value
    write_json_atomic(path, record)


def forbid_derivations(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("a contradictory protected close cannot produce derived evidence")

    monkeypatch.setattr(diagnostic, "fit_summary", forbidden)
    monkeypatch.setattr(diagnostic, "morris_comparison", forbidden)


@pytest.mark.parametrize("stored_stop", ["missing", None, "trust_region_collapse"])
@pytest.mark.parametrize("legacy_witness", [False, True])
def test_removed_or_replaced_stop_cannot_displace_protected_c0(
    example, capsys, monkeypatch, stored_stop, legacy_witness
):
    case, receipt = example
    if legacy_witness:
        register_witness(case, receipt)
    else:
        seal_original(case, receipt)
    change_stop(case, stored_stop)
    forbid_derivations(monkeypatch)
    code, result = run_cli(case, capsys)
    assert code == 1 and result["status"] == "unavailable"
    assert "terminal" in result["reason"] and set(result) == {"status", "reason"}


@pytest.mark.parametrize("legacy_witness", [False, True])
def test_deleted_stop_and_changed_paid_measurement_cannot_be_refitted(
    example, capsys, monkeypatch, legacy_witness
):
    case, receipt = example
    if legacy_witness:
        register_witness(case, receipt)
    else:
        seal_original(case, receipt)
    change_stop(case, "missing")
    rows = copy.deepcopy(case.ledger.rows)
    next(r for r in rows if r["origin"] == "densify")["metrics"]["capex_MUSD"] = 2.25
    replace_rows(case, rows)
    forbid_derivations(monkeypatch)
    code, result = run_cli(case, capsys)
    assert code == 1 and "protected terminal generation" in result["reason"]
    assert set(result) == {"status", "reason"}


def stage_successor(case, prior, paid=False):
    successor = "r-later-search"
    changed = copy.deepcopy(case.settings)
    changed["optimizer"]["solve_budget"]["value"] += 1
    changed["sha256"] = settings_sha256(changed)
    case.register_settings(changed, successor)
    config = diagnostic.read_json(case.folder / diagnostic.CONFIG_JSON)
    case.record.write_config(
        {**config, "solve_budget": 9, "settings_sha256": changed["sha256"]}
    )
    case.record.update(
        {
            "stop_limits": diagnostic.optimizer_settings(changed).stop_limits(),
            "stop_rule": None,
        }
    )
    size = prior["paid_after"]
    account = dict(
        purpose="search",
        base_case_id=case.base_case_id,
        search_id=case.folder.name,
        disposition="incomplete",
        entered=True,
        paid_before=size,
        paid_after=size,
        paid_this_invocation=0,
        events=[],
    )
    if paid:
        case.row("densify", [3, 5, 6], 2, x=624.5)
        rows = copy.deepcopy(case.ledger.rows)
        rows[-1].update(run_id=successor, settings_sha256=changed["sha256"])
        replace_rows(case, rows)
        account.update(paid_after=size + 1, paid_this_invocation=1)
    else:
        account["predecessor_terminal"] = dict(
            source_run_ids=[case.run_id],
            stop_rule="solve_budget",
            generation_sha256=prior["terminal_generation_sha256"],
        )
    case.run_folder.update_invocation(
        search_id=case.folder.name, base_case_id=case.base_case_id, m2=account
    )
    return successor, account


@pytest.mark.parametrize("paid", [False, True])
def test_genuine_reentry_keeps_original_checkpoint_as_partial(
    example, capsys, monkeypatch, paid
):
    case, receipt = example
    prior = seal_original(case, receipt)
    successor, _ = stage_successor(case, prior, paid)
    monkeypatch.setattr(diagnostic, "fit_summary", quick_models)
    code, result = run_cli(case, capsys)
    assert code == 1, result
    basis = result["terminal_evidence"]
    assert basis["status"] == "unsealed"
    assert basis["historical_protected_run_ids"] == [case.run_id]
    assert basis["successor_run_ids"] == [successor]
    assert result["refit"]["status"] == "reconstructed_unsealed"
    assert result["screening"]["10"]["status"] == "available"


@pytest.mark.parametrize("paid", [False, True])
def test_reentry_rejects_changed_signed_prefix(example, capsys, monkeypatch, paid):
    case, receipt = example
    prior = seal_original(case, receipt)
    stage_successor(case, prior, paid)
    rows = copy.deepcopy(case.ledger.rows)
    next(r for r in rows if r["origin"] == "densify")["metrics"]["capex_MUSD"] = 2.25
    replace_rows(case, rows)
    forbid_derivations(monkeypatch)
    code, result = run_cli(case, capsys)
    assert code == 1 and "protected terminal generation" in result["reason"]
    assert set(result) == {"status", "reason"}


def test_rowless_registration_cannot_supersede_completed_search(
    example, capsys, monkeypatch
):
    case, receipt = example
    prior = seal_original(case, receipt)
    _, account = stage_successor(case, prior)
    del account["predecessor_terminal"]
    case.run_folder.update_invocation(m2=account)
    forbid_derivations(monkeypatch)
    code, result = run_cli(case, capsys)
    assert code == 1 and "without an authenticated later re-entry" in result["reason"]


def test_paid_extension_rejects_a_closed_zero_charge(example, capsys, monkeypatch):
    case, receipt = example
    prior = seal_original(case, receipt)
    _, account = stage_successor(case, prior, paid=True)
    account.update(paid_after=prior["paid_after"], paid_this_invocation=0)
    case.run_folder.update_invocation(m2=account)
    forbid_derivations(monkeypatch)
    code, result = run_cli(case, capsys)
    assert code == 1 and "contradicts its paid extension" in result["reason"]


def close_paid_successor(case, account):
    """Publish the normal ninth paid row, budget stop, E3 events and C0 terminal generation."""
    assert case.ledger.search_row_count() == 9
    assert account["paid_before"] == 8
    last = case.ledger.rows[-1]
    assert last["origin"] == "densify" and last["run_id"] == case.run_folder.run_id
    case.record.set("stop_rule", "solve_budget")
    events = [
        {"backbone_run": i, "new_rows": 0, "reason": "solver_finished"}
        for i in range(1, 6)
    ]
    events.extend(
        [
            dict(
                proposal_index=0,
                seed=stream_seed(0, "densify", 0),
                eval_id=last["eval_id"],
                served=False,
            ),
            dict(
                budget_miss=1,
                seed=stream_seed(0, "densify", 1),
                x={case.candidate: 625.25},
            ),
        ]
    )
    final = dict(
        account,
        disposition="complete",
        stop_rule="solve_budget",
        entered=True,
        events=events,
        incomplete_subproblems=[],
        terminal_generation_sha256=synthetic._paid_generation(case),
    )
    case.run_folder.update_invocation(m2=final)
    return final


def test_new_paid_seal_preserves_original_observed_means_and_morris_prefixes(
    example, capsys
):
    import torch

    case, receipt = example
    prior = seal_original(case, receipt)
    threads = torch.get_num_threads()
    torch.set_num_threads(1)
    try:
        code, original = run_cli(case, capsys)
        assert code == 0
        successor, account = stage_successor(case, prior, paid=True)
        latest = close_paid_successor(case, account)
        code, earlier = run_cli(case, capsys)
    finally:
        torch.set_num_threads(threads)
    assert code == 0, earlier
    auth = earlier["terminal_evidence"]
    assert auth["generation_sha256"] == latest["terminal_generation_sha256"]
    assert auth["generation_sha256"] != prior["terminal_generation_sha256"]
    assert auth["sealed_by"] == [successor]
    assert [
        (g["paid_rows"], g["generation_sha256"]) for g in auth["protected_generations"]
    ] == [
        (8, prior["terminal_generation_sha256"]),
        (9, latest["terminal_generation_sha256"]),
    ]
    assert set(auth["historical_protected_run_ids"]) == {case.run_id, successor}
    assert auth["successor_run_ids"] == [successor]
    assert earlier["screening"] == original["screening"]
    for scope in ("all_search_rows", "without_screening_rows"):
        old, again = original["refit"][scope], earlier["refit"][scope]
        assert again["gp_observation_eval_ids"] == old["gp_observation_eval_ids"]
        assert again["proposal_model_means"] == pytest.approx(
            old["proposal_model_means"], rel=1e-8, abs=1e-10
        )
        assert again["proposal_stage1_probability"] == pytest.approx(
            old["proposal_stage1_probability"]
        )
    code, newest = run_cli(case, capsys, index=0, run_id=successor)
    assert code == 1 and newest["terminal_evidence"] == auth
    assert newest["screening"] == original["screening"]
    assert newest["refit"]["status"] == "unavailable"
    assert "original phase-3 frame is unidentified" in newest["refit"]["reason"]


@pytest.mark.parametrize("first_source", ["signed", "legacy with witness"])
def test_resealed_paid_extension_rejects_an_altered_earlier_subject_for_both_checkpoints(
    example, capsys, monkeypatch, first_source
):
    case, receipt = example
    prior = seal_original(case, receipt)
    if first_source == "legacy with witness":
        register_witness(case, receipt)
    successor, account = stage_successor(case, prior, paid=True)
    rows = copy.deepcopy(case.ledger.rows)
    older_subject = next(
        r for r in rows if r["run_id"] == case.run_id and r["origin"] == "densify"
    )
    assert older_subject["eval_id"] == 9 and older_subject["metrics"]["capex_MUSD"] == 2
    older_subject["metrics"]["capex_MUSD"] = 2.25
    replace_rows(case, rows)
    newest = close_paid_successor(case, account)
    assert newest["terminal_generation_sha256"] == synthetic._paid_generation(case)
    forbid_derivations(monkeypatch)
    for selected, index in [(case.run_id, 2), (successor, 0)]:
        code, result = run_cli(case, capsys, index=index, run_id=selected)
        assert code == 1 and result["status"] == "unavailable"
        assert "protected terminal generation" in result["reason"]
        assert set(result) == {"status", "reason"}


@pytest.mark.parametrize("witnessed", [False, True])
def test_newer_seal_and_reader_preserve_the_earlier_checkpoints_own_evidence(
    example, capsys, monkeypatch, witnessed
):
    case, receipt = example
    prior = seal_original(case, receipt)
    first_digest = prior["terminal_generation_sha256"]
    if witnessed:
        register_witness(case, receipt)
    else:
        case.run_folder.update_invocation(
            m2={k: v for k, v in prior.items() if k != "terminal_generation_sha256"}
        )
    successor, account = stage_successor(case, prior, paid=True)
    latest = close_paid_successor(case, account)
    entry = next(
        e
        for e in case.run_folder.read_manifest()["invocations"]
        if e["run_id"] == successor
    )
    settings = case.run_folder.read_state(entry["settings_sha256"])
    add_witness(
        case,
        "reader-of-ninth",
        successor,
        settings,
        latest["paid_after"],
        latest["terminal_generation_sha256"],
    )
    monkeypatch.setattr(diagnostic, "fit_summary", quick_models)
    code, earlier = run_cli(case, capsys)
    auth = earlier["terminal_evidence"]
    assert auth["status"] == "sealed" and auth["sealed_by"] == [successor]
    assert auth["observed_by"] == ["reader-of-ninth"]
    assert earlier["screening"]["10"]["status"] == "available"
    if witnessed:
        assert code == 0 and earlier["refit"]["status"] == "available"
        source = earlier["refit"]["source_generation"]
        assert source["generation_sha256"] == first_digest
        assert source["observed_by"] == ["replay-witness"] and source["paid_rows"] == 8
    else:
        assert code == 1 and earlier["refit"]["status"] == "reconstructed_unsealed"
        assert earlier["refit"]["source_generation"] is None
        assert (
            "selected invocation has no independently protected generation"
            in earlier["refit"]["reason"]
        )


def test_matching_limits_cannot_claim_an_entered_configured_predecessor(
    example, capsys, monkeypatch
):
    case, receipt = example
    prior = seal_original(case, receipt)
    successor, _ = stage_successor(case, prior)
    # A zero-paid native replay at unchanged limits observes the old terminal instead of entering.
    case.run_folder.update_invocation(settings_sha256=case.settings["sha256"])
    cfg = diagnostic.read_json(case.folder / diagnostic.CONFIG_JSON)
    case.record.write_config(
        {**cfg, "settings_sha256": case.settings["sha256"], "solve_budget": 8}
    )
    case.record.set(
        "stop_limits", diagnostic.optimizer_settings(case.settings).stop_limits()
    )
    assert case.run_folder.run_id == successor
    forbid_derivations(monkeypatch)
    code, result = run_cli(case, capsys)
    assert code == 1 and "without an authenticated later re-entry" in result["reason"]


def test_returned_reentry_of_a_witnessed_legacy_close_remains_partial(
    example, capsys, monkeypatch
):
    case, receipt = example
    register_witness(case, receipt)
    source, witness = case.run_folder.read_manifest()["invocations"][-2:]
    assert source["run_id"] == case.run_id
    proof = witness["m2"]["observed_terminal"]
    prior = {**source["m2"], "terminal_generation_sha256": proof["generation_sha256"]}
    successor, account = stage_successor(case, prior)
    # The old source lacked its own hash, so native M2 could not publish predecessor_terminal.
    del account["predecessor_terminal"]
    case.run_folder.update_invocation(m2=account)
    monkeypatch.setattr(diagnostic, "fit_summary", quick_models)
    code, result = run_cli(case, capsys)
    assert code == 1 and result["terminal_evidence"]["successor_run_ids"] == [successor]
    assert result["refit"]["status"] == "reconstructed_unsealed"


@pytest.mark.parametrize("sealed", [False, True])
def test_later_configured_search_can_extend_a_protected_pre_e4_prefix(
    example, capsys, monkeypatch, sealed
):
    case, current_receipt = example
    old_id = "r-original-pre-e4"
    old_settings = copy.deepcopy(case.settings)
    old_settings["optimizer"]["solve_budget"]["value"] = 1
    old_settings["sha256"] = settings_sha256(old_settings)
    case.register_settings(old_settings, old_id)
    rows = copy.deepcopy(case.ledger.rows)
    rows[0].update(run_id=old_id, settings_sha256=old_settings["sha256"])
    replace_rows(case, rows)
    search_file = case.folder / diagnostic.SEARCH_JSON
    config_file = case.folder / diagnostic.CONFIG_JSON
    screen_file = case.folder / diagnostic.SCREENING_JSON
    configured = [
        diagnostic.read_json(path) for path in (search_file, config_file, screen_file)
    ]
    early = {
        k: v
        for k, v in configured[0].items()
        if k not in ("e4", "frame", "reference_point")
    }
    early.update(
        stop_rule="solve_budget",
        stop_limits=diagnostic.optimizer_settings(old_settings).stop_limits(),
    )
    write_json_atomic(search_file, early)
    config_file.unlink()
    screen_file.unlink()
    old_digest = diagnostic.terminal_generation_sha256(
        case.run_folder, case.search_identity, case.base_case_id, rows[:1]
    )
    case.run_folder.update_invocation(
        search_id=case.folder.name,
        base_case_id=case.base_case_id,
        m2=dict(
            purpose="search",
            search_id=case.folder.name,
            base_case_id=case.base_case_id,
            disposition="complete",
            entered=True,
            stop_rule="solve_budget",
            events=[],
            paid_before=0,
            paid_after=1,
            paid_this_invocation=1,
            terminal_generation_sha256=old_digest,
        ),
    )
    for path, data in zip(
        (search_file, config_file, screen_file), configured, strict=True
    ):
        write_json_atomic(path, data)
    case.run_folder.run_id = case.run_id
    continuation = {
        **current_receipt,
        "paid_before": 1,
        "paid_this_invocation": current_receipt["paid_after"] - 1,
        "disposition": "incomplete",
    }
    if sealed:
        seal_original(case, continuation)
    else:
        case.run_folder.update_invocation(m2=continuation)
    monkeypatch.setattr(diagnostic, "fit_summary", quick_models)
    code, result = run_cli(case, capsys)
    assert code == (0 if sealed else 1), result
    auth = result["terminal_evidence"]
    assert set(auth["historical_protected_run_ids"]) == (
        {case.run_id, old_id} if sealed else {old_id}
    )
    assert auth["successor_run_ids"] == [case.run_id]
    assert auth["protected_generations"][0]["generation_sha256"] == old_digest
    assert result["refit"]["status"] == (
        "available" if sealed else "reconstructed_unsealed"
    )


@pytest.mark.parametrize("damage", ["none", "remove_stop", "changed_prefix"])
def test_new_zero_paid_closer_and_older_selected_paid_checkpoint(
    example, capsys, monkeypatch, damage
):
    case, receipt = example
    prior = seal_original(case, receipt)
    resumed_id = "r-resumed"
    source = copy.deepcopy(case.settings)
    source["optimizer"]["solve_budget"]["value"] -= 1
    source["sha256"] = settings_sha256(source)
    case.register_settings(source, resumed_id)
    config = diagnostic.read_json(case.folder / diagnostic.CONFIG_JSON)
    case.record.write_config(
        {**config, "solve_budget": 7, "settings_sha256": source["sha256"]}
    )
    case.record.set("stop_limits", diagnostic.optimizer_settings(source).stop_limits())
    if damage == "changed_prefix":
        rows = copy.deepcopy(case.ledger.rows)
        next(r for r in rows if r["origin"] == "densify")["metrics"]["capex_MUSD"] = (
            2.25
        )
        replace_rows(case, rows)
    case.run_folder.update_invocation(
        search_id=case.folder.name,
        base_case_id=case.base_case_id,
        m2={
            **prior,
            "paid_before": prior["paid_after"],
            "paid_this_invocation": 0,
            "events": [],
            "predecessor_terminal": {
                "source_run_ids": [case.run_id],
                "stop_rule": "solve_budget",
                "generation_sha256": prior["terminal_generation_sha256"],
            },
            "terminal_generation_sha256": synthetic._paid_generation(case),
        },
    )
    if damage == "remove_stop":
        change_stop(case, "missing")
    if damage != "none":
        forbid_derivations(monkeypatch)
        for selected in (case.run_id, resumed_id):
            code, report = run_cli(case, capsys, run_id=selected)
            assert code == 1 and report["status"] == "unavailable"
            assert "protected terminal generation" in report["reason"]
        return
    monkeypatch.setattr(diagnostic, "fit_summary", quick_models)
    code, report = run_cli(case, capsys)
    assert code == 0, report
    assert report["terminal_evidence"]["sealed_by"] == [resumed_id]
    assert report["refit"]["run_id"] == case.run_id
    assert report["refit"]["settings_sha256"] == case.settings["sha256"]
    assert report["settings_sha256"] == source["sha256"]


@pytest.mark.parametrize("lose_stop", [False, True])
def test_checked_generation_pending_final_c0_publication(
    example, capsys, monkeypatch, lose_stop
):
    case, receipt = example
    original = seal_original(case, receipt)
    case.run_folder.update_invocation(m2={**original, "disposition": "measuring"})
    if lose_stop:
        change_stop(case, None)
        forbid_derivations(monkeypatch)
    else:
        monkeypatch.setattr(diagnostic, "fit_summary", quick_models)
    code, result = run_cli(case, capsys)
    assert code == 1
    if lose_stop:
        assert "protected terminal generation" in result["reason"] and set(result) == {
            "status",
            "reason",
        }
    else:
        assert result["terminal_evidence"]["checked_pending_run_ids"] == [case.run_id]
        assert result["refit"]["status"] == "reconstructed_unsealed"


def test_search_identity_disagreement_costs_nothing(example, capsys):
    case, _ = example
    record = case.record
    record.set("search_id", "e" * 64)
    before = paths(case)
    assert diagnostic.main([str(case.folder), "--run-id", case.run_id]) == 1
    assert "search ID" in json.loads(capsys.readouterr().out)["reason"]
    assert paths(case) == before
