"""M2 input admission on independently recorded synthetic evidence, with no COM calls."""

import hashlib
import json
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path
from types import FunctionType, SimpleNamespace

import pytest

from .fake_hysys import no_real_hysys  # noqa: F401 - the autouse native guard


class StandinSourceHashes(dict):
    """Tag just the source identities of the in-memory test release."""


def loaded_d1_source_hashes():
    from sketch2sim.optim import specification, specification_exec

    return {
        "D1_planner_source": sha(Path(specification.__file__)),
        "D1_executor_source": sha(Path(specification_exec.__file__)),
    }


@contextmanager
def guarded_m2_imports():
    """Refuse real COM/process access and opening either oracle or its records."""
    import builtins
    import io
    import os
    import tempfile

    import win32com.client

    from .fake_hysys import guard_real_hysys

    forbidden = {
        ".env",
        "probe11_cs4_oracle.hsc",
        "probe16_cs4_oracle.hsc",
        "probe11_cs4_oracle.json",
        "probe16_cs4_oracle.json",
    }

    def guarded_open(real):
        def check(file, *args, **kwargs):
            if isinstance(file, (str, bytes, os.PathLike)):
                path = Path(os.fsdecode(file))
                synthetic_copy = (
                    path.name == "probe16_cs4_oracle.json"
                    and path.parent.parent.name in ("m1_cs4", "host")
                    and (
                        path.parent.name == "run3"
                        or path.parent.name.startswith("x2_run3_")
                    )
                    and any(
                        root in path.resolve().parents
                        for root in (
                            Path(__file__).resolve().parents[2]
                            / "logs/codex_work/scratch",
                            Path(tempfile.gettempdir()).resolve(),
                        )
                    )
                )
                if path.name.casefold() in forbidden and not synthetic_copy:
                    raise AssertionError("M2 test reached a protected original")
            return real(file, *args, **kwargs)

        return check

    def refuse(*args, **kwargs):
        raise AssertionError("M2 test reached native HYSYS")

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(win32com.client, "DispatchEx", refuse)
        patch.setattr(win32com.client, "Dispatch", refuse)
        patch.setattr(win32com.client, "GetActiveObject", refuse)
        patch.setattr(io, "open", guarded_open(io.open))
        patch.setattr(builtins, "open", guarded_open(builtins.open))
        with contextmanager(guard_real_hysys)():
            from sketch2sim.optim import m2_driver, m2_run3_evidence
            from sketch2sim.optim.hysys.com_facts import REGISTRY_PATH

            # Capture release expectations once, independently of fixture emission.
            # Native validation always retains the original producer and its globals.
            native = m2_run3_evidence.producer
            release = SimpleNamespace(**vars(native))
            release.D1_SOURCE_PINS = loaded_d1_source_hashes()
            registry_bytes = REGISTRY_PATH.read_bytes()
            release.PINS = {
                **native.PINS,
                "registry": hashlib.sha256(registry_bytes).hexdigest(),
            }
            registry_document = json.loads(registry_bytes)
            canonical = m2_driver.spec_manifest.canonical_json(
                {name: registry_document[name] for name in ("hysys", "members")}
            )
            release.REGISTRY_CANONICAL_SHA256 = hashlib.sha256(canonical).hexdigest()
            verify_native = m2_run3_evidence.verify_sources
            validate_native = m2_run3_evidence.validate_producer

            def is_standin(profile):
                return (
                    isinstance(profile.d1_sources, StandinSourceHashes)
                    and profile.source_manifest.name == "synthetic_spec_manifest.json"
                )

            def with_release(function):
                # The current pure verifier runs with its own dependency dictionary.
                # Concurrent callers of the native verifier keep its signed producer.
                return FunctionType(
                    function.__code__, {**function.__globals__, "producer": release}
                )

            def verify(profile):
                if not is_standin(profile):
                    return verify_native(profile)
                m2_run3_evidence.require(
                    profile.inputs["registry"] == release.PINS["registry"],
                    "the stand-in registry raw SHA-256 differs from the independent release",
                )
                return with_release(verify_native)(profile)

            def validate(base, plan, summary, *args):
                if summary["evidence"] == "stand-in" and is_standin(base.profile):
                    return with_release(validate_native)(base, plan, summary, *args)
                return validate_native(base, plan, summary, *args)

            patch.setattr(m2_run3_evidence, "verify_sources", verify)
            patch.setattr(m2_driver, "verify_sources", verify)
            patch.setattr(m2_driver, "validate_producer", validate)
            yield release


