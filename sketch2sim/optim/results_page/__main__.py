"""The command of the results page: ``python -m sketch2sim.optim.results_page --run RUNFOLDER``.

``--out FILE`` writes the page elsewhere than beside the run folder, never inside it. Each
outcome prints one JSON line on standard output, and none echoes what was typed or holds a
value of the run: ``{"code": "written", "page": PATH}`` (exit 0); ``{"code": "usage"}``,
with the parser's usage text on the error stream or with the rule that the arguments break
(exit 2); ``{"code": "no_page", "missing": WHAT}`` or ``{"code": "no_page", "unreadable":
WHAT}`` (exit 3), WHAT the file or the key; ``{"code": "internal"}`` or ``{"code":
"write_failed"}`` (exit 5), with the traceback on the error stream. A Ctrl+C ends with exit
130 and prints nothing; the temporary file is removed, and the page stands only where the
replace had been made.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import traceback
from pathlib import Path
from typing import Any, NoReturn

from . import build

DONE, USAGE, NO_PAGE, INTERNAL, INTERRUPTED = 0, 2, 3, 5, 130


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:  # noqa: ARG002 - the message may echo input
        try:
            sys.stderr.write(self.format_usage())
        except (OSError, ValueError):
            pass
        _print({"code": "usage"})
        raise SystemExit(USAGE)


def _print(line: dict[str, Any]) -> None:
    try:
        sys.stdout.write(json.dumps(line, ensure_ascii=True) + "\n")
        sys.stdout.flush()
    except (OSError, ValueError):  # standard output is closed: the exit code alone is the answer
        pass


def _parser() -> _Parser:
    parser = _Parser(
        prog="python -m sketch2sim.optim.results_page",
        description="Write the results page of one run: one HTML file beside the run folder.",
    )
    parser.add_argument("--run", required=True, help="the run folder (it holds level.json)")
    parser.add_argument("--out", help="the page; by default RUNFOLDER.results.html beside the run folder")
    return parser


def _usage(rule: str) -> int:
    _print({"code": "usage", "rule": rule})
    return USAGE


def write_page(page: Path, text: str) -> None:
    """Write ``text`` to ``page`` through a temporary file beside it and one replace: the page
    is whole or absent, and no temporary file is left, also after a Ctrl+C."""
    temporary: Path | None = None
    try:
        handle, name = tempfile.mkstemp(dir=page.parent, prefix="." + page.name + ".", suffix=".tmp")
        temporary = Path(name)
        with os.fdopen(handle, "wb") as stream:
            stream.write(text.encode("utf-8"))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, page)
        temporary = None
    finally:
        if temporary is not None:
            try:
                temporary.unlink()
            except OSError:
                pass


def run(args: argparse.Namespace) -> int:
    try:
        folder = Path(args.run).resolve()
        page = Path(args.out).resolve() if args.out else folder.with_name(folder.name + build.PAGE_SUFFIX)
    except (OSError, ValueError):  # a path that cannot be resolved, or a run folder without a name
        return _usage("--run or --out gives no path of a page")
    if page.is_relative_to(folder):
        return _usage("the page may not lie inside the run folder")
    if not folder.is_dir():
        _print({"code": "no_page", "missing": "the run folder"})
        return NO_PAGE
    if page.is_dir():
        return _usage("the page's path names a folder")
    if not page.parent.is_dir():
        return _usage("the page's folder does not exist")
    try:
        text = build.build_page(folder, page)
    except build.NoPage as no:
        _print({"code": "no_page", no.kind: no.what})
        return NO_PAGE
    except Exception:  # noqa: BLE001 - an error of the builder: its code word here, its traceback below
        traceback.print_exc(file=sys.stderr)
        _print({"code": "internal"})
        return INTERNAL
    try:
        write_page(page, text)
    except OSError:
        traceback.print_exc(file=sys.stderr)
        _print({"code": "write_failed"})
        return INTERNAL
    _print({"code": "written", "page": str(page)})
    return DONE


def main(argv: list[str] | None = None) -> int:
    try:
        args = _parser().parse_args(argv)
        return run(args)
    except KeyboardInterrupt:
        return INTERRUPTED


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(INTERRUPTED)
