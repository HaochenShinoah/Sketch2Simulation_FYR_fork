"""A bench run of the search launcher (amendment 19, 19.3, D3, and the advising session's
ruling (a) of 2 Dec 2026; sprint stream A-S1).

``run_search`` imports no strict cost module, and E1's search label depends on the costing
registered in the process when it reads it. A bench run, whose F2 writes its report from
the two hand-written files and so loads the bench costing, therefore runs through this
module: it loads the bench's ``metrics_engine`` first, which registers the bench costing,
so that the search keeps one label from its start to F2 (the launcher alone refuses such a
run folder, exit 2). ``--bench-engine screening`` (the default) prices with the launcher's
screening engine; ``--bench-engine strict`` with the strict engine of before the sprint,
over the bench's own costing plan (the run's costing is then recorded as ``injected``). A
bench tool, never a chain step:

    python -m tools.bench.run_search_strict [--bench-engine screening|strict] <the launcher's arguments>

Every other argument is the launcher's (``python -m sketch2sim.optim.run_search --help``).

The launcher imports neither module of F2's bench report (amendment 28, 28.2, item 2 (iii)):
this module hands it F1 and F2 of a bench base, ``pareto_run.finish_nominal_search``, which
writes the bench report from the two hand-written files (the launcher refuses a bench base
without them, exit 2). A base made by the chain takes the chain module's copy of F1 and the
chain report whichever module starts the launcher.

The bench's metrics engine takes its full-study engine on one run name,
:data:`FULL_STUDY_NAME`, and no bench run of the launcher uses it: before it calls the
launcher, this module refuses that name in its four places (:func:`full_study_refusal`).
The name and these refusals moved here from ``plain_base.py`` (amendment 28, 28.2, item 1),
so that the chain's modules hold no such name.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from sketch2sim.optim import metrics_engine, run_search
from sketch2sim.optim import pareto_run  # F1 and F2 of a bench base, handed to the launcher
from sketch2sim.optim import plain_base as pb

FULL_STUDY_NAME = "cs4_full_study"
"""The run name on which the bench's metrics engine takes its full-study engine
(``metrics_engine.full_study_selected``); refused by :func:`full_study_refusal`."""


def full_study_refusal(base: Any, run_folder: Any) -> tuple[int, str] | None:
    """The launcher's exit code and the reason when :data:`FULL_STUDY_NAME` stands in one
    of its four places, else None: in the plain base folder ``base``, the folder's name,
    the index's ``case_name`` and the D0 record's ``run_name`` (exit 7, the launcher's code
    for a refused base); then the name of ``run_folder``, which the launcher takes as the
    run name (exit 4, its code for a refused run folder). A base file that does not read as
    a JSON object is left to the launcher's own check of the base; a None is not looked at."""
    problems: list[str] = []
    if base is not None:
        folder = Path(base)
        if folder.name == FULL_STUDY_NAME:
            problems.append(f"the folder is named {FULL_STUDY_NAME!r}")
        for name, key in ((pb.INDEX, "case_name"), (pb.FILES["d0_record"], "run_name")):
            if _json_object(folder / name).get(key) == FULL_STUDY_NAME:
                problems.append(f"{name}: {key} is {FULL_STUDY_NAME!r}")
    if problems:
        return run_search.EXIT_BASE, "plain base: " + "; ".join(problems)
    if run_folder is not None and Path(run_folder).name == FULL_STUDY_NAME:
        return run_search.EXIT_RUN_FOLDER, (
            f"the run folder's name is {FULL_STUDY_NAME!r}, which switches the metrics engine "
            "to the full-study engine (metrics_engine.full_study_selected): choose another name"
        )
    return None


def _json_object(path: Path) -> Mapping[str, Any]:
    """The JSON object in ``path``; an empty one where the file is missing or holds none."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, Mapping) else {}


def strict_engine(settings: Mapping[str, Any], plan: Any, base: Any) -> Any:
    """The strict engine of a base: the bench's own plan from the base's manifest (the
    launcher's plan, the chain's, holds no costing binding), then ``MetricsEngine`` with the
    strict cost table of the frozen settings."""
    del plan  # the chain's plan; the strict engine takes the bench's
    gate = base.gate_inputs
    bench_plan = metrics_engine.plan_from_manifest(
        base.manifest,
        product=gate.product.component,
        components=gate.component_order,
        molecular_weights=gate.molecular_weights,
        feeds=base.feed_materials,
        credited_streams=base.credited_stream_ids,
    )
    return metrics_engine.MetricsEngine(settings=settings, plan=bench_plan)


PROG = "python -m tools.bench.run_search_strict"
"""This module's command, which the run manifest records with the engine chosen."""
ENGINES: tuple[str, ...] = ("screening", "strict")


def run(*, bench_engine: str = "screening", **launcher: Any) -> int:
    """``run_search.run`` as a bench run: the bench costing is registered (this module
    loaded the bench's engine), and the engine is the bench's choice: ``screening``, the
    launcher's own (or the one the caller gives), or ``strict``. A run that
    :func:`full_study_refusal` refuses prints ``refused: <the reason>`` through the
    launcher's ``echo`` and returns its exit code, and the launcher is not called."""
    if bench_engine not in ENGINES:
        raise ValueError(f"--bench-engine is one of {', '.join(ENGINES)}, not {bench_engine!r}")
    refusal = full_study_refusal(launcher.get("base"), launcher.get("run_folder"))
    if refusal is not None:
        code, reason = refusal
        launcher.get("echo", print)(f"refused: {reason}")
        return code
    if bench_engine == "strict":
        launcher.update(make_engine=strict_engine, costing="injected")
    # F1 and F2 of a bench base, which the launcher no longer imports (amendment 28, 28.2,
    # item 2 (iii)); a caller's own finish_bench is kept
    launcher.setdefault("finish_bench", pareto_run.finish_nominal_search)
    return run_search.run(**launcher)


def main(argv: Sequence[str] | None = None) -> int:
    """The command line: ``--bench-engine``, then the launcher's arguments, read with the
    launcher's own parser (a command it refuses exits there, as in the launcher). A command
    that :func:`full_study_refusal` refuses prints ``refused: <the reason>`` and returns its
    exit code, and the launcher is not called."""
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--bench-engine", choices=ENGINES, default="screening")
    known, rest = parser.parse_known_args(argv)
    prog = f"{PROG} --bench-engine {known.bench_engine}"
    args = run_search.command_parser(prog).parse_args(rest)
    refusal = full_study_refusal(args.base, args.run_folder)
    if refusal is not None:
        code, reason = refusal
        print(f"refused: {reason}")
        return code
    make = strict_engine if known.bench_engine == "strict" else None
    return run_search.main(rest, make_engine=make, finish_bench=pareto_run.finish_nominal_search, prog=prog)


if __name__ == "__main__":
    sys.exit(main())
