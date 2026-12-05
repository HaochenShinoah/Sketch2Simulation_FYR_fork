"""E1, the evaluator (sketch2sim/optim/evaluator.py), on the fake HYSYS backend.

Every number is a fixture of the fake backend or of this file, never a HYSYS result. No test
waits in real time: the backend's clock is virtual. No test can start HYSYS: the guard is
autouse, and every HysysSession comes from FakeHysys.session(). The renderings tested are
those of orch_decisions_i_e1.md and orch_decisions_i_e1_2.md (auto mode, for Haochen's
confirmation) and the fixes of the review of E1 (i_e1_review_note.md, by finding id).

The fake serves neither a bed's TubeDiameterValue, NumberOfTubes nor VoidFraction (its owner
keeps them unserved), so this file wraps the beds in a stand-in (BedStandIn) that adds them.
"""

from __future__ import annotations

import builtins
import contextlib
import copy
import hashlib
import json
import math
import os
import random
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from sketch2sim.optim import economics, gate
from sketch2sim.optim import evaluator as ev
from sketch2sim.optim.constraints import Read
from sketch2sim.optim.hysys import (
    RestartLimit,
    SessionError,
    SessionTimeout,
    StartRefused,
)
from sketch2sim.optim.settings import settings_sha256
from sketch2sim.optim.settings.loader import (
    SEARCH_IDENTITY_EXCLUDED,
    in_search_identity,
)
from sketch2sim.optim.variables import load_variables, parse_variables

from . import fake_hysys as fake
from .fake_hysys import no_real_hysys  # noqa: F401  (the autouse guard)

BASE = "C:/fake/cs4_base.hsc"  # a case the fake holds; no file is read or written
CS4_FILE = Path(__file__).parent / "fixtures" / "cs4_inputs" / "variables.json"
SHA = "0" * 64  # a fixture manifest sha256

# A copy of INPUTS in tests/optim/test_fake_hysys.py (line 23): the gate's inputs over the
# fake's cs4-named flowsheet (its streams and fixtures).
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

BOXES = {v.id: v for v in fake.CS4_VARIABLES}
AREAS = {"R101_V1": 29.82 / 10.0, "R101_V2": 11.19 / 5.0}  # the fake's proportion, m2
DIAMETERS = {  # one tube each, giving AREAS exactly up to rounding (fixtures)
    "R-101 Bed 1": math.sqrt(4.0 * AREAS["R101_V1"] / math.pi),
    "R-101 Bed 2": math.sqrt(4.0 * AREAS["R101_V2"] / math.pi),
}
FLOWS = {"H2_to_tol_fresh": fake.TOLUENE_FEED_KGMOLE_H}  # kgmole/h
SEARCH_SET = {
    ("column_flowsheet", fake.COLUMN, "MaximumIterations"): 1000,
    ("recycle", "RCY-1", "FlowSensitivityValue"): 1.0,
    ("recycle", "RCY-1", "TempSensitivityValue"): 1.0,
}
REPORTING_SET = {
    ("column_flowsheet", fake.COLUMN, "MaximumIterations"): 10000,
    ("recycle", "RCY-1", "FlowSensitivityValue"): 1.0,
    ("recycle", "RCY-1", "TempSensitivityValue"): 1.0,
}
RAW = {
    "duties_kW": {
        "H-101": Read(
            object="energy_stream", name="Q-H-101", member="HeatFlow", unit="kW"
        ),
        "T-101/reb": Read(
            object="energy_stream", name="Q-Reboiler", member="HeatFlow", unit="kW"
        ),
    },
    "bed_T_out_C": {
        "R-101 Bed 1": Read(
            object="stream", name="R-101 Bed 1 Outlet", member="Temperature", unit="C"
        ),
    },
}
TARGET = 10000.0  # kg/h, a fixture


def cs4_json(**lowers: float) -> dict:
    """The cs4 fixture's handles as they stand, with the fake's test boxes as bounds and
    its base values as initial (fixtures); ``lowers`` moves a lower bound."""
    data = json.loads(CS4_FILE.read_text(encoding="utf-8"))
    for v in data["variables"]:
        box = BOXES[v["id"]]
        v.update(
            lower=lowers.get(v["id"], box.lower),
            upper=box.upper,
            initial=box.base,
            provenance="derived:the fake backend's test box (fake_hysys.CS4_VARIABLES)",
            confidence=0.5,
            justification="a test box",
            opposed_by=["a test"],
        )
        v["class"] = "heuristic"
    for v in data["structural_tier"]:
        v.update(lower=15, upper=45, initial=25)  # the schemas example (section 3)
    return data


def with_entries(data: dict, *entries: dict) -> dict:
    data["constraints"].extend(entries)
    return data


DUTY_ENTRY = {
    "id": "duty_H101",
    "kind": "outcome",
    "type": "duty_sign",
    "class": "measurable",
    "read": {
        "object": "energy_stream",
        "name": "Q-H-101",
        "member": "HeatFlow",
        "unit": "kW",
    },
    "limit": {"value": 0, "unit": "kW", "sign": "positive"},
    "source": "a test entry",
    "slack_scale": {"value": 8400, "unit": "kW", "from": "a fixture"},
}
FLOW_ENTRY = {
    "id": "benzene_flow_max",
    "kind": "outcome",
    "type": "upper_limit",
    "class": "measurable",
    "read": {
        "object": "stream",
        "name": "Benzene",
        "member": "MolarFlow",
        "unit": "kgmole/h",
    },
    "limit": {"value": 1000.0, "unit": "kgmole/h"},
    "source": "a test entry",
    "slack_scale": {"value": 1000.0, "unit": "kgmole/h", "from": "a fixture"},
}

ECONOMICS = {  # fixtures for metrics.ledger_derived (units as metrics.py reads them)
    "interest_rate": {"value": 0.1, "unit": "1/y"},
    "n_life": {"value": 10, "unit": "y"},
    "crf": {"value": economics.crf(0.1, 10), "unit": "1/y"},
    "n_dep": {"value": 10, "unit": "y"},
    "salvage_MUSD": {"value": 0.0, "unit": "MUSD"},
    "grassroots_factor": {"value": 0.5, "unit": "-"},
    "cost_year": {"value": 2024, "unit": "year"},
    "contingency_fee_factor": {"value": 1.18, "unit": "-"},
}


def settings(
    *, budget: int = 400, timeout: float = 30.0, target=(TARGET, "kg/h")
) -> dict:
    data = {
        "run": {
            "production_target": {"value": target[0], "unit": target[1]},
            "operating_hours": {"value": 8000.0, "unit": "h/y"},
        },
        "optimizer": {
            "eval_timeout_s": {"value": timeout, "unit": "s"},
            "solve_budget": {"value": budget, "unit": "-"},
        },
        "economics": dict(ECONOMICS),
        "basis_flags": [],
        "prices": {"toluene": {"value": 1.0, "unit": "USD/kg", "source_year": 2024}},
    }
    data["sha256"] = settings_sha256(data)
    return data


class BedStandIn:
    """A bed as the fake gives it, plus the three reads the fake does not serve."""

    def __init__(self, pfr, diameter: float, tubes=1, void=1.0) -> None:
        object.__setattr__(self, "_pfr", pfr)
        object.__setattr__(self, "TubeDiameterValue", diameter)
        object.__setattr__(self, "NumberOfTubes", tubes)
        object.__setattr__(self, "VoidFraction", void)

    def __getattr__(self, name):
        return getattr(self._pfr, name)

    def __setattr__(self, name, value) -> None:
        setattr(self._pfr, name, value)


def stand_in(backend, *, diameters=None, tubes=1, void=1.0, extra=None):
    """The fake's lookup with the beds wrapped in BedStandIn; ``extra`` serves objects the
    fake does not hold, by (word, name)."""
    diameters = DIAMETERS if diameters is None else diameters

    def lookup(word: str, name: str):
        if extra and (word, name) in extra:
            return extra[(word, name)]
        obj = backend.lookup(word, name)
        if word == "operation" and name in diameters:
            return BedStandIn(obj, diameters[name], tubes, void)
        return obj

    return lookup


def build(
    tmp_path,
    *,
    regions=(),
    data=None,
    settings_data=None,
    lookup=None,
    folder=None,
    inputs=INPUTS,
    **kw,
):
    backend = fake.FakeHysys(regions=regions)
    backend.add_case(BASE)
    session = backend.session()
    session.start()
    folder = folder or tmp_path / "search"
    folder.mkdir(parents=True, exist_ok=True)
    evaluator = ev.Evaluator(
        session=session,
        lookup=lookup(backend) if lookup else stand_in(backend),
        base_case_path=BASE,
        search_folder=folder,
        variables=parse_variables(data or cs4_json()),
        inputs=inputs,
        settings=settings_data or settings(),
        run_id="r-test",
        base_case_id="bc-test",
        manifest_sha256=SHA,
        sleep=backend.clock.sleep,
        clock=backend.clock,
        **{
            "search_settings": SEARCH_SET,
            "reporting_settings": REPORTING_SET,
            "bed_areas_m2": AREAS,
            "reference_flows_kgmole_h": FLOWS,
            "raw_reads": RAW,
            **kw,
        },
    )
    return backend, evaluator


def moved(evaluator, origin="screening", **changes) -> ev.Request:
    x = dict(evaluator.base_request().x)
    x.update(changes)
    return ev.Request(x=x, origin=origin)


def region(kind: str) -> fake.Region:
    return fake.Region(kind, {"R101_V1": (0.0, 1.0)})


def lines(evaluator) -> list[dict]:
    text = evaluator.ledger.path.read_bytes().decode("ascii")
    return [json.loads(line) for line in text.split("\n") if line]


def opens(backend) -> int:
    return sum(c.kind == "open" for c in backend.calls)


def caps(backend) -> list:
    return [
        c.value
        for c in backend.calls
        if c.kind == "setting" and c.member == "MaximumIterations"
    ]


class StubEngine:
    """A stand-in for E2's engine (second task, point 1): numbers are fixtures."""

    version = "stub-1"

    def __init__(self, *, fail=False, keys=None) -> None:
        self.calls: list[dict] = []
        self.fail = fail
        self.keys = keys

    def __call__(self, *, results, utilities, settings):
        self.calls.append({"results": results, "utilities": utilities})
        if self.fail:
            raise ValueError("a stub failure")
        duty = results["duties_kW"]["H-101"]
        out = {
            "metrics": {
                "capex_MUSD": 1.18 * (1.9 + 2.4),
                "opex_MUSD_y": 100.0 + duty * 1e-3,
                "energy_GJ_t": 5.9,
            },
            "e2_breakdown": {
                "capex_by_unit_MUSD": {
                    "T-101": {"bare_module": 1.9, "base_bare_module": 1.6},
                    "H-101": {"bare_module": 2.4, "base_bare_module": 2.0},
                }
            },
            "prices_used": ["prices.toluene"],
            "flags": [{"unit": "H-101", "flag": "size_above_s_max"}],
        }
        if self.keys is not None:
            out = {k: out.get(k) for k in self.keys}
        return out


# -- a healthy point ------------------------------------------------------------------------


class TestHealthyPoint:
    def test_the_base_row_writes_every_variable_and_scales_to_the_target(
        self, tmp_path
    ):
        backend, e = build(tmp_path)
        result = e.evaluate(e.base_request())
        row = result.row
        assert not result.served and row["gate"]["status"] == "ok"
        assert row["eval_id"] == 1 and row["origin"] == "base" and row["n_solves"] == 1
        members = sorted(c.member for c in backend.writes())
        assert members == sorted(
            [
                "Temperature.SetValue",
                "SplitsValue",
                "MolarFlow.SetValue",
                "GoalValue",
                "TopStagePressure.SetValue",
                "Temperature.SetValue",
                "TubeLengthValue",
                "TubeLengthValue",
            ]
        )
        written = {(c.object, c.member): c.value for c in backend.writes()}
        assert written[("Hydrogen", "MolarFlow.SetValue")] == pytest.approx(
            2.87 * 108.7
        )
        assert written[("R-101 Bed 1", "TubeLengthValue")] == pytest.approx(10.0)
        flow = row["gate"]["hidden"]["product_flow_kgmole_h"]
        s = TARGET / (flow * fake.MOLECULAR_WEIGHTS["Benzene"])
        assert row["scale_factor"] == pytest.approx(s)
        assert row["raw"]["product"]["benzene_mass_flow_kg_h"] == pytest.approx(TARGET)
        assert row["raw"]["bed_volumes_m3"]["R-101 Bed 1"] == pytest.approx(29.82 * s)
        assert row["tolerances"] == "search" and row["recovery_rung"] == 0
        assert row["metrics"] is None and row["derived"] is None
        assert row["e2_flags"] is None
        assert row["settings_sha256"] == e.settings_sha256
        assert row["solve_s"] == pytest.approx(fake.TIMES_S["warm_solve"], abs=5e-3)
        assert lines(e) == [row]

    def test_intensive_slacks_are_unscaled_and_extensive_ones_scale_by_s(
        self, tmp_path
    ):
        data = with_entries(cs4_json(), dict(DUTY_ENTRY), dict(FLOW_ENTRY))
        backend, e = build(tmp_path, data=data)
        row = e.evaluate(e.base_request()).row
        s, slacks = row["scale_factor"], row["gate"]["slacks"]
        duty = backend.duty("Q-H-101")
        flow = backend.lookup("stream", "Benzene").MolarFlow.GetValue("kgmole/h")
        assert slacks["duty_H101"] == pytest.approx(s * duty)
        assert row["raw"]["duties_kW"]["H-101"] == pytest.approx(s * duty)
        assert slacks["benzene_flow_max"] == pytest.approx(1000.0 - s * flow)
        bed1 = backend.temperature("R-101 Bed 1 Outlet")
        assert slacks["reactor_bed1_T_max"] == pytest.approx(655.0 - bed1)
        x_benzene = backend.fractions("Benzene")[3]
        assert row["raw"]["product"]["x_benzene"] == pytest.approx(x_benzene)

    def test_the_same_request_twice_writes_one_row_and_costs_no_solve(self, tmp_path):
        backend, e = build(tmp_path)
        first = e.evaluate(e.base_request())
        calls, text = len(backend.calls), e.ledger.path.read_bytes()
        second = e.evaluate(e.base_request())
        assert second.served and second.row == first.row
        assert len(backend.calls) == calls and e.ledger.path.read_bytes() == text

    def test_a_slow_settling_point_is_waited_for(self, tmp_path):
        backend, e = build(tmp_path, regions=(region("slow_settle"),))
        start = backend.clock.now
        row = e.evaluate(e.base_request()).row
        assert row["gate"]["status"] == "ok" and row["n_solves"] == 1
        assert backend.clock.now - start >= fake.TIMES_S["slow_settle"]

    def test_a_warm_chain_opens_the_case_once(self, tmp_path):
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        e.evaluate(moved(e, H101_Tout=630.0))
        e.evaluate(moved(e, H101_Tout=631.0))
        assert opens(backend) == 1 and caps(backend) == [1000]


# -- the ledger -------------------------------------------------------------------------------


class TestLedger:
    def test_a_truncated_last_line_is_cut_before_the_next_append(self, tmp_path):
        _, e = build(tmp_path)
        e.evaluate(e.base_request())
        e.close()
        with open(e.ledger.path, "ab") as handle:
            handle.write(b'{"eval_id": 2, "trunc')
        _, again = build(tmp_path)
        assert again.ledger.cut == b'{"eval_id": 2, "trunc'
        row = again.evaluate(moved(again, H101_Tout=630.0)).row
        assert [r["eval_id"] for r in lines(again)] == [1, 2] and row["eval_id"] == 2

    def test_a_complete_line_that_is_no_json_object_is_refused(self, tmp_path):
        folder = tmp_path / "search"
        folder.mkdir()
        (folder / ev.LEDGER_NAME).write_bytes(b"not json\n{tail")
        with pytest.raises(ev.EvaluatorError, match="line 1"):
            build(tmp_path)
        assert (folder / ev.LEDGER_NAME).read_bytes() == b"not json\n{tail"

    def test_a_refused_open_cuts_nothing(self, tmp_path):  # R1.5
        _, e = build(tmp_path)
        e.evaluate(e.base_request())
        e.close()
        with open(e.ledger.path, "ab") as handle:
            handle.write(b"{partial")
        before = e.ledger.path.read_bytes()
        with pytest.raises(ev.EvaluatorError, match="evaluator_inputs_sha256"):
            build(tmp_path, bed_areas_m2={"R101_V1": 3.0, "R101_V2": 2.0})
        assert e.ledger.path.read_bytes() == before

    def test_a_repeated_eval_id_is_refused(self, tmp_path):  # R5.7
        _, e = build(tmp_path)
        e.evaluate(e.base_request())
        e.close()
        line = e.ledger.path.read_bytes()
        e.ledger.path.write_bytes(line + line)
        with pytest.raises(ev.EvaluatorError, match="repeated"):
            build(tmp_path)

    @pytest.mark.parametrize(
        "change",
        [
            {"search_settings": {**SEARCH_SET, next(iter(SEARCH_SET)): 500}},
            {"reference_flows_kgmole_h": {"H2_to_tol_fresh": 109.0}},
            {"raw_reads": {}},
            {"utilities": {"H-101": "Fired Heat (1000)"}},
        ],
        ids=["search_set", "reference_flow", "raw_plan", "utilities"],
    )
    def test_rows_solved_under_other_inputs_are_refused(self, tmp_path, change):
        _, e = build(tmp_path)
        e.evaluate(e.base_request())
        e.close()
        with pytest.raises(ev.EvaluatorError, match="evaluator_inputs_sha256"):
            build(tmp_path, **change)

    def test_rows_are_ascii_lines_and_returned_rows_are_copies(self, tmp_path):
        _, e = build(tmp_path)
        result = e.evaluate(e.base_request())
        assert e.ledger.path.read_bytes().isascii()  # R5.5
        result.row["x"]["H101_Tout"] = 1.0  # R1.3: the ledger keeps its own row
        again = e.evaluate(e.base_request())
        assert again.served and again.row["x"]["H101_Tout"] == 627.5

    def test_a_truncated_line_is_cut_before_every_append(self, tmp_path):  # R5.8
        _, e = build(tmp_path)
        e.evaluate(e.base_request())
        with open(e.ledger.path, "ab") as handle:
            handle.write(b"{fragment")
        e.evaluate(moved(e, H101_Tout=630.0))
        assert [r["eval_id"] for r in lines(e)] == [1, 2]


# -- the lock (second task, point 4) ------------------------------------------------------------


class TestLock:
    def test_a_second_evaluator_on_one_folder_is_refused_until_close(self, tmp_path):
        _, first = build(tmp_path)
        with pytest.raises(ev.EvaluatorError, match="another Evaluator"):
            build(tmp_path)
        first.close()
        first.close()  # safe twice
        _, second = build(tmp_path)
        second.close()

    def test_a_failed_constructor_releases_the_lock(self, tmp_path):
        folder = tmp_path / "search"
        folder.mkdir()
        (folder / ev.LEDGER_NAME).write_bytes(b"not json\n")
        with pytest.raises(ev.EvaluatorError):
            build(tmp_path)
        (folder / ev.LEDGER_NAME).unlink()
        _, e = build(tmp_path)
        e.close()

    def test_close_keeps_the_case_and_evaluate_after_close_is_refused(self, tmp_path):
        backend, e = build(tmp_path)
        with e:
            e.evaluate(e.base_request())
        assert e.session.case is not None and backend.alive
        with pytest.raises(ev.EvaluatorError, match="closed"):
            e.evaluate(moved(e, H101_Tout=630.0))
        assert (tmp_path / "search" / ev.LOCK_NAME).exists()


# -- the request and the budget ------------------------------------------------------------------


class TestRequest:
    def test_a_search_row_before_the_base_row_is_refused(self, tmp_path):
        backend, e = build(tmp_path)
        with pytest.raises(ev.EvaluatorError, match="base row"):
            e.evaluate(moved(e, H101_Tout=630.0))
        assert backend.writes() == []

    def test_a_base_row_holds_the_initial_values(self, tmp_path):
        _, e = build(tmp_path)
        with pytest.raises(ev.EvaluatorError, match="initial"):
            e.evaluate(moved(e, origin="base", H101_Tout=630.0))

    @pytest.mark.parametrize(
        "change",
        [{"T101_N": 25.0}, {"unknown": 1.0}, {"H101_Tout": 700.0}],
        ids=["structural", "unknown", "outside"],
    )
    def test_malformed_x_is_refused(self, tmp_path, change):
        _, e = build(tmp_path)
        e.evaluate(e.base_request())
        with pytest.raises(ev.EvaluatorError):
            e.evaluate(moved(e, **change))

    def test_x_on_its_bounds_is_solved(self, tmp_path):
        _, e = build(tmp_path)
        e.evaluate(e.base_request())
        row = e.evaluate(moved(e, H101_Tout=640.0, purge=0.05)).row
        assert row["gate"]["status"] == "ok"

    def test_request_fields(self):
        for bad in (
            {"x": {"a": True}, "origin": "base"},
            {"x": {"a": float("nan")}, "origin": "base"},
            {"x": {"a": 10**400}, "origin": "base"},  # R5.10
            {"x": {}, "origin": "verify"},
            {"x": {}, "origin": "init", "verifies": 1},
            {"x": {}, "origin": "bayes"},
            {"x": {}, "origin": "init", "acq_s": -1.0},
            {"x": {}, "origin": "verify", "verifies": True},
        ):
            with pytest.raises(ev.EvaluatorError):
                ev.Request(**bad)

    def test_the_budget_counts_search_rows_after_the_lookup(self, tmp_path):
        _, e = build(tmp_path, settings_data=settings(budget=2))
        e.evaluate(e.base_request())
        e.evaluate(e.check_request("eps_pair", 1))  # check rows are not counted
        e.evaluate(moved(e, H101_Tout=630.0))
        with pytest.raises(ev.BudgetSpent):
            e.evaluate(moved(e, H101_Tout=631.0))
        assert e.evaluate(moved(e, H101_Tout=630.0)).served  # a hit is still served
        check = e.evaluate(e.check_request("eps_pair", 3))
        assert not check.served and len(lines(e)) == 4
        assert issubclass(ev.BudgetSpent, ev.EvaluatorStop)

    def test_acq_s_run_id_and_manifest_sha256_reach_the_row(self, tmp_path):
        _, e = build(tmp_path)
        e.evaluate(e.base_request())
        x = moved(e, H101_Tout=630.0).x
        row = e.evaluate(ev.Request(x=x, origin="densify", acq_s=0.25)).row
        assert row["acq_s"] == 0.25 and lines(e)[-1]["acq_s"] == 0.25
        assert row["run_id"] == "r-test" and row["manifest_sha256"] == SHA


# -- failures, timeouts and recovery ------------------------------------------------------------


class TestFailures:
    @pytest.mark.parametrize(
        ("kind", "label"),
        [
            ("recycle_max_iterations", "recycle_unconverged"),
            ("column_cap", "column_unconverged"),
            ("balance_off", "balance"),
            ("no_product", "no_product"),
        ],
    )
    def test_each_region_kind_gives_a_labelled_row_and_the_next_point_recovers(
        self, tmp_path, kind, label
    ):
        backend, e = build(tmp_path, regions=(region(kind),))
        row = e.evaluate(e.base_request()).row
        assert row["gate"]["failure_label"] == label
        assert row["scale_factor"] is None and row["raw"] is None
        backend.regions = ()
        before = opens(backend)
        after = e.evaluate(moved(e, H101_Tout=630.0)).row
        assert after["gate"]["status"] == "ok"
        assert opens(backend) == before + 1  # reopened
        assert caps(backend)[-1] == 1000  # the search set written after the reopen

    def test_a_zero_bed_volume_gives_sentinel(self, tmp_path):
        _, e = build(tmp_path, data=cs4_json(R101_V1=0.0))
        e.evaluate(e.base_request())
        row = e.evaluate(moved(e, R101_V1=0.0)).row
        assert row["gate"]["failure_label"] == "sentinel"

    def test_a_settle_beyond_the_limit_is_retried_once_then_timeout(self, tmp_path):
        backend, e = build(
            tmp_path,
            regions=(region("slow_settle"),),
            settings_data=settings(timeout=5.0),
        )
        row = e.evaluate(e.base_request()).row
        assert row["gate"]["failure_label"] == "timeout" and row["n_solves"] == 2
        assert len(backend.table.killed) == 2
        assert 4.95 <= row["solve_s"] <= 5.0  # R1.1: counted to the deadline
        backend.regions = ()
        assert e.evaluate(moved(e, H101_Tout=630.0)).row["gate"]["status"] == "ok"
        assert e.session.restarts_without_solve == 0

    def test_a_stalled_hold_is_retried_once_then_timeout(self, tmp_path):
        backend, e = build(tmp_path)
        backend.stall = "solver.CanSolve"  # the hold's put stalls first
        row = e.evaluate(e.base_request()).row
        assert row["gate"]["failure_label"] == "timeout"
        assert row["gate"]["hidden"]["timeout"] and row["n_solves"] == 0
        backend.stall = None
        assert e.evaluate(moved(e, H101_Tout=630.0)).row["gate"]["status"] == "ok"

    def test_three_restarts_with_no_completed_solve_end_the_run(self, tmp_path):
        backend, e = build(tmp_path)
        backend.stall = "solver.CanSolve"
        e.evaluate(e.base_request())  # restart 1 before its retry
        e.evaluate(moved(e, H101_Tout=630.0))  # restarts 2 and 3
        with pytest.raises(RestartLimit):
            e.evaluate(moved(e, H101_Tout=631.0))

    def test_a_write_com_error_is_gated_at_the_write_with_no_release(self, tmp_path):
        data = cs4_json(E102_Tout=-400.0)
        backend, e = build(tmp_path, data=data)
        e.evaluate(e.base_request())
        releases = sum(c.kind == "release" for c in backend.calls)
        row = e.evaluate(moved(e, E102_Tout=-300.0)).row  # below absolute zero
        assert row["gate"]["failure_label"] == "com_error"
        assert row["gate"]["hidden"]["com_error"]["step"] == "write"
        assert row["n_solves"] == 0 and row["solve_s"] is None
        assert sum(c.kind == "release" for c in backend.calls) == releases

    def test_a_dead_hysys_outside_a_deadline_keeps_its_failed_row(self, tmp_path):
        backend, e = build(tmp_path)  # R3.1
        e.evaluate(e.base_request())
        backend.table.kill(backend.pid, backend.table.processes[backend.pid].started)
        request = moved(e, H101_Tout=630.0)
        failed = e.evaluate(request)
        assert failed.row["gate"]["failure_label"] == "com_error"
        assert e.evaluate(request).served
        assert lines(e)[1] == failed.row
        assert failed.row["g1_events"][-1]["outcome"] == "reopened"

    def test_no_scale_factor_for_a_flow_at_or_below_zero(self):
        assert ev.scale_factor(100.0, 0.0, 78.0) is None
        assert ev.scale_factor(100.0, -1.0, 78.0) is None
        assert ev.scale_factor(100.0, 1e-310, 78.0) is None  # R5.6: s not finite
        assert ev.scale_factor(78.0, 1.0, 78.0) == 1.0


def _evaluate_with_product_fraction(monkeypatch, backend, evaluator, request, fraction):
    original = backend.fractions
    product = INPUTS.product

    def fractions(stream):
        values = list(original(stream))
        if stream == product.stream:
            values[fake.COMPONENTS.index(product.component)] = fraction
        return tuple(values)

    with monkeypatch.context() as patch:
        patch.setattr(backend, "fractions", fractions)
        return evaluator.evaluate(request).row


class TestUnpinnedPurity:
    @staticmethod
    def data():
        data = cs4_json()
        # Use the unpinned product constraint on the synthetic flowsheet.
        data["constraints"] = [
            DUTY_ENTRY,
            {
                "id": "purity_min",
                "kind": "outcome",
                "type": "purity_min",
                "class": "measurable",
                "read": {
                    "object": "stream",
                    "name": INPUTS.product.stream,
                    "member": "ComponentMolarFractionValue",
                    "components": [INPUTS.product.component],
                    "unit": "mol fraction",
                },
                "limit": {"value": 0.2606, "unit": "mol fraction"},
                "source": "cs5 minimum on the fake product",
                "slack_scale": {
                    "value": 0.7394,
                    "unit": "mol fraction",
                    "from": "1 - purity_min",
                },
            },
        ]
        return data

    @pytest.mark.parametrize("invalid, endpoint", [(-0.01, 0.0), (1.2, 1.0)])
    def test_invalid_fraction_remains_in_ledger_and_next_point_runs(
        self, tmp_path, monkeypatch, invalid, endpoint
    ):
        backend, evaluator = build(tmp_path, data=self.data())
        row = _evaluate_with_product_fraction(
            monkeypatch, backend, evaluator, evaluator.base_request(), invalid
        )
        record = row["gate"]
        assert record["status"] == "ok" and record["failure_label"] is None
        assert record["slacks"]["purity_min"] is None
        assert record["scaled_slacks"]["purity_min"] is None
        assert record["slacks"]["duty_H101"] > 0
        assert set(record["slack_errors"]) == {"purity_min"}
        (problem,) = record["slack_errors"]["purity_min"]
        assert f"stream {INPUTS.product.stream!r}" in problem
        assert f"component {INPUTS.product.component!r}" in problem
        assert repr(invalid) in problem
        assert row["raw"]["product"]["x_benzene"] == invalid
        assert not ev.is_feasible(row)
        assert lines(evaluator) == [row]

        following = _evaluate_with_product_fraction(
            monkeypatch, backend, evaluator, moved(evaluator, H101_Tout=630.0), endpoint
        )
        gate_record = following["gate"]
        assert gate_record["status"] == "ok" and gate_record["failure_label"] is None
        assert gate_record["slack_errors"] == {}
        assert gate_record["slacks"]["purity_min"] == pytest.approx(endpoint - 0.2606)
        assert gate_record["scaled_slacks"]["purity_min"] == pytest.approx(
            (endpoint - 0.2606) / 0.7394
        )
        assert ev.is_feasible(following) is (endpoint >= 0.2606)
        assert following["raw"]["product"]["x_benzene"] == endpoint
        assert lines(evaluator) == [row, following]

    @pytest.mark.parametrize("fraction", [gate.SENTINEL, math.nan, math.inf])
    def test_unknown_and_nonfinite_purity_still_fail_stage_one(
        self, tmp_path, monkeypatch, fraction
    ):
        backend, evaluator = build(tmp_path, data=self.data())
        row = _evaluate_with_product_fraction(
            monkeypatch, backend, evaluator, evaluator.base_request(), fraction
        )
        assert row["gate"]["failure_label"] == "sentinel"
        assert row["gate"]["slacks"] is None
        assert lines(evaluator) == [row]

    @pytest.mark.parametrize("fraction", [-0.01, 0.0, 1.0, 1.2, 0.995])
    def test_pinned_product_keeps_its_stage_one_tolerance(
        self, tmp_path, monkeypatch, fraction
    ):
        pin = gate.Pin(**INPUTS.product.model_dump(), value=0.995)
        backend, evaluator = build(
            tmp_path, inputs=INPUTS.model_copy(update={"pin": pin})
        )
        row = _evaluate_with_product_fraction(
            monkeypatch, backend, evaluator, evaluator.base_request(), fraction
        )
        assert row["gate"]["failure_label"] == (
            None if fraction == pin.value else "spec_not_met"
        )
        assert row["gate"]["hidden"]["purity_spec_met"] is (fraction == pin.value)
        assert lines(evaluator) == [row]


# -- check rows -------------------------------------------------------------------------------------


class TestCheckRows:
    def test_a_verify_row_saves_its_case_and_the_search_set_is_written_back(
        self, tmp_path
    ):
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        row = e.evaluate(e.check_request("verify", 1)).row
        assert row["tolerances"] == "reporting" and row["verifies"] == 1
        saved = str((tmp_path / "search" / ev.VERIFIED_DIR / "1.hsc").resolve())
        assert saved in backend.files
        assert caps(backend) == [1000, 10000]
        e.evaluate(moved(e, H101_Tout=630.0))
        assert caps(backend) == [1000, 10000, 1000]  # written back before the next row

    def test_each_check_row_starts_cold_under_its_set(self, tmp_path):
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        for origin, cap in (("eps_pair", 10000), ("drift_check", 1000)):
            before = opens(backend)
            row = e.evaluate(e.check_request(origin, 1)).row
            assert opens(backend) == before + 1 and caps(backend)[-1] == cap
            assert row["tolerances"] == ev.TOLERANCES[origin]

    def test_check_rows_match_on_origin_and_the_row_they_check(self, tmp_path):
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        e.evaluate(moved(e, H101_Tout=630.0))
        first = e.evaluate(e.check_request("eps_pair", 1))
        calls = len(backend.calls)
        assert e.evaluate(e.check_request("eps_pair", 1)).served
        assert len(backend.calls) == calls
        assert not e.evaluate(e.check_request("eps_pair", 2)).served
        assert not e.evaluate(e.check_request("drift_check", 1)).served
        assert first.row["eval_id"] == 3

    def test_check_row_refusals(self, tmp_path):
        _, e = build(tmp_path)
        e.evaluate(e.base_request())
        screening = e.evaluate(moved(e, H101_Tout=630.0)).row["eval_id"]
        with pytest.raises(ev.EvaluatorError, match="no row"):
            e.evaluate(ev.Request(x=e.base_request().x, origin="verify", verifies=99))
        with pytest.raises(ev.EvaluatorError, match="origin"):
            e.evaluate(e.check_request("drift_check", screening))
        with pytest.raises(ev.EvaluatorError, match="x of row"):
            e.evaluate(
                ev.Request(x=moved(e, H101_Tout=631.0).x, origin="verify", verifies=1)
            )
        check = e.evaluate(e.check_request("eps_pair", 1)).row["eval_id"]
        with pytest.raises(ev.EvaluatorError, match="check row"):
            e.evaluate(e.check_request("verify", check))

    def test_a_drift_check_that_fails_stage_1_switches_to_cold(self, tmp_path):
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        backend.regions = (region("column_cap"),)
        row = e.evaluate(e.check_request("drift_check", 1)).row
        assert row["warm_start_noise"] is True and e.cold
        backend.regions = ()
        e.close()
        _, again = build(tmp_path)
        assert again.cold  # a ledger that holds a drift starts cold

    def test_a_save_com_error_is_the_error_exit(self, tmp_path, monkeypatch):  # R6.4
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())

        def refused(path, case):
            raise fake.hysys_error(fake.E_ACCESSDENIED)

        monkeypatch.setattr(backend, "save", refused)
        with pytest.raises(ev.EvaluatorError, match="could not be saved"):
            e.evaluate(e.check_request("verify", 1))
        assert len(lines(e)) == 1


# -- E2's engine (second task, point 1) -------------------------------------------------------------


class TestEngine:
    def test_the_engine_fills_metrics_breakdown_derived_and_flags(self, tmp_path):
        engine = StubEngine()
        _, e = build(tmp_path, metrics_engine=engine)
        row = e.evaluate(e.base_request()).row
        assert len(engine.calls) == 1
        assert engine.calls[0]["results"]["duties_kW"] == row["raw"]["duties_kW"]
        assert row["metrics"]["capex_MUSD"] == pytest.approx(1.18 * 4.3)
        assert row["e2_breakdown"]["capex_by_unit_MUSD"]["T-101"]["bare_module"] == 1.9
        assert row["derived"]["annualization"]["settings_sha256"] == e.settings_sha256
        assert row["e2_flags"] == [{"unit": "H-101", "flag": "size_above_s_max"}]

    def test_the_engine_runs_on_no_failed_point(self, tmp_path):
        engine = StubEngine()
        _, e = build(tmp_path, metrics_engine=engine, regions=(region("column_cap"),))
        row = e.evaluate(e.base_request()).row
        assert engine.calls == [] and row["metrics"] is None

    @pytest.mark.parametrize(
        "engine",
        [StubEngine(fail=True), StubEngine(keys=("metrics", "e2_breakdown"))],
        ids=["raises", "keys"],
    )
    def test_an_engine_error_is_the_error_exit(self, tmp_path, engine):
        _, e = build(tmp_path, metrics_engine=engine)
        with pytest.raises(ev.EvaluatorError, match="E2"):
            e.evaluate(e.base_request())
        assert not e.ledger.path.exists() or lines(e) == []

    def test_an_engine_without_a_version_is_refused(self, tmp_path):
        with pytest.raises(ev.EvaluatorError, match="version"):
            build(tmp_path, metrics_engine=lambda **kw: {})

    def test_a_ledger_of_another_engine_is_refused(self, tmp_path):
        _, e = build(tmp_path)
        e.evaluate(e.base_request())
        e.close()
        with pytest.raises(ev.EvaluatorError, match="evaluator_inputs_sha256"):
            build(tmp_path, metrics_engine=StubEngine())


# -- the drift check (second task, point 2) -------------------------------------------------------------


def a_row(eval_id, origin, *, ok=True, slacks=None, metrics=None, base="bc"):
    return {
        "eval_id": eval_id,
        "origin": origin,
        "base_case_id": base,
        "gate": {"status": "ok" if ok else "failed", "slacks": slacks},
        "metrics": metrics,
    }


class TestDrift:
    def test_is_feasible(self):
        assert ev.is_feasible(a_row(1, "base", slacks={"a": 0.0}))
        assert not ev.is_feasible(a_row(1, "base", slacks={"a": -1e-9}))
        assert not ev.is_feasible(a_row(1, "base", slacks={"a": None}))
        assert not ev.is_feasible(a_row(1, "base", ok=False, slacks={"a": 1.0}))

    @pytest.mark.parametrize("origin", ["backbone", "densify"])
    def test_the_row_set_is_cut_at_the_first_optimizer_row(self, origin):
        rows = [a_row(1, "base", slacks={})]
        rows += [a_row(i, "screening", slacks={"a": -1.0}) for i in range(2, 6)]
        rows += [a_row(6, origin, slacks={}), a_row(7, "init", slacks={})]
        rows += [a_row(8, "screening", slacks={}, base="other")]
        assert [r["eval_id"] for r in ev.reference_rows(rows, "bc")] == [1, 2, 3, 4, 5]

    def test_ten_feasible_rows_make_the_set_feasible_only(self):
        rows = [a_row(i, "screening", slacks={}) for i in range(1, 11)]
        rows.append(a_row(11, "init", slacks={"a": -1.0}))
        assert len(ev.reference_rows(rows, "bc")) == 10
        assert len(ev.reference_rows(rows[1:], "bc")) == 10  # 9 feasible: converged

    def test_the_comparison(self):
        rows = [a_row(i, "init", metrics={"m": float(i), "z": 1.0}) for i in (1, 2, 3)]
        ranges = ev.metric_ranges(rows)
        assert ranges == {"m": 2.0, "z": 0.0}
        subject = a_row(9, "densify", metrics={"m": 5.0, "z": 1.0})
        assert (
            ev.drifted(a_row(10, "drift_check", metrics={"m": 5.02}), subject, ranges)
            is False
        )
        assert (
            ev.drifted(a_row(10, "drift_check", metrics={"m": 5.03}), subject, ranges)
            is True
        )
        assert (
            ev.drifted(a_row(10, "drift_check", metrics={"z": 9.0}), subject, ranges)
            is None
        )
        assert (
            ev.drifted(a_row(10, "drift_check", metrics=None), subject, ranges) is None
        )

    def test_an_ok_drift_check_is_false_with_an_engine_and_null_without(self, tmp_path):
        _, e = build(tmp_path)
        e.evaluate(e.base_request())
        e.evaluate(moved(e, origin="init", H101_Tout=630.0))
        assert (
            e.evaluate(e.check_request("drift_check", 1)).row["warm_start_noise"]
            is None
        )
        e.close()
        _, engined = build(tmp_path / "other", metrics_engine=StubEngine(), folder=None)
        engined.evaluate(engined.base_request())
        # a wide range: the fake's conversion noise moves s by about 1e-4 (a fixture)
        engined.evaluate(moved(engined, origin="init", H101_Tout=590.0))
        row = engined.evaluate(engined.check_request("drift_check", 1)).row
        assert row["warm_start_noise"] is False and not engined.cold


# -- the bed cross-section check (second task, point 3) -----------------------------------------------


class TestBedCheck:
    def test_a_wrong_diameter_is_the_error_exit_before_any_write(self, tmp_path):
        diameters = dict(DIAMETERS, **{"R-101 Bed 2": 2.3})
        backend, e = build(tmp_path, lookup=lambda b: stand_in(b, diameters=diameters))
        with pytest.raises(ev.EvaluatorError, match="cross-section"):
            e.evaluate(e.base_request())
        assert backend.writes() == []

    @pytest.mark.parametrize(
        "options",
        [
            {"tubes": 0},
            {"tubes": 1.5},
            {"diameters": dict.fromkeys(DIAMETERS, -32767.0)},
        ],
        ids=["no_tube", "half_tube", "unknown_diameter"],
    )
    def test_a_bad_read_is_the_error_exit(self, tmp_path, options):
        _, e = build(tmp_path, lookup=lambda b: stand_in(b, **options))
        with pytest.raises(ev.EvaluatorError):
            e.evaluate(e.base_request())

    def test_the_void_fraction_must_be_the_given_one(self, tmp_path):
        voids = {"R101_V1": 1.0, "R101_V2": 1.0}
        _, e = build(tmp_path, bed_void_fractions=voids)
        assert e.evaluate(e.base_request()).row["gate"]["status"] == "ok"
        e.close()
        _, other = build(
            tmp_path / "o",
            folder=None,
            bed_void_fractions=voids,
            lookup=lambda b: stand_in(b, void=0.4),
        )
        with pytest.raises(ev.EvaluatorError, match="VoidFraction"):
            other.evaluate(other.base_request())

    def test_the_check_runs_after_every_reopen(self, tmp_path):
        diameters = dict(DIAMETERS)
        backend, e = build(
            tmp_path,
            regions=(region("balance_off"),),
            lookup=lambda b: stand_in(b, diameters=diameters),
        )
        e.evaluate(e.base_request())  # a failed row: the next point reopens
        backend.regions = ()
        diameters["R-101 Bed 1"] = 1.0
        with pytest.raises(ev.EvaluatorError, match="cross-section"):
            e.evaluate(moved(e, H101_Tout=630.0))


class TestE2RawInputs:
    def test_stream_temperatures_and_component_flows_reach_the_metrics_engine(
        self, tmp_path
    ):
        name = "Heated Feed"
        reads = {
            **RAW,
            "stream_T_C": {
                name: Read(object="stream", name=name, member="Temperature", unit="C")
            },
            "component_flows_kgmole_h": {
                f"S8/{component}": Read(
                    object="stream",
                    name=name,
                    member="ComponentMolarFlowValue",
                    unit="kgmole/h",
                    components=[component],
                )
                for component in ("Methane", "Toluene", "Benzene")
            },
        }
        engine = StubEngine()
        _, evaluator = build(tmp_path, raw_reads=reads, metrics_engine=engine)
        row = evaluator.evaluate(evaluator.base_request()).row
        scale = row["scale_factor"]
        assert scale != pytest.approx(1.0)
        assert row["gate"]["status"] == "ok"
        assert row["raw"]["stream_T_C"] == {name: pytest.approx(row["x"]["H101_Tout"])}
        assert row["raw"]["component_flows_kgmole_h"] == pytest.approx(
            {
                "S8/Methane": 50.0 * scale,
                "S8/Toluene": fake.TOLUENE_FEED_KGMOLE_H * scale,
                "S8/Benzene": 0.0,
            }
        )
        assert engine.calls[0]["results"] == row["raw"]

    @pytest.mark.parametrize("mapping", [False, True], ids=["metadata", "mapping"])
    @pytest.mark.parametrize(
        "reverse_groups, reverse_keys",
        [(False, False), (True, False), (False, True), (True, True)],
    )
    def test_equivalent_raw_plans_execute_in_the_same_order(
        self, tmp_path, mapping, reverse_groups, reverse_keys
    ):
        # Two aliases share a physical read; a COM failure and a timeout would
        # otherwise yield different labels for the same evaluator-input hash.
        prior = Read(object="stream", name="Prior read", member="Temperature", unit="C")
        inputs = INPUTS.model_copy(update={"extra_reads": (prior,)})
        heat = {
            key: Read(object="energy_stream", name=name, member="HeatFlow", unit="kW")
            for key, name in [
                ("a", "Shared meter"),
                ("b", "Shared meter"),
                ("c", "Broken meter"),
                ("d", "Late meter"),
            ]
        }
        temp = Read(
            object="stream", name="Late temperature", member="Temperature", unit="C"
        )
        groups = [("duties_kW", heat), ("stream_T_C", {temp.name: temp})]
        typed = dict(groups)
        ordered = {
            group: dict(reversed(list(reads.items()))) if reverse_keys else reads
            for group, reads in (reversed(groups) if reverse_groups else groups)
        }
        plan = (
            ordered
            if mapping
            else [
                dict(
                    group=group,
                    key=key,
                    **read.model_dump(exclude={"note"}),
                    **{"class": "extensive" if group == "duties_kW" else "intensive"},
                )
                for group, reads in ordered.items()
                for key, read in reads.items()
            ]
        )
        calls = []
        meter = SimpleNamespace(IsKnown=True, GetValue=lambda unit: 42.0)

        def lookup(backend):
            default = stand_in(backend)

            def read(word, name):
                if name in (
                    "Prior read",
                    "Shared meter",
                    "Broken meter",
                    "Late meter",
                    "Late temperature",
                ):
                    calls.append(name)
                    if name == "Broken meter":
                        raise fake.hysys_error(fake.E_FAIL)
                    if name.startswith("Late"):
                        raise SessionTimeout("synthetic timeout")
                    return SimpleNamespace(HeatFlow=meter, Temperature=meter)
                return default(word, name)

            return read

        _, first = build(tmp_path / "reference", raw_reads=typed, inputs=inputs)
        _, evaluator = build(
            tmp_path / "ordered", raw_reads=plan, lookup=lookup, inputs=inputs
        )
        assert evaluator.inputs_sha256 == first.inputs_sha256
        row = evaluator.evaluate(evaluator.base_request()).row
        assert row["gate"]["failure_label"] == "com_error"
        assert calls == ["Prior read", "Shared meter", "Broken meter"]

    def test_unknown_component_flow_is_a_gate_sentinel_before_metrics(self, tmp_path):
        stream = SimpleNamespace(
            MolarFlow=SimpleNamespace(IsKnown=True),
            ComponentMolarFlowValue=tuple(
                fake.UNKNOWN if name == "Methane" else 0.0 for name in fake.COMPONENTS
            ),
        )
        read = Read(
            object="stream",
            name="Metered Feed",
            member="ComponentMolarFlowValue",
            unit="kgmole/h",
            components=["Methane"],
        )
        engine = StubEngine()
        _, evaluator = build(
            tmp_path,
            lookup=lambda b: stand_in(b, extra={("stream", read.name): stream}),
            raw_reads={**RAW, "component_flows_kgmole_h": {"S3/Methane": read}},
            metrics_engine=engine,
        )
        row = evaluator.evaluate(evaluator.base_request()).row
        assert row["gate"]["failure_label"] == "sentinel"
        assert row["raw"] is None and not engine.calls

    @pytest.mark.parametrize(
        "group,key,member,unit,components",
        [
            ("stream_T_C", "S3", "Temperature", "C", None),
            ("stream_T_C", "Hydrogen", "Pressure", "kPa", None),
            ("stream_T_C", "Hydrogen", "Temperature", "K", None),
            (
                "component_flows_kgmole_h",
                "S3/Hydrogen",
                "ComponentMolarFlowValue",
                "kgmole/h",
                None,
            ),
            (
                "component_flows_kgmole_h",
                "S3/Hydrogen",
                "ComponentMolarFlowValue",
                "kgmole/h",
                ["Methane"],
            ),
            (
                "component_flows_kgmole_h",
                "S3/Hydrogen",
                "ComponentMolarFlowValue",
                "kgmole/h",
                ["Hydrogen", "Methane"],
            ),
        ],
    )
    def test_new_group_read_must_match_its_physical_quantity(
        self, tmp_path, group, key, member, unit, components
    ):
        read = Read(
            object="stream",
            name="Hydrogen",
            member=member,
            unit=unit,
            components=components,
        )
        with pytest.raises(ev.EvaluatorError, match=group):
            build(tmp_path, raw_reads={group: {key: read}})

    def test_physical_metrics_plan_runs_through_the_public_evaluator(
        self, tmp_path, cs4_workbook
    ):
        from sketch2sim.optim import metrics_engine
        from sketch2sim.optim.settings import load_settings

        frozen = load_settings(cs4_workbook).data
        frozen["sha256"] = settings_sha256(frozen)
        stream = metrics_engine.EnergyStreamPlan(
            "E-102", "E-102", "Q-E-102", "Cooling Water", "duties_kW"
        )
        feed = metrics_engine.StreamPlan(
            "S3", "Hydrogen", ("Hydrogen", "Methane"), "hydrogen"
        )
        plan = metrics_engine.EnginePlan(
            product="Benzene",
            components=fake.COMPONENTS,
            molecular_weights=fake.MOLECULAR_WEIGHTS,
            energy_streams=(stream,),
            feeds=(feed,),
            credited_streams=(),
            units=("E-102",),
        )
        engine = metrics_engine.MetricsEngine(settings=frozen, plan=plan)
        entries = engine.read_plan()
        typed = {}
        for entry in entries:
            handle = Read(
                **{
                    field: entry[field]
                    for field in ("object", "name", "member", "unit", "components")
                }
            )
            typed.setdefault(entry["group"], {})[entry["key"]] = handle
        _, evaluator = build(
            tmp_path, raw_reads=entries, settings_data=frozen, metrics_engine=engine
        )
        row = evaluator.evaluate(evaluator.base_request()).row
        assert row["gate"]["status"] == "ok"
        assert row["raw"]["component_flows_kgmole_h"]["S3/Methane"] == 0.0
        assert row["raw"]["component_flows_kgmole_h"]["S3/Hydrogen"] == pytest.approx(
            row["x"]["H2_to_tol_fresh"]
            * fake.TOLUENE_FEED_KGMOLE_H
            * row["scale_factor"]
        )
        assert (
            row["raw"]["stream_T_C"]["Cooled Reactor Effluent"] == row["x"]["E102_Tout"]
        )
        assert row["metrics"]["purity"] == row["raw"]["product"]["x_benzene"]
        evaluator.close()
        _, same = build(
            tmp_path, raw_reads=typed, settings_data=frozen, metrics_engine=engine
        )
        assert same.inputs_sha256 == row["evaluator_inputs_sha256"]
        assert same.evaluate(same.base_request()).served

    @pytest.mark.parametrize(
        "change",
        [
            {"unit": "kgmole/s"},
            {"class": "intensive"},
            {"object": "operation"},
            {"member": "Temperature"},
            {"key": "S3/Toluene"},
            {"components": ["Methane", "Toluene"]},
            {"extra": 4},
            {"group": "mystery"},
        ],
    )
    def test_invalid_engine_description_refuses_before_any_read(self, tmp_path, change):
        entry = dict(
            group="component_flows_kgmole_h",
            key="S3/Methane",
            object="stream",
            name="Hydrogen",
            member="ComponentMolarFlowValue",
            unit="kgmole/h",
            components=["Methane"],
        )
        entry["class"] = "extensive"
        with pytest.raises(ev.EvaluatorError):
            build(tmp_path, raw_reads=[{**entry, **change}])

    def test_repeated_engine_entry_is_not_silently_overwritten(self, tmp_path):
        read = {
            "group": "stream_T_C",
            "key": "Benzene",
            "name": "Benzene",
            "object": "stream",
            "unit": "C",
            "member": "Temperature",
            "class": "intensive",
            "components": None,
        }
        with pytest.raises(
            ev.EvaluatorError, match="duplicate metrics read stream_T_C.Benzene"
        ):
            build(tmp_path, raw_reads=(read, read))

    def test_old_origin_refuses_live_resume_before_tail_repair(self, tmp_path):
        _, first = build(tmp_path)
        row = dict(first.evaluate(first.base_request()).row, origin="bayes")
        path = first.ledger.path
        first.close()
        historical = (json.dumps(row) + "\n" + '{"unfinished":').encode("utf-8")
        path.write_bytes(historical)
        with pytest.raises(ev.EvaluatorError, match="retired bayes origin"):
            build(tmp_path)
        assert path.read_bytes() == historical

    def test_components_for_one_feed_cannot_name_two_hysys_streams(self, tmp_path):
        flow = Read(
            object="stream",
            name="Hydrogen",
            member="ComponentMolarFlowValue",
            unit="kgmole/h",
            components=["Hydrogen"],
        )
        other = flow.model_copy(update={"name": "Toluene", "components": ("Methane",)})
        with pytest.raises(ev.EvaluatorError, match="stream S3 names both"):
            build(
                tmp_path,
                raw_reads={
                    "component_flows_kgmole_h": {
                        "S3/Hydrogen": flow,
                        "S3/Methane": other,
                    }
                },
            )

    def test_unknown_component_refuses_at_setup(self, tmp_path):
        flow = Read(
            object="stream",
            name="Hydrogen",
            member="ComponentMolarFlowValue",
            unit="kgmole/h",
            components=["Ethane"],
        )
        with pytest.raises(ev.EvaluatorError, match="S3/Ethane: component absent"):
            build(tmp_path, raw_reads={"component_flows_kgmole_h": {"S3/Ethane": flow}})

    def test_version_only_callable_retains_the_preceding_inputs_digest(self):
        inputs = dict(
            search_settings={},
            reporting_settings={},
            bed_areas_m2={},
            reference_flows_kgmole_h={},
            engine_version=StubEngine.version,
        )
        assert (
            ev.evaluator_inputs_sha256(**inputs)
            == "ac053470b6842eef035cbf17e09192ea973d612002ef3788330b760357dfd36b"
        )

    def test_different_engine_configuration_refuses_to_reuse_a_ledger(self, tmp_path):
        engine = StubEngine()
        engine.configuration_sha256 = "a" * 64
        _, first = build(tmp_path, metrics_engine=engine)
        row = first.evaluate(first.base_request()).row
        path = first.ledger.path
        stored = path.read_bytes()
        first.close()
        _, same = build(tmp_path, metrics_engine=engine)
        assert same.inputs_sha256 == row["evaluator_inputs_sha256"]
        same.close()
        engine.configuration_sha256 = "b" * 64
        with pytest.raises(ev.EvaluatorError, match="evaluator_inputs_sha256"):
            build(tmp_path, metrics_engine=engine)
        assert path.read_bytes() == stored

    @pytest.mark.parametrize("digest", ["short", "G" * 64, 1])
    def test_malformed_engine_configuration_digest_is_refused(self, tmp_path, digest):
        engine = StubEngine()
        engine.configuration_sha256 = digest
        with pytest.raises(ev.EvaluatorError, match="configuration_sha256"):
            build(tmp_path, metrics_engine=engine)


# -- construction, identity -------------------------------------------------------------------------


class TestConstruction:
    def test_the_cs4_fixture_is_refused_until_it_is_ready(self, tmp_path):
        backend = fake.FakeHysys()
        with pytest.raises(ev.EvaluatorError, match="not ready"):
            ev.Evaluator(
                session=backend.session(),
                lookup=backend.lookup,
                base_case_path=BASE,
                search_folder=tmp_path,
                variables=load_variables(CS4_FILE),
                inputs=INPUTS,
                settings=settings(),
                run_id="r",
                base_case_id="b",
                manifest_sha256=SHA,
                search_settings={},
                reporting_settings={},
            )

    def test_settings_whose_hash_is_not_their_content_are_refused(self, tmp_path):
        data = settings()
        data["run"]["production_target"]["value"] = 1.0
        with pytest.raises(ev.EvaluatorError, match="sha256"):
            build(tmp_path, settings_data=data)

    def test_a_handle_with_no_write_rule_is_refused(self, tmp_path):
        data = cs4_json()
        data["variables"][0]["hysys_handle"]["setter"] = None
        with pytest.raises(ev.EvaluatorError, match="no write rule"):
            build(tmp_path, data=data)

    def test_settings_sets_of_different_members_are_refused(self, tmp_path):  # R6.2
        reporting = dict(REPORTING_SET)
        reporting[("recycle", "RCY-2", "MaximumIterationsValue")] = 200
        with pytest.raises(ev.EvaluatorError, match="different members"):
            build(tmp_path, reporting_settings=reporting)

    def test_a_read_member_with_text_after_it_is_refused(self, tmp_path):  # R2.2
        raw = {
            "duties_kW": {
                "H-101": RAW["duties_kW"]["H-101"].model_copy(
                    update={"member": "HeatFlow (H-101)"}
                )
            }
        }
        with pytest.raises(ev.EvaluatorError, match="exactly"):
            build(tmp_path, raw_reads=raw)

    def test_an_empty_raw_group_is_left_out(self, tmp_path):  # R1.4
        _, e = build(tmp_path, raw_reads={**RAW, "power_kW": {}})
        assert "power_kW" not in e.evaluate(e.base_request()).row["raw"]

    def test_a_target_in_t_per_year(self, tmp_path):
        assert ev.target_kg_h(settings(target=(80000.0, "t/y"))) == pytest.approx(
            10000.0
        )
        _, e = build(tmp_path, settings_data=settings(target=(80000.0, "t/y")))
        row = e.evaluate(e.base_request()).row
        assert row["raw"]["product"]["benzene_mass_flow_kg_h"] == pytest.approx(TARGET)


class TestSearchIdentity:
    def test_verified_components_match_the_preexisting_search_id(self, monkeypatch):
        answered, frozen = cs4_json(), settings()
        assert (
            ev.search_identity(SHA, answered, frozen).search_id
            == "6dd4436781c91b834aaef6f2bca596d71297d8756b1f0e2f78342223a147179f"
        )
        monkeypatch.setattr(ev, "EVALUATION_CODE_VERSION", "2")
        identity = ev.search_identity(SHA, answered, frozen)
        expected = {
            "evaluation_code_version": "2",
            "manifest_sha256": SHA,
            "settings_identity_sha256": "f2a6576a659fc71a646a84ca7d69ec2f2c04843cc500aac243bc0da286f0708f",
            "variables_sha256": "9662151da82a43dd3988025447af53c38e9b003db2e5095973506adab7e4c92d",
        }
        # These values were recorded using the unmodified E1 v2 function on the
        # fake cs4 input above. The legacy aggregate is pinned independently.
        assert identity.as_dict() == expected
        assert (
            identity.search_id
            == "e428b03acf1458d4206e538bf22ed064087cbdb67dcccc5fe6e5af3c65560fb4"
        )
        assert identity.search_id == ev.search_id(SHA, answered, frozen)
        assert identity == ev.search_identity(SHA, parse_variables(answered), frozen)
        with pytest.raises(AttributeError):
            identity.manifest_sha256 = "f" * 64
        identity.as_dict().clear()
        assert identity.as_dict() == expected

    def test_verified_result_identifies_which_constituent_changed(self, monkeypatch):
        answered, frozen = cs4_json(), settings()
        one = ev.search_identity(SHA, answered, frozen)
        variants = [
            ("manifest_sha256", ev.search_identity("1" * 64, answered, frozen)),
            (
                "variables_sha256",
                ev.search_identity(SHA, cs4_json(H101_Tout=590.0), frozen),
            ),
            (
                "settings_identity_sha256",
                ev.search_identity(SHA, answered, settings(timeout=31)),
            ),
        ]
        monkeypatch.setattr(ev, "EVALUATION_CODE_VERSION", "test-next-version")
        variants.append(
            ("evaluation_code_version", ev.search_identity(SHA, answered, frozen))
        )
        for changed_field, other in variants:
            assert {k for k, v in one.as_dict().items() if other.as_dict()[k] != v} == {
                changed_field
            }
            assert other.search_id != one.search_id
        assert one.evaluation_code_version == "3"

    def test_a_new_frozen_stop_budget_preserves_the_verified_search_identity(self):
        answered, first, later = cs4_json(), settings(budget=400), settings(budget=500)
        assert first["sha256"] != later["sha256"]
        original = ev.search_identity(SHA, answered, first)
        assert original.settings_identity_sha256 != first["sha256"]
        assert ev.search_identity(SHA, answered, later) == original

    def test_planning_or_asserted_old_inputs_do_not_become_verified_evidence(self):
        answered, frozen = cs4_json(), settings()
        sealed = ev.search_identity(SHA, answered, frozen)
        unsealed = {k: v for k, v in frozen.items() if k != "sha256"}
        assert ev.search_id(SHA, answered, unsealed) == sealed.search_id
        with pytest.raises(ev.EvaluatorError, match="not the frozen"):
            ev.search_identity(SHA, answered, unsealed)
        frozen["optimizer"]["solve_budget"]["value"] += 1
        with pytest.raises(ev.EvaluatorError, match="not the frozen"):
            ev.search_identity(SHA, answered, frozen)
        with pytest.raises(TypeError):
            ev.SearchIdentity(**sealed.as_dict())
        with pytest.raises(TypeError):
            ev.SearchIdentity(sealed.search_id)
        with pytest.raises(ev.EvaluatorError, match="does not parse"):
            ev.search_identity(SHA, sealed.as_dict(), settings())
        unanswered = json.loads(CS4_FILE.read_bytes())
        assert len(ev.search_id(SHA, unanswered, settings())) == 64
        with pytest.raises(ev.EvaluatorError, match="not ready"):
            ev.search_identity(SHA, unanswered, settings())
        answered["variables"][0]["initial"] = 700.0
        with pytest.raises(ev.EvaluatorError, match="outside"):
            ev.search_identity(SHA, answered, settings())

    @staticmethod
    def _bound(backend, folder, variables, frozen):
        def never_look_up(*args):
            pytest.fail("identity inspected the simulator")

        return ev.Evaluator(
            session=backend.session(),
            lookup=never_look_up,
            base_case_path=BASE,
            search_folder=folder,
            variables=variables,
            inputs=INPUTS,
            settings=frozen,
            run_id="identity",
            base_case_id="bc-test",
            manifest_sha256=SHA,
            search_settings=SEARCH_SET,
            reporting_settings=REPORTING_SET,
            bed_areas_m2=AREAS,
            reference_flows_kgmole_h=FLOWS,
        )

    def test_bound_e1_carries_identity_without_a_simulator_call(self, tmp_path):
        answered, frozen = cs4_json(), settings()
        original = ev.search_identity(SHA, answered, frozen)
        backend = fake.FakeHysys()
        with self._bound(
            backend, tmp_path, parse_variables(answered), frozen
        ) as evaluator:
            assert evaluator.search_identity == original
            assert evaluator.settings_sha256 == frozen["sha256"]
            with pytest.raises(AttributeError):
                evaluator.search_identity = original
            frozen["optimizer"]["eval_timeout_s"]["value"] = 31
            assert evaluator.search_identity == original
            assert not evaluator.ledger.path.exists()
        assert not backend.calls

    @pytest.mark.parametrize(
        ("repeated_id", "expected", "legacy_digest"),
        [
            (
                "H101_Tout",
                "is used more than once",
                "5b7a198862db0670d20513d1146eec7626d8da3ebfebc9a3c1b653fb944eda0e",
            ),
            (
                "H101_second",
                "write the same handle",
                "4bcb325f2a3d95916eec3a881ecaac04602355b7b01096b1089036da2104b9a9",
            ),
        ],
    )
    def test_verified_inputs_cross_check_public_typed_variables(
        self, tmp_path, monkeypatch, repeated_id, expected, legacy_digest
    ):
        monkeypatch.setattr(ev, "EVALUATION_CODE_VERSION", "2")
        original = parse_variables(cs4_json())
        duplicate = original.variables[0].model_copy(update={"id": repeated_id})
        typed = replace(original, variables=(*original.variables, duplicate))
        frozen = settings()
        backend = fake.FakeHysys()

        assert ev.search_id(SHA, typed, frozen) == legacy_digest
        with pytest.raises(ev.EvaluatorError, match=expected) as on_mapping:
            ev.search_identity(SHA, typed.as_json(), frozen)
        with pytest.raises(ev.EvaluatorError, match=expected) as on_typed:
            ev.search_identity(SHA, typed, frozen)
        with pytest.raises(ev.EvaluatorError, match=expected) as on_bound:
            self._bound(backend, tmp_path, typed, frozen)
        assert str(on_typed.value) == str(on_bound.value) == str(on_mapping.value)
        assert not list(tmp_path.iterdir())
        assert not backend.calls

    @pytest.mark.parametrize("bound", [False, True])
    def test_mutation_between_settings_hashes_uses_the_authenticated_snapshot(
        self, tmp_path, monkeypatch, bound
    ):
        original = parse_variables(cs4_json())
        frozen = settings()
        expected = ev.search_identity(SHA, original, frozen)
        new = ev.search_identity(SHA, original, settings(timeout=31.0))
        backend = fake.FakeHysys()

        def mutate_after_full_hash(snapshot):
            digest = settings_sha256(snapshot)
            frozen["optimizer"]["eval_timeout_s"]["value"] = 31.0
            return digest

        monkeypatch.setattr(ev, "settings_sha256", mutate_after_full_hash)
        if bound:
            with self._bound(backend, tmp_path, original, frozen) as evaluator:
                assert evaluator.search_identity == expected
                assert evaluator.settings_sha256 == frozen["sha256"]
                assert evaluator._eval_timeout_s == 30.0
                assert not evaluator.ledger.path.exists()
        else:
            assert ev.search_identity(SHA, original, frozen) == expected
        assert not backend.calls
        assert ev.search_id(SHA, original, frozen) == new.search_id
        with pytest.raises(ev.EvaluatorError, match="not the frozen"):
            ev.search_identity(SHA, original, frozen)

    def test_bound_reads_the_same_variables_snapshot_as_identity(self, tmp_path):
        original = parse_variables(cs4_json())
        candidates = list(original.variables)
        supplied = replace(
            original,
            variables=candidates,
            structural_tier=list(original.structural_tier),
        )
        backend = fake.FakeHysys()
        with self._bound(backend, tmp_path, supplied, settings()) as evaluator:
            base = dict(evaluator.base_request().x)
            candidates.clear()
            assert evaluator.base_request().x == base
            assert evaluator.search_identity == ev.search_identity(
                SHA, original, settings()
            )
        assert not backend.calls

    def test_it_is_deterministic_and_moves_with_each_part(self):
        data, s = cs4_json(), settings()
        one = ev.search_id(SHA, data, s)
        assert one == ev.search_id(SHA, json.loads(json.dumps(data)), s)
        assert one == ev.search_id(SHA, parse_variables(data), s)  # R2.1
        assert ev.search_id("1" * 64, data, s) != one
        assert ev.search_id(SHA, cs4_json(H101_Tout=590.0), s) != one
        assert ev.search_id(SHA, data, settings(timeout=31.0)) != one
        assert ev.search_id(SHA, data, settings(budget=500)) == one  # a stop limit

    def test_the_list_left_out_is_fixed_in_code(self):
        # schemas section 12: "The list is fixed in code at M2 by this test."
        assert SEARCH_IDENTITY_EXCLUDED == (
            "run.run_name",
            "run.notes",
            "run.answers_file",
            "run.weights",
            "economics.n_payback",
            "economics.payback_charge",
            "economics.sensitivity",
            "economics.reference_carbon_prices",
            "optimizer.solve_budget",
            "optimizer.stopping.hv_plateau_pct",
            "optimizer.stopping.hv_window",
            "workbook",
            "workbook_sha256",
            "read_at",
            "sha256",
        )
        # every key E1 reads is in the identity, except the budget, which only ends a search
        left_out = [k for k in ev.SETTINGS_READ if not in_search_identity(k)]
        assert left_out == ["optimizer.solve_budget"]


# -- tests ported from the review's R1 (i_e1_review_note.md) --------------------------------


def _r1_unknown_stream():
    """A stream the fake does not serve, whose Temperature reads unknown (-32767)."""

    class Variable:
        IsKnown = False

        def GetValue(self, unit):  # noqa: N802 - the COM name
            return fake.UNKNOWN

    class Stream:
        Temperature = Variable()

    return Stream()


def _r1_drifting_stream():
    """A stream whose temperature moves at every read: two snapshots never agree, so the
    wait for quiescence never ends by itself."""
    reads = [0]

    class Variable:
        IsKnown = True

        def GetValue(self, unit):  # noqa: N802
            reads[0] += 1
            return 600.0 + reads[0]

    class Stream:
        @property
        def Temperature(self):  # noqa: N802
            return Variable()

    return Stream()


def _r1_run_raises(backend):
    """The stand-in lookup (beds wrapped) with every column flowsheet's ``Run()`` raising a
    COM error (E_FAIL) at once; every other get and put reaches the fake's object."""
    inner = stand_in(backend)

    class Proxy:
        def __init__(self, obj) -> None:
            object.__setattr__(self, "_inner", obj)

        def __getattr__(self, name):
            return getattr(self._inner, name)

        def __setattr__(self, name, value) -> None:
            setattr(self._inner, name, value)

        def Run(self):  # noqa: N802
            raise fake.hysys_error(fake.E_FAIL)

    def lookup(word, name):
        obj = inner(word, name)
        return Proxy(obj) if word == "column_flowsheet" else obj

    return lookup


def _r1_flags_false_at(calls, after: float) -> float:
    """The time of the first poll at or after ``after`` whose ``IsSolving`` and then the
    column's ``SolvingStatus`` read False (the fake records a read after its cost)."""
    reads = [c for c in calls if c.kind == "read" and c.t >= after]
    for i, c in enumerate(reads[:-1]):
        if c.member == "IsSolving" and c.value is False:
            nxt = reads[i + 1]
            if nxt.member == "SolvingStatus" and nxt.value is False:
                return nxt.t
    raise AssertionError("no all-False poll")


def _r1_row_keys(origin: str) -> list[str]:
    """A row's keys in order: schemas section 7's (``verifies`` on a check row), then the
    code-side slots in the order of CODE_SIDE_SLOTS (``warm_start_noise`` on a drift check
    only; ``e2_flags`` last, second task point 1)."""
    keys = ["eval_id", "run_id", "base_case_id", "manifest_sha256", "origin"]
    if origin in ev.CHECK_ORIGINS:
        keys.append("verifies")
    keys += [
        "x",
        "gate",
        "recovery_rung",
        "n_solves",
        "solve_s",
        "acq_s",
        "scale_factor",
        "raw",
        "e2_breakdown",
        "metrics",
        "derived",
        "tolerances",
        "settings_sha256",
        "evaluator_inputs_sha256",
    ]
    if origin == "drift_check":
        keys.append("warm_start_noise")
    return keys + ["e2_flags", "recovery"]


# -- point 1: the raw reads join the gate's snapshot ---------------------------------------


class TestPortR1RawReads:
    def test_an_unknown_raw_read_gives_sentinel(self, tmp_path):
        """R1: test_p1_an_unknown_raw_read_gives_sentinel."""
        raw = {
            **RAW,
            "bed_T_out_C": {
                **RAW["bed_T_out_C"],
                "V-101": Read(
                    object="stream", name="V-101 Vent", member="Temperature", unit="C"
                ),
            },
        }
        vent = {("stream", "V-101 Vent"): _r1_unknown_stream()}
        _, e = build(tmp_path, lookup=lambda b: stand_in(b, extra=vent), raw_reads=raw)
        row = e.evaluate(e.base_request()).row
        assert row["gate"]["status"] == "failed"
        assert row["gate"]["failure_label"] == "sentinel"
        unknown = row["gate"]["hidden"]["unknown"]
        assert {"object": "stream", "name": "V-101 Vent", "member": "Temperature"} in (
            unknown
        )
        assert row["raw"] is None and row["scale_factor"] is None

    def test_reflux_ratio_cannot_be_given_a_read_yet(self, tmp_path):
        """R1: test_p5_reflux_ratio_cannot_be_given_a_read (R1.6, kept as a gap for session
        K: the group stands in RAW_GROUPS, but no member of the scaling's table reads it)."""
        raw = {
            **RAW,
            "reflux_ratio": {
                "T-101": Read(
                    object="operation",
                    name="T-101",
                    member="RefluxRatioValue",
                    unit="-",
                )
            },
        }
        assert "reflux_ratio" in ev.RAW_GROUPS
        with pytest.raises(
            ev.EvaluatorError, match="'RefluxRatioValue' is not exactly a name"
        ):
            build(tmp_path, raw_reads=raw)


# -- point 2: check rows and their subjects --------------------------------------------------


class TestPortR1CheckRows:
    def test_check_subjects(self, tmp_path):
        """R1: test_p2_check_subjects. An eps_pair checks base, screening or init; a drift
        check base, init or densify; a verify any search row."""
        _, e = build(tmp_path)
        e.evaluate(e.base_request())
        init = e.evaluate(moved(e, origin="init", H101_Tout=630.0)).row["eval_id"]
        densify = e.evaluate(moved(e, origin="densify", H101_Tout=631.0)).row["eval_id"]
        scr = e.evaluate(moved(e, origin="screening", H101_Tout=632.0)).row["eval_id"]
        with pytest.raises(ev.EvaluatorError, match="origin"):
            e.evaluate(e.check_request("eps_pair", densify))
        with pytest.raises(ev.EvaluatorError, match="origin"):
            e.evaluate(e.check_request("drift_check", scr))
        assert not e.evaluate(e.check_request("eps_pair", scr)).served
        assert not e.evaluate(e.check_request("drift_check", init)).served
        assert not e.evaluate(e.check_request("verify", densify)).served

    def test_a_check_row_is_not_held_to_the_current_bounds(self, tmp_path):
        """R1: test_p2_a_check_row_is_not_held_to_the_current_bounds; the first Evaluator
        is closed before the second opens the folder (second task, point 4)."""
        folder = tmp_path / "search"
        _, wide = build(tmp_path, data=cs4_json(H101_Tout=500.0), folder=folder)
        wide.evaluate(wide.base_request())
        out = wide.evaluate(moved(wide, H101_Tout=550.0)).row["eval_id"]
        wide.close()
        _, narrow = build(tmp_path, folder=folder)  # the default box: 580 to 640
        row = narrow.evaluate(narrow.check_request("verify", out)).row
        assert row["origin"] == "verify" and row["verifies"] == out
        assert row["x"]["H101_Tout"] == 550.0
        with pytest.raises(ev.EvaluatorError, match="outside"):
            narrow.evaluate(moved(narrow, H101_Tout=550.0))  # a search row is
        narrow.close()

    def test_acq_s_is_taken_on_a_check_row(self, tmp_path):
        """R1: test_p2_acq_s_is_taken_on_a_check_row."""
        _, e = build(tmp_path)
        e.evaluate(e.base_request())
        request = ev.Request(
            x=e.base_request().x, origin="verify", verifies=1, acq_s=3.0
        )
        row = e.evaluate(request).row
        assert row["acq_s"] == 3.0 and lines(e)[-1]["acq_s"] == 3.0


# -- point 3: identity and lookup ------------------------------------------------------------


class TestPortR1Lookup:
    def test_a_stored_timeout_row_is_served_as_stored(self, tmp_path):
        """R1: test_p3_a_stored_timeout_row_is_served_as_stored."""
        backend, e = build(
            tmp_path,
            regions=(region("slow_settle"),),
            settings_data=settings(timeout=5.0),
        )
        first = e.evaluate(e.base_request())
        assert first.row["gate"]["failure_label"] == "timeout"
        solves, text = len(backend.solves()), e.ledger.path.read_bytes()
        again = e.evaluate(e.base_request())
        assert again.served and again.row == first.row
        assert len(backend.solves()) == solves and e.ledger.path.read_bytes() == text

    def test_the_search_key_leaves_the_origin_out_and_compares_after_float(
        self, tmp_path
    ):
        """R1: test_p3_the_search_key_leaves_the_origin_out_and_compares_after_float."""
        _, e = build(tmp_path)
        base = e.evaluate(e.base_request()).row
        hit = e.evaluate(moved(e, origin="densify"))
        assert hit.served and hit.row["origin"] == "base"
        assert hit.row["eval_id"] == base["eval_id"]
        ints = {
            k: (int(v) if float(v).is_integer() else v) for k, v in base["x"].items()
        }
        assert any(isinstance(v, int) for v in ints.values())
        assert e.evaluate(ev.Request(x=ints, origin="screening")).served
        assert len(lines(e)) == 1  # a hit writes nothing


# -- point 4: the ledger writer ----------------------------------------------------------------


class TestPortR1Ledger:
    def test_eval_id_is_the_largest_plus_one(self, tmp_path):
        """R1: test_p4_eval_id_is_the_largest_plus_one; the first Evaluator is closed
        before the second opens the folder (second task, point 4)."""
        _, e = build(tmp_path)
        row = e.evaluate(e.base_request()).row
        e.close()
        other = dict(
            row, eval_id=7, x=dict(row["x"], H101_Tout=633.0), origin="screening"
        )
        with open(e.ledger.path, "ab") as handle:
            handle.write((json.dumps(other, separators=(",", ":")) + "\n").encode())
        _, again = build(tmp_path)
        assert again.ledger.next_eval_id() == 8
        assert again.evaluate(moved(again, H101_Tout=630.0)).row["eval_id"] == 8
        assert [r["eval_id"] for r in lines(again)] == [1, 7, 8]
        again.close()

    def test_one_compact_ascii_line_flushed_and_fsynced(self, tmp_path, monkeypatch):
        """R1: test_p4_one_compact_line_flushed_and_fsynced, with the line now ASCII JSON
        (i_interface_change.md, section 3, item 11). A COM error's message (the fake's
        strerror) is not ASCII, so its row shows the escaping."""
        synced = []
        real = os.fsync

        def fsync(fd):
            synced.append(fd)
            real(fd)

        monkeypatch.setattr(os, "fsync", fsync)
        _, e = build(tmp_path, data=cs4_json(H101_Tout=-300.0))
        row = e.evaluate(e.base_request()).row
        line = json.dumps(
            row, ensure_ascii=True, allow_nan=False, separators=(",", ":")
        )
        assert e.ledger.path.read_bytes() == (line + "\n").encode("ascii")
        assert len(synced) == 1
        failed = e.evaluate(moved(e, H101_Tout=-280.0)).row  # below absolute zero
        assert not failed["gate"]["hidden"]["com_error"]["message"].isascii()
        second = json.dumps(
            failed, ensure_ascii=True, allow_nan=False, separators=(",", ":")
        )
        assert e.ledger.path.read_bytes() == (line + "\n" + second + "\n").encode(
            "ascii"
        )
        assert len(synced) == 2  # one per append


# -- point 5: the row ------------------------------------------------------------------------------


class TestPortR1RowShape:
    def test_fields_in_order_and_null_blocks(self, tmp_path):
        """R1: test_p5_fields_in_order_and_null_blocks, with the code-side slot e2_flags
        last (second task, point 1) and no engine: the E2 blocks and the drift test stay
        null (second task, point 2: nothing was tested)."""
        _, e = build(tmp_path)
        row = e.evaluate(e.base_request()).row
        assert list(row) == _r1_row_keys("base")
        assert row["e2_breakdown"] is None and row["metrics"] is None
        assert row["derived"] is None and row["e2_flags"] is None
        assert tuple(row["gate"]) == gate.RECORD_KEYS
        check = e.evaluate(e.check_request("drift_check", 1)).row
        keys = list(check)
        assert keys == _r1_row_keys("drift_check")
        assert keys[keys.index("tolerances") + 1 :] == list(ev.CODE_SIDE_SLOTS)
        assert check["warm_start_noise"] is None
        assert list(lines(e)[-1]) == keys


class TestPortR1SolveTime:
    """Point 5 (a): solve_s is the flag waits after the release and after each
    ``cf.Run()``, a timed-out one counted to its deadline, the confirmations left out."""

    def test_a_healthy_point_counts_from_the_release_to_the_flags(self, tmp_path):
        """R1: test_p5_solve_s_of_a_healthy_point_is_release_to_flags_false."""
        backend, e = build(tmp_path)
        backend.record_reads = True
        row = e.evaluate(e.base_request()).row
        (release,) = [c for c in backend.calls if c.kind == "release"]
        expected = _r1_flags_false_at(backend.calls, release.t) - release.t
        assert row["n_solves"] == 1
        assert row["solve_s"] == pytest.approx(expected, abs=1e-9)

    def test_a_column_run_adds_its_time_until_its_flags_read_false(self, tmp_path):
        """R1: test_p5_solve_s_adds_the_run_until_its_flags_read_false."""
        backend, e = build(tmp_path, regions=(region("column_cap"),))
        backend.record_reads = True
        row = e.evaluate(e.base_request()).row
        (release,) = [c for c in backend.calls if c.kind == "release"]
        first = _r1_flags_false_at(backend.calls, release.t) - release.t
        (run,) = [c for c in backend.calls if c.kind == "solve" and c.member == "Run"]
        started = max(  # the read of CfsConverged that sent E1 to Run()
            c.t
            for c in backend.calls
            if c.kind == "read"
            and c.member == "CfsConverged"
            and c.value is False
            and c.t <= run.t
        )
        second = _r1_flags_false_at(backend.calls, run.t) - started
        assert row["n_solves"] == 1
        assert row["solve_s"] == pytest.approx(first + second, abs=1e-9)

    def test_a_timed_out_attempt_counts_to_its_own_deadline(self, tmp_path):
        """R1: test_p5_a_timed_out_attempt_counts_to_its_deadline (R1.1, fixed): each
        attempt exactly from its release to its deadline, the mean over the two."""
        backend, e = build(
            tmp_path,
            regions=(region("slow_settle"),),
            settings_data=settings(timeout=5.0),
        )
        row = e.evaluate(e.base_request()).row
        assert row["gate"]["failure_label"] == "timeout" and row["n_solves"] == 2
        releases = [c.t for c in backend.calls if c.kind == "release"]
        deadlines = [
            t.due for t in backend.clock.timers if t.seconds == 5.0 and t.fired
        ]
        assert len(releases) == len(deadlines) == 2
        expected = math.fsum(d - r for d, r in zip(deadlines, releases)) / 2
        assert row["solve_s"] == pytest.approx(expected, abs=1e-6)

    def test_a_com_error_after_the_release_keeps_the_confirmation_out(self, tmp_path):
        """R1: test_p5_a_com_error_after_the_release_keeps_the_confirmation_out (fixed,
        i_interface_change.md section 3, item 16): a Run() that raises at once adds
        nothing, and the confirmation before it is not counted."""
        backend, e = build(
            tmp_path, regions=(region("column_cap"),), lookup=_r1_run_raises
        )
        backend.record_reads = True
        row = e.evaluate(e.base_request()).row
        assert row["gate"]["failure_label"] == "com_error"
        assert row["gate"]["hidden"]["com_error"]["step"] == "solve"
        (release,) = [c for c in backend.calls if c.kind == "release"]
        flags = _r1_flags_false_at(backend.calls, release.t) - release.t
        cfs = [
            c for c in backend.calls if c.kind == "read" and c.member == "CfsConverged"
        ]
        run_start = cfs[-1].t  # the read that sent E1 to Run(), which raised at once
        confirmation = run_start - release.t - flags
        assert confirmation >= ev.QUIESCENCE_POLL_S  # what the old count took in
        assert row["n_solves"] == 1
        assert row["solve_s"] == pytest.approx(flags, abs=1e-9)


# -- point 7: quiescence ------------------------------------------------------------------------


class TestPortR1Quiescence:
    def test_a_write_that_raised_gets_its_row_with_no_release_and_no_read(
        self, tmp_path
    ):
        """R1: test_p7_a_write_that_raised_gets_its_row_with_no_release_and_no_read."""
        backend, e = build(tmp_path, data=cs4_json(H101_Tout=-300.0))
        e.evaluate(e.base_request())
        backend.record_reads = True
        mark = len(backend.calls)
        row = e.evaluate(moved(e, H101_Tout=-280.0)).row  # below absolute zero
        after = backend.calls[mark:]
        assert row["gate"]["failure_label"] == "com_error"
        assert row["gate"]["hidden"]["com_error"]["step"] == "write"
        assert [c.kind for c in after if c.kind in ("release", "read", "solve")] == []
        assert row["n_solves"] == 0 and row["solve_s"] is None
        assert lines(e)[-1] == row
        before = opens(backend)
        assert e.evaluate(moved(e, H101_Tout=630.0)).row["gate"]["status"] == "ok"
        assert opens(backend) == before + 1  # base.hsc reopened before the next point

    def test_the_poll_is_half_a_second(self, tmp_path):
        """R1: test_p7_the_poll_is_half_a_second."""
        slept = []

        def lookup(b):
            real = b.clock.sleep

            def sleep(seconds):
                slept.append(seconds)
                real(seconds)

            b.clock.sleep = sleep  # build() reads it after this hook, as E1's sleep
            return stand_in(b)

        _, e = build(tmp_path, regions=(region("slow_settle"),), lookup=lookup)
        assert e.evaluate(e.base_request()).row["gate"]["status"] == "ok"
        assert slept and set(slept) == {ev.QUIESCENCE_POLL_S}

    def test_a_wait_that_never_settles_ends_at_its_deadline_even_if_the_kill_fails(
        self, tmp_path
    ):
        """R1: test_p7_a_wait_that_never_settles_ends_at_the_deadline_even_if_the_kill_fails
        (R1.2, fixed, i_interface_change.md section 3, item 9): E1 stops polling at its
        deadline, and the session's SessionError is the error exit (no row)."""
        timeout = 30.0
        slept_after_due = []

        def lookup(b):
            b.table.kill = lambda pid, started: False  # the kill is refused
            real = b.clock.sleep

            def sleep(seconds):
                if any(t.seconds == timeout and t.fired for t in b.clock.timers):
                    slept_after_due.append(seconds)
                    if len(slept_after_due) > 200:
                        raise RuntimeError(
                            "E1 is still polling 100 s after its deadline"
                        )
                real(seconds)

            b.clock.sleep = sleep  # E1's sleep; the session keeps the clock's own
            outlet = {("stream", "R-101 Bed 1 Outlet"): _r1_drifting_stream()}
            return stand_in(b, extra=outlet)

        _, e = build(tmp_path, lookup=lookup, settings_data=settings(timeout=timeout))
        with pytest.raises(SessionError) as raised:
            e.evaluate(e.base_request())
        assert not isinstance(raised.value, SessionTimeout)
        assert len(slept_after_due) <= 1
        assert not e.ledger.path.exists()


# -- tests ported from the review's R2 (i_e1_review_note.md) --------------------------------


def _r2_starts(backend) -> int:
    """The HYSYS starts the fake has seen (build's own and every restart's)."""
    return sum(c.kind == "start" for c in backend.calls)


def _r2_expected_s(backend) -> tuple[float, float]:
    """s from the fake's own state, not from the snapshot: the benzene recovered is
    T101_rec x conversion x 108.7 kgmole/h (fake_hysys._flows, stream 'Benzene')."""
    rec = backend.x["T101_rec"] * backend.state.conversion * fake.TOLUENE_FEED_KGMOLE_H
    return TARGET / (rec * fake.MOLECULAR_WEIGHTS["Benzene"]), rec


class _r2_Proxy:
    """A stand-in over one fake object: named members overridden, the rest passed on."""

    def __init__(self, obj, **override):
        object.__setattr__(self, "_obj", obj)
        object.__setattr__(self, "_override", override)

    def __getattr__(self, name):
        if name in self._override:
            return self._override[name](self._obj)
        return getattr(self._obj, name)

    def __setattr__(self, name, value):
        setattr(self._obj, name, value)


def _r2_negative_product_lookup(backend):
    """The beds' stand-in lookup with the product's benzene flow negated and S16's raised
    by twice as much, so that the mass balance stays closed and stage 1 passes (the gate's
    no_product tests == 0 only): E1 must find no scale factor (point 8)."""
    base = stand_in(backend)

    def lookup(word, name):
        obj = base(word, name)
        if word == "stream" and name == "Benzene":

            def flows(o):
                v = list(o.ComponentMolarFlowValue)
                v[3] = -v[3]
                return tuple(v)

            return _r2_Proxy(obj, ComponentMolarFlowValue=flows)
        if word == "stream" and name == "S16":

            def flows16(o):
                b = backend.lookup("stream", "Benzene").ComponentMolarFlowValue[3]
                v = list(o.ComponentMolarFlowValue)
                v[3] = v[3] + 2 * b
                return tuple(v)

            return _r2_Proxy(obj, ComponentMolarFlowValue=flows16)
        return obj

    return lookup


def _r2_arm_at_gate(backend, evaluator, where: str) -> None:
    """Stall ``where`` only inside E1's gate step (the read under read_guard)."""
    original = evaluator._gate

    def gate_step():
        backend.stall = where
        try:
            return original()
        finally:
            backend.stall = None

    evaluator._gate = gate_step


def _r2_busy_at_first_gate(backend, evaluator) -> list[dict]:
    """At E1's first gate step the solver reads busy for 5 s more, so that the gate's read
    gives the label ``timeout`` with no kill (solver_idle False); returns the records of
    every gate step."""
    original = evaluator._gate
    records: list[dict] = []

    def gate_step():
        if not records:
            backend.state.settles_at = backend.clock.now + 5.0
        out = original()
        records.append(out[0])
        return out

    evaluator._gate = gate_step
    return records


_r2_VENT_FLOW = 0.02  # kgmole/h, a fixture of this file


class _r2_VentFlow:
    """A RealVariable stand-in: known, read in kgmole/h."""

    def __init__(self, value):
        self.value = value

    @property
    def IsKnown(self):  # noqa: N802 - the COM name
        return True

    def GetValue(self, unit):  # noqa: N802
        assert unit == "kgmole/h"
        return self.value


class _r2_Vent:
    """V-101 Vent, an object the fake does not serve (a completion outlet)."""

    @property
    def MolarFlow(self):  # noqa: N802
        return _r2_VentFlow(_r2_VENT_FLOW)


_r2_OUTLET = {
    "id": "outlet_V101_Vent",
    "kind": "outcome",
    "type": "upper_limit",
    "class": "measurable",
    "read": {
        "object": "stream",
        "name": "V-101 Vent",
        "member": "MolarFlow",
        "unit": "kgmole/h",
    },
    "limit": {"value": 0.5, "unit": "kgmole/h"},
    "source": "a test entry",
    "slack_scale": {"value": 0.5, "unit": "kgmole/h", "from": "the limit itself"},
}


# -- point 8: the closed member table ---------------------------------------------------------


class TestPortR2MemberTable:
    def test_an_outcome_read_member_with_text_after_it_is_refused_at_build(
        self, tmp_path
    ):
        # R2.2: the old code checked the leading identifier only, so it built, and its
        # first evaluate raised AttributeError; now refused when the Evaluator is built
        entry = copy.deepcopy(FLOW_ENTRY)
        entry["read"]["member"] = "MolarFlow (the product draw)"
        with pytest.raises(ev.EvaluatorError, match="exactly"):
            build(tmp_path, data=with_entries(cs4_json(), entry))
        _, e = build(tmp_path)  # the refused constructor holds no lock on the folder
        e.close()

    def test_an_outcome_read_outside_the_table_is_refused_at_build(self, tmp_path):
        entry = copy.deepcopy(FLOW_ENTRY)
        entry["id"] = "benzene_mass_density"
        entry["read"]["member"] = "MassDensity"
        entry["read"]["unit"] = "kg/m3"
        entry["limit"] = {"value": 1000.0, "unit": "kg/m3"}
        entry["slack_scale"] = {"value": 100.0, "unit": "kg/m3", "from": "a fixture"}
        with pytest.raises(ev.EvaluatorError, match="extensive or intensive table"):
            build(tmp_path, data=with_entries(cs4_json(), entry))

    def test_a_raw_read_outside_the_table_is_refused_at_build(self, tmp_path):
        raw = {
            "reflux_ratio": {
                "T-101": Read(
                    object="column_flowsheet",
                    name=fake.COLUMN,
                    member="RefluxRatio",
                    unit="-",
                )
            }
        }
        with pytest.raises(ev.EvaluatorError, match="extensive or intensive table"):
            build(tmp_path, raw_reads=raw)

    def test_a_null_slack_is_kept_as_the_gate_gives_it(self, tmp_path):
        # Heated Feed holds no benzene on the fake (feed = (tol, 4.84 tol, 50, 0)):
        # a ratio over that denominator cannot be computed.
        entry = {
            "id": "zero_denominator",
            "kind": "outcome",
            "type": "ratio_limit",
            "class": "measurable",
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
                    "components": ["Benzene"],
                },
                "unit": "mol/mol",
            },
            "limit": {"min": 5, "unit": "mol/mol"},
            "source": "a test entry",
            "slack_scale": {"value": 5, "unit": "mol/mol", "from": "the limit itself"},
        }
        _, e = build(tmp_path, data=with_entries(cs4_json(), entry))
        row = e.evaluate(e.base_request()).row
        record = row["gate"]
        assert record["status"] == "ok" and record["failure_label"] is None
        assert record["slacks"]["zero_denominator"] is None
        assert record["scaled_slacks"]["zero_denominator"] is None
        assert record["slack_errors"]["zero_denominator"]
        assert row["raw"] is not None and math.isfinite(row["scale_factor"])
        assert lines(e) == [row]


# -- point 8: the exact scaling ------------------------------------------------------------------


class TestPortR2Scaling:
    def test_s_and_every_slack_against_the_fakes_own_state(self, tmp_path):
        data = with_entries(cs4_json(), dict(DUTY_ENTRY), dict(FLOW_ENTRY))
        backend, e = build(tmp_path, data=data)
        row = e.evaluate(e.base_request()).row
        assert row["gate"]["status"] == "ok"
        s, rec = _r2_expected_s(backend)
        assert row["scale_factor"] == pytest.approx(s, rel=1e-12)
        assert row["gate"]["hidden"]["product_flow_kgmole_h"] == pytest.approx(
            rec, rel=1e-12
        )
        slacks, scaled = row["gate"]["slacks"], row["gate"]["scaled_slacks"]
        duty = backend.duty("Q-H-101")
        assert slacks["duty_H101"] == pytest.approx(s * duty, rel=1e-12)
        assert scaled["duty_H101"] == pytest.approx(s * duty / 8400.0, rel=1e-12)
        slip = rec * (1 - fake.PURITY_GOAL) / fake.PURITY_GOAL
        assert slacks["benzene_flow_max"] == pytest.approx(
            1000.0 - s * (slip + rec), rel=1e-12
        )
        assert scaled["benzene_flow_max"] == pytest.approx(
            (1000.0 - s * (slip + rec)) / 1000.0, rel=1e-12
        )
        # intensive: unchanged by s
        t1 = backend.temperature("R-101 Bed 1 Outlet")
        assert slacks["reactor_bed1_T_max"] == pytest.approx(655.0 - t1, rel=1e-12)
        assert scaled["reactor_bed1_T_max"] == pytest.approx(
            (655.0 - t1) / 10.0, rel=1e-12
        )
        # a ratio of one extensive member: s cancels (4.84 tol / tol)
        assert slacks["h2_ratio"] == pytest.approx(4.84 - 5.0, rel=1e-9)
        assert scaled["h2_ratio"] == pytest.approx((4.84 - 5.0) / 5.0, rel=1e-9)
        # raw: extensive x s, intensive unchanged; beds = written x s
        raw = row["raw"]
        assert raw["duties_kW"]["H-101"] == pytest.approx(s * duty, rel=1e-12)
        assert raw["duties_kW"]["T-101/reb"] == pytest.approx(
            s * backend.duty("Q-Reboiler"), rel=1e-12
        )
        assert raw["bed_T_out_C"]["R-101 Bed 1"] == pytest.approx(t1, rel=1e-12)
        assert raw["bed_volumes_m3"] == pytest.approx(
            {"R-101 Bed 1": 29.82 * s, "R-101 Bed 2": 11.19 * s}, rel=1e-12
        )
        assert raw["product"]["benzene_mass_flow_kg_h"] == pytest.approx(
            TARGET, rel=1e-12
        )
        assert raw["product"]["x_benzene"] == pytest.approx(
            rec / (rec + slip), rel=1e-12
        )

    def test_an_outlet_read_through_a_stand_in(self, tmp_path):
        # point 14: an object the fake does not serve, through a stand-in lookup; point 8:
        # its raw flow and its slack scale by s
        raw = {
            **RAW,
            "outlet_flows_kgmole_h": {
                "V-101/vent": Read(
                    object="stream",
                    name="V-101 Vent",
                    member="MolarFlow",
                    unit="kgmole/h",
                )
            },
            "power_kW": {
                "C-101A/B": Read(
                    object="energy_stream",
                    name="Q-C-101AB",
                    member="HeatFlow",
                    unit="kW",
                )
            },
        }
        backend, e = build(
            tmp_path,
            data=with_entries(cs4_json(), dict(_r2_OUTLET)),
            lookup=lambda b: stand_in(b, extra={("stream", "V-101 Vent"): _r2_Vent()}),
            raw_reads=raw,
        )
        row = e.evaluate(e.base_request()).row
        assert row["gate"]["status"] == "ok"
        s, _ = _r2_expected_s(backend)
        assert row["scale_factor"] == pytest.approx(s, rel=1e-12)
        assert row["raw"]["outlet_flows_kgmole_h"]["V-101/vent"] == pytest.approx(
            _r2_VENT_FLOW * s
        )
        assert row["raw"]["power_kW"]["C-101A/B"] == pytest.approx(180.0 * s)
        assert row["gate"]["slacks"]["outlet_V101_Vent"] == pytest.approx(
            0.5 - _r2_VENT_FLOW * s
        )
        assert row["gate"]["scaled_slacks"]["outlet_V101_Vent"] == pytest.approx(
            (0.5 - _r2_VENT_FLOW * s) / 0.5
        )


class TestPortR2NoProduct:
    def test_a_negative_product_flow_is_no_product_with_no_s_and_no_slacks(
        self, tmp_path
    ):
        data = with_entries(cs4_json(), dict(DUTY_ENTRY))
        _, e = build(tmp_path, data=data, lookup=_r2_negative_product_lookup)
        row = e.evaluate(e.base_request()).row
        record = row["gate"]
        assert record["status"] == "failed" and record["failure_label"] == "no_product"
        assert record["hidden"]["product_flow_kgmole_h"] < 0
        assert record["slacks"] is None and record["scaled_slacks"] is None
        assert record["slack_errors"] is None
        assert row["scale_factor"] is None and row["raw"] is None
        assert lines(e) == [row]

    def test_after_a_negative_flow_row_the_next_point_reopens(self, tmp_path):
        # point 10: "a negative-flow no_product included"
        backend, e = build(tmp_path, lookup=_r2_negative_product_lookup)
        first = e.evaluate(e.base_request()).row
        assert first["gate"]["failure_label"] == "no_product"
        before = opens(backend)
        e.evaluate(moved(e, H101_Tout=630.0))
        assert opens(backend) == before + 1


# -- point 9: time -------------------------------------------------------------------------------


class TestPortR2Time:
    def test_the_deadlines_stand_in_one_place(self, tmp_path):
        _, e = build(tmp_path, settings_data=settings(timeout=17.0))
        assert e._deadline_s("solve") == e._deadline_s("read") == 17.0
        assert e._deadline_s("save") == 17.0
        assert e._deadline_s("reopen") == e.session.open_timeout_s

    def test_a_timeout_at_the_gate_read_restarts_retries_once_then_timeout(
        self, tmp_path
    ):
        backend, e = build(tmp_path)
        _r2_arm_at_gate(backend, e, "material_stream.ComponentMolarFlowValue")
        row = e.evaluate(e.base_request()).row
        assert row["gate"]["failure_label"] == "timeout"
        assert row["gate"]["hidden"]["timeout"] is True
        assert len(backend.table.killed) == 2  # one kill per attempt
        assert _r2_starts(backend) == 2  # build's start and the one restart
        # no completed_solve after a gate read with a timeout label
        assert e.session.restarts_without_solve == 1
        assert lines(e) == [row]

    @pytest.mark.parametrize("origin", ["verify", "screening"])
    def test_a_timed_out_verify_is_not_tried_again_and_a_search_row_is(
        self, tmp_path, origin
    ):
        """Amendment 180, 180.5, item 2 (R1): a verify solve of F1 that times out gives its
        failed row after one try, with one kill and no restart, so a row of k such points in
        F1 uses k - 1 restarts in place of 2k - 1; a search row keeps its second try (B7),
        after one restart. Failing first for a verify: it was tried twice."""
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        backend.stall = "solver.CanSolve"  # every try's hold times out
        if origin == "verify":
            request = e.check_request("verify", 1)
        else:
            request = moved(e, origin, H101_Tout=631.0)
        starts = _r2_starts(backend)
        row = e.evaluate(request).row
        tries = 1 if origin == "verify" else 2
        assert row["origin"] == origin and row["gate"]["failure_label"] == "timeout"
        assert len(backend.table.killed) == tries  # one kill per try
        assert _r2_starts(backend) == starts + tries - 1  # one restart per retry
        assert e.session.restarts_without_solve == tries - 1
        assert lines(e)[-1] == row

    def test_a_failed_label_other_than_timeout_still_completes_a_solve(self, tmp_path):
        _, e = build(tmp_path, regions=(region("column_cap"),))
        e.session.restarts_without_solve = 2
        row = e.evaluate(e.base_request()).row
        assert row["gate"]["failure_label"] == "column_unconverged"
        assert e.session.restarts_without_solve == 0

    def test_a_timeout_raised_by_restart_is_the_error_exit(self, tmp_path, monkeypatch):
        # interface change 3.8 (R3.7): a reopen after E1's own restart that times out
        backend, e = build(tmp_path)
        backend.stall = "solver.CanSolve"  # the first attempt's hold times out

        def restart():
            raise SessionTimeout("the restart's reopen outlasted open_timeout_s")

        monkeypatch.setattr(e.session, "restart", restart)
        with pytest.raises(SessionError) as info:
            e.evaluate(e.base_request())
        assert not isinstance(info.value, SessionTimeout)
        assert not e.ledger.path.exists() or lines(e) == []

    def test_another_error_of_restart_propagates(self, tmp_path, monkeypatch):
        backend, e = build(tmp_path)
        backend.stall = "solver.CanSolve"

        def restart():
            raise StartRefused("the start check refused")

        monkeypatch.setattr(e.session, "restart", restart)
        with pytest.raises(StartRefused):
            e.evaluate(e.base_request())
        assert not e.ledger.path.exists() or lines(e) == []

    def test_a_verify_save_that_times_out_is_a_timeout_row_with_no_file(self, tmp_path):
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        backend.stall = "simulation_case.SaveAs"
        row = e.evaluate(e.check_request("verify", 1)).row
        assert row["gate"]["failure_label"] == "timeout"
        assert len(backend.table.killed) == 1  # F1's verify: one try (180.5, item 2)
        saved = str((tmp_path / "search" / ev.VERIFIED_DIR / "1.hsc").resolve())
        assert saved not in backend.files
        assert [r["eval_id"] for r in lines(e)] == [1, 2]

    def test_a_timeout_label_with_no_kill_is_retried_from_a_reopened_base(
        self, tmp_path
    ):
        # R2.4, interface change 3.6: the old code wrote the retry warm, with no reopen
        backend, e = build(tmp_path)
        records = _r2_busy_at_first_gate(backend, e)
        starts = _r2_starts(backend)
        row = e.evaluate(e.base_request()).row
        first = records[0]
        assert first["failure_label"] == "timeout"
        assert first["hidden"]["timeout"] is False  # the label, with no SessionTimeout
        assert first["hidden"]["solver_idle"] is False
        assert len(records) == 2  # retried once
        assert row["gate"]["status"] == "ok" and row["n_solves"] == 2
        assert opens(backend) == 2  # the first open and the reopen of the retry
        assert _r2_starts(backend) == starts and backend.table.killed == []
        assert lines(e) == [row]

    def test_the_retry_of_a_check_row_is_cold_too(self, tmp_path):
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        records = _r2_busy_at_first_gate(backend, e)
        before, starts = opens(backend), _r2_starts(backend)
        row = e.evaluate(e.check_request("drift_check", 1)).row
        assert records[0]["failure_label"] == "timeout" and len(records) == 2
        assert row["gate"]["status"] == "ok"
        # plan line 276: a check row is solved from a cold start; B7: from a reopened base
        assert opens(backend) == before + 2
        assert _r2_starts(backend) == starts

    def test_a_stall_in_a_settings_write_is_retried_then_timeout(self, tmp_path):
        # a deadline kill during a settings write is the point's timeout (point 9), not
        # the error exit of a refused write (point 11; R3.4)
        backend, e = build(tmp_path)
        backend.stall = "recycle.FlowSensitivityValue"
        row = e.evaluate(e.base_request()).row
        assert row["gate"]["failure_label"] == "timeout"
        assert row["gate"]["hidden"]["timeout"] is True
        assert len(backend.table.killed) == 2
        assert lines(e) == [row]
        backend.stall = None
        assert e.evaluate(e.base_request()).served  # a stored timeout row is served


# -- point 10: after a failed point ---------------------------------------------------------------


class TestPortR2AfterFailure:
    @pytest.mark.parametrize(
        ("kind", "label", "restarts"),
        [("balance_off", "balance", 0), ("column_cap", "timeout", 1)],
        ids=["stage1_own_reopen", "timeout_restart_reopen"],
    )
    def test_after_a_failed_check_row_the_next_search_point_reopens(
        self, tmp_path, kind, label, restarts
    ):
        # R2 used column_cap, whose verify row is a timeout row under the reporting cap
        # (the fake's 39.8 s release at cap 10000 outlasts the 30 s deadline): the reopen
        # is then the restart's; a stage-1 failure is reopened by E1 itself (point 10)
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        backend.regions = (region(kind),)
        row = e.evaluate(e.check_request("verify", 1)).row
        assert (
            row["gate"]["status"] == "failed" and row["gate"]["failure_label"] == label
        )
        backend.regions = ()
        before, starts = opens(backend), _r2_starts(backend)
        assert e.evaluate(moved(e, H101_Tout=630.0)).row["gate"]["status"] == "ok"
        assert opens(backend) == before + 1
        assert _r2_starts(backend) == starts + restarts

    def test_after_an_ok_check_row_the_next_search_point_goes_on_warm(self, tmp_path):
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        e.evaluate(e.check_request("eps_pair", 1))
        before = opens(backend)
        row = e.evaluate(moved(e, H101_Tout=630.0)).row
        assert row["gate"]["status"] == "ok" and opens(backend) == before
        assert caps(backend)[-1] == 1000  # the search set written on the warm case

    def test_after_a_com_error_at_a_write_the_next_point_reopens(self, tmp_path):
        armed = {"on": False}

        def lookup(backend):
            beds = stand_in(backend)

            def look(word, name):
                if armed["on"] and word == "stream" and name == "Heated Feed":
                    raise fake.hysys_error(fake.E_FAIL)
                return beds(word, name)

            return look

        backend, e = build(tmp_path, lookup=lookup)
        e.evaluate(e.base_request())
        armed["on"] = True
        row = e.evaluate(moved(e, H101_Tout=630.0)).row
        assert row["gate"]["failure_label"] == "com_error"
        assert row["gate"]["hidden"]["com_error"]["step"] == "write"
        armed["on"] = False
        before = opens(backend)
        assert e.evaluate(moved(e, H101_Tout=631.0)).row["gate"]["status"] == "ok"
        assert opens(backend) == before + 1


# -- point 11: settings sets -----------------------------------------------------------------------


class TestPortR2Settings:
    def test_the_set_is_written_inside_the_hold_before_the_variable_writes(
        self, tmp_path
    ):
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        kinds = [
            c.kind
            for c in backend.calls
            if c.kind in ("hold", "setting", "write", "release")
        ]
        hold = kinds.index("hold")
        release = kinds.index("release")
        inner = kinds[hold + 1 : release]
        assert inner[: len(SEARCH_SET)] == ["setting"] * len(SEARCH_SET)
        assert set(inner[len(SEARCH_SET) :]) == {"write"}

    def test_a_refused_settings_write_is_the_error_exit_with_no_row(self, tmp_path):
        bad = dict(SEARCH_SET)
        bad[("recycle", "RCY-1", "FlowSensitivityValue")] = 20.0  # the fake: 1..10
        _, e = build(tmp_path, search_settings=bad)
        with pytest.raises(ev.EvaluatorError, match="refused"):
            e.evaluate(e.base_request())
        assert not e.ledger.path.exists() or lines(e) == []

    def test_a_member_outside_the_table_is_refused_at_build(self, tmp_path):
        bad = dict(SEARCH_SET)
        bad[("recycle", "RCY-1", "DampingFactor")] = 1.0
        with pytest.raises(ev.EvaluatorError, match="not a settings member"):
            build(tmp_path, search_settings=bad)

    def test_the_sets_are_required(self, tmp_path):
        backend = fake.FakeHysys()
        with pytest.raises(TypeError, match="search_settings"):
            ev.Evaluator(  # no search_settings, no reporting_settings
                session=backend.session(),
                lookup=backend.lookup,
                base_case_path=BASE,
                search_folder=tmp_path,
                variables=parse_variables(cs4_json()),
                inputs=INPUTS,
                settings=settings(),
                run_id="r",
                base_case_id="b",
                manifest_sha256=SHA,
            )
        assert backend.calls == []

    def test_after_a_drift_check_the_search_set_is_written_on_the_reopened_case(
        self, tmp_path
    ):
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        e.evaluate(e.check_request("eps_pair", 1))  # the case holds the reporting set
        n = len(backend.calls)
        e.evaluate(e.check_request("drift_check", 1))
        later = backend.calls[n:]
        cap_writes = [
            c.value
            for c in later
            if c.kind == "setting" and c.member == "MaximumIterations"
        ]
        assert cap_writes == [
            SEARCH_SET[("column_flowsheet", fake.COLUMN, "MaximumIterations")]
        ]
        kinds = [c.kind for c in later]
        assert kinds.index("open") < kinds.index("setting")  # on the reopened case


# -- point 12: check rows -----------------------------------------------------------------------------


class TestPortR2CheckRows:
    def test_the_verify_case_is_saved_before_its_append_in_a_new_folder(
        self, tmp_path, monkeypatch
    ):
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        folder = tmp_path / "search" / ev.VERIFIED_DIR
        assert not folder.exists()
        saved = str((folder / "1.hsc").resolve())
        real_append = e.ledger.append
        seen: list[bool] = []

        def append(row):
            seen.append(saved in backend.files)
            return real_append(row)

        monkeypatch.setattr(e.ledger, "append", append)
        e.evaluate(e.check_request("verify", 1))
        assert seen == [True] and folder.is_dir()

    @pytest.mark.parametrize(
        ("kind", "label"),
        [("balance_off", "balance"), ("column_cap", "timeout")],
        ids=["stage1", "timeout"],
    )
    def test_a_failed_verify_saves_nothing(self, tmp_path, kind, label):
        # R2 used column_cap: under the reporting cap the fake's release outlasts the
        # 30 s deadline (39.8 s at cap 10000, P11:52), so that row is a timeout row
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        backend.regions = (region(kind),)
        row = e.evaluate(e.check_request("verify", 1)).row
        assert row["gate"]["failure_label"] == label
        assert not any(c.kind in ("save", "save_lost") for c in backend.calls)

    def test_drift_rows_and_cold_per_evaluation(self, tmp_path):
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        ok = e.evaluate(e.check_request("drift_check", 1)).row
        # no engine: nothing is tested, so the slot is null (second task, point 2)
        assert "warm_start_noise" in ok and ok["warm_start_noise"] is None
        assert not e.cold
        e.evaluate(moved(e, H101_Tout=630.0))
        init = e.evaluate(moved(e, origin="init", H101_Tout=632.0)).row
        backend.regions = (region("column_cap"),)
        bad = e.evaluate(e.check_request("drift_check", init["eval_id"])).row
        assert bad["gate"]["failure_label"] == "column_unconverged"
        assert bad["warm_start_noise"] is True and e.cold
        backend.regions = ()
        assert "warm_start_noise" not in lines(e)[0]  # the base row
        before = opens(backend)
        e.evaluate(moved(e, H101_Tout=633.0))
        e.evaluate(moved(e, H101_Tout=634.0))
        assert opens(backend) == before + 2  # every point reopens base.hsc


# -- point 13: the search identity and the inputs hash ---------------------------------------------


class TestPortR2Identity:
    def test_the_committed_fixture_and_its_parsed_form_give_one_id(self):
        # R2.1 on the cs4 file as committed and read from disk (655 there, 655.0 parsed)
        data = json.loads(CS4_FILE.read_text(encoding="utf-8"))
        s = settings()
        assert ev.search_id(SHA, data, s) == ev.search_id(
            SHA, load_variables(CS4_FILE), s
        )

    def test_the_identity_moves_with_the_code_version(self, monkeypatch):
        data, s = cs4_json(), settings()
        one = ev.search_id(SHA, data, s)
        monkeypatch.setattr(ev, "EVALUATION_CODE_VERSION", "test-next-version")
        assert ev.search_id(SHA, data, s) != one

    def test_every_row_records_the_inputs_hash(self, tmp_path):
        backend, e = build(tmp_path, regions=(region("column_cap"),))
        e.evaluate(e.base_request())  # a failed row
        backend.regions = ()
        e.evaluate(moved(e, H101_Tout=630.0))
        e.evaluate(e.check_request("eps_pair", 2))
        rows = lines(e)
        assert [r["gate"]["status"] for r in rows] == ["failed", "ok", "ok"]
        assert {r["evaluator_inputs_sha256"] for r in rows} == {e.inputs_sha256}

    def test_a_ledger_of_another_reporting_set_is_refused_at_open(self, tmp_path):
        _, e = build(tmp_path)
        e.evaluate(e.base_request())
        e.close()  # a second Evaluator on the folder is refused until then
        other = {
            **REPORTING_SET,
            ("column_flowsheet", fake.COLUMN, "MaximumIterations"): 9999,
        }
        with pytest.raises(ev.EvaluatorError, match="evaluator_inputs_sha256"):
            build(tmp_path, reporting_settings=other)


# -- point 14: readiness --------------------------------------------------------------------------------


class TestPortR2Readiness:
    def test_check_bounds_refuses_before_any_hysys_call(self, tmp_path):
        data = cs4_json()
        data["variables"][0]["initial"] = data["variables"][0]["lower"]
        backend = fake.FakeHysys()
        backend.add_case(BASE)
        session = backend.session()
        with pytest.raises(ev.EvaluatorError, match="initial"):
            ev.Evaluator(
                session=session,
                lookup=backend.lookup,
                base_case_path=BASE,
                search_folder=tmp_path,
                variables=parse_variables(data),
                inputs=INPUTS,
                settings=settings(),
                run_id="r",
                base_case_id="b",
                manifest_sha256=SHA,
                search_settings=SEARCH_SET,
                reporting_settings=REPORTING_SET,
            )
        assert backend.calls == []


# -- tests ported from the review's R3 (i_e1_review_note.md) --------------------------------


_r3_FORMS = fake.POST_KILL_FORMS
_r3_LABELS = set(gate.FAILURE_LABELS)
_r3_NAMED_EXITS = (RestartLimit, SessionError, ev.EvaluatorError, ev.EvaluatorStop)
"""R3's named exits: a scenario that raises anything else fails."""
_r3_TIMEOUT_S = 30.0  # settings()'s eval_timeout_s
_r3_SLACK_S = 1.0
"""One poll (0.5 s) plus reads: the most a step may run past its deadline."""
_r3_DENIED = {("stream", "Cooled Reactor Effluent"): ("stream", "Reactor Effluent")}
"""A redirect that sends E102_Tout's write to a calculated temperature: E_ACCESSDENIED."""


# -- the harness ------------------------------------------------------------------------------


def _r3_rows(evaluator) -> list[dict]:
    if not evaluator.ledger.path.exists():
        return []
    return lines(evaluator)  # ASCII lines (R5.5)


def _r3_unpatch(obj, name: str) -> None:
    """Remove an instance attribute that shadows a method of the class."""
    vars(obj).pop(name, None)


class _r3_Harness:
    """R3's harness over build(): the post-kill form, a redirecting or stand-in lookup over
    the wrapped beds, the deadline blocks and the point times."""

    def __init__(
        self, tmp_path, *, post_kill="cache", redirect=False, lookup_factory=None, **kw
    ):
        self.redirects: dict = {}
        self.stand_in = None

        def lookup(backend):
            beds = stand_in(backend)  # the bed check reads the stand-in's three members
            if lookup_factory is not None:
                self.stand_in = lookup_factory(beds)
                return self.stand_in
            if not redirect:
                return beds

            def redirected(word, name):
                return beds(*self.redirects.get((word, name), (word, name)))

            return redirected

        self.backend, self.e = build(tmp_path, lookup=lookup, **kw)
        self.backend.post_kill = post_kill
        self.session = self.e.session
        self.folder = self.e.ledger.folder
        self.deadlines: list[tuple[float, float, float]] = []
        self.point_times: list[float] = []
        self._track_deadlines()

    def _track_deadlines(self) -> None:
        session, clock, log = self.session, self.backend.clock, self.deadlines
        original = session.deadline

        @contextlib.contextmanager
        def deadline(seconds):
            start = clock.now
            try:
                with original(seconds):
                    yield
            finally:
                log.append((seconds, start, clock.now))

        session.deadline = deadline  # restart() calls self.deadline too

    def evaluate(self, request):
        start = self.backend.clock.now
        try:
            return self.e.evaluate(request)
        finally:
            self.point_times.append(self.backend.clock.now - start)

    def moved(self, origin="screening", **changes):
        return moved(self.e, origin=origin, **changes)

    def check(self, expected_rows: int) -> list[dict]:
        """The ledger, the verify files and the deadline blocks after a scenario."""
        rows = _r3_rows(self.e)
        assert len(rows) == expected_rows, [r["gate"]["failure_label"] for r in rows]
        assert [r["eval_id"] for r in rows] == list(range(1, expected_rows + 1))
        assert rows == self.e.ledger.rows  # nothing in memory that is not on disk
        for row in rows:
            record = row["gate"]
            assert record["status"] in ("ok", "failed")
            assert (record["status"] == "ok") == (record["failure_label"] is None)
            if record["failure_label"] is not None:
                assert record["failure_label"] in _r3_LABELS
                assert row["scale_factor"] is None and row["raw"] is None
            else:
                assert row["scale_factor"] is not None and row["raw"] is not None
            if row["origin"] == "verify" and record["status"] == "ok":
                saved = self.folder / ev.VERIFIED_DIR / f"{row['verifies']}.hsc"
                assert str(saved.resolve()) in self.backend.files, (
                    "a converged verify row without its file"
                )
        for seconds, start, end in self.deadlines:
            assert end - start <= seconds + _r3_SLACK_S, (seconds, start, end)
        return rows

    def next_point_is_clean(self, **changes) -> dict:
        """The next point after a scenario: if the case was left held, it is reopened before
        the next hold, and the next point converges with the solver free."""
        held_before = self.session.held
        mark = len(self.backend.calls)
        row = self.evaluate(self.moved(**changes)).row
        kinds = [c.kind for c in self.backend.calls[mark:]]
        if held_before:
            assert "open" in kinds and kinds.index("open") < kinds.index("hold"), kinds
        assert row["gate"]["status"] == "ok", row["gate"]["failure_label"]
        assert not self.session.held and not self.backend.held
        return row


def _r3_stall_on_release(h: _r3_Harness, times: int | None = None) -> dict:
    """Stall the release only (the hold puts the same member, CanSolve)."""
    original, count = h.session.release, {"n": 0}

    def release():
        count["n"] += 1
        if times is None or count["n"] <= times:
            h.backend.stall = "solver.CanSolve"
        try:
            return original()
        finally:
            h.backend.stall = None

    h.session.release = release
    return count


def _r3_stall_on_gate_read(
    monkeypatch, h: _r3_Harness, times: int | None = None
) -> dict:
    """Stall a read of the gate's own snapshot (not of the quiescence snapshots)."""
    original, count = gate.run_gate, {"n": 0}

    def run_gate(**kw):
        if kw.get("solver") is None:  # the record of a failed attempt: no read
            return original(**kw)
        count["n"] += 1
        if times is None or count["n"] <= times:
            h.backend.stall = "recycle.RecycleConvergence"
        try:
            return original(**kw)
        finally:
            h.backend.stall = None

    monkeypatch.setattr(gate, "run_gate", run_gate)
    return count


def _r3_stall_on_save(h: _r3_Harness, times: int | None = None) -> dict:
    original, count = h.session.save_as, {"n": 0}

    def save_as(path):
        count["n"] += 1
        if times is None or count["n"] <= times:
            h.backend.stall = "simulation_case.SaveAs"
        try:
            return original(path)
        finally:
            h.backend.stall = None

    h.session.save_as = save_as
    return count


# -- 1. a deadline kill at each step, under each post-kill form --------------------------------

_r3_STALLS = {
    "hold": "solver.CanSolve",
    "setting_cap": "column_flowsheet.MaximumIterations",
    "setting_hold_only": "recycle.TempSensitivityValue",
    "set_value_stream": "material_stream.Temperature",
    "tee_split": "tee.SplitsValue",
    "ratio_flow": "material_stream.MolarFlow",
    "spec_goal": "column_specification.GoalValue",
    "set_value_tray": "tray_section.TopStagePressure",
    "bed_length": "pfr.TubeLengthValue",
    "wait": "solver.IsSolving",
}


class TestPortR3DeadlineKills:
    @pytest.mark.parametrize("form", _r3_FORMS)
    @pytest.mark.parametrize("step", list(_r3_STALLS))
    def test_a_persistent_stall_before_or_at_the_release_gives_a_timeout_row(
        self, tmp_path, form, step
    ):
        h = _r3_Harness(tmp_path, post_kill=form)
        if step.startswith("setting"):
            # the sets are written only on the first point after an open: stall the base row
            h.backend.stall = _r3_STALLS[step]
            row = h.evaluate(h.e.base_request()).row
            rows = 1
        else:
            h.evaluate(h.e.base_request())
            h.backend.stall = _r3_STALLS[step]
            row = h.evaluate(h.moved(H101_Tout=630.0)).row
            rows = 2
        assert row["gate"]["failure_label"] == "timeout"
        assert row["gate"]["hidden"]["timeout"]
        assert len(h.backend.table.killed) == 2  # one kill per attempt
        h.backend.stall = None
        h.check(rows)
        h.next_point_is_clean(H101_Tout=631.0)
        h.check(rows + 1)

    @pytest.mark.parametrize("form", _r3_FORMS)
    def test_a_stalled_release_both_attempts(self, tmp_path, form):
        h = _r3_Harness(tmp_path, post_kill=form)
        h.evaluate(h.e.base_request())
        _r3_stall_on_release(h)
        row = h.evaluate(h.moved(H101_Tout=630.0)).row
        assert row["gate"]["failure_label"] == "timeout"
        assert row["n_solves"] == 2  # both attempts reached the release
        _r3_unpatch(h.session, "release")
        h.check(2)
        h.next_point_is_clean(H101_Tout=631.0)

    @pytest.mark.parametrize("form", _r3_FORMS)
    def test_a_stalled_release_on_the_first_attempt_only(self, tmp_path, form):
        h = _r3_Harness(tmp_path, post_kill=form)
        h.evaluate(h.e.base_request())
        _r3_stall_on_release(h, times=1)
        row = h.evaluate(h.moved(H101_Tout=630.0)).row
        assert row["gate"]["status"] == "ok" and row["n_solves"] == 2
        h.check(2)
        h.next_point_is_clean(H101_Tout=631.0)

    @pytest.mark.parametrize("form", _r3_FORMS)
    def test_a_stalled_column_run(self, tmp_path, form):
        h = _r3_Harness(tmp_path, post_kill=form, regions=(region("column_cap"),))
        row = h.evaluate(h.e.base_request()).row  # cap 1000: 3.6 s release, 4.0 s Run
        assert row["gate"]["failure_label"] == "column_unconverged"
        h.backend.stall = "column_flowsheet.Run"
        row = h.evaluate(h.moved(H101_Tout=630.0)).row
        assert row["gate"]["failure_label"] == "timeout" and row["n_solves"] == 2
        h.backend.stall = None
        h.backend.regions = ()
        h.check(2)
        h.next_point_is_clean(H101_Tout=631.0)

    @pytest.mark.parametrize("form", _r3_FORMS)
    @pytest.mark.parametrize("times", [None, 1])
    def test_a_stalled_gate_read(self, tmp_path, monkeypatch, form, times):
        h = _r3_Harness(tmp_path, post_kill=form)
        h.evaluate(h.e.base_request())
        _r3_stall_on_gate_read(monkeypatch, h, times=times)
        row = h.evaluate(h.moved(H101_Tout=630.0)).row
        if times is None:
            assert row["gate"]["failure_label"] == "timeout"
            assert row["gate"]["hidden"]["timeout"]
        else:
            assert row["gate"]["status"] == "ok"
        assert row["n_solves"] == 2
        monkeypatch.undo()
        h.check(2)
        h.next_point_is_clean(H101_Tout=631.0)

    @pytest.mark.parametrize("form", _r3_FORMS)
    @pytest.mark.parametrize("times", [None, 1])
    def test_a_stalled_verify_save(self, tmp_path, form, times):
        """Amendment 180, 180.5, item 2 (R1): F1's verify is tried once, so a save that
        stalls on that try gives the timeout row with no file and one kill, whether a second
        try would have stalled too (None) or not (1); before R1 the second try saved it."""
        h = _r3_Harness(tmp_path, post_kill=form)
        h.evaluate(h.e.base_request())
        _r3_stall_on_save(h, times=times)
        row = h.evaluate(h.e.check_request("verify", 1)).row
        saved = str((h.folder / ev.VERIFIED_DIR / "1.hsc").resolve())
        assert row["gate"]["failure_label"] == "timeout"
        assert saved not in h.backend.files
        assert len(h.backend.table.killed) == 1  # one try, one kill
        h.check(2)
        h.next_point_is_clean(H101_Tout=631.0)

    @pytest.mark.parametrize("form", _r3_FORMS)
    def test_a_stalled_reopen_after_a_failed_row_is_the_error_exit(
        self, tmp_path, form
    ):
        h = _r3_Harness(tmp_path, post_kill=form, regions=(region("column_cap"),))
        h.evaluate(h.e.base_request())  # failed: the next point reopens base.hsc
        h.backend.regions = ()
        h.backend.stall = "application.SimulationCases.Open"
        with pytest.raises(SessionError, match="after a restart") as caught:
            h.evaluate(h.moved(H101_Tout=630.0))  # the retry's restart cannot reopen
        assert type(caught.value) is SessionError  # R3.7: the error exit, no timeout
        h.check(1)

    @pytest.mark.parametrize("form", _r3_FORMS)
    def test_a_stalled_close_in_the_reopen(self, tmp_path, form):
        h = _r3_Harness(tmp_path, post_kill=form, regions=(region("column_cap"),))
        h.evaluate(h.e.base_request())
        h.backend.regions = ()
        h.backend.stall = "simulation_case.Close"
        # the first reopen hangs in Close; the retry's restart has no Close to make
        row = h.evaluate(h.moved(H101_Tout=630.0)).row
        assert row["gate"]["status"] == "ok"
        h.check(2)
        h.next_point_is_clean(H101_Tout=631.0)  # warm: no Close needed

    @pytest.mark.parametrize("form", _r3_FORMS)
    def test_a_stalled_open_at_a_check_rows_cold_reopen(self, tmp_path, form):
        h = _r3_Harness(tmp_path, post_kill=form)
        h.evaluate(h.e.base_request())
        h.backend.stall = "application.SimulationCases.Open"
        with pytest.raises(SessionError, match="after a restart") as caught:
            h.evaluate(h.e.check_request("eps_pair", 1))
        assert type(caught.value) is SessionError
        h.check(1)

    @pytest.mark.parametrize("form", _r3_FORMS)
    def test_a_stalled_first_open_of_the_run_is_the_error_exit(self, tmp_path, form):
        # No case was ever open: the retry's restart reopens nothing and E1 opens it itself.
        # R3 allowed a timeout row or an error exit; a reopen after E1's own restart that
        # times out is now the error exit (i_interface_change.md, 3.8), with no row.
        h = _r3_Harness(tmp_path, post_kill=form)
        h.backend.stall = "application.SimulationCases.Open"
        with pytest.raises(SessionError, match="after a restart") as caught:
            h.evaluate(h.e.base_request())
        assert type(caught.value) is SessionError
        h.check(0)

    @pytest.mark.parametrize("form", _r3_FORMS)
    def test_a_stalled_activate_in_a_check_rows_reopen(self, tmp_path, form):
        h = _r3_Harness(tmp_path, post_kill=form)
        h.evaluate(h.e.base_request())
        h.backend.stall = "simulation_case.Activate"
        with pytest.raises(SessionError, match="after a restart") as caught:
            h.evaluate(h.e.check_request("eps_pair", 1))  # the restart's reopen too
        assert type(caught.value) is SessionError
        h.backend.stall = None
        h.check(1)


# -- 2. COM errors at the writes ---------------------------------------------------------------


class TestPortR3WriteComErrors:
    @pytest.mark.parametrize("form", _r3_FORMS)
    def test_e_accessdenied_on_a_calculated_value(self, tmp_path, form):
        h = _r3_Harness(tmp_path, post_kill=form, redirect=True)
        h.evaluate(h.e.base_request())
        h.redirects.update(_r3_DENIED)
        mark = len(h.backend.calls)
        row = h.evaluate(h.moved(E102_Tout=42.0)).row
        record = row["gate"]
        assert record["failure_label"] == "over_specified"
        assert record["hidden"]["over_specified"] is True
        assert record["hidden"]["com_error"]["step"] == "write"
        assert record["hidden"]["com_error"]["scode"] == fake.E_ACCESSDENIED
        kinds = [c.kind for c in h.backend.calls[mark:]]
        assert "release" not in kinds  # point 7: E1 does not release
        assert h.session.held  # so the next point reopens before its hold
        assert row["n_solves"] == 0 and row["solve_s"] is None
        h.redirects.clear()
        h.check(2)
        h.next_point_is_clean(E102_Tout=43.0)
        h.check(3)

    @pytest.mark.parametrize("form", _r3_FORMS)
    def test_e_invalidarg_below_absolute_zero(self, tmp_path, form):
        h = _r3_Harness(tmp_path, post_kill=form, data=cs4_json(E102_Tout=-400.0))
        h.evaluate(h.e.base_request())
        row = h.evaluate(h.moved(E102_Tout=-300.0)).row
        record = row["gate"]
        assert record["failure_label"] == "com_error"
        assert record["hidden"]["com_error"]["scode"] == fake.E_INVALIDARG
        assert not record["hidden"]["over_specified"]
        assert h.session.held  # point 7: no release after a refused write
        h.check(2)
        h.next_point_is_clean(E102_Tout=43.0)

    def test_a_com_error_on_the_base_row_then_recovery(self, tmp_path):
        h = _r3_Harness(tmp_path, redirect=True)
        h.redirects.update(_r3_DENIED)
        row = h.evaluate(h.e.base_request()).row
        assert row["gate"]["failure_label"] == "over_specified"
        assert h.session.held
        h.redirects.clear()
        h.check(1)
        h.next_point_is_clean(E102_Tout=43.0)


# -- 3. restarts and RestartLimit ----------------------------------------------------------------


class TestPortR3Restarts:
    @pytest.mark.parametrize("form", _r3_FORMS)
    def test_restart_limit_is_the_error_exit_and_loses_no_stored_row(
        self, tmp_path, form
    ):
        h = _r3_Harness(tmp_path, post_kill=form)
        h.evaluate(h.e.base_request())
        h.backend.stall = "solver.CanSolve"
        h.evaluate(h.moved(H101_Tout=630.0))  # restart 1 (in its retry)
        h.evaluate(h.moved(H101_Tout=631.0))  # restarts 2 and 3
        with pytest.raises(RestartLimit):
            h.evaluate(h.moved(H101_Tout=632.0))
        h.check(3)

    @pytest.mark.parametrize("form", _r3_FORMS)
    def test_a_completed_solve_resets_the_restart_count(self, tmp_path, form):
        h = _r3_Harness(tmp_path, post_kill=form)
        h.evaluate(h.e.base_request())
        for i in range(4):
            h.backend.stall = "solver.CanSolve"
            row = h.evaluate(h.moved(H101_Tout=630.0 + i)).row  # 1 or 2 restarts
            assert row["gate"]["failure_label"] == "timeout"
            h.backend.stall = None
            # a restart, then a solve
            row = h.evaluate(h.moved(H101_Tout=620.0 + i)).row
            assert row["gate"]["status"] == "ok"
        h.check(9)

    def test_a_restart_whose_start_times_out_is_the_error_exit(self, tmp_path):
        h = _r3_Harness(tmp_path)
        h.evaluate(h.e.base_request())
        h.session.start_timeout_s = 50.0  # DispatchEx takes 77 s on the fake
        h.backend.stall = "solver.CanSolve"
        with pytest.raises(
            SessionError, match="Process ownership was unverified"
        ) as caught:
            h.evaluate(h.moved(H101_Tout=630.0))
        assert type(caught.value) is SessionError  # R3.7: an error of restart()
        h.check(1)


# -- 4. stale handles, hold-only settings, the write-back, refused settings ---------------------

_r3_HOLD_ONLY_SET = {
    ("column_flowsheet", fake.COLUMN, "MaximumIterations"): 1000,
    ("recycle", "RCY-1", "MaximumIterationsValue"): 50.0,
    ("recycle", "RCY-1", "TempSensitivityValue"): 1.0,
    ("recycle", "RCY-2", "PresSensitivityValue"): 1.0,
    ("recycle", "RCY-2", "CompSensitivityValue"): 1.0,
}
_r3_HOLD_ONLY_REPORTING = {
    ("column_flowsheet", fake.COLUMN, "MaximumIterations"): 10000,
    ("recycle", "RCY-1", "MaximumIterationsValue"): 100.0,
    ("recycle", "RCY-1", "TempSensitivityValue"): 1.0,
    ("recycle", "RCY-2", "PresSensitivityValue"): 1.0,
    ("recycle", "RCY-2", "CompSensitivityValue"): 1.0,
}


class TestPortR3SettingsAndHandles:
    @pytest.mark.parametrize("form", _r3_FORMS)
    def test_hold_only_settings_across_check_rows_and_restarts(self, tmp_path, form):
        h = _r3_Harness(
            tmp_path,
            post_kill=form,
            search_settings=_r3_HOLD_ONLY_SET,
            reporting_settings=_r3_HOLD_ONLY_REPORTING,
        )
        h.evaluate(h.e.base_request())
        assert h.evaluate(h.e.check_request("verify", 1)).row["gate"]["status"] == "ok"
        h.backend.stall = "solver.CanSolve"
        h.evaluate(h.moved(H101_Tout=630.0))  # timeout, restarts
        h.backend.stall = None
        row = h.next_point_is_clean(H101_Tout=631.0)
        assert row["tolerances"] == "search"
        # every settings write lies between a hold and its release
        held = False
        for call in h.backend.calls:
            if call.kind == "hold":
                held = True
            elif call.kind in ("release", "open", "kill"):
                held = False
            elif call.kind == "setting" and call.member != "Visible":
                assert held, (call.object, call.member)
        # the search set is back on the case
        assert h.backend.settings["RCY-1.MaximumIterationsValue"] == 50.0
        h.check(4)

    @pytest.mark.parametrize("form", _r3_FORMS)
    def test_stale_handles_after_a_restart_and_after_a_reopen(self, tmp_path, form):
        # A handle kept across a restart raises the post-kill form; one kept across a reopen
        # raises UnverifiedMember: either would escape here or mislabel the point.
        h = _r3_Harness(tmp_path, post_kill=form, regions=(region("negative_dof"),))
        row = h.evaluate(h.e.base_request()).row
        assert row["gate"]["failure_label"] == "over_specified"
        h.backend.regions = ()
        h.next_point_is_clean(H101_Tout=630.0)  # after a reopen
        h.backend.stall = "pfr.TubeLengthValue"
        h.evaluate(h.moved(H101_Tout=631.0))  # timeout: restarts
        h.backend.stall = None
        h.next_point_is_clean(H101_Tout=632.0)  # after a restart
        h.check(4)

    def test_a_refused_settings_value_is_the_error_exit_with_no_row(self, tmp_path):
        # the same members as REPORTING_SET (R6.2), one value outside the fake's 1 to 10
        bad = dict(SEARCH_SET)
        bad[("recycle", "RCY-1", "TempSensitivityValue")] = 0.5
        h = _r3_Harness(tmp_path, search_settings=bad)
        with pytest.raises(ev.EvaluatorError, match="refused"):
            h.evaluate(h.e.base_request())
        h.check(0)

    def test_a_stalled_settings_write_is_the_points_timeout(self, tmp_path):
        """R3 read point 11 ("a settings write that raises is the error exit, never a row of
        that x") over point 9 for a settings write that the solve's deadline kills. The fix
        R3.4 renders it the other way, in ``_write_settings``: a write that hangs until the
        deadline kills HYSYS is the point's timeout, retried once (point 9; B7), while a
        refused one is the error exit (the test above)."""
        h = _r3_Harness(tmp_path)
        h.backend.stall = "column_flowsheet.MaximumIterations"
        try:
            row = h.evaluate(h.e.base_request()).row
        except fake.Stalled as error:
            pytest.fail(f"a hang outside every deadline: {error}")
        record = row["gate"]
        assert record["failure_label"] == "timeout" and record["hidden"]["timeout"]
        assert row["n_solves"] == 0 and row["solve_s"] is None  # no release reached
        assert len(h.backend.table.killed) == 2
        h.backend.stall = None
        h.check(1)
        h.next_point_is_clean(H101_Tout=631.0)
        assert caps(h.backend)[-1] == 1000  # the search set written after the restart
        h.check(2)


# -- 5. region kinds, short limits, the zero-length bed, the drift check ------------------------


class TestPortR3RegionKinds:
    @pytest.mark.parametrize(
        ("kind", "label"),
        [("incomplete_kinetics", "sentinel"), ("negative_dof", "over_specified")],
    )
    @pytest.mark.parametrize("form", _r3_FORMS)
    def test_region_kinds_label_and_recover(self, tmp_path, form, kind, label):
        h = _r3_Harness(tmp_path, post_kill=form, regions=(region(kind),))
        row = h.evaluate(h.e.base_request()).row
        assert row["gate"]["failure_label"] == label
        h.backend.regions = ()
        h.check(1)
        h.next_point_is_clean(H101_Tout=630.0)

    @pytest.mark.parametrize("kind", ["incomplete_kinetics", "slow_settle"])
    def test_a_settle_beyond_a_short_limit_is_a_timeout(self, tmp_path, kind):
        h = _r3_Harness(
            tmp_path, regions=(region(kind),), settings_data=settings(timeout=5.0)
        )
        row = h.evaluate(h.e.base_request()).row
        assert row["gate"]["failure_label"] == "timeout" and row["n_solves"] == 2
        h.backend.regions = ()
        h.check(1)  # each wait ended at its deadline (R1.2)
        h.next_point_is_clean(H101_Tout=630.0)

    def test_a_slow_settle_under_the_limit_is_ok_and_not_a_timeout(self, tmp_path):
        h = _r3_Harness(tmp_path, regions=(region("slow_settle"),))
        row = h.evaluate(h.e.base_request()).row
        assert row["gate"]["status"] == "ok" and row["n_solves"] == 1
        assert h.backend.table.killed == []
        h.check(1)

    @pytest.mark.parametrize("form", _r3_FORMS)
    def test_the_zero_length_bed_labels_and_recovers(self, tmp_path, form):
        h = _r3_Harness(tmp_path, post_kill=form, data=cs4_json(R101_V1=0.0))
        h.evaluate(h.e.base_request())
        row = h.evaluate(h.moved(R101_V1=0.0)).row
        assert row["gate"]["failure_label"] == "sentinel"
        h.check(2)
        h.next_point_is_clean(R101_V1=20.0)

    def test_a_drift_check_that_times_out_switches_to_cold(self, tmp_path):
        h = _r3_Harness(tmp_path)
        h.evaluate(h.e.base_request())
        h.backend.stall = "solver.CanSolve"
        row = h.evaluate(h.e.check_request("drift_check", 1)).row
        assert row["gate"]["failure_label"] == "timeout"
        assert row["warm_start_noise"] is True
        assert h.e.cold
        h.backend.stall = None
        h.check(2)


# -- 6. time: each step within its own limit ------------------------------------------------------


class TestPortR3Time:
    @pytest.mark.parametrize(
        "scenario", ["hold", "release", "wait", "gate_read", "verify_save"]
    )
    def test_the_point_time_is_bounded_by_the_per_step_limits(
        self, tmp_path, monkeypatch, scenario
    ):
        """R3 measured the worst point against the brief's "about 2 x eval_timeout_s",
        which a retried point with its restart cannot meet (145.6 to 158.4 s here at an
        eval_timeout_s of 30 s, 77 s of it DispatchEx on the fake). Point 9 builds a deadline
        per step instead (its per-point question is hold item 2), and a restart's own start and
        reopen run under the session's limits (R3.3, ``_deadline_s``): every block ends
        within its limit, the time outside the blocks is the restarts' starts only, and the
        point stays within the sum of the per-step limits. F1's verify is tried once
        (amendment 180, 180.5, item 2): its point has one attempt and no restart."""
        h = _r3_Harness(tmp_path)
        h.evaluate(h.e.base_request())
        request = h.moved(H101_Tout=630.0)
        if scenario in ("hold", "wait"):
            h.backend.stall = _r3_STALLS[scenario]
        elif scenario == "release":
            _r3_stall_on_release(h)
        elif scenario == "gate_read":
            _r3_stall_on_gate_read(monkeypatch, h)
        else:
            _r3_stall_on_save(h)
            request = h.e.check_request("verify", 1)
        mark, blocks = len(h.backend.calls), len(h.deadlines)
        row = h.evaluate(request).row
        assert row["gate"]["failure_label"] == "timeout"
        h.check(2)  # every deadline block ended within its limit + _r3_SLACK_S
        worst = h.point_times[-1]
        inside = math.fsum(end - start for _, start, end in h.deadlines[blocks:])
        starts = sum(c.kind == "start" for c in h.backend.calls[mark:])
        tries = 1 if scenario == "verify_save" else 2
        assert starts == tries - 1  # the retry's restart
        session = h.session
        # outside the blocks runs only the restart's start (DispatchEx, 77 s on the fake),
        # under the session's start_timeout_s: E1 adds no time of its own
        assert worst - inside <= starts * fake.TIMES_S["start"] + _r3_SLACK_S
        assert fake.TIMES_S["start"] < session.start_timeout_s
        # an attempt's reopen, solve, read and save; a restart's start and reopen
        per_attempt = session.open_timeout_s + 3 * _r3_TIMEOUT_S
        restart = session.start_timeout_s + session.open_timeout_s
        assert worst <= tries * per_attempt + starts * restart + _r3_SLACK_S


# -- 7. outside the deadlines -----------------------------------------------------------------------


class TestPortR3OutsideDeadlines:
    def test_the_gates_solver_handle_is_fetched_under_a_deadline(self, tmp_path):
        """R3: _gate() fetched ``case.Solver`` outside every deadline, so a HYSYS that stopped
        answering there was never killed (``fake.Stalled``). The fix R6.8/R3.2 takes the
        solver object in the solve phase, under its deadline: the gate makes no COM call
        outside its read deadline, and a hang of ``case.Solver`` while it runs is not
        reached (R3 expected a timeout row from a guarded fetch)."""
        h = _r3_Harness(tmp_path)
        h.evaluate(h.e.base_request())
        original_gate, original_point = h.e._gate, h.backend.stall_point
        seen: list[tuple[str, bool]] = []

        def stall_point(where):
            seen.append((where, h.backend.clock.next_deadline() is not None))
            return original_point(where)

        def gate_with_a_hang():
            h.backend.stall = "simulation_case.Solver"
            h.backend.stall_point = stall_point
            try:
                return original_gate()
            finally:
                h.backend.stall = None
                _r3_unpatch(h.backend, "stall_point")

        h.e._gate = gate_with_a_hang
        try:
            row = h.evaluate(h.moved(H101_Tout=630.0)).row
        except fake.Stalled as error:
            pytest.fail(f"a hang outside every deadline: {error}")
        assert row["gate"]["status"] == "ok"
        assert seen, "the gate read nothing"
        assert [where for where, under in seen if not under] == []
        h.check(2)

    @pytest.mark.parametrize("form", ["unavailable", "lookup"])
    def test_hysys_dying_between_points(self, tmp_path, form):
        """B7 recovers both the RPC loss and a failed lookup corroborated by its lost PID."""
        h = _r3_Harness(tmp_path, post_kill=form)
        h.evaluate(h.e.base_request())
        pid = h.backend.pid
        h.backend.table.kill(pid, h.backend.table.processes[pid].started)
        request = h.moved(H101_Tout=630.0)
        row = h.evaluate(request).row
        assert row["gate"]["failure_label"] == "com_error"
        assert row["g1_events"][0]["evidence"] == (
            "owned_pid_ended" if form == "lookup" else "rpc_disconnect"
        )
        assert h.evaluate(request).served
        assert h.evaluate(h.moved(H101_Tout=631.0)).row["gate"]["status"] == "ok"
        h.check(3)


# -- 8. more failure paths ------------------------------------------------------------------------


class _r3_NegativeProduct:
    """A stand-in: the product stream's benzene flow read negative, the balance kept closed
    by moving twice that benzene into S16 (the fake cannot give a negative flow)."""

    def __init__(self, beds):
        self.beds, self.on = beds, False

    def __call__(self, word, name):
        obj = self.beds(word, name)
        if not self.on or word != "stream" or name not in ("Benzene", "S16"):
            return obj
        return _r3_Flows(obj, name)


class _r3_Flows:
    def __init__(self, obj, name):
        self._obj, self._name = obj, name

    def __getattr__(self, member):
        value = getattr(self._obj, member)
        if member != "ComponentMolarFlowValue":
            return value
        flows = list(value)
        benzene = flows[3]
        if self._name == "Benzene":
            flows[3] = -benzene
        else:
            flows[3] = benzene + 2 * _r3_benzene_of(self)
        return tuple(flows)


def _r3_benzene_of(flows: _r3_Flows) -> float:
    return flows._obj._backend.vector("Benzene", per_second=True)[3]


class _r3_BusySolver:
    def __init__(self, solver):
        self._solver = solver

    @property
    def IsSolving(self):  # noqa: N802 - the COM name
        return True


class TestPortR3MoreFailurePaths:
    def test_a_negative_product_flow_is_no_product_and_the_next_point_reopens(
        self, tmp_path
    ):
        h = _r3_Harness(tmp_path, lookup_factory=_r3_NegativeProduct)
        h.evaluate(h.e.base_request())
        h.stand_in.on = True
        row = h.evaluate(h.moved(H101_Tout=630.0)).row
        assert row["gate"]["failure_label"] == "no_product"
        assert row["gate"]["hidden"]["product_flow_kgmole_h"] < 0
        assert row["scale_factor"] is None and row["raw"] is None
        h.stand_in.on = False
        h.check(2)
        mark = len(h.backend.calls)
        h.next_point_is_clean(H101_Tout=631.0)
        kinds = [c.kind for c in h.backend.calls[mark:]]
        assert "open" in kinds  # point 10: no_product reopens

    def test_a_com_error_in_the_gates_own_read(self, tmp_path, monkeypatch):
        h = _r3_Harness(tmp_path)
        h.evaluate(h.e.base_request())
        original = gate.run_gate

        def run_gate(**kw):
            if kw.get("solver") is None:
                return original(**kw)
            lookup = kw["lookup"]

            def failing(word, name):
                if word == "recycle":
                    raise fake.hysys_error(fake.E_FAIL)
                return lookup(word, name)

            return original(**{**kw, "lookup": failing})

        monkeypatch.setattr(gate, "run_gate", run_gate)
        row = h.evaluate(h.moved(H101_Tout=630.0)).row
        assert row["gate"]["failure_label"] == "com_error"
        assert row["gate"]["hidden"]["com_error"]["step"] == "read"
        monkeypatch.undo()
        h.check(2)
        h.next_point_is_clean(H101_Tout=631.0)

    def test_a_busy_solver_at_the_gates_read_is_retried_from_a_reopened_base(
        self, tmp_path, monkeypatch
    ):
        """Constructed (the fake's flags cannot turn busy again after quiescence): the gate
        gives ``timeout`` with solver_idle False and no SessionTimeout. B7: "retried once
        from a reopened base" (i_interface_change.md, 3.6)."""
        h = _r3_Harness(tmp_path)
        h.evaluate(h.e.base_request())
        original = gate.run_gate
        count = {"n": 0}

        def run_gate(**kw):
            if kw.get("solver") is None:
                return original(**kw)
            count["n"] += 1
            if count["n"] > 1:
                return original(**kw)
            return original(**{**kw, "solver": _r3_BusySolver(kw["solver"])})

        monkeypatch.setattr(gate, "run_gate", run_gate)
        mark = len(h.backend.calls)
        row = h.evaluate(h.moved(H101_Tout=630.0)).row
        kinds = [c.kind for c in h.backend.calls[mark:]]
        first_release = kinds.index("release")
        assert "open" in kinds[first_release:] or "start" in kinds[first_release:], (
            f"the retry ran on the state the first attempt left: {kinds}; row "
            f"{row['gate']['failure_label']}"
        )
        assert count["n"] == 2 and row["gate"]["status"] == "ok"
        assert row["n_solves"] == 2
        assert h.backend.table.killed == []  # no deadline fired
        monkeypatch.undo()
        h.check(2)


# -- 9. the fault fuzz ------------------------------------------------------------------------------

_r3_REGION_KINDS = [
    "column_cap",
    "recycle_max_iterations",
    "balance_off",
    "no_product",
    "negative_dof",
    "incomplete_kinetics",
    "slow_settle",
]
_r3_STALL_MEMBERS = list(_r3_STALLS.values()) + [
    "column_flowsheet.Run",
    "simulation_case.Close",
    "application.SimulationCases.Open",
]
_r3_FAULTS = ("none", "none", "stall", "region", "denied", "invalid", "read", "save")
_r3_REQUEST_KINDS = ("search", "search", "verify", "eps_pair", "drift_check")
_r3_FUZZ_SEEDS = (1, 6, 9, 10, 13, 20, 22, 24, 25, 28, 35, 38, 42, 50, 57, 97, 99)
_r3_FUZZ_SEEDS += (109, 118, 140)
"""Twenty of R3's 150 seeds (range(150), all of which pass on the fixed code in about 30 s),
chosen greedily to reach the most (fault, request kind, outcome) paths: 68 of the 81 the 150
reach, the error exits RestartLimit and SessionError included."""


def _r3_fresh_x(h: _r3_Harness, rnd: random.Random) -> dict:
    x = dict(h.e.base_request().x)
    for v in fake.CS4_VARIABLES:
        if v.id in ("R101_V1", "R101_V2", "E102_Tout"):
            continue
        x[v.id] = rnd.uniform(v.lower + 1e-6 * (v.upper - v.lower), v.upper)
    x["E102_Tout"] = rnd.uniform(36.0, 49.0)
    return x


class TestPortR3FaultFuzz:
    @pytest.mark.parametrize("seed", _r3_FUZZ_SEEDS)
    def test_fault_sequences(self, tmp_path, monkeypatch, seed):
        """Seeded sequences of faults and clean points. Each faulty step ends in a labelled
        row or a named error exit (which ends the sequence); each clean step converges, is
        reopened first when the case was left held, and leaves the solver free. The ledger,
        the verify files and every deadline block are checked after each step."""
        rnd = random.Random(seed)
        form = rnd.choice(fake.POST_KILL_FORMS)
        h = _r3_Harness(
            tmp_path, post_kill=form, data=cs4_json(E102_Tout=-400.0), redirect=True
        )
        expected = 0
        try:
            h.evaluate(h.e.base_request())
            expected += 1
            h.check(expected)
            for step in range(10):
                fault = rnd.choice(_r3_FAULTS)
                kind = rnd.choice(_r3_REQUEST_KINDS)
                ok_subjects = {
                    r["eval_id"]: r["origin"]
                    for r in h.e.ledger.rows
                    if r["origin"] in ev.SEARCH_ORIGINS and r["gate"]["status"] == "ok"
                }
                allowed = (
                    [i for i, o in ok_subjects.items() if o in ev.CHECK_SUBJECTS[kind]]
                    if kind != "search"
                    else []
                )
                served_before = {
                    (r["origin"], r.get("verifies"))
                    for r in h.e.ledger.rows
                    if r["origin"] in ev.CHECK_ORIGINS
                }
                allowed = [i for i in allowed if (kind, i) not in served_before]
                if kind != "search" and not allowed:
                    kind = "search"
                if kind == "search":
                    x = _r3_fresh_x(h, rnd)
                    if fault == "invalid":
                        x["E102_Tout"] = -300.0
                    request = ev.Request(x=x, origin=rnd.choice(["screening", "init"]))
                else:
                    request = h.e.check_request(kind, rnd.choice(allowed))
                # arm the fault
                if fault == "stall":
                    h.backend.stall = rnd.choice(_r3_STALL_MEMBERS)
                elif fault == "region":
                    h.backend.regions = (region(rnd.choice(_r3_REGION_KINDS)),)
                elif fault == "denied":
                    h.redirects.update(_r3_DENIED)
                elif fault == "read":
                    _r3_stall_on_gate_read(monkeypatch, h, times=rnd.choice([1, None]))
                elif fault == "save":
                    _r3_stall_on_save(h, times=rnd.choice([1, None]))
                held_before = h.session.held
                mark = len(h.backend.calls)
                try:
                    result = h.evaluate(request)
                except _r3_NAMED_EXITS:
                    h.check(expected)
                    return  # the error exit ends the run
                finally:
                    h.backend.stall = None
                    h.backend.regions = ()
                    h.redirects.clear()
                    monkeypatch.undo()
                    _r3_unpatch(h.session, "save_as")
                row = result.row
                if not result.served:
                    expected += 1
                h.check(expected)
                kinds = [c.kind for c in h.backend.calls[mark:]]
                if held_before and "hold" in kinds:
                    before = kinds[: kinds.index("hold")]
                    assert "open" in before or "start" in before, kinds
                if fault == "none" and not result.served:
                    assert row["gate"]["status"] == "ok", (
                        step,
                        kind,
                        row["gate"]["failure_label"],
                    )
                    assert not h.session.held
        except fake.Stalled as error:
            pytest.fail(f"seed {seed}: a hang: {error}")


# -- tests ported from the review's R4 (i_e1_review_note.md) --------------------------------


_r4_CAP = ("column_flowsheet", fake.COLUMN, "MaximumIterations")


def _r4_runs(backend) -> int:
    """The cf.Run() calls the fake recorded."""
    return sum(c.kind == "solve" and c.member == "Run" for c in backend.calls)


def _r4_evaluator_of(folder, *, base_case_id: str = "bc-test", **kw):
    """build() of tests/optim/test_evaluator.py with the base case id free and the search
    folder taken as given (never made here): a fresh fake backend, the beds wrapped by
    stand_in() for the bed cross-section check."""
    backend = fake.FakeHysys()
    backend.add_case(BASE)
    session = backend.session()
    session.start()
    evaluator = ev.Evaluator(
        session=session,
        lookup=stand_in(backend),
        base_case_path=BASE,
        search_folder=folder,
        variables=parse_variables(cs4_json()),
        inputs=INPUTS,
        settings=settings(),
        run_id="r-test",
        base_case_id=base_case_id,
        manifest_sha256=SHA,
        sleep=backend.clock.sleep,
        clock=backend.clock,
        search_settings=SEARCH_SET,
        reporting_settings=REPORTING_SET,
        bed_areas_m2=AREAS,
        reference_flows_kgmole_h=FLOWS,
        raw_reads=RAW,
        **kw,
    )
    return backend, evaluator


class _r4_DriftingDuty:
    """Q-E-101's duty keeps moving for 2 s after each release while every flag reads
    False (the reading the fake does not model), in steps of 0.3 s."""

    def __init__(self, backend, real) -> None:
        self.backend, self.real = backend, real

    @property
    def IsKnown(self):  # noqa: N802 - the COM name
        return self.real.IsKnown

    def GetValue(self, unit):  # noqa: N802
        value = self.real.GetValue(unit)
        released = [c.t for c in self.backend.calls if c.kind == "release"]
        now = self.backend.clock.now
        end = released[-1] + 2.0 if released else 0.0
        return value + math.ceil((end - now) / 0.3) if now < end else value


def _r4_hanging_gate_read(lookup, backend, stalls: list):
    """Every gate read hangs: the third RCY-1 lookup after a release (the two snapshot
    passes of the quiescence confirmation, then the gate's) arms a stall on
    RecycleConvergence; every other RCY-1 lookup (one per snapshot pass, and the settings
    writes of a hold look it up too) clears it, so no stall leaks into the next attempt.
    ``lookup`` is the stand-in lookup the Evaluator would use otherwise."""

    def wrapped(word, name):
        if (word, name) == ("recycle", "RCY-1"):
            released = [i for i, c in enumerate(backend.calls) if c.kind == "release"]
            passes = 0
            if released:
                passes = 1 + sum(
                    c.kind == "pass" for c in backend.calls[released[-1] :]
                )
                backend.calls.append(
                    fake.Call(backend.clock.now, backend.pid, name, "-", "pass")
                )
            if passes == 3:
                backend.stall = "recycle.RecycleConvergence"
                stalls.append(backend.clock.now)
            else:
                backend.stall = None
        return lookup(word, name)

    return wrapped


# -- point 3: identity and lookup ------------------------------------------------------------


class TestPortR4Lookup:
    def test_k03_the_key_is_exact(self, tmp_path):  # M10
        _, e = build(tmp_path)
        base = e.evaluate(e.base_request()).row
        x = dict(base["x"])
        x["H101_Tout"] = math.nextafter(x["H101_Tout"], 700.0)
        other = e.evaluate(ev.Request(x=x, origin="screening"))
        assert not other.served and other.row["eval_id"] == 2

    def test_k04_a_stored_timeout_row_is_served(self, tmp_path):  # M09
        backend, e = build(
            tmp_path,
            regions=(region("slow_settle"),),
            settings_data=settings(timeout=5.0),
        )
        first = e.evaluate(e.base_request())
        assert first.row["gate"]["failure_label"] == "timeout"
        calls = len(backend.calls)
        again = e.evaluate(e.base_request())
        assert again.served and again.row == first.row and len(backend.calls) == calls

    def test_k32_rows_of_another_base_case(self, tmp_path):  # M98, M20, M13
        folder = tmp_path / "search"
        folder.mkdir()
        _, a = _r4_evaluator_of(folder, base_case_id="bc-a")
        a.evaluate(a.base_request())
        a.close()  # one Evaluator per search folder at a time (second task, point 4)
        _, b = _r4_evaluator_of(folder, base_case_id="bc-b")
        with pytest.raises(ev.EvaluatorError, match="base row"):
            b.evaluate(moved(b, H101_Tout=630.0))
        with pytest.raises(ev.EvaluatorError, match="another base case"):
            b.evaluate(b.check_request("verify", 1))
        assert not b.evaluate(b.base_request()).served
        b.close()


# -- point 2: the request, and the budget's stop ---------------------------------------------


class TestPortR4Request:
    def test_k07_budget_spent_is_a_stop_not_an_error(self):  # M07
        assert issubclass(ev.BudgetSpent, ev.EvaluatorStop)
        assert not issubclass(ev.BudgetSpent, ValueError)
        # i_interface_change.md, section 4: all but EvaluatorStop is the error exit
        assert not issubclass(ev.BudgetSpent, ev.EvaluatorError)

    def test_k06_x_missing_a_candidate_is_refused(self, tmp_path):  # M17
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        x = dict(e.base_request().x)
        del x["purge"]
        x["H101_Tout"] = 630.0
        writes = len(backend.writes())
        with pytest.raises(ev.EvaluatorError, match="missing"):
            e.evaluate(ev.Request(x=x, origin="screening"))
        assert len(backend.writes()) == writes and len(lines(e)) == 1

    def test_k28_a_check_row_is_not_held_to_narrowed_bounds(self, tmp_path):  # M14
        _, e = build(tmp_path)
        e.evaluate(e.base_request())
        e.evaluate(moved(e, H101_Tout=635.0))
        e.close()  # one Evaluator per search folder at a time (second task, point 4)
        data = cs4_json()
        for v in data["variables"]:
            if v["id"] == "H101_Tout":
                v["upper"] = 630.0
        _, again = build(tmp_path, data=data)
        assert again.evaluate(again.check_request("verify", 2)).row["verifies"] == 2

    def test_k29_a_failed_row_is_not_checked(self, tmp_path):  # M19
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        backend.regions = (region("balance_off"),)
        failed = e.evaluate(moved(e, H101_Tout=630.0)).row["eval_id"]
        backend.regions = ()
        with pytest.raises(ev.EvaluatorError, match="failed row"):
            e.evaluate(e.check_request("verify", failed))

    @pytest.mark.parametrize("origin", ["backbone", "densify"])
    def test_k30_check_subjects_of_an_optimizer_row(
        self, tmp_path, origin
    ):  # M23, M24, M94
        _, e = build(tmp_path)
        e.evaluate(e.base_request())
        subject = e.evaluate(moved(e, origin=origin, H101_Tout=630.0)).row["eval_id"]
        assert not e.evaluate(e.check_request("verify", subject)).served
        assert not e.evaluate(e.check_request("drift_check", subject)).served
        with pytest.raises(ev.EvaluatorError, match="origin"):
            e.evaluate(e.check_request("eps_pair", subject))


# -- point 4: the ledger writer ----------------------------------------------------------------


class TestPortR4Ledger:
    def test_k36_each_row_is_flushed_and_fsynced(
        self, tmp_path, monkeypatch
    ):  # M64, M65
        _, e = build(tmp_path)
        seen = []
        real = os.fsync

        def fsync(fd):
            seen.append(os.fstat(fd).st_size)
            real(fd)

        monkeypatch.setattr(ev.os, "fsync", fsync)
        e.evaluate(e.base_request())
        assert seen == [e.ledger.path.stat().st_size]

    def test_k37_one_compact_ascii_line(self, tmp_path):  # M67; R5.5
        # a utility's name out of ASCII (a fixture): the line must hold it escaped
        _, e = build(tmp_path, utilities={"H-101": "Fired Heat   300 °C"})
        row = e.evaluate(e.base_request()).row
        text = e.ledger.path.read_bytes().decode("ascii")
        compact = json.dumps(
            row, ensure_ascii=True, allow_nan=False, separators=(",", ":")
        )
        assert text == compact + "\n"

    def test_k38_the_search_folder_must_exist(self, tmp_path):  # M68
        absent = tmp_path / "absent"
        with pytest.raises(ev.EvaluatorError, match="not a folder"):
            _r4_evaluator_of(absent)
        assert not absent.exists()

    def test_k39_a_line_with_nan_is_refused(self, tmp_path):  # M91
        folder = tmp_path / "search"
        folder.mkdir()
        (folder / ev.LEDGER_NAME).write_bytes(b'{"eval_id": 1, "acq_s": NaN}\n')
        with pytest.raises(ev.EvaluatorError, match="line 1"):
            build(tmp_path)


# -- points 1, 5, 8 and 12: the row ------------------------------------------------------------


class TestPortR4Row:
    def test_k43_row_slots(self, tmp_path):  # M77, M79, M80, M105
        _, e = build(tmp_path, utilities={"H-101": "Fired Heat"})
        row = e.evaluate(e.base_request()).row
        assert "verifies" not in row
        assert row["raw"]["utilities"] == {"H-101": "Fired Heat"}
        assert row["manifest_sha256"] == SHA and row["run_id"] == "r-test"

    def test_k22_warm_start_noise_only_on_drift_rows(self, tmp_path):  # M62, M63
        _, e = build(tmp_path)
        base = e.evaluate(e.base_request()).row
        drift = e.evaluate(e.check_request("drift_check", 1)).row
        # no engine: no metric is tested, so null (second task, point 2)
        assert "warm_start_noise" not in base and drift["warm_start_noise"] is None

    def test_k26_a_raw_read_of_its_own_joins_the_snapshot(self, tmp_path):  # M75
        own = Read(object="stream", name="Column Feed", member="Temperature", unit="C")
        raw = {**RAW, "bed_T_out_C": {**RAW["bed_T_out_C"], "E-103 inlet": own}}
        backend, e = build(tmp_path, raw_reads=raw)
        row = e.evaluate(e.base_request()).row
        assert row["raw"]["bed_T_out_C"]["E-103 inlet"] == pytest.approx(
            backend.temperature("Column Feed")
        )


# -- points 5 (a) and 7: solve_s and cf.Run() ----------------------------------------------------


class TestPortR4SolveTime:
    def test_k10_solve_s_runs_from_the_release_to_the_flags(self, tmp_path):  # M33, M39
        backend, e = build(tmp_path)
        row = e.evaluate(e.base_request()).row
        assert row["solve_s"] == pytest.approx(
            fake.TIMES_S["warm_solve"], abs=5 * fake.TIMES_S["read"]
        )
        assert _r4_runs(backend) == 0  # every column converged: no cf.Run()

    def test_k11_a_slow_settle_is_timed_until_the_flags_read_false(
        self, tmp_path
    ):  # M35, M38
        _, e = build(tmp_path, regions=(region("slow_settle"),))
        row = e.evaluate(e.base_request()).row
        low = fake.TIMES_S["warm_solve"] + fake.TIMES_S["slow_settle"]
        assert low <= row["solve_s"] <= low + 0.5 + 0.01  # one 0.5 s poll at most
        assert ev.QUIESCENCE_POLL_S == 0.5

    def test_k13_an_unconverged_column_is_run_once_and_timed(
        self, tmp_path
    ):  # M34, M40
        backend, e = build(tmp_path, regions=(region("column_cap"),))
        row = e.evaluate(e.base_request()).row
        assert _r4_runs(backend) == 1
        release, run = fake.CAP_TIMES_S[1000]
        assert row["solve_s"] == pytest.approx(release + run, abs=0.01)


# -- point 7: quiescence ---------------------------------------------------------------------


class TestPortR4Quiescence:
    def test_k46_values_still_moving_after_the_flags_are_waited_for(
        self, tmp_path
    ):  # M36, M37, M88
        def lookup(backend):
            inner = stand_in(backend)

            def wrapped(word, name):
                obj = inner(word, name)
                if (word, name) == ("energy_stream", "Q-E-101"):

                    class Proxy:
                        HeatFlow = _r4_DriftingDuty(backend, obj.HeatFlow)

                    return Proxy()
                return obj

            return wrapped

        own = Read(object="energy_stream", name="Q-E-101", member="HeatFlow", unit="kW")
        raw = {**RAW, "duties_kW": {**RAW["duties_kW"], "E-101": own}}
        _, e = build(tmp_path, lookup=lookup, raw_reads=raw)
        row = e.evaluate(e.base_request()).row
        duty = fake.ENERGY_STREAMS["Q-E-101"][1]
        assert row["raw"]["duties_kW"]["E-101"] == pytest.approx(
            duty * row["scale_factor"]
        )


# -- point 9: time ------------------------------------------------------------------------------


class TestPortR4Deadlines:
    def test_k47_a_hanging_gate_read(self, tmp_path):  # M45, M46, M47, M48
        stalls: list[float] = []
        backend, e = build(
            tmp_path,
            lookup=lambda b: _r4_hanging_gate_read(stand_in(b), b, stalls),
        )
        row = e.evaluate(e.base_request()).row
        assert row["gate"]["failure_label"] == "timeout" and row["n_solves"] == 2
        killed = [c.t for c in backend.calls if c.kind == "kill"]
        assert killed[0] - stalls[0] == pytest.approx(30.0, abs=0.5)  # eval_timeout_s
        e.evaluate(moved(e, H101_Tout=630.0))  # restarts 2 and 3, no solve completed
        with pytest.raises(RestartLimit):
            e.evaluate(moved(e, H101_Tout=631.0))

    def test_k48_a_verify_save_that_hangs_is_a_timeout_after_one_try(
        self, tmp_path
    ):  # M89; one try for F1's verify (amendment 180, 180.5, item 2)
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        backend.stall = "simulation_case.SaveAs"
        row = e.evaluate(e.check_request("verify", 1)).row
        assert row["gate"]["failure_label"] == "timeout" and row["n_solves"] == 1

    def test_k49_a_reopen_that_hangs_twice_is_the_error_exit(self, tmp_path):  # M90
        """Amendment 180, 180.5, item 2: F1's verify is tried once, so its reopen that hangs
        gives its timeout row; the next verify's restart cannot reopen base.hsc, the error
        exit (before, the verify's own retry met it)."""
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        e.evaluate(moved(e, H101_Tout=630.0))  # a second subject for F1's next verify
        backend.stall = "application.SimulationCases.Open"
        row = e.evaluate(e.check_request("verify", 1)).row
        assert row["gate"]["failure_label"] == "timeout"
        with pytest.raises(SessionError, match="after a restart") as raised:
            e.evaluate(e.check_request("verify", 2))
        assert not isinstance(raised.value, SessionTimeout)

    def test_f1_a_stalled_hold_writes_and_releases_nothing(self, tmp_path):
        backend, e = build(tmp_path)
        backend.stall = "solver.CanSolve"  # the hold's put stalls, on both attempts
        row = e.evaluate(e.base_request()).row
        kinds = [c.kind for c in backend.calls]
        assert row["n_solves"] == 0 and "release" not in kinds and "write" not in kinds


# -- points 10 and 12: after a failed point, check rows -------------------------------------------


class TestPortR4Recovery:
    def test_k16_a_failed_search_row_does_not_switch_to_cold(self, tmp_path):  # M51
        backend, e = build(tmp_path, regions=(region("balance_off"),))
        e.evaluate(e.base_request())
        backend.regions = ()
        e.evaluate(moved(e, H101_Tout=630.0))
        n = opens(backend)
        e.evaluate(moved(e, H101_Tout=631.0))
        assert opens(backend) == n and not e.cold

    def test_k17_a_verify_row_opens_base_cold(self, tmp_path):  # M52
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        n = opens(backend)
        e.evaluate(e.check_request("verify", 1))
        assert opens(backend) == n + 1

    def test_k20_the_verified_folder_is_made(self, tmp_path):  # M60
        _, e = build(tmp_path)
        e.evaluate(e.base_request())
        assert not (tmp_path / "search" / ev.VERIFIED_DIR).exists()
        e.evaluate(e.check_request("verify", 1))
        assert (tmp_path / "search" / ev.VERIFIED_DIR).is_dir()

    def test_k21_a_failed_verify_saves_nothing(self, tmp_path):  # M59
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        backend.regions = (region("balance_off"),)
        row = e.evaluate(e.check_request("verify", 1)).row
        assert row["gate"]["status"] == "failed"
        saved = str((tmp_path / "search" / ev.VERIFIED_DIR / "1.hsc").resolve())
        assert saved not in backend.files

    def test_k50_an_eps_pair_saves_nothing(self, tmp_path):  # M103
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        e.evaluate(e.check_request("eps_pair", 1))
        saved = str((tmp_path / "search" / ev.VERIFIED_DIR / "1.hsc").resolve())
        assert saved not in backend.files


# -- point 11: settings sets ------------------------------------------------------------------


class TestPortR4Settings:
    def test_k18_a_reopened_case_gets_the_search_set_again(self, tmp_path):  # M53
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        backend.regions = (region("balance_off"),)
        e.evaluate(moved(e, H101_Tout=630.0))  # failed: the next point reopens
        backend.regions = ()
        e.evaluate(moved(e, H101_Tout=631.0))
        assert caps(backend) == [1000, 1000] and backend.settings["column_cap"] == 1000

    def test_k19_a_refused_setting_is_the_error_exit(self, tmp_path):  # M56
        refused = dict(SEARCH_SET)
        refused[("recycle", "RCY-1", "TempSensitivityValue")] = 20.0
        _, e = build(tmp_path, search_settings=refused)
        with pytest.raises(ev.EvaluatorError, match="refused"):
            e.evaluate(e.base_request())
        assert not e.ledger.path.exists()

    def test_k42_the_set_is_written_in_the_hold_before_the_writes(
        self, tmp_path
    ):  # M58
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        kinds = [c.kind for c in backend.calls]
        hold = kinds.index("hold")  # the session's Visible put is a "setting" before it

        def first(kind):
            return next(i for i, k in enumerate(kinds) if k == kind and i > hold)

        assert hold < first("setting") < first("write") < first("release")


# -- points 8, 13 and 14: construction and identities --------------------------------------------


class TestPortR4Construction:
    def test_k34_an_entry_member_outside_the_table_is_refused(self, tmp_path):  # M86
        entry = json.loads(json.dumps(FLOW_ENTRY))
        entry["id"] = "benzene_volume_flow"
        entry["read"]["member"] = "IdealLiquidVolumeFlow"
        # R2.2: the message names a member that is not exactly a name of the table
        with pytest.raises(
            ev.EvaluatorError, match="outcome entry benzene_volume_flow.*not exactly"
        ):
            build(tmp_path, data=with_entries(cs4_json(), entry))

    def test_k23_the_reporting_set_moves_the_inputs_hash(self, tmp_path):  # M69, M71
        _, e = build(tmp_path)
        e.evaluate(e.base_request())
        e.close()  # one Evaluator per search folder at a time (second task, point 4)
        with pytest.raises(ev.EvaluatorError, match="evaluator_inputs_sha256"):
            build(tmp_path, reporting_settings={**REPORTING_SET, _r4_CAP: 20000})

    def test_k24_the_code_version_is_pinned_and_moves_the_id(
        self, monkeypatch
    ):  # M72, M73
        assert ev.EVALUATION_CODE_VERSION == "3"
        data, s = cs4_json(), settings()
        one = ev.search_id(SHA, data, s)
        monkeypatch.setattr(ev, "EVALUATION_CODE_VERSION", "test-next-version")
        assert ev.search_id(SHA, data, s) != one

    def test_k25_initial_outside_its_bounds_is_refused(self, tmp_path):  # M74
        data = cs4_json()
        data["variables"][0]["initial"] = 700.0
        with pytest.raises(ev.EvaluatorError, match="outside"):
            build(tmp_path, data=data)


# -- tests ported from the review's R5 (i_e1_review_note.md) --------------------------------


_r5_SCHEMA_ORDER = [
    "eval_id",
    "run_id",
    "base_case_id",
    "manifest_sha256",
    "origin",
    "x",
    "gate",
    "recovery_rung",
    "n_solves",
    "solve_s",
    "acq_s",
    "scale_factor",
    "raw",
    "e2_breakdown",
    "metrics",
    "derived",
    "tolerances",
]
"""Schemas section 7's slots of a search row, in order."""

_r5_CHECK_ORDER = _r5_SCHEMA_ORDER[:5] + ["verifies"] + _r5_SCHEMA_ORDER[5:]
"""A check row adds ``verifies`` after ``origin``."""

_r5_CODE_SIDE = [
    "settings_sha256",
    "evaluator_inputs_sha256",
    "e2_flags",
    "recovery",
]
"""The code-side slots after ``tolerances`` of every row but a drift check's, which holds
``warm_start_noise`` before ``e2_flags`` (CODE_SIDE_SLOTS; second task, point 1)."""


def _r5_make(
    tmp_path,
    *,
    backend=None,
    folder=None,
    run_id="r-test",
    base_case_id="bc-test",
    data=None,
    settings_data=None,
    regions=(),
    lookup=None,
    **kw,
):
    """build() with a run id, a base case id and a backend of the test's own (build()
    fixes the first two); the beds are wrapped by stand_in() as build() wraps them."""
    backend = backend or fake.FakeHysys(regions=regions)
    backend.add_case(BASE)
    session = backend.session()
    session.start()
    folder = folder or tmp_path / "search"
    folder.mkdir(parents=True, exist_ok=True)
    evaluator = ev.Evaluator(
        session=session,
        lookup=lookup(backend) if lookup else stand_in(backend),
        base_case_path=BASE,
        search_folder=folder,
        variables=parse_variables(data or cs4_json()),
        inputs=INPUTS,
        settings=settings_data or settings(),
        run_id=run_id,
        base_case_id=base_case_id,
        manifest_sha256=SHA,
        sleep=backend.clock.sleep,
        clock=backend.clock,
        **{
            "search_settings": SEARCH_SET,
            "reporting_settings": REPORTING_SET,
            "bed_areas_m2": AREAS,
            "reference_flows_kgmole_h": FLOWS,
            "raw_reads": RAW,
            **kw,
        },
    )
    return backend, evaluator


def _r5_append_line(evaluator, row: dict) -> None:
    """Append a row the test forged, as E1 writes one (one line of ASCII JSON)."""
    with open(evaluator.ledger.path, "ab") as handle:
        handle.write((json.dumps(row, separators=(",", ":")) + "\n").encode("ascii"))


def _r5_tiny_product_flows(tiny: float):
    """The fake's flows with the product's benzene cut to ``tiny`` kgmole/h and the rest
    sent to S16, so that the balance holds and the flow stays above 0."""
    original = fake.FakeHysys._flows

    def flows(self, stream):
        table = original(self, stream)
        if table is None or stream not in ("Benzene", "Benzene Product", "S16"):
            return table
        moved_out = original(self, "Benzene")[3] - tiny
        out = list(table)
        out[3] = out[3] + moved_out if stream == "S16" else tiny
        return tuple(out)

    return flows


# -- (a) conformance of the row ---------------------------------------------------------------


class TestPortR5RowConformance:
    def test_search_row_keys_follow_the_schema_then_the_code_side_slots(self, tmp_path):
        _, e = build(tmp_path)
        row = e.evaluate(e.base_request()).row
        assert list(row) == _r5_SCHEMA_ORDER + _r5_CODE_SIDE
        assert set(_r5_CODE_SIDE) <= set(ev.CODE_SIDE_SLOTS)
        assert list(row["gate"]) == list(gate.RECORD_KEYS)
        assert list(lines(e)[0]) == list(row)  # the stored line keeps the order

    def test_check_rows_add_verifies_after_origin(self, tmp_path):
        _, e = build(tmp_path)
        e.evaluate(e.base_request())
        verify = e.evaluate(e.check_request("verify", 1)).row
        assert list(verify) == _r5_CHECK_ORDER + _r5_CODE_SIDE
        drift = e.evaluate(e.check_request("drift_check", 1)).row
        assert list(drift) == _r5_CHECK_ORDER + list(ev.CODE_SIDE_SLOTS)
        # no engine, so no metric is tested: null (i_interface_change.md, 2.3)
        assert drift["warm_start_noise"] is None and drift["tolerances"] == "search"
        pair = e.evaluate(e.check_request("eps_pair", 1)).row
        assert pair["tolerances"] == "reporting" and "warm_start_noise" not in pair

    def test_types_of_an_ok_row(self, tmp_path):
        _, e = build(tmp_path)
        row = e.evaluate(e.base_request()).row
        assert type(row["eval_id"]) is int and type(row["n_solves"]) is int
        assert type(row["solve_s"]) is float and row["acq_s"] is None
        assert type(row["scale_factor"]) is float and row["recovery_rung"] == 0
        assert all(type(v) is float for v in row["x"].values())
        product = row["raw"]["product"]
        assert type(product["benzene_mass_flow_kg_h"]) is float
        assert type(product["x_benzene"]) is float  # schemas: "x_benzene": 0.9950
        assert row["e2_breakdown"] is None and row["metrics"] is None
        assert row["derived"] is None and row["e2_flags"] is None  # no engine

    def test_a_reflux_ratio_read_is_refused_until_its_member_is_in_the_table(
        self, tmp_path
    ):
        # R5 asked that the reflux_ratio group can be filled (schemas section 7:
        # "reflux_ratio": 1.62). Point 8 keeps the member table closed ("any other member
        # refused at build"), and RAW_GROUPS' docstring holds the group open for session K
        # (R1.6): a RefluxRatio read is refused when the Evaluator is built.
        read = Read(
            object="column_flowsheet", name=fake.COLUMN, member="RefluxRatio", unit="-"
        )
        assert "reflux_ratio" in ev.RAW_GROUPS
        with pytest.raises(
            ev.EvaluatorError, match="'RefluxRatio' is not exactly a name"
        ):
            build(tmp_path, raw_reads={"reflux_ratio": {"T-101": read}})

    def test_solve_s_of_a_com_error_after_release_excludes_the_confirmation(
        self, tmp_path
    ):
        # point 5(a): solve_s = release until the flags first read False, plus each
        # cf.Run() until its flags read False; "the quiescence confirmation is kept out
        # of it" (R5.2, fixed). Here cf.Run() raises at once after the confirmation.
        class RunFails:
            def __init__(self, inner):
                object.__setattr__(self, "_inner", inner)

            def __getattr__(self, name):
                if name == "Run":

                    def run():
                        raise fake.hysys_error(fake.E_FAIL)

                    return run
                return getattr(self._inner, name)

            def __setattr__(self, name, value):
                setattr(self._inner, name, value)

        def lookup(backend):
            beds = stand_in(backend)

            def find(word, name):
                obj = beds(word, name)
                return RunFails(obj) if word == "column_flowsheet" else obj

            return find

        backend, e = build(tmp_path, regions=(region("column_cap"),), lookup=lookup)
        row = e.evaluate(e.base_request()).row
        assert row["gate"]["failure_label"] == "com_error"
        assert row["gate"]["hidden"]["com_error"]["step"] == "solve"
        release = next(c for c in backend.calls if c.kind == "release")
        solved = next(
            c for c in backend.calls if c.kind == "solve" and c.t >= release.t
        )
        span = solved.t - release.t  # the release's solve; the flag reads follow it
        assert row["n_solves"] == 1
        assert span <= row["solve_s"] < span + ev.QUIESCENCE_POLL_S
        assert row["solve_s"] == pytest.approx(span, abs=5e-3)


# -- (b) the ledger's robustness --------------------------------------------------------------


class TestPortR5Reopen:
    def test_crash_between_the_append_and_the_return(self, tmp_path, monkeypatch):
        _, e1 = build(tmp_path)

        def crash(*, row, served):
            raise RuntimeError("the process ends after the append")

        monkeypatch.setattr(ev, "Evaluation", crash)
        with pytest.raises(RuntimeError):
            e1.evaluate(e1.base_request())
        monkeypatch.undo()
        stored = lines(e1)
        assert len(stored) == 1
        e1.close()  # the process that ended released its lock
        backend, e2 = build(tmp_path)
        got = e2.evaluate(e2.base_request())
        assert got.served and got.row == stored[0] and backend.solves() == []
        nxt = e2.evaluate(moved(e2, H101_Tout=630.0)).row
        assert nxt["eval_id"] == 2

    def test_crash_between_the_verify_save_and_the_append(self, tmp_path, monkeypatch):
        backend, e1 = build(tmp_path)
        e1.evaluate(e1.base_request())

        def lost(self, row):
            raise OSError("the disk went away")

        monkeypatch.setattr(ev.Ledger, "append", lost)
        with pytest.raises(OSError):
            e1.evaluate(e1.check_request("verify", 1))
        monkeypatch.undo()
        saved = str((tmp_path / "search" / ev.VERIFIED_DIR / "1.hsc").resolve())
        assert saved in backend.files and len(lines(e1)) == 1
        e1.close()
        backend2, e2 = build(tmp_path)
        verify = e2.evaluate(e2.check_request("verify", 1))
        assert not verify.served and verify.row["eval_id"] == 2
        assert saved in backend2.files  # the verify's case is saved again

    def test_served_row_equals_what_a_reopen_gives(self, tmp_path):
        _, e1 = build(tmp_path)
        made = e1.evaluate(e1.base_request()).row
        served = e1.evaluate(e1.base_request()).row
        e1.close()
        _, e2 = build(tmp_path)
        assert made == served == e2.ledger.rows[0] == e2.evaluate(e2.base_request()).row


class TestPortR5OtherRunsAndBaseCases:
    def test_a_ledger_written_by_another_run_id_is_served(self, tmp_path):
        _, e1 = _r5_make(tmp_path, run_id="r-1")
        base = e1.evaluate(e1.base_request()).row
        point = e1.evaluate(moved(e1, H101_Tout=630.0)).row
        e1.close()
        backend, e2 = _r5_make(tmp_path, run_id="r-2")
        assert e2.evaluate(e2.base_request()) == ev.Evaluation(base, True)
        assert e2.evaluate(moved(e2, H101_Tout=630.0)) == ev.Evaluation(point, True)
        assert backend.solves() == []
        verify = e2.evaluate(e2.check_request("verify", 2)).row
        assert verify["run_id"] == "r-2" and verify["eval_id"] == 3

    def test_rows_of_another_base_case_are_never_served(self, tmp_path):
        _, ea = _r5_make(tmp_path, base_case_id="bc-A")
        ea.evaluate(ea.base_request())
        ea.evaluate(moved(ea, H101_Tout=630.0))
        ea.close()
        _, eb = _r5_make(tmp_path, base_case_id="bc-B")
        with pytest.raises(ev.EvaluatorError, match="base row"):
            eb.evaluate(moved(eb, H101_Tout=630.0))
        base_b = eb.evaluate(eb.base_request())
        assert not base_b.served and base_b.row["eval_id"] == 3
        assert not eb.evaluate(moved(eb, H101_Tout=630.0)).served
        with pytest.raises(ev.EvaluatorError, match="another base case"):
            eb.evaluate(eb.check_request("verify", 2))  # a check row of such a row

    def test_another_base_case_with_its_own_cross_sections_is_refused(self, tmp_path):
        # R5 asked that the inputs hash be checked within a base case only. Point 13
        # keeps it over the whole ledger ("opening a ledger whose rows hold another value
        # is the error exit"): base case B with its own cross-sections is refused, and
        # base case B under the ledger's inputs opens it.
        _, ea = _r5_make(tmp_path, base_case_id="bc-A")
        ea.evaluate(ea.base_request())
        ea.close()
        with pytest.raises(ev.EvaluatorError, match="evaluator_inputs_sha256"):
            _r5_make(
                tmp_path,
                base_case_id="bc-B",
                bed_areas_m2={"R101_V1": 3.0, "R101_V2": 2.0},
            )
        _, eb = _r5_make(tmp_path, base_case_id="bc-B")
        assert [r["base_case_id"] for r in eb.ledger.rows] == ["bc-A"]


class TestPortR5Cut:
    def test_a_file_of_one_partial_line_and_an_empty_file(self, tmp_path):
        folder = tmp_path / "search"
        folder.mkdir()
        partial = '{"eval_id": 1, "x": {"é'.encode()
        (folder / ev.LEDGER_NAME).write_bytes(partial)
        _, e = build(tmp_path)
        assert e.ledger.rows == [] and (folder / ev.LEDGER_NAME).read_bytes() == b""
        assert e.ledger.cut == partial
        assert e.evaluate(e.base_request()).row["eval_id"] == 1

    def test_a_complete_row_without_its_line_end_is_cut(self, tmp_path):
        # R5 asked that a complete row without its line end be kept. Point 4 renders the
        # plan's row LED as "a last line without its `\n` is cut at open": the row is cut
        # and its point is solved again under the same eval_id.
        _, e = build(tmp_path)
        e.evaluate(e.base_request())
        e.close()
        unended = e.ledger.path.read_bytes().rstrip(b"\n")
        assert json.loads(unended)["eval_id"] == 1  # a whole JSON row
        e.ledger.path.write_bytes(unended)
        _, again = build(tmp_path)
        assert again.ledger.rows == [] and again.ledger.cut == unended
        assert again.ledger.path.read_bytes() == b""
        redo = again.evaluate(again.base_request())
        assert not redo.served and redo.row["eval_id"] == 1


class TestPortR5Unicode:
    def test_unicode_names_round_trip(self, tmp_path):
        data = cs4_json()
        for v in data["variables"]:
            if v["id"] == "purge":
                v["id"] = "purge_é_净化"
        raw = {"duties_kW": {"T-101/再沸器": RAW["duties_kW"]["T-101/reb"]}}
        kw = {
            "data": data,
            "run_id": "r-测试-ü",
            "base_case_id": "bc-é",
            "raw_reads": raw,
            "utilities": {"T-101/再沸器": "MP Steam – ü"},
        }
        _, e1 = _r5_make(tmp_path, **kw)
        row = e1.evaluate(e1.base_request()).row
        assert row["gate"]["status"] == "ok" and "purge_é_净化" in row["x"]
        e1.close()
        _, e2 = _r5_make(tmp_path, **kw)
        got = e2.evaluate(e2.base_request())
        assert got.served and got.row == row
        # rows are ASCII JSON lines (i_interface_change.md, 3.11): the names are escaped
        assert e2.ledger.path.read_bytes().isascii()
        assert lines(e2) == [row]

    def test_a_lone_surrogate_in_a_name_gives_its_row_as_an_ascii_escape(
        self, tmp_path
    ):
        # R5: with UTF-8 lines a lone surrogate could not be encoded after the solve, so
        # the solved point had no row. Rows are ASCII JSON now (i_interface_change.md,
        # 3.11): the surrogate is written as an escape and reads back.
        backend, e = _r5_make(tmp_path, run_id="r-\ud800")
        row = e.evaluate(e.base_request()).row
        assert len(backend.solves()) >= 1 and row["run_id"] == "r-\ud800"
        assert lines(e) == [row]
        assert "\\ud800" in e.ledger.path.read_bytes().decode("ascii")
        e.close()
        _, again = _r5_make(tmp_path, run_id="r-\ud800")
        got = again.evaluate(again.base_request())
        assert got.served and got.row == row


class TestPortR5Numbers:
    def test_extreme_floats_round_trip_exactly(self, tmp_path):
        folder = tmp_path / "f"
        folder.mkdir()
        x = {
            "max": 1.7976931348623157e308,
            "subnormal": 5e-324,
            "negzero": -0.0,
            "tenth": 0.1 + 0.2,
            "tiny": 1e-300,
            "big": 1e300,
        }
        stored = ev.Ledger(folder).append({"eval_id": 1, "x": x})
        again = ev.Ledger(folder).rows[0]
        assert again == stored and ev._same_x(again["x"], x)
        assert all(type(v) is float and v == x[k] for k, v in again["x"].items())
        assert math.copysign(1.0, again["x"]["negzero"]) == -1.0

    def test_a_product_flow_whose_s_overflows_gives_a_no_product_row(
        self, tmp_path, monkeypatch
    ):
        # the product's flow is above 0 but so small that s overflows: scale_factor gives
        # None and the point is no_product, with its row (i_interface_change.md, 3.13;
        # R5.6; B1: one row per solve)
        monkeypatch.setattr(fake.FakeHysys, "_flows", _r5_tiny_product_flows(1e-310))
        backend, e = build(tmp_path)
        row = e.evaluate(e.base_request()).row
        assert row["gate"]["status"] == "failed"
        assert row["gate"]["failure_label"] == "no_product"
        assert row["scale_factor"] is None and row["raw"] is None
        assert len(backend.solves()) >= 1 and lines(e) == [row]

    @pytest.mark.parametrize("raw_reads", [RAW, {}], ids=["duty_reads", "no_raw_reads"])
    def test_a_product_flow_whose_scaled_reads_overflow_still_gives_its_row(
        self, tmp_path, monkeypatch, raw_reads
    ):
        # R5's test at a flow just above it: s = 1e4 / (1e-305 x 78.11) ~ 1.3e307 is
        # finite (scale_factor returns it), but s x H-101's 8400 kW and s x bed 1's
        # 29.82 m3 overflow. B1 (one row per solve, failures included) and R5.6's fix
        # ("the point is no_product", a row) ask for a row all the same.
        monkeypatch.setattr(fake.FakeHysys, "_flows", _r5_tiny_product_flows(1e-305))
        backend, e = build(tmp_path, raw_reads=raw_reads)
        row = e.evaluate(e.base_request()).row
        assert len(backend.solves()) >= 1 and lines(e) == [row]


class TestPortR5LookupKeys:
    def test_the_order_of_x_keys_does_not_matter(self, tmp_path):
        backend, e = build(tmp_path)
        row = e.evaluate(e.base_request()).row
        x = dict(reversed(list(e.base_request().x.items())))
        solves = len(backend.solves())
        got = e.evaluate(ev.Request(x=x, origin="base"))
        assert got.served and got.row == row and len(backend.solves()) == solves

    def test_int_against_float(self, tmp_path):
        _, e = build(tmp_path)
        e.evaluate(e.base_request())
        row = e.evaluate(moved(e, T101_P=300)).row
        assert type(row["x"]["T101_P"]) is float and row["x"]["T101_P"] == 300.0
        assert e.evaluate(moved(e, T101_P=300.0)).served
        text = e.ledger.path.read_text(encoding="ascii")
        assert '"T101_P":300.0' in text
        e.close()
        e.ledger.path.write_text(
            text.replace('"T101_P":300.0', '"T101_P":300'), encoding="ascii"
        )
        _, again = build(tmp_path)
        assert again.evaluate(moved(again, T101_P=300.0)).served
        assert again.evaluate(moved(again, T101_P=300)).served

    def test_every_field_survives_the_json_round_trip(self, tmp_path):
        backend, e = build(tmp_path)
        rows = [e.evaluate(e.base_request()).row]
        backend.regions = (region("column_cap"),)
        rows.append(e.evaluate(moved(e, H101_Tout=630.0)).row)  # a failed row
        assert rows[-1]["gate"]["status"] == "failed"
        backend.regions = ()
        rows.append(e.evaluate(e.check_request("verify", 1)).row)
        rows.append(e.evaluate(e.check_request("drift_check", 1)).row)
        backend.stall = "solver.CanSolve"
        rows.append(e.evaluate(moved(e, H101_Tout=631.0)).row)  # timeout
        backend.stall = None
        assert rows[-1]["gate"]["failure_label"] == "timeout"
        stored = lines(e)
        assert stored == rows
        for row in rows:
            for key, value in row.items():
                assert json.loads(json.dumps(value, allow_nan=False)) == value, key
        assert e.evaluate(moved(e, H101_Tout=631.0)).served  # a timeout row is served

    def test_a_stored_row_whose_x_lacks_a_key_or_holds_an_extra_one(self, tmp_path):
        _, e = build(tmp_path)
        base = e.evaluate(e.base_request()).row
        refusals = {
            2: ("lacks", r"missing \['purge'\]"),
            3: ("structural", r"structural variables \['T101_N'\]"),
            4: ("unknown", r"unknown \['foo'\]"),
        }
        for eval_id, (change, _) in refusals.items():
            forged = json.loads(json.dumps(base))
            forged.update(eval_id=eval_id, origin="screening")
            forged["x"]["H101_Tout"] = 630.0
            if change == "lacks":
                del forged["x"]["purge"]
            elif change == "structural":
                forged["x"]["T101_N"] = 25.0
            else:
                forged["x"]["foo"] = 1.0
            _r5_append_line(e, forged)
        e.close()
        _, again = build(tmp_path)
        assert not again.evaluate(moved(again, H101_Tout=630.0)).served
        for eval_id, (_, refusal) in refusals.items():
            with pytest.raises(ev.EvaluatorError, match=refusal):
                again.evaluate(again.check_request("verify", eval_id))
        assert [r["eval_id"] for r in lines(again)] == [1, 2, 3, 4, 5]


class TestPortR5TwoEvaluators:
    def test_a_second_evaluator_waits_for_the_first_and_eval_ids_stay_unique(
        self, tmp_path
    ):
        # R5 showed a stale first Evaluator writing a second eval_id 2 after a second
        # one had opened the ledger. The lock (i_interface_change.md, 2.1 and 2.2): the
        # second is refused while the first holds it, the first keeps writing, and once
        # closed the first writes nothing more.
        _, e1 = build(tmp_path)
        e1.evaluate(e1.base_request())
        with pytest.raises(ev.EvaluatorError, match="another Evaluator"):
            build(tmp_path)
        assert e1.evaluate(moved(e1, H101_Tout=631.0)).row["eval_id"] == 2
        e1.close()
        _, e2 = build(tmp_path)
        assert e2.evaluate(moved(e2, H101_Tout=630.0)).row["eval_id"] == 3
        with pytest.raises(ev.EvaluatorError, match="closed"):
            e1.evaluate(moved(e1, H101_Tout=632.0))
        e2.close()
        assert [r["eval_id"] for r in lines(e2)] == [1, 2, 3]
        _, e3 = build(tmp_path)  # a later open accepts the ledger
        assert [r["eval_id"] for r in e3.ledger.rows] == [1, 2, 3]


class TestPortR5FailedAppend:
    def test_a_partial_append_is_cut_before_the_next_append(
        self, tmp_path, monkeypatch
    ):
        # plan, row LED: "a truncated last line is cut from the file before anything is
        # appended" (R5.8, fixed): a fragment that E1's own failed write leaves is cut
        # before the retried point's row, and a later open accepts the ledger.
        _, e = build(tmp_path)
        e.evaluate(e.base_request())

        class HalfWrite:
            def __init__(self, handle):
                self.handle = handle

            def __enter__(self):
                return self

            def __exit__(self, *exc):
                self.handle.close()

            def write(self, data):
                self.handle.write(data[: len(data) // 2])
                self.handle.flush()
                raise OSError(28, "No space left on device")

        def half_open(path, mode="r", *args, **kwargs):
            handle = builtins.open(path, mode, *args, **kwargs)
            return HalfWrite(handle) if mode == "ab" else handle

        monkeypatch.setattr(ev, "open", half_open, raising=False)
        with pytest.raises(OSError):
            e.evaluate(moved(e, H101_Tout=630.0))
        monkeypatch.delattr(ev, "open")
        assert [r["eval_id"] for r in e.ledger.rows] == [1]  # nothing stored
        # a line that may be on disk is never appended twice in one process
        with pytest.raises(ev.EvaluatorError, match="open the ledger again"):
            e.evaluate(moved(e, H101_Tout=630.0))
        e.close()
        _, again = build(tmp_path)  # a later open cuts the fragment
        assert again.ledger.cut and [r["eval_id"] for r in again.ledger.rows] == [1]
        row = again.evaluate(moved(again, H101_Tout=630.0)).row
        assert row["eval_id"] == 2 and [r["eval_id"] for r in lines(again)] == [1, 2]


class TestPortR5LineSeparators:
    def test_a_name_with_u2028_reads_back_as_one_line(self, tmp_path):
        # ensure_ascii=True (i_interface_change.md, 3.11): U+2028 is escaped, so a
        # reader that splits on every line separator still sees one row per line
        _, e = _r5_make(tmp_path, base_case_id="bc-\u2028A")
        row = e.evaluate(e.base_request()).row
        assert ev.Ledger(e.ledger.folder).rows == [row]  # E1's reader
        assert lines(e) == [row]
        text = e.ledger.path.read_bytes().decode("ascii")
        assert len(text.splitlines()) == 1 and "\\u2028" in text


class TestPortR5Sequence:
    def test_the_call_order_of_a_verify_row_and_the_next_search_row(self, tmp_path):
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        start = len(backend.calls)
        e.evaluate(e.check_request("verify", 1))
        e.evaluate(moved(e, H101_Tout=630.0))
        kinds = [c.kind for c in backend.calls[start:] if c.kind != "solve"]
        squeezed = [k for i, k in enumerate(kinds) if i == 0 or kinds[i - 1] != k]
        # verify: reopen, hold, its set, its writes, release, save; then the next row:
        # hold, the search set written back, its writes, release (no reopen: warm)
        assert squeezed == [
            "close",
            "open",
            "hold",
            "setting",
            "write",
            "release",
            "save",
            "hold",
            "setting",
            "write",
            "release",
        ], squeezed

    def test_a_hit_and_a_spent_budget_make_no_com_call(self, tmp_path):
        backend, e = build(tmp_path, settings_data=settings(budget=1))
        e.evaluate(e.base_request())
        start = len(backend.calls)
        assert e.evaluate(e.base_request()).served
        with pytest.raises(ev.BudgetSpent):
            e.evaluate(moved(e, H101_Tout=630.0))
        assert backend.calls[start:] == []


# -- tests ported from the review's R6 (i_e1_review_note.md) --------------------------------


_r6_BASE_KEY = str(Path(BASE).resolve())


# -- helpers --------------------------------------------------------------------------------


def _r6_fake_key(word: str, name: str, member: str) -> str:
    """The key of a settings member in ``FakeHysys.settings``."""
    return "column_cap" if word == "column_flowsheet" else f"{name}.{member}"


def _r6_expected_settings(settings_set: dict) -> dict:
    """What the fake's settings read once ``settings_set`` is written over base.hsc's."""
    out = fake.base_settings()
    for (word, name, member), value in settings_set.items():
        out[_r6_fake_key(word, name, member)] = value
    return out


def _r6_release_settings(backend, session) -> list[dict]:
    """The fake's settings at every release (an instance wrapper on the session)."""
    seen: list[dict] = []
    original = session.release

    def release():
        seen.append(dict(backend.settings))
        return original()

    session.release = release
    return seen


def _r6_probe(backend, session) -> list[tuple]:
    """R6's Probe: an event log by instance wrappers on the session (never the class)."""
    log: list[tuple] = []
    o_open, o_hold, o_release = session.open, session.hold, session.release
    o_restart, o_save = session.restart, session.save_as

    def open_(path):
        try:
            result = o_open(path)
        except BaseException as error:
            log.append(("open_failed", str(path), type(error).__name__))
            raise
        log.append(("opened", str(Path(path).resolve()), backend.case_gen))
        return result

    def hold():
        log.append(("hold", backend.case_gen, backend.held, session.held))
        return o_hold()

    def release():
        log.append(("release", dict(backend.settings), backend.held))
        return o_release()

    def restart():
        log.append(("restart", session.restarts_without_solve))
        result = o_restart()
        log.append(("restarted",))
        return result

    def save_as(path):
        log.append(("save_as", str(Path(path).resolve()), backend.held, session.held))
        return o_save(path)

    session.open, session.hold, session.release = open_, hold, release
    session.restart, session.save_as = restart, save_as
    return log


def _r6_log_snapshots(monkeypatch, holder: dict) -> None:
    """Log ("snapshot", held) to ``holder["log"]`` at every gate.read_snapshot, E1's
    quiescence reads and the gate's own read alike."""
    original = gate.read_snapshot

    def read_snapshot(lookup, solver, inputs, reads=()):
        log, backend = holder.get("log"), holder.get("backend")
        if log is not None:
            log.append(("snapshot", backend.held))
        return original(lookup, solver, inputs, reads)

    monkeypatch.setattr(gate, "read_snapshot", read_snapshot)


def _r6_attempts(events: list[tuple]) -> list[bool]:
    """For each hold of one evaluate call: whether a successful open of base.hsc happened
    since the previous hold (or the call's start)."""
    out, since = [], 0
    for i, event in enumerate(events):
        if event[0] == "hold":
            window = events[since:i]
            out.append(any(e[0] == "opened" and e[1] == _r6_BASE_KEY for e in window))
            since = i + 1
    return out


def _r6_stall_once(backend, where: str) -> None:
    """Stall the next call named ``where`` until a deadline kills HYSYS; after that kill
    every call answers again."""
    on_kill = backend.table.on_kill

    def killed(pid):
        backend.stall = None
        backend.table.on_kill = on_kill
        on_kill(pid)

    backend.table.on_kill = killed
    backend.stall = where


def _r6_starts(backend) -> int:
    return sum(c.kind == "start" for c in backend.calls)


# -- R6.1: a restart made outside E1 ---------------------------------------------------------


class TestPortR6ExternalRestart:
    @pytest.mark.parametrize("outside", ["restart", "reopen"])
    def test_after_an_outside_restart_the_next_point_reopens_under_the_search_set(
        self, tmp_path, outside
    ):  # R6.1; i_interface_change.md section 3, item 7 ("a restart or a reopen")
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())  # ok: warm, the case holds the search set
        if outside == "restart":
            e.session.restart()  # e.g. G1's restart between points: base.hsc reopened
        else:
            e.session.open(BASE)  # e.g. L reopens base.hsc between points
        assert backend.settings["column_cap"] == 10000  # the saved cap again
        seen = _r6_release_settings(backend, e.session)
        before = opens(backend)
        row = e.evaluate(moved(e, H101_Tout=630.0)).row
        assert row["tolerances"] == "search" and row["gate"]["status"] == "ok"
        assert opens(backend) == before + 1  # E1 reopened base.hsc before its point
        assert seen == [_r6_expected_settings(SEARCH_SET)]  # its set, written again

    def test_an_outside_restart_of_a_dead_session_is_reopened_too(self, tmp_path):
        backend, e = build(tmp_path)  # R6.1
        e.evaluate(e.base_request())
        backend.stall = "real_variable.SetValue"  # after the settings set, at a write
        timed_out = e.evaluate(moved(e, H101_Tout=630.0)).row
        backend.stall = None
        assert timed_out["gate"]["failure_label"] == "timeout"
        assert e.session.app is None  # the retry's write stalled too: HYSYS was killed
        e.session.restart()  # G1 restarts the dead session itself (plan row G1)
        assert backend.settings["column_cap"] == 10000  # base.hsc's saved set
        seen = _r6_release_settings(backend, e.session)
        before = opens(backend)
        row = e.evaluate(moved(e, H101_Tout=631.0)).row
        assert opens(backend) == before + 1  # a session restarted outside E1: reopened
        assert row["tolerances"] == "search" and row["gate"]["status"] == "ok"
        assert seen == [_r6_expected_settings(SEARCH_SET)]


# -- R6.8: the gate's solver is taken under the solve's deadline ----------------------------


class TestPortR6SolverGet:
    def test_a_stall_from_the_gate_on_meets_no_get_of_the_case_solver(
        self, tmp_path, monkeypatch
    ):  # R6.8: the old code raised fake.Stalled here (no deadline)
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        original = ev.Evaluator._gate

        def gate_(self):
            backend.stall = "simulation_case.Solver"  # HYSYS stops answering now
            return original(self)

        monkeypatch.setattr(ev.Evaluator, "_gate", gate_)
        row = e.evaluate(moved(e, H101_Tout=630.0)).row  # no fake.Stalled
        assert row["gate"]["status"] == "ok" and row["n_solves"] == 1
        assert len(backend.table.killed) == 0

    def test_a_stall_at_the_solver_get_for_the_gate_is_ended_by_the_solves_deadline(
        self, tmp_path, monkeypatch
    ):  # R6.8: the get E1 takes for the gate lies inside the solve's deadline
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        original = ev.Evaluator._confirm_quiescent
        armed = {"n": 1}

        def confirm(self):
            original(self)
            if armed["n"]:  # the solve has settled; the next case.Solver is the gate's
                armed["n"] -= 1
                _r6_stall_once(backend, "simulation_case.Solver")

        monkeypatch.setattr(ev.Evaluator, "_confirm_quiescent", confirm)
        row = e.evaluate(moved(e, H101_Tout=630.0)).row
        assert armed["n"] == 0 and len(backend.table.killed) == 1  # the deadline's kill
        assert row["gate"]["status"] == "ok" and row["n_solves"] == 2  # retried once
        assert e.session.restarts_without_solve == 0


# -- R6.2: settings sets that name different members ----------------------------------------


_r6_REPORTING_ONLY = dict(REPORTING_SET)
_r6_REPORTING_ONLY[("recycle", "RCY-2", "FlowSensitivityValue")] = 2.0
_r6_SEARCH_ONLY = dict(SEARCH_SET)
_r6_SEARCH_ONLY[("recycle", "RCY-2", "FlowSensitivityValue")] = 2.0
_r6_SEARCH_WITHOUT_CAP = {
    k: v for k, v in SEARCH_SET.items() if k[2] != "MaximumIterations"
}


class TestPortR6SettingsSets:
    @pytest.mark.parametrize(
        "sets",
        [
            {"reporting_settings": _r6_REPORTING_ONLY},
            # hold item 3 answered as "the lowered cap lives in base.hsc": refused now
            {"search_settings": _r6_SEARCH_WITHOUT_CAP},
            {"search_settings": _r6_SEARCH_ONLY},
        ],
        ids=["reporting_only_member", "search_without_the_cap", "search_only_member"],
    )
    def test_sets_of_different_members_are_refused(self, tmp_path, sets):  # R6.2
        with pytest.raises(ev.EvaluatorError, match="different members"):
            build(tmp_path, **sets)
        assert not (tmp_path / "search" / ev.LEDGER_NAME).exists()

    def test_every_row_runs_under_exactly_the_set_its_tolerances_name(self, tmp_path):
        # R6.2's leak, with both sets naming RCY-2's flow sensitivity (1.0 and 2.0)
        search = dict(SEARCH_SET)
        search[("recycle", "RCY-2", "FlowSensitivityValue")] = 1.0
        reporting = dict(_r6_REPORTING_ONLY)
        sets = {"search": search, "reporting": reporting}
        backend, e = build(
            tmp_path, search_settings=search, reporting_settings=reporting
        )
        seen = _r6_release_settings(backend, e.session)
        e.evaluate(e.base_request())
        e.evaluate(e.check_request("verify", 1))  # the reporting set, ok: stays warm
        before = opens(backend)
        warm = e.evaluate(moved(e, H101_Tout=630.0)).row
        assert opens(backend) == before  # a warm row after the verify
        assert warm["tolerances"] == "search" and warm["gate"]["status"] == "ok"
        backend.regions = (region("balance_off"),)
        e.evaluate(moved(e, H101_Tout=631.0))  # a failed row: the next one reopens
        backend.regions = ()
        e.evaluate(moved(e, H101_Tout=632.0))
        rows = lines(e)
        assert [r["tolerances"] for r in rows] == [
            "search",
            "reporting",
            "search",
            "search",
            "search",
        ]
        for row, at_release in zip(rows, seen, strict=True):  # one release per row
            assert at_release == _r6_expected_settings(sets[row["tolerances"]])

    @pytest.mark.parametrize("verify", [True, False], ids=["after_a_verify", "control"])
    def test_a_reporting_cap_never_reaches_a_warm_search_row(self, tmp_path, verify):
        # R6.2's cap case with the cap in both sets, as the fix requires
        backend, e = build(tmp_path)
        backend.files[fake._key(BASE)]["settings"]["column_cap"] = 1000  # D1 saved it
        seen = _r6_release_settings(backend, e.session)
        e.evaluate(e.base_request())
        if verify:  # cap 10000, ok: the case stays warm
            e.evaluate(e.check_request("verify", 1))
            assert seen[-1]["column_cap"] == 10000
        backend.regions = (fake.Region("column_cap", {"H101_Tout": (0.8, 0.9)}),)
        kills, t0, before = len(backend.table.killed), backend.clock.now, opens(backend)
        row = e.evaluate(moved(e, H101_Tout=630.0)).row  # warm
        assert opens(backend) == before
        assert seen[-1]["column_cap"] == 1000  # the search set's, written in the hold
        assert row["gate"]["failure_label"] == "column_unconverged"
        assert row["n_solves"] == 1 and len(backend.table.killed) == kills  # no kill
        assert backend.clock.now - t0 < 30.0  # about 8 s at cap 1000, not 2 x 30 s


# -- R6.3: returned rows are copies -----------------------------------------------------------


class TestPortR6Copies:
    def test_an_edited_failed_row_admits_no_check_row(self, tmp_path):  # R6.3
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        backend.regions = (region("balance_off"),)
        failed = e.evaluate(moved(e, H101_Tout=630.0)).row
        backend.regions = ()
        failed["gate"]["status"] = "ok"  # a caller's edit, of its own copy
        calls, text = len(backend.calls), e.ledger.path.read_bytes()
        with pytest.raises(ev.EvaluatorError, match="failed row"):
            e.evaluate(e.check_request("verify", failed["eval_id"]))
        assert len(backend.calls) == calls and e.ledger.path.read_bytes() == text
        assert e.ledger.rows[1]["gate"]["status"] == "failed"
        assert lines(e)[1]["gate"]["status"] == "failed"


# -- R6.5: a timeout in the gate's read alone ------------------------------------------------


class TestPortR6GateRead:
    def test_a_timeout_in_the_gate_read_is_retried_from_a_restarted_case(
        self, tmp_path, monkeypatch
    ):
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        original = gate.run_gate
        count = {"n": 0}

        def run_gate(**kw):
            if kw.get("solver") is not None and count["n"] < 2:
                count["n"] += 1
                backend.stall = "solver.IsSolving"  # only the gate's read stalls
                try:
                    return original(**kw)
                finally:
                    backend.stall = None
            return original(**kw)

        monkeypatch.setattr(gate, "run_gate", run_gate)
        before = opens(backend)
        row = e.evaluate(moved(e, H101_Tout=630.0)).row
        assert count["n"] == 2
        assert row["gate"]["failure_label"] == "timeout"
        assert row["gate"]["hidden"]["timeout"] is True and row["n_solves"] == 2
        assert opens(backend) == before + 1  # the restart's reopen
        assert e.session.restarts_without_solve == 1  # no completed_solve: hung reads

    def test_reads_that_always_hang_end_in_restart_limit(self, tmp_path, monkeypatch):
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        original = gate.run_gate

        def run_gate(**kw):
            if kw.get("solver") is None:
                return original(**kw)
            backend.stall = "solver.IsSolving"
            try:
                return original(**kw)
            finally:
                backend.stall = None

        monkeypatch.setattr(gate, "run_gate", run_gate)
        e.evaluate(moved(e, H101_Tout=630.0))  # restart 1 before its retry
        e.evaluate(moved(e, H101_Tout=631.0))  # restarts 2 and 3
        with pytest.raises(RestartLimit):
            e.evaluate(moved(e, H101_Tout=632.0))
        assert len(lines(e)) == 3


# -- R6.6: a "timeout" label from a solver still solving at the gate's read -----------------


class TestPortR6BusySolver:
    def test_a_busy_solver_at_the_read_is_retried_from_a_reopened_base(
        self, tmp_path, monkeypatch
    ):  # R6.6; i_interface_change.md section 3, item 6
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        original_read, original_gate = gate.read_snapshot, gate.run_gate
        state = {"gate": False, "n": 0}

        def run_gate(**kw):
            state["gate"] = kw.get("solver") is not None
            try:
                return original_gate(**kw)
            finally:
                state["gate"] = False

        def read_snapshot(lookup, solver, inputs, reads=()):
            snap = original_read(lookup, solver, inputs, reads)
            if state["gate"] and state["n"] == 0:  # the first gate read sees it busy
                state["n"] += 1
                busy = gate.SolverState(
                    is_solving=True, columns_solving=dict(snap.solver.columns_solving)
                )
                return snap.model_copy(update={"solver": busy})
            return snap

        monkeypatch.setattr(gate, "run_gate", run_gate)
        monkeypatch.setattr(gate, "read_snapshot", read_snapshot)
        before_opens, before_starts = opens(backend), _r6_starts(backend)
        row = e.evaluate(e.check_request("eps_pair", 1)).row
        assert state["n"] == 1
        assert row["gate"]["status"] == "ok" and row["n_solves"] == 2
        # the check row's cold open, and the retry's reopen; no kill, so no restart
        assert opens(backend) - before_opens == 2
        assert _r6_starts(backend) == before_starts


# -- R6.7: an error exit in the middle of a point ------------------------------------------------


class TestPortR6ErrorExit:
    def test_after_a_refused_settings_write_the_next_points_reopen(self, tmp_path):
        bad = dict(REPORTING_SET)  # R6.7
        bad[("recycle", "RCY-1", "FlowSensitivityValue")] = 20.0  # the fake: 1 to 10
        backend, e = build(tmp_path, reporting_settings=bad)
        e.evaluate(e.base_request())
        text = e.ledger.path.read_bytes()
        with pytest.raises(ev.EvaluatorError, match="refused"):
            e.evaluate(e.check_request("verify", 1))  # held, the set half written
        assert e.ledger.path.read_bytes() == text
        before = opens(backend)
        with pytest.raises(ev.EvaluatorError, match="refused"):  # the same refusal ...
            e.evaluate(e.check_request("eps_pair", 1))
        assert opens(backend) == before + 1  # ... after a reopen
        seen = _r6_release_settings(backend, e.session)
        before = opens(backend)
        row = e.evaluate(moved(e, H101_Tout=630.0)).row  # a search row reopens too
        assert opens(backend) == before + 1 and row["gate"]["status"] == "ok"
        assert seen == [_r6_expected_settings(SEARCH_SET)]
        assert e.ledger.path.read_bytes().startswith(text) and len(lines(e)) == 2


# -- a write that raises a COM error (R6's path check) -----------------------------------------


class TestPortR6RefusedWrite:
    def test_a_refused_write_leaves_the_case_held_and_the_next_points_reopen(
        self, tmp_path, monkeypatch
    ):
        backend, e = build(tmp_path)
        events = _r6_probe(backend, e.session)
        _r6_log_snapshots(monkeypatch, {"log": events, "backend": backend})
        e.evaluate(e.base_request())
        original = backend.write_variable
        refuse = {"on": True}

        def write_variable(var, value, unit):
            if refuse["on"] and var._member == "Temperature":
                raise fake.hysys_error(fake.E_ACCESSDENIED)
            return original(var, value, unit)

        backend.write_variable = write_variable
        n = len(events)
        row = e.evaluate(moved(e, H101_Tout=630.0)).row
        assert row["gate"]["failure_label"] == "over_specified" and row["n_solves"] == 0
        assert row["gate"]["hidden"]["com_error"]["step"] == "write"
        assert not any(event[0] == "release" for event in events[n:])  # no release
        assert e.session.held
        refuse["on"] = False
        # the search row after the failed row reopens; the verify after an ok row too
        for request in (moved(e, H101_Tout=631.0), e.check_request("verify", 1)):
            n = len(events)
            out = e.evaluate(request).row
            assert _r6_attempts(events[n:]) == [True]  # reopened before the hold
            snapshots = [event for event in events[n:] if event[0] == "snapshot"]
            assert snapshots and not any(held for _, held in snapshots)
            assert out["gate"]["status"] == "ok"
        n = len(events)
        e.evaluate(moved(e, H101_Tout=632.0))  # after the ok verify: warm, no reopen
        assert _r6_attempts(events[n:]) == [False]


# -- R6's seeded fuzz (fuzz_core.py), reduced --------------------------------------------------

_r6_IDS = [v.id for v in fake.CS4_VARIABLES]
_r6_FUZZ_SEARCH_ORIGINS = ("screening", "init", "backbone", "densify")
_r6_ALLOWED = (ev.EvaluatorError, ev.BudgetSpent, RestartLimit, SessionError)
_r6_STALL_POINTS = (
    "solver.CanSolve",
    "solver.IsSolving",
    "column_flowsheet.CfsConverged",
    "column_flowsheet.SolvingStatus",
    "column_flowsheet.Run",
    "column_flowsheet.MaximumIterations",
    "column_flowsheet.Specifications",
    "column_flowsheet.Operations",
    "column_specification.GoalValue",
    "material_stream.ComponentMolarFlowValue",
    "material_stream.MolarFlow",
    "material_stream.Temperature",
    "real_variable.IsKnown",
    "real_variable.SetValue",
    "real_variable.GetValue",
    "energy_stream.HeatFlow",
    "recycle.FlowSensitivityValue",
    "recycle.TempSensitivityValue",
    "recycle.RecycleConvergence",
    "pfr.TubeLengthValue",
    "tee.SplitsValue",
    "simulation_case.SaveAs",
    "simulation_case.Close",
    "simulation_case.Activate",
    "simulation_case.Solver",
    "application.SimulationCases.Open",
    "application.SimulationCases",
    "application.Quit",
)
_r6_KINDS = tuple(fake.KINDS)


def _r6_cfg(seed: int, **options) -> dict:
    return {
        "seed": seed,
        "budget": 400,
        "timeout": 30.0,
        "post_kill": "cache",
        "lower_v1": None,
        **options,
    }


_r6_FUZZ_CONFIGS = (  # run_fuzz.py's CONFIGS
    _r6_cfg(1, budget=30),
    _r6_cfg(2, budget=25),
    _r6_cfg(3, budget=40, timeout=8.0),
    _r6_cfg(4, budget=20, post_kill="unavailable"),
    _r6_cfg(5, budget=35, post_kill="lookup"),
    _r6_cfg(6, budget=30, lower_v1=0.0),
    _r6_cfg(7, budget=6),
    _r6_cfg(8, budget=50, timeout=12.0),
    _r6_cfg(9, budget=30),
    _r6_cfg(10, budget=30, timeout=8.0, post_kill="lookup"),
)
_r6_FUZZ_REQUESTS = 60


def _r6_random_regions(rng: random.Random) -> list:
    if rng.random() < 0.45:
        return []
    out = []
    for _ in range(rng.randint(1, 2)):
        kind = rng.choice(_r6_KINDS)
        box: dict = {}
        if rng.random() < 0.55:
            for vid in rng.sample(
                ["R101_V1", "R101_V2", "H101_Tout", "purge"], rng.randint(1, 2)
            ):
                lo = rng.uniform(0.0, 0.6)
                box[vid] = (lo, min(1.0, lo + rng.uniform(0.2, 0.6)))
        out.append((kind, tuple(sorted(box.items()))))
    return out


def _r6_random_unit(rng: random.Random) -> tuple:
    out = []
    for _ in _r6_IDS:
        u = rng.random()
        out.append(0.0 if u < 0.04 else 1.0 if u < 0.08 else rng.random())
    return tuple(out)


def _r6_generate(seed: int, n_requests: int) -> list[tuple]:
    """fuzz_core.generate with the same draws, the leading refused request counted, so
    that a seed makes at most ``n_requests`` requests (a prefix of R6's action list)."""
    rng = random.Random(seed)
    actions: list[tuple] = []
    requests = 1
    if rng.random() < 0.5:
        actions.append(("search", "screening", _r6_random_unit(rng)))  # base first
        requests += 1
    actions.append(("base",))
    units: list[tuple] = []
    while requests < n_requests:
        if rng.random() < 0.3:
            actions.append(("regions", _r6_random_regions(rng)))
        stall = rng.random() < 0.07
        if stall:
            actions.append(("stall", rng.choice(_r6_STALL_POINTS)))
        r = rng.random()
        if r < 0.42:
            unit = _r6_random_unit(rng)
            units.append(unit)
            actions.append(("search", rng.choice(_r6_FUZZ_SEARCH_ORIGINS), unit))
            requests += 1
        elif r < 0.55 and units:
            actions.append(
                ("search", rng.choice(_r6_FUZZ_SEARCH_ORIGINS), rng.choice(units))
            )
            requests += 1
        elif r < 0.59:
            actions.append(("base",))
            requests += 1
        elif r < 0.88:
            actions.append(("check", rng.choice(ev.CHECK_ORIGINS), rng.random()))
            requests += 1
        elif r < 0.94:
            actions.append(
                ("invalid", rng.choice(["outside", "unknown", "structural", "missing"]))
            )
            requests += 1
        elif r < 0.96:
            actions.append(("cold",))
        elif r < 0.98:
            actions.append(("resume",))
        else:
            actions.append(("resume_trunc",))
        if stall:
            actions.append(("stall", None))
    return actions


def _r6_world(cfg: dict, folder: Path, holder: dict) -> SimpleNamespace:
    world = SimpleNamespace(
        cfg=cfg,
        folder=folder,
        holder=holder,
        generation=0,
        e=None,
        stats={
            "requests": 0,
            "solved": 0,
            "served": 0,
            "refused": 0,
            "error_exits": 0,
            "resumes": 0,
            "warm_starts": 0,
            "reopen_starts": 0,
        },
    )
    _r6_renew(world)
    return world


def _r6_renew(world: SimpleNamespace) -> None:
    """A new backend, session and Evaluator on the same folder; the old Evaluator is
    closed first (one Evaluator per folder until close, second task point 4)."""
    if world.e is not None:
        world.e.close()
    world.generation += 1
    cfg = world.cfg
    backend = fake.FakeHysys(
        seed=cfg["seed"] * 1000 + world.generation, post_kill=cfg["post_kill"]
    )
    backend.add_case(BASE)
    session = backend.session()
    session.start()
    world.backend, world.session = backend, session
    world.events = _r6_probe(backend, session)
    world.holder.update(log=world.events, backend=backend)
    data = cs4_json() if cfg["lower_v1"] is None else cs4_json(R101_V1=cfg["lower_v1"])
    world.e = ev.Evaluator(
        session=session,
        lookup=stand_in(backend),  # the bed check after every open needs the stand-in
        base_case_path=BASE,
        search_folder=world.folder,
        variables=parse_variables(data),
        inputs=INPUTS,
        settings=settings(budget=cfg["budget"], timeout=cfg["timeout"]),
        run_id="r-fuzz",
        base_case_id="bc-test",
        manifest_sha256=SHA,
        search_settings=SEARCH_SET,
        reporting_settings=REPORTING_SET,
        bed_areas_m2=AREAS,
        reference_flows_kgmole_h=FLOWS,
        raw_reads=RAW,
        sleep=backend.clock.sleep,
        clock=backend.clock,
    )
    world.prev_solved = None
    world.called_cold = False
    _r6_check_cold(world)


def _r6_file_rows(world: SimpleNamespace) -> list[dict]:
    path = world.e.ledger.path
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text("utf-8").splitlines()]


def _r6_x_of(world: SimpleNamespace, unit: tuple) -> dict:
    x = {}
    for vid, u in zip(_r6_IDS, unit, strict=True):
        lo, hi = world.e._candidates[vid].numeric_bounds()
        x[vid] = lo if u == 0.0 else hi if u == 1.0 else lo + (hi - lo) * u
    return x


def _r6_check_cold(world: SimpleNamespace) -> None:
    drift = any(
        r.get("origin") == "drift_check" and r.get("warm_start_noise") is True
        for r in _r6_file_rows(world)
    )
    want = drift or world.called_cold
    if world.e.cold != want:
        raise AssertionError(f"cold is {world.e.cold}, the ledger and calls say {want}")


def _r6_predict_served(world: SimpleNamespace, request: ev.Request) -> dict | None:
    for row in _r6_file_rows(world):
        if row.get("base_case_id") != "bc-test":
            continue
        if request.is_check:
            if (
                row.get("origin") == request.origin
                and row.get("verifies") == request.verifies
            ):
                return row
        elif row.get("origin") in ev.SEARCH_ORIGINS and {
            k: float(v) for k, v in row["x"].items()
        } == dict(request.x):
            return row
    return None


def _r6_predict_refusal(world: SimpleNamespace, request: ev.Request) -> str | None:
    rows = _r6_file_rows(world)
    if request.is_check:
        subject = next((r for r in rows if r["eval_id"] == request.verifies), None)
        if subject is None:
            return "no subject"
        if subject["origin"] not in ev.SEARCH_ORIGINS:
            return "subject is a check row"
        if subject["gate"]["status"] != "ok":
            return "subject failed"
        if subject["origin"] not in ev.CHECK_SUBJECTS[request.origin]:
            return "subject origin"
        return None
    if set(request.x) != set(_r6_IDS):
        return "keys"
    for vid, value in request.x.items():
        lo, hi = world.e._candidates[vid].numeric_bounds()
        if not lo <= value <= hi:
            return "bounds"
    has_base = any(r["origin"] == "base" for r in rows)
    if request.origin == "base":
        if request.x != world.e.base_request().x:
            return "base x"
    elif not has_base:
        return "base first"
    return None


def _r6_check_calls_order(calls: list, label: str) -> None:
    """Every variable write and settings write happens under the hold, and within one
    hold no settings write follows a variable write."""
    held, wrote = False, False
    for call in calls:
        if call.kind == "hold":
            held, wrote = True, False
        elif call.kind in ("release", "open", "start", "kill", "quit", "close"):
            held = False
        elif call.kind == "write":
            if not held:
                raise AssertionError(
                    f"{label}: a variable write, solver running: {call}"
                )
            wrote = True
        elif call.kind == "setting" and call.member != "Visible":
            if not held:
                raise AssertionError(
                    f"{label}: a settings write, solver running: {call}"
                )
            if wrote:
                raise AssertionError(f"{label}: a settings write after a write: {call}")


def _r6_do_request(
    world: SimpleNamespace, request: ev.Request, label: str
) -> str | None:
    """One request and fuzz_core's invariants; "error_exit" when E1 ended in one."""
    e, b, s = world.e, world.backend, world.session
    st = world.stats
    st["requests"] += 1
    n_calls, clock0, n_events = len(b.calls), b.clock.now, len(world.events)
    path = e.ledger.path
    before_bytes = path.read_bytes() if path.exists() else b""
    rows_before = _r6_file_rows(world)
    cold0, state0 = e.cold, e._state
    refusal = _r6_predict_refusal(world, request)
    stored = _r6_predict_served(world, request) if refusal is None else None
    n_search = sum(1 for r in rows_before if r["origin"] in ev.SEARCH_ORIGINS)
    budget_spent = (
        refusal is None
        and stored is None
        and not request.is_check
        and n_search >= world.cfg["budget"]
    )
    files_before = set(b.files)
    try:
        result, error = e.evaluate(request), None
    except _r6_ALLOWED as caught:
        result, error = None, caught
    except Exception as caught:  # noqa: BLE001 - the invariant
        raise AssertionError(
            f"{label}: an exception outside the approved error exits escaped: "
            f"{type(caught).__name__}: {caught}"
        ) from caught
    events = world.events[n_events:]
    calls = b.calls[n_calls:]
    after_bytes = path.read_bytes() if path.exists() else b""
    untouched = not calls and not events and b.clock.now == clock0
    if error is not None:
        name = type(error).__name__
        if isinstance(error, (ev.BudgetSpent, ev.EvaluatorError)):
            if isinstance(error, ev.BudgetSpent):
                if not budget_spent:
                    raise AssertionError(f"{label}: BudgetSpent not predicted: {error}")
            else:
                st["refused"] += 1
                if refusal is None:
                    raise AssertionError(
                        f"{label}: EvaluatorError not predicted: {error}"
                    )
            if not untouched or after_bytes != before_bytes:
                raise AssertionError(
                    f"{label}: a refusal ({name}) touched HYSYS or the ledger"
                )
            return None
        st["error_exits"] += 1
        if after_bytes != before_bytes:
            raise AssertionError(f"{label}: an error exit ({name}) wrote the ledger")
        _r6_check_calls_order(calls, label)
        return "error_exit"
    if refusal is not None:
        raise AssertionError(f"{label}: expected a refusal ({refusal}), got a row")
    if budget_spent:
        raise AssertionError(f"{label}: expected BudgetSpent, got a row")
    row = result.row
    rows_after = _r6_file_rows(world)
    if rows_after != e.ledger.rows:
        raise AssertionError(f"{label}: the file and ledger.rows differ")
    if any(row is r for r in e.ledger.rows):  # R6.3: a copy, never the ledger's row
        raise AssertionError(f"{label}: evaluate returned the ledger's own row")
    if not after_bytes.isascii():  # R5.5
        raise AssertionError(f"{label}: the ledger holds a byte that is not ASCII")
    if [r["eval_id"] for r in rows_after] != list(range(1, len(rows_after) + 1)):
        raise AssertionError(f"{label}: eval_ids not consecutive")
    if (
        sum(1 for r in rows_after if r["origin"] in ev.SEARCH_ORIGINS)
        > world.cfg["budget"]
    ):
        raise AssertionError(f"{label}: more than solve_budget search rows")
    if result.served:
        st["served"] += 1
        if stored is None or row != stored:
            raise AssertionError(f"{label}: served a row the lookup should not")
        if not untouched or after_bytes != before_bytes:
            raise AssertionError(f"{label}: a served row touched HYSYS or the ledger")
        if e._state != state0:
            raise AssertionError(f"{label}: a served row changed the state")
        return None
    if stored is not None:
        raise AssertionError(
            f"{label}: solved a request the ledger holds ({stored['eval_id']})"
        )
    st["solved"] += 1
    if rows_after[-1] != row or len(rows_after) != len(rows_before) + 1:
        raise AssertionError(f"{label}: the file's last row is not the row returned")
    if not after_bytes.startswith(before_bytes):
        raise AssertionError(f"{label}: the append rewrote earlier bytes")
    status = row["gate"]["status"]
    # the row's content
    if row["x"] != dict(request.x) or row["origin"] != request.origin:
        raise AssertionError(f"{label}: x or origin differ from the request")
    if request.is_check and row.get("verifies") != request.verifies:
        raise AssertionError(f"{label}: verifies differs")
    if row["tolerances"] != ev.TOLERANCES[request.origin]:
        raise AssertionError(f"{label}: tolerances")
    if (row["scale_factor"] is None) != (status != "ok") or (row["raw"] is None) != (
        status != "ok"
    ):
        raise AssertionError(f"{label}: scale_factor or raw against the status")
    if any(
        row[k] is not None for k in ("metrics", "e2_breakdown", "derived", "e2_flags")
    ):
        raise AssertionError(f"{label}: E2's slots are filled with no engine")
    if row["evaluator_inputs_sha256"] != e.inputs_sha256:
        raise AssertionError(f"{label}: evaluator_inputs_sha256")
    if request.origin == "drift_check":
        # true on a stage-1 failure; with no engine no metric is tested: null, never false
        want = True if status != "ok" else None
        if row.get("warm_start_noise", "absent") != want:
            raise AssertionError(
                f"{label}: warm_start_noise {row.get('warm_start_noise')}"
            )
    elif "warm_start_noise" in row:
        raise AssertionError(f"{label}: warm_start_noise on a {request.origin} row")
    if row["n_solves"] not in (0, 1, 2):
        raise AssertionError(f"{label}: n_solves {row['n_solves']}")
    # the attempts: warm only after an ok row; check rows, retries and cold from base.hsc
    opened = _r6_attempts(events)
    if not opened and status == "ok":
        raise AssertionError(f"{label}: an ok row with no hold")
    if opened:
        st["warm_starts" if not opened[0] else "reopen_starts"] += 1
        if not opened[0]:
            prev = world.prev_solved
            if prev is None or prev["gate"]["status"] != "ok":
                raise AssertionError(
                    f"{label}: started warm after "
                    f"{'no row' if prev is None else prev['gate']['failure_label']}"
                )
            if request.is_check:
                raise AssertionError(f"{label}: a check row started warm")
            if cold0:
                raise AssertionError(f"{label}: started warm while cold")
        for k, was_opened in enumerate(opened[1:], start=1):
            if not was_opened:
                raise AssertionError(f"{label}: retry {k} did not start from base.hsc")
    if len(opened) > 2:
        raise AssertionError(f"{label}: {len(opened)} holds in one row")
    # the settings at each release are the set the row's tolerances need, and no other
    sets = {"search": SEARCH_SET, "reporting": REPORTING_SET}
    want = _r6_expected_settings(sets[row["tolerances"]])
    for event in events:
        if event[0] == "release" and event[1] != want:
            diff = {
                k: (event[1].get(k), want.get(k))
                for k in set(event[1]) | set(want)
                if event[1].get(k) != want.get(k)
            }
            raise AssertionError(f"{label}: settings at release (have, want): {diff}")
        if event[0] == "snapshot" and event[1]:
            raise AssertionError(f"{label}: a snapshot read with the solver held")
        if event[0] == "save_as" and (event[2] or event[3]):
            raise AssertionError(f"{label}: a save with the solver held")
    _r6_check_calls_order(calls, label)
    # verify files
    saved = [c for c in calls if c.kind == "save"]
    if any(c.kind == "save_lost" for c in calls):
        raise AssertionError(
            f"{label}: a save stored nothing (solver held after writes)"
        )
    if request.origin == "verify" and status == "ok":
        key = str(
            (e.ledger.folder / ev.VERIFIED_DIR / f"{request.verifies}.hsc").resolve()
        )
        if key not in b.files or not any(c.value == key for c in saved):
            raise AssertionError(f"{label}: an ok verify row has no case file")
    elif saved:
        raise AssertionError(f"{label}: a {request.origin} row ({status}) saved a case")
    if set(b.files) - files_before and request.origin != "verify":
        raise AssertionError(f"{label}: a row that is no verify added a case file")
    # the internal state after the row
    want_state = "warm" if status == "ok" else ("dead" if s.app is None else "dirty")
    if e._state != want_state:
        raise AssertionError(f"{label}: _state {e._state}, want {want_state}")
    if s.app is not None and s.case is not None and b.alive:
        held_by_case = e._case_settings
        want_now = (
            fake.base_settings()
            if held_by_case == "saved"
            else _r6_expected_settings(sets[held_by_case])
        )
        if b.settings != want_now:
            raise AssertionError(
                f"{label}: _case_settings says {held_by_case}, the case holds another set"
            )
    if s.restarts_without_solve > 3:
        raise AssertionError(f"{label}: {s.restarts_without_solve} restarts, no solve")
    world.prev_solved = row
    _r6_check_cold(world)
    return None


def _r6_make_request(world: SimpleNamespace, action: tuple) -> ev.Request | None:
    kind, e = action[0], world.e
    if kind == "base":
        return e.base_request()
    if kind == "search":
        return ev.Request(x=_r6_x_of(world, action[2]), origin=action[1], acq_s=0.0)
    if kind == "check":
        rows = e.ledger.rows
        if not rows:
            return None
        subject = rows[min(int(action[2] * len(rows)), len(rows) - 1)]
        return e.check_request(action[1], subject["eval_id"])
    if kind == "invalid":
        x = dict(e.base_request().x)
        which = action[1]
        if which == "outside":
            lo, _ = e._candidates["H101_Tout"].numeric_bounds()
            x["H101_Tout"] = lo - 1.0
        elif which == "unknown":
            x["nope"] = 1.0
        elif which == "structural":
            x["T101_N"] = 25.0
        elif which == "missing":
            x.pop("purge")
        return ev.Request(x=x, origin="screening")
    raise ValueError(kind)


def _r6_step(world: SimpleNamespace, index: int, action: tuple) -> None:
    kind, label = action[0], f"action {index} {action!r}"
    if kind == "regions":
        world.backend.regions = tuple(fake.Region(k, dict(box)) for k, box in action[1])
    elif kind == "stall":
        world.backend.stall = action[1]
    elif kind == "cold":
        world.e.cold_per_evaluation()
        world.called_cold = True
    elif kind in ("resume", "resume_trunc"):
        regions, stall = world.backend.regions, world.backend.stall
        world.stats["resumes"] += 1
        rows_before = _r6_file_rows(world)
        if kind == "resume_trunc":
            with open(world.e.ledger.path, "ab") as handle:
                handle.write(b'{"eval_id": 99999, "trunc')
        _r6_renew(world)
        if world.e.ledger.rows != rows_before or _r6_file_rows(world) != rows_before:
            raise AssertionError(f"{label}: a resume lost or changed rows")
        world.backend.regions, world.backend.stall = regions, stall
    else:
        request = _r6_make_request(world, action)
        if request is None:
            return
        if _r6_do_request(world, request, label) == "error_exit":
            regions, stall = world.backend.regions, world.backend.stall
            world.stats["resumes"] += 1
            _r6_renew(world)  # L's error exit closes the Evaluator; the run resumes
            world.backend.regions, world.backend.stall = regions, stall


class TestPortR6Fuzz:
    @pytest.mark.parametrize(
        "cfg", _r6_FUZZ_CONFIGS, ids=[f"seed{c['seed']}" for c in _r6_FUZZ_CONFIGS]
    )
    def test_a_seeded_run_keeps_the_state_machines_rules(
        self, tmp_path, monkeypatch, cfg
    ):
        holder: dict = {}
        _r6_log_snapshots(monkeypatch, holder)
        folder = tmp_path / "search"
        folder.mkdir()
        world = _r6_world(cfg, folder, holder)
        try:
            for index, action in enumerate(
                _r6_generate(cfg["seed"], _r6_FUZZ_REQUESTS)
            ):
                _r6_step(world, index, action)
        finally:
            world.e.close()
        stats = world.stats
        assert stats["requests"] <= _r6_FUZZ_REQUESTS
        assert (
            stats["solved"] > 0 and stats["refused"] > 0 and stats["reopen_starts"] > 0
        )


# -- G2's ladder hook (session L's note; i_reply_to_l.md) ----------------------------------


class StubLadder:
    """A stand-in for G2's ladder: it runs ``plan(context)`` and returns its rung."""

    version = "stub-ladder-1"

    def __init__(self, plan):
        self.plan = plan
        self.contexts = []

    def __call__(self, context):
        self.contexts.append(context)
        rung = self.plan(context)
        return SimpleNamespace(rung=rung, history={"rung": rung, "steps": 1})


class TestLadder:
    def test_no_cure_keeps_the_failed_record_and_counts_the_steps(self, tmp_path):
        def plan(context):
            step = context.solve(context.start_x)
            assert step.record["status"] == "failed" and not step.timed_out
            return 0

        ladder = StubLadder(plan)
        backend, e = build(tmp_path, regions=(region("column_cap"),), ladder=ladder)
        row = e.evaluate(e.base_request()).row
        context = ladder.contexts[0]
        assert context.label == "column_unconverged" and context.started_fresh
        assert context.start_x == e.base_request().x and context.columns[0].name
        assert row["gate"]["failure_label"] == "column_unconverged"
        assert row["recovery_rung"] == 0 and row["recovery"] == {"rung": 0, "steps": 1}
        assert row["n_solves"] == 2  # the attempt and the ladder's step

    def test_a_cure_builds_the_row_from_the_last_step(self, tmp_path):
        def plan(context):
            backend.regions = ()  # the fixture's way to let the step converge
            step = context.solve(context.request.x, reset_columns=(fake.COLUMN,))
            assert step.record["status"] == "ok"
            return 3

        ladder = StubLadder(plan)
        backend, e = build(tmp_path, regions=(region("column_cap"),), ladder=ladder)
        row = e.evaluate(e.base_request()).row
        assert row["gate"]["status"] == "ok" and row["recovery_rung"] == 3
        assert row["scale_factor"] is not None and row["raw"] is not None
        assert any(c.kind == "rung" and c.member == "Reset" for c in backend.calls)
        opened = opens(backend)
        e.evaluate(moved(e, H101_Tout=630.0))  # warm after a cure: no reopen
        assert opens(backend) == opened

    @pytest.mark.parametrize(
        "plan",
        [lambda c: 2, lambda c: (c.solve(c.start_x), 1)[1]],
        ids=["no_step", "step_failed"],
    )
    def test_a_rung_without_a_passing_last_step_is_the_error_exit(self, tmp_path, plan):
        _, e = build(tmp_path, regions=(region("column_cap"),), ladder=StubLadder(plan))
        with pytest.raises(ev.EvaluatorError, match="last step"):
            e.evaluate(e.base_request())

    def test_the_ladder_is_not_called_on_check_rows_timeouts_or_no_product(
        self, tmp_path
    ):
        ladder = StubLadder(lambda c: 0)
        backend, e = build(tmp_path, ladder=ladder, settings_data=settings(timeout=5.0))
        e.evaluate(e.base_request())
        backend.regions = (region("column_cap"),)
        e.evaluate(e.check_request("eps_pair", 1))  # a check row: no ladder
        backend.regions = (region("no_product"),)
        e.evaluate(moved(e, H101_Tout=630.0))  # no_product: no ladder
        backend.regions = (region("slow_settle"),)
        e.evaluate(moved(e, H101_Tout=631.0))  # timeout: no ladder
        assert ladder.contexts == []

    def test_the_context_refuses_bad_steps_and_use_after_return(self, tmp_path):
        seen = {}

        def plan(context):
            with pytest.raises(ev.EvaluatorError, match="reset_columns"):
                context.solve(context.start_x, reset_columns=("no such column",))
            with pytest.raises(ev.EvaluatorError, match="outside"):
                context.solve({**context.start_x, "H101_Tout": 700.0})
            assert context.reopen().record is None
            seen["context"] = context
            return 0

        _, e = build(tmp_path, regions=(region("column_cap"),), ladder=StubLadder(plan))
        e.evaluate(e.base_request())
        with pytest.raises(ev.EvaluatorError, match="spent"):
            seen["context"].solve(e.base_request().x)

    def test_a_ladder_without_a_version_is_refused(self, tmp_path):
        with pytest.raises(ev.EvaluatorError, match="version"):
            build(tmp_path, ladder=lambda context: None)

    def test_converged_is_public(self):
        assert ev.converged({"gate": {"status": "ok"}})
        assert not ev.converged({"gate": {"status": "failed"}}) and not ev.converged({})


class _RowStepLadder:
    """A stand-in ladder that returns ``row_step`` (I2)."""

    version = "stub-ladder-2"

    def __init__(self, plan):
        self.plan = plan

    def __call__(self, context):
        rung, row_step = self.plan(context)
        return SimpleNamespace(rung=rung, history={"rung": rung}, row_step=row_step)


class TestLadderRequestsOfL:  # orch_decisions_l_ladder.md, I1 to I3
    def test_a_crash_at_the_gates_read_is_recorded_and_reopened(
        self, tmp_path, monkeypatch
    ):
        _, e = build(tmp_path)
        e.evaluate(e.base_request())
        original = gate.run_gate

        def gone(word, name):
            raise fake.server_unavailable()

        def run_gate(**kw):
            return original(**{**kw, "lookup": gone})

        monkeypatch.setattr(gate, "run_gate", run_gate)
        row = e.evaluate(moved(e, H101_Tout=630.0)).row
        assert row["gate"]["failure_label"] == "com_error"
        assert row["g1_events"][0]["operation"] == "gate read"
        assert lines(e)[1] == row

    def test_no_completed_solve_after_a_com_error_at_the_read(
        self, tmp_path, monkeypatch
    ):
        backend, e = build(tmp_path)
        backend.stall = "solver.CanSolve"
        e.evaluate(e.base_request())  # a timeout row after one restart
        backend.stall = None
        original = gate.run_gate

        def failing(word, name):
            raise fake.hysys_error(fake.E_FAIL)

        def run_gate(**kw):
            return original(**{**kw, "lookup": failing})

        monkeypatch.setattr(gate, "run_gate", run_gate)
        row = e.evaluate(
            moved(e, H101_Tout=630.0)
        ).row  # restart 2, then the read fails
        assert row["gate"]["failure_label"] == "com_error"
        assert row["gate"]["hidden"]["com_error"]["step"] == "read"
        assert e.session.restarts_without_solve == 2

    def test_a_no_product_step_at_the_rows_x_may_carry_the_row(self, tmp_path):
        def plan(context):
            backend.regions = (region("no_product"),)
            return 0, context.solve(context.request.x)

        backend, e = build(
            tmp_path, regions=(region("column_cap"),), ladder=_RowStepLadder(plan)
        )
        row = e.evaluate(e.base_request()).row
        assert row["gate"]["failure_label"] == "no_product"
        assert row["recovery_rung"] == 0 and row["scale_factor"] is None

    @pytest.mark.parametrize("case", ["other_x", "rung", "label"])
    def test_any_other_row_step_is_the_error_exit(self, tmp_path, case):
        def plan(context):
            if case == "other_x":
                backend.regions = (region("no_product"),)
                x = {**context.request.x, "H101_Tout": 630.0}
                return 0, context.solve(x)
            if case == "rung":
                backend.regions = (region("no_product"),)
                return 1, context.solve(context.request.x)
            return 0, context.solve(context.request.x)  # column_unconverged again

        backend, e = build(
            tmp_path, regions=(region("column_cap"),), ladder=_RowStepLadder(plan)
        )
        with pytest.raises(ev.EvaluatorError, match="row_step"):
            e.evaluate(e.base_request())

    def test_a_reset_step_reads_the_caps_and_the_set_is_written_again(self, tmp_path):
        seen = {}

        def plan(context):
            backend.regions = ()
            step = context.solve(context.request.x, reset_columns=(fake.COLUMN,))
            seen["caps"] = step.column_caps
            return 3

        backend, e = build(
            tmp_path, regions=(region("column_cap"),), ladder=StubLadder(plan)
        )
        e.evaluate(e.base_request())
        assert seen["caps"] == {fake.COLUMN: 1000}
        before = len(caps(backend))
        e.evaluate(moved(e, H101_Tout=630.0))  # warm, but the set is written again
        assert len(caps(backend)) == before + 1


class TestSecondPassFixes:  # i_e1_review_note.md, second pass
    @pytest.mark.parametrize("case", ["handle", "variable", "top_level"])
    def test_an_explicit_null_gives_one_search_id(self, case):  # V1.2
        data, s = cs4_json(), settings()
        if case == "top_level":
            data.pop("reported")
        spelled = copy.deepcopy(data)
        if case == "handle":
            spelled["variables"][0]["hysys_handle"]["index"] = None
        elif case == "variable":
            entry = spelled["variables"][0]
            entry[next(k for k in ("status", "note") if k not in entry)] = None
        else:
            spelled["reported"] = None
        one = ev.search_id(SHA, data, s)
        assert ev.search_id(SHA, spelled, s) == one
        assert ev.search_id(SHA, parse_variables(spelled), s) == one

    def test_search_id_edges(self):
        data, s = cs4_json(), settings()
        assert ev.search_id(SHA, data, s) == ev.search_id(SHA, cs4_json(), s)
        too_large = cs4_json()
        too_large["variables"][0]["upper"] = 10**400
        with pytest.raises(ev.EvaluatorError):
            ev.search_id(SHA, too_large, s)

    def test_a_verified_folder_that_cannot_be_made_is_the_error_exit(self, tmp_path):
        backend, e = build(tmp_path)  # V1.3
        e.evaluate(e.base_request())
        (tmp_path / "search" / ev.VERIFIED_DIR).write_text("not a folder")
        with pytest.raises(ev.EvaluatorError, match="cannot hold"):
            e.evaluate(e.check_request("verify", 1))
        before = opens(backend)
        e.evaluate(e.check_request("eps_pair", 1))  # the case was marked dirty
        assert opens(backend) == before + 1


# -- tests of the second pass's V3 (i_e1_review_note.md) ----------------------------


def _rows(e) -> list[dict]:
    return lines(e) if e.ledger.path.exists() else []


def _read_raises(monkeypatch, make_error) -> None:
    """The gate's own read (a solver given) raises ``make_error()`` at its first lookup."""
    original = gate.run_gate

    def failing(word, name):
        raise make_error()

    def run_gate(**kw):
        if kw.get("solver") is None:
            return original(**kw)
        return original(**{**kw, "lookup": failing})

    monkeypatch.setattr(gate, "run_gate", run_gate)


def _gate_read_stalls(monkeypatch, backend) -> None:
    """The gate's own read stalls until its deadline kills HYSYS (R3's helper's way)."""
    original = gate.run_gate

    def run_gate(**kw):
        if kw.get("solver") is None:
            return original(**kw)
        backend.stall = "recycle.RecycleConvergence"
        try:
            return original(**kw)
        finally:
            backend.stall = None

    monkeypatch.setattr(gate, "run_gate", run_gate)


# -- I1 ---------------------------------------------------------------------------------------


class TestI1:
    @pytest.mark.parametrize(
        "make_error",
        [fake.call_failed, fake.server_unavailable],
        ids=["RPC_S_CALL_FAILED", "RPC_S_SERVER_UNAVAILABLE"],
    )
    def test_both_rpc_codes_at_the_read_keep_their_failed_row(
        self, tmp_path, monkeypatch, make_error
    ):
        _, e = build(tmp_path)
        e.evaluate(e.base_request())
        _read_raises(monkeypatch, make_error)
        row = e.evaluate(moved(e, H101_Tout=630.0)).row
        assert row["gate"]["hidden"]["com_error"]["hresult"] == make_error().hresult
        assert row["recovery"] is None and row["metrics"] is None
        assert _rows(e)[1] == row

    @pytest.mark.parametrize(
        "make_error",
        [
            lambda: fake.hysys_error(fake.RPC_S_SERVER_UNAVAILABLE),
            fake.type_mismatch,
            lambda: fake.hysys_error(fake.E_FAIL),
        ],
        ids=["rpc_as_scode", "type_mismatch", "e_fail"],
    )
    def test_another_hresult_gives_a_com_error_row_and_no_completed_solve(
        self, tmp_path, monkeypatch, make_error
    ):
        backend, e = build(tmp_path)
        backend.stall = "solver.CanSolve"
        e.evaluate(e.base_request())  # a timeout row after one restart
        backend.stall = None
        _read_raises(monkeypatch, make_error)
        row = e.evaluate(moved(e, H101_Tout=630.0)).row
        assert row["gate"]["failure_label"] == "com_error"
        assert row["gate"]["hidden"]["com_error"]["step"] == "read"
        assert e.session.restarts_without_solve == 2
        assert len(_rows(e)) == 2
        assert e._state == "dirty"  # the next point reopens base.hsc (point 10)

    def test_a_read_that_returned_still_calls_completed_solve(self, tmp_path):
        backend, e = build(tmp_path)
        backend.stall = "solver.CanSolve"
        e.evaluate(e.base_request())
        backend.stall = None
        assert e.session.restarts_without_solve == 1
        row = e.evaluate(moved(e, H101_Tout=630.0)).row
        assert row["gate"]["status"] == "ok"
        assert e.session.restarts_without_solve == 0

    def test_a_read_timeout_calls_no_completed_solve(self, tmp_path, monkeypatch):
        backend, e = build(tmp_path)
        _gate_read_stalls(monkeypatch, backend)
        row = e.evaluate(e.base_request()).row  # B7: both attempts time out at the read
        assert row["gate"]["failure_label"] == "timeout"
        assert row["n_solves"] == 2
        assert e.session.restarts_without_solve == 1

    def test_rpc_gone_at_a_ladder_steps_read_cannot_cure_the_point(
        self, tmp_path, monkeypatch
    ):
        def plan(context):
            backend.regions = ()
            _read_raises(monkeypatch, fake.server_unavailable)
            context.solve(context.request.x)
            return 1

        backend, e = build(
            tmp_path, regions=(region("column_cap"),), ladder=StubLadder(plan)
        )
        row = e.evaluate(e.base_request()).row
        assert row["gate"]["failure_label"] == "com_error"
        assert row["recovery_rung"] == 0 and row["recovery"] is None
        assert _rows(e) == [row]

    def test_rpc_gone_at_a_check_rows_read_keeps_the_failed_check(
        self, tmp_path, monkeypatch
    ):
        _, e = build(tmp_path)
        e.evaluate(e.base_request())
        _read_raises(monkeypatch, fake.server_unavailable)
        request = e.check_request("eps_pair", 1)
        row = e.evaluate(request).row
        assert row["gate"]["failure_label"] == "com_error"
        assert row["verifies"] == 1 and row["n_solves"] == 1
        assert e.evaluate(request).served
        assert _rows(e)[1] == row


# -- I2 ---------------------------------------------------------------------------------------


class TestI2:
    def test_a_reopen_step_as_row_step_is_refused(self, tmp_path):
        def plan(context):
            return 0, context.reopen()

        _, e = build(
            tmp_path, regions=(region("column_cap"),), ladder=_RowStepLadder(plan)
        )
        with pytest.raises(ev.EvaluatorError, match="row_step"):
            e.evaluate(e.base_request())
        assert _rows(e) == []

    def test_a_row_step_without_any_step_is_refused(self, tmp_path):
        def plan(context):
            return 0, ev.LadderStep(None, False)

        _, e = build(
            tmp_path, regions=(region("column_cap"),), ladder=_RowStepLadder(plan)
        )
        with pytest.raises(ev.EvaluatorError, match="row_step"):
            e.evaluate(e.base_request())

    def test_a_step_the_context_did_not_return_is_refused(self, tmp_path):
        def plan(context):
            backend.regions = (region("no_product"),)
            real = context.solve(context.request.x)
            assert real.record["failure_label"] == "no_product"
            return 0, ev.LadderStep(real.record, False, real._attempt)  # a copy

        backend, e = build(
            tmp_path, regions=(region("column_cap"),), ladder=_RowStepLadder(plan)
        )
        with pytest.raises(ev.EvaluatorError, match="row_step"):
            e.evaluate(e.base_request())

    @pytest.mark.parametrize(
        "value", ["step", {"record": None}, 0, False], ids=["str", "dict", "0", "False"]
    )
    def test_a_row_step_that_is_no_step_is_refused(self, tmp_path, value):
        def plan(context):
            context.solve(context.request.x)
            return 0, value

        _, e = build(
            tmp_path, regions=(region("column_cap"),), ladder=_RowStepLadder(plan)
        )
        with pytest.raises(ev.EvaluatorError, match="row_step"):
            e.evaluate(e.base_request())

    def test_an_explicit_none_keeps_the_failed_attempts_record(self, tmp_path):
        def plan(context):
            backend.regions = (region("no_product"),)
            context.solve(context.request.x)
            return 0, None

        backend, e = build(
            tmp_path, regions=(region("column_cap"),), ladder=_RowStepLadder(plan)
        )
        row = e.evaluate(e.base_request()).row
        assert row["gate"]["failure_label"] == "column_unconverged"

    def test_an_accepted_row_step_is_a_failed_row_then_a_reopen(self, tmp_path):
        def plan(context):
            backend.regions = (region("no_product"),)
            return 0, context.solve(context.request.x)

        backend, e = build(
            tmp_path,
            regions=(region("column_cap"),),
            ladder=_RowStepLadder(plan),
            settings_data=settings(budget=2),
        )
        row = e.evaluate(e.base_request()).row
        assert row["gate"]["failure_label"] == "no_product"
        assert row["recovery_rung"] == 0 and row["recovery"] == {"rung": 0}
        assert row["n_solves"] == 2 and row["solve_s"] is not None
        assert row["raw"] is None and row["metrics"] is None
        assert _rows(e) == [row]
        backend.regions = ()
        before = opens(backend)
        second = e.evaluate(moved(e, H101_Tout=630.0)).row
        assert second["gate"]["status"] == "ok" and opens(backend) == before + 1
        with pytest.raises(ev.BudgetSpent):  # the budget counts both rows
            e.evaluate(moved(e, H101_Tout=631.0))


# -- I3 ---------------------------------------------------------------------------------------


class TestI3:
    def test_a_timed_out_caps_read_ends_the_ladder(self, tmp_path):
        seen = {}

        def plan(context):
            backend.regions = ()
            backend.stall = "column_flowsheet.MaximumIterations"  # only the get: the
            try:  # case holds the search set, so the step writes no cap
                step = context.solve(context.request.x, reset_columns=(fake.COLUMN,))
            finally:
                backend.stall = None
            seen["step"] = step
            with pytest.raises(ev.EvaluatorError, match="timed out"):
                context.solve(context.request.x)
            return 0

        backend, e = build(
            tmp_path, regions=(region("column_cap"),), ladder=StubLadder(plan)
        )
        row = e.evaluate(e.base_request()).row
        step = seen["step"]
        assert step.timed_out and step.record["failure_label"] == "timeout"
        assert step.column_caps == {}
        assert row["gate"]["failure_label"] == "column_unconverged"
        assert row["recovery_rung"] == 0 and row["n_solves"] == 2
        assert e.session.app is None and e._state == "dead"
        mark = len(backend.calls)
        second = e.evaluate(moved(e, H101_Tout=630.0)).row  # restart, reopen, the set
        assert second["gate"]["status"] == "ok"
        assert [
            c.value
            for c in backend.calls[mark:]
            if c.kind == "setting" and c.member == "MaximumIterations"
        ] == [1000]

    def test_the_caps_are_read_after_the_run(self, tmp_path):
        seen = {}

        def plan(context):
            backend.regions = ()
            backend.record_reads = True
            mark = len(backend.calls)
            step = context.solve(context.request.x, reset_columns=(fake.COLUMN,))
            backend.record_reads = False
            seen["calls"] = [(c.member, c.kind) for c in backend.calls[mark:]]
            seen["caps"] = step.column_caps
            return 3

        backend, e = build(
            tmp_path, regions=(region("column_cap"),), ladder=StubLadder(plan)
        )
        e.evaluate(e.base_request())
        calls = seen["calls"]
        reset_at = calls.index(("Reset", "rung"))
        run_at = calls.index(("Run", "solve"), reset_at)
        reads = [i for i, c in enumerate(calls) if c == ("MaximumIterations", "read")]
        assert len(reads) == 1 and reads[0] > run_at
        assert seen["caps"] == {fake.COLUMN: 1000}

    def test_a_step_without_reset_leaves_the_settings_known(self, tmp_path):
        def plan(context):
            backend.regions = ()
            step = context.solve(context.request.x)  # no reset: a cure at rung 1
            assert step.column_caps == {}
            return 1

        backend, e = build(
            tmp_path, regions=(region("column_cap"),), ladder=StubLadder(plan)
        )
        e.evaluate(e.base_request())
        before = len(caps(backend))
        e.evaluate(moved(e, H101_Tout=630.0))  # warm: the case holds the search set
        assert len(caps(backend)) == before

    def test_the_next_step_of_the_same_ladder_writes_the_set_again(self, tmp_path):
        seen = {}

        def plan(context):
            n0 = len(caps(backend))
            context.solve(context.request.x, reset_columns=(fake.COLUMN,))  # fails
            n1 = len(caps(backend))
            backend.regions = ()
            context.solve(context.request.x)
            seen["counts"] = (n0, n1, len(caps(backend)))
            return 1

        backend, e = build(
            tmp_path, regions=(region("column_cap"),), ladder=StubLadder(plan)
        )
        row = e.evaluate(e.base_request()).row
        n0, n1, n2 = seen["counts"]
        assert n1 == n0 and n2 == n1 + 1
        assert row["recovery_rung"] == 1

    def test_spec_caps_kept_when_the_gate_read_times_out(self, tmp_path, monkeypatch):
        seen = {}

        def plan(context):
            backend.regions = ()
            _gate_read_stalls(monkeypatch, backend)
            step = context.solve(context.request.x, reset_columns=(fake.COLUMN,))
            seen["step"] = step
            return 0

        backend, e = build(
            tmp_path, regions=(region("column_cap"),), ladder=StubLadder(plan)
        )
        e.evaluate(e.base_request())
        step = seen["step"]
        assert step.timed_out and step.record["failure_label"] == "timeout"
        assert step.column_caps == {fake.COLUMN: 1000}  # read before the gate

    def test_spec_caps_kept_when_the_scaled_reads_overflow(self, tmp_path, monkeypatch):
        seen = {}

        def plan(context):
            backend.regions = ()
            monkeypatch.setattr(
                fake.FakeHysys, "_flows", _r5_tiny_product_flows(1e-305)
            )
            backend.record_reads = True
            mark = len(backend.calls)
            step = context.solve(context.request.x, reset_columns=(fake.COLUMN,))
            backend.record_reads = False
            seen["read"] = [
                c.value
                for c in backend.calls[mark:]
                if c.member == "MaximumIterations" and c.kind == "read"
            ]
            seen["step"] = step
            return 0

        backend, e = build(
            tmp_path, regions=(region("column_cap"),), ladder=StubLadder(plan)
        )
        e.evaluate(e.base_request())
        step = seen["step"]
        assert step.record["failure_label"] == "no_product"
        assert seen["read"] == [1000]  # the cap was read
        assert step.column_caps == {fake.COLUMN: 1000}


# -- tests of the second pass's V2, its mutation run (i_e1_review_note.md) ----------


BASE_REL = "search"


class SeqEngine(StubEngine):
    """StubEngine whose metric ``m`` takes the next value of a fixed sequence (fixtures)."""

    version = "seq-1"

    def __init__(self, values, **kw):
        super().__init__(**kw)
        self.values = list(values)

    def __call__(self, *, results, utilities, settings):
        out = super().__call__(results=results, utilities=utilities, settings=settings)
        out["metrics"]["opex_MUSD_y"] = 100.0  # constant: only m can drift (fixtures)
        out["metrics"]["m"] = self.values[len(self.calls) - 1]
        return out


# -- the drift check, end to end (second task, point 2) ---------------------------------------


def test_l05_l06_a_metric_drift_is_true_and_switches_to_cold(tmp_path):
    # base m=1, init m=2, a densify row m=100 (outside the row set), then the drift check of
    # row 1 at m=1.5: |1.5-1| = 0.5 > 1 % of the row set's range 1.0
    engine = SeqEngine([1.0, 2.0, 100.0, 1.5])
    _, e = build(tmp_path, metrics_engine=engine)
    e.evaluate(e.base_request())
    e.evaluate(moved(e, origin="init", H101_Tout=630.0))
    e.evaluate(moved(e, origin="densify", H101_Tout=632.0))
    row = e.evaluate(e.check_request("drift_check", 1)).row
    assert row["warm_start_noise"] is True and e.cold


# -- the pure functions of point 2 ------------------------------------------------------------


def test_o04_the_cut_is_the_first_densify_row_of_several():
    rows = [
        a_row(1, "base", slacks={}),
        a_row(2, "backbone", slacks={}),
        a_row(3, "screening", slacks={}),
        a_row(4, "densify", slacks={}),
    ]
    assert [r["eval_id"] for r in ev.reference_rows(rows, "bc")] == [1]


def test_o08_the_fallback_set_holds_converged_rows_only():
    rows = [a_row(1, "base", slacks={}), a_row(2, "screening", ok=False, slacks=None)]
    assert [r["eval_id"] for r in ev.reference_rows(rows, "bc")] == [1]


def test_o14_one_drifting_metric_of_two_is_a_drift():
    ranges = {"m": 2.0, "n": 2.0}
    check = {"metrics": {"m": 5.03, "n": 5.0}}
    subject = {"metrics": {"m": 5.0, "n": 5.0}}
    assert ev.drifted(check, subject, ranges) is True


def test_o10_exactly_one_percent_is_no_drift():
    # 0.01 x 100.0 == 1.0 and 6.0 - 5.0 == 1.0 exactly in binary floating point
    assert (
        ev.drifted({"metrics": {"m": 6.0}}, {"metrics": {"m": 5.0}}, {"m": 100.0})
        is False
    )


def test_o16_o19_ranges_need_two_finite_values():
    assert ev.metric_ranges([{"metrics": {"m": 1.0}}, {"metrics": {}}]) == {}
    rows = [{"metrics": {"m": v}} for v in (math.inf, 1.0, 2.0)]
    assert ev.metric_ranges(rows) == {"m": 1.0}


# -- the bed cross-section check (second task, point 3) ------------------------------------------


def _diameters(tubes: int, rel: float = 0.0) -> dict:
    return {
        "R-101 Bed 1": math.sqrt(
            4.0 * AREAS["R101_V1"] * (1 + rel) / (math.pi * tubes)
        ),
        "R-101 Bed 2": math.sqrt(
            4.0 * AREAS["R101_V2"] * (1 + rel) / (math.pi * tubes)
        ),
    }


def test_p08_the_tube_count_enters_the_cross_section(tmp_path):
    # two tubes of the one-tube diameter give twice the area: refused
    _, e = build(tmp_path, lookup=lambda b: stand_in(b, tubes=2))
    with pytest.raises(ev.EvaluatorError, match="cross-section"):
        e.evaluate(e.base_request())
    e.close()
    # two tubes of the right diameter: accepted
    _, ok = build(
        tmp_path / "two", lookup=lambda b: stand_in(b, diameters=_diameters(2), tubes=2)
    )
    assert ok.evaluate(ok.base_request()).row["gate"]["status"] == "ok"


def test_p02_a_cross_section_off_by_1e_6_is_refused(tmp_path):
    _, e = build(tmp_path, lookup=lambda b: stand_in(b, diameters=_diameters(1, 1e-6)))
    with pytest.raises(ev.EvaluatorError, match="cross-section"):
        e.evaluate(e.base_request())


def test_p09_a_negative_diameter_is_refused(tmp_path):
    negative = {k: -v for k, v in DIAMETERS.items()}
    _, e = build(tmp_path, lookup=lambda b: stand_in(b, diameters=negative))
    with pytest.raises(ev.EvaluatorError, match="TubeDiameterValue"):
        e.evaluate(e.base_request())


def test_p13_the_void_fraction_is_compared_exactly(tmp_path):
    voids = {"R101_V1": 1.0, "R101_V2": 1.0}
    _, e = build(
        tmp_path,
        bed_void_fractions=voids,
        lookup=lambda b: stand_in(b, void=1.0 + 1e-9),
    )
    with pytest.raises(ev.EvaluatorError, match="VoidFraction"):
        e.evaluate(e.base_request())


# -- the ladder hook ---------------------------------------------------------------------------


def test_r05_a_cure_at_another_x_is_the_error_exit(tmp_path):
    def plan(c):
        backend.regions = ()
        other = dict(c.request.x, H101_Tout=c.request.x["H101_Tout"] + 1.0)
        assert c.solve(other).record["status"] == "ok"
        return 1

    backend, e = build(
        tmp_path, regions=(region("column_cap"),), ladder=StubLadder(plan)
    )
    with pytest.raises(ev.EvaluatorError, match="last step"):
        e.evaluate(e.base_request())
    assert not e.ledger.path.exists() or lines(e) == []


def test_r17_reopen_reopens_base(tmp_path):
    seen = {}

    def plan(c):
        before = opens(backend)
        c.reopen()
        seen["opened"] = opens(backend) - before
        return 0

    backend, e = build(
        tmp_path, regions=(region("column_cap"),), ladder=StubLadder(plan)
    )
    e.evaluate(e.base_request())
    assert seen["opened"] == 1


def test_r18_r19_the_context_of_a_warm_point(tmp_path):
    ladder = StubLadder(lambda c: 0)
    backend, e = build(tmp_path, ladder=ladder)
    e.evaluate(e.base_request())
    first = moved(e, H101_Tout=630.0)
    e.evaluate(first)
    backend.regions = (region("column_cap"),)
    e.evaluate(moved(e, H101_Tout=631.0))
    context = ladder.contexts[0]
    assert context.started_fresh is False and context.start_x == first.x


def test_r20_a_step_writes_no_reporting_set(tmp_path):
    def plan(c):
        c.solve(c.start_x)
        return 0

    backend, e = build(
        tmp_path, regions=(region("column_cap"),), ladder=StubLadder(plan)
    )
    e.evaluate(e.base_request())
    assert caps(backend) == [1000]


def test_r11_the_engine_runs_on_a_cure(tmp_path):
    engine = StubEngine()

    def plan(c):
        backend.regions = ()
        c.solve(c.request.x, reset_columns=(fake.COLUMN,))
        return 1

    backend, e = build(
        tmp_path,
        regions=(region("column_cap"),),
        ladder=StubLadder(plan),
        metrics_engine=engine,
    )
    row = e.evaluate(e.base_request()).row
    assert row["gate"]["status"] == "ok" and row["metrics"] is not None
    assert len(engine.calls) == 1


def test_r12_a_ladder_that_raises_is_the_error_exit(tmp_path):
    def plan(c):
        raise RuntimeError("a stub failure")

    _, e = build(tmp_path, regions=(region("column_cap"),), ladder=StubLadder(plan))
    with pytest.raises(ev.EvaluatorError, match="ladder failed"):
        e.evaluate(e.base_request())


def test_r31_a_session_error_of_the_ladder_propagates_as_is(tmp_path):
    def plan(c):
        raise SessionError("HYSYS has gone (a stub)")

    _, e = build(tmp_path, regions=(region("column_cap"),), ladder=StubLadder(plan))
    with pytest.raises(SessionError):
        e.evaluate(e.base_request())


class _Result:
    def __init__(self, rung, history):
        self.rung, self.history = rung, history


@pytest.mark.parametrize(
    "result",
    [_Result(5, {}), _Result(True, {}), _Result(0, ["not", "a", "mapping"])],
    ids=["rung_5", "rung_bool", "history_list"],
)
def test_r09_r10_r27_a_bad_result_is_the_error_exit(tmp_path, result):
    def ladder(c):
        backend.regions = ()  # a passing last step at the row's x: only the result is bad
        assert c.solve(c.request.x).record["status"] == "ok"
        return result

    ladder.version = "bad-1"
    backend, e = build(tmp_path, regions=(region("column_cap"),), ladder=ladder)
    with pytest.raises(ev.EvaluatorError, match="rung|history"):
        e.evaluate(e.base_request())


def test_p01_the_cross_section_tolerance_is_relative(tmp_path):
    # 5e-10 relative: inside 1e-9 x A, outside an absolute 1e-9 m2 for A of 2.2 to 3 m2
    _, e = build(tmp_path, lookup=lambda b: stand_in(b, diameters=_diameters(1, 5e-10)))
    assert e.evaluate(e.base_request()).row["gate"]["status"] == "ok"


# -- E2's engine (second task, point 1) ----------------------------------------------------------


class ExtraKeyEngine(StubEngine):
    version = "extra-1"

    def __call__(self, **kw):
        out = super().__call__(**kw)
        out["extra"] = 1
        return out


def test_n01_an_extra_engine_key_is_the_error_exit(tmp_path):
    _, e = build(tmp_path, metrics_engine=ExtraKeyEngine())
    with pytest.raises(ev.EvaluatorError, match="E2"):
        e.evaluate(e.base_request())


class NanEngine(StubEngine):
    version = "nan-1"

    def __call__(self, **kw):
        out = super().__call__(**kw)
        out["metrics"]["energy_GJ_t"] = math.nan
        return out


def test_n02_a_nan_from_the_engine_is_the_error_exit(tmp_path):
    _, e = build(tmp_path, metrics_engine=NanEngine())
    with pytest.raises(ev.EvaluatorError, match="JSON"):
        e.evaluate(e.base_request())


def test_n04_the_engine_runs_before_the_verify_save(tmp_path):
    engine = StubEngine()
    backend, e = build(tmp_path, metrics_engine=engine)
    e.evaluate(e.base_request())
    engine.fail = True
    with pytest.raises(ev.EvaluatorError, match="E2"):
        e.evaluate(e.check_request("verify", 1))
    saved = str((tmp_path / "search" / ev.VERIFIED_DIR / "1.hsc").resolve())
    assert saved not in backend.files


def test_n05_the_engine_runs_on_an_infeasible_converged_point(tmp_path):
    entry = copy.deepcopy(FLOW_ENTRY)
    entry["limit"] = {"value": 1.0, "unit": "kgmole/h"}
    engine = StubEngine()
    _, e = build(tmp_path, data=with_entries(cs4_json(), entry), metrics_engine=engine)
    row = e.evaluate(e.base_request()).row
    assert (
        row["gate"]["status"] == "ok" and row["gate"]["slacks"]["benzene_flow_max"] < 0
    )
    assert row["metrics"] is not None and len(engine.calls) == 1


# -- the inputs hash (point 13; second task, points 1 and 3) -------------------------------------


def test_m13_a_ledger_written_with_void_fractions_is_refused_without(tmp_path):
    _, e = build(tmp_path, bed_void_fractions={"R101_V1": 1.0, "R101_V2": 1.0})
    e.evaluate(e.base_request())
    e.close()
    with pytest.raises(ev.EvaluatorError, match="evaluator_inputs_sha256"):
        build(tmp_path)


def test_m15_a_ledger_written_under_a_ladder_is_refused_without(tmp_path):
    _, e = build(tmp_path, ladder=StubLadder(lambda c: 0))
    e.evaluate(e.base_request())  # an ok row: the ladder is not called
    e.close()
    with pytest.raises(ev.EvaluatorError, match="evaluator_inputs_sha256"):
        build(tmp_path)


def test_m12_a_ledger_written_under_other_gate_inputs_is_refused(tmp_path):
    from .test_evaluator import INPUTS

    _, e = build(tmp_path)
    e.evaluate(e.base_request())
    e.close()
    other = INPUTS.model_copy(
        update={"energy_streams": tuple(INPUTS.energy_streams)[:-1]}
    )
    real = ev.Evaluator.__init__

    def init(self, **kw):
        kw["inputs"] = other
        real(self, **kw)

    with pytest.MonkeyPatch.context() as patch:
        patch.setattr(ev.Evaluator, "__init__", init)
        with pytest.raises(ev.EvaluatorError, match="evaluator_inputs_sha256"):
            build(tmp_path)


def test_q07_the_lock_file_is_named_as_decided():
    assert ev.LOCK_NAME == "evaluations.jsonl.lock"


# -- the member table (point 8) ---------------------------------------------------------------------


class _Var:
    IsKnown = True

    def __init__(self, value):
        self.value = value

    def GetValue(self, unit):  # noqa: N802 - the COM name
        return self.value


class _ProbeStream:
    def __init__(self, **members):
        for name, value in members.items():
            setattr(self, name, _Var(value))


def test_e04_e07_massflow_scales_and_pressure_does_not(tmp_path):
    from sketch2sim.optim.constraints import Read

    from .test_evaluator import RAW

    probe = {("stream", "V2 Probe"): _ProbeStream(MassFlow=1234.0, Pressure=250.0)}
    reads = {
        **RAW,
        "outlet_flows_kgmole_h": {
            "mass": Read(
                object="stream", name="V2 Probe", member="MassFlow", unit="kg/h"
            ),
            "pressure": Read(
                object="stream", name="V2 Probe", member="Pressure", unit="kPa"
            ),
        },
    }
    _, e = build(tmp_path, raw_reads=reads, lookup=lambda b: stand_in(b, extra=probe))
    row = e.evaluate(e.base_request()).row
    s = row["scale_factor"]
    assert s is not None and s != 1.0
    assert row["raw"]["outlet_flows_kgmole_h"]["mass"] == pytest.approx(1234.0 * s)
    assert row["raw"]["outlet_flows_kgmole_h"]["pressure"] == 250.0


# -- quiescence: a flag wait that never ends (point 7; R1.2) ------------------------------------------


def test_g14_a_flag_wait_that_never_ends_stops_at_its_deadline_if_the_kill_fails(
    tmp_path, monkeypatch
):
    from sketch2sim.optim.hysys import SessionTimeout

    from .test_evaluator import settings

    timeout = 30.0
    polls_after_due = []

    def lookup(b):
        b.table.kill = lambda pid, started: False  # the kill is refused
        real = b.clock.sleep

        def sleep(seconds):
            if any(t.seconds == timeout and t.fired for t in b.clock.timers):
                polls_after_due.append(seconds)
                if len(polls_after_due) > 200:
                    raise RuntimeError("E1 is still polling 100 s after its deadline")
            real(seconds)

        b.clock.sleep = sleep
        return stand_in(b)

    _, e = build(tmp_path, lookup=lookup, settings_data=settings(timeout=timeout))
    monkeypatch.setattr(fake.Solver, "IsSolving", property(lambda self: True))
    with pytest.raises(SessionError) as raised:
        e.evaluate(e.base_request())
    assert not isinstance(raised.value, SessionTimeout)
    assert len(polls_after_due) <= 1


# -- the ledger (point 4) ------------------------------------------------------------------------------


def test_c16_the_cut_at_open_is_fsynced(tmp_path, monkeypatch):
    _, e = build(tmp_path)
    e.evaluate(e.base_request())
    e.close()
    with open(e.ledger.path, "ab") as handle:
        handle.write(b'{"eval_id": 2, "trunc')
    synced = []
    real = ev.os.fsync

    def fsync(fd):
        synced.append(fd)
        real(fd)

    monkeypatch.setattr(ev.os, "fsync", fsync)
    _, again = build(tmp_path)  # the cut at open, before any append
    assert again.ledger.cut == b'{"eval_id": 2, "trunc' and len(synced) == 1


@pytest.mark.parametrize(
    "line", [b"[1, 2]\n", b'"a row"\n', b"7\n"], ids=["list", "str", "int"]
)
def test_c17_a_json_line_that_is_no_object_is_refused(tmp_path, line):
    folder = tmp_path / "search"
    folder.mkdir()
    (folder / ev.LEDGER_NAME).write_bytes(line)
    with pytest.raises(ev.EvaluatorError, match="line 1"):
        build(tmp_path)


def test_e03_a_dutyvalue_read_scales_as_its_heatflow(tmp_path):
    from sketch2sim.optim.constraints import Read

    from .test_evaluator import RAW

    duty_value = Read(
        object="operation", name="H-101 Feed Heater", member="DutyValue", unit="kW"
    )
    reads = {**RAW, "duties_kW": {**RAW["duties_kW"], "H-101 DutyValue": duty_value}}
    _, e = build(tmp_path, raw_reads=reads)
    row = e.evaluate(e.base_request()).row
    duties = row["raw"]["duties_kW"]
    assert row["scale_factor"] != 1.0
    assert duties["H-101 DutyValue"] == pytest.approx(duties["H-101"])  # both s x duty


# -- the five write kinds (point 6): each guard of write_kind ------------------------------------------


def _variable(vid, unit=None, **handle_changes):
    from sketch2sim.optim.variables import parse_variables

    data = cs4_json()
    for v in data["variables"]:
        if v["id"] == vid:
            v["hysys_handle"].update(handle_changes)
            if unit is not None:
                v["unit"] = unit
    return {v.id: v for v in parse_variables(data).variables}[vid]


@pytest.mark.parametrize(
    "vid, unit, changes",
    [
        ("R101_V1", "m", {}),  # F07: written as a bed volume, but not in m3
        ("H2_to_tol_fresh", "kgmole/h", {}),  # F08: written as a ratio, but not mol/mol
        ("purge", None, {"index": 2}),  # F09: a tee has outlets 0 and 1
        ("T101_P", None, {"name": "Main Tower"}),  # F10: <column>/<section>
        ("H101_Tout", None, {"object": "operation"}),  # F11: SetValue on an operation
        ("T101_rec", None, {"member": "CurrentValue"}),  # F13: a spec's GoalValue only
        ("R101_V1", None, {"index": 0}),  # F14: a bed length has no index
    ],
    ids=["F07", "F08", "F09", "F10", "F11", "F13", "F14"],
)
def test_f_write_kind_refuses_each_malformed_handle(vid, unit, changes):
    variable = _variable(vid, unit, **changes)
    with pytest.raises(ev.EvaluatorError):
        ev.write_kind(variable)


class _Tee3:
    """The purge tee read with three splits (a stand-in; the fake's tee has two)."""

    SplitsValue = (0.2, 0.3, 0.5)

    def __init__(self):
        object.__setattr__(self, "written", [])

    def __setattr__(self, name, value):
        self.written.append((name, value))


def test_f12_a_tee_of_three_splits_is_not_written(tmp_path):
    tee = _Tee3()
    _, e = build(
        tmp_path,
        lookup=lambda b: stand_in(
            b, extra={("operation", "Tee from V-102 (overhead)"): tee}
        ),
    )
    with pytest.raises(ev.EvaluatorError, match="splits"):
        e.evaluate(e.base_request())
    assert tee.written == []


# -- quiescence after a column run (point 7: "cf.Run() ... then the wait again") -----------------------


class _UnconvergedUntilRun:
    """The fake's column flowsheet whose CfsConverged reads False until its Run() is
    called after the last release (a stand-in: the fake's cap region persists in Run)."""

    def __init__(self, inner, backend):
        object.__setattr__(self, "_inner", inner)
        object.__setattr__(self, "_backend", backend)

    def __getattr__(self, name):
        value = getattr(self._inner, name)
        if name == "CfsConverged":
            calls = self._backend.calls
            release = max((c.t for c in calls if c.kind == "release"), default=-1.0)
            run = max(
                (c.t for c in calls if c.kind == "solve" and c.member == "Run"),
                default=-2.0,
            )
            return value and run >= release
        return value

    def __setattr__(self, name, value):
        setattr(self._inner, name, value)


class _DriftAfterRun:
    """Q-E-101's duty moves for 2 s after each column Run(), in steps of 0.3 s, while
    every flag reads False (the reading the fake does not model)."""

    def __init__(self, backend, real):
        self.backend, self.real = backend, real

    @property
    def IsKnown(self):  # noqa: N802
        return self.real.IsKnown

    def GetValue(self, unit):  # noqa: N802
        value = self.real.GetValue(unit)
        runs = [
            c.t for c in self.backend.calls if c.kind == "solve" and c.member == "Run"
        ]
        now = self.backend.clock.now
        end = runs[-1] + 2.0 if runs else 0.0
        return value + math.ceil((end - now) / 0.3) if now < end else value


def test_g08_values_moving_after_a_column_run_are_waited_for(tmp_path):
    from sketch2sim.optim.constraints import Read

    from .test_evaluator import RAW

    def lookup(backend):
        inner = stand_in(backend)

        def wrapped(word, name):
            obj = inner(word, name)
            if word == "column_flowsheet":
                return _UnconvergedUntilRun(obj, backend)
            if (word, name) == ("energy_stream", "Q-E-101"):

                class Proxy:
                    HeatFlow = _DriftAfterRun(backend, obj.HeatFlow)

                return Proxy()
            return obj

        return wrapped

    own = Read(object="energy_stream", name="Q-E-101", member="HeatFlow", unit="kW")
    raw = {**RAW, "duties_kW": {**RAW["duties_kW"], "E-101": own}}
    backend, e = build(tmp_path, lookup=lookup, raw_reads=raw)
    row = e.evaluate(e.base_request()).row
    assert any(c.kind == "solve" and c.member == "Run" for c in backend.calls)
    duty = fake.ENERGY_STREAMS["Q-E-101"][1]
    assert row["gate"]["status"] == "ok"
    assert row["raw"]["duties_kW"]["E-101"] == pytest.approx(duty * row["scale_factor"])


# -- the bed check after a restart's reopen (second task, point 3) -------------------------------------


def test_h08_the_bed_check_runs_after_a_restarts_reopen(tmp_path):
    diameters = dict(DIAMETERS)
    backend, e = build(tmp_path, lookup=lambda b: stand_in(b, diameters=diameters))
    e.evaluate(e.base_request())
    backend.stall = "real_variable.SetValue"  # both attempts stall: HYSYS is killed
    row = e.evaluate(moved(e, H101_Tout=630.0)).row
    backend.stall = None
    assert row["gate"]["failure_label"] == "timeout" and e.session.app is None
    diameters["R-101 Bed 1"] = 1.0  # the restarted case's bed no longer matches
    with pytest.raises(ev.EvaluatorError, match="cross-section"):
        e.evaluate(moved(e, H101_Tout=631.0))


# -- quiescence: the flags are waited for between the two snapshots (point 7) ----------------------------


def test_g17_a_solver_busy_again_during_the_confirmation_is_waited_out(
    tmp_path, monkeypatch
):
    _, e = build(tmp_path)
    e.evaluate(e.base_request())
    reads = [0]
    real = fake.Solver.IsSolving

    def is_solving(self):
        value = real.fget(self)
        reads[0] += 1
        return True if 3 <= reads[0] <= 6 else value  # busy again after two reads

    monkeypatch.setattr(fake.Solver, "IsSolving", property(is_solving))
    row = e.evaluate(moved(e, H101_Tout=630.0)).row
    assert row["gate"]["status"] == "ok" and row["n_solves"] == 1


def test_h11_a_com_error_of_the_open_is_a_session_error(tmp_path, monkeypatch):
    backend, e = build(tmp_path)

    def refused(path, cases):
        raise fake.hysys_error(fake.E_FAIL)

    monkeypatch.setattr(backend, "open", refused)
    with pytest.raises(SessionError, match="could not be opened"):
        e.evaluate(e.base_request())


# -- settings sets (point 11) ------------------------------------------------------------------------


def test_j08_a_column_cap_of_zero_is_refused(tmp_path):
    from .test_evaluator import SEARCH_SET

    key = ("column_flowsheet", fake.COLUMN, "MaximumIterations")
    with pytest.raises(ev.EvaluatorError, match="column cap"):
        build(tmp_path, search_settings={**SEARCH_SET, key: 0})


# -- per-bed inputs (point 6) and the engine's view of raw (second task, point 1) ------------------------


@pytest.mark.parametrize(
    "kw",
    [
        {"bed_areas_m2": {**AREAS, "H101_Tout": 1.0}},
        {"reference_flows_kgmole_h": {"H2_to_tol_fresh": 108.7, "R101_V1": 5.0}},
    ],
    ids=["area_of_no_bed", "flow_of_no_ratio"],
)
def test_m19_per_variable_inputs_are_given_exactly(tmp_path, kw):
    with pytest.raises(ev.EvaluatorError, match="given exactly"):
        build(tmp_path, **kw)


class MutatingEngine(StubEngine):
    version = "mutating-1"

    def __call__(self, *, results, utilities, settings):
        out = super().__call__(results=results, utilities=utilities, settings=settings)
        results["duties_kW"]["H-101"] = 0.0  # an engine that edits its input
        return out


def test_n06_the_engine_cannot_change_the_rows_raw(tmp_path):
    _, plain = build(tmp_path / "a", folder=tmp_path / "a" / "search")
    duty = plain.evaluate(plain.base_request()).row["raw"]["duties_kW"]["H-101"]
    plain.close()
    _, e = build(
        tmp_path / "b",
        folder=tmp_path / "b" / "search",
        metrics_engine=MutatingEngine(),
    )
    row = e.evaluate(e.base_request()).row
    assert row["raw"]["duties_kW"]["H-101"] == pytest.approx(duty) and duty != 0.0


def test_n10_the_engine_gets_the_given_utilities(tmp_path):
    engine = StubEngine()
    utilities = {"H-101": "Fired Heat (1000)"}
    _, e = build(tmp_path, metrics_engine=engine, utilities=utilities)
    e.evaluate(e.base_request())
    assert engine.calls[0]["utilities"] == utilities


def test_o06_rows_of_another_base_case_before_the_cut_are_left_out():
    rows = [a_row(1, "base", slacks={}), a_row(2, "screening", slacks={}, base="other")]
    assert [r["eval_id"] for r in ev.reference_rows(rows, "bc")] == [1]


class _NotCallable:
    version = "not-callable-1"


def test_n13_a_non_callable_engine_is_refused_at_build(tmp_path):
    with pytest.raises(ev.EvaluatorError, match="callable"):
        build(tmp_path, metrics_engine=_NotCallable())


# -- the bed check's reads (second task, point 3) -------------------------------------------------------


@pytest.mark.parametrize("tubes", [1.5, True], ids=["fractional_tubes", "bool_tubes"])
def test_p03_p11_the_tube_count_is_a_whole_number(tmp_path, tubes):
    # the diameter is chosen so that the area matches: only the count is wrong
    diameters = _diameters(float(tubes))
    _, e = build(
        tmp_path, lookup=lambda b: stand_in(b, diameters=diameters, tubes=tubes)
    )
    with pytest.raises(ev.EvaluatorError, match="NumberOfTubes"):
        e.evaluate(e.base_request())


def test_p12_void_fractions_are_given_for_exactly_the_beds(tmp_path):
    with pytest.raises(ev.EvaluatorError, match="void fraction is given exactly"):
        build(tmp_path, bed_void_fractions={"R101_V1": 1.0})


class _StallingBed:
    """A bed whose TubeDiameterValue get stalls until a deadline kills HYSYS (the fake's
    stall_point); every other member reaches the fake's PFR."""

    def __init__(self, backend, pfr, diameter):
        object.__setattr__(self, "_backend", backend)
        object.__setattr__(self, "_pfr", pfr)
        object.__setattr__(self, "_diameter", diameter)
        object.__setattr__(self, "NumberOfTubes", 1)
        object.__setattr__(self, "VoidFraction", 1.0)

    @property
    def TubeDiameterValue(self):  # noqa: N802
        self._backend.stall_point("pfr.TubeDiameterValue")
        return self._diameter

    def __getattr__(self, name):
        return getattr(self._pfr, name)

    def __setattr__(self, name, value):
        setattr(self._pfr, name, value)


def test_p06_a_bed_read_that_hangs_is_bounded_by_the_reopen_deadline(tmp_path):

    def lookup(b):
        inner = stand_in(b)

        def wrapped(word, name):
            obj = inner(word, name)
            if word == "operation" and name in DIAMETERS:
                return _StallingBed(b, obj._pfr, DIAMETERS[name])
            return obj

        return wrapped

    backend, e = build(tmp_path, lookup=lookup)
    backend.stall = "pfr.TubeDiameterValue"  # the first open's bed check hangs
    with pytest.raises(SessionError) as raised:
        e.evaluate(e.base_request())
    assert not isinstance(raised.value, fake.Stalled)
    assert any(c.kind == "kill" for c in backend.calls)


# -- the lock (second task, point 4) --------------------------------------------------------------------


def test_q02_a_failed_constructor_releases_the_lock_before_it_raises(tmp_path):
    folder = tmp_path / "search"
    folder.mkdir()
    (folder / ev.LEDGER_NAME).write_bytes(b"not json\n")
    with pytest.raises(ev.EvaluatorError) as raised:
        build(tmp_path)
    (folder / ev.LEDGER_NAME).unlink()
    # the error is still held (as a caller that logs it would): its traceback keeps the
    # failed Evaluator alive, so only an explicit release frees the folder
    _, e = build(tmp_path)
    e.close()
    assert raised.value is not None


def test_r01_a_check_row_that_fails_stage_1_gets_no_ladder(tmp_path):
    ladder = StubLadder(lambda c: 0)
    backend, e = build(tmp_path, ladder=ladder)
    e.evaluate(e.base_request())
    backend.regions = (region("balance_off"),)  # a stage-1 failure, not a timeout
    row = e.evaluate(e.check_request("eps_pair", 1)).row
    assert row["gate"]["failure_label"] == "balance" and row["n_solves"] == 1
    assert ladder.contexts == [] and row["recovery"] is None


def test_r28_the_context_holds_a_copy_of_the_record(tmp_path):
    def plan(c):
        c.record["status"] = "edited by the ladder"
        return 0

    _, e = build(tmp_path, regions=(region("column_cap"),), ladder=StubLadder(plan))
    row = e.evaluate(e.base_request()).row
    assert row["gate"]["status"] == "failed"


class _NotCallableLadder:
    version = "not-callable-1"


def test_r30_a_non_callable_ladder_is_refused_at_build(tmp_path):
    with pytest.raises(ev.EvaluatorError, match="callable"):
        build(tmp_path, ladder=_NotCallableLadder())


def test_r23_a_reset_column_is_run_once_per_step(tmp_path):
    runs = {}

    def plan(c):
        before = sum(
            1 for k in backend.calls if k.kind == "solve" and k.member == "Run"
        )
        c.solve(c.request.x, reset_columns=(fake.COLUMN,))  # the cap region stays on
        runs["step"] = (
            sum(1 for k in backend.calls if k.kind == "solve" and k.member == "Run")
            - before
        )
        return 0

    backend, e = build(
        tmp_path, regions=(region("column_cap"),), ladder=StubLadder(plan)
    )
    e.evaluate(e.base_request())
    assert runs["step"] == 1


def test_r16_no_step_after_a_step_that_timed_out(tmp_path, monkeypatch):
    # a busy solver at the step's gate read: a timeout label with no kill (R6.6)
    busy = {"on": False}
    real_is_solving = fake.Solver.IsSolving
    real_gate = ev.Evaluator._gate

    def is_solving(self):
        value = real_is_solving.fget(self)
        return True if busy["on"] else value

    def gate_(self):
        busy["on"] = busy.get("arm", False)
        try:
            return real_gate(self)
        finally:
            busy["on"] = False

    monkeypatch.setattr(fake.Solver, "IsSolving", property(is_solving))
    monkeypatch.setattr(ev.Evaluator, "_gate", gate_)
    seen = {}

    def plan(c):
        busy["arm"] = True
        step = c.solve(c.request.x)
        busy["arm"] = False
        seen["step"] = (
            step.timed_out,
            step.record["failure_label"],
            c._evaluator.session.app is not None,
        )
        with pytest.raises(ev.EvaluatorError, match="timed out"):
            c.solve(c.request.x)
        return 0

    _, e = build(tmp_path, regions=(region("column_cap"),), ladder=StubLadder(plan))
    e.evaluate(e.base_request())
    assert seen["step"] == (True, "timeout", True)


class TestCrashMonitor:
    def test_failed_restart_is_committed_before_the_monitors_error_exit(
        self, tmp_path, monkeypatch
    ):
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        e.session.restarts_without_solve = 3
        pid = backend.pid
        backend.table.kill(pid, backend.table.processes[pid].started)
        request = moved(e, H101_Tout=630.0)
        with pytest.raises(RestartLimit):
            e.evaluate(request)
        row = lines(e)[1]
        assert row["gate"]["failure_label"] == "com_error"
        restart = row["g1_events"][-1]
        assert (restart["outcome"], restart["error_type"], restart["count_after"]) == (
            "failed",
            "RestartLimit",
            3,
        )
        assert row == e._monitor.read()[2]
        e.close()
        backend, reopened = build(tmp_path)
        baseline = len(backend.calls)
        assert reopened.evaluate(request).row == row
        assert len(backend.calls) == baseline
        reopened.close()

    @pytest.mark.parametrize("boundary", ["restart", "before_append", "after_append"])
    def test_interrupted_crash_stays_failed_once(self, tmp_path, monkeypatch, boundary):
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        request = moved(e, H101_Tout=630.0)
        pid = backend.pid
        backend.table.kill(pid, backend.table.processes[pid].started)
        original = e.ledger.append

        def stop(row=None):
            if boundary == "after_append":
                original(row)
            raise KeyboardInterrupt()

        with monkeypatch.context() as patch:
            if boundary == "restart":
                patch.setattr(e.session, "restart", stop)
            else:
                patch.setattr(e.ledger, "append", stop)
            with pytest.raises(KeyboardInterrupt):
                e.evaluate(request)
        journal = e._monitor.read()[2]
        assert journal["gate"]["failure_label"] == "com_error"
        assert journal["g1_events"][-1]["outcome"] == (
            "unknown" if boundary == "restart" else "reopened"
        )
        e.close()
        for _ in range(2):
            backend, reopened = build(tmp_path)
            before = len(backend.calls)
            cached = reopened.evaluate(request)
            assert cached.served and cached.row == journal == lines(reopened)[1]
            assert len(lines(reopened)) == 2 and len(backend.calls) == before
            reopened.close()

    @pytest.mark.parametrize(
        "change",
        [
            "point",
            "id",
            "base",
            "manifest",
            "inputs",
            "gate",
            "origin",
            "foreign_run",
            "previous_row",
        ],
    )
    def test_orphan_with_conflicting_identity_cannot_spend_another_call(
        self, tmp_path, monkeypatch, change
    ):
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        pid = backend.pid
        backend.table.kill(pid, backend.table.processes[pid].started)
        request = moved(e, H101_Tout=630.0)
        with monkeypatch.context() as patch:

            def stop(row):
                raise KeyboardInterrupt()

            patch.setattr(e.ledger, "append", stop)
            with pytest.raises(KeyboardInterrupt):
                e.evaluate(request)
        orphan = e._monitor.read()[2]
        if change == "point":
            orphan["x"]["H101_Tout"] = 631.0
        elif change == "id":
            (e.ledger.folder / "g1/2.json").unlink()
            orphan["eval_id"] = 3
        elif change == "base":
            orphan["base_case_id"] = "another-base"
        elif change == "manifest":
            orphan["manifest_sha256"] = "f" * 64
        elif change == "inputs":
            orphan["evaluator_inputs_sha256"] = "a" * 64
        elif change == "gate":
            orphan["gate"]["status"] = "ok"
        elif change == "origin":
            orphan["origin"] = "eps_pair"
            orphan["verifies"] = 1
        elif change == "foreign_run":
            orphan["run_id"] = "another-run"
            orphan["g1_events"][0]["request"]["run_id"] = "another-run"
        else:
            prior = lines(e)[0]
            prior["acq_s"] = 15.0
            e.ledger.path.write_text(json.dumps(prior) + "\n", encoding="ascii")
        e._monitor.write(orphan)
        stored = e.ledger.path.read_bytes()
        folder = e.ledger.folder
        e.close()
        with pytest.raises(ev.EvaluatorError, match="G1 checkpoint"):
            build(tmp_path, folder=folder)
        assert (folder / ev.LEDGER_NAME).read_bytes() == stored

    def test_missing_monitor_recovers_from_the_ledger_and_conflict_refuses(
        self, tmp_path
    ):
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        pid = backend.pid
        backend.table.kill(pid, backend.table.processes[pid].started)
        row = e.evaluate(moved(e, H101_Tout=630.0)).row
        path = e.ledger.folder / "g1" / "2.json"
        path.unlink()
        e.close()
        _, rebuilt = build(tmp_path)
        assert rebuilt._monitor.read() == {2: row}
        changed = copy.deepcopy(row)
        changed["g1_events"][-1]["outcome"] = "unknown"
        rebuilt._monitor.write(changed)
        rebuilt.close()
        with pytest.raises(ev.EvaluatorError, match="conflicts with evaluation 2"):
            build(tmp_path)

    def test_timeout_retry_completed_on_its_own_scientific_evidence(
        self, tmp_path, monkeypatch
    ):
        backend, e = build(tmp_path)
        real = e._attempt
        calls = 0

        def timed_once(request, times):
            nonlocal calls
            calls += 1
            backend.stall = "solver.CanSolve" if calls == 1 else None
            return real(request, times)

        monkeypatch.setattr(e, "_attempt", timed_once)
        row = e.evaluate(e.base_request()).row
        assert calls == 2 and row["gate"]["status"] == "ok"
        assert len(row["g1_events"]) == 1 and row["g1_events"][0]["event"] == "restart"
        assert row == e._monitor.read()[1]
        e.ledger.path.write_bytes(b"")
        e.close()
        with pytest.raises(ev.EvaluatorError, match="G1 checkpoint"):
            build(tmp_path)

    def test_unknown_member_with_unreadable_original_pid_stays_an_error(
        self, tmp_path, monkeypatch
    ):
        h = _r3_Harness(tmp_path, post_kill="lookup")
        h.evaluate(h.e.base_request())
        pid = h.backend.pid
        h.backend.table.kill(pid, h.backend.table.processes[pid].started)
        monkeypatch.setattr(h.backend.table, "entries", lambda pids: {})
        with pytest.raises(AttributeError):
            h.evaluate(h.moved(H101_Tout=630.0))
        assert len(lines(h.e)) == 1 and h.e._monitor.read() == {}
        h.e.close()

    def test_unrelated_python_attribute_error_never_triggers_process_diagnostics(
        self, tmp_path, monkeypatch
    ):
        _, e = build(tmp_path)
        e.evaluate(e.base_request())

        def bug():
            raise AttributeError("ordinary Python callback bug")

        def unexpected():
            pytest.fail("Python errors must not run a process census")

        monkeypatch.setattr(e.session, "hold", bug)
        monkeypatch.setattr(e.session.processes, "listed", unexpected)
        with pytest.raises(AttributeError, match="ordinary Python"):
            e.evaluate(moved(e, H101_Tout=630.0))
        assert len(lines(e)) == 1
        e.close()

    @pytest.mark.parametrize("operation", ["reopen", "verification save"])
    def test_loss_on_a_check_reopen_or_save_keeps_the_failed_subject(
        self, tmp_path, monkeypatch, operation
    ):
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        request = e.check_request("verify", 1)
        name = "open" if operation == "reopen" else "save_as"
        real = getattr(e.session, name)

        def fail_once(path):
            monkeypatch.setattr(e.session, name, real)
            raise fake.server_unavailable()

        monkeypatch.setattr(e.session, name, fail_once)
        row = e.evaluate(request).row
        assert row["g1_events"][0]["operation"] == operation
        assert row["gate"]["failure_label"] == "com_error" and row["metrics"] is None
        assert row["verifies"] == 1 and e.evaluate(request).served
        assert row["g1_events"][-1]["base_case_id"] == e.base_case_id
        assert e.session.case_path == Path(BASE).resolve()
        assert not any(call.kind == "save_as" for call in backend.calls)
        e.close()

    def test_fourth_uninterrupted_crash_refuses_restart_and_preserves_all_four_failures(
        self, tmp_path, monkeypatch
    ):
        backend, e = build(tmp_path)
        _read_raises(monkeypatch, fake.server_unavailable)
        requests = [
            e.base_request(),
            *(moved(e, H101_Tout=t) for t in (628.0, 629.0, 630.0)),
        ]
        for count, request in enumerate(requests[:-1], 1):
            row = e.evaluate(request).row
            assert row["g1_events"][-1]["count_after"] == count
            assert row["gate"]["failure_label"] == "com_error"
        with pytest.raises(RestartLimit):
            e.evaluate(requests[-1])
        rows = lines(e)
        assert len(rows) == 4
        assert e._monitor.read() == {row["eval_id"]: row for row in rows}
        assert rows[-1]["g1_events"][-1]["error_type"] == "RestartLimit"
        assert sum(call.kind == "start" for call in backend.calls) == 4
        e.close()

    def test_failed_timeout_only_restart_keeps_a_distinct_unpaid_attempt_diagnostic(
        self, tmp_path
    ):
        h = _r3_Harness(tmp_path)
        h.evaluate(h.e.base_request())
        h.session.start_timeout_s = 50.0
        h.backend.stall = "solver.CanSolve"
        with pytest.raises(SessionError, match="after a restart"):
            h.evaluate(h.moved(H101_Tout=630.0))
        assert len(lines(h.e)) == 1
        attempts = list((h.e.ledger.folder / "g1" / "restart_attempts").glob("*.json"))
        assert len(attempts) == 1
        audit = json.loads(attempts[0].read_bytes())
        assert attempts[0].stem == audit["attempt_id"]
        assert (
            audit["scientific_row"] is None
            and audit["registration"]["attempted_eval_id"] == 2
        )
        assert audit["registration"]["x"]["H101_Tout"] == 630.0
        assert audit["g1_events"][-1]["outcome"] == "failed"
        assert audit["g1_events"][-1]["count_after"] == 1
        assert h.e._monitor.read() == {}
        h.e.close()
        _, e = build(
            tmp_path,
            folder=h.e.ledger.folder,
            settings_data=settings(timeout=_r3_TIMEOUT_S),
        )
        new = e.evaluate(moved(e, H101_Tout=631.0)).row
        assert new["eval_id"] == 2 and "g1_events" not in new
        assert audit == json.loads(attempts[0].read_bytes())
        e.close()


class TestCrashCorrections:
    @staticmethod
    def _kill(backend):
        pid = backend.pid
        birth = backend.table.processes[pid].started
        backend.table.kill(pid, birth)
        return pid, birth

    @staticmethod
    def _pending(tmp_path, monkeypatch, check=False):
        backend, evaluator = build(tmp_path)
        evaluator.evaluate(evaluator.base_request())
        request = (
            evaluator.check_request("verify", 1)
            if check
            else moved(evaluator, H101_Tout=630.0)
        )
        TestCrashCorrections._kill(backend)
        with monkeypatch.context() as patch:

            def interrupt(row):
                raise KeyboardInterrupt()

            patch.setattr(evaluator.ledger, "append", interrupt)
            with pytest.raises(KeyboardInterrupt):
                evaluator.evaluate(request)
        return evaluator, request, evaluator._monitor.read()[2]

    @pytest.mark.parametrize("publication,outcome", [(1, "unknown"), (2, "reopened")])
    def test_fsynced_journal_before_first_or_second_rename_recovers_once(
        self, tmp_path, monkeypatch, publication, outcome
    ):
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        self._kill(backend)
        request = moved(e, H101_Tout=630.0)
        final = e.ledger.folder / "g1" / "2.json"
        temp = final.with_suffix(".json.tmp")
        replace_file = os.replace
        calls = 0

        def interrupted(source, destination):
            nonlocal calls
            if Path(destination) == final:
                calls += 1
                if calls == publication:
                    raise KeyboardInterrupt()
            replace_file(source, destination)

        with monkeypatch.context() as patch:
            patch.setattr(os, "replace", interrupted)
            with pytest.raises(KeyboardInterrupt):
                e.evaluate(request)
        expected = json.loads(temp.read_bytes())["row"]
        assert expected["g1_events"][-1]["outcome"] == outcome
        assert final.exists() == (publication == 2)
        e.close()
        for _ in range(2):
            backend, resumed = build(tmp_path)
            before = len(backend.calls)
            result = resumed.evaluate(request)
            assert (
                result.served and result.row == expected == resumed._monitor.read()[2]
            )
            assert lines(resumed) == [resumed.ledger.rows[0], expected]
            assert len(backend.calls) == before and not temp.exists()
            resumed.close()

    def test_fsynced_mirror_of_an_existing_failed_row_is_promoted(self, tmp_path):
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        self._kill(backend)
        request = moved(e, H101_Tout=630.0)
        paid = e.evaluate(request).row
        stored = e.ledger.path.read_bytes()
        final = e.ledger.folder / "g1" / "2.json"
        temp = final.with_suffix(".json.tmp")
        final.replace(temp)
        e.close()
        backend, resumed = build(tmp_path)
        before = len(backend.calls)
        assert resumed.evaluate(request).served and resumed._monitor.read() == {2: paid}
        assert (
            resumed.ledger.path.read_bytes() == stored and len(backend.calls) == before
        )
        assert final.exists() and not temp.exists()
        resumed.close()

    @pytest.mark.parametrize(
        "change",
        ["incomplete", "duplicate_identity", "point", "restart", "bad_checksum"],
    )
    def test_conflicting_temp_preserves_both_publications_and_ledger(
        self, tmp_path, monkeypatch, change
    ):
        e, _, _ = self._pending(tmp_path, monkeypatch)
        final = e.ledger.folder / "g1" / "2.json"
        temp = final.with_suffix(".json.tmp")
        payload = json.loads(final.read_bytes())
        if change == "incomplete":
            temp.write_bytes(b'{"search_id"')
        elif change == "duplicate_identity":
            temp.write_bytes(
                final.read_bytes().replace(
                    b'"run_id":', b'"run_id": "another-producer", "run_id":', 1
                )
            )
        else:
            if change == "point":
                payload["row"]["x"]["H101_Tout"] += 1
            if change == "restart":
                payload["row"]["g1_events"][-1]["count_after"] += 1
            payload.pop("sha256")
            payload["sha256"] = (
                "0" * 64
                if change == "bad_checksum"
                else hashlib.sha256(ev.canonical_json(payload)).hexdigest()
            )
            temp.write_text(json.dumps(payload), encoding="utf-8")
        files = (e.ledger.path, final, temp)
        before = [p.read_bytes() for p in files]
        e.close()
        with pytest.raises(ev.EvaluatorError, match="G1"):
            build(tmp_path)
        assert [p.read_bytes() for p in files] == before

    @pytest.mark.parametrize(
        "kind",
        [
            "matching_object",
            "matching_prefix",
            "point",
            "subject",
            "producer",
            "duplicate_producer",
            "short",
            "malformed",
        ],
    )
    def test_pending_crash_checks_unterminated_ledger_identity(
        self, tmp_path, monkeypatch, kind
    ):
        e, request, expected = self._pending(tmp_path, monkeypatch, check=True)
        tail_row = copy.deepcopy(expected)
        if kind == "point":
            tail_row["x"]["H101_Tout"] += 1
        elif kind == "subject":
            tail_row["verifies"] += 1
        elif kind == "producer":
            tail_row["run_id"] = "different-producer"
        tail = json.dumps(
            tail_row, ensure_ascii=True, allow_nan=False, separators=(",", ":")
        ).encode("ascii")
        if kind == "matching_prefix":
            tail = tail.split(b',"gate":', 1)[0] + b',"ga'
        elif kind == "duplicate_producer":
            tail = tail.replace(
                b'"run_id":', b'"run_id":"another-producer","run_id":', 1
            )
        elif kind == "short":
            tail = b'{"eval_id":2,'
        elif kind == "malformed":
            tail = b'{"broken"[;'
        with e.ledger.path.open("ab") as writer:
            writer.write(tail)
        original = e.ledger.path.read_bytes()
        proof = e.ledger.folder / "g1" / "2.json"
        evidence = proof.read_bytes()
        e.close()
        if kind.startswith("matching_"):
            backend, resumed = build(tmp_path)
            before = len(backend.calls)
            assert (
                resumed.evaluate(request).served and resumed.ledger.rows[-1] == expected
            )
            assert len(lines(resumed)) == 2 and len(backend.calls) == before
            resumed.close()
        else:
            with pytest.raises(ev.EvaluatorError, match="ledger row conflicts"):
                build(tmp_path)
            assert e.ledger.path.read_bytes() == original
        assert proof.read_bytes() == evidence

    def test_successful_temp_without_a_paid_row_never_supplies_scientific_evidence(
        self, tmp_path, monkeypatch
    ):
        backend, e = build(tmp_path)
        attempt = e._attempt
        calls = 0

        def timed_once(request, times):
            nonlocal calls
            calls += 1
            backend.stall = "solver.CanSolve" if calls == 1 else None
            return attempt(request, times)

        monkeypatch.setattr(e, "_attempt", timed_once)
        assert e.evaluate(e.base_request()).row["gate"]["status"] == "ok"
        final = e.ledger.folder / "g1" / "1.json"
        temp = final.with_suffix(".json.tmp")
        final.replace(temp)
        e.ledger.path.write_bytes(b"")
        saved = temp.read_bytes()
        e.close()
        with pytest.raises(ev.EvaluatorError, match="G1 checkpoint"):
            build(tmp_path)
        assert (
            temp.read_bytes() == saved
            and not final.exists()
            and not e.ledger.path.read_bytes()
        )

    def test_slow_settings_diagnosis_stays_outside_the_originating_timer(
        self, tmp_path, monkeypatch
    ):
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        request = e.check_request("verify", 1)
        lookup = e._lookup
        real_census = ev.census
        timers = []

        class Refused:
            def __setattr__(obj, name, value):
                monkeypatch.setattr(e, "_lookup", lookup)
                self._kill(backend)
                raise fake.property_put_failed("Item." + name)

        def settings_lookup(word, name):
            if word == "column_flowsheet":
                return Refused()
            return lookup(word, name)

        def slow_census(provider):
            timers.append(backend.clock.next_deadline())
            backend.clock.advance(70)
            return real_census(provider)

        monkeypatch.setattr(e, "_lookup", settings_lookup)
        monkeypatch.setattr(ev, "census", slow_census)
        row = e.evaluate(request).row
        assert timers == [None]
        assert row["gate"]["failure_label"] == "com_error" and row["n_solves"] == 0
        assert row["g1_events"][0]["operation"] == "setting write"
        assert row["g1_events"][0]["evidence"] == "owned_pid_ended"
        assert not row["recovery"] and row == e._monitor.read()[2]
        before = len(backend.calls)
        assert e.evaluate(request).served and len(backend.calls) == before
        e.close()

    @pytest.mark.parametrize("delay", [0, 7, 70])
    def test_paid_solve_time_ends_at_com_failure_before_pid_diagnosis(
        self, tmp_path, monkeypatch, delay
    ):
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        request = moved(e, H101_Tout=630.0)
        real_census = ev.census
        timers = []

        def failed_release():
            backend.clock.advance(2)
            self._kill(backend)
            raise fake.member_lookup_failed("Open.Solver")

        def delayed_census(provider):
            timers.append(backend.clock.next_deadline())
            backend.clock.advance(delay)
            return real_census(provider)

        monkeypatch.setattr(e.session, "release", failed_release)
        monkeypatch.setattr(ev, "census", delayed_census)
        row = e.evaluate(request).row
        assert timers == [None]
        assert (row["solve_s"], row["n_solves"]) == (2, 1)
        assert row["gate"]["failure_label"] == "com_error"
        assert row["g1_events"][0]["evidence"] == "owned_pid_ended"
        assert e.evaluate(request).served
        e.close()

    @pytest.mark.parametrize(
        "operation,message",
        [
            ("sleep", "DelayConfig.interval"),
            ("sleep", "DelayConfig.IsSolving"),
            ("hold", "DelayConfig.interval"),
        ],
    )
    def test_python_callback_does_not_attribute_an_unrelated_dead_pid(
        self, tmp_path, monkeypatch, operation, message
    ):
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())

        def python_error(*args):
            self._kill(backend)
            raise AttributeError(message)

        def unexpected(provider):
            pytest.fail("an unrelated Python error ran a census")

        if operation == "sleep":
            monkeypatch.setattr(e, "_sleep", python_error)
        else:
            monkeypatch.setattr(e.session, "hold", python_error)
        monkeypatch.setattr(ev, "census", unexpected)
        with pytest.raises(AttributeError, match=message):
            e.evaluate(moved(e, H101_Tout=630.0))
        assert len(lines(e)) == 1 and not e._monitor.read()
        e.close()

    def test_empty_provider_failure_is_unknown_even_for_a_confirmed_member_access(
        self, tmp_path, monkeypatch
    ):
        from sketch2sim.optim.hysys.processes import ProcessTableError

        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        backend.post_kill = "lookup"
        self._kill(backend)

        def unavailable():
            raise ProcessTableError("")

        monkeypatch.setattr(backend.table, "listed", unavailable)
        with pytest.raises(AttributeError):
            e.evaluate(moved(e, H101_Tout=630.0))
        assert len(lines(e)) == 1 and not e._monitor.read()
        e.close()

    @pytest.mark.parametrize("proved", [True, False])
    def test_lost_reopened_bed_uses_its_own_authenticated_process_once(
        self, tmp_path, monkeypatch, proved
    ):
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        backend.post_kill = "unavailable"
        first = self._kill(backend)
        lookup = e._lookup
        original_census = ev.census
        seen = []

        class DeadBed:
            @property
            def TubeDiameterValue(obj):
                seen.append(self._kill(backend))
                raise fake.member_lookup_failed("<unknown>.TubeDiameterValue")

        def lookup_after_restart(word, name):
            if word == "operation" and name in DIAMETERS and backend.pid != first[0]:
                return DeadBed()
            return lookup(word, name)

        def census_after_timer(provider):
            assert backend.clock.next_deadline() is None
            backend.clock.advance(70)
            observed = original_census(provider)
            return observed if proved else replace(observed, error="")

        monkeypatch.setattr(e, "_lookup", lookup_after_restart)
        monkeypatch.setattr(ev, "census", census_after_timer)
        with pytest.raises(SessionError if proved else AttributeError):
            e.evaluate(moved(e, H101_Tout=630.0))
        failed = lines(e)[1]
        crash, restart = failed["g1_events"]
        assert (crash["pid"], crash["started"]) == first
        assert len(seen) == 1 and first != seen[0]
        assert restart["outcome"] == "failed" and restart["count_after"] == 1
        if proved:
            again = restart["crash_during_restart"]
            assert (again["pid"], again["started"]) == seen[0]
            assert (
                again["operation"] == "restart bed check"
                and again["evidence"] == "owned_pid_ended"
            )
        else:
            assert "crash_during_restart" not in restart
        assert (
            failed == e._monitor.read()[2]
            and failed["gate"]["failure_label"] == "com_error"
        )
        assert sum(call.kind == "start" for call in backend.calls) == 2
        e.close()


class TestCompleteCrashEvidence:
    @pytest.mark.parametrize("paid", [False, True])
    def test_duplicate_full_line_cannot_hide_another_producer(
        self, tmp_path, monkeypatch, paid
    ):
        e, request, expected = TestCrashCorrections._pending(
            tmp_path, monkeypatch, check=True
        )
        if paid:
            e.ledger.append(expected)
        lines_on_disk = e.ledger.path.read_bytes().splitlines(keepends=True)
        index = 1 if paid else 0
        lines_on_disk[index] = lines_on_disk[index].replace(
            b'"run_id":', b'"run_id":"unrelated-producer","run_id":', 1
        )
        body = b"".join(lines_on_disk)
        e.ledger.path.write_bytes(body)
        proof_path = e.ledger.folder / "g1" / "2.json"
        proof = proof_path.read_bytes()
        e.close()
        with pytest.raises(ev.EvaluatorError, match="duplicate field"):
            build(tmp_path)
        assert e.ledger.path.read_bytes() == body and proof_path.read_bytes() == proof
        assert request.verifies == 1

    @staticmethod
    def _begin(tmp_path, trigger):
        backend, e = build(tmp_path)
        e.evaluate(e.base_request())
        original = (e.session.own_pid, e.session.own_started)
        backend.post_kill = "unavailable"
        if trigger == "crash":
            TestCrashCorrections._kill(backend)
        else:
            backend.stall = "solver.CanSolve"
        return backend, e, original, moved(e, H101_Tout=630.0)

    @staticmethod
    def _observed_restart(e, request, trigger):
        if trigger == "crash":
            records = lines(e)
            assert (
                len(records) == 2 and records[1]["gate"]["failure_label"] == "com_error"
            )
            assert records[1] == e._monitor.read()[2]
            crash, restart = records[1]["g1_events"]
            assert (
                crash["request"]["x"] == request.x
                and crash["evidence"] == "rpc_disconnect"
            )
            return restart
        assert len(lines(e)) == 1 and not e._monitor.read()
        attempts = list((e.ledger.folder / "g1" / "restart_attempts").glob("*.json"))
        assert len(attempts) == 1
        attempt = json.loads(attempts[0].read_bytes())
        assert (
            attempt["scientific_row"] is None
            and attempt["registration"]["x"] == request.x
        )
        assert attempt["registration"]["attempted_eval_id"] == 2
        (restart,) = attempt["g1_events"]
        return restart

    @pytest.mark.parametrize("trigger", ["crash", "timeout"])
    @pytest.mark.parametrize(
        "member", ["SimulationCases", "SimulationCases.Open", "Activate"]
    )
    def test_real_proxy_failure_in_g1s_internal_open_keeps_the_new_process_identity(
        self, tmp_path, monkeypatch, trigger, member
    ):
        backend, e, original, request = self._begin(tmp_path, trigger)
        enter = fake._Com._enter
        identities = []
        census_before = ev.census
        calls = []

        def stop_before_member(proxy, name, put=False):
            if proxy._pid != original[0] and name == member:
                identities.append(TestCrashCorrections._kill(backend))
                backend.post_kill = "lookup"
                backend.stall = None
            return enter(proxy, name, put)

        def diagnose_after_timer(provider):
            calls.append(backend.clock.next_deadline())
            backend.clock.advance(70)
            return census_before(provider)

        monkeypatch.setattr(fake._Com, "_enter", stop_before_member)
        monkeypatch.setattr(ev, "census", diagnose_after_timer)
        with pytest.raises(SessionError):
            e.evaluate(request)
        assert calls == [None] and len(identities) == 1
        restart = self._observed_restart(e, request, trigger)
        assert restart["outcome"] == "failed" and restart["count_after"] == 1
        detail = restart["crash_during_restart"]
        assert (
            detail["evidence"] == "owned_pid_ended"
            and detail["error"]["hresult"] is None
        )
        assert detail["operation"].endswith(member.rsplit(".", 1)[-1])
        assert (detail["pid"], detail["started"]) == identities[0] != original
        assert sum(call.kind == "start" for call in backend.calls) == 2
        stored = e.ledger.path.read_bytes()
        e.close()
        if trigger == "crash":
            next_backend, resumed = build(tmp_path)
            before = len(next_backend.calls)
            replay = resumed.evaluate(request)
            assert replay.served and replay.row == resumed._monitor.read()[2]
            assert (
                resumed.ledger.path.read_bytes() == stored
                and len(next_backend.calls) == before
            )
            resumed.close()

    @pytest.mark.parametrize(
        "state",
        [
            "absent",
            "reused",
            "live",
            "incomplete_census",
            "empty_provider_error",
            "no_authenticated_birth",
        ],
    )
    def test_internal_open_distinguishes_observed_process_loss_and_unknown_evidence(
        self, tmp_path, monkeypatch, state
    ):
        backend, e, original, request = self._begin(tmp_path, "crash")
        enter = fake._Com._enter
        census_before = ev.census
        seen = []

        def selected(proxy, name, put=False):
            if proxy._pid != original[0] and name == "Activate":
                if state == "live":
                    raise fake.member_lookup_failed("Open.Activate")
                pid, birth = TestCrashCorrections._kill(backend)
                backend.post_kill = "lookup"
                if state == "absent":
                    backend.table.processes.pop(pid)
                elif state == "reused":
                    backend.table.processes[pid] = fake.Entry(2, birth + 1)
                elif state == "no_authenticated_birth":
                    e.session.own_started = None
            return enter(proxy, name, put)

        def diagnostic(provider):
            seen.append(e.session.own_pid)
            observed = census_before(provider)
            if state == "incomplete_census":
                return replace(observed, unreadable=frozenset({e.session.own_pid}))
            if state == "empty_provider_error":
                return replace(observed, error="")
            return observed

        monkeypatch.setattr(fake._Com, "_enter", selected)
        monkeypatch.setattr(ev, "census", diagnostic)
        proved = state in ("absent", "reused")
        with pytest.raises(SessionError if proved else AttributeError):
            e.evaluate(request)
        restart = self._observed_restart(e, request, "crash")
        if proved:
            assert restart["crash_during_restart"]["evidence"] == "owned_pid_" + state
        else:
            assert "crash_during_restart" not in restart
        assert len(seen) == (0 if state == "no_authenticated_birth" else 1)
        assert sum(call.kind == "start" for call in backend.calls) == 2
        e.close()

    @pytest.mark.parametrize(
        "location", ["path", "argument", "log", "start", "same_identity"]
    )
    def test_dotted_python_error_or_old_process_does_not_become_a_second_crash(
        self, tmp_path, monkeypatch, location
    ):
        from sketch2sim.optim.hysys import session as session_module

        backend, e, original, request = self._begin(tmp_path, "crash")

        def python_error():
            if backend.pid != original[0]:
                TestCrashCorrections._kill(backend)
            raise AttributeError("Open.Activate")

        if location == "path":
            real_path = session_module.Path

            def path(value):
                if backend.pid != original[0]:
                    python_error()
                return real_path(value)

            monkeypatch.setattr(session_module, "Path", path)
        elif location == "argument":

            def string_argument(value):
                if isinstance(value, Path) and backend.pid != original[0]:
                    TestCrashCorrections._kill(backend)
                    raise AttributeError("SimulationCases.Open")
                return str(value)

            monkeypatch.setattr(session_module, "str", string_argument, raising=False)
        elif location == "log":

            def logger(event, record):
                if event == "open" and backend.pid != original[0]:
                    python_error()

            monkeypatch.setattr(e.session, "_log_sink", logger)
        elif location == "start":
            monkeypatch.setattr(e.session, "start", python_error)
        else:

            def stale_restart():
                backend.post_kill = "lookup"
                e.session.case = None
                e.session.open(e._base)

            monkeypatch.setattr(e.session, "restart", stale_restart)

        def unexpected(provider):
            pytest.fail(
                "a Python callback or the old process issued a second diagnostic"
            )

        monkeypatch.setattr(ev, "census", unexpected)
        with pytest.raises(AttributeError):
            e.evaluate(request)
        assert "crash_during_restart" not in self._observed_restart(e, request, "crash")
        e.close()

    def test_an_expired_internal_open_deadline_keeps_the_existing_error_exit(
        self, tmp_path, monkeypatch
    ):
        backend, e, original, request = self._begin(tmp_path, "crash")
        enter = fake._Com._enter

        def hang_only_in_new_process(proxy, name, put=False):
            if proxy._pid != original[0] and name == "SimulationCases.Open":
                backend.stall = "application.SimulationCases.Open"
            return enter(proxy, name, put)

        def unexpected(provider):
            pytest.fail("a settled genuine timeout issued a missing-member census")

        monkeypatch.setattr(fake._Com, "_enter", hang_only_in_new_process)
        monkeypatch.setattr(ev, "census", unexpected)
        with pytest.raises(SessionError, match="after a restart"):
            e.evaluate(request)
        restart = self._observed_restart(e, request, "crash")
        assert (
            restart["error_type"] == "SessionTimeout"
            and "crash_during_restart" not in restart
        )
        assert sum(call.kind == "start" for call in backend.calls) == 2
        e.close()
