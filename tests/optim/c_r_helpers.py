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
its name, the real argv it got and its ``S2S_OPTIM_LIVE_LLM`` to
``<run folder>/children.jsonl``.

Nothing here starts HYSYS, reads a test file or calls a model; the case of :func:`make_case`
is made up and belongs to no case of the sprint.

Imported by the tests (``from tests.optim import c_r_helpers``): :func:`make_case`,
:func:`load_run_case`, :func:`hooks_for`, :func:`write_plan`, :func:`make_table` (a
``FakeProcessTable`` that can start an AspenHysys.exe during a stage, extended by
subclassing as RULES.md section 4 asks; ``fake_hysys.py`` is not edited),
:func:`write_freeze_md`, :func:`freeze_sections_of` and :func:`write_structure_md`
(stand-in pages for the checks of a test and for the bench list), :func:`reseal` and
:func:`harness_record`.
"""

from __future__ import annotations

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


def child(name: str, plan_path: Path, argv: list[str]) -> int:
    plan = json.loads(Path(plan_path).read_text(encoding="utf-8"))
    folder = Path(plan["run_folder"])
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / "children.jsonl", "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps({"child": name, "argv": argv, "live_env": os.environ.get("S2S_OPTIM_LIVE_LLM")}) + "\n")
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
    flag it: a number of a saved page written as the agent's own estimate)."""
    if run not in ("a", "b"):
        raise ValueError("run is 'a' or 'b'")
    from sketch2sim.optim import web_wrapper as ww

    folder = Path(folder)
    block = folder.parent / f"{folder.name}_block_list.txt"
    block.parent.mkdir(parents=True, exist_ok=True)
    block.write_text("# made-up block list\nblocked.example\n", encoding="utf-8")
    wrapper = ww.WebWrapper(folder, block_list=block, transport=PlantWeb())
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
    return {"run_folder": folder, "run_id": run_id, "page_sha256": page.sha256, "page_file": page.page_file, "number": PLANT_NUMBER, "source": line["source"]}


def hooks_for(run_case, plan_path: Path, table, **kwargs):
    """The chain's hooks: every child becomes this file run as a stand-in child."""

    def child_command(name: str, argv: list[str]) -> list[str]:
        return [sys.executable, str(HERE), "child", name, str(plan_path), "--", *argv]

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
