"""The calls of R-S1's reaction and recycle steps in the long order of the build (H4).

``STRUCTURE.md`` 6.1 fixes the long order of the build's parts (a flowsheet with a
Recycle): ``round0``, with every Recycle's seed under round 0's own hold; ``reaction``
(mode ``build``); ``column_start``; ``open_loop``; one part ``recycle:<id>`` per loop
without a column; ``reaction_resize`` (mode ``closed_loop``, one pass);
``column_final``; one part ``recycle:<id>`` per loop through a column;
``reaction_closed`` (mode ``closed_loop``); ``done``. The short order (no Recycle) is
``round0``, ``reaction``, ``column``, ``open_loop``, ``done``.

This module gives the stage and ``FreeRounds`` what they call of R-S1's steps (R-S1's
request 11):

- :func:`seed_round0`: step ``recycle``, mode ``seed``, inside round 0's block and hold.
- :func:`closing_order`: the Recycles of part 5 and of part 8, each in closing order.
- :func:`make_steps` and :func:`make_checks`: the ``steps`` and ``step_checks``
  mappings of ``FreeRounds`` for one part. A step's parameters are checked by the
  step's own ``check_params`` before any block opens; a caller's key of
  :data:`STAGE_ONLY_KEYS` is refused, and a call of step ``reaction`` in a part of mode
  ``closed_loop`` gets the stage's own keys (X2 of the panel of 4 Dec) and the stage's
  rules around it (``guard``: X4).
- :func:`volume_reference`, :func:`move_ceilings`, :func:`previous_beds`: what the
  stage hands in from earlier records; :func:`loop_whole_at_end`, :func:`call_fell`
  and :func:`fallen_beds`: how those records read on the guard (X1, as amended in
  amendment 118, 118.3); :func:`beds_that_fell`: the beds whose own search or write
  fell, which X4's stop at the floor reads (amendment 130, 130.5, item 7 (a)).
- :func:`step_ok`: a part's pass test, as far as the step's record holds it.
- :func:`last_beds`: the beds of ``physical.json``.

R-S1's modules (``reaction_step`` and ``recycle_step``) are passed in as ``reaction``
and ``recycle`` and never imported here, so that this module loads on a tree that lacks
them. A step function returns R-S1's whole step record (``step``, ``params``,
``result``, ``ok``, ``seconds``, ``error``), so that a refusal or a failure keeps its
problems, its ``fatal`` and ``case_changed`` flags and its undo. ``<id>`` in a part's
name is a Recycle's id in the D0 record (a key of ``recycle.recycles(d0_record)``), as
:func:`closing_order` gives it. The module reads no case and names none.
"""

from __future__ import annotations

import copy
import math
import time
from collections.abc import Callable, Mapping, Sequence
from contextlib import AbstractContextManager
from typing import Any

COLD_SEED_ANSWER = "cold_seed"
"""The values agent's answer for a Recycle that R-S1's rule seeds (``recycle.COLD_SEED``)."""

REACTION = "reaction"
RECYCLE = "recycle"
CLOSE = "close"
"""The mode of step ``recycle`` in a part ``recycle:<id>``."""

REACTION_PARTS: dict[str, tuple[str, int | None]] = {
    "reaction": ("build", None),
    "reaction_resize": ("closed_loop", 1),
    "reaction_closed": ("closed_loop", None),
}
"""Each part of step ``reaction``: its mode and its ``max_passes`` (``None`` in mode
``closed_loop``: the row BED-PASSES-MAX of R-S1's ``step_defaults.csv`` caps the
passes; mode ``build`` takes none)."""

CLOSED_LOOP = "closed_loop"
"""The mode of step ``reaction`` that a part of :data:`REACTION_PARTS` after part
``reaction`` calls."""

STAGE_ONLY_KEYS = (
    "volume_reference_m3",
    "move_ceiling_doublings",
    "previous",
    "loop_guard",
)
"""The keys of a call of step ``reaction`` in a part of mode ``closed_loop`` that the
stage alone gives (X2 of the panel of 4 Dec; amendment 118, 118.3, item 6: there is no
key ``loop_at_start``, item 2), whoever calls: a rule, the fixed menu or the builder. A
caller's parameters that hold one are refused in every mode
(:func:`stage_only_problems`); the stage's own go in where R-S1's step takes them, that
is where its ``CLOSED_LOOP_KEYS`` names them (:func:`make_steps`)."""

LOOP_BOUND = "loop_bound"
LOOP_FELL = "loop_fell"
"""R-S1's search ends of a bed under the guard (X1 as amended, amendment 118, 118.3,
item 5): a fall whose write-back restored the loop (the bed stands at its last whole
length, not met), and one whose write-back did not (the passes end, ``passes_end``
``loop_fell``)."""

REACTION_ON_FALLEN_LOOP = "reaction_on_fallen_loop"
REPEAT_OF_FALLEN_CALL = "repeat_of_fallen_call"
"""The codes of X4's refusals of a call of step ``reaction`` in part
``reaction_closed``, before any write: the stage's read shows a member of the loop not
converged; the call's start digest and the move ceilings that it is handed equal
those of an earlier call of the part that ended ``loop_fell`` (amendment 127, 127.3,
item 2). The code :data:`LOOP_BOUND` refuses one whose bed fell at the floor of its
ceiling (X4, fourth point)."""

CLOSE_PAST_DEADLINE = "close_past_deadline"
"""The code of the stage's refusal of a call of step ``recycle`` (R-S1's mode ``close``)
before its block opens: the close's whole wait (R-S1's ``close_s`` for the cap that it
will write) is longer than the time left before the caller's deadline, the wall less
the end reserve (amendment 87, 87.3: no close runs inside a shorter deadline)."""

