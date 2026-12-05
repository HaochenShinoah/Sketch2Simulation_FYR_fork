"""The acceptance checker's judgement on stand-in readings (brief A-S1, intake, task 2;
ACCEPTANCE.md). No HYSYS; every name and number is made up."""

from __future__ import annotations

import contextlib
import copy
import dataclasses
import json
from pathlib import Path

import pytest

from sketch2sim.optim import acceptance as ac
from sketch2sim.optim import gate

from . import a_s1_helpers as h
from . import fake_hysys as fake
from .fake_hysys import no_real_hysys  # noqa: F401  (the autouse guard)

h.require_cost_engine()  # the checker's command imports the launcher (D3)

# -- one made-up flowsheet: pump, heater, mixer, a substituted reactor, a column, a Recycle --

OPERATIONS = {
    "Pump": {"type": "pumpop", "feeds": ["Feed"], "products": ["Pumped"], "energy": ["Q-pump"]},
    "Heater": {"type": "heaterop", "feeds": ["Pumped"], "products": ["Hot"], "energy": ["Q-heat"]},
    "Mixer": {"type": "mixerop", "feeds": ["Hot", "Back"], "products": ["Mixed"], "energy": []},
    "Bed": {"type": "pfreactorop", "feeds": ["Mixed"], "products": ["Out"], "energy": []},
    "Column": {"type": "distillation", "feeds": ["Out"], "products": ["Top", "Bottom"], "energy": ["Q-c", "Q-r"]},
    "RCY": {"type": "recycle", "feeds": ["Bottom"], "products": ["Back"], "energy": []},
}
D0 = {
    "handle_table": {
        "units": {
            "P-1": {"hysys_name": "Pump", "type": "pumpop"},
            "H-1": {"hysys_name": "Heater", "type": "heaterop"},
            "M-1": {"hysys_name": "Mixer", "type": "mixerop"},
            "R-1": {"substituted_by": "a member", "objects": [{"hysys_name": "Bed", "type": "pfreactorop"}]},
            "C-1": {"hysys_name": "Column", "type": "distillation"},
        },
        "streams": {"S-feed": {"hysys_name": "Feed"}, "S-top": {"hysys_name": "Top"}},
        "energy_streams": {},
    },
    "structure_operations": OPERATIONS,
    "columns": {
        "C-1": {
            "hysys_name": "Column",
            "specs": [
                {"name": "Top Fraction", "type": "clmcompfracspec", "component": ["Comp-A"], "draw": "Top"},
                {"name": "Ratio", "type": "clmrefluxratiospec", "component": [], "draw": None},
            ],
        }
    },
    "recycles": {"RCY": {"hysys_name": "RCY"}},
    "component_order": ["Comp-A", "Comp-B"],
}
VIEW = {"units_unit_view": [{"unit_id": u} for u in ("P-1", "H-1", "M-1", "R-1", "C-1")]}
ANSWERS = {"product": {"stream": "S-top", "component": "Comp-A", "purity": {"value": 0.95, "basis": "mole"}}}
BASIS = {"package": "Pkg", "required": ["Comp-A", "Comp-B"]}
WEIGHTS = {"Comp-A": 40.0, "Comp-B": 60.0}
CLAIM = {
    "columns": [{"name": "Column", "feeds": ["Out"], "products": ["Top", "Bottom"]}],
    "recycles": [{"name": "RCY", "inlet": "Bottom", "outlet": "Back"}],
    "feeds": ["Feed"],
    "products": ["Top"],
    "energy_streams": ["Q-pump", "Q-heat", "Q-c", "Q-r"],
    "product": {"stream": "Top", "component": "Comp-A"},
    "pin": {"stream": "Top", "component": "Comp-A", "value": 0.95},
    "component_order": ["Comp-A", "Comp-B"],
    "molecular_weights": WEIGHTS,
}
GATE_OK = {"status": "ok", "failure_label": None, "hidden": {"balance_rel_error": 1e-7}}


def stream(t, p, f):
    return {
        "Temperature": {"known": t is not None, "value": t},
        "Pressure": {"known": p is not None, "value": p},
        "MolarFlow": {"known": f is not None, "value": f},
    }


def good_reading() -> ac.Reading:
    return ac.Reading(
        solver_idle=True,
        columns={"Column": {"converged": True, "degrees_of_freedom": 0, "active": ["Top Fraction", "Ratio"]}},
        streams={
            "Feed": stream(20.0, 100.0, 10.0),
            "Pumped": stream(21.0, 300.0, 10.0),
            "Hot": stream(90.0, 290.0, 10.0),
            "Top": stream(60.0, 120.0, 4.0),
            "Bottom": stream(110.0, 130.0, 6.0),
        },
        recycles={"RCY": {"state": "Converged", "ignored": False, "iterations": 6, "max_iterations": 50}},
        operations={name: op["type"] for name, op in OPERATIONS.items()},
        components=["Comp-A", "Comp-B"],
        package="Pkg",
        product_fraction=0.97,
        duties={"Heater": 50.0},
    )


def places():
    return ac.places_from(D0, VIEW, ANSWERS)


def verdict(before=None, after="same", gate_nopin=GATE_OK, gate_pin=GATE_OK, basis=BASIS, problems=(), places_=None):
    before = before or good_reading()
    after = copy.deepcopy(before) if after == "same" else after
    return ac.judge(
        places=places_ or places(),
        before=before,
        after=after,
        gate_nopin=gate_nopin,
        gate_pin=gate_pin,
        basis_block=basis,
        inputs_problems=list(problems),
    )


def line(result, line_id):
    return next(b for b in result["blocking"] if b["id"] == line_id)


# -- the places --------------------------------------------------------------------------


def test_the_places_come_from_the_d0_record_the_fork_record_and_the_sheet():
    p = places()
    assert p.feeds == ("Feed",) and p.products == ("Top",)
    assert [c.name for c in p.columns] == ["Column"] and p.columns[0].purity_spec == "Top Fraction"
    assert p.columns[0].products == ("Top", "Bottom")
    assert [(r.name, r.inlet, r.outlet) for r in p.recycles] == [("RCY", "Bottom", "Back")]
    assert {u.unit_id: u.objects for u in p.units}["R-1"] == (("Bed", "pfreactorop"),)
    assert (p.product_stream, p.product_component, p.purity) == ("Top", "Comp-A", 0.95)
    assert [h[0] for h in p.heaters] == ["Heater"] and [m[0] for m in p.movers] == ["Pump"]
    assert p.problems == {"B3": (), "B4": ()}


# -- a good case ---------------------------------------------------------------------------


def test_a_good_case_is_accepted_and_searchable():
    result = verdict()
    assert result["accepted"] is True and result["searchable"] is True and result["exit"] == 0
    assert all(b["passed"] for b in result["blocking"])
    assert [b["status"] for b in result["benchmark"]] == ["pass", "not measured", "pass", "pass", "pass", "pass"]
    assert result["converged_only"] is False  # M2 stays outside; M4's sign part passes
    lines = ac.render(result)
    assert lines[0].startswith("ACCEPTED: yes") and lines[0].endswith("B1 pass B2 pass B3 pass B4 pass B5 pass")
    assert lines[1] == "CONVERGED ONLY: no"
    assert lines[2] == "BENCHMARK: 5 pass, 0 fail, 1 not measured (of 6)"
    assert lines[3].startswith("SEARCHABLE: yes") and lines[3].endswith("gate with the pin: ok None")


# -- each blocking line: one break each ------------------------------------------------------


def broken(change):
    reading = good_reading()
    change(reading)
    return reading


@pytest.mark.parametrize(
    ("line_id", "change", "words"),
    [
        ("B1", lambda r: setattr(r, "solver_idle", False), "not idle"),
        ("B1", lambda r: r.columns["Column"].update(converged=False), "not converged"),
        ("B1", lambda r: r.streams["Bottom"]["Temperature"].update(known=False), "Temperature not known"),
        ("B2", lambda r: r.recycles["RCY"].update(state="Ignored"), "not Converged"),
        ("B2", lambda r: r.recycles["RCY"].update(state="MaxIterations"), "not Converged"),
        ("B2", lambda r: r.recycles["RCY"].update(ignored=True), "IsIgnored"),
        ("B2", lambda r: r.operations.update({"RCY-extra": "recycle"}), "holds the Recycles"),
        ("B3", lambda r: r.operations.pop("Bed"), "'Bed' is not in the case"),
        ("B3", lambda r: r.operations.update(Bed="cstr"), "is a cstr, not a pfreactorop"),
        ("B4", lambda r: r.streams["Top"]["MolarFlow"].update(value=0.0), "not above zero"),
        ("B4", lambda r: r.streams["Top"]["MolarFlow"].update(known=False), "flow is not known"),
        ("B4", lambda r: r.columns["Column"].update(active=["Ratio", "Other"]), "not among the active"),
    ],
)
def test_each_blocking_line_fails_on_its_own_break(line_id, change, words):
    result = verdict(before=broken(change), after="same")
    assert result["accepted"] is False and result["exit"] == ac.EXIT_NOT_ACCEPTED
    assert line(result, line_id)["passed"] is False and words in line(result, line_id)["detail"]
    # an unknown product flow is also an unknown value of a column product: B1 as well
    also = {"B1"} if words == "flow is not known" else set()
    others = {"B1", "B2", "B3", "B4"} - {line_id} - also
    assert all(line(result, o)["passed"] for o in others)
    assert all(not line(result, o)["passed"] for o in also)
    assert result["converged_only"] is None and ac.render(result)[1] == "CONVERGED ONLY: -"


def test_a_case_without_recycles_passes_b2():
    d0 = copy.deepcopy(D0)
    d0["recycles"] = {}
    ops = {k: v for k, v in OPERATIONS.items() if k != "RCY"}
    d0["structure_operations"] = ops
    reading = good_reading()
    reading.recycles, reading.operations = {}, {n: o["type"] for n, o in ops.items()}
    result = verdict(before=reading, places_=ac.places_from(d0, VIEW, ANSWERS))
    assert line(result, "B2")["passed"] is True and line(result, "B2")["detail"] == "no Recycle"


def test_b5_compares_the_reopened_case():
    after = good_reading()
    after.streams["Top"]["MolarFlow"]["value"] = 4.0 * (1 + 1e-7)  # within 1e-6
    assert line(verdict(after=after), "B5")["passed"] is True
    after.streams["Top"]["MolarFlow"]["value"] = 4.0 * (1 + 1e-5)
    result = verdict(after=after)
    assert line(result, "B5")["passed"] is False and "Top.MolarFlow" in line(result, "B5")["detail"]
    reopened = good_reading()
    reopened.recycles["RCY"]["state"] = "Unconverged"
    assert "after the reopen B2" in line(verdict(after=reopened), "B5")["detail"]
    missing = verdict(after=None)
    assert line(missing, "B5")["passed"] is False and missing["exit"] == ac.EXIT_NOT_ACCEPTED


def test_places_that_the_inputs_do_not_give_fail_their_line():
    answers = copy.deepcopy(ANSWERS)
    answers["product"]["stream"] = "S-unknown"
    result = verdict(places_=ac.places_from(D0, VIEW, answers))
    assert line(result, "B4")["passed"] is False and "no handle in the D0 record" in line(result, "B4")["detail"]
    view = {"units_unit_view": VIEW["units_unit_view"] + [{"unit_id": "X-9"}]}
    result = verdict(places_=ac.places_from(D0, view, ANSWERS))
    assert line(result, "B3")["passed"] is False and "'X-9' has no handle" in line(result, "B3")["detail"]


# -- the claim ------------------------------------------------------------------------------


def claim(**changes):
    data = copy.deepcopy(CLAIM)
    data.update(changes)
    return gate.GateInputs.model_validate(data)


def test_the_claim_of_the_builder_is_checked():
    assert ac.claim_problems(claim(), places()) == []
    assert ac.weight_problems(claim(), WEIGHTS) == []


@pytest.mark.parametrize(
    ("changes", "words"),
    [
        ({"feeds": ["Feed", "Extra"]}, "feeds:"),
        ({"component_order": ["Comp-B", "Comp-A"], "molecular_weights": WEIGHTS}, "component order"),
        ({"pin": {"stream": "Top", "component": "Comp-A", "value": 0.9}}, "pin:"),
        ({"recycles": []}, "recycles:"),
        ({"columns": [{"name": "Column", "feeds": ["Out"], "products": ["Top"]}]}, "columns:"),
    ],
)
def test_a_claim_that_differs_is_not_accepted(changes, words):
    problems = ac.claim_problems(claim(**changes), places())
    assert problems and any(words in p for p in problems)
    result = verdict(problems=problems)
    assert result["accepted"] is False and result["reasons"] == ["gate_inputs_mismatch"]
    assert result["exit"] == ac.EXIT_NOT_ACCEPTED
    assert "(gate_inputs_mismatch)" in ac.render(result)[0]


def test_the_claims_weights_are_checked_against_hysys():
    assert ac.weight_problems(claim(), {"Comp-A": 40.0 * (1 + 1e-7), "Comp-B": 60.0}) == []
    problems = ac.weight_problems(claim(), {"Comp-A": 41.0, "Comp-B": 60.0})
    assert problems == ["molecular weight of 'Comp-A': the claim gives 40.0, HYSYS 41.0"]
    assert "not read from HYSYS" in ac.weight_problems(claim(), {"Comp-A": 40.0})[0]


