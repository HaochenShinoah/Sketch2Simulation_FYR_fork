"""Stand-ins of stream C-R's tests: the chain's children, a made-up case, a process table.

Run as a script, this file is a stand-in child of ``tools/sprint/run_case.py``:

    python tests/optim/c_r_helpers.py child <child> <plan.json> -- <the real child's argv>

``<child>`` is a stage of the chain (``checks``, ``fork``, ``basis``, ``d0``, ``loop``,
``accept``, ``export``, ``dry_run``, ``search``, ``audit``) or ``reviewer`` or
``audit_open_book``. Unless the plan says ``"standard": false``, a child that ends with
exit 0 writes the hand-over files of its stage in the forms of ``STRUCTURE.md`` section 4
(made-up content), in a new run-id folder where the stage has one; each reads the newest
complete result of the stage before it, as section 3.1 says ("Which result a stage
reads"), and records that result's run id and SHA-256 under ``inputs``. The plan (written
by the test) holds ``run_folder`` and, per child, ``exit`` (the exit code), ``sleep_s``,
``spawn_s`` (a grandchild that sleeps this long; its process id goes into
``grandchild_<child>.pid``), ``write`` (more files relative to the run folder, with their
text), ``stderr`` (text written to the error output) and ``standard``. Every child appends
its name, the real argv it got, its ``S2S_OPTIM_LIVE_LLM`` and its ``S2S_LLM_TIMEOUT`` to
``<run folder>/children.jsonl``.

Nothing here starts HYSYS, reads a test file or calls a model; the case of :func:`make_case`
is made up and belongs to no case of the sprint.

Imported by the tests (``from tests.optim import c_r_helpers``): :func:`make_case`,
:func:`load_run_case`, :func:`hooks_for`, :func:`write_plan`, :func:`make_table` (a
``FakeProcessTable`` that can start an AspenHysys.exe during a stage, extended by
subclassing as RULES.md section 4 asks; ``fake_hysys.py`` is not edited),
:func:`write_freeze_md`, :func:`freeze_sections_of` and :func:`write_structure_md`
(stand-in pages for the checks of a test and for the bench list), :func:`reseal`,
:func:`harness_record`, and :func:`read_parser` with :func:`command_problems` (a real child's
argparse parser read from its module's text, and what it would refuse of the chain's command
line; nothing of the child runs).
"""

from __future__ import annotations

import ast
import datetime as dt
import hashlib
import importlib.util
import json
import os
import re
import secrets
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve()
ROOT = HERE.parents[2]
RUN_CASE = ROOT / "tools" / "sprint" / "run_case.py"
RUN_ID = re.compile(r"\d{8}T\d{6}")


# --------------------------------------------------------------------------- the child


def _sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _dump(path: Path, data: Any) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")
    return path


