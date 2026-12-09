from __future__ import annotations

import contextlib
import copy
import inspect
import json
import math
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from sketch2sim.optim.spec_loop import __main__ as command
from sketch2sim.optim.spec_loop import column_step, free_rounds, stage, step_calls
from sketch2sim.optim.spec_loop.free_rounds import checkpoint_stem

from . import test_spec_loop_stage as stage_tests
from .standin_fork_build import no_real_hysys  # noqa: F401 - the autouse guard

stage_chain = stage_tests.chain

RECYCLES = {
    "RCY-1": ("Compressed Gas", "Recycle Gas"),
    "RCY-2": ("Column Bottoms", "Bottoms Return"),
}
BED, BED_UNIT, BED_IN, BED_OUT = "R-1 Bed", "R-1", "Purge Gas", "Reacted Gas"
PLAN = {"without_column": ["RCY-1"], "through_column": ["RCY-2"]}
LONG_ORDER = [
    "round0",
    "reaction",
    "column_start",
    "open_loop",
    "recycle:RCY-1",
    "reaction_resize",
    "column_final",
    "recycle:RCY-2",
    "reaction_closed",
]
CAP_ROWS = {
    "RECYCLE-CAP-MIN": {"value": "5"},
    "RECYCLE-CAP-MAX": {"value": "200"},
    "RECYCLE-CAP-DEFAULT": {"value": "30"},
    "RECYCLE-PASS-S": {"value": "1"},
    "RECYCLE-PASS-MARGIN": {"value": "3"},
}
SEED = (
    ("T_C", "Temperature", "C", "material_stream.Temperature.SetValue.call.3", 40.0),
    ("P_kPa", "Pressure", "kPa", "material_stream.Pressure.SetValue.call", 500.0),
    (
        "molar_flow_kgmole_h",
        "MolarFlow",
        "kgmole/h",
        "material_stream.MolarFlow.SetValue.call.2",
        10.0,
    ),
)


def _op(type_: str, inlet: str, outlet: str) -> dict[str, Any]:
    return {
        "type": type_,
        "feeds": [inlet],
        "products": [outlet],
        "energy": [],
        "ports": {"FeedStream": [inlet], "ProductStream": [outlet]},
    }


def long_record(record: dict[str, Any]) -> None:
    ops = record["structure_operations"]
    for name, (inlet, estimate) in RECYCLES.items():
        ops[name] = _op("recycle", inlet, estimate)
    ops[BED] = _op("pfreactorop", BED_IN, BED_OUT)
    for estimate, product in (
        ("Recycle Gas", "Cooled Feed"),
        ("Bottoms Return", "Column Feed"),
    ):
        for op in ops.values():
            if product in (op.get("products") or []):
                op["feeds"] = [*(op.get("feeds") or []), estimate]
    record["recycles"] = {
        name: {"hysys_name": name, "recycle_convergence": 2, "is_ignored": True}
        for name in RECYCLES
    }
    units = record.setdefault("handle_table", {}).setdefault("units", {})
    for name, (inlet, estimate) in RECYCLES.items():
        units[name] = {
            "type": "recycle",
            "hysys_name": name,
            "estimate": {"hysys_name": estimate},
            "inlet": inlet,
            "tear_stream": estimate,
        }
    completion = record.setdefault("completion", {})
    completion["tears"] = [
        {"stream_id": estimate, "recycle_unit": name}
        for name, (_, estimate) in RECYCLES.items()
    ]
    completion["substitute_units"] = [
        {
            "unit_id": BED_UNIT,
            "objects": [
                {
                    "hysys_name": BED,
                    "type": "pfreactorop",
                    "feeds": [BED_IN],
                    "products": [BED_OUT],
                }
            ],
        }
    ]


class RecycleSteps:
    STEP = "recycle"
    COLD_SEED = "cold_seed"
    STATES = {0: "unconverged", 1: "converged", 2: "ignored", 3: "max_iterations"}

    def __init__(self, plan=None):
        self.plan = copy.deepcopy(plan or PLAN)
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def load_defaults(self, path=None):
        return copy.deepcopy(CAP_ROWS)

    def recycles(self, d0_record):
        units = (d0_record.get("handle_table") or {}).get("units") or {}
        return {
            uid: {
                "hysys_name": u["hysys_name"],
                "estimate": u["estimate"]["hysys_name"],
                "inlet": u.get("inlet", ""),
                "tear_stream": u.get("tear_stream", ""),
            }
            for uid, u in units.items()
            if isinstance(u, dict) and u.get("type") == "recycle"
        }

    def closing_order(self, d0_record, order=None):
        self.calls.append(("closing_order", {"order": order}))
        return {
            "order": list(order or self.recycles(d0_record)),
            "without_column": list(self.plan["without_column"]),
            "through_column": list(self.plan["through_column"]),
            "loops": {},
            "columns": [],
        }

    def check_params(self, mode, params, d0_record, *, defaults=None):
        known = self.recycles(d0_record)
        if mode == "seed":
            estimates = params.get("estimates") or {}
            return [f"{u!r} is not a Recycle" for u in estimates if u not in known]
        problems = [
            f"params: unknown key {k!r}"
            for k in params
            if k not in ("recycle", "max_iterations", "sensitivity")
        ]
        if params.get("recycle") not in known:
            problems.append(f"params.recycle: {params.get('recycle')!r}")
        cap = params.get("max_iterations")
        if cap is not None and not (isinstance(cap, int) and 5 <= cap <= 200):
            problems.append(f"params.max_iterations: {cap!r}")
        return problems

    def seed(
        self,
        block,
        d0_record,
        params,
        *,
        defaults=None,
        held_by_caller=False,
        clock=time.monotonic,
    ):
        self.calls.append(
            ("seed", {"params": params, "held_by_caller": held_by_caller})
        )
        order = list(d0_record["component_order"])
        fs = block.call(
            "simulation_case.Flowsheet.get", lambda: block.case.Flowsheet, {}
        )
        result: dict[str, Any] = {"recycles": {}, "held": True}
        for uid, place in self.recycles(d0_record).items():
            if (params.get("estimates") or {}).get(uid) != self.COLD_SEED:
                continue
            name = place["estimate"]
            stream = block.call(
                "collection.Item.get",
                lambda n=name: fs.MaterialStreams.Item(n),
                {"name": name, "collection": "flowsheet.MaterialStreams"},
            )
            written = {}
            for key, member, unit, label, value in SEED:
                block.call(
                    label,
                    lambda m=member, v=value, u=unit: getattr(stream, m).SetValue(v, u),
                    {
                        "object_kind": "material_stream",
                        "member": f"{member}.SetValue",
                        "access": "call",
                        "value": value,
                        "unit": unit,
                        "source": "rule",
                        "ref": "recycle_step.cold_seed",
                        "name": name,
                    },
                )
                written[key] = value
            x = [1.0 / len(order)] * len(order)
            block.call(
                "material_stream.ComponentMolarFraction.SetValues.call",
                lambda s=stream: s.ComponentMolarFraction.SetValues(x, ""),
                {
                    "object_kind": "material_stream",
                    "member": "ComponentMolarFraction.SetValues",
                    "access": "call",
                    "value": x,
                    "source": "rule",
                    "ref": "recycle_step.cold_seed",
                    "name": name,
                },
            )
            result["recycles"][uid] = {"estimate_stream": name, "written": written}
        result["held_by_caller"] = held_by_caller
        return {
            "step": "recycle",
            "mode": "seed",
            "params": dict(params),
            "result": result,
            "ok": True,
            "seconds": 0.0,
            "error": None,
        }

    def _operation(self, block, fs, name):
        return block.call(
            "flowsheet.Operations.Item.get",
            lambda: fs.Operations.Item(name),
            {"name": name},
        )

    def _state(self, block, op, name):
        code = block.call(
            "recycle.RecycleConvergence.get",
            lambda: op.RecycleConvergence,
            {"name": name},
        )
        return self.STATES[int(code)]

    def columns(self, d0_record):
        return [
            str(c["hysys_name"])
            for c in (d0_record.get("columns") or {}).values()
            if isinstance(c, dict) and c.get("hysys_name")
        ]

    def recycle_release_deadline(
        self,
        cap=None,
        *,
        pass_s=None,
        columns=0,
        defaults=None,
        door_s=None,
        read_back_s=None,
    ):
        rows = self.load_defaults() if defaults is None else defaults
        per_pass = float(rows["RECYCLE-PASS-S"]["value"])
        margin = float(rows["RECYCLE-PASS-MARGIN"]["value"])
        if cap is None:
            cap = float(rows["RECYCLE-CAP-DEFAULT"]["value"])
        if pass_s is not None:
            per_pass = max(per_pass, margin * float(pass_s))
        seconds = float(cap) * per_pass
        call_s = seconds if door_s is None else max(seconds, float(door_s))
        back = None if read_back_s is None else float(read_back_s)
        return {
            "seconds": seconds,
            "call_s": call_s,
            "close_s": (2 + 2 * columns) * call_s + (back or 0.0),
            "waits": 2 + columns,
            "runs": columns,
            "read_back_s": back,
            "per_pass_s": per_pass,
            "cap": float(cap),
            "pass_s": pass_s,
            "columns": columns,
            "rule": "recycle_step.recycle_release_deadline",
        }

    @contextlib.contextmanager
    def raised_release_deadline(self, door, seconds):
        before = getattr(door, "release_deadline_s", None)
        if not isinstance(before, (int, float)) or not math.isfinite(before):
            yield {"door_s": None, "in_effect_s": None, "applied": False}
            return
        if not isinstance(seconds, (int, float)) or not math.isfinite(seconds):
            yield {"door_s": before, "in_effect_s": before, "applied": False}
            return
        door.release_deadline_s = max(float(before), float(seconds))
        try:
            yield {
                "door_s": before,
                "in_effect_s": door.release_deadline_s,
                "applied": True,
            }
        finally:
            door.release_deadline_s = before

    def close(self, block, d0_record, params, *, defaults=None, clock=time.monotonic):
        self.calls.append(("close", {"params": params}))
        places = self.recycles(d0_record)
        uid = params["recycle"]
        name = places[uid]["hysys_name"]
        record = {
            "step": "recycle",
            "mode": "close",
            "params": dict(params),
            "result": None,
            "ok": False,
            "seconds": 0.0,
            "error": None,
        }
        fs = block.call(
            "simulation_case.Flowsheet.get", lambda: block.case.Flowsheet, {}
        )
        op = self._operation(block, fs, name)
        start = self._state(block, op, name)
        if start != "ignored":
            record["error"] = {
                "class": "stop",
                "problems": [f"{name}: IsIgnored reads false at the start ({start})"],
                "fatal": False,
                "case_changed": False,
                "released": False,
                "activated": False,
            }
            return record
        block.hold()
        cap = params.get("max_iterations")
        cap = float(CAP_ROWS["RECYCLE-CAP-DEFAULT"]["value"] if cap is None else cap)
        for member, value, ref in (
            ("MaximumIterationsValue", cap, "params.max_iterations"),
            ("IsIgnored", False, f"recycle:{uid}"),
        ):
            block.call(
                f"recycle.{member}.put",
                lambda m=member, v=value: setattr(op, m, v),
                {
                    "object_kind": "recycle",
                    "member": member,
                    "access": "put",
                    "value": value,
                    "source": "repair",
                    "ref": ref,
                    "name": name,
                },
            )
        release = block.release()
        state = self._state(block, op, name)
        iterations = block.call(
            "recycle.IterationNumberValue.get",
            lambda: op.IterationNumberValue,
            {"name": name},
        )
        column = self._operation(block, fs, COLUMN[0])
        cf = block.call(
            "column.ColumnFlowsheet.get",
            lambda: column.ColumnFlowsheet,
            {"name": COLUMN[0]},
        )
        converged = block.call(
            "column_flowsheet.CfsConverged.get",
            lambda: cf.CfsConverged,
            {"name": COLUMN[0]},
        )
        others = {
            u: self._state(block, self._operation(block, fs, p["hysys_name"]), u)
            for u, p in places.items()
            if u != uid
        }
        record["result"] = {
            "recycle": uid,
            "hysys_name": name,
            "state": state,
            "iterations": int(iterations),
            "max_iterations": int(cap),
            "columns_converged": {COLUMN[0]: bool(converged)},
            "others": others,
            "start": {"state": start},
            "release": release,
        }
        record["ok"] = True
        return record


COLUMN: list[str] = []


class ReactionSteps:
    STEP = "reaction"
    HALVINGS_MAX = 29

    def __init__(self):
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.bed_extra: dict[str, dict[str, Any]] = {}
        self.closed_calls: list[dict[str, Any]] = []
        self.closed_n = 0

    def load_defaults(self, path=None):
        return {stage.LOOP_HALVINGS_ROW: {"value": "6"}}

    def read_reactions(self, path):
        self.calls.append(("read_reactions", {"path": str(path)}))
        return (), ()

    def check_params(
        self,
        params,
        d0_record,
        reactions,
        *,
        defaults=None,
        mode="build",
        max_passes=None,
    ):
        keys = ("beds", "trial_budget") if mode == "build" else ("trial_budget",)
        return [f"params: unknown key {k!r}" for k in params if k not in keys]

    def run(
        self,
        block,
        d0_record,
        reactions,
        params,
        *,
        limits=(),
        defaults=None,
        clock=time.monotonic,
        mode="build",
        max_passes=None,
    ):
        self.calls.append(
            ("run", {"params": params, "mode": mode, "max_passes": max_passes})
        )
        fs = block.call(
            "simulation_case.Flowsheet.get", lambda: block.case.Flowsheet, {}
        )
        outlet = block.call(
            "collection.Item.get",
            lambda: fs.MaterialStreams.Item(BED_OUT),
            {"name": BED_OUT, "collection": "flowsheet.MaterialStreams"},
        )
        t_out = block.call(
            "material_stream.Temperature.GetValue.call",
            lambda: outlet.Temperature.GetValue("C"),
            {"name": BED_OUT},
        )
        bed = {
            "name": BED,
            "inlet": BED_IN,
            "outlet": BED_OUT,
            "volume_m3": 2.5,
            "diameter_m": 0.05,
            "tubes": 400,
            "void_fraction": 1.0,
            "outlet_temperature_C": t_out,
            "conversion": 0.5,
            "solved": True,
            "met": True,
            "sizing_met": True,
            **self.bed_extra.get(mode, {}),
        }
        extra: dict[str, Any] = {}
        if mode == "closed_loop":
            if self.closed_n < len(self.closed_calls):
                extra = self.closed_calls[self.closed_n]
            self.closed_n += 1
        bed.update(extra.get("bed", {}))
        result = {"beds": [bed], "met": True, "mode": mode}
        if mode == "closed_loop":
            result["sizings_met"] = True
        result.update(extra.get("result", {}))
        if extra.get("then") is not None:
            extra["then"]()
        return {
            "step": "reaction",
            "params": dict(params),
            "result": result,
            "ok": extra.get("error") is None,
            "seconds": 0.0,
            "error": extra.get("error"),
        }


@pytest.fixture
def long_chain(stage_chain, tmp_path):
    chain = stage_chain
    long_record(chain.record)
    path = next((chain.folder / "d0").glob("*/d0_record.json"))
    path.write_text(json.dumps(chain.record), encoding="utf-8")
    COLUMN[:] = [chain.record["columns"]["T-101"]["hysys_name"]]
    reactions = tmp_path / "reactions.json"
    reactions.write_text('{"format": "made-up"}', encoding="utf-8")
    chain.recycle_steps, chain.reaction_steps = RecycleSteps(), ReactionSteps()
    chain.hooks.loop = {
        **chain.hooks.loop,
        "recycle_step": chain.recycle_steps,
        "reaction_step": chain.reaction_steps,
    }
    chain.argv = [*chain.argv, "--reactions", str(reactions)]
    at = chain.argv.index("--deadline-min")
    chain.argv[at + 1] = "150"
    return chain


def _run(chain) -> tuple[int, Path]:
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    out = next((chain.folder / "loop").glob("*/loop_result.json")).parent
    return code, out


def _steps(out: Path) -> list[dict[str, Any]]:
    files = sorted(
        (out / "steps").glob("*.json"), key=lambda p: int(p.name.split("_", 1)[0])
    )
    return [json.loads(p.read_text(encoding="utf-8")) for p in files]


def _before_the_cure(columns: list[dict[str, Any]]) -> list[dict[str, Any]]:
    *before, switch, ramp = columns
    assert (switch["by"], ramp["by"]) == ("rule", "rule")
    assert "half" not in switch["params"]
    assert ramp["params"] == {**switch["params"], "half": "final"}
    return before


def _halves_before_the_cure(log: list[dict[str, Any]]) -> list[str]:
    halves = [e["half"] for e in log if e.get("event") == "column_step"]
    assert halves[-2:] == ["start", "final"]
    return halves[:-2]


def test_the_order_of_the_parts_is_the_short_one_without_a_recycle():
    assert stage.order_of_parts(beds=False) == ["round0", "column", "open_loop"]
    assert stage.order_of_parts(beds=True) == [
        "round0",
        "reaction",
        "column",
        "open_loop",
    ]
    assert (
        stage.order_of_parts(beds=True, without=["RCY-1"], through=["RCY-2"])
        == LONG_ORDER
    )
    assert stage.order_of_parts(beds=False, without=["A", "B"]) == [
        "round0",
        "column_start",
        "open_loop",
        "recycle:A",
        "recycle:B",
        "column_final",
    ]


def test_a_bed_met_short_of_its_band_is_stated_in_the_pass_test_and_loop_result(
    long_chain,
):
    short = "a made-up reason: met short of its band"
    long_chain.reaction_steps.bed_extra["build"] = {
        "short_of_band": short,
        "search_end": "trial_budget",
    }
    code, out = _run(long_chain)
    assert code == command.EXIT["ok"], stage_tests._log(long_chain.folder)[-8:]
    [call] = [s for s in _steps(out) if s["step"] == "reaction"][:1]
    [bed] = call["result"]["result"]["beds"]
    named = {
        "bed": BED,
        "met": True,
        "search_end": "trial_budget",
        "reason": short,
        "conversion": 0.5,
        "outlet_temperature_C": bed["outlet_temperature_C"],
        "sizing_met": True,
        "off_after_pass": False,
        "outside_band": None,
        "band": None,
    }
    [first] = [e for e in stage_tests._passes(long_chain) if e["part"] == "reaction"][
        :1
    ]
    assert first["detail"]["beds_off_band"] == [named]
    result = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))
    assert result["beds_off_band"] == {
        "reaction": [{**named, "round": call["round"], "n": call["n"]}],
        "reaction_resize": [],
        "reaction_closed": [],
    }


