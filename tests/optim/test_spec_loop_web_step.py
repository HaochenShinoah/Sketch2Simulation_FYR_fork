"""Stand-in tests of an open-book run's web step in ``spec_loop --stage loop`` (the
flag ``--web`` with ``--web-block-case PATH``; amendment 22, 22.6, B-S1's line;
amendment 30, 30.7, item 4 (e); ``STRUCTURE.md`` section 9).

The rules shown:

- **The flags.** ``--web`` needs ``--web-block-case`` (the case part of the web block
  list), the case part needs ``--web``, and ``--web`` needs ``--agents on`` (the
  builder's two calls) and stage ``loop`` (or ``all``). Each is refused before the run
  folder, as C-R's ``run_case.py`` refuses the first two.
- **The wrapper.** The command builds C-R's web wrapper over the run folder with both
  parts of the block list (the general part is the wrapper's own default,
  ``web_block_general.txt``; the case part is ``--web-block-case``) before the marker
  and before any stage; a part the wrapper refuses refuses the command. The case part's
  SHA-256 goes into ``command.jsonl``.
- **The web step.** After the fill and before round 0's write: the plan (one
  ``builder`` call), the searches and fetches through the wrapper, and the values call
  (one ``builder`` call). Its open slots are round 0's slots of one number that the
  fill left open or filled with the model's own estimate (origin ``llm``); a kept value
  that passes the door's own check takes that slot's place in round 0, with origin
  ``web``, the page's SHA-256 as its ``ref``, by ``builder`` under the values call's
  id. Both calls count among the build run's calls.
- **gather.** A page that the block list refuses (``PageBlocked``) is no page fetched:
  the next hit is asked. Only the addresses that a search returned are fetched.

Made-up names, addresses, pages and numbers (the neutral case of
``test_spec_loop_general_case.py``); no HYSYS, no model call, no network. Where the
tree holds C-R's ``web_wrapper.py`` (a build), three tests also run against it;
elsewhere they are skipped.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from sketch2sim.optim.spec_loop import __main__ as command
from sketch2sim.optim.spec_loop import stage
from sketch2sim.optim.spec_loop import web_values as wv
from sketch2sim.optim.spec_loop.values_agent import SlotInstance

from . import test_spec_loop_command as command_tests
from .standin_fork_build import no_real_hysys  # noqa: F401 - the autouse guard
from .test_spec_loop_general_case import CONDENSER_GOAL_C, neutral_chain
from .test_spec_loop_web_values import StandInWrapper, WebError

setup = command_tests.setup
"""The fixture of ``test_spec_loop_command.py``: the hooks of stages fork and d0, and a
run folder that holds nothing yet."""

WRAPPER = "sketch2sim.optim.web_wrapper"
CASE_PART = "# s2s-web-block-1 case\nnone\n"
"""A case part of the block list in the format ``s2s-web-block-1``: a case with no
published source holds the single entry ``none``."""

# -- the neutral case's web step: made up ----------------------------------------------

SLOT = "Q2:pressure_drop"
"""The heater's pressure drop: a DEFAULT row's in the fallback; here the model's own
estimate, which the web step may replace."""
ESTIMATE = 20.0
CONDENSER = "Q1:condenser_temperature"
QUERY = "heater pressure drop in service"
URL = "https://example.org/heater-drop"
PAGE = (
    b"<html><body><p>For this service the heater's pressure drop is 35 kPa at full"
    b" flow.</p></body></html>"
)
FAR_PAGE = (
    b"<html><body><p>A test rig reached a pressure drop of 60000 kPa once.</p>"
    b"</body></html>"
)


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class Harness:
    """B-S2's ``run_agent`` as a stand-in, by the call's schema. The reader reads
    nothing. The fill gives the fallback's values, with the slots of ``estimates`` as
    the model's own (origin ``llm``, with a reason). The plan and the values call give
    their scripted answers; a free round's builder stops. Each answer goes through the
    call's own ``validate``, as the harness does; a call whose answer it refuses falls
    back."""

    def __init__(self, *, estimates, searches=(), answers=()):
        self.estimates = dict(estimates)
        self.searches, self.answers = list(searches), list(answers)
        self.calls: list[dict] = []

    def __call__(self, *, agent, schema_name, validate, fallback, **kwargs):
        call_id = f"{agent}-{len(self.calls) + 1}"
        self.calls.append(
            {
                "agent": agent,
                "schema": schema_name,
                "prompt": kwargs.get("user_prompt"),
                "call_id": call_id,
            }
        )
        if schema_name == "drawing_values":
            answer = {"values": []}
        elif schema_name == "slot_values":
            items = [
                {
                    "slot_id": p.slot,
                    "value": p.value,
                    "unit": p.unit,
                    "source": p.source,
                    "ref": p.ref,
                    "reason": "from the answer sheet or defaults.csv",
                }
                for p in fallback("scripted")
                if p.slot not in self.estimates
            ]
            items += [
                {
                    "slot_id": slot,
                    "value": value,
                    "unit": unit,
                    "source": "llm",
                    "ref": "",
                    "reason": "a made-up estimate",
                }
                for slot, (value, unit) in self.estimates.items()
            ]
            answer = {"proposals": items}
        elif schema_name == "web_searches":
            answer = {"searches": self.searches}
        elif schema_name == "web_values":
            answer = {"answers": self.answers}
        else:  # a free round's builder
            answer = {**command_tests_stop()}
        value, problems = validate(answer)
        if problems:
            return SimpleNamespace(
                agent=agent,
                call_id=call_id,
                value=fallback("rejected"),
                source="fallback",
                fallback_reason="rejected",
                tries=1,
                errors=(problems,),
            )
        return SimpleNamespace(
            agent=agent,
            call_id=call_id,
            value=value,
            source="llm",
            fallback_reason=None,
            tries=1,
            errors=(),
        )

    def schemas(self) -> list[str]:
        return [c["schema"] for c in self.calls]

    def call_of(self, schema: str) -> dict:
        (call,) = [c for c in self.calls if c["schema"] == schema]
        return call


def command_tests_stop() -> dict:
    """A free round's ``stop``, as the stage test's stand-in builder gives it."""
    return {
        "action": "stop",
        "reason": "the stand-in's builder stops",
        "expect": "nothing",
        "proposals": [],
        "step": None,
        "params": [],
        "checkpoint": None,
        "object": None,
        "value": None,
    }


def _answer(value, page: bytes, quote: str) -> dict:
    return {
        "slot_id": SLOT,
        "value": value,
        "values": None,
        "unit": "kPa",
        "ref": _sha(page),
        "quote": quote,
        "reason": "the page prints the heater's drop",
    }


def _case_part(tmp_path: Path, text: str = CASE_PART) -> Path:
    path = tmp_path / "web_block_case.txt"
    path.write_text(text, encoding="utf-8")
    return path


def _jsonl(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]


def _events(folder: Path, name: str) -> list[dict]:
    path = folder / "spec_loop_log.jsonl"
    if not path.is_file():
        return []
    return [e for e in _jsonl(path) if e["event"] == name]


def _maker(made: list, marker: Path, *, results=None, pages=None):
    """A stand-in of C-R's ``WebWrapper`` class, called as the command calls it: it
    records the run folder, the case part and whether the marker stood at the call."""

    def make(run_folder, *, block_case):
        made.append(
            {
                "run_folder": Path(run_folder),
                "block_case": Path(block_case),
                "marker": marker.exists(),
            }
        )
        return StandInWrapper(
            Path(run_folder),
            results=results if results is not None else {QUERY: (URL,)},
            web=pages if pages is not None else {URL: (PAGE, "text/html")},
        )

    return make


# -- the flags -------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("flags", "said"),
    [
        (["--web"], "--web needs --web-block-case"),
        (["--web-block-case", "PART"], "it goes with --web only"),
        (["--web", "--web-block-case", "PART", "--agents", "off"], "--agents on"),
    ],
    ids=["web_without_case_part", "case_part_without_web", "web_without_agents"],
)
def test_the_web_flags_are_refused_without_their_partners(setup, capsys, flags, said):
    """Rule (22.6): ``--web`` without a case part is refused, as is a case part without
    ``--web``; ``--web`` needs the builder (``--agents on``). Before the run folder: no
    marker, no record."""
    tmp_path, hooks, world, folder, marker, argv = setup
    part = str(_case_part(tmp_path))
    flags = [part if f == "PART" else f for f in flags]
    if "--agents" not in flags:
        flags += ["--agents", "on"]
    made: list = []
    hooks.web_wrapper = _maker(made, marker)

    code = command.main([*argv, "--stage", "loop", *flags], hooks=hooks)

    assert code == command.EXIT["refused"]
    assert said in capsys.readouterr().err
    assert not marker.exists() and not made
    assert not (folder / "command.jsonl").exists()


@pytest.mark.parametrize("stage_name", ["fork", "d0"])
def test_web_is_refused_outside_stage_loop(setup, capsys, stage_name):
    """Rule: the web step is stage ``loop``'s; ``--web`` with stage ``fork`` or ``d0``
    is refused before the run folder (``all`` holds ``loop`` and is taken)."""
    tmp_path, hooks, world, folder, marker, argv = setup
    part = str(_case_part(tmp_path))
    made: list = []
    hooks.web_wrapper = _maker(made, marker)
    flags = ["--agents", "on", "--web", "--web-block-case", part]

    code = command.main([*argv, "--stage", stage_name, *flags], hooks=hooks)

    assert code == command.EXIT["refused"]
    assert "stage loop" in capsys.readouterr().err
    assert not marker.exists() and not made


def test_a_case_part_that_is_not_a_file_refuses_before_the_marker(setup):
    """Rule: the case part is checked with the command's other inputs: not a file, the
    exit ``refused`` with its reason in ``command.jsonl``; no wrapper, no marker."""
    tmp_path, hooks, world, folder, marker, argv = setup
    made: list = []
    hooks.web_wrapper = _maker(made, marker)
    missing = tmp_path / "no_such_part.txt"
    flags = ["--agents", "on", "--web", "--web-block-case", str(missing)]

    code = command.main([*argv, "--stage", "loop", *flags], hooks=hooks)

    assert code == command.EXIT["refused"]
    [entry] = _jsonl(folder / "command.jsonl")
    assert (
        "--web-block-case" in entry["refused"] and "is not a file" in entry["refused"]
    )
    assert not marker.exists() and not made


# -- the wrapper -----------------------------------------------------------------------


def test_the_command_builds_the_wrapper_from_the_case_part_before_the_marker(setup):
    """Rule (22.6): stage ``loop`` with ``--web`` builds the wrapper over the run folder
    with the case part ``--web-block-case`` (the general part is the wrapper's own
    default), once, before the marker; ``command.jsonl`` records the open book and the
    case part's SHA-256. The stage then runs (here it stops: the run folder holds no D0
    record)."""
    tmp_path, hooks, world, folder, marker, argv = setup
    part = _case_part(tmp_path)
    made: list = []
    hooks.web_wrapper = _maker(made, marker)
    hooks.loop = {"run_agent": Harness(estimates={}), "builder_try_s": 0.0}
    flags = ["--agents", "on", "--web", "--web-block-case", str(part)]

    code = command.main([*argv, "--stage", "loop", *flags], hooks=hooks)

    assert code == command.EXIT["named_stop"]
    assert made == [
        {"run_folder": folder.resolve(), "block_case": part.resolve(), "marker": False}
    ]
    [entry] = _jsonl(folder / "command.jsonl")
    assert entry["book"] == "open" and entry["web"] is True
    assert entry["web_block_case_sha256"] == _sha(part.read_bytes())
    assert _events(folder, "marker_written")


class BlockListRefused(WebError):
    """C-R's name: the wrapper refuses to start for its block list."""


