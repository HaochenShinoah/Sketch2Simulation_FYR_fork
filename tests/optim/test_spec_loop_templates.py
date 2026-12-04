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
from sketch2sim.optim.spec_loop.values_agent import (
    UnitObjects,
    fallback_fill,
    instances_for,
)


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
        row
        for slots in tpl.TEMPLATES.values()
        for slot in slots
        for row in slot.default_rows
    }
    assert named <= set(defaults)
    assert (
        defaults["PUMP-EFF"].value is None
        and defaults["PUMP-EFF"].rule == "keep_hysys_default"
    )
    assert defaults["HX-DP"].value == 41.0 and "Table 11.11" in defaults["HX-DP"].source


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
            _proposal(drop, 41.0, source="DEFAULT", ref="HX-DP"),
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
        "is 41.0" in p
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
    # an empty reference, for each source (REVIEW_C's R21: proposals.py refuses it)
    for source in ("answer", "llm", "DEFAULT"):
        problems = check_proposal(
            _proposal(slot, 120.0, source=source, ref=""), registry, slot, defaults
        )
        assert any("names no reference" in p for p in problems), (source, problems)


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
        if key != "RELEASE-S":
            assert rows[key]["source"] == "operational limit", key
        assert not forbidden.search(rows[key]["source"] + " " + rows[key]["note"]), key
    # the release deadline is three times the longest release measured (amendment 127,
    # 127.3, item 5 (b): 71.5 s, so 214.5 s, rounded up to 240 s); its source cell
    # names the measure
    release = rows["RELEASE-S"]
    assert float(release["value"]) == 240.0 >= 3 * 71.5
    assert "71.5 s" in release["source"] and "three times" in release["source"]


# -- an exchanger's pressure drop by service (amendment 22, 22.9, item 5) -------------------

RULE_5 = "Table 11.11 (Heuristics for Heat Exchangers), rule 5"


def test_the_exchanger_drop_has_a_row_for_each_service(defaults):
    assert defaults["HX-DP"].value == 41.0 and RULE_5 in defaults["HX-DP"].source
    phase = defaults["HX-DP-PHASE"]
    assert phase.value == 10.0 and RULE_5 in phase.source
    assert (phase.label, phase.quantity, phase.unit) == (
        "DEFAULT",
        "pressure_drop",
        "kPa",
    )
    for kind in ("heaterop", "coolerop"):
        drop = tpl.slot(kind, "pressure_drop")
        assert drop.default == "HX-DP"
        assert drop.default_rows == ("HX-DP", "HX-DP-PHASE")
    others = [
        slot
        for kind, slots in tpl.TEMPLATES.items()
        if kind not in ("heaterop", "coolerop")
        for slot in slots
    ]
    assert others and all(
        s.default_rows == ((s.default,) if s.default else ()) for s in others
    )


def _drum_case():
    """A heater and a cooler whose products go straight into flash drums (a side that
    boils, a side that condenses), a cooler whose product goes to a valve, the valve."""
    return [
        UnitObjects("H-1", "heaterop", "H-1", ("A1",), ("A2",), "QH-1"),
        UnitObjects("D-1", "flashtank", "D-1", ("A2",), ("A3", "A4")),
        UnitObjects("C-1", "coolerop", "C-1", ("A3",), ("A5",), "QC-1"),
        UnitObjects("V-1", "valveop", "V-1", ("A5",), ("A6",)),
        UnitObjects("C-2", "coolerop", "C-2", ("A4",), ("A7",), "QC-2"),
        UnitObjects("D-2", "flashtank", "D-2", ("A7",), ("A8", "A9")),
    ]


