"""The pressure record (amendment 30, 30.7, item 5 (d); C-R's request 1 (b)): after
stage ``loop``, the ``export_parts`` event gives the pressure of the column's top stage
and the pressure of each product that leaves at the top, as HYSYS gives them in the
solved case, each under its own name, with the registry's word on its read. A value that
cannot be read, or HYSYS's empty value, is null with why. Made-up cases; no HYSYS, no
model call."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from sketch2sim.optim.spec_loop import stage

from .test_spec_loop_general_case import _events, _run_loop, neutral_chain

TRAY = "C-1/Main Tower"
BOTH = frozenset(
    {
        ("tray_section", "TopStagePressure", "get"),
        ("material_stream", "Pressure.GetValue", "call"),
    }
)


class _Variable:
    def __init__(self, value):
        self.value = value

    def GetValue(self, unit):  # noqa: N802 - the COM member's name
        if isinstance(self.value, Exception):
            raise self.value
        return self.value


class _Registry:
    def __init__(self, verified=BOTH):
        self.verified = verified

    def is_verified(self, kind, member, access):
        return (kind, member, access) in self.verified


def _lookup(top, streams=None):
    objects = {("tray_section", TRAY): SimpleNamespace(TopStagePressure=_Variable(top))}
    for name, pressure in (streams or {}).items():
        objects[("stream", name)] = SimpleNamespace(
            Temperature=_Variable(40.0),
            Pressure=_Variable(pressure),
            MolarFlow=_Variable(5.0),
        )
    return lambda kind, name: objects[(kind, name)]


def _record(lookup, registry=None, *, top_products, reads):
    return stage.column_pressures(
        lookup,
        registry or _Registry(),
        tray_section=TRAY,
        top_products=top_products,
        reads=reads,
    )


def _entry(stream, value, verified=True):
    return {
        "stream": stream,
        "member": "Pressure",
        "unit": "kPa",
        "value": value,
        "verified": verified,
    }


def test_the_top_stage_and_each_top_product_under_its_own_name():
    out = _record(
        _lookup(150.0),
        top_products={"distillate": "D", "overhead_vapour": "V"},
        reads={"D": {"Pressure": 140.0}, "V": {"Pressure": 139.5}},
    )
    assert out == {
        "top_stage": {
            "object": TRAY,
            "member": "TopStagePressure",
            "unit": "kPa",
            "value": 150.0,
            "verified": True,
        },
        "distillate": _entry("D", 140.0),
        "overhead_vapour": _entry("V", 139.5),
    }


def test_a_value_that_cannot_be_read_is_null_with_why():
    out = _record(
        _lookup(RuntimeError("the case is closed")),
        top_products={"distillate": "D"},
        reads={"D": {"Pressure": None}},
    )
    assert out["top_stage"]["value"] is None
    assert out["top_stage"]["why"] == "RuntimeError: the case is closed"
    assert out["distillate"] == {**_entry("D", None), "why": "not read"}


@pytest.mark.parametrize("empty", [-32767.0, float("nan"), float("inf")])
def test_hysyss_empty_value_is_null_as_unknown(empty):
    out = _record(
        _lookup(empty),
        top_products={"distillate": "D"},
        reads={"D": {"Pressure": empty}},
    )
    assert (out["top_stage"]["value"], out["top_stage"]["why"]) == (None, "unknown")
    assert out["distillate"] == {**_entry("D", None), "why": "unknown"}


def test_a_top_product_outside_the_exports_reads_is_read_here():
    out = _record(
        _lookup(150.0, {"D": 141.0}),
        top_products={"distillate": "D"},
        reads={"F": {"Pressure": 300.0}},
    )
    assert out["distillate"] == _entry("D", 141.0)


def test_a_top_product_the_case_does_not_hold_is_null_with_why():
    """Its lookup fails: the record says so, reads the other top product, and does not
    stop the export (C-R's review of edd73ed: the record is new code that reads HYSYS)."""
    out = _record(
        _lookup(150.0, {"V": 139.0}),
        top_products={"distillate": "D", "overhead_vapour": "V"},
        reads={"F": {"Pressure": 300.0}},
    )
    assert out["distillate"] == {
        **_entry("D", None),
        "why": "KeyError: ('stream', 'D')",
    }
    assert out["overhead_vapour"] == _entry("V", 139.0)
    assert out["top_stage"]["value"] == 150.0


def test_the_registrys_word_goes_with_each_read():
    out = _record(
        _lookup(150.0),
        _Registry(frozenset()),
        top_products={"distillate": "D"},
        reads={"D": {"Pressure": 140.0}},
    )
    assert out["top_stage"]["verified"] is False and out["top_stage"]["value"] == 150.0
    assert out["distillate"] == _entry("D", 140.0, verified=False)


def test_without_a_top_product_the_record_holds_the_top_stage_only():
    out = _record(_lookup(150.0), top_products={}, reads={})
    assert list(out) == ["top_stage"]


def test_the_top_products_are_the_top_roles_as_hysys_names():
    build = SimpleNamespace(
        column_products={
            "C1": {"distillate": "s3", "overhead_vapour": "s4", "bottoms": "s5"}
        },
        streams={"s3": "D", "s4": "V", "s5": "B"},
    )
    assert stage.top_products_of(build, "C1") == {
        "distillate": "D",
        "overhead_vapour": "V",
    }
    assert stage.top_products_of(build, "C2") == {}


# -- the stage ------------------------------------------------------------------------


@pytest.fixture
def chain(tmp_path):
    return neutral_chain(tmp_path)


def test_after_stage_loop_the_export_parts_event_gives_the_record(chain):
    """The neutral case: a partial condenser with a liquid distillate and an overhead
    vapour; the top stage at the answered 250 kPa. Each value is the stand-in's own."""
    code, _ = _run_loop(chain)
    assert code == 0
    (event,) = _events(chain, "export_parts")
    values, wiring = chain.fake.values, chain.fake.column_streams
    tray = f"{chain.fake.column_name}/Main Tower"
    assert event["pressures"] == {
        "top_stage": {
            "object": tray,
            "member": "TopStagePressure",
            "unit": "kPa",
            "value": values[(tray, "TopStagePressure")],
            "verified": True,
        },
        "distillate": _entry(
            wiring["distillate"], values[(wiring["distillate"], "Pressure")]
        ),
        "overhead_vapour": _entry(
            wiring["vapour"], values[(wiring["vapour"], "Pressure")]
        ),
    }
    assert event["pressures"]["top_stage"]["value"] == 250.0
