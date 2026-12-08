"""X-S1's seeded stand-ins for the engine's two ablation switches (amendment 240, 240.5).

``run_engine``: one four-phase search through the engine's ``run_search`` over two
SYNTHETIC variables on the harness's stand-in E1, with COBYQA as the engine runs it and phase
3's proposals scripted (each one a fixed function of its index), and what it wrote.
``run_launcher``: one engine-arm run of the launcher on A-S1's stand-in (``Case`` of
``test_run_search.py``) with the same scripted phase 3, and its ledger.

Both functions pass a keyword to the engine or the launcher only where a test names one, so
the same file ran unchanged at ``9f6b2e6`` (before the switches): ``tests/optim/fixtures/
x_s1_default_search.json`` holds what both wrote there, twice equal, made by
``write_fixture`` from the top of a worktree at that commit. The tests run the same functions
with the switch off and compare."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from sketch2sim.optim.engine import loop
from sketch2sim.optim.engine.config import OptimizerSettings
from sketch2sim.optim.engine.harness.problems import Outcome
from sketch2sim.optim.engine.harness.standin import StandInEvaluator
from sketch2sim.optim.engine.record import SearchRecord
from sketch2sim.optim.engine.space import Candidate, ObjectiveSpec, SearchSpec

IDS = ("capex_MUSD", "opex_MUSD_y", "co2e_kg_t")

SETTINGS = OptimizerSettings(60, 2, 2, 1.0, 30, 5, backbone_evals_per_run=6)
"""The budget 60, Morris r 2, Sobol factor 2, hv_plateau_pct 1.0, hv_window 30 (more phase-3
rows than the budget leaves, so no plateau), seed 5, and 6 calls per backbone run (COBYQA's
first model takes 2n + 1 = 5 of them)."""

FIXTURE = Path(__file__).resolve().parent / "fixtures" / "x_s1_default_search.json"

ENGINE_FILES = ("search.json", "optimizer_config.json", "screening.json")
"""The files of the engine's record that the stand-in compares."""

ROW_KEYS = ("eval_id", "origin", "verifies", "x", "gate", "metrics")
"""The fields of a ledger row that the launcher's stand-in compares (its times and the
session's own fields left out)."""


class TwoVariables:
    """SYNTHETIC: two variables on [0, 1] and three smooth objectives in conflict."""

    candidates = (Candidate("x", 0.0, 1.0, 0.5), Candidate("y", 0.0, 1.0, 0.4))

    def spec(self) -> SearchSpec:
        return SearchSpec(self.candidates, tuple(ObjectiveSpec(i) for i in IDS))

    def evaluate(self, x: Any) -> Outcome:
        a, b = float(x[0]), float(x[1])
        return Outcome(
            False,
            slacks={},
            scaled_slacks={},
            objectives={
                IDS[0]: 2.0 + a + 0.5 * b,
                IDS[1]: 1.0 + (a - 0.55) ** 2 + (b - 0.3) ** 2,
                IDS[2]: 3.0 - a + 0.2 * b,
            },
        )


class ScriptedPhase3:
    """Phase 3's proposals as fixed functions of their index (no model fitted), with the
    arguments of each call kept: the centre, the frame, the required slacks and the seed."""

    def __init__(self, ids: tuple[str, ...]) -> None:
        self.ids = ids
        self.calls: list[dict[str, Any]] = []
        self._original: Any = None

    def _proposal(self, search, rows, centre, region, frame, required, seed):
        index = len(self.calls)
        self.calls.append(
            {
                "rows": len(rows),
                "centre": centre["eval_id"],
                "frame": frame.as_json(),
                "required": list(required),
                "seed": seed,
            }
        )
        x = dict(search.spec.held)
        for k, name in enumerate(self.ids):
            c = search.spec.candidate(name)
            u = 0.05 + ((0.37 + 0.24 * k) * (index + 1)) % 0.9
            x[name] = c.lower + u * (c.upper - c.lower)
        return x, {}

    def __enter__(self) -> ScriptedPhase3:
        script = self

        def proposal(search, rows, centre, region, frame, required, seed):
            return script._proposal(search, rows, centre, region, frame, required, seed)

        self._original = loop._FourPhaseSearch.__dict__["_proposal"]
        loop._FourPhaseSearch._proposal = proposal
        return self

    def __exit__(self, *exc: Any) -> None:
        loop._FourPhaseSearch._proposal = self._original


def _read(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def run_engine(folder: Path, **engine_keywords: Any) -> dict[str, Any]:
    """One seeded search into ``folder`` (made here; ``engine_keywords`` go to the engine's
    ``run_search``) and what it wrote: the stand-in's rows without their acquisition times,
    the files of :data:`ENGINE_FILES` (None where absent), the stop and each phase-3 call."""
    from tests.optim.test_engine_four_phase import dispatch

    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=False)
    port = StandInEvaluator(TwoVariables(), solve_budget=SETTINGS.solve_budget)
    with ScriptedPhase3(("x", "y")) as script:
        result = dispatch(port, SearchRecord(folder), SETTINGS, **engine_keywords)
    return {
        "stop_rule": result.stop_rule,
        "rows": [{k: v for k, v in row.items() if k != "acq_s"} for row in port.rows],
        "files": {name: _read(folder / name) for name in ENGINE_FILES},
        "phase3_calls": script.calls,
    }


LAUNCHER_SEARCHED = ("H101_Tout", "E102_Tout")
"""The two variables that A-S1's stand-in searches (the others held: its ``HELD``)."""


def run_launcher(tmp_path: Path, **changes: Any) -> dict[str, Any]:
    """One engine-arm launcher run on A-S1's stand-in with a budget of 40 (Morris r 2, Sobol
    factor 1, 5 calls per backbone run: every phase runs), the scripted phase 3, and
    ``changes`` given to ``Case.run``: the exit, the stop, the ledger's rows by
    :data:`ROW_KEYS` and the search's ``optimizer_config.json`` without its settings digest
    (which holds the stand-in's paths)."""
    from tests.optim.test_run_search import Case

    case = Case(Path(tmp_path), budget=40)
    with ScriptedPhase3(LAUNCHER_SEARCHED):
        code = case.run(arm="engine", **changes)
    folders = sorted((case.runs / "cs4_s1_test" / "search").iterdir())
    config = _read(folders[0] / "optimizer_config.json") if folders else None
    if isinstance(config, dict):
        config.pop("settings_sha256", None)
    return {
        "exit": code,
        "stop_rule": json.loads(case.output[-1]).get("stop_rule"),
        "rows": [{k: row.get(k) for k in ROW_KEYS} for row in case.rows()] if folders else [],
        "optimizer_config": config,
    }


def write_fixture(scratch: Path) -> dict[str, Any]:
    """Run both stand-ins twice, each run in its own folder under ``scratch``, and write
    :data:`FIXTURE` where the two runs agree (else ValueError): run from the top of a
    worktree at 9f6b2e6, with the main checkout's Python."""
    scratch = Path(scratch)
    runs = []
    for attempt in ("first", "second"):
        runs.append(
            {
                "engine": run_engine(scratch / attempt / "engine"),
                "launcher": run_launcher(scratch / attempt / "launcher"),
            }
        )
    if runs[0] != runs[1]:
        raise ValueError("the stand-ins are not repeatable: no fixture written")
    FIXTURE.write_text(json.dumps(runs[0], indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return runs[0]
