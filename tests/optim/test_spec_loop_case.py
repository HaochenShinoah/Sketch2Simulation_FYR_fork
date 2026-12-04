"""Stand-in tests of ``spec_loop.case`` (stream B-S1, steps 8 and 9).

D0's record comes from the command's ``--stage fork`` and ``--stage d0`` with ``--fake``
on the crop-shaped stand-in (``b_s1_helpers``); the answer sheet is the committed draft
sheet of the development case Oracle 2. The expected slots follow from the sheet's
answers by the module's rules (an exchanger's drop is the difference of two answered
pressures, a flash drum's the difference through an unanswered drum at its DEFAULT 0 kPa,
the column's top pressure the reflux drum's plus the condenser's DEFAULT drop). No
HYSYS, no model call.
"""

from __future__ import annotations

import contextlib
import copy
import hashlib
import json
from pathlib import Path

import pytest

from sketch2sim.optim.settings import loader
from sketch2sim.optim.spec_loop import __main__ as command
from sketch2sim.optim.spec_loop import answers as fmt
from sketch2sim.optim.spec_loop import case as cs
from sketch2sim.optim.spec_loop import d0_driver as drv
from sketch2sim.optim.spec_loop.templates import load_defaults
from sketch2sim.optim.spec_loop.values_agent import fallback_fill, instances_for

from . import b_s1_helpers as helpers
from .standin_fork_build import guard_real_hysys

ROOT = Path(__file__).resolve().parents[2]
ORACLE2 = ROOT / "docs" / "optimization" / "sprint" / "oracle2"


@pytest.fixture(scope="module")
def crop(tmp_path_factory):
    """D0's record of the stand-in crop, the fork's build and IR, and the sheet."""
    guard = guard_real_hysys()
    next(guard)
    try:
        tmp_path = tmp_path_factory.mktemp("case")
        protected_dir = tmp_path / "protected"
        protected_dir.mkdir()
        protected = {}
        for name in command.PROTECTED:
            data = f"made-up {name}".encode()
            (protected_dir / name).write_bytes(data)
            protected[name] = hashlib.sha256(data).hexdigest()
        world, factory = helpers.crop_world()
        hooks = command.Hooks(
            fork_build=helpers.write_crop_build,
            session_factory=factory,
            process_table=world.table,
            protected_dir=protected_dir,
            protected=protected,
            timeouts={k: 60.0 for k in command.D0_TIMEOUTS},
        )
        folder = tmp_path / "runs" / "new_oracle2" / "r1"
        argv = [
            "--case",
            "oracle2",
            "--image",
            str(ORACLE2 / "cs4_separation.png"),
            "--answers",
            str(ORACLE2 / "answers.json"),
            "--settings",
            str(loader.TEMPLATE_PATH),
            "--run-folder",
            str(folder),
            "--marker",
            str(tmp_path / "logs" / "notes_B" / "HYSYS_IN_USE_B-S1.md"),
            "--deadline-min",
            "30",
            "--fake",
        ]
        for stage in ("fork", "d0"):
            assert command.main([*argv, "--stage", stage], hooks=hooks) == 0
        record = json.loads(
            next((folder / "d0").glob("*/d0_record.json")).read_text(encoding="utf-8")
        )
        build = drv.read_fork_build(folder / "fork" / "outputs" / drv.SCRIPT_NAME)
        view = json.loads(
            (folder / "fork" / "logs" / "step7_unit_view.json").read_text(
                encoding="utf-8"
            )
        )
        sheet = fmt.load_answers(ORACLE2 / "answers.json")
        yield record, build, view, sheet
    finally:
        with contextlib.suppress(StopIteration):
            next(guard)


def _case(crop, **changes):
    record, build, view, sheet = crop
    case = cs.case_from_d0(record, build, sheet, unit_view=changes.get("view", view))
    instances = instances_for(
        case.units,
        case.feeds,
        partial_condenser=case.partial,
        spec_names=case.spec_names,
    )
    return case, instances


