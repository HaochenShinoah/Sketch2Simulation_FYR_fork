"""Isolate first-E1 imports from the historical Run 3 producer and its checkout path."""

import hashlib
import importlib.abc
import importlib.util
import json
import os
import subprocess
import sys
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from zipfile import ZipFile

import pytest


def guard_child(forbid_tools, work):
    attempts = []

    class BlockNativeAndTools(importlib.abc.MetaPathFinder):
        def find_spec(self, fullname, path=None, target=None):
            first = fullname.partition(".")[0]
            if first in {"win32com", "comtypes", "pythoncom"}:
                raise AssertionError("This import test cannot use COM")
            if forbid_tools and first == "tools":
                attempts.append(fullname)
                raise ModuleNotFoundError(
                    "historical tools are forbidden", name=fullname
                )
            return None

    def audit(event, args):
        if event in {
            "subprocess.Popen",
            "os.system",
            "os.startfile",
            "os.startfile/2",
            "socket.connect",
        }:
            raise AssertionError("This child cannot start a process or use the network")
        if event == "open" and isinstance(args[0], (str, bytes)):
            file = Path(os.fsdecode(args[0]))
            if file.name.lower() in {
                ".env",
                "probe11_cs4_oracle.hsc",
                "probe16_cs4_oracle.hsc",
                "probe11_cs4_oracle.json",
                "probe16_cs4_oracle.json",
            }:
                raise AssertionError("This child cannot read protected inputs")
            if isinstance(args[2], int) and args[2] & (
                os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC
            ):
                assert file.resolve().is_relative_to(work)

    sys.addaudithook(audit)
    sys.meta_path.insert(0, BlockNativeAndTools())
    return attempts


def stage_signed_sources(archive_path, project, pins):
    """Verify the full historical release before staging any of its Python files."""
    with ZipFile(archive_path) as archive:
        assert sorted(archive.namelist()) == sorted(pins), (
            "attempt-3 source roster differs"
        )
        sources = {}
        for name, expected in pins.items():
            path = Path(name)
            assert path.parts[0] == "sketch2sim" and ".." not in path.parts
            assert path.suffix == ".py"
            data = archive.read(name)
            assert hashlib.sha256(data).hexdigest() == expected, (
                f"attempt-3 source differs: {name}"
            )
            sources[path] = data
    for path, data in sources.items():
        target = project / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)


def stage_attempt3_sources(root, work):
    # The used host owns this release and its hashes. Stage its exact code under
    # the original relative names, without material from the owner's machine.
    relative_host = Path("tools/hysys_probes/hysys_owner_first_e1_attempt3.py")
    source = (root / relative_host).read_bytes()
    assert hashlib.sha256(source).hexdigest() == (
        "4d6d99358f612fc7387badafd02d9663a413f93ad7027c8f88852b30e0dd81b8"
    )
    project = work / "retired_attempt3"
    staged_host = project / relative_host
    staged_host.parent.mkdir(parents=True)
    staged_host.write_bytes(source)
    spec = importlib.util.spec_from_file_location(
        "_read_only_owner_declarations", staged_host
    )
    host = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = host
    spec.loader.exec_module(host)
    assert host.ROOT == project

    archive = root / "tests/optim/fixtures/first_e1/attempt3_scientific_sources.zip"
    pins = {name: host.RELEASE_FILES[name] for name in host.RELEASE_SOURCE_PATHS}
    stage_signed_sources(archive, project, pins)
    return host


