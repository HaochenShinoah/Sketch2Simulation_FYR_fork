"""Stage ``basis``: the basis agent completes the simulation basis of one flowsheet.

``STRUCTURE.md`` 4.1 to 4.3 and 5 (amendment 10; brief B-S2, task 1). From the fork
record and the user sheet the agent chooses the property package, a member of D0's
closed list for every unit that needs one, the tears, the column's stage count with its
basis and its feed stage, and species to add. Code copies every choice that the sheet
already makes (origin ``answer``, or ``user_added`` for an entry under
``answers_to_questions``) and does not ask for it, builds the completion block, checks
it as ``STRUCTURE.md`` 4.3 lists, and writes ``basis/<run_id>/basis_block.json``.

There is no fallback in code. After the harness's last refused try the stage writes
``basis/<run_id>/questions.json`` with the harness's fallback reason, and the call record
carries ``source`` ``fallback``: a named stop. Seven named stops come before any call: a
drawn return of a column that the chain's fold function reports and does not fold (by
that function's own name, as stage d0 stops; amendment 20, 20.2.2, point 11); a unit of a
type that the chain cannot build (``unit_type``: neither a type of the build stage's
templates nor a ``from`` type of D0's closed list; ``STRUCTURE.md`` section 1); a fork
record with no column, or with more than one (``column_count``); a column that has
other than one feed in the folded build (``two_column_feeds``: stage d0's own test,
through the seam, with its name and question; amendment 28, 28.3, item 4); a reactor that the
closed list turns into beds and whose outlet comes back into it through units with one
inlet and one outlet only, as an interstage cooler does (``reactor_form``; amendment 22,
22.9, item 2: no member of the closed list builds a loop through the reactor); a cycle on
which no stream can take a Recycle (``cycle_without_tear``; the advising session's message
of about 08:00 on Fri 4 Dec, point 3: its message says why each stream of the cycle cannot
be a tear); and a
stage count that the user gives whose tray section, after the conversion, holds fewer than
:data:`MIN_TRAYS` trays (``stage_range``; the outside review's R28, with amendment 199,
199.1, item 2): its question is the column's stage count, and the user's answer to it under
``answers_to_questions`` replaces such a count of the sheet's own. Any other count that the
user gives is taken as given, inside the range of stage counts or outside it: the range
binds the agent's own count only. The
stop ``reactor_form`` also comes after the call, when the cold shots that the agent reads
at a reactor (``cold_shots``, which only the model can tell from feeds) fit no member of
the closed list: two or more, or one beside more than one other inlet or with more than
one product (:class:`ReactorForms`). The stage reads the fork record through the fold: the
cycles, the units, the streams and the tears are those of the folded record, so a folded
loop asks no tear.

What the agent sees (``RULES.md`` rule 16; ``STRUCTURE.md`` 4.1, item 4): the units'
ids, labels and HYSYS types; the streams' ids, labels and ends; the cycles of the graph,
each with the streams that code ranks first as its tear (:func:`rank_tears`), or with its
streams that can take a Recycle when the walk behind the ranking stopped at its cap; the
sheet with every ``provenance`` field and every book citation removed; the closed list; the
package list; the allowed range of the agent's own stage count (where the sheet gives a count
outside it, the count taken as given in its place); ``instructions/basis.md``.
No image, no web, no value that the fork's build wrote. The build script
``fork/outputs/hysys_combined_latest.py`` is read by code only, through the seam: for
the units' HYSYS types, for the side of each stream at a unit with two sides (the roles of
its ``connect`` calls), and for the condenser type that converts a theoretical stage
count into the tray section's count.

The code of other streams stands behind one seam (:class:`Seam`, :func:`load_seam`):
B-S1's ``d0_driver`` (``PACKAGE_ALIASES``, ``resolve_package``, ``read_fork_build``,
``condenser_type``, ``hysys_stages``) with the rows ``COLUMN-STAGES-MIN`` and
``COLUMN-STAGES-MAX`` of ``spec_loop/defaults.csv`` and the types of
``spec_loop/templates.py``'s ``TEMPLATES``, B-S1's one fold function (or, until it is in
the checkout, ``d0_driver.reflux_returns``, which folds nothing), and C-CB's
``case_basis.default_stages``. On ``sprint/int-gen-1`` :func:`load_seam` imports them;
the stand-in tests pass made-up functions. Nothing of that code is copied here.

Two choices of this module are proposals that ``STRUCTURE.md`` does not fix yet, each in
one named place, and one is decided: the Recycles' names are made by code
(:data:`RECYCLE_NAME`); a stage count copied from the sheet is taken in the basis that its
entry states, else as the tray section's count (:data:`SHEET_BASIS`; decided, amendment 23);
D0's own refusals of a tear (a unit that a substitution replaces, a port that takes no
Recycle) are checked here too (:func:`tear_problems`). So is the rule that a tear is a
recycle stream: on each cycle the tear ranks first by lying on no path from a fresh feed
to a product that passes no unit twice, then by the fewest units cut off from the fresh
feed, then by the fewest links of a fresh feed lost, where a tee that the tear alone feeds
counts in neither (:func:`rank_tears`, :func:`feed_check`; amendment 75, 75.2, and the
advising session's ranking of Fri 4 Dec, about 06:46, with its message of about 08:00).
Each side of an exchanger or a fired heater is a node of its own, by the roles of the build
script's ``connect`` calls, which code reads through the seam (:func:`sides_of`); where the
build gives no side for a stream of such a unit, the unit stays one node, a path or a fresh
feed's reach through it may cross from one side to the other, and code records the unit and
says so in its lines.
When the walk behind the first key stops at its cap, the cycles are not ranked and no tear
is refused; code records it.

Handbook cards (``briefs/HANDBOOK_RAG_2026-12-04.md``, step 1; amendment 119), only when the
switch ``--cards basis`` is on: right before the call, code asks the harness's retrieval
(:func:`card_queries`) for the parts that are asked, and for no other: (any, None,
``property_package``), (column, its HYSYS type, ``stage_count``), (column, its HYSYS type,
``feed_stage``). The card block comes into the user prompt after the units and streams, and
``instructions/basis_cards.md`` after ``instructions/basis.md``. The answer's ``package.cards``
(an enum of the package cards shown) and one ``column.cards`` (of the cards shown for the
stage count and the feed stage together) are arrays, left out of the schema when no card is
shown for them. No answer is refused because of cards; the choices that the agent makes
keep the ids that it names (``cards``), and their origin stays ``llm``. The block's
``inputs``, and those of a ``questions.json`` written after the call, get the card file's
SHA-256 and the embedding model, and the call record the switch and the retrieval's record.
A failed retrieval, or an exception of what follows it (the ids, the block, the schema; the
call site's own try, the page, section 3, item 11, as amended at 123), gives a call with no
card block and no field ``cards`` whose record names the error's class. With the switch off,
the prompts, the schema and every file are as they were.

Exit codes (the numbers of ``spec_loop/__main__.py``, ``EXIT``): 0 the block is written;
2 a refused input; 6 a named stop (``questions.json``); 8 an error of this code or of the
seam.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import traceback
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from sketch2sim.optim import completion
from sketch2sim.optim.completion import CLOSED_LIST, CompletionError, IRGraph
from sketch2sim.optim.completion_exec import (
    COLLECTION_PORTS,
    ENERGY_PORT_TYPES,
    FEED_COLLECTION_TYPES,
)
from sketch2sim.optim.completion_run import load_json, read_block, topology_energy
from sketch2sim.optim.design_basis import Reaction
from sketch2sim.optim.run_folder import new_run_id, write_json_atomic

from ._harness import (
    WIRED_CARD_AGENTS,
    AgentContext,
    AgentOutcome,
    card_ids,
    card_inputs,
    card_switch,
    cards_field,
    cards_on,
    failed_retrieval,
    named_cards,
    retrieve_cards,
    run_agent,
    wall_clock,
    with_card_lines,
    with_card_lines_where_read,
)

AGENT = "basis"
BLOCK_FORMAT = "s2s-basis-block-1"
QUESTIONS_FORMAT = "b-s2-basis-questions-1"
STAGE_DIR = "basis"
BLOCK_FILE = "basis_block.json"
QUESTIONS_FILE = "questions.json"
SCHEMA_NAME = "basis_answer"
INSTRUCTIONS = Path(__file__).with_name("instructions") / "basis.md"
CARD_INSTRUCTIONS = Path(__file__).with_name("instructions") / "basis_cards.md"
"""The card lines of the basis agent's instruction, added after :data:`INSTRUCTIONS` only when
its cards are on (``briefs/HANDBOOK_RAG_2026-12-04.md``, section 4, item 3)."""

EXIT = {"ok": 0, "refused": 2, "named_stop": 6, "error": 8}
"""The stage's exit codes, with the numbers of ``spec_loop/__main__.py`` (``EXIT``)."""

STOP_COLUMN_COUNT = "column_count"
STOP_UNIT_TYPE = "unit_type"
STOP_AGENT = "agent_fallback"
STOP_STAGE_RANGE = "stage_range"
STOP_REACTOR_FORM = "reactor_form"
STOP_NO_TEAR = "cycle_without_tear"
"""A cycle on which no stream can take a Recycle (``tear_problems`` refuses each of them):
the stage stops by this name before the call, since no answer could cut that cycle."""

BASIS_BUDGET_S = 1500.0
"""The wall budget of the basis call (``run_agent``'s ``budget_s``). The chain command gives
stage ``basis`` a cap of its own (C-R's, 30 minutes, with no grace), and three tries of the
pin's 600 s could fill it; with this budget no try starts that could not end inside 25
minutes, so the named stop and its ``questions.json`` are written before such a cap. With the
cards on, the time of the retrieval (its embedding call) comes out of this budget: the tool's
deadline is 60 s per started 256 texts, at most 720 s for a file of 3000 cards, so at least
780 s remain and one try of the pin's 600 s still fits. No floor is set under it: a floor
could let a try start that passes the stage's cap (the readers' b_step1-5)."""

UNIT_VIEW = Path("fork/logs/step7_unit_view.json")
TOPOLOGY = Path("fork/logs/step9_topology.json")
FORK_INPUT = Path("fork/fork_input.json")
BUILD_SCRIPT = Path("fork/outputs/hysys_combined_latest.py")
"""The fork record's files that the stage reads, below the run folder (``STRUCTURE.md``
4.2). ``fork_input.json`` may be absent: its hash is then null, and the run is a bench
run only."""

ANSWERS_FORMAT = "s2s-answers-1"
REACTIONS_FORMAT = "s2s-reactions-1"
NOT_GIVEN = "not given"

STAGE_BASES = ("theoretical", "trays")
SHEET_BASIS = "trays"
"""The basis of a stage count or feed stage that the sheet gives when its entry states none:
the tray section's count (as stage ``d0`` takes an answered count), so it is not converted.
An entry may state its own, ``"stage_basis": "trays"`` or ``"theoretical"`` (hint 14.7.2;
Haochen's word of 3 Dec, about 00:01, point 10; amendment 23, ``ANSWERS_FORMAT.md``). A
sheet that gives one of the two counts fixes the basis of the other to its own as well."""
COUNTED = {"trays": "the tray section's count", "theoretical": "theoretical stages"}
"""How the user prompt names a count that the sheet gives, by its basis."""

MIN_TRAYS = 2
"""The fewest trays that the tray section of a stage count that the user gives may hold after
the conversion (amendment 199, 199.1, item 2): the least that A1's rule for a held structural
entry carries (``lower < base < upper``, with ``lower`` from 1). A count that the user gives
(the sheet's own entry, or an entry under ``answers_to_questions`` with the question's id) is
refused only below it, by the named stop ``stage_range`` with its question; the agent's own
count keeps the range of ``defaults.csv`` (:attr:`Seam.stage_range`)."""

RECYCLE_NAME = "RCY-{n}"
"""Proposed: code names each tear's Recycle, the first free ``RCY-<n>`` (compared
without case with every name of the fork record); the agent chooses only the stream."""

STREAM_ROLES = ("feed", "cold_shot", "product")
"""The roles of the streams that a member of several objects names (``completion``'s
two-bed member reads them as ``streams``)."""

PLUG_FLOW_TYPE = "pfreactorop"
"""The HYSYS type of a plug-flow bed: a member's objects of this type are its beds."""

SUBSTITUTED_FROM = frozenset(m.from_type for m in CLOSED_LIST.values() if m.build)
"""The unit types that need a member of the closed list."""

BED_FROM_TYPES = frozenset(
    m.from_type for m in CLOSED_LIST.values() if m.build and PLUG_FLOW_TYPE in m.to_types
)
"""The unit types that the closed list turns into adiabatic beds (amendment 22, 22.9, item 2)."""

QUESTION_PACKAGE = "basis.package"
QUESTION_STAGES = "basis.column.{unit}.stages"
QUESTION_FEED_STAGE = "basis.column.{unit}.feed_stage"
QUESTION_SUBSTITUTION = "basis.substitution.{unit}"
QUESTION_TEARS = "basis.tears"
QUESTION_CYCLE_TEAR = "basis.tears.cycle_{n}"
QUESTION_COLUMN_COUNT = "basis.column_count"
QUESTION_UNIT_TYPE = "basis.unit_type"
QUESTION_REACTOR_FORM = "basis.reactor_form.{unit}"
"""The ids of the stage's questions. An entry of ``answers_to_questions`` with one of the
first three ids is copied with origin ``user_added`` (``USER_SHEET.md``, section 6); the
others have no place in ``s2s-answers-1`` yet (section 6, point 7 (b))."""

STAGE_HINT_INPUTS = ("alpha", "x_distillate", "x_bottoms", "x_feed")
"""The inputs of ``case_basis.default_stages``. The rule is offered as a hint only when
all are known before a solve; ``s2s-answers-1`` holds no relative volatility, so a sheet
of that format never completes them, and the prompt says so."""

