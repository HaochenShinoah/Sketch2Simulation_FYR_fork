"""The audit of an open-book run (sprint stream P-S1, task 3; STRUCTURE.md sections 2, 4.5
and 9; RULES.md rule 23).

The chain calls it as ``python tools/paper/audit_open_book.py --run-folder DIR`` when the
run's ``book`` is ``open``; it then writes ``DIR/audit/open_book_audit.json`` (``--out FILE``
writes it elsewhere). Standard library only; it imports no module of the chain and writes
nothing but its output.

It reads the run folder's web log ``web/web_log.jsonl`` (``seq``, ``time_utc``, ``call_id``,
``query`` or ``url``, ``page_file``, ``sha256``, ``blocked``), the saved pages
``web/pages/``, the door's write logs ``loop/<run_id>/write_log.jsonl`` (every build run of
the folder), ``agents/llm_calls.jsonl`` and the ``book`` field of ``run_case_command.json``,
``loop/<run_id>/loop_result.json`` and ``base/handover.json``. Checks:

(a) every file in ``web/pages/`` has a line in the web log; each line of the web log that
    names a page file names one that exists and hashes to that line's ``sha256``; a line
    that fetched a page (``url``, ``blocked`` false, no ``error``) names its saved page file
    (a fetch that failed, or that the wrapper's cap refused, saved none);
(b) every write-log line with ``source`` ``web`` has a ``ref`` that is the SHA-256 of a
    saved page that a fetch line (one with ``url``) logged with ``blocked`` false, and the
    page's text holds the value; a ref that names a search's result list (a page whose log
    line has ``query``) fails, whatever the list prints (C-R's question of 2 Dec, 15:51);
(c) every number of a saved page (blocked or not) that equals a value written with another
    origin is listed as "web number with another origin" (printed with its count for a
    reader; it does not fail the audit); a result list is read by its hits' titles and
    snippets only (its ``query`` is the model's words, its ``via`` the wrapper's record);
(d) every line of the web log has a ``call_id``, and it is a line of
    ``agents/llm_calls.jsonl``;
(e) ``book`` reads ``open`` in each of the three files that exists, wherever a value has
    origin ``web``; at least one of them must exist then.

(f) only with ``--block-list FILE``, given once per part of the web block list (amendment 22,
    22.6; format ``s2s-web-block-1``): the parts must be well formed, and their kinds and
    SHA-256 values must equal those that ``web/block_list.json`` records, both ways (else the
    audit is refused, exit 2). Then no request that went out may match a part: every ``url``
    and ``final_url`` of a fetch line with ``blocked`` not true, every hit of every saved
    result list (a saved page ``{"query", "hits"}``), and, for a ``text:`` entry, the title of
    every such hit and the text of every other saved page. The matching is sentence 5 of
    22.6, written here as its own copy (it imports nothing from the chain): see ``method``.
    Without ``--block-list``, (f) is "not run" and does not decide the audit.

A failure of (a), (b), (d), (e) or (f) fails the audit. The matching rule is written into the
output's ``method``. Exit codes: 0 the audit passes; 1 it fails; 2 refused or an error.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import ipaddress
import json
import math
import os
import re
import sys
import unicodedata
import urllib.parse
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from decimal import ROUND_HALF_EVEN, ROUND_HALF_UP, Decimal, InvalidOperation
from pathlib import Path
from typing import Any

FORMAT = "s2s-open-book-audit-1"
EXIT_PASS, EXIT_FAIL, EXIT_REFUSED = 0, 1, 2
MIN_SIG_OTHER = 2
"""Check (c) compares a page number and a written number only at 2 significant digits or
more (a page prints many small numbers)."""
METHOD = (
    "page text: the saved bytes as UTF-8 (bad bytes replaced), with script and style blocks "
    "and every tag removed and HTML entities undone; a page number is a number in that text "
    "(thousands separators and the minus sign read), its significant digits counted as "
    "printed (zeros at the end count). A written number's significant digits are those of its "
    "shortest form: zeros at the end of a fraction do not count, zeros at the end of an "
    "integer do (37.0 has 2, 1200 has 4). (b): a written number is held by the page when the "
    "page prints a number with at least as many significant digits that, rounded to the "
    "written number's digits (half up or half even), equals it, sign included; so a page that "
    "prints 37 does not hold 37.25, and one that prints 37.25 holds 37.3 and 37; a text value "
    "when the page holds it, case ignored; a list value when each of its numbers is held; a "
    "value converted to another unit is not recognised; the page must be one that a fetch line "
    "(url, blocked false) saved, never a search's result list (a page whose log line has "
    "query), whatever the list prints. (c): a page number and a number "
    "written with another origin that are equal at the smaller of their two counts of "
    "significant digits, when that count is 2 or more, on every saved page, blocked or not; "
    "a result list is read by its hits' titles and snippets only. "
    "(a) line by line, by SHA-256 of the saved bytes; a fetch line with an error saved no "
    "page and needs none; (d) by call_id, a missing one a "
    "failure; (e) by the field book. (f): an address is normalized before it is compared: "
    "http and https alike; the host in lower case, a final dot and a leading www. dropped, "
    "ports 80 and 443 dropped; percent-encoding undone (repeatedly) in host, path and query; "
    "path and query compared without case. A host entry blocks that host and every host "
    "under it; 'label: NAME' blocks every host with NAME as one of its dot-separated labels; "
    "a prefix entry (http:// or https://) blocks every address whose normalized form starts "
    "with the entry's normalized form; 'text: WORDS' blocks an address, a hit's title or a "
    "saved page's text that holds the words (case ignored). An address carried in another's "
    "path or query (anything there that reads as a host name, with or without a scheme, after a slash, an equals sign or a word and a colon) is checked too. Hosts: an IDN is encoded, full-width and ideographic dots read as dots; paths: repeated slashes, . and .. resolved; queries: + read as a space; a fragment dropped. An address that cannot be parsed (no http or https scheme, no host, a bad port, a backslash or white space) fails as not checkable. Lines refused by the wrapper (blocked true) are not re-checked, except the url of a refusal after a redirect; a refused line with a saved page fails. A page is a result list when its log line is a search. Text entries are matched in hit titles, in the stripped text and in the raw text of every other saved page, and in addresses, white space squashed. A search whose query holds a text entry is listed (queries_with_text_entry), not failed. In a part, a comment is a whole line that starts with #"
)
BLOCK_FORMAT = "s2s-web-block-1"
BLOCK_KINDS = ("general", "case")
_HOST = re.compile(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?(?:\.[a-z0-9](?:[a-z0-9-]*[a-z0-9])?)+")
_LABEL = re.compile(r"[a-z0-9](?:[a-z0-9-]*[a-z0-9])?")
_HEX64 = re.compile(r"[0-9a-f]{64}")
_CARRIED_HOST = re.compile(
    r"(?<![a-z0-9.-])((?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+[a-z](?:[a-z-]*[a-z])?)(/[^\s?#&\"'<>]*)?", re.IGNORECASE
)


class Refused(Exception):
    """A run folder that cannot be read (exit 2)."""


@dataclass
class Check:
    name: str
    problems: list[str] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return not self.problems


def _json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise Refused(f"{path} cannot be read ({type(error).__name__})") from None


def _lines(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    out = []
    for number, raw in enumerate(path.read_text(encoding="utf-8").split("\n"), start=1):
        if not raw.strip():
            continue
        try:
            item = json.loads(raw)
        except ValueError:
            raise Refused(f"{path}, line {number}: not one JSON object") from None
        if isinstance(item, dict):
            out.append(item)
    return out


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _page_key(page_file: str) -> str:
    """A logged ``page_file`` as a path under ``web/pages/`` (with or without the prefixes
    ``web/`` and ``pages/``)."""
    key = page_file.replace("\\", "/").lstrip("/")
    for prefix in ("web/", "pages/"):
        if key.startswith(prefix):
            key = key[len(prefix) :]
    return key


_TAGS = re.compile(r"<(script|style)\b.*?</\1\s*>|<[^>]+>", re.IGNORECASE | re.DOTALL)
_PAGE_NUMBER = re.compile(r"(?<![A-Za-z0-9_.])-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:[eE][-+]?\d+)?")


def page_text(data: bytes) -> str:
    text = data.decode("utf-8", errors="replace")
    text = _TAGS.sub(" ", text)
    return html.unescape(text).replace("−", "-")


def page_numbers(text: str) -> list[tuple[Decimal, int]]:
    """Each number of a page text with its significant digits as printed."""
    out = []
    for match in _PAGE_NUMBER.finditer(text):
        printed = match.group(0).replace(",", "")
        try:
            value = Decimal(printed)
        except InvalidOperation:
            continue
        mantissa = printed.lstrip("-").lower().split("e")[0]
        digits = len(mantissa.replace(".", "").lstrip("0")) or 1
        out.append((value, digits))
    return out


def _round_sig(value: Decimal, digits: int, rounding: str = ROUND_HALF_EVEN) -> Decimal:
    if value == 0:
        return value
    return value.quantize(Decimal(1).scaleb(value.adjusted() - digits + 1), rounding=rounding)


def _equal_at(a: Decimal, b: Decimal, digits: int) -> bool:
    """Equal when both are rounded to ``digits`` significant digits, half even or half up."""
    return any(_round_sig(a, digits, r) == _round_sig(b, digits, r) for r in (ROUND_HALF_EVEN, ROUND_HALF_UP))


def written_digits(value: Decimal) -> int:
    """The significant digits of a written number in its shortest form: zeros at the end of
    a fraction do not count, zeros at the end of an integer do (37.0 has 2, 1200 has 4, 0.05
    has 1)."""
    _, digits, exponent = value.as_tuple()
    kept = list(digits)
    if isinstance(exponent, int):
        while len(kept) > 1 and kept[-1] == 0 and exponent < 0:
            kept.pop()
            exponent += 1
    while len(kept) > 1 and kept[0] == 0:
        kept.pop(0)
    return max(1, len(kept))


def _numbers_of(value: Any) -> list[Decimal] | None:
    """The numbers of a written value (a number, or a list or mapping of numbers); None
    for a text value (and for a number that is not finite)."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        if isinstance(value, float) and not math.isfinite(value):
            return None
        return [Decimal(repr(value))]
    if isinstance(value, (list, tuple)):
        out = []
        for item in value:
            inner = _numbers_of(item)
            if inner is None:
                return None
            out.extend(inner)
        return out
    if isinstance(value, Mapping):
        return _numbers_of(list(value.values()))
    return None


