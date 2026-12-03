"""Stand-in tests of two named stops before HYSYS (B-S1's helper, task H9; amendment 21A,
section "REVIEW_C", items 20 and 22: the findings R24 and R26).

R24, the stop ``fork_skipped`` of stage d0. The fork's script leaves a listed stream
unconnected with its call ``skip(unit_key, stream_key, reason)``, which
``d0_driver.read_fork_build`` reads into ``ForkBuild.skips``; D0 would build the case
without that connection. ``d0_driver.d0_arguments`` raises ``ForkSkipped`` (a
``D0DriverStop`` with the code ``fork_skipped``) when the folded build's ``skips`` is not
empty: after the fold and the check of a drawn reflux return, before every other check.
It asks one question per distinct skip, in the order of ``skips``; a pair skipped again
for another reason takes a count in its id (B-S1's change after the review of its code).

R26, the stop ``no_template`` of stage loop. ``stage.stop_on_other_order`` raises the
``LoopStop`` ``no_template``, after its stops ``long_order`` and ``reaction_part``, when a
unit of D0's record (``structure_operations``) has a type that is no key of
``templates.TEMPLATES`` other than ``feed``, no member of ``stage.PLUG_FLOW_TYPES`` and not
``recycle``. It asks one question per such unit, sorted by the unit's name.

The interface is B-S1's (its message of 2 Dec, 22:58 UTC), and these tests come before its
code: at 877380f each fails at its own assertion. A name the code does not have yet is read
with ``getattr``, and a stop that is not raised gives None (:func:`_stop_of`), so that no
test stops at collection or on an exception of its own.

Neutral ids only. Stage d0's builds are the stand-in shapes of ``test_spec_loop_reflux_fold``
(column Q1, tee Q2, ...; streams W1, ...; HYSYS names U1, ... and N1, ...), and stage d0
runs as ``test_spec_loop_fold_wiring.run_stage_d0`` drives it. Stage loop runs on the
neutral case of ``test_spec_loop_general_case`` (the heater N-Q2 and the column N-Q1), with
D0's record edited as ``test_spec_loop_stage.test_a_d0_record_with_a_recycle_stops_before_hysys``
edits it. No HYSYS, no model call.
"""

from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import pytest

from sketch2sim.optim.completion_run import ForkIR
from sketch2sim.optim.spec_loop import __main__ as command
from sketch2sim.optim.spec_loop import d0_driver, stage, templates

from .standin_fork_build import no_real_hysys  # noqa: F401 - the autouse guard
from .test_spec_loop_fold_wiring import (
    FoldSession,
    fold_folders,
    fork_files,
    fork_run,
    run_stage_d0,
)
from .test_spec_loop_general_case import neutral_chain
from .test_spec_loop_reflux_fold import basis_of, record, sheet_of

# -- the helpers ------------------------------------------------------------------------------


def _stop_of(call):
    """The named stop that ``call()`` raises, else None."""
    try:
        call()
    except d0_driver.D0DriverStop as stop:
        return stop
    return None


def _code(stop) -> str | None:
    return None if stop is None else stop.code


def _without_asked(questions) -> list[dict]:
    """The questions without their ``asked``, whose text the interface leaves free, after
    a check that each asks in words."""
    for question in questions:
        asked = question.get("asked")
        assert isinstance(asked, str) and asked.strip(), question
    return [{k: v for k, v in q.items() if k != "asked"} for q in questions]


def _arguments(build, view, topology, *, sheet=None, ir=True):
    """``d0_arguments`` as stage d0 calls it: with the fork's step 7 and step 9, so the
    fold comes first (without them when ``ir`` is False); a basis block with no energy
    unit, no utility (dT_min as the fold-wiring tests give it; no build here reaches the
    utility rule)."""
    return d0_driver.d0_arguments(
        build,
        sheet_of() if sheet is None else sheet,
        basis=basis_of([]),
        utilities={},
        dT_min=10.0,
        ir=ForkIR(view, topology, {}) if ir else None,
    )


