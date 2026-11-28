"""Tests of D1.1, the two-stage gate (``sketch2sim.optim.gate``).

Every read is fake. No test starts HYSYS: the gate takes a lookup and a solver object,
and the tests pass plain stand-ins of the COM objects it reads (a strict fake object
model: a member it does not have raises ``AttributeError``, as pywin32 does). An
autouse guard makes the real COM factory and process table refuse for the length of
every test, so that no test can start HYSYS even by mistake.

The fake cases are built from recorded snapshots, never from a HYSYS run:

* cs4 from probe 11's oracle (``tools/hysys_probes/results/probe11_cs4_oracle.json``,
  ``snapshot``): the converged case at the old basis, both recycles converged at
  sensitivity 1, T-101 converged;
* cs5 from probe 12's drawn point (``probe12_cs5_a1.json``, ``drawn_streams``): no
  recycle, two reactions that change the mole count.

The stage-1 failures are edits of these cases. The two failed points of probe 11
(its log ``probe11_20261113_011736.jsonl``, records ``E.fail``) give the shape of two
of them: at purity 0.99999 T-101 failed, 4 streams read unknown and RCY-2 was
unconverged; at tube length 0, 13 streams read unknown, T-101 and both recycles were
unconverged. The log gives only the counts; which streams were unknown is a
reconstruction (the streams downstream of the failed unit), marked as such.

The catalogue entries are those of MANIFEST_SCHEMAS.md section 3, with shortened
notes, as the constraint catalogue's own tests write them; the outlet entry follows the
rule Haochen approved on 2026-11-27 (``constraints_outlet_brief.md``). The entries and
names marked illustrative are test fixtures, not entries of any case. The renderings
the gate codes were approved on 2026-11-27 (``d_gate_brief.md`` in the round's notes
folder).
"""

from __future__ import annotations

import contextlib
import copy
import json
import math
import os
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from sketch2sim.optim.constraints import (
    CONSTRAINT_FIELDS,
    Constraint,
    RatioTerm,
    Read,
    is_met,
    parse_constraint,
)
from sketch2sim.optim.gate import (
    BALANCE_REL_TOL,
    CONVERGED,
    DISP_E_EXCEPTION,
    FAILURE_LABELS,
    HIDDEN_KEYS,
    LABEL_PRECEDENCE,
    PURITY_PIN_TOL,
    RECORD_KEYS,
    RECYCLE_STATES,
    SENTINEL,
    SNAPSHOT_MEMBERS,
    VALUE_MEMBERS,
    Column,
    GateError,
    GateInputs,
    ReadRow,
    Recycle,
    Slacks,
    Snapshot,
    SolveOutcome,
    SolverState,
    classify,
    com_codes,
    gate_record,
    is_com_error,
    is_sentinel,
    is_timeout,
    live_reader,
    measure,
    no_product,
    read_snapshot,
    recycle_state,
    run_gate,
    write_gate_record,
)
from sketch2sim.optim.hysys import (
    HysysSession,
    RestartLimit,
    SessionError,
    SessionTimeout,
)
from sketch2sim.optim.hysys import processes as hysys_processes
from sketch2sim.optim.hysys import session as hysys_session
from sketch2sim.optim.hysys.com_facts import load_registry

E_ACCESSDENIED = -2147024891
E_FAIL = -2147467259
RPC_S_CALL_FAILED = -2147023170

RESULTS = Path(__file__).resolve().parents[2] / "tools" / "hysys_probes" / "results"
ORACLE = json.loads((RESULTS / "probe11_cs4_oracle.json").read_text(encoding="utf-8"))[
    "snapshot"
]
CS5 = json.loads((RESULTS / "probe12_cs5_a1.json").read_text(encoding="utf-8"))


# -- the guard: no test can start HYSYS ---------------------------------------------------


def _refuse(*args: Any, **kwargs: Any) -> Any:
    raise AssertionError(
        "a test of the gate tried to start HYSYS or list its processes"
    )


@pytest.fixture(autouse=True)
def no_hysys(monkeypatch: pytest.MonkeyPatch) -> None:
    """For the length of each test, the real COM factory and the real process table
    refuse (the idea of probe 14's stand-in, as a fixture, not an import side effect)."""
    monkeypatch.setattr(hysys_session, "_dispatch_ex", _refuse)
    monkeypatch.setattr(hysys_session, "WindowsProcessTable", _refuse)
    monkeypatch.setattr(hysys_processes, "WindowsProcessTable", _refuse)
    monkeypatch.setattr("sketch2sim.optim.hysys.WindowsProcessTable", _refuse)


def test_the_guard_refuses_a_session_with_the_real_process_table():
    with pytest.raises(AssertionError, match="tried to start HYSYS"):
        HysysSession()


# -- molecular weights: the formulas and IUPAC's abridged standard atomic weights ----

ATOMIC_WEIGHTS = {"H": 1.008, "C": 12.011, "N": 14.007, "O": 15.999}


def formula_weight(**atoms: int) -> float:
    """The molecular weight of a formula, in kg/kgmole."""
    return math.fsum(ATOMIC_WEIGHTS[atom] * n for atom, n in atoms.items())


CS4_MW = {
    "Toluene": formula_weight(C=7, H=8),
    "Hydrogen": formula_weight(H=2),
    "Methane": formula_weight(C=1, H=4),
    "Benzene": formula_weight(C=6, H=6),
}
CS5_MW = {
    "H2O": formula_weight(H=2, O=1),
    "Methanol": formula_weight(C=1, H=4, O=1),
    "Formaldehyde": formula_weight(C=1, H=2, O=1),
    "Hydrogen": formula_weight(H=2),
    "Oxygen": formula_weight(O=2),
    "Nitrogen": formula_weight(N=2),
}


def test_an_atom_balanced_reaction_keeps_mass_with_these_weights():
    # toluene + H2 -> benzene + methane; CH3OH + 1/2 O2 -> HCHO + H2O; CH3OH -> HCHO + H2
    hda = CS4_MW["Toluene"] + CS4_MW["Hydrogen"] - CS4_MW["Benzene"] - CS4_MW["Methane"]
    oxidation = (
        CS5_MW["Methanol"]
        + CS5_MW["Oxygen"] / 2
        - CS5_MW["Formaldehyde"]
        - CS5_MW["H2O"]
    )
    dehydrogenation = CS5_MW["Methanol"] - CS5_MW["Formaldehyde"] - CS5_MW["Hydrogen"]
    for gap in (hda, oxidation, dehydrogenation):
        assert abs(gap) < 1e-12


# -- the fake COM object model ------------------------------------------------------------


class ComError(Exception):
    """A stand-in of pywintypes.com_error: (hresult, text, exception info, argument)."""

    def __init__(self, hresult, text="", excepinfo=None, argerror=None):
        super().__init__(hresult, text, excepinfo, argerror)
        self.hresult = hresult
        self.strerror = text
        self.excepinfo = excepinfo
        self.argerror = argerror


def hysys_error(scode: int, text: str = "发生意外。") -> ComError:
    """A HYSYS error as the probe logs record it: DISP_E_EXCEPTION, with HYSYS's own
    code in the sixth item of the exception information (the text is the localized
    "Unexpected error" of the logs)."""
    return ComError(DISP_E_EXCEPTION, text, (0, None, None, None, 0, scode), None)


class FakeVariable:
    """A RealVariable: ``IsKnown`` and ``GetValue(unit)``, with a log of the units asked.
    An unknown variable reads the sentinel (probe 11 counted a stream unknown when its
    ``MolarFlow.GetValue("kgmole/h")`` read at or below -32766); a unit the fake does not
    hold raises a HYSYS error."""

    def __init__(self, by_unit: dict[str, float], known: bool = True):
        self.by_unit = dict(by_unit)
        self.known = known
        self.asked: list[str] = []

    @property
    def IsKnown(self) -> bool:
        return self.known

    def GetValue(self, unit: str) -> float:
        self.asked.append(unit)
        if not self.known:
            return SENTINEL
        if unit not in self.by_unit:
            raise hysys_error(E_FAIL)
        return self.by_unit[unit]


class FakeStream:
    """A material stream: ``MolarFlow`` and ``Temperature`` (RealVariables) and the two
    component vectors in the fluid package's order, flows in kgmole/s (facts file
    section 3). An unknown stream reads -32767 everywhere."""

    def __init__(self, flows_kgmole_h, order, T_C=25.0, known=True, fractions=None):
        self.order = tuple(order)
        self.vector_reads: list[str] = []
        self.T_C = T_C
        self.set(flows_kgmole_h, known=known, fractions=fractions)

    def set(self, flows_kgmole_h, known=True, fractions=None) -> None:
        self.flows = {c: float(flows_kgmole_h.get(c, 0.0)) for c in self.order}
        self.known = known
        total = math.fsum(self.flows.values())
        if fractions is None:
            fractions = {
                c: (f / total if total > 0 else 0.0) for c, f in self.flows.items()
            }
        self.fractions = {c: float(fractions.get(c, 0.0)) for c in self.order}
        self.MolarFlow = FakeVariable({"kgmole/h": total}, known)
        self.Temperature = FakeVariable({"C": self.T_C}, known)

    @property
    def ComponentMolarFlowValue(self) -> tuple[float, ...]:
        self.vector_reads.append("ComponentMolarFlowValue")
        if not self.known:
            return tuple(SENTINEL for _ in self.order)
        return tuple(self.flows[c] / 3600.0 for c in self.order)

    @property
    def ComponentMolarFractionValue(self) -> tuple[float, ...]:
        self.vector_reads.append("ComponentMolarFractionValue")
        if not self.known:
            return tuple(SENTINEL for _ in self.order)
        return tuple(self.fractions[c] for c in self.order)


class FakeEnergyStream:
    def __init__(self, kW: float, known: bool = True):
        self.HeatFlow = FakeVariable({"kW": kW}, known)


class FakeColumn:
    """A column's ``ColumnFlowsheet``: the three members the snapshot reads."""

    def __init__(self, converged=True, dof=0, solving=False):
        self.CfsConverged = converged
        self.DegreesOfFreedom = dof
        self.SolvingStatus = solving


class FakeRecycle:
    def __init__(self, state=CONVERGED):
        self.RecycleConvergence = state


class FakeSolver:
    def __init__(self, solving=False):
        self.IsSolving = solving


class FakeOperation:
    """A unit operation with the members a test gives it, such as ``DutyValue``."""

    def __init__(self, **members: Any):
        for name, value in members.items():
            setattr(self, name, value)


class FakeCase:
    """The objects of a case by (object word, name), and the lookup the gate is given."""

    def __init__(self) -> None:
        self.objects: dict[tuple[str, str], Any] = {}
        self.Solver = FakeSolver()
        self.asked: list[tuple[str, str]] = []

    def add(self, kind: str, name: str, obj: Any) -> Any:
        self.objects[(kind, name)] = obj
        return obj

    def lookup(self, kind: str, name: str) -> Any:
        self.asked.append((kind, name))
        try:
            return self.objects[(kind, name)]
        except KeyError:
            raise LookupError(f"no {kind} named {name!r}") from None

    def stream(self, name: str) -> FakeStream:
        return self.objects[("stream", name)]


# -- cs4: probe 11's oracle ----------------------------------------------------------------

CS4_ORDER = tuple(ORACLE["components"])  # Toluene, Hydrogen, Methane, Benzene
CS4_ENERGY_STREAMS = tuple(ORACLE["duties_kW"])

CS4_INPUTS: dict[str, Any] = {
    "columns": [
        {
            "name": "T-101",
            "feeds": ["Column Feed"],
            "products": ["Drum Gas", "Benzene Product", "Column Bottoms"],
        }
    ],
    "recycles": [
        {"name": "RCY-1", "inlet": "Separator Gas", "outlet": "Separator Gas RCY"},
        {"name": "RCY-2", "inlet": "Column Bottoms", "outlet": "Column Bottoms RCY"},
    ],
    "feeds": ["Toluene", "Hydrogen"],
    "products": ["Benzene", "S16", "Flash Gas", "Drum Gas", "V-101 Vent"],
    "energy_streams": list(CS4_ENERGY_STREAMS),
    "product": {"stream": "Benzene", "component": "Benzene"},
    "pin": {"stream": "Benzene", "component": "Benzene", "value": 0.995},
    "component_order": list(CS4_ORDER),
    "molecular_weights": CS4_MW,
    "extra_reads": [
        {
            "object": "stream",
            "name": "V-101 Vent",
            "member": "MolarFlow",
            "unit": "kgmole/h",
            "note": "the added outlet's no_flow term (completion.py)",
        }
    ],
}


def cs4_inputs(**changes: Any) -> GateInputs:
    data = copy.deepcopy(CS4_INPUTS)
    data.update(changes)
    return GateInputs.model_validate(data)


def cs4_case() -> FakeCase:
    case = FakeCase()
    for name, stream in ORACLE["streams"].items():
        case.add(
            "stream",
            name,
            FakeStream(stream["flows_kgmole_h"], CS4_ORDER, T_C=stream["T_C"]),
        )
    for name, kW in ORACLE["duties_kW"].items():
        case.add("energy_stream", name, FakeEnergyStream(kW))
    case.add("column_flowsheet", "T-101", FakeColumn())
    for name in ("RCY-1", "RCY-2"):
        case.add("recycle", name, FakeRecycle())
    return case


def judge(case: FakeCase, inputs: GateInputs | None = None, reads=()):
    inputs = inputs if inputs is not None else cs4_inputs()
    snapshot = read_snapshot(case.lookup, case.Solver, inputs, reads)
    return classify(SolveOutcome(), snapshot, inputs)


def make_unknown(case: FakeCase, *names: str) -> None:
    for name in names:
        stream = case.stream(name)
        stream.set(stream.flows, known=False)


# the streams of probe 11's failed points; the log gives the counts only (4 and 13),
# so the lists are reconstructions: the streams downstream of the failed unit
PURITY_FAIL_UNKNOWN = ("Drum Gas", "Benzene Product", "Column Bottoms", "Benzene")
TUBE_LENGTH_0_UNKNOWN = (
    "Reactor Effluent",
    "Cooled Reactor Effluent",
    "Separator Gas",
    "Separator Liquid",
    "Liquid Feed",
    "Flash Gas",
    "Column Feed",
    "V-102 outlet to tee (overhead)",
    "S16",
    "Drum Gas",
    "Benzene Product",
    "Column Bottoms",
    "Benzene",
)


# -- cs5: probe 12's drawn point -------------------------------------------------------------

CS5_STREAMS = CS5["drawn_streams"]
CS5_ORDER = tuple(CS5_STREAMS["Water feed"]["flows_kgmole_h"])

