"""Stand-in tests of ``spec_loop.values_agent`` (stream B-S1, step 7; amendment 4, item 7).

A fake harness with the signature of B-S2's ``run_agent`` (``_harness.py`` at its branch
head): up to three tries, each checked by the caller's ``validate``, then the labelled
fallback; only the agent ``reader`` may send an image. Every name and number is made up.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, replace
from pathlib import Path

import pytest

from sketch2sim.optim.hysys.com_facts import load_registry
from sketch2sim.optim.spec_loop import answers as fmt
from sketch2sim.optim.spec_loop import templates as tpl
from sketch2sim.optim.spec_loop import values_agent as va


@dataclass
class Outcome:
    agent: str
    call_id: str
    value: object
    source: str
    fallback_reason: str | None
    tries: int


class FakeHarness:
    """``run_agent`` of the stand-in: scripted answers per agent, the caller's check."""

    def __init__(self, scripted, open_book=False):
        self.scripted = {k: list(v) for k, v in scripted.items()}
        self.calls = []
        self.open_book = open_book  # rule 23: the builder may get the drawing

    def __call__(
        self,
        *,
        agent,
        ctx,
        system_prompt,
        user_prompt,
        schema,
        schema_name,
        validate,
        fallback,
        images_b64=(),
    ):
        if images_b64 and agent != "reader" and not self.open_book:
            raise ValueError("only the reader may send an image (RULES.md rule 16)")
        self.calls.append(
            {
                "agent": agent,
                "system": system_prompt,
                "user": user_prompt,
                "images": tuple(images_b64),
            }
        )
        call_id = f"{agent}-{len(self.calls)}"
        for n, parsed in enumerate(self.scripted.get(agent, [])[:3], start=1):
            value, problems = validate(parsed)
            if not problems:
                return Outcome(agent, call_id, value, "llm", None, n)
        return Outcome(
            agent, call_id, fallback("rejected_3"), "fallback", "rejected_3", 3
        )


@pytest.fixture(scope="module")
def registry():
    return load_registry()


@pytest.fixture(scope="module")
def defaults():
    return tpl.load_defaults()


UNITS = [
    va.UnitObjects("H-1 Heater", "heaterop", "H-1", ("Feed A",), ("Hot A",), "Q-H-1"),
    va.UnitObjects(
        "K-1 Compressor", "compressor", "K-1", ("Gas B",), ("Gas C",), "Q-K-1"
    ),
]
FEEDS = {"Feed A": "F-1"}


def _instances():
    return va.instances_for(UNITS, FEEDS, partial_condenser=False, spec_names={})


ANSWERS = {
    "a1": {
        "id": "a1",
        "quantity": "temperature",
        "location": {"kind": "stream", "label": "F-1", "role": "feed"},
        "value": 40,
        "unit": "C",
        "source": "answer",
    },
    "a2": {
        "id": "a2",
        "quantity": "pressure",
        "location": {"kind": "stream", "label": "F-1", "role": "feed"},
        "value": 5,
        "unit": "bar",
        "pressure_basis": "absolute",
        "source": "answer",
    },
    "a3": {
        "id": "a3",
        "quantity": "flow",
        "location": {"kind": "stream", "label": "F-1", "role": "feed"},
        "value": 100,
        "unit": "kmol/h",
        "source": "answer",
    },
    "a4": {
        "id": "a4",
        "quantity": "composition",
        "location": {"kind": "stream", "label": "F-1", "role": "feed"},
        "value": {"Comp-A": 0.25, "Comp-B": 0.75},
        "unit": "fraction",
        "basis": "mole",
        "source": "answer",
    },
    "a5": {
        "id": "a5",
        "quantity": "temperature",
        "location": {"kind": "unit", "label": "H-1", "port": "outlet"},
        "value": 150,
        "unit": "C",
        "source": "answer",
    },
    "a6": {
        "id": "a6",
        "quantity": "pressure",
        "location": {"kind": "unit", "label": "K-1", "port": "outlet"},
        "value": 8,
        "unit": "bar",
        "pressure_basis": "absolute",
        "source": "answer",
    },
}
BY_SLOT = {
    "F-1:temperature": ANSWERS["a1"],
    "F-1:pressure": ANSWERS["a2"],
    "F-1:molar_flow": ANSWERS["a3"],
    "F-1:composition": ANSWERS["a4"],
    "H-1:outlet_temperature": ANSWERS["a5"],
    "K-1:outlet_pressure": ANSWERS["a6"],
}
ORDER = ("Comp-A", "Comp-B")