def probe(root, mode):
    work = Path.cwd().resolve()
    initial = tuple(sys.path)
    assert sys.flags.isolated and sys.dont_write_bytecode and sys.flags.utf8_mode
    assert Path(sys.prefix).resolve() == (root / ".venv").resolve()
    assert root not in [Path(p).resolve() for p in initial] and "" not in initial
    assert not any(name in sys.modules for name in ("tools", "sketch2sim", "win32com"))
    denied = guard_child(mode == "first-e1", work)

    if mode == "first-e1":
        host = stage_attempt3_sources(root, work)
        loader = host.install_sources()

        from sketch2sim.optim import m2_driver
        from sketch2sim.optim import m2_run3_evidence as evidence

        assert (
            evidence.__loader__
            is m2_driver.__loader__
            is m2_driver.run6.__loader__
            is loader
        )
        assert "producer" not in vars(evidence) and not denied
        assert m2_driver.Run3Profile is evidence.Run3Profile
        with (
            ExitStack() as locks,
            pytest.raises(m2_driver.MissingSource, match="registered first-E1 host"),
        ):
            m2_driver.qualify_first_e1_owner(None, None, None, locks, host_context=None)
        assert tuple(sys.path) == initial and "tools" not in sys.modules and not denied
        # Trigger each historical API explicitly. The same deny hook now fires.
        for operation in (
            lambda: evidence.producer,
            lambda: evidence.verify_sources(None),
            lambda: evidence.validate_producer(*(None,) * 8),
        ):
            with pytest.raises(
                ModuleNotFoundError, match="historical tools are forbidden"
            ):
                operation()
        assert len(denied) == 3 and "producer" not in vars(evidence)
    else:
        # Conventional, non-native historical callers have the checkout available.
        sys.path.append(str(root))
        from sketch2sim.optim import m2_run3_evidence as evidence

        assert "producer" not in vars(evidence) and "tools" not in sys.modules
        if mode == "verify-first":
            # This is the historical comparison against the independent reviewed
            # driver pin. Nothing that needs a case or historical log is reached.
            with pytest.raises(evidence.MissingSource, match="gate's reviewed source"):
                evidence.verify_sources(SimpleNamespace(producer_sha256="0" * 64))
        from sketch2sim.optim.m2_run3_evidence import producer
        from tools.hysys_probes import hysys_cs4_run3_d1

        assert vars(evidence)["producer"] is producer is hysys_cs4_run3_d1
        file = root / "tools/hysys_probes/hysys_cs4_run3_d1.py"
        assert Path(producer.__file__) == file
        assert hashlib.sha256(file.read_bytes()).hexdigest() == (
            "67625107e4bbc066722e597495bcab525e2d237330828edff7e490c026ba669f"
        )
        producer.LIVE_PROFILE.check_live(2)
        assert (
            producer.LIVE_PROFILE.watchdog_s == 5832
            and producer.LIVE_PROFILE.emergency_s == 250
        )
    print(json.dumps({"mode": mode, "forbidden_imports": len(denied)}))


@pytest.mark.parametrize("damage", ["missing", "changed", "duplicate"])
def test_rejects_damaged_attempt3_sources_before_staging(tmp_path, damage):
    first = "sketch2sim/__init__.py"
    last = "sketch2sim/final.py"
    pins = {name: hashlib.sha256(b"").hexdigest() for name in (first, last)}
    archive_path = tmp_path / "altered.zip"
    project = tmp_path / "staged"
    with ZipFile(archive_path, "w") as archive:
        archive.writestr(first, b"")
        if damage != "missing":
            archive.writestr(last, b"changed" if damage == "changed" else b"")
        if damage == "duplicate":
            with pytest.warns(UserWarning, match="Duplicate name"):
                archive.writestr(last, b"")
    message = "source differs" if damage == "changed" else "source roster differs"
    with pytest.raises(AssertionError, match=message):
        stage_signed_sources(archive_path, project, pins)
    assert not project.exists()


@pytest.mark.parametrize("mode", ["first-e1", "verify-first", "producer-first"])
def test_fresh_process_import_boundary(tmp_path, mode):
    root = Path(__file__).resolve().parents[2]
    venv = root / ".venv/Scripts/python.exe"
    # Use the venv's normal Python identity with no inherited Python or user
    # path controls, just as an isolated invocation from a fresh temp directory.
    env = {
        k: os.environ[k]
        for k in ("SystemRoot", "WINDIR", "COMSPEC", "PATH")
        if k in os.environ
    }
    env.update(TEMP=str(tmp_path), TMP=str(tmp_path), __PYVENV_LAUNCHER__=str(venv))
    completed = subprocess.run(
        [
            str(venv),
            "-I",
            "-B",
            "-X",
            "utf8",
            str(Path(__file__).resolve()),
            str(root),
            mode,
        ],
        executable=sys._base_executable,
        cwd=tmp_path,
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        encoding="utf-8",
        timeout=45,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    assert completed.returncode == 0, completed.stderr
    assert json.loads(completed.stdout) == {
        "mode": mode,
        "forbidden_imports": 3 if mode == "first-e1" else 0,
    }


if __name__ == "__main__":
    probe(Path(sys.argv[1]), sys.argv[2])
