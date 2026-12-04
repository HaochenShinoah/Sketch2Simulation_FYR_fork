"""H3: the builder's web path in an open-book run (``spec_loop/web_values.py``, ``--web``).

Stand-ins only. ``StandInHarness`` takes the keywords of B-S2's ``run_agent`` and applies
the call's ``validate`` to its next answer, as the harness does. ``StandInWrapper`` has the
names of C-R's ``web_wrapper.py`` (``search`` and ``fetch`` with ``call_id``, ``web``; the
errors ``WebError``, ``WebCapReached``, ``WebUnavailable`` and ``PageBlocked``) and saves
each page under ``web/pages/<sha256><suffix>`` as C-R's does. No test reaches the web,
calls a model or starts HYSYS. Where the tree holds C-R's wrapper, B-S2's harness or P-S1's
open-book audit (the integration branch), a test also runs against it; elsewhere that test
is skipped. Every number below is made up; the guard list of the prompt test names the
development cases, as a test may (RULES.md section 3, rule 22).
"""

from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
import math
import re
import sys
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path
from types import SimpleNamespace

import pytest

from sketch2sim.optim.spec_loop import web_values as wv
from sketch2sim.optim.spec_loop.templates import TEMPLATES
from sketch2sim.optim.spec_loop.values_agent import SlotInstance

ROOT = Path(__file__).resolve().parents[2]
MODULE = ROOT / "sketch2sim" / "optim" / "spec_loop" / "web_values.py"
PROMPT = ROOT / "sketch2sim" / "optim" / "spec_loop" / "instructions" / "web_search.md"
AUDIT = ROOT / "tools" / "paper" / "audit_open_book.py"
NO_CS4 = ROOT / "tools" / "paper" / "audit_no_cs4.py"
NO_CS4_TOKENS = ROOT / "tools" / "paper" / "no_cs4_tokens.txt"

SLOTS = (
    {
        "slot": "U1:pressure_drop",
        "object": "U1",
        "quantity": "pressure_drop",
        "unit": "kPa",
        "range": [0.0, 50000.0],
    },
    {
        "slot": "S1:temperature",
        "object": "S1",
        "quantity": "temperature",
        "unit": "C",
        "range": [-200.0, 1200.0],
    },
    {
        "slot": "K1:purity",
        "object": "K1/Purity",
        "quantity": "purity",
        "unit": "",
        "range": [0.0, 1.0],
    },
)
VALVE = (
    b"<html><head><style>p { margin: 4px }</style><script>var drop = 12.5;</script></head>"
    b"<body><h1>Control valves</h1><p>A typical pressure drop across a control valve is "
    b"69.0 kPa at full flow.</p><p>See section 2.5.1 and item ZX101.</p></body></html>"
)
VALVE_TEXT = (
    "Control valves A typical pressure drop across a control valve is 69.0 kPa at full "
    "flow. See section 2.5.1 and item ZX101."
)
MIXTURE = (
    b"<p>The bubble point of the mixture is &minus;5.5 &deg;C; at the top it reads 37.25 "
    b"&#176;C.</p><p>The product reaches 99.5 mol% purity; flows of 1,500 kg/h are "
    b"common.</p>"
)
MIXTURE_TEXT = (
    "The bubble point of the mixture is -5.5 °C; at the top it reads 37.25 °C. "
    "The product reaches 99.5 mol% purity; flows of 1,500 kg/h are common."
)
SHEET_PDF = b"%PDF-1.4\n1 0 obj << /Length 69 >> stream\nBT 69.0 Tf ET\nendstream\n"
WORDS_ONLY = b"<p>No number stands on this page.</p>"
URL_VALVE = "https://example.org/valves"
URL_COPY = "https://example.org/valves-copy"
URL_MIXTURE = "https://example.org/mixture"
URL_PDF = "https://example.net/sheet.pdf"
URL_WORDS = "https://example.net/words"
WEB = {
    URL_VALVE: (VALVE, "text/html; charset=utf-8"),
    URL_COPY: (VALVE, "text/html"),
    URL_MIXTURE: (MIXTURE, "text/html"),
    URL_PDF: (SHEET_PDF, "application/pdf"),
    URL_WORDS: (WORDS_ONLY, "text/html"),
}
RESULTS = {
    "control valve pressure drop": [URL_VALVE, URL_PDF, URL_COPY],
    "mixture bubble point": [URL_MIXTURE, URL_VALVE],
}
SEARCHES = [
    {"query": "control valve pressure drop", "slots": ["U1:pressure_drop"]},
    {"query": "mixture bubble point", "slots": ["S1:temperature", "K1:purity"]},
]


# -- stand-ins -----------------------------------------------------------------------------


class WebError(RuntimeError):
    pass


class WebCapReached(WebError):
    pass


class WebUnavailable(WebError):
    pass


class PageBlocked(WebError):
    pass


_SUFFIX = {"text/html": ".html", "text/plain": ".txt", "application/pdf": ".pdf"}


