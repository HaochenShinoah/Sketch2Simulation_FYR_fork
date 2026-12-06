"""Stand-in tests of the fill's request with the limits of the user's sheet (amendment 210,
210.3; FIX-LOOP's order 210.4, item 1).

Where the case's reactions file gives limits, the user prompt of the fill call shows them
(key ``limits``, each row with six keys and never its provenance or a citation), at each
slot of a unit one of whose products feeds a unit with a limit that unit's label (key
``enters``; the parts of a reactor, its beds and the mixers between them, count as the
reactor) and one fixed note (key ``limits_note``), at the first fill and at the repair
fill. Without limits the prompt is the one that integration 3 (``1f0c308``) builds, byte
for byte. Every label and number is made up. No HYSYS, no model call.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

from sketch2sim.optim import reaction_step as rs
from sketch2sim.optim.hysys.com_facts import load_registry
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

NOTE = (
    "A unit with a stated limit must be able to work inside it. When you choose a value"
    " for a stream that enters such a unit, leave room for the change that the unit"
    " itself makes: a reaction that releases heat raises the temperature of its stream,"
    " and a reaction that takes up heat lowers it."
)
"""The fixed text of ``limits_note`` (amendment 210, 210.3, item 1 (c))."""
NEW_KEYS = ("limits", "limits_note")
ROW_KEYS = ["id", "unit", "quantity", "bound", "value", "value_unit"]

# -- a made-up flowsheet: a heater feeds the first bed of a reactor that D0 builds as two
# beds with a mixer between them; a cooler's product joins at that mixer; after the
# reactor two coolers, the second with a limit of its own

UNITS = [
    va.UnitObjects("H-9 Heater", "heaterop", "H-9", ("Feed A",), ("Hot Gas",), "Q-H-9"),
    va.UnitObjects("Q-7 Bed 1", "pfreactorop", "Q-7 Bed 1", ("Hot Gas",), ("Mid Gas",)),
    va.UnitObjects(
        "Q-7 Mix", "mixerop", "Q-7 Mix", ("Mid Gas", "Quench Gas"), ("Mixed Gas",)
    ),
    va.UnitObjects("Q-7 Bed 2", "pfreactorop", "Q-7 Bed 2", ("Mixed Gas",), ("Q Out",)),
    va.UnitObjects(
        "C-2 Cooler", "coolerop", "C-2", ("Feed B",), ("Quench Gas",), "Q-C-2"
    ),
    va.UnitObjects("C-4 Cooler", "coolerop", "C-4", ("Q Out",), ("Cool Out",), "Q-C-4"),
    va.UnitObjects(
        "C-5 Cooler", "coolerop", "C-5", ("Cool Out",), ("Cold Out",), "Q-C-5"
    ),
]
FEEDS = {"Feed A": "F-1", "Feed B": "F-2"}
PARTS = [
    {"hysys_name": "Q-7 Bed 1", "type": "pfreactorop", "feeds": ["Hot Gas"]},
    {"hysys_name": "Q-7 Mix", "type": "mixerop", "feeds": ["Mid Gas", "Quench Gas"]},
    {"hysys_name": "Q-7 Bed 2", "type": "pfreactorop", "feeds": ["Mixed Gas"]},
]
RECORD = {"completion": {"substitute_units": [{"unit_id": "Q-7", "objects": PARTS}]}}
"""D0's record as far as it names the reactor's parts (its substitution)."""
REACTOR_LIMIT = rs.Limit("lim-q", "temperature", "Q-7", "max", 512.5, "C")
COOLER_LIMIT = rs.Limit("lim-c", "temperature", "C-5", "min", 35.0, "C")


def _instances() -> list[va.SlotInstance]:
    return va.instances_for(UNITS, FEEDS, partial_condenser=False, spec_names={})


def _payload(instances, limits, **keys) -> dict:
    enters = stage.enters_by_slot(instances, UNITS, RECORD, limits)
    return json.loads(
        va.filler_prompt(instances, [], [], {}, limits=limits, enters=enters, **keys)
    )


def _enters(payload: dict) -> dict[str, str | None]:
    return {s["slot_id"]: s.get("enters") for s in payload["slots"]}


def test_a_limit_shows_exactly_its_six_keys_and_the_note_and_nothing_else():
    instances = _instances()
    payload = _payload(instances, (REACTOR_LIMIT,))
    assert payload["limits"] == [
        {
            "id": "lim-q",
            "unit": "Q-7",
            "quantity": "temperature",
            "bound": "max",
            "value": 512.5,
            "value_unit": "C",
        }
    ]
    assert [list(row) for row in payload["limits"]] == [ROW_KEYS]
    assert payload["limits_note"] == NOTE
    # the three keys and nothing else: without them the payload is the one without limits
    old = json.loads(va.filler_prompt(instances, [], [], {}))
    assert [k for k in payload if k not in old] == list(NEW_KEYS)
    for slot in payload["slots"]:
        slot.pop("enters", None)
    for key in NEW_KEYS:
        payload.pop(key)
    assert payload == old


def test_enters_stands_at_each_slot_of_a_unit_that_feeds_a_limited_unit_alone():
    """The heater feeds the reactor's first bed and the cooler C-2 the mixer between its
    beds (both parts of the reactor); C-4 feeds C-5, which has a limit of its own. No
    slot of a limited unit itself, of a unit after it or of a feed stream gets one."""
    instances = _instances()
    payload = _payload(instances, (REACTOR_LIMIT, COOLER_LIMIT))
    expected = {"H-9 Heater": "Q-7", "C-2 Cooler": "Q-7", "C-4 Cooler": "C-5"}
    assert _enters(payload) == {i.id: expected.get(i.unit) for i in instances}
    assert {i.unit for i in instances if _enters(payload)[i.id]} == set(expected)
    assert [row["id"] for row in payload["limits"]] == ["lim-q", "lim-c"]


def test_a_heater_that_feeds_a_reactor_through_its_first_bed_is_found():
    instances = _instances()
    found = stage.enters_by_slot(instances, UNITS, RECORD, (REACTOR_LIMIT,))
    heater = {i.id for i in instances if i.unit == "H-9 Heater"}
    assert heater and heater <= set(found)
    assert {found[s] for s in heater} == {"Q-7"}
    # without D0's substitution no unit is the reactor: no bed counts as it
    assert stage.enters_by_slot(instances, UNITS, {}, (REACTOR_LIMIT,)) == {}
    # without a limit nothing is found
    assert stage.enters_by_slot(instances, UNITS, RECORD, ()) == {}


# -- the old prompt: made-up slots, an answer, a drawing value and a default row ------------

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
    }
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
REPORT = {"round": 1, "unsolved": ["H-9 Heater"]}
OLD_PROMPT = """{
 "slots": [
  {
   "slot_id": "H-9:outlet_temperature",
   "object": "Hot Gas",
   "quantity": "temperature",
   "unit": "C",
   "range": [
    -50.0,
    700.0
   ],
   "group": null,
   "default_row": null
  },
  {
   "slot_id": "H-9:pressure_drop",
   "object": "H-9 Heater",
   "quantity": "pressure_drop",
   "unit": "kPa",
   "range": [
    0.0,
    400.0
   ],
   "group": null,
   "default_row": "MADE-DP"
  }
 ],
 "answers": [
  {
   "id": "a7",
   "quantity": "temperature",
   "location": {
    "kind": "stream",
    "label": "F-1",
    "role": "feed"
   },
   "value": 41.5,
   "unit": "C"
  }
 ],
 "drawing_values": [
  {
   "id": "d3",
   "quantity": "pressure",
   "value": 2.5,
   "unit": "bar"
  }
 ],
 "defaults": [
  {
   "id": "MADE-DP",
   "value": 12.5,
   "unit": "kPa",
   "rule": "a made-up rule"
  }
 ]
}"""
OLD_REPAIR_PROMPT = """{
 "slots": [
  {
   "slot_id": "H-9:outlet_temperature",
   "object": "Hot Gas",
   "quantity": "temperature",
   "unit": "C",
   "range": [
    -50.0,
    700.0
   ],
   "group": null,
   "default_row": null
  },
  {
   "slot_id": "H-9:pressure_drop",
   "object": "H-9 Heater",
   "quantity": "pressure_drop",
   "unit": "kPa",
   "range": [
    0.0,
    400.0
   ],
   "group": null,
   "default_row": "MADE-DP"
  }
 ],
 "answers": [
  {
   "id": "a7",
   "quantity": "temperature",
   "location": {
    "kind": "stream",
    "label": "F-1",
    "role": "feed"
   },
   "value": 41.5,
   "unit": "C"
  }
 ],
 "drawing_values": [
  {
   "id": "d3",
   "quantity": "pressure",
   "value": 2.5,
   "unit": "bar"
  }
 ],
 "defaults": [
  {
   "id": "MADE-DP",
   "value": 12.5,
   "unit": "kPa",
   "rule": "a made-up rule"
  }
 ],
 "unsolved": {
  "round": 1,
  "unsolved": [
   "H-9 Heater"
  ]
 },
 "repair_menu": [
  "change_one_value",
  "switch_spec_pair",
  "reset_and_run",
  "raise_cap_once",
  "stop"
 ]
}"""
"""The prompts that ``filler_prompt`` at ``1f0c308`` builds from the inputs above, without
and with the repair's report (printed by that commit's code)."""


def test_without_limits_the_prompt_is_the_old_one_byte_for_byte():
    inputs = (OLD_INSTANCES, OLD_ANSWERS, OLD_KEPT, OLD_DEFAULTS)
    some = {"H-9:outlet_temperature": "Q-7"}  # given, and not shown without a limit
    for report, old in ((None, OLD_PROMPT), (REPORT, OLD_REPAIR_PROMPT)):
        assert va.filler_prompt(*inputs, report=report) == old
        assert va.filler_prompt(*inputs, report=report, limits=(), enters=some) == old
        assert va.filler_prompt(*inputs, report=report, limits=(), enters=None) == old


def test_no_provenance_or_citation_of_the_reactions_file_stands_in_the_prompt(tmp_path):
    provenance, citation = "lit:a made-up handbook, p. 77", "a made-up citation text"
    data = {
        "format": "s2s-reactions-1",
        "case": "made-up",
        "version": 1,
        "reactions": [json.loads(h.reaction().model_dump_json())],
        "limits": [
            {
                "id": "lim-q",
                "quantity": "temperature",
                "location": {"kind": "unit", "label": "Q-7"},
                "bound": "max",
                "value": 512.5,
                "unit": "C",
                "provenance": provenance,
                "citation": citation,
            }
        ],
    }
    path = tmp_path / "reactions.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    _, limits = rs.read_reactions(path)
    instances = _instances()
    enters = stage.enters_by_slot(instances, UNITS, RECORD, limits)
    prompt = va.filler_prompt(instances, [], [], {}, limits=limits, enters=enters)
    assert provenance not in prompt and citation not in prompt
    assert "provenance" not in prompt and "citation" not in prompt
    assert [list(row) for row in json.loads(prompt)["limits"]] == [ROW_KEYS]


@dataclass
class Outcome:
    agent: str
    call_id: str
    value: object
    source: str
    fallback_reason: str | None
    tries: int


class Prompts:
    """``run_agent`` of the stand-in: keeps each call's user prompt, gives the fallback."""

    def __init__(self):
        self.prompts: list[str] = []

    def __call__(self, *, agent, user_prompt, fallback, **_):
        self.prompts.append(user_prompt)
        return Outcome(agent, "builder-1", fallback("rejected_3"), "fallback", "x", 3)


