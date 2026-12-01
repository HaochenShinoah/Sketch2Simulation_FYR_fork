"""Exercise M2's Run 4 admission with synthetic, independently pinned records."""

import builtins
import io
import json
import os
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from .fake_hysys import no_real_hysys  # noqa: F401 - this fixture prohibits native access
from .test_m2_driver import save, sha, synthetic_run3


@pytest.fixture(autouse=True)
def only_standins(monkeypatch, tmp_path):
    import win32com.client

    from sketch2sim.optim import m2_run4_evidence as evidence
    from sketch2sim.optim.hysys.com_facts import load_registry
    from tools.hysys_probes import hysys_cs4_run4_d1 as producer

    protected = {
        (producer.ROOT / producer.FILES[key]).resolve() for key in producer.ORACLES
    } | {
        (producer.ROOT / "tools/hysys_probes/results/probe11_cs4_oracle.json").resolve()
    }

    def guard(original):
        def checked(file, *args, **kwargs):
            if isinstance(file, (str, bytes, os.PathLike)):
                path = Path(os.fsdecode(file))
                if path.name.casefold() == ".env" or path.resolve() in protected:
                    pytest.fail("Run 4 admission test reached a protected original")
            return original(file, *args, **kwargs)

        return checked

    def no_native(*args, **kwargs):
        pytest.fail("Run 4 evidence must not start or interrogate an application")

    for module in (builtins, io):
        monkeypatch.setattr(module, "open", guard(module.open))
    for name in ("Dispatch", "DispatchEx", "GetActiveObject"):
        monkeypatch.setattr(win32com.client, name, no_native)
    for name in (
        "native_bindings",
        "host_child",
        "host_launch",
        "host_ac_power",
        "host_census",
    ):
        monkeypatch.setattr(producer, name, no_native)
    assert sha(evidence.DRIVER) == evidence.DRIVER_SHA256
    # Keep the fake release private to this test process and its temporary roots.
    # A later registry publication or D1 change must not turn a synthetic
    # regression into a claim about the historical native inputs.
    monkeypatch.setattr(producer, "LIVE_LOG_ROOT", tmp_path / "unused-fake-host")
    monkeypatch.setattr(producer, "LIVE_RUN_ROOT", tmp_path / "unused-fake-case")
    monkeypatch.setattr(producer, "LIVE_MARKER", tmp_path / "unused-fake-marker")
    registry = load_registry()
    monkeypatch.setattr(
        producer, "REGISTRY_CANONICAL_SHA256", producer.sp._registry_sha256(registry)
    )
    monkeypatch.setattr(
        producer,
        "R3_VERIFIED_STARTING_HANDLES",
        producer.sp.check_members(registry).since_verified,
    )
    monkeypatch.setattr(
        producer,
        "D1_SOURCE_PINS",
        {
            "D1_planner_source": sha(Path(producer.sp.__file__)),
            "D1_executor_source": sha(Path(producer.sx.__file__)),
        },
    )
    monkeypatch.setattr(producer, "SESSION_SOURCE_PIN", sha(producer.SESSION_SOURCE))


def _copy(earlier, dest):
    dest.parent.mkdir(exist_ok=True, parents=True)
    dest.write_bytes(earlier.read_bytes())


def emit_run4_journal(plan, out, private, protocol, record, match, beds, *, offset=0.0):
    """Run the released D1 executor and journal on a temp-only, explicitly seeded case."""
    from sketch2sim.optim import spec_manifest
    from tests.optim import standin_completed_case as st
    from tests.optim.test_specification_exec import TIMEOUTS, inject_held_stoichiometry
    from tools.hysys_probes import hysys_cs4_run4_d1 as producer

    snap = match["snapshot"]
    values = {
        "streams": {
            name: {
                "T_C": row["T_C"],
                "P_kPa": row["P_kPa"],
                "flows": row["flows_kgmole_h"],
            }
            for name, row in snap["streams"].items()
        },
        "duties": dict(snap["duties_kW"]),
    }
    world = st.CompletedCase(
        values=values, bed_physics=False, after_end_law="p16", solving_reads=1
    )
    working_case = private.with_name("completed.hsc")
    trial = protocol.parent.parent / "standin_executor" / out.name
    journal = producer.Journal(protocol)
    try:
        with pytest.MonkeyPatch.context() as patches:
            patches.setattr(st, "CASE_PATH", working_case)
            patches.setattr(spec_manifest, "ORACLE_RECORD_PATH", private)
            session, _ = st.standin_session(world)
            raw = [plan.law.stoichiometry[0], -32767, -32767, -32767]
            inject_held_stoichiometry(
                patches, world, {"the Add handle": raw, "a fresh Item": raw}
            )
            if offset:
                get = st._KineticReaction.__getattr__

                def observed(obj, key):
                    value = get(obj, key)
                    if (
                        key == "ForwardFrequencyFactor"
                        and world.releases == 1
                        and not world.held
                    ):
                        return value + offset
                    return value

                patches.setattr(st._KineticReaction, "__getattr__", observed)
            with journal.block("d1"):
                result = producer.sx.run_d1(
                    session,
                    plan,
                    out_dir=trial,
                    timeouts=TIMEOUTS,
                    log=journal.log,
                    sleep=world.clock.sleep,
                    clock=world.clock,
                )
            measured = json.loads(result.d1_record.read_bytes())
            stage1 = json.loads((trial / producer.sp.GATE_RECORD_FILE).read_bytes())
            assert stage1["status"] == "ok", (measured["outcome"], stage1)
            record.update(
                observed_law=measured["observed_law"],
                law_after_end=measured["law_after_end"],
                solves=measured["solves"],
                gate=measured["gate"],
            )
            record["objects"][plan.set_name] = measured["objects"][plan.set_name]
            for bed in plan.beds:
                writes = measured["objects"][bed.hysys_name]["writes"]
                record["objects"][bed.hysys_name]["writes"].extend(
                    w for w in writes if w["member"] == "ReactionSet"
                )
            with journal.block("validator"):
                for bed in beds:
                    journal.log("solved_bed_void_fraction", bed)
            return stage1
    finally:
        journal.stream.close()


