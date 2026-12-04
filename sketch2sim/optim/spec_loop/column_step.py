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
``COLUMN-CAP-MIN`` and ``COLUMN-CAP-MAX``). :func:`fallback_params` is the labelled rule
(origin ``rule``): the pairs of the stage, the start goals of ``templates.start_pair``
with ``case_basis.default_reflux``, the start cap. The builder's free round gives the
same parameters in a flat form of scalars (:func:`from_flat`; :func:`flat_help` is what
its prompt shows of them).

What the code does: with the solver free, the cap and a total condenser's type, and a
partial condenser's temperature specification when it is missing; every specification
off and read back; under one hold, the start pair on, every other specification off, and
the start goals; then the column's ``Run`` (through the door's block). When it has
solved and the final pair differs: under one hold, the final pair on with the goals that
the start pair did not carry (the purity from the sheet), then a second run.

The record (``STRUCTURE.md`` 4.6, without the caller's ``n``, ``round``, ``by`` and
``call_id``): ``step``, ``params``, ``result`` (``converged``, ``degrees_of_freedom``,
``active``, ``errors``, ``products_known``, ``active_pair``, ``final_pair_active``, and
``runs``; :func:`column_state`, which is also the column part's pass test's read),
``ok``, ``seconds``, ``error``
(``refused`` with its problems and no call made; ``stop`` with its code; or the class
and text of an error, ``fatal`` for a session error), ``write_seq`` (the first and the
last write-log line of the step).
"""

from __future__ import annotations

import math
import time
from collections.abc import Callable, Mapping
from typing import Any

from ..hysys import SessionError
from .case import CONDENSER_TEMPERATURE, CaseObjects
from .loop import active_specs, every_spec, switch_pair, wanted_specs
from .proposals import Proposal, check_proposal
from .templates import SPEC_PAIRS, column_cap, slot
from .writer import Door, DoorItem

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
"""The deadline of one ``Run`` of the column (as ``loop.COLUMN_RUN_S``)."""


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
) -> list[str]:
    """The problems of the agent's parameters (empty: the step may run). ``column``, the
    name that the prompt shows beside the parameters (:func:`flat_help`), may come back:
    it must name this step's column, and the step does not use it (amendment 51, 51.9,
    item 2: round 3's refused try in the rerun of NG1 (a))."""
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


def flat_help(case: CaseObjects, defaults: Mapping[str, Any]) -> dict[str, Any]:
    """What the builder's prompt shows of this step's flat parameters
    (:func:`from_flat`) for this column: the pairs its specifications allow, each start
    goal's unit and range, the cap's range, and a partial condenser's temperature."""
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
    lookup: Callable[[str, str], Any], case: CaseObjects
) -> dict[str, Any]:
    """The pass test's reads of the column part (``STRUCTURE.md`` 6.1, part 7): those of
    :func:`read_column`, with ``active_pair`` (the pair of ``templates.SPEC_PAIRS`` whose
    specifications, with a partial condenser's temperature, are exactly the active ones;
    else None) and ``final_pair_active`` (that pair holds the purity). A column that
    cannot be reached reads as unread, with the error."""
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
    return state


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
    with session.deadline(RUN_S):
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
    "the final half writes only the call's cap and the switch to the final pair, with"
    " the sheet's purity as its goal, and runs the column from where it stands: these"
    " values of the call were not written"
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
    call's cap with the solver free, the switch to the final pair with the sheet's
    purity, one run (part ``column_final``); no reset and no start goal written again,
    and its result names under ``not_written`` the values of the call that it did not
    write (:func:`not_written_by_final`), whether the half converged or stopped.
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
    )
    if problems:
        record["error"] = {"class": "refused", "problems": problems}
        return record
    start, final = _pair(params["start_pair"]), _pair(params["final_pair"])
    assert start is not None and final is not None  # checked above
    ref = ref or "column step"
    try:
        cf = lookup("column_flowsheet", case.column)
        if half == "final":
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
            keep = [CONDENSER_TEMPERATURE] if case.partial else []
            finals = [
                goal_proposal(
                    case,
                    "purity",
                    purity,
                    which="final",
                    source="answer",
                    ref=purity_ref,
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
                raise LoopStop(
                    "final_pair_switch",
                    f"the final pair could not be switched on: active {sorted(back)},"
                    f" wanted {sorted(wanted)}; failed"
                    f" {[x['object_name'] for x in switched.failed]}, refused"
                    f" {[(i.proposal.object_name, p) for i, p in switched.refused]}",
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
            state = column_state(lookup, case)
            runs += 1
        state["runs"] = runs
        record.update(result=state, ok=bool(state["converged"]))
    except LoopStop as stop:
        record["error"] = {"class": "stop", "code": stop.code, "problems": [str(stop)]}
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
    # a refused call returned above, before any write
    skipped = not_written_by_final(params) if half == "final" else None
    if skipped is not None:
        record["result"] = {**(record["result"] or {}), "not_written": skipped}
    record["seconds"] = round(clock() - begun, 3)
    last_seq = door.seq
    record["write_seq"] = [first_seq, last_seq] if last_seq >= first_seq else None
    log("column_step", {k: record[k] for k in ("ok", "seconds", "error", "write_seq")})
    return record
