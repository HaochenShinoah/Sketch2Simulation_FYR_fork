from __future__ import annotations

import dataclasses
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
from . import CONVERTER_VERSION, source_convert
from . import catalogue as cat
from .compare import compare_content
from .convert import ABSENT, ANSWERS, REACTIONS, Built, from_tables, to_tables
from .reader import WORKBOOK, read_workbook
from .source_convert import DRAWING, SourceBuilt
from .tables import Problem, cell_problem, check_cells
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
    "read_source_back",
    "run_case_to_json",
    "run_check",
    "run_compare",
    "run_from_json",
    "run_new",
    "run_roundtrip",
    "run_source_compare",
    "run_source_from_json",
    "run_to_json",
    "source_hold",
    "without_pin",
]

RECORD_FORMAT = "s2s-sheet-conversion-1"
RECORD_NAME = "sheet_conversion.json"
ANSWERS_NAME = "answers.json"
REACTIONS_NAME = "reactions.json"
SOURCE_NAME = "source.json"
DRAWING_NAME = "drawing.json"
OUT_NAMES = (ANSWERS_NAME, REACTIONS_NAME, RECORD_NAME)
CASE_OUT_NAMES = (SOURCE_NAME, ANSWERS_NAME, REACTIONS_NAME, DRAWING_NAME, RECORD_NAME)
PIN = "source_sheet_sha256"
PIN_CELL = "source_sheet_sha256_cell"
RULE_EMPTY_PIN = (
    "with --empty-pin the cell source_sheet_sha256 is empty and the key is not compared: the converter fills it from"
    " the source file"
)
SOURCE = "source"
SOURCE_WORKBOOK = "source_workbook"
IMAGE = "image"
IMAGE_CELL = "image_sha256_cell"
RULE_IMAGE = (
    "a typed cell image_sha256 is the SHA-256 of the image of --image, written in lower-case letters; left empty,"
    " the converter fills it"
)
RULE_IMAGE_FILE = "the cell image_file names the drawing's image, which drawing.json names under images.file"
RULE_SAME_CASE = "the source workbook names the case of the case workbook"
RULE_DRAWING_PIN = "the drawing record's source_sheet.sha256 is the SHA-256 of the source file"
CONVERTER = "sketch2sim.optim.case_sheet"
OK, REFUSED, DIFFERS, INTERNAL, KEY_ORDER, ABSENT_KEY = 0, 3, 4, 5, 6, 7
LISTED = ("key_order", "absent_key")

COMPARED = ("quantity", "value", "unit", "basis", "pressure_basis")

Lines = list[dict[str, Any]]


def dump(obj: Any) -> bytes:
    return (json.dumps(obj, indent=2, ensure_ascii=True) + "\n").encode("ascii")


def _sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _lines(problems: list[Problem]) -> Lines:
    return [p.line() for p in problems]


def _read(path: str | Path, file: str) -> tuple[bytes | None, list[Problem]]:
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


def _of(problems: list[Problem], role: str) -> list[Problem]:
    if role == WORKBOOK:
        return problems
    return [dataclasses.replace(p, file=role) if p.file in (None, WORKBOOK) else p for p in problems]


def read_source_back(source: str | Path | bytes, role: str = WORKBOOK) -> tuple[SourceBuilt | None, list[Problem]]:
    if not isinstance(source, bytes):
        source, problems = _read(source, role)
        if source is None:
            return None, problems
    tables, problems = read_workbook(source, cat.SOURCE_SHEETS)
    if not tables:
        return None, _of(problems, role)
    problems += check_cells(tables)
    built = source_convert.from_tables(tables)
    return built, _of(problems + built.problems, role)


def _same_file(a: str | Path, b: str | Path) -> bool:
    return os.path.normcase(os.path.abspath(a)) == os.path.normcase(os.path.abspath(b))


def _create(path: Path, data: bytes, role: str, written: list[Path]) -> Problem | None:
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
                path.rmdir()
            else:
                path.unlink(missing_ok=True)
        except OSError:
            pass