def make_run4(tmp_path, *, a_offset=0.0):
    from sketch2sim.optim import m2_driver as m
    from sketch2sim.optim import m2_run4_evidence as r
    from tests.optim import standin_completed_case as st
    from tests.optim.test_specification import BASIS, PRODUCT, REGISTRY
    from tools.hysys_probes import hysys_cs4_run4_d1 as producer

    m1, host, old, _ = synthetic_run3(tmp_path)
    original = old.profile
    rid, registered = old.run_id, old.registration.replace("run3", "run4")
    out = m1 / "d1" / rid
    batch = host / registered
    protocol = batch / "protocol"
    protocol.mkdir(parents=True)
    private = m1 / "run4/probe16_cs4_oracle.json"
    oracle_copy = batch / private.name
    for dest in (oracle_copy, private):
        _copy(original.oracle_copy, dest)
    profile = r.Run4Profile(
        dict(original.inputs),
        dict(original.d1_sources),
        original.d1_files,
        original.register,
        original.source_manifest,
        original.completion,
        original.registration_uuid,
    )
    manifest = json.loads((out / "spec_manifest.json").read_bytes())
    record = json.loads((out / "d1_record.json").read_bytes())
    match = json.loads((out / "match_report.json").read_bytes())
    summary = json.loads(
        (host / old.registration / "protocol/summary.json").read_bytes()
    )
    d0 = json.loads(original.d1_files["d0_record"].read_bytes())
    plan = m.d1.plan_d1(
        manifest,
        d0,
        BASIS,
        product=PRODUCT,
        registry=REGISTRY,
        utilities=st.UTILITIES,
        case_file=original.d1_files["completed"],
        run3_acceptance=True,
        partial_held_stoichiometry=True,
    )
    record.update(inputs=m.d1._thaw(plan.inputs), d1_version=producer.D1_RUN4_VERSION)
    record["observed_law"]["case_path"] = str(private.with_name("completed.hsc"))
    record["oracle_record"]["path"] = match["oracle_record"] = match[
        "oracle_record_read"
    ]["path"] = str(private)
    beds = [
        {
            "bed": bed.hysys_name,
            "unit": "R-101",
            "member": "VoidFraction",
            "units": "1",
            "raw": record["objects"][bed.hysys_name]["reads"]["VoidFraction"],
        }
        for bed in plan.beds
    ]
    gate = emit_run4_journal(
        plan, out, private, protocol, record, match, beds, offset=a_offset
    )
    save(out / "gate_record.json", gate)
    summary["gate"] = gate
    if a_offset:
        match["reaction_set"]["A"]["d1"] = record["observed_law"]["law"]["A"]
    summary["validator"]["solved_bed_reads"] = beds
    summary.update(
        run_number=4,
        d1_version=producer.D1_RUN4_VERSION,
        script_sha256=r.DRIVER_SHA256,
        session_source_sha256=producer.SESSION_SOURCE_PIN,
        registered_oracle_copy=str(oracle_copy),
        oracle_working_copy=str(private),
        watchdog_s=producer.LIVE_PROFILE.watchdog_s,
    )
    doc = json.loads(oracle_copy.read_bytes())
    data = SimpleNamespace(
        oracle=m.d1.oracle_match_inputs(doc),
        oracle_identity=producer.oracle_set_identity(doc),
        plan=plan,
        d0=d0,
        hashes=profile.inputs,
        oracle_copy=private,
    )
    summary["match"] = producer.checked_match(data, record, match)
    save(out / "d1_record.json", record)
    save(out / "match_report.json", match)
    save(protocol / "summary.json", summary)
    pins = {name: sha(out / name) for name in m.OUTPUTS}
    pins.update({name: sha(protocol / name) for name in ("summary.json", r.JOURNAL)})
    return (
        m1,
        host,
        r.Run4Custody(rid, registered, 0, old.terminal_census, pins, profile),
        plan,
    )


def test_run4_scientific_admission_and_distinct_release(tmp_path):
    from sketch2sim.optim import m2_driver as m

    m1, host, post, plan = make_run4(tmp_path)
    result = m._admit(m1, host, post, "stand-in")
    assert result.record["run_id"] == post.run_id
    assert result.sha256 == post.sha256["base.hsc"]
    assert result.manifest["manifest_sha256"] == plan.manifest_sha256
    assert m.reconstruct_d1_plan(result, **post.profile.d1_files).inputs == plan.inputs
    with pytest.raises(m.MissingSource, match="registered owner receipt"):
        m._admit(m1, host, post, "HYSYS")
    with pytest.raises(m.MissingSource, match="historical custody"):
        m.read_accepted_run3(post)


