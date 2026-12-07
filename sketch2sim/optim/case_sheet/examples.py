"""Made-up files for the self-check and the stand-in tests.

The source sheet and the answer sheet are the examples of ``ANSWERS_FORMAT.md``: made-up
names and numbers that belong to no case (``Comp-A`` to ``Comp-C`` stand where library
names would go). A fuller made-up answer sheet and a made-up reactions file use every key
of their formats: an answer at a unit's port, a stage count with its basis, a column's
``not given``, answers to questions, a fitted range with bounds and other ranges, two
parameter sets, a catalyst flag ``unknown``, a conversion reaction, and a limit with a
pressure basis. A fuller made-up source sheet and a made-up drawing record use every key
and shape that the source workbook holds. Each function returns a new object, so that a
caller may change it.
"""

from __future__ import annotations

import copy
import hashlib
import json
from typing import Any

from .commands import dump

__all__ = [
    "MADE_UP_IMAGE",
    "answers_example",
    "answers_full",
    "drawing_example",
    "reactions_full",
    "source_full",
    "source_sheet",
    "source_sheet_bytes",
]

_CASE = {"kind": "case", "label": "example"}
_FEED = {"kind": "stream", "label": "F-1", "role": "feed"}
_PRODUCT = {"kind": "stream", "label": "P-1", "role": "product"}
_CONDENSER = {"kind": "column", "label": "COL-1", "part": "condenser"}

_SOURCE: dict[str, Any] = {
    "format": "s2s-source-1",
    "case": "example",
    "citation": "an invented drawing for this page",
    "values": [
        {"id": "p01", "quantity": "flow", "place": _FEED, "class": "specification", "value": 1000,
         "unit": "kg/h"},
        {"id": "p02", "quantity": "composition", "place": _FEED, "class": "specification",
         "value": {"Comp-A": 0.5, "Comp-B": 0.3, "Comp-C": 0.2}, "unit": "fraction", "basis": "mass"},
        {"id": "p03", "quantity": "temperature", "place": _FEED, "class": "specification", "value": 40,
         "unit": "C"},
        {"id": "p04", "quantity": "pressure", "place": _FEED, "class": "specification", "value": 5,
         "unit": "bar", "pressure_basis": "gauge"},
        {"id": "p05", "quantity": "purity", "place": _PRODUCT, "class": "specification", "value": 0.95,
         "unit": "fraction", "basis": "mole"},
        {"id": "p06", "quantity": "condenser_type", "place": _CONDENSER, "class": "specification",
         "value": "total", "unit": ""},
        {"id": "p07", "quantity": "duty", "place": _CONDENSER, "class": "comparison only", "value": 500,
         "unit": "kW"},
        {"id": "p08", "quantity": "reflux", "place": {"kind": "column", "label": "COL-1", "part": "top"},
         "class": "comparison only", "value": 2000, "unit": "kg/h"},
        {"id": "p09", "quantity": "flow", "place": _PRODUCT, "class": "production target", "value": 400,
         "unit": "kg/h"},
        {"id": "p10", "quantity": "property_package", "place": _CASE, "class": "specification",
         "value": "Package-X", "unit": "", "reading": "user"},
        {"id": "p11", "quantity": "component_name", "place": _CASE, "class": "specification",
         "value": "Comp-A", "unit": "", "reading": "user"},
        {"id": "p12", "quantity": "component_name", "place": _CASE, "class": "specification",
         "value": "Comp-B", "unit": "", "reading": "user"},
        {"id": "p13", "quantity": "component_name", "place": _CASE, "class": "specification",
         "value": "Comp-C", "unit": "", "reading": "user"},
    ],
    "not_given": [
        {"quantity": "stage_count", "place": {"kind": "column", "label": "COL-1"}, "answer": "not given"},
        {"quantity": "feed_stage", "place": {"kind": "column", "label": "COL-1"}, "answer": "not given"},
    ],
}


def source_sheet() -> dict[str, Any]:
    """The made-up source sheet of ``ANSWERS_FORMAT.md``."""
    return copy.deepcopy(_SOURCE)


def source_sheet_bytes() -> bytes:
    """The bytes of the made-up source sheet, in the layout of the converter."""
    return dump(_SOURCE)


