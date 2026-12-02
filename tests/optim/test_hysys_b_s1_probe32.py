"""Stand-in tests of probe 32 (stream B-S1, H2): ``tools/hysys_probes/hysys_b_s1_probe32.py``.

The probe runs against :class:`fake_spec_flowsheet.FakeSpecFlowsheet` in temporary
folders. The stand-in's condenser and reboiler serve the put and, since this probe's run
(registry section 33), the get of ``VesselPressureDropValue``; the tests give them
made-up reads of ``VesselPressureDrop`` where a test needs them, and a get that is not
served where a test needs every read to fail (``monkeypatch`` on ``COLUMN_PARTS``, before
the probe's run the stand-in's only form), and a made-up ``Solver.IsSolving`` where a test
needs a solve that takes time. Every number and name here is made up. The tests show that
each read and write is recorded in order; that a write is made as the door makes it (the
solver held, the part looked up, the put, a get under the hold, the release, the wait,
``CfsConverged``, the part looked up again); that a read counts as verified only when at
least two different values were written and counted and every one reads back through it;
that a write whose solve did not settle is not counted; that a call that fails is
recorded and the probe goes on; and that the light gate holds: refusals before HYSYS
starts, the marker made exclusively and removed, the protected cases hashed and never
opened, only a copy of the case opened, a stall ended by the session's deadline before the
wall, the wall watchdog ending only the probe's own HYSYS, and every way a HYSYS may be
left (a quit that failed, a start that failed before its process was known, a start still
pending at the wall) keeping the marker. No test starts HYSYS
(``fake_hysys.no_real_hysys``).
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import pytest

from sketch2sim.optim.hysys import Entry
from sketch2sim.optim.hysys.session import SessionError
from sketch2sim.optim.spec_loop import __main__ as command

from . import fake_spec_flowsheet as fsf
from .fake_hysys import (
    DISP_E_EXCEPTION,
    E_INVALIDARG,
    RPC_S_CALL_FAILED,
    RPC_S_SERVER_UNAVAILABLE,
    FakeComError,
    UnverifiedMember,
    no_real_hysys,  # noqa: F401 - the autouse guard
)
from .fake_spec_flowsheet import FakeSpecFlowsheet, make_probe_session
from .standin_fork_build import ManualTimers

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "tools" / "hysys_probes" / "hysys_b_s1_probe32.py"
COLUMN = "A stand-in column"
START_KPA = {"Condenser": 13.8, "Reboiler": 5.0}
"""Made-up first values: the reboiler's equals the probe's first other value, so its
other value is the second one."""
DP_KEY = {"Condenser": "condenser_dp", "Reboiler": "reboiler_dp"}
READS = (
    "VesselPressureDropValue.get",
    "VesselPressureDrop.GetValue('kPa')",
    "VesselPressureDrop.Value",
)
FOLDER = "new_probe32_t1"
RPC_E_DISCONNECTED = -2147417848
WALL_S = 15 * 60.0


@pytest.fixture(scope="module")
def probe():
    spec = importlib.util.spec_from_file_location("_b_s1_probe32", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
        yield module
    finally:
        sys.modules.pop(spec.name, None)


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


# -- made-up reads on the stand-in's column parts -------------------------------------


def _drop(backend, owner: str) -> float:
    part = owner.rpartition("/")[2]
    return backend.column.get(DP_KEY[part], START_KPA[part])


class _Drop(fsf.SpecVariable):
    """A part's ``VesselPressureDrop`` (made up): it reads what the put wrote;
    ``scale`` 0.01 makes ``Value`` read in bar."""

    scale = 1.0

    def GetValue(self, unit: str) -> float:  # noqa: N802
        self._enter("GetValue")
        if unit != "kPa":
            raise UnverifiedMember(f"GetValue({unit!r}): only 'kPa' is modelled")
        value = _drop(self._backend, self._name)
        return self._got("VesselPressureDrop.GetValue", value)

    @property
    def Value(self) -> float:  # noqa: N802
        self._enter("Value")
        value = _drop(self._backend, self._name) * self.scale
        return self._got("VesselPressureDrop.Value", value)


class _DropInBar(_Drop):
    scale = 0.01


def _readable(base: type, variable: type = _Drop) -> type:
    class Readable(base):
        @property
        def VesselPressureDropValue(self) -> float:  # noqa: N802
            self._enter("VesselPressureDropValue")
            value = _drop(self._backend, self._name)
            return self._got("VesselPressureDropValue", value)

        @property
        def VesselPressureDrop(self) -> _Drop:  # noqa: N802
            self._enter("VesselPressureDrop")
            return self._child(
                variable, self._name, "VesselPressureDrop", "kPa", self._kind
            )

    return Readable


@pytest.fixture
def readable(monkeypatch):
    monkeypatch.setitem(fsf.COLUMN_PARTS, "Condenser", _readable(fsf.Condenser))
    monkeypatch.setitem(fsf.COLUMN_PARTS, "Reboiler", _readable(fsf.Reboiler))


def _unreadable(base: type) -> type:
    class Unreadable(base):
        @property
        def VesselPressureDropValue(self) -> float:  # noqa: N802
            raise UnverifiedMember(
                f"{self._kind}.VesselPressureDropValue.get: not served in this test"
            )

    return Unreadable


@pytest.fixture
def unreadable(monkeypatch):
    """The parts as the stand-in served them before this probe's run: a put only."""
    monkeypatch.setitem(fsf.COLUMN_PARTS, "Condenser", _unreadable(fsf.Condenser))
    monkeypatch.setitem(fsf.COLUMN_PARTS, "Reboiler", _unreadable(fsf.Reboiler))


