"""The commands of the converter, as functions that return an exit code and the output
lines; :mod:`.__main__` parses the command line, prints the lines and exits.

Exit codes: 0 done; 2 a usage error (argparse's own); 3 refused (a problem of an input
file, of a path, of the workbook or of a loader, each named by a line); 4 the contents
differ (``roundtrip`` and ``compare``); 5 an internal error of the converter; 6 equal in
every value; the order of keys in an object differs from the file compared, so the basis
agent's prompt would show the same content in another order; 7 equal in every value that
code reads; the reactions file's empty list of limits is written in the other form, which
the basis agent's prompt shows. Any refusal and any other difference win over 7, and 7
wins over 6. ``from-json``, ``roundtrip`` and ``compare`` list each such object as a line
``key_order`` and the absence as a line ``absent_key``, each with its place, and end with
one line of the two counts (``counts``); ``from-json`` writes the workbook at 6 and at 7.

A command reads each input file once: the bytes that it converts are the bytes that it
hashes. It writes only the files that its command line names, each one created new (never
over an existing file), and it removes what it wrote when it stops part way. A path is
named by its role on the command line (``dest``, ``record``, ``out``) or by the fixed name
that the converter gives a file, never by a name that the user chose. No command prints a
value, an id or a label of the sheet, and none prints a traceback.

The pin ``source_sheet_sha256`` of the case sheet (amendment 226, 226.5 item 5, and
amendment 227, 227.3 items 1 and 2): with a source file given (``--source-sheet``), a typed
pin is checked against the file's SHA-256 and an empty one is filled with it, at its place
in the key order, and the record says which (``typed`` or ``filled``); without a source
file an empty pin stays a refusal (of the answers loader). A source file that fills an
empty pin must pass the source format's check (``check_source`` of the loader), each problem
named by its place. The record names the cell's way under ``source_sheet_sha256_cell``.
``from-json --empty-pin`` writes the workbook with the pin's cell empty, and ``compare
--empty-pin`` leaves the key out. ``case-to-json`` converts a whole case: its case workbook
with its source file (``--source-sheet``), into a folder of fixed names that it makes where
it is missing.
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from .. import reaction_step as _reactions
from ..spec_loop import answers as _answers
from . import CONVERTER_VERSION
from . import catalogue as cat
from .compare import compare_content
from .convert import ABSENT, ANSWERS, REACTIONS, Built, from_tables, to_tables
from .reader import WORKBOOK, read_workbook
from .tables import Problem, check_cells
from .writer import build_workbook, workbook_bytes

__all__ = [
    "ABSENT_KEY",
    "COMPARED",
    "DIFFERS",
    "INTERNAL",
    "KEY_ORDER",
    "LISTED",
    "OK",
    "RECORD_FORMAT",
    "REFUSED",
    "apply_pin",
    "dump",
    "fill_source_refs",
    "hold",
    "parse_json",
    "read_back",
    "run_case_to_json",
    "run_check",
    "run_compare",
    "run_from_json",
    "run_new",
    "run_roundtrip",
    "run_to_json",
    "without_pin",
]

RECORD_FORMAT = "s2s-sheet-conversion-1"
RECORD_NAME = "sheet_conversion.json"
ANSWERS_NAME = "answers.json"
REACTIONS_NAME = "reactions.json"
SOURCE_NAME = "source.json"
DRAWING_NAME = "drawing.json"
OUT_NAMES = (ANSWERS_NAME, REACTIONS_NAME, RECORD_NAME)
"""The fixed names of the files that ``to-json`` writes into its folder."""
CASE_OUT_NAMES = (SOURCE_NAME, ANSWERS_NAME, REACTIONS_NAME, DRAWING_NAME, RECORD_NAME)
"""The fixed names of the files that ``case-to-json`` writes into its folder (the source
file and the drawing record where the source comes from a workbook)."""
PIN = "source_sheet_sha256"
"""The key of the case sheet that pins the source file by its SHA-256."""
PIN_CELL = "source_sheet_sha256_cell"
"""The record's key for the way of the pin's cell: ``typed``, ``filled`` or ``left empty``."""
SOURCE = "source"
CONVERTER = "sketch2sim.optim.case_sheet"
OK, REFUSED, DIFFERS, INTERNAL, KEY_ORDER, ABSENT_KEY = 0, 3, 4, 5, 6, 7
LISTED = ("key_order", "absent_key")
"""The kinds that a comparison lists apart and counts in its closing line: an object whose
keys stand in another order, and a reactions file's missing ``limits`` against an empty
list. A DEFAULT entry without its ``value`` key is no such kind: it is refused, because
code reads it otherwise than a null value."""

COMPARED = ("quantity", "value", "unit", "basis", "pressure_basis")
"""The keys that an entry shares with its line of the source sheet (A.10), besides its
location, which equals the line's place. The self-check pins them to the answer check's."""

Lines = list[dict[str, Any]]


def dump(obj: Any) -> bytes:
    """The bytes of a JSON file: indent 2, ASCII only, one line feed at the end."""
    return (json.dumps(obj, indent=2, ensure_ascii=True) + "\n").encode("ascii")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _lines(problems: list[Problem]) -> Lines:
    return [p.line() for p in problems]


# -- reading -------------------------------------------------------------------------------


def _read(path: str | Path, file: str) -> tuple[bytes | None, list[Problem]]:
    """The bytes of an input file, read once; a file that cannot be read (missing, a
    folder, no permission) is named by its role."""
    try:
        return Path(path).read_bytes(), []
    except OSError:
        return None, [Problem("unreadable", file=file, where="file")]


def _pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("a key appears twice in one object")
        out[key] = value
    return out


def _no_constant(name: str) -> None:
    raise ValueError("NaN and Infinity are not JSON numbers")


def _finite_float(text: str) -> float:
    value = float(text)
    if not math.isfinite(value):
        raise ValueError("a number too large for a float")
    return value


def _finite_int(text: str) -> int:
    try:
        value = int(text)
        float(value)
    except (OverflowError, ValueError):
        raise ValueError("a number too large for a float") from None
    return value


def parse_json(data: bytes) -> Any:
    """The content of a JSON file's bytes, read as strictly as ``design_basis.load_json``
    reads a file: UTF-8, no NaN or Infinity, no number too large for a float, and no key
    twice in an object. Raises ``ValueError``."""
    try:
        return json.loads(
            data.decode("utf-8"),
            object_pairs_hook=_pairs,
            parse_constant=_no_constant,
            parse_float=_finite_float,
            parse_int=_finite_int,
        )
    except (UnicodeDecodeError, RecursionError):
        raise ValueError("not JSON that the converter reads") from None


def _load(path: str | Path, file: str) -> tuple[bytes | None, Any, list[Problem]]:
    data, problems = _read(path, file)
    if data is None:
        return None, None, problems
    try:
        return data, parse_json(data), []
    except ValueError:
        return data, None, [Problem("json", file=file, where="file")]


def _inputs(answers: str | Path, reactions: str | Path | None) -> tuple[list[dict[str, str]], Any, Any, list[Problem]]:
    """The two input files: their record entries (fixed name and SHA-256), their contents
    (``ABSENT`` for no reactions file), and the problems of reading them."""
    raw, data_a, problems = _load(answers, ANSWERS)
    inputs = [{"file": ANSWERS_NAME, "sha256": _sha256(raw)}] if raw is not None else []
    data_r: Any = ABSENT
    if reactions is not None:
        raw_r, data_r, more = _load(reactions, REACTIONS)
        problems += more
        if raw_r is not None:
            inputs.append({"file": REACTIONS_NAME, "sha256": _sha256(raw_r)})
    return inputs, data_a, data_r, problems


def read_back(source: str | Path | bytes) -> tuple[Built | None, list[Problem]]:
    """Read a workbook (a path, or the bytes of an .xlsx file) as ``check`` reads it: its
    form, its cells and its structure; and the two files that it holds."""
    if not isinstance(source, bytes):
        source, problems = _read(source, WORKBOOK)
        if source is None:
            return None, problems
    tables, problems = read_workbook(source)
    if not tables:
        return None, problems
    problems += check_cells(tables)
    built = from_tables(tables)
    return built, problems + built.problems


# -- writing -------------------------------------------------------------------------------


def _same_file(a: str | Path, b: str | Path) -> bool:
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def _create(path: Path, data: bytes, role: str, written: list[Path]) -> Problem | None:
    """Create a new file that holds ``data``, never over an existing one. The path goes on
    ``written`` before the first byte, so that a write that fails part way is removed."""
    try:
        handle = open(path, "xb")  # noqa: SIM115 - closed below, after the path is noted
    except FileExistsError:
        return Problem("exists", where=role)
    except OSError:
        return Problem("unwritable", where=role)
    written.append(path)
    try:
        with handle:
            handle.write(data)
    except OSError:
        return Problem("unwritable", where=role)
    return None


def _remove(paths: list[Path]) -> None:
    for path in reversed(paths):
        try:
            if path.is_dir():
                path.rmdir()  # only a folder that the command made, and only when empty
            else:
                path.unlink(missing_ok=True)
        except OSError:
            pass


def _make_folder(folder: Path, made: list[Path]) -> Problem | None:
    """Make ``folder`` and the folders above it that are missing; each one made goes on
    ``made``, the highest first."""
    missing = []
    for part in [folder, *folder.parents]:
        if part.exists():
            break
        missing.append(part)
    for part in reversed(missing):
        try:
            part.mkdir()
        except OSError:
            return Problem("unwritable", where="out")
        made.append(part)
    return None


# -- in memory -----------------------------------------------------------------------------


def _differences(answers: Any, reactions: Any, built: Built) -> tuple[list[Problem], list[Problem]]:
    out, kinds = compare_content(answers, built.answers, ANSWERS)
    if reactions is ABSENT or built.reactions is ABSENT:
        if (reactions is ABSENT) != (built.reactions is ABSENT):
            out.append(Problem("absent" if built.reactions is ABSENT else "extra", file=REACTIONS, where="file"))
    else:
        more, more_kinds = compare_content(reactions, built.reactions, REACTIONS)
        out += more
        kinds += more_kinds
    return out, kinds


def _code(out: Lines, kinds: Lines) -> int:
    """The exit code of a comparison: any difference wins (``DIFFERS``); else the limits
    absence gives ``ABSENT_KEY``; else a key order alone gives ``KEY_ORDER``; else ``OK``
    (a number whose type changed is no difference)."""
    if out:
        return DIFFERS
    if any(line["code"] == "absent_key" for line in kinds):
        return ABSENT_KEY
    if any(line["code"] == "key_order" for line in kinds):
        return KEY_ORDER
    return OK


def _tally(kinds: Lines) -> dict[str, int]:
    """The count of each kind in ``LISTED``."""
    return {code: sum(1 for line in kinds if line["code"] == code) for code in LISTED}


def _counts(kinds: Lines) -> Lines:
    """The closing line of the counts of the kinds in ``LISTED``, when one is listed."""
    counts = _tally(kinds)
    return [{"code": "counts", **counts}] if any(counts.values()) else []


def _listed(kinds: Lines) -> Lines:
    """The lines of the kinds in ``LISTED``, then their counts."""
    return [line for line in kinds if line["code"] in LISTED] + _counts(kinds)


def hold(answers: Any, reactions: Any) -> tuple[bytes | None, Lines, Lines, int]:
    """The workbook that holds the two files, made and read back in memory: its bytes, the
    differences of what it reads back, the places listed apart (``number_type``,
    ``key_order``, ``absent_key``), and the exit code (``OK``, ``DIFFERS``, ``ABSENT_KEY``,
    ``KEY_ORDER``, or ``REFUSED`` with the problems as the differences)."""
    tables, problems = to_tables(answers, reactions)
    if problems:
        return None, _lines(problems), [], REFUSED
    data = workbook_bytes(build_workbook(tables))
    built, problems = read_back(data)
    if built is None or problems:
        return None, _lines(problems), [], REFUSED
    out, kinds = _differences(answers, reactions, built)
    out_lines, kind_lines = _lines(out), _lines(kinds)
    return data, out_lines, kind_lines, _code(out_lines, kind_lines)


# -- the commands --------------------------------------------------------------------------


def run_new(dest: str | Path, sheets: tuple[cat.Sheet, ...] = cat.SHEETS) -> tuple[int, Lines]:
    """``new DEST``: write the empty case workbook; with the source workbook's catalogue
    (``source-new DEST``), the empty source workbook."""
    written: list[Path] = []
    try:
        problem = _create(Path(dest), workbook_bytes(build_workbook(sheets=sheets)), "dest", written)
    except BaseException:
        _remove(written)
        raise
    if problem is not None:
        _remove(written)
        return REFUSED, [problem.line()]
    return OK, []


def run_from_json(answers: str | Path, reactions: str | Path | None, dest: str | Path,
                  record: str | Path | None = None, empty_pin: bool = False) -> tuple[int, Lines]:
    """``from-json``: the workbook that holds the two files. It is made and read back in
    memory first, and written when it holds both files' content: exactly (exit 0), or with
    the keys of an object in another order (6) or a reactions file's missing ``limits`` as
    an empty list (7), each listed with its place and counted. Else nothing is written
    (exit 3: the line ``not_held``, then the differences). With ``record``, the record
    ``sheet_conversion.json`` of the conversion is written too, with the counts
    (``listed``). With ``empty_pin`` (``--empty-pin``) the workbook leaves the cell
    ``source_sheet_sha256`` empty, for ``to-json --source-sheet`` to fill, and holds the
    rest of the files' content; the record says so."""
    dest = Path(dest)
    if record is not None and _same_file(record, dest):
        return REFUSED, [Problem("same_path", where="record").line()]
    early = [Problem("exists", where=role) for path, role in ((dest, "dest"), (record, "record"))
             if path is not None and Path(path).exists()]
    if early:
        return REFUSED, _lines(early)
    inputs, data_a, data_r, problems = _inputs(answers, reactions)
    if problems:
        return REFUSED, _lines(problems)
    if empty_pin:
        data_a = without_pin(data_a)
    data, out, kinds, code = hold(data_a, data_r)
    if code == DIFFERS:
        # a workbook that would not hold the content is never written
        return REFUSED, [Problem("not_held").line(), *out, *_listed(kinds)]
    if code not in (OK, KEY_ORDER, ABSENT_KEY) or data is None:
        return REFUSED, out
    written: list[Path] = []
    try:
        problem = _create(dest, data, "dest", written)
        if problem is None and record is not None:
            content = {
                "format": RECORD_FORMAT,
                "converter": CONVERTER,
                "converter_version": CONVERTER_VERSION,
                "command": "from-json",
                "inputs": inputs,
                "workbook": {"file": dest.name, "sha256": _sha256(data)},
                "content_held": True,
                "listed": _tally(kinds),
            }
            if empty_pin:
                content[PIN_CELL] = "left empty"
            problem = _create(Path(record), dump(content), "record", written)
    except BaseException:
        _remove(written)
        raise
    if problem is not None:
        _remove(written)
        return REFUSED, [problem.line()]
    return code, _listed(kinds)


