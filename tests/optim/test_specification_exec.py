"""Tests of D1's COM side, ``sketch2sim/optim/specification_exec.py``, on the stand-in of
D0's completed cs4 case (``standin_completed_case.py``; orch_decisions_f2_d1.md).

Every ``HysysSession`` here gets the stand-in's process table and dispatch; the guard of
the stand-in module makes the real ones refuse in every test. Files are written only
under ``tmp_path``.
"""

from __future__ import annotations

import dataclasses
import importlib.util
import json
import math

import pytest

from sketch2sim.optim import gate
from sketch2sim.optim import spec_manifest as sm
from sketch2sim.optim import specification as sp
from sketch2sim.optim import specification_exec as sx
from sketch2sim.optim.design_basis import load_design_basis
from sketch2sim.optim.hysys import HysysSession
from sketch2sim.optim.hysys.com_facts import load_registry
from sketch2sim.optim.specification import SpecificationError
from tests.optim import standin_completed_case as st
from tests.optim.standin_completed_case import RealHysysRefused, no_real_hysys  # noqa: F401

REGISTRY = load_registry()
BASIS = load_design_basis(st.BASIS_FILE)
FIELDS = [f.name for f in dataclasses.fields(sp.D1Timeouts)]
TIMEOUTS = sp.D1Timeouts(*(100.0 + i for i in range(len(FIELDS))))
"""Each deadline a distinct number of seconds, so that a test can tell them apart."""


def make_plan(
    tmp_path, monkeypatch, basis="concentration", *, rest=None, utilities=None
):
    monkeypatch.setattr(sp, "HYSYS_RATE_BASIS", basis)
    case = st.write_case(tmp_path)
    return sp.plan_d1(
        st.whole(rest if rest is not None else st.filled_rest()),
        st.d0_record(case),
        BASIS,
        product=("S15", "Benzene"),
        registry=REGISTRY,
        utilities=utilities if utilities is not None else st.UTILITIES,
        case_file=case,
    )


def start(plan, **options):
    """A started session on the stand-in. Its beds are solved from what D1 writes to
    them (``bed_physics``), so the reactor check holds only on D1's own writes."""
    world = st.CompletedCase(**options)
    session, world = st.standin_session(world)
    return session, world


def run(session, world, plan, tmp_path, name="d1/run-1"):
    logs: list[tuple[str, dict]] = []
    result = sx.run_d1(
        session,
        plan,
        out_dir=tmp_path / name,
        timeouts=TIMEOUTS,
        log=lambda event, record: logs.append((event, record)),
        sleep=world.clock.sleep,
        clock=world.clock,
    )
    return result, logs


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


# -- the guard ------------------------------------------------------------------------


def test_the_guard_refuses_a_session_with_the_real_process_table():
    with pytest.raises(RealHysysRefused):
        HysysSession()


# -- the full run ---------------------------------------------------------------------


def no_oracle(tmp_path, monkeypatch):
    """The no-oracle case, whatever the real results folder holds: the oracle's path,
    the one named setting ``spec_manifest.ORACLE_RECORD_PATH``, at a file that does not
    exist."""
    monkeypatch.setattr(sm, "ORACLE_RECORD_PATH", tmp_path / "no_oracle_record.json")


@pytest.fixture(autouse=True)
def _isolated_from_the_results_folder(tmp_path, monkeypatch):
    """Every test here starts in the no-oracle case; a test of the match against a
    record passes its own record through the same setting."""
    no_oracle(tmp_path, monkeypatch)


@pytest.mark.parametrize("basis", sp.RATE_BASES)
def test_the_protocol_runs_gates_and_saves_the_base_case(tmp_path, monkeypatch, basis):
    no_oracle(tmp_path, monkeypatch)
    plan = make_plan(tmp_path, monkeypatch, basis)
    session, world = start(plan)
    result, logs = run(session, world, plan, tmp_path)
    assert (result.status, result.failure_label, result.stopped_at) == (
        "ok",
        None,
        None,
    )
    assert result.base_case.exists() and world.saves == [
        (str(result.base_case.resolve()), False)
    ]
    assert load(result.gate_record)["status"] == "ok"
    assert load(tmp_path / "d1" / "run-1" / sp.GATED_MANIFEST_FILE) == sp._thaw(
        plan.manifest
    )
    assert result.verdict == "waits"  # no oracle record, no tolerance
    report = load(result.match_report)
    assert report["record_exists"] is False and report["oracle_record_read"] is None
    assert load(result.d1_record)["oracle_record"] is None
    record = load(result.d1_record)
    assert record["outcome"]["status"] == "ok" and record["run_id"] == "run-1"
    assert record["inputs"]["base_key_inputs"]["d1_version"] == sp.D1_VERSION
    assert [s["kind"] for s in record["solves"]] == [
        "release",
        "cf.Run",
        "release",
        "release",
    ]
    assert record["law_read_back"]["Basis"] == plan.law.basis_code
    assert record["reactor_check"]["passed"] is True
    assert record["tags"] == [
        {
            "energy_stream": "Q-Condenser",
            "utility": "Cooling Water",
            "tag": "Cooling Water",
            "read_back": "Cooling Water",
        },
        {
            "energy_stream": "Q-Reboiler",
            "utility": "MP Steam",
            "tag": "MP Steam",
            "read_back": "MP Steam",
        },
    ]
    assert world.tags == {"Q-Condenser": "Cooling Water", "Q-Reboiler": "MP Steam"}
    assert logs and all(event == "d1" for event, _r in logs)
    # every write read back
    writes = [
        w for obj in record["objects"].values() for w in obj["writes"] if "ok" in w
    ]
    assert writes and all(w["ok"] for w in writes)
    # the reaction set: built once, on both beds, associated with the package
    assert world.reaction_sets == {"HDA Catalytic Set": ["HDA"]}
    assert world.package_sets == ["HDA Catalytic Set"]
    assert {world.state[b]["ReactionSet"] for b in ("R-101 Bed 1", "R-101 Bed 2")} == {
        "HDA Catalytic Set"
    }
    reaction = world.reactions["HDA"]
    assert (
        reaction["Basis"],
        reaction["ForwardFrequencyFactor"],
        reaction["ReactionPhase"],
    ) == (plan.law.basis_code, plan.law.A, 0)