def test_a_reaction_parts_entry_comes_only_from_a_call_of_reaction_that_ran():
    named = [{"bed": BED, "reason": "made up"}]
    detail = {"beds_off_band": named}
    inner = {"step": "reaction", "result": {"beds": []}, "error": None}
    ran = {"step": "reaction", "n": 4, "round": 3, "result": inner, "error": None}
    assert stage.kept_beds_off_band(ran, detail) == [{**named[0], "round": 3, "n": 4}]
    assert stage.kept_beds_off_band(ran, {"beds_off_band": []}) == []
    assert stage.kept_beds_off_band(ran, {"part": "reaction"}) is None
    column = {"step": "column", "result": {"converged": True}, "error": None}
    refused = {**inner, "result": None, "error": {"class": "refused"}}
    for last in (
        {**ran, "step": "column", "result": column},
        {**ran, "result": refused},
        {**ran, "result": {}, "error": {"class": "RuntimeError"}},
        None,
    ):
        assert stage.kept_beds_off_band(last, {"beds_off_band": []}) is None


def test_a_column_call_after_a_call_of_reaction_keeps_the_parts_entry(long_chain):
    short = "a made-up reason: met short of its band"
    long_chain.reaction_steps.bed_extra["closed_loop"] = {
        "short_of_band": short,
        "search_end": "trial_budget",
    }
    _closed_loop_leaves_rcy2_ignored(long_chain)
    calls: list[dict[str, Any]] = []

    def call_reaction(prompt):
        calls.append(json.loads(prompt))
        return {
            **stage_tests.STOP,
            "action": "call_step",
            "reason": "the beds again on the closed loop",
            "expect": "the beds met",
            "step": "reaction",
            "params": [],
        }

    harness = stage_tests.Harness(
        free=[call_reaction, _column_answer(long_chain, calls, "both")]
    )
    long_chain.hooks.loop = {**long_chain.hooks.loop, "run_agent": harness}
    code, out = _run(long_chain)
    assert code == command.EXIT["unsolved"], stage_tests._log(long_chain.folder)[-6:]
    assert [c["part"] for c in calls] == ["reaction_closed", "reaction_closed"]
    steps = _steps(out)
    reactions = [s for s in steps if s["step"] == "reaction"]
    fixed, builders = reactions[-2:]
    assert (fixed["by"], builders["by"], builders["round"]) == ("rule", "builder", 1)
    assert fixed["round"] != builders["round"]
    assert (steps[-1]["step"], steps[-1]["round"]) == ("column", 2)
    verdicts = [
        e for e in stage_tests._passes(long_chain) if e["part"] == "reaction_closed"
    ]
    assert verdicts[-1]["detail"]["beds_off_band"] == []
    assert builders["error"]["code"] == "reaction_on_fallen_loop"
    assert builders["result"]["result"] is None
    assert len([c for c in long_chain.reaction_steps.calls if c[0] == "run"]) == 4
    result = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))
    [entry] = result["beds_off_band"]["reaction_closed"]
    assert (entry["bed"], entry["reason"], entry["round"], entry["n"]) == (
        BED,
        short,
        fixed["round"],
        fixed["n"],
    )


def test_the_long_order_builds_every_part_in_its_order(long_chain):
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    result = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))
    assert result["solved"] and result["active_pair"] == ["purity", "reflux_ratio"]
    assert result["rounds"] == 0
    assert result["beds_off_band"] == {
        "reaction": [],
        "reaction_resize": [],
        "reaction_closed": [],
    }
    firsts: dict[str, bool] = {}
    for event in stage_tests._passes(long_chain):
        firsts.setdefault(event["part"], event["passed"])
    assert list(firsts) == [*LONG_ORDER, "done"]
    assert all(firsts.values()), firsts
    checkpoints = stage_tests._loop_end(long_chain)["checkpoints"]
    assert set(checkpoints) == {"d0", *LONG_ORDER}
    assert Path(checkpoints["recycle:RCY-1"]).name == "recycle_RCY-1.hsc"
    assert all(
        Path(checkpoints[p]).name == f"{checkpoint_stem(p)}.hsc" for p in LONG_ORDER
    )
    steps = _steps(out)
    assert [(s["step"], s["by"]) for s in steps] == [
        ("recycle", "rule"),
        ("reaction", "rule"),
        ("column", "rule"),
        ("recycle", "rule"),
        ("reaction", "rule"),
        ("column", "rule"),
        ("recycle", "rule"),
        ("column", "rule"),
        ("reaction", "rule"),
        ("column", "rule"),
        ("reaction", "rule"),
    ]
    assert [s["n"] for s in steps] == list(range(1, 12))
    seed = steps[0]
    assert seed["params"] == {"estimates": {"RCY-1": "cold_seed", "RCY-2": "cold_seed"}}
    assert seed["result"]["mode"] == "seed" and seed["ok"] and seed["error"] is None
    assert seed["result"]["result"]["held_by_caller"] is True
    modes = [s["result"]["result"]["mode"] for s in steps if s["step"] == "reaction"]
    assert modes == ["build", "closed_loop", "closed_loop", "closed_loop"]
    runs = [c[1] for c in long_chain.reaction_steps.calls if c[0] == "run"]
    assert [r["max_passes"] for r in runs] == [None, 1, None, None]
    closes = [s["result"]["result"] for s in (steps[3], steps[6])]
    assert [(c["recycle"], c["state"]) for c in closes] == [
        ("RCY-1", "converged"),
        ("RCY-2", "converged"),
    ]
    start, final = steps[2], steps[5]
    assert start["result"]["active_pair"] == ["reflux_ratio", "distillate_rate"]
    assert final["result"]["active_pair"] == ["purity", "reflux_ratio"]
    assert final["params"] == {**start["params"], "half": "final"}
    switch, ramp = steps[7], steps[9]
    assert switch["params"]["start_pair"] == start["params"]["start_pair"]
    assert switch["params"]["final_pair"] == start["params"]["final_pair"]
    assert set(switch["params"]["start_goals"]) == {"reflux_ratio", "distillate_rate"}
    assert switch["result"]["active_pair"] == ["reflux_ratio", "distillate_rate"]
    assert ramp["params"] == {**switch["params"], "half": "final"}
    assert ramp["result"]["active_pair"] == ["purity", "reflux_ratio"]
    starts = [e for e in log if e.get("event") == "reaction_start"]
    assert [e["part"] for e in starts] == ["reaction_resize", *2 * ["reaction_closed"]]
    assert all(e["refused"] is None for e in starts)
    fake = long_chain.fake
    assert all(not fake.units[n]["puts"]["IsIgnored"] for n in RECYCLES)
    assert all(fake.recycle_state(n) == 1 for n in RECYCLES)


def test_the_switchs_start_goals_cite_the_read_that_kept_them(long_chain):
    code, out = _run(long_chain)
    assert code == command.EXIT["ok"]
    lines = stage_tests._jsonl(out / "write_log.jsonl")
    kept = [x for x in lines if x.get("ref") == stage.KEPT_GOAL_REF]
    assert len(kept) == len(stage.START_PAIR)
    assert {(x["part"], x["by"]) for x in kept} == {("reaction_closed", "rule")}
    goals = {(x["object_name"], x["member"]) for x in kept}
    first = [
        x
        for x in lines
        if x["part"] == "column_start" and (x["object_name"], x["member"]) in goals
    ]
    assert len(first) == len(stage.START_PAIR)
    assert not {x["ref"] for x in first} & {stage.KEPT_GOAL_REF, "column step"}


def test_the_seed_goes_under_round_0s_own_hold_and_each_step_writes_by_its_name(
    long_chain,
):
    code, out = _run(long_chain)
    assert code == command.EXIT["ok"]
    lines = stage_tests._jsonl(out / "write_log.jsonl")
    round0 = [x for x in lines if x["part"] == "round0"]
    seeded = [x for x in round0 if x["by"] == "step:recycle"]
    held = [x for x in round0 if x["by"] in ("builder", "fallback") and x["hold"]]
    assert len(seeded) == 4 * len(RECYCLES)
    assert {x["object_name"] for x in seeded} == {e for _, e in RECYCLES.values()}
    assert {x["hold"] for x in seeded} == {held[0]["hold"]}
    assert min(x["seq"] for x in seeded) > max(x["seq"] for x in held)
    assert all(x["read_back_ok"] for x in seeded), seeded
    assert all(x["source"] == "rule" for x in seeded)
    seed = _steps(out)[0]
    assert seed["write_seq"] == [
        min(x["seq"] for x in seeded),
        max(x["seq"] for x in seeded),
    ]
    free = [x for x in round0 if x["by"] in ("builder", "fallback") and not x["hold"]]
    assert [x["member"] for x in free] == ["SplitsValue"]
    assert min(x["seq"] for x in free) > max(x["seq"] for x in seeded)
    for name in RECYCLES:
        mine = [
            x for x in lines if x["object_name"] == name and x["member"] == "IsIgnored"
        ]
        assert [(x["part"], x["by"], x["value"]) for x in mine] == [
            (f"recycle:{name}", "step:recycle", False)
        ]
        assert mine[0]["read_back_ok"] is True


def test_the_status_holds_each_recycles_state_and_open_loop_needs_them_ignored(
    long_chain,
):
    code, out = _run(long_chain)
    assert code == command.EXIT["ok"]
    rows = stage_tests._jsonl(out / "rounds.jsonl")
    by_part = {r["part"]: r for r in rows if r["action"] == "passed"}
    shown = {r["recycle"]: r for r in by_part["open_loop"]["report"]["recycles"]}
    assert set(shown) == set(RECYCLES)
    assert all(r["state"] == "ignored" and r["ignored"] is True for r in shown.values())
    closed = {r["recycle"]: r for r in by_part["recycle:RCY-1"]["report"]["recycles"]}
    assert (
        closed["RCY-1"]["state"] == "converged" and closed["RCY-1"]["ignored"] is False
    )
    assert closed["RCY-2"]["state"] == "ignored"
    verdicts = [e for e in stage_tests._passes(long_chain) if e["part"] == "open_loop"]
    assert verdicts[0]["detail"]["every_recycle_ignored"] is True


def test_the_reaction_closed_part_needs_the_column_and_every_recycle_converged(
    long_chain,
):
    _closed_loop_leaves_rcy2_ignored(long_chain)
    code, _ = _run(long_chain)
    assert code == command.EXIT["unsolved"]
    verdicts = [
        e for e in stage_tests._passes(long_chain) if e["part"] == "reaction_closed"
    ]
    assert verdicts and verdicts[0]["passed"] is False
    detail = verdicts[0]["detail"]
    assert detail["met"] is True and detail["column_converged"] is True
    assert detail["recycles"] == {"RCY-1": "converged", "RCY-2": "ignored"}
    assert detail["recycles_ignored"] == {"RCY-1": False, "RCY-2": True}
    assert detail["last_action_is_reaction"] is True


def test_reaction_closed_passes_only_where_its_last_action_is_a_call_of_reaction(
    long_chain, monkeypatch
):
    _closed_loop_leaves_rcy2_ignored(long_chain)
    real = free_rounds.FreeRounds.fixed

    def fixed(self, part, n):
        if part.name == "reaction_closed" and n == 0:
            long_chain.fake.units["RCY-2"]["puts"]["IsIgnored"] = False
        kind = real(self, part, n)
        if part.name == "reaction_closed" and kind == "raise_cap_once":
            long_chain.fake.units["RCY-2"]["puts"]["IsIgnored"] = False
        return kind

    monkeypatch.setattr(free_rounds.FreeRounds, "fixed", fixed)
    code = command.main(
        [*long_chain.argv, "--stage", "loop", "--free-rounds", "off"],
        hooks=long_chain.hooks,
    )
    assert code == command.EXIT["unsolved"], stage_tests._log(long_chain.folder)[-6:]
    verdicts = [
        e for e in stage_tests._passes(long_chain) if e["part"] == "reaction_closed"
    ]
    assert [(v["action"], v["passed"]) for v in verdicts][:3] == [
        ("fixed", False),
        ("reset_and_run", False),
        ("raise_cap_once", False),
    ]
    detail = verdicts[2]["detail"]
    assert detail["met"] is True and detail["column_converged"] is True
    assert detail["recycles"] == {"RCY-1": "converged", "RCY-2": "converged"}
    assert detail["recycles_ignored"] == {"RCY-1": False, "RCY-2": False}
    assert detail["last_action_is_reaction"] is False
    column = {
        k.removeprefix("column_"): v
        for k, v in detail.items()
        if k.startswith("column_")
    }
    assert column["final_pair_active"] is True
    assert free_rounds.pass_column(column)[0] is True
    assert [v["detail"]["last_action_is_reaction"] for v in verdicts[:2]] == [
        True,
        True,
    ]


def test_the_closed_loop_needs_each_recycle_converged_and_not_ignored():
    def read(uid, state="converged", ignored=False):
        return {
            "recycle": uid,
            "name": "made up",
            "state": state,
            "ignored": ignored,
            "iterations": None,
        }

    ok, detail = stage.recycles_closed([read("RCY-1"), read("RCY-2")])
    assert ok and detail == {
        "recycles": {"RCY-1": "converged", "RCY-2": "converged"},
        "recycles_ignored": {"RCY-1": False, "RCY-2": False},
    }
    for state, ignored in (
        ("converged", True),
        ("converged", None),
        ("unconverged", False),
        (None, False),
    ):
        assert (
            stage.recycles_closed([read("RCY-1"), read("RCY-2", state, ignored)])[0]
            is False
        )
    assert stage.recycles_closed([]) == (True, {"recycles": {}, "recycles_ignored": {}})


def test_the_loop_members_are_judged_by_the_pass_tests_own_tests():
    def read(uid, state="converged", ignored=False):
        return {
            "recycle": uid,
            "name": f"{uid} made up",
            "state": state,
            "ignored": ignored,
            "iterations": None,
        }

    for state, ignored, want in (
        ("converged", False, True),
        ("converged", True, False),
        ("unconverged", False, False),
        ("unconverged", None, False),
        ("code 9", False, False),
        (None, True, False),
        ("converged", None, None),
        (None, False, None),
        (None, None, None),
    ):
        r = read("RCY-1", state, ignored)
        assert stage.recycle_closed(r) is want, (state, ignored)
        assert stage.recycles_closed([r])[0] is (want is True), (state, ignored)
    assert stage.column_converged({"converged": True}) is True
    assert stage.column_converged({"converged": False}) is False
    assert (
        stage.column_converged({"converged": None, "read_errors": {"x": "y"}}) is None
    )
    assert stage.column_converged(None) is None
    members = stage.loop_members(
        "column made up",
        {"converged": True},
        [read("RCY-1"), read("RCY-2", "unconverged")],
    )
    assert members == {
        "column made up": True,
        "RCY-1 made up": True,
        "RCY-2 made up": False,
    }
    assert stage.loop_members(None, None, [read("RCY-1", None)]) == {
        "RCY-1 made up": None
    }
    assert stage.loop_members("column made up", None, []) == {"column made up": None}


def _closed_loop_leaves_rcy2_ignored(chain, from_call: int = 2) -> None:
    steps = chain.reaction_steps
    run = steps.run
    count = [0]

    def leaves_rcy2_ignored(block, d0_record, reactions, params, **kw):
        if kw.get("mode") == "closed_loop" and kw.get("max_passes") is None:
            count[0] += 1
        if count[0] >= from_call and kw.get("max_passes") is None:
            fs = block.call(
                "simulation_case.Flowsheet.get", lambda: block.case.Flowsheet, {}
            )
            op = block.call(
                "flowsheet.Operations.Item.get",
                lambda: fs.Operations.Item("RCY-2"),
                {"name": "RCY-2"},
            )
            block.call(
                "recycle.IsIgnored.put",
                lambda: setattr(op, "IsIgnored", True),
                {
                    "object_kind": "recycle",
                    "member": "IsIgnored",
                    "access": "put",
                    "value": True,
                    "source": "repair",
                    "ref": "a made-up undo",
                    "name": "RCY-2",
                },
            )
        return run(block, d0_record, reactions, params, **kw)

    steps.run = leaves_rcy2_ignored


def test_a_recycles_part_passes_on_its_state_after_a_set_cap(long_chain):
    long_chain.fake.recycle_needs["RCY-1"] = 100
    calls = []

    def raise_the_cap(prompt):
        calls.append(json.loads(prompt))
        return {
            **stage_tests.STOP,
            "action": "set_cap",
            "reason": "the Recycle stopped at its cap",
            "expect": "it converges",
            "object": "RCY-1",
            "value": 150,
        }

    harness = stage_tests.Harness(free=[raise_the_cap])
    long_chain.hooks.loop = {**long_chain.hooks.loop, "run_agent": harness}
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    assert len(calls) == 1 and calls[0]["part"] == "recycle:RCY-1"
    assert calls[0]["steps"] == ["column", "recycle"]
    assert calls[0]["step_params"]["column"]["half"] == {
        "one of": ["start"],
        "when left out": "start",
        "start": stage.HALF_HELP["start"],
    }
    assert calls[0]["pass_test"]["recycles"] == {"RCY-1": "max_iterations"}
    assert {"max_iterations", "sensitivity"} <= set(calls[0]["step_params"]["recycle"])
    lines = stage_tests._jsonl(out / "write_log.jsonl")
    cap = [
        (x["part"], x["value"], x["read_back_ok"])
        for x in lines
        if x["object_name"] == "RCY-1"
        and x["member"] == "MaximumIterationsValue"
        and x["by"] == "builder"
    ]
    assert cap == [("recycle:RCY-1", 150, True)]


def test_a_recycle_cap_out_of_range_is_refused_and_the_fixed_menu_raises_it(
    long_chain,
):
    long_chain.fake.recycle_needs["RCY-1"] = 100
    seen: list[list[str]] = []
    base = stage_tests.Harness()

    def run_agent(**kw):
        if kw["schema_name"] != "free_round_action":
            return base(**kw)
        answer = {
            **stage_tests.STOP,
            "action": "set_cap",
            "reason": "more iterations",
            "expect": "it converges",
            "object": "RCY-1",
            "value": 201,
        }
        seen.append(kw["validate"](answer)[1])
        return stage_tests.Outcome(
            "builder", "builder-1", None, "fallback", "rejected_3", 3
        )

    long_chain.hooks.loop = {**long_chain.hooks.loop, "run_agent": run_agent}
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    assert seen and any("[5, 200]" in p for p in seen[0]), seen
    closes = [
        s["params"]
        for s in _steps(out)
        if s["step"] == "recycle" and "recycle" in s["params"]
    ]
    assert closes[:3] == [
        {"recycle": "RCY-1"},
        {"recycle": "RCY-1"},
        {"recycle": "RCY-1", "max_iterations": 200},
    ]
    rows = stage_tests._jsonl(out / "rounds.jsonl")
    kinds = [r["action"] for r in rows if r["part"] == "recycle:RCY-1"]
    assert kinds == ["fixed", "refused", "reset_and_run", "raise_cap_once", "passed"]


