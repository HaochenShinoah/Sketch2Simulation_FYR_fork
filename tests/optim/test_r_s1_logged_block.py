"""R18 (REVIEW_C; amendment 32, 32.2, item 8): the reaction step and the recycle step through
B-S1's real door, ``writer.Door`` and its ``writer.LoggedBlock``
(``sketch2sim/optim/spec_loop/writer.py``), on the stand-in fakes of ``r_s1_helpers`` and
``test_recycle_step``. No HYSYS.

Each step runs as B-S1's stage calls it (``spec_loop/step_calls.py``, ``spec_loop/stage.py``):
one block of the door per step call, opened by the step's name with ``by`` ``step:<name>``;
round 0's seed in the block of the door's write, under that write's own hold, before its one
release (``Door.write``'s ``under_hold``). Then the same calls run through
``r_s1_helpers.FakeBlock`` on a fresh fake: both runs must make the same calls in the same
order, hold and release alike and give the same result. The door's write log must hold one
line per call of the block (the writes and the steps' own GetValue reads), in seq order, each
ok, and every written value read back equal.

Skipped, with the reason, where B-S1's writer.py is not in this checkout (R-S1's own branch
holds no ``spec_loop``; the builds of sprint/int-gen-1 hold it), as B-S2's tests of 8283bea
skip without B-S1's function.
"""

from __future__ import annotations

import itertools
import json
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from sketch2sim.optim import reaction_step as rs
from sketch2sim.optim import recycle_step as rc
from sketch2sim.optim.hysys.com_facts import load_registry
from tests.optim import r_s1_helpers as h
from tests.optim import test_recycle_step as trc
from tests.optim.test_reaction_step import TWO_BEDS, limit

WRITER = h.ROOT / "sketch2sim" / "optim" / "spec_loop" / "writer.py"
VALUE_CALLS = ("SetValue", "SetValues")
"""The calls that write a value (``writer._writes_value``); every put writes one too."""


def real_writer() -> Any:
    """B-S1's ``spec_loop.writer`` with its ``Door`` and ``LoggedBlock``; the test skips, with
    the reason, where the module is not in this checkout."""
    if not WRITER.is_file():
        pytest.skip(
            "B-S1's sketch2sim/optim/spec_loop/writer.py (writer.LoggedBlock) is not in"
            " this checkout"
        )
    from sketch2sim.optim.spec_loop import writer

    if not (hasattr(writer, "Door") and hasattr(writer, "LoggedBlock")):
        pytest.skip("B-S1's writer.py in this checkout has no Door or LoggedBlock")
    return writer


class DoorSession:
    """The session as the door drives it: ``case``; ``hold``; ``release``, which solves the
    fake once (``step_solve``, as ``FakeBlock.release`` does); ``deadline``, a context manager
    that never fires; ``case.Solver.IsSolving``, False since the fake solves at once."""

    def __init__(self, hysys: Any) -> None:
        self.hysys = hysys
        self.case = hysys.step_case
        self.case.Solver = SimpleNamespace(IsSolving=False)
        self.calls: list[str] = []

    def hold(self) -> None:
        assert not self.hysys.step_held, "the door held a held solver"
        self.hysys.step_held = True
        self.calls.append("hold")

    def release(self) -> None:
        assert self.hysys.step_held, "the door released a free solver"
        self.hysys.step_held = False
        self.hysys.step_solve()
        self.calls.append("release")

    @contextmanager
    def deadline(self, seconds: float) -> Iterator[None]:
        assert seconds > 0
        yield


def lookup_on(case: Any) -> Callable[[str, str], Any]:
    """The door's lookup on the fake, with the two words the steps' writes need
    (``operation`` and ``stream``, as in ``spec_loop.status``)."""

    def lookup(word: str, name: str) -> Any:
        if word == "operation":
            return case.Flowsheet.Operations.Item(name)
        if word == "stream":
            return case.Flowsheet.MaterialStreams.Item(name)
        raise LookupError(f"the stand-in's lookup serves no {word} named {name!r}")

    return lookup


def real_door(
    writer: Any, hysys: Any, out_dir: Path
) -> tuple[Any, DoorSession, list[tuple[str, dict[str, Any]]]]:
    """B-S1's door on the fake, made as B-S1's own tests make it: the registry and the
    template defaults of this tree, a closed book; no sleep, and a clock that ticks once a
    read, so that a settle that never ends would meet its deadline."""
    from sketch2sim.optim.spec_loop import templates

    session = DoorSession(hysys)
    events: list[tuple[str, dict[str, Any]]] = []
    ticks = itertools.count()
    door = writer.Door(
        session,
        lookup_on(session.case),
        out_dir,
        registry=load_registry(),
        defaults=templates.load_defaults(),
        log=lambda name, record: events.append((name, dict(record))),
        book="closed",
        release_deadline_s=60.0,
        sleep=lambda _seconds: None,
        clock=lambda: float(next(ticks)),
    )
    return door, session, events


