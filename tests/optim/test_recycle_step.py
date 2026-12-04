"""Stand-in tests of the general recycle step (task 7): an invented case with two Recycles and its columns, the door's
block as the step calls it (every label must be a registry id), and test (b) of task 2 on this step's code path."""

from __future__ import annotations

import inspect
from contextlib import contextmanager
from types import SimpleNamespace

import pytest

from sketch2sim.optim import recycle_step as rc
from tests.optim import r_s1_helpers as h
from tests.optim.test_reaction_step import _code_only, _imported_modules

ORDER = ("Comp-A", "Comp-B", "Comp-C")
EMPTY = -32767.0
STRICT = ("sketch2sim/optim/recycle_step.py", "sketch2sim/optim/step_defaults.csv")


class Var:
    def __init__(self) -> None:
        self.value: float | None = None

    def SetValue(self, value: float, unit: str = "") -> None:  # noqa: N802
        self.value = float(value)

    def GetValue(self, unit: str = "") -> float:  # noqa: N802
        return EMPTY if self.value is None else self.value


class DeafVar(Var):
    """A value that does not take a write (it then reads back empty)."""

    def SetValue(self, value: float, unit: str = "") -> None:  # noqa: N802
        pass


class EstimateStream:
    def __init__(self) -> None:
        self.Temperature, self.Pressure, self.MolarFlow = Var(), Var(), Var()
        self.x: list[float] | None = None
        self.ComponentMolarFraction = SimpleNamespace(SetValues=self._set)

    def _set(self, values, unit) -> None:
        self.x = [float(v) for v in values]

    @property
    def ComponentMolarFractionValue(self) -> list[float]:  # noqa: N802
        return [EMPTY] * len(ORDER) if self.x is None else list(self.x)


class Recycle:
    def __init__(self) -> None:
        self.IsIgnored = True
        self.RecycleConvergence = 2
        self.IterationNumberValue = 0.0
        self.MaximumIterationsValue = 10.0
        for _, member, _ in rc.SENSITIVITIES:
            setattr(self, member, 10.0)


class ColumnFlowsheet:
    def __init__(self) -> None:
        self.CfsConverged = True
        self.runs = 0

    def Run(self) -> None:  # noqa: N802
        self.runs += 1
        self.CfsConverged = True


class Items:
    def __init__(self, items) -> None:
        self.items = items

    def Item(self, name):  # noqa: N802
        return self.items[name]


class RecycleFake:
    """What ``h.FakeBlock`` drives (``step_case``, ``step_held``, ``step_solve``): a release closes each active
    Recycle in ``iterations`` passes, or leaves one in ``never_closes`` at its cap; ``column_drops`` leaves every column
    unconverged after a release."""

    def __init__(self, *, iterations: int = 4, never_closes=(), column_drops: bool = False,
                 columns=("Column one",)) -> None:
        self.recycles = {"Loop one": Recycle(), "Loop two": Recycle()}
        self.streams = {"Loop one guess": EstimateStream(), "Loop two guess": EstimateStream()}
        self.cfs = {name: ColumnFlowsheet() for name in columns}
        ops = {**self.recycles, **{name: SimpleNamespace(ColumnFlowsheet=cf) for name, cf in self.cfs.items()}}
        self.step_case = SimpleNamespace(Flowsheet=SimpleNamespace(Operations=Items(ops), MaterialStreams=Items(self.streams)))
        self.step_held = False
        self.step_releases = 0
        self.iterations, self.never_closes, self.column_drops = iterations, set(never_closes), column_drops

    def step_solve(self) -> None:
        self.step_releases += 1
        for name, op in self.recycles.items():
            if op.IsIgnored:
                op.RecycleConvergence = 2
            elif name in self.never_closes:
                op.RecycleConvergence, op.IterationNumberValue = 3, op.MaximumIterationsValue
            else:
                op.RecycleConvergence, op.IterationNumberValue = 1, float(self.iterations)
        if self.column_drops:
            for cf in self.cfs.values():
                cf.CfsConverged = False


def d0_record(columns=("Column one",)) -> dict:
    def rcy(name: str, estimate: str) -> dict:
        return {"hysys_name": name, "type": "recycle", "tear_stream": f"{name} tear", "inlet": f"{name} in",
                "estimate": {"hysys_name": estimate}}

    return {"component_order": list(ORDER),
            "handle_table": {"units": {"LOOP-1": rcy("Loop one", "Loop one guess"), "LOOP-2": rcy("Loop two", "Loop two guess"),
                                       "MIX-1": {"hysys_name": "Mixer one", "type": "mixerop"}}},
            "columns": {f"COL-{i}": {"hysys_name": name} for i, name in enumerate(columns, 1)}}


ESTIMATE = {"T_C": 40.0, "P_kPa": 300.0, "molar_flow_kgmole_h": 12.5, "composition": {"Comp-A": 0.5, "Comp-B": 0.5}}


def labels(block) -> list[str]:
    return [e["label"] for e in block.log if e.get("event") != "end"]


def test_a_seed_then_close_run_on_an_invented_case() -> None:
    hysys = RecycleFake()
    block = h.FakeBlock(hysys)
    seeded = rc.seed(block, d0_record(), {"estimates": {"LOOP-1": ESTIMATE}})
    assert seeded["ok"] and seeded["error"] is None and seeded["result"]["held"] is True and hysys.step_held
    s = hysys.streams["Loop one guess"]
    assert (s.Temperature.value, s.Pressure.value, s.MolarFlow.value, s.x) == (40.0, 300.0, 12.5, [0.5, 0.5, 0.0])
    assert "kept" in seeded["result"]["recycles"]["LOOP-2"] and hysys.step_releases == 0
    block.release()  # the caller's open-loop release
    closed = rc.close(block, d0_record(), {"recycle": "LOOP-1", "max_iterations": 20, "sensitivity": 5.0})
    assert closed["ok"] and closed["error"] is None, closed["error"]
    r = closed["result"]
    assert (r["state"], r["iterations"], r["max_iterations"], r["is_ignored"]) == ("converged", 4, 20, False)
    assert r["columns_converged"] == {"Column one": True} and r["others"] == {"LOOP-2": "ignored"}
    assert hysys.recycles["Loop one"].FlowSensitivityValue == 5.0 and hysys.recycles["Loop two"].IsIgnored is True
    tail = labels(block)[labels(block).index("recycle.MaximumIterationsValue.get"):]
    order = ["hold", *(label for _, _, label in rc.SENSITIVITIES), "recycle.MaximumIterationsValue.put",
             "recycle.IsIgnored.put", "release", "wait_idle", "column_flowsheet.CfsConverged.get",
             "recycle.IterationNumberValue.get"]
    assert [tail.index(x) for x in order] == sorted(tail.index(x) for x in order)
    writes = {e["label"]: e["source"] for e in block.log if "source" in e}
    assert writes["recycle.IsIgnored.put"] == "repair" and writes["material_stream.Temperature.SetValue.call.3"] == "llm"


def test_b_no_cs4_token_on_the_code_path() -> None:
    hits, mentions = [], []
    for rel in STRICT:
        path = h.ROOT / rel
        hits += [(rel, t) for t in h.cs4_hits(path.read_text(encoding="utf-8"))]
    for module in _imported_modules(h.ROOT / STRICT[0]):
        text = module.read_text(encoding="utf-8")
        hits += [(str(module.relative_to(h.ROOT)), t) for t in h.cs4_hits(_code_only(text))]
        mentions += [f"{module.relative_to(h.ROOT)}:{n}" for n, line in enumerate(text.splitlines(), 1) if h.cs4_hits(line)]
    print("docstring or comment mentions in imported modules:", len(mentions), mentions[:20])
    assert hits == []


def test_b_no_token_of_p_s1s_list_on_the_code_path_when_the_tree_has_it(monkeypatch) -> None:
    """Test (b) with P-S1's token list and its own matcher (as in ``test_reaction_step.py``)."""
    matcher = h.p_s1_matcher(monkeypatch)
    hits = []
    for rel in STRICT:
        for n, line in enumerate((h.ROOT / rel).read_text(encoding="utf-8").splitlines(), 1):
            hits += [(rel, n, token.line) for token, _, _ in matcher.find(line)]
    for module in _imported_modules(h.ROOT / STRICT[0]):
        code = _code_only(module.read_text(encoding="utf-8"))
        hits += [(str(module.relative_to(h.ROOT)), "code", token.line) for token, _, _ in matcher.find(code)]
    assert hits == []


def test_check_params_names_every_problem() -> None:
    bad = {"estimates": {"LOOP-9": {"T_C": 1.0},
                         "LOOP-1": {"T_C": -300.0, "molar_flow_kgmole_h": -1.0, "composition": {"Comp-A": 0.6, "Comp-Z": 0.3}}},
           "other": 1}
    text = " ".join(rc.check_params("seed", bad, d0_record()))
    for part in ("'other'", "LOOP-9", "T_C", "molar_flow_kgmole_h", "Comp-Z", "sum to"):
        assert part in text
    text = " ".join(rc.check_params("close", {"recycle": "LOOP-9", "max_iterations": 5,
                                              "sensitivity": {"flow": 0, "speed": 1}}, d0_record()))
    for part in ("params.recycle", "max_iterations", "params.sensitivity.flow", "'speed'"):
        assert part in text
    assert rc.check_params("close", {"recycle": "LOOP-2", "max_iterations": 12.5}, d0_record())
    assert rc.check_params("open", {}, d0_record()) and rc.check_params("close", {"recycle": "LOOP-1"}, d0_record()) == []


