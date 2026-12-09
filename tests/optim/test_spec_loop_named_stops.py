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


def _stop_of(call):
    try:
        call()
    except d0_driver.D0DriverStop as stop:
        return stop
    return None


def _code(stop) -> str | None:
    return None if stop is None else stop.code


def _without_asked(questions) -> list[dict]:
    for question in questions:
        asked = question.get("asked")
        assert isinstance(asked, str) and asked.strip(), question
    return [{k: v for k, v in q.items() if k != "asked"} for q in questions]


def _arguments(build, view, topology, *, sheet=None, ir=True):
    return d0_driver.d0_arguments(
        build,
        sheet_of() if sheet is None else sheet,
        basis=basis_of([]),
        utilities={},
        dT_min=10.0,
        ir=ForkIR(view, topology, {}) if ir else None,
    )


SKIP_LINES = (
    "add_unit('Q7', 'U7', TYPES['valveop'])",
    "add_stream('W9', 'N9')",
    "skip('Q8', 'W9', 'no free vessel port')",
    "skip('Q7', 'W8', 'single-port unit, no free port')",
    "skip('Q7', 'W9', 'single-port unit, no free port')",
)

SKIPS = [
    ("Q8", "W9", "no free vessel port"),
    ("Q7", "W8", "single-port unit, no free port"),
    ("Q7", "W9", "single-port unit, no free port"),
]

SKIP_QUESTIONS = [
    {
        "id": "q_skip_Q8_W9",
        "about": "Q8",
        "unit": "Q8",
        "unit_name": None,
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
        "stream_name": None,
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


def test_a_skip_in_the_forks_build_is_the_named_stop_fork_skipped(tmp_path):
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
    spec, build, view, topology = record(tmp_path, SKIP_LINES)
    arguments = _arguments(dataclasses.replace(build, skips=[]), view, topology)
    assert isinstance(arguments, d0_driver.D0Arguments)
    (fold,) = arguments.fold.folds
    assert (fold.column, fold.tee, fold.returned) == ("Q1", "Q2", "W4")
    assert _code(_stop_of(lambda: _arguments(build, view, topology))) == "fork_skipped"


def test_a_repeated_skip_is_asked_once_and_no_two_questions_share_an_id(tmp_path):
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
        "unsupported_unit",
        id="unsupported_unit",
    ),
    pytest.param(
        ("add_unit('Q6', 'U6', TYPES['distillation'])",),
        "W5",
        "too_many_columns",
        id="too_many_columns",
    ),
    pytest.param(
        ("add_unit('Q6', 'U6', TYPES['heaterop'])",),
        "W5",
        "energy_units_differ",
        id="energy_units_differ",
    ),
    pytest.param(
        ("connect_column_feed('Q1', 'W9', stage=3)",),
        "W5",
        "two_column_feeds",
        id="two_column_feeds",
    ),
    pytest.param(
        (),
        "W8",
        "untraced_product",
        id="untraced_product",
    ),
]


@pytest.mark.parametrize(("lines", "product", "code"), LATER_CHECKS)
def test_fork_skipped_comes_before_every_later_check(tmp_path, lines, product, code):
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
        "not_in_ir",
        id="a_skip_of_the_returned_stream",
    ),
    pytest.param(
        {},
        (),
        False,
        None,
        id="no_fold_without_step_7_and_step_9",
    ),
]


@pytest.mark.parametrize(("options", "lines", "ir", "reason"), RETURNS_KEPT)
def test_a_return_the_fold_does_not_take_keeps_its_own_stop(
    tmp_path, options, lines, ir, reason
):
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
    assert session.events == [] and calls == []
    assert fold_folders(folder) == []
    assert fork_files(folder) == before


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


def _ops(*pairs) -> dict:
    return {name: {"type": type_, "ports": {}} for name, type_ in pairs}


def test_a_unit_without_a_template_is_the_named_stop_no_template():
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
