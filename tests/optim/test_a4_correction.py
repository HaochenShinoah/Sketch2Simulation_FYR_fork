"""Stream A-S3: the ``e4_chooser`` hook that agent A2 needs, and (later steps) agent A4.

Stand-ins only: no test starts HYSYS (``fake_hysys.no_real_hysys``) and no test makes a
live model call. The search here is the analytic stand-in of the four-phase tests, with
three made-up candidates on [0, 1]; no number of a case is used.
"""

from __future__ import annotations

import json
from dataclasses import replace

import pytest

from sketch2sim.optim.engine import loop
from sketch2sim.optim.engine.config import ConfigError, E4Fields, default_e4
from sketch2sim.optim.engine.harness.standin import StandInEvaluator
from sketch2sim.optim.engine.record import SearchRecord
from sketch2sim.optim.engine.screening import ScreeningResult
from sketch2sim.optim.engine.space import Candidate

from .fake_hysys import no_real_hysys  # noqa: F401 (autouse guard: no real HYSYS)
from .test_engine_backbone import _Problem
from .test_engine_four_phase import SETTINGS, bytes_in, dispatch, scripted, untouched

# -- the e4_chooser hook (brief step 1) ------------------------------------------------------

VARIABLES = ("x", "y", "z")
HOOK_SETTINGS = replace(SETTINGS, solve_budget=40, hv_window=1, hv_plateau_pct=1e8)
CHOSEN = E4Fields(("x", "y"), {}, "llm", {"kept": "A2: the fake chooser of this test"})
LATER = (
    "init",
    "backbone",
    "densify",
)  # the origins after E4, where a dropped candidate is held


def _port() -> StandInEvaluator:
    """Three candidates on [0, 1], each starting at 0.5; three smooth objectives."""
    problem = _Problem(
        candidates=tuple(Candidate(v, 0.0, 1.0, 0.5) for v in VARIABLES),
        values=lambda x: (
            2 + x[0] + 0.1 * x[1],
            (x[0] - 0.55) ** 2 + 1 + 0.05 * x[2],
            3 - x[0],
        ),
    )
    return StandInEvaluator(problem, solve_budget=HOOK_SETTINGS.solve_budget)


def _proposals(monkeypatch):
    """Scripted densify proposals (no acquisition model), the same in every run."""
    return scripted(
        monkeypatch,
        lambda i, search: search.space.x_from_unit(
            [0.31 + 0.01 * i] * len(search.space.kept)
        ),
    )


class _Chooser:
    """A fake A2: it records each call and returns the fields it was given."""

    def __init__(self, fields):
        self.fields, self.calls = fields, []

    def __call__(self, result, spec):
        self.calls.append((result, spec))
        if isinstance(self.fields, BaseException):
            raise self.fields
        return self.fields


class _PowerCut(RuntimeError):
    """The process stops after E4 was stored (the launcher's wall deadline, say)."""


def _search_json(folder):
    return json.loads((folder / "search.json").read_text(encoding="utf-8"))


def _folder(tmp_path, name):
    folder = tmp_path / name
    folder.mkdir()
    return folder


def test_the_chooser_decides_e4_once_with_the_morris_result_and_is_stored(
    monkeypatch, tmp_path
):
    port, chooser = _port(), _Chooser(CHOSEN)
    _proposals(monkeypatch)
    result = dispatch(
        port,
        SearchRecord(tmp_path),
        HOOK_SETTINGS,
        clock=lambda: 0.0,
        e4_chooser=chooser,
    )
    assert result.entered and result.stop_rule in (loop.STOP_PLATEAU, loop.STOP_BUDGET)
    assert len(chooser.calls) == 1
    screening, spec = chooser.calls[0]
    assert isinstance(screening, ScreeningResult) and spec is port.spec
    assert screening.variables == VARIABLES and screening.r == HOOK_SETTINGS.morris_r
    # The chooser's fields, source "llm" included, are written and read back unchanged.
    assert result.e4 == CHOSEN
    stored = _search_json(tmp_path)["e4"]
    assert stored == CHOSEN.as_json() and E4Fields.from_json(stored) == CHOSEN
    config = json.loads((tmp_path / "optimizer_config.json").read_text("utf-8"))
    assert config["active_variables"] == ["x", "y"]
    report = json.loads((tmp_path / "screening.json").read_text("utf-8"))
    assert report["kept"] == ["x", "y"] and report["rules"] == dict(CHOSEN.rules)
    later = [row for row in port.rows if row["origin"] in LATER]
    assert later and {row["x"]["z"] for row in later} == {0.5}  # dropped: held
    assert len({row["x"]["y"] for row in later}) > 1  # kept: searched
    # A second run on the same finished record asks nothing and writes nothing.
    before = bytes_in(tmp_path)
    again = dispatch(
        port,
        SearchRecord(tmp_path),
        HOOK_SETTINGS,
        evaluate=untouched,
        rows=untouched,
        e4_chooser=chooser,
    )
    assert not again.entered and again.stop_rule == result.stop_rule
    assert len(chooser.calls) == 1 and bytes_in(tmp_path) == before


