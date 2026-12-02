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
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Mapping, Sequence
from typing import Any

from sketch2sim.optim import metrics_engine, run_search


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
    launcher's own (or the one the caller gives), or ``strict``."""
    if bench_engine not in ENGINES:
        raise ValueError(f"--bench-engine is one of {', '.join(ENGINES)}, not {bench_engine!r}")
    if bench_engine == "strict":
        launcher.update(make_engine=strict_engine, costing="injected")
    return run_search.run(**launcher)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--bench-engine", choices=ENGINES, default="screening")
    known, rest = parser.parse_known_args(argv)
    make = strict_engine if known.bench_engine == "strict" else None
    return run_search.main(rest, make_engine=make, prog=f"{PROG} --bench-engine {known.bench_engine}")


if __name__ == "__main__":
    sys.exit(main())
