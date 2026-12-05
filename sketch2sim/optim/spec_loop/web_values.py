"""The builder's web path in an open-book run: the flag ``--web`` (``STRUCTURE.md``
sections 7 and 9; ``RULES.md`` section 3, rule 23).

B-S1's helper task H3 (``progress/B-S1.md``, "Tasks a second or third session on machine B
could take"), after C-R's web flow that B-S1 took on 2 December. The stage calls three
functions, in this order, before the door:

1. :func:`plan`: one harness call under the agent name ``builder``, before the values call.
   It sees the open slots (and the ``context`` that the stage shows it) and answers in JSON
   the searches it wants, each ``{"query", "slots"}`` (the open slots that the search
   serves), at most ``max_searches``. Its system prompt is ``instructions/web_search.md``.
2. :func:`gather`: each search through the web wrapper's ``search``, then the hits, in turn,
   through its ``fetch``, under ``max_searches`` and ``max_pages`` (the defaults are the
   wrapper's own caps, which it also keeps itself), with the plan's call id as the call that
   asked (the web log's ``call_id``). The wrapper saves each page under
   ``<run folder>/web/pages/``, named by its SHA-256; this module saves nothing. It reads a
   page back from its saved file only when the file lies in ``web_folder``, is named by its
   SHA-256 and its bytes hash to it, when the page is HTML or plain text (the audit reads a
   saved page's bytes as text, which a PDF's compressed bytes are not), when no earlier page
   had the same bytes, and when its text holds a number. A page that the block list
   refuses (``PageBlocked``) is no page fetched: the next hit is asked, and it uses none
   of ``max_pages``. Only the hits of the searches are fetched, never the address that
   a redirect led to or one that a page names (amendment 22, 22.6).
3. :func:`values`: one harness call under ``builder`` that sees the open slots and each
   saved page's text with its SHA-256 (read again from the saved file, cut at a space after
   at most ``page_chars`` characters). Per slot it may answer a number (or a list), the
   slot's unit, the page's SHA-256 as ``ref``, the words of the page around the number
   (``quote``) and its reason. Code keeps an answer only when its value stands in the text
   of the page it names, inside the words it quotes; kept, it reads ``{"slot", "value",
   "unit", "source": "web", "ref": <the page's SHA-256>}`` with the ``quote`` and the
   ``reason``. Every other answer is refused, with the same keys and ``refused`` (why); the
   stage counts each refused answer as a refused try.

``call_id`` of :func:`plan` and :func:`values` is the stage's counter of the build run's
harness calls (the pool of ``reader`` and ``builder``, ``free_rounds.CALL_LIMIT``): a list,
to which the id of the call
made is appended, or a callable, called with it, or None. Each result also carries that id
as ``call_id`` (a :class:`CallResult`). ``run_agent`` is B-S2's harness function, called
with the keywords of ``values_agent.fill``; ``ctx``, when given, is passed on to it.

The wrapper is taken as a protocol with the names of C-R's ``web_wrapper.py``:
``search(query, *, call_id)``, whose result has ``hits``, each with ``url``; ``fetch(url, *,
call_id)``, whose page has ``url``, ``final_url``, ``sha256``, ``page_file`` (relative to
``<run folder>/web``) and ``content_type``; ``web``, its web folder. Its errors derive from a
class named ``WebError``; a cap's is ``WebCapReached``. This module imports no
``web_wrapper`` (it is not on this branch).

**A page's text** is read as P-S1's open-book audit reads a saved page
(``tools/paper/audit_open_book.py``, ``page_text``): the bytes as UTF-8 with bad bytes
replaced, each script and style block and each tag replaced by a space, HTML entities
undone, the minus sign read as ``-``; then each run of white space made one space.

**A value stands in a text** when the text prints a number equal to it, sign included, with
at least as many significant digits as the value written in its shortest form (P-S1's count:
zeros at the end of a fraction do not count, those of an integer do). So ``2.5`` stands in
"2.50" and ``40`` in "40.0"; a number is read with its thousands separators ("1,500") and
never as part of a longer number or of a name: "12.5", "2.55", "2.5.1" and "ZX101" hold no
``2.5`` and no ``101``. This is P-S1's rule (b) with equality in place of its rounding, so a
value kept here is held by that audit. With ``percent_forms`` a fraction of at most 1 also
stands as its percentage printed with a percent sign ("99.5 mol%" for ``0.995``), and a
percentage as its fraction; it is off by default, because P-S1's audit does not recognise a
converted value. No case name, unit tag or number of a case stands in this module or in its
prompts.
"""

