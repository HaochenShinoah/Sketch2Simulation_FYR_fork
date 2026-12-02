"""D1, the specification writer, by its protocol: the plan (milestone M1, case cs4).

Plan section 5, row D1 ("convergence by protocol"); MANIFEST_SCHEMAS.md section 2 ("What
D0 and D1 do with it"); M1_RUN_PLAN.md section 4 (run 3). D1 takes the case that D0
completed and the spec manifest, writes the specification by a protocol, builds the
catalytic reaction set, runs T-101, closes RCY-1 and then RCY-2, has D1.1 gate the result
(stage 1 only) and saves ``base.hsc``. This module is the pure part: it reads and checks
the inputs and builds the protocol as plan data, before HYSYS starts. The COM part,
:mod:`~sketch2sim.optim.specification_exec`, runs the plan over a started
``HysysSession``, on the completed case that run 3's caller has reopened.

The renderings are the orchestrator's answers of 2026-11-28 to session F2's brief
(``orch_decisions_f2_d1.md`` in the round's notes folder), decided in auto mode under
Haochen's delegation of 2026-11-27, for his confirmation. No document records them yet.
Each default sits in one named place below, and the code reads it from there.

What the module holds:

* :func:`plan_d1`, the planner. It refuses, naming every problem: a manifest that is
  not ready (``spec_manifest.check_ready``; on cs4 nothing waits since the oracle's
  record gave the two bed volumes); an unset rate basis (:data:`HYSYS_RATE_BASIS`); a d0
  record that lacks or
  contradicts what D1 needs; a member table that the registry no longer verifies; a
  completed case whose sha256 is not the record's. Otherwise it returns the plan
  (:class:`D1Plan`), the protocol's steps 1 to 9 as data (:class:`Block`).
* :func:`hysys_law`, the kinetics record as HYSYS's values on either basis.
* :func:`read_d0_record`, the one reader of ``d0_record.json``.
* :func:`gate_inputs`, :func:`invariant_reads` and :func:`molecular_weights`, what
  D1.1 takes at the base-case build.
* :data:`MEMBERS`, the table of the COM members D1 uses; :data:`FIRST_EXECUTIONS_RUN3`;
  :func:`check_members`.
* :func:`reactor_check` and :func:`match_report`, on plain values.
* :func:`validator_arguments`, the plain keyword arguments of ``basis_check.validate``.
* :class:`D1Timeouts`, every deadline, each a required field; :func:`d1_out_dir`.

A use of a COM member is written as the registry writes its ids, ``object.member.access``,
with the member path that the code calls (a RealVariable's ``Temperature.SetValue`` is
one use, ``material_stream.Temperature.SetValue.call``). A use that is made under a
condition other uses of it are not is told apart by a qualifier after ``@``. Its row in
:data:`MEMBERS` (session B2's form, ``completion_exec.MEMBERS``, with three statuses)
names the registry entry that verifies it, suffix included, and copies that entry's
condition: the use's own entry where the registry holds one whose condition D1 meets,
and, for the reads that D1.1 shares, the entries ``d_gate_handback.md`` section 8 names
(a RealVariable's ``IsKnown`` and ``GetValue`` through ``real_variable.*``). Every other
use is ``recorded`` (a probe executed it, and its record shows the result) or
``first_execution``, as Appendix A of F2's brief has them (decision 2 took it as the
table's draft), and stands on :data:`FIRST_EXECUTIONS_RUN3`.

It imports :mod:`~sketch2sim.optim.spec_manifest` and :mod:`~sketch2sim.optim.gate` and,
read only, the registry of ``sketch2sim.optim.hysys``,
:mod:`~sketch2sim.optim.reactor` and :mod:`~sketch2sim.optim.design_basis`; nothing of
session B's modules and nothing of ``basis_check``. It reads no file but the completed
case it hashes, starts nothing and writes nothing. The plan holds the manifest's and the
gate's models as their modules give them (frozen against reassignment; the dicts inside
them are not copied again), and D1 only reads them.
"""

from __future__ import annotations

import dataclasses
import hashlib
import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from types import MappingProxyType
from typing import Any, NamedTuple

from . import gate, reactor, spec_manifest
from .design_basis import DesignBasis
from .design_basis import Reaction as BasisReaction
from .hysys.com_facts import Registry
from .spec_manifest import (
    Column,
    PlainUnit,
    Reactor,
    Recycle,
    SpecManifest,
    SpecManifestError,
    Tee,
)

__all__ = [
    "ATOMIC_WEIGHTS",
    "BASE_CASE_FILE",
    "BASE_CASE_SENSITIVITY",
    "BASIS_CODES",
    "BED_SET_HANDLE",
    "BED_SET_HANDLES",
    "COLUMN_RETRIES",
    "CS4_CONDITIONED_VERSION",
    "CS4_PARTIAL_STOICH_VERSION",
    "CONDENSER",
    "D0_STAGE2B_KEYS",
    "D1_DIR",
    "D1_RECORD_FILE",
    "D1_VERSION",
    "ESTIMATE_FLOW_UNIT",
    "FIRST_EXECUTIONS_RUN3",
    "FORMULAS",
    "GATED_MANIFEST_FILE",
    "GATE_RECORD_FILE",
    "GOAL_INTERNAL_FACTORS",
    "HYSYS_BASIS_UNITS",
    "HYSYS_RATE_BASIS",
    "IS_IGNORED_KINDS",
    "K0_UNITS",
    "KIND_OF_TYPE",
    "LAW_MEMBERS",
    "LOOKUP_WORDS",
    "MATCH_READINGS",
    "MATCH_REPORT_FILE",
    "MATCH_TOLERANCE_STATISTIC",
    "ORACLE_LAW_MEMBERS",
    "ORACLE_LAW_VECTORS",
    "ORACLE_STATISTIC_FIELD",
    "ORACLE_TOLERANCE_SET",
    "OracleInputs",
    "MEMBERS",
    "RATE_BASES",
    "RUN3_D1_VERSION",
    "REACTION_SET_CALLS",
    "REACTION_SET_FIRST",
    "REACTOR_CHECK_BAND",
    "READ_BACK_REL_TOL",
    "RUN_1C_OUTCOMES",
    "SENSITIVITY_MEMBERS",
    "SOLVE_ORDER_WORDS",
    "TRAY_SECTION",
    "WRITE_UNITS",
    "Activate",
    "AddTemperatureSpec",
    "Band",
    "BedGeometry",
    "BedPlan",
    "BedSet",
    "Block",
    "BuildReactionSet",
    "Check",
    "ColumnTest",
    "D0Record",
    "D1Plan",
    "D1Timeouts",
    "Goal",
    "Hold",
    "HysysLaw",
    "MemberCheck",
    "MemberRow",
    "ReadGoals",
    "RecycleTest",
    "Release",
    "Segments",
    "SpecificationError",
    "Tag",
    "Target",
    "TeeSplits",
    "Write",
    "check_members",
    "d1_out_dir",
    "gate_inputs",
    "hysys_law",
    "invariant_reads",
    "listed_readings",
    "match_report",
    "oracle_match_inputs",
    "molecular_weights",
    "plan_d1",
    "reactor_check",
    "read_d0_record",
    "same_law_value",
    "same_value",
    "snapshot_readings",
    "use_parts",
    "validator_arguments",
]


class SpecificationError(ValueError):
    """D1 refuses an input, or a read-back or a start state differs (D1's error exit);
    ``problems`` lists each problem. A single string is one problem."""

    def __init__(self, problems: str | Sequence[str]) -> None:
        if isinstance(problems, str):
            problems = (problems,)
        self.problems: tuple[str, ...] = tuple(str(p) for p in problems)
        super().__init__("; ".join(self.problems))

    def __reduce__(self) -> tuple[type[SpecificationError], tuple[tuple[str, ...]]]:
        return (type(self), (self.problems,))


# -- the defaults decided in auto mode, each in one named place ----------------------------

D1_VERSION = "m1-d1-2"
"""The version constant of D1's code, bumped by hand when a code change can change a
base case (schemas section 12, "a version constant of the build code"). Recorded among
the base key's inputs (point 9)."""

RUN3_D1_VERSION = "m1-d1-2-run3"
"""The explicit cs4 acceptance protocol creates and attaches a different simulator reaction."""

CS4_PARTIAL_STOICH_VERSION = "m1-d1-2-cs4-partial-held-stoich"
"""The cs4 profile permitting partial held stoichiometry, approved after Run 3."""

CS4_CONDITIONED_VERSION = "m1-d1-3-cs4-conditioned-reopen"
"""Run 6 alone closes both recycles, conditions the case and checks its saved bytes."""


D1_DIR = "d1"
"""D1's outputs lie in ``d1/<run_id>/`` below the run folder (point 9: an interim,
parked for Haochen; schemas section 12 places them under ``base/<base key>/``). The
folder is refused if it exists, and nothing is deleted (:func:`d1_out_dir`)."""

BASE_CASE_FILE = "base.hsc"
GATE_RECORD_FILE = "gate_record.json"
MATCH_REPORT_FILE = "match_report.json"
D1_RECORD_FILE = "d1_record.json"
GATED_MANIFEST_FILE = "spec_manifest.json"
"""The files of ``d1/<run_id>/`` (point 9). The manifest D1 built from is copied there as
M1's gated manifest, beside ``base.hsc``, when stage 1 passes (no D1.2 at M1)."""

HYSYS_RATE_BASIS: str | None = "concentration"
"""The basis on which D1 writes the kinetic law: ``"concentration"`` (HYSYS's ``Basis``
3) or ``"partial_pressure"`` (``Basis`` 2) (point 3). Its rule is run plan section 2.1,
item 1: "The oracle takes the concentration basis if it passes, else the
partial-pressure basis if that passes". Copied by hand from the oracle's record
(probe 16, run 1e, stamp 20261129_203638), its key ``hysys_rate_basis.value``: both
bases passed in part 0, and the oracle took the concentration basis. A test checks it
against the record. While it is None, :func:`plan_d1` refuses."""

RATE_BASES: tuple[str, ...] = ("concentration", "partial_pressure")
BASIS_CODES: Mapping[str, int] = MappingProxyType(
    {"concentration": 3, "partial_pressure": 2}
)
"""HYSYS's ``Basis`` per rate basis: 3 is ``rbMolarConcBasis``, 2 ``rbPartialPressBasis``
(facts file sections 12 and 18)."""

HYSYS_BASIS_UNITS: Mapping[str, tuple[str, str]] = MappingProxyType(
    {
        "concentration": ("kgmole/m3", "kgmole/m3-s"),
        "partial_pressure": ("kPa", "kgmole/m3-s"),
    }
)
"""What ``BasisUnits`` and ``RateUnits`` must read once ``Basis`` is written (probes 10
and 14). Any other reading is the error exit: no table of units is needed at M1."""

K0_NAME, E_OVER_R_NAME = "k0", "E_over_R"
"""The constants of a parameter set that D1 converts: the frequency factor and the
activation temperature (the cs4 record, Turton's Problem 13.11)."""

K0_UNITS: Mapping[float, str] = MappingProxyType({1.5: "m^1.5 kmol^-0.5 s^-1"})
"""The unit the record must give k0 in, by the sum of the law's orders: on the
concentration basis, (kmol/m3)^(1 - n) / s. Only n = 1.5 (cs4) is accepted at M1."""

E_OVER_R_UNIT = "K"
VAPOUR_PHASE = 0
"""``ReactionPhase`` 0 is ``ptVapourPhase``, written last (probe 10)."""

COLUMN_RETRIES = 0
"""How many times a column that still fails on its final specifications is run again
from its start-up specifications (point 1): 0 at M1, since row D1 names no retry (an
interim against the oracle's sequence, probe 14's part 2 and probe 18, which make one;
for Haochen's ruling). The column tests read it. The one ``cf.Run()`` that plan section
7.1 makes after a release is not a retry."""

READ_BACK_REL_TOL = 1e-9
"""A value read back agrees with the one written within this relative difference
(|a - b| <= tol * max(1, |b|)); so does the law read back with the law written."""

BASE_CASE_SENSITIVITY = 1.0
"""The recycles' six sensitivities at the base case (probe 11, ``hysys_cs4_oracle.py``
lines 91, 92 and 729); the manifest's ``sensitivities`` is prose."""

SENSITIVITY_MEMBERS: tuple[str, ...] = (
    "FlowSensitivityValue",
    "TempSensitivityValue",
    "PresSensitivityValue",
    "CompSensitivityValue",
    "EnthSensitivityValue",
    "VapFracSensitivityValue",
)


class Band(NamedTuple):
    """The reactor check's band: kelvin on the exit temperature, and the conversion."""

    kelvin: float
    conversion: float


REACTOR_CHECK_BAND = Band(1.0, 0.005)
"""The band of the reactor module's check (point 6): probe 14's part 0, run plan
section 2 ("within 1 K and 0.5 points") and section 2.1, item 1."""

ESTIMATE_FLOW_UNIT = "kgmole/h"
"""The unit of a tear estimate's ``molar_flow``, which the block gives without one
(point 4): schemas section 2's example and probe 11's write of 801.4 kgmole/h. D1 writes
each estimate's flow in this unit."""

ATOMIC_WEIGHTS: Mapping[str, float] = MappingProxyType(
    {"H": 1.008, "C": 12.011, "N": 14.007, "O": 15.999}
)
"""IUPAC's abridged standard atomic weights, as ``tests/optim/test_gate.py`` uses them."""

FORMULAS: Mapping[str, tuple[tuple[str, int], ...]] = MappingProxyType(
    {
        "Toluene": (("C", 7), ("H", 8)),
        "Hydrogen": (("H", 2),),
        "Methane": (("C", 1), ("H", 4)),
        "Benzene": (("C", 6), ("H", 6)),
    }
)
"""The closed table of formulas by HYSYS component name (point 5). A component outside
it is refused before the case opens."""

SOLVE_ORDER_WORDS: tuple[str, str, str] = (
    "D0 completion",
    "feeds",
    "tears as fixed feeds",
)
"""The closed parse of ``solve_order`` (point 1): an item is one of these three words, a
key of ``units`` or ``close:<id>``; the text from " (" on is ignored. The first word is
D0's and skipped, the second writes the feeds, the third the tear estimates; any other
item is refused before the case opens."""

CLOSE_PREFIX = "close:"
TRAY_SECTION = "Main Tower"
"""The tray section of a column flowsheet, as the fork's template names it (probes 11
and 13; ``completion_exec.TRAY_SECTION``)."""
CONDENSER = "Condenser"

D0_STAGE2B_KEYS: tuple[str, ...] = ("completed_case", "recycles", "columns", "tags")
"""The keys of ``d0_record.json`` that D0's stage 2b adds (point 4); the reader requires
them. B2's tracked sample holds them (``b2_stage2b_handback.md`` section 3), and the
pinning test reads the sample alone."""

GOAL_INTERNAL_FACTORS: Mapping[str | None, float] = MappingProxyType(
    {None: 1.0, "C": 1.0, "kgmole/h": 1.0 / 3600.0}
)
"""``GoalValue`` reads a goal in HYSYS's internal units (probe 11's log: 105.6 kgmole/h
reads 0.029333, 80 C reads 80.0): the factor from a goal's unit to that reading. A goal
in another unit is refused before the case opens."""

KIND_OF_TYPE: Mapping[str, str] = MappingProxyType(
    {
        "heaterop": "heater",
        "coolerop": "cooler",
        "pumpop": "pump",
        "compressor": "compressor",
        "flashtank": "vessel",
        "tankop": "vessel",
        "mixerop": "mixer",
        "teeop": "tee",
        "pfreactorop": "pfr",
        "distillation": "column",
        "recycle": "recycle",
    }
)
"""The registry's object kind of each TypeName D1 meets on cs4; another is refused."""

WRITE_UNITS: Mapping[str, str] = MappingProxyType(
    {"temperature": "C", "pressure": "kPa", "molar_flow": "kgmole/h"}
)
"""The one unit D1 writes each kind of stream value in (the units of probe 11's writes);
a manifest value in another unit is refused."""

MATCH_READINGS: tuple[str, ...] = ("conversion", "bed_exit_T_C", "stream", "duty_kW")
"""The readings run plan section 4 names for the match (point 7), as rules that
:func:`listed_readings` expands, in this order, over D1's snapshot and the oracle's
readings: the conversion; each bed's exit temperature; every stream's T, P, flow and
component flows; every duty."""

MATCH_TOLERANCE_STATISTIC = "largest_distance_at_sensitivity_1"
"""The statistic of part 8's record taken as each reading's tolerance (point 7): the
largest distance from the oracle's value at sensitivity 1, the base case's
sensitivity. Decided in auto mode; no number is set until P16's record exists."""

REACTION_SET_CALLS: tuple[str, ...] = (
    "StartBasisChange",
    "ReactionSets.Add",
    "Reactions.Add",
    "Reactants.Add",
    "ReactantStoichCoefValue",
    "ComponentForwardOrderValue",
    "ComponentReverseOrderValue",
    "ActiveReactions.Add",
    "ActiveReactions.Names read back",
    "orders read again",
    "Basis",
    "BasisUnits and RateUnits",
    "the six Arrhenius parameters",
    "ReactionPhase",
    "AssociateFluidPackage",
    "EndBasisChange",
    "after EndBasisChange: the package's and the case's sets, the law read again",
)
"""The calls of ``specification_exec.build_reaction_set``, in order: probe 10's order
(facts file section 12), each write read back, the orders read again after the
activation and written again when it changed them (probe 14's ``add_kinetic``); after
``EndBasisChange``, with the solver still held, the association and the law read again,
through the handle ``Reactions.Add`` returned and through a fresh ``Reactions.Item``
(run 1c read the law otherwise there: :data:`RUN_1C_OUTCOMES`)."""

