"""The conversion between the two JSON files and the tables of the case workbook.

:func:`to_tables` (the way of ``from-json``) puts every key of ``answers.json`` and
``reactions.json`` into its one cell. It refuses a key or a shape that the sheets cannot
hold, so that nothing is dropped: an unknown key, a null where an empty cell would mean an
absent key, an empty text, a list or a mapping where a cell belongs, a mapping keyed by
names that has no rows, and the like. Each refusal names the file and the key path; a
refusal of the tables' rules names the cell too.

:func:`from_tables` (the way of ``to-json``, ``check`` and ``compare``) builds the two
files from the tables, with the keys in the order of ``ANSWERS_FORMAT.md``,
``USER_SHEET.md`` 2.2 and ``design_basis.py``. A version, a stage count and a feed stage
are written as int. It names the cell of every reference that names no row, of every key
given twice, of every required cell that is empty, and of every row of a column's value
that no column names.
"""

from __future__ import annotations

import dataclasses
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any

from . import catalogue as cat
from .tables import (
    RULE_COLUMN_ROW,
    RULE_DEFAULT_VALUE,
    RULE_QUESTION,
    RULE_RANGE_NOTE,
    RULE_VERSION,
    Problem,
    Table,
    check_cells,
    is_number,
    is_whole,
    make_table,
    number_survives,
    text_problem,
)

__all__ = ["ABSENT", "Built", "from_tables", "text_problem", "to_tables"]


class _Absent:
    """The mark of an absent key (an empty cell)."""

    __slots__ = ()

    def __repr__(self) -> str:
        return "ABSENT"


ABSENT: Any = _Absent()

ANSWERS = "answers"
REACTIONS = "reactions"
COLUMN_QUANTITIES = frozenset(cat.COLUMN_QUANTITY.values())
"""The quantities whose entries a column holds (stage count, feed stage, condenser type)."""


def _at(where: str, key: str) -> str:
    return f"{where}.{key}" if where else key


def _name(where: str, key: Any, position: int) -> str:
    # a key of the formats by its name; any other key by its position only
    if isinstance(key, str) and key in cat.FORMAT_KEYS:
        return _at(where, key)
    return f"{where}[{position}]"


# -- from the JSON files to the tables -----------------------------------------------------


