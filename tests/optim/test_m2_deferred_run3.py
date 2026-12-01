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


# Keep the original verifier as literal bytes. Its used host still authenticates
# the whole reconstructed loop before the isolated importer can load it.
RETIRED_PLATEAU_CHECK = b'''    def _check_plateau(
        self,
        current: Sequence[Row],
        prefix: Sequence[Row],
        space: Space,
        point: ReferencePoint,
    ) -> None:
        """Check necessary paid observations and any contradiction common to A5's choices."""
        limits = self.record.get("stop_limits")
        window = limits["hv_window"]
        archive = [r for r in current if r["origin"] != "densify"]
        mandatory = [r for r in prefix if r["origin"] != "densify"]
        required = backbone.required_slack_ids(mandatory, space)
        paid = [
            r["eval_id"]
            for r in current
            if r["origin"] == "densify" and measured_feasible(r, required)
        ]
        if len(paid) < window:
            raise ConfigError(
                f"the stored plateau needs {window} complete feasible paid densify rows; the ledger has {len(paid)}"
            )

        # Every returned phase-2 archive includes the actual design prefix. The
        # non-densify search rows contain every possible addition. Within the same
        # B5 pool rule extrema are monotone, so matching endpoint extrema prove the
        # numerical transform for every possible returned subset (including cache hits).
        if required != backbone.required_slack_ids(archive, space):
            # Only legacy analytical descriptions infer constraints from observed rows.
            return
        initial = backbone.archive_frame(mandatory, self.spec.objectives, required)
        outer = backbone.archive_frame(archive, self.spec.objectives, required)
        if (
            initial is None
            or outer is None
            or (
                initial.rule != outer.rule
                or initial.ideal != outer.ideal
                or initial.nadir != outer.nadir
            )
        ):
            return
        previous = paid[-window - 1] if len(paid) > window else paid[0] - 1
        geometry = DensifyGeometry(
            self.base_case_id,
            self.spec.objectives,
            initial,
            point,
            required_slacks=required,
        )

        def supports(origins):
            population = [row for row in current if row["origin"] in origins]

            def volume_through(eval_id):
                return geometry.incumbent(
                    [row for row in population if row["eval_id"] <= eval_id]
                ).hypervolume

            values = [volume_through(eval_id) for eval_id in paid[-window:]]
            return plateau(
                values, volume_through(previous), window, limits["hv_plateau_pct"]
            )

        # The governing population is unrecorded. Only reject a numerical verdict
        # contradicted under both of the owner's still-open alternatives.
        if not supports(SEARCH_ORIGINS) and not supports(ELIGIBLE_ORIGINS):
            raise ConfigError(
                "both measured-hypervolume populations contradict the stored plateau"
            )

'''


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

    # Reverse later releases only when a file differs from the signed
    # roster. The entire reconstructed byte stream must still match its old pin.
    reverse_edits = {
        "sketch2sim/optim/engine/loop.py": (
            (
                b"                archive = backbone_result.archive\n",
                b"                archive = [\n"
                b'                    row for row in backbone_result.archive if row["origin"] != "densify"\n'
                b"                ]\n",
            ),
            (
                b"from sketch2sim.optim.engine.trust_region import (\n",
                b"from sketch2sim.optim.engine.trust_region import (\n    ELIGIBLE_ORIGINS,\n",
            ),
            (
                b"and densification over the full feasible search archive. The analytical\n"
                b"single-objective harness keeps its qLogNEI algorithm.",
                b"and measured hypervolume densification. The owner still holds the B4/A14a measured\n"
                b"population. The analytical single-objective harness keeps its qLogNEI algorithm.",
            ),
            (
                b"def _densify_populations() -> _DensifyPopulations:\n",
                b"def _measured_origins() -> tuple[str, ...]:\n"
                b'    """B4 and A14a still need Haochen\'s measured-hypervolume population decision."""\n'
                b"    raise ConfigError(\n"
                b'        "production dispatch awaits Haochen\'s decision on the measured hypervolume "\n'
                b'        "population for B4 and A14a"\n'
                b"    )\n\n\n"
                b"def _densify_populations() -> _DensifyPopulations:\n"
                b"    # Haochen's 03:32 answer includes screening in every centre contribution.\n",
            ),
            (
                b"return _DensifyPopulations(SEARCH_ORIGINS, SEARCH_ORIGINS)",
                b"return _DensifyPopulations(SEARCH_ORIGINS, _measured_origins())",
            ),
        ),
        "sketch2sim/optim/hysys/com_facts.py": (
            (b"R[23456]|E1|TLB", b"R[23456]|TLB"),
            (b"R5, R6, E1 or TLB", b"R5, R6 or TLB"),
        ),
        "sketch2sim/optim/m2_run6_evidence.py": (
            (
                b"# Haochen qualified the R6 and first-E1 registry readers separately against the\n"
                b"# same eight inputs, 24 other planning sources and complete Run 6 plan digest.\n",
                b"# Haochen qualified this second 25-file combination for the same eight inputs\n"
                b"# and complete plan digest. Only the registry reader changed when R6 was published.\n",
            ),
            (
                b"FIRST_E1_REGISTRY_READER = (\n"
                b"    PUBLISHED_REGISTRY_READER[0],\n"
                b'    "587547cf091b30dac6f75a3d733f30e7f67872500756f8d148137ea405ade663",\n'
                b")\n",
                b"",
            ),
            (
                b"            observed == expected\n"
                b"            or (name, observed)\n"
                b"            in (PUBLISHED_REGISTRY_READER, FIRST_E1_REGISTRY_READER),\n",
                b"            observed == expected or (name, observed) == PUBLISHED_REGISTRY_READER,\n",
            ),
        ),
    }
    for name in host.RELEASE_SOURCE_PATHS:
        assert Path(name).parts[0] == "sketch2sim" and Path(name).suffix == ".py"
        data = (root / name).read_bytes()
        expected = host.RELEASE_FILES[name]
        if hashlib.sha256(data).hexdigest() != expected:
            if name == "sketch2sim/optim/engine/loop.py":
                start = data.index(b"    def _check_plateau(")
                end = data.index(b"    def _freeze_boundary(", start)
                data = data[:start] + RETIRED_PLATEAU_CHECK + data[end:]
            for current, retired in reverse_edits.get(name, ()):
                assert data.count(current) == 1, name
                data = data.replace(current, retired)
        assert hashlib.sha256(data).hexdigest() == expected, name
        target = project / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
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
