"""Offline W9 tests. All plant readings and case bytes here are stand-ins."""

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from functools import lru_cache
from pathlib import Path
from threading import RLock
from types import MethodType, SimpleNamespace
from uuid import NAMESPACE_URL, uuid5

import pytest

from sketch2sim.optim import scenario_evidence as w9
from sketch2sim.optim.evaluator import search_identity
from sketch2sim.optim.metrics_engine import EnginePlan, MetricsEngine
from sketch2sim.optim.settings import load_settings, settings_sha256
from sketch2sim.optim.spec_manifest import manifest_sha256

from .fake_hysys import no_real_hysys  # noqa: F401

REG = Path(__file__).parent / "fixtures" / "cs4_inputs" / "modelling_register.json"
OBJ = w9.OBJECTIVES
TEMP = "reactor_bed1_T_max"


def digest(data):
    return hashlib.sha256(data.encode()).hexdigest()


@pytest.fixture
def register():
    return json.loads(REG.read_text(encoding="utf-8"))


def nominal_manifest():
    return {
        "solve_order": ["feeds", "close:RCY-1", "close:RCY-2"],
        "streams": {
            "Separator liquid": {"hysys_name": "Separator Liquid"},
            "S17": {"hysys_name": "Flash Gas"},
            "S18": {"hysys_name": "Liquid Feed"},
        },
        "completion": {"property_package": {"fluid_package": "Basis-1", "to": "SRK"}},
        "units": {
            "T-101": {
                "hysys_name": "T-101",
                "stages": {"value": 25, "variable_id": "T101_N"},
                "feed_stage": {"value": 12},
            },
            "V-103": {
                "hysys_name": "V-103",
                "specs": {"VesselPressureDrop": {"value": 2110, "unit": "kPa"}},
            },
            "R-101": {
                "beds": [
                    {
                        "hysys_name": f"R-101 Bed {i}",
                        "specs": {"segments": {"value": 20}},
                    }
                    for i in (1, 2)
                ]
            },
        },
    }


def synthetic_variables():
    # The constraint is the project's complete registered 655 C bed-1 reading.
    # Only the search axes here are test coordinates.
    inputs = json.loads((REG.parent / "variables.json").read_bytes())
    limit = next(c for c in inputs["constraints"] if c["id"] == "reactor_bed1_T_max")
    axis = {
        "id": "feed",
        "equipment": "standin",
        "kind": "continuous",
        "unit": "-",
        "lower": 0,
        "upper": 100,
        "initial": 1,
        "provenance": "derived:stand-in only",
        "confidence": 1.0,
        "class": "guess",
        "justification": "stand-in coordinate",
        "opposed_by": [],
        "hysys_handle": {
            "object": "stream",
            "name": "standin",
            "member": "Temperature",
        },
    }
    return {"variables": [axis], "structural_tier": [], "constraints": [limit]}


def identity_record(manifest, settings, variables):
    identity = search_identity(manifest_sha256(manifest), variables, settings)
    return {"search_id": identity.search_id, **identity.as_dict()}


@lru_cache
def nominal_search_id():
    return identity_record(
        nominal_manifest(), example_settings(), synthetic_variables()
    )["search_id"]


def calibration_fixture(original, record, *, delta=0.2):
    # Each observed pair has physical difference delta K, divided by the real 10 K scale.
    # Use the actual F1 pair writer to create the measured-search fields held by the producer.
    from sketch2sim.optim.pareto_verification import _calibrate
    from sketch2sim.optim.variables import parse_variables

    differences = delta if isinstance(delta, list) else [delta] * 20
    assert len(differences) == 20
    sources, checks = {}, {}
    for idx, difference in enumerate(differences, 1):
        source = {
            k: original[k]
            for k in (
                "run_id",
                "base_case_id",
                "manifest_sha256",
                "settings_sha256",
                "evaluator_inputs_sha256",
            )
        }
        source.update(
            eval_id=idx,
            origin="base" if idx == 1 else "init",
            tolerances="search",
            x={"feed": idx},
            scale_factor=2,
            gate={"status": "ok", "slacks": {TEMP: 0.0}, "scaled_slacks": {TEMP: 0.0}},
            metrics=dict.fromkeys((*OBJ, "energy_GJ_t", "purity"), 0.5),
        )
        check = {
            **source,
            "eval_id": 20 + idx,
            "verifies": idx,
            "origin": "eps_pair",
            "tolerances": "reporting",
            "gate": {
                "status": "ok",
                "slacks": {TEMP: difference},
                "scaled_slacks": {TEMP: difference / 10},
            },
        }
        sources[idx], checks["eps_pair", idx] = source, check
    _, widths, pairs, ready = _calibrate(
        sources, checks, parse_variables(synthetic_variables()).outcome_constraints()
    )
    assert ready and widths["nearest_rank"] == {TEMP: sorted(differences)[18] / 10}
    record.update(epsilon_g=widths["nearest_rank"], epsilon_pairs=pairs)
    return list(sources.values()) + list(checks.values())


def nominal_native_read(row):
    """Add inert physical raw and closed gate data at synthetic nominal E1 creation."""
    if row.get("gate", {}).get("status") == "ok":
        if not row.get("raw"):
            row["raw"] = {"duties_kW": {"inert heater": 100.0}}
        row["gate"].setdefault(
            "hidden",
            {
                "solver_idle": True,
                "columns": {"T-101": True},
                "recycles": {"RCY-1": "Converged", "RCY-2": "Converged"},
            },
        )
    return row


def subjects(numbers):
    points, rows, pins = [], [], {}
    for i, (capex, opex, co2, tac) in enumerate(numbers, 1):
        metrics = dict(zip(OBJ, (capex, opex, co2)))
        p = {
            "eval_id": i,
            "base_case_id": "bc-test",
            "verified": True,
            "x": {"feed": i},
            "scale_factor": 2,
            "slacks_verified": {TEMP: 0.1},
            "at_limit": [TEMP],
            "metrics_verified": metrics,
            "derived": {"tac_MUSD_y": tac},
            "hsc": f"pareto/point_{i}.hsc",
        }
        row = {
            "eval_id": i + 20,
            "verifies": i,
            "origin": "verify",
            "tolerances": "reporting",
            "base_case_id": "bc-test",
            "run_id": "r-test",
            "x": p["x"],
            "scale_factor": 2,
            "gate": {
                "status": "ok",
                "slacks": p["slacks_verified"],
                "scaled_slacks": {TEMP: 0.1 / 10},
            },
            "metrics": metrics,
            "manifest_sha256": manifest_sha256(nominal_manifest()),
            "settings_sha256": example_settings()["sha256"],
            "evaluator_inputs_sha256": digest("E1"),
            "raw": {"duties_kW": {"d": 100 * i}},
        }
        points.append(p)
        rows.append(nominal_native_read(row))
        pins[i] = digest(f"case {i}")
    return points, rows, pins


def args(env, reg, folder, rec=(1,), tac=(1,), **extra):
    points, rows, pins = env
    return {
        "points": points,
        "recommended_ids": rec,
        "tac_minimal_ids": tac,
        "ideal": [0, 0, 0],
        "nadir": [10, 10, 10],
        "weights": [1, 1, 1],
        "register": reg,
        "search_id": nominal_search_id(),
        "case_hashes": pins,
        "evidence_dir": folder,
        "verify_rows": rows,
        **extra,
    }


def native(register):
    return next(
        v for v in w9.scenario_variants(register) if v["entry_id"].endswith(":segments")
    )


def example_settings(weight=1, payback=3, rate=0.1):
    data = {
        "run": {"run_name": {"value": "w9_standin"}, "weights": {"value": weight}},
        "sizing": {
            "tray_efficiency_distillation": {"value": 0.6, "unit": "-"},
            "tray_spacing_m": {"value": 0.5, "unit": "m"},
            "column_top_allowance_m": {"value": 1, "unit": "m"},
            "column_bottom_allowance_m": {"value": 2, "unit": "m"},
        },
        "economics": {
            "n_payback": {"value": payback},
            "interest_rate": {"value": rate},
        },
    }
    data["sha256"] = settings_sha256(data)
    return data


