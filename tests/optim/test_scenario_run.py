"""W9 offline workflow from a real stopped E3 search, F1, E2 and saved inert cases."""

from __future__ import annotations

import copy
import json
from dataclasses import asdict, replace

import pytest

from sketch2sim.optim import scenario_evidence as w9
from sketch2sim.optim import scenario_run as workflow
from sketch2sim.optim import sizing
from sketch2sim.optim.metrics_engine import MetricsEngine, plan_from_manifest
from sketch2sim.optim.pareto_delivery import DeliveryError, write_front
from sketch2sim.optim.settings import load_settings, settings_sha256

from . import test_scenario_evidence as external
from .fake_hysys import no_real_hysys  # noqa: F401
from .test_nominal_report import ReportSearch


@pytest.fixture
def frozen(cs4_workbook):
    data = load_settings(cs4_workbook).data
    data["sha256"] = settings_sha256(data)
    return data


def variant(case, route):
    return next(v for v in w9.scenario_variants(case.register) if v["route"] == route)


def packet(info, variant, idx, **options):
    return workflow.ScenarioPacket(
        idx,
        variant["key"],
        info["root"],
        info["controls_sha256"],
        checkpoints=info.get("checkpoints"),
        inventory=info.get("inventory"),
        **options,
    )


def allowance(reqs, *, remaining=20, protected=5):
    return workflow.ScenarioTime(
        remaining,
        protected,
        {
            reqs[0].variant_key: {
                "source": "stand-in reviewed offline allowance",
                "kind": "reviewed_bound",
                "setup_s": 1,
                "assessment_s": 3,
                "close_s": 1,
                "candidate_input_pins": {p.eval_id: p.input_sha256() for p in reqs},
            }
        },
    )


def matrix_variant(result, packet):
    return next(v for v in result.matrix["variants"] if v["key"] == packet.variant_key)


def tray_case(tmp_path, frozen, monkeypatch, count=1):
    # The synthetic purchased-equipment scope contains an ordinary pump. The
    # installed tower is excluded solely in this test, which allows F1 to have
    # three finite nominal objectives without inventing an actual column diameter.
    monkeypatch.setitem(sizing.CS4_COST_TABLE, "T-101", "existing fixture equipment")
    # Identity cost factors and drive efficiency are arithmetic stand-ins only.
    pump = next(
        r
        for r in frozen["correlations"]
        if r["equipment_class"] == "Pumps: Centrifugal"
    )
    pump.update(B1=1.0, B2=0.0, F_M=1.0)
    frozen["sizing"]["electric_drive_efficiency_pump"] = {"value": 1.0, "unit": "-"}
    frozen["sha256"] = settings_sha256(frozen)
    economics = workflow.TrayEconomics(
        "Benzene", ("Benzene",), {"Benzene": 78.11}, {}, ()
    )
    manifest = {
        "units": {
            "T-101": {
                "hysys_name": "T-101",
                "stages": {"value": 25},
                "energy_streams": {
                    "condenser": {"hysys_name": "Q-Cond", "utility": "Cooling Water"}
                },
            },
            "P-101A/B": {
                "type": "pumpop",
                "hysys_name": "Pump",
                "energy_stream": {"hysys_name": "Q-Pump", "utility": "Electricity"},
            },
        },
        "streams": {},
    }
    plan = plan_from_manifest(manifest, **asdict(economics))
    engine = MetricsEngine(settings=frozen, plan=plan)
    raw = {
        "product": {"benzene_mass_flow_kg_h": 2234.0, "x_benzene": 0.995},
        "duties_kW": {"T-101/cond": -800.0},
        "power_kW": {"P-101A/B": 15.0},
        "utilities": {"P-101A/B": "Electricity", "T-101/cond": "Cooling Water"},
    }
    nominal = engine(settings=frozen, results=raw, utilities=raw["utilities"])
    assert all(nominal["metrics"][k] is not None for k in w9.OBJECTIVES), str(
        {
            k: nominal["flags"].get(k)
            for k in w9.OBJECTIVES
            if nominal["metrics"][k] is None
        }
    )

    def actual_e2(row):
        if row.get("metrics") is not None:
            measured = copy.deepcopy(raw)
            factor = 1.0 + abs(next(iter(row["x"].values())) - 620.0) / 100.0
            measured["power_kW"]["P-101A/B"] *= factor
            measured["product"]["benzene_mass_flow_kg_h"] *= factor**2
            output = engine(
                settings=frozen, results=measured, utilities=measured["utilities"]
            )
            row.update(metrics=output["metrics"], raw=measured)
            if row["origin"] == "verify":
                row["e2_breakdown"] = output["e2_breakdown"]

    from . import test_pareto_verification as producer

    construct = producer.Nominal.__init__
    witness = {}

    def producing_inputs(port, *args, **kw):
        construct(port, *args, **kw)
        port.inputs_sha256, original = external.original_tray_inputs(
            tmp_path / "producing-e1", port.settings, plan, port.variables
        )
        witness.update(original)

    monkeypatch.setattr(producer.Nominal, "__init__", producing_inputs)
    case = ReportSearch(tmp_path, frozen, count, transform=actual_e2, manifest=manifest)
    assert len(case.delivery.points) == count
    v = variant(case, "E2")
    monkeypatch.setattr(external, "nominal_search_id", lambda: case.identity.search_id)
    monkeypatch.setattr(external, "nominal_manifest", lambda: copy.deepcopy(manifest))
    requests = []
    for point in case.verification.front:
        idx = point.subject["eval_id"]
        pin = case.delivery.files_sha256[f"pareto/point_{idx}.hsc"]
        observed = external.stage_bundle(tmp_path, case.register, point.verify, pin)
        requests.append(
            packet(observed, v, idx, tray_economics=economics, evaluator_inputs=witness)
        )
    return case, requests


@pytest.fixture
def tray(tmp_path, frozen, monkeypatch):
    case, (req,) = tray_case(tmp_path, frozen, monkeypatch)
    return case, req


