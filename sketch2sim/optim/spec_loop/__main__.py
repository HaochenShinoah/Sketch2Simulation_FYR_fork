"""The spec loop's command: a new case from its drawing towards a converged base case.

    python -m sketch2sim.optim.spec_loop --case <label> --image <png> --answers <json>
        --settings <workbook> --run-folder <folder> --marker <file> --deadline-min <n>
        [--stage fork|d0|loop|all] [--fake]

Brief B-S1, step 9, with amendment 4, items 3 and 9. The run folder holds ``fork/``
(the fork's build), ``d0/`` (D0's completed case and record) and ``loop/``. Every invocation appends its line to ``command.jsonl`` (arguments, commit,
input hashes) and its events to ``spec_loop_log.jsonl``. A run folder holds one case
built from one drawing: an invocation that gives the folder another case or another
drawing is refused (another answer sheet is recorded as such). Stages built so far:

- ``fork``: the fork's pipeline (``python -m sketch2sim.pipeline``) builds the drawing
  into ``fork/outputs`` and ``fork/logs``, with its environment pinned
  (:data:`PINNED_ENV`). The pipeline starts HYSYS itself, so the command takes a
  process census before (decision 16: it goes on only when no HYSYS runs) and after,
  in a ``finally``; a new AspenHysys.exe left behind, or a census that fails, is
  recorded in ``hysys_left.json`` and never ended by this command (exit 9: ask
  Haochen). On its deadline the pipeline's process tree is ended (``taskkill /T``);
  HYSYS, started through COM, is not in that tree. The pipeline makes paid model calls
  and needs the key file: run it only on Haochen's word.
- ``d0``: D0 completes the fork's build (:mod:`.d0_driver`); a named stop writes
  ``questions.json``.
- ``loop``: the spec loop on a copy of D0's completed case, up to ``built.hsc``,
  ``export/`` and ``loop_result.json`` (:mod:`.stage`); ``all`` runs the three stages in
  order. Acceptance and the base folder are later stages of the chain.

The light gate around the stages: a marker named ``HYSYS_IN_USE_<stream>.md``, no other
such marker in its folder, the two protected cases' SHA-256 before and after (hashed,
never opened; their folder is the one :func:`protected_folder` finds before the
marker), the marker written and removed (it stays, with a note, while a HYSYS of
the run may be left). With ``all``, the hashes are taken again after the fork and after
D0 when they end ``ok``: a change ends the command there with exit 5, before the next
stage takes what that stage wrote (RULES.md section 5: before and after every HYSYS
stage; REVIEW_C's R17). ``--fake`` runs the stages on a stand-in and is accepted only when
a test hands the command its stand-in (``main(argv, hooks=...)``).

The wall deadline (``--deadline-min``; RULES.md: "A wall deadline is set in the command";
the brief's table: 45 min for the fork build, 20 min for D0, 40 min for a spec-loop run)
is a watchdog over the stages, armed once the gate is passed (:class:`Watchdog`). When it
fires it ends the fork pipeline's process tree, kills only the session's own HYSYS (its
PID and start time; never a process whose start is pending, which has no identity yet),
records what may be left in ``hysys_left.json`` and keeps the marker then, and ends the
command (exit 11). D0's step deadlines stay the inner bounds. Their sum with the
session's start and end (the floor of a watchdog over D0) is logged; when the wall deadline is
below it, the watchdog may end a slow run before a step's own deadline does.

Exit codes: 0 done; 2 refused before any stage; 3 HYSYS start refused; 4 a session
error or deadline; 5 a protected hash changed; 6 a named stop of the driver
(``questions.json``); 7 D0's stop (b) (``questions.json`` and ``report.md``); 8 an
error exit (D0's, or an unexpected error of a stage, logged with its traceback); 9 a
HYSYS process may be left behind (``hysys_left.json``: by the fork's pipeline, or after a
failed quit; the marker stays); 10 the stage is not built yet; 11 the wall deadline; 12
the loop ended unsolved (``loop/<run_id>/loop_result.json``).
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import math
import os
import re
import subprocess
import sys
import threading
import time
import traceback
from collections.abc import Callable, Iterable, Mapping, Sequence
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
"""RULES.md section 5: the two protected cases, hashed before and after every HYSYS stage."""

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
"""D0's step bounds, which D0 has met on HYSYS: operational limits, not handbook
values."""

SESSION_START_AND_END_S = 300.0 + 10.0 + 210.0
"""Besides D0's step bounds, the floor of a watchdog over D0: the session's start
timeout (300 s), its wait for the new PID
(10 s), and the worse end, a quit (Quit up to 90 s, the wait for the process to leave up
to 90 s, then a kill and 30 s)."""


def d0_floor(timeouts: D0Timeouts, *, fold: bool) -> dict[str, float]:
    """Stage d0's floor: D0's step bounds (both reads counted, one column), the
    session's start and end and, on a case with a fold, the fold's deadlines
    (``d0_driver.fold_floor_s``; amendment 24, 24.8, item 2). It is a sum of the
    deadlines of single calls, not a forecast: it may stand above the wall, and it
    refuses nothing."""
    parts = {
        "d0_steps_s": timeouts.total(),
        "session_s": SESSION_START_AND_END_S,
        "fold_s": d0_driver.fold_floor_s(timeouts) if fold else 0.0,
    }
    return {"floor_s": sum(parts.values()), **parts}


FORK_RESERVE_S = 180.0
"""Kept from the wall deadline for the fork stage's census after the pipeline and the end
of its process tree (each process-table command takes up to 60 s)."""

PINNED_ENV = {"S2S_HYSYS_KEEP_OPEN": "0", "S2S_STRICT_CONNECTIONS": "1"}
"""The pipeline's environment, pinned against the shell's and ``.env``'s
(``sketch2sim/config.py``: existing variables win over ``.env``): every script quits the
HYSYS it started, and a connection that could not be made fails the build.
``S2S_HSC_DIR`` is pinned to the run folder's ``fork/outputs``."""

STAGES = ("fork", "d0", "loop", "all")
EXIT = {
    "ok": 0,
    "refused": 2,
    "start_refused": 3,
    "session": 4,
    "hash_after": 5,
    "named_stop": 6,
    "stop_b": 7,
    "error": 8,
    "d0_error": 8,
    "hysys_left": 9,
    "not_built": 10,
    "wall": 11,
    "unsolved": 12,
}
SCRIPT_NAME = d0_driver.SCRIPT_NAME
_CASE_LABEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}")
MARKER_NAME = re.compile(r"HYSYS_IN_USE_[A-Za-z0-9][A-Za-z0-9_.-]*\.md")