@pytest.fixture(autouse=True)
def no_m2_native_or_originals():
    with guarded_m2_imports() as release:
        yield release


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def standin_producer_measurements(plan, world):
    """Sample the fake process's initial solution independently of the M2 consumer."""
    from tests.optim import fake_hysys as fake
    from tests.optim.test_specification_exec import _record_from

    order = list(plan.d0.component_order)
    assert order == list(fake.COMPONENTS)
    streams = {}
    for name in sorted(plan.lookup_names["stream"]):
        flows = (
            world.vector(name, False) if name in fake.STREAMS else [0.0] * len(order)
        )
        streams[name] = {
            "T_C": world.temperature(name) if name in fake.STREAMS else 25.0,
            "F_kgmole_h": sum(flows),
            "P_kPa": 100.0,
            "flows_kgmole_h": dict(zip(order, flows, strict=True)),
        }
    beds, rows = {}, []
    from sketch2sim.optim import specification as sp

    for bed in plan.beds:
        # The D1 comparison uses the inlet/outlet, reactor band and the module prediction.
        inlet, outlet = streams[bed.inlet], streams[bed.outlet]
        if inlet["flows_kgmole_h"][plan.law.base_component] == 0:
            inlet["flows_kgmole_h"][plan.law.base_component] = 1.0
            inlet["F_kgmole_h"] = sum(inlet["flows_kgmole_h"].values())
        t = outlet["T_C"]
        c = (
            1
            - outlet["flows_kgmole_h"][plan.law.base_component]
            / inlet["flows_kgmole_h"][plan.law.base_component]
        )
        beds[bed.hysys_name] = dict(
            outlet=bed.outlet,
            outlet_T_C=t,
            L_m=world.lengths[bed.hysys_name],
            V_m3=bed.volume,
        )
        rows.append(
            dict(
                bed=bed.hysys_name,
                inlet=bed.inlet,
                outlet=bed.outlet,
                read_T_C=t,
                module_T_C=t,
                read_conversion=c,
                module_conversion=c,
                dT_K=0.0,
                d_conversion=0.0,
                Zbar=1.0,
                within=True,
            )
        )
    energy = (
        plan.lookup_names["energy_stream"] | plan.lookup_names["column_energy_stream"]
    )
    snapshot = dict(
        components=order,
        conversion=world.state.conversion,
        streams=streams,
        beds=beds,
        duties_kW={
            n: world.duty(n) if n in fake.ENERGY_STREAMS else 0.0
            for n in sorted(energy)
        },
        recycles={n: {"convergence": 1, "iterations": 3} for n in plan.recycles},
    )
    oracle_doc = _record_from(snapshot, plan.law, tolerance=1.0e-6)
    tight = oracle_doc["acceptance_tolerance"]["per_reading"]["tightened"]
    assert len(tight) == 208, (len(tight), sorted(energy), len(streams))
    # This generated band belongs only to the synthetic case, whose fake recycle has a seeded spread.
    for r in tight.values():
        r["max_abs_from_oracle"] = 0.01 * max(1.0, abs(r["oracle"]))
    fixed = [
        k
        for k in tight
        if k.startswith("stream/")
        and (k.split("/")[1] not in fake.STREAMS or k.endswith("/P_kPa"))
    ]
    assert len(fixed) >= 55
    for key in fixed[:55]:
        tight[key]["max_abs_from_oracle"] = 0.0
    oracle_doc["basis"]["R-101"].update(
        reaction=plan.law.reaction, reaction_set=plan.set_name
    )
    reactor = dict(
        passed=True,
        band=dict(sp.REACTOR_CHECK_BAND._asdict()),
        basis=plan.law.basis,
        beds=rows,
    )
    return snapshot, oracle_doc, reactor