def run_roundtrip(answers: str | Path, reactions: str | Path | None) -> tuple[int, Lines]:
    """``roundtrip``: from-json, then to-json, in memory; exit 0 only when the content is
    equal, the order of every object's keys included; 7 when a reactions file's missing
    ``limits`` is the only difference besides key order; 6 when key order alone differs; 4
    when anything else differs. The places whose number changed its type are listed (code
    number_type) and are no difference."""
    _, data_a, data_r, problems = _inputs(answers, reactions)
    if problems:
        return REFUSED, _lines(problems)
    _, out, kinds, code = hold(data_a, data_r)
    return code, kinds + out + _counts(kinds)


def run_check(workbook: str | Path) -> tuple[int, Lines]:
    """``check``: read and check the workbook; write nothing."""
    _, problems = read_back(workbook)
    return (REFUSED if problems else OK), _lines(problems)


def run_compare(workbook: str | Path, answers: str | Path, reactions: str | Path | None,
                empty_pin: bool = False) -> tuple[int, Lines]:
    """``compare``: the content that the workbook holds against the two files; exit 0 only
    when it is equal by value and in the order of every object's keys; 7 when a reactions
    file's missing ``limits`` is the only difference besides key order; 6 when key order
    alone differs; 4 when anything else differs. With ``empty_pin`` (``--empty-pin``) the
    answers file's ``source_sheet_sha256`` is left out: the workbook's cell is empty."""
    built, problems = read_back(workbook)
    if built is None or problems:
        return REFUSED, _lines(problems)
    _, data_a, data_r, problems = _inputs(answers, reactions)
    if problems:
        return REFUSED, _lines(problems)
    if empty_pin:
        data_a = without_pin(data_a)
    out, kinds = _differences(data_a, data_r, built)
    out_lines, kind_lines = _lines(out), _lines(kinds)
    return _code(out_lines, kind_lines), kind_lines + out_lines + _counts(kind_lines)


