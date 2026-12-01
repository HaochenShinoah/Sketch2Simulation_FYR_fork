"""Exercise M2's read-only Run 6 intake with a separately observed fake owner outcome."""

import json
import shutil
import subprocess
from contextlib import ExitStack
from dataclasses import replace
from inspect import signature
from types import SimpleNamespace
from zipfile import ZipFile

import pytest

from .fake_hysys import no_real_hysys  # noqa: F401 - denies native activation
from .test_m2_driver import guarded_m2_imports, save, synthetic_run3


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def refuse(*args, **kwargs):
        pytest.fail("The Run 6 admission stand-ins never start a process")

    monkeypatch.setattr(subprocess, "Popen", refuse)
    with guarded_m2_imports():
        yield


def fingerprint(path):
    import hashlib

    st = path.stat()
    return dict(
        device=st.st_dev,
        file_id=st.st_ino,
        size=st.st_size,
        mtime_ns=st.st_mtime_ns,
        sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
    )


def build_closed(scratch):
    """Project the common cs4 fake plant onto the two distinct registered Run 6 endpoints."""
    from sketch2sim.optim import m2_run6_evidence as r
    from sketch2sim.optim import specification as sp
    from tests.optim import standin_completed_case as st
    from tests.optim.test_specification import BASIS, PRODUCT, REGISTRY

    m1, hosts, old, _ = synthetic_run3(scratch)
    rid = old.run_id
    base_dir = m1 / "d1" / rid
    batch = hosts / old.registration.replace("run3", "run6")
    batch.mkdir()
    live_inputs = {key: old.profile.d1_files[role] for role, key in r.D1_ROLES.items()}
    live_inputs["register"] = old.profile.register
    inputs = {}
    for key, path in live_inputs.items():
        if not path.is_relative_to(scratch):
            dest = scratch / "registered" / path.name
            dest.parent.mkdir(exist_ok=True)
            shutil.copyfile(path, dest)
            path = dest
        inputs[key] = path
    manifest, record, match = [
        json.loads((base_dir / name).read_bytes())
        for name in ("spec_manifest.json", "d1_record.json", "match_report.json")
    ]
    plan = sp.plan_d1(
        manifest,
        json.loads(inputs["d0"].read_bytes()),
        BASIS,
        product=PRODUCT,
        registry=REGISTRY,
        utilities=st.UTILITIES,
        case_file=inputs["case"],
        run3_acceptance=True,
        partial_held_stoichiometry=True,
        conditioned_cs4=True,
    )
    record.update(inputs=sp._thaw(plan.inputs), d1_version=sp.CS4_CONDITIONED_VERSION)
    save(base_dir / "d1_record.json", record)
    original_base = base_dir / "base.hsc"
    saved = fingerprint(original_base)
    reopened = m1 / "run6/persistence/reopen_check.hsc"
    reopened.parent.mkdir(parents=True)
    shutil.copyfile(original_base, reopened)
    uid = old.profile.registration_uuid
    claim = dict(
        run=6,
        profile=r.PROFILE,
        registration_uuid=uid,
        script_sha256=r.SCIENCE_SHA,
        host_sha256=r.HOST_SHA,
        d1_run_id=rid,
        log_dir=str(batch),
    )
    save(hosts / "x2_run6_attempt.json", claim)
    for name in (
        "verified_closeout.json",
        "closeout.json",
        "host_finish.json",
        "owner_exit.json",
        "publication_observation.json",
        "registration.json",
        "child_claim.json",
        "run6.jsonl",
        "consumed_sources.json",
        "owner_commit_fixture",
    ):
        save(batch / name, claim)
    prep = dict(
        inputs={k: {"path": str(v), **fingerprint(v)} for k, v in inputs.items()},
        source_copies={},
    )
    archive = m1 / "run6/registered_sources"
    archive.mkdir()
    for role, name in {
        "planner": "specification",
        "executor": "specification_exec",
        "gate": "gate",
        "reactor": "reactor",
        "basis_check": "basis_check",
    }.items():
        p = archive / (name + ".py")
        p.write_text("# frozen stand-in source: " + name, encoding="ascii")
        prep["source_copies"][role] = fingerprint(p)
        prep["inputs"][role] = {"sha256": fingerprint(p)["sha256"]}
    save(batch / "preflight.json", prep)
    meas = dict(
        exit_code=0,
        profile=r.PROFILE,
        registration_uuid=uid,
        reports={},
        saved_identity=saved,
        reopen_identity=fingerprint(reopened),
        d1_outputs={k: fingerprint(base_dir / k) for k in r.OUTPUTS},
    )
    for phase in ("producer", "reopened"):
        report = dict(
            registration_uuid=uid,
            phase=phase,
            d1_run_id=rid,
            saved_case_path=str(original_base),
            saved_case_sha256=saved["sha256"],
            core=dict(
                match_report=match,
                void_fractions={bed.hysys_name: 1.0 for bed in plan.beds},
            ),
        )
        # The host compares each endpoint to P16 separately.
        if phase == "reopened":
            # Change an actual compared channel within its P16 tolerance and retain the measured value.
            import copy

            report = copy.deepcopy(report)
            row = next(
                row
                for row in report["core"]["match_report"]["readings"]
                if row["tolerance"] > 0
            )
            row["d1"] = row["oracle"] + row["tolerance"] / 2
            row["distance"] = abs(row["d1"] - row["oracle"])
            assert row["distance"] <= row["tolerance"]
        p = batch / (phase + "_report.json")
        save(p, report)
        meas["reports"][phase] = {"identity": fingerprint(p)}
    save(batch / "measurement.json", meas)
    observed = dict(
        verified=True,
        run=6,
        registration_uuid=uid,
        child_exit=0,
        accepted_base=True,
        endpoints={"producer": "matched", "reopened": "matched"},
        log_dir=str(batch),
    )
    custody = r.Run6StandinCustody(
        rid,
        {"base.hsc": saved["sha256"]},
        inputs,
        lambda: dict(observed),
        r.plan_sha256(plan),
    )
    return SimpleNamespace(
        m1=m1,
        hosts=hosts,
        batch=batch,
        directory=base_dir,
        archive=archive,
        observed=observed,
        custody=custody,
        inputs=inputs,
        plan=plan,
        reopened=reopened,
    )