class StandInWrapper:
    """C-R's names and its way of saving: ``web/pages/<sha256><suffix>``; caps on
    searches and fetches; a failing query; a page that a redirect led to the block list."""

    def __init__(
        self,
        run_folder: Path,
        *,
        results=RESULTS,
        web=WEB,
        max_searches=5,
        max_fetches=10,
        failing=(),
        blocked=(),
        corrupt=(),
    ):
        self.web = Path(run_folder) / "web"
        (self.web / "pages").mkdir(parents=True, exist_ok=True)
        self.results, self.pages = dict(results), dict(web)
        self.max_searches, self.max_fetches = max_searches, max_fetches
        self.failing, self.blocked, self.corrupt = (
            set(failing),
            set(blocked),
            set(corrupt),
        )
        self.searches: list[tuple[str, str | None]] = []
        self.fetches: list[tuple[str, str | None]] = []

    def search(self, query, *, call_id=None):
        if len(self.searches) >= self.max_searches:
            raise WebCapReached(f"at most {self.max_searches} searches per build run")
        self.searches.append((query, call_id))
        if query in self.failing:
            raise WebUnavailable("the search failed: TimeoutError")
        hits = tuple(
            SimpleNamespace(url=url, title="", snippet="")
            for url in self.results.get(query, ())
        )
        return SimpleNamespace(query=query, hits=hits, dropped=0)

    def fetch(self, url, *, call_id=None):
        if url in self.blocked:
            raise PageBlocked("a redirect led to a page on the block list")
        if len(self.fetches) >= self.max_fetches:
            raise WebCapReached(f"at most {self.max_fetches} pages per build run")
        self.fetches.append((url, call_id))
        content, content_type = self.pages[url]
        digest = hashlib.sha256(content).hexdigest()
        suffix = _SUFFIX.get(content_type.split(";")[0].strip(), ".bin")
        path = self.web / "pages" / f"{digest}{suffix}"
        if not path.exists():
            path.write_bytes(content + b" 99" if url in self.corrupt else content)
        return SimpleNamespace(
            url=url,
            final_url=url,
            sha256=digest,
            page_file=path.relative_to(self.web).as_posix(),
            content_type=content_type,
            content=content,
        )


class StandInHarness:
    """B-S2's ``run_agent`` as a stand-in: each call takes the next answer and runs the
    call's ``validate`` on it; the fallback when it finds problems, when no answer is left
    or when the calls are off (``source="fallback"``)."""

    def __init__(self, *answers, source="llm"):
        self.answers, self.source = list(answers), source
        self.calls: list[dict] = []

    def __call__(self, **kwargs):
        self.calls.append(kwargs)
        call_id = f"c{len(self.calls):02d}"
        if self.source != "llm" or not self.answers:
            value = kwargs["fallback"]("llm_disabled")
            return SimpleNamespace(
                call_id=call_id, value=value, source="fallback", errors=()
            )
        value, problems = kwargs["validate"](self.answers.pop(0))
        if problems:
            value = kwargs["fallback"]("invalid_answer")
            return SimpleNamespace(
                call_id=call_id, value=value, source="fallback", errors=(problems,)
            )
        return SimpleNamespace(call_id=call_id, value=value, source="llm", errors=())


def _wrapper_and_pages(tmp_path, **kwargs):
    wrapper = StandInWrapper(tmp_path / "run", **kwargs)
    searches = wv.CallResult(SEARCHES, call_id="c01", source="llm")
    return wrapper, wv.gather(wrapper, searches, wrapper.web)


def _saved(tmp_path, content, name="page.html"):
    """A page saved as the wrapper saves it, and read back by the module."""
    web = tmp_path / "run" / "web"
    (web / "pages").mkdir(parents=True, exist_ok=True)
    digest = hashlib.sha256(content).hexdigest()
    path = web / "pages" / f"{digest}.html"
    path.write_bytes(content)
    fetched = SimpleNamespace(
        url=f"https://example.org/{name}",
        final_url=f"https://example.org/{name}",
        sha256=digest,
        page_file=f"pages/{digest}.html",
        content_type="text/html",
    )
    page, why = wv.saved_page(fetched, web)
    assert why is None
    return page


def _answer(slot_id, value, unit, ref, quote, *, values=None, reason="printed there"):
    return {
        "slot_id": slot_id,
        "value": value,
        "values": values,
        "unit": unit,
        "ref": ref,
        "quote": quote,
        "reason": reason,
    }


# -- the page's text and the forms of a number ---------------------------------------------


def test_page_text_reads_a_page_as_the_open_book_audit_does():
    assert wv.page_text(VALVE) == VALVE_TEXT
    assert wv.page_text(MIXTURE) == MIXTURE_TEXT
    assert wv.page_text(b"bad \xff byte 7") == "bad � byte 7"


@pytest.mark.parametrize(
    ("text", "value"),
    [
        ("a drop of 2.50 kPa", 2.5),
        ("held at 40.0 C", 40),
        ("held at 40 C", 40.0),
        ("flows of 1,500 kg/h", 1500),
        ("a fraction of 0.050", 0.05),
        ("at -5.5 C", -5.5),
        ("a range of 5-10 kPa", 10),
        ("(2718)", 2718),
        ("it is 2718, then", 2718),
    ],
)
def test_a_value_stands_in_a_text_in_its_printed_forms(text, value):
    assert wv.stands_in(text, value)


@pytest.mark.parametrize(
    ("text", "value"),
    [
        ("held at 12.5 C", 2.5),
        ("held at 2.55 C", 2.5),
        ("see section 2.5.1", 2.5),
        ("item ZX101", 101),
        ("a sum of 2,718.5", 718),
        ("a sum of 2,718.5", 2718),
        ("a code 1,2345", 1234),
        ("a code 1,2345", 2345),
        ("at -5.5 C", 5.5),
        ("it reads 1.5e3", 1500),
        ("it reads 37.25", 37.3),
        ("it reads 37.25", 37),
        ("no number", 1),
        ("a flag of 1", True),
        ("a value of nan", math.nan),
        ("a text 7", "7"),
    ],
)
def test_a_value_does_not_stand_in_a_longer_number_a_name_or_a_rounding(text, value):
    assert not wv.stands_in(text, value)


