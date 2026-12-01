"""Validate the two fixed first-E1 admission layouts with disposable registration records."""

import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import time
from contextlib import ExitStack
from pathlib import Path
from types import SimpleNamespace
from uuid import uuid4

import pytest

from . import test_m2_run6_first_e1_material as original_transfer
from .test_m2_driver import guarded_m2_imports

legacy_handoff = original_transfer.handoff


def load_program(program):
    # A normal module import loads declarations; the reviewed entry is never called.
    spec = importlib.util.spec_from_file_location("_e1_layout_standin", program)
    host = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(host)
    return host


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def refuse(*args, **kwargs):
        pytest.fail("The M2 registration checks cannot start a process")

    monkeypatch.setattr(subprocess, "Popen", refuse)
    with guarded_m2_imports():
        yield


@pytest.mark.parametrize(
    ("host_name", "prefix", "attempt"),
    [
        ("hysys_owner_first_e1_host.py", "x2_first_e1_", None),
        (
            "hysys_owner_first_e1_attempt2.py",
            "x2_first_e1_attempt2_",
            "first-e1-run6-attempt2",
        ),
    ],
)
def test_executing_program_selects_only_its_own_published_locations(
    monkeypatch, host_name, prefix, attempt
):
    from sketch2sim.optim import m2_driver as m

    # Check the actual source locations, independent of all temporary fixture roots.
    host = load_program(m.run6.ROOT / "tools/hysys_probes" / host_name)
    monkeypatch.setitem(sys.modules, "hysys_owner_first_e1_host", host)
    monkeypatch.setitem(sys.modules, "__main__", host)
    actual, layout = m.run6.first_e1_owner()
    assert actual is m._first_host() is host
    assert layout.program == Path(host.__file__)
    assert layout.claim == host.CLAIM
    assert layout.reservation == host.RESERVATION / "registration.json"
    assert layout.attempt == attempt
    assert re.fullmatch(layout.batch_pattern, prefix + "20300101T020304567")
    other = "x2_first_e1_" if attempt else "x2_first_e1_attempt2_"
    assert not re.fullmatch(layout.batch_pattern, other + "20300101T020304567")


def write_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


@pytest.fixture
def replacement(tmp_path, monkeypatch):
    from sketch2sim.optim import m2_driver as m

    r = m.run6
    root = tmp_path / "project"
    logs = tmp_path / "host"
    relative = Path("tools/hysys_probes/hysys_owner_first_e1_attempt2.py")
    program = root / relative
    program.parent.mkdir(parents=True)
    program.write_bytes((r.ROOT / relative).read_bytes())
    host = load_program(program)
    # Rebase the host and M2 storage roots. Its real source filename, claim name
    # and reservation are determined by the production declarations.
    monkeypatch.setattr(r, "ROOT", root)
    monkeypatch.setattr(r, "HOST_LOGS", logs)
    monkeypatch.setattr(host, "LOG_ROOT", logs)
    monkeypatch.setattr(host, "CLAIM", logs / host.CLAIM.name)
    monkeypatch.setattr(host, "R6_BATCH", logs / host.R6_BATCH.name)

    def local_path(value):
        candidate = Path(value)
        assert tmp_path in candidate.parents
        return candidate

    # Only filesystem transport, external marker state and the loader installation
    # are simulated here. Both admission functions and the signed claim, context,
    # phase, event and historical receipt validators are their real implementations.
    monkeypatch.setattr(host, "path", local_path)
    monkeypatch.setattr(host, "both_markers_absent", lambda: True)
    monkeypatch.setattr(r, "__loader__", host.SourceLoader({}))
    monkeypatch.setitem(sys.modules, "hysys_owner_first_e1_host", host)
    monkeypatch.setitem(sys.modules, "__main__", host)
    monkeypatch.setattr(sys, "argv", [str(program), "--private"])

    batch = logs / "x2_first_e1_attempt2_20300101T020304567"
    claim = {
        "profile": host.PROFILE,
        "attempt": host.ATTEMPT,
        "log_dir": str(batch),
        "registration_uuid": str(uuid4()),
        "script_sha256": host.SCIENCE_PIN,
        "host_sha256": hashlib.sha256(program.read_bytes()).hexdigest(),
        "study": str(host.STUDY),
        "c0_run_id": host.C0_RUN_ID,
        "first_e1_pin": host.ATTESTATION_PIN,
        "supervisor_pid": os.getppid(),
        "supervisor_birth": 10,
        "supervisor_image": "python.exe",
        "owner_pid": 123,
        "owner_birth": 8,
        "owner_image": "powershell.exe",
        "handoff_sha256": "a" * 64,
        "owner_sha256": "b" * 64,
        "started_monotonic": 1.0,
        "inclusive_limit_s": host.TOTAL,
    }
    receipt = {
        "verified": True,
        "run": 6,
        "registration_uuid": host.R6_UUID,
        "child_exit": 0,
        "accepted_base": True,
        "endpoints": {"producer": "matched", "reopened": "matched"},
        "log_dir": str(host.R6_BATCH),
        "timing": {"closed_elapsed_s": 2.5},
    }
    ctx = host._Context(claim, None, receipt, "qualify", time.monotonic() + 120, None)
    monkeypatch.setattr(host, "_active", ctx)
    reservation = host.RESERVATION / "registration.json"

    def publish():
        batch = Path(claim["log_dir"])
        ctx.batch = batch
        for path in (host.CLAIM, reservation, batch / "registration.json"):
            write_json(path, claim)
        shared = {
            "registration_uuid": claim["registration_uuid"],
            "claim_sha256": host.claim_record(claim),
        }
        stdout = json.dumps(receipt).encode()
        (batch / "historical_stdout.txt").write_bytes(stdout)
        write_json(batch / "preparation.json", {**shared, "immutable": {}})
        write_json(
            batch / "historical.json",
            {
                **shared,
                "auditor_pid": 444,
                "actual_exit": 0,
                "r6_host_sha256": r.HOST_SHA,
                "observed_monotonic": 51.0,
                "stdout_sha256": hashlib.sha256(stdout).hexdigest(),
                "result": receipt,
            },
        )
        write_json(
            batch / "phase_historical.json",
            {
                **shared,
                "phase": "historical",
                "started": 50.0,
                "end": host.end_for("historical", 50.0, claim["started_monotonic"]),
            },
        )

    publish()
    return SimpleNamespace(
        driver=m,
        r=r,
        host=host,
        context=ctx,
        receipt=receipt,
        claim=claim,
        program=program,
        reservation=reservation,
        publish=publish,
    )