class BlockListMalformed(BlockListRefused):
    """C-R's name: a part that is not well formed, named by its line."""


def test_a_block_list_the_wrapper_refuses_refuses_the_command(setup):
    """Rule (22.6, item 1): the wrapper refuses to start unless both parts are given,
    readable and well formed; the command then exits ``refused`` before the marker and
    any stage, with the wrapper's own text (the part and the line, never an entry)."""
    tmp_path, hooks, world, folder, marker, argv = setup
    part = _case_part(tmp_path)

    def refuse(run_folder, *, block_case):
        raise BlockListMalformed(
            "the case part of the block list, line 2: not a well-formed entry"
        )

    hooks.web_wrapper = refuse
    flags = ["--agents", "on", "--web", "--web-block-case", str(part)]

    code = command.main([*argv, "--stage", "loop", *flags], hooks=hooks)

    assert code == command.EXIT["refused"]
    [entry] = _jsonl(folder / "command.jsonl")
    assert "BlockListMalformed" in entry["refused"] and "line 2" in entry["refused"]
    assert not marker.exists()
    assert not _events(folder, "marker_written")


def test_without_c_rs_wrapper_web_is_refused(setup, monkeypatch):
    """Rule: with no wrapper of a stand-in's, the command imports C-R's; where it cannot
    (here made so on any tree), ``--web`` is refused before the marker."""
    tmp_path, hooks, world, folder, marker, argv = setup
    part = _case_part(tmp_path)
    hooks.web_wrapper = None
    # the import fails on any tree: None in sys.modules, and no attribute of the
    # package, which an earlier import of the wrapper (another test file's) sets and
    # which ``from .. import web_wrapper`` takes first
    monkeypatch.setitem(sys.modules, WRAPPER, None)
    monkeypatch.delattr(sys.modules["sketch2sim.optim"], "web_wrapper", raising=False)
    flags = ["--agents", "on", "--web", "--web-block-case", str(part)]

    code = command.main([*argv, "--stage", "loop", *flags], hooks=hooks)

    assert code == command.EXIT["refused"]
    [entry] = _jsonl(folder / "command.jsonl")
    assert "web wrapper" in entry["refused"]
    assert not marker.exists()


