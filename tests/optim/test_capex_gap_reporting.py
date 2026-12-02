"""C3.1, W9, F2 and stopped reports for a cost limitation in the source search."""

import hashlib
import json
import shutil
from copy import deepcopy

import pytest

from sketch2sim.optim import (
    basis_check,
    nominal_report,
    register,
    scenario_evidence,
    scenario_run,
)
from sketch2sim.optim.design_basis import parse_design_basis
from sketch2sim.optim.settings import TEMPLATE_PATH, load_settings, settings_sha256
from tests.optim import test_completion_run as d0
from tests.optim import test_scenario_run as w9_examples
from tests.optim.conftest import fill_run
from tests.optim.fake_hysys import no_real_hysys  # noqa: F401
from tests.optim.test_nominal_report import FIX, ReportSearch

from .a_s2_helpers import BENCH_WORKBOOK  # part P12b: cs4's rows, bench input


def gap(key="catalyst_replacement"):
    statements = {
        "catalyst_replacement": "Periodic catalyst replacement has no price in the costing basis.",
        "hot_wall": "The vessel pressure fit omits the hot-wall correction.",
        "shell_allowance": "The nominal shell omits the heads, supports and interbed quench space.",
    }
    return {
        "id": f"costing_gap:R-101:{key}",
        "class": "costing_gap",
        "object": "R-101",
        "statement": statements[key],
        "source": "cs4 frozen costing basis, tested example",
        "alternatives": [],
    }


def fixture_json(name):
    return json.loads((FIX / name).read_bytes())


def test_report_only_register_and_existing_checks(tmp_path):
    original = fixture_json("modelling_register.json")
    entries = original["entries"]
    keys = ("catalyst_replacement", "hot_wall", "shell_allowance")
    data = {"entries": [*entries, *(gap(key) for key in keys)]}
    path = tmp_path / "modelling_register.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    parsed = register.load_register(path)
    basis = parse_design_basis(fixture_json("design_basis.json"))
    beds = {"R-101": {"R-101 Bed 1": 1, "R-101 Bed 2": 1}}
    old = basis_check.validate(
        basis, register.parse_register(original), void_fractions=beds
    ).as_json()
    now = basis_check.validate(basis, parsed, void_fractions=beds).as_json()
    assert len(register.CLASSES) == 4 and len(register.TRIGGERS) == 5
    assert now["verdict"] == old["verdict"]
    for key in keys:
        (check,) = now["checks"].pop(gap(key)["id"])
        assert check == {
            "trigger": None,
            "status": "passed",
            "found": "no trigger of C3.1 concerns this entry",
        }
        entry = {**gap(key), "check": [check]}
        assert (
            register.parse_register({"entries": [entry]}).entries[0].check[0].status
            == "passed"
        )
    assert now == old
    before = scenario_evidence.scenario_variants(original)
    after = scenario_evidence.scenario_variants(data)
    assert len(before) == len(after) > 0
    for a, b in zip(before, after, strict=True):
        assert a["key"] != b["key"]
        assert {k: v for k, v in a.items() if k not in ("key", "register_sha256")} == {
            k: v for k, v in b.items() if k not in ("key", "register_sha256")
        }
    assert scenario_evidence.scenario_variants({"entries": [gap()]}) == []


@pytest.mark.parametrize(
    "overrides",
    [
        {"id": "costing_gap:V-102:hot_wall"},
        {"id": "costing_gap:R-101:"},
        {"object": " "},
        {"alternatives": None},
        {"class": "uncertain_physics"},
        {"statement": " "},
        {"source": ""},
        {"alternatives": [{"statement": "replace catalyst", "needs": "E2"}]},
        {"invariant": "measured temperature"},
        {
            "reference_gap": {
                "quantity": "duty",
                "model": "9",
                "reference": "10",
                "label": "unexplained",
            }
        },
        {
            "decision": {
                "kind": "accept",
                "trigger": "invariant_failed",
                "fields": ["term"],
                "reason": "irrelevant",
                "provenance": "user",
            }
        },
        {
            "check": [
                {
                    "trigger": "invariant_failed",
                    "status": "unknown",
                    "found": "unreadable",
                }
            ]
        },
        {
            "check": [
                {
                    "trigger": None,
                    "status": "not_checked",
                    "found": "missing process cost",
                }
            ]
        },
        {"check": []},
    ],
)
def test_malformed_cost_limitations_cannot_produce_a_check_or_scenario(overrides):
    data = {"entries": [{**gap(), **overrides}]}
    with pytest.raises(register.RegisterError):
        register.parse_register(data)
    with pytest.raises(register.RegisterError):
        scenario_evidence.scenario_variants(data)