RUN_1C_OUTCOMES: Mapping[str, str] = MappingProxyType(
    {
        "every step passes and step 4 converges": "nothing changes; the calls stop being "
        "first executions once session A2 records them",
        "the release returns unconverged, or a recycle reads MaxIterations": "nothing "
        "changes in the block; D1's release and column steps are under deadlines",
        "a deadline in the release": "D1's release may stall too and ends in timeout; "
        "P16's remedy is copied into build_reaction_set",
        "3.switch waits with no set attached": "D0's switch (run 2), not D1's block",
        "3.remove differs": "not D1's: D1 removes nothing",
        "3.recreate or 3.associate refused, waiting or failing a read-back": "the block "
        "would fail the same way; it waits for Haochen's way and changes in "
        "build_reaction_set",
        "the re-created law differs": "D1 reads the law again after EndBasisChange and "
        "takes the error exit on a difference",
        "3.r101_set refused or not reading back": "the beds' ReactionSet write fails the "
        "same way; BED_SET_HANDLE holds probe 14's part-0 way as the alternative, and "
        "the choice waits for Haochen",
        "the result of run 1c (stamp 20261128_090546)": "3.r101_set did not read back, "
        "and after EndBasisChange the stoichiometry read -32767 and the six parameters "
        "raised E_FAIL (run plan 2.4, its result): the two lines above apply, and run 3 "
        "waits with P16 for Haochen's ruling",
    }
)
"""What each outcome of run 1c (run plan 2.4, "What each outcome would decide") changes
in D1 (point 1), and the outcome that occurred."""

IS_IGNORED_KINDS: tuple[str, ...] = ("recycle",)
"""The interim reading of row D1's "units activated one at a time (`IsIgnored`)"
(decision 1): only units of these kinds are ignored and activated one at a time. At M1
the recycles alone: probe 11 set ``IsIgnored`` only on them, the registry verifies it
only there, and schemas section 2 and run plan section 4 name no other. For Haochen's
ruling; a ``close:<id>`` of another kind is refused before the case opens."""

REACTION_SET_FIRST = True
"""The interim reading of the reaction set's place (decision 1): True builds it first
under the hold, as row D1 orders ("solver held; basis and reaction sets; feeds"); False
takes schemas section 2's order ("writes streams in `solve_order`, writes unit specs and
utility tags ..., builds the reaction set ..., writes the tear estimates, releases"): the
writes of ``solve_order`` but the beds' sets and the tear estimates, then the reaction
set, the beds' sets and the tear estimates. For Haochen's ruling."""

BED_SET_HANDLES: tuple[str, ...] = ("item_after_end", "add_handle")
BED_SET_HANDLE = "item_after_end"
"""How a bed's ``ReactionSet`` is written, with the solver held: ``"item_after_end"``
through a handle taken with ``ReactionSets.Item`` after ``EndBasisChange``, as probe 11
wrote R-101's (the approved note's step 5); ``"add_handle"`` through the handle
``ReactionSets.Add`` returned, as probe 14's part 0 attached its new set on SRK (its
record ``0.flowsheet`` read the set back). Run 1c (probe 18, stamp ``20261128_090546``)
wrote R-101's set on SRK through a fresh handle, and its read-back raised E_FAIL: which
way works waits for Haochen (:data:`RUN_1C_OUTCOMES`)."""

FORK_ROOT = Path(__file__).resolve().parents[2]


def d1_out_dir(run_folder: str | Path, run_id: str) -> Path:
    """D1's folder for one invocation, ``<run folder>/d1/<run_id>/`` (:data:`D1_DIR`,
    point 9); ``run_id`` must be one plain path part."""
    if (
        not isinstance(run_id, str)
        or not run_id.strip()
        or run_id in (".", "..")
        or "/" in run_id
        or "\\" in run_id
        or Path(run_id).name != run_id
    ):
        raise SpecificationError(f"run_id must be one plain path part, not {run_id!r}")
    return Path(run_folder) / D1_DIR / run_id


# -- the COM members D1 uses (point 2) -------------------------------------------------------


class MemberRow(NamedTuple):
    """One use of a COM member: the use as D1's code (or the gate) makes it, the registry
    entry that verifies it (exact id, suffix included) or the use's own id, its status,
    the condition (a verified row copies its entry's), and its source."""

    use: str
    id: str
    status: str
    condition: str
    source: str


VERIFIED, RECORDED, FIRST_EXECUTION = "verified", "recorded", "first_execution"
STATUSES: tuple[str, ...] = (VERIFIED, RECORDED, FIRST_EXECUTION)
_GATE = "d_gate_handback.md section 8, the gate's reads"


def _v(
    use: str, condition: str = "", entry: str | None = None, source: str = ""
) -> MemberRow:
    return MemberRow(use, entry or use, VERIFIED, condition, source or "registry")


def _g(use: str, method: str, variable: str) -> MemberRow:
    """A RealVariable's method among the reads D1.1 shares, verified through the general
    entry ``real_variable.<method>`` as ``d_gate_handback.md`` section 8 maps them."""
    entry = f"real_variable.{method}"
    return MemberRow(
        use,
        entry,
        VERIFIED,
        "",
        f"{_GATE}: the RealVariable {variable} (verified) and {entry} (verified)",
    )


def _r(use: str, source: str, condition: str = "") -> MemberRow:
    return MemberRow(use, use.split("@")[0], RECORDED, condition, source)


def _f(use: str, source: str, condition: str = "") -> MemberRow:
    return MemberRow(use, use.split("@")[0], FIRST_EXECUTION, condition, source)


_HOLD = "under the hold (CanSolve False)"
_AFTER = "after it was written"
_STREAM_READ = (
    "probe 11's stream_state (hysys_cs4_oracle.py lines 242 to 244) on solved streams; "
    "under the hold, just after a write, never read (the registry's one stream read "
    "under the hold, VapourFraction, a calculated value, read -32767)"
)
LAW_MEMBERS: tuple[str, ...] = (
    "ReactantStoichCoefValue",
    "ComponentForwardOrderValue",
    "ComponentReverseOrderValue",
    "Basis",
    "ForwardFrequencyFactor",
    "ForwardActivationEnergy",
    "ForwardTemperatureExponent",
    "ReverseFrequencyFactor",
    "ReverseActivationEnergy",
    "ReverseTemperatureExponent",
    "ReactionPhase",
)
"""The members of a kinetic law that D1 writes and reads again after EndBasisChange."""
_RUN3_REACTION = ("Toluene Hydrodealkylation", "HDA Catalytic Set", "HDA")
_RUN3_BEDS = ("R-101 Bed 1", "R-101 Bed 2")
_FIRST_RELEASE = "through a fresh handle after the first open-loop release and quiescence on D1's completed case"
_P18 = (
    "probe 18 (run 1c, stamp 20261128_090546) read the law re-created on the live SRK "
    "package after EndBasisChange, with the solver held: the registry's negatives "
    "kinetic_reaction.ReactantStoichCoefValue.get.2 (-32767) and the six Arrhenius "
    "members' .get.3 (E_FAIL); on D0's completed case, with no set removed, a first "
    "execution"
)

MEMBERS: tuple[MemberRow, ...] = (
    # -- the session, the solver and the case
    _v("simulation_case.Solver.get"),
    _v("solver.CanSolve.put"),
    _v("solver.IsSolving.get"),
    _v(
        "simulation_case.SaveAs.call",
        "with the solver free",
        "simulation_case.SaveAs.call.2",
    ),
    # -- getting to the objects
    _r(
        "simulation_case.Flowsheet.get",
        "every probe script, e.g. probe 11 line 344 (completion_exec.MEMBERS)",
    ),
    _r(
        "simulation_case.BasisManager.get",
        "probe 11 line 488 (completion_exec.MEMBERS)",
    ),
    _r(
        "basis_manager.FluidPackages.Item.get",
        "probe 11 line 489 (completion_exec.MEMBERS)",
    ),
    _v("simulation_case.BasisManager.ReactionPackageManager.get"),
    _v("flowsheet.Operations.Item.get"),
    _v(
        "flowsheet.MaterialStreams.Item.get",
        entry="collection.Item.get",
        source="registry collection.Item.get: S.Item on the flowsheet's MaterialStreams (probe 11)",
    ),
    _v("flowsheet.EnergyStreams.Item.get"),
    _r(
        "flowsheet.MaterialStreams.Names.get",
        "probe 11 line 442 (completion_exec.MEMBERS)",
    ),
    _r(
        "flowsheet.EnergyStreams.Names.get",
        "probe 11 line 436 (completion_exec.MEMBERS)",
    ),
    _r(
        "column.ColumnFlowsheet.get",
        "probe 11 line 554 (completion_exec.STAGE_2_MEMBERS)",
    ),
    _v("column_flowsheet.Operations.Item.get"),
    _v("column_flowsheet.Specifications.Names.get"),
    _r(
        "column_flowsheet.Specifications.Item.get",
        "tlb in the registry; probe 2 line 276 and probe 11 lines 609 to 614 (completion_exec.STAGE_2_MEMBERS calls the entry stale)",
    ),
    _v("column_flowsheet.EnergyStreams.Item.get"),
    _v("reaction_package_manager.ReactionSets.Item.get", "outside a basis change"),
    _r(
        "reaction_set.name.get",
        "probe 11 line 531, record A.substituted ('R-101 set name')",
    ),
    _r(
        "separation_stage.name.get",
        "probe 11 line 658, record C.specs_added ('stage_readback')",
    ),
    _r(
        "unit_operation.AttachedProducts.Names.get",
        "probe 11 line 595 (completion_exec.MEMBERS)",
    ),
    # -- step 1, the start reads
    _v("fluid_package.PropertyPackageName.get"),
    _v("fluid_package.Components.Names.get"),
    _f(
        "fluid_package.ReactionPackage.ReactionSets.Names.get@no_set",
        "verified with a set attached (probe 2) and, as [] or a Names that returned nothing, after a removal inside a basis change (.get.2, probe 17); on D0's completed case with no set, outside a basis change, a first execution for run 2 (orch_decisions_a_p16.md, point 6), which run 2 makes before run 3",
        "on a package with no reaction set, outside a basis change",
    ),
    _f(
        "reaction_package_manager.ReactionSets.Names.get@no_set",
        "verified outside a basis change with a set in the case (probes 3 and 17) and, as [] or a Names that returned nothing, after a removal inside a basis change (.get.2); on a case with no set a first execution",
        "outside a basis change, on a case with no reaction set",
    ),
    _f(
        "reaction_package_manager.Reactions.Names.get@no_reaction",
        "verified outside a basis change with HDA listed (probe 18, record 3.before); [] read only inside a basis change after a removal (.get.2); on a case with no reaction a first execution, as its siblings @no_set",
        "outside a basis change, on a case with no reaction",
    ),
    _v("recycle.IsIgnored.get"),
    _v(
        "recycle.RecycleConvergence.get@ignored",
        "with IsIgnored True",
        "recycle.RecycleConvergence.get.2",
    ),
    _v("recycle.RecycleConvergence.get"),
    _v("pfr.VoidFraction.get"),
    _v("pfr.NumberOfSegments.get"),
    _v("tray_section.NumberOfTrays.get"),
    _v("tray_section.FeedStages.Names.get"),
    _v(
        "tray_section.TopStagePressure.GetValue.call",
        "",
        "tray_section.TopStagePressure.get",
        "registry tray_section.TopStagePressure.get: read back the value written through SetValue (probe 2)",
    ),
    _v(
        "tray_section.BottomStagePressure.GetValue.call",
        "",
        "tray_section.BottomStagePressure.get",
        "registry tray_section.BottomStagePressure.get: read back the value written through SetValue (probe 2)",
    ),
    # -- step 2, the tags
    _f(
        "energy_stream.SetUtilityTagName.call@column",
        "verified only with 'LP Steam' on the column's own Q-Reboiler (probe 2, hysys_column_rxn_probe.py lines 580 to 584, as b2_stage2b_handback.md section 7 notes); another tag, and the Q-Condenser, a first execution",
        "a tag other than 'LP Steam', on a column's internal energy stream",
    ),
    _f(
        "energy_stream.GetUtilityTagName.call@column",
        "verified after SetUtilityTagName('LP Steam') on the column's own Q-Reboiler (probe 2, lines 580 to 584); after another tag, and on the Q-Condenser, a first execution",
        "after SetUtilityTagName, on a column's internal energy stream",
    ),
    # -- step 3, the segment count, and the quiescence wait
    _f(
        "pfr.NumberOfSegments.put@never_solved",
        "probe 13 wrote it with the solver running on solved oracle copies (facts file section 16); on D0's never-solved case a first execution (orch_decisions_f2_d1.md, point 2)",
        "with the solver running, on the never-solved completed case",
    ),
    _v("column_flowsheet.SolvingStatus.get"),
    _v("column_flowsheet.CfsConverged.get"),
    # -- step 4, the reaction set
    _v("basis_manager.StartBasisChange.call"),
    _f(
        "reaction_package_manager.ReactionSets.Add.call@completed_srk",
        "verified in a new case (probe 2); on D0's completed SRK case with no set a first execution (run plan 2.4; probe 18 re-created a set on SRK after a removal)",
        "on the live SRK package of D0's completed case",
    ),
    _f(
        "reaction_package_manager.Reactions.Add.call@completed_srk",
        "verified inside a basis change in new cases and builds (probes 2, 3, 10 to 12); on D0's completed SRK case a first execution (run plan 2.4)",
        "inside a basis change, on the live SRK package of D0's completed case",
    ),
    _v("kinetic_reaction.Reactants.Add.call"),
    _v("kinetic_reaction.ReactantStoichCoefValue.put"),
    _v("kinetic_reaction.ReactantStoichCoefValue.get"),
    _v("kinetic_reaction.ComponentForwardOrderValue.put"),
    _v("kinetic_reaction.ComponentForwardOrderValue.get"),
    _v("kinetic_reaction.ComponentReverseOrderValue.put"),
    _v("kinetic_reaction.ComponentReverseOrderValue.get"),
    _v("reaction_set.ActiveReactions.Add.call"),
    _v("reaction_set.ActiveReactions.Names.get"),
    _v("kinetic_reaction.Basis.put@partial_pressure", "", "kinetic_reaction.Basis.put"),
    _v(
        "kinetic_reaction.Basis.put@concentration",
        "3 (rbMolarConcBasis), written over the default 3, on a vapour-phase reaction that is then solved, on SRK",
        "kinetic_reaction.Basis.put.2",
    ),
    _v("kinetic_reaction.Basis.get", "after activation"),
    _v("kinetic_reaction.BasisUnits.get"),
    _v("kinetic_reaction.RateUnits.get"),
    _v("kinetic_reaction.ForwardFrequencyFactor.put"),
    _v("kinetic_reaction.ForwardFrequencyFactor.get", _AFTER),
    _v("kinetic_reaction.ForwardActivationEnergy.put"),
    _v("kinetic_reaction.ForwardActivationEnergy.get", _AFTER),
    _v("kinetic_reaction.ForwardTemperatureExponent.put"),
    _f(
        "kinetic_reaction.ForwardTemperatureExponent.put@new_reaction",
        "beta = -1.5 is verified only on a solved reaction, in a second basis change (probe 14, .put.2); written on a new reaction a first execution, on the partial-pressure basis only",
        "-1.5 on a reaction never solved",
    ),
    _v("kinetic_reaction.ForwardTemperatureExponent.get", _AFTER),
    _v("kinetic_reaction.ReverseFrequencyFactor.put"),
    _v("kinetic_reaction.ReverseFrequencyFactor.get", _AFTER),
    _v("kinetic_reaction.ReverseActivationEnergy.put"),
    _v("kinetic_reaction.ReverseActivationEnergy.get", _AFTER),
    _v("kinetic_reaction.ReverseTemperatureExponent.put"),
    _v("kinetic_reaction.ReverseTemperatureExponent.get", _AFTER),
    _v("kinetic_reaction.ReactionPhase.put"),
    _v("kinetic_reaction.ReactionPhase.get"),
    _f(
        "reaction_set.AssociateFluidPackage.call@completed_srk",
        "verified on new sets (probes 2 and 10); on the live SRK package of D0's completed case a first execution (run plan 2.4)",
        "on the live SRK package of D0's completed case",
    ),
    _v("basis_manager.EndBasisChange.call"),
    # -- step 4, after EndBasisChange with the solver held
    _v("fluid_package.ReactionPackage.ReactionSets.Names.get"),
    _v("reaction_package_manager.ReactionSets.Names.get", "outside a basis change"),
    _v("reaction_package_manager.Reactions.Item.get", "outside a basis change"),
    *(
        _f(
            f"kinetic_reaction.{member}.get@after_end",
            _P18,
            "after EndBasisChange, on SRK, with the solver held",
        )
        for member in LAW_MEMBERS
    ),
    *(
        _f(
            f"kinetic_reaction.{member}.get@after_end",
            "P16 read both units and reported E_FAIL on heat on its held SRK case; D1's completed case is a first execution",
            "after EndBasisChange on D1's held SRK case",
        )
        for member in ("BasisUnits", "RateUnits", "HeatOfReactionValue")
    ),
    *(
        _f(
            f"kinetic_reaction.{member}.get@first_release",
            "P16 read its law after its column sequence; the first quiescent release of D1 has not run",
            _FIRST_RELEASE,
        )
        for member in (
            *LAW_MEMBERS,
            "BasisUnits",
            "RateUnits",
            "HeatOfReactionValue",
            "BaseComponent",
            "Reactants.Names",
        )
    ),
    *(
        _f(
            f"{member}@first_release",
            "P16 read its bed sets on its own build; these reads at D1's first quiescent release are unverified",
            _FIRST_RELEASE,
        )
        for member in ("reaction_set.ActiveReactions.Names.get", "pfr.ReactionSet.get")
    ),
    # -- step 5, the writes under the hold (Appendix A of F2's brief)
    _v(
        "material_stream.Temperature.SetValue.call",
        "on a heater or cooler product stream",
    ),
    _r(
        "material_stream.Temperature.SetValue.call@feed",
        "probe 11's set_stream (hysys_cs4_oracle.py lines 579 to 582), record B.units",
        "on a feed or a tear estimate",
    ),
    _r("material_stream.Temperature.GetValue.call", _STREAM_READ),
    _r(
        "material_stream.Pressure.SetValue.call",
        "probe 11's set_stream (line 316) on the feeds and the estimates, and on the outlets of P-101 (line 583) and C-101 (line 596), record B.units",
    ),
    _r("material_stream.Pressure.GetValue.call", _STREAM_READ),
    _r(
        "material_stream.MolarFlow.SetValue.call@feed",
        "probe 11's set_stream on the feeds and the estimates, record B.units; the registry's entry is a negative on a heater's product, a calculated value",
        "on a feed or a tear estimate",
    ),
    _g(
        "material_stream.MolarFlow.GetValue.call",
        "GetValue.call",
        "material_stream.MolarFlow.get",
    ),
    _g(
        "material_stream.MolarFlow.IsKnown.get",
        "IsKnown.get",
        "material_stream.MolarFlow.get",
    ),
    _v("material_stream.ComponentMolarFraction.SetValues.call"),
    _v("material_stream.ComponentMolarFractionValue.get"),
    _v("vessel.VesselPressureDrop.SetValue.call"),
    _f(
        "vessel.VesselPressureDrop.GetValue.call@under_hold",
        "D1 reads immediately after the write. P16 read V-103 after solver release "
        "(facts section 24, record 3.after).",
        _HOLD,
    ),
    _r(
        "pump.AdiabaticEfficiencyValue.put",
        "tlb in the registry; probe 11 line 584, record B.units: written ok, read back 75.0",
    ),
    _r(
        "pump.AdiabaticEfficiencyValue.get",
        "probe 11's read-back through try_assign, record B.units: 75.0",
    ),
    _v("compressor.CompAdiabaticEffValue.put"),
    _r(
        "compressor.CompAdiabaticEffValue.get",
        "tlb in the registry; probe 11's read-back, record B.units: 75.0",
    ),
    _v("heater.PressureDrop.SetValue.call"),
    _f(
        "heater.PressureDrop.GetValue.call",
        "no probe read a heater's pressure drop back (Appendix A of F2's brief)",
    ),
    _v("cooler.PressureDrop.SetValue.call"),
    _f(
        "cooler.PressureDrop.GetValue.call",
        "no probe read a cooler's pressure drop back (Appendix A of F2's brief)",
    ),
    _v("tee.SplitsValue.put"),
    _v("tee.SplitsValue.get"),
    _v("pfr.PressureDropValue.put"),
    _v("pfr.PressureDropValue.get"),
    _v("pfr.TubeDiameterValue.put"),
    _v("pfr.TubeDiameterValue.get"),
    _v("pfr.NumberOfTubes.get"),
    _v("pfr.TubeLengthValue.put", _HOLD),
    _v("pfr.TubeLengthValue.get"),
    _f(
        "pfr.ReactionSet.put@srk_held",
        "verified after EndBasisChange on Peng-Robinson (probes 10 and 11); on SRK with the solver held a first execution (run plan 2.4); the registry's negative pfr.ReactionSet.put.2 (probe 18: on R-101 after its set was removed, the write returned and its read-back raised E_FAIL)",
        "after EndBasisChange, on SRK, with the solver held",
    ),
    _f(
        "pfr.ReactionSet.get@srk_held",
        "verified on Peng-Robinson (probe 10); the registry's negatives pfr.ReactionSet.get.2 and .get.3 (probe 18: R-101's read raised E_FAIL after its set was removed, before and after the write)",
        "after D1's write, on SRK, with the solver held",
    ),
    _v("tray_section.TopStagePressure.SetValue.call"),
    _v("tray_section.BottomStagePressure.SetValue.call"),
    _v("column_specification.IsActive.put"),
    _v("column_specification.GoalValue.put"),
    _v("column_specification.Goal.SetValue.call"),
    _v("column_flowsheet.ActiveSpecifications.Names.get"),
    _f(
        "column_flowsheet.ActiveSpecifications.Names.get@none_active",
        "verified with specifications active (probe 2); with none active never read (probe 11 read it only after re-activating)",
        "with no specification active",
    ),
    # -- steps 6 to 9
    _v("column_flowsheet.Run.call"),
    _v("column_flowsheet.Specifications.Add.call"),
    _v("condenser.SeparationStage.get"),
    _v("column_specification.SpecifiedStage.put"),
    _v("column_specification.SpecifiedStage.get"),
    _v("column_specification.GoalValue.get"),
    _v("recycle.FlowSensitivityValue.put", _HOLD, "recycle.FlowSensitivityValue.put.2"),
    _v("recycle.TempSensitivityValue.put", _HOLD),
    _v("recycle.PresSensitivityValue.put", _HOLD),
    _v("recycle.CompSensitivityValue.put", _HOLD),
    _v("recycle.EnthSensitivityValue.put", _HOLD),
    _v("recycle.VapFracSensitivityValue.put", _HOLD),
    _v("recycle.MaximumIterationsValue.put", _HOLD),
    _v("recycle.FlowSensitivityValue.get"),
    _v("recycle.TempSensitivityValue.get"),
    _v("recycle.PresSensitivityValue.get"),
    _v("recycle.CompSensitivityValue.get"),
    _v("recycle.EnthSensitivityValue.get"),
    _v("recycle.VapFracSensitivityValue.get"),
    _v("recycle.MaximumIterationsValue.get"),
    _v("recycle.IsIgnored.put"),
    _v("recycle.IterationNumberValue.get"),
    # -- the gate's reads (d_gate_handback.md, section 8) and the snapshot
    _v("column_flowsheet.DegreesOfFreedom.get"),
    _v("material_stream.ComponentMolarFlowValue.get"),
    _v("energy_stream.HeatFlow.GetValue.call"),
    _g(
        "energy_stream.HeatFlow.IsKnown.get",
        "IsKnown.get",
        "energy_stream.HeatFlow.GetValue.call",
    ),
    _v("heater.DutyValue.get"),
    _v(
        "pfr.HeatFlow.GetValue.call",
        "with no energy stream attached",
        "pfr.HeatFlow.get",
        "registry pfr.HeatFlow.get: reads 0 kW with no energy stream attached (probe 10)",
    ),
    _f(
        "pfr.HeatFlow.IsKnown.get",
        "d_gate_handback.md section 8: IsKnown on a PFR's HeatFlow has no logged result (probe 10 read it; its record dropped the value)",
    ),
    _v(
        "material_stream.MolarDensity.GetValue.call",
        "on a solved vapour stream, SRK package",
    ),
)
"""The table of every COM member D1 uses on cs4, the gate's reads included (point 2):
B2's form, ``use | id | status | source``, with the condition (see the module
docstring for the rule). ``check_members`` checks it against the registry."""