def synthetic_run3(tmp_path):
    """A synthetic post-run custody snapshot independent of subsequent candidate edits."""
    from sketch2sim.optim import m2_driver as m
    from sketch2sim.optim import specification as sp
    from sketch2sim.optim.hysys.com_facts import REGISTRY_PATH
    from tests.optim import standin_completed_case as st
    from tests.optim.a_s2_helpers import (
        BENCH_WORKBOOK as TEMPLATE_PATH,  # P12b: bench input
    )
    from tests.optim.test_specification import BASIS, PRODUCT, REGISTRY

    m1 = tmp_path / "m1_cs4"
    host = tmp_path / "host"
    rid = "20300101T010203Z-123456"
    registration = "x2_run3_20300101T010203456"
    registration_uuid = "12345678-1234-4a67-8bcd-0123456789ab"
    d = m1 / "d1" / rid
    p = host / registration / "protocol"
    d.mkdir(parents=True)
    p.mkdir(parents=True)
    from tests.optim.fake_hysys import FakeHysys

    world = FakeHysys()
    stored = world._base()
    case_data = {
        k: stored[k] for k in ("x", "trays", "feed_stage", "lengths", "p_bottom")
    }
    save(d / "base.hsc", dict(case_data, format="cs4-synthetic-case-1"))
    completed = st.write_case(tmp_path)
    original = st.d0_record(completed)
    from tests.optim import test_evaluator as plant

    rest = st.filled_rest()
    x = stored["x"]
    for uid, key in (("H-101", "H101_Tout"), ("E-102", "E102_Tout")):
        rest["units"][uid]["specs"]["product_temperature"]["value"] = x[key]
    rest["streams"]["S3"]["molar_flow"]["value"] = (
        x["H2_to_tol_fresh"] * rest["streams"]["S1"]["molar_flow"]["value"]
    )
    tee = rest["units"]["TEE_FROM_V-102_OVERHEAD"]["splits"]
    tee[0]["fraction"], tee[1]["fraction"] = 1 - x["purge"], x["purge"]
    tower = rest["units"]["T-101"]
    tower["pressures"]["top"]["value"] = x["T101_P"]
    tower["specs"][1]["goal"] = x["T101_rec"]
    for i, bed in enumerate(rest["units"]["R-101"]["beds"], 1):
        bed["specs"]["volume"]["value"] = x[f"R101_V{i}"]
        bed["specs"]["diameter"]["value"] = plant.DIAMETERS[bed["hysys_name"]]
    source_manifest = tmp_path / "synthetic_spec_manifest.json"
    completion_file = tmp_path / "synthetic_completion.json"
    save(source_manifest, rest)
    save(completion_file, m.spec_manifest.load_json(st.BLOCK_FILE))
    manifest = m.spec_manifest.assemble(
        m.spec_manifest.load_json(source_manifest),
        m.spec_manifest.load_json(completion_file),
    )
    plan = sp.plan_d1(
        manifest,
        original,
        BASIS,
        product=PRODUCT,
        registry=REGISTRY,
        utilities=st.UTILITIES,
        case_file=completed,
        run3_acceptance=True,
    )
    digest = sha(d / "base.hsc")
    size = (d / "base.hsc").stat().st_size
    pins = {
        name: hashlib.sha256(name.encode()).hexdigest()
        for name in (
            "d0",
            "basis",
            "registry",
            "manifest",
            "completion",
            "case",
            "workbook",
            "register",
            "oracle11",
            "oracle16",
            "oracle_record",
        )
    }
    save(tmp_path / "d0_record.json", original)
    pins.update(
        case=sha(completed),
        d0=sha(tmp_path / "d0_record.json"),
        basis=sha(st.BASIS_FILE),
        registry=sha(REGISTRY_PATH),
        workbook=sha(TEMPLATE_PATH),
        manifest=sha(source_manifest),
        completion=sha(completion_file),
    )
    from sketch2sim.optim.register import load_register
    from tools.hysys_probes import hysys_cs4_run3_d1 as producer

    snapshot, oracle_doc, reactor = standin_producer_measurements(plan, world)
    oracle_bytes = json.dumps(oracle_doc).encode()
    pins["oracle_record"] = hashlib.sha256(oracle_bytes).hexdigest()
    register_path = st.BASIS_FILE.with_name("modelling_register.json")
    pins["register"] = sha(register_path)
    source_hashes = loaded_d1_source_hashes()
    registered_copy = host / registration / "probe16_cs4_oracle.json"
    internal_copy = m1 / "run3" / registered_copy.name
    internal_copy.parent.mkdir()
    registered_copy.write_bytes(oracle_bytes)
    internal_copy.write_bytes(registered_copy.read_bytes())
    oracle_ref = {"sha256": pins["oracle_record"], "path": str(internal_copy)}
    law_keys = (
        set(sp.ORACLE_LAW_MEMBERS)
        | set(sp.ORACLE_LAW_VECTORS)
        | {
            "reactants",
            "base_component",
            "basis_code",
            "phase",
            "basis",
            "basis_units",
            "rate_units",
        }
    )
    law = {k: plan.law.as_json()[k] for k in law_keys}
    observed = {
        "read_point": m.READ_POINT,
        "run_id": rid,
        "case_path": str(m1 / "run3" / "completed.hsc"),
        "d0_run_id": plan.d0.run_id,
        "manifest_sha256": plan.manifest_sha256,
        "completed_case_sha256": pins["case"],
        "reaction_set": plan.set_name,
        "reaction": plan.law.reaction,
        "active_reactions": [plan.law.reaction],
        "bed_sets": {bed.hysys_name: plan.set_name for bed in plan.beds},
        "law": law,
        "heat_of_reaction_value": 123.5,
    }
    hidden = dict(
        solver_idle=True,
        sentinels=0,
        unknown=[],
        columns={c.name: True for c in plan.gate_inputs.columns},
        degrees_of_freedom={c.name: 0 for c in plan.gate_inputs.columns},
        recycles={r.name: "Converged" for r in plan.gate_inputs.recycles},
        balance_rel_error=0.0,
        purity_spec_met=True,
        product_flow_kgmole_h=snapshot["streams"][plan.gate_inputs.product.stream][
            "flows_kgmole_h"
        ]["Benzene"],
        over_specified=False,
        com_error=None,
        timeout=False,
    )
    gate = {
        "status": "ok",
        "failure_label": None,
        "hidden": hidden,
        "slacks": None,
        "scaled_slacks": None,
        "slack_errors": None,
        "plausibility_flags": [],
    }
    d1_record = {
        "run_id": rid,
        "d0_run_id": plan.d0.run_id,
        "d1_version": sp.RUN3_D1_VERSION,
        "law": plan.law.as_json(),
        "inputs": sp._thaw(plan.inputs),
        "gate": {k: gate[k] for k in ("status", "failure_label", "hidden")},
        "observed_law": observed,
        "solves": [
            dict(
                kind="release",
                block="release",
                label="open loop",
                outcome="ok",
                polls=3,
                wait_s=1,
            )
        ],
        "outcome": {
            "status": "ok",
            "stopped_at": None,
            "stop_reason": None,
            "error": None,
        },
        "base_case": {
            "size": size,
            "path": str(d / "base.hsc"),
            "sha256": "taken by run 3's caller after its Close",
        },
        "oracle_record": oracle_ref,
        "reactor_check": reactor,
    }
    checks = {
        entry: [
            {
                "trigger": None,
                "status": "passed",
                "found": "synthetic test met its invariant",
            }
        ]
        for entry in m.REQUIRED_TERMS
    }
    checks["uncertain_physics:HDA:kinetics"] = [
        {
            "trigger": "basis_unknown",
            "status": "accepted",
            "found": "synthetic acceptance",
        }
    ]
    validator = {
        "validator": m.basis_check.VALIDATOR,
        "verdict": "pass",
        "checks": checks,
        "not_checked": [],
        "inputs": [
            {"path": str(tmp_path / key), "sha256": pins[key]}
            for key in m.VALIDATOR_INPUTS
        ],
    }
    census = dict(running=[], ended=[], unreadable=[], error=None, may_start=True)
    clear = {"failed": [], "missing": []}
    summary = {
        "run_id": rid,
        "oracle_working_copy": str(internal_copy),
        "registration_uuid": registration_uuid,
        "registered_oracle_copy": str(registered_copy),
        "watchdog_s": producer.LIVE_PROFILE.watchdog_s,
        "evidence": "stand-in",
        "requires_matching_child_exit": True,
        "inputs": pins,
        "d1_source_sha256": source_hashes,
        "d1_directory": str(d),
        "purpose_met": True,
        "exit_code": 0,
        "cleanup_errors": [],
        "deadline_events": [],
        "census_after": census,
        "base_after_close": {"sha256": digest, "size": size},
        "inputs_after": {
            "sha256": pins,
            "d1_source_sha256": source_hashes,
            "problems": {},
        },
        "d1_saved_base_size": size,
        "gate": gate,
        "acceptance": dict(clear, complete=True),
        "validator": dict(
            clear,
            basis_unknown_accepted=True,
            mixer_energy_streams=[],
            quench_consumers=["R-101 Quench Mixer"],
            rate_basis="reactor_volume",
            bed_void_fractions={k: 1.0 for k in observed["bed_sets"]},
            supplemental_findings=[],
            terms={
                entry: {
                    term: {"status": "passed", "detail": "synthetic"} for term in terms
                }
                for entry, terms in m.REQUIRED_TERMS.items()
            },
        ),
    }
    parsed_oracle = sp.oracle_match_inputs(oracle_doc)
    match = sp.match_report(
        snapshot,
        oracle=parsed_oracle.readings,
        tolerances=parsed_oracle.tolerances,
        record_exists=True,
        reactor=reactor,
        law=law,
        oracle_law=parsed_oracle.law,
    )
    match.update(
        oracle_record=oracle_ref["path"],
        oracle_record_read=oracle_ref,
        snapshot=snapshot,
        oracle_keys_unmapped=list(parsed_oracle.unmapped),
        oracle_readings_bad=list(parsed_oracle.bad),
    )
    objects = {
        b.hysys_name: {"writes": [], "reads": {"VoidFraction": 1.0}} for b in plan.beds
    }
    for i, bed in enumerate(plan.beds, 1):
        name = bed.hysys_name
        objects[name]["writes"] = [
            dict(
                member="TubeDiameterValue",
                value=bed.diameter,
                read_back=bed.diameter,
                ok=True,
                unit=None,
            ),
            dict(
                member="TubeLengthValue",
                value=world.lengths[name],
                read_back=world.lengths[name],
                ok=True,
                volume=x[f"R101_V{i}"],
                tubes=1,
            ),
        ]
    objects[plan.column] = {
        "reads": {"NumberOfTrays": world.trays},
        "writes": [
            dict(
                member="TopStagePressure",
                unit="kPa",
                value=x["T101_P"],
                read_back=x["T101_P"],
                ok=True,
            ),
            dict(
                member="Benzene Recovery.goal (read back)",
                value=x["T101_rec"],
                read_back=x["T101_rec"],
                ok=True,
            ),
        ],
    }
    tee_name = plan.d0.operation_of("TEE_FROM_V-102_OVERHEAD")[0]
    splits = [1 - x["purge"], x["purge"]]
    objects[tee_name] = {
        "reads": {},
        "writes": [
            dict(
                member="SplitsValue",
                value=splits,
                read_back=splits,
                products=[plan.d0.streams[v["to"]] for v in tee],
                ok=True,
            )
        ],
    }
    for recycle in plan.recycles:
        writes = [
            step
            for block in plan.blocks
            if block.name == "recycle_settings"
            for step in block.steps
            if isinstance(step, sp.Write) and step.target.name == recycle
        ]
        objects[recycle] = {
            "reads": {},
            "writes": [
                dict(member=s.member, value=s.value, read_back=s.value, ok=True)
                for s in writes
            ],
        }
    d1_record["objects"] = objects
    summary["validator"]["rate_basis"] = BASIS.reaction("HDA").kinetics.rate_basis
    baseline = m.basis_check.validate(
        BASIS,
        load_register(register_path),
        d0_record=original,
        void_fractions={"R-101": summary["validator"]["bed_void_fractions"]},
    ).as_json()
    for entry, items in baseline["checks"].items():
        if entry not in checks:
            checks[entry] = items
    validator["not_checked"] = [
        item
        for item in baseline["not_checked"]
        if item["entry"] not in m.REQUIRED_TERMS and item["entry"] != producer.KINETICS
    ]
    data = SimpleNamespace(
        plan=plan,
        oracle=parsed_oracle,
        oracle_identity=producer.oracle_set_identity(oracle_doc),
        oracle_copy=m.Path(oracle_ref["path"]),
        hashes=pins,
        d0=original,
    )
    summary["match"] = producer.checked_match(data, d1_record, match)
    profile = m.Run3Profile(
        dict(pins),
        StandinSourceHashes(source_hashes),
        registered_copy,
        oracle_bytes,
        dict(
            d0_record=tmp_path / "d0_record.json",
            completed=completed,
            design_basis=st.BASIS_FILE,
            registry=REGISTRY_PATH,
            workbook=TEMPLATE_PATH,
        ),
        register_path,
        sha(m.Path(producer.__file__)),
        source_manifest,
        completion_file,
        registration_uuid,
    )
    for name, value in zip(
        m.OUTPUTS[1:], (manifest, gate, d1_record, match, validator), strict=True
    ):
        save(d / name, value)
    save(p / "summary.json", summary)
    (p / "run3.jsonl").write_bytes(b'{"event":"exit","record":{"standin":true}}\n')
    expected = {name: sha(d / name) for name in m.OUTPUTS}
    expected.update({name: sha(p / name) for name in m.PROTOCOL})
    return (
        m1,
        host,
        m.Run3Custody(rid, registration, 0, dict(census), expected, profile),
        plan,
    )