@pytest.fixture
def closed(tmp_path, monkeypatch):
    from sketch2sim.optim import m2_driver as m

    scratch = tmp_path / "logs/codex_work/scratch/round"
    scratch.mkdir(parents=True)
    monkeypatch.setattr(m, "PROJECT", tmp_path)
    return build_closed(scratch)


def read(world):
    from sketch2sim.optim import m2_driver as m

    return m._admit(world.m1, world.hosts, world.custody, "stand-in")


@pytest.mark.parametrize(
    "key,value",
    [
        ("child_exit", False),
        ("child_exit", 11),
        ("child_exit", 10),
        ("accepted_base", 1),
        ("verified", 1),
        ("registration_uuid", "other"),
        ("log_dir", "unrelated"),
        ("run", True),
        ("endpoints", {"producer": "matched", "reopened": "mismatch"}),
        ("endpoints", {"producer": "matched"}),
        ("endpoints", {"producer": "mismatch", "reopened": "matched"}),
    ],
)
def test_each_endpoint_and_closed_owner_exit_must_match(closed, key, value):
    from sketch2sim.optim.m2_invocation import MissingSource

    closed.observed[key] = value
    with pytest.raises(MissingSource, match="verified exit zero"):
        read(closed)


@pytest.mark.parametrize(
    "artifact",
    [
        "producer_report.json",
        "reopened_report.json",
        "d1_record.json",
        "base.hsc",
        "reopen_check.hsc",
        "specification_exec.py",
        "host_finish.json",
        "hysys_com_facts.json",
        "registration",
    ],
)
def test_refuses_changed_absent_or_substituted_material(closed, artifact):
    from sketch2sim.optim.m2_invocation import MissingSource

    if artifact == "registration":
        p = closed.hosts / "x2_run6_attempt.json"
        original = json.loads(p.read_bytes())
        save(p, {**original, "script_sha256": "0" * 64})
    elif artifact == "host_finish.json":
        (closed.batch / artifact).unlink()
    else:
        p = (
            {
                "base.hsc": closed.directory / "base.hsc",
                "d1_record.json": closed.directory / "d1_record.json",
                "reopen_check.hsc": closed.reopened,
                "specification_exec.py": closed.archive / artifact,
                "hysys_com_facts.json": closed.inputs["registry"],
            }
        ).get(artifact, closed.batch / artifact)
        # Same bytes with a new independent file identity must also be refused.
        substitution = p.with_name("substitution")
        shutil.copyfile(p, substitution)
        substitution.replace(p)
    with pytest.raises(MissingSource):
        read(closed)