from __future__ import annotations

import hashlib
import html
import json
import math
import re
import time
from collections.abc import Callable, Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, NamedTuple

BUILDER = "builder"
SOURCE = "web"
MAX_SEARCHES = 5
"""Searches per build run: C-R's ``web_wrapper.MAX_SEARCHES``."""
MAX_PAGES = 10
"""Pages fetched per build run: C-R's ``web_wrapper.MAX_FETCHES``."""
QUERY_CHARS = 200
"""The longest query, in characters."""
PAGE_CHARS = 15_000
"""The characters of one page's text that the values call sees, cut at a space."""
QUOTE_CHARS = 300
"""The longest quote that ties a value to its place on a page."""
TEXT_TYPES = frozenset({"text/html", "application/xhtml+xml", "text/plain"})
"""The content types whose saved bytes are read as text."""
INSTRUCTIONS = Path(__file__).resolve().parent / "instructions" / "web_search.md"
PLAN_SCHEMA_NAME = "web_searches"
VALUES_SCHEMA_NAME = "web_values"

VALUES_SYSTEM = (
    "You read saved web pages to find values for the open slots of a process simulation. "
    "Each page comes with its SHA-256 and its text. Answer a slot only where a page prints "
    "the value of that slot's quantity for that kind of object, in the slot's unit. Give "
    "the number as the page prints it, though you may leave out zeros at its end: in "
    "'value', or as a list in 'values' for a slot that takes a list, with the other one "
    "null. Give the slot's unit exactly as the slot names it; in 'ref' the SHA-256 of the "
    "page; in 'quote' a few words of the page around the number, copied exactly and with "
    "the number in them; in 'reason' why the value fits the slot. Never convert a unit, "
    "compute, round or estimate: code keeps a value only where the quoted words of the "
    "page print it. Give at most one answer for a slot, and leave out a slot that no page "
    "answers."
)

LogFn = Callable[[str, dict[str, Any]], None]


def _no_log(event: str, record: dict[str, Any]) -> None:
    return None


class CallResult(list):
    """A list of answers with the harness call that gave them: ``call_id`` (None when no
    call was made) and ``source`` (``"llm"``, ``"fallback"``, or None without a call)."""

    def __init__(
        self,
        items: Iterable[Any] = (),
        *,
        call_id: str | None = None,
        source: str | None = None,
    ):
        super().__init__(items)
        self.call_id = call_id
        self.source = source


@dataclass(frozen=True)
class Page:
    """A saved page that the values call may read: its address, its saved file, the file's
    SHA-256 and its text (:func:`page_text`)."""

    url: str
    path: Path
    sha256: str
    text: str


class Number(NamedTuple):
    """A number of a text: its value, its significant digits as printed, its place."""

    value: Decimal
    digits: int
    start: int
    end: int


# -- the open slots and the counter ----------------------------------------------------------


def slot_view(slot: Any) -> dict[str, Any]:
    """An open slot as both calls see it: ``slot_id``, ``object``, ``quantity``, ``unit``
    and ``range``. It takes a ``values_agent.SlotInstance``, or a mapping with ``slot_id``
    (or ``slot``, as a question of ``values_agent.fallback_fill`` names it)."""
    if isinstance(slot, Mapping):
        view = {
            "slot_id": slot.get("slot_id", slot.get("slot")),
            "object": slot.get("object"),
            "quantity": slot.get("quantity"),
            "unit": slot.get("unit", ""),
            "range": list(slot.get("range") or (None, None)),
        }
    else:
        inner = slot.slot
        view = {
            "slot_id": slot.id,
            "object": slot.object_name,
            "quantity": inner.quantity,
            "unit": inner.unit,
            "range": [inner.lo, inner.hi],
        }
    if not isinstance(view["slot_id"], str) or not view["slot_id"]:
        raise ValueError(f"an open slot needs its id: {slot!r}")
    view["unit"] = "" if view["unit"] is None else str(view["unit"])
    return view


