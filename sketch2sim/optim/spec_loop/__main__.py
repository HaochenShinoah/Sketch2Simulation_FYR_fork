"""The spec loop's command: a new case from its drawing towards a converged base case.

    python -m sketch2sim.optim.spec_loop --case <label> --image <png> --answers <json>
        --settings <workbook> --run-folder <folder> --marker <file> --deadline-min <n>
        [--stage fork|d0|loop|all] [--fake]

Brief B-S1, step 9, with amendment 4, items 3 and 9. The run folder holds ``fork/``
(the fork's build), ``d0/`` (D0's completed case and record), later ``loop/`` and
``base/``. Every invocation appends its line to ``command.jsonl`` (arguments, commit,
input hashes) and its events to ``spec_loop_log.jsonl``. Stages built so far:

- ``fork``: the fork's pipeline (``python -m sketch2sim.pipeline``) builds the drawing
  into ``fork/outputs`` and ``fork/logs``. The pipeline starts HYSYS itself, so the
  command takes a process census before (decision 16: it goes on only when no HYSYS
  runs) and after; a new AspenHysys.exe left behind is recorded in
  ``fork/hysys_left.json`` and never ended by this command (exit 9: ask Haochen). The
  pipeline makes paid model calls and needs the key file: run it only on Haochen's word.
- ``d0``: D0 completes the fork's build (:mod:`.d0_driver`); a named stop writes
  ``questions.json``.
- ``loop``: not built yet (steps 5 to 8); ``all`` runs ``fork`` and ``d0`` and says so.

The light gate around a stage that starts HYSYS: no other ``HYSYS_IN_USE_*.md`` in the
marker's folder, the protected oracle cases' SHA-256 before and after (hashed, never
opened), the marker written and removed. ``--fake`` runs the stages on a stand-in and is
accepted only when a test hands the command its stand-in (``main(argv, hooks=...)``).

Exit codes: 0 done; 2 refused before any stage; 3 HYSYS start refused; 4 a session
error or deadline; 5 a protected hash changed; 6 a named stop of the driver
(``questions.json``); 7 D0's stop (b) (``questions.json`` and ``report.md``); 8 D0's
error exit; 9 a HYSYS process left behind by the fork's pipeline; 10 the stage is not
built yet.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import subprocess
import sys
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..completion import CompletionError
from ..completion_run import D0Timeouts, load_ir
from ..hysys import (
    HysysSession,
    SessionError,
    StartRefused,
    WindowsProcessTable,
    census,
)
from ..run_folder import RunFolder, new_run_id
from . import answers as answer_sheet
from . import d0_driver

PROTECTED = {
    "probe11_cs4_oracle.hsc": "e53fc107678c3ff87753acf06b2b65ff5dd0d1a6f9244fba43337fb9245b2b60",
    "probe16_cs4_oracle.hsc": "9d5ee289261abe28edbc5327f8cddb3e477fe4bc6bd982b27445c8744636d048",
}
"""RULES.md section 5: the protected oracle cases, hashed before and after every HYSYS stage."""

D0_TIMEOUTS = {
    "open_s": 120.0,
    "read_s": 120.0,
    "change_s": 120.0,
    "basis_release_s": 330.0,
    "structure_s": 120.0,
    "structure_release_s": 330.0,
    "tags_s": 120.0,
    "column_s": 330.0,
    "specs_s": 330.0,
    "save_s": 120.0,
    "save_wait_s": 30.0,
    "close_s": 120.0,
}
"""D0's step bounds, those of run 2 on cs4 (``tools/hysys_probes/hysys_cs4_run2_d0.py``,
``TIMEOUTS``), which D0 met on HYSYS; operational limits, not handbook values."""
START_AND_QUIT_S = 300.0 + 120.0
"""The session's start timeout and a quit, added to D0's bounds for the wall check."""

STAGES = ("fork", "d0", "loop", "all")
EXIT = {
    "ok": 0,
    "refused": 2,
    "start_refused": 3,
    "session": 4,
    "hash_after": 5,
    "named_stop": 6,
    "stop_b": 7,
    "d0_error": 8,
    "hysys_left": 9,
    "not_built": 10,
}
SCRIPT_NAME = d0_driver.SCRIPT_NAME
_CASE_LABEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}")


class Refused(RuntimeError):
    """The command refuses before any stage."""


@dataclass
class Hooks:
    """What a stand-in test hands the command for ``--fake``."""

    fork_build: Callable[[RunFolder, Path, Callable[[str, dict], None]], None]
    session_factory: Callable[[Callable[[str, dict], None]], HysysSession]
    process_table: Any
    protected_dir: Path
    protected: Mapping[str, str] = field(default_factory=lambda: dict(PROTECTED))
    timeouts: Mapping[str, float] | None = None


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def git_commit(root: Path) -> str | None:
    try:
        return subprocess.run(
            ["git", "-C", str(root), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            timeout=30,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None


def main_checkout(root: Path) -> Path:
    try:
        out = subprocess.run(
            [
                "git",
                "-C",
                str(root),
                "rev-parse",
                "--path-format=absolute",
                "--git-common-dir",
            ],
            capture_output=True,
            text=True,
            timeout=30,
            check=True,
        ).stdout.strip()
        return Path(out).resolve().parent
    except (OSError, subprocess.SubprocessError):
        return root


class Log:
    """``spec_loop_log.jsonl`` of the run folder: one JSON line per event."""

    def __init__(self, path: Path, clock: Callable[[], float] = time.monotonic):
        self.path, self.clock, self.t0 = path, clock, clock()
        path.parent.mkdir(parents=True, exist_ok=True)

    def __call__(self, event: str, record: Mapping[str, Any] | None = None) -> None:
        line = {"t": round(self.clock() - self.t0, 3), "utc": utc(), "event": event}
        line.update(json.loads(json.dumps(dict(record or {}), default=str)))
        with open(self.path, "a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(line, ensure_ascii=False) + "\n")


# -- the light gate -----------------------------------------------------------------------------


def protected_hashes(
    folder: Path, expected: Mapping[str, str]
) -> dict[str, str | None]:
    return {
        n: (sha256_file(folder / n) if (folder / n).is_file() else None)
        for n in expected
    }


class Gate:
    """The marker and the protected hashes around a stage that starts HYSYS."""

    def __init__(
        self,
        marker: Path,
        protected_dir: Path,
        protected: Mapping[str, str],
        log: Log,
        text: str,
    ):
        self.marker, self.protected_dir, self.protected, self.log, self.text = (
            marker,
            protected_dir,
            protected,
            log,
            text,
        )
        self.before: dict[str, str | None] = {}
        self.written = False

    def __enter__(self) -> Gate:
        others = (
            sorted(p.name for p in self.marker.parent.glob("HYSYS_IN_USE_*.md"))
            if self.marker.parent.is_dir()
            else []
        )
        if others:
            raise Refused(
                f"another HYSYS marker is present in {self.marker.parent}: {others}"
            )
        self.before = protected_hashes(self.protected_dir, self.protected)
        self.log("protected_before", {"sha256": self.before})
        wrong = [n for n, h in self.before.items() if h != self.protected[n]]
        if wrong:
            raise Refused(f"a protected case's hash differs or it is missing: {wrong}")
        self.marker.parent.mkdir(parents=True, exist_ok=True)
        self.marker.write_text(self.text, encoding="utf-8")
        self.written = True
        self.log("marker_written", {"path": str(self.marker)})
        return self

    def __exit__(self, *exc: object) -> None:
        after = protected_hashes(self.protected_dir, self.protected)
        self.changed = after != self.before
        self.log("protected_after", {"sha256": after, "equal": not self.changed})
        if self.written:
            self.marker.unlink(missing_ok=True)
            self.log("marker_removed", {"path": str(self.marker)})


# -- the stages ---------------------------------------------------------------------------------


def find_build_case(folder: RunFolder) -> Path:
    """The fork's built case in ``fork/outputs``: the one ``.hsc`` that is not an
    attempt's copy."""
    cases = sorted(
        p for p in folder.fork_output_dir.glob("*.hsc") if "_attempt" not in p.stem
    )
    if len(cases) != 1:
        raise Refused(
            f"fork/outputs holds {len(cases)} final .hsc files, not one: {[p.name for p in cases]}"
        )
    return cases[0]


