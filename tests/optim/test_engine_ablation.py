"""The engine's ablation switch (amendment 240, 240.5; X-S1): ``no_backbone`` (C10) and
``no_initial_design`` (C11), on X-S1's SYNTHETIC two-variable stand-in (``x_s1_helpers``:
the harness's stand-in E1, COBYQA as the engine runs it, phase 3's proposals scripted).

The first test holds the engine without the switch to what the unchanged code wrote at
``9f6b2e6``: the same rows in the same order, the same three files and the same phase-3 calls
(``tests/optim/fixtures/x_s1_default_search.json``, written there by ``x_s1_helpers``)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from sketch2sim.optim.engine import backbone, loop
from sketch2sim.optim.engine.config import (
    ABLATIONS,
    NO_BACKBONE,
    NO_INITIAL_DESIGN,
    AblatedConfig,
    ConfigError,
    E4Fields,
    OptimizerConfig,
    OptimizerSettings,
    build_config,
    check_ablation,
)
from sketch2sim.optim.engine.harness.standin import StandInEvaluator
from sketch2sim.optim.engine.record import SearchRecord
from sketch2sim.optim.engine.reference import search_reference
from sketch2sim.optim.engine.rows import converged
from sketch2sim.optim.engine.space import Space
from sketch2sim.optim.evaluator import REFERENCE_ORIGINS, SEARCH_ORIGINS

from . import x_s1_helpers as x
from .fake_hysys import no_real_hysys  # noqa: F401  (the autouse guard)
from .test_engine_four_phase import dispatch, settings_for

PHASES_0_AND_1 = ("base", "screening", "init", "eps_pair")


def _json(value):
    return json.loads(json.dumps(value, sort_keys=True))


def _default():
    return json.loads(x.FIXTURE.read_text(encoding="utf-8"))["engine"]


def _read(folder: Path, name: str):
    return json.loads((folder / name).read_text(encoding="utf-8"))


def _bytes(folder: Path) -> dict[str, bytes]:
    return {p.name: p.read_bytes() for p in folder.iterdir() if p.is_file()}


def _search(folder: Path, **engine_keywords):
    """One seeded search into ``folder`` as ``x_s1_helpers.run_engine`` runs it, with what
    that helper leaves out: the engine's result (its events), the port (its rows, for an
    entry again) and the scripted phase 3 (its calls)."""
    folder.mkdir(parents=True)
    port = StandInEvaluator(x.TwoVariables(), solve_budget=x.SETTINGS.solve_budget)
    with x.ScriptedPhase3(("x", "y")) as script:
        result = dispatch(port, SearchRecord(folder), x.SETTINGS, **engine_keywords)
    return result, port, script


def _again(folder: Path, port, settings=x.SETTINGS, *, calls=0, **engine_keywords):
    """The same search entered again over its stored record and the same port; ``calls``:
    the phase-3 calls made before, so that the scripted proposals go on from there."""
    return _again_scripted(folder, port, settings, calls=calls, **engine_keywords)[0]


def _again_scripted(folder: Path, port, settings=x.SETTINGS, *, calls=0, **engine_keywords):
    """:func:`_again`, with the phase-3 calls of this entry."""
    script = x.ScriptedPhase3(("x", "y"))
    script.calls.extend({} for _ in range(calls))
    with script:
        result = dispatch(port, SearchRecord(folder), settings, **engine_keywords)
    return result, script.calls[calls:]


def _search_rows(rows) -> list:
    """The search rows (no check row: an eps pair or a drift check) by what they solved."""
    return [
        (row["origin"], row["x"], row["gate"], row["metrics"])
        for row in rows
        if row["origin"] in SEARCH_ORIGINS
    ]


@pytest.fixture
def stand_in_screening(monkeypatch):
    """F1's replay builds its search with the engine's default screening metrics, and the
    stand-in's dispatch screens on its own (``settings_for``'s ``screening_metric_ids``):
    here the replay's default is the stand-in's, so that its Morris report is read back."""
    port = StandInEvaluator(x.TwoVariables(), solve_budget=x.SETTINGS.solve_budget)
    metrics = settings_for(port, x.SETTINGS)["screening_metric_ids"]
    monkeypatch.setitem(loop.Search.__init__.__kwdefaults__, "screening_metric_ids", metrics)


def _history(folder: Path, port):
    """F1's read-only replay of the record, as F1 calls it (no switch given)."""
    args = settings_for(port, x.SETTINGS)
    return loop.inspect_search_history(
        SearchRecord(folder),
        args["spec"],
        x.SETTINGS,
        base_case_id=args["base_case_id"],
        search_identity=args["search_identity"],
        settings_sha256=args["settings_sha256"],
    )