def test_rcy_1_closes_before_rcy_2_and_each_after_its_own_release(
    tmp_path, monkeypatch
):
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(plan)
    result, logs = run(session, world, plan, tmp_path)
    puts = [r for _e, r in logs if r.get("use") == "recycle.IsIgnored.put"]
    assert [r["block"] for r in puts] == ["close:RCY-1", "close:RCY-2"]
    releases = [r["block"] for _e, r in logs if r.get("release")]
    assert releases == ["release", "close:RCY-1", "close:RCY-2"]


def test_every_block_runs_under_its_own_deadline(tmp_path, monkeypatch):
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(plan)
    before = len(world.timers.made)
    run(session, world, plan, tmp_path)
    seconds = [t.seconds for t in world.timers.made[before:]]
    expected = [getattr(TIMEOUTS, b.timeout) for b in plan.blocks]
    expected += [TIMEOUTS.gate_s, TIMEOUTS.save_s, TIMEOUTS.snapshot_s]
    assert seconds == expected
    assert all(t.cancelled and not t.fired for t in world.timers.made[before:])


def test_every_access_is_a_row_of_the_table_and_every_row_is_used(
    tmp_path, monkeypatch
):
    rows = {row.use for row in sp.MEMBERS}
    bases = {use.split("@")[0] for use in rows}
    used: set[str] = set()
    for i, (basis, options) in enumerate(
        [
            ("concentration", {}),
            ("partial_pressure", {}),
            ("concentration", {"segments": 10}),
        ]
    ):
        folder = tmp_path / str(i)
        folder.mkdir()
        plan = make_plan(folder, monkeypatch, basis)
        session, world = start(plan, **options)
        result, _logs = run(session, world, plan, folder)
        assert result.status == "ok"
        assert set(world.accesses) <= bases, sorted(set(world.accesses) - bases)
        record = load(result.d1_record)
        assert set(record["uses"]) <= rows
        assert set(record["first_executions_used"]) <= set(sp.FIRST_EXECUTIONS_RUN3)
        used |= set(record["uses"]) | {
            u for u in rows if u.split("@")[0] in set(world.accesses) and "@" not in u
        }
    assert rows - used == set()


# -- the failures ---------------------------------------------------------------------


def test_a_block_that_waits_ends_in_timeout_and_no_further_call(tmp_path, monkeypatch):
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(plan, fail_at={"pfr.TubeLengthValue.put": "stall"})
    result, _logs = run(session, world, plan, tmp_path)
    assert (result.status, result.failure_label, result.base_case) == (
        "failed",
        "timeout",
        None,
    )
    assert load(result.gate_record)["hidden"]["timeout"] is True
    assert world.accesses[-1] == "pfr.TubeLengthValue.put"
    assert world.saves == [] and session.case is None
    assert load(result.match_report)["verdict"] == "failed"
    assert load(result.d1_record)["blocks"][-1]["outcome"].startswith("timeout")


def test_a_write_refused_with_e_accessdenied_gives_over_specified(
    tmp_path, monkeypatch
):
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(plan, fail_at={"pfr.TubeLengthValue.put": "access_denied"})
    result, _logs = run(session, world, plan, tmp_path)
    assert (result.status, result.failure_label) == ("failed", "over_specified")
    hidden = load(result.gate_record)["hidden"]
    assert hidden["over_specified"] is True and hidden["com_error"]["step"] == "write"
    # a raise under the hold: CanSolve stays False, and no release, SaveAs or Close follows
    assert world.held is True and world.releases == 0
    assert world.saves == [] and "simulation_case.Close.call" not in world.accesses
    assert world.accesses[-1] == "pfr.TubeLengthValue.put"


def test_a_com_error_in_a_release_is_the_gates_com_error_at_the_solve(
    tmp_path, monkeypatch
):
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(plan, fail_at={"column_flowsheet.Run.call": "raise"})
    result, _logs = run(session, world, plan, tmp_path)
    assert result.failure_label == "com_error"
    assert load(result.gate_record)["hidden"]["com_error"]["step"] == "solve"


