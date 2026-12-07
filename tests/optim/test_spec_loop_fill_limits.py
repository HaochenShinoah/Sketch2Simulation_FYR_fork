"""Stand-in tests of the fill's request with the limits of the user's sheet (amendment 210,
210.3, as the advising session's corrections after its readers' round give it; amendment
211 is to carry them; FIX-LOOP's order 210.4, item 1).

Where the case's reactions file gives limits (``plan.limits`` of the stage, read only where
D0's record holds plug-flow beds), the user prompt of the stage's one fill call shows them:
key ``limits``, each row with the six fields of R-S1's ``Limit`` under their own names
(``id``, ``quantity``, ``unit_label``, ``bound``, ``value``, ``unit``) and never a
provenance; key ``enters`` at each slot whose own stream (a feed's slot) or a product of
whose unit (any other slot) is a feed of an operation of a limited unit (its operations as
D0's handle table names them; the slot's unit not one of them): the limited unit's label,
or the sorted list of the labels where it feeds more than one; and key ``limits_note`` with
the fixed text. Without limits the request keeps its SHA-256 of ``1f0c308``: the guard,
the one test of this file that passes at ``1f0c308`` too. Every label and number is made
up. No HYSYS, no model call.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass
from pathlib import Path

from sketch2sim.optim import reaction_step as rs
from sketch2sim.optim.spec_loop import stage
from sketch2sim.optim.spec_loop import templates as tpl
from sketch2sim.optim.spec_loop import values_agent as va

from . import r_s1_helpers as h
from . import test_spec_loop_long_order as long_tests
from . import test_spec_loop_stage as stage_tests
from .standin_fork_build import no_real_hysys  # noqa: F401 - the autouse guard

stage_chain = stage_tests.chain
long_chain = long_tests.long_chain
"""The stage test's chain and the long order's chain, as fixtures of this module."""

TOKENS = Path(__file__).resolve().parents[2] / "tools" / "paper" / "no_cs4_tokens.txt"
"""The no-cs4 audit's token list (read by the note's test; no word of it is written
here)."""

NOTE = (
    "A unit with a stated limit must be able to work inside it. When you choose a value"
    " for a stream that enters such a unit, leave room for the change that the unit"
    " itself makes: a reaction that releases heat raises the temperature of its stream,"
    " and a reaction that takes up heat lowers it."
    " Where the limit is a temperature limit on a reactor built of beds, and the"
    " reaction moves a bed's outlet toward that limit, the loop changes the size of"
    " each bed to bring the bed's outlet close to the limit, and where a larger bed no"
    " longer changes the outlet, that bed ends short of the limit. So the change to"
    " leave room for is the change in the one bed that the stream enters, not in the"
    " whole reactor: with too much room that bed may grow very large and still end"
    " short of the limit, and with very little room it may stay small and convert"
    " little. Work out that change for the whole stream that enters the bed, with"
    " everything that a recycle returns to it: it can be much smaller than for the"
    " fresh feed alone."
)
"""The fixed text of ``limits_note`` (amendment 210, 210.3, item 1 (c)), with the
sentences that amendment 214 (part B) appends after its two sentences."""
NEW_KEYS = ("limits", "limits_note")
ROW_KEYS = ["id", "quantity", "unit_label", "bound", "value", "unit"]

# -- a made-up flowsheet. A cooler feeds a heater, the heater the first bed of a reactor
# that D0 builds of three operations (two beds, a mixer between them); into that mixer go
# a cooler's product, a feed stream and one product of a tee whose other product feeds a
# cooler with a limit of its own; after the reactor one more cooler

UNITS = [
    va.UnitObjects("C-1 Cooler", "coolerop", "C-1", ("Feed A",), ("Cold A",), "Q-C-1"),
    va.UnitObjects("H-9 Heater", "heaterop", "H-9", ("Cold A",), ("Hot Gas",), "Q-H-9"),
    va.UnitObjects("Q-7 Bed 1", "pfreactorop", "Q-7 Bed 1", ("Hot Gas",), ("Mid Gas",)),
    va.UnitObjects(
        "Q-7 Mix",
        "mixerop",
        "Q-7 Mix",
        ("Mid Gas", "Quench Gas", "Feed C", "Split 1"),
        ("Mixed Gas",),
    ),
    va.UnitObjects("Q-7 Bed 2", "pfreactorop", "Q-7 Bed 2", ("Mixed Gas",), ("Q Out",)),
    va.UnitObjects("C-4 Cooler", "coolerop", "C-4", ("Q Out",), ("Cool Out",), "Q-C-4"),
    va.UnitObjects(
        "C-2 Cooler", "coolerop", "C-2", ("Feed B",), ("Quench Gas",), "Q-C-2"
    ),
    va.UnitObjects("T-3 Tee", "teeop", "T-3", ("Feed D",), ("Split 1", "Split 2")),
    va.UnitObjects(
        "C-5 Cooler", "coolerop", "C-5", ("Split 2",), ("Cold Out",), "Q-C-5"
    ),
]
FEEDS = {"Feed A": "F-1", "Feed B": "F-2", "Feed C": "F-3", "Feed D": "F-4"}
HANDLES = {
    "C-1": {"hysys_name": "C-1 Cooler"},
    "H-9": {"hysys_name": "H-9 Heater"},
    "Q-7": {
        "objects": [
            {"hysys_name": "Q-7 Bed 1"},
            {"hysys_name": "Q-7 Mix"},
            {"hysys_name": "Q-7 Bed 2"},
        ]
    },
    "C-4": {"hysys_name": "C-4 Cooler"},
    "C-2": {"hysys_name": "C-2 Cooler"},
    "T-3": {"hysys_name": "T-3 Tee"},
    "C-5": {"hysys_name": "C-5 Cooler"},
}
RECORD = {"handle_table": {"units": HANDLES}}
"""D0's record as far as it names each unit's operations (its handle table)."""
PART_SLOT = tpl.Slot(
    "made_up_value", "unit", "unit", "MadeUp", "SetValue", "", "made_up", 0.0, 1.0
)
PART_INSTANCES = [
    va.SlotInstance(f"{name}:made_up_value", PART_SLOT, name, kind, "unit", name)
    for name, kind in (
        ("Q-7 Bed 1", "pfreactorop"),
        ("Q-7 Mix", "mixerop"),
        ("Q-7 Bed 2", "pfreactorop"),
    )
]
"""A made-up slot at each operation of the reactor (no template gives one there)."""
Q_TEMP = rs.Limit("lim-1", "temperature", "Q-7", "max", 512.5, "C")
Q_PRESS = rs.Limit("lim-2", "pressure", "Q-7", "max", 3456.0, "kPa")
C5_MIN = rs.Limit("lim-3", "temperature", "C-5", "min", -12.5, "C")
NOWHERE = rs.Limit("lim-4", "temperature", "Z-0", "max", 98.5, "C")
REPORT = {"round": 1, "unsolved": ["H-9 Heater"]}


def _instances() -> list[va.SlotInstance]:
    units = va.instances_for(UNITS, FEEDS, partial_condenser=False, spec_names={})
    return [*units, *PART_INSTANCES]


def _payload(limits, *, record=RECORD, **keys) -> dict:
    instances = _instances()
    enters = stage.enters_by_slot(instances, UNITS, record, limits)
    return json.loads(
        va.filler_prompt(instances, [], [], {}, limits=limits, enters=enters, **keys)
    )


def _enters(payload: dict) -> dict:
    return {s["slot_id"]: s.get("enters") for s in payload["slots"]}


def _shown_at(payload: dict, unit_or_stream: str) -> list:
    """``enters`` at each slot of one unit (by its HYSYS name) or of one feed stream."""
    shown = _enters(payload)
    found = [shown[i.id] for i in _instances() if i.unit == unit_or_stream]
    assert found, unit_or_stream
    return found


def test_enters_stands_at_each_slot_as_the_rule_gives_and_nowhere_else():
    payload = _payload((Q_TEMP, Q_PRESS, C5_MIN))
    expected = {
        "H-9 Heater": "Q-7",
        "C-2 Cooler": "Q-7",
        "Feed C": "Q-7",
        "T-3 Tee": ["C-5", "Q-7"],
    }
    assert _enters(payload) == {i.id: expected.get(i.unit) for i in _instances()}


def test_a_heater_that_feeds_the_first_bed_is_found():
    assert set(_shown_at(_payload((Q_TEMP,)), "H-9 Heater")) == {"Q-7"}


def test_the_beds_and_the_mixer_between_them_get_no_enters():
    payload = _payload((Q_TEMP,))
    assert [_enters(payload)[i.id] for i in PART_INSTANCES] == [None, None, None]


def test_a_unit_whose_product_feeds_the_mixer_between_the_beds_gets_enters():
    assert set(_shown_at(_payload((Q_TEMP,)), "C-2 Cooler")) == {"Q-7"}


def test_a_feed_slot_gets_enters_where_its_own_stream_feeds_the_limited_unit():
    payload = _payload((Q_TEMP,))
    assert set(_shown_at(payload, "Feed C")) == {"Q-7"}
    assert set(_shown_at(payload, "Feed A")) == {None}  # it feeds the first cooler


def test_only_a_direct_product_counts():
    payload = _payload((Q_TEMP,))
    # the first cooler feeds the heater, which feeds the reactor
    assert set(_shown_at(payload, "C-1 Cooler")) == {None}
    # the cooler after the reactor feeds no limited unit
    assert set(_shown_at(payload, "C-4 Cooler")) == {None}


def test_a_unit_that_feeds_two_limited_units_gets_the_sorted_list_of_their_labels():
    payload = _payload((Q_TEMP, C5_MIN))
    assert _shown_at(payload, "T-3 Tee") == [["C-5", "Q-7"]]
    assert set(_shown_at(payload, "C-5 Cooler")) == {None}  # the limited unit itself


def test_two_limits_on_one_unit_give_two_rows_and_one_enters():
    payload = _payload((Q_TEMP, Q_PRESS))
    assert [row["id"] for row in payload["limits"]] == ["lim-1", "lim-2"]
    assert set(_shown_at(payload, "H-9 Heater")) == {"Q-7"}


def test_a_row_shows_the_six_fields_of_limit_under_their_own_names():
    payload = _payload((Q_TEMP,))
    assert payload["limits"] == [
        {
            "id": "lim-1",
            "quantity": "temperature",
            "unit_label": "Q-7",
            "bound": "max",
            "value": 512.5,
            "unit": "C",
        }
    ]
    assert [list(row) for row in payload["limits"]] == [ROW_KEYS]


def test_a_row_with_the_bound_min_passes_unchanged():
    assert _payload((C5_MIN,))["limits"] == [
        {
            "id": "lim-3",
            "quantity": "temperature",
            "unit_label": "C-5",
            "bound": "min",
            "value": -12.5,
            "unit": "C",
        }
    ]


def test_a_limit_on_a_label_that_no_unit_has_gives_its_row_and_no_enters():
    payload = _payload((NOWHERE,))
    assert [row["id"] for row in payload["limits"]] == ["lim-4"]
    assert payload["limits_note"] == NOTE
    assert not any(_enters(payload).values())
    payload = _payload((Q_TEMP,), record={})  # a record without a handle table
    assert payload["limits"] and not any(_enters(payload).values())


def test_limits_note_is_the_fixed_text_character_for_character():
    assert _payload((Q_TEMP,))["limits_note"] == NOTE


def test_the_note_is_plain_ascii():
    """Amendment 214, B1: the note, with the sentences that it appends, is plain ASCII."""
    assert va.LIMITS_NOTE == NOTE
    assert va.LIMITS_NOTE.isascii()


def test_the_note_holds_no_digit():
    """Amendment 214, B1: the note holds no digit, so the prompt audit's aid needs no row
    for it."""
    assert not re.search(r"[0-9]", va.LIMITS_NOTE)


def test_the_note_holds_no_word_of_the_no_cs4_token_list():
    """Amendment 214, B1: the note holds no word of ``tools/paper/no_cs4_tokens.txt``
    (each token that is not a number, as a whole word, in any case). A token is named by
    its line in the list, never by its text."""
    lines = TOKENS.read_text(encoding="utf-8").splitlines()
    words = []
    for n, raw in enumerate(lines, start=1):
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith("[class:"):
            continue
        kind, _, text = line.partition(" ")
        text = text.split(" except ")[0].strip().replace("\\", "/").rstrip("/")
        if kind != "number" and text:
            words.append((n, text))
    assert words
    found = [
        n
        for n, text in words
        if re.search(
            r"(?<![A-Za-z0-9])" + re.escape(text) + r"(?![A-Za-z0-9])",
            va.LIMITS_NOTE,
            re.IGNORECASE,
        )
    ]
    assert found == [], f"tokens on lines {found} of the list"


def test_the_request_gains_the_three_keys_and_nothing_else():
    instances = _instances()
    payload = _payload((Q_TEMP, C5_MIN))
    old = json.loads(va.filler_prompt(instances, [], [], {}))
    assert [k for k in payload if k not in old] == list(NEW_KEYS)
    for slot in payload["slots"]:
        slot.pop("enters", None)
    for key in NEW_KEYS:
        payload.pop(key)
    assert payload == old


def test_the_report_form_shows_the_keys_beside_unsolved_and_repair_menu():
    payload = _payload((Q_TEMP,), report=REPORT)
    assert payload["unsolved"] == REPORT
    assert payload["repair_menu"] == list(va.REPAIR_MENU)
    assert [row["id"] for row in payload["limits"]] == ["lim-1"]
    assert payload["limits_note"] == NOTE
    assert set(_shown_at(payload, "H-9 Heater")) == {"Q-7"}


def test_the_map_keeps_the_operation_that_each_stream_feeds():
    """The stage's map holds, for each slot, the limited unit's label with the operation
    that the slot's stream feeds; the request shows the labels alone."""
    instances = _instances()
    found = stage.enters_by_slot(instances, UNITS, RECORD, (Q_TEMP, C5_MIN))
    assert found["H-9:outlet_temperature"] == (("Q-7", "Q-7 Bed 1"),)
    assert found["C-2:outlet_temperature"] == (("Q-7", "Q-7 Mix"),)
    assert found["F-3:temperature"] == (("Q-7", "Q-7 Mix"),)
    assert found["T-3:splits"] == (("C-5", "C-5 Cooler"), ("Q-7", "Q-7 Mix"))
    prompt = va.filler_prompt(
        instances, [], [], {}, limits=(Q_TEMP, C5_MIN), enters=found
    )
    assert "enters_part" not in prompt


