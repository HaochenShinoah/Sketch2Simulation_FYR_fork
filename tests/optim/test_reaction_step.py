"""Stand-in tests of the reaction step (R-S1, part P7). No HYSYS: the fake of
``r_s1_helpers`` (a ``FakeHysys`` subclass) and the door's block as the step calls it."""

from __future__ import annotations

import ast
import io
import json
import math
import tokenize
from pathlib import Path

import pytest

from sketch2sim.optim import reaction_step as rs
from sketch2sim.optim.hysys.session import SessionError
from tests.optim import r_s1_helpers as h

ONE_BED = [("Bed-A", "Feed-1", "Out-1")]
TWO_BEDS = [("Bed-A", "Feed-1", "Link-1"), ("Bed-B", "Link-2", "Out-2")]


def limit(value: float, bound: str = "max") -> rs.Limit:
    return rs.Limit("lim-1", "temperature", "RX-9", bound, value, "C")


def test_read_reactions_reads_entries_and_limits(tmp_path: Path) -> None:
    data = {
        "format": "s2s-reactions-1", "case": "x", "version": 1,
        "reactions": [json.loads(h.reaction().model_dump_json())],
        "limits": [{"id": "lim-1", "quantity": "temperature", "location": {"kind": "unit", "label": "RX-9"},
                    "bound": "max", "value": 350, "unit": "C", "provenance": "lit:an invented book, PDF p. 2"}],
    }
    path = tmp_path / "reactions.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    reactions, limits = rs.read_reactions(path)
    assert reactions[0].name == "Rxn-1"
    assert limits == (rs.Limit("lim-1", "temperature", "RX-9", "max", 350.0, "C"),)
    data["format"] = "other"
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(rs.ReactionStepError):
        rs.read_reactions(path)


@pytest.mark.parametrize(
    ("unit", "orders", "basis", "factor"),
    [
        ("m3/(kmol s)", {"Comp-A": 1, "Comp-B": 1}, "concentration", 1.0),
        ("L/(mol s)", {"Comp-A": 1, "Comp-B": 1}, "concentration", 1.0),
        ("1/s", {"Comp-A": 1}, "concentration", 1.0),
        ("1/h", {"Comp-A": 1}, "concentration", 1 / 3600),
        ("kmol/(m3 s kPa^2)", {"Comp-A": 1, "Comp-B": 1}, "partial_pressure", 1.0),
        ("kmol/(m3 s bar^2)", {"Comp-A": 1, "Comp-B": 1}, "partial_pressure", 1e-4),
        ("m^0.75 kmol^-0.25 s^-1", {"Comp-A": 1, "Comp-B": 0.25}, "concentration", 1.0),
    ],
)
def test_frequency_factor_basis_and_scale_by_named_rule(unit, orders, basis, factor) -> None:
    law = rs.build_law(h.reaction(k0_unit=unit, k0=7.0, orders=orders))
    assert law.basis == basis
    assert law.basis_code == rs.BASIS_CODES[basis]
    assert math.isclose(law.A, 7.0 * factor, rel_tol=1e-12)
    assert law.E_reverse == law.E and law.A_reverse == 0.0 and law.beta_reverse == 0.0
    assert law.reactants[0] == "Comp-A"


def test_unconvertible_units_are_named_stops() -> None:
    with pytest.raises(rs.ReactionStepError, match="fits neither"):
        rs.build_law(h.reaction(k0_unit="m3/(kmol s)", orders={"Comp-A": 1}))
    with pytest.raises(rs.ReactionStepError, match="no rule"):
        rs.build_law(h.reaction(k0_unit="furlong/fortnight"))
    with pytest.raises(rs.ReactionStepError, match="activation term"):
        rs.build_law(h.reaction(E_unit="eV"))
    with pytest.raises(rs.ReactionStepError, match="no rule converts"):
        rs.activation_energy(1.0, "eV")
    with pytest.raises(rs.ReactionStepError, match="no rule yet"):
        rs.build_law(h.reaction(rate_basis="catalyst_mass"))
    assert math.isclose(rs.build_law(h.reaction(E=6000.0, E_unit="K")).E, 6000.0 * rs.R_GAS)


def test_check_params_names_every_problem() -> None:
    d0 = h.d0_record(ONE_BED)
    assert rs.check_params({}, d0, [h.reaction()]) == []
    problems = rs.check_params(
        {"beds": {"Bed-A": {"volume_m3": -1, "segments": 2.5, "colour": 1}, "Bed-Z": {}}, "trial_budget": 0, "x": 1},
        d0, [h.reaction()],
    )
    text = " | ".join(problems)
    for part in ("unknown key 'x'", "Bed-Z: not a plug-flow bed", "volume_m3: not above 0", "segments: a whole number",
                 "colour: unknown key", "trial_budget"):
        assert part in text, part


