"""The self-check of the converter: plain Python, everything in memory. It writes no file
and starts nothing, so it may run while a marker of a HYSYS run stands.

``python -m sketch2sim.optim.case_sheet self-check`` prints one line per failed check,
``{"code": "self_check", "where": <the check's name>}``, and ends with exit 0 when every
check passes, 5 otherwise. The checks: the catalogue's own form; its closed lists against
the loaders' lists; its key lists against the loaders' keys; the made-up examples use every
key; the empty workbook passes ``check``; the examples go through the workbook and back
unchanged; what comes back passes the loaders' checks that run in memory; an empty
source-line cell is filled as ``to-json --source-sheet`` fills it; and a refusal never
names a value.
"""

from __future__ import annotations

import json
import typing
from collections.abc import Callable, Iterable, Mapping
from typing import Any

from .. import design_basis as _basis
from ..spec_loop import answers as _answers
from . import catalogue as cat
from . import commands, examples
from .compare import compare_content
from .convert import ABSENT, to_tables
from .tables import Problem
from .writer import build_workbook, dropdown_rule, workbook_bytes

__all__ = ["CHECKS", "run"]


def _choices(sheet: str, column: str) -> tuple[str, ...]:
    return cat.sheet(sheet).column(column).choices


def _literal(model: Any, name: str) -> tuple[Any, ...]:
    return typing.get_args(model.model_fields[name].annotation)


def _catalogue() -> bool:
    names = [s.name for s in cat.SHEETS]
    if len(names) != len(set(names)) or set(names) != set(cat.ANSWER_SHEETS) | set(cat.REACTION_SHEETS):
        return False
    for sheet in cat.SHEETS:
        if len(sheet.names) != len(set(sheet.names)):
            return False
        flags = [column.audit for column in sheet.columns]
        if flags != sorted(flags):
            # an audit column stands at the right of its table
            return False
        for column in sheet.columns:
            if column.kind not in cat.KINDS:
                return False
            if column.choices:
                dropdown_rule(column.choices)
    return True


def _lists() -> bool:
    entry_lists = {
        "quantity": _answers.SPEC_QUANTITIES, "kind": _answers.PLACE_KINDS, "role": _answers.ROLES,
        "port": _answers.PORTS, "part": _answers.PARTS, "basis": _answers.BASES,
        "pressure_basis": _answers.PRESSURE_BASES, "stage_basis": _answers.STAGE_BASES,
        "source": _answers.SOURCES,
    }
    units = {u for q in _answers.SPEC_QUANTITIES for u in _answers.UNITS[q] if u}
    for sheet in ("values", "answers_to_questions"):
        for column, expected in entry_lists.items():
            if tuple(_choices(sheet, column)) != tuple(expected):
                return False
        if set(_choices(sheet, "unit")) != units:
            return False
    for sheet, column in (("case", "package_source"), ("components", "source"), ("product", "purity_source")):
        if tuple(_choices(sheet, column)) != tuple(_answers.SOURCES):
            return False
    pairs = (
        (("case", "status"), _answers.STATUSES),
        (("answers_to_questions", "answer"), (_answers.NOT_GIVEN,)),
        (("reactions", "type"), _literal(_basis.Reaction, "type")),
        (("reactions", "regime"), _literal(_basis.Kinetics, "regime")),
        (("reactions", "rate_basis"), _literal(_basis.Kinetics, "rate_basis")),
        (("parameter_sets", "role"), _literal(_basis.ParameterSet, "role")),
        (("limits", "port"), _answers.PORTS),
        (("limits", "pressure_basis"), _answers.PRESSURE_BASES),
    )
    if any(tuple(_choices(*place)) != tuple(expected) for place, expected in pairs):
        return False
    limit_units = {u for q in cat.LIMIT_QUANTITIES for u in _answers.UNITS[q] if u}
    return set(_choices("limits", "unit")) == limit_units


def _keys() -> bool:
    entry_keys = getattr(_answers, "_ENTRY_KEYS", None)
    top_keys = getattr(_answers, "_TOP_KEYS", None)
    compared = getattr(_answers, "_COMPARED", None)
    return (
        entry_keys is not None and set(cat.ENTRY_KEYS) == set(entry_keys)
        and top_keys is not None and set(cat.ANSWERS_KEYS) == set(top_keys)
        and compared is not None and tuple(commands.COMPARED) == tuple(compared)
        and cat.REACTION_KEYS == tuple(_basis.Reaction.model_fields)
        and cat.KINETICS_KEYS == tuple(_basis.Kinetics.model_fields)
    )


def _union(objects: Iterable[Any]) -> set[str]:
    keys: set[str] = set()
    for obj in objects:
        if isinstance(obj, Mapping):
            keys |= set(obj)
    return keys


