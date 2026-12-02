"""A bench run of the search launcher with the strict engine of before the sprint
(amendment 19, 19.3, D3; sprint stream A-S1).

``run_search`` no longer offers ``--costing strict`` and imports no strict cost module. A
bench run that needs the strict engine runs through this module: it loads the bench's
``metrics_engine`` (with its strict cost table and its costing plan) and gives the launcher
that engine; the run records its costing as ``injected``. A bench tool, never a chain step:

    python -m tools.bench.run_search_strict <the launcher's arguments>

Every argument is the launcher's (``python -m sketch2sim.optim.run_search --help``), with no
``--costing``.
"""

from __future__ import annotations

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
"""This module's command, which the run manifest records."""


def main(argv: Sequence[str] | None = None) -> int:
    return run_search.main(argv, make_engine=strict_engine, prog=PROG)


if __name__ == "__main__":
    sys.exit(main())