@pytest.fixture
def settle_plan(monkeypatch):
    """A made-up ``Solver.IsSolving`` after each release, by a plan per release in order:
    a number n reads true n times and then false; ``"stuck"`` reads true for as long as
    the probe looks. A release past the plan settles at once."""

    def install(fake: FakeSpecFlowsheet, plan: list) -> dict:
        state = {"releases": 0, "looks": 0}
        real = fake.can_solve

        def can_solve(flag: bool) -> None:
            if flag:
                state["releases"] += 1
                state["looks"] = 0
            real(flag)

        fake.can_solve = can_solve

        def is_solving(self) -> bool:
            self._enter("IsSolving")
            n = state["releases"]
            step = plan[n - 1] if 0 < n <= len(plan) else 0
            state["looks"] += 1
            busy = step == "stuck" or state["looks"] <= step
            return self._got("IsSolving", busy)

        monkeypatch.setattr(fsf.Solver, "IsSolving", property(is_solving))
        return state

    return install


# -- the folders of one machine, made up ------------------------------------------------


@dataclass
class Setup:
    case: Path
    protected_dir: Path
    protected: dict[str, str]
    marker: Path
    runs: Path
    results: Path


@pytest.fixture
def setup(tmp_path):
    case = tmp_path / "main" / "runs" / "cs4_b-s1_p4" / "d0" / "completed.hsc"
    case.parent.mkdir(parents=True)
    case.write_bytes(b"a made-up completed case")
    protected_dir = tmp_path / "main" / "tools" / "hysys_probes" / "results"
    protected_dir.mkdir(parents=True)
    protected = {}
    for name in command.PROTECTED:
        data = f"made-up {name}".encode()
        (protected_dir / name).write_bytes(data)
        protected[name] = _sha(data)
    return Setup(
        case=case,
        protected_dir=protected_dir,
        protected=protected,
        marker=tmp_path / "main" / "logs" / "notes_B" / "HYSYS_IN_USE_B-S1.md",
        runs=tmp_path / "main" / "runs",
        results=tmp_path / "results",
    )


def _argv(s: Setup, **over: str) -> list[str]:
    args = {
        "--case": str(s.case),
        "--column": COLUMN,
        "--run-folder": str(s.runs / FOLDER),
        "--marker": str(s.marker),
        "--account": "a stand-in account",
        "--deadline-min": "15",
        **{f"--{k.replace('_', '-')}": v for k, v in over.items()},
    }
    return [part for pair in args.items() for part in pair]


def _hooks(probe, s: Setup, fake: FakeSpecFlowsheet, **over):
    options = {
        "session_factory": make_probe_session(fake),
        "protected_dir": s.protected_dir,
        "protected": s.protected,
        "results_dir": s.results,
        "timer": ManualTimers(),
        "exit_fn": lambda code: None,
        "sleep": fake.clock.sleep,
        "clock": fake.clock,
        **over,
    }
    return probe.Hooks(**options)


def _fake(**kwargs) -> FakeSpecFlowsheet:
    return FakeSpecFlowsheet(column=COLUMN, **kwargs)


def _lines(folder: Path) -> list[dict]:
    text = (folder / "probe32_log.jsonl").read_text(encoding="utf-8")
    return [json.loads(line) for line in text.splitlines()]


