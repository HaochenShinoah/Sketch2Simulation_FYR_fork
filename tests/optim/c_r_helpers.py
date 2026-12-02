"""Stand-ins of stream C-R's tests: the chain's children, a made-up case, a process table.

Run as a script, this file is a stand-in child of ``tools/sprint/run_case.py``:

    python tests/optim/c_r_helpers.py child <stage> <plan.json> -- <the real child's argv>

The plan (written by the test) holds ``run_folder`` and, per stage, ``exit`` (the exit
code), ``sleep_s``, ``write`` (files relative to the run folder, with their text) and
``stderr`` (text written to the error output). The child appends its stage and the real
argv it was given to ``<run folder>/children.jsonl``, so that a test can check what each
child got. Nothing here starts HYSYS, reads a test file or calls a model; the case of
:func:`make_case` is made up and belongs to no case of the sprint.

Imported by the tests (``from tests.optim import c_r_helpers``): :func:`make_case`,
:func:`load_run_case`, :func:`hooks_for` and :class:`StartingTable`, a
``FakeProcessTable`` that can start an AspenHysys.exe during a stage (extended by
subclassing, as RULES.md section 4 asks; ``fake_hysys.py`` is not edited).
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
import time
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve()
ROOT = HERE.parents[2]
RUN_CASE = ROOT / "tools" / "sprint" / "run_case.py"


# --------------------------------------------------------------------------- the child


def child(stage: str, plan_path: Path, argv: list[str]) -> int:
    plan = json.loads(Path(plan_path).read_text(encoding="utf-8"))
    folder = Path(plan["run_folder"])
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / "children.jsonl", "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps({"stage": stage, "argv": argv}) + "\n")
    step = plan.get("stages", {}).get(stage, {})
    for rel, text in (step.get("write") or {}).items():
        path = folder / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
    if step.get("stderr"):
        sys.stderr.write(step["stderr"])
        sys.stderr.flush()
    if step.get("sleep_s"):
        time.sleep(float(step["sleep_s"]))
    return int(step.get("exit", 0))


# --------------------------------------------------------------------------- helpers


def load_run_case():
    spec = importlib.util.spec_from_file_location("c_r_run_case", RUN_CASE)
    module = importlib.util.module_from_spec(spec)
    sys.modules["c_r_run_case"] = module
    spec.loader.exec_module(module)
    return module


def _sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _dump(path: Path, data: Any) -> Path:
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")
    return path


def make_case(folder: Path) -> dict[str, Path]:
    """A made-up development case: a drawing, a source sheet, an answer sheet, a
    drawing record and a workbook file. Labels and numbers are invented here."""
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
    answers = {
        "format": "s2s-answers-1",
        "case": "madeup",
        "version": 1,
        "status": "draft",
        "source_sheet_sha256": _sha(source_path),
        "property_package": {"id": "a1", "quantity": "property_package", "location": case, "value": "Package-Q", "unit": "", "source": "answer", "source_ref": "u_pkg"},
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
    drawing = {
        "format": "c-r-drawing-1",
        "case": "madeup",
        "source_sheet": {"file": "source.json", "sha256": _sha(source_path)},
        "images": {"clean": {"file": image.name, "sha256": _sha(image)}},
    }
    _dump(folder / "drawing.json", drawing)
    return {"image": image, "workbook": workbook, "answers": answers_path, "source": source_path}


def hooks_for(run_case, plan_path: Path, table, **kwargs):
    """The chain's hooks: every child becomes this file run as a stand-in child."""

    def child_command(stage: str, argv: list[str]) -> list[str]:
        return [sys.executable, str(HERE), "child", stage, str(plan_path), "--", *argv]

    return run_case.Hooks(child_command=child_command, table=table, **kwargs)


def write_plan(path: Path, run_folder: Path, stages: dict[str, dict[str, Any]]) -> Path:
    return _dump(path, {"run_folder": str(run_folder), "stages": stages})


def make_table():
    """A ``FakeProcessTable`` with its two dead entries, and the starts it can make."""
    from tests.optim.fake_hysys import FakeProcessTable, VirtualClock

    class StartingTable(FakeProcessTable):
        """Starts an AspenHysys.exe on request: a running entry with a start time."""

        def start_hysys(self, pid: int, started: int | None = 1_000_000) -> None:
            from sketch2sim.optim.hysys import Entry

            self.processes[pid] = Entry(5, started)

    return StartingTable(VirtualClock())


if __name__ == "__main__":
    if len(sys.argv) >= 4 and sys.argv[1] == "child":
        rest = sys.argv[4:]
        if rest and rest[0] == "--":
            rest = rest[1:]
        raise SystemExit(child(sys.argv[2], Path(sys.argv[3]), rest))
    raise SystemExit("usage: c_r_helpers.py child <stage> <plan.json> -- <argv>")