def test_the_case_comes_from_d0s_record_and_the_forks_ir(crop):
    case, _ = _case(crop)
    assert (case.column_label, case.partial, case.drum) == ("T-101", True, "V-104")
    assert case.folded_overhead == {"E-104", "V-104", "P-102A/B"}
    assert case.feeds == {"Section Feed": "9"}
    assert case.spec_names["purity"] == "Benzene Purity"
    assert case.spec_names["recovery"] == "Benzene Recovery"
    assert case.spec_names["condenser_temperature"] == "Condenser Temperature"
    labels = [u.label for u in case.units]
    assert labels == [
        "E-102",
        "V-102",
        "TEE_FROM_V-102_OVERHEAD",
        "C-101A/B",
        "V-103",
        "E-103",
        "T-101",
        "E-105",
    ]
    e102 = case.units[0]
    assert e102.energy == "Q-E-102" and e102.products == ("Cooled Feed",)
    assert case.plan.columns == (case.column,)


def test_a_unit_substituted_by_one_operation_is_labelled_by_its_id(crop):
    """The review of R-S1's request 13, item 2: a fired heater built as a heater has
    ``objects`` in D0's handle table, not ``hysys_name``. Before, its operation kept its
    HYSYS name as label, so the export found neither D0's tag nor its energy stream
    under the unit's id."""
    record, build, view, sheet = crop
    record = copy.deepcopy(record)
    handle = record["handle_table"]["units"]["E-103"]
    name = handle.pop("hysys_name")
    handle["objects"] = [{"hysys_name": name, "type": handle.get("type")}]
    handle["substituted_by"] = "fired_heater_as_heater"
    case = cs.case_from_d0(record, build, sheet, unit_view=view)
    (unit,) = [u for u in case.units if u.name == name]
    assert unit.label == "E-103"
    assert unit.energy == record["tags"]["E-103"]["hysys_name"]
    # several operations keep their own names (the beds of a reactor)
    two = {"objects": [{"hysys_name": "Bed 1"}, {"hysys_name": "Bed 2"}]}
    assert cs.unit_labels({"R-101": two, "E-103": {"hysys_name": name}}) == {
        name: "E-103"
    }


def test_the_answers_fill_the_slots_by_rule(crop):
    case, instances = _case(crop)
    record, build, view, sheet = crop
    mapped = cs.answers_by_slot(case, sheet, build, slot_ids={i.id for i in instances})
    ids = {slot: entry["id"] for slot, entry in mapped.by_slot.items()}
    assert ids == {
        "9:temperature": "a09",
        "9:pressure": "a10",
        "9:molar_flow": "a07",
        "9:composition": "a08",
        "E-102:outlet_temperature": "a11",
        "E-102:pressure_drop": "a10-a12",
        "C-101A/B:outlet_pressure": "a13",
        "V-103:pressure_drop": "a12-VESSEL-DP-a14",
        "E-103:outlet_temperature": "a15",
        "E-103:pressure_drop": "a14-a16",
        "E-105:outlet_temperature": "a21",
        "T-101:top_pressure": "a19+CONDENSER-DP",
        "T-101:bottom_pressure": "a19+CONDENSER-DP+a18",
        "T-101:condenser_temperature": "a23",
        "T-101:final_purity": "a06",
    }
    values = {k: v["value"] for k, v in mapped.derived.items()}
    assert values == pytest.approx(
        {
            "a10-a12": 10.0,
            "a12-VESSEL-DP-a14": 2110.0,
            "a14-a16": 20.0,
            "a19+CONDENSER-DP": 250.0,
            "a19+CONDENSER-DP+a18": 280.0,
        }
    )
    assert all(v["unit"] == "kPa" and v["derived"] for v in mapped.derived.values())
    assert [u["id"] for u in mapped.unmapped] == ["a17", "a20", "a22"]


def _feed_relabelled(sheet: fmt.AnswerSheet, label: str, other: str) -> fmt.AnswerSheet:
    """The sheet with each answer at the feed stream ``label`` placed at ``other``."""
    data = copy.deepcopy(dict(sheet.data))
    for entry in data["values"]:
        loc = entry.get("location") or {}
        if loc.get("kind") == "stream" and loc.get("role") == "feed":
            if loc.get("label") == label:
                loc["label"] = other
    return fmt.AnswerSheet(path=sheet.path, sha256=sheet.sha256, data=data)


