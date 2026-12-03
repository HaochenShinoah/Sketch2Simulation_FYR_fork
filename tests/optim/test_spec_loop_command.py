"""Stand-in tests of the spec loop's command (stream B-S1, step 9; amendment 4, items 3 and 9).

``python -m sketch2sim.optim.spec_loop`` with ``--fake``: the fork stage writes the
crop-shaped stand-in build, and D0 runs on ``standin_fork_build.StandinHysys`` holding it.
``--stage d0 --fake`` runs end to end before the loop exists. No HYSYS, no model call.
"""

from __future__ import annotations

import hashlib
import importlib
import json
from pathlib import Path

import pytest

from sketch2sim.optim.completion_run import read_block
from sketch2sim.optim.settings import loader
from sketch2sim.optim.spec_loop import __main__ as command

from . import b_s1_helpers as helpers
from .standin_fork_build import (
    STARTED,
    ManualTimers,
    no_real_hysys,  # noqa: F401 - the autouse guard
)

ROOT = Path(__file__).resolve().parents[2]
ORACLE2 = ROOT / "docs" / "optimization" / "sprint" / "oracle2"


def _harness_importable() -> bool:
    """Whether B-S2's harness is on this tree (it is on an integrated tree, not on
    B-S1's own branch): the command's ``agent_seam`` imports it the same way."""
    try:
        importlib.import_module("sketch2sim.optim.agents._harness")
    except ImportError:
        return False
    return True


HARNESS_ON_TREE = _harness_importable()


def _files(root: Path) -> set[str]:
    return {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}


@pytest.fixture
def setup(tmp_path):
    protected_dir = tmp_path / "protected"
    protected_dir.mkdir()
    protected = {}
    for name in command.PROTECTED:
        data = f"made-up {name}".encode()
        (protected_dir / name).write_bytes(data)
        protected[name] = hashlib.sha256(data).hexdigest()
    world, factory = helpers.crop_world()
    hooks = command.Hooks(
        fork_build=helpers.write_crop_build,
        session_factory=factory,
        process_table=world.table,
        protected_dir=protected_dir,
        protected=protected,
        timeouts={k: 60.0 for k in command.D0_TIMEOUTS},
    )
    folder = tmp_path / "runs" / "new_oracle2" / "r1"
    marker = tmp_path / "logs" / "notes_B" / "HYSYS_IN_USE_B-S1.md"
    argv = [
        "--case",
        "oracle2",
        "--image",
        str(ORACLE2 / "cs4_separation.png"),
        "--answers",
        str(ORACLE2 / "answers.json"),
        "--settings",
        str(loader.TEMPLATE_PATH),
        "--run-folder",
        str(folder),
        "--marker",
        str(marker),
        "--deadline-min",
        "30",
        "--fake",
    ]
    return tmp_path, hooks, world, folder, marker, argv