def holds(numbers: Sequence[tuple[Decimal, int]], written: Decimal) -> bool:
    """(b): the page prints a number with at least the written number's significant digits
    that equals it at the written number's digits."""
    k = written_digits(written)
    return any(d >= k and _equal_at(n, written, k) for n, d in numbers)


def equal_at_fewer(numbers: Sequence[tuple[Decimal, int]], written: Decimal, min_digits: int = MIN_SIG_OTHER) -> bool:
    """(c): a page number equals the written number at the smaller of their two counts of
    significant digits, which is at least ``min_digits``."""
    w = written_digits(written)
    return any(min(d, w) >= min_digits and _equal_at(n, written, min(d, w)) for n, d in numbers)


def page_holds(text: str, numbers: Sequence[tuple[Decimal, int]], value: Any) -> bool:
    found = _numbers_of(value)
    if found is None:
        return isinstance(value, str) and bool(value.strip()) and value.strip().lower() in text.lower()
    return bool(found) and all(holds(numbers, v) for v in found)


@dataclass
class Page:
    file: str
    sha256: str
    blocked: Any
    text: str
    numbers: list[tuple[Decimal, int]]
    fetched: bool = False
    """A fetch line (one with ``url``, not ``query``) that reads ``blocked`` false agrees with
    the page by hash: the only kind of page that a value of origin web may name (check b)."""
    result_list: bool = False
    """A search line (one with ``query``) names the page: a search's saved result list."""


