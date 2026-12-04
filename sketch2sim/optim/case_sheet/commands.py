"""The commands of the converter, as functions that return an exit code and the output
lines; :mod:`.__main__` parses the command line, prints the lines and exits.

Exit codes: 0 done; 2 a usage error (argparse's own); 3 refused (a problem of a file, the
workbook or a loader, each named by a line); 4 the contents differ (``roundtrip`` and
``compare``); 5 an internal error of the converter. A command writes only the files that
its command line names, never over an existing file, and prints no value, id or label of
the sheet and no traceback.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

from .. import design_basis as _basis
from .. import reaction_step as _reactions
from ..spec_loop import answers as _answers
from . import CONVERTER_VERSION
from . import catalogue as cat
from .compare import compare_content
from .convert import ABSENT, ANSWERS, REACTIONS, Built, from_tables, to_tables
from .reader import read_workbook
from .tables import Problem, check_cells
from .writer import build_workbook, workbook_bytes

__all__ = [
    "DIFFERS",
    "INTERNAL",
    "OK",
    "REFUSED",
    "RECORD_FORMAT",
    "dump",
    "read_back",
    "run_check",
    "run_compare",
    "run_from_json",
    "run_new",
    "run_roundtrip",
    "run_to_json",
]

RECORD_FORMAT = "s2s-sheet-conversion-1"
RECORD_NAME = "sheet_conversion.json"
ANSWERS_NAME = "answers.json"
REACTIONS_NAME = "reactions.json"
OK, REFUSED, DIFFERS, INTERNAL = 0, 3, 4, 5

Lines = list[dict[str, str]]


def dump(obj: Any) -> bytes:
    """The bytes of a JSON file: indent 2, ASCII only, one line feed at the end."""
    return (json.dumps(obj, indent=2, ensure_ascii=True) + "\n").encode("ascii")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _lines(problems: list[Problem]) -> Lines:
    return [p.line() for p in problems]


def _read_json(path: str | Path, file: str) -> tuple[Any, list[Problem]]:
    try:
        if not Path(path).is_file():
            return None, [Problem("unreadable", file=file, where="file")]
        return _basis.load_json(path), []
    except OSError:
        return None, [Problem("unreadable", file=file, where="file")]
    except (ValueError, RecursionError):
        return None, [Problem("json", file=file, where="file")]


def _inputs(answers: str | Path, reactions: str | Path | None) -> tuple[Any, Any, list[Problem]]:
    data, problems = _read_json(answers, ANSWERS)
    more: Any = ABSENT
    if reactions is not None:
        more, extra = _read_json(reactions, REACTIONS)
        problems += extra
    return data, more, problems


def _exists(*paths: tuple[Path, str]) -> list[Problem]:
    """A file that a command would write and that exists already, named by its role on
    the command line (``dest``, ``record``) or by the fixed name that the converter gives
    it, never by a name that the user chose."""
    return [Problem("exists", where=role) for path, role in paths if path.exists()]


def read_back(source: str | Path | bytes) -> tuple[Built | None, list[Problem]]:
    """Read a workbook (a path, or the bytes of an .xlsx file) as ``check`` reads it: its
    form, its cells and its structure; and the two files that it holds."""
    tables, problems = read_workbook(source)
    if not tables:
        return None, problems
    problems += check_cells(tables)
    built = from_tables(tables)
    return built, problems + built.problems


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


def hold(answers: Any, reactions: Any) -> tuple[bytes | None, Lines, Lines, int]:
    """The workbook that holds the two files, made and read back in memory; the
    differences of what it reads back, and the places whose number changed its type."""
    tables, problems = to_tables(answers, reactions)
    if problems:
        return None, _lines(problems), [], REFUSED
    data = workbook_bytes(build_workbook(tables))
    built, problems = read_back(data)
    if built is None or problems:
        return None, _lines(problems), [], REFUSED
    out, kinds = _differences(answers, reactions, built)
    return data, _lines(out), _lines(kinds), (DIFFERS if out else OK)


# -- the commands ----------------------------------------------------------------------


def run_new(dest: str | Path) -> tuple[int, Lines]:
    """``new DEST``: write the empty workbook."""
    dest = Path(dest)
    problems = _exists((dest, "dest"))
    if problems:
        return REFUSED, _lines(problems)
    dest.write_bytes(workbook_bytes(build_workbook()))
    return OK, []


def run_from_json(answers: str | Path, reactions: str | Path | None, dest: str | Path,
                  record: str | Path | None = None) -> tuple[int, Lines]:
    """``from-json``: the workbook that holds the two files. It is made and read back in
    memory first; it is written only when it holds both files' content exactly."""
    dest = Path(dest)
    problems = _exists((dest, "dest"), *([(Path(record), "record")] if record else []))
    if problems:
        return REFUSED, _lines(problems)
    data_a, data_r, problems = _inputs(answers, reactions)
    if problems:
        return REFUSED, _lines(problems)
    data, out, _, code = hold(data_a, data_r)
    if code == DIFFERS:
        # a workbook that would not hold the content is never written
        return REFUSED, [Problem("not_held").line()] + out
    if code != OK or data is None:
        return REFUSED, out
    dest.write_bytes(data)
    if record:
        inputs = [{"file": ANSWERS_NAME, "sha256": _sha256(Path(answers).read_bytes())}]
        if reactions is not None:
            inputs.append({"file": REACTIONS_NAME, "sha256": _sha256(Path(reactions).read_bytes())})
        Path(record).write_bytes(dump({
            "format": RECORD_FORMAT,
            "converter": "sketch2sim.optim.case_sheet",
            "converter_version": CONVERTER_VERSION,
            "command": "from-json",
            "inputs": inputs,
            "workbook": {"file": dest.name, "sha256": _sha256(data)},
            "content_held": True,
        }))
    return OK, []