def _text(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def _run_id() -> str:
    time.sleep(0.002)
    return dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ") + "-" + secrets.token_hex(2)


def _flag(argv: list[str], flag: str) -> str | None:
    return argv[argv.index(flag) + 1] if flag in argv else None


def newest_complete(root: Path, name: str, test=lambda data: True) -> tuple[str, Path] | None:
    """The newest run-id folder under ``root`` whose file ``name`` exists and passes ``test``."""
    if not root.is_dir():
        return None
    for run in sorted((p for p in root.iterdir() if p.is_dir() and RUN_ID.match(p.name)), key=lambda p: p.name, reverse=True):
        path = run / name
        if path.is_file():
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except ValueError:
                continue
            if test(data):
                return run.name, path
    return None


def _input(found: tuple[str, Path] | None) -> dict[str, Any] | None:
    return None if found is None else {"run_id": found[0], "sha256": _sha(found[1])}


def harness_record(agent: str, call_id: str, user_prompt: str, answer_text: str, **extra: Any) -> dict[str, Any]:
    """A made-up harness record of one call, in the form of ``agents/<agent>_<call_id>.json``:
    the transcript holds the system prompt and each try's prompt and answer; the other keys
    hold hashes and numbers."""
    return {
        "agent": agent,
        "call_id": call_id,
        "prompt_sha256": hashlib.sha256(user_prompt.encode("utf-8")).hexdigest(),
        "transcript": {
            "system_prompt": f"made-up system prompt of the {agent} agent",
            "tries": [{"try": 1, "user_prompt": user_prompt, "answer_text": answer_text, "outcome": "accepted", "problems": []}],
        },
        **extra,
    }


def standard(child: str, folder: Path, argv: list[str], plan: dict[str, Any]) -> None:
    """The hand-over files of a stage, made up, in the forms of STRUCTURE.md section 4."""
    case = plan.get("case_label", "madeup")
    basis = plan.get("basis", {"package": "Package-Q", "required": ["Comp-Q", "Comp-R"]})
    if child == "fork":
        _text(folder / "fork" / "outputs" / f"{case}.hsc", "stand-in case")
        _text(folder / "fork" / "outputs" / "hysys_combined_latest.py", "# stand-in build script\n")
        _dump(folder / "fork" / "logs" / "step7_unit_view.json", {"units": {"K9": {"type": "distillation"}}})
        _dump(folder / "fork" / "logs" / "step9_topology.json", {"units": {"K9": {"name": "K9", "feeds": ["F9"], "products": ["P9"]}}, "energy": []})
        image = _flag(argv, "--image")
        _dump(
            folder / "fork" / "fork_input.json",
            {
                "format": "s2s-fork-input-1",
                "image": {"path": image, "sha256": _sha(Path(image)) if image else None},
                "command": "stand-in",
                "code_commit": "0" * 40,
                "start_utc": "t0",
                "end_utc": "t1",
                "exit_code": 0,
                "written_by": "stage",
            },
        )
    elif child == "basis":
        fork_input = folder / "fork" / "fork_input.json"
        _dump(
            folder / "basis" / _run_id() / "basis_block.json",
            {
                "format": "s2s-basis-block-1",
                "package": basis["package"],
                "block": {"property_package": {"fluid_package": "Basis-1", "to": basis["package"]}, "substitute_units": [], "energy_streams": [], "tears": []},
                "required": basis["required"],
                "columns": {"K9": {"stages": 12, "feed_stage": 6, "stages_basis": "theoretical", "reason": "made up"}},
                "choices": [{"what": "package", "value": basis["package"], "reason": "made up", "source": "llm", "call_id": "c1"}],
                "call_id": "c1",
                "inputs": {"answers": _sha(Path(_flag(argv, "--answers"))), "fork_input": _sha(fork_input) if fork_input.is_file() else None},
            },
        )
        # the harness record of the call, in its form (agents/<agent>_<call_id>.json)
        _dump(folder / "agents" / "basis_c1.json", harness_record("basis", "c1", "made-up basis prompt", "{}"))
    elif child == "d0":
        block = newest_complete(folder / "basis", "basis_block.json")
        run = folder / "d0" / _run_id()
        _text(run / "completed.hsc", "stand-in completed case")
        _dump(
            run / "d0_record.json",
            {
                "run_id": run.name,
                "inputs": {"basis_block": _input(block)},
                "basis_change": {"components_after": basis["required"], "package_after": basis["package"]},
                "completed_case": {"path": str(run / "completed.hsc"), "sha256": _sha(run / "completed.hsc")},
            },
        )
    elif child == "loop":
        record = newest_complete(folder / "d0", "d0_record.json")
        run = folder / "loop" / _run_id()
        for name in ("write_log.jsonl", "proposals.jsonl", "rounds.jsonl", "fill.jsonl"):
            _text(run / name, json.dumps({"seq": 1}) + "\n")
        _dump(run / "slots.json", {})
        (run / "steps").mkdir(parents=True, exist_ok=True)
        (run / "checkpoints").mkdir(parents=True, exist_ok=True)
        _text(run / "built.hsc", "stand-in built case")
        for name in ("gate_inputs.json", "lookup.json", "physical.json", "spec_manifest.json", "base_reads.json"):
            _dump(run / "export" / name, {})
        command = json.loads((folder / "run_case_command.json").read_text(encoding="utf-8"))
        _dump(run / "loop_result.json", {"solved": True, "rounds": 0, "stop_reason": None, "book": command["book"], "inputs": {"d0": _input(record)}})
    elif child == "accept":
        result = newest_complete(folder / "loop", "loop_result.json", lambda d: d.get("solved") is True)
        run = folder / "accept" / _run_id()
        _text(run / "accepted.hsc", "stand-in accepted case")
        for name in ("gate_inputs.json", "gate_record_nopin.json"):
            _dump(run / name, {})
        _dump(run / "gate_record.json", {"status": "ok"})
        verdict = plan.get("acceptance", {"accepted": True, "searchable": True})
        _dump(run / "acceptance.json", {**verdict, "inputs": {"loop": _input(result)}, "case": {"sha256": _sha(run / "accepted.hsc")}})
    elif child == "reviewer":
        found = newest_complete(folder / "accept", "acceptance.json")
        if found is not None:
            _dump(folder / "accept" / found[0] / "review.json", {"remarks": []})
    elif child == "export":
        found = newest_complete(folder / "accept", "acceptance.json", lambda d: d.get("accepted") is True)
        base = folder / "base"
        command = json.loads((folder / "run_case_command.json").read_text(encoding="utf-8"))
        _text(base / "base.hsc", "stand-in base case")
        _dump(base / "acceptance.json", json.loads(found[1].read_text(encoding="utf-8")) if found else {})
        _dump(base / "handover.json", {"format": "s2s-handover-1", "book": command["book"], "remark": command["remark"], "chain": {"accept": _input(found)}})
        _dump(base / "plain_base.json", {"format": "s2s-plain-base-1", "producer": {"stage": "spec_loop"}})
    elif child == "search":
        run = Path(_flag(argv, "--run-folder"))
        _dump(run / "run_manifest.json", {"plain_base_sha256": _sha(folder / "base" / "plain_base.json")})
        rows = []
        for i, origin in enumerate(["base", "screening", "screening", "init", "init", "backbone", "backbone", "densify", "densify", "densify", "densify", "densify"]):
            rows.append({"origin": origin, "eval_index": i, "converged": True, "feasible": True, "capex_MUSD": 1.0 + i, "opex_MUSD_y": 2.0, "co2e_kg_t": 3.0})
        search = run / "search" / "s1"
        _text(search / "paper_ledger.jsonl", "".join(json.dumps(r) + "\n" for r in rows))
        _dump(search / "paper_summary.json", {"exit": 0, "stop_rule": "budget", "front": {"verification": "verified_front", "verified_points": 3}})
        _dump(search / "pareto_front.json", {})
        _dump(search / "a3_tradeoff.json", {"source": "llm"})
        _text(run / "agents" / "llm_calls.jsonl", json.dumps({"agent": "A1", "prompt": "made up"}) + "\n")
    elif child == "audit":
        _dump(folder / "audit" / "no_cs4_audit.json", {"format": "made-up", "hits": plan.get("audit_hits", 0)})
    elif child == "audit_open_book":
        _dump(folder / "audit" / "open_book_audit.json", {"format": "made-up", "hits": 0})


LOADER_USAGE = (
    "usage: python -m sketch2sim.optim.spec_loop.answers check [-h] PATH\n"
    "\n"
    "positional arguments:\n"
    "  PATH        the answer sheet, a JSON file\n"
)
"""What B-S1's command (eb83f5d) prints to ``check --help``: argparse's usage of the
command ``check``. The stand-in of the chain's ask (amendment 31, 31.3, item 3) prints it
unless the plan gives the child its own ``stdout`` (an empty one prints nothing)."""


def child(name: str, plan_path: Path, argv: list[str]) -> int:
    plan = json.loads(Path(plan_path).read_text(encoding="utf-8"))
    folder = Path(plan["run_folder"])
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / "children.jsonl", "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps({
            "child": name,
            "argv": argv,
            "live_env": os.environ.get("S2S_OPTIM_LIVE_LLM"),
            "client_timeout_env": os.environ.get("S2S_LLM_TIMEOUT"),
            "colour_env": {key: os.environ.get(key) for key in ("NO_COLOR", "PYTHON_COLORS", "FORCE_COLOR")},
        }) + "\n")
    step = plan.get("stages", {}).get(name, {})
    code = int(step.get("exit", 0))
    if name == "dry_run" and "exit" not in step:
        code = 0 if (folder / "base" / "plain_base.json").is_file() else 7
    if step.get("spawn_s"):
        # a grandchild that outlives its parent unless the chain ends the tree
        grandchild = subprocess.Popen([sys.executable, "-c", f"import time; time.sleep({float(step['spawn_s'])})"])
        _text(folder / f"grandchild_{name}.pid", str(grandchild.pid))
    if step.get("sleep_s"):
        time.sleep(float(step["sleep_s"]))
    if code == 0 and step.get("standard", True) or step.get("standard") == "always":
        standard(name, folder, argv, plan)
    for rel, text in (step.get("write") or {}).items():
        _text(folder / rel, text)
    if step.get("stderr"):
        sys.stderr.write(step["stderr"])
        sys.stderr.flush()
    out = step.get("stdout", LOADER_USAGE if name == "loader_ask" else "")
    if out:
        sys.stdout.write(out)
        sys.stdout.flush()
    return code


