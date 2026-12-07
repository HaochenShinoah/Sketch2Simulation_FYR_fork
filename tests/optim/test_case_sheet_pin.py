"""Stand-in tests of the pin ``source_sheet_sha256`` of the case workbook (amendment 226,
226.5 item 5; amendment 227, 227.3 items 1 to 3): ``to-json --source-sheet`` checks a typed
pin and fills an empty one, and says which in its record; without a source file an empty
pin stays a refusal, and a file that is not a source sheet fills no pin; ``from-json
--empty-pin`` and ``compare --empty-pin``; and the first way of ``case-to-json`` (the source
stays JSON).

Made-up values only: the package's examples. No file of a development case is read or
copied here. Each test writes only into its own tmp_path.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import openpyxl
import pytest

from sketch2sim.optim.case_sheet import __main__ as cli
from sketch2sim.optim.case_sheet import commands, examples, selfcheck
from sketch2sim.optim.spec_loop import answers as answers_loader

PIN_CELL = {"sheet": "case", "cell": "E2"}
# the fixed names of case-to-json (amendment 227, 227.3 item 3), written out here rather than
# taken from the constant under test
CASE_OUT_NAMES = ("source.json", "answers.json", "reactions.json", "drawing.json", "sheet_conversion.json")


def _write(path: Path, obj: Any) -> Path:
    path.write_bytes(commands.dump(obj))
    return path


def _run(capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, list[dict[str, str]]]:
    code = cli.main(list(argv))
    captured = capsys.readouterr()
    assert "Traceback" not in captured.out + captured.err
    return code, [json.loads(line) for line in captured.out.splitlines() if line.strip()]


def _case(tmp_path: Path) -> tuple[Path, Path, dict[str, Any]]:
    """The made-up source file and answers file, the answers pinned to the source's bytes."""
    source = _write(tmp_path / "source.json", examples.source_sheet())
    answers = examples.answers_example()
    answers["source_sheet_sha256"] = hashlib.sha256(source.read_bytes()).hexdigest()
    return source, _write(tmp_path / "answers.json", answers), answers


def _book(tmp_path: Path, capsys: pytest.CaptureFixture[str], answers: Path, *flags: str) -> Path:
    book = tmp_path / "case.xlsx"
    assert _run(capsys, "from-json", "--answers", str(answers), *flags, str(book)) == (0, [])
    return book


def _pin_cell(book: Path) -> Any:
    ws = openpyxl.load_workbook(book)["case"]
    header = [cell.value for cell in ws[1]]
    return ws.cell(2, header.index("source_sheet_sha256") + 1).value


def _record(folder: Path) -> dict[str, Any]:
    return json.loads((folder / "sheet_conversion.json").read_text(encoding="ascii"))


# -- from-json and compare with --empty-pin -------------------------------------------------


def test_from_json_with_empty_pin_leaves_the_cell_empty_and_its_record_says_so(tmp_path, capsys):
    _, answers_path, _ = _case(tmp_path)
    record = tmp_path / "record.json"
    book = _book(tmp_path, capsys, answers_path, "--record", str(record), "--empty-pin")
    assert _pin_cell(book) is None
    assert json.loads(record.read_text(encoding="ascii"))["source_sheet_sha256_cell"] == "left empty"
    # without the flag the cell holds the typed pin, and the record does not name it
    other, record_2 = tmp_path / "other", tmp_path / "record_2.json"
    other.mkdir()
    typed = other / "case.xlsx"
    assert _run(capsys, "from-json", "--answers", str(answers_path), "--record", str(record_2), str(typed)) == (0, [])
    assert _pin_cell(typed) == json.loads(answers_path.read_text(encoding="ascii"))["source_sheet_sha256"]
    assert "source_sheet_sha256_cell" not in json.loads(record_2.read_text(encoding="ascii"))