def _change(root, post, name, edit):
    path = root / name
    doc = json.loads(path.read_bytes())
    edit(doc)
    save(path, doc)
    return replace(post, sha256={**post.sha256, name: sha(path)})


@pytest.mark.parametrize("code", [False, 1, 7, 9, 10, 11, None])
def test_exit_is_typed_and_zero_only(tmp_path, code):
    from sketch2sim.optim import m2_driver as m

    m1, hs, post, _ = make_run4(tmp_path)
    with pytest.raises(m.MissingSource, match="successful observed host exit"):
        m._admit(m1, hs, replace(post, observed_exit=code), "stand-in")


@pytest.mark.parametrize(
    "change",
    [
        "missing-comparison",
        "wrong-bed-set",
        "wrong-version",
        "missing-uuid",
        "held-vector",
        "second-held-handle",
        "solved-bed",
        "wrong-oracle-copy",
        "incomplete",
        "mismatch",
        "changed-base",
        "well-formed-foreign-root",
        "replaced-workbook",
        "other-registry",
        "wrong-geometry",
        "lost-journal",
        "false-acceptance",
        "missing-raw-law",
    ],
)
def test_run4_rejects_stale_or_incomplete_evidence_even_with_new_output_hashes(
    tmp_path, change
):
    from sketch2sim.optim import m2_driver as m

    m1, host, post, _ = make_run4(tmp_path)
    science = m1 / "d1" / post.run_id
    protocol = host / post.registration / "protocol"
    if change == "missing-comparison":
        post = _change(
            science, post, "match_report.json", lambda d: d["readings"].pop()
        )
    elif change == "wrong-bed-set":
        post = _change(
            science,
            post,
            "d1_record.json",
            lambda d: d["observed_law"]["bed_sets"].update({"R-101 Bed 2": "other"}),
        )
    elif change == "missing-raw-law":
        post = _change(
            science,
            post,
            "d1_record.json",
            lambda d: d["observed_law"]["law"].pop("rate_units"),
        )
    elif change == "wrong-version":
        post = _change(
            science,
            post,
            "d1_record.json",
            lambda d: d.update(d1_version=m.d1.RUN3_D1_VERSION),
        )
    elif change == "missing-uuid":
        post = _change(
            protocol, post, "summary.json", lambda d: d.pop("registration_uuid")
        )
    elif change in ("held-vector", "second-held-handle", "solved-bed"):
        journal = protocol / "run4.jsonl"
        rows = [json.loads(row) for row in journal.read_bytes().splitlines()]
        held = [
            r
            for r in rows
            if r["record"].get("use")
            == "kinetic_reaction.ReactantStoichCoefValue.get@after_end"
        ]
        if change == "held-vector":
            held[0]["record"]["result"][0] = 99
        elif change == "second-held-handle":
            rows.remove(held[1])
        else:
            next(r for r in rows if r["event"] == "solved_bed_void_fraction")["record"][
                "raw"
            ] = 0.2
        journal.write_text(
            "\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8"
        )
        post = replace(post, sha256={**post.sha256, journal.name: sha(journal)})
    elif change == "wrong-oracle-copy":
        post = _change(
            protocol,
            post,
            "summary.json",
            lambda d: d.update(registered_oracle_copy=d["oracle_working_copy"]),
        )
    elif change in ("incomplete", "mismatch", "false-acceptance"):

        def alter(d):
            if change == "false-acceptance":
                d["purpose_met"] = 1
            elif change == "incomplete":
                d["acceptance"]["complete"] = False
            else:
                d["exit_code"] = 11

        post = _change(protocol, post, "summary.json", alter)
    elif change == "changed-base":
        (science / "base.hsc").write_bytes(b"another-observation")
    elif change == "well-formed-foreign-root":
        post = replace(post, registration="x2_run4_20320101T010203456")
    elif change in ("replaced-workbook", "other-registry"):
        role = "workbook" if change == "replaced-workbook" else "registry"
        wrong = tmp_path / "different" / post.profile.d1_files[role].name
        wrong.parent.mkdir()
        wrong.write_bytes(b"another-registered-input")
        post = replace(
            post,
            profile=replace(
                post.profile, d1_files={**post.profile.d1_files, role: wrong}
            ),
        )
    elif change == "wrong-geometry":

        def geometry(doc):
            row = next(
                r
                for r in doc["objects"]["R-101 Bed 2"]["writes"]
                if r["member"] == "TubeLengthValue"
            )
            row["tubes"] = 2

        post = _change(science, post, "d1_record.json", geometry)
    elif change == "lost-journal":
        (protocol / "run4.jsonl").unlink()
    with pytest.raises(m.MissingSource):
        m._admit(m1, host, post, "stand-in")