def _good_answer():
    return {
        "proposals": [
            {
                "slot_id": "F-1:temperature",
                "value": 40,
                "values": None,
                "unit": "C",
                "source": "answer",
                "ref": "a1",
                "reason": "printed",
            },
            {
                "slot_id": "F-1:pressure",
                "value": 500.0,
                "values": None,
                "unit": "kPa",
                "source": "answer",
                "ref": "a2",
                "reason": "5 bar",
            },
            {
                "slot_id": "F-1:molar_flow",
                "value": 100.0,
                "values": None,
                "unit": "kgmole/h",
                "source": "answer",
                "ref": "a3",
                "reason": "",
            },
            {
                "slot_id": "F-1:composition",
                "value": None,
                "values": [0.25, 0.75],
                "unit": "",
                "source": "answer",
                "ref": "a4",
                "reason": "",
            },
            {
                "slot_id": "H-1:pressure_drop",
                "value": 41.0,
                "values": None,
                "unit": "kPa",
                "source": "DEFAULT",
                "ref": "HX-DP",
                "reason": "",
            },
            {
                "slot_id": "H-1:outlet_temperature",
                "value": 150,
                "values": None,
                "unit": "C",
                "source": "answer",
                "ref": "a5",
                "reason": "",
            },
            {
                "slot_id": "K-1:outlet_pressure",
                "value": 800.0,
                "values": None,
                "unit": "kPa",
                "source": "answer",
                "ref": "a6",
                "reason": "",
            },
        ],
        "repair": None,
    }


class Sheet:
    """The two members of ``AnswerSheet`` that ``fill`` uses."""

    def entries(self):
        return [(k, v) for k, v in ANSWERS.items()]


def _fill(tmp_path, harness, registry, defaults, *, image="aW1hZ2U="):
    return va.fill(
        run_agent=harness,
        ctx=None,
        run_folder=tmp_path,
        image_b64=image,
        instances=_instances(),
        sheet=Sheet(),
        answers_by_slot=BY_SLOT,
        registry=registry,
        defaults=defaults,
        composition_order=ORDER,
    )


READER_OUTPUT = {
    "values": [
        {
            "place_kind": "stream",
            "label": "F-1",
            "role": "feed",
            "port": None,
            "quantity": "flow",
            "value": 100,
            "text": None,
            "unit": "kmol/h",
        },
        {
            "place_kind": "unit",
            "label": "H-1",
            "role": None,
            "port": None,
            "quantity": "duty",
            "value": 4321.5,
            "text": None,
            "unit": "kW",
        },
        {
            "place_kind": "column",
            "label": "C-1",
            "role": None,
            "port": None,
            "quantity": "reflux",
            "value": 987.25,
            "text": None,
            "unit": "kmol/h",
        },
        {
            "place_kind": "stream",
            "label": "P-1",
            "role": "product",
            "port": None,
            "quantity": "flow",
            "value": 55.5,
            "text": None,
            "unit": "kmol/h",
        },
    ]
}


def test_the_filter_drops_results_and_logs_them_without_their_values(
    tmp_path, registry, defaults
):
    harness = FakeHarness({"reader": [READER_OUTPUT], "builder": [_good_answer()]})
    _fill(tmp_path, harness, registry, defaults)
    dropped = json.loads((tmp_path / va.DROPPED_FILE).read_text(encoding="utf-8"))[
        "entries"
    ]
    assert sorted(d["class"] for d in dropped) == ["duty", "flow", "reflux"]
    assert all(d["origin"] == "reader" and d["call_id"] == "reader-1" for d in dropped)
    text = json.dumps(dropped)
    assert "4321.5" not in text and "987.25" not in text and "55.5" not in text
    filler = harness.calls[-1]
    assert '"quantity": "flow"' in filler["user"] and "4321.5" not in filler["user"]


def test_the_filler_call_carries_no_image(tmp_path, registry, defaults):
    harness = FakeHarness({"reader": [READER_OUTPUT], "builder": [_good_answer()]})
    _fill(tmp_path, harness, registry, defaults)
    assert [c["agent"] for c in harness.calls] == ["reader", "builder"]
    assert harness.calls[0]["images"] and harness.calls[1]["images"] == ()


def test_a_good_answer_is_accepted(tmp_path, registry, defaults):
    harness = FakeHarness({"builder": [_good_answer()]})
    result = _fill(tmp_path, harness, registry, defaults, image=None)
    assert (
        result.source == "llm" and len(result.proposals) == 7 and result.questions == []
    )
    pressure = next(p for p in result.proposals if p.slot == "K-1:outlet_pressure")
    assert pressure.value == 800.0 and pressure.unit == "kPa"