def test_no_provenance_or_citation_of_the_reactions_file_reaches_the_prompt(tmp_path):
    provenance, citation = "lit:a made-up handbook, p. 77", "a made-up citation text"
    row = {
        "id": "lim-1",
        "quantity": "temperature",
        "location": {"kind": "unit", "label": "Q-7"},
        "bound": "max",
        "value": 512.5,
        "unit": "C",
        "provenance": provenance,
        "citation": citation,
    }
    data = {
        "format": "s2s-reactions-1",
        "case": "made-up",
        "version": 1,
        "reactions": [json.loads(h.reaction().model_dump_json())],
        "limits": [row],
    }
    path = tmp_path / "reactions.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    _, limits = rs.read_reactions(path)
    instances = _instances()
    enters = stage.enters_by_slot(instances, UNITS, RECORD, limits)
    prompt = va.filler_prompt(instances, [], [], {}, limits=limits, enters=enters)
    assert provenance not in prompt and citation not in prompt
    assert "provenance" not in prompt and "citation" not in prompt
    assert json.loads(prompt)["limits"] == [asdict(Q_TEMP)]


# -- the guard: a small case made by hand, without a limit -----------------------------

HOT = tpl.Slot(
    "outlet_temperature",
    "product",
    "material_stream",
    "Temperature",
    "SetValue",
    "C",
    "temperature",
    -50.0,
    700.0,
)
DROP = tpl.Slot(
    "pressure_drop",
    "unit",
    "heater",
    "PressureDrop",
    "SetValue",
    "kPa",
    "pressure_drop",
    0.0,
    400.0,
    "MADE-DP",
)
OLD_INSTANCES = [
    va.SlotInstance(
        "H-9:outlet_temperature",
        HOT,
        "H-9 Heater",
        "heaterop",
        "material_stream",
        "Hot Gas",
    ),
    va.SlotInstance(
        "H-9:pressure_drop", DROP, "H-9 Heater", "heaterop", "heater", "H-9 Heater"
    ),
]
OLD_ANSWERS = [
    {
        "id": "a7",
        "quantity": "temperature",
        "location": {"kind": "stream", "label": "F-1", "role": "feed"},
        "value": 41.5,
        "unit": "C",
        "source": "answer",
    },
    {
        "id": "a8",
        "quantity": "pressure",
        "location": {"kind": "stream", "label": "F-1", "role": "feed"},
        "value": 6.5,
        "unit": "bar",
        "pressure_basis": "absolute",
        "source": "answer",
    },
]
OLD_KEPT = [{"id": "d3", "quantity": "pressure", "value": 2.5, "unit": "bar"}]
OLD_DEFAULTS = {
    "MADE-DP": tpl.DefaultRow(
        "MADE-DP",
        "DEFAULT",
        "pressure_drop",
        12.5,
        "kPa",
        "a made-up rule",
        "a made-up source",
        "",
    )
}
OLD_ARGS = (OLD_INSTANCES, OLD_ANSWERS, OLD_KEPT, OLD_DEFAULTS)
OLD_SHA = "158480047e1ac5e0d65ac8ec674b7caccfd3d9e6f53de8f43b8e972e4c5b3822"
OLD_REPAIR_SHA = "beec39a60ef8cbf35bd5d1a222d8d7a702fcfbcc3eec57ee43741fee0680506d"
OLD_CALLS_SHA = "de04c123f2ec0f2b7e05d9cdcc896dc88560c8df88f357e4ca3ca7ba6fdaa032"
"""The SHA-256 of the request that ``filler_prompt`` builds from :data:`OLD_ARGS` without
and with :data:`REPORT`, and of the two calls that ``fill`` makes from them (each call's
agent, system prompt, user prompt, schema and schema name: ``READER_SYSTEM``, the reader's
request, ``READER_SCHEMA``, ``FILLER_SYSTEM``, the fill's request, ``FILLER_SCHEMA``),
computed once from ``1f0c308``'s code."""


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@dataclass
class Outcome:
    agent: str
    call_id: str
    value: object
    source: str
    fallback_reason: str | None
    tries: int