def test_only_producer_base_and_registered_inputs_can_supply_the_study(
    closed, tmp_path
):
    from sketch2sim.optim import m2_driver as m

    accepted = read(closed)
    assert accepted.path == closed.directory / "base.hsc"
    assert accepted.sha256 == closed.custody.sha256["base.hsc"]
    assert accepted.path.stat().st_ino != closed.reopened.stat().st_ino
    assert accepted.record["d1_version"] == m.d1.CS4_CONDITIONED_VERSION
    assert (
        accepted.match
        == json.loads((closed.batch / "producer_report.json").read_bytes())["core"][
            "match_report"
        ]
    )
    assert (
        m.reconstruct_d1_plan(accepted, **accepted.profile.d1_files).inputs
        == closed.plan.inputs
    )
    copy = tmp_path / "optim_settings.xlsx"
    shutil.copyfile(accepted.profile.d1_files["workbook"], copy)
    with pytest.raises(m.MissingSource, match="registered paths"):
        m.reconstruct_d1_plan(
            accepted, **{**accepted.profile.d1_files, "workbook": copy}
        )
    substituted = accepted.path.with_name("same_bytes")
    shutil.copyfile(accepted.path, substituted)
    substituted.replace(accepted.path)
    with pytest.raises(m.MissingSource, match="producer identity"):
        m._copy_base(accepted, tmp_path / "study" / "base.hsc")


def test_audit_runs_while_consumed_files_are_held(closed):
    from sketch2sim.optim import m2_driver as m

    def inspect():
        for path in (
            closed.directory / "base.hsc",
            closed.batch / "producer_report.json",
            closed.archive / "gate.py",
            closed.inputs["workbook"],
            closed.batch / "owner_exit.json",
        ):
            with pytest.raises(PermissionError), path.open("r+b"):
                pass
        return closed.observed

    world = SimpleNamespace(
        **{**vars(closed), "custody": replace(closed.custody, audit=inspect)}
    )
    assert read(world).sha256 == closed.custody.sha256["base.hsc"]
    with pytest.raises(m.MissingSource):
        m._admit(world.m1, world.hosts, world.custody, "HYSYS")


def test_public_native_commands_remain_closed_and_reader_has_no_input_selector(
    monkeypatch, capsys
):
    from sketch2sim.optim import m2_driver as m
    from sketch2sim.optim import m2_run6_evidence as r

    assert not signature(m.read_accepted_run6).parameters

    def refuse(*args):
        pytest.fail("A closed M2 command attempted an audit")

    monkeypatch.setattr(r, "_audit", refuse)
    for purpose in ("first-e1", "search"):
        assert m.command(purpose, []) != 0
    assert "steps 0 and 6" in capsys.readouterr().err


def test_native_adapter_uses_only_the_released_readonly_entry(monkeypatch):
    import sys

    from sketch2sim.optim import m2_run6_evidence as r

    prior = sys.modules["sketch2sim.optim.specification"]
    python = r.ROOT / ".venv/Scripts/python.exe"
    result = dict(verified=True, child_exit=11, accepted_base=False)

    def fake(argv, **kwargs):
        assert argv == [str(python), "-I", "-B", "-X", "utf8", str(r.HOST), "--audit"]
        assert kwargs["stdin"] == subprocess.DEVNULL and kwargs["cwd"] == r.ROOT
        return SimpleNamespace(returncode=0, stdout=json.dumps(result).encode())

    monkeypatch.setattr(subprocess, "run", fake)
    assert r._audit(python) == result
    assert sys.modules["sketch2sim.optim.specification"] is prior