class Refused(RuntimeError):
    """The command refuses before any stage."""


class WallExit(BaseException):
    """What a stand-in test's watchdog raises in place of ``os._exit``."""

    def __init__(self, code: int):
        super().__init__(code)
        self.code = code


class _InertTimer:
    """A test's timer that never fires by itself."""

    def __init__(self, seconds: float, action: Callable[[], Any]):
        self.seconds, self.action = seconds, action
        self.daemon = True
        self.started = self.cancelled = False

    def start(self) -> None:
        self.started = True

    def cancel(self) -> None:
        self.cancelled = True


def _raise_wall_exit(code: int) -> None:
    raise WallExit(code)


@dataclass
class Hooks:
    """What a stand-in test hands the command for ``--fake``. The watchdog's timer never
    fires by itself and its exit raises :class:`WallExit`, unless the test gives others."""

    fork_build: Callable[[RunFolder, Path, Callable[[str, dict], None]], None]
    session_factory: Callable[[Callable[[str, dict], None]], HysysSession]
    process_table: Any
    protected_dir: Path | None
    """The protected cases' folder; None: the folder that :func:`protected_folder`
    finds in the main checkout, as without ``--fake``."""
    protected: Mapping[str, str] = field(default_factory=lambda: dict(PROTECTED))
    timeouts: Mapping[str, float] | None = None
    timer: Callable[[float, Callable[[], None]], Any] = _InertTimer
    exit_fn: Callable[[int], Any] = _raise_wall_exit
    kill_tree: Callable[[int], Mapping[str, Any]] | None = None
    loop: Any = None
    """The loop stage's ``stage.LoopDeps`` fields a test gives (a dict)."""
    web_wrapper: Callable[..., Any] | None = None
    """A stand-in of C-R's ``WebWrapper`` class for ``--web``, called with the run
    folder and ``block_case`` (:func:`web_seam`); None: C-R's own."""


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def utc() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def error_record(error: BaseException) -> dict[str, Any]:
    return {
        "class": type(error).__name__,
        "error": str(error)[:500],
        "traceback": "".join(
            traceback.format_exception(type(error), error, error.__traceback__)
        )[-2000:],
    }


def _sketch2sim_file() -> str:
    import sketch2sim

    return str(Path(sketch2sim.__file__).resolve())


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
    """``spec_loop_log.jsonl`` of the run folder: one JSON line per event (the watchdog's
    thread writes too, under the same lock)."""

    def __init__(self, path: Path, clock: Callable[[], float] = time.monotonic):
        self.path, self.clock, self.t0 = path, clock, clock()
        self.lock = threading.Lock()
        path.parent.mkdir(parents=True, exist_ok=True)

    def __call__(self, event: str, record: Mapping[str, Any] | None = None) -> None:
        line = {"t": round(self.clock() - self.t0, 3), "utc": utc(), "event": event}
        line.update(json.loads(json.dumps(dict(record or {}), default=str)))
        with self.lock, open(self.path, "a", encoding="utf-8", newline="\n") as handle:
            handle.write(json.dumps(line, ensure_ascii=False) + "\n")


