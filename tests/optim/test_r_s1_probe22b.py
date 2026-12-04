"""Stand-in tests of R-S1's probe 22b driver (probe 22 plus --manifest) (task 4): its plumbing around D0, with HYSYS, D0 and the census replaced
by stubs (no HYSYS). Bench test: it builds a P1-like folder from the stored cs4 fork files of the fixtures."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.optim.r_s1_helpers import ROOT

FIX = ROOT / "tests" / "optim" / "fixtures" / "cs4"
DRIVER = ROOT / "tools" / "hysys_probes" / "hysys_r_s1_probe22b_d0.py"


def load_driver():
    spec = importlib.util.spec_from_file_location("probe22", DRIVER)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def p1_folder(tmp: Path) -> Path:
    src = tmp / "p1"
    (src / "fork" / "outputs").mkdir(parents=True)
    (src / "fork" / "logs").mkdir(parents=True)
    for name in ("step7_unit_view.json", "step9_topology.json"):
        shutil.copy2(FIX / name, src / "fork" / "logs" / name)
    (src / "fork" / "logs" / "step1_descriptor_result.txt").write_text("a stand-in description", encoding="utf-8")
    (src / "fork" / "outputs" / "Case.hsc").write_bytes(b"stand-in case bytes")
    (src / "fork" / "fork_input.json").write_text("{}", encoding="utf-8")
    listing = {str(p.relative_to(src)).replace("\\", "/"): hashlib.sha256(p.read_bytes()).hexdigest()
               for p in sorted(src.rglob("*")) if p.is_file()}
    (src / "files_sha256.json").write_text(json.dumps(listing), encoding="utf-8")
    return src


class FakeSession:
    def __init__(self, log):
        self.started = self.quitted = False
        self.own_pid, self.own_started = None, None
        self.processes = SimpleNamespace(kill=lambda pid, started: True)

    def start(self):
        self.started, self.own_pid, self.own_started = True, 4242, 1

    def quit(self):
        self.quitted = True
        if not getattr(self, "quit_fails", False):
            self.own_pid = None
        else:
            raise RuntimeError("stand-in quit failure")


def protected(tmp: Path) -> list[str]:
    pairs = []
    for name in ("one.bin", "two.bin"):
        path = tmp / name
        path.write_bytes(name.encode())
        pairs.append(f"{path}={hashlib.sha256(path.read_bytes()).hexdigest()}")
    return pairs


def args(tmp: Path, src: Path, *extra: str, prot: bool = True) -> list[str]:
    base = ["--fork-from", str(src), "--runs-root", str(tmp / "runs"), "--run-name", "cs4_r-s1_d0_test",
            "--marker", str(tmp / "notes" / "HYSYS_IN_USE_R-S1.md"), *extra]
    return base + (["--protected", *protected(tmp)] if prot and "--check-only" not in extra else [])


@pytest.fixture()
def driver():
    module = load_driver()
    yield module
    module.HOOKS.clear()


def hooks(module, *, running=(), d0=None):
    sessions = []

    def make(log):
        sessions.append(FakeSession(log))
        return sessions[-1]

    module.HOOKS.update(session=make, census=lambda: {"listed": list(running), "running": list(running),
                                                       "unreadable": [], "error": None},
                        run_d0=d0 or (lambda session, **kw: SimpleNamespace(outcome="completed", close="ok", record=None,
                                                                             case=None, questions=None)))
    return sessions


def test_check_only_runs_d0s_offline_checks_on_the_stored_build(tmp_path, driver) -> None:
    src = p1_folder(tmp_path)
    assert driver.main(args(tmp_path, src, "--check-only")) == 0
    record = json.loads((tmp_path / "runs" / "cs4_r-s1_d0_test" / "probe22_record.json").read_text(encoding="utf-8"))
    assert record["offline_checks"] == "passed" and record["sketch2sim_file"].startswith(str(ROOT))
    assert not (tmp_path / "notes" / "HYSYS_IN_USE_R-S1.md").exists()


def test_a_copy_that_differs_is_refused_before_hysys(tmp_path, driver) -> None:
    src = p1_folder(tmp_path)
    (src / "fork" / "outputs" / "Case.hsc").write_bytes(b"changed")
    sessions = hooks(driver)
    assert driver.main(args(tmp_path, src)) == 2
    assert sessions == [] and not (tmp_path / "notes" / "HYSYS_IN_USE_R-S1.md").exists()


def test_a_running_hysys_is_refused_and_the_marker_removed(tmp_path, driver) -> None:
    src = p1_folder(tmp_path)
    sessions = hooks(driver, running=[777])
    assert driver.main(args(tmp_path, src)) == 2
    assert sessions == [] and not (tmp_path / "notes" / "HYSYS_IN_USE_R-S1.md").exists()


def test_completed_d0_quits_hysys_and_removes_the_marker(tmp_path, driver) -> None:
    src = p1_folder(tmp_path)
    sessions = hooks(driver)
    assert driver.main(args(tmp_path, src, "--package", "Package-Y")) == 0
    record = json.loads((tmp_path / "runs" / "cs4_r-s1_d0_test" / "probe22_record.json").read_text(encoding="utf-8"))
    assert sessions[0].started and sessions[0].quitted
    assert record["d0"]["outcome"] == "completed" and record["marker_removed"] is True
    assert record["package_replaced"]["to"] == "Package-Y"
    assert not (tmp_path / "notes" / "HYSYS_IN_USE_R-S1.md").exists()
    assert (tmp_path / "runs" / "cs4_r-s1_d0_test" / "files_sha256.json").exists()


def test_an_error_of_d0_still_quits_hysys(tmp_path, driver) -> None:
    src = p1_folder(tmp_path)

    def boom(session, **kw):
        raise RuntimeError("stand-in D0 error")

    sessions = hooks(driver, d0=boom)
    assert driver.main(args(tmp_path, src)) == 1
    assert sessions[0].quitted


def test_another_marker_refuses(tmp_path, driver) -> None:
    src = p1_folder(tmp_path)
    (tmp_path / "notes").mkdir()
    (tmp_path / "notes" / "HYSYS_IN_USE_OTHER.md").write_text("x", encoding="utf-8")
    sessions = hooks(driver)
    assert driver.main(args(tmp_path, src)) == 2
    assert sessions == [] and not (tmp_path / "notes" / "HYSYS_IN_USE_R-S1.md").exists()


def test_fewer_than_two_protected_pairs_refuse(tmp_path, driver) -> None:
    src = p1_folder(tmp_path)
    sessions = hooks(driver)
    assert driver.main(args(tmp_path, src, prot=False)) == 2
    assert sessions == []


def test_a_failed_quit_keeps_the_marker(tmp_path, driver) -> None:
    src = p1_folder(tmp_path)
    sessions = hooks(driver)
    original = driver.HOOKS["session"]

    def failing(log):
        session = original(log)
        session.quit_fails = True
        return session

    driver.HOOKS["session"] = failing
    assert driver.main(args(tmp_path, src)) == 9
    assert (tmp_path / "notes" / "HYSYS_IN_USE_R-S1.md").exists()


def test_a_changed_protected_hash_is_exit_5(tmp_path, driver) -> None:
    src = p1_folder(tmp_path)

    def d0(session, **kw):
        (tmp_path / "one.bin").write_bytes(b"changed")
        return SimpleNamespace(outcome="completed", close="ok", record=None, case=None, questions=None)

    hooks(driver, d0=d0)
    assert driver.main(args(tmp_path, src)) == 5
    assert (tmp_path / "notes" / "HYSYS_IN_USE_R-S1.md").exists()


def test_the_wall_deadline_ends_only_its_own_hysys(tmp_path, driver) -> None:
    import time as _time

    src = p1_folder(tmp_path)
    killed, left = [], []

    def slow(session, **kw):
        session.processes.kill = lambda pid, started: killed.append(pid) or True
        _time.sleep(3.0)
        return SimpleNamespace(outcome="completed", close="ok", record=None, case=None, questions=None)

    hooks(driver, d0=slow)
    driver.HOOKS["exit"] = left.append
    assert driver.main(args(tmp_path, src, "--deadline-min", "0.02")) == 11
    assert killed == [4242] and left == [11]
    record = json.loads((tmp_path / "runs" / "cs4_r-s1_d0_test" / "probe22_record.json").read_text(encoding="utf-8"))
    assert record["wall_deadline"]["killed"] is True and record["protected_equal"] is True
    assert (tmp_path / "notes" / "HYSYS_IN_USE_R-S1.md").exists()


def test_the_manifest_flag_is_read_and_hashed(tmp_path, driver) -> None:
    src = p1_folder(tmp_path)
    copy = tmp_path / "manifest_copy.json"
    copy.write_text((ROOT / "tests" / "optim" / "fixtures" / "cs4_inputs" / "spec_manifest.json").read_text(encoding="utf-8"), encoding="utf-8")
    assert driver.main(args(tmp_path, src, "--check-only", "--manifest", str(copy))) == 0
    record = json.loads((tmp_path / "runs" / "cs4_r-s1_d0_test" / "probe22_record.json").read_text(encoding="utf-8"))
    assert record["inputs"]["manifest"]["path"] == str(copy) and record["format"] == "r-s1-probe22b-record-1"