def test_without_the_switch_the_engine_writes_what_the_unchanged_code_wrote(tmp_path):
    """240.5, item 4: with the switch left out, and given as None, the stand-in search writes
    the rows, files and phase-3 calls that the code of 9f6b2e6 wrote, in the same order."""
    default = _default()
    assert _json(x.run_engine(tmp_path / "left_out")) == default
    assert _json(x.run_engine(tmp_path / "none", ablation=None)) == default
    origins = [row["origin"] for row in default["rows"]]
    assert "backbone" in origins and "init" in origins  # the fixture holds every phase


def test_no_backbone_densifies_on_the_frame_of_phases_0_and_1(tmp_path):
    """C10: phases 0 and 1 and their eps pairs are the default's, row for row; no backbone
    row and no backbone event follow; phase 3 takes every remaining row of the budget, on the
    frame and the required slacks of the base, Morris and Sobol rows."""
    folder = tmp_path / "c10"
    result, port, script = _search(folder, ablation=NO_BACKBONE)
    default = _default()
    rows = [{k: v for k, v in row.items() if k != "acq_s"} for row in port.rows]
    origins = [row["origin"] for row in rows]
    head = next(i for i, r in enumerate(default["rows"]) if r["origin"] not in PHASES_0_AND_1)
    assert _json(rows[:head]) == default["rows"][:head]
    assert set(origins[head:]) == {"densify", "drift_check"}
    assert sum(origin in SEARCH_ORIGINS for origin in origins) == x.SETTINGS.solve_budget
    assert result.stop_rule == loop.STOP_BUDGET and result.backbone is None
    assert not any(
        "backbone" in event or "backbone_run" in event for event in result.events
    )
    prefix = [row for row in port.rows if row["origin"] in REFERENCE_ORIGINS]
    required = backbone.required_slack_ids(prefix, Space(port.spec))
    frame = _json(backbone.archive_frame(prefix, port.spec.objectives, required).as_json())
    assert required == () and _json(result.densify_frame.as_json()) == frame
    assert script.calls and all(
        _json(call["frame"]) == frame and call["required"] == [] for call in script.calls
    )
    config = _read(folder, "optimizer_config.json")
    assert config.pop("ablation") == NO_BACKBONE
    assert config == default["files"]["optimizer_config.json"]  # the phases stay listed
    search = _read(folder, "search.json")
    stored = default["files"]["search.json"]
    assert (search["reference_point"], search["frame"]) == (
        stored["reference_point"],
        stored["frame"],
    )


