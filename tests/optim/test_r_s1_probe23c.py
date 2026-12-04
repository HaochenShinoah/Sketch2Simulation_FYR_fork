"""Stand-in tests of R-S1's probe 23c driver (task 5; probe 23b with one change, the new tee's split written last with
the solver free; probe 23b: probe 23 with the new tee's return fraction): the bench writes by code, the minimal block, and the light gate
around a stubbed reaction step (no HYSYS). Bench test: an invented D0 record with the shape of P1's."""

from __future__ import annotations

import hashlib
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.optim.r_s1_helpers import ROOT

DRIVER = ROOT / "tools" / "hysys_probes" / "hysys_r_s1_probe23c_reaction.py"
PROBE23B = ROOT / "tools" / "hysys_probes" / "hysys_r_s1_probe23b_reaction.py"
PROBE23 = ROOT / "tools" / "hysys_probes" / "hysys_r_s1_probe23_reaction.py"
ORDER = ["Toluene", "Hydrogen", "Methane", "Benzene"]


def load(path=DRIVER, name="probe23c"):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def d0_record() -> dict:
    s = lambda n: {"hysys_name": n, "type": "material_stream"}  # noqa: E731
    u = lambda n, t: {"hysys_name": n, "type": t}  # noqa: E731
    rcy = lambda n: {"hysys_name": n, "type": "recycle", "estimate": {"hysys_name": f"{n} est"}}  # noqa: E731
    est = {"T": 40, "P": 2000, "unit_T": "C", "unit_P": "kPa", "molar_flow": 10.0,
           "composition": {"Hydrogen": 0.5, "Methane": 0.5}}
    return {
        "component_order": ORDER,
        "handle_table": {
            "streams": {"S1": s("feed-a"), "S3": s("feed-b"), "S2": s("forward"), "S5": s("to-mixer"), "S7": s("to-bed")},
            "units": {"V-101": u("drum", "tankop"), "P-101A/B": u("pump", "pumpop"), "E-101": u("pre", "heaterop"),
                      "H-101": {"objects": [{"role": "heater", "hysys_name": "fired", "type": "heaterop"}]},
                      "C-101A/B": u("comp", "compressor"), "TEE_FROM_C-101A/B": u("tee-c", "teeop"),
                      "TEE_FROM_P-101A/B": u("tee-p", "teeop"), "RCY-1": rcy("RCY-1"), "RCY-2": rcy("RCY-2"), "RCY-3": rcy("RCY-3")},
        },
        "structure_operations": {
            "drum": {"type": "tankop", "feeds": ["feed-a"], "products": ["suction"]},
            "pump": {"type": "pumpop", "feeds": ["suction"], "products": ["pump-out"]},
            "pre": {"type": "heaterop", "feeds": ["mix"], "products": ["pre-out"]},
            "fired": {"type": "heaterop", "feeds": ["pre-out"], "products": ["hot"]},
            "comp": {"type": "compressor", "feeds": ["RCY-1 est"], "products": ["comp-out"]},
            "tee-c": {"type": "teeop", "feeds": ["comp-out"], "products": ["to-mixer", "to-bed"]},
            "tee-p": {"type": "teeop", "feeds": ["pump-out"], "products": ["forward", "back"]},
        },
        "completion": {"tears": [{"recycle_unit": "RCY-1", "estimate": est}, {"recycle_unit": "RCY-2", "estimate": est},
                                 {"recycle_unit": "RCY-3"}]},
    }


def manifest() -> dict:
    return json.loads((ROOT / "tests" / "optim" / "fixtures" / "cs4_inputs" / "spec_manifest.json").read_text(encoding="utf-8"))


def test_bench_writes_name_every_origin() -> None:
    driver = load()
    writes = driver.bench_writes(manifest(), d0_record())
    names = {(w["name"], w["member"]) for w in writes}
    assert ("feed-a", "MolarFlow") in names and ("pump-out", "Pressure") in names and ("fired", "PressureDrop") in names
    tee = [w for w in writes if w["name"] == "tee-p"][0]
    assert tee["value"] == {"forward": 1.0 - 1e-6, "back": 1e-6} and tee["origin"]["by"] == "allowed"
    assert "P7-1" in tee["origin"]["reason"] and abs(sum(tee["value"].values()) - 1.0) < 1e-12
    assert all(v > 0.0 for w in writes if w["how"] == "splits" for v in w["value"].values())
    rcy3 = [w for w in writes if w["name"] == "RCY-3 est"]
    assert [w["member"] for w in rcy3] == ["Temperature", "Pressure", "MolarFlow", "ComponentMolarFraction"]
    assert rcy3[2]["value"] == 0.0 and all(w["origin"]["by"] == "allowed" for w in rcy3)
    assert all(w["origin"]["by"] in ("bench", "allowed") for w in writes)
    assert {w["origin"].get("ref") for w in writes if w["name"] == "RCY-1 est"} == {"RCY-1"}


class Var:
    def __init__(self):
        self.v = None

    def SetValue(self, value, unit):  # noqa: N802
        self.v = value

    def GetValue(self, unit):  # noqa: N802
        return -32767.0 if self.v is None else self.v