# --------------------------------------------------------------------------- helpers


def load_run_case():
    spec = importlib.util.spec_from_file_location("c_r_run_case", RUN_CASE)
    module = importlib.util.module_from_spec(spec)
    sys.modules["c_r_run_case"] = module
    spec.loader.exec_module(module)
    return module


def make_case(folder: Path, *, package: str | dict | None = None, reactions: bool = False) -> dict[str, Path]:
    """A made-up development case: a drawing, a source sheet, an answer sheet, a drawing
    record, a workbook file and, with ``reactions``, a reactions file. Labels and numbers
    are invented here."""
    folder.mkdir(parents=True, exist_ok=True)
    image = folder / "made_up_clean.png"
    image.write_bytes(b"\x89PNG made-up bytes for the chain's tests")
    workbook = folder / "made_up.xlsx"
    workbook.write_bytes(b"made-up workbook bytes")
    feed = {"kind": "stream", "label": "F9", "role": "feed"}
    product = {"kind": "stream", "label": "P9", "role": "product"}
    case = {"kind": "case", "label": "madeup"}
    source = {
        "format": "s2s-source-1",
        "case": "madeup",
        "citation": "invented for the tests of the chain",
        "values": [
            {"id": "f_flow", "quantity": "flow", "place": feed, "class": "specification", "value": 4321, "unit": "kg/h"},
            {"id": "f_T", "quantity": "temperature", "place": feed, "class": "specification", "value": 47, "unit": "C"},
            {"id": "p_purity", "quantity": "purity", "place": product, "class": "specification", "value": 0.913, "unit": "fraction", "basis": "mole"},
            {"id": "p_flow", "quantity": "flow", "place": product, "class": "production target", "value": 2718, "unit": "kg/h"},
            {"id": "q_duty", "quantity": "duty", "place": {"kind": "unit", "label": "H9"}, "class": "comparison only", "value": 31.4, "unit": "kW"},
            {"id": "u_pkg", "quantity": "property_package", "place": case, "class": "specification", "value": "Package-Q", "unit": "", "reading": "user"},
            {"id": "u_a", "quantity": "component_name", "place": case, "class": "specification", "value": "Comp-Q", "unit": "", "reading": "user"},
            {"id": "u_b", "quantity": "component_name", "place": case, "class": "specification", "value": "Comp-R", "unit": "", "reading": "user"},
        ],
        "not_given": [],
    }
    source_path = _dump(folder / "source.json", source)
    package_entry = {"id": "a1", "quantity": "property_package", "location": case, "value": "Package-Q", "unit": "", "source": "answer", "source_ref": "u_pkg"}
    answers = {
        "format": "s2s-answers-1",
        "case": "madeup",
        "version": 1,
        "status": "draft",
        "source_sheet_sha256": _sha(source_path),
        "property_package": package_entry if package is None else package,
        "components": [
            {"id": "a2", "quantity": "component_name", "location": case, "value": "Comp-Q", "unit": "", "source": "answer", "source_ref": "u_a"},
            {"id": "a3", "quantity": "component_name", "location": case, "value": "Comp-R", "unit": "", "source": "answer", "source_ref": "u_b"},
        ],
        "product": {
            "stream": "P9",
            "component": "Comp-Q",
            "purity": {"id": "a4", "quantity": "purity", "location": product, "value": 0.913, "unit": "fraction", "basis": "mole", "source": "drawing", "source_ref": "p_purity"},
        },
        "values": [
            {"id": "a5", "quantity": "flow", "location": feed, "value": 4321, "unit": "kg/h", "source": "drawing", "source_ref": "f_flow"},
            {"id": "a6", "quantity": "temperature", "location": feed, "value": 47, "unit": "C", "source": "drawing", "source_ref": "f_T"},
        ],
        "columns": [{"label": "K9", "stages": "not given", "feed_stage": "not given", "condenser_type": "not given"}],
    }
    answers_path = _dump(folder / "answers.json", answers)
    _dump(
        folder / "drawing.json",
        {
            "format": "c-r-drawing-1",
            "case": "madeup",
            "source_sheet": {"file": "source.json", "sha256": _sha(source_path)},
            "images": {"clean": {"file": image.name, "sha256": _sha(image)}},
        },
    )
    files = {"image": image, "workbook": workbook, "answers": answers_path, "source": source_path}
    if reactions:
        files["reactions"] = _dump(
            folder / "reactions.json",
            {
                "format": "s2s-reactions-1",
                "case": "madeup",
                "version": 1,
                "reactions": [{"name": "made-up reaction", "provenance": "lit:Made-Up Book, PDF p. 999"}],
                "limits": [],
            },
        )
    return files


def write_fork_folder(folder: Path, image: Path) -> Path:
    """A made-up fork folder of an earlier run, with its fork_input.json."""
    standard("fork", folder.parent / "_fork_source_run", ["--image", str(image)], {})
    source = folder.parent / "_fork_source_run" / "fork"
    source.rename(folder)
    return folder


def write_freeze_md(path: Path, sections: dict[str, list[str]]) -> Path:
    """A stand-in freeze page: a "## " section per heading, each with its made-up hashes,
    above its table "Development cases"."""
    parts = ["# Made-up freeze page", ""]
    for heading, hashes in sections.items():
        rows = "\n".join(f"| made-up file {i} | {digest} |" for i, digest in enumerate(hashes))
        parts += [f"## {heading}", "", "| File | SHA-256 |", "|---|---|", rows, ""]
    parts += ["## Development cases", "", "none", ""]
    return _text(path, "\n".join(parts))


