"""The case workbook: the user's form of ``answers.json`` and ``reactions.json``, and its
converter; and the source workbook ``source_{case}.xlsx``, the user's form of ``source.json``
with the image's part of ``drawing.json`` (its four sheets: ``source``, one row with the case,
the citation and the image's file name and SHA-256; ``lines``, one row per line of the
values; ``parts``, the parts of a value that is an object or a list; ``not_given``, the rows
that the source does not give).

A person fills one Excel workbook, ``case_{case}.xlsx``, in place of writing the two JSON
files by hand. The JSON files stay the files of record; a workbook is their twin, and the
formats ``s2s-answers-1`` and ``s2s-reactions-1`` do not change. The converter checks form
only: after ``to-json`` the real loaders (``spec_loop.answers.load_answers`` and
``reaction_step.read_reactions``) run on the files it wrote.

Commands (``python -m sketch2sim.optim.case_sheet COMMAND``)::

    new DEST                                        the empty workbook
    source-new DEST                                 the empty source workbook
    check WORKBOOK                                  read and check it; write nothing
    to-json WORKBOOK --out FOLDER [--source-sheet FILE]
                                                    answers.json, reactions.json (when the
                                                    workbook holds a reaction) and the
                                                    record sheet_conversion.json; with the
                                                    source file, an empty
                                                    source_sheet_sha256 is filled from it
    case-to-json --case-workbook FILE --out FOLDER --source-sheet FILE
                                                    a whole case: the same files, into a
                                                    folder of fixed names
    case-to-json --case-workbook FILE --out FOLDER --source-workbook FILE --image FILE
                                                    a whole case with its source workbook:
                                                    also source.json and drawing.json
    from-json --answers FILE [--reactions FILE] [--record FILE] [--empty-pin] DEST
                                                    the workbook that holds the two files
                                                    (with --empty-pin, its cell
                                                    source_sheet_sha256 left empty)
    source-from-json --source FILE --drawing FILE [--image-file TEXT] DEST
                                                    the source workbook that holds the
                                                    source file and the image's part of
                                                    the drawing record
    roundtrip --answers FILE [--reactions FILE]     from-json, then to-json, in memory
    compare --workbook WORKBOOK --answers FILE [--reactions FILE] [--empty-pin]
                                                    the workbook's content against files
    source-compare --workbook WORKBOOK --source FILE [--drawing FILE]
                                                    the source workbook's content against
                                                    the files
    self-check                                      the converter's own check, in memory

The workbook form
-----------------

Every sheet is one plain table: its header row is row 1 and its rows start at row 2; the
sheets ``case`` and ``product`` have one row, row 2. An empty cell means that the key is
absent. Rows keep their order: it is the order of a list and of a mapping's keys. The
converter writes each object's keys in the order of ``ANSWERS_FORMAT.md``,
``USER_SHEET.md`` 2.2 and ``design_basis.py``. The audit columns stand at the right of each
table, in grey. Each header cell carries a one-line note. A column with a closed list has a
dropdown of that list; a text column is formatted as text, so that a label is never read as
a date or a number. The literal ``not given`` is typed as text.

``case``
    ``case``, ``answers_version``, ``reactions_version`` (each file counts its own
    version), ``status``, ``source_sheet_sha256``, ``package`` (``not given`` or the name
    of the property package), and the package entry's audit cells ``package_id``,
    ``package_source``, ``package_source_ref``, ``package_rule``.
``components``
    One row per component: ``value`` (its library name), then ``id``, ``source``,
    ``source_ref``, ``rule``. Its place is always the case.
``product``
    ``stream``, ``component``, ``purity`` and the purity entry's audit cells. The purity's
    place is the product stream, its basis mole, its unit the fraction.
``values``
    One row per answer entry: ``quantity``, ``kind``, ``label``, ``role``, ``port``,
    ``part``, ``value``, ``unit``, ``basis``, ``pressure_basis``, ``stage_basis``, then
    ``id``, ``source``, ``source_ref``, ``rule``. A composition has an empty value cell and
    its fractions on ``compositions``. A DEFAULT row has an empty value cell (the value
    null). A quantity without a unit has an empty unit cell.
``compositions``
    One row per fraction: ``entry_id`` (the id of a composition row of ``values`` or of
    ``answers_to_questions``), ``component``, ``fraction``. A zero is typed 0.
``columns``
    One row per column: ``label``, then ``stages``, ``feed_stage`` and ``condenser_type``,
    each ``not given`` or the id of the ``values`` row that holds that entry. Such a row
    belongs to the column and is not written under ``values``; a ``values`` row of a stage
    count, a feed stage or a condenser type that no column names is refused.
``answers_to_questions``
    ``question_id``, then ``not given`` in ``answer``, or the cells of ``values`` for the
    answer entry. Each row has its id and its answer.
``reactions``
    One row per reaction: ``name``, ``type``, ``base_component``, the kinetics' cells
    (``form``, ``regime``, ``rate_basis``, ``nominal``, ``confidence``, ``policy``), the
    reactor's cells (``reactor_unit_id``, ``catalyst``: true, false or unknown), the
    conversion's cells, then the provenance and note cells of each record.
``stoichiometry``, ``orders``
    ``reaction``, ``component``, ``number``.
``parameter_sets``
    ``reaction``, ``set_id``, ``role``, ``fitted_range`` (``unknown`` or ``ranges``), then
    ``fitted_range_note``, ``provenance``, ``note``.
``fitted_ranges``
    ``reaction``, ``set_id``, ``quantity`` (temperature, pressure or another name),
    ``min``, ``max``, ``unit``.
``constants``
    ``reaction``, ``set_id``, ``constant``, ``value``, ``unit``.
``limits``
    ``id``, ``quantity``, ``label``, ``port``, ``bound``, ``value``, ``unit``,
    ``pressure_basis``, ``provenance``. The place's kind is always the unit.

The source workbook
-------------------

``source`` has one row, row 2. ``lines`` has one row per line of ``values``, in its order:
the place's cells, and the value in ``value`` (a number, never a text) or ``value_text`` (a
text that does not read as a number), or in rows of ``parts`` when it is an object or a
list; an empty ``unit`` cell is the empty text. ``parts`` names its line by ``line_id``: the
elements of a list have the positions 1 to n, each once, and no key; each part of an object
has its key, and a part that is a list has one row per element, with the key and the
position. The positions alone give a list's order, never the order of the rows; the keys
of an object come in the order of their first rows. ``not_given`` has one row for each
value that the source does not give; an empty sheet is an empty list. The workbook writes
``value_added_in_copy`` as ``true`` or ``false``, and the reader also takes a real TRUE or
FALSE of Excel and the two words in any case of letters. An empty cell means that the key
is absent; the case and the citation, each line's id and its value are required, an id
appears once, and one line at most is classed production target. Where the loader's check
of the source format refuses a line, the line names the cell of the column at fault, or the
line's id cell. ``lines`` has its panes frozen at E2, the other sheets at A2; ``lines``,
``parts`` and ``not_given`` have an auto filter. Filter, do not sort: a hidden row is
refused, and a sort changes the order of the lines or of an object's keys.

A text cell holds no formula, and no text that a cell cannot keep: an empty text, a text
of spaces alone, a control character, a carriage return, a character that XML cannot hold,
an escape ``_xHHHH_`` of Excel's string tables. A cell of a name or a reference (an id, a
label, a component, a reaction's name, a set's id, a constant's name) holds no space at
either end. An id, a reaction's name, a limit's id, a question's id and a column's label
appear once.

Messages
--------

A command prints one JSON line per problem: a code, then the sheet and the cell, or the
file and the key path, or both (``from-json`` names the cell that it would write and the
key that the cell would hold). Where the code stands for a rule of the formats or of the
workbook, the line ends with that rule in words (key ``rule``): a value outside a list, a
key given twice, a text that a cell cannot keep, a space at an end of a name, a value given
as a text that reads as a number, a row that
no column names, a question without its id or its answer, a reactions file without its
version, a DEFAULT entry without its value key, keys in another order than the formats', a
reactions file without its limits.
It never prints a value, an id or a label of the sheet, and never a traceback.

Exit codes: 0 done; 2 a usage error; 3 refused; 4 the contents differ; 5 an internal error
of the converter; 6 equal in every value; the order of keys in an object differs from the
file compared, so the basis agent's prompt would show the same content in another order;
7 equal in every value that code reads; the reactions file's empty list of limits is
written in the other form, which the basis agent's prompt shows. Any refusal and any other
difference win over 7, and 7 wins over 6. ``from-json``, ``roundtrip`` and ``compare`` list
each object of another key order as a line ``key_order`` and the missing limits as a line
``absent_key``, each with its place, and end with one line of the two counts;
``from-json`` writes the workbook at 6 and at 7, and its record counts them.

Known limits
------------

A cell keeps no mark of int or float: a whole number written as a float (``40.0``, also
``-0.0``) comes back as an int, equal by value, and ``roundtrip`` and ``compare`` list its
place (code ``number_type``). openpyxl drops the characters ``x005F_`` from a text of the
workbook's string table as it reads it; such a text cannot be told from the shorter one.

A DEFAULT entry's value is written as null: its empty value cell reads back as null. A file
whose DEFAULT entry leaves the key ``value`` out gets no twin; ``from-json`` refuses it
(exit 3) and names the rule, because some code of the chain reads the missing key
otherwise than null. A new case loses nothing by this: every reader takes the null form.
"""

from __future__ import annotations

CONVERTER_VERSION = "1"
"""The version of the converter, written into each record it makes."""

__all__ = ["CONVERTER_VERSION"]