def test_a_closing_order_that_leaves_out_a_recycle_stops_before_hysys(long_chain):
    long_chain.recycle_steps.plan = {"without_column": ["RCY-1"], "through_column": []}
    code = command.main([*long_chain.argv, "--stage", "loop"], hooks=long_chain.hooks)
    assert code == command.EXIT["named_stop"]
    stop = json.loads(
        (long_chain.folder / "questions.json").read_text(encoding="utf-8")
    )
    assert stop["stop"] == "closing_order" and "RCY-2" in json.dumps(stop)


def test_a_recycles_cap_range_is_r_s1s_rows():
    assert stage.recycle_cap_range(RecycleSteps()) == (5, 200)

    class NoRows:
        def load_defaults(self):
            raise ValueError("no file")

    assert stage.recycle_cap_range(NoRows()) is None


@pytest.mark.parametrize(
    ("given", "code", "asked"),
    [
        (
            {"reaction": ReactionSteps(), "reactions": Path("r.json")},
            "long_order",
            "recycle_step",
        ),
        ({"recycle": RecycleSteps()}, "reaction_part", "reaction_step"),
        (
            {"recycle": RecycleSteps(), "reaction": ReactionSteps()},
            "reaction_part",
            "--reactions",
        ),
    ],
)
def test_a_missing_step_module_or_reactions_file_is_a_named_stop(given, code, asked):
    record = {"structure_operations": {"T-101": {"type": "distillation"}}}
    long_record(record)
    stage.stop_on_other_order(
        record,
        reaction=ReactionSteps(),
        recycle=RecycleSteps(),
        reactions=Path("r.json"),
    )
    with pytest.raises(stage.LoopStop) as stop:
        stage.stop_on_other_order(record, **given)
    assert stop.value.code == code
    assert asked in str(stop.value)
    assert stop.value.questions


def _plan_deps(tmp_path: Path, reactions: Path) -> stage.LoopDeps:
    def no_session(log):
        raise AssertionError("a session was asked for")

    return stage.LoopDeps(
        session_factory=no_session,
        image=tmp_path / "drawing.png",
        settings=tmp_path / "settings.xlsx",
        reactions=reactions,
    )


class LawSteps(ReactionSteps):
    def __init__(self, problems: bool = True):
        super().__init__()
        self.problems = problems

    def read_reactions(self, path):
        self.calls.append(("read_reactions", {"path": str(path)}))
        return (Named("Rxn-QZ1"), Named("Rxn-QZ2")), ()

    def build_law(self, reaction):
        self.calls.append(("build_law", {"name": reaction.name}))
        if reaction.name != "Rxn-QZ2":
            return object()
        if not self.problems:
            raise ValueError("Rxn-QZ2: no rule reads this law: which law is it?")
        error = ValueError("made up")
        error.problems = ("Rxn-QZ2: rate per 'mass': no rule yet", "which basis?")
        raise error


class Named:
    def __init__(self, name: str):
        self.name = name


@pytest.mark.parametrize("problems", [True, False])
def test_a_law_that_r_s1s_step_does_not_build_is_a_named_stop_before_hysys(
    tmp_path, problems
):
    record = {"structure_operations": {"Bed-QZ": {"type": "pfreactorop"}}}
    steps = LawSteps(problems)
    deps = _plan_deps(tmp_path, tmp_path / "reactions.json")

    with pytest.raises(stage.LoopStop) as stop:
        stage.long_order_plan(record, deps, steps, None)

    assert stop.value.code == "reaction_law"
    (question,) = stop.value.questions
    assert question["about"] == "Rxn-QZ2" and question["id"] == "q_reaction_law_Rxn-QZ2"
    assert question["file"] == str(deps.reactions)
    if problems:
        assert question["asked"] == "Rxn-QZ2: rate per 'mass': no rule yet which basis?"
    else:
        assert question["asked"] == "Rxn-QZ2: no rule reads this law: which law is it?"
    assert "Rxn-QZ2" in str(stop.value) and "Rxn-QZ1" not in str(stop.value)
    assert [c[0] for c in steps.calls] == ["read_reactions", "build_law", "build_law"]


def test_a_step_without_build_law_or_with_laws_it_builds_gives_the_plan(tmp_path):
    record = {"structure_operations": {"Bed-QZ": {"type": "pfreactorop"}}}
    deps = _plan_deps(tmp_path, tmp_path / "reactions.json")

    plan = stage.long_order_plan(record, deps, ReactionSteps(), None)
    assert plan.beds == ["Bed-QZ"] and plan.reactions == ()

    class Builds(LawSteps):
        def build_law(self, reaction):
            return object()

    plan = stage.long_order_plan(record, deps, Builds(), None)
    assert [r.name for r in plan.reactions] == ["Rxn-QZ1", "Rxn-QZ2"]
    assert stage.refused_laws(Builds(), plan.reactions) == []


def test_r_s1s_own_build_law_refuses_a_rate_per_catalyst_mass_before_hysys(tmp_path):
    real = _real("reaction_step")
    if real is None:
        pytest.skip("R-S1's reaction_step is not on this tree")
    from . import r_s1_helpers as h

    good = json.loads(h.reaction().model_dump_json())
    other = json.loads(h.reaction(rate_basis="catalyst_mass").model_dump_json())
    other["name"] = "Rxn-QZ2"
    path = tmp_path / "reactions.json"

    def write(reactions):
        data = {"format": real.FORMAT, "case": "made-up", "version": 1}
        data.update(reactions=reactions, limits=[])
        path.write_text(json.dumps(data), encoding="utf-8")

    record = {"structure_operations": {"Bed-QZ": {"type": "pfreactorop"}}}
    deps = _plan_deps(tmp_path, path)
    write([good, other])
    with pytest.raises(stage.LoopStop) as stop:
        stage.long_order_plan(record, deps, real, None)
    assert stop.value.code == "reaction_law"
    assert [q["about"] for q in stop.value.questions] == ["Rxn-QZ2"]
    assert "catalyst_mass" in stop.value.questions[0]["asked"]
    write([good])
    plan = stage.long_order_plan(record, deps, real, None)
    assert [r.name for r in plan.reactions] == [good["name"]]


def test_a_listed_recycle_without_its_place_in_the_handle_table_stops(long_chain):
    del long_chain.record["handle_table"]["units"]["RCY-2"]
    path = next((long_chain.folder / "d0").glob("*/d0_record.json"))
    path.write_text(json.dumps(long_chain.record), encoding="utf-8")
    code = command.main([*long_chain.argv, "--stage", "loop"], hooks=long_chain.hooks)
    assert code == command.EXIT["named_stop"]
    stop = json.loads(
        (long_chain.folder / "questions.json").read_text(encoding="utf-8")
    )
    assert stop["stop"] == "recycle_places" and "RCY-2" in json.dumps(stop)
    assert not list((long_chain.folder / "loop").glob("*/work.hsc"))


def _real(name: str) -> Any:
    try:
        return __import__(f"sketch2sim.optim.{name}", fromlist=["_"])
    except ImportError:
        return None


@pytest.mark.parametrize(
    ("standin", "module", "names"),
    [
        (
            RecycleSteps(),
            "recycle_step",
            (
                "load_defaults",
                "recycles",
                "closing_order",
                "check_params",
                "seed",
                "close",
                "columns",
                "recycle_release_deadline",
                "raised_release_deadline",
            ),
        ),
        (
            ReactionSteps(),
            "reaction_step",
            ("load_defaults", "read_reactions", "check_params", "run"),
        ),
    ],
)
def test_the_standins_have_r_s1s_signatures(standin, module, names):
    real = _real(module)
    if real is None:
        pytest.skip(f"R-S1's {module} is not on this tree")
    for name in names:
        mine = inspect.signature(getattr(standin, name))
        theirs = inspect.signature(getattr(real, name))
        assert list(mine.parameters) == list(theirs.parameters), name
    assert standin.STEP == real.STEP
    if module == "recycle_step":
        assert standin.COLD_SEED == real.COLD_SEED == step_calls.COLD_SEED_ANSWER
        assert standin.STATES == real.STATES


def test_the_long_order_gives_the_engine_each_rounds_hysys_deadlines(
    long_chain, monkeypatch
):
    from sketch2sim.optim.spec_loop import templates, writer

    monkeypatch.setitem(CAP_ROWS, "RECYCLE-PASS-S", {"value": "10"})
    seen = stage_tests.round_deadlines_seen(monkeypatch)
    code, out = _run(long_chain)
    assert code == command.EXIT["ok"]
    (deadlines,) = seen
    (column,) = long_chain.record["columns"].values()
    trays = column.get("trays")
    release_s = templates.release_deadline_s(int(trays or 0), templates.load_defaults())
    w = release_s + writer.READ_BACK_S
    assert deadlines.write_s == w and deadlines.io_s == stage.OPEN_S
    start, final = stage.column_call_s("start", w), stage.column_call_s("final", w)
    both = stage.column_call_s("both", w)
    g = w + release_s
    close = 4 * max(30 * 10.0, release_s) + writer.READ_BACK_S
    close_top = 4 * max(200 * 10.0, release_s) + writer.READ_BACK_S
    assert close_top > close > w
    assert deadlines.actions == {
        "round0": stage.ROUND0_WRITES * w,
        "reaction": w,
        "column_start": start,
        "open_loop": 0.0,
        "recycle:RCY-1": close,
        "reaction_resize": g,
        "column_final": both,
        "recycle:RCY-2": close,
        "reaction_closed": stage.column_call_s("start", w, reset=False) + final + 2 * g,
    }
    assert deadlines.steps == {
        "round0": 0.0,
        "reaction": w,
        "column_start": start,
        "open_loop": start,
        "recycle:RCY-1": max(close_top, start),
        "reaction_resize": max(g, start),
        "column_final": max(final, both),
        "recycle:RCY-2": max(close_top, final, both),
        "reaction_closed": max(g, final, both),
    }
    assert deadlines.raises == {"recycle:RCY-1": close_top, "recycle:RCY-2": close_top}
    reset = 2 * stage.OPEN_S
    assert deadlines("recycle:RCY-2", "raise_cap_once") == (
        reset + close_top + stage.OPEN_S
    )
    assert deadlines("recycle:RCY-2", "reset_and_run") == reset + close + stage.OPEN_S
    assert deadlines("recycle:RCY-2", "fixed") == close + stage.OPEN_S
    assert deadlines("column_final", "raise_cap_once") == (
        max(w, reset + both) + stage.OPEN_S
    )


def test_the_halves_of_the_column_step_that_each_part_offers():
    order = stage.order_of_parts(beds=True, without=("RCY-1",), through=("RCY-2",))
    assert stage.column_halves_offered(order) == {
        "column_start": ("start",),
        "open_loop": ("start",),
        "recycle:RCY-1": ("start",),
        "reaction_resize": ("start",),
        "column_final": ("both", "final"),
        "recycle:RCY-2": ("both", "final"),
        "reaction_closed": ("both", "final"),
    }
    assert stage.column_halves_offered(stage.order_of_parts(beds=True)) == {}


def test_a_parts_own_steps_stay_beside_the_column_step():
    own = stage.StepTable(
        {"recycle": 1}, {"recycle": 2}, {"recycle": 3}, {"recycle": 4}
    )
    column = stage.StepTable({"column": 5}, {"column": 6}, {"column": 7}, {"column": 8})
    both = stage.with_column(own, column)
    assert (both.steps, both.checks, both.forms, both.help) == (
        {"recycle": 1, "column": 5},
        {"recycle": 2, "column": 6},
        {"recycle": 3, "column": 7},
        {"recycle": 4, "column": 8},
    )
    assert stage.with_column(None, column) is column


def test_a_part_after_column_start_puts_the_column_back_on_an_easy_pair(long_chain):
    long_chain.fake.recycle_needs["RCY-1"] = 100
    calls = []

    def column(half):
        def answer(prompt):
            calls.append(json.loads(prompt))
            start = json.loads(
                next((long_chain.folder / "loop").glob("*/start_pair.json")).read_text(
                    "utf-8"
                )
            )
            return {
                **stage_tests.STOP,
                "action": "call_step",
                "reason": "the column goes back on an easy pair",
                "expect": "the column converges on it",
                "step": "column",
                "params": [
                    {"name": "half", "value": half},
                    {"name": "start_pair", "value": "reflux_ratio+distillate_rate"},
                    {"name": "final_pair", "value": "purity+reflux_ratio"},
                    {"name": "start_goal_reflux_ratio", "value": start["reflux_ratio"]},
                    {
                        "name": "start_goal_distillate_rate",
                        "value": start["distillate_kgmole_h"],
                    },
                    {"name": "iteration_cap", "value": 1000.0},
                ],
            }

        return answer

    def raise_the_cap(prompt):
        calls.append(json.loads(prompt))
        return {
            **stage_tests.STOP,
            "action": "set_cap",
            "reason": "the Recycle stopped at its cap",
            "expect": "it converges",
            "object": "RCY-1",
            "value": 150,
        }

    refused = []

    class Checked(stage_tests.Harness):
        def __call__(self, **given):
            if given["schema_name"] == "free_round_action" and not refused:
                refused.append(given["validate"](column("final")(given["user_prompt"])))
                calls.pop()
            return super().__call__(**given)

    harness = Checked(free=[column("start"), raise_the_cap])
    long_chain.hooks.loop = {**long_chain.hooks.loop, "run_agent": harness}
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    assert [c["part"] for c in calls] == ["recycle:RCY-1", "recycle:RCY-1"]
    ((value, problems),) = refused
    assert value is None or problems
    assert any("half is one of ['start'] in part recycle:RCY-1" in p for p in problems)
    mine = [s for s in _steps(out) if s["by"] == "builder"]
    assert [(s["step"], s["ok"]) for s in mine] == [("column", True)]
    assert mine[0]["params"]["half"] == "start"
    assert mine[0]["params"]["start_pair"] == ["reflux_ratio", "distillate_rate"]
    assert calls[1]["last_result"]["step"] == "column"
    by_rule = _before_the_cure(
        [s for s in _steps(out) if s["step"] == "column" and s["by"] == "rule"]
    )
    own = {k: v for k, v in mine[0]["params"].items() if k != "half"}
    assert by_rule[-1]["params"] == {**own, "half": "final"}


def _column_answer(
    chain, calls, half, *, final_pair="purity+reflux_ratio", goals=None, condenser=None
):
    def answer(prompt):
        calls.append(json.loads(prompt))
        given = goals(chain) if goals else None
        if given is None:
            start = json.loads(
                next((chain.folder / "loop").glob("*/start_pair.json")).read_text(
                    "utf-8"
                )
            )
            given = (start["reflux_ratio"], start["distillate_kgmole_h"])
        params = [] if half is None else [{"name": "half", "value": half}]
        if condenser is not None:
            params.append({"name": "condenser_temperature_C", "value": condenser})
        return {
            **stage_tests.STOP,
            "action": "call_step",
            "reason": "the column goes back on an easy pair",
            "expect": "the column converges on it",
            "step": "column",
            "params": [
                *params,
                {"name": "start_pair", "value": "reflux_ratio+distillate_rate"},
                {"name": "final_pair", "value": final_pair},
                {"name": "start_goal_reflux_ratio", "value": given[0]},
                {"name": "start_goal_distillate_rate", "value": given[1]},
                {"name": "iteration_cap", "value": 1000.0},
            ],
        }

    return answer


def test_a_builders_call_that_names_no_half_runs_the_half_the_columns_state_gives(
    long_chain,
):
    long_chain.fake.recycle_needs["RCY-2"] = 100
    calls = []

    def raise_the_cap(prompt):
        calls.append(json.loads(prompt))
        return {
            **stage_tests.STOP,
            "action": "set_cap",
            "reason": "the Recycle stopped at its cap",
            "expect": "it converges",
            "object": "RCY-2",
            "value": 150,
        }

    harness = stage_tests.Harness(
        free=[_column_answer(long_chain, calls, None), raise_the_cap]
    )
    long_chain.hooks.loop = {**long_chain.hooks.loop, "run_agent": harness}
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    assert [c["part"] for c in calls] == ["recycle:RCY-2", "recycle:RCY-2"]
    (mine,) = [s for s in _steps(out) if s["by"] == "builder" and s["step"] == "column"]
    assert "half" not in mine["params"] and mine["ok"] is True
    assert mine["result"]["half_by_default"] == "final"
    assert mine["result"]["final_pair_active"] is True
    assert mine["result"]["not_written"]["names"] and "final_half" not in mine["result"]
    halves = _halves_before_the_cure(log)
    assert "both" not in halves and halves[0] == "start"
    assert halves.count("final") == 2


def test_a_part_after_column_final_ends_its_way_back_on_the_final_pair(long_chain):
    long_chain.fake.recycle_needs["RCY-2"] = 100
    calls, refused = [], []

    def raise_the_cap(prompt):
        calls.append(json.loads(prompt))
        return {
            **stage_tests.STOP,
            "action": "set_cap",
            "reason": "the Recycle stopped at its cap",
            "expect": "it converges",
            "object": "RCY-2",
            "value": 150,
        }

    aside = [
        _column_answer(long_chain, calls, "start"),
        _column_answer(
            long_chain, calls, "both", final_pair="reflux_ratio+distillate_rate"
        ),
    ]

    class Checked(stage_tests.Harness):
        def __call__(self, **given):
            if given["schema_name"] == "free_round_action" and not refused:
                for answer in aside:
                    refused.append(given["validate"](answer(given["user_prompt"])))
                    calls.pop()
            return super().__call__(**given)

    harness = Checked(free=[_column_answer(long_chain, calls, "both"), raise_the_cap])
    long_chain.hooks.loop = {**long_chain.hooks.loop, "run_agent": harness}
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    assert [c["part"] for c in calls] == ["recycle:RCY-2", "recycle:RCY-2"]
    assert calls[0]["step_params"]["column"]["half"] == {
        "one of": ["both", "final"],
        "when left out": stage.HALF_LEFT_OUT,
        "final": stage.HALF_HELP["final"],
        "both": stage.HALF_HELP["both"],
    }
    (start, _), (no_purity, _) = [(v, p) for v, p in refused]
    assert start is None and no_purity is None
    start_problems, purity_problems = (p for _, p in refused)
    assert any(
        "half is one of ['both', 'final'] in part recycle:RCY-2" in p
        for p in start_problems
    )
    assert any(
        "final_pair holds purity in part recycle:RCY-2" in p for p in purity_problems
    )
    mine = [s for s in _steps(out) if s["by"] == "builder"]
    assert [(s["step"], s["ok"]) for s in mine] == [("column", True)]
    assert mine[0]["params"]["half"] == "both"
    assert mine[0]["result"]["final_pair_active"] is True


