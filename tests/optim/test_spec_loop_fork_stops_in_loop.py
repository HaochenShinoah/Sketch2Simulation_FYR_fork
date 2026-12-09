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

TYPES_ENTRY = '    "column_distillation": ["distillation"],\n'

BLOCK_UNIT = ("Q13", "U13", "recycle")
BLOCK_LINES = (
    "add_stream('W14', 'N14')",
    "add_stream('W15', 'N15')",
    "connect('Q13', 'W14', 'single_in')",
    "connect('Q13', 'W15', 'single_out')",
)

BLOCK_QUESTION = {
    "id": "q_drawn_recycle_Q13",
    "about": "Q13",
    "unit": "Q13",
    "unit_name": "U13",
    "inlets": ["W14"],
    "outlets": ["W15"],
    "stream_names": {"W14": "N14", "W15": "N15"},
}

SKIP_LINES = (
    "add_unit('Q7', 'U7', TYPES['valve'])",
    "add_stream('W9', 'N9')",
    "skip('Q7', 'W9', 'single-port unit, no free port')",
)


class _Sentinel(d0_driver.D0DriverStop):
    code = "sentinel"


def _rewrite_fork_script(chain, *, block: bool, skips: bool) -> None:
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
    made = _counted_sessions(chain)
    seen: list = []
    real = d0_driver.stop_on_fork_build
    monkeypatch.setattr(
        d0_driver, "stop_on_fork_build", lambda build: seen.append(build) or real(build)
    )
    assert _run_loop(chain) == command.EXIT["ok"]
    assert len(seen) == 1 and len(made) == 1


def test_a_drawn_recycle_block_stops_stage_loop_before_its_session(chain):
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
    _rewrite_fork_script(chain, block=True, skips=True)
    made = _counted_sessions(chain)
    assert _run_loop(chain) == command.EXIT["named_stop"]
    stop = _questions(chain)
    assert stop["stage"] == "loop" and stop["stop"] == "fork_skipped", stop
    assert [q["id"] for q in stop["questions"]] == ["q_skip_Q7_W9"]
    assert made == [] and _work_copies(chain) == []
