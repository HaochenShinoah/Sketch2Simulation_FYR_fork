"""The case-free extract of the verified call list (``verified_calls.csv``).

The builder agent's prompt and P-S1's string audit read it as text (amendment 12, 12.2,
item 2; STRUCTURE.md section 12, point 8). It holds one row for each distinct (object
kind, member, access, status) of the entries of the COM registry
(``sketch2sim/optim/hysys/hysys_com_facts.json``, read by
:func:`..hysys.com_facts.load_registry`), sorted, and nothing else of an entry: no id,
condition, result, probe or section, so that the text names no case, no run and no
probe. ``status`` keeps the registry's words: ``verified`` (executed live with the
stated result), ``negative`` (executed and failed, or accepted with no effect) and
``tlb`` (in the type library only). One member can stand in two rows when its entries
hold two statuses (for example verified under one condition, negative under another).

The file is generated from the registry by code and checked against it:
``python -m sketch2sim.optim.spec_loop.verified_calls write`` writes it, ``check``
prints each difference (exit 1) or none (exit 0). Whoever changes the registry runs
``write`` and commits the CSV in the same commit; a stand-in test fails while the file
and the registry disagree.
"""

from __future__ import annotations

import argparse
import csv
import io
import sys
from collections.abc import Iterable, Sequence
from pathlib import Path

from ..hysys.com_facts import Registry, load_registry

COLUMNS = ("object_kind", "member", "access", "status")
"""The extract's columns: a registry entry's ``object``, ``member``, ``access`` and ``status``."""
PATH = Path(__file__).with_name("verified_calls.csv")
"""The shipped extract, beside this module."""
COMMAND = "python -m sketch2sim.optim.spec_loop.verified_calls"

Row = tuple[str, str, str, str]


def rows(registry: Registry | None = None) -> list[Row]:
    """One row per distinct (object kind, member, access, status) of the registry's
    entries (the shipped registry when ``None``), sorted; nothing else of an entry."""
    source = load_registry() if registry is None else registry
    return sorted({(m.object, m.member, m.access, m.status) for m in source.members})


def render(rows: Iterable[Sequence[str]]) -> str:
    """The CSV text of the rows: the header :data:`COLUMNS` first, ``\\n`` line ends and
    the csv module's minimal quoting; it is stored as UTF-8 without a byte order mark."""
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(COLUMNS)
    for row in rows:
        if len(row) != len(COLUMNS) or not all(isinstance(f, str) and f for f in row):
            raise ValueError(f"a row holds {len(COLUMNS)} non-empty texts: {row!r}")
        writer.writerow(row)
    return out.getvalue()


def check(path: str | Path = PATH, registry: Registry | None = None) -> list[str]:
    """The differences between the file and ``render(rows(registry))``, each one line
    that names the file; empty when the two are equal (the file read as UTF-8)."""
    path = Path(path)
    expected = render(rows(registry))
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        return [f"{path}: missing (write it: {COMMAND} write)"]
    except OSError as error:
        return [f"{path}: cannot be read ({type(error).__name__}: {error})"]
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as error:
        return [f"{path}: not UTF-8 text ({error.reason} at byte {error.start})"]
    if text == expected:
        return []
    found: list[str] = []
    if text.startswith("\ufeff"):
        found.append("starts with a byte order mark (the extract has none)")
    if "\r" in text:
        found.append("holds CR line ends (the extract's line ends are LF)")
    plain = text.removeprefix("\ufeff").replace("\r\n", "\n").replace("\r", "\n")
    if plain and not plain.endswith("\n"):
        found.append("its last line has no line end")
    body = plain.removesuffix("\n")
    have = body.split("\n") if body else []
    want = expected.removesuffix("\n").split("\n")
    have_set, want_set = set(have), set(want)
    found += [f"lacks the line: {line}" for line in want if line not in have_set]
    found += [
        f"holds a line the registry does not give: {line}"
        for line in have
        if line not in want_set
    ]
    if have != want and have_set == want_set:
        found.append("holds the same lines in another order, or a line twice")
    if not found:
        found.append("differs from the rendering of the registry")
    return [f"{path}: {difference}" for difference in found]


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog=COMMAND,
        description="Write or check the case-free extract of the verified call list.",
    )
    parser.add_argument("command", choices=("write", "check"))
    parser.add_argument(
        "--path", default=str(PATH), help="the extract (default: the shipped file)"
    )
    args = parser.parse_args(argv)
    path = Path(args.path)
    registry = load_registry()
    if args.command == "write":
        data = render(rows(registry)).encode("utf-8")
        if path.is_file() and path.read_bytes() == data:
            print(f"unchanged: {path}")
            return 0
        path.write_bytes(data)
        differences = check(path, registry)
        if not differences:
            print(f"written: {path} ({len(rows(registry))} rows)")
            return 0
    else:
        differences = check(path, registry)
        if not differences:
            print(f"current: {path}")
            return 0
    print("\n".join(differences))
    print(f"stale: run {COMMAND} write")
    return 1


if __name__ == "__main__":
    sys.exit(main())