def test_c_rs_wrapper_records_both_parts_when_the_tree_has_it(setup):
    """Rule (22.6, item 8): C-R's wrapper, built by the command, writes
    ``web/block_list.json`` with both parts, the general part its own default and the
    case part ``--web-block-case``: each part's kind, SHA-256 and entry count."""
    web_wrapper = pytest.importorskip(WRAPPER)
    tmp_path, hooks, world, folder, marker, argv = setup
    part = _case_part(tmp_path)
    hooks.web_wrapper = None
    hooks.loop = {"run_agent": Harness(estimates={}), "builder_try_s": 0.0}
    flags = ["--agents", "on", "--web", "--web-block-case", str(part)]

    code = command.main([*argv, "--stage", "loop", *flags], hooks=hooks)

    assert code == command.EXIT["named_stop"]
    record = json.loads((folder / "web" / "block_list.json").read_text("utf-8"))
    general = Path(web_wrapper.GENERAL_PART).read_bytes()
    assert [(p["kind"], p["sha256"]) for p in record["parts"]] == [
        ("general", _sha(general)),
        ("case", _sha(part.read_bytes())),
    ]
    assert record["parts"][1]["entries"] == 1


def test_c_rs_wrapper_refuses_a_malformed_case_part_when_the_tree_has_it(setup):
    """Rule (22.6, item 1): a case part that is not well formed refuses the command
    before the marker, named by its line."""
    pytest.importorskip(WRAPPER)
    tmp_path, hooks, world, folder, marker, argv = setup
    part = _case_part(tmp_path, "# s2s-web-block-1 case\nnot one entry\n")
    hooks.web_wrapper = None
    flags = ["--agents", "on", "--web", "--web-block-case", str(part)]

    code = command.main([*argv, "--stage", "loop", *flags], hooks=hooks)

    assert code == command.EXIT["refused"]
    [entry] = _jsonl(folder / "command.jsonl")
    assert "BlockListMalformed" in entry["refused"] and "line 2" in entry["refused"]
    assert not marker.exists()


