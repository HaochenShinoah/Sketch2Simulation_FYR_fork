"""F1 on a real E1-schema ledger with inert check requests. All cases use test temp files."""

from __future__ import annotations

import copy
import json
import os
from dataclasses import asdict
from pathlib import Path

import pytest

from sketch2sim.optim import pareto_verification as f1
from sketch2sim.optim.engine import loop
from sketch2sim.optim.engine.config import OptimizerSettings, optimizer_settings
from sketch2sim.optim.engine.record import CONFIG_JSON, SearchRecord, read_json
from sketch2sim.optim.engine.reference import search_reference
from sketch2sim.optim.engine.space import SearchSpec
from sketch2sim.optim.evaluator import (
    SEARCH_ORIGINS,
    BudgetSpent,
    Evaluation,
    Ledger,
    Request,
    search_identity,
)
from sketch2sim.optim.hysys import (
    RestartLimit,
    SessionError,
    SessionTimeout,
    StartRefused,
)
from sketch2sim.optim.run_folder import RunFolder, sha256_bytes
from sketch2sim.optim.search_evidence import (
    SearchEvidenceError,
    terminal_generation_sha256,
    terminal_invocation_settings,
)
from sketch2sim.optim.settings import settings_identity_sha256, settings_sha256
from sketch2sim.optim.variables import parse_variables

from .fake_hysys import no_real_hysys  # noqa: F401 (autouse native-dispatch guard)
from .test_evaluator import SHA, cs4_json, settings

IDS = ("capex_MUSD", "opex_MUSD_y", "co2e_kg_t")


def fixture_settings(source, budget, *, backbone_evals_per_run=1):
    data = copy.deepcopy(source)
    defaults = OptimizerSettings(
        budget, 2, 8, 1.0, 30, 0, backbone_evals_per_run=backbone_evals_per_run
    )
    for k, v in asdict(defaults).items():
        block = data.setdefault("optimizer", {})
        if k in ("hv_window", "hv_plateau_pct"):
            block = block.setdefault("stopping", {})
        block[k] = {
            **block.get(k, {}),
            "value": v,
            "unit": block.get(k, {}).get("unit", "-"),
        }
    data["run"].setdefault("run_name", {"value": "f1-test", "unit": "-"})
    data["sha256"] = settings_sha256(data)
    return data


def register_snapshot(folder, data, run_id):
    if not any(
        e["run_id"] == run_id
        for e in (folder.read_manifest() or {}).get("invocations", [])
    ):
        workbook = b"inert fixture workbook snapshot"
        folder.begin_invocation(
            inputs={},
            workbook_bytes=workbook,
            workbook_sha256=sha256_bytes(workbook),
            loader_version="F1 test",
            run_id=run_id,
        )
        folder.write_settings(data)
        folder.update_invocation(
            settings_sha256=data["sha256"],
            settings_identity_sha256=settings_identity_sha256(data),
        )


class Nominal:
    """One authenticated producing search; the check port can only append ASCII fixture data."""

    def __init__(
        self,
        path: Path,
        *,
        frozen_settings=None,
        budget=200,
        backbone_evals_per_run=1,
        fixed=False,
        screened=False,
    ):
        source = cs4_json()
        self.candidate = source["variables"][0]["id"]
        source["variables"] = source["variables"][: 2 if fixed or screened else 1]
        if fixed:
            source["variables"][1]["opposed_by"] = []
        source["structural_tier"] = []
        source["variables"][0]["initial"] = (
            620.0  # An interior point on the seeded Morris grid.
        )
        limit = next(c for c in source["constraints"] if c.get("type") == "upper_limit")
        self.constraint = limit["id"]
        limit["slack_scale"]["value"] = 10
        source["constraints"] = [limit]
        self.variables = parse_variables(source)
        self.spec = SearchSpec.from_variables(self.variables)
        self.settings = fixture_settings(
            frozen_settings or settings(budget=budget),
            budget,
            backbone_evals_per_run=backbone_evals_per_run,
        )
        self.run_id = "r-test"
        self.settings_sha256 = self.settings["sha256"]
        self.run_folder = RunFolder(path, self.settings["run"]["run_name"]["value"])
        self.register_settings(self.settings, self.run_id)
        self.in_design = False
        self.measured_feasible = 0
        self.last_failure = None
        self.search_identity = search_identity(SHA, self.variables, self.settings)
        self.inputs_sha256 = "b" * 64
        self.base_case_id = "bc-fixture"
        self.folder = self.run_folder.path / "search" / self.search_identity.search_id
        self.folder.mkdir(parents=True)
        self.record = SearchRecord(self.folder)
        self.record.update(
            {
                **self.search_identity.as_dict(),
                "search_id": self.search_identity.search_id,
                "stop_rule": None,
                "seed": optimizer_settings(self.settings).seed,
                "stop_limits": optimizer_settings(self.settings).stop_limits(),
            }
        )
        self.ledger = Ledger(self.folder)
        self.outcomes = {}
        self.calls = []

    def register_settings(self, data, run_id):
        register_snapshot(self.run_folder, data, run_id)

    def seal_budget(self):
        paid = self.ledger.search_row_count()
        if paid == 0:
            return
        historical = copy.deepcopy(self.settings)
        historical["optimizer"]["solve_budget"]["value"] = paid
        historical["sha256"] = settings_sha256(historical)
        receipt_id = f"r-limit-{historical['sha256']}"
        self.register_settings(historical, receipt_id)
        self.run_folder.run_id = receipt_id
        self.run_folder.update_invocation(
            search_id=self.search_identity.search_id,
            base_case_id=self.base_case_id,
            m2={
                "purpose": "search",
                "disposition": "complete",
                "stop_rule": loop.STOP_BUDGET,
                "search_id": self.search_identity.search_id,
                "base_case_id": self.base_case_id,
                "settings_sha256": historical["sha256"],
                "paid_before": paid,
                "paid_after": paid,
                "paid_this_invocation": 0,
            },
        )
        cfg = read_json(self.folder / CONFIG_JSON)
        if cfg is not None:
            cfg.update(solve_budget=paid, settings_sha256=historical["sha256"])
            self.record.write_config(cfg)
        self.record.update(
            {
                "stop_rule": "solve_budget",
                "stop_limits": optimizer_settings(historical).stop_limits(),
            }
        )

    def row(self, origin, values, slack, *, subject=None, x=None, failure=None):
        idx = self.ledger.next_eval_id()
        vector = dict(self.spec.held)
        if subject is not None:
            vector = dict(subject["x"])
        elif isinstance(x, dict):
            vector = dict(x)
        elif x is not None:
            vector[self.candidate] = x
        elif origin != "base":
            vector[self.candidate] += idx / 100
        gate = {
            "status": "failed" if failure else "ok",
            "failure_label": failure,
            "slacks": None if failure else {self.constraint: slack},
            "scaled_slacks": None
            if failure
            else {self.constraint: None if slack is None else slack / 10},
        }
        metrics = (
            None
            if failure
            else {
                **dict(zip(IDS, values, strict=True)),
                "energy_GJ_t": 8.0,
                "purity": 0.99,
            }
        )
        row = {
            "run_id": "r-test",
            "base_case_id": self.base_case_id,
            "manifest_sha256": SHA,
            "settings_sha256": self.settings["sha256"],
            "evaluator_inputs_sha256": self.inputs_sha256,
            "eval_id": idx,
            "x": vector,
            "origin": origin,
            "gate": gate,
            "metrics": metrics,
            "tolerances": "reporting" if origin in ("eps_pair", "verify") else "search",
            "scale_factor": None if failure else 1.5,
        }
        if subject is not None:
            row["verifies"] = subject["eval_id"]
        if origin == "verify" and not failure:
            case = self.folder / "verified" / f"{subject['eval_id']}.hsc"
            case.parent.mkdir(exist_ok=True)
            case.write_bytes(
                f"synthetic verified subject {subject['eval_id']}".encode()
            )
        appended = self.ledger.append(row)
        if origin in SEARCH_ORIGINS and not self.in_design:
            self.seal_budget()
        return appended

    def design(
        self,
        n=20,
        *,
        error=0,
        signed_error=0,
        feasible=0,
        failure_at=(),
        all_failed=False,
    ):
        """Use E3's real Morris/Sobol requests, with controlled reporting measurements."""
        self.in_design = True
        self.measured_feasible = feasible
        self.last_failure = n if n == 19 else None
        self.all_failed = all_failed
        design = loop.Search(
            self.evaluate, lambda: self.ledger.rows, **self.design_inputs()
        )
        base = design.base_row()
        design.choose_kept(design.screening())
        final = design.initial_design()
        trajectories = design._morris_design()[1]
        by_x = {
            tuple(sorted(r["x"].items())): r
            for r in self.ledger.rows
            if r["origin"] in SEARCH_ORIGINS
        }
        returned = [
            base,
            *(by_x[tuple(sorted(x.items()))] for path in trajectories for x in path),
            *final,
        ]
        subjects = sorted(
            {r["eval_id"]: r for r in returned}.values(), key=lambda r: r["eval_id"]
        )
        self.freeze(subjects)
        for i, row in enumerate(subjects):
            if row["gate"]["status"] != "ok":
                continue
            vector = [
                row["metrics"][k] + (error(i) if callable(error) else error)
                for k in IDS
            ]
            delta = signed_error(i) if callable(signed_error) else signed_error
            self.row(
                "eps_pair",
                vector,
                row["gate"]["slacks"][self.constraint] + delta,
                subject=row,
                failure="balance" if i in failure_at else None,
            )
        self.in_design = False
        self.seal_budget()
        return subjects

    def design_inputs(self):
        return dict(
            spec=self.spec,
            settings=optimizer_settings(self.settings),
            record=self.record,
            search_id=self.search_identity.search_id,
            settings_sha256=self.settings_sha256,
            base_case_id=self.base_case_id,
        )

    def freeze(self, subjects):
        p, frame = search_reference(
            subjects,
            self.base_case_id,
            self.spec.objectives,
            required_slacks=self.spec.required_slacks,
        )
        empty = {"absent": "no converged row"}
        self.record.update(
            {
                "reference_point": p.as_json() if p else empty,
                "frame": frame.as_json() if frame else empty,
            }
        )

    def check_request(self, origin, verifies):
        assert origin == "verify"
        return Request(self.ledger.row(verifies)["x"], origin, verifies)

    def evaluate(self, request):
        if request.origin in SEARCH_ORIGINS:
            for row in self.ledger.rows:
                if row["origin"] in SEARCH_ORIGINS and row["x"] == request.x:
                    return Evaluation(row, True)
            i = self.ledger.search_row_count()
            if i >= optimizer_settings(self.settings).solve_budget:
                raise BudgetSpent("inert E1 reached its paid budget")
            inside = i < self.measured_feasible
            metrics = (1 + i, 3 - i, 2) if inside else (100 + i,) * 3
            failed = getattr(self, "all_failed", False) or i == self.last_failure
            return Evaluation(
                self.row(
                    request.origin,
                    metrics,
                    3 if inside else -10,
                    x=request.x,
                    failure="balance" if failed else None,
                ),
                False,
            )
        if request.origin == "eps_pair":
            subject = self.ledger.row(request.verifies)
            for row in self.ledger.rows:
                if row["origin"] == "eps_pair" and row["verifies"] == request.verifies:
                    return Evaluation(row, True)
            values = [subject["metrics"][k] for k in IDS]
            slack = subject["gate"]["slacks"][self.constraint]
            return Evaluation(
                self.row("eps_pair", values, slack, subject=subject), False
            )
        self.calls.append(request.verifies)
        subject = self.ledger.row(request.verifies)
        values, slack, failure = self.outcomes.get(
            request.verifies,
            (
                [subject["metrics"][k] for k in IDS],
                subject["gate"]["slacks"][self.constraint],
                None,
            ),
        )
        return Evaluation(
            self.row("verify", values, slack, subject=subject, failure=failure),
            served=False,
        )

    def run(self, *, port=True):
        return f1.verify_front(
            self.record,
            self.variables,
            self.settings,
            base_case_id=self.base_case_id,
            manifest_sha256=SHA,
            evaluator=self if port else None,
        )

    def rewrite(self, change, *, reload=True):
        rows = copy.deepcopy(self.ledger.rows)
        change(rows)
        self.ledger.path.write_text(
            "".join(json.dumps(r) + "\n" for r in rows), encoding="ascii"
        )
        if reload:
            self.ledger = Ledger(self.folder)


def guarded_policy(tmp_path, monkeypatch):
    monkeypatch.setenv("TORCH_EXTENSIONS_DIR", str(tmp_path / "torch_extensions"))
    policy = loop._DensifyPopulations(
        ("base", "init", "backbone", "densify"), SEARCH_ORIGINS
    )
    monkeypatch.setattr(loop, "_densify_populations", lambda: policy)


def produced_nominal(
    tmp_path,
    monkeypatch,
    *,
    frozen_settings=None,
    feasible=1,
    budget=None,
    backbone_evals_per_run=1,
):
    """Run the real four-phase entry point to its paid-budget stop on a test-only E1 port."""
    guarded_policy(tmp_path, monkeypatch)
    case = Nominal(
        tmp_path,
        frozen_settings=frozen_settings,
        budget=20 if budget is None else budget,
        backbone_evals_per_run=backbone_evals_per_run,
    )
    case.measured_feasible = feasible
    case.in_design = True
    stopped = loop.run_search(
        case.evaluate,
        lambda: case.ledger.rows,
        **case.design_inputs(),
        search_identity=case.search_identity,
    )
    assert stopped.stop_rule == loop.STOP_BUDGET
    case.search_result = stopped
    case.in_design = False
    return case


@pytest.fixture(autouse=True)
def isolate_test_cache(tmp_path, monkeypatch):
    monkeypatch.setenv("TORCH_EXTENSIONS_DIR", str(tmp_path / "torch_extensions"))


@pytest.fixture
def case(tmp_path):
    return Nominal(tmp_path)


@pytest.mark.parametrize("count", [0, 1, 2])
def test_nominal_fronts_with_zero_one_two_feasible(case, count):
    case.design()
    subjects = [case.row("backbone", (1 + i, -2 - i, 2.0), 0) for i in range(count)]
    result = case.run()
    assert result.phase1_complete
    assert result.search_id == case.search_identity.search_id
    assert (
        [p.subject["eval_id"] for p in result.front]
        == [r["eval_id"] for r in subjects]
        == case.calls
    )
    assert all(
        p.verify["verifies"] == p.subject["eval_id"]
        and p.at_limit == (case.constraint,)
        for p in result.front
    )
    assert result.epsilon == {k: 0 for k in (*IDS, "energy_GJ_t", "purity")}
    assert result.epsilon_g_units == {
        case.constraint: {
            "value": 0,
            "unit": case.variables.outcome_constraints()[case.constraint].slack_unit,
        }
    }
    before = (case.record.folder / "search.json").read_bytes()
    again = case.run(port=False)
    assert again.front == result.front
    assert (case.record.folder / "search.json").read_bytes() == before