@pytest.mark.parametrize(
    "change",
    [
        "fresh-heat-sentinel",
        "fresh-active-list",
        "fresh-wrong-reaction",
        "fresh-A",
        "fresh-stoichiometry",
        "fresh-units",
        "fresh-handle-context",
        "fresh-order",
        "fresh-duplicate",
        "fresh-ambiguous-result",
        "fresh-bed-missing",
        "fresh-bed-readback",
        "held-bed-missing",
        "held-bed-readback",
        "held-bed-reordered",
        "held-bed-ambiguous-name",
        "missing-add",
        "missing-hold",
        "premature-release",
        "held-readable-basis",
        "held-missing-readable",
        "held-unlisted-error",
        "held-package-set",
        "extra-held-lookup",
        "foreign-held-error",
        "wrong-hold-context",
        "missing-group",
        "missing-quiescence",
        "poll-count",
        "inactive-gate",
        "missing-gate",
        "gate-leftover",
        "gate-unit",
        "gate-reordered",
        "reserved-as-validator",
        "duplicate-json-field",
        "gate-nonconvergence",
        "gate-unknown",
        "gate-missing-value",
        "gate-duplicate-value",
    ],
)
def test_ordered_raw_producer_reads_cannot_be_repinned_as_success(tmp_path, change):
    from sketch2sim.optim import m2_driver as m

    m1, host, post, _ = make_run4(tmp_path)
    journal = host / post.registration / "protocol/run4.jsonl"
    rows = [json.loads(line) for line in journal.read_bytes().splitlines()]

    def delay(block, use, **context):
        return [
            i
            for i, entry in enumerate(rows)
            if entry["event"] == "d1"
            and entry["record"]["block"] == block
            and entry["record"]["use"] == use
            and all(entry["record"].get(k) == v for k, v in context.items())
        ]

    def first(block, use, **context):
        return delay(block, use, **context)[0]

    release = "release"
    fresh = "kinetic_reaction."
    active = first(release, "reaction_set.ActiveReactions.Names.get@first_release")
    rate = first(release, fresh + "ForwardFrequencyFactor.get@first_release")
    attached = delay(release, "pfr.ReactionSet.get@first_release")
    held = [
        i
        for i, r in enumerate(rows)
        if r["record"].get("use") == "pfr.ReactionSet.put@srk_held"
    ]
    acq = next(
        i
        for i, r in enumerate(rows)
        if r["record"].get("use")
        == "reaction_package_manager.ReactionSets.Add.call@completed_srk"
    )
    hold = next(i for i, r in enumerate(rows) if r["record"].get("hold") is True)
    heat = first(release, fresh + "HeatOfReactionValue.get@first_release")
    status = first("gate", "column_flowsheet.CfsConverged.get")
    flow = first("gate", "material_stream.MolarFlow.GetValue.call")
    if change == "fresh-heat-sentinel":
        rows[heat]["record"]["result"] = -32767
    elif change == "fresh-active-list":
        rows[active]["record"]["result"] = ["wrong reaction"]
    elif change == "fresh-wrong-reaction":
        rows[rate]["record"]["reaction"] = "other reactor"
    elif change == "fresh-A":
        rows[rate]["record"]["result"] *= 1.5
    elif change == "fresh-stoichiometry":
        rows[first(release, fresh + "ReactantStoichCoefValue.get@first_release")][
            "record"
        ]["result"][0] = -32767
    elif change == "fresh-units":
        rows[first(release, fresh + "RateUnits.get@first_release")]["record"][
            "result"
        ] = "unknown"
    elif change == "fresh-handle-context":
        rows[active - 2]["record"]["name"] = "different set"
    elif change == "fresh-order":
        rows[rate], rows[rate + 1] = rows[rate + 1], rows[rate]
    elif change == "fresh-duplicate":
        rows.insert(rate, rows[rate])
    elif change == "fresh-ambiguous-result":
        rows[rate]["record"]["error"] = "E_FAIL"
    elif change == "fresh-bed-missing":
        del rows[attached[1]]
    elif change == "fresh-bed-readback":
        rows[attached[1] + 1]["record"]["result"] = "foreign set"
    elif change == "held-bed-missing":
        del rows[held[1] + 1]
    elif change == "held-bed-readback":
        rows[held[1] + 2]["record"]["result"] = "foreign set"
    elif change == "held-bed-ambiguous-name":
        rows.insert(held[1] + 3, rows[held[1] + 2])
    elif change == "held-bed-reordered":
        rows[held[0]], rows[held[1]] = rows[held[1]], rows[held[0]]
    elif change in {
        "held-readable-basis",
        "held-missing-readable",
        "held-unlisted-error",
        "held-package-set",
        "extra-held-lookup",
        "foreign-held-error",
    }:
        basis = first(
            "reaction_set",
            "kinetic_reaction.Basis.get@after_end",
            handle="the Add handle",
        )
        if change == "held-readable-basis":
            rows[basis]["record"]["result"] = 99
        elif change == "held-missing-readable":
            del rows[basis]
        elif change == "held-unlisted-error":
            rows[basis]["record"].pop("result")
            rows[basis]["record"]["error"] = "unexpected E_FAIL"
        elif change == "held-package-set":
            rows[
                first(
                    "reaction_set",
                    "fluid_package.ReactionPackage.ReactionSets.Names.get",
                )
            ]["record"]["result"] = []
        elif change == "extra-held-lookup":
            foreign = json.loads(json.dumps(rows[acq]))
            foreign["record"].update(
                use="reaction_package_manager.ReactionSets.Item.get", step="read"
            )
            rows.insert(held[0] - 2, foreign)
        else:
            idx = first(
                "reaction_set",
                "kinetic_reaction.ForwardFrequencyFactor.get@after_end",
                handle="a fresh Item",
            )
            rows[idx]["record"]["error"] = "a different exception"
    elif change == "missing-add":
        del rows[acq]
    elif change == "missing-hold":
        del rows[hold]
    elif change == "premature-release":
        rows[hold]["record"].pop("hold")
        rows[hold]["record"]["release"] = "open loop"
    elif change == "wrong-hold-context":
        actual = rows[held[0] + 1]
        actual["step"] = "validator"
    elif change == "missing-group":
        del rows[active - 4 : heat + 1]
    elif change == "missing-quiescence":
        del rows[first(release, "solver.IsSolving.get")]
    elif change == "poll-count":
        rows[first(release, "solver.IsSolving.get")]["record"]["result"] = True
        # Repeating a recorded idle read too early contradicts the genuine poll count.
        for i in delay(release, "solver.IsSolving.get"):
            rows[i]["record"]["result"] = False
    elif change == "inactive-gate":
        rows[status]["step"] = "d1.release"
    elif change == "missing-gate":
        rows = [r for r in rows if r["step"] != "d1.gate"]
    elif change == "gate-leftover":
        rows.insert(status + 1, rows[status])
    elif change == "gate-unit":
        rows[flow]["record"]["unit"] = "kg/s"
    elif change == "gate-reordered":
        rows[status], rows[status + 1] = rows[status + 1], rows[status]
    elif change == "gate-nonconvergence":
        rows[status]["record"]["result"] = False
    elif change == "gate-unknown":
        rows[first("gate", "material_stream.MolarFlow.IsKnown.get")]["record"][
            "result"
        ] = False
    elif change == "gate-missing-value":
        del rows[flow]
    elif change == "gate-duplicate-value":
        rows.insert(flow + 1, rows[flow])
    elif change == "reserved-as-validator":
        extra = json.loads(json.dumps(rows[heat]))
        extra["step"] = "validator"
        extra["record"]["block"] = "lookup"
        extra["record"]["result"] = -32767
        rows.append(extra)
    # A reordered or repeated call must fail on its meaning even with fresh, valid stamps.
    for i, row in enumerate(rows):
        row["t_s"] = i + 1
    encoded = [json.dumps(row) for row in rows]
    if change == "duplicate-json-field":
        encoded[heat] = encoded[heat].replace(
            '"result":', '"result": -32767, "result":'
        )
    journal.write_bytes(("\n".join(encoded) + "\n").encode())
    post = replace(post, sha256={**post.sha256, journal.name: sha(journal)})
    with pytest.raises(m.MissingSource):
        m._admit(m1, host, post, "stand-in")