def _coverage() -> bool:
    sheet = examples.answers_full()
    entries = [entry for _, entry in _answers.iter_entries(sheet)]
    reactions = examples.reactions_full()
    records = reactions["reactions"]
    kinetics = [r["kinetics"] for r in records if "kinetics" in r]
    sets = [s for k in kinetics for s in k["parameter_sets"]]
    ranges = [s["fitted_range"] for s in sets if isinstance(s["fitted_range"], Mapping)]
    found = {
        cat.ANSWERS_KEYS: set(sheet),
        cat.ENTRY_KEYS: _union(entries),
        cat.LOCATION_KEYS: _union(e.get("location") for e in entries),
        cat.PRODUCT_KEYS: set(sheet["product"]),
        cat.COLUMN_KEYS: _union(sheet["columns"]),
        cat.QUESTION_KEYS: _union(sheet["answers_to_questions"]),
        cat.REACTIONS_KEYS: set(reactions),
        cat.REACTION_KEYS: _union(records),
        cat.KINETICS_KEYS: _union(kinetics),
        cat.REACTOR_KEYS: _union(k["reactor"] for k in kinetics),
        cat.SET_KEYS: _union(sets),
        cat.CONSTANT_KEYS: _union(c for s in sets for c in s["constants"].values()),
        cat.RANGE_KEYS: _union(ranges),
        cat.BOUNDS_KEYS: _union(r.get(slot) for r in ranges for slot in cat.OWN_RANGE_SLOTS),
        cat.OTHER_BOUNDS_KEYS: _union(o for r in ranges for o in r.get("other", ())),
        cat.CONVERSION_KEYS: _union(r.get("conversion") for r in records),
        cat.LIMIT_KEYS: _union(reactions["limits"]),
        cat.LIMIT_LOCATION_KEYS: _union(limit["location"] for limit in reactions["limits"]),
    }
    return all(set(keys) == used for keys, used in found.items())


def _template() -> bool:
    built, problems = commands.read_back(workbook_bytes(build_workbook()))
    return built is not None and not problems


def _pairs() -> tuple[tuple[Any, Any], ...]:
    return ((examples.answers_example(), ABSENT), (examples.answers_full(), examples.reactions_full()))


def _round_trips() -> bool:
    for answers, reactions in _pairs():
        data, out, kinds, code = commands.hold(answers, reactions)
        if data is None or code != commands.OK or out or kinds:
            return False
    return True


def _loaders() -> bool:
    for answers, reactions in _pairs():
        data, _, _, code = commands.hold(answers, reactions)
        if data is None or code != commands.OK:
            return False
        built, problems = commands.read_back(data)
        if built is None or problems or _answers.check_answers(built.answers):
            return False
        if reactions is not ABSENT:
            for reaction in built.reactions["reactions"]:
                _basis.Reaction.model_validate(reaction)
    return True


def _fill() -> bool:
    original = examples.answers_example()
    tables, problems = to_tables(original)
    if problems:
        return False
    for table in tables.values():
        for _, row in table.rows:
            for column in [c for c in row if c.endswith("source_ref")]:
                del row[column]
    built, problems = commands.read_back(workbook_bytes(build_workbook(tables)))
    if built is None or problems:
        return False
    filled, problems = commands.fill_source_refs(built, examples.source_sheet())
    wanted = [e["id"] for _, e in _answers.iter_entries(original) if e.get("source") in ("drawing", "answer")]
    out, kinds = compare_content(original, built.answers, "answers")
    return not problems and not out and not kinds and sorted(filled) == sorted(wanted)


_MARK = "Zq-marker-7731"


def _messages() -> bool:
    answers = examples.answers_example()
    answers[_MARK] = _MARK
    answers["values"][0]["value"] = _MARK
    answers["components"][0]["id"] = 7731.5
    lines = [p.line() for p in to_tables(answers)[1]]
    tables, _ = to_tables(examples.answers_example())
    rows = tables["values"].rows
    rows[0][1]["value"] = _MARK
    rows[1][1]["label"] = 7731.25
    data = workbook_bytes(build_workbook(tables))
    built, problems = commands.read_back(data)
    lines += [p.line() for p in problems]
    text = json.dumps(lines)
    return len(lines) >= 3 and _MARK not in text and "7731" not in text


CHECKS: tuple[tuple[str, Callable[[], bool]], ...] = (
    ("catalogue", _catalogue),
    ("lists", _lists),
    ("keys", _keys),
    ("coverage", _coverage),
    ("template", _template),
    ("round_trips", _round_trips),
    ("loaders", _loaders),
    ("fill", _fill),
    ("messages", _messages),
)


def run() -> tuple[int, list[dict[str, str]]]:
    """Run every check; the exit code and one line per failed check."""
    lines = []
    for name, check in CHECKS:
        try:
            passed = check()
        except Exception:  # noqa: BLE001 - a failed check is named, never shown
            passed = False
        if not passed:
            lines.append(Problem("self_check", where=name).line())
    return (commands.INTERNAL if lines else commands.OK), lines