def test_failed_verify_exposes_two_new_candidates_without_retry(case):
    case.design()
    a = case.row("backbone", (-4, -4, -4), 0)
    b = case.row("backbone", (1, 2, 3), 0)
    c = case.row("densify", (3, 2, 1), 0)
    case.outcomes[a["eval_id"]] = ([0, 0, 0], None, "balance")
    result = case.run()
    ids = [a["eval_id"], b["eval_id"], c["eval_id"]]
    assert case.calls == ids
    assert list(result.membership_changed) == ids
    assert result.dispositions[ids[0]] == "verify_failed"
    assert [p.subject["eval_id"] for p in result.front] == ids[1:]
    assert case.run().front == result.front
    assert case.calls == ids


def test_substituting_verified_metrics_expands_then_shrinks_front(case):
    case.design()
    a = case.row("backbone", (1, 1, 1), 1)
    b = case.row("backbone", (5, 5, 5), 1)
    c = case.row("densify", (9, 9, 9), 1)
    case.outcomes[a["eval_id"]] = ((6, 6, 6), 1, None)
    result = case.run()
    assert case.calls == [a["eval_id"], b["eval_id"]]
    assert [p.subject["eval_id"] for p in result.front] == [b["eval_id"]]
    assert result.dispositions[c["eval_id"]] == "dominated"


def test_pending_fresh_verify_is_visible_without_any_port(case):
    case.design()
    point = case.row("backbone", (-1.0, 1.0, 1.0), 0)
    result = case.run(port=False)
    assert result.status == "verification_required" and result.front == ()
    assert result.dispositions[point["eval_id"]] == "awaiting_verification"
    assert not case.calls


@pytest.mark.parametrize(
    "field,value",
    [
        ("origin", "not_a_check"),
        ("tolerances", "search"),
        ("x", {"wrong": 1}),
        ("verifies", True),
        ("verifies", 21),
        ("verifies", 2),
        ("base_case_id", "other"),
        ("manifest_sha256", "0" * 63 + "1"),
        ("evaluator_inputs_sha256", "c" * 64),
        ("eval_id", 21.0),
        ("gate", {"status": "unknown"}),
    ],
)
def test_malformed_pair_issues_no_verify_or_record_write(case, field, value):
    case.design()
    case.rewrite(lambda rows: rows[20].update({field: value}), reload=False)
    contents = (case.folder / "search.json").read_bytes()
    with pytest.raises(ValueError):
        case.run()
    assert not case.calls and (case.folder / "search.json").read_bytes() == contents


def test_foreign_identity_and_replaced_phase_boundary_are_rejected(case):
    case.design()
    with pytest.raises(ValueError, match="identity"):
        f1.verify_front(
            case.record,
            case.variables,
            case.settings,
            base_case_id=case.base_case_id,
            manifest_sha256="f" * 64,
            evaluator=case,
        )
    case.record.data["frame"]["n_rows"] += 1
    case.record.update({"frame": case.record.data["frame"]})
    with pytest.raises(ValueError, match="phase-1"):
        case.run()
    assert not case.calls


def test_duplicate_or_replaced_verification_cannot_be_selected(case):
    case.design()
    candidate = case.row("backbone", (1, 2, 3), 2)
    for _ in range(2):
        case.row("verify", (1, 2, 3), 2, subject=candidate)
    with pytest.raises(ValueError, match="multiple"):
        case.run()
    assert not case.calls


def test_converged_verify_requires_the_file_its_evaluation_saved(case):
    case.design()
    subject = case.row("backbone", (1, 2, 3), 2)
    case.row("verify", (1, 2, 3), 2, subject=subject)
    (case.folder / "verified" / f"{subject['eval_id']}.hsc").unlink()
    with pytest.raises(ValueError, match="saved case"):
        case.run()
    assert not case.calls


def _lose_the_save(case, monkeypatch, subject_id, mode):
    """E1 appends the converged verify row of ``subject_id``, but its save wrote no file:
    nothing under the case's name (``missing``), an empty file (``empty``), or no ordinary
    file (``folder``; ``second_name``: an empty file with a second name)."""
    real = case.evaluate

    def lossy(request):
        result = real(request)
        if request.origin == "verify" and request.verifies == subject_id:
            saved = case.folder / "verified" / f"{subject_id}.hsc"
            saved.unlink()
            if mode == "empty":
                saved.write_bytes(b"")
            elif mode == "folder":
                saved.mkdir()
            elif mode == "second_name":
                saved.write_bytes(b"")
                os.link(saved, case.folder / "second_name.hsc")
        return result

    monkeypatch.setattr(case, "evaluate", lossy)


@pytest.mark.parametrize("mode", ["missing", "empty"])
def test_a_verify_whose_case_was_not_written_is_set_aside_in_place_of_a_stop(
    case, monkeypatch, mode
):
    """Failing first (B-S1's request (10), 5 Dec): a verify solve converged and E1 appended
    its row, but the save had returned without an error and written no file, and F1 stopped
    (exit 9) with the whole front lost. Now one synced line of the record of unsaved cases
    names the row, the subject is set aside as not verified, as after a failed verify, and
    the points it hid are verified; the publisher's check of the evidence passes, and a later
    verification keeps the front, solves nothing again and writes no second line. Without
    the record the missing case stops both again."""
    case.design()
    a = case.row("backbone", (-4, -4, -4), 0)
    b = case.row("backbone", (1, 2, 3), 0)
    c = case.row("densify", (3, 2, 1), 0)
    _lose_the_save(case, monkeypatch, a["eval_id"], mode)
    result = case.run()
    ids = [a["eval_id"], b["eval_id"], c["eval_id"]]
    assert case.calls == ids and result.status == "verified_front"
    assert list(result.membership_changed) == ids
    assert result.dispositions[ids[0]] == "verify_unsaved"
    assert [p.subject["eval_id"] for p in result.front] == ids[1:]
    [verify] = [
        r
        for r in case.ledger.rows
        if r["origin"] == "verify" and r["verifies"] == ids[0]
    ]
    record = case.folder / "verified_unsaved.jsonl"
    lines = record.read_text(encoding="utf-8").splitlines()
    [line] = [json.loads(text) for text in lines]
    assert line["event"] == "verified_case_missing"
    assert (line["subject"], line["verify_eval_id"]) == (ids[0], verify["eval_id"])
    assert line["case"] == f"verified/{ids[0]}.hsc"
    assert line["verifying_run_id"] == case.run_id
    f1.assert_verification_current(case.folder, result)
    assert case.run().front == result.front and case.calls == ids
    assert case.run(port=False).front == result.front
    assert record.read_text(encoding="utf-8").splitlines() == lines
    record.unlink()
    with pytest.raises(ValueError):
        f1.assert_verification_current(case.folder, result)
    with pytest.raises(ValueError, match="saved case"):
        case.run(port=False)
    assert case.calls == ids


@pytest.mark.parametrize("named", ["another_verify", "another_subject", "a_torn_line"])
def test_a_missing_case_that_no_record_line_names_still_stops(case, named):
    """Passing before and after (B-S1's request (10)): a later verification accepts a
    missing case only where a line of the record of unsaved cases names its row, by subject
    and eval id; a line for another row, or a line cut short, names nothing, and the
    verification stops as before, with no solve."""
    case.design()
    subject = case.row("backbone", (1, 2, 3), 2)
    verify = case.row("verify", (1, 2, 3), 2, subject=subject)
    (case.folder / "verified" / f"{subject['eval_id']}.hsc").unlink()
    line = {
        "event": "verified_case_missing",
        "subject": subject["eval_id"],
        "verify_eval_id": verify["eval_id"],
    }
    if named == "another_verify":
        text = json.dumps({**line, "verify_eval_id": verify["eval_id"] + 1}) + "\n"
    elif named == "another_subject":
        text = json.dumps({**line, "subject": subject["eval_id"] - 1}) + "\n"
    else:
        text = json.dumps(line)[:-2]
    (case.folder / "verified_unsaved.jsonl").write_text(text, encoding="utf-8")
    with pytest.raises(ValueError, match="saved case"):
        case.run()
    assert not case.calls


@pytest.mark.parametrize("mode", ["folder", "second_name"])
def test_a_fresh_verify_whose_case_is_no_ordinary_file_still_stops(
    case, monkeypatch, mode
):
    """Passing before and after (B-S1's request (10)): only nothing under the case's name,
    or one ordinary empty file, is a save that wrote no file; a folder there, or an empty
    file with a second name, stops the verification as before, and no record line is
    written."""
    case.design()
    a = case.row("backbone", (1, 2, 3), 0)
    _lose_the_save(case, monkeypatch, a["eval_id"], mode)
    with pytest.raises(ValueError, match="saved case"):
        case.run()
    assert case.calls == [a["eval_id"]]
    assert not (case.folder / "verified_unsaved.jsonl").exists()


def test_a_record_line_whose_row_has_a_case_that_stands_stops_f1(case):
    """Amendment 180, 180.5, item 1 (a): a line of the record of unsaved cases names a
    converged verify row whose case stands and is not empty, so the record and the folder
    disagree; F1 stops at its start check, with or without a port, solves nothing and writes
    nothing to the record. Failing first: F1 verified on, and set the subject aside on the
    record's word though its case stood."""
    case.design()
    subject = case.row("backbone", (1, 2, 3), 2)
    verify = case.row("verify", (1, 2, 3), 2, subject=subject)
    assert (case.folder / "verified" / f"{subject['eval_id']}.hsc").stat().st_size > 0
    line = {
        "event": "verified_case_missing",
        "subject": subject["eval_id"],
        "verify_eval_id": verify["eval_id"],
    }
    record = case.folder / "verified_unsaved.jsonl"
    record.write_text(json.dumps(line) + "\n", encoding="utf-8")
    for port in (True, False):
        with pytest.raises(f1.VerificationError, match="not an unwritten case"):
            case.run(port=port)
    assert not case.calls
    assert record.read_text(encoding="utf-8") == json.dumps(line) + "\n"


@pytest.mark.parametrize(
    "mode", ["wrong_subject", "uncommitted", "wrong_returned", "character_change"]
)
def test_supplied_callback_cannot_fake_a_verified_append(case, monkeypatch, mode):
    case.design()
    subject = case.row("backbone", (1, 2, 3), 2)
    if mode == "wrong_subject":
        monkeypatch.setattr(
            case, "check_request", lambda *args: Request(case.spec.held, "verify", 1)
        )
    else:
        real = case.evaluate

        def altered(request):
            if mode == "uncommitted":
                return Evaluation(
                    {**subject, "origin": "verify", "verifies": subject["eval_id"]},
                    False,
                )
            result = real(request)
            if mode == "wrong_returned":
                return Evaluation({**result.row, "n_solves": 1000}, False)
            case.rewrite(lambda rows: rows[0]["x"].update({case.candidate: -500}))
            return result

        monkeypatch.setattr(case, "evaluate", altered)
    with pytest.raises(ValueError):
        case.run()


@pytest.mark.parametrize("invalid, endpoint", [(None, None), (-0.01, 0.0), (1.2, 1.0)])
def test_real_e1_guarded_evaluations_and_cold_cases(
    tmp_path, monkeypatch, invalid, endpoint
):
    """The actual production E1 port evaluates and saves through FakeHysys only."""
    from types import SimpleNamespace

    from .test_evaluator import (
        StubEngine,
        TestUnpinnedPurity,
        _evaluate_with_product_fraction,
        build,
    )

    class Engine(StubEngine):
        def __call__(self, **kwargs):
            output = super().__call__(**kwargs)
            output["metrics"].update(co2e_kg_t=450.0, purity=0.994)
            return output

    source = cs4_json()
    limit = next(c for c in source["constraints"] if c.get("type") == "upper_limit")
    limit["limit"]["value"] = 1500
    source["constraints"] = [limit]
    if invalid is not None:
        source["constraints"].append(TestUnpinnedPurity.data()["constraints"][1])
    for variable in source["variables"][1:]:
        variable["opposed_by"] = []
    frozen = fixture_settings(settings(budget=21), 21)
    guarded_policy(tmp_path, monkeypatch)
    variables = parse_variables(source)
    identity = search_identity(SHA, variables, frozen)
    run = RunFolder(tmp_path, frozen["run"]["run_name"]["value"])
    register_snapshot(run, frozen, "r-test")
    folder = run.path / "search" / identity.search_id
    backend, e = build(
        tmp_path,
        folder=folder,
        data=source,
        settings_data=frozen,
        metrics_engine=Engine(),
    )
    simulated_save = backend.save

    def saved(path, case):
        simulated_save(path, case)
        target = Path(path)
        assert target.resolve().is_relative_to(tmp_path.resolve())
        target.write_bytes(b"stand-in HSC under test temp")

    monkeypatch.setattr(backend, "save", saved)
    check_fractions = {}
    if invalid is not None:
        real_port = SimpleNamespace(evaluate=e.evaluate)

        def observed(request):
            fraction = (
                invalid
                if request.origin == "base"
                else check_fractions.get(request.verifies)
                if request.origin == "verify"
                else None
            )
            if fraction is None:
                return real_port.evaluate(request)
            before = len(e.ledger.rows)
            row = _evaluate_with_product_fraction(
                monkeypatch, backend, real_port, request, fraction
            )
            return Evaluation(row, len(e.ledger.rows) == before)

        monkeypatch.setattr(e, "evaluate", observed)
    with e:
        record = SearchRecord(folder)
        finished = loop.run_search(
            e.evaluate,
            lambda: e.ledger.rows,
            base_case_id=e.base_case_id,
            spec=SearchSpec.from_variables(variables),
            settings=optimizer_settings(frozen),
            record=record,
            search_id=identity.search_id,
            settings_sha256=frozen["sha256"],
            search_identity=identity,
        )
        assert finished.stop_rule == loop.STOP_BUDGET
        if invalid is not None:
            known = [
                r["eval_id"]
                for r in e.ledger.rows
                if r["origin"] in SEARCH_ORIGINS
                and r["gate"]["status"] == "ok"
                and all(v is not None and v >= 0 for v in r["gate"]["slacks"].values())
            ]
            bad_verify, end_verify, unaffected = known[:3]
            check_fractions.update({bad_verify: invalid, end_verify: endpoint})
        result = f1.verify_front(
            record,
            variables,
            frozen,
            base_case_id=e.base_case_id,
            manifest_sha256=SHA,
            evaluator=e,
        )
        assert result.front and all(
            p.subject["eval_id"] == p.verify["verifies"] for p in result.front
        )
        if invalid is not None:
            assert result.status == "verified_front" and unaffected in {
                p.subject["eval_id"] for p in result.front
            }
            assert result.dispositions[1] == "invalid_purity"
            assert result.dispositions[bad_verify] == "verified_invalid_purity"
            assert result.dispositions[end_verify] == (
                "verified_front" if endpoint == 1 else "verified_slack_below_tolerance"
            )
            witness = next(
                r
                for r in result.rows
                if r.get("origin") == "verify" and r.get("verifies") == bad_verify
            )
            assert (
                witness["raw"]["product"]["x_benzene"] == invalid
                and witness["gate"]["slacks"]["purity_min"] is None
            )
            assert (
                result.diagnostic["constraints"]["purity_min"]["invalid_purity_count"]
                == 2
            )
            assert result.diagnostic["constraints"]["purity_min"]["unknown_count"] == 0
            for unmeasured in (None, float("nan"), float("inf"), f1.SENTINEL):
                unknown = copy.deepcopy(witness)
                unknown["raw"]["product"]["x_benzene"] = unmeasured
                assert (
                    f1._status(
                        unknown, result.epsilon_g, variables.outcome_constraints()
                    )
                    == "unmeasured_slack"
                )
            mismatched = copy.deepcopy(witness)
            mismatched["gate"]["slack_errors"]["purity_min"] = [
                "a different component or unavailable stream"
            ]
            assert (
                f1._status(
                    mismatched, result.epsilon_g, variables.outcome_constraints()
                )
                == "unmeasured_slack"
            )
            pinned = copy.deepcopy(witness)
            pinned["gate"]["hidden"]["purity_spec_met"] = True
            assert (
                f1._status(pinned, result.epsilon_g, variables.outcome_constraints())
                == "unmeasured_slack"
            )
        for point in result.front:
            assert (
                folder / "verified" / f"{point.subject['eval_id']}.hsc"
            ).read_bytes() == b"stand-in HSC under test temp"
        n = len(backend.calls)
        with f1.verification_source_lock(folder, e):
            with pytest.raises(
                f1.VerificationError, match="already uses this E1 writer lock"
            ):
                with f1.verification_source_lock(folder, e):
                    pytest.fail("reentered a live borrowed E1 source lock")
        again = f1.verify_front(
            record,
            variables,
            frozen,
            base_case_id=e.base_case_id,
            manifest_sha256=SHA,
            evaluator=e,
        )
        assert again.front == result.front and len(backend.calls) == n
    with pytest.raises(f1.VerificationError, match="writer lock"):
        f1.verify_front(
            record,
            variables,
            frozen,
            base_case_id=e.base_case_id,
            manifest_sha256=SHA,
            evaluator=e,
        )


