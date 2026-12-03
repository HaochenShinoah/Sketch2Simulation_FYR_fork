"""The one path to the web for the open-book builder (STRUCTURE.md, section 9).

Stream C-R (BRIEF_C-R_chain.md, task 5, point 1; amendment 22, 22.6). B-S1's builder calls it
in an open-book run (``--web``); nothing else of the system reaches the web. It does four
things, and only these:

1. It logs. Every search and every fetch writes one line of ``<run folder>/web/web_log.jsonl``
   with the fields of STRUCTURE.md section 9: ``seq`` (1, 2, 3 and so on, going on from the
   lines already in the file), ``time_utc``, ``call_id`` (the harness call that asked, or
   null), ``query`` (a search) or ``url`` (a fetch), ``page_file`` (the saved page, relative
   to ``<run folder>/web/``, or null), ``sha256`` (of the saved page, or null), ``blocked``
   and ``error`` (amendment 12: the text of a failed request, or null). A fetch line also
   carries ``final_url`` (the address after redirects, null when no answer came) and
   ``block_reason``; a search line carries ``dropped`` (amendment 22, 22.6, sentences 7 and
   8; ``FETCH_FIELDS``, ``SEARCH_FIELDS``). A failed request has its line too, with
   ``page_file`` and ``sha256`` null and ``error`` the failure's class and text, with every
   key-like text removed (only the class for an error of authentication or permission). A
   refusal by the block list is no failed request: ``blocked`` true, ``error`` null.
2. It saves. Every fetched page is saved in ``web/pages/`` under its SHA-256, byte for byte,
   and so is the result list of every search (as JSON). A value that the builder takes from
   the web has origin ``web`` and names that SHA-256 as its ``ref``; P-S1's audit checks that
   the page holds the value. The saved pages stay in the run folder and are never committed.
3. It blocks, by the web block list of amendment 22, 22.6 (below). It refuses to start unless
   both parts are given, readable and well formed, and then writes ``web/block_list.json``:
   each part's kind, SHA-256 and entry count, never a case part's path or entries (a run
   folder whose ``block_list.json`` records other parts is refused). A fetch of an address on
   the list is refused before any request (``blocked`` true, ``block_reason``, nothing saved,
   ``PageBlocked`` raised); so is a fetch whose final address after a redirect is on the list,
   or whose page's text holds a ``text:`` entry, and its content is dropped unsaved. A search
   drops every hit on the list (its address, or a title or snippet that holds a ``text:``
   entry) before the result list is saved or returned; its line then reads ``blocked`` true
   and names each dropped hit in ``dropped`` as ``{"url", "block_reason"}``. A query is never
   refused (22.6 blocks addresses, hits and pages).
4. It caps. At most ``MAX_SEARCHES`` (5) searches and ``MAX_FETCHES`` (10) fetched pages per
   build run, counted from the run folder's log: each search is one model call. A request
   over a cap is refused before the transport is asked (``WebCapReached``); it has its line,
   with ``error`` naming the cap. A refusal by the block list before the request is no request
   and is not counted; a refusal after it (a redirect, the page's text) is.

The web block list (amendment 22, 22.6; STRUCTURE.md, section 9). Two parts, each a UTF-8 file
in the format ``s2s-web-block-1``: the general part ``GENERAL_PART``
(``sketch2sim/optim/web_block_general.txt``, C-R's: caches, archives, translators, readers and
other proxies; document-sharing and shadow-library sites; search-result and book-search pages)
and the case part that ``--web-block-case`` of ``run_case.py`` and of ``spec_loop`` names. The
first line is ``# s2s-web-block-1 general`` or ``# s2s-web-block-1 case``, as the part is
given; then one entry per line, and a comment is a whole line that starts with ``#`` (an
entry followed by a comment is malformed). An entry is a host (it blocks that host and every
host under it), ``label: NAME`` (every host with NAME as one of its labels), an address
prefix that starts with ``http://`` or ``https://`` (every address that starts with it),
``text: WORDS`` (the case part only: any address, hit title or snippet, or fetched page's
text that holds the words) or ``none`` (the case part only, and then its only entry). Any
other line refuses the part (``BlockListMalformed``), named by its line number, never by its
text. Matching (sentence 5): both sides normalized, http and https alike, ``www.``, a final
dot, a user and the ports 80 and 443 dropped, percent-encoding undone until nothing changes,
an IDN encoded and full-width and ideographic dots read as dots, host, path and query compared
without case, repeated slashes, ``.`` and ``..`` resolved, ``+`` read as a space in a query, a
fragment dropped; an address that cannot be read so (no http or https scheme, no host, a bad
port, a backslash or white space) is refused as ``not_checkable``. An address that carries
another in its path or query (anything there that reads as a host name whose last label is
letters and no file ending, with or without a scheme, after a slash, an ``=`` or a word and a
colon) is checked for that address too, and so on until nothing new is carried. A ``text:``
entry matches text in NFKC, the minus sign read as ``-``, case and runs of white space
ignored; in a page, both its text without tags and its raw text (an attribute counts), HTML
entities undone. The rule is the one that P-S1's check (f) of ``audit_open_book.py`` applies,
and its shared stand-in cases (``tests/paper/web_block_cases.json``) are run against this code
where the tree holds them; a text in NFKC and a hit's snippet are read here beyond the audit's
own reading (stricter, on the safe side). A logged ``block_reason`` is ``general:N`` or
``case:N`` (the entry's line), or ``not_checkable``: when several entries match, the case
part's lowest line, else the general part's. The SHA-256 of a part is over its bytes as they
stand. Not built: sentence 7's addresses as SHA-256 only for the case part of a held-out test,
since the chain refuses ``--web`` with ``--kind test`` (RULES.md, rule 23) until Haochen
allows an open-book run on a test.

The ``transport`` object does the requests. A transport has ``search(query) -> list of
{"url", "title", "snippet"}`` (a :class:`SearchHits` also carries ``meta``, which the saved
result list records under ``via``: never an address) and ``fetch(url) -> (content bytes,
content type, final url)``. :class:`EndpointTransport` is the one that STRUCTURE.md section
12, point 7 chose (C-R's decision of 2 December, after its check of the endpoint): a search
is one call of the endpoint's own web-search tool (``{"type": "web_search"}``, the only tool
offered) through the fork's client, with the fork's one configured model unless another is
given; its hits are the search's sources (asked for with ``include``), or else the URL
citations of the answer, at most ``MAX_HITS``, each with the title of the answer's citation of
it when there is one. The answer's own text is the model's, not a page's: no word of it is
kept (a hit has no snippet), so the saved result list holds addresses and titles only, and a
value's ``ref`` names a fetched page (a line with ``url``), never a search's result list (a
line with ``query``). A page is fetched here with the standard
library (:func:`http_opener`: http and https only, no file, ftp or data handler, no redirect
away from http), never by the model, and at most ``MAX_PAGE_BYTES`` of it. A live search or
fetch needs the live switch ``S2S_OPTIM_LIVE_LLM=1`` and is refused under pytest; tests give
stand-ins. :class:`NoTransport` refuses every request (``WebUnavailable``).

Functions and names for the builder (published for B-S1):

- ``WebWrapper(run_folder, *, block_case, transport, block_general=GENERAL_PART, clock=None,
  max_searches=MAX_SEARCHES, max_fetches=MAX_FETCHES)``; ``block_case`` is the case part of
  ``--web-block-case``; raises ``BlockListMissing`` (a part not given, not a file, not
  readable as UTF-8, or with no entry) or ``BlockListMalformed`` (a part not well formed;
  ``.part`` and ``.line``), both a ``BlockListRefused``.
- ``WebWrapper.search(query, *, call_id=None) -> SearchResult`` (``hits``: a tuple of ``Hit``
  with ``url``, ``title``, ``snippet``; ``sha256`` and ``page_file`` of the saved result
  list; ``dropped``, the number of hits the block list removed); raises ``WebCapReached`` or
  ``WebUnavailable``.
- ``WebWrapper.fetch(url, *, call_id=None) -> Page`` (``url``, ``final_url``, ``sha256``,
  ``page_file``, ``content_type``, ``text``, ``content``); raises ``PageBlocked``,
  ``WebCapReached`` or ``WebUnavailable``.
- ``WebWrapper.page_path(sha256) -> Path``; ``read_log(run_folder) -> list[dict]``.
- ``read_block_part(path, kind) -> BlockPart``; ``BlockList(general, case)`` or
  ``BlockList.from_files(general, case)`` with ``reasons(url)``, ``reason(url)``,
  ``blocks(url)``, ``text_reasons(text)``, ``page_reasons(content)``; ``normalize_address(url)``
  and ``carried_addresses(url)``.
- ``EndpointTransport(*, client=None, model=None, opener=None, search_timeout_s=...,
  fetch_timeout_s=..., max_page_bytes=..., max_hits=...)``: ``client`` is the fork's client
  (``sketch2sim.llm.get_client()`` when None, taken on the live path only), ``model`` the
  model of the search calls (the configuration's one model when None).

It holds no case name, no address of a case and no value of a case.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import html
import ipaddress
import json
import os
import re
import sys
import threading
import unicodedata
import urllib.request
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol
from urllib.parse import unquote, unquote_plus, urlsplit

__all__ = [
    "BLOCK_FORMAT",
    "BLOCK_KINDS",
    "BlockEntry",
    "BlockList",
    "BlockListMalformed",
    "BlockListMissing",
    "BlockListRefused",
    "BlockPart",
    "EndpointTransport",
    "FETCH_FIELDS",
    "GENERAL_PART",
    "Hit",
    "LOG_FIELDS",
    "MAX_FETCHES",
    "MAX_SEARCHES",
    "NoTransport",
    "Page",
    "PageBlocked",
    "SEARCH_FIELDS",
    "SearchHits",
    "SearchResult",
    "Transport",
    "WebCapReached",
    "WebError",
    "WebUnavailable",
    "WebWrapper",
    "carried_addresses",
    "default_model",
    "http_opener",
    "live_refusal",
    "normalize_address",
    "read_block_part",
    "read_log",
]

WEB_DIR = "web"
LOG_FILE = "web_log.jsonl"
PAGES_DIR = "pages"
FETCH_FIELDS = ("seq", "time_utc", "call_id", "url", "final_url", "page_file", "sha256", "blocked", "block_reason", "error")
"""The fields of a fetch line of web_log.jsonl, in order (STRUCTURE.md section 9; amendment 22,
22.6, sentences 7 and 8)."""
SEARCH_FIELDS = ("seq", "time_utc", "call_id", "query", "page_file", "sha256", "blocked", "dropped", "error")
"""The fields of a search line of web_log.jsonl, in order."""
LOG_FIELDS = ("seq", "time_utc", "call_id", "query", "url", "final_url", "page_file", "sha256", "blocked",
              "block_reason", "dropped", "error")
"""Every field of a line of web_log.jsonl: a line has ``query`` for a search and ``url`` for a
fetch, never both, and the fields of its kind (``SEARCH_FIELDS``, ``FETCH_FIELDS``)."""
MAX_SEARCHES = 5
"""Searches per build run (one run folder); each is one model call."""
MAX_FETCHES = 10
"""Pages fetched per build run (one run folder)."""
MAX_HITS = 10
"""Hits kept from one search."""
SEARCH_TIMEOUT_S = 300.0
SEARCH_EFFORT = "low"
"""The reasoning effort of a search call (sent only to a reasoning model)."""
SEARCH_MAX_OUTPUT_TOKENS = 8000
FETCH_TIMEOUT_S = 30.0
MAX_PAGE_BYTES = 10_000_000
LIVE_ENV = "S2S_OPTIM_LIVE_LLM"
"""The live switch: a live search or fetch needs it at "1" (the chain gives it to the loop only
with --agents on --live-llm)."""
USER_AGENT = "Mozilla/5.0 (compatible; sketch2sim-web-wrapper/1)"
ACCEPT = "text/html,application/xhtml+xml,application/pdf,text/plain;q=0.9,*/*;q=0.5"
SOURCES_INCLUDE = "web_search_call.action.sources"
SEARCH_PROMPT = (
    "Search the web for the query below. Then list the pages that you found, one per line, "
    "each with its address and its title.\n\nQuery: {query}"
)
GENERAL_PART = Path(__file__).resolve().with_name("web_block_general.txt")
"""The general part of the web block list (amendment 22, 22.6, sentences 1 and 2): C-R's, in
the repository; it names no case, no source and no value."""
BLOCK_FORMAT = "s2s-web-block-1"
BLOCK_KINDS = ("general", "case")
BLOCK_RECORD = "block_list.json"
BLOCK_RECORD_FORMAT = "s2s-web-block-record-1"
NOT_CHECKABLE = "not_checkable"
FILE_ENDINGS = frozenset("html htm shtml php asp aspx jsp cgi pdf json xml txt csv png jpg jpeg gif svg css js zip".split())
"""Last labels that read as a file's ending, not a host's: a name in a path or a query that ends
so is no carried address (the list of P-S1's check (f))."""
_REFUSAL_STATUS = (400, 422)
_CAP_ERROR = "WebCapReached"
_SUFFIX = {"text/html": ".html", "application/json": ".json", "text/plain": ".txt", "application/pdf": ".pdf"}
_ERROR_CHARS = 500
_AUTH_STATUS = (401, 403)
_AUTH_CLASSES = ("AuthenticationError", "PermissionDeniedError")
_KEY_LIKE = re.compile(
    r"(?i)\b(?:sk|pk|rk|sess|key|api[_-]?key|bearer|token)[-_:= ]+"
    r"(?=[A-Za-z0-9*._\-]*[0-9*])[A-Za-z0-9*._\-]{6,}"
    r"|\bsk-[A-Za-z0-9*._\-]{4,}"
)
_HEADER = re.compile(rf"#\s*{BLOCK_FORMAT}\s+(general|case)")
_HOST = re.compile(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)+")
_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?")
_CARRIED = re.compile(
    r"(?<![a-z0-9.-])((?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z](?:[a-z-]*[a-z])?)(/[^\s?#&\"'<>]*)?", re.IGNORECASE
)
_ONE_SLASH = re.compile(r"(?i)https?:/(?!/)")
_TAGS = re.compile(r"<(script|style)\b.*?</\1\s*>|<[^>]+>", re.IGNORECASE | re.DOTALL)
_BACKSLASH = chr(92)
_BOM = chr(0xFEFF)
_MINUS = chr(0x2212)
_DOTS = (chr(0x3002), chr(0xFF0E), chr(0xFF61))  # ideographic, full-width and half-width ideographic full stops
_NOT_IN_A_HOST = frozenset(" /:#" + _BACKSLASH)
_SKIP = object()


def _error_text(error: BaseException) -> str:
    """The ``error`` field of a failed request: the class and the text, with every key-like
    text removed; only the class for an error of authentication or permission."""
    name = type(error).__name__
    if getattr(error, "status_code", None) in _AUTH_STATUS or name in _AUTH_CLASSES:
        return name
    text = _KEY_LIKE.sub("[removed]", str(error)).strip()
    return f"{name}: {text}"[:_ERROR_CHARS] if text else name


class WebError(RuntimeError):
    """A refusal or a failure of the web wrapper."""


class BlockListRefused(WebError):
    """The wrapper refuses to start for its block list. ``part`` is the part's kind ("general"
    or "case") and ``line`` the line number of a malformed entry (None when no line is
    named); the message names no entry."""

    def __init__(self, message: str, *, part: str | None = None, line: int | None = None):
        super().__init__(message)
        self.part, self.line = part, line


class BlockListMissing(BlockListRefused):
    """A part of the block list was not given, is not a file, cannot be read as UTF-8, or
    holds no entry."""


class BlockListMalformed(BlockListRefused):
    """A part of the block list is not well formed: its first line, or the entry on ``line``."""


class PageBlocked(WebError):
    """The page is on the block list: its address, the address a redirect led to, or a
    ``text:`` entry in its text."""


class WebUnavailable(WebError):
    """The transport could not make the request (no transport, or a failed request)."""


class WebCapReached(WebError):
    """The build run has made its searches or fetched its pages (``MAX_SEARCHES``,
    ``MAX_FETCHES``); the request was refused before the transport was asked."""


class Transport(Protocol):
    def search(self, query: str) -> Sequence[Mapping[str, str]]:
        """Hits of a web search: each with ``url``, ``title`` and ``snippet``."""

    def fetch(self, url: str) -> tuple[bytes, str, str]:
        """The page's content, its content type and its final address after redirects."""


class NoTransport:
    """The transport until one is chosen: every request is refused."""

    def search(self, query: str) -> Sequence[Mapping[str, str]]:
        raise WebUnavailable("no web transport is configured")

    def fetch(self, url: str) -> tuple[bytes, str, str]:
        raise WebUnavailable("no web transport is configured")


@dataclass(frozen=True)
class Hit:
    url: str
    title: str
    snippet: str


@dataclass(frozen=True)
class SearchResult:
    query: str
    hits: tuple[Hit, ...]
    sha256: str
    page_file: str
    dropped: int


@dataclass(frozen=True)
class Page:
    url: str
    final_url: str
    sha256: str
    page_file: str
    content_type: str
    content: bytes

    @property
    def text(self) -> str:
        return self.content.decode("utf-8", "replace")


# ---------------------------------------------------------------- the web block list (amendment 22, 22.6)


@dataclass(frozen=True)
class BlockEntry:
    line: int
    kind: str
    """host, label, prefix, text or none"""
    value: str
    """normalized: a host, a label, an address's key, squashed words, or empty"""


@dataclass(frozen=True)
class BlockPart:
    kind: str
    """general or case"""
    sha256: str
    """of the part's bytes as they stand"""
    entries: tuple[BlockEntry, ...]


def _decoded(text: str, *, plus: bool = False) -> str:
    """Percent-encoding undone until nothing changes; with ``plus``, "+" reads as a space (a
    query). It ends: each round that changes the text makes it shorter or leaves fewer "+"."""
    while True:
        done = unquote_plus(text) if plus else unquote(text)
        if done == text:
            return text
        text = done


def _squash(text: str) -> str:
    """Text for a ``text:`` entry: NFKC, the minus sign read as "-", lower case, every run of
    white space one space."""
    text = unicodedata.normalize("NFKC", str(text)).replace(_MINUS, "-")
    return " ".join(text.split()).lower()


def _clean_host(raw: str) -> str | None:
    """A host in ASCII and lower case, without a final dot or a leading ``www.``; None when it
    is no host name and no IP address (percent-encoding undone, NFKC, the full-width and
    ideographic dots read as dots, an IDN encoded)."""
    host = unicodedata.normalize("NFKC", _decoded(raw))
    for dot in _DOTS:
        host = host.replace(dot, ".")
    host = host.strip().rstrip(".").lower()
    try:
        host = host.encode("idna").decode("ascii").lower()
    except UnicodeError:
        return None
    if host.startswith("www."):
        host = host[4:]
    try:
        ipaddress.ip_address(host.strip("[]"))
        return host
    except ValueError:
        pass
    return host if _HOST.fullmatch(host) else None


def _clean_path(path: str) -> str:
    """A path decoded and in lower case, repeated slashes, "." and ".." resolved; "/" at least;
    a final slash kept."""
    segments: list[str] = []
    for segment in _decoded(path).lower().split("/"):
        if segment in ("", "."):
            continue
        if segment == "..":
            if segments:
                segments.pop()
            continue
        segments.append(segment)
    tail = "/" if path.endswith("/") and segments else ""
    return "/" + "/".join(segments) + tail


def normalize_address(url: str) -> tuple[str, str] | None:
    """``(host, key)`` of an address, or None when it cannot be checked (sentence 5). The key
    is the host (with a port other than 80 and 443), the resolved path and the decoded query,
    in lower case; http and https alike; a user and a fragment dropped. One slash after the
    scheme, as a path joined to another gives it, reads as two."""
    text = str(url).strip()
    if _ONE_SLASH.match(text):
        text = text.replace(":/", "://", 1)
    if _BACKSLASH in text or any(c.isspace() for c in text):
        return None
    try:
        parts = urlsplit(text)
        port = parts.port
    except ValueError:
        return None
    if parts.scheme.lower() not in ("http", "https"):
        return None
    host = _clean_host(parts.hostname or "")
    if host is None:
        return None
    netloc = host if port in (None, 80, 443) else f"{host}:{port}"
    query = _decoded(parts.query, plus=True).lower()
    return host, netloc + _clean_path(parts.path) + (f"?{query}" if query else "")


def carried_addresses(url: str) -> list[str]:
    """The addresses that an address carries in its path or query: anything in the decoded
    path and query that reads as a host name (its last label letters, and no file ending),
    with or without a scheme, after a slash, an "=" or a word and a colon (such as
    "cache:"), with the path that follows it; each as ``http://<host><path>``."""
    try:
        parts = urlsplit(str(url).strip())
    except ValueError:
        return []
    inner = f"{_decoded(parts.path)} {_decoded(parts.query, plus=True)}"
    found = []
    for match in _CARRIED.finditer(inner):
        host, rest = match.group(1), match.group(2) or ""
        if host.rsplit(".", 1)[-1].lower() in FILE_ENDINGS:
            continue
        found.append(f"http://{host}{rest}")
    return found


def _read_entry(line: str, kind: str) -> Any:
    """One stripped line of a part: ``_SKIP`` (blank or a comment), ``(entry kind, value)``,
    or None when it is not a well-formed entry of a part of this kind."""
    if not line or line.startswith("#"):
        return _SKIP
    if "*" in line:
        return None
    low = line.lower()
    if low.startswith("label:"):
        name = low[len("label:"):].strip()
        return ("label", name) if _LABEL.fullmatch(name) else None
    if low.startswith("text:"):
        words = _squash(line[len("text:"):])
        return ("text", words) if kind == "case" and words else None
    if low == "none":
        return ("none", "") if kind == "case" else None
    if low.startswith(("http://", "https://")):
        normal = normalize_address(line)
        return ("prefix", normal[1]) if normal is not None else None
    if any(c in _NOT_IN_A_HOST for c in line):
        return None
    host = _clean_host(line)
    return ("host", host) if host is not None else None


def read_block_part(path: Path | str | None, kind: str) -> BlockPart:
    """One part of the web block list, format ``s2s-web-block-1``, given as the ``kind`` part
    ("general" or "case"): its first line must name that kind. A part that is not given, not a
    file, not UTF-8 or without an entry raises ``BlockListMissing``; a line that is not a
    well-formed entry raises ``BlockListMalformed`` naming its number, never its text."""
    if kind not in BLOCK_KINDS:
        raise ValueError(f"a part of the block list is general or case, not {kind!r}")
    name = f"the {kind} part of the block list"
    if path is None:
        raise BlockListMissing(f"the web wrapper needs {name}: none was given", part=kind)
    path = Path(path)
    if not path.is_file():
        raise BlockListMissing(f"{name} is not a file", part=kind)
    try:
        data = path.read_bytes()
        text = data.decode("utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise BlockListMissing(f"{name} cannot be read ({type(error).__name__})", part=kind) from None
    lines = text.split("\n")
    head = _HEADER.fullmatch(lines[0].strip().lstrip(_BOM))
    if head is None or head.group(1) != kind:
        raise BlockListMalformed(f"{name}, line 1: not the first line '# {BLOCK_FORMAT} {kind}'", part=kind, line=1)
    entries: list[BlockEntry] = []
    for number, raw in enumerate(lines[1:], start=2):
        entry = _read_entry(raw.strip(), kind)
        if entry is _SKIP:
            continue
        if entry is None:
            raise BlockListMalformed(f"{name}, line {number}: not a well-formed entry", part=kind, line=number)
        entries.append(BlockEntry(number, *entry))
    if not entries:
        raise BlockListMissing(f"{name} holds no entry", part=kind)
    alone = [entry for entry in entries if entry.kind == "none"]
    if alone and len(entries) > 1:
        raise BlockListMalformed(f"{name}, line {alone[0].line}: this entry may only stand alone", part=kind, line=alone[0].line)
    return BlockPart(kind, hashlib.sha256(data).hexdigest(), tuple(entries))


def _pick(reasons: Iterable[str]) -> str | None:
    """The one ``block_reason`` that a line names: ``not_checkable`` alone; else the case
    part's lowest line, else the general part's."""
    reasons = list(reasons)
    if not reasons:
        return None
    if NOT_CHECKABLE in reasons:
        return NOT_CHECKABLE
    return min(reasons, key=lambda reason: (reason.split(":", 1)[0] != "case", int(reason.split(":", 1)[1])))


class BlockList:
    """The two parts of the web block list and its matching (module docstring)."""

    def __init__(self, general: BlockPart, case: BlockPart):
        if (general.kind, case.kind) != BLOCK_KINDS:
            raise ValueError("a block list is a general part and a case part")
        self.general, self.case = general, case
        self.parts = (general, case)

    @classmethod
    def from_files(cls, general: Path | str | None, case: Path | str | None) -> BlockList:
        return cls(read_block_part(general, "general"), read_block_part(case, "case"))

    def record(self) -> dict[str, Any]:
        """``web/block_list.json``: each part's kind, SHA-256 and entry count (sentence 8)."""
        return {
            "format": BLOCK_RECORD_FORMAT,
            "parts": [{"kind": part.kind, "sha256": part.sha256, "entries": len(part.entries)} for part in self.parts],
        }

    def _direct(self, url: str) -> set[str] | None:
        """The entries that the address itself matches, or None when it cannot be checked."""
        normal = normalize_address(url)
        if normal is None:
            return None
        host, key = normal
        labels = host.split(".")
        text = _squash(_decoded(url, plus=True))
        found = set()
        for part in self.parts:
            for entry in part.entries:
                if (
                    (entry.kind == "host" and (host == entry.value or host.endswith("." + entry.value)))
                    or (entry.kind == "label" and entry.value in labels)
                    or (entry.kind == "prefix" and key.startswith(entry.value))
                    or (entry.kind == "text" and entry.value in text)
                ):
                    found.add(f"{part.kind}:{entry.line}")
        return found

    def reasons(self, url: str) -> list[str]:
        """Why an address is on the list (``general:N``, ``case:N``, or ``not_checkable``
        alone), sorted; empty when it is not. Each carried address is checked too, and the
        addresses it carries (each is shorter than the one that carries it)."""
        url = str(url)
        found = self._direct(url)
        if found is None:
            return [NOT_CHECKABLE]
        seen: set[str] = set()
        queue = carried_addresses(url)
        while queue:
            inner = queue.pop()
            if inner in seen:
                continue
            seen.add(inner)
            direct = self._direct(inner)
            if direct is None:
                continue
            found |= direct
            queue.extend(carried_addresses(inner))
        return sorted(found)

    def reason(self, url: str) -> str | None:
        """The ``block_reason`` of an address, or None when it is not on the list."""
        return _pick(self.reasons(url))

    def blocks(self, url: str) -> bool:
        return bool(self.reasons(url))

    def text_reasons(self, text: str) -> list[str]:
        """The ``text:`` entries that a text holds."""
        low = _squash(text)
        return sorted({f"{part.kind}:{e.line}" for part in self.parts for e in part.entries if e.kind == "text" and e.value in low})

    def page_reasons(self, content: bytes) -> list[str]:
        """The ``text:`` entries that a page holds, in its text without tags or in its raw text
        (an attribute such as a meta tag's content counts), HTML entities undone."""
        raw = bytes(content).decode("utf-8", "replace")
        return sorted(set(self.text_reasons(html.unescape(_TAGS.sub(" ", raw))) + self.text_reasons(html.unescape(raw))))

    def hit_reason(self, url: str, title: str = "", snippet: str = "") -> str | None:
        """The ``block_reason`` of a search hit: its address, else a ``text:`` entry in its
        title or snippet; None when the hit is kept."""
        return self.reason(url) or _pick(self.text_reasons(title) + self.text_reasons(snippet))


# ---------------------------------------------------------------- the log and the wrapper


def read_log(run_folder: Path | str) -> list[dict[str, Any]]:
    """The lines of ``<run folder>/web/web_log.jsonl`` (empty when there is none)."""
    path = Path(run_folder) / WEB_DIR / LOG_FILE
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _was_request(line: Mapping[str, Any], kind: str, block_list: BlockList) -> bool:
    """Whether a line of the log is a request that reached the transport (``kind`` "query"
    or "url"): not a refusal by a cap, and for a fetch not a refusal by the block list before
    the request (it has no ``final_url``; a line written before amendment 22 is read by its
    address)."""
    if kind not in line or str(line.get("error") or "").startswith(_CAP_ERROR):
        return False
    if kind == "query" or not line.get("blocked"):
        return True
    if "final_url" in line:
        return line.get("final_url") is not None
    return not block_list.blocks(str(line.get("url") or ""))


class WebWrapper:
    """The one path to the web of a run folder (module docstring)."""

    def __init__(
        self,
        run_folder: Path | str,
        *,
        block_case: Path | str | None,
        transport: Transport | None,
        block_general: Path | str | None = GENERAL_PART,
        clock: Callable[[], dt.datetime] | None = None,
        max_searches: int = MAX_SEARCHES,
        max_fetches: int = MAX_FETCHES,
    ):
        self.block_list = BlockList.from_files(block_general, block_case)
        self.transport = transport if transport is not None else NoTransport()
        self.web = Path(run_folder) / WEB_DIR
        self.pages = self.web / PAGES_DIR
        record = self.block_list.record()
        record_path = self.web / BLOCK_RECORD
        if record_path.is_file():
            try:
                recorded = json.loads(record_path.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                recorded = None
            if recorded != record:
                raise BlockListRefused(
                    "the run folder's web/block_list.json records other parts of the block list: "
                    "one run folder is checked against one block list"
                )
        self.pages.mkdir(parents=True, exist_ok=True)
        if not record_path.is_file():
            temporary = record_path.with_name(record_path.name + ".tmp")
            temporary.write_text(json.dumps(record, indent=1) + "\n", encoding="utf-8")
            os.replace(temporary, record_path)
        self.log_path = self.web / LOG_FILE
        self.clock = clock or (lambda: dt.datetime.now(dt.timezone.utc))
        self._lock = threading.Lock()
        existing = read_log(Path(run_folder))
        self._seq = max((int(line.get("seq", 0)) for line in existing), default=0)
        self.max_searches, self.max_fetches = int(max_searches), int(max_fetches)
        self._searches = sum(1 for line in existing if _was_request(line, "query", self.block_list))
        self._fetches = sum(1 for line in existing if _was_request(line, "url", self.block_list))

    def _take(self, kind: str) -> bool:
        """Count one request of a kind ("search" or "fetch"); False when its cap is reached."""
        with self._lock:
            if kind == "search":
                if self._searches >= self.max_searches:
                    return False
                self._searches += 1
            else:
                if self._fetches >= self.max_fetches:
                    return False
                self._fetches += 1
            return True

    # -- the record ---------------------------------------------------------------

    def _line(self, *, call_id: str | None, query: str | None = None, url: str | None = None,
              final_url: str | None = None, page_file: str | None = None, sha256: str | None = None,
              blocked: bool = False, block_reason: str | None = None, dropped: list[dict[str, str]] | None = None,
              error: str | None = None) -> dict[str, Any]:
        with self._lock:
            self._seq += 1
            line: dict[str, Any] = {
                "seq": self._seq,
                "time_utc": self.clock().strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
                "call_id": call_id,
                **({"query": query} if query is not None else {"url": url, "final_url": final_url}),
                "page_file": page_file,
                "sha256": sha256,
                "blocked": blocked,
                **({"dropped": dropped} if query is not None else {"block_reason": block_reason}),
                "error": error,
            }
            with open(self.log_path, "a", encoding="utf-8", newline="\n") as handle:
                handle.write(json.dumps(line, ensure_ascii=False) + "\n")
        return line

    def _save(self, content: bytes, content_type: str) -> tuple[str, str]:
        digest = hashlib.sha256(content).hexdigest()
        suffix = _SUFFIX.get(content_type.split(";", 1)[0].strip().lower(), ".bin")
        path = self.pages / f"{digest}{suffix}"
        if not path.exists():
            path.write_bytes(content)
        return digest, path.relative_to(self.web).as_posix()

    def page_path(self, sha256: str) -> Path:
        """The saved page with this SHA-256."""
        found = sorted(self.pages.glob(f"{sha256}.*"))
        if not found:
            raise WebError(f"no saved page {sha256}")
        return found[0]

    # -- the two requests ---------------------------------------------------------

    def search(self, query: str, *, call_id: str | None = None) -> SearchResult:
        """One web search; the hits on the block list are dropped, the rest saved and returned."""
        if not self._take("search"):
            refusal = WebCapReached(f"at most {self.max_searches} searches per build run")
            self._line(call_id=call_id, query=query, error=_error_text(refusal))
            raise refusal
        try:
            answer = self.transport.search(query)
            raw = list(answer)
        except Exception as error:  # noqa: BLE001 - every failure is logged, then raised
            self._line(call_id=call_id, query=query, error=_error_text(error))
            raise WebUnavailable(f"the search failed: {type(error).__name__}") from error
        meta = getattr(answer, "meta", None)
        kept: list[Hit] = []
        dropped: list[dict[str, str]] = []
        for item in raw:
            url, title, snippet = (str(item.get(key) or "") for key in ("url", "title", "snippet"))
            reason = self.block_list.hit_reason(url, title, snippet)
            if reason is not None:
                dropped.append({"url": url, "block_reason": reason})
                continue
            kept.append(Hit(url=url, title=title, snippet=snippet))
        listing: dict[str, Any] = {"query": query, "hits": [h.__dict__ for h in kept]}
        if isinstance(meta, Mapping) and meta:
            listing["via"] = dict(meta)
        content = json.dumps(listing, ensure_ascii=False, indent=1).encode("utf-8")
        digest, page_file = self._save(content, "application/json")
        self._line(call_id=call_id, query=query, page_file=page_file, sha256=digest, blocked=bool(dropped), dropped=dropped)
        return SearchResult(query=query, hits=tuple(kept), sha256=digest, page_file=page_file, dropped=len(dropped))

    def fetch(self, url: str, *, call_id: str | None = None) -> Page:
        """One page: refused before any request when its address is on the block list;
        saved and returned otherwise, unless a redirect led to an address on the list or the
        page's text holds a ``text:`` entry (then it is dropped unsaved)."""
        reason = self.block_list.reason(url)
        if reason is not None:
            self._line(call_id=call_id, url=url, blocked=True, block_reason=reason)
            raise PageBlocked("the page is on the block list")
        if not self._take("fetch"):
            refusal = WebCapReached(f"at most {self.max_fetches} pages per build run")
            self._line(call_id=call_id, url=url, error=_error_text(refusal))
            raise refusal
        try:
            content, content_type, final_url = self.transport.fetch(url)
        except Exception as error:  # noqa: BLE001 - every failure is logged, then raised
            self._line(call_id=call_id, url=url, error=_error_text(error))
            raise WebUnavailable(f"the fetch failed: {type(error).__name__}") from error
        final, content = str(final_url or url), bytes(content)
        reason, why = self.block_list.reason(final), "a redirect led to a page on the block list"
        if reason is None:
            reason, why = _pick(self.block_list.page_reasons(content)), "the page's text holds a text entry of the block list"
        if reason is not None:
            self._line(call_id=call_id, url=url, final_url=final, blocked=True, block_reason=reason)
            raise PageBlocked(why)
        digest, page_file = self._save(content, content_type or "")
        self._line(call_id=call_id, url=url, final_url=final, page_file=page_file, sha256=digest)
        return Page(
            url=url,
            final_url=final,
            sha256=digest,
            page_file=page_file,
            content_type=content_type or "",
            content=content,
        )


# ---------------------------------------------------------------- the endpoint transport (point 7)


class SearchHits(list):
    """The hits of one search (a list of {"url", "title", "snippet"}) with ``meta``: how the
    search was made (the transport, the model, the response id, the route of the hits, the
    number of web-search calls, the usage). ``meta`` holds no address."""

    def __init__(self, hits: Sequence[Mapping[str, str]] = (), meta: Mapping[str, Any] | None = None):
        super().__init__(hits)
        self.meta: dict[str, Any] = dict(meta or {})


def live_refusal(
    what: str, *, environ: Mapping[str, str] | None = None, under_pytest: bool | None = None
) -> str | None:
    """Why a live request (``what``: "search" or "fetch") is refused, or None: never under
    pytest, and only with the live switch ``S2S_OPTIM_LIVE_LLM=1``."""
    env = os.environ if environ is None else environ
    if under_pytest is None:
        under_pytest = "pytest" in sys.modules or "PYTEST_CURRENT_TEST" in env
    if under_pytest:
        return f"no live {what} under pytest: tests give stand-ins"
    if str(env.get(LIVE_ENV, "")).strip() != "1":
        return f"a live {what} needs {LIVE_ENV}=1"
    return None


def default_model(table: Mapping[str, str]) -> str:
    """The one model id that the fork's configuration names for its language-model roles
    (``sketch2sim.config.model_table()``, the embeddings left out)."""
    ids = sorted({str(model) for role, model in table.items() if role != "embeddings" and model})
    if len(ids) != 1:
        raise WebUnavailable(
            f"the configuration names {len(ids)} model ids for its roles, not one: {ids}; give the search its model"
        )
    return ids[0]


def _is_reasoning_model(model: str) -> bool:
    """The fork's own test (``sketch2sim.llm.is_reasoning_model``), repeated so that the module
    needs no import of the fork's client module."""
    name = (model or "").lower().rsplit("/", 1)[-1]
    for prefix in ("azure-", "openai-", "oai-"):
        if name.startswith(prefix):
            name = name[len(prefix):]
    if "chat" in name:
        return False
    return name.startswith(("gpt-5", "gpt-6", "o1", "o3", "o4"))


def search_request(model: str, query: str, *, sources: bool = True) -> dict[str, Any]:
    """The one request of a search: the endpoint's web-search tool and no other, no stored
    response; the sources asked for unless ``sources`` is False."""
    request: dict[str, Any] = {
        "model": model,
        "input": SEARCH_PROMPT.format(query=query),
        "tools": [{"type": "web_search"}],
        "tool_choice": "auto",
        "max_output_tokens": SEARCH_MAX_OUTPUT_TOKENS,
        "store": False,
    }
    if sources:
        request["include"] = [SOURCES_INCLUDE]
    if _is_reasoning_model(model):
        request["reasoning"] = {"effort": SEARCH_EFFORT}
    return request


def _get(obj: Any, name: str, default: Any = None) -> Any:
    if isinstance(obj, Mapping):
        return obj.get(name, default)
    return getattr(obj, name, default)


def read_search(raw: Any, *, max_hits: int = MAX_HITS) -> SearchHits:
    """The hits of one answered search call: the sources of its web-search calls, each once and
    in their order, else the addresses of the answer's URL citations; at most ``max_hits``.
    A hit's title is that of the answer's first citation of its address ("" without one); a
    hit has no snippet (the answer's text is the model's)."""
    calls = 0
    sources: list[str] = []
    titles: dict[str, str] = {}
    for item in _get(raw, "output", None) or []:
        kind = _get(item, "type")
        if kind == "web_search_call":
            calls += 1
            for source in _get(_get(item, "action"), "sources", None) or []:
                if _get(source, "url"):
                    sources.append(str(_get(source, "url")))
        elif kind == "message":
            for part in _get(item, "content", None) or []:
                if _get(part, "type") != "output_text":
                    continue
                for note in _get(part, "annotations", None) or []:
                    if _get(note, "type") == "url_citation" and _get(note, "url"):
                        titles.setdefault(str(_get(note, "url")), str(_get(note, "title") or ""))
    route = "sources" if sources else ("citations" if titles else "none")
    hits: list[dict[str, str]] = []
    for url in dict.fromkeys(sources if sources else titles):
        if len(hits) >= max_hits:
            break
        hits.append({"url": url, "title": titles.get(url, ""), "snippet": ""})
    usage = _get(raw, "usage")
    meta = {
        "transport": "endpoint web_search",
        "model": _get(raw, "model"),
        "response_id": _get(raw, "id"),
        "status": _get(raw, "status"),
        "route": route,
        "web_search_calls": calls,
        "usage": {"input_tokens": _get(usage, "input_tokens"), "output_tokens": _get(usage, "output_tokens")},
    }
    return SearchHits(hits, meta)


def _refuses_sources(error: BaseException) -> bool:
    """Whether the endpoint refused the request for its ``include`` (the sources)."""
    if getattr(error, "status_code", None) not in _REFUSAL_STATUS:
        return False
    return getattr(error, "param", None) == "include" or "include" in str(error).lower()


class _HttpOnlyRedirect(urllib.request.HTTPRedirectHandler):
    """Follows a redirect only to an http or https address."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        scheme = urlsplit(newurl).scheme.lower()
        if scheme not in ("http", "https"):
            raise WebUnavailable(f"a redirect to a {scheme or 'schemeless'} address is refused")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def http_opener() -> urllib.request.OpenerDirector:
    """The opener of a live fetch: http and https only (no file, ftp or data handler), and no
    redirect away from them."""
    opener = urllib.request.OpenerDirector()
    for handler in (
        urllib.request.ProxyHandler(),
        urllib.request.UnknownHandler(),
        urllib.request.HTTPHandler(),
        urllib.request.HTTPSHandler(),
        urllib.request.HTTPDefaultErrorHandler(),
        _HttpOnlyRedirect(),
        urllib.request.HTTPErrorProcessor(),
    ):
        opener.add_handler(handler)
    return opener


class EndpointTransport:
    """The transport of STRUCTURE.md section 12, point 7 (module docstring): a search is one
    call of the endpoint's web-search tool through the fork's client; a page is fetched with
    the standard library."""

    def __init__(
        self,
        *,
        client: Any = None,
        model: str | None = None,
        opener: Any = None,
        search_timeout_s: float = SEARCH_TIMEOUT_S,
        fetch_timeout_s: float = FETCH_TIMEOUT_S,
        max_page_bytes: int = MAX_PAGE_BYTES,
        max_hits: int = MAX_HITS,
    ):
        self.client, self.model, self.opener = client, model, opener
        self.search_timeout_s, self.fetch_timeout_s = float(search_timeout_s), float(fetch_timeout_s)
        self.max_page_bytes, self.max_hits = int(max_page_bytes), int(max_hits)

    def _endpoint(self) -> tuple[Any, str]:
        """The client and the model of a search; the fork's own on the live path (no client
        given), which needs the live switch and is never taken under pytest."""
        client, model = self.client, self.model
        if client is None:
            refusal = live_refusal("search")
            if refusal:
                raise WebUnavailable(refusal)
            # the live path only: this import reads the key
            from sketch2sim import config, llm

            mode = str(config.OPENAI_API_MODE or "responses").lower()
            if mode != "responses":
                raise WebUnavailable(f"the endpoint's web search needs the Responses API, not {mode!r}")
            client = llm.get_client()
            model = model or default_model(config.model_table())
        if not model:
            raise WebUnavailable("no model for the search: give the transport its model with its client")
        return client, model

    def search(self, query: str) -> SearchHits:
        client, model = self._endpoint()
        endpoint = client.with_options(max_retries=0, timeout=self.search_timeout_s)
        include_refused = False
        try:
            raw = endpoint.responses.create(**search_request(model, query))
        except Exception as error:
            if not _refuses_sources(error):
                raise
            include_refused = True
            raw = endpoint.responses.create(**search_request(model, query, sources=False))
        hits = read_search(raw, max_hits=self.max_hits)
        hits.meta["model"] = hits.meta.get("model") or model
        hits.meta["requested_model"] = model
        hits.meta["include_refused"] = include_refused
        return hits

    def fetch(self, url: str) -> tuple[bytes, str, str]:
        scheme = urlsplit(url).scheme.lower()
        if scheme not in ("http", "https"):
            raise WebUnavailable(f"only http and https pages are fetched, not {scheme or 'an address without a scheme'}")
        opener = self.opener
        if opener is None:
            refusal = live_refusal("fetch")
            if refusal:
                raise WebUnavailable(refusal)
            opener = http_opener()
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": ACCEPT})
        with opener.open(request, timeout=self.fetch_timeout_s) as response:
            content = response.read(self.max_page_bytes + 1)
            content_type = str(response.headers.get("Content-Type", "") or "")
            final_url = str(response.geturl() or url)
        if len(content) > self.max_page_bytes:
            raise WebUnavailable(f"the page is larger than {self.max_page_bytes} bytes")
        return bytes(content), content_type, final_url