def test_a_write_accepted_without_effect_is_the_error_exit(tmp_path, monkeypatch):
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(plan, ignore_writes={"tee.SplitsValue.put"})
    with pytest.raises(
        SpecificationError, match="a write HYSYS accepts without effect|read back"
    ):
        run(session, world, plan, tmp_path)
    out = tmp_path / "d1" / "run-1"
    assert load(out / sp.D1_RECORD_FILE)["outcome"]["status"] == "error"
    assert not (out / sp.GATE_RECORD_FILE).exists() and world.saves == []


@pytest.mark.parametrize(
    ("change", "message"),
    [
        (
            lambda w: w.columns["T-101 Benzene Column"].update(trays=24),
            "NumberOfTrays: read 24, expected 25",
        ),
        (
            lambda w: w.columns["T-101 Benzene Column"].update(
                feed_stages=["13__Main Tower"]
            ),
            "FeedStages: read",
        ),
        (
            lambda w: w.columns["T-101 Benzene Column"].update(top_kPa=230.0),
            "TopStagePressure: read 230.0, expected None",
        ),
        (
            lambda w: w.state["RCY-2"].update(IsIgnored=False),
            "RCY-2.IsIgnored: read False, expected True",
        ),
        (
            lambda w: w.state["R-101 Bed 1"].update(VoidFraction=0.5),
            "R-101 Bed 1.VoidFraction: read 0.5",
        ),
        (
            lambda w: w.package_sets.append("HDA Set"),
            "ReactionPackage.ReactionSets: read ('HDA Set',)",
        ),
        (
            lambda w: w.columns["T-101 Benzene Column"]["spec_state"].pop(
                "Benzene Purity"
            ),
            "['Benzene Purity'] are not among",
        ),
    ],
)
def test_a_start_state_that_differs_is_the_error_exit_with_nothing_written(
    tmp_path, monkeypatch, change, message
):
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(plan)
    change(world)
    with pytest.raises(SpecificationError) as caught:
        run(session, world, plan, tmp_path)
    assert any(message in p for p in caught.value.problems), caught.value.problems
    written = [
        a
        for a in world.accesses
        if a.endswith((".put", ".SetValue.call", ".SetValues.call", ".Add.call"))
    ]
    assert written == []


def test_a_segment_count_is_written_only_where_step_1_read_another(
    tmp_path, monkeypatch
):
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(plan)
    run(session, world, plan, tmp_path)
    assert world.segment_writes == []
    other = tmp_path / "other"
    other.mkdir()
    plan = make_plan(other, monkeypatch)
    session, world = start(plan, segments=10)
    result, _logs = run(session, world, plan, other)
    assert world.segment_writes == [
        ("R-101 Bed 1", 20, False),
        ("R-101 Bed 2", 20, False),
    ]
    record = load(result.d1_record)
    segment = next(
        w
        for w in record["objects"]["R-101 Bed 1"]["writes"]
        if w["member"] == "NumberOfSegments"
    )
    assert (
        segment["written"],
        segment["read"],
        segment["read_back"],
        segment["ok"],
    ) == (True, 10, 20, True)
    assert "pfr.NumberOfSegments.put@never_solved" in record["first_executions_used"]


def test_a_column_that_fails_stops_the_protocol_with_no_retry(tmp_path, monkeypatch):
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(plan, column_converges=False)
    result, _logs = run(session, world, plan, tmp_path)
    assert (result.status, result.failure_label, result.stopped_at) == (
        "failed",
        "column_unconverged",
        "column_startup",
    )
    assert (
        world.runs == 1 and world.releases == 1
    )  # one cf.Run() after the release, no retry
    assert world.saves == [] and result.base_case is None
    assert "stopped" in load(result.d1_record)["blocks"][-1]["outcome"]


def test_a_recycle_that_does_not_close_stops_before_the_next(tmp_path, monkeypatch):
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(plan, recycle_results={"RCY-1": 3})
    result, _logs = run(session, world, plan, tmp_path)
    assert (result.failure_label, result.stopped_at) == (
        "recycle_unconverged",
        "column:RCY-1",
    )
    assert world.state["RCY-2"]["IsIgnored"] is True and world.saves == []


def test_a_name_outside_the_lookup_is_the_error_exit_with_no_gate_record(
    tmp_path, monkeypatch
):
    plan = make_plan(tmp_path, monkeypatch)
    inputs = plan.gate_inputs.model_copy(
        update={
            "extra_reads": (
                *plan.gate_inputs.extra_reads,
                gate.Read(
                    object="stream", name="Nowhere", member="MolarFlow", unit="kgmole/h"
                ),
            )
        }
    )
    plan = dataclasses.replace(plan, gate_inputs=inputs)
    session, world = start(plan)
    with pytest.raises(LookupError, match="serves no stream named 'Nowhere'"):
        run(session, world, plan, tmp_path)
    out = tmp_path / "d1" / "run-1"
    assert not (out / sp.GATE_RECORD_FILE).exists()
    assert load(out / sp.D1_RECORD_FILE)["outcome"]["error"].startswith("LookupError")


