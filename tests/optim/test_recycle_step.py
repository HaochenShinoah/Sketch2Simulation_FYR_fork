"""Stand-in tests of the general recycle step (task 7): an invented case with two Recycles and its columns, the door's
block as the step calls it (every label must be a registry id), and test (b) of task 2 on this step's code path."""

from __future__ import annotations

from types import SimpleNamespace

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
    writes = {e["label"]: e["source"] for e in block.log if e.get("access") == "put"}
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
    assert "hold" not in labels(block) and not [e for e in block.log if e.get("access") == "put"]


def test_every_column_is_tested_and_one_that_lost_convergence_is_run_once() -> None:
    hysys = RecycleFake(column_drops=True, columns=("Column one", "Column two"))
    block = h.FakeBlock(hysys)
    record = rc.close(block, d0_record(columns=("Column one", "Column two")), {"recycle": "LOOP-2"})
    assert record["ok"] and record["result"]["columns_converged"] == {"Column one": True, "Column two": True}
    assert [cf.runs for cf in hysys.cfs.values()] == [1, 1] and record["result"]["settings_written"] == {}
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