def test_a_bad_answer_is_fed_back_and_corrected_on_try_2(tmp_path, registry, defaults):
    bad = _good_answer()
    bad["proposals"][1]["value"] = 5.0  # bar left unconverted: not the answer in kPa
    harness = FakeHarness({"builder": [bad, _good_answer()]})
    result = _fill(tmp_path, harness, registry, defaults, image=None)
    assert result.source == "llm"
    problems = va.validate_filler(
        bad, _instances(), registry, defaults, ANSWERS, {}, composition_order=ORDER
    )[1]
    assert any("does not equal answer 'a2'" in p for p in problems)


def test_three_bad_answers_give_the_fallback_with_open_questions(
    tmp_path, registry, defaults
):
    bad = {"proposals": [], "repair": None}
    harness = FakeHarness({"builder": [bad, bad, bad]})
    result = _fill(tmp_path, harness, registry, defaults, image=None)
    assert result.source == "fallback"
    slots = {p.slot: p for p in result.proposals}
    assert (
        slots["F-1:pressure"].value == 500.0
        and slots["F-1:pressure"].source == "answer"
    )
    assert (
        slots["H-1:pressure_drop"].source == "DEFAULT"
        and slots["H-1:pressure_drop"].ref == "HX-DP"
    )
    assert slots["F-1:composition"].value == [0.25, 0.75]
    assert "K-1:efficiency" not in slots  # HYSYS keeps its own efficiency
    assert result.questions == []


def test_the_fallback_never_invents_a_value(defaults):
    result = va.fallback_fill(_instances(), {}, defaults, composition_order=ORDER)
    assert all(p.source == "DEFAULT" for p in result.proposals)
    asked = {q["slot"] for q in result.questions}
    assert {"F-1:temperature", "F-1:pressure", "K-1:outlet_pressure"} <= asked
    assert "H-1:outlet_temperature" in asked or "H-1:duty" in asked


def test_every_slot_once_and_one_of_each_group(registry, defaults):
    answer = _good_answer()
    answer["proposals"].append(
        {
            "slot_id": "H-1:duty",
            "value": 100.0,
            "values": None,
            "unit": "kW",
            "source": "llm",
            "ref": "c9",
            "reason": "both",
        }
    )
    problems = va.validate_filler(
        answer, _instances(), registry, defaults, ANSWERS, {}, composition_order=ORDER
    )[1]
    assert any("group 'outlet'" in p for p in problems)
    missing = _good_answer()
    missing["proposals"] = missing["proposals"][1:]
    problems = va.validate_filler(
        missing, _instances(), registry, defaults, ANSWERS, {}, composition_order=ORDER
    )[1]
    assert any("F-1:temperature: not filled" in p for p in problems)


def _numbers(text: str) -> set[float]:
    return {float(m) for m in re.findall(r"-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?", text)}


def test_the_filler_prompt_holds_only_numbers_of_its_inputs(
    tmp_path, registry, defaults
):
    fork_record = {
        "duty_kW": 1234.567,
        "reflux_kmol_h": 89.0123,
    }  # a fake fork record: never an input
    harness = FakeHarness({"reader": [READER_OUTPUT], "builder": [_good_answer()]})
    _fill(tmp_path, harness, registry, defaults)
    prompt = harness.calls[-1]["user"]
    allowed = set()
    for inst in _instances():
        allowed |= {v for v in (inst.slot.lo, inst.slot.hi) if v is not None}
        allowed |= _numbers(inst.id) | _numbers(inst.object_name)
    for entry in ANSWERS.values():
        allowed |= _numbers(json.dumps(entry))
    for row in defaults.values():
        allowed |= {v for v in (row.value,) if v is not None} | _numbers(row.id)
    kept, _ = va.filter_values(READER_OUTPUT["values"], "reader-1")
    allowed |= _numbers(json.dumps(kept))
    assert _numbers(prompt) <= allowed
    for value in fork_record.values():
        assert all(str(value) not in c["user"] for c in harness.calls)


def test_no_citation_of_the_sheet_enters_the_filler_prompt(defaults):
    """Amendment 14, 14.3: an agent gets a value with its name and its unit, never the
    workbook's ``source`` cell (the page or table of the published text it was found in)."""
    cited = {
        **ANSWERS["a1"],
        "source": "Invented Book, Table Q.7, page 999",
        "provenance": "Invented Book, Table Q.7, page 999",
        "citation": "Invented Book, Table Q.7, page 999",
    }
    prompt = va.filler_prompt(_instances(), [cited], [], defaults)
    assert "Invented Book" not in prompt and "Q.7" not in prompt
    assert json.loads(prompt)["answers"] == [
        {k: cited[k] for k in ("id", "quantity", "location", "value", "unit")}
    ]