class Calls:
    """``run_agent`` of the stand-in: keeps each call's texts; the reader reads nothing,
    the fill takes its fallback."""

    def __init__(self):
        self.calls: list[dict] = []

    def __call__(
        self, *, agent, system_prompt, user_prompt, schema, schema_name, fallback, **_
    ):
        self.calls.append(
            {
                "agent": agent,
                "system_prompt": system_prompt,
                "user_prompt": user_prompt,
                "schema": schema,
                "schema_name": schema_name,
            }
        )
        value = [] if agent == va.READER else fallback("stand-in")
        return Outcome(agent, f"{agent}-{len(self.calls)}", value, "fallback", "x", 1)


class OldSheet:
    def entries(self):
        return [(a["id"], a) for a in OLD_ANSWERS]


def old_calls(run_folder) -> list[dict]:
    calls = Calls()
    va.fill(
        run_agent=calls,
        ctx=None,
        run_folder=run_folder,
        image_b64="aW1hZ2U=",
        instances=OLD_INSTANCES,
        sheet=OldSheet(),
        answers_by_slot={},
        registry=None,
        defaults=OLD_DEFAULTS,
    )
    return calls.calls


def test_guard_without_a_limit_the_request_and_the_texts_keep_the_hashes_of_1f0c308(
    tmp_path,
):
    """The one test of this file that passes at ``1f0c308`` too: without any new
    argument, the request (without and with a report) and every text of the fill's two
    calls (``FILLER_SYSTEM``, ``FILLER_SCHEMA`` and the reader call's texts included) are
    those of ``1f0c308``, byte for byte."""
    assert _sha(va.filler_prompt(*OLD_ARGS)) == OLD_SHA
    assert _sha(va.filler_prompt(*OLD_ARGS, report=REPORT)) == OLD_REPAIR_SHA
    calls = old_calls(tmp_path)
    assert [c["agent"] for c in calls] == [va.READER, va.FILLER]
    assert _sha(json.dumps(calls, sort_keys=True)) == OLD_CALLS_SHA


