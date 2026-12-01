"""Exercise the third first-E1 registration against the public M2 and scientific entries."""

import hashlib
import importlib.util
import json
import os
import re
import sys
import time
from contextlib import ExitStack, contextmanager
from dataclasses import asdict
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest

from . import test_m2_driver as simulation
from . import test_m2_first_e1_attempt2 as attempt2
from . import test_m2_first_e1_attestation as attestation
from . import test_m2_first_e1_driver as public

offline = attempt2.offline
second = attempt2.replacement
write_json = attempt2.write_json

PROBES = Path("tools/hysys_probes")
THIRD = PROBES / "hysys_owner_first_e1_attempt3.py"
SCIENCE = PROBES / "hysys_cs4_first_e1_base.py"
DATE = "20300101T020304567"


def load(name, file, monkeypatch):
    # Load declarations under a private name. Neither script's entry point runs.
    spec = importlib.util.spec_from_file_location(name, file)
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, name, module)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize(
    ("program", "batch_prefix", "claim", "reservation", "attempt"),
    [
        (
            "hysys_owner_first_e1_host.py",
            "x2_first_e1_",
            "x2_first_e1_attempt.json",
            "first_e1_host_run6",
            None,
        ),
        (
            "hysys_owner_first_e1_attempt2.py",
            "x2_first_e1_attempt2_",
            "x2_first_e1_attempt2_claim.json",
            "first_e1_host_run6_attempt2",
            "first-e1-run6-attempt2",
        ),
        (
            "hysys_owner_first_e1_attempt3.py",
            "x2_first_e1_attempt3_",
            "x2_first_e1_attempt3_claim.json",
            "first_e1_host_run6_attempt3",
            "first-e1-run6-attempt3",
        ),
    ],
)
def test_all_three_hosts_select_distinct_unchanged_locations(
    program, batch_prefix, claim, reservation, attempt, monkeypatch
):
    from sketch2sim.optim import m2_driver as m2

    reader = m2.run6
    host = load("_third_candidate_layout", reader.ROOT / PROBES / program, monkeypatch)
    monkeypatch.setitem(sys.modules, "hysys_owner_first_e1_host", host)
    monkeypatch.setitem(sys.modules, "__main__", host)
    actual, layout = reader.first_e1_owner()
    assert actual is m2._first_host() is host
    assert layout.program == host.HOST == reader.ROOT / PROBES / program
    assert layout.claim == host.CLAIM == reader.HOST_LOGS / claim
    assert layout.reservation == host.RESERVATION / "registration.json"
    assert layout.reservation.parent == reader.ROOT / "runs" / reservation
    assert layout.attempt == attempt == getattr(host, "ATTEMPT", None)
    for prefix in ("x2_first_e1_", "x2_first_e1_attempt2_", "x2_first_e1_attempt3_"):
        assert bool(re.fullmatch(layout.batch_pattern, prefix + DATE)) == (
            prefix == batch_prefix
        )