STAGE_KEYS_REFUSED = "stage_keys_refused"
STAGE_KEYS_REFUSED_TEXT = (
    "the stage's own keys of this call were refused by the step's check "
    "(see the step file)"
)
"""The code of the stage's log line ``reaction_start_refused``, and the one problem
that the caller is shown, where R-S1's check refuses a call's parameters with the
stage's own keys in them (:func:`make_steps`): the caller neither gives nor sees those
keys (X2), so R-S1's problems, which name them, stay in the step's record under
``stage_key_problems``, outside what the builder is shown (amendment 128, 128.12, item
1)."""

RECYCLE_PART = "recycle:"
OTHER_PARTS = ("round0", "column_start", "open_loop", "column_final", "column", "done")
"""The parts that call no step of R-S1 through :func:`make_steps` (round 0's seed is
:func:`seed_round0`)."""

BED_KEYS = (
    "name",
    "volume_m3",
    "diameter_m",
    "tubes",
    "void_fraction",
    "outlet_temperature_C",
    "solved",
    "met",
)
"""The keys that every bed of ``physical.json`` holds (R-S1's request 11)."""

CONVERGED = "converged"
"""R-S1's word for a Recycle that HYSYS reads Converged (``recycle_step.STATES``)."""

OpenBlock = Callable[[str], AbstractContextManager[Any]]
Step = Callable[[Mapping[str, Any]], tuple[dict[str, Any], bool]]
Check = Callable[[Mapping[str, Any]], list[str]]
StageKeys = Callable[[], Mapping[str, Any]]
"""The stage's function that gives its own keys for one call of step ``reaction`` in a
part of mode ``closed_loop``, made at the call's start (:data:`STAGE_ONLY_KEYS`)."""
StageGuard = Callable[[], tuple[str, list[str]] | None]
"""The stage's rules around one call of step ``reaction`` (X4 of the panel of 4 Dec),
asked once the caller's parameters pass and before any block opens: ``(code,
problems)`` refuses the call with no release; None lets it run."""
CloseGuard = Callable[[Mapping[str, Any]], tuple[str, list[str]] | None]
"""The stage's rule before one call of step ``recycle`` (amendment 87, 87.3), asked with
the parameters as the close gets them once they pass and before any block opens:
``(code, problems)`` refuses the call with no release (:data:`CLOSE_PAST_DEADLINE`);
None lets it run."""


class StepCallError(ValueError):
    """A call that this module refuses before any step of R-S1 runs."""

    def __init__(self, *problems: str) -> None:
        self.problems = list(problems)
        super().__init__("; ".join(self.problems))


# -- round 0's seed ------------------------------------------------------------------------
def seed_round0(
    block: Any,
    d0_record: Mapping[str, Any],
    estimates: Mapping[str, Any] | None,
    *,
    recycle: Any,
) -> dict[str, Any]:
    """Part 1's seed: step ``recycle``, mode ``seed``, inside round 0's own block and
    hold, after every slot value (``STRUCTURE.md`` 6.1, part 1).

    ``estimates`` maps a Recycle id of the D0 record to the values agent's estimate, or
    to the answer ``"cold_seed"`` (R-S1's rule derives the estimate from the inlets that
    now hold the written values). A Recycle without an entry keeps HYSYS's estimate. The
    step takes no hold and makes no release (``held_by_caller``): round 0's one release
    follows. Returns R-S1's record (``result.held_by_caller`` true); a refused or failed
    seed is in its ``error``.

    Raises :class:`StepCallError`, before any call, when the block holds no solver
    (``hold_no`` reads 0) or ``estimates`` is not a mapping."""
    if not getattr(block, "hold_no", 0):
        raise StepCallError(
            "seed_round0: the block holds no solver (hold_no reads 0); round 0's seed "
            "runs under round 0's own hold, after every slot value, before its release"
        )
    if estimates is None:
        estimates = {}
    if not isinstance(estimates, Mapping):
        raise StepCallError(
            f"seed_round0: estimates is a {type(estimates).__name__}, not a mapping of "
            "Recycle id to estimate"
        )
    given = {
        uid: recycle.COLD_SEED if _is_cold_seed(value) else value
        for uid, value in estimates.items()
    }
    return recycle.seed(block, d0_record, {"estimates": given}, held_by_caller=True)


def _is_cold_seed(value: Any) -> bool:
    return isinstance(value, str) and value == COLD_SEED_ANSWER


# -- the closing order of parts 5 and 8 -----------------------------------------------------
def closing_order(
    d0_record: Mapping[str, Any],
    tears: Sequence[Any] | None = None,
    *,
    recycle: Any,
) -> tuple[list[str], list[str]]:
    """The Recycles of part 5 (loops without a column) and of part 8 (loops through a
    column), each in closing order, from R-S1's ``closing_order``.

    ``tears`` is the basis block's tear list (entries with ``recycle_unit``) or a list
    of Recycle ids. ``None`` or an empty list: R-S1's default (the D0 record's
    ``completion.tears``, then any other Recycle of its ``handle_table``). A given list
    must name each Recycle of the D0 record once and nothing else, or
    :class:`StepCallError` is raised before R-S1's function is called."""
    order = None if tears is None else (_tear_order(d0_record, tears, recycle) or None)
    plan = recycle.closing_order(d0_record, order)
    return list(plan["without_column"]), list(plan["through_column"])