def test_duplicate_cost_limitations_are_rejected_by_the_register_and_w9():
    duplicate = {"entries": [gap(), gap()]}
    with pytest.raises(register.RegisterError):
        register.parse_register(duplicate)
    with pytest.raises(register.RegisterError):
        scenario_evidence.scenario_variants(duplicate)


def resolved_settings(tmp_path):
    template = tmp_path / "settings.xlsx"
    shutil.copyfile(BENCH_WORKBOOK, template)
    resolved = load_settings(fill_run(template)).data
    resolved["sha256"] = settings_sha256(resolved)
    return resolved


@pytest.fixture
def search(tmp_path):
    return ReportSearch(tmp_path, resolved_settings(tmp_path), 1)


def freeze_original_register(case, data, *, raw=None):
    """Give the fake producing M2 invocation its ordinary raw input path and digest."""
    root = case.folder.parent.parent
    path = root / "producing-inputs" / "modelling_register.json"
    path.parent.mkdir(exist_ok=True)
    if raw is None:
        raw = json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8") + b"\n"
    assert json.loads(raw) == data
    path.write_bytes(raw)
    run = nominal_report.RunFolder(root.parent, root.name)
    manifest = run.read_manifest()
    base = next(row for row in case.verification.rows if row["origin"] == "base")
    entry = next(
        row for row in manifest["invocations"] if row["run_id"] == base["run_id"]
    )
    paid = sum(
        row["origin"] in nominal_report.SEARCH_ORIGINS for row in case.verification.rows
    )
    entry.setdefault("m2", {}).update(
        purpose="search",
        disposition="complete",
        stop_rule=case.rec.get("stop_rule"),
        paid_before=0,
        paid_after=paid,
        paid_this_invocation=paid,
        d1_run_id="verified-synthetic-d1",
        base_sha256=hashlib.sha256(b"synthetic closed base").hexdigest(),
        settings_sha256=case.settings["sha256"],
        search_id=case.identity.search_id,
        base_case_id=case.verification.base_case_id,
        manifest_sha256=case.identity.manifest_sha256,
        modelling_register_path=str(path),
        modelling_register_sha256=hashlib.sha256(raw).hexdigest(),
    )
    run.manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    return path, hashlib.sha256(raw).hexdigest()


