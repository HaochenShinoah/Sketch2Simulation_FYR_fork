"""The catalogue of the two workbooks: their sheets, their columns and their closed lists.

The case workbook ``case_CASE.xlsx`` holds ``answers.json`` and ``reactions.json``
(:data:`SHEETS`); the source workbook ``source_CASE.xlsx`` holds ``source.json`` and the
image's part of ``drawing.json`` (:data:`SOURCE_SHEETS`).

Every sheet is one plain table: its header row is row 1, its rows start at row 2. The
sheets of single cells (``case`` and ``product``; ``source``) hold exactly one row. An empty
cell means that the key is absent; in the source workbook an empty unit cell is the empty
text. Rows keep their order: it gives the order of a list and the order of the keys of a
mapping that rows build (a composition, a stoichiometry, the orders, the constants of a set,
the named parts of a source line's value). In the source workbook's sheet ``parts`` the
positions alone give the order of a list's elements, never the order of the rows.

The closed lists are imported, never copied: from the loader of the answer sheet
(:mod:`sketch2sim.optim.spec_loop.answers`), from the Literal types and the fields of the
models of :mod:`sketch2sim.optim.design_basis`, and from :mod:`sketch2sim.optim.reaction_step`.
Three lists are the exceptions. Two lists of the limits: the reader ``read_reactions``
holds them inside its function, with no module-level name to import, so they stand here
(:data:`LIMIT_QUANTITIES`, :data:`LIMIT_BOUNDS`), and a stand-in test holds them against
what the reader accepts and refuses. And the word of a source line's ``reading``
(:data:`READINGS`), which the loader names inline in ``check_against_source``: the
self-check and a stand-in test hold it against that check 2.

The key orders of the two JSON formats are those of ``ANSWERS_FORMAT.md`` and of
``USER_SHEET.md`` 2.2 (the answer sheet, the limits), and the field orders of the models of
``design_basis.py`` (each record of a reaction), read from the models themselves.
"""

from __future__ import annotations

import typing
from dataclasses import dataclass

from .. import design_basis as _basis
from .. import reaction_step as _reactions
from ..spec_loop import answers as _answers

__all__ = [
    "ANSWERS_FORMAT",
    "AUDIT",
    "COUNT",
    "NUMBER",
    "REACTIONS_FORMAT",
    "SHEETS",
    "SOURCE_FORMAT",
    "SOURCE_SHEETS",
    "TEXT",
    "VALUE",
    "WORD",
    "Column",
    "Sheet",
    "sheet",
    "source_sheet",
    "unit_list",
    "value_kind",
]

# -- the formats and their words, imported -----------------------------------------------

ANSWERS_FORMAT = _answers.ANSWERS_FORMAT_ID
REACTIONS_FORMAT = _reactions.FORMAT
NOT_GIVEN = _answers.NOT_GIVEN
UNKNOWN = _basis.UNKNOWN
DEFAULT_SOURCE = "DEFAULT"
"""The source of a DEFAULT row (``ANSWERS_FORMAT.md``): its value is null, and its value
cell is empty."""
if DEFAULT_SOURCE not in _answers.SOURCES:  # pragma: no cover - a change of the loader
    raise ImportError("the loader's sources no longer hold DEFAULT")

SPEC_QUANTITIES: tuple[str, ...] = tuple(_answers.SPEC_QUANTITIES)
STAGE_QUANTITIES: tuple[str, ...] = tuple(_answers.STAGE_QUANTITIES)
COMPOSITION = "composition"
"""The quantity whose value is a mapping of component to fraction (sheet compositions)."""
if COMPOSITION not in SPEC_QUANTITIES:  # pragma: no cover - a change of the loader
    raise ImportError("the loader's quantities no longer hold composition")

NO_UNIT_QUANTITIES: tuple[str, ...] = tuple(
    q for q in SPEC_QUANTITIES if tuple(_answers.UNITS[q]) == ("",)
)
"""Quantities whose only unit is the empty text: their unit cell stays empty."""
TEXT_QUANTITIES: tuple[str, ...] = tuple(
    q for q in NO_UNIT_QUANTITIES if q not in STAGE_QUANTITIES
)
"""Quantities whose value is a text (a condenser type, a package, a component)."""


def _units(*quantities: str) -> tuple[str, ...]:
    seen: list[str] = []
    for quantity in quantities:
        for unit in _answers.UNITS[quantity]:
            if unit and unit not in seen:
                seen.append(unit)
    return tuple(seen)


ENTRY_UNITS = _units(*SPEC_QUANTITIES)
PLACE_KINDS = tuple(_answers.PLACE_KINDS)
ROLES = tuple(_answers.ROLES)
PORTS = tuple(_answers.PORTS)
PARTS = tuple(_answers.PARTS)
BASES = tuple(_answers.BASES)
PRESSURE_BASES = tuple(_answers.PRESSURE_BASES)
STAGE_BASES = tuple(_answers.STAGE_BASES)
SOURCES = tuple(_answers.SOURCES)
STATUSES = tuple(_answers.STATUSES)