def test_a_claim_that_is_not_gate_inputs_is_a_problem(tmp_path):
    path = tmp_path / "gate_inputs.json"
    path.write_text(json.dumps({"feeds": []}), encoding="utf-8")
    parsed, problems = ac.check_claim(path, places())
    assert parsed is None and "not valid gate inputs" in problems[0]


# -- the benchmark list, converged only, searchable -----------------------------------------------


@pytest.mark.parametrize("label", ["sentinel", "spec_not_met", "over_specified", "column_unconverged"])
def test_searchable_follows_the_gate_with_the_pin(label):
    result = verdict(gate_pin={"status": "failed", "failure_label": label, "hidden": {}})
    assert result["accepted"] is True and result["searchable"] is False
    assert result["exit"] == ac.EXIT_NOT_SEARCHABLE
    assert ac.render(result)[3].endswith(f"gate with the pin: failed {label}")


BALANCE_ONLY = {
    "status": "failed",
    "failure_label": "balance",
    "hidden": {"balance_rel_error": 3e-4, "purity_spec_met": True, "product_flow_kgmole_h": 4.0},
}


@pytest.mark.parametrize(
    ("hidden_change", "searchable"),
    [({}, True), ({"purity_spec_met": None}, True), ({"purity_spec_met": False}, False), ({"product_flow_kgmole_h": 0.0}, False)],
    ids=["balance-alone", "no-pin-read", "and-spec-not-met", "and-no-product"],
)
def test_a_gate_with_the_pin_that_fails_on_balance_alone_is_searchable(hidden_change, searchable):
    # ACCEPTANCE.md, section 3, point 4, option (a) (section 8, entry 5; amendment 18, K7)
    pin = copy.deepcopy(BALANCE_ONLY)
    pin["hidden"].update(hidden_change)
    result = verdict(gate_pin=pin)
    assert result["accepted"] is True and result["searchable"] is searchable
    assert result["exit"] == (ac.EXIT_ACCEPTED if searchable else ac.EXIT_NOT_SEARCHABLE)
    assert result["gate"]["with_pin"] == {"status": "failed", "failure_label": "balance"}  # counted
    line = ac.render(result)[3]
    assert line.startswith(f"SEARCHABLE: {'yes' if searchable else 'no'}")
    assert line.endswith("gate with the pin: failed balance")  # the label beside the status


@pytest.mark.parametrize(
    ("change", "bench_id", "status"),
    [
        (lambda r: r.streams["Hot"]["Temperature"].update(value=10.0), "M4", "fail"),
        (lambda r: r.streams["Pumped"]["Pressure"].update(value=50.0), "M5", "fail"),
        (lambda r: setattr(r, "package", "Other"), "M3", "fail"),
        (lambda r: setattr(r, "product_fraction", 0.9), "M6", "fail"),
        (lambda r: setattr(r, "product_fraction", None), "M6", "not measured"),
    ],
)
def test_the_benchmark_lines_print_and_never_decide(change, bench_id, status):
    result = verdict(before=broken(change))
    assert result["accepted"] is True  # never blocking
    assert next(b for b in result["benchmark"] if b["id"] == bench_id)["status"] == status
    assert result["converged_only"] is True


def test_m1_reads_the_gates_balance():
    bad = {"status": "failed", "failure_label": "balance", "hidden": {"balance_rel_error": 0.01}}
    result = verdict(gate_nopin=bad)
    m1 = result["benchmark"][0]
    assert m1["status"] == "fail" and m1["value"] == 0.01 and "balance" in m1["detail"]
    assert result["gate"]["no_pin"] == {"status": "failed", "failure_label": "balance", "balance_rel_error": 0.01}
    assert verdict(gate_nopin={"status": "ok", "hidden": {}})["benchmark"][0]["status"] == "not measured"


def test_without_a_basis_block_m3_is_not_measured():
    result = verdict(basis=None)
    assert result["benchmark"][2]["status"] == "not measured" and result["converged_only"] is True


# -- finding 8 of the review: M1 per component, M4's duties and their sign ------------------


def bench(result, bench_id):
    return next(b for b in result["benchmark"] if b["id"] == bench_id)


def test_the_places_name_each_heaters_energy_stream_and_whether_the_case_reacts():
    p = places()
    assert p.heater_energy == {"Heater": "Q-heat"} and p.has_reaction is True  # the Bed
    d0 = copy.deepcopy(D0)
    d0["structure_operations"]["Bed"]["type"] = "mixerop"
    d0["structure_operations"]["Heater"]["energy"] = []
    q = ac.places_from(d0, VIEW, ANSWERS)
    assert q.has_reaction is False and q.heater_energy == {"Heater": None}
    d0["structure_operations"]["Bed"]["type"] = "cstr"  # a reactor type outside the list
    assert ac.places_from(d0, VIEW, ANSWERS).has_reaction is True


@pytest.mark.parametrize(
    ("duty", "sign"),
    [(50.0, "pass"), (-5.0, "fail"), (0.0, "fail"), (None, "not measured")],
    ids=["heats", "negative", "zero", "not-read"],
)
def test_m4_prints_each_duty_and_judges_its_sign_by_the_unit_type(duty, sign):
    reading = good_reading()
    reading.duties = {"Heater": duty}
    result = verdict(before=reading)
    m4 = bench(result, "M4")
    assert m4["value"]["units"]["Heater"]["duty"] == duty and m4["value"]["temperature"] == "pass"
    assert m4["value"]["sign"] == sign
    assert m4["value"]["sign_source"] == ac.DUTY_SIGN_SOURCE and "P1" in ac.DUTY_SIGN_SOURCE
    assert result["accepted"] is True  # never blocking
    # Haochen's word of 2 Dec, about 17:40 ("Yes, accept all 3"; ACCEPTANCE.md section 8):
    # (a) M4 passes when both its parts pass; (c) CONVERGED ONLY reads yes when the sign
    # part fails (its "not measured" counts there no more than the temperature part's)
    assert m4["status"] == sign and result["converged_only"] is (sign == "fail")


def test_a_coolers_duty_is_expected_positive_too():
    p = dataclasses.replace(
        places(), heaters=(("Chill", "coolerop", "Hot", "Cold"),), heater_energy={"Chill": "Q-chill"}
    )
    reading = ac.Reading(
        streams={"Hot": stream(90.0, 1.0, 1.0), "Cold": stream(40.0, 1.0, 1.0)}, duties={"Chill": 30.0}
    )
    m4 = ac.benchmark(reading, p, GATE_OK, BASIS)[3]
    assert m4["status"] == "pass" and m4["value"]["sign"] == "pass"
    reading.duties["Chill"] = -30.0
    m4 = ac.benchmark(reading, p, GATE_OK, BASIS)[3]
    assert m4["value"]["sign"] == "fail" and "Chill" in m4["detail"] and m4["status"] == "fail"
    assert m4["value"]["temperature"] == "pass"  # the sign part alone fails M4 (rule (a))
    reading.duties["Chill"] = 30.0
    reading.streams["Cold"]["Temperature"].update(value=95.0)  # it heats: the temperature part
    m4 = ac.benchmark(reading, p, GATE_OK, BASIS)[3]
    assert m4["status"] == "fail" and m4["value"]["sign"] == "pass"


FLOWS = {"Feed": [6.0, 4.0], "Top": [6.0, 4.0], "Bottom": [1.0, 2.0], "Back": [1.0, 2.0]}
"""Component molar flows in kgmole/h (Comp-A, Comp-B): the feed, the product and the
Recycle's inlet and outlet of the made-up flowsheet."""


def flows(**changes):
    out = copy.deepcopy(FLOWS)
    out.update(changes)
    return out


TOL = gate.BALANCE_REL_TOL * 10.0  # the feeds' whole molar flow is 10 kgmole/h


@pytest.mark.parametrize(
    ("reacts", "component_flows", "per_status", "a_status"),
    [
        (False, flows(), "pass", "pass"),
        (False, flows(Top=[5.0, 4.0]), "fail", "fail"),
        # the Recycle makes 0.5 of Comp-A (its outlet above its inlet): the product holds it
        (False, flows(Back=[1.5, 2.0], Top=[6.5, 4.0]), "pass", "pass"),
        # the basis of the tolerance: the feeds' whole flow (10), not 1 and not Comp-A's own 6
        (False, flows(Top=[6.0 - 0.9 * TOL, 4.0]), "pass", "pass"),
        (False, flows(Top=[6.0 - 1.1 * TOL, 4.0]), "fail", "fail"),
        (False, flows(Top=None), "not measured", None),
        (True, flows(Top=[5.0, 4.0]), "numbers only", None),
    ],
    ids=["balanced", "short", "recycle-mismatch", "just-inside", "just-outside", "not-read", "reaction"],
)
def test_m1_per_component_judges_only_a_case_with_no_reaction(reacts, component_flows, per_status, a_status):
    p = dataclasses.replace(places(), has_reaction=reacts)
    reading = good_reading()
    reading.component_flows = component_flows
    result = verdict(before=reading, places_=p)
    m1 = bench(result, "M1")
    per = m1["per_component"]
    assert m1["value"] == 1e-7  # the overall part: the gate's error, as before
    assert per["status"] == per_status and per["reaction"] is reacts and per["unit"] == "kgmole/h"
    if per_status != "not measured":
        a = per["components"]["Comp-A"]
        assert a["status"] == a_status
        assert a["difference"] == pytest.approx(a["in"] - a["out"] - a["recycle_inlet_less_outlet"])
    # Haochen's word of 2 Dec, about 17:40 (rule (b); ACCEPTANCE.md section 8): with no
    # reaction M1 is the worse of its overall part (here pass) and its part per component;
    # with a reaction the overall part alone; M1's fail or not measured makes CONVERGED ONLY
    m1_status = "pass" if reacts else per_status
    assert m1["status"] == m1_status and result["accepted"] is True
    assert result["converged_only"] is (m1_status != "pass")


def test_m1_per_component_names_a_recycle_without_its_streams_and_a_case_with_no_feed():
    no_outlet = dataclasses.replace(places(), has_reaction=False, recycles=(ac.RecyclePlace("R", "RCY", "Bottom", None),))
    reading = ac.Reading(component_flows=flows())
    per = ac.component_balance(reading, no_outlet)
    assert per["status"] == "not measured" and per["unread"] == ["RCY: no inlet or no outlet"]
    empty = flows(Feed=[0.0, 0.0], Top=[0.0, 0.0])
    per = ac.component_balance(ac.Reading(component_flows=empty), dataclasses.replace(places(), has_reaction=False))
    assert per["status"] == "not measured"  # nothing enters: no scale
    assert all(c["status"] is None for c in per["components"].values())  # none judged either


def test_the_live_reader_reads_the_duties_and_the_component_flows_through_verified_members(monkeypatch):
    import types

    assert ("energy_stream", "HeatFlow.GetValue", "call") in ac.READ_MEMBERS
    assert ("material_stream", "ComponentMolarFlowValue", "get") in ac.READ_MEMBERS
    p = places()
    units = []

    def heat_flow(known, value):
        return types.SimpleNamespace(IsKnown=known, GetValue=lambda unit: units.append(unit) or value)

    energy = {"Q-heat": types.SimpleNamespace(HeatFlow=heat_flow(True, 50.0))}
    per_s = {name: tuple(v / 3600.0 for v in vector) for name, vector in FLOWS.items()}  # kgmole/s
    streams = {
        name: types.SimpleNamespace(MolarFlow=types.SimpleNamespace(IsKnown=True), ComponentMolarFlowValue=vector)
        for name, vector in per_s.items()
    }
    reader = live_reader(FakeWeightSession({}), monkeypatch)
    reader.lookup = lambda kind, name: energy[name] if kind == "energy_stream" else streams[name]
    assert reader.duties(p) == {"Heater": 50.0} and units == ["kW"]
    read = reader.component_flows(p, ac.Reading())
    assert sorted(read) == ["Back", "Bottom", "Feed", "Top"]
    assert all(read[n] == pytest.approx(FLOWS[n]) for n in FLOWS)  # in kgmole/h
    energy["Q-heat"] = types.SimpleNamespace(HeatFlow=heat_flow(False, -32767.0))
    assert reader.duties(p) == {"Heater": None}  # an unknown duty is not read
    energy["Q-heat"] = types.SimpleNamespace(HeatFlow=heat_flow(True, -32767.0))
    assert reader.duties(p) == {"Heater": None}  # HYSYS's empty value, though "known"
    streams["Top"].ComponentMolarFlowValue = (-32767.0, -32767.0)  # HYSYS's empty value
    unknown = {"Feed": {"MolarFlow": {"known": False, "value": None}}}  # read for B1 already
    read = reader.component_flows(p, ac.Reading(streams=unknown))
    assert read["Top"] is None and read["Feed"] is None and read["Back"] == pytest.approx(FLOWS["Back"])


class Refusing:
    """An object whose every member raises ``error``."""

    def __init__(self, error):
        self.error = error

    def __getattr__(self, name):
        raise self.error


