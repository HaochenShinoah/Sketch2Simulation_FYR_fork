"""Tests of D1's COM side, ``sketch2sim/optim/specification_exec.py``, on the stand-in of
D0's completed cs4 case (``standin_completed_case.py``; orch_decisions_f2_d1.md).

Every ``HysysSession`` here gets the stand-in's process table and dispatch; the guard of
the stand-in module makes the real ones refuse in every test. Files are written only
under ``tmp_path``.
"""

from __future__ import annotations

import copy
import dataclasses
import hashlib
import importlib.util
import json
import math
from types import SimpleNamespace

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
    tmp_path,
    monkeypatch,
    basis="concentration",
    *,
    rest=None,
    utilities=None,
    run3_acceptance=False,
    partial_held_stoichiometry=False,
    conditioned_cs4=False,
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
        run3_acceptance=run3_acceptance,
        partial_held_stoichiometry=partial_held_stoichiometry,
        conditioned_cs4=conditioned_cs4,
    )


def start(plan, **options):
    """A started session on the stand-in. Its beds are solved from what D1 writes to
    them (``bed_physics``), so the reactor check holds only on D1's own writes."""
    world = st.CompletedCase(**options)
    session, world = st.standin_session(world)
    return session, world


def run(session, world, plan, tmp_path, name="d1/run-1", **options):
    logs: list[tuple[str, dict]] = []
    result = sx.run_d1(
        session,
        plan,
        out_dir=tmp_path / name,
        timeouts=TIMEOUTS,
        log=lambda event, record: logs.append((event, record)),
        sleep=world.clock.sleep,
        clock=world.clock,
        **options,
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
    for i, (basis, run3, options) in enumerate(
        [
            ("concentration", False, {}),
            ("partial_pressure", False, {}),
            ("concentration", False, {"segments": 10}),
            ("concentration", True, {"after_end_law": "p16"}),
        ]
    ):
        folder = tmp_path / str(i)
        folder.mkdir()
        plan = make_plan(folder, monkeypatch, basis, run3_acceptance=run3)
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


def test_historical_snapshot_accepts_a_read_only_recorder_with_no_endpoint_stage():
    streams = SimpleNamespace(Names=["Feed"])
    flowsheet = SimpleNamespace(
        MaterialStreams=streams, EnergyStreams=SimpleNamespace(Names=[])
    )
    sensor = SimpleNamespace(
        ComponentMolarFlowValue=(1.0,),
        Temperature=SimpleNamespace(GetValue=lambda _: 100.0),
        Pressure=SimpleNamespace(GetValue=lambda _: 2100.0),
        MolarFlow=SimpleNamespace(GetValue=lambda _: 3620.0),
    )
    recorder = SimpleNamespace(
        plan=SimpleNamespace(
            d0=SimpleNamespace(component_order=("Toluene",)),
            column="T-101",
            lookup_names={"column_energy_stream": []},
            law=SimpleNamespace(base_component="Toluene"),
            beds=(),
            reactor_feeds=(),
            reactor_outlets=(),
            recycles=(),
        ),
        call=lambda _use, read, **_context: read(),
        flowsheet=lambda: flowsheet,
        column_flowsheet=lambda _: SimpleNamespace(),
        stream=lambda _: sensor,
    )
    snapshot, inputs = sx._snapshot(recorder)
    assert snapshot["streams"]["Feed"] == {
        "T_C": 100.0,
        "P_kPa": 2100.0,
        "F_kgmole_h": 3620.0,
        "flows_kgmole_h": {"Toluene": 3600.0},
    }
    assert inputs == {}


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


@pytest.mark.parametrize("run3", [False, True])
@pytest.mark.parametrize(
    ("lost", "message"),
    [("package_lost", "the package's sets are"), ("case_lost", "the case's sets are")],
)
def test_a_set_missing_after_endbasischange_is_the_error_exit(
    tmp_path, monkeypatch, lost, message, run3
):
    plan = make_plan(tmp_path, monkeypatch, run3_acceptance=run3)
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


def test_run3_records_both_held_handles_and_observes_the_case_after_quiescence(
    tmp_path, monkeypatch
):
    plan = make_plan(tmp_path, monkeypatch, run3_acceptance=True)
    session, world = start(plan, after_end_law="p16", solving_reads=2)
    opened = session.case_path
    added = []
    attached = []
    add = st._ReactionSets.Add
    put = st._Operation._put

    def add_set(collection, name):
        handle = add(collection, name)
        added.append(handle)
        return handle

    def put_on_bed(operation, member, value):
        if member == "ReactionSet":
            attached.append((operation._name, value))
        return put(operation, member, value)

    monkeypatch.setattr(st._ReactionSets, "Add", add_set)
    monkeypatch.setattr(st._Operation, "_put", put_on_bed)
    result, logs = run(session, world, plan, tmp_path)
    assert result.status == "ok"
    record = load(result.d1_record)
    assert (
        record["d1_version"]
        == record["inputs"]["base_key_inputs"]["d1_version"]
        == "m1-d1-2-run3"
    )
    assert world.reaction_sets == {"HDA Catalytic Set": ["HDA Catalytic"]}
    assert len(added) == 1 and attached == [
        (bed.hysys_name, added[0]) for bed in plan.beds
    ]
    for seen in record["law_after_end"].values():
        assert {
            m for m, v in seen.items() if isinstance(v, dict) and "deferred" in v
        } == {
            "ReactantStoichCoefValue",
            "HeatOfReactionValue",
            *sp.ORACLE_LAW_MEMBERS.values(),
        }
        assert seen["ReactantStoichCoefValue"]["value"] == [st.SENTINEL] * 4
        for member in (*sp.ORACLE_LAW_MEMBERS.values(), "HeatOfReactionValue"):
            assert (seen[member]["hresult"], seen[member]["scode"]) == (
                st.DISP_E_EXCEPTION,
                st.E_FAIL,
            )
        assert seen["BasisUnits"] == "kgmole/m3" and seen["RateUnits"] == "kgmole/m3-s"
    observed = record["observed_law"]
    actual = world.reactions["HDA Catalytic"]
    assert observed == {
        "read_point": "after_first_release_quiescence",
        "run_id": "run-1",
        "d0_run_id": plan.d0.run_id,
        "case_path": str(opened.resolve()),
        "manifest_sha256": plan.manifest_sha256,
        "completed_case_sha256": plan.inputs["completed_case_sha256"],
        "reaction_set": "HDA Catalytic Set",
        "active_reactions": ["HDA Catalytic"],
        "reaction": "HDA Catalytic",
        "bed_sets": {
            bed.hysys_name: world.state[bed.hysys_name]["ReactionSet"]
            for bed in plan.beds
        },
        "heat_of_reaction_value": actual["HeatOfReactionValue"],
        "law": {
            **{
                key: actual[member]
                for key, member in {
                    **sp.ORACLE_LAW_MEMBERS,
                    **sp.ORACLE_LAW_VECTORS,
                }.items()
            },
            "basis": "concentration",
            "basis_code": actual["Basis"],
            "basis_units": "kgmole/m3",
            "rate_units": "kgmole/m3-s",
            "reactants": actual["reactants"],
            "base_component": actual["BaseComponent"],
            "phase": actual["ReactionPhase"],
        },
    }
    release = [r for _event, r in logs if r["block"] == "release"]
    uses = [r["use"] for r in release]
    first_set = uses.index("reaction_package_manager.ReactionSets.Item.get")
    assert any(
        r["use"] == "solver.IsSolving.get" and r["result"] is False
        for r in release[:first_set]
    )
    assert all("@first_release" not in use for use in uses[:first_set])
    item = next(
        r for r in release if r["use"] == "reaction_package_manager.Reactions.Item.get"
    )
    assert item["name"] == "HDA Catalytic"
    assert [
        r["name"] for r in release if r["use"] == "pfr.ReactionSet.get@first_release"
    ] == [b.hysys_name for b in plan.beds]
    assert not any(
        r["use"] == "reaction_package_manager.ReactionSets.Item.get"
        and r["block"] != "release"
        for _event, r in logs
    )


@pytest.mark.parametrize(
    ("member", "bad"),
    [
        ("ReactantStoichCoefValue", (st.SENTINEL, -1.0, 1.0, 1.0)),
        ("ReactantStoichCoefValue", (st.SENTINEL,)),
        ("ReactantStoichCoefValue", st.SENTINEL),
        ("ReactantStoichCoefValue", st.StandinComError("E_FAIL")),
        (
            "ForwardFrequencyFactor",
            st.StandinComError(
                "E_FAIL text with access denied", st.E_ACCESSDENIED, st.E_FAIL
            ),
        ),
        (
            "ReverseTemperatureExponent",
            st.StandinComError(
                "E_FAIL text with wrong inner code",
                st.DISP_E_EXCEPTION,
                st.E_ACCESSDENIED,
            ),
        ),
        ("HeatOfReactionValue", st.SENTINEL),
        ("ForwardFrequencyFactor", 12.0),
        ("Basis", st.StandinComError("E_FAIL")),
        ("ReactionPhase", 1),
        ("BasisUnits", st.StandinComError("E_FAIL")),
        ("RateUnits", "wrong unit"),
        ("ComponentForwardOrderValue", st.StandinComError("E_FAIL")),
        ("ComponentReverseOrderValue", (1.0, 1.0, 1.0, 1.0)),
    ],
)
def test_run3_rejects_every_other_held_error_on_both_handles(
    tmp_path, monkeypatch, member, bad
):
    plan = make_plan(tmp_path, monkeypatch, run3_acceptance=True)
    session, world = start(plan)
    get = st._KineticReaction.__getattr__

    def held_read(handle, name):
        if name == member and world.held and handle._state.get("_ended"):
            if isinstance(bad, Exception):
                raise bad
            return bad
        return get(handle, name)

    monkeypatch.setattr(st._KineticReaction, "__getattr__", held_read)
    with pytest.raises(SpecificationError, match=member) as caught:
        run(session, world, plan, tmp_path)
    for label in ("the Add handle", "a fresh Item"):
        assert any(label in problem for problem in caught.value.problems)
    assert world.releases == 0 and not world.saves
    record = load(tmp_path / "d1" / "run-1" / sp.D1_RECORD_FILE)
    assert record["outcome"]["status"] == "error" and record["observed_law"] is None


_STOICH = "ReactantStoichCoefValue"
_ADD = "the Add handle"
_ITEM = "a fresh Item"
_RUN3_MIXED = (-1.0, st.SENTINEL, st.SENTINEL, st.SENTINEL)
_WRITTEN = (-1.0, -1.0, 1.0, 1.0)


def inject_held_stoichiometry(monkeypatch, world, vectors):
    """Override only the two ordered observations after EndBasisChange under hold."""
    handles = []
    add = st._Reactions.Add
    get = st._KineticReaction.__getattr__

    def add_handle(collection, *args):
        handle = add(collection, *args)
        handles.append(handle)
        return handle

    def read(handle, member):
        actual = get(handle, member)
        if member == _STOICH and world.held and handle._state.get("_ended"):
            result = vectors[_ADD if handle is handles[0] else _ITEM]
            if isinstance(result, Exception):
                raise result
            return result
        return actual

    monkeypatch.setattr(st._Reactions, "Add", add_handle)
    monkeypatch.setattr(st._KineticReaction, "__getattr__", read)


@pytest.mark.parametrize(
    ("add", "item"),
    [
        (_RUN3_MIXED, _RUN3_MIXED),
        (
            (_WRITTEN[0], st.SENTINEL, 1.0, st.SENTINEL),
            (st.SENTINEL, -1.0, st.SENTINEL, 1.0),
        ),
        (_WRITTEN, _RUN3_MIXED),
        ([st.SENTINEL] * 4, _WRITTEN),
        (_WRITTEN, _WRITTEN),
    ],
)
def test_partial_held_stoichiometry_records_each_handle_and_reads_fresh_after_release(
    tmp_path, monkeypatch, add, item
):
    plan = make_plan(
        tmp_path, monkeypatch, run3_acceptance=True, partial_held_stoichiometry=True
    )
    session, world = start(plan, after_end_law="p16", solving_reads=2)
    vectors = {_ADD: add, _ITEM: item}
    inject_held_stoichiometry(monkeypatch, world, vectors)
    result, _logs = run(session, world, plan, tmp_path)
    record = load(result.d1_record)
    assert (
        record["d1_version"]
        == plan.inputs["base_key_inputs"]["d1_version"]
        == sp.CS4_PARTIAL_STOICH_VERSION
    )
    for handle, raw in vectors.items():
        held = record["law_after_end"][handle][_STOICH]
        if st.SENTINEL in raw:
            assert held["value"] == list(raw) and "deferred" in held
        else:
            assert held == list(raw)
    observed = record["observed_law"]
    assert observed["read_point"] == "after_first_release_quiescence"
    assert observed["law"]["reactants"] == list(plan.law.reactants)
    assert observed["law"]["stoichiometry"] == list(_WRITTEN)
    assert observed["bed_sets"] == {bed.hysys_name: plan.set_name for bed in plan.beds}


@pytest.mark.parametrize("bad_handle", [_ADD, _ITEM])
@pytest.mark.parametrize(
    "bad",
    [
        (st.SENTINEL, 1.0, -1.0, st.SENTINEL),
        (-1.0 + 5e-10, st.SENTINEL, st.SENTINEL, st.SENTINEL),
        (st.SENTINEL, st.SENTINEL + 1e-7, 1.0, 1.0),
        (-1.0, st.SENTINEL, True, 1.0),
        (-1.0, st.SENTINEL, "1", 1.0),
        (-1.0, st.SENTINEL, math.nan, 1.0),
        (-1.0, st.SENTINEL, math.inf, 1.0),
        (-1.0, st.SENTINEL, 1.0, None),
        (st.SENTINEL,) * 3,
        (st.SENTINEL,) * 5,
        None,
        st.StandinComError("held stoichiometry E_FAIL"),
    ],
)
def test_partial_held_stoichiometry_hard_stops_for_each_bad_handle(
    tmp_path, monkeypatch, bad_handle, bad
):
    plan = make_plan(
        tmp_path, monkeypatch, run3_acceptance=True, partial_held_stoichiometry=True
    )
    session, world = start(plan, after_end_law="p16")
    vectors = {_ADD: _RUN3_MIXED, _ITEM: _RUN3_MIXED, bad_handle: bad}
    inject_held_stoichiometry(monkeypatch, world, vectors)
    with pytest.raises(SpecificationError, match=_STOICH) as caught:
        run(session, world, plan, tmp_path)
    assert len(caught.value.problems) == 1 and bad_handle in caught.value.problems[0]
    assert world.releases == 0 and not world.saves
    record = load(tmp_path / "d1/run-1" / sp.D1_RECORD_FILE)
    assert record["outcome"]["status"] == "error" and record["observed_law"] is None
    for handle in vectors:
        seen = record["law_after_end"][handle][_STOICH]
        if handle == bad_handle:
            assert not isinstance(seen, dict) or "deferred" not in seen
        else:
            assert seen["value"] == list(_RUN3_MIXED)


@pytest.mark.parametrize("run3", [False, True])
def test_partial_held_stoichiometry_is_rejected_by_existing_callers(
    tmp_path, monkeypatch, run3
):
    plan = make_plan(tmp_path, monkeypatch, run3_acceptance=run3)
    session, world = start(plan)
    inject_held_stoichiometry(
        monkeypatch, world, {_ADD: _RUN3_MIXED, _ITEM: _RUN3_MIXED}
    )
    with pytest.raises(SpecificationError, match=_STOICH):
        run(session, world, plan, tmp_path)
    assert world.releases == 0 and not world.saves


@pytest.mark.parametrize("after_release", [_RUN3_MIXED, (-1.0, -1.0, -1.0, 1.0), None])
def test_partial_held_stoichiometry_cannot_waive_first_release(
    tmp_path, monkeypatch, after_release
):
    plan = make_plan(
        tmp_path, monkeypatch, run3_acceptance=True, partial_held_stoichiometry=True
    )

    def change_after_solve(world):
        world.reactions["HDA Catalytic"][_STOICH] = after_release

    session, world = start(plan, after_end_law="p16", after_solve=change_after_solve)
    inject_held_stoichiometry(
        monkeypatch, world, {_ADD: _RUN3_MIXED, _ITEM: _RUN3_MIXED}
    )
    with pytest.raises(SpecificationError, match="after first release stoichiometry"):
        run(session, world, plan, tmp_path)
    record = load(tmp_path / "d1/run-1" / sp.D1_RECORD_FILE)
    assert world.releases == 1 and not world.saves
    assert record["observed_law"] is None and record["outcome"]["status"] == "error"
    assert not (tmp_path / "d1/run-1" / sp.MATCH_REPORT_FILE).exists()


def test_run3_accepts_direct_e_fail_only_on_a_named_held_member(tmp_path, monkeypatch):
    plan = make_plan(tmp_path, monkeypatch, run3_acceptance=True)
    session, world = start(plan)
    get = st._KineticReaction.__getattr__

    def held_read(handle, member):
        if (
            member == "ForwardActivationEnergy"
            and world.held
            and handle._state.get("_ended")
        ):
            raise st.StandinComError("direct E_FAIL", st.E_FAIL)
        return get(handle, member)

    monkeypatch.setattr(st._KineticReaction, "__getattr__", held_read)
    result, _logs = run(session, world, plan, tmp_path)
    record = load(result.d1_record)
    for seen in record["law_after_end"].values():
        assert seen["ForwardActivationEnergy"]["hresult"] == st.E_FAIL
        assert "deferred" in seen["ForwardActivationEnergy"]
    assert record["observed_law"]["law"]["E"] == plan.law.E


@pytest.mark.parametrize(
    "member",
    [
        *sp.ORACLE_LAW_MEMBERS.values(),
        *sp.ORACLE_LAW_VECTORS.values(),
        "Basis",
        "BasisUnits",
        "RateUnits",
        "ReactionPhase",
        "BaseComponent",
        "Reactants.Names",
        "HeatOfReactionValue",
    ],
)
@pytest.mark.parametrize("fault", ["unreadable", "wrong"])
def test_run3_exits_at_first_release_on_any_missing_or_wrong_law_member(
    tmp_path, monkeypatch, member, fault
):
    plan = make_plan(tmp_path, monkeypatch, run3_acceptance=True)

    def change_after_solve(world):
        state = world.reactions["HDA Catalytic"]
        if fault == "unreadable":
            use = f"kinetic_reaction.{member}.get"
            world.fail_at[use] = ("raise", world.accesses.count(use) + 1)
        elif member in ("BasisUnits", "RateUnits"):
            world.basis_units[3] = (
                ("kPa", "kgmole/m3-s")
                if member == "BasisUnits"
                else ("kgmole/m3", "unknown")
            )
        elif member == "Reactants.Names":
            state["reactants"].reverse()
        elif member == "BaseComponent":
            state[member] = "<COMObject <unknown>>"
        elif member == "HeatOfReactionValue":
            state[member] = st.SENTINEL
        else:
            state[member] = 999.0

    session, world = start(plan, after_end_law="p16", after_solve=change_after_solve)
    with pytest.raises(SpecificationError, match="first.release"):
        run(session, world, plan, tmp_path)
    record = load(tmp_path / "d1" / "run-1" / sp.D1_RECORD_FILE)
    assert record["outcome"]["status"] == "error" and record["observed_law"] is None
    assert [s["kind"] for s in record["solves"]] == ["release"]
    assert (
        record["solves"][0]["outcome"] == "ok"
        and record["blocks"][-1]["block"] == "release"
    )
    assert world.releases == 1 and world.runs == 0 and not world.saves


@pytest.mark.parametrize("change", ["empty", "multiple", "other", "missing_set"])
def test_run3_checks_the_fresh_set_and_its_only_active_reaction(
    tmp_path, monkeypatch, change
):
    plan = make_plan(tmp_path, monkeypatch, run3_acceptance=True)

    def change_after_solve(world):
        if change == "missing_set":
            del world.reaction_sets[plan.set_name]
        else:
            world.reaction_sets[plan.set_name] = {
                "empty": [],
                "multiple": [plan.law.reaction, "extra"],
                "other": ["HDA"],
            }[change]

    session, world = start(plan, after_solve=change_after_solve)
    with pytest.raises(SpecificationError, match="first.release"):
        run(session, world, plan, tmp_path)
    record = load(tmp_path / "d1" / "run-1" / sp.D1_RECORD_FILE)
    assert record["observed_law"] is None and world.releases == 1 and not world.saves


@pytest.mark.parametrize(("member", "expected"), [("Basis", 3), ("ReactionPhase", 0)])
@pytest.mark.parametrize("point", ["write", "after_end", "first_release"])
def test_run3_stops_on_a_fractional_enum_at_each_law_read(
    tmp_path, monkeypatch, member, expected, point
):
    plan = make_plan(tmp_path, monkeypatch, run3_acceptance=True)
    session, world = start(plan)
    get = st._KineticReaction.__getattr__

    def read(handle, name):
        value = get(handle, name)
        at_point = {
            "write": world.in_basis_change,
            "after_end": world.held and handle._state.get("_ended"),
            "first_release": world.releases == 1 and not world.held,
        }[point]
        return expected + 5e-10 if name == member and at_point else value

    monkeypatch.setattr(st._KineticReaction, "__getattr__", read)
    label = (
        {"Basis": "basis_code", "ReactionPhase": "phase"}[member]
        if point == "first_release"
        else member
    )
    with pytest.raises(SpecificationError, match=label):
        run(session, world, plan, tmp_path)
    record = load(tmp_path / "d1" / "run-1" / sp.D1_RECORD_FILE)
    assert record["outcome"]["status"] == "error" and record["observed_law"] is None
    assert (
        world.releases == (point == "first_release")
        and world.runs == 0
        and not world.saves
    )


class _DisplayName:
    def __init__(self, name):
        self.name = name

    def __str__(self):
        return self.name


@pytest.mark.parametrize(
    ("collection", "field"),
    [(st._ActiveReactions, "active reactions"), (st._Reactants, "reactants")],
)
@pytest.mark.parametrize(
    "shape",
    [
        "list",
        "tuple",
        "scalar",
        "display_objects",
        "mapping",
        "bool",
        "sentinel",
        "none",
        "bytes",
        "nontext_item",
    ],
)
def test_first_release_requires_real_names_and_classifies_unreadable_shapes(
    tmp_path, monkeypatch, collection, field, shape
):
    plan = make_plan(tmp_path, monkeypatch, run3_acceptance=True)
    session, world = start(plan)
    get = collection.Names.fget

    def names(handle):
        raw = get(handle)
        if world.releases != 1:
            return raw
        if shape == "display_objects":
            return [_DisplayName(name) for name in raw]
        if shape == "mapping":
            return dict.fromkeys(raw)
        if shape == "nontext_item":
            return [*raw[:-1], True]
        return {
            "list": list(raw),
            "tuple": tuple(raw),
            "scalar": raw[0],
            "bool": False,
            "sentinel": -32767,
            "none": None,
            "bytes": b"HDA Catalytic",
        }[shape]

    monkeypatch.setattr(collection, "Names", property(names))
    if shape in ("list", "tuple") or (
        shape == "scalar" and collection is st._ActiveReactions
    ):
        result, _logs = run(session, world, plan, tmp_path)
        observation = load(result.d1_record)["observed_law"]
        assert observation["active_reactions"] == [plan.law.reaction]
        assert observation["law"]["reactants"] == list(plan.law.reactants)
        return
    with pytest.raises(SpecificationError, match=f"after first release {field}"):
        run(session, world, plan, tmp_path)
    record = load(tmp_path / "d1" / "run-1" / sp.D1_RECORD_FILE)
    assert record["outcome"]["status"] == "error" and record["observed_law"] is None
    assert world.releases == 1 and not world.saves and world.runs == 0


def test_run3_accepts_integral_com_codes_and_the_base_components_default_member(
    tmp_path, monkeypatch
):
    plan = make_plan(tmp_path, monkeypatch, run3_acceptance=True)
    session, world = start(plan)
    get = st._KineticReaction.__getattr__

    def read(handle, member):
        value = get(handle, member)
        if member in ("Basis", "ReactionPhase"):
            return float(value)
        if member == "BaseComponent":
            return _DisplayName(value)
        return value

    monkeypatch.setattr(st._KineticReaction, "__getattr__", read)
    result, _logs = run(session, world, plan, tmp_path)
    observed = load(result.d1_record)["observed_law"]["law"]
    assert (observed["phase"], observed["basis_code"], observed["base_component"]) == (
        0,
        3,
        "Toluene",
    )


def test_ordinary_held_read_keeps_its_existing_numeric_tolerance(tmp_path, monkeypatch):
    plan = make_plan(tmp_path, monkeypatch)
    session, world = start(plan)
    get = st._KineticReaction.__getattr__

    def read(handle, member):
        value = get(handle, member)
        return value + 5e-10 if member == "ReactionPhase" and world.held else value

    monkeypatch.setattr(st._KineticReaction, "__getattr__", read)
    result, _logs = run(session, world, plan, tmp_path)
    assert result.status == "ok" and load(result.d1_record)["observed_law"] is None


@pytest.mark.parametrize("bed", ["R-101 Bed 1", "R-101 Bed 2"])
@pytest.mark.parametrize("timing", ["held", "first_release"])
@pytest.mark.parametrize("fault", ["missing", "wrong"])
@pytest.mark.parametrize("partial", [False, True])
def test_run3_rejects_each_beds_failed_set_check_without_fallback(
    tmp_path, monkeypatch, bed, timing, fault, partial
):
    plan = make_plan(
        tmp_path, monkeypatch, run3_acceptance=True, partial_held_stoichiometry=partial
    )
    session, world = start(plan)
    if partial:
        inject_held_stoichiometry(
            monkeypatch, world, {_ADD: _RUN3_MIXED, _ITEM: _RUN3_MIXED}
        )
    get = st._Operation.__getattr__

    def bed_read(op, member):
        if (
            member == "ReactionSet"
            and op._name == bed
            and (world.held if timing == "held" else world.releases == 1)
        ):
            if fault == "missing":
                raise st.StandinComError("set missing")
            return st._ReactionSetRef(world, "Another set")
        return get(op, member)

    monkeypatch.setattr(st._Operation, "__getattr__", bed_read)
    with pytest.raises(SpecificationError):
        run(session, world, plan, tmp_path)
    record = load(tmp_path / "d1" / "run-1" / sp.D1_RECORD_FILE)
    assert record["outcome"]["status"] == "error" and record["observed_law"] is None
    assert world.releases == (0 if timing == "held" else 1) and not world.saves
    if partial:
        for label in (_ADD, _ITEM):
            assert record["law_after_end"][label][_STOICH]["value"] == list(_RUN3_MIXED)
    assert world.accesses.count("reaction_package_manager.ReactionSets.Item.get") == (
        0 if timing == "held" else 1
    )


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
    plan = make_plan(tmp_path, monkeypatch, run3_acceptance=True)
    session, world = start(plan)
    first, _logs = run(session, world, plan, tmp_path)
    assert first.verdict == "waits"
    snapshot = load(first.match_report)["snapshot"]
    record = tmp_path / "oracle_record.json"
    record.write_text(json.dumps(_record_from(snapshot, plan.law)), encoding="utf-8")
    monkeypatch.setattr(sm, "ORACLE_RECORD_PATH", record)
    other = tmp_path / "second"
    other.mkdir()
    plan = make_plan(other, monkeypatch, run3_acceptance=True)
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
    plan = make_plan(third, monkeypatch, run3_acceptance=True)
    session, world = start(plan)
    result, _logs = run(session, world, plan, third)
    failed = load(result.match_report)["failed"]
    assert result.verdict == "failed"
    assert "conversion" in failed and "the reaction set" in failed


@pytest.mark.parametrize(
    ("reference_offset", "expected_verdict"), [(1.5, "pass"), (-0.75, "failed")]
)
def test_partial_held_stoichiometry_compares_the_fresh_law_to_the_oracle(
    tmp_path, monkeypatch, reference_offset, expected_verdict
):
    plan = make_plan(
        tmp_path, monkeypatch, run3_acceptance=True, partial_held_stoichiometry=True
    )
    session, world = start(plan)
    baseline, _ = run(session, world, plan, tmp_path, name="d1/reference")
    snapshot = load(baseline.match_report)["snapshot"]
    written_a = plan.law.A
    tolerance = sp.READ_BACK_REL_TOL * max(1.0, abs(written_a))
    observed_a = written_a + 0.75 * tolerance
    reference_a = written_a + reference_offset * tolerance
    # The observed and written values imply opposite oracle verdicts in both cases.
    assert sp.same_law_value("A", observed_a, written_a)
    expect_match = expected_verdict == "pass"
    assert sp.same_law_value("A", observed_a, reference_a) is expect_match
    assert sp.same_law_value("A", written_a, reference_a) is not expect_match
    synthetic = _record_from(snapshot, dataclasses.replace(plan.law, A=reference_a))
    oracle = tmp_path / "synthetic_oracle.json"
    oracle.write_text(json.dumps(synthetic), encoding="utf-8")
    monkeypatch.setattr(sm, "ORACLE_RECORD_PATH", oracle)

    session, world = start(plan, after_end_law="p16", solving_reads=2)
    inject_held_stoichiometry(
        monkeypatch, world, {_ADD: _RUN3_MIXED, _ITEM: _RUN3_MIXED}
    )
    get = st._KineticReaction.__getattr__

    def read(handle, member):
        value = get(handle, member)
        if (
            member == "ForwardFrequencyFactor"
            and world.releases == 1
            and not world.held
        ):
            return observed_a
        return value

    monkeypatch.setattr(st._KineticReaction, "__getattr__", read)
    result, _ = run(session, world, plan, tmp_path, name="d1/comparison")
    record = load(result.d1_record)
    for label in (_ADD, _ITEM):
        assert record["law_after_end"][label][_STOICH]["value"] == list(_RUN3_MIXED)
    assert record["observed_law"]["law"]["A"] == observed_a
    assert record["law_read_back"]["ForwardFrequencyFactor"] == written_a
    report = load(result.match_report)
    assert result.verdict == report["verdict"] == expected_verdict
    assert report["reaction_set"]["A"] == {
        "d1": observed_a,
        "oracle": reference_a,
        "same": expect_match,
    }
    assert report["failed"] == ([] if expect_match else ["the reaction set"])


_REGISTRATION = "89590dbd-e1e8-4bb6-9335-b34fccacc53a"


@pytest.fixture
def conditioned_material(tmp_path, monkeypatch):
    """Make a complete 208-value private reference from the stand-in's solved case."""
    original = make_plan(
        tmp_path, monkeypatch, run3_acceptance=True, partial_held_stoichiometry=True
    )
    session, world = start(original)
    initial, _ = run(session, world, original, tmp_path, name="d1/fixture")
    snapshot = load(initial.match_report)["snapshot"]
    reference = _record_from(snapshot, original.law)
    tight = reference["acceptance_tolerance"]["per_reading"]["tightened"]
    assert len(tight) == 208
    for index, row in enumerate(tight.values()):
        row["max_abs_from_oracle"] = 0.0 if index < 55 else 0.125
    copy_file = tmp_path / "synthetic_reference.json"
    data = json.dumps(reference).encode()
    copy_file.write_bytes(data)
    monkeypatch.setattr(sx, "_P16_REFERENCE_SHA256", hashlib.sha256(data).hexdigest())
    plan = make_plan(
        tmp_path,
        monkeypatch,
        run3_acceptance=True,
        partial_held_stoichiometry=True,
        conditioned_cs4=True,
    )
    physical_volume = {bed.hysys_name: bed.volume for bed in plan.beds}
    monkeypatch.setattr(
        st._Solver,
        "CanSolve",
        property(lambda solver: not solver._world.held),
        raising=False,
    )

    def volume(operation):
        return st._Var(
            operation._world,
            "pfr",
            "TotalVolume",
            lambda unit: physical_volume[operation._name] if unit == "m3" else None,
        )

    monkeypatch.setattr(st._Operation, "TotalVolume", property(volume), raising=False)
    return plan, copy_file, sp.oracle_match_inputs(reference), physical_volume, snapshot


def _conditioning_evidence(request, oracle, plan, snapshot):
    readings = []
    for label, value in oracle.readings.items():
        band = oracle.tolerances[label]
        readings.append(
            {
                "label": label,
                "observed": value,
                "band": band,
                "saved": {"target": value, "signed_delta": 0.0, "within": True},
            }
        )
    sens = {name: 1.0 for name in ("Flow", "Temp", "Pres", "Comp", "Enth", "VapFrac")}
    section = {
        "readings": readings,
        "controls": {"can_solve": True, "is_solving": False},
        "snapshot": {
            "converged": True,
            "package": "SRK",
            "unknown_streams": [],
            "components": list(plan.d0.component_order),
            "streams": copy.deepcopy(snapshot["streams"]),
            "duties_kW": dict(snapshot["duties_kW"]),
            "reactor": {
                "conversion": snapshot["conversion"],
                "beds": {
                    name: {"T_out_C": bed["outlet_T_C"]}
                    for name, bed in snapshot["beds"].items()
                },
            },
            "column": {"converged": True, "products_known": True},
            "recycles": {
                name: {
                    "ignored": False,
                    "convergence": 1,
                    "max": 100,
                    "sensitivities": sens.copy(),
                }
                for name in plan.recycles
            },
        },
        "problems": [],
    }
    baseline = copy.deepcopy(section)
    departed = next(row for row in baseline["readings"] if row["label"] == "conversion")
    departed["observed"] += 1.0
    baseline["snapshot"]["reactor"]["conversion"] = departed["observed"]
    departed["saved"].update(
        signed_delta=departed["observed"] - departed["saved"]["target"], within=False
    )

    def move(target):
        return {
            "target_C": target,
            "held_read_C": target,
            "read_after_release_C": target,
            "held": False,
            "checkpoint_reached": True,
            "release": {"can_solve": True, "idle_s": 0.5},
            "products_known": True,
            "column_converged": True,
            "recycles": dict.fromkeys(plan.recycles, 1),
            "conversion": 0.82,
            "exits": {bed.hysys_name: 660.0 for bed in plan.beds},
        }

    returned = move(600.0)
    reactor = section["snapshot"]["reactor"]
    returned.update(
        conversion=reactor["conversion"],
        exits={bed: state["T_out_C"] for bed, state in reactor["beds"].items()},
    )
    return sx.ConditioningEvidence(request, baseline, move(605.0), returned, section)


def test_conditioned_recycle_hook_and_reopened_case_use_their_own_observations(
    tmp_path, monkeypatch, conditioned_material
):
    plan, reference, oracle, volumes, raw = conditioned_material
    session, world = start(plan, after_end_law="p16")
    inject_held_stoichiometry(
        monkeypatch,
        world,
        {_ADD: (st.SENTINEL, -1.0, st.SENTINEL, st.SENTINEL), _ITEM: _WRITTEN},
    )
    calls = []

    def condition(owned_session, request):
        assert owned_session is session and request.opened_path == session.case_path
        assert all(world.state[name]["IsIgnored"] is False for name in plan.recycles)
        assert world.releases == 3 and not world.saves
        calls.append(request)
        return _conditioning_evidence(request, oracle, plan, raw)

    cfg = sx.CS4Conditioning(_REGISTRATION, session.case_path, reference, condition)
    result, logs = run(session, world, plan, tmp_path, conditioning=cfg)
    record = load(result.d1_record)
    produced = load(result.match_report)
    assert len(calls) == 1 and (result.status, result.verdict) == ("ok", "pass")
    baseline_reads = record["conditioning"]["baseline"]["readings"]
    assert (
        next(row for row in baseline_reads if row["label"] == "conversion")["saved"][
            "within"
        ]
        is False
    )
    assert record["law_after_end"][_ADD][_STOICH]["value"] == [
        st.SENTINEL,
        -1.0,
        st.SENTINEL,
        st.SENTINEL,
    ]
    assert record["observed_law"]["read_point"] == "after_first_release_quiescence"
    assert produced["observed_law"]["read_point"] == "producer_endpoint"
    assert (
        produced["oracle_record"]
        == produced["oracle_record_read"]["path"]
        == str(reference)
    )
    assert (
        produced["phase"] == "producer"
        and produced["registration_uuid"] == _REGISTRATION
    )
    assert produced["reactor_check"] == sp.reactor_check(
        plan.law, plan.beds, produced["reactor_inputs"]
    )
    assert (
        len(produced["readings"]) == 208
        and sum(row["tolerance"] == 0 for row in produced["readings"]) == 55
    )
    assert len(world.saves) == 1
    session.close()
    reopened = tmp_path / "reopen_check.hsc"
    reopened.write_bytes(result.base_case.read_bytes())
    session.open(reopened)
    bed = plan.beds[0].hysys_name
    volumes[bed] *= 1.05
    world.state[bed]["VoidFraction"] = 0.43
    world.values["duties"]["Q-C-101AB"] += 3
    before = len(world.accesses)
    observed = sx.observe_d1_endpoint(
        session,
        plan,
        registration_uuid=_REGISTRATION,
        run_id=result.d1_record.parent.name,
        opened_path=reopened,
        reference_copy=reference,
        phase="reopened",
        timeouts=TIMEOUTS,
        log=lambda event, row: logs.append((event, row)),
    )
    assert (
        observed["gate"]["status"] == "ok"
        and observed["observed_law"]["read_point"] == "reopened_endpoint"
    )
    assert observed["observed_law"]["case_path"] == str(reopened)
    assert observed["match_report"]["verdict"] == "failed"
    assert "duty_kW:Q-C-101AB" in observed["match_report"]["failed"]
    assert observed["void_fractions"][bed] == 0.43 != produced["void_fractions"][bed]
    geometry = observed["match_report"]["snapshot"]["beds"][bed]
    assert (
        geometry["V_m3"] == volumes[bed]
        and geometry["planned_V_m3"] == plan.beds[0].volume
    )
    assert observed["reactor_check"] == sp.reactor_check(
        plan.law, plan.beds, observed["reactor_inputs"]
    )
    assert observed["reactor_check"]["passed"] and len(world.saves) == 1
    assert all(
        ".put" not in use and "SaveAs" not in use for use in world.accesses[before:]
    )
    assert not list(tmp_path.glob("**/reopened_endpoint*"))
    world.reactions["HDA Catalytic"]["ForwardFrequencyFactor"] *= 2
    changed = sx.observe_d1_endpoint(
        session,
        plan,
        registration_uuid=_REGISTRATION,
        run_id=result.d1_record.parent.name,
        opened_path=reopened,
        reference_copy=reference,
        phase="reopened",
        timeouts=TIMEOUTS,
        log=lambda *a: None,
    )
    mismatch = changed["match_report"]
    assert mismatch["verdict"] == "failed" and len(mismatch["readings"]) == 208
    assert mismatch["reaction_set"]["A"] == {
        "d1": 2 * plan.law.A,
        "oracle": plan.law.A,
        "same": False,
    }
    assert len(world.saves) == 1


def _exercise_changed_endpoint(material, tmp_path, phase, change, events):
    """Apply a stand-in change after first release, to exactly one measured endpoint."""
    plan, reference, oracle, _, raw = material
    session, world = start(plan)

    def condition(session, request):
        evidence = _conditioning_evidence(request, oracle, plan, raw)
        if phase == "producer":
            change(session, world)
        return evidence

    def journal(event, row):
        if event == "d1_endpoint_partial":
            events.append(json.loads(json.dumps(row, allow_nan=False)))

    result = sx.run_d1(
        session,
        plan,
        out_dir=tmp_path / "d1/run-1",
        timeouts=TIMEOUTS,
        log=journal,
        sleep=world.clock.sleep,
        clock=world.clock,
        conditioning=sx.CS4Conditioning(
            _REGISTRATION, session.case_path, reference, condition
        ),
    )
    if phase == "producer":
        return load(result.match_report)
    assert result.verdict == "pass"
    session.close()
    opened = tmp_path / "reopened.hsc"
    opened.write_bytes(result.base_case.read_bytes())
    session.open(opened)
    change(session, world)
    endpoint = sx.observe_d1_endpoint(
        session,
        plan,
        phase=phase,
        registration_uuid=_REGISTRATION,
        opened_path=opened,
        run_id=result.d1_record.parent.name,
        reference_copy=reference,
        timeouts=TIMEOUTS,
        log=journal,
    )
    return endpoint["match_report"]


@pytest.mark.parametrize("phase", ["producer", "reopened"])
@pytest.mark.parametrize("departure", ["law", "one bed", "both beds"])
def test_attributable_endpoint_mismatch_retains_all_208_readings(
    tmp_path, conditioned_material, phase, departure
):
    plan = conditioned_material[0]
    expected_sets = {bed.hysys_name: plan.set_name for bed in plan.beds}

    def change(_session, world):
        if departure == "law":
            world.reactions[plan.law.reaction]["ForwardFrequencyFactor"] *= 2
        else:
            beds = plan.beds[:1] if departure == "one bed" else plan.beds
            for bed in beds:
                expected_sets[bed.hysys_name] = "different attachment"
                world.state[bed.hysys_name]["ReactionSet"] = "different attachment"

    events = []
    report = _exercise_changed_endpoint(
        conditioned_material, tmp_path, phase, change, events
    )
    assert not events and report["verdict"] == "failed"
    assert len(report["readings"]) == 208 and all(
        row["result"] == "within" for row in report["readings"]
    )
    assert report["observed_law"]["bed_sets"] == expected_sets
    assert report["bed_sets"] == {
        bed: {"d1": value, "oracle": plan.set_name, "same": value == plan.set_name}
        for bed, value in expected_sets.items()
    }
    if departure == "law":
        assert report["reaction_set"]["A"] == {
            "d1": 2 * plan.law.A,
            "oracle": plan.law.A,
            "same": False,
        }
        assert report["failed"] == ["the reaction set"]
    else:
        assert report["failed"] == [
            f"{b}.ReactionSet"
            for b, name in expected_sets.items()
            if name != plan.set_name
        ]
    initial = load(tmp_path / "d1/run-1" / sp.D1_RECORD_FILE)["observed_law"]
    assert (
        initial["read_point"] == "after_first_release_quiescence"
        and initial["law"]["A"] == plan.law.A
    )
    assert all(name == plan.set_name for name in initial["bed_sets"].values())


@pytest.mark.parametrize("phase", ["producer", "reopened"])
@pytest.mark.parametrize(
    "fault",
    ["unidentified law", "unreadable law", "snapshot", "reactor_check", "comparison"],
)
def test_late_endpoint_failure_journals_only_reached_observations(
    tmp_path, monkeypatch, conditioned_material, phase, fault
):
    plan, _, _, volumes, _ = conditioned_material

    def change(_session, world):
        if fault == "unidentified law":
            world.reaction_sets[plan.set_name].append("another active reaction")
        elif fault == "unreadable law":
            world.reactions[plan.law.reaction]["ForwardFrequencyFactor"] = math.inf
        elif fault == "snapshot":
            volumes[plan.beds[1].hysys_name] = -1.25
        else:

            def abort(*args, **kwargs):
                raise sx.SessionTimeout(f"interrupted {fault}")

            monkeypatch.setattr(
                sx, "match_report" if fault == "comparison" else "reactor_check", abort
            )

    events = []
    with pytest.raises((SpecificationError, sx.SessionTimeout)) as raised:
        _exercise_changed_endpoint(
            conditioned_material, tmp_path, phase, change, events
        )
    assert len(events) == 1
    event = events[0]
    stage = "law" if fault.endswith(" law") else fault
    assert (
        event["phase"],
        event["registration_uuid"],
        event["run_id"],
        event["failed_at"],
    ) == (phase, _REGISTRATION, "run-1", stage)
    assert event["opened_path"] and event["error"] == {
        "type": type(raised.value).__name__,
        "message": str(raised.value),
    }
    seen = event["observations"]
    assert seen["gate"]["status"] == "ok"
    law = seen["observed_law"]
    assert law["read_point"] == f"{phase}_endpoint"
    if stage == "law":
        assert set(seen) == {"gate", "observed_law"}
        if fault == "unidentified law":
            assert (
                law["active_reactions"]
                == [plan.law.reaction, "another active reaction"]
                and "law" not in law
            )
        else:
            assert law["law"]["A"] == "inf"
    else:
        assert all(name == plan.set_name for name in law["bed_sets"].values())
        assert set(seen["void_fractions"]) == {bed.hysys_name for bed in plan.beds}
        assert plan.beds[0].inlet in seen["reactor_inputs"]
        if stage == "snapshot":
            assert seen["snapshot"]["beds"][plan.beds[1].hysys_name]["V_m3"] == -1.25
            assert "conversion" not in seen["snapshot"]
        else:
            assert len(sp.snapshot_readings(seen["snapshot"])) == 208
        assert ("reactor_check" in seen) == (stage == "comparison")
        assert "match_report" not in seen
    if phase == "producer":
        incomplete = load(tmp_path / "d1/run-1" / sp.MATCH_REPORT_FILE)
        assert (
            incomplete["verdict"] == "incomplete"
            and incomplete["base_case_saved"] is True
        )


@pytest.mark.parametrize(
    ("phase", "stage"), [("producer", "save"), ("reopened", "entry")]
)
def test_endpoint_stops_before_evidence_it_could_not_read(
    tmp_path, conditioned_material, phase, stage
):
    def change(session, world):
        if stage == "save":
            use = "simulation_case.SaveAs.call"
            world.fail_at[use] = ("raise", world.accesses.count(use) + 1)
        else:
            world.held = True

    events = []
    with pytest.raises((st.StandinComError, SpecificationError)):
        _exercise_changed_endpoint(
            conditioned_material, tmp_path, phase, change, events
        )
    assert len(events) == 1 and events[0]["failed_at"] == stage
    seen = events[0]["observations"]
    if stage == "save":
        assert set(seen) == {"gate"} and seen["gate"]["status"] == "ok"
        assert (
            load(tmp_path / "d1/run-1" / sp.MATCH_REPORT_FILE)["base_case_saved"]
            is False
        )
    else:
        assert not seen


@pytest.mark.parametrize("missing", ["Hydrogen", "Toluene"])
def test_single_missing_flow_keeps_siblings_and_all_computable_values(
    tmp_path, monkeypatch, conditioned_material, missing
):
    plan, _, _, _, nominal = conditioned_material
    selected = plan.reactor_feeds[0]
    order = plan.d0.component_order

    def change(_session, _world):
        original = st._Stream.ComponentMolarFlowValue.fget

        def vector(stream):
            actual = list(original(stream))
            if stream._name == selected:
                actual[order.index(missing)] = st.SENTINEL
            return tuple(actual)

        monkeypatch.setattr(st._Stream, "ComponentMolarFlowValue", property(vector))

    events = []
    report = _exercise_changed_endpoint(
        conditioned_material, tmp_path, "reopened", change, events
    )
    assert report["verdict"] == "incomplete"
    actual = report["snapshot"]["streams"][selected]["flows_kgmole_h"]
    assert actual == {
        name: None if name == missing else value
        for name, value in nominal["streams"][selected]["flows_kgmole_h"].items()
    }
    expected_conversion = (
        None if missing == plan.law.base_component else nominal["conversion"]
    )
    assert report["snapshot"]["conversion"] == expected_conversion
    missing_readings = {
        row["reading"] for row in report["readings"] if row["d1"] is None
    }
    assert missing_readings == {f"stream:{selected}:flow:{missing}"} | (
        {"conversion"} if expected_conversion is None else set()
    )
    assert (
        len(report["readings"]) == 208
        and len(events) == 1
        and events[0]["failed_at"] == "comparison"
    )
    assert events[0]["observations"]["match_report"]["verdict"] == "incomplete"


@pytest.mark.parametrize(
    "fault",
    [
        "empty_hook",
        "other_request",
        "same_snapshot",
        "bad_controls",
        "missing_reading",
        "wrong_reading",
        "wrong_raw_snapshot",
        "wrong_band",
        "wrong_setpoint",
        "bad_recycle",
        "hot_held",
        "hot_interrupted",
        "hot_column",
        "return_read",
        "return_release",
        "return_conversion_contradicts",
        "return_bed_1_contradicts",
        "return_bed_2_contradicts",
        "tracked_hold",
        "return_busy",
        "native_held",
        "wrong_case",
        "missing_law",
        "hook_timeout",
    ],
)
def test_incomplete_or_wrong_conditioning_never_reaches_gate_or_save(
    tmp_path, monkeypatch, conditioned_material, fault
):
    plan, reference, oracle, _, raw = conditioned_material
    session, world = start(plan)

    def condition(session, request):
        evidence = _conditioning_evidence(request, oracle, plan, raw)
        if fault == "hook_timeout":
            raise sx.SessionTimeout("condition timeout")
        if fault == "empty_hook":
            return True
        if fault == "other_request":
            return dataclasses.replace(evidence, request=dataclasses.replace(request))
        if fault == "same_snapshot":
            return dataclasses.replace(evidence, returned=evidence.baseline)
        if fault == "bad_controls":
            evidence.baseline["problems"].append("wrong geometry")
        if fault == "missing_reading":
            evidence.baseline["readings"].pop()
        if fault == "wrong_raw_snapshot":
            evidence.returned["snapshot"]["reactor"]["conversion"] += 0.1
        if fault == "wrong_reading":
            evidence.returned["readings"][2]["observed"] = st.SENTINEL
        if fault == "wrong_band":
            evidence.returned["readings"][0]["band"] = 1.0
        if fault == "wrong_setpoint":
            evidence.baseline["snapshot"]["streams"]["Heated Feed"]["T_C"] = 603.0
        if fault == "bad_recycle":
            evidence.baseline["snapshot"]["recycles"]["RCY-2"]["sensitivities"][
                "Temp"
            ] = 10
        if fault == "hot_held":
            evidence.hot_move["held_read_C"] = 600.0
        if fault == "hot_interrupted":
            evidence.hot_move["checkpoint_reached"] = False
        if fault == "hot_column":
            evidence.hot_move["column_converged"] = False
        if fault == "return_read":
            evidence.return_move["read_after_release_C"] = None
        if fault == "return_release":
            evidence.return_move["release"]["can_solve"] = False
        if fault == "return_conversion_contradicts":
            evidence.return_move["conversion"] = math.nextafter(
                evidence.return_move["conversion"], math.inf
            )
        if fault in ("return_bed_1_contradicts", "return_bed_2_contradicts"):
            bed = plan.beds[int(fault == "return_bed_2_contradicts")].hysys_name
            evidence.return_move["exits"][bed] = math.nextafter(
                evidence.return_move["exits"][bed], math.inf
            )
        if fault == "tracked_hold":
            session.hold()
        if fault == "return_busy":
            world.solving_reads = 1
        if fault == "native_held":
            world.held = True
        if fault == "wrong_case":
            session.open(tmp_path / "other.hsc")
        return evidence

    if fault == "missing_law":
        monkeypatch.setattr(sx, "_first_release_law", lambda _run: None)
    cfg = sx.CS4Conditioning(_REGISTRATION, session.case_path, reference, condition)
    with pytest.raises((SpecificationError, sx.SessionTimeout)):
        run(session, world, plan, tmp_path, conditioning=cfg)
    out = tmp_path / "d1" / "run-1"
    record = load(out / sp.D1_RECORD_FILE)
    assert record["outcome"]["status"] == "error"
    if fault in ("return_busy", "native_held", "tracked_hold"):
        trajectory = record["conditioning"]
        assert trajectory["registration_uuid"] == _REGISTRATION
        assert [trajectory[key]["target_C"] for key in ("hot_move", "return_move")] == [
            605,
            600,
        ]
        assert (
            len(trajectory["returned"]["readings"])
            == len(trajectory["baseline"]["readings"])
            == 208
        )
    elif "contradicts" in fault:
        assert "contradicts" in str(record["outcome"])
        assert record["conditioning"] is None
    assert not (out / sp.GATE_RECORD_FILE).exists() and not world.saves


@pytest.mark.parametrize(
    "fault",
    [
        "missing",
        "wrong_profile",
        "wrong_path",
        "bad_uuid",
        "wrong_copy",
        "no_copy",
        "unregistered_close_order",
    ],
)
def test_run6_refuses_invalid_preflight_before_com_or_output(
    tmp_path, conditioned_material, fault
):
    plan, reference, oracle, _, raw = conditioned_material
    session, world = start(plan)
    cfg = sx.CS4Conditioning(
        _REGISTRATION,
        session.case_path,
        reference,
        lambda _s, r: _conditioning_evidence(r, oracle, plan, raw),
    )
    if fault == "missing":
        cfg = None
    if fault == "wrong_profile":
        key = {
            **plan.inputs["base_key_inputs"],
            "d1_version": sp.CS4_PARTIAL_STOICH_VERSION,
        }
        plan = dataclasses.replace(plan, inputs={**plan.inputs, "base_key_inputs": key})
    if fault == "wrong_path":
        cfg = dataclasses.replace(cfg, opened_path=tmp_path / "another.hsc")
    if fault == "bad_uuid":
        cfg = dataclasses.replace(cfg, registration_uuid="other")
    if fault == "wrong_copy":
        reference.write_text("{}", encoding="utf8")
    if fault == "no_copy":
        cfg = dataclasses.replace(cfg, reference_copy=None)
    if fault == "unregistered_close_order":
        plan = dataclasses.replace(plan, blocks=plan.blocks[:-2])
    with pytest.raises(SpecificationError):
        run(session, world, plan, tmp_path, conditioning=cfg)
    assert world.accesses == [] and not (tmp_path / "d1" / "run-1").exists()


def test_reopened_failed_gate_stops_before_a_law_read_or_any_save(
    tmp_path, monkeypatch, conditioned_material
):
    plan, reference, _, _, _ = conditioned_material
    earlier = make_plan(
        tmp_path, monkeypatch, run3_acceptance=True, partial_held_stoichiometry=True
    )
    session, world = start(earlier)
    result, _ = run(session, world, earlier, tmp_path)
    session.close()
    opened = tmp_path / "reopen_check.hsc"
    opened.write_bytes(result.base_case.read_bytes())
    session.open(opened)
    world.recycle_results["RCY-1"] = 3
    before = len(world.accesses)
    events = []
    endpoint = sx.observe_d1_endpoint(
        session,
        plan,
        phase="reopened",
        run_id="run-1",
        opened_path=opened,
        registration_uuid=_REGISTRATION,
        reference_copy=reference,
        timeouts=TIMEOUTS,
        log=lambda event, row: (
            events.append(row) if event == "d1_endpoint_partial" else None
        ),
    )
    assert len(events) == 1 and events[0]["failed_at"] == "gate"
    assert events[0]["observations"] == {"gate": endpoint["gate"]}
    assert endpoint["gate"]["failure_label"] in events[0]["error"]["message"]
    assert endpoint["gate"]["status"] != "ok" and endpoint["gate"]["failure_label"]
    for key in (
        "observed_law",
        "reactor_inputs",
        "void_fractions",
        "reactor_check",
        "match_report",
    ):
        assert endpoint[key] is None
    assert len(world.saves) == 1 and all(
        ".put" not in use and "ReactionSets.Item" not in use and "SaveAs" not in use
        for use in world.accesses[before:]
    )
    assert (
        plan.deadline_total(TIMEOUTS)
        == earlier.deadline_total(TIMEOUTS) + TIMEOUTS.read_s
    )


@pytest.mark.parametrize(
    "original_name",
    ["probe16_cs4_oracle.json", "probe16_cs4_oracle.hsc", "probe11_cs4_oracle.hsc"],
)
def test_conditioned_reference_refuses_aliases_of_protected_files(
    tmp_path, monkeypatch, conditioned_material, original_name
):
    _, reference, _, _, _ = conditioned_material
    monkeypatch.setattr(sx, "FORK_ROOT", tmp_path)
    protected = tmp_path / "tools/hysys_probes/results" / original_name
    protected.parent.mkdir(parents=True)
    protected.write_bytes(reference.read_bytes())
    alias = tmp_path / "alias.json"
    alias.write_bytes(b"not a numerical reference")
    # Simulate two names for the same NTFS file without requiring hardlink permission.
    path_type = type(alias)
    stat = path_type.stat
    monkeypatch.setattr(
        path_type,
        "stat",
        lambda path, **kwargs: stat(protected if path == alias else path, **kwargs),
    )
    with pytest.raises(SpecificationError, match="distinct"):
        sx._conditioned_oracle(alias)


def test_no_observation_cannot_be_replaced_by_a_matching_planned_law(
    tmp_path, monkeypatch
):
    noevidence = make_plan(tmp_path, monkeypatch)
    session, world = start(noevidence)
    first, _logs = run(session, world, noevidence, tmp_path)
    snapshot = load(first.match_report)["snapshot"]
    oracle = tmp_path / "synthetic_oracle.json"
    oracle.write_text(
        json.dumps(_record_from(snapshot, noevidence.law)), encoding="utf-8"
    )
    monkeypatch.setattr(sm, "ORACLE_RECORD_PATH", oracle)
    for run3, partial, name in (
        (False, False, "ordinary"),
        (True, False, "run3"),
        (True, True, "partial"),
    ):
        case = tmp_path / name
        case.mkdir()
        plan = make_plan(
            case, monkeypatch, run3_acceptance=run3, partial_held_stoichiometry=partial
        )
        if run3:
            monkeypatch.setattr(sx, "_first_release_law", lambda _run: None)
        session, world = start(plan)
        result, _logs = run(session, world, plan, case)
        assert (result.status, result.verdict) == ("failed", "incomplete")
        record = load(result.d1_record)
        assert record["observed_law"] is None
        assert record["d1_version"] == record["inputs"]["base_key_inputs"]["d1_version"]
        assert "the reaction set: not compared" in load(result.match_report)["failed"]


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