def test_nearest_rank_front_reports_every_linear_only_verified_subject(case):
    case.design(error=lambda i: 10 if i == 19 else 0)
    a = case.row("backbone", (0, 0, 0), 3)
    b = case.row("backbone", (0.25, 0.25, 0.25), 3)
    result = case.run()
    assert result.status == "verified_front" and [
        p.subject["eval_id"] for p in result.front
    ] == [a["eval_id"]]
    assert case.calls == [a["eval_id"], b["eval_id"]]
    report = result.estimator_disclosure
    assert report["status"] == "complete" and report["percentile"] == 95
    assert (report["official_estimator"], report["alternative_estimator"]) == (
        "nearest_rank",
        "linear",
    )
    capex = report["components"]["objectives"]["capex_MUSD"]
    assert capex["count"] == 20 and capex["unit"] == case.variables.objectives[0].unit
    assert (capex["nearest_rank"], capex["linear"]) == (0, 0.5)
    assert result.epsilon["capex_MUSD"] == 0
    assert (
        result.pair_evidence["alternative_metric_widths"]["linear"]["capex_MUSD"] == 0.5
    )
    assert (
        result.pair_evidence["alternative_metric_widths"]["higher"]["capex_MUSD"] == 10
    )
    assert not result.estimator_comparison["linear"]["pending"]
    assert not result.estimator_comparison["nearest_rank"]["pending"]
    assert report["differences"] == [
        {
            "eval_id": b["eval_id"],
            "nearest_rank": {
                "on_front": False,
                "disposition": "dominated",
                "at_limit": [],
            },
            "linear": {
                "on_front": True,
                "disposition": "verified_front",
                "at_limit": [],
            },
            "affected_objectives": sorted(IDS),
            "affected_constraints": [],
        }
    ]
    again = case.run(port=False)
    assert again.estimator_disclosure == report
    f1.assert_verification_current(case.folder, again)


def test_percentile_sensitive_at_limit_supported_feasible_membership(case):
    case.design(signed_error=lambda i: 10 if i == 19 else 0)
    a = case.row("backbone", (0, 0, 0), 0.2)
    result = case.run()
    assert result.status == "verified_front" and len(result.front) == 1
    (difference,) = result.estimator_disclosure["differences"]
    assert difference["eval_id"] == a["eval_id"]
    assert difference["affected_constraints"] == [case.constraint]
    assert difference["affected_objectives"] == []
    assert difference["nearest_rank"]["on_front"] and difference["linear"]["on_front"]
    assert difference["nearest_rank"]["at_limit"] == [] and difference["linear"][
        "at_limit"
    ] == [case.constraint]
    assert result.estimator_comparison["nearest_rank"]["at_limit"][a["eval_id"]] == ()
    assert result.estimator_comparison["linear"]["at_limit"][a["eval_id"]] == (
        case.constraint,
    )


def test_different_widths_with_invariant_front_are_official(case):
    case.design(error=lambda i: 10 if i == 19 else 0)
    a = case.row("backbone", (0, 0, 0), 3)
    b = case.row("backbone", (11, 11, 11), 3)
    result = case.run()
    assert result.status == "verified_front" and [
        p.subject["eval_id"] for p in result.front
    ] == [a["eval_id"]]
    assert result.dispositions[b["eval_id"]] == "dominated"
    assert result.estimator_disclosure["status"] == "complete"
    assert result.estimator_disclosure["differences"] == []


def test_linear_only_constraint_admission_uses_the_measured_cold_row(case):
    case.design(signed_error=lambda i: 10 if i == 19 else 0)
    subject = case.row("backbone", (0, 0, 0), -0.2)
    prior = case.run(port=False)
    assert prior.estimator_disclosure["status"] == "unavailable"
    assert prior.estimator_disclosure["reason"] == "verification_required"
    result = case.run()
    assert case.calls == [subject["eval_id"]]
    assert result.status == "diagnostic_no_feasible"
    (difference,) = result.estimator_disclosure["differences"]
    assert difference["eval_id"] == subject["eval_id"] and difference[
        "affected_constraints"
    ] == [case.constraint]
    assert (
        not difference["nearest_rank"]["on_front"] and difference["linear"]["on_front"]
    )
    component = result.estimator_disclosure["components"]["constraints"][
        case.constraint
    ]
    assert component["count"] == 20 and component["unit"] == "-"
    assert component["physical_scale"] == 10 and component["physical_unit"]


def test_all_changed_subjects_are_disclosed_and_higher_alone_spends_no_verify(case):
    case.design(
        error=lambda i: 10 if i == 19 else 0,
        signed_error=lambda i: 10 if i == 19 else 0,
    )
    anchor = case.row("backbone", (0, 0, 0), 0.2)
    peer = case.row("backbone", (0.25, 0.25, 0.25), 3)
    higher_only = case.row("backbone", (1, 1, 1), 3)
    result = case.run()
    report = result.estimator_disclosure
    assert result.status == "verified_front"
    assert [d["eval_id"] for d in report["differences"]] == [
        anchor["eval_id"],
        peer["eval_id"],
    ]
    assert report["differences"][0]["affected_constraints"] == [case.constraint]
    assert report["differences"][1]["affected_objectives"] == sorted(IDS)
    assert case.calls == [anchor["eval_id"], peer["eval_id"]]
    assert higher_only["eval_id"] in result.estimator_comparison["higher"]["pending"]
    channel = report["components"]["constraints"][case.constraint]
    assert channel["physical_widths"]["nearest_rank"] == 0
    assert channel["physical_widths"]["linear"] == pytest.approx(
        channel["linear"] * channel["physical_scale"]
    )


def test_slack_difference_uses_magnitude_in_both_directions_in_own_unit(case):
    case.design(signed_error=lambda i: -1 if i % 2 else 1)
    a = case.row("backbone", (1, 3, 2), -1)
    b = case.row("backbone", (2, 2, 3), 1)
    c = case.row("backbone", (0, 0, 0), -2)
    result = case.run()
    assert result.epsilon_g[case.constraint] == pytest.approx(0.1)
    assert result.epsilon_g_units[case.constraint]["value"] == pytest.approx(1)
    assert {p.subject["eval_id"] for p in result.front} == {a["eval_id"], b["eval_id"]}
    assert all(p.at_limit == (case.constraint,) for p in result.front)
    assert result.dispositions[c["eval_id"]] == "slack_below_tolerance"


def test_verified_below_negative_tolerance_drops_point_but_keeps_ledger(case):
    case.design(signed_error=2)
    a = case.row("backbone", (1, 2, 3), 0.1)
    case.outcomes[a["eval_id"]] = ((1, 2, 3), -2.1, None)
    result = case.run()
    assert (
        result.front == ()
        and result.dispositions[a["eval_id"]] == "verified_slack_below_tolerance"
    )
    assert len(result.rows) == len(case.ledger.rows) and result.membership_changed == (
        a["eval_id"],
    )
    assert result.diagnostic["constraints"][case.constraint]["best_slack"] == -2.1


@pytest.mark.parametrize(
    "why", ["failed", "missing", "missing_objective", "missing_slack", "small"]
)
def test_partial_coverage_cannot_publish_a_front_or_verify(case, why):
    n = 19 if why == "small" else 20
    case.design(n=n, failure_at=(1,) if why == "failed" else ())
    if why == "missing":
        case.rewrite(lambda rows: rows.pop())
    if why == "missing_objective":
        case.rewrite(lambda rows: rows[-1]["metrics"].update(capex_MUSD=None))
    if why == "missing_slack":

        def absent(rows):
            for family in ("slacks", "scaled_slacks"):
                rows[-1]["gate"][family].pop(case.constraint)

        case.rewrite(absent)
    case.row("backbone", (1, 2, 3), 2)
    result = case.run()
    assert (
        result.status == "insufficient_calibration"
        and result.front == ()
        and not case.calls
    )
    assert "epsilon" not in case.record.data
    links = result.pair_evidence["links"]
    if why == "failed":
        assert links[1]["status"] == "failed_receipt" and links[1]["check_sha256"]
    if why == "missing":
        assert links[-1]["status"] == "missing_receipt" and links[-1]["check"] is None
    if why == "missing_slack":
        assert result.pair_evidence["constraints"][case.constraint][
            "missing_read_subjects"
        ] == [20]


@pytest.mark.parametrize("bad", [-0.001, 1.001, None])
def test_unmeasured_optional_purity_does_not_reject_valid_objectives(case, bad):
    case.design()
    case.rewrite(lambda rows: rows[-1]["metrics"].update(purity=bad))
    a = case.row("backbone", (1, 2, 3), 1)
    result = case.run()
    assert result.front[0].subject["eval_id"] == a["eval_id"]
    assert "purity" not in result.epsilon
    assert result.pair_evidence["metrics"]["purity"]["n"] == 19
    assert (
        result.rows[39]["metrics"]["purity"] is bad
        or result.rows[39]["metrics"]["purity"] == bad
    )


def test_stale_record_preserves_intervening_e3_fields_and_matching_rerender_writes_nothing(
    case,
):
    case.design()
    stale = case.record
    current = SearchRecord(case.folder)
    current.update({"earlier_event": {"seen": True}})
    out = case.run()
    assert stale.get("earlier_event") == {"seen": True}
    assert out.identity == case.search_identity
    before = (case.folder / "search.json").read_bytes()
    from sketch2sim.optim.settings import settings_sha256

    changed = copy.deepcopy(case.settings)
    changed["run"]["weights"] = {
        k: {"value": v, "unit": "-"} for k, v in zip(IDS, (1, 7, 0), strict=True)
    }
    changed["sha256"] = settings_sha256(changed)
    case.register_settings(changed, "r-render")
    again = f1.verify_front(
        stale,
        case.variables,
        changed,
        base_case_id=case.base_case_id,
        manifest_sha256=SHA,
    )
    assert (
        again.front == out.front
        and (case.folder / "search.json").read_bytes() == before
    )


@pytest.mark.parametrize("tamper", ["partial", "wrong_width", "source"])
def test_inconsistent_prior_calibration_refuses_before_check_or_overwrite(case, tamper):
    case.design()
    case.run()
    if tamper == "partial":
        del case.record.data["epsilon_g"]
        (case.folder / "search.json").write_text(json.dumps(case.record.data))
    elif tamper == "wrong_width":
        case.record.update({"epsilon": {}})
    else:
        case.rewrite(lambda rows: rows[20].update(run_id="other-run"))
    a = case.row("backbone", (1, 2, 3), 3)
    before = (case.folder / "search.json").read_bytes()
    with pytest.raises(ValueError, match="previous calibration|C0 invocation"):
        case.run()
    assert not case.calls and (case.folder / "search.json").read_bytes() == before
    assert not (case.folder / "verified" / f"{a['eval_id']}.hsc").exists()


def test_pre_phase1_diagnostic_excludes_failed_stage1_and_preserves_ties(case):
    base = case.row("base", (1, 2, 3), -2)
    lo = case.spec.candidates[0].lower
    lower = case.row("screening", (1, 2, 3), -2, x=lo)
    case.row("screening", (1, 2, 3), None)
    case.row("screening", (1, 2, 3), None, failure="balance")
    result = case.run()
    stat = result.diagnostic["constraints"][case.constraint]
    assert (
        stat["violation_count"],
        stat["unknown_count"],
        stat["stage1_failed_count"],
        stat["best_slack"],
    ) == (2, 1, 1, -2)
    assert set(result.diagnostic["least_violating_eval_ids"]) == {
        base["eval_id"],
        lower["eval_id"],
    }
    assert result.diagnostic["bound_variables"][lower["eval_id"]][0]["bound"] == "lower"
    assert (
        not result.phase1_complete
        and result.status == "diagnostic_before_phase1"
        and not case.calls
    )


def test_incomplete_e3_is_separate_from_pre_phase1_finish(case):
    case.row("base", (1, 2, 3), 0)
    case.record.update({"stop_rule": None})
    result = case.run()
    assert result.status == "search_incomplete" and not result.front and not case.calls


def test_all_stage1_failed_is_a_finished_diagnostic_without_a_percentile(case):
    case.design(all_failed=True)
    result = case.run()
    assert result.phase1_complete and result.status == "diagnostic_no_feasible"
    assert (
        result.diagnostic["least_total_violation"] is None
        and not result.epsilon
        and not case.calls
    )


def test_ranges_exclude_infeasible_and_all_check_rows_and_keep_singleton(case):
    case.design()
    a = case.row("backbone", (-2, -3, -4), 1)
    case.outcomes[a["eval_id"]] = ((200, 400, 500), 1, None)
    result = case.run()
    assert all(result.archive_ranges[k] == 0 for k in IDS)


def test_legacy_record_with_only_search_id_exposes_authenticated_source(case):
    case.design()
    current = {
        k: v
        for k, v in case.record.data.items()
        if k not in case.search_identity.as_dict()
    }
    (case.folder / "search.json").write_text(json.dumps(current))
    result = case.run()
    assert result.identity == case.search_identity
    assert result.identity.as_dict() == case.search_identity.as_dict()
    assert not set(result.identity.as_dict()).intersection(case.record.data)


def test_prior_untouched_while_another_writer_holds_the_e1_lock(case):
    from sketch2sim.optim.evaluator import LOCK_NAME, _Lock

    case.design()
    lock = _Lock(case.folder / LOCK_NAME)
    before = (case.folder / "search.json").read_bytes()
    try:
        with pytest.raises(ValueError, match="another Evaluator"):
            case.run(port=False)
        assert (case.folder / "search.json").read_bytes() == before
    finally:
        lock.release()


