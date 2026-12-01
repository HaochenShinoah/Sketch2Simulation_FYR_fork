"""Prove the one-study Run 6 ID and paid-ledger isolation entirely on the fake plant."""

import hashlib
import inspect
import json
import os
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from uuid import UUID

import pytest

from .fake_hysys import no_real_hysys  # noqa: F401 - blocks native activation
from .test_m2_driver import guarded_m2_imports
from .test_m2_run6_evidence import build_closed, fingerprint


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("the first-E1 attestation stand-ins cannot start processes")

    monkeypatch.setattr(subprocess, "Popen", forbidden)
    with guarded_m2_imports():
        yield


@pytest.fixture
def study(tmp_path, monkeypatch):
    from sketch2sim.optim import m2_driver as m
    from sketch2sim.optim import m2_first_e1_attestation as a

    scratch = tmp_path / "logs/codex_work/scratch/first_e1"
    scratch.mkdir(parents=True)
    world = build_closed(scratch)
    native_source = a._SOURCE
    native_study = a.STUDY
    assert native_source.producer == (
        m.PROJECT / "runs/m1_cs4/d1/20261130T202437Z-d2037d/base.hsc"
    )
    assert native_source.manifest_sha256 != native_source.manifest_file_sha256
    monkeypatch.setattr(m, "PROJECT", tmp_path)
    monkeypatch.setattr(a, "STUDY", scratch / "runs" / native_study.name)
    staged_inputs = a.STUDY / "inputs"
    staged_inputs.mkdir(parents=True)
    directory_stat, inputs_stat = a.STUDY.stat(), staged_inputs.stat()
    monkeypatch.setattr(
        a,
        "_REGISTERED_STUDY",
        a.FirstE1StudyRegistration(
            "primary",
            (directory_stat.st_dev, directory_stat.st_ino),
            (inputs_stat.st_dev, inputs_stat.st_ino),
        ),
    )
    case = world.directory / "base.hsc"
    claim = world.hosts / "x2_run6_attempt.json"
    monkeypatch.setattr(
        a,
        "_SOURCE",
        a._Source(
            claim,
            case,
            world.observed["registration_uuid"],
            world.custody.run_id,
            world.custody.sha256["base.hsc"],
            case.stat().st_size,
            world.plan.manifest_sha256,
            fingerprint(world.directory / "spec_manifest.json")["sha256"],
        ),
    )
    audits = []

    def audit():
        audits.append(True)
        return m._accepted_run6(
            world.m1, world.hosts, standin=world.custody, scratch=scratch
        )

    monkeypatch.setattr(m, "read_accepted_run6", audit)
    return SimpleNamespace(m=m, a=a, world=world, scratch=scratch, audits=audits)


def begin(path, run_id="primary", *, settings=None):
    from sketch2sim.optim.run_folder import RunFolder
    from sketch2sim.optim.settings import freeze_settings

    folder = RunFolder(path.parent, path.name)
    data = settings.workbook_bytes if settings is not None else b"stand-in workbook"
    folder.begin_invocation(
        inputs={},
        workbook_bytes=data,
        workbook_sha256=hashlib.sha256(data).hexdigest(),
        loader_version="stand-in",
        run_id=run_id,
    )
    if settings is not None:
        freeze_settings(settings, folder)
    return folder