def freeze_sections_of(case: dict[str, Path], label: str = "madeup") -> dict[str, list[str]]:
    """The sections of a stand-in freeze page for a made-up case: its drawing and workbook
    in the section of the case, its sheet files in a section of their own."""
    return {
        f"Test case {label}": [_sha(case["image"]), _sha(case["workbook"])],
        "Answer and source sheets": [_sha(p) for key, p in case.items() if key not in ("image", "workbook")],
    }


def reseal(case: dict[str, Path]) -> None:
    """After a change of the made-up source sheet: its new SHA-256 into the answer sheet and
    into drawing.json."""
    digest = _sha(case["source"])
    answers = json.loads(case["answers"].read_text(encoding="utf-8"))
    answers["source_sheet_sha256"] = digest
    _dump(case["answers"], answers)
    drawing_path = case["source"].parent / "drawing.json"
    drawing = json.loads(drawing_path.read_text(encoding="utf-8"))
    drawing["source_sheet"]["sha256"] = digest
    _dump(drawing_path, drawing)


def write_structure_md(path: Path, bench: list[str]) -> Path:
    """A stand-in page with a bench list: section 10, first table, paths in back quotes."""
    rows = "\n".join(f"| `{item}` | made up |" for item in bench)
    return _text(path, f"# Made-up page\n\n## 10 The bench list\n\n| Bench files and folders | What |\n|---|---|\n{rows}\n\n| Modules | Why |\n|---|---|\n| `made_up.py` | no |\n")


