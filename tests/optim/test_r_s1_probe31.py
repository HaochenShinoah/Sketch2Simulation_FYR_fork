"""Stand-in tests of R-S1's probe 31 driver (the whole long order of STRUCTURE.md 6.1 through the steps' public
functions): no private call of a step, the order of the parts around stubbed steps, each pass test, the refusals before
the marker, and the loop test and the cold-seed walk of the general step on the topology of the bench D0 record (no
HYSYS).

Bench test: cs4 names stand here (RULES.md rule 22 allows them in bench tests)."""

from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
from pathlib import Path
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
STEPS = ("reaction_step", "recycle_step")


def load():
    spec = importlib.util.spec_from_file_location("probe31", DRIVER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sha(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def private_uses(path: Path) -> list[str]:
    """Every use of a step module's private name in a driver: through any alias the module is bound to (``import
    ... as rs``, ``from sketch2sim.optim import reaction_step as rs``), by attribute or by ``getattr``; and any private
    name imported from a step module."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    aliases: set[str] = set()
    found: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            for alias in node.names:
                if alias.name in STEPS:
                    aliases.add(alias.asname or alias.name)
                if node.module.split(".")[-1] in STEPS and alias.name.startswith("_"):
                    found.append(f"from {node.module} import {alias.name}")
        elif isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[-1] in STEPS:
                    aliases.add(alias.asname or alias.name.split(".")[0])

    def private(name: str) -> bool:
        return name.startswith("_") and not (name.startswith("__") and name.endswith("__"))

    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id in aliases and private(node.attr):
            found.append(f"{node.value.id}.{node.attr}")
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "getattr" and len(node.args) >= 2
                and isinstance(node.args[0], ast.Name) and node.args[0].id in aliases
                and isinstance(node.args[1], ast.Constant) and isinstance(node.args[1].value, str) and private(node.args[1].value)):
            found.append(f"getattr({node.args[0].id}, {node.args[1].value!r})")
    return found


def test_the_driver_calls_no_private_function_of_a_step() -> None:
    assert private_uses(DRIVER) == []
    # the check finds the pattern this driver removed: probe 30c's resize called the step's internals through an alias
    earlier = private_uses(ROOT / "tools" / "hysys_probes" / "hysys_r_s1_probe30c_composition.py")
    assert {"rs._Steps", "rs._size", "rs._target", "rs._known", "rs._number", "reaction_step._number"} <= set(earlier)


SPLIT = {"without_column": ["RCY-1", "RCY-3"], "through_column": ["RCY-2"], "loops": {}}
LIMIT = {"id": "lim-1", "quantity": "temperature", "location": {"kind": "unit", "label": "RX-9"}, "bound": "max",
         "value": 400.0, "unit": "C"}


def stand_in_record() -> dict:
    """Probe 23's stand-in D0 record with one plug-flow bed of the invented reaction's reactor and its species."""
    record = d0_record()
    record["component_order"] = [*record["component_order"], *h.ORDER]
    record["completion"]["substitute_units"] = [{"unit_id": "RX-9", "member": "conversion_reactor_as_pfr", "objects": [
        {"role": "bed_1", "hysys_name": "bed-a", "type": "pfreactorop", "feeds": ["hot"], "products": ["bed-out"]}]}]
    return record


@pytest.fixture()
def setup(tmp_path, monkeypatch):
    driver = load()
    record = stand_in_record()
    d0 = tmp_path / "d0run" / "d0" / "x"
    d0.mkdir(parents=True)
    (d0 / "d0_record.json").write_text(json.dumps(record), encoding="utf-8")
    (d0 / "completed.hsc").write_bytes(b"stand-in case")
    reactions = tmp_path / "reactions.json"
    reactions.write_text(json.dumps({"format": "s2s-reactions-1", "case": "x", "version": 1,
                                     "reactions": [json.loads(h.reaction().model_dump_json())], "limits": [LIMIT]}), encoding="utf-8")
    pairs = []
    for name in ("one.bin", "two.bin"):
        p = tmp_path / name
        p.write_bytes(name.encode())
        pairs.append(f"{p}={sha(p)}")
    args = ["--d0-from", str(tmp_path / "d0run"), "--reactions", str(reactions), "--reactions-sha256", sha(reactions),
            "--runs-root", str(tmp_path / "runs"), "--run-name", "z", "--marker", str(tmp_path / "notes" / "HYSYS_IN_USE_R-S1.md"),
            "--protected", *pairs]
    calls: list = []
    states: dict = {}  # the stand-in's Recycle states follow the closures
    split_held: list = []  # the solver's state at each tee split's write
    steps: dict = {}  # (mode, max_passes) -> a result that replaces the passing one
    original_write = driver.apply_write

    def apply_write(block, w, tol=1e-6):
        if w["how"] == "splits":
            split_held.append(block.session.held)
        return original_write(block, w, tol)

    monkeypatch.setattr(driver, "apply_write", apply_write)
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
        return steps.get((mode, max_passes)) or {"ok": True, "error": None, "result": {
            "mode": mode, "met": True, "sizings_met": True, "settled": True, "passes": [], "beds": [bed]}}

    driver.HOOKS.update(
        census=lambda: {"listed": [], "running": [], "unreadable": [], "error": None},
        session=lambda log: FakeSession(log, record), seed=seed, close=close, step=step, split=lambda d: SPLIT,
        column_check=lambda block, d0r: {"ok": True, "converged": True, "degrees_of_freedom": 0, "products_known": True},
        column_pressures=lambda block, d0r, m: calls.append(("column_pressures", block.session.held)) or {},
        column_start=lambda block, d0r, m: calls.append(("column_start", block.session.held)) or {"startup": {"converged": True}},
        column_switch=lambda block, d0r, m: calls.append(("column_switch", block.session.held)) or {
            "final": {"converged": True}, "active": ["a", "b"], "final_names": ["b", "a"]})
    yield SimpleNamespace(driver=driver, args=args, tmp=tmp_path, calls=calls, states=states, split_held=split_held,
                          steps=steps, reactions=reactions)
    driver.HOOKS.clear()


def read_record(tmp) -> dict:
    return json.loads((tmp / "runs" / "z" / "probe31_record.json").read_text(encoding="utf-8"))


def test_the_long_order_runs_its_parts_in_order(setup) -> None:
    driver, args, tmp, calls = setup.driver, setup.args, setup.tmp, setup.calls
    assert driver.main(args) == 0
    cold = [(u, "cold_seed") for u in ("RCY-1", "RCY-2", "RCY-3")]
    assert calls == [("column_pressures", True), ("seed", cold, True, True), ("step", "build", None, False),
                     ("column_start", False), ("close", "RCY-1", False), ("close", "RCY-3", False),
                     ("step", "closed_loop", 1, False), ("column_switch", False), ("close", "RCY-2", False),
                     ("step", "closed_loop", None, False)]
    record = read_record(tmp)
    assert [p["part"] for p in record["parts"]] == ["round0", "reaction", "column_start", "open_loop", "recycle:RCY-1",
                                                    "recycle:RCY-3", "reaction_resize", "column_final", "recycle:RCY-2",
                                                    "reaction_closed", "done"]
    assert all(p["passed"] for p in record["parts"]) and record["exit"] == 0 and record["saved_case"]["sha256"]
    assert "failed_part" not in record and record["held_at_quit"] is False
    assert all(w["ok"] for w in record["round0_writes"]) and not [w for w in record["round0_writes"] if w["member"] == "SplitsValue"]
    assert len(record["round0_splits"]) == 3 and all(w["ok"] for w in record["round0_splits"])
    assert setup.split_held == [False, False, False]  # every split written with the solver free, after the release
    steps = sorted(p.name for p in (tmp / "runs" / "z" / "steps").iterdir())
    assert steps == ["1_recycle.json", "2_reaction.json", "3_recycle.json", "4_recycle.json", "5_reaction.json",
                     "6_recycle.json", "7_reaction.json"]
    assert record["steps_code"]["recycle_step"] and record["closing_order"] == SPLIT
    assert not (tmp / "notes" / "HYSYS_IN_USE_R-S1.md").exists()


def _not(mode, max_passes, **result):
    bed = {"name": "bed", "solved": True, "met": True, "sizing_met": True, "volume_m3": 1.0, "trials": []}
    base = {"mode": mode, "met": True, "sizings_met": True, "settled": True, "passes": [], "beds": [bed]}
    ok = result.pop("ok", True)
    return {"ok": ok, "error": None, "result": {**base, **result}}


@pytest.mark.parametrize(("case", "part"), [
    ("seed_not_found", "round0"), ("build_not_met", "reaction"), ("column_check", "column_start"),
    ("not_ignored", "open_loop"), ("cap", "recycle:RCY-3"), ("one_pass_not_met", "reaction_resize"),
    ("final_set", "column_final"), ("closed_not_met", "reaction_closed"), ("raises", "column_start"),
])
def test_each_pass_test_ends_the_run_at_its_part(setup, case, part) -> None:
    driver, args, tmp = setup.driver, setup.args, setup.tmp
    hooks = driver.HOOKS
    if case == "seed_not_found":
        seed = hooks["seed"]

        def lost(block, d0r, params, **kw):
            out = seed(block, d0r, params, **kw)
            out["result"]["recycles"]["RCY-2"]["cold_seed"]["found"] = False
            return out

        hooks["seed"] = lost
    elif case == "build_not_met":
        setup.steps[("build", None)] = _not("build", None, ok=False, met=False)
    elif case == "column_check":
        hooks["column_check"] = lambda block, d0r: {"ok": False, "converged": True, "degrees_of_freedom": 1}
    elif case == "not_ignored":
        setup.states["RCY-2"] = "converged"
    elif case == "cap":
        close = hooks["close"]

        def capped(block, d0r, params):
            out = close(block, d0r, params)
            if params["recycle"] == "RCY-3":
                out["result"]["state"] = setup.states["RCY-3"] = "max_iterations"
            return out

        hooks["close"] = capped
    elif case == "one_pass_not_met":
        setup.steps[("closed_loop", 1)] = _not("closed_loop", 1, ok=False, met=False, sizings_met=False)
    elif case == "final_set":
        hooks["column_switch"] = lambda block, d0r, m: {"final": {"converged": True}, "active": ["a"], "final_names": ["a", "b"]}
    elif case == "closed_not_met":
        setup.steps[("closed_loop", None)] = _not("closed_loop", None, ok=False, met=False)
    elif case == "raises":
        def broken(block, d0r, m):
            raise RuntimeError("a column write did not read back")

        hooks["column_start"] = broken
    assert driver.main(args) == 1
    record = read_record(tmp)
    assert record["failed_part"]["part"] == part and record["parts"][-1] == {**record["parts"][-1], "part": part, "passed": False}
    assert isinstance(record["parts"][-1]["test"], dict) and "saved_case" not in record
    assert not (tmp / "notes" / "HYSYS_IN_USE_R-S1.md").exists()


def test_part_6_reads_each_beds_own_sizing_not_the_end_snapshot(setup) -> None:
    setup.steps[("closed_loop", 1)] = _not("closed_loop", 1, ok=False, met=False, settled=False)  # sizings_met stays true
    assert setup.driver.main(setup.args) == 0
    record = read_record(setup.tmp)
    assert next(p for p in record["parts"] if p["part"] == "reaction_resize")["passed"] is True


@pytest.mark.parametrize("case", ["split", "no_limit", "sha", "row", "marker"])
def test_refusals_come_before_the_marker(setup, monkeypatch, case) -> None:
    driver, args, tmp, calls = setup.driver, list(setup.args), setup.tmp, setup.calls
    if case == "split":
        driver.HOOKS["split"] = lambda d: {"without_column": ["RCY-1"], "through_column": [], "loops": {}}
    elif case == "no_limit":
        data = json.loads(setup.reactions.read_text(encoding="utf-8"))
        data["limits"] = []
        setup.reactions.write_text(json.dumps(data), encoding="utf-8")
        args[args.index("--reactions-sha256") + 1] = sha(setup.reactions)
    elif case == "sha":
        args[args.index("--reactions-sha256") + 1] = "0" * 64
    elif case == "row":
        rows = rc.load_defaults()
        bad = {**rows, "RECYCLE-SEED-FRACTION": {**rows["RECYCLE-SEED-FRACTION"], "value": "0"}}
        monkeypatch.setattr(rc, "load_defaults", lambda *a, **k: bad)
    elif case == "marker":
        (tmp / "notes").mkdir()
        (tmp / "notes" / "HYSYS_IN_USE_A-S1.md").write_text("another stream", encoding="utf-8")
    assert driver.main(args) == 2 and calls == [] and not (tmp / "runs" / "z").exists()
    assert not (tmp / "notes" / "HYSYS_IN_USE_R-S1.md").exists()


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