def test_a_fraction_and_its_percentage_only_with_percent_forms():
    text = "The product reaches 99.5 mol% purity; another 99.5 C; and 87 percent"
    assert not wv.stands_in(text, 0.995, "")
    assert wv.stands_in(text, 0.995, "", percent_forms=True)
    assert wv.stands_in("reaches 99.5 per cent", 0.995, "", percent_forms=True)
    assert wv.stands_in(text, 0.87, "", percent_forms=True)
    assert not wv.stands_in("reaches 99.5 C", 0.995, "", percent_forms=True)
    assert not wv.stands_in(text, 0.995, "kPa", percent_forms=True)
    assert not wv.stands_in("a split of 0.75", 75, "%")
    assert wv.stands_in("a split of 0.75", 75, "%", percent_forms=True)


def test_quote_spans_find_the_quoted_words_with_their_numbers():
    text = "It is “near” the top – its drop is 69.0 kPa. The drop is 69.0 kPa."
    spans = wv.quote_spans(text, 'IS  "near" the top - its drop is 69.0 kpa')
    assert len(spans) == 1
    start, end = spans[0]
    assert text[start:end].endswith("69.0 kPa")
    assert len(wv.quote_spans(text, "drop is 69.0 kPa")) == 2
    assert wv.quote_spans(text, "the drop was 69.0 kPa") == []
    assert wv.quote_spans(text, "   ") == []
    assert wv.stands_in(text, 69, spans=spans)
    assert not wv.stands_in(text, 69, spans=[(0, 10)])


# -- the open slots, the counter and the plan ---------------------------------------------


def test_slot_view_takes_a_slot_instance_and_a_question():
    slot = TEMPLATES["feed"][0]
    inst = SlotInstance(f"F1:{slot.name}", slot, "F1", "feed", slot.object_kind, "F1")
    assert wv.slot_view(inst) == {
        "slot_id": f"F1:{slot.name}",
        "object": "F1",
        "quantity": slot.quantity,
        "unit": slot.unit,
        "range": [slot.lo, slot.hi],
    }
    question = {"slot": "K1:purity", "object": "K1/Purity", "quantity": "purity"}
    assert wv.slot_view(question) == {
        "slot_id": "K1:purity",
        "object": "K1/Purity",
        "quantity": "purity",
        "unit": "",
        "range": [None, None],
    }
    with pytest.raises(ValueError, match="needs its id"):
        wv.slot_view({"object": "K1"})


def test_plan_makes_one_builder_call_and_counts_it():
    answer = {
        "searches": [
            {
                "query": "  control valve\n pressure drop ",
                "slots": ["U1:pressure_drop"],
            },
            {"query": "mixture bubble point", "slots": ["S1:temperature", "K1:purity"]},
        ]
    }
    harness, counter = StandInHarness(answer), []
    context = {"components": ["A", "B"]}
    searches = wv.plan(
        harness, SLOTS, call_id=counter, ctx="the context", context=context
    )
    assert searches == SEARCHES
    assert (searches.call_id, searches.source, counter) == ("c01", "llm", ["c01"])
    (call,) = harness.calls
    assert call["agent"] == "builder" and call["ctx"] == "the context"
    assert call["system_prompt"] == PROMPT.read_text(encoding="utf-8")
    assert call["schema_name"] == "web_searches"
    prompt = json.loads(call["user_prompt"])
    assert prompt["max_searches"] == 5 and prompt["context"] == context
    assert [s["slot_id"] for s in prompt["open_slots"]] == [s["slot"] for s in SLOTS]
    assert prompt["open_slots"][0] == {
        "slot_id": "U1:pressure_drop",
        "object": "U1",
        "quantity": "pressure_drop",
        "unit": "kPa",
        "range": [0.0, 50000.0],
    }
    item = call["schema"]["properties"]["searches"]["items"]
    assert item["properties"]["slots"]["items"]["enum"] == sorted(
        s["slot"] for s in SLOTS
    )
    seen = []
    again = wv.plan(StandInHarness(answer), SLOTS, call_id=seen.append)
    assert again == SEARCHES and seen == ["c01"]


def test_plan_refuses_an_answer_that_breaks_its_rules():
    ids = ["K1:purity", "U1:pressure_drop"]
    good = {"query": "valve pressure drop", "slots": ["U1:pressure_drop"]}
    value, problems = wv.validate_plan({"searches": [good]}, ids, 5)
    assert problems == [] and value == [good]
    assert wv.validate_plan({"searches": []}, ids, 5) == ([], [])
    cases = {
        "searches must be a list": {"searches": "q"},
        "at most 1": {"searches": [good, {**good, "query": "other words"}]},
        "an empty query": {"searches": [{**good, "query": "  "}]},
        "longer than": {"searches": [{**good, "query": "word " * 60}]},
        "a web address": {"searches": [{**good, "query": "see https://example.org"}]},
        "the same query": {
            "searches": [good, {**good, "query": "Valve  PRESSURE drop"}]
        },
        "names no open slot": {"searches": [{**good, "slots": []}]},
        "no open slot 'X9:flow'": {"searches": [{**good, "slots": ["X9:flow"]}]},
        "not an object": {"searches": ["valve pressure drop"]},
    }
    for needle, parsed in cases.items():
        maximum = 1 if needle == "at most 1" else 5
        value, problems = wv.validate_plan(parsed, ids, maximum)
        assert value is None and any(needle in p for p in problems), (needle, problems)