class _ToRows:
    def __init__(self) -> None:
        self.rows: dict[str, list[dict[str, Any]]] = {s.name: [] for s in cat.SHEETS}
        self.problems: list[Problem] = []
        self.case_row: dict[str, Any] = {}
        self.case: Any = ABSENT
        # the key path of each filled cell, by the row's identity; the rows that carry
        # marks are kept alive, so that no identity is used twice
        self.origin: dict[int, dict[str, tuple[str, str]]] = {}
        self._marked: list[dict[str, Any]] = []

    # helpers

    def bad(self, code: str, file: str, where: str, rule: str | None = None) -> None:
        self.problems.append(Problem(code, file=file, where=where or "file", rule=rule))

    def mark(self, row: dict[str, Any], column: str, file: str, where: str) -> None:
        """Note the key path that a cell holds, for a problem found in the tables."""
        if id(row) not in self.origin:
            self._marked.append(row)
        self.origin.setdefault(id(row), {})[column] = (file, where or "file")

    def move(self, cells: dict[str, Any], key: str, row: dict[str, Any], column: str) -> None:
        """Put a cell of an entry's cells into a row under another column, with its mark."""
        row[column] = cells[key]
        origin = self.origin.get(id(cells), {}).get(key)
        if origin is not None:
            self.mark(row, column, *origin)

    def keys(self, obj: Mapping[Any, Any], allowed: tuple[str, ...], file: str, where: str) -> None:
        for position, key in enumerate(obj):
            if key not in allowed:
                self.bad("unknown_key", file, _name(where, key, position))

    def put(self, row: dict[str, Any], column: str, value: Any, file: str, where: str) -> None:
        """Put a scalar of JSON into a cell, or refuse what a cell cannot hold."""
        if value is ABSENT:
            return
        if value is None:
            self.bad("null", file, where)
            return
        if isinstance(value, (dict, list)):
            self.bad("shape", file, where)
            return
        if isinstance(value, str):
            code = text_problem(value)
            if code:
                self.bad(code, file, where)
                return
        row[column] = value
        self.mark(row, column, file, where)

    def put_count(self, row: dict[str, Any], column: str, value: Any, file: str, where: str) -> None:
        if isinstance(value, float) and is_whole(value):
            value = int(value)
        self.put(row, column, value, file, where)

    def key_text(self, value: Any, file: str, where: str) -> bool:
        """A text that other rows name (an id, a reaction's name, a set's id)."""
        if not isinstance(value, str):
            self.bad("shape", file, where)
            return False
        code = text_problem(value)
        if code:
            self.bad(code, file, where)
            return False
        return True

    def case_location(self) -> dict[str, Any]:
        location: dict[str, Any] = {"kind": cat.CASE_KIND}
        if self.case is not ABSENT:
            location["label"] = self.case
        return location

    def value_cell(self, cells: dict[str, Any], entry: Mapping[str, Any], file: str, where: str,
                   kind: str, column: str = "value") -> None:
        """The value of an entry: a cell, or on a DEFAULT row an empty cell for null."""
        value = entry.get("value", ABSENT)
        default = entry.get("source") == cat.DEFAULT_SOURCE
        if value is None:
            if not default:
                self.bad("null", file, _at(where, "value"))
            return
        if value is ABSENT:
            if default:
                # an empty value cell on a DEFAULT row reads back as null
                self.bad("shape", file, _at(where, "value"), RULE_DEFAULT_VALUE)
            return
        if kind == cat.COUNT:
            self.put_count(cells, column, value, file, _at(where, "value"))
        else:
            self.put(cells, column, value, file, _at(where, "value"))

    # the answer sheet

    def answers(self, data: Any) -> None:
        f = ANSWERS
        if not isinstance(data, dict):
            self.bad("shape", f, "")
            return
        self.keys(data, cat.ANSWERS_KEYS, f, "")
        if data.get("format") != cat.ANSWERS_FORMAT:
            self.bad("format", f, "format")
        self.case = data.get("case", ABSENT)
        row = self.case_row
        self.put(row, "case", self.case, f, "case")
        self.put_count(row, "answers_version", data.get("version", ABSENT), f, "version")
        self.put(row, "status", data.get("status", ABSENT), f, "status")
        self.put(row, "source_sheet_sha256", data.get("source_sheet_sha256", ABSENT), f, "source_sheet_sha256")
        self.package(data.get("property_package", ABSENT))
        self.components(data.get("components", ABSENT))
        self.product(data.get("product", ABSENT))
        values = data.get("values", ABSENT)
        if not isinstance(values, list):
            self.bad("shape", f, "values")
        else:
            for i, entry in enumerate(values):
                where = f"values[{i}]"
                cells = self.entry(entry, f, where)
                if cells is not None:
                    self.rows["values"].append(cells)
        columns = data.get("columns", ABSENT)
        if not isinstance(columns, list):
            self.bad("shape", f, "columns")
        else:
            for i, column in enumerate(columns):
                self.column(column, f, f"columns[{i}]")
        questions = data.get("answers_to_questions", ABSENT)
        if questions is not ABSENT:
            if not isinstance(questions, list) or not questions:
                # an empty list reads back as no key
                self.bad("shape", f, "answers_to_questions")
            else:
                for i, item in enumerate(questions):
                    self.question(item, f, f"answers_to_questions[{i}]")

    def fixed_entry(self, entry: Any, file: str, where: str, *, quantity: str, location: Mapping[str, Any],
                    unit: str, basis: Any = ABSENT, kind: str) -> dict[str, Any] | None:
        """An entry whose quantity, location, unit (and basis) the sheet fixes: its cells
        are the value and the four audit cells (id, source, source_ref, rule)."""
        if not isinstance(entry, dict):
            self.bad("shape", file, where)
            return None
        allowed = ("id", "quantity", "location", "value", "unit", "source", "source_ref", "rule")
        if basis is not ABSENT:
            allowed += ("basis",)
        self.keys(entry, allowed, file, where)
        if entry.get("quantity", ABSENT) != quantity:
            self.bad("shape", file, _at(where, "quantity"))
        if entry.get("location", ABSENT) != location:
            self.bad("shape", file, _at(where, "location"))
        if entry.get("unit", ABSENT) != unit:
            self.bad("shape", file, _at(where, "unit"))
        if basis is not ABSENT and entry.get("basis", ABSENT) != basis:
            self.bad("shape", file, _at(where, "basis"))
        cells: dict[str, Any] = {}
        self.value_cell(cells, entry, file, where, kind)
        for key in ("id", "source", "source_ref", "rule"):
            self.put(cells, key, entry.get(key, ABSENT), file, _at(where, key))
        if not cells:
            self.bad("shape", file, where)
            return None
        return cells

    def package(self, value: Any) -> None:
        f, where = ANSWERS, "property_package"
        if value is ABSENT:
            return
        if value == cat.NOT_GIVEN:
            self.case_row["package"] = cat.NOT_GIVEN
            self.mark(self.case_row, "package", f, where)
            return
        if not isinstance(value, dict):
            self.bad("shape", f, where)
            return
        cells = self.fixed_entry(value, f, where, quantity="property_package", location=self.case_location(),
                                 unit="", kind=cat.TEXT)
        if cells is None:
            return
        if cells.get("value") == cat.NOT_GIVEN:
            self.bad("shape", f, _at(where, "value"))
        for key, column in (("value", "package"), ("id", "package_id"), ("source", "package_source"),
                            ("source_ref", "package_source_ref"), ("rule", "package_rule")):
            if key in cells:
                self.move(cells, key, self.case_row, column)

    def components(self, value: Any) -> None:
        f = ANSWERS
        if not isinstance(value, list):
            self.bad("shape", f, "components")
            return
        for i, entry in enumerate(value):
            cells = self.fixed_entry(entry, f, f"components[{i}]", quantity="component_name",
                                     location=self.case_location(), unit="", kind=cat.TEXT)
            if cells is not None:
                self.rows["components"].append(cells)

    def product(self, value: Any) -> None:
        f, where = ANSWERS, "product"
        if value is ABSENT:
            return
        if not isinstance(value, dict):
            self.bad("shape", f, where)
            return
        self.keys(value, cat.PRODUCT_KEYS, f, where)
        row: dict[str, Any] = {}
        self.put(row, "stream", value.get("stream", ABSENT), f, "product.stream")
        self.put(row, "component", value.get("component", ABSENT), f, "product.component")
        purity = value.get("purity", ABSENT)
        if purity is not ABSENT:
            location: dict[str, Any] = {"kind": cat.STREAM_KIND}
            if "stream" in value:
                location["label"] = value["stream"]
            location["role"] = cat.PRODUCT_ROLE
            cells = self.fixed_entry(purity, f, "product.purity", quantity="purity", location=location,
                                     unit=cat.PURITY_UNIT, basis=cat.PURITY_BASIS, kind=cat.NUMBER)
            for key, column in (("value", "purity"), ("id", "purity_id"), ("source", "purity_source"),
                                ("source_ref", "purity_source_ref"), ("rule", "purity_rule")):
                if cells and key in cells:
                    self.move(cells, key, row, column)
        if not row:
            self.bad("shape", f, where)
            return
        self.rows["product"].append(row)

    def entry(self, entry: Any, file: str, where: str) -> dict[str, Any] | None:
        """An answer entry of sheet values or answers_to_questions: every key in a cell."""
        if not isinstance(entry, dict):
            self.bad("shape", file, where)
            return None
        self.keys(entry, cat.ENTRY_KEYS, file, where)
        cells: dict[str, Any] = {}
        quantity = entry.get("quantity", ABSENT)
        self.put(cells, "quantity", quantity, file, _at(where, "quantity"))
        location = entry.get("location", ABSENT)
        if location is not ABSENT:
            if not isinstance(location, dict) or not location:
                self.bad("shape", file, _at(where, "location"))
            else:
                self.keys(location, cat.LOCATION_KEYS, file, _at(where, "location"))
                for key in cat.LOCATION_KEYS:
                    self.put(cells, key, location.get(key, ABSENT), file, f"{where}.location.{key}")
        kind = cat.value_kind(quantity)
        value = entry.get("value", ABSENT)
        if kind == cat.COMPOSITION and value not in (None, ABSENT):
            self.composition(entry, value, file, where)
        else:
            self.value_cell(cells, entry, file, where, kind)
        unit = entry.get("unit", ABSENT)
        if quantity in cat.NO_UNIT_QUANTITIES:
            # the unit of a count or a text is the empty text: an empty cell
            if unit is ABSENT:
                self.bad("shape", file, _at(where, "unit"))
            elif unit != "":
                self.put(cells, "unit", unit, file, _at(where, "unit"))
        else:
            self.put(cells, "unit", unit, file, _at(where, "unit"))
        for key in ("basis", "pressure_basis", "stage_basis", "id", "source", "source_ref", "rule"):
            self.put(cells, key, entry.get(key, ABSENT), file, _at(where, key))
        if not cells:
            self.bad("shape", file, where)
            return None
        return cells

    def composition(self, entry: Mapping[str, Any], value: Any, file: str, where: str) -> None:
        if not isinstance(value, dict) or not value:
            self.bad("shape", file, _at(where, "value"))
            return
        entry_id = entry.get("id", ABSENT)
        if not self.key_text(entry_id, file, _at(where, "id")):
            return
        for position, (component, fraction) in enumerate(value.items()):
            row: dict[str, Any] = {"entry_id": entry_id}
            self.mark(row, "entry_id", file, _at(where, "id"))
            place = f"{where}.value[{position}]"
            self.put(row, "component", component, file, place)
            self.put(row, "fraction", fraction, file, place)
            self.rows["compositions"].append(row)

    def column(self, column: Any, file: str, where: str) -> None:
        if not isinstance(column, dict):
            self.bad("shape", file, where)
            return
        self.keys(column, cat.COLUMN_KEYS, file, where)
        row: dict[str, Any] = {}
        self.put(row, "label", column.get("label", ABSENT), file, _at(where, "label"))
        for key in cat.COLUMN_QUANTITY:
            value = column.get(key, ABSENT)
            place = _at(where, key)
            if value is ABSENT:
                continue
            if value == cat.NOT_GIVEN:
                row[key] = cat.NOT_GIVEN
                self.mark(row, key, file, place)
                continue
            if not isinstance(value, dict):
                # a text other than 'not given' would read back as the id of a row
                self.bad("shape", file, place)
                continue
            entry_id = value.get("id", ABSENT)
            if not self.key_text(entry_id, file, _at(place, "id")):
                continue
            if entry_id == cat.NOT_GIVEN:
                self.bad("shape", file, _at(place, "id"))
                continue
            cells = self.entry(value, file, place)
            if cells is not None:
                self.rows["values"].append(cells)
                row[key] = entry_id
                self.mark(row, key, file, _at(place, "id"))
        if not row:
            self.bad("shape", file, where)
            return
        self.rows["columns"].append(row)

    def question(self, item: Any, file: str, where: str) -> None:
        if not isinstance(item, dict):
            self.bad("shape", file, where)
            return
        self.keys(item, cat.QUESTION_KEYS, file, where)
        row: dict[str, Any] = {}
        if "id" not in item:
            # ANSWERS_FORMAT.md: each answered question has its id and its answer
            self.bad("shape", file, _at(where, "id"), RULE_QUESTION)
        self.put(row, "question_id", item.get("id", ABSENT), file, _at(where, "id"))
        answer = item.get("answer", ABSENT)
        if isinstance(answer, dict):
            cells = self.entry(answer, file, _at(where, "answer"))
            if cells is not None:
                for column in list(cells):
                    self.move(cells, column, row, column)
        elif answer == cat.NOT_GIVEN:
            row["answer"] = cat.NOT_GIVEN
            self.mark(row, "answer", file, _at(where, "answer"))
        elif answer is ABSENT:
            self.bad("shape", file, _at(where, "answer"), RULE_QUESTION)
        else:
            self.bad("shape", file, _at(where, "answer"))
        if not row:
            self.bad("shape", file, where)
            return
        self.rows["answers_to_questions"].append(row)

    # the reactions file

    def reactions(self, data: Any) -> None:
        f = REACTIONS
        if not isinstance(data, dict):
            self.bad("shape", f, "")
            return
        self.keys(data, cat.REACTIONS_KEYS, f, "")
        if data.get("format") != cat.REACTIONS_FORMAT:
            self.bad("format", f, "format")
        if data.get("case", ABSENT) != self.case:
            # one case cell holds the label of both files
            self.bad("shape", f, "case")
        version = data.get("version", ABSENT)
        if version is ABSENT:
            # USER_SHEET.md 2.2: the file counts its own version (ruling N14)
            self.bad("shape", f, "version", RULE_VERSION)
        else:
            self.put_count(self.case_row, "reactions_version", version, f, "version")
        reactions = data.get("reactions", ABSENT)
        limits = data.get("limits", ABSENT)
        if not isinstance(reactions, list):
            self.bad("shape", f, "reactions")
        else:
            for i, reaction in enumerate(reactions):
                self.reaction(reaction, f, f"reactions[{i}]")
        if limits is ABSENT:
            # no key: the limits sheet stays empty and reads back as an empty list, which
            # roundtrip and compare list apart (absent_key, exit 7; the ruling of 21:11)
            pass
        elif not isinstance(limits, list):
            self.bad("shape", f, "limits")
        else:
            for i, limit in enumerate(limits):
                self.limit(limit, f, f"limits[{i}]")

    def named_numbers(self, sheet: str, name: str, mapping: Any, file: str, where: str) -> None:
        if not isinstance(mapping, dict) or not mapping:
            self.bad("shape", file, where)
            return
        for position, (component, number) in enumerate(mapping.items()):
            row: dict[str, Any] = {"reaction": name}
            self.mark(row, "reaction", file, where)
            place = f"{where}[{position}]"
            self.put(row, "component", component, file, place)
            self.put(row, "number", number, file, place)
            self.rows[sheet].append(row)

    def record(self, row: dict[str, Any], record: Any, columns: Mapping[str, str], allowed: tuple[str, ...],
               file: str, where: str) -> bool:
        """A record of a reaction held in cells of one row; False when it is not an object
        or is empty (an empty record reads back as no key)."""
        if not isinstance(record, dict) or not record:
            self.bad("shape", file, where)
            return False
        self.keys(record, allowed, file, where)
        for key, column in columns.items():
            value = record.get(key, ABSENT)
            if key == "catalyst":
                if value is True or value is False:
                    row[column] = cat.TRUE_WORD if value else cat.FALSE_WORD
                    self.mark(row, column, file, _at(where, key))
                    continue
                if value in (cat.TRUE_WORD, cat.FALSE_WORD):
                    # the words true and false read back as the two booleans
                    self.bad("shape", file, _at(where, key))
                    continue
            self.put(row, column, value, file, _at(where, key))
        return True

    def reaction(self, reaction: Any, file: str, where: str) -> None:
        if not isinstance(reaction, dict):
            self.bad("shape", file, where)
            return
        self.keys(reaction, cat.REACTION_KEYS, file, where)
        name = reaction.get("name", ABSENT)
        if not self.key_text(name, file, _at(where, "name")):
            return
        row: dict[str, Any] = {"name": name}
        self.mark(row, "name", file, _at(where, "name"))
        self.put(row, "type", reaction.get("type", ABSENT), file, _at(where, "type"))
        self.put(row, "base_component", reaction.get("base_component", ABSENT), file, _at(where, "base_component"))
        stoichiometry = reaction.get("stoichiometry", ABSENT)
        if stoichiometry is not ABSENT:
            self.named_numbers("stoichiometry", name, stoichiometry, file, _at(where, "stoichiometry"))
        kinetics = reaction.get("kinetics", ABSENT)
        if kinetics is not ABSENT:
            self.kinetics(row, name, kinetics, file, _at(where, "kinetics"))
        conversion = reaction.get("conversion", ABSENT)
        if conversion is not ABSENT:
            self.record(row, conversion, cat.CONVERSION_COLUMNS, cat.CONVERSION_KEYS, file, _at(where, "conversion"))
        self.rows["reactions"].append(row)

    def kinetics(self, row: dict[str, Any], name: str, kinetics: Any, file: str, where: str) -> None:
        if not self.record(row, kinetics, cat.KINETICS_COLUMNS, cat.KINETICS_KEYS, file, where):
            return
        orders = kinetics.get("orders", ABSENT)
        if orders is not ABSENT:
            self.named_numbers("orders", name, orders, file, _at(where, "orders"))
        reactor = kinetics.get("reactor", ABSENT)
        if reactor is not ABSENT:
            self.record(row, reactor, cat.REACTOR_COLUMNS, cat.REACTOR_KEYS, file, _at(where, "reactor"))
        sets = kinetics.get("parameter_sets", ABSENT)
        if sets is not ABSENT:
            if not isinstance(sets, list) or not sets:
                self.bad("shape", file, _at(where, "parameter_sets"))
            else:
                for j, item in enumerate(sets):
                    self.parameter_set(name, item, file, f"{where}.parameter_sets[{j}]")

    def parameter_set(self, name: str, item: Any, file: str, where: str) -> None:
        if not isinstance(item, dict):
            self.bad("shape", file, where)
            return
        self.keys(item, cat.SET_KEYS, file, where)
        set_id = item.get("id", ABSENT)
        if not self.key_text(set_id, file, _at(where, "id")):
            return
        row: dict[str, Any] = {"reaction": name, "set_id": set_id}
        self.mark(row, "set_id", file, _at(where, "id"))
        self.put(row, "role", item.get("role", ABSENT), file, _at(where, "role"))
        constants = item.get("constants", ABSENT)
        if constants is not ABSENT:
            if not isinstance(constants, dict) or not constants:
                self.bad("shape", file, _at(where, "constants"))
            else:
                for position, (constant, body) in enumerate(constants.items()):
                    place = f"{where}.constants[{position}]"
                    crow: dict[str, Any] = {"reaction": name, "set_id": set_id}
                    self.mark(crow, "set_id", file, _at(where, "id"))
                    self.put(crow, "constant", constant, file, place)
                    if not isinstance(body, dict):
                        self.bad("shape", file, place)
                        continue
                    self.keys(body, cat.CONSTANT_KEYS, file, place)
                    self.put(crow, "value", body.get("value", ABSENT), file, _at(place, "value"))
                    self.put(crow, "unit", body.get("unit", ABSENT), file, _at(place, "unit"))
                    self.rows["constants"].append(crow)
        fitted = item.get("fitted_range", ABSENT)
        place = _at(where, "fitted_range")
        if isinstance(fitted, dict):
            row["fitted_range"] = cat.RANGES_WORD
            self.mark(row, "fitted_range", file, place)
            self.fitted_range(name, set_id, row, fitted, file, place)
        elif fitted == cat.RANGES_WORD:
            # the word ranges reads back as an object of ranges
            self.bad("shape", file, place)
        else:
            self.put(row, "fitted_range", fitted, file, place)
        self.put(row, "provenance", item.get("provenance", ABSENT), file, _at(where, "provenance"))
        self.put(row, "note", item.get("note", ABSENT), file, _at(where, "note"))
        self.rows["parameter_sets"].append(row)

    def fitted_range(self, name: str, set_id: str, row: dict[str, Any], fitted: Mapping[str, Any],
                     file: str, where: str) -> None:
        self.keys(fitted, cat.RANGE_KEYS, file, where)
        for slot in cat.OWN_RANGE_SLOTS:
            bounds = fitted.get(slot, ABSENT)
            if bounds is ABSENT:
                continue
            place = _at(where, slot)
            if not isinstance(bounds, dict):
                self.bad("shape", file, place)
                continue
            self.keys(bounds, cat.BOUNDS_KEYS, file, place)
            rrow: dict[str, Any] = {"reaction": name, "set_id": set_id, "quantity": slot}
            self.mark(rrow, "quantity", file, place)
            for key in cat.BOUNDS_KEYS:
                self.put(rrow, key, bounds.get(key, ABSENT), file, _at(place, key))
            self.rows["fitted_ranges"].append(rrow)
        other = fitted.get("other", ABSENT)
        if other is not ABSENT:
            if not isinstance(other, list) or not other:
                # an empty list reads back as no key
                self.bad("shape", file, _at(where, "other"))
            else:
                for k, bounds in enumerate(other):
                    place = f"{where}.other[{k}]"
                    if not isinstance(bounds, dict):
                        self.bad("shape", file, place)
                        continue
                    self.keys(bounds, cat.OTHER_BOUNDS_KEYS, file, place)
                    quantity = bounds.get("quantity", ABSENT)
                    if quantity in cat.OWN_RANGE_SLOTS:
                        # such a row reads back as the range's own slot
                        self.bad("shape", file, _at(place, "quantity"))
                        continue
                    rrow = {"reaction": name, "set_id": set_id}
                    for key in cat.OTHER_BOUNDS_KEYS:
                        self.put(rrow, key, bounds.get(key, ABSENT), file, _at(place, key))
                    self.rows["fitted_ranges"].append(rrow)
        self.put(row, "fitted_range_note", fitted.get("note", ABSENT), file, _at(where, "note"))

    def limit(self, limit: Any, file: str, where: str) -> None:
        if not isinstance(limit, dict):
            self.bad("shape", file, where)
            return
        self.keys(limit, cat.LIMIT_KEYS, file, where)
        row: dict[str, Any] = {}
        location = limit.get("location", ABSENT)
        place = _at(where, "location")
        if not isinstance(location, dict):
            self.bad("shape", file, place)
        else:
            self.keys(location, cat.LIMIT_LOCATION_KEYS, file, place)
            if location.get("kind", ABSENT) != cat.LIMIT_KIND:
                self.bad("shape", file, _at(place, "kind"))
            for key in ("label", "port"):
                self.put(row, key, location.get(key, ABSENT), file, _at(place, key))
        for key in ("id", "quantity", "bound", "value", "unit", "pressure_basis", "provenance"):
            self.put(row, key, limit.get(key, ABSENT), file, _at(where, key))
        if not row:
            self.bad("shape", file, where)
            return
        self.rows["limits"].append(row)

    def places(self, tables: Mapping[str, Table]) -> dict[tuple[str, str], tuple[str, str]]:
        """Each filled cell of the tables with the file and the key path that it holds."""
        out: dict[tuple[str, str], tuple[str, str]] = {}
        for sheet in cat.SHEETS:
            table = tables[sheet.name]
            for number, row in enumerate(self.rows[sheet.name], 2):
                for column, origin in self.origin.get(id(row), {}).items():
                    out[(sheet.name, table.cell(number, column))] = origin
        return out


