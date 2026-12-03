"""Exercise the stored F1/F2 entry through stopped, source-bound inert E3 searches."""

from __future__ import annotations

import copy
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from sketch2sim.optim import pareto_run as workflow
from sketch2sim.optim.engine.record import SearchRecord, write_json_atomic
from sketch2sim.optim.settings import load_settings, settings_sha256
from sketch2sim.optim.spec_manifest import assemble

from . import test_pareto_verification as nominal_standin
from .fake_hysys import no_real_hysys  # noqa: F401
from .test_pareto_verification import produced_nominal

FIXTURES = Path(__file__).parent / "fixtures" / "cs4_inputs"
SOURCE_FILES = (
    "variables.json",
    "search.json",
    "optimizer_config.json",
    "screening.json",
    "evaluations.jsonl",
)


@pytest.fixture(autouse=True)
def bench_costing_registered():
    """Each test of this file starts with the bench costing registered, the state that the
    whole suite gives it (its collection imports `metrics_engine` through other files) and that
    a bench search has before its first row (amendment 40, 40.3, item 4, A-S2's point). E1's
    search label comes from the costing registered in the process (amendment 19, 19.3, D2), and
    F2's bench report imports `scenario_run`, which imports `metrics_engine` and registers it.
    A search made in the test's own process (`test_finish_and_repeat_stopped_e3`) would
    otherwise take its label before the registration and F2's check after it when this file
    runs alone. The command's own process starts with nothing registered: guard (ii) of 38.2."""
    from sketch2sim.optim import metrics_engine  # noqa: F401  (registers on its first import)


@pytest.fixture
def stored(tmp_path, monkeypatch, cs4_workbook):
    """Actual frozen C0 snapshot and real E3 loop; SaveAs writes inert test bytes."""
    for cache in (
        "TORCH_EXTENSIONS_DIR",
        "TORCHINDUCTOR_CACHE_DIR",
        "TRITON_CACHE_DIR",
        "TORCH_HOME",
        "XDG_CACHE_HOME",
    ):
        monkeypatch.setenv(cache, str(tmp_path / "caches" / cache))
    frozen = load_settings(cs4_workbook).data

    def make(*, count=1, budget=20, costed=True, earlier_base=None):
        if earlier_base:
            historical = workflow.RunFolder(
                tmp_path / "runs", frozen["run"]["run_name"]["value"]
            )
            nominal_standin.register_snapshot(historical, frozen, "d12-original")
            historical.update_invocation(**earlier_base)
        case = produced_nominal(
            tmp_path / "runs",
            monkeypatch,
            frozen_settings=frozen,
            feasible=count,
            budget=budget,
        )
        # E2-shaped observations are attached at the test ledger producer. The
        # workflow must use those frozen unit costs and the cited price row.
        append = case.ledger.append

        def append_costed(row):
            if costed and row["origin"] == "verify" and row["gate"]["status"] == "ok":
                cost = row["metrics"]["capex_MUSD"]
                factor = case.settings["economics"]["contingency_fee_factor"]["value"]
                row = {
                    **row,
                    "e2_breakdown": {
                        "capex_by_unit_MUSD": {
                            "test-reactor": {
                                "bare_module": cost / factor,
                                "base_bare_module": cost / factor,
                            },
                        },
                        "prices_used": ["prices.toluene"],
                    },
                }
            return append(row)

        monkeypatch.setattr(case.ledger, "append", append_costed)
        write_json_atomic(case.folder / "variables.json", case.variables.as_json())
        for name in ("design_basis.json", "modelling_register.json"):
            shutil.copyfile(FIXTURES / name, case.run_folder.path / name)
        return case

    return make


def hashes(folder, names=SOURCE_FILES):
    return {
        name: hashlib.sha256((folder / name).read_bytes()).hexdigest()
        for name in names
        if (folder / name).exists()
    }


@pytest.mark.parametrize("count", [0, 1, 2])
def test_finish_and_repeat_stopped_e3(stored, count):
    case = stored(count=count)
    before = hashes(case.folder)
    terminal = SearchRecord(case.folder).data
    stored_only = workflow.finish_nominal_search(case.folder, run_id=case.run_id)
    assert not case.calls
    if count:
        assert not stored_only.finished
        assert stored_only.verification.status == "verification_required"
        assert stored_only.report and not stored_only.delivery.points
        assert not (case.folder / "recommended.hsc").exists()
    else:
        assert (
            stored_only.finished
            and stored_only.verification.status == "diagnostic_no_feasible"
        )
    assert hashes(
        case.folder,
        (
            "evaluations.jsonl",
            "variables.json",
            "optimizer_config.json",
            "screening.json",
        ),
    ) == {k: v for k, v in before.items() if k != "search.json"}
    assert {k: SearchRecord(case.folder).data[k] for k in terminal} == terminal
    first = workflow.finish_nominal_search(
        case.folder, run_id=case.run_id, evaluator=case
    )
    assert first.finished and len(first.delivery.points) == count
    assert first.verification.base_case_id == case.base_case_id
    assert first.verification.identity == case.search_identity
    assert len(case.calls) == count
    persisted = hashes(case.folder)
    calls = list(case.calls)
    again = workflow.finish_nominal_search(case.folder, run_id=case.run_id)
    assert again.delivery.files_sha256 == first.delivery.files_sha256
    assert again.finished and again.report.report.is_file()
    assert hashes(case.folder) == persisted and case.calls == calls
    assert "D1.2 edits unavailable" in " ".join(again.source_notes)
    assert "Estimate class and accuracy band unavailable" in " ".join(
        again.source_notes
    )
    sheet = again.report.basis_sheet.read_text(encoding="utf-8")
    assert "have not been established" in sheet
    assert "D1.2 specification edits\n\nunavailable" in again.report.report.read_text(
        encoding="utf-8"
    )