class Obj:
    def __init__(self, products=()):
        object.__setattr__(self, "vars", {})
        object.__setattr__(self, "AttachedProducts", SimpleNamespace(Names=list(products)))
        object.__setattr__(self, "ComponentMolarFraction", SimpleNamespace(SetValues=self._set_x))
        object.__setattr__(self, "ComponentMolarFractionValue", [0.25, 0.25, 0.25, 0.25])

    def _set_x(self, values, unit):
        object.__setattr__(self, "ComponentMolarFractionValue", list(values))

    def __getattr__(self, name):
        return self.vars.setdefault(name, Var())


class RefusingTee(Obj):
    """A stand-in for HYSYS in try P7-1 (a split of exactly (1, 0) refused without an error, the fractions then read
    back empty): this tee refuses any split with a fraction of exactly 0."""

    def __setattr__(self, name, value):
        if name == "SplitsValue" and any(float(v) == 0.0 for v in value):
            return
        object.__setattr__(self, name, value)

    def __getattr__(self, name):
        if name == "SplitsValue":
            return (-32767.0,) * len(self.AttachedProducts.Names)
        return super().__getattr__(name)


class SplitlessTee(Obj):
    """A stand-in tee that never takes a split: it reads back empty."""

    def __setattr__(self, name, value):
        if name == "SplitsValue":
            return
        object.__setattr__(self, name, value)

    def __getattr__(self, name):
        if name == "SplitsValue":
            return (-32767.0,) * len(self.AttachedProducts.Names)
        return super().__getattr__(name)


class Items:
    def __init__(self, make):
        self.items, self.make = {}, make

    def Item(self, name):  # noqa: N802
        return self.items.setdefault(name, self.make(name))


class FakeSession:
    def __init__(self, log, record):
        self.held, self.own_pid, self.own_started, self.case = False, None, None, None
        self.processes = SimpleNamespace(kill=lambda pid, started: True)
        ops = {n: v["products"] for n, v in record["structure_operations"].items()}
        fs = SimpleNamespace(MaterialStreams=Items(lambda n: Obj()), Operations=Items(lambda n: Obj(ops.get(n, ()))))
        self._case = SimpleNamespace(Flowsheet=fs, Solver=SimpleNamespace(IsSolving=False))

    def start(self):
        self.own_pid, self.own_started = 4242, 1

    def open(self, path):
        self.case = self._case

    def hold(self):
        self.held = True

    def release(self):
        self.held = False

    def deadline(self, seconds):
        import contextlib
        return contextlib.nullcontext()

    def save_as(self, path):
        Path(path).write_bytes(b"stand-in saved case")

    def quit(self):
        self.own_pid = None


@pytest.fixture()
def setup(tmp_path):
    driver = load()
    record = d0_record()
    d0 = tmp_path / "d0run" / "d0" / "20261202T000000Z-x"
    d0.mkdir(parents=True)
    (d0 / "d0_record.json").write_text(json.dumps(record), encoding="utf-8")
    (d0 / "completed.hsc").write_bytes(b"stand-in case")
    reactions = tmp_path / "reactions.json"
    from tests.optim import r_s1_helpers as h
    reactions.write_text(json.dumps({"format": "s2s-reactions-1", "case": "x", "version": 1,
                                     "reactions": [json.loads(h.reaction().model_dump_json())], "limits": []}), encoding="utf-8")
    pairs = []
    for name in ("one.bin", "two.bin"):
        p = tmp_path / name
        p.write_bytes(name.encode())
        pairs.append(f"{p}={hashlib.sha256(p.read_bytes()).hexdigest()}")
    args = ["--d0-from", str(tmp_path / "d0run"), "--reactions", str(reactions), "--runs-root", str(tmp_path / "runs"),
            "--run-name", "c_r-s1_p7_test", "--marker", str(tmp_path / "notes" / "HYSYS_IN_USE_R-S1.md"), "--protected", *pairs]
    registry = {m["id"]: m["status"] for m in json.loads((ROOT / "sketch2sim" / "optim" / "hysys" / "hysys_com_facts.json").read_text(encoding="utf-8"))["members"]}
    calls = []
    driver.HOOKS.update(census=lambda: {"listed": [], "running": [], "unreadable": [], "error": None},
                        session=lambda log: FakeSession(log, record), registry=registry,
                        step=lambda block, d0r, rx, params, limits: calls.append(block) or {"ok": True, "result": {"met": True}, "error": None, "seconds": 0.1})
    yield driver, args, tmp_path, calls
    driver.HOOKS.clear()


def test_a_full_try_on_stand_ins_writes_every_value_and_the_step_record(setup) -> None:
    driver, args, tmp, calls = setup
    assert driver.main(args) == 0
    run = tmp / "runs" / "c_r-s1_p7_test"
    record = json.loads((run / "probe23c_record.json").read_text(encoding="utf-8"))
    last = record["bench_writes"][-1]
    assert last["name"] == "tee-p" and last["solver"] == "free" and last["ok"] and "idle" in last
    assert set(record["tee_products_before_split"]) == {"forward", "back"} and "tee_products_after_split" in record
    assert all(w["ok"] for w in record["bench_writes"]) and record["marker_removed"] is True
    assert any(w["origin"].get("pass") == "refined" for w in record["bench_writes"]) is False  # stand-in reads are unknown
    assert (run / "steps" / "1_reaction.json").exists() and len(calls) == 1
    assert record["reactions"]["sha256"] and not (tmp / "notes" / "HYSYS_IN_USE_R-S1.md").exists()
    assert record["saved_case"]["sha256"]


