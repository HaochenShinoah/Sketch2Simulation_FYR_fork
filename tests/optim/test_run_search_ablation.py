"""The launcher's ``--ablation`` (amendment 240, 240.5; X-S1) on A-S1's stand-in (``Case`` of
``test_run_search.py``: a SYNTHETIC plain base and the fake HYSYS; phase 3's proposals scripted
by ``x_s1_helpers``, so that no model is fitted).

The first test holds the launcher without the switch to what the unchanged code wrote at
``9f6b2e6`` (``tests/optim/fixtures/x_s1_default_search.json``)."""

from __future__ import annotations

import json

import pytest

from sketch2sim.optim.engine import backbone
from sketch2sim.optim.engine.config import ABLATIONS, NO_BACKBONE, NO_INITIAL_DESIGN
from sketch2sim.optim.engine.rows import converged
from sketch2sim.optim.engine.space import SearchSpec, Space
from sketch2sim.optim.evaluator import SEARCH_ORIGINS
from sketch2sim.optim.variables import parse_variables

from . import a_s1_helpers as h
from . import fake_hysys as fake
from . import x_s1_helpers as x
from .fake_hysys import no_real_hysys  # noqa: F401  (the autouse guard)
from .test_run_search import (
    Case,
    StandInEngine,
    StubA4,
    bench_main,
    observer_hook,  # noqa: F401  (the drill's fixture)
    rs,
)


@pytest.fixture(autouse=True)
def bench_costing_registered():
    """As in ``test_run_search.py``: the bench costing registered, the state the suite gives."""
    from sketch2sim.optim import metrics_engine  # noqa: F401  (registers on its first import)


def _json(value):
    return json.loads(json.dumps(value, sort_keys=True))


def _run(case: Case, **changes) -> int:
    return _scripted(case, **changes)[0]


def _scripted(case: Case, **changes):
    """``Case.run`` with phase 3 scripted, and the script (its calls: frame, required)."""
    with x.ScriptedPhase3(x.LAUNCHER_SEARCHED) as script:
        return case.run(**changes), script


def _words(ablation) -> str:
    return "no --ablation" if ablation is None else f"--ablation {ablation}"


def _launcher(case: Case) -> dict:
    return case.manifest()["invocations"][-1]["launcher"]


def _file(case: Case, name: str) -> dict:
    return json.loads((case.search_dir() / name).read_text(encoding="utf-8"))


def _lines(case: Case, start: str) -> list[str]:
    return [line for line in case.output if line.startswith(start)]


def _searched(rows) -> list:
    """The search rows' origins and points, in the ledger's order."""
    return [(row["origin"], _json(row["x"])) for row in rows if row["origin"] in SEARCH_ORIGINS]


def test_without_the_switch_the_launcher_writes_what_the_unchanged_code_wrote(tmp_path):
    """240.5, item 4: with the switch left out, and given as None, the launcher's stand-in run
    ends as at 9f6b2e6, with the same ledger rows in the same order and the same configuration;
    neither the launcher record, the pin, the configuration nor the summary names a switch."""
    default = json.loads(x.FIXTURE.read_text(encoding="utf-8"))["launcher"]
    assert _json(x.run_launcher(tmp_path / "left_out")) == default
    assert _json(x.run_launcher(tmp_path / "none", ablation=None)) == default
    case = Case(tmp_path / "keys", budget=40)
    assert _run(case) == rs.EXIT_DONE, case.output
    assert rs.ABLATION_KEYWORD not in _launcher(case)
    for name in ("launcher_search.json", "optimizer_config.json"):
        assert rs.ABLATION_KEYWORD not in _file(case, name)
    assert rs.ABLATION_KEYWORD not in case.summary()
    assert rs.ABLATION_KEYWORD not in case.line()
    assert not _lines(case, "ablation")