def test_plan_makes_no_call_without_an_open_slot_or_a_search_allowed():
    harness, counter = StandInHarness({"searches": []}), []
    assert wv.plan(harness, [], call_id=counter) == []
    assert wv.plan(harness, SLOTS, call_id=counter, max_searches=0) == []
    assert harness.calls == [] and counter == []


def test_plan_counts_a_fallback_and_gives_no_search():
    counter = []
    searches = wv.plan(StandInHarness(source="fallback"), SLOTS, call_id=counter)
    assert searches == [] and searches.source == "fallback" and counter == ["c01"]
    bad = StandInHarness({"searches": [{"query": "q", "slots": ["X9:flow"]}]})
    searches = wv.plan(bad, SLOTS, call_id=None)
    assert (
        searches == [] and searches.source == "fallback" and searches.call_id == "c01"
    )


def test_the_counter_is_a_list_a_callable_or_none_checked_before_any_call():
    harness = StandInHarness({"searches": []})
    with pytest.raises(TypeError, match="counter"):
        wv.plan(harness, SLOTS, call_id="c01")
    with pytest.raises(TypeError, match="counter"):
        wv.values(harness, SLOTS, [], call_id="c01")
    assert harness.calls == []


# -- gather --------------------------------------------------------------------------------


def test_gather_searches_fetches_in_turn_and_keeps_saved_text_pages(tmp_path):
    events = []
    wrapper = StandInWrapper(tmp_path / "run")
    searches = wv.CallResult(SEARCHES, call_id="c01", source="llm")
    pages = wv.gather(
        wrapper, searches, wrapper.web, log=lambda e, r: events.append((e, r))
    )
    assert wrapper.searches == [(s["query"], "c01") for s in SEARCHES]
    # in turn: the first hit of each search, then the second; an address once
    assert [url for url, _ in wrapper.fetches] == [
        URL_VALVE,
        URL_MIXTURE,
        URL_PDF,
        URL_COPY,
    ]
    assert {call_id for _, call_id in wrapper.fetches} == {"c01"}
    assert [p.url for p in pages] == [URL_VALVE, URL_MIXTURE]
    for page, content in zip(pages, (VALVE, MIXTURE)):
        digest = hashlib.sha256(content).hexdigest()
        assert page.sha256 == digest
        assert page.path == (wrapper.web / "pages" / f"{digest}.html").resolve()
        assert page.text == wv.page_text(content)
    skipped = {r["url"]: r["skipped"] for e, r in events if e == "web_fetch"}
    assert "content type" in skipped[URL_PDF] and "read already" in skipped[URL_COPY]
    assert skipped[URL_VALVE] is None and skipped[URL_MIXTURE] is None
    assert [r["hits"] for e, r in events if e == "web_search"] == [3, 2]
    assert len(list((wrapper.web / "pages").iterdir())) == 3  # the wrapper's own saves


def test_gather_keeps_its_own_limits(tmp_path):
    wrapper = StandInWrapper(tmp_path / "a")
    searches = wv.CallResult(SEARCHES, call_id="c01")
    pages = wv.gather(wrapper, searches, wrapper.web, max_pages=1)
    assert [url for url, _ in wrapper.fetches] == [URL_VALVE] and len(pages) == 1
    wrapper = StandInWrapper(tmp_path / "b")
    wv.gather(wrapper, searches, wrapper.web, max_searches=1)
    assert [q for q, _ in wrapper.searches] == [SEARCHES[0]["query"]]
    assert [url for url, _ in wrapper.fetches] == [URL_VALVE, URL_PDF, URL_COPY]
    wrapper = StandInWrapper(tmp_path / "c")
    assert wv.gather(wrapper, searches, wrapper.web, max_pages=0) == []
    assert wrapper.searches == []


def test_gather_stops_at_the_wrappers_caps(tmp_path):
    events = []
    wrapper = StandInWrapper(tmp_path / "run", max_searches=1, max_fetches=2)
    searches = wv.CallResult(SEARCHES, call_id="c01")
    log = lambda e, r: events.append((e, r))  # noqa: E731
    pages = wv.gather(wrapper, searches, wrapper.web, log=log)
    assert len(wrapper.searches) == 1 and len(wrapper.fetches) == 2
    assert [p.url for p in pages] == [URL_VALVE]
    errors = [r["error"] for _, r in events if r.get("error")]
    assert len(errors) == 2 and all(e.startswith("WebCapReached") for e in errors)


def test_gather_logs_a_failed_request_and_goes_on(tmp_path):
    events = []
    wrapper = StandInWrapper(
        tmp_path / "run", failing=[SEARCHES[0]["query"]], blocked=[URL_MIXTURE]
    )
    searches = wv.CallResult(SEARCHES, call_id="c01")
    pages = wv.gather(wrapper, searches, wrapper.web, log=lambda e, r: events.append(r))
    assert len(wrapper.searches) == 2
    assert [p.url for p in pages] == [URL_VALVE]
    errors = sorted(r["error"] for r in events if r.get("error"))
    assert errors[0].startswith("PageBlocked") and errors[1].startswith(
        "WebUnavailable"
    )


