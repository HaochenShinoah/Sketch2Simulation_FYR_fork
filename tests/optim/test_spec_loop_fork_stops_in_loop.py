"""Stand-in tests of stage ``loop``'s call of ``d0_driver.stop_on_fork_build`` (amendment
26, 26.6, item 5; B-S1's part beside the third helper session's patch H11).

One helper holds the named stops of the fork's build itself: ``fork_skipped``, then
``drawn_recycle``. Stage ``d0`` calls it in ``d0_arguments`` (its tests are in
``test_spec_loop_drawing_stops.py``). Stage ``loop`` calls it after it has read the fork
record (:func:`stage.fork_record`: the build as stage ``d0`` checked it, through the fold)
and before its session.

The chain runs ``--stage fork`` and ``--stage d0`` on the crop-shaped stand-in (the fixture
``chain`` of ``test_spec_loop_stage.py``). A direct ``--stage loop`` on an older folder
takes the newest D0 record with no check of the build that made it (26.6, note 2). So two
tests write the fork's script again after stage ``d0``, with what stage ``d0`` stops on: a
Recycle block that the drawing holds, and a stream that the script skipped. Each such run
ends at the exit ``named_stop`` with ``questions.json`` of stage ``loop``: the session
factory is never called and no working copy is made. Neutral keys and names only (Q7, Q13;
W9, W14, W15; U7, U13; N9, N14, N15). No HYSYS, no model call.
"""

from __future__ import annotations

import json
from pathlib import Path

from sketch2sim.optim import run_folder
from sketch2sim.optim.spec_loop import __main__ as command
from sketch2sim.optim.spec_loop import d0_driver
from sketch2sim.optim.spec_loop import stage as stg

from . import b_s1_helpers as helpers
from . import test_spec_loop_stage as stage_tests
from .standin_fork_build import no_real_hysys  # noqa: F401 - the autouse guard

chain = stage_tests.chain
"""The fixture of ``test_spec_loop_stage.py``: stages fork and d0 run, stage loop's hooks."""

TYPES_ENTRY = '    "column_distillation": ["distillation"],\n'
"""The last entry of the stand-in script's ``TYPES``; the fork template's own entry for a
Recycle block, ``"recycle": ["recycle"]``, is put after it."""

BLOCK_UNIT = ("Q13", "U13", "recycle")
BLOCK_LINES = (
    "add_stream('W14', 'N14')",
    "add_stream('W15', 'N15')",
    "connect('Q13', 'W14', 'single_in')",
    "connect('Q13', 'W15', 'single_out')",
)
"""A Recycle block Q13 (U13) that the drawing holds, from the stream W14 to W15."""

BLOCK_QUESTION = {
    "id": "q_drawn_recycle_Q13",
    "about": "Q13",
    "unit": "Q13",
    "unit_name": "U13",
    "inlets": ["W14"],
    "outlets": ["W15"],
    "stream_names": {"W14": "N14", "W15": "N15"},
}
"""The block's question, without its ``asked``."""

SKIP_LINES = (
    "add_unit('Q7', 'U7', TYPES['valve'])",
    "add_stream('W9', 'N9')",
    "skip('Q7', 'W9', 'single-port unit, no free port')",
)
"""A valve Q7 (U7) and a stream W9 (N9) that the fork's script left unconnected, with one
of the fork template's own reasons."""


class _Sentinel(d0_driver.D0DriverStop):
    code = "sentinel"


def _rewrite_fork_script(chain, *, block: bool, skips: bool) -> None:
    """The run folder's fork script, written again after stage d0 with the block, the skip
    or both."""
    script = Path(chain.folder) / run_folder.FORK_OUTPUT_DIR / d0_driver.SCRIPT_NAME
    assert script.is_file(), script
    text = helpers.crop_script(
        extra_units=(BLOCK_UNIT,) if block else (),
        extra_lines=(*(BLOCK_LINES if block else ()), *(SKIP_LINES if skips else ())),
    )
    assert text.count(TYPES_ENTRY) == 1
    script.write_text(
        text.replace(TYPES_ENTRY, TYPES_ENTRY + '    "recycle": ["recycle"],\n'),
        encoding="utf-8",
    )