# -- to-json -------------------------------------------------------------------------------


def _entries(answers: Mapping[str, Any]) -> list[tuple[str, Any, Any]]:
    """Each answer entry with its place: (place, the object that holds it, its key or
    index there). The place is also the key of its source_ref cell in ``Built.refs``."""
    found: list[tuple[str, Any, Any]] = []
    if isinstance(answers.get("property_package"), dict):
        found.append(("property_package", answers, "property_package"))
    for i, entry in enumerate(answers.get("components", [])):
        if isinstance(entry, dict):
            found.append((f"components[{i}]", answers["components"], i))
    product = answers.get("product")
    if isinstance(product, dict) and isinstance(product.get("purity"), dict):
        found.append(("product.purity", product, "purity"))
    for i, entry in enumerate(answers.get("values", [])):
        if isinstance(entry, dict):
            found.append((f"values[{i}]", answers["values"], i))
    for i, column in enumerate(answers.get("columns", [])):
        for key in cat.COLUMN_QUANTITY:
            if isinstance(column.get(key), dict):
                found.append((f"columns[{i}].{key}", column, key))
    for i, item in enumerate(answers.get("answers_to_questions", [])):
        if isinstance(item.get("answer"), dict):
            found.append((f"answers_to_questions[{i}].answer", item, "answer"))
    return found