CS5_INPUTS: dict[str, Any] = {
    # the absorber's operation name is illustrative
    "columns": [
        {
            "name": "A-101",
            "feeds": ["Process water to absorber", "Cooled product to absorber"],
            "products": ["Absorbed product from absorber", "Vapour from absorber"],
        }
    ],
    "feeds": ["Water feed", "Methanol feed", "Air feed", "Process water to absorber"],
    "products": [
        "Absorbed product from absorber",
        "Vapour from absorber",
        "Liquid from reactor",
    ],
    "energy_streams": list(CS5["drawn_duties_kW"]),
    "product": {
        "stream": "Absorbed product from absorber",
        "component": "Formaldehyde",
    },
    "component_order": list(CS5_ORDER),
    "molecular_weights": CS5_MW,
    "extra_reads": [
        {
            "object": "stream",
            "name": "Liquid from reactor",
            "member": "MolarFlow",
            "unit": "kgmole/h",
        }
    ],
}


def cs5_inputs() -> GateInputs:
    return GateInputs.model_validate(copy.deepcopy(CS5_INPUTS))


def cs5_case() -> FakeCase:
    case = FakeCase()
    for name, stream in CS5_STREAMS.items():
        case.add(
            "stream",
            name,
            FakeStream(stream["flows_kgmole_h"], CS5_ORDER, T_C=stream["T_C"]),
        )
    for name, kW in CS5["drawn_duties_kW"].items():
        case.add("energy_stream", name, FakeEnergyStream(kW))
    case.add("column_flowsheet", "A-101", FakeColumn())
    return case


# -- the catalogue entries of MANIFEST_SCHEMAS.md section 3 ----------------------------

HEATED_FEED_FLOWS = ORACLE["streams"]["Heated Feed"]["flows_kgmole_h"]
BENZENE_PRODUCT_T_C = ORACLE["streams"]["Benzene Product"]["T_C"]
REACTOR_EFFLUENT_T_C = ORACLE["streams"]["Reactor Effluent"]["T_C"]
V101_DRUM_LIQUID_KGMOLE_H = ORACLE["streams"]["Drum Liquid"]["F_kgmole_h"]

DT_MIN_FROM = "design_basis.utilities.dT_min (workbook:sizing.dT_min_C)"

REACTOR_BED1_T_MAX: dict[str, Any] = {
    "type": "upper_limit",
    "read": {
        "object": "stream",
        "name": "R-101 Bed 1 Outlet",
        "member": "Temperature",
        "unit": "C",
        "note": "the product of R-101 Bed 1; the schemas leave its name open, and "
        "this is probe 14's rendering (session B's default)",
    },
    "limit": {"value": 655, "unit": "C"},
    "source": "operating_windows (hard; lit:Turton et al., 4th edition, Problem 13.11)",
    "slack_scale": {"value": 10, "unit": "K", "from": DT_MIN_FROM},
}

REACTOR_BED2_T_MAX: dict[str, Any] = {
    "type": "upper_limit",
    "read": {
        "object": "stream",
        "name": "Reactor Effluent",
        "member": "Temperature",
        "unit": "C",
    },
    "limit": {"value": 655, "unit": "C"},
    "source": "operating_windows (hard; lit:Turton et al., 4th edition, Problem 13.11)",
    "slack_scale": {"value": 10, "unit": "K", "from": DT_MIN_FROM},
}

H2_RATIO: dict[str, Any] = {
    "type": "ratio_limit",
    "read": {
        "numerator": {
            "object": "stream",
            "name": "Heated Feed",
            "member": "ComponentMolarFlowValue",
            "components": ["Hydrogen"],
        },
        "denominator": {
            "object": "stream",
            "name": "Heated Feed",
            "member": "ComponentMolarFlowValue",
            "components": ["Toluene", "Benzene"],
        },
        "unit": "mol/mol",
    },
    "limit": {"min": 5, "unit": "mol/mol"},
    "source": "operating_windows (hard)",
    "slack_scale": {"value": 5, "unit": "mol/mol", "from": "the limit itself"},
}

CONDENSER_UTILITY: dict[str, Any] = {
    "type": "temperature_approach",
    "read": {
        "object": "stream",
        "name": "Benzene Product",
        "member": "Temperature",
        "unit": "C",
    },
    "limit": {
        "supply_T": {
            "value": 30,
            "unit": "C",
            "from": "design_basis.utilities.cooling_water.supply_T "
            "(workbook:utilities.Cooling Water)",
        },
        "dT_min": {"value": 10, "unit": "K", "from": DT_MIN_FROM},
        "side": "above",
    },
    "source": "plausibility rule",
    "slack_scale": {"value": 10, "unit": "K", "from": DT_MIN_FROM},
}

PURITY_MIN_CS5: dict[str, Any] = {
    "type": "purity_min",
    "read": {
        "object": "stream",
        "name": "Absorbed product from absorber",
        "member": "ComponentMolarFractionValue",
        "components": ["Formaldehyde"],
        "unit": "mol fraction",
    },
    "limit": {"value": 0.2606, "unit": "mol fraction"},
    "source": "design_basis.product.purity_min (workbook:run.purity_min)",
    "slack_scale": {"value": 0.7394, "unit": "mol fraction", "from": "1 - purity_min"},
}

# the outlet entry (W16.1), written as the variables part's code will write it
OUTLET_REL_TOL = 1e-6  # the approved r; its home in code is session B's completion.py
V101_TAU = OUTLET_REL_TOL * V101_DRUM_LIQUID_KGMOLE_H  # 1.441e-4 kgmole/h

OUTLET_V101: dict[str, Any] = {
    "type": "upper_limit",
    "read": {
        "object": "stream",
        "name": "V-101 Vent",
        "member": "MolarFlow",
        "unit": "kgmole/h",
    },
    "limit": {"value": V101_TAU, "unit": "kgmole/h"},
    "source": "W16.1 (completion outlet, no flow): 1e-6 x the base-case flow of the "
    "vessel's drawn outlet",
    "slack_scale": {"value": V101_TAU, "unit": "kgmole/h", "from": "the limit itself"},
}

# illustrative: H-101's duty, with the gate record example's 8400 kW as its scale
H101_DUTY_SIGN: dict[str, Any] = {
    "type": "duty_sign",
    "read": {
        "object": "energy_stream",
        "name": "Q-H-101",
        "member": "HeatFlow",
        "unit": "kW",
    },
    "limit": {"value": 0, "unit": "kW", "sign": "positive"},
    "source": "illustrative (test only)",
    "slack_scale": {"value": 8400, "unit": "kW", "from": "base case (illustrative)"},
}

CS4_ENTRIES = {
    "reactor_bed1_T_max": REACTOR_BED1_T_MAX,
    "reactor_bed2_T_max": REACTOR_BED2_T_MAX,
    "h2_ratio": H2_RATIO,
    "condenser_utility": CONDENSER_UTILITY,
    "outlet_V-101_vapour": OUTLET_V101,
    "duty_H-101": H101_DUTY_SIGN,
}


def parsed(entries: dict[str, dict[str, Any]]) -> dict[str, Constraint]:
    return {
        entry_id: parse_constraint({k: e[k] for k in CONSTRAINT_FIELDS})
        for entry_id, e in entries.items()
    }


class DictReader:
    """The catalogue's fake backend: values by (name, member), with a log of the reads."""

    def __init__(self, values: dict[tuple[str, str], Any]):
        self.values = values
        self.asked: list[Read | RatioTerm] = []

    def __call__(self, handle: Read | RatioTerm) -> Any:
        self.asked.append(handle)
        return self.values[(handle.name, handle.member)]


def oracle_reader(**changes: Any) -> DictReader:
    """The example entries' reads on probe 11's oracle. Bed 1 has no read there (the
    beds are not built yet), so its exit is given at 655 C, the design rule of decision
    15 (1); the H-101 duty is the gate record example's 8400 kW."""
    values: dict[tuple[str, str], Any] = {
        ("R-101 Bed 1 Outlet", "Temperature"): 655.0,
        ("Reactor Effluent", "Temperature"): REACTOR_EFFLUENT_T_C,
        ("Heated Feed", "ComponentMolarFlowValue"): dict(HEATED_FEED_FLOWS),
        ("Benzene Product", "Temperature"): BENZENE_PRODUCT_T_C,
        ("V-101 Vent", "MolarFlow"): 0.0,
        ("Q-H-101", "HeatFlow"): 8400.0,
    }
    values.update({tuple(key.split("|")): value for key, value in changes.items()})
    return DictReader(values)


def cs4_point_case() -> FakeCase:
    """The oracle with the stream that bed 1's limit reads (at the design rule's 655 C;
    the beds are not built yet)."""
    case = cs4_case()
    heated = ORACLE["streams"]["Heated Feed"]["flows_kgmole_h"]
    case.add("stream", "R-101 Bed 1 Outlet", FakeStream(heated, CS4_ORDER, T_C=655.0))
    return case


# -- the labels -------------------------------------------------------------------------


def test_the_nine_failure_labels_of_schemas_section_6():
    assert FAILURE_LABELS == (
        "com_error",
        "timeout",
        "recycle_unconverged",
        "column_unconverged",
        "sentinel",
        "balance",
        "over_specified",
        "spec_not_met",
        "no_product",
    )
    assert len(set(FAILURE_LABELS)) == 9


def test_the_precedence_holds_the_same_nine_labels():
    assert sorted(LABEL_PRECEDENCE) == sorted(FAILURE_LABELS)
    assert LABEL_PRECEDENCE == (
        "timeout",
        "com_error",
        "over_specified",
        "column_unconverged",
        "sentinel",
        "recycle_unconverged",
        "balance",
        "spec_not_met",
        "no_product",
    )


def test_the_approved_constants():
    assert BALANCE_REL_TOL == 1e-4
    assert PURITY_PIN_TOL == 1e-4
    assert SENTINEL == -32767.0


# -- the solve outcome --------------------------------------------------------------------


def test_a_session_timeout_is_a_timeout():
    assert is_timeout(SessionTimeout("no answer within 60 s: PID 35576 killed"))


def test_a_timeout_caused_by_the_com_error_of_its_own_kill_is_a_timeout():
    # Probe 14: the pending call raised RPC_S_CALL_FAILED once the watchdog had killed
    # HYSYS; HysysSession.deadline raises SessionTimeout from that error.
    try:
        try:
            raise ComError(RPC_S_CALL_FAILED, "The remote procedure call failed.")
        except ComError as error:
            raise SessionTimeout("no answer within 60 s: PID 35576 killed") from error
    except SessionTimeout as timeout:
        assert is_timeout(timeout)
        assert is_com_error(timeout.__cause__)
        assert not is_com_error(timeout)
        stage1 = classify(SolveOutcome(timeout, "solve"), None, cs4_inputs())
        assert stage1.failure_label == "timeout"
        assert stage1.hidden["com_error"] is None


@pytest.mark.parametrize(
    "error",
    [
        None,
        SessionError("the own process still runs"),
        RestartLimit("3 consecutive restarts with no completed solve"),
        ComError(E_FAIL),
        RuntimeError("not a solve outcome"),
    ],
)
def test_only_a_session_timeout_is_a_timeout(error):
    assert not is_timeout(error)


def test_the_codes_of_a_hysys_error():
    # Probe 8's and probe 2's logs: (-2147352567, ..., (0, None, None, None, 0,
    # -2147024891), None) on SpecifiedStage before the binding and on
    # Condenser.VesselPressure.
    assert com_codes(hysys_error(E_ACCESSDENIED)) == (DISP_E_EXCEPTION, E_ACCESSDENIED)
    assert com_codes(hysys_error(E_FAIL)) == (DISP_E_EXCEPTION, E_FAIL)
    assert is_com_error(hysys_error(E_FAIL))


def test_a_com_error_without_hysys_s_own_code():
    assert com_codes(ComError(RPC_S_CALL_FAILED)) == (RPC_S_CALL_FAILED, None)
    # DISP_E_EXCEPTION with no exception information: no inner code
    assert com_codes(ComError(DISP_E_EXCEPTION)) == (DISP_E_EXCEPTION, None)
    assert com_codes(ComError(DISP_E_EXCEPTION, "x", (0, None))) == (
        DISP_E_EXCEPTION,
        None,
    )
    # an inner code is read only under DISP_E_EXCEPTION
    assert com_codes(ComError(E_FAIL, "x", (0, None, None, None, 0, -1))) == (
        E_FAIL,
        None,
    )


def test_the_codes_of_pywin32_s_own_com_error():
    pywintypes = pytest.importorskip("pywintypes")
    error = pywintypes.com_error(
        DISP_E_EXCEPTION, "x", (0, None, None, None, 0, E_ACCESSDENIED), None
    )
    assert com_codes(error) == (DISP_E_EXCEPTION, E_ACCESSDENIED)
    stage1 = classify(SolveOutcome(error, "write"), None, cs4_inputs())
    assert stage1.failure_label == "over_specified"


@pytest.mark.parametrize(
    "error",
    [
        None,
        RuntimeError("no hresult"),
        ComError(True),  # a bool is not an HRESULT
        ComError("-2147467259"),
        SessionTimeout("timeout"),
        "not an exception",
    ],
)
def test_what_is_not_a_com_error(error):
    assert com_codes(error) is None
    assert not is_com_error(error)


def test_an_outcome_names_the_step_of_its_error():
    assert SolveOutcome().step is None
    assert SolveOutcome(ComError(E_FAIL), "solve").step == "solve"
    with pytest.raises(GateError, match="there is no error"):
        SolveOutcome(None, "solve")
    with pytest.raises(GateError, match="one of write, solve, read"):
        SolveOutcome(ComError(E_FAIL))
    with pytest.raises(GateError, match="one of write, solve, read"):
        SolveOutcome(ComError(E_FAIL), "release")
    with pytest.raises(GateError, match="must be an exception"):
        SolveOutcome("E_FAIL", "solve")


# -- the checks whose test the documents fix -----------------------------------------------


@pytest.mark.parametrize(
    ("value", "sentinel"),
    [
        (-32767, True),
        (-32767.0, True),
        (SENTINEL, True),
        (-32766.9, False),
        (-32767.1, False),
        (0.0, False),
        (True, False),
        ("-32767", False),
        (None, False),
        (float("nan"), False),
    ],
)
def test_the_sentinel(value, sentinel):
    assert is_sentinel(value) is sentinel


def test_the_recycle_states():
    assert [recycle_state(code) for code in range(4)] == [
        "Unconverged",
        "Converged",
        "Ignored",
        "MaxIterations",
    ]
    assert RECYCLE_STATES[CONVERGED] == "Converged"
    assert recycle_state(1.0) == "code 1.0"
    assert recycle_state(7) == "code 7"
    assert recycle_state(True) == "code True"


@pytest.mark.parametrize(
    ("flow", "none"),
    [
        (0.0, True),
        (-0.0, True),
        (104.87, False),
        # a trace is a flow: HYSYS writes 3.5e-29 kgmole/h (constraints_outlet_brief.md)
        (3.5e-29, False),
    ],
)
def test_no_product_is_a_flow_of_exactly_zero(flow, none):
    assert no_product(flow) is none