# -- the web step in stage loop (the neutral case) -------------------------------------


@pytest.fixture
def chain(tmp_path):
    return neutral_chain(tmp_path)


def _web_run(chain, tmp_path, harness, *, web=True, pages=None):
    """Stage ``loop`` of the neutral case, the agents on, with ``--web`` (a stand-in
    wrapper) or without it."""
    chain.hooks.loop["run_agent"] = harness
    chain.hooks.loop["builder_try_s"] = 0.0
    flags = ["--agents", "on"]
    made: list = []
    if web:
        chain.hooks.web_wrapper = _maker(made, chain.marker, pages=pages)
        flags += ["--web", "--web-block-case", str(_case_part(tmp_path))]
    code = command.main([*chain.argv, "--stage", "loop", *flags], hooks=chain.hooks)
    (out,) = (chain.folder / "loop").iterdir()
    return code, out, made


def _round0_passed(out: Path) -> bool:
    rounds = _jsonl(out / "rounds.jsonl")
    return ("round0", "passed") in [(r["part"], r["action"]) for r in rounds]


def _lines_of(out: Path, slot: str) -> list[dict]:
    return [line for line in _jsonl(out / "proposals.jsonl") if line["slot"] == slot]


def test_a_web_value_takes_the_place_of_the_models_estimate_in_round_0(chain, tmp_path):
    """Rule: the web step comes after the fill and before round 0's write. Its one open
    slot is the model's estimate of a round-0 slot; the page's value takes its place,
    written in round 0 with origin ``web``, the page's SHA-256 as ``ref``, by
    ``builder`` under the values call's id. The plan's and the values call's ids follow
    the fill's among the run's calls, and the book is open."""
    harness = Harness(
        estimates={SLOT: (ESTIMATE, "kPa"), CONDENSER: (CONDENSER_GOAL_C, "C")},
        searches=[{"query": QUERY, "slots": [SLOT]}],
        answers=[_answer(35, PAGE, "pressure drop is 35 kPa")],
    )

    code, out, made = _web_run(chain, tmp_path, harness)

    assert code == command.EXIT["ok"] and _round0_passed(out), _events(
        chain.folder, "stage_error"
    )
    assert len(made) == 1
    assert harness.schemas()[:4] == [
        "drawing_values",
        "slot_values",
        "web_searches",
        "web_values",
    ]
    plan_call, values_call = (
        harness.call_of("web_searches"),
        harness.call_of("web_values"),
    )
    shown = json.loads(plan_call["prompt"])
    assert [s["slot_id"] for s in shown["open_slots"]] == [SLOT]
    [line] = _lines_of(out, SLOT)
    assert line["source"] == "web" and line["value"] == 35
    assert line["ref"] == _sha(PAGE) and line["problems"] == []
    assert line["by"] == "builder" and line["call_id"] == values_call["call_id"]
    assert line["round"] == 0 and line["written_seq"] is not None
    result = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))
    assert result["book"] == "open"
    assert result["call_ids"][:4] == [c["call_id"] for c in harness.calls[:4]]
    assert result["calls_used"] == len(harness.calls)
    # the web step's two calls count with the fill's before the first round (29.3)
    assert result["call_limit"]["fill_calls"] == 4
    [step] = _events(chain.folder, "web_step")
    assert step["open_slots"] == [SLOT] and step["replaced"] == [SLOT]
    assert [w["slot"] for w in step["written"]] == [SLOT] and step["refused"] == []
    assert (chain.folder / "web" / "pages" / f"{_sha(PAGE)}.html").is_file()


