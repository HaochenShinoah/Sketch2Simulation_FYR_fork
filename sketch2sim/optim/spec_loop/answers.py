"""The answer sheet and the source sheet of a new case.

The format is ``docs/optimization/sprint/ANSWERS_FORMAT.md`` (``s2s-answers-1``
and ``s2s-source-1``). Stream B-S1's ``d0_driver`` and value agent read an
answer sheet only through :func:`load_answers` (amendment 4, item 1), which
refuses a sheet that breaks the format with a named error:

- :class:`UnitNotAllowed`: a unit outside the page's list for its quantity;
- :class:`MissingSource`: an entry without ``source``, with an unknown one, or
  a ``drawing``/``answer`` entry without ``source_ref``;
- :class:`ComparisonOnly`: a quantity class that is comparison only, or a flow
  or composition at a stream that is not a feed;
- :class:`BadBasis`, :class:`BadLocation`, :class:`BadValue`,
  :class:`BadDefaultRow`, and :class:`AnswerFormatError` for the rest.

An entry of quantity ``stage_count`` or ``feed_stage`` may carry ``stage_basis``,
``"trays"`` or ``"theoretical"``; without it the count is read as trays, as before; any
other value, or the key on an entry of another quantity, is a :class:`BadBasis`
(amendment 23, point 10; the page's check 6).

:func:`check_against_source` makes checks 1 to 6 of the page against the
machine-readable source sheet. The chain command makes the same checks before
a run (``answer_check.txt``); this copy lets a development case's sheet be
checked on the stand-in. Pure functions of the two files: no HYSYS, no model.

The command ``check`` (amendment 26, 26.8, item 7), which stage ``checks`` of the
chain command runs as a child (26.8, item 8)::

    python -m sketch2sim.optim.spec_loop.answers check PATH

It calls :func:`load_answers` with the path alone and writes nothing to stderr. A sheet
that loads and gives a property package is then held against
:func:`.d0_driver.resolve_package`, the function by which stage basis and D0 read the
package (:func:`package_resolves`; amendment 70, 70.7, item 1 (a)): a package that it
does not resolve refuses the sheet with the one line ``{"code": "value", "where":
"property_package"}``, so the chain stops at stage checks, before the fork, and not at
stage basis after it.

- Exit 0: the sheet loads (and its package resolves, when it gives one). Nothing is
  printed.
- Exit 3 (:data:`CHECK_REFUSED`): the sheet does not load, or it gives a package
  that :func:`package_resolves` refuses. Each line of stdout is one JSON object, one
  for each problem, with exactly the keys ``code`` and ``where``, in that order:
  ``{"code": "basis", "where": "values[1]"}``.
- Exit 2: a usage error, argparse's own, with its message on stderr.

``code`` is the problem's code, a key of :data:`ERRORS` (``format``, ``unit``,
``source``, ``comparison_only``, ``basis``, ``location``, ``value``, ``default``),
or one of the command's own two: ``unreadable`` for a file that cannot be read
(missing, a folder, no access), and ``internal`` for any other error of the loader.
``where`` is a place in the loader's own names (:func:`problem_where`): a top-level
key such as ``format`` or ``values``; ``product.purity``, ``product.stream`` or
``product.component``; an entry by its list and index, such as ``values[1]``,
``components[0]``, ``columns[0].stages`` or ``answers_to_questions[2]``; ``sheet``
for the sheet as a whole; ``file`` for a file that cannot be read (code
``unreadable``) or is not JSON in UTF-8 (code ``format``); ``loader`` with code
``internal``. A line holds no value of the sheet, no entry's id, no key that the
sheet names and no path. The loader's texts can hold them (an entry's value that
does not fit, its id), so the command prints no text of the loader, no position of
a JSON error and no traceback.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
from collections.abc import Collection, Iterator, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

ANSWERS_FORMAT_ID = "s2s-answers-1"
SOURCE_FORMAT_ID = "s2s-source-1"
NOT_GIVEN = "not given"

SPEC_QUANTITIES = (
    "temperature",
    "pressure",
    "pressure_drop",
    "flow",
    "composition",
    "purity",
    "stage_count",
    "feed_stage",
    "condenser_type",
    "property_package",
    "component_name",
)
COMPARISON_QUANTITIES = ("duty", "power", "reflux", "boil_up", "other")
QUANTITIES = SPEC_QUANTITIES + COMPARISON_QUANTITIES

UNITS: Mapping[str, tuple[str, ...]] = {
    "flow": ("kmol/h", "kg/h", "t/h"),
    "temperature": ("C",),
    "pressure": ("kPa", "bar", "MPa"),
    "pressure_drop": ("kPa", "bar", "MPa"),
    "composition": ("fraction",),
    "purity": ("fraction",),
    "stage_count": ("",),
    "feed_stage": ("",),
    "condenser_type": ("",),
    "property_package": ("",),
    "component_name": ("",),
}
BASES = ("mole", "mass")
PRESSURE_BASES = ("absolute", "gauge")
STAGE_BASES = ("trays", "theoretical")  # amendment 23, point 10; none: trays
STAGE_QUANTITIES = ("stage_count", "feed_stage")
SOURCES = ("drawing", "answer", "DEFAULT")
PLACE_KINDS = ("stream", "unit", "column", "case")
ROLES = ("feed", "product", "internal")
PORTS = ("inlet", "outlet")
PARTS = ("top", "bottom", "condenser", "reboiler")
CONDENSER_TYPES = ("total", "partial")
STATUSES = ("draft", "confirmed")
SOURCE_CLASSES = ("specification", "comparison only", "production target")

_ENTRY_KEYS = {
    "id",
    "quantity",
    "location",
    "value",
    "unit",
    "basis",
    "pressure_basis",
    "stage_basis",
    "source",
    "source_ref",
    "rule",
}
_TOP_KEYS = {
    "format",
    "case",
    "version",
    "status",
    "source_sheet_sha256",
    "property_package",
    "components",
    "product",
    "values",
    "columns",
    "answers_to_questions",
}
_SHA256 = re.compile(r"[0-9a-f]{64}")
_COMPOSITION_TOLERANCE = 1e-6


class AnswerFormatError(ValueError):
    """An answer sheet or source sheet that breaks ANSWERS_FORMAT.md."""

    code = "format"

    def __init__(self, problems: list[tuple[str, str]] | str):
        if isinstance(problems, str):
            problems = [(self.code, problems)]
        self.problems = list(problems)
        super().__init__("; ".join(f"[{code}] {text}" for code, text in self.problems))


class UnitNotAllowed(AnswerFormatError):
    code = "unit"


class MissingSource(AnswerFormatError):
    code = "source"


class ComparisonOnly(AnswerFormatError):
    code = "comparison_only"


class BadBasis(AnswerFormatError):
    code = "basis"


class BadLocation(AnswerFormatError):
    code = "location"


class BadValue(AnswerFormatError):
    code = "value"


class BadDefaultRow(AnswerFormatError):
    code = "default"


ERRORS: Mapping[str, type[AnswerFormatError]] = {
    cls.code: cls
    for cls in (
        AnswerFormatError,
        UnitNotAllowed,
        MissingSource,
        ComparisonOnly,
        BadBasis,
        BadLocation,
        BadValue,
        BadDefaultRow,
    )
}


def carries_value(entry: Any) -> bool:
    """Whether an answer entry carries a value. A DEFAULT row carries none (``value``
    null, or no key ``value``): the user gives no value and the rule the row names
    applies (the answer entry above; ``USER_SHEET.md``, section 4, point 7). Every
    reader of an entry's value reads such a row as no value (amendment 205, 205.3,
    item 2)."""
    return isinstance(entry, Mapping) and entry.get("value") is not None


def _is_number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def _is_count(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 1


def check_place(place: Any, what: str) -> list[tuple[str, str]]:
    """Problems of a ``place`` (source sheet) or ``location`` (answer sheet)."""
    if not isinstance(place, Mapping):
        return [("location", f"{what}: the place is not an object")]
    problems = []
    kind = place.get("kind")
    if kind not in PLACE_KINDS:
        problems.append(
            ("location", f"{what}: kind {kind!r} is not one of {PLACE_KINDS}")
        )
    label = place.get("label")
    if not isinstance(label, str) or not label.strip():
        problems.append(("location", f"{what}: the label is missing"))
    allowed = {"kind", "label"}
    if kind == "stream":
        allowed.add("role")
        if place.get("role") not in ROLES:
            problems.append(("location", f"{what}: a stream needs a role in {ROLES}"))
    if kind == "unit":
        allowed.add("port")
        if "port" in place and place["port"] not in PORTS:
            problems.append(
                ("location", f"{what}: port {place['port']!r} is not in {PORTS}")
            )
    if kind == "column":
        allowed.add("part")
        if "part" in place and place["part"] not in PARTS:
            problems.append(
                ("location", f"{what}: part {place['part']!r} is not in {PARTS}")
            )
    extra = set(place) - allowed
    if extra:
        problems.append(
            ("location", f"{what}: keys {sorted(extra)} are not allowed here")
        )
    return problems


def _check_value(
    quantity: str, value: Any, basis: Any, what: str
) -> list[tuple[str, str]]:
    bad = [("value", f"{what}: value {value!r} does not fit {quantity}")]
    if quantity in ("flow", "temperature", "pressure"):
        if not _is_number(value):
            return bad
        if quantity in ("flow", "pressure") and value <= 0:
            return bad
        if quantity == "temperature" and value <= -273.15:
            return bad
        return []
    if quantity == "pressure_drop":
        return [] if _is_number(value) and value >= 0 else bad
    if quantity == "purity":
        return [] if _is_number(value) and 0 < value <= 1 else bad
    if quantity in ("stage_count", "feed_stage"):
        return [] if _is_count(value) else bad
    if quantity == "condenser_type":
        return [] if value in CONDENSER_TYPES else bad
    if quantity in ("property_package", "component_name"):
        return [] if isinstance(value, str) and value.strip() else bad
    if quantity == "composition":
        if not isinstance(value, Mapping) or not value:
            return bad
        if not all(isinstance(k, str) and k.strip() for k in value):
            return bad
        if not all(_is_number(v) and 0 <= v <= 1 for v in value.values()):
            return bad
        if abs(sum(value.values()) - 1.0) > _COMPOSITION_TOLERANCE:
            return [
                ("value", f"{what}: the fractions sum to {sum(value.values())}, not 1")
            ]
        return []
    return bad


def check_entry(entry: Any, what: str) -> list[tuple[str, str]]:
    """Problems of one answer entry (format checks; no source sheet needed)."""
    if not isinstance(entry, Mapping):
        return [("format", f"{what}: the entry is not an object")]
    problems: list[tuple[str, str]] = []
    what = f"{what} ({entry.get('id', 'no id')})"
    if not isinstance(entry.get("id"), str) or not entry["id"].strip():
        problems.append(("format", f"{what}: the id is missing"))
    extra = set(entry) - _ENTRY_KEYS
    if extra:
        problems.append(
            ("format", f"{what}: keys {sorted(extra)} are not allowed in an entry")
        )
    quantity = entry.get("quantity")
    if quantity in COMPARISON_QUANTITIES:
        problems.append(("comparison_only", f"{what}: {quantity} is comparison only"))
        return problems
    if quantity not in SPEC_QUANTITIES:
        problems.append(
            ("format", f"{what}: quantity {quantity!r} is not a quantity class")
        )
        return problems
    location = entry.get("location")
    problems += check_place(location, what)
    if (
        quantity in ("flow", "composition")
        and isinstance(location, Mapping)
        and not (location.get("kind") == "stream" and location.get("role") == "feed")
    ):
        problems.append(
            (
                "comparison_only",
                f"{what}: a {quantity} is allowed only at a stream with role feed",
            )
        )
    unit = entry.get("unit")
    if unit not in UNITS[quantity]:
        problems.append(
            (
                "unit",
                f"{what}: unit {unit!r} is not one of {UNITS[quantity]} for {quantity}",
            )
        )
    if quantity in ("composition", "purity"):
        if entry.get("basis") not in BASES:
            problems.append(("basis", f"{what}: a {quantity} needs basis in {BASES}"))
    elif "basis" in entry:
        problems.append(
            ("basis", f"{what}: basis is only for a composition or a purity")
        )
    if quantity == "pressure":
        if entry.get("pressure_basis") not in PRESSURE_BASES:
            problems.append(
                (
                    "basis",
                    f"{what}: a pressure needs pressure_basis in {PRESSURE_BASES}",
                )
            )
    elif "pressure_basis" in entry:
        problems.append(("basis", f"{what}: pressure_basis is only for a pressure"))
    # amendment 23, point 10: the basis of a given count (none: trays, as before)
    if quantity in STAGE_QUANTITIES:
        if "stage_basis" in entry and entry["stage_basis"] not in STAGE_BASES:
            problems.append(
                (
                    "basis",
                    f"{what}: stage_basis is one of {STAGE_BASES},"
                    f" not {entry['stage_basis']!r}",
                )
            )
    elif "stage_basis" in entry:
        problems.append(
            ("basis", f"{what}: stage_basis is only for a stage_count or a feed_stage")
        )
    source = entry.get("source")
    if source is None:
        problems.append(("source", f"{what}: the entry has no source"))
    elif source not in SOURCES:
        problems.append(
            ("source", f"{what}: source {source!r} is not one of {SOURCES}")
        )
    elif source == "DEFAULT":
        if entry.get("value") is not None:
            problems.append(("default", f"{what}: a DEFAULT row carries no value"))
        if not isinstance(entry.get("rule"), str) or not entry["rule"].strip():
            problems.append(("default", f"{what}: a DEFAULT row names its rule"))
        if "source_ref" in entry:
            problems.append(("default", f"{what}: a DEFAULT row has no source_ref"))
    else:
        if (
            not isinstance(entry.get("source_ref"), str)
            or not entry["source_ref"].strip()
        ):
            problems.append(
                ("source", f"{what}: a {source} entry names its source_ref")
            )
        if "rule" in entry:
            problems.append(("format", f"{what}: rule belongs to a DEFAULT row only"))
        problems += _check_value(quantity, entry.get("value"), entry.get("basis"), what)
    return problems


def iter_entries(sheet: Mapping[str, Any]) -> Iterator[tuple[str, Any]]:
    """Every answer entry of a sheet with a short description of where it is."""
    if isinstance(sheet.get("property_package"), Mapping):
        yield "property_package", sheet["property_package"]
    for i, entry in enumerate(sheet.get("components") or ()):
        yield f"components[{i}]", entry
    product = sheet.get("product")
    if isinstance(product, Mapping) and "purity" in product:
        yield "product.purity", product["purity"]
    for i, entry in enumerate(sheet.get("values") or ()):
        yield f"values[{i}]", entry
    for i, col in enumerate(sheet.get("columns") or ()):
        if isinstance(col, Mapping):
            for key in ("stages", "feed_stage", "condenser_type"):
                if col.get(key) not in (None, NOT_GIVEN):
                    yield f"columns[{i}].{key}", col[key]
    for i, item in enumerate(sheet.get("answers_to_questions") or ()):
        if isinstance(item, Mapping) and item.get("answer") not in (None, NOT_GIVEN):
            yield f"answers_to_questions[{i}]", item["answer"]


def check_answers(
    sheet: Any, *, known_rules: Collection[str] | None = None
) -> list[tuple[str, str]]:
    """Problems of an answer sheet against the format; empty when it passes.

    ``known_rules``: when given, every DEFAULT row's rule must be one of them.
    """
    if not isinstance(sheet, Mapping):
        return [("format", "the answer sheet is not a JSON object")]
    problems: list[tuple[str, str]] = []
    extra = set(sheet) - _TOP_KEYS
    if extra:
        problems.append(
            ("format", f"keys {sorted(extra)} are not part of {ANSWERS_FORMAT_ID}")
        )
    if sheet.get("format") != ANSWERS_FORMAT_ID:
        problems.append(
            ("format", f"format is {sheet.get('format')!r}, not {ANSWERS_FORMAT_ID!r}")
        )
    if not isinstance(sheet.get("case"), str) or not sheet["case"].strip():
        problems.append(("format", "case is missing"))
    if not _is_count(sheet.get("version")):
        problems.append(("format", "version is a whole number from 1"))
    if sheet.get("status") not in STATUSES:
        problems.append(("format", f"status is one of {STATUSES}"))
    sha = sheet.get("source_sheet_sha256")
    if not isinstance(sha, str) or not _SHA256.fullmatch(sha):
        problems.append(("format", "source_sheet_sha256 is 64 lowercase hex digits"))
    for key in ("property_package", "components", "product", "values", "columns"):
        if key not in sheet:
            problems.append(("format", f"{key} is missing"))
    package = sheet.get("property_package")
    if (
        "property_package" in sheet
        and not isinstance(package, Mapping)
        and package != NOT_GIVEN
    ):
        problems.append(("format", f"property_package: an entry or {NOT_GIVEN!r}"))
    if not isinstance(sheet.get("components"), list) or not sheet.get("components"):
        problems.append(("format", "components is a non-empty list"))
    if not isinstance(sheet.get("values"), list):
        problems.append(("format", "values is a list"))
    if not isinstance(sheet.get("columns"), list):
        problems.append(("format", "columns is a list"))

    expected = {"property_package": "property_package", "components": "component_name"}
    ids: dict[str, str] = {}
    for where, entry in iter_entries(sheet):
        problems += check_entry(entry, where)
        if not isinstance(entry, Mapping):
            continue
        head = where.split("[")[0].split(".")[0]
        want = expected.get(head)
        if where == "product.purity":
            want = "purity"
        elif head == "columns":
            want = where.rsplit(".", 1)[1].replace("stages", "stage_count")
        if want and entry.get("quantity") != want:
            problems.append(("format", f"{where}: quantity must be {want}"))
        entry_id = entry.get("id")
        if isinstance(entry_id, str):
            if entry_id in ids:
                problems.append(
                    ("format", f"{where}: id {entry_id} repeats {ids[entry_id]}")
                )
            ids[entry_id] = where
        if (
            known_rules is not None
            and entry.get("source") == "DEFAULT"
            and entry.get("rule") not in known_rules
        ):
            problems.append(
                ("default", f"{where}: rule {entry.get('rule')!r} does not exist")
            )

    names = [
        e.get("value") for e in sheet.get("components") or () if isinstance(e, Mapping)
    ]
    if len(names) != len(set(map(str, names))):
        problems.append(("format", "a component is named twice"))
    product = sheet.get("product")
    if not isinstance(product, Mapping):
        problems.append(
            ("format", "product is an object with stream, component and purity")
        )
    else:
        if not isinstance(product.get("stream"), str) or not product["stream"].strip():
            problems.append(("format", "product.stream is missing"))
        if product.get("component") not in names:
            problems.append(
                ("format", "product.component is not one of the components")
            )
        purity = product.get("purity")
        if not isinstance(purity, Mapping):
            problems.append(("format", "product.purity is an answer entry"))
        else:
            if purity.get("basis") != "mole":
                problems.append(("basis", "product.purity: the basis is mole"))
            loc = purity.get("location")
            if isinstance(loc, Mapping) and (
                loc.get("kind") != "stream" or loc.get("label") != product.get("stream")
            ):
                problems.append(
                    ("location", "product.purity: located at the product stream")
                )
    for i, col in enumerate(sheet.get("columns") or ()):
        if not isinstance(col, Mapping) or not isinstance(col.get("label"), str):
            problems.append(("format", f"columns[{i}]: an object with a label"))
            continue
        extra = set(col) - {"label", "stages", "feed_stage", "condenser_type"}
        if extra:
            problems.append(
                ("format", f"columns[{i}]: keys {sorted(extra)} are not allowed")
            )
        for key in ("stages", "feed_stage", "condenser_type"):
            if key not in col:
                problems.append(
                    ("format", f"columns[{i}].{key}: an entry or {NOT_GIVEN!r}")
                )
            elif not isinstance(col[key], Mapping) and col[key] != NOT_GIVEN:
                problems.append(
                    ("format", f"columns[{i}].{key}: an entry or {NOT_GIVEN!r}")
                )
    return problems


def check_source(source: Any) -> list[tuple[str, str]]:
    """Problems of a machine-readable source sheet against the format."""
    if not isinstance(source, Mapping):
        return [("format", "the source sheet is not a JSON object")]
    problems: list[tuple[str, str]] = []
    if source.get("format") != SOURCE_FORMAT_ID:
        problems.append(
            ("format", f"format is {source.get('format')!r}, not {SOURCE_FORMAT_ID!r}")
        )
    for key in ("case", "citation"):
        if not isinstance(source.get(key), str) or not source[key].strip():
            problems.append(("format", f"{key} is missing"))
    lines = source.get("values")
    if not isinstance(lines, list) or not lines:
        return problems + [("format", "values is a non-empty list")]
    seen = set()
    for i, line in enumerate(lines):
        what = f"values[{i}]"
        if not isinstance(line, Mapping):
            problems.append(("format", f"{what}: not an object"))
            continue
        what = f"{what} ({line.get('id')})"
        if not isinstance(line.get("id"), str) or line["id"] in seen:
            problems.append(("format", f"{what}: a unique id is needed"))
        seen.add(line.get("id"))
        if line.get("quantity") not in QUANTITIES:
            problems.append(
                ("format", f"{what}: quantity {line.get('quantity')!r} is not a class")
            )
        problems += check_place(line.get("place"), what)
        if line.get("class") not in SOURCE_CLASSES:
            problems.append(
                (
                    "format",
                    f"{what}: class {line.get('class')!r} is not one of {SOURCE_CLASSES}",
                )
            )
        if (
            line.get("class") == "specification"
            and line.get("quantity") in COMPARISON_QUANTITIES
        ):
            problems.append(
                (
                    "comparison_only",
                    f"{what}: {line.get('quantity')} cannot be a specification",
                )
            )
        if "value" not in line or "unit" not in line:
            problems.append(("format", f"{what}: value and unit are required"))
        if "converted_from" in line and not isinstance(line.get("arithmetic"), str):
            problems.append(
                ("format", f"{what}: a converted line shows its arithmetic")
            )
    for line in lines:
        if isinstance(line, Mapping) and "converted_from" in line:
            if line["converted_from"] not in seen:
                problems.append(
                    ("format", f"{line.get('id')}: converted_from names no line")
                )
    targets = [
        line
        for line in lines
        if isinstance(line, Mapping) and line.get("class") == "production target"
    ]
    if len(targets) > 1:
        problems.append(("format", "more than one line is classed production target"))
    return problems


_COMPARED = ("quantity", "value", "unit", "basis", "pressure_basis")


def check_against_source(
    sheet: Mapping[str, Any], source: Mapping[str, Any], source_sha256: str
) -> list[str]:
    """Checks 1 to 6 of ANSWERS_FORMAT.md; empty when the sheet passes them."""
    problems = [f"[{code}] {text}" for code, text in check_answers(sheet)]
    problems += [
        f"[source sheet: {code}] {text}" for code, text in check_source(source)
    ]
    if sheet.get("source_sheet_sha256") != source_sha256:
        problems.append(
            "check 1: source_sheet_sha256 is not the SHA-256 of the source sheet"
        )
    if sheet.get("case") != source.get("case"):
        problems.append("the case label differs between the two sheets")
    lines = {
        line.get("id"): line
        for line in source.get("values") or ()
        if isinstance(line, Mapping)
    }
    for where, entry in iter_entries(sheet):
        if not isinstance(entry, Mapping) or entry.get("source") not in (
            "drawing",
            "answer",
        ):
            continue
        ref = entry.get("source_ref")
        line = lines.get(ref)
        if line is None:
            problems.append(
                f"checks 2 and 4: {where}: source_ref {ref!r} names no line"
            )
            continue
        if line.get("class") != "specification":
            problems.append(
                f"check 3: {where}: line {ref} is classed {line.get('class')!r}"
            )
            continue
        if entry.get("source") == "drawing" and line.get("reading") == "user":
            problems.append(
                f"check 2: {where}: line {ref} is the user's reading, not printed"
            )
        for key in _COMPARED:
            if entry.get(key) != line.get(key):
                problems.append(
                    f"checks 2 and 4: {where}: {key} {entry.get(key)!r} differs from line {ref}"
                )
        if entry.get("location") != line.get("place"):
            problems.append(
                f"checks 2 and 4: {where}: the location differs from line {ref}"
            )
    return problems


def sha256_file(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


@dataclass(frozen=True)
class AnswerSheet:
    """A loaded answer sheet that passed the format check."""

    path: Path
    sha256: str
    data: Mapping[str, Any]

    @property
    def case(self) -> str:
        return self.data["case"]

    @property
    def package(self) -> str | None:
        """The package entry's value; None when the sheet says "not given" or the entry
        is a DEFAULT row, which carries no value (the basis agent chooses it:
        USER_SHEET.md, section 3, F1)."""
        entry = self.data["property_package"]
        return entry["value"] if carries_value(entry) else None

    @property
    def components(self) -> tuple[str, ...]:
        """The components the sheet names; a DEFAULT row names none (it carries no
        value) and is left out."""
        return tuple(
            entry["value"] for entry in self.data["components"] if carries_value(entry)
        )

    @property
    def product(self) -> Mapping[str, Any]:
        return self.data["product"]

    def column(self, label: str) -> Mapping[str, Any]:
        for col in self.data["columns"]:
            if col["label"] == label:
                return col
        raise KeyError(f"the answer sheet has no column {label!r}")

    def entries(self) -> list[tuple[str, Mapping[str, Any]]]:
        return list(iter_entries(self.data))


def raise_problems(problems: list[tuple[str, str]]) -> None:
    """Raise the named error of the first problem, carrying all of them."""
    if problems:
        raise ERRORS.get(problems[0][0], AnswerFormatError)(problems)


def load_answers(
    path: Path, *, known_rules: Collection[str] | None = None
) -> AnswerSheet:
    """Read an answer sheet; a sheet that breaks the format raises a named error."""
    path = Path(path)
    raw = path.read_bytes()
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AnswerFormatError(f"{path}: not a JSON file ({exc})") from exc
    raise_problems(check_answers(data, known_rules=known_rules))
    return AnswerSheet(path=path, sha256=hashlib.sha256(raw).hexdigest(), data=data)


def load_source(path: Path) -> tuple[Mapping[str, Any], str]:
    """Read a machine-readable source sheet; return it with its SHA-256."""
    path = Path(path)
    raw = path.read_bytes()
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise AnswerFormatError(f"{path}: not a JSON file ({exc})") from exc
    raise_problems(check_source(data))
    return data, hashlib.sha256(raw).hexdigest()


CHECK_REFUSED = 3
"""The exit code of the command ``check`` when the sheet does not load or its package
does not resolve (the module's docstring). It is neither 1, an uncaught error of
Python, nor 2, argparse's usage error.
"""

_WHERE = re.compile(
    r"(?:product\.(?:purity|stream|component)"
    r"|(?:components|values|answers_to_questions)\[\d+\]"
    r"|columns\[\d+\](?:\.(?:stages|feed_stage|condenser_type))?"
    r"|format|case|version|status|source_sheet_sha256"
    r"|property_package|components|product|values|columns)"
    r"(?=[ :]|$)",
    re.ASCII,
)
_WHERE_OF_TEXT = {"a component is named twice": "components"}


def problem_where(text: str) -> str:
    """The place of a problem of :func:`check_answers`, read from the head of its text.

    It is one of the loader's own names of a place: a top-level key, a key of
    ``product``, or a list's name with an index, as :func:`iter_entries` gives them;
    ``sheet`` when the head names none. A value of the sheet, an entry's id or a key
    that the sheet names is never part of it.
    """
    if text in _WHERE_OF_TEXT:
        return _WHERE_OF_TEXT[text]
    found = _WHERE.match(text)
    return found.group(0) if found else "sheet"


def package_resolves(name: str) -> bool:
    """Whether :func:`.d0_driver.resolve_package`, by which stage basis and D0 read the
    sheet's package, gives the package ``name`` a name that D0 writes (amendment 70, 70.7,
    item 1 (a); ``briefs/FIRST_ATTEMPT_RISKS.md``, F3-1)."""
    # imported here: d0_driver imports this module
    from .d0_driver import UnknownPackage, resolve_package  # noqa: PLC0415

    try:
        resolve_package(name)
    except UnknownPackage:
        return False
    return True


def _given_package(sheet: Any) -> Any:
    """The package that the command ``check`` holds: the package entry's value; None
    when the sheet gives none ("not given", or a DEFAULT row, which carries no value
    and whose rule stage checks reads apart)."""
    if not isinstance(sheet, AnswerSheet):
        return None
    entry = sheet.data.get("property_package")
    return entry.get("value") if isinstance(entry, Mapping) else None


def check_lines(path: str | Path) -> list[dict[str, str]]:
    """The lines of the command ``check`` for the sheet at ``path``; none if it loads and
    its package, when it gives one, resolves (:func:`package_resolves`).

    Each line is ``{"code": ..., "where": ...}`` as the module's docstring states. It
    raises nothing and prints nothing.
    """
    try:
        package = _given_package(load_answers(Path(path)))
        if package is not None and not package_resolves(package):
            return [{"code": "value", "where": "property_package"}]
    except OSError:
        return [{"code": "unreadable", "where": "file"}]
    except AnswerFormatError as error:
        if isinstance(error.__cause__, (UnicodeDecodeError, json.JSONDecodeError)):
            return [{"code": "format", "where": "file"}]
        lines = [
            {"code": code if code in ERRORS else "format", "where": problem_where(text)}
            for code, text in error.problems
        ]
        return lines or [{"code": "format", "where": "sheet"}]
    except Exception:
        return [{"code": "internal", "where": "loader"}]
    return []


def main(argv: Sequence[str] | None = None) -> int:
    """``python -m sketch2sim.optim.spec_loop.answers check PATH`` (module docstring)."""
    parser = argparse.ArgumentParser(
        prog="python -m sketch2sim.optim.spec_loop.answers",
        description="Load an answer sheet; print each problem's code and place only.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser(
        "check",
        help="exit 0 when the sheet loads and its package, if given, resolves;"
        f" else {CHECK_REFUSED}",
    )
    check.add_argument("path", metavar="PATH", help="the answer sheet, a JSON file")
    args = parser.parse_args(argv)
    lines = check_lines(args.path)
    for line in lines:
        print(json.dumps(line))
    return CHECK_REFUSED if lines else 0


if __name__ == "__main__":
    sys.exit(main())
