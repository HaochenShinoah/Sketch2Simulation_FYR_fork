"""Stand-in tests of FIX-D0D, task 2: the product trace behind the named stop
``untraced_product`` (``d0_driver._column_draw``).

The trace follows the answer sheet's product stream upstream to a product of the column.
Two general defects of it, found by reading:

(a) ``ForkBuild.column_products`` is keyed by role, so a column's second side draw
    overwrites its first there, while ``product_places`` keeps both: a product traced to
    the first side draw met "has no producer", and the stop's question left that draw out;
(b) a unit with two sides (a heat exchanger, a fired heater) always has two inlets, so a
    product that leaves one of its sides met "has 2 inlets, not one", though the inlet on
    the same side is the one that the product comes from.

The builds are small neutral scripts read by ``read_fork_build``; two tests run the
crop-shaped stand-in of ``b_s1_helpers`` through ``d0_arguments``. No HYSYS, no model call.

Correction A (the advising session's review of ``409ba76``): the loop stage's check before
HYSYS, ``stage.overhead_draw``, read the draw's role from ``column_products`` alone, so a
product from the first of two side draws, which D0 now traces, ended there with a
``KeyError`` in place of the named stop ``product_not_overhead``.
"""

from __future__ import annotations

import pytest

from sketch2sim.optim.spec_loop import d0_driver as drv
from sketch2sim.optim.spec_loop import stage as stg

from .test_spec_loop_d0_driver import (  # noqa: F401 - sheet and utilities are fixtures
    _basis,
    _build,
    sheet,
    utilities,
)

HEAD = """TYPES = {
    "column_distillation": ["distillation"],
    "heat_exchanger": ["heatexop"],
    "fired_heater": ["dynamicfiredheaterop"],
    "cooler": ["coolerop"],
    "pump": ["pumpop"],
    "mixer": ["mixerop"],
}
"""


def _read(tmp_path, *lines: str) -> drv.ForkBuild:
    """A neutral build: the column ``C1`` with its feed ``N0``, and the lines given."""
    script = [
        HEAD,
        "add_unit('C1', 'Column one', TYPES['column_distillation'])",
        "add_stream('N0', 'Feed zero')",
        "connect_column_feed('C1', 'N0', stage=6)",
        *lines,
    ]
    path = tmp_path / "hysys_combined_latest.py"
    path.write_text("\n".join(script) + "\n", encoding="utf-8")
    return drv.read_fork_build(path)


def _draw(build: drv.ForkBuild, label: str) -> str:
    return drv._column_draw(build, "C1", drv.match_stream(build, label), label)


# -- (a) a column with two side draws ----------------------------------------------------------

SIDE_DRAWS = (
    "add_stream('N1', 'Top one')",
    "add_stream('N2', 'Side one')",
    "add_stream('N3', 'Side two')",
    "add_stream('N4', 'Bottom one')",
    "connect_column_product('C1', 'N1', 'distillate')",
    "connect_column_product('C1', 'N2', 'side_draw', stage=3, phase='liquid')",
    "connect_column_product('C1', 'N3', 'side_draw', stage=9, phase='liquid')",
    "connect_column_product('C1', 'N4', 'bottoms')",
    "add_unit('K1', 'Cooler one', TYPES['cooler'])",
    "add_unit('K2', 'Cooler two', TYPES['cooler'])",
    "add_stream('N5', 'Product five')",
    "add_stream('N6', 'Product six')",
    "connect('K1', 'N2', 'single_in')",
    "connect('K1', 'N5', 'single_out')",
    "connect('K2', 'N3', 'single_in')",
    "connect('K2', 'N6', 'single_out')",
)