def test_empty_limits_and_an_empty_map_keep_the_hashes():
    some = {"H-9:outlet_temperature": (("Q-7", "Q-7 Bed 1"),)}
    for report, old in ((None, OLD_SHA), (REPORT, OLD_REPAIR_SHA)):
        given = va.filler_prompt(*OLD_ARGS, report=report, limits=(), enters={})
        assert _sha(given) == old
        # a map given without a limit shows nothing either
        given = va.filler_prompt(*OLD_ARGS, report=report, limits=(), enters=some)
        assert _sha(given) == old


# -- the stage: its one fill call, recorded ---------------------------------------------


class FillRecorder:
    """The stage's ``fill``, recorded: each call's keywords, then the real ``fill``."""

    def __init__(self):
        self.given: list[dict] = []

    def __call__(self, **keys):
        self.given.append(keys)
        return va.fill(**keys)


def _fill_prompt(chain) -> dict:
    harness = chain.hooks.loop["run_agent"]
    prompts = [c["prompt"] for c in harness.calls if c["schema"] == "slot_values"]
    assert len(prompts) == 1, "the stage makes one fill call"
    return json.loads(prompts[0])


def test_a_limit_that_read_reactions_gives_reaches_the_fill_through_the_stage(
    long_chain, monkeypatch
):
    limit = rs.Limit("lim-9", "temperature", long_tests.BED_UNIT, "max", 512.5, "C")
    long_chain.reaction_steps.read_reactions = lambda path: ((), (limit,))
    recorder = FillRecorder()
    monkeypatch.setattr(stage, "fill", recorder)
    long_tests._run(long_chain)
    [given] = recorder.given
    assert tuple(given["limits"]) == (limit,)
    # the fixture's handle table holds no row of the bed's unit: no enters, no raise
    assert given["enters"] == {}
    payload = _fill_prompt(long_chain)
    assert payload["limits"] == [
        {
            "id": "lim-9",
            "quantity": "temperature",
            "unit_label": long_tests.BED_UNIT,
            "bound": "max",
            "value": 512.5,
            "unit": "C",
        }
    ]
    assert payload["limits_note"] == NOTE
    assert not any(_enters(payload).values())