SECTION_10_AT_HEAD = """## 10 The bench list

"Bench" means: kept in the tree for part tests. The chain never imports a bench module and never reads a bench file. One exception, stated: the light gate hashes the two protected oracle cases before and after each HYSYS stage (`RULES.md` section 5). It opens them only to hash them. The audit shows these opens, and the two file names in the light gate's code (`run_search.PROTECTED_NAMES` among them), as "allowed: hash only". One more class (decided by Haochen on 2 December, about 14:25; `briefs/AMENDMENTS.md`, amendment 13): the audit's own names (`audit_no_cs4`, `no_cs4_tokens`, `no_cs4_audit` and the format id of the audit's output), wherever a module names them, are shown as "allowed: the audit's own name". Nothing else is ever "allowed".

| Bench files and folders (never opened by the chain) | What it is |
|---|---|
| `runs/m1_cs4/`, `runs/m1_cs4_oracle/`, `runs/cs4_base_run6/`, `runs/cs4_base_run6b/`, `runs/cs4_first_e1_run6/`, `runs/cs4_full_study/` | the D0 and D1 folders of run 6, its base folder, A-S1's bench re-export of that base with `base_reads.json` (new), earlier cs4 runs |
| `runs/cs4_inputs/`; `tests/optim/fixtures/cs4_inputs/` (`design_basis.json`, `modelling_register.json`, `spec_manifest.json`, `variables.json`); `tests/optim/fixtures/cs4/` (`cs4_completion.json`, `completion_block.json`, the stored fork files) | the hand-written cs4 inputs: design basis, register, spec manifest, variables skeleton, completion block; the stored fork build |
| `tools/hysys_probes/`; `tools/hysys_probes/results/probe11_cs4_oracle.hsc`, `tools/hysys_probes/results/probe16_cs4_oracle.hsc`, `tools/hysys_probes/results/probe11_cs4_oracle.json`, `tools/hysys_probes/results/probe16_cs4_oracle.json` | the probes and the oracle files (amendment 23: each path in full, so that both parsers read the same paths) |
| `docs/optimization/sprint/oracle2/answers.json`, `source.json` (on `sprint/b-s1-spec-loop`) | the hand sheet of cs4's separation section; it holds agent choices (`USER_SHEET.md` section 7). A chain run on the section reads the custodian's sheet in `dev_cases/cs4_separation/` instead (section 2). |
| `docs/optimization/HYSYS_COM_OPTIMIZATION_FACTS.md`, `docs/optimization/sprint/FACTS.md` | facts files with cs4 numbers; never put into a prompt |
| `tools/bench/` | (amendment 23) the bench tools: the checker's bench script `acceptance_bench.py` (amendment 12); the three bench files of part P12b, `cs4_settings_rows.py`, `cs4_settings/optim_settings.xlsx` and `p12b_price_sheet.py` (amendment 19); A-S1's bench launcher of the strict engine, `run_search_strict.py` (amendment 19, 19.3, D3); R-S1's byte copy `p1_fork_run.py` of the wrapper that wrote P1's fork folder (REVIEW_C R33; amendment 21A, 21A.7, item 5) |
| `sketch2sim/optim/plain_base_bench.py` | (amendment 23) the bench exporter of run 6, `export_from_d1`, moved out of `plain_base.py` (amendment 12) |
| `tests/optim/fixtures/fork_records/` | (amendment 23) the stored cs4 fork records, `cs4_p1/` and `cs4_section/` (each: step 7, step 9 and the fork's build script), which the guard tests of the fold read (REVIEW_C R37) |

(amendment 23) The last three rows of the table above name the bench files of the two paragraphs on amendments 12 and 19 below, the bench tools of A-S1 and R-S1, and the stored cs4 fork records (the outside reviewer's R37; Haochen's word of 3 December, about 00:01, point 4). From the build whose page holds these rows, the chain refuses a run folder, an input file or a `--fork-from` under any of them, and `record_check` fails a run of record whose chain run took an input under any of them. The four strict cost modules of amendment 19 are bench modules, not bench files, and are not in this table.

(amendment 23) One branch of a chain module is bench code: the first-point branch of `evaluator.py` (the outside reviewer's R44, way 1; Haochen's word of 3 December, about 00:01, point 4). It is the interface `FirstPoint` with its members `stages`, `quench_name` and `quench_splits` (the two controls that cs4's run 6 fixed: a column's stage count and a quench tee's splits), the list `_FIRST_POINT_MEMBERS`, the check `_check_first_point`, which runs in place of E1's checks `check_ready_for_search` and `check_bounds` of `variables.json` when a point is passed, and the check at solve (in `_solve_phase`) that compares the column's tray count and the tee's splits with the point. Only the bench driver `m2_driver.py` passes a point; the chain passes none, so no chain run reaches this branch. The rest of `evaluator.py` is chain code. The branch is named here and not in the first column of the table above, because a path there would make the whole file a bench path for the chain's input check and for `record_check`. A-S2 builds nothing for it.

| Bench modules in `sketch2sim/optim/` (never imported by the chain) | Why it is bench | Imported today by a module of the chain | Who removes the import |
|---|---|---|---|
| `specification.py` | step D1, the planner: guards on the cs4 run name, the bed names of R-101 and the package | `agents/a1_variables.py` (`KIND_OF_TYPE`); `plain_base.py` (inside `export_from_d1`) | B-S2; A-S1 |
| `specification_exec.py` | step D1, the executor, with the run-6 conditioning | `run_search.py`, at the top of the module; `case_lookup` serves every evaluation | A-S1, with `base_lookup.py` (3.2) |
| `m2_invocation.py`, `m2_first_e1_point.py`, `m2_first_e1_attestation.py`; `scenario_evidence.py`, `scenario_materiality.py`, `scenario_run.py` | custody of the cs4 runs of November; the cs4 scenario study | `pareto_run.py` imports `m2_invocation`; `nominal_report.py` imports the last three, inside functions. `evaluator.py`, corrected with amendment 20 (20.4, point 7): since A-S2's commit cc26aed (in `sprint/int-gen-1`, not yet on `sprint/dec7`) E1 imports no `m2_*` module; it admits a fixed first-E1 point by its interface, runs that point's own checks and makes their ValueError the error exit; only the bench driver `m2_driver.py` passes a point, after checking its class, and the chain passes none. Before cc26aed, `evaluator.py` imported the first three, inside functions or for type checking | A-S1; for `evaluator.py`: section 12 |
| `reactor.py` | the W10 reactor module, with cs4 species and cs4's reactor arrangement | none found (only `specification.py`, a bench module, imports it) | no action; R-S1 does not import it |
| `cs4_study_controls.py`, `m2_driver.py`, `m2_regression.py`, `m2_run3_evidence.py`, `m2_run4_evidence.py`, `m2_run6_evidence.py`, `scenario_observation.py`, `base_store.py`, `base_store_evidence.py` | cs4 studies and their evidence | none found | no action |
| the functions `plain_base.export_from_d1` and `spec_loop/accept.accept` | the bench exporter of run 6; the builder's own four rules | they are functions of chain modules | A-S1 moves the first to a bench module; B-S1 keeps the second off the chain's path (4.6) |

Bench files added on 2 December (amendment 12; both are A-S1's): `sketch2sim/optim/plain_base_bench.py` (it holds `export_from_d1`, moved out of `plain_base.py`) and `tools/bench/acceptance_bench.py` (the bench script of the checker; `ACCEPTANCE.md`, section 6). The chain imports neither.

(amendment 22) A stated limit of A-S2's D4 (amendment 19, 19.3, D4; ruled by the advising session on 2 December, about 21:53, way (a)): after D4 the loader's check C0 no longer refuses a hand-edited cs4 row for an approval; a bench workbook is checked where it is built (`tools/bench/cs4_settings_rows.py::check_cs4_purchases`). The moved cs4 approvals are called by A-S2's bench build, A-S2's bench tools and the bench tests, never by a chain module.

Bench modules and files added by amendment 19 (19.3, D8; ruled by the advising session on 2 December 2026; confirmed by Haochen on 2 December 2026, about 17:34; amendment 19A, C3). (1) The four strict cost modules `sketch2sim/optim/metrics_engine.py`, `sizing.py`, `capex_costing.py` and `column_hydraulics.py` stay unchanged and become bench modules. The chain's cost code is the new module `sketch2sim/optim/cost_engine.py` (A-S2; amendment 19, D1). (2) The three bench files of part P12b, all A-S2's: `tools/bench/cs4_settings_rows.py`, `tools/bench/cs4_settings/optim_settings.xlsx` and `tools/bench/p12b_price_sheet.py`. Once the changes of D1 to D3 are in a build, the chain imports none of these modules and reads none of these files. Until then the chain still imports the strict modules (the facts at bc1d5d7 below). P-S1 adds bench path tokens for them to its token list (amendment 19, 19.3, D8). Facts at bc1d5d7 (the look of 17:17): `evaluator.py`, `run_search.py`, `screening_sizing.py` and `nominal_report.py` still import the strict modules; A-S2's and A-S1's changes of D1 to D3 remove these imports.

Four modules parse hand-written inputs: `spec_manifest.py`, `design_basis.py`, `register.py`, `basis_check.py`. The chain may import them for their general classes (`variables.py`, `plain_base.py`, `pareto_run.py`, `nominal_report.py` and `agents/a1_variables.py` do so today; R-S1 will use `design_basis.Reaction`). The files that they parse for cs4 are bench files and are never read. The audit shows these imports as "listed", not as hits.

Chain modules that hold cs4 names in their code today (found by search on 2 December). The string audit counts each as a hit until its owner clears it. The run of record needs 0 hits. (1) The cost code; A-S2 clears it (section 12, point 2; amendment 12; A-S2 lists the names in task 6 of its brief); counted under part P17: `metrics_engine.py`, `sizing.py`, `capex_costing.py`, `column_hydraulics.py`, `settings/capex_inputs.py` (R-101, T-101, H-101; until A-S2's D4 these checks ran at stage `checks` on every workbook, not only in the strict cost path; amendment 23). D4 (4438198, in the night build 0f76395 and in no tested build yet) moves them to the bench check `tools/bench/cs4_settings_rows.py::check_cs4_purchases`; at 0f76395 `settings/capex_inputs.py` holds none of these names (amendment 23; the outside reviewer's R49). `metrics_engine.py` also holds `_CS4_CARBON_ATOMS` (the carbon atoms of cs4's four species), the flag text `FLAG_PURGE_CO2` (it names a cs4 stream) and the field `cs4_purge_stream`. They make the printed flag "purge combustion" on every evaluation; they do not enter the CO2e objective (today `co2e_kg_h` holds `process` 0.0). How this flag becomes case-free (removed, or carbon atoms from a HYSYS read that a probe verifies): ruled by the advising session on 2 December 2026; confirmed by Haochen on 2 December 2026, about 17:34 (amendment 19, 19.3, D6; amendment 19A, C3; section 12, point 12). `FULL_STUDY_VERSION` (the text "e2-5-cs4-full-study") is defined in `metrics_engine.py` and used by `evaluator.py`. `evaluator.py` holds the error text "scoped physical reads require the authenticated cs4 costing plan", in the screening-scope admission (near lines 1797-1821 on `sprint/dec7`); `RULES.md` section 4 gives A-S2 additive edits there, and one stated exception for this text. (2) A-S1, parts P12, P16 and P17: `nominal_report.py` (the R-101 sections of the report); `record_check.py` (`RECORD_BASE_SHA256`; item 1's pins); `plain_base.py` (`FULL_STUDY_NAME`, used in `check_run_name` and `check_folder`); `run_search.py` (the refusal text "scoped cs4 version"; the help text of `--crash-drill-after`). (3) R-S1, part P3: `completion_exec.py` (the string constants `_MEMBER_TABLE` and `_STAGE_2_TABLE` hold cs4 unit and component names; `_RECHECK_TABLE` holds none today. `RULES.md` section 4 lets R-S1 edit all three tables. R-S1 cuts the evidence column to case-free words, moves it to a bench file, or removes it: `BRIEF_R-S1_steps.md`, section 7). P-S1's first count on `sprint/int-gen-1` replaces this list, and each file in it gets an owner by Thu 20:00.

How the no-cs4 audit proves it (new: `tools/paper/audit_no_cs4.py`, P-S1). The stage `audit` writes `audit/no_cs4_audit.json` into every chain run folder. A search run folder gets its own file. `record_check` prints PASS only when both files read 0 hits for the commit of their run (3.3, step 5).

1. The import audit. It lists every module of `sketch2sim` and `tools` that the run's commands load, imports inside functions included. P-S1 chooses the method (a search of the source, or a list that each command writes at its end) and names it in the output. A bench module in the list is a hit. The audit also lists every input path of `run_case_command.json`; a path under the bench list (the first table above, or `docs/optimization/sprint/oracle2/` other than the crop image) is a hit.
2. The string audit. `tools/paper/no_cs4_tokens.txt` (new) holds two classes of tokens. Class "names": the cs4 case name, unit tags, run ids, bench paths, oracle file names. Class "values and species": cs4's component names and its distinctive numbers, which P-S1 takes from the bench files. The audit searches for each token in the code of every listed module and in every text that an agent reads (system prompts, schema texts, instruction files, `defaults.csv`, `step_defaults.csv`, `handbook_heuristics.csv`). A token in code or in an agent's text is a hit. In the new files of section 2 a token in a comment or a docstring is a hit too. In an older shared module a token in a comment or a docstring is not a hit: the output lists each such mention with file and line, and the paper prints their number. The string audit does not search the user prompts of a run: they are built from the case's own inputs. `prompt_audit.txt` (C-R) searches every logged prompt for the sheet's comparison-only values and for book citations.
3. Fields of the output: `format`, `code_commit`, `method`, `modules`, `import_hits`, `string_hits` (each: file, line, token, class, place), `comment_mentions`, `listed`, `allowed`, `hits` (a number), `token_list_sha256`, `registry_mentions`, `fork_text_mentions` (point 4).
4. Two listed classes (decided by Haochen on 2 December, about 14:25; `briefs/AMENDMENTS.md`, amendment 13). They are counted and printed; they are not hits. (a) `registry_mentions`: the mentions in the evidence fields `condition` and `result` of `hysys/hysys_com_facts.json`. Code reads the registry's kind, member, access and status; no agent reads the file. (b) `fork_text_mentions`: the mentions in the fork's own instruction and recipe files (`sketch2sim/instructions/`, which holds `hysys_template_base.py`, and `sketch2sim/RAG/`), which `RULES.md` rule 10 freezes. `KNOWLEDGE_FLOW.md`, section 5, states both numbers.

"""
"""STRUCTURE.md, section 10 ("The bench list"), copied whole from origin/sprint/dec7 at
ad08096 on 3 December 2026, about 01:45 UTC; the page last changed at 5a671df (amendment 23:
row 3 names each oracle path in full, and three new rows name `tools/bench/`,
`sketch2sim/optim/plain_base_bench.py` and `tests/optim/fixtures/fork_records/`, the outside
reviewer's R37). The first copy, of cbbfdaa, was R19's (amendment 21A, 21A.6). The chain reads
the live page; this copy tests its reading of the forms that the page uses: several paths in
one cell, a bare file name beside a path, names inside a folder after "with" or in parentheses,
an extension alone, a branch name."""