def test_first_volume_rule_is_inlet_flow_over_inlet_rate() -> None:
    law = rs.build_law(h.reaction(orders={"Comp-A": 1}, k0_unit="1/s", k0=0.5, E=0.0))
    inlet = {"T_C": 100.0, "P_kPa": 500.0, "flows": {"Comp-A": 0.02, "Comp-B": 0.03, "Comp-C": 0.0},
             "molar_density": 0.16}
    # r = 0.5 * y_A * rho = 0.5 * 0.4 * 0.16; V = F_A / r
    assert math.isclose(rs.first_volume([law], inlet), 0.02 / (0.5 * 0.4 * 0.16), rel_tol=1e-12)
    with pytest.raises(rs.ReactionStepError):
        rs.first_volume([law], {**inlet, "flows": {"Comp-A": 0.0, "Comp-B": 0.0, "Comp-C": 0.0}})


def _run(beds, target, params=None, T_feed=300.0, **reaction_kw):
    hysys = h.fake(beds, T=T_feed)
    block = h.FakeBlock(hysys)
    record = rs.run(block, h.d0_record(beds), [h.reaction(**reaction_kw)], params or {},
                    limits=() if target is None else (limit(target),))
    return hysys, block, record


def test_a_step_runs_on_an_invented_case_and_sizes_one_bed_to_its_limit() -> None:
    hysys, block, record = _run(ONE_BED, target=340.0)
    assert record["error"] is None, record["error"]
    result = record["result"]
    bed = result["beds"][0]
    assert result["set_name"] == "RX-9 kinetic set"
    assert bed["solved"] and bed["met"] and record["ok"]
    assert 338.0 - 1e-9 <= bed["outlet_temperature_C"] <= 340.0
    assert bed["conversion"] > 0
    budget = int(rs.load_defaults()["BED-TRIALS"]["value"])
    assert 1 < len(bed["trials"]) <= budget + 2  # the first reading, the budget, the best point again
    expected = -hysys.V_SCALE * math.log(1 - (339.0 - 300.0) / hysys.DT_AD)
    assert abs(bed["volume_m3"] - expected) / expected < 0.06
    labels = [e["label"] for e in block.log if e.get("event") == "begin"]
    assert labels.index("basis_manager.StartBasisChange.call") < labels.index("reaction_package_manager.ReactionSets.Add.call")
    assert labels.index("basis_manager.EndBasisChange.call") < labels.index("pfr.ReactionSet.put")
    assert labels[-1].startswith("pfr.")
    rxn = hysys.step_case.BasisManager.ReactionPackageManager.Reactions.Item("Rxn-1")
    assert rxn.ReverseActivationEnergy == rxn.ForwardActivationEnergy and rxn.ReverseFrequencyFactor == 0.0


def test_two_beds_in_flow_order_each_to_its_limit() -> None:
    hysys, block, record = _run(TWO_BEDS, target=340.0)
    assert record["error"] is None, record["error"]
    beds = record["result"]["beds"]
    assert [b["name"] for b in beds] == ["Bed-A", "Bed-B"]
    assert all(b["met"] for b in beds) and record["ok"]


def test_no_limit_keeps_the_first_volume_and_a_given_volume_is_used() -> None:
    _hysys, _block, record = _run(ONE_BED, target=None, params={"beds": {"Bed-A": {"volume_m3": 3.0}}})
    bed = record["result"]["beds"][0]
    assert len(bed["trials"]) == 1 and bed["solved"] and bed["met"]
    assert math.isclose(bed["volume_m3"], 3.0, rel_tol=1e-9)


def test_an_unreachable_limit_is_not_met_and_no_error() -> None:
    _hysys, _block, record = _run(ONE_BED, target=500.0)
    assert record["error"] is None and not record["ok"]
    assert not record["result"]["beds"][0]["met"]


def test_refusals_come_before_any_com_call() -> None:
    hysys = h.fake(ONE_BED)
    block = h.FakeBlock(hysys)
    record = rs.run(block, h.d0_record(ONE_BED), [h.reaction()], {"beds": {"Nope": {}}})
    assert record["error"]["class"] == "refused" and block.log == []


def test_an_existing_set_name_is_a_named_stop() -> None:
    hysys = h.fake(ONE_BED)
    hysys.step_case.BasisManager.ReactionPackageManager.ReactionSets.Add("RX-9 kinetic set")
    record = rs.run(h.FakeBlock(hysys), h.d0_record(ONE_BED), [h.reaction()], {})
    assert record["error"]["class"] == "stop"


# -- amendment 59, 59.2: a call of mode build after a build --------------------------------------------------------------


