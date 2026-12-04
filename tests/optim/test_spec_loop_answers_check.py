"""Stand-in tests of the command that checks an answer sheet (amendment 26, 26.8, item 7).

``python -m sketch2sim.optim.spec_loop.answers check PATH`` runs the loader on the
sheet at PATH and prints one JSON line ``{"code", "where"}`` for each problem, never a
value of the sheet; stage ``checks`` of the chain command runs it as a child (26.8,
item 8). The sheets are the made-up sheet of ``test_spec_loop_answers.py`` (names and
numbers that belong to no case), changed per test; the distinctive values are made-up
strings and numbers.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from sketch2sim.optim.spec_loop import answers

from .test_spec_loop_answers import _sheet, _source

ROOT = Path(__file__).resolve().parents[2]
MODULE = "sketch2sim.optim.spec_loop.answers"
LOADER_CODES = set(answers.ERRORS)
COMMAND_CODES = {"unreadable", "internal"}


def _write(folder: Path, sheet: dict, name: str = "sheet.json") -> Path:
    path = folder / name
    path.write_text(json.dumps(sheet), encoding="utf-8")
    return path


def _lines(out: str) -> list[dict]:
    return [json.loads(line) for line in out.splitlines()]


def _a_place(where: str) -> bool:
    """A place of the loader's own names, as :func:`answers.problem_where` reads one."""
    return where == "sheet" or answers.problem_where(where) == where


RESOLVED = "Peng Robinson"
"""A package that ``d0_driver.resolve_package`` resolves (one of its six spellings once
lower-cased); the made-up sheet's own, ``Package-X``, is none."""


def _with_package(value) -> dict:
    """The made-up sheet with the value of its package entry set to ``value``."""
    sheet = _sheet(_source())
    sheet["property_package"]["value"] = value
    return sheet


def _basis_on_a_temperature() -> dict:
    sheet = _sheet(_source())
    entry = sheet["values"][1]
    assert entry["quantity"] == "temperature"
    assert (entry["id"], entry["value"]) == ("a06", 40)
    entry["basis"] = "mole"
    return sheet


def _child(*args: str) -> subprocess.CompletedProcess:
    """The command as stage ``checks`` runs it: a child process of its own."""
    return subprocess.run(
        [sys.executable, "-m", MODULE, *args],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=120,
        check=False,
    )


def test_a_sheet_with_basis_on_a_temperature_fails_and_the_output_holds_no_value(
    tmp_path, capsys
):
    sheet = _basis_on_a_temperature()
    entry = sheet["values"][1]
    values = [entry["id"], str(entry["value"]), entry["basis"], entry["source_ref"]]
    values.append(entry["location"]["label"])

    code = answers.main(["check", str(_write(tmp_path, sheet))])

    out, err = capsys.readouterr()
    assert code == answers.CHECK_REFUSED != 0
    assert _lines(out) == [{"code": "basis", "where": "values[1]"}]
    assert err == ""
    assert [value for value in values if value in out] == []


def test_the_loaders_callers_get_what_they_got_before(tmp_path):
    sheet = _basis_on_a_temperature()
    text = "values[1] (a06): basis is only for a composition or a purity"

    with pytest.raises(answers.BadBasis) as raised:
        answers.load_answers(_write(tmp_path, sheet))

    assert raised.value.problems == [("basis", text)]
    assert answers.check_answers(sheet) == [("basis", text)]
    assert answers.ERRORS["basis"] is answers.BadBasis
    with pytest.raises(answers.BadBasis):
        answers.raise_problems([("basis", text)])


def test_a_sheet_that_loads_ends_with_exit_0_and_prints_nothing(tmp_path, capsys):
    path = _write(tmp_path, _with_package(RESOLVED))

    assert answers.main(["check", str(path)]) == 0
    assert capsys.readouterr() == ("", "")