def write_structure_md_at_head(path: Path, section: str = SECTION_10_AT_HEAD) -> Path:
    """A page with section 10 as it stands at the head of sprint/dec7 (or ``section``),
    followed by a section 11."""
    return _text(path, f"# STRUCTURE.md, a copy of section 10\n\n{section}## 11 Stated limits\n\nmade up\n")


STOP_MESSAGE = "made up: 12.5 kmol/h of stream 7 is not drawn"
"""The message of a stand-in named stop: it holds numbers, which the public record never
carries (RULES.md rule 17)."""


def named_stop_line(questions: Path, code: Any) -> str:
    """One ``named_stop`` line of spec_loop_log.jsonl as B-S1's ``Log`` writes it: the stop's
    code, its message and the path of the questions file that it wrote."""
    line = {"t": 1.5, "utc": "2026-12-02T20:00:00Z", "event": "named_stop", "stop": code, "message": STOP_MESSAGE, "questions": str(questions)}
    return json.dumps(line, ensure_ascii=False) + "\n"


def b_s1_questions(stage: str, code: Any) -> str:
    """A questions file of a named stop as B-S1's ``d0_driver.write_questions`` writes it
    (format b-s1-questions-1; made-up content)."""
    record = {"format": "b-s1-questions-1", "run_id": "20261202T200000", "stage": stage, "stop": code, "message": STOP_MESSAGE, "questions": ["made up: which stream is drawn?"]}
    return json.dumps(record, indent=2) + "\n"


def b_s2_basis_questions(code: Any) -> str:
    """basis/<run_id>/questions.json of a named stop as B-S2's ``basis_agent`` writes it
    (format b-s2-basis-questions-1; made-up content)."""
    record = {
        "format": "b-s2-basis-questions-1", "run_id": "20261202T200000", "stage": "basis", "stop": code,
        "fallback_reason": None, "call_id": None, "message": STOP_MESSAGE, "problems": ["made up"],
        "questions": ["made up: which unit?"], "inputs": {},
    }
    return json.dumps(record, indent=2) + "\n"


PLANT_NUMBER = 73.25
"""The planted number of the plant (made up; brief task 5, point 2)."""
PLANT_URL = "https://made-up.example/handbook/table"