def _tear_order(d0_record: Mapping[str, Any], tears: Any, recycle: Any) -> list[str]:
    if isinstance(tears, str | bytes) or not isinstance(tears, Sequence):
        raise StepCallError(
            f"tears: a list of tear entries or Recycle ids, not a {type(tears).__name__}"
        )
    order: list[str] = []
    for i, tear in enumerate(tears):
        uid = tear.get("recycle_unit") if isinstance(tear, Mapping) else tear
        if not isinstance(uid, str) or not uid:
            raise StepCallError(f"tears[{i}]: {tear!r} names no Recycle (recycle_unit)")
        order.append(uid)
    if not order:
        return []
    known = list(recycle.recycles(d0_record))
    problems = [
        f"tears: {u!r} is not a Recycle of the D0 record"
        for u in order
        if u not in known
    ]
    problems += [
        f"tears: {u!r} stands more than once"
        for u in sorted(set(order))
        if order.count(u) > 1
    ]
    problems += [
        f"tears: the D0 record's Recycle {u!r} is missing (each Recycle closes in a part)"
        for u in known
        if u not in order
    ]
    if problems:
        raise StepCallError(*problems)
    return order


def _earlier(d0_record: Mapping[str, Any], uid: str, recycle: Any) -> list[str]:
    """The Recycles that close before ``uid`` in R-S1's default closing order."""
    without, through = closing_order(d0_record, None, recycle=recycle)
    order = without + through
    if uid not in order:
        raise StepCallError(
            f"part recycle:{uid}: R-S1's closing order does not hold {uid!r}"
        )
    return order[: order.index(uid)]


# -- the parts -----------------------------------------------------------------------------
def _part(
    part: Any, d0_record: Mapping[str, Any] | None = None, recycle: Any = None
) -> tuple[str | None, Any, Any]:
    """(step, mode or Recycle id, max_passes) of a part; (None, None, None) for a part
    that calls no step of R-S1. With ``recycle``, a part's Recycle must be one of the D0
    record's."""
    if not isinstance(part, str):
        raise StepCallError(f"part {part!r}: not a part's name")
    if part in REACTION_PARTS:
        mode, max_passes = REACTION_PARTS[part]
        return REACTION, mode, max_passes
    if part.startswith(RECYCLE_PART):
        uid = part[len(RECYCLE_PART) :]
        if not uid:
            raise StepCallError(f"part {part!r}: no Recycle id after {RECYCLE_PART!r}")
        if recycle is not None and uid not in recycle.recycles(d0_record):
            raise StepCallError(
                f"part {part!r}: {uid!r} is not a Recycle of the D0 record"
            )
        return RECYCLE, uid, None
    if part in OTHER_PARTS:
        return None, None, None
    raise StepCallError(f"part {part!r} is not a part of STRUCTURE.md 6.1")


def _reaction_check(
    d0_record: Mapping[str, Any],
    reactions: Sequence[Any],
    reaction: Any,
    mode: str,
    max_passes: int | None,
) -> Check:
    def check(params: Mapping[str, Any]) -> list[str]:
        return stage_only_problems(params) + list(
            reaction.check_params(
                params, d0_record, reactions, mode=mode, max_passes=max_passes
            )
        )

    return check


def stage_only_problems(params: Any) -> list[str]:
    """The problems of a caller's parameters of step ``reaction`` that hold a key of
    :data:`STAGE_ONLY_KEYS`, in any mode: the stage alone gives these keys (X2). R-S1's
    own check still judges the parameters as they are given."""
    if not isinstance(params, Mapping):
        return []
    return [
        f"params.{key}: the stage alone gives this key; no caller gives it"
        for key in STAGE_ONLY_KEYS
        if key in params
    ]


def caller_keys(reaction: Any = None) -> tuple[str, ...]:
    """The keys of step ``reaction`` that the builder never gives (amendment 126, 126.6,
    item 1): :data:`STAGE_ONLY_KEYS`, the four keys that 126.5, item 6, names (the
    reference, the guard, the ceiling and the previous keys), with each key of R-S1's
    tuple ``CALLER_KEYS`` where ``reaction`` (its ``reaction_step``) holds one; a
    ``CALLER_KEYS`` that is no tuple or list of names adds nothing."""
    own = getattr(reaction, "CALLER_KEYS", None) if reaction is not None else None
    keys = list(STAGE_ONLY_KEYS)
    if isinstance(own, (tuple, list)):
        keys += [k for k in own if isinstance(k, str) and k and k not in keys]
    return tuple(keys)


def _close_params(uid: str, params: Any) -> Any:
    """The part's Recycle filled in; a ``recycle`` that the parameters give stands, so
    that the check names it."""
    return {"recycle": uid, **params} if isinstance(params, Mapping) else params


def _recycle_check(d0_record: Mapping[str, Any], recycle: Any, uid: str) -> Check:
    def check(params: Mapping[str, Any]) -> list[str]:
        problems = list(
            recycle.check_params(CLOSE, _close_params(uid, params), d0_record)
        )
        if isinstance(params, Mapping) and params.get("recycle", uid) != uid:
            problems.append(
                f"params.recycle: {params['recycle']!r} is not this part's Recycle "
                f"(part recycle:{uid} closes {uid!r} only)"
            )
        return problems

    return check


def _given(params: Any) -> Any:
    return dict(params) if isinstance(params, Mapping) else params


def _refused_reaction(
    params: Any,
    problems: list[str],
    begun: float,
    mode: str,
    max_passes: int | None,
    stage_keys: Sequence[str] | None = None,
    code: str | None = None,
    stage_key_problems: Sequence[str] | None = None,
) -> dict[str, Any]:
    """The record of R-S1's ``run`` for refused parameters (no block opened); with
    ``stage_keys``, the stage's own keys that went in with the caller's (R-S1's check
    refused the whole, its own keys among them; ``stage_key_problems``, R-S1's problems
    then, which ``problems`` does not show the caller); with ``code``, the stage's own
    refusal of the call by that name (X4), its parameters as the caller gave them."""
    error: dict[str, Any] = {
        "class": "refused",
        "problems": list(problems),
        "fatal": False,
        "case_changed": False,
        "mode": mode,
        "max_passes": max_passes,
    }
    if stage_keys is not None:
        error["stage_keys"] = list(stage_keys)
    if stage_key_problems is not None:
        error["stage_key_problems"] = list(stage_key_problems)
    if code is not None:
        error["code"] = code
    return {
        "step": REACTION,
        "params": _given(params),
        "result": None,
        "ok": False,
        "seconds": round(time.monotonic() - begun, 6),
        "error": error,
    }


