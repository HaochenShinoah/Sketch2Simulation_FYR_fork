"""The fake HYSYS backend of M2 (tests/optim/fake_hysys.py) against HysysSession and the gate.

Every number is a fixture of the backend or comes from the facts file, the probe logs,
the registry or the gate, as each comment says; none is a HYSYS result. No test waits in
real time: the backend's clock is virtual.
"""

from __future__ import annotations

import importlib

import pytest

from sketch2sim.optim import gate
from sketch2sim.optim.hysys import HysysSession, RestartLimit, SessionTimeout
from sketch2sim.optim.hysys.com_facts import load_registry

from . import fake_hysys as fake
from .fake_hysys import no_real_hysys  # noqa: F401  (the autouse guard)

BASE = "C:/fake/cs4_base.hsc"  # a case the fake holds; no file is read or written

INPUTS = gate.GateInputs(
    columns=[
        {
            "name": fake.COLUMN,
            "feeds": ["Column Feed"],
            "products": ["Benzene Product", "Column Bottoms"],
        }
    ],
    recycles=[
        {"name": name, "inlet": inlet, "outlet": outlet}
        for name, (inlet, outlet) in fake.RECYCLE_STREAMS.items()
    ],
    feeds=["Toluene", "Hydrogen"],
    products=["Benzene", "S16"],
    energy_streams=list(fake.ENERGY_STREAMS),
    product={"stream": "Benzene", "component": "Benzene"},
    component_order=list(fake.COMPONENTS),
    molecular_weights=fake.MOLECULAR_WEIGHTS,
)
"""The gate's inputs over the fake's cs4-named flowsheet (its streams and fixtures)."""


def opened(**options) -> tuple[fake.FakeHysys, HysysSession]:
    backend = fake.FakeHysys(**options)
    backend.add_case(BASE)
    session = backend.session()
    session.start()
    session.open(BASE)
    return backend, session


def gate_label(backend, session, outcome=None) -> str | None:
    record = gate.run_gate(
        lookup=backend.lookup,
        solver=session.case.Solver,
        inputs=INPUTS,
        outcome=outcome,
    )
    return record["failure_label"]


def resized_to_29(backend):
    """25 to 29 trays, both stage pressures written again and the column run: the
    increase cured (the cs5 record, P12, applied to cs4); a decrease can follow."""
    cf = backend.lookup("column_flowsheet", fake.COLUMN)
    trays = cf.Operations.Item("Main Tower")
    trays.NumberOfTrays = 29
    trays.TopStagePressure.SetValue(236.0, "kPa")
    trays.BottomStagePressure.SetValue(256.0, "kPa")  # fixture pressures
    cf.Run()
    return cf, trays


def box(kind: str, **extra) -> fake.Region:
    """A region over the whole test box (the region's location is a fixture)."""
    return fake.Region(kind, {"R101_V1": (0.0, 1.0)}, **extra)


# -- the guard (orch_rules.md rule 7) -------------------------------------------------


class TestGuard:
    @pytest.mark.parametrize(("module", "name"), fake.GUARDED)
    def test_every_guarded_name_refuses(self, module, name):
        target = getattr(importlib.import_module(module), name)
        with pytest.raises(fake.RealHysysRefused):
            target("HYSYS.Application")

    def test_a_session_without_injections_cannot_start_hysys(self):
        with pytest.raises(fake.RealHysysRefused):
            HysysSession()

    def test_the_guard_puts_the_previous_names_back(self, monkeypatch):
        module = importlib.import_module("sketch2sim.optim.hysys.session")
        sentinel = object()
        monkeypatch.setattr(module, "_dispatch_ex", sentinel)
        inner = fake.guard_real_hysys()
        next(inner)
        assert module._dispatch_ex is fake.refuse_real_hysys
        with pytest.raises(StopIteration):
            next(inner)
        assert module._dispatch_ex is sentinel


# -- COM errors in the forms the probe logs record ------------------------------------


class TestComErrors:
    def test_constants_agree_with_the_gate(self):
        assert fake.DISP_E_EXCEPTION == gate.DISP_E_EXCEPTION
        assert fake.E_ACCESSDENIED == gate.E_ACCESSDENIED

    @pytest.mark.parametrize(
        ("error", "codes"),
        [
            (fake.hysys_error(fake.E_ACCESSDENIED), (-2147352567, -2147024891)),
            (fake.hysys_error(fake.E_INVALIDARG), (-2147352567, -2147024809)),
            (fake.type_mismatch(), (-2147352571, None)),
            (fake.call_failed(), (-2147023170, None)),
            (fake.server_unavailable(), (-2147023174, None)),
        ],
        ids=["access_denied", "invalid_arg", "mismatch", "call_failed", "unavailable"],
    )
    def test_the_gate_reads_each_form(self, error, codes):
        assert gate.com_codes(error) == codes
        assert gate.is_com_error(error) and not gate.is_timeout(error)

    def test_the_logged_shapes(self):
        # P1:23: (-2147352567, '发生意外。', (0, None, None, None, 0, -2147024891), None)
        assert fake.hysys_error(fake.E_ACCESSDENIED).args == (
            -2147352567,
            "发生意外。",
            (0, None, None, None, 0, -2147024891),
            None,
        )
        # P8:4: (-2147352571, '类型不匹配。', None, 1); P15:42 (-2147023170, ..., None, None)
        assert fake.type_mismatch().args == (-2147352571, "类型不匹配。", None, 1)
        assert fake.call_failed().args[2:] == (None, None)

    def test_lookup_failures_are_no_com_error(self):
        for error in (
            fake.member_lookup_failed("<unknown>.EndBasisChange"),
            fake.property_put_failed("<unknown>.CondenserDuty"),
        ):
            assert isinstance(error, AttributeError) and not gate.is_com_error(error)
        assert str(fake.property_put_failed("<unknown>.CondenserDuty")) == (
            "Property '<unknown>.CondenserDuty' can not be set."  # P1:35
        )


# -- the served members (point 3) ------------------------------------------------------


class TestServedMembers:
    def test_every_served_member_is_verified_in_the_registry(self):
        assert load_registry().check(fake.SERVED) == []

    @pytest.mark.parametrize(
        ("member", "status", "sources"),
        [
            (
                ("column_flowsheet", "Specifications.Item", "get"),
                "verified",
                {"TLB", "P2", "P11", "R4"},
            ),
            (("material_stream", "MolarFlow.SetValue", "call"), "verified", {"R4"}),
            (("material_stream", "MolarFlow.SetValue", "call"), "negative", {"P1"}),
        ],
        ids=["named_specs", "held_feed_flow", "calculated_outlet_flow"],
    )
    def test_former_overrides_retain_their_recorded_sources(
        self, member, status, sources
    ):
        assert member in fake.SERVED
        assert any(
            row.status == status and sources.issubset(row.probes)
            for row in load_registry().find(*member)
        )

    def test_each_override_has_no_verified_entry_as_its_source_says(self):
        registry = load_registry()
        for (kind, member, access), source in fake.OVERRIDES.items():
            statuses = {m.status for m in registry.find(kind, member, access)}
            assert "verified" not in statuses and statuses <= {"tlb", "negative"}
            assert ("tlb" in statuses) == ("tlb" in source)

    def test_every_write_the_fake_models_is_served_or_overridden(self):
        served = set(fake.SERVED) | set(fake.OVERRIDES)
        writes = [*fake.WRITES, (fake.TRAY_SECTION, "BottomStagePressure")]
        for owner, member in writes:
            kind = "tray_section" if owner == fake.TRAY_SECTION else "material_stream"
            assert (kind, f"{member}.SetValue", "call") in served

    def test_unverified_members_are_refused(self):
        backend, _ = opened()
        cf = backend.lookup("column_flowsheet", fake.COLUMN)
        for name in ("ClearAllEstimates", "UpdateFromSolution", "DampingFactor"):
            with pytest.raises(fake.UnverifiedMember):
                getattr(cf, name)
        with pytest.raises(fake.UnverifiedMember):
            cf.ColumnAlgorithm = 1
        copy = cf.MaterialStreams.Item("Benzene Product")
        with pytest.raises(fake.UnverifiedMember, match="waits for a probe"):
            copy.Temperature

    def test_unknown_members_raise_pywin32s_forms(self):
        backend, _ = opened()
        stream = backend.lookup("stream", "Benzene")
        with pytest.raises(AttributeError, match=r"^<unknown>\.CondenserDuty$"):
            stream.CondenserDuty  # no registry entry on a material stream
        with pytest.raises(AttributeError, match="can not be set"):
            stream.CondenserDuty = 1.0  # P1:35's form
        # a member the registry knows on the kind, which the fake does not serve
        with pytest.raises(fake.UnverifiedMember, match="verified"):
            stream.Pressure  # material_stream.Pressure.get is verified
        with pytest.raises(fake.UnverifiedMember, match="tlb"):
            stream.MolarEnthalpy  # material_stream.MolarEnthalpy.get is tlb (A15)
        with pytest.raises(fake.UnverifiedMember, match="no entry at this access"):
            backend.lookup("column_flowsheet", fake.COLUMN).CfsConverged = True

    def test_the_lookup_words(self):
        backend, _ = opened()
        assert backend.lookup("stream", "Benzene Product")._name == "Benzene Product"
        for word, name in (
            ("tray_section", f"{fake.COLUMN}/Main Tower"),
            ("column_spec", f"{fake.COLUMN}/Benzene Recovery"),
        ):
            with pytest.raises(LookupError, match="waits for E1"):
                backend.lookup(word, name)
        with pytest.raises(LookupError):
            backend.lookup("stream", "No Such Stream")


