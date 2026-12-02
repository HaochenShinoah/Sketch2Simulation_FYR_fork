"""Stand-in tests of R-S1's probe 31 driver (the whole long order of STRUCTURE.md 6.1 through the steps' public
functions): no private call of a step, the order of the parts around stubbed steps, a failed part ends the run, and the
loop test and the cold-seed walk of the general step on the topology of the bench D0 record (no HYSYS).

Bench test: cs4 names stand here (RULES.md rule 22 allows them in bench tests)."""

from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
from types import SimpleNamespace

import pytest

from sketch2sim.optim import recycle_step as rc
from tests.optim import r_s1_helpers as h
from tests.optim.r_s1_helpers import ROOT
from tests.optim.test_r_s1_probe23 import FakeSession, d0_record
from tests.optim.test_recycle_step import (
    ColumnFlowsheet,
    EstimateStream,
    Items,
    Recycle,
    known,
)

DRIVER = ROOT / "tools" / "hysys_probes" / "hysys_r_s1_probe31_long_order.py"


def load():
    spec = importlib.util.spec_from_file_location("probe31", DRIVER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sha(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_the_driver_calls_no_private_function_of_a_step() -> None:
    tree = ast.parse(DRIVER.read_text(encoding="utf-8"))
    steps = {"reaction_step", "recycle_step"}
    private = [f"{node.value.id}.{node.attr}" for node in ast.walk(tree)
               if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id in steps
               and node.attr.startswith("_") and not (node.attr.startswith("__") and node.attr.endswith("__"))]
    imported = [alias.name for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and node.module
                and node.module.endswith(tuple(steps)) for alias in node.names]
    assert private == [] and imported == []


SPLIT = {"without_column": ["RCY-1", "RCY-3"], "through_column": ["RCY-2"], "loops": {}}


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
    states: dict = {}  # the stand-in's Recycle states follow the closures
    monkeypatch.setattr(driver, "downstream_writes", lambda m, d: [])
    monkeypatch.setattr(driver, "tee_write", lambda m, d: [w for w in driver.upstream_writes(m, d) if w["how"] == "splits"][0])
    monkeypatch.setattr(driver, "column_inputs", lambda d, m: [])
    monkeypatch.setattr(driver, "column_converged", lambda block, d: True)
    monkeypatch.setattr(driver, "tear_states", lambda block, d: {})
    monkeypatch.setattr(driver, "recycle_states", lambda block, d: {
        r: {"state": states.get(r, "ignored")} for r in ("RCY-1", "RCY-2", "RCY-3")})
    monkeypatch.setattr(driver, "state_now", lambda block, d, limits: {
        "column_converged": True, "recycles": driver.recycle_states(block, d), "beds": {"bed": {"T_C": 400.0}},
        "bed_volumes": {"bed": {"volume_m3": 1.0}}})

    def seed(block, d0r, params, *, held_by_caller=False):
        calls.append(("seed", sorted(params["estimates"].items()), block.session.held, held_by_caller))
        return {"ok": True, "error": None, "result": {"held": True, "recycles": {
            u: {"cold_seed": {"found": True, "source_stream": "feed", "path": ["u"]}, "written": {}} for u in params["estimates"]}}}

    def close(block, d0r, params):
        calls.append(("close", params["recycle"], block.session.held))
        states[params["recycle"]] = "converged"
        return {"ok": True, "error": None, "result": {"state": "converged", "iterations": 3}}

    def step(block, d0r, rx, params, *, limits, mode="build", max_passes=None):
        calls.append(("step", mode, max_passes, block.session.held))
        bed = {"name": "bed", "solved": True, "met": True, "sizing_met": True, "volume_m3": 1.0, "trials": []}
        return {"ok": True, "error": None, "result": {"mode": mode, "met": True, "sizings_met": True, "settled": True,
                                                      "passes": [], "beds": [bed]}}

    driver.HOOKS.update(
        census=lambda: {"listed": [], "running": [], "unreadable": [], "error": None},
        session=lambda log: FakeSession(log, record), seed=seed, close=close, step=step, split=lambda d: SPLIT,
        column_pressures=lambda block, d0r, m: calls.append(("column_pressures", block.session.held)) or {},
        column_start=lambda block, d0r, m: calls.append(("column_start", block.session.held)) or {"startup": {"converged": True}},
        column_switch=lambda block, d0r, m: calls.append(("column_switch", block.session.held)) or {
            "final": {"converged": True}, "active": ["a", "b"], "final_names": ["b", "a"]})
    yield SimpleNamespace(driver=driver, args=args, tmp=tmp_path, calls=calls, states=states)
    driver.HOOKS.clear()


def test_the_long_order_runs_its_parts_in_order(setup) -> None:
    driver, args, tmp, calls = setup.driver, setup.args, setup.tmp, setup.calls
    assert driver.main(args) == 0
    cold = [(u, "cold_seed") for u in ("RCY-1", "RCY-2", "RCY-3")]
    assert calls == [("column_pressures", True), ("seed", cold, True, True), ("step", "build", None, False),
                     ("column_start", False), ("close", "RCY-1", False), ("close", "RCY-3", False),
                     ("step", "closed_loop", 1, False), ("column_switch", False), ("close", "RCY-2", False),
                     ("step", "closed_loop", None, False)]
    record = json.loads((tmp / "runs" / "z" / "probe31_record.json").read_text(encoding="utf-8"))
    assert [p["part"] for p in record["parts"]] == ["round0", "reaction", "column_start", "open_loop", "recycle:RCY-1",
                                                    "recycle:RCY-3", "reaction_resize", "column_final", "recycle:RCY-2",
                                                    "reaction_closed", "done"]
    assert all(p["passed"] for p in record["parts"]) and record["exit"] == 0 and record["saved_case"]["sha256"]
    assert all(w["ok"] for w in record["round0_writes"]) and not [w for w in record["round0_writes"] if w["member"] == "SplitsValue"]
    assert len(record["round0_splits"]) == 3 and all(w["solver"] == "free" and w["ok"] for w in record["round0_splits"])
    steps = sorted(p.name for p in (tmp / "runs" / "z" / "steps").iterdir())
    assert steps == ["1_recycle.json", "2_reaction.json", "3_recycle.json", "4_recycle.json", "5_reaction.json",
                     "6_recycle.json", "7_reaction.json"]
    assert record["steps_code"]["recycle_step"] and record["closing_order"] == SPLIT
    assert not (tmp / "notes" / "HYSYS_IN_USE_R-S1.md").exists()


def test_a_part_that_fails_its_pass_test_ends_the_run_with_its_name(setup) -> None:
    driver, args, tmp, calls = setup.driver, setup.args, setup.tmp, setup.calls
    original = driver.HOOKS["close"]

    def close(block, d0r, params):
        result = original(block, d0r, params)
        if params["recycle"] == "RCY-3":  # this Recycle stops at its cap
            result["result"]["state"] = setup.states["RCY-3"] = "max_iterations"
        return result

    driver.HOOKS["close"] = close
    assert driver.main(args) == 1
    record = json.loads((tmp / "runs" / "z" / "probe31_record.json").read_text(encoding="utf-8"))
    assert record["failed_part"]["part"] == "recycle:RCY-3" and record["parts"][-1]["passed"] is False
    assert [c for c in calls if c[0] == "column_switch"] == [] and "saved_case" not in record
    assert not (tmp / "notes" / "HYSYS_IN_USE_R-S1.md").exists()


def test_a_split_that_misses_a_recycle_refuses_before_the_marker(setup) -> None:
    driver, args, tmp, calls = setup.driver, setup.args, setup.tmp, setup.calls
    driver.HOOKS["split"] = lambda d: {"without_column": ["RCY-1"], "through_column": [], "loops": {}}
    assert driver.main(args) == 2 and calls == [] and not (tmp / "notes").exists()


# -- the general step on the topology of the bench D0 record (P3-3's d0_record.json, connections only) ----------------

OPS = {
    "Toluene Storage Drum": ("tankop", ["Fresh toluene", "Toluene-rich column-bottoms recycle RCY", "Feed-pump discharge return to storage RCY"], ["Toluene feed-pump suction", "V-101 Vent"]),
    "Toluene Feed Pumps": ("pumpop", ["Toluene feed-pump suction"], ["P-101A/B outlet to tee"]),
    "Tee from P-101AB": ("teeop", ["P-101A/B outlet to tee"], ["Pumped toluene to the combined-feed line", "Feed-pump discharge return to storage"]),
    "Mixer to E-101": ("mixerop", ["Fresh hydrogen joining the feed-preheater inlet line", "Pumped toluene to the combined-feed line", "Compressed recycle gas joining the feed-preheater inlet line"], ["Mixer outlet to E-101"]),
    "Feed Preheater": ("heaterop", ["Mixer outlet to E-101"], ["Preheated combined feed"]),
    "Recycle Gas Compressor": ("compressor", ["High-pressure separator overhead gas to recycle compression RCY"], ["C-101A/B outlet to tee"]),
    "Tee from C-101AB": ("teeop", ["C-101A/B outlet to tee"], ["Compressed recycle gas joining the feed-preheater inlet line", "Compressed recycle gas directly to reactor"]),
    "Reactor Effluent Cooler": ("coolerop", ["Reactor effluent"], ["Cooled reactor effluent"]),
    "High-Pressure Phase Separator": ("flashtank", ["Cooled reactor effluent"], ["High-pressure separator liquid through letdown valve", "V-102 outlet to tee (overhead)"]),
    "Tee from V-102 (overhead)": ("teeop", ["V-102 outlet to tee (overhead)"], ["High-pressure separator overhead gas to recycle compression", "High-pressure separator purge leaving through the combined fuel-gas header with S17 and S19"]),
    "Low-Pressure Phase Separator": ("flashtank", ["High-pressure separator liquid through letdown valve"], ["Low-pressure separator liquid", "Low-pressure separator off-gas leaving through the fuel-gas header"]),
    "Tower Feed Heater": ("heaterop", ["Low-pressure separator liquid"], ["Heated benzene-column feed"]),
    "Benzene Column": ("distillation", ["Heated benzene-column feed"], ["Toluene-rich column-bottoms recycle", "Reflux-drum vent leaving through the fuel-gas header", "Reflux-pump discharge product branch"]),
    "Product Cooler": ("coolerop", ["Reflux-pump discharge product branch"], ["Benzene product"]),
    "Feed Heater": ("heaterop", ["Preheated combined feed"], ["Heated reactor feed"]),
    "R-101 Bed 1": ("pfreactorop", ["Heated reactor feed"], ["R-101 Bed 1 Outlet"]),
    "R-101 Quench Mixer": ("mixerop", ["R-101 Bed 1 Outlet", "Compressed recycle gas directly to reactor"], ["R-101 Bed 2 Inlet"]),
    "R-101 Bed 2": ("pfreactorop", ["R-101 Bed 2 Inlet"], ["Reactor effluent"]),
}
RECYCLES = {"RCY-1": ("High-pressure separator overhead gas to recycle compression", "S8"),
            "RCY-2": ("Toluene-rich column-bottoms recycle", "S11"),
            "RCY-3": ("Feed-pump discharge return to storage", "P-101A/B_to_V-101")}
ORDER = ["Toluene", "Hydrogen", "Methane", "Benzene"]


def bench_topology() -> dict:
    ops = {n: {"type": t, "feeds": f, "products": p} for n, (t, f, p) in OPS.items()}
    units = {}
    for uid, (inlet, tear) in RECYCLES.items():
        ops[uid] = {"type": "recycle", "feeds": [inlet], "products": [f"{inlet} RCY"]}
        units[uid] = {"hysys_name": uid, "type": "recycle", "tear_stream": tear, "inlet": inlet, "estimate": {"hysys_name": f"{inlet} RCY"}}
    return {"component_order": ORDER, "structure_operations": ops, "handle_table": {"units": units},
            "columns": {"T-101": {"hysys_name": "Benzene Column"}},
            "completion": {"tears": [{"stream_id": tear, "recycle_unit": uid} for uid, (_, tear) in RECYCLES.items()]}}


def test_on_the_bench_topology_the_loop_test_gives_the_split_the_bench_named_by_hand() -> None:
    split = rc.closing_order(bench_topology())
    assert split["without_column"] == ["RCY-1", "RCY-3"] and split["through_column"] == ["RCY-2"]
    assert split["loops"]["RCY-2"]["columns"] == ["Benzene Column"]


def test_on_the_bench_topology_the_cold_seeds_copy_the_fresh_feeds() -> None:
    record = bench_topology()
    streams = {s: EstimateStream() for op in record["structure_operations"].values() for s in (*op["feeds"], *op["products"])}
    # invented numbers: only which stream the rule copies is tested; the pumped line is known, and an estimate reaches it
    known(streams["Fresh hydrogen joining the feed-preheater inlet line"], 20.0, 1000.0, 10.0, [0.0, 0.9, 0.1, 0.0])
    known(streams["Fresh toluene"], 20.0, 100.0, 5.0, [1.0, 0.0, 0.0, 0.0])
    known(streams["Pumped toluene to the combined-feed line"], 50.0, 1100.0, 40.0, [1.0, 0.0, 0.0, 0.0])
    ops = {uid: Recycle() for uid in RECYCLES} | {"Benzene Column": SimpleNamespace(ColumnFlowsheet=ColumnFlowsheet())}
    fake = SimpleNamespace(step_case=SimpleNamespace(Flowsheet=SimpleNamespace(Operations=Items(ops), MaterialStreams=Items(streams))),
                           step_held=False, step_releases=0, step_solve=lambda: None)
    seeded = rc.seed(h.FakeBlock(fake), record, {"estimates": {u: rc.COLD_SEED for u in RECYCLES}}, held_by_caller=True)
    assert seeded["ok"], seeded["error"]
    got = {u: (e["cold_seed"]["source_stream"], e["cold_seed"]["path"]) for u, e in seeded["result"]["recycles"].items()}
    assert got == {"RCY-1": ("Fresh hydrogen joining the feed-preheater inlet line", ["Recycle Gas Compressor", "Tee from C-101AB", "Mixer to E-101"]),
                   "RCY-2": ("Fresh toluene", ["Toluene Storage Drum"]), "RCY-3": ("Fresh toluene", ["Toluene Storage Drum"])}