def test_exclusive_pin_and_each_historical_read_observe_run6(study):
    a = study.a
    assert not inspect.signature(a.write_first_e1_attestation).parameters
    assert tuple(inspect.signature(a.read_first_e1_attestation).parameters) == ("pin",)
    begin(a.STUDY)
    pin = a.write_first_e1_attestation()
    path = Path(pin.path)
    assert pin == a.FirstE1Pin(str(path), **fingerprint(path))
    record = json.loads(path.read_bytes())
    binding = a.read_first_e1_attestation(pin)
    assert UUID(binding.base_case_id.removeprefix(a.PREFIX)).version == 4
    assert record["purpose"] == "first-e1" and record["version"] == 1
    assert record["run6_registration_uuid"] == study.world.observed["registration_uuid"]
    assert (
        binding.base_case_id.removeprefix(a.PREFIX) != record["run6_registration_uuid"]
    )
    assert Path(record["saved_producer"]) == study.world.directory / "base.hsc"
    assert (
        record["manifest_file_sha256"]
        != binding.manifest_sha256
        == study.world.plan.manifest_sha256
    )
    assert record["study"]["directory"]["file_id"] == a.STUDY.stat().st_ino
    assert record["study"]["c0_run_id"] == "primary"
    assert a.read_first_e1_attestation(pin) == binding
    assert len(study.audits) == 3
    with pytest.raises(study.m.MissingSource, match="already exists"):
        a.write_first_e1_attestation()
    assert record == json.loads(path.read_bytes())
    study.world.observed["endpoints"]["reopened"] = "mismatch"
    with pytest.raises(study.m.MissingSource, match="two matched"):
        a.read_first_e1_attestation(pin)


@pytest.mark.parametrize(
    "change", ["uuid", "producer", "byte_manifest", "semantic_manifest", "copy"]
)
def test_cannot_issue_from_unrelated_case_or_source(study, monkeypatch, change):
    a = study.a
    begin(a.STUDY)
    if change == "uuid":
        monkeypatch.setattr(a, "_SOURCE", replace(a._SOURCE, registration_uuid="other"))
    elif change == "producer":
        monkeypatch.setattr(a, "_SOURCE", replace(a._SOURCE, base_sha256="0" * 64))
    elif change == "byte_manifest":
        monkeypatch.setattr(
            a,
            "_SOURCE",
            replace(a._SOURCE, manifest_file_sha256=a._SOURCE.manifest_sha256),
        )
    elif change == "semantic_manifest":
        monkeypatch.setattr(
            a,
            "_SOURCE",
            replace(a._SOURCE, manifest_sha256=a._SOURCE.manifest_file_sha256),
        )
    else:
        audited = study.m.read_accepted_run6()
        monkeypatch.setattr(
            study.m,
            "read_accepted_run6",
            lambda: replace(audited, path=study.world.reopened),
        )
    with pytest.raises(
        study.m.MissingSource, match="registration differs|producer or gated manifest"
    ):
        a.write_first_e1_attestation()
    assert not (a.STUDY / "inputs" / a.FILENAME).exists()


@pytest.mark.parametrize(
    "alter", ["pin_path", "pin_digest", "alias", "copy", "content", "study", "inputs"]
)
def test_pin_rejects_changed_artifact_or_directory(study, alter, monkeypatch):
    a = study.a
    begin(a.STUDY)
    pin = a.write_first_e1_attestation()
    path = Path(pin.path)
    if alter == "pin_path":
        pin = replace(pin, path=str(path.with_name("other.json")))
    elif alter == "pin_digest":
        pin = replace(pin, sha256="1" * 64)
    elif alter == "alias":
        try:
            os.link(path, path.with_name("other.json"))
        except PermissionError:
            # The managed Windows sandbox can independently refuse CreateHardLinkW.
            # Supply precisely the link count seen by the ordinary path checker.
            original = Path.lstat

            def snapshot(candidate):
                observed = original(candidate)
                if candidate == path:
                    return SimpleNamespace(
                        st_mode=observed.st_mode,
                        st_nlink=2,
                        st_file_attributes=observed.st_file_attributes,
                    )
                return observed

            monkeypatch.setattr(Path, "lstat", snapshot)
    elif alter == "copy":
        other = path.with_name("other.json")
        shutil.copy2(path, other)
        other.replace(path)
    elif alter == "content":
        path.write_bytes(path.read_bytes() + b" ")
    else:
        directory = a.STUDY if alter == "study" else path.parent
        old = directory.with_name("old-" + directory.name)
        directory.rename(old)
        shutil.copytree(old, directory)
        replacement = old / path.relative_to(directory)
        path.unlink()
        replacement.rename(
            path
        )  # Same equipped file at the original name, new parent ID.
    with pytest.raises(study.m.MissingSource, match="pin|identity|aliased|study"):
        a.read_first_e1_attestation(pin)