def _run(probe, s: Setup, fake, argv: dict | None = None, **hook_over):
    code = probe.main(
        _argv(s, **(argv or {})), hooks=_hooks(probe, s, fake, **hook_over)
    )
    folder = s.runs / FOLDER
    result = json.loads((folder / "probe32_result.json").read_text(encoding="utf-8"))
    return code, result, _lines(folder)


def _events(lines, event):
    return [line for line in lines if line["event"] == event]


def _gate_held(s: Setup, lines) -> None:
    """The marker was written and removed, and the protected cases kept their hashes."""
    assert _events(lines, "marker_written") and _events(lines, "marker_removed")
    assert not s.marker.exists()
    (after,) = _events(lines, "protected_after")
    assert after["equal"] is True
    for name, sha in s.protected.items():
        assert _sha((s.protected_dir / name).read_bytes()) == sha


def _left_kept(s: Setup, lines) -> list[dict]:
    """The marker stayed with its note, the protected cases kept their hashes, and
    ``hysys_left.json`` names what may be left; its entries are returned."""
    assert s.marker.exists() and "hysys_left.json" in s.marker.read_text(
        encoding="utf-8"
    )
    assert _events(lines, "marker_kept") and not _events(lines, "marker_removed")
    for name, sha in s.protected.items():
        assert _sha((s.protected_dir / name).read_bytes()) == sha
    path = s.runs / FOLDER / "hysys_left.json"
    return json.loads(path.read_text(encoding="utf-8"))


def _only_the_copy_opened(s: Setup, fake) -> None:
    copy = (s.runs / FOLDER / "case.hsc").resolve()
    assert fake.opened == [str(copy)]
    assert copy.read_bytes() == s.case.read_bytes()


# -- the probe on parts that serve the reads ----------------------------------------------


def test_each_part_is_read_written_as_the_door_writes_and_restored(
    probe, setup, readable
):
    fake = _fake()
    code, result, lines = _run(probe, setup, fake)
    assert code == command.EXIT["ok"] == result["exit"]
    parts = result["parts"]
    assert list(parts) == ["condenser", "reboiler"]
    for word, part, targets in (
        ("condenser", "Condenser", [5.0, 0.0, 13.8]),
        ("reboiler", "Reboiler", [7.0, 0.0, 5.0]),  # it read 5 kPa first
    ):
        found = parts[word]
        assert found["name"] == f"{COLUMN}/{part}" and found["reached"]
        assert found["complete"] is True
        before = {r: v["value"] for r, v in found["before"].items()}
        assert before == dict.fromkeys(READS, START_KPA[part])
        assert found["first_value"] == {"value": START_KPA[part], "from": READS[0]}
        assert [w["target"] for w in found["writes"]] == targets
        for write in found["writes"]:
            assert write["held"] and write["put"] and write["released"]
            assert write["under_hold"] == {"ok": True, "value": write["target"]}
            assert write["settle"]["idle"] is True and write["made"] is True
            assert write["converged"]["ok"] is True and write["found_again"] is True
            assert write["reads_back"] == dict.fromkeys(READS, True)
        assert found["writes_made"] == 3 and found["values_made"] == targets
        assert found["restored"] is True
        assert found["verified_reads"] == list(READS)
        assert fake.column[DP_KEY[part]] == START_KPA[part]  # left as it was found
    _only_the_copy_opened(setup, fake)
    _gate_held(setup, lines)
    (closed,) = _events(lines, "closed")
    assert closed["saved"] is False and _events(lines, "quit")
    assert not (setup.runs / FOLDER / "hysys_left.json").exists()


def test_a_write_is_held_looked_up_put_read_under_the_hold_released_and_looked_up_again(
    probe, setup, readable
):
    _, result, _ = _run(probe, setup, _fake())
    calls = [c["call"] for c in result["calls"] if c["part"] == "condenser"]
    name = f"{COLUMN}/Condenser"
    assert calls[0] == f"lookup('condenser', '{name}')"
    assert calls[1:4] == [f"before: {r}" for r in READS]
    assert calls[4:14] == [
        "hold",
        f"lookup('condenser', '{name}') for the put",
        "VesselPressureDropValue.put 5.0",
        "under the hold: VesselPressureDropValue.get",
        "release",
        "after the settle: column_flowsheet.CfsConverged",
        f"lookup('condenser', '{name}') after the release",
        *(f"after 5.0 kPa: {r}" for r in READS),
    ]
    assert calls[14] == "hold"
    numbers = [c["n"] for c in result["calls"]]
    assert numbers == list(range(1, len(numbers) + 1))
    assert all(c["ok"] and "seconds" in c for c in result["calls"])