# -- the inputs ----------------------------------------------------------------------------


def test_the_cs4_inputs_from_json_lists():
    inputs = cs4_inputs()
    assert inputs.feeds == ("Toluene", "Hydrogen")
    assert inputs.columns[0].products == (
        "Drum Gas",
        "Benzene Product",
        "Column Bottoms",
    )
    assert inputs.recycles[1].outlet == "Column Bottoms RCY"
    assert inputs.pin.value == 0.995
    assert isinstance(inputs.extra_reads[0], Read)
    with pytest.raises(ValidationError):
        inputs.feeds = ("Toluene",)  # frozen


@pytest.mark.parametrize(
    ("changes", "problem"),
    [
        ({"products": ["Benzene", "Toluene"]}, "cannot be both a feed and a product"),
        (
            {
                "recycles": [
                    {"name": "RCY-1", "inlet": "Separator Gas", "outlet": "S16"}
                ]
            },
            "not a tear stream",
        ),
        (
            {"product": {"stream": "Benzene Product", "component": "Benzene"}},
            "not among",
        ),
        ({"product": {"stream": "Benzene", "component": "Xylene"}}, "component order"),
        (
            {"pin": {"stream": "Benzene", "component": "Xylene", "value": 0.995}},
            "component order",
        ),
        ({"molecular_weights": {"Toluene": 92.141}}, "no molecular weight for"),
        (
            {"molecular_weights": {**CS4_MW, "Xylene": 106.17}},
            "which the component order does not name",
        ),
        ({"molecular_weights": {**CS4_MW, "Hydrogen": 0}}, "above 0"),
        (
            {"pin": {"stream": "Benzene", "component": "Benzene", "value": 1.0}},
            "strictly between 0 and 1",
        ),
        ({"feeds": []}, "at least one"),
        ({"feeds": ["Toluene", "Toluene"]}, "more than once"),
        (
            {
                "columns": [
                    {"name": "T-101", "feeds": [], "products": ["Benzene Product"]}
                ]
            },
            "at least one",
        ),
        (
            {
                "recycles": [
                    {
                        "name": "RCY-1",
                        "inlet": "Separator Gas",
                        "outlet": "Separator Gas",
                    }
                ]
            },
            "inlet and outlet are both",
        ),
        (
            {
                "recycles": [
                    {"name": "RCY-1", "inlet": "Separator Gas", "outlet": "A"},
                    {"name": "RCY-1", "inlet": "Column Bottoms", "outlet": "B"},
                ]
            },
            "recycle names RCY-1 more than once",
        ),
        (
            {"component_order": ["Toluene", "Hydrogen", "Methane"]},
            "molecular weights for",
        ),
        ({"surplus": 1}, "Extra inputs are not permitted"),
        ({"feeds": [" "]}, "must not be blank"),
        # an order taken from a set depends on the hash seed (the vectors are indexed
        # by it), and a generator's is spent: only a list or a tuple
        ({"component_order": set(CS4_ORDER)}, "must be a list or a tuple"),
        ({"component_order": frozenset(CS4_ORDER)}, "must be a list or a tuple"),
        ({"component_order": (c for c in CS4_ORDER)}, "must be a list or a tuple"),
        ({"feeds": {"Toluene", "Hydrogen"}}, "must be a list or a tuple"),
        # a stream has one destination and one source
        (
            {
                "recycles": [
                    {"name": "RCY-1", "inlet": "Separator Gas", "outlet": "A"},
                    {"name": "RCY-2", "inlet": "Separator Gas", "outlet": "B"},
                ]
            },
            "Separator Gas is the inlet of more than one recycle",
        ),
        (
            {
                "recycles": [
                    {"name": "RCY-1", "inlet": "A", "outlet": "Separator Gas RCY"},
                    {"name": "RCY-2", "inlet": "B", "outlet": "Separator Gas RCY"},
                ]
            },
            "Separator Gas RCY is the outlet of more than one recycle",
        ),
    ],
)
def test_inputs_that_the_gate_refuses(changes, problem):
    with pytest.raises(ValidationError, match=problem):
        cs4_inputs(**changes)


def test_two_recycles_in_series_are_accepted():
    # one recycle's outlet may be another's inlet
    inputs = cs4_inputs(
        recycles=[
            {"name": "RCY-1", "inlet": "Separator Gas", "outlet": "Mid"},
            {"name": "RCY-2", "inlet": "Mid", "outlet": "Separator Gas RCY"},
        ]
    )
    assert [r.outlet for r in inputs.recycles] == ["Mid", "Separator Gas RCY"]


def test_inputs_without_a_pin_columns_or_recycles():
    inputs = cs5_inputs()
    assert inputs.pin is None
    assert inputs.recycles == ()


# -- the live reader ---------------------------------------------------------------------------


def test_the_live_reader_reads_a_realvariable_in_the_read_s_unit():
    case = cs4_case()
    reader = live_reader(case.lookup, CS4_ORDER)
    read = Read(object="stream", name="Benzene Product", member="Temperature", unit="C")
    assert reader(read) == BENZENE_PRODUCT_T_C
    assert case.stream("Benzene Product").Temperature.asked == ["C"]
    duty = Read(object="energy_stream", name="Q-H-101", member="HeatFlow", unit="kW")
    assert reader(duty) == ORACLE["duties_kW"]["Q-H-101"]


def test_the_live_reader_converts_component_flows_from_kgmole_per_s():
    case = cs4_case()
    reader = live_reader(case.lookup, CS4_ORDER)
    per_h = Read(
        object="stream",
        name="Heated Feed",
        member="ComponentMolarFlowValue",
        unit="kgmole/h",
        components=("Hydrogen", "Benzene"),
    )
    values = reader(per_h)
    assert list(values) == ["Hydrogen", "Benzene"]
    assert values["Hydrogen"] == pytest.approx(HEATED_FEED_FLOWS["Hydrogen"], rel=1e-14)
    # the closed table holds kgmole/h only (point 6): the member's own kgmole/s is
    # refused too
    per_s = per_h.model_copy(update={"unit": "kgmole/s"})
    with pytest.raises(GateError, match="read in kgmole/h, not 'kgmole/s'"):
        reader(per_s)


def test_the_live_reader_reads_a_ratio_term_in_its_member_s_own_unit():
    case = cs4_case()
    reader = live_reader(case.lookup, CS4_ORDER)
    term = RatioTerm(
        object="stream",
        name="Heated Feed",
        member="ComponentMolarFlowValue",
        components=("Toluene", "Benzene"),
    )
    values = reader(term)
    assert values["Toluene"] == pytest.approx(HEATED_FEED_FLOWS["Toluene"] / 3600)
    # the ratio, read live, is the catalogue's 4.840 of schemas section 3
    constraint = parsed({"h2_ratio": H2_RATIO})["h2_ratio"]
    assert round(constraint.ratio(reader), 3) == 4.840


def test_the_live_reader_reads_fractions_and_a_scalar_value_member():
    case = cs4_case()
    case.add("operation", "H-101", FakeOperation(DutyValue=7497.39))
    reader = live_reader(case.lookup, CS4_ORDER)
    fraction = Read(
        object="stream",
        name="Benzene",
        member="ComponentMolarFractionValue",
        unit="mol fraction",
        components=("Benzene",),
    )
    assert reader(fraction)["Benzene"] == pytest.approx(0.9949998955856204, rel=1e-12)
    duty = Read(object="operation", name="H-101", member="DutyValue", unit="kW")
    assert reader(duty) == 7497.39


def test_the_live_reader_returns_an_unknown_read_as_the_sentinel_unconverted():
    case = cs4_case()
    make_unknown(case, "Benzene")
    case.add("operation", "H-101", FakeOperation(DutyValue=SENTINEL))
    reader = live_reader(case.lookup, CS4_ORDER)
    stream = case.stream("Benzene")
    flow = Read(object="stream", name="Benzene", member="MolarFlow", unit="kgmole/h")
    assert reader(flow) == SENTINEL
    assert stream.MolarFlow.asked == []  # IsKnown False: GetValue is not called
    flows = Read(
        object="stream",
        name="Benzene",
        member="ComponentMolarFlowValue",
        unit="kgmole/h",
        components=("Benzene", "Methane"),
    )
    assert reader(flows) == {"Benzene": SENTINEL, "Methane": SENTINEL}
    assert stream.vector_reads == []  # MolarFlow unknown: the vector is not read
    duty = Read(object="operation", name="H-101", member="DutyValue", unit="kW")
    assert reader(duty) == SENTINEL


def test_a_sentinel_entry_of_a_vector_is_not_converted():
    case = cs4_case()
    stream = case.stream("Heated Feed")
    flows = dict(stream.flows)
    stream.set(flows)
    stream.flows["Benzene"] = SENTINEL * 3600  # reads -32767 in kgmole/s
    reader = live_reader(case.lookup, CS4_ORDER)
    read = Read(
        object="stream",
        name="Heated Feed",
        member="ComponentMolarFlowValue",
        unit="kgmole/h",
        components=("Hydrogen", "Benzene"),
    )
    assert reader(read) == {"Hydrogen": SENTINEL, "Benzene": SENTINEL}


def test_a_realvariable_that_reads_the_sentinel_while_known_is_unknown():
    case = cs4_case()
    case.stream("Benzene Product").Temperature = FakeVariable({"C": SENTINEL})
    reader = live_reader(case.lookup, CS4_ORDER)
    read = Read(object="stream", name="Benzene Product", member="Temperature", unit="C")
    assert reader(read) == SENTINEL


def test_a_value_that_is_not_finite_counts_as_unknown():
    case = cs4_case()
    case.stream("Benzene Product").Temperature = FakeVariable({"C": float("nan")})
    reader = live_reader(case.lookup, CS4_ORDER)
    read = Read(object="stream", name="Benzene Product", member="Temperature", unit="C")
    assert reader(read) == SENTINEL


@pytest.mark.parametrize(
    ("read", "problem"),
    [
        (
            Read(
                object="operation",
                name="R-101 Bed 1",
                member="TubeLengthValue",
                unit="m",
            ),
            "no conversion is known for TubeLengthValue",
        ),
        (
            Read(
                object="stream",
                name="Heated Feed",
                member="ComponentMolarFlowValue",
                unit="lbmole/h",
                components=("Hydrogen",),
            ),
            "read in kgmole/h, not 'lbmole/h'",
        ),
        (
            Read(
                object="stream",
                name="Heated Feed",
                member="ComponentMolarFlowValue",
                unit="kgmole/h",
            ),
            "names its components",
        ),
        (
            Read(
                object="stream",
                name="Heated Feed",
                member="MolarFlow",
                unit="kgmole/h",
                components=("Hydrogen",),
            ),
            "reads a \\*Value vector",
        ),
        (
            Read(
                object="stream",
                name="Heated Feed",
                member="ComponentMolarFlowValue",
                unit="kgmole/h",
                components=("Xylene",),
            ),
            "Xylene not in the component order",
        ),
        (
            Read(
                object="operation",
                name="H-101",
                member="DutyValue",
                unit="kW",
                components=("Toluene",),
            ),
            "not indexed by component",
        ),
    ],
)
def test_the_live_reader_refuses_what_its_table_does_not_hold(read, problem):
    case = cs4_case()
    case.add("operation", "R-101 Bed 1", FakeOperation(TubeLengthValue=7.18))
    case.add("operation", "H-101", FakeOperation(DutyValue=7497.39))
    with pytest.raises(GateError, match=problem):
        live_reader(case.lookup, CS4_ORDER)(read)


def test_the_live_reader_refuses_a_vector_of_the_wrong_length():
    case = cs4_case()
    reader = live_reader(case.lookup, ("Toluene", "Hydrogen", "Methane"))
    read = Read(
        object="stream",
        name="Heated Feed",
        member="ComponentMolarFlowValue",
        unit="kgmole/h",
        components=("Hydrogen",),
    )
    with pytest.raises(GateError, match="has 4 entries, the component order 3"):
        reader(read)


def test_the_live_reader_refuses_a_read_that_is_not_a_number():
    case = cs4_case()
    case.stream("Benzene Product").Temperature = FakeVariable({"C": None})
    read = Read(object="stream", name="Benzene Product", member="Temperature", unit="C")
    with pytest.raises(GateError, match="the read is not a number"):
        live_reader(case.lookup, CS4_ORDER)(read)


@pytest.mark.parametrize("order", [(), ("Toluene", "Toluene"), ("Toluene", " ")])
def test_the_live_reader_refuses_a_bad_component_order(order):
    with pytest.raises(GateError, match="names each component once"):
        live_reader(cs4_case().lookup, order)


@pytest.mark.parametrize(
    "order", [set(CS4_ORDER), frozenset(CS4_ORDER), "TolueneHydrogen", None]
)
def test_the_live_reader_refuses_an_order_that_is_not_a_list_or_tuple(order):
    with pytest.raises(GateError, match="is a list or a tuple"):
        live_reader(cs4_case().lookup, order)


def test_a_vector_read_tests_its_stream_s_flow_whatever_its_object_word():
    # point 5: a vector is known when its stream's MolarFlow.IsKnown reads True; here
    # the vector holds numbers, but the stream is not solved
    case = cs4_case()
    stream = case.stream("Benzene")
    stream.MolarFlow = FakeVariable({"kgmole/h": 105.4}, known=False)
    case.add("material_stream", "Benzene", stream)
    reader = live_reader(case.lookup, CS4_ORDER)
    for word in ("stream", "material_stream"):
        read = Read(
            object=word,
            name="Benzene",
            member="ComponentMolarFractionValue",
            unit="mol fraction",
            components=("Benzene",),
        )
        assert reader(read) == {"Benzene": SENTINEL}
    assert stream.vector_reads == []


def test_a_vector_read_on_an_object_without_a_molar_flow_is_refused():
    case = cs4_case()
    case.add(
        "operation", "R-101 Bed 1", FakeOperation(ComponentMolarFlowValue=(0.0,) * 4)
    )
    read = Read(
        object="operation",
        name="R-101 Bed 1",
        member="ComponentMolarFlowValue",
        unit="kgmole/h",
        components=("Benzene",),
    )
    with pytest.raises(GateError, match="read on a material stream"):
        live_reader(case.lookup, CS4_ORDER)(read)


def test_a_com_error_passes_through_the_live_reader():
    case = cs4_case()
    read = Read(object="stream", name="Benzene Product", member="Temperature", unit="K")
    with pytest.raises(ComError):
        live_reader(case.lookup, CS4_ORDER)(read)  # the fake holds no K