def native_case(tmp_path, frozen, monkeypatch, *, count=2):
    case = ReportSearch(
        tmp_path,
        frozen,
        count,
        manifest=external.nominal_manifest(),
        transform=external.nominal_native_read,
    )
    monkeypatch.setattr(external, "nominal_search_id", lambda: case.identity.search_id)
    monkeypatch.setattr(external, "synthetic_variables", case.variables.as_json)

    def from_f1(original, record, *, delta):
        record.update(
            epsilon_g=case.verification.epsilon_g,
            epsilon_pairs=case.verification.pair_evidence,
        )
        ids = {s["subject"] for s in case.verification.pair_evidence["links"]}
        return [
            r
            for r in case.verification.rows
            if r["eval_id"] in ids or r["origin"] == "eps_pair" and r["verifies"] in ids
        ]

    monkeypatch.setattr(external, "calibration_fixture", from_f1)
    v = external.native(case.register)
    env = (
        case.delivery.points,
        [p.verify for p in case.verification.front],
        {
            p["eval_id"]: case.delivery.files_sha256[p["hsc"]]
            for p in case.delivery.points
        },
    )
    requests = []
    for i in range(1, count + 1):
        observation = external.native_bundle(
            tmp_path,
            env,
            v,
            i,
            (1 + i, 3 - i, 3, 8),
            "feasible",
            measured_slack=10,
            settings=case.settings,
        )
        requests.append(packet(observation, v, i))
    return case, requests


def test_recost_from_reported_case_then_reuse_without_another_calculation(
    tray, monkeypatch
):
    case, req = tray
    ledger = case.folder / "evaluations.jsonl"
    original = ledger.read_bytes()
    actual = workflow.run_scenarios(
        case.folder, case.delivery, packets=[req], time=allowance([req])
    )
    assert actual.attempts[0]["status"] == "recosted"
    assert actual.attempts[0]["detail"] == "feasible", actual.attempts
    (cell,) = matrix_variant(actual, req)["cells"]
    document = actual.matrix["custody"]["attempt_documents"][
        cell["attempts"][0]["sha256"]
    ]["assessment"]
    assert document["source"]["real_trays"] == 36
    assert document["source"]["pins"]["nominal_e2_configuration"]
    assert (
        document["source"]["stage_evidence"]["controls_sha256"] == req.controls_sha256
    )
    assert actual.admission["after_admissions_s"] == 10
    assert (
        actual.receipt.exists()
        and json.loads(actual.receipt.read_bytes())["search_id"]
        == case.identity.search_id
    )
    case.render()
    assert actual.receipt.name in (case.folder / "report.md").read_text(
        encoding="utf-8"
    )
    (req.root / "w9_observation.json").write_bytes(b"external observation replaced")
    monkeypatch.setattr(
        w9,
        "assess_tray_efficiency",
        lambda **k: pytest.fail("unexpected repeat assessment"),
    )
    repeated = workflow.run_scenarios(case.folder, case.delivery, packets=[req])
    assert repeated.attempts[0]["status"] == "reused"
    assert matrix_variant(repeated, req)["cells"][0]["outcome"] == "feasible"
    assert ledger.read_bytes() == original
    assert not any(v["charged_s"] for v in repeated.admission["variants"])


@pytest.mark.parametrize("mode", ["absent", "reserved", "wrong_readiness", "stop"])
def test_unfunded_e2_is_deferred_without_new_attempt_or_solve(tray, mode):
    case, req = tray
    time = (
        None
        if mode == "absent"
        else allowance([req], remaining=6 if mode == "reserved" else 20)
    )
    if mode == "wrong_readiness":
        time.costs[req.variant_key]["candidate_input_pins"][req.eval_id] = "a" * 64
    if mode == "stop":
        time = replace(time, operational_stop="owner time stop")
    out = workflow.run_scenarios(case.folder, case.delivery, packets=[req], time=time)
    assert out.attempts[0]["status"] == "deferred"
    assert not matrix_variant(out, req)["cells"][0]["attempts"]
    assert not any(v["admitted"] for v in out.admission["variants"])


def test_altered_or_wrong_case_packet_cannot_supply_a_stage_result(tray):
    case, req = tray
    modified = json.loads((req.root / "w9_observation.json").read_bytes())
    modified["observed_case_sha256"] = "0" * 64
    (req.root / "w9_observation.json").write_text(json.dumps(modified))
    out = workflow.run_scenarios(
        case.folder, case.delivery, packets=[req], time=allowance([req])
    )
    assert "w9_observation.json" in out.attempts[0]["detail"]
    assert not matrix_variant(out, req)["cells"][0]["attempts"]
    foreign = replace(req, controls_sha256="2" * 64)
    out = workflow.run_scenarios(
        case.folder, case.delivery, packets=[foreign], time=allowance([foreign])
    )
    assert "w9_controls.json" in out.attempts[0]["detail"]


def test_normal_native_import_and_persistent_consumer_without_a_native_allowance(
    tmp_path, frozen, monkeypatch
):
    case, reqs = native_case(tmp_path, frozen, monkeypatch)
    ledger = case.folder / "evaluations.jsonl"
    before = ledger.read_bytes()
    out = workflow.run_scenarios(case.folder, case.delivery, packets=(*reqs, reqs[0]))
    assert len(out.attempts) == 2
    v = matrix_variant(out, reqs[0])
    assert [c["outcome"] for c in v["cells"]] == ["feasible", "feasible"], [
        (c["reason"], c["outcome"]) for c in v["cells"]
    ]
    assert v["coverage"]["feasible"] == 2
    assert any(
        c["outcome"] == "unassessed" for x in out.matrix["variants"] for c in x["cells"]
    )
    assert not any(v["admitted"] for v in out.admission["variants"])
    case.render()
    assert out.receipt.name in (case.folder / "report.md").read_text(encoding="utf-8")
    assert ledger.read_bytes() == before
    same = workflow.run_scenarios(case.folder, case.delivery, packets=reqs)
    assert all(r["status"] == "reused" for r in same.attempts)


def test_conflicting_attempt_and_foreign_or_unknown_request_preserve_history(
    tmp_path, frozen, monkeypatch
):
    case, (req,) = native_case(tmp_path, frozen, monkeypatch, count=1)
    first = workflow.run_scenarios(case.folder, case.delivery, packets=[req])
    obj = first.receipt.read_bytes()
    for bad, reason in (
        (replace(req, eval_id=100), "cohort"),
        (replace(req, variant_key="foreign"), "variant"),
        (replace(req, attempt=0), "positive"),
        (replace(req, controls_sha256="b" * 64), "immutable"),
    ):
        with pytest.raises(ValueError, match=reason):
            workflow.run_scenarios(case.folder, case.delivery, packets=[bad])
    with pytest.raises(ValueError, match="conflicting requests"):
        workflow.run_scenarios(
            case.folder, case.delivery, packets=[req, replace(req, attempt=2)]
        )
    assert first.receipt.read_bytes() == obj


def test_all_missing_stage_data_are_visible_and_changed_generation_refuses(tray):
    case, req = tray
    out = workflow.run_scenarios(case.folder, case.delivery)
    (c,) = matrix_variant(out, req)["cells"]
    assert c["outcome"] == "unassessed"
    row = next(
        r for r in out.admission["variants"] if r["variant_key"] == req.variant_key
    )
    assert row["candidate_ids"] == [req.eval_id] and not row["admitted"]
    p = case.folder / case.delivery.points[0]["hsc"]
    p.write_bytes(b"wrong case")
    with pytest.raises(DeliveryError, match="recorded bytes"):
        workflow.run_scenarios(
            case.folder, case.delivery, packets=[req], time=allowance([req])
        )


