"""Stand-in tests of R-S1's probe 30c driver (probe 30b with the outer pass of the closed-loop sizing): the upstream writes without tear
estimates, and the order of the whole run around stubbed steps (no HYSYS)."""

from __future__ import annotations

import hashlib
import importlib.util
import json
from types import SimpleNamespace

import pytest

from tests.optim import r_s1_helpers as h
from tests.optim.r_s1_helpers import ROOT
from tests.optim.test_r_s1_probe23 import FakeSession, d0_record

DRIVER = ROOT / "tools" / "hysys_probes" / "hysys_r_s1_probe30c_composition.py"


def load():
    spec = importlib.util.spec_from_file_location("probe30c", DRIVER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sha(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def manifest() -> dict:
    return json.loads((ROOT / "tools" / "hysys_probes" / "results" / "probe22_bench_manifest_p1_names.json").read_text(encoding="utf-8"))


def test_the_upstream_writes_hold_no_tear_estimate_and_one_allowed_split() -> None:
    driver = load()
    writes = driver.upstream_writes(manifest(), d0_record())
    assert not [w for w in writes if w["name"].endswith(" est")]
    allowed = [w for w in writes if w["how"] == "splits" and w["origin"].get("by") == "allowed"]
    assert len(allowed) == 1 and allowed[0]["value"]["back"] == pytest.approx(1e-6)


@pytest.fixture()
def setup(tmp_path, monkeypatch):
    driver = load()
    record = d0_record()
    d0 = tmp_path / "d0run" / "d0" / "x"
    d0.mkdir(parents=True)
    (d0 / "d0_record.json").write_text(json.dumps(record), encoding="utf-8")
    (d0 / "completed.hsc").write_bytes(b"stand-in case")
    reactions = tmp_path / "reactions.json"
    reactions.write_text(json.dumps({"format": "s2s-reactions-1", "case": "x", "version": 1,
                                     "reactions": [json.loads(h.reaction().model_dump_json())], "limits": []}), encoding="utf-8")
    pairs = []
    for name in ("one.bin", "two.bin"):
        p = tmp_path / name
        p.write_bytes(name.encode())
        pairs.append(f"{p}={sha(p)}")
    args = ["--d0-from", str(tmp_path / "d0run"), "--reactions", str(reactions), "--runs-root", str(tmp_path / "runs"),
            "--run-name", "z", "--marker", str(tmp_path / "notes" / "HYSYS_IN_USE_R-S1.md"), "--protected", *pairs]
    calls: list = []
    cf = SimpleNamespace(CfsConverged=True)
    monkeypatch.setattr(driver, "downstream_writes", lambda m, d: [])
    monkeypatch.setattr(driver, "tee_write", lambda m, d: [w for w in driver.upstream_writes(m, d) if w["how"] == "splits"][0])
    monkeypatch.setattr(driver, "column_inputs", lambda d, m: [])
    monkeypatch.setattr(driver, "cold_seed", lambda block, d, rcy: calls.append(("cold_seed", rcy)) or {"values": {"T_C": 25.0}})
    monkeypatch.setattr(driver, "state_now", lambda block, d, limits: {"beds": {}, "bed_volumes": {}})
    monkeypatch.setattr(driver, "_column", lambda block, d: ({}, "col", cf))
    monkeypatch.setattr(driver, "tear_states", lambda block, d: {})
    monkeypatch.setattr(driver, "recycle_states", lambda block, d: {r: {"state": "converged"} for r in driver.CLOSE_ORDER})

    def seed(block, d0r, params):
        calls.append(("seed", sorted(params["estimates"]), block.session.held))
        return {"ok": True, "error": None, "result": {"held": True}}

    def close(block, d0r, params):
        calls.append(("close", params["recycle"]))
        return {"ok": True, "error": None, "result": {"state": "converged", "iterations": 3}}

    driver.HOOKS.update(
        census=lambda: {"listed": [], "running": [], "unreadable": [], "error": None},
        session=lambda log: FakeSession(log, record), seed=seed, close=close,
        step=lambda block, d0r, rx, params, limits: calls.append(("step", block.session.held)) or {"ok": True, "result": {"met": True, "beds": []}},
        resize=lambda block, d0r, rx, limits: calls.append(("resize", block.session.held)) or {"met": True, "beds": []},
        column_setup=lambda block, d0r, m: calls.append(("column_setup", block.session.held)) or {},
        column_startup=lambda block, d0r, m: calls.append(("column_startup", block.session.held)) or {"startup": {"converged": True}},
        column_switch=lambda block, d0r, m: calls.append(("column_switch", block.session.held)) or {"final": {"converged": True}})
    yield driver, args, tmp_path, calls
    driver.HOOKS.clear()


def test_the_composition_runs_in_the_order_the_tries_support(setup) -> None:
    driver, args, tmp, calls = setup
    assert driver.main(args) == 0
    assert calls == [("cold_seed", "RCY-1"), ("cold_seed", "RCY-2"), ("cold_seed", "RCY-3"),
                     ("seed", ["RCY-1", "RCY-2", "RCY-3"], True), ("step", False), ("column_setup", True),
                     ("column_startup", False), ("close", "RCY-1"), ("close", "RCY-3"), ("resize", False),
                     ("column_switch", False), ("close", "RCY-2"), ("resize", False)]
    record = json.loads((tmp / "runs" / "z" / "probe30c_record.json").read_text(encoding="utf-8"))
    assert all(w["ok"] for w in record["upstream_writes"]) and record["pump_tee"]["solver"] == "free"
    assert record["check"]["column_converged"] is True and record["saved_case"]["sha256"]


def _bed(T):
    return {"bed-a": {"T_C": T, "met": T <= 655.0, "limit": {"id": "lim", "bound": "max", "value": 655.0, "unit": "C"}}}


def test_the_outer_pass_repeats_until_no_bed_is_off_and_the_exit_follows_the_end(setup, monkeypatch) -> None:
    driver, args, tmp, calls = setup
    # off (660 C) only when read right after the first outer pass (the second sizing of the run)
    monkeypatch.setattr(driver, "state_now", lambda block, d, limits: {
        "beds": _bed(660.0 if [c[0] for c in calls].count("resize") == 2 else 654.2), "bed_volumes": {}})
    assert driver.main(args) == 0
    record = json.loads((tmp / "runs" / "z" / "probe30c_record.json").read_text(encoding="utf-8"))
    assert [c[0] for c in calls].count("resize") == 3  # the sizing before the switch, then two outer passes
    assert len(record["outer_passes"]) == 2 and record["outer_passes"][0]["off"] == ["bed-a"] and record["resize"]["settled"]


def test_a_bed_that_stays_off_ends_after_the_last_pass_with_a_reason(setup, monkeypatch) -> None:
    driver, args, tmp, calls = setup
    monkeypatch.setattr(driver, "state_now", lambda block, d, limits: {"beds": _bed(660.0), "bed_volumes": {}})
    assert driver.main(args) == 1
    record = json.loads((tmp / "runs" / "z" / "probe30c_record.json").read_text(encoding="utf-8"))
    assert len(record["outer_passes"]) == driver.MAX_PASSES and record["resize"]["settled"] is False
    assert record["exit_reason"]["beds_met"] == {"bed-a": False}
