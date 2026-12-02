"""The paper's fixed hypervolume frame (sprint stream A-S2, step 7), on made-up numbers."""

from __future__ import annotations

import json

import pytest

from sketch2sim.optim import hv_frame
from sketch2sim.optim.hv_frame import FrameError

BASE = {"capex_MUSD": 20.0, "opex_MUSD_y": -4.0, "co2e_kg_t": 500.0, "purity": 0.99}


def row(capex, opex, co2e, *, ok=True, slack=1.0):
    return {
        "gate": {"status": "ok" if ok else "failed", "slacks": {"limit": slack}},
        "metrics": {"capex_MUSD": capex, "opex_MUSD_y": opex, "co2e_kg_t": co2e},
    }


def test_the_frame_from_a_base_row_with_a_negative_opex():
    frame = hv_frame.fixed_frame(BASE)
    assert frame == {
        "objectives": ["capex_MUSD", "opex_MUSD_y", "co2e_kg_t"],
        "base": {"capex_MUSD": 20.0, "opex_MUSD_y": -4.0, "co2e_kg_t": 500.0},
        "scale": {"capex_MUSD": 20.0, "opex_MUSD_y": 4.0, "co2e_kg_t": 500.0},
        "reference": {"capex_MUSD": 0.5, "opex_MUSD_y": 0.5, "co2e_kg_t": 0.5},
        "margin": 0.5,
        "rule": "z = (f - f_base) / |f_base|; reference z = +margin",
    }
    # A lower (more negative) OpEx is better and maps below 0.
    assert hv_frame.normalise({"capex_MUSD": 22.0, "opex_MUSD_y": -5.0,
                               "co2e_kg_t": 450.0}, frame) == (0.1, -0.25, -0.1)
    assert hv_frame.normalise(BASE, frame) == (0.0, 0.0, 0.0)
    assert hv_frame.fixed_frame(BASE, margin=0.1)["reference"]["co2e_kg_t"] == 0.1


@pytest.mark.parametrize(
    "change",
    [{"capex_MUSD": 0.0}, {"opex_MUSD_y": None}, {"co2e_kg_t": float("nan")},
     {"capex_MUSD": True}],
)  # fmt: skip
def test_a_zero_missing_or_odd_base_objective_is_refused(change):
    with pytest.raises(FrameError):
        hv_frame.fixed_frame({**BASE, **change})


@pytest.mark.parametrize("margin", [0.0, -0.5, float("inf")])
def test_a_margin_must_be_finite_and_above_zero(margin):
    with pytest.raises(FrameError):
        hv_frame.fixed_frame(BASE, margin=margin)


def test_the_curve_counts_feasible_converged_rows_only():
    frame = hv_frame.fixed_frame(BASE)
    rows = [
        row(20.0, -4.0, 500.0),                      # the base point: z = 0, box 0.5^3
        row(18.0, -4.0, 500.0, ok=False),            # not converged
        row(18.0, -4.0, 500.0, slack=-0.1),          # converged, infeasible
        row(10.0, -6.0, 250.0),                      # dominates the base
        row(40.0, -2.0, 1000.0),                     # outside the reference box
    ]  # fmt: skip
    curve = hv_frame.hypervolume_curve(rows, frame)
    assert [index for index, _ in curve] == [1, 2, 3, 4, 5]
    assert curve[0][1] == pytest.approx(0.125)
    assert curve[1][1] == curve[2][1] == pytest.approx(0.125)
    # z of row 4 = (-0.5, -0.5, -0.5): box 1.0^3.
    assert curve[3][1] == pytest.approx(1.0)
    assert curve[4][1] == pytest.approx(1.0)
    assert hv_frame.hypervolume_curve([], frame) == []


def test_the_curve_can_take_the_callers_feasibility_rule():
    frame = hv_frame.fixed_frame(BASE)
    rows = [row(20.0, -4.0, 500.0, slack=-1.0)]
    assert hv_frame.hypervolume_curve(rows, frame)[0][1] == 0.0
    curve = hv_frame.hypervolume_curve(rows, frame, feasible=lambda r: True)
    assert curve[0][1] == pytest.approx(0.125)


def test_a_feasible_row_without_an_objective_is_refused():
    frame = hv_frame.fixed_frame(BASE)
    bad = row(20.0, -4.0, 500.0)
    bad["metrics"]["capex_MUSD"] = None
    with pytest.raises(FrameError, match="feasible row 1"):
        hv_frame.hypervolume_curve([bad], frame)


def test_write_and_read_keep_one_frame_per_case(tmp_path):
    frame = hv_frame.fixed_frame(BASE)
    path = tmp_path / "hv_frame.json"
    digest = hv_frame.write_frame(path, frame)
    assert digest == hv_frame.frame_sha256(frame) and len(digest) == 64
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["format"] == hv_frame.FORMAT and data["sha256"] == digest
    assert hv_frame.read_frame(path) == (frame, digest)
    with pytest.raises(FrameError, match="exists"):
        hv_frame.write_frame(path, frame)
    data["frame"]["margin"] = 0.4
    data["frame"]["reference"] = {k: 0.4 for k in data["frame"]["reference"]}
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(FrameError, match="sha256"):
        hv_frame.read_frame(path)


def test_a_tampered_frame_is_refused_before_use():
    frame = hv_frame.fixed_frame(BASE)
    for broken in (
        {**frame, "rule": "something else"},
        {**frame, "scale": {**frame["scale"], "capex_MUSD": 1.0}},
        {**frame, "reference": {**frame["reference"], "co2e_kg_t": 0.7}},
        {**frame, "objectives": ["capex_MUSD"]},
    ):
        with pytest.raises(FrameError):
            hv_frame.normalise(BASE, broken)
