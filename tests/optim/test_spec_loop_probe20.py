"""Stand-in tests of probe 20 (stream B-S1, step 3): ``tools/hysys_probes/hysys_b_s1_probe20.py``.

The probe's functions run against :class:`fake_spec_flowsheet.FakeSpecFlowsheet` in
temporary folders: each part logs before and after, every part, every release and the
whole run keep their deadlines, the light gate refuses before HYSYS starts, and no
protected oracle case is ever opened or copied. No test starts HYSYS
(``fake_hysys.no_real_hysys``).
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path

import pytest

from .fake_hysys import no_real_hysys  # noqa: F401 - the autouse guard
from .fake_spec_flowsheet import FakeSpecFlowsheet, make_probe_session

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "tools" / "hysys_probes" / "hysys_b_s1_probe20.py"


@pytest.fixture(scope="module")
def probe():
    spec = importlib.util.spec_from_file_location("_b_s1_probe20", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
        yield module
    finally:
        sys.modules.pop(spec.name, None)


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


@pytest.fixture
def setup(tmp_path, probe):
    """A made-up base, two made-up protected cases and the folders of one machine."""
    base = tmp_path / "main" / "runs" / "m1_cs4" / "d1" / "run6" / "base.hsc"
    base.parent.mkdir(parents=True)
    base.write_bytes(b"a made-up case file")
    protected_dir = tmp_path / "main" / "tools" / "hysys_probes" / "results"
    protected_dir.mkdir(parents=True)
    protected = {}
    for name in probe.PROTECTED:
        data = f"made-up {name}".encode()
        (protected_dir / name).write_bytes(data)
        protected[name] = _sha(data)
    paths = probe.Paths(
        base=base,
        runs_root=tmp_path / "main" / "runs",
        marker=tmp_path / "main" / "logs" / "notes_B" / "HYSYS_IN_USE_B-S1.md",
        results_dir=tmp_path / "results",
        protected_dir=protected_dir,
    )
    return paths, protected, _sha(base.read_bytes())


def _run(probe, setup, fake, exits=None, **kwargs):
    paths, protected, base_sha = setup
    exits = [] if exits is None else exits
    options = {
        "base_sha256": base_sha,
        "protected": protected,
        "session_factory": make_probe_session(fake),
        "clock": fake.clock,
        "timer": fake.clock.timer,
        "sleep": fake.clock.sleep,
        "exit_fn": exits.append,
        "stamp": "test",
        "account": "test account",
    }
    options.update(kwargs)
    code, log_path = probe.run_probe(paths, **options)
    lines = [
        json.loads(line) for line in log_path.read_text(encoding="utf-8").splitlines()
    ]
    return code, lines


def _events(lines, event, **match):
    return [
        x
        for x in lines
        if x["event"] == event and all(x.get(k) == v for k, v in match.items())
    ]


def _gate(lines) -> dict:
    folder = Path(_events(lines, "probe_end")[-1]["run_folder"])
    return json.loads((folder / "probe20_gate.json").read_text(encoding="utf-8"))


def test_every_part_runs_and_logs_before_and_after(probe, setup):
    fake = FakeSpecFlowsheet()
    code, lines = _run(probe, setup, fake)
    assert code == probe.EXIT_OK
    for part in probe.PARTS:
        assert len(_events(lines, "part_start", part=part)) == 1, part
        ends = _events(lines, "part_end", part=part)
        assert [e["outcome"] for e in ends] == ["done"], part
        assert _events(lines, "call", part=part), part
    assert _events(lines, "part_g")[0]["outcome"] == "not run"
    outcomes = _events(lines, "outcomes")[0]["outcomes"]
    assert outcomes == {p: "done" for p in probe.PARTS}
    releases = _events(lines, "release")
    # a 3, b 2, c 4, d 2, e 1, f 1: one release per unit tried, two for the column
    assert len(releases) == 13 and all(r["is_solving_reads"] >= 1 for r in releases)
    assert _events(
        lines, "closed_unsaved"
    )  # the case is closed unsaved before the Quit
    assert lines[-1]["event"] == "probe_end" and lines[-1]["exit"] == 0
    assert _gate(lines)["exit"] == 0


def test_each_alternative_member_is_tried_on_its_own_unit(probe, setup):
    fake = FakeSpecFlowsheet()
    _, lines = _run(probe, setup, fake)
    units = {u: d["type"] for u, d in fake.units.items()}
    assert sorted(u for u, t in units.items() if t == "valveop") == [
        "P20a VLV-1",
        "P20a VLV-2",
        "P20a VLV-3",
        "P20f VLV",
    ]
    assert sorted(u for u, t in units.items() if t == "heaterop") == [
        "P20b E-1",
        "P20b E-2",
    ]
    assert sorted(u for u, t in units.items() if t == "pumpop") == [
        "P20c P-1",
        "P20c P-2",
    ]
    assert sorted(u for u, t in units.items() if t == "compressor") == [
        "P20c K-1",
        "P20c K-2",
    ]
    calls = [c["what"] for c in _events(lines, "call")]
    assert not any("Erase" in what for what in calls)


def test_the_parts_record_what_the_brief_asks(probe, setup):
    fake = FakeSpecFlowsheet()
    _, lines = _run(probe, setup, fake)
    result = {e["part"]: e["result"] for e in _events(lines, "part_end")}
    valve = result["a"]
    assert valve["outlet_pressure"]["Pressure"] == {"known": True, "value": 300.0}
    assert valve["pressure_drop"]["Pressure"]["value"] == 350.0
    assert valve["pressure_drop_value"]["Pressure"]["value"] == 400.0
    assert result["b"]["duty_value"]["Temperature"]["known"] is True
    assert result["c"]["pump"]["product_pressure_value"]["Pressure"]["value"] == 900.0
    assert result["c"]["compressor"]["outlet_pressure"]["Pressure"]["value"] == 2500.0
    column = result["d"]
    assert column["replaced"] == ["Comp Fraction", "Comp Recovery"]
    assert column["kept"] == ["Condenser Temperature"]
    pair = column["start_pair"]
    assert (
        pair["dof_after_release"] == 0
        and pair["CfsConverged"] is True
        and pair["DegreesOfFreedom"] == 0
    )
    assert sorted(pair["active"]) == [
        "Condenser Temperature",
        "Distillate Rate",
        "Reflux Ratio",
    ]
    assert sorted(column["switched_back"]["active"]) == sorted(column["active0"])
    assert any(
        e["what"] == "cf.MaximumIterations = 1000" and e["ok"]
        for e in _events(lines, "call", part="d")
    )
    assert result["e"]["stream"] == ["MolecularWeightValue"]
    # an object read is not a working name; a finite number is
    assert "MolecularWeight" not in result["e"]["component"]
    assert "MolecularWeight.GetValue('')" in result["e"]["component"]
    unsolved = result["f"]
    assert unsolved["Pressure"] == {"known": False, "value": -32767.0}
    assert unsolved["pressure_value"] == -32767.0
    assert unsolved["pressure_drop_known"] is False


def test_a_failed_member_is_logged_and_the_part_goes_on(probe, setup):
    fake = FakeSpecFlowsheet(unserved={"heater.DutyValue"})
    code, lines = _run(probe, setup, fake)
    assert code == probe.EXIT_OK
    failed = [e for e in _events(lines, "call", part="b") if not e["ok"]]
    assert any(e["what"] == "P20b E-2.DutyValue = 300" for e in failed)
    assert failed[0]["error"]["class"] == "AttributeError"
    assert _events(lines, "part_end", part="b")[0]["outcome"] == "done"


def test_a_stalled_run_meets_its_deadline_and_one_restart_follows(probe, setup):
    fake = FakeSpecFlowsheet(stall="column_flowsheet.Run")
    code, lines = _run(probe, setup, fake)
    assert code == probe.EXIT_OK
    end_d = _events(lines, "part_end", part="d")[0]
    assert end_d["outcome"] == "timeout"
    start_d = _events(lines, "part_start", part="d")[0]
    assert end_d["t"] - start_d["t"] < probe.PART_DEADLINE_S["d"]
    assert _events(lines, "session.timeout") and _events(lines, "kill")
    after = [c for c in _events(lines, "call", part="d") if c.get("after_kill")]
    assert all(not c["ok"] for c in after)
    assert len(_events(lines, "restarted")) == 1
    assert [e["outcome"] for e in _events(lines, "part_end", part="e")] == ["done"]
    assert [e["outcome"] for e in _events(lines, "part_end", part="f")] == ["done"]
    assert len(fake.table.killed) == 1  # only its own process, once


def test_a_stalled_release_meets_the_release_deadline(probe, setup):
    fake = FakeSpecFlowsheet(stall="solver.release")
    code, lines = _run(probe, setup, fake, parts=("a",), release_s=50.0)
    end_a = _events(lines, "part_end", part="a")[0]
    assert end_a["outcome"] == "timeout"
    assert 50.0 <= end_a["seconds"] < 60.0  # the release deadline, not the part's 300 s
    assert _events(lines, "kill") and len(fake.table.killed) >= 1


def test_the_wall_deadline_bounds_every_part(probe, setup):
    fake = FakeSpecFlowsheet()
    code, lines = _run(probe, setup, fake, deadline_min=6.0)
    starts = _events(lines, "part_start")
    left = 6.0 * 60 - probe.QUIT_RESERVE_S
    assert starts and all(s["deadline_s"] <= left for s in starts)


def test_the_wall_watchdog_keeps_the_marker_while_a_start_is_pending(probe, setup):
    paths, _, _ = setup
    fake = FakeSpecFlowsheet(stall="application.DispatchEx")
    exits: list[int] = []
    code, lines = _run(probe, setup, fake, exits=exits, deadline_min=8.0)
    assert exits == [probe.EXIT_WALL]
    assert _events(lines, "wall_deadline")[0]["pid"] is None
    assert fake.table.killed == []  # a pending start is never killed
    assert _events(lines, "marker_kept") and paths.marker.exists()
    assert _gate(lines)["exit"] == probe.EXIT_WALL


def test_the_wall_watchdog_kills_only_the_own_process(probe, setup, tmp_path):
    paths, protected, base_sha = setup
    fake = FakeSpecFlowsheet()
    rec = probe.Recorder(tmp_path / "w.jsonl", clock=fake.clock)
    session = fake.session(log=rec.session_log)
    session.processes = probe.LoggingTable(session.processes, rec)
    session.start()
    paths.marker.parent.mkdir(parents=True, exist_ok=True)
    paths.marker.write_text("marker", encoding="utf-8")
    folder = tmp_path / "run"
    folder.mkdir()
    before = probe.protected_hashes(paths.protected_dir, protected)
    finish = probe.Finish(rec, paths, folder, protected, before, base_sha, rec.path)
    exits: list[int] = []
    probe.wall_watchdog_action(session, finish, exits.append, {"starting": False})()
    assert fake.table.killed == [session.own_pid]
    assert exits == [probe.EXIT_WALL] and not paths.marker.exists()
    assert (
        json.loads((folder / "probe20_gate.json").read_text(encoding="utf-8"))["exit"]
        == probe.EXIT_WALL
    )
    probe.wall_watchdog_action(session, finish, exits.append, {"starting": False})()
    assert len(fake.table.killed) == 1 and exits == [
        probe.EXIT_WALL
    ]  # once: the second firing does nothing


def test_protected_paths_are_refused_and_never_opened(probe, setup, tmp_path):
    paths, protected, _ = setup
    for name in (
        "probe16_cs4_oracle.hsc",
        "probe99_other_oracle.hsc",
        "PROBE11_CS4_ORACLE.HSC",
    ):
        with pytest.raises(probe.ProtectedPath):
            probe.refuse_protected(paths.protected_dir / name, "test")
    assert not probe.is_protected(tmp_path / "work.hsc")
    fake = FakeSpecFlowsheet()
    bad = probe.Paths(
        paths.protected_dir / "probe16_cs4_oracle.hsc",
        paths.runs_root,
        paths.marker,
        paths.results_dir,
        paths.protected_dir,
    )
    code, _ = _run(probe, (bad, protected, setup[2]), fake, stamp="bad")
    assert code == probe.EXIT_GATE
    assert fake.pid is None and not paths.marker.exists()
    good = FakeSpecFlowsheet()
    _run(probe, setup, good)
    assert good.opened and all(Path(p).name == "work.hsc" for p in good.opened)
    assert all(not probe.is_protected(Path(p)) for p in good.opened)


def test_the_gate_refuses_before_hysys_starts(probe, setup):
    paths, protected, base_sha = setup
    paths.marker.parent.mkdir(parents=True, exist_ok=True)
    other = paths.marker.parent / "HYSYS_IN_USE_A-S1.md"
    other.write_text("busy", encoding="utf-8")
    fake = FakeSpecFlowsheet()
    code, _ = _run(probe, setup, fake)
    assert code == probe.EXIT_GATE and fake.pid is None
    assert other.exists() and not paths.marker.exists()
    other.unlink()
    fake = FakeSpecFlowsheet()
    code, _ = _run(
        probe, setup, fake, protected={**protected, "probe16_cs4_oracle.hsc": "0" * 64}
    )
    assert code == probe.EXIT_GATE and fake.pid is None
    fake = FakeSpecFlowsheet()
    code, _ = _run(probe, setup, fake, base_sha256="1" * 64)
    assert code == probe.EXIT_GATE and fake.pid is None
    assert not list((paths.runs_root / "new_probe20").glob("*/work.hsc"))


def test_a_failure_after_the_marker_removes_it(probe, setup, monkeypatch):
    paths, _, _ = setup

    def broken_copy(*args, **kwargs):
        raise OSError("the disk is full")

    monkeypatch.setattr(probe.shutil, "copyfile", broken_copy)
    fake = FakeSpecFlowsheet()
    code, lines = _run(probe, setup, fake)
    assert code == probe.EXIT_GATE and fake.pid is None
    assert _events(lines, "marker_written") and not paths.marker.exists()


def test_a_refused_start_leaves_no_marker(probe, setup):
    paths, _, _ = setup
    fake = FakeSpecFlowsheet(running_hysys=True)
    code, lines = _run(probe, setup, fake)
    assert code == probe.EXIT_START
    assert _events(lines, "start_refused") and not paths.marker.exists()
    assert fake.table.killed == []


def test_a_start_error_is_not_exit_zero(probe, setup, monkeypatch):
    paths, _, _ = setup
    fake = FakeSpecFlowsheet()

    def broken(prog_id):
        raise RuntimeError("the COM server could not be created")

    monkeypatch.setattr(fake, "dispatch", broken)
    code, lines = _run(probe, setup, fake)
    assert code == probe.EXIT_SESSION
    assert _events(lines, "start_failed") and _gate(lines)["exit"] == probe.EXIT_SESSION
    assert not paths.marker.exists()


def test_the_run_folder_and_the_marker(probe, setup):
    paths, _, base_sha = setup
    fake = FakeSpecFlowsheet()
    code, lines = _run(probe, setup, fake)
    folder = Path(_events(lines, "probe_end")[0]["run_folder"])
    assert folder.parent == paths.runs_root / "new_probe20"
    assert _sha((folder / "work.hsc").read_bytes()) == base_sha
    gate = json.loads((folder / "probe20_gate.json").read_text(encoding="utf-8"))
    assert gate["protected_before"] == gate["protected_after"]
    assert _events(lines, "marker_written") and _events(lines, "marker_removed")
    assert not paths.marker.exists()
    assert (paths.results_dir / "probe20_test.jsonl").is_file()


def test_the_marker_must_be_absolute(probe):
    with pytest.raises(SystemExit):
        probe.main(["--marker", "logs/notes_B/HYSYS_IN_USE_B-S1.md"])
