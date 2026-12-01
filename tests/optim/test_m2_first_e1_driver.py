"""Guarded first-E1 public boundaries on a disposable study and the project's fake plant."""

import json
from contextlib import ExitStack, contextmanager
from dataclasses import asdict, fields, replace
from types import MappingProxyType, SimpleNamespace

import pytest

from . import fake_hysys as fake
from . import test_m2_first_e1_attestation as attestation_fixtures
from .fake_hysys import no_real_hysys  # noqa: F401
from .test_m2_first_e1_attestation import begin, fake_invocation, prepare_settings
from .test_m2_run6_evidence import fingerprint

# Expose the guarded synthetic fixtures to pytest in this module.
offline = attestation_fixtures.offline
study = attestation_fixtures.study


def synthetic_point(study, base, plan, request):
    """Supply fake endpoint measurements to the real fixed-point identity and evaluator."""
    m = study.m
    sample = request.physical
    operating = {v.id: v.initial for v in sample.variables.variables}
    quench_name = plan.d0.operation_of("TEE_FROM_C-101A/B")[0]
    quench = base.manifest["units"]["TEE_FROM_C-101A/B"]["splits"][1]["fraction"]
    quench_splits = (1 - quench, quench)
    json_data = m.fixed._catalogue(
        plan,
        {
            "x": operating,
            "stages": 25,
            "drum_flow": 50.0,
            "duties": {"H-101": 1000.0, "E-102": 2000.0},
        },
    ).as_json()
    reporting = dict(sample.reporting_settings)
    for name in plan.recycles:
        for member in m.d1.SENSITIVITY_MEMBERS:
            reporting["recycle", name, member] = 1.0
        reporting["recycle", name, "MaximumIterationsValue"] = 100.0
    cap = ("column_flowsheet", plan.column, "MaximumIterations")
    point = object.__new__(m.fixed.FirstE1Point)
    observed = dict(
        manifest_sha256=base.manifest["manifest_sha256"],
        d1_run_id=base.record["run_id"],
        base_sha256=base.sha256,
        base_size=base.size,
        base_path=base.path,
        manifest_file_sha256=study.a._SOURCE.manifest_file_sha256,
        registration=study.a._SOURCE.registration_uuid,
        _variables_json=m.fixed.canonical_json(json_data),
        _gate_json=m.fixed.canonical_json(plan.gate_inputs.model_dump(mode="json")),
        x=MappingProxyType(operating),
        stages=25,
        d1_column_cap=10000,
        quench_name=quench_name,
        quench_splits=quench_splits,
        reporting_settings=MappingProxyType(reporting),
        search_settings=MappingProxyType({**reporting, cap: 1000}),
        bed_areas_m2=sample.bed_areas_m2,
        bed_void_fractions=sample.bed_void_fractions,
        reference_flows_kgmole_h=sample.reference_flows_kgmole_h,
    )
    assert {f.name for f in fields(point)} == set(observed)
    for name, value in observed.items():
        object.__setattr__(point, name, value)
    return point


