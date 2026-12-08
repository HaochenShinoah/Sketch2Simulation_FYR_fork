"""The command of the results page: ``python -m sketch2sim.optim.results_page --run RUNFOLDER``.

The page of the run folder is ``NAME.results.html`` beside it, NAME and its folder taken from
the absolute path of ``--run`` without following a link. ``--out FILE`` writes the page
elsewhere, never inside the run folder. Each outcome prints one JSON line on standard output,
and none echoes what was typed or holds a value of the run: ``{"code": "written", "page":
PATH}`` (exit 0); ``{"code": "usage"}``, with the parser's usage text on the error stream, or
with the rule that the arguments break (exit 2; ``-h`` is no option and gives this too, and
so does a run folder without a name, the root of a drive); ``{"code": "no_page", "missing":
WHAT}`` or ``{"code": "no_page", "unreadable": WHAT}`` (exit 3), WHAT the file or the key;
``{"code": "internal"}`` (an error of the builder or of the command, among them a template
file that is not there) or ``{"code": "write_failed"}`` (the page cannot be written, also
where a folder stands at its place) (exit 5), with the traceback on the error stream. Where
standard output cannot be written, the exit code alone is the answer.

The page is written as UTF-8 through a temporary file beside it, the page's name with the
ending ``.tmp`` (a fixed name: one that a stopped build left is replaced by the next build),
and one replace, so that a page is whole or absent. A Ctrl+C ends with exit 130 and prints
nothing, and the temporary file is removed: where the Ctrl+C came before the replace, the
page's place is as it was (an older page stays whole); where it came after the replace, the
new page stands.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import traceback
from pathlib import Path
from typing import Any, NoReturn

from . import build

DONE, USAGE, NO_PAGE, INTERNAL, INTERRUPTED = 0, 2, 3, 5, 130
TEMPORARY = ".tmp"
"""The ending of the temporary file beside the page: ``NAME.results.html.tmp``."""


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:  # noqa: ARG002 - the message may echo input
        try:
            sys.stderr.write(self.format_usage())
        except (OSError, ValueError):
            pass
        _print({"code": "usage"})
        raise SystemExit(USAGE)


def _silence_stdout() -> None:
    # standard output cannot be written: send what is left to the null device, so that the
    # interpreter's last flush fails neither and the exit code stays (as the converter does)
    try:
        target = sys.stdout.fileno()
        null = os.open(os.devnull, os.O_WRONLY)
        try:
            os.dup2(null, target)
        finally:
            os.close(null)
    except (OSError, ValueError):
        pass


def _print(line: dict[str, Any]) -> None:
    try:
        sys.stdout.write(json.dumps(line, ensure_ascii=True) + "\n")
        sys.stdout.flush()
    except (OSError, ValueError):  # the exit code alone is the answer
        _silence_stdout()


def _traceback() -> None:
    try:
        traceback.print_exc(file=sys.stderr)
    except (OSError, ValueError):
        pass


def _parser() -> _Parser:
    parser = _Parser(
        prog="python -m sketch2sim.optim.results_page",
        description="Write the results page of one run: one HTML file beside the run folder.",
        add_help=False,
    )
    parser.add_argument("--run", required=True, help="the run folder (it holds level.json)")
    parser.add_argument("--out", help="the page; by default RUNFOLDER.results.html beside the run folder")
    return parser


def _usage(rule: str) -> int:
    _print({"code": "usage", "rule": rule})
    return USAGE


def write_page(page: Path, text: str) -> None:
    """Write ``text`` as UTF-8 to ``page`` through the temporary file beside it and one replace.
    A file of the temporary name that a stopped build left is removed and made anew, never
    followed where it is a link; the temporary file is gone afterwards, also where the write
    fails or a Ctrl+C stops it."""
    data = text.encode("utf-8")
    temporary = page.with_name(page.name + TEMPORARY)
    replaced = False
    try:
        try:
            temporary.unlink()
        except FileNotFoundError:
            pass
        with open(temporary, "xb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, page)
        replaced = True
    finally:
        if not replaced:
            try:
                temporary.unlink()
            except OSError:
                pass


def run(args: argparse.Namespace) -> int:
    # the run folder's name and parent come from its absolute path, not from a resolve that
    # follows a link: a run folder that is a link or a junction keeps its page beside it under
    # its own name; the check that the page lies outside it looks at both forms
    try:
        folder = Path(os.path.abspath(args.run))
        if not folder.name:  # the root of a drive
            return _usage("the run folder has no name")
        page = Path(os.path.abspath(args.out)) if args.out else folder.with_name(folder.name + build.PAGE_SUFFIX)
        inside = page.is_relative_to(folder) or page.resolve().is_relative_to(folder.resolve())
    except (OSError, ValueError):  # a path that cannot be made absolute or resolved
        return _usage("--run or --out gives no path of a page")
    if inside:
        return _usage("the page may not lie inside the run folder")
    if not folder.is_dir():
        _print({"code": "no_page", "missing": "the run folder"})
        return NO_PAGE
    if not page.parent.is_dir():
        return _usage("the page's folder does not exist")
    try:
        text = build.build_page(folder, page)
    except build.NoPage as no:
        _print({"code": "no_page", no.kind: no.what})
        return NO_PAGE
    except Exception:  # noqa: BLE001 - an error of the builder: its code word here, its traceback below
        _traceback()
        _print({"code": "internal"})
        return INTERNAL
    try:
        write_page(page, text)
    except Exception:  # noqa: BLE001 - the page cannot be written there, also where a folder stands
        _traceback()
        _print({"code": "write_failed"})
        return INTERNAL
    _print({"code": "written", "page": str(page)})
    return DONE


def main(argv: list[str] | None = None) -> int:
    try:
        return run(_parser().parse_args(argv))
    except KeyboardInterrupt:
        return INTERRUPTED
    except Exception:  # noqa: BLE001 - any other error of the command: its code word, its traceback
        _traceback()
        _print({"code": "internal"})
        return INTERNAL


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(INTERRUPTED)