def _views(open_slots: Iterable[Any]) -> dict[str, dict[str, Any]]:
    views: dict[str, dict[str, Any]] = {}
    for slot in open_slots:
        view = slot_view(slot)
        views.setdefault(view["slot_id"], view)
    return views


def _counter(call_id: Any) -> Callable[[str], Any] | None:
    """The stage's counter of harness calls, given as ``call_id``: a list (the call's id is
    appended), a callable (called with it) or None."""
    if call_id is None:
        return None
    append = getattr(call_id, "append", None)
    if callable(append):
        return append
    if callable(call_id):
        return call_id
    raise TypeError(
        "call_id is the stage's counter of the build run's harness calls (a list or a "
        f"callable that takes a call id), not {type(call_id).__name__}"
    )


def _call(
    run_agent: Callable[..., Any],
    ctx: Any,
    counter: Callable[[str], Any] | None,
    **kwargs: Any,
) -> tuple[Any, str | None, str | None]:
    """One harness call under ``builder``: (its value when the model answered, else None;
    its call id; its source). The call's id goes to the counter."""
    if ctx is not None:
        kwargs["ctx"] = ctx
    outcome = run_agent(agent=BUILDER, **kwargs)
    call_id = getattr(outcome, "call_id", None)
    if call_id and counter is not None:
        counter(call_id)
    source = getattr(outcome, "source", None)
    return (outcome.value if source == "llm" else None), call_id, source


# -- 1. the plan of searches ---------------------------------------------------------------


def plan_schema(slot_ids: Sequence[str]) -> dict[str, Any]:
    """The strict schema of the plan's answer."""
    return {
        "type": "object",
        "properties": {
            "searches": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                        "slots": {
                            "type": "array",
                            "items": {"type": "string", "enum": sorted(slot_ids)},
                        },
                    },
                    "required": ["query", "slots"],
                    "additionalProperties": False,
                },
            }
        },
        "required": ["searches"],
        "additionalProperties": False,
    }


def validate_plan(
    parsed: Any, slot_ids: Iterable[str], max_searches: int
) -> tuple[list[dict[str, Any]] | None, list[str]]:
    """The plan's check: at most ``max_searches`` searches, each a query of plain words
    (white space made one space, no web address, at most ``QUERY_CHARS``, no two the same
    without regard to case) that serves at least one open slot, named by its id."""
    items = parsed.get("searches") if isinstance(parsed, Mapping) else None
    if not isinstance(items, list):
        return None, ["searches must be a list"]
    known = set(slot_ids)
    problems: list[str] = []
    if len(items) > max_searches:
        problems.append(f"{len(items)} searches: at most {max_searches}")
    out: list[dict[str, Any]] = []
    seen: set[str] = set()
    for n, item in enumerate(items):
        if not isinstance(item, Mapping):
            problems.append(f"searches[{n}]: not an object")
            continue
        query = item.get("query")
        query = " ".join(query.split()) if isinstance(query, str) else ""
        if not query:
            problems.append(f"searches[{n}]: an empty query")
        elif len(query) > QUERY_CHARS:
            problems.append(f"searches[{n}]: the query is longer than {QUERY_CHARS}")
        elif "://" in query or query.lower().startswith("www."):
            problems.append(f"searches[{n}]: the query holds a web address")
        elif query.casefold() in seen:
            problems.append(f"searches[{n}]: the same query as an earlier search")
        seen.add(query.casefold())
        slots = item.get("slots")
        if not isinstance(slots, list) or not slots:
            problems.append(f"searches[{n}]: names no open slot")
            slots = []
        for slot in slots:
            if slot not in known:
                problems.append(f"searches[{n}]: no open slot {slot!r}")
        out.append({"query": query, "slots": list(dict.fromkeys(slots))})
    return (None, problems) if problems else (out, [])


