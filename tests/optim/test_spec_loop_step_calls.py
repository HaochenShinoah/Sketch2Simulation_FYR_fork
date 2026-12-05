"""H4: the calls of R-S1's steps in the long order (``spec_loop/step_calls.py``).

Stand-in modules with the signatures of R-S1's ``reaction_step`` and ``recycle_step``
record each call. The tests against R-S1's real modules skip on a tree that lacks them
(B-S1's branch); on an integrated tree they run. The flowsheet of the D0 record below is
invented (a mixer, a reactor, a flash, a tee, a column, two Recycles); it holds no name
or number of a case. No test starts HYSYS.
"""

from __future__ import annotations

import ast
import copy
import importlib
import inspect
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any

import pytest

from sketch2sim.optim.hysys.com_facts import load_registry
from sketch2sim.optim.spec_loop import step_calls as sc

from .fake_hysys import no_real_hysys  # noqa: F401 - the autouse guard


def _real(name: str) -> Any:
    try:
        return importlib.import_module(f"sketch2sim.optim.{name}")
    except ImportError:
        return None


REAL_REACTION = _real("reaction_step")
REAL_RECYCLE = _real("recycle_step")
STEPS_ON_TREE = REAL_REACTION is not None and REAL_RECYCLE is not None
needs_steps = pytest.mark.skipif(
    not STEPS_ON_TREE,
    reason="R-S1's reaction_step and recycle_step are not on this tree",
)

# -- an invented D0 record ---------------------------------------------------------------
D0 = {
    "component_order": ["A", "B", "C"],
    "completion": {
        "substitute_units": [
            {
                "unit_id": "RX",
                "objects": [
                    {
                        "hysys_name": "RX-1",
                        "type": "pfreactorop",
                        "feeds": ["m1"],
                        "products": ["r1"],
                    }
                ],
            }
        ],
        "tears": [
            {"stream_id": "t1", "recycle_unit": "RCY-1"},
            {"stream_id": "t2", "recycle_unit": "RCY-2"},
        ],
    },
    "handle_table": {
        "units": {
            "RCY-1": {
                "type": "recycle",
                "hysys_name": "RCY-1",
                "estimate": {"hysys_name": "est1"},
                "inlet": "in1",
                "tear_stream": "t1",
            },
            "RCY-2": {
                "type": "recycle",
                "hysys_name": "RCY-2",
                "estimate": {"hysys_name": "est2"},
                "inlet": "in2",
                "tear_stream": "t2",
            },
        }
    },
    "structure_operations": {
        "MIX": {
            "type": "mixerop",
            "feeds": ["feed", "est1", "est2"],
            "products": ["m1"],
        },
        "RX-1": {"type": "pfreactorop", "feeds": ["m1"], "products": ["r1"]},
        "SEP": {"type": "flashtank", "feeds": ["r1"], "products": ["vap", "liq"]},
        "TEE": {"type": "teeop", "feeds": ["vap"], "products": ["in1", "purge"]},
        "COL": {"type": "distillation", "feeds": ["liq"], "products": ["top", "in2"]},
    },
    "columns": {"COL": {"hysys_name": "COL"}},
}
REACTIONS: tuple = ()
LIMITS = ("a limit",)


def _bed(name: str, **over: Any) -> dict[str, Any]:
    bed = {
        "name": name,
        "inlet": "in",
        "outlet": "out",
        "solved": True,
        "met": True,
        "volume_m3": 2.0,
        "diameter_m": 1.0,
        "tubes": 1,
        "void_fraction": 1.0,
        "outlet_temperature_C": 300.0,
        "conversion": 0.5,
        "trials": [{"length_m": 2.5}],
    }
    bed.update(over)
    return bed


def _reaction_record(beds=None, *, met=True, sizings_met=None, error=None):
    if error is not None:
        return {
            "step": "reaction",
            "params": {},
            "result": None,
            "ok": False,
            "seconds": 0.1,
            "error": error,
        }
    result: dict[str, Any] = {
        "beds": [_bed("RX-1")] if beds is None else beds,
        "met": met,
    }
    if sizings_met is not None:
        result["sizings_met"] = sizings_met
    return {
        "step": "reaction",
        "params": {},
        "result": result,
        "ok": bool(met),
        "seconds": 0.1,
        "error": None,
    }


def _close_record(
    recycle="RCY-2", state="converged", others=None, columns=None, error=None
):
    if error is not None:
        return {
            "step": "recycle",
            "mode": "close",
            "params": {"recycle": recycle},
            "result": None,
            "ok": False,
            "seconds": 0.1,
            "error": error,
        }
    return {
        "step": "recycle",
        "mode": "close",
        "params": {"recycle": recycle},
        "result": {
            "recycle": recycle,
            "state": state,
            "others": {"RCY-1": "converged"} if others is None else others,
            "columns_converged": {"COL": True} if columns is None else columns,
        },
        "ok": True,
        "seconds": 0.1,
        "error": None,
    }


# -- stand-ins of R-S1's modules, with their signatures ------------------------------------
class StandinReaction:
    STEP = "reaction"

    def __init__(self, record=None, problems=()):
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.record = _reaction_record() if record is None else record
        self.problems = list(problems)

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
        self.calls.append(
            ("check_params", {"params": params, "mode": mode, "max_passes": max_passes})
        )
        return list(self.problems)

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
            (
                "run",
                {
                    "block": block,
                    "d0_record": d0_record,
                    "reactions": reactions,
                    "params": params,
                    "limits": limits,
                    "mode": mode,
                    "max_passes": max_passes,
                },
            )
        )
        return copy.deepcopy(self.record)


class StandinRecycle:
    STEP = "recycle"
    COLD_SEED = "a sentinel for the cold seed"

    def __init__(self, record=None, problems=(), plan=None):
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.record = _close_record() if record is None else record
        self.problems = list(problems)
        self.plan = plan or {"without_column": ["RCY-1"], "through_column": ["RCY-2"]}

    def recycles(self, d0_record):
        return {
            uid: {"hysys_name": u["hysys_name"]}
            for uid, u in d0_record["handle_table"]["units"].items()
            if u.get("type") == "recycle"
        }

    def check_params(self, mode, params, d0_record, *, defaults=None):
        self.calls.append(("check_params", {"mode": mode, "params": params}))
        return list(self.problems)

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
            (
                "seed",
                {"block": block, "params": params, "held_by_caller": held_by_caller},
            )
        )
        return {"step": "recycle", "mode": "seed", "params": params, "ok": True}

    def close(self, block, d0_record, params, *, defaults=None, clock=time.monotonic):
        self.calls.append(("close", {"block": block, "params": params}))
        return copy.deepcopy(self.record)

    def closing_order(self, d0_record, order=None):
        self.calls.append(("closing_order", {"order": order}))
        return {
            "order": list(order or []),
            "without_column": list(self.plan["without_column"]),
            "through_column": list(self.plan["through_column"]),
            "loops": {},
        }

    def loop_through_column(self, d0_record, recycle, *, closed=()):
        self.calls.append(
            ("loop_through_column", {"recycle": recycle, "closed": closed})
        )
        return recycle in self.plan["through_column"]


class Block:
    """A stand-in of the door's block: it records its calls, holds and releases."""

    def __init__(self, case=None, hold_no=0):
        self.case = case
        self.hold_no = hold_no
        self.events: list[str] = []
        self.calls: list[tuple[str, str, str, str]] = []

    def hold(self):
        self.events.append("hold")
        self.hold_no = 1
        return 1

    def release(self):
        self.events.append("release")
        self.hold_no = 0
        return {"seconds": 0.0}

    def wait_idle(self):
        self.events.append("wait_idle")
        return {"seconds": 0.0}

    def call(self, label, fn, record):
        """As the door resolves a call: the record's kind, member and access, else the
        label read as a registry id (``<kind>.<member>.<access>[.<n>]``)."""
        out = dict(record)
        if not all(out.get(k) for k in ("object_kind", "member", "access")):
            parts = label.split(".")
            if parts[-1].isdigit():
                parts = parts[:-1]
            out.setdefault("object_kind", parts[0])
            out.setdefault("member", ".".join(parts[1:-1]))
            out.setdefault("access", parts[-1])
        self.calls.append((label, out["object_kind"], out["member"], out["access"]))
        return fn()


