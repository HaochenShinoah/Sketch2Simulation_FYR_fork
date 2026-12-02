"""The one path to the web for the open-book builder (STRUCTURE.md, section 9).

Stream C-R (BRIEF_C-R_chain.md, task 5, point 1). B-S1's builder calls it in an open-book
run (``--web``); nothing else of the system reaches the web. It does four things, and only
these:

1. It logs. Every search and every fetch writes one line of ``<run folder>/web/web_log.jsonl``
   with the fields of STRUCTURE.md section 9: ``seq`` (1, 2, 3 and so on, going on from the
   lines already in the file), ``time_utc``, ``call_id`` (the harness call that asked, or
   null), ``query`` (a search) or ``url`` (a fetch), ``page_file`` (the saved page, relative
   to ``<run folder>/web/``, or null), ``sha256`` (of the saved page, or null), ``blocked``
   and ``error`` (amendment 12: the text of a failed request, or null). A failed request has
   its line too, with ``page_file`` and ``sha256`` null and ``error`` the failure's class and
   text, with every key-like text removed (only the class for an error of authentication or
   permission). A refusal by the block list is no failed request: ``blocked`` true, ``error``
   null.
2. It saves. Every fetched page is saved in ``web/pages/`` under its SHA-256, byte for byte,
   and so is the result list of every search (as JSON). A value that the builder takes from
   the web has origin ``web`` and names that SHA-256 as its ``ref``; P-S1's audit checks that
   the page holds the value. The saved pages stay in the run folder and are never committed.
3. It blocks. It refuses to start without a block list (a missing file, or a file with no
   entry). A fetch of a page on the list is refused before any request is made (``blocked``
   true, nothing saved, ``PageBlocked`` raised); so is a fetch whose final address after a
   redirect is on the list (the content is dropped unsaved). A search drops every hit on the
   list before the result list is saved or returned; its line then reads ``blocked`` true.
4. It caps. At most ``MAX_SEARCHES`` (5) searches and ``MAX_FETCHES`` (10) fetched pages per
   build run, counted from the run folder's log: each search is one model call. A request
   over a cap is refused before the transport is asked (``WebCapReached``); it has its line,
   with ``error`` naming the cap. A refusal by the block list is no request and is not
   counted.

The block list is a text file of the custodian's (its name and place are given by the
advising session). One entry per line; ``#`` starts a comment. An entry is a host name
(``example.org`` blocks that host and every host under it) or an address prefix
(``https://example.org/some/path`` blocks every address that starts with it). Matching
ignores the case of the scheme and the host, and a leading ``www.``.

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

- ``WebWrapper(run_folder, *, block_list, transport, clock=None, max_searches=MAX_SEARCHES,
  max_fetches=MAX_FETCHES)``; raises ``BlockListMissing`` when the block list is missing or
  empty.
- ``WebWrapper.search(query, *, call_id=None) -> SearchResult`` (``hits``: a tuple of ``Hit``
  with ``url``, ``title``, ``snippet``; ``sha256`` and ``page_file`` of the saved result
  list; ``dropped``, the number of hits the block list removed); raises ``WebCapReached`` or
  ``WebUnavailable``.
- ``WebWrapper.fetch(url, *, call_id=None) -> Page`` (``url``, ``final_url``, ``sha256``,
  ``page_file``, ``content_type``, ``text``, ``content``); raises ``PageBlocked``,
  ``WebCapReached`` or ``WebUnavailable``.
- ``WebWrapper.page_path(sha256) -> Path``; ``read_log(run_folder) -> list[dict]``.
- ``EndpointTransport(*, client=None, model=None, opener=None, search_timeout_s=...,
  fetch_timeout_s=..., max_page_bytes=..., max_hits=...)``: ``client`` is the fork's client
  (``sketch2sim.llm.get_client()`` when None, taken on the live path only), ``model`` the
  model of the search calls (the configuration's one model when None).

It holds no case name, no address of a case and no value of a case.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import sys
import threading
import urllib.request
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol
from urllib.parse import urlsplit

__all__ = [
    "BlockList",
    "BlockListMissing",
    "EndpointTransport",
    "Hit",
    "LOG_FIELDS",
    "MAX_FETCHES",
    "MAX_SEARCHES",
    "NoTransport",
    "Page",
    "PageBlocked",
    "SearchHits",
    "SearchResult",
    "Transport",
    "WebCapReached",
    "WebError",
    "WebUnavailable",
    "WebWrapper",
    "default_model",
    "http_opener",
    "live_refusal",
    "read_log",
]

WEB_DIR = "web"
LOG_FILE = "web_log.jsonl"
PAGES_DIR = "pages"
LOG_FIELDS = ("seq", "time_utc", "call_id", "query", "url", "page_file", "sha256", "blocked", "error")
"""The fields of a line of web_log.jsonl (STRUCTURE.md section 9); a line has ``query`` for a
search and ``url`` for a fetch, never both."""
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


class BlockListMissing(WebError):
    """No block list was given, its file is missing, or it holds no entry."""


class PageBlocked(WebError):
    """The page (or the address a redirect led to) is on the block list."""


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


def _norm_host(host: str) -> str:
    host = (host or "").strip().lower().rstrip(".")
    return host[4:] if host.startswith("www.") else host


def _norm_url(url: str) -> str:
    parts = urlsplit(url.strip())
    host = _norm_host(parts.hostname or "")
    port = f":{parts.port}" if parts.port else ""
    path = parts.path or "/"
    query = f"?{parts.query}" if parts.query else ""
    return f"{parts.scheme.lower()}://{host}{port}{path}{query}"


class BlockList:
    """The custodian's block list: host names and address prefixes."""

    def __init__(self, path: Path | str | None):
        if path is None:
            raise BlockListMissing("the web wrapper needs a block list: none was given")
        path = Path(path)
        if not path.is_file():
            raise BlockListMissing(f"the block list {path} does not exist")
        self.path = path
        self.sha256 = hashlib.sha256(path.read_bytes()).hexdigest()
        self.hosts: set[str] = set()
        self.prefixes: list[str] = []
        for raw in path.read_text(encoding="utf-8").splitlines():
            entry = raw.split("#", 1)[0].strip()
            if not entry:
                continue
            if "://" in entry:
                self.prefixes.append(_norm_url(entry))
            else:
                self.hosts.add(_norm_host(entry.split("/", 1)[0]))
        if not self.hosts and not self.prefixes:
            raise BlockListMissing(f"the block list {path} holds no entry")

    def blocks(self, url: str) -> bool:
        """True for an address on the list, and for anything that is not an http or https
        address with a host (it cannot be checked, so it is refused)."""
        try:
            parts = urlsplit(url.strip())
            host = _norm_host(parts.hostname or "")
            norm = _norm_url(url)
        except ValueError:
            return True
        if parts.scheme.lower() not in ("http", "https") or not host:
            return True
        if any(host == h or host.endswith("." + h) for h in self.hosts):
            return True
        return any(norm.startswith(prefix) for prefix in self.prefixes)


