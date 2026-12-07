"""The command's stage ``loop``: from D0's completed case to ``built.hsc`` and the export parts.

Brief B-S1, steps 7, 8 and 10, with amendment 4, items 4, 7 and 10. In order:

1. The inputs: D0's newest record whose completed case exists, the fork's build and its
   IR, the case (:mod:`.case`), the slots the filler fills (without those this stage
   owns: :data:`LOOP_OWNED`) and the answers by slot, kept in ``slots.json`` (a gauge
   pressure made absolute by ``case_basis.to_kpa_abs``, else listed with why). Checked
   before HYSYS, each a named stop: ``case_basis``, the component read, the workbook's
   utilities (review 3, should-fix 6). Before them, the fork's build, read through the
   fold as stage ``d0`` read it (:func:`fork_record`), passes the stops of the fork's
   build itself, as in stage ``d0`` (``d0_driver.stop_on_fork_build``: ``fork_skipped``,
   then ``drawn_recycle``; amendment 26, 26.6, item 5).
2. The build's own writes (amendment 4, item 7), classed by code: one of a dropped class
   goes to ``dropped_drawing_values.json`` with origin ``fork_build`` (its place, class
   and unit, never its value). A column specification among them is switched off with
   the others below; one on a stream variable is erased through the door once the case
   is open; any other is a named stop before HYSYS (review 3, should-fix 8 (b)).
3. A copy of D0's completed case, ``loop/<run_id>/work.hsc``, opened in a session; the
   boiling points and molecular weights read (``properties``, through members a probe
   has verified; a missing one is a named stop), the claim's gate inputs built and
   checked once as the release builds them (:func:`gate_claim`: the named stop
   ``gate_inputs_invalid`` before any write; amendment 205, 205.3, item 2), and a feed
   given in mass units converted to kmol/h and mole fractions with them
   (``case_basis.mass_to_molar_feed``).
4. The column, with the solver free: a total condenser's type (``CondenserType``, never
   under the hold), the start cap from ``defaults.csv``, a partial condenser's
   temperature specification created when it is missing (as D1 does: ``Specifications.
   Add`` with ``clmtempspec``, bound to the condenser's stage); then, under one hold,
   every specification off, so that no goal of the fork's build or of D0 acts during
   the pre-round (review 3, should-fix 8 (c)).
5. The fill (the reader and A1 when a ``run_agent`` is given; else the fallback from the
   answers and ``defaults.csv``). A D0 record with a Recycle (the long order) or a
   plug-flow bed (the reaction part) needs R-S1's step modules (``recycle_step``,
   ``reaction_step``: ``LoopDeps``' own, else imported) and, for a bed, the reactions
   file (``--reactions``); a missing one is a named stop before HYSYS (``long_order``,
   ``reaction_part``: :func:`stop_on_other_order`), and so are a reactions file that
   R-S1's ``read_reactions`` refuses (``reactions_file``), a reaction whose law R-S1's
   ``build_law`` refuses (``reaction_law``: amendment 70, 70.7, item 1 (b)), a listed
   Recycle without its place in the handle table (``recycle_places``) and a closing
   order that refuses the record or leaves out a Recycle (``closing_order``:
   :func:`long_order_plan`); so is a unit of a type the chain does not build
   (``no_template``, REVIEW_C's R26). So is a product that leaves the column neither at
   the top nor at the bottom
   (:func:`overhead_draw`, ``product_not_overhead``): the start rules below hold for a
   product at the top or at the bottom. The working case as opened is the checkpoint
   ``d0``.
6. The parts of ``STRUCTURE.md`` 6.1 (:func:`order_of_parts`) on
   :class:`.free_rounds.FreeRounds`. The short order, with no Recycle: ``round0``,
   [``reaction``], ``column``, ``open_loop``. The long order: ``round0``,
   [``reaction``], ``column_start``, ``open_loop``, ``recycle:<id>`` for each Recycle
   whose loop holds no column, [``reaction_resize``], ``column_final``,
   ``recycle:<id>`` for each loop through a column, [``reaction_closed``] (R-S1's
   closing order; the parts in brackets with a plug-flow bed). ``round0`` writes every
   filled value but the column's specifications under one hold and one release, so
   that the column feed is solved (its pass test: each of its slots has a write since
   the last reset and its latest write reads ok, :class:`.free_rounds.WriteTally`); in
   the long order every Recycle's seed (R-S1's ``seed``, the cold seed for each: the
   values agent gives no tear estimate yet) goes under that same hold after the slot
   values, by ``step:recycle``, a tee's split in a write of its own with the solver
   free, and the part also needs the seed of the case as it stands. ``column`` reads
   the feed's flow and mole fractions for the start pair (``templates.start_pair``: D
   = F z / x_D, with z the light key's fraction, the reflux ratio from
   ``case_basis.default_reflux`` on ``case_basis.alpha_from_boiling_points``; the
   heavy key is the component that boils next above the light key among the components
   present in the column's feed, R35 (:func:`keys_of`); for a product drawn at the
   bottom, the rule of :mod:`.start_rule` (H6: the product the heavy key, B = F z / x_B,
   D = F - B), each of whose stops is named by its code; an error of ``case_basis`` is a
   named stop) and runs the column step (:func:`.column_step.run`: the column reset
   through the door, the start pair, then the final pair, purity with the reflux ratio,
   once the start pair has solved), passed when :func:`.column_step.column_state` reads
   it converged with the final pair active; in the long order ``column_start`` runs the
   start half alone (passed converged on its pair:
   :func:`.free_rounds.pass_column_start`) and ``column_final`` the final half where
   the column reads converged and both halves where it has not (amendment 89, 89.3,
   item 1), on the parameters of the start half's call that the column stands on, the
   rule's own for both halves (:func:`half_by_state`; passed as ``column``).
   ``open_loop`` has no action and passes when the status reads solved with every
   Recycle ignored. A part ``recycle:<id>`` closes its
   Recycle (R-S1's ``close`` with its cap row) and passes when HYSYS reads it and each
   Recycle closed before it converged and the column converged (the state as read
   after any action: a write or a cap closes a loop too; the step's own verdict,
   ``pass_recycle``, goes with the detail). A reaction part runs R-S1's ``reaction``
   step in the part's mode (``step_calls.REACTION_PARTS``) and passes on its record
   (``pass_reaction``); ``reaction_closed`` also needs the column and every Recycle
   converged. Each of R-S1's steps runs in a door block of its own by
   ``step:<name>``, its whole record kept under the step record's ``result`` (H4,
   question 2). A part that fails gets the builder's free rounds (6.3; the drawing goes
   with them only with ``--drawing-to-builder``), or the fixed menu (6.5: the agents
   off, ``--free-rounds off``, or, for the rest of the run, a builder's call that ends
   in the harness's fallback, whatever its reason: ``rejected_3``, ``deadline``,
   ``llm_error``, ``pin_not_kept`` or ``llm_disabled``): reset to the last checkpoint
   and run again, the cap raised once (a column part: its step again at
   ``COLUMN-CAP-FINAL``; a Recycle's part: its close again from the last checkpoint at
   R-S1's RECYCLE-CAP-MAX), stop. A passed part saves ``checkpoints/<part>.hsc``
   (``recycle_<id>.hsc`` for a Recycle's part); a limit of 6.4 (the wall deadline less
   the end reserve, the call limit (at most ``free_rounds.CALL_LIMIT``, 110 since
   amendment 200, 200.1, item 2) or a development try's override (amendment 96, 96.4), a
   release past its own deadline) ends the build unsolved.
7. When the build has solved: the export parts in ``loop/<run_id>/export/``
   (``gate_inputs.json``, ``lookup.json``, ``physical.json``, ``spec_manifest.json`` and
   ``base_reads.json``: ``STRUCTURE.md`` 4.6, the forms of ``BASE_FOLDER.md``), read from
   the open case, with every value the door wrote; then ``built.hsc`` saved with the
   solver free and hashed after ``Close``. ``loop_result.json`` ends the stage, solved
   or not, with the fields of 4.6 (``rounds.jsonl`` and ``steps/<n>_<step>.json`` hold
   the rounds). Acceptance, the base folder and the dry run are later stages (A-S1);
   ``accept.accept`` stays a bench check off the chain's path.

The stage returns an outcome word that the command maps to its exit code.
"""

from __future__ import annotations

import base64
import hashlib
import json
import math
import os
import re
import shutil
import time
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from ..hysys import SessionError, SessionTimeout, StartRefused
from ..hysys.com_facts import load_registry
from . import column_step, components, d0_driver, start_rule, step_calls, web_values
from .accept import (
    MissingMolecularWeight,
    base_reads_key,
    lookup_for,
    manifest_for,
    molecular_weights_for,
    physical_for,
    read_streams,
)
from .answers import AnswerSheet, carries_value
from .case import (
    CONDENSER_TEMPERATURE,
    CaseObjects,
    answers_by_slot,
    case_from_d0,
    ids_of,
)
from .free_rounds import (
    CALL_LIMIT_ENV,
    FreeRounds,
    Part,
    Slots,
    StepTable,
    Stop,
    WriteTally,
    call_limit,
    call_limit_override,
    finite,
    pass_column,
    pass_column_start,
    pass_open_loop,
    pass_reaction,
    pass_recycle,
)
from .loop import (
    RepairAction,
    active_specs,
    every_spec,
    switch_pair,
    wanted_specs,
)
from .proposals import Proposal, check_proposal
from .status import CasePlan, Lookup, UnsolvedReport, make_lookup, read_status
from .templates import (
    TEMPLATES,
    calls_per_part,
    column_cap,
    load_defaults,
    purity_halvings,
    purity_steps,
    reflux_raise_count,
    reflux_raise_factor,
    release_deadline_s,
    slot_for,
    start_pair,
)
from .templates import slot as template_slot
from .values_agent import (
    SPEC_CLASSES,
    SlotInstance,
    answer_entries,
    composition_names,
    fallback_fill,
    fill,
    instances_for,
    write_dropped,
)
from .writer import READ_BACK_S, REL_TOL, Door, DoorItem, solver_free

START_PAIR = ("reflux_ratio", "distillate_rate")
SWITCH_UNREAD = "switch_unread"
"""The stop of the cure's switch in part ``reaction_closed`` where the start pair's
specifications read no value to keep, or the rule's parameters of the column are not
known: the part fails on it, and the fixed menu or the free rounds take it."""
KEPT_GOAL_REF = "kept: the specification CurrentValue read at the switch"
"""The ref of a start goal that a rule's call writes at the value that the cure's switch
read from its specification and kept (the switch's own call, the repair's calls on the
switch's parameters): no rule computed it, so the start rule's formulas are not its ref
(amendment 128, 128.12, item 5)."""
RETAKE_RULE = "D = (F z - V y_V) / x_D"
"""The distillate rate of part ``column_final``'s retake (amendment 214, part A): the light
key that the column's feed brings (its flow F and its fraction z of the product's
component), less what the column's vapour product takes (its flow V and its fraction
y_V; V is 0 where the column has none), at the sheet's purity x_D; the reflux ratio's
start goal of the first call is kept (:func:`retake_goal`)."""
RETAKE_REF = f"retake at column_final: {RETAKE_RULE}"
"""The ref of the distillate rate's start goal that the retake writes: it names the
retake, its part and its rule."""
RETAKE_FILE = "start_pair_retake.json"
"""The record of a retake, beside ``start_pair.json``, which the retake never rewrites; a
later retake of the same run writes ``start_pair_retake_<n>.json``."""
RETAKE_SKIPS = {
    "column_not_converged": "the column does not read converged after the first call",
    "not_the_rules_start": (
        "the start call that stands is not the rule's own since the last reset"
    ),
    "retaken_since_reset": "a retake has been made since the last reset",
    "bottom_product": "the product leaves at the bottom of the column",
    "no_time": (
        "the part's time left is under the seconds of one call of both halves without"
        " a reset"
    ),
    "read_failed": "a read of the retake raised an error",
    "read_unknown": "a read of the retake is unknown or not finite",
    "no_heavy_key_left": (
        "the feed's components that boil above the light key do not hold the"
        " distillate's impurity at the sheet's purity: no heavy key is left for a bottoms"
    ),
    "no_bottoms": "the feed less the vapour product and the distillate leaves no bottoms",
    "outside_slot_range": (
        "the distillate rate lies outside the range of the slot start_distillate_rate"
    ),
    "same_goal": (
        "the distillate rate equals the goal that stands, within the door's tolerance"
    ),
}
"""Why part ``column_final``'s retake is skipped (the event ``column_retake_skipped``): a
gate after the first, or a guard (amendment 214, part A, A2 and A4). Each skip returns
the first call's record as the part's result; none stops the run."""
FINAL_PAIR = ("purity", "reflux_ratio")
LOOP_OWNED = frozenset(
    {
        "condenser_type",
        "start_reflux_ratio",
        "start_distillate_rate",
        "final_recovery",
        "final_reflux_ratio",
    }
)
"""Column slots this stage fills itself: the condenser type (written with the solver free),
the start pair (a rule), and the final pair's reflux ratio, which is the start pair's
(one specification) and its recovery (not in the final pair)."""
COLUMN_ENERGY_NAMES = ("Q-Condenser", "Q-Reboiler")
"""The energy streams of the condenser and the reboiler of the fork's distillation
template."""
OPEN_S = 120.0
COLUMN_S = 120.0
EXPORT_MEASURED_S = 0.311
"""What runs after the save of ``built.hsc`` with no deadline of its own, as measured in
B-S1's task 7 (``B-S1.md``, section "Budgets and caps"): 0.311 s from the event
``save_as`` (t 107.597 s) to the event ``built`` (t 107.908 s) of loop run
20261202T234216Z-9b8344 in ``runs/new_p5_20261202T2313Z/spec_loop_log.jsonl`` (machine
B). The span holds the lookup, the export parts, the done read, the close and the hash of
``built.hsc``; the close is counted again under its own deadline, on the safe side."""
END_RESERVE_S = 900.0
"""Kept from the wall deadline after the loop (amendment 22, 22.4, item 5): at least the
deadlines it covers plus :data:`EXPORT_MEASURED_S`. They are the save of ``built.hsc``
and the close, each under :data:`OPEN_S` (120 s), and the worst quit of the session with
each command of the process table at its timeout (60 s; amendment 26, 26.9, item 4):
634 s. That quit runs ``Quit`` for up to ``quit_wait_s`` (90 s); its watchdog's kill
(``Get-Process``, ``taskkill``); a wait of up to ``kill_wait_s`` (30 s) for the process to
leave, whose last look (``tasklist``, ``Get-Process``) starts up to ``poll_s`` (2 s) after
the wait; then a second kill and a second such wait. That is 874.311 s in all. The 25.7 s
above it are for a larger flowsheet's export. A stated limit: when the watchdog's kill
fails while ``Quit`` does not return, nothing bounds the quit, and the wall ends the run
(exit 11)."""
CONDENSER_TOTAL = 1


# -- a round's own HYSYS deadlines (amendment 24, 24.8, item 1) ----------------------------

ROUND0_WRITES = 5
"""The door's writes and blocks of round 0's action, at most: the erase of the dropped
specifications (a block), the column's preparation (two writes), the values (one write,
with the Recycles' seeds under its hold in the long order) and the values written with the
solver free (a tee's split)."""
COLUMN_HALF_WRITES = {"both": 4, "start": 3, "final": 2}
"""The door's writes of one call of the column step, by half (``column_step``): the start
half prepares the column (two writes) and, after the column's reset, switches the start
pair on (one write); the final half writes the cap and switches to the final pair (a write
each); half ``both`` makes the start half's writes and the switch."""
COLUMN_HALF_RUNS = {"both": 2, "start": 1, "final": 1}
"""The column's ``Run`` calls of one call of the column step, by half."""


def column_call_s(half: str, write_s: float, *, reset: bool = True) -> float:
    """The HYSYS deadlines of one call of the column step on ``half``: each write
    (``write_s``: its release and its read-backs), the column's reset (:data:`COLUMN_S`) in
    a half that starts the column (``reset`` False: the cure's switch, which keeps the
    column's estimates), and each ``Run`` (``column_step.RUN_S``). The ramp of
    the purity goal after a switch (amendment 80, 80.3, item 3) is not counted here: the
    step makes each of its writes and runs only where the time left before the free
    rounds' deadline holds it (``column_step.run``, ``time_left``)."""
    reset_s = COLUMN_S if half in ("both", "start") and reset else 0.0
    return (
        COLUMN_HALF_WRITES[half] * write_s
        + reset_s
        + COLUMN_HALF_RUNS[half] * column_step.RUN_S
    )


@dataclass(frozen=True)
class RoundDeadlines:
    """The HYSYS deadlines of one round of the free-round engine, by part and kind: the
    engine's ``round_hysys_s`` (amendment 24, 24.8, item 1). Read from the constants that
    the round's calls run under: ``write_s``, one write or block of the door (the release,
    ``release_deadline_s``, then the read-backs, ``writer.READ_BACK_S``); ``io_s``, one save,
    close or open (:data:`OPEN_S`); ``steps``, the longest step that a free round may call
    in each part; ``actions``, each part's own action, which a part runs first (kind
    ``fixed``; amendment 76, 76.4, item 2 (d)). A free round makes one action (a
    write, a cap, a step or a reset); the fixed menu resets and runs the part's action, or
    raises a cap (a write, or the part's own raise: a reset and the part's ``raises``,
    else its action); a passed part then saves its checkpoint. A sum of the deadlines of
    single calls, not a forecast; no cap and no deadline changes. R-S1's close counts its
    whole wait (amendment 87, 87.3; :func:`close_wait_s`): a part ``recycle:<id>``'s
    action at the default cap, its free round's call and the fixed menu's raise at
    RECYCLE-CAP-MAX. Stated limits: the reads between the calls are not counted, those
    with no deadline and those that stand under the door's read-back deadline since
    amendment 114, 114.2, item 3 alike (the reads after a release where a block's opener
    asks for them, ``block_after_release``, and a guarded call's start digest); R-S1's
    other steps count as one block of the door each, since their own
    deadlines inside a step are R-S1's; a write or a block made while a Recycle iterates
    counts the door's own deadline, not the raised one that it stands under
    (:class:`LoopDeadline`). So part ``reaction_closed``'s action deadline holds the cure's
    two column halves and, for each of its two calls of reaction, one settle and one
    block; R-S1's further releases inside a call are not counted and are bounded only by
    the wall watchdog until L3 (amendment 127, 127.3, item 5 (a)); since 87.3 that holds
    within a pass, as between R-S1's passes its own check reads the door's time left
    (:meth:`.writer.Door.time_left`: the free rounds' deadline less the clock) and
    stops a further pass that the time left does not hold (the row
    ``BED-PASS-TIME-MARGIN``; the confirmation of the 87.3 port, should-fix 1). The
    stage's wall less its end reserve must hold round 0's fixed check before round 0
    starts: with the row ``RELEASE-S`` at 240 s round 0's action counts 1500 s and its
    check, with the checkpoint's save, 1620 s (the short order's part ``column``: 1560 s
    and 1680 s), so the loop stage's wall must be at least 2520 s (42 minutes, with the
    end reserve :data:`END_RESERVE_S`) plus the time before round 0, which the code does
    not fix; on less, the stage stops before round 0 with "wall deadline (less the end
    reserve)". In the same way the cure's action in part ``reaction_closed`` counts
    2820 s and its check 2940 s (1740 s and 1860 s with ``RELEASE-S`` at 120 s). Those
    figures, and the margin of one call of reaction that the column step's time left
    keeps in part ``reaction_closed``, leave out the two read-back deadlines of each
    guarded call (its start digest and the reads after its counted release): with
    ``writer.READ_BACK_S`` at 60 s the cure may wait up to 240 s more than it counts, and
    its last call up to 120 s more than that margin (the review of b-s1-m114b,
    should-fix 3; counting them would change when a round starts, which waits for a
    ruling). No line of the plan gives the loop stage less than the chain's cap, 180
    minutes since amendment 201, 201.1, item 2, 90 before it (amendment 129, 129.2, item
    4; amendment 133, 133.6, item 2)."""

    write_s: float
    io_s: float
    steps: Mapping[str, float]
    actions: Mapping[str, float]
    raises: Mapping[str, float] = field(default_factory=dict)
    """Each part's own raise of the fixed menu where it is not its action run again: a
    part ``recycle:<id>``'s close at RECYCLE-CAP-MAX (87.3)."""

    def __call__(self, part: str, kind: str) -> float:
        reset = 2 * self.io_s  # a reset's close and open
        action = self.actions.get(part, 0.0)
        if kind == "fixed":  # the part's own action, before any round (76.4, 2 (d))
            work = action
        elif kind == "reset_and_run":
            work = reset + action
        elif kind == "raise_cap_once":
            work = max(self.write_s, reset + self.raises.get(part, action))
        else:  # a free round
            work = max(self.write_s, reset, self.steps.get(part, 0.0))
        return work + self.io_s  # the checkpoint's save after a pass


class LoopStop(d0_driver.D0DriverStop):
    """A named stop of the loop stage: ``questions.json`` says what it needs."""

    def __init__(
        self, code: str, message: str, questions: Sequence[Mapping[str, Any]] = ()
    ):
        super().__init__(message, questions)
        self.code = code


def answers_unused(
    unmapped: Sequence[Mapping[str, Any]], proposals: Sequence[Proposal]
) -> list[dict[str, str]]:
    """``loop_result.json``'s ``answers_unused`` (amendment 26, 26.4, item 7): one
    ``{"id", "reason"}`` for each answer of the sheet that no slot holds and no derived
    entry names (:attr:`case.SlotAnswers.unmapped`, with its reason) and that no
    accepted proposal cites (the fill's values and every value the door wrote, by the
    ids their refs name). It stops nothing: an answer that a run does not use is never
    silent."""
    cited = {ident for p in proposals for ident in ids_of(str(p.ref))}
    return [
        {"id": str(u["id"]), "reason": str(u["reason"])}
        for u in unmapped
        if str(u["id"]) not in cited
    ]


def sheet_purity(product: Mapping[str, Any]) -> float:
    """The product's purity on the sheet. A DEFAULT row carries none, and no row of
    ``defaults.csv`` gives a purity: the stage asks for it by D0's named stop
    ``stage_inputs_missing``, before HYSYS (no new stop: amendment 205, 205.3, item 3)."""
    entry = product.get("purity")
    if carries_value(entry):
        return float(entry["value"])
    rule = entry.get("rule") if isinstance(entry, Mapping) else None
    raise d0_driver.StageInputsMissing(
        f"the answer sheet's product {product.get('stream')!r} gives no purity (a"
        f" DEFAULT row, rule {rule!r}, carries no value, and no row of defaults.csv"
        " gives a purity)",
        [
            {
                "id": "q_product_purity",
                "about": str(product.get("stream")),
                "asked": "the product's purity as a mole fraction (answers.json,"
                " product.purity)",
            }
        ],
    )


@dataclass
class LoopDeps:
    """What the stage takes that a test replaces or that arrives at merge 1."""

    session_factory: Callable[[Callable[[str, dict], None]], Any]
    image: Path
    settings: Path
    run_agent: Callable[..., Any] | None = None
    agent_ctx: Any = None
    case_basis: Any = None
    properties: (
        Callable[[Any, Sequence[str]], Mapping[str, Mapping[str, Any]]] | None
    ) = None
    reactions: Path | None = None
    """The user sheet's ``reactions.json`` (``--reactions``), for the reaction step."""
    reaction_step: Any = None
    """R-S1's ``reaction_step`` (a test gives a stand-in with its signatures); None: it is
    imported when the D0 record holds a plug-flow bed (:func:`r_s1_steps`)."""
    recycle_step: Any = None
    """R-S1's ``recycle_step``, as ``reaction_step``: imported when the D0 record holds a
    Recycle."""
    free_rounds: str = "on"
    """``--free-rounds``: ``"on"``, the builder's free rounds when a part fails its pass
    test (with ``run_agent``); ``"off"``, the fixed menu (``STRUCTURE.md`` 6.5)."""
    book: str = "closed"
    """``"open"`` in an open-book run (``--drawing-to-builder`` or ``--web``; section 9)."""
    drawing_to_builder: bool = False
    """``--drawing-to-builder``: the builder's calls carry the drawing (open book)."""
    builder_try_s: float | None = None
    """The free rounds' try length (s), when given (``__main__.agent_seam`` gives the
    harness pin's with ``--agents on``). None: the stage asks :func:`builder_try_s` when
    the agents are on (R39; :func:`loop_try_s`)."""
    web: Any = None
    """``--web``: C-R's web wrapper over the run folder, built by the command with both
    parts of the web block list (``__main__.web_seam``); the stage's web step runs
    through it (:func:`web_step`). None: no web step. It needs ``run_agent``."""

    def __post_init__(self) -> None:
        if self.web is not None and self.run_agent is None:
            raise ValueError("the web step (--web) needs the builder: run_agent")


@dataclass
class PlainChooser:
    """The repair chooser of a run without A-S3: reset and run, then raise the cap once,
    then stop. Its order is the fixed menu of the parts (``STRUCTURE.md`` 6.5): the
    stage gives it to :class:`.free_rounds.FreeRounds` as ``fixed_order``."""

    order: tuple[str, ...] = ("reset_and_run", "raise_cap_once", "stop")
    asked: list[int] = field(default_factory=list)

    def __call__(
        self, report: UnsolvedReport, round_: int, history: Sequence[RepairAction]
    ) -> RepairAction:
        self.asked.append(round_)
        kind = self.order[min(round_ - 1, len(self.order) - 1)]
        return RepairAction(kind, reason="the plain chooser's fixed order")


# -- the inputs ------------------------------------------------------------------------------


def completed_case(folder: Any, record: Mapping[str, Any]) -> Path | None:
    """D0's completed case (``completed_case``: its path relative to the run folder, its
    size and SHA-256), when the file is there with that hash."""
    entry = record.get("completed_case")
    if not isinstance(entry, Mapping) or not isinstance(entry.get("path"), str):
        return None
    path = Path(folder.path) / entry["path"]
    if not path.is_file():
        return None
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return path if digest == entry.get("sha256") else None


def _d0_folded(record: Mapping[str, Any]) -> bool:
    """Whether D0 ran on a folded copy: its record's case lies in a fold folder of
    ``fork/outputs`` (amendment 20, 20.2.2, point 7)."""
    case_path = (record.get("inputs") or {}).get("case_path")
    if not isinstance(case_path, str):
        return False
    return Path(case_path).parent.name.startswith(d0_driver.FOLD_PREFIX)


def fork_record(
    folder: Any, record: Mapping[str, Any], sheet: AnswerSheet
) -> tuple[d0_driver.ForkBuild, dict[str, Any] | None]:
    """The fork's build and step 7 as stage ``d0`` gave them to D0 (amendment 20, 20.2.2,
    point 9): read through ``d0_driver.fork_fold``, the function stage ``d0`` reads it
    through, so that the case, the slots and the product's stream agree with D0's record.
    D0's record must name the same fold: its case in a fold folder exactly when the fold
    folds something, and then the folded step 7's and step 9's SHA-256 in its
    ``inputs.hashes``; else the named stop ``fold_disagrees``. A return that the fold does
    not take is its named stop, as in stage ``d0``. Without the fork's step 9 (a run folder
    with step 7 only), step 7 is read as it is, and only a D0 record without a fold is
    taken."""
    from ..completion_run import IR_FILES
    from . import reflux_fold

    build = d0_driver.read_fork_build(
        Path(folder.fork_output_dir) / d0_driver.SCRIPT_NAME
    )
    view_path, topology_path = (Path(folder.fork_log_dir) / n for n in IR_FILES)
    folded_in_d0 = _d0_folded(record)

    def disagrees(why: str) -> LoopStop:
        return LoopStop(
            "fold_disagrees",
            f"the fork's record, read through the fold, does not agree with D0's record: {why}",
            [
                {
                    "id": "q_fold",
                    "about": "fold",
                    "asked": "a D0 run on the fork's record as stage d0 folds it",
                    "why": why,
                    "d0_case": (record.get("inputs") or {}).get("case_path"),
                }
            ],
        )

    if not (view_path.is_file() and topology_path.is_file()):
        if folded_in_d0:
            raise disagrees(
                "D0 ran on a folded case, and the fork's step 7 or step 9 is missing"
            )
        view = (
            json.loads(view_path.read_text(encoding="utf-8"))
            if view_path.is_file()
            else None
        )
        return build, view
    view = json.loads(view_path.read_text(encoding="utf-8"))
    topology = json.loads(topology_path.read_text(encoding="utf-8"))
    fold = d0_driver.fork_fold(build, sheet, view, topology)
    if fold.folds and not folded_in_d0:
        raise disagrees("the fold folds a return, and D0 ran on the fork's own case")
    if folded_in_d0 and not fold.folds:
        raise disagrees("D0 ran on a folded case, and the fold folds nothing")
    if fold.folds:
        hashes = (record.get("inputs") or {}).get("hashes") or {}
        for key, data in (("unit_view", fold.unit_view), ("topology", fold.topology)):
            digest = hashlib.sha256(reflux_fold.dump_json(data)).hexdigest()
            if hashes.get(key) != digest:
                raise disagrees(
                    f"D0's {key} is not the folded file's (SHA-256 {hashes.get(key)!r},"
                    f" the fold gives {digest!r})"
                )
    return fold.build, fold.unit_view


def find_d0_record(folder: Any) -> tuple[Path, dict[str, Any]]:
    """D0's newest record in ``d0/`` whose completed case is there, unchanged."""
    found = []
    for path in sorted((Path(folder.path) / "d0").glob("*/d0_record.json")):
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if completed_case(folder, record) is not None:
            found.append((path, record))
    if not found:
        raise LoopStop(
            "no_d0_case",
            "the run folder holds no D0 record with a completed case: run --stage d0 first",
            [
                {
                    "id": "q_d0",
                    "about": "d0",
                    "asked": "a completed D0 stage in this run folder",
                }
            ],
        )
    return found[-1]