@pytest.mark.parametrize(
    ("step", "event", "change"),
    [
        (step, event, change)
        for step, event in (
            ("d1", "enter"),
            ("d1.snapshot", "end"),
            ("validator", "enter"),
            ("validator", "end"),
        )
        for change in ("missing", "duplicate", "wrong-result")
    ]
    + [
        ("d1.snapshot", "end", "after-validator-start"),
        ("validator", "end", "before-reads"),
        ("validator", "enter", "foreign-wrapper"),
    ],
)
def test_run4_requires_both_complete_scientific_wrappers(tmp_path, step, event, change):
    from sketch2sim.optim import m2_driver as m

    m1, host, post, _ = make_run4(tmp_path)
    journal = host / post.registration / "protocol/run4.jsonl"
    rows = [json.loads(line) for line in journal.read_bytes().splitlines()]
    i = next(i for i, r in enumerate(rows) if (r["step"], r["event"]) == (step, event))
    if change == "missing":
        del rows[i]
    elif change == "duplicate":
        rows.insert(i, rows[i].copy())
    elif change == "wrong-result":
        rows[i]["record"] = {"outcome": "RuntimeError", "detail": "the executor raised"}
    elif change in {"after-validator-start", "before-reads"}:
        closing = rows.pop(i)
        opening = next(
            k
            for k, r in enumerate(rows)
            if (r["step"], r["event"]) == ("validator", "enter")
        )
        rows.insert(opening + 1, closing)
    elif change == "foreign-wrapper":
        rows.insert(i, {"event": "enter", "step": "quit", "record": {}})
    for k, entry in enumerate(rows):
        entry["t_s"] = k + 1
    journal.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    post = replace(post, sha256={**post.sha256, journal.name: sha(journal)})
    with pytest.raises(m.MissingSource):
        m._admit(m1, host, post, "stand-in")


