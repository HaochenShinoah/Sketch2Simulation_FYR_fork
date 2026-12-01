"""Exercise the first-E1 historical custody in stand-ins without launching a process."""

import hashlib
import json
import os
import subprocess
import sys
from contextlib import ExitStack
from types import ModuleType, SimpleNamespace

import pytest

from .fake_hysys import no_real_hysys  # noqa: F401 - prohibit simulator activation
from .test_m2_driver import guarded_m2_imports, save
from .test_m2_run6_evidence import build_closed, fingerprint


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def refuse(*args, **kwargs):
        pytest.fail("The held Run 6 material tests cannot start a process")

    monkeypatch.setattr(subprocess, "Popen", refuse)
    with guarded_m2_imports():
        yield


@pytest.fixture
def handoff(tmp_path, monkeypatch):
    from sketch2sim.optim import m2_run6_evidence as r

    source = build_closed(tmp_path / "runs")
    batch = source.hosts / "x2_first_e1_20300101T020304567"
    batch.mkdir()
    program = tmp_path / "first_e1_host.py"
    program.write_bytes(b"# synthetic host program\n")
    pin = fingerprint(program)["sha256"]
    claim = {
        "registration_uuid": "e1-stand-in",
        "host_sha256": pin,
        "script_sha256": "a" * 64,
        "log_dir": str(batch),
    }
    reservation = tmp_path / "runs/first_e1_host_run6/registration.json"
    reservation.parent.mkdir()
    persistent = source.hosts / "x2_first_e1_attempt.json"
    for path in (reservation, persistent, batch / "registration.json"):
        save(path, claim)

    immutable_files = {
        source.hosts / "x2_run6_attempt.json",
        *source.batch.iterdir(),
        *source.directory.iterdir(),
        *source.archive.iterdir(),
        source.reopened,
        *source.inputs.values(),
    }
    originals = {str(p): fingerprint(p) for p in immutable_files if p.is_file()}
    receipt = {**source.observed, "timing": {"closed_elapsed_s": 12.3}}
    stdout = (json.dumps(receipt) + "\n").encode()
    (batch / "historical_stdout.txt").write_bytes(stdout)
    common = {"registration_uuid": claim["registration_uuid"]}
    historical = {
        **common,
        "result": dict(receipt),
        "stdout_sha256": hashlib.sha256(stdout).hexdigest(),
        "actual_exit": 0,
        "auditor_pid": 123,
        "observed_monotonic": 100.0,
        "r6_host_sha256": r.HOST_SHA,
    }
    save(batch / "historical.json", historical)
    save(batch / "preparation.json", {**common, "immutable": originals})
    save(batch / "phase_historical.json", {**common, "started": 50.0, "end": 170.0})

    class Context:
        phase = "qualify"
        historical_receipt = receipt

    context = Context()
    context.guard = SimpleNamespace(records=dict(originals))
    context.registration = claim
    context.batch = batch
    host = ModuleType("hysys_owner_first_e1_host")
    host.__file__ = str(program)
    host.SourceLoader = type("StandinSignedLoader", (), {})
    host._Context = Context
    host.SCIENCE_PIN = claim["script_sha256"]
    host.strict = json.loads
    host.finite = lambda value: type(value) in (int, float) and -1e200 < value < 1e200

    checks = []

    def check_context(actual, phase):
        r.require(actual is context and phase == actual.phase, "inactive host context")
        checks.append(phase)

    def checked_event(directory, name, registration, guard):
        assert directory == batch and guard is context.guard
        with r.stable_reader(directory / (name + ".json")) as stream:
            event = json.load(stream)
        r.require(
            event["registration_uuid"] == registration["registration_uuid"],
            "foreign event",
        )
        return event

    def verified_claim(registration, science_digest, host_digest):
        r.require(
            registration["host_sha256"] == host_digest == pin,
            "released host hash differs",
        )
        assert science_digest == registration["script_sha256"]
        return batch

    host.check_context = check_context
    host.checked_event = checked_event
    host.phase_record = lambda b, name, c, g: checked_event(b, "phase_" + name, c, g)
    host.verified_claim = verified_claim
    host.validated_audit = lambda data: data
    monkeypatch.setitem(sys.modules, "hysys_owner_first_e1_host", host)
    monkeypatch.setitem(sys.modules, "__main__", host)
    monkeypatch.setattr(r, "ROOT", tmp_path)
    monkeypatch.setattr(r, "HOST_LOGS", source.hosts)
    monkeypatch.setattr(r, "FIRST_E1_HOST", program)
    monkeypatch.setattr(r, "__loader__", host.SourceLoader())

    def standalone_audit():
        pytest.fail("The witnessed first-E1 path tried to launch a second Run 6 audit")

    monkeypatch.setattr(
        r, "_native_inputs", lambda locks: (source.inputs, standalone_audit)
    )
    return SimpleNamespace(
        r=r,
        host=host,
        context=context,
        receipt=receipt,
        source=source,
        batch=batch,
        persistent=persistent,
        reservation=reservation,
        checks=checks,
        program=program,
    )