def _make_folder(folder: Path, made: list[Path]) -> Problem | None:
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
    if out:
        return DIFFERS
    if any(line["code"] == "absent_key" for line in kinds):
        return ABSENT_KEY
    if any(line["code"] == "key_order" for line in kinds):
        return KEY_ORDER
    return OK


def _tally(kinds: Lines) -> dict[str, int]:
    return {code: sum(1 for line in kinds if line["code"] == code) for code in LISTED}


def _counts(kinds: Lines) -> Lines:
    counts = _tally(kinds)
    return [{"code": "counts", **counts}] if any(counts.values()) else []


def _listed(kinds: Lines) -> Lines:
    return [line for line in kinds if line["code"] in LISTED] + _counts(kinds)


def hold(answers: Any, reactions: Any) -> tuple[bytes | None, Lines, Lines, int]:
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


def _drawing_shape(drawing: Any) -> list[Problem]:
    if not isinstance(drawing, Mapping) or not isinstance(drawing.get("images"), Mapping):
        where = "images" if isinstance(drawing, Mapping) else "file"
        return [Problem("shape", file=DRAWING, where=where, rule=source_convert.RULE_FILE_RECORD)]
    return []


def _drawing_differences(drawing: Mapping[str, Any], built: SourceBuilt,
                         keys: tuple[str, ...]) -> tuple[list[Problem], list[Problem]]:
    given: dict[str, Any] = {"case": drawing["case"]} if "case" in drawing else {}
    given["images"] = {key: drawing["images"][key] for key in keys if key in drawing["images"]}
    held: dict[str, Any] = {"case": built.source["case"]} if "case" in built.source else {}
    held["images"] = {key: built.image[key] for key in keys if key in built.image}
    return compare_content(given, held, DRAWING, cat.SOURCE_FORMAT_KEYS)


def source_hold(source: Any, drawing: Any = ABSENT) -> tuple[bytes | None, Lines, Lines, int]:
    tables, problems = source_convert.to_tables(source, drawing)
    if problems:
        return None, _lines(problems), [], REFUSED
    data = workbook_bytes(build_workbook(tables, cat.SOURCE_SHEETS))
    built, problems = read_source_back(data)
    if built is None or problems:
        return None, _lines(problems), [], REFUSED
    out, kinds = compare_content(source, built.source, SOURCE, cat.SOURCE_FORMAT_KEYS)
    if drawing is not ABSENT:
        more_out, more_kinds = _drawing_differences(drawing, built, cat.FILE_KEYS)
        out += more_out
        kinds += more_kinds
    out_lines, kind_lines = _lines(out), _lines(kinds)
    return data, out_lines, kind_lines, _code(out_lines, kind_lines)


def run_new(dest: str | Path, sheets: tuple[cat.Sheet, ...] = cat.SHEETS) -> tuple[int, Lines]:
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


_IMAGE_FILE = next(c for c in cat.source_sheet("source").columns if c.name == "image_file")


def _with_image_file(drawing: Any, text: str) -> Any:
    if isinstance(drawing, dict) and isinstance(drawing.get("images"), dict):
        return dict(drawing, images=dict(drawing["images"], file=text))
    return drawing