def test_the_reader_keeps_both_side_draws_by_stream_and_one_by_role(tmp_path):
    # the build as the reader gives it, unchanged by the mend: the role table holds the
    # last side draw, the table of places holds both
    build = _read(tmp_path, *SIDE_DRAWS)
    assert build.column_products["C1"]["side_draw"] == "N3"
    assert {s: p["role"] for s, p in build.product_places["C1"].items()} == {
        "N1": "distillate",
        "N2": "side_draw",
        "N3": "side_draw",
        "N4": "bottoms",
    }


def test_a_product_traced_to_the_first_of_two_side_draws_is_drawn_from_it(tmp_path):
    assert _draw(_read(tmp_path, *SIDE_DRAWS), "N5") == "Side one"


def test_a_product_that_is_the_first_of_two_side_draws_is_drawn_from_it(tmp_path):
    assert _draw(_read(tmp_path, *SIDE_DRAWS), "N2") == "Side one"


def test_a_product_traced_to_the_second_side_draw_is_drawn_from_it_as_before(tmp_path):
    build = _read(tmp_path, *SIDE_DRAWS)
    assert _draw(build, "N6") == "Side two"
    assert _draw(build, "N3") == "Side two"


def test_each_product_of_a_column_has_the_column_as_its_producer(tmp_path):
    build = _read(tmp_path, *SIDE_DRAWS)
    assert [build.producer(s) for s in ("N1", "N2", "N3", "N4")] == ["C1"] * 4
    # a stream that the build makes nowhere still has none
    assert build.producer("N0") is None


def test_the_stops_question_lists_every_product_of_the_column(tmp_path):
    build = _read(tmp_path, *SIDE_DRAWS)
    with pytest.raises(drv.UntracedProduct) as stop:
        _draw(build, "N99")
    assert "no stream of the fork's build has this label" in str(stop.value)
    (question,) = stop.value.questions
    assert question["products"] == sorted(
        ["Top one", "Side one", "Side two", "Bottom one"]
    )


def test_a_product_of_another_column_is_still_a_named_stop(tmp_path):
    build = _read(
        tmp_path,
        "add_unit('C2', 'Column two', TYPES['column_distillation'])",
        "add_stream('N1', 'Top one')",
        "add_stream('N7', 'Other side one')",
        "add_stream('N8', 'Other side two')",
        "connect_column_product('C1', 'N1', 'distillate')",
        "connect_column_product('C2', 'N7', 'side_draw', stage=2)",
        "connect_column_product('C2', 'N8', 'side_draw', stage=5)",
    )
    for label in ("N7", "N8"):
        with pytest.raises(drv.UntracedProduct, match="another column, 'C2'"):
            _draw(build, label)


def test_d0_takes_the_draw_of_the_first_of_two_side_draws(tmp_path, sheet, utilities):
    """The crop-shaped stand-in with two side draws; its product cooler takes the first."""
    build = _build(
        tmp_path,
        extra_lines=(
            "add_stream('S_SIDE_A', 'Side Draw A')",
            "add_stream('S_SIDE_B', 'Side Draw B')",
            "connect_column_product('T-101', 'S_SIDE_A', 'side_draw', stage=5)",
            "connect_column_product('T-101', 'S_SIDE_B', 'side_draw', stage=9)",
        ),
    )
    build.connections = [
        c for c in build.connections if c != ("E-105", "S_DIST", "single_in")
    ] + [("E-105", "S_SIDE_A", "single_in")]
    rows, dT_min = utilities
    args = drv.d0_arguments(build, sheet, basis=_basis(), utilities=rows, dT_min=dT_min)
    assert {s["draw"] for s in args.columns["T-101"]["specs"]} == {"Side Draw A"}


# -- correction A: the loop stage's check before HYSYS on a column with two side draws ---------


def _side_product(stream: str) -> dict:
    return {"stream": stream, "component": "Beta", "purity": {"value": 0.99}}


