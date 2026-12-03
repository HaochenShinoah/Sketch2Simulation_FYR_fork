"""Stand-in tests of the command's stop when a protected case changes during a HYSYS stage
(REVIEW_C's R17; amendment 21A, 21A.6, item 13).

``RULES.md``, section 5: the two protected cases are hashed before and after every HYSYS
stage, and a mismatch stops the run. The command's gate hashes them before its first stage
and holds them against the values it is given (a mismatch is refused before any stage).
After the stages, a hash that changed is exit 5 (``hash_after``). R17: no test changed a
protected file during a stage, so a ``Gate.hashes_after`` that always said "unchanged", or
a ``main`` that did not turn a change into exit 5, passed every test.

Here a stand-in changes a protected file while a stage runs: the fork's build, D0's
session factory or the loop's session factory. Each test asserts exit 5 and no accepted
record, that is, no later stage takes what that stage wrote:
- in one invocation of ``--stage all`` the hashes are checked again after each HYSYS stage
  that another follows, so the next stage does not start;
- every later invocation on the folder is refused at the gate while the hash differs from
  the given value, so no stage takes the record then either.
Made-up protected files in the test's own folder; no HYSYS, no model call.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from sketch2sim.optim.spec_loop import __main__ as command

from . import test_spec_loop_command as command_tests
from . import test_spec_loop_stage as stage_tests
from .standin_fork_build import no_real_hysys  # noqa: F401 - the autouse guard

setup = command_tests.setup
"""The fixture of ``test_spec_loop_command.py``: the hooks of stages fork and d0, and a
run folder that holds nothing yet."""

chain = stage_tests.chain
"""The fixture of ``test_spec_loop_stage.py``: stages fork and d0 run, stage loop's hooks."""


def _events(folder: Path, name: str) -> list[dict]:
    lines = (folder / "spec_loop_log.jsonl").read_text(encoding="utf-8").splitlines()
    return [e for e in map(json.loads, lines) if e["event"] == name]


def _changer(
    protected_dir: Path, protected: dict[str, str], done: list[str], when: str
):
    """A function that changes one protected file once (it appends bytes to it)."""
    target = Path(protected_dir) / sorted(protected)[0]

    def change() -> None:
        if not done:
            target.write_bytes(target.read_bytes() + b" changed during a stage")
            done.append(when)

    return change


@pytest.mark.parametrize("during", ["fork", "d0"])
def test_a_change_during_a_stage_of_stage_all_is_exit_5_and_the_next_stage_never_starts(
    setup, during
):
    """Rule (RULES.md, section 5; R17): a protected file that changes during the fork's
    build or during D0's session ends ``--stage all`` with exit 5 after that stage. The
    next stage does not start: after the fork no D0 record is written; after D0 stage loop
    makes no folder. The log's ``protected_after`` entries are the check after each stage
    that ended ``ok`` up to the change, then the gate's own at its close; the first that is
    not equal is the one after the stage in which the file changed, and
    ``protected_changed`` names that stage. Then every later invocation on the folder is
    refused at the gate, and still no stage loop folder is made."""
    tmp_path, hooks, world, folder, marker, argv = setup
    done: list[str] = []
    change = _changer(hooks.protected_dir, hooks.protected, done, during)
    if during == "fork":
        fork_build = hooks.fork_build

        def build(*args, **kwargs):
            fork_build(*args, **kwargs)
            change()

        hooks.fork_build = build
    else:
        factory = hooks.session_factory

        def session(log):
            change()
            return factory(log)

        hooks.session_factory = session

    code = command.main([*argv, "--stage", "all"], hooks=hooks)

    assert done == [during]
    assert code == command.EXIT["hash_after"] == 5
    assert not (folder / "loop").exists()
    if during == "fork":
        assert not list(folder.glob("d0/*/d0_record.json"))
    after = [e["equal"] for e in _events(folder, "protected_after")]
    assert after == ([False, False] if during == "fork" else [True, False, False])
    assert [e["after"] for e in _events(folder, "protected_changed")] == [during]
    again = command.main([*argv, "--stage", "loop"], hooks=hooks)
    assert again == command.EXIT["refused"]
    assert not (folder / "loop").exists()


def test_a_change_during_stage_loop_is_exit_5_and_no_later_stage_starts(chain):
    """Rule (RULES.md, section 5; R17): a protected file that changes during stage loop's
    session ends the invocation with exit 5, and the log's last ``protected_after`` says
    the hashes are not equal. A later ``--stage loop`` on the folder is refused at the
    gate and makes no second loop folder, so nothing takes the first one's record."""
    done: list[str] = []
    change = _changer(chain.hooks.protected_dir, chain.hooks.protected, done, "loop")
    factory = chain.hooks.loop["session_factory"]

    def session(log):
        change()
        return factory(log)

    chain.hooks.loop["session_factory"] = session

    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)

    assert done == ["loop"]
    assert code == command.EXIT["hash_after"] == 5
    runs = sorted((chain.folder / "loop").iterdir())
    assert len(runs) == 1
    assert _events(chain.folder, "protected_after")[-1]["equal"] is False
    again = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    assert again == command.EXIT["refused"]
    assert sorted((chain.folder / "loop").iterdir()) == runs