def test_scoped_regression_compares_only_shared_stream_readings_in_native_units(
    tmp_path,
):
    from sketch2sim.optim import m2_driver as m
    from sketch2sim.optim import m2_regression as regression

    m1, host, post, plan = make_run4(tmp_path)
    base = m._admit(m1, host, post, "stand-in")
    name = plan.d0.streams["S1"]
    top = plan.column
    observed = base.match["snapshot"]["streams"][name]
    values = {
        "costing_stream_P_kPa": {name: observed["P_kPa"]},
        "costing_stream_T_C": {name: observed["T_C"]},
        "costing_top_stage_T_C": {top: 61.25},
    }
    reads = [
        {"group": group, "key": key, "name": key, "class": "intensive", "unit": unit}
        for group, key, unit in (
            ("costing_stream_P_kPa", name, "kPa"),
            ("costing_stream_T_C", name, "C"),
            ("costing_top_stage_T_C", top, "C"),
        )
    ]
    row = {
        "raw": {**values, "utilities": {}},
        "scale_factor": 2.5,
        "gate": base.record["gate"],
    }
    energy = SimpleNamespace(energy_streams=(), feeds=(), credited_streams=())
    legacy = regression.comparison(row, base, plan, energy, [], {}, {})
    scoped = regression.comparison(row, base, plan, energy, reads, {}, {})
    assert (
        scoped["basis"].startswith(legacy["basis"])
        and "costing_top_stage_T_C" not in legacy["basis"]
    )
    assert "no shared P16 reading" in scoped["basis"]
    assert set(scoped["rows"]) - set(legacy["rows"]) == {
        f"stream:{name}:P_kPa",
        f"stream:{name}:T_C",
    }
    for reading, unit in (("P_kPa", "kPa"), ("T_C", "C")):
        data = scoped["rows"][f"stream:{name}:{reading}"]
        assert (
            data["e1"] == observed[reading] and data["unit"] == unit and data["within"]
        )
    assert row["raw"]["costing_top_stage_T_C"] == {top: 61.25}


def test_first_release_keeps_the_approved_numeric_tolerance(tmp_path):
    from sketch2sim.optim import m2_driver as m

    m1, host, post, plan = make_run4(tmp_path, a_offset=1e-7)
    observed = m._admit(m1, host, post, "stand-in").record["observed_law"]["law"]["A"]
    assert observed != plan.law.A
    assert m.d1.same_law_value("A", observed, plan.law.A)


def test_public_native_gate_has_no_caller_selected_location_or_start(
    tmp_path, monkeypatch, capsys
):
    from inspect import signature

    from sketch2sim.optim import m2_driver as m
    from tools.hysys_probes import hysys_cs4_run4_d1 as producer

    assert not signature(m.read_accepted_run4).parameters
    monkeypatch.setattr(
        producer, "LIVE_LOG_ROOT", tmp_path / "absent-registered-receipt"
    )
    with pytest.raises(m.MissingSource):
        m.read_accepted_run4()
    assert m.command("first-e1", []) != 0
    assert m.command("search", []) != 0
    assert "steps 0 and 6" in capsys.readouterr().err


def _stage_audit_boundary(tmp_path, monkeypatch):
    """Supply the adapter with labelled test files, never a real owner publication."""
    from sketch2sim.optim import m2_driver as m
    from sketch2sim.optim import m2_run4_evidence as r
    from tools.hysys_probes import hysys_cs4_run4_d1 as producer

    m1, hosts, post, plan = make_run4(tmp_path)
    profile, batch = post.profile, hosts / post.registration
    files = {role: profile.d1_files[key] for key, role in r.D1_ROLES.items()}
    files.update(
        manifest=profile.source_manifest,
        completion=profile.completion,
        register=profile.register,
    )
    for key in ("oracle11", "oracle16"):
        files[key] = tmp_path / (key + "_synthetic.bin")
        files[key].write_bytes(key.encode())
    files["oracle_record"] = tmp_path / "synthetic_reference.json"
    reference = tmp_path / "synthetic_reference_copy.json"
    for target in (files["oracle_record"], reference):
        _copy(batch / "probe16_cs4_oracle.json", target)
    monkeypatch.setattr(producer, "FILES", files)
    monkeypatch.setattr(producer, "PINS", dict(profile.inputs))
    monkeypatch.setattr(producer, "LIVE_RUN_ROOT", m1)
    monkeypatch.setattr(producer, "LIVE_LOG_ROOT", hosts)
    monkeypatch.setattr(producer, "DEFAULT_ORACLE_COPY", reference)
    monkeypatch.setattr(producer, "LIVE_MARKER", tmp_path / "synthetic-marker")
    claim = {
        "log_dir": str(batch),
        "registration_uuid": profile.registration_uuid,
        "script_sha256": r.DRIVER_SHA256,
        "session_source_sha256": producer.SESSION_SOURCE_PIN,
        "run": 4,
        "record_sha256": profile.inputs["oracle_record"],
        "started_monotonic": 20,
    }
    for target in (producer.attempt_path(), batch / "registration.json"):
        producer.create_receipt(target, claim)
    summary = batch / "protocol/summary.json"
    doc = json.loads(summary.read_bytes())
    doc["evidence"] = (
        "HYSYS"  # Exercise the consumer of a successful audit, injected below.
    )
    registered = batch / "probe16_cs4_oracle.json"
    private = m1 / "run4" / registered.name
    scientific = m1 / "d1" / post.run_id
    retained = {name: producer.file_custody(scientific / name)[0] for name in m.OUTPUTS}
    doc.update(
        ownership={
            "dispatch_attempted": True,
            "ambiguous": False,
            "confirmed_owner": [123, 1],
        },
        scientific_files=retained,
        scientific_files_after_close=retained,
        retained_d1_files=retained,
        unreadable_d1_files={},
    )
    doc["inputs_after"].update(
        session_source_sha256=producer.SESSION_SOURCE_PIN,
        oracle_copies_bound={
            "registered_oracle_copy": producer.file_custody(registered)[0],
            "private_oracle_copy": producer.file_custody(private)[0],
        },
    )
    save(summary, doc)
    settled = dict(post.sha256)
    settled["summary.json"] = sha(summary)
    receipts = {str(scientific / name): retained[name] for name in m.OUTPUTS} | {
        str(batch / "protocol" / n): {"sha256": settled[n]}
        for n in ("summary.json", r.JOURNAL)
    }
    receipts.update(
        {
            str(path): producer.file_custody(path)[0]
            for path in (reference, registered, private)
        }
    )
    producer.create_receipt(
        batch / "verified_closeout.json",
        {
            "child_exit": 0,
            "summary_sha256": settled["summary.json"],
            "host_after": post.terminal_census,
            "evidence_files": receipts,
            "ownership": doc["ownership"],
        },
    )
    producer.create_receipt(
        batch / "preflight.json",
        {
            "census": post.terminal_census,
            "inputs": profile.inputs,
            "session_sha256": producer.SESSION_SOURCE_PIN,
            "source_copy": receipts[str(reference)],
        },
    )
    # These deliberate placeholders cannot satisfy the real frozen verifier.
    for name in (
        "stdout.txt",
        "stderr.txt",
        "closeout.json",
        "host_finish.json",
        "owner_exit.json",
        "owner_commit_SYNTHETIC",
        "publication_observation.json",
    ):
        (batch / name).write_bytes(b"TEST BOUNDARY")
    outcome = {
        "verified": True,
        "child_exit": 0,
        "purpose_met": True,
        "registration_uuid": profile.registration_uuid,
        "log_dir": str(batch),
    }
    return batch, post, plan, outcome