def _log(folder: Path) -> list[dict]:
    return [
        json.loads(x)
        for x in (folder / "spec_loop_log.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]


def test_stage_d0_runs_end_to_end_on_the_stand_in(setup):
    tmp_path, hooks, world, folder, marker, argv = setup
    assert command.main([*argv, "--stage", "fork"], hooks=hooks) == command.EXIT["ok"]
    assert command.main([*argv, "--stage", "d0"], hooks=hooks) == command.EXIT["ok"]
    records = list((folder / "d0").glob("*/d0_record.json"))
    assert len(records) == 1
    record = json.loads(records[0].read_text(encoding="utf-8"))
    assert record["preflight"]["passed"] is True
    driver = list(folder.glob("d0_driver_*.json"))
    assert len(driver) == 1
    arguments = json.loads(driver[0].read_text(encoding="utf-8"))
    assert (
        arguments["package"] == "SRK" and arguments["columns"]["T-101"]["stages"] == 25
    )
    # P3's pass rule: D0 executed the basis block's own block (R-S1's request 13 (b))
    basis = next((folder / "basis").glob("*/basis_block.json"))
    block = json.loads(basis.read_text(encoding="utf-8"))["block"]
    assert record["inputs"]["hashes"]["completion_block"] == read_block(block).sha256
    events = [e["event"] for e in _log(folder)]
    assert events.count("marker_written") == 2 and events.count("marker_removed") == 2
    assert not marker.exists()
    lines = (folder / "command.jsonl").read_text(encoding="utf-8").splitlines()
    assert [json.loads(x)["stage"] for x in lines] == ["fork", "d0"]
    assert all(json.loads(x)["answers_sha256"] for x in lines)


def test_a_fake_run_writes_only_into_its_folder_and_the_marker_is_removed(setup):
    tmp_path, hooks, world, folder, marker, argv = setup
    before = _files(tmp_path)
    code = command.main([*argv, "--stage", "all"], hooks=hooks)
    # fork and d0 done; the loop stops by name without its stand-in dependencies
    # (case_basis before merge 1, the property read before probe 20)
    assert code == command.EXIT["named_stop"]
    stop = json.loads((folder / "questions.json").read_text(encoding="utf-8"))
    assert stop["stage"] == "loop"
    assert stop["stop"] in ("case_basis_missing", "properties_unverified")
    new = _files(tmp_path) - before
    assert new and all(f.startswith("runs/new_oracle2/r1/") for f in new)
    assert not marker.exists()
    assert "marker_removed" in [e["event"] for e in _log(folder)]


def test_fake_without_a_stand_in_is_refused(setup):
    tmp_path, hooks, world, folder, marker, argv = setup
    assert command.main([*argv, "--stage", "d0"]) == command.EXIT["refused"]
    assert not folder.exists()


def test_another_marker_refuses_before_any_stage(setup):
    tmp_path, hooks, world, folder, marker, argv = setup
    marker.parent.mkdir(parents=True)
    (marker.parent / "HYSYS_IN_USE_C-R.md").write_text("busy", encoding="utf-8")
    assert (
        command.main([*argv, "--stage", "fork"], hooks=hooks) == command.EXIT["refused"]
    )
    assert not (folder / "fork").exists() and not marker.exists()


def test_a_protected_hash_that_differs_refuses(setup):
    tmp_path, hooks, world, folder, marker, argv = setup
    hooks.protected = {**hooks.protected, "probe16_cs4_oracle.hsc": "0" * 64}
    assert (
        command.main([*argv, "--stage", "fork"], hooks=hooks) == command.EXIT["refused"]
    )
    assert not (folder / "fork").exists()


def test_a_bad_answer_sheet_is_refused_and_recorded(setup):
    tmp_path, hooks, world, folder, marker, argv = setup
    data = json.loads((ORACLE2 / "answers.json").read_text(encoding="utf-8"))
    data["values"][2]["unit"] = "K"
    bad = tmp_path / "answers.json"
    bad.write_text(json.dumps(data), encoding="utf-8")
    i = argv.index("--answers")
    changed = [*argv[: i + 1], str(bad), *argv[i + 2 :]]
    assert (
        command.main([*changed, "--stage", "fork"], hooks=hooks)
        == command.EXIT["refused"]
    )
    entry = json.loads(
        (folder / "command.jsonl").read_text(encoding="utf-8").splitlines()[-1]
    )
    assert entry["refused"].startswith("UnitNotAllowed")


def test_two_column_feeds_stop_with_questions(setup):
    tmp_path, hooks, world, folder, marker, argv = setup
    hooks.fork_build = lambda f, image, log: helpers.write_crop_build(
        f, image, log, extra_feeds=(("T-101", "S17"),)
    )
    assert command.main([*argv, "--stage", "fork"], hooks=hooks) == command.EXIT["ok"]
    assert (
        command.main([*argv, "--stage", "d0"], hooks=hooks)
        == command.EXIT["named_stop"]
    )
    questions = json.loads((folder / "questions.json").read_text(encoding="utf-8"))
    assert questions["stop"] == "two_column_feeds"
    assert not (folder / "d0").exists()


def test_the_fork_stage_writes_once(setup):
    tmp_path, hooks, world, folder, marker, argv = setup
    assert command.main([*argv, "--stage", "fork"], hooks=hooks) == command.EXIT["ok"]
    assert (
        command.main([*argv, "--stage", "fork"], hooks=hooks) == command.EXIT["refused"]
    )


# -- review 2 of the command (2 December): the wall deadline, the census, the error exits ----


class _Session:
    """A session for the command's error paths: its own process in the stand-in's table."""

    def __init__(self, table, *, start=None, quit_error=None):
        self.processes = table
        self.own_pid = self.own_started = None
        self._start, self.quit_error, self.quits = start, quit_error, 0

    def own(self, pid=4242):
        self.own_pid, self.own_started = pid, STARTED
        self.processes.threads[pid] = 5

    def start(self):
        if self._start is not None:
            self._start(self)
        else:
            self.own()

    def quit(self):
        self.quits += 1
        if self.quit_error is not None:
            raise self.quit_error
        if self.own_pid is not None:
            self.processes.threads.pop(self.own_pid, None)


def _built(setup):
    tmp_path, hooks, world, folder, marker, argv = setup
    assert command.main([*argv, "--stage", "fork"], hooks=hooks) == command.EXIT["ok"]
    return tmp_path, hooks, world, folder, marker, argv


def _raise(error):
    def action(*args, **kwargs):
        raise error

    return action


def test_the_wall_deadline_is_armed_over_the_stages_and_disarmed_at_the_end(setup):
    tmp_path, hooks, world, folder, marker, argv = setup
    hooks.timer = timers = ManualTimers()
    assert command.main([*argv, "--stage", "fork"], hooks=hooks) == command.EXIT["ok"]
    assert [(t.seconds, t.started, t.cancelled) for t in timers.made] == [
        (1800.0, True, True)
    ]
    assert "wall_deadline_armed" in [e["event"] for e in _log(folder)]


def test_a_hysys_left_by_the_fork_is_recorded_and_keeps_the_marker(setup):
    tmp_path, hooks, world, folder, marker, argv = setup

    def build(f, image, log):
        helpers.write_crop_build(f, image, log)
        world.table.threads[777] = 3  # the pipeline's HYSYS, not ended

    hooks.fork_build = build
    code = command.main([*argv, "--stage", "fork"], hooks=hooks)
    assert code == command.EXIT["hysys_left"]
    left = json.loads((folder / "hysys_left.json").read_text(encoding="utf-8"))
    assert left[-1]["by"] == "fork" and left[-1]["pids"] == [777]
    assert marker.exists() and "Left in place" in marker.read_text(encoding="utf-8")
    assert 777 in world.table.threads and world.table.kills == []


def test_a_census_that_fails_after_the_fork_counts_as_left(setup):
    from sketch2sim.optim.hysys import ProcessTableError

    tmp_path, hooks, world, folder, marker, argv = setup

    class Failing:
        def __init__(self, table):
            self.table, self.fail = table, False

        def listed(self):
            if self.fail:
                raise ProcessTableError("tasklist failed")
            return self.table.listed()

        def entries(self, pids):
            return self.table.entries(pids)

    table = Failing(world.table)
    hooks.process_table = table

    def build(f, image, log):
        helpers.write_crop_build(f, image, log)
        table.fail = True

    hooks.fork_build = build
    code = command.main([*argv, "--stage", "fork"], hooks=hooks)
    assert code == command.EXIT["hysys_left"]
    left = json.loads((folder / "hysys_left.json").read_text(encoding="utf-8"))
    assert "tasklist failed" in left[-1]["census_error"]


def test_a_start_error_is_a_session_exit_and_the_quit_is_made(setup):
    from sketch2sim.optim.hysys import SessionTimeout

    tmp_path, hooks, world, folder, marker, argv = _built(setup)
    made = []

    def factory(log):
        made.append(
            _Session(world.table, start=_raise(SessionTimeout("no DispatchEx")))
        )
        return made[-1]

    hooks.session_factory = factory
    code = command.main([*argv, "--stage", "d0"], hooks=hooks)
    assert code == command.EXIT["session"]
    events = {e["event"]: e for e in _log(folder)}
    assert events["start_error"]["class"] == "SessionTimeout"
    assert made[0].quits == 1 and not marker.exists()


def test_a_com_error_in_d0_is_the_error_exit_with_its_traceback(setup, monkeypatch):
    tmp_path, hooks, world, folder, marker, argv = _built(setup)
    session = _Session(world.table)
    hooks.session_factory = lambda log: session
    monkeypatch.setattr(
        command.d0_driver,
        "run",
        _raise(OSError(-2147023170, "The remote procedure call failed.")),
    )
    assert command.main([*argv, "--stage", "d0"], hooks=hooks) == command.EXIT["error"]
    events = {e["event"]: e for e in _log(folder)}
    assert "remote procedure call" in events["d0_unexpected_error"]["error"]
    assert "Traceback" in events["d0_unexpected_error"]["traceback"]
    assert session.quits == 1 and not world.table.threads


def test_a_failed_quit_outranks_the_stage_and_keeps_the_marker(setup, monkeypatch):
    from sketch2sim.optim.hysys import SessionError

    tmp_path, hooks, world, folder, marker, argv = _built(setup)
    session = _Session(world.table, quit_error=SessionError("could not be ended"))
    hooks.session_factory = lambda log: session
    monkeypatch.setattr(command.d0_driver, "run", _raise(OSError("COM")))
    code = command.main([*argv, "--stage", "d0"], hooks=hooks)
    assert code == command.EXIT["hysys_left"]
    left = json.loads((folder / "hysys_left.json").read_text(encoding="utf-8"))
    assert left[-1]["by"] == "quit" and left[-1]["pid"] == 4242
    assert marker.exists()
    events = [e["event"] for e in _log(folder)]
    assert "marker_kept" in events
    assert events.count("marker_removed") == 1  # the fork stage's, before


def test_the_watchdog_ends_nothing_while_a_start_is_pending(setup):
    tmp_path, hooks, world, folder, marker, argv = _built(setup)
    hooks.timer = timers = ManualTimers()
    world.table.threads[999] = 4  # a HYSYS that may be the pending start's: never ended
    hooks.session_factory = lambda log: _Session(
        world.table, start=lambda s: timers.fire_running()
    )
    with pytest.raises(command.WallExit) as ended:
        command.main([*argv, "--stage", "d0"], hooks=hooks)
    assert ended.value.code == command.EXIT["wall"]
    events = {e["event"]: e for e in _log(folder)}
    assert events["wall_deadline"]["start_pending"] is True
    assert events["end"]["exit"] == command.EXIT["wall"]
    assert world.table.kills == [] and 999 in world.table.threads
    left = json.loads((folder / "hysys_left.json").read_text(encoding="utf-8"))
    assert left[-1]["by"] == "wall_deadline"
    assert marker.exists() and "wall deadline" in marker.read_text(encoding="utf-8")


def test_the_watchdog_kills_only_the_own_process_and_removes_the_marker(
    setup, monkeypatch
):
    tmp_path, hooks, world, folder, marker, argv = _built(setup)
    hooks.timer = timers = ManualTimers()
    world.table.threads[555] = 4  # another HYSYS, not the session's
    hooks.session_factory = lambda log: _Session(world.table)
    monkeypatch.setattr(
        command.d0_driver, "run", lambda session, **kwargs: timers.fire_running()
    )
    with pytest.raises(command.WallExit) as ended:
        command.main([*argv, "--stage", "d0"], hooks=hooks)
    assert ended.value.code == command.EXIT["wall"]
    assert world.table.kills == [(4242, STARTED)]
    assert 555 in world.table.threads and 4242 not in world.table.threads
    assert not (folder / "hysys_left.json").exists() and not marker.exists()
    events = {e["event"]: e for e in _log(folder)}
    assert events["wall_kill"]["gone"] is True and events["wall_kill"]["killed"] is True
    assert "wall_kill_failed" not in events


@pytest.mark.parametrize("ends_by_itself", [False, True])
def test_a_refused_kill_is_logged_and_the_watchdog_still_looks(
    setup, monkeypatch, ends_by_itself
):
    """The P4 re-run's review, should-fix 3: the table's kill never raises; it returns
    False when it refuses (the identity cannot be checked) or fails. That result is
    logged, so a HYSYS that ends by itself does not read as killed, and one that stays
    keeps the marker with ``hysys_left.json``."""
    tmp_path, hooks, world, folder, marker, argv = _built(setup)
    hooks.timer = timers = ManualTimers()
    hooks.session_factory = lambda log: _Session(world.table)
    monkeypatch.setattr(command.Watchdog, "KILL_POLL_S", 0.0)
    monkeypatch.setattr(command.Watchdog, "KILL_WAIT_S", 0.0)
    table = world.table

    def refused(pid, started):
        table.kills.append((pid, started))
        if ends_by_itself:
            table.threads.pop(pid, None)  # it ends on its own, not by the kill
        return False

    monkeypatch.setattr(table, "kill", refused)
    monkeypatch.setattr(
        command.d0_driver, "run", lambda session, **kwargs: timers.fire_running()
    )
    with pytest.raises(command.WallExit) as ended:
        command.main([*argv, "--stage", "d0"], hooks=hooks)
    assert ended.value.code == command.EXIT["wall"]
    events = {e["event"]: e for e in _log(folder)}
    assert events["wall_kill_failed"]["result"] is False
    assert events["wall_kill"]["killed"] is False
    assert events["wall_kill"]["gone"] is ends_by_itself
    assert (folder / "hysys_left.json").exists() is not ends_by_itself
    assert marker.exists() is not ends_by_itself


def test_the_pipeline_runs_with_its_environment_pinned_and_ends_its_tree_on_timeout(
    tmp_path,
):
    import subprocess

    calls = {}

    class Child:
        pid, returncode = 31337, None

        def __init__(self, command_, **kwargs):
            calls["command"], calls["kwargs"], self.waits = command_, kwargs, 0

        def communicate(self, timeout=None):
            self.waits += 1
            if self.waits == 1:
                raise subprocess.TimeoutExpired(calls["command"], timeout)
            return "", ""

    folder = command.RunFolder(tmp_path / "runs", "r1")
    folder.fork_output_dir.mkdir(parents=True)
    folder.fork_log_dir.mkdir(parents=True)
    log = command.Log(folder.path / "spec_loop_log.jsonl")
    ended = []
    gate = command.Gate(tmp_path / "HYSYS_IN_USE_T.md", tmp_path, {}, log, "")
    watchdog = command.Watchdog(
        60.0,
        folder=folder,
        log=log,
        gate=gate,
        timer=ManualTimers(),
        exit_fn=lambda code: None,
        kill_tree=lambda pid: ended.append(pid) or {"returncode": 0},
    )
    code = command.run_pipeline(
        folder,
        Path("relative.png"),
        log,
        deadline_s=5.0,
        root=tmp_path,
        watchdog=watchdog,
        popen=Child,
    )
    assert code == command.EXIT["session"] and ended == [31337]
    env = calls["kwargs"]["env"]
    assert env["S2S_HYSYS_KEEP_OPEN"] == "0" and env["S2S_STRICT_CONNECTIONS"] == "1"
    assert env["S2S_HSC_DIR"] == str(folder.fork_output_dir.resolve())
    # the fork runs from the root given (task 6: the main checkout, where its own
    # config.py finds the key file): its working folder and its PYTHONPATH
    assert calls["kwargs"]["cwd"] == str(tmp_path) and env["PYTHONPATH"] == str(
        tmp_path
    )
    assert Path(calls["command"][3]).is_absolute()
    assert watchdog.child_pid is None


def test_a_bad_marker_name_or_deadline_is_refused(setup):
    tmp_path, hooks, world, folder, marker, argv = setup
    i = argv.index("--marker")
    bad_marker = [*argv[: i + 1], str(marker.with_name("busy.md")), *argv[i + 2 :]]
    code = command.main([*bad_marker, "--stage", "fork"], hooks=hooks)
    assert code == command.EXIT["refused"]
    j = argv.index("--deadline-min")
    for value in ("0", "-5", "nan", "inf"):
        bad = [*argv[: j + 1], value, *argv[j + 2 :]]
        code = command.main([*bad, "--stage", "fork"], hooks=hooks)
        assert code == command.EXIT["refused"]
    assert not folder.exists()


def test_a_run_folder_holds_one_case_and_one_drawing(setup):
    tmp_path, hooks, world, folder, marker, argv = _built(setup)
    other = tmp_path / "other.png"
    other.write_bytes(b"another drawing")
    i = argv.index("--image")
    changed = [*argv[: i + 1], str(other), *argv[i + 2 :]]
    code = command.main([*changed, "--stage", "d0"], hooks=hooks)
    assert code == command.EXIT["refused"]
    entry = json.loads(
        (folder / "command.jsonl").read_text(encoding="utf-8").splitlines()[-1]
    )
    assert "image_sha256" in entry["refused"]


# -- review 3, blocker 3: the seams of a real run ------------------------------------------


def test_agents_on_takes_b_s2s_harness_with_a_context_in_the_run_folder(
    tmp_path, monkeypatch
):
    import sys
    import types
    from dataclasses import dataclass

    @dataclass(frozen=True)
    class AgentContext:
        log_dir: Path
        live: bool = False

    def run_agent(**kwargs):
        return None

    def pin_entry_for(agent):  # made up: the pin's deadline for any agent (R39)
        return types.SimpleNamespace(deadline_s=77.0)

    package = types.ModuleType("sketch2sim.optim.agents")
    harness = types.ModuleType("sketch2sim.optim.agents._harness")
    harness.AgentContext, harness.run_agent = AgentContext, run_agent
    harness.pin_entry_for = pin_entry_for
    package._harness = harness
    monkeypatch.setitem(sys.modules, "sketch2sim.optim.agents", package)
    monkeypatch.setitem(sys.modules, "sketch2sim.optim.agents._harness", harness)
    folder = command.RunFolder(tmp_path / "runs", "r1")
    seam = command.agent_seam(folder, live=True)
    assert seam["run_agent"] is run_agent
    assert seam["agent_ctx"] == AgentContext(folder.path / "agents", True)
    assert seam["builder_try_s"] == 77.0


def test_agents_on_with_a_harness_without_its_pin_read_is_refused(
    tmp_path, monkeypatch
):
    """R39: a harness that cannot give the builder's try length (no ``pin_entry_for``)
    is refused at the seam, as a missing harness is, before any stage."""
    import sys
    import types

    package = types.ModuleType("sketch2sim.optim.agents")
    harness = types.ModuleType("sketch2sim.optim.agents._harness")
    harness.AgentContext, harness.run_agent = object, lambda **kwargs: None
    package._harness = harness
    monkeypatch.setitem(sys.modules, "sketch2sim.optim.agents", package)
    monkeypatch.setitem(sys.modules, "sketch2sim.optim.agents._harness", harness)
    with pytest.raises(command.Refused, match="try length has no pin"):
        command.agent_seam(command.RunFolder(tmp_path / "runs", "r1"), live=False)


@pytest.mark.skipif(
    HARNESS_ON_TREE,
    reason="B-S2's harness is on this tree (an integrated tree): the refusal it tests"
    " cannot happen here (amendment 12, 12.3, B-S1, item 7)",
)
def test_agents_on_without_the_harness_is_refused_before_any_stage(setup):
    tmp_path, hooks, world, folder, marker, argv = setup
    real = [a for a in argv if a != "--fake"]
    code = command.main([*real, "--stage", "loop", "--agents", "on"])
    assert code == command.EXIT["refused"]
    entry = json.loads(
        (folder / "command.jsonl").read_text(encoding="utf-8").splitlines()[-1]
    )
    assert "harness" in entry["refused"] and not marker.exists()


def test_live_llm_needs_agents_on(setup):
    tmp_path, hooks, world, folder, marker, argv = setup
    code = command.main([*argv, "--stage", "loop", "--live-llm"], hooks=hooks)
    assert code == command.EXIT["refused"]


def test_reactions_are_hashed_and_a_missing_file_is_refused(setup):
    tmp_path, hooks, world, folder, marker, argv = setup
    reactions = tmp_path / "reactions.json"
    reactions.write_text('{"format": "s2s-reactions-1"}', encoding="utf-8")
    assert (
        command.main(
            [*argv, "--stage", "fork", "--reactions", str(reactions)], hooks=hooks
        )
        == 0
    )
    entry = json.loads(
        (folder / "command.jsonl").read_text(encoding="utf-8").splitlines()[-1]
    )
    assert (
        entry["reactions_sha256"] == hashlib.sha256(reactions.read_bytes()).hexdigest()
    )
    missing = command.main(
        [*argv, "--stage", "d0", "--reactions", str(tmp_path / "none.json")],
        hooks=hooks,
    )
    assert missing == command.EXIT["refused"]


def test_the_fork_stage_writes_fork_input(setup):
    """Task 5 (d): fork/fork_input.json, STRUCTURE.md 4.2."""
    tmp_path, hooks, world, folder, marker, argv = setup
    assert command.main([*argv, "--stage", "fork"], hooks=hooks) == command.EXIT["ok"]
    record = json.loads(
        (folder / "fork" / "fork_input.json").read_text(encoding="utf-8")
    )
    assert record["format"] == "s2s-fork-input-1" and record["written_by"] == "stage"
    image = ORACLE2 / "cs4_separation.png"
    assert record["image"]["sha256"] == hashlib.sha256(image.read_bytes()).hexdigest()
    assert record["exit_code"] == 0 and record["start_utc"] <= record["end_utc"]
    assert record["code_commit"] is None or len(record["code_commit"]) == 40


def test_a_pipeline_that_fails_still_leaves_its_fork_input(setup):
    tmp_path, hooks, world, folder, marker, argv = setup

    def failing(f, image, log):
        raise RuntimeError("the pipeline fell over")

    hooks.fork_build = failing
    assert (
        command.main([*argv, "--stage", "fork"], hooks=hooks) == command.EXIT["error"]
    )
    record = json.loads(
        (folder / "fork" / "fork_input.json").read_text(encoding="utf-8")
    )
    assert record["exit_code"] is None


def test_the_fork_root_flag_reaches_the_stage(setup, monkeypatch):
    """``--fork-root`` names the checkout the fork's pipeline runs from (task 6)."""
    tmp_path, hooks, world, folder, marker, argv = setup
    seen = {}
    real = command.stage_fork

    def spy(*args, **kwargs):
        seen["fork_root"] = kwargs.get("fork_root")
        return real(*args, **kwargs)

    monkeypatch.setattr(command, "stage_fork", spy)
    code = command.main(
        [*argv, "--stage", "fork", "--fork-root", str(tmp_path)], hooks=hooks
    )
    assert code == command.EXIT["ok"] and seen["fork_root"] == tmp_path


def test_the_account_stands_in_the_marker_and_the_code_path_in_the_record(setup):
    """Task 6's review (RULES.md sections 5 and 6)."""
    tmp_path, hooks, world, folder, marker, argv = setup
    code = command.main(
        [*argv, "--stage", "fork", "--account", "machine-A-first-account"], hooks=hooks
    )
    assert code == command.EXIT["ok"]
    entry = json.loads(
        (folder / "command.jsonl").read_text(encoding="utf-8").splitlines()[-1]
    )
    assert entry["account"] == "machine-A-first-account"
    assert entry["sketch2sim_file"].endswith("__init__.py")
    written = [e for e in _log(folder) if e["event"] == "marker_written"]
    assert written and not marker.exists()


def test_after_its_kill_the_watchdog_waits_for_its_own_hysys_to_end(setup, monkeypatch):
    """Task 6 on HYSYS: one look 1.5 s after the kill still saw the process, which ended
    a few seconds later. The watchdog now looks until it has ended (or its wait ends)."""
    tmp_path, hooks, world, folder, marker, argv = _built(setup)
    hooks.timer = timers = ManualTimers()
    hooks.session_factory = lambda log: _Session(world.table)
    monkeypatch.setattr(command.Watchdog, "KILL_POLL_S", 0.0)
    table, looks = world.table, []
    real_entries = table.entries

    def slow_kill(pid, started):
        table.kills.append((pid, started))
        return True  # the kill was made, and the process is still listed after it ...

    def entries(pids):
        looks.append(1)
        if len(looks) == 3:  # ... and has ended at the third look
            table.threads.pop(4242, None)
        return real_entries(pids)

    monkeypatch.setattr(table, "kill", slow_kill)
    monkeypatch.setattr(table, "entries", entries)
    monkeypatch.setattr(
        command.d0_driver, "run", lambda session, **kwargs: timers.fire_running()
    )
    with pytest.raises(command.WallExit) as ended:
        command.main([*argv, "--stage", "d0"], hooks=hooks)
    assert ended.value.code == command.EXIT["wall"]
    events = {e["event"]: e for e in _log(folder)}
    assert (
        events["wall_kill"]["gone"] is True and events["wall_kill_looks"]["looks"] >= 2
    )
    assert events["wall_kill"]["killed"] is True and "wall_kill_failed" not in events
    assert not (folder / "hysys_left.json").exists() and not marker.exists()


# -- R-S1's request 13 (c), 2 December: the marker's stream; the marker made exclusively ----


def test_the_marker_names_the_stream_of_its_file_name(setup):
    tmp_path, hooks, world, folder, marker, argv = setup
    i = argv.index("--marker")
    theirs = marker.with_name("HYSYS_IN_USE_R-S1.md")
    argv = [*argv[: i + 1], str(theirs), *argv[i + 2 :]]
    assert command.main([*argv, "--stage", "fork"], hooks=hooks) == command.EXIT["ok"]
    written = [e for e in _log(folder) if e["event"] == "marker_written"]
    assert written[-1]["stream"] == "R-S1" and not theirs.exists()
    text = command.marker_text(
        "R-S1",
        account=None,
        argv=["--stage", "fork"],
        utc="2026-12-02T16:00:00Z",
        deadline_min=20,
        folder=folder,
    )
    assert text.startswith("# HYSYS in use: R-S1, the spec loop\n")
    assert "- stream: R-S1\n" in text and "B-S1" not in text


def test_a_marker_standing_after_this_one_is_made_refuses_and_withdraws_it(tmp_path):
    """The marker is created exclusively and only then is its folder searched: of two
    commands that start together, at least one sees the other's marker and refuses."""
    notes = tmp_path / "logs" / "notes_B"

    class Racing(command.Gate):
        def _create_marker(self):
            super()._create_marker()
            (notes / "HYSYS_IN_USE_C-R.md").write_text("busy", encoding="utf-8")

    events = []
    gate = Racing(
        notes / "HYSYS_IN_USE_B-S1.md",
        tmp_path,
        {},
        lambda event, record: events.append(event),
        "text\n",
    )
    with pytest.raises(command.Refused, match="HYSYS_IN_USE_C-R.md"):
        gate.__enter__()
    assert not gate.marker.exists() and (notes / "HYSYS_IN_USE_C-R.md").exists()
    assert "marker_written" not in events and "marker_withdrawn" in events


def test_a_marker_of_the_same_name_is_never_overwritten(tmp_path):
    notes = tmp_path / "notes"
    notes.mkdir()
    own = notes / "HYSYS_IN_USE_B-S1.md"
    own.write_text("left by an earlier run\n", encoding="utf-8")
    gate = command.Gate(own, tmp_path, {}, lambda event, record: None, "new text\n")
    with pytest.raises(command.Refused):
        gate.__enter__()
    assert own.read_text(encoding="utf-8") == "left by an earlier run\n"


def test_a_marker_that_cannot_be_written_or_logged_is_removed(tmp_path):
    """The review of request 13, item 6: a marker made but not written (a full disk,
    a dropped share) stayed empty and refused every later run; so did one whose
    ``marker_written`` line could not be logged."""
    own = tmp_path / "notes" / "HYSYS_IN_USE_B-S1.md"
    gate = command.Gate(own, tmp_path, {}, lambda event, record: None, None)
    with pytest.raises(TypeError):  # write(None): the write fails after the create
        gate.__enter__()
    assert not own.exists() and not gate.written

    def log(event, record):
        if event == "marker_written":
            raise OSError("the log's share dropped")

    gate = command.Gate(own, tmp_path, {}, log, "text\n")
    with pytest.raises(OSError):
        gate.__enter__()
    assert not own.exists() and not gate.written
