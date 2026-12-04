"""The door's check of a tee's split order (B-S1's answer to amendment 74, 74.2, item 5).

A tee's ``SplitsValue`` takes its fractions in the order of the tee's products (registry
``tee.SplitsValue.put``), and the fill and the builder give a value in the order of D0's
record. Before such a write the door reads the tee's ``AttachedProducts.Names`` in the open
case and refuses the write, naming both orders, when they differ. Stand-ins only: a tee
whose products read back in a set order, and no HYSYS."""

from __future__ import annotations

from contextlib import contextmanager
from types import SimpleNamespace

import pytest

from sketch2sim.optim.hysys import SessionError, SessionTimeout
from sketch2sim.optim.hysys.com_facts import load_registry
from sketch2sim.optim.spec_loop import templates as tpl
from sketch2sim.optim.spec_loop import writer as wr
from sketch2sim.optim.spec_loop.proposals import Proposal
from sketch2sim.optim.spec_loop.stage import tee_products
from sketch2sim.optim.spec_loop.values_agent import UnitObjects

from .fake_hysys import no_real_hysys  # noqa: F401 - the autouse guard

TEE = "TEE-1"
FORWARD, BACK = "Fwd QZ", "Back QZ"  # made-up names: no case's streams


class _FreeSession:
    """A session whose solver is idle: the door writes a split with the solver free."""

    def __init__(self):
        self.case = SimpleNamespace(Solver=SimpleNamespace(IsSolving=False))

    def hold(self):
        pass

    def release(self):
        pass

    @contextmanager
    def deadline(self, seconds):
        yield


class _Tee:
    """A tee whose products read back in ``order`` (or whose read raises ``fail``) and
    that keeps a split as written."""

    def __init__(self, order, *, fail=None):
        self.order, self.fail = tuple(order), fail
        self.reads, self.writes, self.split = 0, [], None

    @property
    def AttachedProducts(self):  # noqa: N802 - the COM name
        self.reads += 1
        if self.fail is not None:
            raise self.fail
        return SimpleNamespace(Names=self.order)

    @property
    def SplitsValue(self):  # noqa: N802 - the COM name
        return tuple(self.split or ())

    @SplitsValue.setter
    def SplitsValue(self, value):  # noqa: N802 - the COM name
        self.writes.append(tuple(value))
        self.split = list(value)


class _Without:
    """The registry without some facts (``(object, member, access)``), else as it is."""

    def __init__(self, registry, *missing):
        self.registry, self.missing = registry, set(missing)

    def is_verified(self, kind, member, access):
        return (kind, member, access) not in self.missing and self.registry.is_verified(
            kind, member, access
        )

    def __getattr__(self, name):
        return getattr(self.registry, name)


def _door(tmp_path, tee, given=None, *, registry=None, events=None):
    return wr.Door(
        _FreeSession(),
        lambda word, name: tee,
        tmp_path / "loop" / "r1",
        registry=registry or load_registry(),
        defaults=tpl.load_defaults(),
        log=(lambda e, r: events.append((e, r)))
        if events is not None
        else (lambda e, r: None),
        release_deadline_s=60.0,
        tee_products=given,
    )


def _split(values=(0.9, 0.1), name=TEE):
    p = Proposal(
        "tee",
        name,
        "SplitsValue",
        "put",
        list(values),
        "",
        "llm",
        "c3",
        f"{name}:splits",
    )
    return wr.DoorItem(p, tpl.slot("teeop", "splits"), "a made-up split")


def test_a_split_given_in_the_open_cases_order_of_the_tees_products_is_written(
    tmp_path,
):
    tee, events = _Tee((FORWARD, BACK)), []
    door = _door(tmp_path, tee, {TEE: (FORWARD, BACK)}, events=events)
    assert door.problems(_split(), "c3") == [] and tee.reads == 1
    result = door.write([_split()], part="round0", round_=0, by="builder", call_id="c3")
    assert not result.refused and tee.writes == [(0.9, 0.1)]
    orders = [r for e, r in events if e == "tee_order"]
    assert orders[-1] == {
        "tee": TEE,
        "open_case": [FORWARD, BACK],
        "d0_record": [FORWARD, BACK],
        "same": True,
    }


