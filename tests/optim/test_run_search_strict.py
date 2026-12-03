"""The bench module of a search with the strict engine (``tools/bench/run_search_strict.py``;
amendment 19, 19.3, D3), and its refusal of the full-study run name, which moved here from
``plain_base.py`` with its tests (amendment 28, 28.2, item 1). Stand-ins only: no HYSYS, no
search."""

from __future__ import annotations

import importlib
import types

from sketch2sim.optim import metrics_engine
from sketch2sim.optim import plain_base as pb

from . import a_s1_helpers as h

rs = h.launcher()  # the whole file skips where the tree has no A-S2's cost_engine.py
strict = importlib.import_module("tools.bench.run_search_strict")

FULL_STUDY = "cs4_full_study"
"""The run name on which ``metrics_engine.full_study_selected`` takes the full-study engine."""
REST = ["--workbook", "search.xlsx", "--arm", "engine", "--seed", "1", "--deadline-min", "60"]
"""The launcher's other required arguments (the launcher is a stand-in here and reads none)."""


def stand_in_launcher(monkeypatch) -> list:
    """The launcher's two entries as recorders that return 0; the calls they got."""
    calls: list = []
    monkeypatch.setattr(rs, "run", lambda **kwargs: calls.append(("run", kwargs)) or 0)
    monkeypatch.setattr(rs, "main", lambda argv=None, **kwargs: calls.append(("main", argv)) or 0)
    return calls


def full_study_bases(tmp_path) -> dict:
    """Three stand-in plain bases, each written under a neutral name and then given the
    full-study name in one of its three places (the folder's name, the index's
    ``case_name``, the D0 record's ``run_name``), by the reason the bench module gives."""
    named = h.write_base(tmp_path, "named").rename(tmp_path / FULL_STUDY)
    case_name = h.write_base(tmp_path, "case_name")
    h.rewrite(case_name, pb.INDEX, {**h.read(case_name, pb.INDEX), "case_name": FULL_STUDY})
    run_name = h.write_base(tmp_path, "run_name")
    d0 = {**h.read(run_name, pb.FILES["d0_record"]), "run_name": FULL_STUDY}
    h.rewrite(run_name, pb.FILES["d0_record"], d0)
    return {
        f"plain base: the folder is named {FULL_STUDY!r}": named,
        f"plain base: {pb.INDEX}: case_name is {FULL_STUDY!r}": case_name,
        f"plain base: {pb.FILES['d0_record']}: run_name is {FULL_STUDY!r}": run_name,
    }


def test_the_bench_module_gives_the_launcher_its_engine_and_names_itself(tmp_path, monkeypatch):
    # and F1 and F2 of a bench base (amendment 28, 28.2, item 2 (iii)): failing first, the
    # bench module handed the launcher's command nothing for them
    from sketch2sim.optim import pareto_run

    seen = {}
    monkeypatch.setattr(
        rs,
        "main",
        lambda argv=None, *, make_engine=None, finish_bench=None, prog=None: seen.update(
            argv=argv, make=make_engine, finish=finish_bench, prog=prog
        ) or 0,
    )
    argv = ["--base", str(tmp_path / "base"), "--run-folder", str(tmp_path / "runs" / "cs4_s1_e1"), *REST]
    finish = pareto_run.finish_nominal_search
    assert strict.main(argv) == 0  # the screening engine by default
    assert seen == {"argv": argv, "make": None, "finish": finish, "prog": strict.PROG + " --bench-engine screening"}
    assert strict.main(["--bench-engine", "strict", *argv]) == 0
    assert seen == {"argv": argv, "make": strict.strict_engine, "finish": finish, "prog": strict.PROG + " --bench-engine strict"}


def test_the_bench_module_hands_the_launcher_f1_and_f2_of_a_bench_base(tmp_path, monkeypatch):
    """Amendment 28, 28.2, item 2 (iii): the launcher imports neither module of F2's bench
    report, and the bench module's ``run`` hands it ``pareto_run.finish_nominal_search``, F1
    and F2 with the bench report (its command does the same: the test above); a caller's own
    ``finish_bench`` is kept. Failing first: the bench module handed over nothing."""
    from sketch2sim.optim import pareto_run

    calls = stand_in_launcher(monkeypatch)
    base, folder = h.write_base(tmp_path, "plain"), tmp_path / "runs" / "cs4_s1_e1"
    assert strict.run(base=base, run_folder=folder, arm="engine", seed=1) == 0
    assert strict.run(base=base, run_folder=folder, arm="engine", seed=1, finish_bench=print) == 0
    assert [(entry, kwargs.get("finish_bench")) for entry, kwargs in calls] == [
        ("run", pareto_run.finish_nominal_search), ("run", print),
    ]


