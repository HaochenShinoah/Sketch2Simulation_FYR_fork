"""Stand-in tests of R-S1's probe 25 driver (task 7, P9 on whole cs4): the downstream bench writes, the tee and the
tear estimates by code; the column by D1's order on a stand-in column; the order of the whole try around stubbed
steps; the column road closed (only RCY-1); a refusal before the marker (no HYSYS)."""

from __future__ import annotations

import hashlib
import importlib.util
import json
from types import SimpleNamespace

import pytest

from tests.optim.r_s1_helpers import ROOT
from tests.optim.test_r_s1_probe23 import FakeSession, Var

DRIVER = ROOT / "tools" / "hysys_probes" / "hysys_r_s1_probe25_whole_loop.py"
MANIFEST = ROOT / "tools" / "hysys_probes" / "results" / "probe22_bench_manifest_p1_names.json"


def load():
    spec = importlib.util.spec_from_file_location("probe25", DRIVER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def sha(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def d0_record() -> dict:
    u = lambda n, t: {"hysys_name": n, "type": t}  # noqa: E731
    rcy = lambda n: {"hysys_name": n, "type": "recycle", "estimate": {"hysys_name": f"{n} est"}}  # noqa: E731
    est = {"T": 38.0, "P": 2390.0, "unit_T": "C", "unit_P": "kPa", "molar_flow": 800.0, "composition": {"A": 0.5, "B": 0.5}}
    return {
        "component_order": ["A", "B", "C", "D"],
        "handle_table": {
            "units": {"E-102": u("cooler-a", "coolerop"), "V-102": u("flash-hp", "flashtank"), "V-103": u("flash-lp", "flashtank"),
                      "E-103": u("heater-c", "heaterop"), "E-105": u("cooler-p", "coolerop"),
                      "TEE_FROM_V-102_OVERHEAD": u("tee-o", "teeop"), "T-101": u("col", "distillation"),
                      "RCY-1": rcy("loop-1"), "RCY-2": rcy("loop-2"), "RCY-3": rcy("loop-3")},
            "streams": {"S8": {"hysys_name": "gas-back"}, "S16": {"hysys_name": "purge"}},
        },
        "structure_operations": {
            "cooler-a": {"type": "coolerop", "feeds": ["hot"], "products": ["cooled"]},
            "flash-hp": {"type": "flashtank", "feeds": ["cooled"], "products": ["liq", "gas"]},
            "flash-lp": {"type": "flashtank", "feeds": ["liq"], "products": ["liq-2", "off"]},
            "heater-c": {"type": "heaterop", "feeds": ["liq-2"], "products": ["col-feed"]},
            "cooler-p": {"type": "coolerop", "feeds": ["top"], "products": ["product"]},
            "tee-o": {"type": "teeop", "feeds": ["gas"], "products": ["gas-back", "purge"]},
        },
        "completion": {"tears": [{"recycle_unit": "RCY-1", "estimate": est}, {"recycle_unit": "RCY-2", "estimate": est},
                                 {"recycle_unit": "RCY-3"}]},
        "columns": {"T-101": {"hysys_name": "col", "tray_section": "Main Tower",
                              "specs": [{"name": "Benzene Purity", "type": "clmcompfracspec"},
                                        {"name": "Benzene Recovery", "type": "clmcomprecoveryspec"}]}},
    }


def manifest() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


class FSpec:
    def __init__(self, name: str) -> None:
        self.name, self.IsActive, self.GoalValue, self.SpecifiedStage = name, False, None, None
        self.Goal = SimpleNamespace(SetValue=self._set)

    def _set(self, value, unit) -> None:
        self.GoalValue = value


class FSpecs:
    def __init__(self, names) -> None:
        self.items = {n: FSpec(n) for n in names}

    @property
    def Names(self):  # noqa: N802
        return tuple(self.items)

    def Item(self, name):  # noqa: N802
        return self.items[name]

    def Add(self, name, kind):  # noqa: N802
        self.items[name] = FSpec(name)
        return self.items[name]


class FColumnFlowsheet:
    """A stand-in column: its template and D0's specifications; a run converges when the start-up or the final set is
    active, unless ``never`` is set."""

    def __init__(self, never: bool = False) -> None:
        self.Specifications = FSpecs(["Reflux Ratio", "Distillate Rate", "Ovhd Vap Rate", "Benzene Purity", "Benzene Recovery"])
        tray = SimpleNamespace(TopStagePressure=Var(), BottomStagePressure=Var())
        self.ops = {"Main Tower": tray, "Condenser": SimpleNamespace(SeparationStage=SimpleNamespace(name="Condenser"))}
        self.Operations = SimpleNamespace(Item=lambda n: self.ops[n])
        self.CfsConverged, self.runs, self.never, self.final_fails = False, 0, never, 0

    @property
    def ActiveSpecifications(self):  # noqa: N802
        return SimpleNamespace(Names=tuple(n for n, s in self.Specifications.items.items() if s.IsActive))

    def Run(self) -> None:  # noqa: N802
        self.runs += 1
        final = "Condenser Temperature" in self.ActiveSpecifications.Names
        self.CfsConverged = not self.never and not (final and self.final_fails > 0)
        if final and self.final_fails > 0:
            self.final_fails -= 1


def block_on(driver, cf, held=False):
    record = d0_record()
    session = FakeSession(lambda *a: None, record)
    session.open("stand-in")
    session.held = held
    session.case.Flowsheet.Operations.items["col"] = SimpleNamespace(ColumnFlowsheet=cf)
    registry = {m["id"]: m["status"] for m in json.loads(
        (ROOT / "sketch2sim" / "optim" / "hysys" / "hysys_com_facts.json").read_text(encoding="utf-8"))["members"]}
    return driver.MinimalBlock(session, lambda *a: None, registry, 10), record


def test_the_bench_writes_the_tee_and_the_estimates_name_their_origins() -> None:
    driver = load()
    writes = driver.downstream_writes(manifest(), d0_record())
    got = {(w["name"], w["member"]): (w["value"], w["label"]) for w in writes}
    assert got[("cooler-a", "PressureDrop")] == (10.0, "cooler.PressureDrop.SetValue.call")
    assert got[("cooled", "Temperature")][0] == 38.0 and got[("flash-lp", "VesselPressureDrop")][0] == 2110.0
    assert got[("heater-c", "PressureDrop")][1] == "heater.PressureDrop.SetValue.call" and got[("col-feed", "Temperature")][0] == 90.0
    assert all(w["origin"]["by"] == "bench" for w in writes)
    tee = driver.tee_write(manifest(), d0_record())
    assert set(tee["value"]) == {"gas-back", "purge"} and abs(sum(tee["value"].values()) - 1.0) < 1e-9
    estimates = driver.tear_estimates(d0_record())
    assert set(estimates) == {"RCY-1", "RCY-2"} and estimates["RCY-1"]["composition"] == {"A": 0.5, "B": 0.5}


def test_the_column_by_d1s_order_on_a_stand_in_column() -> None:
    driver = load()
    cf = FColumnFlowsheet()
    block, record = block_on(driver, cf, held=True)
    setup = driver.column_setup(block, record, manifest())
    assert set(setup["startup"]) == {"Ovhd Vap Rate", "Reflux Ratio", "Distillate Rate"}
    assert set(cf.ActiveSpecifications.Names) == set(setup["startup"])
    assert cf.Specifications.items["Benzene Purity"].GoalValue == 0.995 and cf.Specifications.items["Distillate Rate"].GoalValue == 105.6
    assert cf.ops["Main Tower"].TopStagePressure.v == 250.0 and cf.ops["Main Tower"].BottomStagePressure.v == 280.0
    block.session.held = False
    out = driver.column_run(block, record, manifest())
    assert out["startup"]["converged"] and out["final"]["converged"]
    assert set(out["active"]) == {"Benzene Purity", "Benzene Recovery", "Condenser Temperature"}
    assert cf.Specifications.items["Condenser Temperature"].SpecifiedStage.name == "Condenser"
    assert cf.Specifications.items["Condenser Temperature"].GoalValue == 80.0


def test_a_column_that_never_converges_runs_twice_and_stops_there() -> None:
    driver = load()
    cf = FColumnFlowsheet(never=True)
    block, record = block_on(driver, cf)
    out = driver.column_run(block, record, manifest())
    assert out == {"startup": {"converged": False, "runs": 2}, "final": None} and cf.runs == 2


@pytest.fixture()
def setup(tmp_path):
    driver = load()
    record = d0_record()
    (tmp_path / "d0_record.json").write_text(json.dumps(record), encoding="utf-8")
    p9 = tmp_path / "p9"
    p9.mkdir()
    (p9 / "p9_case.hsc").write_bytes(b"stand-in p9 case")

    def p9_record(exit_code=0):
        (p9 / "probe24_record.json").write_text(json.dumps({
            "exit": exit_code, "close": {"state": "converged" if exit_code == 0 else "unconverged"}, "commit": "stand-in",
            "saved_case": {"sha256": sha(p9 / "p9_case.hsc")},
            "d0_record": {"path": str(tmp_path / "d0_record.json"), "sha256": sha(tmp_path / "d0_record.json")}}), encoding="utf-8")

    p9_record()
    pairs = []
    for name in ("one.bin", "two.bin"):
        p = tmp_path / name
        p.write_bytes(name.encode())
        pairs.append(f"{p}={sha(p)}")
    args = ["--p9-from", str(p9), "--runs-root", str(tmp_path / "runs"), "--run-name", "c_r-s1_p9w_test",
            "--marker", str(tmp_path / "notes" / "HYSYS_IN_USE_R-S1.md"), "--protected", *pairs]
    calls: list = []
    state = {"column": True}

    def column_setup(block, d0r, m):
        calls.append(("column_setup", block.session.held))
        return {"startup": ["s"]}

    def column_run(block, d0r, m):
        calls.append(("column_run", block.session.held))
        return {"startup": {"converged": state["column"]}, "final": {"converged": True} if state["column"] else None}

    def seed(block, d0r, params):
        calls.append(("seed", sorted(params["estimates"]), block.session.held))
        block.hold()
        return {"ok": True, "error": None, "result": {"held": True}}

    def close(block, d0r, params):
        calls.append(("close", params["recycle"], block.session.held, params["max_iterations"], params["sensitivity"]))
        return {"ok": True, "error": None, "result": {"state": "converged", "iterations": 3, "max_iterations": 50,
                                                      "columns_converged": {"col": state["column"]}, "others": {}}}

    driver.HOOKS.update(census=lambda: {"listed": [], "running": [], "unreadable": [], "error": None},
                        session=lambda log: FakeSession(log, record), column_setup=column_setup, column_run=column_run,
                        seed=seed, close=close)
    yield driver, args, tmp_path, calls, state, p9_record
    driver.HOOKS.clear()


def test_a_full_try_on_stand_ins_in_d1s_order(setup) -> None:
    driver, args, tmp, calls, state, p9_record = setup
    assert driver.main(args) == 0
    assert calls == [("column_setup", True), ("column_run", False), ("seed", ["RCY-1", "RCY-2"], False),
                     ("close", "RCY-1", False, 50, 1.0), ("close", "RCY-2", False, 50, 1.0)]
    record = json.loads((tmp / "runs" / "c_r-s1_p9w_test" / "probe25_record.json").read_text(encoding="utf-8"))
    assert all(w["ok"] for w in record["downstream_writes"]) and record["tee"]["ok"] and record["tee"]["solver"] == "free"
    assert record["manifest"]["sha256"] and "reads the bench manifest" in record["manifest"]["note"]
    assert record["saved_case"]["sha256"] and record["marker_removed"] is True


def test_a_column_that_does_not_converge_closes_only_the_recycle_without_it(setup) -> None:
    driver, args, tmp, calls, state, p9_record = setup
    state["column"] = False
    assert driver.main(args) == 1
    record = json.loads((tmp / "runs" / "c_r-s1_p9w_test" / "probe25_record.json").read_text(encoding="utf-8"))
    assert record["close"]["RCY-1"]["state"] == "converged" and record["close"]["RCY-2"]["tried"] is False
    assert [c[1] for c in calls if c[0] == "close"] == ["RCY-1"] and "saved_case" not in record


def test_a_p9_try_that_did_not_pass_is_refused_before_the_marker(setup) -> None:
    driver, args, tmp, calls, state, p9_record = setup
    p9_record(exit_code=1)
    assert driver.main(args) == 2 and calls == []
    assert not (tmp / "notes" / "HYSYS_IN_USE_R-S1.md").exists()


def test_a_final_run_that_fails_twice_is_retried_from_the_start_up_set() -> None:
    driver = load()
    cf = FColumnFlowsheet()
    cf.final_fails = 2
    block, record = block_on(driver, cf)
    out = driver.column_run(block, record, manifest())
    assert out["retry"]["startup"]["converged"] and out["final"]["converged"] and out["final"] is out["retry"]["final"]
    assert set(out["active"]) == {"Benzene Purity", "Benzene Recovery", "Condenser Temperature"}


def test_the_column_inputs_are_checked_before_the_marker(setup) -> None:
    driver, args, tmp, calls, state, p9_record = setup
    bad = manifest()
    del bad["units"]["T-101"]["pressures"]["top"]
    bad["units"]["T-101"]["specs"][0]["goal"] = {"value": 0.995, "unit": "furlong"}
    path = tmp / "manifest_bad.json"
    path.write_text(json.dumps(bad), encoding="utf-8")
    assert driver.main([*args, "--manifest", str(path)]) == 2 and calls == []
    assert not (tmp / "notes" / "HYSYS_IN_USE_R-S1.md").exists()
    assert driver.column_inputs(d0_record(), manifest()) == []


def test_the_tee_split_is_written_with_the_solver_free(setup) -> None:
    driver, args, tmp, calls, state, p9_record = setup
    assert driver.main(args) == 0
    events = [json.loads(line) for line in (tmp / "runs" / "c_r-s1_p9w_test" / "events.jsonl").read_text(encoding="utf-8").splitlines()]
    puts = [e for e in events if e.get("event") == "call_begin" and e.get("label") == "tee.SplitsValue.put"]
    assert len(puts) == 1 and puts[0]["hold"] == 0