@pytest.mark.parametrize("status", [None, "verified", "research"])
def test_cli_reports_the_estimate_used_by_f2(stored, tmp_path, capsys, status):
    from sketch2sim.optim.scenario_materiality import materiality_basis
    from sketch2sim.optim.settings.loader import canonical_json

    from .test_nominal_report import _inventory_study

    case = stored(count=2)
    first = workflow.finish_nominal_search(
        case.folder, run_id=case.run_id, evaluator=case
    )
    assert first.finished and len(case.calls) == 2
    evidence = case.folder / "report_evidence"
    (receipt,) = (evidence / "w9" / "reports").glob("*.json")
    baseline = json.loads(receipt.read_bytes())
    assert baseline["estimate_basis"] is None
    frozen_register = baseline["custody"]["register"]
    ledger_before = hashes(case.folder)
    source_class = (
        r"Class_4 / cost & schedule | [A]\B \\ \_ * &amp; &#95; <Q>" "\t  quoted"
    )
    rendered_class = (
        r"Class\_4 / cost &amp; schedule \| \[A\]\\B \\\\ \\\_ \* "
        r"&amp;amp; &amp;#95; &lt;Q&gt; quoted"
    )
    if status is not None:
        variant = next(
            v for v in baseline["variants"] if v["recognized"] and v["route"] == "E2"
        )
        estimate = {
            "estimate_class" if status == "verified" else "class": source_class,
            "scope": "Capital for both inert designs",
            "cost_basis": "Synthetic equipment quotations, USD",
            "calendar_basis": "2024",
            "maturity": "Fixture quotations",
            "source": "Synthetic estimate custodian",
            "evidence": "Frozen quotation worksheet",
            "accuracy_bounds": {"lower_pct": -13, "upper_pct": 19},
            "status": status,
        }
        estimate["applicability"] = {
            **{
                k: estimate[k]
                for k in ("scope", "cost_basis", "calendar_basis", "maturity")
            },
            "search_id": baseline["search_id"],
            "register_sha256": hashlib.sha256(
                canonical_json(frozen_register)
            ).hexdigest(),
            "currency": "USD",
            "cost_year": first.delivery.points[0]["derived"]["annualization"][
                "cost_year"
            ],
            "cost_scope": "capital",
            "source": "Synthetic quotation header naming the original search",
        }
        study = {
            "basis_sha256": materiality_basis(
                {**baseline, "estimate_basis": estimate}, variant
            )
        }
        _inventory_study(
            tmp_path / "independent_custodian",
            evidence,
            baseline,
            variant,
            study,
            estimate,
        )

    # A rerender must use the register F2 has already frozen for this search.
    register_path = case.run_folder.path / "modelling_register.json"
    write_json_atomic(register_path, {**frozen_register, "entries": []})
    assert workflow.main([str(case.folder), "--run-id", case.run_id]) == 0
    summary = json.loads(capsys.readouterr().out)
    assert summary["finished"] and summary["stored_report_status"] == "current"
    (note,) = [n for n in summary["source_notes"] if "estimate class" in n.casefold()]
    expected = (
        "The supplied record marks this estimate class and interval verified for the stated scope."
        if status == "verified"
        else "The applicable estimate class and its accuracy band have not been established."
    )
    assert expected in note
    for artifact in (Path(summary["report"]), case.folder / "basis_sheet.md"):
        body = artifact.read_text(encoding="utf-8")
        assert expected in body
        if status is not None:
            assert f"| Estimate class | {rendered_class} |" in body
            assert "Lower accuracy bound (%) | -13" in body
            assert "Upper accuracy bound (%) | 19" in body
    if status is not None:
        assert note == (
            f"{expected} F2 gives the class as {source_class} and the accuracy bounds (%) "
            "as -13 to 19."
        )
    if status == "verified":
        assert "unavailable" not in note
        # The signed receipt remains on disk, but its comparison used other weights.
        updated = copy.deepcopy(case.settings)
        updated["run"]["weights"]["co2e_kg_t"]["value"] = 8.0
        updated["sha256"] = settings_sha256(updated)
        case.register_settings(updated, "new-weights")
        assert workflow.main([str(case.folder), "--run-id", "new-weights"]) == 0
        later = json.loads(capsys.readouterr().out)
        assert later["finished"] and later["stored_report_status"] == "current"
        (later_note,) = [
            n for n in later["source_notes"] if "estimate class" in n.casefold()
        ]
        assert "have not been established" in later_note
        assert source_class not in later_note and rendered_class not in later_note
        for artifact in (Path(later["report"]), case.folder / "basis_sheet.md"):
            assert "have not been established" in artifact.read_text(encoding="utf-8")
    assert hashes(case.folder) == ledger_before and len(case.calls) == 2