FIRST_EXECUTIONS_RUN3: tuple[str, ...] = tuple(
    row.use for row in MEMBERS if row.status != VERIFIED
)
"""Every ``recorded`` or ``first_execution`` use of :data:`MEMBERS` (point 2 (b)), in the
table's order, for run 3's entry (session A2)."""


def use_parts(use: str) -> tuple[str, str, str]:
    """The (object kind, member, access) of a use, its ``@`` qualifier dropped."""
    base = use.split("@")[0]
    parts = base.split(".")
    if len(parts) < 3:
        raise SpecificationError(f"the use {use!r} is not 'object.member.access'")
    return parts[0], ".".join(parts[1:-1]), parts[-1]


@dataclass(frozen=True)
class MemberCheck:
    """What :func:`check_members` found: the problems that refuse the plan, and the
    unverified uses that the registry has since verified (reported, not refused)."""

    problems: tuple[str, ...]
    since_verified: tuple[str, ...]


def check_members(
    registry: Registry,
    uses: Iterable[str] = (),
    table: Sequence[MemberRow] | None = None,
) -> MemberCheck:
    """Check the table against the registry (point 2 (a) to (c)): each ``verified`` row's
    entry must exist, be verified and hold the condition the row copied; each use in
    ``uses`` must be a row of the table. A ``recorded`` or ``first_execution`` row whose
    use, without a qualifier, the registry now verifies is reported in
    ``since_verified``. ``table`` defaults to :data:`MEMBERS` as it is at the call."""
    table = MEMBERS if table is None else table
    by_id = {m.id: m for m in registry.members}
    problems: list[str] = []
    rows = {}
    for row in table:
        if row.use in rows:
            problems.append(f"the table lists the use {row.use!r} twice")
        rows[row.use] = row
        if row.status not in STATUSES:
            problems.append(
                f"{row.use}: the status {row.status!r} is not one of {STATUSES}"
            )
            continue
        if row.status != VERIFIED:
            continue
        entry = by_id.get(row.id)
        if entry is None:
            problems.append(f"{row.use}: the registry has no entry {row.id!r}")
        elif entry.status != VERIFIED:
            problems.append(
                f"{row.use}: the registry's entry {row.id!r} is {entry.status}, not "
                "verified"
            )
        elif entry.condition != row.condition:
            problems.append(
                f"{row.use}: the condition of {row.id!r} reads {entry.condition!r}, not "
                f"{row.condition!r} as the table copied it"
            )
    for use in sorted(set(uses)):
        if use not in rows:
            problems.append(f"the use {use!r} is not in D1's table of COM members")
    since = []
    for row in table:
        if row.status == VERIFIED or "@" in row.use:
            continue
        if registry.is_verified(*use_parts(row.use)):
            since.append(row.use)
    return MemberCheck(tuple(problems), tuple(since))


def _row(use: str) -> MemberRow:
    for row in MEMBERS:
        if row.use == use:
            return row
    raise SpecificationError(f"the use {use!r} is not in D1's table of COM members")


def _registry_sha256(registry: Registry) -> str:
    """The sha256 of the registry's content as D1 checked it: its HYSYS version and each
    entry's fields, in canonical JSON."""
    payload = {
        "hysys": registry.hysys,
        "members": [dataclasses.asdict(m) for m in registry.members],
    }
    return hashlib.sha256(spec_manifest.canonical_json(payload)).hexdigest()


# -- the kinetics record as HYSYS's values (point 3) -----------------------------------------


@dataclass(frozen=True)
class HysysLaw:
    """A kinetic law as HYSYS takes it: the reactants (the base component first), their
    stoichiometry and orders in that order, the basis and its units, and the six
    Arrhenius parameters (A, E in kJ/kgmole, beta; the reverse terms A' = 0, E' = E,
    beta' = 0: probe 10), the vapour phase written last."""

    reaction: str
    base_component: str
    reactants: tuple[str, ...]
    stoichiometry: tuple[float, ...]
    forward_orders: tuple[float, ...]
    reverse_orders: tuple[float, ...]
    order_sum: float
    basis: str
    basis_code: int
    basis_units: str
    rate_units: str
    A: float
    E: float
    beta: float
    A_reverse: float
    E_reverse: float
    beta_reverse: float
    phase: int

    def arrhenius(self) -> tuple[tuple[str, float], ...]:
        """The six parameters in probe 10's order."""
        return (
            ("ForwardFrequencyFactor", self.A),
            ("ForwardActivationEnergy", self.E),
            ("ForwardTemperatureExponent", self.beta),
            ("ReverseFrequencyFactor", self.A_reverse),
            ("ReverseActivationEnergy", self.E_reverse),
            ("ReverseTemperatureExponent", self.beta_reverse),
        )

    def written(self) -> tuple[tuple[str, Any], ...]:
        """Every member of :data:`LAW_MEMBERS` with the value D1 writes, in that order:
        the law as it must read again after ``EndBasisChange``."""
        values = {
            "ReactantStoichCoefValue": self.stoichiometry,
            "ComponentForwardOrderValue": self.forward_orders,
            "ComponentReverseOrderValue": self.reverse_orders,
            "Basis": self.basis_code,
            "ReactionPhase": self.phase,
            **dict(self.arrhenius()),
        }
        return tuple((member, values[member]) for member in LAW_MEMBERS)

    def as_json(self) -> dict[str, Any]:
        data = asdict(self)
        for key in ("reactants", "stoichiometry", "forward_orders", "reverse_orders"):
            data[key] = list(data[key])
        return data


def hysys_law(reaction: BasisReaction, basis: str) -> HysysLaw:
    """Convert a kinetic reaction of the design basis into HYSYS's values (point 3).

    The nominal set's ``k0`` (in :data:`K0_UNITS` for the order sum n) and ``E_over_R``
    (in K) give E = E_over_R x R (R = ``reactor.R_GAS``, kJ/(kgmole K)); on the
    concentration basis A = k0 and beta = 0; on the partial-pressure basis, where c = p /
    (R T), A = k0 / R^n and beta = -n. Raises :class:`SpecificationError`."""
    problems: list[str] = []
    if basis not in RATE_BASES:
        raise SpecificationError(
            f"the rate basis {basis!r} is not one of {', '.join(RATE_BASES)}"
        )
    kinetics = reaction.kinetics
    if reaction.type != "kinetic" or kinetics is None:
        raise SpecificationError(f"{reaction.name}: D1 builds only a kinetic reaction")
    constants = kinetics.nominal_set.constants
    k0, e_over_r = constants.get(K0_NAME), constants.get(E_OVER_R_NAME)
    if k0 is None or e_over_r is None or set(constants) != {K0_NAME, E_OVER_R_NAME}:
        problems.append(
            f"{reaction.name}: the nominal set must hold exactly the constants "
            f"{K0_NAME} and {E_OVER_R_NAME}, not {sorted(constants)}"
        )
    orders = {name: float(value) for name, value in kinetics.orders.items()}
    order_sum = math.fsum(orders.values())
    wanted = K0_UNITS.get(order_sum)
    if wanted is None:
        problems.append(
            f"{reaction.name}: D1 converts only laws whose orders sum to "
            f"{', '.join(str(n) for n in K0_UNITS)}, not {order_sum}"
        )
    elif k0 is not None and k0.unit != wanted:
        problems.append(f"{reaction.name}: {K0_NAME} is in {k0.unit!r}, not {wanted!r}")
    if e_over_r is not None and e_over_r.unit != E_OVER_R_UNIT:
        problems.append(
            f"{reaction.name}: {E_OVER_R_NAME} is in {e_over_r.unit!r}, not "
            f"{E_OVER_R_UNIT!r}"
        )
    if any(name not in reaction.stoichiometry for name in orders):
        problems.append(
            f"{reaction.name}: an order names a species outside the reaction"
        )
    if problems:
        raise SpecificationError(problems)
    base = reaction.base_component
    reactants = (base, *(name for name in reaction.stoichiometry if name != base))
    a = float(k0.value)
    if basis == "partial_pressure":
        a /= reactor.R_GAS**order_sum
    energy = float(e_over_r.value) * reactor.R_GAS
    units = HYSYS_BASIS_UNITS[basis]
    return HysysLaw(
        reaction=reaction.name,
        base_component=base,
        reactants=reactants,
        stoichiometry=tuple(float(reaction.stoichiometry[n]) for n in reactants),
        forward_orders=tuple(orders.get(n, 0.0) for n in reactants),
        reverse_orders=tuple(0.0 for _ in reactants),
        order_sum=order_sum,
        basis=basis,
        basis_code=BASIS_CODES[basis],
        basis_units=units[0],
        rate_units=units[1],
        A=a,
        E=energy,
        beta=-order_sum if basis == "partial_pressure" else 0.0,
        A_reverse=0.0,
        E_reverse=energy,
        beta_reverse=0.0,
        phase=VAPOUR_PHASE,
    )


# -- the reader of d0_record.json (point 4) ----------------------------------------------


def _freeze(value: Any) -> Any:
    """A read-only copy of plain JSON: mappings as ``MappingProxyType``, lists as tuples."""
    if isinstance(value, Mapping):
        return MappingProxyType({str(k): _freeze(v) for k, v in value.items()})
    if isinstance(value, list | tuple):
        return tuple(_freeze(item) for item in value)
    return value


def _thaw(value: Any) -> Any:
    """Plain JSON from a frozen copy."""
    if isinstance(value, Mapping):
        return {k: _thaw(v) for k, v in value.items()}
    if isinstance(value, tuple | list):
        return [_thaw(item) for item in value]
    return value


@dataclass(frozen=True)
class UnitHandle:
    hysys_name: str
    type: str


@dataclass(frozen=True)
class RecycleHandle:
    hysys_name: str
    tear_stream: str
    inlet: str
    estimate: str


@dataclass(frozen=True)
class Tear:
    stream_id: str
    recycle_unit: str
    T: float
    P: float
    unit_T: str
    unit_P: str
    molar_flow: float
    composition: Mapping[str, float]


@dataclass(frozen=True)
class Operation:
    type: str
    feeds: tuple[str, ...]
    products: tuple[str, ...]


@dataclass(frozen=True)
class ColumnReadBack:
    """D0's read-backs of a column after its resize (stage 2b's ``columns``)."""

    trays: int
    feed_stages: tuple[str, ...]
    top_kPa: float | None
    bottom_kPa: float | None


@dataclass(frozen=True)
class D0Record:
    """What D1 reads from ``d0_record.json``, as frozen plain values (point 4)."""

    run_name: str
    run_id: str
    component_order: tuple[str, ...]
    case_sha256: str
    ir_hashes: Mapping[str, str]
    d0_version: str
    units: Mapping[str, UnitHandle]
    substituted: Mapping[str, tuple[tuple[str, UnitHandle], ...]]
    internal_streams: Mapping[str, tuple[tuple[str, str], ...]]
    recycles: Mapping[str, RecycleHandle]
    column_specs: Mapping[str, tuple[tuple[str, str], ...]]
    added_outlets: Mapping[str, tuple[tuple[str, str], ...]]
    streams: Mapping[str, str]
    energy_streams: Mapping[str, str]
    tears: tuple[Tear, ...]
    terms: tuple[Mapping[str, Any], ...]
    operations: Mapping[str, Operation]
    completed_case: Mapping[str, Any]
    d0_recycles: Mapping[str, Mapping[str, Any]]
    d0_columns: Mapping[str, ColumnReadBack]
    tags: Mapping[str, Any]
    record: Mapping[str, Any]

    def operation_of(self, unit_id: str) -> tuple[str, str]:
        """The HYSYS name and TypeName of an IR unit's one operation: a plain unit's, or
        the one object of a unit D0 replaced by one object (cs4's H-101)."""
        if unit_id in self.units:
            handle = self.units[unit_id]
            return handle.hysys_name, handle.type
        objects = self.substituted.get(unit_id, ())
        if len(objects) == 1:
            _role, handle = objects[0]
            return handle.hysys_name, handle.type
        raise SpecificationError(
            f"{unit_id}: the handle table holds no single operation for it"
        )

    def material_streams(self) -> frozenset[str]:
        """Every material stream that some operation of the completed case takes or
        gives (``structure_operations``)."""
        return frozenset(
            name
            for op in self.operations.values()
            for name in (*op.feeds, *op.products)
        )