# -- the session's contract (points 6 and 10) -------------------------------------------


class TestSessionContract:
    def test_start_beside_the_dead_entries_and_open(self):
        backend, session = opened()
        assert session.own_pid == backend.pid
        assert {16716, 24848} <= backend.table.listed()  # AGENTS.md's dead entries
        # Fixtures: a start of 77 s and a first open of 8.6 s on the virtual clock.
        assert backend.clock.now == pytest.approx(77.0 + 8.6)

    def test_a_held_write_solves_once_at_the_release(self):
        backend, session = opened()
        with session.holding():
            backend.lookup("stream", "Heated Feed").Temperature.SetValue(630.0, "C")
            assert backend.solves() == []
        assert len(backend.solves()) == 1
        kinds = [
            c.kind for c in backend.calls if c.kind in ("hold", "write", "release")
        ]
        assert kinds == ["hold", "write", "release"]

    def test_a_stalled_release_ends_in_a_timeout_killing_only_its_own_pid(self):
        backend, session = opened()
        pid = backend.pid
        session.hold()
        backend.stall = "solver.CanSolve"
        with pytest.raises(SessionTimeout) as caught:
            with session.deadline(120.0):
                session.release()
        assert backend.table.killed == [pid]
        pending = caught.value.__cause__
        assert gate.com_codes(pending) == (fake.RPC_S_CALL_FAILED, None)  # P15:42

    @pytest.mark.parametrize("form", fake.POST_KILL_FORMS)
    def test_calls_after_the_kill(self, form):
        backend, session = opened(post_kill=form)
        solver = session.case.Solver
        solver.CanSolve = False  # a member used before the kill
        session.hold()
        backend.stall = "solver.CanSolve"
        with pytest.raises(SessionTimeout):
            with session.deadline(120.0):
                session.release()
        backend.stall = None
        expected_used = AttributeError if form == "lookup" else fake.FakeComError
        expected_new = fake.FakeComError if form == "unavailable" else AttributeError
        with pytest.raises(expected_used) as used:
            solver.CanSolve = True
        with pytest.raises(expected_new) as new:
            solver.IsSolving
        if form == "lookup":  # pywin32's put form (dynamic.py line 699)
            assert str(used.value) == "Property '<unknown>.CanSolve' can not be set."
        if form != "unavailable":  # P15:43's form for a member never used
            assert str(new.value) == "<unknown>.IsSolving"
        # The gate passes a non-COM error through and takes a COM error as the case's.
        if expected_new is AttributeError:
            with pytest.raises(AttributeError):
                gate.run_gate(lookup=backend.lookup, solver=solver, inputs=INPUTS)
        else:
            record = gate.run_gate(lookup=backend.lookup, solver=solver, inputs=INPUTS)
            assert record["failure_label"] == "com_error"

    @pytest.mark.parametrize("form", fake.POST_KILL_FORMS)
    def test_a_failing_quit_is_caught_by_the_session(self, form):
        backend = fake.FakeHysys(post_kill=form)
        backend.add_case(BASE)
        events: list[tuple[str, dict]] = []
        session = backend.session(
            log=lambda event, record: events.append((event, record))
        )
        session.start()
        session.open(BASE)
        backend.table.kill(backend.pid, backend.table.processes[backend.pid].started)
        session.quit()  # Quit fails on the dead app; _end_own_process records it
        (exit_record,) = [record for event, record in events if event == "exit"]
        expected = (
            "FakeComError"
            if form == "unavailable"
            else "AttributeError: HYSYS.Application.Quit"  # P14:22
        )
        assert exit_record["quit"].startswith(expected)
        assert session.app is None and session.own_pid is None

    def test_a_slow_release_under_the_limit_is_no_hang(self):
        backend, session = opened(regions=(box("column_cap"),))
        backend.lookup("column_flowsheet", fake.COLUMN).MaximumIterations = 1000
        session.hold()
        with session.deadline(30.0):
            session.release()  # 3.587 s at a cap of 1000 (P11:54): under the limit
        assert backend.table.killed == []

    def test_the_cap_time_over_the_limit_is_a_timeout(self):
        backend, session = opened(regions=(box("column_cap"),))
        session.hold()  # the saved cap of 10,000: 39.8 s (P11:52) against 30 s
        with pytest.raises(SessionTimeout) as caught:
            with session.deadline(30.0):
                session.release()
        # the pending release fails as P15:42's call (B7: the raise inside the solve)
        assert gate.com_codes(caught.value.__cause__) == (fake.RPC_S_CALL_FAILED, None)

    def test_restarts_reopen_the_base_and_the_fourth_without_a_solve_is_refused(self):
        backend, session = opened()
        backend.lookup("stream", "Heated Feed").Temperature.SetValue(630.0, "C")
        pids = {backend.pid}
        for _ in range(3):
            session.restart()
            pids.add(backend.pid)
            assert backend.x["H101_Tout"] == 627.5  # the base point, reopened
        assert len(pids) == 4  # a new PID per start
        with pytest.raises(RestartLimit):
            session.restart()


# -- the gate's contract (point 5) --------------------------------------------------------


