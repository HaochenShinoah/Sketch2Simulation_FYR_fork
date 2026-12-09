from __future__ import annotations

import math
import time
from collections.abc import Callable, Mapping, Sequence
from typing import Any, NoReturn

from ..hysys import SessionError
from .case import CONDENSER_TEMPERATURE, CaseObjects
from .loop import active_specs, every_spec, switch_pair, wanted_specs
from .proposals import Proposal, check_proposal
from .templates import (
    SPEC_PAIRS,
    column_cap,
    purity_halvings,
    purity_steps,
    reflux_raise_count,
    reflux_raise_factor,
    slot,
)
from .writer import REL_TOL, Door, DoorItem

STEP = "column"
HALVES = ("both", "start", "final")
PARAM_KEYS = (
    "start_pair",
    "final_pair",
    "start_goals",
    "condenser_temperature_C",
    "iteration_cap",
)
GOAL_SLOTS = {
    "start": {
        "reflux_ratio": "start_reflux_ratio",
        "distillate_rate": "start_distillate_rate",
        "purity": "final_purity",
        "recovery": "final_recovery",
    },
    "final": {
        "reflux_ratio": "final_reflux_ratio",
        "distillate_rate": "start_distillate_rate",
        "purity": "final_purity",
        "recovery": "final_recovery",
    },
}
RUN_S = 120.0


def own_deadline_s(fixed: float, door: Any) -> float:
    raised = getattr(door, "loop_deadline_s", None)
    if isinstance(raised, (int, float)) and math.isfinite(raised) and raised > fixed:
        return float(raised)
    return fixed


def clock_write_run_s(door: Any) -> float:
    own = getattr(door, "own_release_deadline_s", None)
    number = isinstance(own, (int, float)) and not isinstance(own, bool)
    release = float(own) if number and math.isfinite(own) else door.release_deadline_s
    return float(release) + float(door.read_back_s) + RUN_S


def _pair(value: Any) -> tuple[str, str] | None:
    if isinstance(value, (list, tuple)) and len(value) == 2:
        pair = (str(value[0]), str(value[1]))
        if pair in SPEC_PAIRS:
            return pair
    return None


def goal_proposal(
    case: CaseObjects,
    role: str,
    value: float,
    *,
    which: str,
    source: str,
    ref: str,
) -> Proposal:
    tmpl = slot("distillation", GOAL_SLOTS[which][role])
    return Proposal(
        tmpl.object_kind,
        f"{case.column}/{case.spec_names[role]}",
        tmpl.member,
        tmpl.access,
        float(value),
        tmpl.unit,
        source,
        ref,
        f"{case.column_label}:{tmpl.name}",
    )


def check_params(
    params: Mapping[str, Any],
    *,
    case: CaseObjects,
    registry: Any,
    defaults: Mapping[str, Any],
    purity: float | None,
) -> list[str]:
    problems = [
        f"unknown parameter {k!r}" for k in params if k not in (*PARAM_KEYS, "column")
    ]
    if "column" in params and params["column"] != case.column:
        problems.append(
            f"column is {case.column!r}, the column of this step: give it or leave it out"
        )
    start, final = _pair(params.get("start_pair")), _pair(params.get("final_pair"))
    if start is None:
        problems.append(f"start_pair is one of {list(SPEC_PAIRS)}")
    if final is None:
        problems.append(f"final_pair is one of {list(SPEC_PAIRS)}")
    for pair in (p for p in (start, final) if p):
        for role in pair:
            if role not in case.spec_names:
                problems.append(f"the column has no specification for {role!r}")
    goals = params.get("start_goals")
    if start is not None:
        if not isinstance(goals, Mapping) or set(goals) != set(start):
            problems.append(f"start_goals gives one value for each of {list(start)}")
        else:
            for role in start:
                if role not in case.spec_names:
                    continue
                value = goals[role]
                if (
                    not isinstance(value, (int, float))
                    or isinstance(value, bool)
                    or not math.isfinite(value)
                ):
                    problems.append(f"start_goals[{role!r}] is a number")
                    continue
                p = goal_proposal(
                    case, role, value, which="start", source="llm", ref="check"
                )
                tmpl = slot("distillation", GOAL_SLOTS["start"][role])
                problems += [
                    f"start_goals[{role!r}]: {x}"
                    for x in check_proposal(p, registry, tmpl, defaults)
                ]
                if role == "purity" and purity is not None and value != purity:
                    problems.append(
                        f"start_goals['purity'] {value} is not the sheet's purity {purity}"
                    )
    if start is not None and final is not None:
        for role in final:
            if role in start:
                continue
            if role == "purity" and purity is None:
                problems.append("the final pair's purity needs the sheet's purity")
            elif role == "purity":
                tmpl = slot("distillation", GOAL_SLOTS["final"]["purity"])
                p = goal_proposal(
                    case, "purity", purity, which="final", source="answer", ref="check"
                )
                problems += [
                    f"the sheet's purity: {x}"
                    for x in check_proposal(p, registry, tmpl, defaults)
                ]
            elif role not in ("purity",):
                problems.append(
                    f"the final pair's {role!r} has no goal: it is not in the start pair"
                    " and the sheet gives none"
                )
    t_c = params.get("condenser_temperature_C")
    if t_c is not None:
        if not case.partial:
            problems.append("condenser_temperature_C is for a partial condenser only")
        elif not isinstance(t_c, (int, float)) or not math.isfinite(t_c):
            problems.append("condenser_temperature_C is a number")
        else:
            tmpl = slot("distillation", "condenser_temperature")
            if not (tmpl.lo <= float(t_c) <= tmpl.hi):
                problems.append(
                    f"condenser_temperature_C {t_c} is outside [{tmpl.lo}, {tmpl.hi}]"
                )
    cap = params.get("iteration_cap")
    lo, hi = defaults["COLUMN-CAP-MIN"].value, defaults["COLUMN-CAP-MAX"].value
    if not isinstance(cap, int) or isinstance(cap, bool) or not lo <= cap <= hi:
        problems.append(f"iteration_cap is a whole number in [{lo:g}, {hi:g}]")
    return problems