def test_no_initial_design_freezes_the_boundary_after_phase_0(tmp_path):
    """C11: no Sobol row; the reference point and the frame come from the base and Morris rows,
    which alone get eps pairs; the backbone keeps its own rule for its starts, so its first run
    starts from the base row (a screening row is never a start)."""
    folder = tmp_path / "c11"
    result, port, _ = _search(folder, ablation=NO_INITIAL_DESIGN)
    rows = port.rows
    origins = [row["origin"] for row in rows]
    assert "init" not in origins and "backbone" in origins and "densify" in origins
    prefix = [row for row in rows if row["origin"] in ("base", "screening")]
    assert origins[: len(prefix)] == ["base"] + ["screening"] * (len(prefix) - 1)
    pairs = [row for row in rows if row["origin"] == "eps_pair"]
    assert [row["verifies"] for row in pairs] == [
        row["eval_id"] for row in prefix if converged(row)
    ]
    point, frame = search_reference(
        prefix, port.base_case_id, port.spec.objectives, required_slacks=()
    )
    search = _read(folder, "search.json")
    assert search["reference_point"] == _json(point.as_json())
    assert search["frame"] == _json(frame.as_json())
    first = next(event for event in result.events if event.get("backbone_run") == 1)
    assert first["selected_start_eval_id"] == rows[0]["eval_id"]
    assert rows[0]["origin"] == "base"
    config = _read(folder, "optimizer_config.json")
    assert config.pop("ablation") == NO_INITIAL_DESIGN
    assert config == _default()["files"]["optimizer_config.json"]


@pytest.mark.parametrize("ablation", (None, *ABLATIONS))
def test_f1s_replay_reads_the_switch_from_the_record(tmp_path, stand_in_screening, ablation):
    """``inspect_search_history`` (F1's replay, called without a switch) takes the one the
    configuration names; its subjects are the base and Morris rows, with the Sobol rows unless
    the initial design was skipped (None: the search without the switch, as before)."""
    folder = tmp_path / str(ablation)
    result, port, _ = _search(folder, ablation=ablation)
    history = _history(folder, port)
    origins = ("base", "screening") + (() if ablation == NO_INITIAL_DESIGN else ("init",))
    assert history.stop_rule == result.stop_rule == loop.STOP_BUDGET
    assert history.phase1_complete and history.incomplete_objectives == ()
    assert history.phase1_subject_ids == tuple(
        sorted(row["eval_id"] for row in port.rows if row["origin"] in origins)
    )


@pytest.mark.parametrize("ablation", ABLATIONS)
def test_a_stopped_search_is_entered_again_only_with_its_own_switch(tmp_path, ablation):
    """The stored configuration names the switch: the same switch returns the stored stop
    without an evaluation; none, or the other, is refused before anything is written."""
    folder = tmp_path / ablation
    result, port, _ = _search(folder, ablation=ablation)
    rows = list(port.rows)
    again = _again(folder, port, ablation=ablation)
    assert (again.stop_rule, again.entered) == (result.stop_rule, False)
    assert port.rows == rows
    before = _bytes(folder)
    other = next(value for value in ABLATIONS if value != ablation)
    for given in ({}, {"ablation": None}, {"ablation": other}):
        with pytest.raises(ConfigError, match="disagrees on the ablation switch"):
            _again(folder, port, **given)
    assert _bytes(folder) == before and port.rows == rows


def test_a_search_without_the_switch_is_never_entered_with_one(tmp_path):
    folder = tmp_path / "default"
    _, port, _ = _search(folder)
    before = _bytes(folder)
    for ablation in ABLATIONS:
        with pytest.raises(
            ConfigError, match=rf"ablation switch \(stored none, given {ablation}\)"
        ):
            _again(folder, port, ablation=ablation)
    assert _bytes(folder) == before


