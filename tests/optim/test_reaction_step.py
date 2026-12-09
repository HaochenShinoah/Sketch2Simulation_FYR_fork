from __future__ import annotations

import ast
import io
import json
import math
import tokenize
from pathlib import Path
from types import SimpleNamespace

import pytest

from sketch2sim.optim import reaction_step as rs
from sketch2sim.optim.hysys.session import SessionError
from tests.optim import r_s1_helpers as h

ONE_BED = [("Bed-A", "Feed-1", "Out-1")]
TWO_BEDS = [("Bed-A", "Feed-1", "Link-1"), ("Bed-B", "Link-2", "Out-2")]


def limit(value: float, bound: str = "max") -> rs.Limit:
    return rs.Limit("lim-1", "temperature", "RX-9", bound, value, "C")


def test_a_limit_that_the_step_does_not_apply_is_named_in_its_result_and_never_dropped_silently() -> None:
    applied = limit(340.0)
    pressure = rs.Limit("lim-2", "pressure", "RX-9", "max", 30.0, "bar")
    elsewhere = rs.Limit("lim-3", "temperature", "COL-1", "min", 120.0, "C")
    named = [
        {"id": "lim-2", "unit_label": "RX-9", "quantity": "pressure", "bound": "max",
         "why": "a pressure limit: the step applies the temperature limit alone"},
        {"id": "lim-3", "unit_label": "COL-1", "quantity": "temperature", "bound": "min",
         "why": "a limit on another unit: this call sizes the beds of RX-9"},
    ]
    assert rs.limits_not_applied((applied,), "RX-9") == [] and rs.limits_not_applied((), "RX-9") == []
    assert rs.limits_not_applied((pressure, applied, elsewhere), "RX-9") == named
    calls = {}
    for sheet in ((applied,), (pressure, applied, elsewhere)):
        hysys = _UsedUp(order=h.ORDER, base="Comp-A", product="Comp-C", beds=TWO_BEDS,
                        feed=(TWO_BEDS[0][1], 300.0, 900.0, {"Comp-A": 0.02, "Comp-B": 0.05}))
        block = h.FakeBlock(hysys)
        built = rs.run(block, h.d0_record(TWO_BEDS), [h.reaction()], _given(9.0), limits=sheet)
        loop = rs.run(block, h.d0_record(TWO_BEDS), [h.reaction()], {}, limits=sheet, mode="closed_loop")
        assert built["error"] is None and loop["error"] is None, (built["error"], loop["error"])
        calls[len(sheet)] = built["result"], loop["result"]
    assert [r["limits_not_applied"] for r in calls[1]] == [[], []]
    assert [r["limits_not_applied"] for r in calls[3]] == [named, named]
    assert [[b["volume_m3"] for b in r["beds"]] for r in calls[3]] == [[b["volume_m3"] for b in r["beds"]]
                                                                      for r in calls[1]]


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
    assert math.isclose(rs.first_volume([law], inlet), 0.02 / (0.5 * 0.4 * 0.16), rel_tol=1e-12)
    with pytest.raises(rs.ReactionStepError):
        rs.first_volume([law], {**inlet, "flows": {"Comp-A": 0.0, "Comp-B": 0.0, "Comp-C": 0.0}})


def _run(beds, target, params=None, T_feed=300.0, defaults=None, **reaction_kw):
    hysys = h.fake(beds, T=T_feed)
    block = h.FakeBlock(hysys)
    record = rs.run(block, h.d0_record(beds), [h.reaction(**reaction_kw)], params or {},
                    limits=() if target is None else (limit(target),), defaults=defaults)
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
    assert 1 < len(bed["trials"]) <= budget + 2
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


def test_a_limit_the_exit_cannot_reach_is_met_short_of_its_band_and_no_error() -> None:
    _hysys, _block, record = _run(ONE_BED, target=500.0)
    assert record["error"] is None and record["ok"]
    bed = record["result"]["beds"][0]
    assert bed["met"] and bed["search_end"] == "two_steps_no_closer" and bed["outlet_temperature_C"] < 500.0 - 2.0
    assert bed["short_of_band"] == "base_component_converted"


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


def test_a_build_after_a_build_is_refused_with_the_next_step_and_changes_nothing() -> None:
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
    assert "reset to the part's last checkpoint first" not in text and "the beds keep what the earlier build" in text
    assert ("A reset to the part's last checkpoint takes the case back to that checkpoint: where it came before the "
            "earlier build, the set is gone after it") in text
    assert "where its exit levels off short of the band, at the smallest volume tried" in text
    assert "volume_m3" in text and "a search by trial starts there" in text
    assert "unless its exit already lies in the band next to the limit" in text
    assert "(a larger trial_budget lets it try more)" in text
    assert ("the bed ends at the trial whose exit comes nearest the limit without passing it (where its exit "
            "levels off short of the band") in text and "or at the last trial when no trial stays within it" in text
    assert "Without a limit, or when the bed does not solve at that volume, the bed keeps it." in text


def test_a_build_from_a_larger_start_on_a_case_without_the_set_is_searched_into_the_same_band() -> None:
    _hysys, _block, first = _run(ONE_BED, target=340.0)
    _hysys2, _block2, again = _run(ONE_BED, target=340.0, params={"beds": {"Bed-A": {"volume_m3": 9.0}}})
    assert first["error"] is None and again["error"] is None, (first["error"], again["error"])
    a, b = first["result"]["beds"][0], again["result"]["beds"][0]
    assert a["met"] and b["met"] and again["ok"]
    assert all(338.0 - 1e-9 <= bed["outlet_temperature_C"] <= 340.0 for bed in (a, b))
    assert math.isclose(b["first_volume_m3"], 9.0, rel_tol=1e-9) and len(b["trials"]) > 1
    assert b["volume_m3"] < 9.0 - 1.0


def test_a_given_volume_whose_exit_already_lies_in_the_band_is_kept_after_one_trial() -> None:
    in_band = -h.StepFakeHysys.V_SCALE * math.log(1 - (339.0 - 300.0) / h.StepFakeHysys.DT_AD)
    _hysys, _block, record = _run(ONE_BED, target=340.0, params={"beds": {"Bed-A": {"volume_m3": in_band}}})
    assert record["error"] is None and record["ok"], record["error"]
    bed = record["result"]["beds"][0]
    assert len(bed["trials"]) == 1 and bed["met"]
    assert math.isclose(bed["volume_m3"], in_band, rel_tol=1e-9)


class _UnsolvedAbove(h.StepFakeHysys):
    UNSOLVED_ABOVE_M3 = 8.0

    def step_solve(self) -> None:
        super().step_solve()
        streams = self.step_case.Flowsheet.MaterialStreams.items
        for name, _inlet, outlet in self.step_beds:
            if self.step_case.Flowsheet.Operations.items[name].volume > self.UNSOLVED_ABOVE_M3:
                streams[outlet].clear()


def test_a_bed_that_does_not_solve_at_its_given_volume_keeps_it_and_no_search_runs() -> None:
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


STRICT = ("sketch2sim/optim/reaction_step.py", "sketch2sim/optim/recycle_step.py", "sketch2sim/optim/step_defaults.csv")


def _code_only(source: str) -> str:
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
    hresult = -2147352567

    def __init__(self, scode: int) -> None:
        super().__init__("an error of HYSYS")
        self.excepinfo = (0, None, None, None, 0, scode)


def _new_bed(hysys, scode: int):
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


class LoopFake(h.StepFakeHysys):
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
    assert not result["settled"] and not result["met"] and not record["ok"]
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
    assert record["error"]["mode"] == "closed_loop" and record["error"]["max_passes"] is None
    rows = {**rs.load_defaults(), "BED-PASSES-MAX": {**rs.load_defaults()["BED-PASSES-MAX"], "value": "0"}}
    assert rs.check_params({}, d0, rxn, mode="closed_loop", defaults=rows)


def test_an_error_in_a_later_pass_keeps_the_passes_and_trials_made() -> None:
    hysys, block = _built_loop()
    original, seen = block.call, {"n": 0}

    def call(label, fn, record):
        if label == "pfr.VoidFraction.get":
            seen["n"] += 1
            if seen["n"] == 7:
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


GENERAL_ROWS = {"BED-TRIALS": 45, "BED-TRIALS-MAX": 90, "BED-PASSES-MAX": 12, "RECYCLE-CAP-DEFAULT": 30}


def test_the_general_rows_hold_their_numbers() -> None:
    rows = rs.load_defaults()
    assert {name: float(rows[name]["value"]) for name in GENERAL_ROWS} == GENERAL_ROWS


def test_a_start_far_below_the_beds_volume_meets_its_limit_within_the_default_budget() -> None:
    hysys = h.fake(ONE_BED)
    needed = -hysys.V_SCALE * math.log(1 - (339.0 - 300.0) / hysys.DT_AD)
    record = rs.run(h.FakeBlock(hysys), h.d0_record(ONE_BED), [h.reaction()],
                    {"beds": {"Bed-A": {"volume_m3": needed / 2**15.5}}}, limits=(limit(340.0),),
                    defaults=_volume_cap(1e6))
    assert record["error"] is None, record["error"]
    bed = record["result"]["beds"][0]
    assert bed["solved"] and bed["met"] and record["ok"]
    assert 12 < len(bed["trials"]) <= GENERAL_ROWS["BED-TRIALS"] + 2


def test_the_agents_trial_budget_reaches_twice_the_default_and_its_row_cites_no_stage_deadline() -> None:
    d0, rxn = h.d0_record(ONE_BED), [h.reaction()]
    rows = rs.load_defaults()
    most = int(rows["BED-TRIALS-MAX"]["value"])
    assert most == 2 * int(rows["BED-TRIALS"]["value"]), most
    assert rs.check_params({"trial_budget": most}, d0, rxn) == []
    assert rs.check_params({"trial_budget": most + 1}, d0, rxn)
    assert rs.check_params({"trial_budget": most}, d0, rxn, mode="closed_loop") == []
    source = rows["BED-TRIALS-MAX"]["source"]
    assert "90-minute" not in source and "build stage" not in source


def test_the_default_trial_budget_is_three_times_the_most_trials_a_measured_search_made() -> None:
    rows = rs.load_defaults()
    budget, source = int(rows["BED-TRIALS"]["value"]), rows["BED-TRIALS"]["source"]
    assert budget >= 3 * 15 and int(rows["BED-TRIALS-MAX"]["value"]) == 2 * budget, budget
    assert "15 trials after its start" in source and "three times that is 45" in source, source
    assert "the reading of the bed at its start and the one trial again" in source, source


def test_a_closed_loop_that_cannot_settle_takes_twelve_passes_and_ends_as_a_result() -> None:
    hysys, block = _built_loop()
    hysys.T0 = LOOP_LIMIT + 40.0
    block.hold()
    block.release()
    record = rs.run(block, h.d0_record(TWO_BEDS), [h.reaction()], {"trial_budget": 2}, limits=(limit(LOOP_LIMIT),),
                    mode="closed_loop")
    assert record["error"] is None, record["error"]
    result = record["result"]
    assert result["max_passes"] == GENERAL_ROWS["BED-PASSES-MAX"]
    assert len(result["passes"]) == GENERAL_ROWS["BED-PASSES-MAX"]
    assert all(p["off"] == ["Bed-A", "Bed-B"] for p in result["passes"])
    assert not result["settled"] and not record["ok"]
    assert all(b["trial_budget"] == 3 for b in result["beds"])


SEARCH_ENDS = ("in_band", "trial_budget_used", "two_steps_no_closer", "unknown_twice", "unknown_at_start", "no_limit",
               "used_up_by_an_earlier_bed", "no_base_component_reaches_the_reactor", "first_base_component_absent",
               "volume_cap", "exit_levelled", "past_limit_bound", "converted_at_start", "loop_bound", "loop_fell",
               "held_short")


class _UnsolvedBetween(h.StepFakeHysys):
    UNSOLVED_M3 = (2.2, 3.5)

    def step_solve(self) -> None:
        super().step_solve()
        streams = self.step_case.Flowsheet.MaterialStreams.items
        low, high = self.UNSOLVED_M3
        for name, _inlet, outlet in self.step_beds:
            if low <= self.step_case.Flowsheet.Operations.items[name].volume < high:
                streams[outlet].clear()


def _given(volume: float, **params) -> dict:
    return {"beds": {"Bed-A": {"volume_m3": volume}}, **params}


def _volume_cap(ratio: float) -> dict:
    rows = rs.load_defaults()
    return {**rows, rs.VOLUME_RATIO_ROW: {**rows[rs.VOLUME_RATIO_ROW], "value": repr(float(ratio))}}


def _volume_for(exit_C: float = 339.0) -> float:
    return -h.StepFakeHysys.V_SCALE * math.log(1 - (exit_C - 300.0) / h.StepFakeHysys.DT_AD)


def _one_bed_on(fake_class, params):
    hysys = fake_class(order=h.ORDER, base="Comp-A", product="Comp-C", beds=ONE_BED,
                       feed=("Feed-1", 300.0, 900.0, {"Comp-A": 0.02, "Comp-B": 0.05}))
    block = h.FakeBlock(hysys)
    return block, rs.run(block, h.d0_record(ONE_BED), [h.reaction()], params, limits=(limit(340.0),))


def _min_limit():
    block = h.FakeBlock(h.fake(ONE_BED))
    return block, rs.run(block, h.d0_record(ONE_BED), [h.reaction()], {}, limits=(limit(330.0, "min"),))


def _default_rows():
    hysys = h.fake(ONE_BED)
    bed = hysys.step_case.Flowsheet.Operations.items["Bed-A"]
    bed.TubeDiameterValue, bed.PressureDropValue = -32767.0, -32767.0
    block = h.FakeBlock(hysys)
    return block, rs.run(block, h.d0_record(ONE_BED), [h.reaction()], {}, limits=(limit(340.0),))


def _new_bed_defaults():
    hysys = h.fake(ONE_BED)
    _new_bed(hysys, -2147467259)
    block = h.FakeBlock(hysys)
    return block, rs.run(block, h.d0_record(ONE_BED), [h.reaction()], {}, limits=(limit(340.0),))


def _loop(params, *, bound=LOOP_LIMIT, hot=False, shrink=None, **kw):
    hysys, block = _built_loop()
    if hot:
        hysys.T0 = LOOP_LIMIT + 40.0
    if shrink is not None:
        hysys.step_case.Flowsheet.Operations.items["Bed-A"].TubeLengthValue *= shrink
    if hot or shrink is not None:
        block.hold()
        block.release()
    record = rs.run(block, h.d0_record(TWO_BEDS), [h.reaction()], params,
                    limits=() if bound is None else (limit(bound),), mode="closed_loop", **kw)
    return block, record


def _loop_error():
    _hysys, block = _built_loop()
    original, seen = block.call, {"n": 0}

    def call(label, fn, record):
        if label == "pfr.VoidFraction.get":
            seen["n"] += 1
            if seen["n"] == 7:
                raise RuntimeError("a read failed")
        return original(label, fn, record)

    block.call = call
    return block, rs.run(block, h.d0_record(TWO_BEDS), [h.reaction()], {}, limits=(limit(LOOP_LIMIT),),
                         mode="closed_loop")


CASES = {
    "one bed to 340 C": lambda: _run(ONE_BED, 340.0)[1:],
    "two beds to 340 C": lambda: _run(TWO_BEDS, 340.0)[1:],
    "no limit, 3 m3 given": lambda: _run(ONE_BED, None, _given(3.0))[1:],
    "a limit the exit cannot reach": lambda: _run(ONE_BED, 500.0)[1:],
    "a min limit on the other side": _min_limit,
    "the default rows": _default_rows,
    "a new bed whose geometry reads raise E_FAIL": _new_bed_defaults,
    "a start far below":
        lambda: _run(ONE_BED, 340.0, _given(_volume_for() / 2**15.5), defaults=_volume_cap(1e6))[1:],
    "a start far below, five trials":
        lambda: _run(ONE_BED, 340.0, _given(_volume_for() / 2**15.5, trial_budget=5))[1:],
    "a start of 9 m3": lambda: _run(ONE_BED, 340.0, _given(9.0))[1:],
    "a start in the band": lambda: _run(ONE_BED, 340.0, _given(_volume_for()))[1:],
    "unknown at a start of 9 m3": lambda: _one_bed_on(_UnsolvedAbove, _given(9.0)),
    "unknown twice inside the bracket": lambda: _one_bed_on(_UnsolvedBetween, _given(1.0)),
    "the budget ends inside the bracket": lambda: _run(ONE_BED, 340.0, _given(1.0, trial_budget=3))[1:],
    "a budget of one, raised to three":
        lambda: _run(ONE_BED, 340.0, _given(_volume_for(339.5) / 2, trial_budget=1))[1:],
    "the bracket on the budget's last trial, in the band":
        lambda: _run(ONE_BED, 340.0, _given(_volume_for(339.5) / 8, trial_budget=3))[1:],
    "closed loop": lambda: _loop({}),
    "closed loop, one pass of 12 trials": lambda: _loop({"trial_budget": 12}, max_passes=1),
    "closed loop, no limit": lambda: _loop({}, bound=None),
    "closed loop that cannot settle": lambda: _loop({"trial_budget": 2}, hot=True),
    "closed loop, an error in its second pass": _loop_error,
    "closed loop, its first bed far short of its band": lambda: _loop({"trial_budget": 4}, shrink=2**-6),
}

TRIALS_PUT = {
    "one bed to 340 C": (426, "AAAAAAA", (
        63.0290557764, 31.5145278882, 15.7572639441, 7.87863197205, 3.93931598602, 1.96965799301, 3.47736094843)),
    "two beds to 340 C": (728, "ABAAAAAABBBBBBB", (
        63.0290557764, 63.0290557764, 31.5145278882, 15.7572639441, 7.87863197205, 3.93931598602, 1.96965799301,
        3.47736094843, 54.8287171933, 27.4143585967, 13.7071792983, 6.85358964917, 3.42679482458, 1.71339741229,
        2.4021502061)),
    "no limit, 3 m3 given": (210, "A", (3.81971863421,)),
    "a limit the exit cannot reach": (392, "AAAAAA", (
        63.0290557764, 126.058111553, 252.116223106, 504.232446211, 1008.46489242, 63.0290557764)),
    "a min limit on the other side": (324, "AAAA", (63.0290557764, 126.058111553, 252.116223106, 63.0290557764)),
    "the default rows": (434, "AAAAAAA", (
        63.0290557764, 31.5145278882, 15.7572639441, 7.87863197205, 3.93931598602, 1.96965799301, 3.47736094843)),
    "a new bed whose geometry reads raise E_FAIL": (432, "AAAAAAA", (
        63.0290557764, 31.5145278882, 15.7572639441, 7.87863197205, 3.93931598602, 1.96965799301, 3.47736094843)),
    "a start far below": (822, "AAAAAAAAAAAAAAAAAAA", (
        7.34644231144e-05, 0.000146928846229, 0.000293857692457, 0.000587715384915, 0.00117543076983, 0.00235086153966,
        0.00470172307932, 0.00940344615864, 0.0188068923173, 0.0376137846345, 0.0752275692691, 0.150455138538,
        0.300910277076, 0.601820554153, 1.20364110831, 2.40728221661, 4.81456443322, 3.54368887237, 3.41765704418)),
    "a start far below, five trials": (380, "AAAAAA", (
        7.34644231144e-05, 0.000146928846229, 0.000293857692457, 0.000587715384915, 0.00117543076983,
        0.00235086153966)),
    "a start of 9 m3": (346, "AAAAA", (11.4591559026, 5.72957795131, 2.86478897565, 3.53424177841, 3.41119548651)),
    "a start in the band": (210, "A", (3.40441115919,)),
    "unknown at a start of 9 m3": (210, "A", (11.4591559026,)),
    "unknown twice inside the bracket": (380, "AAAAAA", (
        1.27323954474, 2.54647908947, 5.09295817894, 3.54981404075, 3.04814656511, 2.54647908947)),
    "the budget ends inside the bracket": (346, "AAAAA", (
        1.27323954474, 2.54647908947, 5.09295817894, 3.54981404075, 2.54647908947)),
    "a budget of one, raised to three": (312, "AAAA", (
        1.73345111381, 3.46690222761, 3.41412068759, 3.46690222761)),
    "the bracket on the budget's last trial, in the band": (312, "AAAA", (
        0.433362778452, 0.866725556903, 1.73345111381, 3.46690222761)),
    "closed loop": (1770, "ABAAAAAAABBBBBBBAAAABBBAABBAB", (
        63.0290557764, 63.0290557764, 31.5145278882, 15.7572639441, 7.87863197205, 3.93931598602, 1.96965799301,
        0.984828996506, 1.40400571924, 41.8191080343, 20.9095540171, 10.4547770086, 5.22738850428, 2.61369425214,
        4.56750391689, 4.45379866167, 1.53107909354, 1.82077015167, 2.57495784246, 3.07374423384, 4.08415138037,
        3.43434825511, 2.97204956061, 3.35194185524, 3.71229821146, 2.72538146368, 2.57786448156, 4.04828990556,
        2.36391215242)),
    "closed loop, one pass of 12 trials": (1206, "ABAAAAAAABBBBBBBAAAABBB", (
        63.0290557764, 63.0290557764, 31.5145278882, 15.7572639441, 7.87863197205, 3.93931598602, 1.96965799301,
        0.984828996506, 1.40400571924, 41.8191080343, 20.9095540171, 10.4547770086, 5.22738850428, 2.61369425214,
        4.56750391689, 4.45379866167, 1.53107909354, 1.82077015167, 2.57495784246, 3.07374423384, 4.08415138037,
        3.43434825511, 2.97204956061)),
    "closed loop, no limit": (968, "ABAAAAAAABBBBBBB", (
        63.0290557764, 63.0290557764, 31.5145278882, 15.7572639441, 7.87863197205, 3.93931598602, 1.96965799301,
        0.984828996506, 1.40400571924, 41.8191080343, 20.9095540171, 10.4547770086, 5.22738850428, 2.61369425214,
        4.56750391689, 4.45379866167)),
    "closed loop that cannot settle": (5398, "ABAAAAAAABBBBBBBAAABBBAAABBBAAABBBAAABBBAAABBBAAABBBAAABBBAAABBBAAABBBAAABBBAAABBBAAABBB", (
        63.0290557764, 63.0290557764, 31.5145278882, 15.7572639441, 7.87863197205, 3.93931598602, 1.96965799301,
        0.984828996506, 1.40400571924, 41.8191080343, 20.9095540171, 10.4547770086, 5.22738850428, 2.61369425214,
        4.56750391689, 4.45379866167, 1.28747892123, 1.08263640958, 0.76553954677, 4.08415138037, 3.43434825511,
        2.42845094014, 0.702002859622, 0.590311688154, 0.417413397707, 2.22689933084, 1.87259166443, 1.32412226431,
        0.382769773385, 0.321869730307, 0.227596268959, 1.21422547007, 1.02103784509, 0.721982784113, 0.208706698854,
        0.175500714905, 0.124097745613, 0.662061132156, 0.556724832709, 0.393663904463, 0.113798134479, 0.0956924433463,
        0.0676647755985, 0.360991392057, 0.303556367518, 0.214646765944, 0.0620488728063, 0.0521766747134,
        0.0368944805096, 0.196831952232, 0.165515283039, 0.117036979027, 0.0338323877992, 0.0284495336199,
        0.0201168581442, 0.107323382972, 0.0902478480142, 0.0638148653183, 0.0184472402548, 0.0155122182016,
        0.0109687946816, 0.0585184895135, 0.0492079880579, 0.0347953020443, 0.0100584290721, 0.00845809694981,
        0.00598077770914, 0.0319074326592, 0.026830845743, 0.0189722729699, 0.00548439734079, 0.0046118100637,
        0.00326104216959, 0.0173976510222, 0.0146296223784, 0.0103447051899, 0.00299038885457, 0.00251460726802,
        0.00177809585124, 0.00948613648493, 0.00797685816479, 0.00564049050089, 0.00163052108479, 0.0013710993352,
        0.000969513637599, 0.00517235259497, 0.00434941275554, 0.00307549925362)),
    "closed loop, an error in its second pass": (1216, "ABAAAAAAABBBBBBBAAAABBB", (
        63.0290557764, 63.0290557764, 31.5145278882, 15.7572639441, 7.87863197205, 3.93931598602, 1.96965799301,
        0.984828996506, 1.40400571924, 41.8191080343, 20.9095540171, 10.4547770086, 5.22738850428, 2.61369425214,
        4.56750391689, 4.45379866167, 1.53107909354, 1.82077015167, 2.57495784246, 3.07374423384, 4.08415138037,
        3.43434825511, 2.97204956061)),
    "closed loop, its first bed far short of its band": (3342, "ABAAAAAAABBBBBBBAAAABBBAAAABAAAABBAAAAABBAAABBBAABAABB", (
        63.0290557764, 63.0290557764, 31.5145278882, 15.7572639441, 7.87863197205, 3.93931598602, 1.96965799301,
        0.984828996506, 1.40400571924, 41.8191080343, 20.9095540171, 10.4547770086, 5.22738850428, 2.61369425214,
        4.56750391689, 4.45379866167, 0.0239231108366, 0.0284495336199, 0.0402337162884, 0.0804674325768, 4.85690188029,
        5.77586227291, 6.67166839716, 0.0877503574527, 0.104353349427, 0.147577922038, 0.295155844077, 6.11794689511,
        0.321869730307, 0.382769773385, 0.541318204788, 1.08263640958, 5.61018203893, 4.84136458668, 1.18062337631,
        1.40400571924, 1.9855639298, 3.13445599848, 1.9855639298, 4.43955090061, 3.81699999892, 2.16527281915,
        2.57495784246, 3.35277413349, 3.50020443192, 2.94330935946, 2.78297028287, 3.65622611846, 3.81598459052,
        2.55199500151, 4.16136070369, 3.96252013293, 2.34018973463, 2.4456160813)),
}

