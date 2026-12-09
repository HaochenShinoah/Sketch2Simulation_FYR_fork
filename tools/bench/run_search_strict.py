from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from sketch2sim.optim import metrics_engine, run_search
from sketch2sim.optim import pareto_run
from sketch2sim.optim import plain_base as pb

FULL_STUDY_NAME = "cs4_full_study"


def full_study_refusal(base: Any, run_folder: Any) -> tuple[int, str] | None:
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
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, Mapping) else {}


def strict_engine(settings: Mapping[str, Any], plan: Any, base: Any) -> Any:
    del plan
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
ENGINES: tuple[str, ...] = ("screening", "strict")


def run(*, bench_engine: str = "screening", **launcher: Any) -> int:
    if bench_engine not in ENGINES:
        raise ValueError(f"--bench-engine is one of {', '.join(ENGINES)}, not {bench_engine!r}")
    refusal = full_study_refusal(launcher.get("base"), launcher.get("run_folder"))
    if refusal is not None:
        code, reason = refusal
        launcher.get("echo", print)(f"refused: {reason}")
        return code
    if bench_engine == "strict":
        launcher.update(make_engine=strict_engine, costing="injected")
    launcher.setdefault("finish_bench", pareto_run.finish_nominal_search)
    return run_search.run(**launcher)


def main(argv: Sequence[str] | None = None) -> int:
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