DROPPED_KEYS = frozenset({"provenance", "citation", "note"})
"""Keys removed at any depth: the sources, and free text (``USER_SHEET.md``, class F11)."""
META_KEYS = frozenset({"case", "version", "status", "source_sheet_sha256"})
"""Top-level keys of a sheet file that say which file it is, not what the case is: the
case's label never enters a prompt."""
CITATION_TEXT = "[citation removed]"
_CITATION = re.compile(
    r"(?i:\blit:|\bpdf\s+p(?:age)?s?\.?\s*\d|\bpp?\.\s*\d|\bpages?\s+\d|\bet\s+al\b|\bisbn\b"
    r"|\b\d+(?:st|nd|rd|th)\s+ed(?:ition|\.)|\bch(?:apter|ap\.|\.)\s*\d|\btable\s+\d"
    r"|\bfig(?:ure|s?\.)\s*\d|\(\s*(?:1[89]|20)\d\d[a-z]?\s*\))"
    r"|\b[A-Z][a-z]+(?:\s+(?:et\s+al\.?|and|&)(?:\s+[A-Z][a-z]+)?)?,?\s+(?:1[89]|20)\d\d[a-z]?\b"
)
"""What marks a text as a book citation: a ``lit:`` provenance, a page, an author list, an
edition, a chapter, a table, a figure, a year in brackets, or a name followed by a year."""


class BasisInputError(ValueError):
    """An input of the stage is missing or malformed: exit 2."""


class SheetStop(Exception):
    """A value of the sheet that the stage cannot take but the user can change: a named
    stop with its questions (exit 6), not a refused input. Today only a stage count that
    the user gives whose tray section holds fewer than :data:`MIN_TRAYS` trays
    (``stage_range``; the outside review's R28, with amendment 199, 199.1, item 2)."""

    def __init__(self, name: str, message: str, questions: Sequence[Mapping[str, Any]]):
        super().__init__(message)
        self.name = name
        self.message = message
        self.questions = [dict(q) for q in questions]


class SeamMissing(RuntimeError):
    """The code behind the seam is not in this checkout: exit 8."""


# -- the seam ----------------------------------------------------------------------------


@dataclass(frozen=True)
class FoldStop:
    """A return that the fold function reports and does not fold: stage basis stops by its
    name before the paid call (amendment 20, 20.2.2, point 11), as stage d0 does."""

    name: str
    message: str
    questions: tuple[Mapping[str, Any], ...] = ()


@dataclass(frozen=True)
class D0Stop:
    """A named stop of stage d0 that stage basis meets before its paid call, by D0's own test,
    with D0's name and question (``two_column_feeds``; amendment 28, 28.3, item 4)."""

    name: str
    message: str
    questions: tuple[Mapping[str, Any], ...] = ()


@dataclass(frozen=True)
class Folded:
    """What the fold of the fork record gives stage basis: the folded step 7, step 9 and
    build (the input unchanged when nothing is folded), the returned streams that it
    removed, and the returns that it reports and does not fold."""

    unit_view: Mapping[str, Any]
    topology: Mapping[str, Any]
    build: Any
    folded: tuple[str, ...] = ()
    stops: tuple[FoldStop, ...] = ()
    rule: Mapping[str, Any] | None = None  # the fold's rule (B-S1's ``RULE``), when it names one


DETECTION_RULE = {"id": "detection_only", "version": None}
"""The rule of the fallback before B-S1's fold is in the checkout: today's detection, which
folds nothing and stops on each return it finds."""


@dataclass(frozen=True)
class Seam:
    """The code of other streams that stage ``basis`` calls, in one place.

    ``package_list``: the HYSYS names that ``resolve_package`` gives; ``resolve_package``
    raises for a name it does not know; ``read_fork_build(path)`` parses the build
    script and returns an object whose ``units`` map each unit id to an object with
    ``type``; ``condenser_type(build, column id, answers)`` returns ``"total"`` or
    ``"partial"``; ``hysys_stages(stages, feed stage, partial)`` converts a theoretical
    count into the tray section's (trays, feed tray); ``stage_range`` is (lowest,
    highest) number of stages that the agent may choose (a count that the user gives is
    not held to it: :data:`MIN_TRAYS`); ``unit_types`` are the HYSYS types that the build stage has
    value slots for (B-S1's ``templates.TEMPLATES``; ``STRUCTURE.md`` section 1, a closed
    list); ``default_stages(**inputs)`` is the DEFAULT stage rule; ``fold(unit view,
    topology, build, answers)`` is the chain's one fold of a drawn reflux return
    (amendment 20, 20.2.2, point 5; B-S1's ``reflux_fold.fold_returns``), giving
    :class:`Folded` (None: nothing is folded); ``column_feeds(build)`` is D0's own test of
    the columns' feeds (B-S1's ``d0_driver`` function :data:`COLUMN_FEEDS_FUNCTION`;
    amendment 28, 28.3, item 4), called on the folded build, giving the :class:`D0Stop`
    that it raises or None (None in place of the function: no such test before the call)."""

    package_list: tuple[str, ...]
    resolve_package: Callable[[str], str]
    read_fork_build: Callable[[Path], Any]
    condenser_type: Callable[[Any, str, Mapping[str, Any]], str]
    hysys_stages: Callable[[int, int, bool], tuple[int, int]]
    stage_range: tuple[int, int]
    unit_types: frozenset[str]
    default_stages: Callable[..., Any] | None = None
    fold: Callable[[Mapping[str, Any], Mapping[str, Any], Any, Mapping[str, Any] | None], Folded] | None = None
    column_feeds: Callable[[Any], D0Stop | None] | None = None
    origin: str = "stand-in"


STAGE_ROWS = ("COLUMN-STAGES-MIN", "COLUMN-STAGES-MAX")


def load_seam() -> Seam:
    """The seam from B-S1's ``spec_loop`` and C-CB's ``case_basis`` (on
    ``sprint/int-gen-1``). :class:`SeamMissing` when that code or the two rows of
    ``defaults.csv`` are not there."""
    try:
        from sketch2sim.optim import case_basis
        from sketch2sim.optim.spec_loop import d0_driver, templates
        from sketch2sim.optim.spec_loop.answers import AnswerSheet
    except ImportError as error:
        raise SeamMissing(
            "stage basis needs B-S1's spec_loop (d0_driver, templates, answers) and C-CB's "
            f"case_basis, which this checkout does not hold ({error}); they meet on "
            "sprint/int-gen-1"
        ) from error
    rows = templates.load_defaults()
    missing = [r for r in STAGE_ROWS if r not in rows or rows[r].value is None]
    if missing:
        raise SeamMissing(f"spec_loop/defaults.csv has no value in the rows {missing}")
    low, high = (int(rows[r].value) for r in STAGE_ROWS)

    def condenser_type(build: Any, column: str, answers: Mapping[str, Any]) -> str:
        sheet = AnswerSheet(path=Path("answers.json"), sha256="", data=answers)
        return str(d0_driver.condenser_type(build, column, sheet))

    return Seam(
        package_list=tuple(dict.fromkeys(d0_driver.PACKAGE_ALIASES.values())),
        resolve_package=d0_driver.resolve_package,
        read_fork_build=d0_driver.read_fork_build,
        condenser_type=condenser_type,
        hysys_stages=d0_driver.hysys_stages,
        stage_range=(low, high),
        unit_types=frozenset(t for t in templates.TEMPLATES if t != "feed"),
        default_stages=case_basis.default_stages,
        fold=fold_from_spec_loop(
            d0_driver, lambda answers: AnswerSheet(path=Path("answers.json"), sha256="", data=answers)
        ),
        column_feeds=column_feeds_from_d0(d0_driver),
        origin="spec_loop.d0_driver, spec_loop/defaults.csv, case_basis",
    )


FOLD_MODULE = "sketch2sim.optim.spec_loop.reflux_fold"
FOLD_FUNCTION = "fold_returns"
"""The one fold function of the chain (amendment 20, 20.2.2, point 5), as B-S1 names it in
its note (section H5): ``fold_returns(unit_view, topology, build, *, sheet=None)``."""
STOP_DRAWN_RETURN = "drawn_reflux_return"
"""Stage d0's name for a drawn reflux return that is not folded (B-S1's ``d0_driver``)."""


def fold_from_spec_loop(
    d0_driver: Any, answer_sheet: Callable[[Mapping[str, Any]], Any] | None = None
) -> Callable[[Mapping[str, Any], Mapping[str, Any], Any, Mapping[str, Any] | None], Folded] | None:
    """The fold for the seam: B-S1's one fold function when its module is in the checkout,
    given the user sheet as ``answer_sheet`` makes it (so that an answer added by the user
    stops the stage as it stops stage d0); until then today's detection
    (``d0_driver.reflux_returns``), which folds nothing and reports each return that it
    finds, so that the stage stops by stage d0's name before its paid call; None when
    neither exists."""
    import importlib

    try:
        module = importlib.import_module(FOLD_MODULE)
    except ImportError:
        module = None
    function = getattr(module, FOLD_FUNCTION, None) if module is not None else None
    if function is not None:

        def fold(unit_view, topology, build, answers=None):
            sheet = answer_sheet(answers) if answer_sheet is not None and answers is not None else None
            return folded_from(function(unit_view, topology, build, sheet=sheet), rule=getattr(module, "RULE", None))

        return fold
    detect = getattr(d0_driver, "reflux_returns", None)
    if detect is None:
        return None
    return lambda unit_view, topology, build, answers=None: detection_only(detect(build), unit_view, topology, build)


def _field(value: Any, key: str, default: Any = None) -> Any:
    if isinstance(value, Mapping):
        return value.get(key, default)
    return getattr(value, key, default)


def folded_from(result: Any, rule: Mapping[str, Any] | None = None) -> Folded:
    """B-S1's ``FoldResult`` as the stage reads it: ``unit_view``, ``topology`` and ``build``
    (the three folded), ``folds`` (each with its ``returned`` stream) and ``not_folded``
    (each with its stop's ``code``, its ``reason``, ``column``, ``returned`` and one
    ``question``, an entry of ``questions.json``)."""
    stops = tuple(
        FoldStop(
            name=str(_field(entry, "code")),
            message=(
                f"{_field(entry, 'code')} ({_field(entry, 'reason')}): stream"
                f" {_field(entry, 'returned')} into column {_field(entry, 'column')}; the fold"
                " reports it and does not fold it, so stage d0 would stop by the same name"
            ),
            questions=(dict(_field(entry, "question")),) if _field(entry, "question") else (),
        )
        for entry in _field(result, "not_folded") or ()
    )
    folded = tuple(str(_field(fold, "returned")) for fold in _field(result, "folds") or ())
    return Folded(
        unit_view=_field(result, "unit_view"),
        topology=_field(result, "topology"),
        build=_field(result, "build"),
        folded=folded,
        stops=stops,
        rule=dict(rule) if isinstance(rule, Mapping) else None,
    )


def detection_only(found: Sequence[Any], unit_view: Mapping[str, Any], topology: Mapping[str, Any], build: Any) -> Folded:
    """Before the fold is in the checkout: every return found is a stop by stage d0's name,
    with one question each; the record is given back unchanged (nothing is folded)."""
    stops = []
    for item in found:
        column, returned = str(_field(item, "column")), str(_field(item, "returned"))
        stops.append(
            FoldStop(
                name=STOP_DRAWN_RETURN,
                message=(
                    f"the fork record holds a drawn reflux return: stream {returned} into column"
                    f" {column}, made by tee {_field(item, 'tee')}; no fold of it is in this"
                    " checkout, so stage d0 would stop by the same name"
                ),
                questions=(
                    {
                        "id": f"basis.{STOP_DRAWN_RETURN}.{column}.{returned}",
                        "about": [column, returned],
                        "quantity": None,
                        "asked": "a build of the chain that folds the drawn return into its column",
                        "candidates": None,
                    },
                ),
            )
        )
    return Folded(unit_view=unit_view, topology=topology, build=build, stops=tuple(stops), rule=DETECTION_RULE)


COLUMN_FEEDS_FUNCTION = "check_column_feeds"
"""B-S1's function in ``d0_driver`` that holds D0's own test of the columns' feeds: on a fork
build it raises the named stop ``two_column_feeds`` (``TwoColumnFeeds``) with D0's question,
as ``d0_arguments`` does, and returns when every column has one feed (amendment 28, 28.3,
item 4; the request line to B-S1 in B-S2's note)."""


def column_feeds_from_d0(d0_driver: Any) -> Callable[[Any], D0Stop | None] | None:
    """The seam's ``column_feeds``: D0's own test of the columns' feeds, called on a build,
    giving the named stop that it raises (its ``code``, its text and its questions), or None
    when the build passes. Any other error of D0's code goes up. None when ``d0_driver`` holds
    no such function (a build before B-S1's change): stage basis then makes no such test
    before its call, and stage d0 makes it after, as before amendment 28."""
    check = getattr(d0_driver, COLUMN_FEEDS_FUNCTION, None)
    named = getattr(d0_driver, "D0DriverStop", None)
    if check is None or named is None:
        return None

    def column_feeds(build: Any) -> D0Stop | None:
        try:
            check(build)
        except named as stop:
            return D0Stop(
                name=str(stop.code),
                message=str(stop),
                questions=tuple(dict(q) for q in getattr(stop, "questions", ())),
            )
        return None

    return column_feeds


# -- the user sheet ----------------------------------------------------------------------


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _short(error: BaseException, limit: int = 300) -> str:
    text = str(error).strip() or type(error).__name__
    return text if len(text) <= limit else text[: limit - 3] + "..."


def _norm(label: str) -> str:
    return re.sub(r"[^0-9a-z]+", "", str(label).casefold())


def sheet_for_prompt(value: Any) -> tuple[Any, list[str]]:
    """A copy of a sheet file for a prompt (``STRUCTURE.md`` 4.1, item 4): every key in
    :data:`DROPPED_KEYS` removed at any depth, every key of :data:`META_KEYS` at the top
    and the ``label`` of every place of kind ``case`` (the case's label), and every text
    that cites a book replaced by :data:`CITATION_TEXT`. Returns the copy and the JSON
    paths removed or replaced."""
    removed: list[str] = []

    def walk(item: Any, path: str) -> Any:
        if isinstance(item, Mapping):
            out = {}
            case_place = item.get("kind") == "case"  # its label is the case's label
            for key, sub in item.items():
                if (
                    str(key) in DROPPED_KEYS
                    or (path == "$" and str(key) in META_KEYS)
                    or (case_place and key == "label")
                ):
                    removed.append(f"{path}.{key}")
                    continue
                out[key] = walk(sub, f"{path}.{key}")
            return out
        if isinstance(item, list):
            return [walk(sub, f"{path}[{i}]") for i, sub in enumerate(item)]
        if isinstance(item, str) and _CITATION.search(item):
            removed.append(path)
            return CITATION_TEXT
        return item

    return walk(value, "$"), removed