def _is_fetch(line: Mapping[str, Any]) -> bool:
    return "url" in line and "query" not in line


def result_list_text(data: bytes) -> str:
    """The text that a search's saved result list prints: its hits' titles and snippets. The
    query is the model's own words and ``via`` the wrapper's record of how it searched; neither
    is a page of the web. A list that cannot be read as ``{"hits": [...]}`` is read whole."""
    try:
        listing = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        return page_text(data)
    hits = listing.get("hits") if isinstance(listing, Mapping) else None
    if not isinstance(hits, list):
        return page_text(data)
    shown = []
    for hit in hits:
        if isinstance(hit, Mapping):
            shown += [str(hit.get("title") or ""), str(hit.get("snippet") or "")]
    return page_text("\n".join(shown).encode("utf-8"))


# -- (f) the web block list (amendment 22, 22.6) ------------------------------------------------


@dataclass(frozen=True)
class BlockEntry:
    line: int
    kind: str  # host, label, prefix, text or none
    value: str  # normalized


@dataclass
class BlockPart:
    name: str
    kind: str  # general or case
    sha256: str
    entries: list[BlockEntry]


def _unquote(text: str, plus: bool = False) -> str:
    """Percent-encoding undone until nothing changes (at most five rounds); with ``plus``,
    "+" reads as a space (a query)."""
    for _ in range(5):
        done = urllib.parse.unquote_plus(text) if plus else urllib.parse.unquote(text)
        if done == text:
            break
        text = done
    return text