def fill_source_refs(built: Built, source: Any) -> tuple[list[str], list[Problem]]:
    """Fill each empty source_ref of a drawing or answer entry with the id of the one line
    of the source sheet that has its quantity, value, unit, basis, pressure basis and place
    (by Python's equality, absent keys included), searching every line of every class.
    Stop on no line or on more than one, naming the cell; a typed id is never changed."""
    values = source.get("values") if isinstance(source, Mapping) else None
    lines = [line for line in values if isinstance(line, Mapping)] if isinstance(values, list) else []
    filled: list[str] = []
    problems: list[Problem] = []
    for place, holder, key in _entries(built.answers):
        entry = holder[key]
        if entry.get("source") not in ("drawing", "answer") or "source_ref" in entry:
            continue
        matches = [
            line for line in lines
            if all(line.get(k) == entry.get(k) for k in COMPARED) and line.get("place") == entry.get("location")
        ]
        sheet, cell = built.refs.get(place, (None, None))
        if len(matches) != 1:
            problems.append(Problem("no_match" if not matches else "many_matches", sheet=sheet, cell=cell))
            continue
        line_id = matches[0].get("id")
        if not isinstance(line_id, str) or not line_id.strip():
            # the one line that fits has no id to name
            problems.append(Problem("no_line_id", sheet=sheet, cell=cell))
            continue
        entry = dict(entry, source_ref=line_id)
        holder[key] = {k: entry[k] for k in cat.ENTRY_KEYS if k in entry}
        filled.append(entry["id"] if isinstance(entry.get("id"), str) else place)
    return filled, problems