def test_early_budget_and_reopened_search_are_distinct(stored):
    case = stored(budget=1)
    result = workflow.finish_nominal_search(case.folder, run_id=case.run_id)
    assert result.finished and result.verification.status == "diagnostic_before_phase1"
    assert result.report and not result.delivery.points and not case.calls
    prior = hashes(case.folder, ("pareto_front.json", "report.md"))
    SearchRecord(case.folder).update({"stop_rule": None})
    reopened = workflow.finish_nominal_search(
        case.folder, run_id=case.run_id, evaluator=case
    )
    assert not reopened.finished and reopened.verification.status == "search_incomplete"
    assert reopened.report is reopened.delivery is None
    assert not any(
        "estimate class" in note.casefold() for note in reopened.source_notes
    )
    assert not case.calls and hashes(case.folder, prior) == prior


def test_weight_only_cli_uses_named_c0_snapshot_for_legacy_record(stored, monkeypatch):
    # amendment 38, 38.2 (ii): the bench costing is registered before the record is made, as a
    # bench search registers it before its first row, so that the command, whose fresh process
    # starts with no costing registered, must load the bench report's modules before its first
    # identity, in any order of the tests (E1's search label comes from the costing registered
    # in the process: amendment 19, 19.3, D2). The file's fixture registers it too; this line
    # keeps the test's own point wherever the test runs.
    from sketch2sim.optim import metrics_engine  # noqa: F401  (registers on its first import)

    case = stored(count=2)
    old = SearchRecord(case.folder).data
    write_json_atomic(
        case.folder / "search.json",
        {k: v for k, v in old.items() if k not in case.search_identity.as_dict()},
    )
    result = workflow.finish_nominal_search(
        case.folder, run_id=case.run_id, evaluator=case
    )
    assert result.finished and len(case.calls) == 2
    receipts = case.folder / "report_evidence" / "w9" / "reports"
    (receipt,) = receipts.iterdir()
    first_matrix = receipt.read_bytes()
    assert hashlib.sha256(first_matrix).hexdigest() == receipt.stem
    assert json.loads(first_matrix)["search_id"] == case.search_identity.search_id
    later = copy.deepcopy(case.settings)
    weights = later["run"]["weights"]
    weights["co2e_kg_t"]["value"] = 8.0
    later["run"]["answers_file"]["value"] = "answers.json"
    later["sha256"] = settings_sha256(later)
    case.register_settings(later, "presentation")
    source = hashes(case.folder)
    monkeypatch.setenv("PYTHONDONTWRITEBYTECODE", "1")
    # An isolated subprocess has no E1 port. Only the module's positional folder and
    # --run-id are supplied; the cwd stays the project root, as in the documented command.
    command = [
        sys.executable,
        "-B",
        "-m",
        "sketch2sim.optim.pareto_run",
        str(case.folder),
        "--run-id",
        "presentation",
    ]
    completed = subprocess.run(
        command, capture_output=True, text=True, timeout=90, check=False
    )
    assert completed.returncode == 0, completed.stderr
    summary = json.loads(completed.stdout)
    assert summary["finished"] and summary["verified_points"] == 2
    assert "Unused answers unavailable" in " ".join(summary["source_notes"])
    assert "Unused answers\n\nunavailable" in Path(summary["report"]).read_text(
        encoding="utf-8"
    )
    selected = json.loads(
        (case.folder / "pareto_front.json").read_text(encoding="utf-8")
    )
    assert selected["selection"]["weights"]["co2e_kg_t"] == 8.0
    assert receipt.read_bytes() == first_matrix
    assert hashes(case.folder) == source


def test_missing_f2_source_retains_verified_f1_and_retries(stored):
    case = stored()
    basis = case.run_folder.path / "design_basis.json"
    data = basis.read_bytes()
    basis.unlink()
    outcome = workflow.finish_nominal_search(
        case.folder, run_id=case.run_id, evaluator=case
    )
    assert not outcome.finished and outcome.report is None
    assert (
        len(outcome.delivery.points) == 1
        and (case.folder / "pareto_front.json").exists()
    )
    assert any("design_basis.json" in note for note in outcome.source_notes)
    assert not any("estimate class" in note.casefold() for note in outcome.source_notes)
    evidence = hashes(case.folder)
    basis.write_bytes(data)
    result = workflow.finish_nominal_search(case.folder, run_id=case.run_id)
    assert result.finished and len(case.calls) == 1
    assert hashes(case.folder) == evidence