def test_f2_and_w9_identify_the_same_search_register_and_replay_it(search):
    case = search
    data = deepcopy(case.register)
    data["entries"].extend([gap(), gap("hot_wall"), gap("shell_allowance")])
    beds = next(
        e for e in data["entries"] if e["id"] == "representation:R-101:two_beds"
    )
    beds["statement"] += " The imposed 50 kPa drop lacks independent verification."
    beds["source"] += " Synthetic frozen study pressure profile."
    path, pin = freeze_original_register(case, data)
    identity = {"path": str(path), "sha256": pin}
    ledger = case.folder / "evaluations.jsonl"
    before = ledger.read_bytes()

    archive_copy = path.parent.parent / "backup" / path.name
    archive_copy.parent.mkdir()
    archive_copy.write_bytes(path.read_bytes())
    from_copy = nominal_report.bind_report_sources(
        case.folder,
        case.verification,
        source_paths={"register": archive_copy},
        required_documents=(path.name,),
    )
    assert from_copy.register_origin == identity
    assert from_copy.observed_paths[path.name] == archive_copy
    outputs = case.render(register=data)
    first = outputs.report.read_bytes()
    for view in (outputs.report, outputs.basis_sheet):
        text = view.read_text(encoding="utf-8")
        assert "Costing limitations" in text
        assert gap()["statement"] in text and gap("hot_wall")["statement"] in text
        assert gap()["source"] in text and pin in text
        assert gap("shell_allowance")["statement"] in text
        assert "The imposed 50 kPa drop lacks independent verification." in text
        assert "Synthetic frozen study pressure profile." in text
    bound = nominal_report.bind_report_sources(case.folder, case.verification)
    assert bound.register_origin == identity
    assert bound.binding["search_id"] == case.identity.search_id
    outcome = scenario_run.run_scenarios(case.folder, case.delivery)
    assert outcome.matrix["custody"]["source_register"] == identity
    assert (
        json.loads(outcome.receipt.read_bytes())["custody"]["source_register"]
        == identity
    )
    batch = json.loads(outcome.batch_receipt.read_bytes())
    plan = outcome.batch_receipt.parents[1] / "plans" / (batch["plan_sha256"] + ".json")
    assert json.loads(plan.read_bytes())["register_path"] == str(path)
    assert all(
        not v["entry_id"].startswith("costing_gap:") for v in outcome.matrix["variants"]
    )

    later = deepcopy(data)
    later["entries"][-1]["statement"] = (
        "Later limitations must not replace the original search."
    )
    path.write_text(json.dumps(later), encoding="utf-8")
    (case.folder.parent.parent / path.name).write_text(
        json.dumps(later), encoding="utf-8"
    )
    with pytest.raises(nominal_report.ReportError, match="bound modelling_register"):
        case.render(register=later)
    with pytest.raises(nominal_report.ReportError, match="lacks matching"):
        nominal_report.bind_report_sources(
            case.folder,
            case.verification,
            source_paths={"register": path},
            required_documents=(path.name,),
        )
    assert case.render(register=None).report.read_bytes() == first
    rerun = scenario_run.run_scenarios(case.folder, case.delivery)
    assert rerun.matrix["custody"]["source_register"] == identity
    assert ledger.read_bytes() == before

    run = nominal_report.RunFolder(path.parent.parent.parent, path.parent.parent.name)
    manifest = run.read_manifest()
    source = next(
        e["m2"]
        for e in manifest["invocations"]
        if e.get("m2", {}).get("modelling_register_path") == str(path)
    )
    source["modelling_register_path"] = str(archive_copy)
    run.manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    with pytest.raises(nominal_report.ReportError, match="path disagrees"):
        case.render(register=None)
    assert outputs.report.read_bytes() == first


def test_later_gap_in_an_unpinned_run_root_cannot_establish_search_evidence(search):
    root = search.folder.parent.parent
    path = root / "modelling_register.json"
    data = deepcopy(search.register)
    data["entries"].append(gap())
    path.write_text(json.dumps(data), encoding="utf-8")
    before = (search.folder / "evaluations.jsonl").read_bytes()
    with pytest.raises(
        nominal_report.ReportSourcesUnavailable, match="originating search"
    ):
        search.render(register=data)
    with pytest.raises(
        nominal_report.ReportSourcesUnavailable, match="originating search"
    ):
        scenario_run.run_scenarios(search.folder, search.delivery)
    assert not (search.folder / "report.md").exists()
    assert (search.folder / "evaluations.jsonl").read_bytes() == before


def test_legacy_no_gap_still_reports_and_refuses_a_later_addition(search):
    outcome = search.render()
    old = outcome.report.read_bytes()
    assert b"Costing limitations" not in old
    historical = nominal_report.bind_report_sources(search.folder, search.verification)
    assert historical.register_origin["path"] is None
    assert (
        historical.register_origin["sha256"]
        == hashlib.sha256(
            (search.folder.parent.parent / "modelling_register.json").read_bytes()
        ).hexdigest()
    )
    newer = deepcopy(search.register)
    newer["entries"].append(gap())
    with pytest.raises(nominal_report.ReportError, match="bound modelling_register"):
        search.render(register=newer)
    assert outcome.report.read_bytes() == old