_WHERE_OF_REACTIONS = re.compile(r"(reactions|limits)\[\d+\]")


def _answers_problems(path: Path, built: Built) -> list[Problem]:
    try:
        _answers.load_answers(path)
    except _answers.AnswerFormatError as error:
        out = []
        for code, text in error.problems or [("format", "")]:
            where = _answers.problem_where(text) if isinstance(text, str) else "sheet"
            sheet, cell = built.places.get(where, (None, None))
            out.append(Problem("answers_loader", sheet=sheet, cell=cell, file=ANSWERS, where=where,
                               extra=(("loader_code", code if code in _answers.ERRORS else "format"),)))
        return out
    except Exception:  # noqa: BLE001 - any other error of the loader is named, never shown
        return [Problem("answers_loader", file=ANSWERS, where="loader")]
    return []


def _reactions_problems(path: Path, built: Built) -> list[Problem]:
    try:
        _reactions.read_reactions(path)
    except _reactions.ReactionStepError as error:
        out = []
        for text in error.problems or ("",):
            found = _WHERE_OF_REACTIONS.match(text) if isinstance(text, str) else None
            if found:
                where = found.group(0)
            elif isinstance(text, str) and text.startswith(("reactions:", "limits:")):
                where = text.split(":", 1)[0]
            else:
                where = "file"
            sheet, cell = built.places.get(where, (None, None))
            out.append(Problem("reactions_loader", sheet=sheet, cell=cell, file=REACTIONS, where=where))
        return out
    except Exception:  # noqa: BLE001 - any other error of the reader is named, never shown
        return [Problem("reactions_loader", file=REACTIONS, where="loader")]
    return []