def test_a_member_the_object_lacks_raises_as_pywin32_does():
    case = cs4_case()
    read = Read(object="stream", name="Benzene", member="MassFlow", unit="kg/h")
    with pytest.raises(AttributeError):
        live_reader(case.lookup, CS4_ORDER)(read)


# -- the snapshot -----------------------------------------------------------------------------


def test_the_snapshot_of_the_oracle():
    case = cs4_case()
    snapshot = read_snapshot(case.lookup, case.Solver, cs4_inputs())
    assert snapshot.solver.is_solving is False
    assert snapshot.solver.columns_solving == {"T-101": False}
    assert snapshot.columns["T-101"].converged is True
    assert snapshot.columns["T-101"].degrees_of_freedom == 0
    assert snapshot.recycles == {"RCY-1": 1, "RCY-2": 1}
    assert all(row.known for row in snapshot.reads)
    # every stream test once: Drum Gas is a column product and a product of the
    # flowsheet, Column Bottoms a column product and a recycle's inlet
    keys = [(r.object, r.name, r.member, r.unit, r.components) for r in snapshot.reads]
    assert len(keys) == len(set(keys))
    molar = [r.name for r in snapshot.reads if r.member == "MolarFlow"]
    assert molar.count("Drum Gas") == molar.count("Column Bottoms") == 1
    assert "V-101 Vent" in molar  # a product (and the added outlet's extra read)
    duties = {r.name: r.value for r in snapshot.reads if r.member == "HeatFlow"}
    assert duties == ORACLE["duties_kW"]
    pin = snapshot.find(
        Read(
            object="stream",
            name="Benzene",
            member="ComponentMolarFractionValue",
            unit="mol fraction",
            components=("Benzene",),
        )
    )
    assert pin.to_json() == {
        "object": "stream",
        "name": "Benzene",
        "member": "ComponentMolarFractionValue",
        "unit": "mol fraction",
        "components": ["Benzene"],
        "known": True,
        "value": {"Benzene": pytest.approx(0.9949998955856204, rel=1e-12)},
    }


def test_the_snapshot_is_a_json_object_that_round_trips():
    case = cs4_point_case()
    reads = [h for c in parsed(CS4_ENTRIES).values() for h in c.reads()]
    make_unknown(case, "Flash Gas")
    snapshot = read_snapshot(case.lookup, case.Solver, cs4_inputs(), reads)
    data = snapshot.to_json()
    assert list(data) == ["solver", "columns", "recycles", "reads"]
    text = json.dumps(data, allow_nan=False)
    again = Snapshot.from_json(json.loads(text))
    assert again == snapshot
    assert again.to_json() == data
    unknown = [row for row in data["reads"] if not row["known"]]
    assert {row["name"] for row in unknown} == {"Flash Gas"}
    assert all(row["value"] is None for row in unknown)
    ratio = [row for row in data["reads"] if "unit" not in row]
    assert len(ratio) == 2  # the two terms of h2_ratio


@pytest.mark.parametrize(
    ("row", "problem"),
    [
        (
            {
                "object": "stream",
                "name": "S",
                "member": "MolarFlow",
                "unit": "kgmole/h",
                "known": False,
                "value": 1.0,
            },
            "an unknown read has no value",
        ),
        (
            {
                "object": "stream",
                "name": "S",
                "member": "MolarFlow",
                "unit": "kgmole/h",
                "known": True,
            },
            "holds a number",
        ),
        (
            {
                "object": "stream",
                "name": "S",
                "member": "ComponentMolarFlowValue",
                "unit": "kgmole/h",
                "components": ["A", "B"],
                "known": True,
                "value": {"A": 2.0},
            },
            "one value for each named component and no other",
        ),
        (
            {
                "object": "stream",
                "name": "S",
                "member": "ComponentMolarFlowValue",
                "unit": "kgmole/h",
                "components": ["A"],
                "known": True,
                "value": {"A": 2.0, "B": 1.0},
            },
            "one value for each named component and no other",
        ),
        (
            {
                "object": "stream",
                "name": "S",
                "member": "ComponentMolarFlowValue",
                "unit": "kgmole/h",
                "components": ["A", "A"],
                "known": True,
                "value": {"A": 2.0},
            },
            "names A more than once",
        ),
        (
            {
                "object": "stream",
                "name": "S",
                "member": "ComponentMolarFlowValue",
                "unit": "kgmole/h",
                "components": [],
                "known": True,
                "value": {},
            },
            "must name at least one",
        ),
        (
            {
                "object": "stream",
                "name": "S",
                "member": "ComponentMolarFlowValue",
                "known": True,
                "value": 1.0,
            },
            "ratio term, which names components",
        ),
        (
            {
                "object": "stream",
                "name": "S",
                "member": "MolarFlow",
                "unit": "kgmole/h",
                "known": True,
                "value": float("nan"),
            },
            "finite number",
        ),
        (
            {
                "object": "stream",
                "name": "V-101 Vent",
                "member": "MolarFlow",
                "unit": "kgmole/h",
                "known": True,
                "value": SENTINEL,
            },
            "cannot hold -32767",
        ),
        (
            {
                "object": "stream",
                "name": "S",
                "member": "ComponentMolarFlowValue",
                "unit": "kgmole/h",
                "components": ["A", "B"],
                "known": True,
                "value": {"A": 1.0, "B": SENTINEL},
            },
            "cannot hold -32767",
        ),
    ],
)
def test_a_snapshot_row_must_be_consistent(row, problem):
    with pytest.raises(ValidationError, match=problem):
        ReadRow.model_validate(row)


def test_a_known_sentinel_cannot_enter_a_snapshot_through_json():
    # a JSON snapshot that says an unsolved vent is known would pass stage 1 and give a
    # slack of about +32767 kgmole/h (constraints_outlet_brief.md, point 7)
    case = cs4_case()
    data = read_snapshot(case.lookup, case.Solver, cs4_inputs()).to_json()
    for row in data["reads"]:
        if row["name"] == "V-101 Vent" and row["member"] == "MolarFlow":
            row["value"] = SENTINEL
    with pytest.raises(ValidationError, match="cannot hold -32767"):
        Snapshot.from_json(data)


def test_a_value_object_is_read_in_its_components_order_whatever_its_member_order():
    # RFC 8259: a JSON object's members have no order
    row = ReadRow.model_validate(
        {
            "object": "stream",
            "name": "S",
            "member": "ComponentMolarFlowValue",
            "unit": "kgmole/h",
            "components": ["A", "B"],
            "known": True,
            "value": {"B": 1.0, "A": 2.0},
        }
    )
    assert list(row.value) == ["A", "B"]
    assert row.value == {"A": 2.0, "B": 1.0}


def test_the_snapshot_survives_a_key_sorted_serialization():
    case = cs4_point_case()
    reads = [h for c in parsed(CS4_ENTRIES).values() for h in c.reads()]
    snapshot = read_snapshot(case.lookup, case.Solver, cs4_inputs(), reads)
    text = json.dumps(snapshot.to_json(), sort_keys=True)
    again = Snapshot.from_json(json.loads(text))
    assert again == snapshot
    assert again.to_json() == snapshot.to_json()


def test_a_snapshot_holds_one_row_per_read():
    row = {
        "object": "stream",
        "name": "S",
        "member": "MolarFlow",
        "unit": "kgmole/h",
        "known": True,
        "value": 1.0,
    }
    data = {"solver": {"is_solving": False}, "reads": [row, {**row, "value": 2.0}]}
    with pytest.raises(ValidationError, match="more than one row"):
        Snapshot.from_json(data)


@pytest.mark.parametrize(
    "columns_solving",
    [{}, {"T-999": False}, {"T-101": False, "T-999": False}, None],
)
def test_a_snapshot_names_each_column_s_solving_status(columns_solving):
    # a SolvingStatus that was not read is not False (point 9's solver_idle)
    case = cs4_case()
    case.objects[("column_flowsheet", "T-101")].SolvingStatus = True
    data = read_snapshot(case.lookup, case.Solver, cs4_inputs()).to_json()
    if columns_solving is None:
        del data["solver"]["columns_solving"]
    else:
        data["solver"]["columns_solving"] = columns_solving
    with pytest.raises(ValidationError, match="must name the same columns"):
        Snapshot.from_json(data)


def test_stage_1_refuses_a_snapshot_without_a_column_s_solving_status():
    # the model's own check bypassed (model_construct): the classifier refuses too
    case = cs4_case()
    inputs = cs4_inputs()
    snapshot = read_snapshot(case.lookup, case.Solver, inputs)
    stripped = snapshot.model_copy(
        update={
            "solver": SolverState.model_construct(is_solving=False, columns_solving={})
        }
    )
    with pytest.raises(GateError, match="column 'T-101': not in the snapshot"):
        classify(SolveOutcome(), stripped, inputs)


def test_the_snapshot_reader_serves_only_known_reads_it_holds():
    case = cs4_case()
    make_unknown(case, "Flash Gas")
    snapshot = read_snapshot(case.lookup, case.Solver, cs4_inputs())
    reader = snapshot.reader()
    flow = Read(object="stream", name="Benzene", member="MolarFlow", unit="kgmole/h")
    assert reader(flow) == pytest.approx(ORACLE["streams"]["Benzene"]["F_kgmole_h"])
    with pytest.raises(GateError, match="unknown in the snapshot"):
        reader(
            Read(object="stream", name="Flash Gas", member="MolarFlow", unit="kgmole/h")
        )
    with pytest.raises(GateError, match="holds no such read"):
        reader(
            Read(object="stream", name="Toluene Feed", member="Temperature", unit="C")
        )


def test_read_snapshot_refuses_what_is_not_a_read():
    case = cs4_case()
    with pytest.raises(GateError, match="constraints.Read or RatioTerm"):
        read_snapshot(case.lookup, case.Solver, cs4_inputs(), [{"name": "Benzene"}])
    with pytest.raises(GateError, match="inputs must be GateInputs"):
        read_snapshot(case.lookup, case.Solver, CS4_INPUTS)


def test_the_snapshot_refuses_a_flag_or_a_count_that_cannot_be_one():
    case = cs4_case()
    case.objects[("column_flowsheet", "T-101")].CfsConverged = "yes"
    with pytest.raises(GateError, match="expected a COM boolean"):
        read_snapshot(case.lookup, case.Solver, cs4_inputs())
    case = cs4_case()
    case.objects[("column_flowsheet", "T-101")].DegreesOfFreedom = 0.5
    with pytest.raises(GateError, match="expected a whole number"):
        read_snapshot(case.lookup, case.Solver, cs4_inputs())
    case = cs4_case()
    case.objects[("column_flowsheet", "T-101")].DegreesOfFreedom = 0.0
    assert (
        read_snapshot(case.lookup, case.Solver, cs4_inputs())
        .columns["T-101"]
        .degrees_of_freedom
        == 0
    )


def test_the_snapshot_uses_only_verified_members():
    # reads the registry: adding entries cannot break this test
    registry = load_registry()
    assert registry.check(SNAPSHOT_MEMBERS) == []
    table = [
        ("material_stream", "ComponentMolarFlowValue", "get"),
        ("material_stream", "ComponentMolarFractionValue", "get"),
        ("heater", "DutyValue", "get"),
    ]
    assert {member for _, member, _ in table} == set(VALUE_MEMBERS)
    assert registry.check(table) == []


# -- stage 1: a healthy case passes ------------------------------------------------------------


def test_the_oracle_passes_stage_1():
    stage1 = judge(cs4_case())
    assert stage1.ok and stage1.status == "ok" and stage1.failure_label is None
    hidden = stage1.hidden
    assert list(hidden) == list(HIDDEN_KEYS)
    assert hidden["solver_idle"] is True
    assert hidden["sentinels"] == 0 and hidden["unknown"] == []
    assert hidden["columns"] == {"T-101": True}
    assert hidden["degrees_of_freedom"] == {"T-101": 0}
    assert hidden["recycles"] == {"RCY-1": "Converged", "RCY-2": "Converged"}
    assert hidden["purity_spec_met"] is True
    assert hidden["product_flow_kgmole_h"] == pytest.approx(104.87, abs=0.01)
    assert hidden["over_specified"] is False
    assert hidden["com_error"] is None and hidden["timeout"] is False


def test_the_oracle_s_balance_after_the_recycles():
    # The brief's desk calculation: the raw balance is open by 5.58e-5, the two
    # recycles' mismatches explain all but 2.07e-7 (RCY-2 +0.87 kg/h, RCY-1 -0.27 kg/h).
    stage1 = judge(cs4_case())
    assert stage1.hidden["balance_rel_error"] == pytest.approx(2.07e-7, rel=0.01)
    assert stage1.hidden["balance_rel_error"] < BALANCE_REL_TOL / 400

    def mass(name):
        flows = ORACLE["streams"][name]["flows_kgmole_h"]
        return sum(CS4_MW[c] * f for c, f in flows.items())

    feeds = mass("Toluene") + mass("Hydrogen")
    products = sum(mass(s) for s in CS4_INPUTS["products"])
    assert (products - feeds) / feeds == pytest.approx(5.58e-5, rel=0.01)
    assert mass("Column Bottoms RCY") - mass("Column Bottoms") == pytest.approx(
        0.8745, abs=1e-3
    )
    assert mass("Separator Gas RCY") - mass("Separator Gas") == pytest.approx(
        -0.2723, abs=1e-3
    )


def test_cs5_passes_stage_1_with_no_purity_test():
    stage1 = judge(cs5_case(), cs5_inputs())
    assert stage1.ok
    assert stage1.hidden["purity_spec_met"] is None  # no pin, no test
    assert stage1.hidden["recycles"] == {}
    # no recycle, two reactions that change the mole count: the mass balance closes
    assert stage1.hidden["balance_rel_error"] < 1e-12
    assert stage1.hidden["product_flow_kgmole_h"] == pytest.approx(49.11)


def test_cs5_s_molar_balance_would_be_open():
    # why the balance is in mass: the drawn point's moles are not kept
    def moles(name):
        return CS5_STREAMS[name]["F_kgmole_h"]

    feeds = sum(moles(s) for s in CS5_INPUTS["feeds"])
    products = sum(moles(s) for s in CS5_INPUTS["products"])
    assert (products - feeds) / feeds == pytest.approx(4.29e-2, rel=0.01)


# -- stage 1: each of the nine labels ---------------------------------------------------------


def _timeout_outcome(case):
    return SolveOutcome(
        SessionTimeout("no answer within 60 s: PID 35576 killed"), "solve"
    )


def scenario_timeout(case):
    return _timeout_outcome(case), None


def scenario_still_solving(case):
    case.Solver.IsSolving = True
    return SolveOutcome(), "snapshot"


def scenario_com_error(case):
    return SolveOutcome(hysys_error(E_FAIL), "solve"), None


def scenario_refused_write(case):
    return SolveOutcome(hysys_error(E_ACCESSDENIED), "write"), None