def _literal(model: type, name: str) -> tuple[str, ...]:
    return tuple(typing.get_args(model.model_fields[name].annotation))


REACTION_TYPES = _literal(_basis.Reaction, "type")
REGIMES = _literal(_basis.Kinetics, "regime")
RATE_BASES = _literal(_basis.Kinetics, "rate_basis")
SET_ROLES = _literal(_basis.ParameterSet, "role")

TRUE_WORD = "true"
FALSE_WORD = "false"
CATALYST_WORDS = (TRUE_WORD, FALSE_WORD, UNKNOWN)
"""The catalyst cell: true, false or unknown, written as true, false or "unknown"."""
RANGES_WORD = "ranges"
FITTED_RANGE_WORDS = (UNKNOWN, RANGES_WORD)
"""The fitted-range cell of a set: unknown, or ranges (its rows in sheet fitted_ranges)."""

OWN_RANGE_SLOTS: tuple[str, ...] = tuple(
    name
    for name, field in _basis.FittedRange.model_fields.items()
    if _basis.Bounds in typing.get_args(field.annotation)
)
"""The quantities of a fitted range with a slot of their own (temperature, pressure);
a row of another quantity is one of the range's ``other`` ranges."""

CASE_KIND = "case"
STREAM_KIND = "stream"
PRODUCT_ROLE = "product"
PURITY_BASIS = "mole"
"""The purity is a mole fraction at the product stream (``ANSWERS_FORMAT.md``)."""
(PURITY_UNIT,) = _answers.UNITS["purity"]
if CASE_KIND not in PLACE_KINDS or STREAM_KIND not in PLACE_KINDS:  # pragma: no cover
    raise ImportError("the loader's kinds no longer hold case and stream")
if PRODUCT_ROLE not in ROLES or PURITY_BASIS not in BASES:  # pragma: no cover
    raise ImportError("the loader's roles or bases changed")

LIMIT_QUANTITIES = ("temperature", "pressure")
"""The quantities of a limit, as ``read_reactions`` accepts them (held inside that
function; a stand-in test holds this list against the reader)."""
LIMIT_BOUNDS = ("max", "min")
"""The bounds of a limit, as ``read_reactions`` accepts them (held inside that function;
a stand-in test holds this list against the reader)."""
LIMIT_UNITS = _units(*LIMIT_QUANTITIES)
LIMIT_KIND = "unit"
"""The kind of a limit's location: always a unit (``USER_SHEET.md`` 2.2)."""
if LIMIT_KIND not in PLACE_KINDS:  # pragma: no cover - a change of the loader
    raise ImportError("the loader's kinds no longer hold unit")

# -- key orders ---------------------------------------------------------------------------

ANSWERS_KEYS = (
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
)
ENTRY_KEYS = (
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
)
LOCATION_KEYS = ("kind", "label", "role", "port", "part")
PRODUCT_KEYS = ("stream", "component", "purity")
COLUMN_KEYS = ("label", "stages", "feed_stage", "condenser_type")
COLUMN_QUANTITY = {"stages": "stage_count", "feed_stage": "feed_stage", "condenser_type": "condenser_type"}
"""The quantity of the entry under each key of a column (``check_answers``)."""
QUESTION_KEYS = ("id", "answer")
REACTIONS_KEYS = ("format", "case", "version", "reactions", "limits")
LIMIT_KEYS = ("id", "quantity", "location", "bound", "value", "unit", "pressure_basis", "provenance")
LIMIT_LOCATION_KEYS = ("kind", "label", "port")


def _fields(model: type) -> tuple[str, ...]:
    return tuple(model.model_fields)


REACTION_KEYS = _fields(_basis.Reaction)
KINETICS_KEYS = _fields(_basis.Kinetics)
REACTOR_KEYS = _fields(_basis.ReactorBinding)
SET_KEYS = _fields(_basis.ParameterSet)
CONSTANT_KEYS = _fields(_basis.Constant)
RANGE_KEYS = _fields(_basis.FittedRange)
BOUNDS_KEYS = _fields(_basis.Bounds)
OTHER_BOUNDS_KEYS = _fields(_basis.OtherBounds)
CONVERSION_KEYS = _fields(_basis.ReferenceConversion)