def test_a_read_that_does_not_give_back_the_value_written_is_not_verified(
    probe, setup, monkeypatch
):
    in_bar = _readable(fsf.Condenser, _DropInBar)
    monkeypatch.setitem(fsf.COLUMN_PARTS, "Condenser", in_bar)
    monkeypatch.setitem(fsf.COLUMN_PARTS, "Reboiler", _readable(fsf.Reboiler))
    code, result, _ = _run(probe, setup, _fake())
    assert code == command.EXIT["ok"]
    condenser = result["parts"]["condenser"]
    assert condenser["verified_reads"] == list(READS[:2])
    # 0 kPa reads back in any unit: that is why the probe writes another value too
    by_value = [w["reads_back"][READS[2]] for w in condenser["writes"]]
    assert [w["target"] for w in condenser["writes"]] == [5.0, 0.0, 13.8]
    assert by_value == [False, True, False]
    assert condenser["restored"] is True  # the get reads back
    assert result["parts"]["reboiler"]["verified_reads"] == list(READS)


def test_the_wait_reads_is_solving_until_the_solve_has_settled(
    probe, setup, readable, settle_plan
):
    fake = _fake()
    state = settle_plan(fake, [3])
    code, result, _ = _run(probe, setup, fake)
    assert code == command.EXIT["ok"]
    first, *others = result["parts"]["condenser"]["writes"]
    assert first["settle"]["idle"] is True and first["settle"]["looks"] == 4
    assert first["settle"]["seconds"] > 0 and first["made"] is True
    assert all(w["settle"]["looks"] == 1 for w in others)
    assert result["parts"]["condenser"]["verified_reads"] == list(READS)
    assert state["releases"] == 6  # three writes on each part


def test_a_write_whose_solve_does_not_settle_is_not_counted(
    probe, setup, readable, settle_plan
):
    fake = _fake()
    settle_plan(fake, ["stuck", 0, "stuck"])  # the condenser's 5 kPa and restore
    code, result, _ = _run(probe, setup, fake)
    assert code == command.EXIT["ok"]
    condenser = result["parts"]["condenser"]
    stuck, door, restore = condenser["writes"]
    for write in (stuck, restore):
        assert write["settle"]["idle"] is False
        assert write["settle"]["seconds"] >= probe.SETTLE_S
        assert write["made"] is False
        assert write["reads_back"] == dict.fromkeys(READS)  # not judged: null
    assert door["made"] is True and door["reads_back"] == dict.fromkeys(READS, True)
    # 0 kPa alone was counted: it reads back in any unit, so no read is verified
    assert condenser["writes_made"] == 1 and condenser["values_made"] == [0.0]
    assert condenser["verified_reads"] == []
    assert condenser["restored"] is False
    assert result["parts"]["reboiler"]["verified_reads"] == list(READS)


# -- parts that do not serve the reads, or are not reached ---------------------------------


def test_reads_that_fail_are_recorded_and_the_probe_goes_on(probe, setup, unreadable):
    fake = _fake()  # parts that serve a put only
    code, result, lines = _run(probe, setup, fake)
    assert code == command.EXIT["ok"]
    for word, key in (("condenser", "condenser_dp"), ("reboiler", "reboiler_dp")):
        found = result["parts"][word]
        assert all(not r["ok"] and r["value"] is None for r in found["before"].values())
        # no first value: the other value and the door's, and no restore
        assert found["first_value"] == {"value": None, "from": None}
        assert [w["target"] for w in found["writes"]] == [5.0, 0.0]
        assert all(w["put"] and not w["under_hold"]["ok"] for w in found["writes"])
        assert all(w["made"] for w in found["writes"])
        assert found["values_made"] == [5.0, 0.0] and found["verified_reads"] == []
        assert found["restored"] is None
        assert fake.column[key] == 0.0  # the door's value, the last put
    failed = [c for c in result["calls"] if not c["ok"]]
    assert failed and all(set(c["error"]) == {"class", "error"} for c in failed)
    _gate_held(setup, lines)