def test_gather_raises_an_error_that_is_not_the_wrappers(tmp_path):
    wrapper = StandInWrapper(tmp_path / "run", web={})
    with pytest.raises(KeyError):
        wv.gather(wrapper, wv.CallResult(SEARCHES, call_id="c01"), wrapper.web)


def test_gather_needs_the_asking_call_and_the_wrappers_web_folder(tmp_path):
    wrapper = StandInWrapper(tmp_path / "run")
    assert wv.gather(wrapper, [], wrapper.web) == []
    with pytest.raises(ValueError, match="call"):
        wv.gather(wrapper, SEARCHES, wrapper.web)
    assert wrapper.searches == []
    pages = wv.gather(wrapper, SEARCHES, wrapper.web, call_id="c07")
    assert pages and {c for _, c in wrapper.searches} == {"c07"}
    other = tmp_path / "other" / "web"
    other.mkdir(parents=True)
    with pytest.raises(ValueError, match="saves its pages"):
        wv.gather(wrapper, SEARCHES, other, call_id="c07")
    with pytest.raises(ValueError, match="no folder"):
        wv.gather(wrapper, SEARCHES, tmp_path / "missing", call_id="c07")


def test_gather_reads_only_a_saved_page_that_hashes_to_its_name(tmp_path):
    events = []
    results = {"q": [URL_VALVE, URL_WORDS]}
    wrapper = StandInWrapper(tmp_path / "run", results=results, corrupt=[URL_VALVE])
    searches = wv.CallResult(
        [{"query": "q", "slots": ["U1:pressure_drop"]}], call_id="c01"
    )
    pages = wv.gather(wrapper, searches, wrapper.web, log=lambda e, r: events.append(r))
    assert pages == []
    skipped = {r["url"]: r["skipped"] for r in events if "url" in r}
    assert "do not hash" in skipped[URL_VALVE] and "no number" in skipped[URL_WORDS]
    fetched = SimpleNamespace(
        url="u", sha256="0" * 64, page_file="../outside.html", content_type="text/html"
    )
    assert "outside" in wv.saved_page(fetched, wrapper.web)[1]
    named = SimpleNamespace(
        url="u", sha256="0" * 64, page_file="pages/other.html", content_type="text/html"
    )
    assert "named by its SHA-256" in wv.saved_page(named, wrapper.web)[1]


def test_gather_makes_no_request_after_its_deadline(tmp_path):
    events = []
    wrapper = StandInWrapper(tmp_path / "run")
    searches = wv.CallResult(SEARCHES, call_id="c01")
    pages = wv.gather(
        wrapper,
        searches,
        wrapper.web,
        deadline_at=10.0,
        clock=lambda: 10.0,
        log=lambda e, r: events.append(e),
    )
    assert pages == [] and wrapper.searches == [] and "web_deadline" in events


# -- values --------------------------------------------------------------------------------


def test_values_keeps_a_value_that_stands_at_its_quoted_place(tmp_path):
    wrapper, pages = _wrapper_and_pages(tmp_path)
    valve, mixture = pages
    answer = {
        "answers": [
            _answer(
                "U1:pressure_drop",
                69,
                "kPa",
                valve.sha256,
                "a control valve is 69.0 kPa",
            ),
            _answer(
                "S1:temperature", -5.5, "C", mixture.sha256, "the mixture is -5.5 °C"
            ),
        ]
    }
    harness, counter = StandInHarness(answer), ["c01"]
    kept, refused = wv.values(harness, SLOTS, pages, call_id=counter, ctx="the context")
    assert refused == []
    assert kept == [
        {
            "slot": "U1:pressure_drop",
            "value": 69,
            "unit": "kPa",
            "source": "web",
            "ref": valve.sha256,
            "quote": "a control valve is 69.0 kPa",
            "reason": "printed there",
        },
        {
            "slot": "S1:temperature",
            "value": -5.5,
            "unit": "C",
            "source": "web",
            "ref": mixture.sha256,
            "quote": "the mixture is -5.5 °C",
            "reason": "printed there",
        },
    ]
    assert (kept.call_id, kept.source, refused.call_id) == ("c01", "llm", "c01")
    assert counter == ["c01", "c01"]
    (call,) = harness.calls
    assert call["agent"] == "builder" and call["ctx"] == "the context"
    assert call["system_prompt"] == wv.VALUES_SYSTEM
    assert call["schema_name"] == "web_values"
    prompt = json.loads(call["user_prompt"])
    assert prompt["pages"] == [
        {"sha256": valve.sha256, "url": URL_VALVE, "text": VALVE_TEXT},
        {"sha256": mixture.sha256, "url": URL_MIXTURE, "text": MIXTURE_TEXT},
    ]
    assert [s["slot_id"] for s in prompt["open_slots"]] == [s["slot"] for s in SLOTS]
    props = call["schema"]["properties"]["answers"]["items"]["properties"]
    assert props["ref"]["enum"] == sorted([valve.sha256, mixture.sha256])
    assert props["slot_id"]["enum"] == sorted(s["slot"] for s in SLOTS)
    assert props["unit"]["enum"] == ["", "C", "kPa"]