@pytest.fixture
def owner_case(study, monkeypatch):
    """Fake host provenance and physical surveys; actual M2/E1, source identities, C0 and ledger."""
    m, a = study.m, study.a
    frozen = prepare_settings(study, a.STUDY)
    folder = begin(a.STUDY, settings=frozen)
    pin = a.write_first_e1_attestation()
    binding = a.read_first_e1_attestation(pin)
    request = fake_invocation(study, folder, monkeypatch, binding, pin)
    world = request.world
    settled = folder.read_manifest()["invocations"][0]
    monkeypatch.setattr(
        m,
        "_FIRST_SETTINGS",
        (
            settled["settings_sha256"],
            settled["settings_identity_sha256"],
            fingerprint(folder.settings_path)["sha256"],
            settled["workbook_sha256"],
        ),
    )
    monkeypatch.setattr(m, "_FIRST_EVIDENCE", "stand-in")
    fake_host = SimpleNamespace(active=None, session=None)

    def check(ctx, phase):
        m.require(
            ctx is fake_host.active and ctx.phase == phase, "inactive synthetic owner"
        )

    def check_session(ctx, session):
        check(ctx, "live")
        m.require(session is fake_host.session, "unverified synthetic session")

    fake_host.check_context, fake_host.check_session = check, check_session
    monkeypatch.setattr(m, "_first_host", lambda: fake_host)
    receipt = dict(study.world.observed)
    registered = dict(
        first_e1_pin=asdict(pin),
        c0_run_id=folder.run_id,
        registration_uuid="temporary-attempt",
    )

    def context(phase, stack):
        ctx = SimpleNamespace(
            phase=phase,
            locks=stack,
            historical_receipt=receipt,
            registration=registered,
            study=folder.path,
        )
        fake_host.active = ctx
        return ctx

    events = []

    @contextmanager
    def material(ctx, observed):
        assert (
            observed is receipt
            and ctx is fake_host.active
            and ctx.phase in ("qualify", "closeout")
        )
        events.append(ctx.phase)
        with m.run6.closed_material(
            study.world.m1,
            study.world.hosts,
            standin=study.world.custody,
            scratch=study.scratch,
        ) as evidence:
            yield evidence

    monkeypatch.setattr(m.run6, "closed_first_e1_material", material)
    monkeypatch.setattr(
        m,
        "read_accepted_run6",
        lambda: pytest.fail("repeated the historical native audit"),
    )
    monkeypatch.setattr(
        m.fixed,
        "build_first_e1_point",
        lambda base, plan: synthetic_point(study, base, plan, request),
    )
    monkeypatch.setattr(
        m, "time", SimpleNamespace(monotonic=world.clock, sleep=world.clock.sleep)
    )
    original_sheet = fake.Case.Flowsheet.fget
    quench_uid = "TEE_FROM_C-101A/B"
    quench_name = study.world.plan.d0.operation_of(quench_uid)[0]
    split = study.world.plan.spec.units[quench_uid].splits[1].fraction
    quench_control = SimpleNamespace(SplitsValue=(1 - split, split))

    def sheet(case):
        data = original_sheet(case)
        old = data.Operations.Item
        return SimpleNamespace(
            Operations=SimpleNamespace(
                Item=lambda name: quench_control if name == quench_name else old(name)
            ),
            MaterialStreams=data.MaterialStreams,
            EnergyStreams=data.EnergyStreams,
        )

    monkeypatch.setattr(fake.Case, "Flowsheet", property(sheet))

    def factory(admitted):
        def create(path):
            def install(working, raw):
                data = json.loads(raw)
                assert data["format"] == "cs4-synthetic-case-1"
                saved = world._base()
                for name in ("x", "trays", "feed_stage", "lengths", "p_bottom"):
                    saved[name] = data[name]
                world.files[str(working.resolve())] = saved

            session = m.M2Session(
                world.table,
                world.dispatch,
                base=admitted.base,
                copy_path=path,
                visible_seconds=10,
                standin_open=install,
                timer=world.clock.timer,
                clock=world.clock,
                sleep=world.clock.sleep,
            )
            fake_host.session = session
            return session

        return create

    return SimpleNamespace(
        m=m,
        a=a,
        folder=folder,
        pin=pin,
        binding=binding,
        receipt=receipt,
        context=context,
        factory=factory,
        events=events,
        world=world,
        quench=quench_control,
    )


def qualify(case, stack):
    return case.m.qualify_first_e1_owner(
        case.pin,
        case.receipt,
        case.folder,
        stack,
        host_context=case.context("qualify", stack),
    )


def inspect(case, stack):
    return case.m.inspect_first_e1_owner(
        case.pin,
        case.receipt,
        case.folder,
        stack,
        host_context=case.context("closeout", stack),
    )