class _Problems:
    """Collects the reader's problems, each with its place."""

    def __init__(self) -> None:
        self.items: list[str] = []

    def add(self, where: str, what: str) -> None:
        self.items.append(f"{where}: {what}")

    def mapping(self, value: Any, where: str) -> Mapping[str, Any]:
        if isinstance(value, Mapping):
            return value
        self.add(where, "must be an object" if value is not None else "is missing")
        return {}

    def items_of(self, value: Any, where: str) -> list[Any]:
        if isinstance(value, list | tuple):
            return list(value)
        self.add(where, "must be a list" if value is not None else "is missing")
        return []

    def text(self, value: Any, where: str) -> str:
        if isinstance(value, str) and value.strip():
            return value
        self.add(where, "must be a text" if value is not None else "is missing")
        return ""

    def number(self, value: Any, where: str) -> float:
        if isinstance(value, bool) or not isinstance(value, int | float):
            self.add(where, "must be a number" if value is not None else "is missing")
            return math.nan
        if not math.isfinite(float(value)):
            self.add(where, "must be finite")
        return float(value)

    def texts(self, value: Any, where: str) -> tuple[str, ...]:
        return tuple(
            self.text(item, f"{where}[{i}]")
            for i, item in enumerate(self.items_of(value, where))
        )


def _pressure_read(value: Any, where: str, found: _Problems) -> float | None:
    if value is None:
        return None
    number = found.number(value, where)
    return None if math.isnan(number) else number


def read_d0_record(record: Mapping[str, Any]) -> D0Record:
    """The one reader of ``d0_record.json`` (point 4): every path D1 needs, read as the
    tracked sample ``tests/optim/fixtures/cs4/d0_record_sample.json`` holds them, and the
    keys of :data:`D0_STAGE2B_KEYS`. A unit with ``substituted_by`` is read through its
    ``objects`` and ``internal_streams``. Raises :class:`SpecificationError` listing
    every problem with its place."""
    found = _Problems()
    data = found.mapping(record, "d0_record")
    for key in D0_STAGE2B_KEYS:
        if key not in data:
            found.add(key, "is missing (a key of D0's stage 2b)")
    inputs = found.mapping(data.get("inputs"), "inputs")
    hashes = found.mapping(inputs.get("hashes"), "inputs.hashes")
    table = found.mapping(data.get("handle_table"), "handle_table")
    units: dict[str, UnitHandle] = {}
    substituted: dict[str, tuple[tuple[str, UnitHandle], ...]] = {}
    internal: dict[str, tuple[tuple[str, str], ...]] = {}
    recycles: dict[str, RecycleHandle] = {}
    specs: dict[str, tuple[tuple[str, str], ...]] = {}
    outlets: dict[str, tuple[tuple[str, str], ...]] = {}
    for unit_id, entry in found.mapping(
        table.get("units"), "handle_table.units"
    ).items():
        where = f"handle_table.units.{unit_id}"
        entry = found.mapping(entry, where)
        if "substituted_by" in entry:
            objects = []
            for i, obj in enumerate(
                found.items_of(entry.get("objects"), f"{where}.objects")
            ):
                obj = found.mapping(obj, f"{where}.objects[{i}]")
                objects.append(
                    (
                        found.text(obj.get("role"), f"{where}.objects[{i}].role"),
                        UnitHandle(
                            found.text(
                                obj.get("hysys_name"),
                                f"{where}.objects[{i}].hysys_name",
                            ),
                            found.text(obj.get("type"), f"{where}.objects[{i}].type"),
                        ),
                    )
                )
            substituted[unit_id] = tuple(objects)
            streams = []
            for i, item in enumerate(
                found.items_of(
                    entry.get("internal_streams"), f"{where}.internal_streams"
                )
            ):
                item = found.mapping(item, f"{where}.internal_streams[{i}]")
                streams.append(
                    (
                        found.text(
                            item.get("role"), f"{where}.internal_streams[{i}].role"
                        ),
                        found.text(
                            item.get("hysys_name"),
                            f"{where}.internal_streams[{i}].hysys_name",
                        ),
                    )
                )
            internal[unit_id] = tuple(streams)
            continue
        handle = UnitHandle(
            found.text(entry.get("hysys_name"), f"{where}.hysys_name"),
            found.text(entry.get("type"), f"{where}.type"),
        )
        if handle.type == "recycle":
            estimate = found.mapping(entry.get("estimate"), f"{where}.estimate")
            recycles[unit_id] = RecycleHandle(
                handle.hysys_name,
                found.text(entry.get("tear_stream"), f"{where}.tear_stream"),
                found.text(entry.get("inlet"), f"{where}.inlet"),
                found.text(estimate.get("hysys_name"), f"{where}.estimate.hysys_name"),
            )
            continue
        units[unit_id] = handle
        if "specs" in entry:
            pairs = []
            for i, spec in enumerate(
                found.items_of(entry.get("specs"), f"{where}.specs")
            ):
                spec = found.mapping(spec, f"{where}.specs[{i}]")
                pairs.append(
                    (
                        found.text(spec.get("name"), f"{where}.specs[{i}].name"),
                        found.text(spec.get("type"), f"{where}.specs[{i}].type"),
                    )
                )
            specs[unit_id] = tuple(pairs)
        if "added_outlets" in entry:
            pairs = []
            for i, out in enumerate(
                found.items_of(entry.get("added_outlets"), f"{where}.added_outlets")
            ):
                out = found.mapping(out, f"{where}.added_outlets[{i}]")
                pairs.append(
                    (
                        found.text(out.get("port"), f"{where}.added_outlets[{i}].port"),
                        found.text(
                            out.get("hysys_name"),
                            f"{where}.added_outlets[{i}].hysys_name",
                        ),
                    )
                )
            outlets[unit_id] = tuple(pairs)
    streams = {
        stream_id: found.text(
            found.mapping(entry, f"handle_table.streams.{stream_id}").get("hysys_name"),
            f"handle_table.streams.{stream_id}.hysys_name",
        )
        for stream_id, entry in found.mapping(
            table.get("streams"), "handle_table.streams"
        ).items()
    }
    energy = {
        unit_id: found.text(
            found.mapping(entry, f"handle_table.energy_streams.{unit_id}").get(
                "hysys_name"
            ),
            f"handle_table.energy_streams.{unit_id}.hysys_name",
        )
        for unit_id, entry in found.mapping(
            table.get("energy_streams"), "handle_table.energy_streams"
        ).items()
    }
    completion = found.mapping(data.get("completion"), "completion")
    tears = []
    for i, tear in enumerate(
        found.items_of(completion.get("tears"), "completion.tears")
    ):
        where = f"completion.tears[{i}]"
        tear = found.mapping(tear, where)
        estimate = found.mapping(tear.get("estimate"), f"{where}.estimate")
        composition = {
            str(name): found.number(value, f"{where}.estimate.composition.{name}")
            for name, value in found.mapping(
                estimate.get("composition"), f"{where}.estimate.composition"
            ).items()
        }
        tears.append(
            Tear(
                found.text(tear.get("stream_id"), f"{where}.stream_id"),
                found.text(tear.get("recycle_unit"), f"{where}.recycle_unit"),
                found.number(estimate.get("T"), f"{where}.estimate.T"),
                found.number(estimate.get("P"), f"{where}.estimate.P"),
                found.text(estimate.get("unit_T"), f"{where}.estimate.unit_T"),
                found.text(estimate.get("unit_P"), f"{where}.estimate.unit_P"),
                found.number(
                    estimate.get("molar_flow"), f"{where}.estimate.molar_flow"
                ),
                MappingProxyType(composition),
            )
        )
    terms: list[Mapping[str, Any]] = []
    for block in ("substitute_units", "add_outlets"):
        for i, item in enumerate(
            found.items_of(completion.get(block), f"completion.{block}")
        ):
            where = f"completion.{block}[{i}]"
            item = found.mapping(item, where)
            for j, term in enumerate(
                found.items_of(item.get("invariant"), f"{where}.invariant")
            ):
                terms.append(_freeze(found.mapping(term, f"{where}.invariant[{j}]")))
    operations = {}
    for name, op in found.mapping(
        data.get("structure_operations"), "structure_operations"
    ).items():
        where = f"structure_operations.{name}"
        op = found.mapping(op, where)
        operations[name] = Operation(
            found.text(op.get("type"), f"{where}.type"),
            found.texts(op.get("feeds"), f"{where}.feeds"),
            found.texts(op.get("products"), f"{where}.products"),
        )
    completed = found.mapping(data.get("completed_case"), "completed_case")
    found.text(completed.get("path"), "completed_case.path")
    found.text(completed.get("sha256"), "completed_case.sha256")
    d0_recycles = {}
    for unit_id, entry in found.mapping(data.get("recycles"), "recycles").items():
        entry = found.mapping(entry, f"recycles.{unit_id}")
        ignored = entry.get("is_ignored")
        if not isinstance(ignored, bool):
            found.add(f"recycles.{unit_id}.is_ignored", "must be true or false")
        convergence = entry.get("recycle_convergence")
        if isinstance(convergence, bool) or not isinstance(convergence, int):
            found.add(
                f"recycles.{unit_id}.recycle_convergence", "must be a whole number"
            )
        d0_recycles[unit_id] = _freeze(entry)
    d0_columns = {}
    for unit_id, entry in found.mapping(data.get("columns"), "columns").items():
        where = f"columns.{unit_id}"
        entry = found.mapping(entry, where)
        trays = entry.get("trays")
        if isinstance(trays, bool) or not isinstance(trays, int):
            found.add(f"{where}.trays", "must be a whole number")
            trays = -1
        d0_columns[unit_id] = ColumnReadBack(
            trays,
            found.texts(entry.get("feed_stages"), f"{where}.feed_stages"),
            _pressure_read(entry.get("top_kPa"), f"{where}.top_kPa", found),
            _pressure_read(entry.get("bottom_kPa"), f"{where}.bottom_kPa", found),
        )
        for key in ("top_kPa", "bottom_kPa"):
            if key not in entry:
                found.add(f"{where}.{key}", "is missing")
    found.mapping(data.get("tags"), "tags")
    order = found.texts(data.get("component_order"), "component_order")
    run_name = found.text(data.get("run_name"), "run_name")
    run_id = found.text(data.get("run_id"), "run_id")
    case_sha256 = found.text(hashes.get("case"), "inputs.hashes.case")
    ir_hashes = {
        k: found.text(hashes.get(k), f"inputs.hashes.{k}")
        for k in ("unit_view", "topology")
    }
    d0_version = found.text(inputs.get("d0_version"), "inputs.d0_version")
    if found.items:
        raise SpecificationError(found.items)
    return D0Record(
        run_name=run_name,
        run_id=run_id,
        component_order=order,
        case_sha256=case_sha256,
        ir_hashes=MappingProxyType(ir_hashes),
        d0_version=d0_version,
        units=MappingProxyType(units),
        substituted=MappingProxyType(substituted),
        internal_streams=MappingProxyType(internal),
        recycles=MappingProxyType(recycles),
        column_specs=MappingProxyType(specs),
        added_outlets=MappingProxyType(outlets),
        streams=MappingProxyType(streams),
        energy_streams=MappingProxyType(energy),
        tears=tuple(tears),
        terms=tuple(terms),
        operations=MappingProxyType(operations),
        completed_case=_freeze(completed),
        d0_recycles=MappingProxyType(d0_recycles),
        d0_columns=MappingProxyType(d0_columns),
        tags=_freeze(data.get("tags")),
        record=_freeze(data),
    )


# -- what D1.1 takes at the base-case build (point 5) --------------------------------------


def molecular_weights(component_order: Sequence[str]) -> dict[str, float]:
    """kg/kgmole for exactly the components of the order, from :data:`FORMULAS` and
    :data:`ATOMIC_WEIGHTS`; a component without a formula is refused."""
    missing = [c for c in component_order if c not in FORMULAS]
    if missing:
        raise SpecificationError(
            f"no formula for {', '.join(missing)} (FORMULAS holds "
            f"{', '.join(FORMULAS)})"
        )
    return {
        c: math.fsum(ATOMIC_WEIGHTS[atom] * n for atom, n in FORMULAS[c])
        for c in component_order
    }


_READ_KEYS = ("object", "name", "member", "unit", "components")


def invariant_reads(d0: D0Record) -> tuple[dict[str, Any], ...]:
    """Every ``read``, ``total``, ``parts`` item and relative ``tolerance.of`` of the
    record's invariant terms, each once, in the record's order: the gate's
    ``extra_reads`` at the base-case build (``d_gate_handback.md`` section 11, item 1)."""
    reads: list[dict[str, Any]] = []
    seen: set[tuple[Any, ...]] = set()

    def take(read: Any) -> None:
        if not isinstance(read, Mapping):
            return
        plain = _thaw(read)
        key = tuple(
            tuple(plain[k]) if isinstance(plain.get(k), list | tuple) else plain.get(k)
            for k in _READ_KEYS
        )
        if key not in seen:
            seen.add(key)
            reads.append(plain)

    for term in d0.terms:
        take(term.get("read"))
        take(term.get("total"))
        for part in term.get("parts") or ():
            take(part)
        tolerance = term.get("tolerance")
        if isinstance(tolerance, Mapping) and tolerance.get("rule") == "relative":
            take(tolerance.get("of"))
    return tuple(reads)


def _columns(spec: SpecManifest) -> dict[str, Column]:
    return {uid: u for uid, u in spec.units.items() if isinstance(u, Column)}


def gate_inputs(
    spec: SpecManifest, d0: D0Record, *, product: tuple[str, str]
) -> gate.GateInputs:
    """cs4's ``GateInputs`` from the manifest and the d0 record (point 5). ``product`` is
    (stream id, component), a plain argument (cs4: ("S15", "Benzene"), schemas section
    3). The flowsheet's feeds and products are the boundary streams of
    ``structure_operations``; the feeds must be the manifest's feed streams."""
    problems: list[str] = []
    columns = []
    column_energy: list[str] = []
    for unit_id, column in _columns(spec).items():
        handle = d0.units.get(unit_id)
        op = d0.operations.get(handle.hysys_name) if handle else None
        if op is None:
            problems.append(f"units.{unit_id}: the completed case holds no such column")
            continue
        columns.append(
            {
                "name": handle.hysys_name,
                "feeds": list(op.feeds),
                "products": list(op.products),
            }
        )
        column_energy += [
            column.energy_streams.condenser.hysys_name,
            column.energy_streams.reboiler.hysys_name,
        ]
    recycles = [
        {"name": r.hysys_name, "inlet": r.inlet, "outlet": r.estimate}
        for r in d0.recycles.values()
    ]
    fed = [n for op in d0.operations.values() for n in op.feeds]
    given = [n for op in d0.operations.values() for n in op.products]
    feeds = list(dict.fromkeys(n for n in fed if n not in given))
    products = list(dict.fromkeys(n for n in given if n not in fed))
    manifest_feeds = {
        stream.hysys_name
        for stream in spec.streams.values()
        if stream.molar_flow is not None
    }
    if set(feeds) != manifest_feeds:
        problems.append(
            f"the completed case's feeds {sorted(feeds)} are not the manifest's feed "
            f"streams {sorted(manifest_feeds)}"
        )
    stream_id, component = product
    product_stream = d0.streams.get(stream_id)
    if product_stream is None:
        problems.append(f"the product stream {stream_id!r} is not in the handle table")
    try:
        pin = spec_manifest.purity_pin(spec)
    except SpecManifestError as error:
        problems += [f"the purity pin: {p}" for p in error.problems]
        pin = None
    if pin is not None and pin.stream not in d0.material_streams():
        problems.append(
            f"the pin's stream {pin.stream!r} is not a stream of the completed case"
        )
    try:
        weights = molecular_weights(d0.component_order)
    except SpecificationError as error:
        problems.extend(error.problems)
        weights = {}
    if problems:
        raise SpecificationError(problems)
    try:
        return gate.GateInputs.model_validate(
            {
                "columns": columns,
                "recycles": recycles,
                "feeds": feeds,
                "products": products,
                "energy_streams": [*d0.energy_streams.values(), *column_energy],
                "product": {"stream": product_stream, "component": component},
                "pin": None if pin is None else pin._asdict(),
                "component_order": list(d0.component_order),
                "molecular_weights": weights,
                "extra_reads": list(invariant_reads(d0)),
            }
        )
    except ValueError as error:
        raise SpecificationError(f"the gate's inputs: {error}") from error


# -- the plan's data -----------------------------------------------------------------------


TARGET_KINDS: tuple[str, ...] = (
    "stream",
    "energy_stream",
    "operation",
    "column",
    "tray_section",
    "condenser",
    "column_energy_stream",
    "column_spec",
    "fluid_package",
    "reaction_package_manager",
)


@dataclass(frozen=True)
class Target:
    """Where a COM object is, as the COM module reaches it: its kind, the HYSYS name, and
    for a column's sub-object its own name (a specification, an energy stream)."""

    kind: str
    name: str
    item: str | None = None


@dataclass(frozen=True)
class Check:
    """A value read and compared with the plan's (step 1). ``how``: ``get`` (a plain
    member), ``get_value`` (a RealVariable in ``unit``; -32767 reads as None) or
    ``names`` (a collection's ``Names``, a Names that returns nothing read as empty;
    it must include every name of ``expect`` when ``contains``, none of them when
    ``lacks``, else equal it). ``record_only`` records the read without a comparison."""

    target: Target
    member: str
    how: str
    use: str
    expect: Any = None
    unit: str | None = None
    record_only: bool = False
    contains: bool = False
    lacks: bool = False
    step = "read"


@dataclass(frozen=True)
class Write:
    """A value written and read back: ``set_value`` (a RealVariable's SetValue in
    ``unit``, read back with GetValue), ``put`` (a plain member) or ``set_values`` (a
    composition's SetValues, read back from ``ComponentMolarFractionValue``). ``tear``
    marks a tear estimate's write."""

    target: Target
    member: str
    how: str
    value: Any
    use: str
    read_back: str
    unit: str | None = None
    tear: bool = False
    step = "write"


@dataclass(frozen=True)
class Tag:
    """A column's energy stream tagged with its utility's HYSYS tag and read back; a
    utility that needs no tag is skipped and recorded as skipped."""

    target: Target
    utility: str
    tag: str | None
    needs_tag: bool
    step = "write"


@dataclass(frozen=True)
class Segments:
    """A bed's segment count: written (solver running, then the quiescence wait, then
    read back) only where step 1's read differs from the manifest's."""

    bed: str
    value: int
    step = "write"