def test_old_front_refuses_a_newly_installed_presentation(
    tmp_path, frozen, monkeypatch
):
    case, observations = native_case(tmp_path, frozen, monkeypatch, count=2)
    initial = workflow.run_scenarios(case.folder, case.delivery, packets=observations)
    settings = copy.deepcopy(case.settings)
    settings["run"]["weights"]["capex_MUSD"]["value"] += 2
    settings["sha256"] = settings_sha256(settings)
    from sketch2sim.optim.run_folder import RunFolder

    from .test_pareto_verification import register_snapshot

    register_snapshot(
        RunFolder(case.folder.parents[2], case.folder.parent.parent.name),
        settings,
        "other",
    )
    updated = write_front(case.folder, case.verification, settings)
    with pytest.raises(DeliveryError):
        workflow.run_scenarios(case.folder, case.delivery)
    replay = workflow.run_scenarios(case.folder, updated, packets=observations)
    assert [a["status"] for a in replay.attempts] == ["reused", "reused"]
    assert [
        [a["sha256"] for a in c["attempts"]]
        for c in matrix_variant(replay, observations[0])["cells"]
    ] == [
        [a["sha256"] for a in c["attempts"]]
        for c in matrix_variant(initial, observations[0])["cells"]
    ]
    assert (
        replay.matrix["frame"]["weights"]["capex_MUSD"]
        == settings["run"]["weights"]["capex_MUSD"]["value"]
    )


def test_recover_interrupted_import_and_keep_first_observation(
    tmp_path, frozen, monkeypatch
):
    case, reqs = native_case(tmp_path, frozen, monkeypatch)
    original = w9.record_assessment

    def interrupted(**kwargs):
        if kwargs["point"]["eval_id"] == reqs[1].eval_id:
            raise OSError("fixture interruption before second publication")
        return original(**kwargs)

    monkeypatch.setattr(w9, "record_assessment", interrupted)
    with pytest.raises(OSError, match="fixture interruption"):
        workflow.run_scenarios(case.folder, case.delivery, packets=reqs)
    base = case.folder / "report_evidence" / "w9"
    assert len(list((base / "batches" / "plans").glob("*.json"))) == 1
    (first,) = list(base.rglob("attempt_*.json"))
    prior = first.read_bytes()
    monkeypatch.setattr(w9, "record_assessment", original)
    result = workflow.run_scenarios(case.folder, case.delivery, packets=reqs)
    assert [r["status"] for r in result.attempts] == ["reused", "imported"]
    assert first.read_bytes() == prior
    batch = json.loads(result.batch_receipt.read_bytes())
    assert (
        batch["native_calls"] == 0 and batch["outstanding"][reqs[0].variant_key] == []
    )
    plan = json.loads(
        (base / "batches" / "plans" / (batch["plan_sha256"] + ".json")).read_bytes()
    )
    assert plan["native_dispatch"] is False
    assert batch["matrix_sha256"] == result.receipt.stem
    assert [r["controls_sha256"] for r in plan["requests"]] == [
        p.controls_sha256 for p in reqs
    ]


def test_elapsed_work_can_spend_the_reserved_interval_before_recost(tray, monkeypatch):
    case, req = tray
    ticks = iter((0.0, 15.0))
    monkeypatch.setattr(workflow, "monotonic", lambda: next(ticks))
    monkeypatch.setattr(
        w9,
        "assess_tray_efficiency",
        lambda **k: pytest.fail("protected report time was used"),
    )
    outcome = workflow.run_scenarios(
        case.folder, case.delivery, packets=[req], time=allowance([req])
    )
    assert (
        outcome.attempts[0]["status"] == "deferred"
        and "elapsed" in outcome.attempts[0]["detail"]
    )
    assert not matrix_variant(outcome, req)["cells"][0]["attempts"]


def test_subject_from_other_case_and_substituted_economics_are_not_reused(tray):
    case, req = tray
    wrong = workflow.run_scenarios(
        case.folder, case.delivery, packets=[req], time=allowance([req])
    )
    assert wrong.attempts[0]["detail"] == "feasible"
    other = replace(
        req,
        tray_economics=replace(req.tray_economics, molecular_weights={"Benzene": 99.0}),
    )
    with pytest.raises(ValueError, match="different economic plan"):
        workflow.run_scenarios(
            case.folder, case.delivery, packets=[other], time=allowance([other])
        )
    body = json.loads((req.root / "w9_controls.json").read_bytes())
    body["subject"]["case_sha256"] = "c" * 64
    data = external.bytes_of(body)
    (req.root / "w9_controls.json").write_bytes(data)
    foreign = replace(req, attempt=2, controls_sha256=workflow.sha256_bytes(data))
    rejected = workflow.run_scenarios(
        case.folder, case.delivery, packets=[foreign], time=allowance([foreign])
    )
    assert (
        rejected.attempts[0]["status"] == "unassessed"
        and "subjects" in rejected.attempts[0]["detail"]
    )
    assert len(matrix_variant(rejected, req)["cells"][0]["attempts"]) == 1


def test_time_release_covers_all_unassessed_tied_candidates(
    tmp_path, frozen, monkeypatch
):
    case, packets = tray_case(tmp_path, frozen, monkeypatch, count=2)
    first, second = packets
    short = workflow.run_scenarios(
        case.folder, case.delivery, packets=[first], time=allowance(packets)
    )
    assert short.attempts[0]["status"] == "deferred"
    grant = next(
        a for a in short.admission["variants"] if a["variant_key"] == first.variant_key
    )
    assert grant["candidate_ids"] == [first.eval_id, second.eval_id]
    assert [r["eval_id"] for r in grant["missing_inputs"]] == [second.eval_id]
    assert "NumberOfTrays" in grant["missing_inputs"][0]["required"]
    out = workflow.run_scenarios(
        case.folder, case.delivery, packets=packets, time=allowance(packets)
    )
    assert [r["detail"] for r in out.attempts] == ["feasible", "feasible"]
    assert out.admission["after_admissions_s"] == 7
    repeat = replace(second, attempt=2)
    retried = workflow.run_scenarios(
        case.folder, case.delivery, packets=[repeat], time=allowance([repeat])
    )
    assert (
        retried.attempts[0]["status"] == "recosted"
        and retried.admission["after_admissions_s"] == 10
    )
    assert [len(c["attempts"]) for c in matrix_variant(retried, first)["cells"]] == [
        1,
        2,
    ]