def test_a_split_given_in_another_order_than_the_open_cases_is_refused_naming_both(
    tmp_path,
):
    tee = _Tee((BACK, FORWARD))
    door = _door(tmp_path, tee, {TEE: (FORWARD, BACK)})
    result = door.write([_split()], part="round0", round_=0, by="builder", call_id="c3")
    ((item, problems),) = result.refused
    assert item.proposal.object_name == TEE and len(problems) == 1
    assert f"{[BACK, FORWARD]}" in problems[0] and f"{[FORWARD, BACK]}" in problems[0]
    assert tee.writes == [] and result.lines == []


def test_a_tee_whose_products_cannot_be_read_gets_no_split(tmp_path):
    tee = _Tee((FORWARD, BACK), fail=RuntimeError("the read failed"))
    door = _door(tmp_path, tee, {TEE: (FORWARD, BACK)})
    (problem,) = door.problems(_split(), "c3")
    assert "RuntimeError: the read failed" in problem and TEE in problem
    result = door.write([_split()], part="round0", round_=0, by="builder", call_id="c3")
    assert len(result.refused) == 1 and tee.writes == []


def test_a_session_error_of_the_products_read_is_raised_not_taken_for_a_refusal(
    tmp_path,
):
    tee = _Tee((FORWARD, BACK), fail=SessionTimeout("the read's deadline fired"))
    door = _door(tmp_path, tee, {TEE: (FORWARD, BACK)})
    with pytest.raises(SessionTimeout):
        door.problems(_split(), "c3")
    assert tee.writes == []
    gone = Exception(next(iter(wr.SERVER_GONE)), "the server is gone")
    door = _door(tmp_path, _Tee((FORWARD, BACK), fail=gone), {TEE: (FORWARD, BACK)})
    with pytest.raises(SessionError, match="HYSYS is gone"):
        door.problems(_split(), "c3")


def test_a_check_made_inside_an_agents_call_reads_no_products(tmp_path):
    """The free rounds' check of a write runs inside the agent's harness, which takes
    any error for a refused try: it leaves the read out (``read_case=False``), and the
    door's write makes it."""
    tee = _Tee((BACK, FORWARD))
    door = _door(tmp_path, tee, {TEE: (FORWARD, BACK)})
    assert door.problems(_split(), "c3", read_case=False) == [] and tee.reads == 0
    result = door.write([_split()], part="round0", round_=0, by="builder", call_id="c3")
    assert len(result.refused) == 1 and tee.reads == 1 and tee.writes == []


def test_products_read_back_as_one_text_or_nothing_are_still_an_order(tmp_path):
    for read in ("Fwd QZ", None):
        tee = _Tee(())
        tee.order = read
        door = _door(tmp_path, tee, {TEE: (FORWARD, BACK)})
        (problem,) = door.problems(_split(), "c3")
        assert f"{[FORWARD] if read else []}" in problem


def test_without_the_registrys_read_of_a_units_products_no_split_is_written(tmp_path):
    tee = _Tee((FORWARD, BACK))
    registry = _Without(
        load_registry(), ("unit_operation", "AttachedProducts.Names", "get")
    )
    door = _door(tmp_path, tee, {TEE: (FORWARD, BACK)}, registry=registry)
    (problem,) = door.problems(_split(), "c3")
    assert "not verified in the registry" in problem and tee.reads == 0


def test_a_door_given_no_tees_products_reads_none_and_checks_no_split(tmp_path):
    tee = _Tee((BACK, FORWARD))
    for given in (None, {"TEE-2": (FORWARD, BACK)}):
        assert _door(tmp_path, tee, given).problems(_split(), "c3") == []
    assert tee.reads == 0


def test_a_split_with_another_problem_is_refused_without_reading_the_products(tmp_path):
    tee = _Tee((BACK, FORWARD))
    door = _door(tmp_path, tee, {TEE: (FORWARD, BACK)})
    problems = door.problems(_split((1.5, -0.5)), "c3")
    assert problems and not any(
        "AttachedProducts" in x or "order" in x for x in problems
    )
    assert tee.reads == 0


def test_the_stage_gives_the_door_each_tees_products_in_the_order_of_d0s_record():
    case = SimpleNamespace(
        units=[
            UnitObjects("TEE-1", "teeop", "the tee", ("S1",), (BACK, FORWARD)),
            UnitObjects("P-1", "pumpop", "the pump", ("S0",), ("S1",), "Q-1"),
            UnitObjects("TEE-2", "teeop", "the other tee", ("S2",), (FORWARD, BACK)),
        ]
    )
    assert tee_products(case) == {"TEE-1": (BACK, FORWARD), "TEE-2": (FORWARD, BACK)}