def test_a_utility_that_needs_no_tag_is_skipped_and_a_refused_tag_is_a_com_error(
    tmp_path, monkeypatch
):
    utilities = {
        **st.UTILITIES,
        "Cooling Water": {"hysys_utility_tag": None, "needs_tag": False},
    }
    plan = make_plan(tmp_path, monkeypatch, utilities=utilities)
    session, world = start(plan)
    result, _logs = run(session, world, plan, tmp_path)
    assert load(result.d1_record)["tags"][0] == {
        "energy_stream": "Q-Condenser",
        "utility": "Cooling Water",
        "skipped": True,
    }
    assert "Q-Condenser" not in world.tags
    other = tmp_path / "other"
    other.mkdir()
    plan = make_plan(other, monkeypatch)
    session, world = start(plan, unknown_tags={"MP Steam"})
    result, _logs = run(session, world, plan, other)
    assert result.failure_label == "com_error"


def test_d1_refuses_before_any_access(tmp_path, monkeypatch):
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(plan)
    (tmp_path / "d1" / "run-1").mkdir(parents=True)
    with pytest.raises(SpecificationError, match="exists: D1 overwrites nothing"):
        run(session, world, plan, tmp_path)
    session.hold()
    world.accesses.clear()
    with pytest.raises(SpecificationError, match="the solver is held"):
        run(session, world, plan, tmp_path, name="d1/run-2")
    session.close()
    with pytest.raises(SpecificationError, match="no case is open"):
        run(session, world, plan, tmp_path, name="d1/run-3")
    assert [a for a in world.accesses if a != "simulation_case.Close.call"] == []
    with pytest.raises(TypeError):
        sx.run_d1(
            session, plan, out_dir=tmp_path / "x", timeouts=60, log=lambda *a: None
        )


def test_the_quiescence_wait_polls_until_two_identical_snapshots(tmp_path, monkeypatch):
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(plan, solving_reads=3)
    result, _logs = run(session, world, plan, tmp_path)
    first = load(result.d1_record)["solves"][0]
    assert first["polls"] == 5  # three reads solving, then two identical snapshots
    assert result.status == "ok"


def test_a_reactor_check_mismatch_fails_the_match_and_keeps_the_base_case(
    tmp_path, monkeypatch
):
    no_oracle(tmp_path, monkeypatch)
    plan = make_plan(tmp_path, monkeypatch)

    def hotter(world):  # after each solve, bed 1's outlet 2 K off the module's
        world.values["streams"]["R-101 Bed 1 Outlet"]["T_C"] += 2.0

    session, world = start(plan, after_solve=hotter)
    result, _logs = run(session, world, plan, tmp_path)
    assert (result.status, result.verdict) == ("ok", "failed (reactor check)")
    assert result.base_case.exists()


def test_a_save_that_writes_no_file_is_the_error_exit(tmp_path, monkeypatch):
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(plan, save_writes=False)
    with pytest.raises(SpecificationError, match="did not appear within"):
        run(session, world, plan, tmp_path)
    assert (
        load(tmp_path / "d1" / "run-1" / sp.D1_RECORD_FILE)["outcome"]["status"]
        == "error"
    )


# -- run 3's caller: the contract with basis_check.validate (point 8) -----------------------


def test_the_contract_with_basis_check_validate(tmp_path, monkeypatch):
    if importlib.util.find_spec("sketch2sim.optim.basis_check") is None:
        pytest.skip("sketch2sim.optim.basis_check is not in place")
    from sketch2sim.optim import basis_check
    from sketch2sim.optim.register import load_register

    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(plan)
    result, _logs = run(session, world, plan, tmp_path)
    assert result.status == "ok"
    register = load_register(st.FIXTURES / "cs4_inputs" / "modelling_register.json")
    arguments = sp.validator_arguments(
        plan,
        lookup=sx.case_lookup(session, plan),
        operations=sp._thaw(plan.d0.record)["structure_operations"],
    )
    with session.deadline(TIMEOUTS.gate_s):
        report = basis_check.validate(BASIS, register, **arguments)
    data = report.as_json()
    assert data["verdict"] == "pass", data


# -- what the review of 2026-11-28 found untested ---------------------------------------------


def test_a_gate_failure_after_a_complete_protocol_saves_nothing(tmp_path, monkeypatch):
    plan = make_plan(tmp_path, monkeypatch)
    product = plan.gate_inputs.products[0]

    def unknown(world):  # a flowsheet product that never solves
        world.values["streams"].pop(product, None)

    session, world = start(plan, after_solve=unknown)
    result, _logs = run(session, world, plan, tmp_path)
    assert (result.status, result.stopped_at, result.base_case) == (
        "failed",
        None,
        None,
    )
    label = load(result.gate_record)["failure_label"]
    assert label is not None and result.failure_label == label
    assert world.saves == []
    report = load(result.match_report)
    assert report["verdict"] == "failed" and report["reason"].startswith("stage 1")
    assert report["hidden"] == load(result.gate_record)["hidden"]


def _prior_goals(world):
    for column in world.columns.values():
        for state in column["spec_state"].values():
            state["goal"] = 99.0