def test_malformed_or_missing_c0_cannot_verify(stored):
    case = stored(budget=1)
    with pytest.raises(ValueError, match="C0 invocation"):
        workflow.finish_nominal_search(case.folder, run_id="no-such-id", evaluator=case)
    case.register_settings(case.settings, "other-search")
    case.run_folder.run_id = "other-search"
    case.run_folder.update_invocation(search_id="f" * 64)
    with pytest.raises(ValueError, match="different search"):
        workflow.finish_nominal_search(case.folder, run_id="other-search")
    damaged = copy.deepcopy(case.settings)
    damaged["run"]["weights"]["capex_MUSD"]["value"] = 170.0
    write_json_atomic(case.run_folder.state_path(case.settings_sha256), damaged)
    with pytest.raises(ValueError, match="sha256|hash|digest|settings"):
        workflow.finish_nominal_search(case.folder, run_id=case.run_id, evaluator=case)
    assert not (case.folder / "pareto_front.json").exists() and not case.calls


def test_reads_d12_edits_from_the_producing_base_only(stored, monkeypatch):
    raw = json.loads((FIXTURES / "spec_manifest.json").read_text(encoding="utf-8"))
    final = assemble(raw, {"synthetic_completion": True})
    before = copy.deepcopy(final)
    unit_id = "P-101A/B"
    before["units"][unit_id]["specs"]["product_pressure"]["value"] = 2550.0
    before["manifest_sha256"] = workflow.manifest_sha256(before)
    monkeypatch.setattr(nominal_standin, "SHA", final["manifest_sha256"])
    key = "a" * 64
    case = stored(
        budget=1,
        earlier_base={
            "base_key": key,
            "base_case_id": "bc-original",
            "manifest_sha256": before["manifest_sha256"],
        },
    )
    case.run_folder.run_id = case.run_id
    case.run_folder.update_invocation(
        base_key=key,
        base_case_id=case.base_case_id,
        manifest_sha256=final["manifest_sha256"],
        search_id=case.search_identity.search_id,
        m2={
            "purpose": "search",
            "base_case_id": case.base_case_id,
            "search_id": case.search_identity.search_id,
            "manifest_sha256": final["manifest_sha256"],
            "settings_sha256": case.settings_sha256,
            "stop_rule": "solve_budget",
            "disposition": "complete",
            "incomplete_subproblems": [],
            **_source_pins(case),
        },
    )
    folder = case.run_folder.path / "base" / key
    folder.mkdir(parents=True)
    write_json_atomic(folder / "spec_manifest.json", final)
    passed = {
        "edit_id": "e-002",
        "author": "D1.2",
        "op": "pressure",
        "base_case_id": "bc-original",
        "manifest_sha256": before["manifest_sha256"],
        "target": {"unit_id": unit_id, "member": "specs.product_pressure"},
        "old": 2550.0,
        "new": 2580.0,
        "guard": {"bound_class_touched": None, "hard_bound_violated": False},
        "reason": "synthetic discharge pressure correction",
        "outcome": "pass",
    }
    failed = {**passed, "edit_id": "e-001", "new": 2560.0, "outcome": "fail"}
    bad_proposals = [
        {**failed, "edit_id": f"bad-number-{i}", "new": value}
        for i, value in enumerate(("a pressure", True, None, {"unexpected": 2560.0}))
    ]
    invalid = [
        {**passed, "edit_id": "bad-op", "op": "change-anything"},
        {
            **passed,
            "edit_id": "bad-target",
            "target": {"unit_id": unit_id, "member": "hysys_name"},
        },
        {**passed, "edit_id": "foreign", "base_case_id": "bc-foreign"},
        {**passed, "edit_id": "bad-guard", "guard": {"hard_bound_violated": False}},
        {**passed, "edit_id": "bad-prior", "manifest_sha256": final["manifest_sha256"]},
    ]
    editfile = folder / "spec_edits.jsonl"
    editfile.write_text(
        "".join(
            json.dumps(row) + "\n" for row in (failed, *bad_proposals, passed, *invalid)
        )
        + "{",
        encoding="utf-8",
    )
    (case.folder / "spec_edits.jsonl").write_text(
        '{"author":"G3","reason":"different producer"}\n', encoding="utf-8"
    )
    result = workflow.finish_nominal_search(case.folder, run_id=case.run_id)
    assert result.finished
    report = result.report.report.read_text(encoding="utf-8")
    assert (
        "synthetic discharge pressure correction" in report
        and "different producer" not in report
    )
    assert (
        "D1.1 recorded a pass" in report and "D1.1 recorded a failed attempt" in report
    )
    assert report.count("unverified record") == len(bad_proposals) + len(invalid) + 1
    assert report.count("D1.1 recorded a failed attempt") == 1
    assert sum(
        "numeric old and proposed values" in note for note in result.source_notes
    ) == len(bad_proposals)
    assert any("unfinished D1.2 edit" in note for note in result.source_notes)
    assert any("closed repair menu" in note for note in result.source_notes)
    assert any("not linked" in note for note in result.source_notes)
    prior_report = result.report.report.read_bytes()
    editfile.write_text(json.dumps(passed) + "\n", encoding="utf-8")
    from sketch2sim.optim import nominal_report

    replace = nominal_report.os.replace

    def reattribute_after_report(source, destination):
        replace(source, destination)
        if (
            Path(destination) == result.report.report
            and Path(source).name == "report.md.new"
        ):
            case.run_folder.run_id = "d12-original"
            case.run_folder.update_invocation(base_case_id="unrelated-base")

    with monkeypatch.context() as patch:
        patch.setattr(nominal_report.os, "replace", reattribute_after_report)
        with pytest.raises(workflow.StoredRunError, match="earlier D1.2 edits changed"):
            workflow.finish_nominal_search(case.folder, run_id=case.run_id)
    assert result.report.report.read_bytes() == prior_report
    case.run_folder.run_id = "d12-original"
    case.run_folder.update_invocation(base_case_id="bc-original")
    editfile.write_bytes(b"")
    clean = workflow.finish_nominal_search(case.folder, run_id=case.run_id)
    assert (
        "D1.2 specification edits\n\nNone recorded."
        in clean.report.report.read_text(encoding="utf-8")
    )