def _refused_close(
    params: Any, problems: list[str], begun: float, code: str | None = None
) -> dict[str, Any]:
    """The record of R-S1's ``close`` for refused parameters (no block opened); with
    ``code``, the stage's own refusal of the call by that name (87.3)."""
    error: dict[str, Any] = {
        "class": "refused",
        "problems": list(problems),
        "fatal": False,
        "case_changed": False,
    }
    if code is not None:
        error["code"] = code
    return {
        "step": RECYCLE,
        "mode": CLOSE,
        "params": _given(params),
        "result": None,
        "ok": False,
        "seconds": round(time.monotonic() - begun, 6),
        "error": error,
    }


def make_steps(
    open_block: OpenBlock,
    d0_record: Mapping[str, Any],
    reactions: Sequence[Any],
    limits: Sequence[Any],
    *,
    reaction: Any,
    recycle: Any,
    part: str,
    closed: Sequence[str] | None = None,
    stage_keys: StageKeys | None = None,
    guard: StageGuard | None = None,
    close_guard: CloseGuard | None = None,
) -> dict[str, Step]:
    """The ``steps`` mapping of ``FreeRounds`` for one part: a step name to
    ``fn(params) -> (record, ok)``, where ``record`` is R-S1's step record and ``ok``
    the part's pass test on it (:func:`step_ok`).

    - ``reaction``: ``reaction.run`` in mode ``build``.
    - ``reaction_resize``: ``reaction.run`` in mode ``closed_loop`` with one pass.
    - ``reaction_closed``: ``reaction.run`` in mode ``closed_loop`` (the row
      BED-PASSES-MAX caps the passes).
    - ``recycle:<id>``: ``recycle.close`` for that Recycle; the parameters may leave
      ``recycle`` out (the part fills it in). ``closed``: the Recycles closed before
      it, for its pass test (default: those before it in R-S1's default closing order;
      the stage passes those of :func:`closing_order` with the basis block's tears).
    - every other part of ``STRUCTURE.md`` 6.1: no step (an empty mapping).

    Each step checks its parameters first (:func:`make_checks`); refused parameters
    give R-S1's refused record with no block opened. Else the step opens one block by
    ``open_block(<step name>)`` (the stage's function: the door's block with ``by``
    ``"step:<step name>"``, ``STRUCTURE.md`` 4.5) and runs R-S1's step in it. An
    unknown part, or a Recycle that the D0 record lacks, raises
    :class:`StepCallError`.

    ``guard`` (X4): in a part of mode ``closed_loop``, after the caller's parameters
    pass, ``guard()`` gives the stage's rules around the call; a refusal is R-S1's
    refused record with the stage's ``code`` and the caller's parameters, made before
    any block opens, so it costs no release. ``stage_keys`` (X2): then
    ``stage_keys()`` gives the stage's own keys for this call; those of
    :data:`STAGE_ONLY_KEYS` that R-S1's step takes (its ``CLOSED_LOOP_KEYS``) go in
    beside the caller's, and R-S1's check judges the whole before the block opens
    (refused: R-S1's refused record, its one problem :data:`STAGE_KEYS_REFUSED_TEXT`,
    R-S1's problems under ``stage_key_problems`` and the keys that went in under
    ``stage_keys``, both outside what the builder is shown). A key that the step does not
    take yet stays out. Mode ``build`` gets neither.

    ``close_guard`` (amendment 87, 87.3): in a part ``recycle:<id>``, after the
    caller's parameters pass, ``close_guard(params)`` (the parameters as the close gets
    them) may refuse the call by the stage's ``code`` before any block opens: R-S1's
    refused record with the code, no release."""
    step, arg, max_passes = _part(part, d0_record, recycle)
    if step == REACTION:
        mode = arg
        check = _reaction_check(d0_record, reactions, reaction, mode, max_passes)
        taken = set(getattr(reaction, "CLOSED_LOOP_KEYS", ())) & set(STAGE_ONLY_KEYS)

        def reaction_step(params: Mapping[str, Any]) -> tuple[dict[str, Any], bool]:
            begun = time.monotonic()
            problems = check(params)
            if problems:
                return _refused_reaction(
                    params, problems, begun, mode, max_passes
                ), False
            given: Mapping[str, Any] = params
            refusal = guard() if mode == CLOSED_LOOP and guard is not None else None
            if refusal is not None:
                code, why = refusal
                return _refused_reaction(
                    params, list(why), begun, mode, max_passes, code=code
                ), False
            if mode == CLOSED_LOOP and stage_keys is not None:
                own = {k: v for k, v in stage_keys().items() if k in taken}
                if own:
                    given = {**params, **own}
                    problems = list(
                        reaction.check_params(
                            given,
                            d0_record,
                            reactions,
                            mode=mode,
                            max_passes=max_passes,
                        )
                    )
                    if problems:
                        return _refused_reaction(
                            given,
                            [STAGE_KEYS_REFUSED_TEXT],
                            begun,
                            mode,
                            max_passes,
                            sorted(own),
                            stage_key_problems=problems,
                        ), False
            with open_block(REACTION) as block:
                record = reaction.run(
                    block,
                    d0_record,
                    reactions,
                    given,
                    limits=limits,
                    mode=mode,
                    max_passes=max_passes,
                )
            return record, step_ok(part, record)[0]

        return {REACTION: reaction_step}
    if step == RECYCLE:
        uid = arg
        if closed is None:
            earlier = _earlier(d0_record, uid, recycle)
        else:
            known = recycle.recycles(d0_record)
            wrong = [u for u in closed if u not in known or u == uid]
            if wrong:
                raise StepCallError(
                    f"closed: {wrong!r} are not Recycles of the D0 record closed before {uid!r}"
                )
            earlier = list(closed)
        check = _recycle_check(d0_record, recycle, uid)

        def recycle_step(params: Mapping[str, Any]) -> tuple[dict[str, Any], bool]:
            begun = time.monotonic()
            filled = _close_params(uid, params)
            problems = check(params)
            if problems:
                return _refused_close(filled, problems, begun), False
            refusal = close_guard(filled) if close_guard is not None else None
            if refusal is not None:
                code, why = refusal
                return _refused_close(filled, list(why), begun, code=code), False
            with open_block(RECYCLE) as block:
                record = recycle.close(block, d0_record, filled)
            return record, step_ok(part, record, closed=earlier)[0]

        return {RECYCLE: recycle_step}
    return {}