class TestGateContract:
    def test_a_healthy_point_passes_stage_1(self):
        backend, session = opened()
        with session.holding():
            backend.lookup("stream", "Heated Feed").Temperature.SetValue(630.0, "C")
        assert gate_label(backend, session) is None

    @pytest.mark.parametrize(
        ("region", "label"),
        [
            (box("recycle_max_iterations"), "recycle_unconverged"),  # P3:8
            (box("column_cap"), "column_unconverged"),  # P11:52
            (box("balance_off"), "balance"),  # synthetic
            (box("no_product"), "no_product"),  # synthetic
            (box("negative_dof"), "over_specified"),  # synthetic
        ],
        ids=lambda v: v if isinstance(v, str) else v.kind,
    )
    def test_each_region_gives_its_label(self, region, label):
        backend, session = opened(regions=(region,))
        with session.holding():
            backend.lookup("stream", "Heated Feed").Temperature.SetValue(630.0, "C")
        assert gate_label(backend, session) == label
        assert region.synthetic is (
            label in ("balance", "no_product", "over_specified")
        )

    def test_a_bed_length_of_zero_gives_sentinel(self):
        # P11:57: accepted; the column's feed is unknown, so the gate's label is sentinel.
        backend, session = opened()
        with session.holding():
            backend.lookup("operation", "R-101 Bed 1").TubeLengthValue = 0.0
        assert backend.lookup("column_flowsheet", fake.COLUMN).CfsConverged is False
        assert gate_label(backend, session) == "sentinel"

    @pytest.mark.parametrize(
        ("stream", "member", "value", "unit"),
        [
            ("Reactor Effluent", "Temperature", 700.0, "C"),
            ("Heated Feed", "MolarFlow", 300.0, "kgmole/h"),  # heater outlet (P1:23)
        ],
    )
    def test_a_refused_write_gives_over_specified(self, stream, member, value, unit):
        backend, session = opened()
        session.hold()
        target = getattr(backend.lookup("stream", stream), member)
        before = target.GetValue(unit)
        with pytest.raises(fake.FakeComError) as caught:
            target.SetValue(value, unit)
        assert gate.com_codes(caught.value) == (
            fake.DISP_E_EXCEPTION,
            fake.E_ACCESSDENIED,
        )
        assert target.GetValue(unit) == before
        session.release()
        outcome = gate.SolveOutcome(error=caught.value, step="write")
        assert gate_label(backend, session, outcome) == "over_specified"

    def test_a_value_below_absolute_zero_gives_com_error(self):
        backend, session = opened()
        with pytest.raises(fake.FakeComError) as caught:  # -300 C (P1:19)
            backend.lookup("stream", "Heated Feed").Temperature.SetValue(-300.0, "C")
        assert gate.com_codes(caught.value) == (
            fake.DISP_E_EXCEPTION,
            fake.E_INVALIDARG,
        )
        outcome = gate.SolveOutcome(error=caught.value, step="write")
        assert gate_label(backend, session, outcome) == "com_error"

    def test_a_deadline_kill_gives_timeout(self):
        backend, session = opened(regions=(box("column_cap"),))
        session.hold()
        with pytest.raises(SessionTimeout) as caught:
            with session.deadline(30.0):
                session.release()  # 39.8 s at the cap of 10,000 (P11:52)
        assert session.case is None  # the session dropped the dead case
        outcome = gate.SolveOutcome(error=caught.value, step="solve")
        record = gate.run_gate(
            lookup=backend.lookup, solver=None, inputs=INPUTS, outcome=outcome
        )
        assert record["failure_label"] == "timeout" and record["hidden"]["timeout"]

    def test_a_kill_inside_holding_chains_the_release_error(self):
        # session.py (A2's): holding()'s finally releases on the dead case, so the
        # SessionTimeout's cause is that release's post-kill error, and the pending
        # write's RPC_S_CALL_FAILED is its context.
        backend, session = opened(post_kill="unavailable")
        feed = backend.lookup("stream", "Heated Feed").Temperature
        backend.stall = "real_variable.SetValue"
        with pytest.raises(SessionTimeout) as caught:
            with session.deadline(30.0):
                with session.holding():
                    feed.SetValue(630.0, "C")
        cause = caught.value.__cause__
        assert gate.com_codes(cause) == (fake.RPC_S_SERVER_UNAVAILABLE, None)
        assert gate.com_codes(cause.__context__) == (fake.RPC_S_CALL_FAILED, None)


# -- the facts of points 7 and 8 -----------------------------------------------------------


class TestRecordedFacts:
    def tray_section(self, backend):
        cf = backend.lookup("column_flowsheet", fake.COLUMN)
        return cf, cf.Operations.Item("Main Tower")

    def test_held_number_of_trays_is_dropped(self):
        backend, session = opened()
        _, trays = self.tray_section(backend)
        with session.holding():
            trays.NumberOfTrays = 29  # tray_section.NumberOfTrays.put.4
            assert trays.NumberOfTrays == 25
        assert trays.NumberOfTrays == 25

    def test_a_stage_decrease_reads_converged_with_a_product_unknown_until_run(self):
        backend, _ = opened()
        cf, trays = resized_to_29(backend)
        trays.NumberOfTrays = 27  # the solver running (P13:24, :34)
        bottoms = backend.lookup("stream", "Column Bottoms")
        assert cf.CfsConverged is True and bottoms.MolarFlow.IsKnown is False
        cf.Run()
        assert bottoms.MolarFlow.IsKnown is True

    def test_a_stage_increase_needs_both_pressures_rewritten(self):
        backend, _ = opened()
        cf, trays = self.tray_section(backend)
        trays.NumberOfTrays = 30  # the cs5 record (P12) applied to cs4
        cf.Run()
        bottoms = backend.lookup("stream", "Column Bottoms")
        assert bottoms.MolarFlow.IsKnown is False
        trays.TopStagePressure.SetValue(236.0, "kPa")
        trays.BottomStagePressure.SetValue(250.0, "kPa")  # fixture pressures
        cf.Run()
        assert bottoms.MolarFlow.IsKnown is True

    def test_a_written_member_reads_back_under_the_hold_and_dependents_do_not(self):
        backend, session = opened()
        feed = backend.lookup("stream", "Heated Feed")
        bed = backend.lookup("stream", "R-101 Bed 1 Outlet")
        before = bed.Temperature.GetValue("C")
        session.hold()
        feed.Temperature.SetValue(635.0, "C")
        assert feed.Temperature.GetValue("C") == 635.0  # P10:53
        assert bed.Temperature.GetValue("C") == before
        session.release()
        assert bed.Temperature.GetValue("C") != before

    def test_every_written_member_reads_back_under_the_hold(self):
        backend, session = opened()
        cf = backend.lookup("column_flowsheet", fake.COLUMN)
        tee = backend.lookup("operation", "Tee from V-102 (overhead)")
        spec = cf.Specifications.Item("Benzene Recovery")
        top = cf.Operations.Item("Main Tower").TopStagePressure
        hydrogen = backend.lookup("stream", "Hydrogen").MolarFlow
        session.hold()
        tee.SplitsValue = (0.9, 0.1)  # fixture values inside the test boxes
        spec.GoalValue = 0.99
        top.SetValue(250.0, "kPa")
        hydrogen.SetValue(3.0 * fake.TOLUENE_FEED_KGMOLE_H, "kgmole/h")
        assert tee.SplitsValue[1] == 0.1 and spec.GoalValue == 0.99
        assert top.GetValue("kPa") == 250.0
        assert hydrogen.GetValue("kgmole/h") == pytest.approx(3.0 * 108.7)
        assert backend.x["purge"] == 0.084  # the state is the old one until the release
        session.release()
        assert (backend.x["purge"], backend.x["T101_rec"]) == (0.1, 0.99)
        assert backend.x["T101_P"] == 250.0
        assert backend.x["H2_to_tol_fresh"] == pytest.approx(3.0)

    def test_a_stage_increase_stays_unsolved_across_later_solves(self):
        backend, session = opened()
        cf = backend.lookup("column_flowsheet", fake.COLUMN)
        trays = cf.Operations.Item("Main Tower")
        trays.NumberOfTrays = 30
        with session.holding():  # a later solve does not cure it
            backend.lookup("stream", "Heated Feed").Temperature.SetValue(630.0, "C")
        bottoms = backend.lookup("stream", "Column Bottoms")
        assert bottoms.MolarFlow.IsKnown is False
        trays.TopStagePressure.SetValue(236.0, "kPa")
        cf.Run()
        assert bottoms.MolarFlow.IsKnown is False  # the bottom pressure still erased
        trays.BottomStagePressure.SetValue(256.0, "kPa")
        assert trays.BottomStagePressure.GetValue("kPa") == 256.0
        cf.Run()
        assert bottoms.MolarFlow.IsKnown is True

    def test_a_bed_length_moves_the_conversion_and_can_leave_a_region(self):
        region = fake.Region("recycle_max_iterations", {"R101_V1": (0.35, 0.45)})
        backend, session = opened(regions=(region,))  # the base volume 29.82 is inside
        assert gate_label(backend, session) == "recycle_unconverged"  # as opened
        before = backend.state.conversion
        with session.holding():
            backend.lookup("operation", "R-101 Bed 1").TubeLengthValue = 15.0
        assert backend.x["R101_V1"] == pytest.approx(29.82 * 1.5)  # in proportion
        assert backend.state.conversion > before
        assert gate_label(backend, session) is None  # outside the box now

    def test_a_saved_case_reopens_with_its_settings(self, tmp_path):
        backend, session = opened()
        backend.lookup("column_flowsheet", fake.COLUMN).MaximumIterations = 1000
        target = tmp_path / "point.hsc"  # a key only: the fake writes no file
        session.save_as(target)
        session.open(target)
        assert backend.settings["column_cap"] == 1000
        assert not target.exists()
        session.open(BASE)
        assert backend.settings == fake.base_settings()  # P14:16

    def test_a_slow_settling_healthy_point(self):
        backend, session = opened(regions=(box("slow_settle"),))
        with session.holding():
            backend.lookup("stream", "Heated Feed").Temperature.SetValue(630.0, "C")
        assert session.case.Solver.IsSolving is True  # P1:18's 7.4 s wait
        backend.clock.sleep(fake.TIMES_S["slow_settle"])
        assert session.case.Solver.IsSolving is False
        assert gate_label(backend, session) is None

    def test_the_band_follows_the_recycle_sensitivity(self):
        backend, _ = opened()
        assert backend._band() == fake.CONVERSION_BANDS[1.0]
        backend.lookup("recycle", "RCY-1").FlowSensitivityValue = 10.0
        assert backend._band() == fake.CONVERSION_BANDS[10.0]

    def test_a_negative_length_reads_back_zero_and_its_products_are_unknown(self):
        backend, session = opened()
        bed = backend.lookup("operation", "R-101 Bed 2")
        with session.holding():
            bed.TubeLengthValue = -10.0  # P10:56: accepted, reads back 0.0
        assert bed.TubeLengthValue == 0.0
        effluent = backend.lookup("stream", "Reactor Effluent")
        assert effluent.Temperature.IsKnown is False

    def test_spec_reads_at_the_cap_read_below_their_goals(self):
        # P11:52, :54: both specs read their current values at the cap.
        backend, session = opened(regions=(box("column_cap"),))
        cf = backend.lookup("column_flowsheet", fake.COLUMN)
        cf.MaximumIterations = 1000
        with session.holding():
            backend.lookup("stream", "Heated Feed").Temperature.SetValue(630.0, "C")
        for name in ("Benzene Recovery", "Benzene Purity"):
            spec = cf.Specifications.Item(name)
            assert spec.CurrentValue < spec.GoalValue
        purity = cf.Specifications.Item("Benzene Purity")
        assert purity.GoalValue == fake.PURITY_GOAL  # not an alias of the recovery

    def test_a_spec_read_on_a_column_not_run_raises_e_fail(self):
        # column_specification.CurrentValue.get.2, GoalValue.get.2; P11:57.
        backend, session = opened()
        cf = backend.lookup("column_flowsheet", fake.COLUMN)
        spec = cf.Specifications.Item("Benzene Recovery")
        cf.Reset()
        for read in (lambda: spec.CurrentValue, lambda: spec.GoalValue):
            with pytest.raises(fake.FakeComError) as caught:
                read()
            assert gate.com_codes(caught.value) == (fake.DISP_E_EXCEPTION, fake.E_FAIL)
        cf.Run()
        with session.holding():
            backend.lookup("operation", "R-101 Bed 1").TubeLengthValue = 0.0
        with pytest.raises(fake.FakeComError):
            spec.CurrentValue  # P11:57: the recovery's current raised E_FAIL
        purity = cf.Specifications.Item("Benzene Purity")
        assert purity.CurrentValue == fake.PURITY_GOAL  # P11:57 read 0.99499999

    def test_a_release_that_returns_before_quiescence(self):
        # P10:62: the call 6 ms, quiescence 7.9 s (registry solver.CanSolve.put.5).
        backend, session = opened(regions=(box("incomplete_kinetics"),))
        session.hold()
        start = backend.clock.now
        session.release()
        assert backend.clock.now - start == pytest.approx(0.006)
        solver = session.case.Solver
        assert solver.IsSolving is True
        assert gate_label(backend, session) == "timeout"  # gate._judge, solver_idle
        flow = backend.lookup("stream", "Toluene").MolarFlow
        first = flow.GetValue("kgmole/h")
        backend.clock.sleep(1.0)
        assert flow.GetValue("kgmole/h") != first  # two snapshots differ
        backend.clock.sleep(7.9)
        assert solver.IsSolving is False