def test_a_feed_answer_by_the_feeds_key_or_name_fills_the_feeds_slots(crop):
    """Amendment 70, 70.7, item 1 (c) (FIRST_ATTEMPT_RISKS.md, F3-5): a feed answer
    whose label is not the feed's own label is met to the feed by ``match_stream``, as
    other streams' answers are: by the fork's key or by the stream's name. The slots and
    the derivations are those of the feed's own label."""
    case, instances = _case(crop)
    record, build, view, sheet = crop
    ids = {i.id for i in instances}
    before = cs.answers_by_slot(case, sheet, build, slot_ids=ids)
    (label,) = set(case.feeds.values())  # the stand-in's one feed
    (key,) = [k for k, name in build.streams.items() if case.feeds.get(name) == label]
    assert key != label and any(slot.startswith(f"{label}:") for slot in before.by_slot)
    for other in (key, build.streams[key], build.streams[key].upper()):
        assert other not in set(case.feeds.values())
        moved = _feed_relabelled(sheet, label, other)
        assert moved.data != sheet.data
        after = cs.answers_by_slot(case, moved, build, slot_ids=ids)
        assert _ids(after) == _ids(before), other
        assert after.unmapped == before.unmapped


def test_an_answer_under_the_feeds_own_label_wins_over_one_met_by_match_stream(crop):
    """Two answers for one feed slot, one under the feed's own label and one under the
    fork's key of the feed: the one under the feed's own label fills the slot in either
    order, and the other is listed in ``unmapped`` (the review of c0efd1e6, nit 1)."""
    case, instances = _case(crop)
    record, build, view, sheet = crop
    ids = {i.id for i in instances}
    (label,) = set(case.feeds.values())
    (key,) = [k for k, name in build.streams.items() if case.feeds.get(name) == label]
    before = cs.answers_by_slot(case, sheet, build, slot_ids=ids)
    slot = next(s for s in _ids(before) if s.startswith(f"{label}:"))
    own = next(
        e for e in sheet.data["values"] if str(e.get("id")) == _ids(before)[slot]
    )
    other = copy.deepcopy(dict(own))
    other["id"] = "qz91"
    other["location"] = dict(other["location"], label=key)
    for first_own in (True, False):
        data = copy.deepcopy(dict(sheet.data))
        values = list(data["values"])
        values.insert(values.index(own) + (1 if first_own else 0), other)
        data["values"] = values
        both = fmt.AnswerSheet(path=sheet.path, sha256=sheet.sha256, data=data)
        after = cs.answers_by_slot(case, both, build, slot_ids=ids)
        assert _ids(after) == _ids(before), first_own
        assert "qz91" in {u["id"] for u in after.unmapped}


def test_a_feed_answer_that_meets_no_feed_still_fills_nothing(crop):
    case, instances = _case(crop)
    record, build, view, sheet = crop
    ids = {i.id for i in instances}
    before = cs.answers_by_slot(case, sheet, build, slot_ids=ids)
    (label,) = set(case.feeds.values())
    moved = _feed_relabelled(sheet, label, "QZ-404")
    after = cs.answers_by_slot(case, moved, build, slot_ids=ids)
    gone = {slot for slot in _ids(before) if slot.startswith(f"{label}:")}
    assert gone and not gone & set(_ids(after))
    assert {u["id"] for u in after.unmapped} > {u["id"] for u in before.unmapped}


def test_the_fallback_fills_every_slot_but_those_the_loop_or_the_filler_owns(crop):
    case, instances = _case(crop)
    record, build, view, sheet = crop
    mapped = cs.answers_by_slot(case, sheet, build, slot_ids={i.id for i in instances})
    result = fallback_fill(
        instances,
        mapped.by_slot,
        load_defaults(),
        composition_order=case.component_order,
    )
    by_slot = {p.slot: p for p in result.proposals}
    assert by_slot["E-102:pressure_drop"].value == pytest.approx(10.0)
    assert by_slot["E-102:pressure_drop"].ref == "a10-a12"
    assert by_slot["E-105:pressure_drop"].source == "DEFAULT"
    assert by_slot["T-101:top_pressure"].value == pytest.approx(250.0)
    composition = by_slot["9:composition"].value
    assert len(composition) == len(case.component_order) and sum(
        composition
    ) == pytest.approx(1.0, abs=1e-6)
    asked = sorted(q["slot"] for q in result.questions)
    assert asked == [
        "T-101:condenser_type",
        "T-101:final_recovery",
        "T-101:final_reflux_ratio",
        "T-101:start_distillate_rate",
        "T-101:start_reflux_ratio",
        "TEE_FROM_V-102_OVERHEAD:splits",
    ]