def test_parts_not_reached_end_in_the_error_exit(probe, setup, readable):
    code, result, lines = _run(probe, setup, _fake(), {"column": "No column"})
    assert code == command.EXIT["error"] == result["exit"]
    assert result["parts"] == {
        "condenser": {"name": "No column/Condenser", "reached": False},
        "reboiler": {"name": "No column/Reboiler", "reached": False},
    }
    (none,) = _events(lines, "no_part_reached")
    assert none["column"] == "No column"
    _gate_held(setup, lines)


# -- refusals before HYSYS ------------------------------------------------------------------

BAD: dict[str, Callable[[Setup], dict[str, str]]] = {
    "a marker not named HYSYS_IN_USE_<stream>.md": lambda s: {
        "marker": str(s.marker.with_name("busy.md"))
    },
    "a marker of another stream": lambda s: {
        "marker": str(s.marker.with_name("HYSYS_IN_USE_A-S1.md"))
    },
    "a relative marker": lambda s: {"marker": "logs/notes_B/HYSYS_IN_USE_B-S1.md"},
    "an empty column name": lambda s: {"column": " "},
    "a run folder outside runs": lambda s: {
        "run_folder": str(s.runs.parent / "elsewhere" / "new_probe32_x")
    },
    "a run folder not new_*": lambda s: {"run_folder": str(s.runs / "probe32_x")},
    "a test run folder": lambda s: {"run_folder": str(s.runs / "new_test_probe32")},
    "another stream's run folder": lambda s: {"run_folder": str(s.runs / "new_r-s1_x")},
    "another probe's run folder": lambda s: {
        "run_folder": str(s.runs / "new_probe31_x")
    },
    "a run folder with no stamp": lambda s: {
        "run_folder": str(s.runs / "new_probe32_")
    },
    "a case that is no file": lambda s: {"case": str(s.case.with_name("none.hsc"))},
    "a protected case": lambda s: {
        "case": str(s.protected_dir / "probe16_cs4_oracle.hsc")
    },
    "a protected case's name elsewhere": lambda s: {
        "case": str(s.runs.parent / "elsewhere" / "probe11_cs4_oracle.hsc")
    },
    "a deadline of 0": lambda s: {"deadline_min": "0"},
    "a deadline above 30 min": lambda s: {"deadline_min": "31"},
    "a deadline that is not a number": lambda s: {"deadline_min": "nan"},
}


@pytest.mark.parametrize("why", list(BAD))
def test_bad_inputs_are_refused_before_anything_is_written(probe, setup, why):
    elsewhere = setup.runs.parent / "elsewhere"
    elsewhere.mkdir(parents=True)
    (elsewhere / "probe11_cs4_oracle.hsc").write_bytes(b"made-up")

    def no_hysys(log):
        raise AssertionError("HYSYS must not start")

    argv = _argv(setup, **BAD[why](setup))
    folder = Path(argv[argv.index("--run-folder") + 1])
    hooks = _hooks(probe, setup, _fake(), session_factory=no_hysys)
    assert probe.main(argv, hooks=hooks) == command.EXIT["refused"]
    assert not setup.marker.exists() and not folder.exists()
    assert not setup.marker.with_name("HYSYS_IN_USE_A-S1.md").exists()
    assert not setup.results.exists()


def test_a_missing_column_is_a_usage_error(probe, setup):
    argv = _argv(setup)
    at = argv.index("--column")
    del argv[at : at + 2]
    with pytest.raises(SystemExit) as stop:
        probe.main(argv, hooks=_hooks(probe, setup, _fake()))
    assert stop.value.code == 2
    assert not (setup.runs / FOLDER).exists() and not setup.marker.exists()


def test_an_existing_run_folder_is_refused_and_left_as_it_is(probe, setup):
    folder = setup.runs / FOLDER
    folder.mkdir(parents=True)
    (folder / "kept.txt").write_text("an earlier run's file", encoding="utf-8")
    code = probe.main(_argv(setup), hooks=_hooks(probe, setup, _fake()))
    assert code == command.EXIT["refused"]
    assert [p.name for p in folder.iterdir()] == ["kept.txt"]
    assert not setup.marker.exists()


def test_another_marker_refuses_and_the_own_marker_is_withdrawn(probe, setup):
    other = setup.marker.with_name("HYSYS_IN_USE_A-S1.md")
    other.parent.mkdir(parents=True)
    other.write_text("A-S1's run", encoding="utf-8")
    fake = _fake()
    code, result, lines = _run(probe, setup, fake)
    assert code == command.EXIT["refused"] == result["exit"]
    assert not setup.marker.exists()
    assert other.read_text(encoding="utf-8") == "A-S1's run"
    assert _events(lines, "marker_withdrawn") and not _events(lines, "started")
    assert fake.opened == [] and "parts" not in result
    assert not setup.results.exists()  # the gate refused: nothing outside the folder


