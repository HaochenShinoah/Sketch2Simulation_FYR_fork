"""The table "values by origin" of a chain run (sprint stream P-S1, task 2; STRUCTURE.md
sections 4.5, 4.8 and 7).

Run from the repository with
``python -m tools.paper.values_by_origin RUN_FOLDER [--out DIR]`` (or by its path).

It reads the chain run folder's hand-over note ``base/handover.json`` (``values``,
``origin_counts``, ``chain.write_log_sha256``), the acceptance record that the base folder
carries (``base/acceptance.json``; else the newest ``accept/<run_id>/acceptance.json`` that
reads ``accepted`` true), and the door's write log ``loop/<run_id>/write_log.jsonl`` of the
build run that the acceptance record names (``inputs.build_run_id``). It checks:

1. the write log hashes to ``chain.write_log_sha256`` (and to the acceptance record's
   ``inputs.write_log_sha256`` when that is given);
2. for each (``object_kind``, ``object_name``, ``member``), the last write-log line with
   ``ok`` and ``read_back_ok`` true equals the entry of ``values`` (value, unit, source,
   ref), and every such key of the write log has its entry, and no other; an entry of
   ``values`` that is not an object fails this check;
3. ``origin_counts`` equals the counts of ``values``;
4. every ``source`` is on the closed list of STRUCTURE.md section 7.

It prints one table per origin, in the order of that list, with the list's "name in
tables", the count and each value with its ``ref``; the count of ``user_added`` is always
printed, also when it is 0. A value whose origin is not on the list is printed in a table
of its own and fails check 4. With ``--out DIR`` (outside the run folder) it also writes
``values_by_origin.md`` and ``values_by_origin.csv`` there. Exit codes: 0 every check
passes; 1 a check fails; 2 refused (a file is missing or cannot be read).
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

__all__ = ["ORIGINS", "Report", "check", "main", "markdown"]

ORIGINS: tuple[tuple[str, str], ...] = (
    ("answer", "user sheet"),
    ("drawing", "drawing label"),
    ("DEFAULT", "default table"),
    ("rule", "handbook or code rule"),
    ("llm", "agent estimate"),
    ("repair", "switch"),
    ("web", "saved web page"),
    ("user_added", "user answer added after a failure"),
)
"""The closed list of origins (STRUCTURE.md section 7): ``source`` and its name in tables."""
NAME_IN_TABLES = dict(ORIGINS)
KEY_FIELDS = ("object_kind", "object_name", "member")
VALUE_FIELDS = ("value", "unit", "source", "ref")
HANDOVER = Path("base") / "handover.json"
BASE_ACCEPTANCE = Path("base") / "acceptance.json"
CSV_COLUMNS = ("source", "name_in_tables", "object_kind", "object_name", "member", "value", "unit", "ref")


class Refused(Exception):
    """A file that is missing or cannot be read (exit 2)."""


@dataclass
class Report:
    run_folder: Path
    values: list[dict[str, Any]]
    checks: list[tuple[str, bool, list[str]]] = field(default_factory=list)
    build_run_id: str | None = None
    write_log: Path | None = None

    @property
    def passed(self) -> bool:
        return all(ok for _, ok, _ in self.checks)


def _json(path: Path) -> Any:
    if not path.is_file():
        raise Refused(f"{path} is missing")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise Refused(f"{path} cannot be read ({type(error).__name__})") from None


def _lines(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        raise Refused(f"{path} is missing")
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, ValueError) as error:
        raise Refused(f"{path} cannot be read ({type(error).__name__})") from None
    out = []
    for number, raw in enumerate(text.split("\n"), start=1):
        if not raw.strip():
            continue
        try:
            item = json.loads(raw)
        except ValueError:
            raise Refused(f"{path}, line {number}: not one JSON object") from None
        if not isinstance(item, dict):
            raise Refused(f"{path}, line {number}: not one JSON object")
        out.append(item)
    return out


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _acceptance(run: Path) -> Mapping[str, Any]:
    """The acceptance record of the base: the base folder's copy, else the newest accepted
    one under ``accept/`` (run ids begin with a UTC time stamp)."""
    if (run / BASE_ACCEPTANCE).is_file():
        return _json(run / BASE_ACCEPTANCE)
    root = run / "accept"
    for folder in sorted((d for d in root.iterdir() if d.is_dir()), reverse=True) if root.is_dir() else []:
        record = folder / "acceptance.json"
        if record.is_file():
            data = _json(record)
            if isinstance(data, Mapping) and data.get("accepted") is True:
                return data
    raise Refused(f"{run}: no acceptance record with accepted true (base/acceptance.json or accept/)")


def _key(entry: Mapping[str, Any]) -> tuple[str, str, str]:
    return tuple(str(entry.get(k)) for k in KEY_FIELDS)  # type: ignore[return-value]


def check(run_folder: str | Path) -> Report:
    """Read the run folder and make the four checks."""
    run = Path(run_folder)
    handover = _json(run / HANDOVER)
    if not isinstance(handover, Mapping) or not isinstance(handover.get("values"), list):
        raise Refused(f"{run / HANDOVER} holds no list 'values'")
    values = [v for v in handover["values"] if isinstance(v, Mapping)]
    not_objects = [i for i, v in enumerate(handover["values"]) if not isinstance(v, Mapping)]
    acceptance = _acceptance(run)
    inputs = acceptance.get("inputs") if isinstance(acceptance, Mapping) else None
    build = inputs.get("build_run_id") if isinstance(inputs, Mapping) else None
    if not isinstance(build, str) or not build:
        raise Refused("the acceptance record names no inputs.build_run_id")
    log_path = run / "loop" / build / "write_log.jsonl"
    log = _lines(log_path)
    report = Report(run, [dict(v) for v in values], build_run_id=build, write_log=log_path)

    # 1. the write log's hash
    digest = _sha256(log_path)
    chain = handover.get("chain") if isinstance(handover.get("chain"), Mapping) else {}
    problems = []
    if chain.get("write_log_sha256") != digest:
        problems.append(f"the write log hashes to {digest}, chain.write_log_sha256 is {chain.get('write_log_sha256')}")
    if isinstance(inputs, Mapping) and inputs.get("write_log_sha256") not in (None, digest):
        problems.append(f"the acceptance record's inputs.write_log_sha256 is {inputs.get('write_log_sha256')}")
    report.checks.append(("the write log hashes to its recorded SHA-256", not problems, problems))

    # 2. each value is the last good write of its key
    last: dict[tuple[str, str, str], Mapping[str, Any]] = {}
    for line in log:
        if line.get("ok") is True and line.get("read_back_ok") is True:
            last[_key(line)] = line
    problems = [f"values[{i}] is not an object" for i in not_objects]
    seen: set[tuple[str, str, str]] = set()
    for entry in values:
        key = _key(entry)
        if key in seen:
            problems.append(f"{'/'.join(key)}: two entries in values")
        seen.add(key)
        line = last.get(key)
        if line is None:
            problems.append(f"{'/'.join(key)}: no write-log line with ok and read_back_ok true")
            continue
        differ = [f for f in VALUE_FIELDS if line.get(f) != entry.get(f)]
        if differ:
            problems.append(f"{'/'.join(key)}: differs from its last good write in {', '.join(differ)}")
    for key in sorted(set(last) - seen):
        problems.append(f"{'/'.join(key)}: written and read back, but not in values")
    report.checks.append(("each value is the last good write of its object and member", not problems, problems))

    # 3. the counts by origin
    counts = Counter(str(v.get("source")) for v in values)
    stated = handover.get("origin_counts") if isinstance(handover.get("origin_counts"), Mapping) else {}
    stated = {str(k): v for k, v in stated.items() if v}
    actual = {k: v for k, v in counts.items() if v}
    problems = [] if stated == actual else [f"origin_counts {dict(sorted(stated.items()))}, the values give {dict(sorted(actual.items()))}"]
    report.checks.append(("origin_counts equals the counts of values", not problems, problems))

    # 4. every origin on the closed list
    unknown = sorted({str(v.get("source")) for v in values} - set(NAME_IN_TABLES))
    problems = [f"origin {u!r} is not on the closed list ({counts[u]} value(s))" for u in unknown]
    report.checks.append(("every origin is on the closed list of STRUCTURE.md section 7", not problems, problems))
    return report


def _cell(value: Any) -> str:
    if isinstance(value, (dict, list)):
        text = json.dumps(value, sort_keys=True)
    else:
        text = "" if value is None else str(value)
    return text.replace("|", "\\|").replace("\n", " ")


def markdown(report: Report) -> str:
    lines = [
        f"# Values by origin: {report.run_folder.name}",
        "",
        f"Build run `{report.build_run_id}`; {len(report.values)} values.",
        "",
        "| check | result | detail |",
        "|---|---|---|",
    ]
    for name, ok, problems in report.checks:
        lines.append(f"| {name} | {'PASS' if ok else 'FAIL'} | {_cell('; '.join(problems))} |")
    by_origin: dict[str, list[dict[str, Any]]] = {}
    for entry in report.values:
        by_origin.setdefault(str(entry.get("source")), []).append(entry)
    unknown = sorted(set(by_origin) - set(NAME_IN_TABLES))
    for source, name in ORIGINS:
        entries = by_origin.get(source, [])
        if not entries and source != "user_added":
            continue
        lines += ["", f"## {name} (`{source}`): {len(entries)}", ""]
        if entries:
            lines += ["| object | member | value | unit | ref |", "|---|---|---|---|---|"]
            for e in entries:
                lines.append(
                    f"| {_cell(e.get('object_kind'))} {_cell(e.get('object_name'))} | {_cell(e.get('member'))} | "
                    f"{_cell(e.get('value'))} | {_cell(e.get('unit'))} | {_cell(e.get('ref'))} |"
                )
    for source in unknown:
        entries = by_origin[source]
        lines += ["", f"## not on the closed list (`{_cell(source)}`): {len(entries)}", ""]
        lines += ["| object | member | value | unit | ref |", "|---|---|---|---|---|"]
        for e in entries:
            lines.append(
                f"| {_cell(e.get('object_kind'))} {_cell(e.get('object_name'))} | {_cell(e.get('member'))} | "
                f"{_cell(e.get('value'))} | {_cell(e.get('unit'))} | {_cell(e.get('ref'))} |"
            )
    return "\n".join(lines) + "\n"


def write_csv(path: Path, report: Report) -> None:
    order = {source: i for i, (source, _) in enumerate(ORIGINS)}
    rows = sorted(report.values, key=lambda e: (order.get(str(e.get("source")), len(order)), _key(e)))
    with open(path, "w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(CSV_COLUMNS)
        for e in rows:
            source = str(e.get("source"))
            writer.writerow(
                [
                    source,
                    NAME_IN_TABLES.get(source, "not on the closed list"),
                    *(e.get(k) for k in KEY_FIELDS),
                    json.dumps(e.get("value")) if isinstance(e.get("value"), (dict, list)) else e.get("value"),
                    e.get("unit"),
                    e.get("ref"),
                ]
            )


def _inside(path: Path, folder: Path) -> bool:
    try:
        path.resolve().relative_to(folder.resolve())
    except ValueError:
        return False
    return True


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tools.paper.values_by_origin",
        description='The table "values by origin" of a chain run folder, with its four checks.',
    )
    parser.add_argument("run_folder", type=Path)
    parser.add_argument("--out", type=Path, help="write values_by_origin.md and .csv here (outside the run folder)")
    args = parser.parse_args(argv)
    try:
        if args.out is not None and _inside(args.out, args.run_folder):
            raise Refused(f"the output folder {args.out} lies inside the run folder")
        report = check(args.run_folder)
    except Exception as error:  # noqa: BLE001 - every failure to read is exit 2
        kind = "" if isinstance(error, Refused) else f"{type(error).__name__}: "
        print(f"values by origin refused: {kind}{error}", file=sys.stderr)
        return 2
    text = markdown(report)
    sys.stdout.write(text)
    if args.out is not None:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "values_by_origin.md").write_text(text, encoding="utf-8")
        write_csv(args.out / "values_by_origin.csv", report)
    return 0 if report.passed else 1


if __name__ == "__main__":
    sys.exit(main())
