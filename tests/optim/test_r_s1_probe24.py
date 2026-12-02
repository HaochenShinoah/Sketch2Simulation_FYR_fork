"""Stand-in tests of R-S1's probe 24 driver (task 7, part P9): its inputs, the light gate, the bench estimate read
from the case, and the order seed, release, close around stubbed steps (no HYSYS)."""

from __future__ import annotations

import hashlib
import importlib.util
import json

import pytest

from tests.optim.r_s1_helpers import ROOT
from tests.optim.test_r_s1_probe23 import FakeSession, Var

DRIVER = ROOT / "tools" / "hysys_probes" / "hysys_r_s1_probe24_recycle.py"


def load():
    spec = importlib.util.spec_from_file_location("probe24", DRIVER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sha(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def d0_record() -> dict:
    return {"component_order": ["A", "B", "C", "D"],
            "handle_table": {"units": {"P-101A/B": {"hysys_name": "pump", "type": "pumpop"},
                                       "RCY-3": {"hysys_name": "loop", "type": "recycle", "estimate": {"hysys_name": "loop est"}}}},
            "structure_operations": {"pump": {"type": "pumpop", "feeds": ["suction"], "products": ["pump-out"]}},
            "columns": {}}


def p7_record(tmp_path, exit_code: int = 0) -> None:
    p7, d0 = tmp_path / "p7", tmp_path / "d0_record.json"
    (p7 / "probe23c_record.json").write_text(json.dumps({
        "exit": exit_code, "step": {"ok": exit_code == 0}, "commit": "stand-in",
        "saved_case": {"sha256": sha(p7 / "p7_case.hsc")}, "d0_record": {"path": str(d0), "sha256": sha(d0)}}), encoding="utf-8")


@pytest.fixture()
def setup(tmp_path):
    driver = load()
    record = d0_record()
    (tmp_path / "d0_record.json").write_text(json.dumps(record), encoding="utf-8")
    (tmp_path / "p7").mkdir()
    (tmp_path / "p7" / "p7_case.hsc").write_bytes(b"stand-in p7 case")
    p7_record(tmp_path)
    pairs = []
    for name in ("one.bin", "two.bin"):
        p = tmp_path / name
        p.write_bytes(name.encode())
        pairs.append(f"{p}={sha(p)}")
    args = ["--p7-from", str(tmp_path / "p7"), "--runs-root", str(tmp_path / "runs"), "--run-name", "c_r-s1_p9_test",
            "--marker", str(tmp_path / "notes" / "HYSYS_IN_USE_R-S1.md"), "--protected", *pairs]
    registry = {m["id"]: m["status"] for m in json.loads(
        (ROOT / "sketch2sim" / "optim" / "hysys" / "hysys_com_facts.json").read_text(encoding="utf-8"))["members"]}
    calls: list = []
    state = {"close": "converged"}

    def session(log):
        s = FakeSession(log, record)
        streams = s._case.Flowsheet.MaterialStreams
        out, suction = streams.Item("pump-out"), streams.Item("suction")
        out.vars["Temperature"], out.vars["Pressure"] = Var(), Var()
        out.vars["Temperature"].v, out.vars["Pressure"].v = 30.0, 500.0
        object.__setattr__(suction, "ComponentMolarFractionValue", [0.5, 0.3, 0.2, 0.0])
        return s

    def seed(block, d0r, params):
        calls.append(("seed", params, block.session.held))
        block.hold()
        return {"ok": True, "error": None, "result": {"held": True}}

    def close(block, d0r, params):
        calls.append(("close", params, block.session.held))
        return {"ok": True, "error": None, "result": {"state": state["close"], "iterations": 3, "max_iterations": 10,
                                                      "columns_converged": {}, "others": {}}}

    driver.HOOKS.update(census=lambda: {"listed": [], "running": [], "unreadable": [], "error": None},
                        session=session, registry=registry, seed=seed, close=close)
    yield driver, args, tmp_path, calls, state
    driver.HOOKS.clear()


def test_a_full_try_on_stand_ins_seeds_releases_and_closes(setup) -> None:
    driver, args, tmp, calls, state = setup
    assert driver.main(args) == 0
    run = tmp / "runs" / "c_r-s1_p9_test"
    record = json.loads((run / "probe24_record.json").read_text(encoding="utf-8"))
    values = {"T_C": 30.0, "P_kPa": 500.0, "molar_flow_kgmole_h": 0.0, "composition": {"A": 0.5, "B": 0.3, "C": 0.2, "D": 0.0}}
    assert record["estimate"]["values"] == values and record["estimate"]["origin"]["by"] == "allowed"
    assert calls == [("seed", {"estimates": {"RCY-3": values}}, False), ("close", {"recycle": "RCY-3"}, False)]
    assert record["open_loop_release"] is not None and record["close"]["state"] == "converged"
    assert (run / "steps" / "1_recycle.json").exists() and (run / "steps" / "2_recycle.json").exists()
    assert record["saved_case"]["sha256"] and record["marker_removed"] is True
    assert not (tmp / "notes" / "HYSYS_IN_USE_R-S1.md").exists()


def test_a_p7_try_that_did_not_pass_is_refused_before_the_marker(setup) -> None:
    driver, args, tmp, calls, state = setup
    p7_record(tmp, exit_code=1)
    assert driver.main(args) == 2 and calls == []
    assert not (tmp / "notes" / "HYSYS_IN_USE_R-S1.md").exists() and not (tmp / "runs" / "c_r-s1_p9_test").exists()


def test_a_running_hysys_refuses_and_removes_the_marker(setup) -> None:
    driver, args, tmp, calls, state = setup
    driver.HOOKS["census"] = lambda: {"listed": [9], "running": [9], "unreadable": [], "error": None}
    assert driver.main(args) == 2 and calls == []
    assert not (tmp / "notes" / "HYSYS_IN_USE_R-S1.md").exists()


def test_a_recycle_that_does_not_converge_exits_1_and_saves_no_case(setup) -> None:
    driver, args, tmp, calls, state = setup
    state["close"] = "max_iterations"
    assert driver.main(args) == 1
    record = json.loads((tmp / "runs" / "c_r-s1_p9_test" / "probe24_record.json").read_text(encoding="utf-8"))
    assert record["close"]["state"] == "max_iterations" and "saved_case" not in record and record["marker_removed"] is True