SEARCH_END = {
    "one bed to 340 C": ["in_band"],
    "two beds to 340 C": ["in_band", "in_band"],
    "no limit, 3 m3 given": ["no_limit"],
    "a limit the exit cannot reach": ["two_steps_no_closer"],
    "a min limit on the other side": ["two_steps_no_closer"],
    "the default rows": ["in_band"],
    "a new bed whose geometry reads raise E_FAIL": ["in_band"],
    "a start far below": ["in_band"],
    "a start far below, five trials": ["trial_budget_used"],
    "a start of 9 m3": ["in_band"],
    "a start in the band": ["in_band"],
    "unknown at a start of 9 m3": ["unknown_at_start"],
    "unknown twice inside the bracket": ["unknown_twice"],
    "the budget ends inside the bracket": ["trial_budget_used"],
    "a budget of one, raised to three": ["in_band"],
    "the bracket on the budget's last trial, in the band": ["in_band"],
    "closed loop": ["in_band", "in_band"],
    "closed loop, one pass of 12 trials": ["in_band", "in_band"],
    "closed loop, no limit": ["no_limit", "no_limit"],
    "closed loop that cannot settle": ["trial_budget_used", "trial_budget_used"],
    "closed loop, its first bed far short of its band": ["in_band", "in_band"],
}


@pytest.mark.parametrize("case", list(CASES))
def test_the_search_makes_the_same_calls_as_before_it_said_why_it_ended(case: str) -> None:
    block, _record = CASES[case]()
    entries, beds, lengths = TRIALS_PUT[case]
    puts = [e for e in block.log if e.get("event") == "begin" and e["label"] == "pfr.TubeLengthValue.put"]
    assert len(block.log) == entries
    assert "".join(e["name"][-1] for e in puts) == beds
    assert len(puts) == len(lengths) and all(math.isclose(e["value"], x, rel_tol=1e-9) for e, x in zip(puts, lengths))


@pytest.mark.parametrize("case", list(SEARCH_END))
def test_each_bed_says_why_its_search_ended(case: str) -> None:
    _block, record = CASES[case]()
    assert record["error"] is None, record["error"]
    result = record["result"]
    assert [b["search_end"] for b in result["beds"]] == SEARCH_END[case]
    assert set(SEARCH_END[case]) <= set(SEARCH_ENDS)
    sizing = "sizing_met" if result["mode"] == "closed_loop" else "met"
    if result["target"] is not None:
        assert all(b[sizing] == (b["search_end"] == "in_band" or b["name"] in MET_SHORT.get(case, ()))
                   for b in result["beds"])
        assert all((b["short_of_band"] in rs.SHORT_OF_BAND) == (b["name"] in MET_SHORT.get(case, ()))
                   for b in result["beds"])
    if result["mode"] == "closed_loop":
        assert all(s["search_end"] in SEARCH_ENDS for p in result["passes"] for s in p["beds"])
        assert [s["search_end"] for s in result["passes"][-1]["beds"]] == SEARCH_END[case]


def test_a_closed_loop_bed_carries_its_last_passs_search_end_not_its_first() -> None:
    _block, record = CASES["closed loop, its first bed far short of its band"]()
    result = record["result"]
    assert [s["search_end"] for s in result["passes"][0]["beds"]] == ["trial_budget_used", "in_band"]
    assert [b["search_end"] for b in result["beds"]] == [s["search_end"] for s in result["passes"][-1]["beds"]]
    assert [b["search_end"] for b in result["beds"]] == ["in_band", "in_band"] and result["settled"]
    lapsed = [(p["pass"], s["bound_lapsed"]) for p in result["passes"] for s in p["beds"] if s.get("bound_lapsed")]
    assert [k for k, _ in lapsed] == [5] and lapsed[0][1]["read_now_C"] < lapsed[0][1]["read_before_C"] - 1.0
    assert all("bound_lapsed" in s for p in result["passes"] for s in p["beds"])


def test_a_closed_loop_ended_by_an_error_keeps_the_search_end_of_each_finished_pass() -> None:
    _block, record = CASES["closed loop, an error in its second pass"]()
    passes = record["error"]["progress"]["passes"]
    assert len(passes) == 1 and [s["search_end"] for s in passes[0]["beds"]] == ["in_band", "in_band"]


BUILD_BED_KEYS = {"name", "inlet", "outlet", "solved", "met", "volume_m3", "diameter_m", "tubes", "void_fraction",
                  "outlet_temperature_C", "conversion", "first_volume_m3", "trials", "hysys_read_at_start"}

LOOP_BED_KEYS = {"name", "inlet", "outlet", "solved", "met", "volume_m3", "diameter_m", "tubes", "void_fraction",
                 "outlet_temperature_C", "conversion", "sizing_met", "start_volume_m3", "trials"}


def test_the_beds_gain_search_end_and_short_of_band_and_the_result_keeps_every_other_key() -> None:
    added = {"search_end", "short_of_band", "trial_budget", "volume_cap_m3"}
    assert rs.SEARCH_ENDS == SEARCH_ENDS
    assert rs.SHORT_OF_BAND == ("base_component_converted", "exit_no_closer", "exit_levelling_off",
                                "used_up_by_an_earlier_bed", "conversion_levelling_off", "short_at_full_conversion")
    _block, built = CASES["two beds to 340 C"]()
    _block, loop = CASES["closed loop"]()
    assert set(built["result"]) == {"mode", "set_name", "reactions", "law_after_release", "first_release", "target",
                                    "limits_not_applied", "beds", "met"}
    assert all(set(b) == BUILD_BED_KEYS | added for b in built["result"]["beds"])
    result = loop["result"]
    assert set(result) == {"mode", "set_name", "target", "limits_not_applied", "band_K", "max_passes", "passes",
                           "passes_end", "time_stop", "settled", "beds", "sizings_met", "met"}
    assert all(set(b) == LOOP_BED_KEYS | added | {rs.BOUND_GAP_KEY} for b in result["beds"])
    for p in result["passes"]:
        assert set(p) == {"pass", "beds", "trials", "releases", "off", "after"}
        assert all(set(s) == (BUILD_BED_KEYS - {"trials"}) | {"trial_count", "bound_lapsed", rs.BOUND_GAP_KEY} | added
                   for s in p["beds"])
        assert all(set(a) == {"name", "volume_m3", "outlet_temperature_C", "solved", "met"} for a in p["after"])


@pytest.mark.parametrize(
    ("f", "tol", "budget", "tried", "end"),
    [
        (lambda x: x - 1.5, 1.0, 30, [], "in_band"),
        (lambda x: x - 4.5, 1.0, 30, [2.0, 4.0], "in_band"),
        (lambda x: x - 6.0, 1.0, 30, [2.0, 4.0, 8.0, 6.0], "in_band"),
        (lambda x: None if x >= 7.0 else x - 6.0, 1.0, 30, [2.0, 4.0, 8.0, 6.0, 6.0], "in_band"),
        (lambda x: None if 5.5 <= x < 6.5 else x - 6.0, 1.0, 30, [2.0, 4.0, 8.0, 6.0, 5.0], "in_band"),
        (lambda x: -5.0 - x, 1.0, 30, [2.0, 4.0], "two_steps_no_closer"),
        (lambda x: -3.0, 1.0, 30, [2.0, 4.0], "two_steps_no_closer"),
        (lambda x: x - 1000.0, 1.0, 3, [2.0, 4.0, 8.0], "trial_budget_used"),
        (lambda x: x - 6.0, 1.0, 3, [2.0, 4.0, 8.0], "trial_budget_used"),
        (lambda x: x * x - 30.0, 0.01, 5, [2.0, 4.0, 8.0, 5.166666666666667, 5.417721518987341], "trial_budget_used"),
        (lambda x: None if 4.5 <= x < 7.5 else x - 6.0, 1.0, 30, [2.0, 4.0, 8.0, 6.0, 5.0], "unknown_twice"),
    ],
    ids=["a start in the band", "doubling reaches the band", "a bracket, then the Illinois rule",
         "an unknown reading bounds the doubling", "unknown once inside the bracket", "an exit that recedes",
         "a flat exit", "no bracket within the budget", "the bracket on the budget's last trial",
         "the budget ends inside the bracket", "unknown twice inside the bracket"],
)
def test_the_search_on_invented_functions_returns_why_it_ended(f, tol, budget, tried, end) -> None:
    made = []

    def trial(x):
        made.append(x)
        return f(x)

    ended = rs._search(trial, 1.0, f(1.0), tol, budget)
    assert len(made) == len(tried) and all(math.isclose(a, b, rel_tol=1e-12) for a, b in zip(made, tried))
    assert ended == end


MET_SHORT = {"a limit the exit cannot reach": ("Bed-A",)}
TOL = float(rs.load_defaults()["BED-SIZE-TOL-K"]["value"])


def _full() -> float:
    return float(rs.load_defaults()["BED-CONV-FULL"]["value"])


class _Lean(h.StepFakeHysys):
    DT_AD = 0.3


def _lean(beds, target, params=None):
    hysys = _Lean(order=h.ORDER, base="Comp-A", product="Comp-C", beds=beds,
                  feed=(beds[0][1], 300.0, 900.0, {"Comp-A": 0.02, "Comp-B": 0.05}))
    block = h.FakeBlock(hysys)
    record = rs.run(block, h.d0_record(beds), [h.reaction()], params or {}, limits=(limit(target),))
    return block, record


def _short_of(T: float, target: float) -> bool:
    return T < target - 2 * TOL


def test_the_row_of_a_full_conversion_is_an_operational_limit() -> None:
    row = rs.load_defaults()["BED-CONV-FULL"]
    assert row["rule"] == "value" and 0.99 <= float(row["value"]) < 1.0 and "operational limit" in row["source"]


def test_beds_on_a_lean_feed_pass_short_of_their_band_at_their_first_volume() -> None:
    _block, record = _lean(TWO_BEDS, 340.0)
    assert record["error"] is None and record["ok"] and record["result"]["met"]
    first, second = record["result"]["beds"]
    assert first["met"] and first["solved"] and first["search_end"] == "two_steps_no_closer"
    assert first["short_of_band"] in rs.SHORT_OF_BAND
    assert _short_of(first["outlet_temperature_C"], 340.0) and first["conversion"] > 0
    assert math.isclose(first["volume_m3"], first["trials"][0]["volume_m3"], rel_tol=1e-9)
    assert first["trials"][-1]["length_m"] == min(t["length_m"] for t in first["trials"])
    assert second["met"] and second["solved"] and second["search_end"] == second["short_of_band"] == rs.USED_UP
    assert len(second["trials"]) == 1 and second["conversion"] is None
    assert _short_of(second["outlet_temperature_C"], 340.0)
    assert math.isclose(second["volume_m3"], first["first_volume_m3"], rel_tol=1e-9)


def test_a_bed_met_short_of_its_band_ends_at_the_smallest_length_near_its_highest_exit() -> None:
    _hysys, _block, record = _run(ONE_BED, 500.0, _given(1.0))
    bed = record["result"]["beds"][0]
    known = [t for t in bed["trials"] if t["known"]]
    highest = max(t["outlet_temperature_C"] for t in known)
    near = [t for t in known if t["outlet_temperature_C"] >= highest - TOL]
    assert len(near) < len(known) and bed["trials"][-1]["length_m"] == min(t["length_m"] for t in near)
    assert bed["met"] and highest - TOL <= bed["outlet_temperature_C"] < highest


def test_a_fully_converted_bed_short_of_its_band_is_met_when_the_budget_ends_its_search() -> None:
    for budget in (1, 2, 3):
        _hysys, _block, record = _run(ONE_BED, 500.0, _given(40.0, trial_budget=budget))
        bed = record["result"]["beds"][0]
        assert record["ok"] and bed["met"] and bed["search_end"] == "trial_budget_used" and bed["trial_budget"] == 3
        assert bed["short_of_band"] == "base_component_converted" and len(bed["trials"]) == 5
        assert bed["trials"][0]["conversion"] >= _full() and math.isclose(bed["volume_m3"], 40.0, rel_tol=1e-9)


def test_a_bed_short_of_its_band_whose_search_the_budget_cut_is_not_met() -> None:
    _hysys, _block, record = _run(ONE_BED, 500.0, _given(1.0, trial_budget=1))
    bed = record["result"]["beds"][0]
    assert not record["ok"] and not bed["met"] and bed["search_end"] == "trial_budget_used"
    assert bed["short_of_band"] is None and max(t["conversion"] for t in bed["trials"]) < _full()
    assert bed["trial_budget"] == 3 and len(bed["trials"]) == 4


def test_a_trial_budget_below_the_least_that_can_decide_is_raised_to_it() -> None:
    rows = rs.load_defaults()
    row = rows[rs.BUDGET_MIN_ROW]
    assert row["rule"] == "value" and int(row["value"]) == 3 and "operational limit" in row["source"]
    assert int(row["value"]) <= int(rows["BED-TRIALS"]["value"])
    record = _shaped(_Equilibrium, 400.0, _given(40.0, trial_budget=1))
    bed = record["result"]["beds"][0]
    assert bed["trial_budget"] == 3 and bed["search_end"] == "trial_budget_used"
    assert [t["volume_m3"] for t in bed["trials"][:4]] == pytest.approx([40.0, 80.0, 160.0, 320.0])
    assert record["ok"] and bed["met"] and bed["short_of_band"] == "exit_levelling_off"
    assert math.isclose(bed["volume_m3"], 40.0, rel_tol=1e-9)
    for params, kept in ((_given(1.0, trial_budget=4), 4), (_given(1.0), int(rows["BED-TRIALS"]["value"]))):
        _hysys, _block, other = _run(ONE_BED, 340.0, params)
        assert other["result"]["beds"][0]["trial_budget"] == kept
    assert rs.check_params({"trial_budget": 1}, h.d0_record(ONE_BED), [h.reaction()]) == []


def test_a_bed_past_its_limit_at_every_trial_is_never_met() -> None:
    _hysys, _block, record = _run(ONE_BED, 340.0, {"trial_budget": 30}, T_feed=345.0)
    bed = record["result"]["beds"][0]
    assert not record["ok"] and not bed["met"] and bed["search_end"] == "trial_budget_used"
    assert bed["short_of_band"] is None and all(t["outlet_temperature_C"] > 340.0 for t in bed["trials"])


def test_a_closed_loop_whose_beds_cannot_reach_their_band_settles_in_one_pass_short_of_it() -> None:
    hysys, block = _built_loop()
    hysys.DT_AD, hysys.COUPLING_K = 0.3, 0.0
    block.hold()
    block.release()
    record = rs.run(block, h.d0_record(TWO_BEDS), [h.reaction()], {}, limits=(limit(LOOP_LIMIT),), mode="closed_loop")
    assert record["error"] is None, record["error"]
    result = record["result"]
    assert len(result["passes"]) == 1 and result["settled"] and result["met"] and result["sizings_met"] and record["ok"]
    ends = {bed["name"]: (bed["search_end"], bed["short_of_band"]) for bed in result["beds"]}
    assert ends == {"Bed-A": ("two_steps_no_closer", "exit_no_closer"),
                    "Bed-B": ("two_steps_no_closer", "exit_no_closer")}
    for bed in result["beds"]:
        assert bed["met"] and bed["sizing_met"] and _short_of(bed["outlet_temperature_C"], LOOP_LIMIT)
    assert all(s["short_of_band"] in rs.SHORT_OF_BAND for s in result["passes"][0]["beds"])


def test_a_closed_loop_bed_met_short_of_its_band_is_off_when_a_later_bed_moved_its_exit() -> None:
    hysys, block = _built_loop()
    hysys.DT_AD = 5.0
    hysys.step_case.Flowsheet.Operations.items["Bed-B"].TubeLengthValue *= 2**-6
    block.hold()
    block.release()
    record = rs.run(block, h.d0_record(TWO_BEDS), [h.reaction()], {}, limits=(limit(LOOP_LIMIT),), mode="closed_loop")
    assert record["error"] is None, record["error"]
    result = record["result"]
    first = result["passes"][0]
    assert [s["met"] for s in first["beds"]] == [True, True] and first["off"] == ["Bed-A"]
    assert len(result["passes"]) == 2 and result["passes"][-1]["off"] == [] and result["settled"] and result["met"]
    for bed in result["beds"]:
        assert bed["met"] and bed["sizing_met"] and _short_of(bed["outlet_temperature_C"], LOOP_LIMIT)


class _Shaped(h.StepFakeHysys):
    def shape(self, V: float) -> tuple[float, float]:
        raise NotImplementedError

    def step_solve(self) -> None:
        self.step_releases += 1
        streams = self.step_case.Flowsheet.MaterialStreams.items
        [(name, inlet, outlet)] = self.step_beds
        bed, source = self.step_case.Flowsheet.Operations.items[name], streams[inlet]
        if bed.ReactionSet is None or not bed.volume > 0 or source.T is None:
            streams[outlet].clear()
            return
        x, rise = self.shape(bed.volume)
        flows = dict(source.flows)
        reacted = flows[self.step_base] * x
        flows[self.step_base] -= reacted
        flows[self.step_product] += reacted
        streams[outlet].set(source.T + rise, source.P - bed.PressureDropValue, flows)


class _Equilibrium(_Shaped):
    def shape(self, V):
        x = 0.55 * (1.0 - math.exp(-V / 4.0))
        return x, 80.0 * x


class _Peaked(_Shaped):
    def shape(self, V):
        x = 1.0 - math.exp(-V / 4.0)
        return x, 80.0 * x - 60.0 * (1.0 - math.exp(-V / 40.0))


class _Creeping(_Shaped):
    def shape(self, V):
        x = 1.0 - math.exp(-V / 4.0)
        return x, 80.0 * x + 0.2 * V


def _shaped(fake_class, target, params, defaults=None):
    hysys = fake_class(order=h.ORDER, base="Comp-A", product="Comp-C", beds=ONE_BED,
                       feed=(ONE_BED[0][1], 300.0, 900.0, {"Comp-A": 0.02, "Comp-B": 0.05}))
    block = h.FakeBlock(hysys)
    return rs.run(block, h.d0_record(ONE_BED), [h.reaction()], params, limits=(limit(target),), defaults=defaults)


def test_a_bed_at_its_equilibrium_short_of_its_band_is_met_and_names_its_exit_no_closer() -> None:
    record = _shaped(_Equilibrium, 400.0, _given(1.0))
    bed = record["result"]["beds"][0]
    assert record["ok"] and bed["met"] and bed["search_end"] == "two_steps_no_closer"
    assert bed["short_of_band"] == "exit_no_closer" and max(t["conversion"] for t in bed["trials"]) < _full()
    assert _short_of(bed["outlet_temperature_C"], 400.0)


def test_a_response_that_peaks_between_two_trials_is_not_met_short_of_its_band() -> None:
    record = _shaped(_Peaked, 362.0, _given(1.0))
    bed = record["result"]["beds"][0]
    known = [t for t in bed["trials"] if t["known"]]
    assert bed["search_end"] == "two_steps_no_closer"
    assert all(_short_of(t["outlet_temperature_C"], 362.0) for t in known)
    assert not bed["met"] and bed["short_of_band"] is None and not record["ok"]
    peak = 300.0 + max(_Peaked.shape(None, v / 100.0)[1] for v in range(800, 1601))
    assert 362.0 - 2 * TOL <= peak <= 362.0


class _Bending(_Shaped):
    def shape(self, V):
        x = 1.0 - math.exp(-V / 4.0)
        return x, 80.0 * x + 0.002 * V * V


def test_a_fully_converted_bed_is_not_met_short_when_a_longer_trial_passed_its_band() -> None:
    record = _shaped(_Bending, 396.0, _given(32.0, trial_budget=3))
    bed = record["result"]["beds"][0]
    known = [t for t in bed["trials"] if t["known"]]
    assert any(t["outlet_temperature_C"] > 396.0 for t in known)
    assert all(t["conversion"] >= _full() for t in known if t["outlet_temperature_C"] <= 396.0)
    assert not bed["met"] and bed["short_of_band"] is None and bed["search_end"] == "trial_budget_used"


class _Dipping(_Shaped):
    def shape(self, V):
        x = 1.0 - math.exp(-V / 400.0)
        return x, 80.0 * x - 10.0 * (1.0 - math.exp(-V / 2.0))


def test_a_response_that_moves_away_first_and_rises_later_is_not_met_short_of_its_band() -> None:
    record = _shaped(_Dipping, 340.0, _given(1.0))
    bed = record["result"]["beds"][0]
    known = [t for t in bed["trials"] if t["known"]]
    assert bed["search_end"] == "two_steps_no_closer" and len(known) == 4
    assert all(_short_of(t["outlet_temperature_C"], 340.0) for t in known)
    assert known[0]["outlet_temperature_C"] - known[2]["outlet_temperature_C"] > 2 * TOL
    assert max(t["conversion"] for t in known) < _full()
    assert not bed["met"] and bed["short_of_band"] is None and not record["ok"]
    assert 300.0 + _Dipping.shape(None, 4000.0)[1] > 340.0


def test_a_bed_still_heating_after_its_base_component_is_used_up_is_not_met_short_of_its_band() -> None:
    record = _shaped(_Creeping, 440.0, _given(32.0, trial_budget=3))
    bed = record["result"]["beds"][0]
    known = [t for t in bed["trials"] if t["known"]]
    assert bed["search_end"] == "trial_budget_used" and len(known) == 4
    assert all(_short_of(t["outlet_temperature_C"], 440.0) for t in known)
    assert all(t["conversion"] >= _full() for t in known)
    assert all(b["outlet_temperature_C"] - a["outlet_temperature_C"] > TOL for a, b in zip(known, known[1:]))
    assert not bed["met"] and bed["short_of_band"] is None and not record["ok"]


class _Approaching(_Shaped):
    def shape(self, V):
        x = 0.55 * V / (V + 4.0)
        return x, 80.0 * x


class _Slow(_Shaped):
    def shape(self, V):
        x = 1.0 - math.exp(-V / 4000.0)
        return x, 80.0 * x


def test_a_bed_whose_exit_still_creeps_closer_when_the_budget_ends_is_met_short_of_its_band() -> None:
    record = _shaped(_Approaching, 400.0, _given(1.0, trial_budget=12), defaults=_volume_cap(1e6))
    bed = record["result"]["beds"][0]
    known = [t for t in bed["trials"] if t["known"]]
    assert bed["search_end"] == "trial_budget_used"
    assert math.isclose(max(t["volume_m3"] for t in known), 4096.0, rel_tol=1e-9)
    steps = [b["outlet_temperature_C"] - a["outlet_temperature_C"] for a, b in zip(known[:12], known[1:12])]
    assert all(s > 0 for s in steps) and steps[-1] <= steps[-2]
    assert record["ok"] and bed["met"] and bed["short_of_band"] == "exit_levelling_off"
    assert max(t["conversion"] for t in known) < _full() and _short_of(bed["outlet_temperature_C"], 400.0)
    highest = max(t["outlet_temperature_C"] for t in known)
    assert math.isclose(known[-1]["volume_m3"], 256.0, rel_tol=1e-9) and highest - bed["outlet_temperature_C"] <= TOL
    assert all(highest - t["outlet_temperature_C"] > TOL for t in known if t["volume_m3"] < 255.0)