def test_an_unfinished_no_backbone_search_goes_on_without_a_backbone(tmp_path):
    """A C10 search stopped by a smaller budget is entered again with a larger one: with its
    switch it goes on in phase 3 to the new budget and still runs no backbone; without its
    switch it is refused, and nothing is evaluated."""
    folder = tmp_path / "c10"
    small = OptimizerSettings(20, 2, 2, 1.0, 30, 5, backbone_evals_per_run=6)
    folder.mkdir()
    port = StandInEvaluator(x.TwoVariables(), solve_budget=small.solve_budget)
    with x.ScriptedPhase3(("x", "y")) as script:
        first = dispatch(port, SearchRecord(folder), small, ablation=NO_BACKBONE)
    assert first.stop_rule == loop.STOP_BUDGET
    paid = sum(row["origin"] in SEARCH_ORIGINS for row in port.rows)
    assert paid == small.solve_budget
    rows = list(port.rows)
    with pytest.raises(ConfigError, match="disagrees on the ablation switch"):
        _again(folder, port)
    assert port.rows == rows
    again, calls = _again_scripted(folder, port, calls=len(script.calls), ablation=NO_BACKBONE)
    assert again.entered and again.stop_rule == loop.STOP_BUDGET
    origins = [row["origin"] for row in port.rows]
    assert "backbone" not in origins
    assert sum(origin in SEARCH_ORIGINS for origin in origins) == x.SETTINGS.solve_budget
    assert port.rows[: len(rows)] == rows
    # the second leg densifies on the same frame of phases 0 and 1 as the first
    assert _json(again.densify_frame.as_json()) == _json(first.densify_frame.as_json())
    assert calls and all(
        _json(call["frame"]) == _json(script.calls[0]["frame"]) for call in calls
    )


def test_an_unfinished_no_initial_design_search_goes_on_without_an_initial_design(tmp_path):
    """A C11 search stopped by a smaller budget inside its backbone is entered again with a
    larger one: with its switch it replays the boundary of phase 0 and the backbone over a
    prefix with no Sobol row, and goes on to the new budget with no Sobol row; its rows begin
    with the first leg's, and its search rows are those of an unbroken C11 search. Without its
    switch it is refused, and nothing is evaluated."""
    folder = tmp_path / "c11"
    small = OptimizerSettings(20, 2, 2, 1.0, 30, 5, backbone_evals_per_run=6)
    folder.mkdir()
    port = StandInEvaluator(x.TwoVariables(), solve_budget=small.solve_budget)
    with x.ScriptedPhase3(("x", "y")):
        first = dispatch(port, SearchRecord(folder), small, ablation=NO_INITIAL_DESIGN)
    assert first.stop_rule == loop.STOP_BUDGET
    origins = [row["origin"] for row in port.rows]
    assert "backbone" in origins and "densify" not in origins and "init" not in origins
    rows = list(port.rows)
    with pytest.raises(ConfigError, match="disagrees on the ablation switch"):
        _again(folder, port)
    assert port.rows == rows
    again = _again(folder, port, ablation=NO_INITIAL_DESIGN)
    assert again.entered and again.stop_rule == loop.STOP_BUDGET
    assert port.rows[: len(rows)] == rows
    assert "init" not in {row["origin"] for row in port.rows}
    _, unbroken, _ = _search(tmp_path / "unbroken", ablation=NO_INITIAL_DESIGN)
    assert _json(_search_rows(port.rows)) == _json(_search_rows(unbroken.rows))


@pytest.mark.parametrize(
    "ablation, origin", ((NO_BACKBONE, "densify"), (NO_INITIAL_DESIGN, "backbone"))
)
def test_an_interrupted_search_goes_on_with_its_switch_only(tmp_path, ablation, origin):
    """A search cut by an error at the third request of the phase after the frozen boundary
    (phase 3 for C10, the backbone for C11; no stop recorded, as at a lost HYSYS) is refused
    without its switch, nothing evaluated, and goes on with it to the budget, with no row of
    the phase it skips; C10's phase 3 keeps the frame of phases 0 and 1 across the break, and
    C11's search rows are those of an unbroken C11 search."""
    folder = tmp_path / ablation
    folder.mkdir()
    port = StandInEvaluator(x.TwoVariables(), solve_budget=x.SETTINGS.solve_budget)
    seen = []

    def interrupted(request):
        if request.origin == origin:
            seen.append(request)
            if len(seen) == 3:
                raise RuntimeError("the simulator was lost in the middle of the run")
        return port.evaluate(request)

    with x.ScriptedPhase3(("x", "y")) as script:
        with pytest.raises(RuntimeError, match="the simulator was lost"):
            dispatch(port, SearchRecord(folder), x.SETTINGS, evaluate=interrupted, ablation=ablation)
    assert _read(folder, "search.json")["stop_rule"] is None
    rows = list(port.rows)
    for given in ({}, {"ablation": next(v for v in ABLATIONS if v != ablation)}):
        with pytest.raises(ConfigError, match="disagrees on the ablation switch"):
            _again(folder, port, **given)
    assert port.rows == rows
    again, calls = _again_scripted(folder, port, calls=len(script.calls), ablation=ablation)
    assert again.entered and again.stop_rule == loop.STOP_BUDGET
    assert port.rows[: len(rows)] == rows
    origins = [row["origin"] for row in port.rows]
    assert sum(o in SEARCH_ORIGINS for o in origins) == x.SETTINGS.solve_budget
    skipped = "backbone" if ablation == NO_BACKBONE else "init"
    assert skipped not in origins
    if ablation == NO_BACKBONE:
        assert script.calls and calls and all(
            _json(call["frame"]) == _json(script.calls[0]["frame"]) for call in calls
        )
    else:
        _, unbroken, _ = _search(tmp_path / "unbroken", ablation=NO_INITIAL_DESIGN)
        assert _json(_search_rows(port.rows)) == _json(_search_rows(unbroken.rows))


