from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

from tests.optim import c_r_helpers as helpers
from tests.optim.fake_hysys import no_real_hysys  # noqa: F401 - the guard, autouse

AID = Path(__file__).resolve().parents[2] / "tools" / "sprint" / "prompt_audit_aid.py"


def _load_aid():
    spec = importlib.util.spec_from_file_location("c_r_prompt_audit_aid", AID)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


aid = _load_aid()

HANDBOOK = (
    "import csv\n"
    "import json\n"
    "from typing import NamedTuple\n"
    "\n"
    'BLOCK_HEADING = "=== made-up cards ==="\n'
    'RELATED_HEADING = "=== made-up related cards ==="\n'
    'BLOCK_END = "=== end of made-up cards ==="\n'
    'PROMPT_FIELDS = ("card_id", "text", "low")\n'
    "\n"
    "\n"
    "class Card(NamedTuple):\n"
    "    card_id: str\n"
    "    text: str\n"
    "    low: object\n"
    "\n"
    "    def as_prompt(self):\n"
    "        return {name: getattr(self, name) for name in PROMPT_FIELDS}\n"
    "\n"
    "\n"
    "class Loaded(NamedTuple):\n"
    "    cards: tuple\n"
    "\n"
    "\n"
    "def load_cards(cards_csv, sources_csv=None, left_out_csv=None):\n"
    "    with open(cards_csv, encoding='utf-8-sig', newline='') as handle:\n"
    "        rows = list(csv.DictReader(handle))\n"
    "    return Loaded(tuple(Card(row['card_id'], row['text'], float(row['low']) if row['low'] else None) for row in rows))\n"
    "\n"
    "\n"
    "def render_block(cards, heading=BLOCK_HEADING):\n"
    "    lines = [heading, *(json.dumps({name: card.get(name) for name in PROMPT_FIELDS}, ensure_ascii=False) for card in cards)]\n"
    "    return '\\n'.join([*lines, BLOCK_END])\n"
)

CARD_LINE = '{"card_id": "mc1", "text": "a made-up cooler takes at most the duty of its row", "low": 41.0}'

TREE = {
    "sketch2sim/optim/agents/handbook.py": HANDBOOK,
    "sketch2sim/optim/agents/handbook_cards.csv": (
        "card_id,text,low,source,locator\nmc1,a made-up cooler takes at most the duty of its row,41,Made-Up Book Of Units,made-up shelf\n"
    ),
    "sketch2sim/made_up_prompts.py": 'TEXT = """\nGive each duty in kW, never more than 41 kW at a cooler.\n"""\n',
    "tests/made_up_fixture.txt": "the made-up product leaves at 77 kg/h\n",
    "docs/optimization/sprint/made_up_plan.md": "cooler.Duty.SetValue(41, 'kW')\n",
}

PROMPT = "\n".join([
    "Give each duty in kW, never more than 41 kW at a cooler.",
    "the made-up product leaves at 77 kg/h",
    "=== made-up cards ===",
    CARD_LINE,
    "=== end of made-up cards ===",
    "source: Made-Up Handbook Of Duties, table 7; the made-up duty of 1234 kW",
    "see Made-Up Book Of Units for more",
])

CALLS = {
    "call_id": "c1", "agent": "A3", "try": 1, "outcome": "llm_error", "validation_errors": ["the made-up service said 77"],
    "error_cause": {"class": "ConnectError", "text": "made-up refusal at port 41"},
}


def _builder(prompt: str, answer: str = "{}") -> str:
    return json.dumps(helpers.harness_record("builder", "b1", prompt, answer))


RUN_FILES = {
    "agents/llm_calls.jsonl": json.dumps(CALLS) + "\n",
    "agents/handbook_vectors.json": json.dumps({"model": "made-up-embedding-41"}),
    "agents/builder_b1.json": _builder(PROMPT),
    "fork/outputs/build.py": "cooler.Duty.SetValue(41, 'kW')\n",
    "prompt_audit.txt": "made-up audit of an older build\nhits: 9\nresult: HITS, listed above\n",
}

COMPARED = "the run's prompt_audit.txt beside this build's audit, heading by heading: "