def test_a_rise_that_grows_with_the_volume_is_not_met_short_when_the_budget_ends_its_search() -> None:
    record = _shaped(_Slow, 340.0, _given(1.0, trial_budget=4))
    bed = record["result"]["beds"][0]
    known = [t for t in bed["trials"] if t["known"]]
    highest = max(t["outlet_temperature_C"] for t in known)
    assert bed["search_end"] == "trial_budget_used" and all(highest - t["outlet_temperature_C"] <= TOL for t in known)
    assert all(_short_of(t["outlet_temperature_C"], 340.0) for t in known)
    assert not bed["met"] and bed["short_of_band"] is None and not record["ok"]
    assert 300.0 + _Slow.shape(None, 4000.0)[1] > 340.0


class _ColdSeed(h.StepFakeHysys):
    LEVEL = {"Bed-A": (1.0, 0.4), "Bed-B": (0.55, 1.6)}

    def step_solve(self) -> None:
        self.step_releases += 1
        streams = self.step_case.Flowsheet.MaterialStreams.items
        for i, (name, inlet, outlet) in enumerate(self.step_beds):
            bed, source = self.step_case.Flowsheet.Operations.items[name], streams[inlet]
            if i:
                previous = streams[self.step_beds[i - 1][2]]
                if previous.T is None:
                    source.clear()
                else:
                    source.set(previous.T - self.link_cooling_K, previous.P, previous.flows)
            if bed.ReactionSet is None or not bed.volume > 0 or source.T is None:
                streams[outlet].clear()
                continue
            level, dt = self.LEVEL[name]
            x = level * (1.0 - math.exp(-bed.volume / self.V_SCALE))
            flows = dict(source.flows)
            reacted = flows[self.step_base] * x
            flows[self.step_base] -= reacted
            flows[self.step_product] += reacted
            streams[outlet].set(source.T + dt * x, source.P - bed.PressureDropValue, flows)


def test_two_beds_on_a_cold_seed_pass_short_of_their_band_at_the_first_call() -> None:
    hysys = _ColdSeed(order=h.ORDER, base="Comp-A", product="Comp-C", beds=TWO_BEDS,
                      feed=(TWO_BEDS[0][1], 300.0, 900.0, {"Comp-A": 0.02, "Comp-B": 0.05}))
    params = {"beds": {"Bed-A": {"volume_m3": 1.0}, "Bed-B": {"volume_m3": 1.0}}}
    record = rs.run(h.FakeBlock(hysys), h.d0_record(TWO_BEDS), [h.reaction()], params, limits=(limit(340.0),))
    assert record["ok"] and record["result"]["met"]
    a, b = record["result"]["beds"]
    assert [a["search_end"], b["search_end"]] == ["two_steps_no_closer", "two_steps_no_closer"]
    assert [a["short_of_band"], b["short_of_band"]] == ["base_component_converted", "exit_no_closer"]
    assert max(t["conversion"] for t in b["trials"] if t["known"]) < _full()
    for bed in (a, b):
        assert bed["met"] and math.isclose(bed["volume_m3"], bed["first_volume_m3"], rel_tol=1e-9)
        assert all(_short_of(t["outlet_temperature_C"], 340.0) for t in bed["trials"] if t["known"])


class _ColdSeedFlat(_ColdSeed):
    V_SCALE = 1e-3
    LEVEL = {"Bed-A": (0.9993, 0.4), "Bed-B": (0.55, 1.6)}


def test_two_beds_on_a_cold_seed_whose_exits_are_flat_from_their_first_volume_pass_short_of_their_band() -> None:
    hysys = _ColdSeedFlat(order=h.ORDER, base="Comp-A", product="Comp-C", beds=TWO_BEDS,
                          feed=(TWO_BEDS[0][1], 300.0, 900.0, {"Comp-A": 0.02, "Comp-B": 0.05}))
    params = {"beds": {"Bed-A": {"volume_m3": 1.0}, "Bed-B": {"volume_m3": 1.0}}}
    record = rs.run(h.FakeBlock(hysys), h.d0_record(TWO_BEDS), [h.reaction()], params, limits=(limit(340.0),))
    assert record["ok"] and record["result"]["met"]
    a, b = record["result"]["beds"]
    assert [a["short_of_band"], b["short_of_band"]] == ["base_component_converted", "conversion_levelling_off"]
    assert [a["search_end"], b["search_end"]] == ["two_steps_no_closer", "two_steps_no_closer"]
    assert max(t["conversion"] for t in b["trials"] if t["known"]) < _full()
    for bed in (a, b):
        exits = {t["outlet_temperature_C"] for t in bed["trials"] if t["known"]}
        assert bed["met"] and len(exits) == 1 and math.isclose(bed["volume_m3"], bed["first_volume_m3"], rel_tol=1e-9)


class _FlatFromStart(_Shaped):
    def shape(self, V):
        return 0.55, 80.0 * 0.55


class _FlatCooling(_Shaped):
    def shape(self, V):
        return 0.55, -10.0 * 0.55


class _LeanRead(_Shaped):
    def shape(self, V):
        x = 0.3 + 0.1 * (1.0 - math.exp(-V / 8.0))
        return x, round(0.1 * x, 2)


class _DormantRead(_Shaped):
    def shape(self, V):
        x = 1.0 - math.exp(-V / 500.0)
        return x, 2.0 * round(40.0 * x)


def test_an_exit_flat_from_its_first_trial_at_an_equilibrium_is_met_short_of_its_band() -> None:
    record = _shaped(_FlatFromStart, 360.0, _given(1.0))
    bed = record["result"]["beds"][0]
    known = [t for t in bed["trials"] if t["known"]]
    assert bed["search_end"] == "two_steps_no_closer" and len({t["outlet_temperature_C"] for t in known}) == 1
    assert record["ok"] and bed["met"] and bed["short_of_band"] == "conversion_levelling_off"
    assert math.isclose(bed["volume_m3"], 1.0, rel_tol=1e-9) and _short_of(bed["outlet_temperature_C"], 360.0)
    assert not _short_of(300.0 + (known[-1]["outlet_temperature_C"] - 300.0) / known[-1]["conversion"], 360.0)
    cooled = _shaped(_FlatCooling, 360.0, _given(1.0))
    assert not cooled["ok"] and not cooled["result"]["beds"][0]["met"]
    assert cooled["result"]["beds"][0]["short_of_band"] is None


def test_an_exit_flat_from_its_first_trial_on_a_lean_feed_is_met_where_a_full_conversion_leaves_it_short() -> None:
    record = _shaped(_LeanRead, 340.0, _given(1.0))
    bed = record["result"]["beds"][0]
    known = [t for t in bed["trials"] if t["known"]]
    x = [t["conversion"] for t in known[:3]]
    assert bed["search_end"] == "two_steps_no_closer" and x[2] - x[1] > x[1] - x[0] > 0
    assert len({t["outlet_temperature_C"] for t in known}) == 1
    assert record["ok"] and bed["met"] and bed["short_of_band"] == "short_at_full_conversion"
    assert math.isclose(bed["volume_m3"], 1.0, rel_tol=1e-9)


def test_an_exit_flat_from_its_first_trial_whose_conversion_still_grows_is_not_met_short_of_its_band() -> None:
    record = _shaped(_DormantRead, 340.0, _given(1.0))
    bed = record["result"]["beds"][0]
    known = [t for t in bed["trials"] if t["known"]]
    assert bed["search_end"] == "two_steps_no_closer" and all(t["outlet_temperature_C"] == 300.0 for t in known)
    assert all(t["conversion"] >= 1.0 - _full() for t in known)
    assert not bed["met"] and bed["short_of_band"] is None and not record["ok"]
    assert 300.0 + _DormantRead.shape(None, 4000.0)[1] > 340.0


class _Shallow(_Shaped):
    def shape(self, V):
        x = 1.0 - math.exp(-V / 2000.0)
        return x, 80.0 * x - 0.5 * (1.0 - math.exp(-V / 2.0))


def test_an_exit_that_only_dips_within_the_tolerance_is_not_met_short_of_its_band() -> None:
    record = _shaped(_Shallow, 340.0, _given(1.0))
    bed = record["result"]["beds"][0]
    known = [t for t in bed["trials"] if t["known"]]
    exits = [t["outlet_temperature_C"] for t in known]
    assert bed["search_end"] == "two_steps_no_closer" and max(exits) - min(exits) <= TOL and exits[0] == max(exits)
    assert not bed["met"] and bed["short_of_band"] is None and not record["ok"]
    assert 300.0 + _Shallow.shape(None, 4000.0)[1] > 340.0


def test_a_bed_whose_inlet_lies_past_its_limit_is_not_met_short_of_its_band() -> None:
    _block, record = _min_limit()
    bed = record["result"]["beds"][0]
    known = [t for t in bed["trials"] if t["known"]]
    assert all(t["outlet_temperature_C"] > 330.0 + 2 * TOL for t in known)
    assert any(t["conversion"] >= _full() for t in known)
    assert not bed["met"] and bed["short_of_band"] is None and not record["ok"]


class _Revisit(_Shaped):
    def shape(self, V):
        seen = self.__dict__.setdefault("seen", set())
        x = 1.0 - math.exp(-V / 4.0)
        rise = 80.0 * x - (10.0 if round(V, 9) in seen else 0.0)
        seen.add(round(V, 9))
        return x, rise


def test_a_bed_whose_trial_at_the_volume_kept_reads_elsewhere_is_not_met_short_of_its_band() -> None:
    record = _shaped(_Revisit, 500.0, _given(1.0))
    bed = record["result"]["beds"][0]
    known = [t for t in bed["trials"] if t["known"]]
    assert max(t["outlet_temperature_C"] for t in known) - bed["outlet_temperature_C"] > TOL
    assert not bed["met"] and bed["short_of_band"] is None and not record["ok"]


class _RicherLoop(h.StepFakeHysys):
    def returned(self) -> float:
        b = self.step_case.Flowsheet.Operations.items["Bed-B"]
        return 1.0 - math.exp(-b.volume / 4.0) if b.ReactionSet is not None and b.volume > 0 else 0.0

    def first_bed(self, V: float, s: float) -> tuple[float, float]:
        x = 1.0 - math.exp(-V * (1.0 - 0.625 * s) / 4.0)
        return x, 300.0 + (40.0 + 3.125 * s) * x

    def step_solve(self) -> None:
        self.step_releases += 1
        streams, ops = self.step_case.Flowsheet.MaterialStreams.items, self.step_case.Flowsheet.Operations.items
        s, a, b = self.returned(), ops["Bed-A"], ops["Bed-B"]
        feed = {"Comp-A": 0.02, "Comp-B": 0.05, "Comp-C": 0.0}
        streams["Feed-1"].set(300.0, 900.0, feed)
        if a.ReactionSet is None or not a.volume > 0:
            for name in ("Link-1", "Link-2", "Out-2"):
                streams[name].clear()
            return
        x, T = self.first_bed(a.volume, s)
        fa = dict(feed)
        fa["Comp-A"] -= 0.02 * x
        fa["Comp-C"] += 0.02 * x
        streams["Link-1"].set(T, 900.0, fa)
        streams["Link-2"].set(T - 30.0, 900.0, fa)
        if b.ReactionSet is None or not b.volume > 0:
            streams["Out-2"].clear()
            return
        xb = 1.0 - math.exp(-b.volume / 4.0)
        fb = dict(fa)
        fb["Comp-A"] -= fb["Comp-A"] * xb
        fb["Comp-C"] += fa["Comp-A"] * xb
        streams["Out-2"].set(T - 30.0 + 40.0 * xb, 900.0, fb)


def test_a_closed_loop_bed_met_short_is_off_when_a_richer_feed_lowers_its_conversion() -> None:
    hysys = _RicherLoop(order=h.ORDER, base="Comp-A", product="Comp-C", beds=TWO_BEDS,
                        feed=(TWO_BEDS[0][1], 300.0, 900.0, {"Comp-A": 0.02, "Comp-B": 0.05}))
    block = h.FakeBlock(hysys)
    built = rs.run(block, h.d0_record(TWO_BEDS), [h.reaction()], {}, limits=(limit(343.5),))
    assert built["error"] is None
    ops = hysys.step_case.Flowsheet.Operations.items
    ops["Bed-B"].TubeLengthValue *= 2 ** -6
    ops["Bed-A"].TubeLengthValue *= 2 ** -3
    block.hold()
    block.release()
    record = rs.run(block, h.d0_record(TWO_BEDS), [h.reaction()], {}, limits=(limit(343.5),), mode="closed_loop")
    assert record["error"] is None, record["error"]
    first = record["result"]["passes"][0]
    [a] = [b for b in first["beds"] if b["name"] == "Bed-A"]
    assert a["short_of_band"] == "base_component_converted" and "Bed-A" in first["off"]
    assert record["result"]["met"] and len(record["result"]["passes"]) >= 2


def test_size_reads_the_full_conversion_row_when_no_value_is_given() -> None:
    import inspect

    assert inspect.signature(rs._size).parameters["full"].default is None


THREE_BEDS = [("Bed-A", "Feed-1", "Link-1"), ("Bed-B", "Link-2", "Link-3"), ("Bed-C", "Link-4", "Out-3")]


class _UsedUp(h.StepFakeHysys):
    RISE_K_S_PER_KMOL = 1000.0
    left = 0.0
    side_feed: tuple[int, float] | None = None
    left_from: tuple[int, float] | None = None
    side_from: tuple[int, tuple[int, float]] | None = None
    heat_from: tuple[int, float] | None = None

    def step_solve(self) -> None:
        self.step_releases += 1
        if self.left_from is not None and self.step_releases >= self.left_from[0]:
            self.left = self.left_from[1]
        if self.side_from is not None and self.step_releases >= self.side_from[0]:
            self.side_feed = self.side_from[1]
        if self.heat_from is not None and self.step_releases == self.heat_from[0]:
            feed = self.step_case.Flowsheet.MaterialStreams.items[self.step_beds[0][1]]
            feed.set(feed.T + self.heat_from[1], feed.P, dict(feed.flows))
            self.link_cooling_K += self.heat_from[1]
        streams = self.step_case.Flowsheet.MaterialStreams.items
        for i, (name, inlet, outlet) in enumerate(self.step_beds):
            bed, source = self.step_case.Flowsheet.Operations.items[name], streams[inlet]
            if i:
                previous = streams[self.step_beds[i - 1][2]]
                if previous.T is None:
                    source.clear()
                else:
                    flows = dict(previous.flows)
                    if self.side_feed is not None and self.side_feed[0] == i:
                        flows[self.step_base] += self.side_feed[1]
                    source.set(previous.T - self.link_cooling_K, previous.P, flows)
            if bed.ReactionSet is None or not bed.volume > 0 or source.T is None:
                streams[outlet].clear()
                continue
            flows = dict(source.flows)
            reacted = flows[self.step_base] * min(1.0 - self.left, bed.volume / 4.0)
            flows[self.step_base] -= reacted
            flows[self.step_product] += reacted
            streams[outlet].set(source.T + self.RISE_K_S_PER_KMOL * reacted, source.P - bed.PressureDropValue, flows)


def _used_up(beds, base_in_feed: float, params=None, lim=(340.0, "max"), T_feed=300.0, reactions=None,
             block_class=None, **fake):
    hysys = _UsedUp(order=h.ORDER, base="Comp-A", product="Comp-C", beds=beds,
                    feed=(beds[0][1], T_feed, 900.0, {"Comp-A": base_in_feed, "Comp-B": 0.05}))
    for key, value in fake.items():
        setattr(hysys, key, value)
    block = (block_class or h.FakeBlock)(hysys)
    limits = () if lim is None else (limit(*lim),)
    return hysys, block, rs.run(block, h.d0_record(beds), reactions or [h.reaction()], params or {}, limits=limits)


def _on_comp_b() -> rs.Reaction:
    data = json.loads(h.reaction().model_dump_json())
    data.update(name="Rxn-2", stoichiometry={"Comp-B": -1, "Comp-C": 1}, base_component="Comp-B")
    data["kinetics"].update(orders={"Comp-B": 1}, form="r = k0 exp(-E / (R T)) c_B")
    data["kinetics"]["parameter_sets"][0]["constants"]["k0"] = {"value": 50.0, "unit": "1/s"}
    return rs.Reaction.model_validate(data)


def _length_puts(block, name: str) -> list[tuple[str, str]]:
    return [(e["source"], e["ref"]) for e in block.log
            if e.get("member") == "TubeLengthValue" and e.get("access") == "put" and e.get("name") == name]


def test_the_trace_row_is_an_operational_limit_and_check_params_names_a_bad_one() -> None:
    rows = rs.load_defaults()
    row = rows[rs.TRACE_ROW]
    assert row["rule"] == "value" and 0.0 < float(row["value"]) < 1e-3 and "operational limit" in row["source"]
    d0, rxn = h.d0_record(ONE_BED), [h.reaction()]
    assert rs.check_params({}, d0, rxn, defaults=rows) == []
    without = {k: v for k, v in rows.items() if k != rs.TRACE_ROW}
    for bad in (without, *({**rows, rs.TRACE_ROW: {**row, "value": v}} for v in ("1", "-0.1", "nan", "a trace"))):
        problems = rs.check_params({}, d0, rxn, defaults=bad)
        assert len(problems) == 1 and rs.TRACE_ROW in problems[0], problems


def test_a_mole_fraction_exactly_at_the_trace_counts_as_none_and_one_just_above_it_does_not() -> None:
    laws = [rs.build_law(h.reaction())]
    assert rs._no_reaction({"flows": {"Comp-A": 1.0, "Comp-B": 3.0, "Comp-C": 0.0}}, laws, 0.25) == "none"
    assert rs._no_reaction({"flows": {"Comp-A": 1.0, "Comp-B": 2.5, "Comp-C": 0.0}}, laws, 0.25) is None
    assert rs._no_reaction({"flows": {"Comp-A": 0.0, "Comp-B": 0.0, "Comp-C": 0.0}}, laws, 0.25) is None


def test_an_inlet_with_a_trace_of_every_base_component_holds_none_and_the_first_one_alone_is_absent() -> None:
    trace = float(rs.load_defaults()[rs.TRACE_ROW]["value"])
    one, two = [rs.build_law(h.reaction())], [rs.build_law(h.reaction()), rs.build_law(_on_comp_b())]

    def inlet(a: float, b: float, c: float = 0.05) -> dict:
        return {"flows": {"Comp-A": a, "Comp-B": b, "Comp-C": c}, "known": True}

    assert rs._no_reaction(inlet(0.0, 0.05), one, trace) == "none"
    assert rs._no_reaction(inlet(0.1 * trace * 0.1, 0.05), one, trace) == "none"
    assert rs._no_reaction(inlet(2.0 * trace * 0.1, 0.05), one, trace) is None
    assert rs._no_reaction(inlet(0.02, 0.05), two, trace) is None
    assert rs._no_reaction(inlet(0.0, 0.05), two, trace) == "first_absent"
    assert rs._no_reaction(inlet(0.0, 0.0), two, trace) == "none"
    assert rs._no_reaction({"flows": None, "known": False}, one, trace) is None
    assert rs._no_reaction(inlet(0.0, 0.0, 0.0), one, trace) is None


def test_a_later_bed_holding_a_trace_after_an_earlier_bed_used_its_base_component_up_is_met_with_no_sizing_target() -> None:
    hysys, block, record = _used_up(TWO_BEDS, 0.02, _given(9.0), left=1e-4)
    assert record["error"] is None and record["ok"] and record["result"]["met"], record["error"]
    first, second = record["result"]["beds"]
    assert first["met"] and first["short_of_band"] == "base_component_converted" and first["conversion"] > 0.999
    assert second["met"] and second["search_end"] == second["short_of_band"] == rs.USED_UP
    assert len(second["trials"]) == 1 and second["conversion"] is None
    assert math.isclose(second["volume_m3"], 9.0, rel_tol=1e-9)
    assert _length_puts(block, "Bed-B") == [("rule", rs.PREVIOUS_VOLUME_RULE)]


def test_a_later_bed_holding_more_than_a_trace_is_sized_by_a_search() -> None:
    hysys, block, record = _used_up(TWO_BEDS, 0.02, _given(9.0), left=1e-2)
    assert record["error"] is None, record["error"]
    _first, second = record["result"]["beds"]
    assert second["search_end"] not in rs.NO_SEARCH and len(second["trials"]) > 1 and second["conversion"] > 0
    assert _length_puts(block, "Bed-B")[:2] == [("rule", rs.PREVIOUS_VOLUME_RULE), ("rule", rs.FIRST_VOLUME_RULE)]


def test_a_reactor_that_no_base_component_reaches_is_never_met_in_mode_build() -> None:
    for base, lim, T_feed in ((0.0, (340.0, "max"), 300.0), (1e-7, (340.0, "max"), 300.0),
                              (0.0, None, 300.0), (0.0, (340.0, "max"), 339.0)):
        hysys, block, record = _used_up(TWO_BEDS, base, _given(9.0), lim=lim, T_feed=T_feed)
        assert record["error"] is None and not record["ok"] and not record["result"]["met"], (base, lim, T_feed)
        for bed in record["result"]["beds"]:
            assert not bed["met"] and bed["search_end"] == rs.NO_BASE and bed["short_of_band"] is None
            assert len(bed["trials"]) == 1 and bed["conversion"] is None
        assert hysys.step_releases == 1


def test_with_no_base_component_and_no_volume_given_the_step_stops_by_its_name_before_the_set() -> None:
    for base in (0.0, 1e-7):
        hysys, block, record = _used_up(ONE_BED, base)
        assert not record["ok"] and record["error"]["class"] == "stop" and record["error"]["case_changed"] is False
        [problem] = record["error"]["problems"]
        assert problem.startswith(rs.NO_BASE + ":") and rs.TRACE_ROW in problem
        assert hysys.step_case.Flowsheet.Operations.items["Bed-A"].ReactionSet is None


def test_with_no_base_component_and_no_volume_given_the_step_stops_before_any_write() -> None:
    params = {"beds": {"Bed-A": {"segments": 7}}}
    hysys, block, record = _used_up(ONE_BED, 0.0, params)
    assert not record["ok"] and record["error"]["class"] == "stop" and record["error"]["case_changed"] is False
    assert not [e for e in block.log if e.get("access") == "put"]
    assert hysys.step_case.Flowsheet.Operations.items["Bed-A"].NumberOfSegments == 20
    hysys, block, record = _used_up(ONE_BED, 0.02, params)
    assert [e["value"] for e in block.log if e.get("member") == "NumberOfSegments" and e.get("access") == "put"] == [7]
    assert hysys.step_case.Flowsheet.Operations.items["Bed-A"].NumberOfSegments == 7


def test_a_reactor_that_no_base_component_reaches_is_never_met_in_mode_closed_loop() -> None:
    for beds, fake in ((ONE_BED, {}), (TWO_BEDS, {"left": 1e-4})):
        for T in (300.0, 339.0):
            hysys, block, built = _used_up(beds, 0.02, _given(9.0), **fake)
            assert built["ok"], built["error"]
            hysys.step_case.Flowsheet.MaterialStreams.items["Feed-1"].set(T, 900.0, {"Comp-A": 0.0, "Comp-B": 0.05})
            hysys.step_solve()
            record = rs.run(block, h.d0_record(beds), [h.reaction()], {}, limits=(limit(340.0),), mode="closed_loop")
            assert record["error"] is None and not record["ok"], record["error"]
            result = record["result"]
            assert not result["met"] and not result["settled"] and not result["sizings_met"]
            assert len(result["passes"]) == 1 and len(result["beds"]) == len(beds)
            assert result["passes_end"] == "no_base_component" and result["time_stop"] is None
            for bed in result["beds"]:
                assert not bed["met"] and not bed["sizing_met"] and bed["search_end"] == rs.NO_BASE
                assert len(bed["trials"]) == 1, (beds, T, bed["name"])


def test_a_closed_loop_whose_later_bed_holds_a_trace_after_the_first_settles_with_it_met() -> None:
    hysys, block, built = _used_up(TWO_BEDS, 0.02, _given(9.0), left=1e-4)
    assert built["ok"], built["error"]
    record = rs.run(block, h.d0_record(TWO_BEDS), [h.reaction()], {}, limits=(limit(340.0),), mode="closed_loop")
    assert record["error"] is None and record["ok"], record["error"]
    result = record["result"]
    assert result["met"] and result["settled"] and len(result["passes"]) == 1
    second = result["beds"][1]
    assert second["met"] and second["sizing_met"] and second["search_end"] == second["short_of_band"] == rs.USED_UP