def make_checks(
    d0_record: Mapping[str, Any],
    reactions: Sequence[Any],
    *,
    reaction: Any,
    recycle: Any,
    part: str,
) -> dict[str, Check]:
    """The ``step_checks`` mapping of ``FreeRounds`` for one part: a step name to
    ``fn(params) -> problems`` (empty: valid), each the step's own ``check_params``
    with the part's mode; a part ``recycle:<id>`` also refuses another Recycle. Every
    other part: an empty mapping."""
    step, arg, max_passes = _part(part, d0_record, recycle)
    if step == REACTION:
        return {
            REACTION: _reaction_check(d0_record, reactions, reaction, arg, max_passes)
        }
    if step == RECYCLE:
        return {RECYCLE: _recycle_check(d0_record, recycle, arg)}
    return {}


# -- the pass tests ------------------------------------------------------------------------
def _step_record(record: Any) -> Any:
    """R-S1's record itself, or the one that ``FreeRounds`` keeps under ``result``."""
    if isinstance(record, Mapping):
        inner = record.get("result")
        if isinstance(inner, Mapping) and "step" in inner and "result" in inner:
            return inner
    return record


def _error_class(record: Mapping[str, Any]) -> str | None:
    error = record.get("error")
    if error is None:
        return None
    if isinstance(error, Mapping):
        return str(error.get("class") or "error")
    return str(error)


def step_ok(
    part: str, record: Mapping[str, Any], *, closed: Sequence[str] = ()
) -> tuple[bool, dict[str, Any]]:
    """A part's pass test on its step's record (R-S1's, or ``FreeRounds``' with R-S1's
    under ``result``), with what it read. Never ok after an error.

    - ``reaction`` (``STRUCTURE.md`` 6.1, part 2): every bed ``solved`` (its outlet
      known) and the result's ``met`` true.
    - ``reaction_resize`` (part 6): every bed ``solved`` and the result's
      ``sizings_met`` true (each bed's own sizing met); or, under the guard, each bed's
      sizing met or its search ended ``loop_bound``, at least one bound, on a whole loop
      at the call's end (amendment 127, 127.3, item 1 (c)), the detail's
      ``loop_bound`` and ``loop_whole_at_end`` as in part 9.
    - ``reaction_closed`` (part 9): at least one bed (the part stands in the order only
      where D0's record names a reactor's bed), every bed ``solved`` and the result's
      ``met`` true (its end snapshot; amendment 85, 85.3, (r5)). The column and the
      Recycles that part 9 also reads are not in this record: the stage reads them.
    - ``recycle:<id>`` (parts 5 and 8): the record is of this Recycle, its ``state``
      reads ``converged``, so does each Recycle in ``closed`` (from ``others``), and
      every column of ``columns_converged`` is converged.

    A part that calls no step of R-S1, or an unknown part, raises
    :class:`StepCallError`."""
    step, uid, _ = _part(part)
    if step is None:
        raise StepCallError(
            f"part {part!r} calls no step of R-S1; its pass test is the stage's"
        )
    inner = _step_record(record)
    if not isinstance(inner, Mapping):
        raise StepCallError(f"part {part!r}: the record is not a step's record")
    error = _error_class(inner)
    result = inner.get("result")
    result = result if isinstance(result, Mapping) else {}
    if step == REACTION:
        return _reaction_ok(part, error, result)
    return _recycle_ok(part, uid, inner, error, result, closed)


def _off_after_pass(passes: Any) -> set[str]:
    """The names of the beds that R-S1's last pass of mode ``closed_loop`` names off
    their band (``passes[-1]["off"]``: neither met nor in the band and reacting, as the
    snapshot after the pass reads them); empty where the result holds no pass."""
    if (
        isinstance(passes, str | bytes)
        or not isinstance(passes, Sequence)
        or not passes
    ):
        return set()
    last = passes[-1]
    off = last.get("off") if isinstance(last, Mapping) else None
    if isinstance(off, str | bytes) or not isinstance(off, Sequence):
        return set()
    return {str(name) for name in off}


def _number(value: Any) -> float | None:
    """A finite number, else None (a bool is no number here)."""
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return float(value) if math.isfinite(value) else None


def _outside_band(bed: Mapping[str, Any], target: Any, band_k: Any) -> bool | None:
    """Whether a bed's exit lies outside the band that R-S1's result gives (amendment
    99, 99.3, item 2): ``target``, the temperature limit (its ``value``, and its
    ``bound``, ``max`` or else a minimum), and ``band_K``, how far inside the limit the
    band reaches; as R-S1's own test of a bed in its band reads them, an exit past the
    limit or more than ``band_K`` inside it lies outside, and so does an exit not read.
    None where the result gives no band (no limit, or no width: mode ``build`` gives
    none), so that a band not given never reads as a bed inside it."""
    if not isinstance(target, Mapping):
        return None
    value, width = _number(target.get("value")), _number(band_k)
    if value is None or width is None:
        return None
    exit_c = _number(bed.get("outlet_temperature_C"))
    if exit_c is None:
        return True
    sign = 1.0 if target.get("bound") == "max" else -1.0
    return not (sign * (exit_c - value) <= 0 and abs(exit_c - value) <= width)