def test_no_backbone_through_the_launcher(tmp_path):
    """C10 end to end: no backbone row, phase 3 to the budget, F1 on the record (exit 0); the
    launcher record, the pin, the configuration and the summary name the switch, and the lines
    give the shortened plan, whose rows the ledger holds."""
    case = Case(tmp_path, budget=40)
    code, script = _scripted(case, ablation=NO_BACKBONE)
    assert code == rs.EXIT_DONE, case.output
    origins = [row["origin"] for row in case.rows()]
    assert "backbone" not in origins and "init" in origins
    assert sum(origin in SEARCH_ORIGINS for origin in origins) == 40
    before = sum(origin in ("base", "screening", "init") for origin in origins)
    assert origins.count("densify") == 40 - before == 30
    assert case.line()["stop_rule"] == "solve_budget" and case.line()["exit"] == 0
    assert _launcher(case)[rs.ABLATION_KEYWORD] == NO_BACKBONE
    assert _file(case, "launcher_search.json")[rs.ABLATION_KEYWORD] == NO_BACKBONE
    assert _file(case, "optimizer_config.json")["ablation"] == NO_BACKBONE
    assert _file(case, "search.json")[rs.BACKBONE_RUNS_KEY] == []
    assert case.summary()[rs.ABLATION_KEYWORD] == NO_BACKBONE
    assert case.line()[rs.ABLATION_KEYWORD] == NO_BACKBONE
    # phase 3's frame and required slacks: those of the rows of phases 0 and 1, by the spec of
    # the run's variables (the stand-in's outlets are required: not an empty tuple)
    spec = SearchSpec.from_variables(
        parse_variables(json.loads(case.variables.read_text(encoding="utf-8")))
    )
    prefix = [row for row in case.rows() if row["origin"] in ("base", "screening", "init")]
    required = backbone.required_slack_ids(prefix, Space(spec))
    frame = _json(backbone.archive_frame(prefix, spec.objectives, required).as_json())
    assert required and script.calls
    assert all(
        call["required"] == list(required) and _json(call["frame"]) == frame
        for call in script.calls
    )
    assert _lines(case, "ablation") == [
        "ablation: --ablation no_backbone: phase 2 (the backbone) is skipped; phase 3 takes "
        "its frame and its required slacks from the rows of phases 0 and 1, and the rest of "
        "the budget",
        "ablation: 10 rows before the last phase of the budget of 40 (the base row, 2 x (2 + "
        "1) Morris rows and 1 x (2 + 1) Sobol rows, for the 2 searched variables); 30 rows "
        "remain for the last phase",
    ]


def test_no_initial_design_through_the_launcher_and_the_rule_does_not_act(tmp_path):
    """C11 end to end with the initial design rule on: no Sobol row, no record of the rule and
    no override (sobol_factor stays the workbook's), eps pairs for the base and Morris rows
    only; the lines say so, and warn that F1's calibration lacks pairs."""
    case = Case(tmp_path, budget=40)
    assert _run(case, ablation=NO_INITIAL_DESIGN, init_rule=True) == rs.EXIT_DONE, case.output
    rows = case.rows()
    origins = [row["origin"] for row in rows]
    assert "init" not in origins and "backbone" in origins
    prefix = [row for row in rows if row["origin"] in ("base", "screening")]
    pairs = [row["verifies"] for row in rows if row["origin"] == "eps_pair"]
    assert pairs == [row["eval_id"] for row in prefix if converged(row)]
    assert len(pairs) < 20  # fewer than F1's usable pairs: the line's warning holds
    assert case.summary()["front"]["verification"] == "insufficient_calibration"
    launcher = _launcher(case)
    assert rs.INIT_RULE_KEY not in launcher and launcher[rs.ABLATION_KEYWORD] == NO_INITIAL_DESIGN
    assert _file(case, "launcher_search.json")[rs.ABLATION_KEYWORD] == NO_INITIAL_DESIGN
    assert case.summary()[rs.ABLATION_KEYWORD] == NO_INITIAL_DESIGN
    assert case.line()[rs.ABLATION_KEYWORD] == NO_INITIAL_DESIGN
    resolved = json.loads(
        (case.runs / "cs4_s1_test" / "settings_resolved.json").read_text(encoding="utf-8")
    )
    assert resolved["optimizer"]["sobol_factor"]["value"] == 1
    assert not _lines(case, "initial design")
    lines = _lines(case, "ablation")
    assert lines[0].startswith(
        "ablation: --ablation no_initial_design: phase 1 (the Sobol design) is skipped and the "
        "launcher's initial design rule does not act"
    )
    assert lines[1] == (
        "ablation: 32 rows before the last phase of the budget of 40 (the base row, 2 x (2 + 1) "
        "Morris rows and 5 full backbone runs of 5 rows, for the 2 searched variables); 8 rows "
        "remain for the last phase"
    )
    assert lines[2] == (
        "ablation: WARNING: the base row and the 6 Morris rows give at most 7 eps pairs, below "
        "the 20 usable pairs of F1's calibration: F1 then ends with insufficient_calibration and "
        "no verified front"
    )
    assert _file(case, "optimizer_config.json")["ablation"] == NO_INITIAL_DESIGN