def test_the_cap_range_and_booleans_and_a_listed_name() -> None:
    def problems(**params):
        return rc.check_params("close", {"recycle": "LOOP-1", **params}, d0_record())

    assert problems(max_iterations=10) == [] and problems(max_iterations=50) == []
    assert problems(max_iterations=9) and problems(max_iterations=51) and problems(max_iterations=True)
    assert problems(sensitivity=True) and problems(sensitivity={"flow": False}) and problems(recycle=["LOOP-1"])
    assert rc.check_params("seed", {"estimates": {"LOOP-1": {"T_C": True}}}, d0_record())


def test_refusals_come_before_any_com_call() -> None:
    block = h.FakeBlock(RecycleFake())
    record = rc.seed(block, d0_record(), {"estimates": {"LOOP-1": {"P_kPa": 0.0}}})
    assert record["error"]["class"] == "refused" and block.log == []
    record = rc.close(block, d0_record(), {"recycle": "nothing"})
    assert record["error"]["class"] == "refused" and block.log == []


def test_seed_with_no_estimates_holds_and_writes_nothing() -> None:
    hysys = RecycleFake()
    block = h.FakeBlock(hysys)
    record = rc.seed(block, d0_record(), {})
    assert record["ok"] and record["result"]["held"] is False and "hold" not in labels(block)
    assert record["result"]["recycles"]["LOOP-1"]["kept"] == {"T_C": None, "P_kPa": None, "molar_flow_kgmole_h": None}


def test_a_seed_write_that_does_not_read_back_releases_the_solver() -> None:
    hysys = RecycleFake()
    hysys.streams["Loop one guess"].Pressure = DeafVar()
    block = h.FakeBlock(hysys)
    record = rc.seed(block, d0_record(), {"estimates": {"LOOP-1": ESTIMATE}})
    assert record["error"]["class"] == "stop" and record["error"]["undo"] == {"released": True}
    assert record["error"]["case_changed"] is True and record["error"]["activated"] is False and hysys.step_held is False


def test_close_refuses_an_active_recycle_and_writes_nothing() -> None:
    hysys = RecycleFake()
    hysys.recycles["Loop one"].IsIgnored = False
    block = h.FakeBlock(hysys)
    record = rc.close(block, d0_record(), {"recycle": "LOOP-1"})
    assert record["error"]["class"] == "stop" and record["error"]["case_changed"] is False
    assert "hold" not in labels(block) and not [e for e in block.log if "source" in e]


def test_every_column_is_tested_and_one_that_lost_convergence_is_run_once() -> None:
    hysys = RecycleFake(column_drops=True, columns=("Column one", "Column two"))
    block = h.FakeBlock(hysys)
    record = rc.close(block, d0_record(columns=("Column one", "Column two")), {"recycle": "LOOP-2"})
    assert record["ok"] and record["result"]["columns_converged"] == {"Column one": True, "Column two": True}
    assert [cf.runs for cf in hysys.cfs.values()] == [1, 1]
    assert record["result"]["settings_written"] == {"max_iterations": 30.0}  # no cap given: RECYCLE-CAP-DEFAULT
    assert labels(block).count("wait_idle") == 3  # after the release, and after each column's run


def test_a_recycle_at_its_cap_is_a_result_not_an_error() -> None:
    hysys = RecycleFake(never_closes={"Loop one"})
    record = rc.close(h.FakeBlock(hysys), d0_record(), {"recycle": "LOOP-1", "max_iterations": 12})
    assert record["ok"] and record["error"] is None
    assert (record["result"]["state"], record["result"]["iterations"], record["result"]["max_iterations"]) == ("max_iterations", 12, 12)


def test_an_error_after_the_hold_releases_the_solver() -> None:
    class StuckCap(Recycle):
        @property
        def MaximumIterationsValue(self) -> float:  # noqa: N802
            return 10.0

        @MaximumIterationsValue.setter
        def MaximumIterationsValue(self, value: float) -> None:  # noqa: N802
            pass

    hysys = RecycleFake()
    hysys.recycles["Loop one"] = StuckCap()
    hysys.step_case.Flowsheet.Operations.items["Loop one"] = hysys.recycles["Loop one"]
    block = h.FakeBlock(hysys)
    record = rc.close(block, d0_record(), {"recycle": "LOOP-1", "max_iterations": 30})
    assert record["error"]["class"] == "stop" and record["error"]["undo"] == {"released": True}
    assert record["error"]["case_changed"] is True and record["error"]["fatal"] is False and hysys.step_held is False
    assert hysys.recycles["Loop one"].IsIgnored is True and record["error"]["activated"] is False


def test_an_error_after_the_release_says_released_and_activated_and_releases_no_more() -> None:
    hysys = RecycleFake()
    block = h.FakeBlock(hysys)
    original = block.call

    def call(label, fn, record):
        if label == "column.ColumnFlowsheet.get":
            raise RuntimeError("the column could not be read")
        return original(label, fn, record)

    block.call = call
    record = rc.close(block, d0_record(), {"recycle": "LOOP-1"})
    assert record["error"]["class"] == "RuntimeError" and record["error"]["undo"] == {}
    assert record["error"]["released"] is True and record["error"]["activated"] is True and hysys.step_releases == 1


class _Gone(Exception):
    hresult = -2147023174


def test_hysys_gone_is_fatal_and_nothing_is_undone() -> None:
    hysys = RecycleFake()
    block = h.FakeBlock(hysys)
    original = block.call

    def call(label, fn, record):
        if label == "recycle.IsIgnored.put":
            raise _Gone("the server is gone")
        return original(label, fn, record)

    block.call = call
    record = rc.close(block, d0_record(), {"recycle": "LOOP-1"})
    assert record["error"]["fatal"] is True and record["error"]["undo"] == {} and hysys.step_releases == 0


def test_an_iteration_count_read_as_a_one_element_tuple_is_a_number() -> None:
    hysys = RecycleFake()

    def solve() -> None:
        RecycleFake.step_solve(hysys)
        hysys.recycles["Loop one"].IterationNumberValue = (1.0,)  # as HYSYS V11 answered in try P9-1

    hysys.step_solve = solve
    record = rc.close(h.FakeBlock(hysys), d0_record(), {"recycle": "LOOP-1", "max_iterations": 15})
    assert record["ok"] and record["result"]["iterations"] == 1 and record["result"]["max_iterations"] == 15


# -- the mode "seed without an estimate" and the loop test (amendment 11, 11.3) ----------------------------------------
#
# An invented flowsheet with three Recycles: a gas loop without a column (LOOP-1), a liquid loop through a column
# (LOOP-2) and a pump-return loop (LOOP-3), coupled through one feed mixer, and a second column on a side branch that
# leaves the gas loop and never returns.

UNITS = {
    "Gas machine": (["Loop one guess"], ["Gas machine out"]),
    "Gas splitter": (["Gas machine out"], ["Gas to mixer", "Gas to side"]),
    "Feed mixer": (["Fresh gas", "Gas to mixer", "Pumped liquid"], ["Mixed feed"]),
    "Reactor bed": (["Mixed feed"], ["Hot effluent"]),
    "Separator": (["Hot effluent"], ["Separator liquid", "Separator gas"]),
    "Gas tee": (["Separator gas"], ["Loop one in", "Purge"]),
    "Column one": (["Separator liquid"], ["Column top", "Loop two in"]),
    "Liquid drum": (["Fresh liquid", "Loop two guess", "Loop three guess"], ["Drum out"]),
    "Pump": (["Drum out"], ["Pump out"]),
    "Pump tee": (["Pump out"], ["Pumped liquid", "Loop three in"]),
    "Side column": (["Gas to side"], ["Side top", "Side bottom"]),
}
LOOPS = {"LOOP-1": ("Loop one", "Loop one in", "Loop one guess"),
         "LOOP-2": ("Loop two", "Loop two in", "Loop two guess"),
         "LOOP-3": ("Loop three", "Loop three in", "Loop three guess")}


def flowsheet_record(units=UNITS, loops=LOOPS, cols=("Column one", "Side column")) -> dict:
    ops = {name: {"type": "mixerop", "feeds": list(f), "products": list(p)} for name, (f, p) in units.items()}
    ht = {}
    for uid, (name, inlet, estimate) in loops.items():
        ops[name] = {"type": "recycle", "feeds": [inlet], "products": [estimate]}
        ht[uid] = {"hysys_name": name, "type": "recycle", "tear_stream": f"{uid} tear", "inlet": inlet,
                   "estimate": {"hysys_name": estimate}}
    return {"component_order": list(ORDER), "structure_operations": ops, "handle_table": {"units": ht},
            "columns": {f"COL-{i}": {"hysys_name": c} for i, c in enumerate(cols, 1)},
            "completion": {"tears": [{"stream_id": f"{uid} tear", "recycle_unit": uid} for uid in loops]}}