def beds_off_band(
    part: str,
    beds: Sequence[Any],
    passes: Any = None,
    *,
    target: Any = None,
    band_k: Any = None,
) -> list[dict[str, Any]]:
    """The beds of a reaction step's result that are not in their band (amendment 85,
    85.3, (r4)), each with its search's end, the reason R-S1 names (``short_of_band``),
    its conversion, its exit (``outlet_temperature_C``), whether its last sizing met it
    (``sizing_met``, in mode ``closed_loop``), whether R-S1's last pass names it off its
    band (``off_after_pass``) and whether its exit lies outside the band that the result
    gives (``outside_band``, :func:`_outside_band` on ``target`` and ``band_k``, the
    result's ``target`` and ``band_K``; None where the result gives no band): in every
    reaction part a bed met by a rule
    other than "in its band" (met with a reason, short of its band), and a met bed
    whose exit lies outside that band, with a reason or not (one that the end snapshot
    of mode ``closed_loop`` meets as used up, where its sizing named no reason:
    amendment 99, 99.3, item 2); in part ``reaction_resize`` also each bed that the
    last pass leaves off its band (``passes``, R-S1's list of the result's passes), met
    or not, whatever its sizing's search read. So no bed met short of its band or
    outside it, or left off it after the pass, stays hidden in the step's own record.
    The list may name more than these: in mode ``closed_loop`` a bed whose sizing named
    a reason is named though the end snapshot reads its exit in the band
    (``outside_band`` False), so the list over-reports rather than hides. With the
    guard (amendment 117, 117.5, item 3), a bed whose search ended :data:`LOOP_BOUND`
    or :data:`LOOP_FELL` is named too, met or not, its search's end its reason where
    R-S1 names none; each entry gives the band (``band``: ``limit_C``, ``bound`` and
    ``width_K`` from ``target`` and ``band_k``; None where the result gives none)."""
    off = _off_after_pass(passes)
    band = _band_of(target, band_k)
    shown = []
    for bed in beds:
        if not isinstance(bed, Mapping):
            continue
        short = bed.get("short_of_band")
        met = bed.get("met") is True
        met_short = met and short not in (None, "", False)
        outside = _outside_band(bed, target, band_k)
        after = bed.get("name") is not None and str(bed.get("name")) in off
        bound = bed.get("search_end") in (LOOP_BOUND, LOOP_FELL)
        if (
            met_short
            or (met and outside is True)
            or bound
            or (part == "reaction_resize" and after)
        ):
            shown.append(
                {
                    "bed": bed.get("name"),
                    "met": bed.get("met"),
                    "search_end": bed.get("search_end"),
                    "reason": (
                        bed.get("search_end")
                        if bound and short in (None, "", False)
                        else short
                    ),
                    "conversion": bed.get("conversion"),
                    "outlet_temperature_C": bed.get("outlet_temperature_C"),
                    "sizing_met": bed.get("sizing_met"),
                    "off_after_pass": after,
                    "outside_band": outside,
                    "band": band,
                }
            )
    return shown


def _band_of(target: Any, band_k: Any) -> dict[str, Any] | None:
    """The band that a reaction step's result gives (``target``: the limit's ``value``
    and ``bound``; ``band_K``: how far inside the limit the band reaches), as
    :func:`beds_off_band` names it; None where the result gives no limit or no width."""
    if not isinstance(target, Mapping):
        return None
    value, width = _number(target.get("value")), _number(band_k)
    if value is None or width is None:
        return None
    return {"limit_C": value, "bound": target.get("bound"), "width_K": width}


def reaction_ran(record: Any) -> bool:
    """Whether ``record`` is of a call of step ``reaction`` that ran: R-S1's result
    holds the beds that the step read (R-S1's record itself, or ``FreeRounds``' with
    R-S1's under ``result``). Not a refusal of its parameters, a call that raised
    before R-S1's step returned, a call of another step, or no record. Only such a call
    updates a reaction part's entry of the stage's ``beds_off_band`` (amendment 99,
    99.3, item 3)."""
    if not isinstance(record, Mapping) or record.get("step") != REACTION:
        return False
    inner = _step_record(record)
    result = inner.get("result") if isinstance(inner, Mapping) else None
    beds = result.get("beds") if isinstance(result, Mapping) else None
    return isinstance(beds, Sequence) and not isinstance(beds, str | bytes)


def volume_reference(record: Any) -> dict[str, float]:
    """The stage's ``volume_reference_m3`` for each call of step ``reaction`` in a part
    of mode ``closed_loop`` (X2): each bed's ``volume_m3`` in the record on which part
    ``reaction`` passed (R-S1's record, or ``FreeRounds``' with R-S1's under
    ``result``), by the bed's name, the same in every call, so that no call compounds
    the volume cap of an earlier one. A bed whose volume is not a number above 0 is left
    out: R-S1's step then caps it at its volume at the start of the step, as without
    the key. A record of a call that did not run (:func:`reaction_ran`): empty."""
    if not reaction_ran(record):
        return {}
    out: dict[str, float] = {}
    for bed in _step_record(record)["result"]["beds"]:
        if not isinstance(bed, Mapping) or not isinstance(bed.get("name"), str):
            continue
        volume = _number(bed.get("volume_m3"))
        if volume is not None and volume > 0:
            out[bed["name"]] = volume
    return out


def _beds_of(record: Any) -> list[Mapping[str, Any]]:
    """The named beds of a call of step ``reaction`` that ran (:func:`reaction_ran`);
    else none."""
    if not reaction_ran(record):
        return []
    return [
        bed
        for bed in _step_record(record)["result"]["beds"]
        if isinstance(bed, Mapping) and isinstance(bed.get("name"), str)
    ]


