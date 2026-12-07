"""The self-check of the converter: plain Python, everything in memory. It writes no file
and starts nothing, so it may run while a marker of a HYSYS run stands.

``python -m sketch2sim.optim.case_sheet self-check`` prints one line per failed check,
``{"code": "self_check", "where": <the check's name>}``, and ends with exit 0 when every
check passes, 5 otherwise. The checks: the catalogue's own form; its closed lists against
the loaders' lists; its key lists against the loaders' keys; the made-up examples use every
key; the empty workbook passes ``check``; the examples go through the workbook and back
unchanged; what comes back passes the loaders' checks that run in memory; an empty
source-line cell is filled as ``to-json --source-sheet`` fills it; the pin
``source_sheet_sha256`` is checked where it is typed and filled where it is empty, as
``to-json --source-sheet`` does both, a file that is not a source sheet fills no pin, and
without a source file an empty pin stays a refusal of the loader; and a refusal never names
a value. The same for the source workbook (``source_*``): its catalogue's form, its lists
against the loader's, the word of a line's reading against the loader's check 2, the
made-up source's keys and shapes, its empty template read back, the made-up source in its
tables and through the writer and the reader, and a refusal that never names a value.
"""

from __future__ import annotations

import json
import typing
from collections.abc import Callable, Iterable, Mapping
from typing import Any

from .. import design_basis as _basis
from ..spec_loop import answers as _answers
from . import catalogue as cat
from . import commands, examples, source_convert
from .compare import compare_content
from .convert import ABSENT, to_tables
from .reader import read_workbook
from .tables import Problem, check_cells, make_table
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


def _pin() -> bool:
    """Both ways of the pin, as ``to-json --source-sheet`` takes them: a typed pin is checked
    and kept, and one that differs is refused at its cell with nothing changed; an empty pin
    (``from-json --empty-pin``) is filled at its place of the key order, so that the file
    comes back byte for byte; a file that is not a source sheet fills no pin; without a
    source file an empty pin stays a refusal of the loader."""
    original = examples.answers_example()
    sha = original[commands.PIN]
    data, out, kinds, code = commands.hold(original, ABSENT)
    if data is None or code != commands.OK:
        return False
    typed, problems = commands.read_back(data)
    if typed is None or problems or commands.apply_pin(typed, sha) != ("typed", None):
        return False
    pin, problem = commands.apply_pin(typed, "0" * 64)
    if pin is not None or problem is None or problem.code != "source_sheet":
        return False
    # the cell by the catalogue's column order, not by the reader's own map of the header
    cell = make_table(cat.sheet("case"), ()).cell(2, commands.PIN)
    if (problem.sheet, problem.cell) != ("case", cell) or typed.answers[commands.PIN] != sha:
        return False
    data, out, kinds, code = commands.hold(commands.without_pin(original), ABSENT)
    if data is None or code != commands.OK or out or kinds:
        return False
    empty, problems = commands.read_back(data)
    if empty is None or problems or commands.PIN in empty.answers:
        return False
    refused = [_answers.problem_where(text) for _, text in _answers.check_answers(empty.answers)]
    if commands.PIN not in refused:
        return False
    if commands.apply_pin(empty, sha) != ("filled", None):
        return False
    # the source format's check that a file must pass before it fills a pin
    if commands._source_problems(examples.source_sheet()) or not commands._source_problems(original):
        return False
    return commands.dump(empty.answers) == commands.dump(original)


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


# -- the source workbook --------------------------------------------------------------------

_SOURCE_SHEET_NAMES = ("source", "lines", "parts", "not_given")


def _source_catalogue() -> bool:
    if tuple(s.name for s in cat.SOURCE_SHEETS) != _SOURCE_SHEET_NAMES:
        return False
    for sheet in cat.SOURCE_SHEETS:
        if len(sheet.names) != len(set(sheet.names)):
            return False
        flags = [column.audit for column in sheet.columns]
        if flags != sorted(flags):
            # an audit column stands at the right of its table
            return False
        for column in sheet.columns:
            if column.kind not in (cat.TEXT, cat.WORD, cat.NUMBER, cat.COUNT):
                return False
            if (column.kind == cat.WORD) != bool(column.choices):
                return False
            if column.choices:
                dropdown_rule(column.choices)
    return cat.source_sheet("source").single and not any(
        cat.source_sheet(name).single for name in _SOURCE_SHEET_NAMES[1:]
    )


def _source_lists() -> bool:
    place = {"kind": _answers.PLACE_KINDS, "role": _answers.ROLES, "port": _answers.PORTS, "part": _answers.PARTS}
    pairs = [((sheet, column), expected) for sheet in ("lines", "not_given") for column, expected in place.items()]
    pairs += [
        (("lines", "quantity"), _answers.QUANTITIES),
        (("not_given", "quantity"), _answers.QUANTITIES),
        (("lines", "class"), _answers.SOURCE_CLASSES),
        (("lines", "basis"), _answers.BASES),
        (("lines", "pressure_basis"), _answers.PRESSURE_BASES),
        (("lines", "reading"), cat.READINGS),
        (("lines", "value_added_in_copy"), (cat.TRUE_WORD, cat.FALSE_WORD)),
    ]
    return cat.SOURCE_FORMAT == _answers.SOURCE_FORMAT_ID and all(
        tuple(cat.source_sheet(sheet).column(column).choices) == tuple(expected)
        for (sheet, column), expected in pairs
    )