def test_a_tees_splits_slot_keeps_the_order_of_the_tees_products_in_d0s_record(crop):
    """A tee's splits slot names the tee's products in the order of D0's record, which reads
    them from HYSYS's ``AttachedProducts``, the order in which ``SplitsValue`` takes its
    fractions; the case reorders nothing on the way, whichever the order (request 11,
    point 3: the second try of the whole case, 4 Dec)."""
    record, build, view, sheet = crop
    for flip in (False, True):
        given = copy.deepcopy(record)
        operations = given["structure_operations"]
        (tee,) = [n for n, op in operations.items() if op.get("type") == "teeop"]
        if flip:
            operations[tee]["products"] = operations[tee]["products"][::-1]
        case = cs.case_from_d0(given, build, sheet, unit_view=view)
        instances = instances_for(
            case.units,
            case.feeds,
            partial_condenser=case.partial,
            spec_names=case.spec_names,
        )
        (split,) = [i for i in instances if i.slot.name == "splits"]
        assert split.unit == tee and len(split.products) == 2
        assert split.products == tuple(operations[tee]["products"])


def test_without_the_forks_overhead_fields_there_is_no_drum(crop):
    record, build, view, sheet = crop
    plain = copy.deepcopy(view)
    for unit in plain["units_unit_view"]:
        unit.pop("hysys_overrides", None)
        for stream in unit.get("streams_out") or []:
            stream.pop("integrated_via", None)
    case, instances = _case(crop, view=plain)
    assert case.drum is None and case.folded_overhead == set()
    mapped = cs.answers_by_slot(case, sheet, build, slot_ids={i.id for i in instances})
    assert "T-101:top_pressure" not in mapped.by_slot
    assert "T-101:condenser_temperature" not in mapped.by_slot
    assert {"a17", "a19", "a23"} <= {u["id"] for u in mapped.unmapped}


def test_an_answered_overhead_stream_gives_the_top_pressure(crop):
    """The overhead stream's answered pressure is the column's top pressure. Beside the
    reflux drum's answered pressure (2.5 bar) the condenser's drop is then their
    difference (amendment 26, 26.4, item 5), so the stream is answered above it here; one
    below it is a named stop (the tests of 26.4 below)."""
    record, build, view, sheet = crop
    data = copy.deepcopy(sheet.data)
    data["values"].append(
        {
            "id": "a90",
            "quantity": "pressure",
            "location": {"kind": "stream", "label": "S19", "role": "internal"},
            "value": 2.6,
            "unit": "bar",
            "pressure_basis": "absolute",
            "source": "answer",
            "source_ref": "made_up",
        }
    )
    changed = fmt.AnswerSheet(sheet.path, sheet.sha256, data)
    case, instances = _case(crop)
    column = case.column_label
    mapped = cs.answers_by_slot(
        case, changed, build, slot_ids={i.id for i in instances}
    )
    assert mapped.by_slot[f"{column}:top_pressure"]["id"] == "a90"
    assert mapped.by_slot[f"{column}:bottom_pressure"]["value"] == pytest.approx(290.0)
    drop = mapped.by_slot[f"{column}:condenser_pressure_drop"]
    assert drop["id"] == "a90-a19" and drop["value"] == pytest.approx(10.0)


# -- R25: a column's pressure given by its part (REVIEW_C.md's R25; amendment 21A) --------


def _without_drum(crop):
    """The crop's step 7 without the fork's overhead fields: no reflux drum, so no top
    pressure comes from a drum (a column whose condenser the drawing shows as no unit)."""
    record, build, view, sheet = crop
    plain = copy.deepcopy(view)
    for unit in plain["units_unit_view"]:
        unit.pop("hysys_overrides", None)
        for stream in unit.get("streams_out") or []:
            stream.pop("integrated_via", None)
    return plain


def _on_parts(sheet, *entries):
    """The sheet with made-up answers on the column T-101, each at its ``part`` (none:
    on the column as a whole), in bar."""
    data = copy.deepcopy(sheet.data)
    for ident, quantity, part, value in entries:
        location = {"kind": "column", "label": "T-101"}
        if part:
            location["part"] = part
        entry = {
            "id": ident,
            "quantity": quantity,
            "location": location,
            "value": value,
            "unit": "bar",
            "source": "answer",
            "source_ref": "made_up",
        }
        if quantity == "pressure":
            entry["pressure_basis"] = "absolute"
        data["values"].append(entry)
    return fmt.AnswerSheet(sheet.path, sheet.sha256, data)