def plan_prompt(
    views: Iterable[Mapping[str, Any]],
    *,
    max_searches: int,
    context: Mapping[str, Any] | None = None,
) -> str:
    """The plan's user prompt: the open slots, the most searches, the stage's context."""
    payload: dict[str, Any] = {
        "open_slots": [dict(v) for v in views],
        "max_searches": max_searches,
    }
    if context is not None:
        payload["context"] = dict(context)
    return json.dumps(payload, indent=1, default=str)


def plan(
    run_agent: Callable[..., Any],
    open_slots: Iterable[Any],
    *,
    call_id: Any,
    ctx: Any = None,
    context: Mapping[str, Any] | None = None,
    max_searches: int = MAX_SEARCHES,
    instructions: str | None = None,
) -> CallResult:
    """The searches that the builder wants, ``[{"query", "slots"}]``, from one ``builder``
    call (none without an open slot or with ``max_searches`` below 1; none on the call's
    fallback)."""
    counter = _counter(call_id)
    views = _views(open_slots)
    if not views or max_searches < 1:
        return CallResult()
    ids = sorted(views)
    system = (
        instructions
        if instructions is not None
        else INSTRUCTIONS.read_text(encoding="utf-8")
    )
    value, made, source = _call(
        run_agent,
        ctx,
        counter,
        system_prompt=system,
        user_prompt=plan_prompt(
            views.values(), max_searches=max_searches, context=context
        ),
        schema=plan_schema(ids),
        schema_name=PLAN_SCHEMA_NAME,
        validate=lambda parsed: validate_plan(parsed, ids, max_searches),
        fallback=lambda reason: [],
    )
    return CallResult(value or [], call_id=made, source=source)


# -- a page's text and its numbers --------------------------------------------------------

_TAGS = re.compile(r"<(script|style)\b.*?</\1\s*>|<[^>]+>", re.IGNORECASE | re.DOTALL)
_SPACE = re.compile(r"\s+")
_NUMBER = re.compile(
    r"(?<![A-Za-z0-9_.])-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:[eE][-+]?\d+)?"
)
"""A number of a page as P-S1's audit reads it (``_PAGE_NUMBER``)."""
_DIGITS = frozenset("0123456789")
_PERCENT_AFTER = re.compile(
    r"\s?(?:(?:mol|mole|wt|mass|vol|volume)\s?)?(?:%|per\s?cent\b)", re.IGNORECASE
)
_WORD = re.compile(r"[^\W\d_]{2,}")
_QUOTE_MAP = str.maketrans(
    {
        "‘": "'",
        "’": "'",
        "“": '"',
        "”": '"',
        "–": "-",
        "—": "-",
        "−": "-",
    }
)


def page_text(content: bytes) -> str:
    """A saved page's text, read as P-S1's audit reads it, with white space made single."""
    text = _TAGS.sub(" ", content.decode("utf-8", errors="replace"))
    text = html.unescape(text).replace("−", "-")
    return _SPACE.sub(" ", text).strip()


def page_numbers(text: str) -> list[Number]:
    """Each number of a text that is not a part of a longer number: the audit's numbers
    less those that a digit, or a comma or a point and a digit, joins to another."""
    out: list[Number] = []
    for match in _NUMBER.finditer(text):
        start, end = match.span()
        if start >= 2 and text[start - 1] == "," and text[start - 2] in _DIGITS:
            continue
        after = text[end : end + 2]
        if after[:1] in _DIGITS or (after[:1] in (".", ",") and after[1:2] in _DIGITS):
            continue
        printed = match.group(0).replace(",", "")
        try:
            value = Decimal(printed)
        except InvalidOperation:
            continue
        mantissa = printed.lstrip("-").lower().split("e")[0]
        digits = len(mantissa.replace(".", "").lstrip("0")) or 1
        out.append(Number(value, digits, start, end))
    return out