class PlantWeb:
    """A stand-in web with one page that holds the planted number; no network."""

    def __init__(self) -> None:
        self.requests: list[str] = []

    def search(self, query: str):
        self.requests.append(query)
        return [{"url": PLANT_URL, "title": "Made-up table", "snippet": "a made-up handbook page"}]

    def fetch(self, url: str):
        self.requests.append(url)
        page = f"<html><body><p>Made-up table: the made-up quantity is {PLANT_NUMBER} units.</p></body></html>"
        return page.encode("utf-8"), "text/html", url


def make_plant(folder: Path, run: str) -> dict[str, Any]:
    """One of the two stand-in open-book run folders of the plant (brief task 5, point 2).

    Both hold the page with the planted number, fetched and saved by ``web_wrapper.py``
    from :class:`PlantWeb`, and one line of ``loop/<run_id>/write_log.jsonl`` that writes
    that number. Run ``"a"``: origin ``web``, ``ref`` the page's SHA-256 (the audit must
    trace it to the page). Run ``"b"``: origin ``llm``, ``ref`` a call id (the audit must
    flag it: a number of a saved page written as the agent's own estimate). The wrapper's
    block list is made up, in its two parts (amendment 22, 22.6), beside the folder in
    ``<folder name>_block_list/``; their paths are returned (``block_general``,
    ``block_case``) for the open-book audit's ``--block-list``."""
    if run not in ("a", "b"):
        raise ValueError("run is 'a' or 'b'")
    from sketch2sim.optim import web_wrapper as ww

    folder = Path(folder)
    parts = folder.parent / f"{folder.name}_block_list"
    general = _text(parts / "general.txt", "# s2s-web-block-1 general\n# made up\nblocked.example\n")
    case = _text(parts / "case.txt", "# s2s-web-block-1 case\n# made up: no published source\nnone\n")
    wrapper = ww.WebWrapper(folder, block_general=general, block_case=case, transport=PlantWeb())
    page = wrapper.fetch(PLANT_URL, call_id="call-plant")
    _text(
        folder / "agents" / "llm_calls.jsonl",
        json.dumps({"call_id": "call-plant", "agent": "builder", "try": 1, "live": False, "accepted": True}) + "\n",
    )
    _dump(folder / "run_case_command.json", {"kind": "development", "case": "madeup", "book": "open", "web": True, "drawing_to_builder": False, "remark": None, "argv": []})
    run_id = "20261202T070000Z-plant" + run
    line = {
        "seq": 1,
        "time_utc": "2026-12-02T07:00:00.000000Z",
        "part": "round0",
        "round": 0,
        "hold": 1,
        "object_kind": "material_stream",
        "object_name": "F9",
        "member": "Temperature.SetValue",
        "access": "call",
        "value": PLANT_NUMBER,
        "unit": "C",
        "source": "web" if run == "a" else "llm",
        "ref": page.sha256 if run == "a" else "call-plant",
        "slot": "feed_temperature",
        "by": "builder",
        "call_id": "call-plant",
        "ok": True,
        "error": None,
        "read_back": PLANT_NUMBER,
        "read_back_ok": True,
    }
    _text(folder / "loop" / run_id / "write_log.jsonl", json.dumps(line) + "\n")
    _dump(folder / "loop" / run_id / "loop_result.json", {"solved": True, "book": "open", "free_rounds": "on", "inputs": {}})
    return {"run_folder": folder, "run_id": run_id, "page_sha256": page.sha256, "page_file": page.page_file, "number": PLANT_NUMBER,
            "source": line["source"], "block_general": general, "block_case": case}


# made-up deadlines per try for the stand-in pin (the chain must pass on whatever the pin says)
STAND_IN_PIN = {"basis": 600.0, "reviewer": 300.0, "*": 600.0}  # "*": the longest of the whole pin


def stand_in_pin(agents, timeout_s: float) -> dict[str, float]:
    """The harness's pin as the chain reads it (``Hooks.pin_reader``), without the harness."""
    return {agent: STAND_IN_PIN[agent] for agent in agents}


def hooks_for(run_case, plan_path: Path, table, **kwargs):
    """The chain's hooks: every child becomes this file run as a stand-in child, and the
    harness's pin is :func:`stand_in_pin` unless the test hands its own ``pin_reader``."""

    def child_command(name: str, argv: list[str]) -> list[str]:
        return [sys.executable, str(HERE), "child", name, str(plan_path), "--", *argv]

    kwargs.setdefault("pin_reader", stand_in_pin)
    return run_case.Hooks(child_command=child_command, table=table, **kwargs)


def write_plan(path: Path, run_folder: Path, stages: dict[str, dict[str, Any]], **extra: Any) -> Path:
    return _dump(path, {"run_folder": str(run_folder), "stages": stages, **extra})


def make_table():
    """A ``FakeProcessTable`` with its two dead entries, and the starts it can make."""
    from tests.optim.fake_hysys import FakeProcessTable, VirtualClock

    class StartingTable(FakeProcessTable):
        """Starts an AspenHysys.exe on request: a running entry with a start time. With
        ``listing_fails`` its listing fails; with ``kill_fails`` its kill answers False."""

        listing_fails = False
        kill_fails = False

        def start_hysys(self, pid: int, started: int | None = 1_000_000) -> None:
            from sketch2sim.optim.hysys import Entry

            self.processes[pid] = Entry(5, started)

        def listed(self) -> frozenset[int]:
            if self.listing_fails:
                from sketch2sim.optim.hysys.processes import ProcessTableError

                raise ProcessTableError("made-up listing failure")
            return super().listed()

        def kill(self, pid: int, started: int) -> bool:
            return False if self.kill_fails else super().kill(pid, started)

    return StartingTable(VirtualClock())


# --------------------------------------------------------------------------- the real children's parsers

NO_VALUE_ACTIONS = ("store_true", "store_false", "store_const", "append_const", "count", "help", "version")
KEPT_EACH_TIME = ("append", "extend", "count", "append_const")