def _source_readings() -> bool:
    """Each word of the reading list is the loader's word for the user's reading: a drawing
    entry that names a line marked with it fails the loader's check 2, and passes it when the
    line has no reading."""
    answers = examples.answers_example()
    sha = answers["source_sheet_sha256"]
    drawn = [entry for _, entry in _answers.iter_entries(answers) if entry.get("source") == "drawing"]
    if not drawn:
        return False
    ref = drawn[0]["source_ref"]

    def flagged(word: Any) -> bool:
        source = examples.source_sheet()
        for line in source["values"]:
            if line.get("id") == ref and word is not ABSENT:
                line["reading"] = word
        return any(
            text.startswith("check 2: ") and "the user's reading" in text
            for text in _answers.check_against_source(answers, source, sha)
        )

    return bool(cat.READINGS) and not flagged(ABSENT) and all(flagged(word) for word in cat.READINGS)


def _shapes(value: Any) -> set[str]:
    """The shapes of a line's value that the source workbook holds, as names."""
    if isinstance(value, Mapping):
        found = {"object"}
        for part in value.values():
            found |= {"object_list"} if isinstance(part, list) else set()
            found |= {"text_part"} if isinstance(part, str) else set()
        return found
    if isinstance(value, list):
        return {"list"} | ({"text_part"} if any(isinstance(x, str) for x in value) else set())
    return {"text"} if isinstance(value, str) else {"number"}


def _source_coverage() -> bool:
    source = examples.source_full()
    drawing = examples.drawing_example(source)
    lines = source["values"]
    places = [line["place"] for line in lines] + [item["place"] for item in source["not_given"]]
    found = {
        cat.SOURCE_KEYS: set(source),
        cat.LINE_KEYS: _union(lines),
        cat.PLACE_KEYS: _union(places),
        cat.NOT_GIVEN_KEYS: _union(source["not_given"]),
        cat.DRAWING_KEYS: set(drawing),
        cat.FILE_KEYS: set(drawing["images"]) | set(drawing["source_sheet"]),
    }
    shapes = set().union(*(_shapes(line["value"]) for line in lines))
    flags = {line["value_added_in_copy"] for line in lines if "value_added_in_copy" in line}
    return (
        all(set(keys) == used for keys, used in found.items())
        and shapes == {"number", "text", "object", "object_list", "list", "text_part"}
        and flags == {True, False}
        and not _answers.check_source(source)
    )


def _source_template() -> bool:
    tables, problems = read_workbook(workbook_bytes(build_workbook(sheets=cat.SOURCE_SHEETS)), cat.SOURCE_SHEETS)
    return set(tables) == set(_SOURCE_SHEET_NAMES) and not problems and not check_cells(tables)


def _source_tables() -> bool:
    source = examples.source_full()
    tables, problems = source_convert.to_tables(source, examples.drawing_example(source))
    parts = 0
    for line in source["values"]:
        value = line["value"]
        if isinstance(value, list):
            parts += len(value)
        elif isinstance(value, Mapping):
            parts += sum(len(part) if isinstance(part, list) else 1 for part in value.values())
    written, read = read_workbook(workbook_bytes(build_workbook(tables, cat.SOURCE_SHEETS)), cat.SOURCE_SHEETS)
    return (
        not problems
        and not read
        and len(tables["source"].rows) == 1
        and len(tables["lines"].rows) == len(source["values"])
        and len(tables["parts"].rows) == parts
        and len(tables["not_given"].rows) == len(source["not_given"])
        and all(
            [row for _, row in written[name].rows] == [row for _, row in tables[name].rows]
            for name in _SOURCE_SHEET_NAMES
        )
    )


def _source_messages() -> bool:
    source = examples.source_full()
    source[_MARK] = _MARK
    source["values"][0]["value"] = None
    source["values"][1]["value"] = {_MARK: {"7731": 7731.5}}
    source["values"][3][_MARK] = _MARK
    source["values"][4]["value"] = "_x7731_"
    drawing = examples.drawing_example()
    drawing["case"] = _MARK
    lines = [p.line() for p in source_convert.to_tables(source, drawing)[1]]
    # the cells' own rules, which run only where the structure holds: a number in a text
    # cell, a word outside its list, a name with a space at its end
    cells = examples.source_full()
    cells["values"][0]["quantity"] = 7731.5
    cells["values"][0]["class"] = _MARK
    cells["values"][2]["unit"] = 7731.25
    cells["values"][3]["id"] = _MARK + " "
    found = [p.line() for p in source_convert.to_tables(cells, examples.drawing_example(cells))[1]]
    text = json.dumps(lines + found)
    return len(lines) >= 6 and len(found) >= 4 and _MARK not in text and "7731" not in text


CHECKS: tuple[tuple[str, Callable[[], bool]], ...] = (
    ("catalogue", _catalogue),
    ("lists", _lists),
    ("keys", _keys),
    ("coverage", _coverage),
    ("template", _template),
    ("round_trips", _round_trips),
    ("loaders", _loaders),
    ("fill", _fill),
    ("pin", _pin),
    ("messages", _messages),
    ("source_catalogue", _source_catalogue),
    ("source_lists", _source_lists),
    ("source_readings", _source_readings),
    ("source_coverage", _source_coverage),
    ("source_template", _source_template),
    ("source_tables", _source_tables),
    ("source_messages", _source_messages),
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