def test_without_a_reactions_file_the_stage_passes_no_limit_and_an_empty_map(
    stage_chain, monkeypatch
):
    recorder = FillRecorder()
    monkeypatch.setattr(stage, "fill", recorder)
    stage_tests.command.main(
        [*stage_chain.argv, "--stage", "loop"], hooks=stage_chain.hooks
    )
    [given] = recorder.given
    assert tuple(given["limits"]) == () and given["enters"] == {}
    payload = _fill_prompt(stage_chain)
    assert not set(NEW_KEYS) & set(payload)
    assert not any(_enters(payload).values())


def test_with_empty_limits_the_stage_passes_no_limit_and_an_empty_map(
    long_chain, monkeypatch
):
    recorder = FillRecorder()  # the stand-in reads the reactions file as no limits
    monkeypatch.setattr(stage, "fill", recorder)
    long_tests._run(long_chain)
    [given] = recorder.given
    assert tuple(given["limits"]) == () and given["enters"] == {}
    payload = _fill_prompt(long_chain)
    assert not set(NEW_KEYS) & set(payload)
    assert not any(_enters(payload).values())


# -- enters_part (Haochen's word of 6 December, as the advising session relayed it at
# 23:18 UTC): at a slot whose enters names one limited unit built of more than one
# operation, the operation that the slot's stream feeds, right after enters