def test_the_bench_module_registers_the_bench_costing():
    from sketch2sim.optim import metrics

    assert metrics.registered_costing() is not None  # loaded with the bench's engine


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


def test_the_full_study_name_lives_here_and_switches_the_engine():
    """The name moved here from ``plain_base`` (amendment 28, 28.2, item 1): it is the run
    name on which E2 takes its full-study engine, and the plain base module holds it no
    more."""
    assert strict.FULL_STUDY_NAME == FULL_STUDY
    assert metrics_engine.full_study_selected({"run": {"run_name": {"value": FULL_STUDY}}})
    assert not metrics_engine.full_study_selected({"run": {"run_name": {"value": "cs4_s1_e1"}}})
    assert not hasattr(pb, "FULL_STUDY_NAME") and not hasattr(pb, "check_run_name")


def test_a_bench_run_refuses_the_full_study_name_in_its_four_places(tmp_path, monkeypatch):
    """``run``: the run folder's name is refused with exit 4 and the base's three places
    with exit 7, the launcher's codes for a refused run folder and a refused base, and the
    launcher is not called. Neutral names, and a base whose files cannot be read (left to
    the launcher's own check of the base), go on to the launcher."""
    calls = stand_in_launcher(monkeypatch)
    plain = h.write_base(tmp_path, "plain")
    out: list[str] = []

    def bench_run(base, name="cs4_s1_e1"):
        return strict.run(base=base, run_folder=tmp_path / "runs" / name, arm="engine", seed=1, echo=out.append)

    assert bench_run(plain, FULL_STUDY) == rs.EXIT_RUN_FOLDER
    assert out == [
        f"refused: the run folder's name is {FULL_STUDY!r}, which switches the metrics engine "
        "to the full-study engine (metrics_engine.full_study_selected): choose another name"
    ]
    for reason, base in full_study_bases(tmp_path).items():
        assert bench_run(base) == rs.EXIT_BASE
        assert out[-1] == f"refused: {reason}"
    assert calls == [] and len(out) == 4
    unreadable = tmp_path / "unreadable"
    unreadable.mkdir()
    (unreadable / pb.INDEX).write_text("{", encoding="utf-8")
    (unreadable / pb.FILES["d0_record"]).write_text("[]", encoding="utf-8")
    for base in (plain, unreadable, tmp_path / "no_such_base"):
        assert bench_run(base) == 0
    assert [entry for entry, _ in calls] == ["run"] * 3 and len(out) == 4
    assert calls[0][1]["base"] == plain and calls[0][1]["run_folder"] == tmp_path / "runs" / "cs4_s1_e1"


def test_the_bench_command_refuses_the_full_study_name_before_the_launcher(tmp_path, monkeypatch, capsys):
    """``main``: the same four refusals, from the command line as the launcher reads it,
    with either engine, before the launcher's ``main`` is called."""
    calls = stand_in_launcher(monkeypatch)
    plain = h.write_base(tmp_path, "plain")

    def command(base, name="cs4_s1_e1", *, engine="screening"):
        return strict.main(
            ["--bench-engine", engine, "--base", str(base), "--run-folder", str(tmp_path / "runs" / name), *REST]
        )

    assert command(plain, FULL_STUDY) == rs.EXIT_RUN_FOLDER
    reasons = full_study_bases(tmp_path)
    for base in reasons.values():
        assert command(base, engine="strict") == rs.EXIT_BASE
    assert calls == []
    printed = capsys.readouterr().out.splitlines()
    assert printed[0].startswith(f"refused: the run folder's name is {FULL_STUDY!r}")
    assert printed[1:] == [f"refused: {reason}" for reason in reasons]
    assert command(plain) == 0 and [entry for entry, _ in calls] == ["main"]