@pytest.mark.parametrize(
    ("ignored", "prepare", "message"),
    [
        ({"material_stream.Pressure.SetValue.call"}, None, "Pressure: read back"),
        ({"kinetic_reaction.ReactionPhase.put"}, None, "HDA.ReactionPhase: read back"),
        ({"energy_stream.SetUtilityTagName.call"}, None, "the tag reads back"),
        ({"column_specification.IsActive.put"}, None, "the active specifications read"),
        (
            {
                "column_specification.Goal.SetValue.call",
                "column_specification.GoalValue.put",
            },
            _prior_goals,
            "reads 99.0",
        ),
    ],
)
def test_every_write_is_read_back_and_one_without_effect_is_the_error_exit(
    tmp_path, monkeypatch, ignored, prepare, message
):
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(plan, ignore_writes=ignored)
    if prepare is not None:
        prepare(world)
    with pytest.raises(SpecificationError, match=message):
        run(session, world, plan, tmp_path)
    out = tmp_path / "d1" / "run-1"
    assert not (out / sp.GATE_RECORD_FILE).exists() and world.saves == []
    record = load(out / sp.D1_RECORD_FILE)
    assert record["outcome"]["status"] == "error"
    assert record["blocks"][-1]["outcome"].startswith("error: SpecificationError")


def test_basis_units_other_than_the_laws_are_the_error_exit(tmp_path, monkeypatch):
    plan = make_plan(tmp_path, monkeypatch)
    units = {3: ("lbmole/ft3", "lbmole/ft3-h"), 2: ("psia", "lbmole/ft3-h")}
    session, world = start(plan, basis_units=units)
    with pytest.raises(SpecificationError, match="BasisUnits and RateUnits read"):
        run(session, world, plan, tmp_path)
    assert world.releases == 0


def test_the_reaction_set_is_built_in_probe_10s_order(tmp_path, monkeypatch):
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(plan)
    run(session, world, plan, tmp_path)
    acc = world.accesses

    def last(use):
        return max(i for i, a in enumerate(acc) if a == use)

    active = acc.index("reaction_set.ActiveReactions.Add.call")
    basis = acc.index("kinetic_reaction.Basis.put")
    assert last("kinetic_reaction.ReactantStoichCoefValue.put") < active < basis
    # the orders read again between the activation and the basis
    assert "kinetic_reaction.ComponentForwardOrderValue.get" in acc[active:basis]
    assert "kinetic_reaction.ComponentReverseOrderValue.get" in acc[active:basis]
    assert acc.index("kinetic_reaction.Basis.put") < acc.index(
        "kinetic_reaction.ForwardFrequencyFactor.put"
    )
    phase = last("kinetic_reaction.ReactionPhase.put")
    for member, _value in plan.law.arrhenius():
        assert last(f"kinetic_reaction.{member}.put") < phase
    associate = acc.index("reaction_set.AssociateFluidPackage.call")
    assert phase < associate < acc.index("basis_manager.EndBasisChange.call")
    reaction = world.reactions["HDA"]
    for member, value in plan.law.arrhenius():
        assert reaction[member] == value, member


@pytest.mark.parametrize("tubes", [1, 2])
def test_the_bed_volume_is_written_through_its_tube_length(
    tmp_path, monkeypatch, tubes
):
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(plan)
    for bed in plan.beds:
        world.state[bed.hysys_name]["NumberOfTubes"] = tubes
    result, _logs = run(session, world, plan, tmp_path)
    assert result.status == "ok"
    for bed in plan.beds:
        state = world.state[bed.hysys_name]
        volume = (
            math.pi
            / 4.0
            * state["TubeDiameterValue"] ** 2
            * tubes
            * state["TubeLengthValue"]
        )
        assert volume == pytest.approx(bed.volume, rel=1e-12)
    assert load(result.d1_record)["reactor_check"]["passed"] is True


def test_every_solve_waits_for_two_identical_snapshots(tmp_path, monkeypatch):
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(plan, segments=10, column_solving_reads=3)
    result, _logs = run(session, world, plan, tmp_path)
    record = load(result.d1_record)
    assert all(s["polls"] >= 2 and s["outcome"] == "ok" for s in record["solves"])
    segment = next(
        w
        for w in record["objects"]["R-101 Bed 1"]["writes"]
        if w["member"] == "NumberOfSegments"
    )
    assert segment["polls"] >= 2
    # the first wait saw SolvingStatus True three times (bed 1's segment write)
    assert segment["polls"] == 5


def test_a_tees_splits_follow_its_products_order(tmp_path, monkeypatch):
    plan = make_plan(tmp_path, monkeypatch)
    step = next(s for b in plan.blocks for s in b.steps if isinstance(s, sp.TeeSplits))
    session, world = start(plan)
    world.operations[step.tee]["products"].reverse()
    result, _logs = run(session, world, plan, tmp_path)
    assert result.status == "ok"
    products = world.operations[step.tee]["products"]
    assert world.state[step.tee]["SplitsValue"] == tuple(
        step.splits[p] for p in products
    )


def test_a_column_whose_products_stay_unknown_is_not_converged(tmp_path, monkeypatch):
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(plan, products_known=False)
    result, _logs = run(session, world, plan, tmp_path)
    assert (result.status, result.stopped_at) == ("failed", "column_startup")
    assert world.column_converged is True and world.runs == 1