@pytest.mark.parametrize(
    "name",
    ["evaluations.jsonl", "search.json", "search.json.tmp", "evaluations.jsonl.lock"],
)
def test_refuse_aliased_inputs_and_write_destination_before_publication(
    case, name, monkeypatch
):
    """Inject the link count as an OS stand-in, keeping every temp path a regular file."""
    from types import SimpleNamespace

    case.design()
    target = case.folder / name
    if not target.exists():
        target.write_bytes(b"unrelated source")
    original = target.read_bytes()
    original_stat = Path.stat

    def linked(path, *args, **kwargs):
        stat = original_stat(path, *args, **kwargs)
        if path == target:
            return SimpleNamespace(st_mode=stat.st_mode, st_nlink=2)
        return stat

    monkeypatch.setattr(Path, "stat", linked)
    with pytest.raises(f1.VerificationError, match="aliased"):
        case.run(port=False)
    assert target.read_bytes() == original and not case.calls


def test_an_unclaimed_case_is_set_aside_recorded_and_solved_again(case):
    """Failing first (the advising session's order of 4 Dec, 98.3, item 2): a verify solve
    saves its case before E1 appends the ledger row, so a kill between the two left a case
    that no row claims, and every later verification refused it. Now the file is moved,
    unchanged, under a name not yet taken (here the second, after an earlier move), one
    record line says so, and the point is solved again; the case is never overwritten."""
    import hashlib

    case.design()
    a = case.row("backbone", (1, 2, 3), 0)
    target = case.folder / "verified" / f"{a['eval_id']}.hsc"
    target.parent.mkdir()
    target.write_bytes(b"unclaimed previous evidence")
    earlier = case.folder / f1.UNCLAIMED_DIR / f"{a['eval_id']}.1.hsc"
    earlier.parent.mkdir()
    earlier.write_bytes(b"an earlier move")
    result = case.run()
    assert case.calls == [a["eval_id"]] and result.status == "verified_front"
    moved = case.folder / f1.UNCLAIMED_DIR / f"{a['eval_id']}.2.hsc"
    assert moved.read_bytes() == b"unclaimed previous evidence"
    assert earlier.read_bytes() == b"an earlier move"
    assert target.read_bytes() == f"synthetic verified subject {a['eval_id']}".encode()
    lines = (case.folder / f1.UNCLAIMED_RECORD).read_text(encoding="utf-8").splitlines()
    [line] = [json.loads(text) for text in lines]
    assert line["event"] == "unclaimed_case_set_aside"
    assert line["subject"] == a["eval_id"]
    assert line["case"] == f"verified/{a['eval_id']}.hsc"
    assert line["moved_to"] == f"{f1.UNCLAIMED_DIR}/{a['eval_id']}.2.hsc"
    assert line["sha256"] == hashlib.sha256(b"unclaimed previous evidence").hexdigest()
    assert line["bytes"] == len(b"unclaimed previous evidence")
    # the invocation that verifies, not the unknown one that saved the case (113.3, point (c))
    assert line["verifying_run_id"] == case.run_id and "run_id" not in line


def test_a_case_that_a_ledger_row_claims_is_never_set_aside(tmp_path):
    """The rule moves only an unclaimed case: one that a verify row claims is refused, and an
    entry that is not one ordinary file is refused as aliased; nothing is moved."""
    folder = tmp_path / "search"
    (folder / "verified").mkdir(parents=True)
    case = folder / "verified" / "7.hsc"
    case.write_bytes(b"claimed evidence")
    rows = [{"eval_id": 9, "origin": "verify", "verifies": 7}]
    with pytest.raises(f1.VerificationError, match="a ledger row claims it"):
        f1._set_aside_unclaimed(folder, case, 7, rows, "r1")
    folder_case = folder / "verified" / "8.hsc"
    folder_case.mkdir()
    with pytest.raises(f1.VerificationError, match="aliased"):
        f1._set_aside_unclaimed(folder, folder_case, 8, [], "r1")
    assert case.read_bytes() == b"claimed evidence"
    assert not (folder / f1.UNCLAIMED_DIR).exists()
    assert not (folder / f1.UNCLAIMED_RECORD).exists()


def test_an_unmovable_case_or_an_aliased_record_moves_nothing(tmp_path, monkeypatch):
    """A record file that is linked elsewhere, or an aliased folder for the moves, is refused
    before anything is written; a case that another process holds cannot be read or moved: the
    verification stops with its own error, and a failed move adds a line that says so."""
    folder = tmp_path / "search"
    (folder / "verified").mkdir(parents=True)
    case = folder / "verified" / "7.hsc"
    case.write_bytes(b"unclaimed evidence")
    record = folder / f1.UNCLAIMED_RECORD
    record.write_text("", encoding="utf-8")
    os.link(record, tmp_path / "elsewhere.jsonl")
    with pytest.raises(SearchEvidenceError, match="aliased"):
        f1._set_aside_unclaimed(folder, case, 7, [], "r1")
    assert case.read_bytes() == b"unclaimed evidence"
    assert not (folder / f1.UNCLAIMED_DIR).exists()
    record.unlink()
    (folder / f1.UNCLAIMED_DIR).write_bytes(b"a file where the folder goes")
    with pytest.raises((SearchEvidenceError, f1.VerificationError), match="aliased"):
        f1._set_aside_unclaimed(folder, case, 7, [], "r1")
    assert case.read_bytes() == b"unclaimed evidence" and not record.exists()
    (folder / f1.UNCLAIMED_DIR).unlink()

    def held(self, *args):
        raise PermissionError(13, "the file is held by another process")

    with monkeypatch.context() as patch:
        patch.setattr(Path, "read_bytes", held)
        with pytest.raises(f1.VerificationError, match="could not be read"):
            f1._set_aside_unclaimed(folder, case, 7, [], "r1")
    assert not record.exists() and not (folder / f1.UNCLAIMED_DIR).exists()
    monkeypatch.setattr(Path, "rename", held)
    with pytest.raises(f1.VerificationError, match="could not be moved aside"):
        f1._set_aside_unclaimed(folder, case, 7, [], "r1")
    assert case.read_bytes() == b"unclaimed evidence"
    assert not any((folder / f1.UNCLAIMED_DIR).iterdir())
    lines = [json.loads(t) for t in record.read_text(encoding="utf-8").splitlines()]
    assert [line["event"] for line in lines] == [
        "unclaimed_case_set_aside",
        "unclaimed_case_not_moved",
    ]
    assert lines[1]["moved_to"] == lines[0]["moved_to"] == f"{f1.UNCLAIMED_DIR}/7.1.hsc"


def test_a_torn_last_record_line_stays_apart_from_the_next(tmp_path):
    """A stop in the middle of a record line leaves a torn last line: the next line is
    written on a line of its own, so it stays readable."""
    record = tmp_path / f1.UNCLAIMED_RECORD
    record.write_bytes(b'{"event": "unclaimed_case_set_aside", "subj')
    f1._append_record_line(record, {"event": "next"})
    torn, whole = record.read_bytes().split(b"\n")[:2]
    assert torn == b'{"event": "unclaimed_case_set_aside", "subj'
    assert json.loads(whole) == {"event": "next"}
    assert record.read_bytes().endswith(b"\n")


def test_a_refusal_before_the_solve_moves_no_unclaimed_case(case, monkeypatch):
    """The case is moved only after every check of the verification's side, just before the
    solve: a refusal before it (here E1's request for another subject) leaves the case where it
    was and writes no line (the review of 4 Dec, finding 2)."""
    case.design()
    a = case.row("backbone", (1, 2, 3), 0)
    target = case.folder / "verified" / f"{a['eval_id']}.hsc"
    target.parent.mkdir()
    target.write_bytes(b"unclaimed previous evidence")
    monkeypatch.setattr(
        case,
        "check_request",
        lambda origin, verifies: Request(dict(a["x"]), origin, verifies + 1000),
    )
    with pytest.raises(f1.VerificationError, match="a request for a different subject"):
        case.run()
    assert target.read_bytes() == b"unclaimed previous evidence" and not case.calls
    assert not (case.folder / f1.UNCLAIMED_DIR).exists()
    assert not (case.folder / f1.UNCLAIMED_RECORD).exists()


class _Stop(BaseException):
    """A stop of the process (a kill) between two steps of the verification."""


def test_a_stop_between_the_line_and_the_move_leaves_the_case_for_the_next_run(
    case, monkeypatch
):
    """113.3, point (b): a stop after the record line is synced and before the move leaves the
    case in place, unsolved. The next verification writes a second line for the same move,
    makes it and solves the point; the case is moved once and never overwritten."""
    case.design()
    a = case.row("backbone", (1, 2, 3), 0)
    target = case.folder / "verified" / f"{a['eval_id']}.hsc"
    target.parent.mkdir()
    target.write_bytes(b"unclaimed previous evidence")
    write_line = f1._append_record_line

    def line_then_stop(record_file, line):
        write_line(record_file, line)
        raise _Stop

    with monkeypatch.context() as patch:
        patch.setattr(f1, "_append_record_line", line_then_stop)
        with pytest.raises(_Stop):
            case.run()
    assert target.read_bytes() == b"unclaimed previous evidence" and not case.calls
    assert not any((case.folder / f1.UNCLAIMED_DIR).iterdir())
    result = case.run()
    assert case.calls == [a["eval_id"]] and result.status == "verified_front"
    record = (case.folder / f1.UNCLAIMED_RECORD).read_text(encoding="utf-8")
    lines = [json.loads(text) for text in record.splitlines()]
    assert [line["event"] for line in lines] == ["unclaimed_case_set_aside"] * 2
    name = f"{a['eval_id']}.1.hsc"
    assert lines[0]["moved_to"] == lines[1]["moved_to"] == f"{f1.UNCLAIMED_DIR}/{name}"
    assert lines[0]["sha256"] == lines[1]["sha256"]
    moved = case.folder / f1.UNCLAIMED_DIR / name
    assert moved.read_bytes() == b"unclaimed previous evidence"
    assert [p.name for p in (case.folder / f1.UNCLAIMED_DIR).iterdir()] == [name]
    assert target.read_bytes() == f"synthetic verified subject {a['eval_id']}".encode()


@pytest.mark.skipif(os.name != "nt", reason="a junction is a reparse point of Windows")
def test_a_junction_in_place_of_the_folder_for_the_moves_is_refused(tmp_path):
    """113.3, point (b): a junction where the folder ``verified_unclaimed`` goes, which would
    send the case elsewhere, is refused before anything is written or moved."""
    import _winapi

    folder = tmp_path / "search"
    (folder / "verified").mkdir(parents=True)
    case = folder / "verified" / "7.hsc"
    case.write_bytes(b"unclaimed evidence")
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    _winapi.CreateJunction(str(elsewhere), str(folder / f1.UNCLAIMED_DIR))
    with pytest.raises(SearchEvidenceError, match="aliased"):
        f1._set_aside_unclaimed(folder, case, 7, [], "r1")
    assert case.read_bytes() == b"unclaimed evidence"
    assert not any(elsewhere.iterdir())
    assert not (folder / f1.UNCLAIMED_RECORD).exists()


def test_incomplete_ledger_tail_is_preserved(case):
    case.design()
    with case.ledger.path.open("ab") as handle:
        handle.write(b'{"eval_id":22')
    with pytest.raises(ValueError, match="incomplete final line"):
        case.run()
    assert case.ledger.path.read_bytes().endswith(b'{"eval_id":22') and not case.calls


def test_unknown_declared_slack_is_not_a_least_violating_design(case):
    case.design()
    a = case.row("backbone", (1, 2, 3), None)
    result = case.run()
    assert result.status == "incomplete_evidence"
    assert result.dispositions[a["eval_id"]] == "unmeasured_slack"
    assert a["eval_id"] not in result.diagnostic["least_violating_eval_ids"]
    assert result.diagnostic["constraints"][case.constraint]["unknown_count"] == 1


def test_negative_physical_underflow_never_becomes_feasible_at_zero_tolerance(case):
    case.design()
    a = case.row("backbone", (1, 2, 3), -5e-324)
    b = case.row("backbone", (2, 3, 4), 5e-324)
    result = case.run()
    assert result.dispositions[a["eval_id"]] == "slack_below_tolerance"
    assert [p.subject["eval_id"] for p in result.front] == [b["eval_id"]]
    assert not result.front[0].at_limit


def test_epsilon_dominance_requires_strict_improvement_on_every_axis(case):
    case.design(error=1)
    a = case.row("backbone", (-2, 0, 0), 1)
    b = case.row("backbone", (-1, 3, 2), 1)
    c = case.row("densify", (-0.99, 3, 2), 1)
    result = case.run()
    assert [p.subject["eval_id"] for p in result.front] == [a["eval_id"], b["eval_id"]]
    assert result.dispositions[c["eval_id"]] == "dominated"


def test_late_design_row_cannot_contaminate_phase1_calibration(case):
    case.design()
    extra = case.row("init", (0, 0, 0), 10)
    result = case.run()
    assert [p.subject["eval_id"] for p in result.front] == [extra["eval_id"]]
    assert extra["eval_id"] not in [e["subject"] for e in result.pair_evidence["links"]]


def test_genuine_e3_budget_stop_uses_actual_returned_design(tmp_path, monkeypatch):
    nominal = produced_nominal(tmp_path, monkeypatch, feasible=2)
    result = nominal.run()
    assert len(result.front) == 2 and len(result.pair_evidence["links"]) == 20

    def no_live(*args, **kwargs):
        pytest.fail("a completed same-budget four-phase replay entered its search")

    stopped = loop.run_search(
        no_live,
        no_live,
        **nominal.design_inputs(),
        search_identity=nominal.search_identity,
    )
    assert stopped.stop_rule == loop.STOP_BUDGET and not stopped.entered
    f1.assert_verification_current(nominal.folder, result)


@pytest.mark.parametrize(
    "tamper",
    [
        "unspent_budget",
        "missing_config",
        "inconsistent_limit",
        "seed",
        "plateau",
        "duplicate_paid_x",
    ],
)
def test_terminal_label_alone_never_authorizes_a_solve(case, tamper):
    case.design()
    case.row("backbone", (1, 2, 3), 2)
    config = read_json(case.folder / CONFIG_JSON)
    if tamper == "unspent_budget":
        config.update(settings_sha256=case.settings_sha256, solve_budget=200)
        case.record.write_config(config)
        case.record.update(
            {"stop_limits": optimizer_settings(case.settings).stop_limits()}
        )
    elif tamper == "missing_config":
        (case.folder / CONFIG_JSON).unlink()
    elif tamper == "inconsistent_limit":
        case.record.update(
            {"stop_limits": {**case.record.get("stop_limits"), "solve_budget": 20}}
        )
    elif tamper == "seed":
        case.record.update({"seed": 999})
    elif tamper == "plateau":
        case.record.update({"stop_rule": loop.STOP_PLATEAU})
    else:
        case.rewrite(lambda rows: rows[-1].update(x=rows[0]["x"]))
    files = {p.name: p.read_bytes() for p in case.folder.iterdir() if p.is_file()}
    with pytest.raises(ValueError):
        case.run()
    assert not case.calls and not (case.folder / "verified").exists()
    assert all(
        (case.folder / name).read_bytes() == data for name, data in files.items()
    )