_FULL_LINES: list[dict[str, Any]] = [
    {"id": "p14", "quantity": "pressure", "place": _FEED, "class": "specification", "value": 6.013, "unit": "bar",
     "pressure_basis": "absolute", "converted_from": "p04", "arithmetic": "5 + 1.013 = 6.013 bar"},
    {"id": "p15", "quantity": "temperature", "place": {"kind": "unit", "label": "H-1", "port": "outlet"},
     "class": "comparison only", "value": 85.5, "unit": "C", "value_added_in_copy": True,
     "note": "an invented line note"},
    {"id": "p16", "quantity": "other", "place": {"kind": "unit", "label": "R-1", "port": "inlet"},
     "class": "comparison only", "value": {"Comp-A": [0.125, 0.25], "Comp-B": 3, "Part-X": "an invented text part"},
     "unit": "an invented unit"},
    {"id": "p17", "quantity": "other", "place": {"kind": "column", "label": "COL-1", "part": "bottom"},
     "class": "comparison only", "value": [1.5, 2.5, "n/a"], "unit": "", "value_added_in_copy": False},
    {"id": "p18", "quantity": "boil_up", "place": {"kind": "column", "label": "COL-1", "part": "reboiler"},
     "class": "comparison only", "value": 1.25, "unit": "", "reading": "user"},
    {"id": "p19", "quantity": "power", "place": {"kind": "stream", "label": "S-3", "role": "internal"},
     "class": "comparison only", "value": 12, "unit": "kW"},
    {"id": "p20", "quantity": "purity", "place": _PRODUCT, "class": "comparison only", "value": 0.9,
     "unit": "fraction", "basis": "mole", "converted_from": "p05", "arithmetic": "an invented conversion",
     "reading": "user"},
]


def source_full() -> dict[str, Any]:
    """A made-up source sheet that uses every key and every shape of a value that the source
    workbook holds: a number, a text, an object of numbers, an object with a list and a text
    among its parts, a list with a text in it, a converted line, a reading, both flags of
    ``value_added_in_copy``, a note, each place's optional key, and a DEFAULT rule's name
    among the rows not given."""
    source = copy.deepcopy(_SOURCE)
    source["values"] += copy.deepcopy(_FULL_LINES)
    source["not_given"].append(
        {"quantity": "pressure_drop", "place": {"kind": "unit", "label": "H-1"}, "answer": "defaults.csv row <row_id>"}
    )
    # every object its own, so that a caller may change one place without the others
    return json.loads(json.dumps(source))


MADE_UP_IMAGE = b"an invented image, not a picture"
"""The bytes that stand for a drawing's image in the made-up drawing record."""


def drawing_example(source: dict[str, Any] | None = None) -> dict[str, Any]:
    """A made-up drawing record for ``source`` (by default :func:`source_full`), as the
    converter writes it: the source file's name and SHA-256 in the converter's layout, and
    the made-up image's name and SHA-256."""
    source = source_full() if source is None else source
    return {
        "case": source["case"],
        "source_sheet": {"file": "source.json", "sha256": hashlib.sha256(dump(source)).hexdigest()},
        "images": {"file": "downloads/example.png", "sha256": hashlib.sha256(MADE_UP_IMAGE).hexdigest()},
    }


def _entry(entry_id: str, quantity: str, location: dict[str, Any], value: Any, unit: str,
           **rest: Any) -> dict[str, Any]:
    entry = {"id": entry_id, "quantity": quantity, "location": copy.deepcopy(location), "value": value,
             "unit": unit}
    entry.update(rest)
    return entry


def answers_example() -> dict[str, Any]:
    """The made-up answer sheet of ``ANSWERS_FORMAT.md``, which answers the source sheet."""
    return {
        "format": "s2s-answers-1",
        "case": "example",
        "version": 1,
        "status": "confirmed",
        "source_sheet_sha256": hashlib.sha256(source_sheet_bytes()).hexdigest(),
        "property_package": _entry("a01", "property_package", _CASE, "Package-X", "", source="answer",
                                   source_ref="p10"),
        "components": [
            _entry("a02", "component_name", _CASE, "Comp-A", "", source="answer", source_ref="p11"),
            _entry("a03", "component_name", _CASE, "Comp-B", "", source="answer", source_ref="p12"),
            _entry("a04", "component_name", _CASE, "Comp-C", "", source="answer", source_ref="p13"),
        ],
        "product": {
            "stream": "P-1",
            "component": "Comp-A",
            "purity": _entry("a05", "purity", _PRODUCT, 0.95, "fraction", basis="mole", source="drawing",
                             source_ref="p05"),
        },
        "values": [
            _entry("a06", "flow", _FEED, 1000, "kg/h", source="drawing", source_ref="p01"),
            _entry("a07", "composition", _FEED, {"Comp-A": 0.5, "Comp-B": 0.3, "Comp-C": 0.2}, "fraction",
                   basis="mass", source="drawing", source_ref="p02"),
            _entry("a08", "temperature", _FEED, 40, "C", source="drawing", source_ref="p03"),
            _entry("a09", "pressure", _FEED, 5, "bar", pressure_basis="gauge", source="drawing",
                   source_ref="p04"),
            _entry("a10", "pressure_drop", {"kind": "unit", "label": "H-1"}, None, "kPa", source="DEFAULT",
                   rule="defaults.csv row <row_id>"),
        ],
        "columns": [
            {
                "label": "COL-1",
                "stages": "not given",
                "feed_stage": "not given",
                "condenser_type": _entry("a11", "condenser_type", _CONDENSER, "total", "", source="drawing",
                                         source_ref="p06"),
            },
        ],
    }


