"""Stand-in tests of R-S1's probe 26 driver (task 7, P9 on whole cs4, the advising session's cold-seed experiment):
the cold-seed rule on a stand-in flowsheet, the cold run's order around stubbed steps, the reference mode, the distance,
and a refusal of a wrong mode before the marker (no HYSYS)."""

from __future__ import annotations

import hashlib
import importlib.util
import json

import pytest

from tests.optim.r_s1_helpers import ROOT
from tests.optim.test_r_s1_probe23 import FakeSession, Var
from tests.optim.test_r_s1_probe25 import d0_record as d0_base

DRIVER = ROOT / "tools" / "hysys_probes" / "hysys_r_s1_probe26_cold_seed.py"


def load():
    spec = importlib.util.spec_from_file_location("probe26", DRIVER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sha(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def d0_record() -> dict:
    record = d0_base()
    units = record["handle_table"]["units"]
    units["RCY-1"]["inlet"], units["RCY-2"]["inlet"] = "gas-back", "bottoms"
    record["structure_operations"].update({
        "comp-x": {"type": "compressor", "feeds": ["loop-1 est"], "products": ["comp-out"]},
        "mix-x": {"type": "mixerop", "feeds": ["fresh-h", "comp-out", "tol"], "products": ["mix-out"]},
        "drum": {"type": "tankop", "feeds": ["fresh-t", "loop-2 est"], "products": ["suction"]},
    })
    return record


KNOWN = {"fresh-h": (25.0, 2550.0, 300.0, [0.0, 0.95, 0.05, 0.0]), "tol": (25.0, 2580.0, 100.0, [1.0, 0.0, 0.0, 0.0]),
         "fresh-t": (25.0, 190.0, 108.0, [1.0, 0.0, 0.0, 0.0])}


def known_session(record, extra=None):
    def make(log):
        s = FakeSession(log, record)
        streams = s._case.Flowsheet.MaterialStreams
        for name, (T, P, F, x) in {**KNOWN, **(extra or {})}.items():
            obj = streams.Item(name)
            for member, value in (("Temperature", T), ("Pressure", P), ("MolarFlow", F)):
                obj.vars[member] = Var()
                obj.vars[member].v = value
            object.__setattr__(obj, "ComponentMolarFractionValue", list(x))
        return s
    return make


def test_the_cold_seed_rule_walks_to_the_first_known_inlet() -> None:
    driver = load()
    record = d0_record()
    session = known_session(record)(lambda *a: None)
    session.open("stand-in")
    registry = {m["id"]: m["status"] for m in json.loads(
        (ROOT / "sketch2sim" / "optim" / "hysys" / "hysys_com_facts.json").read_text(encoding="utf-8"))["members"]}
    block = driver.MinimalBlock(session, lambda *a: None, registry, 10)
    one = driver.cold_seed(block, record, "RCY-1")
    assert one["path"] == ["comp-x", "mix-x"] and one["source"] == "fresh-h" and one["origin"]["by"] == "rule"
    assert one["values"]["molar_flow_kgmole_h"] == pytest.approx(3.0) and one["values"]["P_kPa"] == 2550.0
    assert one["values"]["composition"] == {"A": 0.0, "B": 0.95, "C": 0.05, "D": 0.0}
    two = driver.cold_seed(block, record, "RCY-2")
    assert two["path"] == ["drum"] and two["source"] == "fresh-t" and two["values"]["molar_flow_kgmole_h"] == pytest.approx(1.08)


def test_the_distance_is_relative_for_flow_and_temperature() -> None:
    driver = load()
    ref = {"RCY-1": {"inlet": {"known": True, "flow": 800.0, "T": 38.0, "x": {"A": 0.6, "B": 0.4}}}}
    got = {"RCY-1": {"inlet": {"known": True, "flow": 808.0, "T": 39.0, "x": {"A": 0.59, "B": 0.41}}}, "RCY-2": {"inlet": {"known": False}}}
    out = driver.distance(ref, got)
    assert out["RCY-1"]["flow_rel"] == pytest.approx(0.01) and out["RCY-1"]["T_rel_K"] == pytest.approx(1.0 / 311.15)
    assert out["RCY-1"]["x_max_abs"] == pytest.approx(0.01) and out["RCY-2"] is None


@pytest.fixture()
def setup(tmp_path):
    driver = load()
    record = d0_record()
    (tmp_path / "d0_record.json").write_text(json.dumps(record), encoding="utf-8")
    d0 = {"path": str(tmp_path / "d0_record.json"), "sha256": sha(tmp_path / "d0_record.json")}
    p9, p9w = tmp_path / "p9", tmp_path / "p9w"
    p9.mkdir()
    p9w.mkdir()
    (p9 / "p9_case.hsc").write_bytes(b"stand-in p9 case")
    (p9w / "p9w_case.hsc").write_bytes(b"stand-in p9w case")
    (p9 / "probe24_record.json").write_text(json.dumps({"exit": 0, "close": {"state": "converged"}, "commit": "x",
                                                         "saved_case": {"sha256": sha(p9 / "p9_case.hsc")}, "d0_record": d0}),
                                            encoding="utf-8")
    (p9w / "probe25_record.json").write_text(json.dumps({
        "exit": 0, "close": {"RCY-1": {"state": "converged"}, "RCY-2": {"state": "converged"}}, "commit": "x",
        "saved_case": {"sha256": sha(p9w / "p9w_case.hsc")}, "d0_record": d0}), encoding="utf-8")
    pairs = []
    for name in ("one.bin", "two.bin"):
        p = tmp_path / name
        p.write_bytes(name.encode())
        pairs.append(f"{p}={sha(p)}")
    common = ["--runs-root", str(tmp_path / "runs"), "--marker", str(tmp_path / "notes" / "HYSYS_IN_USE_R-S1.md"),
              "--protected", *pairs]
    calls: list = []

    def seed(block, d0r, params):
        calls.append(("seed", params["estimates"]))
        block.hold()
        return {"ok": True, "error": None, "result": {"held": True}}

    def close(block, d0r, params):
        calls.append(("close", params["recycle"]))
        return {"ok": True, "error": None, "result": {"state": "converged", "iterations": 9, "max_iterations": 50,
                                                      "columns_converged": {"col": True}, "others": {}}}

    tears = {"gas-back": (38.0, 2390.0, 800.0, [0.0, 0.6, 0.4, 0.0]), "loop-1 est": (38.0, 2390.0, 800.0, [0.0, 0.6, 0.4, 0.0]),
             "bottoms": (147.0, 280.0, 35.0, [0.97, 0.0, 0.0, 0.03]), "loop-2 est": (147.0, 280.0, 35.0, [0.97, 0.0, 0.0, 0.03])}
    driver.HOOKS.update(census=lambda: {"listed": [], "running": [], "unreadable": [], "error": None},
                        session=known_session(record, tears),
                        column_setup=lambda block, d0r, m: {"startup": []},
                        column_run=lambda block, d0r, m: {"startup": {"converged": True}, "final": {"converged": True}},
                        seed=seed, close=close)
    yield driver, common, tmp_path, calls
    driver.HOOKS.clear()


def test_the_reference_mode_reads_only_and_the_cold_run_measures_its_distance(setup) -> None:
    driver, common, tmp, calls = setup
    assert driver.main(["--reference-from", str(tmp / "p9w"), "--run-name", "ref", *common]) == 0 and calls == []
    ref_record = tmp / "runs" / "ref" / "probe26_record.json"
    ref = json.loads(ref_record.read_text(encoding="utf-8"))
    assert ref["mode"] == "reference" and ref["tears_reference"]["RCY-1"]["inlet"]["flow"] == 800.0 and "column" not in ref
    assert driver.main(["--p9-from", str(tmp / "p9"), "--reference-record", str(ref_record), "--run-name", "cold", *common]) == 0
    cold = json.loads((tmp / "runs" / "cold" / "probe26_record.json").read_text(encoding="utf-8"))
    assert calls[0][0] == "seed" and calls[0][1]["RCY-1"]["molar_flow_kgmole_h"] == pytest.approx(3.0)
    assert calls[0][1]["RCY-2"]["P_kPa"] == 190.0 and [c[1] for c in calls[1:]] == ["RCY-1", "RCY-2"]
    assert cold["mode"] == "cold" and cold["cold_seeds"]["RCY-1"]["source"] == "fresh-h"
    assert cold["distance"]["RCY-1"] == {"flow_rel": 0.0, "T_rel_K": 0.0, "x_max_abs": 0.0}
    assert cold["saved_case"]["sha256"] and cold["marker_removed"] is True


def test_neither_or_both_modes_are_refused_before_the_marker(setup) -> None:
    driver, common, tmp, calls = setup
    assert driver.main(["--run-name", "none", *common]) == 2
    assert driver.main(["--p9-from", str(tmp / "p9"), "--reference-from", str(tmp / "p9w"), "--run-name", "both", *common]) == 2
    assert calls == [] and not (tmp / "notes" / "HYSYS_IN_USE_R-S1.md").exists()


def test_a_known_inlet_downstream_of_an_estimate_is_never_a_seed() -> None:
    driver = load()
    record = d0_record()
    record["structure_operations"]["pump-x"] = {"type": "pumpop", "feeds": ["suction"], "products": ["tol"]}
    assert "tol" in driver.downstream_of_estimates(record) and "fresh-h" not in driver.downstream_of_estimates(record)
    session = known_session(record, {"tol": (25.0, 2580.0, 400.0, [1.0, 0.0, 0.0, 0.0])})(lambda *a: None)
    session.open("stand-in")
    registry = {m["id"]: m["status"] for m in json.loads(
        (ROOT / "sketch2sim" / "optim" / "hysys" / "hysys_com_facts.json").read_text(encoding="utf-8"))["members"]}
    block = driver.MinimalBlock(session, lambda *a: None, registry, 10)
    assert driver.cold_seed(block, record, "RCY-1")["source"] == "fresh-h"  # tol has the larger flow but is not cold
    del record["structure_operations"]["mix-x"]
    with pytest.raises(RuntimeError):
        driver.cold_seed(block, record, "RCY-1")


def test_a_recycle_without_a_cold_seed_is_skipped_and_the_other_closed(setup) -> None:
    driver, common, tmp, calls = setup
    record = json.loads((tmp / "d0_record.json").read_text(encoding="utf-8"))
    del record["structure_operations"]["mix-x"]
    (tmp / "d0_record.json").write_text(json.dumps(record), encoding="utf-8")
    p9 = json.loads((tmp / "p9" / "probe24_record.json").read_text(encoding="utf-8"))
    p9["d0_record"]["sha256"] = sha(tmp / "d0_record.json")
    (tmp / "p9" / "probe24_record.json").write_text(json.dumps(p9), encoding="utf-8")
    assert driver.main(["--p9-from", str(tmp / "p9"), "--run-name", "cold", *common]) == 1
    cold = json.loads((tmp / "runs" / "cold" / "probe26_record.json").read_text(encoding="utf-8"))
    assert "RCY-1" in cold["cold_seed_errors"] and cold["close"]["RCY-1"]["tried"] is False
    assert cold["close"]["RCY-2"]["state"] == "converged" and [c[1] for c in calls if c[0] == "close"] == ["RCY-2"]