def _squash(text: str) -> str:
    """Lower case, every run of white space (a no-break space included) as one space."""
    return " ".join(text.replace("\u00a0", " ").split()).lower()


def _clean_host(raw: str) -> str | None:
    """A host in its ASCII form, lower case, without a final dot or a leading ``www.``; None
    when it is not a host name or an IP address (an IDN is encoded first, full-width and
    ideographic dots read as dots)."""
    host = unicodedata.normalize("NFKC", _unquote(raw))
    for dot in ("\u3002", "\uff0e", "\uff61"):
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
    """A decoded path in lower case with repeated slashes, "." and ".." resolved; "/" at
    least; a final slash kept."""
    segments: list[str] = []
    for segment in _unquote(path).lower().split("/"):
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
    """``(host, key)`` of an address, or None when it cannot be checked. The key is the host
    (with a port other than 80 and 443), the resolved path and the decoded query, in lower
    case; http and https alike; a fragment is dropped."""
    text = url.strip()
    if re.match(r"(?i)https?:/(?!/)", text):  # one slash after the scheme, as a merged path gives
        text = text.replace(":/", "://", 1)
    try:
        parts = urllib.parse.urlsplit(text)
        port = parts.port
    except ValueError:
        return None
    if parts.scheme.lower() not in ("http", "https") or "\\" in text or any(c.isspace() for c in text):
        return None
    host = _clean_host(parts.hostname or "")
    if host is None:
        return None
    netloc = host if port in (None, 80, 443) else f"{host}:{port}"
    query = _unquote(parts.query, plus=True).lower()
    return host, netloc + _clean_path(parts.path) + (f"?{query}" if query else "")


def read_block_part(path: Path) -> BlockPart:
    """One part of the web block list, format ``s2s-web-block-1``; a malformed part is
    refused, naming only the line number (never an entry). A comment is a whole line whose
    first character is "#"; a "#" inside an entry belongs to the entry, and an entry
    followed by a comment is malformed."""
    try:
        data = path.read_bytes()
        text = data.decode("utf-8")
    except (OSError, UnicodeDecodeError) as error:
        raise Refused(f"the block list {path.name} cannot be read ({type(error).__name__})") from None
    lines = text.split("\n")
    head = re.fullmatch(rf"#\s*{BLOCK_FORMAT}\s+(general|case)", lines[0].strip().lstrip("\ufeff"))
    if head is None:
        raise Refused(f"the block list {path.name}, line 1: not '# {BLOCK_FORMAT} general' or '# {BLOCK_FORMAT} case'")
    kind = head.group(1)
    entries: list[BlockEntry] = []
    for number, raw in enumerate(lines[1:], start=2):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        low = line.lower()
        bad = Refused(f"the block list {path.name}, line {number}: not a well-formed entry")
        if "*" in line:
            raise bad
        if low.startswith("label:"):
            name = low[len("label:"):].strip()
            if not _LABEL.fullmatch(name):
                raise bad
            entries.append(BlockEntry(number, "label", name))
        elif low.startswith("text:"):
            words = _squash(line[len("text:"):])
            if kind != "case" or not words:
                raise bad
            entries.append(BlockEntry(number, "text", words))
        elif low == "none":
            if kind != "case":
                raise bad
            entries.append(BlockEntry(number, "none", ""))
        elif low.startswith(("http://", "https://")):
            normal = normalize_address(line)
            if normal is None:
                raise bad
            entries.append(BlockEntry(number, "prefix", normal[1]))
        else:
            host = _clean_host(line) if not any(c in line for c in " /:\\#") else None
            if host is None:
                raise bad
            entries.append(BlockEntry(number, "host", host))
    if not entries:
        raise Refused(f"the block list {path.name} holds no entry")
    nones = [e for e in entries if e.kind == "none"]
    if nones and len(entries) > 1:
        raise Refused(f"the block list {path.name}, line {nones[0].line}: this entry may only stand alone")
    return BlockPart(path.name, kind, _sha256(data), entries)