def test_a_stop_of_the_column_start_rule_opens_the_free_rounds_of_column_start(
    long_chain, monkeypatch
):
    monkeypatch.setattr(stage, "filled_top_pressure", lambda *args, **kwargs: None)
    calls = []

    def own_goals(chain):
        (feed,) = [
            e for e in stage_tests._log(chain.folder) if e.get("event") == "column_feed"
        ][-1:]
        return 2.0, 0.5 * feed["flow_kgmole_h"]

    harness = stage_tests.Harness(
        free=[_column_answer(long_chain, calls, None, goals=own_goals, condenser=40.0)]
    )
    long_chain.hooks.loop = {**long_chain.hooks.loop, "run_agent": harness}
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    assert [c["part"] for c in calls] == ["column_start"]
    shown = calls[0]["last_result"]
    assert shown["step"] == "column" and shown["ok"] is False
    assert shown["error"]["class"] == "stop"
    assert shown["error"]["code"] == "no_top_pressure"
    assert "unsolved" in shown["result"]
    named = [e for e in log if e.get("event") == "column_cannot_start"]
    assert [(e["part"], e["code"]) for e in named] == [
        ("column_start", "no_top_pressure")
    ]
    assert not (out / "start_pair.json").exists()
    mine = [s for s in _steps(out) if s["by"] == "builder"]
    assert [(s["step"], s["ok"]) for s in mine] == [("column", True)]
    by_rule = _before_the_cure(
        [s for s in _steps(out) if s["step"] == "column" and s["by"] == "rule"]
    )
    assert (
        by_rule[0]["params"] == {} and by_rule[0]["error"]["code"] == "no_top_pressure"
    )
    assert by_rule[-1]["params"] == {**mine[0]["params"], "half": "final"}
    assert by_rule[-1]["ok"]


def test_the_builders_instructions_name_the_half_of_the_column_step():
    from sketch2sim.optim.spec_loop import free_rounds

    text = free_rounds.INSTRUCTIONS.read_text(encoding="utf-8")
    assert "Where the step `column` takes `half`, `start` puts the column" in text
    assert "and `both` makes the start half and then" in text
    assert (
        "From part `column_final` on, a call that names no `half` runs `final` where"
        " the column reads converged on a pair that holds the purity, and `both`"
        " otherwise; its result's `half_by_default` names the half that ran." in text
    )


START = 0.5


def _purity_read(monkeypatch) -> list:
    reads: list = []

    def read(lookup, case):
        reads.append(case.column)
        return START, None

    monkeypatch.setattr(column_step, "read_purity", read)
    monkeypatch.setattr(column_step, "stream_fraction", lambda fraction: (START, None))
    return reads


def _purity_spec(fake) -> str:
    return next(n for n, s in fake.specs.items() if s["type"] == "clmcompfracspec")


def test_column_finals_fixed_action_ramps_the_purity_goal_to_the_sheets(
    long_chain, monkeypatch
):
    reads = _purity_read(monkeypatch)
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    assert reads
    start, final = _before_the_cure([s for s in _steps(out) if s["step"] == "column"])
    assert "ramp" not in start["result"] and final["ok"] is True
    ramp = final["result"]["ramp"]
    goals = column_step.ramp_goals(START, ramp["target"], 4)
    assert (ramp["from"], ramp["done"], ramp["goals"]) == (START, 4, goals)
    assert final["result"]["runs"] == 5
    assert final["result"]["purity_goal_is_sheet"] is True
    lines = stage_tests._jsonl(out / "write_log.jsonl")
    purity = [
        (x["value"], x["source"])
        for x in lines
        if x["part"] == "column_final" and x["member"] == "GoalValue"
    ]
    assert purity == [(START, "rule"), *((g, "rule") for g in goals[:-1])] + [
        (ramp["target"], "answer")
    ]
    later = {
        e["part"]: e["detail"]
        for e in stage_tests._passes(long_chain)
        if e["part"] in ("recycle:RCY-2", "reaction_closed")
    }
    assert set(later) == {"recycle:RCY-2", "reaction_closed"}
    for detail in later.values():
        assert detail["column_final_pair_active"] is True
        assert detail["column_purity_goal_is_sheet"] is True


def test_a_ramp_that_stops_fails_column_final_on_its_last_converged_state(
    long_chain, monkeypatch
):
    reads = _purity_read(monkeypatch)
    fake = long_chain.fake
    feasible = fake._feasible

    def only_the_read(spec):
        if reads and spec["type"] == "clmcompfracspec":
            return spec["goal"] == START
        return feasible(spec)

    fake._feasible = only_the_read
    code, out = _run(long_chain)
    assert code == command.EXIT["unsolved"]
    verdicts = [
        e for e in stage_tests._passes(long_chain) if e["part"] == "column_final"
    ]
    assert verdicts and verdicts[0]["passed"] is False
    detail = verdicts[0]["detail"]
    assert detail["converged"] is True and detail["final_pair_active"] is True
    assert detail["purity_goal_is_sheet"] is False
    first = next(
        s for s in _steps(out) if s["step"] == "column" and "ramp" in s["result"]
    )
    assert first["ok"] is False
    assert first["error"]["code"] == column_step.RAMP_STOPPED
    [text] = first["error"]["problems"]
    assert "converged, and 0 steps, to 0 of 4 planned steps" in text
    assert "the step was halved 3 of 3 times" in text
    ramp = first["result"]["ramp"]
    assert (ramp["done"], ramp["left_on"], ramp["set_back"]) == (0, START, True)
    assert [h["step"] for h in ramp["halved"]] == [0.5, 0.25, 0.125]
    to_x, to_p = column_step.ramp_measure(START, ramp["target"])
    eighth = to_p(to_x(START) + 0.125 / 4 * (to_x(ramp["target"]) - to_x(START)))
    assert ramp["failed_at"] == pytest.approx(eighth)
    assert fake.specs[_purity_spec(fake)]["goal"] == START
    result = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))
    stop = result["unsolved"]["first_column_stop"]
    assert (stop["code"], stop["part"]) == (column_step.RAMP_STOPPED, "column_final")


def test_a_refusal_of_the_final_half_is_the_parts_first_column_stop(
    long_chain, monkeypatch
):
    run, reads = column_step.run, column_step.column_state
    halves: list = []

    def call(*args, **kwargs):
        halves.append(kwargs.get("half"))
        try:
            return run(*args, **kwargs)
        finally:
            halves.pop()

    def state(lookup, case, **kwargs):
        out = reads(lookup, case, **kwargs)
        return {**out, "converged": False} if halves[-1:] == ["final"] else out

    monkeypatch.setattr(column_step, "run", call)
    monkeypatch.setattr(column_step, "column_state", state)
    code, out = _run(long_chain)
    assert code == command.EXIT["unsolved"]
    refused = [
        s
        for s in _steps(out)
        if s["step"] == "column"
        and (s["error"] or {}).get("code") == column_step.FINAL_ON_UNCONVERGED
    ]
    assert refused and all(s["error"]["class"] == "refused" for s in refused)
    assert all(s["write_seq"] is None for s in refused)
    result = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))
    stop = result["unsolved"]["first_column_stop"]
    assert (stop["code"], stop["part"]) == (
        column_step.FINAL_ON_UNCONVERGED,
        "column_final",
    )


def test_a_part_after_column_final_takes_the_columns_whole_test(
    long_chain, monkeypatch
):
    steps = long_chain.recycle_steps
    close = steps.close
    closed = []

    def closes(block, d0_record, params, **kw):
        result = close(block, d0_record, params, **kw)
        if params.get("recycle") == "RCY-2":
            closed.append(True)
        return result

    steps.close = closes
    reads = column_step.column_state

    def state(lookup, case, **kw):
        out = reads(lookup, case, **kw)
        return {**out, "degrees_of_freedom": 1} if closed else out

    monkeypatch.setattr(column_step, "column_state", state)
    code, _ = _run(long_chain)
    assert code == command.EXIT["unsolved"]
    passes = stage_tests._passes(long_chain)
    rcy2 = [e for e in passes if e["part"] == "recycle:RCY-2"]
    assert rcy2 and rcy2[0]["passed"] is False
    detail = rcy2[0]["detail"]
    assert detail["column_degrees_of_freedom"] == 1
    assert detail["column_final_pair_active"] is True
    assert detail["column_purity_goal_is_sheet"] is True


def test_the_save_fails_a_built_case_with_a_recycle_left_ignored(
    long_chain, monkeypatch
):
    def at_save(lookup, plan):
        long_chain.fake.units["RCY-1"]["puts"]["IsIgnored"] = True
        return None

    monkeypatch.setattr(stage, "unsolved_at_save", at_save)
    code, out = _run(long_chain)
    assert code == command.EXIT["unsolved"], stage_tests._log(long_chain.folder)[-6:]
    result = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))
    assert result["solved"] is False
    assert result["stop_reason"] == stage.RECYCLE_OPEN_AT_SAVE
    [left] = result["unsolved"]["recycles"]
    assert left["recycle"] == "RCY-1" and left["ignored"] is True
    end = stage_tests._loop_end(long_chain)
    assert end["solved"] is False and end["stop_reason"] == stage.RECYCLE_OPEN_AT_SAVE
    assert not (out / "built.hsc").exists()


def test_a_part_after_column_final_fails_where_the_purity_goal_is_not_the_sheets(
    long_chain,
):
    fake = long_chain.fake
    steps = long_chain.recycle_steps
    close = steps.close

    def moves_the_goal(block, d0_record, params, **kw):
        result = close(block, d0_record, params, **kw)
        if params.get("recycle") == "RCY-2":
            fake.specs[_purity_spec(fake)]["goal"] = START
        return result

    steps.close = moves_the_goal
    code, _ = _run(long_chain)
    assert code == command.EXIT["unsolved"]
    passes = stage_tests._passes(long_chain)
    rcy2 = [e for e in passes if e["part"] == "recycle:RCY-2"]
    assert rcy2 and rcy2[0]["passed"] is False
    detail = rcy2[0]["detail"]
    assert detail["recycles"] == {"RCY-1": "converged", "RCY-2": "converged"}
    assert detail["column_converged"] is True
    assert detail["column_final_pair_active"] is True
    assert detail["column_purity_goal_is_sheet"] is False
    [rcy1] = [e for e in passes if e["part"] == "recycle:RCY-1"][:1]
    assert rcy1["passed"] is True and rcy1["detail"]["column_converged"] is True
    assert "column_purity_goal_is_sheet" not in rcy1["detail"]


def test_the_half_that_the_columns_state_gives():
    unconverged = (
        {"converged": False, "final_pair_active": True},
        {"converged": None, "final_pair_active": False},
        {},
    )
    later = ("column_final", "recycle:RCY-2", "reaction_closed")
    for state in unconverged:
        for part in later:
            for rule in (False, True):
                assert stage.half_by_state(state, part, rule=rule) == "both"
    on_final = {"converged": True, "final_pair_active": True}
    on_start = {"converged": True, "final_pair_active": False}
    for part in later:
        assert stage.half_by_state(on_final, part) == "final"
        assert stage.half_by_state(on_final, part, rule=True) == "final"
        assert stage.half_by_state(on_start, part) == "both"
    assert stage.half_by_state(on_start, "column_final", rule=True) == "final"
    assert stage.half_by_state(on_start, "recycle:RCY-2", rule=True) == "both"


def test_column_finals_action_takes_both_where_the_column_has_not_converged(
    long_chain, monkeypatch
):
    real = stage.half_by_state
    asked: list[tuple[str, bool, str]] = []

    def unconverged_at_the_action(state, part, *, rule=False):
        if rule and part == "column_final" and not asked:
            state = {**state, "converged": False}
        half = real(state, part, rule=rule)
        asked.append((part, rule, half))
        return half

    monkeypatch.setattr(stage, "half_by_state", unconverged_at_the_action)
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    assert asked[0] == ("column_final", True, "both")
    steps = _steps(out)
    start, final = steps[2], steps[5]
    assert final["by"] == "rule" and final["ok"] is True
    assert final["params"] == {**start["params"], "half": "both"}
    assert final["result"]["final_pair_active"] is True
    assert _halves_before_the_cure(log) == ["start", "both"]


def _final_fails(monkeypatch, times):
    real = column_step.run
    failed: list[str] = []

    def run(*args, **kwargs):
        if kwargs.get("half") == "final" and len(failed) < times:
            failed.append(str(kwargs.get("part")))
            return {
                "result": {},
                "ok": False,
                "error": {
                    "class": "stop",
                    "code": "made_up_stop",
                    "problems": ["made up: the final half stopped"],
                },
            }
        return real(*args, **kwargs)

    monkeypatch.setattr(column_step, "run", run)
    return failed


def _set_cap(calls, uid):
    def answer(prompt):
        calls.append(json.loads(prompt))
        return {
            **stage_tests.STOP,
            "action": "set_cap",
            "reason": "the Recycle stopped at its cap",
            "expect": "it converges",
            "object": uid,
            "value": 150,
        }

    return answer


def _own_goals(chain):
    start = json.loads(
        next((chain.folder / "loop").glob("*/start_pair.json")).read_text("utf-8")
    )
    return (start["reflux_ratio"] * 1.25, start["distillate_kgmole_h"])


def _start_in_rcy1(chain, calls, goals=None):
    chain.fake.recycle_needs["RCY-1"] = 100
    return [
        _column_answer(chain, calls, "start", goals=goals),
        _set_cap(calls, "RCY-1"),
    ]


def test_column_finals_raise_takes_both_where_the_column_has_not_converged(
    long_chain, monkeypatch
):
    failed = _final_fails(monkeypatch, 2)
    long_chain.argv = [*long_chain.argv, "--free-rounds", "off"]
    real = stage.half_by_state

    def unconverged_at_the_raise(state, part, *, rule=False):
        if rule and part == "column_final" and len(failed) == 2:
            state = {**state, "converged": False}
        return real(state, part, rule=rule)

    monkeypatch.setattr(stage, "half_by_state", unconverged_at_the_raise)
    ordered = []
    called = column_step.run

    def run(*args, **kwargs):
        ordered.append((kwargs.get("by"), kwargs.get("in_order")))
        return called(*args, **kwargs)

    monkeypatch.setattr(column_step, "run", run)
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    assert failed == ["column_final", "column_final"]
    assert ("fallback", True) in ordered
    assert all(in_order for by, in_order in ordered if by in ("rule", "fallback"))
    start, *later = _before_the_cure([s for s in _steps(out) if s["step"] == "column"])
    assert [(s["by"], s["params"].get("half")) for s in later] == [
        ("rule", "final"),
        ("rule", "final"),
        ("fallback", "both"),
    ]
    on_start = {**start["params"], "half": "final"}
    assert later[0]["params"] == later[1]["params"] == on_start
    raised = dict(later[2]["params"])
    assert raised.pop("half") == "both"
    assert raised.pop("iteration_cap") > start["params"]["iteration_cap"]
    assert raised == {k: v for k, v in start["params"].items() if k != "iteration_cap"}
    assert later[2]["ok"] is True and later[2]["result"]["final_pair_active"] is True
    assert _halves_before_the_cure(log) == ["start", "both"]
    switch, ramp = [s for s in _steps(out) if s["step"] == "column"][-2:]
    assert switch["params"]["iteration_cap"] == later[2]["params"]["iteration_cap"]
    assert ramp["params"]["iteration_cap"] == later[2]["params"]["iteration_cap"]
    lines = stage_tests._jsonl(out / "write_log.jsonl")
    caps = [
        x["value"]
        for x in lines
        if x["member"] == "MaximumIterations" and x["part"] == "reaction_closed"
    ]
    assert caps and set(caps) == {later[2]["params"]["iteration_cap"]}


def test_the_rules_both_runs_on_its_own_parameters_after_a_builders_start_half(
    long_chain, monkeypatch
):
    calls = []
    harness = stage_tests.Harness(free=_start_in_rcy1(long_chain, calls, _own_goals))
    long_chain.hooks.loop = {**long_chain.hooks.loop, "run_agent": harness}
    real = stage.half_by_state
    asked = []

    def unconverged_at_the_action(state, part, *, rule=False):
        if rule and part == "column_final" and not asked:
            asked.append(part)
            state = {**state, "converged": False}
        return real(state, part, rule=rule)

    monkeypatch.setattr(stage, "half_by_state", unconverged_at_the_action)
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    assert asked == ["column_final"]
    rule_start, mine, final = _before_the_cure(
        [s for s in _steps(out) if s["step"] == "column"]
    )
    assert (mine["by"], mine["ok"], final["by"]) == ("builder", True, "rule")
    own = {k: v for k, v in mine["params"].items() if k != "half"}
    assert own["start_goals"] != rule_start["params"]["start_goals"]
    assert final["params"] == {**rule_start["params"], "half": "both"}
    assert final["ok"] is True and final["result"]["final_pair_active"] is True


def test_after_a_reset_column_finals_action_takes_the_call_its_checkpoint_saved(
    long_chain, monkeypatch
):
    failed = _final_fails(monkeypatch, 1)
    calls = []
    refused = {**stage_tests.STOP, "action": "made_up_action"}
    free = [*_start_in_rcy1(long_chain, calls, _own_goals), refused]
    long_chain.hooks.loop = {
        **long_chain.hooks.loop,
        "run_agent": stage_tests.Harness(free=free),
    }
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    assert failed == ["column_final"]
    assert [e["checkpoint"] for e in log if e.get("event") == "reset"] == [
        "reaction_resize"
    ]
    columns = _before_the_cure([s for s in _steps(out) if s["step"] == "column"])
    (mine,) = [s for s in columns if s["by"] == "builder"]
    own = {k: v for k, v in mine["params"].items() if k != "half"}
    finals = [s for s in columns if s["by"] == "rule"][1:]
    assert [s["params"] for s in finals] == [{**own, "half": "final"}] * 2
    assert finals[-1]["ok"] is True


def test_a_builders_start_call_that_did_not_converge_drives_no_rules_call(
    long_chain, monkeypatch
):
    real = column_step.run
    stopped = []

    def run(*args, **kwargs):
        if kwargs.get("half") == "start" and kwargs.get("by") == "builder":
            stopped.append(kwargs.get("part"))
            return {
                "result": {"converged": False},
                "ok": False,
                "error": {
                    "class": "stop",
                    "code": "made_up_stop",
                    "problems": ["made up: the start half stopped"],
                },
            }
        return real(*args, **kwargs)

    monkeypatch.setattr(column_step, "run", run)
    calls = []
    harness = stage_tests.Harness(free=_start_in_rcy1(long_chain, calls, _own_goals))
    long_chain.hooks.loop = {**long_chain.hooks.loop, "run_agent": harness}
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    assert stopped == ["recycle:RCY-1"]
    rule_start, mine, final = _before_the_cure(
        [s for s in _steps(out) if s["step"] == "column"]
    )
    assert (mine["by"], mine["ok"]) == ("builder", False)
    own = {k: v for k, v in mine["params"].items() if k != "half"}
    assert final["params"] == {**rule_start["params"], "half": "final"}
    assert final["params"] != {**own, "half": "final"} and final["ok"] is True


