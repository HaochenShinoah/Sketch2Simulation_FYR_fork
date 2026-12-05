"""Tests of tools/sprint/prompt_audit_aid.py, the aid of the reading of a chain run's prompt audit
(amendment 150, 150.3, items 1 and 2; 150.4, item 1 (c); amendment 151, 151.1), on a made-up run
folder and a made-up git repository: its classes by code, its masked contexts, its check against
the audit's own hit lines, its refusals, and that it writes nothing into the run folder. Every
number, text and file here is made up."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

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

TREE = {
    "sketch2sim/optim/agents/handbook.py": (
        'BLOCK_HEADING = "=== made-up cards ==="\n'
        'RELATED_HEADING = "=== made-up related cards ==="\n'
        'BLOCK_END = "=== end of made-up cards ==="\n'
    ),
    "sketch2sim/optim/agents/handbook_cards.csv": "card_id,source,locator\nmc1,Made-Up Book Of Units,made-up shelf\n",
    "sketch2sim/made_up_prompts.py": 'TEXT = """\nGive each duty in kW, never more than 41 kW at a cooler.\n"""\n',
    "tests/made_up_fixture.txt": "the made-up product leaves at 77 kg/h\n",
    "docs/optimization/sprint/made_up_plan.md": "cooler.Duty.SetValue(41, 'kW')\n",
}
"""The made-up chain's tree: the handbook tool's block lines and a card file, a prompt's fixed
line, and two lines that also stand in a run's prompt or script but lie where the aid never
looks for fixed text (tests/ and docs/optimization/sprint/)."""

PROMPT = "\n".join([
    "Give each duty in kW, never more than 41 kW at a cooler.",
    "the made-up product leaves at 77 kg/h",
    "=== made-up cards ===",
    "card: a made-up cooler takes 41 kW",
    "=== end of made-up cards ===",
    "source: Made-Up Handbook Of Duties, table 7; the made-up duty of 1234 kW",
    "see Made-Up Book Of Units for more",
])


def _git(repo: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", "-C", str(repo), "-c", "user.name=made-up", "-c", "user.email=made-up@example.invalid", *args],
        capture_output=True, text=True, check=True,
    )
    return done.stdout.strip()


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _setup(tmp_path: Path) -> dict[str, Path | str]:
    """The made-up repository with its one commit, the case's sheets and the run folder."""
    repo = tmp_path / "repo"
    for rel, text in TREE.items():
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
    (run / "agents").mkdir(parents=True)
    (run / "fork" / "outputs").mkdir(parents=True)
    (run / "run_case_command.json").write_text(json.dumps({"commit": commit, "inputs": {
        "answers": {"path": str(answers), "sha256": _sha(answers)},
        "source sheet": {"path": str(source), "sha256": _sha(source)},
    }}), encoding="utf-8")
    calls = {"call_id": "c1", "agent": "A3", "try": 1, "outcome": "llm_error", "validation_errors": ["the made-up service said 77"],
             "error_cause": {"class": "ConnectError", "text": "made-up refusal at port 41"}}
    (run / "agents" / "llm_calls.jsonl").write_text(json.dumps(calls) + "\n", encoding="utf-8")
    (run / "agents" / "handbook_vectors.json").write_text(json.dumps({"model": "made-up-embedding-41"}), encoding="utf-8")
    (run / "agents" / "builder_b1.json").write_text(json.dumps(helpers.harness_record("builder", "b1", PROMPT, "{}")), encoding="utf-8")
    (run / "fork" / "outputs" / "build.py").write_text("cooler.Duty.SetValue(41, 'kW')\n", encoding="utf-8")
    (run / "prompt_audit.txt").write_text("made-up audit of an older build\nhits: 9\nresult: HITS, listed above\n", encoding="utf-8")
    return {"repo": repo, "commit": commit, "source": source, "answers": answers, "run": run, "out": tmp_path / "out" / "aid.txt"}


def _hashes(folder: Path) -> dict[str, str]:
    return {path.relative_to(folder).as_posix(): _sha(path) for path in sorted(folder.rglob("*")) if path.is_file()}


def _run(setup: dict, *extra: str) -> int:
    return aid.main([str(setup["run"]), str(setup["out"]), "--repo", str(setup["repo"]), *extra])


def test_the_aid_lists_each_counted_match_by_digits_place_and_class_and_writes_nothing_into_the_run_folder(tmp_path):
    setup = _setup(tmp_path)
    before = _hashes(setup["run"])
    assert _run(setup) == 0
    assert _hashes(setup["run"]) == before
    lines = setup["out"].read_text(encoding="utf-8").splitlines()
    table = [line for line in lines if line.startswith("  ") and line.count(" | ") == 3]
    assert sorted(table) == sorted([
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
    # the run's own audit stands beside this build's, by its lines that count
    assert "  hits: 9" in lines and "  result: HITS, listed above" in lines


def test_the_contexts_mask_every_digit_and_never_show_a_listed_text_or_a_card(tmp_path):
    setup = _setup(tmp_path)
    assert _run(setup) == 0
    text = setup["out"].read_text(encoding="utf-8")
    body = text[text.index("table: digits"):]
    assert "41" not in body and "77" not in body and "1234" not in body
    assert "Made-Up Handbook Of Duties" not in text and "Made-Up Book Of Units" not in text
    assert "made-up cooler takes" not in text  # the card block's text
    assert "the made-up product leaves at <<##>> kg/h" in body  # a line of tests/ is no fixed text: read
    assert "see <<[a listed text]>> for more" in body
    assert "source: <<[a listed text]>>; the made-up duty of #### kW" in body
    assert "[card block]" in body
    fixed = [line for line in body.splitlines() if "| fixed text |" in line and "<<" in line]
    assert len(fixed) == 1 and "never more than <<##>> kW at a cooler." in fixed[0]
    read = [line for line in body.splitlines() if "| to read |" in line and "cooler.Duty.SetValue(<<##>>, 'kW')" in line]
    assert len(read) == 1  # the fork's line stands only in a file of docs/optimization/sprint/, which is never searched


def test_a_sheet_marked_match_is_not_listed(tmp_path):
    setup = _setup(tmp_path)
    assert _run(setup) == 0
    text = setup["out"].read_text(encoding="utf-8")
    assert "z7" not in text[text.index("table: digits"):]


def test_the_significant_digits_of_a_form_and_the_standing_of_a_line(tmp_path):
    assert aid.significant_digits("0.0350") == "35"
    assert aid.significant_digits("1,200") == "12"
    assert aid.significant_digits("-3.25") == "325"
    assert aid.significant_digits("100") == "1"
    assert aid.standing_pattern("x = 12").search("max = 120") is None
    assert aid.standing_pattern("x = 12").search("max = 12") is None
    assert aid.standing_pattern("x = 12").search("y\nx = 12\n") is not None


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
