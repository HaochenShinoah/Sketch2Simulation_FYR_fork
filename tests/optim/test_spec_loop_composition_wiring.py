"""The stage's wiring of a composition's checks (review of 7a63185, nit 7): stage ``loop``
gives round 0's fill and the free rounds the same answers by slot and the case's component
order (D0's ``component_order``). So a composition of any source that differs from its
slot's answer is refused in a free round, as in round 0. The neutral case; no HYSYS, no
model call."""

from __future__ import annotations

import pytest

from sketch2sim.optim.spec_loop import __main__ as command
from sketch2sim.optim.spec_loop import stage

from .standin_fork_build import no_real_hysys  # noqa: F401 - the autouse guard
from .test_spec_loop_general_case import CONDENSER_GOAL_C, Z_TWO, neutral_chain
from .test_spec_loop_web_step import (
    CONDENSER,
    ESTIMATE,
    SLOT,
    Harness,
    _events,
    _web_run,
)

COMPOSITION = "W1:composition"


@pytest.fixture
def chain(tmp_path):
    return neutral_chain(tmp_path)


def test_round_0_and_the_free_rounds_hold_the_same_answers_and_order(
    chain, tmp_path, monkeypatch
):
    """The fill and the free rounds' slots get the case's order and the answers by slot
    from the stage, the feed's composition answer among them. The free rounds' check,
    as the stage wires it, takes the answer in the case's order from any source and
    refuses the same fractions out of that order, naming the answer."""
    fills: list[dict] = []
    engines: list[dict] = []
    real_fill, real_rounds = stage.fill, stage.FreeRounds

    def recording_fill(**kwargs):
        fills.append(kwargs)
        return real_fill(**kwargs)

    def recording_rounds(**fields):
        engines.append(fields)
        return real_rounds(**fields)

    monkeypatch.setattr(stage, "fill", recording_fill)
    monkeypatch.setattr(stage, "FreeRounds", recording_rounds)
    harness = Harness(
        estimates={SLOT: (ESTIMATE, "kPa"), CONDENSER: (CONDENSER_GOAL_C, "C")}
    )

    code, _, _ = _web_run(chain, tmp_path, harness, web=False)

    assert code == command.EXIT["ok"], _events(chain.folder, "stage_error")
    order = list(chain.record["component_order"])
    assert sorted(order) == sorted(Z_TWO)
    (filled,) = fills
    (engine,) = engines
    slots = engine["slots"]
    assert list(filled["composition_order"]) == order
    assert list(slots.composition_order) == order
    assert filled["answers_by_slot"][COMPOSITION]["id"] == "a14"
    assert dict(slots.answers_by_slot) == dict(filled["answers_by_slot"])

    def write(values, source="rule", ref="x"):
        entry = {
            "slot_id": COMPOSITION,
            "value": None,
            "values": values,
            "unit": "",
            "source": source,
            "ref": ref,
            "reason": "a test",
        }
        return slots.item(entry, "builder-9")[1]

    in_order = [Z_TWO[c] for c in order]
    assert write(in_order) == []
    assert write(in_order, source="answer", ref="a14") == []
    (problem,) = write(in_order[::-1])
    assert problem.startswith(
        f"{COMPOSITION}: answer 'a14' gives this slot's composition: cite it"
    )
    assert f"component order {order}" in problem


def test_the_stage_meets_the_names_before_it_converts_a_mass_feed(
    chain, tmp_path, monkeypatch
):
    """Review of daf0f909, should-fix 2: stage ``loop`` meets each composition answer's
    names to the case's order (``feed_compositions``) before it converts a mass feed
    (``molar_feeds``), on the same answers by slot; with the case's own names nothing is
    renamed."""
    calls: list[tuple[str, int, list]] = []
    real_names, real_feeds = stage.feed_compositions, stage.molar_feeds

    def names(case, by_slot, log):
        renamed = real_names(case, by_slot, log)
        calls.append(("feed_compositions", id(by_slot), renamed))
        return renamed

    def feeds(case, by_slot, *args):
        done = real_feeds(case, by_slot, *args)
        calls.append(("molar_feeds", id(by_slot), done))
        return done

    monkeypatch.setattr(stage, "feed_compositions", names)
    monkeypatch.setattr(stage, "molar_feeds", feeds)
    harness = Harness(
        estimates={SLOT: (ESTIMATE, "kPa"), CONDENSER: (CONDENSER_GOAL_C, "C")}
    )

    code, _, _ = _web_run(chain, tmp_path, harness, web=False)

    assert code == command.EXIT["ok"], _events(chain.folder, "stage_error")
    assert [c[0] for c in calls] == ["feed_compositions", "molar_feeds"]
    assert calls[0][1] == calls[1][1] and calls[0][2] == []