FLAT_GOAL = "start_goal_"


def from_flat(params: Mapping[str, Any]) -> tuple[dict[str, Any], list[str]]:
    out: dict[str, Any] = {}
    goals: dict[str, Any] = {}
    for key, value in params.items():
        if key in ("start_pair", "final_pair") and isinstance(value, str):
            out[key] = [role.strip() for role in value.split("+")]
        elif key.startswith(FLAT_GOAL):
            goals[key[len(FLAT_GOAL) :]] = value
        elif key == "iteration_cap" and isinstance(value, float) and value.is_integer():
            out[key] = int(value)
        else:
            out[key] = value
    if not goals:
        return out, []
    if "start_goals" in out:
        return out, [
            "start_goals and start_goal_<role> are two forms of one parameter: give one"
        ]
    out["start_goals"] = goals
    return out, []


def flat_help(case: CaseObjects, defaults: Mapping[str, Any]) -> dict[str, Any]:
    pairs = ["+".join(p) for p in SPEC_PAIRS if all(r in case.spec_names for r in p)]
    roles = list(dict.fromkeys(r for p in SPEC_PAIRS for r in p))
    out: dict[str, Any] = {
        "column": case.column,
        "start_pair": pairs,
        "final_pair": pairs,
        "start_goals": (
            "one start_goal_<role> for each role of the start pair, in its unit; a"
            " purity goal is the sheet's purity; a role of the final pair that the start"
            " pair does not hold takes the sheet's purity, and no other role can"
        ),
    }
    for role in roles:
        if role in case.spec_names:
            tmpl = slot("distillation", GOAL_SLOTS["start"][role])
            out[f"{FLAT_GOAL}{role}"] = {"unit": tmpl.unit, "range": [tmpl.lo, tmpl.hi]}
    lo, hi = defaults["COLUMN-CAP-MIN"].value, defaults["COLUMN-CAP-MAX"].value
    out["iteration_cap"] = {"whole number in": [int(lo), int(hi)]}
    if case.partial:
        tmpl = slot("distillation", "condenser_temperature")
        out["condenser_temperature_C"] = {
            "unit": tmpl.unit,
            "range": [tmpl.lo, tmpl.hi],
            "optional": True,
        }
    return out