def held(h):
    return h.r.closed_first_e1_material(h.context, h.receipt)


@pytest.mark.parametrize("stage", ["qualify", "closeout"])
def test_host_handoff_keeps_whole_native_material_and_never_repeats_audit(
    handoff, stage
):
    h = handoff
    h.context.phase = stage
    with ExitStack() as locks:
        actual = locks.enter_context(held(h))
        reference = locks.enter_context(
            h.r.closed_material(
                h.source.m1,
                h.source.hosts,
                standin=h.source.custody,
                scratch=h.source.m1.parent,
            )
        )
        assert set(actual) == set(reference)
        for key in actual.keys() - {"profile"}:
            assert actual[key] == reference[key]
        assert actual["profile"].files == reference["profile"].files
        assert actual["profile"].plan_digest == h.r.REGISTERED_PLAN_SHA256
        assert actual["profile"].d1_files == reference["profile"].d1_files
        assert h.checks == [stage, stage]
        for path in (actual["path"], h.batch / "historical_stdout.txt", h.reservation):
            with pytest.raises(PermissionError):
                with path.open("ab"):
                    pytest.fail("A guarded evidence file accepted a writer")


def test_serialized_receipt_or_lookalike_has_no_host_authority(handoff):
    h = handoff
    trials = [
        (h.context, dict(h.receipt)),
        (dict(h.receipt), h.receipt),
        (SimpleNamespace(**vars(h.context)), h.receipt),
    ]
    for context, receipt in trials:
        with pytest.raises(h.r.MissingSource, match="registered first-E1 host"):
            with h.r.closed_first_e1_material(context, receipt):
                pytest.fail("Lookalike material was accepted")
    assert not h.checks


@pytest.mark.parametrize("mismatch", ["alias", "program", "loader", "phase"])
def test_only_registered_host_source_scope_and_loader(handoff, monkeypatch, mismatch):
    h = handoff
    if mismatch == "alias":
        monkeypatch.setitem(sys.modules, "__main__", ModuleType("other"))
    elif mismatch == "program":
        h.host.__file__ = str(h.program.with_suffix(".other"))
    elif mismatch == "loader":
        monkeypatch.setattr(h.r, "__loader__", object())
    else:
        h.context.phase = "live"
    with pytest.raises(h.r.MissingSource, match="registered first-E1 host"):
        with held(h):
            pytest.fail("Unregistered host reached the Run 6 material")


@pytest.mark.parametrize(
    "field,value",
    [
        ("actual_exit", 9),
        ("actual_exit", False),
        ("auditor_pid", 0),
        ("r6_host_sha256", "e" * 64),
        ("stdout_sha256", "c" * 64),
        ("observed_monotonic", 49.99),
        ("observed_monotonic", 170.0),
        ("registration_uuid", "another"),
    ],
)
def test_historical_exit_bytes_and_order_belong_to_this_audit(handoff, field, value):
    h = handoff
    path = h.batch / "historical.json"
    event = json.loads(path.read_bytes())
    event[field] = value
    save(path, event)
    with pytest.raises(h.r.MissingSource, match="audit exit|foreign event"):
        with held(h):
            pytest.fail("Different historical evidence was accepted")