@pytest.mark.parametrize(
    "outcome",
    [
        "accepted",
        "false",
        "bool-exit",
        "mismatch",
        "protocol-stop",
        "swapped-uuid",
        "swapped-host",
        "preflight-failed",
        "missing-owner",
        "missing-commit",
        "signed-summary-changed",
        "source-changed",
    ],
)
def test_native_adapter_requires_released_audit_and_matching_input_manifest(
    tmp_path, monkeypatch, outcome
):
    from sketch2sim.optim import m2_driver as m
    from tools.hysys_probes import hysys_cs4_run4_d1 as producer

    batch, post, plan, verified = _stage_audit_boundary(tmp_path, monkeypatch)
    with pytest.raises(m.MissingSource):
        m.read_accepted_run4()
    called = []

    def prior_stage():
        called.append(True)
        return verified

    monkeypatch.setattr(producer, "check_owner_outcome", prior_stage)
    if outcome == "accepted":
        result = m.read_accepted_run4()
        assert called == [True]
        assert result.sha256 == post.sha256["base.hsc"]
        assert result.record["run_id"] == post.run_id
        assert result.profile.registration_uuid == post.profile.registration_uuid
        assert result.manifest["manifest_sha256"] == plan.manifest_sha256
        return
    if outcome == "false":
        verified["verified"] = False
    elif outcome in ("mismatch", "protocol-stop", "bool-exit"):
        verified["child_exit"] = {
            "mismatch": 11,
            "protocol-stop": 9,
            "bool-exit": False,
        }[outcome]
    elif outcome == "swapped-uuid":
        verified["registration_uuid"] = "4a15e2ca-f00d-4011-b6ff-024813570000"
    elif outcome == "swapped-host":
        verified["log_dir"] = str(tmp_path / "other")
    elif outcome == "preflight-failed":
        path = batch / "preflight.json"
        doc = json.loads(path.read_bytes())
        doc["census"]["may_start"] = False
        path.write_bytes(producer.canonical_bytes(doc))
    elif outcome in ("missing-owner", "missing-commit"):
        (
            batch
            / {
                "missing-owner": "owner_exit.json",
                "missing-commit": "owner_commit_SYNTHETIC",
            }[outcome]
        ).unlink()
    elif outcome == "signed-summary-changed":
        with (batch / "protocol/summary.json").open("ab") as f:
            f.write(b" ")
    elif outcome == "source-changed":
        monkeypatch.setattr(producer, "PINS", {**producer.PINS, "registry": "0" * 64})
    with pytest.raises(m.MissingSource):
        m.read_accepted_run4()