@pytest.mark.parametrize(
    "field",
    ["version", "purpose", "run6_registration_uuid", "base_case_id", "manifest_sha256"],
)
def test_pin_does_not_turn_malformed_or_foreign_content_into_authority(study, field):
    a = study.a
    begin(a.STUDY)
    original = a.write_first_e1_attestation()
    path = Path(original.path)
    data = json.loads(path.read_bytes())
    if field == "base_case_id":
        data["binding"][field] = a.PREFIX + data["run6_registration_uuid"]
    elif field == "manifest_sha256":
        data["binding"][field] = data["manifest_file_sha256"]
    else:
        data[field] = {
            "version": 2,
            "purpose": "search",
            "run6_registration_uuid": "different",
        }[field]
    path.write_text(
        json.dumps(data, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    pin = a.FirstE1Pin(str(path), **fingerprint(path))
    with pytest.raises(
        study.m.MissingSource,
        match="attestation differs|independent|original C0 base claim differs",
    ):
        a.read_first_e1_attestation(pin)


def test_two_writers_and_interruption_never_overwrite_the_winner(study, monkeypatch):
    a = study.a
    begin(a.STUDY)

    def interrupt(*unused):
        raise OSError("interrupted before rename")

    with monkeypatch.context() as patch:
        patch.setattr(a, "rename_open_file", interrupt)
        with pytest.raises(OSError, match="interrupted"):
            a.write_first_e1_attestation()
    final = a.STUDY / "inputs" / a.FILENAME
    assert not final.exists()

    def attempt():
        try:
            return a.write_first_e1_attestation()
        except study.m.MissingSource as exc:
            assert "already exists" in str(exc)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda _: attempt(), range(2)))
    [pin] = [x for x in results if x is not None]
    assert len(results) == 2 and a.read_first_e1_attestation(
        pin
    ).base_case_id.startswith(a.PREFIX)
    assert pin == a.FirstE1Pin(str(final), **fingerprint(final))


def test_racing_final_even_after_staging_is_never_replaced(study, monkeypatch):
    a = study.a
    begin(a.STUDY)
    rename = a.rename_open_file

    def collide(held, target):
        target.write_bytes(b"independent writer")
        rename(held, target)

    monkeypatch.setattr(a, "rename_open_file", collide)
    with pytest.raises(OSError):
        a.write_first_e1_attestation()
    assert (a.STUDY / "inputs" / a.FILENAME).read_bytes() == b"independent writer"


@pytest.mark.parametrize("history", ["ended", "second", "ledger", "working"])
def test_refuses_existing_c0_history_before_issuance(study, history):
    a = study.a
    folder = begin(a.STUDY)
    if history == "ended":
        folder.update_invocation(ended="done")
    elif history == "second":
        begin(a.STUDY, "later")
    else:
        (a.STUDY / ("search" if history == "ledger" else "m2_work")).mkdir()
    with pytest.raises(study.m.MissingSource, match="unused|single original"):
        a.write_first_e1_attestation()
    assert not (a.STUDY / "inputs" / a.FILENAME).exists()


def prepare_settings(study, path):
    from sketch2sim.optim.settings import load_settings
    from tests.optim.conftest import FIXED_NOW, fill_run

    workbook = study.scratch / (path.name + ".xlsx")
    shutil.copyfile(study.world.inputs["workbook"], workbook)
    fill_run(workbook, run_name=path.name)
    return load_settings(workbook, now=FIXED_NOW)