def _loop_of(record: Any) -> Mapping[str, Any]:
    """The ``loop`` of the result of a call of step ``reaction`` that ran, as R-S1's
    guard gives it (``guard``, ``end``, ``falls``, ``write_backs``, ``at_end``: R-S1's
    note at 3b6f90a5, "THE GUARD ON A WHOLE LOOP", item 6); else empty."""
    if not reaction_ran(record):
        return {}
    loop = _step_record(record)["result"].get("loop")
    return loop if isinstance(loop, Mapping) else {}


def loop_whole_at_end(record: Any) -> bool:
    """Whether a call of step ``reaction`` ended on a whole loop (amendment 118, 118.3,
    item 3): its result's ``loop`` names the end ``whole``, and its last read
    (``at_end``, the record of the step's last release) holds no ``error`` and no
    ``not_read``, holds ``members``, and every entry of ``members`` is true. Anything
    else reads fallen: a call that did not run, a result without ``loop`` or
    ``at_end``, a read without ``members``."""
    return _whole_loop(_loop_of(record))


def _whole_loop(loop: Any) -> bool:
    """:func:`loop_whole_at_end` on a result's ``loop``."""
    if not isinstance(loop, Mapping):
        return False
    read = loop.get("at_end")
    if loop.get("end") != "whole" or not isinstance(read, Mapping):
        return False
    if "error" in read or "not_read" in read:
        return False
    members = read.get("members")
    return (
        isinstance(members, Mapping)
        and bool(members)
        and all(value is True for value in members.values())
    )


def fallen_beds(record: Any) -> list[str]:
    """The beds of a call of step ``reaction`` whose search the guard ended on a fall:
    a ``fell_at`` given, or the search ended :data:`LOOP_BOUND` or :data:`LOOP_FELL`."""
    return [
        str(bed["name"])
        for bed in _beds_of(record)
        if isinstance(bed.get("fell_at"), Mapping)
        or bed.get("search_end") in (LOOP_BOUND, LOOP_FELL)
    ]


def beds_that_fell(record: Any) -> list[str]:
    """The beds of a call of step ``reaction`` whose own search or write fell: R-S1's
    record gives the bed's ``fell_at`` as a mapping (amendment 130, 130.5, item 7 (a)).
    After a fall R-S1's step holds every later bed of the pass with ``search_end``
    :data:`LOOP_FELL` and ``fell_at`` None, and leaves it the ceiling that it was
    handed: such a bed did not fall. :func:`fallen_beds`, which names it too, stays as
    it is for its other readers; X4's stop at the floor reads this one."""
    return [
        str(bed["name"])
        for bed in _beds_of(record)
        if isinstance(bed.get("fell_at"), Mapping)
    ]


def ended_loop_fell(record: Any) -> bool:
    """Whether a call of step ``reaction`` ended :data:`LOOP_FELL` (X1 as amended,
    amendment 118, 118.3, item 5: a write-back that did not restore the loop ends the
    passes, and nothing more is written): its passes end so, its result's ``loop`` ends
    so, or a bed's search ended so. A bed bound with the loop restored
    (:data:`LOOP_BOUND`) is no such end."""
    if not reaction_ran(record):
        return False
    result = _step_record(record)["result"]
    return (
        result.get("passes_end") == LOOP_FELL
        or _loop_of(record).get("end") == LOOP_FELL
        or any(bed.get("search_end") == LOOP_FELL for bed in _beds_of(record))
    )


def call_fell(record: Any) -> bool:
    """Whether the guard read a fall in a call of step ``reaction``: its result's
    ``loop`` counts one (``falls`` above 0) or ends :data:`LOOP_FELL`, its passes end
    :data:`LOOP_FELL`, or a bed fell (:func:`fallen_beds`)."""
    if not reaction_ran(record):
        return False
    loop = _loop_of(record)
    falls = _number(loop.get("falls"))
    result = _step_record(record)["result"]
    return (
        (falls is not None and falls > 0)
        or loop.get("end") == LOOP_FELL
        or result.get("passes_end") == LOOP_FELL
        or bool(fallen_beds(record))
    )


def move_ceilings(records: Sequence[Any]) -> dict[str, float]:
    """The stage-only key ``move_ceiling_doublings`` (X2; amendment 118, 118.3, item
    6): for each bed, the ceiling (its ``move_ceiling_doublings``, a number above 0) of
    the last of ``records``, in the order of their calls, whose bed holds one. So a
    ceiling is carried from call to call and only halves: R-S1's step never leaves one
    above the ceiling that it was given (118.3, item 6)."""
    out: dict[str, float] = {}
    for record in records:
        for bed in _beds_of(record):
            ceiling = _number(bed.get("move_ceiling_doublings"))
            if ceiling is not None and ceiling > 0:
                out[str(bed["name"])] = ceiling
    return out


def previous_beds(record: Any) -> dict[str, dict[str, Any]]:
    """The stage-only key ``previous`` (X2; 118.3, item 6) from one record, the last of
    the part whose loop ended whole (:func:`loop_whole_at_end`) on the active pair and
    goals that the column holds now (the stage picks it): for each bed, its volume
    (``volume_m3``), its exit (``outlet_temperature_C``), its ``conversion`` and its
    ``short_of_band`` and ``met``, in the shape of R-S1's note ("THE GUARD ON A WHOLE
    LOOP", item 6, and its point 2: each key where given; the exit and the conversion
    finite numbers, the conversion with no range). A bed whose volume is not a number
    above 0 is left out; a key whose value is not of its kind is left out of its bed
    (the review of X4 of 4 Dec, should-fix 3: R-S1's check takes no None)."""
    out: dict[str, dict[str, Any]] = {}
    for bed in _beds_of(record):
        volume = _number(bed.get("volume_m3"))
        if volume is None or volume <= 0:
            continue
        entry: dict[str, Any] = {"volume_m3": volume}
        for key in ("outlet_temperature_C", "conversion"):
            value = _number(bed.get(key))
            if value is not None:
                entry[key] = value
        short = bed.get("short_of_band")
        if isinstance(short, str) and short:
            entry["short_of_band"] = short
        if isinstance(bed.get("met"), bool):
            entry["met"] = bed["met"]
        out[str(bed["name"])] = entry
    return out


