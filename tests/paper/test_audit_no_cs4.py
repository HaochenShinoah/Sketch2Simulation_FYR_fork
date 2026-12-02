"""Stand-in tests of the no-cs4 audit (tools/paper/audit_no_cs4.py).

A made-up tree and a made-up token list in a temporary folder; every name and number below
is invented for the test. No HYSYS, no model call.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

from tools.paper import audit_no_cs4 as ac

SCRIPT = Path(ac.__file__)

TOKENS = """\
# made-up token list
[class: names]
name zork7
name QX-901
hash-only oracle_zork.hsc
path runs/zork_bench/
path sketch2sim/optim/zork_bench_mod.py
path docs/zork_folder/ except docs/zork_folder/crop_zork.png
[class: values and species]
species Unobtainium
number 12.34567
"""
# line numbers of the tokens above: 3 zork7, 4 QX-901, 5 oracle_zork.hsc, 6 runs/zork_bench/,
# 7 zork_bench_mod.py, 8 docs/zork_folder/, 10 Unobtainium, 11 12.34567
LINE = {"zork7": 3, "QX-901": 4, "hash": 5, "bench_runs": 6, "bench_mod": 7, "folder": 8, "species": 10, "number": 11}
TEXTS = ("zork7", "QX-901", "Unobtainium", "12.34567", "zork_bench", "oracle_zork")


def _write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def make_tree(root: Path) -> None:
    for pkg in ("sketch2sim", "sketch2sim/optim", "sketch2sim/optim/agents", "sketch2sim/optim/spec_loop"):
        _write(root, f"{pkg}/__init__.py", "")
    _write(root, "sketch2sim/optim/zork_bench_mod.py", "VALUE = 1\n")
    _write(root, "sketch2sim/optim/design_basis.py", "class Reaction:\n    pass\n")
    _write(root, "sketch2sim/optim/helper.py", "X = 1\n")
    _write(
        root,
        "sketch2sim/optim/run_search.py",
        "from sketch2sim.optim import zork_bench_mod  # a bench import at the top\n"
        "from sketch2sim.optim import helper\n"
        'PROTECTED = ("oracle_zork.hsc",)\n'
        "SCALE = 12.346\n",
    )
    _write(
        root,
        "sketch2sim/optim/plain_base.py",
        "from . import design_basis\n"
        "def export():\n"
        "    import sketch2sim.optim.zork_bench_mod  # inside a function\n"
        "    return 1\n"
        "# an old module's comment that names zork7\n",
    )
    _write(
        root,
        "sketch2sim/optim/record_check.py",
        "import importlib\n"
        "def load(name):\n"
        '    importlib.import_module("sketch2sim.optim.helper")\n'
        "    return importlib.import_module(name)\n",
    )
    _write(root, "sketch2sim/optim/acceptance.py", '"""A new file whose docstring names QX-901."""\nOK = True\n')
    _write(root, "sketch2sim/optim/spec_loop/__main__.py", "from sketch2sim.optim.spec_loop import templates\n")
    _write(root, "sketch2sim/optim/spec_loop/templates.py", 'PROMPT = "fill the slots"\n')
    _write(root, "sketch2sim/optim/spec_loop/defaults.csv", "id,value\nROW-1,QX-901 start\n")
    _write(root, "sketch2sim/optim/agents/instructions/basis.md", "# Basis\nPick Unobtainium.\n")
    _write(root, "sketch2sim/optim/agents/handbook_heuristics.csv", "row,text\n1,general\n")
    _write(root, "sketch2sim/pipeline.py", "import sketch2sim\n")
    _write(root, "tools/sprint/run_case.py", 'CHILD = ["-m", "sketch2sim.optim.spec_loop"]\n')


@pytest.fixture
def tree(tmp_path):
    root = tmp_path / "tree"
    make_tree(root)
    tokens = tmp_path / "tokens.txt"
    tokens.write_text(TOKENS, encoding="utf-8")
    return root, tokens


def _run(capsys, *argv: str) -> tuple[int, str, str]:
    code = ac.main(list(argv))
    out, err = capsys.readouterr()
    for text in TEXTS:  # what is printed names a token by its line, never by its text
        assert text.lower() not in (out + err).lower(), text
    return code, out, err


def test_planted_import_and_string_hits_are_found(tree, tmp_path, capsys):
    root, tokens = tree
    out_file = tmp_path / "result.json"
    code, printed, _ = _run(capsys, "--root", str(root), "--tokens", str(tokens), "--out", str(out_file))
    assert code == ac.EXIT_HITS
    result = json.loads(out_file.read_text(encoding="utf-8"))
    assert set(result) == {
        "format", "code_commit", "method", "modules", "import_hits", "string_hits",
        "comment_mentions", "listed", "allowed", "hits", "token_list_sha256",
    }
    assert result["format"] == "s2s-no-cs4-audit-1"
    import hashlib

    assert result["token_list_sha256"] == hashlib.sha256(tokens.read_bytes()).hexdigest()
    imports = {(h["file"], h["line"], h["place"]) for h in result["import_hits"]}
    assert ("sketch2sim/optim/run_search.py", 1, "import at top") in imports
    assert ("sketch2sim/optim/plain_base.py", 3, "import inside a function") in imports
    strings = {(h["file"], h["line"], h["token"], h["place"]) for h in result["string_hits"]}
    assert ("sketch2sim/optim/run_search.py", 4, LINE["number"], "code") in strings  # 12.346
    assert ("sketch2sim/optim/acceptance.py", 1, LINE["QX-901"], "docstring") in strings  # a new file
    assert ("sketch2sim/optim/agents/instructions/basis.md", 2, LINE["species"], "agent text") in strings
    assert ("sketch2sim/optim/spec_loop/defaults.csv", 2, LINE["QX-901"], "agent text") in strings
    assert all(h["class"] in ac.CLASSES for h in result["string_hits"])
    mentions = {(h["file"], h["line"], h["token"]) for h in result["comment_mentions"]}
    assert ("sketch2sim/optim/plain_base.py", 5, LINE["zork7"]) in mentions  # an old module's comment
    allowed = [(h["file"], h["line"], h["token"]) for h in result["allowed"]]
    assert allowed == [("sketch2sim/optim/run_search.py", 3, LINE["hash"])]  # the name inside counts once
    assert not any(h["line"] == 3 and h["file"].endswith("run_search.py") for h in result["string_hits"])
    assert result["hits"] == len(result["import_hits"]) + len(result["string_hits"])
    assert f"token line {LINE['number']}" in printed
    assert "<token" in printed  # the bench module's path is masked in what is printed


def test_dynamic_imports_parsers_child_commands_and_missing_entries_are_listed(tree, tmp_path, capsys):
    root, tokens = tree
    out_file = tmp_path / "result.json"
    _run(capsys, "--root", str(root), "--tokens", str(tokens), "--out", str(out_file))
    result = json.loads(out_file.read_text(encoding="utf-8"))
    kinds = {(x["kind"], x.get("file"), x.get("line")) for x in result["listed"]}
    assert ("dynamic import", "sketch2sim/optim/record_check.py", 3) in kinds
    assert ("dynamic import, module not written out", "sketch2sim/optim/record_check.py", 4) in kinds
    assert ("parser module", "sketch2sim/optim/plain_base.py", 1) in kinds
    assert ("named in a string", "tools/sprint/run_case.py", 1) in kinds
    missing = {x["module"] for x in result["listed"] if x["kind"] == "missing entry point"}
    assert {"sketch2sim.optim.agents.basis_agent", "sketch2sim.optim.agents.reviewer"} <= missing
    assert "tools/paper/audit_open_book.py" in missing
    # the child command's package brings its __main__, and that its import
    assert "sketch2sim/optim/spec_loop/__main__.py" in result["modules"]
    assert "sketch2sim/optim/spec_loop/templates.py" in result["modules"]
    assert not any(h["module"] == "sketch2sim/optim/design_basis.py" for h in result["import_hits"])


def test_input_paths_of_the_run_folder_are_checked(tree, tmp_path, capsys):
    root, tokens = tree
    run = tmp_path / "runs_area" / "c_case_1"
    run.mkdir(parents=True)
    (run / "run_case_command.json").write_text(
        json.dumps(
            {
                "argv": [
                    "--image", "docs/zork_folder/crop_zork.png",
                    "--answers=runs/zork_bench/answers.json",
                    "--workbook", "dev/setting.xlsx",
                    "--fork-from", "C:\\work\\x\\docs\\zork_folder\\fork",
                ]
            }
        ),
        encoding="utf-8",
    )
    code, printed, _ = _run(capsys, "--root", str(root), "--tokens", str(tokens), "--run-folder", str(run))
    assert code == ac.EXIT_HITS
    result = json.loads((run / "audit" / "no_cs4_audit.json").read_text(encoding="utf-8"))
    places = {h["place"]: h["module"] for h in result["import_hits"] if h["file"] == "run_case_command.json"}
    assert places == {
        "input path --answers": "runs/zork_bench/answers.json",
        "input path --fork-from": "C:\\work\\x\\docs\\zork_folder\\fork",
    }  # the crop image is the folder token's own exception; the workbook is no bench path
    flags = sorted(x["flag"] for x in result["listed"] if x["kind"] == "input path")
    assert flags == ["--answers", "--fork-from", "--image", "--workbook"]


def test_a_clean_tree_exits_0_and_the_script_runs_by_its_path(tmp_path):
    root = tmp_path / "clean"
    for pkg in ("sketch2sim", "sketch2sim/optim"):
        _write(root, f"{pkg}/__init__.py", "")
    _write(root, "sketch2sim/optim/run_search.py", "X = 1\n")
    tokens = tmp_path / "tokens.txt"
    tokens.write_text(TOKENS, encoding="utf-8")
    done = subprocess.run(
        [sys.executable, str(SCRIPT), "--root", str(root), "--tokens", str(tokens), "--out", str(tmp_path / "r.json")],
        capture_output=True,
        text=True,
        check=False,
    )
    assert done.returncode == ac.EXIT_CLEAN, done.stderr
    result = json.loads((tmp_path / "r.json").read_text(encoding="utf-8"))
    assert result["hits"] == 0 and result["modules"] == [
        "sketch2sim/__init__.py",
        "sketch2sim/optim/__init__.py",
        "sketch2sim/optim/run_search.py",
    ]


def test_refusals_exit_2(tree, tmp_path, capsys):
    root, tokens = tree
    code, _, err = _run(capsys, "--root", str(root), "--tokens", str(tmp_path / "absent.txt"))
    assert code == ac.EXIT_REFUSED and "does not exist" in err
    three = tmp_path / "three.txt"
    three.write_text("[class: names]\nhash-only a.hsc\nhash-only b.hsc\nhash-only c.hsc\n", encoding="utf-8")
    code, _, err = _run(capsys, "--root", str(root), "--tokens", str(three))
    assert code == ac.EXIT_REFUSED and "hash-only" in err
    code, _, err = _run(capsys, "--root", str(root), "--tokens", str(tokens), "--out", str(root / "sketch2sim" / "r.json"))
    assert code == ac.EXIT_REFUSED and "audited tree" in err
    _write(root, "sketch2sim/optim/helper.py", "def broken(:\n")
    code, _, err = _run(capsys, "--root", str(root), "--tokens", str(tokens))
    assert code == ac.EXIT_REFUSED and "cannot be parsed" in err


def test_the_number_rule():
    assert ac.numbers_equal("31.03807", "31.04")  # four significant digits agree
    assert ac.numbers_equal("31.03807", "31.0381")
    assert not ac.numbers_equal("31.03807", "31.0")  # three digits are not enough
    assert not ac.numbers_equal("31.03807", "31.05")
    assert ac.numbers_equal("28330000.0", "2.833e7")
    assert not ac.numbers_equal("600.0", "600")  # one significant digit: never a token match
    assert ac.numbers_equal("0.9692", "-0.96920")


def test_word_boundaries():
    tokens, _ = ac.read_tokens(_tokens_file(TOKENS))
    m = ac.Matcher(tokens)
    found = lambda line: sorted({t.line for t, _, _ in m.find(line)})  # noqa: E731
    assert found("unit QX-901A and qx-901") == [LINE["QX-901"]]  # a suffix letter, any case
    assert found("QX-9012 is another") == []
    assert found("zork7_name zork7.x") == [LINE["zork7"]]
    assert found("xzork7 zork77") == []
    assert found("C:\\data\\runs\\zork_bench\\a.json") == [LINE["bench_runs"]]


def _tokens_file(text: str) -> Path:
    import tempfile

    handle = tempfile.NamedTemporaryFile("w", suffix=".txt", delete=False, encoding="utf-8")
    handle.write(text)
    handle.close()
    return Path(handle.name)


def test_the_walk_stops_at_a_bench_module(tree, tmp_path, capsys):
    root, tokens = tree
    # the bench module imports a second module and names tokens: neither counts again
    _write(root, "sketch2sim/optim/zork_bench_mod.py", "from sketch2sim.optim import deeper\nNAME = 'zork7 Unobtainium'\n")
    _write(root, "sketch2sim/optim/deeper.py", "X = 'QX-901'\n")
    out_file = tmp_path / "result.json"
    _run(capsys, "--root", str(root), "--tokens", str(tokens), "--out", str(out_file))
    result = json.loads(out_file.read_text(encoding="utf-8"))
    assert "sketch2sim/optim/zork_bench_mod.py" in result["modules"]  # reached: an import hit
    assert "sketch2sim/optim/deeper.py" not in result["modules"]  # not walked through
    assert not any(h["file"] == "sketch2sim/optim/zork_bench_mod.py" for h in result["string_hits"])