def test_a_build_after_a_build_is_refused_with_the_next_step_and_changes_nothing() -> None:
    """The second call (a larger start volume, as in the first try of a whole case) is refused before any write, and
    its one problem says what to do next: reset to the part's last checkpoint first, then any write, then one call;
    and what a given volume does (the start of the search, or kept when no search runs)."""
    hysys, _block, first = _run(ONE_BED, target=340.0)
    assert first["error"] is None and first["ok"], first["error"]
    length = hysys.step_case.Flowsheet.Operations.Item("Bed-A").TubeLengthValue
    block = h.FakeBlock(hysys)
    again = rs.run(block, h.d0_record(ONE_BED), [h.reaction()], {"beds": {"Bed-A": {"volume_m3": 9.0}}},
                   limits=(limit(340.0),))
    error = again["error"]
    assert error["class"] == "stop" and error["case_changed"] is False and error["fatal"] is False
    assert error["undo"] == {} and again["result"] is None and again["ok"] is False
    labels = [str(e.get("label")) for e in block.log]
    assert "hold" not in labels and "basis_manager.StartBasisChange.call" not in labels
    assert not [e for e in block.log if e.get("access") == "put" or ".put" in str(e.get("label"))]
    assert hysys.step_case.Flowsheet.Operations.Item("Bed-A").TubeLengthValue == length
    [text] = error["problems"]
    assert "'RX-9 kinetic set'" in text and "this call changed nothing" in text
    assert ("reset to the part's last checkpoint first; then make any write the new build needs, and call the step "
            "once with every bed value you want") in text
    assert "volume_m3" in text and "a search by trial starts there" in text
    assert "unless its exit already lies in the band next to the limit" in text
    assert "(a larger trial_budget lets it try more)" in text
    assert ("the bed ends at the trial whose exit comes nearest the limit without passing it, or at the last "
            "trial when no trial stays within it") in text
    assert "Without a limit, or when the bed does not solve at that volume, the bed keeps it." in text


def test_a_build_from_a_larger_start_on_a_case_without_the_set_is_searched_into_the_same_band() -> None:
    """What the refusal says of a given volume, where a search runs: on a case without the set (as the part's last
    checkpoint is), a start of 9 m3 is moved by the search into the band of the limit, as the start of the rule is."""
    _hysys, _block, first = _run(ONE_BED, target=340.0)
    _hysys2, _block2, again = _run(ONE_BED, target=340.0, params={"beds": {"Bed-A": {"volume_m3": 9.0}}})
    assert first["error"] is None and again["error"] is None, (first["error"], again["error"])
    a, b = first["result"]["beds"][0], again["result"]["beds"][0]
    assert a["met"] and b["met"] and again["ok"]
    assert all(338.0 - 1e-9 <= bed["outlet_temperature_C"] <= 340.0 for bed in (a, b))
    assert math.isclose(b["first_volume_m3"], 9.0, rel_tol=1e-9) and len(b["trials"]) > 1
    assert b["volume_m3"] < 9.0 - 1.0  # the search moved the volume; the start was only where it began


def test_a_given_volume_whose_exit_already_lies_in_the_band_is_kept_after_one_trial() -> None:
    """The refusal's "unless its exit already lies in the band next to the limit": a start whose exit is 339 C under
    a limit of 340 C (the fixture's volume for it) is not searched; the bed keeps it and is met."""
    in_band = -h.StepFakeHysys.V_SCALE * math.log(1 - (339.0 - 300.0) / h.StepFakeHysys.DT_AD)
    _hysys, _block, record = _run(ONE_BED, target=340.0, params={"beds": {"Bed-A": {"volume_m3": in_band}}})
    assert record["error"] is None and record["ok"], record["error"]
    bed = record["result"]["beds"][0]
    assert len(bed["trials"]) == 1 and bed["met"]
    assert math.isclose(bed["volume_m3"], in_band, rel_tol=1e-9)


class _UnsolvedAbove(h.StepFakeHysys):
    """The invented case, but a bed's outlet reads unknown above a volume (an outlet that does not solve there)."""

    UNSOLVED_ABOVE_M3 = 8.0

    def step_solve(self) -> None:
        super().step_solve()
        streams = self.step_case.Flowsheet.MaterialStreams.items
        for name, _inlet, outlet in self.step_beds:
            if self.step_case.Flowsheet.Operations.items[name].volume > self.UNSOLVED_ABOVE_M3:
                streams[outlet].clear()


def test_a_bed_that_does_not_solve_at_its_given_volume_keeps_it_and_no_search_runs() -> None:
    """The refusal's last sentence: with a limit, a bed whose outlet is unknown at its given volume is not searched;
    it keeps that volume and ends unsolved, a result and no error."""
    hysys = _UnsolvedAbove(order=h.ORDER, base="Comp-A", product="Comp-C", beds=ONE_BED,
                           feed=("Feed-1", 300.0, 900.0, {"Comp-A": 0.02, "Comp-B": 0.05}))
    record = rs.run(h.FakeBlock(hysys), h.d0_record(ONE_BED), [h.reaction()], {"beds": {"Bed-A": {"volume_m3": 9.0}}},
                    limits=(limit(340.0),))
    assert record["error"] is None, record["error"]
    bed = record["result"]["beds"][0]
    assert len(bed["trials"]) == 1 and not bed["solved"] and not bed["met"] and not record["ok"]
    assert math.isclose(bed["volume_m3"], 9.0, rel_tol=1e-9)