# -- R24: the fork's skips --------------------------------------------------------------------

SKIP_LINES = (
    "add_unit('Q7', 'U7', TYPES['valveop'])",
    "add_stream('W9', 'N9')",
    "skip('Q8', 'W9', 'no free vessel port')",
    "skip('Q7', 'W8', 'single-port unit, no free port')",
    "skip('Q7', 'W9', 'single-port unit, no free port')",
)
"""Lines added to a stand-in shape's script: a valve Q7 (U7) and a stream W9 (N9) that no
call connects, then three skips in this order. The first names a key that is no unit of
the build (Q8), the second a stream that the build does not declare (W8). The reasons are
two of the fork template's own (``SKIP_REASONS`` in
``sketch2sim/instructions/hysys_template_base.py``)."""

SKIPS = [
    ("Q8", "W9", "no free vessel port"),
    ("Q7", "W8", "single-port unit, no free port"),
    ("Q7", "W9", "single-port unit, no free port"),
]
"""``ForkBuild.skips`` of a build read with :data:`SKIP_LINES`."""

SKIP_QUESTIONS = [
    {
        "id": "q_skip_Q8_W9",
        "about": "Q8",
        "unit": "Q8",
        "unit_name": None,  # Q8 is no unit of the build
        "stream": "W9",
        "stream_name": "N9",
        "reason": "no free vessel port",
    },
    {
        "id": "q_skip_Q7_W8",
        "about": "Q7",
        "unit": "Q7",
        "unit_name": "U7",
        "stream": "W8",
        "stream_name": None,  # the build declares no stream W8
        "reason": "single-port unit, no free port",
    },
    {
        "id": "q_skip_Q7_W9",
        "about": "Q7",
        "unit": "Q7",
        "unit_name": "U7",
        "stream": "W9",
        "stream_name": "N9",
        "reason": "single-port unit, no free port",
    },
]
"""The questions of :data:`SKIPS`, in the skips' order (not sorted: Q8 comes first), each
without its ``asked``."""


def test_a_skip_in_the_forks_build_is_the_named_stop_fork_skipped(tmp_path):
    """Rule (R24): a build with skips stops ``fork_skipped`` in ``d0_arguments``
    (``ForkSkipped``, a ``D0DriverStop``), with one question per skip in the skips' order
    and a message that names each skip. The build is the plain shape (a tee directly after
    the column's distillate returns W4 to stage 1), whose return the fold takes: the stop
    comes on the folded build."""
    spec, build, view, topology = record(tmp_path, SKIP_LINES)
    assert build.skips == SKIPS
    stop = _stop_of(lambda: _arguments(build, view, topology))
    assert _code(stop) == "fork_skipped"
    kind = getattr(d0_driver, "ForkSkipped", None)
    assert isinstance(kind, type) and issubclass(kind, d0_driver.D0DriverStop)
    assert kind.code == "fork_skipped" and isinstance(stop, kind)
    assert _without_asked(stop.questions) == SKIP_QUESTIONS
    message = str(stop)
    for unit, stream in (("Q8", "W9"), ("Q7", "W8"), ("Q7", "W9")):
        assert unit in message and stream in message, (unit, stream, message)


def test_without_skips_d0_arguments_go_on_as_before(tmp_path):
    """Rule (R24): an empty ``skips`` changes nothing. The same build with its skips taken
    out gives D0's arguments, with the fold of its return W4; with them, it stops."""
    spec, build, view, topology = record(tmp_path, SKIP_LINES)
    arguments = _arguments(dataclasses.replace(build, skips=[]), view, topology)
    assert isinstance(arguments, d0_driver.D0Arguments)
    (fold,) = arguments.fold.folds
    assert (fold.column, fold.tee, fold.returned) == ("Q1", "Q2", "W4")
    assert _code(_stop_of(lambda: _arguments(build, view, topology))) == "fork_skipped"