def door_calls(events: list[tuple[str, dict[str, Any]]]) -> list[str]:
    """The labels of the step's calls through the door, in order: writes
    (``block_call_begin``) and reads (``block_read``)."""
    return [r["label"] for n, r in events if n in ("block_call_begin", "block_read")]


def fake_calls(block: h.FakeBlock) -> list[str]:
    return [e["label"] for e in block.log if e.get("event") == "begin"]


def fake_solver(block: h.FakeBlock) -> list[str]:
    """FakeBlock's holds and releases, in order (its entries without an event)."""
    return [
        e["label"]
        for e in block.log
        if "event" not in e and e["label"] in ("hold", "release")
    ]


def write_log(writer: Any, out_dir: Path) -> list[dict[str, Any]]:
    text = (out_dir / writer.WRITE_LOG).read_text(encoding="utf-8")
    return [json.loads(line) for line in text.splitlines()]


def writes_value(line: Mapping[str, Any]) -> bool:
    return line["access"] == "put" or (
        line["access"] == "call" and line["member"].rsplit(".", 1)[-1] in VALUE_CALLS
    )


def without(result: Mapping[str, Any] | None, *keys: str) -> dict[str, Any]:
    """A step's result without the solver's timings, which only the door measures."""
    return {k: v for k, v in (result or {}).items() if k not in keys}


def test_r18_the_reaction_step_through_the_real_logged_block(tmp_path: Path) -> None:
    writer = real_writer()
    hysys = h.fake(TWO_BEDS)
    out = tmp_path / "door"
    door, session, events = real_door(writer, hysys, out)
    d0, reactions, limits = h.d0_record(TWO_BEDS), [h.reaction()], (limit(340.0),)
    # part reaction (mode build), then part reaction_closed (mode closed_loop): one block of
    # the door each, as the stage's open_block opens it for step_calls.make_steps
    with door.block("reaction", part="reaction", round_=1, by="step:reaction") as block:
        built = rs.run(block, d0, reactions, {}, limits=limits, mode="build")
    with door.block(
        "reaction", part="reaction_closed", round_=2, by="step:reaction"
    ) as block:
        closed = rs.run(block, d0, reactions, {}, limits=limits, mode="closed_loop")
    assert built["error"] is None, built["error"]
    assert closed["error"] is None, closed["error"]
    assert built["ok"] and all(b["met"] for b in built["result"]["beds"])
    assert [n for n, _ in events if n.endswith("_refused")] == []

    # the same calls through FakeBlock on a fresh fake
    stand_in_hysys = h.fake(TWO_BEDS)
    stand_in = h.FakeBlock(stand_in_hysys)
    built_fake = rs.run(stand_in, d0, reactions, {}, limits=limits, mode="build")
    closed_fake = rs.run(stand_in, d0, reactions, {}, limits=limits, mode="closed_loop")
    assert door_calls(events) == fake_calls(stand_in)
    assert session.calls == fake_solver(stand_in) and door.holds == stand_in.holds
    assert hysys.step_releases == stand_in_hysys.step_releases
    assert without(built["result"], "first_release") == without(
        built_fake["result"], "first_release"
    )
    assert (
        closed["result"] == closed_fake["result"] and closed["ok"] == closed_fake["ok"]
    )

    # the write log: one line per call of the block (the writes and the step's own GetValue
    # reads), in seq order, each ok; every written value read back by the door
    lines = write_log(writer, out)
    begun = [r["seq"] for n, r in events if n == "block_call_begin"]
    assert [line["seq"] for line in lines] == begun == list(range(1, len(lines) + 1))
    assert all(line["ok"] is True and line["error"] is None for line in lines)
    assert {(line["block"], line["by"]) for line in lines} == {
        ("reaction", "step:reaction")
    }
    assert {line["part"] for line in lines} <= {"reaction", "reaction_closed"}
    valued = [line for line in lines if writes_value(line)]
    unread = [line for line in valued if line["read_back_ok"] is not True]
    assert valued and unread == []
    assert all(
        line["read_back"] is None and line["read_back_ok"] is None
        for line in lines
        if not writes_value(line)
    )
    # the law is written under the first hold, inside the basis change, and read back after
    # the first release, once the basis change has ended
    labels = [line["label"] for line in lines]
    assert (
        labels.index("basis_manager.StartBasisChange.call")
        < labels.index("reaction_package_manager.ReactionSets.Add.call")
        < labels.index("basis_manager.EndBasisChange.call")
        < labels.index("pfr.ReactionSet.put")
    )
    law = [line for line in lines if line["object_kind"] == "kinetic_reaction"]
    assert law and {(line["hold"], line["part"]) for line in law} == {(1, "reaction")}
    # the law's calls that write no value are the reactants' Add; its valued writes are read
    # back at the first idle
    law_values = [line for line in law if writes_value(line)]
    assert {line["member"] for line in law if not writes_value(line)} == {
        "Reactants.Add"
    }
    names = [n for n, _ in events]
    first_read = names.index("block_read_back")
    assert names.index("block_release") < first_read
    assert law_values and {line["seq"] for line in law_values} <= set(
        events[first_read][1]["seqs"]
    )
    attach = [line["read_back"] for line in lines if line["member"] == "ReactionSet"]
    assert attach == [built["result"]["set_name"]] * len(TWO_BEDS)
    # each trial of the sizing is a hold of its own
    trials = [line["hold"] for line in lines if line["ref"] == "bed_sizing_by_trial"]
    assert trials and min(trials) > 1 and trials == sorted(set(trials))