@pytest.mark.parametrize(
    ("label", "set_added"),
    [
        ("reaction_package_manager.ReactionSets.Add.call", False),
        ("reaction_package_manager.Reactions.Add.call", True),
        ("kinetic_reaction.Reactants.Add.call", True),
    ],
)
def test_an_error_from_the_sets_add_on_before_any_put_says_the_case_changed(label: str, set_added: bool) -> None:
    """ReactionSets.Add changes the case although it is no put, and it counts before its call, as a put does (a call
    that raises may still have acted). An error there or after it, before the first put, may leave the set in the
    case once the undo has ended the basis change; so the record says case_changed, and the caller resets to the
    checkpoint. Without that, the next build would meet the refusal above."""
    hysys = h.fake(ONE_BED)
    block = h.FakeBlock(hysys)
    original = block.call

    def call(at, fn, record):
        if at == label:
            raise RuntimeError("an invented fault of the call")
        return original(at, fn, record)

    block.call = call
    record = rs.run(block, h.d0_record(ONE_BED), [h.reaction()], {})
    error = record["error"]
    assert error["class"] == "RuntimeError" and error["fatal"] is False
    assert error["undo"] == {"basis_change_ended": True, "released": True}
    assert not [e for e in block.log if e.get("access") == "put"]
    names = list(hysys.step_case.BasisManager.ReactionPackageManager.ReactionSets.Names)
    assert ("RX-9 kinetic set" in names) is set_added
    assert error["case_changed"] is True


def test_step_defaults_rows_have_sources_and_no_bench_origin() -> None:
    rows = rs.load_defaults()
    for name in ("PFR-DIAMETER", "PFR-PRESSURE-DROP", "PFR-SEGMENTS", "BED-TRIALS", "STEP-RELEASE-S",
                 "RECYCLE-SENSITIVITY", "RECYCLE-CAP-MIN", "RECYCLE-CAP-MAX"):
        assert name in rows
    for row in rows.values():
        source = row["source"].lower()
        assert row["rule"] in ("value", "keep_hysys_default")
        assert "operational limit" in source or "hysys's own" in source or "table" in source
        for word in ("probe", "run 6", "oracle", "manifest", "fixture"):
            assert word not in source, (row["id"], word)


# -- test (b): no cs4 token on the step's code path ---------------------------------------------------

STRICT = ("sketch2sim/optim/reaction_step.py", "sketch2sim/optim/recycle_step.py", "sketch2sim/optim/step_defaults.csv")


def _code_only(source: str) -> str:
    """The source without comments and docstrings."""
    tree = ast.parse(source)
    docs = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(getattr(first, "value", None), ast.Constant) and isinstance(first.value.value, str):
                docs.add((first.lineno, first.end_lineno))
    keep = []
    for tok in tokenize.generate_tokens(io.StringIO(source).readline):
        if tok.type == tokenize.COMMENT:
            continue
        if tok.type == tokenize.STRING and any(a <= tok.start[0] <= b for a, b in docs):
            continue
        keep.append(tok.string)
    return " ".join(keep)


def _imported_modules(path: Path) -> list[Path]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.level == 1 and node.module:
            found.append(path.parent / (node.module.replace(".", "/") + ".py"))
        elif isinstance(node, ast.ImportFrom) and (node.module or "").startswith("sketch2sim"):
            found.append(h.ROOT / (node.module.replace(".", "/") + ".py"))
    return [p for p in found if p.exists()]


def test_b_no_cs4_token_on_the_code_path() -> None:
    hits, mentions = [], []
    for rel in STRICT:
        path = h.ROOT / rel
        if path.exists():
            hits += [(rel, t) for t in h.cs4_hits(path.read_text(encoding="utf-8"))]
    for rel in STRICT[:2]:
        path = h.ROOT / rel
        if not path.exists():
            continue
        for module in _imported_modules(path):
            text = module.read_text(encoding="utf-8")
            hits += [(str(module.relative_to(h.ROOT)), t) for t in h.cs4_hits(_code_only(text))]
            for n, line in enumerate(text.splitlines(), 1):
                if h.cs4_hits(line):
                    mentions.append(f"{module.relative_to(h.ROOT)}:{n}")
    print("docstring or comment mentions in imported modules:", len(mentions), mentions[:20])
    assert hits == []


def test_b_no_token_of_p_s1s_list_on_the_code_path_when_the_tree_has_it(monkeypatch) -> None:
    """Test (b) with P-S1's token list and its own matcher: the three files line by line, comments and docstrings
    included; every sketch2sim module they import, code only. A hit is named by the token's line in the list, never
    by its text."""
    matcher = h.p_s1_matcher(monkeypatch)
    hits = []
    for rel in STRICT:
        for n, line in enumerate((h.ROOT / rel).read_text(encoding="utf-8").splitlines(), 1):
            hits += [(rel, n, token.line) for token, _, _ in matcher.find(line)]
    for rel in STRICT[:2]:
        for module in _imported_modules(h.ROOT / rel):
            code = _code_only(module.read_text(encoding="utf-8"))
            hits += [(str(module.relative_to(h.ROOT)), "code", token.line) for token, _, _ in matcher.find(code)]
    assert hits == []


# -- the review of 2 Dec (before the first HYSYS use): the state after an error, the entry checks, the search --------------


def test_an_error_after_the_hold_ends_the_basis_change_and_releases(monkeypatch) -> None:
    monkeypatch.setattr(h.KineticReaction, "RateUnits", property(lambda self: "other-units"))
    hysys = h.fake(ONE_BED)
    record = rs.run(h.FakeBlock(hysys), h.d0_record(ONE_BED), [h.reaction()], {}, limits=(limit(340.0),))
    error = record["error"]
    assert error["class"] == "stop" and error["case_changed"] is True and error["fatal"] is False
    assert error["undo"] == {"basis_change_ended": True, "released": True}
    assert hysys.step_case.BasisManager.in_change is False and hysys.step_held is False