def known(stream: EstimateStream, T: float, P: float, F: float, x: list[float]) -> EstimateStream:
    stream.Temperature.value, stream.Pressure.value, stream.MolarFlow.value, stream.x = T, P, F, list(x)
    return stream


class SeedFake:
    """What ``h.FakeBlock`` drives, for the flowsheet above: every stream readable, the fresh feeds known (and the
    pumped liquid, which an estimate reaches, known with the largest flow, so that the rule must pass it over)."""

    def __init__(self, units=UNITS) -> None:
        names = {s for f, p in units.values() for s in (*f, *p)} | {s for _, i, e in LOOPS.values() for s in (i, e)}
        self.streams = {name: EstimateStream() for name in names}
        known(self.streams["Fresh gas"], 30.0, 2000.0, 100.0, [0.0, 0.9, 0.1])
        known(self.streams["Fresh liquid"], 25.0, 150.0, 50.0, [1.0, 0.0, 0.0])
        known(self.streams["Pumped liquid"], 60.0, 2500.0, 500.0, [0.5, 0.0, 0.5])
        self.recycles = {name: Recycle() for name, _, _ in LOOPS.values()}
        columns_ = {name: SimpleNamespace(ColumnFlowsheet=ColumnFlowsheet()) for name in ("Column one", "Side column")}
        self.step_case = SimpleNamespace(Flowsheet=SimpleNamespace(Operations=Items({**self.recycles, **columns_}),
                                                                   MaterialStreams=Items(self.streams)))
        self.step_held = False
        self.step_releases = 0

    def step_solve(self) -> None:
        self.step_releases += 1


def test_the_loop_test_splits_the_coupled_loops_as_the_long_order_closes_them() -> None:
    record = flowsheet_record()
    split = rc.closing_order(record)
    assert split["without_column"] == ["LOOP-1", "LOOP-3"] and split["through_column"] == ["LOOP-2"]
    loops = split["loops"]
    assert loops["LOOP-2"]["columns"] == ["Column one"] and loops["LOOP-2"]["closed_before"] == ["LOOP-1"]
    assert "Side column" not in loops["LOOP-1"]["units"]  # a side branch that leaves the loop and never returns
    assert set(loops["LOOP-3"]["units"]) == {"Liquid drum", "Pump", "Pump tee", "Loop three"}
    assert {"Gas machine", "Gas splitter", "Feed mixer", "Reactor bed", "Separator", "Gas tee", "Loop one"} == set(
        loops["LOOP-1"]["units"])
    assert rc.loop_through_column(record, "LOOP-2") and not rc.loop_through_column(record, "LOOP-1")
    # with the liquid loop closed first, the gas loop would run through the column: why the order matters
    assert rc.loop_through_column(record, "LOOP-1", closed=["LOOP-2"])
    assert rc.closing_order(record, ["LOOP-3", "LOOP-2", "LOOP-1"])["through_column"] == ["LOOP-2"]


def test_a_cycle_with_two_tears_runs_through_the_later_one() -> None:
    units = {"Unit A": (["A in"], ["A out"]), "Unit B": (["A out"], ["B out"]),
             "Column one": (["Col in"], ["Col top", "C feed"]), "Unit C": (["C feed"], ["C out"])}
    loops = {"LOOP-1": ("Loop one", "C out", "A in"), "LOOP-2": ("Loop two", "B out", "Col in")}
    record = flowsheet_record(units, loops, cols=("Column one",))
    split = rc.closing_order(record)
    assert split["without_column"] == ["LOOP-1"] and split["through_column"] == ["LOOP-2"]
    assert split["loops"]["LOOP-1"]["units"] == []  # its only cycle is cut at the other tear while that one is ignored


def test_the_loop_test_refuses_what_the_record_does_not_hold() -> None:
    record = flowsheet_record()
    for call in (lambda: rc.loop_units(record, "LOOP-9"), lambda: rc.closing_order(record, ["LOOP-1", "LOOP-1"]),
                 lambda: rc.loop_units(record, "LOOP-1", closed=["LOOP-8"])):
        try:
            call()
        except rc.RecycleStepError:
            continue
        raise AssertionError("no named stop")
    broken = flowsheet_record()
    broken["structure_operations"]["Gas machine"]["feeds"] = []
    try:
        rc.loop_units(broken, "LOOP-1")
    except rc.RecycleStepError as error:
        assert "estimate stream" in str(error)
    else:
        raise AssertionError("no named stop")


def test_a_cold_seed_copies_the_largest_known_inlet_that_no_estimate_reaches() -> None:
    hysys = SeedFake()
    block = h.FakeBlock(hysys)
    record = rc.seed(block, flowsheet_record(), {"estimates": {"LOOP-1": rc.COLD_SEED, "LOOP-2": rc.COLD_SEED,
                                                               "LOOP-3": ESTIMATE}})
    assert record["ok"] and record["error"] is None, record["error"]
    loops = record["result"]["recycles"]
    seed = loops["LOOP-1"]["cold_seed"]
    assert seed["found"] and seed["source_stream"] == "Fresh gas" and seed["unit"] == "Feed mixer"
    assert seed["path"] == ["Gas machine", "Gas splitter", "Feed mixer"] and seed["rule"] == "recycle_step.cold_seed"
    fraction = float(rc.load_defaults()["RECYCLE-SEED-FRACTION"]["value"])
    s = hysys.streams["Loop one guess"]
    assert (s.Temperature.value, s.Pressure.value, s.x) == (30.0, 2000.0, [0.0, 0.9, 0.1])
    assert abs(s.MolarFlow.value - fraction * 100.0) < 1e-12
    assert loops["LOOP-2"]["cold_seed"]["source_stream"] == "Fresh liquid" and loops["LOOP-2"]["source"] == "rule"
    assert loops["LOOP-3"]["source"] == "llm" and record["result"]["held"] is True and hysys.step_releases == 0
    writes = [e for e in block.log if "source" in e]
    rule = {(e["name"], e["source"], e["ref"]) for e in writes if e["name"] == "Loop one guess"}
    assert rule == {("Loop one guess", "rule", "recycle_step.cold_seed")}
    assert {e["ref"] for e in writes if e["name"] == "Loop three guess"} == {
        f"params.estimates.LOOP-3.{k}" for k in ("T_C", "P_kPa", "molar_flow_kgmole_h", "composition")}
    # the seeds are derived before any write, and the inlet that an estimate reaches is never read
    begun = [(e["label"], e.get("name")) for e in block.log if e.get("event") == "begin"]
    first_write = next(i for i, (label, _) in enumerate(begun) if ".SetValue" in label)
    last_read = max(i for i, (_, name) in enumerate(begun) if name in ("Fresh gas", "Fresh liquid"))
    assert last_read < first_write and "Pumped liquid" not in {name for _, name in begun}


def test_a_cold_seed_with_no_known_inlet_keeps_hysys_values_and_says_so() -> None:
    hysys = SeedFake()
    hysys.streams["Fresh gas"].Temperature.value = None
    hysys.streams["Fresh liquid"].Temperature.value = None  # the walk reaches it through Loop two
    block = h.FakeBlock(hysys)
    record = rc.seed(block, flowsheet_record(), {"estimates": {"LOOP-1": rc.COLD_SEED}})
    entry = record["result"]["recycles"]["LOOP-1"]
    assert record["ok"] and entry["cold_seed"]["found"] is False and "kept" in entry and "written" not in entry
    assert entry["cold_seed"]["visited"][:3] == ["Gas machine", "Gas splitter", "Feed mixer"]
    assert entry["cold_seed"]["path"] == [] and len(entry["cold_seed"]["visited"]) == 13  # the side column: never
    assert record["result"]["held"] is False and not [e for e in block.log if "source" in e]


def test_seed_under_the_callers_hold_takes_no_hold_of_its_own() -> None:
    hysys = SeedFake()
    block = h.FakeBlock(hysys)
    block.hold()  # round 0's hold, taken by the caller
    record = rc.seed(block, flowsheet_record(), {"estimates": {"LOOP-1": rc.COLD_SEED}}, held_by_caller=True)
    assert record["ok"] and record["result"]["held"] is True and record["result"]["held_by_caller"] is True
    assert labels(block).count("hold") == 1 and hysys.step_held is True and hysys.step_releases == 0
    assert record["result"]["recycles"]["LOOP-1"]["written"]


def test_an_error_under_the_callers_hold_releases_nothing() -> None:
    hysys = SeedFake()
    hysys.streams["Loop one guess"].Pressure = DeafVar()
    block = h.FakeBlock(hysys)
    block.hold()
    record = rc.seed(block, flowsheet_record(), {"estimates": {"LOOP-1": rc.COLD_SEED}}, held_by_caller=True)
    assert record["error"]["class"] == "stop" and record["error"]["undo"] == {} and record["error"]["fatal"] is False
    assert record["error"]["case_changed"] is True and hysys.step_held is True and hysys.step_releases == 0
    assert "release" not in labels(block) and labels(block).count("hold") == 1