def test_a_web_value_that_the_doors_check_refuses_leaves_the_estimate(chain, tmp_path):
    """Rule: a kept value is offered to the door only when it passes the door's own
    check of a proposal (here the slot's range); else it is logged as refused, and the
    fill's value stands in round 0."""
    harness = Harness(
        estimates={SLOT: (ESTIMATE, "kPa"), CONDENSER: (CONDENSER_GOAL_C, "C")},
        searches=[{"query": QUERY, "slots": [SLOT]}],
        answers=[_answer(60000, FAR_PAGE, "pressure drop of 60000 kPa")],
    )

    code, out, made = _web_run(
        chain, tmp_path, harness, pages={URL: (FAR_PAGE, "text/html")}
    )

    assert code == command.EXIT["ok"] and _round0_passed(out), _events(
        chain.folder, "stage_error"
    )
    [line] = _lines_of(out, SLOT)
    assert line["source"] == "llm" and line["value"] == ESTIMATE
    [step] = _events(chain.folder, "web_step")
    assert step["written"] == [] and step["replaced"] == []
    assert [r["slot"] for r in step["refused"]] == [SLOT]


def test_without_web_the_stage_makes_no_web_call(chain, tmp_path):
    """Rule: a closed book (no ``--web``) has no web step: no plan, no values call, no
    ``web`` folder; the model's estimate is written as the fill gave it."""
    harness = Harness(
        estimates={SLOT: (ESTIMATE, "kPa"), CONDENSER: (CONDENSER_GOAL_C, "C")}
    )

    code, out, made = _web_run(chain, tmp_path, harness, web=False)

    assert code == command.EXIT["ok"] and _round0_passed(out), _events(
        chain.folder, "stage_error"
    )
    assert "web_searches" not in harness.schemas()
    assert "web_values" not in harness.schemas()
    assert not (chain.folder / "web").exists() and not _events(chain.folder, "web_step")
    [line] = _lines_of(out, SLOT)
    assert line["source"] == "llm" and line["value"] == ESTIMATE
    result = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))
    assert result["book"] == "closed"