def test_a_repeated_skip_is_asked_once_and_no_two_questions_share_an_id(tmp_path):
    """Rule (R24; the review of B-S1's code, note 3): the fork's ``skip()`` keeps every
    call, so a script may skip one pair (unit, stream) twice. The same skip repeated is
    asked once, and the pair skipped again for another reason takes a count in its id;
    ``skips`` itself keeps every call. (B-S1's test, added with the code.)"""
    again = (
        "skip('Q7', 'W9', 'single-port unit, no free port')",
        "skip('Q7', 'W9', 'no free vessel port')",
    )
    spec, build, view, topology = record(tmp_path, (*SKIP_LINES, *again))
    assert build.skips == [
        *SKIPS,
        ("Q7", "W9", "single-port unit, no free port"),
        ("Q7", "W9", "no free vessel port"),
    ]
    stop = _stop_of(lambda: _arguments(build, view, topology))
    assert _code(stop) == "fork_skipped"
    questions = _without_asked(stop.questions)
    assert questions == [
        *SKIP_QUESTIONS,
        {**SKIP_QUESTIONS[2], "id": "q_skip_Q7_W9_2", "reason": "no free vessel port"},
    ]
    assert len({q["id"] for q in questions}) == len(questions)


LATER_CHECKS = [
    pytest.param(
        ("add_unit('Q6', 'U6', ['gibbsreactorop'])",),
        "W5",
        "unsupported_unit",  # a reactor type, and the block substitutes nothing
        id="unsupported_unit",
    ),
    pytest.param(
        ("add_unit('Q6', 'U6', TYPES['distillation'])",),
        "W5",
        "too_many_columns",  # Q1 and Q6
        id="too_many_columns",
    ),
    pytest.param(
        ("add_unit('Q6', 'U6', TYPES['heaterop'])",),
        "W5",
        "energy_units_differ",  # a heater, and the block gives no energy unit
        id="energy_units_differ",
    ),
    pytest.param(
        ("connect_column_feed('Q1', 'W9', stage=3)",),
        "W5",
        "two_column_feeds",  # W1 and W9 (W4 folded)
        id="two_column_feeds",
    ),
    pytest.param(
        (),
        "W8",
        "untraced_product",  # the sheet's product names no stream of the build
        id="untraced_product",
    ),
]


@pytest.mark.parametrize(("lines", "product", "code"), LATER_CHECKS)
def test_fork_skipped_comes_before_every_later_check(tmp_path, lines, product, code):
    """Rule (R24, precedence): the stop comes before every check after the fold's,
    ``unsupported_unit`` and ``too_many_columns`` among them. Without its skips, each
    build stops at its check (the control); with them, ``fork_skipped``."""
    spec, build, view, topology = record(tmp_path, (*SKIP_LINES, *lines))
    sheet = sheet_of(product)
    control = _stop_of(
        lambda: _arguments(
            dataclasses.replace(build, skips=[]), view, topology, sheet=sheet
        )
    )
    assert _code(control) == code
    stop = _stop_of(lambda: _arguments(build, view, topology, sheet=sheet))
    assert _code(stop) == "fork_skipped"
    assert _without_asked(stop.questions) == SKIP_QUESTIONS


RETURNS_KEPT = [
    pytest.param(
        {"way": ("heaterop",)},
        (),
        True,
        "unit_on_the_way",
        id="a_heater_on_the_way",
    ),
    pytest.param(
        {},
        ("skip('Q2', 'W4', 'no free vessel port')",),
        True,
        "not_in_ir",  # the fold reads a skip of the returned stream so
        id="a_skip_of_the_returned_stream",
    ),
    pytest.param(
        {},
        (),
        False,
        None,  # the check of a return left in the build: its questions name no reason
        id="no_fold_without_step_7_and_step_9",
    ),
]