def _git(repo: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", "-C", str(repo), "-c", "user.name=made-up", "-c", "user.email=made-up@example.invalid", *args],
        capture_output=True, text=True, check=True,
    )
    return done.stdout.strip()


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _setup(tmp_path: Path, *, tree: dict[str, str] | None = None, files: dict[str, str | None] | None = None,
           kind: str = "development") -> dict[str, Path | str]:
    repo = tmp_path / "repo"
    for rel, text in {**TREE, **(tree or {})}.items():
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
    _git(repo, "init", "-q")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "made-up tree")
    commit = _git(repo, "rev-parse", "HEAD")
    case = tmp_path / "case"
    case.mkdir()
    source = case / "source.json"
    source.write_text(json.dumps({"values": [
        {"id": "z9", "class": "comparison only", "value": 41, "unit": "kW"},
        {"id": "z8", "class": "comparison only", "value": 77, "unit": "kW", "provenance": "Made-Up Handbook Of Duties, table 7"},
        {"id": "z7", "class": "comparison only", "value": 1234, "unit": "kW"},
        {"id": "s5", "class": "specification", "value": 1234, "unit": "kW"},
    ]}), encoding="utf-8")
    answers = case / "answers.json"
    answers.write_text(json.dumps({"answers": []}), encoding="utf-8")
    run = tmp_path / "run"
    run.mkdir()
    (run / "run_case_command.json").write_text(json.dumps({"commit": commit, "kind": kind, "inputs": {
        "answers": {"path": str(answers), "sha256": _sha(answers)},
        "source sheet": {"path": str(source), "sha256": _sha(source)},
    }}), encoding="utf-8")
    for rel, text in {**RUN_FILES, **(files or {})}.items():
        if text is not None:
            path = run / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
    return {"repo": repo, "commit": commit, "source": source, "answers": answers, "run": run, "out": tmp_path / "out" / "aid.txt"}


def _hashes(folder: Path) -> dict[str, str]:
    return {path.relative_to(folder).as_posix(): _sha(path) for path in sorted(folder.rglob("*")) if path.is_file()}


def _run(setup: dict, *extra: str) -> int:
    return aid.main([str(setup["run"]), str(setup["out"]), "--repo", str(setup["repo"]), *extra])


def _out(setup: dict) -> list[str]:
    return setup["out"].read_text(encoding="utf-8").splitlines()


def _table(lines: list[str]) -> list[str]:
    return sorted(line for line in lines if line.startswith("  ") and line.count(" | ") == 3)


def _listed(lines: list[str]) -> list[list[str]]:
    found, inside = [], False
    for line in lines:
        if line.startswith("the distinct contexts "):
            inside = True
        elif inside and line.startswith("  "):
            found.append(line[2:].split(" | "))
        else:
            inside = False
    return found


def _classes(lines: list[str], piece: str, exact: bool = False) -> list[str]:
    return sorted(fields[4] for fields in _listed(lines) if (fields[5] == piece if exact else piece in fields[5]))


def test_the_aid_lists_each_counted_match_by_digits_place_and_class_and_writes_nothing_into_the_run_folder(tmp_path):
    setup = _setup(tmp_path)
    before = _hashes(setup["run"])
    assert _run(setup) == 0
    assert _hashes(setup["run"]) == before
    lines = _out(setup)
    assert _table(lines) == sorted([
        "  2 | prompt | fixed text | 1",
        "  2 | prompt | to read | 2",
        "  2 | card block | a card block | 1",
        "  2 | apart | to read | 1",
        "  2 | cause | an error's cause | 1",
        "  2 | vector | a record that is no prompt | 1",
        "  a text | prompt | to read | 2",
    ])
    assert any(line.startswith("check, by place, the matches listed against this build's hit lines") and ": equal (" in line for line in lines)
    assert "matches listed: 9 (" in "\n".join(lines)
    assert "  hits: 9" in lines and "  result: HITS, listed above" in lines


