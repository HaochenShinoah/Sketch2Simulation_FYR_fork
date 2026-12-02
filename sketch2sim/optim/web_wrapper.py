"""The one path to the web for the open-book builder (STRUCTURE.md, section 9).

Stream C-R (BRIEF_C-R_chain.md, task 5, point 1). B-S1's builder calls it in an open-book
run (``--web``); nothing else of the system reaches the web. It does three things, and only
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

The block list is a text file of the custodian's (its name and place are given by the
advising session). One entry per line; ``#`` starts a comment. An entry is a host name
(``example.org`` blocks that host and every host under it) or an address prefix
(``https://example.org/some/path`` blocks every address that starts with it). Matching
ignores the case of the scheme and the host, and a leading ``www.``.

How the web is reached is not this module's choice: the ``transport`` object does the
requests (STRUCTURE.md section 12, point 7, decided after C-R's check of the endpoint).
A transport has ``search(query) -> list of {"url", "title", "snippet"}`` and ``fetch(url) ->
(content bytes, content type, final url)``. Tests give a stand-in with no network. Until a
real transport is chosen, :class:`NoTransport` refuses every request (``WebUnavailable``).

Functions and names for the builder (published for B-S1):

- ``WebWrapper(run_folder, *, block_list, transport, clock=None)``; raises
  ``BlockListMissing`` when the block list is missing or empty.
- ``WebWrapper.search(query, *, call_id=None) -> SearchResult`` (``hits``: a tuple of ``Hit``
  with ``url``, ``title``, ``snippet``; ``sha256`` and ``page_file`` of the saved result
  list; ``dropped``, the number of hits the block list removed).
- ``WebWrapper.fetch(url, *, call_id=None) -> Page`` (``url``, ``final_url``, ``sha256``,
  ``page_file``, ``content_type``, ``text``, ``content``); raises ``PageBlocked`` or
  ``WebUnavailable``.
- ``WebWrapper.page_path(sha256) -> Path``; ``read_log(run_folder) -> list[dict]``.

It holds no case name, no address of a case and no value of a case.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import threading
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol
from urllib.parse import urlsplit

__all__ = [
    "BlockList",
    "BlockListMissing",
    "Hit",
    "LOG_FIELDS",
    "NoTransport",
    "Page",
    "PageBlocked",
    "SearchResult",
    "Transport",
    "WebError",
    "WebUnavailable",
    "WebWrapper",
    "read_log",
]

WEB_DIR = "web"
LOG_FILE = "web_log.jsonl"
PAGES_DIR = "pages"
LOG_FIELDS = ("seq", "time_utc", "call_id", "query", "url", "page_file", "sha256", "blocked", "error")
"""The fields of a line of web_log.jsonl (STRUCTURE.md section 9); a line has ``query`` for a
search and ``url`` for a fetch, never both."""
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


class WebWrapper:
    """The one path to the web of a run folder (module docstring)."""

    def __init__(
        self,
        run_folder: Path | str,
        *,
        block_list: Path | str | None,
        transport: Transport | None,
        clock: Callable[[], dt.datetime] | None = None,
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
        try:
            raw = list(self.transport.search(query))
        except Exception as error:  # noqa: BLE001 - every failure is logged, then raised
            self._line(call_id=call_id, query=query, error=_error_text(error))
            raise WebUnavailable(f"the search failed: {type(error).__name__}") from error
        kept: list[Hit] = []
        dropped = 0
        for item in raw:
            url = str(item.get("url", ""))
            if not url or self.block_list.blocks(url):
                dropped += 1
                continue
            kept.append(Hit(url=url, title=str(item.get("title", "")), snippet=str(item.get("snippet", ""))))
        content = json.dumps(
            {"query": query, "hits": [h.__dict__ for h in kept]}, ensure_ascii=False, indent=1
        ).encode("utf-8")
        digest, page_file = self._save(content, "application/json")
        self._line(call_id=call_id, query=query, page_file=page_file, sha256=digest, blocked=dropped > 0)
        return SearchResult(query=query, hits=tuple(kept), sha256=digest, page_file=page_file, dropped=dropped)

    def fetch(self, url: str, *, call_id: str | None = None) -> Page:
        """One page: refused before any request when it is on the block list; saved and
        returned otherwise, unless a redirect led to a page on the list."""
        if self.block_list.blocks(url):
            self._line(call_id=call_id, url=url, blocked=True)
            raise PageBlocked("the page is on the block list")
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