def test_first_e1_public_owner_pays_once_and_separate_terminal_can_only_read(
    owner_case,
):
    s = owner_case
    with ExitStack() as stack:
        admitted = qualify(s, stack)
        assert admitted.physical.first_e1_point is not None
        assert all(
            v.lower is None and v.upper is None
            for v in admitted.physical.variables.all_variables()
        )
        live = s.context("live", stack)
        code = s.m.run_first_e1_owner(admitted, s.factory(admitted), host_context=live)
        entry = s.folder.read_manifest()["invocations"][0]
        assert code == 0, entry["m2"].get("cause")
        assert (
            entry["m2"]["evidence"] == "stand-in"
            and entry["m2"]["paid_this_invocation"] == 1
        )
        caps = entry["m2"]["regression"]["solver_settings"]["column_cap"]
        assert caps["d1_observed"] == 10000 and caps["e1_search_requested"] == 1000
        assert (
            caps["e1_reporting_requested"] == 10000
            and caps["e1_initial_observed"] is None
        )
        assert caps["e1_after_reset_observations"] == []
        with pytest.raises(s.m.MissingSource, match="already consumed"):
            s.m.run_first_e1_owner(admitted, s.factory(admitted), host_context=live)
        search = s.folder.path / "search" / admitted.search_identity.search_id
        ledger = (search / s.m.e1.LEDGER_NAME).read_bytes()
        assert len(ledger.splitlines()) == 1
        assert json.loads(ledger)["x"] == dict(admitted.physical.first_e1_point.x)
    with ExitStack() as closeout:
        checked = inspect(s, closeout)
        assert checked.search_identity == admitted.search_identity
        with pytest.raises(s.m.MissingSource, match="read-only"):
            s.m.run_first_e1_owner(
                checked, s.factory(checked), host_context=s.context("live", closeout)
            )
    assert ledger == (search / s.m.e1.LEDGER_NAME).read_bytes()
    assert s.events == ["qualify", "closeout"]


def test_stale_or_foreign_context_and_tampered_producer_do_not_reach_a_session(
    owner_case,
):
    s = owner_case
    with ExitStack() as stack:
        admitted = qualify(s, stack)
        with ExitStack() as foreign:
            with pytest.raises(s.m.MissingSource, match="live first-E1 context"):
                s.m.run_first_e1_owner(
                    admitted,
                    s.factory(admitted),
                    host_context=s.context("live", foreign),
                )
        admitted.base.match["readings"][0]["d1"] += 1000
        with pytest.raises(s.m.MissingSource, match="retained producer"):
            s.m.run_first_e1_owner(
                admitted, s.factory(admitted), host_context=s.context("live", stack)
            )
    assert not (s.folder.path / "search").exists() and not s.world.solves()
    with pytest.raises(s.m.MissingSource, match="expired"):
        s.m.run_first_e1_owner(
            admitted, s.factory(admitted), host_context=s.context("live", stack)
        )


def test_raw_receipt_wrong_pin_and_closed_native_command_do_not_qualify(owner_case):
    s = owner_case
    with ExitStack() as stack:
        context = s.context("qualify", stack)
        for pin, receipt in (
            (replace(s.pin, sha256="0" * 64), s.receipt),
            (s.pin, dict(s.receipt)),
        ):
            with pytest.raises(
                s.m.MissingSource, match="C0, receipt, stack or request pin"
            ):
                s.m.qualify_first_e1_owner(
                    pin, receipt, s.folder, stack, host_context=context
                )
        assert s.m.command("first-e1", []) != 0 and s.m.command("search", []) != 0
    assert s.events == [] and not s.world.solves()


def test_fixed_structure_refusal_keeps_no_paid_call(owner_case):
    s = owner_case
    with ExitStack() as stack:
        admitted = qualify(s, stack)
        s.quench.SplitsValue = (0.0, 1.0)
        code = s.m.run_first_e1_owner(
            admitted, s.factory(admitted), host_context=s.context("live", stack)
        )
        entry = s.folder.read_manifest()["invocations"][0]["m2"]
        assert (
            code == 1
            and entry["disposition"] == "failed"
            and entry["paid_this_invocation"] == 0
        )
        assert "quench" in entry["cause"]


def test_recovery_cap_evidence_identifies_the_observed_reset_event(owner_case):
    s = owner_case
    with ExitStack() as stack:
        material = qualify(s, stack)
        row = {
            "gate": {"status": "failed"},
            "recovery": {
                "rungs": [
                    {
                        "rung": 3,
                        "steps": [
                            {"call": "reopen"},
                            {
                                "call": "solve",
                                "column_caps": {material.plan.column: 950},
                            },
                        ],
                    }
                ]
            },
        }
        compare = s.m.m2_regression.comparison(
            row,
            material.base,
            material.plan,
            None,
            [],
            {},
            material.physical.search_settings,
            first_e1_point=material.physical.first_e1_point,
        )
        cap = compare["solver_settings"]["column_cap"]
        assert cap["e1_after_reset_observations"] == [
            {"rung": 3, "step": 2, "value": 950}
        ]
        assert cap["e1_initial_observed"] is None