@pytest.mark.parametrize(
    ("error", "ends"),
    [
        (fake.FakeComError(fake.E_FAIL), False),  # a plain refusal: not measured, its text kept
        (fake.FakeComError(fake.DISP_E_EXCEPTION), False),
        (fake.FakeComError(fake.RPC_S_CALL_FAILED), True),  # a lost server: no verdict
        (AttributeError("HeatFlow"), True),
        (RuntimeError("not a COM error"), True),
    ],
    ids=["e-fail", "disp", "call-failed", "attribute", "other"],
)
def test_a_refused_benchmark_read_is_not_measured_and_a_lost_server_ends_the_check(error, ends, monkeypatch):
    # review of 3a412ba, point 1: a benchmark line never decides, so a plain COM refusal of
    # its read must not end the check; a lost server says nothing about the case
    p = places()
    reader = live_reader(FakeWeightSession({}), monkeypatch)
    reader.lookup = lambda kind, name: Refusing(error)
    errors: dict[str, str] = {}
    if ends:
        with pytest.raises(type(error)):
            reader.duties(p, errors)
        with pytest.raises(type(error)):
            reader.component_flows(p, ac.Reading(), errors)
        return
    assert reader.duties(p, errors) == {"Heater": None}
    flows_read = reader.component_flows(p, ac.Reading(), errors)
    assert set(flows_read) == {"Back", "Bottom", "Feed", "Top"} and set(flows_read.values()) == {None}
    assert sorted(errors) == ["duty:Heater", "flows:Back", "flows:Bottom", "flows:Feed", "flows:Top"]
    reading = good_reading()
    reading.duties, reading.component_flows, reading.read_errors = {"Heater": None}, flows_read, errors
    m1, _m2, _m3, m4 = ac.benchmark(reading, p, GATE_OK, BASIS)[:4]
    assert m4["value"]["sign"] == "not measured" and m4["value"]["read_errors"] == {"duty:Heater": errors["duty:Heater"]}
    assert m1["per_component"]["status"] == "not measured" and len(m1["per_component"]["read_errors"]) == 4


def test_the_read_after_the_reopen_takes_no_benchmark_read(tmp_path):
    run, answers = chain_folder(tmp_path)
    out = run / "accept" / "20261202T050000Z-y"
    reader = StandInReader()
    code = ac.run_check(
        inputs=ac.find_inputs(run, answers), reader=reader, out_dir=out,
        run_id=out.name, bench=False, code_commit="c" * 40, echo=lambda _: None,
    )
    assert code == ac.EXIT_ACCEPTED and reader.benchmark_reads == [True, False]


# -- the inputs of a check and its record ----------------------------------------------------


def write(path: Path, data) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def chain_folder(tmp_path, *, bench=False):
    run = tmp_path / "run"
    for run_id, solved in (("20261202T010000Z-a", True), ("20261202T020000Z-b", True), ("20261202T030000Z-c", False)):
        loop = run / "loop" / run_id
        write(loop / "loop_result.json", {"solved": solved})
        (loop / "built.hsc").write_bytes(b"case " + run_id.encode())
        write(loop / "export" / "gate_inputs.json", CLAIM)
        if not bench:
            (loop / "write_log.jsonl").write_text("", encoding="utf-8")
    write(run / "d0" / "20261202T000000Z-d" / "d0_record.json", D0)
    if not bench:
        write(run / "basis" / "20261201T230000Z-e" / "basis_block.json", BASIS)
    write(run / "fork" / "logs" / "step7_unit_view.json", VIEW)
    write(run / "fork" / "logs" / "step9_topology.json", {"units": {}})
    answers = write(tmp_path / "answers.json", ANSWERS)
    return run, answers


def test_the_inputs_are_the_greatest_complete_results(tmp_path):
    run, answers = chain_folder(tmp_path)
    found = ac.find_inputs(run, answers)
    assert found.loop.name == "20261202T020000Z-b"  # the greatest with solved true
    assert found.write_log is not None and found.basis_block is not None
    assert set(found.hashes()) == {
        "d0_record", "answers", "unit_view", "topology", "write_log", "basis_block", "gate_inputs_claim"
    }


def test_a_bench_check_takes_no_write_log_and_no_basis_block(tmp_path):
    run, answers = chain_folder(tmp_path, bench=True)
    with pytest.raises(ac.AcceptanceError, match="write log is missing.*no basis block"):
        ac.find_inputs(run, answers)
    found = ac.find_inputs(run, answers, bench=True)
    assert found.write_log is None and found.basis_block is None
    assert found.hashes()["write_log"] is None and found.hashes()["basis_block"] is None


def test_the_record_has_the_fields_of_acceptance_md(tmp_path):
    run, answers = chain_folder(tmp_path)
    found = ac.find_inputs(run, answers)
    record = ac.acceptance_record(
        run_id="20261202T040000Z-f", code_commit="c" * 40, inputs=found, built_sha256="b" * 64,
        accepted_path=None, verdict=verdict(), inputs_check="ok", weights_source="a verified member",
    )
    assert list(record) == [
        "format", "run_id", "time_utc", "code_commit", "checker_version", "case", "inputs",
        "blocking", "accepted", "converged_only", "benchmark", "gate", "searchable",
    ]
    assert record["format"] == "s2s-acceptance-1" and len(record["blocking"]) == 5
    assert len(record["benchmark"]) == 6 and record["inputs"]["inputs_check"] == "ok"
    assert record["inputs"]["build_run_id"] == "20261202T020000Z-b"
    assert set(record["gate"]) == {"with_pin", "no_pin"}


# -- part b: the HYSYS side and the command, with a stand-in reader ----------------------------


def gate_record(status="ok", label=None, balance=1e-7):
    return {
        "status": status,
        "failure_label": label,
        "hidden": {"balance_rel_error": balance},
        "slacks": None,
        "scaled_slacks": None,
        "slack_errors": None,
        "plausibility_flags": [],
    }


class StandInReader:
    """The checker's HYSYS side, given: two readings (before, after the reopen), the gate
    records by pin, the weights, and (R6 (b)) the columns whose own flowsheet holds each
    claimed energy stream beyond the D0 record's set (``found``; None: each in the first
    column of the D0 record)."""

    def __init__(self, *, before=None, after=None, weights=WEIGHTS, pin_gate=None, reopen_error=None, found=None):
        self.before = before or good_reading()
        self.after = after if after is not None else copy.deepcopy(self.before)
        self.weights, self.pin_gate, self.reopen_error = weights, pin_gate, reopen_error
        self.reads, self.gates, self.saved, self.gate_inputs = 0, [], [], []
        self.benchmark_reads: list[bool] = []
        self.found, self.energy_asked = found, []

    def column_energy(self, places, names):
        self.energy_asked.append(list(names))
        if self.found is None:
            return {name: [places.columns[0].name] for name in names}
        return {name: list(self.found.get(name, ())) for name in names}

    def read(self, places, *, benchmark_reads=True):
        self.reads += 1
        self.benchmark_reads.append(benchmark_reads)
        return self.before if self.reads == 1 else self.after

    def gate(self, inputs):
        self.gates.append(inputs.pin)
        self.gate_inputs.append(inputs)
        if inputs.pin is not None and self.pin_gate is not None:
            return self.pin_gate
        return gate_record()

    def molecular_weights(self, components):
        if self.weights is None:
            raise ac.AcceptanceError(ac.MW_NOT_VERIFIED)
        return dict(self.weights), "stand-in member"

    def save_reopen(self, path):
        if isinstance(self.reopen_error, BaseException):
            raise self.reopen_error
        if self.reopen_error:
            raise RuntimeError(self.reopen_error)
        Path(path).write_bytes(b"saved case")
        self.saved.append(Path(path))


def test_every_live_read_is_a_verified_registry_entry():
    from sketch2sim.optim.hysys.com_facts import load_registry

    registry = load_registry()
    assert [m for m in ac.READ_MEMBERS if not registry.is_verified(*m)] == []


def test_the_lookup_reaches_a_claimed_column_duty_through_the_column():
    plan = ac.lookup_plan_for(places(), ["Q-pump", "Q-heat", "Q-cond", "Q-reb"])
    names = plan.lookup_names
    assert names["column_energy_stream"] == {"Q-cond", "Q-reb"} and plan.column == "Column"
    assert {"Q-pump", "Q-heat", "Q-cond", "Q-reb"} <= names["energy_stream"]
    assert "RCY" in names["recycle"] and "RCY" in names["operation"] and "Feed" in names["stream"]


def test_one_check_writes_the_files_of_accept(tmp_path):
    run, answers = chain_folder(tmp_path)
    out = run / "accept" / "20261202T050000Z-x"
    reader, printed = StandInReader(), []
    code = ac.run_check(
        inputs=ac.find_inputs(run, answers), reader=reader, out_dir=out,
        run_id=out.name, bench=False, code_commit="c" * 40, echo=printed.append,
    )
    assert code == ac.EXIT_ACCEPTED and printed[0].startswith("ACCEPTED: yes")
    assert sorted(p.name for p in out.iterdir()) == [
        "acceptance.json", "accepted.hsc", "gate_inputs.json", "gate_record.json", "gate_record_nopin.json"
    ]
    record = json.loads((out / "acceptance.json").read_text(encoding="utf-8"))
    assert record["accepted"] is True and record["inputs"]["inputs_check"] == "ok"
    assert record["case"]["sha256"] == ac.sha256_file(out / "accepted.hsc")
    assert record["inputs"]["molecular_weights_source"] == "stand-in member"
    assert reader.gates[0] is None and reader.gates[1] is not None  # no pin, then the pin
    checked = json.loads((out / "gate_inputs.json").read_text(encoding="utf-8"))
    assert checked["pin"]["value"] == 0.95


@pytest.mark.parametrize(
    ("label", "found"),
    [
        ("S-top", "Top"),  # the D0 record's key itself
        ("-top", "Top"),  # the key S<label>: a drawing's stream number, as the fork keys it
        ("TOP", "Top"),  # the stream's name, normalized
        ("nowhere", None),
    ],
    ids=["key", "S-label", "name", "none"],
)
def test_the_sheets_product_label_is_resolved_as_the_chain_resolves_it(label, found):
    # P10-1: the cs4 sheet names its product stream by the drawing's number, the D0
    # record keys it S<number> (the builder's rule: spec_loop.d0_driver.match_stream)
    answers = {"product": {**ANSWERS["product"], "stream": label}}
    p = ac.places_from(D0, VIEW, answers)
    assert p.product_stream == found
    assert (found is None) == any("has no handle in the D0 record" in x for x in p.problems.get("B4", ()))


def test_a_label_that_two_stream_names_match_takes_the_first_as_the_builder_does():
    d0 = copy.deepcopy(D0)
    d0["handle_table"]["streams"]["S-other"] = {"hysys_name": "top"}  # "Top" and "top" both match
    p = ac.places_from(d0, VIEW, {"product": {**ANSWERS["product"], "stream": "TOP"}})
    assert p.product_stream == "Top"  # the first in the record's order


def test_the_checker_resolves_a_sheet_label_exactly_as_the_builder_does():
    # the advising session (2 Dec): the two must not drift apart; this runs where the
    # builder's module is on the tree (sprint/int-gen-1) and is skipped on this branch
    d0_driver = pytest.importorskip("sketch2sim.optim.spec_loop.d0_driver")
    names = {"S15": "Benzene", "S1": "Toluene", "Benzene product": "Benzene Product",
             "S-x": "Off gas", "S-y": "off-gas", "7": "Seven"}
    build = d0_driver.ForkBuild(streams=dict(names))
    table = {key: {"hysys_name": name} for key, name in names.items()}
    for label in ("15", "S15", "1", "benzene product", "BENZENE", "Off Gas", "7", "S7", "nowhere", ""):
        assert ac.sheet_stream_key(table, label) == d0_driver.match_stream(build, label), label


READ_CLOSE = {"Comp-A": 40.000004, "Comp-B": 60.0}  # Comp-A 1e-7 from the claim: within 1e-6
READ_FAR = {"Comp-A": 40.0002, "Comp-B": 60.0}  # Comp-A 5e-6 from the claim: beyond 1e-6


def check_once(tmp_path, reader, *, bench=False):
    """One check in a folder of its own: its exit code, ``acceptance.json`` and the checked
    ``gate_inputs.json``."""
    tmp_path.mkdir(parents=True, exist_ok=True)
    run, answers = chain_folder(tmp_path, bench=bench)
    out = run / "accept" / "20261202T060000Z-w"
    code = ac.run_check(
        inputs=ac.find_inputs(run, answers, bench=bench), reader=reader, out_dir=out,
        run_id=out.name, bench=bench, code_commit=None, echo=lambda line: None,
    )
    record = json.loads((out / "acceptance.json").read_text(encoding="utf-8"))
    checked = out / "gate_inputs.json"  # none when no gate ran (a claim with problems)
    return code, record, json.loads(checked.read_text(encoding="utf-8")) if checked.is_file() else None


def test_the_gates_run_with_the_weights_the_checker_read_never_the_claims(tmp_path):
    # the advising session's rule of 2 Dec, 15:48 (amendment 16A; waits for Haochen's word)
    reader = StandInReader(weights=READ_CLOSE)
    code, record, checked = check_once(tmp_path, reader)
    assert code == ac.EXIT_ACCEPTED and record["inputs"]["inputs_check"] == "ok"
    assert [dict(g.molecular_weights) for g in reader.gate_inputs] == [READ_CLOSE, READ_CLOSE]
    assert checked["molecular_weights"] == READ_CLOSE
    assert record["inputs"]["molecular_weights"] == READ_CLOSE
    compared = record["inputs"]["molecular_weights_claim"]
    assert compared["Comp-A"]["claim"] == 40.0 and compared["Comp-A"]["gate_uses"] == "read"
    assert compared["Comp-A"]["relative_difference"] == pytest.approx(1e-7, rel=1e-2)
    assert compared["Comp-B"] == {"claim": 60.0, "relative_difference": 0.0, "gate_uses": "read"}