def test_two_public_standin_purposes_preserve_d15_and_paid_accounting(
    tmp_path, monkeypatch, capsys
):
    # Exercise precisely the existing shared first-E1/search contract on Run 6
    # custody. Its assertions cover an unrelated D15, a paid evaluation, its
    # ledger-served repeat, and the objective-input stop before more searches.
    from sketch2sim.optim import m2_run6_evidence as r
    from tests.optim import test_m2_run4_evidence as contract

    class FixtureCustody(r.Run6StandinCustody):
        @property
        def profile(self):
            return SimpleNamespace(
                d1_files={
                    role: self.input_paths[key] for role, key in r.D1_ROLES.items()
                },
                inputs={
                    k: fingerprint(p)["sha256"] for k, p in self.input_paths.items()
                },
            )

    def run6(path):
        c = build_closed(path)
        return c.m1, c.hosts, FixtureCustody(**vars(c.custody)), c.plan

    monkeypatch.setattr(contract, "make_run4", run6)
    contract.test_first_e1_and_search_commands_take_the_versioned_base_through_d15(
        tmp_path, monkeypatch, capsys
    )


def test_verified_host_declarations_do_not_import_historical_science_into_m2(
    monkeypatch,
):
    import sys
    from contextlib import ExitStack

    from sketch2sim.optim import m2_run6_evidence as r

    before = {
        name: sys.modules[name]
        for name in (
            "sketch2sim.optim.gate",
            "sketch2sim.optim.reactor",
            "sketch2sim.optim.basis_check",
            "sketch2sim.optim.specification",
            "sketch2sim.optim.specification_exec",
        )
    }
    monkeypatch.setattr(
        r, "_audit", lambda _: pytest.fail("The declaration reader ran the audit")
    )
    with ExitStack() as holds:
        paths, _ = r._native_inputs(holds)
        assert (
            paths["registry"].parent
            == r.ROOT / "logs/codex_work/reviews/run6_registered_inputs"
        )
        assert paths["workbook"].parent == paths["registry"].parent
    assert all(sys.modules[name] is module for name, module in before.items())


def test_public_standin_folder_cannot_overlap_run6_archive(closed):
    from sketch2sim.optim import m2_driver as m
    from tests.optim.fake_hysys import FakeHysys

    invocation = m.StandinInvocation(
        closed.m1,
        closed.hosts,
        closed.custody,
        None,
        SimpleNamespace(path=closed.archive),
        FakeHysys(),
    )
    assert m.command("first-e1", [], standin=invocation) != 0
    assert m.command("search", [], standin=invocation) != 0


def test_producer_measurement_survives_distinct_passing_reopen(closed):
    accepted = read(closed)
    producer = json.loads((closed.batch / "producer_report.json").read_bytes())["core"][
        "match_report"
    ]["readings"]
    reopened = json.loads((closed.batch / "reopened_report.json").read_bytes())["core"][
        "match_report"
    ]["readings"]
    changes = [
        (x, y) for x, y in zip(producer, reopened, strict=True) if x["d1"] != y["d1"]
    ]
    assert len(changes) == 1
    saved, again = changes[0]
    assert saved["reading"] == again["reading"]
    assert all(abs(r["d1"] - r["oracle"]) <= r["tolerance"] for r in changes[0])
    projected = next(
        r for r in accepted.match["readings"] if r["reading"] == saved["reading"]
    )
    assert projected == saved and projected["d1"] != again["d1"]


def test_returned_input_identity_cannot_be_reassigned_to_an_equal_workbook(
    closed, tmp_path
):
    from sketch2sim.optim import m2_driver as m

    accepted = read(closed)
    original = accepted.profile.d1_files["workbook"]
    twin = tmp_path / "optim_settings.xlsx"
    shutil.copyfile(original, twin)
    with pytest.raises(TypeError):
        accepted.profile.d1_files["workbook"] = twin
    with pytest.raises(TypeError):
        accepted.profile.files[original]["file_id"] = twin.stat().st_ino
    # Even an explicitly fabricated profile must prove every supplied path.
    altered = {**accepted.profile.d1_files, "workbook": twin}
    changed = replace(accepted, profile=replace(accepted.profile, d1_files=altered))
    with pytest.raises(m.MissingSource, match="missing its registered fingerprint"):
        m.reconstruct_d1_plan(changed, **altered)