def test_no_retry_at_m1_and_the_retries_read_column_retries(tmp_path, monkeypatch):
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(plan, column_converges=[True, False])
    result, _logs = run(session, world, plan, tmp_path)
    assert (result.stopped_at, world.runs) == ("final_specs", 1)
    other = tmp_path / "other"
    other.mkdir()
    monkeypatch.setattr(sp, "COLUMN_RETRIES", 1)
    plan = make_plan(other, monkeypatch)
    session, world = start(plan, column_converges=[True, False, False, True])
    result, _logs = run(session, world, plan, other)
    assert (result.status, world.runs) == ("ok", 3)
    reads = load(result.d1_record)["objects"]["T-101 Benzene Column"]["reads"]
    assert reads["final_specs.retries"] == 1 and reads["final_specs.converged"] is True
    active = {
        n
        for n, s in world.columns["T-101 Benzene Column"]["spec_state"].items()
        if s["active"]
    }
    assert active == {"Benzene Purity", "Benzene Recovery", "Condenser Temperature"}


def test_every_failed_solve_is_timed(tmp_path, monkeypatch):
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(plan, fail_at={"column_flowsheet.Run.call": "raise"})
    result, _logs = run(session, world, plan, tmp_path)
    solve = load(result.d1_record)["solves"][-1]
    assert solve["kind"] == "cf.Run" and solve["outcome"].startswith("error")
    assert solve["call_s"] >= 0 and solve["wait_s"] is None
    other = tmp_path / "other"
    other.mkdir()
    plan = make_plan(other, monkeypatch)
    session, world = start(plan, fail_at={"solver.CanSolve.put": ("stall", 2)})
    result, _logs = run(session, world, plan, other)
    assert result.failure_label == "timeout"
    solve = load(result.d1_record)["solves"][-1]
    assert solve["kind"] == "release" and solve["outcome"].startswith("timeout")


@pytest.mark.parametrize(
    ("fail", "step", "block"),
    [
        ({"pfr.TubeLengthValue.get": "raise"}, "read", "writes"),
        ({"pfr.TubeLengthValue.put": "raise"}, "write", "writes"),
        ({"solver.IsSolving.get": "raise"}, "solve", "release"),
        ({"solver.CanSolve.put": ("raise", 1)}, "write", "reaction_set"),  # the hold
        ({"solver.CanSolve.put": ("raise", 2)}, "solve", "release"),  # the release
    ],
)
def test_a_com_error_takes_the_step_of_the_call_that_raised(
    tmp_path, monkeypatch, fail, step, block
):
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(plan, fail_at=fail)
    result, _logs = run(session, world, plan, tmp_path)
    assert result.failure_label == "com_error"
    assert load(result.gate_record)["hidden"]["com_error"]["step"] == step
    assert load(result.d1_record)["blocks"][-1]["block"] == block


def test_the_gates_solver_is_read_inside_its_own_deadline(tmp_path, monkeypatch):
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(plan)
    _result, logs = run(session, world, plan, tmp_path)
    gate_uses = {r["use"] for _e, r in logs if r.get("block") == "gate"}
    assert {
        "simulation_case.Solver.get",
        "solver.IsSolving.get",
        "column_flowsheet.DegreesOfFreedom.get",
        "material_stream.ComponentMolarFlowValue.get",
        "recycle.RecycleConvergence.get",
    } <= gate_uses
    saved = world.accesses.index("simulation_case.SaveAs.call")
    n = world.accesses[:saved].count("simulation_case.Solver.get")
    other = tmp_path / "other"
    other.mkdir()
    plan = make_plan(other, monkeypatch)
    session, world = start(plan, fail_at={"simulation_case.Solver.get": ("stall", n)})
    result, _logs = run(session, world, plan, other)
    assert (result.status, result.failure_label) == ("failed", "timeout")
    assert load(result.gate_record)["hidden"]["timeout"] is True and world.saves == []


def test_the_lookup_serves_only_its_object_words_and_logs_its_reads(
    tmp_path, monkeypatch
):
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(plan)
    lookup = sx.case_lookup(session, plan)
    with pytest.raises(LookupError, match="no object word 'tray_section'"):
        lookup("tray_section", "Main Tower")
    logs: list[tuple[str, dict]] = []
    logged = sx.case_lookup(session, plan, log=lambda e, r: logs.append((e, r)))
    flowsheet = logged("column_flowsheet", plan.column)
    assert flowsheet.DegreesOfFreedom == 0 or flowsheet.DegreesOfFreedom is not None
    stream = logged("stream", plan.column_products[0])
    assert stream.MolarFlow.IsKnown in (True, False)
    uses = [r["use"] for _e, r in logs]
    assert "column_flowsheet.DegreesOfFreedom.get" in uses
    assert "material_stream.MolarFlow.IsKnown.get" in uses
    assert uses[0] == "simulation_case.Flowsheet.get"