@pytest.mark.parametrize(("options", "lines", "ir", "reason"), RETURNS_KEPT)
def test_a_return_the_fold_does_not_take_keeps_its_own_stop(
    tmp_path, options, lines, ir, reason
):
    """Rule (R24, precedence): a build whose only drawn reflux return the fold does not
    take stops with that return's stop, ``drawn_reflux_return``, not ``fork_skipped``,
    though it holds skips: the fold's own stop (a heater on the way; a skip of the
    returned stream), or, given no step 7 and step 9, the check of a return left in the
    build. The plain shape with the same skips and with its step 7 and step 9, whose
    return the fold takes, stops ``fork_skipped``."""
    kept = tmp_path / "kept"
    kept.mkdir()
    spec, build, view, topology = record(kept, (*SKIP_LINES, *lines), **options)
    stop = _stop_of(lambda: _arguments(build, view, topology, ir=ir))
    assert isinstance(stop, d0_driver.DrawnRefluxReturn), stop
    assert stop.code == "drawn_reflux_return"
    if reason is not None:
        assert [q["reason"] for q in stop.questions] == [reason]
    taken = tmp_path / "taken"
    taken.mkdir()
    spec, build, view, topology = record(taken, SKIP_LINES)
    assert _code(_stop_of(lambda: _arguments(build, view, topology))) == "fork_skipped"


def test_stage_d0_stops_fork_skipped_before_the_fold_folder_and_hysys(
    tmp_path, monkeypatch
):
    """Rule (R24, through the command): stage d0 on a fork record with skips ends with the
    exit ``named_stop`` (6) and ``questions.json`` with the stop ``fork_skipped`` and the
    skips' questions; HYSYS does not start, no ``fork/outputs/fold_*`` folder is written
    and the fork's files stay as they were. The control: the same record without its
    skips is folded on HYSYS (the session starts and the fold folder is written)."""
    control, _, _ = fork_run(tmp_path / "control", SKIP_LINES[:2])
    session = FoldSession()
    code, calls = run_stage_d0(control, monkeypatch, session)
    assert code == command.EXIT["ok"]
    assert session.events[0] == "start" and len(calls) == 1
    assert len(fold_folders(control)) == 1

    folder, spec, build = fork_run(tmp_path / "skips", SKIP_LINES)
    before = fork_files(folder)
    session = FoldSession()
    code, calls = run_stage_d0(folder, monkeypatch, session)
    assert code == command.EXIT["named_stop"] == 6
    questions = json.loads((Path(folder.path) / "questions.json").read_text("utf-8"))
    assert questions["stop"] == "fork_skipped"
    assert _without_asked(questions["questions"]) == SKIP_QUESTIONS
    assert session.events == [] and calls == []  # no session start, no D0
    assert fold_folders(folder) == []
    assert fork_files(folder) == before


# -- R26: a unit without a template ------------------------------------------------------------

TEMPLATED = (
    "compressor",
    "coolerop",
    "distillation",
    "flashtank",
    "heaterop",
    "mixerop",
    "pumpop",
    "tankop",
    "teeop",
    "valveop",
)
"""The keys of ``templates.TEMPLATES`` other than ``feed``, at 877380f, written out."""


def _ops(*pairs) -> dict:
    """``structure_operations`` of (unit name, type) pairs, in this order."""
    return {name: {"type": type_, "ports": {}} for name, type_ in pairs}


def test_a_unit_without_a_template_is_the_named_stop_no_template():
    """Rule (R26): a unit of D0's record whose type has no template stops ``no_template``
    (a ``LoopStop``), with one question per such unit, sorted by the unit's name, and a
    message that names the units and their types in that order. The record lists U4
    before U3; the expander and the heat exchanger have no template."""
    d0_record = {
        "recycles": [],
        "structure_operations": _ops(
            ("U4", "expandop"),
            ("U1", "distillation"),
            ("U3", "heatexop"),
            ("U2", "heaterop"),
        ),
    }
    stop = _stop_of(lambda: stage.stop_on_other_order(d0_record))
    assert _code(stop) == "no_template"
    assert isinstance(stop, stage.LoopStop)
    assert _without_asked(stop.questions) == [
        {"id": "q_template_U3", "about": "U3", "type": "heatexop"},
        {"id": "q_template_U4", "about": "U4", "type": "expandop"},
    ]
    message = str(stop)
    for word in ("U3", "U4", "heatexop", "expandop"):
        assert word in message, (word, message)
    assert message.index("U3") < message.index("U4")
    assert message.index("heatexop") < message.index("expandop")