_SPEC_ITEM = re.compile(r"Specifications\.Item\(\s*['\"]([^'\"]+)['\"]")
_ERASABLE = re.compile(
    r"\b(MaterialStreams|EnergyStreams)\.Item\(\s*['\"]([^'\"]+)['\"]\s*\)"
    r"\.(\w+)\.(?:SetValue\s*\(|Value\s*=)"
)
_STREAM_WORDS = {"MaterialStreams": "stream", "EnergyStreams": "energy_stream"}


def classify_fork_write(write: Mapping[str, Any]) -> dict[str, Any]:
    """The class of one value the fork's build wrote, read from its code (never its
    value): a column specification by its name, else by the member written."""
    code = str(write.get("code", ""))
    spec = _SPEC_ITEM.search(code)
    unit = next(iter(re.findall(r",\s*['\"]([^'\"]*)['\"]\s*\)", code)), "")
    if spec:
        name = spec.group(1)
        low = name.lower()
        if "reflux" in low:
            cls = "reflux"
        elif "boil" in low:
            cls = "boil_up"
        elif "temp" in low:
            cls = "temperature"
        elif "frac" in low or "purity" in low:
            cls = "purity"
        else:
            cls = (
                "flow" if ("rate" in low or "flow" in low or "draw" in low) else "other"
            )
        return {
            "place": f"specification {name}",
            "spec": name,
            "class": cls,
            "unit": unit,
            "line": write.get("line"),
            "target": None,
        }
    member = str(write.get("member", ""))
    text = f"{code} {member}"
    named = _ERASABLE.search(code)
    target = (
        {
            "word": _STREAM_WORDS[named.group(1)],
            "name": named.group(2),
            "variable": named.group(3),
        }
        if named
        else None
    )
    if "HeatFlow" in text or "Duty" in text:
        cls = "duty"
    elif "Power" in text:
        cls = "power"
    elif "PressureDrop" in text:
        cls = "pressure_drop"
    elif "Pressure" in text:
        cls = "pressure"
    elif "Temperature" in text:
        cls = "temperature"
    elif "Flow" in text:
        cls = "flow"
    else:
        cls = "other"
    if " = " in code:  # an assignment: its target only
        place = code.split(" = ", 1)[0]
    elif code.endswith(")") and "(" in code:  # a call: without its arguments
        place = code[: code.rfind("(")]
    else:
        place = member
    place = re.sub(r"[-+]?\b\d+\.\d*(?:[eE][-+]?\d+)?\b", "#", place)
    return {
        "place": place[:120],
        "spec": None,
        "class": cls,
        "unit": unit,
        "line": write.get("line"),
        "target": target,
    }