def test_busy_source_and_replaced_relevant_register_cannot_publish(
    tmp_path, frozen, monkeypatch
):
    case, (req,) = native_case(tmp_path, frozen, monkeypatch, count=1)
    from sketch2sim.optim.pareto_delivery import presentation_lock

    with presentation_lock(case.folder, expected=case.delivery):
        with pytest.raises(DeliveryError):
            workflow.run_scenarios(case.folder, case.delivery, packets=[req])
    original = workflow._bound_control

    def replace_source(*a, **kw):
        ctrl = original(*a, **kw)
        data = copy.deepcopy(case.register)
        data["entries"][0]["reference_gap"]["label"] = "externally changed"
        (case.folder.parent.parent / "modelling_register.json").write_text(
            json.dumps(data), encoding="utf-8"
        )
        return ctrl

    monkeypatch.setattr(workflow, "_bound_control", replace_source)
    with pytest.raises(ValueError, match="register"):
        workflow.run_scenarios(case.folder, case.delivery, packets=[req])
    assert not list(case.folder.rglob("attempt_*.json"))


def test_empty_verified_cohort_costs_nothing(tmp_path, frozen):
    case = ReportSearch(tmp_path, frozen, 0)
    out = workflow.run_scenarios(case.folder, case.delivery)
    assert out.matrix["status"] == "no_verified_candidate" and not out.attempts
    assert out.admission["variants"] and all(
        x["candidate_ids"] == [] and not x["admitted"]
        for x in out.admission["variants"]
    )


def test_an_authenticated_read_of_the_wrong_stage_count_cannot_be_admitted(
    tray, tmp_path
):
    case, req = tray
    verified = case.verification.front[0].verify
    pin = case.delivery.files_sha256[f"pareto/point_{req.eval_id}.hsc"]
    other = external.stage_bundle(tmp_path, case.register, verified, pin, stages=42)
    wrong = replace(req, **other)
    result = workflow.run_scenarios(
        case.folder, case.delivery, packets=[wrong], time=allowance([wrong])
    )
    assert (
        result.attempts[0]["status"] == "unassessed"
        and "tray-section count" in result.attempts[0]["detail"]
    )
    assert not any(g["charged_s"] for g in result.admission["variants"])
    assert not matrix_variant(result, req)["cells"][0]["attempts"]


def changed_weight_front(case):
    from sketch2sim.optim.run_folder import RunFolder

    from .test_pareto_verification import register_snapshot

    settings = copy.deepcopy(case.settings)
    settings["run"]["weights"]["capex_MUSD"]["value"] += 2
    settings["sha256"] = settings_sha256(settings)
    register_snapshot(
        RunFolder(case.folder.parents[2], case.folder.parent.parent.name),
        settings,
        "other",
    )
    return write_front(case.folder, case.verification, settings)


def test_matching_numerics_cannot_admit_a_substituted_first_economic_plan(tray):
    case, req = tray
    # The molecular weight has zero numerical effect with no feed or credit rows.
    for wrong, reason in (
        (
            replace(
                req,
                tray_economics=replace(
                    req.tray_economics, molecular_weights={"Benzene": 99.0}
                ),
            ),
            "producing E1",
        ),
        (replace(req, evaluator_inputs=None), "constructor inputs"),
        (
            replace(
                req,
                evaluator_inputs={
                    **req.evaluator_inputs,
                    "sources": {"metrics_engine.py": "1" * 64},
                },
            ),
            "source",
        ),
    ):
        out = workflow.run_scenarios(
            case.folder, case.delivery, packets=[wrong], time=allowance([wrong])
        )
        assert (
            out.attempts[0]["status"] == "unassessed"
            and reason in out.attempts[0]["detail"]
        )
        assert not any(grant["charged_s"] for grant in out.admission["variants"])
        assert not list(case.folder.rglob("start_*.json")) and not list(
            case.folder.rglob("attempt_*.json")
        )
    correct = workflow.run_scenarios(
        case.folder, case.delivery, packets=[req], time=allowance([req])
    )
    assert correct.attempts[0]["detail"] == "feasible"
    assert correct.attempts[0]["charge_status"] == "completed_e2"


def test_scoped_e2_reuse_needs_no_design_basis_or_second_assessment(tray, monkeypatch):
    case, req = tray
    basis = case.folder.parent.parent / "design_basis.json"
    basis.unlink()
    before = workflow.run_scenarios(
        case.folder, case.delivery, packets=[req], time=allowance([req])
    )
    assert before.attempts[0]["detail"] == "feasible"
    updated = changed_weight_front(case)
    (case.folder.parent.parent / "modelling_register.json").unlink()
    monkeypatch.setattr(
        w9, "assess_tray_efficiency", lambda **k: pytest.fail("another assessment")
    )
    after = workflow.run_scenarios(case.folder, updated, packets=[req])
    assert after.attempts[0]["status"] == "reused"
    assert after.attempts[0]["sha256"] == before.attempts[0]["sha256"]
    assert not any(grant["charged_s"] for grant in after.admission["variants"])
    from sketch2sim.optim.nominal_report import (
        ReportSourcesUnavailable,
        bind_report_sources,
    )

    with pytest.raises(ReportSourcesUnavailable, match="design_basis"):
        bind_report_sources(case.folder, case.verification)


def test_unproved_historical_register_keeps_a_missing_source_record(tray):
    from sketch2sim.optim.nominal_report import ReportSourcesUnavailable

    case, req = tray
    # A no-work matrix records what it displayed; it did not authenticate a W9 packet.
    workflow.run_scenarios(case.folder, case.delivery)
    updated = changed_weight_front(case)
    with pytest.raises(ReportSourcesUnavailable, match="modelling_register"):
        workflow.run_scenarios(
            case.folder, updated, packets=[req], time=allowance([req])
        )
    (ref,) = (case.folder / "report_evidence/w9/batches/missing_sources").glob("*.json")
    assert "independently bound" in json.loads(ref.read_bytes())["issues"][0]
    assert not list(case.folder.rglob("attempt_*.json"))