def fake_invocation(study, folder, monkeypatch, binding, pin):
    from sketch2sim.optim.variables import parse_variables
    from tests.optim import fake_hysys as fake
    from tests.optim import test_evaluator as plant
    from tests.optim.test_capex_evaluator_integration import (
        Reading,
        WithRead,
        standin_lookup,
    )

    m, closed = study.m, study.world
    world = fake.FakeHysys(quit_frees=False)
    world.record_reads = True
    monkeypatch.setattr(fake.FakeHysys, "_band", lambda _self: 0.0)
    lookup = standin_lookup(
        world,
        closed.plan,
        optional_pressure=Reading(100.0, "kPa"),
        optional_top=Reading(118.0, "C"),
        native_regression=True,
    )

    def operation(name):
        if name == fake.COLUMN:
            return SimpleNamespace(ColumnFlowsheet=lookup("column_flowsheet", name))
        if name in fake.RECYCLES:
            return lookup("recycle", name)
        obj = lookup("operation", name)
        return (
            WithRead(obj, HeatFlow=Reading(0.0, "kW"))
            if name in plant.DIAMETERS
            else obj
        )

    flowsheet = SimpleNamespace(
        Operations=SimpleNamespace(Item=operation),
        MaterialStreams=SimpleNamespace(Item=lambda name: lookup("stream", name)),
        EnergyStreams=SimpleNamespace(
            Item=lambda name: world.lookup("energy_stream", name)
        ),
    )
    monkeypatch.setattr(
        fake.Case, "Flowsheet", property(lambda _: flowsheet), raising=False
    )
    phys = m.PhysicalInputs(
        binding,
        {role: closed.inputs[key] for role, key in m.run6.D1_ROLES.items()},
        parse_variables(plant.cs4_json()),
        plant.SEARCH_SET,
        plant.REPORTING_SET,
        plant.AREAS,
        {key: 1.0 for key in plant.AREAS},
        plant.FLOWS,
        {"S1": "toluene", "S3": "hydrogen"},
        ("S16", "S17", "S19"),
        pin,
    )
    return m.StandinInvocation(
        closed.m1, closed.hosts, closed.custody, phys, folder, world
    )


def test_public_one_paid_first_only_and_cross_study_import_and_repeat_refused(
    study, monkeypatch, capsys
):
    from tools.hysys_probes import hysys_cs4_m2_first_e1 as first
    from tools.hysys_probes import hysys_cs4_m2_search as search

    a = study.a
    settings = prepare_settings(study, a.STUDY)
    folder = begin(a.STUDY, settings=settings)
    pin = a.write_first_e1_attestation()
    binding = a.read_first_e1_attestation(pin)
    request = fake_invocation(study, folder, monkeypatch, binding, pin)
    ordinary = replace(binding, base_case_id="ordinary-standin-D15")
    manifest = folder.manifest_path.read_bytes()

    def refuse(entry, *requests):
        for item in requests:
            assert entry([], standin=item) != 0
            assert capsys.readouterr().err
            assert request.world.solves() == []

    wrong_binding = replace(
        request, physical=replace(request.physical, binding=ordinary)
    )
    missing_pin = replace(
        request, physical=replace(request.physical, first_e1_pin=None)
    )
    changed_pin = replace(
        request,
        physical=replace(request.physical, first_e1_pin=replace(pin, file_id=0)),
    )
    refuse(search.main, request, wrong_binding)
    refuse(first.main, missing_pin, wrong_binding, changed_pin)
    bad_custody = replace(request.custody, run_id="unrelated")
    refuse(first.main, replace(request, custody=bad_custody))
    with a.dispatch_guard(
        "first-e1", study.m.read_accepted_run6(), request.physical, folder
    ):
        for locked in (Path(pin.path), a._SOURCE.producer, a._SOURCE.claim):
            with pytest.raises(PermissionError), locked.open("r+b"):
                pass
    assert folder.manifest_path.read_bytes() == manifest
    assert not (a.STUDY / "search").exists()
    other = a.STUDY.with_name("another_cs4")
    other_settings = prepare_settings(study, other)
    foreign = begin(other, settings=other_settings)
    copied = other / "inputs" / a.FILENAME
    copied.parent.mkdir()
    shutil.copyfile(pin.path, copied)
    foreign_attempt = replace(
        wrong_binding,
        folder=foreign,
        physical=replace(wrong_binding.physical, first_e1_pin=None),
    )
    refuse(first.main, replace(request, folder=foreign), foreign_attempt)
    refuse(search.main, replace(request, folder=foreign), foreign_attempt)
    copied.unlink()

    ret = first.main([], standin=request)
    result = capsys.readouterr()
    assert ret == 0, result.err
    assert json.loads(result.out) == {
        "eval_id": 1,
        "evidence": "stand-in",
        "served": False,
        "status": "ok",
    }
    [ledger] = (a.STUDY / "search").glob("*/evaluations.jsonl")
    original = ledger.read_bytes()
    assert json.loads(original)["base_case_id"] == binding.base_case_id
    solves = len(request.world.solves())
    assert solves > 0
    assert a.read_first_e1_attestation(pin) == binding
    # Importing the paid row with a new permanent ID must also fail the existing ledger guard.
    identity = study.m.e1.search_identity(
        binding.manifest_sha256, request.physical.variables, study.m._frozen(foreign)
    )
    shutil.copytree(ledger.parent, foreign.path / "search" / identity.search_id)
    assert search.main([], standin=foreign_attempt) != 0
    assert "stored evaluation belongs to another base" in capsys.readouterr().err
    assert first.main([], standin=request) != 0
    later = replace(request, folder=begin(a.STUDY, "later", settings=settings))
    assert first.main([], standin=later) != 0
    assert search.main([], standin=later) != 0
    assert a.read_first_e1_attestation(pin) == binding
    assert len(request.world.solves()) == solves and original == ledger.read_bytes()