# -- determinism and the call record (points 9 and 11) ---------------------------------------


def conversions(seed: int, n: int = 3) -> list[float]:
    backend, session = opened(seed=seed)
    out = []
    for value in (630.0, 625.0, 630.0)[:n]:
        with session.holding():
            backend.lookup("stream", "Heated Feed").Temperature.SetValue(value, "C")
        out.append(backend.state.conversion)
    return out


class TestDeterminism:
    def test_the_same_seed_and_calls_give_the_same_answers(self):
        assert conversions(7) == conversions(7)

    def test_another_seed_moves_the_draws_and_the_placed_regions(self):
        assert conversions(7) != conversions(8)
        kinds = ("column_cap",)
        assert fake.place_regions(1, kinds) != fake.place_regions(2, kinds)
        assert fake.place_regions(1, kinds) == fake.place_regions(1, kinds)

    def test_re_solves_at_one_point_differ_within_the_band(self):
        first, _, again = conversions(3)
        band = fake.CONVERSION_BANDS[1.0]  # P11:51 at sensitivity 1
        assert first != again
        assert abs(first - again) <= 2 * band

    def test_the_balance_stays_closed_under_the_perturbation(self):
        for seed in range(5):
            backend, session = opened(seed=seed)
            with session.holding():
                backend.lookup("stream", "Heated Feed").Temperature.SetValue(630.0, "C")
            assert gate_label(backend, session) is None


class TestCallRecord:
    def test_solves_and_writes_are_counted(self):
        backend, session = opened()
        for value in (630.0, 631.0):
            with session.holding():
                backend.lookup("stream", "Heated Feed").Temperature.SetValue(value, "C")
        assert len(backend.solves()) == 2 and len(backend.writes()) == 2
        assert all(c.pid == backend.pid for c in backend.solves())


# -- the eight blocking points of session G's review (h_fake_backend_handback.md) -------------


