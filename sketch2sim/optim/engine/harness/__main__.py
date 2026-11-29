"""``python -m sketch2sim.optim.engine.harness single <problem> --seed K
--budget-per-variable B [--out DIR]``: one single-objective harness run (point 14).

Without ``--out`` the run writes to ``benchmarks/m2/<problem>/qlognei_b<B>/seed_<K>/`` under the
current folder. No harness run is a test.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from sketch2sim.optim.engine.harness.runner import (
    arm_folder,
    run_single_objective,
    single_objective_problems,
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m sketch2sim.optim.engine.harness")
    sub = parser.add_subparsers(dest="command", required=True)
    single = sub.add_parser("single", help="one single-objective run")
    single.add_argument("problem", choices=sorted(single_objective_problems()))
    single.add_argument("--seed", type=int, required=True)
    single.add_argument("--budget-per-variable", type=int, default=25)
    single.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)
    out = (
        args.out
        or Path("benchmarks")
        / "m2"
        / args.problem
        / arm_folder(args.budget_per_variable)
        / f"seed_{args.seed}"
    )
    summary = run_single_objective(
        args.problem, args.seed, args.budget_per_variable, out
    )
    shown = {k: v for k, v in summary.items() if k not in ("best_so_far", "acq_s")}
    print(json.dumps(shown, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