@dataclass(frozen=True)
class Sheet:
    """The user sheet as the stage reads it, with each file's SHA-256."""

    answers: Mapping[str, Any]
    reactions: Mapping[str, Any] | None
    answers_sha256: str
    reactions_sha256: str | None


def _load_sheet_file(path: Path, what: str) -> Any:
    path = Path(path)
    if not path.is_file():
        raise BasisInputError(f"{what}: no file {path}")
    try:
        return load_json(path)
    except CompletionError as error:
        raise BasisInputError(f"{what}: {_short(error)}") from error


def load_sheet(answers_path: Path, reactions_path: Path | None = None) -> Sheet:
    """Read ``answers.json`` and, when given, ``reactions.json``; check the parts that the
    stage reads (the format check of the whole sheet is stage ``checks``'s)."""
    answers = _load_sheet_file(answers_path, "answers.json")
    if not isinstance(answers, Mapping) or answers.get("format") != ANSWERS_FORMAT:
        raise BasisInputError(f"answers.json: not an answer sheet of format {ANSWERS_FORMAT!r}")
    components = answers.get("components")
    if not isinstance(components, list) or not components:
        raise BasisInputError("answers.json: 'components' must be a non-empty list")
    for i, entry in enumerate(components):
        if not isinstance(entry, Mapping) or not _text_value(entry):
            raise BasisInputError(f"answers.json: components[{i}] has no name as its value")
    for key in ("columns", "values", "answers_to_questions"):
        if not isinstance(answers.get(key, []), list):
            raise BasisInputError(f"answers.json: {key!r} must be a list")
    reactions = None
    reactions_sha = None
    if reactions_path is not None:
        reactions = _load_sheet_file(reactions_path, "reactions.json")
        if not isinstance(reactions, Mapping) or reactions.get("format") != REACTIONS_FORMAT:
            raise BasisInputError(
                f"reactions.json: not a reactions file of format {REACTIONS_FORMAT!r}"
            )
        listed = reactions.get("reactions")
        if not isinstance(listed, list) or not listed:
            raise BasisInputError("reactions.json: 'reactions' must be a non-empty list")
        for i, item in enumerate(listed):
            try:
                Reaction.model_validate(item)
            except ValueError as error:
                raise BasisInputError(f"reactions.json: reactions[{i}]: {_short(error)}") from error
        reactions_sha = _sha256_file(reactions_path)
    return Sheet(answers, reactions, _sha256_file(answers_path), reactions_sha)


def _text_value(entry: Any) -> str | None:
    if isinstance(entry, Mapping) and isinstance(entry.get("value"), str):
        text = entry["value"].strip()
        return text or None
    return None


def _count_value(entry: Any) -> int | None:
    if isinstance(entry, Mapping):
        value = entry.get("value")
        if isinstance(value, int) and not isinstance(value, bool):
            return value
    return None


def _unique_names(names: Sequence[str]) -> list[str]:
    seen: set[str] = set()
    out = []
    for name in names:
        key = completion.component_key(name)
        if key and key not in seen:
            seen.add(key)
            out.append(name)
    return out


def sheet_species(sheet: Sheet) -> list[str]:
    """Every species that the sheet names, first spelling kept: the components, the
    product's component, the components of a feed composition, and every species of the
    reactions (stoichiometry, base component, orders)."""
    names = [_text_value(e) or "" for e in sheet.answers.get("components") or []]
    product = sheet.answers.get("product")
    if isinstance(product, Mapping) and isinstance(product.get("component"), str):
        names.append(product["component"])
    for entry in sheet.answers.get("values") or []:
        if (
            isinstance(entry, Mapping)
            and entry.get("quantity") == "composition"
            and isinstance(entry.get("value"), Mapping)
        ):
            names.extend(str(k) for k in entry["value"])
    for reaction in (sheet.reactions or {}).get("reactions") or []:
        names.extend(str(k) for k in reaction.get("stoichiometry") or {})
        if isinstance(reaction.get("base_component"), str):
            names.append(reaction["base_component"])
        kinetics = reaction.get("kinetics")
        if isinstance(kinetics, Mapping) and isinstance(kinetics.get("orders"), Mapping):
            names.extend(str(k) for k in kinetics["orders"])
    return _unique_names([n.strip() for n in names if n and n.strip()])


# -- the fork record ---------------------------------------------------------------------


@dataclass(frozen=True)
class ForkRecord:
    """The fork record as the stage reads it.

    ``graph``: the IR graph of step 7 (unit ids to labels, streams with their ends);
    ``types``: each unit's HYSYS type, from the build script (code only); ``built_names``:
    each unit's name as the fork's build read it back (step 9); ``cycles``: the
    elementary cycles (stream ids); ``build``: the seam's parse of the build script,
    passed back to the seam only; ``hashes``: the SHA-256 of each file read."""

    graph: IRGraph
    types: Mapping[str, str]
    built_names: Mapping[str, str]
    cycles: tuple[tuple[str, ...], ...]
    build: Any
    hashes: Mapping[str, str | None]
    folded: tuple[str, ...] = ()  # the returned streams that the fold removed
    fold_stops: tuple[FoldStop, ...] = ()  # the returns that the fold reports and does not fold
    fold_ran: bool = False  # the record was read through the seam's fold function
    fold_rule: Mapping[str, Any] | None = None  # that function's rule, when it names one

    def inlets(self, unit: str) -> list[str]:
        return [s.id for s in self.graph.streams.values() if s.to_unit == unit]

    def outlets(self, unit: str) -> list[str]:
        return [s.id for s in self.graph.streams.values() if s.from_unit == unit]

    @property
    def columns(self) -> list[str]:
        return [u for u in self.graph.units if self.types[u] in completion.COLUMN_TYPES]

    def taken_names(self) -> set[str]:
        """Every name of the record, without case: unit ids, labels, built names, streams."""
        names = {*self.graph.units, *self.graph.units.values(), *self.built_names.values()}
        names |= {s.id for s in self.graph.streams.values()}
        names |= {s.name for s in self.graph.streams.values()}
        return {str(n).casefold() for n in names}


def load_fork_record(run_folder: Path, seam: Seam, answers: Mapping[str, Any] | None = None) -> ForkRecord:
    """Read steps 7 and 9, hash ``fork_input.json`` when it is there, and parse the build
    script through the seam; then fold the record through the seam's one fold function
    (amendment 20, 20.2.2, point 11), and read the graph, the cycles, the types and the built
    names from the folded record. The hashes stay those of the fork's own files. A missing
    or malformed file is a refused input."""
    folder = Path(run_folder)
    paths = {"unit_view": folder / UNIT_VIEW, "topology": folder / TOPOLOGY}
    for what, path in paths.items():
        if not path.is_file():
            raise BasisInputError(f"the fork record has no {path} ({what})")
    try:
        unit_view = load_json(paths["unit_view"])
        topology = load_json(paths["topology"])
    except CompletionError as error:
        raise BasisInputError(f"the fork record: {_short(error)}") from error
    script = folder / BUILD_SCRIPT
    if not script.is_file():
        raise BasisInputError(f"the fork record has no build script {script}")
    try:
        build = seam.read_fork_build(script)
    except Exception as error:  # the seam's named stop or a parse error: the input is refused
        raise BasisInputError(f"the build script cannot be read: {_short(error)}") from error
    folded_streams: tuple[str, ...] = ()
    fold_stops: tuple[FoldStop, ...] = ()
    fold_ran, fold_rule = False, None
    if seam.fold is not None:
        try:
            folded = seam.fold(unit_view, topology, build, answers)
        except Exception as error:  # the fold cannot read this record: the input is refused
            raise BasisInputError(f"the fold of the fork record: {_short(error)}") from error
        fold_ran, fold_rule = True, getattr(folded, "rule", None)
        fold_stops = tuple(folded.stops)
        if not fold_stops:  # with a stop the record stays as read; the stage stops before any call
            unit_view, topology, build = folded.unit_view, folded.topology, folded.build
            folded_streams = tuple(folded.folded)
    try:
        graph = completion.ir_graph(unit_view)
        topology_energy(topology)
        cycles = tuple(completion.simple_cycles(graph))
    except CompletionError as error:
        raise BasisInputError(f"the fork record: {_short(error)}") from error
    built_units = getattr(build, "units", None) or {}
    missing = [u for u in graph.units if u not in built_units]
    if missing:
        raise BasisInputError(f"the build script holds no unit {missing} of the unit view")
    types = {u: str(built_units[u].type) for u in graph.units}
    built_names = {
        str(u): str(record.get("name"))
        for u, record in (topology.get("units") or {}).items()
        if isinstance(record, Mapping)
    }
    fork_input = folder / FORK_INPUT
    hashes = {
        "unit_view": _sha256_file(paths["unit_view"]),
        "topology": _sha256_file(paths["topology"]),
        "fork_input": _sha256_file(fork_input) if fork_input.is_file() else None,
        "build_script": _sha256_file(script),
    }
    return ForkRecord(
        graph,
        types,
        built_names,
        cycles,
        build,
        hashes,
        folded=folded_streams,
        fold_stops=fold_stops,
        fold_ran=fold_ran,
        fold_rule=fold_rule,
    )


def fold_entry(record: ForkRecord) -> dict[str, Any]:
    """The stage's top-level ``fold`` entry, outside ``block`` (the outside review's R42,
    ruled by the advising session on 2 Dec, about 23:58): whether the fork record was read
    through the seam's fold function, by which rule, the returned streams that it removed
    and the stops that it reported. ``result`` says it in words: ``folded``, ``stopped``,
    ``no return found``, or ``not run`` (the seam holds no fold function)."""
    if not record.fold_ran:
        result = "not run"
    elif record.fold_stops:
        result = "stopped"
    elif record.folded:
        result = "folded"
    else:
        result = "no return found"
    return {
        "ran": record.fold_ran,
        "rule": dict(record.fold_rule) if record.fold_rule is not None else None,
        "returned": list(record.folded),
        "stops": [stop.name for stop in record.fold_stops],
        "result": result,
    }


# -- what the sheet answers, and what the agent is asked ---------------------------------


def _choice(what: str, value: Any, reason: str, source: str) -> dict[str, Any]:
    return {"what": what, "value": value, "reason": reason, "source": source, "call_id": None}