def test_a_marker_of_the_same_name_is_never_overwritten(probe, setup):
    text = "kept by an earlier run: read its note"
    setup.marker.parent.mkdir(parents=True)
    setup.marker.write_text(text, encoding="utf-8")
    fake = _fake()
    code, _, lines = _run(probe, setup, fake)
    assert code == command.EXIT["refused"]
    assert setup.marker.read_text(encoding="utf-8") == text
    assert not _events(lines, "started") and fake.opened == []


def test_the_marker_names_its_own_stream(probe, setup, readable):
    seen: list[str] = []

    def factory(log):
        seen.append(setup.marker.read_text(encoding="utf-8"))
        return _fake().session(log=log)

    _run(probe, setup, _fake(), session_factory=factory)
    (text,) = seen
    assert "- stream: B-S1" in text and "- account: a stand-in account" in text
    assert f"--column {COLUMN}" in text and "- deadline: 15.0 min" in text


def test_a_protected_hash_that_differs_refuses_before_hysys(probe, setup):
    setup.protected["probe11_cs4_oracle.hsc"] = "0" * 64
    fake = _fake()
    code, _, lines = _run(probe, setup, fake)
    assert code == command.EXIT["refused"]
    assert not setup.marker.exists() and _events(lines, "marker_withdrawn")
    assert not _events(lines, "started") and fake.opened == []


def test_an_error_after_the_gate_ends_in_the_error_exit_with_the_result_written(
    probe, setup, monkeypatch
):
    def no_copy(source, target):
        raise OSError("made-up: the disk is full")

    monkeypatch.setattr(probe.shutil, "copyfile", no_copy)
    fake = _fake()
    code, result, lines = _run(probe, setup, fake)
    assert code == command.EXIT["error"] == result["exit"]
    assert result["error"]["class"] == "OSError"
    assert _events(lines, "probe_failed") and not _events(lines, "started")
    assert fake.opened == [] and fake.pid is None  # HYSYS never started
    _gate_held(setup, lines)


# -- HYSYS: the start ------------------------------------------------------------------------


def test_the_sessions_start_timer_waits_for_the_wall_deadline(probe, setup, readable):
    _, _, lines = _run(probe, setup, _fake())
    (session,) = _events(lines, "session")
    assert session["start_timeout_s"] >= WALL_S == session["wall_s"]


def test_another_hysys_running_refuses_the_start_and_is_left_alone(probe, setup):
    fake = _fake(running_hysys=True)
    code, result, lines = _run(probe, setup, fake)
    assert code == command.EXIT["start_refused"] == result["exit"]
    assert fake.opened == [] and fake.table.killed == []
    assert 41000 in fake.table.processes  # the other HYSYS still runs
    assert not (setup.runs / FOLDER / "hysys_left.json").exists()
    _gate_held(setup, lines)


def test_a_start_error_with_its_process_known_is_ended_by_the_quit(probe, setup):
    fake = _fake()

    def factory(log):
        session = fake.session(log=log)
        real = session.start

        def start_then_fail():
            real()
            raise SessionError("made-up: a step after the dispatch failed")

        session.start = start_then_fail
        return session

    code, result, lines = _run(probe, setup, fake, session_factory=factory)
    assert code == command.EXIT["session"] == result["exit"]
    assert _events(lines, "start_error") and not _events(lines, "started")
    (quit_,) = _events(lines, "quit")
    assert quit_["pid"] == fake.pid and fake.alive is False
    assert fake.opened == []
    assert not (setup.runs / FOLDER / "hysys_left.json").exists()
    _gate_held(setup, lines)