def test_a_bed_met_as_used_up_whose_base_component_returns_is_off_at_the_snapshot_and_sized_again() -> None:
    for block_class in (None, _LoopBlock):
        hysys, block, built = _used_up(THREE_BEDS, 0.02, _given(9.0), left=1e-4, side_feed=(2, 0.02),
                                       block_class=block_class)
        assert built["ok"], built["error"]
        assert built["result"]["beds"][1]["search_end"] == rs.USED_UP
        rows = rs.load_defaults()
        rows = {**rows, "BED-CONV-FULL": {**rows["BED-CONV-FULL"], "value": "0.9999999"}}
        hysys.left_from = (hysys.step_releases + 7, 1e-2)
        record = rs.run(block, h.d0_record(THREE_BEDS), [h.reaction()], {}, limits=(limit(340.0),),
                        mode="closed_loop", defaults=rows)
        assert record["error"] is None, record["error"]
        first, second = record["result"]["passes"][:2]
        assert first["beds"][1]["search_end"] == rs.USED_UP and first["beds"][1]["met"] and "Bed-B" in first["off"]
        assert second["beds"][1]["search_end"] not in rs.NO_SEARCH and second["beds"][1]["trial_count"] > 1


def test_a_bed_whose_first_reactions_base_component_is_absent_while_anothers_flows_runs_no_search_and_says_so() -> None:
    hysys, block, record = _used_up(ONE_BED, 0.0, _given(3.0), reactions=[h.reaction(), _on_comp_b()])
    assert record["error"] is None, record["error"]
    [bed] = record["result"]["beds"]
    assert not record["ok"] and not bed["met"] and bed["search_end"] == rs.FIRST_BASE_ABSENT
    assert len(bed["trials"]) == 1 and bed["conversion"] is None and bed["short_of_band"] is None


def test_three_trials_are_the_fewest_that_meet_a_bed_whose_exit_first_comes_closer() -> None:
    record = _shaped(_Equilibrium, 400.0, _given(8.0, trial_budget=1))
    bed = record["result"]["beds"][0]
    assert bed["trial_budget"] == 3 and bed["search_end"] == "trial_budget_used"
    assert record["ok"] and bed["met"] and bed["short_of_band"] == "exit_levelling_off"
    assert math.isclose(bed["volume_m3"], 16.0, rel_tol=1e-9)
    rows = rs.load_defaults()
    two = {**rows, rs.BUDGET_MIN_ROW: {**rows[rs.BUDGET_MIN_ROW], "value": "2"}}
    fewer = _shaped(_Equilibrium, 400.0, _given(8.0, trial_budget=1), defaults=two)
    [bed] = fewer["result"]["beds"]
    assert bed["trial_budget"] == 2 and not fewer["ok"] and not bed["met"] and bed["short_of_band"] is None
    for value in (None, "0", "2.5", str(int(rows["BED-TRIALS-MAX"]["value"]) + 1), "many"):
        bad = ({k: v for k, v in rows.items() if k != rs.BUDGET_MIN_ROW} if value is None
               else {**rows, rs.BUDGET_MIN_ROW: {**rows[rs.BUDGET_MIN_ROW], "value": value}})
        problems = rs.check_params({}, h.d0_record(ONE_BED), [h.reaction()], defaults=bad)
        assert any(rs.BUDGET_MIN_ROW in p for p in problems), value


class _FlatJitter(_Shaped):
    def shape(self, V):
        return 0.55 + (1e-6 if V > 3.0 else 0.0), 80.0 * 0.55


def test_a_plateau_read_with_noise_still_levels_off() -> None:
    record = _shaped(_FlatJitter, 360.0, _given(1.0))
    bed = record["result"]["beds"][0]
    x = [t["conversion"] for t in bed["trials"] if t["known"]][:3]
    assert x[2] - x[1] > x[1] - x[0] and x[2] - x[1] < (1.0 - _full()) / 10.0
    assert record["ok"] and bed["met"] and bed["short_of_band"] == "conversion_levelling_off"


class _SlowingFlat(_Shaped):
    STEP = 0.01

    def shape(self, V):
        return 0.30 + self.STEP * math.log2(V), 44.0


@pytest.mark.parametrize(("step", "levelled"), [(0.0005, True), (0.01, False), (-0.01, False)])
def test_conversion_levelling_off_names_only_a_real_plateau(step: float, levelled: bool) -> None:
    record = _shaped(type("_Slowing", (_SlowingFlat,), {"STEP": step}), 360.0, _given(1.0))
    bed = record["result"]["beds"][0]
    known = sorted((t for t in bed["trials"] if t["known"]), key=lambda t: t["length_m"])
    x = [t["conversion"] for t in known[-3:]]
    assert bed["search_end"] == "two_steps_no_closer" and len({t["outlet_temperature_C"] for t in known}) == 1
    assert math.isclose(x[2] - x[1], x[1] - x[0], rel_tol=1e-6) and (abs(x[2] - x[1]) <= 1.0 - _full()) == levelled
    if levelled:
        assert record["ok"] and bed["met"] and bed["short_of_band"] == "conversion_levelling_off"
    else:
        assert not record["ok"] and not bed["met"] and bed["short_of_band"] is None


@pytest.mark.parametrize("left", [1.0, -1.0, float("-inf"), -32767.0])
def test_a_closed_loop_whose_time_left_does_not_hold_a_further_pass_stops_before_it(left: float) -> None:
    _hysys, block = _built_loop()
    block.door = SimpleNamespace(time_left=lambda: left)
    ticks = iter(range(0, 10_000, 10))
    record = rs.run(block, h.d0_record(TWO_BEDS), [h.reaction()], {}, limits=(limit(LOOP_LIMIT),), mode="closed_loop",
                    clock=lambda: float(next(ticks)))
    assert record["error"] is None, record["error"]
    result = record["result"]
    margin = float(rs.load_defaults()[rs.PASS_TIME_ROW]["value"])
    assert len(result["passes"]) == 1 and result["passes"][0]["off"] == ["Bed-A"]
    assert result["passes_end"] == "time_left" and not result["settled"] and not record["ok"]
    stop = result["time_stop"]
    assert (stop["before_pass"], stop["time_left_s"], stop["margin"]) == (2, left, margin)
    assert stop["longest_pass_s"] == 10.0 and stop["needed_s"] == margin * 10.0 and "longest_pass_s" not in result


def test_a_closed_loop_with_time_enough_or_no_clock_on_the_door_runs_its_passes_and_names_how_they_ended() -> None:
    first = None
    for door in (None, SimpleNamespace(time_left=None), SimpleNamespace(time_left=lambda: None),
                 SimpleNamespace(time_left=lambda: float("nan")), SimpleNamespace(time_left=lambda: 1e9)):
        _hysys, block = _built_loop()
        if door is not None:
            block.door = door
        record = rs.run(block, h.d0_record(TWO_BEDS), [h.reaction()], {}, limits=(limit(LOOP_LIMIT),), mode="closed_loop")
        result = record["result"]
        assert record["ok"] and result["passes_end"] == "settled" and result["time_stop"] is None, door
        assert len(result["passes"]) >= 2 and (first is None or result == first), door
        first = result
    _hysys, block = _built_loop()
    one = rs.run(block, h.d0_record(TWO_BEDS), [h.reaction()], {"trial_budget": 12}, limits=(limit(LOOP_LIMIT),),
                 mode="closed_loop", max_passes=1)
    assert one["result"]["passes_end"] == "max_passes" and not one["result"]["settled"]


def test_the_pass_time_row_is_checked_in_mode_closed_loop_only() -> None:
    rows = rs.load_defaults()
    d0, rxn = h.d0_record(TWO_BEDS), [h.reaction()]
    assert rs.check_params({}, d0, rxn, defaults=rows, mode="closed_loop") == []
    assert float(rows[rs.PASS_TIME_ROW]["value"]) >= rs.PASS_TIME_MIN == 3.0
    for value in ("2.9", "0", "", "nan", "three"):
        bad = {**rows, rs.PASS_TIME_ROW: {**rows[rs.PASS_TIME_ROW], "value": value}}
        assert any(rs.PASS_TIME_ROW in p for p in rs.check_params({}, d0, rxn, defaults=bad, mode="closed_loop")), value
        assert not any(rs.PASS_TIME_ROW in p for p in rs.check_params({}, d0, rxn, defaults=bad)), value
    missing = {k: v for k, v in rows.items() if k != rs.PASS_TIME_ROW}
    assert any(rs.PASS_TIME_ROW in p for p in rs.check_params({}, d0, rxn, defaults=missing, mode="closed_loop"))
    record = rs.run(h.FakeBlock(LoopFake(TWO_BEDS)), d0, rxn, {}, defaults=missing, mode="closed_loop")
    assert record["error"]["class"] == "refused" and record["result"] is None


@pytest.mark.parametrize("mode", rs.MODES)
def test_a_d0_record_with_no_plug_flow_bed_is_refused_by_name_before_any_call_and_is_never_met(mode) -> None:
    d0 = h.d0_record([])
    assert rs.reactor_beds(d0) == {}
    problems = rs.check_params({}, d0, [h.reaction()], mode=mode)
    assert any(p.startswith(rs.NO_BED + ":") for p in problems), problems
    block = h.FakeBlock(h.fake(ONE_BED))
    record = rs.run(block, d0, [h.reaction()], {}, mode=mode)
    assert record["error"]["class"] == "refused" and record["error"]["case_changed"] is False
    assert any(p.startswith(rs.NO_BED + ":") for p in record["error"]["problems"])
    assert record["result"] is None and record["ok"] is False and block.log == []


def test_a_reactor_with_an_empty_list_of_beds_stops_by_name_and_more_than_one_reactor_still_stops() -> None:
    assert rs._one_reactor(h.d0_record(TWO_BEDS)) == ("RX-9", tuple(rs.reactor_beds(h.d0_record(TWO_BEDS))["RX-9"]))
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(rs, "reactor_beds", lambda d0_record: {"RX-9": ()})
        with pytest.raises(rs.ReactionStepError) as stop:
            rs._one_reactor(h.d0_record(ONE_BED))
        assert stop.value.problems[0].startswith(rs.NO_BED + ":")
        patch.setattr(rs, "reactor_beds", lambda d0_record: {})
        with pytest.raises(rs.ReactionStepError) as stop:
            rs._one_reactor(h.d0_record(ONE_BED))
        assert stop.value.problems[0].startswith(rs.NO_BED + ":")
    two = h.d0_record(ONE_BED)
    two["completion"]["substitute_units"].append({**h.d0_record([("Bed-Q", "Feed-Q", "Out-Q")], unit_id="RX-8")[
        "completion"]["substitute_units"][0]})
    with pytest.raises(rs.ReactionStepError, match="one reactor at a time"):
        rs._one_reactor(two)


@pytest.mark.parametrize(
    ("f", "tol", "most", "budget", "tried", "end"),
    [
        (lambda x: x - 1000.0, 1.0, 8.0, 30, [2.0, 4.0, 8.0], "volume_cap"),
        (lambda x: x - 1000.0, 1.0, 6.0, 30, [2.0, 4.0], "volume_cap"),
        (lambda x: x - 6.0, 1.0, 8.0, 30, [2.0, 4.0, 8.0, 6.0], "in_band"),
        (lambda x: x - 0.4, 0.2, 1.0, 30, [0.5], "in_band"),
        (lambda x: x - 1000.0, 1.0, 8.0, 3, [2.0, 4.0, 8.0], "volume_cap"),
        (lambda x: x - 1000.0, 1.0, 8.0, 2, [2.0, 4.0], "trial_budget_used"),
    ],
    ids=["the doubling reaches the cap", "a cap between two doublings is not tried", "a bracket inside the cap",
         "a halving, under the cap", "the budget used at the cap: the cap names the end",
         "the budget used below the cap"],
)
def test_the_search_tries_no_length_above_the_volume_cap_and_names_it(f, tol, most, budget, tried, end) -> None:
    made = []

    def trial(x):
        made.append(x)
        return f(x)

    assert rs._search(trial, 1.0, f(1.0), tol, budget, most=most) == end
    assert made == tried and max(made) <= most


def test_a_bed_that_needs_more_than_its_volume_cap_ends_by_name_short_of_its_band_and_is_not_met() -> None:
    rows = rs.load_defaults()
    for ratio, defaults in ((8.0, _volume_cap(8.0)), (float(rows[rs.VOLUME_RATIO_ROW]["value"]), None)):
        _hysys, _block, record = _run(ONE_BED, 340.0, _given(_volume_for() / (ratio * 2**3.5)), defaults=defaults)
        assert record["error"] is None, record["error"]
        bed = record["result"]["beds"][0]
        assert bed["search_end"] == "volume_cap" and not bed["met"] and not record["ok"], ratio
        assert bed["short_of_band"] is None and _short_of(bed["outlet_temperature_C"], 340.0)
        assert math.isclose(bed["volume_cap_m3"], ratio * bed["first_volume_m3"], rel_tol=1e-9)
        lengths = [t["length_m"] for t in bed["trials"] if t["length_m"] is not None]
        assert math.isclose(max(lengths), ratio * lengths[0], rel_tol=1e-9)


def test_the_volume_cap_is_the_first_volume_in_mode_build_and_the_start_volume_in_mode_closed_loop() -> None:
    ratio = float(rs.load_defaults()[rs.VOLUME_RATIO_ROW]["value"])
    seen = []
    size = rs._size

    def spy(*args, **kwargs):
        seen.append((args[1].name, args[5]["length_m"], args[5]["area_m2"], kwargs.get("most_length")))
        return size(*args, **kwargs)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(rs, "_size", spy)
        _hysys, block = _built_loop()
        built = list(seen)
        seen.clear()
        record = rs.run(block, h.d0_record(TWO_BEDS), [h.reaction()], {}, limits=(limit(LOOP_LIMIT),),
                        mode="closed_loop")
    assert record["error"] is None, record["error"]
    assert [n for n, *_ in built] == ["Bed-A", "Bed-B"]
    assert all(math.isclose(most, ratio * length, rel_tol=1e-12) for _n, length, _a, most in built)
    start = {b["name"]: b["start_volume_m3"] for b in record["result"]["beds"]}
    assert len(seen) == 2 * len(record["result"]["passes"]) >= 4
    assert all(math.isclose(most * area, ratio * start[name], rel_tol=1e-9) for name, _l, area, most in seen)


def test_the_volume_cap_row_is_checked_in_both_modes() -> None:
    rows = rs.load_defaults()
    d0, rxn = h.d0_record(TWO_BEDS), [h.reaction()]
    assert float(rows[rs.VOLUME_RATIO_ROW]["value"]) > 1.0
    for mode in rs.MODES:
        assert rs.check_params({}, d0, rxn, defaults=rows, mode=mode) == [], mode
        for value in ("1", "0.5", "", "nan", "inf", "x"):
            bad = {**rows, rs.VOLUME_RATIO_ROW: {**rows[rs.VOLUME_RATIO_ROW], "value": value}}
            problems = rs.check_params({}, d0, rxn, defaults=bad, mode=mode)
            assert any(rs.VOLUME_RATIO_ROW in p for p in problems), (mode, value)
        missing = {k: v for k, v in rows.items() if k != rs.VOLUME_RATIO_ROW}
        assert any(rs.VOLUME_RATIO_ROW in p for p in rs.check_params({}, d0, rxn, defaults=missing, mode=mode)), mode


def test_the_volume_cap_row_lets_a_search_make_seventeen_doublings_and_names_its_measure() -> None:
    row = rs.load_defaults()[rs.VOLUME_RATIO_ROW]
    ratio = float(row["value"])
    assert ratio >= 3 * 2**15 and ratio >= 2**17 and math.log2(ratio).is_integer(), ratio
    assert "15 doublings" in row["source"] and "three times that" in row["source"], row["source"]
    _hysys, _block, record = _run(ONE_BED, 340.0, _given(_volume_for() / 2**15.5))
    assert record["error"] is None, record["error"]
    bed = record["result"]["beds"][0]
    assert bed["search_end"] == "in_band" and bed["met"] and record["ok"]
    assert math.isclose(bed["volume_cap_m3"], ratio * bed["first_volume_m3"], rel_tol=1e-9)


@pytest.mark.parametrize("m", [0.0, 13.0, 15.5, 16.5])
def test_a_search_that_starts_above_the_volume_its_cap_is_counted_from_makes_fewer_doublings(m) -> None:
    ratio = float(rs.load_defaults()[rs.VOLUME_RATIO_ROW]["value"])
    made = []

    def short(x):
        return x - 2.0**40

    def trial(x):
        made.append(x)
        return short(x)

    start = 2.0**m
    assert rs._search(trial, start, short(start), 1.0, 60, most=ratio) == rs.VOLUME_CAP
    assert len(made) == max(0, math.floor(math.log2(ratio) - m)) and all(x <= ratio for x in made), made


@pytest.mark.parametrize(("budget", "end", "met"), [(30, "volume_cap", True), (10, "volume_cap", True),
                                                    (9, "trial_budget_used", True), (8, "trial_budget_used", False)])
def test_an_exit_that_levelled_off_when_the_volume_cap_ended_its_search_is_met_short_of_its_band(budget, end,
                                                                                                 met) -> None:
    rows = _volume_cap(1024)
    rows = {**rows, "BED-SIZE-TOL-K": {**rows["BED-SIZE-TOL-K"], "value": "1.0"}}
    record = _shaped(_Approaching, 400.0, _given(1.0, trial_budget=budget), defaults=rows)
    bed = record["result"]["beds"][0]
    known = [t for t in bed["trials"] if t["known"]]
    assert bed["search_end"] == end and math.isclose(bed["volume_cap_m3"], 1024.0, rel_tol=1e-9)
    longest = min(2.0**budget, 1024.0)
    assert math.isclose(max(t["volume_m3"] for t in known), longest, rel_tol=1e-9)
    assert bool(bed["met"]) == met and record["ok"] == met
    if met:
        at = {1024.0: 256.0, 512.0: 128.0}[longest]
        assert bed["short_of_band"] == "exit_levelling_off" and math.isclose(bed["volume_m3"], at, rel_tol=1e-9)
    else:
        assert bed["short_of_band"] is None


def test_a_volume_reference_from_the_caller_sets_the_cap_in_every_pass_of_mode_closed_loop() -> None:
    ratio = float(rs.load_defaults()[rs.VOLUME_RATIO_ROW]["value"])
    given = {"Bed-A": 0.5, "Bed-B": 0.25}
    seen = []
    size = rs._size

    def spy(*args, **kwargs):
        seen.append((args[1].name, args[5]["area_m2"], kwargs.get("most_length")))
        return size(*args, **kwargs)

    _hysys, block = _built_loop()
    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(rs, "_size", spy)
        record = rs.run(block, h.d0_record(TWO_BEDS), [h.reaction()], {rs.REFERENCE_KEY: given},
                        limits=(limit(LOOP_LIMIT),), mode="closed_loop")
    assert record["error"] is None, record["error"]
    assert len(seen) == 2 * len(record["result"]["passes"]) >= 2
    assert all(math.isclose(most * area, ratio * given[name], rel_tol=1e-9) for name, area, most in seen)
    assert all(math.isclose(b["volume_cap_m3"], ratio * given[b["name"]], rel_tol=1e-9)
               for b in record["result"]["beds"])
    d0, rxn = h.d0_record(TWO_BEDS), [h.reaction()]
    assert rs.check_params({rs.REFERENCE_KEY: {"Bed-A": 2.0, "Bed-B": None}}, d0, rxn, mode="closed_loop") == []
    for bad in ({"Bed-Z": 1.0}, {"Bed-A": 0.0}, {"Bed-A": -1.0}, {"Bed-A": math.nan}, {"Bed-A": math.inf},
                {"Bed-A": True}, {"Bed-A": "1"}, [1.0]):
        problems = rs.check_params({rs.REFERENCE_KEY: bad}, d0, rxn, mode="closed_loop")
        assert any(rs.REFERENCE_KEY in p for p in problems), bad
    assert any(rs.REFERENCE_KEY in p for p in rs.check_params({rs.REFERENCE_KEY: {"Bed-A": 2.0}}, d0, rxn))


def _closed_from(fake_class, volume: float, target: float = 400.0, bound: str = "max", defaults=None, params=None,
                 reactions=None, block_class=None, feed=None, stops=False):
    reactions = reactions or [h.reaction()]
    hysys = fake_class(order=h.ORDER, base="Comp-A", product="Comp-C", beds=ONE_BED,
                       feed=(ONE_BED[0][1], 300.0, 900.0, feed or {"Comp-A": 0.02, "Comp-B": 0.05}))
    block = (block_class or h.FakeBlock)(hysys)
    built = rs.run(block, h.d0_record(ONE_BED), reactions, _given(volume, trial_budget=3),
                   limits=(limit(target, bound),))
    assert built["error"] is None, built["error"]
    op = hysys.step_case.Flowsheet.Operations.items["Bed-A"]
    op.TubeLengthValue *= volume / op.volume
    if hasattr(block, "armed"):
        block.armed = True
    block.hold()
    block.release()
    releases = hysys.step_releases
    record = rs.run(block, h.d0_record(ONE_BED), reactions, params or {}, limits=(limit(target, bound),),
                    mode="closed_loop", defaults=defaults)
    assert (record["error"] is not None) is stops, record["error"]
    return built, record, hysys.step_releases - releases


class _LoopBlock(h.FakeBlock):
    member: bool | None = True
    falls_above, sticky = math.inf, False

    def __init__(self, hysys) -> None:
        super().__init__(hysys)
        self.armed, self.fallen, self.last = False, False, None

    def release(self):
        out = super().release()
        above = (self.armed and math.isfinite(self.falls_above)
                 and self.hysys.step_case.Flowsheet.Operations.items["Bed-A"].volume > self.falls_above)
        self.fallen = self.armed and ((self.fallen and self.sticky) or above)
        self.last = {"label": "fake", "hold": self.holds, "column": None, "recycles": [], "seconds": 0.0,
                     "members": {"Rec-A": False if self.fallen else self.member}}
        return out

    def loop_state(self):
        return None if self.last is None else json.loads(json.dumps(self.last))


class _UnknownLoop(_LoopBlock):
    member = None


class _RaisingLoop(_LoopBlock):
    def loop_state(self):
        raise RuntimeError("the reads of the loop raised")


class _EmptyLoop(_LoopBlock):
    def release(self):
        out = super().release()
        self.last = {**self.last, "members": {}}
        return out


class _Cooling(_Shaped):
    def shape(self, V):
        x = 0.55 * V / (V + 4.0)
        return x, -80.0 * x


@pytest.mark.parametrize(("fake_class", "target", "bound"), [(_Approaching, 400.0, "max"), (_Cooling, 200.0, "min")])
def test_a_closed_loop_bed_levelled_at_its_start_ends_its_search_after_two_doublings_no_closer(fake_class, target,
                                                                                              bound) -> None:
    _built, record, releases = _closed_from(fake_class, 256.0, target, bound)
    [bed] = record["result"]["beds"]
    assert record["ok"] and bed["met"] and bed["search_end"] == "two_steps_no_closer"
    assert bed["short_of_band"] == "exit_no_closer" and math.isclose(bed["volume_m3"], 256.0, rel_tol=1e-9)
    ladder = [256.0 * 2.0**k for k in (0.0, 0.125, 0.375, 0.875, 1.875, 2.875)]
    assert [t["volume_m3"] for t in bed["trials"]] == pytest.approx(ladder + [256.0])
    assert releases == 6


def test_a_closed_loop_bed_whose_exit_still_climbs_from_its_start_searches_on_as_before() -> None:
    _built, record, releases = _closed_from(_Approaching, 1.0)
    result = record["result"]
    [bed] = result["beds"]
    assert [p["beds"][0]["search_end"] for p in result["passes"]] == ["two_steps_no_closer"] * 2
    assert bed["met"] and bed["search_end"] == "two_steps_no_closer" and bed["short_of_band"] == "exit_no_closer"
    volumes = [t["volume_m3"] for t in bed["trials"]]
    first = [0.0, 0.125, 0.375] + [0.875 + k for k in range(9)]
    second = [8.875 + k for k in (0.0, 0.125, 0.375, 0.875, 1.875, 2.875)]
    assert volumes == pytest.approx([2.0**k for k in first + second] + [2.0**8.875]) and releases == 17


class _Climbing(_Shaped):
    rise, ratio = 0.375, 1.0

    def shape(self, V):
        k = round(math.log2(V / 512.0), 9)
        climb = self.rise * k if self.ratio == 1.0 else self.rise * (1.0 - self.ratio**k) / (1.0 - self.ratio)
        return 0.5, 43.625 + climb