_FILE_ENDINGS = frozenset("html htm shtml php asp aspx jsp cgi pdf json xml txt csv png jpg jpeg gif svg css js zip".split())


def _carried(url: str) -> list[str]:
    """Addresses carried in another's path or query: anything in the decoded path and query
    that reads as a host name (a final label of letters that is not a file ending), with or
    without a scheme, after a slash, an "=" or a word and a colon (such as "cache:")."""
    try:
        parts = urllib.parse.urlsplit(url.strip())
    except ValueError:
        return []
    inner = f"{_unquote(parts.path)} {_unquote(parts.query, plus=True)}"
    found = []
    for match in _CARRIED_HOST.finditer(inner):
        host, rest = match.group(1), match.group(2) or ""
        if host.rsplit(".", 1)[-1].lower() in _FILE_ENDINGS:
            continue
        found.append(f"http://{host}{rest}")
    return found


def _address_text(url: str) -> str:
    """The address as text, for ``text:`` entries: decoded ("+" a space), squashed."""
    return _squash(_unquote(url, plus=True))


def block_reasons(url: str, parts: Sequence[BlockPart], depth: int = 0) -> list[str]:
    """Why an address is on the block list (``general:N``, ``case:N`` or ``not_checkable``);
    empty when it is not."""
    normal = normalize_address(url)
    if normal is None:
        return ["not_checkable"]
    host, key = normal
    labels = host.split(".")
    full = _address_text(url)
    reasons = []
    for part in parts:
        for e in part.entries:
            if (
                (e.kind == "host" and (host == e.value or host.endswith("." + e.value)))
                or (e.kind == "label" and e.value in labels)
                or (e.kind == "prefix" and key.startswith(e.value))
                or (e.kind == "text" and e.value in full)
            ):
                reasons.append(f"{part.kind}:{e.line}")
    if depth < 3:
        for inner in _carried(url):
            reasons += [r for r in block_reasons(inner, parts, depth + 1) if r != "not_checkable"]
    return sorted(set(reasons))


def text_reasons(text: str, parts: Sequence[BlockPart]) -> list[str]:
    """The ``text:`` entries that a text holds, white space squashed and case ignored."""
    low = _squash(text)
    return sorted({f"{p.kind}:{e.line}" for p in parts for e in p.entries if e.kind == "text" and e.value in low})


def page_text_reasons(data: bytes, parts: Sequence[BlockPart]) -> list[str]:
    """The ``text:`` entries that a saved page holds: in its text (tags removed) and in its raw
    text (so an attribute such as a meta tag's content counts too), entities undone."""
    raw = data.decode("utf-8", errors="replace")
    return sorted(set(text_reasons(page_text(data), parts) + text_reasons(html.unescape(raw), parts)))