def test_a_start_that_failed_before_its_process_was_known_keeps_the_marker(
    probe, setup
):
    fake = _fake()
    real = fake.dispatch

    def two_new(prog_id):
        app = real(prog_id)
        fake.table.processes[fake.pid + 1] = Entry(40, 133_000_000_000_000_001)
        return app

    fake.dispatch = two_new  # two new AspenHysys.exe: neither is known as the session's
    code, result, lines = _run(probe, setup, fake)
    assert code == command.EXIT["hysys_left"] == result["exit"]
    assert _events(lines, "start_refused") and not _events(lines, "started")
    (failed,) = _events(lines, "start_failed")
    assert failed["pid"] is None and "ownership_refusal" in failed
    (entry,) = _left_kept(setup, lines)
    assert [x["by"] for x in entry["left"]] == ["start"]
    assert entry["left"][0]["record"]["ownership_refusal"]
    assert fake.table.killed == [] and fake.opened == []
    (after,) = _events(lines, "protected_after")
    assert after["equal"] is True


def test_a_quit_that_fails_keeps_the_marker_and_names_the_process(
    probe, setup, readable
):
    fake = _fake()

    def factory(log):
        session = fake.session(log=log)

        def quit_fails():
            raise SessionError("made-up: the session's own HYSYS could not be ended")

        session.quit = quit_fails
        return session

    code, result, lines = _run(probe, setup, fake, session_factory=factory)
    assert code == command.EXIT["hysys_left"] == result["exit"]
    (started,) = _events(lines, "started")
    assert _events(lines, "quit_failed") and not _events(lines, "quit")
    (entry,) = _left_kept(setup, lines)
    (left,) = entry["left"]
    assert left["by"] == "quit" and left["pid"] == started["pid"]
    assert "could not be ended" in left["error"]
    assert result["parts"]["condenser"]["verified_reads"] == list(READS)
    assert fake.table.killed == []  # the probe ends no process itself


def test_too_little_time_left_after_the_start_opens_nothing(probe, setup):
    fake = _fake()
    # 270 s: after the start, less than the reserve for the end and a minute of work
    code, result, lines = _run(probe, setup, fake, {"deadline_min": "4.5"})
    assert code == command.EXIT["wall"] == result["exit"]
    assert _events(lines, "no_time_left") and _events(lines, "quit")
    assert fake.opened == []
    _gate_held(setup, lines)


def test_the_starts_own_time_is_taken_from_the_work(probe, setup, monkeypatch):
    # 330 s of wall: 90 s of work before the start, 30 s after a start of 60 s
    monkeypatch.setitem(fsf.TIMES, "start", 60.0)
    fake = _fake()
    code, _, lines = _run(probe, setup, fake, {"deadline_min": "5.5"})
    assert code == command.EXIT["wall"]
    (work,) = _events(lines, "work")
    assert work["work_s"] <= 330.0 - 60.0 - probe.END_RESERVE_S
    assert work["work_s"] < probe.MIN_WORK_S <= 330.0 - probe.END_RESERVE_S
    assert _events(lines, "no_time_left") and fake.opened == []
    _gate_held(setup, lines)


# -- HYSYS: the deadlines ---------------------------------------------------------------------


def test_a_stalled_put_is_ended_by_the_sessions_deadline_before_the_wall(
    probe, setup, unreadable
):
    # the get is not served here, so the stall is met first at the put
    fake = _fake(stall="condenser.VesselPressureDropValue")
    walls: list[int] = []
    code, result, lines = _run(probe, setup, fake, exit_fn=walls.append)
    assert code == command.EXIT["session"] == result["exit"]
    (started,) = _events(lines, "started")
    assert fake.table.killed == [started["pid"]]
    (kill,) = [c for c in fake.calls if c.kind == "kill"]
    (work,) = _events(lines, "work")
    # the session's own deadline kills at the end of the work, before the wall
    assert kill.t <= work["t"] + work["work_s"] + 1e-6
    assert kill.t <= WALL_S - probe.END_RESERVE_S + 1e-6 and walls == []
    assert "HYSYS is gone" in result["stopped"]
    last = result["calls"][-1]
    assert last["call"] == "VesselPressureDropValue.put 5.0" and not last["ok"]
    condenser = result["parts"]["condenser"]
    assert condenser["complete"] is False and "verified_reads" not in condenser
    assert "reboiler" not in result["parts"]
    assert not (setup.runs / FOLDER / "hysys_left.json").exists()
    _gate_held(setup, lines)


class _Ended(BaseException):
    """``os._exit``'s place: nothing of the probe runs on, but its finally blocks."""


def _wall(timers: ManualTimers):
    ended: list[int] = []

    def exit_fn(code: int) -> None:
        ended.append(code)
        raise _Ended

    return ended, exit_fn