def test_legacy_w9_replays_a_sealed_assessment_after_a_later_gap(tmp_path, monkeypatch):
    case, (request,) = w9_examples.tray_case(
        tmp_path, resolved_settings(tmp_path), monkeypatch
    )
    original = scenario_run.run_scenarios(
        case.folder,
        case.delivery,
        packets=[request],
        time=w9_examples.allowance([request]),
    )
    batches = original.batch_receipt.parents[1]
    (scope_path,) = (batches / "register_scopes").glob("*.json")
    scope_bytes = scope_path.read_bytes()
    scope = json.loads(scope_bytes)
    plan_path = batches / "plans" / (scope["plan_sha256"] + ".json")
    plan_bytes = plan_path.read_bytes()
    assert "register_path" not in scope and "register_path" not in json.loads(
        plan_bytes
    )
    old_identity = {"path": None, "sha256": scope["register_sha256"]}
    assert original.matrix["custody"]["source_register"] == old_identity

    later = deepcopy(case.register)
    later["entries"].append(gap())
    (case.folder.parent.parent / "modelling_register.json").write_text(
        json.dumps(later), encoding="utf-8"
    )
    frontend = w9_examples.changed_weight_front(case)
    replay = scenario_run.run_scenarios(case.folder, frontend, packets=[request])
    (old_attempt,), (replayed,) = original.attempts, replay.attempts
    assert (
        replayed["status"] == "reused" and replayed["sha256"] == old_attempt["sha256"]
    )
    assert replay.matrix["custody"]["source_register"] == old_identity
    assert [v["key"] for v in original.matrix["variants"]] == [
        v["key"] for v in replay.matrix["variants"]
    ]
    assert (scope_path.read_bytes(), plan_path.read_bytes()) == (
        scope_bytes,
        plan_bytes,
    )


@pytest.fixture
def assessed_register(tmp_path, monkeypatch):
    case, (request,) = w9_examples.tray_case(
        tmp_path, resolved_settings(tmp_path), monkeypatch
    )
    original, digest = freeze_original_register(case, case.register)
    assessment = scenario_run.run_scenarios(
        case.folder,
        case.delivery,
        packets=[request],
        time=w9_examples.allowance([request]),
    )
    assert assessment.attempts[0]["detail"] == "feasible"
    assert not (case.folder / "report.md").exists()
    return case, request, original, digest, assessment


def edit_producer_register(case, path, digest):
    root = case.folder.parent.parent
    run = nominal_report.RunFolder(root.parent, root.name)
    manifest = run.read_manifest()
    source = next(
        row["m2"]
        for row in manifest["invocations"]
        if "modelling_register_path" in row.get("m2", {})
    )
    for key, value in (
        ("modelling_register_path", path),
        ("modelling_register_sha256", digest),
    ):
        if value is None:
            del source[key]
        else:
            source[key] = str(value)
    run.manifest_path.write_text(json.dumps(manifest), encoding="utf-8")


@pytest.mark.parametrize(
    "different_bytes",
    [False, True],
    ids=["same-bytes-another-path", "different-bytes-and-path"],
)
def test_w9_and_first_f2_refuse_c0_reassignment_after_a_proven_scope(
    assessed_register, different_bytes
):
    case, request, original, digest, assessment = assessed_register
    other = original.parent.parent / "other-inputs" / original.name
    other.parent.mkdir()
    data = deepcopy(case.register)
    raw = original.read_bytes()
    if different_bytes:
        data["entries"].append(gap())
        raw = json.dumps(data).encode("utf-8")
    other.write_bytes(raw)
    edit_producer_register(case, other, hashlib.sha256(raw).hexdigest())
    tree = case.folder / "report_evidence"
    before = {p: p.read_bytes() for p in tree.rglob("*.json")}
    with pytest.raises(nominal_report.ReportError, match="register"):
        scenario_run.run_scenarios(case.folder, case.delivery, packets=[request])
    with pytest.raises(nominal_report.ReportError, match="register"):
        case.render(register=data)
    assert not (case.folder / "report.md").exists()
    assert {p: p.read_bytes() for p in tree.rglob("*.json")} == before
    assert assessment.matrix["custody"]["source_register"] == {
        "path": str(original),
        "sha256": digest,
    }


