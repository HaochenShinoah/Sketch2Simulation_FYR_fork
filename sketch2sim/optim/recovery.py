"""G2, the recovery ladder of M2, with G1's table of labels (plan section 5, rows G1 and G2;
section 7.5; ``orch_decisions_l_ladder.md``).

The ladder serves search rows only. A check row (``verify``, ``eps_pair``,
``drift_check``; A16a), a point labelled ``no_product`` (B1) and a point labelled
``timeout``, which has had its one retry from a reopened base (B7), get no ladder (row G2;
the pseudo-code of plan section 7.1: "if stage1.failed and stage1.label is not timeout and
request is a search row"). :func:`ladder_applies` is that rule. E1 holds the same rule in
its hook condition; here it guards against a call E1 should not make.

:class:`Ladder` is G2's callable for E1's hook (``Evaluator(..., ladder=Ladder(...))``;
``i_reply_to_l.md``). E1 calls it once per search row whose last attempt failed stage 1
with another label and did not time out, with a ``LadderContext``. The ladder climbs row
G2's four rungs in order (:data:`RUNG_NAMES`, by number) and returns the rung that cured
the point (0 for none) and the history E1 writes into the row's code-side slot
``recovery``. It uses only the context's two calls, ``solve`` and ``reopen``, so every COM
member a rung uses is E1's, except those :data:`RUNGS` names. The rungs, in COM terms:

1. ``resolve``: ``solve(start_x)`` (the restore of the last converged point), then, if
   that passed stage 1, ``solve(x)``.
2. ``halve``: ``solve(start_x)``, then ``2 ** HALVINGS`` equal steps along the segment to
   x, the last at exactly x; with one halving, the midpoint and then x. Continuous
   candidates only.
3. ``column``: ``solve(x, reset_columns=...)``: E1 writes x and releases, then runs
   ``cf.Reset()`` and ``cf.Run()`` on each column that failed by itself in the failed
   attempt's record. The other column actions of row G2 (clear estimates, lower damping,
   switch algorithm) and the choice among them by chapter 8's cases are named entries of
   :data:`RUNGS`, refused with their registry reason.
4. ``reopen``: ``reopen()``, then ``solve(x)`` from the base's stored solution.

Rules between the steps: a restore, or a step of rung 2 before x, that fails stage 1 ends
that rung (``failed``), and no step at x is made in it. A step at x that passes stage 1 is
the cure: it is the ladder's last call. A step at x labelled ``no_product`` ends the ladder
with rung 0 (``no_product`` gets no ladder, B1), and the result names that step
(``row_step``, item I2). A step that timed out ends the ladder at once, with no further
call on the context. Rungs 1 and 2 are skipped at the base row, whose x is the start
point. Rung 4 is skipped when the failed attempt started from a reopened ``base.hsc``. In
cold-per-evaluation mode only :data:`COLD_MODE_RUNGS` run. A rung whose action is not built
(:data:`RUNGS`) is refused.

The renderings are the orchestrator's answers to session L's brief
(``orch_decisions_l_ladder.md``, points 1 to 4), taken in auto mode for Haochen's
confirmation; each default stands in one named place below. The cold-mode ladder, the label
table and the budgets are set apart for his confirmation. Session L's own renderings, inside
those answers, are marked "(session L's rendering)" where they are coded: the
``hysys_gone`` probe, the version's integer-id suffix, the midpoint's clamp, the history's
shape and the ``ended`` values. Built and tested on the fake HYSYS backend and on stand-ins
only: no HYSYS run has used this module, and no probe has shown a rung curing a failed
point.

Item I4: any change of the ladder's rungs, order, budgets or label table changes
``Ladder.version``, which E1 hashes into ``evaluator_inputs_sha256``, and goes with a hand
bump of E1's ``EVALUATION_CODE_VERSION``, which gives the search a new identity (schemas
section 12: "The two version constants are bumped by hand when a code change can change a
row or a base case"). :func:`table_digest` hashes the table, and
``tests/optim/test_recovery.py`` pins it against the pair of versions, so a change of the
table without its bumps fails a test.
"""

from __future__ import annotations