def test_no_backbone_keeps_the_rule_s_design_but_not_its_backbone_lines(tmp_path):
    """C10 with the rule on (a dry run): the rule acts as without the switch (13 for two
    searched variables), its two lines stand, and the plan's lines take its value; the
    rule's line of the rows before the backbone is left out, as there is no backbone."""
    case = Case(tmp_path, budget=50)
    assert case.run(dry_run=True, init_rule=True, ablation=NO_BACKBONE) == rs.EXIT_DONE
    design = _lines(case, "initial design")
    assert len(design) == 2 and design[0].startswith("initial design: sobol_factor 13 for 2")
    assert not any("rows before the backbone" in line for line in case.output)
    assert _lines(case, "ablation")[1] == (
        "ablation: 46 rows before the last phase of the budget of 50 (the base row, 2 x (2 + 1) "
        "Morris rows and 13 x (2 + 1) Sobol rows, for the 2 searched variables); 4 rows remain "
        "for the last phase"
    )
    assert _launcher(case)[rs.INIT_RULE_KEY]["value"] == 13


@pytest.mark.parametrize(
    "changes, words",
    [
        (
            {"arm": "random", "ablation": NO_BACKBONE},
            "--ablation no_backbone: the switch removes a phase of the engine arm, not of the "
            "random arm",
        ),
        (
            {"arm": "lhs", "ablation": NO_INITIAL_DESIGN},
            "--ablation no_initial_design: the switch removes a phase of the engine arm, not of "
            "the lhs arm",
        ),
        (
            {"ablation": NO_BACKBONE, "try_of_record": True},
            "--ablation no_backbone with --try-of-record: an ablation run is never a run of "
            "record",
        ),
        (
            {"ablation": NO_INITIAL_DESIGN, "crash_drill_after": "init2"},
            "--crash-drill-after init2 with --ablation no_initial_design: the search has no "
            "initial design",
        ),
        (
            {"ablation": "no_screening"},
            "--ablation is one of no_backbone, no_initial_design, not 'no_screening'",
        ),
    ],
)
def test_the_launcher_refuses_at_step_0(tmp_path, changes, words):
    case = Case(tmp_path)
    assert case.run(**changes) == rs.EXIT_SETTINGS
    assert f"refused: {words}" in case.output
    assert not (case.runs / "cs4_s1_test").exists()  # nothing written


def test_an_engine_without_the_keyword_is_refused_at_step_0(tmp_path, monkeypatch):
    monkeypatch.setattr(rs, "engine_search", lambda evaluate, rows, **keywords: None)
    case = Case(tmp_path)
    assert case.run(ablation=NO_BACKBONE) == rs.EXIT_SETTINGS
    assert "refused: --ablation: the engine on this tree takes no ablation" in case.output
    assert not (case.runs / "cs4_s1_test").exists()  # nothing written


@pytest.mark.parametrize("first", (None, *ABLATIONS))
def test_a_search_folder_takes_one_switch_and_a_wrong_one_closes_nothing(tmp_path, first):
    """The pin of the search folder holds its switch (a dry run writes it too): an invocation
    with another switch, or with none, ends at step 5 (exit 4) and is told to give the pinned
    one again; C0 has recorded it, and the folder stays open to its own switch (the reviews of
    8 December: a check of the run folder's earlier records before C0 had closed it for good
    after one wrong start)."""
    case = Case(tmp_path)
    given = {} if first is None else {"ablation": first}
    assert case.run(dry_run=True, **given) == rs.EXIT_DONE, case.output
    for other in (None, *ABLATIONS):
        if other == first:
            continue
        count = len(case.manifest()["invocations"])
        case.output.clear()
        assert case.run(dry_run=True, ablation=other) == rs.EXIT_RUN_FOLDER, case.output
        told = (
            f"refused: this search folder was run with {_words(first)}, not {_words(other)}: "
            "give its switch again (the same command), as the pin "
        )
        assert any(line.startswith(told) for line in case.output), case.output
        assert len(case.manifest()["invocations"]) == count + 1
        case.output.clear()
        assert case.run(dry_run=True, **given) == rs.EXIT_DONE, case.output