@pytest.mark.parametrize("ratio", [1.0, 0.98])
def test_a_closed_loop_bed_whose_steps_do_not_shrink_enough_is_not_levelled_at_its_start(ratio) -> None:
    climbing = type("_Climb", (_Climbing,), {"ratio": ratio})
    built, record, releases = _closed_from(climbing, 512.0)
    [first] = built["result"]["beds"]
    if ratio == 1.0:
        assert first["met"] and first["search_end"] == "trial_budget_used"
        assert first["short_of_band"] == "exit_levelling_off" and math.isclose(first["volume_m3"], 1024.0)
    [bed] = record["result"]["beds"]
    assert bed["search_end"] == "two_steps_no_closer" and bed["met"] and bed["short_of_band"] == "exit_no_closer"
    assert math.isclose(bed["volume_m3"], 512.0 * 2.0**0.375, rel_tol=1e-9) and releases == 6


class _Transient(_Shaped):
    def shape(self, V):
        k = math.log2(V / 16.0)
        return min(0.9, max(0.05, 0.4 + 0.01 * k)), 56.0 + 0.2 * k + 0.3 * (1 - 0.1**k) / 0.9


class _FastAndSlow(_Shaped):
    def shape(self, V):
        a, b = 1 - math.exp(-V / 4.0), 1 - math.exp(-V / 2e4)
        return 0.5 * a + 0.4 * b, 40.0 * a + 30.0 * b


class _NoisySteady(_Shaped):
    def shape(self, V):
        k = math.log2(V / 16.0)
        return 0.5, 56.0 + 0.2 * k + (0.05 if abs(k - 1.875) < 1e-6 else 0.0)


@pytest.mark.parametrize("fake_class", [_Transient, _FastAndSlow, _NoisySteady])
def test_a_closed_loop_bed_whose_shrink_slows_is_not_levelled_at_its_start(fake_class) -> None:
    _built, record, releases = _closed_from(fake_class, 16.0, LOOP_LIMIT)
    [bed] = record["result"]["beds"]
    assert bed["search_end"] == "two_steps_no_closer" and bed["met"] and bed["short_of_band"] == "exit_no_closer"
    assert math.isclose(bed["volume_m3"], 16.0, rel_tol=1e-9) and releases == 6


def test_mode_build_ends_no_search_at_an_exit_levelled_at_its_start() -> None:
    record = _shaped(_Approaching, 400.0, _given(256.0))
    [bed] = record["result"]["beds"]
    assert bed["search_end"] == rs.VOLUME_CAP and bed["met"] and bed["short_of_band"] == "exit_levelling_off"
    assert len(bed["trials"]) == 19 and math.isclose(bed["volume_m3"], 256.0, rel_tol=1e-9)


@pytest.mark.parametrize(("bound", "exits", "limit_C"), [("max", (343.1, 343.4, 343.7), 400.0),
                                                         ("min", (356.9, 356.6, 356.3), 300.0)])
def test_equal_steps_at_a_budgets_end_read_equal_give_or_take_a_numerical_tolerance(bound, exits, limit_C) -> None:
    tol, full = 1.0, float(rs.load_defaults()["BED-CONV-FULL"]["value"])
    sign = 1.0 if bound == "max" else -1.0
    target = limit(limit_C, bound)

    def why(readings):
        trials = [{"length_m": 2.0**k, "volume_m3": 2.0**k, "outlet_temperature_C": T, "known": True,
                   "conversion": 0.5} for k, T in enumerate(readings)]
        best = max(trials, key=lambda t: sign * t["outlet_temperature_C"])
        inlet_of = {id(t): readings[0] - sign * 40.0 for t in trials}
        return rs._why_short(trials, best, "trial_budget_used", sign, tol, full, target, inlet_of)

    a, b, c = exits
    assert sign * (c - b) > sign * (b - a)
    assert why(exits) == "exit_levelling_off"
    assert why((a, b, c + sign * 2.0 * rs.STEP_TIE_REL * tol)) is None


V0 = 64.0


def _k(V: float) -> float:
    return math.log2(V / V0)


class _HalfDoubling(_Shaped):
    def shape(self, V):
        return 0.5, 90.0 + 18.0 * _k(V)


class _PastBand(_Shaped):
    def shape(self, V):
        return 0.5, 110.0 + 18.0 * _k(V)


class _LightOff(_Shaped):
    def shape(self, V):
        k = _k(V)
        return 0.5, 90.0 + 2.0 * k + 60.0 * max(0.0, k - 0.3)


class _Falling(_Shaped):
    def shape(self, V):
        return 0.5, 90.0 - 2.0 * _k(V)