def test_the_slots_of_a_column(registry):
    column = va.UnitObjects(
        "C-1 Column", "distillation", "C-1", ("Mid Feed",), ("Top", "Bottom")
    )
    names = {
        "reflux_ratio": "Reflux Ratio",
        "distillate_rate": "Distillate Rate",
        "purity": "A Purity",
        "recovery": "A Recovery",
        "condenser_temperature": "Condenser Temperature",
    }
    partial = {
        i.slot.name: i
        for i in va.instances_for(
            [column], {}, partial_condenser=True, spec_names=names
        )
    }
    total = {
        i.slot.name
        for i in va.instances_for(
            [column], {}, partial_condenser=False, spec_names=names
        )
    }
    assert (
        partial["condenser_temperature"].object_name
        == "C-1 Column/Condenser Temperature"
    )
    assert "condenser_temperature" not in total
    assert partial["top_pressure"].object_name == "C-1 Column/Main Tower"
    assert partial["condenser_pressure_drop"].object_name == "C-1 Column/Condenser"


def test_the_crop_sheets_pressures_convert_by_arithmetic_only():
    sheet = fmt.load_answers(
        Path(__file__).resolve().parents[2]
        / "docs"
        / "optimization"
        / "sprint"
        / "oracle2"
        / "answers.json"
    )
    slot = tpl.slot("compressor", "outlet_pressure")
    entry = next(
        e for _, e in sheet.entries() if e["location"].get("label") == "C-101A/B"
    )
    assert va.to_slot_unit(entry, slot) == pytest.approx(entry["value"] * 100.0)
    gauge = dict(entry, pressure_basis="gauge")
    assert (
        va.to_slot_unit(gauge, slot) is None
    )  # a gauge reading needs case_basis.to_kpa_abs


def test_a_mass_basis_composition_is_never_written_as_mole_fractions():
    """Review 3, should-fix 9: the stage converts it once the weights are read."""
    slot = tpl.slot("feed", "composition")
    entry = {
        "id": "c1",
        "quantity": "composition",
        "value": {"A": 0.5, "B": 0.5},
        "unit": "fraction",
        "basis": "mass",
    }
    assert va.to_slot_unit(entry, slot) is None
    assert va.to_slot_unit({**entry, "basis": "mole"}, slot) == {"A": 0.5, "B": 0.5}


def test_an_answer_the_slot_cannot_take_is_asked_about_not_replaced(defaults):
    """Review 3, should-fix 9: never a DEFAULT row in place of the user's own value."""
    inst = next(
        i
        for i in _instances()
        if i.slot.default
        and defaults.get(i.slot.default) is not None
        and defaults[i.slot.default].value is not None
    )
    entry = {
        "id": "x1",
        "quantity": inst.slot.quantity,
        "value": 5.0,
        "unit": "psi",
    }
    result = va.fallback_fill([inst], {inst.id: entry}, defaults)
    assert result.proposals == []
    assert [q["answer"] for q in result.questions] == ["x1"]
    assert "'psi'" in result.questions[0]["why"]


# -- review T9-r, finding 3: a cited value equals its line, in round 0 and in free rounds --


def test_round_0_has_no_web_value_and_no_added_answer_to_cite(registry, defaults):
    """No web path and no answer added after a failure: a value of either origin cites
    nothing and is refused; a kept drawing value cited by its id must equal it."""
    for source in ("web", "user_added"):
        answer = _good_answer()
        answer["proposals"][0].update(source=source, ref="a page or an added answer")
        problems = va.validate_filler(
            answer,
            _instances(),
            registry,
            defaults,
            ANSWERS,
            {},
            composition_order=ORDER,
        )[1]
        assert any(
            p.startswith("F-1:temperature: the value does not equal") for p in problems
        ), problems
    kept = {"k1": {"id": "k1", "value": 40}}
    answer = _good_answer()
    answer["proposals"][0].update(source="drawing", ref="k1")
    args = (_instances(), registry, defaults, ANSWERS, kept)
    assert va.validate_filler(answer, *args, composition_order=ORDER)[1] == []
    answer["proposals"][0]["value"] = 41
    assert va.validate_filler(answer, *args, composition_order=ORDER)[1] == [
        "F-1:temperature: the value does not equal the kept drawing value 'k1'"
    ]