import hashlib
import json
import math
import time
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from typing import Any

from sketch2sim.optim.evaluator import CHECK_ORIGINS, SEARCH_ORIGINS
from sketch2sim.optim.gate import FAILURE_LABELS

__all__ = [
    "BUILT_ACTIONS",
    "COLD_MODE_RUNGS",
    "HALVINGS",
    "LABEL_RUNGS",
    "LADDER_VERSION",
    "NO_LADDER_LABELS",
    "RUNGS",
    "RUNG_ACTIONS",
    "RUNG_NAMES",
    "RUNG_REOPENS",
    "RUNG_STEPS",
    "Action",
    "Ladder",
    "LadderResult",
    "failed_columns",
    "ladder_applies",
    "midpoint",
    "table_digest",
]

# -- the named places of the renderings (orch_decisions_l_ladder.md) ---------------------

LADDER_VERSION = "1"
"""The ladder's version (item I4): E1 hashes ``Ladder.version`` into
``evaluator_inputs_sha256``, so a ledger written under another ladder is refused at open.
Bumped by hand, with E1's ``EVALUATION_CODE_VERSION``, whenever the table changes."""

NO_LADDER_LABELS: tuple[str, ...] = ("timeout", "no_product")
"""The stage-1 labels that get no ladder: ``timeout`` (its one retry from a reopened base
is E1's, B7) and ``no_product`` (a converged point with no product flow, B1)."""

RUNG_NAMES: dict[int, str] = {1: "resolve", 2: "halve", 3: "column", 4: "reopen"}
"""Row G2's four rungs; the ladder climbs them by number, 1 to 4 (point 1)."""

RUNG_ACTIONS: dict[int, str] = {
    1: "resolve",
    2: "halve",
    3: "column_reset",
    4: "reopen",
}
"""The action of :data:`RUNGS` that ``_climb`` runs for each rung; its built flag gates the
rung. The order and each rung's steps live in ``_climb`` and ``_why_not``, so
:func:`_check_table` refuses any other mapping: a reorder or a new action is a change of the
code, with its hand bumps (item I4), not of this table."""

LABEL_RUNGS: dict[str, tuple[int, ...]] = {
    "column_unconverged": (1, 2, 3, 4),
    "recycle_unconverged": (1, 2, 4),
    "sentinel": (1, 2, 4),
    "balance": (1, 2, 4),
    "over_specified": (),
    "spec_not_met": (),
    "com_error": (),
}
"""G1's table (point 2, for Haochen's confirmation): the rungs each of the seven labels a
search row can reach the ladder with gets.

- ``column_unconverged``: a column failed with its feeds known (``gate.py``, point 2).
- ``recycle_unconverged``: no column failed by itself (by the precedence the label would
  otherwise be ``column_unconverged``).
- ``sentinel``: an unknown read with no column failing by itself; a column with an unknown
  feed is a victim.
- ``balance``: every unit reports converged and the balance is open; a re-solve changes no
  setting.
- ``over_specified``: a write HYSYS refused or a negative ``DegreesOfFreedom``, a property of
  a handle or a spec, which no rung changes.
- ``spec_not_met``: "a mismatch means the spec is not active" (row D1.1), a property of the
  manifest.
- ``com_error``: at the write step the case is held and the same write would raise again;
  at the solve and read steps a COM error of a live case (a HYSYS that has gone is the error
  exit there: E1's R3.1, and item I1 at the read step)."""

HALVINGS = 1
"""Rung 2 halves the step this many times: it walks to x in ``2 ** HALVINGS`` equal steps,
with one halving the midpoint and then x (point 1)."""

RUNG_STEPS: dict[int, int] = {1: 2, 2: 1 + 2**HALVINGS, 3: 1, 4: 1}
"""Each rung's budget in steps (``solve`` calls), point 3 (for Haochen's confirmation):
rung 1 the restore and x; rung 2 the restore and its steps to x (3 with one halving); rung 3
x with its columns reset; rung 4 x after the reopen. At most 7 solves and one reopen per
point after E1's attempts. A rung that would exceed its budget raises (a programming error,
which E1 turns into the error exit); :func:`_check_table` checks the budgets at import.
There is no per-run budget at M2."""