def written_digits(value: Decimal) -> int:
    """The significant digits of a written number in its shortest form: zeros at the end
    of a fraction do not count, those at the end of an integer do (P-S1's count)."""
    _, digits, exponent = value.as_tuple()
    kept = list(digits)
    if isinstance(exponent, int):
        while len(kept) > 1 and kept[-1] == 0 and exponent < 0:
            kept.pop()
            exponent += 1
    while len(kept) > 1 and kept[0] == 0:
        kept.pop(0)
    return max(1, len(kept))


def _decimal(value: Any) -> Decimal | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return Decimal(repr(value))


def _forms(
    value: Decimal, unit: str, percent_forms: bool
) -> list[tuple[Decimal, bool]]:
    """The numbers that print a value: (number, whether a percent sign must follow it)."""
    forms = [(value, False)]
    if percent_forms:
        low = unit.strip().lower()
        if "%" in low or "percent" in low or "per cent" in low:
            forms.append((value / 100, False))
        elif (low in ("", "-") or "fraction" in low) and 0 < value <= 1:
            forms.append((value * 100, True))
    return forms


def stands_in(
    text: str,
    value: Any,
    unit: str = "",
    *,
    percent_forms: bool = False,
    spans: Sequence[tuple[int, int]] | None = None,
    numbers: Sequence[Number] | None = None,
) -> bool:
    """Whether a number stands in a text (module docstring): inside one of ``spans`` when
    they are given; ``unit`` is the value's, for ``percent_forms``."""
    written = _decimal(value)
    if written is None:
        return False
    found = page_numbers(text) if numbers is None else numbers
    for target, marked in _forms(written, unit, percent_forms):
        need = written_digits(target)
        for number in found:
            if number.value != target or number.digits < need:
                continue
            if spans is not None and not any(
                s <= number.start and number.end <= e for s, e in spans
            ):
                continue
            if marked and not _PERCENT_AFTER.match(text, number.end):
                continue
            return True
    return False


def quote_spans(text: str, quote: str) -> list[tuple[int, int]]:
    """Where the quoted words stand in a text: white space made single, typographic quotes
    and dashes read plain, case ignored."""
    wanted = _SPACE.sub(" ", quote.translate(_QUOTE_MAP)).strip()
    if not wanted:
        return []
    haystack = text.translate(_QUOTE_MAP)  # one character for one: the places hold
    return [m.span() for m in re.finditer(re.escape(wanted), haystack, re.IGNORECASE)]


# -- 2. the searches and the pages --------------------------------------------------------


def _web_error(error: BaseException) -> str | None:
    """Which error of the wrapper: "cap" for its cap, "blocked" for a page on the block
    list (``PageBlocked``), "web" for another, else None."""
    names = {klass.__name__ for klass in type(error).__mro__}
    if "WebCapReached" in names:
        return "cap"
    if "PageBlocked" in names:
        return "blocked"
    return "web" if "WebError" in names else None


def _error_text(error: BaseException) -> str:
    text = " ".join(str(error).split())
    return f"{type(error).__name__}: {text}"[:300] if text else type(error).__name__


def _hit_urls(result: Any) -> list[str]:
    urls: list[str] = []
    for hit in getattr(result, "hits", None) or ():
        url = hit.get("url") if isinstance(hit, Mapping) else getattr(hit, "url", None)
        if isinstance(url, str) and url and url not in urls:
            urls.append(url)
    return urls


def _in_turn(lists: Sequence[Sequence[str]]) -> Iterator[str]:
    """The first item of each list, then the second of each, and so on."""
    for i in range(max((len(items) for items in lists), default=0)):
        for items in lists:
            if i < len(items):
                yield items[i]