def test_a_component_order_other_than_the_d0_records_stops_before_any_write() -> None:
    hysys = h.fake(ONE_BED)
    d0 = h.d0_record(ONE_BED)
    d0["component_order"] = list(reversed(d0["component_order"]))
    block = h.FakeBlock(hysys)
    record = rs.run(block, d0, [h.reaction()], {})
    assert record["error"]["class"] == "stop" and record["error"]["case_changed"] is False
    assert not [e for e in block.log if str(e.get("label", "")).endswith(".put")]


def test_a_reaction_name_the_case_holds_stops_before_the_basis_change() -> None:
    hysys = h.fake(ONE_BED)
    hysys.step_case.BasisManager.ReactionPackageManager.Reactions.Add("Rxn-1", "kineticrxn")
    block = h.FakeBlock(hysys)
    record = rs.run(block, h.d0_record(ONE_BED), [h.reaction()], {})
    assert record["error"]["class"] == "stop" and "Rxn-1" in record["error"]["problems"][0]
    assert "basis_manager.StartBasisChange.call" not in [e.get("label") for e in block.log]


class _Gone(Exception):
    hresult = -2147023174


def test_hysys_gone_is_fatal_and_nothing_is_undone() -> None:
    hysys = h.fake(ONE_BED)
    block = h.FakeBlock(hysys)
    original = block.call

    def call(label, fn, record):
        if label == "reaction_package_manager.Reactions.Add.call":
            raise _Gone("server unavailable")
        return original(label, fn, record)

    block.call = call
    record = rs.run(block, h.d0_record(ONE_BED), [h.reaction()], {})
    assert record["error"]["fatal"] is True and record["error"]["undo"] == {}


def test_a_limit_on_the_other_side_ends_the_search_early() -> None:
    hysys = h.fake(ONE_BED)
    record = rs.run(h.FakeBlock(hysys), h.d0_record(ONE_BED), [h.reaction()], {},
                    limits=(rs.Limit("lim-1", "temperature", "RX-9", "min", 330.0, "C"),))
    bed = record["result"]["beds"][0]
    assert len(bed["trials"]) <= 4 and record["error"] is None


def test_units_written_with_double_stars_parse() -> None:
    law = rs.build_law(h.reaction(k0_unit="m**3 kmol**-1 s**-1"))
    assert law.basis == "concentration"


def test_a_bed_with_no_diameter_or_pressure_drop_takes_the_default_rows() -> None:
    hysys = h.fake(ONE_BED)
    bed = hysys.step_case.Flowsheet.Operations.items["Bed-A"]
    bed.TubeDiameterValue, bed.PressureDropValue = -32767.0, -32767.0
    block = h.FakeBlock(hysys)
    record = rs.run(block, h.d0_record(ONE_BED), [h.reaction()], {}, limits=(limit(340.0),))
    assert record["error"] is None, record["error"]
    writes = [e for e in block.log if e.get("event") == "begin" and e.get("label") in ("pfr.TubeDiameterValue.put", "pfr.PressureDropValue.put")]
    assert {e["label"]: (e["value"], e["source"], e["ref"]) for e in writes} == {
        "pfr.TubeDiameterValue.put": (1.0, "DEFAULT", "step_defaults.csv:PFR-DIAMETER"),
        "pfr.PressureDropValue.put": (0.0, "DEFAULT", "step_defaults.csv:PFR-PRESSURE-DROP"),
    }


class _HysysError(Exception):
    """A pywintypes.com_error stand-in: DISP_E_EXCEPTION with the scode in excepinfo[5]."""

    hresult = -2147352567

    def __init__(self, scode: int) -> None:
        super().__init__("an error of HYSYS")
        self.excepinfo = (0, None, None, None, 0, scode)


def _new_bed(hysys, scode: int):
    """Bed-A as a new bed whose diameter and pressure drop raise on a get until written."""
    bed = hysys.step_case.Flowsheet.Operations.items["Bed-A"]
    unset = {"TubeDiameterValue", "PressureDropValue"}

    class NewBed(type(bed)):
        def __getattribute__(self, name):
            if name in unset:
                raise _HysysError(scode)
            return super().__getattribute__(name)

        def __setattr__(self, name, value):
            unset.discard(name)
            super().__setattr__(name, value)

    bed.__class__ = NewBed
    return bed


def test_a_new_bed_whose_geometry_gets_raise_e_fail_takes_the_default_rows() -> None:
    hysys = h.fake(ONE_BED)
    _new_bed(hysys, -2147467259)
    block = h.FakeBlock(hysys)
    record = rs.run(block, h.d0_record(ONE_BED), [h.reaction()], {}, limits=(limit(340.0),))
    assert record["error"] is None, record["error"]
    writes = [e for e in block.log if e.get("event") == "begin" and e.get("label") in ("pfr.TubeDiameterValue.put", "pfr.PressureDropValue.put")]
    assert {e["label"]: (e["value"], e["source"]) for e in writes} == {
        "pfr.TubeDiameterValue.put": (1.0, "DEFAULT"), "pfr.PressureDropValue.put": (0.0, "DEFAULT")}