def test_genuine_early_budget_and_original_four_phase_stop_are_read_only(
    tmp_path, monkeypatch
):
    case = produced_nominal(tmp_path, monkeypatch, budget=1)
    files = {p.name: p.read_bytes() for p in case.folder.iterdir() if p.is_file()}

    def no_dispatch(*args, **kwargs):
        pytest.fail(
            "a terminal history inspection or same-limit replay called the live algorithm"
        )

    monkeypatch.setattr(loop, "_densify_populations", no_dispatch)
    history = loop.inspect_search_history(
        case.record,
        case.spec,
        optimizer_settings(case.settings),
        base_case_id=case.base_case_id,
        search_identity=case.search_identity,
        settings_sha256=case.settings_sha256,
    )
    assert (
        history.stop_rule == loop.STOP_BUDGET
        and not history.phase1_complete
        and history.phase1_subject_ids == ()
    )
    result = case.run(port=False)
    assert result.status == "diagnostic_before_phase1" and result.front == ()
    assert all(
        (case.folder / name).read_bytes() == data for name, data in files.items()
    )
    f1.assert_verification_current(case.folder, result)


def test_genuine_extra_earlier_screening_is_archive_but_not_calibration(case):
    case.in_design = True
    case.row("base", (100, 100, 100), -10)
    extra = case.row("screening", (1, 2, 3), 2, x=611.25)
    design = case.design()
    result = case.run()
    targets = [receipt["subject"] for receipt in result.pair_evidence["links"]]
    assert extra["eval_id"] not in targets and targets == [r["eval_id"] for r in design]
    assert [p.subject["eval_id"] for p in result.front] == [extra["eval_id"]]
    assert len(targets) == 20 and result.rows[1] == extra


@pytest.mark.parametrize(
    "how",
    [
        "invented_id",
        "invented_sha",
        "damage_full_hash",
        "wrong_physical",
        "duplicate_id",
        "unregistered_port",
        "wrong_port_sha",
    ],
)
def test_c0_provenance_checked_before_epsilon_and_e1(case, how):
    case.design()
    case.row("backbone", (1, 2, 3), 2)
    if how == "invented_id":
        case.rewrite(lambda rows: rows[-1].update(run_id="no-such-invocation"))
    elif how == "invented_sha":
        case.rewrite(lambda rows: rows[-1].update(settings_sha256="a" * 64))
    elif how == "damage_full_hash":
        path = case.run_folder.state_path(case.settings_sha256)
        state = json.loads(path.read_text(encoding="utf-8"))
        state["optimizer"]["solve_budget"]["value"] += 1
        path.write_text(json.dumps(state))
    elif how == "wrong_physical":
        wrong = copy.deepcopy(case.settings)
        wrong["prices"]["toluene"]["value"] += 1
        wrong["sha256"] = settings_sha256(wrong)
        case.register_settings(wrong, "r-wrong")
        case.rewrite(
            lambda rows: rows[-1].update(
                settings_sha256=wrong["sha256"], run_id="r-wrong"
            )
        )
    elif how == "duplicate_id":
        manifest = case.run_folder.read_manifest()
        manifest["invocations"].append(manifest["invocations"][0])
        case.run_folder.manifest_path.write_text(json.dumps(manifest))
    elif how == "unregistered_port":
        case.run_id = "unregistered"
    else:
        case.settings_sha256 = "a" * 64
    before = (case.folder / "search.json").read_bytes()
    with pytest.raises(ValueError, match="C0|settings"):
        case.run()
    assert (case.folder / "search.json").read_bytes() == before and not case.calls


def test_genuinely_registered_presentation_only_source_on_historical_row(case):
    case.design()
    historical = copy.deepcopy(case.settings)
    historical["run"]["weights"] = {k: {"value": 1, "unit": "-"} for k in IDS}
    historical["sha256"] = settings_sha256(historical)
    case.register_settings(historical, "r-present")
    subject = case.row("backbone", (1, 2, 3), 2)
    case.rewrite(
        lambda rows: rows[-1].update(
            settings_sha256=historical["sha256"], run_id="r-present"
        )
    )
    result = case.run()
    assert result.front[0].subject["eval_id"] == subject["eval_id"]
    assert ("r-present", historical["sha256"]) in result.generation.invocations
    f1.assert_verification_current(case.folder, result)


@pytest.mark.parametrize("mode", ["below", "above", "fixed"])
def test_checks_held_variables_and_both_bounds_of_the_physical_domain(tmp_path, mode):
    case = Nominal(tmp_path, fixed=True)
    case.design()
    var = case.spec.candidates[0 if mode != "fixed" else 1]
    x = {
        **case.spec.held,
        var.id: {
            "below": var.lower - 1,
            "above": var.upper + 1,
            "fixed": var.initial + 0.1,
        }[mode],
    }
    case.row("backbone", (1, 2, 3), 2, x=x)
    before = (case.folder / "search.json").read_bytes()
    with pytest.raises(ValueError, match="physical domain"):
        case.run()
    assert not case.calls and (case.folder / "search.json").read_bytes() == before


@pytest.mark.parametrize(
    "mode",
    [
        "case_bytes",
        "zero_paid_resume",
        "config",
        "ledger_bytes",
        "case_report",
        "missing_hsc",
        "c0_state",
    ],
)
def test_generation_checks_all_case_and_terminal_evidence_even_without_a_new_paid_row(
    case, mode
):
    case.design()
    subject = case.row("backbone", (1, 2, 3), 2)
    result = case.run()
    assert len(result.generation.cases) == 1
    target = case.folder / "verified" / f"{subject['eval_id']}.hsc"
    import hashlib

    assert result.generation.cases == (
        (subject["eval_id"], hashlib.sha256(target.read_bytes()).hexdigest()),
    )
    f1.assert_verification_current(case.folder, result)
    paid = case.ledger.search_row_count()
    if mode == "case_bytes":
        target.write_bytes(b"replacement with a valid-looking file name")
    elif mode == "zero_paid_resume":
        case.record.update({"stop_rule": None})
    elif mode == "config":
        config = read_json(case.folder / CONFIG_JSON)
        config["solve_budget"] += 1
        case.record.write_config(config)
    elif mode == "ledger_bytes":
        with case.ledger.path.open("ab") as file:
            file.write(b"\n")
    elif mode == "case_report":
        result.front[0].verify["metrics"]["capex_MUSD"] += 5
    elif mode == "c0_state":
        path = case.run_folder.state_path(case.settings_sha256)
        state = json.loads(path.read_text(encoding="utf-8"))
        state["optimizer"]["solve_budget"]["value"] += 1
        path.write_text(json.dumps(state))
    else:
        target.unlink()
    with pytest.raises(ValueError, match="changed|differ|missing|damaged"):
        f1.assert_verification_current(case.folder, result)
    assert case.ledger.search_row_count() == paid


def test_cannot_replace_a_prior_case_while_another_new_candidate_is_being_verified(
    case, monkeypatch
):
    case.design()
    a = case.row("backbone", (1, 3, 2), 2)
    case.row("backbone", (3, 1, 2), 2)
    original = case.evaluate

    def replaces_prior(request):
        if case.calls:
            (case.folder / "verified" / f"{a['eval_id']}.hsc").write_bytes(
                b"unexpected replacement"
            )
        return original(request)

    monkeypatch.setattr(case, "evaluate", replaces_prior)
    with pytest.raises(ValueError, match="changed after F1 observed"):
        case.run()


def test_redirect_at_the_lexical_search_root_precedes_lock_creation(case, monkeypatch):
    import stat
    from types import SimpleNamespace

    from sketch2sim.optim.evaluator import LOCK_NAME

    case.design()
    lock = case.folder / LOCK_NAME
    assert not lock.exists()
    real_lstat = Path.lstat

    def redirected(path):
        original = real_lstat(path)
        if path == case.folder:
            return SimpleNamespace(
                st_mode=original.st_mode,
                st_nlink=1,
                st_file_attributes=getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400),
            )
        return original

    monkeypatch.setattr(Path, "lstat", redirected)
    with pytest.raises(ValueError, match="aliased"):
        case.run()
    assert not lock.exists() and not case.calls


@pytest.mark.parametrize("missing", ["objective", "slack"])
@pytest.mark.parametrize("has_known_candidate", [False, True])
def test_unknown_competitor_never_proves_an_empty_or_complete_front(
    case, missing, has_known_candidate
):
    case.design()
    if has_known_candidate:
        case.row("backbone", (3, 4, 2), 2)
    a = case.row("backbone", (1, 1, 1), None if missing == "slack" else 3)
    if missing == "objective":
        case.rewrite(lambda rows: rows[-1]["metrics"].update(capex_MUSD=None))
    result = case.run()
    assert (
        result.status == "incomplete_evidence" and not result.front and not case.calls
    )
    assert result.dispositions[a["eval_id"]] == (
        "missing_objective" if missing == "objective" else "unmeasured_slack"
    )


def test_observed_violating_slack_is_sufficient_to_exclude_a_missing_objective(case):
    case.design()
    excluded = case.row("backbone", (1, 1, 1), -2)
    case.rewrite(lambda rows: rows[-1]["metrics"].update(capex_MUSD=None))
    result = case.run()
    assert (
        result.status == "diagnostic_no_feasible"
        and not result.front
        and not case.calls
    )
    assert result.dispositions[excluded["eval_id"]] == "slack_below_tolerance"


def test_screened_out_variable_is_held_after_morris_with_log_scaling(tmp_path):
    case = Nominal(tmp_path, screened=True)
    active, held = case.spec.candidates
    case.record.set(
        "e4",
        {
            "active_variables": [active.id],
            "scaling": {active.id: "log"},
            "rules": {},
            "source": "fixture's prior kept-variable decision",
        },
    )
    case.design()
    result = case.run(port=False)
    assert result.phase1_complete and len(result.pair_evidence["links"]) >= 20
    assert any(
        r["origin"] == "screening" and r["x"][held.id] != held.initial
        for r in result.rows
    )
    x = {**case.spec.held, active.id: 611.2, held.id: (held.initial + held.upper) / 2}
    case.row("densify", (0, 0, 0), 2, x=x)
    before = (case.folder / "search.json").read_bytes()
    with pytest.raises(ValueError, match="held by the accepted E4 domain"):
        case.run()
    assert not case.calls and (case.folder / "search.json").read_bytes() == before


def test_f1_missing_input_diagnostic_preserves_e3_live_objective_stop(case):
    case.design()
    case.row("backbone", (1, 2, 3), 2)
    case.rewrite(lambda rows: rows[-1]["metrics"].update(capex_MUSD=None))
    assert case.run().status == "incomplete_evidence"
    config = read_json(case.folder / CONFIG_JSON)
    historical = case.run_folder.read_state(config["settings_sha256"])
    with pytest.raises(loop.ObjectiveMissing, match="capex_MUSD"):
        loop.run_search(
            case.evaluate,
            lambda: case.ledger.rows,
            **{
                **case.design_inputs(),
                "settings": optimizer_settings(historical),
                "settings_sha256": historical["sha256"],
            },
            search_identity=case.search_identity,
        )
    assert not case.calls


def test_changing_both_generation_pins_and_disk_does_not_authorize_a_replacement(case):
    from dataclasses import replace

    from sketch2sim.optim.run_folder import sha256_file

    case.design()
    subject = case.row("backbone", (1, 2, 3), 2)
    result = case.run()
    target = case.folder / "verified" / f"{subject['eval_id']}.hsc"
    target.write_bytes(b"changed after observation")
    reseated = replace(
        result,
        generation=replace(
            result.generation, cases=((subject["eval_id"], sha256_file(target)),)
        ),
    )
    with pytest.raises(ValueError, match="different from its observed generation"):
        f1.assert_verification_current(case.folder, reseated)


def test_present_answered_variables_must_agree_with_the_producing_search(case):
    case.design(feasible=1)
    path = case.folder / "variables.json"
    answered = case.variables.as_json()
    path.write_text(json.dumps(answered))
    assert case.run(port=False).status == "verification_required"
    answered["variables"][0]["confidence"] = 0.4
    path.write_text(json.dumps(answered))
    before = (case.folder / "search.json").read_bytes()
    with pytest.raises(ValueError, match="answered variables"):
        case.run()
    assert not case.calls and (case.folder / "search.json").read_bytes() == before


def test_bound_port_cannot_switch_c0_source_between_the_request_and_native_check(
    case, monkeypatch
):
    case.design(feasible=1)
    request = case.check_request

    def switches(origin, verifies):
        check = request(origin, verifies)
        case.run_id = "undeclared-after-request"
        return check

    monkeypatch.setattr(case, "check_request", switches)
    with pytest.raises(ValueError, match="invocation changed before the verify"):
        case.run()
    assert not case.calls and not (case.folder / "verified").exists()


@pytest.mark.parametrize("action", ["close", "evaluate"])
def test_lease_keeps_e1_writer_stable_through_interrupted_publication(tmp_path, action):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event, get_ident

    from sketch2sim.optim.evaluator import LOCK_NAME, EvaluatorError, _Lock

    from .test_evaluator import StubEngine, build

    data, frozen = cs4_json(), settings()
    folder = (
        tmp_path
        / "run"
        / "search"
        / search_identity(SHA, parse_variables(data), frozen).search_id
    )
    _, e = build(
        tmp_path,
        data=data,
        settings_data=frozen,
        folder=folder,
        metrics_engine=StubEngine(),
    )
    owner = get_ident()
    attempted, acquired = Event(), Event()
    real = e._operation_lock

    class WatchedLock:
        def __enter__(self):
            if get_ident() != owner:
                attempted.set()
            real.acquire()
            if get_ident() != owner:
                acquired.set()
            return self

        def __exit__(self, *args):
            real.release()

    e._operation_lock = WatchedLock()
    try:
        before = e.evaluate(e.base_request()).row
        with ThreadPoolExecutor(max_workers=1) as worker:
            with pytest.raises(RuntimeError, match="interrupted"):
                with f1.verification_source_lock(folder, e):
                    with pytest.raises(EvaluatorError, match="active operation"):
                        e.close()
                    with pytest.raises(EvaluatorError, match="read-only"):
                        e.evaluate(e.base_request())
                    operation = (
                        e.close
                        if action == "close"
                        else lambda: e.evaluate(e.base_request())
                    )
                    future = worker.submit(operation)
                    assert (
                        attempted.wait(5)
                        and not acquired.is_set()
                        and not future.done()
                    )
                    with pytest.raises(EvaluatorError, match="another Evaluator"):
                        _Lock(folder / LOCK_NAME)
                    raise RuntimeError("interrupted publisher")
            returned = future.result(timeout=5)
            assert acquired.is_set()
        if action == "evaluate":
            assert returned.served and returned.row == before
        else:
            assert returned is None
            reopened = _Lock(folder / LOCK_NAME)
            reopened.release()
    finally:
        e.close()