def test_a_resume_after_e4_reuses_the_stored_choice_and_never_asks_again(
    monkeypatch, tmp_path
):
    port, chooser = _port(), _Chooser(CHOSEN)

    def cut_at_the_first_sobol_point(request):
        if request.origin == "init":
            raise _PowerCut("stopped at the first Sobol point")
        return port.evaluate(request)

    with pytest.raises(_PowerCut):
        dispatch(
            port,
            SearchRecord(tmp_path),
            HOOK_SETTINGS,
            evaluate=cut_at_the_first_sobol_point,
            e4_chooser=chooser,
        )
    assert len(chooser.calls) == 1
    assert _search_json(tmp_path)["e4"] == CHOSEN.as_json()
    assert _search_json(tmp_path)["stop_rule"] is None
    _proposals(monkeypatch)
    # The re-entry replays the stored Morris report against the stored choice (the
    # check that F1's replay also runs) before it goes on; the chooser is not asked.
    other = _Chooser(E4Fields(("z",), {}, "llm", {"kept": "A2: never asked"}))
    result = dispatch(
        port, SearchRecord(tmp_path), HOOK_SETTINGS, clock=lambda: 0.0, e4_chooser=other
    )
    assert other.calls == [] and result.entered and result.e4 == CHOSEN
    assert result.stop_rule in (loop.STOP_PLATEAU, loop.STOP_BUDGET)
    assert {row["x"]["z"] for row in port.rows if row["origin"] in LATER} == {0.5}


def test_without_a_chooser_the_search_writes_what_default_e4_writes(
    monkeypatch, tmp_path
):
    plain, through = _folder(tmp_path, "plain"), _folder(tmp_path, "through")
    _proposals(monkeypatch)
    first = dispatch(_port(), SearchRecord(plain), HOOK_SETTINGS, clock=lambda: 0.0)
    _proposals(monkeypatch)
    second = dispatch(
        _port(),
        SearchRecord(through),
        HOOK_SETTINGS,
        clock=lambda: 0.0,
        e4_chooser=default_e4,
    )
    assert first.e4 == second.e4 and first.e4.source == "default"
    assert first.stop_rule == second.stop_rule
    assert bytes_in(plain) == bytes_in(through)
    assert set(bytes_in(plain)) == {
        "evaluations.jsonl",
        "optimizer_config.json",
        "screening.json",
        "search.json",
    }


@pytest.mark.parametrize(
    "fields, refusal",
    [
        ({"active_variables": ["x"], "scaling": {}}, "not E4's fields"),
        (E4Fields((), {}, "llm", {}), "not readable"),
        (E4Fields(("x",), {"x": "cubic"}, "llm", {}), "not readable"),
        (E4Fields(("x",), {}, 7, {}), "not readable"),
        (E4Fields(("w",), {}, "llm", {}), "not searched candidates"),
        (E4Fields(("x", "x"), {}, "llm", {}), "repeat"),
    ],
)
def test_fields_a_resume_could_not_use_are_refused_before_e4_is_written(
    tmp_path, fields, refusal
):
    chooser = _Chooser(fields)
    with pytest.raises(ValueError, match=refusal):
        dispatch(_port(), SearchRecord(tmp_path), HOOK_SETTINGS, e4_chooser=chooser)
    assert len(chooser.calls) == 1
    assert "e4" not in _search_json(tmp_path)
    assert not (tmp_path / "optimizer_config.json").exists()
    assert not (tmp_path / "screening.json").exists()


def test_an_exception_of_the_chooser_passes_through_before_e4_is_written(tmp_path):
    chooser = _Chooser(RuntimeError("a bug in the chooser"))
    with pytest.raises(RuntimeError, match="a bug in the chooser"):
        dispatch(_port(), SearchRecord(tmp_path), HOOK_SETTINGS, e4_chooser=chooser)
    assert "e4" not in _search_json(tmp_path)
    assert not (tmp_path / "optimizer_config.json").exists()


def test_a_chooser_error_is_a_config_error():
    with pytest.raises(ConfigError, match="not E4's fields"):
        loop._chosen_e4(None)
