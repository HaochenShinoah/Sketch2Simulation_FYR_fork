"""The command line of the converter: ``python -m sketch2sim.optim.case_sheet COMMAND``.

Each problem is printed as one JSON line on standard output. A usage error prints the
fixed usage text and the line ``{"code": "usage"}`` (exit 2), and never echoes what was
typed. No command prints a traceback: an error of the converter itself prints the line
``{"code": "internal"}`` and ends with exit 5.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import warnings
from typing import Any, NoReturn

USAGE, INTERNAL, INTERRUPTED = 2, 5, 130


class _Parser(argparse.ArgumentParser):
    subcommands: dict[str, argparse.ArgumentParser]
    """The parsers of the commands whose rule of flags the parser alone cannot state."""

    def error(self, message: str) -> NoReturn:  # noqa: ARG002 - the message may echo input
        try:
            sys.stderr.write(self.format_usage())
            _print({"code": "usage"})
            sys.stdout.flush()
        except (OSError, ValueError):
            _silence_stdout()
        raise SystemExit(USAGE)


def _print(line: dict[str, Any]) -> None:
    sys.stdout.write(json.dumps(line, ensure_ascii=True) + "\n")


def _parser() -> _Parser:
    parser = _Parser(prog="python -m sketch2sim.optim.case_sheet",
                     description="The case workbook, the source workbook and their converter.")
    commands = parser.add_subparsers(dest="command", required=True, parser_class=_Parser)
    new = commands.add_parser("new", help="write the empty workbook")
    new.add_argument("dest")
    check = commands.add_parser("check", help="read and check a workbook; write nothing")
    check.add_argument("workbook")
    to_json = commands.add_parser("to-json", help="write the JSON files and the record")
    to_json.add_argument("workbook")
    to_json.add_argument("--out", required=True)
    to_json.add_argument("--source-sheet", dest="source_sheet")
    from_json = commands.add_parser("from-json", help="write the workbook that holds the files")
    from_json.add_argument("--answers", required=True)
    from_json.add_argument("--reactions")
    from_json.add_argument("--record")
    from_json.add_argument("--empty-pin", dest="empty_pin", action="store_true",
                           help="leave the cell source_sheet_sha256 empty, for to-json to fill")
    from_json.add_argument("dest")
    roundtrip = commands.add_parser("roundtrip", help="from-json then to-json, in memory")
    roundtrip.add_argument("--answers", required=True)
    roundtrip.add_argument("--reactions")
    compare = commands.add_parser("compare", help="a workbook's content against the files")
    compare.add_argument("--workbook", required=True)
    compare.add_argument("--answers", required=True)
    compare.add_argument("--reactions")
    compare.add_argument("--empty-pin", dest="empty_pin", action="store_true",
                         help="the workbook's cell source_sheet_sha256 is empty: leave the key out")
    case_to_json = commands.add_parser("case-to-json", help="a whole case's JSON files from its workbooks")
    case_to_json.add_argument("--case-workbook", dest="case_workbook", required=True)
    case_to_json.add_argument("--out", required=True)
    case_to_json.add_argument("--source-sheet", dest="source_sheet",
                              help="the source stays JSON; not with --source-workbook")
    case_to_json.add_argument("--source-workbook", dest="source_workbook",
                              help="the source workbook; needs --image")
    case_to_json.add_argument("--image", help="the drawing's image; only with --source-workbook")
    commands.add_parser("self-check", help="the converter's own check, in memory")
    source_new = commands.add_parser("source-new", help="write the empty source workbook")
    source_new.add_argument("dest")
    source_from_json = commands.add_parser("source-from-json", help="write the source workbook that holds the files")
    source_from_json.add_argument("--source", required=True)
    source_from_json.add_argument("--drawing", required=True)
    source_from_json.add_argument("--image-file", dest="image_file",
                                  help="the text of the cell image_file, in place of the drawing record's")
    source_from_json.add_argument("dest")
    source_compare = commands.add_parser("source-compare", help="a source workbook's content against the files")
    source_compare.add_argument("--workbook", required=True)
    source_compare.add_argument("--source", required=True)
    source_compare.add_argument("--drawing")
    parser.subcommands = {"case-to-json": case_to_json}
    return parser


def _one_way(args: argparse.Namespace) -> bool:
    """``case-to-json`` takes either ``--source-sheet``, or ``--source-workbook`` with
    ``--image`` (amendment 227, 227.3 item 3; amendment 228, 228.3 item 4)."""
    sheet, book, image = (getattr(args, name) is not None for name in ("source_sheet", "source_workbook", "image"))
    return (sheet and not book and not image) or (book and image and not sheet)


def _run(args: argparse.Namespace) -> tuple[int, list[dict[str, str]]]:
    from . import catalogue as cat
    from . import commands

    if args.command == "new":
        return commands.run_new(args.dest)
    if args.command == "source-new":
        return commands.run_new(args.dest, cat.SOURCE_SHEETS)
    if args.command == "check":
        return commands.run_check(args.workbook)
    if args.command == "to-json":
        return commands.run_to_json(args.workbook, args.out, args.source_sheet)
    if args.command == "case-to-json":
        return commands.run_case_to_json(args.case_workbook, args.out, args.source_sheet, args.source_workbook,
                                         args.image)
    if args.command == "source-from-json":
        return commands.run_source_from_json(args.source, args.drawing, args.dest, args.image_file)
    if args.command == "source-compare":
        return commands.run_source_compare(args.workbook, args.source, args.drawing)
    if args.command == "from-json":
        return commands.run_from_json(args.answers, args.reactions, args.dest, args.record, args.empty_pin)
    if args.command == "roundtrip":
        return commands.run_roundtrip(args.answers, args.reactions)
    if args.command == "compare":
        return commands.run_compare(args.workbook, args.answers, args.reactions, args.empty_pin)
    from . import selfcheck

    return selfcheck.run()


def _silence_stdout() -> None:
    # standard output is closed: send what is left to the null device, so that the
    # interpreter's last flush prints nothing either
    try:
        target = sys.stdout.fileno()
        null = os.open(os.devnull, os.O_WRONLY)
        try:
            os.dup2(null, target)
        finally:
            os.close(null)
    except (OSError, ValueError):
        pass


def main(argv: list[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    if args.command == "case-to-json" and not _one_way(args):
        parser.subcommands["case-to-json"].error("")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            code, lines = _run(args)
    except KeyboardInterrupt:
        return INTERRUPTED
    except Exception:  # noqa: BLE001 - an error of the converter is named, never shown
        code, lines = INTERNAL, [{"code": "internal"}]
    try:
        for line in lines:
            _print(line)
        sys.stdout.flush()
    except (OSError, ValueError):
        # the exit code alone is the answer
        _silence_stdout()
    return code


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(INTERRUPTED)
