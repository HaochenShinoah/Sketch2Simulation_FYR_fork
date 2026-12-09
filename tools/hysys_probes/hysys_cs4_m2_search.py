"""Prepare the fixed-purpose cs4 M2 search gate. Native dispatch awaits Haochen."""

import sys
from pathlib import Path


def main(argv=None, *, standin=None):
    if not __package__:
        project = str(Path(__file__).resolve().parents[2])
        if project not in sys.path:
            sys.path.insert(0, project)
    from sketch2sim.optim.m2_driver import command

    return command("search", argv, standin=standin)


if __name__ == "__main__":
    raise SystemExit(main())
