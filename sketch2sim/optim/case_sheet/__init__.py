"""The case workbook: the user's form of ``answers.json`` and ``reactions.json``, and its
converter.

A person fills one Excel workbook, ``case_{case}.xlsx``, in place of writing the two JSON
files by hand. The JSON files stay the files of record; a workbook is their twin, and the
formats ``s2s-answers-1`` and ``s2s-reactions-1`` do not change. The converter checks form
only: after ``to-json`` the real loaders (``spec_loop.answers.load_answers`` and
``reaction_step.read_reactions``) run on the files it wrote.

Commands (``python -m sketch2sim.optim.case_sheet COMMAND``)::

    new DEST                                        the empty workbook
    check WORKBOOK                                  read and check it; write nothing
    to-json WORKBOOK --out FOLDER [--source-sheet FILE]
                                                    answers.json, reactions.json (when the
                                                    workbook holds a reaction) and the
                                                    record sheet_conversion.json
    from-json --answers FILE [--reactions FILE] [--record FILE] DEST
                                                    the workbook that holds the two files
    roundtrip --answers FILE [--reactions FILE]     from-json, then to-json, in memory
    compare --workbook WORKBOOK --answers FILE [--reactions FILE]
                                                    the workbook's content against files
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
key given twice, a text that a cell cannot keep, a space at an end of a name, a row that
no column names, a question without its id or its answer, a reactions file without its
version or its limits, a DEFAULT entry without its value key, keys in another order than
the formats'. It never prints a value, an id or a label of the sheet, and never a
traceback. Exit codes: 0 done, 2 a usage error, 3 refused, 4 the contents differ, 5 an
internal error of the converter, 6 (``roundtrip`` and ``compare``) equal in every value;
the order of keys in an object differs from the file compared, so the basis agent's
prompt would show the same content in another order. Any other difference wins over 6;
each such object is a line ``key_order`` with its place, and the lines end with one line
of the counts. ``from-json`` writes no workbook in that case (exit 3).

Known limits
------------

A cell keeps no mark of int or float: a whole number written as a float (``40.0``, also
``-0.0``) comes back as an int, equal by value, and ``roundtrip`` and ``compare`` list its
place (code ``number_type``). openpyxl drops the characters ``x005F_`` from a text of the
workbook's string table as it reads it; such a text cannot be told from the shorter one.
"""

from __future__ import annotations

CONVERTER_VERSION = "1"
"""The version of the converter, written into each record it makes."""

__all__ = ["CONVERTER_VERSION"]