def test_r18_the_recycle_step_through_the_real_logged_block(tmp_path: Path) -> None:
    writer = real_writer()
    hysys = trc.RecycleFake()
    out = tmp_path / "door"
    door, session, events = real_door(writer, hysys, out)
    d0 = trc.d0_record()
    estimates = {"estimates": {"LOOP-1": trc.ESTIMATE}}
    close_params = {"recycle": "LOOP-1", "max_iterations": 20, "sensitivity": 5.0}
    # part round0: the seed under the hold of the door's write, before its one release (the
    # stage's round 0 of the long order: Door.write's under_hold, step_calls.seed_round0);
    # no slot value here
    round0 = door.write(
        [],
        part="round0",
        round_=0,
        by="stage",
        under_hold=lambda block: rc.seed(block, d0, estimates, held_by_caller=True),
        under_hold_label="recycle",
        under_hold_by="step:recycle",
    )
    seeded = round0.under_hold
    # part recycle:LOOP-1: one block of the door, opened by the step's name
    with door.block(
        "recycle", part="recycle:LOOP-1", round_=1, by="step:recycle"
    ) as block:
        closed = rc.close(block, d0, close_params)
    assert seeded["ok"] and seeded["error"] is None, seeded["error"]
    assert (
        seeded["result"]["held"] is True and seeded["result"]["held_by_caller"] is True
    )
    assert closed["ok"] and closed["error"] is None, closed["error"]
    r = closed["result"]
    assert (r["state"], r["iterations"], r["max_iterations"], r["is_ignored"]) == (
        "converged",
        4,
        20,
        False,
    )
    assert r["columns_converged"] == {"Column one": True}
    assert r["others"] == {"LOOP-2": "ignored"}
    s = hysys.streams["Loop one guess"]
    assert (s.Temperature.value, s.Pressure.value, s.MolarFlow.value, s.x) == (
        40.0,
        300.0,
        12.5,
        [0.5, 0.5, 0.0],
    )
    assert [n for n, _ in events if n.endswith("_refused")] == []

    # the same calls through FakeBlock on a fresh fake: the caller's hold around the seed
    # and its release, then close
    stand_in_hysys = trc.RecycleFake()
    stand_in = h.FakeBlock(stand_in_hysys)
    stand_in.hold()
    seeded_fake = rc.seed(stand_in, d0, estimates, held_by_caller=True)
    stand_in.release()
    closed_fake = rc.close(stand_in, d0, close_params)
    assert door_calls(events) == fake_calls(stand_in)
    assert session.calls == fake_solver(stand_in) == ["hold", "release"] * 2
    assert door.holds == stand_in.holds == 2
    assert hysys.step_releases == stand_in_hysys.step_releases
    assert seeded["result"] == seeded_fake["result"]
    assert without(r, "release", "idle") == without(
        closed_fake["result"], "release", "idle"
    )

    # the write log, one line per call of the block: the seed's ten under round 0's hold
    # (each stream value written, then read by the step's own GetValue; the composition; the
    # three values read again), then close's eight writes under a hold of its own; in seq
    # order, each ok, and each of the twelve written values read back by the door
    lines = write_log(writer, out)
    begun = [r["seq"] for n, r in events if n == "block_call_begin"]
    assert [line["seq"] for line in lines] == begun == list(range(1, 19))
    assert all(line["ok"] is True and line["error"] is None for line in lines)
    valued = [line for line in lines if writes_value(line)]
    assert len(valued) == 12 and all(line["read_back_ok"] is True for line in valued)
    assert all(
        line["read_back"] is None and line["read_back_ok"] is None
        for line in lines
        if not writes_value(line)
    )
    assert [
        (line["part"], line["hold"], line["block"], line["by"]) for line in lines
    ] == [("round0", 1, "recycle", "step:recycle")] * 10 + [
        ("recycle:LOOP-1", 2, "recycle", "step:recycle")
    ] * 8
    assert [line["label"] for line in lines] == [
        *(
            label
            for _, _, _, write, read in rc.STREAM_WRITES
            for label in (write, read)
        ),
        "material_stream.ComponentMolarFraction.SetValues.call",
        *(read for _, _, _, _, read in rc.STREAM_WRITES),
        *(write for _, _, write in rc.SENSITIVITIES),
        "recycle.MaximumIterationsValue.put",
        "recycle.IsIgnored.put",
    ]