def test_first_e1_and_search_commands_take_the_versioned_base_through_d15(
    tmp_path, monkeypatch, capsys
):
    from sketch2sim.optim import m2_driver as m
    from sketch2sim.optim.run_folder import RunFolder
    from sketch2sim.optim.settings import freeze_settings, load_settings
    from sketch2sim.optim.variables import parse_variables
    from tests.optim import fake_hysys as fake
    from tests.optim import test_evaluator as plant
    from tests.optim.conftest import FIXED_NOW, fill_run
    from tests.optim.test_capex_evaluator_integration import (
        Reading,
        WithRead,
        standin_lookup,
    )
    from tools.hysys_probes import hysys_cs4_m2_first_e1 as first
    from tools.hysys_probes import hysys_cs4_m2_search as search

    # The public test port accepts only a project scratch tree and the real fake process table.
    monkeypatch.setattr(m, "PROJECT", tmp_path)
    scratch = tmp_path / "logs/codex_work/scratch/one"
    scratch.mkdir(parents=True)
    monkeypatch.setattr(fake.FakeHysys, "_band", lambda _self: 0.0)
    m1, hosts, post, plan = make_run4(scratch)
    world = fake.FakeHysys(quit_frees=False)
    world.record_reads = True

    lookup = standin_lookup(
        world,
        plan,
        optional_pressure=Reading(100.0, "kPa"),
        optional_top=Reading(118.0, "C"),
        native_regression=True,
    )

    def operation(name):
        if name == fake.COLUMN:
            return SimpleNamespace(ColumnFlowsheet=lookup("column_flowsheet", name))
        if name in fake.RECYCLES:
            return lookup("recycle", name)
        obj = lookup("operation", name)
        if name in plant.DIAMETERS:
            return WithRead(obj, HeatFlow=Reading(0.0, "kW"))
        return obj

    flowsheet = SimpleNamespace(
        Operations=SimpleNamespace(Item=operation),
        MaterialStreams=SimpleNamespace(Item=lambda name: lookup("stream", name)),
        EnergyStreams=SimpleNamespace(
            Item=lambda name: world.lookup("energy_stream", name)
        ),
    )
    monkeypatch.setattr(
        fake.Case, "Flowsheet", property(lambda _self: flowsheet), raising=False
    )
    physical = m.PhysicalInputs(
        m.BaseBinding(
            "standin-D15", post.run_id, post.sha256["base.hsc"], plan.manifest_sha256
        ),
        post.profile.d1_files,
        parse_variables(plant.cs4_json()),
        plant.SEARCH_SET,
        plant.REPORTING_SET,
        plant.AREAS,
        {key: 1.0 for key in plant.AREAS},
        plant.FLOWS,
        {"S1": "toluene", "S3": "hydrogen"},
        ("S16", "S17", "S19"),
    )
    study = scratch / "study.xlsx"
    _copy(post.profile.d1_files["workbook"], study)
    fill_run(study, run_name="m2_fixture")
    settings = load_settings(study, now=FIXED_NOW)
    assert settings.workbook_sha256 != post.profile.inputs["workbook"]

    def invocation(name, physical):
        folder = RunFolder(scratch / "m2_runs", "m2_fixture")
        folder.begin_invocation(
            inputs={},
            workbook_bytes=settings.workbook_bytes,
            workbook_sha256=settings.workbook_sha256,
            loader_version="stand-in",
            run_id=name,
        )
        freeze_settings(settings, folder)
        return m.StandinInvocation(m1, hosts, post, physical, folder, world)

    wrong = replace(physical, binding=replace(physical.binding, d1_run_id="unrelated"))
    failed = invocation("unbound", wrong)
    assert first.main([], standin=failed) != 0
    assert "D15 accepted-base identity" in capsys.readouterr().err
    assert world.solves() == []
    initial = invocation("first", physical)
    status = first.main([], standin=initial)
    output = capsys.readouterr()
    assert status == 0, output.err
    assert json.loads(output.out) == {
        "eval_id": 1,
        "evidence": "stand-in",
        "served": False,
        "status": "ok",
    }
    [ledger] = (initial.folder.path / "search").glob("*/evaluations.jsonl")
    ledger_bytes = ledger.read_bytes()
    paid = len(world.solves())
    assert paid > 0
    assert first.main([], standin=invocation("replay", physical)) == 0
    assert json.loads(capsys.readouterr().out)["served"] is True
    assert len(world.solves()) == paid and ledger.read_bytes() == ledger_bytes
    assert search.main([], standin=invocation("search", physical)) != 0
    assert "missing required objective inputs" in capsys.readouterr().err
    assert len(world.solves()) == paid


def test_changed_release_cannot_be_authenticated_by_changing_the_profile(
    tmp_path, monkeypatch
):
    from sketch2sim.optim import m2_driver as m
    from sketch2sim.optim import m2_run4_evidence as r
    from tools.hysys_probes import hysys_cs4_run4_d1 as producer

    m1, host, post, _ = make_run4(tmp_path)
    forged = {**post.profile.d1_sources, "D1_planner_source": "0" * 64}
    monkeypatch.setattr(producer, "D1_SOURCE_PINS", forged)
    with pytest.raises(m.MissingSource, match="released material differs"):
        r.verify_sources(replace(post.profile, d1_sources=forged))
    missing = tmp_path / "absent_driver.py"
    monkeypatch.setattr(r, "DRIVER", missing)
    with pytest.raises(m.MissingSource, match="producer is unavailable"):
        m.read_accepted_run4()
    changed = tmp_path / "different_driver.py"
    changed.write_text("# synthetic changed release")
    monkeypatch.setattr(r, "DRIVER", changed)
    with pytest.raises(m.MissingSource, match="unreviewed Run 4 producer"):
        m._admit(m1, host, post, "stand-in")


def test_run3_reader_retains_its_historical_reconstruction(tmp_path):
    from sketch2sim.optim import m2_driver as m
    from tests.optim.test_m2_driver import guarded_m2_imports

    with guarded_m2_imports():
        m1, host, post, plan = synthetic_run3(tmp_path)
        prior = m._admit(m1, host, post, "stand-in")
        assert prior.record["d1_version"] == m.d1.RUN3_D1_VERSION
        assert (
            m.reconstruct_d1_plan(prior, **post.profile.d1_files).inputs == plan.inputs
        )