def test_a_geometry_get_with_another_error_is_not_taken_as_unset() -> None:
    hysys = h.fake(ONE_BED)
    _new_bed(hysys, -2147024809)
    block = h.FakeBlock(hysys)
    record = rs.run(block, h.d0_record(ONE_BED), [h.reaction()], {}, limits=(limit(340.0),))
    assert record["ok"] is False and record["error"] is not None
    assert not [e for e in block.log if e.get("label") == "pfr.TubeDiameterValue.put"]


# -- mode closed_loop ("size on the closed loop") -------------------------------------------------------


class LoopFake(h.StepFakeHysys):
    """The two beds on a closed loop: the feed's temperature rises with the last bed's conversion (a feed heated by the
    product), so that sizing the later bed moves the earlier bed's outlet. Fixture numbers, not HYSYS results."""

    COUPLING_K = 40.0

    def __init__(self, beds, T0: float = 300.0) -> None:
        self.T0, self.feed_flows = T0, {"Comp-A": 0.02, "Comp-B": 0.05}
        super().__init__(order=h.ORDER, base="Comp-A", product="Comp-C", beds=beds, feed=(beds[0][1], T0, 900.0, self.feed_flows))

    def step_solve(self) -> None:
        last = self.step_case.Flowsheet.Operations.items[self.step_beds[-1][0]]
        x = 1.0 - math.exp(-last.volume / self.V_SCALE) if last.ReactionSet is not None and last.volume > 0 else 0.0
        self.step_case.Flowsheet.MaterialStreams.items[self.step_beds[0][1]].set(self.T0 + self.COUPLING_K * x, 900.0, self.feed_flows)
        super().step_solve()


LOOP_LIMIT = 360.0


def _built_loop():
    hysys = LoopFake(TWO_BEDS)
    block = h.FakeBlock(hysys)
    built = rs.run(block, h.d0_record(TWO_BEDS), [h.reaction()], {}, limits=(limit(LOOP_LIMIT),))
    assert built["error"] is None, built["error"]
    return hysys, block


def _in_band(T: float) -> bool:
    tol = float(rs.load_defaults()["BED-SIZE-TOL-K"]["value"])
    return LOOP_LIMIT - 2 * tol - 1e-9 <= T <= LOOP_LIMIT


def test_closed_loop_repeats_the_passes_until_no_bed_is_off_its_band_and_builds_nothing() -> None:
    hysys, block = _built_loop()
    start = len(block.log)
    record = rs.run(block, h.d0_record(TWO_BEDS), [h.reaction()], {}, limits=(limit(LOOP_LIMIT),), mode="closed_loop")
    assert record["error"] is None, record["error"]
    result = record["result"]
    assert result["mode"] == "closed_loop" and result["settled"] and result["met"] and record["ok"]
    assert result["max_passes"] == int(rs.load_defaults()["BED-PASSES-MAX"]["value"])
    passes = result["passes"]
    assert 2 <= len(passes) <= result["max_passes"] and passes[0]["off"] == ["Bed-A"] and passes[-1]["off"] == []
    assert [b["name"] for b in result["beds"]] == ["Bed-A", "Bed-B"]
    for bed in result["beds"]:
        assert bed["solved"] and bed["met"] and bed["sizing_met"] and _in_band(bed["outlet_temperature_C"])
        assert bed["volume_m3"] > 0 and bed["conversion"] > 0 and {t["pass"] for t in bed["trials"]} <= set(range(1, len(passes) + 1))
        assert set(bed) >= {"name", "inlet", "outlet", "solved", "met", "volume_m3", "diameter_m", "tubes", "void_fraction",
                            "outlet_temperature_C", "conversion", "trials"}
    labels = [e["label"] for e in block.log[start:] if e.get("event") == "begin"]
    for built_only in ("basis_manager.StartBasisChange.call", "reaction_package_manager.ReactionSets.Add.call",
                       "reaction_package_manager.Reactions.Add.call", "pfr.ReactionSet.put"):
        assert built_only not in labels
    writes = {(e["label"], e["source"]) for e in block.log[start:] if e.get("access") == "put"}
    assert writes == {("pfr.TubeLengthValue.put", "rule")}


def test_closed_loop_with_one_pass_gives_each_beds_own_met_and_reads_the_end_from_the_snapshot() -> None:
    hysys, block = _built_loop()
    record = rs.run(block, h.d0_record(TWO_BEDS), [h.reaction()], {"trial_budget": 12}, limits=(limit(LOOP_LIMIT),),
                    mode="closed_loop", max_passes=1)
    assert record["error"] is None, record["error"]
    result = record["result"]
    assert len(result["passes"]) == 1 and result["max_passes"] == 1
    assert result["sizings_met"] and all(b["sizing_met"] for b in result["beds"])
    assert not result["settled"] and not result["met"] and not record["ok"]  # the later bed moved the earlier one
    first = result["beds"][0]
    assert not first["met"] and not _in_band(first["outlet_temperature_C"]) and result["passes"][0]["off"] == ["Bed-A"]


