"""The HYSYS processes on this machine, and the start check of ``HysysSession``.

Decision 16 (plan section 9.7; facts file section 16): ``tasklist`` lists the
``AspenHysys.exe`` entries, and one ``Get-Process`` call reads the thread count and the
start time of each. An entry with at least one thread is running. An entry with no
thread is not a running HYSYS: probe 13 listed two such entries (32 K of memory). Its
script's note takes them for processes that have ended and whose entries Windows keeps
while another process holds a handle to them, and says that they cannot be closed or
killed; neither is a result of probe 13 (facts file section 16, row "start check"). In
the code review of 2026-11-27 an exited process (not HYSYS) whose handle was still held
was not listed by ``tasklist`` at all, so what these entries are is not known. Such an
entry is logged (``ended_listed``), never touched, and left out when the session
identifies its own new process. The session refuses to start when any entry is
running, when ``tasklist`` fails, or when the thread count of a listed entry cannot be
read. The same check runs before each restart.

A process is known by its PID and its start time (a Windows FILETIME in UTC, read in the
same ``Get-Process`` call). :meth:`ProcessTable.kill` ends a PID only while it is still
an AspenHysys.exe with the start time the session recorded, so a PID that Windows has
handed to another process, another AspenHysys.exe included, is not hit; the image filter
of ``taskkill`` alone keeps only a PID taken by another program from being hit. The one
gap left is the moment between that check and ``taskkill``, which cannot filter on a
start time. When the identity cannot be checked (the start time cannot be read, or
``Get-Process`` fails), nothing is killed.

:class:`WindowsProcessTable` is the real table, built on the calls of probe 13
(``tools/hysys_probes/hysys_cs4_segments_stages.py``, the functions ``hysys_pids``,
``ended_listed`` and ``kill_recorded``), with two changes to its ``Get-Process`` call,
both checked on this machine on 2026-11-27 against processes other than HYSYS (no
AspenHysys.exe ran): it also writes the start time, left empty where it cannot be read
(as for a protected process), and it filters the name with ``Where-Object``, because
``Get-Process -Name`` exits with code 1 when no process of that name is left, which would
make a kill of a process that has already gone read as a failure. Neither change has run
against an AspenHysys.exe. The session takes any object with the same three methods, so
that it is tested against a stand-in without Windows or HYSYS.
"""

from __future__ import annotations

import re
import subprocess
from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field
from typing import Protocol

IMAGE = "AspenHysys.exe"
_TASKLIST = ["tasklist", "/FI", f"IMAGENAME eq {IMAGE}", "/FO", "CSV"]
# one call: the PID, the thread count and the start time of each AspenHysys process; a
# start time that cannot be read is left empty
_ENTRIES = (
    "Get-Process | Where-Object { $_.ProcessName -eq 'AspenHysys' } | ForEach-Object { "
    "$t = ''; try { $t = $_.StartTime.ToFileTimeUtc() } catch {}; "
    "'{0},{1},{2}' -f $_.Id, $_.Threads.Count, $t }"
)
_ENTRY_LINE = re.compile(r"([0-9]+),([0-9]+),([0-9]*)")


class ProcessTableError(RuntimeError):
    """A listing that could not be made or read; the reason is the message."""


@dataclass(frozen=True)
class Entry:
    """What ``Get-Process`` reports for one AspenHysys.exe: its thread count, and its start
    time as a Windows FILETIME in UTC (None when it could not be read)."""

    threads: int
    started: int | None = None


class ProcessTable(Protocol):
    def listed(self) -> frozenset[int]:
        """The PIDs ``tasklist`` lists for AspenHysys.exe; raises ProcessTableError when
        the listing fails (a failure is never read as 'none running', probe 11)."""

    def entries(self, pids: Iterable[int]) -> dict[int, Entry]:
        """The thread count and the start time of each PID that Windows reports, from one
        call; a PID missing from the result could not be read, and a start time of None
        could not be read. Raises ProcessTableError when the call fails."""

    def kill(self, pid: int, started: int) -> bool:
        """End that PID only while it is still an AspenHysys.exe that started at
        ``started``. True when the process was ended or was already gone (it no longer
        runs under that PID, which may now belong to another process: that one is not
        touched); False otherwise, above all when the identity cannot be checked, and
        then nothing is killed. Never raises."""


def parse_tasklist_csv(text: str) -> tuple[frozenset[int], tuple[str, ...]]:
    """The PIDs and the raw rows of ``tasklist /FO CSV`` output for AspenHysys.exe."""
    rows = tuple(line for line in text.splitlines() if line.startswith(f'"{IMAGE}"'))
    try:
        pids = frozenset(int(line.split('","')[1]) for line in rows)
    except (IndexError, ValueError) as error:
        raise ProcessTableError(f"tasklist output not understood: {error}") from error
    return pids, rows