def test_prior_ledger_after_issuance_blocks_precontact(study, monkeypatch, capsys):
    from tools.hysys_probes import hysys_cs4_m2_first_e1 as first

    a = study.a
    folder = begin(a.STUDY, settings=prepare_settings(study, a.STUDY))
    pin = a.write_first_e1_attestation()
    request = fake_invocation(
        study, folder, monkeypatch, a.read_first_e1_attestation(pin), pin
    )
    ledger = folder.path / "search/foreign/evaluations.jsonl"
    ledger.parent.mkdir(parents=True)
    ledger.write_bytes(b"foreign evidence")
    before = folder.manifest_path.read_bytes()
    assert first.main([], standin=request) != 0
    assert "empty ledger" in capsys.readouterr().err
    assert request.world.solves() == [] and ledger.read_bytes() == b"foreign evidence"
    assert folder.manifest_path.read_bytes() == before


def test_missing_published_file_cannot_mint_a_second_id(study):
    a = study.a
    folder = begin(a.STUDY)
    pin = a.write_first_e1_attestation()
    binding = a.read_first_e1_attestation(pin)
    Path(pin.path).rename(Path(pin.path).with_suffix(".moved"))
    assert (
        folder.read_manifest()["invocations"][0]["base_case_id"] == binding.base_case_id
    )
    with pytest.raises(study.m.MissingSource, match="already issued"):
        a.write_first_e1_attestation()
    assert not Path(pin.path).exists()


def test_crash_after_publication_never_admits_an_unclaimed_file(study, monkeypatch):
    a = study.a
    begin(a.STUDY)

    def unavailable(*args):
        raise OSError("C0 publication interrupted")

    monkeypatch.setattr(a, "write_json_atomic", unavailable)
    with pytest.raises(OSError, match="interrupted"):
        a.write_first_e1_attestation()
    path = a.STUDY / "inputs" / a.FILENAME
    pin = a.FirstE1Pin(str(path), **fingerprint(path))
    with pytest.raises(study.m.MissingSource, match="C0 base claim differs"):
        a.read_first_e1_attestation(pin)
    with pytest.raises(study.m.MissingSource, match="already exists"):
        a.write_first_e1_attestation()