class Sheet:
    def entries(self):
        return []


def test_the_first_and_the_repair_fill_show_the_three_keys(tmp_path):
    instances = _instances()
    enters = stage.enters_by_slot(instances, UNITS, RECORD, (REACTOR_LIMIT,))
    harness = Prompts()
    for report in (None, REPORT):
        va.fill(
            run_agent=harness,
            ctx=None,
            run_folder=tmp_path,
            image_b64=None,
            instances=instances,
            sheet=Sheet(),
            answers_by_slot={},
            registry=load_registry(),
            defaults=tpl.load_defaults(),
            report=report,
            limits=(REACTOR_LIMIT,),
            enters=enters,
        )
    first, repair = (json.loads(p) for p in harness.prompts)
    assert "unsolved" not in first and repair["unsolved"] == REPORT
    for payload in (first, repair):
        assert [row["id"] for row in payload["limits"]] == ["lim-q"]
        assert payload["limits_note"] == NOTE
        assert {k for k, v in _enters(payload).items() if v} == set(enters)


# -- the stage: its fill call on the long order's chain (a bed fed by the tee's purge) -------


def _fill_prompt(chain) -> dict:
    harness = chain.hooks.loop["run_agent"]
    prompts = [c["prompt"] for c in harness.calls if c["schema"] == "slot_values"]
    assert prompts, "the stage made no fill call"
    return json.loads(prompts[0])