TWO_BEDS = [
    va.UnitObjects("H-8 Heater", "heaterop", "H-8", ("Feed G",), ("Hot G",), "Q-H-8"),
    va.UnitObjects("K-2 Bed 1", "pfreactorop", "K-2 Bed 1", ("Hot G",), ("Mid G",)),
    va.UnitObjects(
        "K-2 Mix", "mixerop", "K-2 Mix", ("Mid G", "Cold G", "Side 1"), ("Mixed G",)
    ),
    va.UnitObjects(
        "K-2 Bed 2", "pfreactorop", "K-2 Bed 2", ("Mixed G", "Side 2"), ("K Out",)
    ),
    va.UnitObjects("C-8 Cooler", "coolerop", "C-8", ("Feed H",), ("Cold G",), "Q-C-8"),
    va.UnitObjects("T-8 Tee", "teeop", "T-8", ("Feed J",), ("Side 1", "Side 2")),
    va.UnitObjects("C-9 Cooler", "coolerop", "C-9", ("K Out",), ("Cold K",), "Q-C-9"),
    va.UnitObjects("C-6 Cooler", "coolerop", "C-6", ("Cold K",), ("Out K",), "Q-C-6"),
]
"""A made-up unit of two beds with a mixer between them (K-2): a heater feeds its first
bed, a cooler its mixer, a tee its mixer and its second bed; after it a cooler that feeds
a cooler of one operation (C-6)."""
TWO_BEDS_FEEDS = {"Feed G": "F-7", "Feed H": "F-8", "Feed J": "F-9"}
TWO_BEDS_RECORD = {
    "handle_table": {
        "units": {
            "H-8": {"hysys_name": "H-8 Heater"},
            "K-2": {
                "objects": [
                    {"hysys_name": "K-2 Bed 1"},
                    {"hysys_name": "K-2 Mix"},
                    {"hysys_name": "K-2 Bed 2"},
                ]
            },
            "C-8": {"hysys_name": "C-8 Cooler"},
            "T-8": {"hysys_name": "T-8 Tee"},
            "C-9": {"hysys_name": "C-9 Cooler"},
            "C-6": {"hysys_name": "C-6 Cooler"},
        }
    }
}
K2_MAX = rs.Limit("lim-6", "temperature", "K-2", "max", 432.5, "C")
C6_MAX = rs.Limit("lim-7", "temperature", "C-6", "max", 87.5, "C")