def saved_page(
    fetched: Any, web_folder: Path | str, seen: Iterable[str] = ()
) -> tuple[Page | None, str | None]:
    """The page that a fetch saved, read back from its file; or None, with why not."""
    sha = str(getattr(fetched, "sha256", "") or "")
    page_file = getattr(fetched, "page_file", None)
    kind = str(getattr(fetched, "content_type", "") or "").split(";", 1)[0]
    kind = kind.strip().lower()
    url = str(getattr(fetched, "final_url", None) or getattr(fetched, "url", "") or "")
    if kind not in TEXT_TYPES:
        return None, f"its content type {kind or 'none'} is not read as text"
    if not sha or not page_file:
        return None, "the fetch names no saved page"
    web = Path(web_folder).resolve()
    path = (web / str(page_file)).resolve()
    if web not in path.parents:
        return None, "its saved file lies outside the web folder"
    if path.stem != sha:
        return None, "its saved file is not named by its SHA-256"
    if sha in set(seen):
        return None, "a page with the same bytes is read already"
    try:
        data = path.read_bytes()
    except OSError:
        return None, "its saved file cannot be read"
    if hashlib.sha256(data).hexdigest() != sha:
        return None, "its saved bytes do not hash to its SHA-256"
    text = page_text(data)
    if not page_numbers(text):
        return None, "its text holds no number"
    return Page(url, path, sha, text), None


def gather(
    wrapper: Any,
    searches: Iterable[Mapping[str, Any]],
    web_folder: Path | str,
    *,
    max_searches: int = MAX_SEARCHES,
    max_pages: int = MAX_PAGES,
    call_id: str | None = None,
    log: LogFn = _no_log,
    deadline_at: float | None = None,
    clock: Callable[[], float] = time.monotonic,
) -> list[Page]:
    """The searches through the wrapper, then their hits in turn (an address once), at
    most ``max_searches`` searches and ``max_pages`` fetches; the pages that
    :func:`saved_page` reads back. ``call_id`` is the call that asked, the plan's
    (default: ``searches.call_id``); the wrapper logs it with each request. A request the
    wrapper refuses or fails is logged and the next one made; after its cap, or after
    ``deadline_at`` by ``clock``, no request of that kind is made. A page that the
    block list refuses (``PageBlocked``) uses none of ``max_pages``: the next hit is
    asked (the wrapper's own cap counts what reached its transport; amendment 22, 22.6).
    Only the hits are fetched. Any other error is raised."""
    queries: list[str] = []
    for search in searches:
        query = search.get("query") if isinstance(search, Mapping) else None
        if isinstance(query, str) and query.strip() and query not in queries:
            queries.append(query)
    queries = queries[: max(0, max_searches)]
    if not queries or max_pages < 1:
        return []
    asked = call_id if call_id is not None else getattr(searches, "call_id", None)
    if not asked:
        raise ValueError(
            "a web search needs the call that asked for it (the plan's call id): the web "
            "log names it with each request"
        )
    web = Path(web_folder)
    if not web.is_dir():
        raise ValueError(f"{web} is no folder: give <run folder>/web, the wrapper's")
    own = getattr(wrapper, "web", None)
    if own is not None and Path(own).resolve() != web.resolve():
        raise ValueError(f"the wrapper saves its pages under {own}, not under {web}")
    late = deadline_at is not None
    hit_lists: list[list[str]] = []
    for query in queries:
        if late and clock() >= deadline_at:
            log("web_deadline", {"call_id": asked, "before": "search", "query": query})
            break
        try:
            result = wrapper.search(query, call_id=asked)
        except Exception as error:
            kind = _web_error(error)
            if kind is None:
                raise
            log(
                "web_search",
                {
                    "call_id": asked,
                    "query": query,
                    "hits": None,
                    "error": _error_text(error),
                },
            )
            if kind == "cap":
                break
            continue
        urls = _hit_urls(result)
        log(
            "web_search",
            {"call_id": asked, "query": query, "hits": len(urls), "error": None},
        )
        hit_lists.append(urls)
    pages: list[Page] = []
    tried: set[str] = set()
    made = 0  # the fetches that count: each but a page the block list refused
    for url in _in_turn(hit_lists):
        if made >= max_pages:
            break
        if url in tried:
            continue
        if late and clock() >= deadline_at:
            log("web_deadline", {"call_id": asked, "before": "fetch", "url": url})
            break
        tried.add(url)
        try:
            fetched = wrapper.fetch(url, call_id=asked)
        except Exception as error:
            kind = _web_error(error)
            if kind is None:
                raise
            record = {"call_id": asked, "url": url, "sha256": None, "page": None}
            log("web_fetch", {**record, "error": _error_text(error), "skipped": None})
            if kind == "cap":
                break
            if kind != "blocked":
                made += 1
            continue
        made += 1
        page, why = saved_page(fetched, web, (p.sha256 for p in pages))
        log(
            "web_fetch",
            {
                "call_id": asked,
                "url": url,
                "sha256": getattr(fetched, "sha256", None),
                "page": None if page is None else str(page.path),
                "error": None,
                "skipped": why,
            },
        )
        if page is not None:
            pages.append(page)
    return pages