@pytest.mark.parametrize("label", ["N5", "N2"])
def test_a_product_from_the_first_of_two_side_draws_is_the_loop_stages_named_stop(
    tmp_path, label
):
    """``stage.overhead_draw`` takes the role of the draw that D0's trace gives. With (a)
    a product from the first of two side draws is drawn from it; its role is
    ``side_draw``, so the check before HYSYS ends with the named stop
    ``product_not_overhead``, not with a ``KeyError``."""
    build = _read(tmp_path, *SIDE_DRAWS)
    with pytest.raises(stg.LoopStop) as stop:
        stg.overhead_draw(build, "C1", _side_product(label))
    assert stop.value.code == "product_not_overhead"
    (question,) = stop.value.questions
    assert (question["role"], question["draw"]) == ("side_draw", "Side one")


@pytest.mark.parametrize(
    ("label", "role"),
    [("N1", "distillate"), ("N4", "bottoms")],
)
def test_the_top_and_the_bottom_of_a_column_with_two_side_draws_keep_their_roles(
    tmp_path, label, role
):
    assert stg.overhead_draw(_read(tmp_path, *SIDE_DRAWS), "C1", _side_product(label)) == role


@pytest.mark.parametrize("label", ["N6", "N3"])
def test_a_product_from_the_second_side_draw_is_the_named_stop_as_before(tmp_path, label):
    build = _read(tmp_path, *SIDE_DRAWS)
    with pytest.raises(stg.LoopStop) as stop:
        stg.overhead_draw(build, "C1", _side_product(label))
    assert stop.value.code == "product_not_overhead"
    assert stop.value.questions[0]["draw"] == "Side two"


# -- (b) a unit with two sides on the way ------------------------------------------------------

SIDED = [
    pytest.param("heat_exchanger", ("tube_in", "tube_out"), ("shell_in", "shell_out"), id="tube_side"),
    pytest.param("heat_exchanger", ("shell_in", "shell_out"), ("tube_in", "tube_out"), id="shell_side"),
    pytest.param("fired_heater", ("fired_in", "fired_out"), ("fuel_in", "flue_gas_out"), id="process_side"),
]


def _sided(tmp_path, kind, product_side, other_side, *extra: str) -> drv.ForkBuild:
    """The column's distillate ``N1`` leaves through one side of ``X1`` as ``N5``; the
    other side takes ``N6`` in and gives ``N7`` out."""
    (side_in, side_out), (other_in, other_out) = product_side, other_side
    return _read(
        tmp_path,
        "add_stream('N1', 'Top one')",
        "connect_column_product('C1', 'N1', 'distillate')",
        f"add_unit('X1', 'Two sides one', TYPES[{kind!r}])",
        "add_stream('N5', 'Product five')",
        "add_stream('N6', 'Other in')",
        "add_stream('N7', 'Other out')",
        f"connect('X1', 'N1', {side_in!r})",
        f"connect('X1', 'N5', {side_out!r})",
        f"connect('X1', 'N6', {other_in!r})",
        f"connect('X1', 'N7', {other_out!r})",
        *extra,
    )


@pytest.mark.parametrize(("kind", "product_side", "other_side"), SIDED)
def test_a_product_that_leaves_one_side_is_traced_on_that_side(
    tmp_path, kind, product_side, other_side
):
    build = _sided(tmp_path, kind, product_side, other_side)
    assert len(build.inlets("X1")) == 2
    assert _draw(build, "N5") == "Top one"


@pytest.mark.parametrize(("kind", "product_side", "other_side"), SIDED)
def test_a_product_further_on_is_traced_through_that_side(
    tmp_path, kind, product_side, other_side
):
    build = _sided(
        tmp_path,
        kind,
        product_side,
        other_side,
        "add_unit('P1', 'Pump one', TYPES['pump'])",
        "add_stream('N9', 'Product nine')",
        "connect('P1', 'N5', 'single_in')",
        "connect('P1', 'N9', 'single_out')",
    )
    assert _draw(build, "N9") == "Top one"