def run_source_from_json(source: str | Path, drawing: str | Path, dest: str | Path,
                         image_file: str | None = None) -> tuple[int, Lines]:
    dest = Path(dest)
    if dest.exists():
        return REFUSED, [Problem("exists", where="dest").line()]
    if image_file is not None:
        code = cell_problem(cat.TEXT, _IMAGE_FILE, image_file)
        if code:
            return REFUSED, [Problem(code, where="image_file").line()]
    raw_s, data_s, problems = _load(source, SOURCE)
    _, data_d, more = _load(drawing, DRAWING)
    problems += more
    if problems:
        return REFUSED, _lines(problems)
    if image_file is not None:
        data_d = _with_image_file(data_d, image_file)
    data, out, kinds, code = source_hold(data_s, data_d)
    if code == DIFFERS:
        return REFUSED, [Problem("not_held").line(), *out, *_listed(kinds)]
    if code not in (OK, KEY_ORDER) or data is None:
        return REFUSED, out
    if data_d["source_sheet"]["sha256"] != _sha256(raw_s):
        pinned = Problem("source_sheet", file=DRAWING, where="source_sheet.sha256", rule=RULE_DRAWING_PIN)
        return REFUSED, [pinned.line()]
    written: list[Path] = []
    try:
        problem = _create(dest, data, "dest", written)
    except BaseException:
        _remove(written)
        raise
    if problem is not None:
        _remove(written)
        return REFUSED, [problem.line()]
    return code, _listed(kinds)


def run_source_compare(workbook: str | Path, source: str | Path,
                       drawing: str | Path | None = None) -> tuple[int, Lines]:
    built, problems = read_source_back(workbook)
    if built is None or problems:
        return REFUSED, _lines(problems)
    _, data_s, problems = _load(source, SOURCE)
    data_d: Any = ABSENT
    if drawing is not None:
        _, data_d, more = _load(drawing, DRAWING)
        problems += more or _drawing_shape(data_d)
    if problems:
        return REFUSED, _lines(problems)
    out, kinds = compare_content(data_s, built.source, SOURCE, cat.SOURCE_FORMAT_KEYS)
    if data_d is not ABSENT:
        more_out, more_kinds = _drawing_differences(data_d, built, ("sha256",))
        out += more_out
        kinds += more_kinds
    out_lines, kind_lines = _lines(out), _lines(kinds)
    return _code(out_lines, kind_lines), kind_lines + out_lines + _counts(kind_lines)


def run_roundtrip(answers: str | Path, reactions: str | Path | None) -> tuple[int, Lines]:
    _, data_a, data_r, problems = _inputs(answers, reactions)
    if problems:
        return REFUSED, _lines(problems)
    _, out, kinds, code = hold(data_a, data_r)
    return code, kinds + out + _counts(kinds)


def run_check(workbook: str | Path) -> tuple[int, Lines]:
    _, problems = read_back(workbook)
    return (REFUSED if problems else OK), _lines(problems)


def run_compare(workbook: str | Path, answers: str | Path, reactions: str | Path | None,
                empty_pin: bool = False) -> tuple[int, Lines]:
    built, problems = read_back(workbook)
    if built is None or problems:
        return REFUSED, _lines(problems)
    if empty_pin and PIN in built.answers:
        sheet, cell = built.places[PIN]
        return REFUSED, [Problem("typed_pin", sheet=sheet, cell=cell, rule=RULE_EMPTY_PIN).line()]
    _, data_a, data_r, problems = _inputs(answers, reactions)
    if problems:
        return REFUSED, _lines(problems)
    first: Lines = []
    if empty_pin:
        data_a = without_pin(data_a)
        first = [Problem("not_compared", file=ANSWERS, where=PIN, rule=RULE_EMPTY_PIN).line()]
    out, kinds = _differences(data_a, data_r, built)
    out_lines, kind_lines = _lines(out), _lines(kinds)
    return _code(out_lines, kind_lines), first + kind_lines + out_lines + _counts(kind_lines)


def _entries(answers: Mapping[str, Any]) -> list[tuple[str, Any, Any]]:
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
    if isinstance(answers, dict) and PIN in answers:
        return {key: value for key, value in answers.items() if key != PIN}
    return answers


def _with_pin(answers: Mapping[str, Any], sha: str) -> dict[str, Any]:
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
    if PIN not in built.answers:
        built.answers = _with_pin(built.answers, source_sha)
        return "filled", None
    if built.answers[PIN] != source_sha:
        sheet, cell = built.places[PIN]
        return None, Problem("source_sheet", sheet=sheet, cell=cell)
    return "typed", None