def fallback_params(
    *,
    flow: float,
    z: float,
    purity: float,
    alpha: float,
    case_basis: Any,
    defaults: Mapping[str, Any],
    condenser_temperature_C: float | None = None,
    goals: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    from .stage import FINAL_PAIR, START_PAIR
    from .templates import start_pair

    if goals is None:
        goals = start_pair(flow, z, purity, alpha=alpha, case_basis=case_basis)
    params: dict[str, Any] = {
        "start_pair": list(START_PAIR),
        "final_pair": list(FINAL_PAIR),
        "start_goals": {
            "reflux_ratio": goals["reflux_ratio"],
            "distillate_rate": goals["distillate_kgmole_h"],
        },
        "iteration_cap": column_cap(defaults),
    }
    if condenser_temperature_C is not None:
        params["condenser_temperature_C"] = float(condenser_temperature_C)
    return params


def read_column(lookup: Callable[[str, str], Any], case: CaseObjects) -> dict[str, Any]:
    cf = lookup("column_flowsheet", case.column)
    out: dict[str, Any] = {}
    for key, member in (
        ("converged", "CfsConverged"),
        ("degrees_of_freedom", "DegreesOfFreedom"),
    ):
        try:
            out[key] = getattr(cf, member)
        except Exception as error:  # noqa: BLE001 - kept as unread
            out[key] = None
            out.setdefault("read_errors", {})[member] = (
                f"{type(error).__name__}: {error}"
            )
    out["converged"] = bool(out["converged"]) if out["converged"] is not None else None
    active = list(active_specs(lookup, case.column))
    out["active"] = active
    errors: dict[str, float | None] = {}
    for name in active:
        try:
            errors[name] = float(
                lookup("column_specification", f"{case.column}/{name}").ErrorValue
            )
        except Exception:  # noqa: BLE001 - an unreadable error is None
            errors[name] = None
    out["errors"] = errors
    known: dict[str, bool | None] = {}
    for stream in case.plan.unit(case.column).products:
        try:
            known[stream] = bool(lookup("stream", stream).Temperature.IsKnown)
        except Exception:  # noqa: BLE001 - an unreadable product is None
            known[stream] = None
    out["products_known"] = known
    return out


def column_state(
    lookup: Callable[[str, str], Any],
    case: CaseObjects,
    *,
    purity: float | None = None,
) -> dict[str, Any]:
    try:
        state = read_column(lookup, case)
    except Exception as error:  # noqa: BLE001 - unread: the pass test fails on it
        return {
            "converged": None,
            "degrees_of_freedom": None,
            "active": [],
            "errors": {},
            "products_known": {},
            "read_errors": {"column": f"{type(error).__name__}: {error}"},
            "active_pair": None,
            "final_pair_active": False,
        }
    keep = [CONDENSER_TEMPERATURE] if case.partial else []
    active = set(state["active"])
    pairs = [
        p
        for p in SPEC_PAIRS
        if all(role in case.spec_names for role in p)
        and wanted_specs(p, case.spec_names, keep) == active
    ]
    state["active_pair"] = list(pairs[0]) if pairs else None
    state["final_pair_active"] = bool(pairs) and "purity" in pairs[0]
    if purity is not None and state["final_pair_active"]:
        goal = _purity_goal(lookup, case)
        state["purity_goal"] = goal
        state["purity_goal_is_sheet"] = (
            None
            if goal is None
            else math.isclose(goal, float(purity), rel_tol=REL_TOL, abs_tol=1e-9)
        )
    return state


def _purity_goal(lookup: Callable[[str, str], Any], case: CaseObjects) -> float | None:
    try:
        spec = lookup("column_specification", _purity_spec(case))
        value = float(spec.GoalValue)
    except Exception:  # noqa: BLE001 - not known
        return None
    return None if not math.isfinite(value) or value == -32767.0 else value


def _purity_spec(case: CaseObjects) -> str:
    return f"{case.column}/{case.spec_names['purity']}"


def _read_goal(lookup: Callable[[str, str], Any], spec: str, unit: str) -> float | None:
    try:
        value = float(lookup("column_specification", spec).Goal.GetValue(unit))
    except Exception:  # noqa: BLE001 - not known
        return None
    return None if not math.isfinite(value) or value == -32767.0 else value


def _run(
    session: Any,
    door: Door,
    cf: Any,
    column: str,
    round_: int,
    *,
    part: str = STEP,
    by: str = "rule",
    call_id: str | None = None,
) -> None:
    with session.deadline(own_deadline_s(RUN_S, door)):
        with door.block(
            "run the column", part=part, round_=round_, by=by, call_id=call_id
        ) as block:
            block.call(
                "run",
                cf.Run,
                {
                    "object_kind": "column_flowsheet",
                    "object_name": column,
                    "member": "Run",
                    "access": "call",
                    "source": "rule",
                    "ref": "column step",
                },
            )


def _start_half(
    session: Any,
    door: Door,
    lookup: Callable[[str, str], Any],
    case: CaseObjects,
    params: Mapping[str, Any],
    cf: Any,
    start: tuple[str, str],
    *,
    source: str,
    ref: str,
    condenser_origin: tuple[str, str] | None,
    condenser_call: tuple[str, str | None] | None,
    goal_refs: Mapping[str, str] | None,
    reset: bool,
    log: Callable[[str, dict], None],
    labels: Mapping[str, Any],
) -> tuple[dict[str, Any], int, tuple[str, ...]]:
    from .stage import LoopStop, prepare_column, start_column

    _, every = prepare_column(
        session,
        lookup,
        case,
        cap=int(params["iteration_cap"]),
        switch_off=[],
        release_s=door.release_deadline_s,
        log=log,
        door=door,
        pair=start,
        **labels,
    )
    goals: list[Proposal | DoorItem] = [
        goal_proposal(
            case,
            role,
            params["start_goals"][role],
            which="start",
            source=source,
            ref=(goal_refs or {}).get(role, ref),
        )
        for role in start
    ]
    if case.partial and params.get("condenser_temperature_C") is None:
        kept = _read_goal(lookup, f"{case.column}/{CONDENSER_TEMPERATURE}", "C")
        log(
            "keep_hysys_default",
            {"spec": CONDENSER_TEMPERATURE, "goal_C": kept},
        )
        if kept is None:
            raise LoopStop(
                "condenser_temperature_unknown",
                "the condenser temperature specification has no goal and the step"
                " was given none",
            )
    if params.get("condenser_temperature_C") is not None:
        tmpl = slot("distillation", "condenser_temperature")
        t_source, t_ref = condenser_origin or (source, ref)
        goal = Proposal(
            tmpl.object_kind,
            f"{case.column}/{CONDENSER_TEMPERATURE}",
            tmpl.member,
            tmpl.access,
            float(params["condenser_temperature_C"]),
            tmpl.unit,
            t_source,
            t_ref,
            f"{case.column_label}:{tmpl.name}",
        )
        goals.append(
            DoorItem(goal, by=condenser_call[0], call_id=condenser_call[1])
            if condenser_call is not None
            else goal
        )
    start_column(
        session,
        lookup,
        case,
        starts=goals,
        every=every,
        door=door,
        log=log,
        pair=start,
        reset=reset,
        **labels,
    )
    _run(
        session,
        door,
        cf,
        case.column,
        labels["round_"],
        part=labels["part"],
        by=labels["by"],
        call_id=labels["call_id"],
    )
    return column_state(lookup, case), 1, every


NOT_WRITTEN_BY_FINAL = ("start_pair", "start_goals", "condenser_temperature_C")
FINAL_HALF_WRITES = (
    "the final half writes only the call's cap, the switch to the final pair and the"
    " purity goal (from where the ramp starts, in steps to the sheet's), and"
    " runs the column from where it stands: these values of the call were not written"
)


def not_written_by_final(params: Mapping[str, Any]) -> dict[str, Any] | None:
    names = [
        name
        for name in NOT_WRITTEN_BY_FINAL
        if params.get(name) is not None and params.get(name) not in ({}, [], "")
    ]
    return {"names": names, "why": FINAL_HALF_WRITES} if names else None


RAMP_STOPPED = "purity_ramp_stopped"
FINAL_NOT_RUN = "not run: the start half did not converge"
FINAL_NOT_RUN_STOP = "not run: the start half stopped"
RAMP_REF = "purity ramp"
FINAL_ON_UNCONVERGED = "final_half_on_unconverged_column"
FINAL_ON_UNCONVERGED_TEXT = (
    "the column has not converged, and the final half switches a converged column only:"
    " call both halves (half both), which put the column on the start pair and its goals"
    " first"
)
RAMP_NO_START = "purity_ramp_no_start"
RAMP_AT_SHEET = "the column holds the final pair at the sheet's purity already"


def _began(ramp: Mapping[str, Any]) -> str:
    if ramp.get("from_source") == "stream":
        return "the product stream's fraction"
    if ramp.get("from_source") == "goal":
        return "the purity goal that stood"
    return "the purity read"


def ramp_goals(start: float, target: float, steps: int) -> list[float]:
    if steps < 1:
        raise ValueError(f"the ramp takes at least one step, not {steps}")
    if start == target:
        return []
    a, b = 1.0 - float(start), 1.0 - float(target)
    if 0.0 < a < 1.0 and 0.0 < b < 1.0:
        goals = [1.0 - a * (b / a) ** (k / steps) for k in range(1, steps + 1)]
    else:
        goals = [start + (target - start) * k / steps for k in range(1, steps + 1)]
    goals[-1] = float(target)
    return goals


def ramp_measure(
    start: float, target: float
) -> tuple[Callable[[float], float], Callable[[float], float]]:
    a, b = 1.0 - float(start), 1.0 - float(target)
    if 0.0 < a < 1.0 and 0.0 < b < 1.0:
        return (lambda p: math.log(1.0 - p)), (lambda x: 1.0 - math.exp(x))
    return (lambda p: float(p)), (lambda x: float(x))


def read_purity(
    lookup: Callable[[str, str], Any], case: CaseObjects
) -> tuple[float | None, str | None]:
    try:
        value = float(lookup("column_specification", _purity_spec(case)).CurrentValue)
    except Exception as error:  # noqa: BLE001 - not known, with why
        return None, f"the purity could not be read ({type(error).__name__}: {error})"
    if not math.isfinite(value) or not 0.0 < value <= 1.0:
        return None, f"the purity read {value!r}, no fraction inside (0, 1]"
    return value, None


def stream_fraction(
    fraction: Callable[[], float | None] | None,
) -> tuple[float | None, str | None]:
    if fraction is None:
        return None, "the product stream's fraction is not read here"
    try:
        value = fraction()
    except Exception as error:  # noqa: BLE001 - not known, with why
        return None, (
            "the product stream's fraction could not be read"
            f" ({type(error).__name__}: {error})"
        )
    if value is None:
        return None, "the product stream's fraction is not known"
    value = float(value)
    if not math.isfinite(value) or not 0.0 < value <= 1.0:
        return (
            None,
            f"the product stream's fraction read {value!r}, no fraction inside (0, 1]",
        )
    return value, None


def within_pass_tolerance(a: float, b: float) -> bool:
    return math.isclose(float(a), float(b), rel_tol=REL_TOL, abs_tol=1e-9)


def plan_ramp(
    lookup: Callable[[str, str], Any],
    case: CaseObjects,
    before: Mapping[str, Any],
    target: float,
    steps: int,
    *,
    final: Sequence[str],
    fraction: Callable[[], float | None] | None = None,
    halvings: int = 0,
) -> dict[str, Any]:
    from .stage import LoopStop

    on_final = sorted(before.get("active_pair") or []) == sorted(final)
    at_sheet = before.get("final_pair_active") is True and bool(
        before.get("purity_goal_is_sheet")
    )
    if on_final and at_sheet:
        return {"skipped": RAMP_AT_SHEET, "target": float(target)}
    read, why = read_purity(lookup, case)
    stream, stream_why = stream_fraction(fraction)
    if at_sheet:
        start, source = float(target), "goal"
    elif read is not None and (stream is None or within_pass_tolerance(read, stream)):
        start, source = read, "specification"
    elif stream is not None:
        start, source = stream, "stream"
    else:
        raise LoopStop(
            RAMP_NO_START,
            f"the ramp of the purity goal has no start: {why}; {stream_why}",
        )
    goals = ramp_goals(start, target, steps)
    return {
        "from": start,
        "from_source": source,
        "read": read,
        **({"read_why": why} if why else {}),
        "stream_fraction": stream,
        **({"stream_why": stream_why} if stream_why else {}),
        "read_while_active": case.spec_names.get("purity")
        in (before.get("active") or []),
        "target": float(target),
        "steps": len(goals),
        "goals": goals,
        "done": 0,
        "reached": None,
        "halvings": int(halvings),
        "halved": [],
    }


def ramp_text(ramp: Mapping[str, Any]) -> str:
    began = _began(ramp)
    if ramp.get("reached") is None:
        said = [
            f"the switch to the final pair at {began} ({ramp['from']:.6g}) did not"
            " converge"
        ]
    else:
        halved = ramp.get("halved") or []
        said = [
            f"the switch at {began} ({ramp['from']:.6g}) converged, and"
            f" {ramp['done']} of {ramp['steps']} steps to the sheet's purity"
            f" ({ramp['target']:.6g})"
            if not halved
            else f"the switch at {began} ({ramp['from']:.6g}) converged, and"
            f" {ramp['done']} steps, to {ramp.get('position', 0):g} of"
            f" {ramp['steps']} planned steps to the sheet's purity"
            f" ({ramp['target']:.6g})"
        ]
        if halved:
            after = ", ".join(format(h["failed_at"], ".6g") for h in halved)
            said.append(
                f"the step was halved {len(halved)} of {ramp.get('halvings')} times"
                f" (after {after})"
            )
        if ramp.get("write_refused"):
            said.append(
                f"the door refused the step to {ramp['failed_at']:.6g}:"
                f" {'; '.join(ramp['write_refused'])}"
            )
        elif ramp.get("write_failed"):
            said.append(
                f"the write of the step to {ramp['failed_at']:.6g} failed:"
                f" {ramp['write_failed']}"
            )
        elif ramp.get("failed_at") is not None:
            said.append(f"the step to {ramp['failed_at']:.6g} did not converge")
    late = ramp.get("out_of_time")
    if late:
        said.append(
            f"the time left before the deadline ({late['left_s']:.0f} s) does not hold"
            f" {late['before']} ({late['needed_s']:.0f} s)"
        )
    if ramp.get("set_back_failed"):
        said.append(f"the set back did not take ({ramp['set_back_failed']})")
    left = ramp.get("left_on")
    if isinstance(left, float):
        where = f"the column stands on the purity goal {left:.6g}"
    elif left:
        where = f"the column stands on {left}"
    else:
        where = "the column stands as the switch left it"
    if ramp.get("set_back"):
        where += ", set back and run once more"
    said.append(f"{where}: converged {ramp.get('left_converged')}")
    if ramp.get("order_ended"):
        said.append(ramp["order_ended"])
    return "; ".join(said)


def next_pairs(
    final: Sequence[str], start: Sequence[str], spec_names: Mapping[str, str]
) -> list[tuple[str, ...]]:
    order = [p for p in SPEC_PAIRS if "purity" in p]
    at = [k for k, p in enumerate(order) if sorted(p) == sorted(final)]
    if not at:
        return []
    return [
        p
        for p in order[at[0] + 1 :]
        if all(r == "purity" or r in start for r in p)
        and all(r in spec_names for r in p)
    ]


def _goes_on(ramp: Mapping[str, Any]) -> bool:
    return not (
        ramp.get("out_of_time")
        or ramp.get("set_back_failed")
        or ramp.get("write_refused")
        or ramp.get("write_failed")
    )


ORDER_AT_SHEET = (
    "the column stands converged on a pair that holds the purity at the sheet's goal,"
    " so the order takes no next pair"
)


def _stands_at_sheet(state: Mapping[str, Any]) -> bool:
    return (
        state.get("converged") is True
        and state.get("final_pair_active") is True
        and state.get("purity_goal_is_sheet") is True
    )


def pairs_text(tried: Sequence[Mapping[str, Any]]) -> str:
    if len(tried) == 1 and not tried[0].get("start_set_back"):
        return ramp_text(tried[0]["ramp"])
    said = []
    for t in tried:
        text = f"on the pair {'+'.join(t['pair'])}: {ramp_text(t['ramp'])}"
        back = t.get("start_set_back")
        if back is not None and back.get("took") is False:
            text += f"; the set back on the start pair did not take ({back['why']})"
        elif back is not None and back.get("run") is False:
            text += "; it stood converged on the start pair after its own set back"
        elif back is not None:
            text += (
                "; set back on the start pair and run: converged"
                f" {back.get('converged')}"
            )
        if t.get("reflux_raise") is not None:
            text += f"; {raise_text(t['reflux_raise'])}"
        said.append(text)
    return "; then ".join(said)


REFLUX_RAISE_REF = "reflux raise"
RAISE_RAMP_KEYS = ("from", "target", "steps", "done", "position", "reached")


def reflux_raise_goal(
    defaults: Mapping[str, Any],
    params: Mapping[str, Any],
    start: Sequence[str],
    first_final: Sequence[str],
    tried: Sequence[Mapping[str, Any]],
    made: int,
) -> tuple[int, int, float] | None:
    on_ratio = ["purity", "reflux_ratio"]
    if "reflux_ratio" not in start or sorted(first_final) != on_ratio:
        return None
    first = tried[0]["ramp"] if tried else None
    if (
        not first
        or "skipped" in first
        or first.get("from") is None
        or not first["target"] > first["from"]
    ):
        return None
    last = [t for t in tried if sorted(t["pair"]) == on_ratio][-1]["ramp"]
    if last.get("reached") is None:
        return None
    n = reflux_raise_count(defaults)
    k = made + 1
    if k > n:
        return None
    goal = (
        float(params["start_goals"]["reflux_ratio"])
        * reflux_raise_factor(defaults) ** k
    )
    tmpl = slot("distillation", GOAL_SLOTS["start"]["reflux_ratio"])
    if (
        not math.isfinite(goal)
        or (tmpl.lo is not None and goal < tmpl.lo)
        or (tmpl.hi is not None and goal > tmpl.hi)
    ):
        return None
    return k, n, goal


def raise_text(raised: Mapping[str, Any]) -> str:
    said = (
        f"{REFLUX_RAISE_REF} {raised['k']} of {raised['of']}: the start pair on again"
        f" with the reflux ratio's goal at {raised['value']:.6g}"
    )
    if raised.get("took") is False:
        return f"{said}, which did not take ({raised.get('why')})"
    return f"{said}, and run: converged {raised.get('converged')}"


def _raises_out(
    raises: Sequence[Mapping[str, Any]], ramps: Sequence[Mapping[str, Any] | None]
) -> list[dict[str, Any]]:
    return [
        {
            **r,
            "ramp": None if m is None else {k: m.get(k) for k in RAISE_RAMP_KEYS},
        }
        for r, m in zip(raises, ramps)
    ]


def _switch_to(
    column: str,
    active: Sequence[str],
    spec_names: Mapping[str, str],
    keep: Sequence[str],
    every: Sequence[str],
) -> list[Proposal]:
    wanted = set(active)
    return [
        Proposal(
            "column_specification",
            f"{column}/{name}",
            "IsActive",
            "put",
            name in wanted,
            "",
            "repair",
            "pair:back",
            "switch",
        )
        for name in sorted(set(every) | set(spec_names.values()) | set(keep) | wanted)
    ]


SET_BACK_LEFT = "what the set back that did not take left"


def _not_taken(
    written: Any, back: set[str] | None = None, wanted: set[str] | None = None
) -> str:
    said = [
        f"failed {[x['object_name'] for x in written.failed]}",
        f"refused {[(i.proposal.object_name, why) for i, why in written.refused]}",
    ]
    if back is not None and wanted is not None and back != wanted:
        said.append(f"active {sorted(back)}, wanted {sorted(wanted)}")
    return "; ".join(said)


def _ramp_steps(
    session: Any,
    door: Door,
    lookup: Callable[[str, str], Any],
    case: CaseObjects,
    cf: Any,
    ramp: dict[str, Any],
    state: dict[str, Any],
    *,
    undo: list[Proposal],
    purity_ref: str,
    labels: Mapping[str, Any],
    time_left: Callable[[], float] | None,
) -> tuple[dict[str, Any], int, bool]:
    runs = 0
    target = ramp["target"]
    n = len(ramp["goals"])
    to_measure, to_purity = ramp_measure(ramp["from"], target)
    x_from = to_measure(ramp["from"])
    size = (to_measure(target) - x_from) / n if n else 0.0
    write_run_s = clock_write_run_s(door)

    def short(before: str, count: int) -> dict[str, Any] | None:
        if time_left is None:
            return None
        left, needed = float(time_left()), count * write_run_s
        if left >= needed:
            return None
        return {"before": before, "left_s": round(left, 1), "needed_s": needed}

    def run_once() -> dict[str, Any]:
        nonlocal runs
        _run(
            session,
            door,
            cf,
            case.column,
            labels["round_"],
            part=labels["part"],
            by=labels["by"],
            call_id=labels["call_id"],
        )
        runs += 1
        return column_state(lookup, case, purity=target)

    def goal_at(t: float) -> float:
        if t >= n:
            return float(target)
        if float(t).is_integer():
            return ramp["from"] if t == 0 else ramp["goals"][int(t) - 1]
        return to_purity(x_from + t * size)

    def step_name(t: float) -> str:
        return f"{int(t)}" if float(t).is_integer() else f"{t:g}"

    def write_goal(t: float, goal: float) -> Any:
        sheet = t >= n
        ref = (
            purity_ref
            if sheet
            else f"{RAMP_REF}: {_began(ramp)} before the switch"
            if t == 0
            else f"{RAMP_REF}: step {step_name(t)} of {n}"
        )
        proposal = goal_proposal(
            case,
            "purity",
            goal,
            which="final",
            source="answer" if sheet else "rule",
            ref=ref,
        )
        return door.write(
            [DoorItem(proposal, slot("distillation", GOAL_SLOTS["final"]["purity"]))],
            **labels,
        )

    if state.get("converged") is not True:
        late = short("the set back to the specifications active before the switch", 1)
        if late is not None:
            ramp.update(
                failed_at=ramp["from"],
                out_of_time=late,
                left_on=None,
                set_back=False,
                left_converged=state.get("converged"),
            )
            return state, runs, True
        undone = door.write([DoorItem(p) for p in undo], **labels)
        wanted = {
            p.object_name[len(case.column) + 1 :] for p in undo if p.value is True
        }
        back = set(active_specs(lookup, case.column))
        if undone.failed or undone.refused or back != wanted:
            ramp.update(
                failed_at=ramp["from"],
                left_on=SET_BACK_LEFT,
                set_back=False,
                left_converged=state.get("converged"),
                set_back_failed=_not_taken(undone, back, wanted),
            )
            return state, runs, True
        state = run_once()
        ramp.update(
            failed_at=ramp["from"],
            left_on="the specifications active before the switch",
            set_back=True,
            left_converged=state.get("converged"),
        )
        return state, runs, True
    ramp["reached"] = ramp["from"]
    ramp.setdefault("halved", [])
    left = int(ramp.get("halvings") or 0) - len(ramp["halved"])
    t_reached, unit = 0.0, 1.0
    set_back_ran = False
    while t_reached < n:
        t_next = min(t_reached + unit, float(n))
        goal = goal_at(t_next)
        late = short(
            f"step {step_name(t_next)} of {n} with the set back it may need", 2
        )
        if late is not None:
            ramp.update(
                out_of_time=late,
                left_on=ramp["reached"],
                set_back=set_back_ran,
                left_converged=state.get("converged"),
            )
            return state, runs, True
        written = write_goal(t_next, goal)
        if written.refused and not written.failed:
            ramp.update(
                failed_at=goal,
                left_on=ramp["reached"],
                set_back=set_back_ran,
                left_converged=state.get("converged"),
                write_refused=[
                    f"{i.proposal.object_name}: {why}" for i, why in written.refused
                ],
            )
            return state, runs, True
        if not written.failed:
            state = run_once()
            if state.get("converged") is True:
                t_reached, set_back_ran = t_next, False
                ramp.update(done=ramp["done"] + 1, reached=goal, position=t_reached)
                continue
        if written.failed:
            ramp["write_failed"] = [x["object_name"] for x in written.failed]
        back = write_goal(t_reached, ramp["reached"])
        if back.failed or back.refused:
            ramp.update(
                failed_at=goal,
                left_on=SET_BACK_LEFT,
                set_back=False,
                left_converged=state.get("converged"),
                set_back_failed=_not_taken(back),
            )
            return state, runs, True
        state = run_once()
        if not written.failed and state.get("converged") is True and left > 0:
            left -= 1
            unit /= 2.0
            ramp["halved"].append({"failed_at": goal, "step": unit})
            set_back_ran = True
            continue
        ramp.update(
            failed_at=goal,
            left_on=ramp["reached"],
            set_back=True,
            left_converged=state.get("converged"),
        )
        return state, runs, True
    return state, runs, False


def run(
    door: Door,
    session: Any,
    lookup: Callable[[str, str], Any],
    case: CaseObjects,
    params: Mapping[str, Any],
    *,
    purity: float | None,
    source: str = "rule",
    ref: str = "",
    purity_ref: str = "product.purity",
    condenser_origin: tuple[str, str] | None = None,
    condenser_call: tuple[str, str | None] | None = None,
    goal_refs: Mapping[str, str] | None = None,
    reset: bool = False,
    half: str = "both",
    round_: int = 0,
    part: str = STEP,
    by: str = "rule",
    call_id: str | None = None,
    log: Callable[[str, dict], None] = lambda e, r: None,
    clock: Callable[[], float] = time.monotonic,
    time_left: Callable[[], float] | None = None,
    product_fraction: Callable[[], float | None] | None = None,
    in_order: bool = False,
    reflux_raise: bool = False,
) -> dict[str, Any]:
    from .stage import LoopStop, stop_on_failed

    if half not in HALVES:
        raise ValueError(f"half {half!r} is not one of {HALVES}")

    labels = {"part": part, "round_": round_, "by": by, "call_id": call_id}

    begun, first_seq = clock(), door.seq + 1
    record: dict[str, Any] = {
        "step": STEP,
        "params": dict(params),
        "result": None,
        "ok": False,
        "seconds": 0.0,
        "error": None,
        "write_seq": None,
    }
    problems = check_params(
        params,
        case=case,
        registry=door.registry,
        defaults=door.defaults,
        purity=purity,
    )
    if problems:
        record["error"] = {"class": "refused", "problems": problems}
        return record
    start, final = _pair(params["start_pair"]), _pair(params["final_pair"])
    assert start is not None and final is not None
    ref = ref or "column step"
    ramp: dict[str, Any] | None = None
    final_began = False
    tried: list[dict[str, Any]] = []
    left_unconverged = False
    switch_wrote = False
    before_final: dict[str, Any] = {}
    raises: list[dict[str, Any]] = []
    raise_ramps: list[dict[str, Any] | None] = []
    try:
        cf = lookup("column_flowsheet", case.column)
        if half == "final":
            before_final = column_state(lookup, case, purity=purity)
            if before_final.get("converged") is not True:
                record["result"] = {
                    "converged": before_final.get("converged"),
                    "active_pair": before_final.get("active_pair"),
                }
                raise LoopStop(FINAL_ON_UNCONVERGED, FINAL_ON_UNCONVERGED_TEXT)
            if purity is not None and "purity" in final and "purity" not in start:
                ramp = plan_ramp(
                    lookup,
                    case,
                    before_final,
                    float(purity),
                    purity_steps(door.defaults),
                    final=final,
                    fraction=product_fraction,
                    halvings=purity_halvings(door.defaults),
                )
            capped = door.write(
                [
                    DoorItem(
                        Proposal(
                            "column_flowsheet",
                            case.column,
                            "MaximumIterations",
                            "put",
                            int(params["iteration_cap"]),
                            "",
                            "repair",
                            ref,
                            "cap",
                        )
                    )
                ],
                held=False,
                **labels,
            )
            stop_on_failed(capped, "column_prepare", "the column's cap")
            every = every_spec(lookup, case.column)
            state: dict[str, Any] = {}
            runs = 0
        else:
            state, runs, every = _start_half(
                session,
                door,
                lookup,
                case,
                params,
                cf,
                start,
                source=source,
                ref=ref,
                condenser_origin=condenser_origin,
                condenser_call=condenser_call,
                goal_refs=goal_refs,
                reset=reset,
                log=log,
                labels=labels,
            )
            record["result"] = {**state, "runs": runs}
        if half == "final" or (
            half == "both" and state["converged"] and final != start
        ):
            final_began = True
            keep = [CONDENSER_TEMPERATURE] if case.partial else []
            before = state if half == "both" else before_final
            if half == "both":
                ramp = (
                    plan_ramp(
                        lookup,
                        case,
                        before,
                        float(purity),
                        purity_steps(door.defaults),
                        final=final,
                        fraction=product_fraction,
                        halvings=purity_halvings(door.defaults),
                    )
                    if purity is not None
                    and "purity" in final
                    and "purity" not in start
                    else None
                )
            later = next_pairs(final, start, case.spec_names) if in_order else []
            first_final = final

            def stop_here() -> NoReturn:
                record["result"] = {**state, "runs": runs, "ramp": ramp}
                if len(tried) > 1 or tried[-1].get("start_set_back"):
                    record["result"]["pairs_tried"] = list(tried)
                if raises:
                    record["result"]["reflux_raises"] = _raises_out(raises, raise_ramps)
                raise LoopStop(RAMP_STOPPED, pairs_text(tried))

            while True:
                ramped = ramp is not None and "skipped" not in ramp
                first = ramp["from"] if ramp is not None and ramped else purity
                read_first = ramped and first != purity
                finals = [
                    goal_proposal(
                        case,
                        "purity",
                        first,
                        which="final",
                        source="rule" if read_first else "answer",
                        ref=(
                            f"{RAMP_REF}: {_began(ramp or {})} before the switch"
                            if read_first
                            else purity_ref
                        ),
                    )
                    for role in final
                    if role == "purity" and role not in start
                ]
                switched = door.write(
                    [
                        DoorItem(p)
                        for p in switch_pair(
                            case.column, final, case.spec_names, keep, every
                        )
                    ]
                    + [
                        DoorItem(p, slot("distillation", GOAL_SLOTS["final"]["purity"]))
                        for p in finals
                    ],
                    **labels,
                )
                wanted = wanted_specs(final, case.spec_names, keep)
                back = set(active_specs(lookup, case.column))
                if switched.failed or switched.refused or back != wanted:
                    switch_wrote = bool(switched.written)
                    not_taken = [
                        (i.proposal.object_name, w) for i, w in switched.refused
                    ]
                    raise LoopStop(
                        "final_pair_switch",
                        "the final pair could not be switched on: active"
                        f" {sorted(back)}, wanted {sorted(wanted)}; failed"
                        f" {[x['object_name'] for x in switched.failed]}, refused"
                        f" {not_taken}",
                    )
                _run(
                    session,
                    door,
                    cf,
                    case.column,
                    round_,
                    part=part,
                    by=by,
                    call_id=call_id,
                )
                state = column_state(lookup, case, purity=purity)
                runs += 1
                stopped = False
                if ramp is not None and ramped:
                    undo = _switch_to(
                        case.column,
                        before.get("active") or [],
                        case.spec_names,
                        keep,
                        every,
                    )
                    state, more, stopped = _ramp_steps(
                        session,
                        door,
                        lookup,
                        case,
                        cf,
                        ramp,
                        state,
                        undo=undo,
                        purity_ref=purity_ref,
                        labels=labels,
                        time_left=time_left,
                    )
                    runs += more
                if not stopped:
                    break
                tried.append({"pair": list(final), "ramp": ramp})
                if later and _goes_on(ramp) and _stands_at_sheet(state):
                    ramp["order_ended"] = ORDER_AT_SHEET
                if not later or not _goes_on(ramp) or "order_ended" in ramp:
                    due = (
                        reflux_raise_goal(
                            door.defaults,
                            params,
                            start,
                            first_final,
                            tried,
                            len(raises),
                        )
                        if reflux_raise
                        and in_order
                        and half == "both"
                        and not later
                        and _goes_on(ramp)
                        and "order_ended" not in ramp
                        else None
                    )
                    if due is None:
                        stop_here()
                    k, n, goal = due
                    named = f"{REFLUX_RAISE_REF} {k} of {n}"
                    need = 2 * clock_write_run_s(door)
                    left = None if time_left is None else float(time_left())
                    if left is not None and left < need:
                        ramp["out_of_time"] = {
                            "before": named,
                            "left_s": round(left, 1),
                            "needed_s": need,
                        }
                        stop_here()
                    raised: dict[str, Any] = {"k": k, "of": n, "value": goal}
                    raises.append(raised)
                    raise_ramps.append(None)
                    tried[-1]["reflux_raise"] = raised
                    on_start = wanted_specs(start, case.spec_names, keep)
                    lifted = door.write(
                        [
                            DoorItem(p)
                            for p in switch_pair(
                                case.column, start, case.spec_names, keep, every
                            )
                        ]
                        + [
                            DoorItem(
                                goal_proposal(
                                    case,
                                    "reflux_ratio",
                                    goal,
                                    which="start",
                                    source="rule",
                                    ref=named,
                                ),
                                slot(
                                    "distillation", GOAL_SLOTS["start"]["reflux_ratio"]
                                ),
                            )
                        ],
                        **labels,
                    )
                    back = set(active_specs(lookup, case.column))
                    if lifted.failed or lifted.refused or back != on_start:
                        raised.update(
                            took=False,
                            why=_not_taken(lifted, back, on_start),
                            converged=None,
                        )
                        left_unconverged = True
                        stop_here()
                    _run(
                        session,
                        door,
                        cf,
                        case.column,
                        round_,
                        part=part,
                        by=by,
                        call_id=call_id,
                    )
                    runs += 1
                    state = column_state(lookup, case, purity=purity)
                    raised.update(took=True, converged=state.get("converged") is True)
                    if not raised["converged"]:
                        left_unconverged = True
                        stop_here()
                    before, final, ramp = state, first_final, None
                    ramp = plan_ramp(
                        lookup,
                        case,
                        before,
                        float(purity),
                        purity_steps(door.defaults),
                        final=final,
                        fraction=product_fraction,
                        halvings=purity_halvings(door.defaults),
                    )
                    raise_ramps[-1] = ramp
                    continue
                on_start = wanted_specs(start, case.spec_names, keep)
                there = (
                    set(active_specs(lookup, case.column)) == on_start
                    and ramp.get("left_converged") is True
                )
                need = (1 if there else 2) * clock_write_run_s(door)
                left = None if time_left is None else float(time_left())
                if left is not None and left < need:
                    ramp["out_of_time"] = {
                        "before": "the next pair of the order",
                        "left_s": round(left, 1),
                        "needed_s": need,
                    }
                    stop_here()
                if there:
                    tried[-1]["start_set_back"] = {
                        "took": True,
                        "converged": True,
                        "run": False,
                    }
                else:
                    to_start = door.write(
                        [
                            DoorItem(p)
                            for p in switch_pair(
                                case.column, start, case.spec_names, keep, every
                            )
                        ],
                        **labels,
                    )
                    back = set(active_specs(lookup, case.column))
                    if to_start.failed or to_start.refused or back != on_start:
                        tried[-1]["start_set_back"] = {
                            "took": False,
                            "why": _not_taken(to_start, back, on_start),
                        }
                        left_unconverged = True
                        stop_here()
                    _run(
                        session,
                        door,
                        cf,
                        case.column,
                        round_,
                        part=part,
                        by=by,
                        call_id=call_id,
                    )
                    runs += 1
                    state = column_state(lookup, case, purity=purity)
                    converged = state.get("converged") is True
                    tried[-1]["start_set_back"] = {
                        "took": True,
                        "converged": converged,
                        "run": True,
                    }
                    if not converged:
                        left_unconverged = True
                        stop_here()
                before, final, ramp = state, later.pop(0), None
                ramp = plan_ramp(
                    lookup,
                    case,
                    before,
                    float(purity),
                    purity_steps(door.defaults),
                    final=final,
                    fraction=product_fraction,
                    halvings=purity_halvings(door.defaults),
                )
            if tried:
                state["pairs_tried"] = [*tried, {"pair": list(final), "ramp": ramp}]
            if ramp is not None:
                state["ramp"] = ramp
            if raises:
                state["reflux_raises"] = _raises_out(raises, raise_ramps)
        elif half == "both" and not state["converged"]:
            state["final_half"] = FINAL_NOT_RUN
        state["runs"] = runs
        record.update(result=state, ok=bool(state["converged"]))
    except LoopStop as stop:
        record["error"] = {"class": "stop", "code": stop.code, "problems": [str(stop)]}
        if stop.code == FINAL_ON_UNCONVERGED:
            record["error"].update({"class": "refused", "case_changed": False})
        elif stop.code == "final_pair_switch" and switch_wrote:
            record["error"]["case_changed"] = True
        elif stop.code == RAMP_STOPPED and (
            left_unconverged
            or (
                ramp is not None
                and (
                    ramp.get("left_converged") is not True
                    or ramp.get("set_back_failed")
                )
            )
        ):
            record["error"]["case_changed"] = True
    except SessionError as error:
        record["error"] = {
            "class": type(error).__name__,
            "text": str(error),
            "fatal": True,
        }
    except Exception as error:  # noqa: BLE001 - a COM error, a refused call: recorded
        record["error"] = {
            "class": type(error).__name__,
            "text": str(error),
            "fatal": False,
        }
    if half == "both" and record["error"] is not None and not final_began:
        record["result"] = {
            **(record["result"] or {}),
            "final_half": FINAL_NOT_RUN_STOP,
        }
    if record["error"] is not None and ramp is not None:
        record["result"] = {**(record["result"] or {}), "ramp": ramp}
    if any("start_set_back" in t for t in tried) and "pairs_tried" not in (
        record["result"] or {}
    ):
        began = tried[-1]["pair"] != list(final) or (
            (tried[-1].get("reflux_raise") or {}).get("converged") is True
        )
        now = [{"pair": list(final)}] if began else []
        record["result"] = {
            **(record["result"] or {}),
            "pairs_tried": [*tried, *now],
        }
    if raises and "reflux_raises" not in (record["result"] or {}):
        record["result"] = {
            **(record["result"] or {}),
            "reflux_raises": _raises_out(raises, raise_ramps),
        }
    skipped = not_written_by_final(params) if half == "final" else None
    if skipped is not None:
        record["result"] = {**(record["result"] or {}), "not_written": skipped}
    record["seconds"] = round(clock() - begun, 3)
    last_seq = door.seq
    record["write_seq"] = [first_seq, last_seq] if last_seq >= first_seq else None
    log(
        "column_step",
        {
            **{k: record[k] for k in ("ok", "seconds", "error", "write_seq")},
            "half": half,
            "not_written": skipped["names"] if skipped else None,
            "final_half": (record["result"] or {}).get("final_half"),
        },
    )
    return record