def test_a_citation_equals_its_line():
    from sketch2sim.optim.spec_loop.proposals import Proposal

    inst = next(i for i in _instances() if i.id == "F-1:pressure")

    def cite(source, ref, value):
        proposal = Proposal(
            inst.object_kind,
            inst.object_name,
            inst.slot.member,
            inst.slot.access,
            value,
            "kPa",
            source,
            ref,
            inst.id,
        )
        return va.citation_problems(proposal, inst.slot, cited)

    cited = {
        "answer": ANSWERS,
        "web": {"page-1": {"value": 500.0}},
        "user_added": {"u1": ANSWERS["a2"]},
    }
    assert cite("answer", "a2", 500.0) == []  # 5 bar in kPa, by arithmetic
    assert cite("answer", "a2", 5.0) == [
        "F-1:pressure: the value does not equal answer 'a2' in 'kPa'"
    ]
    assert cite("web", "page-1", 500.0) == []
    assert cite("web", "page-2", 500.0) == [
        "F-1:pressure: the value does not equal the web value 'page-2'"
    ]
    assert cite("user_added", "u1", 500.0) == []
    assert cite("user_added", "a2", 500.0) == [
        "F-1:pressure: the value does not equal the added answer 'a2' in 'kPa'"
    ]
    assert cite("llm", "c-1", 1.0) == [] and cite("DEFAULT", "x", 1.0) == []


def test_an_open_book_fill_gives_the_values_call_the_drawing(
    tmp_path, registry, defaults
):
    """Review T9-r, finding 4 (``STRUCTURE.md`` section 9: in an open-book run the
    builder's calls carry the drawing; the values call is a builder call). A closed-book
    fill sends it to the reader alone (the test above)."""
    harness = FakeHarness(
        {"reader": [READER_OUTPUT], "builder": [_good_answer()]}, open_book=True
    )
    va.fill(
        run_agent=harness,
        ctx=None,
        run_folder=tmp_path,
        image_b64="aW1hZ2U=",
        instances=_instances(),
        sheet=Sheet(),
        answers_by_slot=BY_SLOT,
        registry=registry,
        defaults=defaults,
        composition_order=ORDER,
        drawing_to_builder=True,
    )
    assert [(c["agent"], c["images"]) for c in harness.calls] == [
        ("reader", ("aW1hZ2U=",)),
        ("builder", ("aW1hZ2U=",)),
    ]


@pytest.mark.parametrize("label", ["estimate-1", ""])
def test_a26_an_llm_values_ref_is_set_by_the_code_to_the_call_id(
    tmp_path, registry, defaults, label
):
    """Amendment 26, 26.5, item 6 (a) (part P5's finding: the ref of its llm values was
    the model's own label). The ref of a value of source ``llm`` is the harness's call
    id, set by the code: whatever ref the model gives (a label of its own, or none), the
    fill's value names the call id of the call that gave it."""
    answer = _good_answer()
    estimate = answer["proposals"][5]  # H-1's outlet temperature
    estimate.update(source="llm", ref=label, reason="an engineering choice")
    harness = FakeHarness({"builder": [answer]})
    result = _fill(tmp_path, harness, registry, defaults, image=None)
    assert result.source == "llm" and result.call_id == "builder-1"
    (value,) = [p for p in result.proposals if p.source == "llm"]
    assert value.slot == "H-1:outlet_temperature" and value.ref == "builder-1"


ORDER_NOTE = (
    "; a composition's values follow the case's component order ['Comp-A', 'Comp-B']"
)


def _composition(source, ref, values):
    from sketch2sim.optim.spec_loop.proposals import Proposal

    inst = next(i for i in _instances() if i.id == "F-1:composition")
    proposal = Proposal(
        inst.object_kind,
        inst.object_name,
        inst.slot.member,
        inst.slot.access,
        values,
        "",
        source,
        ref,
        inst.id,
    )
    return inst, proposal


def test_a_composition_slot_names_the_order_of_its_values(tmp_path, registry, defaults):
    """The first try of the whole case (3 Dec): a composition's values carry no names,
    and the prompt named the case's component order nowhere, so the model wrote two
    feeds' fractions in the answers' own order. Each composition slot now names that
    order (``components``); no other slot does, and no order is named when none is
    given."""
    harness = FakeHarness({"builder": [_good_answer()]})
    _fill(tmp_path, harness, registry, defaults, image=None)
    slots = json.loads(harness.calls[-1]["user"])["slots"]
    named = {s["slot_id"]: s["components"] for s in slots if "components" in s}
    assert named == {"F-1:composition": ["Comp-A", "Comp-B"]}
    assert "`components`" in va.FILLER_SYSTEM
    bare = json.loads(va.filler_prompt(_instances(), [], [], defaults))["slots"]
    assert all("components" not in s for s in bare)