def _reaction_ok(
    part: str, error: str | None, result: Mapping[str, Any]
) -> tuple[bool, dict[str, Any]]:
    beds = result.get("beds")
    beds = (
        list(beds) if isinstance(beds, Sequence) and not isinstance(beds, str) else []
    )
    unsolved = [
        bed.get("name") if isinstance(bed, Mapping) else f"beds[{i}]"
        for i, bed in enumerate(beds)
        if not (isinstance(bed, Mapping) and bed.get("solved") is True)
    ]
    detail: dict[str, Any] = {
        "part": part,
        "error": error,
        "beds": len(beds),
        "unsolved": unsolved,
        "met": result.get("met"),
        "beds_off_band": beds_off_band(
            part,
            beds,
            result.get("passes"),
            target=result.get("target"),
            band_k=result.get("band_K"),
        ),
    }
    clean = error is None and bool(result)
    if part == "reaction_resize":
        # sizings met; or, under the guard, each bed's sizing met or its search ended
        # loop_bound, at least one bound, on a whole loop at the call's end (amendment
        # 127, 127.3, item 1 (c)): a bound bed is named in beds_off_band and part
        # reaction_closed sizes it again; a bed that ended loop_fell fails the part
        bound = [
            bed.get("name")
            for bed in beds
            if isinstance(bed, Mapping) and bed.get("search_end") == LOOP_BOUND
        ]
        held = all(
            isinstance(bed, Mapping)
            and (bed.get("sizing_met") is True or bed.get("search_end") == LOOP_BOUND)
            for bed in beds
        )
        whole = _whole_loop(result.get("loop"))
        detail.update(
            sizings_met=result.get("sizings_met"),
            loop_bound=bound,
            loop_whole_at_end=whole,
        )
        met = result.get("sizings_met") is True or (bool(bound) and held and whole)
        ok = clean and bool(beds) and not unsolved and met
    elif part == "reaction_closed":
        # met; or, with the guard, each bed met or bound (its search ended loop_bound)
        # on a whole loop at the call's end: such a bed leaves the part to pass,
        # reported off its band (amendment 115, 115.4, item 5; beds_off_band)
        bound = [
            bed.get("name")
            for bed in beds
            if isinstance(bed, Mapping) and bed.get("search_end") == LOOP_BOUND
        ]
        held = all(
            isinstance(bed, Mapping)
            and (bed.get("met") is True or bed.get("search_end") == LOOP_BOUND)
            for bed in beds
        )
        whole = _whole_loop(result.get("loop"))
        detail.update(loop_bound=bound, loop_whole_at_end=whole)
        met = result.get("met") is True or (bool(bound) and held and whole)
        ok = clean and bool(beds) and not unsolved and met
    else:
        # parts 2 and 9 alike: at least one bed, none unsolved, and met (part 9 since
        # amendment 85, 85.3, (r5))
        ok = clean and bool(beds) and not unsolved and result.get("met") is True
    return ok, detail


def _recycle_ok(
    part: str,
    uid: str,
    record: Mapping[str, Any],
    error: str | None,
    result: Mapping[str, Any],
    closed: Sequence[str],
) -> tuple[bool, dict[str, Any]]:
    others = result.get("others")
    others = others if isinstance(others, Mapping) else {}
    columns = result.get("columns_converged")
    columns = columns if isinstance(columns, Mapping) else {}
    earlier = {u: others.get(u) for u in closed if u != uid}
    detail = {
        "part": part,
        "error": error,
        "recycle": result.get("recycle"),
        "state": result.get("state"),
        "earlier": earlier,
        "columns_converged": dict(columns),
    }
    ok = (
        error is None
        and record.get("ok") is True
        and result.get("recycle") == uid
        and result.get("state") == CONVERGED
        and all(state == CONVERGED for state in earlier.values())
        and all(value is True for value in columns.values())
    )
    return ok, detail


# -- the beds of physical.json -------------------------------------------------------------
def last_beds(records: Sequence[Any]) -> list[dict[str, Any]]:
    """The beds of ``physical.json``: the beds of the last reaction step record that
    holds a result (R-S1's record, or ``FreeRounds``' with R-S1's under ``result``),
    each passed on unchanged (a copy, with every key R-S1 gives). A record of another
    step, or a refused or failed one, is passed over; with none, an empty list. A bed
    that lacks a key of :data:`BED_KEYS` raises :class:`StepCallError`."""
    for record in reversed(list(records)):
        inner = _step_record(record)
        if not isinstance(inner, Mapping) or inner.get("step") != REACTION:
            continue
        result = inner.get("result")
        if inner.get("error") is not None or not isinstance(result, Mapping):
            continue
        beds = result.get("beds")
        if isinstance(beds, str | bytes) or not isinstance(beds, Sequence):
            raise StepCallError("the last reaction result holds no list of beds")
        problems = []
        for i, bed in enumerate(beds):
            if not isinstance(bed, Mapping):
                problems.append(f"beds[{i}]: not an object")
                continue
            missing = [key for key in BED_KEYS if key not in bed]
            if missing:
                problems.append(
                    f"beds[{i}] ({bed.get('name')!r}): lacks {', '.join(missing)}"
                )
        if problems:
            raise StepCallError(*problems)
        return [copy.deepcopy(dict(bed)) for bed in beds]
    return []