@pytest.mark.parametrize("declaration", ["other-parent", "unc", "foreign-name"])
def test_raw_batch_declaration_is_refused_before_access(
    closed, monkeypatch, declaration
):
    from pathlib import Path

    from sketch2sim.optim import m2_driver as m

    if declaration == "unc":
        path = Path("//nonexistent.invalid/never-contact") / closed.batch.name
    elif declaration == "other-parent":
        path = closed.hosts.parent / "other" / closed.batch.name
    else:
        path = closed.hosts / "unchecked"
    claim = closed.hosts / "x2_run6_attempt.json"
    save(claim, {**json.loads(claim.read_bytes()), "log_dir": str(path)})
    for name in ("stat", "lstat", "resolve", "open"):
        original = getattr(Path, name)

        def check(self, *args, _source=original, **kwargs):
            if self == path or self.is_relative_to(path):
                pytest.fail("A rejected declared pathname was touched")
            return _source(self, *args, **kwargs)

        monkeypatch.setattr(Path, name, check)
    with pytest.raises(m.MissingSource, match="wrong Run 6 producer"):
        read(closed)


def test_historical_verdict_is_independent_of_downstream_plan_compatibility(
    closed, cs4_workbook, runs_root, monkeypatch
):
    from sketch2sim.optim import m2_driver as m
    from sketch2sim.optim import m2_run6_evidence as r
    from sketch2sim.optim.run_folder import RunFolder
    from sketch2sim.optim.settings import freeze_settings, load_settings

    accepted = read(closed)
    first = m.reconstruct_d1_plan(accepted, **accepted.profile.d1_files)
    before = r.plan_sha256(first)
    assert before == accepted.profile.plan_digest
    settings = load_settings(cs4_workbook)
    folder = RunFolder(runs_root, "cs4_v12")
    folder.begin_invocation(
        inputs={},
        workbook_bytes=settings.workbook_bytes,
        workbook_sha256=settings.workbook_sha256,
        loader_version="stand-in",
        run_id="run6_plan_check",
    )
    freeze_settings(settings, folder)
    pin = m.spec_manifest.purity_pin
    monkeypatch.setattr(
        m.spec_manifest, "purity_pin", lambda spec: pin(spec)._replace(value=0.978)
    )
    original = m.d1.plan_d1
    reconstructed = []

    def observe(*args, **kwargs):
        prog = original(*args, **kwargs)
        reconstructed.append(prog)
        return prog

    monkeypatch.setattr(m.d1, "plan_d1", observe)
    # The artifacts and both matched endpoints remain auditable through the same reader.
    again = read(closed)
    assert again.sha256 == accepted.sha256
    with pytest.raises(m.MissingSource, match="complete live D1Plan differs"):
        m.reconstruct_d1_plan(again, **again.profile.d1_files)
    dispatch = []
    for purpose in ("first-e1", "search"):
        with pytest.raises(m.MissingSource, match="complete live D1Plan differs"):
            m._invoke(
                purpose,
                again,
                SimpleNamespace(
                    d1_files=again.profile.d1_files, first_e1_pin=None, binding=None
                ),
                folder,
                lambda x: dispatch.append(x),
                None,
                None,
            )
    assert dispatch == []
    assert all(
        plan.inputs == first.inputs
        and plan.gate_inputs.pin.value != first.gate_inputs.pin.value
        and r.plan_sha256(plan) != before
        for plan in reconstructed
    )
    assert len(reconstructed) == 3


@pytest.fixture
def planner_tree(tmp_path):
    from sketch2sim.optim import m2_run6_evidence as r

    tree = tmp_path / "planner"
    archive = r.ROOT / "tests/optim/fixtures/first_e1/attempt3_scientific_sources.zip"
    with ZipFile(archive) as release:
        for name in r.PLANNER_RELEASE:
            target = tree / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(release.read(name))
    return tree