def test_native_packet_cannot_become_two_measurements_and_distinct_run_is_retained(
    tmp_path, frozen, monkeypatch
):
    import uuid

    case, (req,) = native_case(tmp_path, frozen, monkeypatch, count=1)
    first = workflow.run_scenarios(case.folder, case.delivery, packets=[req])
    repeated = workflow.run_scenarios(
        case.folder, case.delivery, packets=[replace(req, attempt=2)]
    )
    assert (
        repeated.attempts[0]["status"] == "reused"
        and repeated.attempts[0]["scientific_attempt"] == 1
    )
    assert len(matrix_variant(repeated, req)["cells"][0]["attempts"]) == 1
    real_uuid5 = uuid.uuid5
    monkeypatch.setattr(
        uuid,
        "uuid5",
        lambda namespace, name: real_uuid5(namespace, name + "-separate-run"),
    )
    v = external.native(case.register)
    verification = case.verification.front[0]
    idx = verification.subject["eval_id"]
    env = (
        case.delivery.points,
        [verification.verify],
        {idx: case.delivery.files_sha256[case.delivery.points[0]["hsc"]]},
    )
    distinct = external.native_bundle(
        tmp_path,
        env,
        v,
        idx,
        (2, 2, 3, 8),
        "feasible",
        measured_slack=10,
        settings=case.settings,
    )
    second = workflow.run_scenarios(
        case.folder, case.delivery, packets=[packet(distinct, v, idx, attempt=2)]
    )
    assert second.attempts[0]["status"] == "imported", second.attempts
    assert len(matrix_variant(second, req)["cells"][0]["attempts"]) == 2
    assert first.attempts[0]["sha256"] != second.attempts[0]["sha256"]


def test_interrupted_e2_has_item_time_and_only_unfinished_cost_on_retry(
    tmp_path, frozen, monkeypatch
):
    case, packets = tray_case(tmp_path, frozen, monkeypatch, count=2)
    first, second = packets
    recost = w9.assess_tray_efficiency

    def interrupted(**kw):
        if kw["point"]["eval_id"] == second.eval_id:
            raise OSError("E2 did not return")
        return recost(**kw)

    monkeypatch.setattr(w9, "assess_tray_efficiency", interrupted)
    with pytest.raises(OSError, match="did not return"):
        workflow.run_scenarios(
            case.folder, case.delivery, packets=packets, time=allowance(packets)
        )
    base = case.folder / "report_evidence/w9/batches"
    (completed,) = list(base.rglob("completed_*.json"))
    original = json.loads(completed.read_bytes())
    assert original["charge_status"] == "completed_e2" and original["elapsed_s"] >= 0
    assert len(list(base.rglob("start_*.json"))) == 2
    assert not list((base / "results").glob("*.json"))
    monkeypatch.setattr(w9, "assess_tray_efficiency", recost)
    retry = workflow.run_scenarios(
        case.folder, case.delivery, packets=packets, time=allowance(packets)
    )
    assert [x["status"] for x in retry.attempts] == ["reused", "recosted"]
    grant = next(
        a for a in retry.admission["variants"] if a["variant_key"] == first.variant_key
    )
    assert grant["candidate_ids"] == [second.eval_id] and grant["charged_s"] == 5
    events = json.loads(retry.batch_receipt.read_bytes())["e2_executions"]
    assert len(events) == 3 and len({e["plan_sha256"] for e in events}) == 2
    known = [e for e in events if e["charge_status"] == "completed_e2"]
    unknown = [e for e in events if e["charge_status"] == "unknown_in_flight"]
    assert len(known) == 2 and len(unknown) == 1 and unknown[0]["elapsed_s"] is None
    assert (
        next(e for e in known if e["eval_id"] == first.eval_id)["elapsed_s"]
        == original["elapsed_s"]
    )
    assert all(
        e["started_at_utc"] and e["completed_at_utc"] and e["assessment_sha256"]
        for e in known
    )


def test_pinned_packet_restoration_and_private_snapshot_survive_external_disappearance(
    tmp_path, frozen, monkeypatch
):
    case, (req,) = native_case(tmp_path, frozen, monkeypatch, count=1)
    observation = req.root / "w9_observation.json"
    body = observation.read_bytes()
    observation.unlink()
    partial = workflow.run_scenarios(case.folder, case.delivery, packets=[req])
    assert partial.attempts[0]["status"] == "unassessed"
    assert partial.attempts[0]["controls_sha256"] == req.controls_sha256
    assert not matrix_variant(partial, req)["cells"][0]["attempts"]
    with pytest.raises(ValueError, match="immutable"):
        workflow.run_scenarios(
            case.folder, case.delivery, packets=[replace(req, controls_sha256="1" * 64)]
        )
    observation.write_bytes(body)
    original = workflow._bound_control

    def disappears(*args, **kw):
        retained = original(*args, **kw)
        observation.unlink()
        return retained

    monkeypatch.setattr(workflow, "_bound_control", disappears)
    recovered = workflow.run_scenarios(case.folder, case.delivery, packets=[req])
    assert (
        recovered.attempts[0]["status"] == "imported"
        and recovered.attempts[0]["detail"] == "feasible"
    )
    assert len(matrix_variant(recovered, req)["cells"][0]["attempts"]) == 1


def test_last_physical_recheck_preserves_sealed_attempt_after_replacement(
    tray, monkeypatch
):
    case, req = tray
    physical = case.folder / case.delivery.points[0]["hsc"]
    original = physical.read_bytes()
    publish = w9._publish_immutable

    def replace_after_matrix(dest, body):
        if dest.parent.name == "objects":
            physical.write_bytes(b"file changed after the matrix was read")
        return publish(dest, body)

    monkeypatch.setattr(w9, "_publish_immutable", replace_after_matrix)
    with pytest.raises(ValueError, match="candidate.*changed"):
        workflow.run_scenarios(
            case.folder, case.delivery, packets=[req], time=allowance([req])
        )
    assert len(list(case.folder.rglob("attempt_*.json"))) == 1
    assert not list((case.folder / "report_evidence/w9/reports").glob("*.json"))
    monkeypatch.setattr(w9, "_publish_immutable", publish)
    physical.write_bytes(original)
    again = workflow.run_scenarios(case.folder, case.delivery, packets=[req])
    assert again.attempts[0]["status"] == "reused"
    assert len(json.loads(again.batch_receipt.read_bytes())["e2_executions"]) == 1


def test_sealed_e2_with_interrupted_timing_keeps_its_charge_and_unknown_duration(
    tray, monkeypatch
):
    case, req = tray
    publish = workflow._item_record

    def interrupted(path, doc):
        if path.name.startswith("completed_"):
            raise OSError("process stopped before writing completion time")
        return publish(path, doc)

    monkeypatch.setattr(workflow, "_item_record", interrupted)
    with pytest.raises(OSError, match="completion time"):
        workflow.run_scenarios(
            case.folder, case.delivery, packets=[req], time=allowance([req])
        )
    monkeypatch.setattr(workflow, "_item_record", publish)
    updated = changed_weight_front(case)
    (case.folder.parent.parent / "modelling_register.json").unlink()
    retry = workflow.run_scenarios(case.folder, updated, packets=[req])
    assert retry.attempts[0]["status"] == "reused"
    (event,) = json.loads(retry.batch_receipt.read_bytes())["e2_executions"]
    assert (
        event["charge_status"] == "sealed_e2_duration_unknown"
        and event["elapsed_s"] is None
    )
    assert event["assessment_sha256"] == retry.attempts[0]["sha256"]


