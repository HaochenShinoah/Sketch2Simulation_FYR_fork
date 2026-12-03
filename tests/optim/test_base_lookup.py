"""``base_lookup.case_lookup`` on a recording stand-in of the COM tree (brief A-S1, task 3,
point 4). No HYSYS; the names are made up."""

from __future__ import annotations

from pathlib import Path

import pytest

from sketch2sim.optim import base_lookup as bl
from sketch2sim.optim import plain_base as pb
from sketch2sim.optim.hysys.com_facts import load_registry


class Node:
    """One COM object of the stand-in: attributes by name, ``Item(name)`` over a dict,
    and every step recorded as a path."""

    def __init__(self, path: str, children=None, items=None):
        self.path = path
        self._children = children or {}
        self._items = items
        self.seen: list[str] = []

    def __getattr__(self, name):
        if name.startswith("_") or name in ("path", "seen"):
            raise AttributeError(name)
        if name not in self._children:
            raise AttributeError(f"{self.path} has no member {name}")
        return self._children[name]

    def Item(self, name):  # noqa: N802
        if self._items is None or name not in self._items:
            raise KeyError(f"{self.path}.Item({name!r})")
        return self._items[name]


def tree():
    """A main flowsheet with two streams, one energy stream, a column with its own two
    energy streams, a unit and a recycle."""
    column_energy = Node(
        "column.ColumnFlowsheet.EnergyStreams",
        items={n: Node(f"column-energy:{n}") for n in ("Q-top", "Q-bottom")},
    )
    column_flowsheet = Node("column.ColumnFlowsheet", {"EnergyStreams": column_energy})
    column = Node("op:COL", {"ColumnFlowsheet": column_flowsheet})
    operations = Node(
        "Flowsheet.Operations",
        items={"COL": column, "UNIT-1": Node("op:UNIT-1"), "RCY": Node("op:RCY")},
    )
    flowsheet = Node(
        "Flowsheet",
        {
            "MaterialStreams": Node(
                "Flowsheet.MaterialStreams",
                items={n: Node(f"stream:{n}") for n in ("Feed", "Product")},
            ),
            "EnergyStreams": Node(
                "Flowsheet.EnergyStreams", items={"Q-unit": Node("energy:Q-unit")}
            ),
            "Operations": operations,
        },
    )
    return Node("case", {"Flowsheet": flowsheet})


class Session:
    def __init__(self):
        self.case = tree()


def plan(**changes) -> pb.LookupPlan:
    names = {
        "stream": frozenset({"Feed", "Product"}),
        "energy_stream": frozenset({"Q-unit", "Q-top", "Q-bottom"}),
        "column_energy_stream": frozenset({"Q-top", "Q-bottom"}),
        "column_flowsheet": frozenset({"COL"}),
        "recycle": frozenset({"RCY"}),
        "operation": frozenset({"UNIT-1", "COL", "RCY"}),
    }
    names.update(changes)
    return pb.LookupPlan(lookup_names=names, column="COL")


def test_each_word_takes_its_path():
    lookup = bl.case_lookup(Session(), plan())
    assert lookup("stream", "Feed").path == "stream:Feed"
    assert lookup("energy_stream", "Q-unit").path == "energy:Q-unit"
    assert lookup("energy_stream", "Q-top").path == "column-energy:Q-top"  # via the column
    assert lookup("column_flowsheet", "COL").path == "column.ColumnFlowsheet"
    assert lookup("recycle", "RCY").path == "op:RCY"
    assert lookup("operation", "UNIT-1").path == "op:UNIT-1"


@pytest.mark.parametrize(
    ("word", "name", "words"),
    [
        ("tray_section", "COL/Main", "serves no object word"),
        ("column_energy_stream", "Q-top", "serves no object word"),
        ("stream", "Other", "serves no stream named 'Other'"),
        ("operation", "Feed", "serves no operation named 'Feed'"),
    ],
)
def test_a_word_or_a_name_the_folder_does_not_list_is_refused(word, name, words):
    lookup = bl.case_lookup(Session(), plan())
    with pytest.raises(LookupError, match=words):
        lookup(word, name)


def test_no_open_case_is_a_lookup_error():
    session = Session()
    lookup = bl.case_lookup(session, plan())
    session.case = None  # the session's HYSYS is gone, or the case was closed
    with pytest.raises(LookupError, match="no case is open"):
        lookup("stream", "Feed")


def test_the_case_is_read_at_each_call():
    session = Session()
    lookup = bl.case_lookup(session, plan())
    first = lookup("stream", "Feed")
    session.case = tree()  # a reopen after a restart
    assert lookup("stream", "Feed") is not first


def test_column_energy_streams_need_a_column():
    with pytest.raises(ValueError, match="names no column"):
        bl.case_lookup(Session(), pb.LookupPlan(lookup_names=plan().lookup_names, column=None))
    with pytest.raises(TypeError):
        bl.case_lookup(Session(), {"stream": frozenset()})


def test_a_column_energy_stream_with_its_own_column_is_reached_through_that_column():
    """Amendment 23, 23.11, item 3, R6 (b): the checker's plan after its read of each
    column's flowsheet names each column energy stream's own column (``energy_columns``),
    so that with several columns each is reached through its own; a column energy stream
    with neither its own column nor ``column`` is refused before any read. Failing first:
    the plan had no such field."""
    session = Session()
    own_energy = Node("col2.ColumnFlowsheet.EnergyStreams", items={"Q-top2": Node("column2-energy:Q-top2")})
    second = Node("op:COL2", {"ColumnFlowsheet": Node("col2.ColumnFlowsheet", {"EnergyStreams": own_energy})})
    session.case.Flowsheet.Operations._items["COL2"] = second
    names = dict(plan().lookup_names)
    names.update(
        energy_stream=frozenset({"Q-unit", "Q-top", "Q-top2"}),
        column_energy_stream=frozenset({"Q-top", "Q-top2"}),
        column_flowsheet=frozenset({"COL", "COL2"}),
    )
    both = pb.LookupPlan(lookup_names=names, column=None, energy_columns={"Q-top": "COL", "Q-top2": "COL2"})
    lookup = bl.case_lookup(session, both)
    assert lookup("energy_stream", "Q-top").path == "column-energy:Q-top"
    assert lookup("energy_stream", "Q-top2").path == "column2-energy:Q-top2"
    assert lookup("energy_stream", "Q-unit").path == "energy:Q-unit"
    one = pb.LookupPlan(lookup_names=names, column=None, energy_columns={"Q-top": "COL"})
    with pytest.raises(ValueError, match="names no column"):
        bl.case_lookup(session, one)


def test_every_step_is_a_verified_registry_entry():
    registry = load_registry()
    assert all(registry.is_verified(*member) for member in bl.REGISTRY_MEMBERS)


def test_the_lookup_of_a_stand_in_base_folder(tmp_path):
    """The plan of a written base folder (the suite's stand-in) is what the lookup takes."""
    from . import a_s1_helpers as h

    base = pb.check_folder(h.write_base(tmp_path))
    names = base.lookup_plan().lookup_names
    lookup = bl.case_lookup(Session(), base.lookup_plan())
    some = sorted(names["stream"])[0]
    with pytest.raises((KeyError, LookupError)):  # listed, but not in this small tree
        lookup("stream", some)
    with pytest.raises(LookupError, match="serves no stream"):
        lookup("stream", "not a listed name")


def test_the_module_holds_no_case_token():
    text = Path(bl.__file__).read_text(encoding="utf-8")
    for token in ("cs4", "HDA", "Benzene", "Toluene", "T-101", "R-101", "H-101", "run 6", "run6"):
        assert token not in text, token