def test_the_contexts_mask_every_digit_and_never_show_a_listed_text_or_a_card(tmp_path):
    setup = _setup(tmp_path)
    assert _run(setup) == 0
    text = setup["out"].read_text(encoding="utf-8")
    body = text[text.index("table: digits"):]
    assert "41" not in body and "77" not in body and "1234" not in body
    assert "Made-Up Handbook Of Duties" not in text and "Made-Up Book Of Units" not in text
    assert "made-up cooler takes" not in text
    assert "the made-up product leaves at <<##>> kg/h" in body
    assert "see <<[a listed text]>> for more" in body
    assert "source: <<[a listed text]>>; the made-up duty of #### kW" in body
    assert "kg/h\\n=== made-up cards ===\\n[a card]\\n" in body
    assert "[a card]\\n=== end of made-up cards ===\\nsource: <<[a listed text]>>" in body
    assert _classes(text.splitlines(), "card mc1", exact=True) == ["a card block"]
    fixed = [line for line in body.splitlines() if "| fixed text |" in line and "<<" in line]
    assert len(fixed) == 1 and "never more than <<##>> kW at a cooler." in fixed[0]
    read = [line for line in body.splitlines() if "| to read |" in line and "cooler.Duty.SetValue(<<##>>, 'kW')" in line]
    assert len(read) == 1


def test_a_sheet_marked_match_is_not_listed(tmp_path):
    setup = _setup(tmp_path)
    assert _run(setup) == 0
    text = setup["out"].read_text(encoding="utf-8")
    assert "z7" not in text[text.index("table: digits"):]


def test_the_significant_digits_of_a_form(tmp_path):
    assert aid.significant_digits("0.0350") == "35"
    assert aid.significant_digits("1,200") == "12"
    assert aid.significant_digits("-3.25") == "325"
    assert aid.significant_digits("100") == "1"


def test_a_json_line_that_stands_only_in_a_json_file_and_inside_a_longer_line_of_a_py_file_is_to_read(tmp_path):
    setup = _setup(
        tmp_path,
        tree={
            "sketch2sim/made_up_values.json": '{\n  "value": 41,\n  "unit": "kW"\n}\n',
            "sketch2sim/made_up_rows.py": 'ROWS = [{"id": "made-up", "value": 41, "unit": "kW"}]\n',
        },
        files={"agents/builder_b1.json": _builder('the made-up answer of the builder:\n{\n  "value": 41,\n  "unit": "kW"\n}')},
    )
    assert _run(setup) == 0
    assert _classes(_out(setup), '"value": <<##>>,') == ["to read"]


def test_a_line_of_fewer_than_24_characters_that_equals_a_line_of_a_py_file_is_to_read(tmp_path):
    line = "the cooler takes 41 kW"
    assert len(line) < 24
    setup = _setup(tmp_path, tree={"sketch2sim/made_up_notes.py": f'NOTE = """\n{line}\n"""\n'}, files={"agents/builder_b1.json": _builder(line)})
    assert _run(setup) == 0
    assert _classes(_out(setup), "the cooler takes <<##>> kW") == ["to read"]


def test_a_match_in_the_drawing_readers_answer_is_never_fixed_text(tmp_path):
    line = "Give each duty in kW, never more than 41 kW at a cooler."
    reader = helpers.harness_record("reader", "r1", "list every value printed on the made-up drawing", line)
    setup = _setup(tmp_path, files={"agents/reader_r1.json": json.dumps(reader)})
    assert _run(setup) == 0
    rows = _listed(_out(setup))
    assert [fields[4] for fields in rows if fields[2] == "agents/reader_r1.json, answer"] == ["to read"]
    assert [fields[4] for fields in rows if fields[2] == "agents/builder_b1.json" and "never more than <<##>> kW" in fields[5]] == ["fixed text"]


def test_a_match_in_the_drawing_readers_problems_is_never_fixed_text(tmp_path):
    line = "Give each duty in kW, never more than 41 kW at a cooler."
    tries = [CALLS, {"call_id": "r1", "agent": "reader", "try": 1, "outcome": "rejected", "validation_errors": [line]}]
    setup = _setup(tmp_path, files={"agents/llm_calls.jsonl": "".join(json.dumps(row) + "\n" for row in tries)})
    assert _run(setup) == 0
    rows = _listed(_out(setup))
    assert [fields[4] for fields in rows if fields[2] == "agents/llm_calls.jsonl, the reader's problems"] == ["to read"]
    assert [fields[4] for fields in rows if fields[2] == "agents/builder_b1.json" and "never more than <<##>> kW" in fields[5]] == ["fixed text"]