class TestReviewBlockingPoints:
    """Each test failed on session G's backend and passes on the fix."""

    def column(self, backend):
        cf = backend.lookup("column_flowsheet", fake.COLUMN)
        return cf, cf.Operations.Item("Main Tower")

    def known(self, backend, name: str) -> bool:
        return backend.lookup("stream", name).MolarFlow.IsKnown

    # 1 (A1): a decrease leaves every product unknown (tray_section.NumberOfTrays.put.3)
    def test_a_stage_decrease_leaves_every_product_unknown_until_run(self):
        backend, _ = opened()
        cf, trays = resized_to_29(backend)
        trays.NumberOfTrays = 27
        assert cf.CfsConverged is True  # column_flowsheet.CfsConverged.get.2
        assert not self.known(backend, "Benzene Product")
        assert not self.known(backend, "Column Bottoms")
        cf.Run()
        assert self.known(backend, "Benzene Product")
        assert self.known(backend, "Column Bottoms")

    # 2 (A2): Reset clears the solution (column_flowsheet.Reset.call)
    def test_reset_clears_the_solution_until_run(self):
        backend, session = opened()
        cf, _ = self.column(backend)
        cf.Reset()
        assert cf.CfsConverged is False
        assert not self.known(backend, "Benzene Product")
        assert gate_label(backend, session) == "column_unconverged"
        cf.Run()
        assert cf.CfsConverged is True and self.known(backend, "Benzene Product")
        assert gate_label(backend, session) is None

    def test_reset_cures_nothing_inside_a_region(self):
        backend, session = opened(regions=(box("column_cap"),))
        cf, _ = self.column(backend)
        cf.MaximumIterations = 1000
        with session.holding():
            backend.lookup("stream", "Heated Feed").Temperature.SetValue(630.0, "C")
        cf.Reset()
        cf.Run()
        assert cf.CfsConverged is False  # orch_decisions point 10: no rung cures

    # 3 (A3): cf.Run() on a capped column takes the cap time; a zero length splits
    @pytest.mark.parametrize(
        ("cap", "release_s", "run_s"),
        [(10000, 39.791, 39.335), (1000, 3.587, 3.98)],  # P11:52, P11:54
    )
    def test_a_capped_column_takes_its_times(self, cap, release_s, run_s):
        backend, session = opened(regions=(box("column_cap"),))
        cf, _ = self.column(backend)
        cf.MaximumIterations = cap
        session.hold()
        start = backend.clock.now
        session.release()
        assert backend.clock.now - start == pytest.approx(release_s)
        start = backend.clock.now
        cf.Run()
        assert backend.clock.now - start == pytest.approx(run_s)

    def test_a_deadline_fires_on_a_capped_run(self):
        backend, session = opened(regions=(box("column_cap"),))
        with session.holding():
            backend.lookup("stream", "Heated Feed").Temperature.SetValue(630.0, "C")
        cf, _ = self.column(backend)
        with pytest.raises(SessionTimeout) as caught:
            with session.deadline(30.0):
                cf.Run()  # 39.335 s at the saved cap of 10,000 (P11:52)
        assert gate.com_codes(caught.value.__cause__) == (fake.RPC_S_CALL_FAILED, None)

    def test_a_zero_length_point_takes_release_and_run_times(self):
        backend, session = opened()
        cf, _ = self.column(backend)
        session.hold()
        backend.lookup("operation", "R-101 Bed 1").TubeLengthValue = 0.0
        start = backend.clock.now
        session.release()
        assert backend.clock.now - start == pytest.approx(0.010)  # CanSolve.put.3
        start = backend.clock.now
        cf.Run()
        assert backend.clock.now - start == pytest.approx(0.007)  # Run.call.6
        assert cf.CfsConverged is False

    # 4 (A6): inputs no probe records are refused, not solved healthy
    @pytest.mark.parametrize(
        "write",
        [
            lambda b, cf: setattr(
                cf.Specifications.Item("Benzene Recovery"), "GoalValue", 1.5
            ),
            lambda b, cf: cf.Operations.Item("Main Tower").TopStagePressure.SetValue(
                -50.0, "kPa"
            ),
            lambda b, cf: setattr(
                b.lookup("operation", "Tee from V-102 (overhead)"),
                "SplitsValue",
                (1.2, -0.2),
            ),
            lambda b, cf: b.lookup("stream", "Hydrogen").MolarFlow.SetValue(
                -10.0, "kgmole/h"
            ),
            lambda b, cf: setattr(cf.Operations.Item("Main Tower"), "NumberOfTrays", 0),
        ],
        ids=["goal_1.5", "top_-50kPa", "splits_out_of_0_1", "h2_negative", "0_trays"],
    )
    def test_inputs_no_probe_records_are_refused(self, write):
        backend, _ = opened()
        cf, _ = self.column(backend)
        with pytest.raises(fake.UnrecordedInput):
            write(backend, cf)
        assert not gate.is_com_error(fake.UnrecordedInput("x"))

    def test_a_purge_of_zero_gives_max_iterations(self):
        backend, session = opened()  # P3:8 (facts section 9), applied to cs4's RCY-1
        tee = backend.lookup("operation", "Tee from V-102 (overhead)")
        with session.holding():
            tee.SplitsValue = (1.0, 0.0)
        assert backend.lookup("recycle", "RCY-1").RecycleConvergence == 3
        assert gate_label(backend, session) == "recycle_unconverged"

    # 5 (A7, B4): the heater, its negative duty and its refused DutyValue put
    def test_a_heater_outlet_below_its_inlet_solves_to_a_negative_duty(self):
        backend, session = opened()
        heater = backend.lookup("operation", "H-101 Feed Heater")
        assert heater.DutyValue > 0
        with session.holding():
            backend.lookup("stream", "Heated Feed").Temperature.SetValue(
                fake.HEATER_INLET_C["H-101 Feed Heater"] - 50.0, "C"
            )
        assert heater.DutyValue < 0  # P1:21: -36 kW, no warning
        duty = backend.lookup("energy_stream", "Q-H-101").HeatFlow
        assert duty.IsKnown and duty.GetValue("kW") == heater.DutyValue
        assert gate_label(backend, session) is None  # every value known

    def test_a_heater_duty_write_is_refused(self):
        backend, _ = opened()
        heater = backend.lookup("operation", "H-101 Feed Heater")
        with pytest.raises(fake.UnverifiedMember, match="tlb"):
            heater.DutyValue = 1000.0  # heater.DutyValue.put: tlb

    # 6 (A8): a stale handle after a restart reaches nothing in the new process
    def test_stale_handles_after_a_restart_reach_nothing(self):
        backend, session = opened(post_kill="unavailable")
        app = session.app
        cf = backend.lookup("column_flowsheet", fake.COLUMN)
        session.restart()
        for stale in (
            lambda: cf.Operations,
            lambda: cf.Specifications,
            lambda: cf.MaterialStreams,
        ):
            with pytest.raises(fake.FakeComError):
                stale()
        with pytest.raises(fake.FakeComError):
            app.Visible = True
        fresh = backend.lookup("column_flowsheet", fake.COLUMN)
        assert fresh.Operations.Item("Main Tower").NumberOfTrays == 25

    # 7 (A9): the record names the object, and reads are recorded when asked
    def test_the_record_names_the_object_and_its_kind(self):
        backend, session = opened()
        with session.holding():
            backend.lookup("stream", "Heated Feed").Temperature.SetValue(630.0, "C")
        (write,) = backend.writes()
        assert (write.object, write.object_kind, write.member) == (
            "Heated Feed",
            "material_stream",
            "Temperature.SetValue",
        )

    def test_reads_are_recorded_only_when_asked(self):
        backend, _ = opened()
        flow = backend.lookup("stream", "Toluene").MolarFlow
        flow.GetValue("kgmole/h")
        assert [c for c in backend.calls if c.kind == "read"] == []
        backend.record_reads = True
        value = flow.GetValue("kgmole/h")
        (read,) = [c for c in backend.calls if c.kind == "read"]
        assert (read.object, read.member, read.value) == (
            "Toluene",
            "MolarFlow.GetValue",
            value,
        )

    # 8 (A10, B7): close under the post-kill forms; open and Close fail when killed
    @pytest.mark.parametrize("form", fake.POST_KILL_FORMS)
    def test_close_after_a_kill_under_each_form(self, form):
        backend, session = opened(post_kill=form)
        backend.table.kill(backend.pid, backend.table.processes[backend.pid].started)
        expected = fake.FakeComError if form == "unavailable" else AttributeError
        with pytest.raises(expected) as caught:
            session.close()
        if expected is AttributeError:  # Close never used: P14:18 "Open.Close"
            assert str(caught.value) == "Open.Close"
        assert session.case is not None  # session.close() keeps the dead case (A2)

    def test_a_kill_during_close_fails_the_pending_call(self):
        _, session = opened()
        with pytest.raises(SessionTimeout) as caught:
            with session.deadline(0.01):  # Close takes 0.05 s (a fixture)
                session.close()
        assert gate.com_codes(caught.value.__cause__) == (fake.RPC_S_CALL_FAILED, None)

    def test_a_reopen_outlasting_its_deadline_fails_the_pending_open(self):
        backend = fake.FakeHysys()
        backend.add_case(BASE)
        session = backend.session(open_timeout_s=5.0)  # a first open takes 8.6 s (P13)
        session.start()
        session.open(BASE)
        with pytest.raises(SessionTimeout) as caught:
            session.restart()
        assert gate.com_codes(caught.value.__cause__) == (fake.RPC_S_CALL_FAILED, None)


# -- the non-blocking points of the review (h_fake_backend_handback.md) -------------------