def bytes_of(data):
    return json.dumps(
        data, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode()


def hash_obj(data):
    return hashlib.sha256(bytes_of(data)).hexdigest()


def file_pin(name):
    return hashlib.sha256((Path(w9.__file__).parent / name).read_bytes()).hexdigest()


def observed_member(name, member, value, use):
    # Exercise the real read/record method on a plain Python object. No session
    # object, registry factory, evaluator or COM backend is constructed.
    from sketch2sim.optim.specification import Check, Target
    from sketch2sim.optim.specification_exec import _Run

    property_read = SimpleNamespace(Names=value) if member == "FeedStages" else value
    recorder = SimpleNamespace(
        resolve=lambda _: SimpleNamespace(**{member: property_read}),
        call=lambda _name, read: read(),
        reads={},
        objects={},
    )
    recorder.note = MethodType(_Run.note, recorder)
    problems = []
    _Run.check(
        recorder,
        Check(
            Target(
                "tray_section"
                if member in {"NumberOfTrays", "FeedStages"}
                else "operation",
                name,
            ),
            member,
            "names" if member == "FeedStages" else "get",
            use,
            value,
        ),
        problems,
    )
    assert not problems
    return recorder.objects[name]


def fixture_ancestry(root, variant, original, pin, ctrl, ob):
    """Synthetic independent native inventory for the legacy reader's unit fixtures."""
    from uuid import NAMESPACE_URL, uuid5

    uid = str(uuid5(NAMESPACE_URL, variant["key"] + pin))
    core = {
        "fork_case_sha256": digest("synthetic fork"),
        "ir_hashes": {k: digest(k) for k in ("unit_view", "topology")},
    }
    history = {
        "mode": "isolated_D0_D1_rebuild",
        "nominal_case_sha256": pin,
        "verified_candidate_x": original["x"],
        "observed_nominal_x": original["x"],
        "nominal_evaluator_inputs_sha256": original["evaluator_inputs_sha256"],
        "candidate_x": original["x"],
        "reopened_candidate_x": original["x"],
        "observed_nominal_copy_sha256": pin,
        "procedure": {
            "attempt_id": uid,
            "version": "w9-cs4-isolated-1",
            "variant_key": variant["key"],
            "workspace": str(root / uid),
            "ledger": "isolated_search",
            "candidate_open_path": "candidate_open.hsc",
        },
    }
    measured = {k: 1.0 for k in w9.ORACLE_LAW_MEMBERS}
    measured.update(
        {k: [0.0] for k in w9.ORACLE_LAW_VECTORS},
        reactants=["synthetic"],
        base_component="synthetic",
        basis_code=3,
        basis_units="kgmole/m3",
        rate_units="kgmole/m3-s",
        phase=0,
        basis="concentration",
    )
    law = {
        "law": measured,
        "active_reactions": ["synthetic"],
        "bed_sets": {
            b["hysys_name"]: "set"
            for b in ctrl["nominal_manifest"]["units"]["R-101"]["beds"]
        },
        "reaction_set": "set",
        "heat_of_reaction_value": 1,
    }
    for side, doc in (("nominal", ctrl), ("isolated", ob)):
        inp = dict(
            doc.get("nominal_d1_inputs" if side == "nominal" else "d1_inputs") or {}
        )
        inp.update(
            base_key_inputs=core,
            d0_record_sha256=digest(side + " D0"),
            completed_case_sha256=digest(side + " completed"),
            manifest_sha256=manifest_sha256(
                ctrl["nominal_manifest" if side == "nominal" else "effective_manifest"]
            ),
        )
        doc["nominal_d1_inputs" if side == "nominal" else "d1_inputs"] = inp
        history.update(
            {
                side + "_d1_inputs": inp,
                side + "_d0_record_sha256": inp["d0_record_sha256"],
                side + "_fork_inputs": {
                    "case": core["fork_case_sha256"],
                    **core["ir_hashes"],
                },
            }
        )
    opened = digest("candidate-specific synthetic checkpoint " + pin)
    closed = digest("synthetic closed base " + pin)
    report = ob.get("scenario_case_sha256")
    completed = ob["d1_inputs"]["completed_case_sha256"]
    trial = ob["row"]
    trial["run_id"] = uid
    ctrl.update(
        ledger_sha256=digest("synthetic ledger"),
        isolated_run_id=uid,
        attempt_id=uid,
        procedure_version="w9-cs4-isolated-1",
        authority_sha256=digest("test authority"),
        intent_sha256=digest("synthetic intent"),
        checkpoints={"open": opened, "closed_base": closed, "reporting": report},
        scenario_row_sha256=hash_obj(trial),
    )
    base = {"path": "scenario_base.hsc", "sha256": closed}
    history.update(
        nominal_observed_law=dict(
            law, read_point="delivered_verified_case_copy", verified_case_sha256=pin
        ),
        observed_law=dict(law, read_point="after_first_release_quiescence"),
        open_checkpoint_sha256=opened,
        opened_completed_sha256=completed,
        isolated_completed_sha256=completed,
        scenario_base_sha256=closed,
        reported_case_sha256=report,
        reporting_open=base,
        case_opens=[
            {"path": "nominal_verified_copy.hsc", "sha256": pin},
            {"path": "completed_copy.hsc", "sha256": completed},
            {"path": "candidate_open.hsc", "sha256": opened},
            base,
            base,
            {
                "path": f"isolated_search/verified/{trial['verifies']}.hsc",
                "sha256": report,
            },
        ],
        local_subject={
            "run_id": uid,
            "base_case_id": trial["base_case_id"],
            "eval_id": trial["verifies"],
            "x": trial["x"],
            "gate_status": "ok",
            "origin": "init",
        },
    )
    ob["origin"] = history
    ctrl["origin_sha256"] = hash_obj(history)


def manifest_bundle(folder, v, row, pin, kind, obs, metadata, *, search_id=None):
    if kind == "isolated_native" and "origin" not in obs:
        fixture_ancestry(folder, v, row, pin, metadata, obs)
    binding = {
        "search_id": nominal_search_id() if search_id is None else search_id,
        "register_sha256": v["register_sha256"],
        "variant_key": v["key"],
        "eval_id": row["verifies"],
        "verify_id": row["eval_id"],
        "run_id": row["run_id"],
        "base_case_id": row["base_case_id"],
        "case_sha256": pin,
        "verify_row_sha256": hash_obj(row),
        "manifest_sha256": row["manifest_sha256"],
        "settings_sha256": row["settings_sha256"],
        "evaluator_inputs_sha256": row["evaluator_inputs_sha256"],
    }
    return inventoried_fixture(folder, v, row, pin, kind, obs, metadata, binding)


_FIXTURE_LOCK = RLock()


def fixture_case_bytes(folder, pin, *candidates):
    for data in candidates:
        if isinstance(data, str):
            data = data.encode()
        if hashlib.sha256(data).hexdigest() == pin:
            return data
    root = next(
        (
            p
            for p in (Path(folder), *Path(folder).parents)
            if p.name.startswith("test_")
        ),
        Path(folder),
    )
    for path in root.rglob("*.hsc"):
        data = path.read_bytes()
        if hashlib.sha256(data).hexdigest() == pin:
            return data
    return b"deliberately unmatched case in negative unit fixture"


def fixture_physical(metadata, original, output, history, local):
    """Synthetic typed snapshots, distinct from the genuine guarded producer integration."""
    feeds = {
        "feeds": ["Column Feed"],
        "products": ["Distillate", "Bottoms"],
        "ports": {"FeedStreams": ["Column Feed"]},
    }

    def state(manifest, row):
        units = manifest["units"]
        col = units["T-101"]
        vessel = units["V-103"]
        beds = units["R-101"]["beds"]
        flashes = [
            manifest["streams"][k]["hysys_name"]
            for k in ("Separator liquid", "S17", "S18")
        ]

        def node(inputs, outputs):
            return {
                "feeds": inputs,
                "products": outputs,
                "ports": {"FeedStreams": inputs, "ProductStreams": outputs},
            }

        topology = {
            col["hysys_name"]: feeds,
            vessel["hysys_name"]: node(flashes[:1], flashes[1:]),
            "E-103": node([flashes[2]], ["Column Feed"]),
            "Cold-shot mixer": node(["Hot Bed 1", "Cold Shot"], ["Mixed feed"]),
            beds[0]["hysys_name"]: node(["Hot feed"], ["Hot Bed 1"]),
            beds[1]["hysys_name"]: node(["Mixed feed"], ["Bed 2 out"]),
        }
        drop = vessel["specs"]["VesselPressureDrop"]["value"]
        return {
            "x": row["x"],
            "units": {
                v["id"]: v["unit"]
                for v in (metadata.get("nominal_variables") or {}).get("variables", [])
            },
            "law": history["nominal_observed_law"],
            "gate": deepcopy(row["gate"]),
            "recycles": dict.fromkeys(
                ("RCY-1", "RCY-2"), {"ignored": False, "code": 1}
            ),
            "components": manifest.get("component_order")
            or ["Benzene", "Hydrogen", "Methane", "Toluene"],
            "property_package": manifest["completion"]["property_package"]["to"],
            "topology": topology,
            "column_feed": "Column Feed",
            "bed_segments": {
                b["hysys_name"]: b["specs"]["segments"]["value"] for b in beds
            },
            "column_stages": col["stages"]["value"],
            "feed_stages": [str(col["feed_stage"]["value"]) + "__Main Tower"],
            "drop_kPa": drop,
            "stream_pressures_kPa": dict(
                zip(flashes, [2390, 2390 - drop, 2390 - drop], strict=True)
            ),
            "scale_factor": row.get("scale_factor"),
            "raw": row.get("raw"),
            "eval_id": row.get("eval_id"),
        }

    effective = metadata["effective_manifest"]
    result = {
        "nominal": state(metadata["nominal_manifest"], original),
        "closed_base": state(effective, local),
        "paid_candidate": state(effective, local),
        "cost_e1_base": state(effective, local),
    }
    result.update(
        {
            stage: state(effective, output)
            for stage in ("paid_verify", "reporting", "cost_e1_verify")
        }
    )
    return result


def inventoried_fixture(folder, v, original, pin, kind, ob, metadata, binding):
    """Emit independent pre-run authority and actual synthetic files for parser unit tests."""
    from . import test_scenario_observation as host

    seed = hash_obj([binding, ob, metadata])
    uid = str(uuid5(NAMESPACE_URL, seed))
    # Stable construction lets simultaneous identical measurements be reused.
    parent = Path(folder) / "unit_inventory"
    root = parent / uid
    with _FIXTURE_LOCK:
        root.mkdir(parents=True, exist_ok=True)
        ctrl = dict(metadata)
        custodian = "stand-in reviewed inputs only"
        intent = {
            "subject": binding,
            "source_pins": {"verified_case": pin},
            "procedure_version": w9.W9_PROCEDURE_VERSION,
        }
        if "full_study_costing_binding" in ctrl:
            intent["source_pins"]["modelling_register"] = original["e2_breakdown"][
                "modelling_register_sha256"
            ]
        if kind == "isolated_native":
            intent.update(
                scientific_inputs_sha256=hash_obj(
                    {
                        "manifest": ctrl["nominal_manifest"],
                        "variables": ctrl["nominal_variables"],
                        "settings": ctrl["settings"],
                        "search": ctrl["nominal_search"],
                        "calibration": ctrl.get("nominal_calibration_rows"),
                        "calibration_c0": ctrl.get("calibration_c0"),
                        "uncertainty_basis": ctrl.get("uncertainty_basis"),
                    }
                ),
                physical_inputs_sha256=digest("synthetic physical input"),
                d1_timeouts={"read_s": 30.0},
            )
            intent["source_pins"]["completed"] = ob["d1_inputs"][
                "completed_case_sha256"
            ]
        auth = {
            "attempt_id": uid,
            "workspace": str(parent),
            "authority_ref": custodian,
            "intent_sha256": hash_obj(intent),
        }
        authfile = parent / (uid + ".json")
        authority = (
            host.pin(authfile) if authfile.exists() else host.put(authfile, auth)
        )

        def write(name, body):
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            if not path.exists() or path.read_bytes() != body:
                path.write_bytes(body)
            return hashlib.sha256(body).hexdigest()

        verified = fixture_case_bytes(folder, pin, "case " + str(original["verifies"]))
        ob = deepcopy(ob)
        if kind == "verified_tray_read":
            checkpoints = {"nominal": write("verified_copy.hsc", verified)}
        else:
            history = ob["origin"]
            history["procedure"].update(attempt_id=uid, workspace=str(root))
            history["local_subject"]["run_id"] = uid
            row = ob["row"]
            row["run_id"] = uid
            row.setdefault("eval_id", 1000 + original["verifies"])
            row.setdefault(
                "raw",
                deepcopy(original.get("raw") or {"duties_kW": {"unit heater": 2}}),
            )
            row.setdefault("n_solves", 1)
            row.setdefault("solve_s", 0.2)
            local = {
                **row,
                "origin": "base",
                "eval_id": row["verifies"],
                "tolerances": "search",
                "verifies": None,
                "gate": {**row["gate"], "status": "ok"},
            }
            target = f"isolated_search/verified/{row['verifies']}.hsc"
            files = {
                "open": "candidate_open.hsc",
                "closed_base": "scenario_base.hsc",
                "reporting": target,
            }
            write("nominal_verified_copy.hsc", verified)
            write("completed_copy.hsc", b"isolated completed")
            checkpoints = {
                "open": write(
                    files["open"],
                    ("candidate-specific synthetic checkpoint " + pin).encode(),
                ),
                "closed_base": write(
                    files["closed_base"], ("synthetic closed base " + pin).encode()
                ),
                "reporting": write(
                    target,
                    fixture_case_bytes(
                        folder,
                        ob.get("scenario_case_sha256"),
                        "stand-in scenario snapshot",
                        f"saved isolated stand-in {v['choice']} candidate 1",
                    ),
                ),
            }
            rows = [local, row]
            if not ob.get("physical_checks"):
                ob["physical_checks"] = fixture_physical(
                    ctrl, original, row, history, local
                )
                history["physical_checks"] = ob["physical_checks"]
            if v["choice"] == "RCY-2 first":
                ob.setdefault(
                    "joint_trace",
                    [
                        {
                            "event": "plateau",
                            "stage": b["block"],
                            "recycles": {
                                name: {
                                    "ignored": i < 2 and name == "RCY-1",
                                    "code": 2 if i < 2 and name == "RCY-1" else 1,
                                }
                                for name in ("RCY-1", "RCY-2")
                            },
                        }
                        for i, b in enumerate(ob.get("blocks", []))
                        if b.get("outcome") == "ok"
                    ],
                )
            ctrl["ledger_sha256"] = write(
                "isolated_search/" + w9.e1.LEDGER_NAME,
                b"".join(bytes_of(r) + b"\n" for r in rows),
            )
            blocks = ob.setdefault("blocks", [])
            logs = [{"event": "w9.block", "data": b} for b in blocks]
            for r, stage in ((local, "e1_candidate"), (row, "e1_verify")):
                logs.extend(
                    [
                        {
                            "event": "w9.e1.start",
                            "data": {"stage": stage, "origin": r["origin"]},
                        },
                        {
                            "event": "w9.e1.end",
                            "data": {
                                "stage": stage,
                                "eval_id": r["eval_id"],
                                "served": False,
                            },
                        },
                    ]
                )
            if row["gate"].get("status") == "failed" and not ob.get("startup_outcome"):
                stop = {
                    "stage": "e1_verify",
                    "disposition": "failed",
                    "reason": row["gate"]["failure_label"],
                    "exception_type": "_ProtocolStop",
                }
                logs.append({"event": "w9.stop", "data": stop})
                ob["procedural_stop"] = stop
                for field in (
                    "row",
                    "readback_case_sha256",
                    "scenario_case_sha256",
                    "objective_units",
                    "slack_units",
                ):
                    ob.pop(field, None)
                for field in (
                    "saved_scenario_case_sha256",
                    "scenario_row_sha256",
                    "scenario_subject_id",
                    "scenario_evaluator_inputs_sha256",
                ):
                    ctrl.pop(field, None)
                if (root / target).exists():
                    (root / target).unlink()
                files.pop("reporting")
                checkpoints.pop("reporting")
            ob["run_log_sha256"] = write(
                "observation.jsonl", b"".join(bytes_of(r) + b"\n" for r in logs)
            )
            charges = host.w._paid_work(logs, rows)
            charges.update(
                d1_blocks=len(blocks),
                d1_seconds=sum(b.get("seconds", 0.0) for b in blocks),
            )
            charges["observation_wall_s"] = charges["clock_observation_s"] = (
                charges["d1_seconds"] + charges["e1_solve_s"]
            )
            ob["accounting"] = {
                **charges,
                "candidate_served": True,
                "candidate_eval_id": local["eval_id"],
            }
            ctrl.update(
                isolated_run_id=uid,
                origin_sha256=hash_obj(history),
                scenario_row_sha256=hash_obj(row),
                checkpoint_files=files,
            )
        ob = {"kind": kind, "subject": binding, **ob}
        write("w9_observation.json", bytes_of(ob))
        ctrl.update(
            kind=kind,
            subject=binding,
            authority_ref=custodian,
            observation_sha256=hash_obj(ob),
            attempt_id=uid,
            intent_sha256=hash_obj(intent),
            authority_sha256=authority.sha256,
            evidence_version=2,
            checkpoints=checkpoints,
        )
        write("w9_controls.json", bytes_of(ctrl))
        write(
            "w9_attempt.json",
            bytes_of(
                {
                    "control": auth,
                    "intent": intent,
                    "authority_sha256": authority.sha256,
                    "evidence_version": 2,
                }
            ),
        )
        write(
            "w9_terminal.json",
            bytes_of(
                {
                    "controls": ctrl,
                    "observation": ob,
                    "attempt_id": uid,
                    "evidence_version": 2,
                }
            ),
        )
        names = [
            p.relative_to(root).as_posix()
            for p in root.rglob("*")
            if p.is_file() and p.name not in ("w9_controls.json", "w9_observation.json")
        ]
        return {
            "root": root,
            "controls_sha256": hash_obj(ctrl),
            "checkpoints": checkpoints,
            "inventory": {
                "authority_path": str(authority.path),
                "authority_sha256": authority.sha256,
                "intent_sha256": hash_obj(intent),
                "observation_sha256": hash_obj(ob),
                "files": {
                    name: hashlib.sha256((root / name).read_bytes()).hexdigest()
                    for name in names
                },
            },
        }


def source_document(handoff):
    return json.loads((handoff["root"] / "w9_controls.json").read_bytes())


def stage_bundle(folder, reg, row, pin, stages=25, **extra):
    v = next(a for a in w9.scenario_variants(reg) if a["route"] == "E2")
    ob = {
        "observed_case_sha256": pin,
        "access": "tray_section.NumberOfTrays.get",
        "column_id": "T-101",
        "tray_section": "Main Tower",
        "objects": {
            "T-101": observed_member(
                "T-101", "NumberOfTrays", stages, "tray_section.NumberOfTrays.get"
            )
        },
        **extra,
    }
    return manifest_bundle(
        folder,
        v,
        row,
        pin,
        "verified_tray_read",
        ob,
        {
            "producer": "sketch2sim.optim.specification_exec._Run.check",
            "producer_sha256": file_pin("specification_exec.py"),
            "column_hysys_name": "T-101",
            "nominal_manifest": nominal_manifest(),
        },
    )


def native_bundle(
    folder,
    env,
    v,
    idx,
    vals,
    status,
    *,
    settings=None,
    model="SRK",
    count=None,
    slacks=None,
    custom_controls=None,
    original_calibration=None,
    calibration_delta=0.2,
    measured_slack=None,
):
    r, pin = env[1][idx - 1], env[2][idx]
    settings = example_settings() if settings is None else settings
    count = int(v["choice"].split()[0]) if count is None else count
    names = ("R-101 Bed 1", "R-101 Bed 2")
    readings = {
        n: observed_member(n, "NumberOfSegments", count, "pfr.NumberOfSegments.get")
        for n in names
    }
    saved = {"bed_segments": dict.fromkeys(names, count), "package": model}
    effective = nominal_manifest()
    for bed in effective["units"]["R-101"]["beds"]:
        bed["specs"]["segments"]["value"] = count
    slack = -2 if status == "infeasible" else (0.1 if idx == 1 else 10)
    if measured_slack is not None:
        slack = measured_slack
    variables = synthetic_variables()
    original_record = identity_record(nominal_manifest(), settings, variables)
    effective_record = identity_record(effective, settings, variables)
    if original_calibration is None:
        calibration = calibration_fixture(r, original_record, delta=calibration_delta)
    else:
        initial = source_document(original_calibration)
        original_record = initial["nominal_search"]
        calibration = initial["nominal_calibration_rows"]
    gate = {
        "status": "ok",
        "slacks": {TEMP: slack},
        "scaled_slacks": {TEMP: slack / 10.0},
        "hidden": {
            "solver_idle": True,
            "columns": {"T-101": True},
            "recycles": {"RCY-1": "Converged", "RCY-2": "Converged"},
        },
    }
    if slacks is not None:
        gate.update(slacks=slacks, scaled_slacks=slacks)
    if status == "failed":
        gate = {"status": "failed", "failure_label": "timeout"}
    receipt = {
        "origin": "verify",
        "run_id": "isolated stand-in run",
        "base_case_id": "isolated base",
        "verifies": idx,
        "manifest_sha256": manifest_sha256(effective),
        "evaluator_inputs_sha256": digest("isolated stand-in inputs"),
        "x": r["x"],
        "tolerances": "reporting",
        "settings_sha256": settings["sha256"],
        "gate": gate,
        "scale_factor": 2,
        "metrics": dict(zip(OBJ, vals)),
        "derived": {w9.TAC: vals[3]} if len(vals) > 3 else {},
    }
    ob = {
        "row": receipt,
        "scenario_case_sha256": digest("stand-in scenario snapshot"),
        "readback_case_sha256": digest("stand-in scenario snapshot"),
        "run_log_sha256": digest("stand-in external log"),
        "objective_units": w9.UNITS,
        "slack_units": {TEMP: "K"},
        "access": "pfr.NumberOfSegments.get",
        "objects": readings,
        "effective_process_sha256": hash_obj(saved),
    }
    ctrl = {
        "common_process": saved,
        "nominal_manifest": nominal_manifest(),
        "effective_manifest": effective,
        "isolated_run_id": "isolated stand-in run",
        "isolated_search_id": effective_record["search_id"],
        "isolated_base_id": "isolated base",
        "saved_scenario_case_sha256": digest("stand-in scenario snapshot"),
        "scenario_row_sha256": hash_obj(receipt),
        "scenario_subject_id": idx,
        "scenario_evaluator_inputs_sha256": digest("isolated stand-in inputs"),
        "reader": "sketch2sim.optim.specification_exec._Run.check",
        "reader_sha256": file_pin("specification_exec.py"),
        "producer": "sketch2sim.optim.evaluator.Evaluator",
        "producer_sha256": file_pin("evaluator.py"),
        "settings": settings,
        "variables": variables,
        "nominal_variables": deepcopy(variables),
        "nominal_search": original_record,
        "scenario_search": effective_record,
        "nominal_calibration_rows": calibration,
        "epsilon_g": original_record["epsilon_g"],
        "epsilon_g_source": "synthetic calibration",
        "uncertainty_basis": {"source": "synthetic only"},
    }
    ctrl.update(custom_controls or {})
    return manifest_bundle(folder, v, r, pin, "isolated_native", ob, ctrl)


def store_native(
    folder,
    register,
    env,
    variant,
    idx,
    vals,
    status="feasible",
    attempt=1,
    *,
    handoff=None,
    **native_inputs,
):
    if handoff is None:
        handoff = native_bundle(
            folder, env, variant, idx, vals, status, **native_inputs
        )
    return w9.record_assessment(
        evidence_dir=folder,
        register=register,
        variant_key=variant["key"],
        point=env[0][idx - 1],
        verify_row=env[1][idx - 1],
        case_sha256=env[2][idx],
        attempt=attempt,
        outcome=status,
        values=dict(zip(w9.UNITS, vals)),
        source={"route": "HYSYS", "model_version": "stand-in"},
        reason=status,
        search_id=nominal_search_id(),
        trusted_sources=handoff,
    )


def variant_result(report, variant):
    return next(v for v in report["variants"] if v["key"] == variant["key"])


def recorded_pressure_case(pressures):
    from sketch2sim.optim.specification import Target, Write
    from sketch2sim.optim.specification_exec import _Run, _snapshot

    drop = SimpleNamespace(value=None)
    drop.SetValue = lambda value, unit: (
        setattr(drop, "value", value) if unit == "kPa" else None
    )
    drop.GetValue = lambda unit: drop.value if unit == "kPa" else None
    recorder = SimpleNamespace(
        call=lambda use, read, **kw: read(),
        resolve=lambda _: SimpleNamespace(VesselPressureDrop=drop),
        objects={},
    )
    recorder.note = MethodType(_Run.note, recorder)
    _Run.write(
        recorder,
        Write(
            Target("operation", "V-103"),
            "VesselPressureDrop",
            "set_value",
            2090,
            "vessel.VesselPressureDrop.SetValue.call",
            "vessel.VesselPressureDrop.GetValue.call@under_hold",
            "kPa",
        ),
    )
    recorder.plan = SimpleNamespace(
        d0=SimpleNamespace(component_order=("Toluene",)),
        column="T-101",
        lookup_names={"column_energy_stream": []},
        law=SimpleNamespace(base_component="Toluene"),
        beds=(),
        reactor_feeds=(),
        reactor_outlets=(),
        recycles=(),
    )
    recorder.flowsheet = lambda: SimpleNamespace(
        MaterialStreams=SimpleNamespace(Names=list(pressures)),
        EnergyStreams=SimpleNamespace(Names=[]),
    )
    recorder.column_flowsheet = lambda _: SimpleNamespace()

    def stream(name):
        return SimpleNamespace(
            ComponentMolarFlowValue=(1,),
            Temperature=SimpleNamespace(GetValue=lambda _: 100),
            Pressure=SimpleNamespace(
                GetValue=lambda unit: pressures[name] if unit == "kPa" else None
            ),
            MolarFlow=SimpleNamespace(GetValue=lambda _: 3600),
        )

    recorder.stream = stream
    snapshot, _ = _snapshot(recorder)
    return recorder.objects, snapshot


def recorded_package(components):
    from sketch2sim.optim.completion_exec import read_case

    empty = SimpleNamespace(Names=[])
    fluid = SimpleNamespace(
        PropertyPackageName="Peng-Robinson",
        Components=SimpleNamespace(Names=components),
    )
    case = SimpleNamespace(
        Flowsheet=SimpleNamespace(
            MaterialStreams=empty, EnergyStreams=empty, Operations=empty
        ),
        BasisManager=SimpleNamespace(
            FluidPackages=SimpleNamespace(Item=lambda _: fluid)
        ),
    )
    return read_case(SimpleNamespace(case=case)).data()


def recorded_closures():
    from sketch2sim.optim.specification import Check, RecycleTest, Target, Write
    from sketch2sim.optim.specification_exec import _block_entry, _Run

    loops = {
        uid: SimpleNamespace(IsIgnored=True, RecycleConvergence=2)
        for uid in ("RCY-1", "RCY-2")
    }
    recorder = SimpleNamespace(
        call=lambda use, read, **kw: read(),
        resolve=lambda target: loops[target.name],
        operation=lambda name: loops[name],
        reads={},
        objects={},
        solves=[],
        block="start",
        block_seconds=10,
        clock=lambda: 0,
        sleep=lambda _: None,
        poll_s=0.1,
        session=SimpleNamespace(kill_wait_s=1, release=lambda: None),
        status_snapshot=lambda **kw: (
            False,
            False,
            True,
            tuple(loop.RecycleConvergence for loop in loops.values()),
        ),
    )
    recorder.note = MethodType(_Run.note, recorder)
    recorder._timed = MethodType(_Run._timed, recorder)
    problems = []
    for uid in loops:
        for member, value in (("IsIgnored", True), ("RecycleConvergence", 2)):
            _Run.check(
                recorder,
                Check(
                    Target("operation", uid),
                    member,
                    "get",
                    f"recycle.{member}.get",
                    value,
                ),
                problems,
            )
    assert not problems
    blocks = []
    for uid in ("RCY-2", "RCY-1"):
        recorder.block = f"close:{uid}"
        _Run.write(
            recorder,
            Write(
                Target("operation", uid),
                "IsIgnored",
                "put",
                False,
                "recycle.IsIgnored.put",
                "recycle.IsIgnored.get",
            ),
        )
        loops[uid].RecycleConvergence = 1
        _Run.release(recorder, f"close {uid}")
        blocks.append(_block_entry(recorder, 0, "ok"))
        recorder.block = f"column:{uid}"
        _Run.recycle_test(recorder, RecycleTest(uid))
        blocks.append(_block_entry(recorder, 0, "ok"))
    return recorder.objects, blocks, recorder.solves


def registered_bundle(folder, reg, env, variant, *, alteration=None):
    # Reuse the independently controlled E1 envelope. Generate the additional
    # physical reads with the relevant real reader and plain Python objects.
    seed = native_bundle(folder, env, native(reg), 1, (2, 4, 6, 8), "feasible")
    ctrl = source_document(seed)
    ob = json.loads((seed["root"] / "w9_observation.json").read_bytes())
    for doc in (ctrl, ob):
        for field in ("kind", "subject", "observation_sha256"):
            doc.pop(field, None)
    ob.pop("access")
    ob.pop("objects")
    ob.pop("origin")
    ob.pop("physical_checks", None)
    ctrl.pop("nominal_d1_inputs")
    ob.pop("d1_inputs")
    row = ob["row"]
    row["gate"]["hidden"] = {
        "solver_idle": True,
        "columns": {"T-101": True},
        "recycles": {"RCY-1": "Converged", "RCY-2": "Converged"},
    }
    effective, choice, module = (
        nominal_manifest(),
        variant["choice"],
        "specification_exec",
    )
    if choice == "3.0 bar":
        effective["units"]["V-103"]["specs"]["VesselPressureDrop"]["value"] = 2090
        overrides = {"vessel_drop_kPa": 2090, "flash_pressure_kPa": 300}
        ob["objects"], ob["snapshot"] = recorded_pressure_case(
            {"Separator Liquid": 2390, "Flash Gas": 300, "Liquid Feed": 300}
        )
        reader = "_snapshot"
    elif choice == "Peng-Robinson":
        from sketch2sim.optim.design_basis import parse_design_basis
        from sketch2sim.optim.spec_manifest import canonical_json as manifest_json

        design = json.loads((REG.parent / "design_basis.json").read_bytes())
        alternate = deepcopy(design)
        alternate["property_package"]["name"] = choice
        alternate["property_package"]["provenance"] = (
            "derived:registered scenario stand-in"
        )

        def basis_pin(basis):
            return hashlib.sha256(
                manifest_json(parse_design_basis(basis).model_dump(mode="json"))
            ).hexdigest()

        ctrl.update(nominal_design_basis=design, effective_design_basis=alternate)
        ctrl["nominal_d1_inputs"] = {
            "manifest_sha256": manifest_sha256(nominal_manifest()),
            "design_basis_sha256": basis_pin(design),
        }
        effective["completion"]["property_package"]["to"] = choice
        ob["d1_inputs"] = {
            "manifest_sha256": manifest_sha256(effective),
            "design_basis_sha256": basis_pin(alternate),
        }
        components = list(design["components"]["required"])
        ob["case_reading"] = recorded_package(components)
        overrides = {"package": choice, "components": components}
        module, reader = "completion_exec", "read_case"
    elif choice.endswith(" stages"):
        count, feed = {
            "42 stages": (42, 20),
            "27 stages": (27, 13),
            "29 stages": (29, 14),
        }[choice]
        column = effective["units"]["T-101"]
        column["stages"]["value"], column["feed_stage"]["value"] = count, feed
        column_read = observed_member(
            "T-101", "NumberOfTrays", count, "tray_section.NumberOfTrays.get"
        )
        feed_read = observed_member(
            "T-101",
            "FeedStages",
            (f"{feed}__Main Tower",),
            "tray_section.FeedStages.Names.get",
        )
        column_read["reads"].update(feed_read["reads"])
        ob["objects"] = {"T-101": column_read}
        row["e2_breakdown"] = {
            "sizes": {"T-101": {"height_m": {42: 38.0, 27: 25.5, 29: 27.5}[count]}}
        }
        overrides = {"column_stages": count, "feed_stage": feed}
        reader = "_Run.check"
    else:
        assert choice == "RCY-2 first"
        effective["solve_order"][-2:] = ["close:RCY-2", "close:RCY-1"]
        ob["objects"], ob["blocks"], ob["solves"] = recorded_closures()
        overrides = {"closure_order": ["RCY-2", "RCY-1"]}
        reader = "_Run.recycle_test"
    ctrl["reader"] = f"sketch2sim.optim.{module}.{reader}"
    ctrl["reader_sha256"] = file_pin(f"{module}.py")
    ctrl["effective_manifest"] = effective
    ctrl["scenario_search"] = identity_record(
        effective, ctrl["settings"], ctrl["variables"]
    )
    ctrl["isolated_search_id"] = ctrl["scenario_search"]["search_id"]
    ctrl["common_process"] = {"package": "SRK", **overrides}
    scenario_pin = digest(f"saved isolated stand-in {choice} candidate 1")
    ctrl["saved_scenario_case_sha256"] = scenario_pin
    ob.update(scenario_case_sha256=scenario_pin, readback_case_sha256=scenario_pin)
    ob["effective_process_sha256"] = hash_obj(ctrl["common_process"])
    if alteration:
        alteration(ctrl, ob)
    row["manifest_sha256"] = manifest_sha256(ctrl["effective_manifest"])
    ctrl["scenario_row_sha256"] = hash_obj(row)
    return manifest_bundle(
        folder, variant, env[1][0], env[2][1], "isolated_native", ob, ctrl
    )


@pytest.mark.parametrize(
    "choice",
    ["3.0 bar", "Peng-Robinson", "42 stages", "27 stages", "29 stages", "RCY-2 first"],
)
def test_registered_native_case_uses_actual_reads_and_subject(
    register, tmp_path, choice
):
    env = subjects([(2, 4, 6, 8), (3, 5, 7, 9)])
    # The structural variable belongs to the base. E1 accepts continuous x only.
    for point in env[0]:
        point["x"].pop("T101_N", None)
    variant = next(v for v in w9.scenario_variants(register) if v["choice"] == choice)
    packet = registered_bundle(tmp_path, register, env, variant)

    def disposition(i, handoff, attempt=1):
        path = store_native(
            tmp_path,
            register,
            env,
            variant,
            i,
            (999, 999, 999, 999),
            handoff=handoff,
            attempt=attempt,
        )
        return json.loads(path.read_bytes())["assessment"]

    good = disposition(1, packet)
    assert good["outcome"] == "feasible", good["reason"]
    assert good["values"] == dict(zip(w9.UNITS, (2, 4, 6, 8)))
    assert good["at_limit"] == [TEMP]
    wrong = disposition(2, packet)
    assert (
        wrong["outcome"] == "unassessed"
        and "different variant, verified subject" in wrong["reason"]
    )

    def wrong_read(ctrl, ob):
        if choice == "3.0 bar":
            ob["snapshot"]["streams"]["Flash Gas"]["P_kPa"] = 280
        elif choice == "Peng-Robinson":
            ob["case_reading"]["property_package"] = "SRK"
        elif choice.endswith(" stages"):
            ob["objects"]["T-101"]["reads"]["FeedStages"] = ["12__Main Tower"]
        else:
            ob["blocks"] = [*ob["blocks"][2:], *ob["blocks"][:2]]

    changed = disposition(
        1, registered_bundle(tmp_path, register, env, variant, alteration=wrong_read), 2
    )
    assert (
        changed["outcome"] == "unassessed" and changed["source"]["provided_artifacts"]
    )

    def open_case(ctrl, ob):
        ob["row"]["gate"]["hidden"]["recycles"]["RCY-1"] = "Ignored"

    open_loop = disposition(
        1, registered_bundle(tmp_path, register, env, variant, alteration=open_case), 3
    )
    assert (
        open_loop["outcome"] == "unassessed"
        and "closed recycles" in open_loop["reason"]
    )


def test_wrong_setting_or_missing_native_producer_stays_unassessed(register, tmp_path):
    env = subjects([(2, 4, 6, 8)])
    env[0][0]["x"].pop("T101_N", None)
    variants = {v["choice"]: v for v in w9.scenario_variants(register)}

    def wrong_case(choice, alter, attempt):
        variant = variants[choice]
        handoff = registered_bundle(tmp_path, register, env, variant, alteration=alter)
        p = store_native(
            tmp_path,
            register,
            env,
            variant,
            1,
            (2, 4, 6, 8),
            attempt=attempt,
            handoff=handoff,
        )
        return json.loads(p.read_bytes())["assessment"]

    wrong = wrong_case("3.0 bar", lambda c, o: o.pop("snapshot"), 1)
    assert wrong["outcome"] == "unassessed"
    wrong = wrong_case(
        "Peng-Robinson", lambda c, o: o["case_reading"]["components"].pop(), 1
    )
    assert wrong["outcome"] == "unassessed" and "components" in wrong["reason"]
    wrong = wrong_case(
        "27 stages",
        lambda c, o: o["row"]["e2_breakdown"]["sizes"]["T-101"].update(height_m=38),
        1,
    )
    assert wrong["outcome"] == "unassessed" and "E2 column size" in wrong["reason"]
    wrong = wrong_case("RCY-2 first", lambda c, o: o["solves"].reverse(), 1)
    assert wrong["outcome"] == "unassessed" and "quiescence" in wrong["reason"]
    wrong = wrong_case(
        "27 stages",
        lambda c, o: c["effective_manifest"]["units"]["V-103"]["specs"][
            "VesselPressureDrop"
        ].update(value=2090),
        2,
    )
    assert (
        wrong["outcome"] == "unassessed" and "beyond the registered" in wrong["reason"]
    )
    packet = registered_bundle(tmp_path, register, env, variants["RCY-2 first"])
    for choice, missing in (
        ("both together", "different variant"),
        ("free temperature", "candidate temperature"),
        ("pressure-dependent temperature", "pressure-temperature mapping"),
        ("W12/luyben_2002", "single-reactor geometry"),
    ):
        v = variants[choice]
        attempted = store_native(
            tmp_path, register, env, v, 1, (0, 0, 0, 0), handoff=packet
        )
        d = json.loads(attempted.read_bytes())["assessment"]
        assert (
            d["outcome"] == "unassessed"
            and missing in d["reason"]
            and d["source"]["provided_artifacts"]
        )


def test_sequential_startup_failure_is_observed_before_any_saved_output(
    register, tmp_path
):
    env = subjects([(2, 4, 6, 8), (3, 5, 7, 9)])
    for point in env[0]:
        point["x"].pop("T101_N", None)
    v = next(v for v in w9.scenario_variants(register) if v["choice"] == "RCY-2 first")

    def failed(ctrl, ob):
        reason = "RCY-2 reads RecycleConvergence 3, not 1 (Converged)"
        ob["blocks"] = ob["blocks"][:2]
        ob["blocks"][-1]["outcome"] = f"stopped: {reason}"
        ob["solves"] = ob["solves"][:1]
        ob["objects"]["RCY-1"]["writes"] = []
        ob["objects"]["RCY-1"]["reads"].pop("column:RCY-1.RecycleConvergence")
        ob["objects"]["RCY-2"]["reads"]["column:RCY-2.RecycleConvergence"] = 3
        ob["startup_outcome"] = {
            "status": "failed",
            "stopped_at": "column:RCY-2",
            "stop_reason": reason,
            "error": None,
        }
        ob["row"]["gate"] = {"status": "failed", "failure_label": "recycle_unconverged"}
        for field in ("scenario_case_sha256", "readback_case_sha256"):
            ob.pop(field)
        ctrl.pop("saved_scenario_case_sha256")
        ob["input_case_sha256"] = ctrl["isolated_input_case_sha256"] = env[2][1]

    def read(fn, attempt):
        packet = registered_bundle(tmp_path, register, env, v, alteration=fn)
        path = store_native(
            tmp_path, register, env, v, 1, (1, 2, 3, 4), handoff=packet, attempt=attempt
        )
        return json.loads(path.read_bytes())["assessment"]

    result = read(failed, 1)
    assert (
        result["outcome"] == "unassessed"
    )  # Old claimed failed row and absent reporting save conflict.
    assert all(x is None for x in result["values"].values())

    def substituted(ctrl, ob):
        failed(ctrl, ob)
        ctrl["isolated_input_case_sha256"] = ob["input_case_sha256"] = env[2][2]

    assert read(substituted, 2)["outcome"] == "unassessed"

    def asserted(ctrl, ob):
        failed(ctrl, ob)
        ob["objects"]["RCY-2"]["reads"]["column:RCY-2.RecycleConvergence"] = 1

    assert read(asserted, 3)["outcome"] == "unassessed"


def test_register_is_frozen_and_compound_choices_stay_named(register):
    vals = w9.scenario_variants(register)
    assert len(vals) == 15
    assert len({(v["entry_id"], v["record_index"]) for v in vals}) == 9
    assert sum(v["route"] == "E2" for v in vals) == 1
    assert {v["choice"] for v in vals if v["entry_id"].endswith(":segments")} == {
        "40 segments per bed",
        "80 segments per bed",
    }
    assert (
        len(
            [
                v
                for v in vals
                if v["entry_id"].endswith("reactor_type")
                and v["choice"].startswith("W12/")
            ]
        )
        == 3
    )
    changed = deepcopy(register)
    changed["entries"][6]["alternatives"][0]["statement"] = "Unverified new rule"
    after = w9.scenario_variants(changed)
    assert not next(v for v in after if v["route"] == "E2")["recognized"]
    assert {v["key"] for v in vals}.isdisjoint(v["key"] for v in after)


def test_empty_and_tied_neighbours(register, tmp_path):
    e = w9.scenario_report(
        **args(([], [], {}), register, tmp_path, rec=(), tac=(), ideal=None, nadir=None)
    )
    assert e["status"] == "no_verified_candidate" and not e["cohort"]
    env = subjects([(1, 1, 1, 2), (2, 1, 1, 4), (1, 2, 1, 4), (8, 8, 9, 12)])
    q = w9.scenario_report(**args(env, register, tmp_path))
    assert [r["eval_id"] for r in q["cohort"]] == [1, 2, 3]
    assert q["cohort"][0]["roles"] == ["recommended", "tac_minimal"]
    assert q["cohort"][1]["nearest_to"] == q["cohort"][2]["nearest_to"]
    assert not list(tmp_path.iterdir())
    flat = subjects([(2, 2, 2, 2)] * 3)
    q = w9.scenario_report(
        **args(flat, register, tmp_path, ideal=[2] * 3, nadir=[2] * 3)
    )
    assert {r["eval_id"] for r in q["cohort"]} == {1, 2, 3}
    q = w9.scenario_report(
        **args(
            env,
            register,
            tmp_path,
            rec=(),
            tac=(1,),
            asf_alternatives={"multiplication": {"ids": [2]}, "division": {"ids": [4]}},
        )
    )
    assert any("possible_recommended_division" in r["roles"] for r in q["cohort"])
    assert not q["frame"]["recommended"]


def test_concurrent_attempts_reuse_and_tampering(register, tmp_path):
    v = native(register)
    env = subjects([(2, 1, 1, 3)])

    def write(_):
        return store_native(tmp_path, register, env, v, 1, (1, 1, 3, 4))

    with ThreadPoolExecutor(max_workers=4) as pool:
        paths = list(pool.map(write, range(8)))
    assert len(set(paths)) == 1 and list(paths[0].parent.iterdir()) == [paths[0]]
    with pytest.raises(ValueError, match="immutable"):
        store_native(tmp_path, register, env, v, 1, (3, 1, 3, 4))
    p2 = store_native(tmp_path, register, env, v, 1, (3, 1, 3, 4), attempt=2)
    assert p2 != paths[0]
    view = variant_result(w9.scenario_report(**args(env, register, tmp_path)), v)
    assert (
        view["coverage"]["unassessed"] == 1 and len(view["cells"][0]["attempts"]) == 2
    )
    data = json.loads(p2.read_bytes())
    data["assessment"]["values"][OBJ[0]] = 70
    p2.write_text(json.dumps(data), encoding="utf-8")
    corrupted = variant_result(w9.scenario_report(**args(env, register, tmp_path)), v)
    assert "content hash" in corrupted["cells"][0]["reason"]
    assert corrupted["coverage"]["unassessed"] == 1


def test_rerender_only_uses_identical_physical_evidence(
    register, tmp_path, monkeypatch
):
    original = subjects([(1, 3, 1, 2), (2, 3, 1, 4), (8, 1, 2, 5), (9, 1, 2, 7)])
    v = native(register)
    store_native(tmp_path, register, original, v, 1, (1, 3, 1, 2))
    store_native(tmp_path, register, original, v, 2, (2, 3, 1, 4))
    files = set(tmp_path.rglob("*.json"))
    monkeypatch.setattr(
        w9, "MetricsEngine", lambda **_: pytest.fail("report invoked E2")
    )
    q = w9.scenario_report(**args(original, register, tmp_path))
    assert variant_result(q, v)["coverage"]["feasible"] == 2
    original[0][0]["notes"] = "new weight-only presentation"
    again = w9.scenario_report(
        **args(original, register, tmp_path, rec=(3,), tac=(1,), weights=[3, 7, 1])
    )
    cell = variant_result(again, v)
    assert cell["coverage"]["feasible"] == 2 and cell["coverage"]["unassessed"] == 2
    assert cell["choices"]["recommended"]["status"] == "unresolved"
    assert files == set(tmp_path.rglob("*.json"))
    altered = deepcopy(original)
    altered[1][0]["raw"]["duties_kW"]["d"] += 1
    g = variant_result(w9.scenario_report(**args(altered, register, tmp_path)), v)
    assert g["coverage"]["feasible"] == 1
    g = variant_result(
        w9.scenario_report(
            **args(
                original, register, tmp_path, case_hashes={1: digest("another file")}
            )
        ),
        v,
    )
    assert g["coverage"]["feasible"] == 0
    assert json.loads(json.dumps(again))["cohort"][0]["case_sha256"] == original[2][1]


@pytest.mark.parametrize(
    ("statuses", "numbers", "expected"),
    [
        (
            ["feasible", "feasible"],
            [(4, 2, 2, 5), (1, 1, 1, 2)],
            "objective_driven_change",
        ),
        (
            ["infeasible", "feasible"],
            [(1, 2, 2, 5), (2, 2, 2, 2)],
            "feasibility_driven_change",
        ),
        (["feasible", "feasible"], [(2, 2, 2, 5), (2, 2, 2, 5)], "tied"),
        (
            ["infeasible", "infeasible"],
            [(1, 1, 1, 1), (2, 2, 2, 2)],
            "no_feasible_choice",
        ),
        (["failed", "feasible"], [(1, 1, 1, 1), (2, 2, 2, 2)], "unresolved"),
    ],
)
def test_recommendation_and_tac_dispositions(
    register, tmp_path, statuses, numbers, expected
):
    env = subjects([(1, 1, 1, 1), (3, 3, 3, 3)])
    v = native(register)
    for i, (status, vals) in enumerate(zip(statuses, numbers), 1):
        store_native(tmp_path, register, env, v, i, vals, status)
    report = w9.scenario_report(**args(env, register, tmp_path))
    res = variant_result(report, v)
    for k in ("recommended", "tac"):
        assert res["choices"][k]["status"] == expected
        assert res["choices"][k]["retained_ids"] == [1]
    prior = list(tmp_path.rglob("attempt_*.json"))
    assert len(prior) == 2 and all(f.name == "attempt_1.json" for f in prior)
    feasible = [x[0] for x, s in zip(numbers, statuses) if s == "feasible"]
    assert res["bands"][OBJ[0]]["min"] == (min(feasible) if feasible else None)
    assert res["bands"][OBJ[0]]["selected"] == 2
    assert res["cells"][0]["at_limit"] == ([TEMP] if statuses[0] == "feasible" else [])


def test_metric_coverage_and_previously_constant_axis(register, tmp_path):
    env = subjects([(1, 2, 3, 4), (3, 2, 3, 5)])
    v = native(register)
    store_native(tmp_path, register, env, v, 1, (2, 2, 5, None))
    store_native(tmp_path, register, env, v, 2, (3, 2, 2, 8))
    q = variant_result(
        w9.scenario_report(
            **args(env, register, tmp_path, ideal=[1, 2, 3], nadir=[3, 2, 3])
        ),
        v,
    )
    assert "formerly constant" in q["choices"]["recommended"]["reason"]
    assert "missing" in q["choices"]["tac"]["reason"]
    assert q["bands"][w9.TAC]["assessed_feasible_with_metric"] == 1
    assert q["gaps"][0]["differences"][OBJ[2]]["change_over_nominal_spread"] is None
    assert q["coverage"]["missing_metric"] == 1


def test_paired_evidence_is_separate_from_nominal_epsilon(register, tmp_path):
    env = subjects([(1, 1, 1, 1), (3, 3, 3, 3)])
    v = native(register)
    store_native(tmp_path, register, env, v, 1, (5, 5, 5, 5))
    store_native(tmp_path, register, env, v, 2, (1, 1, 1, 1))
    base = args(env, register, tmp_path, epsilon={OBJ[0]: 0.01})
    default = variant_result(w9.scenario_report(**base), v)
    assert (
        default["choices"]["tac"]["uncertainty"] == "paired uncertainty unestablished"
    )
    intervals = {
        "pair": [1, 2],
        "nominal": [-3, -1],
        "alternative": [3, 5],
        "common_terms": ["shared factor"],
        "design_specific_terms": ["individual errors"],
        "source_sha256": digest("synthetic bound"),
    }
    base["paired_uncertainty"] = {v["key"]: {"tac": intervals}}
    q = variant_result(w9.scenario_report(**base), v)
    assert (
        "independently inventoried economic study" in q["choices"]["tac"]["uncertainty"]
    )
    assert q["choices"]["tac"]["materiality"] == "official materiality unestablished"
    intervals["alternative"] = [-1, 6]
    q = variant_result(w9.scenario_report(**base), v)
    assert "do not resolve" in q["choices"]["tac"]["uncertainty"]


def original_tray_inputs(folder, settings, plan, variables=None):
    """Obtain the origin digest from the real E1 constructor with no simulator endpoint."""
    from sketch2sim.optim import evaluator
    from sketch2sim.optim.variables import parse_variables

    from .test_evaluator import (
        AREAS,
        FLOWS,
        INPUTS,
        REPORTING_SET,
        SEARCH_SET,
        cs4_json,
    )

    variables = variables or parse_variables(cs4_json())
    ids = {v.id for v in variables.variables}
    raw = list(MetricsEngine(settings=settings, plan=plan).read_plan())
    physical = {
        "search_settings": SEARCH_SET,
        "reporting_settings": REPORTING_SET,
        "bed_areas_m2": {k: v for k, v in AREAS.items() if k in ids},
        "reference_flows_kgmole_h": {k: v for k, v in FLOWS.items() if k in ids},
        "bed_void_fractions": None,
        "raw_reads": raw,
        "utilities": {s.key: s.utility for s in plan.energy_streams},
    }
    witness = w9.tray_evaluator_inputs(
        **physical, gate_inputs=INPUTS, ladder_version=None
    )
    folder.mkdir(parents=True, exist_ok=True)
    with evaluator.Evaluator(
        session=None,
        lookup=None,
        base_case_path=folder / "unopened.hsc",
        search_folder=folder,
        variables=variables,
        inputs=INPUTS,
        settings=settings,
        run_id="r-test",
        base_case_id="bc-test",
        manifest_sha256=manifest_sha256(nominal_manifest()),
        metrics_engine=MetricsEngine(settings=settings, plan=plan),
        **physical,
    ) as producing:
        return producing.inputs_sha256, witness


def test_genuine_tray_recost_runs_existing_e2_once_per_basis(
    register, tmp_path, cs4_workbook
):
    settings = load_settings(cs4_workbook).data
    settings["sha256"] = settings_sha256(settings)
    plan = EnginePlan(
        product="Benzene",
        components=("Benzene",),
        molecular_weights={"Benzene": 78.11},
        energy_streams=(),
        feeds=(),
        credited_streams=(),
        units=("T-101",),
        columns={"T-101": (25, True)},
    )
    raw = {
        "product": {"benzene_mass_flow_kg_h": 2234.0, "x_benzene": 0.995},
        "utilities": {},
    }
    engine = MetricsEngine(settings=settings, plan=plan)
    nominal = engine(results=raw, settings=settings, utilities={})
    points, rows, pins = subjects([(1, 1, 1, 1)])
    p, r = points[0], rows[0]
    r.update(
        metrics=nominal["metrics"],
        e2_breakdown=nominal["e2_breakdown"],
        raw=raw,
        settings_sha256=settings["sha256"],
    )
    p["metrics_verified"] = nominal["metrics"].copy()
    r["evaluator_inputs_sha256"], witness = original_tray_inputs(
        tmp_path / "nominal-inputs", settings, plan
    )
    source = stage_bundle(tmp_path, register, r, pins[1])
    kw = dict(
        evidence_dir=tmp_path,
        register=register,
        point=p,
        verify_row=r,
        case_sha256=pins[1],
        settings=settings,
        plan=plan,
        stage_readback=source,
        evaluator_inputs=witness,
        search_id=nominal_search_id(),
    )
    output = w9.assess_tray_efficiency(**kw)
    obs = json.loads(output.read_bytes())["assessment"]
    assert obs["outcome"] == "feasible", obs["reason"]
    assert obs["source"]["real_trays"] == 36
    assert obs["values"]["capex_MUSD"] is None
    assert obs["values"][w9.TAC] is None
    assert obs["verify_row"]["raw"] == raw
    # A published legacy receipt may reproduce the same numbers while lacking
    # the constructor proof. Preserve its bytes and report the missing origin.
    legacy = deepcopy(obs)
    legacy["source"].pop("evaluator_inputs")
    old_root = tmp_path / "legacy-only"
    old_path = w9._save_attempt(w9._directory(old_root, legacy["identity"]), legacy)
    original_bytes = old_path.read_bytes()
    old_cell = w9._cell(
        obs["variant"], p, r, pins[1], old_root, nominal_search_id(), {}
    )
    assert (
        old_cell["outcome"] == "unassessed"
        and "constructor inputs" in old_cell["reason"]
    )
    assert all(value is None for value in old_cell["values"].values())
    assert old_cell["attempts"][0]["sha256"] == w9.sha256_file(old_path)
    assert old_path.read_bytes() == original_bytes
    assert obs["source"]["e2_result"]["metrics"][OBJ[2]] == nominal["metrics"][OBJ[2]]
    assert (
        obs["source"]["e2_result"]["e2_breakdown"]["sizes"]["T-101"]["height_m"]
        < nominal["e2_breakdown"]["sizes"]["T-101"]["height_m"]
    )
    assert settings["sizing"]["tray_efficiency_distillation"]["value"] == 0.6
    assert w9.assess_tray_efficiency(**kw) == output
    # Independent tray geometry uses the fixture's actual sourced spacing and allowances.
    sizing = settings["sizing"]
    expected = (
        36 * sizing["tray_spacing_m"]["value"]
        + sizing["column_top_allowance_m"]["value"]
        + sizing["column_bottom_allowance_m"]["value"]
    )
    assert obs["source"]["e2_result"]["e2_breakdown"]["sizes"]["T-101"][
        "height_m"
    ] == pytest.approx(expected)
    imported = dict(
        evidence_dir=tmp_path,
        register=register,
        variant_key=obs["variant"]["key"],
        point=p,
        verify_row=r,
        case_sha256=pins[1],
        attempt=8,
        outcome="feasible",
        values=obs["values"],
        source=obs["source"],
        search_id=nominal_search_id(),
        trusted_sources=source,
    )
    correct = json.loads(w9.record_assessment(**imported).read_bytes())["assessment"]
    assert correct["outcome"] == "feasible" and correct["source"]["real_trays"] == 36
    # B's point/verified case are genuine for B. The actual observation and raw evidence belong to A.
    other = deepcopy(p)
    other["eval_id"] = 2
    other["x"]["feed"] = 2
    other_row = deepcopy(r)
    other_row.update(eval_id=22, verifies=2, x=other["x"])
    other_row["raw"]["product"]["benzene_mass_flow_kg_h"] += 1
    wrong = json.loads(
        w9.record_assessment(
            **{
                **imported,
                "point": other,
                "verify_row": other_row,
                "case_sha256": digest("case 2"),
            }
        ).read_bytes()
    )["assessment"]
    assert wrong["outcome"] == "unassessed" and not any(
        x is not None for x in wrong["values"].values()
    )
    assert wrong["source"]["asserted"]["source"]["binding"]["eval_id"] == 1
    assert (
        wrong["source"]["provided_artifacts"]["observation_sha256"]
        == source_document(source)["observation_sha256"]
    )
    wrong_source = stage_bundle(
        tmp_path, register, r, pins[1], observed_case_sha256=digest("earlier D0 base")
    )
    early = json.loads(
        w9.assess_tray_efficiency(
            **{**kw, "stage_readback": wrong_source}, attempt=6
        ).read_bytes()
    )["assessment"]
    assert early["outcome"] == "unassessed" and "exact saved" in early["reason"]
    # Changing presentation cells changes custody while preserving the economic calculation basis.
    for index, cosmetic in enumerate((True, False), 10):
        changed_settings = deepcopy(settings)
        if cosmetic:
            changed_settings["run"]["weights"] = {"value": {"capex": 2}}
            changed_settings["economics"]["n_payback"]["value"] += 1
        else:
            changed_settings["economics"]["interest_rate"]["value"] += 0.01
        changed_settings["sha256"] = settings_sha256(changed_settings)
        another = deepcopy(r)
        another["settings_sha256"] = changed_settings["sha256"]
        another["evaluator_inputs_sha256"], changed_witness = original_tray_inputs(
            tmp_path / "changed-inputs", changed_settings, plan
        )
        data = json.loads(
            w9.assess_tray_efficiency(
                **{
                    **kw,
                    "settings": changed_settings,
                    "evaluator_inputs": changed_witness,
                    "verify_row": another,
                    "stage_readback": stage_bundle(
                        tmp_path, register, another, pins[1]
                    ),
                },
                attempt=index,
            ).read_bytes()
        )["assessment"]
        assert data["outcome"] == "feasible", data["reason"]
        assert (
            data["source"]["nominal_settings"]["sha256"]
            != obs["source"]["nominal_settings"]["sha256"]
        )
        assert (
            data["source"]["pins"]["comparison_basis"]
            == obs["source"]["pins"]["comparison_basis"]
        ) == cosmetic

    for number, patch, reason in [
        (2, {"stage_readback": None}, "controls and observation"),
        (
            3,
            {"stage_readback": stage_bundle(tmp_path, register, r, pins[1], 42)},
            "stage read-back",
        ),
        (4, {"settings": {**settings, "sha256": digest("wrong")}}, "frozen settings"),
    ]:
        doc = json.loads(
            w9.assess_tray_efficiency(**{**kw, **patch}, attempt=number).read_bytes()
        )["assessment"]
        assert doc["outcome"] == "unassessed" and reason in doc["reason"]
    changed = deepcopy(r)
    changed["e2_breakdown"]["sizes"]["T-101"]["height_m"] += 1
    doc = json.loads(
        w9.assess_tray_efficiency(
            **{
                **kw,
                "verify_row": changed,
                "stage_readback": stage_bundle(tmp_path, register, changed, pins[1]),
            }
        ).read_bytes()
    )["assessment"]
    assert doc["outcome"] == "unassessed" and "reproduce" in doc["reason"]


def test_preference_ambiguity_and_shared_source_admission(register, tmp_path):
    env = subjects([(1, 1, 1, 1), (2, 2, 2, 2)])
    v = native(register)
    store_native(tmp_path, register, env, v, 1, (9, 1, 1, 1))
    store_native(tmp_path, register, env, v, 2, (1, 9, 1, 2))
    q = variant_result(
        w9.scenario_report(**args(env, register, tmp_path, weights=[0, 1, 1])), v
    )
    assert q["choices"]["recommended"]["status"] == "unchanged"
    assert q["choices"]["tac"]["status"] == "unchanged"
    read = q["choices"]["recommended"]["preference_readings"]
    assert read["multiplication"]["ids"] != read["division"]["ids"]
    e = next(a for a in w9.scenario_variants(register) if a["route"] == "E2")
    cost = {
        "source": "synthetic observed timing",
        "candidate_input_pins": {1: digest("prepared 1"), 2: digest("prepared 2")},
        "kind": "measured",
        "setup_s": 2,
        "assessment_s": 3,
        "close_s": 2,
    }
    native_cost = {
        **cost,
        "kind": "reviewed_bound",
        "checks_s": 5,
        "reopen_s": 1,
        "watchdog_s": 20,
    }
    kwargs = dict(
        variants=[v, e],
        candidate_ids=[1, 2, 2],
        remaining_s=50,
        protected_s=20,
        costs={v["key"]: native_cost, e["key"]: cost},
    )
    plan = w9.scenario_admission(**kwargs, approved_native=[v["key"]])
    assert [a["admitted"] for a in plan["variants"]] == [True, True]
    assert plan["variants"][0]["variant_key"] == e["key"]
    assert plan["after_admissions_s"] == 0
    assert not w9.scenario_admission(**kwargs)["variants"][1]["admitted"]
    assert not w9.scenario_admission(
        **{**kwargs, "remaining_s": 49}, approved_native=[v["key"]]
    )["variants"][1]["admitted"]
    assert not any(
        i["admitted"]
        for i in w9.scenario_admission(**kwargs, operational_stop="owner pause")[
            "variants"
        ]
    )


def test_receipt_pins_matrix_and_reloads_without_new_assessment(register, tmp_path):
    env = subjects([(2, 2, 2, 3), (3, 3, 3, 4)])
    v = native(register)
    store_native(tmp_path, register, env, v, 1, (2, 2, 2, 3))
    view = w9.scenario_report(**args(env, register, tmp_path))
    published = w9.publish_scenario_report(tmp_path, view)
    assert published.stem == hashlib.sha256(published.read_bytes()).hexdigest()
    saved = json.loads(published.read_bytes())
    cell = variant_result(saved, v)["cells"][0]
    attempts = cell["attempts"]
    source = tmp_path / attempts[0]["file"]
    assert hashlib.sha256(source.read_bytes()).hexdigest() == attempts[0]["sha256"]
    assert saved["frame"]["weights"] == view["frame"]["weights"]
    assert w9.publish_scenario_report(tmp_path, view) == published
    different = w9.scenario_report(
        **args(env, register, tmp_path, rec=(2,), weights=[0, 1, 1])
    )
    assert (
        w9.publish_scenario_report(tmp_path, different) != published
        and published.is_file()
    )
    assert len(list(tmp_path.rglob("attempt_*.json"))) == 1


def test_only_compatible_delivered_bytes_and_complete_inputs_can_be_used(
    register, tmp_path
):
    env = subjects([(1, 2, 3, 4)])
    v = native(register)
    case = tmp_path / "pareto" / "point_1.hsc"
    case.parent.mkdir()
    case.write_bytes(b"case 1")  # synthetic bytes only
    path = store_native(tmp_path, register, env, v, 1, (1, 2, 3, 4))
    request = args(env, register, tmp_path, nominal_root=tmp_path)
    assert variant_result(w9.scenario_report(**request), v)["coverage"]["feasible"] == 1
    case.write_bytes(b"another synthetic case")
    assert (
        variant_result(w9.scenario_report(**request), v)["coverage"]["unassessed"] == 1
    )
    receipt = json.loads(path.read_bytes())["assessment"]
    source = receipt["source"]
    source["constraints_complete"] = False
    missing = w9.record_assessment(
        evidence_dir=tmp_path,
        register=register,
        variant_key=v["key"],
        point=env[0][0],
        verify_row=env[1][0],
        case_sha256=env[2][1],
        attempt=2,
        outcome="feasible",
        values=receipt["values"],
        source=source,
    )
    unqualified = json.loads(missing.read_bytes())["assessment"]
    assert (
        unqualified["outcome"] == "unassessed" and "controls" in unqualified["reason"]
    )
    with pytest.raises(ValueError, match="absent from the frozen register"):
        w9.record_assessment(
            evidence_dir=tmp_path,
            register={"entries": []},
            variant_key=v["key"],
            point=env[0][0],
            verify_row=env[1][0],
            case_sha256=env[2][1],
            attempt=2,
            outcome="feasible",
            values=receipt["values"],
            source=source,
        )
    t = w9.scenario_admission(
        variants=[v],
        candidate_ids=[1],
        remaining_s=500,
        protected_s=20,
        approved_native=[v["key"]],
        costs={v["key"]: {"source": "synthetic"}},
    )
    assert "cohort pins" in t["variants"][0]["reason"]


def test_reactor_predictions_cannot_be_archived_as_plant_objectives(register, tmp_path):
    env = subjects([(1, 2, 3, 4)])
    v = native(register)
    with pytest.raises(ValueError, match="route differs"):
        w9.record_assessment(
            evidence_dir=tmp_path,
            register=register,
            variant_key=v["key"],
            point=env[0][0],
            verify_row=env[1][0],
            case_sha256=env[2][1],
            attempt=1,
            outcome="feasible",
            values={OBJ[0]: 1},
            source={
                "route": "reactor",
                "scope": "prediction",
                "pins": {"input": digest("prediction")},
                "model_version": "stand-in reactor",
            },
        )


def test_unlike_model_bases_and_failed_retries_do_not_turn_into_a_plant_ranking(
    register, tmp_path
):
    env = subjects([(2, 2, 2, 3), (3, 3, 3, 4)])
    v = native(register)
    store_native(tmp_path, register, env, v, 1, (2, 2, 2, 3))
    store_native(
        tmp_path, register, env, v, 2, (3, 3, 3, 4), model="another synthetic process"
    )
    q = variant_result(w9.scenario_report(**args(env, register, tmp_path)), v)
    assert q["coverage"]["feasible"] == 2 and q["coverage"]["comparable"] == 0
    assert q["bands"][OBJ[0]]["min"] is None
    assert "comparison assumptions differ" in q["choices"]["recommended"]["reason"]
    store_native(tmp_path, register, env, v, 1, (), status="failed", attempt=2)
    q = variant_result(w9.scenario_report(**args(env, register, tmp_path)), v)
    assert "repeatability unresolved" in q["cells"][0]["reason"]
    assert len(q["cells"][0]["attempts"]) == 2


def test_effective_segment_setting_and_received_native_values(register, tmp_path):
    env = subjects([(2, 2, 2, 3), (3, 3, 3, 4)])
    forty = native(register)
    eighty = next(
        v
        for v in w9.scenario_variants(register)
        if v["choice"] == "80 segments per bed"
    )
    package = native_bundle(tmp_path, env, forty, 1, (2, 4, 6, 8), "feasible")
    wrong = store_native(
        tmp_path, register, env, eighty, 1, (2, 4, 6, 8), handoff=package
    )
    bad = json.loads(wrong.read_bytes())["assessment"]
    assert bad["outcome"] == "unassessed" and "different variant" in bad["reason"]
    assert bad["source"]["asserted"]["values"][w9.TAC] == 8
    assert (
        json.loads(bad["source"]["provided_artifacts"]["observation_json"])["objects"][
            "R-101 Bed 1"
        ]["reads"]["NumberOfSegments"]
        == 40
    )
    wrong_setting = store_native(
        tmp_path, register, env, forty, 1, (2, 4, 6, 8), attempt=2, count=80
    )
    assert (
        "effective process"
        in json.loads(wrong_setting.read_bytes())["assessment"]["reason"]
    )
    actual = store_native(
        tmp_path, register, env, forty, 1, (999, 999, 999, 999), handoff=package
    )
    record = json.loads(actual.read_bytes())["assessment"]
    assert list(record["values"][k] for k in (*OBJ, w9.TAC)) == [2, 4, 6, 8]
    assert record["at_limit"] == [TEMP]
    # B's independently authorized physical slacks decide feasibility.
    bpackage = native_bundle(tmp_path, env, forty, 2, (1, 2, 3, 4), "infeasible")
    b = store_native(
        tmp_path, register, env, forty, 2, (1, 2, 3, 4), "feasible", handoff=bpackage
    )
    assert json.loads(b.read_bytes())["assessment"]["outcome"] == "infeasible"
    for index, extra in enumerate(
        (
            {"slacks": {}},
            {"custom_controls": {"variables": {"constraints": []}}},
            {"custom_controls": {"epsilon_g": {}}},
        ),
        3,
    ):
        path = store_native(
            tmp_path, register, env, forty, 1, (1, 2, 3, 4), attempt=index, **extra
        )
        item = json.loads(path.read_bytes())["assessment"]
        assert (
            item["outcome"] == "unassessed"
            and item["reason"]
            and item["source"]["provided_artifacts"]
        )


def test_distinct_source_and_target_receipt_survives_replacement(register, tmp_path):
    # The external generated files will be replaced individually inside this temp test.
    src = tmp_path / "original"
    dst = tmp_path / "published"
    src.mkdir()
    env = subjects([(1, 1, 1, 2), (2, 1, 1, 4), (8, 8, 8, 9), (9, 9, 9, 10)])
    v = native(register)
    controls = native_bundle(src, env, v, 1, (1, 2, 3, 4), "feasible")
    path = store_native(src, register, env, v, 1, (1, 2, 3, 4), handoff=controls)
    observed_sha = hashlib.sha256(
        (controls["root"] / "w9_observation.json").read_bytes()
    ).hexdigest()
    report = w9.scenario_report(**args(env, register, src))
    assert len(report["cohort"]) == 2
    path.unlink()
    for filename in ("w9_controls.json", "w9_observation.json"):
        (controls["root"] / filename).unlink()
    env[0][3]["x"]["feed"] = 1234
    register["entries"][0]["alternatives"].append(
        {"needs": "HYSYS", "statement": "later revision"}
    )
    saved = json.loads(w9.publish_scenario_report(dst, report).read_bytes())
    assert (
        len(saved["custody"]["verified_population"]) == 4
        and len(saved["custody"]["verify_rows"]) == 4
    )
    assert saved["custody"]["verified_population"][3]["x"]["feed"] == 4
    basis = saved["custody"]["register"]
    assert (
        not basis["entries"][0]["alternatives"]
        and hash_obj(basis) == v["register_sha256"]
    )
    ref = variant_result(saved, v)["cells"][0]["attempts"][0]
    archived = dst / ref["file"]
    assert (
        not path.exists()
        and archived.is_file()
        and hashlib.sha256(archived.read_bytes()).hexdigest() == ref["sha256"]
    )
    doc = json.loads(archived.read_bytes())["assessment"]["source"]["custody"]
    assert hashlib.sha256(doc["observation_json"].encode()).hexdigest() == observed_sha
    rerender = w9.scenario_report(
        points=saved["custody"]["verified_population"],
        recommended_ids=[1],
        tac_minimal_ids=[1],
        ideal=saved["frame"]["ideal"],
        nadir=saved["frame"]["nadir"],
        weights=[3, 1, 1],
        register=basis,
        evidence_dir=dst,
        verify_rows=saved["custody"]["verify_rows"],
        case_hashes=saved["custody"]["verified_files"],
        search_id=nominal_search_id(),
    )
    assert variant_result(rerender, v)["coverage"]["feasible"] == 1


def test_timing_ignores_native_only_E2_fields_and_rejects_short_native_watchdog(
    register,
):
    vs = w9.scenario_variants(register)
    e = next(v for v in vs if v["route"] == "E2")
    n = native(register)
    basic = {
        "kind": "reviewed_bound",
        "source": "synthetic arithmetic",
        "candidate_input_pins": {1: digest("one"), 2: digest("two")},
        "setup_s": 2,
        "assessment_s": 3,
        "close_s": 2,
    }
    kw = dict(
        variants=[e, n],
        candidate_ids=[1, 2],
        remaining_s=21,
        protected_s=12,
        approved_native=[n["key"]],
    )
    plan = w9.scenario_admission(
        **kw,
        costs={
            e["key"]: {**basic, "checks_s": -100, "reopen_s": -50},
            n["key"]: {**basic, "checks_s": 1, "reopen_s": 1, "watchdog_s": 12},
        },
    )
    assert (
        plan["variants"][0]["required_s"] == 10 and not plan["variants"][0]["admitted"]
    )
    assert (
        "shorter" in plan["variants"][1]["reason"]
        and not plan["variants"][1]["admitted"]
    )
    for k in (
        "setup_s",
        "assessment_s",
        "close_s",
        "checks_s",
        "reopen_s",
        "watchdog_s",
    ):
        cost = {**basic, "checks_s": 1, "reopen_s": 1, "watchdog_s": 14, k: -1}
        q = w9.scenario_admission(**{**kw, "remaining_s": 100}, costs={n["key"]: cost})
        assert (
            not q["variants"][1]["admitted"] and "timing" in q["variants"][1]["reason"]
        )


def producing_c0(folder, packets, rows):
    from sketch2sim.optim.run_folder import RunFolder, write_json_atomic
    from sketch2sim.optim.search_evidence import verified_invocation_settings

    run = RunFolder(folder, "w9_standin")
    identity = search_identity(
        manifest_sha256(nominal_manifest()), synthetic_variables(), packets[0][1]
    )
    entries = []
    for run_id, state in packets:
        run.write_settings(state)
        entries.append(
            {
                "run_id": run_id,
                "settings_sha256": state["sha256"],
                "m2": {
                    "search_id": identity.search_id,
                    "manifest_sha256": identity.manifest_sha256,
                    "base_case_id": rows[0]["base_case_id"],
                    "settings_sha256": state["sha256"],
                },
            }
        )
    write_json_atomic(
        run.manifest_path, {"run_name": run.run_name, "invocations": entries}
    )
    authenticated = verified_invocation_settings(
        run, rows, identity, base_case_id=rows[0]["base_case_id"]
    )
    return {
        "run_name": run.run_name,
        "invocations": run.read_manifest()["invocations"],
        "settings_by_sha256": {s["sha256"]: s for s in authenticated.values()},
    }


def test_only_presentation_differences_share_the_native_comparison_basis(
    register, tmp_path
):
    env = subjects([(1, 1, 1, 1), (2, 2, 2, 2)])
    v = native(register)
    first_settings, weight_change = (
        example_settings(),
        example_settings(weight=2, payback=6),
    )
    original = native_bundle(
        tmp_path, env, v, 1, (1, 2, 3, 4), "feasible", settings=first_settings
    )
    first_control = source_document(original)
    original_rows = first_control["nominal_calibration_rows"]
    original_pins = [hash_obj(r) for r in original_rows]
    store_native(tmp_path, register, env, v, 1, (1, 2, 3, 4), handoff=original)
    env[1][1].update(settings_sha256=weight_change["sha256"], run_id="r-weighted")
    c0 = producing_c0(
        tmp_path,
        [("r-test", first_settings), ("r-weighted", weight_change)],
        [*original_rows, env[1][1]],
    )
    same_calibration = native_bundle(
        tmp_path,
        env,
        v,
        2,
        (2, 3, 4, 5),
        "feasible",
        settings=weight_change,
        original_calibration=original,
        custom_controls={"calibration_c0": c0},
    )
    current_control = source_document(same_calibration)
    assert [
        hash_obj(r) for r in current_control["nominal_calibration_rows"]
    ] == original_pins
    assert {r["run_id"] for r in current_control["nominal_calibration_rows"]} == {
        "r-test"
    }
    assert (
        current_control["nominal_search"]["epsilon_pairs"]
        == first_control["nominal_search"]["epsilon_pairs"]
    )
    changed = store_native(
        tmp_path, register, env, v, 2, (2, 3, 4, 5), handoff=same_calibration
    )
    q = variant_result(w9.scenario_report(**args(env, register, tmp_path)), v)
    assert q["coverage"]["comparable"] == 2
    assert len(q["coverage"]["comparison_basis_sha256s"]) == 1
    assert (
        json.loads(changed.read_bytes())["assessment"]["identity"]["verified"][
            "settings_sha256"
        ]
        == weight_change["sha256"]
    )
    actual_change = example_settings(weight=2, payback=6, rate=0.25)
    env[1][1]["settings_sha256"] = actual_change["sha256"]
    foreign = store_native(
        tmp_path, register, env, v, 2, (2, 3, 4, 5), settings=actual_change
    )
    disposition = json.loads(foreign.read_bytes())["assessment"]
    assert (
        disposition["outcome"] == "unassessed"
        and "search identity" in disposition["reason"]
    )
    q = variant_result(w9.scenario_report(**args(env, register, tmp_path)), v)
    assert (
        q["coverage"]["comparable"] == 1
        and q["coverage"]["unassessed"] == 1
        and q["choices"]["tac"]["status"] == "unresolved"
    )


def revised_segment_packet(folder, register, env, variant, alter):
    packet = native_bundle(folder, env, variant, 1, (2, 3, 4, 5), "feasible")
    c = source_document(packet)
    o = json.loads((packet["root"] / "w9_observation.json").read_bytes())
    for doc in (c, o):
        for field in ("kind", "subject", "observation_sha256"):
            doc.pop(field, None)
    o.pop("physical_checks", None)
    o["origin"].pop("physical_checks", None)
    alter(c, o)
    c["scenario_row_sha256"] = hash_obj(o["row"])
    return manifest_bundle(
        folder, variant, env[1][0], env[2][1], "isolated_native", o, c
    )


def reviewed_segment_case(folder, register, env, variant, alter, attempt=1):
    handoff = revised_segment_packet(folder, register, env, variant, alter)
    result = store_native(
        folder,
        register,
        env,
        variant,
        1,
        (1, 1, 1, 1),
        attempt=attempt,
        handoff=handoff,
    )
    return json.loads(result.read_bytes())["assessment"]


@pytest.mark.parametrize("count", (40, 80))
def test_each_segment_choice_requires_the_idle_column_and_both_closed_loops(
    register, tmp_path, count
):
    env = subjects([(2, 3, 4, 5)])
    v = next(
        v
        for v in w9.scenario_variants(register)
        if v["choice"] == f"{count} segments per bed"
    )
    for i, alter in enumerate(
        (
            lambda c, o: o["row"]["gate"].pop("hidden"),
            lambda c, o: o["row"]["gate"]["hidden"].update(solver_idle=False),
            lambda c, o: o["row"]["gate"]["hidden"]["columns"].update({"T-101": False}),
            lambda c, o: o["row"]["gate"]["hidden"]["recycles"].update(
                {"RCY-1": "Ignored"}
            ),
            lambda c, o: o["row"]["gate"]["hidden"]["recycles"].pop("RCY-2"),
        ),
        1,
    ):
        result = reviewed_segment_case(tmp_path, register, env, v, alter, i)
        assert (
            result["outcome"] == "unassessed" and "closed recycles" in result["reason"]
        )
        assert all(value is None for value in result["values"].values())
    path = store_native(tmp_path, register, env, v, 1, (), "failed", attempt=8)
    failed = json.loads(path.read_bytes())["assessment"]
    assert failed["outcome"] == "failed" and all(
        x is None for x in failed["values"].values()
    )


@pytest.mark.parametrize(
    ("raw", "state", "at_limit"),
    (
        (-5e-324, "infeasible", []),
        (5e-324, "feasible", []),
        (0.0, "feasible", [TEMP]),
        (-0.0, "feasible", [TEMP]),
    ),
)
def test_zero_measured_tolerance_uses_signed_slack_and_exact_boundary(
    register, tmp_path, raw, state, at_limit
):
    env, v = subjects([(2, 3, 4, 5)]), native(register)

    def set_slack(c, o):
        c["nominal_calibration_rows"] = calibration_fixture(
            env[1][0], c["nominal_search"], delta=0
        )
        c["epsilon_g"] = c["nominal_search"]["epsilon_g"]
        o["row"]["gate"]["slacks"][TEMP] = raw
        o["row"]["gate"]["scaled_slacks"][TEMP] = raw / 10

    result = reviewed_segment_case(tmp_path, register, env, v, set_slack)
    assert (result["outcome"], result["at_limit"]) == (state, at_limit), result[
        "reason"
    ]
    if raw:

        def give_opposite_zero(c, o):
            set_slack(c, o)
            o["row"]["gate"]["scaled_slacks"][TEMP] = -(raw / 10)

        bad = reviewed_segment_case(tmp_path, register, env, v, give_opposite_zero, 2)
        assert bad["outcome"] == "unassessed"


def test_cross_invocation_calibration_rejects_foreign_or_relabelled_original_rows(
    register, tmp_path
):
    env, v = subjects([(1, 2, 3, 4), (2, 3, 4, 5)]), native(register)
    init, later = example_settings(), example_settings(weight=2, payback=6)
    original = native_bundle(
        tmp_path, env, v, 1, (1, 2, 3, 4), "feasible", settings=init
    )
    original_rows = source_document(original)["nominal_calibration_rows"]
    env[1][1].update(run_id="r-later", settings_sha256=later["sha256"])
    c0 = producing_c0(
        tmp_path, [("r-test", init), ("r-later", later)], [*original_rows, env[1][1]]
    )

    def reject(alter, attempt):
        seed = native_bundle(
            tmp_path,
            env,
            v,
            2,
            (2, 3, 4, 5),
            "feasible",
            settings=later,
            original_calibration=original,
            custom_controls={"calibration_c0": deepcopy(c0)},
        )
        ctrl = source_document(seed)
        ob = json.loads((seed["root"] / "w9_observation.json").read_bytes())
        for doc in (ctrl, ob):
            for field in ("kind", "subject", "observation_sha256"):
                doc.pop(field, None)
        alter(ctrl)
        packet = manifest_bundle(
            tmp_path, v, env[1][1], env[2][2], "isolated_native", ob, ctrl
        )
        path = store_native(
            tmp_path, register, env, v, 2, (2, 3, 4, 5), attempt=attempt, handoff=packet
        )
        result = json.loads(path.read_bytes())["assessment"]
        assert (
            result["outcome"] == "unassessed" and result["source"]["provided_artifacts"]
        )
        return result["reason"]

    assert "C0 invocation" in reject(lambda c: c.pop("calibration_c0"), 1)
    assert "C0 source" in reject(
        lambda c: c["calibration_c0"]["settings_by_sha256"].update(
            {init["sha256"]: later}
        ),
        2,
    )
    assert "C0 source" in reject(
        lambda c: c["calibration_c0"]["invocations"][0]["m2"].update(
            search_id=digest("foreign")
        ),
        3,
    )

    def invent(c):
        for row in c["nominal_calibration_rows"]:
            row.update(run_id="r-later", settings_sha256=later["sha256"])

    assert "measured pairs" in reject(invent, 4)

    def other_economics(c):
        foreign = example_settings(rate=0.25)
        c["calibration_c0"]["settings_by_sha256"][foreign["sha256"]] = foreign
        c["calibration_c0"]["invocations"][0]["settings_sha256"] = foreign["sha256"]
        c["calibration_c0"]["invocations"][0]["m2"]["settings_sha256"] = foreign[
            "sha256"
        ]
        for row in c["nominal_calibration_rows"]:
            row["settings_sha256"] = foreign["sha256"]

    assert "physical search" in reject(other_economics, 5)


def contrasting_widths(folder, reg, env, variant, first_slack):
    initial = native_bundle(
        folder,
        env,
        variant,
        1,
        (1, 1, 1, 1),
        "feasible",
        measured_slack=first_slack,
        calibration_delta=[0.0] * 19 + [100.0],
    )
    path = store_native(folder, reg, env, variant, 1, (1, 1, 1, 1), handoff=initial)
    other = native_bundle(
        folder,
        env,
        variant,
        2,
        (2, 2, 2, 2),
        "feasible",
        measured_slack=200.0,
        original_calibration=initial,
    )
    store_native(folder, reg, env, variant, 2, (2, 2, 2, 2), handoff=other)
    return path


def test_all_three_tolerances_change_observed_feasibility_and_report_choices(
    register, tmp_path
):
    env, v = subjects([(1, 1, 1, 1), (2, 2, 2, 2)]), native(register)
    record = contrasting_widths(tmp_path, register, env, v, -2.5)
    signed = json.loads(record.read_bytes())["assessment"]
    assert signed["outcome"] == "infeasible"
    readings = signed["source"]["estimator_comparison"]
    assert {m: r["epsilon_g"][TEMP] for m, r in readings.items()} == {
        "nearest_rank": 0.0,
        "linear": 0.5,
        "higher": 10.0,
    }
    report = w9.scenario_report(**args(env, register, tmp_path))
    view = variant_result(report, v)
    assert (
        view["cells"][0]["estimator_sensitive"] and view["cells"][0]["at_limit"] == []
    )
    assert (
        view["coverage"]["feasible"] == 1
        and view["coverage"]["conditional_feasibility"] == 1
    )
    assert (
        view["coverage"]["estimator_sensitive"] == 1
        and view["bands"][OBJ[0]]["min"] == 2
    )
    per = view["estimator_comparison"]
    for method, (feasible, limit, winner, status) in {
        "nearest_rank": (1, [], [2], "feasibility_driven_change"),
        "linear": (2, [TEMP], [1], "unchanged"),
        "higher": (2, [TEMP], [1], "unchanged"),
    }.items():
        cond = per[method]
        assert cond["cells"][0]["outcome"] == (
            "infeasible" if feasible == 1 else "feasible"
        )
        assert cond["cells"][0]["at_limit"] == limit
        assert (
            cond["coverage"]["selected"] == 2
            and cond["coverage"]["feasible"] == feasible
        )
        assert (
            cond["coverage"]["infeasible"] == 2 - feasible
            and cond["coverage"]["unassessed"] == 0
        )
        assert cond["bands"][OBJ[0]]["min"] == (2 if feasible == 1 else 1)
        assert cond["bands"][OBJ[0]]["assessed_feasible_with_metric"] == feasible
        for mode in ("recommended", "tac"):
            assert cond["choices"][mode]["alternative_ids"] == winner
            assert cond["choices"][mode]["status"] == status
            assert view["choices"][mode][
                "status"
            ] == "feasibility_driven_change" and view["choices"][mode][
                "alternative_ids"
            ] == [2]
            assert view["choices"][mode]["retained_ids"] == [1]
    assert report["custody"]["attempt_documents"]
    destination = tmp_path / "portable"
    destination.mkdir()
    w9.publish_scenario_report(destination, report)
    replay = variant_result(w9.scenario_report(**args(env, register, destination)), v)
    assert replay["estimator_comparison"] == per


@pytest.mark.parametrize(("slack", "sensitive"), [(2.5, True), (200.0, False)])
def test_invariant_choice_and_separate_conditional_at_limit(
    register, tmp_path, slack, sensitive
):
    env, v = subjects([(1, 1, 1, 1), (2, 2, 2, 2)]), native(register)
    contrasting_widths(tmp_path, register, env, v, slack)
    view = variant_result(w9.scenario_report(**args(env, register, tmp_path)), v)
    cell = view["cells"][0]
    assert cell["outcome"] == "feasible" and cell["estimator_sensitive"] is sensitive
    assert cell["at_limit"] == [] and view["coverage"]["conditional_feasibility"] == 0
    for mode in ("recommended", "tac"):
        assert view["choices"][mode]["status"] == "unchanged" and view["choices"][mode][
            "alternative_ids"
        ] == [1]
    by_method = {
        m: r["cells"][0]["at_limit"] for m, r in view["estimator_comparison"].items()
    }
    assert by_method == {
        "nearest_rank": [],
        "linear": [TEMP] if sensitive else [],
        "higher": [TEMP] if sensitive else [],
    }


def test_invariant_winner_survives_a_different_competitors_conditional_feasibility(
    register, tmp_path
):
    env, v = subjects([(4, 4, 4, 4), (1, 1, 1, 1)]), native(register)
    first = native_bundle(
        tmp_path,
        env,
        v,
        1,
        (4, 4, 4, 4),
        "feasible",
        measured_slack=-2.5,
        calibration_delta=[0] * 19 + [100],
    )
    second = native_bundle(
        tmp_path,
        env,
        v,
        2,
        (1, 1, 1, 1),
        "feasible",
        measured_slack=200,
        original_calibration=first,
    )
    for idx, packet in ((1, first), (2, second)):
        store_native(tmp_path, register, env, v, idx, (3, 3, 3, 3), handoff=packet)
    view = variant_result(
        w9.scenario_report(**args(env, register, tmp_path, rec=(2,), tac=(2,))), v
    )
    assert view["coverage"]["conditional_feasibility"] == 1
    for mode in ("recommended", "tac"):
        choice = view["choices"][mode]
        assert choice["alternative_ids"] == [2] and choice["status"] == "unchanged"
        assert set(choice["scores"]) == {2}
        assert all(
            c["choices"][mode]["alternative_ids"] == [2]
            for c in view["estimator_comparison"].values()
        )


def test_v3_nearest_rank_only_attempt_reclassifies_from_its_original_bytes(
    register, tmp_path
):
    env, v = subjects([(1, 1, 1, 1), (2, 2, 2, 2)]), native(register)
    path = contrasting_widths(tmp_path, register, env, v, -2.5)
    record = json.loads(path.read_bytes())["assessment"]
    record.update(evidence_version=3, outcome="infeasible", at_limit=[])
    record["source"].pop("estimator_comparison")
    older = bytes_of({"assessment": record, "sha256": hash_obj(record)}) + b"\n"
    path.write_bytes(older)
    view = variant_result(w9.scenario_report(**args(env, register, tmp_path)), v)
    assert view["cells"][0]["outcome"] == "infeasible"
    assert view["estimator_comparison"]["linear"]["choices"]["tac"][
        "alternative_ids"
    ] == [1]
    assert path.read_bytes() == older


def test_close_scaling_and_claimed_tolerance_cannot_replace_source_measurements(
    register, tmp_path
):
    env, v = subjects([(2, 3, 4, 5)]), native(register)

    def incorrect_scale(c, o):
        o["row"]["gate"]["slacks"][TEMP] = -1e-14
        o["row"]["gate"]["scaled_slacks"][TEMP] = -1e-30

    def altered_pair(c, o):
        g = c["nominal_calibration_rows"][-1]["gate"]
        g["slacks"][TEMP] = 0.3
        g["scaled_slacks"][TEMP] = 0.03

    def other_base(c, o):
        c["nominal_calibration_rows"][0]["base_case_id"] = "unrelated base"

    for i, alter in enumerate(
        (
            incorrect_scale,
            lambda c, o: c["epsilon_g"].update({TEMP: 0.4}),
            altered_pair,
            other_base,
            lambda c, o: c["nominal_search"].pop("epsilon_pairs"),
        ),
        1,
    ):
        result = reviewed_segment_case(tmp_path, register, env, v, alter, i)
        assert (
            result["outcome"] == "unassessed" and result["source"]["provided_artifacts"]
        )


def test_complete_original_and_isolated_physical_constraints_and_search_identity(
    register, tmp_path
):
    env, v = subjects([(2, 3, 4, 5)]), native(register)

    def authenticate_new_scenario(c):
        record = identity_record(c["effective_manifest"], c["settings"], c["variables"])
        c.update(scenario_search=record, isolated_search_id=record["search_id"])

    def changed_limit(c, o):
        c["variables"]["constraints"][0]["limit"]["value"] = 700
        authenticate_new_scenario(c)

    def changed_target(c, o):
        c["variables"]["constraints"][0]["read"]["name"] = "Reactor Effluent"
        authenticate_new_scenario(c)

    def changed_both(c, o):
        changed_limit(c, o)
        c["nominal_variables"]["constraints"][0]["limit"]["value"] = 700
        different = identity_record(
            c["nominal_manifest"], c["settings"], c["nominal_variables"]
        )
        c["nominal_search"].update(different)

    for i, alter in enumerate(
        (
            changed_limit,
            changed_target,
            changed_both,
            lambda c, o: c["variables"]["constraints"][0].pop("read"),
            lambda c, o: c["variables"]["constraints"][0]["limit"].pop("value"),
            lambda c, o: c["variables"]["constraints"][0]["read"].update(unit="K"),
            lambda c, o: o["slack_units"].update({TEMP: "C"}),
            lambda c, o: c["nominal_variables"]["constraints"][0].pop("source"),
            lambda c, o: c["scenario_search"].update(
                search_id=digest("other isolated search")
            ),
            lambda c, o: o["row"].update(search_id=digest("other explicit search")),
            lambda c, o: c["nominal_search"].update(
                variables_sha256=digest("unrelated variables")
            ),
        ),
        1,
    ):
        result = reviewed_segment_case(tmp_path, register, env, v, alter, i)
        assert (
            result["outcome"] == "unassessed" and result["source"]["provided_artifacts"]
        ), i
    env[1][0]["search_id"] = digest("explicit foreign original search")
    other = reviewed_segment_case(tmp_path, register, env, v, lambda c, o: None, 20)
    assert other["outcome"] == "unassessed" and "search identity" in other["reason"]


def test_nominal_verified_scaling_and_failed_protocol_without_a_calibration(
    register, tmp_path
):
    env, v = subjects([(2, 3, 4, 5)]), native(register)
    env[1][0]["gate"]["scaled_slacks"][TEMP] = -0.01
    bad = reviewed_segment_case(tmp_path, register, env, v, lambda c, o: None)
    assert bad["outcome"] == "unassessed"
    env[1][0]["gate"]["scaled_slacks"][TEMP] = 0.1 / 10

    def stopped(c, o):
        o["row"].update(
            gate={"status": "failed", "failure_label": "timeout"},
            scale_factor=None,
            metrics=None,
            derived=None,
        )
        c.pop("epsilon_g")
        c.pop("nominal_calibration_rows")
        c.pop("uncertainty_basis")

    failed = reviewed_segment_case(tmp_path, register, env, v, stopped, 2)
    assert failed["outcome"] == "failed" and all(
        x is None for x in failed["values"].values()
    )
    assert failed["source"]["accounting"]["total_e1_rows"] == 2
    assert "estimator_comparison" not in failed["source"]


def test_previous_native_receipt_is_retrievable_without_inheriting_old_acceptance(
    register, tmp_path
):
    env, v = subjects([(2, 3, 4, 5)]), native(register)
    path = store_native(tmp_path, register, env, v, 1, (2, 3, 4, 5))
    envelope = json.loads(path.read_bytes())
    envelope["assessment"]["evidence_version"] = 2
    envelope["sha256"] = hash_obj(envelope["assessment"])
    path.write_bytes(bytes_of(envelope) + b"\n")
    report = w9.scenario_report(**args(env, register, tmp_path))
    cell = variant_result(report, v)["cells"][0]
    assert cell["outcome"] == "unassessed" and "historical" in cell["reason"]
    assert cell["attempts"][0]["assessment_sha256"] == envelope["sha256"]
    target = tmp_path / "published"
    target.mkdir()
    w9.publish_scenario_report(target, report)
    # The content-addressed original keeps its original version and original claimed result.
    original = next((target / "w9" / "objects").glob("*.json"))
    assert json.loads(original.read_bytes()) == envelope


def test_reparse_directory_and_attempt_never_redirect_io(
    register, tmp_path, monkeypatch
):
    import stat

    env = subjects([(1, 1, 1, 1)])
    v = native(register)
    path = store_native(tmp_path, register, env, v, 1, (1, 1, 1, 1))
    export = w9.scenario_report(**args(env, register, tmp_path))
    original = Path.lstat
    marked = {path}

    def fake_reparse(self):
        info = original(self)
        if self in marked:
            return SimpleNamespace(
                st_mode=info.st_mode,
                st_file_attributes=getattr(info, "st_file_attributes", 0)
                | stat.FILE_ATTRIBUTE_REPARSE_POINT,
            )
        return info

    monkeypatch.setattr(Path, "lstat", fake_reparse)
    q = variant_result(w9.scenario_report(**args(env, register, tmp_path)), v)
    assert q["coverage"]["unassessed"] == 1 and "linked" in q["cells"][0]["reason"]
    marked.clear()
    marked.add(tmp_path / "w9")
    with pytest.raises(ValueError, match="linked"):
        w9.publish_scenario_report(tmp_path, export)
    assert not (tmp_path / "w9" / "reports").exists()


def test_qualified_study_keeps_its_original_bytes_through_portable_w9_receipt(tmp_path):
    from . import test_scenario_materiality as economic

    report, variant = economic.reported.__wrapped__(tmp_path)
    study = economic.study_for(report, variant, half_width=0)
    root = tmp_path / "economic_source"
    root.mkdir()
    estimate = bytes_of(report["estimate_basis"])
    study_bytes = bytes_of(study)
    inventory = {
        "kind": "w9_paired_uncertainty_inventory",
        "producer": "synthetic test estimating team",
        "search_id": report["search_id"],
        "variant_key": variant["key"],
        "basis_sha256": study["basis_sha256"],
        "study_sha256": hashlib.sha256(study_bytes).hexdigest(),
        "estimate_sha256": hashlib.sha256(estimate).hexdigest(),
    }
    for name, body in zip(
        w9._STUDY_FILES, (bytes_of(inventory), study_bytes, estimate), strict=True
    ):
        (root / name).write_bytes(body)
    with pytest.raises(ValueError, match="inventoried"):
        w9.accept_materiality_study(
            tmp_path, report, variant, root=root, inventory_sha256="a" * 64
        )
    w9.accept_materiality_study(
        tmp_path, report, variant, root=root, inventory_sha256=hash_obj(inventory)
    )
    marked = w9._materiality_report(deepcopy(report), tmp_path)
    published = variant_result(marked, variant)["materiality"]
    assert published["selections"]["tac"]["status"] == "robust_change"
    assert published["custody"]["inventory_sha256"] == hash_obj(inventory)
    assert published["study_sha256"] == inventory["study_sha256"]
    out = tmp_path / "transported"
    w9.publish_scenario_report(out, marked)
    (root / "w9_paired_study.json").unlink()
    refreshed = w9._materiality_report(deepcopy(report), out)
    assert variant_result(refreshed, variant)["materiality"] == published


def test_dropped_unreadable_or_previously_equal_metric_is_excluded_by_official_weights(
    register, tmp_path
):
    from sketch2sim.optim.pareto_delivery import achievement_choices
    from sketch2sim.optim.scenario_materiality import variant_materiality

    env = subjects([(1, 10, 3, 5), (2, 10, 3, 4)])
    v = native(register)
    store_native(tmp_path, register, env, v, 1, (3, None, 900, 1))
    store_native(tmp_path, register, env, v, 2, (1, 5, 100, 3))
    report = w9.scenario_report(
        **args(
            env,
            register,
            tmp_path,
            rec=(1,),
            tac=(2,),
            ideal=[1, 10, 3],
            nadir=[2, 10, 3],
            weights=[1, 0, 0],
        )
    )
    observed = variant_result(report, v)
    weights = dict(zip(OBJ, [1, 0, 0], strict=True))
    pure = achievement_choices({1: [2, 0, 0], 2: [0, 0, 0]}, weights)
    assert (
        observed["choices"]["recommended"]["alternative_ids"]
        == pure["recommended_ids"]
        == [2]
    )
    assert observed["choices"]["tac"]["alternative_ids"] == [1]
    assert observed["materiality"] == variant_materiality(report, observed)
    assert (
        observed["materiality"]["selections"]["recommended"]["status"] == "unresolved"
    )
    assert observed["coverage"]["missing_metric"] == 1


def test_two_files_without_the_host_inventory_cannot_establish_first_science(
    register, tmp_path
):
    env = subjects([(1, 1, 1, 1)])
    v = native(register)
    hand = native_bundle(tmp_path, env, v, 1, (1, 1, 1, 1), "feasible")
    bare = {k: hand[k] for k in ("root", "controls_sha256")}
    dest = tmp_path / "separate_receiver"
    path = store_native(dest, register, env, v, 1, (), handoff=bare)
    assert json.loads(path.read_bytes())["assessment"]["outcome"] == "unassessed"
    accepted = store_native(dest, register, env, v, 1, (), attempt=2, handoff=hand)
    assert json.loads(accepted.read_bytes())["assessment"]["outcome"] == "feasible"
    (hand["root"] / "w9_terminal.json").unlink()
    replay = variant_result(w9.scenario_report(**args(env, register, dest)), v)
    assert replay["cells"][0]["outcome"] == "feasible"


@pytest.mark.parametrize(
    "stage,field",
    [
        ("nominal", "law"),
        ("paid_candidate", "x"),
        ("cost_e1_verify", "raw"),
        ("reporting", "raw"),
        ("reporting", "geometry"),
        ("paid_verify", "recycle"),
        ("closed_base", "attachment"),
    ],
)
def test_real_bytes_cannot_overrule_contradictory_fresh_readings(
    register, tmp_path, stage, field
):
    env = subjects([(1, 1, 1, 1)])
    v = native(register)
    source = native_bundle(tmp_path, env, v, 1, (1, 1, 1, 1), "feasible")
    ctrl = source_document(source)
    ob = json.loads((source["root"] / "w9_observation.json").read_bytes())
    state = ob["physical_checks"][stage]
    if field == "law":
        state["law"]["bed_sets"].update({"R-101 Bed 1": "foreign set"})
    elif field == "x":
        state["x"]["feed"] += 1
    elif field == "raw":
        state["raw"]["duties_kW"]["inert heater"] = 992
    elif field == "geometry":
        state["feed_stages"] = ["9__Main Tower"]
    elif field == "recycle":
        state["recycles"]["RCY-2"]["code"] = True
    else:
        state["topology"]["E-103"]["products"] = ["unattached"]
    ob["origin"]["physical_checks"] = ob["physical_checks"]
    ctrl["origin_sha256"] = hash_obj(ob["origin"])
    bound = manifest_bundle(
        tmp_path, v, env[1][0], env[2][1], "isolated_native", ob, ctrl
    )
    path = store_native(tmp_path, register, env, v, 1, (), handoff=bound)
    data = json.loads(path.read_bytes())["assessment"]
    assert data["outcome"] == "unassessed" and all(
        x is None for x in data["values"].values()
    )
    assert data["source"]["accounting"]["total_e1_rows"] == 2


@pytest.mark.parametrize("wall", [-1.0, 0.0, 0.05])
def test_clock_contradicting_paid_subtotals_is_unknown_on_normal_replay(
    register, tmp_path, wall
):
    env = subjects([(1, 1, 1, 1)])
    v = native(register)
    source = native_bundle(tmp_path, env, v, 1, (1, 1, 1, 1), "feasible")
    root = source["root"]
    ob = json.loads((root / "w9_observation.json").read_bytes())
    ctrl = source_document(source)
    ob["accounting"].update(clock_observation_s=wall, observation_wall_s=wall)
    (root / "w9_observation.json").write_bytes(bytes_of(ob))
    ctrl["observation_sha256"] = hash_obj(ob)
    (root / "w9_controls.json").write_bytes(bytes_of(ctrl))
    terminal = {
        "evidence_version": 2,
        "attempt_id": ctrl["attempt_id"],
        "controls": ctrl,
        "observation": ob,
    }
    (root / "w9_terminal.json").write_bytes(bytes_of(terminal))
    source["controls_sha256"] = hash_obj(ctrl)
    source["inventory"]["files"]["w9_terminal.json"] = hash_obj(terminal)
    source["inventory"]["observation_sha256"] = hash_obj(ob)
    store_native(tmp_path, register, env, v, 1, (), handoff=source)
    cell = variant_result(w9.scenario_report(**args(env, register, tmp_path)), v)[
        "cells"
    ][0]
    assert cell["outcome"] == "feasible", cell["reason"]
    charged = cell["attempts"][0]["native_accounting"]
    assert charged["total_e1_rows"] == 2 and charged["paid_search_rows"] == 1
    assert charged["e1_solve_s"] == 0.4 and charged["observation_wall_s"] is None
    assert charged["clock_observation_s"] == wall


@pytest.fixture
def protected_timing_source(tmp_path, monkeypatch):
    from .test_scenario_observation import protected

    yield from protected.__wrapped__(tmp_path, monkeypatch)


@pytest.mark.parametrize("scoped", (False, True), ids=("C0-0.2", "C0-0.3"))
def test_scoped_tray_receipt_replays_the_verified_e1_configuration(
    tmp_path, monkeypatch, cs4_workbook, protected_timing_source, scoped
):
    from dataclasses import asdict, replace

    from sketch2sim.optim.metrics_engine import CostingBinding

    from . import test_scenario_observation as plant

    digest = w9.e1.evaluator_inputs_sha256
    paid = []

    def record_inputs(**kwargs):
        # E1 separates the optional costing reads after hashing its complete plan.
        paid.append(deepcopy(kwargs))
        return digest(**kwargs)

    with monkeypatch.context() as capture:
        capture.setattr(w9.e1, "evaluator_inputs_sha256", record_inputs)
        subject, _, physical, session, world, d1 = plant.make_setup(
            tmp_path,
            monkeypatch,
            cs4_workbook,
            "0.7",
            scoped_costing=scoped,
            complete_economics=not scoped,
        )
    assert subject.settings["loader_version"] == ("0.3" if scoped else "0.2")
    (inputs,) = paid
    version = inputs.pop("engine_version")
    configuration = inputs.pop("engine_configuration_sha256")
    engine_plan = plant.w.plan_from_manifest(
        subject.manifest,
        product=d1.gate_inputs.product.component,
        components=d1.gate_inputs.component_order,
        molecular_weights=d1.gate_inputs.molecular_weights,
        feeds=physical.feeds,
        credited_streams=physical.credited_streams,
        cs4_d1_plan=d1 if scoped else None,
    )
    reconstructed = MetricsEngine(settings=subject.settings, plan=engine_plan)
    assert (reconstructed.version, reconstructed.configuration_sha256) == (
        version,
        configuration,
    )
    authority = plant.release(
        tmp_path, plant.w.observation_intent(subject, timeouts=plant.reference.TIMEOUTS)
    )
    observed = plant.w.observe_verified_trays(
        subject=subject,
        plan=d1,
        session=session,
        workspace=tmp_path,
        timeouts=plant.reference.TIMEOUTS,
        authority=authority,
        clock=world.clock,
        sleep=world.clock.sleep,
    )
    inventory = plant.host_inventory(observed["root"], authority)
    identity = dict(
        evidence_dir=tmp_path,
        register=subject.register,
        point=subject.point,
        verify_row=subject.verify_row,
        case_sha256=subject.case.sha256,
        search_id=subject.search_id,
    )
    artifact = w9.assess_tray_efficiency(
        **identity,
        settings=subject.settings,
        plan=engine_plan,
        stage_readback=inventory,
        evaluator_inputs=w9.tray_evaluator_inputs(**inputs),
    )
    direct = json.loads(artifact.read_bytes())["assessment"]
    assert direct["outcome"] == "feasible", direct["reason"]
    source = direct["source"]
    assert source["pins"]["nominal_e2_configuration"] == configuration
    # This scoped stand-in has real costing gaps. Read the same frozen cell F2
    # uses without presenting the incomplete candidate as a Pareto front.
    assert (direct["values"]["capex_MUSD"] is None) == scoped
    assert (direct["values"][w9.TAC] is None) == scoped

    def read_frozen(root):
        return w9._cell(
            subject.variant(),
            subject.point,
            subject.verify_row,
            subject.case.sha256,
            root,
            subject.search_id,
            {},
        )

    archived = read_frozen(tmp_path)
    assert archived["outcome"] == "feasible", archived["reason"]
    assert archived["values"] == direct["values"]

    # A retained release of the two legacy modules keeps its own source
    # identity. Simulate that custody with two independent test-only files.
    archive = tmp_path / "prior-source"
    archive.mkdir()
    old_sources = {}
    for name in ("evaluator.py", "metrics_engine.py"):
        path = archive / name
        path.write_text(f"# retained test source for {name}", encoding="utf-8")
        old_sources[name] = w9.sha256_file(path)
    old = deepcopy(direct)
    old["source"]["evaluator_inputs"]["sources"] = old_sources
    old["source"]["common_basis"]["calculator_source_sha256"] = old_sources[
        "metrics_engine.py"
    ]
    old["source"]["pins"]["comparison_basis"] = w9._digest(
        old["source"]["common_basis"]
    )
    saved = tmp_path / "prior-tray-receipt"
    receipt = w9._save_attempt(w9._directory(saved, old["identity"]), old)
    original_receipt = receipt.read_bytes()
    with monkeypatch.context() as retained:
        retained.setattr(w9, "_PRE_STUDY_ARCHIVE", archive)
        retained.setattr(w9, "_PRE_STUDY_SOURCES", old_sources)
        old_observer = (
            "2b31fab8ce0f13d07f4625b375310a9fe01cc1d4ed506b2372e69661c19535d3"
        )
        release_pins = {**old_sources, "scenario_observation.py": old_observer}

        def original_release(pins):
            return {
                "source_text": {
                    "w9_attempt.json": json.dumps({"intent": {"source_code": pins}})
                }
            }

        release = original_release(release_pins)
        ctrl = {"settings": subject.settings}
        assert w9._native_source_matches(
            "evaluator.py", old_sources["evaluator.py"], ctrl, release
        )
        assert w9._native_source_matches(
            "scenario_observation.py", old_observer, ctrl, release
        )
        assert not w9._native_source_matches(
            "scenario_observation.py", old_observer, ctrl, original_release(old_sources)
        )
        full_ctrl = {"settings": {"run": {"run_name": {"value": "cs4_full_study"}}}}
        assert not w9._native_source_matches(
            "scenario_observation.py", old_observer, full_ctrl, release
        )
        result = read_frozen(saved)
        assert result["outcome"] == "feasible" and result["values"] == direct["values"]
        (archive / "metrics_engine.py").write_text(
            "# changed retained module", encoding="utf-8"
        )
        result = read_frozen(saved)
        assert result["outcome"] == "unassessed" and "source" in result["reason"]
    assert receipt.read_bytes() == original_receipt
    assert source["model_version"] == source["common_basis"]["model"] == version
    assert (version != MetricsEngine.version) == scoped
    imported = dict(
        **identity,
        variant_key=subject.variant()["key"],
        outcome=direct["outcome"],
        values=direct["values"],
        trusted_sources=inventory,
    )

    def import_source(source, attempt):
        path = w9.record_assessment(**imported, source=source, attempt=attempt)
        return json.loads(path.read_bytes())["assessment"]

    assert import_source(source, 2)["outcome"] == "feasible"
    heat_index = next(
        i
        for i, stream in enumerate(engine_plan.energy_streams)
        if stream.key == "T-101/cond"
    )
    pairs = list(engine_plan.molecular_weights.items())
    structured_type = {"name": "unverified heat stream type"}
    energy = list(engine_plan.energy_streams)
    energy[heat_index] = replace(energy[heat_index], unit_type=structured_type)
    bad_plans = (
        replace(engine_plan, molecular_weights=pairs),
        replace(engine_plan, energy_streams=tuple(energy)),
    )
    for number, malformed in enumerate(bad_plans, 40):
        # E2 itself projects both malformed representations into the original
        # configuration. W9 must establish the receipt's typed plan first.
        assert (
            MetricsEngine(
                settings=subject.settings, plan=malformed
            ).configuration_sha256
            == configuration
        )
        refused = w9.assess_tray_efficiency(
            **identity,
            settings=subject.settings,
            plan=malformed,
            stage_readback=inventory,
            evaluator_inputs=source["evaluator_inputs"],
            attempt=number,
        )
        result = json.loads(refused.read_bytes())["assessment"]
        assert result["outcome"] == "unassessed" and result["values"] == dict.fromkeys(
            w9.UNITS
        )
    changes = [
        (("source", "model_version"), "unverified-E2-version"),
        (("source", "override", "sizing.tray_efficiency_distillation"), 0.8),
        (("source", "alternate_settings_sha256"), subject.settings["sha256"]),
        (("source", "plan", "components"), dict.fromkeys(source["plan"]["components"])),
        (("source", "plan", "molecular_weights"), pairs),
        (
            ("source", "plan", "energy_streams", heat_index, "unit_type"),
            structured_type,
        ),
        (("values", "capex_MUSD"), 987654.0),
        (("values", w9.TAC), 987654.0),
        (("units", w9.TAC), "USD/t"),
        (("at_limit",), ["unobserved"]),
    ]
    scope = ("source", "plan", "costing_binding")
    if scoped:
        changes.extend(
            [
                (scope, None),
                ((*scope, "d0_record_sha256"), "0" * 64),
                (
                    (*scope, "bed_names"),
                    dict.fromkeys(source["plan"]["costing_binding"]["bed_names"]),
                ),
            ]
        )
    else:
        point_id = subject.point["eval_id"]
        front = [subject.point], [subject.verify_row], {point_id: subject.case.sha256}
        rendered = w9.scenario_report(
            **args(
                front,
                subject.register,
                tmp_path,
                rec=(point_id,),
                tac=(point_id,),
                search_id=subject.search_id,
            )
        )
        delivered_cell = variant_result(rendered, subject.variant())["cells"][0]
        assert (
            delivered_cell["outcome"] == "feasible"
            and delivered_cell["values"] == direct["values"]
        )
        # The old engine discards any D0 costing binding before it computes its
        # identity, so a caller must not attribute even these fields to the row.
        unverified = CostingBinding(
            d1.manifest_sha256, "0" * 64, {}, (), {}, {}, "Main Tower"
        )
        false_plan = replace(engine_plan, costing_binding=unverified)
        assert (
            MetricsEngine(
                settings=subject.settings, plan=false_plan
            ).configuration_sha256
            == configuration
        )
        bad = w9.assess_tray_efficiency(
            **identity,
            settings=subject.settings,
            plan=false_plan,
            stage_readback=inventory,
            evaluator_inputs=source["evaluator_inputs"],
            attempt=30,
        )
        assert json.loads(bad.read_bytes())["assessment"]["outcome"] == "unassessed"
        changes.append((scope, asdict(unverified)))

        # Earlier writers omitted the optional unbound field from both plan images.
        old = deepcopy(direct)
        previous = old["source"]
        del previous["plan"]["costing_binding"]
        del previous["common_basis"]["common_plan"]["costing_binding"]
        for plan_image in (previous["plan"], previous["common_basis"]["common_plan"]):
            assert plan_image["energy_streams"][heat_index].pop("unit_type") is None
        previous["pins"]["plan"] = w9._digest(previous["plan"])
        previous["pins"]["comparison_basis"] = w9._digest(previous["common_basis"])
        historic = tmp_path / "original-layout"
        w9._save_attempt(w9._directory(historic, old["identity"]), old)
        assert read_frozen(historic)["values"] == direct["values"]
        assert import_source(previous, 31)["outcome"] == "feasible"
    for number, (path, replacement) in enumerate(changes, 3):
        altered = deepcopy(direct)
        target = altered
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = replacement
        if path == ("at_limit",):
            # Changing both copies must still fail against the delivered point.
            altered["point"]["at_limit"] = replacement
            altered["point_content_sha256"] = w9._digest(altered["point"])
        changed = altered["source"]
        changed["pins"]["plan"] = w9._digest(changed["plan"])
        if path[:2] == ("source", "plan") and path[2] in (
            "molecular_weights",
            "energy_streams",
        ):
            # A self-consistent local basis and plan hash cannot bless a false type.
            changed["common_basis"]["common_plan"][path[2]] = deepcopy(
                changed["plan"][path[2]]
            )
            changed["pins"]["comparison_basis"] = w9._digest(changed["common_basis"])
        root = tmp_path / f"altered-{number}"
        w9._save_attempt(w9._directory(root, altered["identity"]), altered)
        checks = [read_frozen(root)]
        if path[0] == "source":
            checks.append(import_source(changed, number))
        for refused in checks:
            assert refused["outcome"] == "unassessed", path
            assert all(value is None for value in refused["values"].values())
            assert refused["at_limit"] == []

    stopped = deepcopy(direct)
    stopped.update(
        outcome="unassessed", reason="recorded assessment stop", at_limit=["unobserved"]
    )
    stopped["values"][w9.TAC] = 987654.0
    root = tmp_path / "stopped"
    frozen = w9._save_attempt(w9._directory(root, stopped["identity"]), stopped)
    receipt_hash = w9.sha256_file(frozen)
    cell = read_frozen(root)
    assert cell["outcome"] == "unassessed" and cell["reason"] == stopped["reason"]
    assert cell["values"] == dict.fromkeys(w9.UNITS) and cell["at_limit"] == []
    assert cell["attempts"][0]["sha256"] == w9.sha256_file(frozen) == receipt_hash


def test_genuine_lost_cold_save_reports_only_its_ledger_subtotal_through_f2(
    tmp_path, monkeypatch, cs4_workbook, protected_timing_source
):
    """A real E1 solve reaches the inert SaveAs and loses its reply before a row can be appended."""
    from . import test_scenario_observation as producer
    from . import test_scenario_run as published

    w = producer.w
    observe = w.observe_native
    evaluate = w.e1.Evaluator.evaluate
    run = published.workflow.run_scenarios
    batches = []
    produced = []
    measured = []

    def record_batch(*args, **kwargs):
        result = run(*args, **kwargs)
        batches.append(result)
        return result

    def observe_with_cold_save_loss(**kwargs):
        if not produced:
            result = observe(**kwargs)
        else:
            original_wait = w._ObservedEvaluator._wait_flags
            original_solve = w._ObservedEvaluator._solve_phase
            save = producer.st._Case.SaveAs

            def timed_wait(ev):
                kwargs["sleep"](0.2)
                return original_wait(ev)

            def measured_solve(ev, *args):
                result = original_solve(ev, *args)
                measured.append(result[1])
                return result

            def lost_reply(case, path):
                save(case, path)
                if Path(path).parent.name == w.e1.VERIFIED_DIR:
                    raise producer.st.StandinComError(
                        "lost reply after the real inert cold SaveAs"
                    )

            with monkeypatch.context() as patch:
                patch.setattr(w.e1.Evaluator, "evaluate", evaluate)
                patch.setattr(w._ObservedEvaluator, "_wait_flags", timed_wait)
                patch.setattr(w._ObservedEvaluator, "_solve_phase", measured_solve)
                patch.setattr(producer.st._Case, "SaveAs", lost_reply)
                result = observe(**kwargs)
        produced.append((result["root"], kwargs))
        return result

    # The shared F1 example can select the original base. In that case the
    # isolated candidate is served from the base row. Give this inert plant a
    # measured baseline temperature above its existing limit, so the selected
    # alternative really incurs a second paid row before the cold request.
    original_setup = producer.make_setup

    def choose_nonbase(*args, **kwargs):
        setup = original_setup(*args, **kwargs)
        subject, _, _, _, world, _ = setup
        initial = next(
            v["initial"]
            for v in subject.variables["variables"]
            if v["id"] == "H101_Tout"
        )
        update = world.after_solve

        def observe_temperature(state):
            update(state)
            if state.specified.get("Heated Feed", {}).get("T_C", initial) == initial:
                state.values["streams"]["Reactor Effluent"]["T_C"] = 657.5

        world.after_solve = observe_temperature
        return setup

    monkeypatch.setattr(producer, "make_setup", choose_nonbase)
    monkeypatch.setattr(w, "observe_native", observe_with_cold_save_loss)
    monkeypatch.setattr(published.workflow, "run_scenarios", record_batch)
    published.test_real_observer_through_phase_one_f1_native_inventory_w9_and_f2(
        tmp_path, monkeypatch, cs4_workbook, protected_timing_source
    )
    root, inputs = produced[-1]
    observed = json.loads((root / "w9_observation.json").read_bytes())
    assert "row" not in observed and observed["procedural_stop"]["stage"] == "e1_verify"
    complete, partial, restored = batches[-3:]
    positive = json.loads(complete.batch_receipt.read_bytes())["native_executions"][0]
    assert positive["e1_solve_s"] is not None
    uid = root.name

    def charge(batch):
        return next(
            v
            for v in json.loads(batch.batch_receipt.read_bytes())["native_executions"]
            if v["source_attempt_id"] == uid
        )

    unknown = charge(partial)
    failed = charge(restored)
    subtotal = sum(
        r["n_solves"] * r["solve_s"]
        for r in w._log_records(root / "isolated_search" / w.e1.LEDGER_NAME)
    )
    assert measured and all(t == pytest.approx(0.2) for t in measured)
    assert sum(measured) == pytest.approx(subtotal + 0.2)
    assert len(measured) == 3 and subtotal == pytest.approx(0.4), (measured, subtotal)
    for account in (unknown, failed):
        assert account["e1_solve_s"] is None and account[
            "e1_ledger_solve_s"
        ] == pytest.approx(subtotal)
        assert "unknown" in account["e1_solve_time_status"]
        assert account["total_e1_rows"] == len(account["rows"])
        assert len(account["e1_starts"]) == 3
    assert unknown["observation_wall_s"] is None
    assert (
        failed["outcome"] == "failed"
        and failed["observation_wall_s"]
        == observed["accounting"]["clock_observation_s"]
    )
    assert failed["observation_wall_s"] >= failed["d1_seconds"] + subtotal
    report = json.loads(restored.receipt.read_bytes())
    variant = next(
        v for v in report["variants"] if v["key"] == inputs["subject"].variant_key
    )
    linked = next(
        a
        for cell in variant["cells"]
        for a in cell["attempts"]
        if (a.get("native_accounting") or {}).get("source_attempt_id") == uid
    )
    assert linked["outcome"] == "failed" and linked["native_accounting"] == {
        k: v
        for k, v in failed.items()
        if k not in ("outcome", "eval_id", "variant_key")
    }


def received_old_timing(
    tmp_path, source, *, producer, claimed=0.4, earlier_stage="e1_candidate"
):
    """Reproduce the immutable, operator-inventoried record format predating the R4 fix."""
    ctrl, ob, proof = w9._package(source, "isolated_native")
    custody = proof["source_text"]
    inv = proof["host_inventory"]
    release = json.loads(custody["w9_attempt.json"])
    release["intent"].setdefault("source_code", {})["scenario_observation.py"] = (
        producer
    )
    authority = json.loads(proof["authority_json"])
    authority["intent_sha256"] = hash_obj(release["intent"])
    proof["authority_json"] = bytes_of(authority).decode()
    release["control"] = authority
    ctrl["intent_sha256"] = inv["intent_sha256"] = authority["intent_sha256"]
    ctrl["authority_sha256"] = release["authority_sha256"] = inv["authority_sha256"] = (
        hash_obj(authority)
    )

    ledger_name = "isolated_search/" + w9.e1.LEDGER_NAME
    ledger = [json.loads(line) for line in custody[ledger_name].splitlines()]
    ledger[1].update(
        origin="init", tolerances="search", verifies=None, gate={"status": "ok"}
    )
    custody[ledger_name] = "".join(bytes_of(r).decode() + "\n" for r in ledger)
    ctrl["ledger_sha256"] = digest(custody[ledger_name])
    starts = [
        {"stage": k, "origin": v}
        for k, v in (
            ("e1_base", "base"),
            ("e1_candidate", "init"),
            ("e1_verify", "verify"),
        )
    ]
    log = []
    for idx, stage in enumerate(starts):
        log.append({"event": "w9.e1.start", "data": stage})
        if idx < len(ledger):
            log.append(
                {
                    "event": "w9.e1.end",
                    "data": {
                        "stage": earlier_stage if idx else "e1_base",
                        "eval_id": ledger[idx]["eval_id"],
                        "served": False,
                    },
                }
            )
    log.append({"event": "w9.stop", "data": ob["procedural_stop"]})
    custody["observation.jsonl"] = "".join(bytes_of(r).decode() + "\n" for r in log)
    ob["run_log_sha256"] = digest(custody["observation.jsonl"])
    ob["accounting"].update(
        e1_solve_s=claimed,
        e1_starts=starts,
        clock_observation_s=4.1,
        observation_wall_s=4.1,
        rows=[
            {
                "eval_id": r["eval_id"],
                "origin": r["origin"],
                "gate_status": r["gate"]["status"],
            }
            for r in ledger
        ],
        paid_search_rows=2,
    )
    ctrl["observation_sha256"] = proof["observation_sha256"] = inv[
        "observation_sha256"
    ] = hash_obj(ob)
    proof["controls_sha256"] = hash_obj(ctrl)
    proof["controls_json"] = bytes_of(ctrl).decode()
    proof["observation_json"] = bytes_of(ob).decode()
    custody["w9_attempt.json"] = bytes_of(release).decode()
    custody["w9_terminal.json"] = bytes_of(
        {
            "controls": ctrl,
            "observation": ob,
            "evidence_version": 2,
            "attempt_id": ctrl["attempt_id"],
        }
    ).decode()
    for name, body in custody.items():
        inv["files"][name] = digest(body)
    seal = (
        tmp_path
        / "w9"
        / "batches"
        / "packets"
        / proof["controls_sha256"]
        / "source.json"
    )
    w9._publish_immutable(seal, bytes_of(proof) + b"\n")
    return {
        "root": tmp_path / "old-external-source-now-unavailable",
        "controls_sha256": proof["controls_sha256"],
    }, proof


@pytest.mark.parametrize(
    ("producer", "claimed", "stage", "valid"),
    [
        (
            "567b0d5feb8dc8adca0cbb40ed920888e5f6ad1a663f281afb2d5a375b7ae637",
            0.4,
            "e1_candidate",
            True,
        ),
        (
            "d9b81af864a84f755e9ea381429b651daef2faf0b21241f0310b3c1b2eb75cf9",
            0.4,
            "e1_candidate",
            True,
        ),
        ("0" * 64, 0.4, "e1_candidate", False),
        (
            "567b0d5feb8dc8adca0cbb40ed920888e5f6ad1a663f281afb2d5a375b7ae637",
            0.6,
            "e1_candidate",
            False,
        ),
        (
            "567b0d5feb8dc8adca0cbb40ed920888e5f6ad1a663f281afb2d5a375b7ae637",
            0.4,
            "foreign",
            False,
        ),
    ],
)
def test_received_legacy_time_binds_original_pre_run_code_and_ledger(
    tmp_path, register, producer, claimed, stage, valid
):
    env = subjects([(1, 1, 1, 1)])
    v = native(register)
    seed = native_bundle(tmp_path, env, v, 1, (), "failed")
    ref, proof = received_old_timing(
        tmp_path, seed, producer=producer, claimed=claimed, earlier_stage=stage
    )
    path = store_native(tmp_path, register, env, v, 1, (), handoff=ref)
    data = json.loads(path.read_bytes())["assessment"]
    if not valid:
        assert data["outcome"] == "unassessed" and "accounting" not in data["source"]
        return
    assert data["outcome"] == "failed" and all(
        value is None for value in data["values"].values()
    )
    actual = data["source"]["accounting"]
    assert actual["e1_solve_s"] is None and actual["e1_ledger_solve_s"] == 0.4
    assert (
        actual["observation_wall_s"] == 4.1
        and len(actual["e1_starts"]) == 3
        and actual["total_e1_rows"] == 2
    )
    # The original packet and earlier (misreported) assessment remain retrievable.
    assert json.loads(proof["observation_json"])["accounting"]["e1_solve_s"] == 0.4
    old = deepcopy(data)
    old["source"]["accounting"].update(e1_solve_s=0.4)
    old["source"]["accounting"].pop("e1_ledger_solve_s")
    old["source"]["accounting"].pop("e1_solve_time_status")
    body = bytes_of({"assessment": old, "sha256": hash_obj(old)}) + b"\n"
    path.write_bytes(body)
    view = w9.scenario_report(**args(env, register, tmp_path))
    link = variant_result(view, v)["cells"][0]["attempts"][0]
    assert (
        link["outcome"] == "failed"
        and link["native_accounting"] == actual
        and path.read_bytes() == body
    )
    portable = tmp_path / "independent-consumer"
    w9.publish_scenario_report(portable, view)
    again = w9.scenario_report(**args(env, register, portable))
    assert (
        variant_result(again, v)["cells"][0]["attempts"][0]["native_accounting"]
        == actual
    )


def test_retained_durations_for_complete_failed_and_served_requests():
    row = {
        "origin": "base",
        "gate": {"status": "failed"},
        "eval_id": 1,
        "n_solves": 2,
        "solve_s": 0.2,
    }

    def call(event, **data):
        return {"event": "w9.e1." + event, "data": data}

    calls = [
        call("start", stage="e1_base", origin="base"),
        call("end", stage="e1_base", eval_id=1, served=False),
        call("start", stage="e1_candidate", origin="init"),
        call("end", stage="e1_candidate", eval_id=1, served=True),
    ]
    full, subtotal = w9._solve_timing(calls, [row])
    assert full["total_e1_rows"] == 1 and full["e1_solve_s"] == subtotal == 0.4
    partial, subtotal = w9._solve_timing(calls[:-1], [row])
    assert (
        partial["e1_solve_s"] is None
        and subtotal == partial["e1_ledger_solve_s"] == 0.4
    )
    assert w9._solve_timing([], [])[0]["e1_solve_s"] == 0
    assert w9._solve_timing([], [], log_observed=False)[0]["e1_solve_s"] is None


@pytest.mark.parametrize("position", ["after_reporting", "before_last_end"])
def test_unfinished_paid_request_cannot_end_with_an_accepted_scientific_row(
    register, tmp_path, position
):
    env = subjects([(1, 1, 1, 1)])
    v = native(register)
    src = native_bundle(tmp_path, env, v, 1, (1, 1, 1, 1), "feasible")
    root = src["root"]
    ctrl = source_document(src)
    ob = json.loads((root / "w9_observation.json").read_bytes())
    log_path = root / "observation.jsonl"
    logs = w9._json_lines(log_path.read_bytes())
    start = {"stage": "e1_verify", "origin": "verify"}
    offset = len(logs)
    if position == "before_last_end":
        offset = max(i for i, r in enumerate(logs) if r["event"] == "w9.e1.end")
    logs.insert(offset, {"event": "w9.e1.start", "data": start})
    body = b"".join(bytes_of(r) + b"\n" for r in logs)
    log_path.write_bytes(body)
    ob["run_log_sha256"] = src["inventory"]["files"]["observation.jsonl"] = (
        hashlib.sha256(body).hexdigest()
    )
    ob["accounting"]["e1_starts"].append(start)
    ob["accounting"]["e1_solve_s"] = None
    (root / "w9_observation.json").write_bytes(bytes_of(ob))
    ctrl["observation_sha256"] = src["inventory"]["observation_sha256"] = hash_obj(ob)
    (root / "w9_controls.json").write_bytes(bytes_of(ctrl))
    src["controls_sha256"] = hash_obj(ctrl)
    terminal = {
        "evidence_version": 2,
        "attempt_id": ctrl["attempt_id"],
        "controls": ctrl,
        "observation": ob,
    }
    (root / "w9_terminal.json").write_bytes(bytes_of(terminal))
    src["inventory"]["files"]["w9_terminal.json"] = hash_obj(terminal)
    path = store_native(tmp_path, register, env, v, 1, (), handoff=src)
    data = json.loads(path.read_bytes())["assessment"]
    assert data["outcome"] == "unassessed" and "unfinished E1 request" in data["reason"]
    assert all(value is None for value in data["values"].values())
    assert data["source"]["accounting"]["e1_solve_s"] is None
    assert data["source"]["accounting"]["e1_ledger_solve_s"] == 0.4


def test_full_study_recost_reuses_exact_final_point_and_target_operands(
    tmp_path, monkeypatch, cs4_workbook, protected_timing_source
):
    from . import test_scenario_observation as plant

    captured = []
    original = w9.e1.evaluator_inputs_sha256

    def capture(**inputs):
        captured.append(deepcopy(inputs))
        return original(**inputs)

    with monkeypatch.context() as build:
        build.setattr(w9.e1, "evaluator_inputs_sha256", capture)
        subject, _, physical, session, world, d1 = plant.make_setup(
            tmp_path,
            monkeypatch,
            cs4_workbook,
            "0.7",
            scoped_costing=True,
            full_study=True,
        )
    (inputs,) = captured
    assert inputs.pop("engine_version") == w9.metrics_engine.FULL_STUDY_VERSION
    config = inputs.pop("engine_configuration_sha256")
    witness = w9.tray_evaluator_inputs(**inputs)
    engine, _, _ = plant.w._engine(
        physical,
        d1,
        subject.manifest,
        subject.settings,
        modelling_register_sha256=subject.register_pin(),
    )
    assert engine.configuration_sha256 == config
    authority = plant.release(
        tmp_path, plant.w.observation_intent(subject, timeouts=plant.reference.TIMEOUTS)
    )
    observed = plant.w.observe_verified_trays(
        subject=subject,
        plan=d1,
        session=session,
        workspace=tmp_path,
        timeouts=plant.reference.TIMEOUTS,
        authority=authority,
        clock=world.clock,
        sleep=world.clock.sleep,
    )
    row = subject.verify_row
    assert row["scale_factor"] == pytest.approx(2.0)
    raw = row["raw"]
    reference = raw["costing_reference"]
    for group, operands in reference.items():
        factor = (
            row["scale_factor"]
            if w9.metrics_engine.costing_read_members()[group][3] == "extensive"
            else 1
        )
        assert raw[group] == {
            name: value * factor if value is not None else None
            for name, value in operands.items()
        }
    before = w9._digest(raw)
    kwargs = dict(
        evidence_dir=tmp_path,
        register=subject.register,
        point=subject.point,
        verify_row=row,
        case_sha256=subject.case.sha256,
        search_id=subject.search_id,
        settings=subject.settings,
        plan=engine._plan,
        stage_readback=plant.host_inventory(observed["root"], authority),
        evaluator_inputs=witness,
    )
    direct = json.loads(w9.assess_tray_efficiency(**kwargs).read_bytes())["assessment"]
    assert direct["outcome"] == "feasible", direct["reason"]
    source = direct["source"]
    assert source["pins"]["scaled_raw"] == before == w9._digest(raw)
    result = source["e2_result"]["e2_breakdown"]
    for key in ("costing_point", "costing_scale_factor", "costing_factors"):
        assert result[key] == row["e2_breakdown"][key]
    assert source["costing_point"] == result["costing_point"]
    assert (
        result["costing_factors"]["R-101"]["volume_bases"]["nominal"][
            "bare_module_MUSD"
        ]
        > 0
    )
    assert w9._historical_tray(direct, row)["outcome"] == "feasible"

    mutations = [
        (("source", "scale_factor"), None),
        (("source", "scale_factor"), True),
        (("point", "scale_factor"), -1),
        (("source", "costing_point", "attempt_id"), "0" * 32),
        (
            ("source", "e2_result", "e2_breakdown", "costing_scale_factor"),
            row["scale_factor"] * 2,
        ),
    ]
    for keys, value in mutations:
        stale = deepcopy(direct)
        target = stale
        for key in keys[:-1]:
            target = target[key]
        target[keys[-1]] = value
        history = w9._historical_tray(stale, row)
        assert history["outcome"] == "unassessed" and history[
            "values"
        ] == dict.fromkeys(w9.UNITS)
    stale_row = deepcopy(row)
    stale_row["raw"]["costing_scale_factor"] = True
    assert w9._historical_tray(direct, stale_row)["outcome"] == "unassessed"


@pytest.mark.parametrize(
    "top, inlet, outlet, drop, nominal, choice, succeeds",
    [
        (255, 2390, 285, 2105, True, "3.0 bar", True),
        (255, 2390, 280, 2110, True, "3.0 bar", False),
        (250, 2390, 280, 2110, True, "3.0 bar", True),
        (250, 2390, 285, 2105, True, "3.0 bar", False),
        (255, 2394, 285, 2109, False, "40 segments per bed", True),
        (255, 2390, 300, 2090, False, "3.0 bar", True),
        (255, 2390, 285, 2105, False, "3.0 bar", False),
        (255, 2390, 285.00000000000006, 2105, True, "3.0 bar", False),
    ],
)
def test_full_study_flash_component_uses_scoped_targets_and_actual_inlet(
    top, inlet, outlet, drop, nominal, choice, succeeds
):
    from sketch2sim.optim.variables import parse_variables

    from .test_cs4_study_controls import catalogue_data, point

    attempt = point(parse_variables(catalogue_data()), p=top)
    original = json.loads(REG.read_bytes())
    variant = next(v for v in w9.scenario_variants(original) if v["choice"] == choice)
    pressures = {"Separator Liquid": inlet, "Flash Gas": outlet, "Liquid Feed": outlet}
    args = (
        attempt,
        variant,
        nominal,
        pressures,
        "Separator Liquid",
        ("Flash Gas", "Liquid Feed"),
        drop,
    )
    if not nominal:
        with pytest.raises(ValueError, match="registered physical alternative"):
            w9._study_flash_check(
                attempt,
                None,
                nominal,
                pressures,
                "Separator Liquid",
                ("Flash Gas", "Liquid Feed"),
                drop,
            )
    if succeeds:
        w9._study_flash_check(*args)
    else:
        with pytest.raises(ValueError, match="full-study flash"):
            w9._study_flash_check(*args)


def test_exact_study_settings_and_one_ulp_settled_flow_do_not_qualify_w9():
    import math

    from sketch2sim.optim import cs4_study_controls as controls
    from sketch2sim.optim.variables import parse_variables

    from .test_cs4_study_controls import Port, catalogue_data, point

    catalogue = parse_variables(catalogue_data())
    attempt = point(catalogue, p=255, q=1 / 16)
    port = Port(attempt)
    command = controls.apply_held(attempt, port)
    assert port.tee.SplitsValue == (15 / 16, 1 / 16)
    port.values[controls.FLOWS[0]] = 15.0
    port.values[controls.FLOWS[1]] = math.nextafter(1.0, math.inf)
    settled = controls.inspect_settled(command, port)
    assert settled.observations[controls.SPLITS].value == (15 / 16, 1 / 16)
    assert settled.quench_fraction_residual == math.ulp(1 / 16)
    assert settled.feed_minus_receiving_kpa is None
    with pytest.raises(ValueError, match="named S5/S7 quench fractions and flows"):
        w9._require_full_study_native(catalogue, attempt.x, attempt.stages)