def scenario_negative_dof(case):
    column = case.objects[("column_flowsheet", "T-101")]
    column.DegreesOfFreedom = -1
    column.CfsConverged = False
    make_unknown(case, *PURITY_FAIL_UNKNOWN)
    return SolveOutcome(), "snapshot"


def scenario_purity_0_99999(case):
    # probe 11's first failed point: T-101 failed, 4 streams unknown, RCY-2 unconverged
    case.objects[("column_flowsheet", "T-101")].CfsConverged = False
    make_unknown(case, *PURITY_FAIL_UNKNOWN)
    case.objects[("recycle", "RCY-2")].RecycleConvergence = 0
    return SolveOutcome(), "snapshot"


def scenario_tube_length_0(case):
    # probe 11's second failed point: 13 streams unknown, T-101 and both recycles
    # unconverged; the cause is the reactor, which has no flag of its own
    case.objects[("column_flowsheet", "T-101")].CfsConverged = False
    make_unknown(case, *TUBE_LENGTH_0_UNKNOWN)
    for name in ("RCY-1", "RCY-2"):
        case.objects[("recycle", name)].RecycleConvergence = 0
    return SolveOutcome(), "snapshot"


def scenario_max_iterations(case):
    case.objects[("recycle", "RCY-1")].RecycleConvergence = 3
    return SolveOutcome(), "snapshot"


def scenario_stale_product(case):
    # a unit that did not re-solve leaves its product 1 % off: the balance is open
    stream = case.stream("Benzene")
    stream.set({c: f * 1.01 for c, f in stream.flows.items()})
    return SolveOutcome(), "snapshot"


def scenario_purity_off(case):
    stream = case.stream("Benzene")
    stream.set(stream.flows, fractions={"Benzene": 0.990, "Methane": 0.008})
    return SolveOutcome(), "snapshot"


def scenario_no_product(case):
    # the product stream is solved and empty; its benzene leaves with the column's vent
    product = case.stream("Benzene")
    vent = case.stream("Drum Gas")
    vent.set({c: vent.flows[c] + product.flows[c] for c in CS4_ORDER})
    product.set({}, fractions=dict(product.fractions))
    return SolveOutcome(), "snapshot"


SCENARIOS = {
    "timeout": [scenario_timeout, scenario_still_solving],
    "com_error": [scenario_com_error],
    "over_specified": [scenario_refused_write, scenario_negative_dof],
    "column_unconverged": [scenario_purity_0_99999],
    "sentinel": [scenario_tube_length_0],
    "recycle_unconverged": [scenario_max_iterations],
    "balance": [scenario_stale_product],
    "spec_not_met": [scenario_purity_off],
    "no_product": [scenario_no_product],
}


def run_scenario(scenario, inputs=None):
    case = cs4_case()
    inputs = inputs if inputs is not None else cs4_inputs()
    outcome, read = scenario(case)
    snapshot = read_snapshot(case.lookup, case.Solver, inputs) if read else None
    return classify(outcome, snapshot, inputs)


def test_every_label_has_a_scenario():
    assert set(SCENARIOS) == set(FAILURE_LABELS)


@pytest.mark.parametrize(
    ("label", "scenario"),
    [(label, s) for label, scenarios in SCENARIOS.items() for s in scenarios],
    ids=lambda v: v if isinstance(v, str) else v.__name__,
)
def test_each_label_is_produced(label, scenario):
    stage1 = run_scenario(scenario)
    assert stage1.status == "failed"
    assert stage1.failure_label == label
    record = gate_record(stage1)
    assert json.loads(json.dumps(record, allow_nan=False)) == record


def test_a_timeout_needs_no_snapshot():
    stage1 = run_scenario(scenario_timeout)
    hidden = stage1.hidden
    assert hidden["timeout"] is True
    assert hidden["solver_idle"] is None and hidden["sentinels"] is None
    assert hidden["columns"] == {"T-101": None}
    assert hidden["recycles"] == {"RCY-1": None, "RCY-2": None}
    assert hidden["over_specified"] is None


def test_a_solver_that_is_still_solving_gives_timeout():
    stage1 = run_scenario(scenario_still_solving)
    assert stage1.hidden["solver_idle"] is False
    assert stage1.hidden["timeout"] is False  # no SessionTimeout was raised
    case = cs4_case()
    case.objects[("column_flowsheet", "T-101")].SolvingStatus = True
    stage1 = judge(case)
    assert stage1.failure_label == "timeout"
    assert stage1.hidden["solver_idle"] is False


def test_a_com_error_is_recorded_with_its_codes_and_step():
    stage1 = run_scenario(scenario_com_error)
    assert stage1.hidden["com_error"] == {
        "hresult": DISP_E_EXCEPTION,
        "scode": E_FAIL,
        "message": str(hysys_error(E_FAIL)),
        "step": "solve",
    }
    assert stage1.hidden["over_specified"] is None


def test_e_accessdenied_is_over_specified_only_when_a_write_raised_it():
    inputs = cs4_inputs()
    for error in (hysys_error(E_ACCESSDENIED), ComError(E_ACCESSDENIED)):
        stage1 = classify(SolveOutcome(error, "write"), None, inputs)
        assert stage1.failure_label == "over_specified"
        assert stage1.hidden["over_specified"] is True
        for step in ("read", "solve"):
            stage1 = classify(SolveOutcome(error, step), None, inputs)
            assert stage1.failure_label == "com_error"
    # another code from a write is a COM error
    stage1 = classify(SolveOutcome(hysys_error(E_FAIL), "write"), None, inputs)
    assert stage1.failure_label == "com_error"


def test_a_negative_degree_of_freedom_is_over_specified():
    stage1 = run_scenario(scenario_negative_dof)
    assert stage1.hidden["degrees_of_freedom"] == {"T-101": -1}
    assert stage1.hidden["over_specified"] is True
    assert stage1.hidden["columns"] == {"T-101": False}


def test_probe_11_s_failed_column():
    stage1 = run_scenario(scenario_purity_0_99999)
    hidden = stage1.hidden
    assert hidden["columns"] == {"T-101": False}
    assert hidden["recycles"]["RCY-2"] == "Unconverged"
    unknown = {item["name"] for item in hidden["unknown"]}
    assert unknown == set(PURITY_FAIL_UNKNOWN)
    assert hidden["sentinels"] == len(hidden["unknown"])
    assert hidden["balance_rel_error"] is None  # unknown streams: no balance
    assert hidden["purity_spec_met"] is None
    assert hidden["product_flow_kgmole_h"] is None


def test_a_column_converged_with_an_unknown_product_has_not_converged():
    # P12: right after a resize CfsConverged reads True while a product reads unknown
    case = cs4_case()
    make_unknown(case, "Benzene Product")
    stage1 = judge(case)
    assert stage1.failure_label == "column_unconverged"
    assert stage1.hidden["columns"] == {"T-101": False}


def test_a_column_with_an_unknown_feed_is_a_victim():
    stage1 = run_scenario(scenario_tube_length_0)
    assert stage1.failure_label == "sentinel"
    assert stage1.hidden["columns"] == {"T-101": False}
    assert stage1.hidden["recycles"] == {"RCY-1": "Unconverged", "RCY-2": "Unconverged"}
    # the gate lists what it reads: the reactor's own product is not among its reads,
    # so its unknown downstream streams show the failure
    names = {item["name"] for item in stage1.hidden["unknown"]}
    assert names == set(TUBE_LENGTH_0_UNKNOWN) & gate_streams(cs4_inputs())
    assert names == {
        "Separator Gas",
        "Flash Gas",
        "Column Feed",
        "S16",
        "Drum Gas",
        "Benzene Product",
        "Column Bottoms",
        "Benzene",
    }


def gate_streams(inputs: GateInputs) -> set[str]:
    """The material streams the snapshot reads for these inputs."""
    names = {s for c in inputs.columns for s in (*c.feeds, *c.products)}
    names |= {*inputs.feeds, *inputs.products}
    names |= {s for r in inputs.recycles for s in (r.inlet, r.outlet)}
    if inputs.pin is not None:
        names.add(inputs.pin.stream)
    names |= {r.name for r in inputs.extra_reads if r.object == "stream"}
    return names


@pytest.mark.parametrize(
    "unknown",
    [
        ("energy_stream", "Q-E-102"),  # a duty
        ("stream", "V-101 Vent"),  # a product, so not the extra-read path
        ("stream", "Toluene"),  # a feed
    ],
)
def test_an_unknown_duty_feed_or_product_is_a_sentinel(unknown):
    case = cs4_case()
    kind, name = unknown
    obj = case.objects[(kind, name)]
    if kind == "energy_stream":
        obj.HeatFlow = FakeVariable({"kW": 0.0}, known=False)
    else:
        obj.set(obj.flows, known=False)
    stage1 = judge(case)
    assert stage1.failure_label == "sentinel"
    assert {item["name"] for item in stage1.hidden["unknown"]} == {name}


@pytest.mark.parametrize(
    ("code", "state"), [(0, "Unconverged"), (2, "Ignored"), (3, "MaxIterations")]
)
def test_a_recycle_that_is_not_converged(code, state):
    case = cs4_case()
    case.objects[("recycle", "RCY-1")].RecycleConvergence = code
    stage1 = judge(case)
    assert stage1.failure_label == "recycle_unconverged"
    assert stage1.hidden["recycles"]["RCY-1"] == state
    # the tear mismatch is judged by the recycle, not by the balance
    assert stage1.hidden["balance_rel_error"] < BALANCE_REL_TOL


def test_a_forgotten_product_opens_the_balance():
    # Flash Gas carries 5.7e-3 of the feed
    inputs = cs4_inputs(products=["Benzene", "S16", "Drum Gas", "V-101 Vent"])
    stage1 = judge(cs4_case(), inputs)
    assert stage1.failure_label == "balance"
    assert stage1.hidden["balance_rel_error"] == pytest.approx(5.67e-3, rel=0.01)


def test_the_balance_threshold():
    # toluene fed beyond what the flowsheet accounts for: 0.9e-4 of the feed passes,
    # 1.1e-4 fails (less the oracle's own 2.07e-7, which has the opposite sign)
    feed_mass = sum(
        CS4_MW[c] * ORACLE["streams"][s]["flows_kgmole_h"][c]
        for s in ("Toluene", "Hydrogen")
        for c in CS4_ORDER
    )
    for extra, label in ((0.9e-4, None), (1.1e-4, "balance")):
        case = cs4_case()
        feed = case.stream("Toluene")
        added = extra * feed_mass / CS4_MW["Toluene"]
        feed.set({**feed.flows, "Toluene": feed.flows["Toluene"] + added})
        stage1 = judge(case)
        assert stage1.failure_label == label
        assert stage1.hidden["balance_rel_error"] == pytest.approx(extra, rel=0.01)


def test_a_feed_of_no_mass_opens_the_balance():
    case = cs4_case()
    for name in ("Toluene", "Hydrogen"):
        case.stream(name).set({})
    stage1 = judge(case)
    assert stage1.failure_label == "balance"
    assert stage1.hidden["balance_rel_error"] is None


@pytest.mark.parametrize(
    ("fraction", "met"),
    [(0.995, True), (0.99505, True), (0.99495, True), (0.99488, False), (0.996, False)],
)
def test_the_pinned_purity_within_1e_4(fraction, met):
    case = cs4_case()
    stream = case.stream("Benzene")
    stream.set(stream.flows, fractions={"Benzene": fraction})
    stage1 = judge(case)
    assert stage1.hidden["purity_spec_met"] is met
    assert stage1.failure_label == (None if met else "spec_not_met")


def test_no_product_on_a_solved_empty_product():
    stage1 = run_scenario(scenario_no_product)
    assert stage1.hidden["product_flow_kgmole_h"] == 0.0
    assert stage1.hidden["purity_spec_met"] is True
    assert stage1.hidden["balance_rel_error"] < BALANCE_REL_TOL


def test_a_trace_of_product_is_a_product():
    case = cs4_case()
    product = case.stream("Benzene")
    vent = case.stream("Drum Gas")
    vent.set({c: vent.flows[c] + product.flows[c] for c in CS4_ORDER})
    product.set({"Benzene": 3.5e-29}, fractions=dict(product.fractions))
    assert judge(case).failure_label is None


# -- stage 1: the precedence ----------------------------------------------------------------------


def _combine(*scenarios):
    def combined(case):
        outcome, read = SolveOutcome(), "snapshot"
        for scenario in scenarios:
            this_outcome, this_read = scenario(case)
            if this_outcome.error is not None:
                outcome = this_outcome
            read = read and this_read
        return outcome, read

    return combined


@pytest.mark.parametrize(
    ("scenarios", "label"),
    [
        (
            (scenario_still_solving, scenario_negative_dof, scenario_stale_product),
            "timeout",
        ),
        ((scenario_negative_dof, scenario_max_iterations), "over_specified"),
        ((scenario_purity_0_99999, scenario_max_iterations), "column_unconverged"),
        ((scenario_tube_length_0, scenario_max_iterations), "sentinel"),
        ((scenario_max_iterations, scenario_stale_product), "recycle_unconverged"),
        ((scenario_stale_product, scenario_purity_off), "balance"),
        ((scenario_purity_off, scenario_no_product), "spec_not_met"),
    ],
    ids=lambda v: v if isinstance(v, str) else "+".join(s.__name__[9:] for s in v),
)
def test_the_label_precedence(scenarios, label):
    stage1 = run_scenario(_combine(*scenarios))
    assert stage1.failure_label == label


def test_every_flag_stays_in_hidden():
    stage1 = run_scenario(
        _combine(scenario_max_iterations, scenario_stale_product, scenario_purity_off)
    )
    hidden = stage1.hidden
    assert stage1.failure_label == "recycle_unconverged"
    assert hidden["recycles"]["RCY-1"] == "MaxIterations"
    assert hidden["balance_rel_error"] > BALANCE_REL_TOL
    assert hidden["purity_spec_met"] is False


def test_an_error_outranks_the_lower_flags_of_a_snapshot_given_with_it():
    case = cs4_case()
    scenario_purity_0_99999(case)
    inputs = cs4_inputs()
    snapshot = read_snapshot(case.lookup, case.Solver, inputs)
    stage1 = classify(SolveOutcome(hysys_error(E_FAIL), "write"), snapshot, inputs)
    assert stage1.failure_label == "com_error"
    assert stage1.hidden["columns"] == {"T-101": False}
    assert stage1.hidden["over_specified"] is False


@pytest.mark.parametrize(
    "error",
    [
        RuntimeError("a bug, not a solve outcome"),
        SessionError("the own process still runs: the error exit (A9b)"),
        RestartLimit("3 consecutive restarts with no completed solve"),
        KeyError("Benzene"),
    ],
)
def test_an_error_that_is_no_solve_outcome_is_raised_again(error):
    with pytest.raises(type(error)) as raised:
        classify(SolveOutcome(error, "solve"), None, cs4_inputs())
    assert raised.value is error