class TestNonBlockingPoints:
    def tray_section(self, backend):
        cf = backend.lookup("column_flowsheet", fake.COLUMN)
        return cf, cf.Operations.Item("Main Tower")

    # the energy streams (A12) and the duties after a failed unit (A14)
    def test_every_energy_stream_reads_known_at_a_healthy_point(self):
        backend, _ = opened()
        units = {"Q-P-101AB", "Q-E-101", "Q-H-101", "Q-C-101AB", "Q-E-102", "Q-E-103"}
        assert units | {"Q-E-105"} <= set(fake.ENERGY_STREAMS)  # D0's handle table
        for name in fake.ENERGY_STREAMS:
            duty = backend.lookup("energy_stream", name).HeatFlow
            assert duty.IsKnown and duty.GetValue("kW") > 0

    def test_the_duties_after_a_failed_unit_read_unknown(self):
        backend, session = opened()
        with session.holding():
            backend.lookup("operation", "R-101 Bed 1").TubeLengthValue = 0.0
        unknown = {
            name
            for name in fake.ENERGY_STREAMS
            if not backend.lookup("energy_stream", name).HeatFlow.IsKnown
        }
        assert unknown == {"Q-E-102", "Q-E-103", "Q-E-105", "Q-Condenser", "Q-Reboiler"}
        heater = backend.lookup("operation", "E-103 Tower Feed Heater")
        assert heater.DutyValue == fake.UNKNOWN  # a *Value member reads the sentinel

    # the sensitivities (A12) and the recycles' maximum
    def test_the_six_sensitivities_read_back_and_five_need_the_hold(self):
        backend, session = opened()
        rcy = backend.lookup("recycle", "RCY-2")
        for s in fake.SENSITIVITIES:
            assert getattr(rcy, f"{s}SensitivityValue") == 1.0  # the base (P14:16)
        with pytest.raises(fake.UnverifiedMember, match="only under the hold"):
            rcy.CompSensitivityValue = 10.0  # recycle.CompSensitivityValue.put
        rcy.FlowSensitivityValue = 10.0  # recycle.FlowSensitivityValue.put (P5)
        with session.holding():
            for s in fake.SENSITIVITIES:
                setattr(rcy, f"{s}SensitivityValue", 10.0)
            rcy.MaximumIterationsValue = 20  # P15
        assert rcy.VapFracSensitivityValue == 10.0 and rcy.MaximumIterationsValue == 20
        assert backend._band() == fake.CONVERSION_BANDS[10.0]
        written = [
            c for c in backend.calls if c.kind == "setting" and c.object == "RCY-2"
        ]
        assert len(written) == 8  # recorded for row B8's write-back
        with pytest.raises(fake.UnrecordedInput):
            rcy.FlowSensitivityValue = 0.0

    def test_a_recycle_at_its_maximum_takes_longer_at_a_higher_maximum(self):
        times = []
        for maximum in (100, 20):
            region = box("recycle_max_iterations", recycle="RCY-2")
            backend, session = opened(regions=(region,))
            rcy = backend.lookup("recycle", "RCY-2")
            session.hold()
            rcy.MaximumIterationsValue = maximum
            start = backend.clock.now
            session.release()
            times.append(backend.clock.now - start)
            assert rcy.RecycleConvergence == 3
        assert times[0] > times[1]  # P3:8's time per iteration, a fixture on cs4

    # the session's waits and the process table (B6, B8, B9, B12)
    def test_a_poll_of_zero_does_not_freeze_the_clock(self):
        backend = fake.FakeHysys()
        backend.add_case(BASE)
        session = backend.session(poll_s=0.0)
        session.start()
        session.open(BASE)
        session.quit()  # waits on the virtual clock for the PID to leave (about 5 s)
        assert session.own_pid is None and backend.table.killed == []

    def test_a_quit_that_never_frees_its_pid_is_killed_by_the_session(self):
        backend, session = opened(quit_frees=False)
        pid = backend.pid
        session.quit()
        assert backend.table.killed == [pid]  # after quit_wait_s

    def test_a_start_timeout_leaves_the_unverified_process_running(self):
        backend = fake.FakeHysys()
        events = []
        session = backend.session(
            start_timeout_s=30.0,  # the fake's dispatch returns after 77 s
            log=lambda event, record: events.append((event, record)),
        )
        with pytest.raises(SessionTimeout):
            session.start()

        (timeout,) = [record for event, record in events if event == "start_timeout"]
        assert timeout["seconds"] == timeout["elapsed_s"] == 30.0
        assert timeout["pid"] is None and timeout["killed"] is False
        event, failure = events[-1]
        assert event == "start_failed" and failure["start_timeout"] == timeout
        assert failure["pid"] is None and failure["quit"] is None
        assert failure["killed"] is False
        assert session.own_pid is None and session.own_started is None
        assert backend.alive and backend.pid in backend.table.listed()
        assert backend.table.killed == []

    def test_the_clock_never_moves_back(self):
        clock = fake.VirtualClock()
        clock.timer(1.0, lambda: clock.advance(5.0)).start()
        clock.advance(2.0)
        assert clock.now == 6.0

    def test_a_stall_whose_alarm_kills_nothing_stalls_on(self):
        backend, session = opened()
        backend.clock.timer(1.0, lambda: None).start()  # an alarm that kills nothing
        backend.stall = "solver.CanSolve"
        with pytest.raises(fake.Stalled):
            session.release()
        assert backend.alive

    def test_the_kill_of_a_pid_with_another_start_time_reports_it_gone(self):
        backend, _ = opened()
        assert backend.table.kill(backend.pid, 1) is True  # WindowsProcessTable.kill
        assert backend.table.killed == [] and backend.alive

    # strict members (B10, B11, A15) and stale handles
    def test_an_unknown_member_after_a_kill_stays_a_lookup_failure(self):
        backend, _ = opened()  # the cache form
        stream = backend.lookup("stream", "Toluene")
        with pytest.raises(AttributeError):
            stream.NoSuchMember
        backend.table.kill(backend.pid, backend.table.processes[backend.pid].started)
        with pytest.raises(AttributeError):  # never found, so never cached
            stream.NoSuchMember

    def test_a_name_a_collection_does_not_hold_is_refused(self):
        backend, _ = opened()
        cf = backend.lookup("column_flowsheet", fake.COLUMN)
        with pytest.raises(fake.UnverifiedMember, match="no such name"):
            cf.Specifications.Item("No Such Spec")

    def test_a_specified_value_the_fake_does_not_model_is_refused(self):
        backend, _ = opened()
        for write in (
            lambda: backend.lookup("stream", "Toluene").MolarFlow.SetValue(
                120.0, "kgmole/h"
            ),
            # Column Feed's temperature is specified (P13), and not modelled
            lambda: backend.lookup("stream", "Column Feed").Temperature.SetValue(
                90.0, "C"
            ),
        ):
            with pytest.raises(fake.UnverifiedMember, match="does not model"):
                write()

    def test_a_handle_of_a_closed_case_is_refused(self):
        backend, session = opened()
        stream = backend.lookup("stream", "Heated Feed")
        solver = session.case.Solver
        session.open(BASE)  # closes the case and opens it again in one process
        with pytest.raises(fake.UnverifiedMember, match="closed or reopened"):
            stream.Temperature
        with pytest.raises(fake.UnverifiedMember, match="closed or reopened"):
            solver.CanSolve = False
        assert backend.lookup("stream", "Heated Feed").Temperature.IsKnown

    def test_run_and_reset_under_the_hold_are_refused(self):
        backend, session = opened()
        cf, _ = self.tray_section(backend)
        session.hold()
        for call in (cf.Run, cf.Reset):
            with pytest.raises(fake.UnverifiedMember, match="under the hold"):
                call()

    # saves (A16), the feed's move and an inverted pressure profile
    def test_a_save_keeps_the_lengths_and_a_held_save_after_writes_is_lost(
        self, tmp_path
    ):
        backend, session = opened()
        with session.holding():
            backend.lookup("operation", "R-101 Bed 1").TubeLengthValue = 12.0
        target = tmp_path / "point.hsc"  # a key only: the fake writes no file
        session.save_as(target)
        session.open(target)
        assert backend.lookup("operation", "R-101 Bed 1").TubeLengthValue == 12.0
        held = tmp_path / "held.hsc"
        session.hold()
        backend.lookup("stream", "Heated Feed").Temperature.SetValue(630.0, "C")
        session.case.SaveAs(str(held))  # past the session's own refusal
        assert fake._key(held) not in backend.files  # SaveAs.call.4: no file
        assert not target.exists() and not held.exists()

    def test_a_resize_moves_the_feed_in_proportion(self):
        backend, _ = opened()
        _, trays = resized_to_29(backend)
        stages = [backend.feed_stage]
        for count in (27, 25):
            trays.NumberOfTrays = count
            stages.append(backend.feed_stage)
        assert stages == [14, 13, 12]  # P13: the feed on 14, 13 and 12

    def test_a_top_pressure_above_the_bottom_is_marked_synthetic(self):
        backend, session = opened()
        _, trays = self.tray_section(backend)
        with session.holding():
            trays.TopStagePressure.SetValue(300.0, "kPa")  # the bottom: 256 kPa
        assert "pressure_inverted" in backend.state.synthetic

    # the second-review points of session H's own review (section 4 of the hand-back)
    def test_a_busy_poll_reaches_the_deadline_and_its_snapshots_differ(self):
        backend, session = opened(regions=(box("incomplete_kinetics"),))
        session.hold()
        flow = backend.lookup("stream", "Toluene").MolarFlow
        with pytest.raises(SessionTimeout):
            with session.deadline(5.0):
                session.release()
                first = flow.GetValue("kgmole/h")
                assert flow.GetValue("kgmole/h") != first  # reads cost time (a fixture)
                while session.case.Solver.IsSolving:  # no sleep: still reaches 5 s
                    pass

    def test_lookup_without_an_open_case_is_refused(self):
        backend, session = opened()
        session.close()
        with pytest.raises(LookupError, match="no case is open"):
            backend.lookup("stream", "Benzene")
        with pytest.raises(fake.UnverifiedMember):
            session.open("C:/fake/not_held.hsc")
        with pytest.raises(LookupError, match="no case is open"):
            backend.lookup("stream", "Benzene")

    def test_an_opened_case_inside_a_region_reads_failed(self):
        backend, session = opened(regions=(box("column_cap"),))
        assert gate_label(backend, session) == "column_unconverged"  # as opened
        session.restart()  # the same x after the reopen: the same label
        assert gate_label(backend, session) == "column_unconverged"

    def test_a_region_naming_no_variable_is_refused(self):
        with pytest.raises(ValueError, match="R101_Vol1"):
            fake.FakeHysys(regions=(fake.Region("column_cap", {"R101_Vol1": (0, 1)}),))


