"""Task H10 of B-S1's helper sessions (amendment 22, 22.8, items 4 and 9; 22.4, item 5):
the stand-in test of ``stage.END_RESERVE_S``.

The interface is B-S1's (``B-S1.md``, section H10, at cbd074b). The end reserve is what
stage ``loop`` keeps from the wall deadline after the loop. It must cover the save of
``built.hsc``, the close of the case, a worst quit of the session and the export, which has
no deadline of its own. Each term is read from the code. The test reads the new constant
``stage.EXPORT_MEASURED_S`` with ``getattr``, so on the code before it the test fails at
its own assertion. No HYSYS, no model call.
"""

from __future__ import annotations

import inspect

from sketch2sim.optim.hysys import HysysSession
from sketch2sim.optim.spec_loop import stage

EXPORT_SPAN_S = 0.311
"""What runs after the save of ``built.hsc`` with no deadline of its own, as B-S1 measured
it in its task 7 (``B-S1.md``, section H10): from the event ``save_as`` (t 107.597 s) to
the event ``built`` (t 107.908 s) of loop run 20261202T234216Z-9b8344, in
``runs\\new_p5_20261202T2313Z\\spec_loop_log.jsonl`` on machine B. The span holds the
lookup, the export parts, the done read, the close and the hash of ``built.hsc``. The close
is counted again under its own deadline, on the safe side. A run folder is not in git, so
no test reads it."""


def _session_default(name: str) -> float:
    """A default of ``HysysSession.__init__``. Stage ``loop``'s command builds its session
    with the defaults (``HysysSession(log=lg)`` in ``spec_loop/__main__.py``)."""
    return float(inspect.signature(HysysSession.__init__).parameters[name].default)


def test_the_end_reserve_covers_the_save_the_close_a_worst_quit_and_the_export():
    # The save of built.hsc and the close of the case each run under
    # session.deadline(stage.OPEN_S).
    save_and_close = 2 * stage.OPEN_S
    # A worst quit: Quit under its watchdog for up to quit_wait_s, then up to quit_wait_s
    # for the process to leave after a Quit that returned, then a kill and up to
    # kill_wait_s (HysysSession._end_own_process). The process table's own commands are
    # not counted (amendment 22, 22.4, item 5; B-S1.md, section H10).
    worst_quit = 2 * _session_default("quit_wait_s") + _session_default("kill_wait_s")
    export = getattr(stage, "EXPORT_MEASURED_S", None)
    needed = save_and_close + worst_quit + (EXPORT_SPAN_S if export is None else export)
    today = (
        f"END_RESERVE_S {stage.END_RESERVE_S} s against the save and the close"
        f" {save_and_close} s + a worst quit {worst_quit} s + the export"
        f" {EXPORT_SPAN_S if export is None else export} s = {needed} s"
    )
    assert export is not None and export >= EXPORT_SPAN_S, (
        f"stage.EXPORT_MEASURED_S is {export!r}: it is the export's measured time, at"
        f" least {EXPORT_SPAN_S} s; {today}"
    )
    assert stage.END_RESERVE_S >= needed, today