def test_ledger_inserted_after_preflight_is_rejected_under_its_lease(
    study, monkeypatch, capsys
):
    from tools.hysys_probes import hysys_cs4_m2_first_e1 as first

    a = study.a
    folder = begin(a.STUDY, settings=prepare_settings(study, a.STUDY))
    pin = a.write_first_e1_attestation()
    request = fake_invocation(
        study, folder, monkeypatch, a.read_first_e1_attestation(pin), pin
    )
    original = study.m.e1.Evaluator

    def inject(**kwargs):
        (kwargs["search_folder"] / study.m.e1.LEDGER_NAME).write_bytes(b"")
        return original(**kwargs)

    monkeypatch.setattr(study.m.e1, "Evaluator", inject)
    assert first.main([], standin=request) != 0
    assert "fresh paid evaluation on an empty ledger" in capsys.readouterr().err
    assert request.world.solves() == []


def test_issuance_requires_an_independent_original_c0_registration(study, monkeypatch):
    a = study.a
    begin(a.STUDY)
    with monkeypatch.context() as patch:
        patch.setattr(a, "_REGISTERED_STUDY", None)
        with pytest.raises(study.m.MissingSource, match="independently registered"):
            a.write_first_e1_attestation()
    with monkeypatch.context() as patch:
        patch.setattr(
            a, "_REGISTERED_STUDY", replace(a._REGISTERED_STUDY, c0_run_id="other")
        )
        with pytest.raises(study.m.MissingSource, match="independent C0 registration"):
            a.write_first_e1_attestation()
    assert not (a.STUDY / "inputs" / a.FILENAME).exists()


@pytest.mark.parametrize("issue_original", [False, True])
def test_replacing_entire_study_cannot_mint_even_with_same_run_id(
    study, issue_original
):
    a = study.a
    begin(a.STUDY)
    if issue_original:
        pin = a.write_first_e1_attestation()
    for attempt in range(2):
        a.STUDY.rename(a.STUDY.with_name(f"archived-{attempt}"))
        begin(a.STUDY)  # Same name and same C0 invocation text in fresh directories.
        (a.STUDY / "inputs").mkdir()
        with pytest.raises(study.m.MissingSource, match="independent C0 registration"):
            a.write_first_e1_attestation()
        assert not (a.STUDY / "inputs" / a.FILENAME).exists()
    if issue_original:
        archived = a.STUDY.with_name("archived-0") / "inputs" / a.FILENAME
        assert fingerprint(archived)["sha256"] == pin.sha256


def test_unrelated_input_name_preserves_ordinary_run6_public_evaluation(
    study, monkeypatch, capsys
):
    from tools.hysys_probes import hysys_cs4_m2_first_e1 as first

    a = study.a
    other = a.STUDY.with_name("ordinary_cs4")
    folder = begin(other, settings=prepare_settings(study, other))
    source = a._SOURCE
    binding = study.m.BaseBinding(
        "ordinary-D15", source.d1_run_id, source.base_sha256, source.manifest_sha256
    )
    request = fake_invocation(study, folder, monkeypatch, binding, None)
    path = other / "inputs" / a.FILENAME
    path.parent.mkdir()
    for data in (
        b"non-JSON operating note",
        b'{"purpose":"first-e1","binding":{"base_case_id":"ordinary-D15"}}',
    ):
        path.write_bytes(data)
        assert not a.check_scope("search", request.physical, folder)
    assert first.main([], standin=request) == 0, capsys.readouterr().err
    assert folder.read_manifest()["invocations"][0]["m2"]["paid_this_invocation"] == 1


