"""Command line of the settings loader C0.

    python -m sketch2sim.optim.settings new my_run.xlsx
        copy the shipped template to start a workbook
    python -m sketch2sim.optim.settings check my_run.xlsx
        read and validate a workbook; write nothing
    python -m sketch2sim.optim.settings run sketch.png my_run.xlsx [--runs-root runs]
        C0 for one invocation: resolve runs/<run_name>/, refuse a changed image
        or Descriptor text, copy the workbook, freeze settings_resolved.json

Exit codes: 0 done; 2 the workbook (or a fill) was refused; 3 required rows
are blank (C1.1 fills them from M3; until then fill them in the workbook);
4 the run folder refused the invocation.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

from sketch2sim.optim.run_folder import RUNS_ROOT, RunFolderError
from sketch2sim.optim.settings.errors import BlankRequiredRows, SettingsError
from sketch2sim.optim.settings.loader import TEMPLATE_PATH, load_settings, run_c0


def main(argv: list[str] | None = None) -> int:
    # Workbook text (units such as m³, currencies such as €) must not crash the
    # report on a console or pipe whose code page lacks them (the fork's pattern).
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except Exception:  # noqa: BLE001 - a replaced or captured stream
            pass
    parser = argparse.ArgumentParser(
        prog="python -m sketch2sim.optim.settings", description=__doc__.split("\n")[0]
    )
    sub = parser.add_subparsers(dest="command", required=True)
    new = sub.add_parser("new", help="copy the shipped template")
    new.add_argument("dest", type=Path)
    check = sub.add_parser("check", help="read and validate a workbook; write nothing")
    check.add_argument("workbook", type=Path)
    run = sub.add_parser("run", help="C0 for one invocation")
    run.add_argument("image", type=Path)
    run.add_argument("workbook", type=Path)
    run.add_argument("--runs-root", type=Path, default=RUNS_ROOT)
    args = parser.parse_args(argv)

    try:
        if args.command == "new":
            if args.dest.exists():
                print(f"{args.dest} exists; choose another name", file=sys.stderr)
                return 2
            args.dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(TEMPLATE_PATH, args.dest)
            print(
                f"Copied the template to {args.dest}; fill the run sheet (run_name first)."
            )
            return 0
        if args.command == "check":
            loaded = load_settings(args.workbook)
            print(f"{args.workbook}: accepted (run_name {loaded.run_name!r}).")
            if loaded.blank_required:
                print(
                    "Blank required rows (for C1.1): "
                    + ", ".join(loaded.blank_required)
                )
            if loaded.data["basis_flags"]:
                print(
                    "Prices dated outside the cost year: "
                    + ", ".join(loaded.data["basis_flags"])
                )
            if loaded.left_out:
                print(
                    "Rows of other regions, not used by this run: "
                    + "; ".join(loaded.left_out)
                )
            return 0
        run_c0(args.image, args.workbook, args.runs_root)
        return 0
    except SettingsError as exc:
        print(exc, file=sys.stderr)
        return 2
    except BlankRequiredRows as exc:
        print(exc, file=sys.stderr)
        return 3
    except RunFolderError as exc:
        print(exc, file=sys.stderr)
        return 4


if __name__ == "__main__":
    sys.exit(main())