def test_admission_and_real_source_separation(tmp_path):
    from sketch2sim.optim import m2_driver as m

    m1, host, post, plan = synthetic_run3(tmp_path)
    accepted = m._admit(m1, host, post, "stand-in")
    assert accepted.record["run_id"] == post.run_id
    assert accepted.manifest["manifest_sha256"] == plan.manifest_sha256
    with pytest.raises(m.MissingSource, match="terminal summary"):
        m._admit(m1, host, post, "HYSYS")
    assert not (tmp_path / "m2_work").exists()


@pytest.mark.parametrize(
    "artifact",
    [
        "base.hsc",
        "d1_record.json",
        "match_report.json",
        "validator_report.json",
        "spec_manifest.json",
        "gate_record.json",
        "summary.json",
        "run3.jsonl",
    ],
)
def test_substitute_each_artifact_after_host_pinned_it(tmp_path, artifact):
    from sketch2sim.optim import m2_driver as m

    m1, host, post, _ = synthetic_run3(tmp_path)
    path = (
        m1 / "d1" / post.run_id
        if artifact in m.OUTPUTS
        else host / post.registration / "protocol"
    ) / artifact
    path.write_bytes(path.read_bytes() + b" ")
    with pytest.raises(m.MissingSource):
        m._admit(m1, host, post, "stand-in")


@pytest.mark.parametrize(
    "changes",
    [
        {"observed_exit": 9},
        {"observed_exit": 11},
        {"observed_exit": None},
        {"observed_exit": False},
        {"registration": "../elsewhere"},
        {"run_id": "../other"},
        {"sha256": {}},
        {
            "terminal_census": {
                "running": [302],
                "unreadable": [],
                "may_start": True,
                "error": None,
            }
        },
    ],
)
def test_host_exit_and_custody_are_independent(tmp_path, changes):
    from sketch2sim.optim import m2_driver as m

    m1, host, post, _ = synthetic_run3(tmp_path)
    with pytest.raises(m.MissingSource):
        m._admit(m1, host, replace(post, **changes), "stand-in")