def test_stage_1_needs_a_snapshot_after_a_solve_that_raised_nothing():
    with pytest.raises(GateError, match="judged on a read snapshot"):
        classify(SolveOutcome(), None, cs4_inputs())
    with pytest.raises(GateError, match="judged on a read snapshot"):
        classify(None, None, cs4_inputs())


def test_stage_1_refuses_a_snapshot_of_other_inputs():
    case = cs4_case()
    snapshot = read_snapshot(case.lookup, case.Solver, cs4_inputs())
    other = cs4_inputs(
        products=["Benzene", "S16", "Flash Gas", "Drum Gas", "Drum Liquid"]
    )
    with pytest.raises(GateError, match="not in the snapshot"):
        classify(SolveOutcome(), snapshot, other)


def test_stage_1_refuses_inputs_of_the_wrong_kind():
    with pytest.raises(GateError, match="inputs must be GateInputs"):
        classify(SolveOutcome(), None, CS4_INPUTS)
    with pytest.raises(GateError, match="outcome must be a SolveOutcome"):
        classify(hysys_error(E_FAIL), None, cs4_inputs())
    with pytest.raises(GateError, match="snapshot must be a Snapshot"):
        classify(SolveOutcome(), {"solver": {}}, cs4_inputs())


# -- stage 2 -----------------------------------------------------------------------------------


def test_stage_2_on_the_probe_11_oracle():
    slacks = measure(parsed(CS4_ENTRIES), oracle_reader())
    assert list(slacks.signed) == list(CS4_ENTRIES)
    assert list(slacks.scaled) == list(CS4_ENTRIES)
    assert slacks.errors == {}
    ratio = HEATED_FEED_FLOWS["Hydrogen"] / (
        HEATED_FEED_FLOWS["Toluene"] + HEATED_FEED_FLOWS["Benzene"]
    )
    expected = {
        # (signed, scaled); units: K, K, mol/mol, K, kgmole/h, kW
        "reactor_bed1_T_max": (0.0, 0.0),
        "reactor_bed2_T_max": (
            655 - REACTOR_EFFLUENT_T_C,
            (655 - REACTOR_EFFLUENT_T_C) / 10,
        ),
        "h2_ratio": (ratio - 5, (ratio - 5) / 5),
        "condenser_utility": (
            BENZENE_PRODUCT_T_C - 40,
            (BENZENE_PRODUCT_T_C - 40) / 10,
        ),
        "outlet_V-101_vapour": (V101_TAU, 1.0),
        "duty_H-101": (8400.0, 1.0),
    }
    for entry_id, (signed, scaled) in expected.items():
        assert slacks.signed[entry_id] == pytest.approx(signed, rel=1e-12, abs=1e-12)
        assert slacks.scaled[entry_id] == pytest.approx(scaled, rel=1e-12, abs=1e-12)
    # the numbers of schemas section 3: 4.840 against 5, and the condenser's 40 K
    assert round(slacks.signed["h2_ratio"], 3) == -0.160
    assert round(slacks.scaled["h2_ratio"], 3) == -0.032
    assert slacks.signed["condenser_utility"] == pytest.approx(40.0, abs=1e-4)
    assert slacks.scaled["condenser_utility"] == pytest.approx(4.0, abs=1e-5)
    assert not is_met(slacks.signed["h2_ratio"])
    assert slacks.scaled["outlet_V-101_vapour"] == 1.0


def test_stage_2_reads_each_entry_once_in_the_order_of_the_mapping():
    constraints = parsed(CS4_ENTRIES)
    reader = oracle_reader()
    measure(constraints, reader)
    assert reader.asked == [h for c in constraints.values() for h in c.reads()]


@pytest.mark.parametrize(
    ("exit_T_C", "signed"),
    [(645.0, 10.0), (655.0, 0.0), (660.0, -5.0)],
)
def test_stage_2_on_the_bed_limits(exit_T_C, signed):
    reader = oracle_reader(**{"R-101 Bed 1 Outlet|Temperature": exit_T_C})
    slacks = measure(parsed({"reactor_bed1_T_max": REACTOR_BED1_T_MAX}), reader)
    assert slacks.signed["reactor_bed1_T_max"] == signed
    assert slacks.scaled["reactor_bed1_T_max"] == signed / 10


@pytest.mark.parametrize(
    ("fraction", "signed"),
    [(0.27, 0.27 - 0.2606), (0.2606, 0.0), (0.25, 0.25 - 0.2606)],
)
def test_stage_2_on_cs5_s_purity_min(fraction, signed):
    reader = DictReader(
        {
            ("Absorbed product from absorber", "ComponentMolarFractionValue"): {
                "Formaldehyde": fraction
            }
        }
    )
    slacks = measure(parsed({"purity_min": PURITY_MIN_CS5}), reader)
    assert slacks.signed["purity_min"] == pytest.approx(signed)
    assert slacks.scaled["purity_min"] == pytest.approx(signed / 0.7394)


@pytest.mark.parametrize(
    ("flow_in_tolerances", "scaled"), [(3.0, -2.0), (1000.0, -999.0)]
)
def test_a_completion_outlet_with_flow_gives_a_negative_slack(
    flow_in_tolerances, scaled
):
    # W16.1: a measurable violation, a negative slack; stage 2 gives no label.
    reader = oracle_reader(**{"V-101 Vent|MolarFlow": flow_in_tolerances * V101_TAU})
    slacks = measure(parsed({"outlet_V-101_vapour": OUTLET_V101}), reader)
    assert slacks.signed["outlet_V-101_vapour"] < 0
    assert slacks.scaled["outlet_V-101_vapour"] == pytest.approx(scaled)


@pytest.mark.parametrize(("duty_kW", "signed"), [(8400.0, 8400.0), (-840.0, -840.0)])
def test_stage_2_on_a_duty_sign(duty_kW, signed):
    reader = oracle_reader(**{"Q-H-101|HeatFlow": duty_kW})
    slacks = measure(parsed({"duty_H-101": H101_DUTY_SIGN}), reader)
    assert slacks.signed["duty_H-101"] == signed
    assert slacks.scaled["duty_H-101"] == signed / 8400


def test_stage_2_of_no_entry_is_empty():
    slacks = measure({}, DictReader({}))
    assert slacks == Slacks(signed={}, scaled={}, errors={})


def test_stage_2_refuses_an_entry_that_is_not_parsed():
    raw = {k: H2_RATIO[k] for k in CONSTRAINT_FIELDS}
    with pytest.raises(GateError, match="h2_ratio: not a parsed constraint"):
        measure({"h2_ratio": raw}, oracle_reader())


@pytest.mark.parametrize("entry_id", ["", "  ", 7, None])
def test_stage_2_refuses_an_entry_id_that_is_not_a_name(entry_id):
    with pytest.raises(GateError, match="an entry id must be a non-blank string"):
        measure({entry_id: parsed({"h2_ratio": H2_RATIO})["h2_ratio"]}, oracle_reader())


def test_stage_2_refuses_a_list_of_entries():
    with pytest.raises(GateError, match="a mapping from entry id"):
        measure(list(parsed(CS4_ENTRIES).values()), oracle_reader())


def test_a_slack_that_cannot_be_computed_is_null_with_its_problems():
    # A ratio denominator of 0: no slack is invented, and nothing is raised.
    flows = {"Toluene": 0.0, "Hydrogen": 735.0, "Methane": 318.5, "Benzene": 0.0}
    reader = oracle_reader(**{"Heated Feed|ComponentMolarFlowValue": flows})
    slacks = measure(parsed({"h2_ratio": H2_RATIO, **parsed_outlet()}), reader)
    assert slacks.signed["h2_ratio"] is None and slacks.scaled["h2_ratio"] is None
    assert len(slacks.errors["h2_ratio"]) == 1
    assert "denominator" in slacks.errors["h2_ratio"][0]
    assert slacks.signed["outlet_V-101_vapour"] == pytest.approx(V101_TAU)
    assert "outlet_V-101_vapour" not in slacks.errors


def parsed_outlet() -> dict[str, dict[str, Any]]:
    return {"outlet_V-101_vapour": OUTLET_V101}


def test_stage_2_leaves_its_entries_unchanged():
    constraints = parsed(CS4_ENTRIES)
    before = copy.deepcopy({k: c.as_entry() for k, c in constraints.items()})
    measure(constraints, oracle_reader())
    assert {k: c.as_entry() for k, c in constraints.items()} == before


# -- the record ----------------------------------------------------------------------------------

# the example of MANIFEST_SCHEMAS.md section 6 (2026-11-27), whose keys the record keeps
SCHEMA_EXAMPLE_KEYS = {
    "status",
    "failure_label",
    "hidden",
    "slacks",
    "plausibility_flags",
}
SCHEMA_EXAMPLE_HIDDEN_KEYS = {
    "solver_idle",
    "sentinels",
    "columns",
    "recycles",
    "balance_rel_error",
    "purity_spec_met",
    "com_error",
    "timeout",
}


def test_the_record_keeps_the_schemas_keys_and_adds_the_approved_ones():
    assert SCHEMA_EXAMPLE_KEYS <= set(RECORD_KEYS)
    assert set(RECORD_KEYS) - SCHEMA_EXAMPLE_KEYS == {"scaled_slacks", "slack_errors"}
    assert SCHEMA_EXAMPLE_HIDDEN_KEYS <= set(HIDDEN_KEYS)
    assert set(HIDDEN_KEYS) - SCHEMA_EXAMPLE_HIDDEN_KEYS == {
        "unknown",
        "degrees_of_freedom",
        "product_flow_kgmole_h",
        "over_specified",
    }


def test_the_base_case_record_applies_stage_1_only():
    case = cs4_case()
    record = run_gate(lookup=case.lookup, solver=case.Solver, inputs=cs4_inputs())
    assert tuple(record) == RECORD_KEYS
    assert tuple(record["hidden"]) == HIDDEN_KEYS
    assert record["status"] == "ok" and record["failure_label"] is None
    assert record["slacks"] is None
    assert record["scaled_slacks"] is None
    assert record["slack_errors"] is None
    assert record["plausibility_flags"] == []


def test_the_record_of_an_evaluated_point():
    # at the solved feed (s = 1): run_gate's default stage-2 reader does not scale;
    # the feed scaling of plan section 7.1 is E1's (test_stage_2_over_a_reader_that_...)
    case = cs4_point_case()
    record = run_gate(
        lookup=case.lookup,
        solver=case.Solver,
        inputs=cs4_inputs(),
        constraints=parsed(CS4_ENTRIES),
    )
    assert record["status"] == "ok"
    slacks, scaled = record["slacks"], record["scaled_slacks"]
    assert list(slacks) == list(CS4_ENTRIES) == list(scaled)
    # one key per entry, a number each: no nesting by unit as in the example's
    # duty_sign, whose two slacks belong to two entries (schemas section 6)
    assert all(isinstance(v, float) for v in (*slacks.values(), *scaled.values()))
    assert round(slacks["h2_ratio"], 3) == -0.160
    assert round(scaled["h2_ratio"], 3) == -0.032
    assert slacks["condenser_utility"] == pytest.approx(40.0, abs=1e-4)
    assert slacks["reactor_bed2_T_max"] == pytest.approx(655 - REACTOR_EFFLUENT_T_C)
    assert slacks["outlet_V-101_vapour"] == pytest.approx(V101_TAU)
    assert scaled["outlet_V-101_vapour"] == 1.0
    assert slacks["duty_H-101"] == pytest.approx(ORACLE["duties_kW"]["Q-H-101"])
    assert record["slack_errors"] == {}
    # a measurable violation (h2_ratio below 5) is a negative slack, not a label
    assert record["failure_label"] is None


def test_an_unsolved_outlet_is_a_sentinel_not_a_large_slack():
    # constraints_outlet_brief.md, point 7: otherwise -32767 would read as a slack of
    # about +32767 kgmole/h
    case = cs4_point_case()
    make_unknown(case, "V-101 Vent")
    record = run_gate(
        lookup=case.lookup,
        solver=case.Solver,
        inputs=cs4_inputs(extra_reads=[]),
        constraints=parsed(CS4_ENTRIES),
    )
    assert record["failure_label"] == "sentinel"
    assert record["slacks"] is None
    assert record["hidden"]["unknown"] == [
        {"object": "stream", "name": "V-101 Vent", "member": "MolarFlow"},
        {"object": "stream", "name": "V-101 Vent", "member": "ComponentMolarFlowValue"},
    ]


def test_every_read_of_a_slack_is_covered_by_stage_1():
    case = cs4_point_case()
    case.stream("R-101 Bed 1 Outlet").set({}, known=False)  # read by no other test
    record = run_gate(
        lookup=case.lookup,
        solver=case.Solver,
        inputs=cs4_inputs(),
        constraints=parsed(CS4_ENTRIES),
    )
    assert record["failure_label"] == "sentinel"
    assert record["hidden"]["unknown"] == [
        {"object": "stream", "name": "R-101 Bed 1 Outlet", "member": "Temperature"}
    ]


def test_cs5_s_purity_min_is_a_negative_slack_without_a_label():
    case = cs5_case()
    record = run_gate(
        lookup=case.lookup,
        solver=case.Solver,
        inputs=cs5_inputs(),
        constraints=parsed({"purity_min": PURITY_MIN_CS5}),
    )
    assert record["status"] == "ok" and record["failure_label"] is None
    assert record["hidden"]["purity_spec_met"] is None
    x = 49.11 / CS5_STREAMS["Absorbed product from absorber"]["F_kgmole_h"]
    assert record["slacks"]["purity_min"] == pytest.approx(x - 0.2606)
    assert record["scaled_slacks"]["purity_min"] == pytest.approx((x - 0.2606) / 0.7394)


def test_a_failed_point_has_no_slacks():
    case = cs4_point_case()
    scenario_max_iterations(case)
    record = run_gate(
        lookup=case.lookup,
        solver=case.Solver,
        inputs=cs4_inputs(),
        constraints=parsed(CS4_ENTRIES),
    )
    assert record["status"] == "failed"
    assert record["failure_label"] == "recycle_unconverged"
    assert record["slacks"] is None and record["slack_errors"] is None


def test_a_slack_that_cannot_be_computed_shows_in_the_record():
    case = cs4_point_case()
    heated = case.stream("Heated Feed")
    heated.set({**heated.flows, "Toluene": 0.0, "Benzene": 0.0})
    record = run_gate(
        lookup=case.lookup,
        solver=case.Solver,
        inputs=cs4_inputs(),
        constraints=parsed(CS4_ENTRIES),
    )
    assert record["status"] == "ok" and record["failure_label"] is None
    assert record["slacks"]["h2_ratio"] is None
    assert record["scaled_slacks"]["h2_ratio"] is None
    assert "denominator" in record["slack_errors"]["h2_ratio"][0]
    assert list(record["slack_errors"]) == ["h2_ratio"]