def _variant(**changes) -> tuple[dict, dict]:
    """The flowsheet above with some units' (feeds, products) replaced."""
    units = {**UNITS, **changes}
    return units, flowsheet_record(units)


def test_the_walk_visits_each_unit_once_and_stops_on_a_cycle() -> None:
    walks = []
    for units, record in (_variant(Separator=(["Hot effluent"], ["Separator gas", "Separator liquid"])),
                          (UNITS, flowsheet_record())):
        hysys = SeedFake(units)
        for name in ("Fresh gas", "Fresh liquid"):  # no inlet qualifies anywhere downstream of the gas loop's estimate
            hysys.streams[name].Temperature.value = None
        walks.append(rc.cold_seed(h.FakeBlock(hysys), record, "LOOP-1"))
    seed = walks[0]
    assert seed["found"] is False and seed["path"] == []
    # the loop's own cycle first, then its cycles through the other Recycles; by distance from the estimate stream, by
    # name at one distance; each unit once; the side column, on a branch that never returns, not at all
    assert seed["visited"] == ["Gas machine", "Gas splitter", "Feed mixer", "Reactor bed", "Separator", "Gas tee",
                               "Loop one", "Column one", "Loop two", "Liquid drum", "Pump", "Pump tee", "Loop three"]
    assert [s["name"] for s in seed["read"]] == ["Fresh gas", "Fresh liquid"]
    assert walks[1] == walks[0]  # the order in which the record lists the separator's products changes nothing


def test_the_largest_qualifying_inlet_is_copied_and_a_zero_flow_never() -> None:
    units, record = _variant(**{"Feed mixer": (["Fresh gas", "Gas to mixer", "Pumped liquid", "Second gas"], ["Mixed feed"])})
    hysys = SeedFake(units)
    known(hysys.streams["Second gas"], 40.0, 1500.0, 250.0, [0.0, 0.5, 0.5])
    seed = rc.cold_seed(h.FakeBlock(hysys), record, "LOOP-1")
    assert seed["found"] and seed["source_stream"] == "Second gas" and seed["values"]["T_C"] == 40.0
    hysys = SeedFake(units)
    known(hysys.streams["Second gas"], 40.0, 1500.0, 250.0, [0.0, 0.5, 0.5])
    for name in ("Second gas", "Fresh gas", "Fresh liquid"):  # the walk reaches the fresh liquid through Loop two
        hysys.streams[name].MolarFlow.value = 0.0
    seed = rc.cold_seed(h.FakeBlock(hysys), record, "LOOP-1")
    assert seed["found"] is False and {s["name"] for s in seed["read"]} == {"Fresh gas", "Second gas", "Fresh liquid"}


# -- the advising session's request of Fri 4 Dec (74.6, item 2): the walk over every product of a unit, breadth first --


def test_a_branch_with_no_known_inlet_listed_first_does_not_stop_the_walk() -> None:
    # the Recycle's estimate enters a machine with no other inlet, then a tee; the tee's first-listed product leads to
    # a branch with no known inlet: the old walk followed it and found nothing
    seeds = []
    for units, record in (_variant(**{"Gas splitter": (["Gas machine out"], ["Gas to side", "Gas to mixer"])}),
                          _variant(**{"Gas splitter": (["Gas machine out"], ["Gas to mixer", "Gas to side"]),
                                      "Feed mixer": (["Pumped liquid", "Gas to mixer", "Fresh gas"], ["Mixed feed"])})):
        seeds.append(rc.cold_seed(h.FakeBlock(SeedFake(units)), record, "LOOP-1"))
    seed = seeds[0]
    assert seed["found"] and seed["source_stream"] == "Fresh gas" and seed["unit"] == "Feed mixer" and seed["own_loop"]
    assert seed["path"] == ["Gas machine", "Gas splitter", "Feed mixer"]
    assert seed["visited"] == ["Gas machine", "Gas splitter", "Feed mixer"]
    assert seeds[1] == seeds[0]  # two runs agree whatever order the record lists the products and the feeds in


def test_the_nearest_distance_wins_then_the_largest_flow_then_the_first_name() -> None:
    # the side column's bottom now returns to the loop through the reactor bed
    units, record = _variant(**{"Side column": (["Gas to side", "Side feed"], ["Side top", "Side bottom"]),
                                "Reactor bed": (["Mixed feed", "Late feed", "Side bottom"], ["Hot effluent"])})

    def walk(side_flow: float | None, fresh_known: bool = True) -> dict:
        hysys = SeedFake(units)
        known(hysys.streams["Late feed"], 45.0, 1800.0, 900.0, [0.2, 0.7, 0.1])  # one unit further: never taken first
        if side_flow is not None:
            known(hysys.streams["Side feed"], 35.0, 1900.0, side_flow, [0.1, 0.8, 0.1])
        if not fresh_known:
            hysys.streams["Fresh gas"].Temperature.value = None
        return rc.cold_seed(h.FakeBlock(hysys), record, "LOOP-1")

    seed = walk(150.0)  # the feed mixer and the side column are both three units from the estimate stream
    assert seed["found"] and (seed["source_stream"], seed["unit"]) == ("Side feed", "Side column")
    assert seed["path"] == ["Gas machine", "Gas splitter", "Side column"] and seed["values"]["T_C"] == 35.0
    assert "Late feed" not in {s["name"] for s in seed["read"]}
    seed = walk(100.0)  # the same flow as the fresh gas: the first by name
    assert (seed["source_stream"], seed["unit"]) == ("Fresh gas", "Feed mixer")
    seed = walk(None, fresh_known=False)  # nothing qualifies at three units: the next distance
    assert (seed["source_stream"], seed["unit"]) == ("Late feed", "Reactor bed")
    assert seed["path"] == ["Gas machine", "Gas splitter", "Feed mixer", "Reactor bed"]
    assert seed["visited"] == ["Gas machine", "Gas splitter", "Feed mixer", "Side column", "Reactor bed"]


def test_the_gas_loop_reaches_the_fresh_liquid_through_the_liquid_loops_recycle() -> None:
    hysys = SeedFake()
    hysys.streams["Fresh gas"].Temperature.value = None
    seed = rc.cold_seed(h.FakeBlock(hysys), flowsheet_record(), "LOOP-1")
    assert seed["found"] and (seed["source_stream"], seed["unit"]) == ("Fresh liquid", "Liquid drum")
    assert seed["own_loop"] is False  # nothing qualifies on the gas loop's own cycle
    # the path is the route the walk first took to that unit; the units it came to on the way are in visited
    assert seed["path"] == ["Gas machine", "Gas splitter", "Feed mixer", "Reactor bed", "Separator", "Column one",
                            "Loop two", "Liquid drum"]
    assert seed["visited"] == ["Gas machine", "Gas splitter", "Feed mixer", "Reactor bed", "Separator", "Gas tee",
                               "Loop one", "Column one", "Loop two", "Liquid drum"]
    assert seed["values"]["P_kPa"] == 150.0 and seed["values"]["composition"] == {"Comp-A": 1.0, "Comp-B": 0.0,
                                                                                  "Comp-C": 0.0}


def test_the_walk_reads_no_stream_twice_and_no_stream_an_estimate_reaches() -> None:
    hysys = SeedFake()
    for name in ("Fresh gas", "Fresh liquid"):
        hysys.streams[name].Temperature.value = None
    block = h.FakeBlock(hysys)
    seed = rc.cold_seed(block, flowsheet_record(), "LOOP-1")
    names = [s["name"] for s in seed["read"]]
    assert seed["found"] is False and len(names) == len(set(names)) == 2
    begun = {e.get("name") for e in block.log if e.get("event") == "begin"}
    assert not begun & {"Pumped liquid", "Loop two guess", "Loop three guess", "Gas to mixer"}
    # a record that lists one fresh stream as a feed of two units of the loop: it is read once
    units, record = _variant(**{"Reactor bed": (["Mixed feed", "Fresh gas"], ["Hot effluent"])})
    hysys = SeedFake(units)
    for name in ("Fresh gas", "Fresh liquid"):
        hysys.streams[name].Temperature.value = None
    seed = rc.cold_seed(h.FakeBlock(hysys), record, "LOOP-1")
    assert [s["name"] for s in seed["read"]] == ["Fresh gas", "Fresh liquid"]


def test_a_branch_that_never_returns_to_the_loop_is_not_walked() -> None:
    # a larger known inlet one unit nearer, on the side column, a branch that leaves the gas loop and never returns
    units, record = _variant(**{"Side column": (["Gas to side", "Side feed"], ["Side top", "Side bottom"])})
    hysys = SeedFake(units)
    known(hysys.streams["Side feed"], 35.0, 1900.0, 150.0, [0.1, 0.8, 0.1])
    block = h.FakeBlock(hysys)
    seed = rc.cold_seed(block, record, "LOOP-1")
    assert seed["found"] and (seed["source_stream"], seed["unit"]) == ("Fresh gas", "Feed mixer") and seed["own_loop"]
    assert "Side column" not in seed["visited"] and "Side feed" not in {e.get("name") for e in block.log}