def test_a_tees_splits_slot_names_the_tees_products_in_their_order(defaults):
    """The second try of the whole case (4 Dec): a tee's split values carry no names, and
    the prompt named the tee's products nowhere, so the model wrote a tee's split in the
    order it assumed, and the tee's first product was the other one. A tee's splits slot
    now names the tee's products in their order (``products``), the order in which
    ``SplitsValue`` takes the fractions; no other slot does. The made-up products are
    out of sorted order, so a sort on the way would fail it."""
    tee = va.UnitObjects(
        "TEE-QZ1", "teeop", "TEE-QZ1", ("Mid QZ",), ("Fwd QZ", "Back QZ")
    )
    instances = va.instances_for(
        [*UNITS, tee], FEEDS, partial_condenser=False, spec_names={}
    )
    (split,) = [i for i in instances if i.slot.name == "splits"]
    assert split.id == "TEE-QZ1:splits"
    assert split.products == ("Fwd QZ", "Back QZ")
    assert all(i.products == () for i in instances if i is not split)
    slots = json.loads(va.filler_prompt(instances, [], [], defaults))["slots"]
    named = {s["slot_id"]: s["products"] for s in slots if "products" in s}
    assert named == {"TEE-QZ1:splits": ["Fwd QZ", "Back QZ"]}
    assert "`products`" in va.FILLER_SYSTEM


def test_a_refused_composition_names_the_order_of_its_values():
    """A composition that does not equal the answer it cites is refused with the order
    that its values follow; the refusal of any other slot is as before (the test above,
    ``test_a_citation_equals_its_line``)."""
    cited = {"answer": ANSWERS}
    inst, good = _composition("answer", "a4", [0.25, 0.75])
    assert (
        va.citation_problems(
            good, inst.slot, cited, composition_order=ORDER, label=inst.id
        )
        == []
    )
    inst, swapped = _composition("answer", "a4", [0.75, 0.25])
    assert va.citation_problems(
        swapped, inst.slot, cited, composition_order=ORDER, label=inst.id
    ) == ["F-1:composition: the value does not equal answer 'a4' in ''" + ORDER_NOTE]


def test_a_composition_of_its_own_for_an_answered_slot_equals_the_answer(
    registry, defaults
):
    """The first try of the whole case: refused when it cited the answers, the model gave
    the same vectors as its own (source ``llm``), which nothing compared with the
    answers, and a pure feed was written as another component. A composition of the
    model's own (``llm`` or ``repair``) for a slot that an answer fills now equals that
    answer in the case's order; a slot that no answer fills takes the model's own."""
    answer = _good_answer()
    answer["proposals"][3].update(
        source="llm", ref="", values=[0.75, 0.25], reason="the sheet's feed"
    )

    def problems(by_slot):
        return va.validate_filler(
            answer,
            _instances(),
            registry,
            defaults,
            ANSWERS,
            {},
            composition_order=ORDER,
            answers_by_slot=by_slot,
        )[1]

    assert problems(BY_SLOT) == [
        "F-1:composition: answer 'a4' gives this slot's composition: cite it (source"
        " 'answer') or give the same values" + ORDER_NOTE
    ]
    assert problems(None) == [] and problems({}) == []
    answer["proposals"][3]["values"] = [0.25, 0.75]
    assert problems(BY_SLOT) == []
    inst, mass = _composition("llm", "c-1", [0.75, 0.25])
    on_mass = {**ANSWERS["a4"], "basis": "mass"}  # the stage converts it first
    assert va.answer_conflict(mass, inst.slot, on_mass, composition_order=ORDER) == []


def test_the_fill_takes_the_try_that_gives_the_answer_in_the_case_order(
    tmp_path, registry, defaults
):
    """The try's two refused answers, then a right one: the answer cited with its
    fractions out of the case's order, the same fractions as the model's own, and at
    last the answer in the case's order. The fill takes the third, whose value cites
    the answer."""
    cited_swapped, own_swapped = _good_answer(), _good_answer()
    cited_swapped["proposals"][3]["values"] = [0.75, 0.25]
    own_swapped["proposals"][3].update(
        source="llm", ref="", values=[0.75, 0.25], reason="the sheet's feed"
    )
    harness = FakeHarness({"builder": [cited_swapped, own_swapped, _good_answer()]})
    result = _fill(tmp_path, harness, registry, defaults, image=None)
    assert result.source == "llm"
    (composition,) = [p for p in result.proposals if p.slot == "F-1:composition"]
    assert composition.source == "answer" and composition.ref == "a4"
    assert composition.value == [0.25, 0.75]


CONFLICT = (
    "F-1:composition: answer 'a4' gives this slot's composition: cite it (source"
    " 'answer') or give the same values" + ORDER_NOTE
)


