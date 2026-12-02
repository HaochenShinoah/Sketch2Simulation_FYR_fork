"""Stand-in tests of R-S1's probe 29 driver (the whole order from cold: the loop without a column closed on the start-up
set, the switch, then the loop through the column): the order, the snapshots, and no closure through the column when
the final set does not converge (no HYSYS)."""

from __future__ import annotations

import importlib.util
import json
from types import SimpleNamespace

import pytest

from tests.optim import r_s1_helpers as h
from tests.optim.r_s1_helpers import ROOT
from tests.optim.test_r_s1_probe26 import known_session
from tests.optim.test_r_s1_probe27 import d0_record, sha

DRIVER = ROOT / "tools" / "hysys_probes" / "hysys_r_s1_probe29_switch_between.py"


def load():
    spec = importlib.util.spec_from_file_location("probe29", DRIVER)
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
    args = ["--p9-from", str(p9), "--reactions", str(reactions), "--runs-root", str(tmp_path / "runs"), "--run-name", "e",
            "--marker", str(tmp_path / "notes" / "HYSYS_IN_USE_R-S1.md"), "--protected", *pairs]
    calls: list = []
    state = {"final": True}

    def session(log):
        s = known_session(record, {"bed-out": (650.0, 2400.0, 500.0, [0.1, 0.5, 0.3, 0.1])})(log)
        s._case.Flowsheet.Operations.items["col"] = SimpleNamespace(ColumnFlowsheet=SimpleNamespace(CfsConverged=True))
        return s

    def seed(block, d0r, params):
        calls.append(("seed", block.session.held))
        block.hold()
        return {"ok": True, "error": None, "result": {"held": True}}

    def close(block, d0r, params):
        calls.append(("close", params["recycle"]))
        return {"ok": True, "error": None, "result": {"state": "converged", "iterations": 9, "max_iterations": 50,
                                                      "columns_converged": {"col": True}, "others": {}}}

    driver.HOOKS.update(
        census=lambda: {"listed": [], "running": [], "unreadable": [], "error": None}, session=session,
        column_setup=lambda block, d0r, m: calls.append(("column_setup", block.session.held)) or {"startup": []},
        column_startup=lambda block, d0r, m: calls.append(("column_startup", block.session.held)) or {"startup": {"converged": True}},
        column_switch=lambda block, d0r, m: calls.append(("column_switch", block.session.held)) or {"final": {"converged": state["final"]}},
        seed=seed, close=close)
    yield driver, args, tmp_path, calls, state
    driver.HOOKS.clear()


def test_the_whole_order_from_cold_with_a_snapshot_after_each_step(setup) -> None:
    driver, args, tmp, calls, state = setup
    assert driver.main(args) == 0
    assert calls == [("seed", False), ("column_setup", True), ("column_startup", False), ("close", "RCY-1"),
                     ("column_switch", False), ("close", "RCY-2")]
    record = json.loads((tmp / "runs" / "e" / "probe29_record.json").read_text(encoding="utf-8"))
    assert list(record["snapshots"]) == ["after_startup", "after_close_RCY-1", "after_switch", "after_close_RCY-2", "end"]
    assert record["snapshots"]["end"]["column_converged"] is True and record["beds_over_limit_at_end"] == []
    assert record["saved_case"]["sha256"]


def test_a_final_set_that_does_not_converge_leaves_the_loop_through_the_column_open(setup) -> None:
    driver, args, tmp, calls, state = setup
    state["final"] = False
    assert driver.main(args) == 1
    assert [c[1] for c in calls if c[0] == "close"] == ["RCY-1"]
    record = json.loads((tmp / "runs" / "e" / "probe29_record.json").read_text(encoding="utf-8"))
    assert record["close"]["RCY-2"]["tried"] is False and "after_switch" in record["snapshots"]