class Opener:
    """The stage's ``open_block``: one stand-in block per call, by step name."""

    def __init__(self):
        self.names: list[str] = []
        self.blocks: list[Block] = []

    def __call__(self, name):
        @contextmanager
        def opened():
            block = Block()
            self.names.append(name)
            self.blocks.append(block)
            yield block

        return opened()


def _steps(part, *, reaction=None, recycle=None, closed=None, opener=None):
    opener = opener or Opener()
    reaction = reaction or StandinReaction()
    recycle = recycle or StandinRecycle()
    kwargs = {} if closed is None else {"closed": closed}
    steps = sc.make_steps(
        opener,
        D0,
        REACTIONS,
        LIMITS,
        reaction=reaction,
        recycle=recycle,
        part=part,
        **kwargs,
    )
    return steps, opener, reaction, recycle


# -- the module ----------------------------------------------------------------------------
def test_the_module_imports_no_step_module():
    tree = ast.parse(Path(sc.__file__).read_text(encoding="utf-8"))
    names = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names += [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            names += [node.module or ""] + [a.name for a in node.names]
    assert not [n for n in names if "reaction_step" in n or "recycle_step" in n]


# -- round 0's seed ------------------------------------------------------------------------
def test_the_seed_runs_under_the_callers_hold_and_holds_nothing():
    recycle = StandinRecycle()
    block = Block(hold_no=3)
    estimate = {"T_C": 40.0, "P_kPa": 300.0}
    record = sc.seed_round0(
        block, D0, {"RCY-1": estimate, "RCY-2": "cold_seed"}, recycle=recycle
    )
    [(name, call)] = recycle.calls
    assert name == "seed" and call["block"] is block
    assert call["held_by_caller"] is True
    assert call["params"] == {
        "estimates": {"RCY-1": estimate, "RCY-2": recycle.COLD_SEED}
    }
    assert block.events == [] and block.hold_no == 3
    assert record == {
        "step": "recycle",
        "mode": "seed",
        "params": call["params"],
        "ok": True,
    }


def test_a_recycle_without_an_entry_is_left_to_hysys():
    recycle = StandinRecycle()
    sc.seed_round0(Block(hold_no=1), D0, {"RCY-2": "cold_seed"}, recycle=recycle)
    assert recycle.calls[0][1]["params"] == {"estimates": {"RCY-2": recycle.COLD_SEED}}
    sc.seed_round0(Block(hold_no=1), D0, None, recycle=recycle)
    assert recycle.calls[1][1]["params"] == {"estimates": {}}


def test_the_seed_refuses_a_block_that_holds_no_solver():
    recycle = StandinRecycle()
    with pytest.raises(sc.StepCallError, match="hold"):
        sc.seed_round0(Block(hold_no=0), D0, {}, recycle=recycle)
    with pytest.raises(sc.StepCallError):
        sc.seed_round0(Block(hold_no=1), D0, ["RCY-1"], recycle=recycle)
    assert recycle.calls == []


# -- the closing order of parts 5 and 8 -----------------------------------------------------
def test_the_closing_order_defaults_to_the_d0_records_tears():
    recycle = StandinRecycle()
    assert sc.closing_order(D0, None, recycle=recycle) == (["RCY-1"], ["RCY-2"])
    assert sc.closing_order(D0, [], recycle=recycle) == (["RCY-1"], ["RCY-2"])
    assert [c[1]["order"] for c in recycle.calls] == [None, None]


def test_the_closing_order_follows_the_basis_blocks_tears():
    recycle = StandinRecycle()
    tears = [
        {"stream_id": "t2", "recycle_unit": "RCY-2"},
        {"stream_id": "t1", "recycle_unit": "RCY-1"},
    ]
    without, through = sc.closing_order(D0, tears, recycle=recycle)
    assert (without, through) == (["RCY-1"], ["RCY-2"])
    assert isinstance(without, list) and isinstance(through, list)
    sc.closing_order(D0, ["RCY-1", "RCY-2"], recycle=recycle)
    assert [c[1]["order"] for c in recycle.calls] == [
        ["RCY-2", "RCY-1"],
        ["RCY-1", "RCY-2"],
    ]


def test_the_closing_order_refuses_bad_tears():
    recycle = StandinRecycle()
    for bad in ([{"stream_id": "t1"}], [7], "RCY-1", [{"recycle_unit": ""}]):
        with pytest.raises(sc.StepCallError):
            sc.closing_order(D0, bad, recycle=recycle)
    with pytest.raises(sc.StepCallError, match="RCY-2"):
        sc.closing_order(D0, [{"recycle_unit": "RCY-1"}], recycle=recycle)
    assert recycle.calls == []


# -- the reaction parts --------------------------------------------------------------------
@pytest.mark.parametrize(
    ("part", "mode", "max_passes"),
    [
        ("reaction", "build", None),
        ("reaction_resize", "closed_loop", 1),
        ("reaction_closed", "closed_loop", None),
    ],
)
def test_each_reaction_part_calls_its_mode(part, mode, max_passes):
    record = _reaction_record(sizings_met=True)
    steps, opener, reaction, recycle = _steps(part, reaction=StandinReaction(record))
    assert set(steps) == {"reaction"}
    params = {"trial_budget": 3}
    out, ok = steps["reaction"](params)
    assert out == record and ok is True
    assert opener.names == ["reaction"]
    [check, run] = reaction.calls
    assert check == (
        "check_params",
        {"params": params, "mode": mode, "max_passes": max_passes},
    )
    assert run[0] == "run" and run[1]["block"] is opener.blocks[0]
    assert run[1]["d0_record"] is D0 and run[1]["reactions"] is REACTIONS
    assert run[1]["params"] == params and tuple(run[1]["limits"]) == LIMITS
    assert (run[1]["mode"], run[1]["max_passes"]) == (mode, max_passes)
    assert recycle.calls == []


def test_refused_parameters_open_no_block():
    reaction = StandinReaction(problems=["trial_budget: a whole number"])
    steps, opener, _, _ = _steps("reaction_resize", reaction=reaction)
    out, ok = steps["reaction"]({"trial_budget": 0})
    assert ok is False and opener.names == []
    assert [c[0] for c in reaction.calls] == ["check_params"]
    assert out["step"] == "reaction" and out["result"] is None and out["ok"] is False
    assert out["error"]["class"] == "refused"
    assert out["error"]["problems"] == ["trial_budget: a whole number"]
    assert out["error"]["fatal"] is False and out["error"]["case_changed"] is False
    assert (out["error"]["mode"], out["error"]["max_passes"]) == ("closed_loop", 1)


def test_the_build_part_passes_when_every_bed_is_solved_and_met():
    two = [_bed("RX-1"), _bed("RX-2")]
    assert sc.step_ok("reaction", _reaction_record(two))[0] is True
    unsolved = [_bed("RX-1"), _bed("RX-2", solved=False)]
    assert sc.step_ok("reaction", _reaction_record(unsolved))[0] is False
    assert sc.step_ok("reaction", _reaction_record(two, met=False))[0] is False
    assert sc.step_ok("reaction", _reaction_record([]))[0] is False
    stop = {"class": "stop", "problems": ["a question"]}
    ok, detail = sc.step_ok("reaction", _reaction_record(error=stop))
    assert ok is False and detail["error"] == "stop"


def test_the_one_pass_part_reads_each_beds_own_sizing():
    beds = [_bed("RX-1", met=False), _bed("RX-2")]
    record = _reaction_record(beds, met=False, sizings_met=True)
    ok, detail = sc.step_ok("reaction_resize", record)
    assert ok is True and detail["sizings_met"] is True
    record = _reaction_record(beds, met=True, sizings_met=False)
    assert sc.step_ok("reaction_resize", record)[0] is False
    unsolved = [_bed("RX-1", solved=False), _bed("RX-2")]
    record = _reaction_record(unsolved, met=False, sizings_met=True)
    assert sc.step_ok("reaction_resize", record)[0] is False


def test_the_closed_loop_part_reads_the_end_snapshot():
    assert sc.step_ok("reaction_closed", _reaction_record(met=True))[0] is True
    record = _reaction_record(met=False, sizings_met=True)
    assert sc.step_ok("reaction_closed", record)[0] is False


def test_the_closed_loop_part_needs_a_bed_and_no_bed_unsolved():
    """Amendment 85, 85.3, (r5): part ``reaction_closed`` passes only with at least one
    bed (it stands in the order only where D0's record names a reactor's bed) and none
    unsolved, besides ``met``."""
    assert sc.step_ok("reaction_closed", _reaction_record([]))[0] is False
    beds = [_bed("RX-1"), _bed("RX-2", solved=False)]
    ok, detail = sc.step_ok("reaction_closed", _reaction_record(beds))
    assert ok is False and detail["unsolved"] == ["RX-2"]
    two = [_bed("RX-1"), _bed("RX-2")]
    assert sc.step_ok("reaction_closed", _reaction_record(two))[0] is True


def test_a_bed_met_short_of_its_band_is_named_in_the_parts_test():
    """Amendment 85, 85.3, (r4): the detail of each reaction part's test names every
    bed met by a rule other than "in its band" (R-S1's ``short_of_band``), with its
    search's end, its reason, its conversion and whether R-S1's last pass names it off
    its band; at ``reaction_resize`` also each bed that the last pass leaves off its
    band (``passes[-1]["off"]``), met or not, whatever its sizing's search read (the
    review of (r1) to (r5), must-fix 1). A bed in its band, or with neither, is not
    named."""
    short = "a made-up reason: met short of its band"
    beds = [
        _bed("RX-1", search_end="in_band"),
        _bed("RX-2", short_of_band=short, search_end="trial_budget", conversion=0.4),
    ]
    named = {
        "bed": "RX-2",
        "met": True,
        "search_end": "trial_budget",
        "reason": short,
        "conversion": 0.4,
        "outlet_temperature_C": 300.0,
        "sizing_met": None,
        "off_after_pass": False,
        "outside_band": None,  # the result gives no band (the review, should-fix 1)
        "band": None,
    }
    for part in ("reaction", "reaction_closed"):
        ok, detail = sc.step_ok(part, _reaction_record(beds))
        assert ok is True and detail["beds_off_band"] == [named]
    # RX-1's search ended in its band, but the last pass leaves it off its band; RX-2's
    # search ended out of its band, and the pass names it not; RX-3 is met short
    beds = [
        _bed("RX-1", met=False, search_end="in_band"),
        _bed("RX-2", met=False, search_end="no_limit"),
        _bed("RX-3", short_of_band=short, search_end="trial_budget", conversion=0.4),
    ]
    record = _reaction_record(beds, met=False, sizings_met=True)
    record["result"]["passes"] = [{"pass": 1, "off": ["RX-1"]}]
    ok, detail = sc.step_ok("reaction_resize", record)
    assert ok is True
    assert detail["beds_off_band"] == [
        {
            "bed": "RX-1",
            "met": False,
            "search_end": "in_band",
            "reason": None,
            "conversion": 0.5,
            "outlet_temperature_C": 300.0,
            "sizing_met": None,
            "off_after_pass": True,
            "outside_band": None,
            "band": None,
        },
        {**named, "bed": "RX-3"},
    ]
    # in another part, only the bed met short of its band
    ok, detail = sc.step_ok("reaction", _reaction_record(beds, met=False))
    assert ok is False and [b["bed"] for b in detail["beds_off_band"]] == ["RX-3"]
    assert sc.step_ok("reaction", _reaction_record())[1]["beds_off_band"] == []
    # passes that name no bed, or that are not R-S1's list, name none off after a pass
    for passes in ([], [{"pass": 1, "off": []}], "RX-1", [{"pass": 1, "off": "RX-1"}]):
        record["result"]["passes"] = passes
        shown = sc.step_ok("reaction_resize", record)[1]["beds_off_band"]
        assert [b["bed"] for b in shown] == ["RX-3"]


TARGET = {
    "id": "a made-up limit",
    "quantity": "temperature",
    "unit_label": "R-1",
    "bound": "max",
    "value": 400.0,
    "unit": "C",
}
"""A made-up temperature limit as R-S1's result gives it (``target``)."""


def _band(beds, target=TARGET, band_k=4.0):
    """The beds that part ``reaction_closed``'s test names off their band, as (bed,
    reason, outside_band), on a result that gives ``target`` and ``band_K``."""
    record = _reaction_record(beds, met=False)
    if target is not None:
        record["result"]["target"] = target
    if band_k is not None:
        record["result"]["band_K"] = band_k
    shown = sc.step_ok("reaction_closed", record)[1]["beds_off_band"]
    return [(b["bed"], b["reason"], b["outside_band"]) for b in shown]


def test_a_met_bed_whose_exit_lies_outside_the_results_band_is_named():
    """Amendment 99, 99.3, item 2: a met bed whose sizing named no reason (made up: the
    end snapshot of mode ``closed_loop`` meets it as used up) is named where its exit
    lies outside the band that R-S1's result gives (``target``, ``band_K``), as R-S1's
    own test reads it: past the limit, more than ``band_K`` inside it, or not read. A
    bed in the band is not named, nor one that is not met; a bed met short of its band
    with a reason is named as before, with ``outside_band`` read too. Every number made
    up."""
    beds = [
        _bed("RX-1", outlet_temperature_C=397.0),  # in the band
        _bed("RX-2", outlet_temperature_C=390.0),  # more than band_K inside the limit
        _bed("RX-3", outlet_temperature_C=401.0),  # past the limit
        _bed("RX-4", outlet_temperature_C=None),  # not read
        _bed("RX-5", met=False, outlet_temperature_C=390.0),  # not met: not named here
        _bed("RX-6", short_of_band="made up", outlet_temperature_C=390.0),
        _bed("RX-7", short_of_band="made up", outlet_temperature_C=398.0),
    ]
    assert _band(beds) == [
        ("RX-2", None, True),
        ("RX-3", None, True),
        ("RX-4", None, True),
        ("RX-6", "made up", True),
        ("RX-7", "made up", False),
    ]
    # the band's edges: at the limit and at band_K inside it, the exit is in the band
    edges = [
        _bed("RX-1", outlet_temperature_C=400.0),
        _bed("RX-2", outlet_temperature_C=396.0),
    ]
    assert _band(edges) == []
    # a minimum: the band lies above the limit
    low = {**TARGET, "bound": "min", "value": 300.0}
    beds = [
        _bed("RX-1", outlet_temperature_C=303.0),
        _bed("RX-2", outlet_temperature_C=299.0),
        _bed("RX-3", outlet_temperature_C=310.0),
    ]
    assert _band(beds, low) == [("RX-2", None, True), ("RX-3", None, True)]
    edges = [
        _bed("RX-1", outlet_temperature_C=300.0),
        _bed("RX-2", outlet_temperature_C=304.0),
    ]
    assert _band(edges, low) == []


def test_no_bed_is_named_outside_a_band_that_the_result_does_not_give():
    """99.3, item 2: where R-S1's result gives no band (no limit; no ``band_K``, as in
    mode ``build``; or a limit with no number), no bed is named for its exit alone."""
    beds = [_bed("RX-1", outlet_temperature_C=390.0)]
    assert _band(beds, target=None) == []
    assert _band(beds, band_k=None) == []
    for value in (None, "400", True, float("nan")):
        assert _band(beds, {**TARGET, "value": value}) == []
    for band_k in ("4", True, float("inf")):
        assert _band(beds, band_k=band_k) == []
    # a bed met short of its band is named as before, its band not read: None, never
    # False, which would read as inside it (the review, should-fix 1)
    short = [_bed("RX-1", short_of_band="made up", outlet_temperature_C=390.0)]
    assert _band(short, target=None) == [("RX-1", "made up", None)]
    assert _band(short, band_k=None) == [("RX-1", "made up", None)]


@needs_steps
def test_the_band_is_read_as_r_s1s_own_test_of_a_bed_in_its_band():
    """Amendment 99, 99.3, item 2, on a tree with R-S1's step (the review's
    should-fix 3): ``_outside_band`` on the limit as R-S1's result gives it and on its
    ``band_K`` reads every exit as ``not _within`` does, at both bounds and both edges,
    and an exit not read as outside; and mode ``closed_loop`` gives ``band_K`` as twice
    the tolerance that ``_within`` takes. Every number made up."""
    from dataclasses import asdict

    tol = 2.0
    for bound, value in (("max", 400.0), ("min", 300.0)):
        limit = REAL_REACTION.Limit(
            "a made-up limit", "temperature", "R-1", bound, value, "C"
        )
        side = -1.0 if bound == "max" else 1.0  # into the band from the limit
        for exit_c in (
            None,
            value,
            value - side * 1e-9,
            value + side * 2 * tol,
            value + side * (2 * tol + 1e-9),
            value + side * tol,
            value - side * tol,
        ):
            bed = {"outlet_temperature_C": exit_c}
            assert sc._outside_band(bed, asdict(limit), 2 * tol) is (
                not REAL_REACTION._within(exit_c, limit, tol)
            ), (bound, exit_c)
    source = inspect.getsource(REAL_REACTION._execute_closed_loop)
    assert '"band_K": 2 * tol' in source


def test_a_call_of_reaction_ran_only_where_its_result_holds_the_beds():
    """Amendment 99, 99.3, item 3: a record is of a call of step reaction that ran where
    R-S1's result holds the beds it read, R-S1's own record or under ``FreeRounds``'
    ``result``; not a refusal of its parameters, a call that raised before R-S1's step
    returned, a call of another step, or no record."""
    ran = _reaction_record()
    kept = {"step": "reaction", "n": 3, "round": 2, "result": ran, "error": None}
    assert sc.reaction_ran(ran) is True and sc.reaction_ran(kept) is True
    refused = _reaction_record(error={"class": "refused", "problems": ["made up"]})
    assert sc.reaction_ran(refused) is False
    assert sc.reaction_ran({**kept, "result": refused}) is False
    raised = {"class": "RuntimeError", "text": "made up"}
    assert sc.reaction_ran({**kept, "result": {}, "error": raised}) is False
    column = {"step": "column", "result": {"converged": True}, "error": None}
    assert sc.reaction_ran({**kept, "step": "column", "result": column}) is False
    for other in (None, [], "reaction", {"step": "reaction"}):
        assert sc.reaction_ran(other) is False


# -- the stage-only keys (X2 of the panel of 4 Dec) ----------------------------------------
class TakingReaction(StandinReaction):
    """A stand-in whose mode ``closed_loop`` takes three of the stage-only keys (made
    up: R-S1's ``CLOSED_LOOP_KEYS`` once it names them; ``previous`` not yet), so that
    its check refuses none of them."""

    CLOSED_LOOP_KEYS = (
        "trial_budget",
        "volume_reference_m3",
        "loop_guard",
        "move_ceiling_doublings",
    )


def _stage_keys(seen: list[str]) -> Any:
    """The stage's function of its own keys (made up), with a key that the step does not
    take and one that is no stage-only key; each call is noted in ``seen``."""
    own = {
        "volume_reference_m3": {"RX-1": 2.0},
        "loop_guard": True,
        "move_ceiling_doublings": {"RX-1": 0.5},
        "previous": {"RX-1": {"volume_m3": 2.0}},
        "not_a_stage_key": 1,
    }

    def keys() -> dict[str, Any]:
        seen.append("stage_keys")
        return copy.deepcopy(own)

    return keys


def _keyed_steps(part, reaction, seen, guard=None):
    opener = Opener()
    steps = sc.make_steps(
        opener,
        D0,
        REACTIONS,
        LIMITS,
        reaction=reaction,
        recycle=StandinRecycle(),
        part=part,
        stage_keys=_stage_keys(seen),
        guard=guard,
    )
    return steps, opener


@pytest.mark.parametrize("part", ["reaction", "reaction_resize", "reaction_closed"])
@pytest.mark.parametrize("key", sc.STAGE_ONLY_KEYS)
def test_a_callers_stage_only_key_is_refused_in_every_part(part, key):
    """X2: the stage alone gives these keys; a caller's parameters (a rule's, the fixed
    menu's or the builder's) that hold one are refused, in each part's step and in its
    check, before the stage reads anything and before any block opens."""
    seen: list[str] = []
    steps, opener = _keyed_steps(part, TakingReaction(), seen)
    out, ok = steps["reaction"]({"trial_budget": 2, key: 2.0})
    assert ok is False and opener.names == [] and seen == []
    assert out["error"]["class"] == "refused" and "stage_keys" not in out["error"]
    assert [p for p in out["error"]["problems"] if p.startswith(f"params.{key}:")]
    checks = sc.make_checks(
        D0, REACTIONS, reaction=TakingReaction(), recycle=StandinRecycle(), part=part
    )
    assert [p for p in checks["reaction"]({key: 2.0}) if p.startswith(f"params.{key}:")]
    assert checks["reaction"]({"trial_budget": 2}) == []


@pytest.mark.parametrize("part", ["reaction_resize", "reaction_closed"])
def test_a_closed_loop_call_gets_the_stage_keys_that_its_step_takes(part):
    """X2: in a part of mode ``closed_loop``, once the caller's parameters pass, the
    stage's keys are made once, at the call's start; those that R-S1's step takes go in
    beside the caller's, R-S1's check judges the whole, and the step runs on it. A key
    the step does not take, and a key that is no stage-only key, stay out."""
    seen: list[str] = []
    reaction = TakingReaction(_reaction_record(sizings_met=True))
    steps, opener = _keyed_steps(part, reaction, seen)
    out, ok = steps["reaction"]({"trial_budget": 3})
    assert ok is True and seen == ["stage_keys"] and opener.names == ["reaction"]
    max_passes = sc.REACTION_PARTS[part][1]
    [first, second, run] = reaction.calls
    assert first == (
        "check_params",
        {
            "params": {"trial_budget": 3},
            "mode": "closed_loop",
            "max_passes": max_passes,
        },
    )
    given = {
        "trial_budget": 3,
        "volume_reference_m3": {"RX-1": 2.0},
        "loop_guard": True,
        "move_ceiling_doublings": {"RX-1": 0.5},
    }
    assert second == (
        "check_params",
        {"params": given, "mode": "closed_loop", "max_passes": max_passes},
    )
    assert run[0] == "run" and run[1]["params"] == given
    assert run[1]["block"] is opener.blocks[0]


def test_mode_build_and_a_step_that_takes_none_get_no_stage_key():
    """X2: part ``reaction`` (mode ``build``) reads no stage key; a step whose mode
    ``closed_loop`` takes none of them (no ``CLOSED_LOOP_KEYS``) runs on the caller's
    parameters, checked once, as before X2, while the stage still makes its keys at the
    call's start."""
    seen: list[str] = []
    reaction = TakingReaction(_reaction_record())
    steps, _ = _keyed_steps("reaction", reaction, seen)
    steps["reaction"]({"trial_budget": 3})
    assert seen == [] and [c[0] for c in reaction.calls] == ["check_params", "run"]
    assert reaction.calls[1][1]["params"] == {"trial_budget": 3}
    reaction = StandinReaction(_reaction_record(sizings_met=True))
    steps, opener = _keyed_steps("reaction_closed", reaction, seen)
    out, ok = steps["reaction"]({"trial_budget": 3})
    assert ok is True and seen == ["stage_keys"] and opener.names == ["reaction"]
    assert [c[0] for c in reaction.calls] == ["check_params", "run"]
    assert reaction.calls[1][1]["params"] == {"trial_budget": 3}


class RefusingReference(TakingReaction):
    """A stand-in whose check refuses the stage's reference (made up)."""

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
        problems = super().check_params(
            params,
            d0_record,
            reactions,
            defaults=defaults,
            mode=mode,
            max_passes=max_passes,
        )
        if "volume_reference_m3" in params:
            problems.append("volume_reference_m3.RX-1: not a number above 0")
        return problems


def test_stage_keys_that_the_step_refuses_give_its_refused_record_and_no_block():
    """X2: where R-S1's check refuses the parameters with the stage's keys in them, the
    call gives R-S1's refused record on those parameters, its error naming the stage's
    keys that went in, and no block opens. The caller is shown one problem that names
    no stage key; R-S1's problems stay in the record under ``stage_key_problems``,
    outside what the builder is shown (amendment 128, 128.12, item 1)."""
    from sketch2sim.optim.spec_loop import free_rounds

    seen: list[str] = []
    reaction = RefusingReference()
    steps, opener = _keyed_steps("reaction_closed", reaction, seen)
    out, ok = steps["reaction"]({"trial_budget": 3})
    assert ok is False and opener.names == [] and seen == ["stage_keys"]
    assert [c[0] for c in reaction.calls] == ["check_params", "check_params"]
    assert out["error"]["class"] == "refused" and out["error"]["fatal"] is False
    assert out["error"]["problems"] == [sc.STAGE_KEYS_REFUSED_TEXT]
    assert out["error"]["stage_key_problems"] == [
        "volume_reference_m3.RX-1: not a number above 0"
    ]
    shown = free_rounds.last_result(
        {"step": "reaction", "n": 1, "ok": ok, "result": out}
    )
    assert shown["error"] == {
        "class": "refused",
        "problems": [sc.STAGE_KEYS_REFUSED_TEXT],
        "fatal": False,
        "case_changed": False,
    }
    assert not any(key in str(shown) for key in sc.STAGE_ONLY_KEYS)
    assert out["error"]["stage_keys"] == [
        "loop_guard",
        "move_ceiling_doublings",
        "volume_reference_m3",
    ]
    assert out["params"]["volume_reference_m3"] == {"RX-1": 2.0}
    assert out["result"] is None and out["ok"] is False


# -- X4: the stage's rules around a call of reaction -----------------------------------
@pytest.mark.parametrize(
    "code",
    [sc.REACTION_ON_FALLEN_LOOP, sc.REPEAT_OF_FALLEN_CALL, sc.LOOP_BOUND],
)
def test_the_stages_refusal_costs_no_release_and_keeps_the_callers_parameters(code):
    """X4: in a part of mode ``closed_loop``, once the caller's parameters pass, the
    stage's rules may refuse the call: R-S1's refused record with the stage's ``code``
    and the caller's parameters, before the stage's keys are made and before any block
    opens, so the refusal costs no release."""
    seen: list[str] = []
    asked: list[str] = []

    def guard():
        asked.append("guard")
        return code, ["made up"]

    reaction = TakingReaction(_reaction_record(sizings_met=True))
    steps, opener = _keyed_steps("reaction_closed", reaction, seen, guard)
    out, ok = steps["reaction"]({"trial_budget": 3})
    assert ok is False and opener.names == [] and seen == [] and asked == ["guard"]
    assert [c[0] for c in reaction.calls] == ["check_params"]
    assert out["error"]["class"] == "refused" and out["error"]["code"] == code
    assert out["error"]["problems"] == ["made up"]
    assert out["error"]["fatal"] is False and out["error"]["case_changed"] is False
    assert out["params"] == {"trial_budget": 3} and out["result"] is None


def test_the_stages_rules_let_a_call_run_and_are_not_asked_in_mode_build():
    """X4: where the stage's rules give None the call runs as before; a caller's
    parameters that its check refuses never reach them; mode ``build`` asks none."""
    seen: list[str] = []
    asked: list[str] = []

    def guard():
        asked.append("guard")

    reaction = TakingReaction(_reaction_record(sizings_met=True))
    steps, opener = _keyed_steps("reaction_closed", reaction, seen, guard)
    out, ok = steps["reaction"]({"trial_budget": 3})
    assert ok is True and asked == ["guard"] and opener.names == ["reaction"]
    out, ok = steps["reaction"]({"trial_budget": 3, "loop_guard": True})
    assert ok is False and asked == ["guard"]
    steps, opener = _keyed_steps("reaction", TakingReaction(), seen, guard)
    steps["reaction"]({"trial_budget": 3})
    assert asked == ["guard"] and opener.names == ["reaction"]


def _guarded(beds, *, end="whole", members=None, passes_end=None, falls=0):
    """A record of a call of reaction with R-S1's guard on (its names: R-S1's note at
    3b6f90a5, "THE GUARD ON A WHOLE LOOP", item 6; made-up values)."""
    record = _reaction_record(beds, met=all(b.get("met") is True for b in beds))
    at_end = {
        "label": "after_release",
        "hold": 7,
        "members": {"T-1": True, "RCY-1": True} if members is None else members,
    }
    record["result"]["loop"] = {
        "guard": True,
        "end": end,
        "falls": falls,
        "write_backs": falls,
        "at_end": at_end,
    }
    if passes_end is not None:
        record["result"]["passes_end"] = passes_end
    return record


def test_a_call_ends_on_a_whole_loop_only_where_its_last_read_is_whole():
    """Amendment 118, 118.3, item 3: the end ``whole`` with a last read that holds no
    ``error`` and no ``not_read``, holds ``members`` and every entry true; anything
    else, a record without the guard's ``loop`` included, reads fallen."""
    whole = _guarded([_bed("RX-1")])
    assert sc.loop_whole_at_end(whole) is True
    kept = {"step": "reaction", "n": 3, "round": 1, "result": whole, "error": None}
    assert sc.loop_whole_at_end(kept) is True
    assert sc.loop_whole_at_end(_guarded([_bed("RX-1")], end="loop_fell")) is False
    for members in ({}, {"T-1": True, "RCY-1": None}, {"T-1": False}):
        assert sc.loop_whole_at_end(_guarded([_bed("RX-1")], members=members)) is False
    for extra in ({"error": "made up"}, {"not_read": "made up"}):
        record = _guarded([_bed("RX-1")])
        record["result"]["loop"]["at_end"].update(extra)
        assert sc.loop_whole_at_end(record) is False
    record = _guarded([_bed("RX-1")])
    del record["result"]["loop"]["at_end"]["members"]
    assert sc.loop_whole_at_end(record) is False
    assert sc.loop_whole_at_end(_reaction_record()) is False
    assert sc.loop_whole_at_end(None) is False


def test_a_fall_and_a_fall_that_ended_the_passes_read_apart():
    """X1 as amended (118.3, item 5): a bed bound with the loop restored is a fall but
    no end ``loop_fell``; a write-back that did not restore ends the passes."""
    fell_at = {"pass": 1, "trial": 2, "length_m": 3.0, "move_doublings": 0.125}
    bound = _guarded(
        [
            _bed("RX-1", met=False, search_end="loop_bound", fell_at=fell_at),
            _bed("RX-2"),
        ],
        falls=1,
    )
    assert sc.call_fell(bound) is True and sc.ended_loop_fell(bound) is False
    assert sc.fallen_beds(bound) == ["RX-1"]
    fell = _guarded(
        [_bed("RX-1", met=False, search_end="loop_fell", fell_at=fell_at)],
        end="loop_fell",
        passes_end="loop_fell",
        falls=1,
    )
    assert sc.call_fell(fell) is True and sc.ended_loop_fell(fell) is True
    for other in (_guarded([_bed("RX-1")]), _reaction_record(), None):
        assert sc.call_fell(other) is False and sc.ended_loop_fell(other) is False
        assert sc.fallen_beds(other) == []
    only_count = _guarded([_bed("RX-1")], falls=2)
    assert sc.call_fell(only_count) is True and sc.fallen_beds(only_count) == []


def test_the_ceiling_is_carried_per_bed_and_previous_takes_r_s1s_shape():
    """X2 (118.3, item 6): each bed's ceiling from the last record that holds one for
    that bed; ``previous`` gives each bed's volume, exit, conversion, reason and
    ``met``, each key only where given (R-S1's note, point 2: the exit and the
    conversion finite numbers, the conversion with no range; the review of X4 of 4 Dec,
    should-fix 3: no None), a bed with no volume above 0 left out."""
    first = _guarded(
        [
            _bed("RX-1", move_ceiling_doublings=0.5),
            _bed("RX-2", move_ceiling_doublings=0.25),
        ]
    )
    second = _guarded([_bed("RX-1", move_ceiling_doublings=0.125), _bed("RX-2")])
    assert sc.move_ceilings([first, second]) == {"RX-1": 0.125, "RX-2": 0.25}
    assert sc.move_ceilings([]) == {}
    record = _guarded(
        [
            _bed("RX-1", short_of_band="made up", conversion=0.9),
            _bed("RX-2", conversion=1.5, outlet_temperature_C=None),
            _bed("RX-3", volume_m3=0.0),
        ]
    )
    assert sc.previous_beds(record) == {
        "RX-1": {
            "volume_m3": 2.0,
            "outlet_temperature_C": 300.0,
            "conversion": 0.9,
            "short_of_band": "made up",
            "met": True,
        },
        "RX-2": {"volume_m3": 2.0, "conversion": 1.5, "met": True},
    }


def test_reaction_closed_passes_with_a_bound_bed_only_on_a_whole_loop():
    """Amendment 115, 115.4, item 5: a bed that ends ``loop_bound`` leaves part
    ``reaction_closed`` to pass on a whole loop, named off its band with that reason
    and its band (117.5, item 3); on a fallen loop, or in another part, it does not."""
    fell_at = {"pass": 1, "trial": 1, "length_m": 2.0, "move_doublings": 0.125}
    beds = [
        _bed("RX-1", met=False, search_end="loop_bound", fell_at=fell_at),
        _bed("RX-2", outlet_temperature_C=398.0),  # in its band (made up)
    ]
    record = _guarded(beds, falls=1)
    record["result"]["target"] = TARGET
    record["result"]["band_K"] = 5.0
    ok, detail = sc.step_ok("reaction_closed", record)
    assert ok is True and detail["loop_bound"] == ["RX-1"]
    assert detail["loop_whole_at_end"] is True
    [named] = detail["beds_off_band"]
    assert named["bed"] == "RX-1" and named["reason"] == "loop_bound"
    assert named["band"] == {"limit_C": 400.0, "bound": "max", "width_K": 5.0}
    fallen = _guarded(beds, falls=1, members={"T-1": True, "RCY-1": False})
    assert sc.step_ok("reaction_closed", fallen)[0] is False
    assert sc.step_ok("reaction", record)[0] is False
    unsolved = _guarded([*beds[:1], _bed("RX-2", met=False)], falls=1)
    assert sc.step_ok("reaction_closed", unsolved)[0] is False


def test_reaction_resize_passes_with_a_bound_bed_only_on_a_whole_loop_of_held_beds():
    """Amendment 127, 127.3, item 1 (c) (the review of 127.3, should-fix 2): part
    ``reaction_resize`` passes where R-S1's ``sizings_met`` is false only on a loop whole
    at the call's end with each bed's sizing met or bound, at least one bound (named in
    ``beds_off_band``; the detail keys ``loop_bound`` and ``loop_whole_at_end``); not
    where a member of the loop reads false at the end, where another bed's sizing is not
    met, or where the call ended ``loop_fell``."""
    fell_at = {"pass": 1, "trial": 1, "length_m": 2.0, "move_doublings": 0.125}
    bound = _bed(
        "RX-1", met=False, sizing_met=False, search_end="loop_bound", fell_at=fell_at
    )
    sized = _bed("RX-2", sizing_met=True)

    def record(beds, **loop):
        made = _guarded(beds, falls=1, **loop)
        made["result"]["sizings_met"] = False
        return made

    ok, detail = sc.step_ok("reaction_resize", record([bound, sized]))
    assert ok is True and detail["loop_bound"] == ["RX-1"]
    assert detail["loop_whole_at_end"] is True and detail["sizings_met"] is False
    assert [b["bed"] for b in detail["beds_off_band"]] == ["RX-1"]
    fallen = record([bound, sized], members={"T-1": True, "RCY-1": False})
    assert sc.step_ok("reaction_resize", fallen)[0] is False
    short = record([bound, _bed("RX-2", sizing_met=False)])
    assert sc.step_ok("reaction_resize", short)[0] is False
    ended = record([bound, sized], end="loop_fell", passes_end="loop_fell")
    assert sc.step_ok("reaction_resize", ended)[0] is False


def test_the_volume_reference_is_each_beds_volume_on_the_passing_record():
    """X2: ``volume_reference_m3`` is each bed's ``volume_m3`` on the record on which
    part ``reaction`` passed, R-S1's own or under ``FreeRounds``' ``result``; a bed whose
    volume is not a number above 0 is left out; a record of a call that did not run
    gives none."""
    beds = [
        _bed("RX-1", volume_m3=2.5),
        _bed("RX-2", volume_m3=None),
        _bed("RX-3", volume_m3=0.0),
        _bed("RX-4", volume_m3=-1.0),
        _bed("RX-5", volume_m3=float("nan")),
        _bed("RX-6", volume_m3=True),
        _bed("RX-7", volume_m3=3),
        {"volume_m3": 1.0},
        "not a bed",
    ]
    ran = _reaction_record(beds)
    assert sc.volume_reference(ran) == {"RX-1": 2.5, "RX-7": 3.0}
    kept = {"step": "reaction", "n": 2, "round": 0, "result": ran, "error": None}
    assert sc.volume_reference(kept) == {"RX-1": 2.5, "RX-7": 3.0}
    refused = _reaction_record(error={"class": "refused", "problems": ["made up"]})
    for other in (refused, {**kept, "result": refused}, None, {"step": "column"}):
        assert sc.volume_reference(other) == {}


@needs_steps
def test_the_real_step_takes_the_stages_reference_and_refuses_the_callers():
    """X2 on an integrated tree: every key that R-S1's mode ``closed_loop`` takes beside
    ``trial_budget`` is a stage-only key, so that no caller gives one; a caller's flat
    ``volume_reference_m3`` is refused by both checks, R-S1's as before X2; the stage's
    reference in R-S1's form passes R-S1's own check."""
    taken = set(REAL_REACTION.CLOSED_LOOP_KEYS) - {"trial_budget"}
    assert taken == set(sc.STAGE_ONLY_KEYS), taken
    # and R-S1's own tuple of the keys that its caller alone gives, once it names one
    # (amendment 126, 126.5, item 6; amendment 127, 127.3, item 6)
    caller = getattr(REAL_REACTION, "CALLER_KEYS", None)
    if caller is not None:
        assert set(caller) == set(sc.STAGE_ONLY_KEYS), caller
    steps, opener, _, _ = _steps(
        "reaction_closed", reaction=REAL_REACTION, recycle=REAL_RECYCLE
    )
    out, ok = steps["reaction"]({"volume_reference_m3": 2.0})
    problems = out["error"]["problems"]
    assert ok is False and opener.names == []
    assert [p for p in problems if p.startswith("params.volume_reference_m3:")]
    assert [p for p in problems if "not an object of bed name to volume" in p]
    names = [b.name for group in REAL_REACTION.reactor_beds(D0).values() for b in group]
    reference = {"volume_reference_m3": {name: 2.0 for name in names}}
    assert names and (
        REAL_REACTION.check_params(reference, D0, REACTIONS, mode="closed_loop") == []
    )


@needs_steps
# R-S1's tuple itself where its step is on the tree, so that a missing name is an error
# of collection and not an empty set of cases, skipped (the review of 127.3, should-fix 3)
@pytest.mark.parametrize(
    "short", tuple(REAL_REACTION.SHORT_OF_BAND) if STEPS_ON_TREE else ()
)
def test_the_stages_four_keys_from_records_in_r_s1s_shape_pass_r_s1s_check(short):
    """Amendment 127, 127.3, item 6: the stage's four keys, made from a closed-loop record
    in R-S1's shape whose bed carries every key of R-S1's ``GUARD_FIELDS`` and the reason
    ``short`` (each value of R-S1's ``SHORT_OF_BAND``), its ceiling at the floor 2^-H (H
    R-S1's row, read as the stage reads it): ``loop_guard``, ``volume_reference_m3``,
    the ceilings from :func:`move_ceilings` and ``previous`` from
    :func:`previous_beds`. R-S1's real ``check_params`` finds no problem in them in mode
    ``closed_loop``, so no closed-loop call is refused for the stage's own keys."""
    from sketch2sim.optim.spec_loop import stage

    floor = stage.loop_ceiling_floor(REAL_REACTION)
    assert floor is not None and 0 < floor <= 1
    names = [b.name for group in REAL_REACTION.reactor_beds(D0).values() for b in group]
    assert names
    # in R-S1's shapes (amendment 133, 133.6, item 5): fell_at with the search's end
    # where the write of the kept length fell (None: it fell in the search), loop_reads
    # the loop's reads after the release that fell and after the write-back
    guard = {
        "fell_at": {
            "pass": 1,
            "trial": 2,
            "length_m": 2.5,
            "move_doublings": floor,
            "search_end": None,
        },
        "restored": True,
        "last_whole_length_m": 2.0,
        "move_ceiling_doublings": floor,
        "loop_reads": {
            "fell": {"hold": 2, "members": {"RCY-1": False}},
            "after_write_back": {"hold": 3, "members": {"RCY-1": True}},
        },
    }
    assert set(guard) == set(REAL_REACTION.GUARD_FIELDS)
    # the stage's own copies of the two search ends are R-S1's
    assert (sc.LOOP_BOUND, sc.LOOP_FELL) == (
        REAL_REACTION.LOOP_BOUND,
        REAL_REACTION.LOOP_FELL,
    )
    beds = [
        {
            "name": name,
            "volume_m3": 2.0,
            "outlet_temperature_C": 340.0,
            "conversion": 0.4,
            "solved": True,
            "met": True,
            "sizing_met": False,
            "short_of_band": short,
            "search_end": sc.LOOP_BOUND,
            **guard,
        }
        for name in names
    ]
    record = _reaction_record(beds, met=True, sizings_met=False)
    record["result"].update(
        mode="closed_loop",
        loop={"guard": True, "end": "whole", "falls": 1, "write_backs": 1},
    )
    keys = {
        "loop_guard": True,
        "volume_reference_m3": {name: 2.5 for name in names},
        "move_ceiling_doublings": sc.move_ceilings([record]),
        "previous": sc.previous_beds(record),
    }
    assert keys["move_ceiling_doublings"] == {name: floor for name in names}
    assert {k: v["short_of_band"] for k, v in keys["previous"].items()} == {
        name: short for name in names
    }
    # the inner keys of previous lie within the keys that R-S1's mode closed_loop reads:
    # pinned against R-S1's own tuple PREVIOUS_FIELDS where its module exports one (at
    # 62b6ced), so that a key renamed by R-S1 is caught here, else the five that its
    # check names (amendment 133, 133.6, item 5; 133.7, item 2 (b); the review of
    # b-s1-m114b, should-fix 2)
    five = ("volume_m3", "outlet_temperature_C", "conversion", "short_of_band", "met")
    inner = set(getattr(REAL_REACTION, "PREVIOUS_FIELDS", five))
    assert all(set(then) <= inner for then in keys["previous"].values())
    assert set(keys) == set(sc.STAGE_ONLY_KEYS)
    assert REAL_REACTION.check_params(keys, D0, REACTIONS, mode="closed_loop") == []


# -- the recycle parts ---------------------------------------------------------------------
def test_a_recycle_part_closes_its_own_recycle():
    steps, opener, reaction, recycle = _steps("recycle:RCY-2", closed=["RCY-1"])
    assert set(steps) == {"recycle"}
    out, ok = steps["recycle"]({"max_iterations": 20})
    assert ok is True and out == recycle.record
    assert opener.names == ["recycle"]
    params = {"recycle": "RCY-2", "max_iterations": 20}
    assert recycle.calls == [
        ("check_params", {"mode": "close", "params": params}),
        ("close", {"block": opener.blocks[0], "params": params}),
    ]
    assert reaction.calls == []


def test_the_stages_close_guard_refuses_a_close_before_its_block_opens():
    """Amendment 87, 87.3: once the parameters pass, the stage's ``close_guard`` gets
    them as the close would (the part's Recycle filled in); a refusal is R-S1's refused
    record with the stage's code and no block opened (no release), a None lets the
    close run. A refusal of the parameters comes first: the guard is not asked."""
    asked = []

    def refusing(params):
        asked.append(dict(params))
        return sc.CLOSE_PAST_DEADLINE, ["the close's whole wait is longer"]

    def steps_with(guard, recycle, opener):
        return sc.make_steps(
            opener,
            D0,
            REACTIONS,
            LIMITS,
            reaction=StandinReaction(),
            recycle=recycle,
            part="recycle:RCY-2",
            closed=["RCY-1"],
            close_guard=guard,
        )

    opener, recycle = Opener(), StandinRecycle()
    steps = steps_with(refusing, recycle, opener)
    out, ok = steps["recycle"]({"max_iterations": 20})
    params = {"recycle": "RCY-2", "max_iterations": 20}
    assert ok is False and opener.names == [] and asked == [params]
    assert (out["step"], out["mode"], out["params"]) == ("recycle", "close", params)
    assert out["error"] == {
        "class": "refused",
        "problems": ["the close's whole wait is longer"],
        "fatal": False,
        "case_changed": False,
        "code": sc.CLOSE_PAST_DEADLINE,
    }
    assert [c[0] for c in recycle.calls] == ["check_params"]
    out, ok = steps["recycle"]({"recycle": "RCY-1"})  # refused by the check first
    assert "code" not in out["error"] and len(asked) == 1
    steps = steps_with(lambda params: None, recycle, opener)
    out, ok = steps["recycle"]({"max_iterations": 20})
    assert ok is True and opener.names == ["recycle"] and out == recycle.record


def test_a_recycle_part_refuses_another_recycle():
    steps, opener, _, recycle = _steps("recycle:RCY-2", closed=["RCY-1"])
    out, ok = steps["recycle"]({"recycle": "RCY-1"})
    assert ok is False and opener.names == []
    assert out["step"] == "recycle" and out["mode"] == "close"
    assert out["error"]["class"] == "refused"
    assert any("RCY-2" in p for p in out["error"]["problems"])
    assert [c[0] for c in recycle.calls] == ["check_params"]


def test_a_recycle_part_passes_when_it_and_every_earlier_one_converged():
    good = _close_record()
    assert sc.step_ok("recycle:RCY-2", good, closed=["RCY-1"])[0] is True
    earlier_open = _close_record(others={"RCY-1": "unconverged"})
    ok, detail = sc.step_ok("recycle:RCY-2", earlier_open, closed=["RCY-1"])
    assert ok is False and detail["earlier"] == {"RCY-1": "unconverged"}
    assert sc.step_ok("recycle:RCY-2", earlier_open, closed=[])[0] is True
    column_lost = _close_record(columns={"COL": False})
    assert sc.step_ok("recycle:RCY-2", column_lost, closed=["RCY-1"])[0] is False
    at_cap = _close_record(state="max_iterations")
    assert sc.step_ok("recycle:RCY-2", at_cap, closed=["RCY-1"])[0] is False
    other = _close_record(recycle="RCY-1")
    assert sc.step_ok("recycle:RCY-2", other, closed=[])[0] is False
    failed = _close_record(error={"class": "stop", "problems": ["x"]})
    assert sc.step_ok("recycle:RCY-2", failed, closed=[])[0] is False


def test_a_recycle_parts_earlier_recycles_default_to_the_closing_order():
    for part, earlier in (("recycle:RCY-1", []), ("recycle:RCY-2", ["RCY-1"])):
        record = _close_record(
            recycle=part.split(":", 1)[1], others={"RCY-1": "unconverged"}
        )
        steps, _, _, recycle = _steps(part, recycle=StandinRecycle(record))
        out, ok = steps["recycle"]({})
        assert ok is (not earlier), part
        assert recycle.calls[0] == ("closing_order", {"order": None})


def test_other_parts_have_no_step_of_r_s1_and_unknown_parts_are_refused():
    for part in (
        "round0",
        "column_start",
        "open_loop",
        "column_final",
        "column",
        "done",
    ):
        assert _steps(part)[0] == {}
        assert (
            sc.make_checks(
                D0,
                REACTIONS,
                reaction=StandinReaction(),
                recycle=StandinRecycle(),
                part=part,
            )
            == {}
        )
    for part in ("reactions", "recycle:", "recycle:RCY-9", ""):
        with pytest.raises(sc.StepCallError):
            _steps(part)
    with pytest.raises(sc.StepCallError):
        sc.step_ok("column_final", {})


def test_the_checks_are_the_steps_checks():
    reaction = StandinReaction(problems=["a problem"])
    checks = sc.make_checks(
        D0,
        REACTIONS,
        reaction=reaction,
        recycle=StandinRecycle(),
        part="reaction_resize",
    )
    assert set(checks) == {"reaction"}
    assert checks["reaction"]({"trial_budget": 2}) == ["a problem"]
    assert reaction.calls == [
        (
            "check_params",
            {"params": {"trial_budget": 2}, "mode": "closed_loop", "max_passes": 1},
        )
    ]
    recycle = StandinRecycle()
    checks = sc.make_checks(
        D0,
        REACTIONS,
        reaction=StandinReaction(),
        recycle=recycle,
        part="recycle:RCY-1",
    )
    assert set(checks) == {"recycle"}
    assert checks["recycle"]({}) == []
    assert checks["recycle"]({"recycle": "RCY-2"}) != []
    assert recycle.calls[0] == (
        "check_params",
        {"mode": "close", "params": {"recycle": "RCY-1"}},
    )


# -- the beds of physical.json -------------------------------------------------------------
def test_the_beds_of_physical_json_are_the_last_results_beds_unchanged():
    first = _reaction_record([_bed("RX-1", volume_m3=1.0)])
    last = _reaction_record(
        [_bed("RX-1", volume_m3=3.0), _bed("RX-2", volume_m3=4.0, sizing_met=True)]
    )
    refused = _reaction_record(error={"class": "refused", "problems": ["p"]})
    beds = sc.last_beds([first, last, refused, _close_record()])
    assert beds == last["result"]["beds"]
    assert beds[0] is not last["result"]["beds"][0]
    nested = {"step": "reaction", "n": 4, "result": last, "ok": True, "error": None}
    assert sc.last_beds([first, nested]) == last["result"]["beds"]
    assert sc.last_beds([]) == []
    broken = _reaction_record([{k: v for k, v in _bed("RX-1").items() if k != "tubes"}])
    with pytest.raises(sc.StepCallError, match="tubes"):
        sc.last_beds([broken])


# -- against R-S1's real modules (skipped on a tree that lacks them) -------------------------
def _parameters(fn):
    return [
        (p.name, p.kind, p.default) for p in inspect.signature(fn).parameters.values()
    ]


@needs_steps
def test_the_standins_have_r_s1s_signatures():
    pairs = [
        (StandinReaction().run, REAL_REACTION.run),
        (StandinReaction().check_params, REAL_REACTION.check_params),
        (StandinRecycle().seed, REAL_RECYCLE.seed),
        (StandinRecycle().close, REAL_RECYCLE.close),
        (StandinRecycle().closing_order, REAL_RECYCLE.closing_order),
        (StandinRecycle().loop_through_column, REAL_RECYCLE.loop_through_column),
        (StandinRecycle().check_params, REAL_RECYCLE.check_params),
        (StandinRecycle().recycles, REAL_RECYCLE.recycles),
    ]
    for standin, real in pairs:
        assert _parameters(standin) == _parameters(real), real.__name__
    assert REAL_RECYCLE.COLD_SEED == sc.COLD_SEED_ANSWER
    assert (REAL_REACTION.STEP, REAL_RECYCLE.STEP) == ("reaction", "recycle")


@needs_steps
def test_the_real_closing_order_splits_the_invented_loops():
    assert sc.closing_order(D0, None, recycle=REAL_RECYCLE) == (["RCY-1"], ["RCY-2"])
    tears = D0["completion"]["tears"][::-1]
    assert sc.closing_order(D0, tears, recycle=REAL_RECYCLE) == (["RCY-1"], ["RCY-2"])
    assert REAL_RECYCLE.loop_through_column(D0, "RCY-2", closed=["RCY-1"]) is True


class _Value:
    def __init__(self, value):
        self.value = value

    def SetValue(self, value, unit):  # noqa: N802 - the COM name
        self.value = value

    def GetValue(self, unit):  # noqa: N802 - the COM name
        return self.value


class _Fractions:
    def __init__(self, stream):
        self.stream = stream

    def SetValues(self, values, unit):  # noqa: N802 - the COM name
        self.stream.fractions = list(values)


class _Stream:
    def __init__(self, T=-32767.0, P=-32767.0, F=-32767.0, fractions=None):
        self.Temperature = _Value(T)
        self.Pressure = _Value(P)
        self.MolarFlow = _Value(F)
        self.fractions = [-32767.0] * 3 if fractions is None else list(fractions)
        self.ComponentMolarFraction = _Fractions(self)

    @property
    def ComponentMolarFractionValue(self):  # noqa: N802 - the COM name
        return tuple(self.fractions)


class _Items:
    def __init__(self, items):
        self.items = items

    def Item(self, name):  # noqa: N802 - the COM name
        return self.items[name]


class _Recycle:
    IsIgnored = True
    RecycleConvergence = 2


class _Case:
    def __init__(self):
        self.streams = {
            name: _Stream()
            for name in ("est1", "est2", "m1", "r1", "vap", "liq", "in1", "in2")
        }
        self.streams["feed"] = _Stream(30.0, 200.0, 100.0, [0.5, 0.3, 0.2])
        flowsheet = type("Flowsheet", (), {})()
        flowsheet.Operations = _Items({"RCY-1": _Recycle(), "RCY-2": _Recycle()})
        flowsheet.MaterialStreams = _Items(self.streams)
        self.Flowsheet = flowsheet


@needs_steps
def test_the_real_seed_under_the_callers_hold_writes_through_verified_members():
    """R-S1's seed through the adapter: no hold and no release of its own, every call a
    member that the registry verifies (as the door checks it), the given estimate and the
    cold seed written."""
    case = _Case()
    block = Block(case=case, hold_no=1)
    given = {"T_C": 40.0, "P_kPa": 300.0, "molar_flow_kgmole_h": 5.0}
    given["composition"] = {"A": 0.2, "B": 0.3, "C": 0.5}
    record = sc.seed_round0(
        block, D0, {"RCY-1": given, "RCY-2": "cold_seed"}, recycle=REAL_RECYCLE
    )
    assert record["error"] is None and record["ok"] is True, record["error"]
    assert block.events == [] and block.hold_no == 1
    assert record["result"]["held_by_caller"] is True
    uses = sorted({call[1:] for call in block.calls})
    assert load_registry().check(uses) == []
    est1, est2 = case.streams["est1"], case.streams["est2"]
    assert (est1.Temperature.value, est1.Pressure.value) == (40.0, 300.0)
    assert est1.fractions == [0.2, 0.3, 0.5]
    assert (est2.Temperature.value, est2.Pressure.value) == (30.0, 200.0)
    assert 0.0 < est2.MolarFlow.value < 100.0
    assert record["result"]["recycles"]["RCY-2"]["source"] == "rule"


@needs_steps
def test_the_real_checks_refuse_before_any_block():
    steps, opener, _, _ = _steps(
        "reaction_resize", reaction=REAL_REACTION, recycle=REAL_RECYCLE
    )
    out, ok = steps["reaction"]({"beds": {"RX-1": {"volume_m3": 1.0}}})
    assert ok is False and opener.names == []
    assert any("beds" in p for p in out["error"]["problems"])
    checks = sc.make_checks(
        D0,
        REACTIONS,
        reaction=REAL_REACTION,
        recycle=REAL_RECYCLE,
        part="recycle:RCY-2",
    )
    assert checks["recycle"]({"max_iterations": 1}) != []
    assert checks["recycle"]({"max_iterations": 20}) == []