def test_a_builders_call_that_names_no_half_runs_both_on_an_unconverged_column(
    long_chain, monkeypatch
):
    long_chain.fake.recycle_needs["RCY-2"] = 100
    calls = []
    free = [_column_answer(long_chain, calls, None), _set_cap(calls, "RCY-2")]
    long_chain.hooks.loop = {
        **long_chain.hooks.loop,
        "run_agent": stage_tests.Harness(free=free),
    }
    real = stage.half_by_state

    def unconverged_for_the_builder(state, part, *, rule=False):
        if not rule:
            state = {**state, "converged": False}
        return real(state, part, rule=rule)

    monkeypatch.setattr(stage, "half_by_state", unconverged_for_the_builder)
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    assert [c["part"] for c in calls] == ["recycle:RCY-2", "recycle:RCY-2"]
    (mine,) = [s for s in _steps(out) if s["by"] == "builder" and s["step"] == "column"]
    assert "half" not in mine["params"] and mine["ok"] is True
    assert mine["result"]["half_by_default"] == "both"
    assert mine["result"]["final_pair_active"] is True
    assert "not_written" not in mine["result"] and "final_half" not in mine["result"]
    assert _halves_before_the_cure(log) == ["start", "final", "both"]


def test_the_rules_calls_of_the_column_take_the_purity_pairs_in_order(
    long_chain, monkeypatch
):
    calls = []
    harness = stage_tests.Harness(free=_start_in_rcy1(long_chain, calls))
    long_chain.hooks.loop = {**long_chain.hooks.loop, "run_agent": harness}
    real = column_step.run
    seen = []

    def run(*args, **kwargs):
        seen.append((kwargs.get("source"), kwargs.get("in_order")))
        return real(*args, **kwargs)

    monkeypatch.setattr(column_step, "run", run)
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    assert ("llm", False) in seen and ("rule", True) in seen
    assert set(seen) == {("llm", False), ("rule", True)}


def test_a_call_of_reaction_reads_the_column_and_each_recycle_after_each_release(
    long_chain,
):
    steps = long_chain.reaction_steps
    plain = steps.run

    def run(block, *args, **kwargs):
        block.hold()
        block.release()
        return plain(block, *args, **kwargs)

    steps.run = run
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    after = [e for e in log if e.get("event") == "block_after_release"]
    runs = [c for c in steps.calls if c[0] == "run"]
    assert runs and len(after) == len(runs)

    def held(label):
        return {
            e["hold"]
            for e in log
            if e.get("event") == "block_release" and e["label"] == label
        }

    assert {e["label"] for e in after} == {"reaction"}
    assert {e["hold"] for e in after} == held("reaction")
    assert held("recycle") and not held("recycle") & {e["hold"] for e in after}
    closed_by_part = [
        (False, ()),
        (False, ("RCY-1",)),
        (
            True,
            ("RCY-1", "RCY-2"),
        ),
        (True, ("RCY-1", "RCY-2")),
    ]
    names = {r["name"] for r in after[-1]["recycles"]}
    (column,) = set(after[-1]["members"]) - names
    assert names <= set(after[-1]["members"])
    for e, (with_column, closed) in zip(after, closed_by_part, strict=True):
        assert {"converged", "degrees_of_freedom", "active_pair"} <= set(e["column"])
        assert sorted(r["recycle"] for r in e["recycles"]) == ["RCY-1", "RCY-2"]
        assert {"state", "ignored", "iterations"} <= set(e["recycles"][0])
        assert e["seconds"] >= 0
        named = [r for r in e["recycles"] if r["recycle"] in closed]
        assert e["members"] == stage.loop_members(
            column if with_column else None, e["column"], named
        )


def test_a_call_of_reaction_asks_its_block_for_the_reads_after_its_last_release(
    long_chain,
):
    steps = long_chain.reaction_steps
    plain = steps.run
    seen = []

    def run(block, *args, **kwargs):
        before = block.loop_state()
        block.hold()
        block.release()
        seen.append((before, block.loop_state()))
        return plain(block, *args, **kwargs)

    steps.run = run
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    after = [e for e in log if e.get("event") == "block_after_release"]
    assert seen and len(seen) == len(after)
    for (before, state), logged in zip(seen, after, strict=True):
        assert before is None
        assert {"hold", "column", "recycles", "seconds"} <= set(state)
        assert {k: logged[k] for k in state} == state


WHOLE = {
    "guard": True,
    "end": "whole",
    "falls": 0,
    "write_backs": 0,
    "at_end": {"hold": 1, "members": {"made up": True}},
}

FELL = {
    "guard": True,
    "end": "loop_fell",
    "falls": 1,
    "write_backs": 1,
    "at_end": {"hold": 2, "members": {"made up": False}},
}


def _fell(**bed: Any) -> dict[str, Any]:
    return {
        "result": {"met": False, "passes_end": "loop_fell", "loop": FELL},
        "bed": {
            "met": False,
            "search_end": "loop_fell",
            "fell_at": {"pass": 1, "trial": 1, "length_m": 2.5, "move_doublings": 0.5},
            "restored": False,
            "last_whole_length_m": 1.0,
            **bed,
        },
    }


def _guarded(chain, monkeypatch, *calls: dict[str, Any]) -> dict[str, float]:
    from . import fake_spec_flowsheet as fake_module

    steps = chain.reaction_steps
    steps.CLOSED_LOOP_KEYS = ("trial_budget", *step_calls.STAGE_ONLY_KEYS)
    plain = steps.check_params

    def check_params(params, d0_record, reactions, **kwargs):
        if kwargs.get("mode") == "closed_loop":
            params = {k: v for k, v in params.items() if k == "trial_budget"}
        return plain(params, d0_record, reactions, **kwargs)

    steps.check_params = check_params
    steps.closed_calls = list(calls)
    lengths = {BED: 2.0}
    monkeypatch.setattr(
        fake_module.Unit,
        "TubeLengthValue",
        property(lambda unit: lengths.get(unit._name)),
        raising=False,
    )
    return lengths


def _lengths_kept_with_the_case(monkeypatch, lengths: dict[str, float]) -> None:
    from . import fake_spec_flowsheet as fake_module

    kept: dict[str, dict[str, float]] = {}
    save, open_ = fake_module.FakeSpecFlowsheet.save, fake_module.FakeSpecFlowsheet.open

    def saving(self, path):
        save(self, path)
        if not self.held:
            kept[f"{self.tokens:06d}"] = dict(lengths)

    def opening(self, path):
        case = open_(self, path)
        data = Path(path).read_bytes()
        marker = b"saved by FakeSpecFlowsheet "
        if marker in data:
            token = data.split(marker, 1)[1][:6].decode("ascii", "replace")
            if token in kept:
                lengths.clear()
                lengths.update(kept[token])
        return case

    monkeypatch.setattr(fake_module.FakeSpecFlowsheet, "save", saving)
    monkeypatch.setattr(fake_module.FakeSpecFlowsheet, "open", opening)


def _starts(log: list[dict[str, Any]], part: str = "reaction_closed") -> list[dict]:
    return [e for e in log if e.get("event") == "reaction_start" and e["part"] == part]


def _verdicts(chain, part: str = "reaction_closed") -> list[tuple[str, bool]]:
    return [
        (e["action"], e["passed"])
        for e in stage_tests._passes(chain)
        if e["part"] == part
    ]


def _release_s(chain) -> float:
    from sketch2sim.optim.spec_loop import templates

    (column,) = chain.record["columns"].values()
    trays = int(column.get("trays") or 0)
    return templates.release_deadline_s(trays, templates.load_defaults())


BOUND_IN_RESIZE = {
    "result": {
        "met": False,
        "sizings_met": False,
        "loop": {**WHOLE, "falls": 1, "write_backs": 1},
    },
    "bed": {
        "met": False,
        "sizing_met": False,
        "search_end": step_calls.LOOP_BOUND,
        "fell_at": {"pass": 1, "trial": 1, "length_m": 2.5, "move_doublings": 0.5},
        "restored": True,
        "last_whole_length_m": 2.0,
        "move_ceiling_doublings": 0.25,
    },
}


@pytest.mark.parametrize("end", ["bound", "fell"])
def test_reaction_resize_passes_on_a_bound_bed_on_a_whole_loop_not_on_a_fallen_one(
    long_chain, monkeypatch, end
):
    fell = _fell(sizing_met=False)
    fell["result"]["sizings_met"] = False
    _guarded(long_chain, monkeypatch, BOUND_IN_RESIZE if end == "bound" else fell)
    long_chain.argv = [*long_chain.argv, "--free-rounds", "off"]
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    first = [
        e for e in stage_tests._passes(long_chain) if e["part"] == "reaction_resize"
    ]
    detail = first[0]["detail"]
    assert detail["sizings_met"] is False
    runs = [c[1] for c in long_chain.reaction_steps.calls if c[0] == "run"]
    assert runs[1]["params"]["loop_guard"] is True
    if end == "bound":
        assert _verdicts(long_chain, "reaction_resize") == [("fixed", True)]
        assert detail["loop_bound"] == [BED] and detail["loop_whole_at_end"] is True
        [named] = detail["beds_off_band"]
        assert (named["bed"], named["search_end"]) == (BED, step_calls.LOOP_BOUND)
        result = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))
        assert [b["bed"] for b in result["beds_off_band"]["reaction_resize"]] == [BED]
        assert len(runs) == 4
        assert "move_ceiling_doublings" not in runs[2]["params"]
    else:
        assert _verdicts(long_chain, "reaction_resize") == [
            ("fixed", False),
            ("reset_and_run", True),
        ]
        assert detail["loop_bound"] == [] and detail["loop_whole_at_end"] is False


def test_a_long_order_with_no_loop_that_avoids_the_column_gives_resize_no_guard(
    long_chain, monkeypatch
):
    long_chain.recycle_steps.plan = {
        "without_column": [],
        "through_column": ["RCY-1", "RCY-2"],
    }
    _guarded(long_chain, monkeypatch)
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    runs = [c[1] for c in long_chain.reaction_steps.calls if c[0] == "run"]
    assert [r["mode"] for r in runs] == ["build", *["closed_loop"] * 3]
    assert "loop_guard" not in runs[1]["params"]
    assert runs[1]["params"] == {"volume_reference_m3": {BED: 2.5}}
    assert [r["params"]["loop_guard"] for r in runs[2:]] == [True, True]
    starts = [e for e in log if e.get("event") == "reaction_start"]
    assert [(e["part"], e["refused"]) for e in starts] == [
        ("reaction_resize", None),
        ("reaction_closed", None),
        ("reaction_closed", None),
    ]
    assert starts[0]["members"] == {}
    assert len(starts[1]["members"]) == 3 and all(starts[1]["members"].values())


def test_a_closed_loop_call_of_reaction_gets_the_stage_only_keys(
    long_chain, monkeypatch
):
    steps = long_chain.reaction_steps
    _guarded(
        long_chain,
        monkeypatch,
        {"result": {"loop": WHOLE}, "bed": {"move_ceiling_doublings": 0.5}},
        {"result": {"loop": WHOLE}, "bed": {"move_ceiling_doublings": 0.25}},
    )
    steps.bed_extra["closed_loop"] = {"volume_m3": 5.0}
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    runs = [c[1] for c in steps.calls if c[0] == "run"]
    assert [r["mode"] for r in runs] == ["build", *["closed_loop"] * 3]
    assert not set(runs[0]["params"]) & set(step_calls.STAGE_ONLY_KEYS)
    base = {"loop_guard": True, "volume_reference_m3": {BED: 2.5}}
    assert [r["params"] for r in runs[1:]] == [
        base,
        base,
        {**base, "move_ceiling_doublings": {BED: 0.25}},
    ]
    starts = [e for e in log if e.get("event") == "reaction_start"]
    assert [(e["part"], e["refused"]) for e in starts] == [
        ("reaction_resize", None),
        ("reaction_closed", None),
        ("reaction_closed", None),
    ]
    assert [e["beds"] for e in starts] == [{BED: 2.0}] * 3
    pairs = [e["column"]["pair"] for e in starts]
    assert pairs[0] == pairs[1] == sorted(stage.START_PAIR)
    assert pairs[2] == sorted(("purity", "reflux_ratio"))
    assert len(starts[0]["members"]) == 1
    assert set(starts[0]["members"]) < set(starts[1]["members"])
    assert len(starts[1]["members"]) == 3 and all(starts[1]["members"].values())
    release_s = _release_s(long_chain)
    for e in starts:
        assert e["settle_deadline_s"] == release_s and e["settle_s"] >= 0
    for record in _steps(out):
        if record["step"] == "reaction":
            assert not set(record["params"]) & set(step_calls.STAGE_ONLY_KEYS)


def test_a_call_after_one_that_ended_whole_on_the_same_column_gets_previous(
    long_chain, monkeypatch
):
    short = "a made-up reason: short of its band"
    _guarded(
        long_chain,
        monkeypatch,
        {},
        {"result": {"loop": WHOLE}},
        {
            "result": {"met": False, "loop": WHOLE},
            "bed": {
                "met": False,
                "search_end": "trial_budget",
                "short_of_band": short,
                "move_ceiling_doublings": 0.5,
            },
        },
    )
    calls: list[dict[str, Any]] = []

    def call_reaction(prompt):
        calls.append(json.loads(prompt))
        return {
            **stage_tests.STOP,
            "action": "call_step",
            "reason": "the beds again on the closed loop",
            "expect": "the beds met",
            "step": "reaction",
            "params": [],
        }

    harness = stage_tests.Harness(free=[call_reaction])
    long_chain.hooks.loop = {**long_chain.hooks.loop, "run_agent": harness}
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    assert [c["part"] for c in calls] == ["reaction_closed"]
    last, mine = [s for s in _steps(out) if s["step"] == "reaction"][-2:]
    assert (last["by"], mine["by"]) == ("rule", "builder")
    [bed] = last["result"]["result"]["beds"]
    runs = [c[1] for c in long_chain.reaction_steps.calls if c[0] == "run"]
    assert runs[-1]["params"] == {
        "loop_guard": True,
        "volume_reference_m3": {BED: 2.5},
        "move_ceiling_doublings": {BED: 0.5},
        "previous": {
            BED: {
                "volume_m3": 2.5,
                "outlet_temperature_C": bed["outlet_temperature_C"],
                "conversion": 0.5,
                "short_of_band": short,
                "met": False,
            }
        },
    }
    starts = _starts(log)
    assert starts[2]["column"] == starts[1]["column"]
    assert _verdicts(long_chain) == [("fixed", False), ("call_step", True)]


def test_a_builders_call_that_gives_loop_guard_is_refused_and_opens_no_block(
    long_chain, monkeypatch
):
    _guarded(
        long_chain,
        monkeypatch,
        {},
        {"result": {"loop": WHOLE}},
        {
            "result": {"met": False, "loop": WHOLE},
            "bed": {
                "met": False,
                "search_end": "trial_budget",
                "short_of_band": "a made-up reason: short of its band",
                "move_ceiling_doublings": 0.5,
            },
        },
    )
    harness = stage_tests.Harness(
        free=[
            {
                **stage_tests.STOP,
                "action": "call_step",
                "reason": "the beds again, with the guard on",
                "expect": "the beds met",
                "step": "reaction",
                "params": [{"name": "loop_guard", "value": True}],
            }
        ]
    )
    seen: list[list[str]] = []

    def run_agent(**kwargs):
        if kwargs["schema_name"] == "free_round_action":
            validate = kwargs["validate"]

            def recording(answer):
                value, problems = validate(answer)
                seen.append(list(problems))
                return value, problems

            kwargs = {**kwargs, "validate": recording}
        return harness(**kwargs)

    long_chain.hooks.loop = {**long_chain.hooks.loop, "run_agent": run_agent}
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    assert seen == [
        [
            "loop_guard: only the stage gives this key, to the calls of reaction in"
            " the parts of mode closed_loop where it applies; the builder never"
            " gives it"
        ]
    ]
    [refused] = [
        r["round"]
        for r in stage_tests._jsonl(out / "rounds.jsonl")
        if r["part"] == "reaction_closed" and r["action"] == "refused"
    ]
    assert refused >= 1
    assert [e for e in log if e.get("event") == "switched_back"]
    assert not [
        e for e in log if e.get("event") == "block_begin" and e.get("round") == refused
    ]
    steps = _steps(out)
    assert not [s for s in steps if s["round"] == refused or s["by"] == "builder"]
    assert _verdicts(long_chain) == [("fixed", False), ("reset_and_run", True)]


def test_after_a_call_that_ends_loop_fell_the_part_repairs_the_column_then_reaction(
    long_chain, monkeypatch
):
    read: dict[str, dict[str, float]] = {}

    def written_back():
        read["lengths"][BED] = 1.0

    read["lengths"] = _guarded(
        long_chain,
        monkeypatch,
        {},
        {"result": {"loop": WHOLE}},
        {**_fell(move_ceiling_doublings=0.25), "then": written_back},
    )
    long_chain.argv = [*long_chain.argv, "--free-rounds", "off"]
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    assert not [e for e in log if e.get("event") == "reset"]
    steps = _steps(out)
    assert [(s["step"], s["by"]) for s in steps[-6:]] == [
        ("column", "rule"),
        ("reaction", "rule"),
        ("column", "rule"),
        ("reaction", "rule"),
        ("column", "fallback"),
        ("reaction", "fallback"),
    ]
    assert steps[-2]["params"]["half"] == "final"
    starts = _starts(log)
    assert [e["refused"] for e in starts] == [None, None, None]
    assert starts[2]["column"] == starts[1]["column"]
    assert (starts[1]["beds"], starts[2]["beds"]) == ({BED: 2.0}, {BED: 1.0})
    runs = [c[1] for c in long_chain.reaction_steps.calls if c[0] == "run"]
    assert runs[-1]["params"]["move_ceiling_doublings"] == {BED: 0.25}
    assert "previous" not in runs[-1]["params"]
    assert _verdicts(long_chain) == [("fixed", False), ("reset_and_run", True)]