def _with_parts(limits, *, units=UNITS, feeds=FEEDS, record=RECORD, extra=()):
    """The request as the stage builds it: the map and each limited unit's operations."""
    instances = [
        *va.instances_for(units, feeds, partial_condenser=False, spec_names={}),
        *extra,
    ]
    enters = stage.enters_by_slot(instances, units, record, limits)
    operations = stage.limited_operations(record, limits)
    prompt = va.filler_prompt(
        instances, [], [], {}, limits=limits, enters=enters, operations=operations
    )
    return json.loads(prompt)


def _two_beds(limits) -> dict:
    return _with_parts(
        limits, units=TWO_BEDS, feeds=TWO_BEDS_FEEDS, record=TWO_BEDS_RECORD
    )


def _slot(payload: dict, slot_id: str) -> dict:
    [slot] = [s for s in payload["slots"] if s["slot_id"] == slot_id]
    return slot


def test_a_unit_that_feeds_the_first_bed_gets_enters_part_with_that_bed_s_name():
    slot = _slot(_two_beds((K2_MAX,)), "H-8:outlet_temperature")
    assert (slot["enters"], slot["enters_part"]) == ("K-2", "K-2 Bed 1")
    assert list(slot)[-2:] == ["enters", "enters_part"]  # right after enters