def _precision(tables: Mapping[str, Table]) -> list[Problem]:
    problems = []
    for table in tables.values():
        for number, row in table.rows:
            for column, value in row.items():
                if is_number(value) and not number_survives(value):
                    problems.append(table.problem("precision", number, column))
    return problems


def to_tables(answers: Any, reactions: Any = ABSENT) -> tuple[dict[str, Table], list[Problem]]:
    """The tables that hold the two files; the problems of what they cannot hold.

    ``reactions`` is ABSENT when the case has no ``reactions.json``. When the files can be
    held, the tables are checked as ``check`` checks a workbook: the cells' contents,
    the references, the keys given twice, and each number's precision in a cell. Such a
    problem names the cell of the workbook that would be written and, where the cell holds
    a key of a file, that file and the key's path.
    """
    rows = _ToRows()
    rows.answers(answers)
    if reactions is not ABSENT:
        rows.reactions(reactions)
    rows.rows["case"] = [rows.case_row] if rows.case_row else []
    tables = {s.name: make_table(s, rows.rows[s.name]) for s in cat.SHEETS}
    problems = list(rows.problems)
    if not problems:
        found = check_cells(tables) + from_tables(tables).problems + _precision(tables)
        places = rows.places(tables)
        for problem in found:
            origin = places.get((problem.sheet, problem.cell)) if problem.file is None else None
            if origin is not None:
                problem = dataclasses.replace(problem, file=origin[0], where=origin[1])
            problems.append(problem)
    return tables, problems