@pytest.fixture
def third(tmp_path, monkeypatch):
    from sketch2sim.optim import m2_driver as m2

    reader = m2.run6
    root, logs = tmp_path / "project", tmp_path / "host"
    (root / PROBES).mkdir(parents=True)
    for relative in (THIRD, SCIENCE):
        (root / relative).write_bytes((reader.ROOT / relative).read_bytes())
    program = root / THIRD
    host = load("_third_candidate_host", program, monkeypatch)
    science = load("_third_candidate_science", root / SCIENCE, monkeypatch)
    assert hashlib.sha256((root / SCIENCE).read_bytes()).hexdigest() == host.SCIENCE_PIN

    # Only external storage roots, marker I/O and the host-installed module loader
    # are substituted. Registered host names and M2 routing retain their real values.
    monkeypatch.setattr(reader, "ROOT", root)
    monkeypatch.setattr(reader, "HOST_LOGS", logs)
    monkeypatch.setattr(reader, "__loader__", host.SourceLoader({}))
    monkeypatch.setattr(host, "LOG_ROOT", logs)
    monkeypatch.setattr(host, "CLAIM", logs / host.CLAIM.name)
    monkeypatch.setattr(host, "R6_BATCH", logs / host.R6_BATCH.name)
    marker = logs / "temporary-marker"
    monkeypatch.setattr(host, "both_markers_absent", lambda: not marker.exists())

    def local_path(filename):
        path = Path(filename)
        assert tmp_path in path.parents
        return path

    def read_marker(claim):
        assert marker.read_bytes() == host.canonical(claim)

    monkeypatch.setattr(host, "path", local_path)
    monkeypatch.setattr(host, "read_marker", read_marker)
    monkeypatch.setitem(sys.modules, science.HOST_MODULE, host)
    monkeypatch.setitem(sys.modules, "__main__", host)
    monkeypatch.setattr(sys, "argv", [str(program), "--private"])

    batch = logs / ("x2_first_e1_attempt3_" + DATE)
    reservation = host.RESERVATION / "registration.json"
    origin = time.monotonic()
    claim = dict(
        profile=host.PROFILE,
        attempt=host.ATTEMPT,
        log_dir=str(batch),
        registration_uuid=str(uuid4()),
        script_sha256=host.SCIENCE_PIN,
        host_sha256=hashlib.sha256(program.read_bytes()).hexdigest(),
        study=str(host.STUDY),
        c0_run_id=host.C0_RUN_ID,
        first_e1_pin=host.ATTESTATION_PIN,
        supervisor_pid=os.getppid(),
        supervisor_birth=11,
        supervisor_image="python.exe",
        owner_pid=105,
        owner_birth=10,
        owner_image="powershell.exe",
        handoff_sha256="a" * 64,
        owner_sha256="b" * 64,
        started_monotonic=origin,
        inclusive_limit_s=host.TOTAL,
    )
    receipt = dict(
        verified=True,
        run=6,
        registration_uuid=host.R6_UUID,
        child_exit=0,
        accepted_base=True,
        endpoints={"producer": "matched", "reopened": "matched"},
        log_dir=str(host.R6_BATCH),
        timing={"closed_elapsed_s": 2.5},
    )

    def publish():
        destination = Path(claim["log_dir"])
        for file in (host.CLAIM, reservation, destination / "registration.json"):
            write_json(file, claim)
        shared = {
            "registration_uuid": claim["registration_uuid"],
            "claim_sha256": host.claim_record(claim),
        }
        stdout = host.canonical(receipt)
        (destination / "historical_stdout.txt").write_bytes(stdout)
        write_json(destination / "preparation.json", {**shared, "immutable": {}})
        write_json(
            destination / "historical.json",
            {
                **shared,
                "auditor_pid": 104,
                "actual_exit": 0,
                "r6_host_sha256": reader.HOST_SHA,
                "observed_monotonic": origin + 1,
                "stdout_sha256": host.sha(stdout),
                "result": receipt,
            },
        )
        write_json(
            destination / "phase_historical.json",
            {
                **shared,
                "phase": "historical",
                "started": origin,
                "end": host.end_for("historical", origin, origin),
            },
        )

    def phase(name, stack):
        return host.active_context(
            claim, stack, receipt, name, time.monotonic() + 120, None
        )

    publish()
    return SimpleNamespace(
        m=m2,
        r=reader,
        host=host,
        science=science,
        program=program,
        batch=batch,
        claim=claim,
        receipt=receipt,
        marker=marker,
        reservation=reservation,
        publish=publish,
        phase=phase,
    )


def test_actual_third_program_holds_all_registration_copies(third):
    h = third
    with ExitStack() as stack, h.phase("qualify", stack) as context:
        host, receipt, evidence = h.r._first_e1_handoff(context, h.receipt, stack)
        assert host is h.m._first_host() is h.host
        assert receipt == h.receipt and evidence == {}
        for file in (
            h.program,
            h.host.CLAIM,
            h.reservation,
            h.batch / "registration.json",
        ):
            with pytest.raises(PermissionError):
                with file.open("ab"):
                    pytest.fail("A writer opened a held registered input")


@pytest.mark.parametrize("other", ["first", "second", "unregistered"])
@pytest.mark.parametrize("field", ["attempt", "batch", "claim", "reservation"])
def test_third_program_refuses_crossed_or_unknown_registration(third, field, other):
    h = third
    namespace = {"first": "", "second": "_attempt2", "unregistered": "_attempt4"}[other]
    if field == "attempt":
        if namespace:
            h.claim["attempt"] = "first-e1-run6-" + namespace[1:]
        else:
            del h.claim["attempt"]
        h.publish()
    elif field == "batch":
        h.claim["log_dir"] = str(h.r.HOST_LOGS / f"x2_first_e1{namespace}_{DATE}")
        h.publish()
    elif field == "claim":
        filename = (
            f"x2_first_e1{namespace}_claim.json"
            if namespace
            else "x2_first_e1_attempt.json"
        )
        h.host.CLAIM.rename(h.r.HOST_LOGS / filename)
    else:
        wrong = (
            h.r.ROOT / "runs" / f"first_e1_host_run6{namespace}" / "registration.json"
        )
        wrong.parent.mkdir()
        h.reservation.rename(wrong)
    with ExitStack() as stack, pytest.raises((ValueError, OSError, h.host.HostError)):
        with h.phase("qualify", stack) as context:
            h.r._first_e1_handoff(context, h.receipt, stack)


def test_second_program_cannot_admit_the_third_registration(second):
    second.claim["attempt"] = "first-e1-run6-attempt3"
    second.publish()
    with (
        ExitStack() as stack,
        pytest.raises(second.r.MissingSource, match="attempt differs"),
    ):
        second.r._first_e1_handoff(second.context, second.receipt, stack)


def test_future_program_is_refused_even_if_it_contains_byte_identical_source(
    third, monkeypatch
):
    future = third.program.with_name("hysys_owner_first_e1_attempt4.py")
    future.write_bytes(third.program.read_bytes())
    host = load("_unreleased_science_owner", future, monkeypatch)
    monkeypatch.setitem(sys.modules, "hysys_owner_first_e1_host", host)
    monkeypatch.setitem(sys.modules, "__main__", host)
    with pytest.raises(third.r.MissingSource, match="registered first-E1 host"):
        third.m._first_host()