@pytest.mark.parametrize("first", (None, *ABLATIONS))
def test_with_the_initial_design_rule_a_run_folder_still_takes_one_switch(tmp_path, first):
    """The command line's setting, the initial design rule on: it raises sobol_factor (13 for
    two searched variables) for a start without the switch or with no_backbone, and
    no_initial_design keeps the workbook's 1, so a no_initial_design start there would have
    another search identity and another search folder, which no pin guards (the workflow
    review of 8 December). It is refused before C0 (exit 4, nothing recorded, one search
    folder); every other start with another switch ends at the pin (exit 4); the first
    command still runs after each."""
    case = Case(tmp_path)
    given = {} if first is None else {"ablation": first}
    assert case.run(dry_run=True, init_rule=True, **given) == rs.EXIT_DONE, case.output
    for other in (None, *ABLATIONS):
        if other == first:
            continue
        count = len(case.manifest()["invocations"])
        case.output.clear()
        code = case.run(dry_run=True, init_rule=True, ablation=other)
        assert code == rs.EXIT_RUN_FOLDER, case.output
        if other == NO_INITIAL_DESIGN:
            told = (
                "refused: this run folder was begun with an initial design (its first record "
                "holds sobol_factor 13, by rule), and --ablation no_initial_design has none: "
                "give the run folder's own command again, or use another run folder"
            )
            assert told in case.output, case.output
            assert len(case.manifest()["invocations"]) == count  # before C0
        else:
            told = f"refused: this search folder was run with {_words(first)}, not {_words(other)}"
            assert any(line.startswith(told) for line in case.output), case.output
            assert len(case.manifest()["invocations"]) == count + 1
        assert len(list((case.runs / "cs4_s1_test" / "search").iterdir())) == 1
        case.output.clear()
        assert case.run(dry_run=True, init_rule=True, **given) == rs.EXIT_DONE, case.output


@pytest.mark.parametrize("ablation", ABLATIONS)
def test_the_same_command_again_keeps_the_stopped_search(tmp_path, ablation):
    """A stopped ablation search, started again with the same switch, is not entered again:
    F1 and the reports run once more on the same rows (exit 0); a start between the two
    without the switch ends at the pin (exit 4) and changes no row."""
    case = Case(tmp_path, budget=40)
    assert _run(case, ablation=ablation) == rs.EXIT_DONE, case.output
    rows = case.rows()
    assert _run(case) == rs.EXIT_RUN_FOLDER, case.output
    assert case.rows() == rows
    assert _run(case, ablation=ablation) == rs.EXIT_DONE, case.output
    assert case.rows() == rows and case.line()["stop_rule"] == "solve_budget"
    assert case.line()[rs.ABLATION_KEYWORD] == ablation


@pytest.mark.parametrize("ablation", ABLATIONS)
def test_a_chain_base_takes_the_switch_through_f1_and_the_chain_report(tmp_path, ablation):
    """The path of the experiments: a base that the chain made, the agents off, the chain's
    copy of F1 and its report, with each switch: exit 0 and the report written (a report that
    failed keeps exit 0 and shows only in ``front.report``)."""
    case = Case(tmp_path, budget=40)
    case.base = h.write_base(tmp_path, "chain_base", stage="spec_loop")
    assert _run(case, ablation=ablation) == rs.EXIT_DONE, case.output
    front = case.summary()["front"]
    assert front["report"] == "chain", front
    assert front["verification"] is not None, front
    folder = case.search_dir()
    for name in ("report.md", "basis_sheet.md", "hv_history.csv", "plots/fronts.html"):
        assert (folder / name).is_file(), name
    origins = {row["origin"] for row in case.rows()}
    assert ("backbone" in origins) is (ablation != NO_BACKBONE)
    assert ("init" in origins) is (ablation != NO_INITIAL_DESIGN)
    assert case.summary()[rs.ABLATION_KEYWORD] == ablation


@pytest.mark.parametrize("ablation, after", ((NO_BACKBONE, 15), (NO_INITIAL_DESIGN, 10)))
def test_a_crash_in_the_phase_left_is_restarted_and_the_search_goes_on(
    tmp_path, observer_hook, ablation, after  # noqa: F811
):
    """HYSYS lost inside the run (the crash drill, after a search row of phase 3 for C10 and
    of the backbone for C11): G1 restarts it, and the search goes on with its switch to the
    budget, with no row of the phase it skips; the run ends 0."""
    case = Case(tmp_path, budget=40)
    a4 = StubA4(marker=case.marker)
    standin = h.StandIn(fake.FakeHysys(post_kill="unavailable"))
    code = _run(
        case, crash_drill_after=after, a4_hooks=a4.hooks(), standin=standin, ablation=ablation
    )
    assert code == rs.EXIT_DONE, case.output
    rows = case.rows()
    crashed = [r for r in rows if any(e.get("event") == "crash" for e in r.get("g1_events") or [])]
    assert len(crashed) == 1 and len(a4.restarts) == 1
    assert crashed[0]["origin"] == ("densify" if ablation == NO_BACKBONE else "backbone")
    assert sum(r["origin"] in SEARCH_ORIGINS for r in rows) == 40
    skipped = "backbone" if ablation == NO_BACKBONE else "init"
    assert skipped not in {r["origin"] for r in rows}
    assert case.summary()[rs.ABLATION_KEYWORD] == ablation