def test_a_repeat_of_a_call_that_ended_loop_fell_is_refused_at_no_release(
    long_chain, monkeypatch
):
    _guarded(
        long_chain,
        monkeypatch,
        {},
        {"result": {"loop": WHOLE}, "bed": {"move_ceiling_doublings": 0.5}},
        _fell(move_ceiling_doublings=0.5),
    )
    long_chain.argv = [*long_chain.argv, "--free-rounds", "off"]
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["unsolved"], log[-8:]
    runs = [c[1] for c in long_chain.reaction_steps.calls if c[0] == "run"]
    assert len(runs) == 4
    assert runs[-1]["params"]["move_ceiling_doublings"] == {BED: 0.5}
    starts = _starts(log)
    assert [e["refused"] for e in starts] == [
        None,
        None,
        step_calls.REPEAT_OF_FALLEN_CALL,
    ]
    refused = [s for s in _steps(out) if s["step"] == "reaction"][-1]
    assert refused["by"] == "fallback"
    assert refused["error"]["code"] == step_calls.REPEAT_OF_FALLEN_CALL
    assert [p for p in refused["error"]["problems"] if str({BED: 0.5}) in p]
    after = log[log.index(starts[2]) :]
    assert not [
        e
        for e in after
        if e.get("event") == "block_begin" and e.get("by") == "step:reaction"
    ]
    assert _verdicts(long_chain)[:2] == [("fixed", False), ("reset_and_run", False)]


def test_a_call_after_a_fall_handed_the_halved_ceiling_is_no_repeat(
    long_chain, monkeypatch
):
    _guarded(
        long_chain,
        monkeypatch,
        {},
        {"result": {"loop": WHOLE}},
        _fell(move_ceiling_doublings=0.25),
    )
    long_chain.argv = [*long_chain.argv, "--free-rounds", "off"]
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    runs = [c[1] for c in long_chain.reaction_steps.calls if c[0] == "run"]
    assert len(runs) == 5
    assert "move_ceiling_doublings" not in runs[3]["params"]
    assert runs[4]["params"]["move_ceiling_doublings"] == {BED: 0.25}
    starts = _starts(log)
    assert [e["refused"] for e in starts] == [None, None, None]
    assert (starts[2]["beds"], starts[2]["column"]) == (
        starts[1]["beds"],
        starts[1]["column"],
    )
    assert _verdicts(long_chain) == [("fixed", False), ("reset_and_run", True)]


def test_a_fall_with_the_ceiling_at_its_floor_stops_the_build_as_loop_bound(
    long_chain, monkeypatch
):
    floor = 2.0**-6
    read: dict[str, dict[str, float]] = {}

    def written_back():
        read["lengths"][BED] = 1.0

    read["lengths"] = _guarded(
        long_chain,
        monkeypatch,
        {},
        {"result": {"loop": WHOLE}, "bed": {"move_ceiling_doublings": floor}},
        {**_fell(move_ceiling_doublings=floor), "then": written_back},
    )
    long_chain.argv = [*long_chain.argv, "--free-rounds", "off"]
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["unsolved"], log[-8:]
    runs = [c[1] for c in long_chain.reaction_steps.calls if c[0] == "run"]
    assert len(runs) == 4
    assert runs[-1]["params"]["move_ceiling_doublings"] == {BED: floor}
    assert [e["refused"] for e in _starts(log)] == [None, None]
    assert not [s for s in _steps(out) if s["by"] == "fallback"]
    assert stage_tests._loop_end(long_chain)["stop_reason"].startswith(
        f"{step_calls.LOOP_BOUND}: "
    )


def test_a_sizing_call_that_falls_at_the_floor_stops_before_the_ramp_writes(
    long_chain, monkeypatch
):
    floor = 2.0**-6
    read: dict[str, dict[str, float]] = {}

    def written_back():
        read["lengths"][BED] = 1.0

    bound = {
        "result": {"met": False, "loop": {**WHOLE, "falls": 1, "write_backs": 1}},
        "bed": {
            "met": False,
            "search_end": step_calls.LOOP_BOUND,
            "fell_at": {
                "pass": 1,
                "trial": 1,
                "length_m": 1.1,
                "move_doublings": floor,
            },
            "restored": True,
            "last_whole_length_m": 1.0,
        },
    }
    read["lengths"] = _guarded(
        long_chain,
        monkeypatch,
        {},
        {**_fell(move_ceiling_doublings=floor), "then": written_back},
        bound,
    )
    long_chain.argv = [*long_chain.argv, "--free-rounds", "off"]
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["unsolved"], log[-8:]
    runs = [c[1] for c in long_chain.reaction_steps.calls if c[0] == "run"]
    assert len(runs) == 4
    assert runs[-1]["params"]["move_ceiling_doublings"] == {BED: floor}
    steps = _steps(out)
    assert [(s["step"], s["by"]) for s in steps[-4:]] == [
        ("column", "rule"),
        ("reaction", "rule"),
        ("column", "fallback"),
        ("reaction", "fallback"),
    ]
    assert [e["refused"] for e in _starts(log)] == [None, None]
    assert stage_tests._loop_end(long_chain)["stop_reason"].startswith(
        f"{step_calls.LOOP_BOUND}: "
    )


def _bed(name: str, **keys: Any) -> dict[str, Any]:
    return {
        "name": name,
        "inlet": BED_IN,
        "outlet": BED_OUT,
        "volume_m3": 2.5,
        "diameter_m": 0.05,
        "tubes": 400,
        "void_fraction": 1.0,
        "outlet_temperature_C": 500.0,
        "conversion": 0.5,
        "solved": True,
        "met": True,
        "sizing_met": True,
        **keys,
    }


def test_a_bed_held_after_anothers_fall_at_the_floor_is_not_floored(
    long_chain, monkeypatch
):
    floor = 2.0**-6
    other = "R-2 Bed"
    read: dict[str, dict[str, float]] = {}

    def written_back():
        read["lengths"][BED] = 1.0

    fell_at = {"pass": 1, "trial": 1, "length_m": 2.5, "move_doublings": 0.5}
    read["lengths"] = _guarded(
        long_chain,
        monkeypatch,
        {},
        {
            "result": {
                "loop": WHOLE,
                "beds": [
                    _bed(BED, move_ceiling_doublings=0.5),
                    _bed(other, move_ceiling_doublings=floor),
                ],
            }
        },
        {
            "result": {
                "met": False,
                "passes_end": "loop_fell",
                "loop": FELL,
                "beds": [
                    _bed(
                        BED,
                        met=False,
                        search_end="loop_fell",
                        fell_at=fell_at,
                        restored=False,
                        last_whole_length_m=1.0,
                        move_ceiling_doublings=0.25,
                    ),
                    _bed(
                        other,
                        met=False,
                        search_end="loop_fell",
                        fell_at=None,
                        move_ceiling_doublings=floor,
                    ),
                ],
            },
            "then": written_back,
        },
    )
    long_chain.argv = [*long_chain.argv, "--free-rounds", "off"]
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    runs = [c[1] for c in long_chain.reaction_steps.calls if c[0] == "run"]
    assert len(runs) == 5
    assert runs[3]["params"]["move_ceiling_doublings"] == {BED: 0.5, other: floor}
    assert runs[4]["params"]["move_ceiling_doublings"] == {BED: 0.25, other: floor}
    fallen = [s for s in _steps(out) if s["step"] == "reaction"][-2]
    assert step_calls.fallen_beds(fallen) == [BED, other]
    assert step_calls.beds_that_fell(fallen) == [BED]
    assert [e["refused"] for e in _starts(log)] == [None, None, None]
    assert _verdicts(long_chain) == [("fixed", False), ("reset_and_run", True)]


def test_the_floor_reads_h_up_to_r_s1s_own_bound():
    class Rows:
        def __init__(self, value, top=None):
            self.value = value
            if top is not None:
                self.HALVINGS_MAX = top

        def load_defaults(self):
            return {stage.LOOP_HALVINGS_ROW: {"value": self.value}}

    assert not hasattr(stage, "HALVINGS_MAX")
    assert stage.loop_ceiling_floor(Rows("6")) is None
    assert stage.loop_ceiling_floor(Rows("29", top=29)) == 2.0**-29
    assert stage.loop_ceiling_floor(Rows("30", top=29)) is None
    assert stage.loop_ceiling_floor(Rows("0", top=29)) == 1.0
    assert stage.loop_ceiling_floor(Rows("6.5", top=29)) is None
    assert stage.loop_ceiling_floor(Rows("11", top=10)) is None
    assert stage.loop_ceiling_floor(Rows("10", top=10)) == 2.0**-10


def test_a_switch_that_reads_no_value_stops_the_cure_by_its_name(
    long_chain, monkeypatch
):
    monkeypatch.setattr(stage, "kept_start_goals", lambda values, units: None)
    long_chain.argv = [*long_chain.argv, "--free-rounds", "off"]
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    steps = _steps(out)
    switch, *repair = steps[-5:]
    assert (switch["step"], switch["by"], switch["ok"]) == ("column", "rule", False)
    assert switch["error"]["code"] == stage.SWITCH_UNREAD
    assert [(s["step"], s["by"], s["ok"]) for s in repair] == [
        ("column", "fallback", True),
        ("reaction", "fallback", True),
        ("column", "fallback", True),
        ("reaction", "fallback", True),
    ]
    assert repair[2]["params"]["half"] == "final"
    halves = [e["half"] for e in log if e.get("event") == "column_step"]
    assert halves[-2:] == ["start", "final"]
    pairs = [e["column"]["pair"] for e in _starts(log)]
    assert pairs == [sorted(stage.START_PAIR), sorted(("purity", "reflux_ratio"))]
    unread = [e["part"] for e in log if e.get("event") == "column_switch_unread"]
    assert unread == ["reaction_closed"]
    assert not [e for e in log if e.get("event") == "reset"]
    assert _verdicts(long_chain) == [("fixed", False), ("reset_and_run", True)]


def test_a_switch_that_does_not_end_ok_is_repaired_on_the_start_pair(
    long_chain, monkeypatch
):
    real = column_step.run
    stopped: list[bool] = []

    def run(*args, **kwargs):
        switch = (
            kwargs.get("part") == "reaction_closed" and kwargs.get("reset") is False
        )
        if switch and not stopped:
            stopped.append(True)
            return {
                "result": {},
                "ok": False,
                "error": {
                    "class": "stop",
                    "code": "made_up_stop",
                    "problems": ["made up: the switch stopped"],
                },
            }
        return real(*args, **kwargs)

    monkeypatch.setattr(column_step, "run", run)
    long_chain.argv = [*long_chain.argv, "--free-rounds", "off"]
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    assert stopped == [True]
    steps = _steps(out)
    switch, *repair = steps[-5:]
    assert (switch["step"], switch["by"], switch["ok"]) == ("column", "rule", False)
    assert [(s["step"], s["by"], s["ok"]) for s in repair] == [
        ("column", "fallback", True),
        ("reaction", "fallback", True),
        ("column", "fallback", True),
        ("reaction", "fallback", True),
    ]
    assert repair[2]["params"]["half"] == "final"
    pairs = [e["column"]["pair"] for e in _starts(log)]
    assert pairs == [sorted(stage.START_PAIR), sorted(("purity", "reflux_ratio"))]
    assert _verdicts(long_chain) == [("fixed", False), ("reset_and_run", True)]


def test_a_cure_whose_sizing_call_is_refused_is_repaired_on_the_start_pair_first(
    long_chain, monkeypatch
):
    real = stage.loop_members
    first: list[bool] = []

    def members(column_name, column, recycles):
        out = real(column_name, column, recycles)
        if len(recycles) == 2 and not first:
            first.append(True)
            out[str(recycles[-1].get("name"))] = False
        return out

    monkeypatch.setattr(stage, "loop_members", members)
    long_chain.argv = [*long_chain.argv, "--free-rounds", "off"]
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    assert first == [True]
    steps = _steps(out)
    assert [(s["step"], s["by"], s["ok"]) for s in steps[-6:]] == [
        ("column", "rule", True),
        ("reaction", "rule", False),
        ("column", "fallback", True),
        ("reaction", "fallback", True),
        ("column", "fallback", True),
        ("reaction", "fallback", True),
    ]
    assert steps[-5]["error"]["code"] == step_calls.REACTION_ON_FALLEN_LOOP
    assert steps[-2]["params"]["half"] == "final"
    halves = [e["half"] for e in log if e.get("event") == "column_step"]
    assert halves[-3:] == ["start", "start", "final"]
    assert _verdicts(long_chain) == [("fixed", False), ("reset_and_run", True)]


def _purity_start_call(chain, calls):
    def answer(prompt):
        calls.append(json.loads(prompt))
        argv = chain.argv
        sheet = json.loads(
            Path(argv[argv.index("--answers") + 1]).read_text(encoding="utf-8")
        )
        return {
            **stage_tests.STOP,
            "action": "call_step",
            "reason": "the column goes on the purity pair",
            "expect": "the column converges on it",
            "step": "column",
            "params": [
                {"name": "start_pair", "value": "purity+reflux_ratio"},
                {"name": "final_pair", "value": "purity+reflux_ratio"},
                {
                    "name": "start_goal_purity",
                    "value": float(sheet["product"]["purity"]["value"]),
                },
                {"name": "start_goal_reflux_ratio", "value": 2.0},
                {"name": "iteration_cap", "value": 1000.0},
                {"name": "condenser_temperature_C", "value": 40.0},
            ],
        }

    return answer


_REFUSED = {
    **stage_tests.STOP,
    "action": "call_step",
    "reason": "made up: an answer that the round refuses",
    "expect": "the fixed menu's action runs",
    "step": "column",
    "params": [{"name": "made_up", "value": 1.0}],
}


def _builder_then_fixed_menu(chain, calls):
    return stage_tests.Harness(
        free=[_purity_start_call(chain, calls), *[_REFUSED] * 60]
    )


def _after_the_switch(out: Path) -> list[dict[str, Any]]:
    steps = _steps(out)
    at = max(
        i
        for i, s in enumerate(steps)
        if s["step"] == "column"
        and (s.get("error") or {}).get("code") == stage.SWITCH_UNREAD
    )
    return steps[at + 1 :]


def test_the_repair_after_a_switch_unread_makes_no_start_half_on_a_purity_pair(
    long_chain, monkeypatch
):
    monkeypatch.setattr(stage, "filled_top_pressure", lambda *args, **kwargs: None)
    monkeypatch.setattr(stage, "kept_start_goals", lambda values, units: None)
    calls: list[Any] = []
    harness = _builder_then_fixed_menu(long_chain, calls)
    long_chain.hooks.loop = {**long_chain.hooks.loop, "run_agent": harness}
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["unsolved"], log[-8:]
    assert [c["part"] for c in calls] == ["column_start"]
    mine = [s for s in _steps(out) if s["by"] == "builder"]
    assert [(s["step"], s["ok"]) for s in mine] == [("column", True)]
    assert sorted(mine[0]["params"]["start_pair"]) == sorted(("purity", "reflux_ratio"))
    unread = [e for e in log if e.get("event") == "column_switch_unread"]
    assert [(e["part"], e.get("repair")) for e in unread] == [
        ("reaction_closed", None),
        ("reaction_closed", True),
    ]
    assert unread[1]["why"] == "no parameters of the column on the start pair are known"
    after = _after_the_switch(out)
    assert [(s["step"], s["by"], s["ok"]) for s in after[:1]] == [
        ("column", "fallback", False)
    ]
    assert after[0]["error"]["class"] == "refused"
    assert after[0].get("write_seq") is None
    assert not [
        s
        for s in after
        if s["step"] == "column" and "purity" in (s["params"].get("start_pair") or [])
    ]
    assert not [s for s in after if s["step"] == "reaction"]
    blocks = [
        e
        for e in log[log.index(unread[0]) :]
        if e.get("event") == "block_begin" and e.get("by") == "step:reaction"
    ]
    assert not blocks


def test_the_repair_after_a_switch_unread_takes_the_columns_start_pair_parameters(
    long_chain, monkeypatch
):
    monkeypatch.setattr(stage, "kept_start_goals", lambda values, units: None)
    real = column_step.run

    def run(*args, **kwargs):
        if kwargs.get("part") == "column_start" and kwargs.get("source") == "rule":
            return {
                "result": {},
                "ok": False,
                "error": {
                    "class": "stop",
                    "code": "made_up_stop",
                    "problems": ["made up: the rule's start call stopped"],
                },
            }
        return real(*args, **kwargs)

    monkeypatch.setattr(column_step, "run", run)
    calls: list[Any] = []
    harness = _builder_then_fixed_menu(long_chain, calls)
    long_chain.hooks.loop = {**long_chain.hooks.loop, "run_agent": harness}
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    assert [c["part"] for c in calls] == ["column_start"]
    mine = [s for s in _steps(out) if s["by"] == "builder"]
    assert sorted(mine[0]["params"]["start_pair"]) == sorted(("purity", "reflux_ratio"))
    after = _after_the_switch(out)
    assert [(s["step"], s["by"], s["ok"]) for s in after] == [
        ("column", "fallback", True),
        ("reaction", "fallback", True),
        ("column", "fallback", True),
        ("reaction", "fallback", True),
    ]
    assert sorted(after[0]["params"]["start_pair"]) == sorted(stage.START_PAIR)
    unread = [e for e in log if e.get("event") == "column_switch_unread"]
    assert [e.get("repair") for e in unread] == [None]


def test_a_call_whose_stage_keys_the_check_refuses_shows_the_builder_one_problem(
    long_chain, monkeypatch
):
    _guarded(long_chain, monkeypatch, *[{"result": {"loop": WHOLE}}] * 3)
    reaction = long_chain.reaction_steps
    guarded = reaction.check_params
    merged: list[bool] = []
    made_up = "volume_reference_m3.RX-1: not a number above 0"

    def check_params(params, d0_record, reactions, **kwargs):
        problems = guarded(params, d0_record, reactions, **kwargs)
        if "volume_reference_m3" in params:
            merged.append(True)
            if len(merged) == 2:
                problems = [*problems, made_up]
        return problems

    reaction.check_params = check_params
    long_chain.argv = [*long_chain.argv, "--free-rounds", "off"]
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    steps = _steps(out)
    assert [(s["step"], s["by"], s["ok"]) for s in steps[-6:]] == [
        ("column", "rule", True),
        ("reaction", "rule", False),
        ("column", "fallback", True),
        ("reaction", "fallback", True),
        ("column", "fallback", True),
        ("reaction", "fallback", True),
    ]
    error = steps[-5]["error"]
    assert error["problems"] == [step_calls.STAGE_KEYS_REFUSED_TEXT]
    assert error["stage_key_problems"] == [made_up]
    shown = free_rounds.last_result(steps[-5])
    assert shown["error"]["problems"] == [step_calls.STAGE_KEYS_REFUSED_TEXT]
    assert not any(key in str(shown) for key in step_calls.STAGE_ONLY_KEYS)
    lines = [
        e
        for e in log
        if e.get("event") in ("reaction_start", "reaction_start_refused")
        and e.get("part") == "reaction_closed"
    ]
    assert [(e["event"], e.get("refused")) for e in lines[:2]] == [
        ("reaction_start", None),
        ("reaction_start_refused", None),
    ]
    assert lines[1]["code"] == step_calls.STAGE_KEYS_REFUSED
    assert "stage_keys" not in lines[1] and "round" not in lines[1]
    assert [e.get("event") for e in log].count("reaction_start_refused") == 1
    assert _verdicts(long_chain) == [("fixed", False), ("reset_and_run", True)]