def test_the_quiescence_wait_has_its_own_bound(tmp_path, monkeypatch):
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(plan, solving_reads=10**9)
    with pytest.raises(sx.SessionError, match="quiescence wait went on"):
        run(session, world, plan, tmp_path)
    record = load(tmp_path / "d1" / "run-1" / sp.D1_RECORD_FILE)
    assert record["outcome"]["status"] == "error"
    assert record["solves"][-1]["outcome"].startswith("error: SessionError")
    bound = (TIMEOUTS.release_s + session.kill_wait_s) / sx.QUIESCENCE_POLL_S
    assert abs(record["solves"][-1]["polls"] - bound) <= 3


def test_a_names_that_returns_nothing_reads_as_empty(tmp_path, monkeypatch):
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(plan, empty_names_none=True)
    result, _logs = run(session, world, plan, tmp_path)
    assert result.status == "ok"
    reads = load(result.d1_record)["objects"]["the fluid package"]["reads"]
    assert reads["ReactionPackage.ReactionSets"] == []


def test_the_law_after_endbasischange_as_run_1c_read_it_is_the_error_exit(
    tmp_path, monkeypatch
):
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(plan, after_end_law="p18")
    with pytest.raises(SpecificationError) as caught:
        run(session, world, plan, tmp_path)
    problems = caught.value.problems
    assert any(
        "through the Add handle, ReactantStoichCoefValue reads" in p for p in problems
    )
    assert any(
        "through a fresh Item, ForwardFrequencyFactor raised" in p for p in problems
    )
    record = load(tmp_path / "d1" / "run-1" / sp.D1_RECORD_FILE)
    after = record["law_after_end"]
    assert set(after) == {"the Add handle", "a fresh Item"}
    assert "error" in after["a fresh Item"]["ForwardActivationEnergy"]
    assert world.releases == 0 and world.held is True  # the case is left held


@pytest.mark.parametrize(
    ("handle", "item_reads"), [("add_handle", 0), ("item_after_end", 2)]
)
def test_the_beds_set_is_written_through_the_handle_bed_set_handle_names(
    tmp_path, monkeypatch, handle, item_reads
):
    monkeypatch.setattr(sp, "BED_SET_HANDLE", handle)
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(plan)
    result, _logs = run(session, world, plan, tmp_path)
    assert result.status == "ok"
    assert (
        world.accesses.count("reaction_package_manager.ReactionSets.Item.get")
        == item_reads
    )


def test_the_reaction_set_in_schemas_section_2s_place(tmp_path, monkeypatch):
    monkeypatch.setattr(sp, "REACTION_SET_FIRST", False)
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(plan)
    result, logs = run(session, world, plan, tmp_path)
    assert result.status == "ok"
    blocks = [r["block"] for r in load(result.d1_record)["blocks"]]
    assert blocks.index("writes") < blocks.index("reaction_set")


def test_a_snapshot_that_fails_after_the_save_writes_a_failed_match_report(
    tmp_path, monkeypatch
):
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(
        plan, fail_at={"flowsheet.MaterialStreams.Names.get": "raise"}
    )
    with pytest.raises(st.StandinComError):
        run(session, world, plan, tmp_path)
    out = tmp_path / "d1" / "run-1"
    report = load(out / sp.MATCH_REPORT_FILE)
    assert report["verdict"] == "failed" and report["base_case_saved"] is True
    assert load(out / sp.D1_RECORD_FILE)["outcome"]["status"] == "error"


def test_orders_the_activation_changed_are_written_again(tmp_path, monkeypatch):
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(plan, activation_resets_orders=True)
    result, _logs = run(session, world, plan, tmp_path)
    assert result.status == "ok"
    acc = world.accesses
    active = acc.index("reaction_set.ActiveReactions.Add.call")
    assert "kinetic_reaction.ComponentForwardOrderValue.put" in acc[active:]
    orders = world.reactions["HDA"]["ComponentForwardOrderValue"]
    assert tuple(orders) == plan.law.forward_orders


def test_the_waits_navigation_calls_take_the_solve_step(tmp_path, monkeypatch):
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(plan)
    run(session, world, plan, tmp_path)
    release = [i for i, a in enumerate(world.accesses) if a == "solver.CanSolve.put"][1]
    use = "column.ColumnFlowsheet.get"
    n = world.accesses[:release].count(use) + 1  # the first one inside the wait
    other = tmp_path / "other"
    other.mkdir()
    plan = make_plan(other, monkeypatch)
    session, world = start(plan, fail_at={use: ("raise", n)})
    result, _logs = run(session, world, plan, other)
    assert result.failure_label == "com_error"
    assert load(result.gate_record)["hidden"]["com_error"]["step"] == "solve"
    assert load(result.d1_record)["blocks"][-1]["block"] == "release"


@pytest.mark.parametrize(
    ("lost", "message"),
    [("package_lost", "the package's sets are"), ("case_lost", "the case's sets are")],
)
def test_a_set_missing_after_endbasischange_is_the_error_exit(
    tmp_path, monkeypatch, lost, message
):
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(plan, after_end_sets=lost)
    with pytest.raises(SpecificationError, match=message):
        run(session, world, plan, tmp_path)
    assert world.releases == 0


def test_an_activation_without_effect_is_the_error_exit(tmp_path, monkeypatch):
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(
        plan, ignore_writes={"reaction_set.ActiveReactions.Add.call"}
    )
    with pytest.raises(SpecificationError, match="the active reactions read"):
        run(session, world, plan, tmp_path)