def test_a_composition_from_any_source_for_an_answered_slot_equals_the_answer(
    registry, defaults
):
    """Review of 7a63185, should-fix 1: source ``rule`` (and ``drawing``, ``DEFAULT``,
    ``web``) got past both checks, so a vector out of the case's order, given with any
    reference, was taken. Every source is compared now, and a citation of another
    feed's answer too (nit 6). Not here: a citation of the slot's own answer and an added
    answer, which ``citation_problems`` compares."""

    def conflict(source, ref, values):
        inst, proposal = _composition(source, ref, values)
        return va.answer_conflict(
            proposal,
            inst.slot,
            ANSWERS["a4"],
            composition_order=ORDER,
            label=inst.id,
        )

    for source in ("rule", "repair", "llm", "DEFAULT", "drawing", "web"):
        assert conflict(source, "x", [0.75, 0.25]) == [CONFLICT], source
        assert conflict(source, "x", [0.25, 0.75]) == [], source
    assert conflict("answer", "a9", [0.75, 0.25]) == [CONFLICT]
    assert conflict("answer", "a4", [0.75, 0.25]) == []  # citation_problems refuses it
    assert conflict("user_added", "u1", [0.75, 0.25]) == []
    answer = _good_answer()
    answer["proposals"][3].update(source="rule", ref="x", values=[0.75, 0.25])
    problems = va.validate_filler(
        answer,
        _instances(),
        registry,
        defaults,
        ANSWERS,
        {},
        composition_order=ORDER,
        answers_by_slot=BY_SLOT,
    )[1]
    assert problems == [CONFLICT]


def test_a_composition_equals_its_answer_within_the_fraction_tolerance():
    """Review of 7a63185, nit 3: the fractions are compared within the tolerance of a
    composition's sum (1e-6 each), so the model's rounding of an answer is no conflict;
    a difference above it is."""
    inst, near = _composition("llm", "c-1", [0.2500004, 0.7499996])
    assert (
        va.answer_conflict(near, inst.slot, ANSWERS["a4"], composition_order=ORDER)
        == []
    )
    inst, off = _composition("llm", "c-1", [0.251, 0.749])
    assert va.answer_conflict(
        off, inst.slot, ANSWERS["a4"], composition_order=ORDER, label=inst.id
    ) == [CONFLICT]


def test_an_answer_names_its_components_as_hysys_reads_them_back(defaults):
    """Review of 7a63185, should-fix 2: the case's order holds the names that HYSYS reads
    back (``Biphenyl`` as ``BiPhenyl``), and a name looked up exactly gave a vector that
    did not sum to 1, so a slot could not be filled at all. A name now meets its component
    by ``component_key``: the citation, the fallback and the conflict take the same
    vector. An answer whose names meet no component of the case gives no vector: its
    citation is refused, the fallback asks about it, and a composition of the model's
    own is not held against it."""
    order = ("Comp-A", "BiPhenyl")
    read_back = {**ANSWERS["a4"], "value": {"Comp-A": 0.1, "Biphenyl": 0.9}}
    assert va.composition_vector(read_back["value"], order) == [0.1, 0.9]
    inst, cited = _composition("answer", "a4", [0.1, 0.9])
    assert (
        va.citation_problems(
            cited, inst.slot, {"answer": {"a4": read_back}}, composition_order=order
        )
        == []
    )
    result = va.fallback_fill(
        [inst], {inst.id: read_back}, defaults, composition_order=order
    )
    assert [(p.value, p.source, p.ref) for p in result.proposals] == [
        ([0.1, 0.9], "answer", "a4")
    ]
    inst, own = _composition("llm", "c-1", [0.1, 0.9])
    assert va.answer_conflict(own, inst.slot, read_back, composition_order=order) == []
    inst, swapped = _composition("llm", "c-1", [0.9, 0.1])
    assert va.answer_conflict(swapped, inst.slot, read_back, composition_order=order)

    unmet = {**ANSWERS["a4"], "value": {"Comp-A": 0.1, "Comp-C": 0.9}}
    assert va.composition_vector(unmet["value"], order) is None
    inst, cited = _composition("answer", "a4", [0.1, 0.9])
    assert va.citation_problems(
        cited, inst.slot, {"answer": {"a4": unmet}}, composition_order=order
    )
    result = va.fallback_fill(
        [inst], {inst.id: unmet}, defaults, composition_order=order
    )
    assert result.proposals == []
    assert [q["answer"] for q in result.questions] == ["a4"]
    assert result.questions[0]["why"] == (
        "the answer's composition gives no vector in the case's component order:"
        " 'Comp-C' meets no component of the case's order ['Comp-A', 'BiPhenyl']"
    )
    assert va.answer_conflict(own, inst.slot, unmet, composition_order=order) == []

    # a name at zero that meets no component is left out; two names that meet one
    # component, a fraction that is no number and an empty order give no vector
    assert va.composition_vector({"Comp-A": 1.0, "Comp-C": 0.0}, order) == [1.0, 0.0]
    assert va.composition_vector({"Biphenyl": 0.5, "BiPhenyl": 0.5}, order) is None
    assert va.composition_vector({"Comp-A": "1", "BiPhenyl": 0}, order) is None
    assert va.composition_vector({"Comp-A": 1.0}, ()) is None
    assert va.composition_vector([0.1, 0.9], order) == [0.1, 0.9]