_SOURCE_TEXT_COLUMNS = (
    ("a unique id is needed", "id"),
    ("quantity ", "quantity"),
    ("class ", "class"),
    ("value and unit are required", "value"),
    ("a converted line shows its arithmetic", "arithmetic"),
    ("the place is not an object", "kind"),
    ("kind ", "kind"),
    ("the label is missing", "label"),
    ("a stream needs a role", "role"),
    ("port ", "port"),
    ("part ", "part"),
)


def _source_column(source: Any, where: str, code: str, text: str) -> str | None:
    found = re.fullmatch(r"values\[(\d+)\]", where)
    lines = source.get("values") if isinstance(source, Mapping) else None
    if found is None or not isinstance(lines, list) or int(found.group(1)) >= len(lines):
        return None
    if code == "comparison_only":
        return "class"
    line = lines[int(found.group(1))]
    head = f"{where} ({line.get('id') if isinstance(line, Mapping) else None}): "
    if not text.startswith(head):
        return None
    tail = text[len(head):]
    for start, column in _SOURCE_TEXT_COLUMNS:
        if tail.startswith(start):
            return column
    if tail.startswith("keys "):
        return next((key for key in cat.PLACE_KEYS if f"'{key}'" in tail), None)
    return None


def _source_problems(source: Any, places: Mapping[str, tuple[str, str]] | None = None) -> list[Problem]:
    out = []
    for code, text in _answers.check_source(source):
        where = _answers.problem_where(text) if isinstance(text, str) else "sheet"
        column = _source_column(source, where, code, text) if places and isinstance(text, str) else None
        field = (places or {}).get(f"{where}.{column}") if column else None
        sheet, cell = field or (places or {}).get(where, (None, None))
        out.append(Problem("source_loader", sheet=sheet, cell=cell, file=SOURCE, where=where,
                           extra=(("loader_code", code if code in _answers.ERRORS else "format"),)))
    return _unique(out)


def run_to_json(workbook: str | Path, out: str | Path, source_sheet: str | Path | None = None) -> tuple[int, Lines]:
    return _convert(workbook, out, source_sheet, "to-json", OUT_NAMES)


def run_case_to_json(case_workbook: str | Path, out: str | Path, source_sheet: str | Path | None = None,
                     source_workbook: str | Path | None = None, image: str | Path | None = None) -> tuple[int, Lines]:
    if (source_sheet is None) == (source_workbook is None) or (image is None) != (source_workbook is None):
        raise ValueError("case-to-json takes --source-sheet, or --source-workbook with --image")
    ways = None if source_workbook is None or image is None else (source_workbook, image)
    return _convert(case_workbook, out, source_sheet, "case-to-json", CASE_OUT_NAMES, ways)


@dataclasses.dataclass
class _SourcePart:
    source: bytes
    drawing: bytes
    places: dict[str, tuple[str, str]]
    record: dict[str, Any]


def _source_part(built: Built, source_workbook: str | Path,
                 image: str | Path) -> tuple[_SourcePart | None, list[Problem]]:
    raw_s, problems = _read(source_workbook, SOURCE_WORKBOOK)
    raw_i, more = _read(image, IMAGE)
    problems += more
    if raw_s is None or raw_i is None or problems:
        return None, problems
    sb, problems = read_source_back(raw_s, SOURCE_WORKBOOK)
    if sb is None or problems:
        return None, problems
    image_sha = _sha256(raw_i)

    def at(where: str, code: str, rule: str) -> list[Problem]:
        sheet, cell = sb.places[where]
        return [Problem(code, sheet=sheet, cell=cell, file=SOURCE_WORKBOOK, rule=rule)]

    if "file" not in sb.image:
        return None, at("images.file", "empty", RULE_IMAGE_FILE)
    if "sha256" not in sb.image:
        image_way = "filled"
    elif sb.image["sha256"] == image_sha:
        image_way = "typed"
    else:
        return None, at("images.sha256", "image", RULE_IMAGE)
    if "case" in built.answers and sb.source.get("case") != built.answers["case"]:
        return None, at("case", "case", RULE_SAME_CASE)
    data = dump(sb.source)
    sha = _sha256(data)
    pin, problem = apply_pin(built, sha)
    if problem is not None:
        return None, [problem]
    filled, problems = fill_source_refs(built, sb.source)
    if problems:
        return None, problems
    drawing = {
        "case": sb.source["case"],
        "source_sheet": {"file": SOURCE_NAME, "sha256": sha},
        "images": {"file": sb.image["file"], "sha256": image_sha},
    }
    record = {
        "source_workbook": {"file": Path(source_workbook).name, "sha256": _sha256(raw_s)},
        "image": {"file": Path(image).name, "sha256": image_sha},
        PIN_CELL: pin,
        IMAGE_CELL: image_way,
        "filled_source_ref": filled,
    }
    return _SourcePart(data, dump(drawing), sb.places, record), []