def write_hysys_left(folder: RunFolder, record: Mapping[str, Any]) -> Path:
    """``hysys_left.json`` at the run folder's root: a list of what may be left running,
    never ended by this command (ask Haochen)."""
    path = folder.path / "hysys_left.json"
    entries: list[Any] = []
    if path.exists():
        try:
            entries = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            entries = []
        if not isinstance(entries, list):
            entries = [entries]
    entries.append(
        {"utc": utc(), **dict(record), "note": "not ended by this command: ask Haochen"}
    )
    path.write_text(
        json.dumps(entries, indent=2, default=str) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return path


def kill_process_tree(pid: int) -> dict[str, Any]:
    """End the fork pipeline's process tree (``taskkill /T /F``): the pipeline and the
    generated script it runs. HYSYS, started through COM, is not in this tree."""
    try:
        done = subprocess.run(
            ["taskkill", "/T", "/F", "/PID", str(int(pid))],
            capture_output=True,
            text=True,
            timeout=60,
        )
        return {
            "returncode": done.returncode,
            "stdout": done.stdout[-500:],
            "stderr": done.stderr[-500:],
        }
    except (OSError, subprocess.SubprocessError) as error:
        return {"error": f"{type(error).__name__}: {error}"}


# -- the light gate -----------------------------------------------------------------------------


def protected_folder(checkout: Path, names: Iterable[str]) -> Path:
    """The protected cases' folder (``RULES.md`` section 5): the one ``results`` folder
    one level under the checkout's ``tools`` folder that holds each name of ``names``
    exactly once, as ``run_search``'s light gate finds them (A-S1's
    ``default_protected``). The command names no bench folder (P-S1's count, amendment
    28, 28.2). A name found other than once, or names in two folders, is
    :class:`Refused`: the gate hashes one folder."""
    tools = Path(checkout) / "tools"
    folders: set[Path] = set()
    for name in names:
        found = sorted(tools.glob(f"*/results/{name}"))
        if len(found) != 1:
            raise Refused(
                f"the protected case {name} is found {len(found)} times in a results"
                f" folder one level under {tools}, not once"
            )
        folders.add(found[0].parent)
    if len(folders) != 1:
        raise Refused(
            f"the protected cases lie in {len(folders)} folders under {tools}, not one"
        )
    return folders.pop()


def protected_hashes(
    folder: Path, expected: Mapping[str, str]
) -> dict[str, str | None]:
    return {
        n: (sha256_file(folder / n) if (folder / n).is_file() else None)
        for n in expected
    }


def marker_stream(marker: Path) -> str:
    """The stream that a marker ``HYSYS_IN_USE_<stream>.md`` names."""
    return marker.name.removeprefix("HYSYS_IN_USE_").removesuffix(".md")


def marker_text(
    stream: str,
    *,
    account: str | None,
    argv: Sequence[str],
    utc: str,
    deadline_min: Any,
    folder: Path,
) -> str:
    """The marker's text (``RULES.md`` section 5), naming the stream of the marker's own
    name, whichever stream runs the command (R-S1's request 13 (c))."""
    return "\n".join(
        [
            f"# HYSYS in use: {stream}, the spec loop",
            "",
            f"- stream: {stream}",
            f"- account: {account or 'not given'}",
            f"- command: python -m sketch2sim.optim.spec_loop {' '.join(argv)}",
            f"- start (UTC): {utc}",
            f"- deadline: {deadline_min} min",
            f"- run folder: {folder}",
            "",
        ]
    )


class Gate:
    """The marker and the protected hashes around the stages. The marker stays, with a
    note, while a HYSYS of the run may be left (:meth:`keep_marker`)."""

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
        self.changed = False
        self.keep: list[str] = []
        self.watchdog: Watchdog | None = None

    def _create_marker(self) -> None:
        """Create the marker exclusively: a marker of the same name, kept by an earlier
        run with its note, is never overwritten (R-S1's request 13 (c)). A marker this
        call made and could not write is removed again: an empty marker would refuse
        every later run (the review of request 13, item 6)."""
        self.marker.parent.mkdir(parents=True, exist_ok=True)
        try:
            handle = open(self.marker, "x", encoding="utf-8", newline="\n")
        except FileExistsError:
            raise Refused(
                f"the marker {self.marker} stands already (an earlier run may have left"
                " a HYSYS: read its note)"
            ) from None
        try:
            with handle:
                handle.write(self.text)
        except BaseException:
            self.marker.unlink(missing_ok=True)
            raise

    def __enter__(self) -> Gate:
        # made first and searched for after: of two commands that start together, at
        # least one sees the other's marker and refuses (R-S1's request 13 (c))
        self._create_marker()
        try:
            others = sorted(
                p.name
                for p in self.marker.parent.glob("HYSYS_IN_USE_*.md")
                if p.name != self.marker.name
            )
            if others:
                raise Refused(
                    f"another HYSYS marker is present in {self.marker.parent}: {others}"
                )
            self.before = protected_hashes(self.protected_dir, self.protected)
            self.log("protected_before", {"sha256": self.before})
            wrong = [n for n, h in self.before.items() if h != self.protected[n]]
            if wrong:
                raise Refused(
                    f"a protected case's hash differs or it is missing: {wrong}"
                )
            self.log(
                "marker_written",
                {"path": str(self.marker), "stream": marker_stream(self.marker)},
            )
        except BaseException as error:
            self.marker.unlink(missing_ok=True)
            self.log(
                "marker_withdrawn",
                {"path": str(self.marker), "why": str(error) or type(error).__name__},
            )
            raise
        self.written = True
        return self

    def keep_marker(self, reason: str) -> None:
        self.keep.append(reason)

    def hashes_after(self) -> bool:
        """The protected hashes after the stages: True when one changed or cannot be read."""
        try:
            after = protected_hashes(self.protected_dir, self.protected)
        except OSError as error:
            self.log("protected_after", {"error": str(error), "equal": False})
            return True
        changed = after != self.before
        self.log("protected_after", {"sha256": after, "equal": not changed})
        return changed

    def release_marker(self) -> None:
        if not self.written:
            return
        self.written = False
        if self.keep:
            try:
                with open(self.marker, "a", encoding="utf-8", newline="\n") as handle:
                    handle.write(
                        "\n## Left in place by the command\n\n"
                        + "".join(f"- {reason}\n" for reason in self.keep)
                    )
            except OSError as error:
                self.log("marker_note_failed", {"error": str(error)})
            self.log("marker_kept", {"path": str(self.marker), "reasons": self.keep})
            return
        self.marker.unlink(missing_ok=True)
        self.log("marker_removed", {"path": str(self.marker)})

    def __exit__(self, *exc: object) -> None:
        if self.watchdog is not None and not self.watchdog.finish():
            self.watchdog.ended.wait(600.0)  # the watchdog fired: it owns the end
            return
        try:
            self.changed = self.hashes_after()
        finally:
            self.release_marker()


class Watchdog:
    """The command's wall deadline over the stages; armed once the gate is passed and
    disarmed when the gate closes. When it fires: the fork pipeline's process tree is
    ended; the session's own HYSYS is killed by its PID and start time, never while its
    start is pending (a pending activation has no identity); what is or may be left
    (that start, an own process not seen to end, a HYSYS started during the fork's
    pipeline) goes to ``hysys_left.json`` and keeps the marker; the protected hashes are
    checked; the end is logged and printed; then ``exit_fn`` ends the command (exit 11,
    5 when a protected hash changed), whatever failed on the way."""

    def __init__(
        self,
        seconds: float,
        *,
        folder: RunFolder,
        log: Log,
        gate: Gate,
        timer: Callable[[float, Callable[[], None]], Any] = threading.Timer,
        exit_fn: Callable[[int], Any] = os._exit,
        clock: Callable[[], float] = time.monotonic,
        kill_tree: Callable[[int], Mapping[str, Any]] | None = None,
    ):
        self.seconds = float(seconds)
        self.folder, self.log, self.gate = folder, log, gate
        self._timer_factory, self.exit_fn, self.clock = timer, exit_fn, clock
        self.sleep: Callable[[float], None] = time.sleep
        self.kill_tree = kill_tree or kill_process_tree
        self.lock = threading.Lock()
        self.ended = threading.Event()
        self.fired = self.disarmed = False
        self.started = clock()
        self.stage: str | None = None
        self.session: Any = None
        self.starting = False
        self.child_pid: int | None = None
        self.fork_table: Any = None
        self.fork_before: frozenset[int] | None = None
        self._timer: Any = None

    def arm(self) -> None:
        self.started = self.clock()
        self._timer = self._timer_factory(self.seconds, self.fire)
        self._timer.daemon = True
        self._timer.start()

    def remaining(self) -> float:
        return self.seconds - (self.clock() - self.started)

    def finish(self) -> bool:
        """Disarm; True when the watchdog has not fired (and now will not)."""
        with self.lock:
            if self.fired:
                return False
            self.disarmed = True
            if self._timer is not None:
                self._timer.cancel()
            return True

    def fire(self) -> None:
        with self.lock:
            if self.fired or self.disarmed:
                return
            self.fired = True
        code = EXIT["wall"]
        try:
            code = self._end()
        except BaseException as error:  # noqa: BLE001 - the command ends whatever failed
            try:
                self.log("wall_deadline_error", error_record(error))
            except Exception:  # noqa: BLE001
                pass
        finally:
            self.ended.set()
            self.exit_fn(code)

    KILL_WAIT_S = 30.0
    """How long the watchdog looks for its own HYSYS to end after its kill: the session's
    own ``kill_wait_s`` (task 6 on HYSYS: one look 1.5 s after the kill still saw the
    process, which had ended a few seconds later)."""
    KILL_POLL_S = 2.0

    def _own_gone(
        self, session: Any, pid: int, started: int
    ) -> tuple[bool, bool | None]:
        """Kill the session's own HYSYS (the table checks its identity), then look until it
        has ended. Returns whether it was seen to end, and the kill's result: True (ended,
        or already gone), False (refused because its identity could not be checked, or
        failed; logged as ``wall_kill_failed``, and the looks go on, since the process may
        still end by itself), or None when the kill raised."""
        try:
            killed = bool(session.processes.kill(pid, started))
        except Exception as error:  # noqa: BLE001 - counted as still running
            self.log("wall_kill_failed", error_record(error))
            return False, None
        if not killed:
            self.log(
                "wall_kill_failed",
                {
                    "pid": pid,
                    "started": started,
                    "result": False,
                    "why": "the kill was refused (the identity could not be checked) or failed",
                },
            )
        deadline = self.clock() + self.KILL_WAIT_S
        looks = 0
        while True:
            looks += 1
            try:
                now = census(session.processes)
            except Exception as error:  # noqa: BLE001 - counted as still running
                self.log("wall_kill_failed", error_record(error))
                return False, killed
            if now.error is None:
                if pid in now.started and now.started[pid] != started:
                    gone = True  # another process has the PID now
                else:
                    gone = pid not in now.running and pid not in now.unreadable
                if gone:
                    self.log("wall_kill_looks", {"pid": pid, "looks": looks})
                    return True, killed
            if self.clock() >= deadline:
                self.log("wall_kill_looks", {"pid": pid, "looks": looks, "gone": False})
                return False, killed
            self.sleep(self.KILL_POLL_S)

    def _end(self) -> int:
        session = self.session
        pid = getattr(session, "own_pid", None)
        started = getattr(session, "own_started", None)
        self.log(
            "wall_deadline",
            {
                "seconds": self.seconds,
                "stage": self.stage,
                "pid": pid,
                "started": started,
                "start_pending": self.starting,
                "child_pid": self.child_pid,
            },
        )
        left: list[dict[str, Any]] = []
        if self.child_pid is not None:
            try:
                ended = dict(self.kill_tree(self.child_pid))
            except Exception as error:  # noqa: BLE001 - recorded
                ended = error_record(error)
            self.log("wall_kill_tree", {"pid": self.child_pid, "result": ended})
        if self.starting and pid is None:
            left.append(
                {
                    "what": "a HYSYS start was pending: its process has no identity yet and was not ended"
                }
            )
        elif pid is not None and started is not None:
            gone, killed = self._own_gone(session, pid, started)
            self.log(
                "wall_kill",
                {"pid": pid, "started": started, "killed": killed, "gone": gone},
            )
            if not gone:
                left.append(
                    {
                        "what": "the session's own HYSYS was not seen to end",
                        "pid": pid,
                        "started": started,
                    }
                )
        if self.fork_table is not None and self.fork_before is not None:
            try:
                now = census(self.fork_table)
                new = sorted((now.running | now.unreadable) - self.fork_before)
                if now.error is not None:
                    left.append(
                        {
                            "what": "the census during the fork's pipeline failed",
                            "error": now.error,
                        }
                    )
                if new:
                    left.append(
                        {
                            "what": "AspenHysys.exe started during the fork's pipeline",
                            "pids": new,
                        }
                    )
            except Exception as error:  # noqa: BLE001 - recorded as left
                left.append(
                    {
                        "what": "the census during the fork's pipeline failed",
                        **error_record(error),
                    }
                )
        changed = self.gate.hashes_after()
        if left:
            write_hysys_left(self.folder, {"by": "wall_deadline", "left": left})
            self.gate.keep_marker(
                "the wall deadline fired and a HYSYS of the run may be left: see hysys_left.json"
            )
        self.gate.release_marker()
        code = EXIT["hash_after"] if changed else EXIT["wall"]
        self.log("end", {"exit": code, "by": "wall_deadline"})
        print(
            json.dumps(
                {
                    "exit": code,
                    "run_folder": str(self.folder.path),
                    "by": "wall_deadline",
                }
            ),
            flush=True,
        )
        return code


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


FORK_INPUT_FORMAT = "s2s-fork-input-1"


def write_fork_input(
    folder: RunFolder,
    *,
    image: Path,
    command: Sequence[str] | str,
    code_commit: str | None,
    start_utc: str,
    end_utc: str,
    exit_code: int | None,
    written_by: str = "stage",
) -> Path:
    """``fork/fork_input.json`` (``STRUCTURE.md`` 4.2): what ran the fork's pipeline on
    which drawing, from which commit, and how it ended."""
    path = folder.path / "fork" / "fork_input.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "format": FORK_INPUT_FORMAT,
        "image": {"path": str(image), "sha256": sha256_file(Path(image))},
        "command": list(command) if not isinstance(command, str) else command,
        "code_commit": code_commit,
        "start_utc": start_utc,
        "end_utc": end_utc,
        "exit_code": exit_code,
        "written_by": written_by,
    }
    path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8", newline="\n")
    return path