def check_recorded_parts(run: Path, parts: Sequence[BlockPart]) -> None:
    """Refuse unless the parts given equal, by kind and SHA-256, those that the wrapper
    recorded in ``web/block_list.json``, and one general and one case part are given. The
    SHA-256 is that of the part's bytes as they stand in its file."""
    kinds = sorted(p.kind for p in parts)
    if kinds != ["case", "general"]:
        raise Refused(f"(f) needs one general and one case part of the block list; given: {', '.join(kinds) or 'none'}")
    path = run / "web" / "block_list.json"
    if not path.is_file():
        raise Refused("(f): web/block_list.json is missing; the parts cannot be compared with those of the run")
    recorded: set[tuple[str, str]] = set()

    def walk(value: Any) -> None:
        if isinstance(value, Mapping):
            if "kind" in value and "sha256" in value:
                recorded.add((str(value["kind"]), str(value["sha256"])))
            for item in value.values():
                walk(item)
        elif isinstance(value, list):
            for item in value:
                walk(item)

    walk(_json(path))
    given = {(p.kind, p.sha256) for p in parts}
    if given != recorded:
        raise Refused("(f): the parts given differ from web/block_list.json by kind or SHA-256")


def block_check(
    log: Sequence[Mapping[str, Any]], saved: Mapping[str, bytes], parts: Sequence[BlockPart]
) -> tuple[list[str], list[str]]:
    """The problems of check (f), and the searches whose query holds a ``text:`` entry (listed
    for a reader; the rule of 22.6 does not block a query). An entry is named by its part and
    line, never by its text; an address is never printed."""
    problems: list[str] = []
    queries: list[str] = []
    result_lists: set[str] = set()
    for line in log:
        seq = line.get("seq")
        if "query" in line:
            if line.get("page_file"):
                result_lists.add(_page_key(str(line["page_file"])))
            reasons = text_reasons(str(line.get("query") or ""), parts)
            if reasons:
                queries.append(f"web log seq {seq}: the search's query holds a text entry ({', '.join(reasons)})")
            continue
        if "url" not in line:
            continue
        url, final = line.get("url"), line.get("final_url")
        if line.get("blocked") is True:
            # a refusal: nothing may be saved; a refusal after a redirect sent its url out
            if line.get("page_file"):
                problems.append(f"web log seq {seq}: refused (blocked true) and yet a page was saved")
            # (a test's refused line holds its addresses only as SHA-256: left to its holder)
            names = ["url"] if final and final != url and not _HEX64.fullmatch(str(url)) else []
        else:
            names = ["url", "final_url"]
        for name in names:
            value = line.get(name)
            if not value:
                continue
            reasons = block_reasons(str(value), parts)
            if reasons:
                problems.append(f"web log seq {seq}: its {name} is on the block list ({', '.join(reasons)})")
    for page_name, data in sorted(saved.items()):
        if page_name in result_lists:
            try:
                listing = json.loads(data.decode("utf-8"))
            except (UnicodeDecodeError, ValueError):
                listing = None
            hits = listing.get("hits") if isinstance(listing, Mapping) else None
            if not isinstance(hits, list):
                problems.append(f"result list {page_name}: not a list of hits")
                continue
            for i, hit in enumerate(hits):
                hit = hit if isinstance(hit, Mapping) else {}
                reasons = block_reasons(str(hit.get("url") or ""), parts) + text_reasons(str(hit.get("title") or ""), parts)
                if reasons:
                    problems.append(f"result list {page_name}, hit {i}: on the block list ({', '.join(sorted(set(reasons)))})")
        else:
            reasons = page_text_reasons(data, parts)
            if reasons:
                problems.append(f"page {page_name}: its text holds a text entry ({', '.join(reasons)})")
    return problems, queries