KINETICS_COLUMNS = {
    "form": "form",
    "regime": "regime",
    "rate_basis": "rate_basis",
    "nominal": "nominal",
    "provenance": "kinetics_provenance",
    "confidence": "confidence",
    "note": "kinetics_note",
    "policy": "policy",
}
"""The fields of a kinetics record held in a cell of sheet reactions; ``orders``,
``reactor`` and ``parameter_sets`` are held by their own rows and cells."""
KINETICS_ROWS = ("orders", "reactor", "parameter_sets")
REACTOR_COLUMNS = {
    "unit_id": "reactor_unit_id",
    "catalyst": "catalyst",
    "provenance": "reactor_provenance",
    "note": "reactor_note",
}
CONVERSION_COLUMNS = {
    "value": "conversion_value",
    "unit": "conversion_unit",
    "provenance": "conversion_provenance",
    "confidence": "conversion_confidence",
    "role": "conversion_role",
}
SET_COLUMNS = {
    "id": "set_id",
    "role": "role",
    "fitted_range": "fitted_range",
    "provenance": "provenance",
    "note": "note",
}
"""The fields of a parameter set held in a cell of sheet parameter_sets; ``constants`` is
held by rows of sheet constants."""

FORMAT_KEYS = frozenset(
    ANSWERS_KEYS
    + ENTRY_KEYS
    + LOCATION_KEYS
    + PRODUCT_KEYS
    + COLUMN_KEYS
    + QUESTION_KEYS
    + REACTIONS_KEYS
    + LIMIT_KEYS
    + REACTION_KEYS
    + KINETICS_KEYS
    + REACTOR_KEYS
    + SET_KEYS
    + CONSTANT_KEYS
    + RANGE_KEYS
    + OTHER_BOUNDS_KEYS
    + CONVERSION_KEYS
)
"""Every key name of the two formats. A message names a key only if it is one of these;
any other key (a component, a constant's name) is named by its position."""
DATA_KEYED = frozenset({"value", "stoichiometry", "orders", "constants"})
"""The keys whose mapping is keyed by names of the case: a message names its keys by
their position only."""

# -- columns and sheets -------------------------------------------------------------------

TEXT = "text"
"""A text cell, formatted as text ('@')."""
WORD = "word"
"""A text cell from a dropdown of a closed list, formatted as text ('@')."""
NUMBER = "number"
"""A number cell."""
COUNT = "count"
"""A number cell that holds a whole number, written as an int."""
VALUE = "value"
"""The value of an answer entry: a number, or a text for a text quantity, or empty for a
composition, whose fractions are rows of sheet compositions."""
KINDS = (TEXT, WORD, NUMBER, COUNT, VALUE)
AUDIT = "audit"


@dataclass(frozen=True)
class Column:
    """One column of a sheet: its header, its kind, its one-line note and its list.
    ``trimmed``: a name or a reference, which holds no space at either end.
    ``no_number_text``: a text column that refuses a text that reads as a number (a value
    given as a text in the source workbook). ``flag``: the one flag cell of the source
    workbook, which takes a real TRUE or FALSE of Excel, or a word of its list in any case of
    letters (amendment 231, 231.9 item 4: the one message on the layout, B.4)."""

    name: str
    kind: str
    note: str
    choices: tuple[str, ...] = ()
    audit: bool = False
    width: int = 16
    trimmed: bool = False
    no_number_text: bool = False
    flag: bool = False


@dataclass(frozen=True)
class Sheet:
    """One sheet: a plain table; ``single`` when it holds exactly one row of cells. The
    handling of the source workbook's sheets (amendment 231, 231.10: the one message on the
    layout, C): ``freeze``, the cell at which the panes are frozen; ``auto_filter``, a filter
    over the table's header and rows; ``growing_notes``, a note box whose height grows with
    its note. The case workbook keeps the defaults."""

    name: str
    columns: tuple[Column, ...]
    single: bool
    note: str
    freeze: str = "A2"
    auto_filter: bool = False
    growing_notes: bool = False

    def column(self, name: str) -> Column:
        for column in self.columns:
            if column.name == name:
                return column
        raise KeyError(name)

    @property
    def names(self) -> tuple[str, ...]:
        return tuple(column.name for column in self.columns)


def value_kind(quantity: object) -> str:
    """What the value cell of an answer entry of this quantity holds: ``composition``
    (empty; the fractions are rows of sheet compositions), ``text``, ``count`` (a whole
    number) or ``number`` (also for a quantity the cell does not name)."""
    if quantity == COMPOSITION:
        return COMPOSITION
    if quantity in TEXT_QUANTITIES:
        return TEXT
    if quantity in STAGE_QUANTITIES:
        return COUNT
    return NUMBER


def _audit(prefix: str = "") -> tuple[Column, ...]:
    return (
        Column(
            f"{prefix}id", TEXT, "Audit: the entry's id, unique in the file (for example a01).", audit=True, trimmed=True
        ),
        Column(
            f"{prefix}source",
            WORD,
            "Audit: drawing (printed on the drawing), answer (from the source) or DEFAULT (a rule of the code).",
            SOURCES,
            audit=True,
        ),
        Column(
            f"{prefix}source_ref",
            TEXT,
            "Audit: for drawing and answer, the id of the line of source.json the value comes from.",
            audit=True,
            trimmed=True,
        ),
        Column(
            f"{prefix}rule",
            TEXT,
            "Audit: for DEFAULT, the name of the rule; the value cell then stays empty.",
            audit=True,
            trimmed=True,
        ),
    )