@pytest.mark.parametrize(
    "artifact,route,value",
    [
        ("summary.json", ["exit_code"], 9),
        ("summary.json", ["purpose_met"], False),
        ("summary.json", ["exit_code"], 11),
        ("summary.json", ["cleanup_errors"], ["quit"]),
        ("summary.json", ["base_after_close", "size"], 3),
        (
            "summary.json",
            ["match", "observed_law", "rows", "A", "source"],
            "planned law",
        ),
        ("summary.json", ["validator", "missing"], ["bed"]),
        ("summary.json", ["inputs_after", "problems"], {"case": "changed"}),
        ("d1_record.json", ["observed_law", "read_point"], "held"),
        ("d1_record.json", ["observed_law", "law", "A"], -32767),
        (
            "d1_record.json",
            ["observed_law", "bed_sets", "R-101 Bed 2"],
            "a different set",
        ),
        ("match_report.json", ["reaction_set", "A", "same"], False),
        ("validator_report.json", ["verdict"], "unknown"),
        ("summary.json", ["validator", "terms", "representation:R-101:two_beds"], {}),
        ("summary.json", ["validator", "bed_void_fractions", "R-101 Bed 2"], 0),
        ("validator_report.json", ["inputs"], []),
        ("match_report.json", ["readings", 0, "tolerance"], -1),
    ],
)
def test_semantic_conflict_refused_even_when_pinned(tmp_path, artifact, route, value):
    from sketch2sim.optim import m2_driver as m

    m1, host, post, _ = synthetic_run3(tmp_path)
    path = (
        m1 / "d1" / post.run_id
        if artifact in m.OUTPUTS
        else host / post.registration / "protocol"
    ) / artifact
    doc = json.loads(path.read_bytes())
    here = doc
    for key in route[:-1]:
        here = here[key]
    here[route[-1]] = value
    save(path, doc)
    new = replace(post, sha256={**post.sha256, artifact: sha(path)})
    with pytest.raises(m.MissingSource):
        m._admit(m1, host, new, "stand-in")


@pytest.mark.parametrize("source", ["D1_planner_source", "D1_executor_source"])
def test_standin_source_substitution_is_rejected_at_admission_and_reuse(
    tmp_path, source
):
    from sketch2sim.optim import m2_driver as m

    m1, host, post, _ = synthetic_run3(tmp_path)
    accepted = m._admit(m1, host, post, "stand-in")
    altered = StandinSourceHashes(post.profile.d1_sources)
    altered[source] = "f" * 64
    profile = replace(post.profile, d1_sources=altered)

    def falsify_sources(doc):
        doc["d1_source_sha256"] = doc["inputs_after"]["d1_source_sha256"] = altered

    post = change_outputs(m, m1, host, post, {"summary.json": falsify_sources})
    with pytest.raises(m.MissingSource, match=f"changed actual {source}"):
        m._admit(m1, host, replace(post, profile=profile), "stand-in")
    with pytest.raises(m.MissingSource, match=f"changed actual {source}"):
        m.reconstruct_d1_plan(replace(accepted, profile=profile), **profile.d1_files)


def test_synthetic_release_cannot_authorize_a_native_receipt(tmp_path):
    from sketch2sim.optim import m2_driver as m
    from sketch2sim.optim.m2_run3_evidence import producer, verify_sources

    m1, host, post, _ = synthetic_run3(tmp_path)
    assert dict(post.profile.d1_sources) == loaded_d1_source_hashes()
    assert producer.D1_SOURCE_PINS == {
        "D1_planner_source": "96b384eeccb1edfea6d4f052f9d5a0929b53e5e2b34120f487959236783d2e86",
        "D1_executor_source": "9cfa29242508741449a7beb7950f1b6da4d25740eef6e2ec94223023a0438d8e",
    }
    post = change_outputs(
        m, m1, host, post, {"summary.json": lambda doc: doc.update(evidence="HYSYS")}
    )
    with pytest.raises(m.MissingSource, match="Run 3's reviewed inputs"):
        m._admit(m1, host, post, "HYSYS")

    # A future legitimate checkout could equal the original D1 files. The
    # native-profile rejection here specifically tests a different checkout.
    if dict(post.profile.d1_sources) != producer.D1_SOURCE_PINS:
        native_manifest = producer.ROOT / producer.FILES["manifest"]
        with pytest.raises(m.MissingSource, match="unreviewed D1 source profile"):
            verify_sources(replace(post.profile, source_manifest=native_manifest))


def test_late_alarm_and_exclusive_copy(tmp_path):
    from sketch2sim.optim import m2_driver as m

    m1, host, post, _ = synthetic_run3(tmp_path)
    base = m._admit(m1, host, post, "stand-in")
    dest = tmp_path / "work" / "base.hsc"
    m._copy_base(base, dest)
    assert sha(dest) == base.sha256
    m._copy_base(base, dest)
    assert sha(dest) == base.sha256
    (host / post.registration / "protocol" / "watchdog.json").write_bytes(b"{}")
    with pytest.raises(m.MissingSource, match="emergency"):
        m._admit(m1, host, post, "stand-in")


def test_reconstruct_plan_through_original_inputs_without_oracle(tmp_path):
    from sketch2sim.optim import m2_driver as m
    from sketch2sim.optim.hysys.com_facts import REGISTRY_PATH
    from tests.optim import standin_completed_case as st
    from tests.optim.a_s2_helpers import (
        BENCH_WORKBOOK as TEMPLATE_PATH,  # P12b: bench input
    )

    m1, host, receipt, original = synthetic_run3(tmp_path)
    base = m._admit(m1, host, receipt, "stand-in")
    files = dict(
        d0_record=tmp_path / "d0_record.json",
        completed=tmp_path / "completed.hsc",
        design_basis=st.BASIS_FILE,
        registry=REGISTRY_PATH,
        workbook=TEMPLATE_PATH,
    )
    rebuilt = m.reconstruct_d1_plan(base, **files)
    assert (
        rebuilt.lookup_names == original.lookup_names
        and rebuilt.inputs == original.inputs
    )
    files["completed"].write_bytes(b"wrong case")
    with pytest.raises(m.MissingSource, match="changed original"):
        m.reconstruct_d1_plan(base, **files)