def test_third_science_and_m2_spend_the_same_c0_point_only_once(
    third, tmp_path, monkeypatch
):
    h = third
    router = h.m._first_host
    # D1 reconstruction verifies these project-relative files using the actual
    # production pins. Stage the same bytes in the disposable project.
    for name in h.r.PLANNER_RELEASE:
        relative = Path(name)
        assert relative.parts[0] == "sketch2sim" and relative.suffix == ".py"
        path = h.r.ROOT / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes((Path(__file__).resolve().parents[2] / relative).read_bytes())
    save = simulation.save

    def synthetic_save(file, data):
        save(file, data)
        if file.name == "base.hsc":
            with file.open("ab") as stream:
                stream.write(b" " * (717733 - stream.tell()))

    monkeypatch.setattr(simulation, "save", synthetic_save)
    # Use the shared fake HYSYS case, settings and accepted D1 history. Restore
    # the live M2 owner selector before qualifying through the actual scientific API.
    study = attestation.study.__wrapped__(tmp_path, monkeypatch)
    case = public.owner_case.__wrapped__(study, monkeypatch)
    monkeypatch.setattr(h.m, "_first_host", router)
    monkeypatch.setattr(h.host, "STUDY", case.folder.path)
    monkeypatch.setattr(h.host, "C0_RUN_ID", case.folder.run_id)
    monkeypatch.setattr(h.host, "ATTESTATION_PIN", asdict(case.pin))
    monkeypatch.setattr(h.host, "R6_UUID", study.world.observed["registration_uuid"])
    monkeypatch.setattr(h.host, "R6_BATCH", study.world.batch)
    for name, value in {
        "D1_CLAIM": h.host.R6_UUID,
        "D1_BATCH": study.world.batch,
        "D1_CASE_SHA": case.binding.base_sha256,
        "D1_RUN": study.world.custody.run_id,
        "D1_MANIFEST_SHA": case.binding.manifest_sha256,
    }.items():
        monkeypatch.setattr(h.science, name, value)
    h.claim.update(
        study=str(case.folder.path),
        c0_run_id=case.folder.run_id,
        first_e1_pin=asdict(case.pin),
    )
    h.receipt.update(study.world.observed)
    h.publish()

    @contextmanager
    def historical(ctx, receipt):
        with ExitStack() as locks:
            actual, checked, _ = h.r._first_e1_handoff(ctx, receipt, locks)
            assert actual is h.host and checked == receipt
            # This disposable Run 6 evidence is produced by the fake plant. No
            # private auditor or simulator is available in this test.
            yield locks.enter_context(
                h.r.closed_material(
                    study.world.m1,
                    study.world.hosts,
                    standin=study.world.custody,
                    scratch=study.scratch,
                )
            )

    monkeypatch.setattr(h.r, "closed_first_e1_material", historical)
    terminal = h.science._terminal
    monkeypatch.setattr(
        h.science,
        "_terminal",
        lambda ctx, material, locks: terminal(
            ctx, material, locks, evidence_kind="stand-in"
        ),
    )
    with ExitStack() as worker:
        with h.phase("qualify", worker) as ctx:
            qualified = h.science.qualify_first_e1(ctx, h.receipt)
        assert not (case.folder.path / "search").exists() and not case.world.solves()
        h.marker.write_bytes(h.host.canonical(h.claim))
        with h.phase("live", worker) as ctx:

            def factory(*, base, copy_path, log):
                assert base is qualified.admission.base and log is None
                session = case.factory(qualified.admission)(copy_path)
                ctx._registered_session = session
                return session

            result = h.science.run_first_e1(ctx, qualified, factory)
            assert result["exit_code"] == 0 and result["paid_evaluations"] == 1
            ledger = (
                case.folder.path / "search" / result["search_id"] / h.m.e1.LEDGER_NAME
            )
            before = ledger.read_bytes()
            assert len(before.splitlines()) == 1
            assert json.loads(before)["x"] == dict(
                qualified.admission.physical.first_e1_point.x
            )
            with pytest.raises(
                h.science.ScienceEvidenceError, match="already-consumed"
            ):
                h.science.run_first_e1(ctx, qualified, factory)
            with pytest.raises(h.m.MissingSource, match="already consumed"):
                h.m.run_first_e1_owner(
                    qualified.admission,
                    case.factory(qualified.admission),
                    host_context=ctx,
                )
            assert ledger.read_bytes() == before

    # A fresh host registration and a new stack still face the durable single
    # C0 record after all locks from the completed worker have been released.
    assert h.m._first_grant is None
    h.marker.unlink()
    h.claim["registration_uuid"] = str(uuid4())
    h.publish()
    with ExitStack() as fresh, h.phase("qualify", fresh) as ctx:
        with pytest.raises(h.m.MissingSource, match="C0 invocation already ended"):
            h.science.qualify_first_e1(ctx, h.receipt)
    assert ledger.read_bytes() == before