def test_long_order_then_reaction_part_then_no_template():
    """Rule (R26, precedence): ``long_order`` first, then ``reaction_part``, then
    ``no_template``. Each record below is the one before less the cause of its stop."""
    ops = _ops(("U1", "distillation"), ("U2", "pfreactorop"), ("U3", "expandop"))
    every = {"recycles": [{"name": "U4"}], "structure_operations": ops}
    assert _code(_stop_of(lambda: stage.stop_on_other_order(every))) == "long_order"
    no_recycle = {"recycles": [], "structure_operations": ops}
    assert (
        _code(_stop_of(lambda: stage.stop_on_other_order(no_recycle)))
        == "reaction_part"
    )
    no_bed = {
        "recycles": [],
        "structure_operations": _ops(("U1", "distillation"), ("U3", "expandop")),
    }
    assert _code(_stop_of(lambda: stage.stop_on_other_order(no_bed))) == "no_template"


@pytest.mark.parametrize("type_", ["expandop", "heatexop", "feed"])
def test_a_record_whose_units_all_have_templates_passes(type_):
    """Rule (R26): a record whose units are all of a templated type (each key of
    ``templates.TEMPLATES`` but ``feed``) or a Recycle passes as today; one unit more of a
    type without a template stops ``no_template``. ``feed`` is a key of the templates and
    no unit's type: a unit of that type stops too."""
    assert set(TEMPLATED) <= set(templates.TEMPLATES) - {"feed"}
    pairs = [(f"U{i}", type_name) for i, type_name in enumerate(TEMPLATED, start=1)]
    d0_record = {
        "recycles": [],
        "structure_operations": _ops(*pairs, ("U11", "recycle")),
    }
    assert _stop_of(lambda: stage.stop_on_other_order(d0_record)) is None
    d0_record["structure_operations"].update(_ops(("U12", type_)))
    stop = _stop_of(lambda: stage.stop_on_other_order(d0_record))
    assert _code(stop) == "no_template"
    assert _without_asked(stop.questions) == [
        {"id": "q_template_U12", "about": "U12", "type": type_}
    ]


def test_stage_loop_stops_no_template_before_hysys(tmp_path):
    """Rule (R26, through the command): stage loop on a D0 record that holds a unit without
    a template ends with the exit ``named_stop`` (6) before HYSYS (no session, no
    ``work.hsc``) and ``questions.json`` with the stop ``no_template`` and that unit's
    question. The neutral case's own units, a heater and a column, have templates."""
    chain = neutral_chain(tmp_path)
    d0_record = json.loads(chain.record_path.read_text(encoding="utf-8"))
    types = {name: op["type"] for name, op in d0_record["structure_operations"].items()}
    assert types == {"N-Q2": "heaterop", "N-Q1": "distillation"}
    d0_record["structure_operations"]["N-Q9"] = {"type": "expandop", "ports": {}}
    chain.record_path.write_text(json.dumps(d0_record), encoding="utf-8")
    sessions: list = []
    factory = chain.hooks.loop["session_factory"]
    chain.hooks.loop["session_factory"] = lambda log: (
        sessions.append(log) or factory(log)
    )
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert code == command.EXIT["named_stop"] == 6
    stop = json.loads((chain.folder / "questions.json").read_text(encoding="utf-8"))
    assert stop["stage"] == "loop" and stop["stop"] == "no_template"
    assert _without_asked(stop["questions"]) == [
        {"id": "q_template_N-Q9", "about": "N-Q9", "type": "expandop"}
    ]
    assert sessions == []
    assert not list((chain.folder / "loop").glob("*/work.hsc"))