def test_source_change_after_admission_and_alias_refused(tmp_path, monkeypatch):
    from sketch2sim.optim import m2_driver as m

    m1, host, post, _ = synthetic_run3(tmp_path)
    base = m._admit(m1, host, post, "stand-in")
    # The Windows command sandbox denies creating hard links. Inject the exact stat observation.
    real_lstat = Path.lstat

    def observed(path):
        info = real_lstat(path)
        return (
            SimpleNamespace(st_mode=info.st_mode, st_nlink=2, st_file_attributes=0)
            if path == base.path
            else info
        )

    with monkeypatch.context() as patch:
        patch.setattr(Path, "lstat", observed)
        with pytest.raises(m.MissingSource, match="aliased"):
            m._admit(m1, host, post, "stand-in")
    base.path.write_bytes(b"changed after custody was checked")
    with pytest.raises(m.MissingSource, match="disposable"):
        m._copy_base(base, tmp_path / "fresh" / "base.hsc")


def change_outputs(m, m1, host, post, edits):
    pins = dict(post.sha256)
    for name, alter in edits.items():
        root = (
            (m1 / "d1" / post.run_id)
            if name in m.OUTPUTS
            else (host / post.registration / "protocol")
        )
        path = root / name
        doc = json.loads(path.read_bytes())
        alter(doc)
        save(path, doc)
        pins[name] = sha(path)
    return replace(post, sha256=pins)


@pytest.mark.parametrize(
    "case",
    [
        "profile",
        "sources",
        "oracle",
        "oracle-path",
        "208",
        "bed",
        "snapshot",
        "gate-name",
        "validator-stop",
        "validator-entry",
        "not-checked",
        "rate-basis",
        "observed-void",
    ],
)
def test_producer_checks_resist_self_consistent_report_edits(tmp_path, case):
    from sketch2sim.optim import m2_driver as m

    m1, host, post, _ = synthetic_run3(tmp_path)
    edits = {}
    if case == "profile":

        def forged(summary):
            summary["inputs"]["workbook"] = summary["inputs_after"]["sha256"][
                "workbook"
            ] = "f" * 64

        edits["summary.json"] = forged
    elif case == "sources":
        post = replace(post, profile=replace(post.profile, producer_sha256="c" * 64))
    elif case == "oracle":
        post = replace(post, profile=replace(post.profile, oracle_copy_bytes=b"{}"))
    elif case == "oracle-path":
        post = replace(
            post,
            profile=replace(post.profile, oracle_copy=tmp_path / "unregistered.json"),
        )
    elif case == "208":
        edits["match_report.json"] = lambda doc: doc["readings"].pop()
        edits["summary.json"] = lambda doc: doc["match"].update(reading_count=207)
    elif case == "bed":

        def forged(doc):
            doc["reactor_check"]["beds"][0]["module_T_C"] += 90

        edits.update({"d1_record.json": forged, "match_report.json": forged})
    elif case == "snapshot":
        edits["match_report.json"] = lambda doc: doc["snapshot"].update(
            conversion=0.1234
        )
    elif case == "gate-name":

        def forged(gate):
            gate["hidden"]["recycles"] = dict(wrong="Converged")

        edits = {
            "gate_record.json": forged,
            "d1_record.json": lambda doc: forged(doc["gate"]),
            "summary.json": lambda doc: forged(doc["gate"]),
        }
    elif case == "validator-stop":
        edits["validator_report.json"] = lambda doc: doc["checks"][
            "numerical_method:R-101:segments"
        ][0].update(status="stop", trigger="other", question="action")
    elif case == "validator-entry":
        edits["validator_report.json"] = lambda doc: doc["checks"].pop(
            "numerical_method:R-101:segments"
        )
    elif case == "not-checked":
        edits["validator_report.json"] = lambda doc: doc["not_checked"].append(
            dict(entry=None, what="bad", reason="bad")
        )
    elif case == "rate-basis":
        edits["summary.json"] = lambda doc: doc["validator"].update(
            rate_basis="void_volume"
        )
    else:
        edits["d1_record.json"] = lambda doc: doc["objects"]["R-101 Bed 1"][
            "reads"
        ].update(VoidFraction=0.9)
    changed = change_outputs(m, m1, host, post, edits)
    with pytest.raises(m.MissingSource):
        m._admit(m1, host, changed, "stand-in")


def test_interrupted_working_copy_never_becomes_final_and_a_retry_preserves_it(
    tmp_path,
):
    from sketch2sim.optim import m2_driver as m

    m1, host, post, _ = synthetic_run3(tmp_path)
    base = m._admit(m1, host, post, "stand-in")
    dest = tmp_path / "work" / "base.hsc"
    good = base.path.read_bytes()
    base.path.write_bytes(good[:15])
    with pytest.raises(m.MissingSource, match="disposable base"):
        m._copy_base(base, dest)
    [partial] = list(dest.parent.glob("*.partial"))
    assert not dest.exists() and partial.read_bytes() == good[:15]
    base.path.write_bytes(good)
    m._copy_base(base, dest)
    assert dest.read_bytes() == good and partial.read_bytes() == good[:15]


def test_workbook_parser_gets_original_checked_bytes(tmp_path, monkeypatch):
    from sketch2sim.optim import m2_driver as m
    from sketch2sim.optim.settings import loader

    m1, host, post, _ = synthetic_run3(tmp_path)
    base = m._admit(m1, host, post, "stand-in")
    inputs = dict(post.profile.d1_files)
    copy = tmp_path / "optim_settings.xlsx"
    copied = inputs["workbook"].read_bytes()
    copy.write_bytes(copied)
    inputs["workbook"] = copy
    real = loader.read_workbook

    def swap_then_parse(path, data=None):
        assert data == copied
        path.write_bytes(b"bad replacement between authentication and parse")
        return real(path, data=data)

    monkeypatch.setattr(loader, "read_workbook", swap_then_parse)
    assert (
        m.reconstruct_d1_plan(base, **inputs).manifest_sha256
        == base.manifest["manifest_sha256"]
    )
    with pytest.raises(m.MissingSource, match="changed"):
        m.reconstruct_d1_plan(base, **inputs)


def test_share_read_blocks_an_edit_during_every_path_consumer(tmp_path):
    from sketch2sim.optim.m2_invocation import stable_reader

    file = tmp_path / "working.hsc"
    file.write_bytes(b"accepted stand-in")
    with stable_reader(file) as stream, pytest.raises(PermissionError):
        assert stream.read() == b"accepted stand-in"
        file.write_bytes(b"substitution")
    assert file.read_bytes() == b"accepted stand-in"