def run_roundtrip(answers: str | Path, reactions: str | Path | None) -> tuple[int, Lines]:
    """``roundtrip``: from-json, then to-json, in memory; exit 0 only when the content is
    equal. The places whose number changed its type are listed (code number_type)."""
    data_a, data_r, problems = _inputs(answers, reactions)
    if problems:
        return REFUSED, _lines(problems)
    _, out, kinds, code = hold(data_a, data_r)
    return code, kinds + out


def run_check(workbook: str | Path) -> tuple[int, Lines]:
    """``check``: read and check the workbook; write nothing."""
    _, problems = read_back(Path(workbook))
    return (REFUSED if problems else OK), _lines(problems)


def run_compare(workbook: str | Path, answers: str | Path, reactions: str | Path | None) -> tuple[int, Lines]:
    """``compare``: the content that the workbook holds against the two files; exit 0 only
    when it is equal by value."""
    built, problems = read_back(Path(workbook))
    if built is None or problems:
        return REFUSED, _lines(problems)
    data_a, data_r, problems = _inputs(answers, reactions)
    if problems:
        return REFUSED, _lines(problems)
    out, kinds = _differences(data_a, data_r, built)
    return (DIFFERS if out else OK), _lines(kinds) + _lines(out)


# -- to-json -----------------------------------------------------------------------------

COMPARED = ("quantity", "value", "unit", "basis", "pressure_basis")


def _entries(answers: dict[str, Any]) -> list[tuple[str, dict[str, Any], Any, str | None]]:
    """Each answer entry with its place: (place, the object that holds it, its key or
    index there, the place whose source_ref cell names it)."""
    found: list[tuple[str, dict[str, Any], Any, str | None]] = []
    if isinstance(answers.get("property_package"), dict):
        found.append(("property_package", answers, "property_package", "property_package"))
    for i, entry in enumerate(answers.get("components", [])):
        found.append((f"components[{i}]", answers["components"], i, f"components[{i}]"))
    product = answers.get("product")
    if isinstance(product, dict) and isinstance(product.get("purity"), dict):
        found.append(("product.purity", product, "purity", "product.purity"))
    for i, _ in enumerate(answers.get("values", [])):
        found.append((f"values[{i}]", answers["values"], i, f"values[{i}]"))
    for i, column in enumerate(answers.get("columns", [])):
        for key in cat.COLUMN_QUANTITY:
            if isinstance(column.get(key), dict):
                found.append((f"columns[{i}].{key}", column, key, f"columns[{i}].{key}"))
    for i, item in enumerate(answers.get("answers_to_questions", [])):
        if isinstance(item.get("answer"), dict):
            place = f"answers_to_questions[{i}].answer"
            found.append((place, item, "answer", place))
    return found