def _source_pins(case):
    d1_id = "inert-d1-prior"
    base = case.run_folder.path / "d1" / d1_id / "base.hsc"
    base.parent.mkdir(parents=True)
    base.write_bytes(b"inert fixture for a prior D1 base; no simulator output")
    result = {
        "d1_run_id": d1_id,
        "base_sha256": hashlib.sha256(base.read_bytes()).hexdigest(),
    }
    for field in ("design_basis", "modelling_register"):
        path = case.run_folder.path / f"{field}.json"
        result[field + "_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
        result[field + "_path"] = str(path)
    return result


def _record_m2_sources(case, pins):
    original_receipt = {
        "purpose": "search",
        "disposition": "complete",
        "stop_rule": case.record.get("stop_rule"),
        "paid_before": 0,
        "paid_after": case.ledger.search_row_count(),
        "paid_this_invocation": case.ledger.search_row_count(),
        "incomplete_subproblems": [],
        "base_case_id": case.base_case_id,
        "search_id": case.search_identity.search_id,
        "manifest_sha256": case.search_identity.manifest_sha256,
        "settings_sha256": case.settings_sha256,
        **pins,
    }
    case.run_folder.run_id = case.run_id
    case.run_folder.update_invocation(m2=original_receipt)


def test_changed_stop_limits_require_e3_before_paid_or_stored_work(stored):
    case = stored()
    later = copy.deepcopy(case.settings)
    later["optimizer"]["solve_budget"]["value"] += 1
    later["sha256"] = settings_sha256(later)
    case.register_settings(later, "increased-budget")
    prior = hashes(case.folder)
    with pytest.raises(workflow.StoredRunError, match="E3 must re-enter"):
        workflow.finish_nominal_search(case.folder, run_id="increased-budget")
    with pytest.raises(workflow.StoredRunError, match="different C0 invocation"):
        workflow.finish_nominal_search(
            case.folder, run_id="increased-budget", evaluator=case
        )
    assert not case.calls and not (case.folder / "pareto_front.json").exists()
    assert hashes(case.folder) == prior


def test_missing_verified_e2_costs_preserve_independent_membership(stored):
    case = stored(costed=False)
    outcome = workflow.finish_nominal_search(
        case.folder, run_id=case.run_id, evaluator=case
    )
    assert (
        outcome.verification.status == "verified_front"
        and len(outcome.verification.front) == 1
    )
    assert outcome.delivery is outcome.report is None
    assert not outcome.finished and not (case.folder / "pareto_front.json").exists()
    assert {"capex_by_unit_MUSD", "prices_used"} <= {
        note.split("e2_breakdown.", 1)[1].split(" ", 1)[0]
        for note in outcome.source_notes
    }
    evidence = hashes(case.folder)
    repeated = workflow.finish_nominal_search(case.folder, run_id=case.run_id)
    assert repeated.source_notes == outcome.source_notes
    assert len(case.calls) == 1 and hashes(case.folder) == evidence


def test_interrupted_f2_report_can_be_retried_from_the_same_costed_ledger(
    stored, monkeypatch
):
    case = stored()
    # The normal F2 publisher stages a bundle and replaces its files in order.
    # Fail on report.md, after the earlier target files have been installed.
    from sketch2sim.optim import nominal_report

    replace = nominal_report.os.replace
    report = case.folder / "report.md"

    def busy_report(source, destination):
        if Path(destination) == report and Path(source).name == "report.md.new":
            raise PermissionError("inert publication failure")
        return replace(source, destination)

    with monkeypatch.context() as patch:
        patch.setattr(nominal_report.os, "replace", busy_report)
        with pytest.raises(PermissionError, match="inert publication failure"):
            workflow.finish_nominal_search(
                case.folder, run_id=case.run_id, evaluator=case
            )
    assert (case.folder / "pareto_front.json").is_file() and not report.exists()
    assert not (case.folder / "basis_sheet.md").exists()
    evidence = hashes(case.folder)
    outcome = workflow.finish_nominal_search(case.folder, run_id=case.run_id)
    assert outcome.finished and outcome.report.report == report
    assert len(case.calls) == 1 and hashes(case.folder) == evidence


def test_stop_reclosed_between_discovery_and_verification_cannot_charge(
    stored, monkeypatch
):
    case = stored()
    real_verify = workflow.verify_front
    paid = len(case.ledger.rows)
    old_source = case.ledger.path.read_bytes()

    def reclose(record, variables, settings, **args):
        changed = copy.deepcopy(case.settings)
        changed["optimizer"]["solve_budget"]["value"] -= 1
        changed["sha256"] = settings_sha256(changed)
        case.register_settings(changed, "reclosed-budget")
        current = case.design_inputs()
        current.update(
            settings=workflow.optimizer_settings(changed),
            settings_sha256=changed["sha256"],
            record=SearchRecord(case.folder),
        )
        stopped = nominal_standin.loop.run_search(
            case.evaluate,
            lambda: case.ledger.rows,
            **current,
            search_identity=case.search_identity,
        )
        assert stopped.stop_rule == nominal_standin.loop.STOP_BUDGET
        case.run_folder.run_id = "reclosed-budget"
        case.run_folder.update_invocation(
            base_case_id=case.base_case_id,
            search_id=case.search_identity.search_id,
            m2={
                "purpose": "search",
                "stop_rule": stopped.stop_rule,
                "disposition": "complete",
                "paid_before": case.ledger.search_row_count(),
                "paid_after": case.ledger.search_row_count(),
                "paid_this_invocation": 0,
                "incomplete_subproblems": [],
                "base_case_id": case.base_case_id,
                "search_id": case.search_identity.search_id,
                "settings_sha256": changed["sha256"],
            },
        )
        assert (
            SearchRecord(case.folder).get("stop_limits") != args["expected_stop_limits"]
        )
        return real_verify(record, variables, settings, **args)

    monkeypatch.setattr(workflow, "verify_front", reclose)
    with pytest.raises(ValueError, match="stop limits"):
        workflow.finish_nominal_search(case.folder, run_id=case.run_id, evaluator=case)
    assert not case.calls and len(case.ledger.rows) == paid
    assert (
        case.ledger.path.read_bytes() == old_source
        and not (case.folder / "pareto_front.json").exists()
    )


def test_concurrent_c0_registration_and_paid_completion_survive(stored, monkeypatch):
    from concurrent.futures import ThreadPoolExecutor

    from sketch2sim.optim.run_folder import RunFolder

    case = stored()
    _record_m2_sources(case, _source_pins(case))
    other = RunFolder(case.run_folder.path.parent, case.run_folder.run_name)
    evaluate = case.evaluate

    def finish_other_invocation():
        workbook = b"inert concurrent C0"
        other.begin_invocation(
            inputs={},
            workbook_bytes=workbook,
            workbook_sha256=hashlib.sha256(workbook).hexdigest(),
            loader_version="concurrency test",
            run_id="other-c0",
        )
        other.write_settings(case.settings)
        other.update_invocation(settings_sha256=case.settings_sha256)
        other.update_invocation(ended="concurrent paid completion")

    def concurrent(request):
        with ThreadPoolExecutor(max_workers=1) as pool:
            writer = pool.submit(finish_other_invocation)
            observed = evaluate(request)
            writer.result(timeout=15)
        return observed

    monkeypatch.setattr(case, "evaluate", concurrent)
    result = workflow.finish_nominal_search(
        case.folder, run_id=case.run_id, evaluator=case
    )
    assert result.finished and len(case.calls) == 1
    entries = {v["run_id"]: v for v in other.read_manifest()["invocations"]}
    assert entries["other-c0"]["ended"] == "concurrent paid completion"
    assert entries[case.run_id]["settings_sha256"] == case.settings_sha256


def test_selected_c0_that_changes_during_delivery_is_detected(stored, monkeypatch):
    case = stored(budget=1)
    case.register_settings(case.settings, "present")
    changed = copy.deepcopy(case.settings)
    changed["run"]["weights"]["co2e_kg_t"]["value"] = 6.0
    changed["sha256"] = settings_sha256(changed)
    case.register_settings(changed, "alternate")
    write = workflow.write_front

    def change_selected(*args, **kwargs):
        result = write(*args, **kwargs)
        case.run_folder.run_id = "present"
        case.run_folder.update_invocation(settings_sha256=changed["sha256"])
        return result

    monkeypatch.setattr(workflow, "write_front", change_selected)
    with pytest.raises(ValueError, match="named C0 invocation changed"):
        workflow.finish_nominal_search(case.folder, run_id="present")
    assert (case.folder / "pareto_front.json").is_file() and not (
        case.folder / "report.md"
    ).exists()


@pytest.mark.parametrize(
    ("prior_report", "later_scoped"), [(True, True), (False, True), (False, False)]
)
def test_newer_root_basis_cannot_replace_historical_case(
    stored, prior_report, later_scoped
):
    case = stored(budget=1)
    if prior_report:
        original = workflow.finish_nominal_search(case.folder, run_id=case.run_id)
        assert original.finished
    path = case.run_folder.path / "design_basis.json"
    basis = json.loads(path.read_text(encoding="utf-8"))
    basis["property_package"]["note"] = "EXCLUSIVELY THE LATER PHYSICAL BASIS"
    write_json_atomic(path, basis)
    path = case.run_folder.path / "modelling_register.json"
    register = json.loads(path.read_text(encoding="utf-8"))
    register["entries"][0]["statement"] = "EXCLUSIVELY THE LATER REGISTER"
    write_json_atomic(path, register)
    case.register_settings(case.settings, "later-base")
    case.run_folder.run_id = "later-base"
    if later_scoped:
        case.run_folder.update_invocation(
            base_case_id="bc-different", manifest_sha256="c" * 64, search_id="d" * 64
        )
    else:
        case.run_folder.update_invocation(
            ended="later completion with unclassified physical scope"
        )
    result = workflow.finish_nominal_search(case.folder, run_id=case.run_id)
    assert result.delivery and not case.calls
    if prior_report:
        assert result.finished
        report = result.report.report.read_text(encoding="utf-8")
        assert "EXCLUSIVELY THE LATER" not in report
        assert workflow.report_status(case.folder).status == "current"
    else:
        assert not result.finished and result.report is None
        assert all(
            any(name in note for note in result.source_notes)
            for name in ("design_basis.json", "modelling_register.json")
        )


def test_interrupted_weight_rerender_identifies_old_report_and_realigns(
    stored, monkeypatch
):
    from sketch2sim.optim import nominal_report

    case = stored(count=2)
    first = workflow.finish_nominal_search(
        case.folder, run_id=case.run_id, evaluator=case
    )
    assert first.finished and len(case.calls) == 2
    status_a = workflow.report_status(case.folder)
    assert status_a.status == "current"
    content_a = first.report.report.read_bytes()
    source = hashes(case.folder)
    changed = copy.deepcopy(case.settings)
    changed["run"]["weights"]["co2e_kg_t"]["value"] = 8.0
    changed["sha256"] = settings_sha256(changed)
    case.register_settings(changed, "weights-b")
    replace = nominal_report.os.replace

    def busy(source, destination):
        if (
            Path(destination) == first.report.report
            and Path(source).name == "report.md.new"
        ):
            raise PermissionError("inert weight-B failure")
        return replace(source, destination)

    with monkeypatch.context() as patch:
        patch.setattr(nominal_report.os, "replace", busy)
        with pytest.raises(PermissionError, match="weight-B"):
            workflow.finish_nominal_search(case.folder, run_id="weights-b")
    mixed = workflow.report_status(case.folder, presentation_run_id="weights-b")
    assert (
        mixed.status == "stale" and mixed.report_front_sha256 == status_a.front_sha256
    )
    assert mixed.front_sha256 != mixed.report_front_sha256
    assert first.report.report.read_bytes() == content_a
    restored = workflow.finish_nominal_search(case.folder, run_id="weights-b")
    aligned = workflow.report_status(case.folder, presentation_run_id="weights-b")
    assert restored.finished and aligned.status == "current"
    assert aligned.front_sha256 == aligned.report_front_sha256 == mixed.front_sha256
    assert len(case.calls) == 2 and hashes(case.folder) == source


def test_first_historical_report_uses_checked_m2_source_paths(stored):
    case = stored(budget=1)
    directory = case.run_folder.path.parent / "d1-producer-inputs"
    directory.mkdir()
    pins = _source_pins(case)
    for field in ("design_basis", "modelling_register"):
        path = case.run_folder.path / f"{field}.json"
        historic = directory / path.name
        shutil.copyfile(path, historic)
        pins[field + "_path"] = str(historic)
        later = json.loads(path.read_text(encoding="utf-8"))
        if field == "design_basis":
            later["property_package"]["note"] = "LATER ROOT FLUID MODEL"
        else:
            later["entries"][0]["statement"] = "LATER ROOT REGISTER"
        write_json_atomic(path, later)
    _record_m2_sources(case, pins)
    case.register_settings(case.settings, "later-base")
    case.run_folder.run_id = "later-base"
    case.run_folder.update_invocation(
        base_case_id="other", manifest_sha256="c" * 64, search_id="d" * 64
    )
    result = workflow.finish_nominal_search(case.folder, run_id=case.run_id)
    assert result.finished and not case.calls
    assert "LATER ROOT" not in result.report.report.read_text(encoding="utf-8")
    saved = json.loads(
        (case.folder / "report_evidence" / "nominal_report.json").read_text(
            encoding="utf-8"
        )
    )["generation"]
    source = (
        case.folder
        / "report_evidence"
        / "f2"
        / "sources"
        / (saved["source_sha256"] + ".json")
    )
    documents = json.loads(source.read_text(encoding="utf-8"))["documents"]
    assert all(
        documents[field + ".json"]["sha256"] == pins[field + "_sha256"]
        for field in ("design_basis", "modelling_register")
    )


def test_old_report_keeps_its_front_identity_when_source_archive_is_unavailable(stored):
    from sketch2sim.optim.nominal_report import ReportError

    case = stored(budget=1)
    first = workflow.finish_nominal_search(case.folder, run_id=case.run_id)
    receipt = case.folder / "report_evidence" / "nominal_report.json"
    original = json.loads(receipt.read_bytes())["generation"]
    raw_source = (
        case.folder
        / "report_evidence"
        / "f2"
        / "sources"
        / (original["source_sha256"] + ".json")
    )
    retained = raw_source.read_bytes()
    raw_source.unlink()
    for name in ("design_basis.json", "modelling_register.json"):
        (case.run_folder.path / name).unlink()
    later = copy.deepcopy(case.settings)
    later["run"]["weights"]["co2e_kg_t"]["value"] = 9.0
    later["sha256"] = settings_sha256(later)
    case.register_settings(later, "missing-sources")
    with pytest.raises(ReportError, match="original report inputs"):
        workflow.finish_nominal_search(case.folder, run_id="missing-sources")
    assert (
        workflow.report_status(
            case.folder, presentation_run_id="missing-sources"
        ).status
        == "unverified"
    )
    assert original["front_sha256"] in first.report.report.read_text(encoding="utf-8")
    assert (
        json.loads(receipt.read_bytes())["generation"]["front_sha256"]
        == original["front_sha256"]
    )
    assert (
        hashlib.sha256((case.folder / "pareto_front.json").read_bytes()).hexdigest()
        != original["front_sha256"]
    )
    raw_source.write_bytes(retained)
    complete = workflow.finish_nominal_search(case.folder, run_id="missing-sources")
    assert complete.finished and not case.calls
    assert (
        workflow.report_status(
            case.folder, presentation_run_id="missing-sources"
        ).status
        == "current"
    )


def test_d12_stage_count_uses_the_declared_typed_column_member(stored, monkeypatch):
    raw = json.loads((FIXTURES / "spec_manifest.json").read_text(encoding="utf-8"))
    final = assemble(raw, {"synthetic_completion": True})
    before = copy.deepcopy(final)
    old = {"stages": 30, "feed_stage": 15}
    new = {"stages": 25, "feed_stage": 12}
    for member, value in old.items():
        before["units"]["T-101"][member]["value"] = value
    before["manifest_sha256"] = workflow.manifest_sha256(before)
    monkeypatch.setattr(nominal_standin, "SHA", final["manifest_sha256"])
    original_parse = nominal_standin.parse_variables
    structural = nominal_standin.cs4_json()["structural_tier"][0]
    assert structural["id"] == "T101_N"
    structural.update(lower=15, upper=45, initial=25)

    def with_structural_bounds(source):
        return original_parse({**source, "structural_tier": [structural]})

    monkeypatch.setattr(nominal_standin, "parse_variables", with_structural_bounds)
    key = "b" * 64
    case = stored(
        budget=1,
        earlier_base={
            "base_key": key,
            "base_case_id": "bc-earlier-column",
            "manifest_sha256": before["manifest_sha256"],
        },
    )
    case.run_folder.run_id = case.run_id
    case.run_folder.update_invocation(
        base_key=key,
        base_case_id=case.base_case_id,
        search_id=case.search_identity.search_id,
        manifest_sha256=final["manifest_sha256"],
    )
    build = case.run_folder.path / "base" / key
    build.mkdir(parents=True)
    write_json_atomic(build / "spec_manifest.json", final)
    recorded = {
        "edit_id": "column-stages",
        "author": "D1.2",
        "op": "stage_count",
        "base_case_id": "bc-earlier-column",
        "manifest_sha256": before["manifest_sha256"],
        "target": {"unit_id": "T-101", "member": "stages"},
        "old": old,
        "new": new,
        "guard": {
            "bound_class_touched": None,
            "hard_bound_violated": False,
            "structural_bounds_kept": "15 <= 25 <= 45 (T101_N)",
        },
        "reason": "Synthetic change to the column tray count and feed location.",
        "outcome": "pass",
    }
    foreign_targets = (
        {"unit_id": "T-101", "member": "not_present.stages"},
        {"unit_id": "T-101", "member": "pressures.stages"},
        {"unit_id": "P-101A/B", "member": "stages"},
        {"stream_id": next(iter(final["streams"])), "member": "stages"},
    )
    rows = [
        recorded,
        *(
            {**recorded, "edit_id": f"not-column-stages-{i}", "target": target}
            for i, target in enumerate(foreign_targets)
        ),
    ]
    (build / "spec_edits.jsonl").write_text(
        "".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8"
    )
    outcome = workflow.finish_nominal_search(case.folder, run_id=case.run_id)
    assert outcome.finished and not case.calls
    report = outcome.report.report.read_text(encoding="utf-8")
    assert report.count("D1.1 recorded a pass") == 1
    assert report.count("unverified record") == len(foreign_targets)
    assert not any("D1.2 line 1 unverified" in note for note in outcome.source_notes)
    assert all(
        any(
            f"D1.2 line {line} unverified" in note and "column's stages member" in note
            for note in outcome.source_notes
        )
        for line in range(2, len(rows) + 1)
    )