def test_the_stage_s_fill_shows_the_limits_and_the_tee_that_feeds_the_bed(long_chain):
    limit = rs.Limit("lim-r", "temperature", long_tests.BED_UNIT, "max", 512.5, "C")
    long_chain.reaction_steps.read_reactions = lambda path: ((), (limit,))
    long_tests._run(long_chain)
    payload = _fill_prompt(long_chain)
    assert payload["limits"] == [
        {
            "id": "lim-r",
            "unit": long_tests.BED_UNIT,
            "quantity": "temperature",
            "bound": "max",
            "value": 512.5,
            "value_unit": "C",
        }
    ]
    assert payload["limits_note"] == NOTE
    # the tee's second product is the bed's feed: its split is the one slot that enters
    shown = {k: v for k, v in _enters(payload).items() if v}
    assert shown == {f"{stage_tests.TEE}:splits": long_tests.BED_UNIT}


def test_the_stage_s_fill_without_a_reactions_file_shows_none_of_the_keys(stage_chain):
    stage_tests.command.main(
        [*stage_chain.argv, "--stage", "loop"], hooks=stage_chain.hooks
    )
    payload = _fill_prompt(stage_chain)
    assert not set(NEW_KEYS) & set(payload)
    assert not any(_enters(payload).values())


def test_the_stage_s_fill_with_empty_limits_shows_none_of_the_keys(long_chain):
    long_tests._run(long_chain)  # the stand-in reads the reactions file as no limits
    payload = _fill_prompt(long_chain)
    assert not set(NEW_KEYS) & set(payload)
    assert not any(_enters(payload).values())
