"""Tests of tools/sprint/compare_oracle2.py (stream B-S1, step 10) on a synthetic record.

The record and the snapshot are made up here; the probe-16 record is never read by a
test (brief step 10).
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "tools" / "sprint" / "compare_oracle2.py"


@pytest.fixture(scope="module")
def cmp():
    spec = importlib.util.spec_from_file_location("_b_s1_compare_oracle2", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
        yield module
    finally:
        sys.modules.pop(spec.name, None)


RECORD = {
    "snapshot": {
        "streams": {
            "Gas Out": {
                "T_C": 50.0,
                "P_kPa": 1000.0,
                "F_kgmole_h": 10.0,
                "flows_kgmole_h": {"A": 1.0, "B": 9.0},
            },
            "Liquid Out": {
                "T_C": 100.0,
                "P_kPa": 200.0,
                "F_kgmole_h": 20.0,
                "flows_kgmole_h": {"A": 18.0, "B": 2.0},
            },
        },
        "duties_kW": {"Q-1": 300.0},
        "column": {"trays": 12, "reflux": {"hysys_reflux_ratio": 2.0}},
    }
}
SNAPSHOT = {
    "streams": {
        "Gas Out": {
            "T_C": 55.0,
            "P_kPa": 1000.0,
            "F_kgmole_h": 11.0,
            "flows_kgmole_h": {"A": 1.1, "B": 9.9},
        },
        "Bottoms": {
            "T_C": 99.0,
            "P_kPa": 210.0,
            "F_kgmole_h": 19.0,
            "flows_kgmole_h": {"A": 17.1, "B": 1.9},
        },
        "Extra": {
            "T_C": 1.0,
            "P_kPa": 1.0,
            "F_kgmole_h": 1.0,
            "flows_kgmole_h": {"A": 1.0},
        },
    },
    "duties_kW": {"Q-1": 330.0},
    "column": {"trays": 12, "reflux_ratio": 2.2},
}


def test_streams_are_compared_with_their_relative_deviation(cmp):
    result = cmp.compare(
        SNAPSHOT, RECORD, component="A", names={"Bottoms": "Liquid Out"}
    )
    rows = {r["crop"]: r for r in result["rows"]}
    assert rows["Gas Out"]["T_C"][2] == pytest.approx(0.1)
    assert rows["Gas Out"]["F_kgmole_h"][2] == pytest.approx(0.1)
    assert rows["Bottoms"]["record"] == "Liquid Out"
    assert rows["Bottoms"]["P_kPa"][2] == pytest.approx(0.05)
    assert rows["Bottoms"]["x"][0] == pytest.approx(0.9) and rows["Bottoms"]["x"][
        2
    ] == pytest.approx(0.0)
    assert result["unmatched"] == ["Extra"]


def test_the_report_is_written_with_its_state_and_the_comparison_only_parts(
    cmp, tmp_path
):
    run = tmp_path / "run"
    (run / "loop").mkdir(parents=True)
    (run / "loop" / "base_snapshot.json").write_text(
        json.dumps(SNAPSHOT), encoding="utf-8"
    )
    record = tmp_path / "record.json"
    record.write_text(json.dumps(RECORD), encoding="utf-8")
    mapping = tmp_path / "map.json"
    mapping.write_text(json.dumps({"Bottoms": "Liquid Out"}), encoding="utf-8")
    assert (
        cmp.main(
            [
                str(run),
                "--record",
                str(record),
                "--map",
                str(mapping),
                "--component",
                "A",
            ]
        )
        == 0
    )
    text = (run / cmp.OUT).read_text(encoding="utf-8")
    assert cmp.STATE in text
    assert "| Gas Out | Gas Out | 55 | 50 | +10.00 %" in text
    assert (
        "## For comparison only: duties (kW)" in text and "| Q-1 | 330 | 300 |" in text
    )
    assert "reflux ratio: crop 2.2, record 2" in text
    assert "`Extra`" in text


def test_a_zero_or_missing_value_has_no_deviation(cmp):
    assert cmp.deviation(None, 1.0) is None
    assert cmp.deviation(1.0, 0.0) is None and cmp.deviation(0.0, 0.0) == 0.0
    assert cmp.fraction({"F_kgmole_h": 0.0, "flows_kgmole_h": {"A": 0.0}}, "A") is None