_ENTRY_BODY = (
    Column("quantity", WORD, "What the value is: one quantity class of ANSWERS_FORMAT.md.", SPEC_QUANTITIES, width=18),
    Column("kind", WORD, "Where it is: a stream, a unit, a column, or the case.", PLACE_KINDS, width=10),
    Column("label", TEXT, "The label of the stream, unit or column as the drawing prints it.", trimmed=True),
    Column("role", WORD, "Streams only: feed, product or internal.", ROLES, width=10),
    Column("port", WORD, "Units only, optional: inlet or outlet.", PORTS, width=10),
    Column("part", WORD, "Columns only, optional: top, bottom, condenser or reboiler.", PARTS, width=11),
    Column(
        "value",
        VALUE,
        "A number; a text for a condenser type; empty for a composition (sheet compositions) and on a DEFAULT row.",
    ),
    Column("unit", WORD, "The unit; empty for a count, a condenser type, a package or a component.", ENTRY_UNITS, width=10),
    Column("basis", WORD, "A composition or a purity only: mole or mass.", BASES, width=10),
    Column("pressure_basis", WORD, "A pressure only: absolute or gauge.", PRESSURE_BASES, width=15),
    Column(
        "stage_basis",
        WORD,
        "A stage count or feed stage only, optional: trays (the default) or theoretical.",
        STAGE_BASES,
        width=13,
    ),
)