@pytest.mark.parametrize("ablation, left", ((NO_BACKBONE, "densify"), (NO_INITIAL_DESIGN, "backbone")))
def test_the_deadline_in_the_phase_left_and_the_same_command_goes_on(tmp_path, ablation, left):
    """The wall deadline (exit 6, resumable) inside the phase that is left (densify for C10,
    the backbone for C11), then the same command with its switch: nothing paid twice or
    rewritten, no row of the skipped phase, the budget filled, exit 0.

    C11, cut inside its backbone (which replays exactly), gives the search rows of an
    unbroken run. C10 does not claim them: on each entry phase 3 starts its proposal index
    and its trust region afresh and takes the stored rows as data (the plan's A12 (d), the
    same in every arm), so the engine's own proposals after a cut inside phase 3 differ
    from an unbroken run's (the script here would repeat them by its count: no evidence).
    What C10 keeps across the cut, and this test holds: phase 3's frame and required
    slacks, read again from the rows of phases 0 and 1."""
    case = Case(tmp_path / "stopped", budget=40)

    def wall() -> float:  # the deadline passes once 13 search rows stand in the ledger
        try:
            paid = sum(row["origin"] in SEARCH_ORIGINS for row in case.rows())
        except (OSError, ValueError):  # no search folder or ledger yet
            paid = 0
        return 0.0 if paid < 13 else 1.0e6

    code, before = _scripted(case, ablation=ablation, wall=wall, deadline_min=2.0)
    assert code == rs.EXIT_DEADLINE and case.line()["exit"] == 6, case.output
    first = case.rows()
    assert left in {row["origin"] for row in first}
    assert "resumable" in case.manifest()["invocations"][-1]["ended"]
    code, after = _scripted(case, ablation=ablation)  # the same command
    assert code == rs.EXIT_DONE, case.output
    rows = case.rows()
    assert rows[: len(first)] == first  # nothing paid twice, nothing rewritten
    assert sum(row["origin"] in SEARCH_ORIGINS for row in rows) == 40
    skipped = "backbone" if ablation == NO_BACKBONE else "init"
    assert skipped not in {row["origin"] for row in rows}
    assert case.line()[rs.ABLATION_KEYWORD] == ablation
    assert case.manifest()["invocations"][-1]["ended"].startswith("done:")
    if ablation == NO_BACKBONE:
        calls = before.calls + after.calls
        assert before.calls and after.calls
        assert len({json.dumps(call["frame"], sort_keys=True) for call in calls}) == 1
        assert len({tuple(call["required"]) for call in calls}) == 1
    else:
        unbroken = Case(tmp_path / "unbroken", budget=40)
        assert _run(unbroken, ablation=ablation) == rs.EXIT_DONE, unbroken.output
        assert _searched(rows) == _searched(unbroken.rows())