@pytest.mark.parametrize("stored", ("no_screening", None))
def test_a_stored_switch_of_no_known_value_is_no_four_phase_configuration(
    tmp_path, stand_in_screening, stored
):
    """A stored switch that is no known value, or null (never written: a switch is written
    only where one is set), is no valid configuration, for a resume and for F1's replay."""
    folder = tmp_path / "c10"
    _, port, _ = _search(folder, ablation=NO_BACKBONE)
    config = _read(folder, "optimizer_config.json")
    (folder / "optimizer_config.json").write_text(
        json.dumps({**config, "ablation": stored}), encoding="utf-8"
    )
    before = _bytes(folder)
    for given in ({"ablation": NO_BACKBONE}, {}):
        with pytest.raises(ConfigError, match="not a valid four-phase configuration"):
            _again(folder, port, **given)
    with pytest.raises(ConfigError, match="not a valid four-phase configuration"):
        _history(folder, port)
    assert _bytes(folder) == before


def test_the_engine_refuses_a_switch_of_no_known_value_before_any_evaluation(tmp_path):
    port = StandInEvaluator(x.TwoVariables(), solve_budget=x.SETTINGS.solve_budget)
    for wrong in ("no_screening", "", "NO_BACKBONE", True, ["no_backbone"]):
        with pytest.raises(ConfigError, match="the ablation switch must be one of"):
            dispatch(port, SearchRecord(tmp_path), x.SETTINGS, ablation=wrong)
    assert port.rows == [] and list(tmp_path.iterdir()) == []


def test_build_config_writes_the_switch_only_where_one_is_set():
    """Without the switch: ``OptimizerConfig`` as before, no ``ablation`` key and the class's
    fields unchanged; with it: ``AblatedConfig``, the same fields and ``ablation``."""
    args = (x.SETTINGS, E4Fields(("x", "y"), {}), x.IDS, (), "a" * 64)
    plain = build_config(*args)
    assert type(plain) is OptimizerConfig and plain == build_config(*args, ablation=None)
    data = plain.model_dump(mode="json")
    assert "ablation" not in data and set(data) == set(OptimizerConfig.model_fields)
    for ablation in ABLATIONS:
        ablated = build_config(*args, ablation=ablation)
        dump = ablated.model_dump(mode="json")
        assert type(ablated) is AblatedConfig and dump.pop("ablation") == ablation
        assert dump == data
        assert AblatedConfig.model_validate_json(ablated.model_dump_json()) == ablated
    assert check_ablation(None) is None
    assert [check_ablation(value) for value in ABLATIONS] == list(ABLATIONS)
    with pytest.raises(ConfigError, match="the ablation switch must be one of"):
        build_config(*args, ablation="no_screening")