def read_log(run_folder: Path | str) -> list[dict[str, Any]]:
    """The lines of ``<run folder>/web/web_log.jsonl`` (empty when there is none)."""
    path = Path(run_folder) / WEB_DIR / LOG_FILE
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _was_request(line: Mapping[str, Any], kind: str, block_list: BlockList) -> bool:
    """Whether a line of the log is a request that reached the transport (``kind`` "query"
    or "url"): not a refusal by a cap, and for a fetch not a refusal by the block list before
    the request (its own address is on the list; a redirect to a listed page was a request)."""
    if kind not in line or str(line.get("error") or "").startswith(_CAP_ERROR):
        return False
    return kind == "query" or not (line.get("blocked") and block_list.blocks(str(line.get("url") or "")))


class WebWrapper:
    """The one path to the web of a run folder (module docstring)."""

    def __init__(
        self,
        run_folder: Path | str,
        *,
        block_list: Path | str | None,
        transport: Transport | None,
        clock: Callable[[], dt.datetime] | None = None,
        max_searches: int = MAX_SEARCHES,
        max_fetches: int = MAX_FETCHES,
    ):
        self.block_list = BlockList(block_list)
        self.transport = transport if transport is not None else NoTransport()
        self.web = Path(run_folder) / WEB_DIR
        self.pages = self.web / PAGES_DIR
        self.pages.mkdir(parents=True, exist_ok=True)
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
              page_file: str | None = None, sha256: str | None = None, blocked: bool = False,
              error: str | None = None) -> dict[str, Any]:
        with self._lock:
            self._seq += 1
            line = {
                "seq": self._seq,
                "time_utc": self.clock().strftime("%Y-%m-%dT%H:%M:%S.%fZ"),
                "call_id": call_id,
                **({"query": query} if query is not None else {"url": url}),
                "page_file": page_file,
                "sha256": sha256,
                "blocked": blocked,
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
        dropped = 0
        for item in raw:
            url = str(item.get("url", ""))
            if not url or self.block_list.blocks(url):
                dropped += 1
                continue
            kept.append(Hit(url=url, title=str(item.get("title", "")), snippet=str(item.get("snippet", ""))))
        listing: dict[str, Any] = {"query": query, "hits": [h.__dict__ for h in kept]}
        if isinstance(meta, Mapping) and meta:
            listing["via"] = dict(meta)
        content = json.dumps(listing, ensure_ascii=False, indent=1).encode("utf-8")
        digest, page_file = self._save(content, "application/json")
        self._line(call_id=call_id, query=query, page_file=page_file, sha256=digest, blocked=dropped > 0)
        return SearchResult(query=query, hits=tuple(kept), sha256=digest, page_file=page_file, dropped=dropped)

    def fetch(self, url: str, *, call_id: str | None = None) -> Page:
        """One page: refused before any request when it is on the block list; saved and
        returned otherwise, unless a redirect led to a page on the list."""
        if self.block_list.blocks(url):
            self._line(call_id=call_id, url=url, blocked=True)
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
        if self.block_list.blocks(final_url or url):
            self._line(call_id=call_id, url=url, blocked=True)
            raise PageBlocked("a redirect led to a page on the block list")
        digest, page_file = self._save(bytes(content), content_type or "")
        self._line(call_id=call_id, url=url, page_file=page_file, sha256=digest)
        return Page(
            url=url,
            final_url=final_url or url,
            sha256=digest,
            page_file=page_file,
            content_type=content_type or "",
            content=bytes(content),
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