# -- 3. the values of the pages -----------------------------------------------------------


def values_schema(
    slot_ids: Sequence[str], units: Sequence[str], shas: Sequence[str]
) -> dict[str, Any]:
    """The strict schema of the values call's answer."""
    return {
        "type": "object",
        "properties": {
            "answers": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "slot_id": {"type": "string", "enum": sorted(slot_ids)},
                        "value": {"type": ["number", "null"]},
                        "values": {
                            "type": ["array", "null"],
                            "items": {"type": "number"},
                        },
                        "unit": {"type": "string", "enum": sorted(set(units))},
                        "ref": {"type": "string", "enum": sorted(shas)},
                        "quote": {"type": "string"},
                        "reason": {"type": "string"},
                    },
                    "required": [
                        "slot_id",
                        "value",
                        "values",
                        "unit",
                        "ref",
                        "quote",
                        "reason",
                    ],
                    "additionalProperties": False,
                },
            }
        },
        "required": ["answers"],
        "additionalProperties": False,
    }


def _validate_values(parsed: Any) -> tuple[list[dict[str, Any]] | None, list[str]]:
    """The call's own check is the answer's form; each answer is judged after the call."""
    items = parsed.get("answers") if isinstance(parsed, Mapping) else None
    if not isinstance(items, list):
        return None, ["answers must be a list"]
    bad = [
        f"answers[{n}]: not an object"
        for n, i in enumerate(items)
        if not isinstance(i, Mapping)
    ]
    return (None, bad) if bad else ([dict(i) for i in items], [])


def _cut(text: str, limit: int) -> str:
    """At most ``limit`` characters of a text, cut at a space (a number is never cut)."""
    if len(text) <= limit:
        return text
    head = text[: limit + 1]
    space = head.rfind(" ")
    return head[:space] if space > 0 else ""


def _shown(
    pages: Iterable[Page], page_chars: int, log: LogFn
) -> list[tuple[Page, str]]:
    """Each page once, its text read again from its saved file and cut; a page whose file
    is gone or no longer hashes to its SHA-256 is not shown."""
    out: list[tuple[Page, str]] = []
    seen: set[str] = set()
    for page in pages:
        sha = str(page.sha256)
        if sha in seen:
            continue
        try:
            data = Path(page.path).read_bytes()
        except OSError:
            data = None
        if data is None or hashlib.sha256(data).hexdigest() != sha:
            log("web_page_unread", {"sha256": sha, "path": str(page.path)})
            continue
        seen.add(sha)
        out.append((page, _cut(page_text(data), page_chars)))
    return out


def values_prompt(
    views: Iterable[Mapping[str, Any]],
    shown: Iterable[tuple[Page, str]],
    *,
    context: Mapping[str, Any] | None = None,
) -> str:
    """The values call's user prompt: the open slots, each page with its SHA-256, its
    address and its text, the stage's context."""
    payload: dict[str, Any] = {
        "open_slots": [dict(v) for v in views],
        "pages": [
            {"sha256": p.sha256, "url": p.url, "text": text} for p, text in shown
        ],
    }
    if context is not None:
        payload["context"] = dict(context)
    return json.dumps(payload, indent=1, default=str)