def _convert(workbook: str | Path, out: str | Path, source_sheet: str | Path | None, command: str,
             names: tuple[str, ...], from_workbook: tuple[str | Path, str | Path] | None = None) -> tuple[int, Lines]:
    raw, problems = _read(workbook, WORKBOOK)
    if raw is None:
        return REFUSED, _lines(problems)
    built, problems = read_back(raw)
    if built is None or problems:
        return REFUSED, _lines(problems)
    out = Path(out)
    if out.exists() and not out.is_dir():
        return REFUSED, [Problem("not_a_folder", where="out").line()]
    problems = [Problem("exists", where=name) for name in names if (out / name).exists()]
    if problems:
        return REFUSED, _lines(problems)
    extra: dict[str, Any] = {}
    part = None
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
            problems = _source_problems(source)
            if problems:
                return REFUSED, _lines(problems)
        filled, problems = fill_source_refs(built, source)
        if problems:
            return REFUSED, _lines(problems)
        extra = {
            "source_sheet": {"file": Path(source_sheet).name, "sha256": _sha256(source_raw)},
            PIN_CELL: pin,
            "filled_source_ref": filled,
        }
    elif from_workbook is not None:
        part, problems = _source_part(built, *from_workbook)
        if part is None:
            return REFUSED, _lines(problems)
        extra = part.record
    contents = [(SOURCE_NAME, part.source)] if part is not None else []
    contents.append((ANSWERS_NAME, dump(built.answers)))
    if built.reactions is not ABSENT:
        contents.append((REACTIONS_NAME, dump(built.reactions)))
    if part is not None:
        contents.append((DRAWING_NAME, part.drawing))
    made: list[Path] = []
    written: list[Path] = []
    problems = []
    try:
        problem = _make_folder(out, made)
        files = []
        for name, data in contents:
            if problem is not None:
                break
            problem = _create(out / name, data, name, written)
            files.append({"file": name, "sha256": _sha256(data)})
        loaders: dict[str, str] = {}
        if problem is None:
            if part is not None:
                problems = _source_problems(parse_json(part.source), part.places)
                loaders["source"] = "check_source: accepted"
            problems += _answers_problems(out / ANSWERS_NAME, built)
            loaders["answers"] = "load_answers: accepted"
            if built.reactions is not ABSENT:
                problems += _reactions_problems(out / REACTIONS_NAME, built)
                loaders["reactions"] = "read_reactions: accepted"
        if problem is None and not problems:
            record: dict[str, Any] = {
                "format": RECORD_FORMAT,
                "converter": CONVERTER,
                "converter_version": CONVERTER_VERSION,
                "command": command,
                "workbook": {"file": Path(workbook).name, "sha256": _sha256(raw)},
                "outputs": files,
                "loaders": loaders,
                **extra,
            }
            problem = _create(out / RECORD_NAME, dump(record), RECORD_NAME, written)
    except BaseException:
        _remove(made + written)
        raise
    if problem is not None or problems:
        _remove(made + written)
        return REFUSED, _lines(_unique([problem] if problem is not None else problems))
    return OK, []