SHEETS: tuple[Sheet, ...] = (
    Sheet(
        "case",
        (
            Column("case", TEXT, "The case's label, the same as in source.json.", trimmed=True),
            Column("answers_version", COUNT, "The version of answers.json: 1, then 2, 3 ...", width=17),
            Column(
                "reactions_version",
                COUNT,
                "The version of reactions.json (each file counts its own); empty when the case has none.",
                width=18,
            ),
            Column("status", WORD, "draft, or confirmed by the user value by value.", STATUSES, width=12),
            Column(
                "source_sheet_sha256",
                TEXT,
                "The SHA-256 of the source.json that the answers come from (64 lowercase hex digits).",
                width=66,
            ),
            Column(
                "package",
                TEXT,
                "'not given' (the agent chooses), or the property package's name as HYSYS lists it.",
                width=18,
                trimmed=True,
            ),
            *_audit("package_"),
        ),
        single=True,
        note="The case: its label, the two versions, the status, the source sheet's hash, the package.",
    ),
    Sheet(
        "components",
        (
            Column("value", TEXT, "One component per row, as its HYSYS library name.", width=22, trimmed=True),
            *_audit(),
        ),
        single=False,
        note="The components, one per row; each is an answer entry at the case.",
    ),
    Sheet(
        "product",
        (
            Column("stream", TEXT, "The product stream's label on the drawing.", trimmed=True),
            Column("component", TEXT, "The product component, one of the components.", width=20, trimmed=True),
            Column("purity", NUMBER, "The product's purity as a mole fraction (for example 0.95)."),
            *_audit("purity_"),
        ),
        single=True,
        note="The product and its purity (a mole fraction at the product stream).",
    ),
    Sheet(
        "values",
        (*_ENTRY_BODY, *_audit()),
        single=False,
        note="One answer entry per row: the feed values, and the values a column sheet names.",
    ),
    Sheet(
        "compositions",
        (
            Column(
                "entry_id",
                TEXT,
                "The id of a row of quantity composition (sheet values or answers_to_questions).",
                trimmed=True,
            ),
            Column("component", TEXT, "A component of that composition.", width=22, trimmed=True),
            Column("fraction", NUMBER, "Its fraction; a zero is typed 0, and no cell stays empty."),
        ),
        single=False,
        note="The fractions of each composition, one row per component, in order.",
    ),
    Sheet(
        "columns",
        (
            Column("label", TEXT, "The column's label on the drawing.", trimmed=True),
            Column(
                "stages",
                TEXT,
                "'not given', or the id of the row of sheet values that gives the stage count.",
                trimmed=True,
            ),
            Column(
                "feed_stage",
                TEXT,
                "'not given', or the id of the row of sheet values that gives the feed stage.",
                trimmed=True,
            ),
            Column(
                "condenser_type",
                TEXT,
                "'not given', or the id of the row of sheet values that gives the condenser type.",
                width=18,
                trimmed=True,
            ),
        ),
        single=False,
        note="One distillation column per row; a given value is a row of sheet values, named by its id.",
    ),
    Sheet(
        "answers_to_questions",
        (
            Column(
                "question_id",
                TEXT,
                "The question's id in the failed run's questions.json, or failure:<run folder>.",
                trimmed=True,
            ),
            Column(
                "answer",
                WORD,
                "'not given', or leave empty and fill the answer's cells to the right.",
                (NOT_GIVEN,),
                width=12,
            ),
            *_ENTRY_BODY,
            *_audit(),
        ),
        single=False,
        note="Assisted answers only (after a failure, from version 2): one answered question per row.",
    ),
    Sheet(
        "reactions",
        (
            Column("name", TEXT, "The reaction's name; the other reaction sheets name it.", width=24, trimmed=True),
            Column("type", WORD, "kinetic or conversion.", REACTION_TYPES, width=11),
            Column(
                "base_component",
                TEXT,
                "The reactant on which the rate or the conversion is based.",
                width=18,
                trimmed=True,
            ),
            Column("form", TEXT, "The rate law in prose, naming each constant of its sets.", width=40),
            Column("regime", WORD, "The regime of the law.", REGIMES, width=22),
            Column("rate_basis", WORD, "The volume or mass the rate is per.", RATE_BASES, width=15),
            Column("reactor_unit_id", TEXT, "The reactor's label on the drawing.", width=16, trimmed=True),
            Column("catalyst", WORD, "true, false or unknown.", CATALYST_WORDS, width=10),
            Column("nominal", TEXT, "The id of the parameter set that the build uses.", width=10, trimmed=True),
            Column("confidence", NUMBER, "Optional: the confidence in the law, from 0 to 1.", width=11),
            Column("policy", TEXT, "Optional: the policy of the law."),
            Column("conversion_value", NUMBER, "A conversion reaction: the reference conversion.", width=17),
            Column("conversion_unit", TEXT, "Its unit.", width=16),
            Column("conversion_confidence", NUMBER, "Optional: the confidence in it, from 0 to 1.", width=21),
            Column("conversion_role", TEXT, "Optional: its role.", width=16),
            Column(
                "reactor_provenance",
                TEXT,
                "Audit: the source of the reactor's binding, as lit:<book>, PDF p. <n>.",
                audit=True,
                width=24,
            ),
            Column("reactor_note", TEXT, "Audit, optional: a note on the reactor's binding.", audit=True),
            Column(
                "kinetics_provenance",
                TEXT,
                "Audit: the source of the law, as lit:<book>, PDF p. <n>.",
                audit=True,
                width=24,
            ),
            Column("kinetics_note", TEXT, "Audit, optional: a note on the law.", audit=True),
            Column(
                "conversion_provenance",
                TEXT,
                "Audit: the source of the reference conversion.",
                audit=True,
                width=24,
            ),
        ),
        single=False,
        note="One reaction per row, with its kinetics record or its reference conversion.",
    ),
    Sheet(
        "stoichiometry",
        (
            Column("reaction", TEXT, "The reaction's name (sheet reactions).", width=24, trimmed=True),
            Column("component", TEXT, "A species of the reaction.", width=22, trimmed=True),
            Column("number", NUMBER, "Its coefficient: negative for a reactant, positive for a product."),
        ),
        single=False,
        note="The stoichiometry, one row per reaction and species, in order.",
    ),
    Sheet(
        "orders",
        (
            Column("reaction", TEXT, "The reaction's name (sheet reactions).", width=24, trimmed=True),
            Column("component", TEXT, "A species of the reaction.", width=22, trimmed=True),
            Column("number", NUMBER, "Its order in the rate law."),
        ),
        single=False,
        note="The orders of the rate law, one row per reaction and species, in order.",
    ),
    Sheet(
        "parameter_sets",
        (
            Column("reaction", TEXT, "The reaction's name (sheet reactions).", width=24, trimmed=True),
            Column("set_id", TEXT, "The set's id, unique in its reaction.", width=10, trimmed=True),
            Column("role", WORD, "Where the constants come from.", SET_ROLES, width=20),
            Column(
                "fitted_range",
                WORD,
                "unknown, or ranges: then each range is a row of sheet fitted_ranges.",
                FITTED_RANGE_WORDS,
                width=13,
            ),
            Column(
                "fitted_range_note",
                TEXT,
                "Audit, with ranges: the source of the ranges.",
                audit=True,
                width=20,
            ),
            Column("provenance", TEXT, "Audit: the set's source, as lit:<book>, PDF p. <n>.", audit=True, width=24),
            Column("note", TEXT, "Audit, optional: a note on the set.", audit=True),
        ),
        single=False,
        note="The parameter sets of each kinetic law, one row per set.",
    ),
    Sheet(
        "fitted_ranges",
        (
            Column("reaction", TEXT, "The reaction's name (sheet reactions).", width=24, trimmed=True),
            Column("set_id", TEXT, "The set's id (sheet parameter_sets, with fitted_range ranges).", width=10, trimmed=True),
            Column("quantity", TEXT, "temperature, pressure, or the name of another quantity.", width=14, trimmed=True),
            Column("min", NUMBER, "The lowest value of the range; empty when none is given.", width=10),
            Column("max", NUMBER, "The highest value of the range; empty when none is given.", width=10),
            Column("unit", TEXT, "The unit of min and max.", width=10),
        ),
        single=False,
        note="The ranges in which a set was fitted, one row per set and quantity.",
    ),
    Sheet(
        "constants",
        (
            Column("reaction", TEXT, "The reaction's name (sheet reactions).", width=24, trimmed=True),
            Column("set_id", TEXT, "The set's id (sheet parameter_sets).", width=10, trimmed=True),
            Column("constant", TEXT, "The constant's name, as the form names it.", width=12, trimmed=True),
            Column("value", NUMBER, "Its value, in the units the source gives."),
            Column("unit", TEXT, "Its unit, as the source gives it.", width=22),
        ),
        single=False,
        note="The constants of each parameter set, one row per constant, in order.",
    ),
    Sheet(
        "limits",
        (
            Column("id", TEXT, "The limit's id (for example lim01).", width=10, trimmed=True),
            Column("quantity", WORD, "temperature or pressure.", LIMIT_QUANTITIES, width=13),
            Column("label", TEXT, "The unit's label on the drawing.", trimmed=True),
            Column("port", WORD, "Optional: inlet or outlet.", PORTS, width=10),
            Column("bound", WORD, "max or min.", LIMIT_BOUNDS, width=10),
            Column("value", NUMBER, "The bound's value."),
            Column("unit", WORD, "Its unit.", LIMIT_UNITS, width=10),
            Column("pressure_basis", WORD, "A pressure only: absolute or gauge.", PRESSURE_BASES, width=15),
            Column(
                "provenance",
                TEXT,
                "Audit: the source of the limit, as lit:<book>, PDF p. <n>.",
                audit=True,
                width=24,
            ),
        ),
        single=False,
        note="The limits that the problem statement sets on a unit, one per row.",
    ),
)
"""The sheets of the case workbook, in the workbook's order."""