def test_a_claimed_weight_beyond_1e_6_is_a_mismatch_and_only_recorded_with_bench(tmp_path):
    code, record, checked = check_once(tmp_path / "chain", StandInReader(weights=READ_FAR))
    assert code == ac.EXIT_NOT_ACCEPTED
    assert any("molecular weight of 'Comp-A'" in p for p in record["inputs"]["inputs_check"])
    assert checked is None and record["gate"]["with_pin"]["status"] == "not run"  # R7 (1)
    code, record, checked = check_once(tmp_path / "bench", StandInReader(weights=READ_FAR), bench=True)
    assert code == ac.EXIT_ACCEPTED and record["inputs"]["inputs_check"] == "bench"
    difference = record["inputs"]["molecular_weights_claim"]["Comp-A"]["relative_difference"]
    assert difference == pytest.approx(5e-6, rel=1e-2) and checked["molecular_weights"] == READ_FAR


@pytest.mark.parametrize("bench", [False, True], ids=["chain", "bench"])
def test_a_weight_hysys_does_not_give_is_a_mismatch_in_every_run_and_no_gate_runs(tmp_path, bench):
    reader = StandInReader(weights={"Comp-A": 40.000004})  # Comp-B: HYSYS gave no weight
    code, record, checked = check_once(tmp_path, reader, bench=bench)
    assert code == ac.EXIT_NOT_ACCEPTED
    assert any("'Comp-B': not read from HYSYS" in p for p in record["inputs"]["inputs_check"])
    assert record["inputs"]["molecular_weights"] == {"Comp-A": 40.000004, "Comp-B": None}
    assert record["inputs"]["molecular_weights_claim"]["Comp-B"] == {
        "claim": 60.0, "relative_difference": None, "gate_uses": "claim"
    }
    # a claim with problems runs no gate (amendment 21A, 21A.6, R7 (1)): nothing checked
    assert checked is None and reader.gate_inputs == []
    assert record["gate"]["with_pin"]["status"] == "not run"


def check_with_pin(tmp_path, pin, *, bench):
    """One check whose claim carries ``pin`` (the sheet's purity is 0.95)."""
    tmp_path.mkdir(parents=True, exist_ok=True)
    run, answers = chain_folder(tmp_path, bench=bench)
    claim_file = ac.find_inputs(run, answers, bench=bench).claim  # the claim the checker reads
    claim_file.write_text(json.dumps({**CLAIM, "pin": pin}), encoding="utf-8")
    reader = StandInReader()
    out = run / "accept" / "20261202T070000Z-p"
    code = ac.run_check(
        inputs=ac.find_inputs(run, answers, bench=bench), reader=reader, out_dir=out,
        run_id=out.name, bench=bench, code_commit=None, echo=lambda line: None,
    )
    record = json.loads((out / "acceptance.json").read_text(encoding="utf-8"))
    return code, record, reader


PIN_OFF = {"stream": "Top", "component": "Comp-A", "value": 0.94}  # the sheet's purity is 0.95


def test_on_the_bench_a_pin_purity_that_is_not_the_sheets_is_recorded_and_the_gate_takes_the_claims(tmp_path):
    # amendment 16B, 16B.7, point 1 (Haochen's "Yes, record it"); ACCEPTANCE.md section 8, entry 4
    code, record, reader = check_with_pin(tmp_path, PIN_OFF, bench=True)
    assert code == ac.EXIT_ACCEPTED and record["inputs"]["inputs_check"] == "bench"
    assert record["inputs"]["pin_purity"]["claim"] == 0.94 and record["inputs"]["pin_purity"]["sheet"] == 0.95
    assert record["inputs"]["pin_purity"]["difference"] == pytest.approx(-0.01)
    assert record["inputs"]["pin_purity"]["counted"] is False
    assert reader.gate_inputs[1].pin.value == 0.94  # the gate with the pin: the claim's pin


def test_in_the_chain_a_pin_purity_that_is_not_the_sheets_is_a_mismatch_and_no_gate_runs(tmp_path):
    # a claim with problems runs no gate: 13, its gates recorded as not run (amendment
    # 21A, 21A.6, R7 (1)); before, both gates ran on it with the sheet's purity
    code, record, reader = check_with_pin(tmp_path, PIN_OFF, bench=False)
    assert code == ac.EXIT_NOT_ACCEPTED
    assert any(p.startswith("pin:") for p in record["inputs"]["inputs_check"])
    assert record["inputs"]["pin_purity"]["counted"] is True
    assert reader.gate_inputs == [] and record["accepted"] is False
    assert record["gate"]["with_pin"] == {"status": "not run", "failure_label": None}
    assert record["gate"]["no_pin"]["status"] == "not run"


@pytest.mark.parametrize(
    "pin",
    [{"stream": "Top", "component": "Comp-B", "value": 0.95}, {"stream": "Feed", "component": "Comp-A", "value": 0.95}],
    ids=["component", "stream"],
)
def test_the_bench_records_only_the_weights_and_the_pin_purity(tmp_path, pin):
    # the limit of 16B.7: any other difference between a bench claim and the sheet counts
    code, record, _ = check_with_pin(tmp_path, pin, bench=True)
    assert code == ac.EXIT_NOT_ACCEPTED
    assert any(p.startswith("pin:") for p in record["inputs"]["inputs_check"])


def test_a_bench_check_is_marked_bench(tmp_path):
    run, answers = chain_folder(tmp_path, bench=True)
    out = run / "accept" / "20261202T050000Z-y"
    code = ac.run_check(
        inputs=ac.find_inputs(run, answers, bench=True), reader=StandInReader(), out_dir=out,
        run_id=out.name, bench=True, code_commit=None, echo=lambda line: None,
    )
    record = json.loads((out / "acceptance.json").read_text(encoding="utf-8"))
    assert code == ac.EXIT_ACCEPTED and record["inputs"]["inputs_check"] == "bench"
    assert record["inputs"]["write_log_sha256"] is None and record["inputs"]["basis_block_sha256"] is None


@pytest.mark.parametrize(
    ("reader", "code", "words"),
    [
        (lambda: StandInReader(weights={"Comp-A": 45.0, "Comp-B": 60.0}), ac.EXIT_NOT_ACCEPTED, "molecular weight"),
        (lambda: StandInReader(reopen_error="no file written"), ac.EXIT_NOT_ACCEPTED, None),
        (lambda: StandInReader(pin_gate=gate_record("failed", "spec_not_met")), ac.EXIT_NOT_SEARCHABLE, None),
    ],
)
def test_the_check_ends_with_its_verdict(tmp_path, reader, code, words):
    run, answers = chain_folder(tmp_path)
    out = run / "accept" / "20261202T050000Z-z"
    assert ac.run_check(
        inputs=ac.find_inputs(run, answers), reader=reader(), out_dir=out,
        run_id=out.name, bench=False, code_commit=None, echo=lambda line: None,
    ) == code
    record = json.loads((out / "acceptance.json").read_text(encoding="utf-8"))
    if words:
        assert any(words in p for p in record["inputs"]["inputs_check"])
    if code == ac.EXIT_NOT_SEARCHABLE:
        assert record["searchable"] is False and record["gate"]["with_pin"]["failure_label"] == "spec_not_met"


def test_without_verified_weights_the_check_is_refused(tmp_path):
    run, answers = chain_folder(tmp_path)
    with pytest.raises(ac.AcceptanceError, match="molecular weights not verified"):
        ac.run_check(
            inputs=ac.find_inputs(run, answers), reader=StandInReader(weights=None),
            out_dir=run / "accept" / "x", run_id="x", bench=False, code_commit=None,
        )


def gate_args(tmp_path, run, answers, *extra):
    protected = []
    for name in ("one.hsc", "two.hsc"):
        path = tmp_path / "protected" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"SYNTHETIC " + name.encode())
        protected += ["--protected", str(path)]
    return [
        "--run-folder", str(run), "--answers", str(answers),
        "--marker", str(tmp_path / "logs" / "notes_A" / "HYSYS_IN_USE_A-S1.md"),
        "--deadline-min", "30", "--fork-root", str(tmp_path), *protected, *extra,
    ]


class StandInRegistry:
    """A registry that verifies only ``verified``; ``ids`` gives an entry another id."""

    def __init__(self, verified, ids=None):
        self.verified, self.ids = set(verified), dict(ids or {})

    def check(self, uses):
        return [f"{k}.{m} ({a}) is not verified: not recorded" for k, m, a in uses
                if (k, m, a) not in self.verified]

    def require_verified(self, kind, member, access):
        import types

        if (kind, member, access) not in self.verified:
            raise LookupError(f"{kind}.{member} ({access}) is not verified")
        return [types.SimpleNamespace(id=self.ids.get((kind, member, access), f"{kind}.{member}.{access}"))]


def stand_in_registry(monkeypatch, verified, ids=None):
    from sketch2sim.optim.hysys import com_facts

    monkeypatch.setattr(com_facts, "load_registry", lambda *a, **k: StandInRegistry(verified, ids))


def forbid_real_session(monkeypatch):
    """A test of the live path that must stop before HYSYS fails here if it does not."""
    from sketch2sim.optim import hysys

    class NoSession:
        def __init__(self, *args, **kwargs):
            raise AssertionError("the command reached a real HYSYS session")

    monkeypatch.setattr(hysys, "HysysSession", NoSession)


def test_the_weights_member_is_probe_20s_and_its_path_is_checked_in_this_tree_s_registry():
    from sketch2sim.optim.hysys.com_facts import load_registry

    assert ac.MOLECULAR_WEIGHT_MEMBER == ("component", "MolecularWeightValue", "get")
    assert ac.MOLECULAR_WEIGHT_PATH[-1] == ac.MOLECULAR_WEIGHT_MEMBER
    registry = load_registry()
    assert registry.is_verified("simulation_case", "BasisManager", "get")
    assert registry.is_verified("basis_manager", "FluidPackages.Item", "get")
    problems = ac.weights_unverified(registry)
    if registry.find("component", "MolecularWeightValue", "get"):  # a tree with probe 20's entries
        assert problems == []
        assert ac.weights_source(registry) == "component.MolecularWeightValue.get"
    else:  # a tree without them (a stream's branch): the command refuses before HYSYS
        assert [p.split(" ")[0] for p in problems] == [
            "fluid_package.Components.Item", "component.MolecularWeightValue"
        ]


def test_the_source_is_the_registry_s_own_id_of_the_verified_entry():
    suffixed = {ac.MOLECULAR_WEIGHT_MEMBER: "component.MolecularWeightValue.get.2"}
    assert ac.weights_source(StandInRegistry(ac.MOLECULAR_WEIGHT_PATH, suffixed)) == (
        "component.MolecularWeightValue.get.2"
    )


def test_an_unreadable_registry_is_a_refusal_not_a_traceback(tmp_path, capsys, monkeypatch):
    from sketch2sim.optim.hysys import com_facts

    run, answers = chain_folder(tmp_path)
    forbid_real_session(monkeypatch)

    def unreadable(*args, **kwargs):
        raise com_facts.RegistryError("a probe id the loader does not know")

    monkeypatch.setattr(com_facts, "load_registry", unreadable)
    assert ac.main(gate_args(tmp_path, run, answers)) == ac.EXIT_REFUSED
    out = capsys.readouterr().out
    assert "refused: molecular weights not verified: the registry cannot be read: RegistryError" in out
    assert not (run / "accept").exists() and not (tmp_path / "logs" / "notes_A").exists()


def test_weights_unverified_names_each_member_of_the_path_that_the_registry_lacks():
    path = ac.MOLECULAR_WEIGHT_PATH
    assert ac.weights_unverified(StandInRegistry(path)) == []
    assert ac.weights_unverified(StandInRegistry(path[:2])) == [
        "fluid_package.Components.Item (get) is not verified: not recorded",
        "component.MolecularWeightValue (get) is not verified: not recorded",
    ]


def test_the_command_refuses_before_hysys_while_the_weights_are_not_verified(
    tmp_path, capsys, monkeypatch
):
    run, answers = chain_folder(tmp_path)
    stand_in_registry(monkeypatch, ac.MOLECULAR_WEIGHT_PATH[:3])
    forbid_real_session(monkeypatch)
    assert ac.main(gate_args(tmp_path, run, answers)) == ac.EXIT_REFUSED
    out = capsys.readouterr().out
    assert "refused: molecular weights not verified: component.MolecularWeightValue (get)" in out
    assert not (run / "accept").exists() and not (tmp_path / "logs" / "notes_A").exists()


def test_with_the_weights_path_verified_the_command_goes_on_to_its_other_checks(
    tmp_path, capsys, monkeypatch
):
    run, answers = chain_folder(tmp_path)
    stand_in_registry(monkeypatch, ac.MOLECULAR_WEIGHT_PATH)
    forbid_real_session(monkeypatch)
    for built in (run / "loop").rglob("built.hsc"):
        built.unlink()  # so the command stops at its inputs, before the light gate
    assert ac.main(gate_args(tmp_path, run, answers)) == ac.EXIT_REFUSED
    out = capsys.readouterr().out
    assert "refused:" in out and ac.MW_NOT_VERIFIED not in out
    assert not (tmp_path / "logs" / "notes_A").exists()