def run_pipeline(
    folder: RunFolder,
    image: Path,
    log: Log,
    *,
    deadline_s: float,
    root: Path,
    watchdog: Watchdog,
    popen: Callable[..., Any] = subprocess.Popen,
    info: dict[str, Any] | None = None,
) -> int:
    """The fork's pipeline in a child process, with its environment pinned; on its
    deadline its process tree is ended."""
    outputs, logs = folder.fork_output_dir.resolve(), folder.fork_log_dir.resolve()
    env = dict(os.environ)
    env.update(PINNED_ENV)
    env["S2S_HSC_DIR"] = str(outputs)
    # the fork's code and its key file are those of ``root`` (the fork's config.py loads
    # .env from its working folder and its own checkout; nothing here reads it)
    env["PYTHONPATH"] = str(root)
    command = [
        sys.executable,
        "-m",
        "sketch2sim.pipeline",
        str(Path(image).resolve()),
        "--output-dir",
        str(outputs),
        "--log-dir",
        str(logs),
    ]
    log(
        "fork_start",
        {
            "command": command,
            "deadline_s": deadline_s,
            "env": {k: env[k] for k in ("S2S_HSC_DIR", "PYTHONPATH", *PINNED_ENV)},
            "cwd": str(root),
        },
    )
    child = popen(
        command,
        cwd=str(root),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    watchdog.child_pid = child.pid
    if info is not None:
        info["command"] = command
    try:
        try:
            out, err = child.communicate(timeout=deadline_s)
        except subprocess.TimeoutExpired:
            ended = watchdog.kill_tree(child.pid)
            log(
                "fork_timeout",
                {"seconds": deadline_s, "pid": child.pid, "kill_tree": dict(ended)},
            )
            try:
                child.communicate(timeout=60)
            except subprocess.TimeoutExpired:
                log("fork_child_still_running", {"pid": child.pid})
            return EXIT["session"]
    finally:
        watchdog.child_pid = None
    log(
        "fork_end",
        {
            "returncode": child.returncode,
            "stdout_tail": (out or "")[-2000:],
            "stderr_tail": (err or "")[-2000:],
        },
    )
    if info is not None:
        info["exit_code"] = child.returncode
    return EXIT["ok"] if child.returncode == 0 else EXIT["session"]


def stage_fork(
    folder: RunFolder,
    image: Path,
    log: Log,
    *,
    gate: Gate,
    watchdog: Watchdog,
    hooks: Hooks | None,
    root: Path,
    fork_root: Path | None = None,
) -> int:
    """The fork's build. ``fork_root`` (``--fork-root``, default ``root``) is the checkout
    from which the fork's pipeline runs (its working folder and ``PYTHONPATH``): the main
    checkout, whose fork files are those of every branch and whose key file the fork loads
    itself. ``fork_input.json`` records that checkout's commit."""
    fork_root = Path(fork_root or root)
    if folder.fork_output_dir.exists() and any(folder.fork_output_dir.iterdir()):
        raise Refused(
            f"{folder.fork_output_dir} holds a build already; the fork stage writes once"
        )
    watchdog.stage = "fork"
    table = hooks.process_table if hooks is not None else WindowsProcessTable()
    before = census(table)
    log(
        "census_before",
        {
            "listed": sorted(before.listed),
            "running": sorted(before.running),
            "error": before.error,
            "may_start": before.may_start,
        },
    )
    if not before.may_start:
        log("start_refused", {"reason": before.refusal()})
        return EXIT["start_refused"]
    folder.fork_output_dir.mkdir(parents=True, exist_ok=True)
    folder.fork_log_dir.mkdir(parents=True, exist_ok=True)
    watchdog.fork_table, watchdog.fork_before = table, before.listed
    code = EXIT["error"]
    info: dict[str, Any] = {"command": None, "exit_code": None}
    start_utc = utc()
    code_commit = git_commit(fork_root)  # before the pipeline runs (review of task 6)
    try:
        if hooks is not None:
            hooks.fork_build(folder, image, log)
            log("fork_done", {"fake": True})
            info.update(command="the stand-in's fork build (tests)", exit_code=0)
            code = EXIT["ok"]
        else:
            code = run_pipeline(
                folder,
                image,
                log,
                deadline_s=max(60.0, watchdog.remaining() - FORK_RESERVE_S),
                root=fork_root,
                watchdog=watchdog,
                info=info,
            )
    except Exception as error:  # noqa: BLE001 - the stage's error exit, logged
        log("fork_error", error_record(error))
        code = EXIT["error"]
    finally:
        try:
            write_fork_input(
                folder,
                image=image,
                command=info["command"] or "",
                code_commit=code_commit,
                start_utc=start_utc,
                end_utc=utc(),
                exit_code=info["exit_code"],
            )
        except OSError as error:
            log("fork_input_failed", error_record(error))
        after = census(table)
        left = sorted((after.running | after.unreadable) - before.listed)
        log(
            "census_after",
            {
                "listed": sorted(after.listed),
                "running": sorted(after.running),
                "unreadable": sorted(after.unreadable),
                "error": after.error,
                "left": left,
            },
        )
        watchdog.fork_table = watchdog.fork_before = None
        if left or after.error is not None:
            write_hysys_left(
                folder, {"by": "fork", "pids": left, "census_error": after.error}
            )
            gate.keep_marker(
                "the fork's pipeline left a HYSYS, or the census after it failed: see hysys_left.json"
            )
            code = EXIT["hysys_left"]
    return code


def _fold_on_hysys(
    session: Any,
    plan: d0_driver.FoldPlan,
    timeouts: D0Timeouts,
    log: Log,
    write_records: Callable[[Mapping[str, Any] | None], None],
) -> int:
    """The fold's structure step on HYSYS (``d0_driver.make_fold``), then its record in
    ``fold_record.json`` and in the block ``fold`` of ``d0_driver_<run_id>.json``
    (``write_records``), whatever the outcome (amendment 20, 20.2.2, point 8). ``ok``: D0
    runs on the folded copy. A step that failed or read back wrong is the error exit; a
    deadline or another session error is the session exit."""
    structure: Mapping[str, Any] | None = None
    try:
        structure = d0_driver.make_fold(session, plan, timeouts=timeouts, log=log)
    except SessionError as error:
        structure = getattr(error, "fold_structure", None)
        log("fold_session_error", error_record(error))
        code = EXIT["session"]
    except Exception as error:  # noqa: BLE001 - a COM error, logged
        structure = getattr(error, "fold_structure", None)
        log("fold_unexpected_error", error_record(error))
        code = EXIT["error"]
    else:
        code = EXIT["ok"] if structure["ok"] else EXIT["error"]
    finally:
        write_records(structure)
        log(
            "fold_record",
            {
                "path": str(plan.folder / d0_driver.FOLD_RECORD),
                "ok": bool(structure and structure.get("ok")),
            },
        )
    return code


def stage_d0(
    folder: RunFolder,
    sheet: answer_sheet.AnswerSheet,
    settings: Path,
    log: Log,
    *,
    run_id: str,
    hooks: Hooks | None,
    gate: Gate,
    watchdog: Watchdog,
) -> int:
    from ..settings import loader

    watchdog.stage = "d0"
    script = folder.fork_output_dir / SCRIPT_NAME
    try:
        build = d0_driver.read_fork_build(script)
        ir = load_ir(folder)
        utilities, dT_min = d0_driver.utilities_from_workbook(
            loader.read_workbook(settings)
        )
        basis = d0_driver.load_basis_block(folder.path)
        # the fold first, then every check on the folded record (amendment 20, 20.10,
        # point 11): on a named stop no fold folder is written and no HYSYS starts
        arguments = d0_driver.d0_arguments(
            build, sheet, basis=basis, utilities=utilities, dT_min=dT_min, ir=ir
        )
    except d0_driver.D0DriverStop as stop:
        path = d0_driver.write_questions(folder.path, stop, run_id=run_id)
        log(
            "named_stop",
            {"stop": stop.code, "message": str(stop), "questions": str(path)},
        )
        return EXIT["named_stop"]
    case = find_build_case(folder)
    # a fold: its folder with the folded step 7 and step 9 and its record now, its case
    # after the structure step on HYSYS (20.2.2, points 6 to 8); none: nothing is written
    plan = d0_driver.prepare_fold(folder, run_id, arguments.fold, case=case, ir=ir)
    record_path = folder.path / f"d0_driver_{run_id}.json"
    driver_record = {**arguments.record(), "inputs": {"basis": basis.record()}}

    def write_records(structure: Mapping[str, Any] | None) -> None:
        # the driver record and, with a fold, fold_record.json: one block in both
        if plan is not None:
            driver_record["fold"] = d0_driver.write_fold_record(plan, structure)
        record_path.write_text(
            json.dumps(driver_record, indent=2) + "\n", encoding="utf-8"
        )

    write_records(None)
    log(
        "d0_arguments",
        {
            "record": str(record_path),
            "defaults": arguments.defaults,
            "fork_writes": len(arguments.fork_writes),
            **(
                {}
                if plan is None
                else {"fold": plan.folder_name, "folds": len(plan.fold.folds)}
            ),
        },
    )
    timeouts = D0Timeouts(
        **(hooks.timeouts if hooks and hooks.timeouts else D0_TIMEOUTS)
    )
    # the floor with the fold's deadlines, once the fold is known (24.8, item 2):
    # logged only; the command's line before the stages cannot know the fold
    floor: dict[str, Any] = d0_floor(timeouts, fold=plan is not None)
    left = watchdog.remaining()
    floor["wall_left_s"] = round(left, 1)
    if floor["floor_s"] > left:
        floor["above_wall"] = (
            "the floor is a sum of the deadlines of single calls, not a forecast: it"
            " stands above the wall's time left, so the wall may end a slow D0 before"
            " a step's own deadline does; it refuses nothing"
        )
    log("d0_floor", floor)
    session = (hooks.session_factory if hooks else (lambda lg: HysysSession(log=lg)))(
        log
    )
    watchdog.session = session
    code = EXIT["ok"]
    try:
        watchdog.starting = True
        try:
            session.start()
        except StartRefused as error:
            log("start_refused", {"reason": str(error)})
            code = EXIT["start_refused"]
        except Exception as error:  # noqa: BLE001 - a start timeout, a session error
            log("start_error", error_record(error))
            code = EXIT["session"]
        finally:
            watchdog.starting = False
        if code == EXIT["ok"] and plan is not None:
            code = _fold_on_hysys(session, plan, timeouts, log, write_records)
            if code == EXIT["ok"]:
                # D0 gets the folded copy and the folded files (20.2.2, point 7)
                try:
                    case, ir = plan.case, d0_driver.folded_ir(plan)
                except Exception as error:  # noqa: BLE001 - logged; HYSYS still quits
                    log("fold_files_error", error_record(error))
                    code = EXIT["error"]
        if code == EXIT["ok"]:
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
                # the class and the place of the raise beside the whole text, so that the
                # chain's public stop record names the file and the line (FIX-D0D, task 1)
                log("d0_error", {**error_record(error), "error": str(error)})
                code = EXIT["error"]
            except SessionError as error:
                log("d0_session_error", error_record(error))
                code = EXIT["session"]
            except Exception as error:  # noqa: BLE001 - a COM error, logged
                log("d0_unexpected_error", error_record(error))
                code = EXIT["error"]
            else:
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
        except Exception as error:  # noqa: BLE001 - outranks the stage's code
            log("quit_failed", error_record(error))
            write_hysys_left(
                folder,
                {
                    "by": "quit",
                    "pid": getattr(session, "own_pid", None),
                    "started": getattr(session, "own_started", None),
                    "error": f"{type(error).__name__}: {error}",
                },
            )
            gate.keep_marker(
                "the session's quit failed and its HYSYS may run: see hysys_left.json"
            )
            code = EXIT["hysys_left"]
    return code


def stage_loop(
    folder: RunFolder,
    sheet: answer_sheet.AnswerSheet,
    args: argparse.Namespace,
    log: Log,
    *,
    run_id: str,
    hooks: Hooks | None,
    gate: Gate,
    watchdog: Watchdog,
    seam: Mapping[str, Any] | None = None,
    web: Any = None,
) -> int:
    from . import stage

    fields = dict(hooks.loop or {}) if hooks is not None else {}
    if web is not None:  # --web: the wrapper that the command built (web_seam)
        fields["web"] = web
    if hooks is None:
        # a real run: B-S2's harness with --agents on; the component read through the
        # members probe 20 verified (registry section 31); no gate (the stage no longer
        # accepts)
        from .components import read_properties

        fields["properties"] = read_properties
        fields.update(dict(seam or {}))
    # the free rounds (--free-rounds) and the book (STRUCTURE.md 6.5 and section 9)
    fields.setdefault("free_rounds", args.free_rounds)
    fields.setdefault("drawing_to_builder", bool(args.drawing_to_builder))
    fields.setdefault("book", book_of(args))
    fields.setdefault(
        "session_factory",
        hooks.session_factory if hooks else (lambda lg: HysysSession(log=lg)),
    )
    deps = stage.LoopDeps(
        image=args.image,
        settings=args.settings,
        reactions=fields.pop("reactions", args.reactions),
        **fields,
    )

    def on_left(record: Mapping[str, Any], reason: str) -> None:
        write_hysys_left(folder, record)
        gate.keep_marker(reason)
        left.append(reason)

    left: list[str] = []
    outcome = stage.run_loop_stage(
        folder, sheet, log, run_id=run_id, deps=deps, watchdog=watchdog, on_left=on_left
    )
    if left:
        return EXIT["hysys_left"]
    return EXIT[outcome]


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
        "--reactions",
        type=Path,
        default=None,
        help="the user sheet's reactions.json (a case with a reactor); hashed and passed on",
    )
    parser.add_argument(
        "--account",
        default=None,
        help="the account the session runs under; written into the marker (RULES.md 5)",
    )
    parser.add_argument(
        "--fork-root",
        type=Path,
        default=None,
        help="the checkout from which the fork's pipeline runs (default: this code's);"
        " the main checkout, where the fork finds its key file",
    )
    parser.add_argument(
        "--run-folder",
        type=Path,
        default=None,
        help="default: <main checkout>/runs/new_<case>/<run_id>",
    )
    parser.add_argument(
        "--marker",
        type=Path,
        required=True,
        help="logs/notes_<machine>/HYSYS_IN_USE_<stream>.md",
    )
    parser.add_argument(
        "--deadline-min",
        type=float,
        required=True,
        help="the wall deadline of this invocation, in minutes",
    )
    parser.add_argument("--stage", choices=STAGES, default="all")
    parser.add_argument(
        "--agents",
        choices=("on", "off"),
        default="off",
        help="on: the reader and the values call through B-S2's harness (stage loop)",
    )
    parser.add_argument(
        "--live-llm",
        action="store_true",
        help="with --agents on: the harness's calls are live (it also needs its own switch)",
    )
    parser.add_argument(
        "--free-rounds",
        choices=("on", "off"),
        default="on",
        help="on: when a part of the build fails its pass test, the builder's free rounds"
        " (with --agents on); off: the fixed menu (STRUCTURE.md 6.5)",
    )
    parser.add_argument(
        "--drawing-to-builder",
        action="store_true",
        help="an open-book run: the builder's calls carry the drawing (with --agents on;"
        " RULES.md rule 23, STRUCTURE.md section 9)",
    )
    parser.add_argument(
        "--web",
        action="store_true",
        help="an open-book run: stage loop's web step, the builder's searches through"
        " C-R's web wrapper after the fill (STRUCTURE.md section 9); needs"
        " --web-block-case and --agents on",
    )
    parser.add_argument(
        "--web-block-case",
        type=Path,
        default=None,
        help="with --web, and only with it: the case part of the web block list (format"
        " s2s-web-block-1; amendment 22, 22.6), such as a development case's"
        " web_block.txt; the general part is the wrapper's own",
    )
    parser.add_argument("--fake", action="store_true", help="the stand-in tests only")
    return parser.parse_args(argv)