def test_the_wall_watchdog_ends_only_the_probes_own_hysys(probe, setup, readable):
    fake = _fake()
    timers = ManualTimers()
    ended, exit_fn = _wall(timers)

    def factory(log):
        session = fake.session(log=log)
        opened = session.open

        def open_then_the_wall(path):
            case = opened(path)
            timers.fire_running()  # the wall deadline falls just after the open
            return case

        session.open = open_then_the_wall
        return session

    hooks = _hooks(
        probe, setup, fake, session_factory=factory, timer=timers, exit_fn=exit_fn
    )
    with pytest.raises(_Ended):
        probe.main(_argv(setup), hooks=hooks)
    assert ended == [command.EXIT["wall"]]
    lines = _lines(setup.runs / FOLDER)
    (started,) = _events(lines, "started")
    (wall,) = _events(lines, "wall_deadline")
    assert wall["stage"] == "probe32" and wall["pid"] == started["pid"]
    assert fake.table.killed == [started["pid"]]
    (kill,) = _events(lines, "wall_kill")
    assert kill["gone"] is True
    _gate_held(setup, lines)


def test_a_start_still_pending_at_the_wall_keeps_the_marker(probe, setup):
    fake = _fake()
    timers = ManualTimers()
    ended, exit_fn = _wall(timers)

    def pending(prog_id):
        timers.fire_running()  # the wall deadline falls while DispatchEx is pending
        raise AssertionError("not reached: the wall ends the probe")

    fake.dispatch = pending
    hooks = _hooks(probe, setup, fake, timer=timers, exit_fn=exit_fn)
    with pytest.raises(_Ended):
        probe.main(_argv(setup), hooks=hooks)
    assert ended == [command.EXIT["wall"]]
    lines = _lines(setup.runs / FOLDER)
    (wall,) = _events(lines, "wall_deadline")
    assert wall["start_pending"] is True and wall["pid"] is None
    first, *_ = _left_kept(setup, lines)
    assert first["by"] == "wall_deadline" and "pending" in first["left"][0]["what"]
    assert fake.table.killed == []


# -- HYSYS gone ------------------------------------------------------------------------------

GONE = {
    "RPC_S_CALL_FAILED": (FakeComError(RPC_S_CALL_FAILED, "made-up", None, None), True),
    "RPC_E_DISCONNECTED": (
        FakeComError(RPC_E_DISCONNECTED, "made-up", None, None),
        True,
    ),
    "the scode of a DISP_E_EXCEPTION": (
        FakeComError(
            DISP_E_EXCEPTION,
            "made-up",
            (0, None, None, None, 0, RPC_S_SERVER_UNAVAILABLE),
            None,
        ),
        True,
    ),
    "an HRESULT in args alone": (
        Exception(RPC_E_DISCONNECTED, "made-up", None, None),
        True,
    ),
    "E_INVALIDARG in a DISP_E_EXCEPTION": (
        FakeComError(
            DISP_E_EXCEPTION, "made-up", (0, None, None, None, 0, E_INVALIDARG), None
        ),
        False,
    ),
    "a plain error": (RuntimeError("made-up"), False),
}


@pytest.mark.parametrize("case", list(GONE))
def test_hysys_gone_is_told_by_the_hresult_or_the_scode(probe, case):
    error, gone = GONE[case]
    assert probe.server_gone(error) is gone


def test_a_call_that_finds_hysys_gone_is_recorded_and_stops_the_probe(probe):
    logged: list[tuple[str, dict]] = []
    rec = probe.Recorder(lambda event, record: logged.append((event, dict(record))))

    def gone():
        raise FakeComError(RPC_E_DISCONNECTED, "made-up", None, None)

    with pytest.raises(probe.ProbeStopped, match="HYSYS is gone"):
        rec.call("condenser", "a made-up read", gone)
    (entry,) = rec.calls
    assert entry["ok"] is False and entry["error"]["class"] == "FakeComError"
    assert logged == [("probe_call", entry)]


# -- the results file ---------------------------------------------------------------------------


def test_the_results_line_file_holds_every_call_and_the_summary(probe, setup, readable):
    code, result, _ = _run(probe, setup, _fake())
    (path,) = sorted(setup.results.glob("probe32_*.jsonl"))
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    assert rows[:-1] == result["calls"]
    summary = rows[-1]
    assert summary["probe"] == "P32" and summary["exit"] == code == 0
    assert summary["case_sha256"] == _sha(setup.case.read_bytes())
    assert summary["parts"] == result["parts"] and "calls" not in summary
    assert summary["column"] == COLUMN