@pytest.mark.parametrize("copy", ["registration", "d1", "preflight-as-registration"])
def test_run_specific_oracle_copy_chain(tmp_path, copy):
    from sketch2sim.optim import m2_driver as m

    m1, host, post, _ = synthetic_run3(tmp_path)
    registered = host / post.registration / "probe16_cs4_oracle.json"
    internal = m1 / "run3" / registered.name
    assert registered != internal and post.profile.oracle_copy == registered
    assert (
        registered.read_bytes()
        == internal.read_bytes()
        == post.profile.oracle_copy_bytes
    )
    assert m._admit(m1, host, post, "stand-in").profile == post.profile
    if copy == "preflight-as-registration":
        preflight = tmp_path / "review_copy.json"
        preflight.write_bytes(registered.read_bytes())
        post = replace(post, profile=replace(post.profile, oracle_copy=preflight))
    else:
        (registered if copy == "registration" else internal).write_bytes(b"sibling")
    with pytest.raises(m.MissingSource):
        m._admit(m1, host, post, "stand-in")


@pytest.mark.parametrize("role", ["source_manifest", "completion"])
def test_pinned_source_inputs_reassemble_the_emitted_manifest(tmp_path, role):
    from sketch2sim.optim import m2_driver as m

    m1, host, post, _ = synthetic_run3(tmp_path)
    path = getattr(post.profile, role)
    value = json.loads(path.read_bytes())
    if role == "source_manifest":
        value["units"]["H-101"]["specs"]["product_temperature"]["value"] += 1
    else:
        value["source"] = "a different producer completion"
    save(path, value)
    # Move the independent source digest along with the source, leaving a complete
    # self-consistent, independently pinned but incompatible output package.
    key = "manifest" if role == "source_manifest" else "completion"
    pins = dict(post.profile.inputs, **{key: sha(path)})
    summary_path = host / post.registration / "protocol/summary.json"
    summary = json.loads(summary_path.read_bytes())
    summary["inputs"] = summary["inputs_after"]["sha256"] = pins
    save(summary_path, summary)
    post = replace(
        post,
        profile=replace(post.profile, inputs=pins),
        sha256=dict(post.sha256, **{"summary.json": sha(summary_path)}),
    )
    with pytest.raises(m.MissingSource, match="manifest|completion"):
        m._admit(m1, host, post, "stand-in")


def test_actual_reviewed_run3_material_and_pure_bound_check():
    from sketch2sim.optim.m2_run3_evidence import producer

    # Frozen Run 3 materials, independently recorded in M1_RUN_PLAN §4.1.
    assert sha(Path(producer.__file__)) == (
        "67625107e4bbc066722e597495bcab525e2d237330828edff7e490c026ba669f"
    )
    assert producer.PINS["registry"] == (
        "4cc6350626734c76df1d7ac04eb15039fe8deea23ceec1b26a710fe9a8bb4479"
    )
    assert producer.REGISTRY_CANONICAL_SHA256 == (
        "1b6bccc135527d4b34da77691676d27ed4b7ab784bce690d1329d2c48424204b"
    )
    assert producer.RUN3_BOUNDS_SHA256 == (
        "cd4dce299f511363fb012836a6a468731ae15debf062d39444b606eaa439d190"
    )
    live = producer.LIVE_PROFILE
    live.check_live(2)
    assert (live.floor(2), live.margin_s, live.watchdog_s, live.emergency_s) == (
        5632,
        200,
        5832,
        250,
    )


def test_standin_registry_binding_uses_the_published_file(
    tmp_path, no_m2_native_or_originals
):
    from sketch2sim.optim import m2_driver as m

    m1, host, post, plan = synthetic_run3(tmp_path)
    release = no_m2_native_or_originals
    assert (
        sha(post.profile.d1_files["registry"])
        == post.profile.inputs["registry"]
        == release.PINS["registry"]
    )
    assert plan.inputs["registry_sha256"] == release.REGISTRY_CANONICAL_SHA256
    accepted = m._admit(m1, host, post, "stand-in")
    assert accepted.profile.registration_uuid == post.profile.registration_uuid

    # A different serialization has the same chemistry and canonical digest. Even
    # matching forged raw hashes in both receipts cannot change the release.
    other = tmp_path / "other" / "hysys_com_facts.json"
    other.parent.mkdir()
    other.write_bytes(post.profile.d1_files["registry"].read_bytes() + b"\n")
    altered = {**post.profile.inputs, "registry": sha(other)}
    files = {**post.profile.d1_files, "registry": other}
    profile = replace(post.profile, inputs=altered, d1_files=files)

    def alter_raw(doc):
        doc["inputs"] = doc["inputs_after"]["sha256"] = altered

    forged = change_outputs(m, m1, host, post, {"summary.json": alter_raw})
    with pytest.raises(m.MissingSource, match="stand-in registry raw SHA-256"):
        m._admit(m1, host, replace(forged, profile=profile), "stand-in")
    with pytest.raises(m.MissingSource, match="stand-in registry raw SHA-256"):
        m.reconstruct_d1_plan(
            replace(accepted, inputs=altered, profile=profile), **files
        )

    wrong_record = {
        **accepted.record,
        "inputs": {**accepted.record["inputs"], "registry_sha256": "f" * 64},
    }
    with pytest.raises(
        m.MissingSource, match="differs from the accepted D1 provenance"
    ):
        m.reconstruct_d1_plan(
            replace(accepted, record=wrong_record), **post.profile.d1_files
        )


@pytest.mark.parametrize("same_as_claim", [False, True])
def test_retired_disabled_source_is_refused_even_if_both_hash_claims_match(
    tmp_path, monkeypatch, same_as_claim
):
    from sketch2sim.optim import m2_driver as m
    from sketch2sim.optim import m2_run3_evidence as evidence

    _, _, post, _ = synthetic_run3(tmp_path)
    old = "e249de39c52f4b17dced8d2baed20061794df26026f0193bb1c112c79a6c7927"
    profile = replace(post.profile, producer_sha256=old)
    if same_as_claim:
        # Simulate actually finding the disabled file. The independent reviewed
        # pin must still reject it even though the supplied and observed hashes agree.
        monkeypatch.setattr(evidence, "signature", lambda stream: (old, 1))
    with pytest.raises(m.MissingSource, match="gate's reviewed source"):
        evidence.verify_sources(profile)


