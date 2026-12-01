"""CLI for the registered analytical harness arms.

The legacy single command keeps its historical path and scalar method. New
standalone COBYQA and VehicleSafety commands require an explicit output folder.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from sketch2sim.optim.engine.harness.backbone_arms import (
    SCALAR_LEVELS,
    VEHICLE_LEVELS,
    run_scalar_cobyqa,
    run_vehicle_backbone,
)
from sketch2sim.optim.engine.harness.runner import (
    arm_folder,
    run_single_objective,
    single_objective_problems,
)
from sketch2sim.optim.engine.harness.vehicle_sequence import SEEDS, run_vehicle_sequence


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m sketch2sim.optim.engine.harness")
    sub = parser.add_subparsers(dest="command", required=True)
    problems = sorted(single_objective_problems())
    single = sub.add_parser("single", help="one single-objective qLogNEI run")
    single.add_argument("problem", choices=problems)
    single.add_argument("--seed", type=int, required=True)
    single.add_argument("--budget-per-variable", type=int, default=25)
    single.add_argument("--out", type=Path, default=None)
    scalar = sub.add_parser("cobyqa", help="one standalone scalar COBYQA subproblem")
    scalar.add_argument("problem", choices=problems)
    scalar.add_argument("--level", choices=SCALAR_LEVELS, required=True)
    scalar.add_argument("--seed", type=int, required=True)
    scalar.add_argument("--out", type=Path, required=True)
    vehicle = sub.add_parser(
        "vehicle-backbone", help="VehicleSafety phases 0 to 2, without densification"
    )
    vehicle.add_argument(
        "--calls-per-subproblem", type=int, choices=VEHICLE_LEVELS, required=True
    )
    vehicle.add_argument("--seed", type=int, required=True)
    vehicle.add_argument("--out", type=Path, required=True)
    sequence = sub.add_parser(
        "vehicle-sequence",
        help="one four-phase VehicleSafety run at a 400-evaluation ceiling",
    )
    sequence.add_argument(
        "--calls-per-subproblem", type=int, choices=VEHICLE_LEVELS, required=True
    )
    sequence.add_argument("--seed", type=int, choices=SEEDS, required=True)
    sequence.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    completed = True
    if args.command == "single":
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
    elif args.command == "cobyqa":
        _, summary, _ = run_scalar_cobyqa(
            args.problem, seed=args.seed, level=args.level, out=args.out
        )
        completed = summary["completed_subproblem"]
    elif args.command == "vehicle-backbone":
        _, summary, _ = run_vehicle_backbone(
            seed=args.seed, calls_per_subproblem=args.calls_per_subproblem, out=args.out
        )
        completed = summary["phase_2_completed"]
    else:
        _, summary, _ = run_vehicle_sequence(
            seed=args.seed, calls_per_subproblem=args.calls_per_subproblem, out=args.out
        )
        completed = summary["stop_rule"] is not None
    shown = {
        k: v
        for k, v in summary.items()
        if k not in ("best_so_far", "acq_s", "acquisition", "trajectory")
    }
    print(json.dumps(shown, indent=1))
    return 0 if completed else 1


if __name__ == "__main__":
    sys.exit(main())