def test_two_records_that_list_units_and_recycles_in_other_orders_give_the_same_seed() -> None:
    other = flowsheet_record(dict(reversed(list(UNITS.items()))), dict(reversed(list(LOOPS.items()))))
    for unknown in ((), ("Fresh gas",), ("Fresh gas", "Fresh liquid")):
        seeds = []
        for record in (flowsheet_record(), other):
            hysys = SeedFake()
            for name in unknown:
                hysys.streams[name].Temperature.value = None
            seeds.append({uid: rc.cold_seed(h.FakeBlock(hysys), record, uid) for uid in LOOPS})
        assert seeds[0] == seeds[1], unknown


def test_the_answer_cold_seed_and_its_fraction_row_are_checked() -> None:
    record = flowsheet_record()
    assert rc.check_params("seed", {"estimates": {"LOOP-1": "cold_seed"}}, record) == []
    text = " ".join(rc.check_params("seed", {"estimates": {"LOOP-1": "warm_seed"}}, record))
    assert "neither the answer 'cold_seed'" in text
    rows = rc.load_defaults()
    for bad in ("0", "2", "x", ""):
        broken = {**rows, "RECYCLE-SEED-FRACTION": {**rows["RECYCLE-SEED-FRACTION"], "value": bad}}
        assert rc.check_params("seed", {"estimates": {"LOOP-1": "cold_seed"}}, record, defaults=broken), bad
    other = {**rows, "RECYCLE-SEED-FRACTION": {**rows["RECYCLE-SEED-FRACTION"], "value": "0.05"}}
    hysys = SeedFake()
    seeded = rc.seed(h.FakeBlock(hysys), record, {"estimates": {"LOOP-1": "cold_seed"}}, defaults=other)
    assert seeded["ok"] and abs(hysys.streams["Loop one guess"].MolarFlow.value - 5.0) < 1e-12


def test_the_public_rule_reads_only() -> None:
    hysys = SeedFake()
    block = h.FakeBlock(hysys)
    seed = rc.cold_seed(block, flowsheet_record(), "LOOP-3")
    assert seed["found"] and seed["source_stream"] == "Fresh liquid"
    assert seed["values"]["composition"] == {"Comp-A": 1.0, "Comp-B": 0.0, "Comp-C": 0.0}
    assert not [e for e in block.log if "source" in e] and "hold" not in labels(block)


# -- amendment 22, 22.4, item 11: the cap written when a call gives none (RECYCLE-CAP-DEFAULT, every case) ----------


class CappedRecycleFake(RecycleFake):
    """A release closes each active Recycle in ``iterations`` passes when its cap allows them, else leaves it at its
    cap (state max_iterations)."""

    def step_solve(self) -> None:
        self.step_releases += 1
        for op in self.recycles.values():
            if op.IsIgnored:
                op.RecycleConvergence = 2
            elif self.iterations > op.MaximumIterationsValue:
                op.RecycleConvergence, op.IterationNumberValue = 3, op.MaximumIterationsValue
            else:
                op.RecycleConvergence, op.IterationNumberValue = 1, float(self.iterations)


def _cap_writes(block) -> list[dict]:
    return [e for e in block.log if e.get("label") == "recycle.MaximumIterationsValue.put" and e.get("event") == "begin"]


def test_a_close_with_no_cap_writes_the_default_row_and_converges_past_the_recycles_own_cap() -> None:
    """With no max_iterations the step writes the row RECYCLE-CAP-DEFAULT (origin DEFAULT): a closure that needs 25
    iterations converges, where the Recycle's own cap of 10 would stop it."""
    hysys = CappedRecycleFake(iterations=25)
    block = h.FakeBlock(hysys)
    record = rc.close(block, d0_record(), {"recycle": "LOOP-1"})
    assert record["ok"] and record["error"] is None, record["error"]
    r = record["result"]
    assert (r["state"], r["iterations"], r["max_iterations"]) == ("converged", 25, 30)
    assert r["settings_before"]["max_iterations"] == 10.0 and r["settings_written"] == {"max_iterations": 30.0}
    [write] = _cap_writes(block)
    assert (write["value"], write["source"], write["ref"]) == (30.0, "DEFAULT", "step_defaults.csv:RECYCLE-CAP-DEFAULT")
    assert hysys.recycles["Loop two"].MaximumIterationsValue == 10.0  # the other Recycle keeps its own


def test_a_given_cap_is_written_in_place_of_the_default_row() -> None:
    hysys = CappedRecycleFake(iterations=25)
    block = h.FakeBlock(hysys)
    record = rc.close(block, d0_record(), {"recycle": "LOOP-1", "max_iterations": 20})
    r = record["result"]
    assert record["ok"] and (r["state"], r["iterations"], r["max_iterations"]) == ("max_iterations", 20, 20)
    [write] = _cap_writes(block)
    assert (write["value"], write["source"], write["ref"]) == (20.0, "repair", "params.max_iterations")


def test_the_default_cap_row_is_checked_before_any_com_call() -> None:
    rows = rc.load_defaults()
    for value in ("", "9", "51", "12.5", "nan"):
        bad = {**rows, "RECYCLE-CAP-DEFAULT": {**rows["RECYCLE-CAP-DEFAULT"], "value": value}}
        block = h.FakeBlock(RecycleFake())
        record = rc.close(block, d0_record(), {"recycle": "LOOP-1"}, defaults=bad)
        assert record["error"]["class"] == "refused", value
        assert "RECYCLE-CAP-DEFAULT" in " ".join(record["error"]["problems"]) and block.log == []
    missing = {k: v for k, v in rows.items() if k != "RECYCLE-CAP-DEFAULT"}
    assert rc.check_params("close", {"recycle": "LOOP-1"}, d0_record(), defaults=missing)
    assert rc.check_params("close", {"recycle": "LOOP-1", "max_iterations": 20}, d0_record(), defaults=missing) == []


# -- the advising session's order P2-2 of Fri 4 Dec: an inlet of the loop that reads unknown is followed upstream -----
#
# The fresh gas now passes a warmer outside the loop before it joins the feed mixer. The warmed gas, a stream that a unit
# outside the loop makes, reads unknown, as a calculated stream can read under the caller's hold in round 0.

WARMED = {"Feed mixer": (["Warmed gas", "Gas to mixer", "Pumped liquid"], ["Mixed feed"]),
          "Gas warmer": (["Fresh gas"], ["Warmed gas"])}
TWO_WAYS_IN = {**WARMED, "Feed mixer": (["Compressed gas", "Gas to mixer", "Warmed gas", "Pumped liquid"],
                                        ["Mixed feed"])}


def test_an_inlet_that_reads_unknown_is_followed_upstream_to_the_fresh_feed() -> None:
    units, record = _variant(**WARMED)
    seed = rc.cold_seed(h.FakeBlock(SeedFake(units)), record, "LOOP-1")
    assert seed["found"] and seed["found_by"] == "fresh_feed_upstream" == rc.FOUND_BY[1] and seed["own_loop"]
    assert (seed["source_stream"], seed["unit"], seed["via_inlet"]) == ("Fresh gas", "Feed mixer", "Warmed gas")
    assert seed["path"] == ["Gas machine", "Gas splitter", "Feed mixer"] and seed["upstream_path"] == ["Gas warmer"]
    assert seed["upstream_visited"] == ["Gas warmer"] and [s["name"] for s in seed["read"]] == ["Warmed gas", "Fresh gas"]
    # mode seed writes the fresh gas's temperature, pressure and composition, and the row's share of its flow
    hysys = SeedFake(units)
    seeded = rc.seed(h.FakeBlock(hysys), record, {"estimates": {"LOOP-1": rc.COLD_SEED}})
    assert seeded["ok"], seeded["error"]
    assert seeded["result"]["recycles"]["LOOP-1"]["cold_seed"]["source_stream"] == "Fresh gas"
    s = hysys.streams["Loop one guess"]
    fraction = float(rc.load_defaults()["RECYCLE-SEED-FRACTION"]["value"])
    assert (s.Temperature.value, s.Pressure.value, s.x) == (30.0, 2000.0, [0.0, 0.9, 0.1])
    assert abs(s.MolarFlow.value - fraction * 100.0) < 1e-12