@pytest.mark.parametrize("remaining_c0", ["all", "digest", "neither"])
def test_first_f2_and_w9_read_relocated_w9_register_under_its_original_identity(
    assessed_register, remaining_c0
):
    case, request, original, digest, assessment = assessed_register
    original.unlink()
    (case.folder.parent.parent / original.name).unlink()
    if remaining_c0 != "all":
        edit_producer_register(case, None, digest if remaining_c0 == "digest" else None)
    files = case.render(register=None)
    text = files.basis_sheet.read_text(encoding="utf-8")
    assert nominal_report._cell(str(original)) in text and digest in text
    bound = nominal_report.bind_report_sources(case.folder, case.verification)
    assert bound.register_origin == {"path": str(original), "sha256": digest}
    repeated = scenario_run.run_scenarios(case.folder, case.delivery, packets=[request])
    assert repeated.matrix["custody"]["source_register"] == {
        "path": str(original),
        "sha256": digest,
    }
    assert repeated.attempts[0]["sha256"] == assessment.attempts[0]["sha256"]
    assert repeated.attempts[0]["status"] == "reused"


def test_a_gap_present_at_the_original_search_survives_w9_only_recovery(
    tmp_path, monkeypatch
):
    def original_search(*args, **kwargs):
        case = ReportSearch(*args, **kwargs)
        case.register["entries"].append(gap())
        return case

    # Build the original stand-in W9 control packet from the already extended register.
    monkeypatch.setattr(w9_examples, "ReportSearch", original_search)
    case, (request,) = w9_examples.tray_case(
        tmp_path, resolved_settings(tmp_path), monkeypatch
    )
    path, digest = freeze_original_register(case, case.register)
    previous = scenario_run.run_scenarios(
        case.folder,
        case.delivery,
        packets=[request],
        time=w9_examples.allowance([request]),
    )
    assert previous.attempts[0]["detail"] == "feasible"
    assert not (case.folder / "report.md").exists()
    edit_producer_register(case, None, None)
    path.unlink()
    (case.folder.parent.parent / path.name).unlink()
    body = case.render(register=None).report.read_text(encoding="utf-8")
    assert nominal_report._cell(str(path)) in body and digest in body
    assert gap()["statement"] in body and gap()["source"] in body
    assert all(v["entry_id"] != gap()["id"] for v in previous.matrix["variants"])


def test_unrelated_w9_scope_does_not_supply_register_evidence(
    assessed_register, tmp_path
):
    case, _, _, _, assessment = assessed_register
    root = tmp_path / "separate"
    root.mkdir()
    separate = ReportSearch(root, resolved_settings(root), 2)
    assert separate.delivery.verification_sha256 != case.delivery.verification_sha256
    records = assessment.batch_receipt.parents[1] / "register_scopes"
    target = separate.folder / "report_evidence" / "w9" / "batches" / "register_scopes"
    shutil.copytree(records, target)
    data = deepcopy(separate.register)
    data["entries"].append(gap())
    path, digest = freeze_original_register(separate, data)
    result = separate.render(register=data)
    body = result.basis_sheet.read_text(encoding="utf-8")
    assert (
        gap()["statement"] in body
        and digest in body
        and nominal_report._cell(str(path)) in body
    )


def test_stopped_d0_does_not_adopt_later_register_or_guess_a_questions_file(tmp_path):
    folder, session, world, events, kwargs = d0.run(tmp_path, block=d0.bad_tears())
    (folder.path / "modelling_register.json").write_text(
        json.dumps({"entries": [gap()]}), encoding="utf-8"
    )
    result = d0.run_d0(session, **kwargs)
    assert result.outcome == "stop_b" and world.calls == [("Close", False)]
    text = result.report.read_text(encoding="utf-8")
    header, partial = text.split("## Partial basis and limitations", 1)
    assert "Stage D0 stopped under rule (b)" in header
    assert "[questions.json](questions.json)" in header
    assert "D0 did not freeze a register path or SHA-256 at this stop." in partial
    assert "Partial evidence frozen by D0" in partial
    assert gap()["statement"] not in text and gap()["source"] not in text
    evidence = next(
        item for group, item in events if group == "d0" and item.get("step") == "inputs"
    )
    missing = d0.completion_run.stop_report(
        run_name=folder.run_name,
        run_id=d0.RUN_ID,
        preflight=result.preflight,
        done={"inputs": evidence, "basis_change": None, "close": result.close},
        written="stand-in",
        questions_path=tmp_path / "questions.json",
    )
    assert "does not confirm a published questions file for this invocation" in missing
    assert "[questions.json]" not in missing