def test_paid_comparison_uses_freshly_audited_readings(study, monkeypatch, capsys):
    from tools.hysys_probes import hysys_cs4_m2_first_e1 as first

    a, m = study.a, study.m
    folder = begin(a.STUDY, settings=prepare_settings(study, a.STUDY))
    pin = a.write_first_e1_attestation()
    request = fake_invocation(
        study, folder, monkeypatch, a.read_first_e1_attestation(pin), pin
    )
    admit = m._admit
    supplied = []

    def altered(*args):
        base = admit(*args)
        readings = [dict(r, d1=r["d1"] + 9999.0) for r in base.match["readings"]]
        supplied.append(len(readings))
        return replace(base, match=dict(base.match, readings=readings))

    monkeypatch.setattr(m, "_admit", altered)
    assert first.main([], standin=request) == 0, capsys.readouterr().err
    assert len(supplied) == 1 and supplied[0] > 0
    result = folder.read_manifest()["invocations"][0]["m2"]
    assert result["paid_this_invocation"] == 1
    assert (
        result["regression"]["complete"] and not result["regression"]["d1_differences"]
    )


def test_ordinary_c0_writer_cannot_enter_during_paid_evaluation_or_terminal_accounting(
    study, monkeypatch, capsys
):
    import msvcrt
    from threading import Event, current_thread

    from tools.hysys_probes import hysys_cs4_m2_first_e1 as first

    a, m = study.a, study.m
    settings = prepare_settings(study, a.STUDY)
    folder = begin(a.STUDY, settings=settings)
    pin = a.write_first_e1_attestation()
    request = fake_invocation(
        study, folder, monkeypatch, a.read_first_e1_attestation(pin), pin
    )
    evaluate = m.e1.Evaluator.evaluate
    update = a.OwnedFolder.update_invocation
    locking = msvcrt.locking
    paid_thread = current_thread()
    contended = Event()
    contender = None
    terminal_checked = False

    def observed_lock(*args):
        try:
            return locking(*args)
        except OSError:
            if current_thread() is not paid_thread:
                contended.set()
            raise

    def race_at_payment(self, request):
        nonlocal contender
        contender = pool.submit(begin, a.STUDY, "concurrent")
        assert contended.wait(5), "ordinary C0 begin never encountered the held OS lock"
        assert [r["run_id"] for r in folder.read_manifest()["invocations"]] == [
            "primary"
        ]
        return evaluate(self, request)

    def observe_terminal(self, **fields):
        nonlocal terminal_checked
        if fields.get("ended") == "M2 first-e1 complete":
            assert contender is not None and not contender.done()
            assert [r["run_id"] for r in folder.read_manifest()["invocations"]] == [
                "primary"
            ]
            terminal_checked = True
        return update(self, **fields)

    monkeypatch.setattr(msvcrt, "locking", observed_lock)
    monkeypatch.setattr(m.e1.Evaluator, "evaluate", race_at_payment)
    monkeypatch.setattr(a.OwnedFolder, "update_invocation", observe_terminal)
    with ThreadPoolExecutor(max_workers=1) as pool:
        assert first.main([], standin=request) == 0, capsys.readouterr().err
        assert terminal_checked
        assert contender.result(timeout=5).run_id == "concurrent"
    primary, appended = folder.read_manifest()["invocations"]
    assert (
        primary["m2"]["paid_this_invocation"] == 1
        and primary["m2"]["disposition"] == "complete"
    )
    assert appended["run_id"] == "concurrent"


def test_fixed_native_roles_are_the_closed_run6_handback():
    from sketch2sim.optim import m2_first_e1_attestation as a

    s = a._SOURCE
    assert s.registration_uuid == "2c819138-3d9a-48ff-86b8-7f84ee3493bf"
    assert s.d1_run_id == "20261130T202437Z-d2037d"
    assert (s.base_sha256, s.size) == (
        "7eeda86b51312ef9641214b42dc6c658af2a8d6c21d7183d8a838638616dc7f7",
        717733,
    )
    assert (
        s.manifest_sha256
        == "4d9490d2532ce16b8072b22c61547342485a0077c0cf030aaaf4791e45defc45"
    )
    assert (
        s.manifest_file_sha256
        == "e8a0f589f83b27f04d639d877c2144d3645e2fde7abe05556a1b59d8fb489d4f"
    )