@pytest.mark.parametrize("reader", ["archived", "published", "first_e1"])
@pytest.mark.parametrize("study_capex", [False, True], ids=["old-capex", "study-capex"])
@pytest.mark.parametrize(
    "study_catalogue", [False, True], ids=["old-catalogue", "study-catalogue"]
)
def test_exact_run6_planner_editions(
    closed, planner_tree, monkeypatch, reader, study_capex, study_catalogue
):
    from sketch2sim.optim import m2_driver as m
    from sketch2sim.optim import m2_run6_evidence as r

    profile = read(closed).profile
    reader_name = "sketch2sim/optim/hysys/com_facts.py"
    path = planner_tree / reader_name
    # The signed first-E1 archive contains the published Run 6 reader and the old settings.
    if reader == "archived":
        published = path.read_bytes()
        path.write_bytes(
            published.replace(b"R[23456]", b"R[2345]").replace(
                b"R5, R6 or TLB", b"R5 or TLB"
            )
        )
    elif reader == "first_e1":
        shutil.copyfile(r.ROOT / reader_name, path)
    for filename, study in (
        ("capex_inputs.py", study_capex),
        ("catalogue.py", study_catalogue),
    ):
        if study:
            name = f"sketch2sim/optim/settings/{filename}"
            shutil.copyfile(r.ROOT / name, planner_tree / name)
    monkeypatch.setattr(r, "ROOT", planner_tree)
    approved = (not study_capex and not study_catalogue) or (
        reader == "first_e1" and study_capex and study_catalogue
    )
    # Exercise historical source admission without constructing a plan with a different import tree.
    with ExitStack() as holds:
        if approved:
            r.check_paths(profile, profile.d1_files, holds)
        else:
            with pytest.raises(m.MissingSource, match="unqualified M2 planning source"):
                r.check_paths(profile, profile.d1_files, holds)


@pytest.mark.parametrize(
    "damage", ["altered", "unknown", "r6_wrong_source", "e1_wrong_source", "missing"]
)
def test_changed_run6_planner_source_prevents_reconstruction(
    closed, planner_tree, monkeypatch, damage
):
    from sketch2sim.optim import m2_driver as m
    from sketch2sim.optim import m2_run6_evidence as r

    accepted = read(closed)
    reader_name = "sketch2sim/optim/hysys/com_facts.py"
    other_name = "sketch2sim/optim/spec_manifest.py"
    reader = planner_tree / reader_name
    target = reader_name
    if damage == "missing":
        reader.unlink()
    elif damage in ("altered", "unknown"):
        data = (r.ROOT / reader_name).read_bytes()
        reader.write_bytes(
            data + b"\n"
            if damage == "altered"
            else data.replace(b"|E1|TLB", b"|E2|TLB")
        )
    else:
        if damage == "e1_wrong_source":
            shutil.copyfile(r.ROOT / reader_name, reader)
        target = other_name
        shutil.copyfile(reader, planner_tree / target)
    monkeypatch.setattr(r, "ROOT", planner_tree)
    monkeypatch.setattr(
        m.d1,
        "plan_d1",
        lambda *a, **kw: pytest.fail("an unqualified source reached the planner"),
    )
    if damage == "missing":
        with pytest.raises(FileNotFoundError):
            m.reconstruct_d1_plan(accepted, **accepted.profile.d1_files)
    else:
        with pytest.raises(
            m.MissingSource, match=f"unqualified M2 planning source: {target}"
        ):
            m.reconstruct_d1_plan(accepted, **accepted.profile.d1_files)


def test_a_later_unqualified_source_keeps_its_historical_verdict(closed, monkeypatch):
    from sketch2sim.optim import m2_driver as m
    from sketch2sim.optim import m2_run6_evidence as r

    monkeypatch.setattr(
        r,
        "PLANNER_RELEASE",
        {**r.PLANNER_RELEASE, "sketch2sim/optim/spec_manifest.py": "0" * 64},
    )
    saved = read(closed)
    with pytest.raises(
        m.MissingSource,
        match="unqualified M2 planning source: sketch2sim/optim/spec_manifest.py",
    ):
        m.reconstruct_d1_plan(saved, **saved.profile.d1_files)


def test_qualified_plan_digest_covers_types_fields_sequences_and_unordered_keys(closed):
    from types import MappingProxyType

    from sketch2sim.optim.m2_run6_evidence import plan_sha256

    plan = closed.plan
    assert plan_sha256(plan) == plan_sha256(
        replace(
            plan,
            lookup_names=MappingProxyType(
                dict(reversed(list(plan.lookup_names.items())))
            ),
        )
    )
    assert plan_sha256(plan) != plan_sha256(
        replace(plan, blocks=tuple(reversed(plan.blocks)))
    )
    assert plan_sha256(plan) != plan_sha256(replace(plan, recycles=list(plan.recycles)))
    assert plan_sha256([True, 1]) != plan_sha256([1, True])
    assert plan_sha256(1) != plan_sha256(1.0)
    assert plan_sha256({"x", "y"}) == plan_sha256({"y", "x"})
    assert plan_sha256({"x", "y"}) != plan_sha256(frozenset({"x", "y"}))