def test_compare_leaves_the_pin_out_only_with_empty_pin(tmp_path, capsys):
    _, answers_path, _ = _case(tmp_path)
    book = _book(tmp_path, capsys, answers_path, "--empty-pin")
    # one line names the key that is left out; it changes no exit code (amendment 228, 228.3 item 3)
    not_compared = {"code": "not_compared", "file": "answers", "where": "source_sheet_sha256",
                    "rule": commands.RULE_EMPTY_PIN}
    assert _run(capsys, "compare", "--workbook", str(book), "--answers", str(answers_path), "--empty-pin") == (
        0, [not_compared])
    assert _run(capsys, "compare", "--workbook", str(book), "--answers", str(answers_path)) == (
        4, [{"code": "absent", "file": "answers", "where": "source_sheet_sha256"}])


def test_compare_with_empty_pin_refuses_a_workbook_whose_pin_is_typed(tmp_path, capsys):
    _, answers_path, _ = _case(tmp_path)
    book = _book(tmp_path, capsys, answers_path)
    assert _run(capsys, "compare", "--workbook", str(book), "--answers", str(answers_path), "--empty-pin") == (
        3, [{"code": "typed_pin", **PIN_CELL, "rule": commands.RULE_EMPTY_PIN}])
    # without the flag the typed pin is compared as any key
    assert _run(capsys, "compare", "--workbook", str(book), "--answers", str(answers_path)) == (0, [])


# -- to-json and case-to-json with the source file -----------------------------------------


@pytest.mark.parametrize("command", ["to-json", "case-to-json"])
def test_an_empty_pin_is_filled_from_the_source_file_at_its_place(tmp_path, capsys, command):
    source, answers_path, answers = _case(tmp_path)
    book = _book(tmp_path, capsys, answers_path, "--empty-pin")
    out = tmp_path / "out"
    argv = [str(book)] if command == "to-json" else ["--case-workbook", str(book)]
    assert _run(capsys, command, *argv, "--out", str(out), "--source-sheet", str(source)) == (0, [])
    # the filled pin stands where a typed one stands (after status): the file comes back byte for byte
    assert (out / "answers.json").read_bytes() == commands.dump(answers)
    record = _record(out)
    assert record["command"] == command
    assert record["source_sheet_sha256_cell"] == "filled"
    assert record["source_sheet"] == {"file": "source.json", "sha256": answers["source_sheet_sha256"]}
    assert record["workbook"] == {"file": "case.xlsx", "sha256": hashlib.sha256(book.read_bytes()).hexdigest()}
    assert [entry["file"] for entry in record["outputs"]] == ["answers.json"]


@pytest.mark.parametrize("command", ["to-json", "case-to-json"])
def test_a_typed_pin_is_checked_and_kept(tmp_path, capsys, command):
    source, answers_path, answers = _case(tmp_path)
    book = _book(tmp_path, capsys, answers_path)
    out = tmp_path / "out"
    argv = [str(book)] if command == "to-json" else ["--case-workbook", str(book)]
    assert _run(capsys, command, *argv, "--out", str(out), "--source-sheet", str(source)) == (0, [])
    assert (out / "answers.json").read_bytes() == commands.dump(answers)
    assert _record(out)["source_sheet_sha256_cell"] == "typed"


@pytest.mark.parametrize("command", ["to-json", "case-to-json"])
def test_a_typed_pin_of_another_file_is_refused_at_its_cell_and_nothing_is_written(tmp_path, capsys, command):
    source, answers_path, _ = _case(tmp_path)
    book = _book(tmp_path, capsys, answers_path)
    _write(source, examples.source_sheet() | {"citation": "another made-up drawing"})
    out = tmp_path / "out"
    argv = [str(book)] if command == "to-json" else ["--case-workbook", str(book)]
    assert _run(capsys, command, *argv, "--out", str(out), "--source-sheet", str(source)) == (
        3, [{"code": "source_sheet", **PIN_CELL}])
    assert not out.exists()


@pytest.mark.parametrize("command", ["to-json", "case-to-json"])
def test_a_typed_pin_in_upper_case_letters_is_refused_at_its_cell(tmp_path, capsys, command):
    # the compare stays exact, as the chain's is: a hash is written in lower-case letters (amendment
    # 234, 234.4 item 6 (d))
    source, answers_path, answers = _case(tmp_path)
    book = _book(tmp_path, capsys, answers_path)
    wb = openpyxl.load_workbook(book)
    ws = wb["case"]
    header = [cell.value for cell in ws[1]]
    ws.cell(2, header.index("source_sheet_sha256") + 1).value = answers["source_sheet_sha256"].upper()
    wb.save(book)
    out = tmp_path / "out"
    argv = [str(book)] if command == "to-json" else ["--case-workbook", str(book)]
    assert _run(capsys, command, *argv, "--out", str(out), "--source-sheet", str(source)) == (
        3, [{"code": "source_sheet", **PIN_CELL}])
    assert not out.exists()


