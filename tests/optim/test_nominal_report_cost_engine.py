"""The nominal report without a strict cost module (amendment 19, 19.3, D3): it imports none,
reads the study rule that a costing module outside the chain registers, and prints the purge
figure of the chain's engine as null with its flag. Stand-ins only."""

from __future__ import annotations

import types
from pathlib import Path

from sketch2sim.optim import metrics
from sketch2sim.optim import nominal_report as f2


def test_the_report_imports_no_strict_cost_module():
    assert "metrics_engine" not in Path(f2.__file__).read_text(encoding="utf-8")


def test_the_study_rule_is_the_registered_one(monkeypatch):
    monkeypatch.setattr(metrics, "registered_costing", lambda: None, raising=False)
    assert f2._full_study_selected({"study": True}) is False  # a chain process: no study
    rule = {"full_study_selected": lambda settings: settings.get("study") is True}
    monkeypatch.setattr(metrics, "registered_costing", lambda: rule, raising=False)
    assert f2._full_study_selected({"study": True}) is True and f2._full_study_selected({}) is False


def test_the_purge_figure_prints_null_with_its_flag():
    flag = "SYNTHETIC flag: the purge's combustion potential is not computed"
    row = {
        "e2_breakdown": {"co2e_kg_h": {"scope1_fired": 1.0, "purge_combustion": None}},
        "e2_flags": {"purge_combustion": flag},
        "metrics": {"co2e_kg_t": 2.0},
    }
    point = types.SimpleNamespace(subject={"eval_id": 7}, verify=row)
    text = f2._engineering_section(types.SimpleNamespace(front=[point]))
    carbon = next(line for line in text.splitlines() if line.startswith("| 7 |"))
    assert carbon.split(" | ")[5] == "unavailable"  # the purge column: null
    assert "SYNTHETIC flag: the purge's combustion potential is not computed" in text
