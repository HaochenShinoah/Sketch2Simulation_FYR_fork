from __future__ import annotations

import copy
import math
import time
from collections.abc import Callable, Mapping, Sequence
from contextlib import AbstractContextManager
from typing import Any

COLD_SEED_ANSWER = "cold_seed"

REACTION = "reaction"
RECYCLE = "recycle"
CLOSE = "close"

REACTION_PARTS: dict[str, tuple[str, int | None]] = {
    "reaction": ("build", None),
    "reaction_resize": ("closed_loop", 1),
    "reaction_closed": ("closed_loop", None),
}

CLOSED_LOOP = "closed_loop"

STAGE_ONLY_KEYS = (
    "volume_reference_m3",
    "move_ceiling_doublings",
    "previous",
    "loop_guard",
)

LOOP_BOUND = "loop_bound"
LOOP_FELL = "loop_fell"

REACTION_ON_FALLEN_LOOP = "reaction_on_fallen_loop"
REPEAT_OF_FALLEN_CALL = "repeat_of_fallen_call"

CLOSE_PAST_DEADLINE = "close_past_deadline"

STAGE_KEYS_REFUSED = "stage_keys_refused"
STAGE_KEYS_REFUSED_TEXT = (
    "the stage's own keys of this call were refused by the step's check "
    "(see the step file)"
)

RECYCLE_PART = "recycle:"
OTHER_PARTS = ("round0", "column_start", "open_loop", "column_final", "column", "done")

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

CONVERGED = "converged"

OpenBlock = Callable[[str], AbstractContextManager[Any]]
Step = Callable[[Mapping[str, Any]], tuple[dict[str, Any], bool]]
Check = Callable[[Mapping[str, Any]], list[str]]
StageKeys = Callable[[], Mapping[str, Any]]
StageGuard = Callable[[], tuple[str, list[str]] | None]
CloseGuard = Callable[[Mapping[str, Any]], tuple[str, list[str]] | None]


class StepCallError(ValueError):
    def __init__(self, *problems: str) -> None:
        self.problems = list(problems)
        super().__init__("; ".join(self.problems))


def seed_round0(
    block: Any,
    d0_record: Mapping[str, Any],
    estimates: Mapping[str, Any] | None,
    *,
    recycle: Any,
) -> dict[str, Any]:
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


def closing_order(
    d0_record: Mapping[str, Any],
    tears: Sequence[Any] | None = None,
    *,
    recycle: Any,
) -> tuple[list[str], list[str]]:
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
    without, through = closing_order(d0_record, None, recycle=recycle)
    order = without + through
    if uid not in order:
        raise StepCallError(
            f"part recycle:{uid}: R-S1's closing order does not hold {uid!r}"
        )
    return order[: order.index(uid)]


def _part(
    part: Any, d0_record: Mapping[str, Any] | None = None, recycle: Any = None
) -> tuple[str | None, Any, Any]:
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
    if not isinstance(params, Mapping):
        return []
    return [
        f"params.{key}: the stage alone gives this key; no caller gives it"
        for key in STAGE_ONLY_KEYS
        if key in params
    ]


def caller_keys(reaction: Any = None) -> tuple[str, ...]:
    own = getattr(reaction, "CALLER_KEYS", None) if reaction is not None else None
    keys = list(STAGE_ONLY_KEYS)
    if isinstance(own, (tuple, list)):
        keys += [k for k in own if isinstance(k, str) and k and k not in keys]
    return tuple(keys)


def _close_params(uid: str, params: Any) -> Any:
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
    step, arg, max_passes = _part(part, d0_record, recycle)
    if step == REACTION:
        return {
            REACTION: _reaction_check(d0_record, reactions, reaction, arg, max_passes)
        }
    if step == RECYCLE:
        return {RECYCLE: _recycle_check(d0_record, recycle, arg)}
    return {}


def _step_record(record: Any) -> Any:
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
    if isinstance(value, bool) or not isinstance(value, int | float):
        return None
    return float(value) if math.isfinite(value) else None


def _outside_band(bed: Mapping[str, Any], target: Any, band_k: Any) -> bool | None:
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
    if not isinstance(target, Mapping):
        return None
    value, width = _number(target.get("value")), _number(band_k)
    if value is None or width is None:
        return None
    return {"limit_C": value, "bound": target.get("bound"), "width_K": width}


def reaction_ran(record: Any) -> bool:
    if not isinstance(record, Mapping) or record.get("step") != REACTION:
        return False
    inner = _step_record(record)
    result = inner.get("result") if isinstance(inner, Mapping) else None
    beds = result.get("beds") if isinstance(result, Mapping) else None
    return isinstance(beds, Sequence) and not isinstance(beds, str | bytes)


def volume_reference(record: Any) -> dict[str, float]:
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
    if not reaction_ran(record):
        return []
    return [
        bed
        for bed in _step_record(record)["result"]["beds"]
        if isinstance(bed, Mapping) and isinstance(bed.get("name"), str)
    ]


def _loop_of(record: Any) -> Mapping[str, Any]:
    if not reaction_ran(record):
        return {}
    loop = _step_record(record)["result"].get("loop")
    return loop if isinstance(loop, Mapping) else {}


def loop_whole_at_end(record: Any) -> bool:
    return _whole_loop(_loop_of(record))


def _whole_loop(loop: Any) -> bool:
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
    return [
        str(bed["name"])
        for bed in _beds_of(record)
        if isinstance(bed.get("fell_at"), Mapping)
        or bed.get("search_end") in (LOOP_BOUND, LOOP_FELL)
    ]


def beds_that_fell(record: Any) -> list[str]:
    return [
        str(bed["name"])
        for bed in _beds_of(record)
        if isinstance(bed.get("fell_at"), Mapping)
    ]


def ended_loop_fell(record: Any) -> bool:
    if not reaction_ran(record):
        return False
    result = _step_record(record)["result"]
    return (
        result.get("passes_end") == LOOP_FELL
        or _loop_of(record).get("end") == LOOP_FELL
        or any(bed.get("search_end") == LOOP_FELL for bed in _beds_of(record))
    )


def call_fell(record: Any) -> bool:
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
    out: dict[str, float] = {}
    for record in records:
        for bed in _beds_of(record):
            ceiling = _number(bed.get("move_ceiling_doublings"))
            if ceiling is not None and ceiling > 0:
                out[str(bed["name"])] = ceiling
    return out


def previous_beds(record: Any) -> dict[str, dict[str, Any]]:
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


def last_beds(records: Sequence[Any]) -> list[dict[str, Any]]:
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