def test_the_fills_estimate_of_a_partial_condenser_is_written_under_the_fills_call(
    chain, tmp_path
):
    """Found with the web step: round 0 leaves a partial condenser's temperature to the
    column step. When the fill gave it as the model's own estimate, the column step
    writes it under the fill's call (by ``builder``, the fill's call id), as round 0
    writes the fill's values, so the door takes it, and the stage ends ``ok``."""
    harness = Harness(
        estimates={SLOT: (ESTIMATE, "kPa"), CONDENSER: (CONDENSER_GOAL_C, "C")}
    )

    code, out, made = _web_run(chain, tmp_path, harness, web=False)

    assert code == command.EXIT["ok"], _events(chain.folder, "stage_error")
    fill = harness.call_of("slot_values")["call_id"]
    goals = [
        (x["part"], x["source"], x["ref"], x["by"], x["call_id"], x["ok"])
        for x in _jsonl(out / "write_log.jsonl")
        if x["object_name"].endswith("/Condenser Temperature")
        and x["member"] in ("Goal.SetValue", "GoalValue")
    ]
    assert goals == [("column", "llm", fill, "builder", fill, True)]


# -- the open slots --------------------------------------------------------------------


def _inst(slot_id, *, kind="material_stream", group=None, default=None):
    unit, name = slot_id.split(":")
    return SimpleNamespace(
        id=slot_id,
        unit=unit,
        object_kind=kind,
        slot=SimpleNamespace(name=name, group=group, default=default),
    )


def _prop(slot_id, source):
    return SimpleNamespace(slot=slot_id, source=source)


