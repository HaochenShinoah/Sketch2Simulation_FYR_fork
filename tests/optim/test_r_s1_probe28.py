"""Stand-in tests of R-S1's probe 28 driver (try A: the Recycles closed on the column's start-up specifications, the
switch to the final ones after): the order, the beds read at three points, no switch after a failed closure, no closure
after a failed start-up run (no HYSYS)."""

from __future__ import annotations

import importlib.util
import json

import pytest

from tests.optim import r_s1_helpers as h
from tests.optim.r_s1_helpers import ROOT
from tests.optim.test_r_s1_probe26 import known_session
from tests.optim.test_r_s1_probe27 import d0_record, sha

DRIVER = ROOT / "tools" / "hysys_probes" / "hysys_r_s1_probe28_startup_closures.py"


def load():
    spec = importlib.util.spec_from_file_location("probe28", DRIVER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def setup(tmp_path):
    driver = load()
    record = d0_record()
    (tmp_path / "d0_record.json").write_text(json.dumps(record), encoding="utf-8")
    d0 = {"path": str(tmp_path / "d0_record.json"), "sha256": sha(tmp_path / "d0_record.json")}
    p9 = tmp_path / "p9"
    p9.mkdir()
    (p9 / "p9_case.hsc").write_bytes(b"stand-in p9 case")
    (p9 / "probe24_record.json").write_text(json.dumps({"exit": 0, "close": {"state": "converged"}, "commit": "x",
                                                         "saved_case": {"sha256": sha(p9 / "p9_case.hsc")}, "d0_record": d0}),
                                            encoding="utf-8")
    reactions = tmp_path / "reactions.json"
    reactions.write_text(json.dumps({
        "format": "s2s-reactions-1", "case": "x", "version": 1, "reactions": [json.loads(h.reaction().model_dump_json())],
        "limits": [{"id": "lim-1", "quantity": "temperature", "location": {"kind": "unit", "label": "RX-9"},
                    "bound": "max", "value": 655, "unit": "C", "provenance": "lit:an invented book, PDF p. 2"}]}), encoding="utf-8")
    pairs = []
    for name in ("one.bin", "two.bin"):
        p = tmp_path / name
        p.write_bytes(name.encode())
        pairs.append(f"{p}={sha(p)}")
    args = ["--p9-from", str(p9), "--reactions", str(reactions), "--runs-root", str(tmp_path / "runs"), "--run-name", "a",
            "--marker", str(tmp_path / "notes" / "HYSYS_IN_USE_R-S1.md"), "--protected", *pairs]
    calls: list = []
    state = {"startup": True, "close": "converged"}

    def seed(block, d0r, params):
        calls.append(("seed", block.session.held))
        block.hold()
        return {"ok": True, "error": None, "result": {"held": True}}

    def close(block, d0r, params):
        calls.append(("close", params["recycle"]))
        return {"ok": True, "error": None, "result": {"state": state["close"], "iterations": 9, "max_iterations": 50,
                                                      "columns_converged": {"col": True}, "others": {}}}

    driver.HOOKS.update(
        census=lambda: {"listed": [], "running": [], "unreadable": [], "error": None},
        session=known_session(record, {"bed-out": (650.0, 2400.0, 500.0, [0.1, 0.5, 0.3, 0.1])}),
        column_setup=lambda block, d0r, m: calls.append(("column_setup", block.session.held)) or {"startup": []},
        column_startup=lambda block, d0r, m: calls.append(("column_startup", block.session.held)) or {"startup": {"converged": state["startup"]}},
        column_switch=lambda block, d0r, m: calls.append(("column_switch", block.session.held)) or {"final": {"converged": True}},
        seed=seed, close=close)
    yield driver, args, tmp_path, calls, state
    driver.HOOKS.clear()


def test_the_recycles_close_on_the_start_up_set_and_the_switch_comes_after(setup) -> None:
    driver, args, tmp, calls, state = setup
    assert driver.main(args) == 0
    assert calls == [("seed", False), ("column_setup", True), ("column_startup", False), ("close", "RCY-1"),
                     ("close", "RCY-2"), ("column_switch", False)]
    record = json.loads((tmp / "runs" / "a" / "probe28_record.json").read_text(encoding="utf-8"))
    for key in ("beds_open_loop", "beds_after_closures", "beds_after_switch"):
        assert record[key]["bed-a"]["met"] is True
    assert record["switch"]["final"]["converged"] and set(record["recycles_after_switch"]) == {"RCY-1", "RCY-2"}
    assert record["saved_case"]["sha256"]


def test_a_failed_start_up_run_tries_no_closure_and_no_switch(setup) -> None:
    driver, args, tmp, calls, state = setup
    state["startup"] = False
    assert driver.main(args) == 1
    assert [c[0] for c in calls] == ["seed", "column_setup", "column_startup"]
    record = json.loads((tmp / "runs" / "a" / "probe28_record.json").read_text(encoding="utf-8"))
    assert "column_failure" in record and "switch" not in record and "beds_after" in record


def test_a_closure_that_does_not_converge_leaves_the_column_on_its_start_up_set(setup) -> None:
    driver, args, tmp, calls, state = setup
    state["close"] = "max_iterations"
    assert driver.main(args) == 1
    assert ("column_switch", False) not in calls and [c[1] for c in calls if c[0] == "close"] == ["RCY-1", "RCY-2"]
