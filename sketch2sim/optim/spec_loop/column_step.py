"""The column step (``STRUCTURE.md`` section 8; ``BRIEF_B-S1_builder.md`` task 8).

One distillation column of the case, from its start to its final specification pair, in
the call order of the stage's own code (:func:`.stage.prepare_column`,
:func:`.stage.start_column`, :func:`.loop.switch_pair`) and through the door
(:class:`.writer.Door`) for every write and every run.

Inputs from files (the caller's): the column, its stage count and its specifications
from the D0 record (:class:`.case.CaseObjects`); the purity from the user sheet.
The agent chooses (``params``, checked by :func:`check_params` before any call):
``start_pair`` and ``final_pair`` (each one of ``templates.SPEC_PAIRS``), ``start_goals``
(one value per role of the start pair, in its slot's unit), ``condenser_temperature_C``
(a partial condenser only; optional) and ``iteration_cap`` (within the rows
``COLUMN-CAP-MIN`` and ``COLUMN-CAP-MAX``; on a tall column ``COLUMN-CAP-START`` is the
upper end: :func:`cap_top`). :func:`fallback_params` is the labelled rule
(origin ``rule``): the pairs of the stage, the start goals of ``templates.start_pair``
with ``case_basis.default_reflux``, the start cap. The builder's free round gives the
same parameters in a flat form of scalars (:func:`from_flat`; :func:`flat_help` is what
its prompt shows of them).

What the code does: with the solver free, the cap and a total condenser's type, and a
partial condenser's temperature specification when it is missing; every specification
off and read back; under one hold, the start pair on, every other specification off, and
the start goals; then the column's ``Run`` (through the door's block). When it has
solved and the final pair differs: under one hold, the final pair on with the goals that
the start pair did not carry, then a second run. Where the final pair takes the purity
and the column stands converged, the switch is the ramp's first step (amendment 80,
80.3, item 3): the purity goal is where the ramp starts (below), at best the purity
that the column reads, so the switch does not move the column; then the goal moves to
the sheet's purity in the steps of the row
``COLUMN-PURITY-STEPS``, each run from the last converged state (:func:`ramp_goals`). A
step that does not converge writes the last converged goal back and runs once more;
while halvings of the row ``COLUMN-PURITY-HALVINGS`` are left, the step is tried again
at half its size in the ramp's own measure, and after a halved step converges the ramp
goes on in steps of that size (amendment 89, 89.3, item 3); a step of the last halved
size that does not converge stops the half under :data:`RAMP_STOPPED`, with how far it
got and whether that run converged (``ramp.left_converged``); where it did not, the
stop says ``case_changed``. A rule's call (``in_order``) does not end there, unless
the set back left the column converged on a pair that holds the purity at the sheet's
goal (:data:`ORDER_AT_SHEET`): it sets the column back on the start pair, runs it, and
takes the next purity pair of the brief's order whose goal beside the purity the start
pair holds (:func:`next_pairs`),
until a pair's ramp reaches the sheet's purity or the last pair's stops; the result
names each pair tried under ``pairs_tried`` (amendment 89, 89.3, item 4). A
builder's call keeps the pair it names.
A rule's call of half ``both`` that asks for it (``reflux_raise``: the stage's own call
in part ``column``) raises the reflux ratio itself where the order has no pair left
(FIX-D0E's reflux raise, on Haochen's approval of 6 December 2026): where its start pair
holds the reflux ratio, its first purity pair is purity with the reflux ratio, that
pair's first ramp went up and its last ramp's switch converged, the last ramp's stop
lets the order go on, and the time left holds two writes and two runs, raise k puts the
start pair on again with the reflux ratio's goal at its start goal times the row
``COLUMN-REFLUX-RAISE`` to the power k (inside the slot's range; nothing read from the
column, no distillate rate written), runs it, and ramps the purity goal with the
reflux ratio held once more, from the purity that the column then reads; up to the row
``COLUMN-REFLUX-RAISES`` times (:func:`reflux_raise_goal`). A raise that does not take
or does not converge stops the call with ``case_changed``; with no raise left the call
stops as before. The result names each raise under ``reflux_raises``.
The ramp starts from the purity specification's read where that read is a fraction that
agrees with the product stream's fraction of the component, or where that fraction is
not known; else from the stream's fraction; where neither is known the half stops as
:data:`RAMP_NO_START`. A call of the final half on a column that has not converged is
refused as :data:`FINAL_ON_UNCONVERGED`, before any write; on a column that already
stands on the call's own final pair with the purity at the sheet's goal it makes no
step (``ramp.skipped``). Amendment 85, 85.3, (r1) to (r3). On another pair that holds
the purity at the sheet's goal the ramp starts from that goal (``from_source``
``goal``), so that a switch that does not converge is set back on the specifications
and the goal that stood, where the column's own test holds (amendment 99, 99.3, item 1;
its review, must-fix 1). A switch that does not take after some of its writes says
``case_changed`` (the review of 89.3, item 4, should-fix 1).

The record (``STRUCTURE.md`` 4.6, without the caller's ``n``, ``round``, ``by`` and
``call_id``): ``step``, ``params``, ``result`` (``converged``, ``degrees_of_freedom``,
``active``, ``errors``, ``products_known``, ``active_pair``, ``final_pair_active``, on
the final pair ``purity_goal`` and ``purity_goal_is_sheet``, and ``runs``, with
``ramp`` where the switch took the purity; :func:`column_state`, which is also the
column part's pass test's read),
``ok``, ``seconds``, ``error``
(``refused`` with its problems and no call made; ``stop`` with its code; or the class
and text of an error, ``fatal`` for a session error), ``write_seq`` (the first and the
last write-log line of the step).
"""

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
"""The step in one call (the short order) or in two halves (the long order, parts
``column_start`` and ``column_final`` of ``STRUCTURE.md`` 6.1; section 8)."""
PARAM_KEYS = (
    "start_pair",
    "final_pair",
    "start_goals",
    "condenser_temperature_C",
    "iteration_cap",
)
GOAL_SLOTS = {
    # the template's slot that carries each role's goal, as a start or a final goal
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
"""The deadline of one ``Run`` of the column (as ``loop.COLUMN_RUN_S``); while a Recycle
iterates, at least the door's raised deadline (:func:`own_deadline_s`)."""


def own_deadline_s(fixed: float, door: Any) -> float:
    """The session's deadline around one of the column step's own blocks (``fixed``: a
    run, :data:`RUN_S`; the reset, ``stage.COLUMN_S``): while a Recycle iterates, the
    larger of ``fixed`` and the release deadline that the stage has raised on the door
    (``door.loop_deadline_s``; amendment 87, 87.3; amendment 85, 85.4, item 3), since
    HYSYS may answer the call only once the Recycle's passes have run, and a session's
    deadline around a block outlasts no release inside it; else ``fixed``."""
    raised = getattr(door, "loop_deadline_s", None)
    if isinstance(raised, (int, float)) and math.isfinite(raised) and raised > fixed:
        return float(raised)
    return fixed


def clock_write_run_s(door: Any) -> float:
    """One write of the door and one run of the column as the step's own clock checks
    count them: the door's own release deadline (``door.own_release_deadline_s`` while the
    stage raises it, ``stage.LoopDeadline``; else ``door.release_deadline_s``), its
    read-backs and :data:`RUN_S`, not the raised deadline (the review of 87.3, must-fix 1),
    as the round's clock checks count the door's own deadline. A stated limit: after the
    first close a write or a run may take up to the raised deadline, past the free rounds'
    deadline and into the end reserve, so that the wall may end the run (exit 11) where a
    cut at the door's own deadline ended it unsolved."""
    own = getattr(door, "own_release_deadline_s", None)
    number = isinstance(own, (int, float)) and not isinstance(own, bool)
    release = float(own) if number and math.isfinite(own) else door.release_deadline_s
    return float(release) + float(door.read_back_s) + RUN_S


def cap_top(defaults: Mapping[str, Any], stages: Any = None) -> int:
    """The upper end of a column's iteration cap (``iteration_cap``): the row
    ``COLUMN-CAP-MAX``; on a tall column, one whose tray count in the D0 record
    (``stages``; None: not known) is above the row ``COLUMN-STAGES-MAX``, the row
    ``COLUMN-CAP-START`` (FIX-D0E's tall column): on very many stages one solve at a
    higher cap can outlast the deadline of one ``Run`` (:data:`RUN_S`), whose timeout
    ends the session, and the start cap keeps a solve that does not converge short."""
    tall = stages is not None and float(stages) > defaults["COLUMN-STAGES-MAX"].value
    return int(defaults["COLUMN-CAP-START" if tall else "COLUMN-CAP-MAX"].value)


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
    """The goal of one role of a pair on the column's specification of that role."""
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
    stages: Any = None,
) -> list[str]:
    """The problems of the agent's parameters (empty: the step may run). ``column``, the
    name that the prompt shows beside the parameters (:func:`flat_help`), may come back:
    it must name this step's column, and the step does not use it (amendment 51, 51.9,
    item 2: round 3's refused try in the rerun of NG1 (a)). ``stages``, the column's
    tray count in the D0 record, sets the upper end of ``iteration_cap``
    (:func:`cap_top`)."""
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
    lo, hi = defaults["COLUMN-CAP-MIN"].value, cap_top(defaults, stages)
    if not isinstance(cap, int) or isinstance(cap, bool) or not lo <= cap <= hi:
        problems.append(f"iteration_cap is a whole number in [{lo:g}, {hi:g}]")
    return problems