def test_the_fresh_feed_that_a_walk_upstream_chose_is_named_in_the_write_log() -> None:
    """Amendment 85, 85.4, item 5: each write-log line of a seed that a walk upstream took from a fresh feed names
    that feed after the rule's name; a seed copied from an inlet of a unit of the loop keeps the rule's name alone."""
    units, record = _variant(**WARMED)
    block = h.FakeBlock(SeedFake(units))
    seeded = rc.seed(block, record, {"estimates": {"LOOP-1": rc.COLD_SEED, "LOOP-2": rc.COLD_SEED}})
    assert seeded["ok"], seeded["error"]
    recycles = seeded["result"]["recycles"]
    assert recycles["LOOP-1"]["cold_seed"]["found_by"] == "fresh_feed_upstream"
    lines = [e for e in block.log if "source" in e and e["name"] == "Loop one guess"]
    assert len(lines) == 4 and {(e["source"], e["ref"]) for e in lines} == {
        ("rule", "recycle_step.cold_seed:fresh_feed_upstream:Fresh gas")}
    # the next Recycle of the same call copies an inlet of a unit of its loop: its lines keep the rule's name alone
    # (the review of item 5 (5): the ref is set again for each Recycle)
    seed_two = recycles["LOOP-2"]["cold_seed"]
    assert (seed_two["found_by"], seed_two["source_stream"]) == ("loop_unit_inlet", "Fresh liquid")
    lines = [e for e in block.log if "source" in e and e["name"] == "Loop two guess"]
    assert len(lines) == 4 and {(e["source"], e["ref"]) for e in lines} == {("rule", "recycle_step.cold_seed")}
    # the same loop with a known inlet at the feed mixer: the seed copies it, under the rule's name alone
    units, record = _variant(**{**WARMED, "Feed mixer": (["Warmed gas", "Gas to mixer", "Pumped liquid", "Second gas"],
                                                         ["Mixed feed"])})
    hysys = SeedFake(units)
    known(hysys.streams["Second gas"], 40.0, 1500.0, 5.0, [0.0, 0.5, 0.5])
    block = h.FakeBlock(hysys)
    seeded = rc.seed(block, record, {"estimates": {"LOOP-1": rc.COLD_SEED}})
    assert seeded["ok"] and seeded["result"]["recycles"]["LOOP-1"]["cold_seed"]["found_by"] == "loop_unit_inlet"
    lines = [e for e in block.log if "source" in e and e["name"] == "Loop one guess"]
    assert len(lines) == 4 and {(e["source"], e["ref"]) for e in lines} == {("rule", "recycle_step.cold_seed")}


def test_the_nearest_distance_of_the_loop_wins_and_a_known_inlet_there_comes_first() -> None:
    # a known inlet one unit further round the loop, with a larger flow: the fresh gas upstream of the nearer unit wins
    units, record = _variant(**WARMED, **{"Reactor bed": (["Mixed feed", "Late feed"], ["Hot effluent"])})
    hysys = SeedFake(units)
    known(hysys.streams["Late feed"], 45.0, 1800.0, 900.0, [0.2, 0.7, 0.1])
    seed = rc.cold_seed(h.FakeBlock(hysys), record, "LOOP-1")
    assert (seed["found_by"], seed["source_stream"], seed["unit"]) == ("fresh_feed_upstream", "Fresh gas", "Feed mixer")
    assert "Late feed" not in {s["name"] for s in seed["read"]}
    # a known inlet at the same distance, with a smaller flow: it is taken, and nothing upstream is walked or read
    units, record = _variant(**{**WARMED, "Feed mixer": (["Warmed gas", "Gas to mixer", "Pumped liquid", "Second gas"],
                                                         ["Mixed feed"])})
    hysys = SeedFake(units)
    known(hysys.streams["Second gas"], 40.0, 1500.0, 5.0, [0.0, 0.5, 0.5])
    block = h.FakeBlock(hysys)
    seed = rc.cold_seed(block, record, "LOOP-1")
    assert (seed["found_by"], seed["source_stream"], seed["via_inlet"]) == ("loop_unit_inlet", "Second gas", None)
    assert seed["upstream_path"] == [] and seed["upstream_visited"] == []
    assert "Fresh gas" not in {e.get("name") for e in block.log}


def test_upstream_the_fewest_units_win_then_the_largest_flow_then_the_first_name() -> None:
    def walk(units: dict, extra_flow: float = 400.0, fresh_known: bool = True) -> tuple[dict, h.FakeBlock]:
        units, record = _variant(**units)
        hysys = SeedFake(units)
        known(hysys.streams["Extra gas"], 20.0, 3000.0, extra_flow, [0.1, 0.8, 0.1])
        if not fresh_known:
            hysys.streams["Fresh gas"].Temperature.value = None
        block = h.FakeBlock(hysys)
        return rc.cold_seed(block, record, "LOOP-1"), block

    # two inlets of the feed mixer read unknown: the warmed gas, one unit from the fresh gas; the compressed gas, two
    # units from the extra gas, which has the larger flow
    far = {**TWO_WAYS_IN, "Gas booster": (["Cooled gas"], ["Compressed gas"]), "Gas cooler": (["Extra gas"], ["Cooled gas"])}
    seed, _ = walk(far)
    assert (seed["source_stream"], seed["via_inlet"], seed["upstream_path"]) == ("Fresh gas", "Warmed gas", ["Gas warmer"])
    assert seed["upstream_visited"] == ["Gas booster", "Gas warmer"]  # one distance up; its order by name: a test below
    seed, block = walk(far, fresh_known=False)
    assert (seed["source_stream"], seed["unit"], seed["via_inlet"]) == ("Extra gas", "Feed mixer", "Compressed gas")
    assert seed["upstream_path"] == ["Gas booster", "Gas cooler"] and seed["found_by"] == "fresh_feed_upstream"
    assert seed["upstream_visited"] == ["Gas booster", "Gas warmer", "Gas cooler"]
    assert "Cooled gas" not in {e.get("name") for e in block.log}  # a stream between two units is walked through
    # both one unit upstream: the larger flow first, whatever its name; at equal flow (100 each) the first name
    near = {**TWO_WAYS_IN, "Gas booster": (["Extra gas"], ["Compressed gas"])}
    expected = {400.0: ("Extra gas", "Compressed gas", ["Gas booster"]),
                50.0: ("Fresh gas", "Warmed gas", ["Gas warmer"]),
                100.0: ("Extra gas", "Compressed gas", ["Gas booster"])}
    for extra_flow, (source, via, chain) in expected.items():
        seed, _ = walk(near, extra_flow=extra_flow)
        assert (seed["source_stream"], seed["via_inlet"], seed["upstream_path"]) == (source, via, chain), extra_flow


def test_a_fresh_feed_upstream_that_reads_unknown_is_not_taken_and_the_walk_goes_on() -> None:
    units, record = _variant(**WARMED)
    hysys = SeedFake(units)
    hysys.streams["Fresh gas"].Temperature.value = None
    seed = rc.cold_seed(h.FakeBlock(hysys), record, "LOOP-1")
    # nothing on the gas loop's own cycle: the walk goes on, through the liquid loop's Recycle, to the fresh liquid
    assert (seed["found_by"], seed["source_stream"], seed["own_loop"]) == ("loop_unit_inlet", "Fresh liquid", False)
    assert seed["upstream_visited"] == ["Gas warmer"]
    # the fresh liquid passes a warmer outside the loops too: it is followed upstream from the liquid drum
    units, record = _variant(**WARMED, **{"Liquid drum": (["Warmed liquid", "Loop two guess", "Loop three guess"],
                                                          ["Drum out"]),
                                          "Liquid warmer": (["Fresh liquid"], ["Warmed liquid"])})
    hysys = SeedFake(units)
    hysys.streams["Fresh gas"].Temperature.value = None
    seed = rc.cold_seed(h.FakeBlock(hysys), record, "LOOP-1")
    assert (seed["found_by"], seed["own_loop"], seed["unit"]) == ("fresh_feed_upstream", False, "Liquid drum")
    assert (seed["source_stream"], seed["via_inlet"], seed["upstream_path"]) == ("Fresh liquid", "Warmed liquid",
                                                                                 ["Liquid warmer"])
    assert seed["upstream_visited"] == ["Gas warmer", "Liquid warmer"]
    # and where the fresh liquid reads unknown as well: no seed, and the record says why
    hysys.streams["Fresh liquid"].Temperature.value = None
    seed = rc.cold_seed(h.FakeBlock(hysys), record, "LOOP-1")
    assert seed["found"] is False and seed["path"] == [] and "found_by" not in seed
    assert seed["upstream_visited"] == ["Gas warmer", "Liquid warmer"]
    assert [s["name"] for s in seed["read"]] == ["Warmed gas", "Fresh gas", "Warmed liquid", "Fresh liquid"]
    assert "fresh feed stream upstream" in seed["reason"]


SORT_APART = {"Feed mixer": (["A gas", "B gas", "Gas to mixer", "Pumped liquid"], ["Mixed feed"]),
              "Z warmer": (["Fresh gas"], ["A gas"]), "Y booster": (["Extra gas"], ["B gas"])}
TWO_TAKERS = {**WARMED, "Gas warmer": (["Fresh gas"], ["Warmed gas", "Warmed bleed"]),
              "Reactor bed": (["Mixed feed", "Warmed bleed"], ["Hot effluent"])}


def _unknown_fresh_gas(hysys: SeedFake) -> None:
    hysys.streams["Fresh gas"].Temperature.value = None