@pytest.mark.parametrize(("kind", "product_side", "other_side"), SIDED)
def test_a_product_of_the_other_side_is_not_traced_across_to_the_column(
    tmp_path, kind, product_side, other_side
):
    # the other side's outlet comes from the other side's inlet, a stream that the build
    # makes nowhere: the trace follows that inlet and stops there, never at the column
    build = _sided(tmp_path, kind, product_side, other_side)
    with pytest.raises(drv.UntracedProduct, match="'N6' has no producer"):
        _draw(build, "N7")


def test_a_two_sided_unit_with_two_inlets_on_the_products_side_is_still_a_named_stop(
    tmp_path,
):
    build = _sided(
        tmp_path,
        "heat_exchanger",
        ("tube_in", "tube_out"),
        ("shell_in", "shell_out"),
        "add_stream('N8', 'Second tube inlet')",
        "connect('X1', 'N8', 'tube_in')",
    )
    with pytest.raises(drv.UntracedProduct, match="'X1' on the way has 3 inlets, not one"):
        _draw(build, "N5")


def test_a_two_sided_unit_whose_roles_give_no_side_is_still_a_named_stop(tmp_path):
    build = _read(
        tmp_path,
        "add_stream('N1', 'Top one')",
        "connect_column_product('C1', 'N1', 'distillate')",
        "add_unit('X1', 'Two sides one', TYPES['heat_exchanger'])",
        "add_stream('N5', 'Product five')",
        "add_stream('N6', 'Other in')",
        "connect('X1', 'N1', 'single_in')",
        "connect('X1', 'N6', 'single_in')",
        "connect('X1', 'N5', 'single_out')",
    )
    with pytest.raises(drv.UntracedProduct, match="'X1' on the way has 2 inlets, not one"):
        _draw(build, "N5")


def test_a_mixer_with_two_inlets_is_still_a_named_stop(tmp_path):
    build = _read(
        tmp_path,
        "add_stream('N1', 'Top one')",
        "connect_column_product('C1', 'N1', 'distillate')",
        "add_unit('M1', 'Mixer one', TYPES['mixer'])",
        "add_stream('N5', 'Product five')",
        "add_stream('N6', 'Other in')",
        "connect('M1', 'N1', 'multi_in')",
        "connect('M1', 'N6', 'multi_in')",
        "connect('M1', 'N5', 'mixer_out')",
    )
    with pytest.raises(drv.UntracedProduct, match="'M1' on the way has 2 inlets, not one"):
        _draw(build, "N5")


def test_the_trace_takes_the_sides_that_the_basis_agent_takes():
    # added with the change (commit 2): one table of sides for the trace and the basis
    # agent's walk, so that the two never disagree about a unit's sides
    from sketch2sim.optim.agents import basis_agent

    assert drv.TWO_SIDES == basis_agent.TWO_SIDES


def test_d0_takes_the_draw_through_a_two_sided_exchanger(tmp_path, sheet, utilities):
    """The crop-shaped stand-in with an exchanger between the column's top product and
    the product cooler: the top product on the tube side, a coolant on the shell side."""
    build = _build(tmp_path)
    build.units["X-1"] = drv.ForkUnit("X-1", "X-1 Exchanger", "heatexop")
    build.streams.update(
        {"S_X_OUT": "Exchanged", "S_CW_IN": "Coolant In", "S_CW_OUT": "Coolant Out"}
    )
    build.connections = [
        c for c in build.connections if c != ("E-105", "S_DIST", "single_in")
    ] + [
        ("X-1", "S_DIST", "tube_in"),
        ("X-1", "S_X_OUT", "tube_out"),
        ("X-1", "S_CW_IN", "shell_in"),
        ("X-1", "S_CW_OUT", "shell_out"),
        ("E-105", "S_X_OUT", "single_in"),
    ]
    rows, dT_min = utilities
    args = drv.d0_arguments(build, sheet, basis=_basis(), utilities=rows, dT_min=dT_min)
    assert {s["draw"] for s in args.columns["T-101"]["specs"]} == {"Top Product"}