@pytest.mark.parametrize(
    "change",
    [
        "missing-host-uuid",
        "wrong-host-uuid",
        "wrong-version-uuid",
        "missing-registered-copy",
        "internal-as-registered",
        "inclusive-as-main",
        "disabled-profile",
        "changed-deadline",
        "canonical-registry",
        "changed-registry-pin",
    ],
)
def test_registered_run3_custody_and_per_block_bounds_remain_independent(
    tmp_path, monkeypatch, change, no_m2_native_or_originals
):
    from sketch2sim.optim import m2_driver as m

    m1, host, post, _ = synthetic_run3(tmp_path)
    producer = no_m2_native_or_originals
    if change == "missing-host-uuid":
        post = replace(post, profile=replace(post.profile, registration_uuid=None))
    elif change == "wrong-host-uuid":
        post = replace(
            post,
            profile=replace(
                post.profile, registration_uuid="fedcba98-1234-4a67-8bcd-0123456789ab"
            ),
        )
    elif change == "wrong-version-uuid":
        invalid = "12345678-1234-1a67-8bcd-0123456789ab"
        post = replace(post, profile=replace(post.profile, registration_uuid=invalid))
        post = change_outputs(
            m,
            m1,
            host,
            post,
            {"summary.json": lambda doc: doc.update(registration_uuid=invalid)},
        )
    elif change == "missing-registered-copy":
        post = change_outputs(
            m,
            m1,
            host,
            post,
            {"summary.json": lambda doc: doc.pop("registered_oracle_copy")},
        )
    elif change == "internal-as-registered":
        post = change_outputs(
            m,
            m1,
            host,
            post,
            {
                "summary.json": lambda doc: doc.update(
                    registered_oracle_copy=doc["oracle_working_copy"]
                )
            },
        )
    elif change == "inclusive-as-main":
        post = change_outputs(
            m, m1, host, post, {"summary.json": lambda doc: doc.update(watchdog_s=6082)}
        )
    elif change == "disabled-profile":
        monkeypatch.setattr(producer, "LIVE_PROFILE", None)
    elif change == "changed-deadline":
        live = producer.LIVE_PROFILE
        altered = replace(
            live, input_io_s=live.input_io_s + 1, evidence_s=live.evidence_s - 1
        )
        assert (
            altered.watchdog_s + altered.emergency_s
            == live.watchdog_s + live.emergency_s
        )
        monkeypatch.setattr(producer, "LIVE_PROFILE", altered)
    elif change == "canonical-registry":
        post = change_outputs(
            m,
            m1,
            host,
            post,
            {
                "d1_record.json": lambda doc: doc["inputs"].update(
                    registry_sha256="f" * 64
                )
            },
        )
    else:
        monkeypatch.setattr(producer, "REGISTRY_CANONICAL_SHA256", "f" * 64)
    with pytest.raises(
        m.MissingSource,
        match="registration|live profile|canonical registry|D1 provenance",
    ):
        m._admit(m1, host, post, "stand-in")


def make_m2_session(world, work_file, dispatch, events):
    from sketch2sim.optim.m2_driver import M2Session

    work_file.write_bytes(b"synthetic M2 working base")
    world.add_case(str(work_file))
    return M2Session(
        world.table,
        dispatch,
        base=SimpleNamespace(sha256=sha(work_file), size=work_file.stat().st_size),
        copy_path=work_file,
        visible_seconds=10,
        clock=world.clock,
        timer=world.clock.timer,
        sleep=world.clock.sleep,
        log=lambda event, record: events.append((event, record)),
    )


@pytest.mark.parametrize("elapsed", [299, 300, 301])
def test_m2_session_missing_handle_leaves_unverified_pid_untouched(tmp_path, elapsed):
    from sketch2sim.optim.hysys import Entry, SessionTimeout, StartRefused

    from .fake_hysys import FakeHysys

    world = FakeHysys()
    foreign = Entry(4, 123456)
    events = []

    def missing_handle(prog_id):
        assert prog_id == "HYSYS.Application"
        world.table.processes[7777] = foreign
        world.clock.advance(elapsed)
        return None

    session = make_m2_session(world, tmp_path / "base.hsc", missing_handle, events)
    expected = StartRefused if elapsed < session.start_timeout_s else SessionTimeout
    with pytest.raises(expected):
        session.start()

    session.quit()
    assert world.table.processes[7777] == foreign
    assert world.table.killed == []
    assert world.calls == []
    assert (session.app, session.own_pid, session.own_started) == (None, None, None)
    assert [r["pid"] for e, r in events if e == "start_failed"] == [None]
    assert [r["pid"] for e, r in events if e == "start_timeout"] == (
        [] if elapsed < session.start_timeout_s else [None]
    )


def test_m2_session_timely_handle_keeps_visibility_deadline_and_reopens_base(tmp_path):
    from .fake_hysys import TIMES_S, FakeHysys

    world = FakeHysys()
    work_file = tmp_path / "base.hsc"
    events = []

    def timely_handle(prog_id):
        world.clock.advance(299 - TIMES_S["start"])
        return world.dispatch(prog_id)

    session = make_m2_session(world, work_file, timely_handle, events)
    session.start()
    first_pid = session.own_pid
    assert first_pid == world.pid
    assert session.own_started == world.table.processes[first_pid].started
    session.open(work_file)

    session.restart()
    next_pid = session.own_pid
    assert next_pid == world.pid and next_pid != first_pid
    assert session.own_started == world.table.processes[next_pid].started
    assert session.restarts_without_solve == 1
    session.quit()

    assert [r["path"] for e, r in events if e == "open"] == [str(work_file)] * 2
    assert [c.pid for c in world.calls if c.member == "Visible"] == [
        first_pid,
        next_pid,
    ]
    assert sum(t.seconds == 10 for t in world.clock.timers) == 2
    assert [c.pid for c in world.calls if c.kind == "quit"] == [first_pid, next_pid]
    assert world.table.killed == []