def test_the_walk_upstream_gives_the_same_seed_whatever_order_the_record_lists_things_in() -> None:
    """Units, each unit's feeds and products, and the Recycles listed the other way round: the same seed and the same
    record of the walk (the review of P2-2, its finding 1, for the last two layouts)."""
    def extra(flow: float):
        return lambda hysys: known(hysys.streams["Extra gas"], 20.0, 3000.0, flow, [0.1, 0.8, 0.1])

    near = {**UNITS, **TWO_WAYS_IN, "Gas booster": (["Extra gas"], ["Compressed gas"])}
    cases = [(near, extra(flow), "fresh_feed_upstream") for flow in (400.0, 100.0, 50.0)]
    cases += [({**UNITS, **SORT_APART}, _unknown_fresh_gas, "loop_unit_inlet"),
              ({**UNITS, **TWO_TAKERS}, _unknown_fresh_gas, "loop_unit_inlet")]
    for n, (units, setup, found_by) in enumerate(cases):
        other = {name: (f[::-1], p[::-1]) for name, (f, p) in reversed(list(units.items()))}
        seeds = []
        for listed, loops in ((units, LOOPS), (other, dict(reversed(list(LOOPS.items()))))):
            hysys = SeedFake(listed)
            setup(hysys)
            seeds.append(rc.cold_seed(h.FakeBlock(hysys), flowsheet_record(listed, loops), "LOOP-1"))
        assert seeds[0] == seeds[1] and seeds[0]["found_by"] == found_by, n


def test_upstream_the_units_at_one_distance_go_by_name_and_each_unit_and_stream_is_taken_once() -> None:
    """The review of P2-2, its finding 1. The feed mixer's inlets sort in the other order than the units that make
    them: those units are walked by their own names. The warmer feeds two units of the loop, at two distances: it is
    walked once, and the fresh gas read once."""
    units, record = _variant(**SORT_APART)
    hysys = SeedFake(units)
    _unknown_fresh_gas(hysys)  # the extra gas reads unknown as well
    seed = rc.cold_seed(h.FakeBlock(hysys), record, "LOOP-1")
    assert seed["upstream_visited"] == ["Y booster", "Z warmer"]
    assert [s["name"] for s in seed["read"]] == ["A gas", "B gas", "Extra gas", "Fresh gas", "Fresh liquid"]
    assert (seed["found_by"], seed["source_stream"], seed["own_loop"]) == ("loop_unit_inlet", "Fresh liquid", False)
    units, record = _variant(**TWO_TAKERS)
    hysys = SeedFake(units)
    _unknown_fresh_gas(hysys)
    seed = rc.cold_seed(h.FakeBlock(hysys), record, "LOOP-1")
    assert seed["upstream_visited"] == ["Gas warmer"]
    assert [s["name"] for s in seed["read"]] == ["Warmed gas", "Fresh gas", "Warmed bleed", "Fresh liquid"]
    assert (seed["found_by"], seed["source_stream"], seed["own_loop"]) == ("loop_unit_inlet", "Fresh liquid", False)


# -- (q1) of amendment 82, 82.4: the release that closes a Recycle has a deadline that grows with its cap ------------


class SessionTimeout(Exception):
    """By its name, the door's error for a solve that has not settled by its deadline (one of SESSION_ERRORS)."""


class DoorBlock(h.FakeBlock):
    """``h.FakeBlock`` with the door's deadline where the door's block reads it at each release and wait
    (``block.door.release_deadline_s``, B-S1's ``spec_loop/writer.py``): each release and wait notes the deadline in
    effect. ``fails``: the release raises, as a release that outlasts its deadline does. ``fails_after``: the call of
    that label raises after it has run, as a COM error after a write that took effect does."""

    def __init__(self, hysys, door_s: float = 120.0, fails: bool = False, fails_after: str | None = None) -> None:
        super().__init__(hysys)
        self.door = SimpleNamespace(release_deadline_s=door_s)
        self.seen: list[tuple[str, float]] = []
        self.fails = fails
        self.fails_after = fails_after

    def call(self, label, fn, record):
        out = super().call(label, fn, record)
        if label == self.fails_after:
            raise RuntimeError(f"{label}: the call returned an error after it ran")
        return out

    def release(self) -> dict:
        self.seen.append(("release", self.door.release_deadline_s))
        if self.fails:
            raise SessionTimeout(f"the solve had not settled {self.door.release_deadline_s} s after the release")
        return super().release()

    def wait_idle(self) -> dict:
        self.seen.append(("wait_idle", self.door.release_deadline_s))
        return super().wait_idle()


def _pass_rows() -> tuple[float, float, float]:
    rows = rc.load_defaults()
    per_pass, margin, cap = (float(rows[r]["value"]) for r in (rc.PASS_ROW, rc.PASS_MARGIN_ROW, rc.CAP_DEFAULT_ROW))
    return per_pass, margin, cap


def test_the_release_that_closes_a_recycle_has_its_cap_times_a_pass_as_its_deadline() -> None:
    """With no measure, each of the cap's passes is given the row RECYCLE-PASS-S: the release and the wait run under
    the cap times it, and the door's own deadline is set back after. The record says which deadline was in effect;
    a caller's clock check counts the same seconds before the release."""
    per_pass, _margin, cap = _pass_rows()
    n = len(rc.columns(d0_record()))
    block = DoorBlock(CappedRecycleFake(iterations=25), door_s=1.0)
    record = rc.close(block, d0_record(), {"recycle": "LOOP-1"})
    assert record["ok"], record["error"]
    assert block.seen == [("release", cap * per_pass), ("wait_idle", cap * per_pass)]
    assert block.door.release_deadline_s == 1.0
    seconds = cap * per_pass
    assert record["release_deadline"] == {"seconds": seconds, "call_s": seconds, "close_s": (2 + 2 * n) * seconds,
                                          "waits": 2 + n, "runs": n, "read_back_s": None, "per_pass_s": per_pass,
                                          "cap": cap, "pass_s": None, "columns": n, "rule": rc.DEADLINE_RULE,
                                          "door_s": 1.0, "in_effect_s": seconds, "applied": True}
    assert rc.recycle_release_deadline()["seconds"] == rc.recycle_release_deadline(cap)["seconds"] == cap * per_pass


def test_a_caller_with_a_measured_pass_raises_the_doors_deadline_around_the_close_and_the_longer_one_holds() -> None:
    """The measure with its margin where that is longer than the row; the caller's raise holds inside the close
    where it is longer than the close's own, and both are set back after."""
    per_pass, margin, _cap = _pass_rows()
    for pass_s, each in ((per_pass, margin * per_pass), (per_pass / (2 * margin), per_pass)):
        measured = rc.recycle_release_deadline(20, pass_s=pass_s)
        assert (measured["pass_s"], measured["per_pass_s"], measured["seconds"]) == (pass_s, each, 20 * each), pass_s
        block = DoorBlock(CappedRecycleFake(iterations=15))
        with rc.raised_release_deadline(block.door, measured["seconds"]) as outer:
            record = rc.close(block, d0_record(), {"recycle": "LOOP-1", "max_iterations": 20})
        assert record["ok"], record["error"]
        assert outer == {"door_s": 120.0, "in_effect_s": max(120.0, 20 * each), "applied": True}
        assert {s for _, s in block.seen} == {max(120.0, 20 * each, 20 * per_pass)}
        assert record["release_deadline"]["door_s"] == max(120.0, 20 * each)
        assert block.door.release_deadline_s == 120.0


def test_a_clock_check_counts_every_wait_of_a_close() -> None:
    """Mode close waits at most twice plus once after each column's run, and runs each column under the same deadline
    (amendment 87, 87.3): ``close_s`` counts them all."""
    per_pass, _margin, cap = _pass_rows()
    deadline = rc.recycle_release_deadline(columns=2)
    assert (deadline["cap"], deadline["waits"], deadline["runs"], deadline["seconds"], deadline["close_s"]) == (
        cap, 4, 2, cap * per_pass, 6 * deadline["seconds"])
    block = DoorBlock(RecycleFake(column_drops=True))
    record = rc.close(block, d0_record(), {"recycle": "LOOP-1"})
    assert record["ok"], record["error"]
    assert len(block.seen) == 3 <= record["release_deadline"]["waits"] == 2 + len(rc.columns(d0_record()))


def test_a_clock_check_counts_the_deadline_in_effect_and_the_doors_read_back() -> None:
    """The review of 87.3, low 1: each release, wait and run of a close stands under the deadline in effect, the
    door's own where that is longer than the cap's (the close never lowers it), and the release's read-back of the
    close's writes has a deadline of the door's own: ``close_s`` counts both where they are given, and mode close
    gives both from its door."""
    plain = rc.recycle_release_deadline(columns=2)
    longer = rc.recycle_release_deadline(columns=2, door_s=1e6, read_back_s=60.0)
    assert (longer["call_s"], longer["close_s"], longer["read_back_s"]) == (1e6, 6 * 1e6 + 60.0, 60.0)
    shorter = rc.recycle_release_deadline(columns=2, door_s=1.0)
    assert (shorter["call_s"], shorter["close_s"], shorter["read_back_s"]) == (plain["seconds"], plain["close_s"],
                                                                         None)
    n = len(rc.columns(d0_record()))
    block = DoorBlock(CappedRecycleFake(iterations=4), door_s=1e6)
    block.door.read_back_s = 60.0
    record = rc.close(block, d0_record(), {"recycle": "LOOP-1"})
    assert record["ok"], record["error"]
    deadline = record["release_deadline"]
    assert (deadline["call_s"], deadline["read_back_s"], deadline["close_s"]) == (1e6, 60.0, (2 + 2 * n) * 1e6 + 60.0)