def test_closed_loop_on_a_case_without_the_set_is_a_named_stop_with_no_write() -> None:
    hysys = LoopFake(TWO_BEDS)
    block = h.FakeBlock(hysys)
    record = rs.run(block, h.d0_record(TWO_BEDS), [h.reaction()], {}, limits=(limit(LOOP_LIMIT),), mode="closed_loop")
    assert record["error"]["class"] == "stop" and "mode build" in " ".join(record["error"]["problems"])
    assert record["error"]["case_changed"] is False and not [e for e in block.log if e.get("access") == "put"]


def test_closed_loop_parameters_and_the_mode_are_checked_before_any_com_call() -> None:
    d0, rxn = h.d0_record(TWO_BEDS), [h.reaction()]
    cap = int(rs.load_defaults()["BED-PASSES-MAX"]["value"])
    assert rs.check_params({"trial_budget": 5}, d0, rxn, mode="closed_loop", max_passes=1) == []
    assert rs.check_params({}, d0, rxn, mode="closed_loop", max_passes=cap) == []
    for bad in (0, cap + 1, True, 1.0):
        assert rs.check_params({}, d0, rxn, mode="closed_loop", max_passes=bad)
    text = " ".join(rs.check_params({"beds": {"Bed-A": {"volume_m3": 2.0}}}, d0, rxn, mode="closed_loop"))
    assert "'beds'" in text and "mode build" in text
    assert rs.check_params({}, d0, rxn, mode="resize") and rs.check_params({}, d0, rxn, max_passes=2)
    block = h.FakeBlock(LoopFake(TWO_BEDS))
    record = rs.run(block, d0, rxn, {"beds": {}}, limits=(limit(LOOP_LIMIT),), mode="closed_loop")
    assert record["error"]["class"] == "refused" and block.log == []
    assert record["error"]["mode"] == "closed_loop" and record["error"]["max_passes"] is None  # the part's call, kept
    rows = {**rs.load_defaults(), "BED-PASSES-MAX": {**rs.load_defaults()["BED-PASSES-MAX"], "value": "0"}}
    assert rs.check_params({}, d0, rxn, mode="closed_loop", defaults=rows)


def test_an_error_in_a_later_pass_keeps_the_passes_and_trials_made() -> None:
    hysys, block = _built_loop()
    original, seen = block.call, {"n": 0}

    def call(label, fn, record):
        if label == "pfr.VoidFraction.get":
            seen["n"] += 1
            if seen["n"] == 7:  # six reads per pass of two beds: the seventh opens the second pass
                raise RuntimeError("a read failed")
        return original(label, fn, record)

    block.call = call
    record = rs.run(block, h.d0_record(TWO_BEDS), [h.reaction()], {}, limits=(limit(LOOP_LIMIT),), mode="closed_loop")
    error = record["error"]
    assert record["result"] is None and error["class"] == "RuntimeError" and error["mode"] == "closed_loop"
    assert error["case_changed"] is True and error["fatal"] is False
    assert len(error["progress"]["passes"]) == 1 and error["progress"]["passes"][0]["off"] == ["Bed-A"]
    trials = error["progress"]["trials"]
    assert trials and {t["pass"] for t in trials} == {1} and {t["bed"] for t in trials} == {"Bed-A", "Bed-B"}


def test_closed_loop_with_no_limit_reads_the_beds_in_one_pass() -> None:
    hysys, block = _built_loop()
    record = rs.run(block, h.d0_record(TWO_BEDS), [h.reaction()], {}, mode="closed_loop")
    result = record["result"]
    assert record["error"] is None and len(result["passes"]) == 1 and result["settled"] and result["met"]
    assert all(len(b["trials"]) == 1 for b in result["beds"]) and result["target"] is None


# -- the door's checks of hold, release and wait in FakeBlock (REVIEW_C R18; amendment 21A, 21A.6, item 14) --
# The door's block (`spec_loop/writer.py`, `LoggedBlock.hold`, `release` and `wait_idle`) refuses a second
# hold, a release with no hold and a wait under its own hold, each with a SessionError. FakeBlock does the
# same, so that a step which breaks one of these rules fails its stand-in tests, as it would fail at the door.


def test_fake_block_refuses_a_second_hold_as_the_door_does() -> None:
    block = h.FakeBlock(h.fake(ONE_BED))
    assert block.hold() == 1
    with pytest.raises(SessionError, match="holds the solver already"):
        block.hold()


def test_fake_block_refuses_a_release_without_a_hold_as_the_door_does() -> None:
    block = h.FakeBlock(h.fake(ONE_BED))
    with pytest.raises(SessionError, match="holds no solver to release"):
        block.release()


def test_fake_block_refuses_a_wait_under_its_hold_as_the_door_does() -> None:
    hysys = h.fake(ONE_BED)
    block = h.FakeBlock(hysys)
    block.hold()
    with pytest.raises(SessionError, match="holds the solver: nothing solves"):
        block.wait_idle()
    assert block.release()["seconds"] == 0.0 and hysys.step_held is False
    assert block.wait_idle()["seconds"] == 0.0 and block.hold() == 2