@dataclass(frozen=True)
class Hold:
    step = "write"


@dataclass(frozen=True)
class Release:
    """The release and the quiescence wait (``wait_quiescent``)."""

    label: str
    observe_law: bool = False
    step = "solve"


@dataclass(frozen=True)
class BuildReactionSet:
    """The reaction set's block, one basis change (``build_reaction_set``)."""

    set_name: str
    law: HysysLaw
    run3_acceptance: bool = False
    step = "write"

    def matches(self, member: str, value: Any, expected: Any) -> bool:
        if self.run3_acceptance:
            return same_law_value(member, value, expected)
        return same_value(value, expected)


@dataclass(frozen=True)
class BedGeometry:
    """A bed's volume through its tube length at its fixed diameter: the tube count is
    read, the length written as V / (pi / 4 D^2 N) and read back (probe 10)."""

    bed: str
    volume: float
    diameter: float
    step = "write"


@dataclass(frozen=True)
class BedSet:
    """A bed's ``ReactionSet``, written with the solver held after ``EndBasisChange``
    through the handle that ``handle`` names (:data:`BED_SET_HANDLE`), and read back by
    its name."""

    bed: str
    set_name: str
    handle: str
    step = "write"


@dataclass(frozen=True)
class TeeSplits:
    """A tee's splits, written in the order ``AttachedProducts`` lists its products."""

    tee: str
    splits: Mapping[str, float]
    step = "write"


@dataclass(frozen=True)
class Activate:
    """A column's active specifications: each one listed by the column made active when
    it is in ``active``, inactive otherwise; read back through
    ``ActiveSpecifications.Names``."""

    column: str
    active: tuple[str, ...]
    step = "write"


@dataclass(frozen=True)
class Goal:
    """A column specification's goal: ``GoalValue`` (no unit) or ``Goal.SetValue``; its
    read-back waits for :class:`ReadGoals`."""

    column: str
    spec: str
    value: float
    unit: str | None
    step = "write"


@dataclass(frozen=True)
class AddTemperatureSpec:
    """The condenser-temperature specification, created with the solver free (probe
    11's phase C): ``Specifications.Add``, bound to the condenser's stage, its goal."""

    column: str
    name: str
    stage: str
    value: float
    unit: str
    step = "write"


@dataclass(frozen=True)
class ReadGoals:
    """Every goal read back through ``GoalValue``, in HYSYS's internal units, once the
    column has run."""

    column: str
    goals: tuple[tuple[str, float], ...]
    step = "read"


@dataclass(frozen=True)
class ColumnTest:
    """The column test of plan section 7.1: ``CfsConverged`` and every product known;
    when it fails, one ``cf.Run()`` and the wait, then the test again. ``run_first``
    runs the column before the first test (after an activation). A column that still
    fails on its final specifications ``final`` is run again from its start-up
    specifications ``startup`` (activate them, run, wait, activate ``final``, run, wait,
    test) up to ``retries`` times (:data:`COLUMN_RETRIES`); one that still fails stops
    the protocol."""

    column: str
    products: tuple[str, ...]
    run_first: bool = False
    startup: tuple[str, ...] = ()
    final: tuple[str, ...] = ()
    retries: int = 0
    step = "solve"


@dataclass(frozen=True)
class RecycleTest:
    """A recycle must read ``RecycleConvergence`` 1 (Converged) after its closure."""

    recycle: str
    step = "read"


Step = (
    Check
    | Write
    | Tag
    | Segments
    | Hold
    | Release
    | BuildReactionSet
    | BedGeometry
    | BedSet
    | TeeSplits
    | Activate
    | Goal
    | AddTemperatureSpec
    | ReadGoals
    | ColumnTest
    | RecycleTest
)


@dataclass(frozen=True)
class Block:
    """One block of the protocol: run under one deadline, the :class:`D1Timeouts` field
    ``timeout``."""

    name: str
    timeout: str
    steps: tuple[Step, ...]


@dataclass(frozen=True)
class BedPlan:
    """A bed as the reactor check and the snapshot read it."""

    hysys_name: str
    inlet: str
    outlet: str
    volume: float
    diameter: float
    pressure_drop: float
    segments: int


@dataclass(frozen=True)
class D1Timeouts:
    """Every deadline of D1, in seconds, each a required positive field with no default
    (point 10). Run 3's row sets each, and its watchdog above :meth:`total`.
    ``release_s`` bounds each release and its quiescence wait; ``column_s`` each column
    test with its one ``cf.Run()`` (and its retries); ``gate_s`` the gate's reads, the
    solver's among them; ``save_wait_s`` the wait for the saved file, a file check, not
    a COM call."""

    read_s: float
    tags_s: float
    segments_s: float
    reaction_set_s: float
    writes_s: float
    release_s: float
    column_s: float
    final_specs_s: float
    recycle_settings_s: float
    gate_s: float
    save_s: float
    save_wait_s: float
    snapshot_s: float

    def __post_init__(self) -> None:
        for item in fields(self):
            value = getattr(self, item.name)
            number = isinstance(value, int | float) and not isinstance(value, bool)
            try:
                finite = number and math.isfinite(value)
            except OverflowError:  # an int too large for a float
                finite = False
            if not finite or value <= 0:
                raise ValueError(
                    f"{item.name} must be a positive number of seconds, not {value!r}"
                )

    def total(self, *, recycles: int) -> float:
        """The longest D1 can take by its deadlines: each field once, the gate's
        deadline included, and one release and one column test more per recycle
        closed."""
        if isinstance(recycles, bool) or not isinstance(recycles, int) or recycles < 0:
            raise ValueError(f"recycles must be a whole number >= 0, not {recycles!r}")
        return sum(asdict(self).values()) + recycles * (self.release_s + self.column_s)

    def record(self) -> dict[str, float]:
        return asdict(self)


@dataclass(frozen=True)
class D1Plan:
    """The protocol for one case, as data, and what the COM module needs beside it."""

    manifest: Mapping[str, Any]
    manifest_sha256: str
    spec: SpecManifest
    d0: D0Record
    law: HysysLaw
    set_name: str
    gate_inputs: gate.GateInputs
    blocks: tuple[Block, ...]
    closure_order: tuple[str, ...]
    column: str
    column_products: tuple[str, ...]
    recycles: tuple[str, ...]
    beds: tuple[BedPlan, ...]
    product: tuple[str, str]
    inputs: Mapping[str, Any]
    since_verified: tuple[str, ...]
    lookup_names: Mapping[str, frozenset[str]]
    operation_kinds: Mapping[str, str]
    reactor_feeds: tuple[str, ...]
    reactor_outlets: tuple[str, ...]

    def uses(self) -> tuple[str, ...]:
        """Every use the plan's own steps name (``Check``, ``Write``), sorted. The other
        steps' uses are named by the COM module; ``test_specification_exec`` checks
        every access of a run against :data:`MEMBERS`."""
        return tuple(
            sorted(
                {
                    use
                    for block in self.blocks
                    for step in block.steps
                    for use in (
                        getattr(step, "use", None),
                        getattr(step, "read_back", None),
                    )
                    if use is not None
                }
            )
        )

    def deadline_total(self, timeouts: D1Timeouts) -> float:
        """Sum of core D1 deadlines. The Run 6 science hook has separate caller bounds."""
        total = timeouts.total(recycles=len(self.closure_order))
        if self.inputs["base_key_inputs"]["d1_version"] == CS4_CONDITIONED_VERSION:
            total += timeouts.read_s  # verify the actual solver after the excursion
        return total


# -- the planner (points 1, 4, 5 and 12) ------------------------------------------------------


def _sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def same_value(read: Any, wanted: Any, tol: float = READ_BACK_REL_TOL) -> bool:
    """Whether a value read agrees with the value wanted: finite numbers within ``tol``
    relative (|a - b| <= tol * max(1, |b|)), sequences item by item, others exactly. A
    number that is not finite, on either side, never agrees."""
    if isinstance(wanted, bool) or isinstance(read, bool):
        return read is wanted
    if isinstance(wanted, int | float) and isinstance(read, int | float):
        try:
            a, b = float(read), float(wanted)
        except OverflowError:
            return False
        if not (math.isfinite(a) and math.isfinite(b)):
            return False
        return abs(a - b) <= tol * max(1.0, abs(b))
    if isinstance(wanted, list | tuple) and isinstance(read, list | tuple):
        return len(read) == len(wanted) and all(
            same_value(a, b, tol) for a, b in zip(read, wanted, strict=True)
        )
    return read == wanted


def _is_law_code(value: Any) -> bool:
    if isinstance(value, bool) or not isinstance(value, int | float):
        return False
    return value != gate.SENTINEL and (isinstance(value, int) or value.is_integer())


def same_law_value(member: str, read: Any, expected: Any) -> bool:
    """Compare HYSYS enum codes exactly and continuous kinetic values at the read-back tolerance."""
    if member in ("Basis", "basis_code", "ReactionPhase", "phase"):
        return _is_law_code(read) and _is_law_code(expected) and read == expected
    return same_value(read, expected)


def _parse_solve_order(
    spec: SpecManifest, problems: list[str]
) -> list[tuple[str, str]]:
    """The items of ``solve_order`` by :data:`SOLVE_ORDER_WORDS`: (word, unit id), the
    word ``unit``, ``close`` or one of the last two words."""
    skip, feeds, tears = SOLVE_ORDER_WORDS
    out = []
    for i, item in enumerate(spec.solve_order):
        head = item.split(" (")[0].strip()
        if head.startswith(CLOSE_PREFIX):
            out.append(("close", head[len(CLOSE_PREFIX) :]))
        elif head == skip:
            continue
        elif head in (feeds, tears):
            out.append((head, ""))
        elif head in spec.units:
            out.append(("unit", head))
        else:
            problems.append(
                f"solve_order[{i}]: {item!r} is none of {', '.join(SOLVE_ORDER_WORDS)}, "
                "a unit or close:<id>"
            )
    seen = [u or word for word, u in out]
    twice = sorted({u for u in seen if seen.count(u) > 1})
    if twice:
        problems.append(f"solve_order names {', '.join(twice)} more than once")
    return out


def _value(value: Any, where: str, kind: str, problems: list[str]) -> float | None:
    """A manifest value as the number D1 writes, in :data:`WRITE_UNITS` for its kind."""
    if value is None:
        problems.append(f"{where}: is missing (D1 writes it)")
        return None
    if value.value is None:
        problems.append(f"{where}: waits")
        return None
    unit = WRITE_UNITS.get(kind)
    if unit is not None and value.unit != unit:
        problems.append(f"{where}: D1 writes it in {unit}, not {value.unit!r}")
        return None
    return float(value.value)


def _composition(
    fractions: Mapping[str, float] | None,
    order: Sequence[str],
    where: str,
    problems: list[str],
) -> tuple[float, ...] | None:
    if fractions is None:
        problems.append(f"{where}: is missing (D1 writes a feed's composition)")
        return None
    unknown = sorted(set(fractions) - set(order))
    if unknown:
        problems.append(
            f"{where}: {', '.join(unknown)} not in the component order {list(order)}"
        )
        return None
    total = math.fsum(fractions.values())
    if abs(total - 1.0) > spec_manifest.SUM_TOLERANCE:
        problems.append(f"{where}: the fractions sum to {total!r}, not 1")
        return None
    return tuple(float(fractions.get(c, 0.0)) for c in order)


def _stream_writes(
    name: str,
    *,
    T: float | None,
    P: float | None,
    F: float | None,
    x: tuple[float, ...] | None,
    t_use: str,
    flow_unit: str,
    tear: bool = False,
) -> list[Write]:
    """A feed's or a tear estimate's four writes, each read back."""
    target = Target("stream", name)
    writes = []
    if T is not None:
        writes.append(
            Write(
                target,
                "Temperature",
                "set_value",
                T,
                t_use,
                "material_stream.Temperature.GetValue.call",
                "C",
                tear,
            )
        )
    if P is not None:
        writes.append(
            Write(
                target,
                "Pressure",
                "set_value",
                P,
                "material_stream.Pressure.SetValue.call",
                "material_stream.Pressure.GetValue.call",
                "kPa",
                tear,
            )
        )
    if F is not None:
        writes.append(
            Write(
                target,
                "MolarFlow",
                "set_value",
                F,
                "material_stream.MolarFlow.SetValue.call@feed",
                "material_stream.MolarFlow.GetValue.call",
                flow_unit,
                tear,
            )
        )
    if x is not None:
        writes.append(
            Write(
                target,
                "ComponentMolarFraction",
                "set_values",
                x,
                "material_stream.ComponentMolarFraction.SetValues.call",
                "material_stream.ComponentMolarFractionValue.get",
                "",
                tear,
            )
        )
    return writes


def _unit_writes(
    unit_id: str,
    unit: Any,
    d0: D0Record,
    set_name: str,
    problems: list[str],
    bed_handle: str,
) -> list[Step]:
    """The writes of one unit's turn in ``solve_order`` (step 5)."""
    steps: list[Step] = []
    if isinstance(unit, Reactor):
        objects = dict(d0.substituted.get(unit_id, ()))
        names = {h.hysys_name for h in objects.values()}
        for i, bed in enumerate(unit.beds):
            where = f"units.{unit_id}.beds[{i}]"
            if bed.hysys_name not in names:
                problems.append(
                    f"{where}: {bed.hysys_name!r} is not an object D0 built"
                )
                continue
            specs = bed.specs
            dp = specs["PressureDrop"]
            if dp.unit != "kPa" or dp.value is None:
                problems.append(f"{where}.specs.PressureDrop: D1 writes it in kPa")
            else:
                steps.append(
                    Write(
                        Target("operation", bed.hysys_name),
                        "PressureDropValue",
                        "put",
                        float(dp.value),
                        "pfr.PressureDropValue.put",
                        "pfr.PressureDropValue.get",
                    )
                )
            diameter, volume = specs["diameter"], specs["volume"]
            if diameter.unit != "m" or diameter.value is None:
                problems.append(f"{where}.specs.diameter: D1 writes it in m")
                continue
            steps.append(
                Write(
                    Target("operation", bed.hysys_name),
                    "TubeDiameterValue",
                    "put",
                    float(diameter.value),
                    "pfr.TubeDiameterValue.put",
                    "pfr.TubeDiameterValue.get",
                )
            )
            if volume.value is None:
                problems.append(f"{where}.specs.volume: waits")
            elif volume.unit != "m3":
                problems.append(f"{where}.specs.volume: D1 writes it in m3")
            else:
                steps.append(
                    BedGeometry(
                        bed.hysys_name, float(volume.value), float(diameter.value)
                    )
                )
            steps.append(BedSet(bed.hysys_name, set_name, bed_handle))
        return steps
    if isinstance(unit, Tee):
        hysys_name = d0.operation_of(unit_id)[0] if unit_id in d0.units else None
        if hysys_name is None:
            problems.append(f"units.{unit_id}: not in the handle table")
            return steps
        splits = {}
        for split in unit.splits:
            stream = d0.streams.get(split.to)
            if stream is None:
                problems.append(
                    f"units.{unit_id}.splits: {split.to!r} is not in the handle table"
                )
                continue
            splits[stream] = float(split.fraction)
        op = d0.operations.get(hysys_name)
        if op is not None and set(op.products) != set(splits):
            problems.append(
                f"units.{unit_id}.splits: they go to {sorted(splits)}, the tee gives "
                f"{sorted(op.products)}"
            )
        steps.append(TeeSplits(hysys_name, MappingProxyType(splits)))
        return steps
    if isinstance(unit, Column):
        return _column_writes(unit_id, unit, d0, problems)
    if not isinstance(unit, PlainUnit):
        return steps
    try:
        hysys_name, type_name = d0.operation_of(unit_id)
    except SpecificationError as error:
        problems.extend(error.problems)
        return steps
    kind = KIND_OF_TYPE.get(type_name)
    if kind is None:
        problems.append(f"units.{unit_id}: D1 writes no {type_name!r}")
        return steps
    op = d0.operations.get(hysys_name)
    products = op.products if op is not None else ()
    for key, value in unit.specs.items():
        where = f"units.{unit_id}.specs.{key}"
        if key == "PressureDrop" and kind in ("heater", "cooler"):
            number = _value(value, where, "pressure", problems)
            if number is not None:
                steps.append(
                    Write(
                        Target("operation", hysys_name),
                        "PressureDrop",
                        "set_value",
                        number,
                        f"{kind}.PressureDrop.SetValue.call",
                        f"{kind}.PressureDrop.GetValue.call",
                        "kPa",
                    )
                )
        elif key == "VesselPressureDrop" and kind == "vessel":
            number = _value(value, where, "pressure", problems)
            if number is not None:
                steps.append(
                    Write(
                        Target("operation", hysys_name),
                        "VesselPressureDrop",
                        "set_value",
                        number,
                        "vessel.VesselPressureDrop.SetValue.call",
                        "vessel.VesselPressureDrop.GetValue.call@under_hold",
                        "kPa",
                    )
                )
        elif key in ("product_temperature", "product_pressure") and kind in (
            ("heater", "cooler")
            if key == "product_temperature"
            else ("pump", "compressor")
        ):
            if len(products) != 1:
                problems.append(
                    f"{where}: {hysys_name!r} gives {list(products)}, not one product"
                )
                continue
            if key == "product_temperature":
                number = _value(value, where, "temperature", problems)
                if number is not None:
                    steps.append(
                        Write(
                            Target("stream", products[0]),
                            "Temperature",
                            "set_value",
                            number,
                            "material_stream.Temperature.SetValue.call",
                            "material_stream.Temperature.GetValue.call",
                            "C",
                        )
                    )
            else:
                number = _value(value, where, "pressure", problems)
                if number is not None:
                    steps.append(
                        Write(
                            Target("stream", products[0]),
                            "Pressure",
                            "set_value",
                            number,
                            "material_stream.Pressure.SetValue.call",
                            "material_stream.Pressure.GetValue.call",
                            "kPa",
                        )
                    )
        elif key == "efficiency" and kind in ("pump", "compressor"):
            if value.value is None or value.unit != "%":
                problems.append(f"{where}: D1 writes an efficiency in %")
                continue
            member = (
                "AdiabaticEfficiencyValue"
                if kind == "pump"
                else "CompAdiabaticEffValue"
            )
            steps.append(
                Write(
                    Target("operation", hysys_name),
                    member,
                    "put",
                    float(value.value),
                    f"{kind}.{member}.put",
                    f"{kind}.{member}.get",
                )
            )
        else:
            problems.append(f"{where}: D1 writes no {key!r} on a {type_name!r}")
    return steps