def test_an_undo_after_the_recycle_is_switched_on_releases_under_the_same_deadline() -> None:
    """The ``IsIgnored`` write takes effect and its call then raises: the undo's release, with the Recycle maybe
    iterating, waits under the raised deadline, and the record names the deadline in effect."""
    per_pass, _margin, cap = _pass_rows()
    block = DoorBlock(CappedRecycleFake(iterations=25), fails_after="recycle.IsIgnored.put")
    record = rc.close(block, d0_record(), {"recycle": "LOOP-1"})
    error = record["error"]
    assert not record["ok"] and error["class"] == "RuntimeError" and error["activated"] is True
    assert error["undo"] == {"released": True} and error["fatal"] is False
    assert block.seen == [("release", cap * per_pass)] and block.door.release_deadline_s == 120.0
    assert (record["release_deadline"]["door_s"], record["release_deadline"]["in_effect_s"],
            record["release_deadline"]["applied"]) == (120.0, cap * per_pass, True)


def test_close_keeps_the_signature_that_b_s1s_stand_in_mirrors() -> None:
    """A caller's measure of a pass reaches mode close through the door (:func:`raised_release_deadline`), not
    through a new parameter: B-S1's stand-in mirrors this signature, and its test compares the two."""
    assert list(inspect.signature(rc.close).parameters) == ["block", "d0_record", "params", "defaults", "clock"]


def test_the_doors_own_longer_deadline_is_never_lowered() -> None:
    block = DoorBlock(CappedRecycleFake(iterations=4), door_s=1e6)
    record = rc.close(block, d0_record(), {"recycle": "LOOP-1"})
    assert record["ok"], record["error"]
    assert {s for _, s in block.seen} == {1e6} and block.door.release_deadline_s == 1e6
    assert record["release_deadline"]["in_effect_s"] == 1e6 and record["release_deadline"]["seconds"] < 1e6


def test_a_column_run_while_the_recycle_iterates_waits_under_the_same_deadline() -> None:
    per_pass, _margin, cap = _pass_rows()
    block = DoorBlock(RecycleFake(column_drops=True))
    record = rc.close(block, d0_record(), {"recycle": "LOOP-1"})
    assert record["ok"] and record["result"]["columns"]["Column one"]["runs"] == 1, record["error"]
    assert record["result"]["columns"]["Column one"]["run_deadline_s"] is None  # no session deadline: unbounded
    assert block.seen == [("release", cap * per_pass), ("wait_idle", cap * per_pass), ("wait_idle", cap * per_pass)]
    assert block.door.release_deadline_s == 120.0


class DeadlineSession:
    """The door's session as a column's run inside the close meets it (``session.deadline`` of the shared session
    module, ``sketch2sim/optim/hysys/session.py``): notes each deadline's seconds in the block's ``seen`` and the
    deadline that a call runs inside; ``times_out`` raises ``SessionTimeout`` on leaving, as the session does once it
    has ended its own HYSYS."""

    def __init__(self, seen: list, times_out: bool = False) -> None:
        self.seen, self.times_out, self.inside = seen, times_out, None

    @contextmanager
    def deadline(self, seconds: float):
        self.seen.append(("deadline", seconds))
        self.inside = seconds
        try:
            yield
        finally:
            self.inside = None
        if self.times_out:
            raise SessionTimeout(f"no answer within {seconds} s: PID 0 killed")


def test_a_columns_own_run_while_the_recycle_iterates_stands_under_the_deadline_in_effect() -> None:
    """Amendment 87, 87.3: the column's own run inside the close stands under the session's deadline in effect (the
    door's release deadline, which the close has raised), not under the wall alone; the run and the wait after it
    under the same seconds, and the door's deadline set back after."""
    per_pass, _margin, cap = _pass_rows()
    hysys = RecycleFake(column_drops=True)
    block = DoorBlock(hysys, door_s=1.0)  # the cap's deadline is in effect whatever the pass row
    block.door.session = session = DeadlineSession(block.seen)
    column = hysys.cfs["Column one"]
    inside = []
    run = column.Run
    column.Run = lambda: (inside.append(session.inside), run())[-1]
    record = rc.close(block, d0_record(), {"recycle": "LOOP-1"})
    assert record["ok"] and record["result"]["columns"]["Column one"]["runs"] == 1, record["error"]
    assert inside == [cap * per_pass] and session.inside is None
    assert block.seen == [("release", cap * per_pass), ("wait_idle", cap * per_pass), ("deadline", cap * per_pass),
                          ("wait_idle", cap * per_pass)]
    assert record["result"]["columns"]["Column one"]["run_deadline_s"] == cap * per_pass
    assert block.door.release_deadline_s == 1.0


def test_a_columns_own_run_that_outlasts_its_deadline_ends_the_close_fatally_and_names_the_deadline() -> None:
    """The session ends its own HYSYS once the run outlasts the deadline in effect: the close ends in a fatal
    ``SessionTimeout`` with no undo, the record names the deadline in effect, and the door's deadline is set back."""
    per_pass, _margin, cap = _pass_rows()
    hysys = RecycleFake(column_drops=True)
    block = DoorBlock(hysys, door_s=1.0)
    block.door.session = DeadlineSession(block.seen, times_out=True)
    record = rc.close(block, d0_record(), {"recycle": "LOOP-1"})
    error = record["error"]
    assert not record["ok"] and error["class"] == "SessionTimeout" and error["fatal"] is True, error
    assert error["undo"] == {} and error["released"] and error["activated"]
    assert block.seen[-1] == ("deadline", cap * per_pass) and hysys.cfs["Column one"].runs == 1  # it stops there
    assert record["result"] is None
    assert record["release_deadline"]["in_effect_s"] == cap * per_pass and block.door.release_deadline_s == 1.0


def test_a_release_that_raises_sets_the_doors_deadline_back_and_the_record_keeps_the_one_in_effect() -> None:
    per_pass, _margin, cap = _pass_rows()
    block = DoorBlock(CappedRecycleFake(iterations=25), fails=True)
    record = rc.close(block, d0_record(), {"recycle": "LOOP-1"})
    error = record["error"]
    assert not record["ok"] and error["class"] == "SessionTimeout" and error["released"]
    assert error["fatal"] is True and error["undo"] == {}
    assert block.door.release_deadline_s == 120.0
    assert record["release_deadline"]["in_effect_s"] == cap * per_pass and record["release_deadline"]["applied"]


def test_a_block_without_the_doors_deadline_keeps_its_own_and_the_record_says_so() -> None:
    per_pass, _margin, cap = _pass_rows()
    record = rc.close(h.FakeBlock(CappedRecycleFake(iterations=25)), d0_record(), {"recycle": "LOOP-1"})
    assert record["ok"], record["error"]
    assert record["release_deadline"]["seconds"] == cap * per_pass
    assert (record["release_deadline"]["applied"], record["release_deadline"]["in_effect_s"]) == (False, None)


def test_a_bad_measure_cap_or_count_is_a_named_stop_and_a_bad_pass_row_is_refused_before_any_call() -> None:
    rows = rc.load_defaults()
    bad_inputs = [{"pass_s": v} for v in (0.0, -1.0, float("nan"), float("inf"), "5", True)]
    bad_inputs += [{"cap": v} for v in (0, -3, float("nan"), float("inf"), True, "30")]
    bad_inputs += [{"columns": v} for v in (-1, 1.5, True, "2")]
    bad_inputs += [{"door_s": v} for v in (0.0, -1.0, float("nan"), float("inf"), True, "120")]
    bad_inputs += [{"read_back_s": v} for v in (-1.0, float("nan"), float("inf"), True, "60")]
    for kwargs in bad_inputs:
        with pytest.raises(rc.RecycleStepError) as stop:
            rc.recycle_release_deadline(**kwargs)
        assert next(iter(kwargs)) in " ".join(stop.value.problems), kwargs
    door = SimpleNamespace(release_deadline_s=120.0)
    for seconds in (float("nan"), float("inf"), "600"):
        with rc.raised_release_deadline(door, seconds) as in_effect:
            assert (in_effect["applied"], door.release_deadline_s) == (False, 120.0), seconds
    for row, value in ((rc.PASS_ROW, "0"), (rc.PASS_ROW, ""), (rc.PASS_ROW, "nan"), (rc.PASS_MARGIN_ROW, "0.5"),
                       (rc.PASS_MARGIN_ROW, "2.9")):
        bad = {**rows, row: {**rows[row], "value": value}}
        block = DoorBlock(CappedRecycleFake())
        record = rc.close(block, d0_record(), {"recycle": "LOOP-1"}, defaults=bad)
        assert record["error"]["class"] == "refused" and row in " ".join(record["error"]["problems"]), (row, value)
        assert block.log == []
    missing = {k: v for k, v in rows.items() if k != rc.PASS_MARGIN_ROW}
    assert rc.check_params("close", {"recycle": "LOOP-1"}, d0_record(), defaults=missing)
