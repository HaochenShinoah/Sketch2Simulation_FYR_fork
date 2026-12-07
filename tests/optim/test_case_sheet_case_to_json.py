"""Stand-in tests of the second way of ``case-to-json`` (amendment 226, 226.5 item 5 and 226.6
item 6; amendment 227, 227.3 item 3; amendment 228, 228.3 item 4): from the case workbook, the
source workbook and the image it writes ``source.json``, ``answers.json`` with the pin,
``reactions.json`` where given and ``drawing.json``, in this order, and the record; a typed
cell of the image's SHA-256 is checked and an empty one is filled; every refusal writes
nothing; and the rule of the flags of the two ways.

Made-up values only: the package's examples. No file of a case is read or copied here. Each
test writes only into its own tmp_path.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import openpyxl
import pytest

from sketch2sim.optim.case_sheet import __main__ as cli
from sketch2sim.optim.case_sheet import commands, examples, source_convert
from sketch2sim.optim.spec_loop import answers as answers_loader

IMAGE_SHA = hashlib.sha256(examples.MADE_UP_IMAGE).hexdigest()
WRITTEN = ["answers.json", "drawing.json", "sheet_conversion.json", "source.json"]


def _run(capsys: pytest.CaptureFixture[str], *argv: Any) -> tuple[int, list[dict[str, Any]]]:
    code = cli.main([str(a) for a in argv])
    captured = capsys.readouterr()
    assert "Traceback" not in captured.out + captured.err
    return code, [json.loads(line) for line in captured.out.splitlines() if line.strip()]


def _write(path: Path, obj: Any) -> Path:
    path.write_bytes(commands.dump(obj))
    return path


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _set(book: Path, sheet: str, column: str, row: int, value: Any) -> None:
    wb = openpyxl.load_workbook(book)
    ws = wb[sheet]
    header = [cell.value for cell in ws[1]]
    ws.cell(row, header.index(column) + 1).value = value
    wb.save(book)


def _record(folder: Path) -> dict[str, Any]:
    return json.loads((folder / "sheet_conversion.json").read_bytes())


def _case(tmp_path: Path, capsys: pytest.CaptureFixture[str], *, empty_pin: bool = True, answers: Any = None,
          reactions: Any = None) -> tuple[Path, Path, Path]:
    """The made-up case in the workbook form: the case workbook (its pin left empty, or as the
    answers give it), the source workbook of the made-up source sheet with its drawing record,
    and the image."""
    source = examples.source_sheet()
    src = _write(tmp_path / "source.json", source)
    drw = _write(tmp_path / "drawing.json", examples.drawing_example(source))
    image = tmp_path / "image.png"
    image.write_bytes(examples.MADE_UP_IMAGE)
    ans = _write(tmp_path / "answers.json", examples.answers_example() if answers is None else answers)
    rea = [] if reactions is None else ["--reactions", _write(tmp_path / "reactions.json", reactions)]
    case_book = tmp_path / "case.xlsx"
    flags = ["--empty-pin"] if empty_pin else []
    assert _run(capsys, "from-json", "--answers", ans, *rea, *flags, case_book) == (0, [])
    source_book = tmp_path / "source_book.xlsx"
    assert _run(capsys, "source-from-json", "--source", src, "--drawing", drw, source_book) == (0, [])
    return case_book, source_book, image


def _convert(capsys: pytest.CaptureFixture[str], case_book: Path, source_book: Path, image: Path,
             out: Path) -> tuple[int, list[dict[str, Any]]]:
    return _run(capsys, "case-to-json", "--case-workbook", case_book, "--out", out, "--source-workbook", source_book,
                "--image", image)


# -- the files and the record ------------------------------------------------------------------


def test_the_second_way_writes_the_files_in_order_with_the_pin_filled(tmp_path, capsys):
    case_book, source_book, image = _case(tmp_path, capsys)
    out = tmp_path / "made" / "out"
    assert _convert(capsys, case_book, source_book, image, out) == (0, [])
    assert sorted(path.name for path in out.iterdir()) == WRITTEN
    source = examples.source_sheet()
    # the converter's layout; the pin is the SHA-256 of the source file written, at its place
    assert (out / "source.json").read_bytes() == commands.dump(source)
    assert (out / "answers.json").read_bytes() == commands.dump(examples.answers_example())
    assert (out / "drawing.json").read_bytes() == commands.dump(examples.drawing_example(source))
    record = _record(out)
    assert record["command"] == "case-to-json"
    assert [entry["file"] for entry in record["outputs"]] == ["source.json", "answers.json", "drawing.json"]
    assert all(entry["sha256"] == _sha(out / entry["file"]) for entry in record["outputs"])
    # the SHA-256 of every workbook and of the image read
    assert record["workbook"] == {"file": "case.xlsx", "sha256": _sha(case_book)}
    assert record["source_workbook"] == {"file": "source_book.xlsx", "sha256": _sha(source_book)}
    assert record["image"] == {"file": "image.png", "sha256": IMAGE_SHA}
    assert record["source_sheet_sha256_cell"] == "filled" and record["image_sha256_cell"] == "typed"
    assert record["loaders"] == {"source": "check_source: accepted", "answers": "load_answers: accepted"}
    assert record["filled_source_ref"] == []


def test_the_written_files_pass_the_loaders_checks_and_the_three_rules_of_the_freeze_check(tmp_path, capsys):
    case_book, source_book, image = _case(tmp_path, capsys)
    out = tmp_path / "out"
    assert _convert(capsys, case_book, source_book, image, out) == (0, [])
    sheet = answers_loader.load_answers(out / "answers.json").data
    source = json.loads((out / "source.json").read_bytes())
    assert answers_loader.check_source(source) == []
    # the loader's checks against the source come out as for the made-up JSON case: with no problem
    original = examples.source_sheet()
    expected = answers_loader.check_against_source(examples.answers_example(), original,
                                                   hashlib.sha256(commands.dump(original)).hexdigest())
    assert answers_loader.check_against_source(sheet, source, _sha(out / "source.json")) == expected == []
    # the three rules of the chain's freeze check (227.3 item 8), copied
    drawing = json.loads((out / "drawing.json").read_bytes())
    assert isinstance(drawing, dict)
    assert _sha(image) in [value for value in drawing["images"].values() if isinstance(value, str)]
    assert drawing["source_sheet"]["sha256"] == _sha(out / "source.json")


def test_an_empty_cell_of_the_images_sha256_is_filled_from_the_image(tmp_path, capsys):
    case_book, source_book, image = _case(tmp_path, capsys)
    _set(source_book, "source", "image_sha256", 2, None)
    out = tmp_path / "out"
    assert _convert(capsys, case_book, source_book, image, out) == (0, [])
    assert _record(out)["image_sha256_cell"] == "filled"
    assert (out / "drawing.json").read_bytes() == commands.dump(examples.drawing_example(examples.source_sheet()))


def test_a_typed_pin_is_checked_against_the_source_file_written_and_kept(tmp_path, capsys):
    # the made-up answers pin the bytes that the converter writes for the made-up source
    case_book, source_book, image = _case(tmp_path, capsys, empty_pin=False)
    out = tmp_path / "out"
    assert _convert(capsys, case_book, source_book, image, out) == (0, [])
    assert _record(out)["source_sheet_sha256_cell"] == "typed"
    assert (out / "answers.json").read_bytes() == commands.dump(examples.answers_example())


def test_a_typed_pin_of_other_bytes_is_refused_at_its_cell_and_nothing_is_written(tmp_path, capsys):
    answers = examples.answers_example()
    answers["source_sheet_sha256"] = "0" * 64
    case_book, source_book, image = _case(tmp_path, capsys, empty_pin=False, answers=answers)
    out = tmp_path / "out"
    assert _convert(capsys, case_book, source_book, image, out) == (
        3, [{"code": "source_sheet", "sheet": "case", "cell": "E2"}])
    assert not out.exists()


def test_a_typed_pin_in_upper_case_letters_is_refused_at_its_cell(tmp_path, capsys):
    # the compare of a typed hash stays exact, as the chain's is: a hash is written in lower-case
    # letters (amendment 234, 234.4 item 6 (d))
    case_book, source_book, image = _case(tmp_path, capsys, empty_pin=False)
    _set(case_book, "case", "source_sheet_sha256", 2, examples.answers_example()["source_sheet_sha256"].upper())
    out = tmp_path / "out"
    assert _convert(capsys, case_book, source_book, image, out) == (
        3, [{"code": "source_sheet", "sheet": "case", "cell": "E2"}])
    assert not out.exists()


def test_a_typed_image_hash_in_upper_case_letters_is_refused_at_its_cell(tmp_path, capsys):
    # the same for the cell image_sha256, whose rule says how a hash is written (amendment 234, 234.4
    # item 6 (d))
    case_book, source_book, image = _case(tmp_path, capsys)
    _set(source_book, "source", "image_sha256", 2, IMAGE_SHA.upper())
    out = tmp_path / "out"
    assert _convert(capsys, case_book, source_book, image, out) == (3, [
        {"code": "image", "sheet": "source", "cell": "D2", "file": "source_workbook", "rule": commands.RULE_IMAGE}])
    assert not out.exists()
    assert "lower-case letters" in commands.RULE_IMAGE


def test_the_second_way_writes_the_reactions_file_between_the_answers_and_the_drawing_record(tmp_path, capsys):
    answers = examples.answers_full()
    answers["source_sheet_sha256"] = hashlib.sha256(commands.dump(examples.source_sheet())).hexdigest()
    reactions = examples.reactions_full()
    case_book, source_book, image = _case(tmp_path, capsys, answers=answers, reactions=reactions)
    out = tmp_path / "out"
    assert _convert(capsys, case_book, source_book, image, out) == (0, [])
    assert (out / "answers.json").read_bytes() == commands.dump(answers)
    assert (out / "reactions.json").read_bytes() == commands.dump(reactions)
    record = _record(out)
    assert [entry["file"] for entry in record["outputs"]] == [
        "source.json", "answers.json", "reactions.json", "drawing.json"]
    assert record["loaders"] == {"source": "check_source: accepted", "answers": "load_answers: accepted",
                                 "reactions": "read_reactions: accepted"}


def test_an_empty_source_ref_is_filled_from_the_source_workbook(tmp_path, capsys):
    case_book, source_book, image = _case(tmp_path, capsys)
    wb = openpyxl.load_workbook(case_book)
    for ws in wb.worksheets:
        for cell in ws[1]:
            if cell.value in ("source_ref", "package_source_ref", "purity_source_ref"):
                for row in range(2, ws.max_row + 1):
                    ws.cell(row, cell.column).value = None
    wb.save(case_book)
    out = tmp_path / "out"
    assert _convert(capsys, case_book, source_book, image, out) == (0, [])
    answers = examples.answers_example()
    assert (out / "answers.json").read_bytes() == commands.dump(answers)
    wanted = [entry["id"] for _, entry in answers_loader.iter_entries(answers)
              if entry.get("source") in ("drawing", "answer")]
    assert wanted and _record(out)["filled_source_ref"] == wanted


# -- the refusals: each writes nothing ----------------------------------------------------------


def _other_image(case_book: Path, source_book: Path, image: Path) -> None:
    image.write_bytes(b"another made-up image")


@pytest.mark.parametrize(
    ("spoil", "expected"),
    [
        (_other_image,
         {"code": "image", "sheet": "source", "cell": "D2", "file": "source_workbook", "rule": commands.RULE_IMAGE}),
        (lambda c, s, i: _set(s, "source", "image_file", 2, None),
         {"code": "empty", "sheet": "source", "cell": "C2", "file": "source_workbook",
          "rule": commands.RULE_IMAGE_FILE}),
        (lambda c, s, i: _set(s, "source", "case", 2, "another"),
         {"code": "case", "sheet": "source", "cell": "A2", "file": "source_workbook", "rule": commands.RULE_SAME_CASE}),
        (lambda c, s, i: _set(s, "source", "citation", 2, None),
         {"code": "empty", "sheet": "source", "cell": "B2", "file": "source_workbook",
          "rule": source_convert.RULE_SOURCE_CELLS}),
        (lambda c, s, i: _set(s, "lines", "value_text", 2, "a made-up text"),
         {"code": "two_values", "sheet": "lines", "cell": "J2", "file": "source_workbook",
          "rule": source_convert.RULE_ONE_VALUE}),
        # one production target at most: the reader names the second one in the order of the rows
        # at its class cell (p09, the made-up target, stands in row 10)
        (lambda c, s, i: _set(s, "lines", "class", 2, "production target"),
         {"code": "duplicate", "sheet": "lines", "cell": "H10", "file": "source_workbook",
          "rule": source_convert.RULE_TARGET}),
        (lambda c, s, i: s.unlink(), {"code": "unreadable", "file": "source_workbook", "where": "file"}),
        (lambda c, s, i: i.unlink(), {"code": "unreadable", "file": "image", "where": "file"}),
    ],
    ids=["image_of_other_bytes", "no_image_file", "another_case", "no_citation", "two_values",
         "two_production_targets", "no_source_workbook", "no_image"],
)
def test_the_second_way_refuses_at_the_place_and_writes_nothing(tmp_path, capsys, spoil, expected):
    case_book, source_book, image = _case(tmp_path, capsys)
    spoil(case_book, source_book, image)
    out = tmp_path / "made" / "out"
    assert _convert(capsys, case_book, source_book, image, out) == (3, [expected])
    assert not (tmp_path / "made").exists()


@pytest.mark.parametrize(
    ("spoil", "cell", "where", "loader_code"),
    [
        # p04 in row 5 made a converted line of p03 without its arithmetic
        (lambda s: _set(s, "lines", "converted_from", 5, "p03"), "O5", "values[3]", "format"),
        # p01 in row 2: a stream without its role, and a stream with a port
        (lambda s: _set(s, "lines", "role", 2, None), "E2", "values[0]", "location"),
        (lambda s: _set(s, "lines", "port", 2, "inlet"), "F2", "values[0]", "location"),
        # p07 in row 8: a duty is never a specification
        (lambda s: _set(s, "lines", "class", 8, "specification"), "H8", "values[6]", "comparison_only"),
    ],
    ids=["converted_line_without_arithmetic", "stream_without_role", "port_on_a_stream", "duty_as_specification"],
)
def test_the_source_formats_check_names_the_cell_of_the_column_at_fault(tmp_path, capsys, spoil, cell, where,
                                                                       loader_code):
    # the loader's check of the source format on the file written; its line names the cell of the
    # column that its text names, and the loader's code word, never its text
    case_book, source_book, image = _case(tmp_path, capsys)
    spoil(source_book)
    out = tmp_path / "made" / "out"
    assert _convert(capsys, case_book, source_book, image, out) == (3, [
        {"code": "source_loader", "sheet": "lines", "cell": cell, "file": "source", "where": where,
         "loader_code": loader_code},
    ])
    assert not (tmp_path / "made").exists()


def test_a_case_workbook_given_as_the_source_workbook_is_refused_by_its_role(tmp_path, capsys):
    case_book, _, image = _case(tmp_path, capsys)
    out = tmp_path / "out"
    code, lines = _convert(capsys, case_book, case_book, image, out)
    assert code == 3 and lines
    assert all(line["file"] == "source_workbook" for line in lines)
    assert {"code": "missing_sheet", "sheet": "lines", "file": "source_workbook"} in lines
    assert not out.exists()


def test_a_file_of_a_fixed_name_in_the_folder_is_refused_in_the_second_way_too(tmp_path, capsys):
    case_book, source_book, image = _case(tmp_path, capsys)
    out = tmp_path / "out"
    out.mkdir()
    (out / "drawing.json").write_bytes(b"{}\n")
    assert _convert(capsys, case_book, source_book, image, out) == (3, [{"code": "exists", "where": "drawing.json"}])
    assert sorted(path.name for path in out.iterdir()) == ["drawing.json"]


# -- the flags of the two ways ---------------------------------------------------------------


@pytest.mark.parametrize(
    "flags",
    [
        ["--source-workbook", "source_book.xlsx"],
        ["--image", "image.png"],
        ["--source-sheet", "source.json", "--image", "image.png"],
        ["--source-sheet", "source.json", "--source-workbook", "source_book.xlsx"],
        ["--source-sheet", "source.json", "--source-workbook", "source_book.xlsx", "--image", "image.png"],
        [],
    ],
    ids=["workbook_without_image", "image_alone", "image_with_source_sheet", "both_sources",
         "both_ways", "neither_way"],
)
def test_case_to_json_takes_the_source_sheet_or_the_source_workbook_with_the_image(tmp_path, capsys, flags):
    out = tmp_path / "out"
    with pytest.raises(SystemExit) as stop:
        cli.main(["case-to-json", "--case-workbook", "case.xlsx", "--out", str(out), *flags])
    assert stop.value.code == 2
    assert capsys.readouterr().out.splitlines()[-1] == json.dumps({"code": "usage"})
    assert not out.exists()


def test_the_command_function_refuses_a_mix_of_the_two_ways():
    with pytest.raises(ValueError):
        commands.run_case_to_json("case.xlsx", "out", source_sheet="source.json", source_workbook="source.xlsx",
                                  image="image.png")
    with pytest.raises(ValueError):
        commands.run_case_to_json("case.xlsx", "out", source_workbook="source.xlsx")