ANSWER_SHEETS = ("case", "components", "product", "values", "compositions", "columns", "answers_to_questions")
REACTION_SHEETS = (
    "reactions",
    "stoichiometry",
    "orders",
    "parameter_sets",
    "fitted_ranges",
    "constants",
    "limits",
)

_BY_NAME = {s.name: s for s in SHEETS}


def sheet(name: str) -> Sheet:
    """The sheet of that name."""
    return _BY_NAME[name]


# -- the source workbook ------------------------------------------------------------------

SOURCE_FORMAT = _answers.SOURCE_FORMAT_ID
QUANTITIES: tuple[str, ...] = tuple(_answers.QUANTITIES)
"""Every quantity class: those that may be a specification, then the comparison-only ones."""
SOURCE_CLASSES: tuple[str, ...] = tuple(_answers.SOURCE_CLASSES)
TARGET_CLASS = "production target"
"""The class of the one line, at most, that prints the flow of the target product: the
loader's ``check_source`` refuses a second one, and the reader names it at its cell."""
if TARGET_CLASS not in SOURCE_CLASSES:  # pragma: no cover - a change of the loader
    raise ImportError("the loader's classes no longer hold production target")
READINGS = ("user",)
"""The word of a line's ``reading`` (``ANSWERS_FORMAT.md``). The loader names it inline, in
``check_against_source``, with no list to import; the self-check ``source_readings`` and a
stand-in test hold it against that check."""
FLAG_WORDS = (TRUE_WORD, FALSE_WORD)
"""A line's ``value_added_in_copy``: true or false, written as true or false."""

SOURCE_KEYS = ("format", "case", "citation", "values", "not_given")
LINE_KEYS = (
    "id",
    "quantity",
    "place",
    "class",
    "value",
    "unit",
    "basis",
    "pressure_basis",
    "converted_from",
    "arithmetic",
    "reading",
    "value_added_in_copy",
    "note",
)
"""The keys of a line of ``values``, in the order of ``ANSWERS_FORMAT.md``; ``note`` last, a
key that the page does not name and a source may carry."""
PLACE_KEYS = LOCATION_KEYS
NOT_GIVEN_KEYS = ("quantity", "place", "answer")
DRAWING_KEYS = ("case", "source_sheet", "images")
FILE_KEYS = ("file", "sha256")
"""The keys of ``source_sheet`` and of ``images`` in the drawing record ``drawing.json``."""
SOURCE_FORMAT_KEYS = frozenset(SOURCE_KEYS + LINE_KEYS + PLACE_KEYS + NOT_GIVEN_KEYS + DRAWING_KEYS + FILE_KEYS)
"""Every key name of the source format and of the drawing record. A message names a key only
if it is one of these; any other key is named by its position. The keys of a value's parts
are always named by their position."""


_ROLE = "Required for a stream: feed, product or internal. Empty for the other kinds."