def _goal_step(column: str, spec: Any, where: str, problems: list[str]) -> Goal | None:
    unit = spec.goal_unit
    if unit not in GOAL_INTERNAL_FACTORS:
        problems.append(f"{where}: D1 writes no goal in {unit!r}")
        return None
    return Goal(column, spec.name, float(spec.goal_value), unit)


def _column_writes(
    unit_id: str, column: Column, d0: D0Record, problems: list[str]
) -> list[Step]:
    """T-101's turn: the stage pressures, every specification inactive, the goals of
    the start-up specifications, of D0's specifications and of every other active one
    (the condenser-temperature specification is created in step 7), the start-up
    specifications active."""
    handle = d0.units.get(unit_id)
    if handle is None:
        problems.append(f"units.{unit_id}: not in the handle table")
        return []
    name = handle.hysys_name
    tray = Target("tray_section", name)
    steps: list[Step] = []
    for which, value in (
        ("Top", column.pressures.top),
        ("Bottom", column.pressures.bottom),
    ):
        number = _value(
            value, f"units.{unit_id}.pressures.{which.lower()}", "pressure", problems
        )
        if number is not None:
            steps.append(
                Write(
                    tray,
                    f"{which}StagePressure",
                    "set_value",
                    number,
                    f"tray_section.{which}StagePressure.SetValue.call",
                    f"tray_section.{which}StagePressure.GetValue.call",
                    "kPa",
                )
            )
    steps.append(Activate(name, ()))
    d0_specs = dict(d0.column_specs.get(unit_id, ()))
    startup = []
    for i, spec in enumerate(column.specs):
        where = f"units.{unit_id}.specs[{i}]"
        word = spec_manifest.role_word(spec.role)
        if word == "startup":
            step = _goal_step(name, spec, where, problems)
            if step is not None:
                steps.append(step)
            startup.append(spec.name)
        elif spec.type in ("clmcompfracspec", "clmcomprecoveryspec"):
            if d0_specs.get(spec.name) != spec.type:
                problems.append(
                    f"{where}: D0 created no {spec.type} named {spec.name!r}"
                )
                continue
            step = _goal_step(name, spec, where, problems)
            if step is not None:
                steps.append(step)
        elif spec.active and spec.type != "clmtempspec":
            step = _goal_step(name, spec, where, problems)
            if step is not None:
                steps.append(step)
    steps.append(Activate(name, tuple(startup)))
    return steps


def _final_spec_steps(
    unit_id: str, column: Column, d0: D0Record, problems: list[str]
) -> tuple[list[Step], tuple[str, ...]]:
    """Step 7: the condenser-temperature specification created; every goal read back;
    the active set; the column run."""
    name = d0.units[unit_id].hysys_name
    steps: list[Step] = []
    goals = []
    for i, spec in enumerate(column.specs):
        where = f"units.{unit_id}.specs[{i}]"
        if spec.goal_unit not in GOAL_INTERNAL_FACTORS:
            problems.append(f"{where}: D1 writes no goal in {spec.goal_unit!r}")
            continue
        goals.append(
            (spec.name, spec.goal_value * GOAL_INTERNAL_FACTORS[spec.goal_unit])
        )
        if spec.type == "clmtempspec":
            if spec.stage != CONDENSER:
                problems.append(
                    f"{where}: D1 binds a temperature spec to the {CONDENSER} only"
                )
                continue
            steps.append(
                AddTemperatureSpec(
                    name, spec.name, CONDENSER, spec.goal_value, spec.goal_unit
                )
            )
    active = tuple(s.name for s in column.specs if s.active)
    steps.append(ReadGoals(name, tuple(goals)))
    steps.append(Activate(name, active))
    return steps, active


def plan_d1(
    manifest: Mapping[str, Any],
    d0_record: Mapping[str, Any],
    design_basis: DesignBasis,
    *,
    product: tuple[str, str],
    registry: Registry,
    utilities: Mapping[str, Any],
    case_file: str | Path,
    run3_acceptance: bool = False,
    partial_held_stoichiometry: bool = False,
    conditioned_cs4: bool = False,
) -> D1Plan:
    """The protocol for the completed case, or a refusal before HYSYS starts (points 1,
    4, 5 and 12).

    ``manifest`` is the whole manifest that run 3's caller assembled
    (``spec_manifest.assemble``); ``d0_record`` the record D0 wrote; ``design_basis`` the
    typed design basis; ``product`` (stream id, component); ``registry`` the registry of
    COM members; ``utilities`` the workbook's utilities table as a plain mapping
    (``spec_manifest.utility_tag``); ``case_file`` the completed case, whose sha256 must
    be the record's. ``run3_acceptance=True`` selects the cs4 two-bed protocol of
    Haochen's run 3 answers of 30 November. Its original held-read rule is retained.
    With that protocol, ``partial_held_stoichiometry=True`` selects the separately
    versioned rule approved after Run 3. With both flags, ``conditioned_cs4=True``
    requests Run 6’s single excursion after the RCY-1, RCY-2 closures. Its caller
    must supply the registered science procedure and check the saved case on reopening.
    Raises :class:`SpecificationError`
    naming every problem."""
    problems: list[str] = []
    try:
        spec = spec_manifest.parse_manifest(manifest)
    except SpecManifestError as error:
        raise SpecificationError(
            [f"the manifest: {p}" for p in error.problems]
        ) from error
    try:
        spec_manifest.check_ready(spec)
    except SpecManifestError as error:
        problems += [f"the manifest is not ready: {p}" for p in error.problems]
    basis = HYSYS_RATE_BASIS
    if basis is None:
        problems.append(
            "HYSYS_RATE_BASIS waits for the oracle probe P16 (run 1d), part 0: the rate "
            "basis is not set"
        )
    elif basis not in RATE_BASES:
        problems.append(
            f"HYSYS_RATE_BASIS {basis!r} is not one of {', '.join(RATE_BASES)}"
        )
    if BED_SET_HANDLE not in BED_SET_HANDLES:
        problems.append(
            f"BED_SET_HANDLE {BED_SET_HANDLE!r} is not one of {', '.join(BED_SET_HANDLES)}"
        )
    try:
        d0 = read_d0_record(d0_record)
    except SpecificationError as error:
        raise SpecificationError(
            problems + [f"the d0 record: {p}" for p in error.problems]
        ) from error
    members = check_members(registry)
    problems += members.problems
    try:
        if _sha256_file(case_file) != d0.completed_case.get("sha256"):
            problems.append(
                f"the completed case {case_file} is not the one D0 recorded "
                "(completed_case.sha256)"
            )
    except OSError as error:
        problems.append(f"the completed case {case_file} cannot be read: {error}")
    order = d0.component_order
    reaction_sets = list(spec.reaction_sets.items())
    law = None
    set_name = ""
    if len(reaction_sets) != 1 or len(reaction_sets[0][1].reactions) != 1:
        problems.append("D1 builds one reaction set of one reaction at M1")
    else:
        set_name, reaction_set = reaction_sets[0]
        try:
            reaction = design_basis.reaction(reaction_set.reactions[0])
        except KeyError:
            problems.append(
                f"reaction_sets.{set_name}: the design basis holds no reaction "
                f"{reaction_set.reactions[0]!r}"
            )
        else:
            if basis in RATE_BASES:
                try:
                    law = hysys_law(reaction, basis)
                except SpecificationError as error:
                    problems += error.problems
            missing = [c for c in reaction.stoichiometry if c not in order]
            if missing:
                problems.append(
                    f"the reaction's species {missing} are not in the component order"
                )
    # the manifest against the handle table
    for stream_id, stream in spec.streams.items():
        held = d0.streams.get(stream_id)
        if held is not None and held != stream.hysys_name:
            problems.append(
                f"streams.{stream_id}: the manifest names {stream.hysys_name!r}, the "
                f"handle table {held!r}"
            )
    recycle_ids = [uid for uid, unit in spec.units.items() if isinstance(unit, Recycle)]
    for uid in recycle_ids:
        if uid not in d0.recycles:
            problems.append(f"units.{uid}: D0 inserted no such recycle")
    for uid, unit in spec.units.items():
        if isinstance(unit, PlainUnit | Tee | Column) and unit.hysys_name is not None:
            try:
                held = d0.operation_of(uid)[0]
            except SpecificationError as error:
                problems += error.problems
                continue
            if held != unit.hysys_name:
                problems.append(
                    f"units.{uid}: the manifest names {unit.hysys_name!r}, the handle "
                    f"table {held!r}"
                )
    if d0.d0_recycles.keys() != set(recycle_ids) or any(
        r.get("is_ignored") is not True for r in d0.d0_recycles.values()
    ):
        problems.append(
            f"recycles: D0's record must list {sorted(recycle_ids)} with is_ignored true"
        )
    problems += _operation_problems(spec, d0)
    columns = _columns(spec)
    if len(columns) != 1:
        problems.append("D1 specifies one column at M1")
    try:
        inputs = gate_inputs(spec, d0, product=product)
    except SpecificationError as error:
        problems += error.problems
        inputs = None
    word_order = _parse_solve_order(spec, problems)
    problems += _completeness_problems(spec, d0, word_order)
    try:
        closure = spec_manifest.closure_order(spec)
    except SpecManifestError as error:
        problems += [f"the closure order: {p}" for p in error.problems]
        closure = []
    if problems:
        raise SpecificationError(list(dict.fromkeys(problems)))
    [(column_id, column)] = columns.items()
    column_name = d0.units[column_id].hysys_name
    column_products = d0.operations[column_name].products
    readback = d0.d0_columns.get(column_id)
    if readback is None:
        raise SpecificationError(f"columns: D0's record holds no {column_id}")
    stage_problems = []
    if readback.trays != column.stages.value:
        stage_problems.append(
            f"columns.{column_id}.trays: D0 read {readback.trays}, the manifest has "
            f"{column.stages.value}"
        )
    wanted_feed = (f"{column.feed_stage.value}__{TRAY_SECTION}",)
    if readback.feed_stages != wanted_feed:
        stage_problems.append(
            f"columns.{column_id}.feed_stages: D0 read {list(readback.feed_stages)}, the "
            f"manifest has the feed at stage {column.feed_stage.value}"
        )
    if stage_problems:
        raise SpecificationError(stage_problems)
    beds = _bed_plans(spec, d0)
    if type(run3_acceptance) is not bool:
        raise SpecificationError("run3_acceptance must be a Boolean")
    if type(partial_held_stoichiometry) is not bool:
        raise SpecificationError("partial_held_stoichiometry must be a Boolean")
    if type(conditioned_cs4) is not bool:
        raise SpecificationError("conditioned_cs4 must be a Boolean")
    if conditioned_cs4 and (
        not partial_held_stoichiometry or tuple(closure) != ("RCY-1", "RCY-2")
    ):
        raise SpecificationError(
            "conditioned cs4 requires partial held stoichiometry and RCY-1 then RCY-2"
        )
    if partial_held_stoichiometry and not run3_acceptance:
        raise SpecificationError(
            "partial held stoichiometry requires the cs4 acceptance protocol"
        )
    if run3_acceptance and (
        d0.run_name != "m1_cs4"
        or (design_basis.case, set_name, law.reaction) != _RUN3_REACTION
        or tuple(bed.hysys_name for bed in beds) != _RUN3_BEDS
        or not isinstance(spec.units.get("R-101"), Reactor)
        or tuple(bed.hysys_name for bed in spec.units["R-101"].beds) != _RUN3_BEDS
        or basis != "concentration"
        or design_basis.property_package.name != "SRK"
    ):
        raise SpecificationError(
            "run 3 acceptance requires the two cs4 HDA beds on the SRK concentration basis"
        )
    d1_version = D1_VERSION
    if run3_acceptance:
        d1_version = (
            CS4_PARTIAL_STOICH_VERSION
            if partial_held_stoichiometry
            else RUN3_D1_VERSION
        )
        if conditioned_cs4:
            d1_version = CS4_CONDITIONED_VERSION
        # cs4 manifest's R-101 note and P16's measured active reaction.
        law = dataclasses.replace(law, reaction="HDA Catalytic")
    bed_handle = "add_handle" if run3_acceptance else BED_SET_HANDLE
    blocks = _blocks(
        spec,
        d0,
        law,
        set_name,
        word_order,
        closure,
        column_id,
        column,
        utilities,
        column_products,
        design_basis.property_package.name,
        run3_acceptance,
        bed_handle,
    )
    names = _lookup_names(spec, d0)
    reactor_feeds, reactor_outlets = _reactor_boundary(spec, d0)
    plan_inputs = {
        "manifest_sha256": spec.manifest_sha256,
        "d0_run_id": d0.run_id,
        "d0_record_sha256": hashlib.sha256(
            spec_manifest.canonical_json(_thaw(d0.record))
        ).hexdigest(),
        "completed_case_sha256": d0.completed_case.get("sha256"),
        "design_basis_sha256": hashlib.sha256(
            spec_manifest.canonical_json(design_basis.model_dump(mode="json"))
        ).hexdigest(),
        "registry_hysys": registry.hysys,
        "registry_sha256": _registry_sha256(registry),
        "rate_basis": basis,
        "interim_readings": {
            "IS_IGNORED_KINDS": list(IS_IGNORED_KINDS),
            "REACTION_SET_FIRST": REACTION_SET_FIRST,
            "BED_SET_HANDLE": bed_handle,
            "COLUMN_RETRIES": COLUMN_RETRIES,
        },
        "base_key_inputs": {
            "fork_case_sha256": d0.case_sha256,
            "manifest_sha256": spec.manifest_sha256,
            "ir_hashes": dict(d0.ir_hashes),
            "d0_version": d0.d0_version,
            "d1_version": d1_version,
        },
    }
    plan = D1Plan(
        manifest=_freeze(manifest),
        manifest_sha256=spec.manifest_sha256,
        spec=spec,
        d0=d0,
        law=law,
        set_name=set_name,
        gate_inputs=inputs,
        blocks=blocks,
        closure_order=tuple(closure),
        column=column_name,
        column_products=tuple(column_products),
        recycles=tuple(d0.recycles[r].hysys_name for r in closure),
        beds=beds,
        product=product,
        inputs=_freeze(plan_inputs),
        since_verified=members.since_verified,
        lookup_names=names,
        operation_kinds=MappingProxyType(
            {n: KIND_OF_TYPE.get(op.type, op.type) for n, op in d0.operations.items()}
        ),
        reactor_feeds=reactor_feeds,
        reactor_outlets=reactor_outlets,
    )
    unknown = check_members(registry, plan.uses()).problems
    if unknown:
        raise SpecificationError(unknown)
    return plan


def _operation_problems(spec: SpecManifest, d0: D0Record) -> list[str]:
    """Every operation the handle table names must be read back in
    ``structure_operations``, with a TypeName D1 knows; each bed takes one feed and gives
    one product."""
    problems = []
    named = [h.hysys_name for h in d0.units.values()]
    named += [h.hysys_name for objs in d0.substituted.values() for _r, h in objs]
    named += [r.hysys_name for r in d0.recycles.values()]
    for name in named:
        op = d0.operations.get(name)
        if op is None:
            problems.append(
                f"structure_operations: the handle table's {name!r} is not read back"
            )
        elif op.type not in KIND_OF_TYPE:
            problems.append(
                f"structure_operations.{name}: D1 knows no TypeName {op.type!r}"
            )
    for unit in spec.units.values():
        if not isinstance(unit, Reactor):
            continue
        for bed in unit.beds:
            op = d0.operations.get(bed.hysys_name)
            if op is not None and (len(op.feeds) != 1 or len(op.products) != 1):
                problems.append(
                    f"structure_operations.{bed.hysys_name}: a bed takes one feed and "
                    f"gives one product, not {list(op.feeds)} and {list(op.products)}"
                )
    return problems


def _writes_something(unit: Any) -> bool:
    """Whether a unit's turn in ``solve_order`` writes anything (a mixer's does not)."""
    if isinstance(unit, Reactor | Tee | Column):
        return True
    return isinstance(unit, PlainUnit) and bool(unit.specs)


def _completeness_problems(
    spec: SpecManifest, d0: D0Record, word_order: Sequence[tuple[str, str]]
) -> list[str]:
    """``solve_order`` must name every unit that has something to write, the feeds when
    the manifest has any, the tear estimates when D0 inserted any, and close only units
    of :data:`IS_IGNORED_KINDS`."""
    problems = []
    listed = {u for w, u in word_order if w == "unit"}
    for uid, unit in spec.units.items():
        if _writes_something(unit) and uid not in listed:
            problems.append(f"solve_order: names no {uid}, whose values D1 writes")
    words = {w for w, _u in word_order}
    _skip, feeds, tears = SOLVE_ORDER_WORDS
    if (
        any(s.molar_flow is not None for s in spec.streams.values())
        and feeds not in words
    ):
        problems.append(f"solve_order: names no {feeds!r}")
    if d0.tears and tears not in words:
        problems.append(f"solve_order: names no {tears!r}")
    for w, uid in word_order:
        if w != "close":
            continue
        unit = spec.units.get(uid)
        kind = "recycle" if isinstance(unit, Recycle) else type(unit).__name__.lower()
        if kind not in IS_IGNORED_KINDS:
            problems.append(
                f"solve_order: close:{uid} names a {kind}, not one of "
                f"{', '.join(IS_IGNORED_KINDS)} (IS_IGNORED_KINDS)"
            )
    return problems


def _bed_plans(spec: SpecManifest, d0: D0Record) -> tuple[BedPlan, ...]:
    beds = []
    for unit in spec.units.values():
        if not isinstance(unit, Reactor):
            continue
        for bed in unit.beds:
            op = d0.operations[bed.hysys_name]
            specs = bed.specs
            beds.append(
                BedPlan(
                    bed.hysys_name,
                    op.feeds[0],
                    op.products[0],
                    float(specs["volume"].value),
                    float(specs["diameter"].value),
                    float(specs["PressureDrop"].value),
                    int(specs["segments"].value),
                )
            )
    return tuple(beds)