RUNG_REOPENS: dict[int, int] = {1: 0, 2: 0, 3: 0, 4: 1}
"""Each rung's budget in reopens: rung 4's one (point 3)."""

COLD_MODE_RUNGS: tuple[int, ...] = (1, 2, 3)
"""The rungs that run in cold-per-evaluation mode (point 1, for Haochen's confirmation).
There every attempt starts from a reopened ``base.hsc``, so ``start_x`` is the base x and a
cure is a warm step from the base x, not a single cold solve. Rung 4 is skipped there
anyway, as after every fresh start. An empty tuple gives cold mode no ladder."""

Member = tuple[str, str, str]
"""A COM member as the registry keys it: (object kind, member, access)."""


@dataclass(frozen=True)
class Action:
    """One action of a rung of row G2: its rung (1 to 4, in the row's order), its name, the
    COM members the action itself adds beyond E1's own writes, whether it is built, and,
    for one that is not, why it is refused."""

    rung: int
    name: str
    members: tuple[Member, ...]
    built: bool
    reason: str = ""


RUNGS: tuple[Action, ...] = (
    Action(1, "resolve", (), True),
    Action(2, "halve", (), True),
    Action(
        3,
        "column_reset",
        (
            ("column_flowsheet", "Reset", "call"),
            ("column_flowsheet", "Run", "call"),
            # item I3: E1 reads the cap of each reset column after its Run()
            ("column_flowsheet", "MaximumIterations", "get"),
        ),
        True,
    ),
    Action(
        3,
        "column_clear_estimates",
        (("column_flowsheet", "ClearAllEstimates", "call"),),
        False,
        "waits for a probe: column_flowsheet.ClearAllEstimates.call is tlb (listed in "
        "the type library, never executed); so is UpdateFromSolution.call",
    ),
    Action(
        3,
        "column_lower_damping",
        (
            ("column_flowsheet", "DampingFactor", "get"),
            ("column_flowsheet", "DampingFactor", "put"),
        ),
        False,
        "waits for a probe: column_flowsheet.DampingFactor.get is tlb and its put has no "
        "registry entry",
    ),
    Action(
        3,
        "column_switch_algorithm",
        (
            ("column_flowsheet", "ColumnAlgorithm", "get"),
            ("column_flowsheet", "ColumnAlgorithm", "put"),
        ),
        False,
        "waits for a probe: the ColumnAlgorithm put has no registry entry (the get is "
        "verified); section 7.5's targets, Modified HYSIM Inside-Out and Sparse "
        "Continuation, fit columns with internal exchangers or two liquid phases",
    ),
    Action(
        3,
        "column_chapter8_choice",
        (
            ("column_flowsheet", "EquilibriumError", "get"),
            ("column_flowsheet", "HeatSpecError", "get"),
        ),
        False,
        "waits for a probe: both reads are verified on a converged column only (P2), so "
        "reading them on a failed column is a first execution; with Reset the only built "
        "action there is nothing to choose",
    ),
    Action(
        4,
        "reopen",
        (
            ("simulation_case", "Close", "call"),
            ("application", "SimulationCases.Open", "call"),
            ("simulation_case", "Activate", "call"),
        ),
        True,
    ),
)
"""Row G2's ladder: "re-solve from the last converged state → halve the step toward the
requested point → column ``Reset`` / clear estimates / lower damping / switch algorithm →
reopen base", each action with the members it adds beyond E1's writes. An action is built
only when every member it adds is verified in the registry (a test checks it); a rung whose
action (:data:`RUNG_ACTIONS`) is not built is refused."""

BUILT_ACTIONS: frozenset[str] = frozenset(a.name for a in RUNGS if a.built)
"""The built actions: resolve, halve, column_reset and reopen."""


_BUILT_ORDER: dict[int, tuple[str, str]] = {
    1: ("resolve", "resolve"),
    2: ("halve", "halve"),
    3: ("column", "column_reset"),
    4: ("reopen", "reopen"),
}
"""The rungs as ``_climb`` and ``_why_not`` run them: (name, action) by number."""


