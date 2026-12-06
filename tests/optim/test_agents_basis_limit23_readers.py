"""Limit 23 (amendment 199, 199.4, item 5): a column's stage count that the user gives
outside the range 10 to 100 of ``spec_loop/defaults.csv``, above it and below it, carried
without HYSYS through what reads the count after stage ``basis``: D0's conversion of a
theoretical count into the tray section (``d0_driver.hysys_stages``), A1's held structural
entry on the tray section (``a1_variables.py``), and the tray count in the column's cost
(``metrics.column_size``, then ``module_factors`` of ``capex_costing.py`` and of
``cost_engine.py``).

The two counts are the trial's (199.2, item 4): 150 and 5 theoretical stages. The settings
rows, the bare-module factors and the A1 bounds are made-up round numbers, not a case's."""

from __future__ import annotations

import json

import pytest

from sketch2sim.optim import capex_costing, cost_engine, metrics
from sketch2sim.optim.agents import a1_variables as a1
from sketch2sim.optim.agents import basis_agent as ba
from sketch2sim.optim.spec_loop import d0_driver
from sketch2sim.optim.variables import (
    check_bounds,
    check_ready_for_search,
    load_variables,
)
from tests.optim.agents_guard import no_live_llm  # noqa: F401
from tests.optim.test_agents_a1 import BASE_READS, good_answer, skeleton, write_base
from tests.optim.test_agents_a1 import run as run_a1

pytestmark = pytest.mark.usefixtures("no_live_llm")

TRAYS_READ = "tray_section|COL-1/Main Tower|NumberOfTrays|stages"
"""The base read of the made-up column's tray section in ``test_agents_a1.py``."""

SETTINGS = {  # made-up rows in the long form of settings_resolved.json
    "sizing": {
        "tray_efficiency_distillation": {"value": 0.5, "unit": "-"},
        "tray_efficiency_absorption": {"value": 0.5, "unit": "-"},
        "tray_spacing_m": {"value": 0.5, "unit": "m"},
        "column_top_allowance_m": {"value": 1.0, "unit": "m"},
        "column_bottom_allowance_m": {"value": 2.0, "unit": "m"},
    }
}
SIEVE_TRAYS = {"form": "sieve_trays", "F_BM": 1.5, "F_BM0": 1.0}  # made-up factors
NO_PRESSURE = {"usable_factor": None, "disposition": "not_applicable", "reason": None}


# -- D0's conversion ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "count, feed, partial, converted",
    [
        (150, 75, False, (149, 75)),
        (150, 75, True, (148, 74)),
        (5, 3, False, (4, 3)),
        (5, 3, True, (3, 2)),
    ],
    ids=["above, total", "above, partial", "below, total", "below, partial"],
)
def test_d0_converts_a_count_outside_the_range_into_its_tray_section(count, feed, partial, converted):
    assert d0_driver.hysys_stages(count, feed, partial) == converted


def test_the_edge_of_the_rule_on_the_chains_own_conversion():
    """The least theoretical count that the stage takes is 3 behind a total condenser and 4
    behind a partial one (a tray section of :data:`basis_agent.MIN_TRAYS` = 2 trays); one
    below gives 1 tray. On the trays basis the count is the tray section."""
    seam = ba.load_seam()
    assert ba.MIN_TRAYS == 2
    assert seam.stage_range == (10, 100)  # the agent's own range does not change
    theoretical = [(3, False), (2, False), (4, True), (3, True), (150, False), (5, True)]
    assert [ba.tray_section(seam, n, "theoretical", p) for n, p in theoretical] == [2, 1, 2, 1, 149, 3]
    assert [ba.tray_section(seam, n, "trays", True) for n in (2, 1, 150)] == [2, 1, 150]


# -- A1's held structural entry ------------------------------------------------------------------


@pytest.mark.parametrize(
    "trays, lower, upper",
    [(2, 1, 3), (149, 120, 180)],
    ids=["base 2, the least", "base 149, above 100"],
)
def test_a1_holds_the_tray_section_of_a_count_outside_the_range(tmp_path, trays, lower, upper):
    base = write_base(tmp_path / "base", base_reads={**BASE_READS, TRAYS_READ: float(trays)})
    path = tmp_path / "skeleton.json"
    path.write_text(json.dumps(skeleton()), encoding="utf-8")
    inputs = a1.load_base_inputs(base, path)
    answer = good_answer()
    answer["structural"] = [{"id": "COL1_N", "lower": lower, "upper": upper}]
    result, fake, ctx = run_a1(inputs, tmp_path, answer)
    assert result.outcome.source == "llm" and result.outcome.tries == 1
    offered = json.loads((ctx.log_dir / a1.INPUT_FILE).read_text(encoding="utf-8"))["structural"]
    assert [(s["id"], s["base_value"]) for s in offered] == [("COL1_N", float(trays))]
    written = tmp_path / "variables.json"
    written.write_text(json.dumps(result.variables_json), encoding="utf-8")
    file = load_variables(written)
    check_ready_for_search(file)
    assert check_bounds(file) == ()
    (held,) = file.structural_tier
    assert (held.lower, held.initial, held.upper) == (float(lower), float(trays), float(upper))


# -- the tray count in the column's cost ---------------------------------------------------------


@pytest.mark.parametrize(
    "count, partial, section, real, height, factors",
    [
        (150, False, 149, 298, 152.0, (447.0, 298.0)),
        (150, True, 148, 296, 151.0, (444.0, 296.0)),
        (5, False, 4, 8, 7.0, (22.384139248760285, 14.922759499173523)),
        (5, True, 3, 6, 6.0, (19.37818033860591, 12.91878689240394)),
    ],
    ids=["above, total", "above, partial", "below, total", "below, partial"],
)
def test_the_column_cost_counts_the_trays_of_a_count_outside_the_range(
    count, partial, section, real, height, factors
):
    trays, _ = d0_driver.hysys_stages(count, 1, partial)
    assert trays == section
    size = metrics.column_size(SETTINGS, n_stages=trays, has_condenser_or_reboiler=True)
    assert (size.trays, size.height_m) == (real, height)
    for module in (capex_costing, cost_engine):
        got, cause = module.module_factors(SIEVE_TRAYS, NO_PRESSURE, size.trays)
        assert cause is None, module.__name__
        assert got == pytest.approx(factors, rel=1e-12), module.__name__