def read_parser(source: str) -> dict[str, dict[str, dict[str, Any]]]:
    """The options of the argparse parser in a module's text, read with ``ast``; nothing of
    the module runs. ``{scope: {name: spec}}``: the scope is a subcommand's name (a variable
    bound to ``<...>.add_parser("<name>", ...)``, or such a call itself) or ``"main"``; the spec
    holds ``required``, ``choices`` (a literal or a module-level constant, else None),
    ``action`` (None when it is not a literal), ``nargs`` and ``positional``. Names added in a
    ``for`` loop over a literal tuple are read too; what cannot be read is left out."""
    tree = ast.parse(source)
    constants: dict[str, ast.expr] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            constants.update({t.id: node.value for t in node.targets if isinstance(t, ast.Name)})
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.value is not None:
            constants[node.target.id] = node.value

    def literal(node: ast.expr) -> Any:
        if isinstance(node, ast.Name) and node.id in constants:
            node = constants[node.id]
        try:
            return ast.literal_eval(node)
        except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError):
            return None

    def subcommand(node: ast.expr) -> str | None:
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "add_parser" and node.args:
            name = literal(node.args[0])
            return name if isinstance(name, str) else None
        return None

    scope_of: dict[str, str] = {}
    loops: dict[int, dict[str, list[str]]] = {}
    parser: dict[str, dict[str, dict[str, Any]]] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and subcommand(node.value) is not None:
            for target in node.targets:
                if isinstance(target, ast.Name):
                    scope_of[target.id] = subcommand(node.value)
        elif isinstance(node, ast.For) and isinstance(node.target, ast.Name):
            values = literal(node.iter)
            if isinstance(values, (list, tuple)) and all(isinstance(v, str) for v in values):
                for inner in ast.walk(node):
                    loops.setdefault(id(inner), {})[node.target.id] = list(values)
        if subcommand(node) is not None:
            parser.setdefault(subcommand(node), {})
    for node in ast.walk(tree):
        if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "add_argument"):
            continue
        owner = node.func.value
        if isinstance(owner, ast.Name):
            scope = scope_of.get(owner.id, "main")
        else:
            scope = subcommand(owner) or "main"
        names: list[str] = []
        for arg in node.args:
            if isinstance(arg, ast.Name) and arg.id in loops.get(id(node), {}):
                names += loops[id(node)][arg.id]
            elif isinstance(literal(arg), str):
                names.append(literal(arg))
        keywords = {k.arg: k.value for k in node.keywords if k.arg}
        choices = literal(keywords["choices"]) if "choices" in keywords else None
        nargs = literal(keywords["nargs"]) if "nargs" in keywords else None
        action = literal(keywords["action"]) if "action" in keywords else "store"
        required = "required" in keywords and literal(keywords["required"]) is True
        for name in names:
            positional = not name.startswith("-")
            parser.setdefault(scope, {})[name] = {
                "required": required or (positional and nargs not in ("?", "*")),
                "choices": set(choices) if isinstance(choices, (list, tuple, set, frozenset, dict)) else None,
                "action": action if isinstance(action, str) else None,
                "nargs": nargs,
                "positional": positional,
            }
    return parser


def command_problems(parser: dict[str, dict[str, dict[str, Any]]], command: list[str], leanest: list[str]) -> list[str]:
    """What the parser of :func:`read_parser` would refuse of ``command`` (a child's command line
    as the chain builds it: ``python -m <module> ...`` or ``python <script> ...``): a subcommand
    it does not have, a flag it does not take, a value outside its choices, a flag given twice
    that it keeps once, too few or too many positional arguments; and each option it requires
    that ``leanest`` (the chain's leanest command line of the same child) leaves out."""
    rest = command[3:] if command[1] == "-m" else command[2:]
    subcommands = {scope for scope in parser if scope != "main"}
    sub = None
    if subcommands:
        if not rest or rest[0] not in subcommands:
            return [f"no subcommand {rest[:1]} among {sorted(subcommands)}"]
        sub, rest = rest[0], rest[1:]
    known = {**parser.get("main", {}), **(parser.get(sub, {}) if sub else {})}
    options = {name: spec for name, spec in known.items() if not spec["positional"]}
    positionals = [spec for spec in parser.get(sub or "main", {}).values() if spec["positional"]]
    problems: list[str] = []
    given: dict[str, int] = {}
    loose = 0
    at = 0
    while at < len(rest):
        token = rest[at]
        at += 1
        if not token.startswith("--"):
            loose += 1
            continue
        given[token] = given.get(token, 0) + 1
        spec = options.get(token)
        if spec is not None and spec["action"] is not None:
            takes_value = spec["action"] not in NO_VALUE_ACTIONS
        else:
            takes_value = at < len(rest) and not rest[at].startswith("--")
        value = None
        if takes_value and at < len(rest):
            value, at = rest[at], at + 1
        if spec is None:
            if given[token] == 1:
                problems.append(f"the chain passes {token}, which the parser does not take")
        elif value is not None and spec["choices"] is not None and value not in spec["choices"]:
            problems.append(f"{token} {value}: not among the parser's choices {sorted(spec['choices'])}")
    for token, count in given.items():
        spec = options.get(token)
        if count > 1 and spec is not None and spec["action"] not in KEPT_EACH_TIME:
            problems.append(f"the chain passes {token} {count} times; the parser keeps the last only")
    required = sum(1 for spec in positionals if spec["required"])
    open_ended = any(spec["nargs"] in ("*", "+", "...") for spec in positionals)
    if loose < required or (loose > len(positionals) and not open_ended):
        problems.append(f"{loose} positional arguments; the parser takes {len(positionals)}, {required} of them required")
    lean = {token for token in leanest if token.startswith("--")}
    for name, spec in options.items():
        if spec["required"] and name.startswith("--") and name not in lean:
            problems.append(f"the parser requires {name}, which the chain's leanest command line leaves out")
    return problems


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "child":
        rest = sys.argv[4:]
        if rest and rest[0] == "--":
            rest = rest[1:]
        raise SystemExit(child(sys.argv[2], Path(sys.argv[3]), rest))
    if len(sys.argv) == 3 and sys.argv[1] == "plant":
        # python tests/optim/c_r_helpers.py plant <folder>: the two plant folders,
        # <folder>/plant_a (origin web) and <folder>/plant_b (origin llm)
        if str(ROOT) not in sys.path:
            sys.path.insert(0, str(ROOT))
        for name in ("a", "b"):
            made = make_plant(Path(sys.argv[2]) / f"plant_{name}", name)
            print(json.dumps({k: str(v) for k, v in made.items()}))
        raise SystemExit(0)
    raise SystemExit("usage: c_r_helpers.py child <child> <plan.json> -- <argv> | plant <folder>")