def test_the_open_slots_are_round_0s_open_slots_and_the_models_estimates():
    """Rule: the web step's open slots are round 0's slots of one number that the fill
    left open or filled with the model's own estimate; never an answer, a drawing value,
    a DEFAULT row or a rule's value, a list (a composition, a tee's splits), a column's
    specification, a slot whose DEFAULT row leaves it to HYSYS, or a slot whose group
    another slot of the fill fills. Two open slots of one group are both open (the
    web step writes one)."""
    instances = [
        _inst("W1:temperature"),
        _inst("W1:pressure"),
        _inst("W1:composition"),
        _inst("U3:splits", kind="tee"),
        _inst("K1:condenser_temperature", kind="column_specification"),
        _inst("U2:pressure_drop", kind="heater", default="ROW-DP"),
        _inst("U4:efficiency", kind="pump", default="ROW-KEEP"),
        _inst("U2:outlet_temperature", group="outlet"),
        _inst("U2:duty", kind="energy_stream", group="outlet"),
        _inst("U5:outlet_pressure"),
        _inst("U6:outlet_temperature", group="outlet"),
        _inst("U6:duty", kind="energy_stream", group="outlet"),
        _inst("U7:outlet_temperature", group="outlet"),
        _inst("U7:duty", kind="energy_stream", group="outlet"),
        _inst("W8:temperature"),
        _inst("W9:temperature"),
    ]
    proposals = [
        _prop("W1:temperature", "answer"),
        _prop("W1:pressure", "llm"),
        _prop("W1:composition", "llm"),
        _prop("U3:splits", "llm"),
        _prop("K1:condenser_temperature", "llm"),
        _prop("U2:pressure_drop", "DEFAULT"),
        _prop("U2:outlet_temperature", "llm"),
        _prop("U7:duty", "answer"),
        _prop("W8:temperature", "drawing"),
        _prop("W9:temperature", "rule"),
    ]
    defaults = {
        "ROW-DP": SimpleNamespace(rule="", value=1.0),
        "ROW-KEEP": SimpleNamespace(rule="keep_hysys_default", value=None),
    }

    got = stage.web_open_slots(instances, proposals, defaults)

    assert [i.id for i in got] == [
        "W1:pressure",
        "U2:outlet_temperature",
        "U5:outlet_pressure",
        "U6:outlet_temperature",
        "U6:duty",
    ]


def _kept(slot_id, value, unit):
    return {
        "slot": slot_id,
        "value": value,
        "unit": unit,
        "source": "web",
        "ref": _sha(PAGE),
        "quote": "made-up words",
        "reason": "a made-up page prints it",
    }


def test_kept_values_become_door_items_one_per_group():
    """Rule: each kept value that passes the door's own check becomes a door item of
    origin ``web`` (by ``builder``, under the values call's id), in the values call's
    order; a second value for a group that another value fills (a heater's outlet
    temperature or its duty) is refused, as is a value out of its slot's range."""
    heater = {s.name: s for s in stage.TEMPLATES["heaterop"]}
    temperature = SlotInstance(
        "U6:outlet_temperature",
        heater["outlet_temperature"],
        "U6",
        "heaterop",
        "material_stream",
        "N6",
    )
    duty = SlotInstance(
        "U6:duty", heater["duty"], "U6", "heaterop", "energy_stream", "E6"
    )
    drop = SlotInstance(
        "U6:pressure_drop", heater["pressure_drop"], "U6", "heaterop", "heater", "N-U6"
    )
    kept = wv.CallResult(
        [
            _kept(temperature.id, 80, "C"),
            _kept(duty.id, 500, "kW"),
            _kept(drop.id, 60000, "kPa"),
        ],
        call_id="builder-9",
    )

    items, refused = stage.web_door_items(
        kept,
        [temperature, duty, drop],
        [],
        registry=stage.load_registry(),
        defaults=stage.load_defaults(),
    )

    [item] = items
    assert item.proposal.slot == temperature.id and item.proposal.value == 80
    assert item.proposal.source == "web" and item.proposal.ref == _sha(PAGE)
    assert (item.by, item.call_id) == ("builder", "builder-9")
    assert [r["slot"] for r in refused] == [duty.id, drop.id]
    assert "group" in refused[0]["refused"]


# -- gather: the next hit on a blocked page; only the hits fetched ---------------------

URL_A = "https://example.org/first"
URL_B = "https://example.org/second"
URL_C = "https://example.org/third"
PAGE_B = b"<html><body><p>A drop of 12 kPa.</p></body></html>"
PAGE_C = b"<html><body><p>A drop of 14 kPa, see https://example.net/other.</p></body>"