def test_a_line_of_24_characters_or_more_inside_a_longer_line_of_a_py_file_and_whole_only_in_a_json_file_is_to_read(tmp_path):
    line = '"made_up_cooler_duty": 41,'
    assert len(line) >= 24
    answer = f'the made-up answer of the builder:\n{{\n  {line}\n  "unit": "kW"\n}}'
    setup = _setup(
        tmp_path / "piece",
        tree={
            "sketch2sim/made_up_duties.json": f'{{\n  {line}\n  "unit": "kW"\n}}\n',
            "sketch2sim/made_up_duties.py": f'DUTIES = {{{line} "unit": "kW"}}\n',
        },
        files={"agents/builder_b1.json": _builder(answer)},
    )
    assert _run(setup) == 0
    assert _classes(_out(setup), '"made_up_cooler_duty": <<##>>,') == ["to read"]
    whole = _setup(
        tmp_path / "whole",
        tree={"sketch2sim/made_up_duties.py": f'DUTIES = {{\n    {line}\n    "unit": "kW",\n}}\n'},
        files={"agents/builder_b1.json": _builder(answer)},
    )
    assert _run(whole) == 0
    assert _classes(_out(whole), '"made_up_cooler_duty": <<##>>,') == ["fixed text"]


def test_a_line_of_23_characters_is_to_read_and_one_of_24_is_fixed_text(tmp_path):
    short, least = "the cooler takes 41 kWh", "the cooler takes 41 kW/h"
    assert (len(short), len(least)) == (23, 24)
    setup = _setup(
        tmp_path,
        tree={"sketch2sim/made_up_notes.py": f'NOTE = """\n{short}\n  {least}  \n"""\n'},
        files={"agents/builder_b1.json": _builder(f"{short}\n\n\n\n{least}")},
    )
    assert _run(setup) == 0
    lines = _out(setup)
    assert _classes(lines, "takes <<##>> kWh") == ["to read"]
    assert _classes(lines, "takes <<##>> kW/h") == ["fixed text"]


def test_each_fixed_text_context_names_a_file_that_holds_its_line_and_the_distinct_files_are_listed(tmp_path):
    guide = "Each made-up cooler is sized for 41 kW or less, as a rule."
    setup = _setup(
        tmp_path,
        tree={"sketch2sim/made_up_guide.md": f"# Made-up guide\n\n    {guide}\n", "sketch2sim/made_up_more.txt": f"{guide}\n"},
        files={"agents/builder_b1.json": _builder(f"{PROMPT}\n{guide}")},
    )
    assert _run(setup) == 0
    lines = _out(setup)
    fixed = [(fields[5], fields[6]) for fields in _listed(lines) if fields[4] == "fixed text"]
    assert len(fixed) == 2
    assert [file for shown, file in fixed if "sized for <<##>> kW or less" in shown] == ["sketch2sim/made_up_guide.md"]
    assert [file for shown, file in fixed if "never more than <<##>> kW" in shown] == ["sketch2sim/made_up_prompts.py"]
    at = next(k for k, line in enumerate(lines) if line.startswith("the distinct files named for the fixed-text contexts above"))
    assert lines[at].endswith(": 2: file | contexts | matches")
    assert lines[at + 1:] == ["  sketch2sim/made_up_guide.md | 1 | 1", "  sketch2sim/made_up_prompts.py | 1 | 1"]


def test_no_file_but_those_under_sketch2sim_with_the_suffix_py_md_or_txt_is_searched_for_fixed_text(tmp_path):
    heater = "Each made-up heater is sized for 41 kW or less, as a rule."
    pump = "Each made-up pump is sized for 41 kW or less, as a rule."
    setup = _setup(
        tmp_path,
        tree={"tools/made_up_tool.py": f"{heater}\n", "sketch2sim/made_up_table.csv": f"{pump}\n"},
        files={"agents/builder_b1.json": _builder(f"{heater}\n\n\n\n{pump}")},
    )
    assert _run(setup) == 0
    lines = _out(setup)
    assert _classes(lines, "heater is sized for <<##>>") == ["to read"]
    assert _classes(lines, "pump is sized for <<##>>") == ["to read"]


def test_counts_only_prints_the_counts_and_no_line_id_part_name_context_or_path(tmp_path):
    setup = _setup(tmp_path)
    assert _run(setup) == 0
    full = _out(setup)
    assert _run(setup, "--counts-only") == 0
    counts = _out(setup)
    assert "the run's kind (run_case_command.json): development; the output: counts only" in counts
    assert _table(counts) == _table(full) and _table(counts)
    for start in ("by class: ", "by digits: ", "distinct contexts to read: "):
        assert [line for line in counts if line.startswith(start)] == [line for line in full if line.startswith(start)]
    at = counts.index("distinct contexts to read: 5")
    assert counts[at + 1:] == [f"{aid.HELD_TITLE}: 1: file | matches", "  sketch2sim/made_up_prompts.py | 1"]
    assert not [line for line in counts if line.startswith("run folder: ")]
    text = "\n".join(counts[:at + 1])
    for word in ("z9", "z8", "values[1]", "card_id mc1", "card mc1", "agents/", "fork/", "sketch2sim/made_up", "<<", "##"):
        assert word not in text, word