def _place_columns(label_note: str, role_note: str = _ROLE) -> tuple[Column, ...]:
    return (
        Column("kind", WORD, "Where it is: a stream, a unit, a column, or the case.", PLACE_KINDS, width=10),
        Column("label", TEXT, label_note, trimmed=True),
        Column("role", WORD, role_note, ROLES, width=10),
        Column("port", WORD, "Units only, optional: inlet or outlet.", PORTS, width=10),
        Column("part", WORD, "Columns only, optional: top, bottom, condenser or reboiler.", PARTS, width=11),
    )


def _either(words: tuple[str, ...]) -> str:
    """Words of a list in a sentence: ``a, b or c``."""
    return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " or " + words[-1]


def unit_list() -> str:
    """The units that an answer's quantity takes, from ``UNITS`` of the loader, each quantity
    apart: ``QUANTITY unit, unit; QUANTITY unit; ...``, the empty unit written as the word
    empty (the note of the column unit of sheet lines)."""
    return "; ".join(
        f"{quantity} " + ", ".join(unit if unit else "empty" for unit in units)
        for quantity, units in _answers.UNITS.items()
    )


_SOURCE_LABEL = "The label as the drawing prints it, or the name the source gives where the drawing prints none."
_CASE_LABEL = "For kind case: the case label, the same text as the cell case of sheet source (no code checks this)."
# the answer check holds a cited line's place against the entry's location, and the package and the
# components carry the location of kind case with the case workbook's case (the code wins)
_LINE_CASE_LABEL = (
    "For kind case: the case label, the same text as the cell case of sheet source (the answer check compares it"
    " only on a line that an answer cites, as the package and the components do)."
)
_LINE_LABEL = (
    f"{_SOURCE_LABEL} It is the same text as the label of the case workbook's entry that cites this line: the answer"
    f" check compares the two places. {_LINE_CASE_LABEL}"
)
_NOT_GIVEN_LABEL = f"{_SOURCE_LABEL} {_CASE_LABEL}"
_NOTES = {
    "case": (
        "The case's label: the name of the case folder, and the same text as the cell case of the case workbook. The"
        " run stops when the three differ."
    ),
    "image_file": (
        "The drawing's image in the case folder: downloads/CASE.png, where CASE is the case label. The converter"
        " writes this text into drawing.json. No check reads the name: the run checks the image by its SHA-256 alone."
    ),
    "id": (
        "The line's id, unique in the file. For a new case: type p01 in the first row and drag it down; Excel counts"
        " p02, p03 and so on. Once an id is named elsewhere (source_ref of the case workbook, converted_from, sheet"
        " parts), never change it: give a new line a new id, and never renumber by a second drag."
    ),
    "class": (
        "specification, comparison only, or production target (one line at most: the printed flow of the target"
        f" product). A line of quantity {_either(_answers.COMPARISON_QUANTITIES)} is never a specification: the check"
        " refuses it. A printed value of F1 to F10 of USER_SHEET.md (for example an internal flow or a solved result)"
        " is comparison only too; no code checks that."
    ),
    "value": (
        "The value, when it is a number. Type the number alone: no unit, no % sign, no formula. Every line needs a"
        " value: a number here, a text in value_text, or rows in sheet parts for a composition or a list (then both"
        " value cells stay empty). A line that an answer cites holds the same number as the answer."
    ),
    "value_text": (
        f"The value, when it is a text: a name, or {_either(_answers.CONDENSER_TYPES)} for a condenser_type. Never a"
        " number."
    ),
    "unit": (
        "The unit as printed; an empty cell is the empty unit. An answer may cite the line only if the unit fits its"
        f" quantity: {unit_list()}. Else, for a specification line, add a converted line (see converted_from). The"
        " code refuses no line for this."
    ),
    "basis": (
        "A composition or a purity: mole or mass. An answer that cites the line carries the same basis. The product"
        " purity of the case workbook is always mole: convert a mass purity in a second line (see converted_from)."
    ),
    "pressure_basis": (
        "A pressure only, never a pressure_drop: absolute or gauge. An answer that cites the line carries the same"
        " pressure basis."
    ),
    "converted_from": (
        "Fill it only on a converted line: the id of the line in this sheet whose printed value was converted (a"
        " unit, a percent, a mass basis, or component flows turned into fractions). A filled cell makes the line a"
        " converted line: then arithmetic is required, and the id must stand in column id."
    ),
    "arithmetic": "Required on a converted line: the conversion written out, for example 12.5 / 100 = 0.125.",
    "reading": (
        "user, when the value is your own reading and not printed in the source (always for the HYSYS component"
        " names and the package that you choose). Empty for a printed value. The answer check reads it: an answer"
        " with source drawing may not point to such a line."
    ),
    "value_added_in_copy": (
        "Optional: true when the source names the line without its value and this copy adds the value from the cited"
        " source. Leave empty otherwise. The converter writes the JSON value true or false."
    ),
    "line_id": (
        "The id of the line (sheet lines) whose value is made of these parts. Keep the rows of one line together. The"
        " elements of a list are ordered by position; the names of a set of named values keep the order of their"
        " rows."
    ),
    "key": (
        "The name of the part in a set of named values (for example a component of a composition). When that named"
        " value is a list, write the name on each element's row, with its position. Leave it empty only when the"
        " whole value is a list."
    ),
    "position": "The element's place in a list: 1, 2, 3 and so on. Leave it empty for a single value under a key.",
    "part_value": "The part's value, when it is a number; a zero is typed 0.",
    "answer": (
        "not given (a short reason in brackets may follow), or the name of a DEFAULT rule of the code in the form"
        " defaults.csv row ID or step_defaults.csv row ID. No check of the run reads this sheet: it records what the"
        " source does not give."
    ),
}
"""The notes of the source workbook's header cells (amendment 231, 231.8: the one message on
the layout, A), held against the code: the case labels (``answer_problems`` of the chain),
the place check and ``check_source`` of the loader, and ``UNITS``."""