def test_a_unit_that_feeds_the_mixer_between_the_beds_gets_the_mixer_s_name():
    slot = _slot(_two_beds((K2_MAX,)), "C-8:outlet_temperature")
    assert (slot["enters"], slot["enters_part"]) == ("K-2", "K-2 Mix")


def test_a_unit_that_feeds_two_operations_of_the_limited_unit_gets_the_sorted_list():
    slot = _slot(_two_beds((K2_MAX,)), "T-8:splits")
    assert (slot["enters"], slot["enters_part"]) == ("K-2", ["K-2 Bed 2", "K-2 Mix"])


def test_a_limited_unit_of_one_operation_gives_enters_and_no_enters_part():
    payload = _two_beds((K2_MAX, C6_MAX))
    slot = _slot(payload, "C-9:outlet_temperature")
    assert slot["enters"] == "C-6" and "enters_part" not in slot
    shown = [s for s in payload["slots"] if "enters_part" in s]
    assert {s["slot_id"].split(":")[0] for s in shown} == {"H-8", "C-8", "T-8"}


def test_no_enters_part_without_enters_nor_where_enters_is_a_list():
    payload = _with_parts((Q_TEMP, C5_MIN), extra=PART_INSTANCES)
    tee = _slot(payload, "T-3:splits")
    assert tee["enters"] == ["C-5", "Q-7"] and "enters_part" not in tee
    assert not [s for s in payload["slots"] if "enters_part" in s and "enters" not in s]
    # Q-7 of three operations: the heater feeds its first bed, a feed stream its mixer
    assert _slot(payload, "H-9:outlet_temperature")["enters_part"] == "Q-7 Bed 1"
    assert _slot(payload, "F-3:temperature")["enters_part"] == "Q-7 Mix"
    assert not any("enters_part" in s for s in payload["slots"] if "C-5" in str(s))


def test_the_request_gains_its_four_keys_and_nothing_else():
    payload = _with_parts((Q_TEMP, C5_MIN), extra=PART_INSTANCES)
    old = json.loads(va.filler_prompt(_instances(), [], [], {}))
    assert [k for k in payload if k not in old] == list(NEW_KEYS)
    for slot in payload["slots"]:
        slot.pop("enters", None)
        slot.pop("enters_part", None)
    for key in NEW_KEYS:
        payload.pop(key)
    assert payload == old


def test_without_a_limit_an_operations_map_changes_nothing():
    operations = {"Q-7": frozenset({"Q-7 Bed 1", "Q-7 Mix"})}
    some = {"H-9:outlet_temperature": (("Q-7", "Q-7 Bed 1"),)}
    for report, old in ((None, OLD_SHA), (REPORT, OLD_REPAIR_SHA)):
        given = va.filler_prompt(
            *OLD_ARGS, report=report, limits=(), enters=some, operations=operations
        )
        assert _sha(given) == old


def test_the_stage_passes_each_limited_unit_s_operations_to_the_fill(
    long_chain, monkeypatch
):
    limit = rs.Limit("lim-9", "temperature", long_tests.BED_UNIT, "max", 512.5, "C")
    long_chain.reaction_steps.read_reactions = lambda path: ((), (limit,))
    recorder = FillRecorder()
    monkeypatch.setattr(stage, "fill", recorder)
    long_tests._run(long_chain)
    [given] = recorder.given
    # the fixture's handle table holds no row of the bed's unit: no operation of it
    assert given["operations"] == {long_tests.BED_UNIT: frozenset()}
    assert not any("enters_part" in s for s in _fill_prompt(long_chain)["slots"])