def fork_build_writes(
    writes: Sequence[Mapping[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """(dropped, kept): a write of a class FREEZE.md rule 5 does not name is dropped."""
    dropped, kept = [], []
    for write in writes:
        item = classify_fork_write(write)
        (kept if item["class"] in SPEC_CLASSES else dropped).append(item)
    return dropped, kept


# -- the column, the pre-round and the start pair -------------------------------------------


class HarnessMissing(RuntimeError):
    """The agents are on and B-S2's harness (``agents._harness``) cannot be imported, so
    the builder's try length has no pin to come from (R39). It is the command's error
    exit, before HYSYS starts: the try length is never 0 with the agents on (the
    advising session's ruling of 2 Dec, about 23:59 UTC: 0.0 in no tree)."""


def builder_try_s() -> float:
    """The longest one try of the builder's call may take: the harness pin's
    ``deadline_s`` for ``builder`` (B-S2's ``agents._harness``, on the int-gen builds),
    so that no free round starts that would run into the end reserve (review T9-r,
    finding 6). :class:`HarnessMissing` where the harness cannot be imported (R39)."""
    try:
        from ..agents._harness import pin_entry_for
    except ImportError as error:
        raise HarnessMissing(
            "the agents are on and B-S2's harness (sketch2sim.optim.agents._harness)"
            f" cannot be imported, so the builder's try length has no pin: {error}"
        ) from error
    return float(pin_entry_for("builder").deadline_s)


def loop_try_s(deps: LoopDeps) -> float:
    """The free rounds' try length (R39): 0 with the agents off, and the harness is not
    read; else the deps' ``builder_try_s`` when given; else :func:`builder_try_s`, which
    raises :class:`HarnessMissing` where the harness cannot be imported."""
    if deps.run_agent is None:
        return 0.0
    if deps.builder_try_s is not None:
        return float(deps.builder_try_s)
    return builder_try_s()


def prepare_column(
    session: Any,
    lookup: Callable[[str, str], Any],
    case: CaseObjects,
    *,
    cap: int,
    switch_off: Sequence[str],
    release_s: float,
    log: Callable[[str, dict], None],
    door: Door,
    pair: tuple[str, str] = START_PAIR,
    part: str = "column",
    round_: int = 0,
    by: str = "rule",
    call_id: str | None = None,
) -> tuple[list[Proposal], tuple[str, ...]]:
    """The column before the pre-round (see the module's text, item 4); returns the
    switch proposals written and every specification of the column. Every name of
    ``Specifications.Names`` (the template's other specifications among them: review 3,
    blocker 1) is switched off, so that no goal of the fork's build or of D0 acts
    during the pre-round (review 3, should-fix 8 (c)); ``ActiveSpecifications.Names`` is
    read back and must be empty. :func:`start_column` switches the start pair on after
    the pre-round."""
    column = case.column
    keep = [CONDENSER_TEMPERATURE] if case.partial else []
    cf = lookup("column_flowsheet", column)
    free = []  # written with the solver free, through the door
    if not case.partial:
        free.append(
            Proposal(
                "condenser",
                f"{column}/Condenser",
                "CondenserType",
                "put",
                CONDENSER_TOTAL,
                "",
                "rule",
                "d0_driver.condenser_type",
                f"{case.column_label}:condenser_type",
            )
        )
    free.append(
        Proposal(
            "column_flowsheet",
            column,
            "MaximumIterations",
            "put",
            int(cap),
            "",
            "repair",
            "COLUMN-CAP-START",
            "cap",
        )
    )
    prepared = door.write(
        [
            DoorItem(p, slot_for(p.object_kind, p.member, p.access, p.slot))
            for p in free
        ],
        part=part,
        round_=round_,
        by=by,
        call_id=call_id,
        held=False,
    )
    stop_on_failed(prepared, "column_prepare", "the column's cap or condenser type")
    log("column_cap", {"column": column, "cap": int(cap)})
    if not case.partial:
        log("condenser_type", {"column": column, "type": "total"})
    if case.partial and CONDENSER_TEMPERATURE not in every_spec(lookup, column):
        # made as D1 makes it, each call through the door's block
        record = {
            "object_kind": "column_flowsheet",
            "object_name": column,
            "source": "rule",
            "ref": "condenser_temperature_spec",
        }
        spec_name = f"{column}/{CONDENSER_TEMPERATURE}"
        with door.block(
            "condenser temperature specification",
            part=part,
            round_=round_,
            by=by,
            call_id=call_id,
        ) as block:
            spec = block.call(
                "add",
                lambda: cf.Specifications.Add(CONDENSER_TEMPERATURE, "clmtempspec"),
                {
                    **record,
                    "member": "Specifications.Add",
                    "access": "call",
                    "value": CONDENSER_TEMPERATURE,
                },
            )
            condenser = block.call(
                "condenser",
                lambda: cf.Operations.Item("Condenser"),
                {
                    **record,
                    "member": "Operations.Item",
                    "access": "get",
                    "value": "Condenser",
                },
            )
            stage = block.call(
                "its stage",
                lambda: condenser.SeparationStage,
                {
                    **record,
                    "object_kind": "condenser",
                    "object_name": f"{column}/Condenser",
                    "member": "SeparationStage",
                    "access": "get",
                },
            )
            block.call(
                "bind",
                lambda: setattr(spec, "SpecifiedStage", stage),
                {
                    **record,
                    "object_kind": "column_specification",
                    "object_name": spec_name,
                    "member": "SpecifiedStage",
                    "access": "put",
                    # the stage is written as an object and named by its name; the
                    # door reads it back through SpecifiedStage (verified) after the
                    # block (amendment 12, 12.2, item 1)
                    "value": "Condenser",
                    "read": lambda: str(spec.SpecifiedStage.name),
                },
            )
            bound = str(
                block.call(
                    "read the binding",
                    lambda: spec.SpecifiedStage.name,
                    {
                        **record,
                        "object_kind": "column_specification",
                        "object_name": spec_name,
                        "member": "SpecifiedStage",
                        "access": "get",
                    },
                )
            )
        if bound != "Condenser":
            raise LoopStop(
                "condenser_spec",
                f"{CONDENSER_TEMPERATURE} is bound to {bound!r}, not the condenser",
            )
        log("condenser_temperature_spec", {"column": column, "made": True})
    elif case.partial:
        log("condenser_temperature_spec", {"column": column, "made": False})
    every = every_spec(lookup, column)  # read again: the block may have made one
    wanted = wanted_specs(pair, case.spec_names, keep)
    missing = sorted(wanted - set(every))
    if missing:
        raise LoopStop(
            "spec_missing",
            f"the column {column!r} has no specification {missing}",
            [
                {
                    "id": "q_specs",
                    "about": column,
                    "asked": "the column's specifications",
                    "every": list(every),
                }
            ],
        )
    log(
        "column_specs",
        {
            "column": column,
            "every": list(every),
            "wanted": sorted(wanted),
            "fork_build_off": list(switch_off),
        },
    )
    offs = [
        Proposal(
            "column_specification",
            f"{column}/{name}",
            "IsActive",
            "put",
            False,
            "",
            "repair",
            "pre-round: every specification off",
            "switch",
        )
        for name in sorted(set(every) | set(case.spec_names.values()) | set(keep))
    ]
    result = door.write(
        [DoorItem(p) for p in offs], part=part, round_=round_, by=by, call_id=call_id
    )
    if result.failed or result.refused:
        raise LoopStop(
            "spec_off_switch",
            "the column's specifications could not be switched off: "
            + "; ".join(
                [
                    f"{x['object_name']}: {x['error'] or 'read back differs'}"
                    for x in result.failed
                ]
                + [f"{i.proposal.object_name}: {p}" for i, p in result.refused]
            ),
        )
    back = set(active_specs(lookup, column))
    log("active_specs", {"column": column, "read": sorted(back), "wanted": []})
    if back:
        raise LoopStop(
            "spec_switch_mismatch",
            f"after the switch the active specifications of {column!r} are"
            f" {sorted(back)}, not none",
        )
    return offs, every


def stop_on_failed(result: Any, code: str, what: str) -> None:
    """A named stop when a write of the door failed (raised or read back different) or
    was refused (review 4, item 3): the run never goes on past a value that did not
    land."""
    if not (result.failed or result.refused):
        return
    raise LoopStop(
        code,
        f"{what}: {len(result.failed)} write(s) failed and {len(result.refused)} were"
        " refused",
        [
            {
                "id": f"q_{code}_{x['seq']}",
                "about": f"{x['object_name']} {x['member']}",
                "asked": "why the write did not land",
                "error": x.get("error"),
                "read_back_ok": x.get("read_back_ok"),
            }
            for x in result.failed
        ]
        + [
            {
                "id": f"q_{code}_refused_{n}",
                "about": f"{i.proposal.object_name} {i.proposal.member}",
                "asked": "a value that passes its checks",
                "problems": list(problems),
            }
            for n, (i, problems) in enumerate(result.refused, start=1)
        ],
    )


def _gate_inputs(model: Any, **fields: Any) -> Any:
    """The gate inputs' model, its validation error a named stop (review 4, item 4)."""
    try:
        return model(**fields)
    except ValueError as error:
        raise LoopStop(
            "gate_inputs_invalid", f"the gate inputs do not validate: {error}"
        ) from error


def gate_claim(
    case: CaseObjects,
    record: Mapping[str, Any],
    *,
    product_stream: str,
    component: str,
    purity: float,
    weights: Mapping[str, float],
) -> Any:
    """The claim's gate inputs (``gate.GateInputs``) as ``gate_inputs.json`` gives them:
    the column, the D0 record's Recycles and read terms, the case's feeds, products and
    energy streams, the product and its pin, the component order and the molecular
    weights read. Inputs that do not validate are the named stop
    ``gate_inputs_invalid`` (:func:`_gate_inputs`). Built once before the first round,
    so that such inputs stop the stage there and not at release after the whole loop
    (amendment 205, 205.3, item 2), and again at release (:func:`export_parts`)."""
    from ..gate import Column, GateInputs, Pin, Product, Recycle

    column_unit = case.plan.unit(case.column)
    return _gate_inputs(
        GateInputs,
        columns=[
            Column(
                name=case.column,
                feeds=list(column_unit.feeds),
                products=list(column_unit.products),
            )
        ],
        recycles=[Recycle(**r) for r in recycles_of(record)],
        feeds=list(case.plan.feeds),
        products=list(case.plan.products),
        energy_streams=[u.energy for u in case.units if u.energy],
        product=Product(stream=product_stream, component=component),
        pin=Pin(stream=product_stream, component=component, value=purity),
        component_order=list(case.component_order),
        molecular_weights=weights,
        extra_reads=d0_read_terms(record),
    )


def _start_item(start: Proposal | DoorItem) -> DoorItem:
    """A start goal as the door takes it, with its template slot; one given as a
    :class:`DoorItem` keeps the caller that it names (``by``, ``call_id``)."""
    p = start.proposal if isinstance(start, DoorItem) else start
    item = DoorItem(p, slot_for(p.object_kind, p.member, p.access, p.slot))
    if isinstance(start, DoorItem):
        item.reason, item.by, item.call_id = start.reason, start.by, start.call_id
    return item


def start_column(
    session: Any,
    lookup: Callable[[str, str], Any],
    case: CaseObjects,
    *,
    starts: Sequence[Proposal | DoorItem],
    every: Sequence[str],
    door: Door,
    log: Callable[[str, dict], None],
    pair: tuple[str, str] = START_PAIR,
    reset: bool = True,
    part: str = "column",
    round_: int = 0,
    by: str = "rule",
    call_id: str | None = None,
) -> list[Proposal]:
    """The column after the pre-round (review 3, should-fix 8 (c)): reset through the
    door's block (``column_flowsheet.Reset``), then, under one hold, the start pair (and a
    partial condenser's temperature) switched on with the start goals and every other
    specification off; ``ActiveSpecifications.Names`` read back must equal the wanted
    set, else a named stop. A start goal given as a :class:`DoorItem` is written under
    the caller that it names (the fill's model call for its estimate of a partial
    condenser's temperature: ``column_step.run``'s ``condenser_call``)."""
    column = case.column
    keep = [CONDENSER_TEMPERATURE] if case.partial else []
    cf = lookup("column_flowsheet", column)
    if reset:
        # while a Recycle iterates, at least the door's raised deadline (87.3)
        with session.deadline(column_step.own_deadline_s(COLUMN_S, door)):
            with door.block(
                "reset after the pre-round",
                part=part,
                round_=round_,
                by=by,
                call_id=call_id,
            ) as block:
                block.call(
                    "reset",
                    cf.Reset,
                    {
                        "object_kind": "column_flowsheet",
                        "object_name": column,
                        "member": "Reset",
                        "access": "call",
                        "source": "rule",
                        "ref": "after the pre-round",
                    },
                )
        log("column_reset", {"column": column, "reason": "after the pre-round"})
    switches = switch_pair(column, pair, case.spec_names, keep, every)
    result = door.write(
        [DoorItem(p) for p in switches] + [_start_item(s) for s in starts],
        part=part,
        round_=round_,
        by=by,
        call_id=call_id,
    )
    if result.failed or result.refused:
        raise LoopStop(
            "start_pair_switch",
            "the start pair could not be switched on with its goals: "
            + "; ".join(
                [
                    f"{x['object_name']}: {x['error'] or 'read back differs'}"
                    for x in result.failed
                ]
                + [f"{i.proposal.object_name}: {p}" for i, p in result.refused]
            ),
        )
    wanted = wanted_specs(pair, case.spec_names, keep)
    back = set(active_specs(lookup, column))
    log(
        "active_specs",
        {"column": column, "read": sorted(back), "wanted": sorted(wanted)},
    )
    if back != wanted:
        raise LoopStop(
            "spec_switch_mismatch",
            f"after the switch the active specifications of {column!r} are"
            f" {sorted(back)}, not {sorted(wanted)}",
        )
    return switches


def erase_dropped(
    door: Door,
    lookup: Callable[[str, str], Any],
    dropped: Sequence[Mapping[str, Any]],
    log: Callable[[str, dict], None],
    *,
    part: str = "round0",
    round_: int = 0,
) -> int:
    """Each value of a dropped class that the fork's build wrote on a stream variable,
    freed with ``Erase`` (``real_variable.Erase``, verified) under one hold through the
    door's block (review 3, should-fix 8 (b)); the run stopped by name before HYSYS on any
    other (:func:`run_loop_stage`). Returns the count."""
    targets = [d for d in dropped if d.get("spec") is None and d.get("target")]
    if not targets:
        return 0
    with door.block(
        "erase the fork build's dropped writes",
        part=part,
        round_=round_,
        by="rule",
        held=True,
    ) as block:
        for item in targets:
            t = item["target"]
            block.call(
                f"erase line {item['line']}",
                lambda t=t: getattr(
                    lookup(t["word"], t["name"]), t["variable"]
                ).Erase(),
                {
                    "object_kind": "real_variable",
                    "object_name": f"{t['name']}/{t['variable']}",
                    "member": "Erase",
                    "access": "call",
                    "source": "rule",
                    "ref": f"fork_build line {item['line']}",
                },
            )
    log(
        "fork_build_erased",
        {"count": len(targets), "lines": [d["line"] for d in targets]},
    )
    return len(targets)


def basis_errors(case_basis: Any) -> tuple[type[BaseException], ...]:
    """``case_basis``'s named errors (``CaseBasisError`` and its kinds), when it has them."""
    error = getattr(case_basis, "CaseBasisError", None)
    return (error,) if isinstance(error, type) and issubclass(error, Exception) else ()


COLUMN_FEED_UNKNOWN = "column_feed_unknown"
"""The code of the column step's record when the column feed is not known as a column part
starts: the part fails with it, and the free rounds (or the fixed menu) take the part
(amendment 74, 74.6, item 1); it once ended the stage as a named stop."""

NOT_SOLVED_AT_SAVE = "not_solved_at_save"
"""The stop reason when every part passed but the case's own status does not read solved
just before ``built.hsc`` would be saved (amendment 74, 74.6, item 1)."""


def unsolved_at_save(lookup: Lookup, plan: CasePlan) -> dict[str, Any] | None:
    """The case's own status, read just before ``built.hsc`` is saved: None when it reads
    solved (every stream known, every column converged with no degree of freedom left),
    else what it read, or the read's error (amendment 74, 74.6, item 1: the parts' pass
    tests alone do not show that)."""
    try:
        report = read_status(lookup, plan)
    except Exception as error:  # noqa: BLE001 - HYSYS may be gone: recorded
        return {"read_error": f"{type(error).__name__}: {error}"}
    return None if report.solved else report.record()


PURITY_INACTIVE_AT_SAVE = "purity_inactive_at_save"
"""The stop reason when every part passed and the case's status reads solved, but
the column's purity specification, which the sheet asks, is not active just before
``built.hsc`` would be saved (amendment 82, 82.4, (p1))."""


def purity_inactive_at_save(lookup: Lookup, case: CaseObjects) -> dict[str, Any] | None:
    """None when the column's purity specification reads active just before
    ``built.hsc`` is saved; else its name with the active ones, or the read's error
    (amendment 82, 82.4, (p1): the sheet of the spec loop asks a purity,
    ``sheet.product``). It reads the active specifications alone, so that a column that
    cannot be read fails with the read's error, not as a column with none active
    (:func:`column_step.column_state` keeps no error: the review of (p1) to (p3), note
    3)."""
    name = case.spec_names.get("purity")
    try:
        active = list(active_specs(lookup, case.column))
    except Exception as error:  # noqa: BLE001 - HYSYS may be gone: recorded
        return {"read_error": f"{type(error).__name__}: {error}"}
    if name is not None and name in active:
        return None
    return {"purity_spec": name, "active_specs": sorted(active)}


RECYCLE_OPEN_AT_SAVE = "recycle_open_at_save"
"""The stop reason when every part passed, the case's status reads solved and the
column holds its purity, but a Recycle does not read converged and active just before
``built.hsc`` would be saved: in an order that ends at ``column_final`` no part after it
reads the Recycles, so a write of its free rounds could leave one open (the review of
amendment 82, 82.4, (p1) to (p3), note 4)."""


def recycles_open_at_save(reads: Sequence[Mapping[str, Any]]) -> dict[str, Any] | None:
    """None when every Recycle of the long order (:func:`recycle_reads`) reads converged
    and not ignored just before ``built.hsc`` is saved; else those that do not, as read,
    a read that failed among them."""
    left = [
        dict(r)
        for r in reads
        if r.get("state") != step_calls.CONVERGED or r.get("ignored") is not False
    ]
    return {"recycles": left} if left else None


def tee_products(case: CaseObjects) -> dict[str, tuple[str, ...]]:
    """Each tee's products in the order of D0's record (``UnitObjects.products``), the
    order in which the fill and the builder are shown a tee's ``splits``: the door checks
    a tee's ``SplitsValue`` write against the open case's order (``Door.tee_products``)."""
    return {
        unit.name: tuple(unit.products)
        for unit in case.units
        if unit.hysys_type == "teeop"
    }


def limited_operations(
    record: Mapping[str, Any], limits: Sequence[Any]
) -> dict[str, frozenset[str]]:
    """Each label that a limit names (R-S1's ``Limit.unit_label``), with the HYSYS names
    of that unit's operations from D0's handle table (``handle_table.units[<label>]``): its
    ``hysys_name``, else every ``objects[*].hysys_name``. A unit built of several
    operations (a reactor of beds with a mixer between them) keeps each operation's own
    name in the case (``case.unit_labels``), so its label is met here. A label that the
    table does not hold has no operation (amendment 210, 210.3, item 1 (b), as the
    advising session corrected it)."""
    handles = (record.get("handle_table") or {}).get("units") or {}
    out: dict[str, frozenset[str]] = {}
    for label in dict.fromkeys(str(x.unit_label) for x in limits):
        handle = handles.get(label)
        names: set[str] = set()
        if isinstance(handle, Mapping) and handle.get("hysys_name"):
            names.add(str(handle["hysys_name"]))
        elif isinstance(handle, Mapping):
            names.update(
                str(o["hysys_name"])
                for o in handle.get("objects") or ()
                if isinstance(o, Mapping) and o.get("hysys_name")
            )
        out[label] = frozenset(names)
    return out


def enters_by_slot(
    instances: Sequence[SlotInstance],
    units: Sequence[Any],
    record: Mapping[str, Any],
    limits: Sequence[Any],
) -> dict[str, tuple[tuple[str, str], ...]]:
    """The map of the fill's request (amendment 210, 210.3, item 1 (b), as the advising
    session corrected it): a slot's id to its pairs, sorted, each a limited unit's label
    with the HYSYS name of that unit's operation (:func:`limited_operations`) that the
    slot's stream feeds. A slot of a unit (``units``: the case's ``UnitObjects``, met by
    ``SlotInstance.unit`` to ``UnitObjects.name``) has a pair where a product of its unit
    is a feed of such an operation and its unit is not one of that unit's operations; a
    feed's slot (``SlotInstance.unit`` is the stream itself) where its own stream is such
    a feed. Only a direct product counts. Empty without a limit, and for a label that D0's
    handle table does not hold. The request shows the labels (``values_agent.entered``)
    and, at a slot of one limited unit of more than one operation, the operations
    (``values_agent.entered_part``)."""
    operations = limited_operations(record, limits)
    into: dict[str, set[tuple[str, str]]] = {}  # a stream to the operations it feeds
    for unit in units:
        for label, names in operations.items():
            if unit.name in names:
                for stream in unit.feeds:
                    into.setdefault(stream, set()).add((label, unit.name))
    products = {unit.name: tuple(unit.products) for unit in units}
    out: dict[str, tuple[tuple[str, str], ...]] = {}
    for i in instances:
        streams = (i.unit,) if i.hysys_type == "feed" else products.get(i.unit, ())
        pairs = {
            pair
            for stream in streams
            for pair in into.get(stream, ())
            if i.unit not in operations[pair[0]]
        }
        if pairs:
            out[i.id] = tuple(sorted(pairs))
    return out


def needs_conversion(case: CaseObjects, by_slot: Mapping[str, Any]) -> bool:
    """Whether a feed's answered flow is a mass flow or its composition is on a mass
    basis (:func:`molar_feeds` converts them)."""
    for label in set(case.feeds.values()):
        flow = by_slot.get(f"{label}:molar_flow")
        comp = by_slot.get(f"{label}:composition")
        if flow is not None and flow.get("unit") != "kmol/h":
            return True
        if comp is not None and comp.get("basis", "mole") != "mole":
            return True
    return False


def feed_compositions(
    case: CaseObjects, by_slot: dict[str, Any], log: Callable[[str, dict], None]
) -> list[str]:
    """Each composition answer with its names met to the case's component order
    (``values_agent.composition_names``: by name, else by ``completion.component_key``),
    before a mass feed is converted and before the fill (review of daf0f909, should-fix 2
    and nit 4). An entry whose names are not all the order's is replaced by one that keeps
    its id, so that the conversion's molecular weights, a citation and the prompt's
    ``components`` meet the same names. A composition that gives no vector in that order
    (a name that meets no component, two names that meet one, a fraction that is no
    number) stops the stage with a question, before any model call: the answer cannot be
    written as it stands. Returns the slots whose names were met."""
    order = list(case.component_order)
    renamed = []
    for slot_id in sorted(by_slot):
        entry = by_slot[slot_id]
        value = entry.get("value")
        if not slot_id.endswith(":composition") or not isinstance(value, Mapping):
            continue
        met, why = composition_names(value, order)
        label = slot_id.rsplit(":", 1)[0]
        if met is None:
            raise LoopStop(
                "composition_names",
                f"the composition of {label!r} (answer {entry.get('id')!r}) gives no"
                f" vector in the case's component order: {why}",
                [
                    {
                        "id": f"q_{label}_composition_names",
                        "about": label,
                        "asked": "its composition, named by the case's components"
                        f" {order}",
                    }
                ],
            )
        if all(name in order for name in value):
            continue
        by_slot[slot_id] = {
            **entry,
            "value": met,
            "converted": "its component names met to the case's order by"
            " values_agent.composition_names",
        }
        renamed.append(slot_id)
    if renamed:
        log(
            "composition_names",
            {"slots": renamed, "entries": {s: by_slot[s]["value"] for s in renamed}},
        )
    return renamed


def molar_feeds(
    case: CaseObjects,
    by_slot: dict[str, Any],
    weights: Mapping[str, float],
    case_basis: Any,
    log: Callable[[str, dict], None],
) -> list[str]:
    """Each feed whose answered flow is a mass flow, or whose composition is on a mass
    basis, in kmol/h and mole fractions by ``case_basis.mass_to_molar_feed`` with the
    molecular weights just read (review 3, should-fix 9): its two entries in ``by_slot``
    replaced by converted ones that keep their ids. Returns the feeds converted."""
    done = []
    for label in sorted(set(case.feeds.values())):
        flow = by_slot.get(f"{label}:molar_flow")
        comp = by_slot.get(f"{label}:composition")
        mass_flow = flow is not None and flow.get("unit") != "kmol/h"
        mass_comp = comp is not None and comp.get("basis", "mole") != "mole"
        if not (mass_flow or mass_comp):
            continue
        if comp is None:
            raise LoopStop(
                "feed_conversion",
                f"the feed {label!r} has a mass flow but no composition to convert it",
                [
                    {
                        "id": f"q_{label}_composition",
                        "about": label,
                        "asked": "its composition",
                    }
                ],
            )
        try:
            converted = case_basis.mass_to_molar_feed(
                float(flow["value"]) if flow is not None else 1.0,
                str(flow["unit"]) if flow is not None else "kg/h",
                dict(comp["value"]),
                str(comp.get("basis", "mole")),
                dict(weights),
            )
        except basis_errors(case_basis) as error:
            raise LoopStop(
                "feed_conversion",
                f"the feed {label!r} cannot be converted to kmol/h and mole fractions:"
                f" {type(error).__name__}: {error}",
            ) from error
        how = "case_basis.mass_to_molar_feed with the molecular weights read"
        if flow is not None:
            by_slot[f"{label}:molar_flow"] = {
                **flow,
                "value": float(converted.flow_kmol_h),
                "unit": "kmol/h",
                "converted": how,
            }
        by_slot[f"{label}:composition"] = {
            **comp,
            "value": dict(converted.mole_fractions),
            "basis": "mole",
            # a composition whose names were met first keeps that note too
            "converted": "; then ".join(filter(None, (comp.get("converted"), how))),
        }
        done.append(label)
    if done:
        log(
            "feeds_converted",
            {
                "feeds": done,
                "entries": {
                    key: {"value": by_slot[key]["value"], "unit": by_slot[key]["unit"]}
                    for label in done
                    for key in (f"{label}:molar_flow", f"{label}:composition")
                    if key in by_slot
                },
            },
        )
    return done


def read_feed(
    lookup: Callable[[str, str], Any],
    stream: str,
    component: str,
    order: Sequence[str],
) -> tuple[float | None, float | None, dict[str, float | None]]:
    """The stream's flow (kgmole/h) and the component's mole fraction, None when unknown;
    and the stream's mole fractions by component (``order``), each None when it is not a
    number, and empty when the read does not give one value per component. R35 takes
    the heavy key among the components whose fraction is above 0 (:func:`keys_of`)."""
    obj = lookup("stream", stream)
    try:
        flow = float(obj.MolarFlow.GetValue("kgmole/h"))
    except Exception:  # noqa: BLE001 - unknown
        flow = None
    try:
        read = list(obj.ComponentMolarFractionValue)
    except Exception:  # noqa: BLE001 - unknown
        read = []
    try:
        z = float(read[list(order).index(component)])
    except Exception:  # noqa: BLE001 - unknown
        z = None
    fractions: dict[str, float | None] = {}
    if len(read) == len(order):
        for name, value in zip(order, read):
            try:
                fractions[str(name)] = float(value)
            except (TypeError, ValueError):
                fractions[str(name)] = None
    good = lambda v: v is not None and math.isfinite(v) and v > 0  # noqa: E731
    return (flow if good(flow) else None), (z if good(z) else None), fractions


BOTTOM_PRODUCT_ROLES = ("bottoms",)
"""The role of a column product at the bottom, as the fork's build names it: a product
drawn there is started by the rule of :mod:`.start_rule` (H6), not by
``templates.start_pair``."""


def overhead_draw(
    build: d0_driver.ForkBuild, column: str, product: Mapping[str, Any]
) -> str:
    """The role of the column product that the sheet's product is drawn from, when that
    product leaves at the top or at the bottom. The draw is traced as D0 traces it
    (``d0_driver._column_draw``: upstream through single-inlet units that are not
    columns; an untraced product is D0's stop ``UntracedProduct``). The column's start
    rules hold for a product at the top (``templates.start_pair``: D = F z / x_D, the
    product as the light key) and for one at the bottom (:data:`BOTTOM_PRODUCT_ROLES`;
    :mod:`.start_rule`, H6: the product as the heavy key), so any other role
    (``side_draw``, ``water_draw``) is the named stop ``product_not_overhead``, before
    HYSYS opens, with one question for the start goals (amendment 20, 20.3, R1 (a);
    amendment 21A, 21A.1, point 2). The column part takes its rule by the role returned
    here."""
    label = str(product["stream"])
    key = d0_driver.match_stream(build, label)
    draw = d0_driver._column_draw(build, column, key, label)
    roles = {
        build.streams.get(stream, stream): role
        for stream, role in build.products_of(column).items()
    }
    role = roles[draw]
    if role in d0_driver.TOP_PRODUCT_ROLES or role in BOTTOM_PRODUCT_ROLES:
        return role
    component = str(product["component"])
    raise LoopStop(
        "product_not_overhead",
        f"the product {component!r} in {label!r} is drawn from the {role} of {column!r}"
        f" ({draw!r}); the column's start rules take a product that leaves at the top"
        " (D = F z / x_D) or at the bottom (B = F z / x_B), and this build has no rule"
        " for a product drawn elsewhere",
        [
            {
                "id": f"q_product_side_{column}",
                "about": column,
                "asked": "the column's start goals: the distillate rate and the reflux"
                " ratio to start from",
                "why": f"the product leaves the column as its {role}",
                "product_stream": label,
                "draw": draw,
                "role": role,
                "component": component,
                "start_goals": ["distillate_rate", "reflux_ratio"],
            }
        ],
    )


def keys_of(
    component: str, boiling: Mapping[str, float], feed_z: Mapping[str, Any]
) -> tuple[str, str]:
    """The light key (the product component) and the heavy key: the component that boils
    next above it among the components present in the column's feed (R35). ``feed_z``
    holds the column feed's mole fractions by component, as the stage reads them before
    the start pair (:func:`read_feed`). A component is present when its fraction is a
    number above 0, as ``start_rule.bottom_keys`` takes its keys, so a component of the
    case that is absent from the feed (a fraction of 0, or none given) is never the
    heavy key. The named stop ``no_heavy_key`` when no component of the feed boils
    above the product."""
    tb = boiling[component]
    present = {str(c) for c, x in feed_z.items() if _in_feed(x)}
    heavier = sorted((t, c) for c, t in boiling.items() if t > tb and c in present)
    if not heavier:
        raise LoopStop(
            "no_heavy_key",
            f"no component of the column's feed boils above {component}: the start pair"
            " has no heavy key",
        )
    return component, heavier[0][1]


def retake_goal(
    flow: float | None,
    z: float | None,
    feed_z: Mapping[str, Any],
    vapour: tuple[float | None, float | None],
    *,
    purity: float | None,
    component: str,
    boiling: Mapping[str, float],
    goal: Any,
    lo: float | None,
    hi: float | None,
) -> tuple[str | None, dict[str, Any]]:
    """The distillate rate of part ``column_final``'s retake (:data:`RETAKE_RULE`;
    amendment 214, part A) with the reads it stands on, and the reason of a skip by
    :data:`RETAKE_SKIPS` (None: the retake may run on ``reads["D_new"]``). ``flow``,
    ``z`` and ``feed_z`` are the column feed's read (:func:`read_feed`); ``vapour`` the
    flow and the product component's fraction of the column's vapour product, (0.0, 0.0)
    where the column has none; ``goal`` the distillate rate's start goal that stands;
    ``lo`` and ``hi`` the range of the slot ``start_distillate_rate``. ``z_heavier`` sums
    the feed's fractions of the components that boil above the light key, the product's
    component. The guards, in this order (A4): a read unknown or not finite; no heavy key
    left for a bottoms (F z_heavier not above (1 - x_D) D); no bottoms (F - V - D not
    above 0); D outside the slot's range; D equal to the goal that stands within
    ``writer.REL_TOL``. It reads nothing and writes nothing; an error raised here is the
    caller's skip ``read_failed``."""
    v, y_v = vapour
    reads: dict[str, Any] = {
        "F_kgmole_h": flow,
        "z": z,
        "V_kgmole_h": v,
        "y_V": y_v,
        "x_D": purity,
    }
    tb = boiling[component]
    fractions = [x for c, x in feed_z.items() if c in boiling and boiling[c] > tb]
    numbers = (flow, z, v, y_v, purity, goal, *fractions)
    if not feed_z or not all(finite(x) for x in numbers):
        return "read_unknown", reads
    z_heavier = math.fsum(fractions)
    d_new = (flow * z - v * y_v) / purity
    reads.update(z_heavier=z_heavier, D_new=d_new)
    if not math.isfinite(d_new):
        return "read_unknown", reads
    if flow * z_heavier <= (1.0 - purity) * d_new:
        return "no_heavy_key_left", reads
    if flow - v - d_new <= 0.0:
        return "no_bottoms", reads
    if (lo is not None and d_new < lo) or (hi is not None and d_new > hi):
        return "outside_slot_range", reads
    if math.isclose(d_new, float(goal), rel_tol=REL_TOL):
        return "same_goal", reads
    return None, reads


HALF_LEFT_OUT = (
    "final where the column reads converged on a pair that holds the purity, else"
    " both; the result's half_by_default names the half that ran"
)
"""What a call of step ``column`` that names no ``half`` runs from ``column_final`` on
(amendment 88, 88.3; :func:`half_by_state`)."""


def half_by_state(state: Mapping[str, Any], part: str, *, rule: bool = False) -> str:
    """The half of a call of step ``column`` from ``column_final`` on, where the call
    names none or is the rule's own, by the column's ``state`` (``column_step``'s
    ``column_state``): the final half alone where the column reads converged on a pair
    that holds the purity, both halves where it reads otherwise, so that no call
    throws away a converged final column or switches one that has not converged
    (amendment 88, 88.3; amendment 89, 89.3, item 1). The rule's own call in
    ``column_final`` (its fixed action, the fixed menu's reset and run and its raise),
    which moves a converged column on from its start pair, takes the final half
    wherever the column reads converged and both where it has not (Question A of
    request 15, ruled yes by 89.3, item 1)."""
    if state.get("converged") is not True:
        return "both"
    if rule and part == "column_final":
        return "final"
    return "final" if state.get("final_pair_active") is True else "both"


HALF_HELP = {
    "start": "puts the column on the start pair and the start goals of this call,"
    " clears the column's estimates and runs it: a way back to an easy pair",
    "final": "switches the column to the final pair from where it stands: first at the"
    " purity it starts from (the purity read at the converged start or, where that read"
    " is not known or differs from the product stream's fraction, that fraction; where"
    f" neither is known the call stops as {column_step.RAMP_NO_START}), then in steps"
    " to the sheet's purity, each run from the last converged state; a step that"
    " does not converge sets the column back on its last converged state, runs it once"
    " more and is tried again at half its size, a few times in all (the result's"
    " ramp.halved lists each halving), and after a halved step has converged the ramp"
    " goes on in steps of that size; a step of the last halved size that does not"
    f" converge stops the call as {column_step.RAMP_STOPPED}, set back and run once"
    " more; the result says whether it converged there; the final"
    " pair's other specification keeps the goal that the start half gave it; the"
    " result's ramp shows the purity it started from (from) and the goals planned for"
    " its steps (goals), or why it made none (skipped: the column stands on the call's"
    " final pair with the purity at the sheet's goal already; on another pair that"
    " holds the purity at the sheet's goal the ramp starts from that goal, and a switch"
    " that does not converge is set back on the pair and the goal that stood); on a"
    " column that has not converged the call is refused as"
    f" {column_step.FINAL_ON_UNCONVERGED}: call both; where a step's set back does not"
    " converge either, or a switch did not take after some of its writes, the stop says"
    " case_changed and the case goes back to the part's checkpoint",
    "both": "puts the column on the start pair and the start goals of this call, clears"
    " the column's estimates, runs it and, once it has converged, switches it to the"
    " final pair as final does: a way back to an easy pair that ends on the final pair;"
    " where the start half does not converge or stops, the result's final_half says"
    " that the final half did not run",
}
"""What the builder's prompt shows of each half of step ``column`` where the step takes
``half`` (:func:`column_halves_offered`; amendment 76, 76.4, item 2 (b); the ramp of
the purity goal, amendment 80, 80.3, item 3)."""


def column_halves_offered(order: Sequence[str]) -> dict[str, tuple[str, ...]]:
    """The halves of step ``column`` that each part of the long order offers the builder
    (``STRUCTURE.md`` 6.1 and 6.3): ``column_start`` its start half; each later part
    before ``column_final`` the start half too, since the column stands on its start
    pair until then; ``column_final`` and each part after it ``both`` and the final
    half, ``both`` first: a call that names no half runs the final half alone where the
    column reads converged on a pair that holds the purity, and both otherwise
    (amendment 88, 88.3; :func:`half_by_state`). So wherever the
    column can stop converging after ``column_start``, a call can put it back on an easy
    pair (amendment 76, 76.4, item 2 (b)). From ``column_final`` on that way back is
    ``both``, which ends on the final pair, and never the start half alone: the parts
    after ``column_final`` pass on a converged column, and a column left on its start
    pair holds no purity (the review of ``b-s1-a74-6``, must-fix 1). The parts before
    ``column_start`` offer none, and an order without ``column_start`` (the short one)
    none here."""
    if "column_start" not in order:
        return {}
    after = list(order[list(order).index("column_start") + 1 :])
    final_at = after.index("column_final") if "column_final" in after else len(after)
    offered: dict[str, tuple[str, ...]] = {"column_start": ("start",)}
    for i, name in enumerate(after):
        offered[name] = ("start",) if i < final_at else ("both", "final")
    return offered


def with_column(own: StepTable | None, column: StepTable) -> StepTable:
    """A part's own steps (R-S1's) with step ``column`` beside them; the column's table
    alone where the part has none."""
    if own is None:
        return column
    return StepTable(
        {**own.steps, **column.steps},
        {**own.checks, **column.checks},
        {**own.forms, **column.forms},
        {**own.help, **column.help},
    )


def filled_top_pressure(proposals: Sequence[Proposal], column: str) -> float | None:
    """The column's top pressure as round 0's fill gave it (its slot
    ``<column>:top_pressure``), or None when the fill gave none: the start rule's
    relative volatility is taken at it."""
    return next(
        (float(p.value) for p in proposals if p.slot == f"{column}:top_pressure"),
        None,
    )


def _in_feed(fraction: Any) -> bool:
    """A mole fraction that is a finite number above 0: the component is in the feed."""
    if isinstance(fraction, bool):
        return False
    try:
        x = float(fraction)
    except (TypeError, ValueError):
        return False
    return math.isfinite(x) and x > 0.0


def start_rule_stop(
    column: str, component: str, error: start_rule.StartRuleError
) -> LoopStop:
    """The named stop of a stop of the rule for a product at the bottom
    (:class:`.start_rule.StartRuleError`, a ``ValueError``; H6): the rule's code (one of
    ``start_rule.CODES``; ``pure_distillate`` for a feed with nothing lighter than the
    light key) and its text, with one question for the start goals, as
    ``product_not_overhead`` asks them. An error of ``case_basis`` is not of this kind: it
    stays the stop ``start_pair_basis``."""
    return LoopStop(
        error.code,
        str(error),
        [
            {
                "id": f"q_bottom_start_{column}",
                "about": column,
                "asked": "the column's start goals: the distillate rate and the reflux"
                " ratio to start from",
                "why": f"the start rule for a product at the bottom stops: {error.code}",
                "component": component,
                "start_goals": ["distillate_rate", "reflux_ratio"],
            }
        ],
    )


def start_proposals(
    case: CaseObjects,
    *,
    flow: float,
    z: float,
    x_distillate: float,
    alpha: float,
    case_basis: Any,
) -> tuple[list[Proposal], dict[str, Any]]:
    pair = start_pair(flow, z, x_distillate, alpha=alpha, case_basis=case_basis)
    column, label = case.column, case.column_label
    proposals = [
        Proposal(
            "column_specification",
            f"{column}/{case.spec_names['reflux_ratio']}",
            "GoalValue",
            "put",
            float(pair["reflux_ratio"]),
            "",
            "rule",
            str(pair["rules"]["reflux_ratio"]),
            f"{label}:start_reflux_ratio",
        ),
        Proposal(
            "column_specification",
            f"{column}/{case.spec_names['distillate_rate']}",
            "Goal.SetValue",
            "call",
            float(pair["distillate_kgmole_h"]),
            "kgmole/h",
            "rule",
            str(pair["rules"]["distillate_rate"]),
            f"{label}:start_distillate_rate",
        ),
    ]
    return proposals, pair


# -- the base -----------------------------------------------------------------------------------


PLUG_FLOW_TYPES = frozenset({"pfreactorop"})


WIRED_TYPES = frozenset({"recycle"})
"""Unit types of a D0 record that need no template of their own. A Recycle that D0
inserted is listed in the record's ``recycles``: the long order closes it with R-S1's
``recycle_step``, and without that module it stops ``long_order`` first. So this set
decides only for a Recycle that the fork's build made itself (the fork's ``TYPES`` hold
one) and D0 did not list: no order gives it a slot or closes it, and HYSYS's own
iteration is left to converge it. Whether such a Recycle should go into the long order
too is open (``B-S1.md``, row R24-26)."""


def built_type(type_: Any) -> bool:
    """Whether the chain builds a unit of this type: a template of ``templates.TEMPLATES``
    (``feed`` names a stream, never a unit), a plug-flow bed (the reaction part) or a
    Recycle (the long order)."""
    return isinstance(type_, str) and (
        (type_ in TEMPLATES and type_ != "feed")
        or type_ in PLUG_FLOW_TYPES
        or type_ in WIRED_TYPES
    )


def plug_flow_beds(record: Mapping[str, Any]) -> list[str]:
    """The plug-flow beds of the D0 record (its ``structure_operations`` of a type of
    :data:`PLUG_FLOW_TYPES`), sorted by name."""
    return sorted(
        str(name)
        for name, op in (record.get("structure_operations") or {}).items()
        if (op or {}).get("type") in PLUG_FLOW_TYPES
    )


def listed_recycles(record: Mapping[str, Any]) -> list[str]:
    """The HYSYS names of the Recycles that D0 lists in its record's ``recycles`` (a
    mapping by name, each with its ``hysys_name``; a list of entries with ``name`` is
    read too), in the record's order."""
    listed = record.get("recycles") or {}
    if isinstance(listed, Mapping):
        return [str((e or {}).get("hysys_name") or n) for n, e in listed.items()]
    return [
        str(e.get("hysys_name") or e.get("name"))
        for e in listed
        if isinstance(e, Mapping) and (e.get("hysys_name") or e.get("name"))
    ]


def _import_step(name: str) -> Any:
    """R-S1's step module ``name`` (``reaction_step`` or ``recycle_step``); None when this
    tree lacks it, and for any other name. Each module is imported by its name written
    out, never by a computed one, so that P-S1's audit of imports follows it
    (P-S1's request, its note at 08bef00 of ``sprint/p-s1-paper-tools``; amendment 25,
    25.3, item 4)."""
    try:
        if name == "reaction_step":
            from .. import reaction_step as module
        elif name == "recycle_step":
            from .. import recycle_step as module
        else:
            return None
    except ImportError:
        return None
    return module


def r_s1_steps(deps: LoopDeps, record: Mapping[str, Any]) -> tuple[Any, Any]:
    """R-S1's two step modules for this record, ``(reaction_step, recycle_step)``: the
    deps' own when given (a test's stand-ins), else imported when the record needs one
    (a plug-flow bed: ``reaction_step``; a Recycle in ``recycles``: ``recycle_step``). A
    module that this tree lacks is None, and :func:`stop_on_other_order` names the stop."""
    reaction, recycle = deps.reaction_step, deps.recycle_step
    if reaction is None and plug_flow_beds(record):
        reaction = _import_step("reaction_step")
    if recycle is None and record.get("recycles"):
        recycle = _import_step("recycle_step")
    return reaction, recycle


def order_of_parts(
    *, beds: bool, without: Sequence[str] = (), through: Sequence[str] = ()
) -> list[str]:
    """The parts of ``STRUCTURE.md`` 6.1 before ``done``. With no Recycle to close
    (``without`` and ``through`` empty), the short order: ``round0``, ``reaction`` (with
    a plug-flow bed), ``column``, ``open_loop``. Else the long order: ``round0``,
    ``reaction``, ``column_start``, ``open_loop``, a part ``recycle:<id>`` for each loop
    without a column (``without``, in closing order), ``reaction_resize``,
    ``column_final``, a part ``recycle:<id>`` for each loop through a column
    (``through``), ``reaction_closed``; each ``reaction`` part only with a bed."""
    bed = ["reaction"] if beds else []
    if not without and not through:
        return ["round0", *bed, "column", "open_loop"]
    return [
        "round0",
        *bed,
        "column_start",
        "open_loop",
        *(f"{step_calls.RECYCLE_PART}{uid}" for uid in without),
        *(["reaction_resize"] if beds else []),
        "column_final",
        *(f"{step_calls.RECYCLE_PART}{uid}" for uid in through),
        *(["reaction_closed"] if beds else []),
    ]


def stop_on_other_order(
    record: Mapping[str, Any],
    *,
    reaction: Any = None,
    recycle: Any = None,
    reactions: Path | None = None,
) -> None:
    """The stage builds both orders of ``STRUCTURE.md`` 6.1 (:func:`order_of_parts`), each
    with R-S1's steps through ``step_calls``: a D0 record with a Recycle (its
    ``recycles``) needs ``recycle`` (R-S1's ``recycle_step``) for the long order, and one
    with a plug-flow bed needs ``reaction`` (R-S1's ``reaction_step``) and the user
    sheet's reactions file (``--reactions``) for its reaction parts. Where one is
    missing, the named stop ``long_order`` or ``reaction_part`` before HYSYS, in that
    order. Then a unit whose type the chain does not build (``built_type``) is the named
    stop ``no_template``, with one question per such unit, sorted by the unit's name
    (REVIEW_C's R26; amendment 21A)."""
    if record.get("recycles") and recycle is None:
        raise LoopStop(
            "long_order",
            "the D0 record holds a Recycle, and R-S1's recycle_step is not on this tree:"
            " the long order of STRUCTURE.md 6.1 closes each Recycle with it",
            [
                {
                    "id": "q_recycle_step",
                    "about": "recycle_step",
                    "asked": "a build of the chain with R-S1's recycle_step",
                    "recycles": listed_recycles(record),
                }
            ],
        )
    beds = plug_flow_beds(record)
    if beds and reaction is None:
        raise LoopStop(
            "reaction_part",
            f"the D0 record holds plug-flow beds {beds}, and R-S1's reaction_step is not"
            " on this tree: the reaction parts of STRUCTURE.md 6.1 size the beds with it",
            [
                {
                    "id": "q_reaction_step",
                    "about": "reaction_step",
                    "asked": "a build of the chain with R-S1's reaction_step",
                    "beds": beds,
                }
            ],
        )
    if beds and reactions is None:
        raise LoopStop(
            "reaction_part",
            f"the D0 record holds plug-flow beds {beds}, and the run names no reactions"
            " file (--reactions): the reaction step needs the user sheet's reactions",
            [
                {
                    "id": "q_reactions",
                    "about": "reactions",
                    "asked": "the user sheet's reactions.json, given with --reactions",
                    "beds": beds,
                }
            ],
        )
    others = sorted(
        (str(name), (op or {}).get("type"))
        for name, op in (record.get("structure_operations") or {}).items()
        if not built_type((op or {}).get("type"))
    )
    if others:
        listed = ", ".join(f"{name} ({type_})" for name, type_ in others)
        raise LoopStop(
            "no_template",
            f"the D0 record holds units of a type the chain does not build: {listed}",
            [
                {
                    "id": f"q_template_{name}",
                    "about": name,
                    "asked": (
                        f"unit {name} is of type {type_!r}, for which the chain has no"
                        " template and no step: which unit of a type the chain builds"
                        " does its work, or may it leave the drawing?"
                    ),
                    "type": type_,
                }
                for name, type_ in others
            ],
        )


@dataclass
class OrderPlan:
    """What the parts of :func:`order_of_parts` take of the D0 record before HYSYS: the
    plug-flow beds, the reactions and limits that R-S1's ``read_reactions`` gives, each
    Recycle's place by its id (R-S1's ``recycles``) and the closing order (``without``,
    then ``through``: ``step_calls.closing_order``)."""

    beds: list[str] = field(default_factory=list)
    reactions: Sequence[Any] = ()
    limits: Sequence[Any] = ()
    places: dict[str, dict[str, Any]] = field(default_factory=dict)
    without: list[str] = field(default_factory=list)
    through: list[str] = field(default_factory=list)

    @property
    def parts(self) -> list[str]:
        return order_of_parts(
            beds=bool(self.beds), without=self.without, through=self.through
        )

    def earlier(self, uid: str) -> list[str]:
        """The Recycles that close before ``uid``."""
        order = [*self.without, *self.through]
        return order[: order.index(uid)]


def refused_laws(
    reaction: Any, reactions: Sequence[Any]
) -> list[tuple[str, list[str]]]:
    """Each reaction whose law R-S1's ``build_law`` refuses, by its name, with the
    step's problems, each a question: the law built before HYSYS as the step builds it in its
    session, so that a law it does not build is a named stop with a question
    (``STRUCTURE.md``, section 11, item 3; amendment 70, 70.7, item 1 (b);
    ``briefs/FIRST_ATTEMPT_RISKS.md``, F3-2), not a refusal in every free round. Empty
    when ``reaction`` has no ``build_law`` (a tree before it, or a test's stand-in)."""
    build_law = getattr(reaction, "build_law", None)
    if build_law is None:
        return []
    refused = []
    for i, item in enumerate(reactions):
        try:
            build_law(item)
        except (ValueError, ArithmeticError) as error:  # R-S1's ReactionStepError
            problems = getattr(error, "problems", None) or (str(error),)
            name = str(getattr(item, "name", "") or f"reactions[{i}]")
            refused.append((name, [str(p) for p in problems]))
    return refused


def long_order_plan(
    record: Mapping[str, Any], deps: LoopDeps, reaction: Any, recycle: Any
) -> OrderPlan:
    """The :class:`OrderPlan` of the record, each failure a named stop before HYSYS:
    ``reactions_file`` (R-S1's ``read_reactions`` refuses the file), ``reaction_law``
    (R-S1's ``build_law`` refuses a reaction's law: :func:`refused_laws`),
    ``recycle_places`` (a Recycle that D0 lists has no place, with its estimate stream,
    in R-S1's ``recycles``), ``closing_order`` (R-S1's order refuses the record, or
    leaves out a Recycle: each closes in a part of its own)."""
    plan = OrderPlan(beds=plug_flow_beds(record))
    if plan.beds:
        try:
            plan.reactions, plan.limits = reaction.read_reactions(deps.reactions)
        except (OSError, ValueError) as error:
            raise LoopStop(
                "reactions_file",
                f"the reactions file cannot be read: {type(error).__name__}: {error}",
                [
                    {
                        "id": "q_reactions_file",
                        "about": "reactions",
                        "asked": "a reactions file in the user sheet's form",
                        "file": str(deps.reactions),
                    }
                ],
            ) from error
        refused = refused_laws(reaction, plan.reactions)
        if refused:
            raise LoopStop(
                "reaction_law",
                "R-S1's reaction step builds no law for "
                + "; ".join(
                    f"{name} ({' '.join(problems)})" for name, problems in refused
                )
                + ": its reaction parts would refuse each call in HYSYS",
                [
                    {
                        "id": f"q_reaction_law_{name}",
                        "about": name,
                        "asked": " ".join(problems),
                        "file": str(deps.reactions),
                    }
                    for name, problems in refused
                ],
            )
    if not record.get("recycles"):
        return plan
    try:
        plan.places = {
            str(uid): dict(place) for uid, place in recycle.recycles(record).items()
        }
        placed = {str(p.get("hysys_name")) for p in plan.places.values()}
        missing = [n for n in listed_recycles(record) if n not in placed]
        if missing or not plan.places:
            raise LoopStop(
                "recycle_places",
                f"the D0 record lists Recycles {missing} that its handle table gives no"
                " place with an estimate stream: the long order cannot close them",
                [
                    {
                        "id": "q_recycle_places",
                        "about": "recycles",
                        "asked": "a D0 record whose handle table names each Recycle"
                        " with its estimate stream",
                        "recycles": missing,
                    }
                ],
            )
        plan.without, plan.through = step_calls.closing_order(
            record, None, recycle=recycle
        )
    except (step_calls.StepCallError, ValueError) as error:  # R-S1's RecycleStepError
        raise LoopStop(
            "closing_order",
            f"R-S1's closing order refuses the D0 record: {error}",
        ) from error
    left = [u for u in plan.places if u not in (*plan.without, *plan.through)]
    if left:
        raise LoopStop(
            "closing_order",
            f"the closing order leaves out the Recycles {left}: each closes in a part of"
            " its own",
            [
                {
                    "id": "q_closing_order",
                    "about": "recycles",
                    "asked": "a closing order that names each Recycle once",
                    "recycles": left,
                }
            ],
        )
    return plan


RECYCLE_CAP_ROWS = ("RECYCLE-CAP-MIN", "RECYCLE-CAP-MAX")
"""The rows of R-S1's ``step_defaults.csv`` that bound a Recycle's cap (6.3 ``set_cap``;
R-S1's ``check_params`` takes ``max_iterations`` inside them)."""


def recycle_cap_range(recycle: Any) -> tuple[int, int] | None:
    """A Recycle's cap range for ``set_cap``: R-S1's rows :data:`RECYCLE_CAP_ROWS`, read
    through its module's ``load_defaults``; None when they do not read as two whole
    numbers, low to high (a ``set_cap`` on a Recycle is then refused)."""
    try:
        rows = recycle.load_defaults()
        low, high = (float(rows[row]["value"]) for row in RECYCLE_CAP_ROWS)
    except Exception:  # noqa: BLE001 - no range: set_cap names no Recycle
        return None
    whole = all(math.isfinite(v) and v == int(v) for v in (low, high))
    return (int(low), int(high)) if whole and low <= high else None


def _one(value: Any) -> Any:
    """A one-element tuple or list as its element (HYSYS gave one for a Recycle's
    iteration count: R-S1's try P9-1)."""
    return value[0] if isinstance(value, (list, tuple)) and len(value) == 1 else value


# -- the deadlines while a Recycle iterates (amendment 87, 87.3) ----------------------------


def close_wait_s(
    recycle: Any,
    record: Mapping[str, Any],
    cap: Any = None,
    *,
    door_s: float,
    read_back_s: float,
) -> float | None:
    """The whole wait of one close of R-S1's mode ``close`` (amendment 87, 87.3: the
    clock check before a close counts it, not one block of the door): the ``close_s`` of
    R-S1's ``recycle_release_deadline``, each release, wait and column's run of the close
    under the deadline in effect (the larger of the cap times the seconds one pass may
    take and the door's own, ``door_s``) for each column of the D0 record (R-S1's
    ``columns``), plus the release's read-back (``read_back_s``). ``cap`` None: R-S1's
    row RECYCLE-CAP-DEFAULT, the cap that the close writes when its call gives none.
    None where R-S1's module gives no such functions (a stand-in), or where they refuse
    the cap or R-S1's rows (R-S1's close then refuses by its own check)."""
    deadline = getattr(recycle, "recycle_release_deadline", None)
    columns = getattr(recycle, "columns", None)
    if not callable(deadline) or not callable(columns):
        return None
    try:
        close_s = float(
            deadline(
                cap,
                columns=len(columns(record)),
                door_s=door_s,
                read_back_s=read_back_s,
            )["close_s"]
        )
    except Exception:  # noqa: BLE001 - R-S1's own check refuses the close by its name
        return None
    return close_s if math.isfinite(close_s) and close_s > 0 else None


def iterating_caps(
    lookup: Callable[[str, str], Any], places: Mapping[str, Mapping[str, Any]]
) -> tuple[dict[str, float], dict[str, str]]:
    """Each Recycle of ``places`` that iterates now, by id, with its cap: ``IsIgnored``
    reads false, and ``MaximumIterationsValue`` gives the cap (registry
    ``recycle.IsIgnored.get`` and ``recycle.MaximumIterationsValue.get``, both verified;
    amendment 87, 87.3). A Recycle that is left out is named with what was read in the
    second mapping: where its lookup or its ``IsIgnored`` read raises, with the error;
    where ``IsIgnored`` reads false and its cap reads no number above 0 or its cap read
    raises, with :data:`CAP_UNREAD` first (it iterates: the confirmation of the 87.3
    port, nit 1)."""
    caps: dict[str, float] = {}
    unread: dict[str, str] = {}
    for uid, place in places.items():
        name = str(place.get("hysys_name") or uid)
        try:
            op = lookup("recycle", name)
            if bool(_one(op.IsIgnored)):
                continue
        except Exception as error:  # noqa: BLE001 - unread: named, left out
            unread[uid] = f"{type(error).__name__}: {error}"
            continue
        try:
            cap = _one(op.MaximumIterationsValue)
        except Exception as error:  # noqa: BLE001 - it iterates, its cap unread
            unread[uid] = f"{CAP_UNREAD} an error: {type(error).__name__}: {error}"
            continue
        number = isinstance(cap, (int, float)) and not isinstance(cap, bool)
        if not (number and math.isfinite(cap) and cap > 0):
            unread[uid] = f"{CAP_UNREAD} {cap!r}"
            continue
        caps[uid] = float(cap)
    return caps, unread


CAP_UNREAD = "MaximumIterationsValue reads"
"""How :func:`iterating_caps` names a Recycle whose ``IsIgnored`` read false and whose
cap read no number above 0, or whose cap read raised (the confirmation of the 87.3 port,
nit 1): it iterates, so a ``set_cap`` on it counts its new cap."""

LOOP_DEADLINE = "release_deadline_raised"
"""The event of :class:`LoopDeadline`'s entry around a write or a call of a step where
a Recycle iterates or reads unread; not the fatal event ``loop_deadline`` of a call past
its deadline before the parts (the review of 87.3, should-fix 2). It is logged on each
such entry, also where nothing is raised (the confirmation of the 87.3 port, nit 2):
with ``applied`` false (a Recycle unread and none iterating, or an error in R-S1's
rule); with ``applied`` true where the caps times a pass fall below the door's own
deadline, so that ``in_effect_s`` equals ``door_s``; and for a call that a check then
refuses with no release. A raise is a record with ``applied`` true and ``in_effect_s``
above ``door_s``."""


@dataclass
class LoopDeadline:
    """The raised release deadline while a Recycle iterates (amendment 87, 87.3;
    amendment 85, 85.4, item 3; R-S1's ``recycle_release_deadline`` and
    ``raised_release_deadline``). A call gives the context manager that
    :class:`.free_rounds.FreeRounds` enters around each write of the door (the
    builder's, a cap's, the fixed menu's) and each call of a step other than R-S1's
    close, in the parts where a Recycle may iterate (:attr:`parts`). It reads which
    Recycles iterate and their caps (:func:`iterating_caps`); a ``set_cap`` on one of
    them counts its new cap in place of its own. Where at least one iterates, every
    release and wait inside stands under at least the sum of their caps times the
    seconds one pass may take (R-S1's ``seconds`` for that sum: the loops are solved one
    after another; a loop nested in another may need more, which the rule does not
    bound, as R-S1's note says. R-S1's close stands outside it
    (:meth:`.free_rounds.FreeRounds.iterating`): it raises the door's deadline for its
    own cap only, so a later Recycle's close while an earlier one iterates counts its
    own cap times a pass, not the sum with the caps of those that iterate: R-S1's rule,
    a stated limit; the confirmation of the 87.3 port, nit 5), and the column step's own
    deadlines at least as long
    (``door.loop_deadline_s``); both are set back after, also after an error. Each raise
    is logged (:data:`LOOP_DEADLINE`). Where none iterates, or R-S1's module gives no
    such functions (a stand-in), nothing changes and nothing is logged."""

    door: Door
    lookup: Callable[[str, str], Any]
    places: Mapping[str, Mapping[str, Any]]
    recycle: Any
    log: Callable[[str, dict], None]
    parts: frozenset[str] = frozenset()
    """The parts in which a Recycle may iterate: from the order's first part
    ``recycle:<id>`` on (none in the short order)."""

    @contextmanager
    def __call__(
        self, what: str, part: str, cap: tuple[str, int] | None = None
    ) -> Iterator[dict[str, Any] | None]:
        release = getattr(self.recycle, "recycle_release_deadline", None)
        raised = getattr(self.recycle, "raised_release_deadline", None)
        if part not in self.parts or not (callable(release) and callable(raised)):
            yield None
            return
        caps, unread = iterating_caps(self.lookup, self.places)
        if cap is not None:
            names = {str(p.get("hysys_name") or u): u for u, p in self.places.items()}
            uid = names.get(cap[0])
            # a Recycle whose IsIgnored read false iterates though its cap read no
            # number: the known new cap counts (the review of 87.3, nit 3)
            cap_unread = str(unread.get(uid, "")).startswith(CAP_UNREAD)
            if uid in caps or cap_unread:
                caps[uid] = float(cap[1])
                unread.pop(uid, None)
        record: dict[str, Any] = {"what": what, "part": part, "caps": dict(caps)}
        if unread:
            record["unread"] = unread
        if not caps:
            if unread:
                self.log(LOOP_DEADLINE, {**record, "applied": False})
            yield None
            return
        try:
            deadline = release(
                sum(caps.values()),
                door_s=self.door.release_deadline_s,
                read_back_s=self.door.read_back_s,
            )
            seconds = float(deadline["seconds"])
        except Exception as error:  # noqa: BLE001 - logged; the door's own stands
            self.log(
                LOOP_DEADLINE,
                {
                    **record,
                    "applied": False,
                    "error": f"{type(error).__name__}: {error}",
                },
            )
            yield None
            return
        before = self.door.loop_deadline_s
        before_own = getattr(self.door, "own_release_deadline_s", None)
        with raised(self.door, seconds) as in_effect:
            # the door's attributes are set and the raise logged inside the try, so that
            # both are set back after, also where the log raises (the review of 87.3,
            # nit 4)
            try:
                record.update(
                    seconds=seconds,
                    per_pass_s=deadline.get("per_pass_s"),
                    rule=deadline.get("rule"),
                    door_s=in_effect.get("door_s"),
                    in_effect_s=in_effect.get("in_effect_s"),
                    applied=bool(in_effect.get("applied")),
                )
                if record["applied"]:
                    self.door.loop_deadline_s = in_effect.get("in_effect_s")
                    self.door.own_release_deadline_s = in_effect.get("door_s")
                self.log(LOOP_DEADLINE, record)
                yield record
            finally:
                self.door.loop_deadline_s = before
                self.door.own_release_deadline_s = before_own


def recycle_closed(read: Mapping[str, Any]) -> bool | None:
    """One Recycle read (:func:`recycle_reads`) by the test of part ``reaction_closed``:
    True where its state reads converged and ``IsIgnored`` False; False where its state
    reads another state or ``IsIgnored`` True; None where neither says False and one of
    them is unread (the guard counts it as fallen, and the pass test fails on it)."""
    state, ignored = read.get("state"), read.get("ignored")
    if (state is not None and state != step_calls.CONVERGED) or ignored is True:
        return False
    if state is None or ignored is None:
        return None
    return True


def column_converged(column: Mapping[str, Any] | None) -> bool | None:
    """The column's ``converged`` as :func:`column_step.column_state` reads it, the test
    of the pass tests: None where the column is unread or gives no answer."""
    converged = (column or {}).get("converged")
    return converged if isinstance(converged, bool) else None


def loop_members(
    column_name: str | None,
    column: Mapping[str, Any] | None,
    recycles: Sequence[Mapping[str, Any]],
) -> dict[str, bool | None]:
    """The loop's members as the guard compares them (amendment 117, 117.4, item 2):
    one entry for the column of the loop under its HYSYS name (none where the case has
    no column) and one for each Recycle of the long order under its HYSYS name (the
    ``name`` of :func:`recycle_reads`), each True, False or None by the tests of part
    ``reaction_closed``'s pass (:func:`column_converged`, :func:`recycle_closed`), so
    that the stage and the step cannot disagree on a member."""
    members: dict[str, bool | None] = {}
    if column_name:
        members[str(column_name)] = column_converged(column)
    for read in recycles:
        members[str(read.get("name") or read.get("recycle"))] = recycle_closed(read)
    return members


def recycles_closed(
    reads: Sequence[Mapping[str, Any]],
) -> tuple[bool, dict[str, Any]]:
    """Whether every Recycle read (:func:`recycle_reads`) is converged and not ignored
    (:func:`recycle_closed`), with what was read: the closed loop that part
    ``reaction_closed`` needs (6.1; amendment 88, 88.3 (b): its test also reads whether
    a Recycle is ignored, and an unread ``IsIgnored`` fails it)."""
    states = {str(r.get("recycle")): r.get("state") for r in reads}
    ignored = {str(r.get("recycle")): r.get("ignored") for r in reads}
    ok = all(recycle_closed(r) is True for r in reads)
    return ok, {"recycles": states, "recycles_ignored": ignored}


def close_numbers(one: Any, other: Any) -> bool:
    """Two mappings of numbers alike (X4's start digest): the same keys, and each pair
    of values both None or within the door's read-back tolerance (``REL_TOL``)."""
    if not isinstance(one, Mapping) or not isinstance(other, Mapping):
        return False
    if set(one) != set(other):
        return False
    for key, value in one.items():
        twin = other[key]
        if value is None or twin is None:
            if value is not twin:
                return False
            continue
        if not math.isclose(float(value), float(twin), rel_tol=REL_TOL, abs_tol=1e-12):
            return False
    return True


LOOP_HALVINGS_ROW = "BED-LOOP-HALVINGS-MAX"
"""R-S1's row of ``step_defaults.csv`` (H, a placeholder of 6: amendment 118, 118.3,
item 8): the floor of a bed's move ceiling in mode ``closed_loop`` is 2^-H doublings."""


def halvings_max(reaction: Any) -> int | None:
    """The largest H of :data:`LOOP_HALVINGS_ROW` that R-S1's own check takes: its
    module's ``HALVINGS_MAX``; None where it names none, and then no floor is armed (the
    stage keeps no copy of R-S1's bound: the readers of 7f2b498, b_cure-13)."""
    top = getattr(reaction, "HALVINGS_MAX", None)
    if isinstance(top, int) and not isinstance(top, bool) and top >= 0:
        return top
    return None


def loop_ceiling_floor(reaction: Any) -> float | None:
    """The floor of a bed's move ceiling, 2^-H doublings with H R-S1's row
    :data:`LOOP_HALVINGS_ROW` read through its module's ``load_defaults``; None where it
    does not read as a whole number from 0 to :func:`halvings_max` (R-S1's own check's
    range), or where R-S1's module names no such bound, and then X4's stop at the floor is
    not armed (the stage says so in its log)."""
    try:
        value = float(reaction.load_defaults()[LOOP_HALVINGS_ROW]["value"])
    except Exception:  # noqa: BLE001 - no row: no floor
        return None
    top = halvings_max(reaction)
    if top is None:
        return None
    if not math.isfinite(value) or value != int(value) or not 0 <= value <= top:
        return None
    return 2.0 ** -int(value)


INTERNAL_PER_H = 3600.0
"""HYSYS's internal flow unit (kgmole/s, as ``real_variable.Value`` and a
specification's ``CurrentValue`` read it) per hour."""


def kept_start_goals(
    values: Mapping[str, Any], units: Mapping[str, str]
) -> dict[str, float] | None:
    """The start goals of the cure's switch (amendment 115, 115.3, item 4; probe 35's
    switch, which kept the column on every arm): each role of :data:`START_PAIR` at the
    value that its specification reads (``CurrentValue``, ``values``), so that the
    column's state does not move; a distillate rate read in kgmole/s is turned into its
    slot's kgmole/h (``units``: each role's slot unit). None where a role reads no
    finite value or its slot's unit is another than the one the reading is turned
    into."""
    goals: dict[str, float] = {}
    for role in START_PAIR:
        value = values.get(role)
        if not isinstance(value, int | float) or not math.isfinite(value):
            return None
        unit = units.get(role) or ""
        if role == "distillate_rate":
            if unit != "kgmole/h":
                return None
            value = value * INTERNAL_PER_H
        elif unit:
            return None
        goals[role] = float(value)
    return goals


def start_pair_params(*candidates: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """The parameters of the repair's start-pair branch at part ``reaction_closed``
    (amendment 130, 130.5, item 7 (b)): the first of ``candidates`` (the cure's
    switch's, the start call's, the column's, in that order) whose ``start_pair``, a
    list of two roles, sorted, is :data:`START_PAIR`, sorted; None where none is. A
    recorded call's parameters hold lists (the builder's flat form passes
    ``column_step.from_flat``), and a pair in any other form is not taken, so that a
    later candidate is (130.5's review, nit 1). So the branch never runs the column's
    start half on a purity pair, as a builder's start call may hold one (119.6, item
    4)."""
    for given in candidates:
        if not given:
            continue
        pair = given.get("start_pair")
        if isinstance(pair, list | tuple) and sorted(map(str, pair)) == sorted(
            START_PAIR
        ):
            return dict(given)
    return None


def kept_beds_off_band(
    last: Any, detail: Mapping[str, Any]
) -> list[dict[str, Any]] | None:
    """A reaction part's entry of ``beds_off_band`` (``loop_result.json``) from its pass
    test on ``last``: the beds that the test names off their band, each with the round
    and the step number of the call (``round``, ``n``: a part's fixed action carries the
    round of the part before it, so the round alone does not tell two calls apart),
    where ``last`` is a call of step ``reaction`` that ran
    (:func:`step_calls.reaction_ran`); else None, and the part's entry stands as it
    was, so that a later call of another step, a refused call or one that raised does
    not write over it (amendment 99, 99.3, item 3). An empty entry is that of a call
    that named no bed; it names no call, since a field for it would be one more of
    ``STRUCTURE.md`` 4.6."""
    if "beds_off_band" not in detail or not step_calls.reaction_ran(last):
        return None
    return [
        {**dict(b), "round": last.get("round"), "n": last.get("n")}
        for b in detail["beds_off_band"]
    ]


def run_kind(run_folder: Path) -> str | None:
    """The kind of the run (``development`` or ``test``) as the run folder's
    ``run_case_command.json`` names it, or None where that file is missing or does not
    name one: only a development try takes the override of the call limit (amendment
    96, 96.4)."""
    try:
        command = json.loads(
            (run_folder / "run_case_command.json").read_text(encoding="utf-8")
        )
    except (OSError, ValueError):
        return None
    kind = command.get("kind") if isinstance(command, Mapping) else None
    return kind if isinstance(kind, str) else None


def recycle_reads(
    lookup: Callable[[str, str], Any],
    places: Mapping[str, Mapping[str, Any]],
    states: Mapping[int, str],
) -> list[dict[str, Any]]:
    """Each Recycle of the long order as the status shows it (``STRUCTURE.md`` 4.6: the
    ``recycles`` of a report): its id (``recycle``), HYSYS name, ``state`` (R-S1's word
    for ``RecycleConvergence``, ``states``), ``ignored`` (``IsIgnored``) and
    ``iterations`` (``IterationNumberValue``), each a verified read; a read that fails is
    None, with its error under ``read_errors``."""
    out = []
    for uid, place in places.items():
        name = str(place.get("hysys_name") or uid)
        entry: dict[str, Any] = {
            "recycle": uid,
            "name": name,
            "state": None,
            "ignored": None,
            "iterations": None,
        }
        errors: dict[str, str] = {}
        try:
            op = lookup("recycle", name)
        except Exception as error:  # noqa: BLE001 - unread: the pass tests fail on it
            op, errors["object"] = None, f"{type(error).__name__}: {error}"
        for key, member in (
            ("state", "RecycleConvergence"),
            ("ignored", "IsIgnored"),
            ("iterations", "IterationNumberValue"),
        ):
            if op is None:
                break
            try:
                value = _one(getattr(op, member))
            except Exception as error:  # noqa: BLE001 - unread, as above
                errors[member] = f"{type(error).__name__}: {error}"
                continue
            if key == "state":
                number = value if isinstance(value, (int, float)) else None
                entry[key] = (
                    states.get(int(number), f"code {number}")
                    if number is not None and math.isfinite(number)
                    else None
                )
            elif key == "ignored":
                entry[key] = bool(value)
            elif isinstance(value, (int, float)) and math.isfinite(value):
                entry[key] = int(value)
        if errors:
            entry["read_errors"] = errors
        out.append(entry)
    return out


@dataclass
class Round0Writes:
    """Round 0 of the long order (``STRUCTURE.md`` 6.1, part 1): the door's write that
    holds the solver, with every Recycle's seed under its hold, then the write of the
    values that go with the solver free (a tee's split), and the seed's step record.
    It reads as one door result (``lines``, ``passed``, ``refused``), for the part's
    tally and for what the builder sees."""

    writes: tuple[Any, ...]
    seed: Mapping[str, Any]

    @property
    def lines(self) -> list[dict[str, Any]]:
        return [line for w in self.writes for line in (w.lines or [])]

    @property
    def passed(self) -> list[Any]:
        return [item for w in self.writes for item in (w.passed or [])]

    @property
    def refused(self) -> list[Any]:
        return [item for w in self.writes for item in (w.refused or [])]


def _whole(value: Any) -> Any:
    """A whole float as an int (the builder's numbers come as JSON numbers)."""
    if isinstance(value, float) and math.isfinite(value) and value == int(value):
        return int(value)
    return value


def reaction_form(
    params: Mapping[str, Any], *, refused: Sequence[str] | None = None
) -> tuple[dict[str, Any], list[str]]:
    """The builder's flat parameters of step ``reaction`` in R-S1's form:
    ``trial_budget`` as it is (a whole number), and ``beds.<bed>.<key>`` (``volume_m3``,
    ``diameter_m``, ``pressure_drop_kPa``, ``segments``) gathered into ``beds``, a bed
    name to its values. R-S1's check judges each name and value. A name of ``refused``,
    the keys that the stage alone gives (the stage passes
    :func:`step_calls.caller_keys` of R-S1's step; None: those of no step,
    :data:`step_calls.STAGE_ONLY_KEYS`), is refused here and left out of the form
    (amendment 126, 126.6, item 1): a builder's call that gives one opens no block."""
    out: dict[str, Any] = {}
    problems: list[str] = []
    stage_keys = step_calls.caller_keys() if refused is None else tuple(refused)
    for name, value in params.items():
        if name in stage_keys:
            problems.append(
                f"{name}: only the stage gives this key, to the calls of reaction in"
                " the parts of mode closed_loop where it applies; the builder never"
                " gives it"
            )
            continue
        if name.startswith("beds."):
            bed, sep, key = name[len("beds.") :].rpartition(".")
            if not sep or not bed or not key:
                problems.append(f"{name}: name a bed's value as beds.<bed>.<key>")
                continue
            out.setdefault("beds", {}).setdefault(bed, {})[key] = _whole(value)
        else:
            out[name] = _whole(value)
    return out, problems


def recycle_form(params: Mapping[str, Any]) -> tuple[dict[str, Any], list[str]]:
    """The builder's flat parameters of step ``recycle`` (part ``recycle:<id>``) in
    R-S1's form: ``max_iterations`` (a whole number) and ``sensitivity`` (one number for
    all six) as they are, and ``sensitivity.<name>`` gathered into ``sensitivity``, a
    name to its number. R-S1's check judges each name and value."""
    out: dict[str, Any] = {}
    problems: list[str] = []
    for name, value in params.items():
        if name.startswith("sensitivity."):
            if not isinstance(out.get("sensitivity", {}), Mapping):
                problems.append(f"{name}: sensitivity is given as one number already")
                continue
            out.setdefault("sensitivity", {})[name[len("sensitivity.") :]] = value
        elif name == "sensitivity" and isinstance(out.get("sensitivity"), Mapping):
            problems.append("sensitivity: given by name already")
        else:
            out[name] = _whole(value)
    return out, problems


def reaction_help(part: str, beds: Sequence[str]) -> dict[str, Any]:
    """What the builder's prompt shows of step ``reaction``'s parameters in ``part``."""
    help_ = {
        "trial_budget": "the trials of one bed's sizing: a whole number from 1 to the"
        " row BED-TRIALS-MAX of R-S1's step_defaults.csv (left out: the row's default);"
        " the write of the kept length, and under a move ceiling the walk to it, lie"
        " outside the budget",
    }
    if step_calls.REACTION_PARTS.get(part, ("build",))[0] == "build":
        for bed in beds:
            help_[f"beds.{bed}.volume_m3"] = (
                "the bed's volume, m3, above 0 (left out: the first-volume rule)"
            )
            help_[f"beds.{bed}.diameter_m"] = "the tube diameter, m, above 0"
            help_[f"beds.{bed}.pressure_drop_kPa"] = "the bed's pressure drop, kPa"
            help_[f"beds.{bed}.segments"] = (
                "a whole number from 1 to the row PFR-SEGMENTS-MAX"
            )
    return help_


def recycle_help(caps: tuple[int, int] | None) -> dict[str, Any]:
    """What the builder's prompt shows of step ``recycle``'s parameters (a close)."""
    cap = (
        f"a whole number from {caps[0]} to {caps[1]}"
        if caps is not None
        else "a whole number inside the rows RECYCLE-CAP-MIN and RECYCLE-CAP-MAX"
    )
    return {
        "max_iterations": f"the Recycle's cap: {cap} (left out: the row"
        " RECYCLE-CAP-DEFAULT)",
        "sensitivity": "one number above 0 for all six sensitivities (left out:"
        " HYSYS's own)",
        "sensitivity.<name>": "one sensitivity by name (flow, temperature, pressure,"
        " composition, enthalpy, vapour_fraction), a number above 0",
    }


def _dump(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, indent=2, default=str) + "\n", encoding="utf-8", newline="\n"
    )


# -- an open-book run's web step (--web) ----------------------------------------------


WEB_LIST_SLOTS = frozenset({"composition", "splits"})
"""Slots that take a list (a feed's composition, a tee's splits): the web step leaves
them out, since no page prints the case's own list in its slot's order (H3's note,
"How B-S1 wires ``--web``", point 4)."""


def web_open_slots(
    instances: Sequence[SlotInstance],
    proposals: Sequence[Proposal],
    defaults: Mapping[str, Any],
) -> list[SlotInstance]:
    """The slots that the web step may fill (``--web``; ``STRUCTURE.md`` section 9), in
    the instances' order: round 0's slots of one number that the fill left open or
    filled with the model's own estimate (origin ``llm``). Never a slot that an answer,
    a kept drawing value, a DEFAULT row or a rule fills; never a column's specification
    (the column step's, not round 0's); never a list (:data:`WEB_LIST_SLOTS`); never an
    open slot that its DEFAULT row leaves to HYSYS (``keep_hysys_default``) or whose
    group another slot of the fill fills. Two open slots of one group are both open:
    :func:`web_door_items` writes one."""
    named = {p.slot: p for p in proposals}
    filled = {
        (i.unit, i.slot.group) for i in instances if i.slot.group and i.id in named
    }
    out: list[SlotInstance] = []
    for inst in instances:
        if inst.object_kind == "column_specification":
            continue
        if inst.slot.name in WEB_LIST_SLOTS:
            continue
        proposal = named.get(inst.id)
        if proposal is not None:
            if proposal.source == "llm":
                out.append(inst)
            continue
        row = defaults.get(inst.slot.default) if inst.slot.default else None
        if row is not None and getattr(row, "rule", None) == "keep_hysys_default":
            continue
        if inst.slot.group and (inst.unit, inst.slot.group) in filled:
            continue
        out.append(inst)
    return out


def web_door_items(
    kept: Sequence[Mapping[str, Any]],
    open_slots: Sequence[SlotInstance],
    proposals: Sequence[Proposal],
    *,
    registry: Any,
    defaults: Mapping[str, Any],
) -> tuple[list[DoorItem], list[dict[str, Any]]]:
    """The door items of the values that the web step kept (``web_values.values``), in
    their order: each one of origin ``web`` with the page's SHA-256 as its ``ref``, by
    ``builder`` under the values call's id (``kept.call_id``). Refused, with why: a
    value that fails the door's own check of a proposal (``check_proposal``: its range,
    its unit), and a value for a group that another value fills, the fill's (other
    than the slot's own) or one kept before it."""
    slots = {i.id: i for i in open_slots}
    groups: dict[tuple[str, str], str] = {}
    for proposal in proposals:
        inst = slots.get(proposal.slot)
        if inst is None:
            continue
        if inst.slot.group:
            groups[(inst.unit, inst.slot.group)] = inst.id
    call_id = getattr(kept, "call_id", None)
    items: list[DoorItem] = []
    refused: list[dict[str, Any]] = []
    for answer in kept:
        inst = slots.get(str(answer.get("slot")))
        if inst is None:
            refused.append({"slot": answer.get("slot"), "refused": "no open slot"})
            continue
        proposal = inst.proposal(answer.get("value"), "web", str(answer.get("ref")))
        key = (inst.unit, inst.slot.group) if inst.slot.group else None
        holder = groups.get(key) if key else None
        if holder is not None and holder != inst.id:
            refused.append(
                {
                    "slot": inst.id,
                    "refused": f"another slot of its group ({holder}) has a value",
                }
            )
            continue
        problems = check_proposal(proposal, registry, inst.slot, defaults)
        if problems:
            refused.append({"slot": inst.id, "refused": "; ".join(problems)})
            continue
        if key:
            groups[key] = inst.id
        items.append(
            DoorItem(
                proposal,
                slot_for(
                    proposal.object_kind,
                    proposal.member,
                    proposal.access,
                    proposal.slot,
                ),
                str(answer.get("reason") or ""),
                by=web_values.BUILDER,
                call_id=call_id,
            )
        )
    return items, refused


def web_step(
    deps: LoopDeps,
    run_folder: Path,
    instances: Sequence[SlotInstance],
    proposals: Sequence[Proposal],
    *,
    registry: Any,
    defaults: Mapping[str, Any],
    calls_made: list[str],
    log: Callable[[str, dict], None],
    context: Mapping[str, Any] | None = None,
    deadline_at: float | None = None,
) -> list[DoorItem]:
    """An open-book run's web step (``--web``; ``STRUCTURE.md`` section 9; H3's
    ``web_values``), after the fill and before round 0's write: the plan (one
    ``builder`` call) over :func:`web_open_slots`, the searches and the fetches of their
    hits through ``deps.web`` (C-R's wrapper, which logs, saves, blocks and caps them;
    no request after ``deadline_at``), and the values call (one ``builder`` call) over
    the saved pages. Both calls go to ``calls_made``, the build run's calls. Returns the
    door items of :func:`web_door_items`: each takes its slot's place in round 0. Every
    answer refused, by ``web_values`` or here, is logged with why; the fill's value then
    stands."""
    started = time.monotonic()
    open_slots = web_open_slots(instances, proposals, defaults)
    searches = web_values.plan(
        deps.run_agent,
        open_slots,
        call_id=calls_made,
        ctx=deps.agent_ctx,
        context=context,
    )
    log(
        "web_plan",
        {
            "call_id": searches.call_id,
            "source": searches.source,
            "open_slots": [i.id for i in open_slots],
            "searches": [s.get("query") for s in searches],
        },
    )
    pages = web_values.gather(
        deps.web, searches, run_folder / "web", log=log, deadline_at=deadline_at
    )
    kept, turned_down = web_values.values(
        deps.run_agent,
        open_slots,
        pages,
        call_id=calls_made,
        ctx=deps.agent_ctx,
        context=context,
        log=log,
    )
    items, refused = web_door_items(
        kept, open_slots, proposals, registry=registry, defaults=defaults
    )
    named = {p.slot for p in proposals}
    log(
        "web_step",
        {
            "open_slots": [i.id for i in open_slots],
            "plan_call_id": searches.call_id,
            "values_call_id": kept.call_id,
            "pages": [p.sha256 for p in pages],
            "written": [
                {
                    "slot": i.proposal.slot,
                    "value": i.proposal.value,
                    "unit": i.proposal.unit,
                    "ref": i.proposal.ref,
                }
                for i in items
            ],
            "replaced": [i.proposal.slot for i in items if i.proposal.slot in named],
            "refused": [
                *(
                    {"slot": r.get("slot"), "refused": r.get("refused")}
                    for r in turned_down
                ),
                *refused,
            ],
            "seconds": round(time.monotonic() - started, 3),
        },
    )
    return items


# -- the stage ----------------------------------------------------------------------------------


def run_loop_stage(
    folder: Any,
    sheet: AnswerSheet,
    log: Callable[[str, dict], None],
    *,
    run_id: str,
    deps: LoopDeps,
    watchdog: Any,
    on_left: Callable[[Mapping[str, Any], str], None],
) -> str:
    """The stage (see the module's text). Returns ``ok``, ``named_stop``, ``unsolved``,
    ``start_refused`` or ``session``."""
    started = time.monotonic()
    watchdog.stage = "loop"
    out = Path(folder.path) / "loop" / run_id
    out.mkdir(parents=True, exist_ok=True)
    try:
        record_path, record = find_d0_record(folder)
        # the fork's record through the fold, as stage d0 gave it to D0 (20.2.2, point 9)
        build, view = fork_record(folder, record, sheet)
        # the stops of the fork's build itself, as stage d0 takes them: before every
        # other check and before the session (amendment 26, 26.6, item 5)
        d0_driver.stop_on_fork_build(build)
        case = case_from_d0(record, build, sheet, unit_view=view)
        if case.column is None:
            raise LoopStop("no_column", "D0's record holds no column for the spec loop")
        reaction_mod, recycle_mod = r_s1_steps(deps, record)
        stop_on_other_order(
            record, reaction=reaction_mod, recycle=recycle_mod, reactions=deps.reactions
        )
        plan = long_order_plan(record, deps, reaction_mod, recycle_mod)
        defaults = load_defaults()
        # the calls of each part for the call limit (29.3): a bad row ends the stage
        # here, before its session
        per_part = calls_per_part(defaults)
        # a development try's override of the call limit (amendment 96, 96.4), read
        # only where the run folder names the kind development: there a bad value ends
        # the stage here too. A run of another kind keeps its build's default, and its
        # record says that the override was refused, with the value as it was given
        # (96.4, item 2); the log says either (the review of 96.4, nit 3)
        kind = run_kind(Path(folder.path))
        pool: int | None = None
        pool_refused: dict[str, Any] | None = None
        if kind == "development":
            pool = call_limit_override(os.environ)
        elif str(os.environ.get(CALL_LIMIT_ENV) or "").strip():
            pool_refused = {
                "value": str(os.environ[CALL_LIMIT_ENV]).strip(),
                "kind": kind,
                "why": "a test and a run of record take their build's default",
            }
        if pool is not None or pool_refused is not None:
            log(
                "call_limit_override",
                {"from": CALL_LIMIT_ENV, "taken": pool, "refused": pool_refused},
            )
        # the steps of the ramp of the purity goal (80.3, item 3): a bad row ends the
        # stage here too; the column step reads the row from the door's defaults
        purity_steps(defaults)
        purity_halvings(defaults)  # its halvings too (89.3, item 3)
        # and the raises of the reflux ratio (FIX-D0E's reflux raise)
        reflux_raise_factor(defaults)
        reflux_raise_count(defaults)
        registry = load_registry()
        case_basis = deps.case_basis
        if case_basis is None:
            try:
                from .. import case_basis as case_basis  # noqa: PLC0415 - merge 1
            except ImportError:
                case_basis = None  # a named stop where it is needed (the start pair)
        if deps.properties is None:
            raise LoopStop(
                "properties_unverified",
                "the boiling points and molecular weights are read from HYSYS only through"
                " members a probe has verified; this run was given no such read",
                [
                    {
                        "id": "q_properties",
                        "about": "component properties",
                        "asked": "the read of components.read_properties (probe 20, registry"
                        " section 31)",
                    }
                ],
            )
        from ..settings import loader  # noqa: PLC0415 - the workbook's reader

        # NoUtility (D0's stop) before HYSYS: review 3, should-fix 6
        utilities, dT_min = d0_driver.utilities_from_workbook(
            loader.read_workbook(deps.settings)
        )
        instances = [
            i
            for i in instances_for(
                case.units,
                case.feeds,
                partial_condenser=case.partial,
                spec_names=case.spec_names,
            )
            if i.slot.name not in LOOP_OWNED
        ]
        dp = defaults["CONDENSER-DP"]
        tolerance = defaults["CONDENSER-P-TOL"]  # 26.4, item 5
        mapped = answers_by_slot(
            case,
            sheet,
            build,
            slot_ids={i.id for i in instances},
            condenser_drop=(dp.id, float(dp.value or 0.0)),
            condenser_tolerance=(tolerance.id, float(tolerance.value or 0.0)),
            to_kpa_abs=getattr(case_basis, "to_kpa_abs", None),
        )
        _dump(
            out / "slots.json",
            {
                "d0_record": str(record_path),
                "slots": sorted(i.id for i in instances),
                **mapped.record(),
            },
        )
        log(
            "slots",
            {
                "slots": len(instances),
                "answered": len(mapped.by_slot),
                "unmapped": [u["id"] for u in mapped.unmapped],
            },
        )
        dropped, kept = fork_build_writes(build.writes)
        if dropped:
            write_dropped(
                Path(folder.path),
                [
                    {
                        "place": d["place"],
                        "class": d["class"],
                        "unit": d["unit"],
                        "origin": "fork_build",
                        "line": d["line"],
                    }
                    for d in dropped
                ],
            )
        log("fork_build_writes", {"dropped": len(dropped), "kept": len(kept)})
        stuck = [d for d in dropped if d["spec"] is None and d["target"] is None]
        if stuck:
            raise LoopStop(
                "dropped_fork_write",
                f"the fork's build wrote {len(stuck)} value(s) of a dropped class that"
                " the stage cannot free (lines"
                f" {', '.join(str(d['line']) for d in stuck)})",
                [
                    {
                        "id": f"q_fork_write_line_{d['line']}",
                        "about": d["place"],
                        "class": d["class"],
                        "asked": "a build without this write, or the value in the user sheet",
                    }
                    for d in stuck
                ],
            )
        product = sheet.product
        component = str(product["component"])
        purity = sheet_purity(product)
        product_key = d0_driver.match_stream(build, str(product["stream"]))
        product_stream = build.streams.get(product_key or "", None)
        if product_stream is None:
            raise LoopStop(
                "product_stream",
                f"the product stream {product['stream']!r} is not a stream of the build",
            )
        # the start rules take a product at the top or at the bottom (H6): else a named
        # stop before HYSYS; the column part takes its rule by the role
        product_role = overhead_draw(build, str(case.column_label), product)
        # the free rounds' try length, before HYSYS and any model call: with the agents
        # on and none in the deps, the harness pin's, else HarnessMissing (R39)
        try_s = loop_try_s(deps)
    except d0_driver.D0DriverStop as stop:  # LoopStop, and D0's own (NoUtility)
        path = d0_driver.write_questions(
            Path(folder.path), stop, run_id=run_id, stage="loop"
        )
        log(
            "named_stop",
            {"stop": stop.code, "message": str(stop), "questions": str(path)},
        )
        return "named_stop"

    work = out / "work.hsc"
    source = completed_case(folder, record)
    shutil.copy2(source, work)
    log("work_copy", {"from": str(source), "to": str(work)})
    # the checkpoint d0: the working copy of D0's case at the start (STRUCTURE.md 6.1)
    d0_checkpoint = out / "checkpoints" / "d0.hsc"
    d0_checkpoint.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, d0_checkpoint)
    log("checkpoint", {"name": "d0", "path": str(d0_checkpoint)})
    session = deps.session_factory(log)
    watchdog.session = session
    calls_made: list[str] = []  # this run's harness calls so far
    # the run's call limit, whose terms are known after the fill; until then the
    # override as read (amendment 114, 114.2, item 3), so that a stop before the parts
    # records it in loop_result.json too, not in the log's line only
    limit_terms: dict[str, Any] | None = None
    if pool is not None:
        limit_terms = {"limit": pool, "override": pool, "override_from": CALL_LIMIT_ENV}
    elif pool_refused is not None:
        limit_terms = {"limit": None, "override_refused": dict(pool_refused)}
    # the accepted values: the fill's, and every value the door writes (26.4, item 7)
    accepted: list[Proposal] = []
    written: list[Proposal] = []
    looping = False  # the loop handles its own deadlines (STRUCTURE.md 6.4)
    try:
        watchdog.starting = True
        try:
            session.start()
        except StartRefused as error:
            log("start_refused", {"reason": str(error)})
            return "start_refused"
        finally:
            watchdog.starting = False
        with session.deadline(OPEN_S):
            session.open(work)
        column_energy = {name: case.column for name in COLUMN_ENERGY_NAMES}
        lookup = make_lookup(session, column_energy_streams=column_energy)
        # the component reads first, so that a missing one stops before any write
        # (review 3, should-fix 6)
        props = deps.properties(session, case.component_order)
        try:
            weights, weight_sources = molecular_weights_for(
                case.component_order,
                read=lambda c: (props.get(c) or {}).get("mw"),
                read_source=str(
                    next(iter(props.values()), {}).get("source", "") if props else ""
                ),
            )
        except MissingMolecularWeight as error:
            raise LoopStop(
                "molecular_weights",
                str(error),
                [
                    {
                        "id": "q_molecular_weights",
                        "about": "component properties",
                        "asked": "a verified read or a published table of the weights",
                    }
                ],
            ) from error
        try:
            boiling = {c: float(props[c]["tb_C"]) for c in case.component_order}
        except (KeyError, TypeError, ValueError) as error:
            raise LoopStop(
                "boiling_points",
                f"a normal boiling point is not read: {type(error).__name__}: {error}",
            ) from error
        # the claim's gate inputs, built and checked as the release builds them, once
        # before the first round: inputs that cannot validate (a product the drawing
        # sends on to another unit) are the named stop gate_inputs_invalid here, not
        # after the whole loop (amendment 205, 205.3, item 2)
        gate_claim(
            case,
            record,
            product_stream=product_stream,
            component=component,
            purity=purity,
            weights=weights,
        )
        if case_basis is None and needs_conversion(case, mapped.by_slot):
            raise LoopStop(
                "case_basis_missing",
                "a feed in mass units needs case_basis.mass_to_molar_feed; case_basis.py"
                " arrives at merge 1",
            )
        feed_compositions(case, mapped.by_slot, log)
        molar_feeds(case, mapped.by_slot, weights, case_basis, log)
        trays = (record.get("columns") or {}).get(case.column_label, {}).get("trays")
        release_s = release_deadline_s(int(trays or 0), defaults)
        door = Door(
            session,
            lookup,
            out,
            registry=registry,
            defaults=defaults,
            log=log,
            book=deps.book,
            release_deadline_s=release_s,
            tee_products=tee_products(case),
        )
        written = door.written
        image_b64 = base64.b64encode(Path(deps.image).read_bytes()).decode("ascii")
        if deps.run_agent is not None:
            first = fill(
                run_agent=deps.run_agent,
                ctx=deps.agent_ctx,
                run_folder=Path(folder.path),
                image_b64=image_b64,
                instances=instances,
                sheet=sheet,
                answers_by_slot=mapped.by_slot,
                registry=registry,
                defaults=defaults,
                composition_order=case.component_order,
                log=log,
                # derived and converted entries, citable by their ids (review 4)
                extra_answers={**mapped.converted_entries(), **mapped.derived},
                # an open-book run: the values call is a builder call too (section 9)
                drawing_to_builder=bool(deps.drawing_to_builder),
                # the limits of the case's reactions file, read only where D0's record
                # holds plug-flow beds (long_order_plan), and the map of the slots whose
                # streams feed a limited unit; without a limit the request is the one of
                # 1f0c308 (amendment 210, 210.3)
                limits=plan.limits,
                enters=enters_by_slot(instances, case.units, record, plan.limits),
                # each limited unit's operations, for enters_part (Haochen's word)
                operations=limited_operations(record, plan.limits),
            )
        else:
            first = fallback_fill(
                instances,
                mapped.by_slot,
                defaults,
                composition_order=case.component_order,
            )
            log(
                "fill",
                {"source": "fallback", "agents": "off", "questions": first.questions},
            )
        calls_made = list(first.call_ids)
        accepted.extend(first.proposals)
        # who gave the fill's values: its model call (the builder) or the fallback; they
        # are written under it, in round 0 and (a partial condenser's temperature) at
        # the column step
        fill_by = "builder" if first.source == "llm" else "fallback"
        # an open-book run's web step (--web; STRUCTURE.md section 9): after the fill,
        # before round 0; each value it keeps takes its slot's place in round 0
        web_items: list[DoorItem] = []
        if deps.web is not None:
            web_items = web_step(
                deps,
                Path(folder.path),
                instances,
                first.proposals,
                registry=registry,
                defaults=defaults,
                calls_made=calls_made,
                log=log,
                context={"components": list(case.component_order)},
                deadline_at=time.monotonic() + watchdog.remaining() - END_RESERVE_S,
            )
            accepted.extend(i.proposal for i in web_items)
        web_slots = {i.proposal.slot for i in web_items}
        # the run's call limit (29.3, capped by 31.5 at CALL_LIMIT, 110 since 200.1, item 2): the calls made so far (the
        # fill's and the web step's) and CALLS_PER_PART for each part of the order
        limit_terms = call_limit(
            len(calls_made), len(plan.parts), per_part, override=pool
        )
        if pool_refused is not None:
            limit_terms["override_refused"] = pool_refused
        label = case.column_label
        # round 0 writes every value but the column's specifications (STRUCTURE.md 6.1);
        # those are the column step's first call (6.2): its condenser temperature and
        # its purity, each with the origin the fill gave it
        pre = [
            p
            for p in first.proposals
            if p.object_kind != "column_specification" and p.slot not in web_slots
        ]
        given = {
            p.slot: p
            for p in first.proposals
            if p.object_kind == "column_specification"
        }
        condenser_t = given.get(f"{label}:condenser_temperature")
        purity_given = given.get(f"{label}:final_purity")
        # round 0's pass test counts its own slots only: after a reset to d0 each one
        # needs its write again (review T9-r, finding 2)
        tally = WriteTally(frozenset([*(p.slot for p in pre), *web_slots]))
        column_params: dict[str, Any] = {}
        rule_refs: dict[str, str] = {}
        mode = "on" if deps.free_rounds == "on" else "off"
        long = bool(plan.places)
        # every Recycle takes R-S1's cold seed: the values agent gives no estimate of a
        # tear yet (a stated limit of task 11)
        estimates = {uid: step_calls.COLD_SEED_ANSWER for uid in plan.places}
        seeded: dict[str, Any] = {}  # round 0's last seed: its record and reset count
        start_call: dict[str, Any] = {}  # the last call of the column's start half
        # the start half's call that the last checkpoint saved: where a reset has come
        # since the last call, the column stands as this one left it (the review of the
        # 88.3/89.3 piece, should-fix 2)
        kept_call: dict[str, Any] = {}
        # the cap that the column's last call wrote with its first write (the start
        # half's preparation, the final half's cap) and the resets before it; and the
        # one that the last checkpoint saved, as kept_call (column_cap_now)
        cap_ran: dict[str, Any] = {}
        kept_cap: dict[str, Any] = {}
        switch_params: dict[str, Any] = {}  # the parameters of the cure's last switch
        # the column step's first named stop in each part: an unsolved run's result
        # keeps the one of the part where the run ended, though it ended on another
        # (amendment 82, 82.4, item 8; the review of (p4) to (p7), should-fix 4, note 9)
        first_column_stops: dict[str, dict[str, Any]] = {}
        # each reaction part's beds off their band at its last call of step reaction
        # that ran, with that call's round and n, for loop_result.json, so that the
        # report states them (amendment 85, 85.3, (r4); 99.3, item 3:
        # kept_beds_off_band)
        beds_off_band: dict[str, list[dict[str, Any]]] = {}
        # each bed's volume on the record on which part reaction passed, by its name:
        # the stage-only key volume_reference_m3 of every call of step reaction in a
        # part of mode closed_loop (X2 of the panel of 4 Dec;
        # step_calls.volume_reference)
        volume_reference: dict[str, float] = {}
        # each closed_loop part's calls of step reaction that ran, in order: the start
        # digest that the guard read before it, the stage's keys and R-S1's record
        # (X2, X4); and the start of the call that the guard lets run, until its
        # record is in
        reaction_calls: dict[str, list[dict[str, Any]]] = {}
        starting: dict[str, dict[str, Any]] = {}
        # the floor of a bed's move ceiling (X4's stop loop_bound); None: not armed
        ceiling_floor = (
            loop_ceiling_floor(reaction_mod) if reaction_mod is not None else None
        )
        if reaction_mod is not None:
            # logged armed or not, the floor beside its row (rule 24; the readers of
            # 7f2b498, b_cure-12)
            floor_record: dict[str, Any] = {
                "armed": ceiling_floor is not None,
                "row": LOOP_HALVINGS_ROW,
                "floor_doublings": ceiling_floor,
            }
            if ceiling_floor is None:
                top = halvings_max(reaction_mod)
                floor_record["why"] = (
                    "R-S1's module names no HALVINGS_MAX"
                    if top is None
                    else f"the row does not read as a whole number from 0 to {top}"
                )
            log("loop_ceiling_floor", floor_record)
        # the stage-only keys that R-S1's step takes (step_calls.make_steps)
        taken_keys = set(getattr(reaction_mod, "CLOSED_LOOP_KEYS", ())) & set(
            step_calls.STAGE_ONLY_KEYS
        )

        def note_column_stop(error: Any, part: str) -> None:
            # a named stop, or a refusal by name (amendment 85, 85.3, (r1))
            if isinstance(error, Mapping) and (
                error.get("class") == "stop"
                or (error.get("class") == "refused" and error.get("code"))
            ):
                first_column_stops.setdefault(
                    part,
                    {"code": error.get("code"), "part": part, "round": rounds.round_},
                )

        def round0_action() -> Any:
            # the case is D0's (at the start, or after a reset to the checkpoint d0)
            erase_dropped(door, lookup, dropped, log, round_=rounds.round_)
            prepare_column(
                session,
                lookup,
                case,
                cap=column_cap(defaults),
                switch_off=sorted({d["spec"] for d in dropped if d["spec"]}),
                release_s=release_s,
                log=log,
                door=door,
                # under part column, as on Wednesday's run: the lines of part round0
                # are round 0's values, each read back, which gate NG1 (a) reads; the
                # add of a specification writes no value (B-S1's request 4, (a))
                part="column",
                round_=rounds.round_,
            )
            items = [
                DoorItem(p, slot_for(p.object_kind, p.member, p.access, p.slot))
                for p in pre
            ] + web_items  # each under its own call (the web step's values call)
            labels = {
                "part": "round0",
                "round_": rounds.round_,
                "by": fill_by,
                "call_id": first.call_id,
            }
            if not long:
                return door.write(items, **labels)
            # the long order: every Recycle's seed under round 0's own hold, after the
            # slot values, before its one release (STRUCTURE.md 6.1, part 1); the values
            # written with the solver free (a tee's split) in a write of their own after
            ran: dict[str, Any] = {}

            def seed(block: Any) -> Any:
                ran.update(first=door.seq + 1, began=time.monotonic())
                try:
                    ran["record"] = step_calls.seed_round0(
                        block, record, estimates, recycle=recycle_mod
                    )
                finally:
                    ran.update(last=door.seq, seconds=time.monotonic() - ran["began"])
                return ran["record"]

            held = door.write(
                [i for i in items if not solver_free(i.proposal)],
                **labels,
                under_hold=seed,
                under_hold_label=step_calls.RECYCLE,
                under_hold_by=f"step:{step_calls.RECYCLE}",
            )
            free = [i for i in items if solver_free(i.proposal)]
            writes = (held, door.write(free, **labels)) if free else (held,)
            own = ran.get("record") or {}
            step = rounds.note_step(
                step_calls.RECYCLE,
                {"estimates": dict(estimates)},
                (own, bool(own.get("ok")), own.get("error")),
                by="rule",
                call_id=None,
                write_seq=(
                    [ran["first"], ran["last"]]
                    if ran.get("last", 0) >= ran.get("first", 1)
                    else None
                ),
                seconds=float(ran.get("seconds") or 0.0),
            )
            seeded.update(step=step, resets=rounds.resets)
            return Round0Writes(writes, step)

        def round0_passed(last: Any) -> tuple[bool, dict[str, Any]]:
            ok, detail = tally.test(last, rounds.resets)
            if not long:
                return ok, detail
            # the seed of the case as it stands: none after a reset to d0
            step = seeded.get("step") if seeded.get("resets") == rounds.resets else None
            seed_ok = (
                step is not None and bool(step.get("ok")) and step.get("error") is None
            )
            detail = {
                **detail,
                "seed": {"ok": seed_ok, "step": None if step is None else step["n"]},
            }
            return ok and seed_ok, detail

        def read_column_feed(
            feed: Sequence[str],
        ) -> tuple[float | None, float | None, dict[str, float | None]]:
            # the column feed's read (read_feed: its flow, the product component's
            # fraction and the fractions by component; none where the column has no
            # feed): the column part's action and part column_final's retake read it
            # alike (amendment 214, part A, A3)
            return (
                read_feed(lookup, feed[0], component, case.component_order)
                if feed
                else (None, None, {})
            )

        def column_action(part: str = "column") -> Any:
            feed = case.plan.unit(case.column).feeds

            def cannot_start(
                code: str, text: str, questions: Sequence[Mapping[str, Any]] = ()
            ) -> Any:
                # the column step cannot start on the rule: the part fails with a
                # step record of that name, with what the status read, so that the
                # free rounds (or the fixed menu) take the part, where this once
                # ended the stage (amendment 74, 74.6, item 1; amendment 76, 76.4,
                # item 2 (a)); the builder's own call of the step needs no rule
                result: dict[str, Any] = {
                    "feed": feed[0] if feed else None,
                    "unsolved": read_status(lookup, case.plan).record(),
                }
                if questions:
                    result["questions"] = [dict(q) for q in questions]
                # the stop's own name in the run's log, beside its step record (the
                # review of b-s1-a74-6, should-fix 3)
                log(
                    "column_cannot_start",
                    {"part": part, "code": code, "feed": result["feed"]},
                )
                note_column_stop({"class": "stop", "code": code}, part)
                return rounds.note_step(
                    "column",
                    {},
                    (result, False, {"class": "stop", "code": code, "text": text}),
                    by="rule",
                    call_id=None,
                    write_seq=None,
                    seconds=0.0,
                )

            flow, z, feed_z = read_column_feed(feed)
            log(
                "column_feed",
                {
                    "stream": feed[0] if feed else None,
                    "flow_kgmole_h": flow,
                    "z": z,
                    "feed_z": feed_z,
                },
            )
            # the heavy key is taken among the feed's components (R35), so the feed's
            # fractions, one per component, are needed as much as its flow and z
            if flow is None or z is None or not feed_z:
                return cannot_start(
                    COLUMN_FEED_UNKNOWN,
                    "the column feed is not known (its flow, its fraction of the"
                    " product's component or its fractions): the column step cannot"
                    " start; what leaves it unknown is upstream",
                )
            # a product drawn at the bottom is the heavy key of start_rule's rule (H6),
            # on the feed's whole composition; a stop of that rule is named by its code
            bottom = product_role in BOTTOM_PRODUCT_ROLES
            try:
                light, heavy = (
                    start_rule.bottom_keys(component, feed_z, boiling)
                    if bottom
                    else keys_of(component, boiling, feed_z)
                )
            except start_rule.StartRuleError as error:
                stop = start_rule_stop(label, component, error)
                return cannot_start(stop.code, str(stop), stop.questions)
            except LoopStop as stop:  # no_heavy_key
                return cannot_start(stop.code, str(stop), stop.questions)
            top = filled_top_pressure(first.proposals, label)
            if top is None:
                return cannot_start(
                    "no_top_pressure",
                    "the column's top pressure is not filled, so the start rule has no"
                    " relative volatility to start from",
                )
            if case_basis is None:
                # after round 0, written and read back: the start pair needs it
                raise LoopStop(
                    "case_basis_missing",
                    "case_basis.py arrives at merge 1; the start pair needs it",
                )
            try:
                alpha = case_basis.alpha_from_boiling_points(
                    boiling[light], boiling[heavy], top
                )
                if bottom:
                    z_lighter, z_heavier = start_rule.bottom_sides(
                        feed_z, boiling, light, heavy
                    )
                    pair = start_rule.bottom_start(
                        flow,
                        feed_z[light],
                        feed_z[heavy],
                        purity,
                        z_lighter=z_lighter,
                        z_heavier=z_heavier,
                        alpha=alpha,
                        case_basis=case_basis,
                    )
                else:
                    pair = start_pair(
                        flow, z, purity, alpha=alpha, case_basis=case_basis
                    )
                params = column_step.fallback_params(
                    flow=flow,
                    z=z,
                    purity=purity,
                    alpha=alpha,
                    case_basis=case_basis,
                    defaults=defaults,
                    condenser_temperature_C=(
                        float(condenser_t.value)
                        if case.partial and condenser_t is not None
                        else None
                    ),
                    # the bottom rule's start goals: the top rule is not called again
                    goals=pair if bottom else None,
                )
            except start_rule.StartRuleError as error:
                # a ValueError too: caught before case_basis's errors (H6)
                stop = start_rule_stop(label, component, error)
                return cannot_start(stop.code, str(stop), stop.questions)
            except (*basis_errors(case_basis), ValueError) as error:
                # SeparationError, VolatilityError and their kind: review 3, should-fix 6
                return cannot_start(
                    "start_pair_basis",
                    f"the start pair cannot be computed: {type(error).__name__}: {error}",
                    [
                        {
                            "id": "q_start_pair",
                            "about": label,
                            "asked": "the column's separation (keys, purity, pressure)",
                        }
                    ],
                )
            # the bottom side's record names its own terms (H6): z_light and
            # x_distillate would name the heavy key's fraction and the bottoms' purity
            # wrongly
            side_record: dict[str, Any] = (
                {
                    "side": "bottom",
                    "feed": feed[0],
                    "flow_kgmole_h": flow,
                    "feed_z": feed_z,
                    "keys": [light, heavy],
                    "z_lighter": z_lighter,
                    "z_heavier": z_heavier,
                    "x_bottoms": purity,
                }
                if bottom
                else {
                    "feed": feed[0],
                    "flow_kgmole_h": flow,
                    "z_light": z,
                    "feed_z": feed_z,
                    "x_distillate": purity,
                    "keys": [light, heavy],
                }
            )
            _dump(
                out / "start_pair.json",
                {
                    **side_record,
                    "boiling_points_C": {light: boiling[light], heavy: boiling[heavy]},
                    "top_kPa": top,
                    "alpha": alpha,
                    **pair,
                },
            )
            column_params.clear()
            column_params.update(params)
            rule_refs.clear()
            rule_refs.update({k: str(v) for k, v in pair["rules"].items()})
            return rounds.call_step("column", params, part, by="rule", call_id=None)

        def goal_refs_of(params: Mapping[str, Any]) -> dict[str, str]:
            # the refs of the start goals that a rule's call writes: the start rule's
            # formulas; where they are the goals that the cure's switch read and kept
            # (its own call, the repair's calls on its parameters), that read
            # (amendment 128, 128.12, item 5)
            kept = switch_params.get("start_goals")
            if kept is not None and params.get("start_goals") == kept:
                return dict.fromkeys(START_PAIR, KEPT_GOAL_REF)
            return dict(rule_refs)

        def column_cap_now() -> int | None:
            # the cap that the column runs on: the one that its last call wrote where
            # no reset has come since that call, else the one that the last checkpoint
            # saved (as start_params reads kept_call); None where no call has written
            # one (amendment 128, 128.12, item 6)
            cap = (cap_ran if cap_ran.get("resets") == rounds.resets else kept_cap).get(
                "cap"
            )
            return cap if isinstance(cap, int) else None

        def column_call(
            half: str = "both", part: str = "column", *, reset: bool | None = None
        ) -> Callable[[Mapping[str, Any]], tuple[dict[str, Any], bool, Any]]:
            """Step ``column`` in ``part``: both halves in the short order; the start
            half in ``column_start`` and the final half in ``column_final`` (6.1).
            ``reset`` False: a start half with no reset of the column's estimates (the
            cure's switch in ``reaction_closed``, :func:`column_switch`); None: the
            estimates cleared before a start half, as before."""

            def call(params: Mapping[str, Any]) -> tuple[dict[str, Any], bool, Any]:
                # the step's writes take the origin of who calls it: the rule (the
                # part's fixed action, the fixed menu) or the builder's call (a free
                # round)
                by_rule = rounds.calling.get("by") in ("rule", "fallback")
                call_id = rounds.calling.get("call_id")
                record = column_step.run(
                    door,
                    session,
                    lookup,
                    case,
                    params,
                    purity=purity,
                    source="rule" if by_rule else "llm",
                    ref="column step" if by_rule else str(call_id or ""),
                    purity_ref=(
                        purity_given.ref
                        if purity_given is not None
                        else "product.purity"
                    ),
                    condenser_origin=(
                        (condenser_t.source, condenser_t.ref)
                        if by_rule and condenser_t is not None
                        else None
                    ),
                    # the fill's model estimate of it goes under the fill's call, as
                    # round 0's values do (amendment 26, 26.5, item 6 (a))
                    condenser_call=(
                        (fill_by, first.call_id)
                        if by_rule
                        and condenser_t is not None
                        and condenser_t.source == "llm"
                        else None
                    ),
                    goal_refs=goal_refs_of(params) if by_rule else None,
                    by=str(rounds.calling.get("by") or "rule"),
                    call_id=call_id,
                    # the column's estimates from D0 cleared after round 0, as before
                    # the column step (review 3, should-fix 8 (c); P8's first run); the
                    # final half runs on the column as the start half left it
                    reset=(half != "final") if reset is None else reset,
                    half=half,
                    part=part,
                    round_=rounds.round_,
                    log=log,
                    # the ramp of the purity goal makes each step only where the time
                    # left before the free rounds' deadline holds it (80.3, item 3); in
                    # part reaction_closed less the deadlines of one call of reaction,
                    # so that the cure's last call has its time (amendment 127, 127.3,
                    # item 4)
                    time_left=lambda: column_time_left(part),
                    # where the ramp starts when the purity's read is not known or
                    # differs from the product stream's (amendment 85, 85.3, (r2))
                    product_fraction=lambda: read_feed(
                        lookup, product_stream, component, case.component_order
                    )[1],
                    # the rule's calls take the purity pairs in the brief's order; the
                    # builder's call keeps the pair it names (89.3, item 4)
                    in_order=by_rule,
                    # where both pairs stopped, the rule's call of the short order's
                    # column part raises the reflux ratio (FIX-D0E's reflux raise)
                    reflux_raise=by_rule and half == "both" and part == "column",
                )
                error = record.get("error")
                refused = isinstance(error, Mapping) and error.get("class") == "refused"
                if not refused and record.get("write_seq") is not None:
                    # the call's first write holds its cap (column_cap_now). A stated
                    # limit: a call whose first write failed counts too
                    cap_ran.clear()
                    cap_ran.update(
                        cap=int(params["iteration_cap"]), resets=rounds.resets
                    )
                if half in ("start", "both") and not refused:
                    # the start half's last call (a refused one wrote nothing): what it
                    # gave, who gave it, whether its start half converged and the
                    # resets before it; part column_final's rule takes it while the
                    # column stands as it left it (start_params; the review of the
                    # 88.3/89.3 piece, must-fix 1 and should-fix 2)
                    result = record.get("result") or {}
                    converged = (
                        record.get("ok") is True
                        if half == "start"
                        else bool(result) and "final_half" not in result
                    )
                    start_call.clear()
                    start_call.update(
                        params=dict(params),
                        pair=list(params.get("start_pair") or []),
                        by="rule" if by_rule else "builder",
                        converged=converged,
                        resets=rounds.resets,
                    )
                if isinstance(error, Mapping) and error.get("fatal"):
                    timeout = error.get("class") == SessionTimeout.__name__
                    raise (SessionTimeout if timeout else SessionError)(
                        str(error.get("text"))
                    )
                # under the part the call is made in: in the short order the column's
                # table serves every part (note 9)
                note_column_stop(error, str(rounds.calling.get("part") or part))
                return dict(record.get("result") or {}), bool(record.get("ok")), error

            return call

        def column_check(params: Mapping[str, Any]) -> list[str]:
            return column_step.check_params(
                params, case=case, registry=registry, defaults=defaults, purity=purity
            )

        def column_table(half: str, part: str) -> StepTable:
            return StepTable(
                {"column": column_call(half, part)},
                {"column": column_check},
                # the builder's call_step gives scalars: column_step's flat form
                {"column": column_step.from_flat},
                {"column": column_step.flat_help(case, defaults)},
            )

        def column_after(part: str, part_halves: tuple[str, ...]) -> StepTable:
            """Step ``column`` in a part of the long order after ``column_start``
            (amendment 76, 76.4, item 2 (b)): the builder's flat parameter ``half``
            names the half, one of ``part_halves``; where it is left out, the one half
            offered before ``column_final``, and from ``column_final`` on the half that
            the column's state gives (:func:`half_by_state`; amendment 88, 88.3), which
            the result names as ``half_by_default``. ``start``
            puts the column on the start pair and goals that the call gives and runs it,
            as in part ``column_start``; ``final`` switches it to the final pair from
            where it stands, as part ``column_final``'s action does where the column
            reads converged; ``both`` makes the start half and, once the column has
            converged, the final half, as that action does where the column has not
            (amendment 89, 89.3, item 1). Where ``final`` is offered, a call's
            ``final_pair`` holds the purity (the review of ``b-s1-a74-6``, must-fix
            1)."""
            calls = {half: column_call(half, part) for half in part_halves}
            # from column_final on, a call that names no half runs the half that the
            # column's state gives (amendment 88, 88.3); before it, the one offered
            by_state = {"both", "final"} <= set(part_halves)
            wrong = f"half is one of {list(part_halves)} in part {part}"
            # from column_final on, every call ends on a pair that holds the purity
            # (the review of b-s1-a74-6, must-fix 1)
            no_purity = (
                f"final_pair holds purity in part {part}: from column_final on the"
                " column ends on the pair that holds the product's purity"
            )

            def without_half(params: Mapping[str, Any]) -> dict[str, Any]:
                return {k: v for k, v in params.items() if k != "half"}

            def own_problems(params: Mapping[str, Any]) -> list[str]:
                problems = (
                    [] if params.get("half", part_halves[0]) in calls else [wrong]
                )
                final = params.get("final_pair")
                if (
                    "final" in part_halves
                    and isinstance(final, (list, tuple))
                    and "purity" not in final
                ):
                    problems.append(no_purity)
                return problems

            def call(params: Mapping[str, Any]) -> tuple[dict[str, Any], bool, Any]:
                problems = own_problems(params)
                if problems:
                    return (
                        {},
                        False,
                        {
                            "class": "refused",
                            "problems": problems,
                            "case_changed": False,
                        },
                    )
                if "half" in params or not by_state:
                    return calls[params.get("half", part_halves[0])](
                        without_half(params)
                    )
                half = half_by_state(column_step.column_state(lookup, case), part)
                result, ok, error = calls[half](dict(params))
                if result:  # the half that ran, named in the result (88.3)
                    result = {**result, "half_by_default": half}
                return result, ok, error

            def check(params: Mapping[str, Any]) -> list[str]:
                return own_problems(params) + column_check(without_half(params))

            shown = dict(column_step.flat_help(case, defaults))
            shown["half"] = {
                "one of": list(part_halves),
                "when left out": HALF_LEFT_OUT if by_state else part_halves[0],
                **{half: HALF_HELP[half] for half in part_halves},
            }
            return StepTable(
                {"column": call},
                {"column": check},
                {"column": column_step.from_flat},
                {"column": shown},
            )

        def start_params(*, rule_only: bool = False) -> dict[str, Any] | None:
            # the parameters of the start half's call that the column stands on: the
            # last call where no reset has come since it, else the one that the last
            # checkpoint saved (kept_call); only where that call converged and the
            # column stands on its pair, so that a call that failed or that a reset
            # took back drives nothing (the review of b-s1-a74-6, should-fix 2; the
            # review of the 88.3/89.3 piece, should-fix 2). With rule_only, only the
            # rule's own call: a call of both writes the start half's goals, and a
            # rule's call writes the rule's values only (the same review, must-fix 1).
            # None sends the caller to the rule's parameters
            same = start_call.get("resets") == rounds.resets
            call = start_call if same else kept_call
            given = call.get("params")
            if not given or call.get("converged") is not True:
                return None
            if rule_only and call.get("by") != "rule":
                return None
            active = column_step.column_state(lookup, case).get("active_pair")
            pair = call.get("pair") or []
            if active is None or sorted(active) != sorted(pair):
                return None
            return dict(given)

        def rule_half() -> str:
            # the half of the rule's own calls in column_final: the final half where
            # the column reads converged, both where it has not (amendment 89, 89.3,
            # item 1: Question A of request 15)
            return half_by_state(
                column_step.column_state(lookup, case), "column_final", rule=True
            )

        def column_final_action() -> Any:
            # the rule's half (rule_half) on the parameters of the start half's call
            # that the column stands on (start_params), else on the rule's; for both
            # halves only the rule's own call's (the review of the 88.3/89.3 piece,
            # must-fix 1); the half named (82.4, (p4); the review of (p4) to (p7),
            # must-fix 1)
            half = rule_half()
            given = start_params(rule_only=half == "both")
            params = {**(given or dict(column_params)), "half": half}
            first = rounds.call_step(
                "column", params, "column_final", by="rule", call_id=None
            )
            # where that call stopped on the ramp, the distillate retake (amendment
            # 214, part A); else its record, unchanged
            return column_retake(first)

        # the resets before part column_final's last retake: one retake at most
        # between two resets (amendment 214, part A, A2 (d))
        retaken: dict[str, Any] = {}

        def column_retake(first: dict[str, Any]) -> Any:
            """Part ``column_final``'s distillate retake (amendment 214, part A): where
            the rule's first call of the part (``first``, its step record) ended with
            ``purity_ramp_stopped`` and every gate holds, one second call of the rule,
            half ``both`` without a reset of the column's estimates, on the first call's
            parameters with the distillate rate's start goal alone new
            (:data:`RETAKE_RULE`, :func:`retake_goal`); its record is the part's result,
            ok or not. Else ``first``, unchanged: with no event where it did not stop on
            the ramp, and with the event ``column_retake_skipped`` and its reason
            (:data:`RETAKE_SKIPS`) where a later gate or a guard fails. Every error of
            the retake's own reads is a skip; it calls no ``cannot_start``, raises no
            stop of its own and never rewrites ``start_pair.json``."""
            error = first.get("error")
            if not (
                isinstance(error, Mapping)
                and error.get("code") == column_step.RAMP_STOPPED
            ):
                return first

            def skip(reason: str, **more: Any) -> Any:
                log(
                    "column_retake_skipped",
                    {
                        "part": "column_final",
                        "round": rounds.round_,
                        "reason": reason,
                        "why": RETAKE_SKIPS[reason],
                        **more,
                    },
                )
                return first

            def failed(exc: Exception) -> Any:
                return skip("read_failed", error=f"{type(exc).__name__}: {exc}"[:300])

            try:
                converged = column_step.column_state(lookup, case).get("converged")
            except Exception as exc:  # noqa: BLE001 - every error of a read skips
                return failed(exc)
            if converged is not True:
                return skip("column_not_converged")
            # the start call that stands is the rule's own since the last reset, not a
            # builder's (A2 (c))
            if not (
                start_call.get("by") == "rule"
                and start_call.get("resets") == rounds.resets
            ):
                return skip("not_the_rules_start")
            if retaken.get("resets") == rounds.resets:
                return skip("retaken_since_reset")
            if product_role in BOTTOM_PRODUCT_ROLES:
                return skip("bottom_product")
            need = column_call_s("both", write_s, reset=False)
            left = column_time_left("column_final")
            if left < need:
                return skip("no_time", time_left_s=left, call_s=need)
            params = {
                k: v for k, v in (first.get("params") or {}).items() if k != "half"
            }
            goals = params.get("start_goals")
            old = dict(goals) if isinstance(goals, Mapping) else {}
            try:
                feed = case.plan.unit(case.column).feeds
                vapour = top_products_of(build, str(case.column_label)).get(
                    "overhead_vapour"
                )
                flow, z, feed_z = read_column_feed(feed)
                v, y_v, _ = (
                    read_feed(lookup, vapour, component, case.component_order)
                    if vapour is not None
                    else (0.0, 0.0, {})
                )
                tmpl = template_slot(
                    "distillation", column_step.GOAL_SLOTS["start"]["distillate_rate"]
                )
                reason, reads = retake_goal(
                    flow,
                    z,
                    feed_z,
                    (v, y_v),
                    purity=purity,
                    component=component,
                    boiling=boiling,
                    goal=old.get("distillate_rate"),
                    lo=tmpl.lo,
                    hi=tmpl.hi,
                )
            except Exception as exc:  # noqa: BLE001 - every error of a read skips
                return failed(exc)
            if reason is not None:
                return skip(reason, **reads)
            # before the call (A6): the rule's parameters and refs follow the retake,
            # so that the D goal's write names it; its own record beside the start
            # pair's, which stays as part column_start wrote it
            new = {**old, "distillate_rate": reads["D_new"]}
            refs = {**rule_refs, "distillate_rate": RETAKE_REF}
            if column_params:
                column_params["start_goals"] = dict(new)
            rule_refs.clear()
            rule_refs.update(refs)
            entry = {
                "part": "column_final",
                "round": rounds.round_,
                "resets": rounds.resets,
                "first_error": error.get("code"),
                "feed": feed[0] if feed else None,
                "vapour": vapour,
                **reads,
                "old_goals": old,
                "new_goals": new,
                "refs": refs,
            }
            path, n = out / RETAKE_FILE, 1
            while path.exists():
                n += 1
                path = out / f"{Path(RETAKE_FILE).stem}_{n}.json"
            _dump(path, entry)
            log("column_retake", {**entry, "file": path.name})
            retaken["resets"] = rounds.resets
            # half both from the converged column, as the cure's switch starts
            # (reset False); the rule's call keeps the pairs' order (in_order) and
            # asks for no raise of the reflux ratio, which part column alone asks for
            call = column_call("both", "column_final", reset=False)
            return rounds.call_step(
                "column",
                {**params, "start_goals": new, "half": "both"},
                "column_final",
                by="rule",
                call_id=None,
                # the half is the call's own: column_step.run takes no half among
                # its parameters (as column_after's calls drop it)
                fn=lambda given: call({k: v for k, v in given.items() if k != "half"}),
            )

        def column_raise_cap(part: str = "column") -> Callable[[], Any]:
            def raise_cap() -> Any:
                # the fixed menu's one raise: the step again, the cap at COLUMN-CAP-FINAL
                # (in column_final on its action's half and parameters: 89.3, item 1;
                # the review of the 88.3/89.3 piece, must-fix 1)
                half = rule_half() if part == "column_final" else None
                given = start_params(rule_only=half == "both") if half else None
                if not (given or column_params):
                    return None
                raised = {
                    **(given or column_params),
                    "iteration_cap": column_cap(defaults, final=True),
                }
                if half is not None:
                    raised["half"] = half
                return rounds.call_step(
                    "column", raised, part, by="fallback", call_id=None
                )

            return raise_cap

        def column_passed(last: Any) -> tuple[bool, dict[str, Any]]:
            # read from HYSYS after any action: a write or a reset changes the column
            # too; on the final pair, its purity goal is the sheet's (80.3, item 3)
            return pass_column(column_step.column_state(lookup, case, purity=purity))

        def column_holds(part: str) -> tuple[bool, dict[str, Any]]:
            # the column as a later part reads it: converged; and in a part after
            # column_final, on its final pair with the sheet's purity as its goal, since
            # a ramp of the purity goal that stopped leaves it converged short of the
            # sheet's purity (amendment 80, 80.3, item 3); in the short order, a part
            # after the one part column (the review of b-s1-ramp)
            parts = list(plan.parts)
            anchor = "column_final" if "column_final" in parts else "column"
            late = (
                anchor in parts
                and part in parts
                and parts.index(part) > parts.index(anchor)
            )
            column = column_step.column_state(
                lookup, case, purity=purity if late else None
            )
            ok = column_converged(column) is True
            detail: dict[str, Any] = {"column_converged": column.get("converged")}
            if late:
                # the column's whole test (amendment 82, 82.4, (p1)): converged, no
                # degree of freedom left, the products known, the final pair active
                # and the sheet's purity as its goal
                whole, shown = pass_column(column)
                ok = ok and whole
                detail.update({f"column_{k}": v for k, v in shown.items()})
            return ok, detail

        def column_start_passed(last: Any) -> tuple[bool, dict[str, Any]]:
            # converged on the pair the start half's last call put on (6.1, part 3)
            return pass_column_start(
                column_step.column_state(lookup, case),
                start_call.get("pair") or list(START_PAIR),
            )

        def read_recycles() -> list[dict[str, Any]]:
            if not plan.places:
                return []
            return recycle_reads(
                lookup, plan.places, getattr(recycle_mod, "STATES", {})
            )

        def open_loop_passed(last: Any) -> tuple[bool, dict[str, Any]]:
            # solved with every Recycle still ignored (6.1, part 4); in the short order,
            # where it comes after the column, the column too as column_holds reads it,
            # so a purity goal left off the sheet's fails it (the review of b-s1-ramp)
            ok, detail = pass_open_loop(read_status(lookup, case.plan), read_recycles())
            if "column_final" in plan.parts:
                return ok, detail
            column_ok, column_detail = column_holds("open_loop")
            return ok and column_ok, {**detail, **column_detail}

        # -- R-S1's steps in their parts (step_calls; STRUCTURE.md 6.1) ---------------------
        def part_members(part: str) -> tuple[bool, frozenset[str]]:
            # the members of the loop that the reads in ``part`` name (amendment 118,
            # 118.3, item 2: G is every entry of members): each Recycle whose own part
            # comes before this one, and the column only where a Recycle whose loop
            # runs through it (the order's ``through``) was closed before the part
            # (amendment 127, 127.3, item 1 (a): so none in reaction_resize, which the
            # long order puts before every such Recycle); in reaction_closed the
            # column and every Recycle, as built. A Recycle that the order has not
            # closed yet stands ignored by design, and an entry for it would read false
            # at every trial
            order = list(plan.parts)
            before = order[: order.index(part)] if part in order else order
            closed = frozenset(
                p[len(step_calls.RECYCLE_PART) :]
                for p in before
                if p.startswith(step_calls.RECYCLE_PART)
            )
            column = bool(case.column) and (
                part == "reaction_closed" or bool(closed & set(plan.through))
            )
            return column, closed

        def guarded_part(part: str) -> bool:
            # the stage gives loop_guard only where the part's members are not empty
            # (127.3, item 1 (b)): a call with no member runs unguarded, as before X2,
            # since an empty members reads fallen at every trial
            column, closed = part_members(part)
            return column or bool(closed & set(plan.places))

        def loop_state(part: str | None = None) -> dict[str, Any]:
            # the column's state as column_state reads it, without the purity goal (a
            # call of reaction writes no specification), and each Recycle's as the
            # pass tests read it, after each release inside a call of reaction, for
            # the door's log: reads only (amendment 107, 107.2, item 5); with each
            # member's verdict by the pass test's own tests (``members``: amendment
            # 117, 117.4, item 2), in a part only the members that it has closed
            # (part_members)
            column = column_step.column_state(lookup, case) if case.column else None
            recycles = read_recycles()
            named_column, named = bool(case.column), list(recycles)
            if part is not None:
                named_column, closed = part_members(part)
                named = [r for r in recycles if str(r.get("recycle")) in closed]
            return {
                "column": column,
                "recycles": recycles,
                "members": loop_members(
                    case.column if named_column else None, column, named
                ),
            }

        def spec_goals(names: Sequence[str]) -> dict[str, float | None]:
            # each named specification's goal as HYSYS gives it (GoalValue, in its
            # internal unit): the digest compares goals with goals, never a slot
            out: dict[str, float | None] = {}
            for name in names:
                try:
                    value = float(
                        lookup(
                            "column_specification", f"{case.column}/{name}"
                        ).GoalValue
                    )
                except Exception:  # noqa: BLE001 - not known
                    value = None
                known = (
                    value is not None
                    and math.isfinite(value)
                    and value != components.UNKNOWN
                )
                out[str(name)] = value if known else None
            return out

        def bed_lengths() -> dict[str, float | None]:
            # each plug-flow bed's length as HYSYS reads it (pfr.TubeLengthValue)
            out: dict[str, float | None] = {}
            for bed in plan.beds:
                try:
                    value = float(lookup("operation", bed).TubeLengthValue)
                except Exception:  # noqa: BLE001 - not known
                    value = None
                known = value is not None and math.isfinite(value) and value > 0
                out[bed] = value if known else None
            return out

        def start_digest(part: str) -> dict[str, Any]:
            # X4's start digest of a call of reaction, read after the guard's settle
            # and before the step's block opens (reads only, no release): each bed's
            # length, the column's active pair and the goals of its active
            # specifications, and the loop's members
            state = loop_state(part)
            column = state.get("column") or {}
            pair = column.get("active_pair")
            return {
                "beds": bed_lengths(),
                "column": {
                    "pair": sorted(pair) if pair else None,
                    "goals": spec_goals(column.get("active") or []),
                },
                "members": state["members"],
            }

        def guard(part: str) -> step_calls.StageGuard:
            # the stage's rules around a call of reaction in a part of mode
            # closed_loop: a settle, then the start digest read and logged before the
            # step's block opens; in reaction_closed, X4's refusals at no release
            def rules() -> tuple[str, list[str]] | None:
                # the settle (the review of X4 of 4 Dec, must-fix 1): a call of the
                # column step runs the column in a block that writes no value, so that
                # block ends with no wait and the Recycles may still iterate; the
                # digest reads an idle solver, as probe 35 read after each column
                # call. A settle past the door's release deadline raises, as a
                # release does (a fatal error of the session)
                begun = rounds.clock()
                calling = rounds.calling or {}  # the call's own caller (call_step)
                with door.block(
                    "settle before the start digest",
                    part=part,
                    round_=rounds.round_,
                    by=str(calling.get("by") or "rule"),
                    call_id=calling.get("call_id"),
                ) as block:
                    block.wait_idle()
                read_at = rounds.clock()
                digest: dict[str, Any]
                gone: SessionError | None = None
                try:
                    # under the door's read-back deadline, as the reads after a
                    # release (amendment 114, 114.2, item 3): a read that hangs ends
                    # there, not at the command's watchdog
                    with door.session.deadline(door.read_back_s):
                        digest = start_digest(part)
                except SessionError as error:  # the deadline's end among them
                    digest, gone = {"error": f"{type(error).__name__}: {error}"}, error
                except Exception as error:  # noqa: BLE001 - reads only, logged
                    digest = {"error": f"{type(error).__name__}: {error}"}
                digest["settle_s"] = round(read_at - begun, 3)
                # the deadline that the settle stood under, the door's release
                # deadline (amendment 127, 127.3, item 5 (d))
                digest["settle_deadline_s"] = door.release_deadline_s
                digest["seconds"] = round(rounds.clock() - read_at, 3)
                digest = json.loads(json.dumps(digest, default=str))
                if gone is not None:  # logged, then raised: the session is gone
                    log(
                        "reaction_start",
                        {
                            "part": part,
                            "round": rounds.round_,
                            **digest,
                            "refused": None,
                        },
                    )
                    raise gone
                refusal = (
                    x4_refusal(part, digest) if part == "reaction_closed" else None
                )
                log(
                    "reaction_start",
                    {
                        "part": part,
                        "round": rounds.round_,
                        **digest,
                        "refused": refusal[0] if refusal else None,
                    },
                )
                if refusal is None:
                    starting[part] = {"digest": digest}
                return refusal

            return rules

        def x4_refusal(
            part: str, digest: Mapping[str, Any]
        ) -> tuple[str, list[str]] | None:
            # X4 of the panel of 4 Dec, before any write: a loop that the stage's read
            # shows not whole; a start, and the move ceilings that the call is handed,
            # equal to those of an earlier call of the part that ended loop_fell (X4,
            # point 2, as amendment 127, 127.3, item 2, reads it: R-S1's step halves a
            # bed's ceiling at each fall, so the retry under the smaller ceiling runs;
            # the carried ceiling decides, not a case reset); a bed that fell in the
            # last call with its ceiling at the floor (the stop loop_bound,
            # reaction_passed)
            members = digest.get("members")
            if (
                not isinstance(members, Mapping)
                or not members
                or any(value is not True for value in members.values())
            ):
                if "error" in digest:
                    why = f"the stage's read before the call raised: {digest['error']}"
                else:
                    read = dict(members) if isinstance(members, Mapping) else members
                    why = (
                        "the stage's read before the call shows the loop not whole:"
                        f" {read}"
                    )
                return step_calls.REACTION_ON_FALLEN_LOOP, [why]
            calls = reaction_calls.get(part, [])
            # the move ceilings that this call will be handed (amendment 127, 127.3,
            # item 2): computed here, since the refusal runs before stage_keys, as
            # stage_keys hands them (each bed's ceiling carried from the part's own
            # records, of the keys that R-S1's step takes)
            ceilings = handed_ceilings(calls)
            for index, call in enumerate(calls):
                if (
                    step_calls.ended_loop_fell(call["record"])
                    and same_start(call["digest"], digest)
                    and close_numbers(fallen_ceilings(call), ceilings)
                ):
                    return step_calls.REPEAT_OF_FALLEN_CALL, [
                        f"the call's start (bed lengths, active pair and goals, loop)"
                        f" and the move ceilings that it is handed ({ceilings}) equal"
                        f" those of call {index + 1} of part {part}, which ended"
                        f" {step_calls.LOOP_FELL}"
                    ]
            beds = floored(calls[-1]) if calls else []
            if beds:
                return step_calls.LOOP_BOUND, [at_floor(part, beds)]
            return None

        def handed_ceilings(calls: Sequence[Mapping[str, Any]]) -> dict[str, float]:
            # the ceilings that the next call of a part is handed: those that
            # stage_keys gives (move_ceilings over the part's records), where R-S1's
            # step takes the key; none where it does not
            if "move_ceiling_doublings" not in taken_keys:
                return {}
            return step_calls.move_ceilings([c["record"] for c in calls])

        def fallen_ceilings(call: Mapping[str, Any]) -> dict[str, Any]:
            # the ceilings that a noted call was handed (its keys as the step took them)
            given = call.get("keys", {}).get("move_ceiling_doublings")
            return dict(given) if isinstance(given, Mapping) else {}

        def floored(call: Mapping[str, Any]) -> list[str]:
            # the beds of a noted call of reaction whose own search or write fell given
            # their ceiling at the floor 2^-H (X4, fourth point); a bed that R-S1 held
            # after another's fall did not fall, though it may stand at the floor
            # (amendment 130, 130.5, item 7 (a): step_calls.beds_that_fell); none where
            # the floor is not armed
            if ceiling_floor is None:
                return []
            given = call.get("keys", {}).get("move_ceiling_doublings") or {}

            def handed(bed: str) -> Any:
                # a ceiling not handed (a part's first call) is 1.0, as R-S1 works
                # with it (the readers of 7f2b498, b_x2-5)
                value = given.get(bed)
                return 1.0 if value is None else value

            return [
                bed
                for bed in step_calls.beds_that_fell(call["record"])
                if isinstance(handed(bed), int | float)
                and handed(bed) <= ceiling_floor * (1.0 + REL_TOL)
            ]

        def at_floor(part: str, beds: Sequence[str]) -> str:
            return (
                f"the last call of part {part} fell at {list(beds)}, each given its"
                f" ceiling at the floor ({ceiling_floor:g} doublings)"
            )

        def same_start(one: Mapping[str, Any], other: Mapping[str, Any]) -> bool:
            # two start digests alike: the same beds, lengths, pair, goals and members,
            # numbers within the door's read-back tolerance
            if "error" in one or "error" in other:
                return False
            return (
                close_numbers(one.get("beds"), other.get("beds"))
                and same_column(one.get("column"), other.get("column"))
                and one.get("members") == other.get("members")
            )

        def same_column(one: Any, other: Any) -> bool:
            if not isinstance(one, Mapping) or not isinstance(other, Mapping):
                return False
            return (
                one.get("pair") is not None
                and one.get("pair") == other.get("pair")
                and close_numbers(one.get("goals"), other.get("goals"))
            )

        def stage_keys(part: str) -> Callable[[], dict[str, Any]]:
            # the stage-only keys of a call of reaction in a part of mode closed_loop
            # (X2; step_calls.STAGE_ONLY_KEYS; amendment 118, 118.3, item 6), made at
            # the call's start; make_steps hands in those that R-S1's step takes (its
            # CLOSED_LOOP_KEYS): the guard on where the part has members (127.3, item
            # 1 (b): guarded_part), the volumes of part reaction's pass,
            # each bed's ceiling carried from this part's records, and previous from
            # this part's last record whose loop ended whole on the pair and goals
            # that the column holds now
            def keys() -> dict[str, Any]:
                own: dict[str, Any] = {"loop_guard": True} if guarded_part(part) else {}
                if volume_reference:
                    own["volume_reference_m3"] = dict(volume_reference)
                calls = reaction_calls.get(part, [])
                ceilings = step_calls.move_ceilings([c["record"] for c in calls])
                if ceilings:
                    own["move_ceiling_doublings"] = ceilings
                start = starting.get(part)
                now = (start or {}).get("digest", {}).get("column")
                for call in reversed(calls):
                    if step_calls.loop_whole_at_end(call["record"]) and same_column(
                        call["digest"].get("column"), now
                    ):
                        previous = step_calls.previous_beds(call["record"])
                        if previous:
                            own["previous"] = previous
                        break
                if start is not None:
                    # the keys as the step is handed them (those that its
                    # CLOSED_LOOP_KEYS takes: step_calls.make_steps), so that the floor
                    # reads only ceilings that the call ran under (the review of X4)
                    handed = {k: v for k, v in own.items() if k in taken_keys}
                    start["keys"] = json.loads(json.dumps(handed, default=str))
                return own

            return keys

        def noting(part: str, fn: Any) -> Any:
            # each call of reaction in a part of mode closed_loop that ran, kept with
            # the start digest that the guard read and the keys that the stage gave; a
            # call that R-S1's check refused on the stage's own keys, after the guard
            # logged its start, logged once more by that name (amendment 128, 128.12,
            # item 1), so the log does not read as if the call ran
            def step(params: Mapping[str, Any]) -> tuple[dict[str, Any], bool]:
                try:
                    record, ok = fn(params)
                finally:
                    start = starting.pop(part, None)
                error = record.get("error") if isinstance(record, Mapping) else None
                if isinstance(error, Mapping) and "stage_key_problems" in error:
                    # the part and the code only (128.12, item 1): no field that no
                    # page or amendment names (133.6, item 4)
                    log(
                        "reaction_start_refused",
                        {"part": part, "code": step_calls.STAGE_KEYS_REFUSED},
                    )
                if start is not None and step_calls.reaction_ran(record):
                    reaction_calls.setdefault(part, []).append(
                        {
                            "digest": start["digest"],
                            "keys": start.get("keys") or {},
                            "record": record,
                        }
                    )
                return record, ok

            return step

        def opener(part: str) -> Callable[[str], Any]:
            # one block of the door per call: by step:<name> (STRUCTURE.md 4.5), the
            # builder's call id when a free round calls it; a call of reaction reads
            # the loop's state after each release (107.2, item 5)
            def open_block(step: str) -> Any:
                return door.block(
                    step,
                    part=part,
                    round_=rounds.round_,
                    by=f"step:{step}",
                    call_id=rounds.calling.get("call_id"),
                    after_release=(
                        (lambda: loop_state(part))
                        if step == step_calls.REACTION
                        else None
                    ),
                )

            return open_block

        def with_error(fn: Callable[[Mapping[str, Any]], Any]) -> Any:
            # R-S1's whole record as the result, its verdict, and its error with R-S1's
            # flags (fatal, case_changed) for FreeRounds (H4, question 2: no merge)
            def step(params: Mapping[str, Any]) -> tuple[Any, bool, Any]:
                own, ok = fn(params)
                return (
                    own,
                    bool(ok),
                    own.get("error") if isinstance(own, Mapping) else None,
                )

            return step

        recycle_caps = recycle_cap_range(recycle_mod) if long else None

        def close_guard(params: Mapping[str, Any]) -> tuple[str, list[str]] | None:
            # no close starts where its whole wait (the cap that it writes, the door's
            # own deadlines) outlasts the time left before the free rounds' deadline,
            # the wall less the end reserve (amendment 87, 87.3)
            need = close_wait_s(
                recycle_mod,
                record,
                params.get("max_iterations"),
                door_s=door.release_deadline_s,
                read_back_s=door.read_back_s,
            )
            left = door.time_left()
            if need is None or math.isnan(left) or left >= need:
                return None
            return step_calls.CLOSE_PAST_DEADLINE, [
                f"the close's whole wait ({need:g} s, R-S1's close_s for the cap that it"
                f" writes) is longer than the {left:.0f} s left before the free rounds'"
                " deadline (the wall less the end reserve)"
            ]

        def r_s1_table(part: str) -> StepTable:
            uid = (
                part[len(step_calls.RECYCLE_PART) :]
                if part.startswith(step_calls.RECYCLE_PART)
                else None
            )
            made = step_calls.make_steps(
                opener(part),
                record,
                plan.reactions,
                plan.limits,
                reaction=reaction_mod,
                recycle=recycle_mod,
                part=part,
                closed=plan.earlier(uid) if uid is not None else None,
                stage_keys=stage_keys(part),
                guard=guard(part),
                close_guard=close_guard,
            )
            if step_calls.REACTION in made:
                made[step_calls.REACTION] = noting(part, made[step_calls.REACTION])
            checks = step_calls.make_checks(
                record,
                plan.reactions,
                reaction=reaction_mod,
                recycle=recycle_mod,
                part=part,
            )
            if uid is None:
                # the builder's form refuses the keys that the stage alone gives
                # (amendment 126, 126.6, item 1), R-S1's CALLER_KEYS among them
                refused = step_calls.caller_keys(reaction_mod)
                forms = {
                    step_calls.REACTION: lambda params: reaction_form(
                        params, refused=refused
                    )
                }
                shown = {step_calls.REACTION: reaction_help(part, plan.beds)}
            else:
                forms = {step_calls.RECYCLE: recycle_form}
                shown = {step_calls.RECYCLE: recycle_help(recycle_caps)}
            return StepTable(
                {name: with_error(fn) for name, fn in made.items()},
                checks,
                forms,
                shown,
            )

        def reaction_action(part: str) -> Callable[[], Any]:
            # the part's fixed action: the step with no parameter (R-S1's rules)
            return lambda: rounds.call_step(
                step_calls.REACTION, {}, part, by="rule", call_id=None
            )

        def reaction_passed(part: str) -> Callable[[Any], tuple[bool, dict[str, Any]]]:
            def passed(last: Any) -> tuple[bool, dict[str, Any]]:
                ok, detail = pass_reaction(last, part=part)
                kept = kept_beds_off_band(last, detail)
                if kept is not None:
                    beds_off_band[part] = kept
                if part == "reaction" and ok:
                    # the volumes on which part reaction passes: the reference of every
                    # later call in a part of mode closed_loop (X2)
                    volume_reference.clear()
                    volume_reference.update(step_calls.volume_reference(last))
                if part != "reaction_closed":
                    return ok, detail
                error = last.get("error") if isinstance(last, Mapping) else None
                if (
                    isinstance(error, Mapping)
                    and error.get("code") == step_calls.LOOP_BOUND
                ):
                    # X4: a bed fell with its ceiling at the floor: the stop loop_bound
                    raise Stop(
                        f"{step_calls.LOOP_BOUND}: "
                        + "; ".join(str(p) for p in error.get("problems") or ())
                    )
                # part 9 passes only on a call of step reaction that is its last action
                # (amendment 88, 88.3 (b)): not on an older record after the fixed
                # menu's raise of the caps, or after any other action
                latest = (
                    last is rounds.acted
                    and isinstance(last, Mapping)
                    and last.get("step") == step_calls.REACTION
                )
                # it also reads the column and every Recycle converged and not ignored
                # (6.1; 88.3 (b)), the column on its final pair at the sheet's purity
                # (column_holds)
                column_ok, column_detail = column_holds(part)
                loops_ok, loops = recycles_closed(read_recycles())
                detail = {
                    **detail,
                    **column_detail,
                    **loops,
                    "last_action_is_reaction": latest,
                }
                passes = ok and column_ok and loops_ok and latest
                # X4's stop at the floor once the call that fell is in (the review of
                # X4 of 4 Dec, should-fix 5): every later call of reaction in the part
                # would be refused by it, so no column call writes before the stop
                ran = (
                    isinstance(last, Mapping)
                    and last.get("step") == step_calls.REACTION
                    and step_calls.reaction_ran(last)
                )
                calls = reaction_calls.get(part, [])
                beds = floored(calls[-1]) if ran and calls else []
                if beds and not passes:
                    raise Stop(f"{step_calls.LOOP_BOUND}: {at_floor(part, beds)}")
                return passes, detail

            return passed

        # -- the cure at part reaction_closed (the other order of 89.3) ----------------
        def spec_values(roles: Sequence[str]) -> dict[str, float | None]:
            # each role's specification's CurrentValue as HYSYS gives it (in its
            # internal unit), as probe 35 read it for its switch
            out: dict[str, float | None] = {}
            for role in roles:
                name = case.spec_names.get(role)
                try:
                    value = float(
                        lookup(
                            "column_specification", f"{case.column}/{name}"
                        ).CurrentValue
                    )
                except Exception:  # noqa: BLE001 - not known
                    value = None
                known = (
                    value is not None
                    and math.isfinite(value)
                    and value != components.UNKNOWN
                )
                out[role] = value if known else None
            return out

        def column_switch(part: str) -> Any:
            # the cure's first call (amendment 115, 115.3, item 4; probe 35's switch,
            # which kept the column on every arm): the column step's start half with no
            # reset of the column's estimates, on the rule's start pair at the values
            # that its specifications read, so that the column's state does not move;
            # the rule's final pair stays in the parameters for the ramp. A part that
            # offers the builder no start half (column_halves_offered) runs it so as
            # the rule's own call (FreeRounds.call_step's fn). The parameters are the
            # rule's, else those of the start half's last call (a builder's call where
            # the rule stopped: amendment 76, 76.4, item 2 (a)), so that the switch
            # keeps a partial condenser's temperature that the column ran on; its cap
            # the one that the column runs on (column_cap_now: a raise after
            # column_start is kept, not written back to the start cap: amendment 128,
            # 128.12, item 6); its pairs are the rule's (the start pair, and the first
            # purity pair of the brief's order for the ramp) and its start goals the
            # values kept, cited by that read (KEPT_GOAL_REF; the review of X4 of 4
            # Dec, should-fix 2: a builder's call on another pair leaves its pairs and
            # goals out)
            switch_params.clear()  # a switch that reads no value leaves none behind
            base = dict(column_params) or dict(start_call.get("params") or {})
            base.pop("half", None)
            units = {
                role: template_slot(
                    "distillation", column_step.GOAL_SLOTS["start"][role]
                ).unit
                for role in START_PAIR
            }
            goals = kept_start_goals(spec_values(START_PAIR), units)
            if goals is None or not base:
                why = (
                    "the start pair's specifications read no value to keep"
                    if base
                    else "no parameters of the column are known (the rule's, or"
                    " those of a call of its start half)"
                )
                log("column_switch_unread", {"part": part, "why": why})
                stop = {"class": "stop", "code": SWITCH_UNREAD, "text": why}
                note_column_stop(stop, part)
                return rounds.note_step(
                    "column",
                    {},
                    ({}, False, stop),
                    by="rule",
                    call_id=None,
                    write_seq=None,
                    seconds=0.0,
                )
            params = {
                **base,
                "start_pair": list(START_PAIR),
                "final_pair": list(FINAL_PAIR),
                "start_goals": dict(goals),
            }
            cap = column_cap_now()
            if cap is not None:
                params["iteration_cap"] = cap
            switch_params.update(params)
            return rounds.call_step(
                "column",
                params,
                part,
                by="rule",
                call_id=None,
                fn=column_call("start", part, reset=False),
            )

        def reaction_call(part: str, by: str = "rule") -> Any:
            return rounds.call_step(step_calls.REACTION, {}, part, by=by, call_id=None)

        def clock_before_last_call(part: str) -> None:
            # the clock before the cure's last call of reaction (amendment 127, 127.3,
            # item 4): the ramp may run up to the free rounds' deadline, so the last
            # guarded call starts only where the time left holds the deadlines of one
            # call of reaction (reaction_s); else the build stops here, unsolved with
            # the reason and the two figures, and no block of step reaction opens
            left = rounds.deadline_at - rounds.clock()
            need = reaction_s(part)
            if left < need:
                raise Stop(
                    "wall deadline (less the end reserve): "
                    f"{max(left, 0.0):.0f} s left, less than the HYSYS deadlines of one"
                    f" call of reaction in part {part} ({need:g} s)"
                )

        def ramp_then_last_call(part: str, sized: Any, by: str) -> Any:
            # after a call of reaction on the start pair (the beds sized): the ramp to
            # the sheet's purity by the rule's final half, which takes the purity pairs
            # in the brief's order where a pair's ramp stops short (89.3, item 4;
            # column_step's in_order), then a guarded call of reaction, the last
            # action, so that the sequence ends on a pair that holds the sheet's purity
            # (117.5, item 4). It stops at the first call that leaves no way on: a call
            # of reaction that did not run or ended loop_fell, a call whose bed fell
            # given its ceiling at the floor (X4's stop loop_bound, though R-S1 restored
            # the loop: every later call of reaction in the part would be refused, so
            # the pass test stops on this call before the ramp writes), a ramp that did
            # not end ok (every pair of the order stopped short: a named stop, and no
            # call of reaction on a column that holds no pair at the sheet's purity)
            if not step_calls.reaction_ran(sized) or step_calls.ended_loop_fell(sized):
                return sized
            calls = reaction_calls.get(part, [])
            if calls and floored(calls[-1]):
                return sized
            given = start_params() or dict(switch_params)
            ramped = rounds.call_step(
                "column", {**given, "half": "final"}, part, by=by, call_id=None
            )
            if ramped.get("ok") is not True:
                return ramped
            clock_before_last_call(part)
            return reaction_call(part, by=by)

        def reaction_closed_action() -> Any:
            # THE CURE (amendment 115, 115.3, item 4; 119.6, item 2; probe 35's
            # reading): the column on its start pair while the beds are sized (a switch
            # that keeps its state, then a guarded call of reaction), then the ramp to
            # the sheet's purity on the first purity pair of the brief's order (purity
            # with the reflux ratio: 89.3, item 4), then a guarded call of reaction, the
            # last action (ramp_then_last_call). A switch that did not end ok stops it;
            # the part's test then fails and the fixed menu's repair (X4) or the free
            # rounds take it
            part = "reaction_closed"
            switched = column_switch(part)
            if switched.get("ok") is not True:
                return switched
            return ramp_then_last_call(part, reaction_call(part), "rule")

        def reaction_closed_repair() -> Any:
            # X4 in place of the fixed menu's reset and run (no case reset): after a
            # call of reaction that ended loop_fell, the column step on the pair that
            # the column held at that call's start, the beds standing at their last
            # whole lengths; on the start pair too where no call of the part has sized
            # the beds on it (127.3, item 3: after switch_unread, a switch that did not
            # end ok, or a sizing call that X4 refused); else the rule's half by the
            # column's state (89.3, items 1 and 5); then a call of reaction. Both on
            # the cure's switch's parameters where it made one, else on those of the
            # start half's last call or the rule's; on the start pair only the first of
            # these that is on it (130.5, item 7 (b)); where none is known, or none on
            # the start pair where that pair is wanted, the other branch with no
            # parameters, its reason logged as column_switch_unread (a stated limit:
            # the column step then refuses the call for its missing parameters, and the
            # part fails). The other branch's call of reaction, the last action, starts
            # only where the clock holds it (130.5, item 7 (c); clock_before_last_call).
            # On the start pair the cure's order goes on from there
            # (the ramp, then the last call: ramp_then_last_call), so that a call of
            # reaction is the last action on a pair that holds the sheet's purity
            # (117.5, item 4). A column call that did not end ok stops it (a named
            # stop: the part ends with a reaction record or a named stop)
            part = "reaction_closed"
            calls = reaction_calls.get(part, [])
            last = calls[-1] if calls else None
            held = None
            if last is not None and step_calls.ended_loop_fell(last["record"]):
                held = (last["digest"].get("column") or {}).get("pair")
            given = dict(switch_params) or start_params() or dict(column_params)
            # the start-pair branch (amendment 127, 127.3, item 3; 119.6, item 4: no
            # call sizes the beds under a purity goal before one has sized them on the
            # start pair): where the column held the start pair at the fallen call's
            # start, or where no call of the part has sized the beds on the start pair,
            # the column's parameters on the start pair known (130.5, item 7 (b):
            # start_pair_params, the first of the switch's, the start call's and the
            # column's that are on it). The other branch only after a call that ran on
            # the start pair, or where no parameters of the column are known. A stated
            # limit: every noted call of the part since the stage's start counts, also
            # across a case reset, as X4's memory of fallen calls does (the review of
            # 127.3, nit 7)
            on_start = any(
                sorted((c["digest"].get("column") or {}).get("pair") or [])
                == sorted(START_PAIR)
                for c in calls
            )
            wants_start = (
                held is not None and sorted(held) == sorted(START_PAIR)
            ) or not on_start
            # the start call's parameters (a read of the column) only where the
            # switch's are not on the start pair (130.5's review, nit 2)
            on_pair = (
                start_pair_params(dict(switch_params))
                or start_pair_params(start_params())
                or start_pair_params(dict(column_params))
            )
            if not given:
                # nothing known at all: 127.3's reason, which holds for the start pair
                # too, is logged (130.5's review, nit 4)
                why = (
                    "no parameters of the column are known (the rule's, or those of a"
                    " call of its start half)"
                )
                log("column_switch_unread", {"part": part, "why": why, "repair": True})
            elif wants_start and on_pair is None:
                # the start pair wanted and no parameters on it known (130.5, item 7
                # (b)): after a switch_unread the parameters known may be a builder's
                # start call on a purity pair. The other branch, with no parameters, as
                # where none is known: the column step refuses the call for its missing
                # parameters and the part fails, so no call of reaction opens on a
                # purity goal before one has sized the beds on the start pair
                why = "no parameters of the column on the start pair are known"
                log("column_switch_unread", {"part": part, "why": why, "repair": True})
                given = {}
            elif wants_start and on_pair is not None:
                # the start half with the reset of the column's estimates, as the
                # rule's start call makes it: after a fall the column may read
                # unconverged, where the switch keeps a column that stands converged
                column = rounds.call_step(
                    "column",
                    on_pair,
                    part,
                    by="fallback",
                    call_id=None,
                    fn=column_call("start", part, reset=True),
                )
                if column.get("ok") is not True:
                    return column
                sized = reaction_call(part, by="fallback")
                return ramp_then_last_call(part, sized, "fallback")
            # where the column held another purity pair of the order at that call's
            # start, that pair is the final pair (the review of X4 of 4 Dec, a nit)
            pair = next(
                (
                    list(p)
                    for p in column_step.SPEC_PAIRS
                    if held is not None and "purity" in p and sorted(p) == sorted(held)
                ),
                None,
            )
            if pair is not None:
                given = {**given, "final_pair": pair}
            column = rounds.call_step(
                "column",
                {**given, "half": rule_half()},
                part,
                by="fallback",
                call_id=None,
            )
            if column.get("ok") is not True:
                return column
            # the clock before this branch's call of reaction, the part's last action,
            # as before the cure's last call (130.5, item 7 (c); 127.3, item 4)
            clock_before_last_call(part)
            return reaction_call(part, by="fallback")

        def recycle_action(uid: str, part: str) -> Callable[[], Any]:
            # the part's fixed action: the close with R-S1's cap row
            return lambda: rounds.call_step(
                step_calls.RECYCLE, {"recycle": uid}, part, by="rule", call_id=None
            )

        def recycle_passed(uid: str) -> Callable[[Any], tuple[bool, dict[str, Any]]]:
            def passed(last: Any) -> tuple[bool, dict[str, Any]]:
                # what HYSYS reads after any action (a write, a cap or a reset changes
                # the loop too): this Recycle and each one closed before it converged,
                # the column still converged (6.1, parts 5 and 8), after column_final
                # on its final pair at the sheet's purity (column_holds); the step's own
                # verdict on its record goes with it
                earlier = plan.earlier(uid)
                now = {r["recycle"]: r for r in read_recycles()}
                states = {u: (now.get(u) or {}).get("state") for u in [*earlier, uid]}
                column_ok, column_detail = column_holds(
                    f"{step_calls.RECYCLE_PART}{uid}"
                )
                ok = column_ok and all(
                    s == step_calls.CONVERGED for s in states.values()
                )
                detail: dict[str, Any] = {
                    "part": f"{step_calls.RECYCLE_PART}{uid}",
                    "recycles": states,
                    **column_detail,
                }
                if isinstance(last, Mapping) and last.get("step") == step_calls.RECYCLE:
                    step_ok, step_detail = pass_recycle(uid, last, closed=earlier)
                    detail["step"] = {
                        "ok": step_ok,
                        "state": step_detail.get("state"),
                        "error": step_detail.get("error"),
                    }
                return ok, detail

            return passed

        def recycle_raise_cap(uid: str, part: str) -> Callable[[], Any]:
            def raise_cap() -> Any:
                # the fixed menu's one raise: the close again at RECYCLE-CAP-MAX, from
                # the last checkpoint (R-S1's close takes an ignored Recycle only)
                if recycle_caps is None:
                    return rounds.last
                rounds.reset(
                    list(rounds.checkpoints)[-1],
                    why=f"the fixed menu closes {uid} again with its cap raised",
                )
                return rounds.call_step(
                    step_calls.RECYCLE,
                    {"recycle": uid, "max_iterations": recycle_caps[1]},
                    part,
                    by="fallback",
                    call_id=None,
                )

            return raise_cap

        cap_lo = int(defaults["COLUMN-CAP-MIN"].value)
        cap_hi = int(defaults["COLUMN-CAP-MAX"].value)
        recycle_names = {
            str(p.get("hysys_name") or u): u for u, p in plan.places.items()
        }

        def cap_range(obj: str) -> tuple[int, int] | None:
            if obj == case.column:
                return (cap_lo, cap_hi)
            return recycle_caps if obj in recycle_names else None

        def part_of(name: str) -> Part:
            if name == "round0":
                return Part(name, round0_action, round0_passed)
            if name == "reaction_closed":
                return Part(
                    name,
                    reaction_closed_action,
                    reaction_passed(name),
                    repair=reaction_closed_repair,
                )
            if name in step_calls.REACTION_PARTS:
                return Part(name, reaction_action(name), reaction_passed(name))
            if name == "column":
                return Part(
                    name, column_action, column_passed, raise_cap=column_raise_cap()
                )
            if name == "column_start":
                return Part(
                    name,
                    lambda: column_action(name),
                    column_start_passed,
                    raise_cap=column_raise_cap(name),
                )
            if name == "column_final":
                return Part(
                    name,
                    column_final_action,
                    column_passed,
                    raise_cap=column_raise_cap(name),
                )
            if name == "open_loop":
                return Part(name, None, open_loop_passed)
            uid = name[len(step_calls.RECYCLE_PART) :]
            return Part(
                name,
                recycle_action(uid, name),
                recycle_passed(uid),
                raise_cap=recycle_raise_cap(uid, name),
            )

        order = plan.parts
        # each part's own steps: R-S1's in theirs, the column's halves in the long
        # order; round 0 and the parts before column_start offer no column step (the
        # short order offers step column, both halves, in each part of its own); from
        # column_start on each part of the long order offers step column beside its
        # own: a way back to an easy pair (76.4, item 2 (b); column_halves_offered)
        part_steps = {
            name: r_s1_table(name)
            for name in order
            if name in step_calls.REACTION_PARTS
            or name.startswith(step_calls.RECYCLE_PART)
        }
        r_s1_parts = frozenset(part_steps)
        offered = column_halves_offered(order) if long else {}
        for name, part_halves in offered.items():
            if name == "column_start":  # its own table, as before
                part_steps[name] = column_table("start", name)
            else:
                part_steps[name] = with_column(
                    part_steps.get(name), column_after(name, part_halves)
                )
        both = column_table("both", "column")
        default = StepTable({}) if long else both
        # each round's own HYSYS deadlines, by the same tables (24.8, item 1)
        write_s = release_s + READ_BACK_S
        # the longest half of a part's own action: column_final's runs both where the
        # column has not converged (amendment 89, 89.3, item 1)
        halves = {"column_start": "start", "column_final": "both"}

        # a call of reaction in a part of mode closed_loop waits first for an idle
        # solver under the door's release deadline (the guard's settle; the review of
        # X4 of 4 Dec, must-fix 1)
        guarded = {
            name
            for name, (mode, _) in step_calls.REACTION_PARTS.items()
            if mode == step_calls.CLOSED_LOOP
        }

        def reaction_s(name: str) -> float:
            # one call of R-S1's step: one block of the door, after the settle. A
            # stated limit (amendment 127, 127.3, item 5 (a)): this holds, for each
            # call of reaction, one settle and one block; R-S1's further releases
            # inside a call are not counted and are bounded only by the wall watchdog
            # until L3: within a pass, as between R-S1's passes its own check on the
            # door's time left stops a further pass (87.3; the confirmation of the
            # 87.3 port, should-fix 1); nor are a guarded call's two read-back
            # deadlines, its start digest and the reads after its counted release
            # (114.2, item 3; RoundDeadlines' stated limits)
            return write_s + (release_s if name in guarded else 0.0)

        def column_time_left(part: str) -> float:
            # the time left that a call of the column step reads (its ramp's clock):
            # before the free rounds' deadline, in part reaction_closed less the
            # deadlines of one call of reaction (127.3, item 4)
            left = rounds.deadline_at - rounds.clock()
            return left - reaction_s(part) if part == "reaction_closed" else left

        def close_s(cap: int | None) -> float | None:
            # R-S1's close counts its whole wait, not one block of the door (amendment
            # 87, 87.3); None for a stand-in without R-S1's deadline: one block
            if not long:
                return None
            return close_wait_s(
                recycle_mod, record, cap, door_s=release_s, read_back_s=door.read_back_s
            )

        top_cap = recycle_caps[1] if recycle_caps else None

        def r_s1_step_s(name: str) -> float:
            # a free round's call of R-S1's step: in a part recycle:<id> the close at
            # RECYCLE-CAP-MAX, the highest cap that the call may give (87.3)
            if name.startswith(step_calls.RECYCLE_PART):
                return close_s(top_cap) or reaction_s(name)
            return reaction_s(name)

        def step_s(name: str) -> float:
            if name in offered:  # the longest half of step column it offers
                longest = max(column_call_s(h, write_s) for h in offered[name])
                return (
                    max(longest, r_s1_step_s(name)) if name in r_s1_parts else longest
                )
            if name in part_steps:  # R-S1's step
                return r_s1_step_s(name)
            return 0.0 if long else column_call_s("both", write_s)

        def action_s(name: str) -> float:
            if name == "round0":
                return ROUND0_WRITES * write_s
            if name == "column":
                return column_call_s("both", write_s)
            if name in halves:
                return column_call_s(halves[name], write_s)
            if name == "open_loop":
                return 0.0
            if name == "reaction_closed":  # the cure: the switch, the ramp, two calls
                # it holds the cure's two column halves and, for each of its two
                # calls of reaction, one settle and one block; R-S1's further releases
                # inside a call are not counted and are bounded only by the wall
                # watchdog until L3 (amendment 127, 127.3, item 5 (a)): within a pass,
                # as between R-S1's passes its own check on the door's time left stops
                # a further pass (87.3; the confirmation of the port, should-fix 1)
                return (
                    column_call_s("start", write_s, reset=False)
                    + column_call_s("final", write_s)
                    + 2 * reaction_s(name)
                )
            if name.startswith(step_calls.RECYCLE_PART):  # the close at the default cap
                return close_s(None) or reaction_s(name)
            return reaction_s(name)  # R-S1's other parts: one block of the door

        # the fixed menu's raise in a part recycle:<id>: the close at RECYCLE-CAP-MAX
        raises = {
            name: wait
            for name in order
            if name.startswith(step_calls.RECYCLE_PART)
            and (wait := close_s(top_cap)) is not None
        }
        # a Recycle may iterate from the order's first part recycle:<id> on (87.3)
        first_close = next(
            (
                i
                for i, name in enumerate(order)
                if name.startswith(step_calls.RECYCLE_PART)
            ),
            None,
        )

        rounds = FreeRounds(
            session=session,
            door=door,
            out_dir=out,
            work_case=work,
            # a free round's cited value equals its line, as in round 0 (review T9-r,
            # finding 3): the sheet's entries with the converted and derived ones, and
            # the reader's kept drawing values; no web or added answer is citable yet
            slots=Slots(
                {i.id: i for i in instances},
                cited={
                    "answer": {
                        **answer_entries(sheet),
                        **mapped.converted_entries(),
                        **mapped.derived,
                    },
                    "drawing": dict(first.kept),
                },
                composition_order=case.component_order,
                answers_by_slot=dict(mapped.by_slot),
            ),
            read_status=lambda: read_status(lookup, case.plan),
            steps=default.steps,
            step_checks=default.checks,
            step_forms=default.forms,
            step_help=default.help,
            part_steps=part_steps,
            read_recycles=read_recycles,
            recycles=tuple(recycle_names),
            cap_range=cap_range,
            deadline_at=time.monotonic() + watchdog.remaining() - END_RESERVE_S,
            log=log,
            run_agent=deps.run_agent if mode == "on" else None,
            agent_ctx=deps.agent_ctx,
            mode=mode,
            call_ids=list(calls_made),  # the fill's calls and the web step's
            call_limit=limit_terms["limit"],
            checkpoints={"d0": d0_checkpoint},
            columns=(case.column,),
            images_b64=(image_b64,) if deps.drawing_to_builder else (),
            fixed_order=PlainChooser().order,
            io_s=OPEN_S,
            try_s=try_s,
            round_hysys_s=RoundDeadlines(
                write_s=write_s,
                io_s=OPEN_S,
                steps={name: step_s(name) for name in order},
                actions={name: action_s(name) for name in order},
                raises=raises,
            ),
            loop_deadline=LoopDeadline(
                door,
                lookup,
                plan.places,
                recycle_mod,
                log,
                parts=frozenset(order[first_close:])
                if first_close is not None
                else frozenset(),
            ),
        )
        # the door's clock for R-S1's passes of mode closed_loop and the stage's check
        # before a close: the seconds left before the free rounds' deadline (87.3)
        door.time_source = lambda: rounds.deadline_at - rounds.clock()

        def keeping(part: Part) -> Part:
            # each pass saves a checkpoint: where no reset has come since the start
            # half's last call, it holds the column as that call left it, and a reset
            # in a later part goes back to it (kept_call; the review of the 88.3/89.3
            # piece, should-fix 2)
            def passed(last: Any) -> tuple[bool, dict[str, Any]]:
                ok, detail = part.passed(last)
                if ok and start_call and start_call.get("resets") == rounds.resets:
                    kept_call.clear()
                    kept_call.update(start_call)
                if ok and cap_ran and cap_ran.get("resets") == rounds.resets:
                    kept_cap.clear()
                    kept_cap.update(cap_ran)
                return ok, detail

            # every other field kept (the cap's raise, the part's own repair: X4)
            return replace(part, passed=passed)

        parts = [keeping(part_of(name)) for name in order]
        looping = True
        free = rounds.run(parts)
        calls_made = list(rounds.call_ids)
        state = column_step.column_state(lookup, case)
        loop_result = {
            "solved": free.solved,
            "rounds": free.rounds,
            "stop_reason": free.stop_reason,
            "unsolved": None,
            "active_pair": state.get("active_pair"),
            "calls_used": len(calls_made),
            "call_ids": calls_made,
            "call_limit": limit_terms,
            "seconds": None,
            "free_rounds": free.free_rounds,
            "book": deps.book,
            "inputs": stage_inputs(folder, record_path, record, sheet, deps),
            "answers_unused": answers_unused(mapped.unmapped, [*accepted, *written]),
            # the beds met short of their band or outside it, or off it after the last
            # pass at reaction_resize, by part, each with the round and n of its call
            # of reaction (amendment 85, 85.3, (r4); 99.3, items 2 and 3)
            "beds_off_band": {p: list(b) for p, b in beds_off_band.items()},
        }
        if free.solved:
            # every part passed its pass test; the case's own status must read solved
            # too before built.hsc is saved (amendment 74, 74.6, item 1)
            not_solved = unsolved_at_save(lookup, case.plan)
            reason = NOT_SOLVED_AT_SAVE
            if not_solved is None:
                # the sheet asks a purity: the column holds it active (82.4, (p1))
                not_solved = purity_inactive_at_save(lookup, case)
                reason = PURITY_INACTIVE_AT_SAVE
            if not_solved is None:
                # every Recycle converged and active: where the order ends at
                # column_final no later part reads them (the review of 82.4, (p1) to
                # (p3), note 4)
                not_solved = recycles_open_at_save(read_recycles())
                reason = RECYCLE_OPEN_AT_SAVE
            if not_solved is not None:
                loop_result["solved"] = False
                loop_result["stop_reason"] = reason
                loop_result["unsolved"] = not_solved
        else:
            try:
                loop_result["unsolved"] = read_status(lookup, case.plan).record()
            except Exception as error:  # noqa: BLE001 - HYSYS may be gone: recorded
                loop_result["unsolved"] = {
                    "read_error": f"{type(error).__name__}: {error}"
                }
        first_stop = first_column_stops.get(str(free.last_part))
        if not loop_result["solved"] and first_stop:
            # the column step's first named stop in the part where the run ended, under
            # its name, in what the run left unsolved (amendment 82, 82.4, item 8)
            loop_result["unsolved"] = {
                **(loop_result["unsolved"] or {}),
                "first_column_stop": dict(first_stop),
            }
        # the last part and the checkpoints go to the event log: loop_result.json holds
        # only the fields that STRUCTURE.md 4.6 names (review T9-r, finding 5); solved and
        # the stop reason as the check at the save leaves them (amendment 82, 82.4, item 8)
        log(
            "loop_end",
            {
                "solved": loop_result["solved"],
                "stop_reason": loop_result["stop_reason"],
                "last_part": free.last_part,
                "checkpoints": free.checkpoints,
            },
        )
        if not loop_result["solved"]:
            loop_result["seconds"] = round(time.monotonic() - started, 3)
            _dump(out / "loop_result.json", loop_result)
            log(
                "loop_unsolved",
                {
                    "stop_reason": loop_result["stop_reason"],
                    "last_part": free.last_part,
                },
            )
            return "unsolved"
        built = out / "built.hsc"
        with session.deadline(OPEN_S):
            session.save_as(
                built
            )  # with the solver free: the session refuses a held save
        lookup = make_lookup(session, column_energy_streams=column_energy)
        export_parts(
            out / "export",
            lookup=lookup,
            registry=registry,
            folder=folder,
            deps=deps,
            case=case,
            record=record,
            product_stream=product_stream,
            product_key=product_key,
            component=component,
            purity=purity,
            weights=weights,
            weight_sources=weight_sources,
            utilities=utilities,
            dT_min=dT_min,
            proposals=door.written,
            trays=trays,
            log=log,
            top_products=top_products_of(build, str(case.column_label)),
        )
        rounds.note(
            "done",
            "fixed",
            "code",
            read_status(lookup, case.plan),
            passed=True,
            detail={"built": str(built)},
        )
        with session.deadline(OPEN_S):
            session.close()
        log(
            "built",
            {
                "path": str(built),
                "sha256": hashlib.sha256(built.read_bytes()).hexdigest(),
            },
        )
        loop_result["seconds"] = round(time.monotonic() - started, 3)
        _dump(out / "loop_result.json", loop_result)
        return "ok"
    except d0_driver.D0DriverStop as stop:  # LoopStop, and D0's own (NoUtility)
        path = d0_driver.write_questions(
            Path(folder.path), stop, run_id=run_id, stage="loop"
        )
        log(
            "named_stop",
            {"stop": stop.code, "message": str(stop), "questions": str(path)},
        )
        return "named_stop"
    except SessionTimeout as error:
        if looping:  # after the loop's end (the save, the export, the close)
            log(
                "loop_session_error",
                {"class": type(error).__name__, "error": str(error)},
            )
            return "session"
        # a call past its deadline before the parts (the case's open): a limit of 6.4, so
        # the stage ends unsolved with the reason (inside the parts, FreeRounds does this)
        log("loop_deadline", {"class": type(error).__name__, "error": str(error)})
        log(
            "loop_end",
            {
                "solved": False,
                "stop_reason": f"deadline before the parts: {error}",
                "last_part": None,
                "checkpoints": {},
            },
        )
        _dump(
            out / "loop_result.json",
            {
                "solved": False,
                "rounds": 0,
                "stop_reason": f"deadline before the parts: {error}",
                "unsolved": None,
                "active_pair": None,
                "calls_used": len(calls_made),
                "call_ids": calls_made,
                "call_limit": limit_terms,
                "seconds": round(time.monotonic() - started, 3),
                "free_rounds": "on"
                if deps.free_rounds == "on" and deps.run_agent is not None
                else "off",
                "book": deps.book,
                "inputs": stage_inputs(folder, record_path, record, sheet, deps),
                "answers_unused": answers_unused(
                    mapped.unmapped, [*accepted, *written]
                ),
                # no part ran, so no bed is off its band (amendment 85, 85.3, (r4))
                "beds_off_band": {},
            },
        )
        return "unsolved"
    except SessionError as error:
        log("loop_session_error", {"class": type(error).__name__, "error": str(error)})
        return "session"
    finally:
        try:
            session.quit()
        except Exception as error:  # noqa: BLE001 - outranks the stage's outcome
            log("quit_failed", {"class": type(error).__name__, "error": str(error)})
            on_left(
                {
                    "by": "quit",
                    "pid": getattr(session, "own_pid", None),
                    "started": getattr(session, "own_started", None),
                    "error": f"{type(error).__name__}: {error}",
                },
                "the session's quit failed and its HYSYS may run: see hysys_left.json",
            )


def stage_inputs(
    folder: Any,
    record_path: Path,
    record: Mapping[str, Any],
    sheet: AnswerSheet,
    deps: LoopDeps,
) -> dict[str, Any]:
    """The run id and SHA-256 of every result that this stage read, and of every
    user-sheet file (``STRUCTURE.md`` 3.1)."""

    def sha(path: Any) -> str | None:
        return (
            hashlib.sha256(Path(path).read_bytes()).hexdigest()
            if path is not None and Path(path).is_file()
            else None
        )

    fork = Path(folder.path) / "fork"
    return {
        "d0": {
            "run_id": record.get("run_id") or record_path.parent.name,
            "sha256": sha(record_path),
            "driver_sha256": sha(d0_driver_record(folder, record, record_path)),
        },
        "fork": {
            "fork_input_sha256": sha(fork / "fork_input.json"),
            "script_sha256": sha(Path(folder.fork_output_dir) / d0_driver.SCRIPT_NAME),
            "step7_sha256": sha(Path(folder.fork_log_dir) / "step7_unit_view.json"),
            "step9_sha256": sha(Path(folder.fork_log_dir) / "step9_topology.json"),
        },
        "answers_sha256": getattr(sheet, "sha256", None),
        "image_sha256": sha(deps.image),
        "reactions_sha256": sha(deps.reactions),
        "workbook_sha256": sha(deps.settings),
    }


def d0_driver_record(
    folder: Any, record: Mapping[str, Any], record_path: Path | None = None
) -> Path | None:
    """The command's ``d0_driver_<run_id>.json`` of the run that made this D0 record (the
    same run id as its folder ``d0/<run_id>/``; review 4), never the newest by name."""
    run_id = record.get("run_id") or (
        record_path.parent.name if record_path is not None else None
    )
    if not run_id:
        found = sorted(Path(folder.path).glob("d0/*/d0_record.json"))
        run_id = found[-1].parent.name if found else None
    path = Path(folder.path) / f"d0_driver_{run_id}.json"
    return path if run_id and path.is_file() else None


def recycles_of(record: Mapping[str, Any]) -> list[dict[str, str]]:
    """Each Recycle of the D0 record with the stream it takes in and the estimate it
    puts out (its operation's feed and product)."""
    operations = record.get("structure_operations") or {}
    out = []
    for name, entry in (record.get("recycles") or {}).items():
        hysys_name = (entry or {}).get("hysys_name") or name
        op = operations.get(hysys_name) or {}
        feeds, products = op.get("feeds") or [], op.get("products") or []
        if len(feeds) != 1 or len(products) != 1:
            raise LoopStop(
                "recycle_ports",
                f"the Recycle {hysys_name!r} has {len(feeds)} inlets and {len(products)}"
                " outlets in the D0 record, not one of each",
            )
        out.append({"name": hysys_name, "inlet": feeds[0], "outlet": products[0]})
    return out


READ_TERM_SLOTS = ("object", "name", "member", "unit")
"""The slots by which two read terms are one read, beside their ``components``."""


def _key_part(value: Any) -> Any:
    """A slot's value as a part of a read's key (a list as a tuple)."""
    if isinstance(value, list | tuple):
        return tuple(_key_part(v) for v in value)
    if isinstance(value, Mapping):
        return tuple(sorted((str(k), _key_part(v)) for k, v in value.items()))
    return value


def d0_read_terms(record: Mapping[str, Any]) -> list[dict[str, Any]]:
    """The D0 record's read terms: the claim's ``extra_reads`` (amendment 25, 25.1, item
    9). Each ``read``, ``total``, item of ``parts`` and ``of`` of a relative ``tolerance``
    of the invariant terms of ``completion.substitute_units`` and
    ``completion.add_outlets``, each once by object, name, member, unit and components, in
    the record's order, each a copy of the read as the record gives it. These are the
    terms that the bench path's ``specification.invariant_reads`` collects and that the
    checker's ``acceptance.d0_reads`` compares the claim with (rule (c) of R6), found by a
    walk of the raw record of this module's own: the chain imports neither the bench
    module nor its strict reader. What is not a block, an item, a term or a read is
    passed over, as the checker passes it over; a record with none gives an empty list.
    D0 writes a read with the read slots, ``components`` and ``note`` only
    (``completion.check_invariant``); a read with another slot makes the claim the named
    stop ``gate_inputs_invalid``."""
    completion = record.get("completion")
    reads: list[dict[str, Any]] = []
    seen: set[tuple[Any, ...]] = set()

    def take(read: Any) -> None:
        if not isinstance(read, Mapping):
            return
        components = read.get("components")
        key = (
            *(_key_part(read.get(slot)) for slot in READ_TERM_SLOTS),
            _key_part(components) if components else None,
        )
        if key not in seen:
            seen.add(key)
            reads.append(json.loads(json.dumps(read)))

    for block in ("substitute_units", "add_outlets"):
        items = completion.get(block) if isinstance(completion, Mapping) else None
        for item in items if isinstance(items, list) else ():
            terms = item.get("invariant") if isinstance(item, Mapping) else None
            for term in terms if isinstance(terms, list) else ():
                if not isinstance(term, Mapping):
                    continue
                take(term.get("read"))
                take(term.get("total"))
                parts = term.get("parts")
                for part in parts if isinstance(parts, list) else ():
                    take(part)
                tolerance = term.get("tolerance")
                if (
                    isinstance(tolerance, Mapping)
                    and tolerance.get("rule") == "relative"
                ):
                    take(tolerance.get("of"))
    return reads


def beds_from_steps(out: Path, record: Mapping[str, Any]) -> list[dict[str, Any]]:
    """The beds of the last reaction step that holds a result (``steps/<n>_reaction.json``
    by number, R-S1's whole record under its ``result``: ``step_calls.last_beds``; a
    refused or failed call is passed over), in the form of ``physical.json``:
    ``hysys_name``, ``outlet`` (the bed's product in the D0 record, else the step
    record's), ``area_m2`` (the flow area from the tube diameter and the tube count as
    read back), ``void_fraction``, and ``volume_m3`` (the volume of the read-back
    geometry, as the step records it) only when it is a finite number above 0:
    ``plain_base``'s folder check refuses any other value of that optional key, and a bed
    without it is unsized in the cost estimate unless a search variable moves it (A-S2's
    request of 2 Dec, 15:03). A bed that lacks a key of R-S1's request 11
    (``step_calls.BED_KEYS``) is the named stop ``reaction_beds``."""
    operations = record.get("structure_operations") or {}
    paths = sorted(
        Path(out, "steps").glob("*_reaction.json"),
        key=lambda path: int(path.name.split("_", 1)[0]),
    )
    records = [json.loads(path.read_text(encoding="utf-8")) for path in paths]
    try:
        found = step_calls.last_beds(records)
    except step_calls.StepCallError as error:
        raise LoopStop(
            "reaction_beds",
            f"the last reaction step's beds cannot go to physical.json: {error}",
        ) from error
    beds = []
    for bed in found:
        name = bed.get("hysys_name") or bed.get("name")
        products = (operations.get(name) or {}).get("products") or []
        d, tubes = bed.get("diameter_m"), bed.get("tubes")
        area = (
            math.pi * float(d) ** 2 / 4.0 * float(tubes)
            if isinstance(d, (int, float)) and isinstance(tubes, (int, float))
            else None
        )
        entry = {
            "hysys_name": name,
            "outlet": products[0] if len(products) == 1 else bed.get("outlet"),
            "area_m2": area,
            "void_fraction": bed.get("void_fraction"),
        }
        volume = bed.get("volume_m3")
        if (
            isinstance(volume, (int, float))
            and not isinstance(volume, bool)
            and math.isfinite(volume)
            and volume > 0
        ):
            entry["volume_m3"] = float(volume)
        beds.append(entry)
    return beds


_STREAM_KEYS = {
    "Temperature.SetValue": ("Temperature", "C"),
    "Pressure.SetValue": ("Pressure", "kPa"),
    "MolarFlow.SetValue": ("MolarFlow", "kgmole/h"),
}
_DROP_KEYS = {
    "heater": ("PressureDrop", "kPa"),
    "cooler": ("PressureDrop", "kPa"),
    "vessel": ("VesselPressureDrop", "kPa"),
}


def base_reads_for(
    lookup: Callable[[str, str], Any],
    proposals: Sequence[Proposal],
    registry: Any,
    *,
    tray_section: str | None = None,
) -> tuple[dict[str, float], list[dict[str, str]]]:
    """``base_reads.json``: the base values of the written slots in B-S2's keys (A1's
    ``base_read_keys``: ``<object>|<name>|<member>|<unit>``, a column specification's goal
    as ``column_spec|<column>/<spec>|GoalValue|-``, a tee's split as
    ``operation|<tee>|SplitsValue[<i>]|-``), each read from the open case through a member
    that the registry verifies for the read; a key without one is left out and listed."""
    out: dict[str, float] = {}
    left: list[dict[str, str]] = []

    def read(key: str, verified: bool, fn: Callable[[], Any]) -> None:
        if not verified:
            left.append({"key": key, "why": "no verified read"})
            return
        try:
            value = float(fn())
        except Exception as error:  # noqa: BLE001 - left out, listed
            left.append({"key": key, "why": f"{type(error).__name__}: {error}"})
            return
        if not math.isfinite(value) or value <= -32766:
            left.append({"key": key, "why": "unknown"})
            return
        out[key] = value

    seen = set()
    for p in proposals:
        kind, member, name = p.object_kind, p.member, p.object_name
        if (kind, member, name) in seen:
            continue
        seen.add((kind, member, name))
        if kind == "material_stream" and member in _STREAM_KEYS:
            head, unit = _STREAM_KEYS[member]
            read(
                base_reads_key("stream", name, head, unit),
                registry.is_verified("material_stream", f"{head}.GetValue", "call"),
                lambda h=head, u=unit, n=name: getattr(lookup("stream", n), h).GetValue(
                    u
                ),
            )
        elif kind == "tee" and member == "SplitsValue":
            if not registry.is_verified("tee", "SplitsValue", "get"):
                left.append(
                    {
                        "key": f"operation|{name}|SplitsValue|-",
                        "why": "no verified read",
                    }
                )
                continue
            try:
                values = [float(v) for v in lookup("operation", name).SplitsValue]
            except Exception as error:  # noqa: BLE001 - left out, listed
                left.append(
                    {"key": f"operation|{name}|SplitsValue|-", "why": str(error)}
                )
                continue
            for i, v in enumerate(values):
                out[base_reads_key("operation", name, f"SplitsValue[{i}]", "-")] = v
        elif kind == "column_specification" and member == "GoalValue":
            read(
                base_reads_key("column_spec", name, "GoalValue", "-"),
                registry.is_verified("column_specification", "GoalValue", "get"),
                lambda n=name: lookup("column_specification", n).GoalValue,
            )
        elif kind in _DROP_KEYS and member.endswith(".SetValue"):
            head, unit = _DROP_KEYS[kind]
            read(
                base_reads_key("operation", name, head, unit),
                registry.is_verified(kind, f"{head}.GetValue", "call"),
                lambda h=head, u=unit, n=name: getattr(
                    lookup("operation", n), h
                ).GetValue(u),
            )
        elif kind == "tray_section" and member in (
            "TopStagePressure.SetValue",
            "BottomStagePressure.SetValue",
        ):
            head = member.split(".")[0]
            read(
                base_reads_key("tray_section", name, head, "kPa"),
                registry.is_verified("tray_section", head, "get"),
                lambda h=head, n=name: getattr(lookup("tray_section", n), h).GetValue(
                    "kPa"
                ),
            )
    if tray_section is not None:
        # the stage count, which A1 reads first from base_reads.json (B-S2's
        # a1_slots: "tray_section|<section>|NumberOfTrays|stages")
        read(
            base_reads_key("tray_section", tray_section, "NumberOfTrays", "stages"),
            registry.is_verified("tray_section", "NumberOfTrays", "get"),
            lambda: lookup("tray_section", tray_section).NumberOfTrays,
        )
    return out, left


_NOT_IN_MATERIAL_ID = re.compile(r"[^a-z0-9_]")


def feed_material_ids(labels: Sequence[str]) -> dict[str, str]:
    """``physical.json``'s ``feed_materials`` (amendment 46, 46.3; Haochen's word, 46.1,
    item 2): each purchased feed's label to its material id, ``feed_`` and the label in
    lower case with every character other than ``a`` to ``z``, ``0`` to ``9`` and ``_``
    replaced by ``_`` (``1`` -> ``feed_1``, as before the change; ``F-1`` ->
    ``feed_f_1``; ``Fresh feed`` -> ``feed_fresh_feed``). So the id fits the sheet
    catalogue's pattern for a ``material`` cell
    (``settings.catalogue.MATERIAL_PATTERN``) whatever the label, and a row of
    ``prices`` can price the feed (46.2). The keys stay the labels, in their order. Two
    feeds whose labels give one id stop the export (``feed_id_shared``), naming both
    labels."""
    ids: dict[str, str] = {}
    label_of: dict[str, str] = {}
    for label in labels:
        ident = "feed_" + _NOT_IN_MATERIAL_ID.sub("_", str(label).lower())
        if ident in label_of:
            raise LoopStop(
                "feed_id_shared",
                f"the feeds {label_of[ident]!r} and {label!r} get one material id"
                f" {ident!r} (feed_ and the label in lower case, every character other"
                " than a to z, 0 to 9 and _ replaced by _), so no row of the sheet's"
                " prices can tell them apart",
            )
        label_of[ident] = label
        ids[label] = ident
    return ids


def energy_stream_entry(
    hysys_name: str,
    given: Mapping[str, Any],
    rule: Mapping[str, Any] | None,
    outlet_temperatures: Sequence[float | None],
    *,
    utilities: Mapping[str, Any],
    dT_min: float,
) -> dict[str, Any]:
    """A unit's ``energy_stream`` in ``spec_manifest.json``: the utility that D0 tagged
    (``given``, from the command's ``d0_driver_<run_id>.json``). For a heater or cooler
    whose utility D0 took by the provisional rule ``utility_without_outlet`` (no outlet
    temperature was answered before round 0), the rule ``utility_for`` on its solved
    outlet temperature, the highest for heating and the lowest for cooling (R-S1's
    request 13 (a)). The OpEx reads this entry (``metrics_engine.plan_from_manifest``).
    The D0 record still holds the provisional tag, which A-S2's screening CapEx reads
    for the unit's class, so the entry names it in ``d0_tag`` (``provisional`` true):
    a reader of D0's tags takes this entry's utility instead (request to A-S1 and A-S2,
    the review of request 13, item 1).

    A provisional utility is never kept unchosen (the review's item 5): an outlet that
    cannot be read stops the export (``outlet_not_read``), and an outlet that no
    utility of the workbook reaches stops it as D0 stopped with an answered outlet
    (:class:`d0_driver.NoUtility`, ``no_utility``)."""
    entry: dict[str, Any] = {"hysys_name": hysys_name, "utility": given["utility"]}
    if not (rule and rule.get("provisional")):
        return entry
    kind, unit = str(rule["kind"]), rule.get("unit")
    temperatures = [t for t in outlet_temperatures if t is not None]
    if not temperatures:
        raise LoopStop(
            "outlet_not_read",
            f"{unit}: the solved outlet temperature could not be read, so the {kind}"
            f" utility that D0 took provisionally ({given['utility']}) cannot be"
            " chosen again",
            [
                {
                    "id": f"q_outlet_{unit}",
                    "about": unit,
                    "kind": kind,
                    "asked": "the solved outlet temperature (its product's Temperature)",
                }
            ],
        )
    outlet = max(temperatures) if kind == d0_driver.HEATING else min(temperatures)
    utility, why = d0_driver.utility_for(kind, outlet, utilities, dT_min, unit=unit)
    entry.update(
        utility=utility,
        rule=f"{why}; on the solved outlet",
        d0_tag={
            "utility": given["utility"],
            "rule": rule.get("rule"),
            "provisional": True,
        },
    )
    return entry


def top_products_of(build: Any, column: str) -> dict[str, str]:
    """The column's products that leave at the top, by role
    (``d0_driver.TOP_PRODUCT_ROLES``: the distillate, and the overhead vapour of a
    partial condenser), each as its HYSYS name."""
    return {
        role: build.streams.get(stream, stream)
        for role, stream in build.column_products.get(column, {}).items()
        if role in d0_driver.TOP_PRODUCT_ROLES
    }


def _known(value: float | None) -> float | None:
    """``value``, or None where it is no number HYSYS knows (its empty value)."""
    if value is None or not math.isfinite(value) or value <= -32766:
        return None
    return value


def column_pressures(
    lookup: Callable[[str, str], Any],
    registry: Any,
    *,
    tray_section: str,
    top_products: Mapping[str, str],
    reads: Mapping[str, Mapping[str, float | None]],
) -> dict[str, dict[str, Any]]:
    """The pressure record (amendment 30, 30.7, item 5 (d); C-R's request 1 (b)): after
    stage ``loop``, the pressure of the column's top stage and the pressure of each
    product that leaves at the top (:func:`top_products_of`), as HYSYS gives them in the
    solved case, each under its own name (``top_stage``; the product's role). The top
    stage is read as :func:`base_reads_for` reads it (``tray_section``
    ``TopStagePressure``, in kPa); a product's pressure is the export's own read of the
    product (``read_streams``: ``material_stream`` ``Pressure.GetValue``), else read
    here. Each entry gives the registry's word on its read (``verified``). A value that
    cannot be read, or HYSYS's empty value, is null, with ``why``; so is a top product
    that the case does not hold (its lookup's error), and the record never stops the
    export. The record changes nothing in the case."""
    try:
        value: float | None = float(
            lookup("tray_section", tray_section).TopStagePressure.GetValue("kPa")
        )
        why = "unknown"
    except Exception as error:  # noqa: BLE001 - recorded with why
        value, why = None, f"{type(error).__name__}: {error}"
    top: dict[str, Any] = {
        "object": tray_section,
        "member": "TopStagePressure",
        "unit": "kPa",
        "value": _known(value),
        "verified": registry.is_verified("tray_section", "TopStagePressure", "get"),
    }
    if top["value"] is None:
        top["why"] = why
    out: dict[str, dict[str, Any]] = {"top_stage": top}
    read = dict(reads)
    lost: dict[str, str] = {}
    for stream in sorted({s for s in top_products.values() if s not in reads}):
        try:
            read.update(read_streams(lookup, [stream]))
        except Exception as error:  # noqa: BLE001 - recorded with why
            lost[stream] = f"{type(error).__name__}: {error}"
    verified = registry.is_verified("material_stream", "Pressure.GetValue", "call")
    for role, stream in sorted(top_products.items()):
        got = read.get(stream, {}).get("Pressure")
        entry: dict[str, Any] = {
            "stream": stream,
            "member": "Pressure",
            "unit": "kPa",
            "value": _known(got),
            "verified": verified,
        }
        if entry["value"] is None:
            entry["why"] = lost.get(stream) or (
                "not read" if got is None else "unknown"
            )
        out[role] = entry
    return out


def export_parts(
    dest: Path,
    *,
    lookup: Callable[[str, str], Any],
    registry: Any,
    folder: Any,
    deps: LoopDeps,
    case: CaseObjects,
    record: Mapping[str, Any],
    product_stream: str,
    product_key: str | None,
    component: str,
    purity: float,
    weights: Mapping[str, float],
    weight_sources: Mapping[str, str],
    utilities: Mapping[str, Any],
    dT_min: float,
    proposals: Sequence[Proposal],
    trays: Any,
    log: Callable[[str, dict], None],
    top_products: Mapping[str, str] | None = None,
) -> dict[str, Path]:
    """The five export parts of ``STRUCTURE.md`` 4.6, read from the open case, in the
    forms of ``BASE_FOLDER.md``. ``gate_inputs.json`` is a claim: the acceptance checker
    compares it with the D0 record and the user sheet before it uses it. Its
    ``extra_reads`` are the D0 record's read terms (:func:`d0_read_terms`; amendment
    25, 25.1, item 9): the gate tests their sentinels at every point."""
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    recycles = recycles_of(record)
    column_unit = case.plan.unit(case.column)
    energy = [u.energy for u in case.units if u.energy]
    gate_inputs = gate_claim(
        case,
        record,
        product_stream=product_stream,
        component=component,
        purity=purity,
        weights=weights,
    )
    lookup_json = lookup_for(
        case.plan,
        energy_streams=energy,
        column_energy_streams=list(COLUMN_ENERGY_NAMES),
    )
    lookup_json["names"]["recycle"] = [r["name"] for r in recycles]
    defaults = load_defaults()
    physical = physical_for(
        case.plan,
        feed_materials=feed_material_ids(list(case.feeds.values())),
        caps=(column_cap(defaults), column_cap(defaults, final=True)),
        sources={
            "molecular_weights": "; ".join(
                f"{k}: {v}" for k, v in weight_sources.items()
            )
        },
    )
    physical["beds"] = beds_from_steps(dest.parent, record)
    driver_path = d0_driver_record(folder, record)
    driver = (
        json.loads(driver_path.read_text(encoding="utf-8"))
        if driver_path is not None
        else {}
    )
    rules = {
        str(d.get("unit")): d
        for d in driver.get("defaults") or []
        if isinstance(d, Mapping) and d.get("unit") is not None
    }
    # the outlets of the units whose utility D0 took provisionally (request 13 (a))
    outlets = {
        s
        for u in case.units
        if u.energy and (rules.get(u.label) or {}).get("provisional")
        for s in u.products
    }
    reads = read_streams(lookup, sorted({*column_unit.products, *case.feeds, *outlets}))
    # the pressure record (30.7, item 5 (d)): the top stage's and the top products'
    # pressures as HYSYS gives them after the loop, each under its own name
    pressures = column_pressures(
        lookup,
        registry,
        tray_section=f"{case.column}/Main Tower",
        top_products=top_products or {},
        reads=reads,
    )
    units: dict[str, dict[str, Any]] = {}
    for unit in case.units:
        entry: dict[str, Any] = {"type": unit.hysys_type}
        given = (driver.get("energy_streams") or {}).get(unit.label)
        if unit.energy and given:
            entry["energy_stream"] = energy_stream_entry(
                unit.energy,
                given,
                rules.get(unit.label),
                [reads.get(s, {}).get("Temperature") for s in unit.products],
                utilities=utilities,
                dT_min=dT_min,
            )
        if unit.name == case.column:
            temps = [
                reads[s]["Temperature"]
                for s in unit.products
                if reads.get(s, {}).get("Temperature") is not None
            ]
            reboiler, why_r = d0_driver.utility_for(
                "heating", max(temps, default=None), utilities, dT_min
            )
            condenser, why_c = d0_driver.utility_for(
                "cooling", min(temps, default=None), utilities, dT_min
            )
            entry["energy_streams"] = {
                "condenser": {
                    "hysys_name": COLUMN_ENERGY_NAMES[0],
                    "utility": condenser,
                    "rule": why_c,
                },
                "reboiler": {
                    "hysys_name": COLUMN_ENERGY_NAMES[1],
                    "utility": reboiler,
                    "rule": why_r,
                },
            }
            entry["stages"] = {"value": trays}
        units[unit.label] = entry
    streams: dict[str, dict[str, Any]] = {}
    for stream, label in case.feeds.items():
        flow = reads.get(stream, {}).get("MolarFlow")
        try:
            x = [float(v) for v in lookup("stream", stream).ComponentMolarFractionValue]
        except Exception:  # noqa: BLE001 - an unreadable composition is left empty
            x = []
        streams[label] = {
            "hysys_name": stream,
            "molar_flow": {"value": flow, "unit": "kgmole/h"},
            "composition": dict(zip(case.component_order, x)),
        }
    streams[product_key or product_stream] = {"hysys_name": product_stream}
    base_reads, left = base_reads_for(
        lookup, proposals, registry, tray_section=f"{case.column}/Main Tower"
    )
    files = {
        "gate_inputs": (dest / "gate_inputs.json", gate_inputs.model_dump(mode="json")),
        "lookup": (dest / "lookup.json", lookup_json),
        "physical": (dest / "physical.json", physical),
        "spec_manifest": (
            dest / "spec_manifest.json",
            manifest_for(units=units, streams=streams),
        ),
        "base_reads": (dest / "base_reads.json", base_reads),
    }
    for path, data in files.values():
        _dump(path, data)
    log(
        "export_parts",
        {
            "folder": str(dest),
            "base_reads": len(base_reads),
            "extra_reads": len(gate_inputs.extra_reads),
            "left_out": left,
            "beds_without_volume": [
                b["hysys_name"] for b in physical["beds"] if "volume_m3" not in b
            ],
            "pressures": pressures,
        },
    )
    return {k: v[0] for k, v in files.items()}