def test_the_counts_alone_give_the_matches_of_fixed_text_by_the_file_that_holds_their_line(tmp_path):
    cooler = "Each made-up cooler is sized for 41 kW or less, as a rule."
    heater = "Each made-up heater is sized for 41 kW or less, as a rule."
    setup = _setup(
        tmp_path,
        tree={"sketch2sim/made_up_guide.md": f"# Made-up guide\n\n    {cooler}\n{heater}\n"},
        files={"agents/builder_b1.json": _builder(f"{PROMPT}\n{cooler}\n\n\n\n{heater}")},
    )
    assert _run(setup) == 0
    full = _out(setup)
    assert _run(setup, "--counts-only") == 0
    counts = _out(setup)
    at = counts.index(f"{aid.HELD_TITLE}: 2: file | matches")
    assert counts[at + 1:] == ["  sketch2sim/made_up_guide.md | 2", "  sketch2sim/made_up_prompts.py | 1"]
    named = next(k for k, line in enumerate(full) if line.startswith("the distinct files named for the fixed-text contexts above"))
    assert [" | ".join(line.split(" | ")[0::2]) for line in full[named + 1:]] == counts[at + 1:]
    assert "sized for" not in "\n".join(counts)


def test_a_tests_run_prints_counts_only_and_full_is_refused(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.resolve()))
    setup = _setup(tmp_path / "test", kind="test")
    assert _run(setup) == 0
    counts = _out(setup)
    assert "the run's kind (run_case_command.json): test; the output: counts only" in counts
    assert not [line for line in counts if "<<" in line] and counts[-3].startswith("distinct contexts to read: ")
    assert counts[-2:] == [f"{aid.HELD_TITLE}: 1: file | matches", "  sketch2sim/made_up_prompts.py | 1"]
    assert capsys.readouterr().out.splitlines() == [f"written: OUT_FILE ({len(counts)} lines)"]
    before = setup["out"].read_bytes()
    assert _run(setup, "--full") == 2
    assert setup["out"].read_bytes() == before
    done = capsys.readouterr()
    assert not done.out and "the aid never writes the full output of such a run (177.1, item 5 (c))" in done.err
    development = _setup(tmp_path / "development")
    assert _run(development) == 0
    full = _out(development)
    assert "the run's kind (run_case_command.json): development; the output: full" in full
    assert [line for line in full if "<<" in line]
    assert capsys.readouterr().out.splitlines() == [f"written: {development['out']} ({len(full)} lines)"]


def test_full_for_a_tests_run_is_refused_wherever_the_output_lies(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.resolve()))
    setup = _setup(tmp_path, kind="test")
    real = subprocess.run

    def run(args, **kwargs):
        assert "--is-inside-work-tree" not in args
        return real(args, **kwargs)

    monkeypatch.setattr(aid.subprocess, "run", run)
    for out in (setup["out"], setup["repo"] / "made_up_outputs" / "aid.txt"):
        setup["out"] = out
        assert _run(setup, "--full") == 2
        assert not out.exists()
        assert "the aid never writes the full output of such a run (177.1, item 5 (c))" in capsys.readouterr().err
        assert _run(setup) == 0
        assert not [line for line in _out(setup) if "<<" in line]


def test_counts_only_and_full_together_are_refused_and_nothing_is_written(tmp_path, capsys):
    setup = _setup(tmp_path)
    with pytest.raises(SystemExit) as done:
        _run(setup, "--counts-only", "--full")
    assert done.value.code == 2
    assert "not allowed with argument" in capsys.readouterr().err
    assert not setup["out"].exists()