class FakeComponent:
    def __init__(self, value, session):
        self.value, self.session = value, session

    @property
    def MolecularWeightValue(self):
        assert self.session.inside, "a weight read outside the session's deadline"
        if isinstance(self.value, BaseException):
            raise self.value
        return self.value


class FakeWeightSession:
    """The path ``case.BasisManager.FluidPackages.Item(0).Components.Item(name)
    .MolecularWeightValue`` and the session's deadline, as the live reader uses them.
    ``table``: each component's value (or the error its member raises); a name not in it
    is refused as HYSYS refuses a name it lacks (a plain COM error); ``item_errors``: the
    error that ``Item`` raises for a name; ``deadline_error``: what the deadline raises as
    its block ends (a timeout after its kill)."""

    def __init__(self, table, *, item_errors=None, deadline_error=None):
        import types

        self.table, self.item_errors = dict(table), dict(item_errors or {})
        self.deadline_error = deadline_error
        self.asked, self.deadlines, self.inside = [], [], False
        package = types.SimpleNamespace(Components=types.SimpleNamespace(Item=self._item))
        self.case = types.SimpleNamespace(
            BasisManager=types.SimpleNamespace(
                FluidPackages=types.SimpleNamespace(Item=lambda i: package if i == 0 else None)
            )
        )

    def _item(self, name):
        assert self.inside, "a component read outside the session's deadline"
        self.asked.append(name)
        if name in self.item_errors:
            raise self.item_errors[name]
        if name not in self.table:
            raise fake.FakeComError(fake.E_INVALIDARG)
        return FakeComponent(self.table[name], self)

    @contextlib.contextmanager
    def deadline(self, seconds):
        self.deadlines.append(seconds)
        self.inside = True
        try:
            yield
        finally:
            self.inside = False
        if self.deadline_error is not None:
            raise self.deadline_error


def live_reader(session, monkeypatch, **kwargs):
    stand_in_registry(monkeypatch, ac.MOLECULAR_WEIGHT_PATH)
    plan = ac.lookup_plan_for(places(), [])
    return ac.LiveReader(session, places(), plan, **kwargs)


def test_the_live_reader_reads_each_weight_through_the_verified_path_inside_the_deadline(monkeypatch):
    session = FakeWeightSession({"Comp-A": 40.0, "Comp-B": 60.0})
    reader = live_reader(session, monkeypatch, read_s=7.0)
    weights, source = reader.molecular_weights(["Comp-A", "Comp-B"])
    assert weights == {"Comp-A": 40.0, "Comp-B": 60.0}
    assert source == "component.MolecularWeightValue.get"  # the registry entry's id
    assert session.asked == ["Comp-A", "Comp-B"] and session.deadlines == [7.0]


def test_the_live_reader_refuses_on_its_own_while_the_registry_lacks_the_path(monkeypatch):
    session = FakeWeightSession({"Comp-A": 40.0})
    reader = live_reader(session, monkeypatch)
    stand_in_registry(monkeypatch, ac.MOLECULAR_WEIGHT_PATH[:3])
    with pytest.raises(ac.AcceptanceError, match="molecular weights not verified: component.MolecularWeightValue"):
        reader.molecular_weights(["Comp-A"])
    assert session.asked == [] and session.deadlines == []


@pytest.mark.parametrize(
    "value",
    [-32767.0, 0.0, float("nan"), float("inf"), "not a number", None],
    ids=["empty", "zero", "nan", "inf", "text", "none"],
)
def test_a_value_that_is_no_weight_is_left_out_and_the_claim_then_mismatches(value, monkeypatch):
    session = FakeWeightSession({"Comp-A": 40.0, "Comp-B": value})
    weights, _ = live_reader(session, monkeypatch).molecular_weights(["Comp-A", "Comp-B"])
    assert weights == {"Comp-A": 40.0}
    assert ac.weight_problems(claim(), weights) == [
        "molecular weight of 'Comp-B': not read from HYSYS"
    ]


def test_a_component_the_package_does_not_hold_is_left_out(monkeypatch):
    session = FakeWeightSession({"Comp-A": 40.0})  # Comp-B: a plain COM refusal of Item
    weights, _ = live_reader(session, monkeypatch).molecular_weights(["Comp-A", "Comp-B"])
    assert weights == {"Comp-A": 40.0} and session.asked == ["Comp-A", "Comp-B"]


@pytest.mark.parametrize(
    "error",
    [
        fake.FakeComError(fake.RPC_S_CALL_FAILED),
        fake.FakeComError(-2147418111),  # RPC_E_CALL_REJECTED: the server is busy
        fake.FakeComError(fake.DISP_E_EXCEPTION, None, (0, None, None, None, 0, fake.RPC_S_SERVER_UNAVAILABLE)),
        AttributeError("Components.Item"),
        RuntimeError("not a COM error"),
    ],
    ids=["call-failed", "rejected", "scode-unavailable", "attribute", "other"],
)
def test_a_lost_or_busy_server_at_a_component_ends_the_check_with_no_verdict(error, monkeypatch):
    session = FakeWeightSession({"Comp-A": 40.0, "Comp-B": 60.0}, item_errors={"Comp-B": error})
    with pytest.raises(type(error)):
        live_reader(session, monkeypatch).molecular_weights(["Comp-A", "Comp-B"])


@pytest.mark.parametrize(
    "error", [AttributeError("Item.MolecularWeightValue"), fake.FakeComError(fake.E_FAIL)], ids=["member", "com"]
)
def test_an_error_of_the_weight_member_ends_the_check_with_no_verdict(error, monkeypatch):
    session = FakeWeightSession({"Comp-A": 40.0, "Comp-B": error})
    with pytest.raises(type(error)):
        live_reader(session, monkeypatch).molecular_weights(["Comp-A", "Comp-B"])


def test_the_weights_are_not_read_once_the_wall_deadline_is_spent(monkeypatch):
    import time

    session = FakeWeightSession({"Comp-A": 40.0, "Comp-B": 60.0})
    reader = live_reader(session, monkeypatch, deadline_at=time.monotonic() - 1.0)
    with pytest.raises(ac.CheckDeadline):
        reader.molecular_weights(["Comp-A", "Comp-B"])
    assert session.asked == [] and session.deadlines == []


@pytest.mark.parametrize(
    ("known", "vector", "expected", "status"),
    [
        (True, (0.97, 0.03), 0.97, "pass"),
        (False, (-32767.0, -32767.0), None, "not measured"),  # an unknown stream's empty vector
        (True, (-32767.0, 0.5), None, "not measured"),  # no fraction between 0 and 1
        (None, (0.9, 0.1), 0.9, "fail"),  # not among the streams read: its own IsKnown decides
    ],
    ids=["known", "unknown", "empty", "not-read-yet"],
)
def test_m6_reads_the_product_fraction_only_of_a_known_stream(known, vector, expected, status, monkeypatch):
    # review of a25bf52, nit 5: on copy (c) the product stream has no flow
    import types

    p = places()
    stream = types.SimpleNamespace(
        MolarFlow=types.SimpleNamespace(IsKnown=True if known is None else known),
        ComponentMolarFractionValue=vector,
    )
    reader = live_reader(FakeWeightSession({}), monkeypatch)
    reader.lookup = lambda kind, name: stream if (kind, name) == ("stream", p.product_stream) else None
    streams = {} if known is None else {p.product_stream: {"MolarFlow": {"known": known, "value": None}}}
    assert p.component_order.index(p.product_component) == 0 and p.purity == 0.95
    value = reader.product_fraction(p, ac.Reading(streams=streams))
    assert value == expected
    m6 = ac.benchmark(ac.Reading(product_fraction=value), p, GATE_OK, BASIS)[5]
    assert m6["id"] == "M6" and m6["status"] == status


def test_a_timeout_in_the_weights_block_ends_the_command_with_no_verdict(tmp_path, capsys, monkeypatch):
    from sketch2sim.optim.hysys import session as hs

    run, answers = chain_folder(tmp_path)
    stand_in_registry(monkeypatch, ac.MOLECULAR_WEIGHT_PATH)
    killed = hs.SessionTimeout("no answer within 120 s: PID 1 killed")
    session = FakeWeightSession(dict(WEIGHTS), deadline_error=killed)
    factory = lambda s, places_, plan: ac.LiveReader(session, places_, plan)  # noqa: E731
    assert ac.main(gate_args(tmp_path, run, answers), reader_factory=factory) == ac.EXIT_SESSION
    assert "session error: SessionTimeout" in capsys.readouterr().out
    [folder] = (run / "accept").iterdir()
    assert not (folder / "acceptance.json").exists() and session.asked == list(WEIGHTS)


def test_a_timeout_or_a_lost_server_at_the_save_and_reopen_gives_no_verdict(tmp_path):
    from sketch2sim.optim.hysys import session as hs

    run, answers = chain_folder(tmp_path)
    inputs = ac.find_inputs(run, answers)
    for n, error in enumerate((hs.SessionTimeout("stand-in"), fake.FakeComError(fake.RPC_S_SERVER_UNAVAILABLE))):
        with pytest.raises(type(error)):
            ac.run_check(inputs=inputs, reader=StandInReader(reopen_error=error),
                         out_dir=run / "accept" / f"x{n}", run_id=f"x{n}", bench=False, code_commit=None)
    # HYSYS that cannot save or reopen the case itself is B5's failure: a verdict
    code = ac.run_check(inputs=inputs, reader=StandInReader(reopen_error=fake.FakeComError(fake.E_FAIL)),
                        out_dir=run / "accept" / "y", run_id="y", bench=False, code_commit=None)
    assert code == ac.EXIT_NOT_ACCEPTED


def test_the_command_under_the_light_gate_with_a_stand_in_reader(tmp_path, capsys):
    run, answers = chain_folder(tmp_path)
    readers = []

    def factory(session, places_, plan):
        readers.append(StandInReader())
        return readers[-1]

    assert ac.main(gate_args(tmp_path, run, answers), reader_factory=factory) == ac.EXIT_ACCEPTED
    out = capsys.readouterr().out
    assert "ACCEPTED: yes" in out and "SEARCHABLE: yes" in out and "unchanged" in out
    [folder] = (run / "accept").iterdir()
    assert (folder / "acceptance.json").is_file() and (folder / "work" / "built_copy.hsc").is_file()
    assert not (tmp_path / "logs" / "notes_A" / "HYSYS_IN_USE_A-S1.md").exists()


def test_the_command_refuses_missing_inputs_and_a_foreign_marker(tmp_path, capsys):
    run, answers = chain_folder(tmp_path, bench=True)
    factory = lambda session, places_, plan: StandInReader()  # noqa: E731
    assert ac.main(gate_args(tmp_path, run, answers), reader_factory=factory) == ac.EXIT_REFUSED
    assert "write log is missing" in capsys.readouterr().out
    foreign = tmp_path / "logs" / "notes_B" / "HYSYS_IN_USE_B-S1.md"
    foreign.parent.mkdir(parents=True)
    foreign.write_text("busy", encoding="utf-8")
    assert ac.main(gate_args(tmp_path, run, answers, "--bench"), reader_factory=factory) == ac.EXIT_REFUSED
    assert "another run holds HYSYS" in capsys.readouterr().out


# -- C-R's request 5 (amendment 21A, 21A.5): the checker's marker and what it leaves behind --


def marker_args(tmp_path, run, answers, marker_name, *extra):
    args = gate_args(tmp_path, run, answers, *extra)
    args[args.index("--marker") + 1] = str(tmp_path / "logs" / "notes_C" / marker_name)
    return args


def test_the_checkers_marker_names_the_stream_that_runs_it(tmp_path, capsys):
    run, answers = chain_folder(tmp_path)
    seen = []

    def factory(session, places_, plan):
        [marker] = (tmp_path / "logs" / "notes_C").iterdir()  # the one marker of this check
        seen.append(marker.read_text(encoding="utf-8"))
        return StandInReader()

    args = marker_args(tmp_path, run, answers, "HYSYS_IN_USE_C-R.md")
    assert ac.main(args, reader_factory=factory) == ac.EXIT_ACCEPTED
    assert "- stream: C-R" in seen[0] and "A-S1" not in seen[0].splitlines()[0]
    # a --stream that contradicts the marker's name, or a marker that names no stream
    assert ac.main([*args, "--stream", "A-S1"], reader_factory=factory) == ac.EXIT_REFUSED
    assert "is not the stream of the marker" in capsys.readouterr().out
    odd = marker_args(tmp_path, run, answers, "busy.md")
    assert ac.main(odd, reader_factory=factory) == ac.EXIT_REFUSED
    assert "names no stream" in capsys.readouterr().out
    assert ac.main([*odd, "--stream", "C-R"], reader_factory=factory) == ac.EXIT_ACCEPTED


class StandInTable:
    """A process table for the census (``hysys.processes``): AspenHysys.exe PIDs with
    their thread counts; the laptop's two dead entries hold no thread."""

    def __init__(self):
        self.procs = {16716: 0, 24848: 0}

    def listed(self):
        return frozenset(self.procs)

    def entries(self, pids):
        from sketch2sim.optim.hysys.processes import Entry

        return {p: Entry(self.procs[p]) for p in pids if p in self.procs}