def _reactor_boundary(
    spec: SpecManifest, d0: D0Record
) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """The streams that enter and leave the objects of the reactors D0 replaced (cs4:
    Heated Feed and Quench Gas in, Reactor Effluent out): the conversion's terms, as
    probe 11 counts them (``hysys_cs4_oracle.py``, ``conversion``)."""
    names = [
        h.hysys_name
        for uid, u in spec.units.items()
        if isinstance(u, Reactor)
        for _role, h in d0.substituted.get(uid, ())
    ]  # the record's order of the objects, so that the order of the result is fixed
    fed = [s for n in names for s in d0.operations[n].feeds]
    given = [s for n in names for s in d0.operations[n].products]
    feeds = tuple(dict.fromkeys(s for s in fed if s not in given))
    outlets = tuple(dict.fromkeys(s for s in given if s not in fed))
    return feeds, outlets


LOOKUP_WORDS: tuple[str, ...] = (
    "stream",
    "energy_stream",
    "column_flowsheet",
    "recycle",
    "operation",
)
"""The object words of the gate's lookup (``d_gate_handback.md`` section 8); the lookup
refuses any other word."""


def _lookup_names(spec: SpecManifest, d0: D0Record) -> Mapping[str, frozenset[str]]:
    """The names the gate's lookup serves, by object word (point 5): the handle table's,
    the objects D0 built and their internal streams, the column's energy streams (also
    kept apart as ``column_energy_stream``: they are reached through the column's
    flowsheet)."""
    operations = {h.hysys_name for h in d0.units.values()}
    operations |= {h.hysys_name for objs in d0.substituted.values() for _r, h in objs}
    recycles = {r.hysys_name for r in d0.recycles.values()}
    streams = set(d0.streams.values())
    streams |= {r.estimate for r in d0.recycles.values()}
    streams |= {n for pairs in d0.added_outlets.values() for _p, n in pairs}
    streams |= {n for pairs in d0.internal_streams.values() for _r, n in pairs}
    columns = {
        d0.units[uid].hysys_name
        for uid, u in spec.units.items()
        if isinstance(u, Column)
    }
    column_energy = {
        n
        for u in spec.units.values()
        if isinstance(u, Column)
        for n in (
            u.energy_streams.condenser.hysys_name,
            u.energy_streams.reboiler.hysys_name,
        )
    }
    return MappingProxyType(
        {
            "stream": frozenset(streams),
            "energy_stream": frozenset(set(d0.energy_streams.values()) | column_energy),
            "column_energy_stream": frozenset(column_energy),
            "column_flowsheet": frozenset(columns),
            "recycle": frozenset(recycles),
            "operation": frozenset(operations | recycles | columns),
        }
    )


def _blocks(
    spec: SpecManifest,
    d0: D0Record,
    law: HysysLaw,
    set_name: str,
    word_order: list[tuple[str, str]],
    closure: Sequence[str],
    column_id: str,
    column: Column,
    utilities: Mapping[str, Any],
    column_products: Sequence[str],
    package: str,
    run3_acceptance: bool,
    bed_handle: str,
) -> tuple[Block, ...]:
    """Steps 1 to 9 of point 1 as blocks; ``package`` is the design basis's property
    package, which D0 set (the manifest's completion block is never read here)."""
    problems: list[str] = []
    column_name = d0.units[column_id].hysys_name
    order = d0.component_order
    tray = Target("tray_section", column_name)
    readback = d0.d0_columns[column_id]
    package_target = Target("fluid_package", "the fluid package")
    case_target = Target("reaction_package_manager", "the reaction package manager")
    # step 1: the start reads
    checks: list[Step] = [
        Check(
            package_target,
            "PropertyPackageName",
            "get",
            "fluid_package.PropertyPackageName.get",
            package,
        ),
        Check(
            package_target,
            "Components",
            "names",
            "fluid_package.Components.Names.get",
            tuple(order),
        ),
        Check(
            package_target,
            "ReactionPackage.ReactionSets",
            "names",
            "fluid_package.ReactionPackage.ReactionSets.Names.get@no_set",
            (),
        ),
        Check(
            case_target,
            "ReactionSets",
            "names",
            "reaction_package_manager.ReactionSets.Names.get@no_set",
            (),
        ),
        Check(
            case_target,
            "Reactions",
            "names",
            "reaction_package_manager.Reactions.Names.get@no_reaction",
            (law.reaction,),
            lacks=True,
        ),
    ]
    for uid in closure:
        name = d0.recycles[uid].hysys_name
        checks += [
            Check(
                Target("operation", name),
                "IsIgnored",
                "get",
                "recycle.IsIgnored.get",
                True,
            ),
            Check(
                Target("operation", name),
                "RecycleConvergence",
                "get",
                "recycle.RecycleConvergence.get@ignored",
                d0.d0_recycles[uid].get("recycle_convergence"),
            ),
        ]
    for unit in spec.units.values():
        if isinstance(unit, Reactor):
            for bed in unit.beds:
                target = Target("operation", bed.hysys_name)
                checks += [
                    Check(
                        target,
                        "VoidFraction",
                        "get",
                        "pfr.VoidFraction.get",
                        float(bed.specs["void_fraction"].value),
                    ),
                    Check(
                        target,
                        "NumberOfSegments",
                        "get",
                        "pfr.NumberOfSegments.get",
                        record_only=True,
                    ),
                ]
    checks += [
        Check(
            tray,
            "NumberOfTrays",
            "get",
            "tray_section.NumberOfTrays.get",
            column.stages.value,
        ),
        Check(
            tray,
            "FeedStages",
            "names",
            "tray_section.FeedStages.Names.get",
            (f"{column.feed_stage.value}__{TRAY_SECTION}",),
        ),
        Check(
            tray,
            "TopStagePressure",
            "get_value",
            "tray_section.TopStagePressure.GetValue.call",
            readback.top_kPa,
            "kPa",
        ),
        Check(
            tray,
            "BottomStagePressure",
            "get_value",
            "tray_section.BottomStagePressure.GetValue.call",
            readback.bottom_kPa,
            "kPa",
        ),
        Check(
            Target("column", column_name),
            "Specifications",
            "names",
            "column_flowsheet.Specifications.Names.get",
            tuple(n for n, _t in d0.column_specs.get(column_id, ())),
            contains=True,
        ),
    ]
    for which in ("condenser", "reboiler"):
        energy = getattr(column.energy_streams, which)
        checks.append(
            Check(
                Target("column_energy_stream", column_name, energy.hysys_name),
                "HeatFlow",
                "is_known",
                "energy_stream.HeatFlow.IsKnown.get",
                record_only=True,
            )
        )
    blocks = [Block("read_start", "read_s", tuple(checks))]
    # step 2: the tags of the column's two energy streams
    tags: list[Step] = []
    for which in ("condenser", "reboiler"):
        energy = getattr(column.energy_streams, which)
        try:
            tag = spec_manifest.utility_tag(energy.utility, utilities)
        except SpecManifestError as error:
            problems += [
                f"units.{column_id}.energy_streams.{which}: {p}" for p in error.problems
            ]
            continue
        tags.append(
            Tag(
                Target("column_energy_stream", column_name, energy.hysys_name),
                energy.utility,
                tag.hysys_utility_tag,
                tag.needs_tag,
            )
        )
    blocks.append(Block("tags", "tags_s", tuple(tags)))
    # step 3: the segment counts
    segments = [
        Segments(bed.hysys_name, int(bed.specs["segments"].value))
        for unit in spec.units.values()
        if isinstance(unit, Reactor)
        for bed in unit.beds
    ]
    blocks.append(Block("segments", "segments_s", tuple(segments)))
    # step 5's writes, in solve_order
    _skip, feeds_word, tears_word = SOLVE_ORDER_WORDS
    writes: list[Step] = []
    for word, uid in word_order:
        if word == feeds_word:
            for stream_id, stream in spec.streams.items():
                if stream.molar_flow is None:
                    continue
                where = f"streams.{stream_id}"
                x = _composition(
                    stream.composition, order, f"{where}.composition", problems
                )
                writes += _stream_writes(
                    stream.hysys_name,
                    T=_value(stream.T, f"{where}.T", "temperature", problems),
                    P=_value(stream.P, f"{where}.P", "pressure", problems),
                    F=_value(
                        stream.molar_flow, f"{where}.molar_flow", "molar_flow", problems
                    ),
                    x=x,
                    t_use="material_stream.Temperature.SetValue.call@feed",
                    flow_unit=WRITE_UNITS["molar_flow"],
                )
        elif word == tears_word:
            for tear in d0.tears:
                where = f"completion.tears ({tear.stream_id})"
                handle = d0.recycles.get(tear.recycle_unit)
                if handle is None:
                    problems.append(
                        f"{where}: no recycle {tear.recycle_unit!r} in the handle table"
                    )
                    continue
                if (
                    tear.unit_T != WRITE_UNITS["temperature"]
                    or tear.unit_P != WRITE_UNITS["pressure"]
                ):
                    problems.append(f"{where}: D1 writes an estimate in C and kPa")
                    continue
                writes += _stream_writes(
                    handle.estimate,
                    T=tear.T,
                    P=tear.P,
                    F=tear.molar_flow,
                    x=_composition(
                        tear.composition, order, f"{where}.composition", problems
                    ),
                    t_use="material_stream.Temperature.SetValue.call@feed",
                    flow_unit=ESTIMATE_FLOW_UNIT,
                    tear=True,
                )
        elif word == "unit":
            writes += _unit_writes(
                uid, spec.units[uid], d0, set_name, problems, bed_handle
            )
    build = BuildReactionSet(set_name, law, run3_acceptance)
    if REACTION_SET_FIRST:
        # step 4, the reaction set under the hold, then step 5 (row D1's order)
        blocks.append(Block("reaction_set", "reaction_set_s", (Hold(), build)))
        blocks.append(Block("writes", "writes_s", tuple(writes)))
    else:
        # schemas section 2's order: the writes, then the reaction set, the beds' sets
        # and the tear estimates
        first = [
            s
            for s in writes
            if not isinstance(s, BedSet) and not getattr(s, "tear", False)
        ]
        later = [s for s in writes if isinstance(s, BedSet)]
        later += [s for s in writes if getattr(s, "tear", False)]
        blocks.append(Block("writes", "writes_s", (Hold(), *first)))
        blocks.append(Block("reaction_set", "reaction_set_s", (build, *later)))
    # steps 6 and 7
    blocks.append(
        Block("release", "release_s", (Release("open loop", run3_acceptance),))
    )
    blocks.append(
        Block(
            "column_startup",
            "column_s",
            (ColumnTest(column_name, tuple(column_products)),),
        )
    )
    final_steps, final = _final_spec_steps(column_id, column, d0, problems)
    startup = tuple(
        s.name for s in column.specs if spec_manifest.role_word(s.role) == "startup"
    )
    retry = {"startup": startup, "final": final, "retries": COLUMN_RETRIES}
    final_steps.append(
        ColumnTest(column_name, tuple(column_products), run_first=True, **retry)
    )
    blocks.append(Block("final_specs", "final_specs_s", tuple(final_steps)))
    # step 8: the recycles' settings under the hold, when there is a recycle to close
    settings: list[Step] = [Hold()] if closure else []
    for uid in closure:
        name = d0.recycles[uid].hysys_name
        unit = spec.units[uid]
        target = Target("operation", name)
        for member in SENSITIVITY_MEMBERS:
            settings.append(
                Write(
                    target,
                    member,
                    "put",
                    BASE_CASE_SENSITIVITY,
                    f"recycle.{member}.put",
                    f"recycle.{member}.get",
                )
            )
        settings.append(
            Write(
                target,
                "MaximumIterationsValue",
                "put",
                float(unit.max_iterations),
                "recycle.MaximumIterationsValue.put",
                "recycle.MaximumIterationsValue.get",
            )
        )
    if settings:
        blocks.append(Block("recycle_settings", "recycle_settings_s", tuple(settings)))
    # step 9: each recycle closed in turn
    for i, uid in enumerate(closure):
        name = d0.recycles[uid].hysys_name
        steps: list[Step] = [] if i == 0 else [Hold()]
        steps += [
            Write(
                Target("operation", name),
                "IsIgnored",
                "put",
                False,
                "recycle.IsIgnored.put",
                "recycle.IsIgnored.get",
            ),
            Release(f"close {uid}"),
        ]
        blocks.append(Block(f"close:{uid}", "release_s", tuple(steps)))
        blocks.append(
            Block(
                f"column:{uid}",
                "column_s",
                (
                    ColumnTest(column_name, tuple(column_products), **retry),
                    RecycleTest(name),
                ),
            )
        )
    if problems:
        raise SpecificationError(list(dict.fromkeys(problems)))
    return tuple(blocks)


# -- the reactor module's check (point 6) -------------------------------------------------