def _unique(problems: list[Problem]) -> list[Problem]:
    seen: set[Problem] = set()
    out = []
    for problem in problems:
        if problem not in seen:
            seen.add(problem)
            out.append(problem)
    return out


def without_pin(answers: Any) -> Any:
    """The answers without the key ``source_sheet_sha256`` (a new object); anything else as
    it is."""
    if isinstance(answers, dict) and PIN in answers:
        return {key: value for key, value in answers.items() if key != PIN}
    return answers


def _with_pin(answers: Mapping[str, Any], sha: str) -> dict[str, Any]:
    """The answers with the pin at its place of the fixed key order of ``answers.json``."""
    out: dict[str, Any] = {}
    for key in cat.ANSWERS_KEYS:
        if key == PIN:
            out[key] = sha
        elif key in answers:
            out[key] = answers[key]
    for key, value in answers.items():
        out.setdefault(key, value)
    return out


def apply_pin(built: Built, source_sha: str) -> tuple[str | None, Problem | None]:
    """The case sheet's pin against the SHA-256 of the source file (226.5 item 5; 227.3
    item 2): a typed pin is checked (``typed``); an empty one is filled with it in
    ``built.answers``, at its place after ``status`` (``filled``). A typed pin that differs
    is the problem ``source_sheet`` at its cell, and nothing changes."""
    if PIN not in built.answers:
        built.answers = _with_pin(built.answers, source_sha)
        return "filled", None
    if built.answers[PIN] != source_sha:
        sheet, cell = built.places[PIN]
        return None, Problem("source_sheet", sheet=sheet, cell=cell)
    return "typed", None


def _source_problems(source: Any) -> list[Problem]:
    """The source format's check (``check_source`` of the loader) on a source file that
    fills an empty pin: one line per problem, named by its place and the loader's code word,
    never by its text."""
    out = []
    for code, text in _answers.check_source(source):
        where = _answers.problem_where(text) if isinstance(text, str) else "sheet"
        out.append(Problem("source_loader", file=SOURCE, where=where,
                           extra=(("loader_code", code if code in _answers.ERRORS else "format"),)))
    return _unique(out)


def run_to_json(workbook: str | Path, out: str | Path, source_sheet: str | Path | None = None) -> tuple[int, Lines]:
    """``to-json``: ``answers.json``, ``reactions.json`` when the workbook holds a reaction,
    and the record ``sheet_conversion.json``, into the folder ``out``.

    With ``source_sheet``, the case sheet's ``source_sheet_sha256`` is checked against the
    file's SHA-256 where it is typed and filled with it where it is empty (the record says
    which), and each empty source_ref cell is filled from the file (A.10). Without it an
    empty pin is refused by the answers loader. The real loaders run on what was written
    (``load_answers`` and ``read_reactions``); if one refuses, the files written, and the
    folders made, are removed and the command stops.
    """
    return _convert(workbook, out, source_sheet, "to-json", OUT_NAMES)