@pytest.mark.parametrize(
    "field,where",
    [
        ("search_id", "entry"),
        ("base_case_id", "entry"),
        ("manifest_sha256", "m2"),
        ("search_id", "m2"),
        ("base_case_id", "m2"),
    ],
)
def test_c0_row_producer_may_omit_legacy_claims_but_cannot_contradict_its_search(
    case, field, where
):
    case.design()
    case.row("backbone", (1, 2, 3), 1)
    case.run_folder.run_id = "r-test"
    field_value = {field: "other-base" if field == "base_case_id" else "f" * 64}
    case.run_folder.update_invocation(
        **(field_value if where == "entry" else {"m2": field_value})
    )
    before = (case.folder / "search.json").read_bytes()
    with pytest.raises(
        ValueError, match="C0 invocation .*different search, base or source"
    ):
        case.run()
    assert not case.calls and (case.folder / "search.json").read_bytes() == before


@pytest.mark.parametrize(
    "association",
    [
        "presentation",
        "wrong_search",
        "wrong_base",
        "wrong_stop",
        "first_purpose",
        "incomplete",
        "legacy_row",
        "actual_zero_paid",
    ],
)
def test_twenty_of_two_hundred_needs_producing_stop_evidence(case, association):
    case.in_design = True
    case.row("base", (100, 100, 100), -1)
    for _ in range(19):
        case.row("screening", (100, 100, 100), -1)
    case.in_design = False
    small = copy.deepcopy(case.settings)
    small["optimizer"]["solve_budget"]["value"] = 20
    small["sha256"] = settings_sha256(small)
    case.register_settings(small, "r-presentation")
    # An equal-projection snapshot supplied for a report is never evidence of which
    # optimizer invocation incurred this exact twenty-row paid limit.
    terminal = {
        "purpose": "search",
        "disposition": "complete",
        "search_id": case.search_identity.search_id,
        "base_case_id": case.base_case_id,
        "stop_rule": loop.STOP_BUDGET,
        "settings_sha256": small["sha256"],
        "paid_before": 20,
        "paid_after": 20,
        "paid_this_invocation": 0,
    }
    if association == "legacy_row":
        case.rewrite(
            lambda rows: rows[-1].update(
                run_id="r-presentation", settings_sha256=small["sha256"]
            )
        )
    elif association != "presentation":
        if association == "wrong_search":
            terminal["search_id"] = "f" * 64
        elif association == "wrong_base":
            terminal["base_case_id"] = "unrelated"
        elif association == "wrong_stop":
            terminal["stop_rule"] = loop.STOP_COLLAPSE
        elif association == "first_purpose":
            terminal["purpose"] = "first-e1"
        elif association == "incomplete":
            terminal["disposition"] = "incomplete"
        case.run_folder.update_invocation(
            search_id=terminal["search_id"],
            base_case_id=terminal["base_case_id"],
            m2=terminal,
        )
    case.record.update(
        {
            "stop_rule": loop.STOP_BUDGET,
            "stop_limits": optimizer_settings(small).stop_limits(),
        }
    )
    before = (case.folder / "search.json").read_bytes()

    def inspect():
        return f1.verify_front(
            case.record,
            case.variables,
            small,
            base_case_id=case.base_case_id,
            manifest_sha256=SHA,
        )

    if association in ("legacy_row", "actual_zero_paid"):
        result = inspect()
        assert result.status == "diagnostic_before_phase1"
        assert dict(result.generation.invocations)["r-presentation"] == small["sha256"]
        if association == "actual_zero_paid":
            case.run_folder.update_invocation(m2={**terminal, "stop_rule": None})
            with pytest.raises(ValueError, match="no producing C0"):
                f1.assert_verification_current(case.folder, result)
    else:
        with pytest.raises(ValueError, match="no producing C0"):
            inspect()
    assert (case.folder / "search.json").read_bytes() == before and not case.calls


def test_report_snapshot_and_equal_hash_neighbours_never_become_search_producers(case):
    case.design()
    paid = case.row("backbone", (1, 2, 3), 2)
    baseline = case.run()
    case.register_settings(case.settings, "same-bytes-elsewhere")
    case.run_folder.update_invocation(search_id="f" * 64, base_case_id="foreign")
    presentation = copy.deepcopy(case.settings)
    presentation["run"]["weights"] = {k: {"value": 1, "unit": "-"} for k in IDS}
    presentation["sha256"] = settings_sha256(presentation)
    case.register_settings(presentation, "presentation")
    case.run_folder.update_invocation(search_id="f" * 64)
    result = f1.verify_front(
        case.record,
        case.variables,
        presentation,
        base_case_id=case.base_case_id,
        manifest_sha256=SHA,
    )
    assert (
        result.generation == baseline.generation
        and result.front[0].subject["eval_id"] == paid["eval_id"]
    )
    assert "presentation" not in dict(
        result.generation.invocations
    ) and "same-bytes-elsewhere" not in dict(result.generation.invocations)
    f1.assert_verification_current(case.folder, result)


def test_known_configuration_does_not_turn_unlinked_lower_budget_presentation_into_the_funder(
    case,
):
    case.design()
    config = read_json(case.folder / CONFIG_JSON)
    receipt = "r-limit-" + config["settings_sha256"]
    case.run_folder.run_id = receipt
    case.run_folder.update_invocation(m2={})
    before = (case.folder / "search.json").read_bytes()
    with pytest.raises(ValueError, match="no producing C0"):
        case.run()
    assert not case.calls and (case.folder / "search.json").read_bytes() == before


def test_partial_m2_search_with_paid_rows_cannot_turn_its_retained_budget_label_into_a_finished_run(
    tmp_path, monkeypatch
):
    case = produced_nominal(tmp_path, monkeypatch, budget=1)
    case.run_folder.run_id = case.run_id
    case.run_folder.update_invocation(
        m2={
            "purpose": "search",
            "disposition": "incomplete",
            "stop_rule": loop.STOP_BUDGET,
            "search_id": case.search_identity.search_id,
            "base_case_id": case.base_case_id,
            "incomplete_subproblems": [{"solver_status": 5}],
        }
    )
    with pytest.raises(ValueError, match="no producing C0"):
        case.run(port=False)


def _paid_generation(case):
    return terminal_generation_sha256(
        case.run_folder, case.search_identity, case.base_case_id, case.ledger.rows
    )


def _terminal_ids(case):
    return [
        run_id
        for run_id, _ in terminal_invocation_settings(
            case.run_folder,
            case.search_identity,
            case.base_case_id,
            case.record.get("stop_rule"),
        )
    ]


def _report_observed_stop(case):
    """Publish the actual E3 entry result of A and the actual no-entry replay from B."""
    amount = case.ledger.search_row_count()
    generation = _paid_generation(case)
    assert case.search_result.entered is True
    source = {
        "purpose": "search",
        "search_id": case.search_identity.search_id,
        "base_case_id": case.base_case_id,
        "disposition": "complete",
        "entered": True,
        "stop_rule": case.search_result.stop_rule,
        "paid_before": 0,
        "paid_after": amount,
        "paid_this_invocation": amount,
        "terminal_generation_sha256": generation,
        "incomplete_subproblems": [],
    }
    case.run_folder.run_id = case.run_id
    case.run_folder.update_invocation(m2=source)
    case.register_settings(case.settings, "unchanged-reader")
    ledger = case.ledger.path.read_bytes()
    replay = loop.run_search(
        lambda request: pytest.fail("unchanged E3 replay called E1"),
        lambda: case.ledger.rows,
        **case.design_inputs(),
        search_identity=case.search_identity,
    )
    assert replay.entered is False and replay.stop_rule == case.search_result.stop_rule
    assert (
        case.ledger.path.read_bytes() == ledger and _paid_generation(case) == generation
    )
    observed = {
        "purpose": "search",
        "search_id": case.search_identity.search_id,
        "base_case_id": case.base_case_id,
        "disposition": "complete",
        "entered": replay.entered,
        "stop_rule": replay.stop_rule,
        "paid_before": amount,
        "paid_after": amount,
        "paid_this_invocation": 0,
        "incomplete_subproblems": [],
        "observed_terminal": {
            "source_run_ids": [case.run_id],
            "stop_rule": replay.stop_rule,
            "generation_sha256": generation,
        },
    }
    return source, observed


def test_entered_false_replay_and_interrupted_attempt_retain_only_the_actual_e3_source(
    tmp_path, monkeypatch
):
    case = produced_nominal(tmp_path, monkeypatch, feasible=1)
    source, observed = _report_observed_stop(case)
    prior = case.run()
    assert (
        len(prior.front) == 1
        and _paid_generation(case) == source["terminal_generation_sha256"]
    )
    for disposition in ("measuring", "failed", "complete"):
        receipt = {**observed, "disposition": disposition}
        if disposition != "complete":
            del receipt["entered"], receipt["stop_rule"]
        case.run_folder.run_id = "unchanged-reader"
        case.run_folder.update_invocation(m2=receipt)
        assert _terminal_ids(case) == [case.run_id]
        assert case.run(port=False).generation == prior.generation
        f1.assert_verification_current(case.folder, prior)
    # A genuine historical closer predates the internal digest. The protected current
    # generation, paid slice and independent completed A account still establish it.
    case.run_folder.run_id = case.run_id
    legacy = {
        k: v
        for k, v in source.items()
        if k not in ("entered", "terminal_generation_sha256")
    }
    case.run_folder.update_invocation(m2=legacy)
    assert _terminal_ids(case) == [case.run_id]


def test_unverified_or_self_supporting_observations_cannot_hide_a_genuine_close(
    tmp_path, monkeypatch
):
    case = produced_nominal(tmp_path, monkeypatch)
    source, observed = _report_observed_stop(case)
    proof = observed["observed_terminal"]
    attempted = [
        {**observed, "observed_terminal": None},
        {k: v for k, v in observed.items() if k != "observed_terminal"},
        {**observed, "entered": True},
        {**observed, "disposition": "incomplete"},
        {**observed, "stop_rule": loop.STOP_PLATEAU},
        {**observed, "paid_after": observed["paid_after"] - 1},
        {**observed, "paid_before": False},
        {**observed, "paid_before": 0},
        {**observed, "settings_sha256": "3" * 64},
        {**observed, "paid_this_invocation": False},
        {**observed, "incomplete_subproblems": [{"solver_status": 5}]},
        {**observed, "terminal_generation_sha256": proof["generation_sha256"]},
    ]
    for bad_ids in ([], ["unchanged-reader"], ["absent"], [case.run_id, case.run_id]):
        attempted.append(
            {**observed, "observed_terminal": {**proof, "source_run_ids": bad_ids}}
        )
    for bad in (
        {"generation_sha256": "1" * 64},
        {"generation_sha256": True},
        {"stop_rule": "plateau"},
    ):
        attempted.append({**observed, "observed_terminal": {**proof, **bad}})
    for receipt in attempted:
        case.run_folder.update_invocation(m2=receipt)
        with pytest.raises(ValueError):
            _terminal_ids(case)
    case.run_folder.update_invocation(m2=observed)
    case.register_settings(case.settings, "reader-two")
    case.run_folder.update_invocation(
        m2={
            **observed,
            "observed_terminal": {**proof, "source_run_ids": ["unchanged-reader"]},
        }
    )
    with pytest.raises(ValueError, match="independent closing source"):
        _terminal_ids(case)
    case.run_folder.update_invocation(m2=observed)
    assert _terminal_ids(case) == [case.run_id]
    case.run_folder.run_id = case.run_id
    for damaged in (
        {},
        {**source, "disposition": "incomplete"},
        {**source, "terminal_generation_sha256": "2" * 64},
        {**source, "paid_after": 1},
    ):
        case.run_folder.update_invocation(m2=damaged)
        with pytest.raises(ValueError, match="independent closing source"):
            _terminal_ids(case)
    case.run_folder.update_invocation(m2=source)
    case.register_settings(fixture_settings(case.settings, 45), "incorrect-funding")
    case.run_folder.update_invocation(m2=observed)
    with pytest.raises(ValueError, match="stop or limits"):
        _terminal_ids(case)
    case.run_folder.update_invocation(m2={})
    # A genuinely entered C with a failed native result still decides this extent.
    case.register_settings(case.settings, "conflicting-closer")
    case.run_folder.update_invocation(
        m2={
            **{k: v for k, v in observed.items() if k != "observed_terminal"},
            "entered": True,
            "disposition": "incomplete",
            "incomplete_subproblems": [{"solver_status": 5}],
        }
    )
    assert _terminal_ids(case) == []
    with pytest.raises(ValueError, match="no producing C0"):
        case.run()
    assert not case.calls


def test_genuine_changed_limit_can_follow_a_proved_observer_at_the_same_paid_extent(
    tmp_path, monkeypatch
):
    case = produced_nominal(tmp_path, monkeypatch)
    source, observed = _report_observed_stop(case)
    case.run_folder.update_invocation(m2=observed)
    amount = case.ledger.search_row_count()
    changed = fixture_settings(case.settings, amount - 1)
    case.register_settings(changed, "changed-limit")
    ledger = case.ledger.path.read_bytes()
    closed = loop.run_search(
        case.evaluate,
        lambda: case.ledger.rows,
        **{
            **case.design_inputs(),
            "settings": optimizer_settings(changed),
            "settings_sha256": changed["sha256"],
        },
        search_identity=case.search_identity,
    )
    assert closed.entered is True and closed.stop_rule == source["stop_rule"]
    assert ledger == case.ledger.path.read_bytes()
    generation = _paid_generation(case)
    assert generation != source["terminal_generation_sha256"]
    case.run_folder.update_invocation(
        m2={
            **source,
            "entered": closed.entered,
            "paid_before": amount,
            "paid_after": amount,
            "paid_this_invocation": 0,
            "terminal_generation_sha256": generation,
        }
    )
    assert _terminal_ids(case) == ["changed-limit"]
    # B's older A generation can be proved only from A's own preserved receipt.
    case.run_folder.run_id = case.run_id
    case.run_folder.update_invocation(
        m2={k: v for k, v in source.items() if k != "terminal_generation_sha256"}
    )
    with pytest.raises(ValueError, match="independent closing source"):
        _terminal_ids(case)