def test_a_fresh_item_that_raises_is_recorded_after_the_add_handles_reads(
    tmp_path, monkeypatch
):
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(
        plan, fail_at={"reaction_package_manager.Reactions.Item.get": "raise"}
    )
    with pytest.raises(SpecificationError, match="Reactions.Item raised"):
        run(session, world, plan, tmp_path)
    after = load(tmp_path / "d1" / "run-1" / sp.D1_RECORD_FILE)["law_after_end"]
    assert set(after["the Add handle"]) == set(sp.LAW_MEMBERS)
    assert "error" in after["a fresh Item"]


# -- the match against an oracle's record (point 7, the record exists) ---------------------------


def _flat_key(key):
    """The record's flat key of one of D1's reading keys (the inverse of the adapter)."""
    rule, _sep, rest = key.partition(":")
    if rule == "conversion":
        return "conversion"
    if rule == "duty_kW":
        return f"duty/{rest}"
    if rule == "bed_exit_T_C":
        return f"bed/{rest}/T_out_C"
    if ":flow:" in rest:
        name, component = rest.split(":flow:")
        return f"stream/{name}/flow/{component}"
    name, word = rest.rsplit(":", 1)
    return f"stream/{name}/{word}"


def _record_from(snapshot, law, *, tolerance=0.0):
    """A record in the oracle's form whose readings are ``snapshot``'s own, each with
    ``tolerance``, and whose law is ``law`` (D1's ``HysysLaw``): test data."""
    readings = sp.snapshot_readings(snapshot)
    tight = {
        _flat_key(k): {"n": 9, "oracle": v, "max_abs_from_oracle": tolerance}
        for k, v in readings.items()
        if v is not None
    }
    read = {
        "Basis": law.basis_code,
        "BasisUnits": law.basis_units,
        "RateUnits": law.rate_units,
        "ReactionPhase": law.phase,
        **{m: list(getattr(law, k)) for k, m in sp.ORACLE_LAW_VECTORS.items()},
        **{m: {"plain": getattr(law, k)} for k, m in sp.ORACLE_LAW_MEMBERS.items()},
    }
    found = {
        "law_written_values": {"reactants": list(law.reactants)},
        "before_save": {"lookup": "ok", "reaction": read},
    }
    return {
        "hysys_rate_basis": {"value": law.basis},
        "snapshot": {"components": list(snapshot["components"])},
        "acceptance_tolerance": {"per_reading": {"tightened": tight}},
        "basis": {"R-101": {"catalytic_reaction_as_read": found}},
    }


def test_a_base_case_that_matches_the_oracles_record_passes(tmp_path, monkeypatch):
    no_oracle(tmp_path, monkeypatch)
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(plan)
    first, _logs = run(session, world, plan, tmp_path)
    assert first.verdict == "waits"
    snapshot = load(first.match_report)["snapshot"]
    record = tmp_path / "oracle_record.json"
    record.write_text(json.dumps(_record_from(snapshot, plan.law)), encoding="utf-8")
    monkeypatch.setattr(sm, "ORACLE_RECORD_PATH", record)
    other = tmp_path / "second"
    other.mkdir()
    plan = make_plan(other, monkeypatch)
    session, world = start(plan)
    result, _logs = run(session, world, plan, other)
    report = load(result.match_report)
    assert (result.status, result.verdict) == ("ok", "pass"), report["failed"]
    assert report["record_exists"] is True and report["waits"] == []
    read = load(result.d1_record)["oracle_record"]
    assert read["path"] == str(record) and len(read["sha256"]) == 64
    # a reading outside its tolerance fails the match, and so does another law
    data = _record_from(snapshot, plan.law)
    data["acceptance_tolerance"]["per_reading"]["tightened"]["conversion"][
        "oracle"
    ] += 0.01
    data["basis"]["R-101"]["catalytic_reaction_as_read"]["before_save"]["reaction"][
        "ForwardFrequencyFactor"
    ]["plain"] *= 1.1
    record.write_text(json.dumps(data), encoding="utf-8")
    third = tmp_path / "third"
    third.mkdir()
    plan = make_plan(third, monkeypatch)
    session, world = start(plan)
    result, _logs = run(session, world, plan, third)
    failed = load(result.match_report)["failed"]
    assert result.verdict == "failed"
    assert "conversion" in failed and "the reaction set" in failed


def test_an_oracle_record_d1_cannot_read_refuses_before_any_access(
    tmp_path, monkeypatch
):
    record = tmp_path / "oracle_record.json"
    record.write_text('{"acceptance_tolerance": null}', encoding="utf-8")
    monkeypatch.setattr(sm, "ORACLE_RECORD_PATH", record)
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(plan)
    with pytest.raises(SpecificationError, match="part 8 did not complete"):
        run(session, world, plan, tmp_path)
    assert world.accesses == [] and not (tmp_path / "d1" / "run-1").exists()
    record.write_text("not json", encoding="utf-8")
    with pytest.raises(SpecificationError, match="is not UTF-8 JSON"):
        run(session, world, plan, tmp_path)