def run_case_to_json(case_workbook: str | Path, out: str | Path, source_sheet: str | Path) -> tuple[int, Lines]:
    """``case-to-json``: a whole case's JSON files from its workbooks, into the folder
    ``out``, which it makes where it is missing (227.3 item 3). With ``source_sheet``
    (``--source-sheet``: the source stays JSON) it converts the case workbook as ``to-json
    --source-sheet`` does and writes ``answers.json`` with the pin checked or filled,
    ``reactions.json`` where the workbook holds a reaction, and the record. A file of any
    of its fixed names in ``out`` is refused, also one that this conversion would not
    write."""
    return _convert(case_workbook, out, source_sheet, "case-to-json", CASE_OUT_NAMES)


def _convert(workbook: str | Path, out: str | Path, source_sheet: str | Path | None, command: str,
             names: tuple[str, ...]) -> tuple[int, Lines]:
    raw, problems = _read(workbook, WORKBOOK)
    if raw is None:
        return REFUSED, _lines(problems)
    built, problems = read_back(raw)
    if built is None or problems:
        return REFUSED, _lines(problems)
    out = Path(out)
    if out.exists() and not out.is_dir():
        return REFUSED, [Problem("not_a_folder", where="out").line()]
    # every fixed name is refused, also one that this workbook would not write
    problems = [Problem("exists", where=name) for name in names if (out / name).exists()]
    if problems:
        return REFUSED, _lines(problems)
    filled: list[str] = []
    source_record = None
    pin = None
    if source_sheet is not None:
        source_raw, problems = _read(source_sheet, SOURCE)
        if source_raw is None:
            return REFUSED, _lines(problems)
        pin, problem = apply_pin(built, _sha256(source_raw))
        if problem is not None:
            return REFUSED, [problem.line()]
        try:
            source = parse_json(source_raw)
        except ValueError:
            return REFUSED, [Problem("json", file=SOURCE, where="file").line()]
        if pin == "filled":
            # the pin takes the file by its hash alone: the file must be a source sheet
            problems = _source_problems(source)
            if problems:
                return REFUSED, _lines(problems)
        filled, problems = fill_source_refs(built, source)
        if problems:
            return REFUSED, _lines(problems)
        source_record = {"file": Path(source_sheet).name, "sha256": _sha256(source_raw)}
    contents = [(ANSWERS_NAME, built.answers)]
    if built.reactions is not ABSENT:
        contents.append((REACTIONS_NAME, built.reactions))
    made: list[Path] = []
    written: list[Path] = []
    problems = []
    try:
        problem = _make_folder(out, made)
        files = []
        for name, obj in contents:
            if problem is not None:
                break
            data = dump(obj)
            problem = _create(out / name, data, name, written)
            files.append({"file": name, "sha256": _sha256(data)})
        if problem is None:
            problems = _answers_problems(out / ANSWERS_NAME, built)
            if built.reactions is not ABSENT:
                problems += _reactions_problems(out / REACTIONS_NAME, built)
        if problem is None and not problems:
            record: dict[str, Any] = {
                "format": RECORD_FORMAT,
                "converter": CONVERTER,
                "converter_version": CONVERTER_VERSION,
                "command": command,
                "workbook": {"file": Path(workbook).name, "sha256": _sha256(raw)},
                "outputs": files,
                "loaders": {"answers": "load_answers: accepted"}
                | ({"reactions": "read_reactions: accepted"} if built.reactions is not ABSENT else {}),
            }
            if source_record is not None:
                record["source_sheet"] = source_record
                record[PIN_CELL] = pin
                record["filled_source_ref"] = filled
            problem = _create(out / RECORD_NAME, dump(record), RECORD_NAME, written)
    except BaseException:
        _remove(made + written)
        raise
    if problem is not None or problems:
        _remove(made + written)
        return REFUSED, _lines(_unique([problem] if problem is not None else problems))
    return OK, []