def test_overlapping_native_import_retries_one_measured_source(
    tmp_path, frozen, monkeypatch
):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Event

    case, (req,) = native_case(tmp_path, frozen, monkeypatch, count=1)
    entered, release = Event(), Event()
    import_once = w9.record_assessment

    def held(**kw):
        entered.set()
        assert release.wait(timeout=15)
        return import_once(**kw)

    monkeypatch.setattr(w9, "record_assessment", held)
    with ThreadPoolExecutor(1) as pool:
        first = pool.submit(
            workflow.run_scenarios, case.folder, case.delivery, packets=[req]
        )
        try:
            assert entered.wait(timeout=15)
            with pytest.raises(DeliveryError, match="owns|owner"):
                workflow.run_scenarios(
                    case.folder, case.delivery, packets=[replace(req, attempt=2)]
                )
        finally:
            release.set()
        assert first.result().attempts[0]["detail"] == "feasible"
    settled = workflow.run_scenarios(
        case.folder, case.delivery, packets=[replace(req, attempt=2)]
    )
    assert (
        settled.attempts[0]["scientific_attempt"] == 1
        and len(list(case.folder.rglob("attempt_*.json"))) == 1
    )


def test_f2_and_offline_reuse_keep_an_unproven_old_e2_attempt_unassessed(
    tray, tmp_path
):
    case, req = tray
    point = case.delivery.points[0]
    row = case.verification.front[0].verify
    pin = case.delivery.files_sha256[point["hsc"]]
    ctrl = json.loads((req.root / "w9_controls.json").read_bytes())
    proof = w9.assess_tray_efficiency(
        evidence_dir=tmp_path / "independent-prior",
        register=case.register,
        point=point,
        verify_row=row,
        case_sha256=pin,
        settings=case.settings,
        plan=workflow._original_plan(ctrl, req),
        stage_readback=req.handoff(),
        evaluator_inputs=req.evaluator_inputs,
        search_id=case.delivery.search_id,
        point_file_sha256=case.delivery.files_sha256[
            f"pareto/point_{req.eval_id}.json"
        ],
    )
    old = json.loads(proof.read_bytes())["assessment"]
    assert old["outcome"] == "feasible"
    old["source"].pop("evaluator_inputs")
    root = case.folder / "report_evidence"
    historical = w9._save_attempt(w9._directory(root, old["identity"]), old)
    old_bytes = historical.read_bytes()
    out = workflow.run_scenarios(case.folder, case.delivery, packets=[req])
    cell = matrix_variant(out, req)["cells"][0]
    assert cell["outcome"] == "unassessed" and "constructor inputs" in cell["reason"]
    assert (
        out.attempts[0]["status"] == "unassessed"
        and out.attempts[0]["charge_status"] == "no_new_charge"
    )
    assert not any(grant["charged_s"] for grant in out.admission["variants"])
    case.render()
    assert out.receipt.name in (case.folder / "report.md").read_text(encoding="utf-8")
    renewed = replace(req, attempt=2)
    assessed = workflow.run_scenarios(
        case.folder, case.delivery, packets=[renewed], time=allowance([renewed])
    )
    refreshed = matrix_variant(assessed, req)["cells"][0]
    assert [a["outcome"] for a in refreshed["attempts"]] == ["unassessed", "feasible"]
    assert refreshed["outcome"] == "feasible" and historical.read_bytes() == old_bytes


@pytest.fixture
def guarded_native_source(tmp_path, monkeypatch):
    from .test_scenario_observation import protected

    yield from protected.__wrapped__(tmp_path, monkeypatch)