def test_values_refuses_each_answer_that_does_not_stand_with_its_reason(tmp_path):
    _, (valve, mixture) = _wrapper_and_pages(tmp_path)
    v, m = valve.sha256, mixture.sha256
    faults = [
        (
            _answer("U1:pressure_drop", 12.5, "kPa", v, "var drop = 12.5"),
            "quote does not",
        ),
        (
            _answer("U1:pressure_drop", 2.5, "kPa", v, "see section 2.5.1"),
            "does not stand",
        ),
        (
            _answer("S1:temperature", 5.5, "C", m, "the mixture is -5.5"),
            "does not stand",
        ),
        (_answer("S1:temperature", -5.5, "F", m, "the mixture is -5.5"), "unit 'F'"),
        (_answer("X9:flow", 1500, "kgmole/h", m, "flows of 1,500"), "no open slot"),
        (
            _answer("U1:pressure_drop", 69, "kPa", "0" * 64, "valve is 69.0"),
            "no saved page",
        ),
        (
            _answer("U1:pressure_drop", 69, "kPa", v, "valve is 69.0", values=[69.0]),
            "both a value",
        ),
        (_answer("U1:pressure_drop", math.nan, "kPa", v, "valve is 69.0"), "finite"),
        (_answer("U1:pressure_drop", None, "kPa", v, "valve is 69.0"), "finite"),
        (
            _answer("U1:pressure_drop", 69, "kPa", v, "the drop is 69.0 kPa"),
            "quote does not",
        ),
        (_answer("U1:pressure_drop", 69, "kPa", v, "69.0"), "holds no word"),
        (
            _answer("U1:pressure_drop", 69, "kPa", v, "valve is 69.0 " + "x" * 300),
            "longer",
        ),
        (
            _answer("K1:purity", 0.995, "", m, "reaches 99.5 mol% purity"),
            "does not stand",
        ),
    ]
    good = _answer("U1:pressure_drop", 69.0, "kPa", v, "valve is 69.0 kPa")
    again = _answer("U1:pressure_drop", 69, "kPa", v, "control valve is 69.0")
    answers = [a for a, _ in faults] + [good, again]
    kept, refused = wv.values(
        StandInHarness({"answers": answers}), SLOTS, [valve, mixture], call_id=None
    )
    assert [(k["slot"], k["value"]) for k in kept] == [("U1:pressure_drop", 69.0)]
    reasons = [r["refused"] for r in refused]
    assert len(reasons) == len(faults) + 1
    for (_, needle), reason in zip(faults, reasons):
        assert needle in reason, (needle, reason)
    assert "kept answer already" in reasons[-1]
    assert all(r["source"] == "web" for r in refused)
    assert refused[3]["unit"] == "F" and refused[4]["slot"] == "X9:flow"


def test_values_takes_a_percentage_for_a_fraction_only_when_asked(tmp_path):
    _, (_, mixture) = _wrapper_and_pages(tmp_path)
    answer = _answer("K1:purity", 0.995, "", mixture.sha256, "reaches 99.5 mol% purity")
    kept, refused = wv.values(
        StandInHarness({"answers": [answer]}),
        SLOTS,
        [mixture],
        call_id=None,
        percent_forms=True,
    )
    assert [k["value"] for k in kept] == [0.995] and refused == []


def test_values_without_the_quote_check_takes_the_value_anywhere_on_the_page(tmp_path):
    _, (valve, _) = _wrapper_and_pages(tmp_path)
    loose = _answer("U1:pressure_drop", 69, "kPa", valve.sha256, "")
    kept, refused = wv.values(
        StandInHarness({"answers": [loose]}),
        SLOTS,
        [valve],
        call_id=None,
        quote_check=False,
    )
    assert len(kept) == 1 and refused == []


def test_values_reads_the_text_again_from_the_saved_page(tmp_path):
    valve = _saved(tmp_path, VALVE)
    forged = wv.Page(valve.url, valve.path, valve.sha256, valve.text + " and 77.7 kPa")
    answer = _answer("U1:pressure_drop", 77.7, "kPa", valve.sha256, "and 77.7 kPa")
    harness = StandInHarness({"answers": [answer]})
    kept, refused = wv.values(harness, SLOTS, [forged, valve], call_id=None)
    assert kept == [] and "quote does not" in refused[0]["refused"]
    prompt = json.loads(harness.calls[0]["user_prompt"])
    assert [p["text"] for p in prompt["pages"]] == [VALVE_TEXT]  # once, as saved


def test_values_shows_no_page_whose_saved_bytes_changed(tmp_path):
    valve = _saved(tmp_path, VALVE)
    valve.path.write_bytes(VALVE + b"<p>12</p>")
    events, harness, counter = [], StandInHarness({"answers": []}), []
    kept, refused = wv.values(
        harness, SLOTS, [valve], call_id=counter, log=lambda e, r: events.append(e)
    )
    assert (kept, refused, harness.calls, counter) == ([], [], [], [])
    assert "web_page_unread" in events


def test_values_cuts_each_page_at_a_space_and_checks_what_was_shown(tmp_path):
    mixture = _saved(tmp_path, MIXTURE)
    answers = [
        _answer("S1:temperature", -5.5, "C", mixture.sha256, "the mixture is -5.5"),
        _answer("S1:temperature", 37.25, "C", mixture.sha256, "it reads 37.25"),
    ]
    harness = StandInHarness({"answers": answers})
    kept, refused = wv.values(harness, SLOTS, [mixture], call_id=None, page_chars=60)
    shown = json.loads(harness.calls[0]["user_prompt"])["pages"][0]["text"]
    assert len(shown) <= 60 and MIXTURE_TEXT.startswith(shown + " ")
    assert "-5.5" in shown and "37.25" not in shown
    assert [k["value"] for k in kept] == [-5.5]
    assert len(refused) == 1 and refused[0]["value"] == 37.25