# -- the review of session H's changes: confirmed points and surviving mutants ------------


def kill(backend) -> None:
    backend.table.kill(backend.pid, backend.table.processes[backend.pid].started)


def recycle_codes(backend) -> set[int]:
    return {backend.lookup("recycle", r).RecycleConvergence for r in fake.RECYCLES}


class TestReviewOfTheFixes:
    # R1.1, R2.1: a case reopens with the solution it was saved with (CfsConverged.get.3)
    def test_a_saved_failing_point_reopens_failing(self, tmp_path):
        backend, session = opened()
        backend.lookup("column_flowsheet", fake.COLUMN).Reset()
        session.save_as(tmp_path / "reset.hsc")
        with session.holding():
            backend.lookup("operation", "R-101 Bed 1").TubeLengthValue = 0.0
        session.save_as(tmp_path / "zero.hsc")
        session.open(tmp_path / "zero.hsc")
        assert gate_label(backend, session) == "sentinel"
        session.open(tmp_path / "reset.hsc")
        assert backend.lookup("column_flowsheet", fake.COLUMN).CfsConverged is False

    def test_a_reopen_reads_the_stored_solution_without_a_new_solve(self, tmp_path):
        # the second review's point A: CfsConverged.get.3, "without a new solve"
        backend, session = opened()
        cf = backend.lookup("column_flowsheet", fake.COLUMN)
        cf.MaximumIterations = 4
        cf.Run()  # stops at the cap of 4: unconverged
        cf.MaximumIterations = 10000  # a setting with the solver running: no solve
        saved = backend.state.conversion
        session.save_as(tmp_path / "stale.hsc")
        session.open(tmp_path / "stale.hsc")
        assert backend.lookup("column_flowsheet", fake.COLUMN).CfsConverged is False
        assert backend.state.conversion == saved
        assert gate_label(backend, session) == "column_unconverged"

    def test_a_saved_increase_reopens_with_its_bottom_pressure_erased(self, tmp_path):
        backend, session = opened()
        cf = backend.lookup("column_flowsheet", fake.COLUMN)
        cf.Operations.Item("Main Tower").NumberOfTrays = 30
        session.save_as(tmp_path / "up.hsc")
        session.open(tmp_path / "up.hsc")
        cf = backend.lookup("column_flowsheet", fake.COLUMN)
        assert not cf.Operations.Item("Main Tower").BottomStagePressure.IsKnown
        assert not backend.lookup("stream", "Column Bottoms").MolarFlow.IsKnown

    # R1.2: a cap or a maximum below the iterations cs4 needs stops the unit there
    def test_a_cap_below_the_need_leaves_the_column_unconverged(self):
        backend, session = opened()
        backend.lookup("column_flowsheet", fake.COLUMN).MaximumIterations = 4
        with session.holding():
            backend.lookup("stream", "Heated Feed").Temperature.SetValue(630.0, "C")
        assert gate_label(backend, session) == "column_unconverged"

    def test_a_maximum_below_the_need_runs_the_recycle_to_it(self):
        backend, session = opened()
        rcy = backend.lookup("recycle", "RCY-1")
        with session.holding():
            rcy.MaximumIterationsValue = 4
        assert rcy.RecycleConvergence == 3
        assert backend.lookup("recycle", "RCY-2").RecycleConvergence == 1

    # R1.4 and the mutants M10, M11, M21: values outside DOMAINS are refused
    @pytest.mark.parametrize(
        "write",
        [
            lambda b: setattr(
                b.lookup("operation", "Tee from V-102 (overhead)"),
                "SplitsValue",
                (1 - 1e-9, 1e-9),
            ),
            lambda b: setattr(
                b.lookup("column_flowsheet", fake.COLUMN).Operations.Item("Main Tower"),
                "NumberOfTrays",
                24,
            ),
            lambda b: setattr(
                b.lookup("column_flowsheet", fake.COLUMN).Operations.Item("Main Tower"),
                "NumberOfTrays",
                27.0,
            ),
            lambda b: b.lookup("stream", "Hydrogen").MolarFlow.SetValue(
                50.0, "kgmole/h"
            ),
            lambda b: b.lookup("stream", "Heated Feed").Temperature.SetValue(
                float("nan"), "C"
            ),
            lambda b: setattr(
                b.lookup("recycle", "RCY-1"), "FlowSensitivityValue", 20.0
            ),
        ],
        ids=["purge_1e-9", "24_trays", "27.0_trays", "h2_50", "nan", "sensitivity_20"],
    )
    def test_more_inputs_no_probe_records_are_refused(self, write):
        backend, _ = opened()
        with pytest.raises(fake.UnrecordedInput):
            write(backend)

    def test_a_write_in_another_unit_is_refused(self):
        backend, _ = opened()
        with pytest.raises(fake.UnverifiedMember, match="only 'C'"):
            backend.lookup("stream", "Heated Feed").Temperature.SetValue(900.0, "K")

    # R2.2: a Run at a failing point ends the reset; the point then gives its label
    def test_a_run_at_the_cap_ends_a_reset(self):
        region = fake.Region("column_cap", {"R101_V1": (0.35, 0.45)})
        backend, session = opened(regions=(region,))
        cf = backend.lookup("column_flowsheet", fake.COLUMN)
        cf.MaximumIterations = 1000
        cf.Reset()
        cf.Run()  # runs to the cap: the column ran
        spec = cf.Specifications.Item("Benzene Recovery")
        assert spec.CurrentValue < spec.GoalValue  # P11:54, no E_FAIL
        with session.holding():
            backend.lookup("operation", "R-101 Bed 1").TubeLengthValue = 15.0
        assert gate_label(backend, session) is None  # out of the box: healthy

    # R1.5: with R-101's products unknown, cs4 reads as P11:57
    def test_incomplete_kinetics_reads_as_p11_57_downstream(self):
        backend, session = opened(regions=(box("incomplete_kinetics"),))
        with session.holding():
            backend.lookup("stream", "Heated Feed").Temperature.SetValue(630.0, "C")
        cf = backend.lookup("column_flowsheet", fake.COLUMN)
        assert cf.CfsConverged is False and recycle_codes(backend) == {0}
        with pytest.raises(fake.FakeComError):
            cf.Specifications.Item("Benzene Recovery").CurrentValue

    # R1.7: a cooler outlet above its inlet, inside one hold or through the inlet
    def test_a_cooler_outlet_above_its_inlet_is_refused_or_marked(self):
        backend, session = opened()
        session.hold()
        backend.lookup("stream", "Heated Feed").Temperature.SetValue(300.0, "C")
        outlet = backend.lookup("stream", "Cooled Reactor Effluent").Temperature
        with pytest.raises(fake.UnrecordedInput, match="cooler"):
            outlet.SetValue(400.0, "C")
        session.release()
        backend.lookup("stream", "Heated Feed").Temperature.SetValue(10.0, "C")
        assert "cooler_above_inlet" in backend.state.synthetic

    # R1.8: a collection's members are its parent's in the registry; Item names its child
    def test_simulation_cases_add_is_refused_as_unserved(self):
        _, session = opened()
        with pytest.raises(fake.UnverifiedMember, match="SimulationCases.Add"):
            session.app.SimulationCases.Add

    def test_an_item_child_is_named_item_after_a_kill(self):
        backend, _ = opened(post_kill="lookup")
        cf = backend.lookup("column_flowsheet", fake.COLUMN)
        trays = cf.Operations.Item("Main Tower")
        kill(backend)
        with pytest.raises(AttributeError, match=r"^Item\.NumberOfTrays$"):
            trays.NumberOfTrays  # P1:36's form, "Item.Pressure"

    # R2.3: a call killed by a deadline fails at the kill, not at its modelled end
    def test_a_killed_call_fails_at_the_kill(self):
        backend, session = opened(regions=(box("column_cap"),))
        session.hold()
        start = backend.clock.now
        with pytest.raises(SessionTimeout):
            with session.deadline(30.0):
                session.release()  # modelled 39.791 s
        assert backend.clock.now - start == pytest.approx(30.0, abs=0.05)

    # R2.4 and M08, M22: the record's order, its values and its kinds
    def test_the_record_of_a_run_a_resize_and_a_converted_write(self):
        backend, session = opened()
        cf = backend.lookup("column_flowsheet", fake.COLUMN)
        before = len(backend.solves())
        cf.Run()
        assert len(backend.solves()) == before + 1
        assert backend.solves()[-1].t == backend.clock.now  # recorded after its time
        cf.Operations.Item("Main Tower").NumberOfTrays = 30
        assert len(backend.solves()) == before + 2  # the resize re-solves (P13)
        with session.holding():
            backend.lookup("stream", "Hydrogen").MolarFlow.SetValue(326.1, "kgmole/h")
        assert backend.writes()[-1].value == 326.1  # the value written, in its unit
        backend.record_reads = True
        backend.lookup("stream", "Toluene").MolarFlow.IsKnown
        assert backend.calls[-1].object_kind == "material_stream"

    # R2.5: reads under the hold
    def test_a_held_goal_moves_only_the_goal_at_the_cap(self):
        backend, session = opened(regions=(box("column_cap"),))
        cf = backend.lookup("column_flowsheet", fake.COLUMN)
        spec = cf.Specifications.Item("Benzene Recovery")
        current = spec.CurrentValue
        session.hold()
        spec.GoalValue = 0.96
        assert spec.GoalValue == 0.96 and spec.CurrentValue == current

    def test_a_held_specified_temperature_reads_back_on_an_unknown_stream(self):
        backend, session = opened()
        with session.holding():
            backend.lookup("operation", "R-101 Bed 1").TubeLengthValue = 0.0
        session.hold()
        outlet = backend.lookup("stream", "Cooled Reactor Effluent").Temperature
        outlet.SetValue(45.0, "C")
        assert outlet.IsKnown and outlet.GetValue("C") == 45.0  # P10:53

    # R2.6: a held save after any write or setting stores nothing (SaveAs.call.4)
    @pytest.mark.parametrize("which", ["bottom_pressure", "recycle_setting"])
    def test_a_held_save_after_any_write_is_lost(self, tmp_path, which):
        backend, session = opened()
        session.hold()
        if which == "bottom_pressure":
            cf = backend.lookup("column_flowsheet", fake.COLUMN)
            cf.Operations.Item("Main Tower").BottomStagePressure.SetValue(270.0, "kPa")
        else:
            backend.lookup("recycle", "RCY-1").MaximumIterationsValue = 20
        session.case.SaveAs(str(tmp_path / "held.hsc"))
        assert fake._key(tmp_path / "held.hsc") not in backend.files

    # R2.7: regions combine
    def test_two_recycle_regions_and_a_purge_of_zero_combine(self):
        both = (
            box("recycle_max_iterations", recycle="RCY-1"),
            box("recycle_max_iterations", recycle="RCY-2"),
        )
        backend, _ = opened(regions=both)
        assert recycle_codes(backend) == {3}
        rcy2 = box("recycle_max_iterations", recycle="RCY-2")
        backend, session = opened(regions=(rcy2,))
        tee = backend.lookup("operation", "Tee from V-102 (overhead)")
        with session.holding():
            tee.SplitsValue = (1.0, 0.0)
        assert recycle_codes(backend) == {3}

    def test_the_cap_and_a_zero_length_give_the_zero_lengths_record(self):
        backend, session = opened(regions=(box("column_cap"),))
        session.hold()
        backend.lookup("operation", "R-101 Bed 1").TubeLengthValue = 0.0
        start = backend.clock.now
        session.release()
        assert backend.clock.now - start == pytest.approx(0.010)  # not the cap time
        assert gate_label(backend, session) == "sentinel"

    # R2.8 and M12 to M17: the path term, the band, the times and the hold
    def test_the_path_term_follows_the_last_move(self):
        results = []
        for factor in (1.5, 0.5):  # from above, then from below, back to the base
            backend, session = opened(seed=4)
            bed = backend.lookup("operation", "R-101 Bed 1")
            for length in (10.0 * factor, 10.0):
                with session.holding():
                    bed.TubeLengthValue = length
            results.append(backend.state.conversion)
            nominal = backend._nominal_conversion()
        above, below = results
        assert above >= nominal >= below and above != below

    def test_re_solves_without_a_move_stay_within_one_band(self):
        first, _, again = conversions(3)
        assert abs(first - again) <= fake.CONVERSION_BANDS[1.0]

    def test_the_modelled_times_of_a_release_a_reopen_and_a_restart(self):
        backend, session = opened()
        session.hold()
        start = backend.clock.now
        session.release()
        assert backend.clock.now - start == pytest.approx(fake.TIMES_S["warm_solve"])
        start = backend.clock.now
        session.open(BASE)  # a close and the second open in one process
        expected = fake.TIMES_S["close"] + fake.TIMES_S["first_open"]
        expected += fake.TIMES_S["reopen_step"]
        assert backend.clock.now - start == pytest.approx(expected)
        session.restart()
        assert backend.opens_in_process == 1  # a new process opens first again

    def test_a_reopen_ends_the_hold(self):
        backend, session = opened()
        session.hold()
        session.open(BASE)
        backend.lookup("stream", "Heated Feed").Temperature.SetValue(630.0, "C")
        assert backend.x["H101_Tout"] == 630.0  # solved at once: no hold survived

    def test_a_deadline_never_kills_a_foreign_hysys(self):
        backend, session = opened()
        foreign = 50000
        backend.table.processes[foreign] = fake.Entry(12, 1)  # appeared after the start
        session.hold()
        backend.stall = "solver.CanSolve"
        with pytest.raises(SessionTimeout):
            with session.deadline(10.0):
                session.release()
        assert foreign not in backend.table.killed
        assert backend.table.processes[foreign].threads == 12

    # M03, M04, M24, M25, M29, M37, M38, M50: every handle meets the post-kill form
    def test_every_kind_of_handle_meets_the_post_kill_form(self):
        backend, session = opened(post_kill="unavailable")
        app = session.app
        cf = backend.lookup("column_flowsheet", fake.COLUMN)
        items = cf.Operations
        copy = cf.MaterialStreams.Item("Benzene Product")
        rcy = backend.lookup("recycle", "RCY-1")
        stream = backend.lookup("stream", "Toluene")
        kill(backend)
        for call in (
            lambda: app.Quit(),
            lambda: app.SimulationCases,
            lambda: rcy.MaximumIterationsValue,
            lambda: items.Item("Main Tower"),
            lambda: copy.Temperature,
            lambda: stream.ComponentMolarFlowValue,
            lambda: cf.CfsConverged,
        ):
            with pytest.raises(fake.FakeComError):
                call()

    def test_old_handles_after_a_quit_reach_nothing(self):
        backend, session = opened(post_kill="unavailable")
        stream = backend.lookup("stream", "Toluene")
        session.quit()
        with pytest.raises(fake.FakeComError):
            stream.MolarFlow

    # M09, M19, M20, M28
    def test_an_increase_needs_the_top_pressure_too(self):
        backend, _ = opened()
        cf = backend.lookup("column_flowsheet", fake.COLUMN)
        trays = cf.Operations.Item("Main Tower")
        trays.NumberOfTrays = 30
        trays.BottomStagePressure.SetValue(256.0, "kPa")
        cf.Run()
        assert not backend.lookup("stream", "Column Bottoms").MolarFlow.IsKnown

    def test_a_reset_leaves_rcy2_unconverged_and_a_held_length_the_state(self):
        backend, session = opened()
        backend.lookup("column_flowsheet", fake.COLUMN).Reset()
        assert backend.lookup("recycle", "RCY-2").RecycleConvergence == 0  # P11:52
        session.hold()
        backend.lookup("operation", "R-101 Bed 2").TubeLengthValue = 7.5
        assert backend.x["R101_V2"] == 11.19  # the state is the old one until release

    def test_a_refused_setting_keeps_the_old_value(self):
        backend, _ = opened()
        rcy = backend.lookup("recycle", "RCY-1")
        with pytest.raises(fake.UnrecordedInput):
            rcy.FlowSensitivityValue = 0.0
        assert rcy.FlowSensitivityValue == 1.0
