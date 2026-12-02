"""Stand-in tests of ``spec_loop.templates`` and ``spec_loop.proposals`` (stream B-S1, step 5;
amendment 4, items 4 and 5). The registry is the real ``hysys_com_facts.json``; every
number is made up for the test.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from sketch2sim.optim.hysys.com_facts import load_registry
from sketch2sim.optim.spec_loop import templates as tpl
from sketch2sim.optim.spec_loop.proposals import Proposal, check_proposal
from sketch2sim.optim.spec_loop.values_agent import UnitObjects, instances_for


@pytest.fixture(scope="module")
def registry():
    return load_registry()


@pytest.fixture(scope="module")
def defaults():
    return tpl.load_defaults()


def test_every_slot_names_a_verified_member_or_its_probe(registry):
    pending = []
    for hysys_type, slots in tpl.TEMPLATES.items():
        for slot in slots:
            if slot.pending:
                pending.append((hysys_type, slot.name, slot.pending))
                continue
            assert registry.is_verified(slot.object_kind, slot.member, slot.access), (
                hysys_type,
                slot.name,
            )
    assert pending == []  # probe 20 verified the valve's own pressure drop


def test_each_group_offers_one_of_several_slots():
    for hysys_type, slots in tpl.TEMPLATES.items():
        groups = {}
        for slot in slots:
            if slot.group:
                groups.setdefault(slot.group, []).append(slot.name)
        assert all(len(names) >= 2 for names in groups.values()), hysys_type


def test_a_tank_is_a_unit_type_with_no_slot():
    """B-S2's request of 2 Dec, 14:58: stage ``basis`` takes the chain's unit types from the
    keys of ``TEMPLATES`` but ``feed``; a tank is one of them and, like a mixer, takes no
    value from the builder, so no slot is bound to it."""
    assert tpl.TEMPLATES["tankop"] == () and tpl.TEMPLATES["mixerop"] == ()
    assert "tankop" in set(tpl.TEMPLATES) - {"feed"}
    tank = UnitObjects("T-9 Tank", "tankop", "T-9", ("Feed A",), ("Liquid A", "Vent A"))
    assert instances_for([tank], {}, partial_condenser=False, spec_names={}) == []


def test_every_default_row_is_labelled_and_sourced(defaults):
    assert defaults and all(
        row.label == "DEFAULT" and row.source for row in defaults.values()
    )
    named = {
        slot.default
        for slots in tpl.TEMPLATES.values()
        for slot in slots
        if slot.default
    }
    assert named <= set(defaults)
    assert (
        defaults["PUMP-EFF"].value is None
        and defaults["PUMP-EFF"].rule == "keep_hysys_default"
    )
    assert defaults["HX-DP"].value == 20.0 and "Table 11.11" in defaults["HX-DP"].source


def _proposal(slot, value, *, source="answer", ref="a01", unit=None, kind=None):
    return Proposal(
        kind or slot.object_kind,
        "U-1",
        slot.member,
        slot.access,
        value,
        slot.unit if unit is None else unit,
        source,
        ref,
        slot.name,
    )


def test_a_good_proposal_passes(registry, defaults):
    slot = tpl.slot("heaterop", "outlet_temperature")
    assert check_proposal(_proposal(slot, 120.0), registry, slot, defaults) == []
    drop = tpl.slot("heaterop", "pressure_drop")
    assert (
        check_proposal(
            _proposal(drop, 20.0, source="DEFAULT", ref="HX-DP"),
            registry,
            drop,
            defaults,
        )
        == []
    )


def test_each_fault_is_reported(registry, defaults):
    slot = tpl.slot("heaterop", "outlet_temperature")
    # a member of the type library only (DutyValue's put is verified since probe 20)
    refused = Proposal(
        "heater",
        "U-1",
        "ProductTemperatureValue",
        "put",
        120.0,
        "C",
        "llm",
        "c1",
        "outlet_temperature",
    )
    assert any(
        "not verified" in p for p in check_proposal(refused, registry, slot, defaults)
    )
    assert any(
        "unit" in p
        for p in check_proposal(
            _proposal(slot, 120.0, unit="K"), registry, slot, defaults
        )
    )
    assert any(
        "outside" in p
        for p in check_proposal(_proposal(slot, 5000.0), registry, slot, defaults)
    )
    assert any(
        "source" in p
        for p in check_proposal(
            _proposal(slot, 120.0, source="guess"), registry, slot, defaults
        )
    )
    drop = tpl.slot("heaterop", "pressure_drop")
    assert any(
        "no row" in p
        for p in check_proposal(
            _proposal(drop, 20.0, source="DEFAULT", ref="NOPE"),
            registry,
            drop,
            defaults,
        )
    )
    assert any(
        "is 20.0" in p
        for p in check_proposal(
            _proposal(drop, 30.0, source="DEFAULT", ref="HX-DP"),
            registry,
            drop,
            defaults,
        )
    )
    eff = tpl.slot("pumpop", "efficiency")
    assert any(
        "writes no value" in p
        for p in check_proposal(
            _proposal(eff, 75.0, source="DEFAULT", ref="PUMP-EFF"),
            registry,
            eff,
            defaults,
        )
    )


def test_a_pending_member_is_refused_until_its_probe(registry, defaults):
    import dataclasses

    verified = tpl.slot("valveop", "pressure_drop")
    assert (
        check_proposal(_proposal(verified, 100.0), registry, verified, defaults) == []
    )
    slot = dataclasses.replace(verified, pending="P99")
    assert any(
        "waits for probe P99" in p
        for p in check_proposal(_proposal(slot, 100.0), registry, slot, defaults)
    )


def test_fractions_must_sum_to_one(registry, defaults):
    slot = tpl.slot("feed", "composition")
    assert check_proposal(_proposal(slot, [0.25, 0.75]), registry, slot, defaults) == []
    assert any(
        "sums to" in p
        for p in check_proposal(_proposal(slot, [0.25, 0.5]), registry, slot, defaults)
    )
    splits = tpl.slot("teeop", "splits")
    assert any(
        "outside [0, 1]" in p
        for p in check_proposal(
            _proposal(splits, [1.5, -0.5]), registry, splits, defaults
        )
    )


def test_the_start_pair_of_a_made_up_feed_is_the_hand_calculation():
    calls = []

    def default_reflux(alpha, x_feed, x_distillate):
        calls.append((alpha, x_feed, x_distillate))
        return SimpleNamespace(reflux_ratio=1.5, rule="case_basis.default_reflux")

    pair = tpl.start_pair(
        200.0,
        0.4,
        0.95,
        alpha=2.5,
        case_basis=SimpleNamespace(default_reflux=default_reflux),
    )
    # by hand: D = F z / x_D = 200 x 0.4 / 0.95 = 84.2105... kmol/h
    assert pair["distillate_kgmole_h"] == pytest.approx(84.2105263)
    assert pair["reflux_ratio"] == 1.5 and calls == [(2.5, 0.4, 0.95)]
    with pytest.raises(ValueError):
        tpl.start_pair(200.0, 1.2, 0.95, alpha=2.5, case_basis=None)


def test_a_taller_column_gets_a_deadline_at_least_as_long(defaults):
    assert (
        tpl.release_deadline_s(40, defaults)
        >= tpl.release_deadline_s(10, defaults)
        >= 120.0
    )
    assert (
        tpl.column_cap(defaults) == 1000
        and tpl.column_cap(defaults, final=True) == 10000
    )


def test_the_partial_condensers_third_specification():
    slots = {s.name: s for s in tpl.TEMPLATES["distillation"]}
    third = slots["condenser_temperature"]
    assert third.partial_only and third.unit == "C" and third.member == "Goal.SetValue"
    assert tpl.CONDENSER_TYPE_CODES == {"total": 1}


def test_the_operational_limits_and_the_new_rows_name_their_source():
    """Task 5 (g): COLUMN-STAGES-MIN/MAX and COLUMN-CAP-MIN/MAX exist, each with its
    source; the operational limits name no brief section, probe, run folder or case."""
    import csv
    import re
    from pathlib import Path

    path = Path(tpl.__file__).with_name("defaults.csv")
    rows = {r["id"]: r for r in csv.DictReader(path.open(encoding="utf-8"))}
    for key in (
        "COLUMN-STAGES-MIN",
        "COLUMN-STAGES-MAX",
        "COLUMN-CAP-MIN",
        "COLUMN-CAP-MAX",
    ):
        assert rows[key]["source"].strip() and rows[key]["value"].strip()
    assert float(rows["COLUMN-STAGES-MIN"]["value"]) < float(
        rows["COLUMN-STAGES-MAX"]["value"]
    )
    assert float(rows["COLUMN-CAP-MIN"]["value"]) <= float(
        rows["COLUMN-CAP-MAX"]["value"]
    )
    forbidden = re.compile(
        r"brief|probe|run 6|runs[\/]|amendment|registry|cs4|oracle", re.I
    )
    for key in (
        "RELEASE-S",
        "RELEASE-PER-STAGE-S",
        "COLUMN-CAP-START",
        "COLUMN-CAP-FINAL",
        "COLUMN-CAP-MIN",
        "COLUMN-CAP-MAX",
    ):
        assert rows[key]["source"] == "operational limit", key
        assert not forbidden.search(rows[key]["source"] + " " + rows[key]["note"]), key