def test_the_plan_lines_over_the_variables_that_a2_may_keep():
    """``ablation_lines`` alone: eight searched variables (C10's range over the six to eight
    that A2 may keep), ten (the words for more), the warnings at and below the rows before
    the frozen boundary, and C11's two warnings on the pairs of F1's calibration."""
    lines = rs.ablation_lines
    c10 = dict(searched=8, factor=2, morris_r=2, evals_per_run=6)
    assert lines(NO_BACKBONE, budget=200, **c10)[1:] == [
        "ablation: 33 to 37 rows before the last phase of the budget of 200 (the base row, 2 x "
        "(8 + 1) Morris rows and 2 x (6 + 1) to 2 x (8 + 1) Sobol rows, for the 6 to 8 "
        "variables that A2 may keep); 163 to 167 rows remain for the last phase"
    ]
    ten = lines(NO_BACKBONE, budget=30, searched=10, factor=1, morris_r=1, evals_per_run=5)
    assert ten[1].endswith(
        "for the 6 to 8 variables that A2 may keep (more if it keeps under-sampled ones)); 9 "
        "to 11 rows remain for the last phase"
    ) and len(ten) == 2
    assert lines(NO_BACKBONE, budget=35, **c10)[2:] == [
        "ablation: WARNING: the budget of 35 is below the rows before the frozen boundary if "
        "A2 keeps 8 or more variables: the search ends before it, with no eps pair and no front"
    ]
    assert lines(NO_BACKBONE, budget=37, **c10)[2:] == [  # at the boundary: its eps pairs
        "ablation: WARNING: no row may remain for the last phase if A2 keeps 8 or more "
        "variables: item 7 of record_check (the search and the front) then finds no rows in "
        "the phase densify"
    ]
    c11 = dict(searched=8, factor=2, evals_per_run=6)
    few = lines(NO_INITIAL_DESIGN, budget=100, morris_r=2, **c11)
    assert few[1] == (
        "ablation: 49 rows before the last phase of the budget of 100 (the base row, 2 x (8 + "
        "1) Morris rows and 5 full backbone runs of 6 rows, for the 8 searched variables); 51 "
        "rows remain for the last phase"
    )
    assert few[2:] == [
        "ablation: WARNING: the base row and the 18 Morris rows give at most 19 eps pairs, "
        "below the 20 usable pairs of F1's calibration: F1 then ends with "
        "insufficient_calibration and no verified front"
    ]
    assert lines(NO_INITIAL_DESIGN, budget=100, morris_r=4, **c11)[2:] == [
        "ablation: WARNING: the base row and the 36 Morris rows give at most 37 eps pairs (one "
        "for each distinct converged row; 9 distinct rows are sure), fewer than the 42 pair "
        "subjects that the initial design rule asks for so that F1 keeps its 20 usable pairs "
        "(amendment 152): F1 may end with insufficient_calibration and no verified front"
    ]
    assert len(lines(NO_INITIAL_DESIGN, budget=100, morris_r=5, **c11)) == 2
    assert lines(NO_INITIAL_DESIGN, budget=37, morris_r=4, **c11)[2] == (
        "ablation: WARNING: no row may remain for the last phase: item 7 of record_check (the "
        "search and the front) then finds no rows in the phase densify"
    )
    assert lines(NO_INITIAL_DESIGN, budget=36, morris_r=4, **c11)[2] == (
        "ablation: WARNING: the budget of 36 is below the rows before the frozen boundary: the "
        "search ends before it, with no eps pair and no front"
    )


def test_the_command_line_takes_the_switch_once(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(rs, "_default_engine", lambda *args, **kwargs: StandInEngine())
    case = Case(tmp_path)
    argv = [
        "--base", str(case.base), "--variables", str(case.variables),
        "--workbook", str(case.workbook), "--run-folder", str(case.runs / "cli"),
        "--arm", "engine", "--seed", "1", "--deadline-min", "5", "--dry-run",
        "--marker", str(case.marker), "--fork-root", str(tmp_path),
        "--protected", str(case.protected[0]), "--protected", str(case.protected[1]),
    ]  # fmt: skip
    twice = [*argv, "--ablation", NO_BACKBONE, "--ablation", NO_INITIAL_DESIGN]
    assert bench_main(twice) == rs.EXIT_SETTINGS
    assert (
        "refused: --ablation is given once per run, not no_backbone, no_initial_design"
        in capsys.readouterr().out
    )
    same = [*argv, "--ablation", NO_BACKBONE, "--ablation", NO_BACKBONE]
    assert bench_main(same) == rs.EXIT_SETTINGS
    assert "refused: --ablation is given once per run" in capsys.readouterr().out
    assert not (case.runs / "cli").exists()
    with pytest.raises(SystemExit) as refused:
        bench_main([*argv, "--ablation", "no_screening"])
    assert refused.value.code == 2 and "--ablation" in capsys.readouterr().err
    assert bench_main([*argv, "--ablation", NO_BACKBONE]) == rs.EXIT_DONE
    out = capsys.readouterr().out
    assert "ablation: --ablation no_backbone: phase 2 (the backbone) is skipped" in out
    assert _launcher_of(case, "cli")[rs.ABLATION_KEYWORD] == NO_BACKBONE


def _launcher_of(case: Case, name: str) -> dict:
    return case.manifest(name)["invocations"][-1]["launcher"]