def answers_full() -> dict[str, Any]:
    """A made-up answer sheet that uses every key of the format."""
    sheet = answers_example()
    sheet["version"] = 2
    sheet["status"] = "draft"
    sheet["values"].append(
        _entry("a12", "temperature", {"kind": "unit", "label": "H-1", "port": "outlet"}, 120.5, "C",
               source="answer", source_ref="p14"))
    sheet["columns"][0]["stages"] = _entry("a13", "stage_count", {"kind": "column", "label": "COL-1"}, 20, "",
                                           stage_basis="theoretical", source="answer", source_ref="p15")
    sheet["answers_to_questions"] = [
        {"id": "q01", "answer": "not given"},
        {"id": "q02", "answer": _entry("a14", "feed_stage", {"kind": "column", "label": "COL-2"}, 8, "",
                                       stage_basis="trays", source="answer", source_ref="p16")},
        {"id": "q03", "answer": _entry("a15", "composition", {"kind": "stream", "label": "F-2", "role": "feed"},
                                       {"Comp-B": 0.25, "Comp-C": 0.75}, "fraction", basis="mole",
                                       source="answer", source_ref="p17")},
    ]
    return sheet


_LIT = "lit:an invented handbook, p. 1"


def reactions_full() -> dict[str, Any]:
    """A made-up reactions file that uses every optional key of the format."""
    return {
        "format": "s2s-reactions-1",
        "case": "example",
        "version": 1,
        "reactions": [
            {
                "name": "Rxn-1",
                "type": "kinetic",
                "stoichiometry": {"Comp-A": -1, "Comp-B": -2, "Comp-C": 1},
                "base_component": "Comp-A",
                "kinetics": {
                    "form": "r = k0 * exp(-Ea_over_R / T) * c_A * c_B^0.5",
                    "orders": {"Comp-A": 1, "Comp-B": 0.5},
                    "regime": "heterogeneous_catalytic",
                    "rate_basis": "catalyst_mass",
                    "reactor": {"unit_id": "R-1", "catalyst": "unknown", "provenance": _LIT,
                                "note": "an invented reactor note"},
                    "nominal": "set-1",
                    "parameter_sets": [
                        {
                            "id": "set-1",
                            "role": "measured",
                            "constants": {
                                "k0": {"value": 1250.5, "unit": "m3/(kg s)"},
                                "Ea_over_R": {"value": 9500.25, "unit": "K"},
                            },
                            "fitted_range": {
                                "temperature": {"min": 300.5, "max": 450.5, "unit": "C"},
                                "pressure": {"max": 30.5, "unit": "bar"},
                                "other": [{"min": 0.5, "max": 2.5, "unit": "1/h", "quantity": "space velocity"}],
                                "note": "an invented range note",
                            },
                            "provenance": _LIT,
                            "note": "an invented set note",
                        },
                        {
                            "id": "set-2",
                            "role": "converted",
                            "constants": {
                                "k0": {"value": 0.35, "unit": "m3/(kg s)"},
                                "Ea_over_R": {"value": 9400.75, "unit": "K"},
                            },
                            "fitted_range": "unknown",
                            "provenance": "derived:from set-1",
                        },
                    ],
                    "provenance": _LIT,
                    "confidence": 0.75,
                    "note": "an invented law note",
                    "policy": "an invented policy",
                },
                "conversion": {"value": 0.65, "unit": "fraction", "provenance": _LIT, "confidence": 0.5,
                               "role": "reference"},
            },
            {
                "name": "Rxn-2",
                "type": "conversion",
                "stoichiometry": {"Comp-C": -1, "Comp-A": 1},
                "base_component": "Comp-C",
                "conversion": {"value": 0.9, "unit": "fraction", "provenance": "user"},
            },
        ],
        "limits": [
            {"id": "lim-1", "quantity": "temperature", "location": {"kind": "unit", "label": "R-1"}, "bound": "max",
             "value": 480.5, "unit": "C", "provenance": _LIT},
            {"id": "lim-2", "quantity": "pressure", "location": {"kind": "unit", "label": "R-1", "port": "outlet"},
             "bound": "min", "value": 1.5, "unit": "bar", "pressure_basis": "gauge", "provenance": "user"},
        ],
    }