SOURCE_SHEETS: tuple[Sheet, ...] = (
    Sheet(
        "source",
        (
            Column("case", TEXT, _NOTES["case"], trimmed=True),
            Column("citation", TEXT, "The source, as text: the book or the paper, and where in it.", width=40),
            Column("image_file", TEXT, _NOTES["image_file"], width=24, trimmed=True),
            Column(
                "image_sha256",
                TEXT,
                "The image's SHA-256 (64 lowercase hex digits); left empty, the converter fills it from the image.",
                width=66,
                trimmed=True,
            ),
        ),
        single=True,
        note="The source: the case, the citation, and the drawing's image with its SHA-256.",
        growing_notes=True,
    ),
    Sheet(
        "lines",
        (
            Column("id", TEXT, _NOTES["id"], width=10, trimmed=True),
            Column("quantity", WORD, "What the value is: one quantity class of ANSWERS_FORMAT.md.", QUANTITIES, width=18),
            *_place_columns(_LINE_LABEL),
            Column("class", WORD, _NOTES["class"], SOURCE_CLASSES, width=18),
            Column("value", NUMBER, _NOTES["value"]),
            Column("value_text", TEXT, _NOTES["value_text"], width=18, trimmed=True, no_number_text=True),
            Column("unit", TEXT, _NOTES["unit"], width=10, trimmed=True),
            Column("basis", WORD, _NOTES["basis"], BASES, width=10),
            Column("pressure_basis", WORD, _NOTES["pressure_basis"], PRESSURE_BASES, width=15),
            Column("converted_from", TEXT, _NOTES["converted_from"], audit=True, width=15, trimmed=True),
            Column("arithmetic", TEXT, _NOTES["arithmetic"], audit=True, width=30),
            Column("reading", WORD, _NOTES["reading"], READINGS, audit=True, width=10),
            Column("value_added_in_copy", WORD, _NOTES["value_added_in_copy"], FLAG_WORDS, audit=True, width=20,
                   flag=True),
            Column("note", TEXT, "Audit, optional: a note on the line.", audit=True, width=24),
        ),
        single=False,
        note="One line of the source per row, in the source's order: what it prints, where, and its class.",
        freeze="E2",
        auto_filter=True,
        growing_notes=True,
    ),
    Sheet(
        "parts",
        (
            Column("line_id", TEXT, _NOTES["line_id"], width=10, trimmed=True),
            Column("key", TEXT, _NOTES["key"], width=22, trimmed=True),
            Column("position", COUNT, _NOTES["position"], width=10),
            Column("value", NUMBER, _NOTES["part_value"]),
            Column("value_text", TEXT, "The part's value, when it is a text.", width=18, trimmed=True,
                   no_number_text=True),
        ),
        single=False,
        note="The parts of a value that is a set of named values or a list: one row per part, in order.",
        auto_filter=True,
        growing_notes=True,
    ),
    Sheet(
        "not_given",
        (
            Column(
                "quantity",
                WORD,
                "A value that a run needs and the source does not give: its quantity class.",
                QUANTITIES,
                width=18,
            ),
            # no check of the run reads a row of not_given, so nothing requires its role: the role note
            # says so in the words of the note of answer (the code wins)
            *_place_columns(_NOT_GIVEN_LABEL, _ROLE + " No check of the run reads this sheet."),
            Column("answer", TEXT, _NOTES["answer"], width=24, trimmed=True),
        ),
        single=False,
        note="The values that a run needs and the source does not give, one per row.",
        auto_filter=True,
        growing_notes=True,
    ),
)
"""The sheets of the source workbook ``source_CASE.xlsx``, in the workbook's order."""

_SOURCE_BY_NAME = {s.name: s for s in SOURCE_SHEETS}


def source_sheet(name: str) -> Sheet:
    """The sheet of the source workbook of that name."""
    return _SOURCE_BY_NAME[name]