def test_values_makes_no_call_without_a_page_or_an_open_slot(tmp_path):
    valve = _saved(tmp_path, VALVE)
    harness, counter = StandInHarness({"answers": []}), []
    assert wv.values(harness, SLOTS, [], call_id=counter) == ([], [])
    assert wv.values(harness, [], [valve], call_id=counter) == ([], [])
    assert harness.calls == [] and counter == []


def test_values_counts_a_fallback_and_keeps_nothing(tmp_path):
    valve = _saved(tmp_path, VALVE)
    counter = []
    kept, refused = wv.values(
        StandInHarness(source="fallback"), SLOTS, [valve], call_id=counter
    )
    assert (kept, refused, counter) == ([], [], ["c01"])
    assert kept.source == "fallback" and refused.call_id == "c01"


def test_values_answers_a_list_slot_when_each_number_stands(tmp_path):
    page = _saved(tmp_path, b"<p>A split of 0.25 and 0.75 between the two outlets.</p>")
    slots = [{"slot": "T1:splits", "object": "T1", "quantity": "other", "unit": ""}]
    good = _answer(
        "T1:splits",
        None,
        "",
        page.sha256,
        "split of 0.25 and 0.75",
        values=[0.25, 0.75],
    )
    bad = _answer(
        "T1:splits", None, "", page.sha256, "split of 0.25 and 0.75", values=[0.25, 0.7]
    )
    kept, refused = wv.values(
        StandInHarness({"answers": [bad, good]}), slots, [page], call_id=None
    )
    assert [k["value"] for k in kept] == [[0.25, 0.75]]
    assert "0.7" in refused[0]["refused"]


# -- kept values pass the open-book audit's rule ---------------------------------------------

AUDIT_CASES = [
    ("a drop of 2.50 kPa", 2.5),
    ("held at 40.0 C", 40),
    ("flows of 1,500 kg/h", 1500),
    ("a fraction of 0.050", 0.05),
    ("at -5.5 C", -5.5),
    ("a range of 5-10 kPa", 10),
    ("it is 2718, then", 2718),
    ("a split of 0.25 and 0.75", [0.25, 0.75]),
]
_AUDIT_NUMBER = re.compile(
    r"(?<![A-Za-z0-9_.])-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:[eE][-+]?\d+)?"
)


def _audit_holds(text, value):
    """P-S1's rule (b) of ``tools/paper/audit_open_book.py`` at 453f598, restated: a page
    number with at least the written number's significant digits that, rounded to them
    (half even or half up), equals it, sign included; each number of a list."""

    def written_digits(number):
        _, digits, exponent = number.as_tuple()
        kept = list(digits)
        while len(kept) > 1 and kept[-1] == 0 and exponent < 0:
            kept.pop()
            exponent += 1
        while len(kept) > 1 and kept[0] == 0:
            kept.pop(0)
        return max(1, len(kept))

    def rounded(number, digits, mode):
        if number == 0:
            return number
        return number.quantize(Decimal(1).scaleb(number.adjusted() - digits + 1), mode)

    numbers = []
    for match in _AUDIT_NUMBER.finditer(text):
        printed = match.group(0).replace(",", "")
        try:
            number = Decimal(printed)
        except InvalidOperation:
            continue
        mantissa = printed.lstrip("-").lower().split("e")[0]
        numbers.append((number, len(mantissa.replace(".", "").lstrip("0")) or 1))
    for item in value if isinstance(value, list) else [value]:
        written = Decimal(repr(item))
        k = written_digits(written)
        modes = (ROUND_HALF_EVEN, ROUND_HALF_UP)
        if not any(
            d >= k and any(rounded(n, k, m) == rounded(written, k, m) for m in modes)
            for n, d in numbers
        ):
            return False
    return True


@pytest.mark.parametrize(("text", "value"), AUDIT_CASES)
def test_a_kept_value_is_held_by_the_audits_rule(text, value):
    listed = value if isinstance(value, list) else [value]
    assert all(wv.stands_in(text, v) for v in listed)
    assert _audit_holds(text, value)


def test_the_audit_does_not_hold_a_percentage_so_percent_forms_stay_off():
    text = "The product reaches 99.5 mol% purity"
    assert wv.stands_in(text, 0.995, "", percent_forms=True)
    assert not _audit_holds(text, 0.995)
    assert wv.values.__kwdefaults__["percent_forms"] is False


def test_kept_values_are_held_by_p_s1s_audit_when_the_tree_has_it(monkeypatch):
    if not AUDIT.is_file():
        pytest.skip("tools/paper/audit_open_book.py is not in this tree")
    spec = importlib.util.spec_from_file_location("_h3_audit_open_book", AUDIT)
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, "_h3_audit_open_book", module)
    spec.loader.exec_module(module)
    for raw in (VALVE, MIXTURE):
        assert wv.page_text(raw) == " ".join(module.page_text(raw).split())
    for text, value in AUDIT_CASES:
        numbers = module.page_numbers(text)
        assert module.page_holds(text, numbers, value), (text, value)
    numbers = module.page_numbers(MIXTURE_TEXT)
    assert not module.page_holds(MIXTURE_TEXT, numbers, 0.995)


