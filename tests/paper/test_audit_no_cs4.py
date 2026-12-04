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
[class: names]
name gate_mod.gate_fn
path tools/zork_probes/
"""
# line numbers of the tokens above: 3 zork7, 4 QX-901, 5 oracle_zork.hsc, 6 runs/zork_bench/,
# 7 zork_bench_mod.py, 8 docs/zork_folder/, 10 Unobtainium, 11 12.34567, 13 gate_mod.gate_fn,
# 14 tools/zork_probes/
LINE = {
    "zork7": 3, "QX-901": 4, "hash": 5, "bench_runs": 6, "bench_mod": 7, "folder": 8, "species": 10, "number": 11,
    "function": 13, "probes": 14,
}
TEXTS = ("zork7", "QX-901", "Unobtainium", "12.34567", "zork_bench", "oracle_zork", "gate_fn", "zork_probes")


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
        "format", "code_commit", "untracked_code_files", "method", "modules", "import_hits", "string_hits",
        "comment_mentions", "listed", "allowed", "hits", "token_list_sha256",
        "registry_mentions", "fork_text_mentions",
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
    (run / "base").mkdir(parents=True)
    (run / "run_case_command.json").write_text(
        json.dumps(
            {
                "argv": [
                    "--image", "docs/zork_folder/crop_zork.png",
                    "--answers=runs/zork_bench/answers.json",
                    "--workbook", "dev/setting.xlsx",
                    "--fork-from", "C:\\work\\x\\docs\\zork_folder\\fork",
                    "--reac", "runs/zork_bench/r.json",  # an abbreviated flag
                    "--some-new-flag=runs/zork_bench/n.json",  # a flag the audit does not know
                ],
                "inputs": {"answers": {"path": "runs/zork_bench/i.json"}},
                "git_status": " M runs/zork_bench/x.json",  # the tree's own state, not an input
                "python": "python.exe",
            }
        ),
        encoding="utf-8",
    )
    (run / "base" / "handover.json").write_text(
        json.dumps({"chain": {"fork_source_folder": "runs/zork_bench/fork"}, "values": [{"ref": "runs/zork_bench/v"}]}),
        encoding="utf-8",
    )
    code, printed, _ = _run(capsys, "--root", str(root), "--tokens", str(tokens), "--run-folder", str(run))
    assert code == ac.EXIT_HITS
    result = json.loads((run / "audit" / "no_cs4_audit.json").read_text(encoding="utf-8"))
    places = {h["place"]: h["module"] for h in result["import_hits"] if h["what"] == "input path"}
    assert places == {
        "input path argv[2]": "runs/zork_bench/answers.json",
        "input path argv[6]": "C:\\work\\x\\docs\\zork_folder\\fork",
        "input path argv[8]": "runs/zork_bench/r.json",
        "input path argv[9]": "runs/zork_bench/n.json",
        "input path inputs.answers.path": "runs/zork_bench/i.json",
        "input path chain.fork_source_folder": "runs/zork_bench/fork",
    }  # the crop image is the folder token's own exception; the workbook is no bench path;
    # git_status is skipped, and of the handover only the chain block is read
    assert all(h["token"] in (LINE["bench_runs"], LINE["folder"]) for h in result["import_hits"] if h["what"] == "input path")
    keys = {x["key"] for x in result["listed"] if x["kind"] == "input path"}
    assert {"argv[1]", "argv[4]", "python"} <= keys and "git_status" not in keys
    # a search run: the launcher's manifest is read the same way
    search = tmp_path / "runs_area" / "s_case_1"
    search.mkdir()
    (search / "run_manifest.json").write_text(
        json.dumps({"invocations": [{"launcher": {"args": ["--spec", "runs/zork_bench/spec.json"]}}]}), encoding="utf-8"
    )
    _run(capsys, "--root", str(root), "--tokens", str(tokens), "--run-folder", str(search))
    result = json.loads((search / "audit" / "no_cs4_audit.json").read_text(encoding="utf-8"))
    assert [h["place"] for h in result["import_hits"] if h["what"] == "input path"] == [
        "input path invocations[0].launcher.args[1]"
    ]
    empty = tmp_path / "runs_area" / "nothing"
    empty.mkdir()
    _run(capsys, "--root", str(root), "--tokens", str(tokens), "--run-folder", str(empty))
    result = json.loads((empty / "audit" / "no_cs4_audit.json").read_text(encoding="utf-8"))
    assert any(x["kind"].startswith("no run record") for x in result["listed"])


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
    code, _, err = _run(capsys, "--root", str(root), "--tokens", str(tokens), "--out", str(root / "r.json"))
    assert code == ac.EXIT_REFUSED and "outside runs/" in err and not (root / "r.json").exists()
    code, _, _ = _run(capsys, "--root", str(root), "--tokens", str(tokens), "--out", str(root / "logs" / "r.json"))
    assert code == ac.EXIT_HITS and (root / "logs" / "r.json").is_file()
    _write(root, "sketch2sim/optim/helper.py", "def broken(:\n")
    code, _, err = _run(capsys, "--root", str(root), "--tokens", str(tokens))
    assert code == ac.EXIT_REFUSED and "cannot be parsed" in err


def test_the_number_rule():
    assert ac.numbers_equal("42.71853", "42.72")  # four significant digits agree
    assert ac.numbers_equal("42.71853", "42.7185")
    assert not ac.numbers_equal("42.71853", "42.7")  # three digits are not enough
    assert not ac.numbers_equal("42.71853", "42.73")
    assert ac.numbers_equal("57310000.0", "5.731e7")
    assert not ac.numbers_equal("600.0", "600")  # one significant digit: never a token match
    assert ac.numbers_equal("0.8137", "-0.81370")


def test_word_boundaries():
    tokens, _ = ac.read_tokens(_tokens_file(TOKENS))
    m = ac.Matcher(tokens)
    found = lambda line: sorted({t.line for t, _, _ in m.find(line)})  # noqa: E731
    assert found("unit QX-901A and qx-901") == [LINE["QX-901"]]  # a suffix letter, any case
    assert found("QX-9012 is another") == []
    assert found("zork7_name zork7.x") == [LINE["zork7"]]
    assert found("xzork7 zork77") == []
    assert found("C:\\data\\runs\\zork_bench\\a.json") == [LINE["bench_runs"]]
    assert found("runs/zork_bench and runs/zork_benchmark") == [LINE["bench_runs"]]  # a folder without its "/"
    assert found("runs/zork_benchmark") == []
    assert found("docs/zork_folder/crop_zork.png") == []  # the path that "except" takes out
    assert found("docs/zork_folder/crop_zork.png.txt docs/zork_folder/other.png") == [LINE["folder"]]
    assert found("x = 12_34567e-5") == [LINE["number"]]  # digit separators are read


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


def _result(capsys, root: Path, tokens: Path, tmp_path: Path) -> dict:
    out_file = tmp_path / "result.json"
    _run(capsys, "--root", str(root), "--tokens", str(tokens), "--out", str(out_file))
    return json.loads(out_file.read_text(encoding="utf-8"))


def test_a_bench_function_imported_by_name_is_an_import_hit(tree, tmp_path, capsys):
    root, tokens = tree
    _write(root, "sketch2sim/optim/spec_loop/gate_mod.py", "def gate_fn():\n    return 1\ndef general():\n    return 2\n")
    _write(
        root,
        "sketch2sim/optim/spec_loop/templates.py",
        'PROMPT = "fill the slots"\nfrom .gate_mod import (\n    general,\n    gate_fn,\n)\nX = gate_fn()\n',
    )
    result = _result(capsys, root, tokens, tmp_path)
    hits = [(h["file"], h["line"], h["what"], h["token"]) for h in result["import_hits"] if h["what"] == "bench function"]
    assert hits == [("sketch2sim/optim/spec_loop/templates.py", 2, "bench function", LINE["function"])]
    # the module itself is no bench path: importing its other function alone is no hit
    _write(root, "sketch2sim/optim/spec_loop/templates.py", "from .gate_mod import general\n")
    result = _result(capsys, root, tokens, tmp_path)
    assert not [h for h in result["import_hits"] if h["what"] == "bench function"]


def test_joined_paths_escaped_strings_and_child_commands_inside_longer_strings(tree, tmp_path, capsys):
    root, tokens = tree
    _write(
        root,
        "sketch2sim/optim/spec_loop/templates.py",
        "import os\n"
        "from pathlib import Path\n"
        "ROOT = Path(__file__).parent\n"
        'FACTS = ROOT / "tools" / "zork_probes" / "facts.md"\n'
        'OTHER = os.path.join("docs", "zork_folder", "notes.txt")\n'
        'ESCAPED = "tools\\\\zork_probes\\\\x.md"\n'
        'SPLIT = "zo" "rk7"\n'
        'GLUED = "QX-" + "901"\n'
        'CROP = Path("docs", "zork_folder", "crop_zork.png")\n',
    )
    _write(root, "sketch2sim/optim/child_mod.py", "Y = 'QX-901'\n")
    _write(root, "sketch2sim/optim/script_child.py", "Z = 1\n")
    _write(root, "tools/zork_probes/cited.py", "W = 1\n")
    _write(root, "tools/other/run_me.py", "V = 1\n")
    _write(
        root,
        "tools/sprint/run_case.py",
        'CHILD = ["-m", "sketch2sim.optim.spec_loop"]\n'
        'CMD = f"python -m sketch2sim.optim.child_mod --run {CHILD}"\n'
        'TABLE = """member | seen in tools/zork_probes/cited.py, line 3 | see sketch2sim.optim.script_child"""\n'
        'SCRIPT = "python.exe tools/other/run_me.py --fast"\n',
    )
    result = _result(capsys, root, tokens, tmp_path)
    # a module or script only cited in a longer text is not followed: no import hit there,
    # but the string audit reads the text (the bench folder's name is a string hit)
    assert "tools/zork_probes/cited.py" not in result["modules"]
    assert "sketch2sim/optim/script_child.py" not in result["modules"]
    assert not [h for h in result["import_hits"] if h["file"] == "tools/sprint/run_case.py"]
    assert any(h["file"] == "tools/sprint/run_case.py" and h["line"] == 3 and h["token"] == LINE["probes"] for h in result["string_hits"])
    assert "tools/other/run_me.py" in result["modules"]  # "python <script>" inside a command line
    assert ac.run_targets("-m sketch2sim.x.y") == (["sketch2sim.x.y"], [])
    assert ac.run_targets("py tools\\a\\b.py") == ([], ["tools\\a\\b.py"])
    assert ac.run_targets("see tools/a/b.py and sketch2sim.x") == ([], [])
    strings = {(h["line"], h["token"], h["place"]) for h in result["string_hits"] if h["file"].endswith("templates.py")}
    assert (4, LINE["probes"], "code (a joined path)") in strings
    assert (5, LINE["folder"], "code (a joined path)") in strings
    assert (6, LINE["probes"], "code") in strings  # the value of the string, not its escaped source
    assert (7, LINE["zork7"], "code") in strings  # two strings written side by side
    assert (8, LINE["QX-901"], "code (joined strings)") in strings
    assert not any(line == 9 for line, _, _ in strings)  # the folder token's own exception
    assert "sketch2sim/optim/child_mod.py" in result["modules"]  # named inside a longer f-string
    assert any(h["file"] == "sketch2sim/optim/child_mod.py" for h in result["string_hits"])


def test_the_hash_only_names_are_allowed_only_as_a_string_of_their_own(tree, tmp_path, capsys):
    root, _ = tree
    tokens = tmp_path / "tokens_inner.txt"  # one more token, found inside the protected name
    tokens.write_text(TOKENS + "[class: names]\nname zork\n", encoding="utf-8")
    inner = len(TOKENS.split("\n")) + 1
    assert TOKENS.split("\n")[-1] == "" and (TOKENS + "[class: names]\nname zork\n").split("\n")[inner - 1] == "name zork"
    _write(
        root,
        "sketch2sim/optim/helper.py",
        'NAME = "oracle_zork.hsc"\n'
        'PATH = "runs/other/oracle_zork.hsc"\n'
        "# the gate hashes oracle_zork.hsc\n",
    )
    _write(root, "sketch2sim/optim/agents/instructions/basis.md", "# Basis\nNever open oracle_zork.hsc.\n")
    result = _result(capsys, root, tokens, tmp_path)
    allowed = {(h["file"], h["line"]) for h in result["allowed"]}
    assert ("sketch2sim/optim/helper.py", 1) in allowed
    strings = {(h["file"], h["line"], h["token"]) for h in result["string_hits"]}
    assert ("sketch2sim/optim/helper.py", 2, LINE["hash"]) in strings  # inside a longer string
    assert ("sketch2sim/optim/agents/instructions/basis.md", 2, LINE["hash"]) in strings  # an agent's text
    mentions = {(h["file"], h["line"], h["token"]) for h in result["comment_mentions"]}
    assert ("sketch2sim/optim/helper.py", 3, LINE["hash"]) in mentions  # an older module's comment
    # the name counts once: a token inside it is not counted again
    inside = [h for h in result["string_hits"] + result["comment_mentions"] if h["token"] == inner]
    assert not any(h["file"] == "sketch2sim/optim/helper.py" for h in inside)
    assert not any(h["file"].endswith("basis.md") for h in inside)


def test_comments_and_bare_strings_old_and_new_files(tree, tmp_path, capsys):
    root, tokens = tree
    _write(root, "sketch2sim/optim/acceptance.py", "OK = True  # a new file's comment: zork7\n")
    _write(root, "sketch2sim/optim/helper.py", 'X = 1\n"""An attribute docstring that names QX-901."""\n')
    result = _result(capsys, root, tokens, tmp_path)
    strings = {(h["file"], h["line"], h["token"], h["place"]) for h in result["string_hits"]}
    assert ("sketch2sim/optim/acceptance.py", 1, LINE["zork7"], "comment") in strings
    mentions = {(h["file"], h["line"], h["token"], h["place"]) for h in result["comment_mentions"]}
    assert ("sketch2sim/optim/helper.py", 2, LINE["QX-901"], "docstring") in mentions
    assert not any(h["file"] == "sketch2sim/optim/helper.py" for h in result["string_hits"])


# -- amendment 13 (STRUCTURE.md section 10): the audit's own names; the two listed classes ------

OWN_TOKENS = TOKENS + "[class: names]\nname cs4\n"
OWN_LINE = len(TOKENS.split("\n")) + 1  # the line of "name cs4" in OWN_TOKENS


def _own_result(root: Path, tmp_path: Path) -> tuple[int, dict]:
    tokens = tmp_path / "tokens_own.txt"
    tokens.write_text(OWN_TOKENS, encoding="utf-8")
    assert OWN_TOKENS.split("\n")[OWN_LINE - 1] == "name cs4"
    out_file = tmp_path / "result_own.json"
    code = ac.main(["--root", str(root), "--tokens", str(tokens), "--out", str(out_file)])
    return code, json.loads(out_file.read_text(encoding="utf-8"))


def test_the_audits_own_names_are_allowed_in_modules_only(tree, tmp_path, capsys):
    root, _ = tree
    _write(
        root,
        "sketch2sim/optim/helper.py",
        "from pathlib import Path\n"
        'TOOL = Path("tools") / "paper" / "audit_no_cs4.py"\n'  # 2: the tool's name, a joined path
        "# reads no_cs4_tokens.txt and writes the format S2S-NO-CS4-AUDIT-1\n"  # 3: an old module's comment
        'BOTH = "no_cs4_audit.json for the cs4 run"\n'  # 4: one own name and one bare token
        'OTHER = "xaudit_no_cs4"\n'  # 5: a letter beside it: not the audit's name
        'RUN = "cs4_full"\n',  # 6: a plain hit
    )
    _write(root, "sketch2sim/optim/acceptance.py", '"""A new file: it reads audit/no_cs4_audit.json."""\nOK = True\n')
    _write(root, "sketch2sim/optim/agents/instructions/basis.md", "# Basis\nThe chain writes no_cs4_audit.json.\n")
    code, result = _own_result(root, tmp_path)
    printed = capsys.readouterr().out
    assert code == ac.EXIT_HITS
    own = {(h["file"], h["line"], h["at"]) for h in result["allowed"] if h["place"] == "the audit's own name"}
    assert own == {
        ("sketch2sim/optim/helper.py", 2, "code"),
        ("sketch2sim/optim/helper.py", 3, "comment"),
        ("sketch2sim/optim/helper.py", 4, "code"),
        ("sketch2sim/optim/acceptance.py", 1, "docstring"),  # a new file's docstring too
    }
    hits = {(h["file"], h["line"]) for h in result["string_hits"] if h["token"] == OWN_LINE}
    assert ("sketch2sim/optim/helper.py", 4) in hits  # the bare token beside the own name
    assert ("sketch2sim/optim/helper.py", 5) in hits and ("sketch2sim/optim/helper.py", 6) in hits
    assert ("sketch2sim/optim/agents/instructions/basis.md", 2) in hits  # an agent's text: no exception
    assert not any(h["token"] == OWN_LINE for h in result["comment_mentions"])
    not_hits = {("sketch2sim/optim/helper.py", 2), ("sketch2sim/optim/helper.py", 3), ("sketch2sim/optim/acceptance.py", 1)}
    assert not not_hits & hits
    assert "the audit's own name" in printed
    assert ac.OWN_NAMES == ("audit_no_cs4", "no_cs4_tokens", "no_cs4_audit", ac.FORMAT)


REGISTRY_TEXT = json.dumps(
    {
        "hysys": "made-up",
        "members": [
            {
                "id": "a.B.get", "object": "a", "member": "B", "access": "get", "status": "verified",
                "condition": "on the zork7 bench case", "result": "read Unobtainium on QX-901", "probes": ["P1"],
            },
            {
                "id": "c.D.put", "object": "c", "member": "D_zork7", "access": "put", "status": "tlb",
                "condition": "", "result": "", "probes": ["P2", "QX-901"],
            },
        ],
    },
    indent=1,
)


def test_registry_evidence_is_listed_and_other_fields_are_hits(tree, tmp_path, capsys):
    root, tokens = tree
    _write(root, ac.REGISTRY, REGISTRY_TEXT)
    result = _result(capsys, root, tokens, tmp_path)
    lines = REGISTRY_TEXT.split("\n")

    def line_of(text: str) -> int:
        return next(i for i, line in enumerate(lines, start=1) if text in line)

    mentions = {(h["line"], h["token"], h["key"]) for h in result["registry_mentions"]}
    assert mentions == {
        (line_of('"condition": "on the zork7'), LINE["zork7"], "condition"),
        (line_of('"result": "read'), LINE["species"], "result"),
        (line_of('"result": "read'), LINE["QX-901"], "result"),
    }
    reg_hits = {(h["line"], h["token"], h["place"]) for h in result["string_hits"] if h["file"] == ac.REGISTRY}
    assert reg_hits == {
        (line_of('"member": "D_zork7"'), LINE["zork7"], "registry field member"),
        (line_of('"QX-901"'), LINE["QX-901"], "registry field probes"),  # a list item under its key
    }
    assert result["hits"] == len(result["import_hits"]) + len(result["string_hits"])
    _write(root, ac.REGISTRY, "{ not json")
    code, _, err = _run(capsys, "--root", str(root), "--tokens", str(tokens))
    assert code == ac.EXIT_REFUSED and "not valid UTF-8 JSON" in err


def test_the_forks_own_texts_are_listed_not_hits(tree, tmp_path, capsys):
    import zipfile

    root, tokens = tree
    _write(root, "sketch2sim/instructions/configuration.txt", "line one\nuse zork7 and Unobtainium\n")
    _write(root, "sketch2sim/instructions/template_base.py", "X = 'QX-901'\n")  # read by path, never imported
    _write(root, "sketch2sim/hysys_template_base.py", "Y = 'zork7'\n")
    _write(root, "sketch2sim/RAG/recipes.txt", "a recipe with Unobtainium\n")
    (root / "sketch2sim/RAG/blob.bin").write_bytes(b"\x00\x01zork7")
    with zipfile.ZipFile(root / "sketch2sim/RAG/list.xlsx", "w") as book:
        book.writestr("xl/sharedStrings.xml", "<sst><si><t>Unobtainium</t></si></sst>")
    _write(root, "sketch2sim/RAG/__init__.py", "")
    _write(root, "sketch2sim/RAG/rag.py", "NAME = 'zork7'\n")  # a module the fork imports
    _write(root, "sketch2sim/pipeline.py", "import sketch2sim\nfrom sketch2sim.RAG import rag\n")
    result = _result(capsys, root, tokens, tmp_path)
    fork = {(h["file"], h["line"], h["token"], h.get("member")) for h in result["fork_text_mentions"]}
    assert fork == {
        ("sketch2sim/instructions/configuration.txt", 2, LINE["zork7"], None),
        ("sketch2sim/instructions/configuration.txt", 2, LINE["species"], None),
        ("sketch2sim/instructions/template_base.py", 1, LINE["QX-901"], None),
        ("sketch2sim/hysys_template_base.py", 1, LINE["zork7"], None),
        ("sketch2sim/RAG/recipes.txt", 1, LINE["species"], None),
        ("sketch2sim/RAG/list.xlsx", 1, LINE["species"], "xl/sharedStrings.xml"),
    }
    binary = [x for x in result["listed"] if x["kind"] == "fork file not searched (binary)"]
    assert [x["file"] for x in binary] == ["sketch2sim/RAG/blob.bin"]
    # the module that the walk reaches is audited as a module: its token is a hit
    assert ("sketch2sim/RAG/rag.py", 1) in {(h["file"], h["line"]) for h in result["string_hits"]}
    forked = ("sketch2sim/instructions/", "sketch2sim/hysys_template")
    assert not any(h["file"].startswith(forked) for h in result["string_hits"])


def test_only_listed_classes_and_own_names_leave_a_clean_tree_at_exit_0(tmp_path, capsys):
    root = tmp_path / "clean"
    for pkg in ("sketch2sim", "sketch2sim/optim", "sketch2sim/optim/hysys"):
        _write(root, f"{pkg}/__init__.py", "")
    _write(root, "sketch2sim/optim/run_search.py", 'AUDIT = "tools/paper/audit_no_cs4.py"\n')
    registry = {"members": [{"member": "B", "condition": "cs4 bench", "result": "zork7"}]}
    _write(root, ac.REGISTRY, json.dumps(registry, indent=1))
    _write(root, "sketch2sim/instructions/text.txt", "Unobtainium cs4\n")
    tokens = tmp_path / "tokens_own.txt"
    tokens.write_text(OWN_TOKENS, encoding="utf-8")
    code = ac.main(["--root", str(root), "--tokens", str(tokens), "--out", str(tmp_path / "r.json")])
    printed = capsys.readouterr().out
    result = json.loads((tmp_path / "r.json").read_text(encoding="utf-8"))
    assert code == ac.EXIT_CLEAN and result["hits"] == 0
    assert len(result["registry_mentions"]) == 2 and len(result["fork_text_mentions"]) == 2
    assert [a["place"] for a in result["allowed"]] == ["the audit's own name"]
    assert "2 registry mention(s), 2 fork text mention(s)" in printed


# -- review 3 (2 Dec): the fixes, each with the input that failed ---------------------------------


def test_a_comment_on_the_same_line_hides_no_code_hit(tree, tmp_path, capsys):
    root, tokens = tree
    _write(
        root,
        "sketch2sim/optim/helper.py",
        "from pathlib import Path\n"
        'X = "zo" + "rk7"  # zork7\n'
        'P = Path("runs") / "zork_bench"  # see runs/zork_bench/\n'
        'Q = "zork7"  # zork7\n',
    )
    result = _result(capsys, root, tokens, tmp_path)
    hits = {(h["line"], h["token"]) for h in result["string_hits"] if h["file"] == "sketch2sim/optim/helper.py"}
    assert hits == {(2, LINE["zork7"]), (3, LINE["bench_runs"]), (4, LINE["zork7"])}
    mentions = {(h["line"], h["token"]) for h in result["comment_mentions"] if h["file"] == "sketch2sim/optim/helper.py"}
    assert mentions == {(2, LINE["zork7"]), (3, LINE["bench_runs"]), (4, LINE["zork7"])}


def test_the_registry_is_read_by_the_key_of_each_leaf(tree, tmp_path, capsys):
    root, tokens = tree
    text = (
        '{"members": [\n'
        '  {"condition": "x", "member": "zork7",\n'
        '   "result": "ok", "status": "QX-901", "probes": ["P1",\n'
        '   "zork\\u0037"]}\n'
        "]}\n"
    )
    _write(root, ac.REGISTRY, text)
    result = _result(capsys, root, tokens, tmp_path)
    reg = {(h["line"], h["token"], h["place"]) for h in result["string_hits"] if h["file"] == ac.REGISTRY}
    assert reg == {
        (2, LINE["zork7"], "registry field member"),  # a code-read field behind an evidence key
        (3, LINE["QX-901"], "registry field status"),
        (4, LINE["zork7"], "registry field probes"),  # written with an escape
    }
    assert result["registry_mentions"] == []
    (root / ac.REGISTRY).unlink()
    result = _result(capsys, root, tokens, tmp_path)
    assert any(x["kind"] == "registry not in the tree" for x in result["listed"])
    (root / ac.REGISTRY).write_bytes(b'{"members": [{"result": "\xff"}]}')
    code, _, err = _run(capsys, "--root", str(root), "--tokens", str(tokens))
    assert code == ac.EXIT_REFUSED and "not valid UTF-8 JSON" in err


def test_fork_workbooks_utf16_texts_and_agent_texts_in_fork_folders(tree, tmp_path, capsys):
    import zipfile

    root, tokens = tree
    (root / "sketch2sim/RAG").mkdir(parents=True, exist_ok=True)
    (root / "sketch2sim/instructions").mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(root / "sketch2sim/RAG/book.xlsm", "w") as book:
        book.writestr("xl/sharedStrings.xml", "<sst><si><r><t>zo</t></r><r><t>rk7</t></r></si><si><t>Q</t></si></sst>")
        book.writestr("xl/data.csv", "a,Unobtainium\n")
        book.writestr("xl/vbaProject.bin", b"\x00\x01\x02")
    (root / "sketch2sim/instructions/wide.txt").write_bytes("use QX-901\n".encode("utf-16"))
    _write(root, "sketch2sim/RAG/defaults.csv", "id,value\n1,zork7\n")  # an agent's text by its name
    result = _result(capsys, root, tokens, tmp_path)
    fork = {(h["file"], h["token"], h.get("member")) for h in result["fork_text_mentions"]}
    assert fork == {
        ("sketch2sim/RAG/book.xlsm", LINE["zork7"], "xl/sharedStrings.xml"),  # runs of one string joined
        ("sketch2sim/RAG/book.xlsm", LINE["species"], "xl/data.csv"),
        ("sketch2sim/instructions/wide.txt", LINE["QX-901"], None),
    }
    assert {"kind": "fork workbook member not searched (binary)", "file": "sketch2sim/RAG/book.xlsm",
            "line": None, "module": "xl/vbaProject.bin"} in result["listed"]
    # the agent's text is counted once, as a hit of the string audit
    assert any(h["file"] == "sketch2sim/RAG/defaults.csv" for h in result["string_hits"])
    assert not any(h["file"] == "sketch2sim/RAG/defaults.csv" for h in result["fork_text_mentions"])


def test_the_extract_of_verified_calls_is_an_agents_text(tree, tmp_path, capsys):
    """B-S1's extract ``sketch2sim/optim/spec_loop/verified_calls.csv`` is read by an agent, so a
    token in it is a hit of the string audit, as in ``defaults.csv`` (the advising session's
    word of 3 Dec, 02:05). The rows here are made up."""
    root, tokens = tree
    _write(root, "sketch2sim/optim/spec_loop/verified_calls.csv", "call,example\nSetValue,a made-up row\nGetValue,zork7 feed\n")
    result = _result(capsys, root, tokens, tmp_path)
    strings = {(h["file"], h["line"], h["token"], h["place"]) for h in result["string_hits"]}
    assert ("sketch2sim/optim/spec_loop/verified_calls.csv", 3, LINE["zork7"], "agent text") in strings
    assert not any(h["file"].endswith("verified_calls.csv") and h["line"] == 2 for h in result["string_hits"])


# -- amendment 119: the handbook's card files and its new files -----------------------------------

CARD_FILES = ("handbook_cards.csv", "handbook_sources.csv", "handbook_left_out.csv")
CARD_HEADER = "card_id,unit_kind,topic,text,quantity,unit,low,high,typical,source,locator,marker\n"
HANDBOOK_NEW_FILES = (
    "sketch2sim/optim/agents/handbook.py",
    "sketch2sim/optim/agents/handbook_cards.csv",
    "sketch2sim/optim/agents/handbook_sources.csv",
    "sketch2sim/optim/agents/handbook_left_out.csv",
    "sketch2sim/optim/agents/instructions/basis_cards.md",
    "sketch2sim/optim/agents/instructions/reviewer_cards.md",
    "sketch2sim/optim/agents/instructions/a1_cards.md",
    "sketch2sim/optim/spec_loop/instructions/builder_cards.md",
    "tools/sprint/check_handbook_cards.py",
)


def test_the_three_card_files_are_agents_texts(tree, tmp_path, capsys):
    """The page of amendment 119 (section 6, items 5 and 6a): the three card files are agents'
    texts, so a token in any column of any of them is a hit of the string audit, named by file
    and line, by which its card or row is found; a reason that names a token is a hit too, one
    of the audit's own names included (an agent's text gets no own-name exception). A file of that name
    outside ``sketch2sim`` is not read. Every row here is made up."""
    assert set(CARD_FILES) <= set(ac.AGENT_TEXT_NAMES)
    root, tokens = tree
    folder = "sketch2sim/optim/agents"
    _write(
        root,
        f"{folder}/handbook_cards.csv",
        CARD_HEADER
        + "XX-01,column,stage_count,A made-up general rule.,stages,-,1,2,1.5,Book A,Table 1 rule 1; p. 1,DEFAULT\n"
        + "XX-02,column,feed_stage,A made-up rule that names Unobtainium.,stage,-,,,,Book A,Table 1 rule 2; p. 1,DEFAULT\n"
        + 'XX-03,any,property_package,"A made-up rule, quoted.",ratio,-,,,12.34567,Book A,Table 1 rule 3; p. 2,DEFAULT\n',
    )
    _write(
        root,
        f"{folder}/handbook_sources.csv",
        "source,locator_prefix,rules_in_the_book,cards,left_out,note\nBook A,Table 1,4,3,1,QX-901 made up\n",
    )
    _write(root, f"{folder}/handbook_left_out.csv", "source,locator,reason\nBook A,Table 1 rule 4; p. 2,zork7 made up\n")
    _write(root, "tests/optim/fixtures/handbook_cards.csv", CARD_HEADER + "XX-09,any,review,zork7,,,,,,,,DEFAULT\n")
    assert {f"{folder}/{name}" for name in CARD_FILES} <= set(ac.agent_texts(root))
    result = _result(capsys, root, tokens, tmp_path)
    strings = {(h["file"], h["line"], h["token"], h["place"]) for h in result["string_hits"]}
    assert {
        (f"{folder}/handbook_cards.csv", 3, LINE["species"], "agent text"),  # card XX-02
        (f"{folder}/handbook_cards.csv", 4, LINE["number"], "agent text"),  # card XX-03
        (f"{folder}/handbook_sources.csv", 2, LINE["QX-901"], "agent text"),
        (f"{folder}/handbook_left_out.csv", 2, LINE["zork7"], "agent text"),
    } <= strings
    assert not any(h["file"] == f"{folder}/handbook_cards.csv" and h["line"] in (1, 2) for h in result["string_hits"])
    assert not any(h["file"].startswith("tests/") for h in result["string_hits"])
    # a reason that names one of the audit's own names: a hit, never "allowed: the audit's own
    # name" (in a module the same name is allowed); the two reasons of amendment 121 that took
    # the place of the two wordings that held the case name are no hit
    _write(
        root,
        f"{folder}/handbook_left_out.csv",
        "source,locator,reason\n"
        "Book A,Table 1 rule 4; p. 2,a made-up reason that names no_cs4_audit.json\n"
        "Book A,Table 1 rule 5; p. 2,stated for the process of the development bench\n"
        "Book A,Table 1 rule 6; p. 3,hit of the audit of the bench names\n",
    )
    code, own = _own_result(root, tmp_path)
    assert code == ac.EXIT_HITS
    left_out = {
        (h["line"], h["token"], h["place"]) for h in own["string_hits"] if h["file"] == f"{folder}/handbook_left_out.csv"
    }
    assert left_out == {(2, OWN_LINE, "agent text")}
    assert not any(h["file"] == f"{folder}/handbook_left_out.csv" for h in own["allowed"])


def test_the_handbook_module_reached_inside_a_function_is_a_new_file(tree, tmp_path, capsys):
    """The new files of amendment 119 (the page's section 9, item 2) join ``NEW_FILES``. The tool
    ``agents/handbook.py``, which a wired agent imports inside a function only (the page's
    section 3, item 11), is reached by the walk, and a token in its comments and docstrings is a
    hit, where an older module's is a mention. The card instruction files are agents' texts by
    the globs. The checker ``tools/sprint/check_handbook_cards.py`` is no entry point and no
    module imports it, so on this tree, which holds no audit of its own, the walk does not reach
    it; in a real build the audit's own ``NEW_FILES`` names the checker's path, a whole
    ``tools/....py`` string that the walk follows as a script, so the audit reads it there (first
    in build 122d5cc). Every name here is made up."""
    assert set(HANDBOOK_NEW_FILES) <= set(ac.NEW_FILES)
    root, tokens = tree
    _write(
        root,
        "sketch2sim/optim/agents/basis_agent.py",
        "def cards_for(ctx):\n"
        "    from sketch2sim.optim.agents import handbook  # only when the agent is on\n"
        "    from sketch2sim.optim.agents import old_notes\n"
        "    return handbook.K, old_notes.X\n",
    )
    _write(root, "sketch2sim/optim/agents/handbook.py", '"""A made-up tool whose docstring names QX-901."""\nK = 3  # a comment that names zork7\n')
    _write(root, "sketch2sim/optim/agents/old_notes.py", '"""An older module whose docstring names QX-901."""\nX = 1  # a comment that names zork7\n')
    _write(root, "sketch2sim/optim/agents/instructions/basis_cards.md", "# Cards\nA card may name Unobtainium.\n")
    _write(root, "sketch2sim/optim/spec_loop/instructions/builder_cards.md", "# Cards\nzork7\n")
    _write(root, "tools/sprint/check_handbook_cards.py", '"""A made-up checker whose docstring names zork7."""\n')
    result = _result(capsys, root, tokens, tmp_path)
    assert {"sketch2sim/optim/agents/handbook.py", "sketch2sim/optim/agents/old_notes.py"} <= set(result["modules"])
    strings = {(h["file"], h["line"], h["token"], h["place"]) for h in result["string_hits"]}
    assert {
        ("sketch2sim/optim/agents/handbook.py", 1, LINE["QX-901"], "docstring"),
        ("sketch2sim/optim/agents/handbook.py", 2, LINE["zork7"], "comment"),
        ("sketch2sim/optim/agents/instructions/basis_cards.md", 2, LINE["species"], "agent text"),
        ("sketch2sim/optim/spec_loop/instructions/builder_cards.md", 2, LINE["zork7"], "agent text"),
    } <= strings
    mentions = {(h["file"], h["line"], h["token"], h["place"]) for h in result["comment_mentions"]}
    assert {
        ("sketch2sim/optim/agents/old_notes.py", 1, LINE["QX-901"], "docstring"),
        ("sketch2sim/optim/agents/old_notes.py", 2, LINE["zork7"], "comment"),
    } <= mentions
    assert not any(h["file"] == "sketch2sim/optim/agents/old_notes.py" for h in result["string_hits"])
    assert "tools/sprint/check_handbook_cards.py" not in result["modules"]
    for kind in ("string_hits", "comment_mentions"):
        assert not any(h["file"] == "tools/sprint/check_handbook_cards.py" for h in result[kind])


def _git(repo: Path, *args: str) -> str:
    """git in a made-up repository: a stand-in author, no signing, no change of line ends."""
    done = subprocess.run(
        [
            "git",
            "-c", "user.name=stand-in",
            "-c", "user.email=stand-in@example.invalid",
            "-c", "commit.gpgsign=false",
            "-c", "core.autocrlf=false",
            "-C", str(repo),
            *args,
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return done.stdout.strip()


def _committed_clean_tree(root: Path) -> str:
    """A made-up clean tree, committed once in a new repository; returns its HEAD."""
    files = {
        "sketch2sim/__init__.py": "",
        "sketch2sim/optim/__init__.py": "",
        "sketch2sim/optim/run_search.py": "X = 1\n",
        ".gitignore": "tools/ignored_helper.py\n",
    }
    for rel, text in files.items():
        _write(root, rel, text)
    _git(root, "init", "-q")
    _git(root, "add", *files)
    _git(root, "commit", "-q", "-m", "made-up tree")
    return _git(root, "rev-parse", "HEAD")


def test_the_commit_is_marked_by_tracked_changes_only_as_the_launcher_marks_it(tmp_path, monkeypatch):
    """``code_commit`` follows the launcher's rule (``plain_base.code_identity``: ``git status
    --porcelain --untracked-files=no``): an untracked file, such as the protected copy that a
    main checkout keeps, leaves the commit clean; a changed or staged tracked file marks it;
    a status that git does not give (here: no answer within the time limit) marks it too.
    Every file here is made up."""
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))  # no repository above is found
    root = tmp_path / "repo"
    head = _committed_clean_tree(root)
    assert len(head) == 40 and ac._code_commit(root) == head
    _write(root, "tools/probe_results/kept_copy.hsc", "a made-up copy that stays untracked\n")
    _write(root, "tools/new_helper.py", "Y = 2\n")  # untracked code: counted apart, not marked here
    assert ac._code_commit(root) == head
    _write(root, "sketch2sim/optim/run_search.py", "X = 2\n")  # a tracked file changes
    assert ac._code_commit(root) == f"{head}+dirty"
    _git(root, "checkout", "--", "sketch2sim/optim/run_search.py")
    assert ac._code_commit(root) == head
    _git(root, "rm", "-q", "--cached", "sketch2sim/optim/run_search.py")  # a staged change
    assert ac._code_commit(root) == f"{head}+dirty"
    _git(root, "reset", "-q")
    assert ac._code_commit(root) == head
    real_run = subprocess.run
    limits = []

    def status_times_out(command, *args, **kwargs):
        limits.append(kwargs.get("timeout"))
        if "status" in command:
            raise subprocess.TimeoutExpired(command, kwargs.get("timeout"))
        return real_run(command, *args, **kwargs)

    monkeypatch.setattr(subprocess, "run", status_times_out)
    assert ac._code_commit(root) == f"{head}+dirty"  # the status is not known: marked
    monkeypatch.setattr(subprocess, "run", real_run)
    assert limits == [ac.GIT_TIMEOUT_S, ac.GIT_TIMEOUT_S] == [30, 30]  # each git call, as the launcher
    plain = tmp_path / "plain"
    plain.mkdir()
    assert ac._code_commit(plain) is None  # no repository: git cannot say


def test_untracked_code_under_sketch2sim_and_tools_is_counted_and_printed(tmp_path, capsys, monkeypatch):
    """``untracked_code_files``: the files that git does not track whose names end in ``.py``
    under ``sketch2sim/`` and ``tools/`` (code that could be imported), by git's own ignore
    rules; a staged file is not counted (it marks the commit); the number is written and
    printed, null where git cannot say, and it fails nothing. Every file here is made up."""
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    root = tmp_path / "repo"
    head = _committed_clean_tree(root)
    tokens = tmp_path / "tokens.txt"
    tokens.write_text(TOKENS, encoding="utf-8")
    out_file = tmp_path / "result.json"
    label = "untracked code files (names ending in .py under sketch2sim/ and tools/): "

    def audit_of(where: Path) -> tuple[dict, str]:
        code, printed, _ = _run(capsys, "--root", str(where), "--tokens", str(tokens), "--out", str(out_file))
        assert code == ac.EXIT_CLEAN
        return json.loads(out_file.read_text(encoding="utf-8")), printed

    result, printed = audit_of(root)
    assert result["untracked_code_files"] == 0 and result["code_commit"] == head
    assert f"{label}0\n" in printed
    _write(root, "tools/new_helper.py", "Y = 2\n")  # counted
    _write(root, "sketch2sim/optim/stray/extra.py", "Z = 3\n")  # counted, in a folder git does not know
    _write(root, "tools/probe_results/kept_copy.hsc", "a made-up copy that stays untracked\n")  # no code
    _write(root, "tools/probe_results/notes.py.txt", "not code\n")  # its name does not end in .py
    _write(root, "docs/example.py", "W = 4\n")  # outside sketch2sim/ and tools/
    _write(root, "tools/ignored_helper.py", "V = 5\n")  # ignored by .gitignore, as git status ignores it
    result, printed = audit_of(root)
    assert result["untracked_code_files"] == 2 and result["code_commit"] == head
    assert f"{label}2\n" in printed
    _git(root, "add", "tools/new_helper.py")  # staged: in no commit, but no longer untracked
    result, printed = audit_of(root)
    assert result["untracked_code_files"] == 1 and result["code_commit"] == f"{head}+dirty"
    plain = tmp_path / "plain"
    for pkg in ("sketch2sim", "sketch2sim/optim"):
        _write(plain, f"{pkg}/__init__.py", "")
    _write(plain, "sketch2sim/optim/run_search.py", "X = 1\n")
    result, printed = audit_of(plain)
    assert result["untracked_code_files"] is None and result["code_commit"] is None
    assert f"{label}not known (git cannot say)\n" in printed