def test_real_observer_through_phase_one_f1_native_inventory_w9_and_f2(
    tmp_path, monkeypatch, cs4_workbook, guarded_native_source
):
    """Both observations originate in real E1/D1 on the inert, guarded CS4 state."""
    from sketch2sim.optim import nominal_report, pareto_verification
    from sketch2sim.optim.engine.config import optimizer_settings

    from . import test_pareto_verification as nominal
    from . import test_scenario_observation as source
    from .conftest import WorkbookEditor

    w = source.w
    monkeypatch.setattr(w, "_WORKSPACE_ROOT", tmp_path)
    with WorkbookEditor(cs4_workbook) as book:
        for key, value in {
            "solve_budget": 56,
            "morris_r": 2,
            "sobol_factor": 4,
            "backbone_evals_per_run": 5,  # The workbook's supported minimum.
        }.items():
            book.set("optimizer", key, value)
    # Give this inert plant a genuinely feasible temperature and molar-flow
    # reading. Its ordinary fixture misses both physical constraints.
    real_session = source.disk_session

    def feasible_fixture(*args, **kwargs):
        borrowed, world = real_session(*args, **kwargs)
        native = world.after_solve

        def physical_readings(state):
            native(state)
            streams = state.values["streams"]
            streams["Reactor Effluent"]["T_C"] = 650.0
            flows = streams["Heated Feed"]["flows"]
            flows["Hydrogen"] = 5.2 * (flows["Toluene"] + flows["Benzene"])

        world.after_solve = physical_readings
        return borrowed, world

    monkeypatch.setattr(source, "disk_session", feasible_fixture)
    nominal.guarded_policy(tmp_path, monkeypatch)
    template, build, physical, session, world, plan = source.make_setup(
        tmp_path,
        monkeypatch,
        cs4_workbook,
        "40 segments per bed",
        complete_economics=True,
    )
    variables = w.parse_variables(template.variables)
    settings = template.settings
    run = nominal.RunFolder(
        tmp_path / "published", settings["run"]["run_name"]["value"]
    )
    nominal.register_snapshot(run, settings, "nominal-run")
    for name, data in (
        ("modelling_register.json", template.register),
        ("design_basis.json", build.nominal_design_basis),
    ):
        (run.path / name).write_bytes(w.canonical_json(data))
    folder = run.path / "search" / template.search_id
    folder.mkdir(parents=True)
    actual = w._new_run(
        session,
        plan,
        source.reference.TIMEOUTS,
        lambda *_: None,
        tmp_path,
        world.clock,
        world.clock.sleep,
    )
    with w._evaluator(
        session,
        actual,
        physical,
        variables,
        settings,
        template.nominal_base.case.path,
        folder,
        "nominal-run",
        template.nominal_base.base_case_id,
        template.manifest,
    ) as executor:
        record = nominal.SearchRecord(folder)
        identity = w.e1.search_identity(plan.manifest_sha256, variables, settings)
        stopped = nominal.loop.run_search(
            executor.evaluate,
            lambda: executor.ledger.rows,
            base_case_id=executor.base_case_id,
            spec=nominal.SearchSpec.from_variables(variables),
            settings=optimizer_settings(settings),
            record=record,
            search_id=identity.search_id,
            settings_sha256=settings["sha256"],
            search_identity=identity,
        )
        assert stopped.stop_rule == nominal.loop.STOP_BUDGET
        verification = pareto_verification.verify_front(
            record,
            variables,
            settings,
            base_case_id=executor.base_case_id,
            manifest_sha256=plan.manifest_sha256,
            evaluator=executor,
        )
    if session.case is not None:
        session.close()
    delivery = write_front(folder, verification, settings)
    from collections import Counter

    assert delivery.points, str(
        (
            verification.status,
            Counter(verification.dispositions.values()),
            verification.rows[0]["gate"],
            verification.rows[0].get("metrics"),
            verification.epsilon_g,
        )
    )
    original = workflow.run_scenarios(folder, delivery)
    selected = original.matrix["cohort"][0]["eval_id"]
    point = next(p for p in delivery.points if p["eval_id"] == selected)
    verify = next(
        p.verify for p in verification.front if p.subject["eval_id"] == selected
    )
    selected_pairs = {link["subject"] for link in verification.pair_evidence["links"]}
    rows = [
        r
        for r in verification.rows
        if r["eval_id"] in selected_pairs
        or r["origin"] == "eps_pair"
        and r["verifies"] in selected_pairs
    ]
    search = {
        **record.data,
        "epsilon_g": verification.epsilon_g,
        "epsilon_pairs": verification.pair_evidence,
    }
    subject = replace(
        template,
        point=point,
        verify_row=verify,
        case=source.pin(folder / point["hsc"]),
        search=search,
        calibration_rows=rows,
    )

    def observe():
        authority = source.release(
            tmp_path,
            w.observation_intent(
                subject,
                build=build,
                physical=physical,
                timeouts=source.reference.TIMEOUTS,
            ),
        )
        measured = w.observe_native(
            subject=subject,
            build=build,
            physical=physical,
            session=session,
            authority=authority,
            workspace=tmp_path,
            timeouts=source.reference.TIMEOUTS,
            clock=world.clock,
            sleep=world.clock.sleep,
        )
        checked = source.host_inventory(measured["root"], authority)
        return checked, json.loads(
            (checked["root"] / "w9_observation.json").read_bytes()
        )

    positive, ob = observe()
    assert "row" in ob, ob.get("procedural_stop")
    req = packet(positive, subject.variant(), selected)
    result = workflow.run_scenarios(folder, delivery, packets=[req])
    cell = next(
        c for c in matrix_variant(result, req)["cells"] if c["eval_id"] == selected
    )
    assert cell["outcome"] in ("feasible", "infeasible"), cell
    assert all(value is not None for value in cell["values"].values())
    assert (
        json.loads(result.batch_receipt.read_bytes())["native_executions"][0][
            "paid_search_rows"
        ]
        > 0
    )
    # A future independently released attempt really reaches the paid E1 port;
    # interrupt its cold verify at the same bounded call used by the production observer.
    execute = w.e1.Evaluator.evaluate

    def interrupted(self, request):
        if request.origin == "verify":
            raise w.executor._ProtocolStop(
                "e1_verify", "synthetic cold verification interruption"
            )
        return execute(self, request)

    monkeypatch.setattr(w.e1.Evaluator, "evaluate", interrupted)
    failed, stopped = observe()
    assert (
        stopped["procedural_stop"]["disposition"] == "failed" and "row" not in stopped
    )
    # An interrupted publication leaves the independently inventoried work.
    # Recovery supplies the original completed files without repeating a native call.
    terminal = failed["root"] / "w9_terminal.json"
    terminal_bytes = terminal.read_bytes()
    terminal.unlink()
    inv = failed["inventory"]
    cut = workflow.ScenarioInterruption(
        selected,
        subject.variant_key,
        failed["root"],
        inv["authority_path"],
        inv["authority_sha256"],
        inv["files"]["w9_attempt.json"],
        inv["files"]["observation.jsonl"],
        inv["files"]["isolated_search/" + w.e1.LEDGER_NAME],
    )
    pending = workflow.run_scenarios(folder, delivery, interrupted=[cut])
    charges = json.loads(pending.batch_receipt.read_bytes())["native_executions"]
    recorded = next(item for item in charges if item["outcome"] == "incomplete")
    assert recorded["paid_search_rows"] > 0 and recorded["observation_wall_s"] is None
    terminal.write_bytes(terminal_bytes)
    second = replace(packet(failed, subject.variant(), selected), attempt=2)
    result = workflow.run_scenarios(folder, delivery, packets=[second])
    assert sorted(
        item["outcome"]
        for item in next(
            c for c in matrix_variant(result, req)["cells"] if c["eval_id"] == selected
        )["attempts"]
    ) == sorted([cell["outcome"], "failed"])
    assert len(json.loads(result.batch_receipt.read_bytes())["native_executions"]) == 2
    nominal_report.write_report(
        folder,
        verification,
        delivery,
        settings=settings,
        variables=variables,
        design_basis=build.nominal_design_basis,
        register=template.register,
    )
    assert result.receipt.name in (folder / "report.md").read_text(encoding="utf-8")