def _counted_sessions(chain) -> list:
    """Stage loop's session factory, counted: each call adds its log to the list."""
    made: list = []
    factory = chain.hooks.loop["session_factory"]
    chain.hooks.loop["session_factory"] = lambda log: made.append(log) or factory(log)
    return made


def _run_loop(chain) -> int:
    return command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)


def _questions(chain) -> dict:
    return json.loads((chain.folder / "questions.json").read_text(encoding="utf-8"))


def _work_copies(chain) -> list[Path]:
    return list((chain.folder / "loop").glob("*/work.hsc"))


def test_stage_loop_calls_the_helper_on_the_fork_record_before_its_session(
    chain, monkeypatch
):
    """Rule (26.6, item 5): stage loop calls ``d0_driver.stop_on_fork_build`` once, on the
    build that :func:`stage.fork_record` gave back, after that read and before its
    session. A stop that the helper raises ends the stage there: the exit ``named_stop``,
    ``questions.json`` of stage loop with the helper's stop, no session and no working
    copy."""
    made = _counted_sessions(chain)
    read: list = []
    seen: list = []
    fork_record = stg.fork_record

    def reading(*args, **kwargs):
        read.append(fork_record(*args, **kwargs))
        return read[-1]

    def helper(build):
        seen.append((build, len(read), len(made)))
        raise _Sentinel("the stand-in helper", [{"id": "q_sentinel", "about": "Q0"}])

    monkeypatch.setattr(stg, "fork_record", reading)
    monkeypatch.setattr(d0_driver, "stop_on_fork_build", helper)
    assert _run_loop(chain) == command.EXIT["named_stop"]
    stop = _questions(chain)
    assert stop["stage"] == "loop" and stop["stop"] == "sentinel", stop
    ((build, reads, sessions),) = seen
    assert reads == 1 and build is read[0][0] and sessions == 0
    assert made == [] and _work_copies(chain) == []


def test_a_fork_build_without_either_stop_goes_on_to_the_session(chain, monkeypatch):
    """The control (26.6, item 4: a record whose Recycles are all D0's own passes): on the
    crop's own build the helper is called once and raises nothing, and the stage goes on
    to its session and ends ``ok``."""
    made = _counted_sessions(chain)
    seen: list = []
    real = d0_driver.stop_on_fork_build
    monkeypatch.setattr(
        d0_driver, "stop_on_fork_build", lambda build: seen.append(build) or real(build)
    )
    assert _run_loop(chain) == command.EXIT["ok"]
    assert len(seen) == 1 and len(made) == 1


def test_a_drawn_recycle_block_stops_stage_loop_before_its_session(chain):
    """Rule (26.6, items 4 and 5, through the command): a fork build that holds a Recycle
    block, written after stage d0 as on an older folder, stops stage loop with
    ``drawn_recycle`` and the block's question, before its session."""
    _rewrite_fork_script(chain, block=True, skips=False)
    made = _counted_sessions(chain)
    assert _run_loop(chain) == command.EXIT["named_stop"]
    stop = _questions(chain)
    assert stop["stage"] == "loop" and stop["stop"] == "drawn_recycle", stop
    questions = [
        {k: v for k, v in q.items() if k != "asked"} for q in stop["questions"]
    ]
    assert questions == [BLOCK_QUESTION]
    assert made == [] and _work_copies(chain) == []


def test_a_skipped_stream_stops_stage_loop_first(chain):
    """Rule (26.6, item 5: ``fork_skipped``, then ``drawn_recycle``): with a skip and a block
    in the fork's build, stage loop stops ``fork_skipped`` with the skip's question,
    before its session."""
    _rewrite_fork_script(chain, block=True, skips=True)
    made = _counted_sessions(chain)
    assert _run_loop(chain) == command.EXIT["named_stop"]
    stop = _questions(chain)
    assert stop["stage"] == "loop" and stop["stop"] == "fork_skipped", stop
    assert [q["id"] for q in stop["questions"]] == ["q_skip_Q7_W9"]
    assert made == [] and _work_copies(chain) == []