def _check_table() -> None:
    """The table is consistent with the code: the four rungs and their actions as
    ``_climb`` runs them (:data:`_BUILT_ORDER`), no other built action on a rung, budgets
    that cover each rung's steps, and the labels of the gate."""
    order = {k: (RUNG_NAMES.get(k), RUNG_ACTIONS.get(k)) for k in _BUILT_ORDER}
    if (
        order != _BUILT_ORDER
        or set(RUNG_NAMES) != set(_BUILT_ORDER)
        or set(RUNG_ACTIONS) != set(_BUILT_ORDER)
    ):
        raise RuntimeError(
            "the rungs and their actions are those _climb runs: a reorder or a new "
            "action is a change of the code (item I4)"
        )
    names = {a.name: a for a in RUNGS}
    for rung, action in RUNG_ACTIONS.items():
        if action not in names or names[action].rung != rung:
            raise RuntimeError(f"rung {rung}'s action {action!r} is not in RUNGS")
    for action in RUNGS:
        if action.built and RUNG_ACTIONS.get(action.rung) != action.name:
            raise RuntimeError(
                f"{action.name} is marked built, but rung {action.rung} runs "
                f"{RUNG_ACTIONS.get(action.rung)!r}"
            )
    if HALVINGS < 1 or RUNG_STEPS[2] < 1 + 2**HALVINGS:
        raise RuntimeError("rung 2's budget does not cover its halvings")
    if RUNG_STEPS[1] < 2 or RUNG_STEPS[3] < 1 or RUNG_STEPS[4] < 1:
        raise RuntimeError("a rung's budget does not cover its steps")
    if RUNG_REOPENS[4] < 1:
        raise RuntimeError("rung 4's budget does not cover its reopen")
    if not set(LABEL_RUNGS) | set(NO_LADDER_LABELS) == set(FAILURE_LABELS):
        raise RuntimeError("the label table names exactly the gate's labels")


_check_table()