class StandInSession:
    """The checker's HYSYS session, as its live path uses it: ``quit_error`` makes the
    session keep its own process id (it could not end it); ``stray`` is an AspenHysys.exe
    that appears and stays after the quit."""

    open_timeout_s = 60.0

    def __init__(self, table, *, quit_error=None, stray=None):
        self.table, self.quit_error, self.stray, self.own_pid = table, quit_error, stray, None

    def start(self):
        self.own_pid = 4242
        self.table.procs[4242] = 40

    @contextlib.contextmanager
    def deadline(self, seconds):
        yield

    def open(self, path):
        self.opened = Path(path)

    def quit(self):
        if self.quit_error is not None:
            raise self.quit_error
        self.table.procs.pop(self.own_pid, None)
        self.own_pid = None
        if self.stray is not None:
            self.table.procs[self.stray] = 12


@pytest.mark.parametrize(
    ("quit_error", "stray", "left"),
    [(None, None, None), (RuntimeError("HYSYS did not end"), None, "4242"), (None, 5151, "5151")],
    ids=["clean", "quit-failed", "stray-hysys"],
)
def test_a_hysys_the_check_leaves_behind_keeps_the_marker(tmp_path, capsys, quit_error, stray, left):
    run, answers = chain_folder(tmp_path)
    table = StandInTable()
    session = StandInSession(table, quit_error=quit_error, stray=stray)
    marker = tmp_path / "logs" / "notes_A" / "HYSYS_IN_USE_A-S1.md"
    code = ac.main(
        gate_args(tmp_path, run, answers),
        reader_factory=lambda s, p, pl: StandInReader(),
        make_session=lambda: session,
        processes=table,
    )
    if left is None:
        assert code == ac.EXIT_ACCEPTED and not marker.exists()
        return
    assert code == ac.EXIT_LEFT_BEHIND
    text = marker.read_text(encoding="utf-8")  # the marker stays, and says why
    assert "HYSYS LEFT BEHIND" in text and left in text
    assert not list((run / "accept").glob("*/acceptance.json"))  # no verdict is published


def test_the_module_holds_no_case_token():
    text = Path(ac.__file__).read_text(encoding="utf-8")
    for token in ("cs4", "HDA", "Benzene", "Toluene", "T-101", "R-101", "H-101", "run 6", "run6"):
        assert token not in text, token


# == the review of 2 Dec (task 2, point 6): findings 1 to 5 ====================================


def test_a_unit_that_d0_removed_as_a_logged_change_is_not_looked_for():
    d0 = copy.deepcopy(D0)
    d0["completion"] = {"substitute_units": [{"unit_id": "H-1", "removed": {"units": ["H-1", "BURNER-1"]}}]}
    view = {"units_unit_view": VIEW["units_unit_view"] + [{"unit_id": "BURNER-1"}]}
    found = ac.places_from(d0, view, ANSWERS)
    assert found.problems["B3"] == () and found.removed_units == ("BURNER-1",)
    line = ac.line_b3(good_reading(), found)
    assert line.passed and line.read["removed_by_d0"] == ["BURNER-1"]
    assert ac.places_from(D0, view, ANSWERS).problems["B3"]  # not logged: B3 fails


def test_the_purity_spec_may_draw_upstream_of_the_product_and_the_pin_may_name_its_draw():
    d0 = copy.deepcopy(D0)
    d0["handle_table"]["streams"]["S-prod"] = {"hysys_name": "Product"}  # after a product cooler
    answers = {"product": {"stream": "S-prod", "component": "Comp-A", "purity": {"value": 0.95, "basis": "mole"}}}
    found = ac.places_from(d0, VIEW, answers)
    [column] = found.columns
    assert (column.purity_spec, column.purity_draw) == ("Top Fraction", "Top")
    product = {"stream": "Product", "component": "Comp-A"}
    at_draw = claim(product=product, products=["Product"], pin={"stream": "Top", "component": "Comp-A", "value": 0.95})
    assert [p for p in ac.claim_problems(at_draw, found) if p.startswith("pin")] == []
    elsewhere = claim(product=product, products=["Product"], pin={"stream": "Bottom", "component": "Comp-A", "value": 0.95})
    assert [p for p in ac.claim_problems(elsewhere, found) if p.startswith("pin")]
    two = copy.deepcopy(d0)
    two["columns"]["C-1"]["specs"].append({"name": "Bottom Fraction", "type": "clmcompfracspec", "component": ["Comp-A"]})
    assert ac.places_from(two, VIEW, answers).columns[0].purity_spec is None  # not one: B4 fails


def test_seconds_left_cuts_each_block_to_the_wall_deadline():
    import time

    assert ac.seconds_left(None, 120) == 120.0
    assert ac.seconds_left(time.monotonic() + 1000, 120) == 120.0
    assert 0 < ac.seconds_left(time.monotonic() + 10, 120) <= 10
    with pytest.raises(ac.CheckDeadline):
        ac.seconds_left(time.monotonic() - 1, 120)


def test_the_wall_deadline_ends_the_check_without_a_verdict(tmp_path, capsys):
    run, answers = chain_folder(tmp_path)

    class Late(StandInReader):
        def read(self, places_):
            raise ac.CheckDeadline("the wall deadline of the check is reached")

    assert ac.main(gate_args(tmp_path, run, answers), reader_factory=lambda s, p, q: Late()) == ac.EXIT_DEADLINE
    assert "no verdict" in capsys.readouterr().out
    [folder] = (run / "accept").iterdir()
    assert not (folder / "acceptance.json").exists()
    assert not (tmp_path / "logs" / "notes_A" / "HYSYS_IN_USE_A-S1.md").exists()


@pytest.mark.parametrize(("error", "code"), [("StartRefused", 3), ("SessionTimeout", 4), ("SessionError", 4)])
def test_a_session_failure_has_its_own_exit_code(tmp_path, capsys, error, code):
    from sketch2sim.optim.hysys import session as hs

    run, answers = chain_folder(tmp_path)

    class Broken(StandInReader):
        def read(self, places_):
            raise getattr(hs, error)("stand-in")

    assert (ac.EXIT_START, ac.EXIT_SESSION) == (3, 4)
    assert ac.main(gate_args(tmp_path, run, answers), reader_factory=lambda s, p, q: Broken()) == code


def test_a_refusal_while_the_light_gate_is_set_up_is_exit_2(tmp_path, capsys, monkeypatch):
    from sketch2sim.optim import run_search as rs

    run, answers = chain_folder(tmp_path)

    def refuse(fork):
        raise rs._Refused(rs.EXIT_ERROR, "light gate: protected file(s) missing: ['x']")

    monkeypatch.setattr(rs, "default_protected", refuse)
    argv = [
        "--run-folder", str(run), "--answers", str(answers),
        "--marker", str(tmp_path / "logs" / "notes_A" / "HYSYS_IN_USE_A-S1.md"),
        "--deadline-min", "30", "--fork-root", str(tmp_path),
    ]
    assert ac.main(argv, reader_factory=lambda s, p, q: StandInReader()) == ac.EXIT_REFUSED
    assert "refused: light gate: protected file(s) missing" in capsys.readouterr().out


@pytest.mark.parametrize("code", [8, 9, 11])
def test_without_a_verdict_the_record_stays_pending(tmp_path, code):
    pending = tmp_path / ac.PENDING_FILE
    pending.write_text(json.dumps({"case": {"path": None, "sha256": None}}), encoding="utf-8")
    assert ac.finish_record(pending, tmp_path / "acceptance.json", code) == code
    assert pending.is_file() and not (tmp_path / "acceptance.json").exists()


def test_a_verdict_makes_the_record_final_unless_the_case_changed(tmp_path):
    case = tmp_path / "accepted.hsc"
    case.write_bytes(b"case")
    pending = tmp_path / ac.PENDING_FILE
    pending.write_text(json.dumps({"case": {"path": str(case), "sha256": ac.sha256_file(case)}}), encoding="utf-8")
    assert ac.finish_record(pending, tmp_path / "acceptance.json", ac.EXIT_ACCEPTED) == ac.EXIT_ACCEPTED
    assert (tmp_path / "acceptance.json").is_file() and not pending.exists()
    pending.write_text(json.dumps({"case": {"path": str(case), "sha256": "0" * 64}}), encoding="utf-8")
    assert ac.finish_record(pending, tmp_path / "again.json", ac.EXIT_NOT_ACCEPTED) == ac.EXIT_ERROR
    assert pending.is_file() and not (tmp_path / "again.json").exists()


# == amendment 20, 20.2.2, point 10: lines B3 and B4 on a case folded in the preferred form ==


def test_lines_b3_and_b4_hold_on_a_case_folded_in_the_preferred_form():
    # After the fold of a drawn reflux return in the preferred form (point 4) only the returned
    # stream is gone: the tee T-1 keeps its handle, so B3 finds every unit of the folded step
    # 7; the sheet's product is the tee's onward stream, a stream of the D0 record, so B4
    # holds. SYNTHETIC ids, a stand-in of a folded record: the tee left with one outlet.
    d0 = copy.deepcopy(D0)
    d0["handle_table"]["units"]["T-1"] = {"hysys_name": "Tee", "type": "teeop"}
    d0["handle_table"]["streams"]["S-on"] = {"hysys_name": "Onward"}
    d0["structure_operations"] = {
        **OPERATIONS,
        "Tee": {"type": "teeop", "feeds": ["Top"], "products": ["Onward"], "energy": []},
    }
    folded_view = {"units_unit_view": VIEW["units_unit_view"] + [{"unit_id": "T-1"}]}
    answers = {"product": {**ANSWERS["product"], "stream": "S-on"}}
    found = ac.places_from(d0, folded_view, answers)
    assert found.problems == {"B3": (), "B4": ()} and found.product_stream == "Onward"
    reading = good_reading()
    reading.operations["Tee"] = "teeop"
    reading.streams["Onward"] = stream(60.0, 120.0, 4.0)
    assert ac.line_b3(reading, found).passed and ac.line_b4(reading, found).passed
    # the control: a tee without its handle (as the fallback form, which removes the tee,
    # would leave it) fails B3
    gone = copy.deepcopy(d0)
    del gone["handle_table"]["units"]["T-1"]
    assert not ac.line_b3(reading, ac.places_from(gone, folded_view, answers)).passed


def test_b5_names_each_value_unknown_before_and_after_the_reopen():
    # amendment 21A, 21A.6, R11: a value unknown on both sides is not compared, and B5's
    # detail names it (it passed without a word before)
    before = good_reading()
    before.streams["Feed"]["Temperature"].update(known=False)
    after = copy.deepcopy(before)
    line = ac.line_b5(before, after, places())
    assert line.passed, line.detail
    assert "unknown before and after, so not compared: Feed.Temperature" in line.detail
    assert line.read["unknown_both"] == ["Feed.Temperature"]
    assert ac.line_b5(good_reading(), good_reading(), places()).read["unknown_both"] == []


def test_a_column_or_a_recycle_that_the_case_lacks_reads_as_absent(monkeypatch):
    # amendment 21A, 21A.6, R7 (2) and R8: LiveReader.read reads the case first; the D0
    # record's column and Recycle that the case lacks are never looked up and read as absent,
    # and so do the streams it lacks, so that B1, B2 and B3 fail with a verdict (13); before,
    # the lookup of a missing name ended the check with no verdict
    import types

    from sketch2sim.optim import completion_exec

    held = {name: op["type"] for name, op in OPERATIONS.items() if name not in ("Column", "RCY")}
    case_reading = types.SimpleNamespace(
        operations={name: types.SimpleNamespace(type=kind) for name, kind in held.items()},
        material_streams=("Feed", "Pumped", "Hot", "Mixed", "Out"),
        energy_streams=(),
        components=("Comp-A", "Comp-B"),
        property_package="Pkg",
    )
    monkeypatch.setattr(completion_exec, "read_case", lambda session, **kwargs: case_reading)
    session = FakeWeightSession(dict(WEIGHTS))
    session.case.Solver = types.SimpleNamespace(IsSolving=False)
    reader = live_reader(session, monkeypatch)
    asked = []

    def lookup(kind, name):
        asked.append((kind, name))
        variable = types.SimpleNamespace(IsKnown=True, GetValue=lambda unit: 1.0)
        return types.SimpleNamespace(Temperature=variable, Pressure=variable, MolarFlow=variable)

    reader.lookup = lookup
    reading = reader.read(places(), benchmark_reads=False)
    assert "Column" not in reading.columns and "RCY" not in reading.recycles
    assert {kind for kind, _ in asked} == {"stream"} and ("stream", "Top") not in asked
    assert reading.streams["Top"]["MolarFlow"] == {"known": False, "value": None}
    assert reading.product_fraction is None
    p = places()
    assert not ac.line_b1(reading, p).passed and not ac.line_b2(reading, p).passed
    assert "'Column' is not in the case" in ac.line_b3(reading, p).detail


# -- R6: the claim's energy streams and extra reads against the D0 record -------------------------
# (amendment 23, 23.1, point 3: Haochen's point 3 of 3 Dec, about 00:01, the outside reviewer's
# R6; the three rules as the advising session ruled them at about 00:30, 23.11, item 3;
# ACCEPTANCE.md, section 4, point 3)


def d0_as_stage_d0_writes_it():
    """The D0 record as stage D0 writes it: the column's operation names no condenser or
    reboiler energy stream, because D0 runs before the column is built (23.11, item 3)."""
    d0 = copy.deepcopy(D0)
    d0["structure_operations"]["Column"]["energy"] = []
    return d0


def energy_lines(problems):
    return [p for p in problems if p.startswith("energy streams:")]