def _ids(mapped) -> dict[str, str]:
    return {slot: str(entry.get("id")) for slot, entry in mapped.by_slot.items()}


def test_r25_the_top_and_bottom_pressures_by_part_fill_the_columns_pressures(crop):
    """R25: a pressure on the column at part ``top`` or ``bottom`` fills the column's top
    or bottom pressure, so that with the agents off the fallback fills the top pressure
    and the stage does not stop at ``no_top_pressure``. The bottom pressure answered by
    part is taken as given, not the top plus the column's drop."""
    record, build, view, sheet = crop
    case, instances = _case(crop, view=_without_drum(crop))
    ids = {i.id for i in instances}
    # control: without a drum and without a value by part, no top pressure is mapped
    assert "T-101:top_pressure" not in cs.answers_by_slot(case, sheet, build).by_slot
    changed = _on_parts(
        sheet, ("a91", "pressure", "top", 2.6), ("a92", "pressure", "bottom", 2.95)
    )
    mapped = cs.answers_by_slot(case, changed, build, slot_ids=ids)
    got = _ids(mapped)
    assert (got.get("T-101:top_pressure"), got.get("T-101:bottom_pressure")) == (
        "a91",
        "a92",
    )
    # the column's drop a18 then enters no derivation: listed, never dropped silently
    assert "a18" in {u["id"] for u in mapped.unmapped}
    result = fallback_fill(
        instances,
        mapped.by_slot,
        load_defaults(),
        composition_order=case.component_order,
    )
    by_slot = {p.slot: p for p in result.proposals}
    assert by_slot["T-101:top_pressure"].value == pytest.approx(260.0)
    assert by_slot["T-101:top_pressure"].ref == "a91"
    assert by_slot["T-101:bottom_pressure"].value == pytest.approx(295.0)
    assert "T-101:top_pressure" not in {q["slot"] for q in result.questions}


def test_r25_a_condenser_pressure_gives_the_top_pressure_through_the_condensers_drop(
    crop,
):
    """R25: a pressure on the column at part ``condenser`` gives the top pressure as the
    condenser's pressure plus the condenser's drop: the drop answered on the column at
    part ``condenser``, else its DEFAULT row (``CONDENSER-DP``), each a derived entry
    with both ids. A drop at part ``condenser`` or ``reboiler`` fills that part's drop,
    never the column's; a drop on the column without a part stays the column's."""
    record, build, view, sheet = crop
    case, instances = _case(crop, view=_without_drum(crop))
    ids = {i.id for i in instances}
    alone = _on_parts(sheet, ("a93", "pressure", "condenser", 2.4))
    mapped = cs.answers_by_slot(case, alone, build, slot_ids=ids)
    top = mapped.by_slot.get("T-101:top_pressure") or {}
    assert top.get("id") == "a93+CONDENSER-DP"
    assert top.get("derived") and top.get("value") == pytest.approx(240.0)
    # the bottom: that top plus the column's drop a18 (0.3 bar)
    bottom = mapped.by_slot.get("T-101:bottom_pressure") or {}
    assert bottom.get("id") == "a93+CONDENSER-DP+a18"
    assert bottom.get("value") == pytest.approx(270.0)
    drops = _on_parts(
        sheet,
        ("a93", "pressure", "condenser", 2.4),
        ("a94", "pressure_drop", "condenser", 0.15),
        ("a95", "pressure_drop", "reboiler", 0.1),
    )
    mapped = cs.answers_by_slot(case, drops, build, slot_ids=ids)
    got = _ids(mapped)
    assert got.get("T-101:top_pressure") == "a93+a94"
    assert mapped.by_slot["T-101:top_pressure"]["value"] == pytest.approx(255.0)
    assert got.get("T-101:condenser_pressure_drop") == "a94"
    assert got.get("T-101:reboiler_pressure_drop") == "a95"
    assert got.get("T-101:bottom_pressure") == "a93+a94+a18"
    assert mapped.by_slot["T-101:bottom_pressure"]["value"] == pytest.approx(285.0)
    assert not {"a93", "a94", "a95", "a18"} & {u["id"] for u in mapped.unmapped}