def test_a_record_with_no_kind_of_development_is_taken_as_a_tests_run(tmp_path, capsys):
    for kind in (None, "made-up"):
        setup = _setup(tmp_path / str(kind), kind=kind)
        assert _run(setup) == 0
        counts = _out(setup)
        assert "the run's kind (run_case_command.json): (none of development, test); the output: counts only" in counts
        assert not [line for line in counts if "<<" in line]
        for out in (setup["out"], setup["repo"] / "made_up_outputs" / "aid.txt"):
            setup["out"] = out
            before = out.read_bytes() if out.exists() else None
            assert _run(setup, "--full") == 2
            assert (out.read_bytes() if out.exists() else None) == before
            assert "the aid never writes the full output of such a run (177.1, item 5 (c))" in capsys.readouterr().err


def test_the_head_says_what_the_aid_prints(tmp_path):
    setup = _setup(tmp_path)
    assert _run(setup) == 0
    full = _out(setup)
    said = full[1]
    assert said.startswith("what it prints: the full output: ")
    for named, title in (
        ("the table by digits, place and class", "table: digits | place | class | matches"),
        ("the matches of three or more significant digits one by one", "the matches of three or more significant digits, one by one"),
        ("the distinct contexts to read", "the distinct contexts to read ("),
        ("the distinct contexts of the classes decided by code", "the distinct contexts of the classes decided by code ("),
        ("the distinct paths of those files", "the distinct files named for the fixed-text contexts above"),
    ):
        assert named in said and [line for line in full if line.startswith(title)], named
    after = [line for line in full[full.index("table: digits | place | class | matches"):] if line and not line.startswith("  ")]
    starts = (
        "table: digits | place | class | matches", "by class: ", "by digits: ", "distinct contexts to read: ",
        "the matches of three or more significant digits, one by one", "the distinct contexts to read (",
        "the distinct contexts of the classes decided by code (", "the distinct files named for the fixed-text contexts above",
    )
    assert len(after) == len(starts) and all(line.startswith(start) for line, start in zip(after, starts)), after
    assert _run(setup, "--counts-only") == 0
    counts = _out(setup)
    assert counts[1].startswith("what it prints: counts only (160.3, item 4 (b); 169.2, item 2): ")
    assert "the matches of fixed text by the file of the chain's tree that holds their line" in counts[1]
    assert counts[1].endswith("no line id, no part name, no context, and no path but those files'")
    assert counts[counts.index("table: digits | place | class | matches") - 1] == ""
    assert [line for line in counts[counts.index("table: digits | place | class | matches"):] if not line.startswith("  ")] == [
        "table: digits | place | class | matches",
        *(line for line in full if line.startswith(("by class: ", "by digits: ", "distinct contexts to read: "))),
        f"{aid.HELD_TITLE}: 1: file | matches",
    ]


def test_a_block_heading_quoted_in_an_answer_with_no_end_line_before_the_next_prompts_block(tmp_path):
    record = helpers.harness_record("builder", "b1", "the made-up first prompt", "\n".join([
        "as the made-up cards say:",
        "=== made-up cards ===",
        "the made-up cooler of the answer takes 41 kW",
    ]))
    record["transcript"]["tries"][0]["outcome"] = "rejected"
    record["transcript"]["tries"].append({
        "try": 2,
        "user_prompt": "\n".join(["the made-up second prompt", "=== made-up cards ===", CARD_LINE, "=== end of made-up cards ==="]),
        "answer_text": "{}",
        "outcome": "accepted",
        "problems": [],
    })
    setup = _setup(tmp_path, files={"agents/builder_b1.json": json.dumps(record)})
    assert _run(setup) == 0
    lines = _out(setup)
    assert "  2 | card block | to read | 1" in _table(lines) and "  2 | card block | a card block | 1" in _table(lines)
    assert _classes(lines, "the made-up cooler of the answer takes <<##>> kW") == ["to read"]
    assert _classes(lines, "card mc1", exact=True) == ["a card block"]
    assert "at most the duty of its row" not in "\n".join(lines)


def test_a_card_line_that_is_not_the_line_of_render_block_is_to_read_and_its_text_stays_hidden(tmp_path):
    changed = '{"card_id": "mc1", "text": "a made-up cooler takes 41 kW at most", "low": 41.0}'
    unknown = '{"card_id": "made-up-card", "text": "a made-up card of no file", "low": 41.0}'
    prompt = "\n".join(["=== made-up cards ===", changed, unknown, "=== end of made-up cards ==="])
    setup = _setup(tmp_path, files={"agents/builder_b1.json": _builder(prompt)})
    assert _run(setup) == 0
    lines = _out(setup)
    text = "\n".join(lines)
    assert "  2 | card block | to read | 3" in _table(lines)
    assert "| a card block |" not in text
    assert _classes(lines, "card mc1", exact=True) == ["to read"]
    assert _classes(lines, "card (no id of the card file)", exact=True) == ["to read"]
    for words in ("kW at most", "a made-up card of no file", "made-up-card"):
        assert words not in text, words


