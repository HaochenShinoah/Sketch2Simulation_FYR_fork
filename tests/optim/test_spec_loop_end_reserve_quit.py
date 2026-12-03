"""Amendment 26, 26.9, item 4: ``stage.END_RESERVE_S`` covers each command of the process
table on the worst path of the session's quit.

Stage ``loop`` keeps ``END_RESERVE_S`` from the wall deadline after the loop. It covers the
save of ``built.hsc`` and the close (each under ``stage.OPEN_S``), the export
(``stage.EXPORT_MEASURED_S``) and the quit in the stage's ``finally``
(``HysysSession.quit`` on its defaults, as the command builds the session). The quit's
worst path:
- ``Quit`` does not return. At ``quit_wait_s`` its watchdog kills the own process through
  the table: ``Get-Process`` checks the identity, then ``taskkill``.
- The process is still listed, so the session waits up to ``kill_wait_s`` for it to leave.
  It looks every ``poll_s``; each look is a census, ``tasklist`` then ``Get-Process``.
- It kills the process once more, two commands again, and waits as before.
Each command may run up to the table's own timeout (``WindowsProcessTable.timeout_s``) and
still answer.

The test drives the real code of ``HysysSession`` and ``WindowsProcessTable`` on a
stand-in clock, timer and ``subprocess.run``: no command runs, no process starts. Every
command answers at its timeout and the process stays listed, so the run takes the path
above and counts its commands. A wait can last longer than in this run: its last look
may start up to ``poll_s`` after the wait has ended. So the bound adds each wait's own
length and ``poll_s``.

A stated limit stays: when the watchdog's kill fails while ``Quit`` does not return,
nothing bounds the quit, and the wall ends the run (exit 11).
"""

from __future__ import annotations

import inspect
import subprocess

import pytest

from sketch2sim.optim.hysys import HysysSession, SessionError
from sketch2sim.optim.hysys import processes as pr
from sketch2sim.optim.hysys.processes import WindowsProcessTable as RealTable
from sketch2sim.optim.spec_loop import stage

from .fake_hysys import no_real_hysys  # noqa: F401 - the autouse guard

PID, STARTED = 4242, 133000000000000000
"""A made-up PID and start time (a Windows FILETIME) of the session's own process."""


def _default(callable_: object, name: str) -> float:
    return float(inspect.signature(callable_).parameters[name].default)


class _Clock:
    def __init__(self) -> None:
        self.t = 0.0

    def __call__(self) -> float:
        return self.t

    def sleep(self, seconds: float) -> None:
        self.t += seconds


class _Timers:
    """``threading.Timer`` of the stand-in: it is made and started, and fires only when
    the stand-in HYSYS lets it (``fire``), at its own time on the stand-in clock."""

    def __init__(self, clock: _Clock) -> None:
        self.clock, self.made = clock, []

    def __call__(self, seconds, function):
        timer = type("Timer", (), {})()
        timer.seconds, timer.function = seconds, function
        timer.start = timer.cancel = lambda: None
        self.made.append(timer)
        return timer

    def fire(self) -> None:
        timer = self.made[-1]
        self.clock.t += timer.seconds
        timer.function()


class _HungApp:
    """``Quit`` does not return until its watchdog has acted, then raises, as a call on a
    killed server does."""

    def __init__(self, timers: _Timers) -> None:
        self.timers = timers

    def Quit(self) -> None:  # noqa: N802 - the COM member's name
        self.timers.fire()
        raise OSError("the server ended while Quit waited")


@pytest.fixture
def worst_quit(monkeypatch):
    """The quit on its worst path: the commands it ran, the time it took on the stand-in
    clock, and the session's defaults."""
    clock = _Clock()
    timeout = _default(RealTable.__init__, "timeout_s")
    commands: list[str] = []

    def run(command, *, capture_output, timeout, check):
        kind = {"tasklist": "tasklist", "powershell": "Get-Process"}.get(
            command[0], command[0]
        )
        assert kind in ("tasklist", "Get-Process", "taskkill"), command
        commands.append(kind)
        clock.t += timeout  # each command answers at its timeout
        out = {
            "tasklist": f'"{pr.IMAGE}","{PID}","Console","1","1,234 K"\r\n',
            "Get-Process": f"{PID},57,{STARTED}\r\n",
            "taskkill": "",  # reported done; the process stays listed (the worst path)
        }[kind]
        return subprocess.CompletedProcess(command, 0, out.encode("mbcs"), b"")

    monkeypatch.setattr(pr.subprocess, "run", run)
    timers = _Timers(clock)
    session = HysysSession(
        processes=RealTable(), clock=clock, sleep=clock.sleep, timer=timers
    )
    session.app = _HungApp(timers)
    session.own_pid, session.own_started = PID, STARTED
    with pytest.raises(SessionError, match="could not be ended"):
        session.quit()
    defaults = {
        name: _default(HysysSession.__init__, name)
        for name in ("quit_wait_s", "kill_wait_s", "poll_s")
    }
    return commands, clock.t, timeout, defaults


def test_a26_the_worst_quit_runs_eight_commands_of_the_process_table(worst_quit):
    """The worst path of the quit, as the code runs it: the watchdog's kill (Get-Process,
    taskkill); a wait (tasklist, Get-Process); a second kill; a second wait."""
    commands, seconds, timeout, defaults = worst_quit
    kill, look = ["Get-Process", "taskkill"], ["tasklist", "Get-Process"]
    assert commands == kill + look + kill + look
    assert seconds == defaults["quit_wait_s"] + len(commands) * timeout


def test_a26_the_end_reserve_covers_each_command_of_the_worst_quit(worst_quit):
    """26.9, item 4: the reserve covers the save and the close, the export, and the worst
    quit with each command of the table at its timeout. Each of the two waits may run its
    own length and ``poll_s`` before its last look starts."""
    commands, seconds, timeout, defaults = worst_quit
    waits = 2 * (defaults["kill_wait_s"] + defaults["poll_s"])
    quit_s = seconds + waits
    needed = 2 * stage.OPEN_S + quit_s + stage.EXPORT_MEASURED_S
    assert stage.END_RESERVE_S >= needed, (
        f"END_RESERVE_S {stage.END_RESERVE_S} s against the save and the close"
        f" {2 * stage.OPEN_S} s + the worst quit {quit_s} s ({len(commands)} commands of"
        f" up to {timeout} s each) + the export {stage.EXPORT_MEASURED_S} s = {needed} s"
    )