def stage_fork(
    folder: RunFolder,
    image: Path,
    log: Log,
    *,
    hooks: Hooks | None,
    deadline_s: float,
    root: Path,
) -> int:
    if folder.fork_output_dir.exists() and any(folder.fork_output_dir.iterdir()):
        raise Refused(
            f"{folder.fork_output_dir} holds a build already; the fork stage writes once"
        )
    if hooks is not None:
        hooks.fork_build(folder, image, log)
        log("fork_done", {"fake": True})
        return EXIT["ok"]
    table = WindowsProcessTable()
    before = census(table)
    log(
        "census_before",
        {
            "listed": sorted(before.listed),
            "running": sorted(before.running),
            "may_start": before.may_start,
        },
    )
    if not before.may_start:
        log("start_refused", {"reason": before.refusal()})
        return EXIT["start_refused"]
    folder.fork_output_dir.mkdir(parents=True, exist_ok=True)
    folder.fork_log_dir.mkdir(parents=True, exist_ok=True)
    command = [
        sys.executable,
        "-m",
        "sketch2sim.pipeline",
        str(image),
        "--output-dir",
        str(folder.fork_output_dir),
        "--log-dir",
        str(folder.fork_log_dir),
    ]
    log("fork_start", {"command": command})
    try:
        done = subprocess.run(
            command, cwd=str(root), timeout=deadline_s, capture_output=True, text=True
        )
        log(
            "fork_end",
            {
                "returncode": done.returncode,
                "stdout_tail": done.stdout[-2000:],
                "stderr_tail": done.stderr[-2000:],
            },
        )
        code = EXIT["ok"] if done.returncode == 0 else EXIT["session"]
    except subprocess.TimeoutExpired:
        log("fork_timeout", {"seconds": deadline_s})
        code = EXIT["session"]
    after = census(table)
    left = sorted(after.running - before.listed)
    log(
        "census_after",
        {
            "listed": sorted(after.listed),
            "running": sorted(after.running),
            "left": left,
        },
    )
    if left:
        (folder.path / "fork" / "hysys_left.json").write_text(
            json.dumps(
                {
                    "pids": left,
                    "utc": utc(),
                    "note": "not ended by this command: ask Haochen",
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        return EXIT["hysys_left"]
    return code


def stage_d0(
    folder: RunFolder,
    sheet: answer_sheet.AnswerSheet,
    settings: Path,
    log: Log,
    *,
    run_id: str,
    hooks: Hooks | None,
) -> int:
    from ..settings import loader

    script = folder.fork_output_dir / SCRIPT_NAME
    try:
        build = d0_driver.read_fork_build(script)
        utilities, dT_min = d0_driver.utilities_from_workbook(
            loader.read_workbook(settings)
        )
        arguments = d0_driver.d0_arguments(
            build, sheet, utilities=utilities, dT_min=dT_min
        )
    except d0_driver.D0DriverStop as stop:
        path = d0_driver.write_questions(folder.path, stop, run_id=run_id)
        log(
            "named_stop",
            {"stop": stop.code, "message": str(stop), "questions": str(path)},
        )
        return EXIT["named_stop"]
    record_path = folder.path / f"d0_driver_{run_id}.json"
    record_path.write_text(
        json.dumps(arguments.record(), indent=2) + "\n", encoding="utf-8"
    )
    log(
        "d0_arguments",
        {
            "record": str(record_path),
            "defaults": arguments.defaults,
            "fork_writes": arguments.fork_writes,
        },
    )
    if arguments.fork_writes:
        log("fork_writes_listed", {"count": len(arguments.fork_writes)})
    case = find_build_case(folder)
    ir = load_ir(folder)
    timeouts = D0Timeouts(
        **(hooks.timeouts if hooks and hooks.timeouts else D0_TIMEOUTS)
    )
    session = (hooks.session_factory if hooks else (lambda lg: HysysSession(log=lg)))(
        log
    )
    code = EXIT["ok"]
    try:
        try:
            session.start()
        except StartRefused as error:
            log("start_refused", {"reason": str(error)})
            return EXIT["start_refused"]
        try:
            result = d0_driver.run(
                session,
                folder=folder,
                run_id=run_id,
                case_path=case,
                ir=ir,
                arguments=arguments,
                timeouts=timeouts,
                log=log,
            )
        except CompletionError as error:
            log("d0_error", {"error": str(error)})
            return EXIT["d0_error"]
        except SessionError as error:
            log(
                "d0_session_error", {"class": type(error).__name__, "error": str(error)}
            )
            return EXIT["session"]
        log(
            "d0_result",
            {
                "outcome": result.outcome,
                "record": result.record,
                "case": result.case,
                "close": result.close,
            },
        )
        if result.outcome == "stop_b":
            code = EXIT["stop_b"]
    finally:
        try:
            session.quit()
        except SessionError as error:
            log("quit_failed", {"error": str(error)})
            code = EXIT["session"]
    return code


# -- the command --------------------------------------------------------------------------------


def parse(argv: Sequence[str] | None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="python -m sketch2sim.optim.spec_loop",
        description=__doc__.split("\n\n")[0],
    )
    parser.add_argument(
        "--case",
        required=True,
        help="the case's label (letters, digits, '.', '_', '-')",
    )
    parser.add_argument("--image", type=Path, required=True)
    parser.add_argument("--answers", type=Path, required=True)
    parser.add_argument("--settings", type=Path, required=True)
    parser.add_argument(
        "--run-folder",
        type=Path,
        default=None,
        help="default: <main checkout>/runs/new_<case>/<run_id>",
    )
    parser.add_argument("--marker", type=Path, required=True)
    parser.add_argument("--deadline-min", type=float, required=True)
    parser.add_argument("--stage", choices=STAGES, default="all")
    parser.add_argument("--fake", action="store_true", help="the stand-in tests only")
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None, *, hooks: Hooks | None = None) -> int:
    args = parse(argv)
    root = Path(__file__).resolve().parents[3]
    if args.fake and hooks is None:
        print(
            "--fake runs only under the stand-in tests, which hand the command its stand-in",
            file=sys.stderr,
        )
        return EXIT["refused"]
    if not args.fake and hooks is not None:
        hooks = None
    if not _CASE_LABEL.fullmatch(args.case):
        print(f"--case {args.case!r} is not a label", file=sys.stderr)
        return EXIT["refused"]
    run_id = new_run_id()
    folder_path = (
        args.run_folder or main_checkout(root) / "runs" / f"new_{args.case}" / run_id
    )
    folder = RunFolder(folder_path.parent, folder_path.name)
    folder.path.mkdir(parents=True, exist_ok=True)
    log = Log(folder.path / "spec_loop_log.jsonl")
    entry: dict[str, Any] = {
        "run_id": run_id,
        "utc": utc(),
        "argv": list(argv if argv is not None else sys.argv[1:]),
        "stage": args.stage,
        "fake": bool(args.fake),
        "commit": git_commit(root),
    }
    try:
        for name in ("image", "answers", "settings"):
            path = getattr(args, name)
            if not path.is_file():
                raise Refused(f"--{name} {path} is not a file")
            entry[f"{name}_sha256"] = sha256_file(path)
        sheet = answer_sheet.load_answers(args.answers)
        if sheet.case != args.case:
            raise Refused(
                f"the answer sheet is for case {sheet.case!r}, not {args.case!r}"
            )
        from ..settings import loader

        loader.read_workbook(args.settings)
        deadline_s = args.deadline_min * 60.0
        if args.stage in ("d0", "all"):
            bound = (
                D0Timeouts(
                    **(hooks.timeouts if hooks and hooks.timeouts else D0_TIMEOUTS)
                ).total()
                + START_AND_QUIT_S
            )
            if bound > deadline_s and hooks is None:
                raise Refused(
                    f"D0's step bounds and the session's start and quit take up to {bound / 60:.1f} min; --deadline-min is {args.deadline_min}"
                )
    except (Refused, answer_sheet.AnswerFormatError, OSError, ValueError) as error:
        entry["refused"] = f"{type(error).__name__}: {error}"
        _append(folder.path / "command.jsonl", entry)
        log("refused", {"error": entry["refused"]})
        print(entry["refused"], file=sys.stderr)
        return EXIT["refused"]
    _append(folder.path / "command.jsonl", entry)
    log("command", entry)
    protected_dir = (
        hooks.protected_dir
        if hooks
        else main_checkout(root) / "tools" / "hysys_probes" / "results"
    )
    protected = hooks.protected if hooks else PROTECTED
    marker_text = "\n".join(
        [
            "# HYSYS in use: B-S1, the spec loop",
            "",
            "- stream: B-S1",
            f"- command: python -m sketch2sim.optim.spec_loop {' '.join(entry['argv'])}",
            f"- start (UTC): {entry['utc']}",
            f"- deadline: {args.deadline_min} min",
            f"- run folder: {folder.path}",
            "",
        ]
    )
    code = EXIT["ok"]
    try:
        with Gate(args.marker, protected_dir, protected, log, marker_text) as gate:
            if args.stage in ("fork", "all"):
                code = stage_fork(
                    folder,
                    args.image,
                    log,
                    hooks=hooks,
                    deadline_s=deadline_s,
                    root=root,
                )
            if code == EXIT["ok"] and args.stage in ("d0", "all"):
                code = stage_d0(
                    folder, sheet, args.settings, log, run_id=run_id, hooks=hooks
                )
            if code == EXIT["ok"] and args.stage in ("loop", "all"):
                log(
                    "not_built",
                    {
                        "stage": "loop",
                        "note": "the spec loop (steps 5 to 8) is not built yet",
                    },
                )
                code = EXIT["not_built"]
        if getattr(gate, "changed", False):
            code = EXIT["hash_after"]
    except Refused as error:
        log("refused", {"error": str(error)})
        print(str(error), file=sys.stderr)
        code = EXIT["refused"]
    log("end", {"exit": code})
    print(json.dumps({"exit": code, "run_folder": str(folder.path), "run_id": run_id}))
    return code


def _append(path: Path, entry: Mapping[str, Any]) -> None:
    with open(path, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(dict(entry), default=str) + "\n")


if __name__ == "__main__":
    sys.exit(main())


__all__ = ["EXIT", "Hooks", "main"]
