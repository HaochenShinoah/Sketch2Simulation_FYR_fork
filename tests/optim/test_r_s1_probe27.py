"""Stand-in tests of R-S1's probe 27 driver (task 7, P9 on whole cs4, the cold seeds in the chain's order): the order
seed, downstream writes and column setup under the same hold, release, column, closures; a column that fails on the
cold open loop stops the closures; the beds' outlet check; a cold run without its reactions file is refused (no HYSYS)."""

from __future__ import annotations

import hashlib
import importlib.util
import json

import pytest

from tests.optim import r_s1_helpers as h
from tests.optim.r_s1_helpers import ROOT
from tests.optim.test_r_s1_probe26 import KNOWN, known_session
from tests.optim.test_r_s1_probe26 import d0_record as d0_cold

DRIVER = ROOT / "tools" / "hysys_probes" / "hysys_r_s1_probe27_chain_order.py"


def load():
    spec = importlib.util.spec_from_file_location("probe27", DRIVER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sha(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def d0_record() -> dict:
    record = d0_cold()
    objects = [{"role": "bed_1", "hysys_name": "bed-a", "type": "pfreactorop", "feeds": ["bed-in"], "products": ["bed-out"]}]
    record["completion"]["substitute_units"] = [{"unit_id": "RX-9", "member": "conversion_reactor_as_pfr", "objects": objects}]
    record["structure_operations"]["bed-a"] = {"type": "pfreactorop", "feeds": ["bed-in"], "products": ["bed-out"]}
    return record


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
    args = ["--p9-from", str(p9), "--reactions", str(reactions), "--runs-root", str(tmp_path / "runs"), "--run-name", "chain",
            "--marker", str(tmp_path / "notes" / "HYSYS_IN_USE_R-S1.md"), "--protected", *pairs]
    calls: list = []
    state = {"column": True}

    def seed(block, d0r, params):
        calls.append(("seed", block.session.held))
        block.hold()
        return {"ok": True, "error": None, "result": {"held": True}}

    def column_setup(block, d0r, m):
        calls.append(("column_setup", block.session.held))
        return {"startup": []}

    def column_run(block, d0r, m):
        calls.append(("column_run", block.session.held))
        return {"startup": {"converged": state["column"]}, "final": {"converged": True} if state["column"] else None}

    def close(block, d0r, params):
        calls.append(("close", params["recycle"]))
        return {"ok": True, "error": None, "result": {"state": "converged", "iterations": 9, "max_iterations": 50,
                                                      "columns_converged": {"col": True}, "others": {}}}

    extra = {"bed-out": (650.0, 2400.0, 500.0, [0.1, 0.5, 0.3, 0.1])}
    driver.HOOKS.update(census=lambda: {"listed": [], "running": [], "unreadable": [], "error": None},
                        session=known_session(record, extra), column_setup=column_setup, column_run=column_run,
                        seed=seed, close=close)
    yield driver, args, tmp_path, calls, state
    driver.HOOKS.clear()


def test_the_cold_seeds_come_first_and_the_downstream_writes_share_their_hold(setup) -> None:
    driver, args, tmp, calls, state = setup
    assert driver.main(args) == 0
    assert calls == [("seed", False), ("column_setup", True), ("column_run", False), ("close", "RCY-1"), ("close", "RCY-2")]
    record = json.loads((tmp / "runs" / "chain" / "probe27_record.json").read_text(encoding="utf-8"))
    assert record["cold_seeds"]["RCY-1"]["source"] == "fresh-h" and all(w["ok"] for w in record["downstream_writes"])
    assert record["beds_after"]["bed-a"] == {"outlet": "bed-out", "T_C": 650.0, "met": True,
                                             "limit": {"id": "lim-1", "bound": "max", "value": 655.0, "unit": "C"}}
    assert record["beds_open_loop"]["bed-a"]["met"] is True and record["saved_case"]["sha256"]


def test_a_column_that_fails_on_the_cold_open_loop_stops_the_closures(setup) -> None:
    driver, args, tmp, calls, state = setup
    state["column"] = False
    assert driver.main(args) == 1
    record = json.loads((tmp / "runs" / "chain" / "probe27_record.json").read_text(encoding="utf-8"))
    assert "column_failure" in record and [c for c in calls if c[0] == "close"] == []
    assert record["close"]["RCY-1"]["tried"] is False and record["close"]["RCY-2"]["tried"] is False
    assert "beds_open_loop" in record and "saved_case" not in record


def test_a_cold_run_without_its_reactions_file_is_refused(setup) -> None:
    driver, args, tmp, calls, state = setup
    i = args.index("--reactions")
    assert driver.main(args[:i] + args[i + 2:]) == 2 and calls == []
    assert not (tmp / "notes" / "HYSYS_IN_USE_R-S1.md").exists()


def test_the_stand_in_known_streams_are_the_feeds() -> None:
    assert set(KNOWN) == {"fresh-h", "tol", "fresh-t"}