def test_r25_a_top_pressure_answered_wins_over_a_derived_one(crop):
    """R25, the order: an answered top pressure (the overhead stream's, then the column's
    at part ``top``) wins over one derived from the reflux drum's or the condenser's
    pressure. Since amendment 26 (26.4, item 5) such a pressure beside it gives the
    condenser's drop, and two of them must agree; the one held against the other is
    listed in ``unmapped`` with why."""
    record, build, view, sheet = crop
    case, instances = _case(crop)  # with the reflux drum V-104
    ids = {i.id for i in instances}
    # control: the drum's pressure a19 gives the top pressure
    assert _ids(cs.answers_by_slot(case, sheet, build, slot_ids=ids)).get(
        "T-101:top_pressure"
    ) == ("a19+CONDENSER-DP")
    changed = _on_parts(
        sheet, ("a91", "pressure", "top", 2.6), ("a93", "pressure", "condenser", 2.5)
    )
    mapped = cs.answers_by_slot(case, changed, build, slot_ids=ids)
    got = _ids(mapped)
    column = case.column_label
    assert got.get(f"{column}:top_pressure") == "a91"
    assert got.get(f"{column}:bottom_pressure") == "a91+a18"
    assert mapped.by_slot[f"{column}:bottom_pressure"]["value"] == pytest.approx(290.0)
    # 26.4, item 5: the drum's pressure a19 beside the answered top gives the condenser's
    # drop; the condenser's pressure a93, held against it by the same relation, agrees
    assert got.get(f"{column}:condenser_pressure_drop") == "a91-a19"
    unmapped = {u["id"]: u["reason"] for u in mapped.unmapped}
    assert "a19" not in unmapped and "agree" in unmapped["a93"]


def test_r25_the_reflux_drums_pressure_goes_through_an_answered_condenser_drop(crop):
    """R25: the condenser's drop answered on the column at part ``condenser`` replaces its
    DEFAULT row in the top pressure derived from the reflux drum's pressure too, so the
    condenser's drop slot and the top pressure agree. The drum's pressure comes before a
    condenser pressure given on the column (today's rule for a sheet with a drum), and
    that one is then listed in ``unmapped``."""
    record, build, view, sheet = crop
    case, instances = _case(crop)  # with the reflux drum V-104 (a19, 2.5 bar)
    ids = {i.id for i in instances}
    changed = _on_parts(
        sheet,
        ("a93", "pressure", "condenser", 2.4),
        ("a94", "pressure_drop", "condenser", 0.15),
    )
    mapped = cs.answers_by_slot(case, changed, build, slot_ids=ids)
    got = _ids(mapped)
    assert got.get("T-101:top_pressure") == "a19+a94"
    assert mapped.by_slot["T-101:top_pressure"]["value"] == pytest.approx(265.0)
    assert got.get("T-101:condenser_pressure_drop") == "a94"
    assert got.get("T-101:bottom_pressure") == "a19+a94+a18"
    assert mapped.by_slot["T-101:bottom_pressure"]["value"] == pytest.approx(295.0)
    assert "a93" in {u["id"] for u in mapped.unmapped}
    assert not {"a19", "a94", "a18"} & {u["id"] for u in mapped.unmapped}


def test_a_gauge_pressure_is_made_absolute_or_listed_with_why(crop):
    """Review 3, should-fix 9: by case_basis.to_kpa_abs, or not at all, with why."""
    case, instances = _case(crop)
    record, build, view, sheet = crop
    gauge = copy.deepcopy(sheet)
    entry = next(
        e
        for _, e in gauge.entries()
        if e.get("quantity") == "pressure" and e["location"].get("label") == "C-101A/B"
    )
    entry["pressure_basis"] = "gauge"
    calls = []

    def to_kpa_abs(value, unit, basis):
        calls.append((value, unit, basis))
        return 1000.0 + value  # a made-up conversion: only the path is tested

    ids = {i.id for i in instances}
    mapped = cs.answers_by_slot(case, gauge, build, slot_ids=ids, to_kpa_abs=to_kpa_abs)
    slot_entry = mapped.by_slot["C-101A/B:outlet_pressure"]
    assert slot_entry["id"] == entry["id"] and slot_entry["unit"] == "kPa"
    assert slot_entry["value"] == 1000.0 + entry["value"]
    assert (
        slot_entry["pressure_basis"] == "absolute"
        and "to_kpa_abs" in slot_entry["converted"]
    )
    assert calls == [(entry["value"], entry["unit"], "gauge")]
    left = cs.answers_by_slot(case, gauge, build, slot_ids=ids)
    assert "C-101A/B:outlet_pressure" not in left.by_slot
    assert [u["reason"] for u in left.unmapped if u["id"] == entry["id"]] == [
        "a gauge pressure and no to_kpa_abs"
    ]