def test_r6_a_the_main_flowsheets_energy_streams_are_the_d0_records_set():
    """Rule (a): a main-flowsheet energy stream of the D0 record that the claim leaves out
    is gate_inputs_mismatch. Failing first: the checker compared no energy stream, so the
    claim passed and the gate never read that stream."""
    left_out = ac.claim_problems(claim(energy_streams=["Q-pump", "Q-c", "Q-r"]), places())
    assert left_out == ["energy streams: the claim leaves out ['Q-heat'] of the D0 record"], left_out
    result = verdict(problems=left_out)
    assert result["accepted"] is False and result["reasons"] == ["gate_inputs_mismatch"]
    assert ac.claim_problems(claim(), places()) == []


def test_r6_b_beyond_the_set_at_most_two_names_for_each_column_and_none_without_a_column():
    """Rule (b), its count (no HYSYS): beyond the main flowsheet's set, at most two names
    for each column of the D0 record (a column's condenser and reboiler, which stage D0
    cannot name), and none when the D0 record has no column; which column holds each name
    is shown by the read (the next tests). Failing first: no count."""
    p = ac.places_from(d0_as_stage_d0_writes_it(), VIEW, ANSWERS)
    assert p.energy_streams == ("Q-heat", "Q-pump") and len(p.columns) == 1
    assert ac.claim_problems(claim(), p) == []  # Q-c and Q-r: the one column's two
    three = claim(energy_streams=["Q-pump", "Q-heat", "Q-c", "Q-r", "Q-x"])
    assert energy_lines(ac.claim_problems(three, p)) == [
        "energy streams: the claim names ['Q-c', 'Q-r', 'Q-x'] beyond the D0 record's set, "
        "more than two for each of its 1 column(s)"
    ]
    no_column = d0_as_stage_d0_writes_it()
    no_column["columns"] = {}
    q = ac.places_from(no_column, VIEW, ANSWERS)
    assert energy_lines(ac.claim_problems(claim(), q)) == [
        "energy streams: the claim names ['Q-c', 'Q-r'], which no operation of the D0 record "
        "holds, and the D0 record has no column"
    ]
    assert energy_lines(ac.claim_problems(claim(energy_streams=["Q-pump", "Q-heat"]), q)) == []


def test_r6_b_each_name_beyond_the_set_is_in_one_columns_own_flowsheet_two_at_most():
    """Rule (b), after the read: each name beyond the set must be in exactly one column's
    own flowsheet, and no column may hold a third. Failing first: no such check."""
    assert ac.column_energy_problems({"Q-c": ["Column"], "Q-r": ["Column"]}) == []
    assert ac.column_energy_problems({"Q-c": ["C1"], "Q-r": ["C1"], "Q-c2": ["C2"], "Q-r2": ["C2"]}) == []
    assert ac.column_energy_problems({"Q-c": ["Column"], "Q-x": []}) == [
        "energy streams: the read finds ['Q-x'] in no column's flowsheet"
    ]
    assert ac.column_energy_problems({"Q-c": ["C1", "C2"]}) == [
        "energy streams: the read finds {'Q-c': ['C1', 'C2']} in more than one column's flowsheet"
    ]
    assert ac.column_energy_problems({"Q-a": ["C1"], "Q-b": ["C1"], "Q-c": ["C1"], "Q-d": ["C2"]}) == [
        "energy streams: the read finds ['Q-a', 'Q-b', 'Q-c'] in the flowsheet of column 'C1', more than two"
    ]
    result = verdict(problems=ac.column_energy_problems({"Q-x": []}))
    assert result["accepted"] is False and result["reasons"] == ["gate_inputs_mismatch"]


class FakeColumnSession(FakeWeightSession):
    """``case.Flowsheet.Operations.Item(column).ColumnFlowsheet.EnergyStreams.Item(name)``,
    as the lookup reaches a column's energy stream: ``held`` gives each column's energy
    streams; a name that a column's flowsheet lacks, and a column that the case lacks, are
    refused as HYSYS refuses a name it lacks (a plain COM error); ``errors`` gives the
    error that ``Item`` raises for a name."""

    def __init__(self, held, *, errors=None):
        import types

        super().__init__(dict(WEIGHTS))
        self.held, self.errors, self.asked_energy = dict(held), dict(errors or {}), []
        self.case.Flowsheet = types.SimpleNamespace(Operations=types.SimpleNamespace(Item=self._operation))

    def _operation(self, name):
        import types

        if name not in self.held:
            raise fake.FakeComError(fake.E_INVALIDARG)
        streams = types.SimpleNamespace(Item=lambda energy: self._energy(name, energy))
        return types.SimpleNamespace(ColumnFlowsheet=types.SimpleNamespace(EnergyStreams=streams))

    def _energy(self, column, name):
        assert self.inside, "a column flowsheet read outside the session's deadline"
        self.asked_energy.append((column, name))
        if name in self.errors:
            raise self.errors[name]
        if name not in self.held[column]:
            raise fake.FakeComError(fake.E_INVALIDARG)
        return ("energy stream", column, name)


def two_columns():
    p = places()
    return dataclasses.replace(
        p, columns=(p.columns[0], dataclasses.replace(p.columns[0], unit_id="C-2", name="Column2"))
    )


def test_r6_b_the_live_reader_reads_each_columns_flowsheet_and_the_gate_reaches_each_name_there():
    """Rule (b), the read: for each name beyond the set, the columns whose own flowsheet
    holds it, through the verified member ``column_flowsheet.EnergyStreams.Item`` inside
    the session's deadline; a name that a flowsheet lacks, and a column that the case
    lacks, are "not there"; afterwards the lookup reaches each name found in one column
    through that column, as the gate reads it. Failing first: no such read."""
    assert ("column_flowsheet", "EnergyStreams.Item", "get") in ac.READ_MEMBERS
    two = two_columns()
    names = ["Q-cond", "Q-reb", "Q-cond2", "Q-x"]
    session = FakeColumnSession({"Column": ("Q-cond", "Q-reb"), "Column2": ("Q-cond2",)})
    reader = ac.LiveReader(session, two, ac.lookup_plan_for(two, names), read_s=5.0)
    found = reader.column_energy(two, names)
    assert found == {"Q-cond": ["Column"], "Q-reb": ["Column"], "Q-cond2": ["Column2"], "Q-x": []}
    assert session.deadlines == [5.0]
    assert ac.column_energy_problems(found) == ["energy streams: the read finds ['Q-x'] in no column's flowsheet"]
    with session.deadline(1.0):
        assert reader.lookup("energy_stream", "Q-cond2") == ("energy stream", "Column2", "Q-cond2")
        assert reader.lookup("energy_stream", "Q-reb") == ("energy stream", "Column", "Q-reb")
    lacking = FakeColumnSession({"Column": ("Q-cond", "Q-reb")})  # the case lacks Column2: B1 fails on it
    reader = ac.LiveReader(lacking, two, ac.lookup_plan_for(two, []), read_s=5.0)
    assert reader.column_energy(two, ["Q-cond"]) == {"Q-cond": ["Column"]}
    assert lacking.asked_energy == [("Column", "Q-cond")]


@pytest.mark.parametrize(
    "error",
    [fake.FakeComError(fake.RPC_S_CALL_FAILED), AttributeError("EnergyStreams.Item")],
    ids=["lost", "attribute"],
)
def test_r6_b_a_lost_server_at_the_column_read_ends_the_check_with_no_verdict(error):
    session = FakeColumnSession({"Column": ("Q-cond",)}, errors={"Q-reb": error})
    reader = ac.LiveReader(session, places(), ac.lookup_plan_for(places(), []), read_s=5.0)
    with pytest.raises(type(error)):
        reader.column_energy(places(), ["Q-cond", "Q-reb"])
    assert session.asked_energy == [("Column", "Q-cond"), ("Column", "Q-reb")]


def test_r6_b_one_check_reads_the_column_and_a_name_it_lacks_is_a_mismatch_with_no_gate(tmp_path):
    """Rule (b) through one check: the D0 record names no condenser or reboiler; the
    claim's two names beyond its set are read in the one column's flowsheet before any
    gate; a name the read does not find there is gate_inputs_mismatch (13), its gates
    recorded as not run (amendment 21A, 21A.6, R7). Failing first: the check read no
    column flowsheet and accepted the claim."""

    def check_with(found, folder):
        folder.mkdir(parents=True, exist_ok=True)
        run, answers = chain_folder(folder)
        write(run / "d0" / "20261202T000000Z-d" / "d0_record.json", d0_as_stage_d0_writes_it())
        reader = StandInReader(found=found)
        out = run / "accept" / "20261203T030000Z-r"
        code = ac.run_check(
            inputs=ac.find_inputs(run, answers), reader=reader, out_dir=out,
            run_id=out.name, bench=False, code_commit=None, echo=lambda line: None,
        )
        return code, json.loads((out / "acceptance.json").read_text(encoding="utf-8")), reader

    code, record, reader = check_with({"Q-c": ["Column"], "Q-r": ["Column"]}, tmp_path / "found")
    assert code == ac.EXIT_ACCEPTED and record["inputs"]["inputs_check"] == "ok"
    assert reader.energy_asked == [["Q-c", "Q-r"]] and len(reader.gates) == 2
    code, record, reader = check_with({"Q-c": ["Column"]}, tmp_path / "lacking")
    assert code == ac.EXIT_NOT_ACCEPTED and record["accepted"] is False and reader.gates == []
    assert record["inputs"]["inputs_check"] == ["energy streams: the read finds ['Q-r'] in no column's flowsheet"]


def test_r6_c_the_claims_extra_reads_are_the_d0_records_read_terms():
    """Rule (c): the claim's extra reads are the D0 record's read terms (each ``read``,
    ``total``, ``parts`` item and relative ``tolerance.of`` of the invariants of
    ``completion.substitute_units`` and ``completion.add_outlets``, each once), compared by
    object, name, member, unit and components. Failing first: no comparison."""
    read = {"object": "operation", "name": "Heater", "member": "DutyValue", "unit": "kW"}
    d0 = copy.deepcopy(D0)
    d0["completion"] = {"substitute_units": [{"invariant": [{"kind": "read", "read": read}]}]}
    found = ac.places_from(d0, VIEW, ANSWERS)
    missing = ac.claim_problems(claim(), found)
    assert len(missing) == 1 and missing[0].startswith("extra reads:"), missing
    assert ac.claim_problems(claim(extra_reads=[read]), found) == []
    beyond = ac.claim_problems(claim(extra_reads=[read]), places())
    assert len(beyond) == 1 and beyond[0].startswith("extra reads:"), beyond
    other_unit = ac.claim_problems(claim(extra_reads=[dict(read, unit="MW")]), found)
    assert len(other_unit) == 1 and other_unit[0].startswith("extra reads:"), other_unit
    term = {
        "total": dict(read, name="Total"),
        "parts": [dict(read, name="Part"), read],
        "tolerance": {"rule": "relative", "of": dict(read, name="Scale")},
    }
    d0["completion"] = {
        "substitute_units": [{"invariant": [term, {"read": read}]}],
        "add_outlets": [{"invariant": [{"read": dict(read, name="Outlet", components=["Comp-A"])}]}],
    }
    assert [(r[1], r[4]) for r in ac.d0_reads(d0)] == [
        ("Total", None), ("Part", None), ("Heater", None), ("Scale", None), ("Outlet", ("Comp-A",))
    ]
    absolute = dict(term, tolerance={"rule": "absolute", "of": dict(read, name="Scale")})
    d0["completion"] = {"substitute_units": [{"invariant": [absolute]}]}
    assert [r[1] for r in ac.d0_reads(d0)] == ["Total", "Part", "Heater"]


def test_d0_reads_holds_the_bench_paths_invariant_reads_on_the_same_records():
    """The advising session's ruling of 3 Dec, about 03:27 (R6 (c), item 3 (b)): the checker's
    ``acceptance.d0_reads`` (on the raw D0 record) and the bench path's
    ``specification.invariant_reads`` (on the record as ``specification.read_d0_record`` reads
    it) give the same read terms in the same order, on the same records: cs4's tracked sample
    with its terms (two substitutions and one added outlet, 8 reads) and the same record with
    no invariant term, so that the two derivations cannot drift apart. A guard of present
    code, not a failing-first test. A PART TEST ON BENCH INPUT (RULES.md rule 21):
    ``specification`` is the bench module of D1 and the sample is cs4's; the chain's builder
    works its terms out with a walk of its own (amendment 25)."""
    from sketch2sim.optim import specification as spec

    path = Path(__file__).parent / "fixtures" / "cs4" / "d0_record_sample.json"
    record = json.loads(path.read_text(encoding="utf-8"))

    def bench(raw):
        return tuple(ac.read_key(r) for r in spec.invariant_reads(spec.read_d0_record(raw)))

    with_terms = ac.d0_reads(record)
    assert len(with_terms) == 8 and with_terms == bench(record)
    bare = copy.deepcopy(record)
    for block in ("substitute_units", "add_outlets"):
        for item in bare["completion"][block]:
            item["invariant"] = []
    assert ac.d0_reads(bare) == () == bench(bare)


# -- open point 16 of STRUCTURE.md: B3 judges each outlet that D0 added ----------------------------
# (Haochen's word of 4 Dec, through the advising session's start word of 13:01; A-S1's proposal
# of 3 Dec, 06:01.) The item is the one that D0's own code writes (completion.AddedOutlet), on the
# made-up flowsheet: the vessel "Bed" gets the outlet "Bed Vent" beside its drawn outlet "Out".

OUTLET_TERM = "R-1:VapourProduct:no_flow"
OUT_FLOW = 10.0