def test_a_match_reported_apart_inside_a_card_block_span_has_a_context_a_reader_can_read(tmp_path):
    answer = "\n".join(["=== made-up cards ===", "the made-up reader saw 41 kW at the cooler", "=== end of made-up cards ==="])
    reader = helpers.harness_record("reader", "r1", "list every value printed on the made-up drawing", answer)
    setup = _setup(tmp_path, files={"agents/reader_r1.json": json.dumps(reader)})
    assert _run(setup) == 0
    rows = [fields for fields in _listed(_out(setup)) if fields[2] == "agents/reader_r1.json, answer"]
    assert [(fields[4], fields[5]) for fields in rows] == [
        ("to read", "=== made-up cards ===\\nthe made-up reader saw <<##>> kW at the cooler\\n=== end of made-up cards ==="),
    ]


def test_one_line_compares_the_runs_prompt_audit_with_this_builds_heading_by_heading(tmp_path):
    setup = _setup(tmp_path)
    assert _run(setup) == 0
    lines = _out(setup)
    said = [line for line in lines if line.startswith(COMPARED)]
    assert len(said) == 1
    assert said[0].startswith(f"{COMPARED}hits: not equal (the run's 9, this build's 8); ")
    assert "; hits in a prompt: not equal (the run's absent, this build's 6); " in said[0]
    assert said[0].endswith("; result: equal")
    at = lines.index("this build's audit of the folder (prompt_audit of tools/sprint/run_case.py), its lines that count:")
    ours = []
    for line in lines[at + 1:]:
        if not line.startswith("  "):
            break
        ours.append(line[2:])
    (setup["run"] / "prompt_audit.txt").write_text("made-up audit of this build\n" + "\n".join(ours) + "\n", encoding="utf-8")
    assert _run(setup) == 0
    headings = ["result" if line.startswith("result: ") else line.rpartition(": ")[0] for line in ours]
    assert [line for line in _out(setup) if line.startswith(COMPARED)] == [COMPARED + "; ".join(f"{heading}: equal" for heading in headings)]


def test_the_counts_alone_show_an_audits_line_only_in_a_known_form_and_count_the_others(tmp_path):
    separator = " "
    audit = "\n".join([
        "made-up audit of an older build",
        "hits: 9",
        "hits in a prompt: 2",
        f"  made-up{separator}id of 0.0350 kW: agents/builder_b1.json: 1",
        f"  made-up{separator}hits: 4321{separator}id: agents/builder_b1.json: 1",
        "result: HITS, listed above",
    ]) + "\n"
    setup = _setup(tmp_path, files={"prompt_audit.txt": audit})
    assert _run(setup, "--counts-only") == 0
    counts = _out(setup)
    at = counts.index(f"the run's prompt_audit.txt: sha256 {_sha(setup['run'] / 'prompt_audit.txt')}; its lines that count:")
    assert counts[at + 1:at + 4] == ["  hits in a prompt: 2", "  result: HITS, listed above", "  lines of another form: 4"]
    said = [line for line in counts if line.startswith(COMPARED)]
    assert len(said) == 1 and counts[counts.index(said[0]) - 1] == "  lines of another form: 0"
    assert said[0].startswith(f"{COMPARED}hits: not equal (the run's absent, this build's 8); hits in a prompt: not equal (the run's 2, this build's 6); ")
    assert said[0].endswith("; result: equal; lines of another form: not equal (the run's 4, this build's 0)")
    text = "\n".join(counts)
    for words in ("0.0350", "id of", "hits: 4321", "agents/", "made-up"):
        assert words not in text, words
    assert _run(setup) == 0
    full = _out(setup)
    assert "  id of 0.0350 kW: agents/builder_b1.json: 1" in full and "  hits: 4321" in full