def parse_entries(text: str) -> dict[int, Entry]:
    """``<pid>,<threads>,<start time>`` lines, as the Get-Process call writes them; an
    empty start time could not be read. A line of any other form is left out, so its PID
    reads as one whose thread count could not be read."""
    entries = {}
    for line in text.splitlines():
        match = _ENTRY_LINE.fullmatch(line.strip())
        if match:
            pid, threads, started = match.groups()
            entries[int(pid)] = Entry(int(threads), int(started) if started else None)
    return entries


class WindowsProcessTable:
    """``tasklist``, ``Get-Process`` and ``taskkill``, as probe 13 called them, with the
    start time added (module docstring)."""

    def __init__(self, timeout_s: float = 60.0) -> None:
        self.timeout_s = timeout_s
        self.last_rows: tuple[str, ...] = ()

    def _run(self, command: list[str]) -> str:
        try:
            done = subprocess.run(
                command, capture_output=True, timeout=self.timeout_s, check=False
            )
        except (OSError, subprocess.SubprocessError) as error:
            raise ProcessTableError(f"{command[0]} failed: {error}") from error
        if done.returncode != 0:
            raise ProcessTableError(f"{command[0]} exit code {done.returncode}")
        return done.stdout.decode("mbcs", "replace")

    def listed(self) -> frozenset[int]:
        pids, rows = parse_tasklist_csv(self._run(_TASKLIST))
        self.last_rows = rows  # the memory column tells an ended process apart (32 K)
        return pids

    def entries(self, pids: Iterable[int]) -> dict[int, Entry]:
        wanted = set(pids)
        if not wanted:
            return {}
        text = self._run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", _ENTRIES]
        )
        return {p: e for p, e in parse_entries(text).items() if p in wanted}

    def kill(self, pid: int, started: int) -> bool:
        """Check the identity through ``Get-Process``, then ``taskkill`` the PID with the
        image filter of probe 13. With these filters ``taskkill`` exits with code 0 when it
        ended the process or nothing matched, and with 1 when a matched process could not
        be ended (checked in the code review of 2026-11-27 on processes a script started,
        not on HYSYS)."""
        try:
            entry = self.entries([pid]).get(pid)
        except ProcessTableError:
            return False  # the identity cannot be checked: nothing is killed
        if entry is None or entry.threads == 0:
            return True  # no running AspenHysys.exe has this PID any more
        if entry.started is None:
            return False  # the identity cannot be checked: nothing is killed
        if entry.started != started:
            return True  # another AspenHysys.exe has this PID now; the own one is gone
        try:
            done = subprocess.run(
                [
                    "taskkill",
                    "/F",
                    "/FI",
                    f"PID eq {pid}",
                    "/FI",
                    f"IMAGENAME eq {IMAGE}",
                ],
                capture_output=True,
                timeout=self.timeout_s,
                check=False,
            )
        except (OSError, subprocess.SubprocessError):
            return False
        return done.returncode == 0


@dataclass(frozen=True)
class Census:
    """What the table showed at one moment: every listed PID sorted into running
    (a thread or more), ended (no thread) and unreadable (no count), the start time of
    each listed PID whose start time could be read, or the reason the listing failed."""

    listed: frozenset[int]
    running: frozenset[int]
    ended: frozenset[int]
    unreadable: frozenset[int]
    error: str | None = None
    started: Mapping[int, int] = field(default_factory=dict, hash=False)

    @property
    def may_start(self) -> bool:
        """Decision 16: nothing running, nothing unreadable, and the listing worked."""
        return self.error is None and not self.running and not self.unreadable

    def refusal(self) -> str:
        if self.error is not None:
            return f"the HYSYS processes could not be listed ({self.error}); nothing is started"
        parts = []
        if self.running:
            parts.append(
                f"AspenHysys.exe is running (PID {', '.join(map(str, sorted(self.running)))})"
            )
        if self.unreadable:
            parts.append(
                "the thread count of a listed AspenHysys.exe could not be read "
                f"(PID {', '.join(map(str, sorted(self.unreadable)))}), so it is counted as running"
            )
        return "; ".join(parts) + ". Close HYSYS and start again."


def census(table: ProcessTable) -> Census:
    """Sort the listed AspenHysys.exe entries by their thread counts (decision 16)."""
    empty = frozenset()
    try:
        listed = frozenset(table.listed())
    except ProcessTableError as error:
        return Census(empty, empty, empty, empty, error=str(error))
    if not listed:
        return Census(listed, empty, empty, empty)
    try:
        entries = table.entries(listed)
    except ProcessTableError:
        return Census(listed, empty, empty, listed)
    read = {p: entries[p] for p in listed if p in entries}
    running = frozenset(p for p, e in read.items() if e.threads >= 1)
    ended = frozenset(p for p, e in read.items() if e.threads == 0)
    unreadable = listed - running - ended
    started = {p: e.started for p, e in read.items() if e.started is not None}
    return Census(listed, running, ended, unreadable, started=started)