def test_the_command_calls_the_loader_with_the_path_alone(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(
        answers, "load_answers", lambda *args, **kwargs: calls.append((args, kwargs))
    )

    assert answers.main(["check", str(tmp_path / "sheet.json")]) == 0
    assert calls == [((tmp_path / "sheet.json",), {})]


DISTINCT = {
    "id": "id-QZ7401",
    "flow": "flow-QZ7402",
    "unit": "unit-QZ7403",
    "place key": "key-QZ7404",
    "source": "source-QZ7405",
    "format": "format-QZ7406",
    "top key": "key-QZ7407",
    "pressure": -7408.25,
}


def _distinct_sheet() -> dict:
    """The made-up sheet with a distinctive value in each place where a problem's text
    of the loader quotes what the sheet holds."""
    sheet = _basis_on_a_temperature()
    flow, temperature, pressure = sheet["values"][:3]
    temperature["id"] = DISTINCT["id"]
    flow["value"] = DISTINCT["flow"]
    pressure["unit"] = DISTINCT["unit"]
    pressure["value"] = DISTINCT["pressure"]
    pressure["location"] = {**pressure["location"], DISTINCT["place key"]: 1}
    sheet["values"][3]["source"] = DISTINCT["source"]
    sheet["format"] = DISTINCT["format"]
    sheet[DISTINCT["top key"]] = True
    return sheet


def test_distinctive_values_of_the_sheet_reach_neither_stdout_nor_stderr(tmp_path):
    path = _write(tmp_path, _distinct_sheet(), "sheet-QZ7409.json")
    with pytest.raises(answers.AnswerFormatError) as raised:
        answers.load_answers(path)
    texts = "\n".join(text for _, text in raised.value.problems)
    marks = [str(value) for value in DISTINCT.values()] + ["QZ7409"]
    assert [mark for mark in marks if mark not in texts] == ["QZ7409"]

    done = _child("check", str(path))

    assert done.returncode == answers.CHECK_REFUSED == 3
    assert done.stderr == ""
    lines = _lines(done.stdout)
    assert [line["code"] for line in lines] == [c for c, _ in raised.value.problems]
    assert {"format", "sheet", "values[0]", "values[1]", "values[2]", "values[3]"} <= {
        line["where"] for line in lines
    }
    for mark in marks:
        assert mark not in done.stdout
        assert mark not in done.stderr


def test_the_command_runs_as_a_child_process_on_a_sheet_that_loads(tmp_path):
    done = _child("check", str(_write(tmp_path, _with_package(RESOLVED))))

    assert (done.returncode, done.stdout, done.stderr) == (0, "", "")


# -- the package (amendment 70, 70.7, item 1 (a); FIRST_ATTEMPT_RISKS.md, F3-1) ---------


def test_a_package_that_d0_does_not_resolve_refuses_the_sheet_at_the_check(
    tmp_path, capsys
):
    """A sheet that loads but names a package that ``resolve_package`` refuses ends with
    the fixed code and one line, its value nowhere in the output: stage checks then
    stops the chain before the fork, and not stage basis after it."""
    sheet = _with_package("Package-QZ7411")
    assert answers.check_answers(sheet) == []  # the loader alone takes it

    code = answers.main(["check", str(_write(tmp_path, sheet))])

    out, err = capsys.readouterr()
    assert code == answers.CHECK_REFUSED
    assert _lines(out) == [{"code": "value", "where": "property_package"}]
    assert err == "" and "QZ7411" not in out
    assert _a_place("property_package") and "value" in LOADER_CODES


def test_the_same_refusal_from_the_child_process(tmp_path):
    done = _child("check", str(_write(tmp_path, _with_package("Package-QZ7412"))))

    assert done.returncode == answers.CHECK_REFUSED
    assert _lines(done.stdout) == [{"code": "value", "where": "property_package"}]
    assert done.stderr == "" and "QZ7412" not in done.stdout


def test_every_spelling_that_d0_resolves_passes_and_not_given_is_not_held(
    tmp_path, capsys
):
    from sketch2sim.optim.spec_loop import d0_driver

    for i, key in enumerate(sorted(d0_driver.PACKAGE_ALIASES)):
        for spelling in (key, key.upper(), f"  {key.title()} "):
            path = _write(tmp_path, _with_package(spelling), f"sheet{i}.json")
            assert answers.main(["check", str(path)]) == 0, spelling
    sheet = _sheet(_source())
    sheet["property_package"] = answers.NOT_GIVEN
    assert answers.main(["check", str(_write(tmp_path, sheet))]) == 0
    assert capsys.readouterr() == ("", "")


def test_a_default_package_row_is_not_held_and_ends_with_exit_0(tmp_path, capsys):
    """A package entry given as a DEFAULT row (no value, a rule) loads; the check holds
    no package for it, as before the package check, and leaves its rule to stage checks's
    own check of the rules (the review of c0efd1e6, nit 2)."""
    sheet = _sheet(_source())
    entry = sheet["property_package"]
    entry.pop("value", None)
    entry.pop("source_ref", None)
    entry.update(source="DEFAULT", rule="QZ-RULE-7")
    path = _write(tmp_path, sheet)
    assert answers.load_answers(path).data["property_package"]["rule"] == "QZ-RULE-7"

    assert answers.check_lines(path) == []
    assert answers.main(["check", str(path)]) == 0
    assert capsys.readouterr() == ("", "")


def test_the_package_is_held_by_the_function_that_basis_and_d0_read_it_by(
    tmp_path, monkeypatch
):
    from sketch2sim.optim.spec_loop import d0_driver

    asked = []

    def resolve(name):
        asked.append(name)
        raise d0_driver.UnknownPackage("made up", [])

    monkeypatch.setattr(d0_driver, "resolve_package", resolve)
    path = _write(tmp_path, _with_package(RESOLVED))

    assert answers.check_lines(path) == [{"code": "value", "where": "property_package"}]
    assert asked == [RESOLVED]
    assert answers.package_resolves(RESOLVED) is False


def test_each_line_is_an_object_with_exactly_the_keys_code_and_where(tmp_path, capsys):
    sheet = _distinct_sheet()
    sheet["components"] = sheet["components"] + sheet["components"][:1]
    sheet["product"]["purity"]["basis"] = "mass"
    del sheet["columns"][0]["label"]

    path = _write(tmp_path, sheet)

    assert answers.main(["check", str(path)]) == answers.CHECK_REFUSED

    out, _ = capsys.readouterr()
    assert len(out.splitlines()) == len(answers.check_answers(sheet)) >= 10
    for raw in out.splitlines():
        line = json.loads(raw)
        assert list(line) == ["code", "where"]
        assert line["code"] in LOADER_CODES
        assert _a_place(line["where"])
    assert {"components", "components[2]", "product.purity", "columns[0]"} <= {
        json.loads(raw)["where"] for raw in out.splitlines()
    }


@pytest.mark.parametrize(
    ("contents", "code"),
    [
        (None, "unreadable"),
        (b'{"format": "QZ7411", ', "format"),
        (b'\xff\xfe{"QZ7411": 1}', "format"),
        (b"", "format"),
    ],
    ids=["missing", "not JSON", "not UTF-8", "empty"],
)
def test_a_file_that_cannot_be_read_or_is_not_json_ends_with_the_fixed_code(
    tmp_path, capsys, contents, code
):
    path = tmp_path / "sheet-QZ7410.json"
    if contents is not None:
        path.write_bytes(contents)

    assert answers.main(["check", str(path)]) == answers.CHECK_REFUSED

    out, err = capsys.readouterr()
    assert _lines(out) == [{"code": code, "where": "file"}]
    assert err == ""
    for mark in ("QZ7410", "QZ7411", "0xff", "line 1", "char"):
        assert mark not in out


def test_a_folder_in_place_of_the_sheet_is_unreadable(tmp_path, capsys):
    assert answers.main(["check", str(tmp_path)]) == answers.CHECK_REFUSED
    assert capsys.readouterr() == ('{"code": "unreadable", "where": "file"}\n', "")


def test_any_other_error_of_the_loader_is_one_fixed_line_without_its_text(
    tmp_path, capsys, monkeypatch
):
    def broken(path, **_):
        raise RuntimeError(f"QZ7412 {path}")

    monkeypatch.setattr(answers, "load_answers", broken)

    assert answers.main(["check", str(tmp_path / "s.json")]) == answers.CHECK_REFUSED
    assert capsys.readouterr() == ('{"code": "internal", "where": "loader"}\n', "")


@pytest.mark.parametrize(
    ("problems", "line"),
    [
        ([], {"code": "format", "where": "sheet"}),
        (
            [("QZ7413", "values[0] (QZ7414): a code the loader does not have")],
            {"code": "format", "where": "values[0]"},
        ),
    ],
    ids=["no problem", "an unknown code"],
)
def test_a_refusal_of_another_shape_still_ends_with_the_fixed_code_and_words(
    tmp_path, capsys, monkeypatch, problems, line
):
    def refused(path, **_):
        raise answers.AnswerFormatError(problems)

    monkeypatch.setattr(answers, "load_answers", refused)

    assert answers.main(["check", str(tmp_path / "s.json")]) == answers.CHECK_REFUSED
    out, err = capsys.readouterr()
    assert (_lines(out), err) == ([line], "")


@pytest.mark.parametrize(
    ("text", "where"),
    [
        ("values[1] (a06): basis is only for a composition or a purity", "values[1]"),
        ("values[12]: the entry is not an object", "values[12]"),
        ("components[0] (a02): the id is missing", "components[0]"),
        (
            "answers_to_questions[2] (q1): the entry has no source",
            "answers_to_questions[2]",
        ),
        (
            "columns[0].stages (s1): value 0 does not fit stage_count",
            "columns[0].stages",
        ),
        ("columns[3].feed_stage: quantity must be feed_stage", "columns[3].feed_stage"),
        ("columns[2]: an object with a label", "columns[2]"),
        ("product.purity: the basis is mole", "product.purity"),
        ("product.stream is missing", "product.stream"),
        ("product is an object with stream, component and purity", "product"),
        ("property_package (a01): source 'x' is not one of ()", "property_package"),
        ("components is a non-empty list", "components"),
        ("a component is named twice", "components"),
        ("format is 'x-1', not 's2s-answers-1'", "format"),
        ("source_sheet_sha256 is 64 lowercase hex digits", "source_sheet_sha256"),
        ("case is missing", "case"),
        ("keys ['x'] are not part of s2s-answers-1", "sheet"),
        ("the answer sheet is not a JSON object", "sheet"),
        ("a06: converted_from names no line", "sheet"),
        ("values[1]x: a head without its end", "sheet"),
        ("formats are not a place", "sheet"),
        ("", "sheet"),
    ],
)
def test_where_is_a_place_in_the_loaders_own_names_only(text, where):
    assert answers.problem_where(text) == where


def test_the_module_docstring_states_the_command_the_keys_and_the_exit_code():
    doc = " ".join(answers.__doc__.split())
    assert "python -m sketch2sim.optim.spec_loop.answers check PATH" in doc
    assert f"Exit {answers.CHECK_REFUSED} (:data:`CHECK_REFUSED`)" in doc
    assert "exactly the keys ``code`` and ``where``" in doc
    for code in sorted(COMMAND_CODES):
        assert f"``{code}``" in doc


def test_a_usage_error_is_argparses_own(capsys):
    with pytest.raises(SystemExit) as raised:
        answers.main([])

    assert raised.value.code == 2
    assert capsys.readouterr().out == ""