def audit(run: Path, block_parts: Sequence[BlockPart] | None = None) -> dict[str, Any]:
    web = run / "web"
    log = _lines(web / "web_log.jsonl")
    pages_dir = web / "pages"
    files = sorted(p for p in pages_dir.rglob("*") if p.is_file()) if pages_dir.is_dir() else []
    checks = {k: Check(k) for k in ("a", "b", "c", "d", "e", "f")}

    # (a) pages and log agree by hash, line by line
    saved: dict[str, bytes] = {path.relative_to(pages_dir).as_posix(): path.read_bytes() for path in files}
    digests = {name: _sha256(data) for name, data in saved.items()}
    lines_of: dict[str, list[Mapping[str, Any]]] = {}
    for line in log:
        seq, page_file = line.get("seq"), line.get("page_file")
        if page_file:
            key = _page_key(str(page_file))
            lines_of.setdefault(key, []).append(line)
            if key not in saved:
                checks["a"].problems.append(f"web log seq {seq}: its page {key} does not exist")
            elif line.get("sha256") != digests[key]:
                checks["a"].problems.append(f"web log seq {seq}: page {key} hashes to {digests[key]}, the line says {line.get('sha256')}")
        elif line.get("url") and line.get("blocked") is False and not line.get("error"):
            # a fetch that failed (its error: the transport, or the wrapper's cap) saved no page
            checks["a"].problems.append(f"web log seq {seq}: a page fetched (blocked false) with no page_file")
    # the same bytes may be saved under two names: the lines of either name count for both
    fetched_digests = {
        digests[name]
        for name in saved
        for line in lines_of.get(name, [])
        if line.get("sha256") == digests[name] and _is_fetch(line) and line.get("blocked") is False
    }
    listed_digests = {digests[name] for name in saved for line in lines_of.get(name, []) if "query" in line}
    pages: dict[str, Page] = {}
    for name, data in saved.items():
        digest = digests[name]
        agreeing = [line for line in lines_of.get(name, []) if line.get("sha256") == digest]
        if name not in lines_of:
            checks["a"].problems.append(f"page {name}: no line in the web log")
        # a page is open when a line that agrees with it by hash reads blocked false
        blocked = False if any(line.get("blocked") is False for line in agreeing) else (agreeing[0].get("blocked") if agreeing else None)
        if digest not in pages or blocked is False:
            fetched, result_list = digest in fetched_digests, digest in listed_digests
            # a search's result list is read by its hits only; any other page whole
            text = result_list_text(data) if result_list and not fetched else page_text(data)
            pages[digest] = Page(name, digest, blocked, text, page_numbers(text), fetched, result_list)

    # the write logs of every build run
    writes: list[tuple[str, Mapping[str, Any]]] = []
    loop = run / "loop"
    for folder in sorted(d for d in loop.iterdir() if d.is_dir()) if loop.is_dir() else []:
        writes += [(folder.name, w) for w in _lines(folder / "write_log.jsonl")]

    # (b) every web value traced to its saved page
    web_writes = [(rid, w) for rid, w in writes if w.get("source") == "web"]
    for rid, w in web_writes:
        where = f"{rid} seq {w.get('seq')} ({w.get('object_kind')} {w.get('object_name')} {w.get('member')})"
        page = pages.get(str(w.get("ref")))
        if page is None:
            checks["b"].problems.append(f"{where}: ref is not the SHA-256 of a saved page")
        elif page.result_list and not page.fetched:
            checks["b"].problems.append(
                f"{where}: its ref names the result list {page.file} of a search (a web log line with query), not a fetched page"
            )
        elif page.blocked is not False:
            checks["b"].problems.append(f"{where}: its page {page.file} is not logged with blocked false")
        elif not page.fetched:
            checks["b"].problems.append(f"{where}: its page {page.file} has no fetch line (a web log line with url)")
        elif not page_holds(page.text, page.numbers, w.get("value")):
            checks["b"].problems.append(f"{where}: its page {page.file} does not hold the value")

    # (c) web numbers with another origin, on every saved page (blocked or not)
    others: list[dict[str, Any]] = []
    for rid, w in writes:
        if w.get("source") == "web":
            continue
        found = _numbers_of(w.get("value"))
        if not found:
            continue
        for page in pages.values():
            if any(equal_at_fewer(page.numbers, v) for v in found):
                others.append(
                    {
                        "run_id": rid,
                        "seq": w.get("seq"),
                        "object_kind": w.get("object_kind"),
                        "object_name": w.get("object_name"),
                        "member": w.get("member"),
                        "value": w.get("value"),
                        "source": w.get("source"),
                        "page_file": page.file,
                        "page_sha256": page.sha256,
                        "page_blocked": page.blocked,
                    }
                )
    checks["c"].problems = [
        f"{o['run_id']} seq {o['seq']}: {o['source']} value also printed on page {o['page_file']}" for o in others
    ]

    # (d) every call of the web log is a line of the call log
    calls = {str(c.get("call_id")) for c in _lines(run / "agents" / "llm_calls.jsonl") if c.get("call_id") not in (None, "")}
    for line in log:
        call = line.get("call_id")
        if call in (None, ""):
            checks["d"].problems.append(f"web log seq {line.get('seq')}: no call_id")
        elif str(call) not in calls:
            checks["d"].problems.append(f"web log seq {line.get('seq')}: call {call} is not in agents/llm_calls.jsonl")

    # (e) book reads open where a value has origin web
    if web_writes:
        sources = [run / "run_case_command.json", run / "base" / "handover.json"]
        sources += sorted({run / "loop" / rid / "loop_result.json" for rid, _ in web_writes})
        existing = [path for path in sources if path.is_file()]
        if not existing:
            checks["e"].problems.append(
                "values of origin web, and no file records book (run_case_command.json, base/handover.json, loop_result.json)"
            )
        for path in existing:
            data = _json(path)
            book = data.get("book") if isinstance(data, Mapping) else None
            if book != "open":
                checks["e"].problems.append(f"{path.relative_to(run).as_posix()}: book is {book!r}, not 'open'")

    # (f) no request that went out is on the web block list (only with --block-list)
    queries: list[str] = []
    if block_parts:
        check_recorded_parts(run, block_parts)
        checks["f"].problems, queries = block_check(log, saved, block_parts)
    deciding = ("a", "b", "d", "e", "f") if block_parts else ("a", "b", "d", "e")
    failed = [k for k in deciding if not checks[k].passed]
    return {
        "format": FORMAT,
        "method": METHOD,
        "run_folder": str(run),
        "pages": len(files),
        "web_log_lines": len(log),
        "web_values": len(web_writes),
        "checks": {
            k: {"passed": None if k == "c" or (k == "f" and not block_parts) else c.passed, "problems": c.problems}
            for k, c in checks.items()
        },
        "queries_with_text_entry": queries,
        "block_list": [
            {"kind": p.kind, "sha256": p.sha256, "entries": len(p.entries)} for p in block_parts
        ] if block_parts else None,
        "web_numbers_with_another_origin": others,
        "web_numbers_with_another_origin_count": len(others),
        "passed": not failed,
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python tools/paper/audit_open_book.py",
        description="The audit of an open-book run: saved pages, the web log and the values of origin web.",
    )
    parser.add_argument("--run-folder", type=Path, required=True)
    parser.add_argument("--out", type=Path, help="write the result here instead of <run folder>/audit/")
    parser.add_argument(
        "--block-list", type=Path, action="append", default=[], help="one part of the web block list (give both parts); runs check (f)"
    )
    args = parser.parse_args(argv)
    try:
        if not args.run_folder.is_dir():
            raise Refused(f"the run folder {args.run_folder} is not a folder")
        parts = [read_block_part(path) for path in args.block_list]
        result = audit(args.run_folder, parts or None)
        out = args.out or args.run_folder / "audit" / "open_book_audit.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        temporary = out.with_name(out.name + ".tmp")
        temporary.write_text(json.dumps(result, indent=1, ensure_ascii=True, default=str) + "\n", encoding="utf-8")
        os.replace(temporary, out)
    except Exception as error:  # noqa: BLE001 - every failure is exit 2
        kind = "" if isinstance(error, Refused) else f"{type(error).__name__}: "
        print(f"open-book audit refused: {kind}{error}", file=sys.stderr)
        return EXIT_REFUSED
    print(
        f"open-book audit of {args.run_folder}: {'PASS' if result['passed'] else 'FAIL'}; "
        f"{result['pages']} page(s), {result['web_log_lines']} web log line(s), {result['web_values']} value(s) "
        f"of origin web; {result['web_numbers_with_another_origin_count']} web number(s) with another origin"
    )
    if result["block_list"] is None:
        print("(f) not run: no --block-list given")
    for key in ("a", "b", "c", "d", "e", "f"):
        for problem in result["checks"][key]["problems"]:
            print(f"({key}) {problem}")
    print(f"written: {out}")
    return EXIT_PASS if result["passed"] else EXIT_FAIL


if __name__ == "__main__":
    sys.exit(main())