def test_repeated_authentic_zero_paid_closes_keep_the_current_producer(
    tmp_path, monkeypatch
):
    case = produced_nominal(tmp_path, monkeypatch, budget=21)
    source, unused_observer = _report_observed_stop(case)
    before = case.ledger.path.read_bytes()
    extent = case.ledger.search_row_count()
    predecessor_id = case.run_id
    predecessor = source
    for budget in (20, 19, 18):
        name = f"close-at-{budget}"
        settings = fixture_settings(case.settings, budget)
        case.register_settings(settings, name)
        old_proof = {
            "source_run_ids": [predecessor_id],
            "generation_sha256": predecessor["terminal_generation_sha256"],
            "stop_rule": predecessor["stop_rule"],
        }
        staged = {
            "purpose": "search",
            "search_id": case.search_identity.search_id,
            "base_case_id": case.base_case_id,
            "disposition": "measuring",
            "paid_before": extent,
            "predecessor_terminal": old_proof,
        }
        case.run_folder.update_invocation(m2=staged)
        result = loop.run_search(
            case.evaluate,
            lambda: case.ledger.rows,
            **{
                **case.design_inputs(),
                "settings": optimizer_settings(settings),
                "settings_sha256": settings["sha256"],
            },
            search_identity=case.search_identity,
        )
        assert result.entered and result.stop_rule == loop.STOP_BUDGET
        assert case.ledger.path.read_bytes() == before
        # M2 validates the material before recording the returned close in C0.
        assert not list(
            terminal_invocation_settings(
                case.run_folder,
                case.search_identity,
                case.base_case_id,
                result.stop_rule,
                publishing_run_id=name,
            )
        )
        receipt = {
            **staged,
            "entered": True,
            "disposition": "complete",
            "paid_after": extent,
            "paid_this_invocation": 0,
            "stop_rule": result.stop_rule,
            "events": result.events,
            "incomplete_subproblems": [],
            "terminal_generation_sha256": _paid_generation(case),
        }
        case.run_folder.update_invocation(m2=receipt)
        assert _terminal_ids(case) == [name]
        if budget == 20:
            # The second reduced limit can also follow an independently attested observer.
            case.register_settings(settings, "observe-at-20")
            observed = copy.deepcopy(unused_observer)
            observed.update(
                events=[],
                observed_terminal={
                    "source_run_ids": [name],
                    "generation_sha256": receipt["terminal_generation_sha256"],
                    "stop_rule": result.stop_rule,
                },
            )
            case.run_folder.update_invocation(m2=observed)
            assert _terminal_ids(case) == [name]
        predecessor_id, predecessor = name, receipt

    case.run(port=False)
    case.run_folder.run_id = predecessor_id
    for bad_prior in (
        {**old_proof, "source_run_ids": [predecessor_id]},
        {**old_proof, "source_run_ids": ["observe-at-20"]},
        {**old_proof, "generation_sha256": "0" * 64},
    ):
        case.run_folder.update_invocation(
            m2={**receipt, "predecessor_terminal": bad_prior}
        )
        with pytest.raises(ValueError):
            _terminal_ids(case)
    # An old conflicting closer whose generation was never established cannot be ignored.
    case.register_settings(settings, "unqualified")
    case.run_folder.update_invocation(
        m2={
            **{k: v for k, v in receipt.items() if k != "predecessor_terminal"},
            "terminal_generation_sha256": "f" * 64,
        }
    )
    with pytest.raises(ValueError):
        _terminal_ids(case)


def test_present_search_events_must_agree_with_observer_and_closing_status(
    tmp_path, monkeypatch
):
    case = produced_nominal(tmp_path, monkeypatch, feasible=2, budget=27)
    source, observed = _report_observed_stop(case)
    actual_events = case.search_result.events
    assert actual_events
    case.run_folder.update_invocation(m2={**observed, "events": actual_events})
    with pytest.raises(ValueError):
        case.run()
    assert not case.calls
    case.run_folder.update_invocation(m2={**observed, "events": []})
    case.run_folder.run_id = case.run_id
    altered = copy.deepcopy(actual_events)
    event = next(e for e in altered if "backbone_run" in e)
    for reason, status in (
        ("solver_unsuccessful", 5),
        ("call_limit", 0),
        ("solver_finished", 5),
    ):
        event.update(reason=reason, solver_status=status)
        case.run_folder.update_invocation(m2={**source, "events": altered})
        with pytest.raises(ValueError):
            case.run()
        assert not case.calls


@pytest.mark.parametrize(
    "change,expected",
    [
        ({}, True),
        ({"reason": "native_radius_exit_without_feasible_point"}, False),
        ({"reason": "allowance_spent", "solver_status": 6}, False),
        ({"solver_status": None, "solver_success": None}, False),
        ({"solver_status": False}, False),
        ({"solver_success": None}, False),
        ({"solver_status": 1, "solver_success": 1}, False),
        (
            {
                "reason": "allowance_spent",
                "solver_status": 6,
                "objective_calls": 8,
                "remaining_calls": 0,
            },
            True,
        ),
        (
            {"reason": "allowance_spent", "solver_status": 6, "remaining_calls": 0},
            False,
        ),
        (
            {
                "reason": "solver_finished",
                "solver_status": 6,
                "solver_success": True,
                "objective_calls": 8,
                "remaining_calls": 0,
            },
            False,
        ),
        (
            {"reason": "solver_finished", "solver_status": 6, "solver_success": True},
            True,
        ),
        ({"reason": "call_limit", "solver_status": 5}, True),
        (
            {"reason": "solver_finished", "solver_status": 5, "solver_success": True},
            False,
        ),
        ({"reason": "solver_finished", "solver_status": 6}, False),
        (
            {"reason": "solver_finished", "solver_status": 1, "solver_success": True},
            True,
        ),
        (
            {
                "reason": "native_radius_exit_without_feasible_point",
                "caps": {"capex": 2.0},
                "cap_outcome": "no cap-feasible point found, not proof that the caps cannot be met",
            },
            True,
        ),
        (
            {
                "reason": "native_radius_exit_without_feasible_point",
                "caps": {"capex": 2.0},
            },
            False,
        ),
        (
            {
                "reason": "solver_finished",
                "caps": {"capex": 2.0},
                "cap_outcome": "no cap-feasible point found, not proof that the caps cannot be met",
            },
            False,
        ),
        (
            {"reason": "hidden_failure", "solver_status": 3, "solver_success": True},
            True,
        ),
    ],
)
def test_native_termination_receipt_uses_returned_status_caps_and_exact_calls(
    change, expected
):
    from sketch2sim.optim.search_evidence import _events_agree

    # The complete fields used by BackboneRun.report for an uncapped status-0
    # return after seven calls. A failed native success flag does not undo status 0.
    event = {
        "backbone_run": 1,
        "name": "min capex_MUSD (augmented)",
        "reason": "solver_finished",
        "solver_status": 0,
        "solver_success": False,
        "caps": {},
        "allowance": 8,
        "objective_calls": 7,
        "remaining_calls": 1,
        "new_rows": 5,
        "served_calls": 2,
        "best_eval_id": 2,
        **change,
    }
    assert _events_agree({"events": [event], "incomplete_subproblems": []}) is expected


def test_public_terminal_refuses_contradictory_native_return_before_cold_verification(
    tmp_path, monkeypatch
):
    guarded_policy(tmp_path, monkeypatch)
    # Keep the actual SciPy backbone; deterministic cache hits finish the later
    # densification phase without performing GP fits in this record-reader test.
    monkeypatch.setattr(
        loop._FourPhaseSearch,
        "_proposal",
        lambda self, rows, centre, *args: (centre["x"], {}),
    )
    case = Nominal(tmp_path, budget=37, backbone_evals_per_run=8)
    case.measured_feasible = 1
    case.in_design = True
    case.search_result = loop.run_search(
        case.evaluate,
        lambda: case.ledger.rows,
        **case.design_inputs(),
        search_identity=case.search_identity,
    )
    case.in_design = False
    assert case.search_result.stop_rule == loop.STOP_COLLAPSE
    source, _ = _report_observed_stop(case)
    result = case.search_result
    source["events"] = result.events
    source["incomplete_subproblems"] = [
        {
            "name": run.name,
            "reason": run.reason,
            "new_rows": run.new_rows,
            "served": run.served_calls,
            "solver_status": run.solver_status,
        }
        for run in result.backbone.runs
        if not run.completed
    ]
    case.run_folder.run_id = case.run_id
    case.run_folder.update_invocation(m2=source)
    assert _terminal_ids(case) == [case.run_id]
    case.run(port=False)
    ledger = case.ledger.path.read_bytes()
    for patch in (
        {"reason": "native_radius_exit_without_feasible_point", "solver_status": 0},
        {"reason": "allowance_spent", "solver_status": 6, "remaining_calls": 7},
        {"reason": "solver_finished", "solver_status": None, "solver_success": None},
    ):
        changed = copy.deepcopy(result.events)
        selected = next(event for event in changed if event.get("backbone_run") == 1)
        assert selected["caps"] == {}
        selected.update(patch)
        case.run_folder.update_invocation(m2={**source, "events": changed})
        assert _terminal_ids(case) == []
        with pytest.raises(ValueError, match="producing C0"):
            case.run()
        assert case.ledger.path.read_bytes() == ledger and not case.calls


def test_old_and_budget_interrupted_native_events_do_not_invent_a_return():
    from sketch2sim.optim.search_evidence import _events_agree

    assert _events_agree({"events": [{"backbone_run": 1, "reason": "solver_finished"}]})
    assert _events_agree(
        {"events": [{"backbone_run": 1, "reason": "call_limit", "solver_status": 5}]}
    )
    partial = {
        "name": "min capex",
        "reason": "solve_budget",
        "solver_status": None,
        "new_rows": 1,
        "served": 1,
    }
    event = {
        "backbone_run": 1,
        "reason": "solve_budget",
        "name": "min capex",
        "solver_status": None,
        "solver_success": None,
        "new_rows": 1,
        "served_calls": 1,
    }
    assert _events_agree({"events": [event], "incomplete_subproblems": [partial]})


def test_pre_e4_budget_stop_cannot_be_authenticated_as_a_no_entry_observation(
    tmp_path, monkeypatch
):
    case = produced_nominal(tmp_path, monkeypatch, budget=1)
    digest = _paid_generation(case)
    source = {
        "purpose": "search",
        "search_id": case.search_identity.search_id,
        "base_case_id": case.base_case_id,
        "entered": True,
        "disposition": "complete",
        "stop_rule": case.search_result.stop_rule,
        "paid_before": 0,
        "paid_after": 1,
        "paid_this_invocation": 1,
        "terminal_generation_sha256": digest,
    }
    case.run_folder.update_invocation(m2=source)
    case.register_settings(case.settings, "claimed-reader")
    case.run_folder.update_invocation(
        m2={
            **{k: v for k, v in source.items() if k != "terminal_generation_sha256"},
            "entered": False,
            "paid_before": 1,
            "paid_this_invocation": 0,
            "observed_terminal": {
                "source_run_ids": [case.run_id],
                "generation_sha256": digest,
                "stop_rule": source["stop_rule"],
            },
        }
    )
    with pytest.raises(ValueError, match="E3's unchanged generation"):
        _terminal_ids(case)


def test_generation_digest_covers_paid_e3_evidence_and_survives_reporting_rows(
    tmp_path, monkeypatch
):
    from sketch2sim.optim.engine.record import SCREENING_JSON
    from sketch2sim.optim.spec_manifest import canonical_json

    case = produced_nominal(tmp_path, monkeypatch, feasible=1)
    search = read_json(case.folder / "search.json")
    fields = (
        "search_id",
        "manifest_sha256",
        "variables_sha256",
        "settings_identity_sha256",
        "evaluation_code_version",
        "seed",
        "e4",
        "frame",
        "reference_point",
        "stop_limits",
        "stop_rule",
    )
    paid = [r for r in case.ledger.rows if r["origin"] in SEARCH_ORIGINS]
    expected = sha256_bytes(
        canonical_json(
            {
                "search_id": case.search_identity.search_id,
                "base_case_id": case.base_case_id,
                "search": {key: search[key] for key in fields if key in search},
                "optimizer_config": read_json(case.folder / CONFIG_JSON),
                "screening": read_json(case.folder / SCREENING_JSON),
                "paid_row_sha256": [
                    sha256_bytes(canonical_json(dict(row))) for row in paid
                ],
            }
        )
    )
    assert _paid_generation(case) == expected
    assert len(case.run().front) == 1 and _paid_generation(case) == expected
    changed = [{**paid[0], "run_id": "different-producer"}, *paid[1:]]
    assert (
        terminal_generation_sha256(
            case.run_folder, case.search_identity, case.base_case_id, changed
        )
        != expected
    )
    case.record.update({"seed": search["seed"] + 1})
    assert _paid_generation(case) != expected


def _split_terminal(case, *, last_settings=None):
    """Give two real C0 invocations the distinct paid portions of a generated E3 ledger."""
    last = "r-last"
    last_settings = last_settings or case.settings
    case.register_settings(last_settings, last)
    paid_ids = [r["eval_id"] for r in case.ledger.rows if r["origin"] in SEARCH_ORIGINS]
    split = len(paid_ids) // 2

    def writers(rows):
        for r in rows:
            if r["eval_id"] > paid_ids[split - 1]:
                r.update(run_id=last, settings_sha256=last_settings["sha256"])

    case.rewrite(writers)

    def receipt(run_id, before, after, count):
        case.run_folder.run_id = run_id
        account = {
            "purpose": "search",
            "disposition": "complete",
            "stop_rule": loop.STOP_BUDGET,
            "search_id": case.search_identity.search_id,
            "base_case_id": case.base_case_id,
            "paid_before": before,
            "paid_after": after,
            "paid_this_invocation": count,
            "incomplete_subproblems": [],
        }
        case.run_folder.update_invocation(
            search_id=case.search_identity.search_id,
            base_case_id=case.base_case_id,
            m2=account,
        )
        return account

    first = receipt(case.run_id, 0, split, split)
    final = receipt(last, split, len(paid_ids), len(paid_ids) - split)
    return first, final


@pytest.mark.parametrize("old_state", ["complete", "incomplete", "legacy"])
def test_later_incomplete_terminal_cannot_reuse_prior_matching_funder(
    tmp_path, monkeypatch, old_state
):
    case = produced_nominal(tmp_path, monkeypatch, budget=3)
    old, new = _split_terminal(case)
    case.run_folder.run_id = case.run_id
    case.run_folder.update_invocation(
        m2={} if old_state == "legacy" else {**old, "disposition": old_state}
    )
    prior = case.run(port=False)
    case.run_folder.run_id = "r-last"
    case.run_folder.update_invocation(
        m2={
            **new,
            "disposition": "incomplete",
            "incomplete_subproblems": [{"solver_status": 5}],
        }
    )
    before = (case.folder / "search.json").read_bytes()
    with pytest.raises(ValueError, match="no producing C0"):
        case.run()
    with pytest.raises(ValueError, match="no producing C0"):
        f1.assert_verification_current(case.folder, prior)
    assert not case.calls and (case.folder / "search.json").read_bytes() == before


def test_later_complete_real_design_supersedes_earlier_partial_at_its_smaller_extent(
    tmp_path, monkeypatch
):
    case = produced_nominal(tmp_path, monkeypatch, feasible=2)
    old, _ = _split_terminal(case)
    case.run_folder.run_id = case.run_id
    case.run_folder.update_invocation(
        m2={
            **old,
            "disposition": "incomplete",
            "incomplete_subproblems": [{"solver_status": 5}],
        }
    )
    result = case.run()
    assert result.status == "verified_front" and len(result.front) == 2
    weights = copy.deepcopy(case.settings)
    weights["run"]["weights"] = {name: {"value": 1, "unit": "-"} for name in IDS}
    weights["sha256"] = settings_sha256(weights)
    case.register_settings(weights, "r-render")
    before = case.ledger.path.read_bytes()
    again = f1.verify_front(
        case.record,
        case.variables,
        weights,
        base_case_id=case.base_case_id,
        manifest_sha256=SHA,
    )
    assert (
        again.generation == result.generation
        and case.ledger.path.read_bytes() == before
    )