@pytest.mark.parametrize("command", ["to-json", "case-to-json"])
@pytest.mark.parametrize(
    "kind, line",
    [
        ("not_json", {"code": "json", "file": "source", "where": "file"}),
        ("missing", {"code": "unreadable", "file": "source", "where": "file"}),
    ],
)
def test_an_empty_pin_with_a_source_file_that_is_not_json_or_missing_is_refused(tmp_path, capsys, command, kind,
                                                                                  line):
    source, answers_path, _ = _case(tmp_path)
    book = _book(tmp_path, capsys, answers_path, "--empty-pin")
    if kind == "missing":
        source.unlink()
    else:
        source.write_bytes(b"made-up, no JSON\n")
    out = tmp_path / "out"
    argv = [str(book)] if command == "to-json" else ["--case-workbook", str(book)]
    assert _run(capsys, command, *argv, "--out", str(out), "--source-sheet", str(source)) == (3, [line])
    assert not out.exists()


@pytest.mark.parametrize("command", ["to-json", "case-to-json"])
def test_an_empty_pin_is_not_filled_from_a_file_that_is_not_a_source_sheet(tmp_path, capsys, command):
    # the answers file itself given as the source file: the source format's check names its
    # places and the loader's code words, never a text of the check
    _, answers_path, answers = _case(tmp_path)
    book = _book(tmp_path, capsys, answers_path, "--empty-pin")
    out = tmp_path / "out"
    argv = [str(book)] if command == "to-json" else ["--case-workbook", str(book)]
    code, lines = _run(capsys, command, *argv, "--out", str(out), "--source-sheet", str(answers_path))
    assert code == 3
    assert {"code": "source_loader", "file": "source", "where": "format", "loader_code": "format"} in lines
    assert all(set(line) == {"code", "file", "where", "loader_code"} and line["code"] == "source_loader"
               and line["file"] == "source" for line in lines)
    assert len(lines) == len({json.dumps(line, sort_keys=True) for line in lines})
    assert {line["loader_code"] for line in lines} <= set(answers_loader.ERRORS)
    assert not out.exists()
    # the same file under a typed pin that names it: the pin is the user's word for the file,
    # and the source format is the chain's check
    answers["source_sheet_sha256"] = hashlib.sha256(answers_path.read_bytes()).hexdigest()
    (tmp_path / "typed").mkdir()
    typed = _book(tmp_path / "typed", capsys, _write(tmp_path / "typed" / "answers.json", answers))
    assert _run(capsys, command, *([str(typed)] if command == "to-json" else ["--case-workbook", str(typed)]),
                "--out", str(out), "--source-sheet", str(answers_path)) == (0, [])
    assert _record(out)["source_sheet_sha256_cell"] == "typed"


def test_an_empty_pin_without_a_source_file_stays_a_refusal(tmp_path, capsys):
    _, answers_path, _ = _case(tmp_path)
    book = _book(tmp_path, capsys, answers_path, "--empty-pin")
    out = tmp_path / "out"
    assert _run(capsys, "to-json", str(book), "--out", str(out)) == (
        3, [{"code": "answers_loader", **PIN_CELL, "file": "answers", "where": "source_sheet_sha256",
             "loader_code": "format"}])
    # the folder that the command made is removed with what it wrote
    assert not out.exists()