def test_replacement_handoff_uses_the_actual_program_and_all_three_held_copies(
    replacement,
):
    h = replacement
    with ExitStack() as locks:
        actual, received, material = h.r._first_e1_handoff(h.context, h.receipt, locks)
        assert actual is h.driver._first_host() is h.host
        assert received == h.receipt
        assert material == {}
        for path in (
            h.program,
            h.host.CLAIM,
            h.reservation,
            h.context.batch / "registration.json",
        ):
            with pytest.raises(PermissionError):
                with path.open("ab"):
                    pytest.fail("A held admission record accepted a writer")


@pytest.mark.parametrize(
    "change",
    [
        "old_claim",
        "old_reservation",
        "old_batch",
        "missing_attempt",
        "wrong_attempt",
        "substituted_program",
        "wrong_science",
        "different_batch_claim",
        "same_basename_elsewhere",
    ],
)
def test_replacement_refuses_mixed_and_foreign_registrations(replacement, change):
    h = replacement
    if change == "old_claim":
        h.host.CLAIM.rename(h.host.CLAIM.with_name("x2_first_e1_attempt.json"))
    elif change == "old_reservation":
        old = h.r.ROOT / "runs/first_e1_host_run6/registration.json"
        old.parent.mkdir()
        h.reservation.rename(old)
    elif change == "old_batch":
        h.claim["log_dir"] = str(h.r.HOST_LOGS / "x2_first_e1_20300101T020304567")
        h.publish()
    elif change == "missing_attempt":
        del h.claim["attempt"]
        h.publish()
    elif change == "wrong_attempt":
        h.claim["attempt"] = "first-e1-run6-attempt3"
        h.publish()
    elif change == "substituted_program":
        h.program.write_bytes(h.program.read_bytes() + b"\n")
    elif change == "wrong_science":
        h.claim["script_sha256"] = "9" * 64
        h.publish()
    elif change == "different_batch_claim":
        write_json(
            h.context.batch / "registration.json",
            {**h.claim, "registration_uuid": str(uuid4())},
        )
    else:
        h.host.__file__ = str(h.r.ROOT / h.program.name)
    with ExitStack() as locks, pytest.raises((ValueError, OSError, h.host.HostError)):
        h.r._first_e1_handoff(h.context, h.receipt, locks)


def test_original_handoff_refuses_a_replacement_tag(legacy_handoff):
    h = legacy_handoff
    h.context.registration["attempt"] = "first-e1-run6-attempt2"
    for path in (h.persistent, h.reservation, h.batch / "registration.json"):
        write_json(path, h.context.registration)
    with (
        ExitStack() as locks,
        pytest.raises(h.r.MissingSource, match="attempt differs"),
    ):
        h.r._first_e1_handoff(h.context, h.receipt, locks)