def outlet_item():
    from sketch2sim.optim import completion

    return completion.AddedOutlet(
        unit_id="R-1", unit_name="Bed", port="VapourProduct", outlet="vapour",
        hysys_name="Bed Vent", drawn="Out",
    ).record()


FACTOR = outlet_item()["invariant"][1]["tolerance"]["factor"]
TAU = FACTOR * OUT_FLOW


def d0_with_outlet(item=None):
    d0 = copy.deepcopy(D0)
    d0["structure_operations"]["Bed"]["products"] = ["Out", "Bed Vent"]
    d0["completion"] = {"add_outlets": [item if item is not None else outlet_item()]}
    return d0


def outlet_places():
    return ac.places_from(d0_with_outlet(), VIEW, ANSWERS)


def outlet_reading(vent, out=OUT_FLOW):
    """The good reading with the drawn outlet's flow ``out`` and the added outlet's ``vent``
    (None: not known)."""
    reading = good_reading()
    reading.streams["Out"] = stream(150.0, 200.0, out)
    reading.streams["Bed Vent"] = stream(150.0, 200.0, vent)
    return reading


def test_the_places_hold_each_outlet_that_d0_added_with_its_term():
    p = outlet_places()
    assert p.outlets == (ac.OutletPlace(OUTLET_TERM, "R-1", "Bed Vent", "Out", FACTOR),)
    assert p.problems["B3"] == () and FACTOR == 1e-6
    assert places().outlets == ()  # no add_outlets item: no outlet, B3 as before


def test_b3_fails_an_added_outlet_above_tau_and_passes_one_within_it():
    """Failing first: B3 judged only the units, so a vent at twice tau was accepted."""
    above = verdict(before=outlet_reading(2 * TAU), places_=outlet_places())
    b3 = line(above, "B3")
    assert above["accepted"] is False and above["exit"] == ac.EXIT_NOT_ACCEPTED == 13
    assert b3["passed"] is False and b3["detail"].startswith(f"{OUTLET_TERM}: 'Bed Vent' flows")
    assert f"above tau = {TAU!r} kgmole/h" in b3["detail"]
    assert all(line(above, other)["passed"] for other in ("B1", "B2", "B4"))
    assert b3["read"]["outlets"] == [
        {
            "term": OUTLET_TERM, "outlet": "Bed Vent", "flow": 2 * TAU, "drawn": "Out",
            "drawn_flow": OUT_FLOW, "factor": FACTOR, "tau": TAU, "unit": "kgmole/h",
            "passed": False,
        }
    ]
    for vent in (TAU / 2, 0.0, TAU):
        within = verdict(before=outlet_reading(vent), places_=outlet_places())
        assert within["accepted"] is True and within["exit"] == 0, vent
        b3 = line(within, "B3")
        assert b3["read"]["outlets"][0]["passed"] is True and b3["read"]["outlets"][0]["flow"] == vent
        assert b3["detail"] == (
            "every unit of the fork record is present; every outlet that D0 added flows within tau"
        )
    # a case whose D0 record adds no outlet: B3's read and words as before
    assert "outlets" not in line(verdict(), "B3")["read"]
    assert line(verdict(), "B3")["detail"] == "every unit of the fork record is present"


@pytest.mark.parametrize(
    ("vent", "out", "words"),
    [
        (None, OUT_FLOW, "the flow of 'Bed Vent' is not known"),
        (-32767.0, OUT_FLOW, "the flow of 'Bed Vent' is not known"),
        (0.0, None, "the drawn outlet 'Out' has no known flow, so tau is not formed"),
        (0.0, -32767.0, "the drawn outlet 'Out' has no known flow, so tau is not formed"),
        (0.0, 0.0, "tau = 1e-06 x |0.0| kgmole/h is not above 0: the drawn outlet 'Out' does not flow"),
    ],
)
def test_b3_fails_an_unknown_flow_and_a_drawn_outlet_that_does_not_flow(vent, out, words):
    """Failing first, as above: B3 read neither flow. An unknown read (not known, or HYSYS's
    empty value -32767) fails the term, and so does a drawn outlet with no flow, as tau is
    then not above 0 (``variables.outlet_tolerance`` refuses such a tau for the search)."""
    result = verdict(before=outlet_reading(vent, out), places_=outlet_places())
    b3 = line(result, "B3")
    assert result["exit"] == ac.EXIT_NOT_ACCEPTED and b3["passed"] is False
    assert f"{OUTLET_TERM}: {words}" in b3["detail"], b3["detail"]
    assert b3["read"]["outlets"][0]["passed"] is False


def test_b5_judges_the_added_outlet_again_after_the_reopen():
    result = verdict(
        before=outlet_reading(TAU / 2), after=outlet_reading(2 * TAU), places_=outlet_places()
    )
    assert line(result, "B3")["passed"] is True
    b5 = line(result, "B5")
    assert b5["passed"] is False and result["exit"] == ac.EXIT_NOT_ACCEPTED
    assert f"after the reopen B3: {OUTLET_TERM}: 'Bed Vent' flows" in b5["detail"]


def test_an_added_outlet_whose_term_b3_cannot_judge_fails_b3():
    def changed(change):
        item = outlet_item()
        change(item)
        return ac.places_from(d0_with_outlet(item), VIEW, ANSWERS)

    no_term = changed(lambda i: i.update(invariant=[t for t in i["invariant"] if t["kind"] != "read"]))
    assert no_term.outlets == ()
    assert no_term.problems["B3"] == (
        "add_outlets.0 (R-1:VapourProduct): 0 no-flow terms (kind read, form zero, when every_point), not one",
    )
    absolute = changed(lambda i: i["invariant"][1].update(tolerance={"rule": "absolute", "value": 1e-6}))
    assert "its tolerance is not relative" in absolute.problems["B3"][0]
    no_factor = changed(lambda i: i["invariant"][1]["tolerance"].update(factor=0))
    assert "its factor 0 is not a finite number above 0" in no_factor.problems["B3"][0]
    other = changed(lambda i: i["invariant"][1]["read"].update(member="MassFlow"))
    assert "its read is not the added outlet's MolarFlow in kgmole/h" in other.problems["B3"][0]
    for p in (no_term, absolute, no_factor, other):
        result = verdict(before=outlet_reading(0.0), places_=p)
        assert line(result, "B3")["passed"] is False and result["exit"] == ac.EXIT_NOT_ACCEPTED


@pytest.mark.parametrize(
    "change, words",
    [
        (lambda t: t.update(when=["base_case"]), "0 no-flow terms (kind read, form zero, when every_point), not one"),
        (lambda t: t["read"].update(components=[]), "its read is not the added outlet's MolarFlow in kgmole/h"),
        (lambda t: t["tolerance"]["of"].update(components=[]), "its tolerance is not relative to a stream's MolarFlow"),
        (lambda t: t.pop("id"), "it has no id"),
        (lambda t: t["tolerance"].update(factor=10**400), "is not a finite number above 0"),
        # 107.1, item 3 (d): a factor written as text is no number
        (lambda t: t["tolerance"].update(factor="1e-06"), "its factor '1e-06' is not a finite number above 0"),
    ],
    ids=["no_every_point", "read_components", "of_components", "no_id", "factor_too_large", "factor_as_text"],
)
def test_b3_holds_the_term_as_the_writer_of_the_search_entry_does(change, words):
    """Failing first (A-S1's review of 4 Dec, B3, points 1 and 2): B3 takes the term that
    ``variables.outlet_entry`` writes the search's entry from (``when`` holds every_point, no
    ``components``, an id), so a case that B3 accepts gives the search its entries; a factor
    too large for a float fails B3 instead of ending the check with no verdict."""
    item = outlet_item()
    change(item["invariant"][1])
    p = ac.places_from(d0_with_outlet(item), VIEW, ANSWERS)
    assert p.outlets == () and len(p.problems["B3"]) == 1 and words in p.problems["B3"][0]
    result = verdict(before=outlet_reading(0.0), places_=p)
    assert line(result, "B3")["passed"] is False and result["exit"] == ac.EXIT_NOT_ACCEPTED


def test_an_empty_list_of_added_outlets_adds_nothing_to_b3():
    """107.1, item 3 (d): ``completion.add_outlets`` that is an empty list adds no place and
    no problem, and B3 reads and passes as for a D0 record that adds no outlet."""
    d0 = d0_with_outlet()
    d0["completion"]["add_outlets"] = []
    p = ac.places_from(d0, VIEW, ANSWERS)
    assert p.outlets == () and p.problems["B3"] == ()
    result = verdict(before=outlet_reading(0.0), places_=p)
    b3 = line(result, "B3")
    assert b3["passed"] is True and "outlets" not in b3["read"]
    assert b3["detail"] == "every unit of the fork record is present"


@pytest.mark.parametrize(
    ("vent", "out", "passed"),
    [
        (-TAU / 2, OUT_FLOW, True),
        (-TAU, OUT_FLOW, True),
        (-2 * TAU, OUT_FLOW, False),
        (TAU / 2, -OUT_FLOW, True),
        (2 * TAU, -OUT_FLOW, False),
    ],
)
def test_b3_judges_a_negative_flow_by_its_size(vent, out, passed):
    """107.1, item 3 (d): a negative flow is judged by its size. The added outlet passes when
    |its flow| is at most tau, and tau takes the size of the drawn outlet's flow."""
    result = verdict(before=outlet_reading(vent, out), places_=outlet_places())
    b3 = line(result, "B3")
    record = b3["read"]["outlets"][0]
    assert record["passed"] is passed and record["tau"] == FACTOR * abs(out)
    assert b3["passed"] is passed


def test_the_cs4_sample_gives_one_added_outlet_on_streams_of_the_places():
    """A guard of present code, not a failing-first test (A-S1's review of 4 Dec, B3, point
    8): cs4's tracked D0 sample gives one added outlet, the vent of V-101 drawn beside its
    liquid, and both streams are among the places' streams, the only names that the live
    reader's lookup serves. A PART TEST ON BENCH INPUT (RULES.md rule 21)."""
    path = Path(__file__).parent / "fixtures" / "cs4" / "d0_record_sample.json"
    record = json.loads(path.read_text(encoding="utf-8"))
    found, problems = ac.outlet_places(record)
    assert problems == ()
    assert found == (ac.OutletPlace("V-101:VapourProduct:no_flow", "V-101", "V-101 Vent", "Drum Liquid", 1e-06),)
    assert {"V-101 Vent", "Drum Liquid"} <= set(ac.places_from(record, VIEW, ANSWERS).stream_names)


def test_the_record_of_b3_holds_both_flows_and_tau(tmp_path):
    """The search's tau comes from this record (``run_search.b3_outlet_reader``)."""
    run, answers = chain_folder(tmp_path)
    record = ac.acceptance_record(
        run_id="20261202T040000Z-f", code_commit="c" * 40, inputs=ac.find_inputs(run, answers),
        built_sha256="b" * 64, accepted_path=None,
        verdict=verdict(before=outlet_reading(0.0), places_=outlet_places()),
        inputs_check="ok", weights_source="a verified member",
    )
    b3 = next(b for b in record["blocking"] if b["id"] == "B3")
    assert b3["read"]["outlets"] == [{
        "term": OUTLET_TERM, "outlet": "Bed Vent", "flow": 0.0, "drawn": "Out",
        "drawn_flow": OUT_FLOW, "factor": FACTOR, "tau": TAU, "unit": "kgmole/h", "passed": True,
    }]
    assert record["checker_version"] == ac.CHECKER_VERSION == "a-s1-acceptance-3"


def test_the_live_reader_reads_both_flows_of_an_added_outlet(monkeypatch):
    """Failing first: the drawn outlet "Out" (a reactor's product that feeds the column) was
    among no stream the reader read, so B3 could not form tau."""
    import types

    from sketch2sim.optim import completion_exec

    p = outlet_places()
    held = {name: op["type"] for name, op in OPERATIONS.items() if name not in ("Column", "RCY")}
    case_reading = types.SimpleNamespace(
        operations={name: types.SimpleNamespace(type=kind) for name, kind in held.items()},
        material_streams=("Feed", "Pumped", "Hot", "Mixed", "Out", "Bed Vent"),
        energy_streams=(),
        components=("Comp-A", "Comp-B"),
        property_package="Pkg",
    )
    monkeypatch.setattr(completion_exec, "read_case", lambda session, **kwargs: case_reading)
    session = FakeWeightSession(dict(WEIGHTS))
    session.case.Solver = types.SimpleNamespace(IsSolving=False)
    stand_in_registry(monkeypatch, ac.MOLECULAR_WEIGHT_PATH)
    reader = ac.LiveReader(session, p, ac.lookup_plan_for(p, []))
    asked = []

    def lookup(kind, name):
        asked.append((kind, name))
        flow = {"Out": OUT_FLOW, "Bed Vent": 0.0}.get(name, 1.0)
        variable = types.SimpleNamespace(IsKnown=True, GetValue=lambda unit, v=flow: v)
        return types.SimpleNamespace(Temperature=variable, Pressure=variable, MolarFlow=variable)

    reader.lookup = lookup
    reading = reader.read(p, benchmark_reads=False)
    assert ("stream", "Out") in asked and ("stream", "Bed Vent") in asked
    assert reading.streams["Out"]["MolarFlow"] == {"known": True, "value": OUT_FLOW}
    assert ac.outlet_flows(reading, p)[1] == []  # B3's outlet part passes on these reads