def _cure_read(monkeypatch, then) -> list[bool]:
    real = stage.loop_members
    first: list[bool] = []

    def members(column_name, column, recycles):
        out = real(column_name, column, recycles)
        if len(recycles) == 2 and not first:
            first.append(True)
            return then(out)
        return out

    monkeypatch.setattr(stage, "loop_members", members)
    return first


def _refused_then_repaired(long_chain, out: Path, log: list[dict[str, Any]]) -> dict:
    steps = _steps(out)
    assert [(s["step"], s["by"], s["ok"]) for s in steps[-6:]] == [
        ("column", "rule", True),
        ("reaction", "rule", False),
        ("column", "fallback", True),
        ("reaction", "fallback", True),
        ("column", "fallback", True),
        ("reaction", "fallback", True),
    ]
    refused = steps[-5]
    assert refused["error"]["code"] == step_calls.REACTION_ON_FALLEN_LOOP
    starts = _starts(log)
    assert starts[0]["refused"] == step_calls.REACTION_ON_FALLEN_LOOP
    assert not [
        e
        for e in log[log.index(starts[0]) : log.index(starts[1])]
        if e.get("event") == "block_begin" and e.get("by") == "step:reaction"
    ]
    assert _verdicts(long_chain) == [("fixed", False), ("reset_and_run", True)]
    return refused


def test_a_start_read_that_raises_refuses_the_call_at_no_release(
    long_chain, monkeypatch
):
    def raising(out):
        raise RuntimeError("made up: the read failed")

    first = _cure_read(monkeypatch, raising)
    long_chain.argv = [*long_chain.argv, "--free-rounds", "off"]
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    assert first == [True]
    refused = _refused_then_repaired(long_chain, out, log)
    assert "made up: the read failed" in _starts(log)[0]["error"]
    assert [p for p in refused["error"]["problems"] if "raised" in p]


def test_an_empty_members_refuses_the_call(long_chain, monkeypatch):
    first = _cure_read(monkeypatch, lambda out: {})
    long_chain.argv = [*long_chain.argv, "--free-rounds", "off"]
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    assert first == [True]
    refused = _refused_then_repaired(long_chain, out, log)
    assert _starts(log)[0]["members"] == {}
    assert refused["error"]["problems"] == [
        "the stage's read before the call shows the loop not whole: {}"
    ]


def test_a_settle_past_its_deadline_ends_the_stage(long_chain, monkeypatch):
    from sketch2sim.optim.hysys import SessionTimeout
    from sketch2sim.optim.spec_loop import writer

    real = writer.LoggedBlock.wait_idle

    def wait_idle(self):
        if self.label == "settle before the start digest" and (
            self.part == "reaction_closed"
        ):
            raise SessionTimeout("made up: past the release deadline")
        return real(self)

    monkeypatch.setattr(writer.LoggedBlock, "wait_idle", wait_idle)
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["unsolved"], log[-8:]
    assert not _starts(log)
    stops = [e for e in log if e.get("event") == "free_rounds_stop"]
    assert [e["part"] for e in stops] == ["reaction_closed"]
    assert "SessionTimeout" in stops[0]["reason"]
    runs = [c[1] for c in long_chain.reaction_steps.calls if c[0] == "run"]
    assert [r["mode"] for r in runs] == ["build", "closed_loop"]
    blocks = [
        e
        for e in log
        if e.get("event") == "block_begin" and e.get("by") == "step:reaction"
    ]
    assert len(blocks) == len(runs)


def test_the_repair_takes_the_held_purity_pair_as_its_final_pair(
    long_chain, monkeypatch
):
    _guarded(
        long_chain,
        monkeypatch,
        {},
        {"result": {"loop": WHOLE}},
        _fell(),
        {"result": {"loop": WHOLE}},
    )
    purity = next(s[0] for s in stage_tests.CROP_SPECS if s[1] == "clmcompfracspec")
    long_chain.fake.out_of_reach = [(purity, "Reflux Ratio")]
    long_chain.argv = [*long_chain.argv, "--free-rounds", "off"]
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code in (command.EXIT["ok"], command.EXIT["unsolved"]), log[-8:]
    held = sorted(("purity", "distillate_rate"))
    starts = _starts(log)
    assert [e["column"]["pair"] for e in starts[:2]] == [
        sorted(stage.START_PAIR),
        held,
    ]
    repair = [s for s in _steps(out) if s["step"] == "column" and s["by"] == "fallback"]
    assert repair, log[-8:]
    assert sorted(repair[0]["params"]["final_pair"]) == held
    assert repair[0]["params"]["start_pair"] == list(stage.START_PAIR)


def test_an_unarmed_floor_is_logged_and_the_guarded_call_refused(
    long_chain, monkeypatch
):
    _guarded(long_chain, monkeypatch)
    reaction = long_chain.reaction_steps
    reaction.load_defaults = lambda path=None: {
        stage.LOOP_HALVINGS_ROW: {"value": "six"}
    }
    guarded = reaction.check_params
    made_up = "loop_guard: the row of the guard's halvings is not a whole number"

    def check_params(params, d0_record, reactions, **kwargs):
        problems = guarded(params, d0_record, reactions, **kwargs)
        return [*problems, made_up] if params.get("loop_guard") else problems

    reaction.check_params = check_params
    long_chain.argv = [*long_chain.argv, "--free-rounds", "off"]
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["unsolved"], log[-8:]
    floor = [e for e in log if e.get("event") == "loop_ceiling_floor"]
    assert len(floor) == 1
    assert floor[0]["armed"] is False and floor[0]["floor_doublings"] is None
    assert floor[0]["row"] == stage.LOOP_HALVINGS_ROW
    assert "whole number" in floor[0]["why"]
    runs = [c[1] for c in reaction.calls if c[0] == "run"]
    assert [r["mode"] for r in runs] == ["build"]
    refused = [s for s in _steps(out) if s["step"] == "reaction" and not s["ok"]]
    assert refused
    assert all(
        s["error"]["problems"] == [step_calls.STAGE_KEYS_REFUSED_TEXT]
        and made_up in s["error"]["stage_key_problems"]
        for s in refused
    )
    lines = [e for e in log if e.get("event") == "reaction_start_refused"]
    assert len(lines) == len(refused)
    assert {e["part"] for e in lines} == {"reaction_resize"}


def test_the_column_step_in_the_cure_keeps_one_call_of_reaction_on_the_clock(
    long_chain, monkeypatch
):
    from sketch2sim.optim.spec_loop import writer

    made: list[Any] = []

    class Kept(stage.FreeRounds):
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            super().__init__(*args, **kwargs)
            made.append(self)

    monkeypatch.setattr(stage, "FreeRounds", Kept)
    real = column_step.run
    gaps: dict[str, list[float]] = {}

    def run(*args, **kwargs):
        time_left = kwargs.get("time_left")
        if callable(time_left):
            rounds = made[-1]
            left = rounds.deadline_at - rounds.clock()
            gaps.setdefault(str(kwargs.get("part")), []).append(left - time_left())
        return real(*args, **kwargs)

    monkeypatch.setattr(column_step, "run", run)
    long_chain.argv = [*long_chain.argv, "--free-rounds", "off"]
    code, out = _run(long_chain)
    assert code == command.EXIT["ok"], stage_tests._log(long_chain.folder)[-8:]
    release_s = _release_s(long_chain)
    need = release_s + writer.READ_BACK_S + release_s
    assert {"column_start", "column_final", "reaction_closed"} <= set(gaps), gaps
    for part, seen in gaps.items():
        want = need if part == "reaction_closed" else 0.0
        assert seen and all(abs(gap - want) < 1.0 for gap in seen), (part, seen)


def test_the_cures_last_call_starts_only_where_the_clock_holds_it(
    long_chain, monkeypatch
):
    from sketch2sim.optim.spec_loop import writer

    shift = [0.0]
    made: list[Any] = []

    class Shifted(stage.FreeRounds):
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            kwargs["clock"] = lambda: time.monotonic() + shift[0]
            super().__init__(*args, **kwargs)
            made.append(self)

    monkeypatch.setattr(stage, "FreeRounds", Shifted)
    real = column_step.run

    def run(*args, **kwargs):
        record = real(*args, **kwargs)
        if kwargs.get("part") == "reaction_closed" and kwargs.get("half") == "final":
            rounds = made[-1]
            shift[0] += rounds.deadline_at - rounds.clock() - 10.0
        return record

    monkeypatch.setattr(column_step, "run", run)
    long_chain.argv = [*long_chain.argv, "--free-rounds", "off"]
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["unsolved"], log[-8:]
    release_s = _release_s(long_chain)
    need = release_s + writer.READ_BACK_S + release_s
    assert stage_tests._loop_end(long_chain)["stop_reason"] == (
        "wall deadline (less the end reserve): 10 s left, less than the HYSYS"
        f" deadlines of one call of reaction in part reaction_closed ({need:g} s)"
    )
    ramp = max(
        i
        for i, e in enumerate(log)
        if e.get("event") == "column_step" and e.get("half") == "final"
    )
    assert not [
        e
        for e in log[ramp:]
        if e.get("event") == "block_begin" and e.get("by") == "step:reaction"
    ]
    runs = [c for c in long_chain.reaction_steps.calls if c[0] == "run"]
    assert len(runs) == 3


def test_the_repairs_other_branch_calls_reaction_only_where_the_clock_holds_it(
    long_chain, monkeypatch
):
    from sketch2sim.optim.spec_loop import writer

    shift = [0.0]
    made: list[Any] = []

    class Shifted(stage.FreeRounds):
        def __init__(self, *args: Any, **kwargs: Any) -> None:
            kwargs["clock"] = lambda: time.monotonic() + shift[0]
            super().__init__(*args, **kwargs)
            made.append(self)

    monkeypatch.setattr(stage, "FreeRounds", Shifted)
    read: dict[str, dict[str, float]] = {}

    def written_back():
        read["lengths"][BED] = 1.0

    read["lengths"] = _guarded(
        long_chain,
        monkeypatch,
        {},
        {"result": {"loop": WHOLE}},
        {**_fell(move_ceiling_doublings=0.25), "then": written_back},
    )
    steps = long_chain.reaction_steps
    real = column_step.run

    def run(*args, **kwargs):
        record = real(*args, **kwargs)
        if kwargs.get("part") == "reaction_closed" and steps.closed_n >= 3:
            rounds = made[-1]
            shift[0] += rounds.deadline_at - rounds.clock() - 10.0
        return record

    monkeypatch.setattr(column_step, "run", run)
    long_chain.argv = [*long_chain.argv, "--free-rounds", "off"]
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["unsolved"], log[-8:]
    release_s = _release_s(long_chain)
    need = release_s + writer.READ_BACK_S + release_s
    reason = stage_tests._loop_end(long_chain)["stop_reason"]
    assert reason.startswith("wall deadline (less the end reserve): "), reason
    assert f"({need:g} s)" in reason
    assert [(s["step"], s["by"]) for s in _steps(out)[-2:]] == [
        ("reaction", "rule"),
        ("column", "fallback"),
    ]
    repair = max(i for i, e in enumerate(log) if e.get("event") == "column_step")
    assert not [
        e
        for e in log[repair:]
        if e.get("event") == "block_begin" and e.get("by") == "step:reaction"
    ]
    runs = [c for c in steps.calls if c[0] == "run"]
    assert len(runs) == 4


def test_a_ramp_that_stops_ends_the_cure_without_its_last_call_of_reaction(
    long_chain, monkeypatch
):
    real = column_step.run
    stopped: list[str] = []

    def run(*args, **kwargs):
        cure = kwargs.get("part") == "reaction_closed"
        if cure and kwargs.get("half") == "final" and not stopped:
            stopped.append(str(kwargs.get("by")))
            return {
                "result": {},
                "ok": False,
                "error": {
                    "class": "stop",
                    "code": "made_up_stop",
                    "problems": ["made up: the ramp stopped"],
                },
            }
        return real(*args, **kwargs)

    monkeypatch.setattr(column_step, "run", run)
    long_chain.argv = [*long_chain.argv, "--free-rounds", "off"]
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    assert stopped == ["rule"]
    steps = _steps(out)
    assert [(s["step"], s["by"], s["ok"]) for s in steps[-5:]] == [
        ("column", "rule", True),
        ("reaction", "rule", True),
        ("column", "rule", False),
        ("column", "fallback", True),
        ("reaction", "fallback", True),
    ]
    assert steps[-2]["params"]["half"] == "final"
    assert _verdicts(long_chain) == [("fixed", False), ("reset_and_run", True)]


def test_the_guard_reads_its_start_digest_once_the_solve_has_settled(
    long_chain, monkeypatch
):
    from sketch2sim.optim.spec_loop import column_step

    from . import fake_spec_flowsheet as fake_module

    _guarded(long_chain, monkeypatch, {}, {"result": {"loop": WHOLE}})
    solving = [False]
    run = column_step._run
    state = fake_module.FakeSpecFlowsheet.recycle_state

    def run_and_go_on(*args, **kwargs):
        run(*args, **kwargs)
        if kwargs.get("part") == "reaction_closed":
            solving[0] = True

    def is_solving(solver):
        was, solving[0] = solving[0], False
        return was

    monkeypatch.setattr(column_step, "_run", run_and_go_on)
    monkeypatch.setattr(fake_module.Solver, "IsSolving", property(is_solving))
    monkeypatch.setattr(
        fake_module.FakeSpecFlowsheet,
        "recycle_state",
        lambda backend, name: 0 if solving[0] else state(backend, name),
    )
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    settle = "settle before the start digest"
    order = [
        (e["event"], e.get("part"), e.get("settle_reads"))
        for e in log
        if e.get("event") == "reaction_start"
        or (e.get("event") == "block_idle" and e.get("label") == settle)
    ]
    assert order == [
        ("block_idle", None, 1),
        ("reaction_start", "reaction_resize", None),
        ("block_idle", None, 2),
        ("reaction_start", "reaction_closed", None),
        ("block_idle", None, 2),
        ("reaction_start", "reaction_closed", None),
    ]
    starts = [e for e in log if e.get("event") == "reaction_start"]
    assert [e["refused"] for e in starts] == [None, None, None]
    assert all(all(e["members"].values()) for e in starts)
    assert all(e["settle_s"] >= 0 and e["seconds"] >= 0 for e in starts)


def test_the_switch_takes_the_rules_pairs_after_a_builders_start_call(
    long_chain, monkeypatch
):
    monkeypatch.setattr(stage, "filled_top_pressure", lambda *args, **kwargs: None)
    calls: list[dict[str, Any]] = []

    def own_goals(chain):
        (feed,) = [
            e for e in stage_tests._log(chain.folder) if e.get("event") == "column_feed"
        ][-1:]
        return 2.0, 0.5 * feed["flow_kgmole_h"]

    answer = _column_answer(
        long_chain,
        calls,
        None,
        final_pair="purity+distillate_rate",
        goals=own_goals,
        condenser=40.0,
    )
    harness = stage_tests.Harness(free=[answer])
    long_chain.hooks.loop = {**long_chain.hooks.loop, "run_agent": harness}
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    (mine,) = [s for s in _steps(out) if s["by"] == "builder"]
    assert mine["params"]["final_pair"] == ["purity", "distillate_rate"]
    *_, switch, ramp = [
        s for s in _steps(out) if s["step"] == "column" and s["by"] == "rule"
    ]
    assert switch["params"]["start_pair"] == list(stage.START_PAIR)
    assert switch["params"]["final_pair"] == list(stage.FINAL_PAIR)
    assert set(switch["params"]["start_goals"]) == set(stage.START_PAIR)
    assert switch["params"]["condenser_temperature_C"] == 40.0
    assert switch["params"]["iteration_cap"] == mine["params"]["iteration_cap"]
    assert ramp["params"] == {**switch["params"], "half": "final"}


def test_after_a_fall_on_the_start_pair_the_repair_restarts_the_column_there(
    long_chain, monkeypatch
):
    read: dict[str, dict[str, float]] = {}

    def written_back():
        read["lengths"][BED] = 1.0

    read["lengths"] = _guarded(
        long_chain,
        monkeypatch,
        {},
        {**_fell(), "then": written_back},
        {"result": {"loop": WHOLE}},
        {"result": {"loop": WHOLE}},
    )
    started: list[tuple[Any, Any]] = []
    plain = stage.start_column

    def start_column(*args, **kwargs):
        started.append((kwargs.get("part"), kwargs.get("reset")))
        return plain(*args, **kwargs)

    monkeypatch.setattr(stage, "start_column", start_column)
    long_chain.argv = [*long_chain.argv, "--free-rounds", "off"]
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    assert not [e for e in log if e.get("event") == "reset"]
    steps = _steps(out)
    assert [(s["step"], s["by"]) for s in steps[-6:]] == [
        ("column", "rule"),
        ("reaction", "rule"),
        ("column", "fallback"),
        ("reaction", "fallback"),
        ("column", "fallback"),
        ("reaction", "fallback"),
    ]
    assert "half" not in steps[-4]["params"]
    assert steps[-2]["params"]["half"] == "final"
    assert [r for p, r in started if p == "reaction_closed"] == [False, True]
    settles = [
        (e["part"], e["by"])
        for e in log
        if e.get("event") == "block_begin"
        and e.get("label") == "settle before the start digest"
    ]
    assert settles == [
        ("reaction_resize", "rule"),
        ("reaction_closed", "rule"),
        ("reaction_closed", "fallback"),
        ("reaction_closed", "fallback"),
    ]
    starts = _starts(log)
    assert [e["refused"] for e in starts] == [None, None, None]
    assert starts[0]["column"] == starts[1]["column"]
    assert _verdicts(long_chain) == [("fixed", False), ("reset_and_run", True)]