def fill_source_refs(built: Built, source: Any) -> tuple[list[str], list[Problem]]:
    """Fill each empty source_ref of a drawing or answer entry with the one line of the
    source sheet that has its quantity, value, unit, bases and place (absent keys
    included); stop on none or more than one, naming the cell."""
    lines = [line for line in (source.get("values") or []) if isinstance(line, dict)] if isinstance(source, dict) else []
    filled: list[str] = []
    problems: list[Problem] = []
    for place, holder, key, ref_place in _entries(built.answers):
        entry = holder[key]
        if entry.get("source") not in ("drawing", "answer") or "source_ref" in entry:
            continue
        matches = [
            line for line in lines
            if all(line.get(k) == entry.get(k) for k in COMPARED) and line.get("place") == entry.get("location")
        ]
        sheet, cell = built.refs.get(ref_place or place, (None, None))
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
            where = _answers.problem_where(text)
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
            found = _WHERE_OF_REACTIONS.match(text)
            where = found.group(0) if found else ("reactions" if text.startswith("reactions") else "file")
            sheet, cell = built.places.get(where, (None, None))
            out.append(Problem("reactions_loader", sheet=sheet, cell=cell, file=REACTIONS, where=where))
        return out
    except Exception:  # noqa: BLE001 - any other error of the reader is named, never shown
        return [Problem("reactions_loader", file=REACTIONS, where="loader")]
    return []


def run_to_json(workbook: str | Path, out: str | Path, source_sheet: str | Path | None = None) -> tuple[int, Lines]:
    """``to-json``: the two files and the record ``sheet_conversion.json``, into ``out``.

    The real loaders run on what was written (``load_answers`` and ``read_reactions``);
    if one refuses, the files written are removed and the command stops.
    """
    built, problems = read_back(Path(workbook))
    if built is None or problems:
        return REFUSED, _lines(problems)
    out = Path(out)
    filled: list[str] = []
    source_record = None
    if source_sheet is not None:
        raw = None
        try:
            raw = Path(source_sheet).read_bytes()
        except OSError:
            return REFUSED, _lines([Problem("unreadable", file="source", where="file")])
        expected = built.answers.get("source_sheet_sha256")
        if _sha256(raw) != expected:
            sheet, cell = built.places["source_sheet_sha256"]
            return REFUSED, _lines([Problem("source_sheet", sheet=sheet, cell=cell)])
        source, problems = _read_json(source_sheet, "source")
        if problems:
            return REFUSED, _lines(problems)
        filled, problems = fill_source_refs(built, source)
        if problems:
            return REFUSED, _lines(problems)
        source_record = {"file": Path(source_sheet).name, "sha256": _sha256(raw)}
    names = [ANSWERS_NAME] + ([REACTIONS_NAME] if built.reactions is not ABSENT else [])
    targets = [out / name for name in names]
    problems = _exists(*[(path, path.name) for path in targets], (out / RECORD_NAME, RECORD_NAME))
    if problems:
        return REFUSED, _lines(problems)
    out.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    files = []
    try:
        for path, obj in zip(targets, [built.answers, built.reactions]):
            data = dump(obj)
            path.write_bytes(data)
            written.append(path)
            files.append({"file": path.name, "sha256": _sha256(data)})
        problems = _answers_problems(targets[0], built)
        if len(targets) > 1:
            problems += _reactions_problems(targets[1], built)
    except BaseException:
        for path in written:
            path.unlink(missing_ok=True)
        raise
    if problems:
        for path in written:
            path.unlink(missing_ok=True)
        return REFUSED, _lines(problems)
    record: dict[str, Any] = {
        "format": RECORD_FORMAT,
        "converter": "sketch2sim.optim.case_sheet",
        "converter_version": CONVERTER_VERSION,
        "command": "to-json",
        "workbook": {"file": Path(workbook).name, "sha256": _sha256(Path(workbook).read_bytes())},
        "outputs": files,
        "loaders": {"answers": "load_answers: accepted"}
        | ({"reactions": "read_reactions: accepted"} if len(targets) > 1 else {}),
    }
    if source_record is not None:
        record["source_sheet"] = source_record
        record["filled_source_ref"] = filled
    (out / RECORD_NAME).write_bytes(dump(record))
    return OK, []