FLAT_GOAL = "start_goal_"
"""The prefix of a start goal in the builder's flat form: ``start_goal_<role>``."""


def from_flat(params: Mapping[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """The step's parameters from the builder's flat form, with the problems of the
    conversion. A free round's ``params`` hold scalars only (``free_rounds.ANSWER_SCHEMA``):
    ``start_pair`` and ``final_pair`` as the two roles joined by ``+``
    (``"reflux_ratio+distillate_rate"``), one ``start_goal_<role>`` for each role of the
    start pair, ``condenser_temperature_C`` and ``iteration_cap`` as they are (a whole
    number written ``60.0`` is 60). A parameter already in the step's form is kept as it
    is; any other name is kept, so that :func:`check_params` names it."""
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


def flat_help(
    case: CaseObjects, defaults: Mapping[str, Any], *, stages: Any = None
) -> dict[str, Any]:
    """What the builder's prompt shows of this step's flat parameters
    (:func:`from_flat`) for this column: the pairs its specifications allow, each start
    goal's unit and range, the cap's range (by ``stages``, the column's tray count in
    the D0 record: :func:`cap_top`), and a partial condenser's temperature."""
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
    lo, hi = defaults["COLUMN-CAP-MIN"].value, cap_top(defaults, stages)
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
    """The labelled rule (origin ``rule``): the stage's pairs, the start goals of
    ``templates.start_pair`` (D = F z / x_D; the reflux ratio by
    ``case_basis.default_reflux``), the start cap, an answered condenser temperature.
    ``goals``, when given, is the start that the stage's rule for a product at the bottom
    gave (``start_rule.bottom_start``, H6), keyed as ``templates.start_pair`` keys its
    own (``reflux_ratio``, ``distillate_kgmole_h``): the start goals are then its values,
    and ``templates.start_pair`` is not called."""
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
    """The step's ``result`` reads, each through a verified member: ``CfsConverged``,
    ``DegreesOfFreedom``, ``ActiveSpecifications.Names``, each active specification's
    ``ErrorValue``, and ``IsKnown`` of each product's temperature."""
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
    """The pass test's reads of the column part (``STRUCTURE.md`` 6.1, part 7): those of
    :func:`read_column`, with ``active_pair`` (the pair of ``templates.SPEC_PAIRS`` whose
    specifications, with a partial condenser's temperature, are exactly the active ones;
    else None) and ``final_pair_active`` (that pair holds the purity). A column that
    cannot be reached reads as unread, with the error. Given the sheet's ``purity``, and
    with the final pair active, also the purity specification's goal (``purity_goal``,
    None where it cannot be read) and whether it is the sheet's
    (``purity_goal_is_sheet``, within the door's read-back tolerance; None where the goal
    is unread): a ramp of the purity goal that stopped leaves the column converged on
    the final pair short of the sheet's purity (amendment 80, 80.3, item 3), and the
    pass tests read it."""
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
    """The purity specification's goal (``column_specification.GoalValue.get``); None
    when it raises (``GoalValue.get.2``: while the spec is empty or the column unsolved)
    or reads HYSYS's unknown."""
    try:
        spec = lookup("column_specification", _purity_spec(case))
        value = float(spec.GoalValue)
    except Exception:  # noqa: BLE001 - not known
        return None
    return None if not math.isfinite(value) or value == -32767.0 else value


def _purity_spec(case: CaseObjects) -> str:
    return f"{case.column}/{case.spec_names['purity']}"


def _read_goal(lookup: Callable[[str, str], Any], spec: str, unit: str) -> float | None:
    """A specification's goal through ``Goal`` (``column_specification.Goal.get``, then
    ``real_variable.GetValue``); None when it raises or reads HYSYS's unknown."""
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
    """The step up to its first run, on the start pair (halves ``both`` and
    ``start``): the column prepared, the start goals, the start pair on, one run.
    Returns the column's state, the runs made (1) and every specification of the
    column."""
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
        # keep_hysys_default (STRUCTURE.md section 8): HYSYS's own goal, read and
        # logged; a goal it does not know is a named stop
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
        # the fill's model estimate goes under the fill's call, the one call under
        # which the door takes that llm value (amendment 26, 26.5, item 6 (a))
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
"""The values of a call that the step's final half does not write: it runs the column
from where it stands (:func:`run`, ``half`` ``final``)."""
FINAL_HALF_WRITES = (
    "the final half writes only the call's cap, the switch to the final pair and the"
    " purity goal (from where the ramp starts, in steps to the sheet's), and"
    " runs the column from where it stands: these values of the call were not written"
)


def not_written_by_final(params: Mapping[str, Any]) -> dict[str, Any] | None:
    """The values of a call that the final half does not write, by name, with why
    (:data:`FINAL_HALF_WRITES`); None when the call gives none of them. The step's
    result carries it as ``not_written``, so that the builder sees that such a call
    moves only the pair and the cap (request 13, item (3); amendment 80, 80.3, item
    2): in the third try 37 calls gave start goals and a condenser temperature that
    this half never wrote."""
    names = [
        name
        for name in NOT_WRITTEN_BY_FINAL
        if params.get(name) is not None and params.get(name) not in ({}, [], "")
    ]
    return {"names": names, "why": FINAL_HALF_WRITES} if names else None


# -- the ramp of the purity goal (amendment 80, 80.3, item 3) ------------------------------

RAMP_STOPPED = "purity_ramp_stopped"
"""The true name of a switch to the final pair whose ramp of the purity goal stopped
where the switch or a step did not converge (amendment 80, 80.3, item 3); the result's
``ramp`` says how far it got, what the column was set back on and whether it converged
there (``left_converged``)."""
FINAL_NOT_RUN = "not run: the start half did not converge"
"""The result's ``final_half`` where a call of ``both`` stopped after its start half,
which did not converge (amendment 82, 82.4, item 8)."""
FINAL_NOT_RUN_STOP = "not run: the start half stopped"
"""The result's ``final_half`` where the start half of a call of ``both`` stopped by
name or failed (the review of 82.4, (p4) to (p7), should-fix 3)."""
RAMP_REF = "purity ramp"
"""The reference of the ramp's goals that are not the sheet's purity (source ``rule``)."""
FINAL_ON_UNCONVERGED = "final_half_on_unconverged_column"
"""The true name of a call of the final half on a column that has not converged: refused
before any write, the call told to run both halves (amendment 85, 85.3, (r1))."""
FINAL_ON_UNCONVERGED_TEXT = (
    "the column has not converged, and the final half switches a converged column only:"
    " call both halves (half both), which put the column on the start pair and its goals"
    " first"
)
RAMP_NO_START = "purity_ramp_no_start"
"""The true name of a ramp with no start: neither the purity specification's read nor
the product stream's fraction of the product's component is known (amendment 85, 85.3,
(r2)); the ramp is never skipped silently."""
RAMP_AT_SHEET = "the column holds the final pair at the sheet's purity already"
"""The ramp's ``skipped`` where the final half finds the column on the call's own final
pair with the sheet's purity as its goal, within the pass test's tolerance: no step
(85.3, (r3); amendment 99, 99.3, item 1)."""


def _began(ramp: Mapping[str, Any]) -> str:
    """What the ramp started from, in the reference of its first goal."""
    if ramp.get("from_source") == "stream":
        return "the product stream's fraction"
    if ramp.get("from_source") == "goal":
        return "the purity goal that stood"
    return "the purity read"


def ramp_goals(start: float, target: float, steps: int) -> list[float]:
    """The purity goals of the ramp after the switch, in order: from ``start``, where
    the ramp starts (the switch's own goal, not in the list), to
    ``target``, the sheet's purity (the last, exactly), in ``steps`` steps: geometric in
    the impurity (one minus the purity) where both impurities lie inside (0, 1), else
    even in the purity. Empty where the two are the same; ``steps`` below 1 is
    :class:`ValueError`. General for any column and any purity goal."""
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
    """The ramp's own measure (:func:`ramp_goals`), as a pair of maps: a purity to the
    measure and back. The logarithm of the impurity (one minus the purity) where both
    impurities lie inside (0, 1), else the purity itself. Its steps are even in it, and
    a halved step is half a step in it (amendment 89, 89.3, item 3)."""
    a, b = 1.0 - float(start), 1.0 - float(target)
    if 0.0 < a < 1.0 and 0.0 < b < 1.0:
        return (lambda p: math.log(1.0 - p)), (lambda x: 1.0 - math.exp(x))
    return (lambda p: float(p)), (lambda x: float(x))


def read_purity(
    lookup: Callable[[str, str], Any], case: CaseObjects
) -> tuple[float | None, str | None]:
    """The purity that the column reads now, on its purity specification
    (``column_specification.CurrentValue.get``, verified), with no reason; or None with
    the reason where the read raises (``CurrentValue.get.2``: while the specification is
    empty or the column unsolved) or gives no fraction inside (0, 1]."""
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
    """The product stream's fraction of the product's component through ``fraction``
    (its reader), with no reason; or None with the reason where there is no reader, the
    read raises, or it gives no fraction inside (0, 1]."""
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
    """Whether two purities agree within the pass test's tolerance (that of
    :func:`column_state`'s ``purity_goal_is_sheet``)."""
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
    """The ramp of a switch to a final pair that takes the purity: ``from`` (the switch's
    goal), ``target`` (the sheet's purity), ``goals`` (:func:`ramp_goals`) and
    ``steps`` (how many), ``done`` 0 and ``reached`` None until the switch converges,
    ``halvings`` (how many times its step may halve; the row
    ``COLUMN-PURITY-HALVINGS``) and ``halved`` (each halving made, none yet).
    ``from`` is the purity specification's read (``from_source`` ``specification``)
    where the read is a fraction inside (0, 1] and, where the product stream's fraction
    of the component is known (``fraction``, its reader), agrees with it within the
    pass test's tolerance; else it is the stream's fraction (``stream``); both reads
    stand beside it (``read``, ``stream_fraction``; amendment 85, 85.3, (r2)). Where
    neither is known, the half stops as :data:`RAMP_NO_START`: the ramp is never skipped
    silently. It is planned on a converged column only (``before``, its state):
    :func:`run` refuses the final half on one that has not converged
    (:data:`FINAL_ON_UNCONVERGED`, 85.3, (r1)), and half ``both`` switches only once
    its start half has converged. Where the column already stands on the call's own
    final pair ``final`` (its ``active_pair``, with ``final_pair_active``) with the
    sheet's purity as its goal, within that tolerance, ``skipped`` says so and no step
    is made (85.3, (r3)); the half then writes that pair at the sheet's goal and runs
    once. Where it stands on another pair that holds the purity at the sheet's goal,
    the ramp is planned (amendment 99, 99.3, item 1), from that goal, the sheet's
    purity (``from_source`` ``goal``; both reads stand beside it), not from the read:
    a switch that does not converge is set back on the specifications active before
    it, and the goal that stood stays the purity's, so that the column's own test
    holds there again (the review of 99.3, item 1, must-fix 1: a read within HYSYS's
    tolerance of its goal may lie outside the pass test's)."""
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
        # on another purity pair at the sheet's goal: the switch keeps that goal, so
        # that its set back leaves the column as it stood (the review of 99.3, M1)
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
        # the registry verifies CurrentValue.get on an active specification only (P9);
        # on the start pair the purity specification is inactive, so the reading says
        # which it was (the review of b-s1-ramp, finding 4)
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
    """The stop's words: how far the ramp got, why it stopped, and where the column
    stands."""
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
    """The purity pairs after ``final`` in the order of ``templates.SPEC_PAIRS`` (the
    order in which the brief's step 7 switches them) that a rule's call takes, one
    after another, where the ramp on a pair stops short of the sheet's purity
    (amendment 89, 89.3, item 4): each pair whose goal beside the purity the rule
    knows, a goal of the start pair ``start``, and whose specifications the column has
    (``spec_names``). Purity with recovery joins the order only once the read of its
    goal on the converged column is verified by B-S1's own rule; until then it is left
    out, as a pair whose goal the start pair does not hold."""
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
    """Whether a ramp that stopped lets the order take its next pair (89.3, item 4): it
    stopped on a switch or a step that did not converge, after its halvings; not where
    the clock, the door's refusal or failed write of a goal, or a set back that did not
    take stopped it. Where its set back left the column unconverged, the set back on
    the start pair that follows decides."""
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
"""The ramp's ``order_ended`` where a rule's call ends its order on a column that its
ramp's set back left so (:func:`_stands_at_sheet`; the review of amendment 99, 99.3,
item 1, should-fix 3)."""


def _stands_at_sheet(state: Mapping[str, Any]) -> bool:
    """Whether the column stands converged on a pair that holds the purity, with the
    sheet's purity as its goal (:func:`column_state`), as the set back of a switch that
    did not converge leaves it where the call began there: a rule's call then ends its
    order, since a move to the start pair may leave a passing column unconverged (the
    review of amendment 99, 99.3, item 1, should-fix 3)."""
    return (
        state.get("converged") is True
        and state.get("final_pair_active") is True
        and state.get("purity_goal_is_sheet") is True
    )


def pairs_text(tried: Sequence[Mapping[str, Any]]) -> str:
    """The stop's words where the order took more than one pair, or tried to (89.3,
    item 4): each pair tried, how far its ramp got (:func:`ramp_text`) and, after it,
    the set back on the start pair or the raise of the reflux ratio
    (:func:`raise_text`); one pair alone keeps :func:`ramp_text`'s words."""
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
"""The ``ref`` of a raise's goal of the reflux ratio: ``reflux raise k of n``
(:func:`run`, ``reflux_raise``)."""
RAISE_RAMP_KEYS = ("from", "target", "steps", "done", "position", "reached")
"""What ``reflux_raises`` keeps of the ramp that followed a raise: how far it got."""


def reflux_raise_goal(
    defaults: Mapping[str, Any],
    params: Mapping[str, Any],
    start: Sequence[str],
    first_final: Sequence[str],
    tried: Sequence[Mapping[str, Any]],
    made: int,
) -> tuple[int, int, float] | None:
    """The next raise of the reflux ratio of a rule's call whose order has no pair left
    and whose last ramp's stop lets it go on (:func:`run`, ``reflux_raise``; the caller
    checks those): ``(k, n, goal)``, raise k of the row ``COLUMN-REFLUX-RAISES`` (n),
    with the goal the start goal of the reflux ratio times the row
    ``COLUMN-REFLUX-RAISE`` to the power k. None where no raise is due: the start pair
    ``start`` does not hold the reflux ratio, or the call's first purity pair
    ``first_final`` is not purity with the reflux ratio; the call's first ramp (that of
    ``tried[0]``) did not go up, or the last ramp on purity with the reflux ratio has
    no converged switch; ``made`` raises leave none; the goal lies outside the range of
    the slot ``start_reflux_ratio``. Reads the rows only where the pairs and the ramps
    let a raise come."""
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
    """A raise's words in the stop's (:func:`pairs_text`)."""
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
    """``reflux_raises``: each raise with how far the ramp that followed it got (None
    where none was planned)."""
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
    """IsActive writes that leave exactly ``active`` on (as :func:`.loop.switch_pair`
    does for a pair): the way back to the specifications that stood before a switch."""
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
"""``left_on`` where a set back's write failed or was refused, or the specifications
that it left active are not the ones before the switch: nothing is run after it."""


def _not_taken(
    written: Any, back: set[str] | None = None, wanted: set[str] | None = None
) -> str:
    """Why a set back did not take, for ``set_back_failed``: its failed and refused
    writes, and the active specifications read against the wanted ones."""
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
    """The ramp after its switch (:func:`run`). Where the switch converged, each goal of
    ``ramp["goals"]`` is written and run from the last converged state. Where the switch
    or a step does not converge, or a step's write fails, the column is set back on its
    last converged state (the specifications active before the switch, ``undo``; else
    the last converged goal) and run once more, and the ramp stops; ``left_converged``
    says whether that run converged. Where the set back does not take, no run follows
    (``set_back_failed``); a step that the door refuses is not written and needs no set
    back (``write_refused``). Each write and run
    of the ramp is made only where ``time_left`` (the seconds before the free rounds'
    deadline; None: no clock) holds its deadlines (one write of the door and one run,
    for a step with the set back it may need), since the stage's count of a call's
    deadlines holds the switch alone (``stage.column_call_s``); else the ramp stops
    there, with ``out_of_time``. Returns the column's state, the runs made here and
    whether the ramp stopped; ``ramp`` gains ``done``, ``reached`` and, on a stop,
    ``failed_at``, ``left_on``, ``set_back``, ``left_converged`` and, where the clock
    stopped it, ``out_of_time``.

    The halved step (amendment 89, 89.3, item 3): where a step's run does not converge
    and the set back on the last converged goal converges, the step is tried again at
    half its size in the ramp's own measure (:func:`ramp_measure`), while
    ``ramp["halvings"]`` are left, counted over the whole ramp; each is listed under
    ``halved`` (the goal that failed and the size that followed, in planned steps).
    After a halved step converges the ramp goes on in steps of that size; the last step
    lands on the sheet's purity exactly, and a step on a whole planned step takes the
    planned goal. So the stop comes only where a step of the last halved size does not
    converge (or a write fails, a set back does not take or does not converge, or the
    clock stops it), and a ramp makes at most ``steps`` times two to ``halvings``
    converged steps. ``position`` says how far it got, in planned steps."""
    runs = 0
    target = ramp["target"]
    n = len(ramp["goals"])
    to_measure, to_purity = ramp_measure(ramp["from"], target)
    x_from = to_measure(ramp["from"])
    size = (to_measure(target) - x_from) / n if n else 0.0
    # one write of the door (its release and read-backs) and one run of the column, at
    # the door's own deadlines (clock_write_run_s)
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
        # the goal at position t, in planned steps: the planned goal on a whole step,
        # the sheet's purity at the end, else the point between in the ramp's measure
        if t >= n:
            return float(target)
        if float(t).is_integer():
            return ramp["from"] if t == 0 else ramp["goals"][int(t) - 1]
        return to_purity(x_from + t * size)

    def step_name(t: float) -> str:
        return f"{int(t)}" if float(t).is_integer() else f"{t:g}"

    def write_goal(t: float, goal: float) -> Any:
        # the goal at position t: 0 is the switch's (the ramp's start), n the sheet's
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
        # the switch itself did not converge: back to what stood before it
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
            # the set back did not take: nothing is run on what it left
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
    # a halving's set back, written and run, since the last converged step: a stop
    # after it says that the column was set back (the review of 89.3, item 3, nit 4)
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
            # the door refused the step's goal before writing it: the column still
            # stands on the last converged goal, so nothing more is set back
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
        back = write_goal(t_reached, ramp["reached"])  # the last converged goal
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
            # the halved step (89.3, item 3): the same step again at half its size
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
    stages: Any = None,
) -> dict[str, Any]:
    """The step (see the module's text); returns its record. ``source`` and ``ref`` are
    the origin of the step's own values: ``rule`` by default (a call by the rule or the
    fixed menu, with no call id), or ``llm`` with the builder's call id as ``ref`` and
    ``call_id`` (the door refuses an llm value under any other ref: amendment 26, 26.5,
    item 6 (a)). ``condenser_origin`` is the
    (source, ref) of ``condenser_temperature_C`` when it came from elsewhere than the
    step's own ``source`` (the user sheet's answer or the model's estimate in round 0's
    fill), and ``condenser_call`` the (by, call id) that its write names when that call
    is not the step's caller (the fill's model call for its own estimate: the door takes
    an llm value only under its own call); ``goal_refs``
    gives a start goal's own ``ref`` by its role (the rule that made it); ``reset``
    resets the column through the door's block before the start pair (the stage's
    call after round 0: review 3, should-fix 8 (c)). ``part``, ``round_``, ``by`` and
    ``call_id`` label every write and call of the step in the write log: who called it
    (the rule, the fixed menu or the builder's call; review T9-r, finding 5).

    ``half`` (:data:`HALVES`): ``both``, the step in one call (the short order);
    ``start``, the start pair and one run, never the switch (part ``column_start`` of
    the long order); ``final``, on the column as part ``column_start`` left it: the
    call's cap with the solver free, the switch to the final pair with its purity goal,
    then the ramp's steps to the sheet's purity, each with one run (part
    ``column_final``; the module's text); no reset and no start goal written again, and
    its result names under ``not_written`` the values of the call that it did not write
    (:func:`not_written_by_final`), whether the half converged or stopped. Half ``both``
    switches with the same ramp once its start half has converged. ``time_left`` gives
    the seconds left before the caller's deadline, which each write and run of the ramp
    after the switch must hold (the free rounds' deadline; None: no clock).
    ``product_fraction`` reads the product stream's fraction of the product's component,
    where the ramp may start (:func:`plan_ramp`). ``in_order`` (a rule's call: the
    stage gives it to its own calls and the fixed menu's) takes the purity pairs in
    the brief's order where the ramp stops short of the sheet's purity
    (:func:`next_pairs`; ``result.pairs_tried``; amendment 89, 89.3, item 4).
    ``reflux_raise`` (the stage gives it to its own call in part ``column``) lets such a
    call of half ``both`` raise the reflux ratio once the order has no pair left
    (:func:`reflux_raise_goal`; ``result.reflux_raises``; the module's text); without
    ``in_order``, or in another half, it makes no raise. ``stages``, the column's tray
    count in the D0 record, sets the upper end of the call's ``iteration_cap``
    (:func:`cap_top`; :func:`check_params`).
    A call of the final half on a column
    that has not converged is refused as :data:`FINAL_ON_UNCONVERGED` before any write;
    a stop of the ramp whose set back did not converge says ``case_changed``, so that
    the free round resets the case to the part's checkpoint (amendment 85, 85.3, (r1)),
    and so does a switch to a final pair that did not take after some of its writes
    (the review of 89.3, item 4, should-fix 1).
    ``result.runs`` counts this call's runs. Another value raises :class:`ValueError`
    before any call."""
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
        stages=stages,
    )
    if problems:
        record["error"] = {"class": "refused", "problems": problems}
        return record
    start, final = _pair(params["start_pair"]), _pair(params["final_pair"])
    assert start is not None and final is not None  # checked above
    ref = ref or "column step"
    ramp: dict[str, Any] | None = None
    final_began = False
    # the pairs whose ramp stopped, and whether the set back on the start pair left
    # the column unconverged (89.3, item 4)
    tried: list[dict[str, Any]] = []
    left_unconverged = False
    # a switch to a final pair that did not take but wrote some of its items: the stop
    # says case_changed (the review of 89.3, item 4, should-fix 1)
    switch_wrote = False
    before_final: dict[str, Any] = {}
    # the raises of the reflux ratio once the order has no pair left (FIX-D0E's reflux
    # raise), and the ramp that followed each (None until it is planned)
    raises: list[dict[str, Any]] = []
    raise_ramps: list[dict[str, Any] | None] = []
    try:
        cf = lookup("column_flowsheet", case.column)
        if half == "final":
            # the final half switches a converged column only: on one that has not
            # converged the call is refused by its name before any write, and told to
            # run both halves (amendment 85, 85.3, (r1)); the purity goal read with it
            # (85.3, (r3))
            before_final = column_state(lookup, case, purity=purity)
            if before_final.get("converged") is not True:
                record["result"] = {
                    "converged": before_final.get("converged"),
                    "active_pair": before_final.get("active_pair"),
                }
                raise LoopStop(FINAL_ON_UNCONVERGED, FINAL_ON_UNCONVERGED_TEXT)
            # the ramp's plan only reads: made before any write, so that a ramp with no
            # start stops the call with the case as it was (the review of (r1) to (r5),
            # note 13)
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
            # the column as part column_start left it: the call's cap, solver free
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
            record["result"] = {**state, "runs": runs}  # kept if a later call stops
        if half == "final" or (
            half == "both" and state["converged"] and final != start
        ):
            final_began = True
            keep = [CONDENSER_TEMPERATURE] if case.partial else []
            # the ramp (amendment 80, 80.3, item 3): where the final pair takes the
            # purity, the switch's goal is the ramp's start (the purity read at the
            # converged start, or the product stream's fraction: 85.3, (r2)); the steps
            # to the sheet's follow the run. The final half planned it before its writes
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
            # the purity pairs in the brief's order (amendment 89, 89.3, item 4): where
            # the ramp of a rule's call stops short of the sheet's purity, the column
            # goes back on its start pair, converges there, and the next pair of the
            # order takes the ramp; a builder's call keeps the pair it names
            later = next_pairs(final, start, case.spec_names) if in_order else []
            # the call's first purity pair, which a raise of the reflux ratio ramps
            # again (FIX-D0E's reflux raise)
            first_final = final

            def stop_here() -> NoReturn:
                # the stop by its true name, with each pair tried where the order
                # went on (89.3, item 4) and each raise of the reflux ratio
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
                    # the set back left the column as the call found it, converged on
                    # a pair that holds the purity at the sheet's goal: the order ends
                    # there (the review of 99.3, item 1, should-fix 3)
                    ramp["order_ended"] = ORDER_AT_SHEET
                if not later or not _goes_on(ramp) or "order_ended" in ramp:
                    # FIX-D0E's reflux raise: where a rule's call that asks for it
                    # has no pair left, the start pair on again at a raised reflux
                    # ratio, one run, and the first purity pair's ramp once more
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
                    # the raise and the switch after it, each a write and a run, only
                    # where the time left holds them; else nothing is written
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
                    # one write: the start pair on again, as the set back below, and
                    # the raised goal; nothing read from the column for it, and the
                    # distillate rate's goal not written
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
                    # the first purity pair's ramp again, from the purity the column
                    # now reads; the order's other pair is not tried again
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
                # where the switch itself did not converge, the ramp's own set back
                # may have left the column converged on the start pair already
                there = (
                    set(active_specs(lookup, case.column)) == on_start
                    and ramp.get("left_converged") is True
                )
                # the set back on the start pair (unless the column stands converged
                # on it) and the next pair's switch, each a write and a run, only
                # where the time left holds them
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
                # no ramp until the next pair's is planned: a plan that stops keeps
                # no earlier pair's ramp as the call's (the review of 89.3, nit 5)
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
            # the start half did not converge, so the final half did not run (amendment
            # 82, 82.4, item 8)
            state["final_half"] = FINAL_NOT_RUN
        state["runs"] = runs
        record.update(result=state, ok=bool(state["converged"]))
    except LoopStop as stop:
        record["error"] = {"class": "stop", "code": stop.code, "problems": [str(stop)]}
        if stop.code == FINAL_ON_UNCONVERGED:
            # refused before any write: the case is as it was (85.3, (r1))
            record["error"].update({"class": "refused", "case_changed": False})
        elif stop.code == "final_pair_switch" and switch_wrote:
            # a switch that did not take after some of its writes (a specification
            # turned on or off, a goal written and not run): the case goes back to the
            # part's checkpoint before another call (the review of 89.3, item 4,
            # should-fix 1)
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
            # set back on its last converged state, the column did not converge there,
            # or the set back did not take (a goal may stand written and unrun): the
            # case goes back to the part's checkpoint before another call, so that no
            # call of the final half finds it unconverged (85.3, (r1); the review's
            # should-fix 3)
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
        # the start half stopped or failed, so the final half did not run (the review
        # of 82.4, (p4) to (p7), should-fix 3)
        record["result"] = {
            **(record["result"] or {}),
            "final_half": FINAL_NOT_RUN_STOP,
        }
    if record["error"] is not None and ramp is not None:
        # a stop or an error after the ramp began keeps how far it got (the review of
        # b-s1-ramp, finding 7)
        record["result"] = {**(record["result"] or {}), "ramp": ramp}
    if any("start_set_back" in t for t in tried) and "pairs_tried" not in (
        record["result"] or {}
    ):
        # a stop or an error after the order went on: each pair tried before it
        # (89.3, item 4), and the pair a converged raise of the reflux ratio began
        # again
        began = tried[-1]["pair"] != list(final) or (
            (tried[-1].get("reflux_raise") or {}).get("converged") is True
        )
        now = [{"pair": list(final)}] if began else []
        record["result"] = {
            **(record["result"] or {}),
            "pairs_tried": [*tried, *now],
        }
    if raises and "reflux_raises" not in (record["result"] or {}):
        # a stop or an error after a raise of the reflux ratio: each raise made
        record["result"] = {
            **(record["result"] or {}),
            "reflux_raises": _raises_out(raises, raise_ramps),
        }
    # a refused call returned above, before any write
    skipped = not_written_by_final(params) if half == "final" else None
    if skipped is not None:
        record["result"] = {**(record["result"] or {}), "not_written": skipped}
    record["seconds"] = round(clock() - begun, 3)
    last_seq = door.seq
    record["write_seq"] = [first_seq, last_seq] if last_seq >= first_seq else None
    # the half that ran and what the final half did not write (amendment 82, 82.4,
    # (p6))
    log(
        "column_step",
        {
            **{k: record[k] for k in ("ok", "seconds", "error", "write_seq")},
            "half": half,
            "not_written": skipped["names"] if skipped else None,
            # where a call of both ran no final half (the review of 82.4, (p4) to
            # (p7), note 8)
            "final_half": (record["result"] or {}).get("final_half"),
        },
    )
    return record