def _answered_questions(answers: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    out: dict[str, Mapping[str, Any]] = {}
    for item in answers.get("answers_to_questions") or []:
        if not isinstance(item, Mapping):
            continue
        question, answer = item.get("id"), item.get("answer")
        if isinstance(question, str) and isinstance(answer, Mapping):
            if answer.get("value") is not None:
                out[question] = answer
    return out


def sheet_column(answers: Mapping[str, Any], record: ForkRecord, column: str) -> Mapping[str, Any] | None:
    """The sheet's entry of the column: the one whose label matches the column's id,
    label or built name (case, spaces and punctuation ignored); else the sheet's only
    column entry, since the fork record holds one column."""
    entries = [c for c in answers.get("columns") or [] if isinstance(c, Mapping)]
    keys = {_norm(column), _norm(record.graph.units.get(column, "")), _norm(record.built_names.get(column, ""))}
    keys.discard("")
    hits = [c for c in entries if _norm(str(c.get("label", ""))) in keys]
    if len(hits) > 1:
        raise BasisInputError(f"answers.json names the column {column!r} {len(hits)} times")
    if hits:
        return hits[0]
    return entries[0] if len(entries) == 1 else None


@dataclass(frozen=True)
class Copied:
    """The choices that the sheet already makes, copied by code (``STRUCTURE.md`` 4.1,
    item 3); None where the sheet gives nothing."""

    package: dict[str, Any] | None
    stages: dict[str, Any] | None
    feed_stage: dict[str, Any] | None
    basis: str = SHEET_BASIS  # the basis that the sheet's counts state (trays when none)


def _outside(value: Any, low: int, high: int) -> bool:
    """A whole count from 1 that lies outside ``low`` to ``high``."""
    return isinstance(value, int) and not isinstance(value, bool) and value >= 1 and not low <= value <= high


def tray_section(seam: Seam, stages: int, basis: str, partial: bool) -> int:
    """The trays of the tray section that ``stages`` on ``basis`` give behind the column's
    condenser: a theoretical count by the seam's conversion (``hysys_stages``, whose trays
    do not depend on the feed stage), a count on the trays basis as it is."""
    if basis == "theoretical":
        return int(seam.hysys_stages(stages, 1, partial)[0])
    return int(stages)


def _too_few_trays(value: Any, basis: Any, seam: Seam, partial: bool) -> bool:
    """A whole count from 1, on a basis of :data:`STAGE_BASES`, whose tray section holds
    fewer than :data:`MIN_TRAYS` trays: the one count that the user gives that the stage
    refuses (amendment 199, 199.1, item 2)."""
    return (
        isinstance(value, int)
        and not isinstance(value, bool)
        and value >= 1
        and basis in STAGE_BASES
        and tray_section(seam, value, basis, partial) < MIN_TRAYS
    )


def copy_from_sheet(sheet: Sheet, record: ForkRecord, column: str, seam: Seam, partial: bool) -> Copied:
    """The package and the column's two counts where the sheet gives them: the sheet's own
    entry (origin ``answer``), else an entry under ``answers_to_questions`` with the
    stage's question id (origin ``user_added``). A given value that cannot stand is a
    refused input: no answer of the agent could mend it. A stage count that the user gives
    is taken as given, inside the range of stage counts or outside it (amendment 199, 199.1,
    item 2); only a count whose tray section, after the conversion behind the column's
    condenser (``partial``: a partial condenser), holds fewer than :data:`MIN_TRAYS` trays is
    the named stop ``stage_range`` instead (:class:`SheetStop`; the outside review's R28):
    the user can answer its question, and an entry under ``answers_to_questions`` with that
    question's id then replaces such a count of the sheet's own (any other count of the
    sheet's own is kept, as before). A feed stage above the column's count, or above the
    range's highest count where the agent chooses the count, stays a refused input."""
    answers = sheet.answers
    asked = _answered_questions(answers)
    high = seam.stage_range[1]

    def given(entry: Any, question: str) -> tuple[Any, str, str, Mapping[str, Any]] | None:
        if isinstance(entry, Mapping) and entry.get("value") is not None:
            return (
                entry["value"],
                "answer",
                f"given by the sheet (answers.json, entry {entry.get('id', '?')})",
                entry,
            )
        if question in asked:
            entry = asked[question]
            return (
                entry["value"],
                "user_added",
                f"added by the user after a stop (answers_to_questions, {question})",
                entry,
            )
        return None

    package = None
    found = given(answers.get("property_package"), QUESTION_PACKAGE)
    if found is not None:
        value, source, reason, _ = found
        try:
            name = seam.resolve_package(str(value))
        except Exception as error:
            raise BasisInputError(
                f"answers.json: the package {value!r} is not in the package list "
                f"{list(seam.package_list)} ({_short(error)})"
            ) from error
        package = _choice("package", name, reason, source)

    entry = sheet_column(answers, record, column) or {}
    counts: dict[str, dict[str, Any] | None] = {}
    bases: dict[str, str] = {}
    for key, template in (("stages", QUESTION_STAGES), ("feed_stage", QUESTION_FEED_STAGE)):
        question = template.format(unit=column)
        found = given(entry.get(key), question)
        if found is None:
            counts[key] = None
            continue
        value, source, reason, stated = found
        if (
            key == "stages"
            and source == "answer"
            and question in asked
            and _too_few_trays(value, stated.get("stage_basis", SHEET_BASIS), seam, partial)
        ):
            # the user's answer to the stop's question replaces the sheet's count (R28; 199.1, item 2)
            stated = asked[question]
            value, source = stated["value"], "user_added"
            reason = (
                f"added by the user after the stop {STOP_STAGE_RANGE} (answers_to_questions,"
                f" {question}), in place of the sheet's count, whose tray section holds fewer"
                f" than {MIN_TRAYS} trays"
            )
        if isinstance(value, bool) or not isinstance(value, int) or value < 1:
            raise BasisInputError(f"the sheet's {key} of the column {column!r} is not a whole number from 1: {value!r}")
        basis = stated.get("stage_basis", SHEET_BASIS) if isinstance(stated, Mapping) else SHEET_BASIS
        if basis not in STAGE_BASES:  # hint 14.7.2: the entry's basis is trays or theoretical
            raise BasisInputError(
                f"the sheet's {key} of the column {column!r} states the stage_basis {basis!r};"
                f" it must be one of {list(STAGE_BASES)}"
            )
        bases[key] = basis
        counts[key] = _choice(f"column.{column}.{key}", value, reason, source)
    if len(set(bases.values())) > 1:
        raise BasisInputError(
            f"the sheet gives the column {column!r} its stages in {bases['stages']} and its feed"
            f" stage in {bases['feed_stage']}: one basis for both"
        )
    basis = next(iter(bases.values()), SHEET_BASIS)
    stages, feed = counts["stages"], counts["feed_stage"]
    trays = tray_section(seam, stages["value"], basis, partial) if stages is not None else None
    if trays is not None and trays < MIN_TRAYS:
        who = "the sheet's" if stages["source"] == "answer" else "the added answer's"
        raise SheetStop(
            STOP_STAGE_RANGE,
            f"{who} {stages['value']} stages of the column {column!r} ({COUNTED[basis]}) give a"
            f" tray section of {trays} tray{'' if trays == 1 else 's'}; a stage count that the"
            f" user gives must give at least {MIN_TRAYS} trays",
            [
                {
                    "id": QUESTION_STAGES.format(unit=column),
                    "about": column,
                    "quantity": "stage_count",
                    "asked": (
                        f"the column's stage count ({COUNTED[basis]}), giving a tray section of at"
                        f" least {MIN_TRAYS} trays: {who} {stages['value']} gives {trays}"
                    ),
                    "candidates": [],
                }
            ],
        )
    # the column's rules on what the sheet gives: no answer of the agent could mend them
    if feed is not None and feed["value"] > (stages["value"] if stages is not None else high):
        raise BasisInputError(
            f"the sheet's feed stage {feed['value']} of the column {column!r} lies above its"
            f" {stages['value'] if stages is not None else high} stages"
        )
    return Copied(package, stages, feed, basis)


@dataclass(frozen=True)
class Asks:
    """What the agent is asked: the package (unless copied), a member for each unit of
    ``substitutions``, the tears (when the graph has a cycle), and the column's parts
    that the sheet does not give."""

    package: bool
    substitutions: tuple[str, ...]
    tears: bool
    column: str
    stages: bool
    feed_stage: bool
    sheet_basis: str = SHEET_BASIS  # the basis of the counts that the sheet gives

    @property
    def column_asked(self) -> bool:
        return self.stages or self.feed_stage

    @property
    def bases(self) -> tuple[str, ...]:
        """The bases the agent may give: the sheet's basis once it gives one count."""
        return STAGE_BASES if self.stages and self.feed_stage else (self.sheet_basis,)


def asks_for(record: ForkRecord, copied: Copied, column: str) -> Asks:
    return Asks(
        package=copied.package is None,
        substitutions=tuple(u for u in record.graph.units if record.types[u] in SUBSTITUTED_FROM),
        tears=bool(record.cycles),
        column=column,
        stages=copied.stages is None,
        feed_stage=copied.feed_stage is None,
        sheet_basis=copied.basis,
    )


def stage_hint(seam: Seam, known: Mapping[str, float]) -> str | None:
    """The DEFAULT stage rule as a hint, only when all its inputs are known before a
    solve (``STRUCTURE.md`` 4.3); None otherwise."""
    if seam.default_stages is None or any(k not in known for k in STAGE_HINT_INPUTS):
        return None
    estimate = seam.default_stages(**{k: known[k] for k in STAGE_HINT_INPUTS})
    return (
        f"the DEFAULT stage rule gives {estimate.n_stages} theoretical stages with the feed"
        f" on stage {estimate.feed_stage}, from {dict(known)}; a hint, not a rule"
    )


def card_queries(
    asks: Asks, column_type: str | None
) -> tuple[list[tuple[str | None, str | None, str]], dict[str, tuple[int, ...]]]:
    """The queries of step 1, each (unit kind, HYSYS type, decision) of closed fields only, for
    the parts that are asked and for no other: (any, None, ``property_package``) when the
    package is asked; (column, its HYSYS type, ``stage_count``) and (column, its HYSYS type,
    ``feed_stage``) for the column's counts that are asked. Also the queries' indexes for each
    answer field: ``package`` and ``column``."""
    queries: list[tuple[str | None, str | None, str]] = []
    parts: dict[str, list[int]] = {"package": [], "column": []}
    for asked, part, query in (
        (asks.package, "package", ("any", None, "property_package")),
        (asks.stages, "column", ("column", column_type, "stage_count")),
        (asks.feed_stage, "column", ("column", column_type, "feed_stage")),
    ):
        if asked:
            parts[part].append(len(queries))
            queries.append(query)
    return queries, {part: tuple(indexes) for part, indexes in parts.items()}


@dataclass(frozen=True)
class PlanCards:
    """The handbook cards of one call whose cards are on: the retrieval (its attributes only),
    and the ids shown for the package and for the column (stage count and feed stage together)."""

    retrieval: Any
    package: tuple[str, ...]
    column: tuple[str, ...]


@dataclass(frozen=True)
class Plan:
    """Everything one call of the basis agent rests on. ``cards`` is None while the agent's
    cards are off."""

    record: ForkRecord
    sheet: Sheet
    seam: Seam
    copied: Copied
    asks: Asks
    required: tuple[str, ...]
    partial: bool
    inputs: Mapping[str, str | None]
    cards: PlanCards | None = None


# -- the prompt and the schema -----------------------------------------------------------


def system_prompt(cards: bool = False) -> str:
    """``instructions/basis.md``; with the agent's cards on, ``instructions/basis_cards.md``
    after it."""
    text = INSTRUCTIONS.read_text(encoding="utf-8")
    return with_card_lines(text, CARD_INSTRUCTIONS) if cards else text


def _stream(record: ForkRecord, stream_id: str) -> str:
    s = record.graph.streams[stream_id]
    return f"{s.id} ({s.from_unit or 'feed'} -> {s.to_unit or 'product'})"


def user_prompt(plan: Plan) -> str:
    record, asks, seam = plan.record, plan.asks, plan.seam
    lines = [
        "The flowsheet as the drawing reader built it. Ids are the reader's; labels are"
        " the drawing's.",
        "",
        "Units (id | label | HYSYS type):",
    ]
    lines += [f"- {u} | {label} | {record.types[u]}" for u, label in record.graph.units.items()]
    lines += ["", "Material streams (id | label | from | to); feed and product mark the ends of the flowsheet:"]
    lines += [
        f"- {s.id} | {s.name} | {s.from_unit or 'feed'} | {s.to_unit or 'product'}"
        for s in record.graph.streams.values()
    ]
    if plan.cards is not None and plan.cards.retrieval.block:  # step 1: after the units and streams
        lines += ["", plan.cards.retrieval.block]
    lines += ["", "Cycles of the graph (the streams of each, in order), each with the streams that code ranks first as its tear:"]
    ranking = rank_tears(record, dict.fromkeys(asks.substitutions), record.cycles) if record.cycles else None
    if ranking is not None:
        for i, cycle in enumerate(record.cycles):
            lines.append(f"{i + 1}. " + ", ".join(_stream(record, s) for s in cycle))
            if ranking.ranked:
                lines.append(f"   ranks first: {', '.join(ranking.allowed[i]) or 'none'}")
            else:
                lines.append(
                    "   not ranked (the walk that finds the paths from a fresh feed to a product"
                    f" stopped at its cap); can take a Recycle: {', '.join(ranking.candidates[i]) or 'none'}"
                )
    else:
        lines.append("none")
    lines += ["", "The closed list of substitutions (member: from type -> to types, in order):"]
    lines += [
        f"- {m.id}: {m.from_type} -> {list(m.to_types)}" for m in CLOSED_LIST.values() if m.build
    ]
    lines += ["", f"Property packages: {', '.join(seam.package_list)}"]
    low, high = seam.stage_range
    sheet_count = plan.copied.stages
    if sheet_count is not None and _outside(sheet_count["value"], low, high):
        # a copied count is taken as given: the prompt names no range that it breaks (199.4 (e))
        lines += [
            "",
            f"Number of stages of a column: not asked; the sheet gives {sheet_count['value']}"
            f" ({COUNTED[plan.copied.basis]}), taken as given.",
        ]
    else:
        lines += ["", f"Number of stages of a column: from {low} to {high}."]
    hint = stage_hint(seam, {})
    lines.append(
        f"Stage rule: {hint}."
        if hint
        else "Stage rule: no hint is offered; its inputs (the relative volatility of the key"
        " components and the light key's fractions in feed, distillate and bottoms) are not"
        " known before a solve."
    )
    answers, _ = sheet_for_prompt(plan.sheet.answers)
    lines += [
        "",
        "The user's sheet, with every provenance and book citation removed.",
        "answers.json:",
        json.dumps(answers, indent=1, ensure_ascii=False),
    ]
    if plan.sheet.reactions is not None:
        reactions, _ = sheet_for_prompt(plan.sheet.reactions)
        lines += ["reactions.json:", json.dumps(reactions, indent=1, ensure_ascii=False)]
    else:
        lines.append("reactions.json: none (the sheet has no reactions)")
    lines += ["", "What you answer, and only this:"]
    if asks.package:
        lines.append("- package: the name of one package of the list, with a reason.")
    else:
        lines.append(f"- package: not asked; the sheet gives {plan.copied.package['value']}.")
    if asks.substitutions:
        units = ", ".join(f"{u} ({record.types[u]})" for u in asks.substitutions)
        lines.append(
            f"- substitutions: one entry for each of these units and for no other: {units}."
            " 'cold_shots' lists the ids of a conversion reactor's inlets that are cold shots,"
            " and is empty when none is and for every other unit. 'streams' names the feed,"
            " cold shot and product stream ids for a member of several objects, and is null"
            " for any other member."
        )
    else:
        lines.append("- substitutions: not asked; no unit needs one.")
    if asks.tears:
        rule = (
            "one of the streams that rank first on one of its cycles"
            if ranking is not None and ranking.ranked
            else "a stream of one of its cycles that can take a Recycle"
        )
        lines.append(
            "- tears: the streams that together cut every cycle above, each with a reason; each"
            f" tear must be {rule}."
        )
    else:
        lines.append("- tears: not asked; the graph has no cycle.")
    column = asks.column
    if asks.column_asked:
        parts = [p for p, on in (("stages", asks.stages), ("feed_stage", asks.feed_stage)) if on]
        given = [
            f"{c['what'].rsplit('.', 1)[-1]} = {c['value']} ({COUNTED[plan.copied.basis]})"
            for c in (plan.copied.stages, plan.copied.feed_stage)
            if c is not None
        ]
        text = f"- column {column} ({record.types[column]}): {', '.join(parts)}"
        if asks.stages:
            text += ", stages_basis"
        text += ", with a reason."
        if given:
            text += f" The sheet gives {', '.join(given)}; your stages_basis is then {plan.copied.basis!r}."
        lines.append(text)
    else:
        lines.append(f"- column {column}: not asked; the sheet gives its stages and feed stage.")
    lines.append(
        "- add_species: species to add to the required components, each with a reason;"
        " an empty list when none is needed. Required already: "
        + ", ".join(plan.required)
        + "."
    )
    return "\n".join(lines)


def _object(properties: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "type": "object",
        "properties": dict(properties),
        "required": list(properties),
        "additionalProperties": False,
    }


def answer_schema(plan: Plan) -> dict[str, Any]:
    """The strict schema of the agent's answer, with the record's ids as enums. With the
    agent's cards on, ``package`` and ``column`` each get ``cards`` (an enum of the ids shown
    for them) after ``reason``, and only where a card is shown; this copy is built per call."""
    asks = plan.asks
    stream_ids = list(plan.record.graph.streams)
    text = {"type": "string"}
    shown = plan.cards
    properties: dict[str, Any] = {}
    if asks.package:
        package: dict[str, Any] = {"name": text, "reason": text}
        field = cards_field(shown.package) if shown is not None else None
        if field is not None:
            package["cards"] = field
        properties["package"] = _object(package)
    if asks.substitutions:
        streams = _object({role: {"type": "string", "enum": stream_ids} for role in STREAM_ROLES})
        streams["type"] = ["object", "null"]
        properties["substitutions"] = {
            "type": "array",
            "items": _object(
                {
                    "unit_id": {"type": "string", "enum": list(asks.substitutions)},
                    "from": text,
                    "cold_shots": {"type": "array", "items": {"type": "string", "enum": stream_ids}},
                    "to": {"type": "array", "items": text},
                    "streams": streams,
                    "reason": text,
                }
            ),
        }
    if asks.tears:
        properties["tears"] = {
            "type": "array",
            "items": _object({"stream_id": {"type": "string", "enum": stream_ids}, "reason": text}),
        }
    if asks.column_asked:
        column: dict[str, Any] = {"unit_id": {"type": "string", "enum": [asks.column]}}
        if asks.stages:
            column["stages"] = {"type": "integer"}
            column["stages_basis"] = {"type": "string", "enum": list(asks.bases)}
        if asks.feed_stage:
            column["feed_stage"] = {"type": "integer"}
        column["reason"] = text
        field = cards_field(shown.column) if shown is not None else None
        if field is not None:
            column["cards"] = field
        properties["column"] = _object(column)
    properties["add_species"] = {"type": "array", "items": _object({"name": text, "reason": text})}
    return _object(properties)


# -- the checks of STRUCTURE.md 4.3 --------------------------------------------------------


def _reason(item: Any, where: str, problems: list[str]) -> str:
    reason = item.get("reason") if isinstance(item, Mapping) else None
    if not isinstance(reason, str) or not reason.strip():
        problems.append(f"{where}: give a reason in words")
        return ""
    return reason.strip()


def _free_name(template: str, taken: set[str]) -> str:
    n = 1
    while template.format(n=n).casefold() in taken:
        n += 1
    name = template.format(n=n)
    taken.add(name.casefold())
    return name


def _object_names(unit: str, member: completion.Member, taken: set[str]) -> list[str]:
    """The names of a member's objects, made by code from the unit's id and the objects'
    roles (``STRUCTURE.md`` 4.3), each free in the record."""
    names = []
    for role in member.roles:
        base = f"{unit} {role.replace('_', ' ')}"
        name, n = base, 1
        while name.casefold() in taken:
            n += 1
            name = f"{base} {n}"
        taken.add(name.casefold())
        names.append(name)
    return names


FORM_LIMIT = (
    "the closed list builds a conversion reactor as one adiabatic bed when no inlet is a cold"
    " shot, or as two beds with one cold shot between them when the reactor has exactly two"
    " inlets and one product; no member builds this form"
)
"""The stated limit behind the stop ``reactor_form`` (amendment 22, 22.9, items 1 and 2)."""


@dataclass(frozen=True)
class ReactorForms:
    """An accepted answer whose cold shots give a reactor no member of the closed list
    (amendment 22, 22.9, item 2): the stage stops by the name ``reactor_form`` after the
    call, because only the model reads which inlet of a reactor is a cold shot. One
    question per reactor; ``problems`` are the answer's other problems, kept for the
    record (no block is built, so they end nothing)."""

    message: str
    questions: tuple[dict[str, Any], ...]
    problems: tuple[str, ...] = ()


def reactor_form_question(record: ForkRecord, unit: str, asked: str) -> dict[str, Any]:
    """The question of the stop ``reactor_form`` for one reactor: its candidates are the
    reactor's members of the closed list."""
    return {
        "id": QUESTION_REACTOR_FORM.format(unit=unit),
        "about": unit,
        "quantity": None,
        "asked": asked,
        "candidates": [m.id for m in CLOSED_LIST.values() if m.build and m.from_type == record.types[unit]],
    }


def cold_shot_misfit(record: ForkRecord, unit: str, cold: Sequence[str]) -> str | None:
    """Why no member of the closed list builds the reactor ``unit`` with the cold shots
    ``cold`` that the agent reads (amendment 22, 22.9, item 2), or None when one does: no
    cold shot gives one bed, whatever the number of feeds; one cold shot gives two beds,
    only between the reactor's two inlets and its one product."""
    inlets, outlets = record.inlets(unit), record.outlets(unit)
    if len(cold) >= 2:
        return f"the basis agent reads {len(cold)} cold shots {list(cold)} at the reactor {unit!r}"
    if len(cold) == 1 and (len(inlets) != 2 or len(outlets) != 1):
        return (
            f"the basis agent reads the cold shot {cold[0]!r} at the reactor {unit!r}, whose"
            f" inlets are {inlets} and whose outlets are {outlets}"
        )
    return None


def reactor_loops(record: ForkRecord) -> dict[str, list[str]]:
    """The reactors that the closed list turns into beds (:data:`BED_FROM_TYPES`) and whose
    outlet comes back into them through units with one inlet and one outlet only, as an
    interstage cooler does (amendment 22, 22.9, item 2): each with the streams of its first
    such loop, from the reactor's outlet to the stream that enters it again. No member of
    the closed list builds such a reactor: a bed has one product, and the stream that
    comes back is no cold shot. A way through a unit with two inlets or two outlets (a
    mixer, a tee, a flash, the two sides of an exchanger) is no such loop."""
    loops: dict[str, list[str]] = {}
    for unit in record.graph.units:
        if record.types.get(unit) not in BED_FROM_TYPES:
            continue
        for start in record.outlets(unit):
            stream = record.graph.streams[start]
            path, seen = [stream.id], {unit}
            while stream.to_unit is not None and stream.to_unit not in seen:
                ahead = stream.to_unit
                ins, outs = record.inlets(ahead), record.outlets(ahead)
                if len(ins) != 1 or len(outs) != 1:
                    break
                seen.add(ahead)
                stream = record.graph.streams[outs[0]]
                path.append(stream.id)
            if stream.to_unit == unit:
                loops[unit] = path
                break
    return loops


def member_stream_problems(record: ForkRecord, unit: str, streams: Any) -> list[str]:
    """A member of several objects: the unit's feed and cold shot are its two inlets and
    the product its one outlet (``completion``'s two-bed member checks the same on the
    built case)."""
    if not isinstance(streams, Mapping) or set(streams) != set(STREAM_ROLES):
        return [f"'streams' must name {list(STREAM_ROLES)} by stream id"]
    inlets, outlets = record.inlets(unit), record.outlets(unit)
    feed, cold, product = (str(streams[r]) for r in STREAM_ROLES)
    problems = []
    if feed == cold or sorted((feed, cold)) != sorted(inlets):
        problems.append(
            f"the feed {feed!r} and the cold shot {cold!r} must be the unit's two inlets {inlets}"
        )
    if outlets != [product]:
        problems.append(f"the product {product!r} must be the unit's one outlet; it has {outlets}")
    return problems


def tear_problems(
    record: ForkRecord,
    stream_id: str,
    replaced: Mapping[str, completion.Member | None],
    noun: str = "tear",
) -> list[str]:
    """D0's refusals of a tear that the record already shows (``completion_exec.plan_build``,
    point 1): the tear must enter a unit that stays, through a single port or through the
    ``Feeds`` of a type that takes a Recycle's product there. ``replaced`` maps each unit that
    a member replaces to that member; before the call, when the members are not yet chosen,
    it maps each unit of :data:`SUBSTITUTED_FROM` to None. ``noun`` names the stream in the
    lines: "tear" for a tear of an answer, "stream" for one that no answer tore
    (:data:`STOP_NO_TEAR`)."""
    stream = record.graph.streams.get(stream_id)
    if stream is None or stream.to_unit is None:
        return []
    unit = stream.to_unit
    if unit in replaced:
        member = replaced[unit]
        who = f"the member {member.id!r}" if member is not None else "a member of the closed list"
        return [f"the {noun} {stream_id!r} enters {unit!r}, which {who} replaces; a tear must enter a unit that stays"]
    type_ = record.types[unit]
    ports = completion.PORTS.get(type_, {}).get("in", {})
    if ports and all(
        p in COLLECTION_PORTS and (p != "Feeds" or type_ not in FEED_COLLECTION_TYPES)
        for p in ports
    ):
        return [
            f"the {noun} {stream_id!r} enters {unit!r} ({type_}) through {sorted(ports)}: a"
            " Recycle's product goes onto a single inlet, or onto the feeds of a"
            f" {' or '.join(sorted(FEED_COLLECTION_TYPES))}"
        ]
    return []


WALK_CAP = 100_000
"""The most steps of the walk that marks the once-through streams (:func:`once_through`):
flowsheets are small, and a walk that reaches the cap leaves the ranking out and is recorded."""

TEE_TYPE = "teeop"
"""A tee that the torn stream alone feeds only splits the Recycle's seed and computes nothing
of its own: it counts neither as a unit cut off nor in the links lost (the advising session's
message of about 08:00, Fri 4 Dec, point 4 (R1))."""

TWO_SIDES: Mapping[str, Mapping[str, str]] = {
    "heatexop": {"tube_in": "tube", "tube_out": "tube", "shell_in": "shell", "shell_out": "shell"},
    "dynamicfiredheaterop": {
        "fired_in": "process",
        "fired_out": "process",
        "fuel_in": "fuel",
        "flue_gas_out": "fuel",
    },
}
"""The types with two sides, and the side of each role of the build's ``connect`` calls
(``hysys_template_base.PORTS``; the seam keeps them in ``build.connections``). The IR joins
a unit's two sides into one node, which gives the graph paths that the plant does not have;
:func:`sides_of` splits them again (the advising session's message of about 08:00, Fri 4
Dec, point 5 (R2))."""

FEED_RULE = (
    "a tear must be a recycle stream: on each cycle, of the streams that can take a Recycle,"
    " first one that no path from a fresh feed to a product uses without passing a unit twice,"
    " then one that cuts the fewest units off from every fresh feed, then one that cuts the"
    " fewest links between a fresh feed and a unit that it reaches; each side of an exchanger"
    " or a fired heater counts as a unit of its own where the build gives the side of each of"
    " its streams, and a tee that the tear alone feeds counts in neither"
)
"""The rule of :func:`feed_check`, as its problem lines state it."""


@dataclass(frozen=True)
class Sides:
    """The nodes of the walk and of the reach. A unit with two sides (:data:`TWO_SIDES`) for
    each of whose streams the build's ``connect`` calls give a side is one node per side,
    named ``"<unit> (<side> side)"``; every other unit is one node, named by its id.
    ``into`` and ``out_of`` give the node that each stream enters and leaves (None at a fresh
    feed or a product). ``unsided`` are the units with two sides and more than one inlet or
    outlet for some of whose streams the build gives no side: each stays one node, as the IR
    joins it, so a path or a fresh feed's reach through one may cross from one side to the
    other (the first of the advising session's three messages received at 08:45 on Fri 4
    Dec, point 3). A unit with two sides, one inlet and one outlet and no side given is one
    node too, and is not among them: a path through it crosses only where its two streams sit
    on different sides, a unit through which nothing flows. ``order`` lists the nodes in the
    order of the units."""

    into: Mapping[str, str | None]
    out_of: Mapping[str, str | None]
    unsided: frozenset[str]
    order: tuple[str, ...]


def sides_of(record: ForkRecord) -> Sides:
    """The :class:`Sides` of the record, from its graph, its types and its build's roles. A
    role whose name ends in ``_in`` gives the side of a stream's end that enters the unit,
    any other role the side of an end that leaves it; so a stream from one side of a unit
    straight into its other side has a side at each end."""
    graph = record.graph
    build = getattr(record, "build", None)
    roles: dict[tuple[str, str, bool], str] = {}  # (unit, stream, the end enters the unit): role
    for u, s, r in getattr(build, "connections", None) or ():
        roles[(str(u), str(s), str(r).endswith("_in"))] = str(r)
    split: dict[str, dict[tuple[str, bool], str]] = {}  # a split unit: the side of each stream end
    unsided: set[str] = set()
    for unit in graph.units:
        table = TWO_SIDES.get(str(record.types.get(unit)))
        if table is None:
            continue
        ins = [s.id for s in graph.streams.values() if s.to_unit == unit]
        outs = [s.id for s in graph.streams.values() if s.from_unit == unit]
        ends = [(s, True) for s in ins] + [(s, False) for s in outs]
        found = {(s, enters): table.get(roles.get((unit, s, enters), "")) for s, enters in ends}
        if all(side is not None for side in found.values()):
            split[unit] = {end: str(side) for end, side in found.items()}
        elif len(ins) > 1 or len(outs) > 1:
            unsided.add(unit)

    def node(unit: str | None, stream: str, enters: bool) -> str | None:
        if unit is None or unit not in split:
            return unit
        return f"{unit} ({split[unit][(stream, enters)]} side)"

    order: list[str] = []
    for unit in graph.units:
        if unit in split:
            used = set(split[unit].values())
            named = dict.fromkeys(TWO_SIDES[record.types[unit]].values())
            order += [f"{unit} ({side} side)" for side in named if side in used]
        else:
            order.append(unit)
    return Sides(
        into={s.id: node(s.to_unit, s.id, True) for s in graph.streams.values()},
        out_of={s.id: node(s.from_unit, s.id, False) for s in graph.streams.values()},
        unsided=frozenset(unsided),
        order=tuple(order),
    )


def _whole_units(graph: IRGraph) -> Sides:
    """Every unit one node: the graph as the IR gives it."""
    return Sides(
        into={s.id: s.to_unit for s in graph.streams.values()},
        out_of={s.id: s.from_unit for s in graph.streams.values()},
        unsided=frozenset(),
        order=tuple(graph.units),
    )


@dataclass(frozen=True)
class OnceThrough:
    """The streams that lie on a once-through path: a path from a fresh feed (a material
    stream with no source unit) to a product (a material stream with no target unit) that
    passes no node twice (:class:`Sides`). ``paths`` maps each marked stream to the first such
    path that the walk found through it, as stream ids from the feed to the product.
    ``complete`` is False when the walk stopped at its cap; the marks are then a part only."""

    paths: Mapping[str, tuple[str, ...]]
    complete: bool
    steps: int


def once_through(graph: IRGraph, cap: int | None = None, sides: Sides | None = None) -> OnceThrough:
    """Mark every stream of ``graph`` that lies on some once-through path: a depth-first
    walk from each fresh feed that never enters a node already on its own path, and that
    marks the path's streams whenever it leaves the graph by a product. The nodes are those
    of ``sides`` (every unit one node when None). Each stream that the walk follows is one
    step; at ``cap`` steps (:data:`WALK_CAP` when None) it stops."""
    cap = WALK_CAP if cap is None else cap
    sides = _whole_units(graph) if sides is None else sides
    outlets: dict[str, list[str]] = {}
    for stream in graph.streams.values():
        source = sides.out_of[stream.id]
        if source is not None:
            outlets.setdefault(source, []).append(stream.id)
    paths: dict[str, tuple[str, ...]] = {}
    steps = 0
    for feed in graph.streams.values():
        if feed.from_unit is not None or feed.to_unit is None:
            continue
        first = str(sides.into[feed.id])
        path, nodes = [feed.id], [first]
        todo = [iter(outlets.get(first, ()))]
        while todo:
            stream_id = next(todo[-1], None)
            if stream_id is None:
                todo.pop()
                nodes.pop()
                path.pop()
                continue
            steps += 1
            if steps > cap:
                return OnceThrough(paths, False, cap)
            target = sides.into[stream_id]
            if target is None:  # a product: the path is once-through
                found = (*path, stream_id)
                for marked in found:
                    paths.setdefault(marked, found)
            elif target not in nodes:
                path.append(stream_id)
                nodes.append(target)
                todo.append(iter(outlets.get(target, ())))
    return OnceThrough(paths, True, steps)


def fresh_feeds(graph: IRGraph) -> list[str]:
    """The fresh feeds of the graph: its material streams with no source unit."""
    return [s.id for s in graph.streams.values() if s.from_unit is None and s.to_unit is not None]


def fed_units(
    graph: IRGraph,
    cut: Sequence[str] = (),
    feeds: Sequence[str] | None = None,
    sides: Sides | None = None,
) -> set[str]:
    """The nodes (:class:`Sides`; every unit one node when ``sides`` is None) that the fresh
    feeds ``feeds`` (all by default) reach through the graph's streams when the streams
    ``cut`` are taken out."""
    sides = _whole_units(graph) if sides is None else sides
    taken_out = set(cut)
    downstream: dict[str, list[str]] = {}
    for stream in graph.edges():
        if stream.id not in taken_out:
            downstream.setdefault(str(sides.out_of[stream.id]), []).append(str(sides.into[stream.id]))
    sources = fresh_feeds(graph) if feeds is None else feeds
    reached = {str(sides.into[f]) for f in sources if f not in taken_out}
    todo = list(reached)
    while todo:
        for node in downstream.get(todo.pop(), ()):
            if node not in reached:
                reached.add(node)
                todo.append(node)
    return reached


def idle_tee(record: ForkRecord, stream_id: str) -> str | None:
    """The tee (:data:`TEE_TYPE`) that the stream enters and alone feeds, or None."""
    graph = record.graph
    unit = graph.streams[stream_id].to_unit
    if unit is None or record.types.get(unit) != TEE_TYPE:
        return None
    return unit if [s.id for s in graph.streams.values() if s.to_unit == unit] == [stream_id] else None


@dataclass(frozen=True)
class TearRank:
    """What a cut of one stream alone does: ``path`` is one once-through path through the
    stream (None when it lies on none, or when the walk stopped at its cap), ``cut_off`` the
    nodes (:class:`Sides`) that no fresh feed reaches any more, and ``lost`` for each fresh
    feed the nodes that it reached and no longer reaches. A tee that the stream alone feeds
    is in neither."""

    path: tuple[str, ...] | None
    cut_off: tuple[str, ...]
    lost: Mapping[str, tuple[str, ...]]

    @property
    def key(self) -> tuple[bool, int, int]:
        """The ranking: first off every once-through path, then the fewest units cut off,
        then the fewest pairs of a unit and a fresh feed lost."""
        return (self.path is not None, len(self.cut_off), sum(len(u) for u in self.lost.values()))


@dataclass(frozen=True)
class TearRanking:
    """The ranking of each cycle's streams, which needs no answer. ``sides`` are the nodes,
    ``marks`` the walk of :func:`once_through`; for each cycle, ``candidates`` are its streams
    that can take a Recycle (:func:`tear_problems`) and ``allowed`` those of the first rank by
    :attr:`TearRank.key`. When the walk stopped at its cap the cycles are not ranked:
    ``allowed`` is then every candidate, so the ranking refuses nothing and only records.
    ``ranks`` holds the :class:`TearRank` of every candidate."""

    sides: Sides
    marks: OnceThrough
    candidates: tuple[tuple[str, ...], ...]
    allowed: tuple[tuple[str, ...], ...]
    ranks: Mapping[str, TearRank]

    @property
    def ranked(self) -> bool:
        return self.marks.complete


def rank_tears(
    record: ForkRecord,
    replaced: Mapping[str, completion.Member | None],
    cycles: Sequence[Sequence[str]],
    cap: int | None = None,
) -> TearRanking:
    """Rank the streams of each of ``cycles`` that can take a Recycle by
    :attr:`TearRank.key` (amendment 75, 75.2, with the ranking of the advising session's
    message of about 06:46, item 3): first those that lie on no once-through path
    (:func:`once_through`), then the fewest units cut off from every fresh feed, then the
    fewest pairs of a unit and a fresh feed lost (:func:`fed_units`). Each side of a unit with
    two sides is a node of its own where the build gives the side of each of its streams
    (:func:`sides_of`), and a tee that the cut stream alone feeds counts in neither
    (:func:`idle_tee`). The ranking needs only the record and the replaced units, so the user
    prompt states it before the call."""
    graph = record.graph
    sides = sides_of(record)
    marks = once_through(graph, cap, sides)
    feeds = fresh_feeds(graph)
    full = fed_units(graph, sides=sides)
    reach = {f: fed_units(graph, feeds=[f], sides=sides) for f in feeds}
    ranks: dict[str, TearRank] = {}

    def rank(stream: str) -> TearRank:
        if stream not in ranks:
            idle = idle_tee(record, stream)
            kept = fed_units(graph, [stream], sides=sides)
            lost: dict[str, tuple[str, ...]] = {}
            for feed in feeds:
                still = fed_units(graph, [stream], [feed], sides)
                gone = tuple(n for n in sides.order if n in reach[feed] and n not in still and n != idle)
                if gone:
                    lost[feed] = gone
            ranks[stream] = TearRank(
                marks.paths.get(stream) if marks.complete else None,
                tuple(n for n in sides.order if n in full and n not in kept and n != idle),
                lost,
            )
        return ranks[stream]

    candidates: list[tuple[str, ...]] = []
    allowed: list[tuple[str, ...]] = []
    for cycle in cycles:
        streams = tuple(s for s in dict.fromkeys(cycle) if not tear_problems(record, s, replaced))
        keys = {s: rank(s).key for s in streams}
        least = min(keys.values(), default=None)
        candidates.append(streams)
        allowed.append(tuple(s for s in streams if keys[s] == least) if marks.complete else streams)
    return TearRanking(sides, marks, tuple(candidates), tuple(allowed), ranks)


def feed_check(
    record: ForkRecord,
    tears: Sequence[str],
    replaced: Mapping[str, completion.Member | None],
    cycles: Sequence[Sequence[str]],
    cap: int | None = None,
) -> tuple[list[str], list[dict[str, Any]]]:
    """A tear is a recycle stream: on each cycle the streams that take a Recycle are ranked
    (:func:`rank_tears`), and a tear must rank first on one of its cycles. The once-through
    key comes first because a stream that carries a fresh feed forward starves the units
    after it on the open loop; the count of units cut off comes next because it tells the
    tear that starves a unit from one that only takes a fresh feed away from units that
    another fresh feed still reaches.

    An allowed tear that still lies on a once-through path is recorded by a choice
    ``tear_waiver.<stream>`` of source ``code`` (value: one such path, as stream ids from the
    feed to the product); one that still cuts units off by a choice
    ``tear_cuts_feed.<stream>`` (value: those nodes). A choice ``tear_check.sides`` records
    the units with two sides for some of whose streams the build gives no side
    (``Sides.unsided``): each stays one node, so a path or a fresh feed's reach through one
    may cross from one side to the other, and a waiver, a ``tear_cuts_feed`` or a problem
    line whose path or counts may cross says so. When the
    walk stops at its cap the cycles are not ranked and no tear is refused: a choice
    ``tear_check.once_through`` records that, and ``tear_cuts_feed.<stream>`` each tear that
    cuts units off.

    Each refused tear gives one problem line: what its cut does, the rule, and for each of
    its cycles the allowed streams. ``tears`` are stream ids; a tear on no cycle, or one that
    takes no Recycle, is left to :func:`completion.check_tears` and :func:`tear_problems`.
    ``cycles`` are the graph's elementary cycles in the order of the user prompt. Returns
    the problems and the choices."""
    ranking = rank_tears(record, replaced, cycles, cap)
    sides, marks, allowed = ranking.sides, ranking.marks, ranking.allowed
    on: dict[str, list[int]] = {}
    for i, cycle in enumerate(cycles):
        for stream in dict.fromkeys(cycle):
            on.setdefault(stream, []).append(i)

    choices: list[dict[str, Any]] = []
    if not marks.complete:
        choices.append(
            _choice(
                "tear_check.once_through",
                "not completed",
                f"the walk that marks the streams on a path from a fresh feed to a product that"
                f" passes no unit twice stopped at its cap of {WALK_CAP if cap is None else cap}"
                " steps; the cycles are not ranked, and no tear that can take a Recycle is refused",
                "code",
            )
        )
    unsided = [n for n in sides.order if n in sides.unsided]
    if unsided:
        choices.append(
            _choice(
                "tear_check.sides",
                unsided,
                "these units have two sides, and the build does not give the side of every one of"
                " their streams; each is one node in the paths and the counts, so a path from a"
                " fresh feed to a product, or a fresh feed's reach, through one may cross from one"
                " side to the other",
                "code",
            )
        )

    def crossing(path: Sequence[str]) -> str:
        """The note on a path that enters a unit of ``unsided``."""
        may = [n for n in dict.fromkeys(sides.into[s] for s in path[:-1]) if n in sides.unsided]
        if not may:
            return ""
        return (
            f" (the build does not give the side of every stream of {may}, so this path may cross"
            " from one side to the other there)"
        )

    # the counts of keys 2 and 3 take each unit of ``unsided`` whole too: where a fresh feed
    # reaches one, its reach may cross there (the review of the five points, finding 1)
    across = [n for n in unsided if n in fed_units(record.graph, sides=sides)]
    reach = (
        f" (the build does not give the side of every stream of {across}, so a fresh feed's reach"
        " in these counts may cross from one side to the other there)"
        if across
        else ""
    )

    problems: list[str] = []
    for tear in dict.fromkeys(tears):
        if tear not in on or tear not in ranking.ranks:  # on no cycle, or it takes no Recycle
            continue
        it = ranking.ranks[tear]
        fit = [i + 1 for i in on[tear] if tear in allowed[i]]
        if fit:
            if it.path is not None:
                choices.append(
                    _choice(
                        f"tear_waiver.{tear}",
                        list(it.path),
                        f"every stream of the cycle(s) {fit} that can take a Recycle lies on a path"
                        " from a fresh feed to a product that passes no unit twice (each side of an"
                        " exchanger or a fired heater counts as a unit of its own where the build"
                        " gives the side of each of its streams); this tear ranks first among them,"
                        f" though it carries the fresh feed {it.path[0]!r} forward to the product"
                        f" {it.path[-1]!r}{crossing(it.path)}",
                        "code",
                    )
                )
            if it.cut_off:
                choices.append(
                    _choice(
                        f"tear_cuts_feed.{tear}",
                        list(it.cut_off),
                        (
                            f"no stream of the cycle(s) {fit} that ranks as high keeps every unit fed;"
                            " this tear cuts the fewest units off, and these units see no fresh feed"
                            f" while the Recycles are open{reach}"
                        )
                        if marks.complete
                        else (
                            "the cycles are not ranked (the walk stopped at its cap); this tear cuts"
                            " these units off from every fresh feed, and they see no fresh feed while"
                            f" the Recycles are open{reach}"
                        ),
                        "code",
                    )
                )
            continue
        parts = []
        if it.path is not None:
            through = [sides.into[s] for s in it.path[:-1]]
            parts.append(
                f"lies on the path from the fresh feed {it.path[0]!r} to the product"
                f" {it.path[-1]!r} through the units {through}, which passes no unit"
                f" twice{crossing(it.path)}"
            )
        counts = []
        if it.cut_off:
            counts.append(f"cuts the fresh feed off from the units {list(it.cut_off)}")
        # the links lost to units that another fresh feed still reaches: the third key
        links = {f: [n for n in nodes if n not in it.cut_off] for f, nodes in it.lost.items()}
        gone = ", and ".join(f"the fresh feed {f!r} off from the units {n}" for f, n in links.items() if n)
        if gone:
            counts.append(f"cuts {gone}, which then only another fresh feed reaches")
        if counts:
            counts[-1] += reach
        parts += counts
        hints = "; ".join(f"of the cycle {i + 1} {list(cycles[i])} tear one of {list(allowed[i])}" for i in on[tear])
        problems.append(
            f"tears: the tear {tear!r} {', and it '.join(parts)}; {FEED_RULE}. {hints[0].upper()}{hints[1:]}"
        )
    return problems, choices


def check_answer(
    answer: Mapping[str, Any], plan: Plan
) -> tuple[dict[str, Any] | ReactorForms | None, list[str]]:
    """Build the basis block from the answer and the copied choices, and check it
    (``STRUCTURE.md`` 4.3). Returns the draft (``call_id`` still null) or the problems; or,
    when the cold shots that the agent reads give a reactor no member of the closed list,
    :class:`ReactorForms`, on which the stage stops by name (amendment 22, 22.9, item 2)."""
    record, asks, seam = plan.record, plan.asks, plan.seam
    problems: list[str] = []
    choices: list[dict[str, Any]] = []

    # the package: d0_driver.resolve_package accepts it
    if asks.package:
        item = answer.get("package") or {}
        name = str(item.get("name", "")).strip()
        reason = _reason(item, "package", problems)
        try:
            package = seam.resolve_package(name)
        except Exception as error:
            package = None
            problems.append(
                f"package: {name!r} is not accepted ({_short(error)}); answer one of"
                f" {list(seam.package_list)}"
            )
        else:
            choices.append(_choice("package", package, reason, "llm"))
            if plan.cards is not None and plan.cards.package:  # step 1: kept, never checked
                choices[-1]["cards"] = named_cards(item.get("cards"), plan.cards.package)
    else:
        package = plan.copied.package["value"]
        choices.append(dict(plan.copied.package))

    # the substitutions: completion.member_for on each entry
    substitute_units: list[dict[str, Any]] = []
    form_stops: dict[str, tuple[str, list[str]]] = {}  # reactors whose cold shots fit no member
    replaced: dict[str, completion.Member] = {}
    seen: set[str] = set()
    taken = record.taken_names()
    for i, item in enumerate(answer.get("substitutions") or []):
        unit = str(item.get("unit_id"))
        where = f"substitutions[{i}] ({unit})"
        if unit in seen:
            problems.append(f"{where}: the unit is answered twice")
            continue
        seen.add(unit)
        if unit not in asks.substitutions:
            problems.append(f"{where}: this unit needs no substitution; answer only {list(asks.substitutions)}")
            continue
        reason = _reason(item, where, problems)
        given_from = str(item.get("from"))
        if given_from != record.types[unit]:
            problems.append(f"{where}: 'from' must be the unit's HYSYS type {record.types[unit]!r}, not {given_from!r}")
            continue
        # the cold shots that the agent reads (amendment 22, 22.9, item 2)
        cold = item.get("cold_shots")
        if not isinstance(cold, list) or not all(isinstance(s, str) for s in cold):
            problems.append(f"{where}: 'cold_shots' must be a list of stream ids")
            continue
        if given_from not in BED_FROM_TYPES:
            if cold:
                problems.append(f"{where}: 'cold_shots' must be empty for a unit that does not become beds")
                continue
        else:
            inlets = record.inlets(unit)
            if len(set(cold)) != len(cold) or any(s not in inlets for s in cold):
                problems.append(f"{where}: 'cold_shots' {cold} must name distinct inlets of the unit, of {inlets}")
                continue
            misfit = cold_shot_misfit(record, unit, cold)
            if misfit is not None:  # no member builds it: the stage stops by name after the call
                form_stops[unit] = (misfit, list(cold))
                continue
        entry: dict[str, Any] = {
            "unit_id": unit,
            "from": given_from,
            "to": [str(t) for t in item.get("to") or []],
        }
        try:
            member = completion.member_for(entry)
        except CompletionError as error:
            problems.append(f"{where}: {_short(error)}")
            continue
        beds = sum(1 for t in member.to_types if t == PLUG_FLOW_TYPE)
        if member.from_type in BED_FROM_TYPES and beds != (2 if cold else 1):
            problems.append(
                f"{where}: with {'the cold shot ' + repr(cold[0]) if cold else 'no cold shot'} the reactor"
                f" becomes {'two beds' if cold else 'one bed'}, not {member.id!r}"
            )
            continue
        streams = item.get("streams")
        if len(member.to_types) > 1:
            found = member_stream_problems(record, unit, streams)
            if found:
                problems.extend(f"{where}: {p}" for p in found)
                continue
            if cold and str(streams["cold_shot"]) != cold[0]:
                problems.append(f"{where}: 'streams' must name as 'cold_shot' the stream {cold[0]!r} of 'cold_shots'")
                continue
            entry["hysys_names"] = _object_names(unit, member, taken)
            entry["streams"] = {role: str(streams[role]) for role in STREAM_ROLES}
        elif streams is not None:
            problems.append(f"{where}: 'streams' must be null for {member.id!r}, a member of one object")
            continue
        if member.from_type in completion.PHASE_OUTLET_TYPES and len(record.outlets(unit)) != 1:
            problems.append(
                f"{where}: {member.id!r} gives one product, and the unit has the outlets"
                f" {record.outlets(unit)}"
            )
            continue
        replaced[unit] = member
        substitute_units.append(entry)
        choices.append(_choice(f"substitution.{unit}", member.id, reason, "llm"))
        if beds:
            choices.append(_choice(f"reactor_beds.{unit}", beds, reason, "llm"))
    missing = [u for u in asks.substitutions if u not in seen]
    if missing:
        problems.append(f"substitutions: no entry for {missing}; each needs one member of the closed list")

    # the tears: completion.check_tears (every cycle cut, every tear on a cycle), D0's rules
    tears: list[dict[str, Any]] = []
    if asks.tears:
        items = list(answer.get("tears") or [])
        ids = [str(item.get("stream_id")) for item in items]
        verdict = completion.check_tears(record.graph, ids)
        if not verdict.every_tear_cuts_a_cycle:
            problems.append(f"tears: {[*verdict.off_cycle, *verdict.unknown]} lie on no cycle of the graph")
        if not verdict.every_cycle_cut:
            uncut = [list(verdict.cycles[i]) for i in verdict.uncut]
            problems.append(f"tears: the cycles {uncut} hold no tear; every cycle needs one")
        recycle_names = set(taken)
        # every unit asked for a member is replaced in an accepted answer: the tear rules and the
        # ranking take them all, as the user prompt's ranking does, with the members chosen so far
        planned = {u: replaced.get(u) for u in asks.substitutions}
        for i, (item, stream) in enumerate(zip(items, ids)):
            reason = _reason(item, f"tears[{i}] ({stream})", problems)
            problems.extend(f"tears[{i}]: {p}" for p in tear_problems(record, stream, planned))
            recycle = _free_name(RECYCLE_NAME, recycle_names)
            tears.append({"stream_id": stream, "recycle_unit": recycle})
            choices.append(_choice(f"tear.{stream}", stream, reason, "llm"))
        # a tear is a recycle stream: each tear ranks first on one of its cycles
        found, waived = feed_check(record, ids, planned, verdict.cycles)
        problems.extend(found)
        choices.extend(waived)

    # the column: 1 <= feed_stage <= stages; the agent's own stages in the range of defaults.csv
    # (a copied count is taken as given and is not tested against the range: amendment 199)
    column = asks.column
    item = (answer.get("column") or {}) if asks.column_asked else {}
    reason = _reason(item, f"column {column}", problems) if asks.column_asked else ""
    stages = plan.copied.stages["value"] if plan.copied.stages else item.get("stages")
    feed = plan.copied.feed_stage["value"] if plan.copied.feed_stage else item.get("feed_stage")
    basis = item.get("stages_basis") if asks.stages else plan.copied.basis
    if asks.stages and basis not in asks.bases:
        problems.append(f"column {column}: stages_basis must be one of {list(asks.bases)}, not {basis!r}")
    low, high = seam.stage_range
    counts_ok = all(isinstance(v, int) and not isinstance(v, bool) for v in (stages, feed))
    if not counts_ok:
        problems.append(f"column {column}: stages and feed_stage must be whole numbers, not {stages!r} and {feed!r}")
    else:
        if asks.stages and not low <= stages <= high:
            problems.append(f"column {column}: {stages} stages lie outside the range {low} to {high}")
        if not 1 <= feed <= stages:
            problems.append(f"column {column}: the feed stage {feed} must lie between 1 and the {stages} stages")
    columns: dict[str, Any] = {}
    if counts_ok and basis in STAGE_BASES and not any(p.startswith(f"column {column}:") for p in problems):
        if basis == "theoretical":
            trays, feed_tray = seam.hysys_stages(stages, feed, plan.partial)
        else:
            trays, feed_tray = stages, feed
        if not 1 <= feed_tray <= trays:
            problems.append(
                f"column {column}: {stages} {basis} stages with the feed on {feed} give the"
                f" tray section {trays} trays with the feed on {feed_tray}; choose again"
            )
        reasons = [c["reason"] for c in (plan.copied.stages, plan.copied.feed_stage) if c]
        columns[column] = {
            "stages": stages,
            "feed_stage": feed,
            "stages_basis": basis,
            "reason": "; ".join([*([reason] if reason else []), *reasons]),
            "hysys_stages": trays,
            "hysys_feed_stage": feed_tray,
        }
        column_choices = [
            dict(copied) if copied else _choice(f"column.{column}.{key}", value, reason, "llm")
            for key, value, copied in (
                ("stages", stages, plan.copied.stages),
                ("feed_stage", feed, plan.copied.feed_stage),
            )
        ]
        source = "llm" if asks.stages else plan.copied.stages["source"]
        column_choices.append(
            _choice(f"column.{column}.stages_basis", basis, reason or columns[column]["reason"], source)
        )
        if plan.cards is not None and plan.cards.column:  # step 1: on each choice the agent made
            named = named_cards(item.get("cards"), plan.cards.column)
            for choice in column_choices:
                if choice["source"] == "llm":
                    choice["cards"] = list(named)
        choices.extend(column_choices)

    # required: every species that the sheet names, and the agent's additions
    required = list(plan.required)
    keys = {completion.component_key(n) for n in required}
    for i, item in enumerate(answer.get("add_species") or []):
        name = str(item.get("name", "")).strip()
        reason = _reason(item, f"add_species[{i}]", problems)
        key = completion.component_key(name)
        if not key:
            problems.append(f"add_species[{i}]: give the species' name as HYSYS lists it")
        elif key in keys:
            problems.append(f"add_species[{i}]: {name!r} is required already")
        else:
            keys.add(key)
            required.append(name)
            choices.append(_choice(f"species.{name}", name, reason, "llm"))
    held = {completion.component_key(n) for n in required}
    lost = [n for n in plan.required if completion.component_key(n) not in held]
    if lost:
        problems.append(f"required: the sheet's species {lost} are missing")

    # the block: completion_run.read_block accepts it
    energy = []
    for unit in record.graph.units:
        member = replaced.get(unit)
        final = member.to_types if member else (record.types[unit],)
        if len(final) == 1 and final[0] in ENERGY_PORT_TYPES:
            energy.append({"unit_id": unit})
    block = {
        "property_package": {"to": package},
        "substitute_units": substitute_units,
        "energy_streams": energy,
        "tears": tears,
    }
    if package is not None:
        try:
            read_block(block)
        except CompletionError as error:
            problems.append(f"the completion block: {_short(error)}")
    if form_stops:  # amendment 22, 22.9, item 2: the answer stands, and the stage stops by name
        return (
            ReactorForms(
                message="; ".join(misfit for misfit, _ in form_stops.values()) + "; " + FORM_LIMIT,
                questions=tuple(
                    reactor_form_question(
                        record,
                        unit,
                        f"the reactor's form with the cold shots {cold} that the basis agent reads:"
                        " one adiabatic bed with no cold shot, or two beds with one cold shot between"
                        " the reactor's two inlets and its one product",
                    )
                    for unit, (_, cold) in form_stops.items()
                ),
                problems=tuple(problems),
            ),
            [],
        )
    if problems:
        return None, problems
    return (
        {
            "format": BLOCK_FORMAT,
            "package": package,
            "block": block,
            "required": required,
            "columns": columns,
            "choices": choices,
            "call_id": None,
            "inputs": dict(plan.inputs),
            "fold": fold_entry(record),
        },
        [],
    )


def finalize(draft: Mapping[str, Any], call_id: str) -> dict[str, Any]:
    """The accepted draft with the harness's call id, outside and on each choice of the
    agent."""
    block = json.loads(json.dumps(draft))
    block["call_id"] = call_id
    for choice in block["choices"]:
        if choice["source"] == "llm":
            choice["call_id"] = call_id
    return block


# -- the stops ---------------------------------------------------------------------------


def open_questions(plan: Plan) -> list[dict[str, Any]]:
    """One question per choice that the agent was asked, for ``questions.json``."""
    record, asks = plan.record, plan.asks
    questions: list[dict[str, Any]] = []
    if asks.package:
        questions.append(
            {
                "id": QUESTION_PACKAGE,
                "about": "property_package",
                "quantity": "property_package",
                "asked": "the property package, by its name in the package list",
                "candidates": list(plan.seam.package_list),
            }
        )
    for unit in asks.substitutions:
        questions.append(
            {
                "id": QUESTION_SUBSTITUTION.format(unit=unit),
                "about": unit,
                "quantity": None,
                "asked": "a member of the closed list of substitutions for this unit",
                "candidates": [
                    m.id for m in CLOSED_LIST.values() if m.build and m.from_type == record.types[unit]
                ],
            }
        )
    if asks.tears:
        questions.append(
            {
                "id": QUESTION_TEARS,
                "about": "tears",
                "quantity": None,
                "asked": "the streams that together cut every cycle",
                "candidates": [list(c) for c in record.cycles],
            }
        )
    for key, on, template, quantity in (
        ("stages", asks.stages, QUESTION_STAGES, "stage_count"),
        ("feed_stage", asks.feed_stage, QUESTION_FEED_STAGE, "feed_stage"),
    ):
        if on:
            questions.append(
                {
                    "id": template.format(unit=asks.column),
                    "about": asks.column,
                    "quantity": quantity,
                    "asked": f"the column's {key.replace('_', ' ')}, as the tray section counts it",
                    "candidates": [],
                }
            )
    return questions


def _questions_file(
    *,
    run_id: str,
    stop: str,
    message: str,
    questions: list[dict[str, Any]],
    inputs: Mapping[str, Any],
    call_id: str | None = None,
    fallback_reason: str | None = None,
    problems: Sequence[str] = (),
    fold: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "format": QUESTIONS_FORMAT,
        "run_id": run_id,
        "stage": STAGE_DIR,
        "stop": stop,
        "fallback_reason": fallback_reason,
        "call_id": call_id,
        "message": message,
        "problems": list(problems),
        "questions": questions,
        "inputs": dict(inputs),
        "fold": dict(fold) if fold is not None else None,
    }


# -- the stage ---------------------------------------------------------------------------


@dataclass(frozen=True)
class BasisResult:
    """The stage's end: its exit code, its run id, the file it wrote, the named stop (or
    None), and the agent's call (None when no call was made)."""

    exit_code: int
    run_id: str
    path: Path
    stop: str | None
    outcome: AgentOutcome | None


def _inputs(sheet: Sheet, record: ForkRecord) -> dict[str, str | None]:
    return {
        "answers_sha256": sheet.answers_sha256,
        "reactions_sha256": sheet.reactions_sha256,
        "unit_view_sha256": record.hashes["unit_view"],
        "topology_sha256": record.hashes["topology"],
        "fork_input_sha256": record.hashes["fork_input"],
        "build_script_sha256": record.hashes["build_script"],
    }


def _shown_cards(retrieval: Any, parts: Mapping[str, Sequence[int]]) -> PlanCards:
    """The ids shown for the package and for the column: those of the parts' queries that the
    retrieval also names in ``ids``, and none when it shows no block, so that an enum never names
    a card that the model was not shown (the readers' b_step1-6; K-S1's ``Retrieval`` holds this by
    construction, a stand-in or a later version may not)."""
    shown = set(retrieval.ids) if retrieval.block else set()
    return PlanCards(
        retrieval,
        tuple(i for i in card_ids(retrieval, parts["package"]) if i in shown),
        tuple(i for i in card_ids(retrieval, parts["column"]) if i in shown),
    )


def _on_call(plan: Plan, retrieval: Any, cards: PlanCards) -> tuple[Plan, str, dict[str, Any], dict[str, Any]]:
    """Step 1, with the agent's cards on: the plan with the ids shown and the card keys of its
    inputs, the user prompt with the card block, the per-call schema, and the record that goes
    to ``run_agent`` as ``retrievals``."""
    plan = replace(plan, inputs={**plan.inputs, **card_inputs(retrieval)}, cards=cards)
    return plan, user_prompt(plan), answer_schema(plan), dict(retrieval.record)


def run_basis(
    run_folder: Path,
    answers_path: Path,
    reactions_path: Path | None = None,
    *,
    ctx: AgentContext,
    seam: Seam,
    run_id: str | None = None,
) -> BasisResult:
    """Stage ``basis`` on one run folder: the block, or a named stop."""
    folder = Path(run_folder)
    if not folder.is_dir():
        raise BasisInputError(f"no run folder {folder}")
    run_id = run_id or new_run_id()
    out_dir = folder / STAGE_DIR / run_id
    if out_dir.exists():
        raise BasisInputError(f"{out_dir} exists already")
    sheet = load_sheet(answers_path, reactions_path)
    record = load_fork_record(folder, seam, sheet.answers)
    inputs = _inputs(sheet, record)
    fold = fold_entry(record)

    if record.fold_stops:  # amendment 20, 20.2.2, point 11: a return that the fold does not fold
        first = record.fold_stops[0]
        record_file = _questions_file(
            run_id=run_id,
            stop=first.name,
            message="; ".join(stop.message for stop in record.fold_stops),
            questions=[dict(q) for stop in record.fold_stops for q in stop.questions],
            inputs=inputs,
            fold=fold,
        )
        path = out_dir / QUESTIONS_FILE
        write_json_atomic(path, record_file)
        return BasisResult(EXIT["named_stop"], run_id, path, first.name, None)

    buildable = seam.unit_types | SUBSTITUTED_FROM
    outside = {u: t for u, t in record.types.items() if t not in buildable}
    if outside:  # STRUCTURE.md section 1: a unit outside a closed list is a named stop
        record_file = _questions_file(
            run_id=run_id,
            stop=STOP_UNIT_TYPE,
            message=(
                f"the fork record holds units of types that the chain cannot build: {outside};"
                " the build stage has value slots for the types of its templates, and D0"
                " substitutes only the types of its closed list"
            ),
            questions=[
                {
                    "id": QUESTION_UNIT_TYPE,
                    "about": sorted(outside),
                    "quantity": None,
                    "asked": "a flowsheet whose units are all of the types the chain builds",
                    "candidates": sorted(buildable),
                }
            ],
            inputs=inputs,
            fold=fold,
        )
        path = out_dir / QUESTIONS_FILE
        write_json_atomic(path, record_file)
        return BasisResult(EXIT["named_stop"], run_id, path, STOP_UNIT_TYPE, None)

    columns = record.columns
    if len(columns) != 1:
        record_file = _questions_file(
            run_id=run_id,
            stop=STOP_COLUMN_COUNT,
            message=(
                f"the fork record holds {len(columns)} columns {columns}; the build stage"
                " takes a case with exactly one column"
            ),
            questions=[
                {
                    "id": QUESTION_COLUMN_COUNT,
                    "about": "columns",
                    "quantity": None,
                    "asked": "a flowsheet with exactly one column: a new reading of the drawing or a case cut to one column",
                    "candidates": columns,
                }
            ],
            inputs=inputs,
            fold=fold,
        )
        path = out_dir / QUESTIONS_FILE
        write_json_atomic(path, record_file)
        return BasisResult(EXIT["named_stop"], run_id, path, STOP_COLUMN_COUNT, None)

    if seam.column_feeds is not None:  # amendment 28, 28.3, item 4: D0's own test, before the paid call
        feeds_stop = seam.column_feeds(record.build)  # the folded build, as stage d0 tests it
        if feeds_stop is not None:
            record_file = _questions_file(
                run_id=run_id,
                stop=feeds_stop.name,
                message=feeds_stop.message,
                questions=[dict(q) for q in feeds_stop.questions],
                inputs=inputs,
                fold=fold,
            )
            path = out_dir / QUESTIONS_FILE
            write_json_atomic(path, record_file)
            return BasisResult(EXIT["named_stop"], run_id, path, feeds_stop.name, None)

    loops = reactor_loops(record)
    if loops:  # amendment 22, 22.9, item 2: a reactor form that no member of the closed list builds
        record_file = _questions_file(
            run_id=run_id,
            stop=STOP_REACTOR_FORM,
            message="; ".join(
                f"the reactor {unit!r} has an outlet that comes back into it through the streams"
                f" {streams} (an interstage cooler, for example); the closed list builds such a"
                " reactor as one adiabatic bed or as two beds with one cold shot between them, and"
                " neither form has a loop through the reactor"
                for unit, streams in loops.items()
            ),
            questions=[
                reactor_form_question(
                    record,
                    unit,
                    "the reactor's form without a loop through it: one adiabatic bed, or two beds"
                    " with one cold shot between them",
                )
                for unit in loops
            ],
            inputs=inputs,
            fold=fold,
        )
        path = out_dir / QUESTIONS_FILE
        write_json_atomic(path, record_file)
        return BasisResult(EXIT["named_stop"], run_id, path, STOP_REACTOR_FORM, None)

    # the advising session's message of about 08:00, Fri 4 Dec, point 3 (N1): a cycle on which no
    # stream can take a Recycle has no answer, so the stage stops by name before the paid call
    before = dict.fromkeys(u for u in record.graph.units if record.types[u] in SUBSTITUTED_FROM)
    bare = [
        i for i, found in enumerate(rank_tears(record, before, record.cycles).candidates) if not found
    ] if record.cycles else []
    if bare:
        record_file = _questions_file(
            run_id=run_id,
            stop=STOP_NO_TEAR,
            message=" | ".join(
                f"no stream of the cycle {i + 1} {list(record.cycles[i])} can take a Recycle: "
                + "; ".join(
                    p
                    for s in dict.fromkeys(record.cycles[i])
                    for p in tear_problems(record, s, before, "stream")
                )
                for i in bare
            ),
            questions=[
                {
                    "id": QUESTION_CYCLE_TEAR.format(n=i + 1),
                    "about": list(record.cycles[i]),
                    "quantity": None,
                    "asked": (
                        "a flowsheet in which a stream of this cycle can take a Recycle (one that"
                        " enters a unit that stays, through a single inlet or through the feeds of a"
                        f" {' or '.join(sorted(FEED_COLLECTION_TYPES))}): a new reading of the"
                        " drawing or a changed case"
                    ),
                    "candidates": [],
                }
                for i in bare
            ],
            inputs=inputs,
            fold=fold,
        )
        path = out_dir / QUESTIONS_FILE
        write_json_atomic(path, record_file)
        return BasisResult(EXIT["named_stop"], run_id, path, STOP_NO_TEAR, None)

    column = columns[0]
    # the condenser type comes first: the tray section of a count that the user gives needs it
    partial = str(seam.condenser_type(record.build, column, sheet.answers)) == "partial"
    try:
        copied = copy_from_sheet(sheet, record, column, seam, partial)
    except SheetStop as stop:  # R28: a value of the sheet that the user can change
        record_file = _questions_file(
            run_id=run_id,
            stop=stop.name,
            message=stop.message,
            questions=stop.questions,
            inputs=inputs,
            fold=fold,
        )
        path = out_dir / QUESTIONS_FILE
        write_json_atomic(path, record_file)
        return BasisResult(EXIT["named_stop"], run_id, path, stop.name, None)
    required_base = sheet_species(sheet)
    asks = asks_for(record, copied, column)
    plan = Plan(
        record=record,
        sheet=sheet,
        seam=seam,
        copied=copied,
        asks=asks,
        required=tuple(required_base),
        partial=partial,
        inputs=inputs,
    )
    retrievals, budget = None, BASIS_BUDGET_S
    if cards_on(ctx, AGENT):  # step 1: the retrieval right before the call, for the parts asked
        start = wall_clock()
        queries, parts = card_queries(asks, record.types[column])
        # ONE try (amendment 126; the readers' b_step1-1): the card lines, PlanCards with the ids,
        # card_inputs, the plan, the user prompt and the schema. The card lines are read first, so
        # that a file held out (section 6, item 6) asks no retrieval; retrieve_cards never raises.
        retrieval = None
        try:
            system = system_prompt(cards=True)
            retrieval = retrieve_cards(ctx, AGENT, queries)
            plan, user, schema, retrievals = _on_call(plan, retrieval, _shown_cards(retrieval, parts))
        except Exception as error:  # noqa: BLE001 - a retrieval never fails a run
            failed = failed_retrieval(error, len(queries), retrieval)  # keeps a returned retrieval's seqs
            system = with_card_lines_where_read(INSTRUCTIONS.read_text(encoding="utf-8"), CARD_INSTRUCTIONS)
            plan, user, schema, retrievals = _on_call(plan, failed, PlanCards(failed, (), ()))
        inputs = plan.inputs
        budget -= wall_clock() - start  # the retrieval's time comes out of the call's budget
    else:
        system, user, schema = system_prompt(), user_prompt(plan), answer_schema(plan)
    outcome = run_agent(
        agent=AGENT,
        ctx=ctx,
        system_prompt=system,
        user_prompt=user,
        schema=schema,
        schema_name=SCHEMA_NAME,
        validate=lambda parsed: check_answer(parsed, plan),
        fallback=lambda reason: None,  # no fallback in code (STRUCTURE.md 4.3 and 5)
        budget_s=budget,
        retrievals=retrievals,  # only when the agent is on
    )
    if outcome.source != "llm":
        last = list(outcome.errors[-1]) if outcome.errors else []
        record_file = _questions_file(
            run_id=run_id,
            stop=STOP_AGENT,
            message=(
                f"the basis agent gave no accepted answer ({outcome.fallback_reason}, after"
                f" {outcome.tries} tries); the stage has no fallback in code"
            ),
            questions=open_questions(plan),
            inputs=inputs,
            fold=fold,
            call_id=outcome.call_id,
            fallback_reason=outcome.fallback_reason,
            problems=last,
        )
        path = out_dir / QUESTIONS_FILE
        write_json_atomic(path, record_file)
        return BasisResult(EXIT["named_stop"], run_id, path, STOP_AGENT, outcome)

    if isinstance(outcome.value, ReactorForms):  # amendment 22, 22.9, item 2: after the call
        record_file = _questions_file(
            run_id=run_id,
            stop=STOP_REACTOR_FORM,
            message=outcome.value.message,
            questions=[dict(q) for q in outcome.value.questions],
            inputs=inputs,
            fold=fold,
            call_id=outcome.call_id,
            problems=outcome.value.problems,
        )
        path = out_dir / QUESTIONS_FILE
        write_json_atomic(path, record_file)
        return BasisResult(EXIT["named_stop"], run_id, path, STOP_REACTOR_FORM, outcome)

    path = out_dir / BLOCK_FILE
    write_json_atomic(path, finalize(outcome.value, outcome.call_id))
    return BasisResult(EXIT["ok"], run_id, path, None, outcome)


def main(
    argv: Sequence[str] | None = None,
    *,
    seam: Seam | None = None,
    call: Callable[..., Any] | None = None,
    handbook: Callable[..., Any] | None = None,
) -> int:
    """The stage's command. ``seam``, ``call`` (a fake model) and ``handbook`` (a stand-in
    retrieval) are for tests only."""
    parser = argparse.ArgumentParser(
        prog="python -m sketch2sim.optim.agents.basis_agent",
        description="Stage basis: the basis agent completes the simulation basis (STRUCTURE.md 4.3).",
    )
    parser.add_argument("--run-folder", required=True, type=Path)
    parser.add_argument("--answers", required=True, type=Path)
    parser.add_argument("--reactions", type=Path, default=None)
    parser.add_argument(
        "--live-llm",
        action="store_true",
        help="call the model (the harness also needs S2S_OPTIM_LIVE_LLM=1)",
    )
    parser.add_argument(
        "--cards",
        type=lambda text: card_switch(text, (AGENT,)),
        default=frozenset(),
        metavar="AGENTS",
        help=(
            "the agents whose handbook cards are on, comma-separated; this command takes only"
            f" '{AGENT}' (briefs/HANDBOOK_RAG_2026-12-04.md, section 4); left out: none"
        ),
    )
    args = parser.parse_args(argv)
    if args.cards and AGENT not in WIRED_CARD_AGENTS:  # refused, never ignored (amendment 126)
        print(
            f"basis: refused input: --cards {AGENT}: the basis agent's handbook cards are not wired in this"
            " build (_harness.WIRED_CARD_AGENTS; step 1 of briefs/HANDBOOK_RAG_2026-12-04.md)",
            file=sys.stderr,
        )
        return EXIT["refused"]
    ctx = AgentContext(
        log_dir=args.run_folder / "agents", live=args.live_llm, call=call, cards=args.cards, handbook=handbook
    )
    try:
        result = run_basis(
            args.run_folder,
            args.answers,
            args.reactions,
            ctx=ctx,
            seam=seam if seam is not None else load_seam(),
        )
    except BasisInputError as error:
        print(f"basis: refused input: {error}", file=sys.stderr)
        return EXIT["refused"]
    except Exception as error:  # an error of this code or of the seam
        traceback.print_exc()
        print(f"basis: error: {type(error).__name__}: {_short(error)}", file=sys.stderr)
        return EXIT["error"]
    outcome = result.outcome
    print(
        f"basis: run {result.run_id}: exit {result.exit_code}"
        + (f", named stop {result.stop}" if result.stop else ", block written")
        + (
            f"; call {outcome.call_id}: source {outcome.source}, tries {outcome.tries}"
            + (f", fallback {outcome.fallback_reason}" if outcome.fallback_reason else "")
            if outcome is not None
            else "; no call"
        )
    )
    print(f"basis: wrote {result.path}")
    if not (args.run_folder / FORK_INPUT).is_file():
        print("basis: fork/fork_input.json is absent: its hash is null; this run is bench only")
    return result.exit_code


if __name__ == "__main__":
    raise SystemExit(main())
