"""Stand-in tests of probe 20 (stream B-S1, step 3): ``tools/hysys_probes/hysys_b_s1_probe20.py``.

The probe's functions run against :class:`fake_spec_flowsheet.FakeSpecFlowsheet` in
temporary folders: each part logs before and after, every part and every release keeps
its deadline, the light gate refuses before HYSYS starts, and no protected oracle case is
ever opened or copied. No test starts HYSYS (``fake_hysys.no_real_hysys``).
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


def _run(probe, setup, fake, **kwargs):
    paths, protected, base_sha = setup
    options = {
        "base_sha256": base_sha,
        "protected": protected,
        "session_factory": make_probe_session(fake),
        "clock": fake.clock,
        "stamp": "test",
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
    # every release had its own deadline and happened inside its part
    assert len(_events(lines, "release")) >= 12
    assert lines[-1]["event"] == "probe_end" and lines[-1]["exit"] == 0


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
    assert column["start_pair"]["CfsConverged"] is True
    assert column["start_pair"]["DegreesOfFreedom"] == 0
    assert sorted(column["start_pair"]["active"]) == ["Distillate Rate", "Reflux Ratio"]
    assert sorted(column["switched_back"]["active"]) == sorted(column["active0"])
    assert any(
        e["what"] == "cf.MaximumIterations = 1000" and e["ok"]
        for e in _events(lines, "call", part="d")
    )
    assert "MolecularWeightValue" in result["e"]["stream"]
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
    assert any(e["what"] == "P20b E-1.DutyValue = 300" for e in failed)
    assert failed[0]["error"]["class"] == "AttributeError"
    assert _events(lines, "part_end", part="b")[0]["outcome"] == "done"


def test_a_stalled_run_meets_its_deadline_and_one_restart_follows(probe, setup):
    fake = FakeSpecFlowsheet(stall="column_flowsheet.Run")
    code, lines = _run(probe, setup, fake)
    assert code == probe.EXIT_OK
    end_d = _events(lines, "part_end", part="d")[0]
    assert end_d["outcome"] == "timeout"
    start_d = _events(lines, "part_start", part="d")[0]
    # the column run's own deadline (120 s) fired, well inside the part's 420 s
    assert end_d["t"] - start_d["t"] < probe.PART_DEADLINE_S["d"]
    assert _events(lines, "session.timeout")
    assert len(_events(lines, "restarted")) == 1
    assert [e["outcome"] for e in _events(lines, "part_end", part="e")] == ["done"]
    assert [e["outcome"] for e in _events(lines, "part_end", part="f")] == ["done"]
    assert len(fake.table.killed) == 1  # only its own process, once


def test_the_wall_deadline_bounds_every_part(probe, setup):
    fake = FakeSpecFlowsheet()
    code, lines = _run(probe, setup, fake, deadline_min=1.0)
    assert code == probe.EXIT_OK
    starts = _events(lines, "part_start")
    assert starts and all(s["deadline_s"] <= 60.0 for s in starts)
    assert _events(lines, "part_skipped") or len(starts) == len(probe.PARTS)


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
    code, log_path = probe.run_probe(
        bad,
        protected=protected,
        session_factory=make_probe_session(fake),
        clock=fake.clock,
        stamp="bad",
    )
    assert code == probe.EXIT_GATE
    assert fake.pid is None and not paths.marker.exists()
    good = FakeSpecFlowsheet()
    _run(probe, setup, good)
    assert good.opened and all(Path(p).name == "work.hsc" for p in good.opened)
    assert all(not probe.is_protected(Path(p)) for p in good.opened)


def test_the_gate_refuses_before_hysys_starts(probe, setup):
    paths, protected, base_sha = setup
    # another stream's marker
    paths.marker.parent.mkdir(parents=True, exist_ok=True)
    other = paths.marker.parent / "HYSYS_IN_USE_A-S1.md"
    other.write_text("busy", encoding="utf-8")
    fake = FakeSpecFlowsheet()
    code, lines = _run(probe, setup, fake)
    assert code == probe.EXIT_GATE and fake.pid is None
    assert other.exists() and not paths.marker.exists()
    other.unlink()
    # a protected case whose hash differs
    fake = FakeSpecFlowsheet()
    code, _ = _run(
        probe, setup, fake, protected={**protected, "probe16_cs4_oracle.hsc": "0" * 64}
    )
    assert code == probe.EXIT_GATE and fake.pid is None
    # a base whose hash is not run 6's
    fake = FakeSpecFlowsheet()
    code, _ = _run(probe, setup, fake, base_sha256="1" * 64)
    assert code == probe.EXIT_GATE and fake.pid is None
    assert not list((paths.runs_root / "new_probe20").glob("*/work.hsc"))


def test_a_refused_start_leaves_no_marker(probe, setup):
    paths, _, _ = setup
    fake = FakeSpecFlowsheet(running_hysys=True)
    code, lines = _run(probe, setup, fake)
    assert code == probe.EXIT_START
    assert _events(lines, "start_refused") and not paths.marker.exists()
    assert fake.table.killed == []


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