def test_a_changed_case_takes_the_menus_reset_and_run_in_place_of_the_repair(
    long_chain, monkeypatch
):
    read: dict[str, dict[str, float]] = {}

    def written_back():
        read["lengths"][BED] = 1.0

    changed = {"class": "made_up", "text": "made up: written", "case_changed": True}
    read["lengths"] = _guarded(
        long_chain,
        monkeypatch,
        {},
        {**_fell(), "error": changed, "then": written_back},
        {"result": {"loop": WHOLE}},
        {"result": {"loop": WHOLE}},
    )
    _lengths_kept_with_the_case(monkeypatch, read["lengths"])
    long_chain.argv = [*long_chain.argv, "--free-rounds", "off"]
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["unsolved"], log[-8:]
    assert [e["checkpoint"] for e in log if e.get("event") == "reset"] == [
        "recycle:RCY-2"
    ]
    steps = _steps(out)
    assert [(s["step"], s["by"]) for s in steps[-4:]] == [
        ("column", "rule"),
        ("reaction", "rule"),
        ("column", "rule"),
        ("reaction", "rule"),
    ]
    assert steps[-1]["error"]["code"] == step_calls.REPEAT_OF_FALLEN_CALL
    starts = _starts(log)
    assert [e["refused"] for e in starts] == [None, step_calls.REPEAT_OF_FALLEN_CALL]
    assert starts[0]["beds"] == starts[1]["beds"] == {BED: 2.0}
    assert _verdicts(long_chain) == [
        ("fixed", False),
        ("reset_and_run", False),
        ("raise_cap_once", False),
        ("stop", False),
    ]
    assert stage_tests._loop_end(long_chain)["stop_reason"] == (
        "the fixed menu ended on part reaction_closed"
    )


def test_the_builders_form_refuses_each_key_that_the_stage_gives():
    for key in step_calls.STAGE_ONLY_KEYS:
        form, problems = stage.reaction_form({"trial_budget": 2, key: 2})
        assert form == {"trial_budget": 2}
        assert problems == [
            f"{key}: only the stage gives this key, to the calls of reaction in the"
            " parts of mode closed_loop where it applies; the builder never gives it"
        ]
        assert step_calls.stage_only_problems(form) == []
    assert step_calls.caller_keys() == step_calls.STAGE_ONLY_KEYS
    step = SimpleNamespace(CALLER_KEYS=("loop_guard", "made_up_key", "", 3))
    keys = step_calls.caller_keys(step)
    assert keys == (*step_calls.STAGE_ONLY_KEYS, "made_up_key")
    assert step_calls.caller_keys(SimpleNamespace(CALLER_KEYS="loop_guard")) == (
        step_calls.STAGE_ONLY_KEYS
    )
    form, problems = stage.reaction_form(
        {"made_up_key": 1, "beds.R-1.volume_m3": 2.5}, refused=keys
    )
    assert form == {"beds": {"R-1": {"volume_m3": 2.5}}}
    assert [p.split(":")[0] for p in problems] == ["made_up_key"]


def _loop_deadline(ops, *, parts=frozenset({"p"}), module=None):
    events: list[tuple[str, dict[str, Any]]] = []
    door = SimpleNamespace(
        release_deadline_s=120.0, read_back_s=60.0, loop_deadline_s=None
    )
    places = {uid: {"hysys_name": f"{uid} op"} for uid in ops}

    def lookup(word, name):
        assert word == "recycle"
        op = ops[name[: -len(" op")]]
        if isinstance(op, Exception):
            raise op
        return op

    loop = stage.LoopDeadline(
        door,
        lookup,
        places,
        RecycleSteps() if module is None else module,
        lambda e, r: events.append((e, r)),
        parts=parts,
    )
    return loop, door, events


def test_the_raised_deadline_counts_the_caps_of_the_recycles_that_iterate(monkeypatch):
    monkeypatch.setitem(CAP_ROWS, "RECYCLE-PASS-S", {"value": "10"})
    ops = {
        "A": SimpleNamespace(IsIgnored=False, MaximumIterationsValue=30.0),
        "B": SimpleNamespace(IsIgnored=(False,), MaximumIterationsValue=(20.0,)),
        "C": SimpleNamespace(IsIgnored=True, MaximumIterationsValue=50.0),
    }
    loop, door, events = _loop_deadline(ops)
    with loop("write", "p") as record:
        assert door.release_deadline_s == door.loop_deadline_s == 500.0
        assert door.own_release_deadline_s == 120.0
    assert (door.release_deadline_s, door.loop_deadline_s) == (120.0, None)
    assert door.own_release_deadline_s is None
    assert record["caps"] == {"A": 30.0, "B": 20.0} and record["applied"] is True
    assert (record["seconds"], record["door_s"], record["in_effect_s"]) == (
        500.0,
        120.0,
        500.0,
    )
    assert events == [(stage.LOOP_DEADLINE, record)]
    with loop("set_cap", "p", ("A op", 50)) as record:
        assert door.release_deadline_s == 700.0 and record["caps"]["A"] == 50.0
    with loop("set_cap", "p", ("C op", 50)) as record:
        assert door.release_deadline_s == 500.0 and "C" not in record["caps"]
    with pytest.raises(RuntimeError, match="the call fails"):
        with loop("column", "p"):
            raise RuntimeError("the call fails")
    assert (door.release_deadline_s, door.loop_deadline_s) == (120.0, None)
    assert door.own_release_deadline_s is None
    failing = stage.LoopDeadline(
        door,
        loop.lookup,
        loop.places,
        loop.recycle,
        lambda e, r: (_ for _ in ()).throw(OSError("the log fails")),
        parts=loop.parts,
    )
    with pytest.raises(OSError, match="the log fails"):
        with failing("write", "p"):
            pass
    assert (door.release_deadline_s, door.loop_deadline_s) == (120.0, None)
    assert door.own_release_deadline_s is None
    monkeypatch.setitem(CAP_ROWS, "RECYCLE-PASS-S", {"value": "1"})
    with loop("write", "p") as record:
        assert door.release_deadline_s == door.loop_deadline_s == 120.0


def test_no_raise_where_no_recycle_iterates_or_outside_its_parts():
    op = SimpleNamespace(IsIgnored=True, MaximumIterationsValue=30.0)
    loop, door, events = _loop_deadline({"A": op})
    with loop("write", "p") as record:
        assert record is None and door.release_deadline_s == 120.0
    op.IsIgnored = False
    with loop("write", "q") as record:
        assert record is None and door.release_deadline_s == 120.0
    loop, door, events_2 = _loop_deadline({"A": op}, module=SimpleNamespace())
    with loop("write", "p") as record:
        assert record is None and door.loop_deadline_s is None
    assert events == events_2 == []
    gone = RuntimeError("no Recycle read here")
    loop, door, events = _loop_deadline({"A": gone}, parts=frozenset())
    with loop("write", "p") as record:
        assert record is None
    assert events == []


def test_a_recycle_that_reads_no_cap_is_named_and_left_out(monkeypatch):
    monkeypatch.setitem(CAP_ROWS, "RECYCLE-PASS-S", {"value": "10"})
    ops = {
        "A": SimpleNamespace(IsIgnored=False, MaximumIterationsValue=30.0),
        "B": RuntimeError("the read fails"),
        "C": SimpleNamespace(IsIgnored=False, MaximumIterationsValue=-32767.0),
    }
    loop, door, events = _loop_deadline(ops)
    with loop("write", "p") as record:
        assert door.release_deadline_s == 300.0
    assert record["caps"] == {"A": 30.0} and set(record["unread"]) == {"B", "C"}
    assert "the read fails" in record["unread"]["B"]
    with loop("set_cap", "p", ("C op", 40)) as record:
        assert door.release_deadline_s == 700.0
    assert record["caps"] == {"A": 30.0, "C": 40.0} and set(record["unread"]) == {"B"}
    with loop("set_cap", "p", ("B op", 40)) as record:
        assert door.release_deadline_s == 300.0 and "B" not in record["caps"]
    ops["A"] = RuntimeError("this one too")
    loop, door, events = _loop_deadline(ops)
    with loop("write", "p") as record:
        assert record is None and door.release_deadline_s == 120.0
    ((event, logged),) = events
    assert event == stage.LOOP_DEADLINE and logged["applied"] is False
    assert logged["caps"] == {} and set(logged["unread"]) == {"A", "B", "C"}


def test_a_recycle_whose_cap_read_raises_iterates(monkeypatch):
    monkeypatch.setitem(CAP_ROWS, "RECYCLE-PASS-S", {"value": "10"})

    class CapRaises:
        IsIgnored = False

        @property
        def MaximumIterationsValue(self):
            raise RuntimeError("the cap read fails")

    ops = {
        "A": SimpleNamespace(IsIgnored=False, MaximumIterationsValue=30.0),
        "D": CapRaises(),
    }
    loop, door, events = _loop_deadline(ops)
    with loop("write", "p") as record:
        assert door.release_deadline_s == 300.0
    assert record["caps"] == {"A": 30.0} and set(record["unread"]) == {"D"}
    assert record["unread"]["D"].startswith(stage.CAP_UNREAD)
    assert "the cap read fails" in record["unread"]["D"]
    with loop("set_cap", "p", ("D op", 40)) as record:
        assert door.release_deadline_s == 700.0
    assert record["caps"] == {"A": 30.0, "D": 40.0} and "unread" not in record


def test_the_close_counts_its_whole_wait():
    steps = RecycleSteps()
    record = {"columns": {"T-1": {"hysys_name": "T-1 Column"}}}

    def wait(cap, module=steps, rec=record):
        return stage.close_wait_s(module, rec, cap, door_s=120.0, read_back_s=60.0)

    assert wait(None) == 4 * 120.0 + 60.0
    assert wait(200) == 4 * 200.0 + 60.0
    assert wait(200, rec={}) == 2 * 200.0 + 60.0
    assert wait(None, module=SimpleNamespace()) is None

    class Refusing(RecycleSteps):
        def recycle_release_deadline(self, cap=None, **kwargs):
            raise ValueError("a row is no number")

    assert wait(None, module=Refusing()) is None


def test_the_raise_has_an_event_of_its_own():
    assert stage.LOOP_DEADLINE == "release_deadline_raised" != "loop_deadline"


def test_the_column_steps_clock_counts_the_doors_own_deadline():
    run_s = column_step.RUN_S
    raised = SimpleNamespace(
        release_deadline_s=600.0,
        read_back_s=60.0,
        loop_deadline_s=600.0,
        own_release_deadline_s=120.0,
    )
    assert column_step.clock_write_run_s(raised) == 120.0 + 60.0 + run_s
    for own in (None, float("nan"), True):
        door = SimpleNamespace(
            release_deadline_s=600.0, read_back_s=60.0, own_release_deadline_s=own
        )
        assert column_step.clock_write_run_s(door) == 600.0 + 60.0 + run_s
    plain = SimpleNamespace(release_deadline_s=120.0, read_back_s=60.0)
    assert column_step.clock_write_run_s(plain) == 120.0 + 60.0 + run_s


def test_the_column_steps_own_deadlines_stand_as_long_as_the_raised_one():
    for raised, own in (
        (None, 120.0),
        (60.0, 120.0),
        (600.0, 600.0),
        (float("inf"), 120.0),
        (float("nan"), 120.0),
    ):
        door = SimpleNamespace(loop_deadline_s=raised)
        assert column_step.own_deadline_s(120.0, door) == own
    assert column_step.own_deadline_s(120.0, SimpleNamespace()) == 120.0


def test_every_call_while_a_recycle_iterates_stands_under_the_raised_deadline(
    long_chain, monkeypatch
):
    monkeypatch.setitem(CAP_ROWS, "RECYCLE-PASS-S", {"value": "10"})
    steps = long_chain.reaction_steps
    plain = steps.run
    seen: list[tuple[Any, ...]] = []
    doors: list[Any] = []

    def run(block, *args, **kwargs):
        door = block.door
        doors.append(door)
        seen.append(
            (
                kwargs.get("mode"),
                door.release_deadline_s,
                door.loop_deadline_s,
                door.time_left(),
            )
        )
        return plain(block, *args, **kwargs)

    steps.run = run
    own: list[tuple[float, float]] = []
    real = column_step.own_deadline_s

    def spy(fixed, door):
        value = real(fixed, door)
        own.append((fixed, value))
        return value

    monkeypatch.setattr(column_step, "own_deadline_s", spy)
    code, out = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    raised = [
        (e["what"], e["part"], e["caps"], e["in_effect_s"])
        for e in log
        if e.get("event") == stage.LOOP_DEADLINE
    ]
    one, both = {"RCY-1": 30.0}, {"RCY-1": 30.0, "RCY-2": 30.0}
    assert raised == [
        ("reaction", "reaction_resize", one, 300.0),
        ("column", "column_final", one, 300.0),
        ("column", "reaction_closed", both, 600.0),
        ("reaction", "reaction_closed", both, 600.0),
        ("column", "reaction_closed", both, 600.0),
        ("reaction", "reaction_closed", both, 600.0),
    ]
    release_s = doors[0].release_deadline_s
    assert [s[:3] for s in seen] == [
        ("build", release_s, None),
        ("closed_loop", 300.0, 300.0),
        ("closed_loop", 600.0, 600.0),
        ("closed_loop", 600.0, 600.0),
    ]
    assert all(0.0 < s[3] < 150 * 60.0 - stage.END_RESERVE_S for s in seen)
    assert {value for _, value in own} == {column_step.RUN_S, 300.0, 600.0}
    assert (doors[0].release_deadline_s, doors[0].loop_deadline_s) == (release_s, None)


@pytest.mark.parametrize("menu", [False, True])
def test_no_close_starts_inside_a_session_deadline(long_chain, monkeypatch, menu):
    if menu:
        long_chain.fake.recycle_needs["RCY-1"] = 100
        long_chain.argv = [*long_chain.argv, "--free-rounds", "off"]
    from sketch2sim.optim.hysys import session as hysys_session

    opened: list[float] = []
    real = hysys_session.HysysSession.deadline

    @contextlib.contextmanager
    def tracked(self, seconds):
        opened.append(seconds)
        try:
            with real(self, seconds):
                yield
        finally:
            opened.pop()

    monkeypatch.setattr(hysys_session.HysysSession, "deadline", tracked)
    steps = long_chain.recycle_steps
    plain = steps.close
    at_close: list[list[float]] = []

    def close(block, *args, **kwargs):
        at_close.append(list(opened))
        return plain(block, *args, **kwargs)

    steps.close = close
    code, out = _run(long_chain)
    assert code == command.EXIT["ok"], stage_tests._log(long_chain.folder)[-8:]
    assert at_close == [[]] * (4 if menu else 2)
    if menu:
        caps = [
            s["params"].get("max_iterations")
            for s in _steps(out)
            if s["step"] == "recycle" and s["params"].get("recycle") == "RCY-1"
        ]
        assert caps == [None, None, 200]


def test_a_close_whose_whole_wait_outlasts_the_time_left_is_refused(
    long_chain, monkeypatch
):
    from sketch2sim.optim.spec_loop import writer

    monkeypatch.setattr(writer.Door, "time_left", lambda self: 100.0)
    code, out = _run(long_chain)
    assert code == command.EXIT["unsolved"], stage_tests._log(long_chain.folder)[-8:]
    closes = [
        s
        for s in _steps(out)
        if s["step"] == "recycle" and (s.get("result") or {}).get("mode") == "close"
    ]
    assert closes and {s["result"]["params"]["recycle"] for s in closes} == {"RCY-1"}
    for record in closes:
        error = record["error"]
        assert error["code"] == step_calls.CLOSE_PAST_DEADLINE
        assert "100 s left" in error["problems"][0]
    assert [c for c in long_chain.recycle_steps.calls if c[0] == "close"] == []
    log = stage_tests._log(long_chain.folder)
    assert [
        e
        for e in log
        if e.get("event") == "block_begin"
        and e.get("label") == "recycle"
        and e.get("part") == "round0"
    ]
    assert not [
        e
        for e in log
        if e.get("event") == "block_begin"
        and str(e.get("part") or "").startswith("recycle:")
    ]


def _start_digest_reads(
    monkeypatch, *, fail: type[Exception] | None = None
) -> list[list[float]]:
    from sketch2sim.optim.hysys import session as hysys_session

    opened: list[float] = []
    real = hysys_session.HysysSession.deadline

    @contextlib.contextmanager
    def tracked(self, seconds):
        opened.append(seconds)
        try:
            with real(self, seconds):
                yield
        finally:
            opened.pop()

    monkeypatch.setattr(hysys_session.HysysSession, "deadline", tracked)
    plain = column_step.column_state
    seen: list[list[float]] = []

    def column_state(*args, **kwargs):
        frame = inspect.currentframe()
        caller = frame.f_back if frame is not None else None
        above = caller.f_back if caller is not None else None
        names = [f.f_code.co_name if f is not None else None for f in (caller, above)]
        del frame, caller, above
        if names == ["loop_state", "start_digest"]:
            seen.append(list(opened))
            if fail is not None and len(seen) == 1:
                raise fail("made up: no answer within the read-back deadline")
        return plain(*args, **kwargs)

    monkeypatch.setattr(column_step, "column_state", column_state)
    return seen


def test_the_start_digests_reads_stand_under_the_read_back_deadline(
    long_chain, monkeypatch
):
    from sketch2sim.optim.spec_loop import writer

    seen = _start_digest_reads(monkeypatch)
    code, _ = _run(long_chain)
    log = stage_tests._log(long_chain.folder)
    assert code == command.EXIT["ok"], log[-8:]
    starts = [e for e in log if e.get("event") == "reaction_start"]
    assert len(seen) == len(starts) == 3
    assert all(o[-1:] == [writer.READ_BACK_S] for o in seen)


@pytest.mark.parametrize("gone", ["SessionTimeout", "SessionError"])
def test_a_session_error_in_the_start_digest_is_logged_and_raised(
    long_chain, monkeypatch, gone
):
    from sketch2sim.optim import hysys

    seen = _start_digest_reads(monkeypatch, fail=getattr(hysys, gone))
    code = command.main([*long_chain.argv, "--stage", "loop"], hooks=long_chain.hooks)
    results = list((long_chain.folder / "loop").glob("*/loop_result.json"))
    log = stage_tests._log(long_chain.folder)
    made_up = f"{gone}: made up: no answer within the read-back deadline"
    (start,) = [e for e in log if e.get("event") == "reaction_start"]
    assert start["part"] == "reaction_resize" and start["refused"] is None
    assert start["error"] == made_up and len(seen) == 1
    modes = [c[1]["mode"] for c in long_chain.reaction_steps.calls if c[0] == "run"]
    assert "closed_loop" not in modes
    ended = [e for e in log if e.get("event") == "loop_session_error"]
    if gone == "SessionTimeout":
        assert code == command.EXIT["unsolved"], log[-8:]
        (stop,) = [e for e in log if e.get("event") == "free_rounds_stop"]
        assert stop["reason"] == f"a deadline: {made_up}"
        assert stop["part"] == "reaction_resize" and not ended
        (path,) = results
        result = json.loads(path.read_text(encoding="utf-8"))
        assert result["solved"] is False
    else:
        assert code == command.EXIT["session"], log[-8:]
        assert [e["class"] for e in ended] == ["SessionError"]
        assert results == []