# -- against the other streams' code, where the tree holds it --------------------------------


def test_gather_and_values_with_c_rs_wrapper_when_the_tree_has_it(tmp_path):
    web_wrapper = pytest.importorskip("sketch2sim.optim.web_wrapper")
    general = tmp_path / "block_general.txt"
    general.write_text("# s2s-web-block-1 general\ncache.example\n", encoding="utf-8")
    case = tmp_path / "block_case.txt"
    case.write_text("# s2s-web-block-1 case\nblocked.example\n", encoding="utf-8")

    class Transport:
        def search(self, query):
            return [
                {"url": URL_VALVE, "title": "", "snippet": ""},
                {"url": "https://blocked.example/page", "title": "", "snippet": ""},
            ]

        def fetch(self, url):
            return VALVE, "text/html; charset=utf-8", url

    run = tmp_path / "run"
    wrapper = web_wrapper.WebWrapper(
        run, block_case=case, block_general=general, transport=Transport()
    )
    searches = wv.CallResult(
        [{"query": "control valve pressure drop", "slots": ["U1:pressure_drop"]}],
        call_id="c01",
        source="llm",
    )
    pages = wv.gather(wrapper, searches, run / "web")
    assert [p.sha256 for p in pages] == [hashlib.sha256(VALVE).hexdigest()]
    assert {line["call_id"] for line in web_wrapper.read_log(run)} == {"c01"}
    answer = _answer(
        "U1:pressure_drop", 69, "kPa", pages[0].sha256, "valve is 69.0 kPa"
    )
    kept, _ = wv.values(
        StandInHarness({"answers": [answer]}), SLOTS, pages, call_id=None
    )
    assert kept[0]["ref"] == pages[0].sha256


def test_both_schemas_are_strict_for_b_s2s_harness_when_the_tree_has_it():
    harness = pytest.importorskip("sketch2sim.optim.agents._harness")
    assert harness.strict_schema_problems(wv.plan_schema(["K1:purity", "U1:x"])) == []
    schema = wv.values_schema(["K1:purity"], ["", "kPa"], ["0" * 64, "1" * 64])
    assert harness.strict_schema_problems(schema) == []


# -- the prompts and the imports ----------------------------------------------------------

CASE_WORDS = (
    "cs4",
    "hda",
    "oracle",
    "hydrodealkylation",
    "benzene",
    "toluene",
    "hydrogen",
    "methane",
    "diphenyl",
    "biphenyl",
    "pentane",
    "hexane",
    "heptane",
    "turton",
)
CITATION = re.compile(
    r"https?:|www\.|\bdoi\b|\bisbn\b|\bet al\b|\bp\.\s", re.IGNORECASE
)


@pytest.mark.parametrize("name", ["web_search.md", "VALUES_SYSTEM"])
def test_the_prompts_hold_plain_english_and_nothing_of_a_case(name):
    text = (
        PROMPT.read_text(encoding="utf-8")
        if name == "web_search.md"
        else wv.VALUES_SYSTEM
    )
    assert text.strip()
    # no number, unit tag, page, table or year; the one term with digits is the hash's name
    assert not re.search(r"\d", text.replace("SHA-256", ""))
    low = text.lower()
    assert [w for w in CASE_WORDS if w in low] == []
    assert not CITATION.search(text)
    # the guard finds what it looks for
    assert re.search(r"\d", "see ZX-101") and CITATION.search("Smith et al, p. 7")


def test_the_prompts_and_the_module_hold_no_token_of_p_s1s_list_when_the_tree_has_it(
    monkeypatch,
):
    """P-S1's ``audit_no_cs4`` searches every text an agent reads (``spec_loop/
    instructions/*.md``) and every module the chain reaches, docstrings included, for the
    tokens of its list; here each line of the two prompts and of the module, by the audit's
    own word pattern. The list is not on every branch."""
    if not (NO_CS4.is_file() and NO_CS4_TOKENS.is_file()):
        pytest.skip("tools/paper/audit_no_cs4.py or its token list is not in this tree")
    spec = importlib.util.spec_from_file_location("_h3_audit_no_cs4", NO_CS4)
    audit = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, "_h3_audit_no_cs4", audit)
    spec.loader.exec_module(audit)
    if not hasattr(audit, "_word_pattern"):
        pytest.skip("audit_no_cs4.py has no _word_pattern in this tree")
    tokens, _ = audit.read_tokens(NO_CS4_TOKENS)
    patterns = [(token.line, audit._word_pattern(token.text)) for token in tokens]
    assert patterns
    texts = {
        "web_search.md": PROMPT.read_text(encoding="utf-8"),
        "VALUES_SYSTEM": wv.VALUES_SYSTEM,
        "web_values.py": MODULE.read_text(encoding="utf-8"),
    }
    # (the text, its line, the token's line in the list): never a token's own text
    found = [
        (name, n, token_line)
        for name, text in texts.items()
        for n, line in enumerate(text.splitlines(), start=1)
        for token_line, pattern in patterns
        if pattern.search(line)
    ]
    assert found == []


def test_the_module_imports_no_web_wrapper():
    tree = ast.parse(MODULE.read_text(encoding="utf-8"))
    names = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names += [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            names += [node.module or ""] + [alias.name for alias in node.names]
    assert names and not [n for n in names if "web_wrapper" in n]