def test_a_com_error_while_reading_is_the_outcome_of_the_read():
    case = cs4_case()

    def lookup(kind, name):
        if (kind, name) == ("stream", "S16"):
            raise hysys_error(E_FAIL)
        return case.lookup(kind, name)

    record = run_gate(lookup=lookup, solver=case.Solver, inputs=cs4_inputs())
    assert record["failure_label"] == "com_error"
    assert record["hidden"]["com_error"]["step"] == "read"
    assert record["hidden"]["sentinels"] is None


def test_another_error_while_reading_passes_through():
    case = cs4_case()
    del case.objects[("stream", "S16")]
    with pytest.raises(LookupError, match="no stream named 'S16'"):
        run_gate(lookup=case.lookup, solver=case.Solver, inputs=cs4_inputs())


def test_the_gate_does_not_read_a_case_whose_solve_raised():
    case = cs4_case()
    record = run_gate(
        lookup=case.lookup,
        solver=case.Solver,
        inputs=cs4_inputs(),
        outcome=_timeout_outcome(case),
        constraints=parsed(CS4_ENTRIES),
    )
    assert case.asked == []
    assert record["failure_label"] == "timeout"
    assert record["slacks"] is None


def test_the_record_is_written_as_json(tmp_path):
    case = cs4_case()
    path = tmp_path / "gate_record.json"
    record = run_gate(
        lookup=case.lookup,
        solver=case.Solver,
        inputs=cs4_inputs(),
        outcome=SolveOutcome(hysys_error(E_FAIL), "solve"),
        path=path,
    )
    text = path.read_text(encoding="utf-8")
    assert text.endswith("\n")
    assert json.loads(text) == record
    assert "发生意外。" in text  # the localized HYSYS text, as UTF-8
    assert [p.name for p in tmp_path.iterdir()] == ["gate_record.json"]


def test_the_record_replaces_an_earlier_one(tmp_path):
    path = tmp_path / "gate_record.json"
    path.write_text("{}", encoding="utf-8")
    stage1 = run_scenario(scenario_max_iterations)
    write_gate_record(gate_record(stage1), path)
    assert json.loads(path.read_text(encoding="utf-8"))["failure_label"] == (
        "recycle_unconverged"
    )
    assert [p.name for p in tmp_path.iterdir()] == ["gate_record.json"]


def test_the_writer_refuses_what_is_not_a_record_or_has_no_folder(tmp_path):
    record = gate_record(run_scenario(scenario_max_iterations))
    with pytest.raises(GateError, match="is not a folder"):
        write_gate_record(record, tmp_path / "missing" / "gate_record.json")
    with pytest.raises(GateError, match="has the keys"):
        write_gate_record({"status": "ok"}, tmp_path / "gate_record.json")
    assert list(tmp_path.iterdir()) == []


def test_the_record_refuses_slacks_after_a_failure():
    stage1 = run_scenario(scenario_max_iterations)
    with pytest.raises(GateError, match="does not run after a stage-1 failure"):
        gate_record(stage1, Slacks(signed={}, scaled={}))


def test_the_records_of_every_label_are_json():
    for scenarios in SCENARIOS.values():
        for scenario in scenarios:
            record = gate_record(run_scenario(scenario))
            assert tuple(record) == RECORD_KEYS
            assert tuple(record["hidden"]) == HIDDEN_KEYS
            assert record["failure_label"] in FAILURE_LABELS
            json.dumps(record, allow_nan=False)


# -- cases added after the independent review of 2026-11-27 -----------------------------
#
# The review (five lenses, each finding verified by a skeptic) found these cases
# untested or wrongly handled; the gate was fixed where it was wrong.

# -- the gate's own read: a timeout is the read's outcome (point 8) ----------------------


def deadline_like():
    """A stand-in of HysysSession.deadline after its alarm has acted: the pending call
    fails with the kill's COM error, and the block ends in SessionTimeout raised from
    it (session.py, ``deadline``). It starts nothing and kills nothing."""

    @contextlib.contextmanager
    def guard():
        try:
            yield
        except Exception as error:
            raise SessionTimeout("no answer within 60 s: PID 35576 killed") from error

    return guard


def lookup_raising(case: FakeCase, error: BaseException, at=("stream", "S16")):
    def lookup(kind, name):
        if (kind, name) == at:
            raise error
        return case.lookup(kind, name)

    return lookup


def test_a_timeout_while_the_gate_reads_gives_timeout_and_one_record(tmp_path):
    # the deadline wraps the read inside run_gate: the kill's RPC failure becomes the
    # deadline's SessionTimeout there, and the record says timeout, not com_error
    case = cs4_point_case()
    path = tmp_path / "gate_record.json"
    record = run_gate(
        lookup=lookup_raising(case, ComError(RPC_S_CALL_FAILED, "RPC failed")),
        solver=case.Solver,
        inputs=cs4_inputs(),
        constraints=parsed(CS4_ENTRIES),
        path=path,
        read_guard=deadline_like(),
    )
    assert record["failure_label"] == "timeout"
    assert record["hidden"]["timeout"] is True
    assert record["hidden"]["com_error"] is None
    assert record["slacks"] is None and record["hidden"]["sentinels"] is None
    assert json.loads(path.read_text(encoding="utf-8")) == record


def test_a_session_timeout_raised_by_a_read_is_the_read_s_outcome():
    case = cs4_case()
    timeout = SessionTimeout("no answer within 60 s: PID 35576 killed")
    record = run_gate(
        lookup=lookup_raising(case, timeout), solver=case.Solver, inputs=cs4_inputs()
    )
    assert record["failure_label"] == "timeout"
    assert record["hidden"]["timeout"] is True


@pytest.mark.parametrize(
    "error",
    [
        RestartLimit("3 consecutive restarts with no completed solve"),
        SessionError("the own process still runs: the error exit (A9b)"),
    ],
)
def test_the_run_s_error_exit_passes_through_the_gate_s_read(error):
    case = cs4_case()
    with pytest.raises(type(error)) as raised:
        run_gate(
            lookup=lookup_raising(case, error), solver=case.Solver, inputs=cs4_inputs()
        )
    assert raised.value is error


def test_the_read_guard_wraps_the_read_only():
    entered: list[str] = []

    @contextlib.contextmanager
    def guard():
        entered.append("in")
        yield
        entered.append("out")

    case = cs4_case()
    record = run_gate(
        lookup=case.lookup, solver=case.Solver, inputs=cs4_inputs(), read_guard=guard
    )
    assert record["status"] == "ok" and entered == ["in", "out"]
    entered.clear()
    run_gate(
        lookup=case.lookup,
        solver=case.Solver,
        inputs=cs4_inputs(),
        outcome=_timeout_outcome(case),
        read_guard=guard,
    )
    assert entered == []  # a solve that raised is not read


# -- stage 2 over a reader that scales the feed (plan section 7.1; E1's, M2) ---------------


def test_stage_2_over_a_reader_that_scales_the_feed():
    # Illustrative: E1 fixes at M2 which reads scale and the basis of tau and of a
    # duty's scale; this wrapper scales the extensive reads by s = 1.52 (the ledger
    # example's scale_factor) and leaves tau at the reference feed.
    s = 1.52
    extensive = {"MolarFlow", "HeatFlow", "DutyValue", "ComponentMolarFlowValue"}

    def scaled(snapshot):
        reader = snapshot.reader()

        def read(handle):
            value = reader(handle)
            if handle.member not in extensive or isinstance(handle, RatioTerm):
                return value
            if isinstance(value, dict):
                return {c: v * s for c, v in value.items()}
            return value * s

        return read

    case = cs4_point_case()
    case.stream("V-101 Vent").set({"Toluene": 0.8 * V101_TAU})
    s16 = case.stream("S16")
    s16.set({**s16.flows, "Toluene": s16.flows["Toluene"] - 0.8 * V101_TAU})
    common = {
        "lookup": case.lookup,
        "solver": case.Solver,
        "inputs": cs4_inputs(),
        "constraints": parsed(CS4_ENTRIES),
    }
    at_reference = run_gate(**common)
    at_target = run_gate(**common, stage2_reader=scaled)
    assert at_reference["slacks"]["outlet_V-101_vapour"] == pytest.approx(
        0.2 * V101_TAU
    )
    assert at_target["slacks"]["outlet_V-101_vapour"] == pytest.approx(
        -0.216 * V101_TAU
    )
    assert at_target["slacks"]["duty_H-101"] == pytest.approx(
        ORACLE["duties_kW"]["Q-H-101"] * s
    )
    for intensive in ("condenser_utility", "reactor_bed2_T_max", "h2_ratio"):
        assert at_target["slacks"][intensive] == pytest.approx(
            at_reference["slacks"][intensive]
        )
    assert at_target["failure_label"] is None  # a violation is a slack, not a label


# -- a scalar *Value member that reads the sentinel ----------------------------------------


def test_an_unknown_scalar_value_member_is_a_sentinel_in_the_snapshot():
    # H-101's duty term (b_invariant_term_form.md, H-101:heater:duty_positive) as an
    # extra read: DutyValue is a plain number with no IsKnown, so -32767 is unknown
    case = cs4_case()
    case.add("operation", "H-101 Feed Heater", FakeOperation(DutyValue=SENTINEL))
    duty = Read(
        object="operation", name="H-101 Feed Heater", member="DutyValue", unit="kW"
    )
    inputs = cs4_inputs(extra_reads=[duty.model_dump(exclude_none=True)])
    snapshot = read_snapshot(case.lookup, case.Solver, inputs)
    row = snapshot.find(duty)
    assert row.known is False and row.value is None
    stage1 = classify(SolveOutcome(), snapshot, inputs)
    assert stage1.failure_label == "sentinel"
    assert stage1.hidden["unknown"] == [
        {"object": "operation", "name": "H-101 Feed Heater", "member": "DutyValue"}
    ]


def test_a_duty_sign_on_an_unknown_duty_value_is_a_sentinel_not_a_slack():
    case = cs4_point_case()
    case.add("operation", "H-101 Feed Heater", FakeOperation(DutyValue=SENTINEL))
    entry = copy.deepcopy(H101_DUTY_SIGN)
    entry["read"] = {
        "object": "operation",
        "name": "H-101 Feed Heater",
        "member": "DutyValue",
        "unit": "kW",
    }
    record = run_gate(
        lookup=case.lookup,
        solver=case.Solver,
        inputs=cs4_inputs(),
        constraints=parsed({"duty_H-101": entry}),
    )
    assert record["failure_label"] == "sentinel"
    assert record["slacks"] is None


# -- the completion block's read terms, the extra reads of the base-case build --------------

# the reads of session B's cs4 invariant terms (b_invariant_term_form.md, section 5:
# the read, total, parts and the relative tolerance's "of"); brief point 5 has stage 1
# cover them at the base-case build
INVARIANT_READS: list[dict[str, str]] = [
    {
        "object": "operation",
        "name": "H-101 Feed Heater",
        "member": "DutyValue",
        "unit": "kW",
    },
    {"object": "operation", "name": "R-101 Bed 1", "member": "HeatFlow", "unit": "kW"},
    {"object": "operation", "name": "R-101 Bed 2", "member": "HeatFlow", "unit": "kW"},
    {
        "object": "stream",
        "name": "R-101 Bed 2 Inlet",
        "member": "MolarFlow",
        "unit": "kgmole/h",
    },
    {
        "object": "stream",
        "name": "R-101 Bed 1 Outlet",
        "member": "MolarFlow",
        "unit": "kgmole/h",
    },
    {
        "object": "stream",
        "name": "Quench Gas",
        "member": "MolarFlow",
        "unit": "kgmole/h",
    },
    {
        "object": "stream",
        "name": "V-101 Vent",
        "member": "MolarFlow",
        "unit": "kgmole/h",
    },
    {
        "object": "stream",
        "name": "Drum Liquid",
        "member": "MolarFlow",
        "unit": "kgmole/h",
    },
]


def two_bed_case() -> FakeCase:
    """The oracle with the objects the two-bed terms read. Their values are
    illustrative: no case of the two beds exists yet (facts file section 18)."""
    case = cs4_case()
    case.add(
        "operation",
        "H-101 Feed Heater",
        FakeOperation(DutyValue=ORACLE["duties_kW"]["Q-H-101"]),
    )
    for bed in ("R-101 Bed 1", "R-101 Bed 2"):
        # a PFR's HeatFlow is a RealVariable (probe 10 read op.HeatFlow.GetValue("kW"))
        case.add("operation", bed, FakeOperation(HeatFlow=FakeVariable({"kW": 0.0})))
    heated = ORACLE["streams"]["Heated Feed"]["flows_kgmole_h"]
    quench = ORACLE["streams"]["Quench Gas"]["flows_kgmole_h"]
    case.add("stream", "R-101 Bed 1 Outlet", FakeStream(heated, CS4_ORDER, T_C=655.0))
    mixed = {c: heated[c] + quench[c] for c in CS4_ORDER}
    case.add("stream", "R-101 Bed 2 Inlet", FakeStream(mixed, CS4_ORDER, T_C=642.4))
    return case


def test_the_completion_terms_reads_are_covered_at_the_base_case_build():
    case = two_bed_case()
    inputs = cs4_inputs(extra_reads=INVARIANT_READS)
    snapshot = read_snapshot(case.lookup, case.Solver, inputs)
    for read in INVARIANT_READS:
        row = snapshot.find(Read.model_validate(read))
        assert row is not None and row.known
    assert classify(SolveOutcome(), snapshot, inputs).failure_label is None


@pytest.mark.parametrize(
    "read", INVARIANT_READS, ids=lambda r: f"{r['name']}.{r['member']}"
)
def test_an_unknown_completion_term_read_is_a_sentinel(read):
    case = two_bed_case()
    obj = case.objects[(read["object"], read["name"])]
    if read["member"] == "DutyValue":
        obj.DutyValue = SENTINEL
    elif read["object"] == "operation":
        obj.HeatFlow = FakeVariable({"kW": 0.0}, known=False)
    else:
        obj.set(obj.flows, known=False)
    stage1 = judge(case, cs4_inputs(extra_reads=INVARIANT_READS))
    assert stage1.failure_label == "sentinel"
    assert {item["name"] for item in stage1.hidden["unknown"]} == {read["name"]}


# -- the feed rule on a column with two feeds (cs5's absorber) -------------------------------


@pytest.mark.parametrize(
    "unknown_feed", ["Cooled product to absorber", "Process water to absorber"]
)
def test_a_column_with_one_unknown_feed_of_two_is_a_victim(unknown_feed):
    case = cs5_case()
    case.objects[("column_flowsheet", "A-101")].CfsConverged = False
    make_unknown(
        case, unknown_feed, "Absorbed product from absorber", "Vapour from absorber"
    )
    stage1 = judge(case, cs5_inputs())
    assert stage1.failure_label == "sentinel"
    assert stage1.hidden["columns"] == {"A-101": False}
    assert unknown_feed in {item["name"] for item in stage1.hidden["unknown"]}