def table_digest() -> str:
    """The sha256 of the table that decides how the ladder climbs: the rungs in their order
    with their actions, the actions' members and which are built, the label table, the
    budgets, the halvings, the cold-mode rungs and the no-ladder labels (item I4). The
    reasons' wording is left out. The order and each rung's steps live in ``_climb``,
    which :func:`_check_table` holds the table to, so a change of the climbing code goes
    with a hand bump of :data:`LADDER_VERSION` too."""
    table = {
        "actions": [
            [a.rung, a.name, [list(m) for m in a.members], a.built] for a in RUNGS
        ],
        "cold_mode_rungs": list(COLD_MODE_RUNGS),
        "halvings": HALVINGS,
        "label_rungs": {k: list(v) for k, v in LABEL_RUNGS.items()},
        "no_ladder_labels": list(NO_LADDER_LABELS),
        "order": [[k, RUNG_NAMES[k], RUNG_ACTIONS[k]] for k in sorted(RUNG_NAMES)],
        "rung_reopens": {str(k): v for k, v in RUNG_REOPENS.items()},
        "rung_steps": {str(k): v for k, v in RUNG_STEPS.items()},
    }
    text = json.dumps(table, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(text.encode("ascii")).hexdigest()


# -- the rule and the pure helpers ---------------------------------------------------------


def ladder_applies(*, origin: str, label: str | None) -> bool:
    """Whether the ladder serves a point: a search row whose stage 1 failed with a label
    other than ``timeout`` and ``no_product``. ``label`` is the gate record's
    ``failure_label`` (None when stage 1 passed). An origin or a label outside the
    documents' lists is refused with ValueError."""
    if origin not in SEARCH_ORIGINS + CHECK_ORIGINS:
        raise ValueError(
            f"origin {origin!r} is none of {', '.join(SEARCH_ORIGINS + CHECK_ORIGINS)}"
        )
    if label is not None and label not in FAILURE_LABELS:
        raise ValueError(f"label {label!r} is none of {', '.join(FAILURE_LABELS)}")
    if label is None or origin in CHECK_ORIGINS:
        return False
    return label not in NO_LADDER_LABELS


def failed_columns(record: Mapping[str, Any], columns: Iterable[Any]) -> list[str]:
    """The columns that failed by themselves in a gate record: ``hidden.columns[name]``
    False with no feed of the column among ``hidden.unknown`` (the feed's ``MolarFlow``,
    the gate's known-read: ``gate.py``, point 2). ``columns`` are ``gate.Column``s (each
    with ``name`` and ``feeds``), in their order."""
    hidden = record.get("hidden") or {}
    flags = hidden.get("columns") or {}
    unknown = hidden.get("unknown") or []
    out = []
    for column in columns:
        if flags.get(column.name) is not False:
            continue
        feed_unknown = any(
            {"object": "stream", "name": feed, "member": "MolarFlow"} in unknown
            for feed in column.feeds
        )
        if not feed_unknown:
            out.append(column.name)
    return out


def _between(a: float, b: float, t: float) -> float:
    """The point at the fraction t from a to b, clamped to the segment (session L's
    rendering): a point between two points inside a box stays inside it, also where the
    arithmetic rounds a subnormal value away."""
    if t >= 1.0:
        return b
    value = (1.0 - t) * a + t * b  # no overflow where b - a would overflow
    return min(max(value, min(a, b)), max(a, b))


def midpoint(
    start: Mapping[str, float],
    x: Mapping[str, float],
    integer_ids: Iterable[str] = (),
    t: float = 0.5,
) -> dict[str, float]:
    """The point at the fraction ``t`` (default one half) from ``start`` to ``x``, for every
    id of ``x``. An integer id keeps x's value (rung 2 runs only when they are equal); each
    other value is clamped to the segment."""
    integers = set(integer_ids)
    out: dict[str, float] = {}
    for key, target in x.items():
        b = float(target)
        out[key] = b if key in integers else _between(float(start[key]), b, t)
    return out


def _same_point(a: Mapping[str, float], b: Mapping[str, float]) -> bool:
    return set(a) == set(b) and all(float(a[k]) == float(b[k]) for k in a)


def _plain(value: Any) -> Any:
    """A value as JSON holds it (a mapping, a list, a finite number, a string, a bool or
    None), or its text: the history must stay a JSON mapping."""
    try:
        json.dumps(value, allow_nan=False)
    except (TypeError, ValueError):
        return repr(value)
    return value


# -- the ladder ------------------------------------------------------------------------------


@dataclass(frozen=True)
class LadderResult:
    """What the ladder returns to E1: the rung that cured the point (0 for none), the
    history for the row's slot ``recovery``, and ``row_step``: when a step at the
    requested x converged with no product flow, that step as the context returned it,
    whose ``no_product`` record the row then carries (item I2; ``i_interface_change.md``,
    section 7, point 2); else None, and the row carries the failed attempt's record."""

    rung: int
    history: dict[str, Any] = field(default_factory=dict)
    row_step: Any = None


class _Stop(Exception):
    """A step ended the ladder (a timeout or a ``no_product`` step at x)."""

    def __init__(self, why: str) -> None:
        super().__init__(why)
        self.why = why


class _Climb:
    """One call of the ladder: the context, the history and the rungs' counters."""

    def __init__(self, ladder: Ladder, context: Any) -> None:
        self.ladder = ladder
        self.context = context
        self.x = dict(context.request.x)
        self.start_x = dict(context.start_x)
        self.steps: dict[int, int] = dict.fromkeys(RUNG_NAMES, 0)
        self.reopens: dict[int, int] = dict.fromkeys(RUNG_NAMES, 0)
        self.calls = 0  # the context's calls made, solve and reopen alike
        self.no_product_step: Any = None  # the step at x labelled no_product (I2)

    def _gone(self) -> bool | None:
        try:
            return bool(self.ladder.hysys_gone())
        except Exception:  # noqa: BLE001 - a probe that fails cannot tell
            return None

    def _call(self, entry: dict, rung: int, call: str, to: str, **kwargs: Any) -> Any:
        if call == "solve":
            self.steps[rung] += 1
            if self.steps[rung] > RUNG_STEPS[rung]:
                raise RuntimeError(f"rung {rung} exceeded its {RUNG_STEPS[rung]} steps")
        else:
            self.reopens[rung] += 1
            if self.reopens[rung] > RUNG_REOPENS[rung]:
                raise RuntimeError(
                    f"rung {rung} exceeded its {RUNG_REOPENS[rung]} reopens"
                )
        clock = self.ladder.clock
        began = clock()
        self.calls += 1
        if call == "solve":
            step = self.context.solve(
                kwargs["x"], reset_columns=kwargs.get("reset", ())
            )
        else:
            step = self.context.reopen()
        seconds = clock() - began
        record = step.record
        done: dict[str, Any] = {"call": call, "to": to}
        if call == "solve":
            done["reset_columns"] = list(kwargs.get("reset", ()))
            if kwargs.get("reset"):
                # item I3: E1 reads cf.MaximumIterations on each reset column after its
                # Run() and puts it on the step as column_caps
                done["column_caps"] = _plain(getattr(step, "column_caps", None))
        done.update(
            status=None if record is None else record.get("status"),
            label=None if record is None else record.get("failure_label"),
            timed_out=bool(step.timed_out),
            hysys_gone=self._gone(),
            seconds=seconds if math.isfinite(seconds) else None,
        )
        entry["steps"].append(done)
        if step.timed_out:
            raise _Stop("timeout")
        return step

    def solve_at(self, entry: dict, rung: int, to: str, x: Mapping[str, float], **kw):
        """A solve; returns True when its stage 1 passed. At the requested x, a step
        labelled ``no_product`` ends the ladder."""
        step = self._call(entry, rung, "solve", to, x=x, **kw)
        if step.record.get("status") == "ok":
            return True
        if to == "x" and step.record.get("failure_label") == "no_product":
            self.no_product_step = step
            raise _Stop("no_product")
        return False

    def reopen(self, entry: dict, rung: int) -> None:
        self._call(entry, rung, "reopen", "base")


class Ladder:
    """G2 for E1's hook: ``Evaluator(..., ladder=Ladder(hysys_gone=...))``.

    ``hysys_gone``, a callable with no argument, tells after each step whether HYSYS has
    gone (the driver passes ``lambda: session.app is None``): point 3 records it for each
    step, and the context exposes no such flag (session L's rendering; it is required, so
    that no driver forgets it). When it raises, the history records ``null``.
    ``integer_ids`` are the ids of the candidates whose values are whole numbers (default
    none; round one has none): rung 2 is not applicable when one of them differs between
    the start point and the request; an id that is no candidate is refused at the first
    call. ``clock`` times each step for the history (pass E1's clock).
    """

    def __init__(
        self,
        *,
        hysys_gone: Callable[[], bool],
        integer_ids: Iterable[str] = (),
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if not callable(hysys_gone):
            raise ValueError("hysys_gone must be callable")
        if isinstance(integer_ids, str):
            raise ValueError("integer_ids are a collection of ids, not one string")
        ids = tuple(sorted(set(integer_ids)))
        if any(not isinstance(i, str) or not i.strip() for i in ids):
            raise ValueError("integer_ids are the candidates' ids (non-blank strings)")
        if not callable(clock):
            raise ValueError("clock must be callable")
        self.integer_ids = ids
        self.clock = clock
        self.hysys_gone = hysys_gone

    @property
    def version(self) -> str:
        """:data:`LADDER_VERSION`, with the integer ids when there are any (session L's
        rendering): both decide rows, so E1 hashes them into ``evaluator_inputs_sha256``."""
        if not self.integer_ids:
            return LADDER_VERSION
        return f"{LADDER_VERSION};integer_ids={','.join(self.integer_ids)}"

    def __call__(self, context: Any) -> LadderResult:
        climb = _Climb(self, context)
        unknown = sorted(set(self.integer_ids) - set(climb.x))
        if unknown:
            raise ValueError(f"integer_ids {unknown} are not candidates of the request")
        label = context.label
        # the history's shape is session L's rendering: one entry per rung, always four
        history: dict[str, Any] = {
            "ladder": self.version,
            "label": label,
            "start": "fresh" if context.started_fresh else "warm",
            "cold": bool(context.cold),
            "start_x": dict(climb.start_x),
            "rungs": [],
            "ended": None,
        }
        applies = ladder_applies(origin=context.request.origin, label=label)
        ended: str | None = None
        cured = 0
        for rung in sorted(RUNG_NAMES):
            entry: dict[str, Any] = {
                "rung": rung,
                "name": RUNG_NAMES[rung],
                "result": None,
                "reason": None,
                "steps": [],
            }
            history["rungs"].append(entry)
            if ended is not None:
                entry["result"] = "not_reached"
                continue
            why = self._why_not(rung, climb, context, applies)
            if why is not None:
                entry["result"], entry["reason"] = why
                continue
            try:
                result = self._climb(rung, climb, entry, context)
            except _Stop as stop:
                entry["result"] = stop.why
                ended = stop.why
                continue
            entry["result"] = result
            if result == "cured":
                cured = rung
                ended = "cured"
        # "exhausted": at least one rung made a call and none cured; "no_rung": no rung
        # made a call (session L's rendering)
        history["ended"] = ended or ("exhausted" if climb.calls else "no_rung")
        return LadderResult(rung=cured, history=history, row_step=climb.no_product_step)

    # -- which rungs apply ------------------------------------------------------------------

    def _why_not(
        self, rung: int, climb: _Climb, context: Any, applies: bool
    ) -> tuple[str, str] | None:
        """Why a rung does not run here, as (result, reason); None when it runs."""
        if not applies:
            return ("not_applicable", "the ladder serves no such point (row G2)")
        if rung not in LABEL_RUNGS[context.label]:
            return ("not_applicable", f"label {context.label} gets no rung {rung}")
        action = next(a for a in RUNGS if a.name == RUNG_ACTIONS[rung])
        if not action.built:
            return ("refused", action.reason)
        if context.cold and rung not in COLD_MODE_RUNGS:
            return ("skipped", "cold-per-evaluation mode (COLD_MODE_RUNGS)")
        if rung in (1, 2) and _same_point(climb.start_x, climb.x):
            return ("skipped", "the request is the last converged point")
        if rung == 2:
            moved = [
                i
                for i in self.integer_ids
                if float(climb.start_x[i]) != float(climb.x[i])
            ]
            if moved:
                return (
                    "not_applicable",
                    f"an integer candidate differs between the start and x: {moved}",
                )
        if rung == 3 and not failed_columns(context.record, context.columns):
            return ("not_applicable", "no column failed by itself")
        if rung == 4 and context.started_fresh:
            return (
                "skipped",
                "the failed attempt started from a reopened base.hsc",
            )
        return None

    # -- the rungs ----------------------------------------------------------------------------

    def _climb(self, rung: int, climb: _Climb, entry: dict, context: Any) -> str:
        """Run one rung; returns ``cured`` or ``failed`` (a timeout or a ``no_product``
        step at x raises :class:`_Stop`)."""
        x = climb.x
        if rung in (1, 2):
            if not climb.solve_at(entry, rung, "start", climb.start_x):
                entry["reason"] = "the restore of the last converged point failed"
                return "failed"
            if rung == 1:
                return "cured" if climb.solve_at(entry, 1, "x", x) else "failed"
            legs = 2**HALVINGS
            for k in range(1, legs):
                point = midpoint(climb.start_x, x, self.integer_ids, k / legs)
                to = "midpoint" if legs == 2 else f"step {k}/{legs}"
                if not climb.solve_at(entry, 2, to, point):
                    entry["reason"] = f"the {to} failed"
                    return "failed"
            return "cured" if climb.solve_at(entry, 2, "x", x) else "failed"
        if rung == 3:
            columns = failed_columns(context.record, context.columns)
            entry["columns"] = columns
            entry["refused"] = [
                {"action": a.name, "reason": a.reason}
                for a in RUNGS
                if a.rung == 3 and not a.built
            ]
            reset = tuple(columns)
            return (
                "cured" if climb.solve_at(entry, 3, "x", x, reset=reset) else "failed"
            )
        climb.reopen(entry, 4)
        return "cured" if climb.solve_at(entry, 4, "x", x) else "failed"