# -- amendment 26, 26.4: R25's two points (B-S1's request 1) -------------------------------


def _with(sheet, column, *entries):
    """The sheet with made-up answers on the column ``column`` at a part:
    ``(id, quantity, part, value, unit)``."""
    data = copy.deepcopy(sheet.data)
    for ident, quantity, part, value, unit in entries:
        entry = {
            "id": ident,
            "quantity": quantity,
            "location": {"kind": "column", "label": column, "part": part},
            "value": value,
            "unit": unit,
            "source": "answer",
            "source_ref": "made_up",
        }
        if quantity == "pressure":
            entry["pressure_basis"] = "absolute"
        data["values"].append(entry)
    return fmt.AnswerSheet(sheet.path, sheet.sha256, data)


def _unmapped(mapped) -> dict[str, str]:
    return {u["id"]: u["reason"] for u in mapped.unmapped}


def test_a26_the_drop_is_the_answered_top_minus_the_drums_pressure(crop):
    """26.4, item 5: where a column's top pressure is answered and its reflux drum's
    pressure is answered too, the condenser's drop is their difference, the top minus the
    other: a derived entry that names both ids and fills the condenser's drop slot. So
    the DEFAULT row CONDENSER-DP does not act there (item 8)."""
    record, build, view, sheet = crop
    case, instances = _case(crop)  # with the reflux drum (a19, 2.5 bar)
    column = case.column_label
    changed = _with(sheet, column, ("a91", "pressure", "top", 2.6, "bar"))
    mapped = cs.answers_by_slot(
        case, changed, build, slot_ids={i.id for i in instances}
    )
    drop = mapped.by_slot.get(f"{column}:condenser_pressure_drop") or {}
    assert drop.get("id") == "a91-a19" and drop.get("derived")
    assert drop.get("value") == pytest.approx(10.0) and drop.get("unit") == "kPa"
    assert mapped.derived["a91-a19"] == drop
    assert not {"a91", "a19"} & set(_unmapped(mapped))
    result = fallback_fill(
        instances,
        mapped.by_slot,
        load_defaults(),
        composition_order=case.component_order,
    )
    (given,) = [
        p for p in result.proposals if p.slot == f"{column}:condenser_pressure_drop"
    ]
    assert given.value == pytest.approx(10.0)
    assert (given.source, given.ref) == ("answer", "a91-a19")


def test_a26_a_zero_difference_is_a_value(crop):
    """26.4, item 5: a top equal to the condenser's pressure (part ``condenser``) gives
    the drop 0 kPa, a value like any other."""
    record, build, view, sheet = crop
    case, instances = _case(crop, view=_without_drum(crop))
    column = case.column_label
    changed = _with(
        sheet,
        column,
        ("a91", "pressure", "top", 2.4, "bar"),
        ("a93", "pressure", "condenser", 2.4, "bar"),
    )
    mapped = cs.answers_by_slot(
        case, changed, build, slot_ids={i.id for i in instances}
    )
    drop = mapped.by_slot.get(f"{column}:condenser_pressure_drop") or {}
    assert drop.get("id") == "a91-a93" and drop.get("value") == 0.0
    assert mapped.by_slot[f"{column}:top_pressure"]["id"] == "a91"
    assert not {"a91", "a93"} & set(_unmapped(mapped))