def test_gather_goes_on_to_the_next_hit_on_a_blocked_page_and_counts_it_not(tmp_path):
    """Rule (22.6): on ``PageBlocked`` gather asks the next hit; a page the block list
    refuses is no page fetched, so it does not use up one of ``max_pages``."""
    wrapper = StandInWrapper(
        tmp_path / "run",
        results={QUERY: (URL_A, URL_B, URL_C)},
        web={URL_B: (PAGE_B, "text/html"), URL_C: (PAGE_C, "text/html")},
        blocked=[URL_A],
    )
    searches = wv.CallResult([{"query": QUERY, "slots": [SLOT]}], call_id="c01")
    events: list = []

    pages = wv.gather(
        wrapper,
        searches,
        wrapper.web,
        max_pages=1,
        log=lambda e, r: events.append((e, r)),
    )

    assert [p.url for p in pages] == [URL_B]
    assert [url for url, _ in wrapper.fetches] == [URL_B]
    fetch_lines = [r for e, r in events if e == "web_fetch"]
    assert [r["url"] for r in fetch_lines] == [URL_A, URL_B]
    assert fetch_lines[0]["error"].startswith("PageBlocked")


class Redirecting(StandInWrapper):
    """A wrapper whose fetches land elsewhere (a redirect) on pages that name other
    addresses."""

    def fetch(self, url, *, call_id=None):
        page = super().fetch(url, call_id=call_id)
        return SimpleNamespace(**{**vars(page), "final_url": URL_C + "/moved"})


def test_gather_fetches_only_the_addresses_that_a_search_returned(tmp_path):
    """Rule (22.6; ``STRUCTURE.md`` section 9, the block list's rule 7): gather fetches
    only the hits of its searches, each once: never the address a redirect led to, nor
    an address that a page names."""
    wrapper = Redirecting(
        tmp_path / "run",
        results={QUERY: (URL_B,), "a second query": (URL_C, URL_B)},
        web={URL_B: (PAGE_B, "text/html"), URL_C: (PAGE_C, "text/html")},
    )
    searches = wv.CallResult(
        [
            {"query": QUERY, "slots": [SLOT]},
            {"query": "a second query", "slots": [SLOT]},
        ],
        call_id="c01",
    )

    pages = wv.gather(wrapper, searches, wrapper.web)

    assert [url for url, _ in wrapper.fetches] == [URL_B, URL_C]
    assert {p.url for p in pages} <= {URL_C + "/moved"}


class Transport:
    """A stand-in of the wrapper's transport: the hits of every search, and each page
    with its final address (a redirect where one is given)."""

    def __init__(self, hits, pages):
        self.hits, self.pages = list(hits), dict(pages)
        self.fetched: list[str] = []

    def search(self, query):
        return [
            {"url": u, "title": "a made-up title", "snippet": ""} for u in self.hits
        ]

    def fetch(self, url):
        self.fetched.append(url)
        content, final = self.pages[url]
        return content, "text/html", final


def test_with_c_rs_wrapper_blocked_hits_and_pages_are_passed_when_the_tree_has_it(
    tmp_path,
):
    """Rule (22.6) with C-R's own wrapper: a hit on the block list is dropped by the
    search and never fetched; a fetch that a redirect leads onto the list raises
    ``PageBlocked``, and gather goes on to the next hit; only the hits are fetched."""
    web_wrapper = pytest.importorskip(WRAPPER)
    part = _case_part(tmp_path, "# s2s-web-block-1 case\nblocked.example.org\n")
    hits = [
        "https://blocked.example.org/a",
        "https://example.org/b",
        "https://example.org/c",
    ]
    transport = Transport(
        hits,
        {
            hits[1]: (PAGE_B, "https://blocked.example.org/moved"),
            hits[2]: (PAGE_C, hits[2]),
        },
    )
    wrapper = web_wrapper.WebWrapper(
        tmp_path / "run", block_case=part, transport=transport
    )
    searches = wv.CallResult([{"query": QUERY, "slots": [SLOT]}], call_id="c01")

    pages = wv.gather(wrapper, searches, wrapper.web, max_pages=1)

    assert transport.fetched == hits[1:]
    assert [p.url for p in pages] == [hits[2]]