@pytest.mark.parametrize(
    "field,bad",
    [
        ("paid_after", 2),
        ("paid_before", 0),
        ("paid_this_invocation", 1),
        ("paid_after", True),
    ],
)
def test_closing_receipt_checks_its_own_paid_slice(tmp_path, monkeypatch, field, bad):
    case = produced_nominal(tmp_path, monkeypatch, budget=3)
    _, new = _split_terminal(case)
    case.run_folder.run_id = "r-last"
    case.run_folder.update_invocation(m2={**new, field: bad})
    with pytest.raises(ValueError, match="no producing C0"):
        case.run(port=False)


@pytest.mark.parametrize("latest_complete", [False, True])
def test_new_zero_paid_receipt_at_final_extent_supersedes_the_last_paid_source(
    tmp_path, monkeypatch, latest_complete
):
    case = produced_nominal(tmp_path, monkeypatch, budget=3)
    _, new = _split_terminal(case)
    case.run_folder.run_id = "r-last"
    case.run_folder.update_invocation(
        m2={**new, "disposition": "incomplete" if latest_complete else "complete"}
    )
    case.register_settings(case.settings, "r-zero")
    zero = {
        **new,
        "disposition": "complete" if latest_complete else "incomplete",
        "paid_before": 3,
        "paid_after": 3,
        "paid_this_invocation": 0,
    }
    case.run_folder.update_invocation(
        search_id=case.search_identity.search_id,
        base_case_id=case.base_case_id,
        m2=zero,
    )
    if latest_complete:
        result = case.run(port=False)
        assert result.status == "diagnostic_before_phase1"
        assert "r-zero" in dict(result.generation.invocations)
    else:
        with pytest.raises(ValueError, match="no producing C0"):
            case.run(port=False)


def _reverse_zero_closes(case, *, first_settings=None, change=None):
    """Register A then B, finish B, then close A through its original C0 entry."""
    _, last = _split_terminal(case)
    case.register_settings(first_settings or case.settings, "zero-a")
    weights = copy.deepcopy(case.settings)
    weights["run"]["weights"] = {name: {"value": 1, "unit": "-"} for name in IDS}
    weights["sha256"] = settings_sha256(weights)
    case.register_settings(weights, "zero-b")
    extent = case.ledger.search_row_count()
    agreed = {
        **last,
        "paid_before": extent,
        "paid_after": extent,
        "paid_this_invocation": 0,
    }
    case.run_folder.update_invocation(m2=agreed)
    before = case.run(port=False)
    case.run_folder.run_id = "zero-a"
    case.run_folder.update_invocation(m2={**agreed, **(change or {})})
    return before


def test_agreeing_same_extent_closes_retain_both_sources_after_reverse_finish(
    tmp_path, monkeypatch
):
    case = produced_nominal(tmp_path, monkeypatch, budget=3)
    before = _reverse_zero_closes(case)
    result = case.run(port=False)
    assert result.status == "diagnostic_before_phase1"
    sources = dict(result.generation.invocations)
    assert sources["zero-a"] == case.settings_sha256
    assert sources["zero-b"] != sources["zero-a"]
    with pytest.raises(ValueError, match="terminal is different|producing"):
        f1.assert_verification_current(case.folder, before)
    f1.assert_verification_current(case.folder, result)


@pytest.mark.parametrize(
    "issue",
    ["incomplete", "native", "limits", "stop", "paid"],
)
def test_conflicting_same_extent_closes_refuse_before_any_work_after_reverse_finish(
    tmp_path, monkeypatch, issue
):
    case = produced_nominal(tmp_path, monkeypatch, budget=3)
    changes = {
        "incomplete": {"disposition": "incomplete"},
        "native": {
            "incomplete_subproblems": [{"reason": "solver", "solver_status": 5}]
        },
        "limits": {},
        "stop": {"stop_rule": loop.STOP_PLATEAU},
        "paid": {"paid_this_invocation": 1},
    }
    settings = fixture_settings(case.settings, 12) if issue == "limits" else None
    prior = _reverse_zero_closes(case, first_settings=settings, change=changes[issue])
    record_bytes = (case.folder / "search.json").read_bytes()
    ledger_bytes = case.ledger.path.read_bytes()
    with pytest.raises(ValueError, match="conflicting zero-row"):
        case.run()
    with pytest.raises(ValueError, match="conflicting zero-row"):
        f1.assert_verification_current(case.folder, prior)
    assert not case.calls
    assert (case.folder / "search.json").read_bytes() == record_bytes
    assert case.ledger.path.read_bytes() == ledger_bytes


def test_same_extent_conflict_withholds_a_real_calibrated_front_and_its_cold_charges(
    tmp_path, monkeypatch
):
    case = produced_nominal(tmp_path, monkeypatch, feasible=2)
    previous = _reverse_zero_closes(case, change={"disposition": "incomplete"})
    assert previous.phase1_complete and previous.status == "verification_required"
    with pytest.raises(ValueError, match="conflicting zero-row"):
        case.run()
    assert not case.calls
    assert all(row["origin"] != "verify" for row in case.ledger.rows)

    # The same C0 invocation independently records a complete agreeing close.
    # The two pending subjects now genuinely need and receive their cold checks.
    entry = next(
        e
        for e in case.run_folder.read_manifest()["invocations"]
        if e["run_id"] == "zero-a"
    )
    case.run_folder.update_invocation(m2={**entry["m2"], "disposition": "complete"})
    result = case.run()
    assert result.status == "verified_front" and len(result.front) == 2
    assert case.calls == [point.subject["eval_id"] for point in result.front]
    assert {"zero-a", "zero-b"} <= dict(result.generation.invocations).keys()


@pytest.mark.parametrize("last_matches", [True, False])
def test_legacy_multiple_payers_must_match_the_actual_final_paid_row(
    tmp_path, monkeypatch, last_matches
):
    case = produced_nominal(tmp_path, monkeypatch, budget=3)
    changed = fixture_settings(case.settings, 3 if last_matches else 200)
    _split_terminal(case, last_settings=changed)
    for run_id in (case.run_id, "r-last"):
        case.run_folder.run_id = run_id
        case.run_folder.update_invocation(m2={})
    if last_matches:
        assert case.run(port=False).status == "diagnostic_before_phase1"
    else:
        with pytest.raises(ValueError, match="no producing C0"):
            case.run(port=False)


def test_shared_terminal_reader_can_recover_ledger_order_from_the_normal_run_folder(
    tmp_path, monkeypatch
):
    from sketch2sim.optim.search_evidence import terminal_invocation_settings

    case = produced_nominal(tmp_path, monkeypatch, budget=3)
    _split_terminal(case)
    args = (case.run_folder, case.search_identity, case.base_case_id, loop.STOP_BUDGET)
    assert [key for key, _ in terminal_invocation_settings(*args)] == ["r-last"]
    assert [
        key
        for key, _ in terminal_invocation_settings(
            *args, paid_run_ids={case.run_id, "r-last"}
        )
    ] == ["r-last"]


def test_generation_binds_the_closing_invocation_when_contributor_ids_are_identical(
    tmp_path, monkeypatch
):
    case = produced_nominal(tmp_path, monkeypatch, budget=3)
    old, _ = _split_terminal(case)
    first = case.run(port=False)
    case.run_folder.run_id = case.run_id
    # A resumed original invocation acquires E1 after the final paid row and closes
    # at the same cumulative paid extent. Its paid_this_invocation is historical.
    case.run_folder.update_invocation(m2={**old, "paid_before": 3, "paid_after": 3})
    second = case.run(port=False)
    assert first.generation.invocations == second.generation.invocations
    assert (
        first.generation.files == second.generation.files
        and first.generation.cases == second.generation.cases
    )
    assert first.generation.result_sha256 != second.generation.result_sha256
    with pytest.raises(ValueError, match="terminal is different"):
        f1.assert_verification_current(case.folder, first)
    f1.assert_verification_current(case.folder, second)


@pytest.mark.parametrize("current_complete", [False, True])
def test_archived_zero_row_receipt_at_a_shorter_extent_cannot_set_the_later_disposition(
    tmp_path, monkeypatch, current_complete
):
    case = produced_nominal(tmp_path, monkeypatch, budget=3)
    _, last = _split_terminal(case)
    case.run_folder.run_id = "r-last"
    case.run_folder.update_invocation(
        m2={**last, "disposition": "complete" if current_complete else "incomplete"}
    )
    case.register_settings(case.settings, "r-short")
    case.run_folder.update_invocation(
        m2={
            **last,
            "disposition": "incomplete" if current_complete else "complete",
            "paid_before": 1,
            "paid_after": 1,
            "paid_this_invocation": 0,
        }
    )
    if current_complete:
        result = case.run(port=False)
        assert "r-short" not in dict(result.generation.invocations)
    else:
        with pytest.raises(ValueError, match="no producing C0"):
            case.run(port=False)


def test_real_global_budget_interrupting_cobyqa_is_an_attributable_a13b_terminal(
    tmp_path, monkeypatch
):
    case = produced_nominal(
        tmp_path, monkeypatch, budget=21, feasible=2, backbone_evals_per_run=8
    )
    _, closing = _split_terminal(case)
    incomplete = [
        {
            "name": r.name,
            "reason": r.reason,
            "new_rows": r.new_rows,
            "served": r.served_calls,
            "solver_status": r.solver_status,
        }
        for r in case.search_result.backbone.runs
        if not r.completed
    ]
    assert [part["reason"] for part in incomplete] == [loop.STOP_BUDGET]
    assert incomplete[0]["solver_status"] is None
    assert closing["paid_after"] == case.ledger.search_row_count() == 21
    case.run_folder.run_id = "r-last"
    case.run_folder.update_invocation(
        m2={**closing, "incomplete_subproblems": incomplete}
    )
    result = case.run()
    assert result.status == "verified_front" and result.front
    f1.assert_verification_current(case.folder, result)


def test_selected_frozen_stop_limits_are_checked_after_reclosing_and_before_cold_verification(
    case,
):
    case.design(feasible=1)
    with f1.verification_source_lock(case.folder):
        selected_record = SearchRecord(case.folder)
        first_config = read_json(case.folder / CONFIG_JSON)
        selected = case.run_folder.read_state(first_config["settings_sha256"])
        wanted = optimizer_settings(selected).stop_limits()
    # E3's other owner writes a paid observation and closes with a new, genuine C0
    # limit in the interval between entry selection and F1's own source lock.
    with f1.verification_source_lock(case.folder):
        case.row("backbone", (1, 2, 3), 2)
    before = {
        name: (case.folder / name).read_bytes()
        for name in ("search.json", CONFIG_JSON, "evaluations.jsonl")
    }
    assert (
        selected_record.get("stop_limits") == wanted
        and SearchRecord(case.folder).get("stop_limits") != wanted
    )
    with pytest.raises(f1.VerificationError, match="selected stop limits"):
        f1.verify_front(
            selected_record,
            case.variables,
            selected,
            base_case_id=case.base_case_id,
            manifest_sha256=SHA,
            evaluator=case,
            expected_stop_limits=wanted,
        )
    assert not case.calls and not (case.folder / "verified").exists()
    assert all(
        (case.folder / name).read_bytes() == data for name, data in before.items()
    )
    current = case.run_folder.read_state(
        read_json(case.folder / CONFIG_JSON)["settings_sha256"]
    )
    result = f1.verify_front(
        selected_record,
        case.variables,
        current,
        base_case_id=case.base_case_id,
        manifest_sha256=SHA,
        evaluator=case,
        expected_stop_limits=optimizer_settings(current).stop_limits(),
    )
    assert result.status == "verified_front" and case.calls


@pytest.mark.parametrize(
    "partial",
    [
        [{"reason": "numerical_identity_unresolved", "solver_status": 5}],
        [{"reason": "solve_budget", "solver_status": 5}],
        [
            {"reason": "solve_budget", "solver_status": None},
            {"reason": "unsupported_nonpositive_cap", "solver_status": None},
        ],
    ],
)
def test_a_retained_budget_label_cannot_clear_a_native_or_mixed_unfinished_run(
    tmp_path, monkeypatch, partial
):
    case = produced_nominal(tmp_path, monkeypatch, budget=3)
    _, last = _split_terminal(case)
    case.run_folder.run_id = "r-last"
    case.run_folder.update_invocation(m2={**last, "incomplete_subproblems": partial})
    with pytest.raises(ValueError, match="no producing C0"):
        case.run(port=False)


def _refuse_during_the_verify(case, monkeypatch, subject_id, error):
    """E1 meets ``error`` during the verify of ``subject_id`` (machine C, 5 Dec: the session's
    refusal of a restart after a row of timed-out cold verifies); every other request is
    served as before. Returns E1's own ``evaluate``."""
    real = case.evaluate

    def refusing(request):
        if request.origin == "verify" and request.verifies == subject_id:
            raise error
        return real(request)

    monkeypatch.setattr(case, "evaluate", refusing)
    return real


def test_a_restart_that_hysys_refuses_during_a_verify_stops_f1_with_its_own_error(
    case, monkeypatch
):
    """Failing first (the advising session's order of 5 Dec, about 17:45 UTC): on machine C's
    search the session refused the restart for the second try of the seventh cold verify in
    a row that ran into the solve limit, the ``RestartLimit`` left F1 as a HYSYS error and
    the run ended by its error exit, which no later invocation can turn into a run of record.
    Now F1 stops with its own error, which names the limit, the subject and the verify rows
    written before it; that row stays; the same verification with a session that solves
    again verifies only the subjects still pending and delivers the front."""
    case.design()
    subjects = [case.row("backbone", (1 + i, -2 - i, 2.0), 0) for i in range(3)]
    ids = [s["eval_id"] for s in subjects]
    refusal = RestartLimit("12 consecutive restarts with no completed solve")
    real = _refuse_during_the_verify(case, monkeypatch, ids[1], refusal)
    with pytest.raises(f1.VerificationError, match="restart limit") as stop:
        case.run()
    assert stop.value.__cause__ is refusal
    assert f"subject {ids[1]}" in str(stop.value)
    assert "12 consecutive restarts with no completed solve" in str(stop.value)
    assert "(1, 1 of them converged)" in str(stop.value)
    assert case.calls == ids[:1]
    written = [r["verifies"] for r in case.ledger.rows if r["origin"] == "verify"]
    assert written == ids[:1]
    monkeypatch.setattr(case, "evaluate", real)
    result = case.run()
    assert result.status == "verified_front"
    assert [p.subject["eval_id"] for p in result.front] == ids
    assert case.calls == ids


@pytest.mark.parametrize("kind", [SessionError, StartRefused, SessionTimeout])
def test_any_other_hysys_error_during_a_verify_leaves_f1_as_before(
    case, monkeypatch, kind
):
    """Passing before and after (the same order): only the session's refusal of a restart
    becomes F1's own stop; any other HYSYS error during a verify leaves F1 unchanged, for the
    run's error exit, and no verify row is written."""
    case.design()
    subjects = [case.row("backbone", (1 + i, -2 - i, 2.0), 0) for i in range(2)]
    error = kind("a synthetic HYSYS error")
    _refuse_during_the_verify(case, monkeypatch, subjects[0]["eval_id"], error)
    with pytest.raises(kind) as raised:
        case.run()
    assert raised.value is error
    assert not [r for r in case.ledger.rows if r["origin"] == "verify"]