@pytest.mark.parametrize(
    "mismatch",
    [
        "observed",
        "stdout",
        "stdout_and_hash",
        "argument",
        "reservation",
        "permanent",
        "released_file",
        "log",
    ],
)
def test_different_complete_or_relabelled_witness_is_refused(handoff, mismatch):
    h = handoff
    path = h.batch / "historical.json"
    event = json.loads(path.read_bytes())
    if mismatch == "observed":
        event["result"]["timing"]["closed_elapsed_s"] = 9.0
        save(path, event)
    elif mismatch in ("stdout", "stdout_and_hash"):
        f = h.batch / "historical_stdout.txt"
        data = json.loads(f.read_bytes())
        data["timing"]["closed_elapsed_s"] = 18.0
        save(f, data)
        if mismatch == "stdout_and_hash":
            event["stdout_sha256"] = fingerprint(f)["sha256"]
            save(path, event)
    elif mismatch == "argument":
        h.receipt["timing"]["closed_elapsed_s"] = 3.0
    elif mismatch in ("reservation", "permanent"):
        f = h.reservation if mismatch == "reservation" else h.persistent
        record = json.loads(f.read_bytes())
        record["registration_uuid"] = "other"
        save(f, record)
    elif mismatch == "released_file":
        h.program.write_bytes(b"# different host\n")
    else:
        h.context.batch = h.source.directory
    with pytest.raises(h.r.MissingSource):
        with held(h):
            pytest.fail("Different signed evidence was accepted")


@pytest.mark.parametrize(
    "change", ["preparation", "worker", "actual", "same_bytes_new_file"]
)
def test_run6_inputs_still_match_the_pre_audit_custody(handoff, change):
    h = handoff
    p = h.source.batch / "measurement.json"
    if change == "preparation":
        f = h.batch / "preparation.json"
        data = json.loads(f.read_bytes())
        del data["immutable"][str(p)]
        save(f, data)
    elif change == "worker":
        h.context.guard.records.pop(str(p))
    elif change == "actual":
        p.write_bytes(p.read_bytes() + b" ")
    else:
        replacement = p.with_name("independent.tmp")
        replacement.write_bytes(p.read_bytes())
        replacement.replace(p)
    with pytest.raises(h.r.MissingSource, match="pre-audit custody"):
        with held(h):
            pytest.fail("Unheld or changed Run 6 material was accepted")


def test_registered_context_must_survive_full_material_read(handoff):
    h = handoff
    first = h.host.check_context

    def budget(context, phase):
        if h.checks:
            raise RuntimeError("qualification deadline expired")
        first(context, phase)

    h.host.check_context = budget
    with pytest.raises(RuntimeError, match="deadline expired"):
        with held(h):
            pytest.fail("Late historical projection was accepted")


@pytest.mark.parametrize("phase", ["qualify", "closeout"])
@pytest.mark.parametrize("finished", [119.999, 120.0])
def test_final_registered_manifest_read_counts_against_current_stage(
    handoff, monkeypatch, phase, finished
):
    h = handoff
    h.context.phase = phase
    manifest_stat = (h.source.directory / "spec_manifest.json").stat()
    clock = SimpleNamespace(now=0.0)
    load = h.r._load
    check_context = h.host.check_context

    def read_and_advance(stream):
        result = load(stream)
        if os.path.samestat(os.fstat(stream.fileno()), manifest_stat):
            clock.now = finished
        return result

    def enforce_deadline(context, current_phase):
        check_context(context, current_phase)
        if clock.now >= 120.0:
            raise RuntimeError("stage expired during final manifest read")

    monkeypatch.setattr(h.r, "_load", read_and_advance)
    monkeypatch.setattr(h.host, "check_context", enforce_deadline)
    if finished < 120.0:
        with held(h) as material:
            assert material["manifest"]["manifest_sha256"]
    else:
        with pytest.raises(RuntimeError, match="expired during final manifest read"):
            with held(h):
                pytest.fail(
                    "The stage deadline elapsed before the material was yielded"
                )
    assert clock.now == finished
    assert h.checks == [phase, phase]


def test_ordinary_public_material_still_invokes_its_own_audit(handoff, monkeypatch):
    h = handoff
    calls = []

    def independent_audit():
        calls.append(1)
        return h.source.observed

    monkeypatch.setattr(
        h.r, "_native_inputs", lambda locks: (h.source.inputs, independent_audit)
    )
    with h.r.closed_material(h.source.m1, h.source.hosts) as ordinary:
        assert ordinary["path"] == h.source.directory / "base.hsc"
    assert calls == [1]
