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
tables and through the writer and the reader, a refusal that never names a value, the
made-up source and drawing record through the source workbook and back unchanged (as
``source-from-json`` makes and reads it in memory), each fault of the source workbook's
structure and cells refused by the strict reader at its cell, the source workbook's panes,
filters and note boxes beside the case workbook's kept ones, and what the strict reader takes
(a flag typed TRUE, a list's rows in another order with their positions, an empty sheet
not_given).
"""

from __future__ import annotations

import io
import json
import typing
from collections.abc import Callable, Iterable, Mapping
from typing import Any

import openpyxl
from openpyxl.utils import get_column_letter

from .. import design_basis as _basis
from ..spec_loop import answers as _answers
from . import catalogue as cat
from . import commands, examples, source_convert
from .compare import compare_content
from .convert import ABSENT, to_tables
from .reader import read_workbook
from .tables import Problem, Table, check_cells, make_table
from .writer import (
    NOTE_HEIGHT,
    NOTE_WIDTH,
    build_workbook,
    dropdown_rule,
    note_height,
    workbook_bytes,
)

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


def _source_round_trip() -> bool:
    """The fuller made-up source sheet and its drawing record through the source workbook,
    made and read back in memory as ``source-from-json`` does: every key, every shape of a
    value, both flags and the image's two cells come back exactly, in the format's order."""
    source = examples.source_full()
    drawing = examples.drawing_example(source)
    data, out, kinds, code = commands.source_hold(source, drawing)
    if data is None or code != commands.OK or out or kinds:
        return False
    built, problems = commands.read_source_back(data)
    return (
        built is not None
        and not problems
        and commands.dump(built.source) == commands.dump(source)
        and built.image == drawing["images"]
    )


def _copy(tables: Mapping[str, Table]) -> dict[str, Table]:
    return {name: Table(t.sheet, dict(t.letters), [(n, dict(row)) for n, row in t.rows]) for name, t in tables.items()}


def _row(table: Table, text: str, column: str = "id") -> tuple[int, dict[str, Any]]:
    """The first row of ``table`` whose cell ``column`` holds ``text``."""
    return next((number, row) for number, row in table.rows if row.get(column) == text)


def _faults() -> list[Callable[[dict[str, Table]], tuple[str, str, str]]]:
    """Each fault of the source workbook's structure, made in a copy of the made-up source's
    tables: the code, the sheet and the cell that the reader must name."""

    def two_values(t: dict[str, Table]) -> tuple[str, str, str]:
        number, row = _row(t["lines"], "p01")
        row["value_text"] = _MARK
        return "two_values", "lines", t["lines"].cell(number, "value_text")

    def no_value(t: dict[str, Table]) -> tuple[str, str, str]:
        number, row = _row(t["lines"], "p01")
        del row["value"]
        return "empty", "lines", t["lines"].cell(number, "value")

    def parts_of_a_value(t: dict[str, Table]) -> tuple[str, str, str]:
        number, row = _row(t["parts"], "p02", "line_id")
        row["line_id"] = "p01"
        return "two_values", "parts", t["parts"].cell(number, "line_id")

    def parts_of_no_line(t: dict[str, Table]) -> tuple[str, str, str]:
        number, row = _row(t["parts"], "p02", "line_id")
        row["line_id"] = _MARK
        return "reference", "parts", t["parts"].cell(number, "line_id")

    def converted_from_no_line(t: dict[str, Table]) -> tuple[str, str, str]:
        number, row = _row(t["lines"], "p14")
        row["converted_from"] = _MARK
        return "reference", "lines", t["lines"].cell(number, "converted_from")

    def id_twice(t: dict[str, Table]) -> tuple[str, str, str]:
        number, row = _row(t["lines"], "p03")
        row["id"] = "p01"
        return "duplicate", "lines", t["lines"].cell(number, "id")

    def no_id(t: dict[str, Table]) -> tuple[str, str, str]:
        number, row = _row(t["lines"], "p03")
        del row["id"]
        return "empty", "lines", t["lines"].cell(number, "id")

    def position(t: dict[str, Table]) -> tuple[str, str, str]:
        # a list of three elements has no position 4
        number, row = [(n, r) for n, r in t["parts"].rows if r["line_id"] == "p17"][1]
        row["position"] = 4
        return "position", "parts", t["parts"].cell(number, "position")

    def position_twice(t: dict[str, Table]) -> tuple[str, str, str]:
        number, row = [(n, r) for n, r in t["parts"].rows if r["line_id"] == "p17"][1]
        row["position"] = 1
        return "duplicate", "parts", t["parts"].cell(number, "position")

    def name_listed_and_not(t: dict[str, Table]) -> tuple[str, str, str]:
        # the second element of a named list loses its position
        number, row = [(n, r) for n, r in t["parts"].rows if r["line_id"] == "p16"][1]
        del row["position"]
        return "empty", "parts", t["parts"].cell(number, "position")

    def part_without_value(t: dict[str, Table]) -> tuple[str, str, str]:
        number, row = [(n, r) for n, r in t["parts"].rows if r["line_id"] == "p16"][2]
        del row["value"]
        return "empty", "parts", t["parts"].cell(number, "value")

    def half_named(t: dict[str, Table]) -> tuple[str, str, str]:
        number, row = _row(t["parts"], "p02", "line_id")
        del row["key"]
        return "empty", "parts", t["parts"].cell(number, "key")

    def number_as_text(t: dict[str, Table]) -> tuple[str, str, str]:
        number, row = _row(t["lines"], "p10")
        row["value_text"] = "1e3"
        return "number_like", "lines", t["lines"].cell(number, "value_text")

    def unit_with_a_space(t: dict[str, Table]) -> tuple[str, str, str]:
        number, row = _row(t["lines"], "p01")
        row["unit"] += " "
        return "spaces", "lines", t["lines"].cell(number, "unit")

    def flag_number(t: dict[str, Table]) -> tuple[str, str, str]:
        number, row = _row(t["lines"], "p15")
        row["value_added_in_copy"] = 1
        return "not_in_list", "lines", t["lines"].cell(number, "value_added_in_copy")

    def flag_word(t: dict[str, Table]) -> tuple[str, str, str]:
        number, row = _row(t["lines"], "p15")
        row["value_added_in_copy"] = "yes"
        return "not_in_list", "lines", t["lines"].cell(number, "value_added_in_copy")

    def text_value(t: dict[str, Table]) -> tuple[str, str, str]:
        number, row = _row(t["lines"], "p01")
        row["value"] = _MARK
        return "not_number", "lines", t["lines"].cell(number, "value")

    def float_text(t: dict[str, Table]) -> tuple[str, str, str]:
        # a text that only float reads as a number
        number, row = _row(t["lines"], "p10")
        row["value_text"] = "nan"
        return "number_like", "lines", t["lines"].cell(number, "value_text")

    def part_two_values(t: dict[str, Table]) -> tuple[str, str, str]:
        number, row = next((n, r) for n, r in t["parts"].rows if "value" in r)
        row["value_text"] = _MARK
        return "two_values", "parts", t["parts"].cell(number, "value_text")

    def key_twice(t: dict[str, Table]) -> tuple[str, str, str]:
        # p02 is an object of three named values, none of them a list
        rows = [(n, r) for n, r in t["parts"].rows if r["line_id"] == "p02"]
        number, row = rows[1]
        row["key"] = rows[0][1]["key"]
        return "duplicate", "parts", t["parts"].cell(number, "key")

    def two_targets(t: dict[str, Table]) -> tuple[str, str, str]:
        # p09 is the production target; a later line of that class is named at its class cell
        number, row = _row(t["lines"], "p12")
        row["class"] = cat.TARGET_CLASS
        return "duplicate", "lines", t["lines"].cell(number, "class")

    def no_case(t: dict[str, Table]) -> tuple[str, str, str]:
        number, row = t["source"].rows[0]
        del row["case"]
        return "empty", "source", t["source"].cell(number, "case")

    def second_source_row(t: dict[str, Table]) -> tuple[str, str, str]:
        t["source"].rows.append((3, {"case": _MARK}))
        return "outside_table", "source", t["source"].cell(3, "case")

    return [two_values, no_value, text_value, parts_of_a_value, parts_of_no_line, converted_from_no_line, id_twice,
            no_id, two_targets, position, position_twice, name_listed_and_not, part_without_value,
            part_two_values, half_named, key_twice, number_as_text, float_text, unit_with_a_space, flag_number,
            flag_word, no_case, second_source_row]


def _source_reader() -> bool:
    """The strict reader names each fault of the structure at its cell, once, and no value."""
    source = examples.source_full()
    tables, problems = source_convert.to_tables(source, examples.drawing_example(source))
    if problems or check_cells(tables) or source_convert.from_tables(tables).problems:
        return False
    lines = []
    for fault in _faults():
        copied = _copy(tables)
        expected = fault(copied)
        found = check_cells(copied) + source_convert.from_tables(copied).problems
        # one fault, one problem, at its cell
        if [(p.code, p.sheet, p.cell) for p in found] != [expected]:
            return False
        lines += [p.line() for p in found]
    text = json.dumps(lines)
    return _MARK not in text and "7731" not in text


def _source_handling() -> bool:
    """The handling of the source workbook (amendment 231, 231.10: the one message on the
    layout, C): the panes of sheet lines frozen at E2 and of the others at A2; an auto filter on
    lines, parts and not_given from A1 to the last column and the last row written (row 1 when
    the sheet is empty), none on sheet source; note boxes of 320 px that grow with their notes
    from 60 px. The case workbook keeps its panes at A2, no filter and note boxes of 60 px."""
    source = examples.source_full()
    tables, problems = source_convert.to_tables(source, examples.drawing_example(source))
    if problems:
        return False
    for given in (tables, None):
        book = openpyxl.load_workbook(io.BytesIO(workbook_bytes(build_workbook(given, cat.SOURCE_SHEETS))))
        for sheet in cat.SOURCE_SHEETS:
            ws = book[sheet.name]
            last = max((number for number, _ in tables[sheet.name].rows), default=1) if given else 1
            ref = f"A1:{get_column_letter(len(sheet.columns))}{last}"
            if ws.freeze_panes != ("E2" if sheet.name == "lines" else "A2"):
                return False
            if ws.auto_filter.ref != (None if sheet.name == "source" else ref):
                return False
    case = openpyxl.load_workbook(io.BytesIO(workbook_bytes(build_workbook())))
    if any(ws.freeze_panes != "A2" or ws.auto_filter.ref is not None for ws in case.worksheets):
        return False
    made = build_workbook(sheets=cat.SOURCE_SHEETS)
    boxes = [
        (made[sheet.name].cell(1, index).comment, column.note)
        for sheet in cat.SOURCE_SHEETS
        for index, column in enumerate(sheet.columns, 1)
    ]
    case_boxes = [cell.comment for ws in build_workbook().worksheets for cell in ws[1]]
    return (
        all(box.width == NOTE_WIDTH and box.height == note_height(note, True) >= NOTE_HEIGHT for box, note in boxes)
        and any(box.height > NOTE_HEIGHT for box, _ in boxes)
        and all(box.width == NOTE_WIDTH and box.height == NOTE_HEIGHT for box in case_boxes)
        and [note_height("x" * n, True) for n in (150, 151, 195, 196)] == [60, 75, 75, 90]
    )


def _source_takes() -> bool:
    """What the strict reader takes (amendment 231, 231.9, B): the flag typed as a real TRUE
    or FALSE or as its word in any case of letters, read as the boolean; the rows of a list in
    another order with their positions, and the rows of a named list apart, read as the same
    value; an empty sheet not_given, read as an empty list."""
    source = examples.source_full()
    drawing = examples.drawing_example(source)
    tables, problems = source_convert.to_tables(source, drawing)
    if problems:
        return False
    expected = commands.dump(source)

    def back(t: Mapping[str, Table]) -> bytes | None:
        built = source_convert.from_tables(t)
        return None if check_cells(t) or built.problems else commands.dump(built.source)

    for true, false in ((True, False), ("TRUE", "FALSE"), ("True", "fAlSe")):
        copied = _copy(tables)
        _row(copied["lines"], "p15")[1]["value_added_in_copy"] = true
        _row(copied["lines"], "p17")[1]["value_added_in_copy"] = false
        if back(copied) != expected:
            return False
    copied = _copy(tables)
    rows = copied["parts"].rows
    # the rows of each list reversed and the rows of the named list set apart, each keeping its position
    p16 = [row for _, row in rows if row["line_id"] == "p16"]
    p17 = [row for _, row in rows if row["line_id"] == "p17"]
    others = [row for _, row in rows if row["line_id"] not in ("p16", "p17")]
    order = [p16[1], *p17[::-1], p16[2], p16[3], *others, p16[0]]
    copied["parts"].rows = [(number, row) for number, row in enumerate(order, 2)]
    if back(copied) != expected:
        return False
    empty = examples.source_full()
    empty["not_given"] = []
    tables_e, problems_e = source_convert.to_tables(empty, examples.drawing_example(empty))
    built = source_convert.from_tables(tables_e)
    return not problems_e and not tables_e["not_given"].rows and built.source["not_given"] == [] and not built.problems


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
    ("source_round_trip", _source_round_trip),
    ("source_reader", _source_reader),
    ("source_handling", _source_handling),
    ("source_takes", _source_takes),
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
