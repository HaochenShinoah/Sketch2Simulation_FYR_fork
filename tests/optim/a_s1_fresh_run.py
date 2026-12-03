"""A-S1's driver of one stand-in launcher run in a fresh interpreter (amendment 19, 19.3, D3; the
advising session's ruling (a) of 2 Dec 2026). The tests of ``test_run_search.py`` start it as

    python -m tests.optim.a_s1_fresh_run <folder> <way>

``way``: ``bench-alone`` (a flat bench base with F2's two hand-written files, the launcher
alone), ``bench-flat`` (a flat bench base without them, the launcher alone; amendment 38,
38.2 (i)), ``bench-module`` (a flat bench base with them, through
``tools/bench/run_search_strict.py``, which loads the bench's engine and so registers the bench
costing first) or ``chain`` (a base made by the chain, the launcher alone). The launcher alone
is given to ``Case.run`` by name, as ``Case.run`` without a launcher registers the bench
costing for a bench base. It prints one JSON line: the exit, the launcher's last lines, the
strict cost modules loaded and whether a costing was registered at the start, after the set-up
and at the end, the HYSYS sessions started, whether the run folder exists after the run, whether
F2 wrote report.md, the front's report, and the modules of F2's bench report loaded at the end
(amendment 28, 28.2, item 2 (iii): the launcher imports neither). The fake backend only: no
HYSYS, no model call. Not a test file.
"""

from __future__ import annotations

import importlib
import json
import shutil
import sys
from pathlib import Path

STRICT = ("metrics_engine", "sizing", "capex_costing", "column_hydraulics")
BENCH_REPORT = ("nominal_report", "pareto_run")
FIXTURES = Path(__file__).parent / "fixtures" / "cs4_inputs"


def _state() -> dict:
    from sketch2sim.optim import metrics

    registered = (getattr(metrics, "registered_costing", None) or (lambda: None))()
    loaded = sorted(m for m in STRICT if f"sketch2sim.optim.{m}" in sys.modules)
    return {"strict_loaded": loaded, "registered": registered is not None}


def main(argv: list[str]) -> int:
    folder, way = Path(argv[0]), argv[1]
    start = _state()
    launcher = None
    if way == "bench-module":
        launcher = importlib.import_module("tools.bench.run_search_strict").run
    elif way in ("bench-alone", "bench-flat"):  # the launcher alone, as its own command starts it
        launcher = importlib.import_module("sketch2sim.optim.run_search").run
    from . import a_s1_helpers as h
    from .test_run_search import Case

    case = Case(folder, budget=10)
    if way == "chain":
        case.base = h.write_base(folder, "chain_base", stage="spec_loop")
    else:
        case.base = h.write_flat_base(folder)
        case.variables = folder / "flat_variables.json"
        case.variables.write_text(json.dumps(h.flat_variables_json(held=("T101_P",))), encoding="utf-8")
        if way != "bench-flat":
            run = case.runs / "cs4_s1_test"
            run.mkdir(parents=True)
            for name in ("design_basis.json", "modelling_register.json"):
                shutil.copyfile(FIXTURES / name, run / name)
    after_setup = _state()
    code = case.run(arm="engine", launcher=launcher)
    searches = case.runs / "cs4_s1_test" / "search"
    folders = sorted(p for p in searches.iterdir() if p.is_dir()) if searches.is_dir() else []
    summary = folders[0] / "paper_summary.json" if folders else None
    front = json.loads(summary.read_text(encoding="utf-8")).get("front") if summary and summary.is_file() else None
    print(json.dumps({
        "exit": code,
        "output": case.output[-3:],
        "start": start,
        "after_setup": after_setup,
        "end": _state(),
        "sessions": len(case.last_standin.sessions),
        "run_folder": (case.runs / "cs4_s1_test").exists(),
        "report": bool(folders) and (folders[0] / "report.md").is_file(),
        "front_report": (front or {}).get("report"),
        "bench_report_loaded": sorted(m for m in BENCH_REPORT if f"sketch2sim.optim.{m}" in sys.modules),
    }, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