def _judge(
    answer: Mapping[str, Any],
    views: Mapping[str, Mapping[str, Any]],
    texts: Mapping[str, str],
    numbers: Mapping[str, Sequence[Number]],
    kept_slots: set[str],
    *,
    percent_forms: bool,
    quote_check: bool,
) -> tuple[dict[str, Any], str | None]:
    """An answer in the kept form, and why it is refused (None: kept)."""
    slot_id, ref = answer.get("slot_id"), answer.get("ref")
    value, listed = answer.get("value"), answer.get("values")
    number = listed if listed is not None else value
    quote = answer.get("quote")
    item = {
        "slot": slot_id,
        "value": number,
        "unit": answer.get("unit"),
        "source": SOURCE,
        "ref": ref,
        "quote": quote,
        "reason": answer.get("reason"),
    }
    view = views.get(slot_id) if isinstance(slot_id, str) else None
    if view is None:
        return item, f"no open slot {slot_id!r}"
    if slot_id in kept_slots:
        return item, "the slot has a kept answer already"
    text = texts.get(ref) if isinstance(ref, str) else None
    if text is None:
        return item, f"no saved page {ref!r} was shown"
    if answer.get("unit") != view["unit"]:
        return item, f"unit {answer.get('unit')!r} is not the slot's {view['unit']!r}"
    if value is not None and listed is not None:
        return item, "both a value and a list of values"
    items = number if isinstance(number, list) else [number]
    if not items or any(_decimal(n) is None for n in items):
        return item, "no finite number"
    spans = None
    if quote_check:
        quote = quote if isinstance(quote, str) else ""
        if len(quote) > QUOTE_CHARS:
            return item, f"the quote is longer than {QUOTE_CHARS} characters"
        if not _WORD.search(quote):
            return item, "the quote holds no word"
        spans = quote_spans(text, quote)
        if not spans:
            return item, "the quote does not stand in the page's text"
    where = "inside the quoted words" if quote_check else "in the page's text"
    for n in items:
        if not stands_in(
            text,
            n,
            view["unit"],
            percent_forms=percent_forms,
            spans=spans,
            numbers=numbers[ref],
        ):
            return item, f"the value {n!r} does not stand {where}"
    return item, None


def values(
    run_agent: Callable[..., Any],
    open_slots: Iterable[Any],
    pages: Iterable[Page],
    *,
    call_id: Any,
    ctx: Any = None,
    context: Mapping[str, Any] | None = None,
    page_chars: int = PAGE_CHARS,
    percent_forms: bool = False,
    quote_check: bool = True,
    log: LogFn = _no_log,
) -> tuple[CallResult, CallResult]:
    """(kept, refused): the answers of one ``builder`` call over the saved pages (module
    docstring). No call without an open slot or a page that can be shown; nothing kept on
    the call's fallback. ``quote_check`` False keeps a value that stands anywhere in its
    page's text, as the interface's first form did."""
    counter = _counter(call_id)
    views = _views(open_slots)
    shown = _shown(pages, page_chars, log) if views else []
    if not views or not shown:
        return CallResult(), CallResult()
    answers, made, source = _call(
        run_agent,
        ctx,
        counter,
        system_prompt=VALUES_SYSTEM,
        user_prompt=values_prompt(views.values(), shown, context=context),
        schema=values_schema(
            sorted(views),
            [v["unit"] for v in views.values()],
            [p.sha256 for p, _ in shown],
        ),
        schema_name=VALUES_SCHEMA_NAME,
        validate=_validate_values,
        fallback=lambda reason: [],
    )
    kept = CallResult(call_id=made, source=source)
    refused = CallResult(call_id=made, source=source)
    texts = {p.sha256: text for p, text in shown}
    numbers = {sha: page_numbers(text) for sha, text in texts.items()}
    for answer in answers or []:
        item, why = _judge(
            answer,
            views,
            texts,
            numbers,
            {k["slot"] for k in kept},
            percent_forms=percent_forms,
            quote_check=quote_check,
        )
        if why is None:
            kept.append(item)
        else:
            refused.append({**item, "refused": why})
    log(
        "web_values",
        {
            "call_id": made,
            "source": source,
            "pages": len(shown),
            "kept": len(kept),
            "refused": len(refused),
        },
    )
    return kept, refused