def test_a_match_in_an_errors_cause_is_of_that_class_whatever_its_line(tmp_path):
    cause = "made-up refusal of the service at port 41"
    calls = {"call_id": "c1", "agent": "A3", "try": 1, "outcome": "llm_error", "error_cause": {"class": "ConnectError", "text": cause}}
    setup = _setup(tmp_path, tree={"sketch2sim/made_up_errors.py": f'TEXT = """\n{cause}\n"""\n'}, files={"agents/llm_calls.jsonl": json.dumps(calls) + "\n"})
    assert _run(setup) == 0
    assert "  2 | cause | an error's cause | 1" in _table(_out(setup))


def test_a_match_in_the_vector_cache_is_a_record_that_is_no_prompt_whatever_its_line(tmp_path):
    model = "made-up embedding model of 41 dimensions"
    setup = _setup(tmp_path, tree={"sketch2sim/made_up_models.txt": f"{model}\n"}, files={"agents/handbook_vectors.json": json.dumps({"model": model})})
    assert _run(setup) == 0
    assert "  2 | vector | a record that is no prompt | 1" in _table(_out(setup))


def test_an_input_whose_sha256_differs_from_the_record_is_refused_and_nothing_is_written(tmp_path, capsys):
    setup = _setup(tmp_path)
    setup["source"].write_text(setup["source"].read_text(encoding="utf-8") + " ", encoding="utf-8")
    assert _run(setup) == 2
    assert not setup["out"].exists()
    assert "does not hold the SHA-256 of the run's record" in capsys.readouterr().err


def test_a_file_named_on_the_command_line_takes_the_place_of_the_recorded_path(tmp_path):
    setup = _setup(tmp_path)
    moved = tmp_path / "elsewhere" / "source.json"
    moved.parent.mkdir()
    setup["source"].rename(moved)
    assert _run(setup) == 2
    assert _run(setup, "--source-sheet", str(moved)) == 0


def test_an_output_file_inside_the_run_folder_is_refused(tmp_path):
    setup = _setup(tmp_path)
    setup["out"] = setup["run"] / "aid.txt"
    before = _hashes(setup["run"])
    assert _run(setup) == 2
    assert _hashes(setup["run"]) == before


def test_a_commit_that_the_repository_does_not_hold_is_refused(tmp_path):
    setup = _setup(tmp_path)
    record = json.loads((setup["run"] / "run_case_command.json").read_text(encoding="utf-8"))
    record["commit"] = "0" * 40
    (setup["run"] / "run_case_command.json").write_text(json.dumps(record), encoding="utf-8")
    assert _run(setup) == 2
    assert not setup["out"].exists()


def test_until_the_output_is_known_to_be_full_a_refusal_names_a_file_by_its_label_and_an_error_shows_its_class_alone(
    tmp_path, monkeypatch, capsys
):
    setup = _setup(tmp_path / "sheet")
    setup["source"].write_bytes(b"\xff made-up bytes of no JSON")
    record_path = setup["run"] / "run_case_command.json"
    record = json.loads(record_path.read_text(encoding="utf-8"))
    record["inputs"]["source sheet"]["sha256"] = _sha(setup["source"])
    record_path.write_text(json.dumps(record), encoding="utf-8")
    assert _run(setup, "--counts-only") == 2
    assert capsys.readouterr().err == "refused: the file 'source sheet' is not a readable JSON file (UnicodeDecodeError)\n"
    assert _run(setup) == 2
    assert str(setup["source"]) in capsys.readouterr().err
    assert not setup["out"].exists()

    setup = _setup(tmp_path / "answers")
    read_bytes = Path.read_bytes

    def unreadable_answers(path):
        if path.name == "answers.json":
            raise PermissionError(13, "Permission denied", str(path))
        return read_bytes(path)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "read_bytes", unreadable_answers)
        assert _run(setup, "--counts-only") == 2
    assert capsys.readouterr().err == "refused: the file 'answers' cannot be read (PermissionError)\n"
    assert not setup["out"].exists()

    setup = _setup(tmp_path / "run file")
    read_text = Path.read_text

    def unreadable_record(path, *args, **kwargs):
        if path.name == "builder_b1.json" and path.parent.name == "agents":
            raise PermissionError(13, "Permission denied", str(path))
        return read_text(path, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "read_text", unreadable_record)
        assert _run(setup, "--counts-only") == 1
        assert capsys.readouterr().err == "failed: PermissionError\n"
        with pytest.raises(PermissionError):
            _run(setup)
    assert not setup["out"].exists()