def book_of(args: argparse.Namespace) -> str:
    """``"open"`` when either switch of an open-book run is on, else ``"closed"``."""
    return "open" if args.drawing_to_builder or args.web else "closed"


def agent_seam(
    folder: RunFolder, *, live: bool, book: str = "closed"
) -> dict[str, Any]:
    """B-S2's harness for the reader, the values call and the builder's free rounds
    (``--agents on``): its ``run_agent`` and one ``AgentContext`` that logs into
    ``<run folder>/agents``, with ``book`` ``"open"`` in an open-book run (then, and only
    then, the harness lets the builder send the drawing). ``--live-llm`` asks for live
    calls; the harness makes them only when its own environment switch is on as well.
    ``builder_try_s``: the harness pin's ``deadline_s`` for ``builder``, the free rounds'
    try length (R39; ``stage.builder_try_s``). Refused when the harness, or its pin read,
    is not on the branch."""
    try:
        from ..agents import _harness
    except ImportError as error:
        raise Refused(
            "--agents on needs B-S2's harness (sketch2sim.optim.agents._harness), which"
            f" is not on this branch: {error}"
        ) from error
    from . import stage  # noqa: PLC0415 - as stage_loop imports it

    try:
        try_s = stage.builder_try_s()
    except stage.HarnessMissing as error:
        raise Refused(f"--agents on: {error}") from error
    extra = {"book": "open"} if book == "open" else {}
    return {
        "run_agent": _harness.run_agent,
        "agent_ctx": _harness.AgentContext(
            log_dir=Path(folder.path) / "agents", live=bool(live), **extra
        ),
        "builder_try_s": try_s,
    }


