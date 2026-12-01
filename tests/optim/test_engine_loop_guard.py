"""The loop never runs on a null objective (the orchestrator's request of 2026-11-28,
22:02): a converged row without the objective, or the metrics engine's ``missing``
naming it, is the error exit; a row that failed stage 1 carries no objective by design
and passes. numpy only: every refusal here comes before phase 0's design."""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
import pytest

from sketch2sim.optim.engine.config import OptimizerSettings
from sketch2sim.optim.engine.harness.problems import (
    HARNESS_PROBLEMS,
    Outcome,
)
from sketch2sim.optim.engine.harness.runner import _SingleObjectiveHarness
from sketch2sim.optim.engine.harness.standin import StandInEvaluator
from sketch2sim.optim.engine.loop import (
    ObjectiveMissing,
    Search,
    _named,
)
from sketch2sim.optim.engine.record import SearchRecord
from sketch2sim.optim.engine.space import ObjectiveSpec
from sketch2sim.optim.evaluator import Request

SETTINGS = OptimizerSettings(
    solve_budget=40,
    morris_r=4,
    sobol_factor=2,
    hv_plateau_pct=1.0,
    hv_window=30,
    seed=0,
)
BRANIN = HARNESS_PROBLEMS["branin_c20"]


@dataclass(frozen=True)
class _NullObjective:
    """Branin's box, every point converged, the objective never computed."""

    name: str = "null_objective"
    optimum: float = float("nan")

    @property
    def dim(self) -> int:
        return BRANIN.dim

    def spec(self):
        return BRANIN.spec()

    def evaluate(self, x: np.ndarray) -> Outcome:
        return Outcome(False, None, 1.0, 1.0)


def _run(problem, missing=None):
    standin = StandInEvaluator(problem, solve_budget=SETTINGS.solve_budget)
    with pytest.raises(ObjectiveMissing) as caught:
        search = _SingleObjectiveHarness(
            standin.evaluate,
            lambda: standin.rows,
            base_case_id=standin.base_case_id,
            spec=standin.spec,
            settings=SETTINGS,
            objective=ObjectiveSpec("f"),
            record=SearchRecord(None),
            screening_metric_ids=("f",),
        )
        search.run(screen=True, missing=missing)
    return standin, str(caught.value)


@pytest.mark.parametrize(
    "missing",
    [
        {"f": ["prices.toluene", "utilities.steam"]},
        ["f"],
        ["f: prices.toluene (C1.1)"],
        "f",
    ],
)
def test_the_engine_naming_the_objective_refuses_before_the_first_solve(
    missing,
) -> None:
    standin, message = _run(BRANIN, missing)
    assert standin.solves == 0 and standin.rows == []
    assert "f" in message and "null objective" in message


@pytest.mark.parametrize("missing", [None, {}, [], {"capex_MUSD": "x"}, ["fx", "g: f"]])
def test_gaps_that_do_not_name_the_objective_do_not_refuse(missing) -> None:
    assert _named(missing, "f") == []


def test_objective_specific_e2_input_reasons_keep_an_empty_tuple_clear() -> None:
    assert _named({"f": ()}, "f") == []
    assert _named({"f": ("first source", "second source")}, "f") == [
        "f: first source",
        "f: second source",
    ]


def test_a_converged_row_without_the_objective_is_the_error_exit() -> None:
    standin, message = _run(_NullObjective())
    assert standin.solves == 1  # the base row, before phase 0's design
    assert standin.rows[0]["gate"]["status"] == "ok"
    assert "row 1 (base)" in message and "settings gap" in message


def test_a_row_that_failed_stage_1_passes_the_guard() -> None:
    @dataclass(frozen=True)
    class _Crashing(_NullObjective):
        def evaluate(self, x: np.ndarray) -> Outcome:
            return Outcome(True)

    standin = StandInEvaluator(_Crashing(), solve_budget=10)
    search = Search(
        standin.evaluate,
        lambda: standin.rows,
        base_case_id=standin.base_case_id,
        spec=replace(
            standin.spec,
            objectives=tuple(
                ObjectiveSpec(key) for key in ("capex_MUSD", "opex_MUSD_y", "co2e_kg_t")
            ),
        ),
        settings=SETTINGS,
        record=SearchRecord(None),
    )
    row = search.evaluate(Request(x=standin.spec.held, origin="base")).row
    assert row["gate"]["status"] == "failed" and row["metrics"] is None
