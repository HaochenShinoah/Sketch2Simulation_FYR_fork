"""Stand-in tests of the case workbook, ``sketch2sim.optim.case_sheet``.

Made-up values only: the package's examples (the example of ANSWERS_FORMAT.md and a
made-up reactions file that uses every optional key) and made-up changes to them. No file
of a development case is read or copied here. Each test writes only into its own tmp_path.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import openpyxl
import pytest
from openpyxl.utils import get_column_letter

from sketch2sim.optim import reaction_step
from sketch2sim.optim.case_sheet import __main__ as cli
from sketch2sim.optim.case_sheet import catalogue as cat
from sketch2sim.optim.case_sheet import commands, examples, tables

MARK = "Zq-mark-5521"


def _write(path: Path, obj: Any) -> Path:
    path.write_bytes(commands.dump(obj))
    return path


def _run(capsys: pytest.CaptureFixture[str], *argv: str) -> tuple[int, list[dict[str, str]]]:
    code = cli.main(list(argv))
    captured = capsys.readouterr()
    assert "Traceback" not in captured.out + captured.err
    return code, [json.loads(line) for line in captured.out.splitlines() if line.strip()]


def _book(tmp_path: Path, capsys: pytest.CaptureFixture[str], answers: Any, reactions: Any = None) -> Path:
    argv = ["--answers", str(_write(tmp_path / "answers.json", answers))]
    if reactions is not None:
        argv += ["--reactions", str(_write(tmp_path / "reactions.json", reactions))]
    book = tmp_path / "case.xlsx"
    assert _run(capsys, "from-json", *argv, str(book)) == (0, [])
    return book


def _clear(book: Path, column: str) -> None:
    """Empty every cell of a column, by its header, on every sheet that has it."""
    wb = openpyxl.load_workbook(book)
    for ws in wb.worksheets:
        for cell in ws[1]:
            if cell.value == column:
                for row in range(2, ws.max_row + 1):
                    ws.cell(row, cell.column).value = None
    wb.save(book)


# -- the empty workbook (A.8) ------------------------------------------------------------


def test_new_writes_the_catalogue_with_headers_dropdowns_and_text_columns(tmp_path, capsys):
    dest = tmp_path / "empty.xlsx"
    assert _run(capsys, "new", str(dest)) == (0, [])
    wb = openpyxl.load_workbook(dest)
    assert wb.sheetnames == [s.name for s in cat.SHEETS]
    for sheet in cat.SHEETS:
        ws = wb[sheet.name]
        assert [c.value for c in ws[1]] == list(sheet.names)
        assert ws.max_row == 1
        rules = {str(v.sqref): v.formula1 for v in ws.data_validations.dataValidation}
        for index, column in enumerate(sheet.columns, 1):
            letter = get_column_letter(index)
            cells = f"{letter}2" if sheet.single else f"{letter}2:{letter}1048576"
            if column.choices:
                assert rules.pop(cells) == '"' + ",".join(column.choices) + '"'
            if column.kind in (cat.TEXT, cat.WORD):
                assert ws.column_dimensions[letter].number_format == "@"
                assert ws.cell(1, index).number_format == "@"
            assert ws.cell(1, index).comment is not None
        assert rules == {}
    assert _run(capsys, "check", str(dest)) == (0, [])


def test_new_never_writes_over_a_file(tmp_path, capsys):
    dest = tmp_path / "empty.xlsx"
    dest.write_bytes(b"")
    assert _run(capsys, "new", str(dest)) == (3, [{"code": "exists", "where": "dest"}])
    assert dest.read_bytes() == b""


# -- from-json, to-json, roundtrip and compare (A.1 item 5, A.4, A.9) --------------------


@pytest.mark.parametrize("full", [False, True], ids=["page_example", "every_key"])
def test_from_json_then_to_json_gives_the_same_content_and_bytes(tmp_path, capsys, full):
    answers = examples.answers_full() if full else examples.answers_example()
    reactions = examples.reactions_full() if full else None
    book = _book(tmp_path, capsys, answers, reactions)
    out = tmp_path / "out"
    assert _run(capsys, "to-json", str(book), "--out", str(out)) == (0, [])
    assert (out / "answers.json").read_bytes() == commands.dump(answers)
    if full:
        assert (out / "reactions.json").read_bytes() == commands.dump(reactions)
    else:
        assert not (out / "reactions.json").exists()
    record = json.loads((out / "sheet_conversion.json").read_text(encoding="ascii"))
    assert record["format"] == commands.RECORD_FORMAT
    assert record["workbook"]["sha256"] == hashlib.sha256(book.read_bytes()).hexdigest()
    assert [f["sha256"] for f in record["outputs"]] == [
        hashlib.sha256((out / f["file"]).read_bytes()).hexdigest() for f in record["outputs"]
    ]
    argv = ["--answers", str(tmp_path / "answers.json")]
    if full:
        argv += ["--reactions", str(tmp_path / "reactions.json")]
    assert _run(capsys, "roundtrip", *argv) == (0, [])
    assert _run(capsys, "compare", "--workbook", str(book), *argv) == (0, [])


def test_a_whole_float_comes_back_as_an_int_and_is_named_by_its_place(tmp_path, capsys):
    answers = examples.answers_example()
    answers["values"][2]["value"] = 40.0
    a = _write(tmp_path / "answers.json", answers)
    assert _run(capsys, "roundtrip", "--answers", str(a)) == (
        0, [{"code": "number_type", "file": "answers", "where": "values[2].value"}])


def test_a_count_is_written_as_an_int(tmp_path, capsys):
    answers = examples.answers_full()
    answers["version"] = 2.0
    answers["columns"][0]["stages"]["value"] = 20.0
    book = _book(tmp_path, capsys, answers)
    out = tmp_path / "out"
    assert _run(capsys, "to-json", str(book), "--out", str(out)) == (0, [])
    written = json.loads((out / "answers.json").read_text(encoding="ascii"))
    assert type(written["version"]) is int
    assert type(written["columns"][0]["stages"]["value"]) is int


def test_from_json_stops_on_a_float_that_a_cell_cannot_hold(tmp_path, capsys):
    answers = examples.answers_example()
    answers["values"][2]["value"] = 0.1 + 0.2
    a = _write(tmp_path / "answers.json", answers)
    book = tmp_path / "case.xlsx"
    assert _run(capsys, "from-json", "--answers", str(a), str(book)) == (
        3, [{"code": "precision", "sheet": "values", "cell": "G4", "file": "answers", "where": "values[2].value"}])
    assert not book.exists()


def test_from_json_refuses_an_unknown_key_by_its_position(tmp_path, capsys):
    answers = examples.answers_example()
    answers["values"][0][MARK] = MARK
    a = _write(tmp_path / "answers.json", answers)
    book = tmp_path / "case.xlsx"
    code, lines = _run(capsys, "from-json", "--answers", str(a), str(book))
    assert (code, lines) == (3, [{"code": "unknown_key", "file": "answers", "where": "values[0][7]"}])
    assert not book.exists()


def test_from_json_refuses_a_null_where_an_empty_cell_would_mean_absent(tmp_path, capsys):
    answers = examples.answers_example()
    answers["values"][0]["basis"] = None
    a = _write(tmp_path / "answers.json", answers)
    assert _run(capsys, "from-json", "--answers", str(a), str(tmp_path / "case.xlsx")) == (
        3, [{"code": "null", "file": "answers", "where": "values[0].basis"}])


def test_compare_names_a_changed_value_by_its_place(tmp_path, capsys):
    answers = examples.answers_example()
    book = _book(tmp_path, capsys, answers)
    wb = openpyxl.load_workbook(book)
    wb["values"]["G2"].value = 1001
    wb.save(book)
    assert _run(capsys, "compare", "--workbook", str(book), "--answers", str(tmp_path / "answers.json")) == (
        4, [{"code": "differs", "file": "answers", "where": "values[0].value"}])


# -- check: the strict reader and the cell rules (A.7, A.9, A.12) ------------------------


def test_check_names_the_cell_and_never_the_content(tmp_path, capsys):
    book = _book(tmp_path, capsys, examples.answers_full(), examples.reactions_full())
    wb = openpyxl.load_workbook(book)
    wb["values"]["G2"].value = "1,000"
    wb["values"]["C3"].value = 5521
    wb["values"]["B4"].value = MARK
    wb["reactions"]["H2"].value = MARK
    wb["case"]["B2"].value = 2.5
    wb["compositions"]["C2"].value = "=1/2"
    wb["values"]["G5"].number_format = "0.0%"
    wb.create_sheet(MARK)
    wb.save(book)
    code, lines = _run(capsys, "check", str(book))
    assert code == 3
    for line in (
        {"code": "number_text", "sheet": "values", "cell": "G2"},
        {"code": "not_text", "sheet": "values", "cell": "C3"},
        {"code": "not_in_list", "sheet": "values", "cell": "B4", "rule": tables.RULES["not_in_list"]},
        {"code": "not_in_list", "sheet": "reactions", "cell": "H2", "rule": tables.RULES["not_in_list"]},
        {"code": "not_whole", "sheet": "case", "cell": "B2"},
        {"code": "formula", "sheet": "compositions", "cell": "C2"},
        {"code": "number_format", "sheet": "values", "cell": "G5"},
        {"code": "unknown_sheet", "sheet": f"#{len(cat.SHEETS) + 1}"},
    ):
        assert line in lines
    text = json.dumps(lines)
    assert MARK not in text and "5521" not in text and "1,000" not in text


def test_check_refuses_a_hidden_column_a_merged_cell_and_a_cell_outside_the_table(tmp_path, capsys):
    book = _book(tmp_path, capsys, examples.answers_example())
    wb = openpyxl.load_workbook(book)
    wb["values"].column_dimensions["N"].hidden = True
    wb["components"].merge_cells("A2:B2")
    wb["product"]["A3"].value = "P-2"
    wb["values"]["Z9"].value = 1
    wb.save(book)
    code, lines = _run(capsys, "check", str(book))
    assert code == 3
    for line in (
        {"code": "hidden", "sheet": "values", "cell": "N1"},
        {"code": "merged", "sheet": "components", "cell": "A2"},
        {"code": "outside_table", "sheet": "product", "cell": "A3"},
        {"code": "outside_table", "sheet": "values", "cell": "Z9"},
    ):
        assert line in lines


def test_check_names_a_reference_that_names_no_row(tmp_path, capsys):
    book = _book(tmp_path, capsys, examples.answers_full(), examples.reactions_full())
    wb = openpyxl.load_workbook(book)
    wb["compositions"]["A2"].value = "a99"
    wb["constants"]["B2"].value = "set-9"
    wb.save(book)
    code, lines = _run(capsys, "check", str(book))
    assert code == 3
    assert {"code": "reference", "sheet": "compositions", "cell": "A2"} in lines
    assert {"code": "reference", "sheet": "constants", "cell": "B2"} in lines


# -- to-json: the real loaders run on what it wrote (section 2, item 2) ------------------


def test_to_json_stops_when_a_loader_refuses_and_leaves_no_file(tmp_path, capsys):
    book = _book(tmp_path, capsys, examples.answers_example())
    wb = openpyxl.load_workbook(book)
    wb["values"]["D2"].value = "product"
    wb.save(book)
    out = tmp_path / "out"
    code, lines = _run(capsys, "to-json", str(book), "--out", str(out))
    assert code == 3
    assert {"code": "answers_loader", "sheet": "values", "cell": "A2", "file": "answers",
            "where": "values[0]", "loader_code": "comparison_only"} in lines
    assert not out.exists()


def test_to_json_stops_when_the_reactions_reader_refuses(tmp_path, capsys):
    book = _book(tmp_path, capsys, examples.answers_full(), examples.reactions_full())
    wb = openpyxl.load_workbook(book)
    wb["stoichiometry"]["C2"].value = 1
    wb.save(book)
    out = tmp_path / "out"
    code, lines = _run(capsys, "to-json", str(book), "--out", str(out))
    assert code == 3
    assert {"code": "reactions_loader", "sheet": "reactions", "cell": "A2", "file": "reactions",
            "where": "reactions[0]"} in lines
    assert not out.exists()


def test_to_json_never_writes_over_a_file(tmp_path, capsys):
    book = _book(tmp_path, capsys, examples.answers_example())
    out = tmp_path / "out"
    out.mkdir()
    (out / "answers.json").write_bytes(b"{}")
    assert _run(capsys, "to-json", str(book), "--out", str(out)) == (
        3, [{"code": "exists", "where": "answers.json"}])
    assert (out / "answers.json").read_bytes() == b"{}"


# -- the source-line cell (A.10) ---------------------------------------------------------


def _source(tmp_path: Path, extra_line: dict[str, Any] | None = None) -> tuple[Path, dict[str, Any]]:
    source = examples.source_sheet()
    if extra_line is not None:
        source["values"].append(extra_line)
    path = _write(tmp_path / "source.json", source)
    answers = examples.answers_example()
    answers["source_sheet_sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    return path, answers


def test_to_json_fills_each_empty_source_line_from_the_one_line_that_fits(tmp_path, capsys):
    source, answers = _source(tmp_path)
    book = _book(tmp_path, capsys, answers)
    _clear(book, "source_ref")
    _clear(book, "package_source_ref")
    _clear(book, "purity_source_ref")
    out = tmp_path / "out"
    assert _run(capsys, "to-json", str(book), "--out", str(out), "--source-sheet", str(source)) == (0, [])
    assert (out / "answers.json").read_bytes() == commands.dump(answers)
    record = json.loads((out / "sheet_conversion.json").read_text(encoding="ascii"))
    wanted = [e["id"] for e in [answers["property_package"], *answers["components"],
                                answers["product"]["purity"], *answers["values"],
                                answers["columns"][0]["condenser_type"]] if e["source"] != "DEFAULT"]
    assert record["filled_source_ref"] == wanted


def test_to_json_never_overwrites_a_typed_source_line(tmp_path, capsys):
    source, answers = _source(tmp_path)
    answers["values"][0]["source_ref"] = "p09"
    book = _book(tmp_path, capsys, answers)
    out = tmp_path / "out"
    code, lines = _run(capsys, "to-json", str(book), "--out", str(out), "--source-sheet", str(source))
    assert code == 0
    assert json.loads((out / "answers.json").read_text(encoding="ascii"))["values"][0]["source_ref"] == "p09"


def test_to_json_stops_on_two_lines_that_fit_and_on_none(tmp_path, capsys):
    twin = dict(examples.source_sheet()["values"][0], id="p99")
    source, answers = _source(tmp_path, twin)
    answers["values"][2]["value"] = 41
    book = _book(tmp_path, capsys, answers)
    _clear(book, "source_ref")
    out = tmp_path / "out"
    code, lines = _run(capsys, "to-json", str(book), "--out", str(out), "--source-sheet", str(source))
    assert code == 3
    assert {"code": "many_matches", "sheet": "values", "cell": "N2"} in lines
    assert {"code": "no_match", "sheet": "values", "cell": "N4"} in lines
    assert not out.exists() or list(out.iterdir()) == []


def test_to_json_stops_on_a_source_sheet_of_another_hash(tmp_path, capsys):
    source, answers = _source(tmp_path)
    book = _book(tmp_path, capsys, answers)
    _write(source, examples.source_sheet() | {"citation": "another drawing"})
    out = tmp_path / "out"
    assert _run(capsys, "to-json", str(book), "--out", str(out), "--source-sheet", str(source)) == (
        3, [{"code": "source_sheet", "sheet": "case", "cell": "E2"}])


# -- the closed lists of the limits, pinned against the reader (A.7) ---------------------


@pytest.mark.parametrize("quantity", cat.LIMIT_QUANTITIES)
@pytest.mark.parametrize("bound", cat.LIMIT_BOUNDS)
def test_the_reader_takes_each_limit_word_of_the_catalogue(tmp_path, quantity, bound):
    data = examples.reactions_full()
    data["limits"] = [{"id": "lim-9", "quantity": quantity, "location": {"kind": "unit", "label": "R-1"},
                       "bound": bound, "value": 1.5, "unit": "bar" if quantity == "pressure" else "C"}]
    reactions, limits = reaction_step.read_reactions(_write(tmp_path / "reactions.json", data))
    assert [(x.quantity, x.bound) for x in limits] == [(quantity, bound)]


@pytest.mark.parametrize(("key", "word"), [("quantity", "flow"), ("bound", "exact")])
def test_the_reader_refuses_a_limit_word_outside_the_catalogue(tmp_path, key, word):
    data = examples.reactions_full()
    data["limits"][0][key] = word
    with pytest.raises(reaction_step.ReactionStepError):
        reaction_step.read_reactions(_write(tmp_path / "reactions.json", data))


# -- the command line (A.12) -------------------------------------------------------------


def test_a_usage_error_echoes_nothing_typed(capsys):
    with pytest.raises(SystemExit) as stop:
        cli.main(["to-json", MARK])
    captured = capsys.readouterr()
    assert stop.value.code == 2
    assert captured.out == '{"code": "usage"}\n'
    assert MARK not in captured.out + captured.err


def test_an_internal_error_prints_one_line_and_no_traceback(capsys, monkeypatch, tmp_path):
    def broken(*args: Any) -> None:
        raise RuntimeError(MARK)

    monkeypatch.setattr(commands, "run_new", broken)
    assert _run(capsys, "new", str(tmp_path / "x.xlsx")) == (5, [{"code": "internal"}])


def test_the_self_check_passes(capsys):
    assert _run(capsys, "self-check") == (0, [])