def web_seam(folder: RunFolder, block_case: Path, hooks: Hooks | None = None) -> Any:
    """The web wrapper of an open-book run (``--web``; amendment 22, 22.6): C-R's
    ``WebWrapper`` over the run folder with both parts of the web block list, the
    general part (``web_block_general.txt``, the wrapper's own default) and the case
    part ``block_case`` (``--web-block-case``); its transport the endpoint's web search
    (C-R's ``EndpointTransport``, live only with the live switch and never under
    pytest). The wrapper writes ``web/block_list.json`` when it starts. A part that it
    refuses (``BlockListRefused``: missing, unreadable or not well formed; its text
    names the part and the line, never an entry) is :class:`Refused`, as is a tree
    without the wrapper. A stand-in test gives ``hooks.web_wrapper``, called as the
    class is, without a transport."""
    if hooks is not None and hooks.web_wrapper is not None:
        make: Callable[..., Any] = hooks.web_wrapper
        extra: dict[str, Any] = {}
    else:
        try:
            from .. import web_wrapper
        except ImportError as error:
            raise Refused(
                "--web needs C-R's web wrapper (sketch2sim.optim.web_wrapper), which is"
                f" not on this tree: {error}"
            ) from error
        make = web_wrapper.WebWrapper
        extra = {"transport": web_wrapper.EndpointTransport()}
    try:
        return make(folder.path, block_case=block_case, **extra)
    except Exception as error:
        if "BlockListRefused" not in {k.__name__ for k in type(error).__mro__}:
            raise
        raise Refused(f"--web-block-case: {type(error).__name__}: {error}") from error


