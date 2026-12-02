"""The bench module of a search with the strict engine (``tools/bench/run_search_strict.py``;
amendment 19, 19.3, D3). Stand-ins only: no HYSYS, no search."""

from __future__ import annotations

import types

from sketch2sim.optim import metrics_engine
from sketch2sim.optim import run_search as rs
from tools.bench import run_search_strict as strict


def test_the_bench_module_gives_the_launcher_the_strict_engine(monkeypatch):
    seen = {}
    monkeypatch.setattr(rs, "main", lambda argv=None, *, make_engine=None: seen.update(argv=argv, make=make_engine) or 0)
    assert strict.main(["--anything"]) == 0
    assert seen == {"argv": ["--anything"], "make": strict.strict_engine}


def test_the_strict_engine_takes_the_benchs_own_plan(monkeypatch):
    calls = {}
    monkeypatch.setattr(metrics_engine, "plan_from_manifest",
                        lambda manifest, **kwargs: calls.setdefault("plan", (manifest, kwargs)) and "bench plan")
    monkeypatch.setattr(metrics_engine, "MetricsEngine", lambda **kwargs: calls.setdefault("engine", kwargs))
    gate = types.SimpleNamespace(
        product=types.SimpleNamespace(component="SYNTHETIC-A"), component_order=["SYNTHETIC-A"],
        molecular_weights={"SYNTHETIC-A": 1.0},
    )
    base = types.SimpleNamespace(manifest={"m": 1}, gate_inputs=gate, feed_materials={}, credited_stream_ids=[])
    strict.strict_engine({"sha256": "s"}, "the chain's plan", base)
    assert calls["plan"][0] == {"m": 1} and calls["plan"][1]["product"] == "SYNTHETIC-A"
    assert calls["engine"] == {"settings": {"sha256": "s"}, "plan": "bench plan"}