def test_a_label_outside_the_registry_is_refused_by_the_block(setup) -> None:
    driver, args, tmp, calls = setup
    block = driver.MinimalBlock(FakeSession(lambda *a: None, d0_record()), lambda *a: None, {"x.y.get": "verified"}, 10)
    with pytest.raises(RuntimeError):
        block.call("no.such.member", lambda: 1, {})
    assert block.call("x.y.get", lambda: 2, {}) == 2


def test_a_running_hysys_refuses_and_removes_the_marker(setup) -> None:
    driver, args, tmp, calls = setup
    driver.HOOKS["census"] = lambda: {"listed": [9], "running": [9], "unreadable": [], "error": None}
    assert driver.main(args) == 2 and calls == []
    assert not (tmp / "notes" / "HYSYS_IN_USE_R-S1.md").exists()


def test_a_tee_that_refuses_an_exact_zero_stops_probe_23_and_takes_probe_23b(setup) -> None:
    driver, args, tmp, calls = setup
    record = d0_record()
    ops = record["structure_operations"]

    def session(log):
        s = FakeSession(log, record)
        s._case.Flowsheet.Operations = Items(
            lambda n: (RefusingTee if ops.get(n, {}).get("type") == "teeop" else Obj)(ops.get(n, {}).get("products", ())))
        return s

    driver.HOOKS["session"] = session
    assert driver.main(args) == 0 and len(calls) == 1
    old = load(PROBE23, "probe23")
    old.HOOKS.update(driver.HOOKS)
    try:
        assert old.main([a if a != "c_r-s1_p7_test" else "c_r-s1_p7_old" for a in args]) == 1
    finally:
        old.HOOKS.clear()
    error = json.loads((tmp / "runs" / "c_r-s1_p7_old" / "probe23_record.json").read_text(encoding="utf-8"))["error"]
    assert "tee-p.SplitsValue" in json.dumps(error) and len(calls) == 1


def test_a_tee_that_takes_a_split_only_with_the_solver_free_stops_probe_23b_and_takes_probe_23c(setup) -> None:
    driver, args, tmp, calls = setup
    record = d0_record()
    ops = record["structure_operations"]

    def session(log):
        s = FakeSession(log, record)

        class HeldRefusingTee(Obj):
            """A stand-in tee that ignores a split written while the solver is held (it then reads back empty)."""

            def __setattr__(self, name, value):
                if name == "SplitsValue" and s.held:
                    return
                object.__setattr__(self, name, value)

            def __getattr__(self, name):
                if name == "SplitsValue":
                    return (-32767.0,) * len(self.AttachedProducts.Names)
                return super().__getattr__(name)

        s._case.Flowsheet.Operations = Items(
            lambda n: (HeldRefusingTee if n == "tee-p" else Obj)(ops.get(n, {}).get("products", ())))
        return s

    driver.HOOKS["session"] = session
    assert driver.main(args) == 0 and len(calls) == 1
    old = load(PROBE23B, "probe23b")
    old.HOOKS.update(driver.HOOKS)
    try:
        assert old.main([a if a != "c_r-s1_p7_test" else "c_r-s1_p7_old" for a in args]) == 1
    finally:
        old.HOOKS.clear()
    error = json.loads((tmp / "runs" / "c_r-s1_p7_old" / "probe23b_record.json").read_text(encoding="utf-8"))["error"]
    assert "tee-p.SplitsValue" in json.dumps(error) and len(calls) == 1


def test_a_split_that_still_reads_back_empty_stops_probe_23c_before_the_step(setup) -> None:
    driver, args, tmp, calls = setup
    record = d0_record()
    ops = record["structure_operations"]

    def session(log):
        s = FakeSession(log, record)
        s._case.Flowsheet.Operations = Items(
            lambda n: (SplitlessTee if n == "tee-p" else Obj)(ops.get(n, {}).get("products", ())))
        return s

    driver.HOOKS["session"] = session
    assert driver.main(args) == 1 and calls == []
    rec = json.loads((tmp / "runs" / "c_r-s1_p7_test" / "probe23c_record.json").read_text(encoding="utf-8"))
    last = rec["bench_writes"][-1]
    assert last["name"] == "tee-p" and last["solver"] == "free" and not last["ok"]
    assert last["read_back_idle"] == [-32767.0, -32767.0] and "read back" in rec["error"]["error"]
    assert set(rec["tee_products_before_split"]) == {"forward", "back"} and "tee_products_after_split" in rec
    assert rec["marker_removed"] is True and not (tmp / "notes" / "HYSYS_IN_USE_R-S1.md").exists()
