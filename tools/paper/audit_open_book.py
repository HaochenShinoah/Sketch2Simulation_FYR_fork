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
    that fetched a page (``url``, ``blocked`` false) names its saved page file;
(b) every write-log line with ``source`` ``web`` has a ``ref`` that is the SHA-256 of a
    saved page logged with ``blocked`` false, and the page's text holds the value;
(c) every number of a saved page (blocked or not) that equals a value written with another
    origin is listed as "web number with another origin" (printed with its count for a
    reader; it does not fail the audit);
(d) every line of the web log has a ``call_id``, and it is a line of
    ``agents/llm_calls.jsonl``;
(e) ``book`` reads ``open`` in each of the three files that exists, wherever a value has
    origin ``web``; at least one of them must exist then.

A failure of (a), (b), (d) or (e) fails the audit. The matching rule is written into the
output's ``method``. Exit codes: 0 the audit passes; 1 it fails; 2 refused or an error.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
import math
import os
import re
import sys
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
    "value converted to another unit is not recognised. (c): a page number and a number "
    "written with another origin that are equal at the smaller of their two counts of "
    "significant digits, when that count is 2 or more, on every saved page, blocked or not. "
    "(a) line by line, by SHA-256 of the saved bytes; (d) by call_id, a missing one a "
    "failure; (e) by the field book"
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


def audit(run: Path) -> dict[str, Any]:
    web = run / "web"
    log = _lines(web / "web_log.jsonl")
    pages_dir = web / "pages"
    files = sorted(p for p in pages_dir.rglob("*") if p.is_file()) if pages_dir.is_dir() else []
    checks = {k: Check(k) for k in ("a", "b", "c", "d", "e")}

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
        elif line.get("url") and line.get("blocked") is False:
            checks["a"].problems.append(f"web log seq {seq}: a page fetched (blocked false) with no page_file")
    pages: dict[str, Page] = {}
    for name, data in saved.items():
        digest = digests[name]
        agreeing = [line for line in lines_of.get(name, []) if line.get("sha256") == digest]
        if name not in lines_of:
            checks["a"].problems.append(f"page {name}: no line in the web log")
        # a page is open when a line that agrees with it by hash reads blocked false
        blocked = False if any(line.get("blocked") is False for line in agreeing) else (agreeing[0].get("blocked") if agreeing else None)
        text = page_text(data)
        if digest not in pages or blocked is False:
            pages[digest] = Page(name, digest, blocked, text, page_numbers(text))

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
        elif page.blocked is not False:
            checks["b"].problems.append(f"{where}: its page {page.file} is not logged with blocked false")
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

    failed = [k for k in ("a", "b", "d", "e") if not checks[k].passed]
    return {
        "format": FORMAT,
        "method": METHOD,
        "run_folder": str(run),
        "pages": len(files),
        "web_log_lines": len(log),
        "web_values": len(web_writes),
        "checks": {
            k: {"passed": c.passed if k != "c" else None, "problems": c.problems} for k, c in checks.items()
        },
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
    args = parser.parse_args(argv)
    try:
        if not args.run_folder.is_dir():
            raise Refused(f"the run folder {args.run_folder} is not a folder")
        result = audit(args.run_folder)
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
    for key in ("a", "b", "c", "d", "e"):
        for problem in result["checks"][key]["problems"]:
            print(f"({key}) {problem}")
    print(f"written: {out}")
    return EXIT_PASS if result["passed"] else EXIT_FAIL


if __name__ == "__main__":
    sys.exit(main())