def _finite(value: Any) -> bool:
    return (
        isinstance(value, int | float)
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


def _state(
    reads: Mapping[str, Any], name: str, density: bool
) -> Mapping[str, Any] | str:
    """A stream's read state, or why it cannot be used (a value that was not read)."""
    state = reads.get(name)
    if not isinstance(state, Mapping):
        return f"no read of {name!r}"
    keys = ("T_C", "P_kPa", "molar_density") if density else ("T_C", "P_kPa")
    for key in keys:
        if not _finite(state.get(key)):
            return f"{name!r}: {key} was not read"
    flows = state.get("flows")
    if not isinstance(flows, Mapping) or not flows:
        return f"{name!r}: its component flows were not read"
    for component, flow in flows.items():
        if not _finite(flow):
            return f"{name!r}: the flow of {component} was not read"
    return state


def _z(state: Mapping[str, Any]) -> float:
    """Z = P / (rho R T) from a stream's pressure (kPa), temperature (C) and molar
    density (kgmole/m3)."""
    return state["P_kPa"] / (
        state["molar_density"] * reactor.R_GAS * (state["T_C"] + 273.15)
    )


def reactor_check(
    law: HysysLaw,
    beds: Sequence[BedPlan],
    reads: Mapping[str, Mapping[str, Any]],
    *,
    band: Band = REACTOR_CHECK_BAND,
) -> dict[str, Any]:
    """Each bed's exit against ``reactor.solve_bed`` at the inlet as read (point 6).

    ``reads`` maps a stream's name to ``{T_C, P_kPa, flows}`` (kgmole/h by component)
    and, on the concentration basis, ``molar_density`` (kgmole/m3): then A is multiplied
    by Zbar^-n, Zbar the mean Z at the bed's inlet and outlet (probe 14's part 0). The
    result is recorded and never stops the build; ``passed`` is False on any mismatch
    outside ``band``, on a read that is missing and on an error of the module."""
    rows = []
    passed = True
    stoichiometry = dict(zip(law.reactants, law.stoichiometry, strict=True))
    orders = {n: o for n, o in zip(law.reactants, law.forward_orders, strict=True) if o}
    density = law.basis == "concentration"
    for bed in beds:
        row: dict[str, Any] = {
            "bed": bed.hysys_name,
            "inlet": bed.inlet,
            "outlet": bed.outlet,
        }
        inlet = _state(reads, bed.inlet, density)
        outlet = _state(reads, bed.outlet, density)
        missing = [s for s in (inlet, outlet) if isinstance(s, str)]
        if missing:
            row.update(within=False, error="; ".join(missing))
            passed = False
            rows.append(row)
            continue
        try:
            a = law.A
            if law.basis == "concentration":
                zbar = (_z(inlet) + _z(outlet)) / 2.0
                a *= zbar ** (-law.order_sum)
                row["Zbar"] = zbar
            power = reactor.PowerLaw(
                A=a,
                E_over_R=law.E / reactor.R_GAS,
                orders=orders,
                basis=law.basis,
                beta=law.beta,
                source="the law D1 wrote (specification.hysys_law)",
            )
            reaction = reactor.Reaction(stoichiometry, law.base_component, power)
            feed = reactor.Stream(
                {c: float(f) for c, f in inlet["flows"].items()},
                inlet["T_C"] + 273.15,
                inlet["P_kPa"],
            )
            result = reactor.solve_bed(
                feed,
                reaction,
                reactor.NIST_WEBBOOK,
                reactor.Bed(bed.volume, bed.pressure_drop, bed.segments),
            )
            base = law.base_component
            read_conversion = 1.0 - outlet["flows"][base] / inlet["flows"][base]
            row.update(
                module_T_C=result.outlet.T - 273.15,
                read_T_C=outlet["T_C"],
                module_conversion=result.conversion,
                read_conversion=read_conversion,
            )
            row["dT_K"] = row["module_T_C"] - row["read_T_C"]
            row["d_conversion"] = row["module_conversion"] - row["read_conversion"]
            row["within"] = (
                abs(row["dT_K"]) <= band.kelvin
                and abs(row["d_conversion"]) <= band.conversion
            )
        except (
            AttributeError,
            KeyError,
            TypeError,
            ValueError,
            ArithmeticError,
        ) as error:
            row.update(within=False, error=f"{type(error).__name__}: {error}")
        passed = passed and row["within"] is True
        rows.append(row)
    return {"band": band._asdict(), "basis": law.basis, "beds": rows, "passed": passed}


# -- the match report (point 7) ---------------------------------------------------------------


def _components(snapshot: Mapping[str, Any]) -> list[str]:
    """The snapshot's component order, or the components its streams' flows name."""
    order = snapshot.get("components")
    if isinstance(order, list | tuple) and order:
        return [str(c) for c in order]
    names: dict[str, None] = {}
    for stream in (snapshot.get("streams") or {}).values():
        for c in (stream or {}).get("flows_kgmole_h") or {}:
            names[str(c)] = None
    return list(names)


def _named_in(keys: Iterable[str]) -> dict[str, list[str]]:
    """The beds, streams and duties that readings keyed as :func:`listed_readings`
    name."""
    found: dict[str, list[str]] = {"bed_exit_T_C": [], "stream": [], "duty_kW": []}
    for key in keys:
        rule, _sep, rest = str(key).partition(":")
        if not rest:
            continue
        if rule == "stream":
            name = (
                rest.split(":flow:")[0] if ":flow:" in rest else rest.rpartition(":")[0]
            )
            if name:
                found["stream"].append(name)
        elif rule in found:
            found[rule].append(rest)
    return found


def listed_readings(
    snapshot: Mapping[str, Any], oracle_keys: Iterable[str] = ()
) -> tuple[str, ...]:
    """The readings of :data:`MATCH_READINGS`, in its order, expanded over D1's snapshot
    and the oracle's readings: the conversion, each bed's exit, every stream's T, P, flow
    and component flows (over the snapshot's components), every duty. A bed, a stream or
    a duty on one side only is listed too, so that it fails as missing. Each is a path
    into the flat readings of :func:`snapshot_readings`."""
    extra = _named_in(oracle_keys)
    beds = dict.fromkeys([*(snapshot.get("beds") or {}), *extra["bed_exit_T_C"]])
    streams = dict.fromkeys([*(snapshot.get("streams") or {}), *extra["stream"]])
    duties = dict.fromkeys([*(snapshot.get("duties_kW") or {}), *extra["duty_kW"]])
    components = _components(snapshot)
    out: list[str] = []
    for rule in MATCH_READINGS:
        if rule == "conversion":
            out.append("conversion")
        elif rule == "bed_exit_T_C":
            out += [f"bed_exit_T_C:{bed}" for bed in beds]
        elif rule == "stream":
            for name in streams:
                out += [
                    f"stream:{name}:T_C",
                    f"stream:{name}:P_kPa",
                    f"stream:{name}:F_kgmole_h",
                ]
                out += [f"stream:{name}:flow:{c}" for c in components]
        elif rule == "duty_kW":
            out += [f"duty_kW:{name}" for name in duties]
        else:
            raise SpecificationError(f"MATCH_READINGS names an unknown rule {rule!r}")
    return tuple(out)


def snapshot_readings(snapshot: Mapping[str, Any]) -> dict[str, float | None]:
    """D1's snapshot as flat readings, keyed as :func:`listed_readings` names them."""
    out: dict[str, float | None] = {"conversion": snapshot.get("conversion")}
    for bed, state in (snapshot.get("beds") or {}).items():
        out[f"bed_exit_T_C:{bed}"] = (state or {}).get("outlet_T_C")
    components = _components(snapshot)
    for name, stream in (snapshot.get("streams") or {}).items():
        stream = stream or {}
        for key in ("T_C", "P_kPa", "F_kgmole_h"):
            out[f"stream:{name}:{key}"] = stream.get(key)
        flows = stream.get("flows_kgmole_h") or {}
        for c in components:
            out[f"stream:{name}:flow:{c}"] = flows.get(c)
    for name, duty in (snapshot.get("duties_kW") or {}).items():
        out[f"duty_kW:{name}"] = duty
    return out


def match_report(
    snapshot: Mapping[str, Any],
    *,
    oracle: Mapping[str, float] | None,
    tolerances: Mapping[str, float] | None,
    record_exists: bool,
    reactor: Mapping[str, Any] | None,
    law: Mapping[str, Any] | None = None,
    oracle_law: Mapping[str, Any] | None = None,
    observed_bed_sets: Mapping[str, str] | None = None,
    expected_bed_sets: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """The match of D1's base case against the oracle, on plain values (point 7).

    ``oracle`` holds the oracle's readings and ``tolerances`` each reading's tolerance,
    both keyed as :func:`listed_readings` (the adapter to P16's record waits for it).
    The verdict is ``pass`` only when each listed reading is present on both sides and
    within its tolerance, the reaction set agrees and the reactor check passed. A listed
    reading D1 has no value for gives ``failed``, also while the record is absent; one
    with no tolerance gives ``waits`` while the record is absent and ``failed`` once it
    exists; one the oracle has no value for gives ``failed``. ``not_compared`` lists the
    oracle's readings off the list. Run 6 supplies both bed-set mappings and
    distinguishes a missing comparison from a complete measured mismatch."""
    if (observed_bed_sets is None) != (expected_bed_sets is None):
        raise ValueError("supply both the observed and expected bed sets")
    mine = snapshot_readings(snapshot)
    oracle = dict(oracle or {})
    tolerances = dict(tolerances or {})
    listed = listed_readings(snapshot, oracle)
    rows = []
    failed, waits = [], []
    for reading in listed:
        value, other, tol = (
            mine.get(reading),
            oracle.get(reading),
            tolerances.get(reading),
        )
        row: dict[str, Any] = {
            "reading": reading,
            "d1": value,
            "oracle": other,
            "tolerance": tol,
        }
        if not _finite(value):
            row["result"] = "failed: D1 has no value"
        elif tol is None:
            row["result"] = "failed: no tolerance" if record_exists else "waits"
        elif not _finite(other):
            row["result"] = "failed: the oracle has no value"
        elif not _finite(tol) or tol < 0:
            row["result"] = "failed: the tolerance is not a number >= 0"
        else:
            row["distance"] = abs(value - other)
            row["result"] = "within" if row["distance"] <= tol else "failed: outside"
        if row["result"].startswith("failed"):
            failed.append(reading)
        elif row["result"] == "waits":
            waits.append(reading)
        rows.append(row)
    off_list = sorted(set(oracle) - set(listed))
    law_rows = None
    if law is not None and oracle_law:
        law_rows = {
            key: {
                "d1": law.get(key),
                "oracle": oracle_law.get(key),
                "same": same_law_value(key, law.get(key), oracle_law.get(key)),
            }
            for key in sorted(oracle_law)
        }
        if not all(r["same"] for r in law_rows.values()):
            failed.append("the reaction set")
    elif record_exists:
        failed.append("the reaction set: not compared")
    else:
        waits.append("the reaction set")
    reactor_passed = isinstance(reactor, Mapping) and reactor.get("passed") is True
    bed_rows = {}
    incomplete = []
    if expected_bed_sets is not None:
        for bed, target in expected_bed_sets.items():
            actual = observed_bed_sets.get(bed)
            same = actual == target
            bed_rows[bed] = {"d1": actual, "oracle": target, "same": same}
            if not isinstance(actual, str) or not actual.strip():
                incomplete.append(f"{bed}.ReactionSet was unreadable")
            if not same:
                failed.append(f"{bed}.ReactionSet")
        for row in rows:
            if row["result"] not in ("within", "failed: outside"):
                incomplete.append(f"{row['reading']}: {row['result']}")
        if law_rows is None:
            incomplete.append("the active reaction law was not compared")
        if not isinstance(reactor, Mapping) or not reactor.get("beds"):
            incomplete.append("the reactor check has no observed bed rows")
        else:
            incomplete.extend(
                f"{row['bed']}: {row['error']}"
                for row in reactor["beds"]
                if "error" in row
            )
    if incomplete:
        verdict = "incomplete"
    elif failed:
        verdict = "failed"
    elif not reactor_passed:
        verdict = "failed (reactor check)"
    elif waits:
        verdict = "waits"
    else:
        verdict = "pass"
    # the bench module holds the record's path (it imports this module, so not at the top)
    from .specification_exec import oracle_record_path

    return {
        "verdict": verdict,
        **({"bed_sets": bed_rows} if expected_bed_sets is not None else {}),
        **({"reason": "; ".join(incomplete)} if incomplete else {}),
        "statistic": MATCH_TOLERANCE_STATISTIC,
        "oracle_record": str(oracle_record_path()),
        "record_exists": record_exists,
        "readings": rows,
        "failed": failed,
        "waits": waits,
        "not_compared": off_list,
        "reaction_set": law_rows,
        "reactor_check": reactor,
    }


# -- the adapter to the oracle's record (point 7: "waits for the record") ------------------

ORACLE_TOLERANCE_SET = "tightened"
"""The set of part 8 of the oracle's record whose statistic is each reading's tolerance:
``"tightened"``, all six sensitivities of both recycles at 1 (the record's
``notes.tolerance``), the base case's sensitivity of :data:`MATCH_TOLERANCE_STATISTIC`."""

ORACLE_STATISTIC_FIELD = "max_abs_from_oracle"
"""The field of a reading in part 8 of the record that :data:`MATCH_TOLERANCE_STATISTIC`
names: the largest distance from the oracle's own value (the record's
``acceptance_tolerance.how``). The oracle's value is the reading's ``oracle`` field, the
reading on reopening, that each distance is measured from."""

ORACLE_LAW_MEMBERS: Mapping[str, str] = MappingProxyType(
    {
        "A": "ForwardFrequencyFactor",
        "E": "ForwardActivationEnergy",
        "beta": "ForwardTemperatureExponent",
        "A_reverse": "ReverseFrequencyFactor",
        "E_reverse": "ReverseActivationEnergy",
        "beta_reverse": "ReverseTemperatureExponent",
    }
)
"""The six Arrhenius members of the law as the record read it before the save
(``basis.R-101.catalytic_reaction_as_read.before_save.reaction``, the set the record
names for the comparison), by the key of :meth:`HysysLaw.as_json`."""

ORACLE_LAW_VECTORS: Mapping[str, str] = MappingProxyType(
    {
        "stoichiometry": "ReactantStoichCoefValue",
        "forward_orders": "ComponentForwardOrderValue",
        "reverse_orders": "ComponentReverseOrderValue",
    }
)
"""The law's vectors in the same read, in the order of the reactants the record wrote
(``law_written_values.reactants``, the base component first). With them and
:data:`ORACLE_LAW_MEMBERS`, the reactants, the base component, the basis, its units and
the phase are compared: run plan section 4's "its reaction, orders, basis and Arrhenius
parameters"."""

_STREAM_SUFFIXES: tuple[tuple[str, str], ...] = (
    ("/T_C", "T_C"),
    ("/P_kPa", "P_kPa"),
    ("/F_kgmole_h", "F_kgmole_h"),
)


class OracleInputs(NamedTuple):
    """What the match takes from the oracle's record: the oracle's readings and their
    tolerances keyed as :func:`listed_readings`, the law on the keys the record holds,
    the record keys that map to no reading of D1's list (they are not compared), and the
    readings whose value or tolerance D1 cannot use (each then fails the match as having
    no tolerance, as point 7 has it)."""

    readings: dict[str, float]
    tolerances: dict[str, float]
    law: dict[str, Any]
    unmapped: tuple[str, ...]
    bad: tuple[str, ...]


def _reading_key(key: str, components: Sequence[str]) -> str | None:
    """D1's key of one flat key of the record (its ``notes.flat_keys``): a stream's name
    may hold '/', so a key is split by its known prefix and suffix."""
    if key == "conversion":
        return "conversion"
    if key.startswith("duty/") and len(key) > len("duty/"):
        return f"duty_kW:{key[len('duty/') :]}"
    if key.startswith("bed/") and key.endswith("/T_out_C"):
        name = key[len("bed/") : -len("/T_out_C")]
        return f"bed_exit_T_C:{name}" if name else None
    if key.startswith("stream/"):
        rest = key[len("stream/") :]
        for component in components:
            suffix = f"/flow/{component}"
            if rest.endswith(suffix) and len(rest) > len(suffix):
                return f"stream:{rest[: -len(suffix)]}:flow:{component}"
        for suffix, word in _STREAM_SUFFIXES:
            if rest.endswith(suffix) and len(rest) > len(suffix):
                return f"stream:{rest[: -len(suffix)]}:{word}"
    return None


def _number_at(value: Any, where: str, problems: list[str]) -> float | None:
    if isinstance(value, bool) or not isinstance(value, int | float):
        problems.append(f"{where}: is not a number ({value!r})")
        return None
    try:
        number = float(value)
    except OverflowError:
        number = math.inf
    if not math.isfinite(number):
        problems.append(f"{where}: is not finite ({value!r})")
        return None
    return number


def oracle_match_inputs(record: Mapping[str, Any]) -> OracleInputs:
    """The adapter to the oracle's record (point 7): each reading of part 8's
    :data:`ORACLE_TOLERANCE_SET`, keyed as :func:`listed_readings`, with its ``oracle``
    value and its :data:`ORACLE_STATISTIC_FIELD` as the tolerance; and the law as the
    record read it before the save. A reading whose value or tolerance is not a finite
    number (a negative tolerance too) is listed in ``bad`` and left out, so that it
    fails the match. Raises :class:`SpecificationError` naming every problem of the
    record's form: part 8 missing (a record whose part 8 did not complete holds no
    tolerances: the record's ``notes.tolerance``), the components, a stream reading
    that maps to no reading of D1's (a component or a suffix D1 does not know), the law."""
    problems: list[str] = []
    if not isinstance(record, Mapping):
        raise SpecificationError("the oracle's record must be a JSON object")
    tolerance = record.get("acceptance_tolerance")
    per_reading = (
        tolerance.get("per_reading") if isinstance(tolerance, Mapping) else None
    )
    chosen = (
        per_reading.get(ORACLE_TOLERANCE_SET)
        if isinstance(per_reading, Mapping)
        else None
    )
    if not isinstance(chosen, Mapping) or not chosen:
        problems.append(
            f"acceptance_tolerance.per_reading.{ORACLE_TOLERANCE_SET}: is missing "
            "(part 8 did not complete)"
        )
        chosen = {}
    snapshot = record.get("snapshot")
    components = snapshot.get("components") if isinstance(snapshot, Mapping) else None
    if not isinstance(components, list | tuple) or not all(
        isinstance(c, str) and c for c in components
    ):
        problems.append("snapshot.components: must be a list of component names")
        components = []
    readings: dict[str, float] = {}
    tolerances: dict[str, float] = {}
    unmapped, bad, seen = [], [], set()
    for key, entry in chosen.items():
        key = str(key)
        mapped = _reading_key(key, components)
        where = f"acceptance_tolerance.per_reading.{ORACLE_TOLERANCE_SET}.{key}"
        if mapped is None:
            if key.startswith("stream/"):
                problems.append(f"{where}: maps to no reading of D1's")
            unmapped.append(key)
            continue
        if mapped in seen:
            problems.append(f"{where}: maps to {mapped!r} a second time")
            continue
        seen.add(mapped)
        found: list[str] = []
        if isinstance(entry, Mapping):
            value = _number_at(entry.get("oracle"), f"{where}.oracle", found)
            spread = _number_at(
                entry.get(ORACLE_STATISTIC_FIELD),
                f"{where}.{ORACLE_STATISTIC_FIELD}",
                found,
            )
        else:
            value = spread = None
            found.append(f"{where}: is not an object")
        if spread is not None and spread < 0:
            found.append(f"{where}.{ORACLE_STATISTIC_FIELD}: is negative")
        if found or value is None or spread is None:
            bad.append("; ".join(found))
            continue
        readings[mapped] = value
        tolerances[mapped] = spread
    law = _oracle_law(record, problems)
    if problems:
        raise SpecificationError([f"the oracle's record: {p}" for p in problems])
    return OracleInputs(readings, tolerances, law, tuple(sorted(unmapped)), tuple(bad))


def _whole(value: Any, where: str, problems: list[str]) -> Any:
    # The archived probe JSON stores enum codes as integers; -32767 is unknown.
    if not isinstance(value, int) or not _is_law_code(value):
        problems.append(f"{where}: is not a known whole number ({value!r})")
    return value


def _oracle_law(record: Mapping[str, Any], problems: list[str]) -> dict[str, Any]:
    """The law as the record read it before the save (``before_save.reaction``, the set
    it names for run 3's comparison): :data:`ORACLE_LAW_MEMBERS`,
    :data:`ORACLE_LAW_VECTORS` in the order of ``law_written_values.reactants``, the
    reactants and the base component (the first), the basis's name, code and units, and
    the phase."""
    root = "basis.R-101.catalytic_reaction_as_read"
    node: Any = record
    for part in ("basis", "R-101", "catalytic_reaction_as_read"):
        node = node.get(part) if isinstance(node, Mapping) else None
    saved = node.get("before_save") if isinstance(node, Mapping) else None
    read = saved.get("reaction") if isinstance(saved, Mapping) else None
    written = node.get("law_written_values") if isinstance(node, Mapping) else None
    if not isinstance(read, Mapping):
        problems.append(f"{root}.before_save.reaction: is missing")
        return {}
    where = f"{root}.before_save.reaction"
    reactants = written.get("reactants") if isinstance(written, Mapping) else None
    if (
        not isinstance(reactants, list)
        or not reactants
        or not all(isinstance(r, str) and r for r in reactants)
    ):
        problems.append(f"{root}.law_written_values.reactants: is not a list of names")
        reactants = []
    law: dict[str, Any] = {
        "reactants": list(reactants),
        "base_component": reactants[0] if reactants else None,
    }
    for key, member in ORACLE_LAW_MEMBERS.items():
        entry = read.get(member)
        value = entry.get("plain") if isinstance(entry, Mapping) else None
        law[key] = _number_at(value, f"{where}.{member}.plain", problems)
    for key, member in ORACLE_LAW_VECTORS.items():
        vector = read.get(member)
        if not isinstance(vector, list) or len(vector) != len(reactants):
            problems.append(f"{where}.{member}: is not one number per reactant")
            law[key] = None
            continue
        law[key] = [_number_at(v, f"{where}.{member}", problems) for v in vector]
    law["basis_code"] = _whole(read.get("Basis"), f"{where}.Basis", problems)
    law["phase"] = _whole(read.get("ReactionPhase"), f"{where}.ReactionPhase", problems)
    for key, member in (("basis_units", "BasisUnits"), ("rate_units", "RateUnits")):
        law[key] = read.get(member)
        if not isinstance(law[key], str):
            problems.append(f"{where}.{member}: is not a text")
    chosen = record.get("hysys_rate_basis")
    law["basis"] = chosen.get("value") if isinstance(chosen, Mapping) else None
    if law["basis"] not in RATE_BASES:
        problems.append(
            f"hysys_rate_basis.value: is not one of {', '.join(RATE_BASES)}"
        )
    return law


# -- run 3's caller: the arguments of basis_check.validate (point 8) ---------------------


def validator_arguments(
    plan: D1Plan, *, lookup: gate.Lookup, operations: Mapping[str, Any]
) -> dict[str, Any]:
    """The plain keyword arguments of ``basis_check.validate`` (point 8): the beds' void
    fractions, no range reads (cs4's only set has ``fitted_range`` unknown), the d0
    record, the case read back after the reopen (``operations``, from run 3's caller) and
    the live reader of the gate. Run 3's caller adds ``basis``, ``register`` and
    ``inputs`` and makes the call inside one ``session.deadline``."""
    return {
        "void_fractions": spec_manifest.void_fractions(plan.spec),
        "range_reads": None,
        "d0_record": _thaw(plan.d0.record),
        "operations": dict(operations),
        "reader": gate.live_reader(lookup, plan.d0.component_order),
    }