def test_session_must_be_the_registered_object_before_open_or_spend(owner_case):
    case = owner_case
    with ExitStack() as locks:
        admitted = qualify(case, locks)
        create = case.factory(admitted)

        def foreign_session(path):
            first = create(path)
            create(path)  # The host has now registered a different unopened session.
            return first

        code = case.m.run_first_e1_owner(
            admitted, foreign_session, host_context=case.context("live", locks)
        )
    result = case.folder.read_manifest()["invocations"][0]["m2"]
    assert code == 1
    assert result["paid_this_invocation"] == 0
    assert result["disposition"] == "failed"
    assert "unverified synthetic session" in result["cause"]
    assert not case.world.solves()


@pytest.mark.parametrize(
    "which", ["c0_fields", "current_settings", "settings_snapshot", "workbook"]
)
def test_changed_study_settings_cannot_qualify_or_spend(owner_case, which):
    case = owner_case
    folder = case.folder
    if which == "c0_fields":
        folder.update_invocation(settings_identity_sha256="0" * 64)
    else:
        digest = folder.read_manifest()["invocations"][0]["settings_sha256"]
        path = {
            "current_settings": folder.settings_path,
            "settings_snapshot": folder.state_path(digest),
            "workbook": folder.workbook_copy,
        }[which]
        path.write_bytes(path.read_bytes() + b" ")
    manifest_before = folder.manifest_path.read_bytes()
    with (
        ExitStack() as locks,
        pytest.raises(case.m.MissingSource, match="workbook|frozen C0 input"),
    ):
        qualify(case, locks)
    assert not case.world.solves()
    assert not (folder.path / "search").exists()
    assert folder.manifest_path.read_bytes() == manifest_before


def test_similar_material_objects_cannot_replace_the_single_authorized_grant(
    owner_case,
):
    case = owner_case
    with ExitStack() as locks:
        admitted = qualify(case, locks)
        with pytest.raises(case.m.MissingSource, match="already active"):
            qualify(case, locks)
        with pytest.raises(case.m.MissingSource, match="missing, expired or read-only"):
            case.m.run_first_e1_owner(
                replace(admitted),
                case.factory(admitted),
                host_context=case.context("live", locks),
            )
        assert not case.world.solves()
        assert not (case.folder.path / "search").exists()
        assert (
            case.m.run_first_e1_owner(
                admitted,
                case.factory(admitted),
                host_context=case.context("live", locks),
            )
            == 0
        )


def test_measured_heater_duty_difference_preserves_the_negative_paid_row(
    owner_case, monkeypatch
):
    case = owner_case
    measured = case.world.duty
    with ExitStack() as locks:
        admitted = qualify(case, locks)
        prior = next(
            r
            for r in admitted.base.match["readings"]
            if r["reading"] == "duty_kW:Q-H-101"
        )
        offset = max(1.0, 2 * prior["tolerance"])
        monkeypatch.setattr(
            case.world,
            "duty",
            lambda name: (
                measured(name) + offset if name == "Q-H-101" else measured(name)
            ),
        )
        code = case.m.run_first_e1_owner(
            admitted, case.factory(admitted), host_context=case.context("live", locks)
        )
    entry = case.folder.read_manifest()["invocations"][0]
    result = entry["m2"]
    assert code == 1 and result["disposition"] == "incomplete"
    assert result["paid_this_invocation"] == 1 and result["served"] is False
    regression = result["regression"]
    key = prior["reading"]
    assert key in regression["failed"] and key in regression["d1_differences"]
    assert regression["rows"][key]["e1_minus_d1"] == pytest.approx(offset)
    assert regression["rows"][key]["within"] is False
    path = (
        case.folder.path
        / "search"
        / admitted.search_identity.search_id
        / case.m.e1.LEDGER_NAME
    )
    rows = path.read_bytes().splitlines()
    assert (
        len(rows) == 1
        and case.m.row_sha(json.loads(rows[0])) == result["first_row_sha256"]
    )
    with ExitStack() as closed:
        view = inspect(case, closed)
        assert view.search_identity == admitted.search_identity