def test_a26_a_negative_difference_is_a_named_stop_that_names_both_ids(crop):
    """26.4, item 5: a top pressure below the pressure after the condenser is a named
    stop, before HYSYS, whose question names both answers."""
    record, build, view, sheet = crop
    case, instances = _case(crop)  # the drum's a19 at 2.5 bar
    column = case.column_label
    changed = _with(sheet, column, ("a91", "pressure", "top", 2.4, "bar"))
    with pytest.raises(cs.SlotStop) as stop:
        cs.answers_by_slot(case, changed, build, slot_ids={i.id for i in instances})
    assert stop.value.code == "negative_condenser_drop"
    (question,) = stop.value.questions
    assert question["answers"] == ["a91", "a19"]
    assert "a91" in question["asked"] and "a19" in question["asked"]
    assert isinstance(stop.value, drv.D0DriverStop)  # the stage writes its questions


def test_a26_answers_that_disagree_by_the_relation_are_a_named_stop(crop):
    """26.4, item 5: where the condenser's drop is answered as well, or both a
    condenser's and a drum's pressure, the answers must agree by top = the pressure after
    the condenser + the condenser's drop, within the row CONDENSER-P-TOL (1 kPa); a
    disagreement is a named stop that names the ids."""
    record, build, view, sheet = crop
    case, instances = _case(crop)  # the drum's a19 at 2.5 bar
    column = case.column_label
    ids = {i.id for i in instances}
    for other, named in (
        (("a94", "pressure_drop", "condenser", 0.05, "bar"), ["a91", "a19", "a94"]),
        (("a93", "pressure", "condenser", 2.4, "bar"), ["a91", "a19", "a93"]),
    ):
        changed = _with(sheet, column, ("a91", "pressure", "top", 2.6, "bar"), other)
        with pytest.raises(cs.SlotStop) as stop:
            cs.answers_by_slot(case, changed, build, slot_ids=ids)
        assert stop.value.code == "answers_disagree"
        (question,) = stop.value.questions
        assert sorted(question["answers"]) == sorted(named)
    # within the tolerance they agree: the answered drop fills its slot, and the drum's
    # pressure, held against it, is listed with why
    changed = _with(
        sheet,
        column,
        ("a91", "pressure", "top", 2.6, "bar"),
        ("a94", "pressure_drop", "condenser", 0.105, "bar"),
    )
    mapped = cs.answers_by_slot(case, changed, build, slot_ids=ids)
    assert mapped.by_slot[f"{column}:condenser_pressure_drop"]["id"] == "a94"
    reason = _unmapped(mapped)["a19"]
    assert "a94" in reason and "agree" in reason and "CONDENSER-P-TOL" in reason
    row = load_defaults()["CONDENSER-P-TOL"]
    assert (row.value, row.unit) == (1.0, "kPa") and "26.4" in row.source


def test_a26_a_partial_condensers_temperature_at_part_condenser_fills_its_slot(crop):
    """26.4, item 6: a partial condenser's temperature answered on the column at part
    ``condenser`` fills the column's condenser temperature, as the reflux drum's does.
    If both are answered they must agree, else a named stop names both ids; a total
    condenser's stays unmapped."""
    import dataclasses

    record, build, view, sheet = crop
    case, instances = _case(crop, view=_without_drum(crop))
    column = case.column_label
    alone = _with(sheet, column, ("a96", "temperature", "condenser", 110, "C"))
    mapped = cs.answers_by_slot(case, alone, build, slot_ids={i.id for i in instances})
    assert mapped.by_slot[f"{column}:condenser_temperature"]["id"] == "a96"
    assert "a96" not in _unmapped(mapped)
    # beside the drum's temperature a23 (112 C): the same value agrees, another stops
    case, instances = _case(crop)
    ids = {i.id for i in instances}
    same = _with(sheet, column, ("a96", "temperature", "condenser", 112, "C"))
    mapped = cs.answers_by_slot(case, same, build, slot_ids=ids)
    assert mapped.by_slot[f"{column}:condenser_temperature"]["id"] == "a23"
    reason = _unmapped(mapped)["a96"]
    assert "a23" in reason and "agree" in reason
    with pytest.raises(cs.SlotStop) as stop:
        cs.answers_by_slot(case, alone, build, slot_ids=ids)
    assert stop.value.code == "answers_disagree"
    assert sorted(stop.value.questions[0]["answers"]) == ["a23", "a96"]
    # a total condenser: the answer fills no slot, and is listed
    total = dataclasses.replace(case, partial=False)
    mapped = cs.answers_by_slot(total, alone, build)
    assert f"{column}:condenser_temperature" not in mapped.by_slot
    assert "a96" in _unmapped(mapped)
