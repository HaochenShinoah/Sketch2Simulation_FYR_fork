"""Stand-in tests of ``spec_loop.components`` (stream B-S1, task 2): the component read
through the members probe 20 verified. Every number is made up. No HYSYS."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from sketch2sim.optim.hysys.com_facts import load_registry
from sketch2sim.optim.spec_loop import __main__ as command
from sketch2sim.optim.spec_loop import components as comp


class _Components:
    def __init__(self, table):
        self.table, self.asked = table, []

    def Item(self, name):  # noqa: N802 - the COM name
        self.asked.append(name)
        if name not in self.table:
            raise RuntimeError("E_FAIL")
        return self.table[name]


def _session(table):
    items = _Components(table)
    package = SimpleNamespace(Components=items)
    packages = SimpleNamespace(Item=lambda i: package if i == 0 else None)
    case = SimpleNamespace(BasisManager=SimpleNamespace(FluidPackages=packages))
    return SimpleNamespace(case=case), items


class _Broken:
    @property
    def NormalBoilingPointValue(self):  # noqa: N802 - the COM name
        raise RuntimeError("E_FAIL")

    MolecularWeightValue = 50.0


def test_each_component_is_read_through_the_verified_members():
    session, items = _session(
        {
            "A": SimpleNamespace(
                NormalBoilingPointValue=60.5, MolecularWeightValue=40.0
            ),
            "B": SimpleNamespace(
                NormalBoilingPointValue=-32767.0, MolecularWeightValue=float("nan")
            ),
            "C": _Broken(),
        }
    )
    props = comp.read_properties(session, ["A", "B", "C", "D"])
    assert items.asked == ["A", "B", "C", "D"]
    assert props["A"] == {"tb_C": 60.5, "mw": 40.0, "source": comp.SOURCE}
    assert props["B"]["tb_C"] is None and props["B"]["mw"] is None
    assert set(props["B"]["errors"]) == {"tb_C", "mw"}
    assert props["C"]["tb_C"] is None and props["C"]["mw"] == 50.0
    assert props["C"]["errors"] == {"tb_C": "RuntimeError: E_FAIL"}
    assert props["D"]["errors"] == {"component": "RuntimeError: E_FAIL"}
    assert "probe 20" in comp.SOURCE and "section 31" in comp.SOURCE


def test_every_member_of_the_read_is_verified():
    registry = load_registry()
    for kind, member, access in comp.READS:
        assert registry.is_verified(kind, member, access), (kind, member, access)


def test_an_unverified_member_refuses_the_read_before_any_call():
    class Refusing:
        def require_verified(self, kind, member, access):
            raise RuntimeError(f"{kind}.{member} ({access}) is not verified")

    session, items = _session({})
    with pytest.raises(RuntimeError, match="is not verified"):
        comp.read_properties(session, ["A"], registry=Refusing())
    assert items.asked == []


def test_a_real_run_of_the_loop_stage_takes_the_read(monkeypatch):
    """The command wires the read for a run without stand-ins (``hooks`` None)."""
    seen = {}

    def fake_stage(folder, sheet, log, *, run_id, deps, watchdog, on_left):
        seen["properties"] = deps.properties
        seen["book"] = (deps.free_rounds, deps.book, deps.drawing_to_builder)
        return "ok"

    from sketch2sim.optim.spec_loop import stage

    monkeypatch.setattr(stage, "run_loop_stage", fake_stage)
    args = SimpleNamespace(
        image="x.png",
        settings="w.xlsx",
        reactions=None,
        free_rounds="on",
        drawing_to_builder=False,
        web=False,
    )
    code = command.stage_loop(
        SimpleNamespace(),
        None,
        args,
        lambda *a: None,
        run_id="r",
        hooks=None,
        gate=None,
        watchdog=None,
        seam={},
    )
    assert code == command.EXIT["ok"] and seen["properties"] is comp.read_properties
    assert seen["book"] == ("on", "closed", False)