def test_an_exchanger_into_a_flash_drum_takes_the_row_for_a_change_of_phase(defaults):
    found = instances_for(_drum_case(), {}, partial_condenser=False, spec_names={})
    by_id = {i.id: i for i in found}
    assert by_id["H-1:pressure_drop"].slot.default == "HX-DP-PHASE"  # boils
    assert by_id["C-2:pressure_drop"].slot.default == "HX-DP-PHASE"  # condenses
    assert by_id["C-1:pressure_drop"].slot.default == "HX-DP"  # into a valve
    for unit in ("H-1", "C-1", "C-2"):
        rows = by_id[f"{unit}:pressure_drop"].slot.default_rows
        assert set(rows) == {"HX-DP", "HX-DP-PHASE"}
    changed = {"H-1:pressure_drop", "C-2:pressure_drop"}
    assert all(
        i.slot == tpl.slot(i.hysys_type, i.slot.name)
        for i in found
        if i.id not in changed
    )
    fill = fallback_fill(found, {}, defaults)
    got = {p.slot: (p.value, p.source, p.ref) for p in fill.proposals}
    assert got["H-1:pressure_drop"] == (10.0, "DEFAULT", "HX-DP-PHASE")
    assert got["C-2:pressure_drop"] == (10.0, "DEFAULT", "HX-DP-PHASE")
    assert got["C-1:pressure_drop"] == (41.0, "DEFAULT", "HX-DP")
    assert got["D-1:pressure_drop"] == (0.0, "DEFAULT", "VESSEL-DP")


def test_the_check_takes_either_row_of_an_exchanger_drop_and_neither_elsewhere(
    registry, defaults
):
    drop = tpl.slot("heaterop", "pressure_drop")
    for value, ref in ((41.0, "HX-DP"), (10.0, "HX-DP-PHASE")):
        proposal = _proposal(drop, value, source="DEFAULT", ref=ref)
        assert check_proposal(proposal, registry, drop, defaults) == []
    found = instances_for(_drum_case(), {}, partial_condenser=False, spec_names={})
    boils = {i.id: i for i in found}["H-1:pressure_drop"].slot
    proposal = _proposal(boils, 41.0, source="DEFAULT", ref="HX-DP")
    assert check_proposal(proposal, registry, boils, defaults) == []
    wrong = _proposal(drop, 41.0, source="DEFAULT", ref="HX-DP-PHASE")
    assert any("is 10.0" in p for p in check_proposal(wrong, registry, drop, defaults))
    vessel = tpl.slot("flashtank", "pressure_drop")
    elsewhere = _proposal(vessel, 10.0, source="DEFAULT", ref="HX-DP-PHASE")
    assert any(
        "takes DEFAULT 'VESSEL-DP', not 'HX-DP-PHASE'" in p
        for p in check_proposal(elsewhere, registry, vessel, defaults)
    )


def test_a26_an_llm_values_ref_is_held_against_its_call_id(registry, defaults):
    """Amendment 26, 26.5, item 6 (a) (part P5's finding): the reference of a value of
    source ``llm`` is the harness's call id, which the code sets. Given the call id of
    the call that gave the value, the check refuses any other reference (the model's own
    label among them), and an llm value in a write that names no call (None). Left out,
    as before the call's id is known, the reference is held against no call id."""
    slot = tpl.slot("heaterop", "outlet_temperature")
    own = _proposal(slot, 120.0, source="llm", ref="A1-2")
    assert check_proposal(own, registry, slot, defaults, call_id="A1-2") == []
    label = _proposal(slot, 120.0, source="llm", ref="estimate-1")
    (problem,) = check_proposal(label, registry, slot, defaults, call_id="A1-2")
    assert "'A1-2'" in problem and "'estimate-1'" in problem
    assert any(
        "no model call" in p
        for p in check_proposal(own, registry, slot, defaults, call_id=None)
    )
    assert check_proposal(label, registry, slot, defaults) == []
    answer = _proposal(slot, 120.0, ref="a01")  # another source keeps its own ref
    assert check_proposal(answer, registry, slot, defaults, call_id="A1-2") == []
    assert check_proposal(answer, registry, slot, defaults, call_id=None) == []