def test_the_pin_fill_and_the_source_lines_fill_go_together(tmp_path, capsys):
    source, answers_path, answers = _case(tmp_path)
    book = _book(tmp_path, capsys, answers_path, "--empty-pin")
    # empty every source_ref cell as well: both fills come from the one source file
    wb = openpyxl.load_workbook(book)
    for ws in wb.worksheets:
        for cell in ws[1]:
            if cell.value in ("source_ref", "package_source_ref", "purity_source_ref"):
                for row in range(2, ws.max_row + 1):
                    ws.cell(row, cell.column).value = None
    wb.save(book)
    out = tmp_path / "out"
    assert _run(capsys, "case-to-json", "--case-workbook", str(book), "--out", str(out),
                "--source-sheet", str(source)) == (0, [])
    assert (out / "answers.json").read_bytes() == commands.dump(answers)
    record = _record(out)
    assert record["source_sheet_sha256_cell"] == "filled"
    # each entry that comes from the drawing or from the user's answer, in the file's order
    wanted = [entry["id"] for _, entry in answers_loader.iter_entries(answers)
              if entry.get("source") in ("drawing", "answer")]
    assert wanted and record["filled_source_ref"] == wanted


def test_case_to_json_writes_the_reactions_file_where_the_workbook_holds_a_reaction(tmp_path, capsys):
    source = _write(tmp_path / "source.json", examples.source_sheet())
    answers = examples.answers_full()
    answers["source_sheet_sha256"] = hashlib.sha256(source.read_bytes()).hexdigest()
    reactions = examples.reactions_full()
    book = tmp_path / "case.xlsx"
    assert _run(capsys, "from-json", "--answers", str(_write(tmp_path / "answers.json", answers)),
                "--reactions", str(_write(tmp_path / "reactions.json", reactions)), "--empty-pin", str(book)) == (0, [])
    out = tmp_path / "out"
    assert _run(capsys, "case-to-json", "--case-workbook", str(book), "--out", str(out),
                "--source-sheet", str(source)) == (0, [])
    assert (out / "answers.json").read_bytes() == commands.dump(answers)
    assert (out / "reactions.json").read_bytes() == commands.dump(reactions)
    record = _record(out)
    assert [entry["file"] for entry in record["outputs"]] == ["answers.json", "reactions.json"]
    assert record["loaders"] == {"answers": "load_answers: accepted", "reactions": "read_reactions: accepted"}
    assert record["source_sheet_sha256_cell"] == "filled"


# -- case-to-json: its folder and its arguments ----------------------------------------------


@pytest.mark.parametrize("name", CASE_OUT_NAMES)
def test_case_to_json_refuses_a_folder_that_holds_a_file_of_its_fixed_names(tmp_path, capsys, name):
    source, answers_path, _ = _case(tmp_path)
    book = _book(tmp_path, capsys, answers_path, "--empty-pin")
    out = tmp_path / "out"
    out.mkdir()
    (out / name).write_bytes(b"")
    assert _run(capsys, "case-to-json", "--case-workbook", str(book), "--out", str(out),
                "--source-sheet", str(source)) == (3, [{"code": "exists", "where": name}])
    assert [path.name for path in out.iterdir()] == [name]


def test_case_to_json_writes_into_a_folder_that_it_makes(tmp_path, capsys):
    source, answers_path, _ = _case(tmp_path)
    book = _book(tmp_path, capsys, answers_path, "--empty-pin")
    out = tmp_path / "made" / "out"
    assert _run(capsys, "case-to-json", "--case-workbook", str(book), "--out", str(out),
                "--source-sheet", str(source)) == (0, [])
    assert sorted(path.name for path in out.iterdir()) == ["answers.json", "sheet_conversion.json"]


@pytest.mark.parametrize(
    "argv",
    [
        ["--case-workbook", "case.xlsx", "--out", "out"],
        ["--out", "out", "--source-sheet", "source.json"],
        ["--case-workbook", "case.xlsx", "--source-sheet", "source.json"],
    ],
    ids=["no_source_file", "no_case_workbook", "no_out"],
)
def test_case_to_json_without_one_of_its_files_is_a_usage_error(capsys, argv):
    with pytest.raises(SystemExit) as stop:
        cli.main(["case-to-json", *argv])
    assert stop.value.code == 2
    assert capsys.readouterr().out.splitlines()[-1] == json.dumps({"code": "usage"})


# -- the self-check ---------------------------------------------------------------------------


def test_the_self_check_covers_both_ways_of_the_pin():
    assert "pin" in [name for name, _ in selfcheck.CHECKS]
    assert selfcheck._pin() is True
    assert selfcheck.run() == (0, [])