def _ladder_sign(V: float) -> float:
    m = round(8.0 * _k(V))
    i = {0: 0, 1: 1, 3: 2}.get(m, 3 + (m - 7) // 8)
    return 1.0 if i % 2 else -1.0


class _Flat(_Shaped):
    held_conversion, noise_K = 0.9995, 0.0

    def shape(self, V):
        return self.held_conversion, 50.0 + self.noise_K * _ladder_sign(V)


def test_a_closed_loop_bed_whose_full_doubling_would_pass_its_limit_steps_up_by_an_eighth_then_by_secants() -> None:
    assert 300.0 + _HalfDoubling.shape(None, 2.0 * V0)[1] > 400.0
    _built, record, releases = _closed_from(_HalfDoubling, V0)
    [bed] = record["result"]["beds"]
    assert record["ok"] and bed["met"] and bed["search_end"] == "in_band" and bed["short_of_band"] is None
    assert [t["volume_m3"] for t in bed["trials"]] == pytest.approx([V0 * 2.0**k for k in (0.0, 0.125, 0.375, 0.5)])
    assert all(t["outlet_temperature_C"] <= 400.0 for t in bed["trials"]) and releases == 3


def test_a_closed_loop_bed_past_its_band_at_its_start_steps_down_by_an_eighth_then_by_secants() -> None:
    _built, record, releases = _closed_from(_PastBand, V0)
    [bed] = record["result"]["beds"]
    assert record["ok"] and bed["met"] and bed["search_end"] == "in_band"
    ladder = (0.0, -0.125, -0.375, -0.375 - 4.25 / 18.0)
    assert [t["volume_m3"] for t in bed["trials"]] == pytest.approx([V0 * 2.0**k for k in ladder])
    assert all(t["volume_m3"] < V0 for t in bed["trials"][1:]) and releases == 3


def test_a_closed_loop_bed_steeper_than_its_secant_brackets_and_ends_in_its_band() -> None:
    _built, record, releases = _closed_from(_LightOff, V0)
    [bed] = record["result"]["beds"]
    assert record["ok"] and bed["met"] and bed["search_end"] == "in_band"
    trials = bed["trials"]
    assert [t["volume_m3"] for t in trials[:4]] == pytest.approx([V0 * 2.0**k for k in (0.0, 0.125, 0.375, 0.5625)])
    assert [t["outlet_temperature_C"] > 400.0 for t in trials] == [False, False, False, True] + [False] * (len(trials) - 4)
    assert all(t["volume_m3"] < trials[3]["volume_m3"] for t in trials[4:]) and releases == len(trials) - 1


def test_a_closed_loop_bed_whose_exit_falls_with_the_length_ends_after_two_doublings_away() -> None:
    for block_class, passes, end in ((_LoopBlock, 1, "no_bed_moved"), (None, 12, "max_passes"),
                                     (_UnknownLoop, 12, "max_passes"), (_RaisingLoop, 12, "max_passes"),
                                     (_EmptyLoop, 12, "max_passes")):
        built, record, releases = _closed_from(_Falling, V0, block_class=block_class)
        assert not built["result"]["beds"][0]["met"]
        result = record["result"]
        [bed] = result["beds"]
        assert bed["search_end"] == "two_steps_no_closer" and not bed["met"] and bed["short_of_band"] is None
        ladder = (0.0, 0.125, 0.375, 0.875, 1.875, 2.875, 0.0)
        assert [t["volume_m3"] for t in bed["trials"][:7]] == pytest.approx([V0 * 2.0**k for k in ladder])
        assert len(result["passes"]) == passes and result["passes_end"] == end and releases == 6 * passes, block_class


class _DipThenRecovers(_Shaped):
    def shape(self, V):
        k = _k(V)
        return 0.5, (93.0 - 2.0 * k if k <= 0.875 else 91.25 + 1.5 * (k - 0.875))


def test_a_closed_loop_bed_whose_exit_dips_and_recovers_reaches_its_band() -> None:
    _built, record, releases = _closed_from(_DipThenRecovers, V0)
    result = record["result"]
    [bed] = result["beds"]
    assert record["ok"] and bed["met"] and bed["search_end"] == "in_band"
    ladder = (0.0, 0.125, 0.375, 0.875, 1.875, 2.875, 3.875, 4.875, 5.875)
    assert [t["volume_m3"] for t in bed["trials"]] == pytest.approx([V0 * 2.0**k for k in ladder]) and releases == 8
    assert bed["outlet_temperature_C"] == pytest.approx(398.75)
    assert len(result["passes"]) == 1 and result["passes_end"] == "settled" and result["settled"]


@pytest.mark.parametrize("noise", [0.0, 0.01])
def test_a_closed_loop_bed_converted_at_its_start_writes_nothing(noise) -> None:
    flat = type("_Conv", (_Flat,), {"noise_K": noise})
    _built, record, releases = _closed_from(flat, V0)
    [bed] = record["result"]["beds"]
    assert record["ok"] and bed["met"] and bed["search_end"] == rs.CONVERTED_AT_START
    assert bed["short_of_band"] == "base_component_converted" and math.isclose(bed["volume_m3"], V0, rel_tol=1e-9)
    assert [t["volume_m3"] for t in bed["trials"]] == pytest.approx([V0]) and releases == 0


@pytest.mark.parametrize(("phase", "why"), [(1.0, "exit_no_closer"), (-1.0, "conversion_levelling_off")])
def test_a_closed_loop_bed_flat_within_its_noise_ends_after_two_doublings_whatever_the_noise(phase, why) -> None:
    flat = type("_Noisy", (_Flat,), {"held_conversion": 0.5, "noise_K": 0.01 * phase})
    _built, record, releases = _closed_from(flat, V0)
    [bed] = record["result"]["beds"]
    assert record["result"]["passes"][0]["beds"][0]["search_end"] == "two_steps_no_closer"
    assert bed["met"] and bed["short_of_band"] == why and math.isclose(bed["volume_m3"], V0)
    ladder = (0.0, 0.125, 0.375, 0.875, 1.875, 2.875)
    assert [t["volume_m3"] for t in bed["trials"]] == pytest.approx([V0 * 2.0**k for k in ladder] + [V0])
    assert releases == 6 and len(record["result"]["passes"]) == 1


def test_a_closed_loop_search_writes_nothing_at_or_beyond_a_length_that_the_call_read_past_the_limit() -> None:
    written = []

    def trial(length):
        written.append(length)
        return 12.0 * math.log2(length) - 10.0

    end = rs._search(trial, 1.0, -10.0, 1.0, 6, first_step=0.125, past=[3.0, 2.0**0.8])
    middles = [2**0.375]
    for _ in range(4):
        middles.append(math.sqrt(middles[-1] * 2.0**0.8))
    assert end == "in_band" and written == pytest.approx([2**0.125] + middles, rel=1e-12)
    assert all(x < 2.0**0.8 for x in written) and math.log2(written[-1]) == pytest.approx(0.7734375)
    written.clear()
    ended = {}
    assert rs._search(trial, 1.0, -10.0, 1.0, 45, first_step=0.125, past=[3.0, 1.5], ended=ended) == rs.PAST_LIMIT_BOUND
    middles = [2**0.375]
    for _ in range(4):
        middles.append(math.sqrt(middles[-1] * 1.5))
    assert written == pytest.approx([2**0.125] + middles, rel=1e-12) and all(x < 1.5 for x in written)
    gap = ended[rs.BOUND_GAP_KEY]
    assert gap == pytest.approx(math.log2(1.5 / written[-1]), rel=1e-12) and 2.0**-7 < gap <= 2.0**-6
    written.clear()
    ended = {}
    assert rs._search(trial, 1.0, -10.0, 1.0, 45, first_step=0.125, past=[1.0], ended=ended) == rs.PAST_LIMIT_BOUND
    assert written == [] and ended == {rs.BOUND_GAP_KEY: 0.0}
    assert rs._search(trial, 1.0, -10.0, 1.0, 45, past=[1.5]) == "in_band" and written[0] == 2.0


def test_the_middles_below_u_go_on_where_the_response_speeds_up_and_end_where_the_budget_runs_out_there() -> None:
    written = []

    def speeding(length):
        written.append(length)
        k = math.log2(length)
        return -10.0 + 12.0 * k + 8.0 * k * k

    assert rs._search(speeding, 1.0, -10.0, 1.0, 45, first_step=0.125, past=[3.0, 1.5]) == "in_band"
    middles = [2**0.375]
    for _ in range(3):
        middles.append(math.sqrt(middles[-1] * 1.5))
    assert written == pytest.approx([2**0.125] + middles, rel=1e-12) and all(x < 1.5 for x in written)
    written.clear()

    def linear(length):
        written.append(length)
        return 12.0 * math.log2(length) - 10.0

    assert rs._search(linear, 1.0, -10.0, 1.0, 2, first_step=0.125, past=[3.0, 1.5]) == "trial_budget_used"
    assert written == pytest.approx([2**0.125, 2**0.375], rel=1e-12)
    written.clear()
    assert rs._search(linear, 1.0, -10.0, 1.0, 6, first_step=0.125, past=[3.0, 1.5]) == rs.PAST_LIMIT_BOUND
    assert len(written) == 6


@pytest.mark.parametrize("value", ["0", "1.5", "nan"])
def test_the_row_of_the_closed_loop_search_is_checked(value) -> None:
    rows = rs.load_defaults()
    assert rs._first_step(rows) == 0.125 and "BED-CLOSER-MIN-K" not in rows and not hasattr(rs, "CLOSER_ROW")
    bad = {**rows, rs.FIRST_STEP_ROW: {**rows[rs.FIRST_STEP_ROW], "value": value}}
    with pytest.raises(rs.ReactionStepError, match=rs.FIRST_STEP_ROW):
        rs._first_step(bad)


def test_mode_build_reads_no_row_of_the_closed_loop_search() -> None:
    rows = rs.load_defaults()
    bad = {**rows, rs.FIRST_STEP_ROW: {**rows[rs.FIRST_STEP_ROW], "value": "0"}}
    record = _shaped(_Approaching, 400.0, _given(256.0), defaults=bad)
    [bed] = record["result"]["beds"]
    assert record["error"] is None and bed["search_end"] == rs.VOLUME_CAP
    assert [t["volume_m3"] for t in bed["trials"]] == pytest.approx([256.0 * 2.0**k for k in range(18)] + [256.0])


class _Curving(_Shaped):
    def shape(self, V):
        k = _k(V)
        return 0.5, 90.0 + 18.0 * k + 8.0 * k * k


def test_a_closed_loop_trial_in_the_band_past_its_centre_ends_the_search_at_once() -> None:
    _built, record, releases = _closed_from(_Curving, V0)
    [bed] = record["result"]["beds"]
    assert record["ok"] and bed["met"] and bed["search_end"] == "in_band" and releases == 3
    temps = [t["outlet_temperature_C"] for t in bed["trials"]]
    assert len(temps) == 4 and 399.0 < temps[-1] <= 400.0 and all(T < 398.0 for T in temps[:3])


class _RiseThenConverted(_Shaped):
    def shape(self, V):
        return (0.99, 45.0) if _k(V) < 0.1 else (0.9995, 47.0)


def test_a_closed_loop_bed_converted_after_its_start_ends_as_soon_as_the_rule_names_it() -> None:
    _built, record, releases = _closed_from(_RiseThenConverted, V0)
    [bed] = record["result"]["beds"]
    assert record["ok"] and bed["met"] and bed["search_end"] == rs.EXIT_LEVELLED
    assert bed["short_of_band"] == "base_component_converted"
    ladder = (0.0, 0.125, 0.375, 0.875, 0.125)
    assert [t["volume_m3"] for t in bed["trials"]] == pytest.approx([V0 * 2.0**k for k in ladder]) and releases == 4


def test_the_start_read_counts_every_reactions_base_component_converted_or_at_a_trace() -> None:
    laws = [SimpleNamespace(base="Comp-A"), SimpleNamespace(base="Comp-B"), SimpleNamespace(base="Comp-A")]

    def read(fed_b, left_a, left_b, known=True):
        return {"known": known,
                "inlet": {"flows": {"Comp-A": 2.0, "Comp-B": fed_b, "Comp-N": 98.0 - fed_b}},
                "outlet": {"flows": {"Comp-A": left_a, "Comp-B": left_b, "Comp-N": 98.0 - fed_b}}}

    assert rs._all_converted(read(5.0, 1e-4, 1e-3), laws, 1e-4, 0.999)
    assert not rs._all_converted(read(5.0, 1e-4, 4.0), laws, 1e-4, 0.999)
    assert not rs._all_converted(read(5.0, 1e-4, None), laws, 1e-4, 0.999)
    assert rs._all_converted(read(0.005, 1e-4, 0.005), laws, 1e-4, 0.999)
    assert not rs._all_converted(read(5.0, 1.0, 1e-3), laws, 1e-4, 0.999)
    assert not rs._all_converted(read(5.0, 1e-4, 1e-3, known=False), laws, 1e-4, 0.999)


class _SteadyClimb(_Shaped):
    def shape(self, V):
        return 0.5, 80.0 + 3.0 * _k(V)


def test_a_closed_loop_bed_that_climbs_by_more_than_its_tolerance_at_each_doubling_is_not_ended_early() -> None:
    _built, record, releases = _closed_from(_SteadyClimb, V0)
    [bed] = record["result"]["beds"]
    assert record["ok"] and bed["met"] and bed["search_end"] == "in_band"
    ks = [_k(t["volume_m3"]) for t in bed["trials"]]
    assert ks == pytest.approx([0.0, 0.125, 0.375, 0.875, 1.875, 2.875, 3.875, 4.875, 5.875, 5.875 + 1.375 / 3.0])
    assert 398.0 <= bed["outlet_temperature_C"] <= 400.0 and releases == 9


class _Jump(_Shaped):
    shift, warm_from = 0.0, None

    def shape(self, V):
        k = _k(V)
        warm = self.shift if self.warm_from is not None and self.step_releases >= self.warm_from else 0.0
        return 0.5, 90.0 + 2.0 * k + (20.0 if k >= 0.3 else 0.0) + warm


def _later_writes(record):
    [bed] = record["result"]["beds"]
    first = [t for t in bed["trials"] if t["pass"] == 1]
    past = min(t["volume_m3"] for t in first if t["outlet_temperature_C"] > 400.0)
    later = [t for t in bed["trials"] if t["pass"] > 1]
    starts = {t["pass"]: t for t in reversed(later)}
    return [t for t in later if t is not starts[t["pass"]]], past


def test_a_closed_loop_that_does_not_move_writes_nothing_beyond_a_length_read_past_in_an_earlier_pass() -> None:
    for block_class in (_LoopBlock, None, _UnknownLoop):
        _built, record, releases = _closed_from(_Jump, V0, params={"trial_budget": 4}, block_class=block_class)
        result = record["result"]
        assert result["passes_end"] == "no_bed_moved" and len(result["passes"]) == 3, block_class
        assert releases == 8, block_class
        counts = [p["beds"][0]["trial_count"] for p in result["passes"]]
        assert counts == [5, 5, 1], counts
        assert result["passes"][-1]["beds"][0]["search_end"] == rs.PAST_LIMIT_BOUND
        gaps = [p["beds"][0][rs.BOUND_GAP_KEY] for p in result["passes"]]
        assert gaps[:2] == [None, None] and 2.0**-8 < gaps[2] <= 2.0**-6, gaps
        assert result["beds"][0][rs.BOUND_GAP_KEY] == gaps[2]
        assert not result["settled"]
        writes, past = _later_writes(record)
        assert writes and all(t["volume_m3"] < past for t in writes)
        assert all(s["bound_lapsed"] is None for p in result["passes"] for s in p["beds"])


@pytest.mark.parametrize("offset", [1e-12, -1e-12, 5e-12, -5e-12])
def test_the_jumps_counts_hold_under_an_offset_of_its_readings_at_the_rounding(offset) -> None:
    jump = type("_JumpOffset", (_Jump,), {"shift": offset, "warm_from": 0})
    _built, record, releases = _closed_from(jump, V0, params={"trial_budget": 4}, block_class=_LoopBlock)
    result = record["result"]
    assert result["passes_end"] == "no_bed_moved" and len(result["passes"]) == 3
    assert releases == 8


def test_a_dip_below_u_goes_on_towards_u_and_reaches_its_band() -> None:
    written = []

    def dipping(length):
        written.append(length)
        k = math.log2(length)
        return 12.0 * k - 10.0 - (5.0 if 0.3 < k < 0.45 else 0.0)

    assert rs._search(dipping, 1.0, -10.0, 1.0, 45, first_step=0.125, past=[3.0, 2.0**0.8]) == "in_band"
    assert all(x < 2.0**0.8 for x in written) and math.log2(written[2]) == pytest.approx(0.5875)
    assert math.log2(written[-1]) == pytest.approx(0.76763245, abs=1e-8)


def test_a_middle_that_no_read_back_tells_from_u_is_not_written() -> None:
    written = []

    def trial(length):
        written.append(length)
        return 12.0 * math.log2(length) - 10.0

    ended = {}
    end = rs._search(trial, 1.0, -10.0, 1.0, 45, first_step=0.125, past=[2.0**1.9e-9], finest=2.0**-29, ended=ended)
    assert end == rs.PAST_LIMIT_BOUND and written == [] and ended[rs.BOUND_GAP_KEY] == pytest.approx(1.9e-9, rel=1e-6)


def test_the_halvings_row_given_to_a_closed_loop_call_reaches_its_search() -> None:
    rows = rs.load_defaults()
    assert rs._halvings(rows) == 6
    ends = {}
    for H in (6, 8):
        given = {**rows, rs.HALVINGS_ROW: {**rows[rs.HALVINGS_ROW], "value": str(H)}}
        _built, record, releases = _closed_from(_Jump, V0, params={"trial_budget": 4}, block_class=_LoopBlock,
                                                defaults=given)
        result = record["result"]
        [bed] = result["beds"]
        ends[H] = ([(p["beds"][0]["search_end"], p["beds"][0]["trial_count"]) for p in result["passes"]], releases,
                   bed[rs.BOUND_GAP_KEY])
    assert ends[6][:2] == ([("trial_budget_used", 5)] * 2 + [(rs.PAST_LIMIT_BOUND, 1)], 8)
    assert 2.0**-8 < ends[6][2] <= 2.0**-6
    assert ends[8][:2] == ([("trial_budget_used", 5)] * 3 + [(rs.PAST_LIMIT_BOUND, 1)], 12)
    assert ends[8][2] <= 2.0**-8


def test_a_gap_of_2_to_the_minus_h_below_u_ends_the_search_and_a_gap_just_above_writes_one_middle() -> None:
    def search(gap: float):
        written: list[float] = []
        ended: dict = {}

        def trial(length):
            written.append(length)
            return 12.0 * math.log2(length) - 10.0

        end = rs._search(trial, 1.0, -10.0, 1.0, 45, first_step=0.125, past=[2.0**gap], finest=2.0**-6, ended=ended)
        return end, [math.log2(x) for x in written], ended[rs.BOUND_GAP_KEY]

    end, middles, left = search(2.0**-6)
    assert end == rs.PAST_LIMIT_BOUND and middles == [] and left == pytest.approx(2.0**-6, abs=1e-12)
    end, middles, left = search(2.0**-6 * 1.01)
    assert end == rs.PAST_LIMIT_BOUND and middles == pytest.approx([2.0**-6 * 1.01 / 2.0], abs=1e-12)
    assert left == pytest.approx(2.0**-6 * 1.01 / 2.0, abs=1e-12)


def test_the_reviews_example_that_speeds_up_below_u_reaches_its_band() -> None:
    written = []

    def light_off(length):
        written.append(length)
        k = math.log2(length)
        return -9.0 + 2.0 * k + 200.0 * max(0.0, k - 0.45)

    assert rs._search(light_off, 1.0, -9.0, 1.0, 45, first_step=0.125, past=[2.0**0.5]) == "in_band"
    assert [math.log2(x) for x in written[:5]] == pytest.approx([0.125, 0.375, 0.4375, 0.46875, 0.484375])
    assert len(written) == 6 and math.log2(written[-1]) == pytest.approx(0.4901, abs=1e-4)
    assert all(x < 2.0**0.5 for x in written)


def test_the_bound_stays_where_the_start_reads_closer_to_the_limit_and_lapses_only_where_further() -> None:
    def at(length, T, known=True, k=None):
        return {"known": known, "length_m": length, "outlet_temperature_C": T, **({} if k is None else {"pass": k})}

    earlier = [at(2.0, 390.0), at(3.0, 410.0), at(2.0, 395.0)]
    assert rs._bound_lapse(earlier, at(2.0, 397.0), 1.0, 1.0) is None
    assert rs._bound_lapse(earlier, at(2.0, 393.5), 1.0, 1.0) is None
    assert rs._bound_lapse(earlier, at(2.0, 389.5), 1.0, 1.0) is None
    assert rs._bound_lapse(earlier, at(2.0, 388.5), 1.0, 1.0) == {"length_m": 2.0, "read_before_C": 390.0,
                                                                  "read_now_C": 388.5, "pass_before": None}
    assert rs._bound_lapse(earlier, at(2.5, 380.0), 1.0, 1.0) is None
    assert rs._bound_lapse(earlier, at(2.0, 380.0, known=False), 1.0, 1.0) is None
    assert rs._bound_lapse([at(2.0, 205.0)], at(2.0, 207.0), -1.0, 1.0)["read_now_C"] == 207.0
    assert rs._bound_lapse([at(2.0, 205.0)], at(2.0, 203.0), -1.0, 1.0) is None
    drift = [at(2.0, 395.0, k=1), at(2.0, 394.4, k=2)]
    assert rs._bound_lapse(drift, at(2.0, 393.8), 1.0, 1.0, since=1) == {
        "length_m": 2.0, "read_before_C": 395.0, "read_now_C": 393.8, "pass_before": 1}
    assert rs._bound_lapse(drift, at(2.0, 393.8), 1.0, 1.0, since=2) is None
    across = [at(2.0 * (1.0 + 6e-10), 410.6, k=8), at(2.0, 390.6, k=8)]
    start = at(2.0 * (1.0 - 3e-10), 390.6)
    assert rs._bound_lapse(across, start, 1.0, 1.0, since=8)["read_before_C"] == 410.6
    assert rs._bound_lapse(across, start, 1.0, 1.0, since=8, limit=400.0) is None
    assert rs._bound_lapse(across, at(2.0, 389.0), 1.0, 1.0, since=8, limit=400.0) == {
        "length_m": 2.0, "read_before_C": 390.6, "read_now_C": 389.0, "pass_before": 8}
    assert rs._bound_lapse([at(2.0, 195.0, k=1)], at(2.0, 207.0), -1.0, 1.0, since=1, limit=200.0) is None


def test_a_closed_loop_call_that_makes_no_release_ends_its_passes_where_no_bed_moved() -> None:
    _built, record, releases = _closed_from(_UnsolvedAbove, 9.0)
    result = record["result"]
    [bed] = result["beds"]
    assert bed["search_end"] == "unknown_at_start" and not bed["met"] and releases == 0
    assert len(result["passes"]) == 1 and result["passes_end"] == "no_bed_moved" and not result["settled"]
    assert result["passes"][0]["releases"] == 0


class _UnsolvedSecond(_UsedUp):
    def step_solve(self) -> None:
        super().step_solve()
        name, _inlet, outlet = self.step_beds[1]
        if self.step_case.Flowsheet.Operations.items[name].volume > 8.0:
            self.step_case.Flowsheet.MaterialStreams.items[outlet].clear()


def _beside(fake_class, block_class, volumes, base_in_feed, side_feed=None, params=None, switch=None,
            side_from=None, heat_from=None):
    hysys = fake_class(order=h.ORDER, base="Comp-A", product="Comp-C", beds=TWO_BEDS,
                       feed=(TWO_BEDS[0][1], 300.0, 900.0, {"Comp-A": 0.02, "Comp-B": 0.05}))
    block = (block_class or h.FakeBlock)(hysys)
    built = rs.run(block, h.d0_record(TWO_BEDS), [h.reaction()], _given(9.0), limits=(limit(340.0),))
    assert built["error"] is None, built["error"]
    hysys.left, hysys.side_feed = 0.5, side_feed
    feed = {"Comp-A": base_in_feed, "Comp-B": 0.05}
    hysys.step_case.Flowsheet.MaterialStreams.items["Feed-1"].set(300.0, 900.0, feed)
    for (name, _inlet, _outlet), volume in zip(TWO_BEDS, volumes):
        op = hysys.step_case.Flowsheet.Operations.items[name]
        op.TubeLengthValue *= volume / op.volume
    if hasattr(block, "armed"):
        block.armed = True
    block.hold()
    block.release()
    releases = hysys.step_releases
    if switch is not None:
        hysys.left_from = (releases + switch[0], switch[1])
    if side_from is not None:
        hysys.side_from = (releases + side_from[0], side_from[1])
    if heat_from is not None:
        hysys.heat_from = (releases + heat_from[0], heat_from[1])
    record = rs.run(block, h.d0_record(TWO_BEDS), [h.reaction()], params or {}, limits=(limit(340.0),),
                    mode="closed_loop")
    assert record["error"] is None, record["error"]
    return record["result"], hysys.step_releases - releases


def test_a_bed_no_base_component_reaches_beside_one_that_repeats_its_search_ends_the_passes_after_the_second() -> None:
    for block_class, passes, end in ((_LoopBlock, 2, "no_bed_moved"), (None, 12, "max_passes"),
                                     (_UnknownLoop, 12, "max_passes")):
        result, releases = _beside(_UsedUp, block_class, (4.0, 4.0), 0.0, side_feed=(1, 0.02))
        assert [[s["search_end"] for s in p["beds"]] for p in result["passes"]] == [
            [rs.NO_BASE, "two_steps_no_closer"]] * passes, block_class
        assert [p["off"] for p in result["passes"]] == [["Bed-A"]] * passes
        assert [p["beds"][1]["trial_count"] for p in result["passes"]] == [7] * passes
        assert [p["releases"] for p in result["passes"]] == [6] * passes
        assert result["passes_end"] == end and releases == 6 * passes and not result["settled"]
        assert result["beds"][1]["met"] and result["beds"][1]["short_of_band"] == "conversion_levelling_off"


def test_a_bed_unknown_at_its_start_beside_a_bed_that_searches_gets_a_second_pass() -> None:
    result, releases = _beside(_UnsolvedSecond, _LoopBlock, (4.0, 9.0), 0.02)
    assert [[s["search_end"] for s in p["beds"]] for p in result["passes"]] == [
        ["two_steps_no_closer", "unknown_at_start"]] * 2
    assert [p["off"] for p in result["passes"]] == [["Bed-B"]] * 2
    assert result["passes_end"] == "no_bed_moved" and releases == 12 and not result["settled"]
    assert result["beds"][0]["met"] and not result["beds"][1]["solved"]


def test_a_searched_bed_whose_exit_moved_after_its_search_counts_as_unsearched_and_gets_another_pass() -> None:
    result, releases = _beside(_UsedUp, _LoopBlock, (4.0, 4.0), 0.02, switch=(12, 0.3))
    assert [p["off"] for p in result["passes"]] == [["Bed-A", "Bed-B"], []]
    assert result["passes"][0]["beds"][0]["outlet_temperature_C"] == pytest.approx(310.0)
    assert [p["after"][0]["outlet_temperature_C"] for p in result["passes"]] == pytest.approx([314.0, 314.0])
    assert result["passes"][0]["beds"][1]["outlet_temperature_C"] == pytest.approx(288.2)
    assert result["passes"][0]["after"][1]["outlet_temperature_C"] == pytest.approx(288.2)
    first_b = [t for t in result["beds"][1]["trials"] if t["pass"] == 1]
    assert first_b[0]["outlet_temperature_C"] == pytest.approx(285.0) and first_b[-1]["volume_m3"] == pytest.approx(4.0)
    assert result["passes_end"] == "settled" and result["settled"] and releases == 24
    assert all(b["met"] and b["short_of_band"] == "conversion_levelling_off" for b in result["beds"])


def test_a_bed_whose_own_write_of_its_kept_length_reads_a_moved_state_counts_as_moved() -> None:
    result, releases = _beside(_UsedUp, _LoopBlock, (4.0, 4.0), 0.02, side_from=(12, (1, 0.01)))
    first = result["passes"][0]
    assert first["off"] == ["Bed-B"] and first["beds"][1]["outlet_temperature_C"] == pytest.approx(290.0)
    assert first["after"][1]["outlet_temperature_C"] == pytest.approx(290.0)
    first_b = [t for t in result["beds"][1]["trials"] if t["pass"] == 1]
    assert first_b[0]["outlet_temperature_C"] == pytest.approx(285.0) and first_b[-1]["volume_m3"] == pytest.approx(4.0)
    assert [p["off"] for p in result["passes"]] == [["Bed-B"], []]
    assert result["passes_end"] == "settled" and result["settled"] and releases == 24
    assert all(b["met"] and b["short_of_band"] == "conversion_levelling_off" for b in result["beds"])


def test_a_bed_bound_after_a_fall_buys_no_further_pass_beside_a_bed_that_searches_and_stands() -> None:
    falls = type("_FallsOnTheSecondTrial", (_FallsOnce,), {"fall_on": 3})
    result, releases = _beside(_UsedUp, falls, (4.0, 4.0), 0.02, params={rs.GUARD_KEY: True})
    assert [[s["search_end"] for s in p["beds"]] for p in result["passes"]] == [
        [rs.LOOP_BOUND, "two_steps_no_closer"]] * 2
    assert [[s["trial_count"] for s in p["beds"]] for p in result["passes"]] == [[4, 7], [1, 7]]
    assert [p["off"] for p in result["passes"]] == [["Bed-A"]] * 2
    first, second = result["beds"]
    assert [math.log2(t["volume_m3"] / 4.0) for t in first["trials"]] == pytest.approx(
        [0.0, 0.125, 0.375, 0.125, 0.125], abs=1e-9)
    assert [t.get("loop_whole") for t in first["trials"]] == [None, True, False, True, None]
    assert first["restored"] is True and not first["met"] and second["met"]
    assert second["short_of_band"] == "conversion_levelling_off" and second["volume_m3"] == pytest.approx(4.0)
    assert result["passes_end"] == "no_bed_moved" and releases == 15 and not result["settled"]
    assert [p["releases"] for p in result["passes"]] == [9, 6]


def test_a_pass_that_stands_but_ends_its_beds_otherwise_than_the_one_before_is_followed_by_a_third() -> None:
    result, releases = _beside(_UnsolvedSecond, _LoopBlock, (4.0, 9.0), 0.02, switch=(12, 0.0))
    assert [[s["search_end"] for s in p["beds"]] for p in result["passes"]] == [
        ["two_steps_no_closer", "unknown_at_start"], ["two_steps_no_closer", rs.USED_UP],
        ["converted_at_start", rs.USED_UP]]
    assert [p["off"] for p in result["passes"]] == [["Bed-B"], ["Bed-A", "Bed-B"], ["Bed-B"]]
    assert [s["volume_m3"] for p in result["passes"] for s in p["beds"]] == pytest.approx([4.0, 9.0] * 3)
    assert result["passes"][1]["after"][0]["outlet_temperature_C"] == pytest.approx(320.0)
    assert [p["releases"] for p in result["passes"]] == [6, 6, 0]
    assert result["passes_end"] == "no_bed_moved" and releases == 12 and not result["settled"]


def test_a_bed_in_its_band_at_its_start_that_is_off_at_the_snapshot_gets_another_pass() -> None:
    result, releases = _beside(_UsedUp, _LoopBlock, (4.0, 4.0), 0.078, heat_from=(1, -6.0))
    assert [[s["search_end"] for s in p["beds"]] for p in result["passes"]] == [
        ["in_band", "two_steps_no_closer"], ["two_steps_no_closer", "two_steps_no_closer"]]
    assert [p["off"] for p in result["passes"]] == [["Bed-A"], []]
    assert result["passes"][0]["beds"][0]["outlet_temperature_C"] == pytest.approx(339.0)
    after = [a["outlet_temperature_C"] for p in result["passes"] for a in p["after"]]
    assert after == pytest.approx([333.0, 328.5] * 2)
    assert [p["releases"] for p in result["passes"]] == [6, 12]
    assert result["passes_end"] == "settled" and result["settled"] and releases == 18


def _sized(T, solved=True, before=None):
    rows = [] if before is None else [{"length_m": 4.0, "known": True, "outlet_temperature_C": before}]
    rows.append({"length_m": 4.0, "known": solved, "outlet_temperature_C": T})
    return {"outlet_temperature_C": T, "solved": solved, "trials": rows}


@pytest.mark.parametrize(("now", "solved", "sized", "moved"), [
    (314.0, True, _sized(310.0), True),
    (310.5, True, _sized(310.0), False),
    (309.0, True, _sized(310.0), False),
    (308.5, True, _sized(310.0), True),
    (None, False, _sized(310.0), True),
    (310.0, True, _sized(None, solved=False), True),
    (310.0, False, _sized(310.0), True),
    (310.0, True, _sized(310.0, solved=False), True),
    (290.0, True, _sized(290.0, before=285.0), True),
    (290.5, True, _sized(290.0, before=290.0), False),
])
def test_a_bed_moved_since_its_sizing_where_its_exit_lies_further_than_the_tolerance_or_reads_unknown(
        now, solved, sized, moved) -> None:
    assert rs._moved_since({"outlet_temperature_C": now, "solved": solved}, sized, 1.0) is moved


def _sized3(T, conversion):
    return {**_sized(T), "conversion": conversion}


@pytest.mark.parametrize(("now", "conversion", "sized", "moved"), [
    (313.0, 0.5, _sized3(310.0, 0.5), True),
    (341.2, 0.5, _sized3(342.0, 0.5), True),
    (342.0, 0.5, _sized3(341.2, 0.5), True),
    (341.0, 0.5, _sized3(340.5, 0.5), False),
    (310.0, 0.25, _sized3(310.0, 0.5), True),
    (310.0, 0.75, _sized3(310.0, 0.5), True),
    (310.0, 0.5005, _sized3(310.0, 0.5), False),
])
def test_moved_reads_the_snapshots_three_tests_where_the_limit_and_the_full_conversion_are_given(
        now, conversion, sized, moved) -> None:
    read = {"outlet_temperature_C": now, "solved": True, "conversion": conversion}
    assert rs._moved_since(read, sized, 1.0, limit(343.5), _full()) is moved
    assert rs._moved_since(read, sized, 1.0) is (abs(now - sized["outlet_temperature_C"]) > 1.0)


@pytest.mark.parametrize(("state", "whole"), [
    ({"label": "fake", "hold": 3, "members": {"Rec-A": True, "Col-1": True}}, True),
    ({"label": "fake", "hold": 3, "members": {}}, False),
    ({"label": "fake", "hold": 2, "members": {"Rec-A": True}}, False),
    ({"label": "fake", "hold": None, "members": {"Rec-A": True}}, False),
    ({"label": "fake", "hold": 3, "members": {"Rec-A": True, "Col-1": None}}, False),
    ({"label": "fake", "hold": 3, "members": {"Rec-A": False}}, False),
    ({"label": "fake", "hold": 3, "members": {"Rec-A": 1}}, False),
    ({"label": "fake", "hold": 3, "column": {"converged": True}, "recycles": []}, False),
    ({"label": "fake", "hold": 3, "members": {"Rec-A": True}, "error": "a COM error"}, False),
    ({"label": "fake", "hold": 3, "members": {"Rec-A": True}, "not_read": "the deadline"}, False),
    ({"label": "fake", "hold": 3, "members": ["Rec-A"]}, False),
    (None, False),
])
def test_the_loop_reads_whole_only_after_the_steps_own_hold_and_where_every_member_reads_true(state, whole) -> None:
    assert rs._loop_whole(state, 3) is whole


def test_mode_closed_loop_reads_the_loop_directly_after_each_of_its_own_releases_and_mode_build_never() -> None:
    seen: list[int] = []

    class Counting(_LoopBlock):
        def loop_state(self):
            assert self.hold_no == 0 and self.log[-1]["label"] == "release"
            seen.append(self.hysys.step_releases)
            return super().loop_state()

    _built, record, releases = _closed_from(_Falling, V0, block_class=Counting)
    assert record["result"]["passes_end"] == "no_bed_moved" and releases == 6
    assert len(seen) == 6 and seen == list(range(seen[0], seen[0] + 6))


def test_a_block_that_numbers_no_holds_never_reads_the_loop_whole() -> None:
    state = {"hold": None, "members": {"Rec-A": True}}
    assert rs._loop_whole(state, None) is False and rs._loop_whole({**state, "hold": 3}, 3) is True


def test_reads_of_the_loop_that_raise_leave_the_release_of_an_undo_whole() -> None:
    class PutFails(_RaisingLoop):
        armed = False

        def call(self, label, fn, record):
            if self.armed and label == "pfr.TubeLengthValue.put":
                raise RuntimeError("the write failed")
            return super().call(label, fn, record)

    hysys = _Falling(order=h.ORDER, base="Comp-A", product="Comp-C", beds=ONE_BED,
                     feed=(ONE_BED[0][1], 300.0, 900.0, {"Comp-A": 0.02, "Comp-B": 0.05}))
    block = PutFails(hysys)
    built = rs.run(block, h.d0_record(ONE_BED), [h.reaction()], _given(V0, trial_budget=3), limits=(limit(400.0),))
    assert built["error"] is None, built["error"]
    block.armed = True
    record = rs.run(block, h.d0_record(ONE_BED), [h.reaction()], {}, limits=(limit(400.0),), mode="closed_loop")
    error = record["error"]
    assert error["class"] == "RuntimeError" and error["undo"] == {"released": True} and error["fatal"] is False
    assert block.hold_no == 0 and not hysys.step_held


def test_a_base_component_at_a_trace_that_forms_in_the_bed_is_not_read_converted() -> None:
    laws = [SimpleNamespace(base="Comp-A"), SimpleNamespace(base="Comp-B")]

    def formed(left_b):
        return {"known": True, "inlet": {"flows": {"Comp-A": 2.0, "Comp-B": 0.005, "Comp-N": 97.995}},
                "outlet": {"flows": {"Comp-A": 1e-4, "Comp-B": left_b, "Comp-N": 97.995}}}

    assert rs._all_converted(formed(0.005), laws, 1e-4, 0.999)
    assert not rs._all_converted(formed(1.0), laws, 1e-4, 0.999)
    assert not rs._all_converted(formed(None), laws, 1e-4, 0.999)


def test_the_converted_end_needs_a_rise_within_the_tolerance_per_doubling_or_every_base_component_converted() -> None:
    def trial(k, T):
        return {"known": True, "length_m": 2.0**k, "outlet_temperature_C": T, "conversion": 0.9995}

    target, inlets = limit(400.0), [300.0] * 3
    heating = [trial(0.0, 396.0), trial(0.125, 396.25), trial(0.375, 396.75)]
    assert not rs._levelled_at_start(heating, target, 1.0, 1.0, 0.999, inlets)
    assert rs._levelled_at_start(heating, target, 1.0, 1.0, 0.999, inlets, every_converted=True)
    flat = [trial(0.0, 396.0), trial(0.125, 396.01), trial(0.375, 395.99)]
    assert rs._levelled_at_start(flat, target, 1.0, 1.0, 0.999, inlets)


class _SecondLawHeating(_Shaped):
    def shape(self, V):
        return 0.9995, 94.0 + 2.0 * _k(V)

    def second_share(self, V):
        return 0.5 + 0.1 * _k(V)

    def step_solve(self) -> None:
        super().step_solve()
        [(name, _inlet, outlet)] = self.step_beds
        out = self.step_case.Flowsheet.MaterialStreams.items[outlet]
        if out.T is not None:
            share = self.second_share(self.step_case.Flowsheet.Operations.items[name].volume)
            flows = dict(out.flows)
            flows["Comp-C"] += flows["Comp-B"] * share
            flows["Comp-B"] *= 1.0 - share
            out.set(out.T, out.P, flows)


def test_a_closed_loop_bed_with_its_first_base_converted_and_a_second_reaction_heating_reaches_its_band() -> None:
    _built, record, releases = _closed_from(_SecondLawHeating, V0, reactions=[h.reaction(), _on_comp_b()])
    result = record["result"]
    [bed] = result["beds"]
    assert record["ok"] and bed["met"] and bed["search_end"] == "in_band" and bed["short_of_band"] is None
    ladder = (0.0, 0.125, 0.375, 0.875, 1.875, 2.5)
    assert [t["volume_m3"] for t in bed["trials"]] == pytest.approx([V0 * 2.0**k for k in ladder]) and releases == 5
    assert len(result["passes"]) == 1 and result["passes_end"] == "settled" and result["settled"]


class _SecondConvertedLate(_SecondLawHeating):
    def second_share(self, V):
        return min(0.9995, 0.99 + 0.03 * _k(V))


def test_a_closed_loop_bed_whose_every_base_component_reads_converted_while_its_exit_rises_ends_by_b() -> None:
    _built, record, releases = _closed_from(_SecondConvertedLate, V0, reactions=[h.reaction(), _on_comp_b()])
    result = record["result"]
    [bed] = result["beds"]
    assert record["ok"] and bed["met"] and bed["search_end"] == "exit_levelled"
    assert bed["short_of_band"] == "base_component_converted" and releases == 3
    assert [_k(t["volume_m3"]) for t in bed["trials"]] == pytest.approx([0.0, 0.125, 0.375, 0.0], abs=1e-9)
    assert len(result["passes"]) == 1 and result["settled"]


class _FormsSecondBase(_Shaped):
    def shape(self, V):
        return 0.9995, 94.0 + 2.0 * _k(V)

    def step_solve(self) -> None:
        super().step_solve()
        [(_name, _inlet, outlet)] = self.step_beds
        out = self.step_case.Flowsheet.MaterialStreams.items[outlet]
        if out.T is not None:
            flows = dict(out.flows)
            flows["Comp-B"] += 0.001
            flows["Comp-C"] -= 0.001
            out.set(out.T, out.P, flows)


def test_a_closed_loop_bed_that_forms_a_base_component_fed_at_a_trace_is_not_converted_at_its_start() -> None:
    feed = {"Comp-A": 0.02, "Comp-B": 1e-7}
    _built, record, releases = _closed_from(_FormsSecondBase, V0, reactions=[h.reaction(), _on_comp_b()], feed=feed)
    result = record["result"]
    [bed] = result["beds"]
    assert record["ok"] and bed["met"] and bed["search_end"] == "in_band" and releases == 5
    ladder = (0.0, 0.125, 0.375, 0.875, 1.875, 2.5)
    assert [_k(t["volume_m3"]) for t in bed["trials"]] == pytest.approx(ladder, abs=1e-9)
    assert len(result["passes"]) == 1 and result["settled"]


class _SlowClimb(_Shaped):
    rise0, per, light = 96.0, 0.3, None

    def shape(self, V):
        k = _k(V)
        return 0.5, self.rise0 + self.per * k + (10.0 * max(0.0, k - self.light) if self.light is not None else 0.0)


@pytest.mark.parametrize(("rise0", "per", "light", "passes", "why", "k_kept", "releases"), [
    (96.0, 0.30, None, 1, "exit_no_closer", 0.0, 6),
    (96.0, 0.45, None, 1, "exit_no_closer", 0.875, 6),
    (90.0, 0.75, None, 4, None, 11.5, 20),
    (96.0, 0.10, 5.0, 1, "exit_no_closer", 0.0, 6),
])
def test_the_stated_limits_of_n6_on_slow_climbs(rise0, per, light, passes, why, k_kept, releases) -> None:
    climb = type("_Climb", (_SlowClimb,), {"rise0": rise0, "per": per, "light": light})
    _built, record, n = _closed_from(climb, V0)
    result = record["result"]
    [bed] = result["beds"]
    assert len(result["passes"]) == passes and result["settled"] and bed["met"] and bed["short_of_band"] == why
    assert math.isclose(_k(bed["volume_m3"]), k_kept, abs_tol=1e-9) and n == releases


class _FallsAbove(_LoopBlock):
    falls_above = V0 * 2.0**0.45


class _FallsAndStays(_FallsAbove):
    sticky = True


class _FallsOnce(_LoopBlock):
    fall_on = 7

    def __init__(self, hysys) -> None:
        super().__init__(hysys)
        self.armed_releases = 0

    def release(self):
        out = super().release()
        if self.armed:
            self.armed_releases += 1
            if self.armed_releases == self.fall_on:
                self.last["members"] = {"Rec-A": False}
        return out


def test_a_fall_in_the_bracket_writes_back_the_last_whole_length_inside_the_limit() -> None:
    falls = type("_FallsOnTheIllinoisTrial", (_FallsOnce,), {"fall_on": 5})
    _built, record, releases = _closed_from(_LightOff, V0, params={rs.GUARD_KEY: True}, block_class=falls)
    result = record["result"]
    [bed] = result["beds"]
    first = [t for t in bed["trials"] if t["pass"] == 1]
    start = first[0]["length_m"]
    assert [_k(t["volume_m3"]) for t in first[:4]] == pytest.approx([0.0, 0.125, 0.375, 0.5625])
    assert [t["outlet_temperature_C"] for t in first[1:4]] == pytest.approx([390.25, 395.25, 406.875])
    assert [t.get("loop_whole") for t in first] == [None, True, True, True, False, True]
    assert first[-1]["length_m"] == pytest.approx(start * 2.0**0.375)
    assert bed["search_end"] == rs.LOOP_BOUND and bed["restored"] is True and not bed["met"]
    assert bed["last_whole_length_m"] == pytest.approx(start * 2.0**0.375)
    fell = bed["fell_at"]
    assert (fell["pass"], fell["trial"], fell["search_end"]) == (1, 4, None)
    assert fell["move_doublings"] == pytest.approx(abs(math.log2(first[4]["length_m"] / first[3]["length_m"])))
    assert bed["move_ceiling_doublings"] == pytest.approx(max(2.0**-6, fell["move_doublings"] / 2.0))
    assert result["passes_end"] == "no_bed_moved" and releases == 5 and len(result["passes"]) == 2


class _GuardClimb(_Shaped):
    def shape(self, V):
        return 0.5, 90.0 + 4.0 * _k(V)


def test_the_keys_of_a_previous_bed_that_mode_closed_loop_reads_are_exported_as_a_tuple() -> None:
    assert rs.PREVIOUS_FIELDS == ("volume_m3", "outlet_temperature_C", "conversion", "short_of_band", "met")


def test_each_key_of_previous_fields_is_one_that_the_hold_reads() -> None:
    kept = dict(zip(rs.PREVIOUS_FIELDS, (4.0, 330.0, 0.5, "conversion_levelling_off", True), strict=True))
    other = dict(zip(rs.PREVIOUS_FIELDS, (8.0, 320.0, 0.9, None, False), strict=True))
    start = {"known": True, "volume_m3": 4.0, "outlet_temperature_C": 330.0, "conversion": 0.5}

    def held(changed: str | None = None) -> str | None:
        previous = {key: (other if key == changed else kept)[key] for key in rs.PREVIOUS_FIELDS}
        return rs._held(previous, start, 300.0, limit(340.0), 1.0, 0.999)

    assert held() == "conversion_levelling_off"
    assert [held(key) for key in rs.PREVIOUS_FIELDS] == [None] * len(rs.PREVIOUS_FIELDS)


def test_the_caller_keys_are_the_keys_of_mode_closed_loop_that_the_builder_never_gives() -> None:
    assert rs.CALLER_KEYS == ("volume_reference_m3", "loop_guard", "move_ceiling_doublings", "previous")
    assert rs.CALLER_KEYS == (rs.REFERENCE_KEY, rs.GUARD_KEY, rs.CEILING_KEY, rs.PREVIOUS_KEY)
    assert set(rs.CALLER_KEYS) == set(rs.CLOSED_LOOP_KEYS) - {"trial_budget"}
    assert not set(rs.CALLER_KEYS) & set(rs.PARAM_KEYS)


def test_a_guard_on_a_loop_that_stays_whole_changes_no_trial_and_adds_its_fields() -> None:
    _b0, off, n_off = _closed_from(_GuardClimb, V0)
    _b1, on, n_on = _closed_from(_GuardClimb, V0, params={rs.GUARD_KEY: True}, block_class=_LoopBlock)
    _b2, unguarded, n_un = _closed_from(_GuardClimb, V0, params={rs.GUARD_KEY: False}, block_class=_FallsAbove)
    assert n_off == n_on == n_un == 5 and unguarded["result"] == off["result"] and "loop" not in off["result"]
    [bed_off], [bed] = off["result"]["beds"], on["result"]["beds"]
    assert not set(rs.GUARD_FIELDS) & set(bed_off) and not any("loop_whole" in t for t in bed_off["trials"])
    assert [_k(t["volume_m3"]) for t in bed["trials"]] == pytest.approx([0.0, 0.125, 0.375, 0.875, 1.875, 2.25])
    assert [{k: v for k, v in t.items() if k != "loop_whole"} for t in bed["trials"]] == bed_off["trials"]
    assert [t.get("loop_whole") for t in bed["trials"]] == [None, True, True, True, True, True]
    assert bed["search_end"] == "in_band" and bed["met"] and on["result"]["settled"]
    assert {key: bed[key] for key in rs.GUARD_FIELDS} == dict.fromkeys(rs.GUARD_FIELDS)
    assert on["result"]["loop"] == {"guard": True, "end": "whole", "falls": 0, "falls_max": 1, "write_backs": 0,
                                    "halvings_max": 6, "ceiling_floor_doublings": 2.0**-6,
                                    "at_end": on["result"]["loop"]["at_end"]}
    assert on["result"]["loop"]["at_end"]["members"] == {"Rec-A": True}


def test_a_guarded_bed_whose_move_fells_the_loop_is_written_back_and_bound() -> None:
    _built, record, releases = _closed_from(_GuardClimb, V0, params={rs.GUARD_KEY: True}, block_class=_FallsAbove)
    result = record["result"]
    [bed] = result["beds"]
    assert bed["search_end"] == rs.LOOP_BOUND and not bed["met"] and not bed["sizing_met"]
    assert bed["short_of_band"] is None and not record["ok"]
    assert [_k(t["volume_m3"]) for t in bed["trials"]] == pytest.approx([0.0, 0.125, 0.375, 0.875, 0.375, 0.375])
    assert [t.get("loop_whole") for t in bed["trials"]] == [None, True, True, False, True, None]
    assert [t["pass"] for t in bed["trials"]] == [1, 1, 1, 1, 1, 2] and releases == 4
    fell = bed["fell_at"]
    assert (fell["pass"], fell["trial"], fell["search_end"]) == (1, 3, None)
    assert fell["move_doublings"] == pytest.approx(0.5)
    assert fell["length_m"] == pytest.approx(bed["trials"][3]["length_m"])
    assert bed["restored"] is True and bed["last_whole_length_m"] == pytest.approx(bed["trials"][2]["length_m"])
    assert bed["move_ceiling_doublings"] == pytest.approx(0.25)
    assert bed["loop_reads"]["fell"]["members"] == {"Rec-A": False}
    assert bed["loop_reads"]["after_write_back"]["members"] == {"Rec-A": True}
    assert [p["off"] for p in result["passes"]] == [["Bed-A"], ["Bed-A"]]
    assert [p["beds"][0]["search_end"] for p in result["passes"]] == [rs.LOOP_BOUND, rs.LOOP_BOUND]
    assert result["passes_end"] == "no_bed_moved" and not result["settled"] and not result["met"]
    assert result["loop"] == {"guard": True, "end": "whole", "falls": 1, "falls_max": 1, "write_backs": 1,
                              "halvings_max": 6, "ceiling_floor_doublings": 2.0**-6,
                              "at_end": bed["loop_reads"]["after_write_back"]}


def test_a_guarded_bed_whose_write_back_leaves_the_loop_fallen_ends_the_call_with_no_more_writes() -> None:
    _built, record, releases = _closed_from(_GuardClimb, V0, params={rs.GUARD_KEY: True}, block_class=_FallsAndStays)
    result = record["result"]
    [bed] = result["beds"]
    assert bed["search_end"] == rs.LOOP_FELL and bed["restored"] is False and not bed["met"] and not bed["sizing_met"]
    assert releases == 4 and len(result["passes"]) == 1 and result["passes_end"] == rs.LOOP_FELL
    assert [_k(t["volume_m3"]) for t in bed["trials"]] == pytest.approx([0.0, 0.125, 0.375, 0.875, 0.375])
    assert [t.get("loop_whole") for t in bed["trials"]] == [None, True, True, False, False]
    assert result["loop"]["end"] == rs.LOOP_FELL and result["loop"]["falls"] == 1 and not result["met"]
    assert result["loop"]["at_end"]["members"] == {"Rec-A": False}
    assert result["passes"][0]["off"] == ["Bed-A"] and not result["settled"] and record["error"] is None


def test_a_guard_on_a_block_whose_reads_name_no_member_fells_the_loop_at_the_first_trial() -> None:
    _built, record, releases = _closed_from(_GuardClimb, V0, params={rs.GUARD_KEY: True}, block_class=_EmptyLoop)
    result = record["result"]
    [bed] = result["beds"]
    assert bed["search_end"] == rs.LOOP_FELL and bed["restored"] is False and not bed["met"] and releases == 2
    assert [_k(t["volume_m3"]) for t in bed["trials"]] == pytest.approx([0.0, 0.125, 0.0], abs=1e-9)
    assert [t.get("loop_whole") for t in bed["trials"]] == [None, False, False]
    assert result["passes_end"] == rs.LOOP_FELL and len(result["passes"]) == 1 and record["error"] is None
    assert result["loop"]["falls"] == 1 and result["loop"]["at_end"]["members"] == {} and not result["met"]


def test_a_guarded_write_of_the_kept_length_that_fells_the_loop_is_written_back_and_bound() -> None:
    _built, record, releases = _closed_from(_Falling, V0, params={rs.GUARD_KEY: True}, block_class=_FallsOnce)
    result = record["result"]
    [bed] = result["beds"]
    assert bed["search_end"] == rs.LOOP_BOUND and not bed["met"] and bed["restored"] is True
    ladder = [0.0, 0.125, 0.375, 0.875, 1.875, 2.875, 0.0, 2.875, 2.875]
    assert [_k(t["volume_m3"]) for t in bed["trials"]] == pytest.approx(ladder, abs=1e-9)
    assert [t.get("loop_whole") for t in bed["trials"]] == [None, True, True, True, True, True, False, True, None]
    fell = bed["fell_at"]
    assert (fell["pass"], fell["trial"], fell["search_end"]) == (1, 6, "two_steps_no_closer")
    assert fell["move_doublings"] == pytest.approx(2.875) and bed["move_ceiling_doublings"] == 0.5
    assert releases == 7 and result["passes_end"] == "no_bed_moved" and len(result["passes"]) == 2


def test_the_length_whose_write_fell_is_never_the_length_written_back() -> None:
    falls = type("_FallsOnTheKeptWrite", (_FallsOnce,), {"fall_on": 5})
    _built, record, _n = _closed_from(_LightOff, V0, params={rs.GUARD_KEY: True, "trial_budget": 3}, block_class=falls)
    [bed] = record["result"]["beds"]
    first = [t for t in bed["trials"] if t["pass"] == 1]
    start = first[0]["length_m"]
    assert [_k(t["volume_m3"]) for t in first] == pytest.approx([0.0, 0.125, 0.375, 0.5625, 0.375, 0.125], abs=1e-9)
    fell = bed["fell_at"]
    assert fell["search_end"] == "trial_budget_used" and fell["length_m"] == pytest.approx(start * 2 ** 0.375)
    assert [t.get("loop_whole") for t in first] == [None, True, True, True, False, True] and fell["trial"] == 4
    assert bed["last_whole_length_m"] == pytest.approx(start * 2 ** 0.125)
    assert bed["last_whole_length_m"] != pytest.approx(fell["length_m"])
    assert bed["search_end"] == rs.LOOP_BOUND and bed["restored"] is True


_QUARTER = {rs.GUARD_KEY: True, rs.CEILING_KEY: {"Bed-A": 0.25}}
_WALK_LADDER = [0.0] + [0.125 + 0.25 * n for n in range(9)] + [2.125 * (9 - n) / 9 for n in range(1, 10)]


def test_under_a_ceiling_the_bed_walks_to_its_kept_length_in_equal_steps_of_at_most_the_ceiling() -> None:
    _built, record, releases = _closed_from(_Falling, V0, params=_QUARTER, block_class=_LoopBlock)
    result = record["result"]
    [bed] = result["beds"]
    first = [t for t in bed["trials"] if t["pass"] == 1]
    assert [_k(t["volume_m3"]) for t in first] == pytest.approx(_WALK_LADDER, abs=1e-9)
    assert [t.get("walk_step") for t in first] == [None] * 10 + list(range(1, 10))
    assert all(abs(_k(b["volume_m3"]) - _k(a["volume_m3"])) <= 0.25 + 1e-9 for a, b in zip(first, first[1:]))
    assert all(t.get("loop_whole") is True for t in first[1:]) and first[-1]["length_m"] == first[0]["length_m"]
    sized = result["passes"][0]["beds"][0]
    assert sized["search_end"] == "two_steps_no_closer" and sized["trial_count"] == 19
    assert sized["walk"] == {"kept_length_m": first[0]["length_m"], "steps": 9, "reached": True}
    assert bed["walk"] == sized["walk"] and len(result["passes"]) == 1 and releases == 18
    _b2, plain, _n = _closed_from(_Falling, V0, params={rs.GUARD_KEY: True}, block_class=_LoopBlock)
    [one] = plain["result"]["beds"]
    assert "walk" not in one and not any("walk_step" in t for t in one["trials"])
    assert [_k(t["volume_m3"]) for t in one["trials"] if t["pass"] == 1][-2:] == pytest.approx([2.875, 0.0], abs=1e-9)


def test_with_the_ceiling_given_alone_the_walk_makes_the_same_steps_and_no_row_reads_the_loop() -> None:
    _built, record, releases = _closed_from(_Falling, V0, params={rs.CEILING_KEY: {"Bed-A": 0.25}},
                                            block_class=_LoopBlock)
    result = record["result"]
    [bed] = result["beds"]
    first = [t for t in bed["trials"] if t["pass"] == 1]
    assert [_k(t["volume_m3"]) for t in first] == pytest.approx(_WALK_LADDER, abs=1e-9)
    assert [t.get("walk_step") for t in first] == [None] * 10 + list(range(1, 10))
    assert first[-1]["length_m"] == first[0]["length_m"] and not any("loop_whole" in t for t in bed["trials"])
    assert not any(key in bed for key in rs.GUARD_FIELDS) and "loop" not in result
    sized = result["passes"][0]["beds"][0]
    assert sized["walk"] == {"kept_length_m": first[0]["length_m"], "steps": 9, "reached": True}
    assert len(result["passes"]) == 1 and result["passes_end"] == "no_bed_moved" and releases == 18


class _LateJump(_Shaped):
    def shape(self, V):
        k = _k(V)
        return 0.5, 90.0 + 2.0 * k + (20.0 if k >= 0.45 else 0.0)


def test_under_a_ceiling_a_kept_length_one_ceiling_away_is_written_in_one_release_with_no_walk() -> None:
    _built, record, _releases = _closed_from(_LateJump, V0, params={**_QUARTER, "trial_budget": 3},
                                             block_class=_LoopBlock)
    result = record["result"]
    [bed] = result["beds"]
    first = [t for t in bed["trials"] if t["pass"] == 1]
    assert [_k(t["volume_m3"]) for t in first] == pytest.approx([0.0, 0.125, 0.375, 0.625, 0.375], abs=1e-9)
    assert [t["outlet_temperature_C"] for t in first[2:]] == pytest.approx([390.75, 411.25, 390.75])
    assert math.log2(first[3]["length_m"] / first[4]["length_m"]) == pytest.approx(0.25, abs=1e-12)
    assert not any("walk_step" in t for t in bed["trials"])
    [sized] = result["passes"][0]["beds"]
    assert (sized["search_end"], sized["trial_count"], sized["walk"]) == ("trial_budget_used", 5, None)
    assert result["passes"][0]["releases"] == 4


def test_a_step_of_the_walk_that_fells_the_loop_is_a_fall_written_back_inside_the_limit() -> None:
    falls = type("_FallsOnTheWalksThirdStep", (_FallsOnce,), {"fall_on": 13})
    _built, record, releases = _closed_from(_Falling, V0, params=_QUARTER, block_class=falls)
    result = record["result"]
    [bed] = result["beds"]
    first = [t for t in bed["trials"] if t["pass"] == 1]
    assert [_k(t["volume_m3"]) for t in first] == pytest.approx(_WALK_LADDER[:13] + [_WALK_LADDER[11]], abs=1e-9)
    assert [t.get("walk_step") for t in first] == [None] * 10 + [1, 2, 3, None]
    assert [t.get("loop_whole") for t in first][10:] == [True, True, False, True]
    assert bed["search_end"] == rs.LOOP_BOUND and bed["restored"] is True and not bed["met"]
    assert bed["last_whole_length_m"] == pytest.approx(first[11]["length_m"])
    fell = bed["fell_at"]
    assert (fell["pass"], fell["trial"], fell["search_end"]) == (1, 12, "two_steps_no_closer")
    assert fell["move_doublings"] == pytest.approx(2.125 / 9)
    assert bed["move_ceiling_doublings"] == pytest.approx(2.125 / 18)
    assert result["passes"][0]["beds"][0]["walk"] == {"kept_length_m": first[0]["length_m"], "steps": 3,
                                                      "reached": False}
    assert bed["walk"] == result["passes"][0]["beds"][0]["walk"]
    assert releases == 13 and result["passes_end"] == "no_bed_moved" and len(result["passes"]) == 2


class _RisesThenFlat(_Shaped):
    def shape(self, V):
        return 0.5, 80.0 + (10.0 / 1.5) * min(max(_k(V), 0.0), 1.5)


def test_a_walk_under_a_ceiling_of_an_eighth_reaches_the_kept_length_past_the_trial_budget() -> None:
    params = {rs.GUARD_KEY: True, rs.CEILING_KEY: {"Bed-A": 0.125}}
    _built, record, releases = _closed_from(_RisesThenFlat, V0, params=params, block_class=_LoopBlock)
    [bed] = record["result"]["beds"]
    first = record["result"]["passes"][0]["beds"][0]
    assert first["trial_budget"] == 45 and releases > first["trial_budget"]
    start = bed["trials"][0]["length_m"]
    kept = first["walk"]["kept_length_m"]
    assert math.log2(kept / start) == pytest.approx(1.375)
    assert first["walk"] == {"kept_length_m": kept, "steps": 21, "reached": True}
    walk = [t for t in bed["trials"] if t["pass"] == 1 and t.get("walk_step")]
    assert [t["walk_step"] for t in walk] == list(range(1, 22)) and walk[-1]["length_m"] == kept
    assert _k(walk[0]["volume_m3"]) == pytest.approx(3.875) and first["trial_count"] == 33 + 21
    assert _k(first["volume_m3"]) == pytest.approx(1.375)
    assert first["met"] and first["short_of_band"] == "exit_no_closer"
    assert record["result"]["passes_end"] == "settled" and len(record["result"]["passes"]) == 1 and releases == 53
    assert bed["met"] and _k(bed["volume_m3"]) == pytest.approx(1.375)
    _built, plain, releases = _closed_from(_RisesThenFlat, V0, params={rs.GUARD_KEY: True}, block_class=_LoopBlock)
    [one] = plain["result"]["beds"]
    assert one["met"] and one["short_of_band"] == "exit_no_closer" and _k(one["volume_m3"]) == pytest.approx(1.875)
    assert plain["result"]["passes_end"] == "settled" and releases == 7


def test_the_steps_of_the_walk_lie_outside_the_trial_budget() -> None:
    params = {**_QUARTER, "trial_budget": 12}
    _built, record, releases = _closed_from(_Falling, V0, params=params, block_class=_LoopBlock)
    result = record["result"]
    sized = result["passes"][0]["beds"][0]
    assert sized["trial_budget"] == 12 and sized["trial_count"] - 1 > sized["trial_budget"]
    first = [t for t in result["beds"][0]["trials"] if t["pass"] == 1]
    assert [_k(t["volume_m3"]) for t in first] == pytest.approx(_WALK_LADDER, abs=1e-9)
    assert [t.get("walk_step") for t in first] == [None] * 10 + list(range(1, 10))
    assert sized["search_end"] == "two_steps_no_closer" and sized["trial_count"] == 19
    assert sized["walk"] == {"kept_length_m": first[0]["length_m"], "steps": 9, "reached": True}
    assert _k(sized["volume_m3"]) == pytest.approx(0.0, abs=1e-9) and first[-1]["length_m"] == first[0]["length_m"]
    assert len(result["passes"]) == 1 and releases == 18 and result["passes_end"] == "no_bed_moved"
    assert not result["met"] and not result["beds"][0]["met"]


class _ReadsUnknownOn(_FallsOnce):
    fall_on, unknown_on = 0, 0

    def release(self):
        out = super().release()
        if self.armed and self.armed_releases == self.unknown_on:
            self.hysys.step_case.Flowsheet.MaterialStreams.items[ONE_BED[0][2]].clear()
        return out


class _FallsThenJumps(_Shaped):
    def shape(self, V):
        k = _k(V)
        return 0.5, 110.0 if k >= 0.55 else 95.0 - 2.0 * k


def test_a_step_of_the_walk_that_reads_unknown_with_the_loop_whole_lets_the_walk_go_on() -> None:
    unknown = type("_ReadsUnknownOnTheWalksSecondStep", (_ReadsUnknownOn,), {"unknown_on": 12})
    _built, record, releases = _closed_from(_Falling, V0, params=_QUARTER, block_class=unknown)
    result = record["result"]
    sized = result["passes"][0]["beds"][0]
    first = [t for t in result["beds"][0]["trials"] if t["pass"] == 1]
    assert [_k(t["volume_m3"]) for t in first] == pytest.approx(_WALK_LADDER, abs=1e-9)
    assert first[11]["walk_step"] == 2 and first[11]["known"] is False and first[11]["loop_whole"] is True
    assert [t["known"] for t in first].count(False) == 1
    assert sized["walk"] == {"kept_length_m": first[0]["length_m"], "steps": 9, "reached": True}
    assert first[-1]["length_m"] == first[0]["length_m"] and sized["search_end"] == "two_steps_no_closer"
    assert len(result["passes"]) == 1 and releases == 18 and result["passes_end"] == "no_bed_moved"


def test_with_the_guard_a_pass_makes_at_most_the_trial_budget_plus_three_releases_per_bed() -> None:
    block = type("_UnknownThenFallsOnTheKeptWrite", (_ReadsUnknownOn,), {"unknown_on": 5, "fall_on": 7})
    params = {rs.GUARD_KEY: True, "trial_budget": 4}
    _built, record, releases = _closed_from(_FallsThenJumps, V0, params=params, block_class=block)
    result = record["result"]
    sized = result["passes"][0]["beds"][0]
    first = [t for t in result["beds"][0]["trials"] if t["pass"] == 1]
    illinois = (2**0.375 * 11.0 + 2**0.875 * 4.75) / 15.75
    halfway = math.log2((2**0.375 + illinois) / 2.0)
    ladder = [0.0, 0.125, 0.375, 0.875, math.log2(illinois), halfway, 0.0, halfway]
    assert [_k(t["volume_m3"]) for t in first] == pytest.approx(ladder, abs=1e-9)
    assert [t["known"] for t in first] == [True] * 4 + [False] + [True] * 3
    assert [t.get("loop_whole") for t in first] == [None] + [True] * 5 + [False, True]
    fell = result["beds"][0]["fell_at"]
    assert (fell["trial"], fell["search_end"]) == (6, "trial_budget_used") and sized["search_end"] == rs.LOOP_BOUND
    assert sized["trial_budget"] == 4 and result["passes"][0]["releases"] == 4 + 3 and releases == 7


def test_under_a_ceiling_a_pass_makes_at_most_twice_the_trial_budget_plus_one_releases_per_bed() -> None:
    falls = type("_FallsOnTheWalksLastStep", (_FallsOnce,), {"fall_on": 19})
    _built, record, releases = _closed_from(_Falling, V0, params={**_QUARTER, "trial_budget": 9}, block_class=falls)
    result = record["result"]
    sized = result["passes"][0]["beds"][0]
    first = [t for t in result["beds"][0]["trials"] if t["pass"] == 1]
    assert [_k(t["volume_m3"]) for t in first] == pytest.approx(_WALK_LADDER + [_WALK_LADDER[-2]], abs=1e-9)
    assert sized["walk"] == {"kept_length_m": first[0]["length_m"], "steps": 9, "reached": False}
    assert sized["search_end"] == rs.LOOP_BOUND and result["beds"][0]["fell_at"]["trial"] == 18
    assert sized["trial_budget"] == 9 and result["passes"][0]["releases"] == 2 * 9 + 1 and releases == 19
    block = type("_UnknownThenFallsOnTheWalk", (_ReadsUnknownOn,), {"unknown_on": 7, "fall_on": 13})
    params = {rs.GUARD_KEY: True, rs.CEILING_KEY: {"Bed-A": 0.125}, "trial_budget": 6}
    _built, record, releases = _closed_from(_FallsThenJumps, V0, params=params, block_class=block)
    result = record["result"]
    sized = result["passes"][0]["beds"][0]
    first = [t for t in result["beds"][0]["trials"] if t["pass"] == 1]
    illinois = (2**0.5 * 11.0 + 2**0.625 * 5.0) / 16.0
    halfway = math.log2((2**0.5 + illinois) / 2.0)
    walk = [halfway * (5 - n) / 5 for n in range(1, 6)]
    ladder = [0.0, 0.125, 0.25, 0.375, 0.5, 0.625, math.log2(illinois), halfway] + walk + [walk[-2]]
    assert [_k(t["volume_m3"]) for t in first] == pytest.approx(ladder, abs=1e-9)
    assert [t.get("walk_step") for t in first] == [None] * 8 + [1, 2, 3, 4, 5, None] and not first[6]["known"]
    assert sized["walk"] == {"kept_length_m": first[0]["length_m"], "steps": 5, "reached": False}
    assert sized["trial_budget"] == 6 and result["passes"][0]["releases"] == 2 * 6 + 1 and releases == 13


class _FallsFrom(_LoopBlock):
    fall_on = 8

    def __init__(self, hysys) -> None:
        super().__init__(hysys)
        self.armed_releases = 0

    def release(self):
        out = super().release()
        if self.armed:
            self.armed_releases += 1
            if self.armed_releases >= self.fall_on:
                self.last["members"] = {"Rec-A": False}
        return out


def test_once_the_loop_fell_no_bed_carries_a_short_of_band_and_a_bed_sized_before_keeps_its_end() -> None:
    result, releases = _beside(_UsedUp, _FallsFrom, (4.0, 4.0), 0.02, params={rs.GUARD_KEY: True})
    first, second = result["beds"]
    assert first["search_end"] == "two_steps_no_closer" and second["search_end"] == rs.LOOP_FELL
    assert first["short_of_band"] is None and second["short_of_band"] is None
    assert not first["met"] and not second["met"] and not result["met"]
    assert [(s["met"], s["short_of_band"]) for s in result["passes"][0]["beds"]] == [(False, None)] * 2
    assert releases == 8 and len(result["passes"]) == 1 and result["passes_end"] == rs.LOOP_FELL
    assert result["loop"]["falls"] == 1 and result["loop"]["end"] == rs.LOOP_FELL


def test_two_beds_a_fall_that_stays_ends_the_pass_and_the_second_bed_is_read_with_no_write() -> None:
    falls = type("_FallsFromTheSecondTrial", (_FallsFrom,), {"fall_on": 3})
    result, releases = _beside(_UsedUp, falls, (4.0, 4.0), 0.02, params={rs.GUARD_KEY: True})
    [one] = result["passes"]
    assert [s["search_end"] for s in one["beds"]] == [rs.LOOP_FELL] * 2
    assert [s["trial_count"] for s in one["beds"]] == [4, 1] and one["off"] == ["Bed-A", "Bed-B"]
    first, second = result["beds"]
    assert [math.log2(t["volume_m3"] / 4.0) for t in first["trials"]] == pytest.approx(
        [0.0, 0.125, 0.375, 0.125], abs=1e-9)
    assert [t.get("loop_whole") for t in first["trials"]] == [None, True, False, False]
    assert first["restored"] is False and first["last_whole_length_m"] == pytest.approx(first["trials"][1]["length_m"])
    assert [t.get("loop_whole") for t in second["trials"]] == [None] and second["volume_m3"] == pytest.approx(4.0)
    assert releases == 3 and result["passes_end"] == rs.LOOP_FELL and result["loop"]["end"] == rs.LOOP_FELL
    assert not first["met"] and not second["met"] and not any(s["met"] for s in one["beds"])


class _FallsOnEach(_LoopBlock):
    fall_on = (3, 6)

    def __init__(self, hysys) -> None:
        super().__init__(hysys)
        self.armed_releases = 0

    def release(self):
        out = super().release()
        if self.armed:
            self.armed_releases += 1
            if self.armed_releases in self.fall_on:
                self.last["members"] = {"Rec-A": False}
        return out


def test_two_beds_that_both_fall_in_the_first_pass_end_the_passes_after_a_second_with_no_release() -> None:
    result, releases = _beside(_UsedUp, _FallsOnEach, (4.0, 4.0), 0.02, params={rs.GUARD_KEY: True})
    assert [[s["search_end"] for s in p["beds"]] for p in result["passes"]] == [[rs.LOOP_BOUND] * 2] * 2
    assert [[s["trial_count"] for s in p["beds"]] for p in result["passes"]] == [[4, 4], [1, 1]]
    assert [p["releases"] for p in result["passes"]] == [6, 0] and releases == 6
    for bed in result["beds"]:
        assert [math.log2(t["volume_m3"] / 4.0) for t in bed["trials"]] == pytest.approx(
            [0.0, 0.125, 0.375, 0.125, 0.125], abs=1e-9)
        assert [t.get("loop_whole") for t in bed["trials"]] == [None, True, False, True, None]
        assert bed["restored"] is True and not bed["met"] and bed["fell_at"]["trial"] == 2
        assert bed["last_whole_length_m"] == pytest.approx(bed["trials"][1]["length_m"])
        assert bed["move_ceiling_doublings"] == pytest.approx(0.125)
    assert result["passes_end"] == "no_bed_moved" and not result["settled"]
    assert (result["loop"]["falls"], result["loop"]["write_backs"], result["loop"]["end"]) == (2, 2, "whole")


def test_a_fall_under_a_given_ceiling_leaves_half_of_it_and_a_fall_at_the_floor_leaves_the_floor() -> None:
    quarter = {rs.GUARD_KEY: True, rs.CEILING_KEY: {"Bed-A": 0.25}}
    _built, record, releases = _closed_from(_GuardClimb, V0, params=quarter, block_class=_FallsAbove)
    [bed] = record["result"]["beds"]
    assert [_k(t["volume_m3"]) for t in bed["trials"]] == pytest.approx([0.0, 0.125, 0.375, 0.625, 0.375, 0.375])
    assert bed["search_end"] == rs.LOOP_BOUND and bed["fell_at"]["trial"] == 3 and releases == 4
    assert bed["fell_at"]["move_doublings"] == pytest.approx(0.25)
    assert bed["move_ceiling_doublings"] == pytest.approx(0.125)
    floor = 2.0**-6
    falls = type("_FallsOnTheFirstTrial", (_FallsOnce,), {"fall_on": 2})
    at_floor = {rs.GUARD_KEY: True, rs.CEILING_KEY: {"Bed-A": floor}}
    _built, record, releases = _closed_from(_GuardClimb, V0, params=at_floor, block_class=falls)
    [bed] = record["result"]["beds"]
    assert [_k(t["volume_m3"]) for t in bed["trials"]] == pytest.approx([0.0, floor, 0.0], abs=1e-12)
    assert bed["search_end"] == rs.LOOP_BOUND and bed["fell_at"]["trial"] == 1 and bed["restored"] is True
    assert bed["fell_at"]["move_doublings"] == pytest.approx(floor)
    assert bed["move_ceiling_doublings"] == pytest.approx(floor)
    assert releases == 2 and record["result"]["passes_end"] == "no_bed_moved" and len(record["result"]["passes"]) == 1


def test_a_guarded_bed_past_its_limit_whose_first_step_fells_the_loop_is_written_back_to_its_start() -> None:
    falls = type("_FallsOnTheFirstTrial", (_FallsOnce,), {"fall_on": 2})
    _built, record, releases = _closed_from(_PastBand, V0, params={rs.GUARD_KEY: True}, block_class=falls)
    result = record["result"]
    [bed] = result["beds"]
    start = bed["trials"][0]
    assert [_k(t["volume_m3"]) for t in bed["trials"]] == pytest.approx([0.0, -0.125, 0.0], abs=1e-12)
    assert [t.get("loop_whole") for t in bed["trials"]] == [None, False, True]
    assert [t["outlet_temperature_C"] for t in bed["trials"]] == pytest.approx([410.0, 407.75, 410.0])
    assert bed["search_end"] == rs.LOOP_BOUND and bed["restored"] is True and not bed["met"]
    assert bed["last_whole_length_m"] == pytest.approx(start["length_m"])
    assert bed["fell_at"]["trial"] == 1 and bed["fell_at"]["move_doublings"] == pytest.approx(0.125)
    assert bed["move_ceiling_doublings"] == pytest.approx(0.0625)
    assert releases == 2 and result["passes_end"] == "no_bed_moved" and len(result["passes"]) == 1
    unknown = type("_UnknownThenFalls", (_ReadsUnknownOn,), {"unknown_on": 2, "fall_on": 3})
    _built, record, releases = _closed_from(_PastBand, V0, params={rs.GUARD_KEY: True}, block_class=unknown)
    [bed] = record["result"]["beds"]
    trials = bed["trials"]
    assert [t["known"] for t in trials] == [True, False, True, True]
    assert [t.get("loop_whole") for t in trials] == [None, True, False, True]
    assert [_k(t["volume_m3"]) for t in trials] == pytest.approx(
        [0.0, -0.125, math.log2((1.0 + 2.0**-0.125) / 2.0), 0.0], abs=1e-12)
    assert bed["search_end"] == rs.LOOP_BOUND and bed["restored"] is True and bed["fell_at"]["trial"] == 2
    assert bed["last_whole_length_m"] == pytest.approx(trials[0]["length_m"])
    assert bed["last_whole_length_m"] != pytest.approx(trials[1]["length_m"]) and releases == 3


def test_a_loop_not_whole_at_the_calls_start_ends_the_call_loop_fell_after_two_releases() -> None:
    falls = type("_FallenFromTheStart", (_FallsFrom,), {"fall_on": 1})
    result, releases = _beside(_UsedUp, falls, (4.0, 4.0), 0.02, params={rs.GUARD_KEY: True})
    [one] = result["passes"]
    assert [s["search_end"] for s in one["beds"]] == [rs.LOOP_FELL] * 2
    assert [s["trial_count"] for s in one["beds"]] == [3, 1]
    first = result["beds"][0]
    assert [t.get("loop_whole") for t in first["trials"]] == [None, False, False]
    assert first["volume_m3"] == pytest.approx(4.0) and first["restored"] is False and first["fell_at"]["trial"] == 1
    assert releases == 2 and result["passes_end"] == rs.LOOP_FELL and not result["met"]


def test_a_held_bed_whose_exit_moves_after_its_hold_counts_as_unsearched_and_gets_another_pass() -> None:
    first, _releases = _beside(_UsedUp, _LoopBlock, (4.0, 4.0), 0.02)
    then = {key: first["beds"][0][key] for key in ("volume_m3", "outlet_temperature_C", "conversion", "short_of_band")}
    held = {rs.PREVIOUS_KEY: {"Bed-A": then}}
    result, releases = _beside(_UsedUp, _LoopBlock, (4.0, 4.0), 0.02, params=held, heat_from=(1, -6.0))
    assert [[s["search_end"] for s in p["beds"]] for p in result["passes"]] == [
        [rs.HELD_SHORT, "two_steps_no_closer"], ["two_steps_no_closer", "two_steps_no_closer"]]
    assert [p["off"] for p in result["passes"]] == [["Bed-A"], []]
    assert result["passes"][0]["beds"][0]["outlet_temperature_C"] == pytest.approx(310.0)
    after = [a["outlet_temperature_C"] for p in result["passes"] for a in p["after"]]
    assert after == pytest.approx([304.0, 285.0] * 2)
    assert result["passes_end"] == "settled" and result["settled"] and releases == 18
    still, releases = _beside(_UsedUp, _LoopBlock, (4.0, 4.0), 0.02, params=held)
    assert [s["search_end"] for s in still["passes"][0]["beds"]] == [rs.HELD_SHORT, "two_steps_no_closer"]
    assert still["passes_end"] == "settled" and len(still["passes"]) == 1 and releases == 6


class _MisreadsAfterAFall(_FallsAbove):
    def __init__(self, hysys) -> None:
        super().__init__(hysys)
        self.after_put = False

    def call(self, label, fn, record):
        out = super().call(label, fn, record)
        if label == "pfr.TubeLengthValue.get" and self.after_put and self.fallen:
            out *= 1.01
        self.after_put = record.get("access") == "put"
        return out


def test_a_write_back_that_does_not_read_back_stops_the_call_and_says_the_case_changed() -> None:
    _built, record, releases = _closed_from(_GuardClimb, V0, params={rs.GUARD_KEY: True},
                                            block_class=_MisreadsAfterAFall, stops=True)
    error = record["error"]
    assert error["class"] == "stop" and error["problems"][0].startswith("Bed-A.TubeLengthValue: read back")
    assert error["case_changed"] is True and error["fatal"] is False and error["undo"] == {"released": True}
    assert record["result"] is None and not record["ok"] and releases == 4
    trials = error["progress"]["trials"]
    assert [_k(t["volume_m3"]) for t in trials] == pytest.approx([0.0, 0.125, 0.375, 0.875])
    assert [t.get("loop_whole") for t in trials] == [None, True, True, False]


def test_a_guarded_call_on_a_block_that_gives_no_reads_of_the_loop_stops_before_any_write() -> None:
    hysys = _GuardClimb(order=h.ORDER, base="Comp-A", product="Comp-C", beds=ONE_BED,
                        feed=(ONE_BED[0][1], 300.0, 900.0, {"Comp-A": 0.02, "Comp-B": 0.05}))
    block = h.FakeBlock(hysys)
    built = rs.run(block, h.d0_record(ONE_BED), [h.reaction()], _given(V0, trial_budget=3), limits=(limit(400.0),))
    assert built["error"] is None, built["error"]
    releases, entries = hysys.step_releases, len(block.log)
    record = rs.run(block, h.d0_record(ONE_BED), [h.reaction()], {rs.GUARD_KEY: True}, limits=(limit(400.0),),
                    mode="closed_loop")
    error = record["error"]
    assert error["class"] == "stop" and any(p.startswith(rs.GUARD_KEY) for p in error["problems"])
    assert error["case_changed"] is False and record["result"] is None
    assert hysys.step_releases == releases and len(block.log) == entries


@pytest.mark.parametrize(("params", "block_class"), [
    ({rs.GUARD_KEY: True, rs.CEILING_KEY: {"Bed-A": 0.25}}, _LoopBlock),
    ({rs.CEILING_KEY: {"Bed-A": 0.25}}, None),
])
def test_a_move_ceiling_given_for_a_bed_clips_each_step_of_its_search_with_or_without_the_guard(
        params, block_class) -> None:
    _built, record, releases = _closed_from(_GuardClimb, V0, params=params, block_class=block_class)
    [bed] = record["result"]["beds"]
    assert bed["search_end"] == "in_band" and bed["met"] and releases == 9
    ladder = [0.0, 0.125] + [0.125 + 0.25 * i for i in range(1, 9)]
    assert [_k(t["volume_m3"]) for t in bed["trials"]] == pytest.approx(ladder, abs=1e-9)
    if rs.GUARD_KEY in params:
        assert bed["move_ceiling_doublings"] == 0.25 and bed["fell_at"] is None
    else:
        assert not set(rs.GUARD_FIELDS) & set(bed) and "loop" not in record["result"]


def test_the_move_ceiling_clips_the_reach_and_the_secant_step_of_the_search() -> None:
    tried = []

    def trial(x):
        tried.append(x)
        return -9.0 + 4.0 * math.log2(x)

    assert rs._search(trial, 1.0, -9.0, 1.0, 6, first_step=0.125, ceiling=0.25) == "trial_budget_used"
    assert [math.log2(x) for x in tried] == pytest.approx([0.125, 0.375, 0.625, 0.875, 1.125, 1.375])
    tried.clear()
    assert rs._search(trial, 1.0, -9.0, 1.0, 6, first_step=0.125) == "in_band"
    assert [math.log2(x) for x in tried] == pytest.approx([0.125, 0.375, 0.875, 1.875, 2.25])


def test_under_a_ceiling_below_a_doubling_n6_counts_each_full_doubling_moved() -> None:
    tried = []

    def flat(x):
        tried.append(x)
        return -9.0

    assert rs._search(flat, 1.0, -9.0, 1.0, 45, first_step=0.125, ceiling=0.5) == "two_steps_no_closer"
    assert [math.log2(x) for x in tried] == pytest.approx([0.125, 0.375, 0.875, 1.375, 1.875, 2.375])
    tried.clear()

    def climb(x):
        tried.append(x)
        return -9.0 + 2.0 * math.log2(x)

    assert rs._search(climb, 1.0, -9.0, 1.0, 45, first_step=0.125, ceiling=0.25) == "in_band"
    assert len(tried) == 17 and math.log2(tried[-1]) == pytest.approx(4.125)


PREVIOUS = {"volume_m3": V0, "outlet_temperature_C": 396.0, "conversion": 0.5, "short_of_band": "exit_no_closer"}


@pytest.mark.parametrize(("then", "held"), [
    (PREVIOUS, True),
    ({**PREVIOUS, "met": True}, True),
    ({**PREVIOUS, "outlet_temperature_C": 394.5}, False),
    ({**PREVIOUS, "conversion": 0.6}, False),
    ({**PREVIOUS, "short_of_band": rs.USED_UP}, False),
    ({**PREVIOUS, "volume_m3": V0 * 1.01}, False),
    ({**PREVIOUS, "met": False}, False),
    (None, False),
])
def test_x3_a_bed_met_short_that_reads_as_the_last_call_left_it_is_held_with_no_write(then, held) -> None:
    _built, record, releases = _closed_from(_SlowClimb, V0, params={rs.PREVIOUS_KEY: {"Bed-A": then}})
    [bed] = record["result"]["beds"]
    assert bed["met"] and bed["sizing_met"] and bed["short_of_band"] == "exit_no_closer" and record["result"]["settled"]
    if held:
        assert bed["search_end"] == rs.HELD_SHORT and releases == 0 and len(bed["trials"]) == 1
    else:
        assert bed["search_end"] != rs.HELD_SHORT and releases == 6


@pytest.mark.parametrize(("params", "part"), [
    ({rs.GUARD_KEY: "yes"}, "loop_guard: not true or false"),
    ({rs.CEILING_KEY: {"Bed-A": 2.0}}, "move_ceiling_doublings.Bed-A: not a number from 2**-H to 1"),
    ({rs.CEILING_KEY: {"Bed-A": 2.0**-7}}, "move_ceiling_doublings.Bed-A: not a number from 2**-H to 1"),
    ({rs.CEILING_KEY: {"Bed-Z": 0.5}}, "move_ceiling_doublings.Bed-Z: not a plug-flow bed"),
    ({rs.CEILING_KEY: [0.5]}, "move_ceiling_doublings: not an object"),
    ({rs.PREVIOUS_KEY: {"Bed-A": {"volume_m3": 0.0}}}, "previous.Bed-A.volume_m3: not a number above 0"),
    ({rs.PREVIOUS_KEY: {"Bed-A": {"short_of_band": "why_not"}}}, "previous.Bed-A.short_of_band: not None and not one"),
    ({rs.PREVIOUS_KEY: {"Bed-A": 3}}, "previous.Bed-A: not an object"),
    ({rs.PREVIOUS_KEY: {"Bed-A": {"met": "yes"}}}, "previous.Bed-A.met: not true or false"),
])
def test_check_params_names_a_bad_key_of_the_guard_and_mode_build_takes_none(params, part) -> None:
    d0, reactions = h.d0_record(ONE_BED), [h.reaction()]
    problems = rs.check_params(params, d0, reactions, mode="closed_loop")
    assert any(part in p for p in problems), problems
    assert any("unknown key" in p for p in rs.check_params(params, d0, reactions, mode="build"))
    good = {rs.GUARD_KEY: True, rs.CEILING_KEY: {"Bed-A": 2.0**-6}, rs.PREVIOUS_KEY: {"Bed-A": None}}
    assert rs.check_params(good, d0, reactions, mode="closed_loop") == []


@pytest.mark.parametrize("value", ["6.5", "-1", "30", "x", "nan"])
def test_the_halvings_row_is_a_whole_number_from_0_to_29_read_in_every_closed_loop_call(value) -> None:
    rows = rs.load_defaults()
    assert rs._halvings(rows) == 6 and rs.HALVINGS_MAX == 29
    assert rs._halvings({**rows, rs.HALVINGS_ROW: {**rows[rs.HALVINGS_ROW], "value": "29"}}) == 29
    bad = {**rows, rs.HALVINGS_ROW: {**rows[rs.HALVINGS_ROW], "value": value}}
    with pytest.raises(rs.ReactionStepError, match=rs.HALVINGS_ROW):
        rs._halvings(bad)
    d0, reactions = h.d0_record(ONE_BED), [h.reaction()]
    for params in ({rs.GUARD_KEY: True}, {rs.CEILING_KEY: {"Bed-A": 0.5}}, {}, {rs.GUARD_KEY: False}):
        problems = rs.check_params(params, d0, reactions, mode="closed_loop", defaults=bad)
        assert any(rs.HALVINGS_ROW in p for p in problems), (params, problems)
    assert not any(rs.HALVINGS_ROW in p for p in rs.check_params({}, d0, reactions, mode="build", defaults=bad))


class _FeedDoubles(h.StepFakeHysys):
    doubles_above = math.inf

    def step_solve(self) -> None:
        self.step_releases += 1
        streams, ops = self.step_case.Flowsheet.MaterialStreams.items, self.step_case.Flowsheet.Operations.items
        a, b = ops["Bed-A"], ops["Bed-B"]
        self.doubled = getattr(self, "doubled", False) or b.volume > self.doubles_above
        base = 0.04 if self.doubled else 0.02
        feed = {"Comp-A": base, "Comp-B": 0.05, "Comp-C": 0.0}
        streams["Feed-1"].set(300.0, 900.0, feed)
        if a.ReactionSet is None or not a.volume > 0:
            for name in ("Link-1", "Link-2", "Out-2"):
                streams[name].clear()
            return
        x = 0.25 if self.doubled else 0.5
        fa = dict(feed)
        fa["Comp-A"] -= base * x
        fa["Comp-C"] += base * x
        T = 300.0 + 1000.0 * base * x
        streams["Link-1"].set(T, 900.0, fa)
        streams["Link-2"].set(T - 30.0, 900.0, fa)
        if b.ReactionSet is None or not b.volume > 0:
            streams["Out-2"].clear()
            return
        fb = dict(fa)
        fb["Comp-A"] -= fa["Comp-A"] * 0.5
        fb["Comp-C"] += fa["Comp-A"] * 0.5
        streams["Out-2"].set(T - 10.0, 900.0, fb)


def test_a_bed_whose_conversion_fell_while_its_exit_stayed_gets_its_next_pass() -> None:
    hysys = _FeedDoubles(order=h.ORDER, base="Comp-A", product="Comp-C", beds=TWO_BEDS,
                         feed=(TWO_BEDS[0][1], 300.0, 900.0, {"Comp-A": 0.02, "Comp-B": 0.05}))
    block = _LoopBlock(hysys)
    built = rs.run(block, h.d0_record(TWO_BEDS), [h.reaction()], {}, limits=(limit(343.5),))
    assert built["error"] is None, built["error"]
    ops = hysys.step_case.Flowsheet.Operations.items
    hysys.doubles_above = ops["Bed-B"].volume * 1.01
    block.hold()
    block.release()
    record = rs.run(block, h.d0_record(TWO_BEDS), [h.reaction()], {}, limits=(limit(343.5),), mode="closed_loop")
    assert record["error"] is None, record["error"]
    result = record["result"]
    first = result["passes"][0]
    beds = [{s["name"]: s for s in p["beds"]} for p in result["passes"]]
    assert first["off"] == ["Bed-A"] and beds[0]["Bed-A"]["conversion"] == pytest.approx(0.5)
    assert all(s["volume_m3"] == pytest.approx(s["first_volume_m3"]) for p in beds for s in p.values())
    assert result["passes_end"] == "settled" and len(result["passes"]) == 2 and result["met"]
    assert beds[1]["Bed-A"]["met"] and beds[1]["Bed-A"]["conversion"] == pytest.approx(0.25)
    again = beds[1]["Bed-A"]
    assert again["short_of_band"] is not None and again["outlet_temperature_C"] == pytest.approx(310.0)