def check_folder_ties(folder: RunFolder, entry: dict[str, Any]) -> None:
    """A run folder holds one case built from one drawing: the first accepted entry of its
    ``command.jsonl`` sets them. Another answer sheet is recorded in ``entry``."""
    path = folder.path / "command.jsonl"
    if not path.exists():
        return
    first = None
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            item = json.loads(line)
        except ValueError:
            continue
        if isinstance(item, dict) and "refused" not in item:
            first = item
            break
    if first is None:
        return
    for key in ("case", "image_sha256"):
        if first.get(key) != entry.get(key):
            raise Refused(
                f"the run folder {folder.path} holds case {first.get('case')!r} built from the image"
                f" {first.get('image_sha256')}; this invocation gives {key} {entry.get(key)!r}"
            )
    if first.get("answers_sha256") != entry.get("answers_sha256"):
        entry["answers_changed_from"] = first.get("answers_sha256")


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
    if not MARKER_NAME.fullmatch(args.marker.name):
        print(
            f"--marker {args.marker} is not named HYSYS_IN_USE_<stream>.md",
            file=sys.stderr,
        )
        return EXIT["refused"]
    if not (math.isfinite(args.deadline_min) and args.deadline_min > 0):
        print(
            f"--deadline-min {args.deadline_min} is not a positive number",
            file=sys.stderr,
        )
        return EXIT["refused"]
    if args.live_llm and args.agents != "on":
        print("--live-llm needs --agents on", file=sys.stderr)
        return EXIT["refused"]
    if args.drawing_to_builder and args.agents != "on":
        print("--drawing-to-builder needs --agents on (the builder)", file=sys.stderr)
        return EXIT["refused"]
    if args.web and args.web_block_case is None:
        print(
            "--web needs --web-block-case PATH, the case part of the web block list"
            " (amendment 22, 22.6)",
            file=sys.stderr,
        )
        return EXIT["refused"]
    if args.web_block_case is not None and not args.web:
        print(
            "--web-block-case is the case part of the web block list: it goes with"
            " --web only",
            file=sys.stderr,
        )
        return EXIT["refused"]
    if args.web and args.agents != "on":
        print(
            "--web needs --agents on (the builder's plan and values calls)",
            file=sys.stderr,
        )
        return EXIT["refused"]
    if args.web and args.stage not in ("loop", "all"):
        print(
            "--web acts in stage loop only (its web step): give --stage loop or all",
            file=sys.stderr,
        )
        return EXIT["refused"]
    for name in ("image", "answers", "settings", "marker"):
        setattr(args, name, getattr(args, name).resolve())
    if args.reactions is not None:
        args.reactions = args.reactions.resolve()
    if args.web_block_case is not None:
        args.web_block_case = args.web_block_case.resolve()
    run_id = new_run_id()
    folder_path = (
        args.run_folder.resolve()
        if args.run_folder
        else main_checkout(root) / "runs" / f"new_{args.case}" / run_id
    )
    folder = RunFolder(folder_path.parent, folder_path.name)
    folder.path.mkdir(parents=True, exist_ok=True)
    log = Log(folder.path / "spec_loop_log.jsonl")
    entry: dict[str, Any] = {
        "run_id": run_id,
        "utc": utc(),
        "argv": list(argv if argv is not None else sys.argv[1:]),
        "case": args.case,
        "stage": args.stage,
        "fake": bool(args.fake),
        "commit": git_commit(root),
        # the code that runs (RULES.md section 6: a run whose path is not under its
        # folder does not count)
        "sketch2sim_file": _sketch2sim_file(),
        "account": args.account,
        "deadline_min": args.deadline_min,
    }
    deadline_s = args.deadline_min * 60.0
    try:
        for name in ("image", "answers", "settings", "reactions"):
            path = getattr(args, name)
            if path is None:
                entry[f"{name}_sha256"] = None
                continue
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
        check_folder_ties(folder, entry)
        entry["agents"], entry["live_llm"] = args.agents, bool(args.live_llm)
        entry["free_rounds"] = args.free_rounds
        entry["book"] = book_of(args)
        entry["drawing_to_builder"] = bool(args.drawing_to_builder)
        if args.web:
            if not args.web_block_case.is_file():
                raise Refused(f"--web-block-case {args.web_block_case} is not a file")
            entry["web"] = True
            entry["web_block_case_sha256"] = sha256_file(args.web_block_case)
        seam = (
            agent_seam(folder, live=args.live_llm, book=book_of(args))
            if args.agents == "on" and args.stage in ("loop", "all") and hooks is None
            else None
        )
        if args.stage in ("d0", "all"):
            # before the fork stage no fold is known: stage d0 logs the floor with a
            # fold's deadlines (its line d0_floor)
            floor = d0_floor(
                D0Timeouts(
                    **(hooks.timeouts if hooks and hooks.timeouts else D0_TIMEOUTS)
                ),
                fold=False,
            )["floor_s"]
            entry["d0_floor_s"] = floor
            if floor > deadline_s:
                entry["wall_below_d0_floor"] = (
                    "the wall deadline may end a slow D0 before a step's own deadline does"
                )
        # the protected cases' folder, found before the marker: a stand-in's, or the
        # one that protected_folder finds in the main checkout (the command names no
        # bench folder: P-S1's count, amendment 28, 28.2)
        protected = hooks.protected if hooks else PROTECTED
        protected_dir = (
            hooks.protected_dir
            if hooks and hooks.protected_dir is not None
            else protected_folder(main_checkout(root), protected)
        )
        # the web wrapper with both parts of the block list, the last check before the
        # marker: a part that it refuses refuses the command (amendment 22, 22.6)
        web = web_seam(folder, args.web_block_case, hooks) if args.web else None
    except (Refused, answer_sheet.AnswerFormatError, OSError, ValueError) as error:
        entry["refused"] = f"{type(error).__name__}: {error}"
        _append(folder.path / "command.jsonl", entry)
        log("refused", {"error": entry["refused"]})
        print(entry["refused"], file=sys.stderr)
        return EXIT["refused"]
    _append(folder.path / "command.jsonl", entry)
    log("command", entry)
    text = marker_text(
        marker_stream(args.marker),
        account=args.account,
        argv=entry["argv"],
        utc=entry["utc"],
        deadline_min=args.deadline_min,
        folder=folder.path,
    )
    code = EXIT["ok"]
    try:
        with Gate(args.marker, protected_dir, protected, log, text) as gate:
            watchdog = Watchdog(
                deadline_s,
                folder=folder,
                log=log,
                gate=gate,
                timer=hooks.timer if hooks else threading.Timer,
                exit_fn=hooks.exit_fn if hooks else os._exit,
                kill_tree=hooks.kill_tree if hooks else None,
            )
            gate.watchdog = watchdog
            watchdog.arm()
            log("wall_deadline_armed", {"seconds": deadline_s})

            def changed_before_next(code: int, stage: str) -> int:
                # RULES.md section 5: hashed after every HYSYS stage; with --stage all a
                # change ends the command before the next stage starts (REVIEW_C's R17)
                if code != EXIT["ok"] or args.stage != "all":
                    return code
                if not gate.hashes_after():
                    return code
                log("protected_changed", {"after": stage, "next_stage": "not started"})
                return EXIT["hash_after"]

            try:
                if args.stage in ("fork", "all"):
                    code = stage_fork(
                        folder,
                        args.image,
                        log,
                        gate=gate,
                        watchdog=watchdog,
                        hooks=hooks,
                        root=root,
                        fork_root=args.fork_root,
                    )
                    code = changed_before_next(code, "fork")
                if code == EXIT["ok"] and args.stage in ("d0", "all"):
                    code = stage_d0(
                        folder,
                        sheet,
                        args.settings,
                        log,
                        run_id=run_id,
                        hooks=hooks,
                        gate=gate,
                        watchdog=watchdog,
                    )
                    code = changed_before_next(code, "d0")
                if code == EXIT["ok"] and args.stage in ("loop", "all"):
                    code = stage_loop(
                        folder,
                        sheet,
                        args,
                        log,
                        run_id=run_id,
                        hooks=hooks,
                        gate=gate,
                        watchdog=watchdog,
                        seam=seam,
                        web=web,
                    )
            except Refused:
                raise
            except Exception as error:  # noqa: BLE001 - the error exit, logged
                log("stage_error", error_record(error))
                code = EXIT["error"]
        if gate.changed:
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


__all__ = ["EXIT", "Hooks", "Watchdog", "WallExit", "main"]