def test_a_composition_gives_its_reason_when_it_gives_no_vector(defaults):
    """Review of daf0f909, nits 3 and 5: the fallback's question names the cause of no
    vector, not always a name; a name at zero is left out before two names can meet one
    component, and so is a trace within the tolerance that meets no component."""
    order = ("Comp-A", "BiPhenyl")
    names = va.composition_names
    assert names({"Comp-A": 1.0}, ()) == (None, "the case has no component order")
    assert names({"Comp-A": "1"}, order) == (
        None,
        "the fraction of 'Comp-A' is not a number",
    )
    assert names({"Comp-A": float("nan")}, order)[0] is None
    assert names({"Biphenyl": 0.5, "BiPhenyl": 0.5}, order) == (
        None,
        "two of the answer's names meet the component 'BiPhenyl'",
    )
    assert names({"Comp-A": 0.1, "Biphenyl": 0.9, "BiPhenyl": 0.0}, order) == (
        {"Comp-A": 0.1, "BiPhenyl": 0.9},
        "",
    )
    assert va.composition_vector({"Comp-A": 0.9999995, "Comp-C": 5e-7}, order) == [
        0.9999995,
        0.0,
    ]
    assert va.composition_vector({"Comp-A": 0.99, "Comp-C": 0.01}, order) is None
    inst = next(i for i in _instances() if i.id == "F-1:composition")
    result = va.fallback_fill(
        [inst], {inst.id: ANSWERS["a4"]}, defaults, composition_order=()
    )
    assert result.proposals == [] and result.questions[0]["why"] == (
        "the answer's composition gives no vector in the case's component order:"
        " the case has no component order"
    )


def test_a_cited_composition_equals_its_answer_within_the_fraction_tolerance():
    """Review of daf0f909, should-fix 1: a cited composition was compared to 1e-9 and
    one of the model's own to 1e-6 each, so a six-place copy of an answer was refused
    when cited, with a refusal that named the order, and taken as the model's own. Both
    compare each fraction within the tolerance now, a converted entry's long fractions
    among them; a permutation is refused either way."""
    cited = {"answer": ANSWERS}
    inst, near = _composition("answer", "a4", [0.2500004, 0.7499996])
    assert va.citation_problems(near, inst.slot, cited, composition_order=ORDER) == []
    inst, off = _composition("answer", "a4", [0.251, 0.749])
    assert va.citation_problems(
        off, inst.slot, cited, composition_order=ORDER, label=inst.id
    ) == ["F-1:composition: the value does not equal answer 'a4' in ''" + ORDER_NOTE]
    # a converted entry: the slot's answer and the cited line share its id
    converted = {
        **ANSWERS["a4"],
        "value": {"Comp-A": 1 / 3, "Comp-B": 2 / 3},
        "converted": "a test",
    }
    inst, six = _composition("answer", "a4", [0.333333, 0.666667])
    assert (
        va.citation_problems(
            six, inst.slot, {"answer": {"a4": converted}}, composition_order=ORDER
        )
        == []
    )
    assert va.answer_conflict(six, inst.slot, converted, composition_order=ORDER) == []
    inst, own = _composition("llm", "c-1", [0.333333, 0.666667])
    assert va.answer_conflict(own, inst.slot, converted, composition_order=ORDER) == []
    inst, swapped = _composition("answer", "a4", [0.666667, 0.333333])
    assert va.citation_problems(
        swapped, inst.slot, {"answer": {"a4": converted}}, composition_order=ORDER
    )


def test_no_order_and_no_other_slot_is_held_against_an_answer():
    """Review of 7a63185, nit 5: with no component order a composition cannot be
    compared, so none is refused for it; a slot other than a composition is never
    compared, and its refusals name no order."""
    inst, own = _composition("llm", "c-1", [0.75, 0.25])
    assert va.answer_conflict(own, inst.slot, ANSWERS["a4"]) == []
    from sketch2sim.optim.spec_loop.proposals import Proposal

    temp = next(i for i in _instances() if i.id == "F-1:temperature")
    wrong = Proposal(
        temp.object_kind,
        temp.object_name,
        temp.slot.member,
        temp.slot.access,
        41.0,
        "C",
        "answer",
        "a1",
        temp.id,
    )
    assert va.citation_problems(
        wrong, temp.slot, {"answer": ANSWERS}, composition_order=ORDER
    ) == ["F-1:temperature: the value does not equal answer 'a1' in 'C'"]
    assert (
        va.answer_conflict(
            replace(wrong, source="llm"),
            temp.slot,
            ANSWERS["a1"],
            composition_order=ORDER,
        )
        == []
    )