def test_a_two_feed_column_with_known_feeds_is_the_cause():
    # the shape of P12's first release: the absorber unconverged, its liquid product
    # unknown, both feeds solved
    case = cs5_case()
    case.objects[("column_flowsheet", "A-101")].CfsConverged = False
    make_unknown(case, "Absorbed product from absorber")
    stage1 = judge(case, cs5_inputs())
    assert stage1.failure_label == "column_unconverged"


# -- a completion outlet that carries flow, through the whole gate ---------------------------


@pytest.mark.parametrize("k", [3.0, 1000.0])
def test_a_completion_outlet_with_flow_is_a_negative_slack_and_no_label(k):
    # W16.1 and plan row D1.1: never a stage-1 label, at the base case or on a point.
    # The vent's toluene is taken from S16, so the boundary balance stays closed, as
    # in HYSYS, where the vent's flow comes out of the drum's own feed.
    case = cs4_point_case()
    case.stream("V-101 Vent").set({"Toluene": k * V101_TAU})
    s16 = case.stream("S16")
    s16.set({**s16.flows, "Toluene": s16.flows["Toluene"] - k * V101_TAU})
    record = run_gate(
        lookup=case.lookup,
        solver=case.Solver,
        inputs=cs4_inputs(),
        constraints=parsed(CS4_ENTRIES),
    )
    assert record["status"] == "ok" and record["failure_label"] is None
    assert record["slacks"]["outlet_V-101_vapour"] < 0
    assert record["scaled_slacks"]["outlet_V-101_vapour"] == pytest.approx(1 - k)
    base = run_gate(lookup=case.lookup, solver=case.Solver, inputs=cs4_inputs())
    assert base["status"] == "ok" and base["failure_label"] is None


# -- stage 2: a reader's own error reaches the caller ------------------------------------------


def _raising_reader(error: BaseException):
    def reader(handle):
        raise error

    return reader


@pytest.mark.parametrize(
    "error",
    [
        GateError("stream 'Heated Feed', member X: the snapshot holds no such read"),
        hysys_error(E_FAIL),
        SessionTimeout("a read outlasted its deadline"),
    ],
)
def test_a_reader_error_that_is_no_constraint_error_reaches_the_caller(error):
    # point 10 makes a null slack of a ConstraintError only; constraints.py: an error
    # the reader raises itself reaches the caller unchanged
    with pytest.raises(type(error)) as raised:
        measure(parsed({"h2_ratio": H2_RATIO}), _raising_reader(error))
    assert raised.value is error


def test_a_com_error_of_the_live_reader_reaches_the_caller_of_stage_2():
    case = cs4_case()
    lookup = lookup_raising(case, hysys_error(E_FAIL), at=("stream", "Benzene Product"))
    with pytest.raises(ComError):
        measure(
            parsed({"condenser_utility": CONDENSER_UTILITY}),
            live_reader(lookup, CS4_ORDER),
        )


# -- the purity tolerance: 1e-4, absolute ------------------------------------------------------


@pytest.mark.parametrize(
    ("pin", "fraction", "met"),
    [
        (0.995, 0.99509, True),
        (0.995, 0.99491, True),
        (0.995, 0.99511, False),
        (0.995, 0.99489, False),
        # absolute, not relative: 9e-5 from a pin of 0.5 is met, which a relative
        # 1e-4 x 0.5 would refuse
        (0.5, 0.50009, True),
        (0.5, 0.49991, True),
        (0.5, 0.50011, False),
    ],
)
def test_the_purity_tolerance_is_an_absolute_1e_4(pin, fraction, met):
    case = cs4_case()
    stream = case.stream("Benzene")
    stream.set(stream.flows, fractions={"Benzene": fraction})
    pinned = {"stream": "Benzene", "component": "Benzene", "value": pin}
    stage1 = judge(case, cs4_inputs(pin=pinned))
    assert stage1.hidden["purity_spec_met"] is met
    assert stage1.failure_label == (None if met else "spec_not_met")


# -- an empty plant (a default for Haochen's confirmation) -------------------------------------


def test_an_empty_plant_reads_balance_a_default_left_for_confirmation():
    # Nothing enters, leaves or is mismatched (0/0, which point 1 leaves undefined):
    # the code gives balance with a null error. d_gate_handback.md lists it for
    # Haochen, with the option of a closed balance, under which no_product decides.
    case = cs4_case()
    for obj in case.objects.values():
        if isinstance(obj, FakeStream):
            obj.set({}, fractions=dict(obj.fractions))
    stage1 = judge(case)
    assert stage1.failure_label == "balance"
    assert stage1.hidden["balance_rel_error"] is None
    assert stage1.hidden["product_flow_kgmole_h"] == 0.0


# -- cases added after the second review of 2026-11-27 (surviving mutants) ----------------


def test_a_guard_that_raises_after_the_read_drops_the_snapshot(tmp_path):
    # the deadline's late alarm: the read returned, the kill came after it
    @contextlib.contextmanager
    def late_alarm():
        yield
        raise SessionTimeout("no answer within 60 s: PID 35576 killed")

    case = cs4_point_case()
    path = tmp_path / "gate_record.json"
    record = run_gate(
        lookup=case.lookup,
        solver=case.Solver,
        inputs=cs4_inputs(),
        constraints=parsed(CS4_ENTRIES),
        path=path,
        read_guard=late_alarm,
    )
    assert record["failure_label"] == "timeout" and record["hidden"]["timeout"] is True
    hidden = record["hidden"]
    assert hidden["solver_idle"] is None and hidden["sentinels"] is None
    assert hidden["unknown"] is None and record["slacks"] is None
    assert json.loads(path.read_text(encoding="utf-8")) == record


def test_a_guard_that_cannot_end_its_process_ends_the_run(tmp_path):
    # SessionError after a kill that failed: the run's error exit (A9b), no record
    error = SessionError("the own process still runs after the kill")

    @contextlib.contextmanager
    def failed_kill():
        yield
        raise error

    case = cs4_case()
    with pytest.raises(SessionError) as raised:
        run_gate(
            lookup=case.lookup,
            solver=case.Solver,
            inputs=cs4_inputs(),
            path=tmp_path / "gate_record.json",
            read_guard=failed_kill,
        )
    assert raised.value is error
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    ("stream", "label"),
    [
        # P12's shape on cs4: T-101 reads converged, its bottoms (RCY-2's inlet) unknown
        ("Column Bottoms", "column_unconverged"),
        # a tear estimate unknown, nothing else
        ("Separator Gas RCY", "sentinel"),
    ],
)
def test_an_unknown_recycle_stream_alone_gives_its_label(stream, label):
    case = cs4_case()
    make_unknown(case, stream)
    stage1 = judge(case)
    assert stage1.failure_label == label
    assert stage1.hidden["balance_rel_error"] is None
    assert {item["name"] for item in stage1.hidden["unknown"]} == {stream}


def test_a_known_realvariable_at_the_sentinel_is_a_sentinel_through_the_gate():
    # point 5: IsKnown True and -32767 is unknown; live_reader returns -32767 either
    # way, so only the snapshot, whose rows carry "known", shows the rule
    case = cs4_point_case()
    case.stream("V-101 Vent").MolarFlow = FakeVariable({"kgmole/h": SENTINEL})
    record = run_gate(
        lookup=case.lookup,
        solver=case.Solver,
        inputs=cs4_inputs(),
        constraints=parsed(CS4_ENTRIES),
    )
    assert record["failure_label"] == "sentinel"
    assert record["hidden"]["unknown"] == [
        {"object": "stream", "name": "V-101 Vent", "member": "MolarFlow"}
    ]
    assert record["slacks"] is None


def test_a_refused_write_judged_with_a_snapshot_stays_over_specified():
    case = cs4_case()
    inputs = cs4_inputs()
    snapshot = read_snapshot(case.lookup, case.Solver, inputs)
    outcome = SolveOutcome(hysys_error(E_ACCESSDENIED), "write")
    stage1 = classify(outcome, snapshot, inputs)
    assert stage1.failure_label == "over_specified"
    assert stage1.hidden["over_specified"] is True
    assert stage1.hidden["degrees_of_freedom"] == {"T-101": 0}


def _still_solving(case):
    case.Solver.IsSolving = True


@pytest.mark.parametrize(
    ("edit", "label", "over_specified"),
    [(_still_solving, "timeout", False), (scenario_negative_dof, "com_error", True)],
    ids=["com_error+still_solving", "com_error+negative_dof"],
)
def test_a_com_error_with_a_snapshot_that_adds_a_label(edit, label, over_specified):
    # LABEL_PRECEDENCE across an error and a snapshot's flags: timeout outranks
    # com_error, which outranks over_specified
    case = cs4_case()
    edit(case)
    inputs = cs4_inputs()
    snapshot = read_snapshot(case.lookup, case.Solver, inputs)
    stage1 = classify(SolveOutcome(hysys_error(E_FAIL), "solve"), snapshot, inputs)
    assert stage1.failure_label == label
    assert stage1.hidden["over_specified"] is over_specified


@pytest.mark.parametrize(
    "scenario", [scenario_tube_length_0, scenario_no_product, scenario_max_iterations]
)
def test_the_stage_2_reader_is_not_built_on_a_failed_point(scenario):
    built = []

    def factory(snapshot):
        built.append(snapshot)
        return snapshot.reader()

    case = cs4_point_case()
    scenario(case)
    record = run_gate(
        lookup=case.lookup,
        solver=case.Solver,
        inputs=cs4_inputs(),
        constraints=parsed(CS4_ENTRIES),
        stage2_reader=factory,
    )
    assert record["status"] == "failed"
    assert built == []


def test_two_unknown_terms_of_one_member_count_once():
    # point 9: hidden.unknown lists (object, name, member); h2_ratio's two ratio terms
    # differ only by their components
    case = cs4_point_case()
    make_unknown(case, "Heated Feed")  # read only by h2_ratio's two terms
    record = run_gate(
        lookup=case.lookup,
        solver=case.Solver,
        inputs=cs4_inputs(),
        constraints=parsed(CS4_ENTRIES),
    )
    assert record["failure_label"] == "sentinel"
    assert record["hidden"]["unknown"] == [
        {"object": "stream", "name": "Heated Feed", "member": "ComponentMolarFlowValue"}
    ]
    assert record["hidden"]["sentinels"] == 1


def test_stage_1_refuses_a_snapshot_without_one_of_the_recycles():
    case = cs4_case()
    inputs = cs4_inputs()
    data = read_snapshot(case.lookup, case.Solver, inputs).to_json()
    del data["recycles"]["RCY-2"]
    with pytest.raises(GateError, match="recycle 'RCY-2': not in the snapshot"):
        classify(SolveOutcome(), Snapshot.from_json(data), inputs)


def test_a_vector_member_that_reads_a_number_is_refused():
    case = cs4_case()
    odd = FakeOperation(
        MolarFlow=FakeVariable({"kgmole/h": 1.0}), ComponentMolarFlowValue=0.5
    )
    case.add("stream", "Odd", odd)
    read = Read(
        object="stream",
        name="Odd",
        member="ComponentMolarFlowValue",
        unit="kgmole/h",
        components=("Benzene",),
    )
    with pytest.raises(GateError, match="did not read as a vector"):
        live_reader(case.lookup, CS4_ORDER)(read)


def test_a_value_object_naming_another_component_is_refused():
    row = {
        "object": "stream",
        "name": "S",
        "member": "ComponentMolarFlowValue",
        "unit": "kgmole/h",
        "components": ["A", "B"],
        "known": True,
        "value": {"A": 1.0, "C": 2.0},
    }
    with pytest.raises(ValidationError, match="one value for each named component"):
        ReadRow.model_validate(row)


@pytest.mark.parametrize(
    ("field", "model"),
    [("columns", Column), ("recycles", Recycle), ("extra_reads", Read)],
)
def test_the_tuple_fields_take_only_a_list_or_a_tuple(field, model):
    as_set = {model.model_validate(item) for item in CS4_INPUTS[field]}
    with pytest.raises(ValidationError, match="must be a list or a tuple"):
        cs4_inputs(**{field: as_set})
    with pytest.raises(ValidationError, match="must be a list or a tuple"):
        cs4_inputs(**{field: (item for item in copy.deepcopy(CS4_INPUTS[field]))})


def test_the_purity_boundary_itself_is_met():
    # |2e-4 - 1e-4| equals PURITY_PIN_TOL exactly in binary floating point
    assert abs(2e-4 - 1e-4) == PURITY_PIN_TOL
    case = cs4_case()
    stream = case.stream("Benzene")
    stream.set(stream.flows, fractions={"Benzene": 2e-4})
    pinned = {"stream": "Benzene", "component": "Benzene", "value": 1e-4}
    assert judge(case, cs4_inputs(pin=pinned)).hidden["purity_spec_met"] is True


def test_a_negative_trace_is_not_no_product():
    assert no_product(-3.5e-29) is False


def test_the_balance_error_is_relative_to_the_feeds():
    inputs = cs4_inputs(products=["Benzene", "S16", "Drum Gas", "V-101 Vent"])
    stage1 = judge(cs4_case(), inputs)

    def mass(name):
        flows = ORACLE["streams"][name]["flows_kgmole_h"]
        return math.fsum(CS4_MW[c] * flows[c] for c in CS4_ORDER)

    feeds = mass("Toluene") + mass("Hydrogen")
    products = math.fsum(mass(s) for s in inputs.products)
    mismatch = (mass("Separator Gas RCY") - mass("Separator Gas")) + (
        mass("Column Bottoms RCY") - mass("Column Bottoms")
    )
    expected = abs(products - feeds - mismatch) / feeds
    assert stage1.hidden["balance_rel_error"] == pytest.approx(expected, rel=1e-9)
    assert expected > BALANCE_REL_TOL


def test_each_row_answers_its_own_handle():
    case = cs4_point_case()
    reads = [h for c in parsed(CS4_ENTRIES).values() for h in c.reads()]
    snapshot = read_snapshot(case.lookup, case.Solver, cs4_inputs(), reads)
    for row in snapshot.reads:
        assert snapshot.find(row.handle()) is row


def test_a_failed_replace_leaves_no_temporary_file(tmp_path, monkeypatch):
    record = gate_record(judge(cs4_case()))

    def refuse(src, dst):
        raise PermissionError("the target is open in another process")

    monkeypatch.setattr(os, "replace", refuse)
    with pytest.raises(PermissionError):
        write_gate_record(record, tmp_path / "gate_record.json")
    assert list(tmp_path.iterdir()) == []