def test_a_step_that_waits_under_its_hold_fails_with_the_doors_error(monkeypatch) -> None:
    """R18's case at the step's level: a wait under the step's own hold is refused, as the door refuses it."""
    original = rs._Steps.hold

    def hold_then_wait(self) -> None:
        original(self)
        self.block.wait_idle()

    monkeypatch.setattr(rs._Steps, "hold", hold_then_wait)
    hysys, block, record = _run(ONE_BED, 340.0)
    error = record["error"]
    assert record["result"] is None and error["class"] == "SessionError" and "nothing solves" in error["text"]
    assert error["fatal"] is True and error["undo"] == {}


def test_a_release_that_fails_is_not_released_a_second_time_by_the_undo() -> None:
    """The door gives up its hold before the solve (``LoggedBlock.release``), so a release that then fails
    (its deadline, a COM error) leaves nothing to release: the step's undo must not release again, as in
    the recycle step."""
    hysys = h.fake(ONE_BED)
    block = h.FakeBlock(hysys)
    original = block.release
    calls = {"n": 0}

    def release_then_fail() -> dict:
        calls["n"] += 1
        original()
        if calls["n"] == 1:
            raise RuntimeError("the release's settle failed")
        return {"seconds": 0.0, "settle_reads": 0}

    block.release = release_then_fail
    record = rs.run(block, h.d0_record(ONE_BED), [h.reaction()], {}, limits=(limit(340.0),))
    error = record["error"]
    assert error["class"] == "RuntimeError" and calls["n"] == 1
    assert "released" not in error["undo"] and error["fatal"] is False


# -- amendment 22, 22.4, items 10 and 11: the general rows, for every case (Haochen's word of 2 Dec, point 6) -------

AMENDMENT_22 = {"BED-TRIALS": 30, "BED-TRIALS-MAX": 60, "BED-PASSES-MAX": 12, "RECYCLE-CAP-DEFAULT": 30}
"""The rows that amendment 22 sets for every case (22.4, items 10 and 11): each a safety net of at least three times
the measured need (rule 24)."""


def test_the_general_rows_hold_the_numbers_of_amendment_22() -> None:
    rows = rs.load_defaults()
    assert {name: float(rows[name]["value"]) for name in AMENDMENT_22} == AMENDMENT_22


def test_a_start_far_below_the_beds_volume_meets_its_limit_within_the_default_budget() -> None:
    """BED-TRIALS: a start 2**15.5 times below the volume that puts the exit inside its band takes sixteen doublings
    to bracket it and two steps of the Illinois rule, more than the old ten trials; the agent gives no trial_budget."""
    hysys = h.fake(ONE_BED)
    needed = -hysys.V_SCALE * math.log(1 - (339.0 - 300.0) / hysys.DT_AD)
    record = rs.run(h.FakeBlock(hysys), h.d0_record(ONE_BED), [h.reaction()],
                    {"beds": {"Bed-A": {"volume_m3": needed / 2**15.5}}}, limits=(limit(340.0),))
    assert record["error"] is None, record["error"]
    bed = record["result"]["beds"][0]
    assert bed["solved"] and bed["met"] and record["ok"]
    assert 12 < len(bed["trials"]) <= AMENDMENT_22["BED-TRIALS"] + 2  # the first reading, the budget, the best point again


def test_the_agents_trial_budget_reaches_sixty_and_its_row_cites_no_stage_deadline() -> None:
    """BED-TRIALS-MAX: twice the default; its source no longer cites the build stage's 90-minute deadline."""
    d0, rxn = h.d0_record(ONE_BED), [h.reaction()]
    assert rs.check_params({"trial_budget": 60}, d0, rxn) == []
    assert rs.check_params({"trial_budget": 61}, d0, rxn)
    assert rs.check_params({"trial_budget": 60}, d0, rxn, mode="closed_loop") == []
    source = rs.load_defaults()["BED-TRIALS-MAX"]["source"]
    assert "90-minute" not in source and "build stage" not in source


def test_a_closed_loop_that_cannot_settle_takes_twelve_passes_and_ends_as_a_result() -> None:
    """BED-PASSES-MAX: the part sets no max_passes; the feed now lies above the limit, so no bed comes back inside its
    band, and the step makes every pass the row allows and ends with ``settled`` false, not with an error."""
    hysys, block = _built_loop()
    hysys.T0 = LOOP_LIMIT + 40.0
    block.hold()
    block.release()  # the hotter feed reaches both beds
    record = rs.run(block, h.d0_record(TWO_BEDS), [h.reaction()], {"trial_budget": 2}, limits=(limit(LOOP_LIMIT),),
                    mode="closed_loop")
    assert record["error"] is None, record["error"]
    result = record["result"]
    assert result["max_passes"] == AMENDMENT_22["BED-PASSES-MAX"] and len(result["passes"]) == AMENDMENT_22["BED-PASSES-MAX"]
    assert all(p["off"] == ["Bed-A", "Bed-B"] for p in result["passes"])
    assert not result["settled"] and not record["ok"]