# -- from the tables to the JSON files -----------------------------------------------------


@dataclass
class Built:
    """The two files built from the tables; ``reactions`` is ABSENT when the workbook holds
    no reaction. ``places`` maps a place of a file (``values[2]``, ``reactions[0]``) to its
    sheet and row; ``refs`` maps an entry's place to the address of its source_ref cell."""

    answers: dict[str, Any]
    reactions: Any
    problems: list[Problem] = field(default_factory=list)
    places: dict[str, tuple[str, str]] = field(default_factory=dict)
    refs: dict[str, tuple[str, str]] = field(default_factory=dict)


_ENTRY_CELLS = (
    "quantity", "kind", "label", "role", "port", "part", "value", "unit", "basis", "pressure_basis",
    "stage_basis", "id", "source", "source_ref", "rule",
)


def _ordered(record: Mapping[str, Any], keys: tuple[str, ...]) -> dict[str, Any]:
    return {key: record[key] for key in keys if key in record}


class _FromRows:
    def __init__(self, tables: Mapping[str, Table]) -> None:
        self.t = tables
        self.problems: list[Problem] = []
        self.places: dict[str, tuple[str, str]] = {}
        self.refs: dict[str, tuple[str, str]] = {}
        self.singles: dict[str, tuple[int, dict[str, Any]] | None] = {}

    def bad(self, table: Table, code: str, number: int, column: str | None = None,
            rule: str | None = None) -> None:
        self.problems.append(table.problem(code, number, column, rule))

    def single(self, name: str) -> tuple[int, dict[str, Any]] | None:
        """The one row of a single sheet, row 2; any other row is named once."""
        if name in self.singles:
            return self.singles[name]
        table = self.t[name]
        found = None
        for number, row in table.rows:
            if number == 2:
                found = (number, row)
            else:
                self.bad(table, "outside_table", number)
        self.singles[name] = found
        return found

    def required(self, table: Table, number: int, row: Mapping[str, Any], *columns: str) -> bool:
        ok = True
        for column in columns:
            if column not in row:
                self.bad(table, "empty", number, column)
                ok = False
        return ok

    def unique(self, table: Table, number: int, row: Mapping[str, Any], column: str, seen: set[Any]) -> None:
        """Name a key cell whose text an earlier row of the table holds already."""
        value = row.get(column)
        if isinstance(value, str):
            if value in seen:
                self.bad(table, "duplicate", number, column)
            seen.add(value)

    # the answer sheet

    def build_answers(self) -> dict[str, Any]:
        case = self.single("case")
        self.case_cells = case[1] if case else {}
        self.case_number = case[0] if case else 2
        out: dict[str, Any] = {"format": cat.ANSWERS_FORMAT}
        cells = self.case_cells
        if "case" in cells:
            out["case"] = cells["case"]
        if "answers_version" in cells:
            out["version"] = self.count(cells["answers_version"])
        for key in ("status", "source_sheet_sha256"):
            if key in cells:
                out[key] = cells[key]
        self.index_entries()
        package = self.package()
        if package is not ABSENT:
            out["property_package"] = package
        out["components"] = self.components()
        product = self.product()
        if product is not ABSENT:
            out["product"] = product
        columns = self.columns()
        out["values"] = self.values()
        out["columns"] = columns
        questions = self.questions()
        if questions:
            out["answers_to_questions"] = questions
        self.check_compositions()
        # the top-level keys, for a problem that a loader names by its key
        case = self.t["case"]
        for key, column in (("case", "case"), ("version", "answers_version"), ("status", "status"),
                            ("source_sheet_sha256", "source_sheet_sha256")):
            self.places[key] = ("case", case.cell(self.case_number, column))
        self.places.setdefault("property_package", ("case", case.cell(self.case_number, "package")))
        for key in ("components", "product", "values", "columns", "answers_to_questions"):
            table = self.t[key]
            self.places[key] = (key, table.cell(1, table.sheet.columns[0].name))
        return out

    def count(self, value: Any) -> Any:
        return int(value) if isinstance(value, float) and is_whole(value) else value

    def case_location(self) -> dict[str, Any]:
        location: dict[str, Any] = {"kind": cat.CASE_KIND}
        if "case" in self.case_cells:
            location["label"] = self.case_cells["case"]
        return location

    def index_entries(self) -> None:
        """Every entry's id with its row: a repeated id is named at its later cell."""
        self.entry_rows: dict[str, list[tuple[str, int, dict[str, Any]]]] = {}
        seen: dict[str, bool] = {}

        def note(table: Table, number: int, column: str, value: Any, sheet: str | None, row: Any) -> None:
            if not isinstance(value, str):
                return
            if value in seen:
                self.bad(table, "duplicate", number, column)
            seen[value] = True
            if sheet is not None:
                self.entry_rows.setdefault(value, []).append((sheet, number, row))

        case = self.t["case"]
        if "package_id" in self.case_cells:
            note(case, self.case_number, "package_id", self.case_cells["package_id"], None, None)
        for number, row in self.t["components"].rows:
            if "id" in row:
                note(self.t["components"], number, "id", row["id"], None, None)
        product = self.single("product")
        if product and "purity_id" in product[1]:
            note(self.t["product"], product[0], "purity_id", product[1]["purity_id"], None, None)
        for sheet in ("values", "answers_to_questions"):
            for number, row in self.t[sheet].rows:
                if "id" in row:
                    note(self.t[sheet], number, "id", row["id"], sheet, row)
        self.fractions: dict[str, list[tuple[int, dict[str, Any]]]] = {}
        table = self.t["compositions"]
        pairs: set[tuple[Any, Any]] = set()
        for number, row in table.rows:
            if not self.required(table, number, row, "entry_id", "component", "fraction"):
                continue
            pair = (row["entry_id"], row["component"])
            if not isinstance(row["entry_id"], str) or not isinstance(row["component"], str):
                continue
            if pair in pairs:
                self.bad(table, "duplicate", number, "component")
                continue
            pairs.add(pair)
            self.fractions.setdefault(row["entry_id"], []).append((number, row))

    def check_compositions(self) -> None:
        table = self.t["compositions"]
        for entry_id, rows in self.fractions.items():
            found = self.entry_rows.get(entry_id, [])
            if len(found) != 1 or found[0][2].get("quantity") != cat.COMPOSITION:
                for number, _ in rows:
                    self.bad(table, "reference", number, "entry_id")

    def value(self, row: Mapping[str, Any], column: str, quantity: Any, source: Any) -> Any:
        kind = cat.value_kind(quantity)
        if kind == cat.COMPOSITION:
            entry_id = row.get("id")
            rows = self.fractions.get(entry_id, []) if isinstance(entry_id, str) else []
            if rows:
                return {r["component"]: r["fraction"] for _, r in rows}
        elif column in row:
            value = row[column]
            return self.count(value) if kind == cat.COUNT else value
        return None if source == cat.DEFAULT_SOURCE else ABSENT

    def fixed(self, row: Mapping[str, Any], prefix: str, value_column: str, *, quantity: str,
              location: Mapping[str, Any], unit: str, basis: Any = ABSENT) -> dict[str, Any]:
        entry: dict[str, Any] = {}
        if f"{prefix}id" in row:
            entry["id"] = row[f"{prefix}id"]
        entry["quantity"] = quantity
        entry["location"] = dict(location)
        value = self.value(row, value_column, quantity, row.get(f"{prefix}source"))
        if value is not ABSENT:
            entry["value"] = value
        entry["unit"] = unit
        if basis is not ABSENT:
            entry["basis"] = basis
        for key in ("source", "source_ref", "rule"):
            if f"{prefix}{key}" in row:
                entry[key] = row[f"{prefix}{key}"]
        return entry

    def package(self) -> Any:
        cells = self.case_cells
        table = self.t["case"]
        audit = [c for c in ("package_id", "package_source", "package_source_ref", "package_rule") if c in cells]
        if cells.get("package") == cat.NOT_GIVEN:
            if audit:
                self.bad(table, "not_given", self.case_number, "package")
            return cat.NOT_GIVEN
        if "package" not in cells and not audit:
            return ABSENT
        self.places["property_package"] = ("case", table.cell(self.case_number, "package"))
        self.refs["property_package"] = ("case", table.cell(self.case_number, "package_source_ref"))
        return self.fixed(cells, "package_", "package", quantity="property_package",
                          location=self.case_location(), unit="")

    def components(self) -> list[dict[str, Any]]:
        table = self.t["components"]
        out = []
        for number, row in table.rows:
            place = f"components[{len(out)}]"
            self.places[place] = ("components", table.cell(number, "value"))
            self.refs[place] = ("components", table.cell(number, "source_ref"))
            out.append(self.fixed(row, "", "value", quantity="component_name", location=self.case_location(),
                                  unit=""))
        return out

    def product(self) -> Any:
        found = self.single("product")
        if found is None:
            return ABSENT
        number, row = found
        table = self.t["product"]
        out: dict[str, Any] = {}
        for key in ("stream", "component"):
            if key in row:
                out[key] = row[key]
        # the places of the product's keys, also of an empty cell that a loader names
        self.places["product.purity"] = ("product", table.cell(number, "purity"))
        for key in ("stream", "component"):
            self.places[f"product.{key}"] = ("product", table.cell(number, key))
        if any(c in row for c in ("purity", "purity_id", "purity_source", "purity_source_ref", "purity_rule")):
            location: dict[str, Any] = {"kind": cat.STREAM_KIND}
            if "stream" in row:
                location["label"] = row["stream"]
            location["role"] = cat.PRODUCT_ROLE
            out["purity"] = self.fixed(row, "purity_", "purity", quantity="purity", location=location,
                                       unit=cat.PURITY_UNIT, basis=cat.PURITY_BASIS)
            self.refs["product.purity"] = ("product", table.cell(number, "purity_source_ref"))
        return out

    def entry(self, row: Mapping[str, Any]) -> dict[str, Any]:
        entry: dict[str, Any] = {}
        if "id" in row:
            entry["id"] = row["id"]
        if "quantity" in row:
            entry["quantity"] = row["quantity"]
        location = {key: row[key] for key in cat.LOCATION_KEYS if key in row}
        if location:
            entry["location"] = location
        value = self.value(row, "value", row.get("quantity"), row.get("source"))
        if value is not ABSENT:
            entry["value"] = value
        if "unit" in row:
            entry["unit"] = row["unit"]
        elif row.get("quantity") in cat.NO_UNIT_QUANTITIES:
            entry["unit"] = ""
        for key in ("basis", "pressure_basis", "stage_basis", "source", "source_ref", "rule"):
            if key in row:
                entry[key] = row[key]
        return entry

    def columns(self) -> list[dict[str, Any]]:
        table = self.t["columns"]
        values = self.t["values"]
        self.taken: set[int] = set()
        labels: set[Any] = set()
        out = []
        for number, row in table.rows:
            index = len(out)
            self.places[f"columns[{index}]"] = ("columns", table.cell(number, "label"))
            self.unique(table, number, row, "label", labels)
            column: dict[str, Any] = {}
            if "label" in row:
                column["label"] = row["label"]
            for key in cat.COLUMN_QUANTITY:
                place = f"columns[{index}].{key}"
                # the column's own cell, also when it is empty; a row of values once found
                self.places[place] = ("columns", table.cell(number, key))
                if key not in row:
                    continue
                value = row[key]
                if value == cat.NOT_GIVEN:
                    column[key] = cat.NOT_GIVEN
                    continue
                found = [r for r in self.entry_rows.get(value, []) if r[0] == "values"] if isinstance(value, str) else []
                if len(found) != 1 or found[0][1] in self.taken:
                    self.bad(table, "reference", number, key)
                    continue
                _, vnumber, vrow = found[0]
                self.taken.add(vnumber)
                column[key] = self.entry(vrow)
                self.places[place] = ("values", values.cell(vnumber, "quantity"))
                self.refs[place] = ("values", values.cell(vnumber, "source_ref"))
            out.append(column)
        return out

    def values(self) -> list[dict[str, Any]]:
        table = self.t["values"]
        out = []
        for number, row in table.rows:
            if number in self.taken:
                continue
            if row.get("quantity") in COLUMN_QUANTITIES:
                # a column's stage count, feed stage or condenser type belongs to the row
                # of sheet columns that names it; no column names this one
                self.bad(table, "orphan", number, "quantity", RULE_COLUMN_ROW)
            place = f"values[{len(out)}]"
            self.places[place] = ("values", table.cell(number, "quantity"))
            self.refs[place] = ("values", table.cell(number, "source_ref"))
            out.append(self.entry(row))
        return out

    def questions(self) -> list[dict[str, Any]]:
        table = self.t["answers_to_questions"]
        ids: set[Any] = set()
        out = []
        for number, row in table.rows:
            place = f"answers_to_questions[{len(out)}]"
            self.places[place] = ("answers_to_questions", table.cell(number, "question_id"))
            item: dict[str, Any] = {}
            if "question_id" in row:
                item["id"] = row["question_id"]
                self.unique(table, number, row, "question_id", ids)
            else:
                # ANSWERS_FORMAT.md: each answered question has its id and its answer
                self.bad(table, "empty", number, "question_id", RULE_QUESTION)
            given = [c for c in _ENTRY_CELLS if c in row]
            if row.get("answer") == cat.NOT_GIVEN:
                if given:
                    self.bad(table, "not_given", number, "answer")
                item["answer"] = cat.NOT_GIVEN
            elif given:
                item["answer"] = self.entry(row)
                self.refs[f"{place}.answer"] = ("answers_to_questions", table.cell(number, "source_ref"))
            else:
                self.bad(table, "empty", number, "answer", RULE_QUESTION)
            out.append(item)
        return out

    # the reactions file

    def holds_reactions(self) -> bool:
        return "reactions_version" in self.case_cells or any(self.t[s].rows for s in cat.REACTION_SHEETS)

    def build_reactions(self) -> dict[str, Any]:
        out: dict[str, Any] = {"format": cat.REACTIONS_FORMAT}
        if "case" in self.case_cells:
            out["case"] = self.case_cells["case"]
        if "reactions_version" in self.case_cells:
            out["version"] = self.count(self.case_cells["reactions_version"])
        else:
            # USER_SHEET.md 2.2: reactions.json counts its own version (ruling N14)
            self.bad(self.t["case"], "empty", self.case_number, "reactions_version", RULE_VERSION)
        self.index_reactions()
        out["reactions"] = self.reactions()
        out["limits"] = self.limits()
        for key in ("reactions", "limits"):
            table = self.t[key]
            self.places[key] = (key, table.cell(1, table.sheet.columns[0].name))
        return out

    def grouped(self, sheet: str, keys: tuple[str, ...], unique: str | None, known: set[Any],
                required: tuple[str, ...]) -> dict[Any, list[tuple[int, dict[str, Any]]]]:
        """The rows of a sheet grouped by the key cells that name their record; a key
        that names no record, or a row's unique cell given twice in a record, is named."""
        table = self.t[sheet]
        groups: dict[Any, list[tuple[int, dict[str, Any]]]] = {}
        seen: set[Any] = set()
        for number, row in table.rows:
            if not self.required(table, number, row, *required):
                continue
            key = tuple(row[k] for k in keys)
            if not all(isinstance(k, str) for k in key):
                continue
            key = key[0] if len(key) == 1 else key
            if key not in known:
                self.bad(table, "reference", number, keys[-1])
                continue
            if unique is not None and unique in row:
                mark = (key, row[unique])
                if isinstance(row[unique], str) and mark in seen:
                    self.bad(table, "duplicate", number, unique)
                    continue
                seen.add(mark)
            groups.setdefault(key, []).append((number, row))
        return groups

    def index_reactions(self) -> None:
        table = self.t["reactions"]
        self.names: dict[str, tuple[int, dict[str, Any]]] = {}
        for number, row in table.rows:
            if not self.required(table, number, row, "name"):
                continue
            name = row["name"]
            if isinstance(name, str):
                if name in self.names:
                    self.bad(table, "duplicate", number, "name")
                    continue
                self.names[name] = (number, row)
        known = set(self.names)
        self.stoichiometry = self.grouped("stoichiometry", ("reaction",), "component", known,
                                          ("reaction", "component", "number"))
        self.orders = self.grouped("orders", ("reaction",), "component", known, ("reaction", "component", "number"))
        sets_table = self.t["parameter_sets"]
        self.sets = self.grouped("parameter_sets", ("reaction",), "set_id", known, ("reaction", "set_id"))
        ranged = set()
        set_keys = set()
        for name, rows in self.sets.items():
            for number, row in rows:
                set_keys.add((name, row["set_id"]))
                if row.get("fitted_range") == cat.RANGES_WORD:
                    ranged.add((name, row["set_id"]))
                elif "fitted_range_note" in row:
                    self.bad(sets_table, "orphan", number, "fitted_range_note", RULE_RANGE_NOTE)
        self.constants = self.grouped("constants", ("reaction", "set_id"), "constant", set_keys,
                                      ("reaction", "set_id", "constant"))
        self.ranges = self.grouped("fitted_ranges", ("reaction", "set_id"), None, ranged, ("reaction", "set_id"))
        ranges_table = self.t["fitted_ranges"]
        for key, rows in self.ranges.items():
            slots: set[str] = set()
            for number, row in rows:
                quantity = row.get("quantity")
                if quantity in cat.OWN_RANGE_SLOTS:
                    if quantity in slots:
                        self.bad(ranges_table, "duplicate", number, "quantity")
                    slots.add(quantity)

    def numbers(self, rows: list[tuple[int, dict[str, Any]]]) -> dict[str, Any]:
        return {row["component"]: row["number"] for _, row in rows}

    def cells(self, row: Mapping[str, Any], columns: Mapping[str, str], keys: tuple[str, ...]) -> dict[str, Any]:
        record = {}
        for key, column in columns.items():
            if column in row:
                value = row[column]
                if key == "catalyst":
                    value = {cat.TRUE_WORD: True, cat.FALSE_WORD: False}.get(value, value)
                record[key] = value
        return _ordered(record, keys)

    def reactions(self) -> list[dict[str, Any]]:
        table = self.t["reactions"]
        out = []
        for number, row in table.rows:
            place = f"reactions[{len(out)}]"
            self.places[place] = ("reactions", table.cell(number, "name"))
            name = row.get("name")
            reaction: dict[str, Any] = {}
            for key in ("name", "type", "base_component"):
                if key in row:
                    reaction[key] = row[key]
            if isinstance(name, str) and self.names.get(name, (None,))[0] == number:
                if name in self.stoichiometry:
                    reaction["stoichiometry"] = self.numbers(self.stoichiometry[name])
                kinetics = self.kinetics(name, row)
                if kinetics:
                    reaction["kinetics"] = kinetics
            conversion = self.cells(row, cat.CONVERSION_COLUMNS, cat.CONVERSION_KEYS)
            if conversion:
                reaction["conversion"] = conversion
            out.append(_ordered(reaction, cat.REACTION_KEYS))
        return out

    def kinetics(self, name: str, row: Mapping[str, Any]) -> dict[str, Any]:
        kinetics = self.cells(row, cat.KINETICS_COLUMNS, cat.KINETICS_KEYS)
        if name in self.orders:
            kinetics["orders"] = self.numbers(self.orders[name])
        reactor = self.cells(row, cat.REACTOR_COLUMNS, cat.REACTOR_KEYS)
        if reactor:
            kinetics["reactor"] = reactor
        if name in self.sets:
            kinetics["parameter_sets"] = [self.parameter_set(name, r) for _, r in self.sets[name]]
        return _ordered(kinetics, cat.KINETICS_KEYS)

    def parameter_set(self, name: str, row: Mapping[str, Any]) -> dict[str, Any]:
        item = self.cells(row, cat.SET_COLUMNS, cat.SET_KEYS)
        key = (name, row["set_id"])
        if key in self.constants:
            item["constants"] = {
                r["constant"]: _ordered({k: r[k] for k in cat.CONSTANT_KEYS if k in r}, cat.CONSTANT_KEYS)
                for _, r in self.constants[key]
            }
        if row.get("fitted_range") == cat.RANGES_WORD:
            fitted: dict[str, Any] = {}
            other = []
            for _, r in self.ranges.get(key, []):
                bounds = {k: r[k] for k in cat.BOUNDS_KEYS if k in r}
                quantity = r.get("quantity")
                if quantity in cat.OWN_RANGE_SLOTS and quantity not in fitted:
                    fitted[quantity] = _ordered(bounds, cat.BOUNDS_KEYS)
                else:
                    if "quantity" in r:
                        bounds["quantity"] = quantity
                    other.append(_ordered(bounds, cat.OTHER_BOUNDS_KEYS))
            if other:
                fitted["other"] = other
            if "fitted_range_note" in row:
                fitted["note"] = row["fitted_range_note"]
            item["fitted_range"] = _ordered(fitted, cat.RANGE_KEYS)
        return _ordered(item, cat.SET_KEYS)

    def limits(self) -> list[dict[str, Any]]:
        table = self.t["limits"]
        ids: set[Any] = set()
        out = []
        for number, row in table.rows:
            self.places[f"limits[{len(out)}]"] = ("limits", table.cell(number, "id"))
            self.unique(table, number, row, "id", ids)
            limit: dict[str, Any] = {}
            for key in ("id", "quantity", "bound", "value", "unit", "pressure_basis", "provenance"):
                if key in row:
                    limit[key] = row[key]
            location: dict[str, Any] = {"kind": cat.LIMIT_KIND}
            for key in ("label", "port"):
                if key in row:
                    location[key] = row[key]
            limit["location"] = location
            out.append(_ordered(limit, cat.LIMIT_KEYS))
        return out


def from_tables(tables: Mapping[str, Table]) -> Built:
    """The two files that the tables hold, with the problems of their structure."""
    rows = _FromRows(tables)
    answers = rows.build_answers()
    reactions = rows.build_reactions() if rows.holds_reactions() else ABSENT
    return Built(answers, reactions, rows.problems, rows.places, rows.refs)