def test_dispatcher_reconstructs_full_study_binding_from_signed_tray_control(
    tmp_path, monkeypatch, cs4_workbook
):
    from sketch2sim.optim.capex_costing import CostPoint

    from . import test_pareto_verification as producer
    from . import test_scenario_observation as plant
    from .test_capex_gap_reporting import freeze_original_register

    # The dispatcher needs a published F1 cohort. This synthetic economic scope
    # prices only the eligible reactor and supplies the two motor efficiencies.
    # The complete cs4 plant remains unpriced in the ordinary full-study test.
    for unit in sizing.CS4_COST_TABLE:
        if unit != "R-101":
            monkeypatch.setitem(
                sizing.CS4_COST_TABLE, unit, "existing synthetic equipment"
            )
    plant_dir = tmp_path / "plant"
    plant_dir.mkdir()
    subject, _, physical, _, _, d1 = plant.make_setup(
        plant_dir,
        monkeypatch,
        cs4_workbook,
        "0.7",
        scoped_costing=True,
        full_study=True,
    )
    settings = copy.deepcopy(subject.settings)
    for key in (
        "electric_drive_efficiency_pump",
        "electric_drive_efficiency_compressor",
    ):
        settings["sizing"][key] = {**settings["sizing"][key], "value": 1.0}
    settings["sha256"] = settings_sha256(settings)
    monkeypatch.setattr(
        external, "nominal_manifest", lambda: copy.deepcopy(subject.manifest)
    )
    original_init = producer.Nominal.__init__
    charges = {}

    def build_evaluator(port, *args, **kwargs):
        original_init(port, *args, **kwargs)
        engine, _, _ = plant.w._engine(
            physical,
            d1,
            subject.manifest,
            port.settings,
            modelling_register_sha256=subject.register_pin(),
        )
        port.inputs_sha256, witness = external.original_tray_inputs(
            tmp_path / "producing_e1", port.settings, engine._plan, port.variables
        )
        charges.update(port=port, engine=engine, witness=witness)

    monkeypatch.setattr(producer.Nominal, "__init__", build_evaluator)

    def price(row):
        if row.get("metrics") is None:
            return
        ev = charges["port"]
        raw = copy.deepcopy(subject.verify_row["raw"])
        point = CostPoint(
            ev.search_identity.search_id,
            row["run_id"],
            row["eval_id"],
            f"{row['eval_id']:032x}",
        )
        raw["costing_point"] = asdict(point)
        scale = row["scale_factor"] = subject.verify_row["scale_factor"]
        cost = charges["engine"](
            results=raw,
            utilities=raw["utilities"],
            settings=ev.settings,
            scale_factor=scale,
            cost_point=point,
        )
        assert all(cost["metrics"][key] is not None for key in w9.OBJECTIVES), cost[
            "flags"
        ]
        row.update(metrics=cost["metrics"], e2_breakdown=cost["e2_breakdown"], raw=raw)

    case = ReportSearch(
        tmp_path / "f1",
        settings,
        1,
        transform=price,
        manifest=subject.manifest,
        register=subject.register,
    )
    (_,) = case.delivery.points
    freeze_original_register(
        case, subject.register, raw=subject.modelling_register.path.read_bytes()
    )
    monkeypatch.setattr(external, "nominal_search_id", lambda: case.identity.search_id)
    selected = variant(case, "E2")
    (verified,) = case.verification.front
    row = verified.verify
    idx = verified.subject["eval_id"]
    column = d1.column
    case_pin = case.delivery.files_sha256[f"pareto/point_{idx}.hsc"]
    binding = asdict(charges["engine"]._plan.costing_binding)
    controls = {
        "producer": "sketch2sim.optim.specification_exec._Run.check",
        "producer_sha256": external.file_pin("specification_exec.py"),
        "column_hysys_name": column,
        "nominal_manifest": subject.manifest,
        "full_study_costing_binding": binding,
    }
    observation = {
        "observed_case_sha256": case_pin,
        "access": "tray_section.NumberOfTrays.get",
        "column_id": "T-101",
        "tray_section": "Main Tower",
        "objects": {
            column: external.observed_member(
                column, "NumberOfTrays", 25, "tray_section.NumberOfTrays.get"
            )
        },
    }
    economics = workflow.TrayEconomics(
        d1.gate_inputs.product.component,
        d1.gate_inputs.component_order,
        d1.gate_inputs.molecular_weights,
        physical.feeds,
        physical.credited_streams,
    )

    def request(metadata, number):
        observed = external.manifest_bundle(
            tmp_path,
            selected,
            row,
            case_pin,
            "verified_tray_read",
            observation,
            metadata,
        )
        return packet(
            observed,
            selected,
            idx,
            attempt=number,
            tray_economics=economics,
            evaluator_inputs=charges["witness"],
        )

    req = request(controls, 1)
    original = (case.folder / "evaluations.jsonl").read_bytes()
    actual = workflow.run_scenarios(
        case.folder, case.delivery, packets=[req], time=allowance([req])
    )
    assert actual.attempts[0]["status"] == "recosted", actual.attempts
    native = [
        c
        for v in actual.matrix["variants"]
        if v["route"] == "HYSYS"
        for c in v["cells"]
    ]
    assert native and all(
        c["outcome"] == "unassessed" and "pending Run 2a qualification" in c["reason"]
        for c in native
    )
    (cell,) = matrix_variant(actual, req)["cells"]
    saved = actual.matrix["custody"]["attempt_documents"][
        cell["attempts"][0]["sha256"]
    ]["assessment"]["source"]
    assert (
        saved["e2_result"]["e2_breakdown"]["costing_point"]
        == row["e2_breakdown"]["costing_point"]
    )
    assert saved["pins"]["scaled_raw"] == w9._digest(row["raw"])
    assert w9._digest(saved["plan"]["costing_binding"]) == w9._digest(binding)
    repeated = workflow.run_scenarios(case.folder, case.delivery, packets=[req])
    assert repeated.attempts[0]["status"] == "reused"
    for n, field in enumerate(
        ("modelling_register_sha256", "com_registry_sha256", "d0_record_sha256"), 2
    ):
        changed = copy.deepcopy(controls)
        changed["full_study_costing_binding"][field] = "0" * 64
        wrong = request(changed, n)
        rejected = workflow.run_scenarios(
            case.folder, case.delivery, packets=[wrong], time=allowance([wrong])
        )
        assert rejected.attempts[0]["status"] == "unassessed", rejected.attempts
        assert not any(event["charged_s"] for event in rejected.admission["variants"])
    assert (case.folder / "evaluations.jsonl").read_bytes() == original


def test_full_study_register_dispatches_only_the_free_condenser_comparison(
    tmp_path, frozen
):
    from .test_capex_gap_reporting import fixture_json, freeze_original_register

    historical = fixture_json("modelling_register.json")
    revised = copy.deepcopy(historical)
    name = "design_alternative:T-101:condenser_temperature"
    comparison = next(e for e in revised["entries"] if e["id"] == name)
    comparison["alternatives"] = [
        {
            "statement": "Let the condenser temperature solve freely instead of setting it from the column top pressure.",
            "needs": "HYSYS",
        }
    ]
    assert [
        v["choice"] for v in w9.scenario_variants(historical) if v["entry_id"] == name
    ] == ["free temperature", "pressure-dependent temperature"]
    case = ReportSearch(tmp_path, frozen, 1, register=revised)
    freeze_original_register(case, revised)
    result = workflow.run_scenarios(case.folder, case.delivery)
    (single,) = [v for v in result.matrix["variants"] if v["entry_id"] == name]
    assert (
        single["recognized"]
        and single["choice"] == "free temperature"
        and single["route"] == "HYSYS"
    )
    assert single["cells"] and all(
        c["outcome"] == "unassessed" for c in single["cells"]
    )
    assert all(
        "freely solved condenser temperature" in c["reason"] for c in single["cells"]
    )
    assert result.attempts == ()
