"""The search launcher on the stand-in (sprint brief A-S1, steps 4 and 5; milestone 1).

Every run here goes through ``run_search.run`` (or its CLI) on the fake backend
(``tests/optim/fake_hysys.py``) with the plain base folder of ``a_s1_helpers``: the base
row, E1, the four-phase engine or a baseline arm, the stop rule, F1/F2, the paper ledger
and the hypervolume curve. No HYSYS starts: the autouse guard refuses one.

Two stand-ins live in this file only, as the brief asks: ``StandInEngine`` (E2 with its
version set and three SYNTHETIC objectives from the fake's duties) and ``FrameStub``
(the signatures of A-S2's ``hv_frame``, which is not on this branch yet).
"""

from __future__ import annotations

import ast
import dataclasses
import functools
import hashlib
import inspect
import itertools
import json
import math
import sys
import types
from pathlib import Path

import pytest

from sketch2sim.optim import gate, monitor, paper_log
from sketch2sim.optim import plain_base as pb
from sketch2sim.optim.engine.hypervolume import hypervolume
from sketch2sim.optim.evaluator import SEARCH_ORIGINS, EvaluatorStop, Ledger

from . import a_s1_helpers as h
from . import fake_hysys as fake
from .fake_hysys import no_real_hysys  # noqa: F401  (the autouse guard)

rs = h.launcher()  # the whole file skips where the tree has no A-S2's cost_engine.py (D3)


@pytest.fixture(autouse=True)
def bench_costing_registered():
    """Each test of this process starts with the bench costing registered, the state that the
    whole suite gives it (its collection imports `metrics_engine` through other files) and the
    order that `tools/bench/run_search_strict.py` keeps before the launcher runs. E1's search
    label comes from the costing registered in the process (amendment 19, 19.3, D2), and F2's
    report imports `scenario_run`, which imports `metrics_engine` and registers it. Without
    this, the first engine run of a process that ran this file alone took its label before the
    registration and F2's check after it, and ended with exit 9 (A-S1's test window of 3 Dec,
    night build 6). A fixture, not an import: `a_s1_fresh_run.py` imports `Case` from this file
    in a fresh interpreter, whose tests need the launcher's own state at the start."""
    from sketch2sim.optim import metrics_engine  # noqa: F401  (registers on its first import)

OBJECTIVES = ("capex_MUSD", "opex_MUSD_y", "co2e_kg_t")
HELD = ("purge", "H2_to_tol_fresh", "T101_rec", "T101_P", "R101_V1", "R101_V2")
"""Held at initial in most runs (empty opposed_by): the search moves H101_Tout and
E102_Tout, so a small budget reaches every phase it can."""


# -- the two stand-ins of this file ---------------------------------------------------------


class StandInEngine:
    """E2's stand-in: SYNTHETIC objectives from the two duties and the bed volumes."""

    version = "a-s1-standin-engine-1"
    configuration_sha256 = None

    def __init__(self, missing=None, unsized=lambda call: False, energy_scale=lambda call: 1.0):
        self.missing_by_objective = dict(missing or {})
        self.calls = 0
        self.unsized = unsized  # which calls cannot be costed (SYNTHETIC)
        self.energy_scale = energy_scale  # each call's factor on energy_GJ_t (SYNTHETIC)

    def read_plan(self):
        return tuple(
            {
                "group": "duties_kW",
                "key": unit,
                "object": "energy_stream",
                "name": stream,
                "member": "HeatFlow",
                "unit": "kW",
                "components": None,
                "class": "extensive",
            }
            for unit, stream in (("H-101", "Q-H-101"), ("E-102", "Q-E-102"))
        )

    def __call__(self, *, results, utilities, settings, scale_factor=None, cost_point=None):
        # The keywords of the real engine (`MetricsEngine.__call__`), so that the stand-in
        # takes whatever E1 passes (since A-S2's 34548df, the scale factor only to a screening
        # engine that holds base bed volumes, which this one does not). SYNTHETIC: unused.
        self.calls += 1
        heater = abs(results["duties_kW"]["H-101"])
        cooler = abs(results["duties_kW"]["E-102"])
        beds = sum((results.get("bed_volumes_m3") or {}).values())
        capex = 1.0 + 0.02 * beds + 1e-4 * cooler
        energy = 1e-3 * (heater + cooler) * self.energy_scale(self.calls)
        if self.unsized(self.calls):  # the estimate cannot size an item at this point
            return {  # the screening engine's form: null CapEx, "missing: ..." flags
                "metrics": {
                    "capex_MUSD": None,
                    "opex_MUSD_y": 0.5 + 1e-4 * heater,
                    "energy_GJ_t": energy,
                    "co2e_kg_t": 10.0 + 1e-2 * heater,
                },
                "e2_breakdown": {"capex_by_unit_MUSD": None, "capex_basis": "screening_estimate"},
                "prices_used": ["prices.toluene"],
                "flags": {
                    "capex_MUSD": [
                        "CapEx, study estimate (screening, by equipment class)",
                        "missing: E-102: area: a SYNTHETIC sizing gap",
                    ]
                },
            }
        return {
            "metrics": {
                "capex_MUSD": capex,
                "opex_MUSD_y": 0.5 + 1e-4 * heater + 2e-5 * cooler,
                "energy_GJ_t": energy,
                "co2e_kg_t": 10.0 + 1e-2 * heater,
            },
            "e2_breakdown": {
                "capex_by_unit_MUSD": {
                    "R-101": {"bare_module": capex / 1.18, "base_bare_module": capex / 1.18}
                },
                "prices_used": ["prices.toluene"],
            },
            "prices_used": ["prices.toluene"],
            "flags": [],
        }


class FrameStub:
    """The signatures and file format of A-S2's ``hv_frame`` (pushed on
    origin/sprint/a-s2-screening-capex at 9ca99d7; not on this branch until the
    checkpoint merge), for tests only."""

    RULE = "z = (f - f_base) / |f_base|; reference z = +margin"
    FORMAT = "s2s-hv-frame-1"

    @classmethod
    def fixed_frame(cls, base_metrics, *, margin=0.5):
        return {
            "objectives": list(OBJECTIVES),
            "base": {k: base_metrics[k] for k in OBJECTIVES},
            "scale": {k: abs(base_metrics[k]) for k in OBJECTIVES},
            "reference": {k: margin for k in OBJECTIVES},
            "margin": margin,
            "rule": cls.RULE,
        }

    @staticmethod
    def normalise(row_metrics, frame):
        return tuple(
            (row_metrics[k] - frame["base"][k]) / frame["scale"][k] for k in OBJECTIVES
        )

    @classmethod
    def hypervolume_curve(cls, rows, frame, *, feasible=None):
        test = feasible or (lambda row: row["gate"]["status"] == "ok")
        reference = [frame["reference"][k] for k in OBJECTIVES]
        points, curve = [], []
        for index, row in enumerate(rows, start=1):  # the position in rows, from 1
            if test(row):
                points.append(cls.normalise(row["metrics"], frame))
            curve.append((index, hypervolume(points, reference) if points else 0.0))
        return curve

    @staticmethod
    def frame_sha256(frame):
        text = json.dumps(frame, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        return hashlib.sha256(text.encode("utf-8")).hexdigest()

    @classmethod
    def write_frame(cls, path, frame):
        digest = cls.frame_sha256(frame)
        data = {"format": cls.FORMAT, "frame": dict(frame), "sha256": digest}
        with Path(path).open("x", encoding="utf-8") as handle:
            handle.write(json.dumps(data, indent=2, sort_keys=True) + "\n")
        return digest

    @classmethod
    def read_frame(cls, path):
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if data.get("format") != cls.FORMAT or cls.frame_sha256(data["frame"]) != data["sha256"]:
            raise ValueError(f"{path}: not a {cls.FORMAT} file with its hash")
        return dict(data["frame"]), data["sha256"]


# -- the setting of one launcher run -------------------------------------------------------


class StandInWatchdog:
    """The run-level watchdog's stand-in: it records, and never arms a real timer."""

    def __init__(self, marker):
        self.marker, self.events = marker, []

    def arm(self, seconds, why="the run's limit"):
        self.events.append(("arm", seconds))

    def tight(self, seconds, why):
        import contextlib

        self.events.append(("tight", seconds))
        return contextlib.nullcontext()

    def cancel(self):
        self.events.append(("cancel", self.marker.exists()))


class Case:
    """The files of one stand-in launcher run under ``tmp_path``."""

    def __init__(self, tmp_path, *, budget=12, held=HELD, frame=True):
        self.tmp = Path(tmp_path)
        self.base = h.write_base(self.tmp, "plain_base")
        self.variables = h.write_variables(self.tmp, held=held)
        self.workbook = h.workbook(self.tmp, budget=budget)
        self.runs = self.tmp / "runs"
        self.protected = []
        for name in ("oracle_a.hsc", "oracle_b.hsc"):
            path = self.tmp / "protected" / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"SYNTHETIC protected bytes " + name.encode("ascii"))
            self.protected.append(path)
        self.marker = self.tmp / "logs" / "notes_A" / "HYSYS_IN_USE_A-S1.md"
        self.note = self.tmp / "progress.md"
        self.note.write_text("# progress\n", encoding="utf-8")
        self.frame = None
        if frame:
            self.frame = self.tmp / "hv_frame.json"
            FrameStub.write_frame(
                self.frame,
                FrameStub.fixed_frame({"capex_MUSD": 2.0, "opex_MUSD_y": 1.0, "co2e_kg_t": 50.0}),
            )
        self.output: list[str] = []
        self.audits: list[tuple[Path, bool]] = []
        self.watchdog = StandInWatchdog(self.marker)

    def audit(self, folder):
        """The stand-in of the no-cs4 audit at the launcher's end (never the real tool)."""
        self.audits.append((Path(folder), self.marker.exists()))
        return {"ran": False, "note": "stand-in audit"}

    def run(self, name="cs4_s1_test", *, arm="engine", seed=1, standin=None, engine=None, launcher=None,
            **changes):
        standin = standin or h.StandIn()
        engine = engine or StandInEngine()
        arguments = dict(
            base=self.base,
            variables=self.variables,
            workbook=self.workbook,
            run_folder=self.runs / name,
            arm=arm,
            seed=seed,
            deadline_min=60.0,
            make_session=standin.session,
            make_lookup=standin.lookup,
            make_engine=lambda settings, plan, base: engine,
            clock=standin.backend.clock,
            sleep=standin.backend.clock.sleep,
            marker=self.marker,
            protected=self.protected,
            hv_frame=self.frame,
            frame_module=FrameStub,
            fork=self.tmp,
            progress_note=self.note,
            audit=self.audit,
            watchdog=self.watchdog,
            processes=standin.backend.table,  # the census of the light gate (review, B1)
            echo=self.output.append,
            # the initial design rule (amendment 77) is off for the stand-in runs written
            # before it, so that their small designs stay as they were; its own tests below
            # (and every command-line test) run with it
            init_rule=False,
        )
        arguments.update(changes)
        if launcher is None and not (Path(arguments["base"]) / "handover.json").is_file():
            # a bench base: the state that the bench launcher gives the launcher, the bench
            # costing registered (amendment 38, 38.2 (i)) and F1 and F2 of a bench base handed
            # over, as the launcher imports no module of F2's bench report (amendment 28, 28.2,
            # item 2 (iii)); the files of other streams run their stand-in runs through this
            # method, also alone. A test that patches pareto_run.finish_nominal_search before
            # this call hands over its patch; finish_bench=None hands over nothing
            from sketch2sim.optim import metrics_engine  # noqa: F401  (registers on its first import)
            from sketch2sim.optim import pareto_run

            arguments.setdefault("finish_bench", pareto_run.finish_nominal_search)
        self.last_standin = standin
        return (launcher or rs.run)(**arguments)

    def line(self) -> dict:
        return json.loads(self.output[-1])

    def search_dir(self, name="cs4_s1_test") -> Path:
        [folder] = (self.runs / name / "search").iterdir()
        return folder

    def rows(self, name="cs4_s1_test"):
        return Ledger(self.search_dir(name)).rows

    def paper(self, name="cs4_s1_test"):
        text = (self.search_dir(name) / paper_log.PAPER_LEDGER).read_text(encoding="ascii")
        return [json.loads(x) for x in text.splitlines() if x]

    def summary(self, name="cs4_s1_test"):
        return json.loads(
            (self.search_dir(name) / paper_log.PAPER_SUMMARY).read_text(encoding="ascii")
        )

    def manifest(self, name="cs4_s1_test"):
        return json.loads((self.runs / name / "run_manifest.json").read_text(encoding="utf-8"))


def bench_main(argv, **changes):
    """The launcher's command line on a bench base (``Case``'s base has no ``handover.json``),
    called as the bench module calls it: with F1 and F2 of a bench base handed over
    (``finish_bench``), as the launcher imports no module of F2's bench report (amendment 28,
    28.2, item 2 (iii)). Without them every command on a bench base is refused at step 1
    (A-S1's review of proposal 2, finding 1)."""
    from sketch2sim.optim import pareto_run

    return rs.main(argv, finish_bench=pareto_run.finish_nominal_search, **changes)


def xs(rows):
    return [tuple(sorted(r["x"].items())) for r in rows]


def hashes(paths):
    return {str(p): hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in paths}


# -- milestone 1: the command end to end, three arms, two seeds ----------------------------


@pytest.mark.parametrize("arm", rs.ARMS)
@pytest.mark.parametrize("seed", [1, 2])
def test_the_launcher_end_to_end(tmp_path, arm, seed):
    case = Case(tmp_path)
    before = hashes(case.protected)
    seen = {}

    def on_session(copy_path):
        seen["marker"] = case.marker.is_file()

    code = case.run(arm=arm, seed=seed, standin=h.StandIn(on_session=on_session))
    line = case.line()
    assert code == 0, case.output
    assert line["exit"] == 0 and line["arm"] == arm and line["seed"] == seed
    rows = case.rows()
    assert rows[0]["origin"] == "base"  # the base row first
    search = [r for r in rows if r["origin"] in ("base", "screening", "init", "backbone", "densify")]
    assert line["rows"] == len(search) <= 12
    if arm != "engine":
        assert len(search) == 12 and line["stop_rule"] == "solve_budget"
        assert {r["origin"] for r in rows} == {"base", "init"}
    else:
        assert line["stop_rule"] is not None
    # the paper ledger: one line per E1 row, joined on eval_id
    paper = case.paper()
    assert [p["eval_id"] for p in paper] == [r["eval_id"] for r in rows]
    assert [p["eval_index"] for p in paper if p["eval_index"]] == list(range(1, len(search) + 1))
    assert all(p["seed"] == seed and p["arm"] == arm for p in paper)
    assert all(set(p) == set(paper_log.FIELDS) for p in paper)
    assert paper[0]["code_commit"] and paper[0]["base_sha256"] == pb.check_folder(case.base).base_sha256
    # the hypervolume curve and the summary
    curve = (case.search_dir() / paper_log.HV_CURVE).read_text(encoding="ascii").splitlines()
    assert curve[0] == "eval_index,hv_feasible_normalised,n_feasible"
    assert len(curve) == 1 + len(search)
    summary = case.summary()
    assert summary["exit"] == 0 and summary["rows"] == len(search)
    assert summary["hv_frame_sha256"] == FrameStub.read_frame(case.frame)[1]
    assert summary["hv_frame_file_sha256"] == hashlib.sha256(case.frame.read_bytes()).hexdigest()
    assert summary["objective_labels"]["capex_MUSD"].startswith("CapEx, study estimate")
    assert summary["sizing_failed"] == 0 and summary["hv_note"] is None
    if arm == "engine":
        assert summary["front"]["verification"] is not None  # F1/F2 ran (zero solves)
    # C0: the run folder's name and the seed override the workbook
    invocation = case.manifest()["invocations"][-1]
    assert invocation["ended"].startswith("done:")
    assert invocation["launcher"]["seed"] == seed and invocation["launcher"]["arm"] == arm
    settings = json.loads(
        (tmp_path / "runs" / "cs4_s1_test" / "settings_resolved.json").read_text(encoding="utf-8")
    )
    assert settings["run"]["run_name"]["value"] == "cs4_s1_test"
    assert settings["optimizer"]["seed"] == {**settings["optimizer"]["seed"], "value": seed, "provenance": "launcher:--seed"}
    # the light gate: the marker held during the run, gone after; protected unchanged
    assert seen["marker"] is True and not case.marker.exists()
    assert hashes(case.protected) == before
    gate_record = summary["light_gate"]
    assert gate_record["marker_removed"] is True and gate_record["changed"] == []
    assert gate_record["protected_before"] == before
    assert invocation["launcher"]["marker"] == str(case.marker)
    assert invocation["launcher"]["command"] == "run_search.run"
    # link 13 of the hash chain: the file that --workbook names (STRUCTURE.md 3.3)
    assert invocation["launcher"]["workbook"] == str(case.workbook)
    assert invocation["launcher"]["workbook_sha256"] == hashlib.sha256(case.workbook.read_bytes()).hexdigest()
    assert any("unchanged" in o for o in case.output)


@pytest.mark.parametrize("arm", rs.ARMS)
def test_the_same_seed_gives_the_same_points_and_another_seed_does_not(tmp_path, arm):
    case = Case(tmp_path, budget=10)
    assert case.run("a", arm=arm, seed=3) == 0
    assert case.run("b", arm=arm, seed=3) == 0
    assert case.run("c", arm=arm, seed=4) == 0
    assert xs(case.rows("a")) == xs(case.rows("b"))
    assert xs(case.rows("a")) != xs(case.rows("c"))
    assert case.search_dir("a").name == case.search_dir("b").name  # the seed is identity
    assert case.search_dir("a").name != case.search_dir("c").name


@pytest.mark.parametrize("arm", ["random", "lhs"])
def test_baselines_stay_in_the_box_and_hold_the_rest(tmp_path, arm):
    case = Case(tmp_path, budget=10)
    assert case.run(arm=arm) == 0
    boxes = {v.id: v for v in fake.CS4_VARIABLES}
    rows = case.rows()
    for row in rows[1:]:
        for vid, value in row["x"].items():
            if vid in HELD:
                assert value == boxes[vid].base
            else:
                assert boxes[vid].lower <= value <= boxes[vid].upper
    assert rows[0]["x"] == {v.id: v.base for v in fake.CS4_VARIABLES}


def test_lhs_puts_one_point_in_each_stratum(tmp_path):
    spec_case = Case(tmp_path)
    from sketch2sim.optim.engine.space import SearchSpec

    spec = SearchSpec.from_variables(h.variables(held=HELD))
    points = rs.design_points("lhs", spec, 8, seed=5)
    for vid in ("H101_Tout", "E102_Tout"):
        box = next(c for c in spec.candidates if c.id == vid)
        strata = sorted(int((p[vid] - box.lower) / (box.upper - box.lower) * 8) for p in points)
        assert strata == list(range(8))
    assert rs.design_points("lhs", spec, 8, seed=5) == points
    assert rs.design_points("random", spec, 8, seed=5) != points
    assert spec_case.base.exists()


def test_the_solve_budget_override_is_recorded(tmp_path):
    case = Case(tmp_path, budget=10)
    assert case.run(arm="random", solve_budget=3) == 0
    assert len(case.rows()) == 3 and case.summary()["budget"] == 3
    overrides = case.manifest()["invocations"][-1]["launcher"]["overrides"]
    assert {"path": "optimizer.solve_budget", "workbook": 10, "launcher": 3,
            "provenance": "launcher:--solve-budget"} in overrides
    assert case.run("other", arm="random", solve_budget=0) == 2


def test_search_size_settings_are_logged_command_line_overrides(tmp_path):
    case = Case(tmp_path, budget=10)
    changes = {"morris_r": "3", "backbone_evals_per_run": "6", "stopping.hv_window": "12"}
    assert case.run(arm="random", optimizer=changes) == 0
    settings = json.loads(
        (case.runs / "cs4_s1_test" / "settings_resolved.json").read_text(encoding="utf-8")
    )
    block = settings["optimizer"]
    assert block["morris_r"]["value"] == 3 and isinstance(block["morris_r"]["value"], int)
    assert block["morris_r"]["provenance"] == "launcher:--optimizer morris_r"
    assert block["stopping"]["hv_window"]["value"] == 12
    recorded = case.manifest()["invocations"][-1]["launcher"]["overrides"]
    assert {r["path"] for r in recorded} >= {
        "optimizer.morris_r", "optimizer.backbone_evals_per_run", "optimizer.stopping.hv_window"
    }
    assert case.summary()["overrides"] == recorded


@pytest.mark.parametrize(
    "changes, words",
    [
        ({"morris_r": "2.5"}, "not a whole number"),
        ({"backbone_evals_per_run": "2"}, "outside the workbook row's range"),
        ({"no_such_key": "1"}, "no optimizer.no_such_key"),
        ({"seed": "4"}, "with --seed"),
    ],
)
def test_bad_optimizer_overrides_are_refused_before_c0(tmp_path, changes, words):
    case = Case(tmp_path)
    assert case.run(arm="random", optimizer=changes) == 2
    assert any(words in o for o in case.output)
    assert not (case.runs / "cs4_s1_test").exists()


def test_the_command_line_takes_optimizer_overrides(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(rs, "_default_engine", lambda *args, **kwargs: StandInEngine())
    case = Case(tmp_path)
    argv = [
        "--base", str(case.base), "--variables", str(case.variables),
        "--workbook", str(case.workbook), "--run-folder", str(case.runs / "cli"),
        "--arm", "random", "--seed", "2", "--deadline-min", "5", "--dry-run",
        "--marker", str(case.marker), "--fork-root", str(tmp_path),
        "--protected", str(case.protected[0]), "--protected", str(case.protected[1]),
        "--optimizer", "morris_r=3", "--optimizer", "sobol_factor=1",
    ]
    assert bench_main(argv) == 0
    capsys.readouterr()
    assert bench_main([*argv, "--optimizer", "morris_r=4"]) == 2  # one value per key
    assert bench_main([*argv, "--morris-r", "4"]) == 2  # an alias of the same key
    capsys.readouterr()
    aliases = [a for a in argv if a not in ("morris_r=3", "sobol_factor=1", "--optimizer")]
    aliases[aliases.index(str(case.runs / "cli"))] = str(case.runs / "aliases")
    assert bench_main([*aliases, "--morris-r", "3", "--backbone-evals", "7"]) == 0
    resolved = json.loads(
        (case.runs / "aliases" / "settings_resolved.json").read_text(encoding="utf-8")
    )["optimizer"]
    assert resolved["morris_r"]["value"] == 3
    assert resolved["backbone_evals_per_run"]["value"] == 7


def test_the_short_flags_record_the_same_override_and_check_the_range(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(rs, "_default_engine", lambda *args, **kwargs: StandInEngine())
    case = Case(tmp_path)
    common = [
        "--base", str(case.base), "--variables", str(case.variables),
        "--workbook", str(case.workbook), "--arm", "random", "--seed", "2",
        "--deadline-min", "5", "--dry-run",
        "--marker", str(case.marker), "--fork-root", str(tmp_path),
        "--protected", str(case.protected[0]), "--protected", str(case.protected[1]),
    ]
    long_form = ["--optimizer", "morris_r=3", "--optimizer", "backbone_evals_per_run=6"]
    short_form = ["--morris-r", "3", "--backbone-evals", "6"]
    assert bench_main([*common, "--run-folder", str(case.runs / "long"), *long_form]) == 0
    assert bench_main([*common, "--run-folder", str(case.runs / "short"), *short_form]) == 0

    def records(name):
        manifest = json.loads((case.runs / name / "run_manifest.json").read_text(encoding="utf-8"))
        overrides = manifest["invocations"][-1]["launcher"]["overrides"]
        return [o for o in overrides if o["path"].startswith("optimizer.")]

    assert records("long") == records("short")  # identical override records
    capsys.readouterr()
    assert bench_main([*common, "--run-folder", str(case.runs / "x"), "--backbone-evals", "2"]) == 2
    assert "outside the workbook row's range" in capsys.readouterr().out


# -- the initial design rule (amendment 77; proposal (A) of A-S1's note) ---------------------


def _resolved(case, name="cs4_s1_test"):
    return json.loads((case.runs / name / "settings_resolved.json").read_text(encoding="utf-8"))


def _design(case, name="cs4_s1_test"):
    return case.manifest(name)["invocations"][-1]["launcher"].get(rs.INIT_RULE_KEY)


def _design_lines(case):
    return [o for o in case.output if o.startswith("initial design")]


def test_the_rule_raises_sobol_factor_for_two_searched_variables_and_says_why(tmp_path):
    """Two searched variables (the stand-in holds six) at the workbook's sobol_factor 1: the
    design guarantees 3 + 1 x 3 = 6 eps pair subjects (the base row with one Morris trajectory,
    at least 3 distinct rows, and the Sobol points), where F1's 20 pairs need 42 when half of
    them give no pair and the drill takes one more (amendment 152), so the launcher raises it to
    13 (42) before C0, as an override with the rule's provenance; the record, the frozen
    settings and the dry run's two lines hold it (conditions (b) and (d)). Failing first: the
    launcher had no rule; then (amendment 152) it gave 7 (24), 3 pairs above the 20."""
    case = Case(tmp_path)
    assert case.run(dry_run=True, init_rule=True) == rs.EXIT_DONE, case.output
    assert _design(case) == {
        "searched": 2, "start": 1, "value": 13, "by": rs.INIT_RULE_BY, "stored": False,
        "pairs_needed": 42, "pairs_floor": 42,
    }
    overrides = case.manifest()["invocations"][-1]["launcher"]["overrides"]
    assert overrides[-1] == {
        "path": "optimizer.sobol_factor", "workbook": 1, "launcher": 13,
        "provenance": rs.INIT_RULE_PROVENANCE,
    }
    block = _resolved(case)["optimizer"]["sobol_factor"]
    assert (block["value"], block["provenance"]) == (13, rs.INIT_RULE_PROVENANCE)
    lines = _design_lines(case)
    assert lines[0] == (
        "initial design: sobol_factor 13 for 2 searched variables, by the launcher's initial "
        "design rule (the workbook gives 1)"
    )
    assert lines[1].startswith(
        "initial design enlarged from 1 x 3 to 13 x 3 Sobol points: F1 needs 20 usable eps "
        "pairs, kept when 1 in 2 of the base, Morris and Sobol rows give no pair and the drill "
        "takes 1 more (42)"
    )
    assert lines[1].endswith(
        "the base row with one Morris trajectory (at least 3 distinct rows, as the base can "
        "repeat one Morris point) and the Sobol points guarantee 6 at 1 and 42 at 13"
    )
    # guard 2 (amendment 153, 153.2, item 4): the stand-in's budget of 12 ends inside the design
    assert lines[2:] == [
        "initial design: 46 rows before the backbone of the budget of 12 (the base row, "
        "2 x (2 + 1) Morris rows and 13 x (2 + 1) Sobol rows for the 2 searched variables); 0 "
        "rows remain for the last phase after 5 full backbone runs of 5 rows",
        "initial design: WARNING: the budget of 12 does not exceed the rows before the backbone: "
        "the search ends inside the initial design with no eps pair, no backbone and no front",
    ]


def test_a_resume_reads_the_stored_value_and_computes_nothing(tmp_path, monkeypatch):
    """Condition (b): the next invocation of the run folder (here a second dry run, as the run
    after its dry run) reads the value from the run's first record; it computes the rule only
    to compare that record with it (guard 1, amendment 153, 153.2, item 3), and a value that
    the rule gave once stands even where the rule now gives another (the next test); an
    --optimizer sobol_factor other than the stored value, and a count of searched variables
    other than the stored one, are refused (exit 4)."""
    case = Case(tmp_path)
    assert case.run(dry_run=True, init_rule=True) == rs.EXIT_DONE, case.output
    first, frozen = _design(case), _resolved(case)["optimizer"]["sobol_factor"]
    rule, compared = rs.initial_design_factor, []

    def computed(searched, start):
        compared.append((searched, start))
        return rule(searched, start)

    monkeypatch.setattr(rs, "initial_design_factor", computed)
    case.output.clear()
    assert case.run(dry_run=True, init_rule=True) == rs.EXIT_DONE, case.output
    assert compared == [(2, 1)]
    assert not [o for o in case.output if "WARNING: the run folder's first record" in o]
    assert _design(case) == {**first, "stored": True}
    assert _resolved(case)["optimizer"]["sobol_factor"] == frozen
    lines = _design_lines(case)
    assert lines[0].endswith("as the run folder's first record holds it (read, not computed again)")
    assert lines[1].startswith("initial design enlarged from 1 x 3 to 13 x 3 Sobol points")
    case.output.clear()
    # the workbook's 1 given again as --optimizer would silently become the stored 13 (the
    # review, point 5): refused
    assert case.run(dry_run=True, init_rule=True, optimizer={"sobol_factor": "1"}) == rs.EXIT_RUN_FOLDER
    assert any(
        "--optimizer sobol_factor=1 is not the run folder's stored sobol_factor 13" in o
        for o in case.output
    ), case.output
    case.output.clear()
    case.variables.write_text(json.dumps(h.variables_json(held=HELD[1:])), encoding="utf-8")
    assert case.run(dry_run=True, init_rule=True) == rs.EXIT_RUN_FOLDER, case.output
    assert any(
        "first record of the initial design holds sobol_factor 13 for 2 searched variables" in o
        and "this invocation has 3 and 1" in o
        for o in case.output
    )


def test_the_rule_leaves_the_workbook_s_value_where_it_gives_the_pairs(tmp_path):
    """Condition (a): seven searched variables (the stand-in's purge held, as the stand-in runs
    of seven hold it) at the workbook's sobol_factor 5 already guarantee 8 + 5 x 7 = 43 pair
    subjects, so the value stands: no override, the workbook's provenance, and a line that
    says the design was not enlarged. (At the workbook's 4 the rule gives 5 for seven, 36
    being too few; the workbook's 2 stands from 27 up: the table of test_record_check.)"""
    case = Case(tmp_path, held=("purge",))
    case.workbook = h.workbook(tmp_path, budget=12, sobol_factor=5, name="five.xlsx")
    assert case.run(dry_run=True, init_rule=True) == rs.EXIT_DONE, case.output
    assert _design(case) == {
        "searched": 7, "start": 5, "value": 5, "by": rs.INIT_RULE_BY, "stored": False,
        "pairs_needed": 42, "pairs_floor": 43,
    }
    overrides = case.manifest()["invocations"][-1]["launcher"]["overrides"]
    assert not [o for o in overrides if o["path"] == "optimizer.sobol_factor"]
    block = _resolved(case)["optimizer"]["sobol_factor"]
    assert block["value"] == 5 and not str(block["provenance"]).startswith("launcher:")
    assert _design_lines(case) == [
        "initial design: sobol_factor 5 for 7 searched variables, by the launcher's initial "
        "design rule (the workbook gives 5)",
        "initial design not enlarged: the base row with one Morris trajectory (at least 8 "
        "distinct rows) and 5 x 7 or more Sobol points guarantee 43; F1 needs 20 usable eps "
        "pairs, kept when 1 in 2 of the base, Morris and Sobol rows give no pair and the drill "
        "takes 1 more (42), one pair per distinct converged base, Morris or Sobol row",
        "initial design: 52 to 57 rows before the backbone of the budget of 12 (the base row, "
        "2 x (7 + 1) Morris rows and 5 x (6 + 1) to 5 x (7 + 1) Sobol rows for the 6 to 7 "
        "variables that A2 may keep); 0 rows remain for the last phase after 5 full backbone "
        "runs of 5 rows",
        "initial design: WARNING: the budget of 12 does not exceed the rows before the backbone: "
        "the search ends inside the initial design with no eps pair, no backbone and no front",
    ]


def test_the_rule_s_value_stays_inside_the_workbook_row_s_range(tmp_path, monkeypatch):
    """The rule's value is checked as an --optimizer value is (the review, point 4): above the
    workbook row's range it is refused before C0 (exit 2)."""
    monkeypatch.setattr(rs, "initial_design_factor", lambda searched, start: 1000)
    case = Case(tmp_path)
    assert case.run(dry_run=True, init_rule=True) == rs.EXIT_SETTINGS, case.output
    assert any(
        "the initial design rule gives sobol_factor 1000 for 2 searched variables, outside the "
        "workbook row's range" in o
        for o in case.output
    ), case.output


def test_an_explicit_optimizer_sobol_factor_stands_and_the_rule_does_not_act(tmp_path):
    case = Case(tmp_path)
    assert case.run(dry_run=True, init_rule=True, optimizer={"sobol_factor": "3"}) == 0, case.output
    assert _design(case) == {
        "searched": 2, "start": 3, "value": 3, "by": rs.DESIGN_BY_OPTIMIZER, "stored": False,
        "pairs_needed": 42, "pairs_floor": 12,
    }
    overrides = case.manifest()["invocations"][-1]["launcher"]["overrides"]
    assert [o["provenance"] for o in overrides if o["path"] == "optimizer.sobol_factor"] == [
        "launcher:--optimizer sobol_factor"
    ]
    lines = _design_lines(case)
    assert lines[0] == (
        "initial design: sobol_factor 3 for 2 searched variables, as given: --optimizer "
        "sobol_factor (the launcher's rule does not act)"
    )
    assert lines[1].endswith("; 12 lies below the 42")


def test_a_run_folder_from_before_the_rule_keeps_its_design(tmp_path):
    """A run folder whose earlier invocation wrote a launcher record without the rule's (a
    launcher before it; here the rule off) goes on as it began: the workbook's value stands."""
    case = Case(tmp_path)
    assert case.run(dry_run=True) == rs.EXIT_DONE, case.output
    assert _design(case) is None and not _design_lines(case)
    assert case.run(dry_run=True, init_rule=True) == rs.EXIT_DONE, case.output
    assert _design(case) == {
        "searched": 2, "start": 1, "value": 1, "by": rs.DESIGN_BY_EARLIER, "stored": False,
        "pairs_needed": 42, "pairs_floor": 6,
    }
    assert _resolved(case)["optimizer"]["sobol_factor"]["value"] == 1


def _rule_of_77(searched, start):
    """The initial design rule of amendment 77: the least sobol_factor whose design guarantees
    F1's 20 pairs and a margin of 3 (23 pair subjects), as if every row converged."""
    factor = start
    while rs.initial_design_floor(searched, factor) < 23:
        factor += 1
    return factor


def _dry_run_of_77(case, monkeypatch, **changes):
    """A dry run on a build with the rule of amendment 77 (its value and its pairs_needed)."""
    with monkeypatch.context() as old:
        old.setattr(rs, "initial_design_factor", _rule_of_77)
        old.setattr(rs, "INIT_RULE_PAIRS_NEEDED", 23)
        return case.run(dry_run=True, init_rule=True, **changes)


GUARD_1 = (
    "the run folder's first record of the initial design was made by the rule with other "
    "constants: sobol_factor 7 for 2 searched variables (pairs 24 of 23), where this build's "
    "rule gives sobol_factor 13 (pairs 42 of 42): start a fresh run folder with a dry run on "
    "this build"
)


def test_guard_1_names_a_stored_record_of_the_rule_with_other_constants(tmp_path, monkeypatch):
    """Guard 1 (amendment 153, 153.2, item 3): a run folder whose dry run ran on a build with
    the rule of amendment 77 (sobol_factor 7, 23 pair subjects, for two searched variables)
    and which goes on from a build with this rule. Without --try-of-record the stored value
    stands, as a resume reads it, and the design's lines name both records in a warning; under
    --try-of-record the same line refuses before C0, with the exit code of a stored record
    that does not match (4). A record of this build's rule, and a value that the rule did not
    set, get no line. Failing first: the launcher compared only the count of searched
    variables and the start, and ran the thin design in silence."""
    case = Case(tmp_path)
    assert _dry_run_of_77(case, monkeypatch) == rs.EXIT_DONE, case.output
    assert _design(case) == {
        "searched": 2, "start": 1, "value": 7, "by": rs.INIT_RULE_BY, "stored": False,
        "pairs_needed": 23, "pairs_floor": 24,
    }
    case.output.clear()
    assert case.run(dry_run=True, init_rule=True) == rs.EXIT_DONE, case.output
    assert f"initial design: WARNING: {GUARD_1}" in _design_lines(case)
    assert (_design(case)["value"], _design(case)["stored"]) == (7, True)
    assert _resolved(case)["optimizer"]["sobol_factor"]["value"] == 7
    folder = case.runs / "cs4_s1_test"
    with pytest.raises(rs._Refused) as refused:
        rs.initial_design(folder, {}, 2, start=1, explicit=False, ranges={}, try_of_record=True)
    assert (refused.value.code, str(refused.value)) == (rs.EXIT_RUN_FOLDER, GUARD_1)
    # the function itself: this build's record, a value the rule did not set, another value
    this = {"by": rs.INIT_RULE_BY, "value": 13, "pairs_needed": 42, "pairs_floor": 42}
    assert rs.stored_design_problem(this, 2, 1) is None
    optimizer = {**this, "by": rs.DESIGN_BY_OPTIMIZER, "value": 3}
    assert rs.stored_design_problem(optimizer, 2, 3) is None
    assert rs.stored_design_problem({**this, "by": rs.DESIGN_BY_EARLIER, "value": 1}, 2, 1) is None
    assert "sobol_factor 12 for 2 searched variables (pairs 42 of 42), where this build's rule " \
        "gives sobol_factor 13" in rs.stored_design_problem({**this, "value": 12}, 2, 1)


def test_guard_1_refuses_a_try_of_record_on_such_a_run_folder(
    tmp_path, monkeypatch, chooser_hook, observer_hook
):
    """Guard 1 through the launcher: the dry run of a try of record on a build with the rule
    of amendment 77, then the same command on this build, is refused (exit 4) before C0, with
    the line that names both records. Failing first: it ran."""
    case = Case(tmp_path)
    agents = StubAgents()
    on = dict(arm="engine", try_of_record=True, **agents_on(agents))
    assert _dry_run_of_77(case, monkeypatch, **on) == rs.EXIT_DONE, case.output
    first = _design(case)
    assert first["pairs_needed"] == 23
    case.output.clear()
    assert case.run(dry_run=True, init_rule=True, **on) == rs.EXIT_RUN_FOLDER, case.output
    n, value = first["searched"], first["value"]
    want = rs.initial_design_factor(n, first["start"])
    assert any(
        f"sobol_factor {value} for {n} searched variables (pairs {first['pairs_floor']} of 23), "
        f"where this build's rule gives sobol_factor {want}" in o
        and o.endswith("start a fresh run folder with a dry run on this build")
        for o in case.output
    ), case.output


def test_guard_2_sets_the_rows_before_the_backbone_against_the_budget():
    """Guard 2 (amendment 153, 153.2, item 4), at --morris-r 4 and five backbone runs of 24:
    the rows before the backbone as a range over the variables that A2 may keep, the rows that
    remain for the last phase after five full backbone runs, and a warning where the budget
    does not exceed the first (the search ends inside the initial design) or where no row may
    remain for the last phase (item 7 of record_check). The numbers are amendment 153's
    (153.1, item 4; 153.5, items 1 (c) and 2). Failing first: there was no such line."""

    def lines(searched, factor, budget):
        record = {"searched": searched, "value": factor}
        return rs.design_budget_lines(record, budget=budget, morris_r=4, evals_per_run=24)

    assert rs.BACKBONE_RUNS == 5
    # the section: 3 searched variables at the rule's 10
    assert lines(3, 10, 220) == [
        "initial design: 57 rows before the backbone of the budget of 220 (the base row, "
        "4 x (3 + 1) Morris rows and 10 x (3 + 1) Sobol rows for the 3 searched variables); 43 "
        "rows remain for the last phase after 5 full backbone runs of 24 rows",
    ]
    # the whole case: 10 searched variables, A2 keeps 6 to 8; at the rule's 5 and at today's 2
    assert lines(10, 5, 220) == [
        "initial design: 80 to 90 rows before the backbone of the budget of 220 (the base row, "
        "4 x (10 + 1) Morris rows and 5 x (6 + 1) to 5 x (8 + 1) Sobol rows for the 6 to 8 "
        "variables that A2 may keep (more if it keeps under-sampled ones)); 10 to 20 rows "
        "remain for the last phase after 5 full backbone runs of 24 rows",
    ]
    assert "59 to 63 rows before the backbone" in lines(10, 2, 220)[0]
    assert "; 37 to 41 rows remain for the last phase" in lines(10, 2, 220)[0]
    # a short check at 75 no longer reaches the backbone; at 85 it does where A2 keeps 6
    inside = (
        "the search ends inside the initial design with no eps pair, no backbone and no front"
    )
    assert lines(10, 5, 75)[1:] == [
        "initial design: WARNING: the budget of 75 does not exceed the rows before the "
        f"backbone: {inside}"
    ]
    assert lines(10, 5, 85)[1:] == [
        "initial design: WARNING: the budget of 85 does not exceed the rows before the backbone "
        f"if A2 keeps 7 or more variables: {inside}"
    ]
    # 15 searched variables at the rule's 4: no row may remain where A2 keeps 8
    assert lines(15, 4, 220) == [
        "initial design: 93 to 101 rows before the backbone of the budget of 220 (the base row, "
        "4 x (15 + 1) Morris rows and 4 x (6 + 1) to 4 x (8 + 1) Sobol rows for the 6 to 8 "
        "variables that A2 may keep (more if it keeps under-sampled ones)); 0 to 7 rows remain "
        "for the last phase after 5 full backbone runs of 24 rows",
        "initial design: WARNING: no row may remain for the last phase after 5 full backbone "
        "runs if A2 keeps 8 or more variables: item 7 of record_check (the search and the "
        "front) then finds no rows in the phase densify",
    ]
    # a budget that leaves no row for the last phase whatever A2 keeps: no condition
    assert lines(3, 10, 177)[1:] == [
        "initial design: WARNING: no row may remain for the last phase after 5 full backbone "
        "runs: item 7 of record_check (the search and the front) then finds no rows in the "
        "phase densify"
    ]
    assert len(lines(3, 10, 178)) == 1


def test_guard_2_prints_in_the_dry_run_with_the_workbook_s_budget(tmp_path):
    """Guard 2 through the launcher: at a budget of 60 the stand-in's 46 rows before the
    backbone (two searched variables at 13) leave no row for the last phase after five full
    backbone runs of 5 rows; the lines warn and the run goes on (exit 0, no record key)."""
    case = Case(tmp_path, budget=60)
    assert case.run(dry_run=True, init_rule=True) == rs.EXIT_DONE, case.output
    assert _design_lines(case)[2:] == [
        "initial design: 46 rows before the backbone of the budget of 60 (the base row, "
        "2 x (2 + 1) Morris rows and 13 x (2 + 1) Sobol rows for the 2 searched variables); 0 "
        "rows remain for the last phase after 5 full backbone runs of 5 rows",
        "initial design: WARNING: no row may remain for the last phase after 5 full backbone "
        "runs: item 7 of record_check (the search and the front) then finds no rows in the "
        "phase densify",
    ]
    assert set(_design(case)) == {
        "searched", "start", "value", "by", "stored", "pairs_needed", "pairs_floor"
    }


def test_the_engine_s_initial_design_has_the_rule_s_points(tmp_path):
    """The frozen value reaches the engine: 13 x (2 + 1) = 39 Sobol rows of origin init, after
    the base row and the 2 x 3 Morris rows, inside a budget of 50."""
    case = Case(tmp_path, budget=50)
    assert case.run(init_rule=True) == rs.EXIT_DONE, case.output
    assert sum(1 for r in case.rows() if r["origin"] == "init") == 39


def test_the_command_line_takes_the_rule_and_its_dry_run_shows_it(tmp_path, capsys, monkeypatch):
    """The command line takes the rule at the engine arm; a baseline arm, which has no Sobol
    design and no eps pairs, gets no rule: no line, no record, no override (the review,
    point 3)."""
    monkeypatch.setattr(rs, "_default_engine", lambda *args, **kwargs: StandInEngine())
    case = Case(tmp_path)
    argv = [
        "--base", str(case.base), "--variables", str(case.variables),
        "--workbook", str(case.workbook), "--run-folder", str(case.runs / "cli"),
        "--arm", "engine", "--seed", "1", "--deadline-min", "5", "--dry-run",
        "--marker", str(case.marker), "--fork-root", str(tmp_path),
        "--protected", str(case.protected[0]), "--protected", str(case.protected[1]),
    ]
    assert bench_main(argv) == 0
    out = capsys.readouterr().out
    assert (
        "initial design: sobol_factor 13 for 2 searched variables, by the launcher's initial "
        "design rule (the workbook gives 1)"
    ) in out
    assert "initial design enlarged from 1 x 3 to 13 x 3 Sobol points" in out
    assert _design(case, "cli")["value"] == 13
    lhs = [str(case.runs / "lhs") if a == str(case.runs / "cli") else a for a in argv]
    lhs[lhs.index("engine")] = "lhs"
    assert bench_main(lhs) == 0
    assert "initial design" not in capsys.readouterr().out
    assert _design(case, "lhs") is None
    assert _resolved(case, "lhs")["optimizer"]["sobol_factor"]["value"] == 1


def test_variables_are_required_with_the_agents_off(tmp_path, observer_hook):
    case = Case(tmp_path, budget=10)
    assert case.run(variables=None) == 2
    assert any("--variables is required with --agents off" in o for o in case.output)
    case.output.clear()
    agents = StubAgents()
    assert case.run(arm="random", **agents_on(agents)) == 0  # A1 proposes them (step 7)
    assert agents.calls["A1"] == 1
    assert not any("--variables is required" in o for o in case.output)


def test_without_a_frame_file_the_base_row_makes_one_once(tmp_path):
    case = Case(tmp_path, budget=10, frame=False)
    assert case.run(arm="random", hv_frame=None) == 0
    frame = case.runs / "cs4_s1_test" / rs.FRAME_FILE
    first = frame.read_bytes()
    summary = case.summary()
    assert summary["hv_frame_sha256"] == FrameStub.read_frame(frame)[1]
    assert summary["hv_frame_written_by_this_run_folder"] is True
    assert (case.search_dir() / paper_log.HV_CURVE).is_file()  # the curve is drawn
    stored, _ = FrameStub.read_frame(frame)
    base = case.rows()[0]["metrics"]
    assert stored["base"] == {k: base[k] for k in OBJECTIVES}  # made from the base row
    assert case.run(arm="random", seed=2, hv_frame=None) == 0  # another search, same folder
    assert frame.read_bytes() == first  # written once


def test_an_unsized_base_row_makes_no_frame_and_asks(tmp_path):
    case = Case(tmp_path, budget=10, frame=False)
    engine = StandInEngine(unsized=lambda call: call == 1)  # the base row
    assert case.run(arm="random", hv_frame=None, engine=engine) == 8
    assert "no hypervolume frame" in case.manifest()["invocations"][-1]["ended"]
    assert not (case.runs / "cs4_s1_test" / rs.FRAME_FILE).exists()
    assert case.summary()["rows"] == 1  # stopped after the base row


def test_the_screening_basis_is_written_once_and_used_on_resume(tmp_path, monkeypatch):
    import sys
    import types

    import sketch2sim.optim as optim_package

    written, built = [], []

    def write_screening_basis(path, engine):
        written.append(path)
        Path(path).write_text(json.dumps({"material_classes": {"E-102": "CS"}}), encoding="utf-8")

    monkeypatch.delattr(optim_package, "screening_sizing", raising=False)
    monkeypatch.setitem(
        sys.modules,
        "sketch2sim.optim.screening_sizing",
        types.SimpleNamespace(write_screening_basis=write_screening_basis),
    )

    def default_engine(settings, plan, base, *, costing, basis_path):
        built.append(Path(basis_path).is_file())
        return StandInEngine()

    monkeypatch.setattr(rs, "_default_engine", default_engine)
    case = Case(tmp_path, budget=10)
    assert case.run(arm="random", make_engine=None, costing="screening") == 0
    basis = case.runs / "cs4_s1_test" / rs.SCREENING_BASIS
    assert written == [basis] and built == [False]
    assert case.summary()["screening_basis_sha256"] == pb.sha256_file(basis)
    assert case.run(arm="random", seed=2, make_engine=None, costing="screening") == 0
    assert written == [basis] and built == [False, True]  # resumed from the stored basis


def test_the_default_engine_rebuilds_with_the_stored_material_classes(tmp_path, monkeypatch):
    import sys
    import types

    import sketch2sim.optim as optim_package
    from sketch2sim.optim import cost_engine

    calls = {}

    class Recorder:
        def __init__(self, **kwargs):
            calls["engine"] = kwargs

    fake_module = types.SimpleNamespace(
        units_from_d0=lambda record: "units", build_cost_table=lambda units, **kwargs: "table",
        utilities_from_manifest=lambda manifest: ({}, {}),
    )
    monkeypatch.setattr(cost_engine, "MetricsEngine", Recorder)
    monkeypatch.delattr(optim_package, "screening_sizing", raising=False)
    monkeypatch.setitem(sys.modules, "sketch2sim.optim.screening_sizing", fake_module)
    base = pb.check_folder(h.write_base(tmp_path))
    basis = tmp_path / rs.SCREENING_BASIS
    basis.write_text(json.dumps({"material_classes": {"H-101": "SS"}}), encoding="utf-8")
    rs._default_engine({"sha256": "s"}, "plan", base, basis_path=basis)
    assert calls["engine"]["material_classes"] == {"H-101": "SS"}
    rs._default_engine({"sha256": "s"}, "plan", base, basis_path=tmp_path / "none.json")
    assert "material_classes" not in calls["engine"]


def test_a_chain_base_gets_f2s_report_without_the_two_hand_written_files(tmp_path):
    """Brief A-S1 (intake), task 5: F2 for a base made by the chain writes its four views
    from the base folder's hand-over note, and names each section it leaves out."""
    case = Case(tmp_path, budget=12)
    case.base = h.write_base(tmp_path, "chain_base", stage="spec_loop")
    code = case.run(arm="engine")
    assert code == 0, case.output
    front = case.summary()["front"]
    assert front["report"] == "chain", front
    assert any(n.startswith("F2's bench report left out") for n in front["notes"])  # D3: never tried
    folder = case.search_dir()
    for name in ("report.md", "basis_sheet.md", "hv_history.csv", "plots/fronts.html"):
        assert (folder / name).is_file(), name
    text = (folder / "report.md").read_text(encoding="utf-8")
    assert "Sections left out for a base made by the chain" in text
    for title in ("Reactor shell costing comparison", "Register entries of the basis", "Scenario sections"):
        assert f"{title}. Left out" in text
    assert "case study developed with access" in text and "Pkg" in text  # label, package
    assert "Benzene" in (folder / "basis_sheet.md").read_text(encoding="utf-8")  # components
    assert not (case.runs / "cs4_s1_test" / "design_basis.json").exists()


def test_a_chain_base_with_the_agents_off_ends_its_cold_check_and_the_chains_report(
    short_tmp_path, monkeypatch
):
    """Amendment 244, 244.5, item 1 (X-S1's answer to 240.5, item 2, which no test covered):
    a base that the chain made (its stage, with its handover.json and acceptance.json), the
    agents off (``Case.run``'s default), the cold check on (``verify_front=True``) and the real
    F1 on the stand-in. The base is the flat stand-in written as the chain writes a base, with
    the flat variables and the initial design rule, so that F1 has feasible points and its
    pairs: on the stand-in's base with its reactor no row is feasible, F1 ends with
    diagnostic_no_feasible and no cold check is due (the diagnostic run of 244.5, 05:06 UTC).
    Each verified save writes its file, as the stand-in keeps a case in memory (the two
    cold-check tests of a bench base below). The run ends with exit 0, the cold check solved
    (verify rows in the ledger, a verified front), and the chain's report was written:
    front.report is chain."""
    from sketch2sim.optim import spec_manifest

    tmp_path = short_tmp_path
    backend = fake.FakeHysys()
    real_save = backend.save

    def save(path, case_object):
        real_save(path, case_object)
        target = Path(path)
        if target.parent.name == "verified":
            target.write_bytes(b"SYNTHETIC verified case " + target.name.encode("ascii"))

    monkeypatch.setattr(backend, "save", save)
    # the pieces of h.write_flat_base, written at the chain's stage (where h.write_base adds
    # the chain's acceptance.json and handover.json)
    lookup = h.lookup_json()
    lookup["names"]["recycle"] = []
    lookup["names"]["operation"] = [h.TEE, *fake.HEATERS, fake.COLUMN]
    physical = h.physical_json()
    for which in ("search_settings", "reporting_settings"):
        physical[which] = [r for r in physical[which] if r[0] != "recycle"]
    physical["beds"] = []
    physical["reference_flows_kgmole_h"] = {}
    physical["sources"] = {"search_settings": "a test: the column cap only"}
    manifest = h.manifest_json(stage=pb.CHAIN_STAGE)
    del manifest["units"]["R-101"]
    manifest["manifest_sha256"] = spec_manifest.manifest_sha256(
        {k: v for k, v in manifest.items() if k != "manifest_sha256"}
    )
    case = Case(tmp_path, budget=60)
    case.base = h.write_base(
        tmp_path,
        "flat_chain_base",
        stage=pb.CHAIN_STAGE,
        gate_inputs=h.GATE_INPUTS.model_copy(update={"recycles": ()}),
        lookup=lookup,
        physical=physical,
        manifest=manifest,
    )
    assert (case.base / "handover.json").is_file()  # a base that the chain made
    case.variables = tmp_path / "flat_variables.json"
    case.variables.write_text(
        json.dumps(h.flat_variables_json(held=("T101_P",))), encoding="utf-8"
    )
    start = dict(arm="engine", verify_front=True, init_rule=True)
    assert case.run(standin=h.StandIn(backend), **start) == 0, case.output
    assert case.line()["exit"] == 0
    front = case.summary()["front"]
    assert front["report"] == "chain", front
    assert front["verification"] == "verified_front" and front["verified_points"] >= 1, front
    assert any(row["origin"] == "verify" for row in case.rows())  # the cold check solved
    assert (case.search_dir() / "report.md").is_file()


@pytest.fixture
def short_tmp_path():
    """A temp folder with a short path, for a run through F2's bench report. F2 publishes its
    W9 receipt at ``runs/cs4_s1_test/search/<64 hex>/report_evidence/w9/reports/<64 hex>.json``,
    186 characters below the case folder. Under pytest's own temp folder on machine C (a case
    folder of 87 characters, where Windows' long paths are off) that path passes 259
    characters, F2 stops with an OSError and the launcher ends 9, "F1/F2 did not finish"
    (``SUITES_C.md``, entry 0f76395, Q9 and Q10); the flat test below passed there in both runs
    with ``--basetemp=C:\\work\\t_c``, a case folder of 43 characters. A folder made in the
    system temp folder (41 characters on machine C) keeps every path of the run inside the
    limit. It is removed after the test."""
    import shutil
    import tempfile

    folder = Path(tempfile.mkdtemp(prefix="a"))
    try:
        yield folder
    finally:
        shutil.rmtree(folder, ignore_errors=True)


@pytest.mark.parametrize("with_report_sources", [False, True])
def test_a_flat_plain_base_end_to_end_through_f1_and_f2(short_tmp_path, with_report_sources):
    """Amendment 3, item 4: a plain base with no reactor and no recycle, through the
    search, the front (F1) and the report code (F2), at a small budget (in a short temp
    folder: the fixture ``short_tmp_path``)."""
    import shutil

    tmp_path = short_tmp_path
    case = Case(tmp_path, budget=10)
    case.base = h.write_flat_base(tmp_path)
    flat = pb.check_folder(case.base)
    assert flat.beds == () and not flat.lookup_plan().lookup_names["recycle"]
    assert flat.gate_inputs.recycles == ()
    case.variables = tmp_path / "flat_variables.json"
    case.variables.write_text(json.dumps(h.flat_variables_json(held=("T101_P",))), encoding="utf-8")
    run = case.runs / "cs4_s1_test"
    launcher = None
    if with_report_sources:  # what F2 reads from the run folder's root: a bench run
        run.mkdir(parents=True)
        for name in ("design_basis.json", "modelling_register.json"):
            shutil.copyfile(Path(__file__).parent / "fixtures" / "cs4_inputs" / name, run / name)
        import importlib

        launcher = importlib.import_module("tools.bench.run_search_strict").run  # D3, ruling (a)
    code = case.run(arm="engine", launcher=launcher)
    assert code == 0, case.output
    rows = case.rows()
    assert rows[0]["origin"] == "base" and len([r for r in rows if r["origin"] != "eps_pair"]) >= 10
    assert set(rows[0]["x"]) == {"H101_Tout", "purge", "T101_rec", "T101_P", "E102_Tout"}
    front = case.summary()["front"]
    assert front["verification"] is not None  # F1 ran on the stored search
    notes = " ".join(front["notes"])
    if with_report_sources:
        assert front["finished"] is True
        assert (case.search_dir() / "report.md").is_file()  # F2 wrote its report
        report = (case.search_dir() / "report.md").read_text(encoding="utf-8")
        assert sorted(front["counts"]) == sorted(paper_log.FRONT_COUNTS)  # 178.1, 5 (a)
        assert counts_paragraph(delivered(case), front["counts"]) in report.splitlines()  # 177.1, item 3
    else:
        assert front["finished"] is False
        assert "F2 requires design_basis.json" in notes
        assert "F2 requires modelling_register.json" in notes


# -- step 7: the agents behind the seam (stand-ins; no model call) -------------------------


class StubAgents:
    """Stand-ins with the shapes of B-S2's agents: A1's variables (the fixture's handles
    and the fake's boxes), A2's chooser (default_e4's fields under the given source),
    A3's record, and summarize."""

    def __init__(self, a1="llm", a2="llm", a3="llm"):
        self.sources = {"A1": a1, "A2": a2, "A3": a3}
        self.calls = {"A1": 0, "A2": 0, "A3": 0}

    def hooks(self, timeout=600.0):
        return rs.AgentHooks(
            context=lambda log_dir, live: types_ns(log_dir=log_dir, live=live),
            propose_variables=self.propose,
            make_e4_chooser=self.make_chooser,
            write_tradeoff=self.tradeoff,
            summarize=lambda log_dir: {k: {"calls": v} for k, v in self.calls.items()},
            llm_timeout_s=timeout,
            pin_deadlines_s={"A1": 600.0, "A2": 300.0, "A3": 600.0, "A4": 120.0},
        )

    def outcome(self, agent):
        source = self.sources[agent]
        return types_ns(
            source=source, call_id=f"{agent}-1", tries=1,
            fallback_reason=None if source == "llm" else "rejected_3",
        )

    def propose(self, base_folder, skeleton, ctx):
        self.calls["A1"] += 1
        data = h.variables_json(held=HELD)
        for v in data["variables"]:
            v["provenance"] = "derived:A1 stand-in (the fake's test box)"
        return data, self.outcome("A1")

    def make_chooser(self, ctx):
        from sketch2sim.optim.engine.config import default_e4

        def chooser(result, spec):
            self.calls["A2"] += 1
            e4 = default_e4(result, spec)
            rules = {**e4.rules, "kept": "A2: stand-in"}
            return dataclasses.replace(e4, source=self.sources["A2"], rules=rules)

        return chooser

    def tradeoff(self, folder, rows, base_case_id, ctx):
        self.calls["A3"] += 1
        (Path(folder) / "a3_tradeoff.json").write_text(
            json.dumps({"source": self.sources["A3"]}), encoding="utf-8"
        )
        return self.outcome("A3")


def types_ns(**kwargs):
    from types import SimpleNamespace

    return SimpleNamespace(**kwargs)


class StubA4:
    """Stand-ins with the shapes of A-S3's A4 as pushed on ``origin/sprint/a-s3-correction``
    at 66fd67d (``monitor.A4Observer``'s keywords, ``CrashDrill(after_rows)``, ``A4Stop``
    with ``reason``, ``a4_correction.make_decider(ctx)``)."""

    class Stop(EvaluatorStop):
        def __init__(self, reason):
            self.reason = str(reason)
            super().__init__(f"A4: {self.reason}")

    def __init__(self, *, stop_at=None, marker=None):
        self.stop_at = stop_at  # a stop before the point once this many search rows exist
        self.marker = marker  # read at close, while the run still holds it
        self.made = []  # the keywords of each make_observer call
        self.closed = []  # search_returned of each close
        self.deciders = []  # the ctx of each make_decider call
        self.restarts = []  # the process ids given to on_restart
        self.marker_text = None

    def hooks(self):
        return rs.A4Hooks(
            make_observer=self.make_observer,
            make_drill=lambda after_rows: types_ns(after_rows=after_rows),
            make_decider=self.make_decider,
            stop_type=self.Stop,
        )

    def make_decider(self, ctx):
        self.deciders.append(ctx)
        return lambda trigger, state: None

    def make_observer(self, **kwargs):
        self.made.append(kwargs)
        return StubObserver(self, **kwargs)


class StubObserver:
    """A-S3's observer reduced to what the launcher relies on: ``wrap`` (the drill once,
    by the fake's process table; a stop before a point; ``on_restart`` with each process
    id of G1's restarts) and ``close(search_returned=...)``, which writes
    ``a4_summary.json``."""

    def __init__(self, stub, **kwargs):
        self.stub, self.kw = stub, kwargs
        self.events = Path(kwargs["events_path"])

    def lines(self):
        if not self.events.is_file():
            return []
        text = self.events.read_text(encoding="utf-8")
        return [json.loads(x) for x in text.splitlines() if x]

    def log(self, **line):
        with open(self.events, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(line) + "\n")

    def wrap(self, evaluate):
        def observed(request):
            ledger = self.kw["evaluator"].ledger
            rows = ledger.search_row_count()
            drill, session = self.kw["drill"], self.kw["session"]
            drilled = any(x["event"] == "crash_drill" for x in self.lines())
            if drill is not None and not drilled and rows >= drill.after_rows:
                self.log(
                    event="crash_drill", pid=session.own_pid, search_rows=rows,
                    before_eval_id=ledger.next_eval_id(),
                )
                session.processes.kill(session.own_pid, session.own_started)
            if self.stub.stop_at is not None and rows >= self.stub.stop_at:
                raise self.stub.Stop("stop chosen at the crash trigger: stand-in")
            result = evaluate(request)
            if not result.served:
                for event in result.row.get("g1_events") or []:
                    if event.get("event") == "restart" and event.get("outcome") == "reopened":
                        self.stub.restarts.append(event["pid"])
                        self.kw["on_restart"](event["pid"])
            return result

        return observed

    def close(self, *, search_returned=True):
        self.stub.closed.append(search_returned)
        if self.stub.marker is not None and self.stub.marker.is_file():
            self.stub.marker_text = self.stub.marker.read_text(encoding="utf-8")
        drills = [x for x in self.lines() if x["event"] == "crash_drill"]
        summary = {
            "format": "a-s3-a4-summary-1",
            "triggers": {"crash": len(drills)} if drills else {},
            "calls": 0,
            "a4_wall_s": 0.0,
            "decisions_by_source": {},
            "decisions_by_action": {},
            "fallbacks_by_kind_and_reason": {},
            "errors_by_kind": {},
            "not_asked": {"crash: agents off": len(drills)} if self.kw["decide"] is None else {},
            "not_decided": {},
            "restarts_by_a4": 0,
            "restarts_by_g1": len(self.stub.restarts),
            "drill": drills[0] if drills else None,
            "problems": [],
        }
        self.events.with_name("a4_summary.json").write_text(
            json.dumps(summary), encoding="utf-8"
        )


def agents_on(agents, a4=None):
    """The keywords of a run with the agents on: stand-ins for A1 to A3 and for A4."""
    return dict(
        agents=True,
        variables=None,
        agent_hooks=agents.hooks(),
        a4_hooks=(a4 or StubA4()).hooks(),
    )


@pytest.fixture
def observer_hook(monkeypatch):
    """A-S3's ``guarded_search(..., observer=)`` (``origin/sprint/a-s3-correction`` at
    66fd67d) is not on this branch before the integration tree: a test-only shim with its
    semantics (the observer wraps E1's evaluate; its close runs before E1's, told whether
    the search returned). Where the real one is on the tree, the real one is used."""
    if "observer" in inspect.signature(monitor.guarded_search).parameters:
        return

    def guarded_search(guard, evaluator, search, /, *, observer=None, **kwargs):
        guard.register(evaluator=evaluator)
        returned = False
        try:
            evaluate = evaluator.evaluate
            if observer is not None:
                evaluate = observer.wrap(evaluate)
            result = search(evaluate, lambda: evaluator.ledger.rows, **kwargs)
            returned = True
        finally:
            if observer is not None:
                observer.close(search_returned=returned)
            evaluator.close()
        return result

    monkeypatch.setattr(monitor, "guarded_search", guarded_search)


@pytest.fixture
def chooser_hook(monkeypatch):
    """A-S3's e4_chooser keyword (sprint/a-s3-hook) is not on this branch before merge 1:
    a test-only shim routes the engine's default_e4 to the chooser, as the hook does."""
    from sketch2sim.optim.engine import loop

    real = loop.run_search

    def run_search(evaluate, rows, *, e4_chooser=None, **kwargs):
        if e4_chooser is not None:
            monkeypatch.setattr(loop, "default_e4", e4_chooser)
        return real(evaluate, rows, **kwargs)

    monkeypatch.setattr(rs, "engine_search", run_search)


def test_agents_on_through_the_seam(tmp_path, chooser_hook, observer_hook):
    case = Case(tmp_path, budget=12)
    agents, a4 = StubAgents(), StubA4()
    code = case.run(arm="engine", **agents_on(agents, a4))
    assert code == 0, case.output
    run = case.runs / "cs4_s1_test"
    written = run / "variables.json"
    assert written.is_file() and agents.calls["A1"] == 1
    assert agents.calls["A2"] == 1 and agents.calls["A3"] == 1  # A2 after Morris, A3 after F1
    assert case.paper()[0]["variables_sha256"] == pb.sha256_file(written)
    record = json.loads((case.search_dir() / "search.json").read_text(encoding="utf-8"))
    assert record["e4"]["source"] == "llm" and record["e4"]["rules"]["kept"].startswith("A2:")
    # A4: one observer with the decider made from the same context as A1 to A3
    [made] = a4.made
    [ctx] = a4.deciders
    assert ctx.log_dir == run / "agents" and made["decide"] is not None
    assert made["drill"] is None and made["stop_on_fallback"] is False
    assert a4.closed == [True]
    summary = case.summary()
    assert summary["agents"]["outcomes"]["A1"]["source"] == "llm"
    assert summary["agents"]["outcomes"]["A3"]["source"] == "llm"
    assert summary["a4"]["format"] == "a-s3-a4-summary-1" and summary["crash_drill"] is None
    assert summary["a4"]["withheld"] == {}  # the stand-in's summary has no such key: zero
    assert json.loads((run / "agents" / "summary.json").read_text(encoding="utf-8"))["A1"] == {"calls": 1}
    launcher = case.manifest()["invocations"][-1]["launcher"]
    assert launcher["agents"] is True and launcher["try_of_record"] is False
    assert launcher["a4_observer"] is True


def test_a1_runs_once_per_run_folder_and_a_resume_reuses_its_file(
    tmp_path, chooser_hook, observer_hook
):
    case = Case(tmp_path, budget=10)
    agents = StubAgents()
    assert case.run(arm="random", **agents_on(agents)) == 0
    first = (case.runs / "cs4_s1_test" / "variables.json").read_bytes()
    assert case.run(arm="random", seed=2, **agents_on(agents)) == 0
    assert agents.calls["A1"] == 1
    assert (case.runs / "cs4_s1_test" / "variables.json").read_bytes() == first


@pytest.mark.parametrize("agent", ["A1", "A2", "A3"])
def test_a_try_of_record_ends_on_a_fallback(tmp_path, chooser_hook, observer_hook, agent):
    case = Case(tmp_path, budget=12)
    agents = StubAgents(**{agent.lower(): "fallback" if agent != "A2" else "default"})
    a4 = StubA4()
    standin = h.StandIn()
    code = case.run(
        arm="engine", **agents_on(agents, a4), try_of_record=True, standin=standin,
    )
    assert code == 11
    assert any(f"{agent} took its fallback" in o for o in case.output)
    if agent == "A1":
        assert standin.sessions == [] and a4.made == []  # no HYSYS time on such a run
    else:
        assert "try of record" in case.manifest()["invocations"][-1]["ended"]
        [made] = a4.made
        assert made["stop_on_fallback"] is True  # A4's part of the switch


@pytest.mark.parametrize("agent", ["A1", "A2", "A3"])
def test_a_resumed_try_of_record_judges_each_stored_answer(tmp_path, chooser_hook, observer_hook, agent):
    # review of the launcher, S1: the same command again on a folder whose stored answer
    # is a fallback does not pass the switch, though no agent is asked again
    case = Case(tmp_path, budget=12)
    first = StubAgents(**{agent.lower(): "fallback" if agent != "A2" else "default"})
    assert case.run(arm="engine", **agents_on(first)) == 0  # without the switch: kept, listed
    again = StubAgents()  # a new answer would come from the model
    assert case.run(arm="engine", **agents_on(again), try_of_record=True) == 11
    assert again.calls["A1"] == 0 and again.calls["A3"] == 0
    assert any("try of record" in o and agent in o for o in case.output)
    outcomes_file = case.runs / "cs4_s1_test" / "agents" / rs.A1_RECORD_FILE
    assert json.loads(outcomes_file.read_text(encoding="utf-8"))["source"] == first.sources["A1"]


def test_a_variables_file_without_a1s_record_is_refused(tmp_path, chooser_hook, observer_hook):
    case = Case(tmp_path, budget=10)
    agents = StubAgents()
    assert case.run(arm="random", **agents_on(agents)) == 0
    record = case.runs / "cs4_s1_test" / "agents" / rs.A1_RECORD_FILE
    record.unlink()  # a variables.json that A1 did not write through the launcher
    assert case.run(arm="random", **agents_on(agents)) == 2
    assert any("has no record of A1" in o for o in case.output) and agents.calls["A1"] == 1


# -- the handbook's switch --cards (amendment 119; briefs/HANDBOOK_RAG_2026-12-04.md, 3 and 4) --


@dataclasses.dataclass(frozen=True)
class CardsContext:
    """The shape of B-S2's ``AgentContext`` that the switch needs: ``log_dir`` and ``live``, and
    the hook's two fields, ``cards`` (empty by default) and ``handbook`` (None by default)."""

    log_dir: Path
    live: bool = False
    cards: frozenset = frozenset()
    handbook: object = None


class CardsAgents(StubAgents):
    """StubAgents whose context has the hook's fields. A1 keeps the context it gets and, when
    its cards are on, writes the tool's log as K-S1's tool would: two retrievals of A1 and one
    line that is not a retrieval."""

    def __init__(self, **sources):
        super().__init__(**sources)
        self.contexts = []

    def hooks(self, timeout=600.0):
        return dataclasses.replace(
            super().hooks(timeout),
            context=lambda log_dir, live: CardsContext(log_dir=log_dir, live=live),
            wired_card_agents=("a1",),  # a harness that wires A1's cards (amendment 126)
        )

    def propose(self, base_folder, skeleton, ctx):
        self.contexts.append(ctx)
        if "a1" in ctx.cards:
            log = Path(ctx.log_dir) / paper_log.HANDBOOK_LOG
            log.parent.mkdir(parents=True, exist_ok=True)
            lines = [
                json.dumps({"seq": 1, "agent": "a1", "mode": "embedding"}),
                json.dumps({"seq": 2, "agent": "a1", "mode": "exact_only"}),
                "not a line of the log",
            ]
            log.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return super().propose(base_folder, skeleton, ctx)


def test_cards_a1_reaches_the_agents_context_the_launcher_record_and_the_paper_summary(
    tmp_path, chooser_hook, observer_hook
):
    """Section 3, item 11 and section 4: --cards a1 sets the field ``cards`` of the context
    that A1 to A4 get, by dataclasses.replace on the context of hooks.context(log_dir, live);
    the launcher record holds the switch, and paper_summary.json the retrievals of the search
    run's log per agent and by mode (exact_only counted beside the others, never a failure)."""
    case = Case(tmp_path, budget=12)
    agents, a4 = CardsAgents(), StubA4()
    code = case.run(arm="engine", **agents_on(agents, a4), live_llm=True, cards="a1")
    assert code == 0, case.output
    run = case.runs / "cs4_s1_test"
    [ctx] = agents.contexts
    assert ctx.cards == frozenset({"a1"}) and ctx.live is True and ctx.handbook is None
    assert ctx.log_dir == run / "agents"
    [decider] = a4.deciders  # A4 gets the same context; it is no wired agent
    assert decider.cards == frozenset({"a1"})
    assert case.manifest()["invocations"][-1]["launcher"]["cards"] == ["a1"]
    handbook = case.summary()["handbook"]
    assert handbook == {
        "cards": ["a1"],
        "log": str(run / "agents" / paper_log.HANDBOOK_LOG),
        "present": True,
        "retrievals": 2,
        "by_agent": {"a1": {"embedding": 1, "exact_only": 1}},
        "unreadable": 1,
    }


def test_without_cards_the_context_the_record_and_the_paper_summary_are_todays(
    tmp_path, chooser_hook, observer_hook
):
    case = Case(tmp_path, budget=12)
    agents = CardsAgents()
    assert case.run(arm="engine", **agents_on(agents), live_llm=True) == 0, case.output
    [ctx] = agents.contexts
    assert ctx.cards == frozenset()  # the context as hooks.context returns it
    assert case.manifest()["invocations"][-1]["launcher"]["cards"] is None
    assert "handbook" not in case.summary()
    assert not (case.runs / "cs4_s1_test" / "agents" / paper_log.HANDBOOK_LOG).exists()


@pytest.mark.parametrize(
    "value, words",
    [
        ("basis", "takes only a1, not basis"),
        ("a1,reviewer", "takes only a1, not reviewer"),
        ("builder", "takes only a1, not builder"),
        ("", "is a comma-separated list of agents"),
        ("a1,", "is a comma-separated list of agents"),
        ("a1,a1", "names an agent twice"),
    ],
)
def test_cards_takes_only_a1_and_only_once(tmp_path, chooser_hook, observer_hook, value, words):
    case = Case(tmp_path, budget=12)
    agents, standin = CardsAgents(), h.StandIn()
    code = case.run(arm="engine", **agents_on(agents), live_llm=True, cards=value, standin=standin)
    assert code == 2 and any(words in o for o in case.output), case.output
    assert agents.contexts == [] and standin.sessions == []
    assert not (case.runs / "cs4_s1_test").exists()  # refused before anything is written


def test_cards_needs_the_agents_on_and_the_live_model(tmp_path, chooser_hook, observer_hook):
    case = Case(tmp_path, budget=12)
    assert case.run(arm="engine", cards="a1") == 2  # the agents off
    agents = CardsAgents()
    assert case.run(arm="engine", **agents_on(agents), cards="a1") == 2  # not live
    refusals = [o for o in case.output if "--cards needs --agents on and --live-llm" in o]
    assert len(refusals) == 2, case.output
    assert agents.contexts == [] and not (case.runs / "cs4_s1_test").exists()


def test_cards_on_a_context_without_the_field_is_refused_before_anything_is_written(
    tmp_path, chooser_hook, observer_hook
):
    """A tree without B-S2's hook: StubAgents' context, a namespace, takes no field cards
    (with a harness that names A1 wired, so that the context's own refusal is reached)."""
    case = Case(tmp_path, budget=12)
    agents, standin = StubAgents(), h.StandIn()
    on = agents_on(agents)
    on["agent_hooks"] = dataclasses.replace(on["agent_hooks"], wired_card_agents=("a1",))
    code = case.run(arm="engine", **on, live_llm=True, cards="a1", standin=standin)
    assert code == 2 and any("takes no cards" in o for o in case.output), case.output
    assert agents.calls["A1"] == 0 and standin.sessions == []
    assert not (case.runs / "cs4_s1_test").exists()


class UnwiredCardsAgents(CardsAgents):
    """CardsAgents whose harness names other agents as wired, or none."""

    def __init__(self, wired, **sources):
        super().__init__(**sources)
        self.wired = wired

    def hooks(self, timeout=600.0):
        return dataclasses.replace(super().hooks(timeout), wired_card_agents=self.wired)


@pytest.mark.parametrize(
    "wired, words",
    [
        (None, "the harness has no WIRED_CARD_AGENTS)"),
        ((), "WIRED_CARD_AGENTS names none)"),
        (("basis",), "WIRED_CARD_AGENTS names basis)"),
    ],
)
def test_cards_a1_is_refused_while_the_harness_does_not_wire_a1(
    tmp_path, chooser_hook, observer_hook, wired, words
):
    """Amendment 126, item 2: --cards a1 is refused with the exit of settings, before anything
    is written and before A1 is asked, while the harness's WIRED_CARD_AGENTS does not hold a1,
    a missing tuple included."""
    case = Case(tmp_path, budget=12)
    agents, standin = UnwiredCardsAgents(wired), h.StandIn()
    code = case.run(arm="engine", **agents_on(agents), live_llm=True, cards="a1", standin=standin)
    assert code == rs.EXIT_SETTINGS == 2, case.output
    refusals = [o for o in case.output if "the cards of a1 are not wired in this commit" in o]
    assert len(refusals) == 1 and words in refusals[0], case.output
    assert agents.contexts == [] and standin.sessions == []
    assert not (case.runs / "cs4_s1_test").exists()
    # without --cards the same harness runs as today
    assert case.run(arm="engine", **agents_on(agents), live_llm=True) == 0, case.output


def test_the_harness_tuple_is_read_as_names_or_none():
    assert rs.wired_agents(("a1",)) == ("a1",)
    assert rs.wired_agents(["a1", "basis"]) == ("a1", "basis")
    assert rs.wired_agents(()) == ()
    assert rs.wired_agents(None) is None
    assert rs.wired_agents("a1") is None  # a string is no collection of names
    assert rs.wired_agents((1,)) is None
    assert rs.unwired_cards(("a1",), ("a1", "basis")) is None


@pytest.mark.parametrize("declared", [True, False])
def test_the_default_hooks_take_the_harness_tuple(monkeypatch, declared):
    """default_agent_hooks reads B-S2's tuple and find_record from agents/_harness.py, None
    where they are missing (a stand-in package in place of B-S2's agents)."""
    harness = types.SimpleNamespace(
        AgentContext=dict,
        summarize=lambda folder: {},
        AGENT_PIN={"A1": types.SimpleNamespace(deadline_s=900.0)},
    )
    if declared:
        harness.WIRED_CARD_AGENTS = ("a1",)
        harness.find_record = standin_find_record
    package = types.ModuleType("sketch2sim.optim.agents")
    package._harness = harness
    package.a1_variables = types.SimpleNamespace()
    package.a2_strategy = types.SimpleNamespace(make_e4_chooser=lambda ctx: None)
    package.a3_tradeoff = types.SimpleNamespace()
    monkeypatch.setitem(sys.modules, "sketch2sim.optim.agents", package)
    hooks = rs.default_agent_hooks()
    assert hooks.wired_card_agents == (("a1",) if declared else None)
    assert hooks.find_record is (standin_find_record if declared else None)


def test_a_resume_with_another_cards_switch_is_refused(tmp_path, chooser_hook, observer_hook):
    """Amendment 126, item 4: A1's record stores the switch --cards that its answer was
    written with; a resume that drops or changes it is refused at launch with the exit of
    settings and no new call of A1; the same switch passes."""
    case = Case(tmp_path, budget=12)
    agents = CardsAgents()
    assert case.run(arm="engine", **agents_on(agents), live_llm=True, cards="a1") == 0, case.output
    record = json.loads(
        (case.runs / "cs4_s1_test" / "agents" / rs.A1_RECORD_FILE).read_text(encoding="utf-8")
    )
    assert record[rs.A1_CARDS_SWITCH_KEY] == ["a1"] and record[rs.A1_SHEET_KEY] is None
    assert case.run(arm="engine", **agents_on(agents), live_llm=True) == 2
    assert any(
        "written with --cards ['a1'], and this resume gives None: give --cards as at the start" in o
        for o in case.output
    ), case.output
    assert case.run(arm="engine", **agents_on(agents), live_llm=True, cards="a1") == 0, case.output
    assert len(agents.contexts) == 1  # A1 was asked once
    plain = Case(tmp_path / "plain", budget=12)
    assert plain.run(arm="engine", **agents_on(CardsAgents()), live_llm=True) == 0, plain.output
    assert plain.run(arm="engine", **agents_on(CardsAgents()), live_llm=True, cards="a1") == 2
    assert any("written with --cards None, and this resume gives ['a1']" in o for o in plain.output)


A1_RECORD_KEYS_TODAY = [
    "source",
    "call_id",
    "fallback_reason",
    "tries",
    "skeleton",
    "skeleton_sha256",
    "variables_sha256",
    rs.OUTLET_ENTRIES_KEY,
    rs.A1_SHEET_KEY,
]
"""The keys of A1's record of a new run without --cards and without a sheet, in order."""

AGENT_RECORD_FORMAT = "b-s2-agent-record-1"
"""The harness's ``RECORD_FORMAT`` (B-S2's agents at 4334c2c): the field ``format`` of a call
record."""


def standin_find_record(log_dir, call_id):
    """A stand-in of the harness's ``find_record`` with its semantics: the one file
    ``*_<call_id>.json`` of ``log_dir`` that is a call record in the harness's format with
    that call id; FileNotFoundError unless exactly one."""
    matches = []
    for path in Path(log_dir).glob(f"*_{call_id}.json"):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if (
            isinstance(payload, dict)
            and payload.get("format") == AGENT_RECORD_FORMAT
            and payload.get("call_id") == call_id
        ):
            matches.append(path)
    if len(matches) != 1:
        raise FileNotFoundError(f"{log_dir}: {len(matches)} agent records for call {call_id}")
    return matches[0]


@pytest.fixture(params=["stand-in", "harness"])
def find_record(request):
    """The harness's own ``find_record`` where B-S2's agents are on the tree (an integration
    build; skipped elsewhere), and the stand-in with its semantics."""
    if request.param == "stand-in":
        return standin_find_record
    harness = pytest.importorskip("sketch2sim.optim.agents._harness")
    assert harness.RECORD_FORMAT == AGENT_RECORD_FORMAT
    return harness.find_record


class CardRecordAgents(CardsAgents):
    """CardsAgents whose A1 also writes its call record as the harness does
    (``<agent>_<call_id>.json`` in the agents' folder, in the harness's format), its answer
    naming ``cards`` at the first variable and none at the others (``cards`` None: no record
    is written). The hooks' ``find_record`` is ``find``, each call id it is asked for kept."""

    def __init__(self, find, cards=("hb-0002", "hb-0001", "hb-0002"), **sources):
        super().__init__(**sources)
        self.find, self.cards, self.found = find, cards, []

    def hooks(self, timeout=600.0):
        def find(log_dir, call_id):
            self.found.append(call_id)
            return self.find(log_dir, call_id)

        return dataclasses.replace(super().hooks(timeout), find_record=find)

    def propose(self, base_folder, skeleton, ctx):
        data, outcome = super().propose(base_folder, skeleton, ctx)
        if self.cards is not None:
            first, *rest = data["variables"]
            answer = {**data, "variables": [{**first, "cards": list(self.cards)}, *rest]}
            record = {
                "format": AGENT_RECORD_FORMAT,
                "agent": "A1",
                "call_id": outcome.call_id,
                "source": outcome.source,
                "answer": answer,
            }
            path = Path(ctx.log_dir) / f"A1_{outcome.call_id}.json"
            path.write_text(json.dumps(record), encoding="utf-8")
        return data, outcome


def a1_record_of(case, name="cs4_s1_test"):
    return json.loads((case.runs / name / "agents" / rs.A1_RECORD_FILE).read_text(encoding="utf-8"))


def test_without_cards_a1s_record_has_no_switch_key_and_a_resume_must_leave_the_switch_out(
    tmp_path, chooser_hook, observer_hook
):
    """The readers' e_launch-1: a new run without --cards writes A1's record without the key
    cards_switch (sheet_sha256 stays, null without a sheet); a resume with --cards a1 is then
    refused with the exit of settings, and a resume without it passes; A1 is asked once."""
    case = Case(tmp_path, budget=12)
    agents = CardsAgents()
    assert case.run(arm="engine", **agents_on(agents), live_llm=True) == 0, case.output
    record = a1_record_of(case)
    assert rs.A1_CARDS_SWITCH_KEY not in record and record[rs.A1_SHEET_KEY] is None
    assert case.run(arm="engine", **agents_on(agents), live_llm=True, cards="a1") == 2
    assert any(
        "written with --cards None, and this resume gives ['a1']: give --cards as at the start" in o
        for o in case.output
    ), case.output
    assert case.run(arm="engine", **agents_on(agents), live_llm=True) == 0, case.output
    assert len(agents.contexts) == 1 and agents.calls["A1"] == 1


def test_with_a1s_cards_off_its_record_is_todays_byte_for_byte(
    tmp_path, chooser_hook, observer_hook
):
    """126.7, item 3 (the page, section 7, A-S1's row): with --cards left out, A1's record
    holds today's keys in today's order, neither cards nor cards_switch, written as the
    launcher writes JSON, and find_record is never asked, even where A1's call record is
    there."""
    case = Case(tmp_path, budget=12)
    agents = CardRecordAgents(standin_find_record)
    assert case.run(arm="engine", **agents_on(agents), live_llm=True) == 0, case.output
    a1_file = case.runs / "cs4_s1_test" / "agents" / rs.A1_RECORD_FILE
    record = json.loads(a1_file.read_text(encoding="utf-8"))
    assert list(record) == A1_RECORD_KEYS_TODAY
    assert a1_file.read_bytes() == (
        json.dumps(record, indent=2, ensure_ascii=False) + "\n"
    ).encode("utf-8")
    assert agents.found == [] and (case.runs / "cs4_s1_test" / "agents" / "A1_A1-1.json").is_file()
    assert not any("A1's cards per variable" in o for o in case.output)


def test_with_a1s_cards_on_its_record_holds_its_cards_per_variable(
    tmp_path, chooser_hook, observer_hook, find_record
):
    """126.7, item 3: with --cards a1, A1's record holds the key cards after cards_switch: A1's
    cards per variable, read from the answer of A1's call record, which find_record finds by
    the outcome's call id; each variable's ids once, in the answer's order, and none where the
    answer names none."""
    case = Case(tmp_path, budget=12)
    agents = CardRecordAgents(find_record)
    assert case.run(arm="engine", **agents_on(agents), live_llm=True, cards="a1") == 0, case.output
    record = a1_record_of(case)
    first, *rest = [v["id"] for v in h.variables_json(held=HELD)["variables"]]
    assert record[rs.A1_CARDS_KEY] == {first: ["hb-0002", "hb-0001"], **{i: [] for i in rest}}
    assert list(record) == [*A1_RECORD_KEYS_TODAY, rs.A1_CARDS_SWITCH_KEY, rs.A1_CARDS_KEY]
    assert record[rs.A1_CARDS_SWITCH_KEY] == ["a1"] and agents.found == ["A1-1"]
    assert not any("A1's cards per variable" in o for o in case.output), case.output


@pytest.mark.parametrize(
    "a1, cards, held, words",
    [
        ("llm", None, None, "(FileNotFoundError: "),
        ("fallback", (), {}, None),
    ],
)
def test_a1s_cards_unread_leave_the_key_null_and_a_fallback_names_none(
    tmp_path, chooser_hook, observer_hook, find_record, a1, cards, held, words
):
    """126.7, item 3: where A1's call record cannot be found the key cards is null, the
    launcher says why in one line and the search goes on; where A1 took its fallback, its
    answer was not taken and the key names no card."""
    case = Case(tmp_path, budget=12)
    agents = CardRecordAgents(find_record, cards=cards, a1=a1)
    assert case.run(arm="engine", **agents_on(agents), live_llm=True, cards="a1") == 0, case.output
    assert a1_record_of(case)[rs.A1_CARDS_KEY] == held
    lines = [o for o in case.output if "A1's cards per variable could not be read" in o]
    if words is None:
        assert lines == [], case.output
    else:
        [line] = lines
        assert words in line and "the key cards of a1_outcome.json is null" in line


def test_an_error_of_any_kind_while_a1s_cards_are_read_leaves_the_key_null_and_the_search_on(
    tmp_path, chooser_hook, observer_hook
):
    """The judge's j_launch-6 (133.4, item 4 (c)), taken by widening the except of a1_cards_of
    as record_base_slacks does: an error of any kind while A1's call record is read leaves the
    key cards null, the launcher says why in one line, and the search goes on with A1's paid
    answer and its record. Failing first: the RuntimeError ended the run after variables.json
    was written, with no A1 record, so every resume was refused."""

    def broken(log_dir, call_id):
        raise RuntimeError("stand-in")

    case = Case(tmp_path, budget=12)
    agents = CardRecordAgents(broken, cards=None, a1="llm")
    assert case.run(arm="engine", **agents_on(agents), live_llm=True, cards="a1") == 0, case.output
    assert a1_record_of(case)[rs.A1_CARDS_KEY] is None
    [line] = [o for o in case.output if "A1's cards per variable could not be read" in o]
    assert "(RuntimeError: stand-in)" in line and "the key cards of a1_outcome.json is null" in line


def test_with_cards_sets_only_the_field_and_leaves_the_context_alone_without_the_switch():
    ctx = CardsContext(log_dir=Path("agents"), live=True)
    assert rs.with_cards(ctx, None) is ctx
    switched = rs.with_cards(ctx, ("a1",))
    assert switched.cards == frozenset({"a1"}) and switched.log_dir == ctx.log_dir
    assert switched.live is True and ctx.cards == frozenset()
    assert rs.parse_cards(None) is None and rs.parse_cards(" a1 ") == ("a1",)
    assert rs.parse_cards(["a1"]) == ("a1",)


def test_the_command_line_takes_cards_and_hands_it_to_run(monkeypatch):
    """C-R's forwarding reads the child's parser (section 4, item 1): --cards is a flag of the
    search command, and main hands it to run as given; left out, None."""
    seen = []
    monkeypatch.setattr(rs, "run", lambda **k: seen.append(k) or 0)
    argv = ["--base", "b", "--workbook", "w.xlsx", "--run-folder", "runs/x", "--arm", "engine",
            "--seed", "1", "--deadline-min", "60"]
    assert rs.main([*argv, "--agents", "on", "--live-llm", "--cards", "a1"]) == 0
    assert rs.main(argv) == 0
    assert seen[0]["cards"] == "a1" and seen[1]["cards"] is None
    assert rs.command_parser().parse_args([*argv, "--cards", "a1"]).cards == "a1"


def test_handbook_counts_reads_a_log_by_agent_and_mode(tmp_path):
    log = tmp_path / "agents" / paper_log.HANDBOOK_LOG
    assert paper_log.handbook_counts(log) == {
        "log": str(log), "present": False, "retrievals": 0, "by_agent": {}, "unreadable": 0,
    }
    log.parent.mkdir()
    lines = [
        json.dumps({"agent": "a1", "mode": "exact_only"}),
        json.dumps({"agent": "a1"}),  # no mode: not a retrieval
        "[1]",
        "",
        json.dumps({"agent": "basis", "mode": "embedding"}),
    ]
    log.write_text("\n".join(lines) + "\n", encoding="utf-8")
    counts = paper_log.handbook_counts(log)
    assert counts["retrievals"] == 2 and counts["unreadable"] == 2
    assert counts["by_agent"] == {"a1": {"exact_only": 1}, "basis": {"embedding": 1}}
    log.write_bytes(b"\xff\xfe")
    assert "error" in paper_log.handbook_counts(log)


def stub_outcome():
    return types_ns(
        report="report.md", delivery=None, finished=True, source_notes=[],
        verification=types_ns(status="verified_front", front=[{"eval_id": 1}]),
    )


def test_f1_gets_its_own_limit_and_the_gate_closes_before_a3(
    tmp_path, chooser_hook, observer_hook, monkeypatch
):
    # review of the launcher, S2: F1's cold verification is limited from its own start,
    # and A3 (no HYSYS) runs after the gate has closed and the watchdog ended
    from sketch2sim.optim import pareto_run

    case = Case(tmp_path, budget=12)
    monkeypatch.setattr(pareto_run, "finish_nominal_search", lambda *a, **k: stub_outcome())
    agents, seen = StubAgents(), {}
    real = agents.tradeoff

    def tradeoff(folder, rows, base_case_id, ctx):
        seen["marker"], seen["events"] = case.marker.exists(), list(case.watchdog.events)
        return real(folder, rows, base_case_id, ctx)

    hooks = dataclasses.replace(agents.hooks(), write_tradeoff=tradeoff)
    code = case.run(
        arm="engine", agents=True, variables=None, agent_hooks=hooks,
        a4_hooks=StubA4().hooks(), verify_front=True,
    )
    assert code == 0 and seen["marker"] is False
    [(_, run_limit), (_, f1_limit), cancelled] = seen["events"]
    # F1's own minutes plus one evaluation's overrun at the run's restart limit (here the
    # session's defaults: 2 x 60 s and 3 restarts, 29 min; A-S1's review of 3 Dec, point 2)
    _, limit, step, most = rs.session_restart_defaults()
    overrun = rs.overrun_s(60.0, limit, step, most) / 60.0
    assert f1_limit == pytest.approx(60.0 * (rs.WATCH_F1_MIN + overrun)) and run_limit > 60.0 * 60
    assert cancelled == ("cancel", False)


def test_an_error_of_a3_or_of_the_counts_is_recorded_and_ends_only_a_try_of_record(
    tmp_path, chooser_hook, observer_hook
):
    # review of the launcher, S3: steps after HYSYS never turn a stored search into exit 5
    class Refusal(ValueError):
        pass

    def broken(*args):
        raise RuntimeError("a pin mismatch, as a stand-in")

    def refused(*args):
        raise Refusal("no verified point")

    def unreadable(log_dir):
        raise OSError("the call log cannot be read")

    for name, tradeoff, switch, code, a3 in [
        ("plain", broken, False, 0, {"source": None, "error": "RuntimeError: a pin mismatch, as a stand-in"}),
        ("record", broken, True, 11, None),
        ("refused", refused, True, 0, {"not_run": "no verified point"}),
    ]:
        case = Case(tmp_path / name, budget=12)
        hooks = dataclasses.replace(
            StubAgents().hooks(), write_tradeoff=tradeoff, summarize=unreadable, a3_input_error=Refusal
        )
        assert case.run(
            arm="engine", agents=True, variables=None, agent_hooks=hooks,
            a4_hooks=StubA4().hooks(), try_of_record=switch,
        ) == code
        agents = case.summary()["agents"]
        assert agents["summary"] == {"error": "OSError: the call log cannot be read"}
        if a3 is not None:
            assert agents["outcomes"]["A3"] == a3
        else:
            assert "A3 failed" in case.manifest()["invocations"][-1]["ended"]


def test_run_audit_never_raises(tmp_path):
    tree, run = tmp_path / "tree", tmp_path / "run"
    run.mkdir()
    write_tool(tree, "pass\n")

    def undecodable(*args, **kwargs):
        raise UnicodeDecodeError("utf-8", b"\xff", 0, 1, "invalid start byte")

    record = rs.run_audit(run, tree=tree, runner=undecodable)
    assert record["note"].startswith("audit failed: UnicodeDecodeError")


def test_a_hysys_left_behind_keeps_the_marker(tmp_path):
    # review of the launcher, B1: a HYSYS of the run that still runs at the end keeps the
    # marker; the protected files are compared all the same
    case = Case(tmp_path, budget=10)
    standin = h.StandIn()

    def stray(copy_path):  # a HYSYS that appears during the run and is not ended
        standin.backend.table.processes[424242] = fake.Entry(5, standin.backend.clock.now)

    standin.on_session = stray
    assert case.run(arm="random", standin=standin) == 5
    text = case.marker.read_text(encoding="utf-8")
    assert "HYSYS LEFT BEHIND" in text and "424242" in text
    ended = case.manifest()["invocations"][-1]
    assert "left behind" in ended["ended"] and ended["audit"]["note"].endswith("left behind")
    assert any(o.startswith("protected ") for o in case.output)  # the hashes compared


def test_left_behind_names_kept_ids_new_processes_and_an_unreadable_census():
    from sketch2sim.optim.hysys import processes as hp

    class Table:
        def __init__(self, running=(), fail=False):
            self.running, self.fail = running, fail

        def listed(self):
            if self.fail:
                raise hp.ProcessTableError("tasklist failed")
            return list(self.running)

        def entries(self, pids):
            return {p: fake.Entry(3, 1.0) for p in pids}

    kept = types_ns(own_pid=77)  # a session that could not end its own process
    assert rs.left_behind(Table([1, 2]), frozenset({1}), [kept, types_ns(own_pid=None)]) == [2, 77]
    assert rs.left_behind(Table([1]), frozenset({1}), []) == []
    assert rs.left_behind(Table(fail=True), frozenset(), [])[0].startswith(
        "the HYSYS processes could not be listed"
    )
    assert rs.left_behind(None, None, [kept]) == [77]


def test_the_screening_basis_is_written_before_a_stop_and_a_stored_base_row_without_it_is_named(tmp_path):
    # review of the launcher, S4
    basis = tmp_path / rs.SCREENING_BASIS
    written = []

    def write():
        written.append(1)
        basis.write_text("{}", encoding="utf-8")

    rs.screening_basis_step(costing="screening", basis_path=basis, served=False, failed=True, write=write)
    assert written == [1] and basis.is_file()  # an unsized base row: the basis first, then the stop
    rs.screening_basis_step(costing="screening", basis_path=basis, served=True, failed=False, write=write)
    assert written == [1]  # once
    basis.unlink()
    with pytest.raises(rs.AskHaochen, match="cannot be rebuilt from a stored row"):
        rs.screening_basis_step(costing="screening", basis_path=basis, served=True, failed=False, write=write)

    def undecided():
        raise RuntimeError("material classes are not decided yet")

    rs.screening_basis_step(costing="screening", basis_path=basis, served=False, failed=True, write=undecided)
    with pytest.raises(RuntimeError):  # a costed base row that decides no basis is an error
        rs.screening_basis_step(costing="screening", basis_path=basis, served=False, failed=False, write=undecided)
    rs.screening_basis_step(costing="injected", basis_path=basis, served=True, failed=False, write=undecided)


def test_a_handle_with_a_word_the_lookup_does_not_serve_is_refused_before_hysys():
    # review of the launcher, N3: column_energy_stream is a word of the plan, not of the lookup
    plan = pb.LookupPlan(
        lookup_names={"column_energy_stream": frozenset({"Q-cond"}), "stream": frozenset({"S1"})},
        column="Col",
    )
    variable = types_ns(id="v1", hysys_handle=types_ns(object="column_energy_stream", name="Q-cond"))
    parsed = types_ns(all_variables=lambda: [variable])
    assert rs._handle_problems(parsed, plan) == ["v1 (column_energy_stream 'Q-cond')"]


def test_a_tray_section_read_takes_its_column_before_the_last_slash():
    # amendment 169, 169.1, item 3 (a): the column of a tray_section name is the part before
    # its last "/", as E1's evaluator takes it (name.rpartition("/")); a made-up column whose
    # own name holds a slash
    plan = pb.LookupPlan(lookup_names={"stream": frozenset({"S1"})}, column="Made/up column")
    reads = {
        "costing": {
            "top": types_ns(object="tray_section", name="Made/up column/Main section"),
            "bare": types_ns(object="tray_section", name="Made/up column"),
        }
    }
    assert rs.unserved_reads(reads, plan) == ["costing.bare (tray_section 'Made/up column')"]
    variable = types_ns(
        id="v1", hysys_handle=types_ns(object="tray_section", name="Made/up column/Main section")
    )
    assert rs._handle_problems(types_ns(all_variables=lambda: [variable]), plan) == []


def test_a_column_spec_takes_its_column_as_the_evaluator_does():
    # amendment 170, 170.4: E1 reaches a column specification through a variable's handle
    # only (evaluator._resolve: the column's flowsheet by the handle's whole name, the spec
    # apart); a read of the word reaches nothing in E1; a made-up column whose own name holds
    # a slash
    plan = pb.LookupPlan(lookup_names={"stream": frozenset({"S1"})}, column="Made/up column")
    handles = [
        types_ns(id=vid, hysys_handle=types_ns(object="column_spec", name=name, spec="Made-up spec"))
        for vid, name in (("v1", "Made/up column"), ("v2", "Made/up column/Made-up spec"), ("v3", "Made"))
    ]
    assert rs._handle_problems(types_ns(all_variables=lambda: handles), plan) == [
        "v2 (column_spec 'Made/up column/Made-up spec')",
        "v3 (column_spec 'Made')",
    ]
    reads = {"costing": {"spec": types_ns(object="column_spec", name="Made/up column")}}
    assert rs.unserved_reads(reads, plan) == ["costing.spec (column_spec 'Made/up column')"]


def test_without_the_switch_a_fallback_is_listed_and_the_run_goes_on(
    tmp_path, chooser_hook, observer_hook
):
    case = Case(tmp_path, budget=12)
    agents = StubAgents(a1="fallback", a2="default")
    code = case.run(arm="engine", **agents_on(agents))
    assert code == 0
    outcomes = case.summary()["agents"]["outcomes"]
    assert outcomes["A1"]["source"] == "fallback" and outcomes["A2"]["source"] == "default"


def test_live_calls_need_the_agents_and_a_short_client_time_limit(
    tmp_path, chooser_hook, observer_hook
):
    case = Case(tmp_path)
    assert case.run(live_llm=True) == 2
    assert any("--live-llm needs --agents on" in o for o in case.output)
    agents = StubAgents()
    case.output.clear()
    assert case.run(agents=True, live_llm=True, agent_hooks=agents.hooks(timeout=3600.0)) == 2
    assert any("S2S_LLM_TIMEOUT=600" in o for o in case.output)
    assert agents.calls["A1"] == 0  # refused before A1
    on = agents_on(agents)
    on["agent_hooks"] = agents.hooks(timeout=600.0)
    assert case.run("ok", live_llm=True, dry_run=True, **on) == 0


def test_the_agents_need_the_engine_hook_and_b_s2s_modules(tmp_path, monkeypatch):
    import sys

    def no_hook(evaluate, rows, **kwargs):
        raise AssertionError("not reached")

    monkeypatch.setattr(rs, "engine_search", no_hook)
    case = Case(tmp_path)
    assert case.run(agents=True, variables=None, agent_hooks=StubAgents().hooks()) == 2
    assert any("takes no e4_chooser" in o for o in case.output)
    monkeypatch.setitem(sys.modules, "sketch2sim.optim.agents", None)
    case.output.clear()
    assert case.run(arm="random", agents=True, variables=None) == 2
    assert any("B-S2's agents are not on this tree" in o for o in case.output)


# -- step 7, part 2: A4's observer and the crash drill (stand-ins; no model call) ----------


def test_without_the_agents_or_a_drill_no_observer_is_made(tmp_path, observer_hook):
    case = Case(tmp_path, budget=10)
    a4 = StubA4()
    assert case.run(arm="random", a4_hooks=a4.hooks()) == 0
    assert a4.made == [] and a4.closed == []
    summary = case.summary()
    assert "a4" not in summary and summary["crash_drill"] is None
    assert not (case.search_dir() / "a4_events.jsonl").exists()
    assert case.manifest()["invocations"][-1]["launcher"]["a4_observer"] is False


@pytest.mark.parametrize("arm", ["random", "engine"])
def test_the_drill_alone_runs_the_observer_with_the_agents_off(tmp_path, observer_hook, arm):
    case = Case(tmp_path, budget=12)
    a4 = StubA4(marker=case.marker)
    standin = h.StandIn(fake.FakeHysys(post_kill="unavailable"))
    code = case.run(arm=arm, crash_drill_after=8, a4_hooks=a4.hooks(), standin=standin)
    assert code == 0, case.output
    folder = case.search_dir()
    # the observer, with A-S3's keywords; with the agents off A4 is never asked
    [made] = a4.made
    assert made["events_path"] == folder / "a4_events.jsonl"
    assert made["decide"] is None and made["stop_on_fallback"] is False
    assert made["drill"].after_rows == 8 and made["solve_budget"] == 12
    assert made["session"] is standin.sessions[0]
    searched = [v.id for v in made["variables"].variables if v.opposed_by]
    assert searched == [v["id"] for v in h.variables_json(held=HELD)["variables"] if v["opposed_by"]]
    rows = case.rows()
    assert made["view"](rows[0]) is rows[0] and a4.closed == [True]
    # the drill: one crash row, G1's restart reopened, its new process id in the marker
    crashed = [r for r in rows if any(e.get("event") == "crash" for e in r.get("g1_events") or [])]
    assert len(crashed) == 1 and len(a4.restarts) == 1
    assert a4.marker_text.count("- hysys_pid: ") == 2
    assert f"- hysys_pid: {a4.restarts[0]}" in a4.marker_text
    assert sum(r["origin"] in SEARCH_ORIGINS for r in rows) == 12  # the budget is reached
    # the record: the plan of the drill and A4's counts
    morris = sum(r["origin"] == "screening" for r in rows)
    plan = case.summary()["crash_drill"]
    assert plan == {  # amendment 146: the number as given; no middle third
        "after_rows": 8,
        "given": 8,
        "budget": 12,
        "base_rows": 1,
        "morris_rows": morris,
        "after_base_and_morris": 8 > 1 + morris,
    }
    assert (morris > 0) is (arm == "engine")
    assert case.manifest()["invocations"][-1]["launcher"]["crash_drill"] == plan
    counts = case.summary()["a4"]
    assert counts["drill"]["search_rows"] == 8 and counts["triggers"] == {"crash": 1}
    assert counts["not_asked"] == {"crash: agents off": 1} and counts["restarts_by_g1"] == 1
    assert counts["file_sha256"] == hashlib.sha256((folder / "a4_summary.json").read_bytes()).hexdigest()
    assert (
        "crash drill: after search row 8 of a budget of 12; the base row is row 1 and the Morris "
        f"rows end at row {1 + morris}; the drill's crash falls on row 9"
    ) in case.output


def test_a4s_stop_is_exit_10_and_the_same_command_resumes(tmp_path, observer_hook):
    case = Case(tmp_path, budget=10)
    a4 = StubA4(stop_at=4)
    code = case.run(arm="random", crash_drill_after=8, a4_hooks=a4.hooks())
    assert code == 10 and case.line()["exit"] == 10
    ended = case.manifest()["invocations"][-1]["ended"]
    assert ended == "stop: A4: stop chosen at the crash trigger: stand-in; resumable"
    assert a4.closed == [False]  # left by a stop: a trigger stays open for the resume
    assert case.summary()["exit"] == 10
    before = case.rows()
    assert sum(r["origin"] in SEARCH_ORIGINS for r in before) == 4
    assert case.run(arm="random", crash_drill_after=8, a4_hooks=StubA4().hooks()) == 0
    after = case.rows()
    assert after[: len(before)] == before
    assert sum(r["origin"] in SEARCH_ORIGINS for r in after) == 10


def test_the_drill_row_is_checked_before_a1_and_c0(tmp_path, observer_hook):
    case = Case(tmp_path, budget=12)
    a4 = StubA4()
    for row in (0, -1, True, 2.5, "init3", "18"):
        case.output.clear()
        assert case.run(crash_drill_after=row, a4_hooks=a4.hooks()) == 2
        assert any("--crash-drill-after is a whole number" in o for o in case.output)
    agents = StubAgents()
    case.output.clear()
    assert case.run(arm="random", crash_drill_after=12, **agents_on(agents, a4)) == 2
    assert any("at or past the solve budget (12)" in o for o in case.output)
    assert agents.calls["A1"] == 0 and not (case.runs / "cs4_s1_test").exists()
    assert a4.made == []
    case.output.clear()  # a drill before the Morris rows end: planned as given, with no note
    assert case.run("smoke", crash_drill_after=2, a4_hooks=a4.hooks(), dry_run=True) == 0
    assert not any("fails line 1 of A4's check" in o for o in case.output)  # amendment 146
    plan = case.manifest("smoke")["invocations"][-1]["launcher"]["crash_drill"]
    assert plan["after_rows"] == 2 and plan["given"] == 2 and not plan["after_base_and_morris"]


def test_a1s_refusal_of_its_inputs_is_exit_2(tmp_path, observer_hook):
    case = Case(tmp_path)
    agents = StubAgents()

    def refuse(base_folder, skeleton, ctx):
        raise ValueError("d0_record.json has no structure_operations")  # A1InputError's base

    on = agents_on(agents)
    on["agent_hooks"] = dataclasses.replace(agents.hooks(), propose_variables=refuse)
    standin = h.StandIn()
    assert case.run(arm="random", standin=standin, **on) == 2
    assert any(o == "refused: A1: d0_record.json has no structure_operations" for o in case.output)
    assert standin.sessions == [] and not (case.runs / "cs4_s1_test" / "variables.json").exists()


def test_the_stand_in_base_lists_the_operations_a1_checks(tmp_path):
    record = pb.check_folder(Case(tmp_path).base).d0_record
    kinds = {name: op["type"] for name, op in record["structure_operations"].items()}
    assert kinds[h.TEE] == "teeop" and {kinds[b] for b in h.BEDS} == {"pfreactorop"}


def test_the_drill_never_runs_on_a_test_base(tmp_path, observer_hook):
    case = Case(tmp_path)
    image = tmp_path / "frozen" / "drawing.png"
    image.parent.mkdir()
    image.write_bytes(b"SYNTHETIC frozen drawing")
    case.base = h.write_base(tmp_path, "test_kind_base", kind="test", image=image)
    standin = h.StandIn()
    assert case.run(crash_drill_after=5, a4_hooks=StubA4().hooks(), standin=standin) == 2
    assert any("never part of a test's run" in o for o in case.output)
    assert standin.sessions == []


def test_a4_needs_a_s3s_observer_on_this_tree(tmp_path, chooser_hook, monkeypatch):
    for name in ("A4Observer", "CrashDrill", "A4Stop"):
        monkeypatch.delattr(monitor, name, raising=False)
    case = Case(tmp_path)
    agents = StubAgents()
    assert case.run(agents=True, variables=None, agent_hooks=agents.hooks()) == 2
    assert any("A-S3's A4 observer is not on this tree" in o for o in case.output)
    case.output.clear()
    assert case.run(arm="random", crash_drill_after=5) == 2
    assert any("A-S3's A4 observer is not on this tree" in o for o in case.output)
    # injected A4 hooks, but a guarded_search without the observer keyword
    def no_observer(guard, evaluator, search, /, **kwargs):
        raise AssertionError("not reached")

    monkeypatch.setattr(monitor, "guarded_search", no_observer)
    case.output.clear()
    assert case.run(arm="random", crash_drill_after=5, a4_hooks=StubA4().hooks()) == 2
    assert any("takes no observer" in o for o in case.output)
    assert agents.calls["A1"] == 0


def test_each_new_hysys_pid_goes_into_the_marker(tmp_path, monkeypatch):
    case = Case(tmp_path, budget=10)
    standin = h.StandIn(fake.FakeHysys(post_kill="unavailable"))
    real_gate, real_close = gate.run_gate, rs.LightGate.close
    calls, texts = {"n": 0}, []

    def run_gate(**kwargs):
        if kwargs.get("outcome") is None:
            calls["n"] += 1
            if calls["n"] == 3:  # the gate's read of the third point (SYNTHETIC kill)
                backend = standin.backend
                backend.table.kill(backend.pid, backend.table.processes[backend.pid].started)
        return real_gate(**kwargs)

    def close(self, left_behind=()):
        texts.append(self.marker.read_text(encoding="utf-8"))
        return real_close(self, left_behind)

    monkeypatch.setattr(gate, "run_gate", run_gate)
    monkeypatch.setattr(rs.LightGate, "close", close)
    assert case.run(arm="random", standin=standin) == 0
    pids = [line for line in texts[0].splitlines() if line.startswith("- hysys_pid: ")]
    assert len(pids) == 2 and len(set(pids)) == 2  # the first start, then G1's restart


def test_the_command_line_takes_the_drill_row(tmp_path, capsys, monkeypatch):
    """A whole number, or the word init2 (amendment 146), which the plan works out after the
    variables are known: 2 + morris_r x (d + 1) for d searched variables (the stand-in's two at
    --morris-r 2: 8). Failing first: the command line took only a whole number."""
    monkeypatch.setattr(rs, "_default_engine", lambda *args, **kwargs: StandInEngine())
    case = Case(tmp_path)
    code = bench_main([
        "--base", str(case.base), "--variables", str(case.variables),
        "--workbook", str(case.workbook), "--run-folder", str(case.runs / "cli"),
        "--arm", "random", "--seed", "1", "--deadline-min", "5",
        "--crash-drill-after", "0", "--fork-root", str(tmp_path),
        "--marker", str(case.marker),
    ])
    assert code == 2
    assert "--crash-drill-after is a whole number of at least 1" in capsys.readouterr().out
    code = bench_main([
        "--base", str(case.base), "--variables", str(case.variables),
        "--workbook", str(case.workbook), "--run-folder", str(case.runs / "cli_init2"),
        "--arm", "engine", "--seed", "1", "--deadline-min", "5", "--dry-run",
        "--crash-drill-after", "init2", "--morris-r", "2", "--fork-root", str(tmp_path),
        "--marker", str(case.marker),
        "--protected", str(case.protected[0]), "--protected", str(case.protected[1]),
    ])
    assert code == 0, capsys.readouterr().out
    manifest = json.loads(
        (case.runs / "cli_init2" / "run_manifest.json").read_text(encoding="utf-8")
    )
    plan = manifest["invocations"][-1]["launcher"]["crash_drill"]
    assert plan["given"] == "init2" and plan["after_rows"] == 2 + 2 * (2 + 1) == 8


HELD_3 = ("purge", "H2_to_tol_fresh", "T101_P", "R101_V1", "R101_V2")
"""Held at initial: three searched variables (H101_Tout, T101_rec and E102_Tout)."""


def test_init2_works_the_drill_row_out_after_a1_and_the_start_carries_the_dry_runs_plan(
    tmp_path, observer_hook
):
    """Amendment 146: with ``--crash-drill-after init2`` the plan, made once the variables are
    known (after A1's answer, or its stored record on a start), holds the row after the initial
    design's first row, 2 + r x (d + 1): 18 for three searched variables at ``--morris-r 4``,
    with the word as ``given``, and the drill gets that number. The dry run and the start of one
    run folder give the same word, so their plans are equal, and item 1 of the record check
    finds nothing on the drill. Failing first: the launcher took only a whole number."""
    from sketch2sim.optim import record_check as rc

    case = Case(tmp_path, budget=30, held=HELD_3)
    a4 = StubA4(marker=case.marker)
    drill = dict(crash_drill_after="init2", optimizer={"morris_r": "4"}, a4_hooks=a4.hooks())
    assert case.run(dry_run=True, **drill) == rs.EXIT_DONE, case.output
    plan = {
        "after_rows": 18, "given": "init2", "budget": 30, "base_rows": 1, "morris_rows": 16,
        "after_base_and_morris": True,
    }
    assert case.manifest()["invocations"][-1]["launcher"]["crash_drill"] == plan
    assert (
        "crash drill: after search row 18 of a budget of 30 (init2: 2 + 4 x (3 + 1)); the base "
        "row is row 1 and the Morris rows end at row 17; the drill's crash falls on row 19"
    ) in case.output
    assert a4.made == []  # a dry run makes no observer
    standin = h.StandIn(fake.FakeHysys(post_kill="unavailable"))
    assert case.run(standin=standin, **drill) == rs.EXIT_DONE, case.output
    launchers = [i["launcher"] for i in case.manifest()["invocations"]]
    assert [x["crash_drill"] for x in launchers] == [plan, plan]
    assert [x["dry_run"] for x in launchers] == [True, False]
    [made] = a4.made
    assert made["drill"].after_rows == 18 and type(made["drill"].after_rows) is int
    assert case.summary()["a4"]["drill"]["search_rows"] == 18
    assert case.summary()["crash_drill"] == plan
    folder = rc.Folder(case.runs / "cs4_s1_test", "a4_events.jsonl")
    _, lines = rc._item1(folder, None, lambda args: (1, ""))  # item 1's own lines, no seam used
    assert not [x for x in lines if "crash_drill" in x or "crash-drill" in x], lines


def test_init2_is_refused_where_its_row_reaches_the_budget_or_the_arm_has_no_design(
    tmp_path, observer_hook
):
    """Amendment 146: the row that init2 gives is checked against the solve budget once it is
    worked out (exit 2, before the run folder's invocation begins), and a baseline arm, which has
    no initial design, refuses the word before A1 and C0. Failing first: the launcher took only
    a whole number, so both were refused for the wrong reason, and budget 19 not taken."""
    a4 = StubA4()
    drill = dict(crash_drill_after="init2", optimizer={"morris_r": "4"}, a4_hooks=a4.hooks())
    case = Case(tmp_path, budget=18, held=HELD_3)
    assert case.run(dry_run=True, **drill) == 2
    assert any(
        "--crash-drill-after init2: row 18 (init2: 2 + 4 x (3 + 1)) is at or past the solve "
        "budget (18)" in o for o in case.output
    ), case.output
    assert not (case.runs / "cs4_s1_test" / "run_manifest.json").exists()
    case.output.clear()
    assert case.run(arm="random", dry_run=True, **drill) == 2
    assert any(
        "--crash-drill-after init2: the initial design's rows are the engine arm's alone" in o
        for o in case.output
    ), case.output
    (tmp_path / "b19").mkdir()
    wide = Case(tmp_path / "b19", budget=19, held=HELD_3)
    assert wide.run(dry_run=True, **drill) == rs.EXIT_DONE, wide.output
    assert wide.manifest()["invocations"][-1]["launcher"]["crash_drill"]["after_rows"] == 18


@pytest.mark.skipif(
    not hasattr(monitor, "A4Observer"),
    reason="A-S3's observer is not on this tree (it is on the integration tree)",
)
@pytest.mark.parametrize("arm", ["random", "engine"])
def test_the_real_observer_runs_the_drill_on_the_fake(tmp_path, arm):
    case = Case(tmp_path, budget=12)
    standin = h.StandIn(fake.FakeHysys(post_kill="unavailable"))
    code = case.run(arm=arm, crash_drill_after=8, standin=standin)
    assert code == 0, case.output
    folder = case.search_dir()
    text = (folder / "a4_events.jsonl").read_text(encoding="utf-8")
    events = [json.loads(x) for x in text.splitlines() if x]
    [drill] = [e for e in events if e["event"] == "crash_drill"]
    assert drill["search_rows"] == 8
    rows = case.rows()
    crashed = [r for r in rows if any(e.get("event") == "crash" for e in r.get("g1_events") or [])]
    assert [r["eval_id"] for r in crashed] == [drill["before_eval_id"]]
    assert any(e["event"] == "not_asked" for e in events)  # the agents are off
    counts = case.summary()["a4"]
    assert counts["format"] == "a-s3-a4-summary-1" and counts["triggers"].get("crash") == 1
    assert counts["drill"]["before_eval_id"] == drill["before_eval_id"]
    assert sum(r["origin"] in SEARCH_ORIGINS for r in rows) == 12


# -- the deadline and the resume -------------------------------------------------------------


@pytest.mark.parametrize("arm", ["random", "engine"])
def test_the_deadline_stops_and_the_same_command_resumes(tmp_path, arm):
    case = Case(tmp_path, budget=10)
    ticks = itertools.count(0.0, 10.0)  # every wall reading is 10 s later
    code = case.run(arm=arm, wall=lambda: next(ticks), deadline_min=2.0)
    assert code == 6 and case.line()["exit"] == 6
    first = case.rows()
    assert 0 < len(first) < 10
    ended = case.manifest()["invocations"][-1]["ended"]
    assert "deadline" in ended and "resumable" in ended
    assert not case.marker.exists()
    assert case.run(arm=arm) == 0  # the same command, a fresh wall
    rows = case.rows()
    assert rows[: len(first)] == first  # nothing paid twice, nothing rewritten
    search = [r for r in rows if r["origin"] in SEARCH_ORIGINS]
    assert len({json.dumps(r["x"], sort_keys=True) for r in search}) == len(search) <= 10
    if arm == "random":
        assert len(search) == len(rows) == 10
    paper = case.paper()
    assert sorted(p["eval_id"] for p in paper) == sorted(r["eval_id"] for r in rows)
    invocations = case.manifest()["invocations"]
    assert len(invocations) == 2 and invocations[-1]["ended"].startswith("done:")


# -- an unsized point is a failed point (Haochen, 1 Dec 20:12) -------------------------------


@pytest.mark.parametrize("arm", ["engine", "random"])
def test_an_unsized_point_is_a_failed_point_and_is_reported(tmp_path, arm):
    case = Case(tmp_path, budget=12)
    engine = StandInEngine(unsized=lambda call: call == 4)  # one point of twelve
    code = case.run(arm=arm, engine=engine)
    if arm == "engine":
        # Without E1's own marking (A-S2's 04d7967 marks only for its screening engine,
        # not for this stand-in engine) the search runs through, but F1 replays the
        # Morris report from E1's raw ledger, where the point is converged, while the
        # engine saw it failed; F1 refuses and the launcher says so with exit 9. With
        # E1's marking F1 passes: the next test.
        assert code == 9 and "Morris report differs" in case.line()["front"]["error"]
    else:
        assert code == 0, case.output
    rows = case.rows()
    raw = [r for r in rows if r["gate"]["status"] == "ok" and r["metrics"]["capex_MUSD"] is None]
    assert len(raw) == 1  # E1's ledger keeps what E1 measured: converged, no CapEx
    assert "missing: E-102: area: a SYNTHETIC sizing gap" in raw[0]["e2_flags"]["capex_MUSD"]
    paper = {p["eval_id"]: p for p in case.paper()}
    line = paper[raw[0]["eval_id"]]
    assert line["failure_class"] == "sizing_failed" and line["converged"] is False
    assert line["feasible"] is False and line["capex_MUSD"] is None
    assert line["failure_reasons"] == ["missing: E-102: area: a SYNTHETIC sizing gap"]
    summary = case.summary()
    assert summary["sizing_failed"] == 1 and summary["exit"] == code
    assert summary["sizing_failed_share"] == pytest.approx(1 / summary["rows"])


@pytest.mark.skipif(
    not hasattr(rs.e1.Evaluator, "_sizing_outcome"),
    reason="A-S2's E1 marking (04d7967) is not on this tree: it is on int-e1-1 and after merge 1",
)
def test_with_e1s_marking_f1_replays_a_sizing_failure_inside_the_morris_rows(tmp_path, monkeypatch):
    """Amendment 6, the list "A-S2", item 3: the check A-S1 runs on the merged tree. E1's
    rule-4 marking runs for A-S2's screening engine only; here it is switched on for the
    stand-in engine, so that E1 itself stores the unsized point as failed."""
    real_init = rs.e1.Evaluator.__init__

    def init(self, *args, **kwargs):
        real_init(self, *args, **kwargs)
        self._screening = True  # as E1 sets it for A-S2's screening MetricsEngine

    monkeypatch.setattr(rs.e1.Evaluator, "__init__", init)
    case = Case(tmp_path, budget=12)
    engine = StandInEngine(unsized=lambda call: call == 4)  # inside the Morris rows
    code = case.run(arm="engine", engine=engine)
    assert code == 0, case.output
    rows = case.rows()
    [failed] = [r for r in rows if r["gate"].get("failure_label") == "sizing_failed"]
    assert failed["origin"] == "screening" and failed["gate"]["status"] == "failed"
    reasons = failed["gate"]["sizing_failure"]["reasons"]
    assert "missing: E-102: area: a SYNTHETIC sizing gap" in reasons
    summary = case.summary()
    assert summary["front"]["verification"] is not None and "error" not in summary["front"]
    assert summary["sizing_failed"] == 1
    line = {p["eval_id"]: p for p in case.paper()}[failed["eval_id"]]
    assert line["failure_class"] == "sizing_failed" and line["failure_reasons"] == reasons


def test_the_engine_view_keeps_e1s_row_and_adds_the_reasons():
    row = {
        "eval_id": 3,
        "origin": "screening",
        "gate": {"status": "ok", "failure_label": None},
        "metrics": {"capex_MUSD": None, "opex_MUSD_y": 1.0, "co2e_kg_t": 2.0},
        "e2_breakdown": {"capex_by_unit_MUSD": None, "capex_gaps": ["T-101: diameter"]},
        "e2_flags": [{"unit": "C-101", "flag": "priced_at_curve_edge_below"}],
    }
    view = rs.engine_view(row)
    assert row["gate"] == {"status": "ok", "failure_label": None}  # not changed
    assert view["gate"] == {"status": "failed", "failure_label": "sizing_failed"}
    assert view["costing_failure"]["e1_gate_status"] == "ok"
    assert view["costing_failure"]["reasons"][0] == "T-101: diameter"
    assert "priced_at_curve_edge_below" in view["costing_failure"]["reasons"][1]
    costed = {**row, "metrics": {**row["metrics"], "capex_MUSD": 3.0}}
    assert rs.engine_view(costed) is costed
    failed = {**row, "gate": {"status": "failed", "failure_label": "column_cap"}}
    assert rs.engine_view(failed) is failed  # a stage-1 failure stays as it is


def test_the_engine_view_reads_the_metrics_engines_flag_form():
    row = {
        "eval_id": 4,
        "origin": "init",
        "gate": {"status": "ok", "failure_label": None},
        "metrics": {"capex_MUSD": None},
        "e2_flags": {
            "capex_MUSD": ["CapEx, study estimate", "missing: H-101: duty above the curve"],
            "recovery": ["not computed"],
        },
    }
    assert rs.engine_view(row)["costing_failure"]["reasons"] == [
        "missing: H-101: duty above the curve"
    ]


def test_the_default_engine_passes_the_base_folders_bed_volumes(monkeypatch):
    # A-S2's request of 2 Dec, 15:01: base_bed_volumes_m3 from the base folder's physical.json
    import sys
    import types

    import sketch2sim.optim as optim_package
    from sketch2sim.optim import cost_engine

    calls = {}

    class Recorder:
        def __init__(self, *, settings, plan, cost_table=None, costing_scope=None,
                     material_classes=None, base_bed_volumes_m3=None):
            calls["engine"] = {"base_bed_volumes_m3": base_bed_volumes_m3, "costing_scope": costing_scope}

    def base_bed_volumes(physical):
        return {b["hysys_name"]: b["volume_m3"] for b in physical["beds"] if "volume_m3" in b}

    fake_module = types.SimpleNamespace(
        units_from_d0=lambda record: "units", build_cost_table=lambda units, **kwargs: "table",
        utilities_from_manifest=lambda manifest: ({}, {}),
        base_bed_volumes=base_bed_volumes,
    )
    monkeypatch.setattr(cost_engine, "MetricsEngine", Recorder)
    monkeypatch.delattr(optim_package, "screening_sizing", raising=False)
    monkeypatch.setitem(sys.modules, "sketch2sim.optim.screening_sizing", fake_module)
    chain = types.SimpleNamespace(
        d0_record={}, manifest={}, physical={"beds": [{"hysys_name": "Bed 1", "volume_m3": 31.0}, {"hysys_name": "Bed 2"}]}
    )
    rs._default_engine({"sha256": "s"}, "plan", chain)
    assert calls["engine"] == {"base_bed_volumes_m3": {"Bed 1": 31.0}, "costing_scope": "screening"}
    bench = types.SimpleNamespace(d0_record={}, manifest={}, physical={"beds": [{"hysys_name": "Bed 1"}]})
    rs._default_engine({"sha256": "s"}, "plan", bench)  # no volume in the folder: no keyword
    assert calls["engine"]["base_bed_volumes_m3"] is None

    class Older:  # an engine of a tree before A-S2's change
        def __init__(self, *, settings, plan, cost_table=None, costing_scope=None, material_classes=None):
            calls["engine"] = "older"

    monkeypatch.setattr(cost_engine, "MetricsEngine", Older)
    with pytest.raises(rs._Refused, match="cannot take them"):
        rs._default_engine({"sha256": "s"}, "plan", chain)
    rs._default_engine({"sha256": "s"}, "plan", bench)  # the bench base still runs there
    assert calls["engine"] == "older"
    monkeypatch.setattr(cost_engine, "MetricsEngine", Recorder)
    del fake_module.base_bed_volumes  # a tree without A-S2's reader
    with pytest.raises(rs._Refused, match="cannot take them"):
        rs._default_engine({"sha256": "s"}, "plan", chain)


CHOSEN = ({"SYNTHETIC-H": "LP Steam"}, {"SYNTHETIC-H": "Fired Heat"})
"""A stand-in of A-S2's utilities_from_manifest: the manifest's utilities and provisional tags."""


def test_the_default_engine_is_a_s2s_screening_factory(tmp_path, monkeypatch):
    import sys
    import types

    import sketch2sim.optim as optim_package
    from sketch2sim.optim import cost_engine

    base = pb.check_folder(h.write_base(tmp_path))
    calls = {}
    fake_module = types.SimpleNamespace(
        units_from_d0=lambda record: calls.setdefault("units", record) and "units",
        build_cost_table=lambda units, **kwargs: calls.setdefault("table", (units, kwargs)) and "table",
        utilities_from_manifest=lambda manifest: calls.setdefault("manifest", manifest) and CHOSEN,
    )

    class Recorder:
        def __init__(self, **kwargs):
            calls["engine"] = kwargs

    monkeypatch.setattr(cost_engine, "MetricsEngine", Recorder)
    monkeypatch.delattr(optim_package, "screening_sizing", raising=False)
    monkeypatch.setitem(sys.modules, "sketch2sim.optim.screening_sizing", fake_module)
    rs._default_engine({"sha256": "s"}, "the plan", base)
    assert calls["units"] == base.d0_record and calls["manifest"] == base.manifest
    assert calls["table"] == ("units", {"utilities": CHOSEN[0], "provisional": CHOSEN[1]})
    assert calls["engine"] == {
        "settings": {"sha256": "s"},
        "plan": "the plan",
        "cost_table": "table",
        "costing_scope": "screening",
    }
    with pytest.raises(rs._Refused, match="--costing is one of screening, not 'strict'"):
        rs._default_engine({"sha256": "s"}, "the plan", base, costing="strict")
    monkeypatch.setitem(sys.modules, "sketch2sim.optim.screening_sizing", None)
    with pytest.raises(rs._Refused, match="screening_sizing"):
        rs._default_engine({"sha256": "s"}, "the plan", base)


def test_a_screening_run_without_the_screening_code_is_refused(tmp_path, monkeypatch):
    import sys

    import sketch2sim.optim as optim_package

    monkeypatch.delattr(optim_package, "screening_sizing", raising=False)
    monkeypatch.setitem(sys.modules, "sketch2sim.optim.screening_sizing", None)
    case = Case(tmp_path)
    assert case.run(make_engine=None, arm="random") == 2
    assert "screening_sizing" in case.manifest()["invocations"][-1]["ended"]
    assert case.run("other", make_engine=None, arm="random", costing="cheap") == 2


def test_more_than_one_unsized_point_in_ten_stops_and_asks(tmp_path):
    case = Case(tmp_path, budget=20)
    engine = StandInEngine(unsized=lambda call: call > 1)  # every point after the base
    assert case.run(arm="random", engine=engine) == 8
    assert "could not be costed" in case.manifest()["invocations"][-1]["ended"]
    summary = case.summary()
    assert summary["exit"] == 8 and summary["rows"] == 10  # stopped at ten search rows
    assert summary["sizing_failed"] == 9
    assert not case.marker.exists()


# -- E1's plausibility bound in the run's record (amendment 47; 49.5, item 5) -----------------

BOUND_ON_THIS_TREE = hasattr(rs.e1, "energy_bound_record")
NO_BOUND = "A-S2's plausibility bound (amendment 47) is not on this tree: it is on A-S2's branch"


@pytest.mark.skipif(not BOUND_ON_THIS_TREE, reason=NO_BOUND)
@pytest.mark.parametrize("arm", ["engine", "random"])
def test_the_summary_holds_e1s_record_of_the_plausibility_bound(tmp_path, arm):
    """A-S2's request (amendment 47, 47.2, items 4 and 5; 49.5, item 5): the run's summary holds
    ``e1.energy_bound_record`` of the ledger's rows and the run's base case. So the run's record
    counts the ``implausible_energy`` rows on their own (the one-in-ten stop counts
    ``sizing_failed`` only) and says whether the bound was on. Failing first: before the
    launcher's line the summary has no key ``energy_bound``."""
    case = Case(tmp_path, budget=12)
    engine = StandInEngine(energy_scale=lambda call: 1000.0 if call == 4 else 1.0)  # one point of twelve
    code = case.run(arm=arm, engine=engine)
    assert code == rs.EXIT_DONE, case.output
    rows = case.rows()
    [base] = [r for r in rows if r["origin"] == "base"]
    failed = [r for r in rows if r["gate"].get("failure_label") == rs.e1.IMPLAUSIBLE_ENERGY]
    assert len(failed) == 1 and failed[0]["origin"] in SEARCH_ORIGINS
    summary = case.summary()
    record = summary["energy_bound"]
    assert record == rs.e1.energy_bound_record(rows, base["base_case_id"])
    assert record["on"] is True and record["off_reason"] is None
    assert record["base_eval_id"] == base["eval_id"]
    assert record["failed"] == record["failed_search_rows"] == 1
    assert record["failed_eval_ids"] == [failed[0]["eval_id"]]
    assert summary["sizing_failed"] == 0  # the one-in-ten stop's count leaves the bound's rows out


@pytest.mark.skipif(not BOUND_ON_THIS_TREE, reason=NO_BOUND)
def test_the_summary_says_when_the_plausibility_bound_was_off(tmp_path):
    """The bound is off when the base row has no energy use (amendment 47, 47.2, item 5). The
    run's record says so, and no row fails by the bound, however large its energy."""
    case = Case(tmp_path, budget=12)
    engine = StandInEngine(energy_scale=lambda call: 0.0 if call == 1 else 1000.0)  # call 1: the base row
    assert case.run(arm="engine", engine=engine) == rs.EXIT_DONE, case.output
    rows = case.rows()
    [base] = [r for r in rows if r["origin"] == "base"]
    record = case.summary()["energy_bound"]
    assert record == rs.e1.energy_bound_record(rows, base["base_case_id"])
    assert record["on"] is False and record["off_reason"] == rs.e1.ENERGY_BOUND_OFF_NO_ENERGY
    assert record["failed"] == 0 and record["failed_eval_ids"] == []
    assert not any(r["gate"].get("failure_label") == rs.e1.IMPLAUSIBLE_ENERGY for r in rows)


# -- the error exits --------------------------------------------------------------------------


def test_a_named_objective_gap_is_the_engines_objective_missing_exit_5(tmp_path):
    case = Case(tmp_path)
    engine = StandInEngine(missing={"capex_MUSD": ("a test gap",)})
    assert case.run(arm="engine", engine=engine) == 5
    ended = case.manifest()["invocations"][-1]["ended"]
    assert ended.startswith("error exit:") and "ObjectiveMissing" in ended
    assert engine.calls == 0 and not case.marker.exists()


def test_a_kill_mid_run_gives_a_restart_in_the_paper_ledger(tmp_path, monkeypatch):
    case = Case(tmp_path, budget=10)
    standin = h.StandIn(fake.FakeHysys(post_kill="unavailable"))
    real = gate.run_gate
    calls = {"n": 0}

    def run_gate(**kwargs):
        if kwargs.get("outcome") is None:
            calls["n"] += 1
            if calls["n"] == 3:  # the gate's read of the third point (SYNTHETIC kill)
                backend = standin.backend
                backend.table.kill(backend.pid, backend.table.processes[backend.pid].started)
        return real(**kwargs)

    monkeypatch.setattr(gate, "run_gate", run_gate)
    assert case.run(arm="random", standin=standin) == 0
    paper = case.paper()
    assert sum(p["restarts"] for p in paper) >= 1
    assert case.summary()["restarts"] >= 1
    killed = [p for p in paper if p["restarts"]]
    assert killed[0]["failure_class"] == "com_error"


def test_a_changed_protected_file_is_exit_5_with_a_stop_line(tmp_path):
    case = Case(tmp_path, budget=10)

    def change(copy_path):
        case.protected[0].write_bytes(b"changed while HYSYS ran")

    assert case.run(arm="random", standin=h.StandIn(on_session=change)) == 5
    assert any("CHANGED" in o for o in case.output)
    assert "STOP" in case.note.read_text(encoding="utf-8")
    assert not case.marker.exists()
    # the run's own record says why it stopped (A-S3's review of H1's path, point 2)
    ended = case.manifest()["invocations"][-1]["ended"]
    assert ended.startswith("STOP: protected file hash changed: ") and case.protected[0].name in ended
    assert case.audits == []  # "stop all work": no audit after a STOP
    assert case.manifest()["invocations"][-1]["audit"]["note"] == "not run: a protected file changed (STOP)"


def test_the_launcher_audits_its_run_folder_at_its_end_after_hysys(tmp_path):
    # STRUCTURE.md section 12, point 9, agreed with P-S1: every search run folder its own audit
    case = Case(tmp_path, budget=10)
    assert case.run(arm="random") == 0
    assert case.audits == [(case.runs / "cs4_s1_test", False)]  # once, the marker already gone
    record = {"ran": False, "note": "stand-in audit"}
    assert case.manifest()["invocations"][-1]["audit"] == record
    assert case.summary()["audit"] == record


def write_tool(tree, body):
    tool = tree / "tools" / "paper" / "audit_no_cs4.py"
    tool.parent.mkdir(parents=True)
    tool.write_text(body, encoding="utf-8")
    return tool


def test_run_audit_runs_the_tree_s_tool_as_a_child_and_records_its_file(tmp_path):
    tree, run = tmp_path / "tree", tmp_path / "runs" / "search_1"
    run.mkdir(parents=True)
    write_tool(tree, (
        "import json, os, sys\n"
        "out = os.path.join(sys.argv[sys.argv.index('--run-folder') + 1], 'audit')\n"
        "os.makedirs(out, exist_ok=True)\n"
        "json.dump({'hits': 0, 'pythonpath': os.environ.get('PYTHONPATH')},"
        " open(os.path.join(out, 'no_cs4_audit.json'), 'w'))\n"
        "print('audited')\n"
        "sys.exit(0)\n"
    ))
    record = rs.run_audit(run, tree=tree, output=tmp_path / "audit_output.txt")
    assert record["ran"] is True and record["exit"] == 0
    audit = run / "audit" / "no_cs4_audit.json"
    assert record["file"] == str(audit) and record["sha256"] == hashlib.sha256(audit.read_bytes()).hexdigest()
    assert json.loads(audit.read_text(encoding="utf-8"))["pythonpath"] == str(tree)
    assert (tmp_path / "audit_output.txt").read_text(encoding="utf-8").strip() == "audited"
    assert record["tool_sha256"] == hashlib.sha256((tree / rs.AUDIT_TOOL).read_bytes()).hexdigest()


def test_run_audit_records_a_missing_tool_a_failure_and_its_time_limit(tmp_path):
    import subprocess

    tree, run = tmp_path / "tree", tmp_path / "run"
    run.mkdir()
    assert rs.run_audit(run, tree=tree) == {
        "tool": str(tree / rs.AUDIT_TOOL), "limit_s": rs.AUDIT_LIMIT_S,
        "ran": False, "note": "no audit tool on this tree",
    }
    write_tool(tree, "import sys\nsys.exit(1)\n")
    hits = rs.run_audit(run, tree=tree)
    assert hits["ran"] is True and hits["exit"] == 1 and hits["file"] is None  # judged by record_check

    def slow(*args, **kwargs):
        raise subprocess.TimeoutExpired(args[0], kwargs["timeout"])

    late = rs.run_audit(run, tree=tree, limit_s=5.0, runner=slow)
    assert late["ran"] is True and late["exit"] is None and late["note"] == "no result within 5.0 s"

    def broken(*args, **kwargs):
        raise OSError("no such interpreter")

    assert rs.run_audit(run, tree=tree, runner=broken)["note"].startswith("not started: OSError")


@pytest.mark.parametrize("folder", ["notes_A", "notes_B"])
def test_a_foreign_marker_refuses_before_c0_and_hysys(tmp_path, folder):
    case = Case(tmp_path)
    holder = case.marker.parent.parent / folder
    holder.mkdir(parents=True)
    (holder / "HYSYS_IN_USE_B-S1.md").write_text("B-S1 holds HYSYS", encoding="utf-8")
    standin = h.StandIn()
    assert case.run(standin=standin) == 5
    assert standin.sessions == []  # no HYSYS started
    assert any("another run holds HYSYS" in o for o in case.output)
    assert not (case.runs / "cs4_s1_test").exists()  # C0 wrote nothing


def test_the_light_gate_closes_fail_safe(tmp_path, monkeypatch):
    case = Case(tmp_path)
    output = []
    gate_ = rs.LightGate(
        case.marker, case.protected, stream="A-S1", command="test", deadline="d",
        echo=output.append, progress_note=case.note,
    )
    gate_.check()
    gate_.write()
    real = rs._sha256

    def locked(path):
        if Path(path) == case.protected[0]:
            raise PermissionError("locked by another process")
        return real(path)

    monkeypatch.setattr(rs, "_sha256", locked)
    assert gate_.close() == [str(case.protected[0])]  # unreadable counts as CHANGED
    assert not case.marker.exists()
    assert "STOP" in case.note.read_text(encoding="utf-8")
    assert any("unreadable (PermissionError)" in o for o in output)


def test_protected_files_are_found_once_each_and_fork_never_guessed(tmp_path, monkeypatch):
    results = tmp_path / "tools" / "probes" / "results"
    results.mkdir(parents=True)
    (results / rs.PROTECTED_NAMES[0]).write_bytes(b"x")
    with pytest.raises(rs._Refused, match="found 0 times"):
        rs.default_protected(tmp_path)

    def no_git(*args, **kwargs):
        raise OSError("no git")

    monkeypatch.setattr(rs.subprocess, "run", no_git)
    with pytest.raises(rs._Refused, match="--fork-root"):
        rs.fork_root()


def test_the_arm_is_pinned_to_its_search_folder(tmp_path):
    case = Case(tmp_path, budget=10)
    assert case.run(arm="random") == 0
    assert case.run(arm="lhs") == 4  # same run folder, same seed: another arm is refused
    assert "this search folder was run with" in case.manifest()["invocations"][-1]["ended"]


def test_no_cold_verification_starts_after_the_deadline(tmp_path, monkeypatch):
    case = Case(tmp_path, budget=10)
    clock = {"t": 0.0}
    real = rs.engine_search

    def search_then_late(*args, **kwargs):
        result = real(*args, **kwargs)
        clock["t"] = 1e9  # the search ends past the wall deadline
        return result

    monkeypatch.setattr(rs, "engine_search", search_then_late)
    standin = h.StandIn()
    code = case.run(arm="engine", standin=standin, verify_front=True, wall=lambda: clock["t"])
    assert code == 6 and len(standin.sessions) == 1  # no second HYSYS
    assert "before the cold verification" in case.manifest()["invocations"][-1]["ended"]


@pytest.mark.parametrize("verify", [False, True])
def test_a_failed_f1_is_exit_9_in_both_modes(tmp_path, monkeypatch, verify):
    from sketch2sim.optim import pareto_run

    def broken(*args, **kwargs):
        raise ValueError("a synthetic F1 failure")

    monkeypatch.setattr(pareto_run, "finish_nominal_search", broken)
    case = Case(tmp_path, budget=10)
    assert case.run(arm="engine", verify_front=verify) == 9
    assert case.line()["front"] == {"verification": None, "error": "a synthetic F1 failure"}
    assert case.manifest()["invocations"][-1]["ended"].startswith("stop: F1/F2 failed")


def test_a_restart_that_hysys_refuses_in_f1_ends_9_and_the_same_command_continues(
    short_tmp_path, monkeypatch
):
    """The advising session's ruling on A-S1_f1_restart_limit/ (its second order of 5 Dec,
    about 19:17 UTC, item 2): the launcher with the real F1 and its cold verification on the
    stand-in (the flat base, with the initial design rule; each verified save writes its
    file, as the stand-in keeps a case in memory). The session refuses the restart for F1's
    third verify (RestartLimit): the run ends 9 and not 5, its invocation's ended names F1's
    own stop, the JSON line's front has no verification, and the two verify rows before it
    stay. The same command again, with a session that solves, ends 0 with a delivered front,
    adds no search row and solves only the subjects that had no verify row. Failing first:
    the error exit restart_limit, exit 5."""
    from sketch2sim.optim import evaluator as e1
    from sketch2sim.optim.hysys import RestartLimit

    tmp_path = short_tmp_path
    backend = fake.FakeHysys()
    real_save = backend.save

    def save(path, case_object):
        real_save(path, case_object)
        target = Path(path)
        if target.parent.name == "verified":
            data = b"SYNTHETIC verified case " + target.name.encode("ascii")
            target.write_bytes(data)

    real_evaluate = e1.Evaluator.evaluate
    asked = []
    refuse = [3]  # the verify that meets the limit; emptied for the second start

    def evaluate(self, request, *args, **kwargs):
        if request.origin == "verify":
            asked.append(request.verifies)
            if refuse and len(asked) == refuse[0]:
                raise RestartLimit("12 consecutive restarts with no completed solve")
        return real_evaluate(self, request, *args, **kwargs)

    monkeypatch.setattr(backend, "save", save)
    monkeypatch.setattr(e1.Evaluator, "evaluate", evaluate)
    case = Case(tmp_path, budget=60)
    case.base = h.write_flat_base(tmp_path)
    case.variables = tmp_path / "flat_variables.json"
    case.variables.write_text(
        json.dumps(h.flat_variables_json(held=("T101_P",))), encoding="utf-8"
    )
    start = dict(arm="engine", verify_front=True, init_rule=True)
    assert case.run(standin=h.StandIn(backend), **start) == 9, case.output
    assert case.line()["front"]["verification"] is None
    ended = case.manifest()["invocations"][-1]["ended"]
    assert ended.startswith(
        "stop: F1/F2 failed: F1 stopped at the session's restart limit"
    ), ended
    first = [r for r in case.rows() if r["origin"] == "verify"]
    assert [r["verifies"] for r in first] == asked[:2] and len(asked) == 3
    refused = asked[2]  # no row: its solve never began
    search_rows = [r for r in case.rows() if r["origin"] != "verify"]
    refuse.clear()
    asked.clear()
    assert case.run(standin=h.StandIn(backend), **start) == 0, case.output
    assert case.line()["exit"] == 0
    front = case.summary()["front"]
    assert front["verification"] == "verified_front" and front["verified_points"] >= 1
    assert isinstance(front["counts"], dict)  # the delivery was written
    rows = case.rows()
    assert [r for r in rows if r["origin"] != "verify"] == search_rows
    verifies = [r for r in rows if r["origin"] == "verify"]
    assert verifies[: len(first)] == first
    second = verifies[len(first) :]
    assert second and [r["verifies"] for r in second] == asked
    assert refused in asked
    assert not {r["verifies"] for r in second} & {r["verifies"] for r in first}


def test_an_error_exit_of_f1s_guard_stands_over_its_f1_failure(tmp_path, monkeypatch):
    """The advising session's ruling on A-S1_f1_restart_limit/ (its second order of 5 Dec,
    about 19:17 UTC, item 3): F1 fails with its own error and the guard's cleanup then
    cannot close F1's Evaluator. The guard has recorded the error exit, and F1's failure no
    longer turns it into a stop: the run ends 5 and its invocation's ended starts with
    "error exit". Failing first: exit 9, ended "stop: F1/F2 failed"."""
    from sketch2sim.optim import evaluator as e1
    from sketch2sim.optim import pareto_run
    from sketch2sim.optim.pareto_verification import VerificationError

    in_f1 = []

    def broken(*args, **kwargs):
        in_f1.append(True)
        raise VerificationError("a synthetic F1 stop")

    real_close = e1.Evaluator.close

    def close(self, *args, **kwargs):
        real_close(self, *args, **kwargs)
        if in_f1:
            raise RuntimeError("a synthetic failure to close F1's Evaluator")

    monkeypatch.setattr(pareto_run, "finish_nominal_search", broken)
    monkeypatch.setattr(e1.Evaluator, "close", close)
    case = Case(tmp_path, budget=10)
    assert case.run(arm="engine", verify_front=True) == 5, case.output
    assert in_f1 and case.line()["exit"] == 5
    ended = case.manifest()["invocations"][-1]["ended"]
    assert ended.startswith("error exit"), ended
    assert "could not be closed" in ended


def test_a_save_that_wrote_no_file_in_f1_ends_0_and_a_second_start_solves_nothing(
    short_tmp_path, monkeypatch
):
    """Amendment 180, 180.5, item 1 (c): the launcher with the real F1 and its cold
    verification on the stand-in (the flat base, with the initial design rule, so that F1
    has its 20 pairs and verifies). The stand-in keeps a case in memory and writes no file,
    so here each verify save writes a file but the first, which returns and writes nothing
    (machine B's save of 5 Dec). The run ends with exit 0 and a verified front, front.counts
    names one subject as verify_unsaved, and the record of unsaved cases holds one line for
    it; a second start of the same command ends 0, solves nothing (no new row in the ledger)
    and writes no second line. Failing first: F1 stopped with "lacks its saved case", exit 9."""
    tmp_path = short_tmp_path
    backend = fake.FakeHysys()
    real_save = backend.save
    lost = []

    def save(path, case_object):
        real_save(path, case_object)
        target = Path(path)
        if target.parent.name == "verified":
            if lost:
                data = b"SYNTHETIC verified case " + target.name.encode("ascii")
                target.write_bytes(data)
            else:
                lost.append(target.name)  # the save returned and wrote no file

    monkeypatch.setattr(backend, "save", save)
    case = Case(tmp_path, budget=60)
    case.base = h.write_flat_base(tmp_path)
    case.variables = tmp_path / "flat_variables.json"
    case.variables.write_text(
        json.dumps(h.flat_variables_json(held=("T101_P",))), encoding="utf-8"
    )
    start = dict(arm="engine", verify_front=True, init_rule=True)
    assert case.run(standin=h.StandIn(backend), **start) == 0, case.output
    front = case.summary()["front"]
    assert front["verification"] == "verified_front" and front["verified_points"] >= 1
    assert front["counts"]["not_delivered_by_disposition"].get("verify_unsaved") == 1
    record = case.search_dir() / "verified_unsaved.jsonl"
    [line] = record.read_text(encoding="utf-8").splitlines()
    assert json.loads(line)["case"] == f"verified/{lost[0]}"
    rows = case.rows()
    assert case.run(standin=h.StandIn(backend), **start) == 0, case.output
    assert case.summary()["front"]["verification"] == "verified_front"
    assert case.rows() == rows
    assert record.read_text(encoding="utf-8").splitlines() == [line]
    assert len(lost) == 1


def test_an_unexpected_error_records_its_end_and_its_line(tmp_path, monkeypatch):
    def broken(*args, **kwargs):
        raise RuntimeError("a synthetic failure")

    monkeypatch.setattr(rs.e1, "search_identity", broken)  # called after C0 began
    case = Case(tmp_path)
    assert case.run(arm="random") == 5
    assert case.line()["exit"] == 5
    ended = case.manifest()["invocations"][-1]["ended"]
    assert ended.startswith("error exit: launcher: RuntimeError: a synthetic failure")


def test_a_handle_the_lookup_does_not_serve_refuses_before_c0(tmp_path):
    case = Case(tmp_path)
    lookup = h.lookup_json()
    lookup["names"]["stream"].remove("Heated Feed")  # H101_Tout's handle
    other = h.write_base(tmp_path, "other_base", lookup=lookup)
    assert case.run(base=other) == 2
    assert any("H101_Tout" in o for o in case.output)
    assert not (case.runs / "cs4_s1_test").exists()


def test_the_copy_session_opens_only_an_unchanged_copy(tmp_path):
    from sketch2sim.optim.hysys import SessionError

    backend = fake.FakeHysys()
    copy = tmp_path / "work" / "base.hsc"
    copy.parent.mkdir()
    copy.write_bytes(b"SYNTHETIC copy")
    backend.add_case(str(copy))
    log = tmp_path / "work" / "session_log.jsonl"
    session = rs.copy_session(
        copy, pb.sha256_file(copy), log,
        processes=backend.table, dispatch=backend.dispatch, sleep=backend.clock.sleep,
        clock=backend.clock, timer=backend.clock.timer, poll_s=1.0,
    )
    session.start()
    try:
        session.open(copy)  # the unchanged working copy opens
        with pytest.raises(SessionError, match="not the working copy"):
            session.open(tmp_path / "elsewhere.hsc")
        copy.write_bytes(b"SYNTHETIC copy, changed")
        with pytest.raises(SessionError, match="changed before its open"):
            session.open(copy)
    finally:
        session.quit()
    assert log.is_file() and log.read_text(encoding="utf-8").strip()


class Handler:
    """``faulthandler``'s two calls, recorded (no real timer)."""

    def __init__(self):
        self.calls = []

    def dump_traceback_later(self, seconds, repeat=False, file=None, exit=False):
        assert repeat is False and exit is True and file is not None
        self.calls.append(("arm", round(seconds, 6)))

    def cancel_dump_traceback_later(self):
        self.calls.append(("cancel",))


def test_the_watchdog_arms_the_run_limit_tightens_a_start_and_cancels(tmp_path):
    # A-S3's review of H1's path, point 1: a DispatchEx that never returns ends the launcher
    now, handler = [100.0], Handler()
    watch = rs.Watchdog(tmp_path / "work" / rs.WATCHDOG_FILE, clock=lambda: now[0], handler=handler)
    watch.arm(3600.0)
    now[0] += 600.0
    with watch.tight(430.0, "a HYSYS start"):
        now[0] += 30.0
    now[0] += 2900.0  # near the run's limit, a start gets only what is left of it
    with watch.tight(430.0, "a HYSYS start"):
        pass
    watch.cancel()
    assert handler.calls == [
        ("arm", 3600.0), ("arm", 430.0), ("arm", 2970.0), ("arm", 70.0), ("arm", 70.0), ("cancel",)
    ]
    text = (tmp_path / "work" / rs.WATCHDOG_FILE).read_text(encoding="utf-8")
    assert "a HYSYS start" in text and "the run's limit again" in text and text.rstrip().endswith("cancelled")
    alone = rs.Watchdog(tmp_path / "alone.txt", handler=Handler())  # no run limit: cancelled after
    with alone.tight(10.0, "a HYSYS start"):
        pass
    assert alone.handler.calls == [("arm", 10.0), ("cancel",)]


def test_each_hysys_start_of_the_copy_session_runs_under_the_watchdog_s_tight_bound(tmp_path):
    backend = fake.FakeHysys()
    copy = tmp_path / "work" / "base.hsc"
    copy.parent.mkdir()
    copy.write_bytes(b"SYNTHETIC copy")
    backend.add_case(str(copy))
    watch = rs.Watchdog(tmp_path / "work" / rs.WATCHDOG_FILE, handler=Handler())
    session = rs.copy_session(
        copy, pb.sha256_file(copy), None, watchdog=watch,
        processes=backend.table, dispatch=backend.dispatch, sleep=backend.clock.sleep,
        clock=backend.clock, timer=backend.clock.timer, poll_s=1.0,
    )
    session.start()
    try:
        bound = session.start_timeout_s + session.pid_wait_s + rs.WATCH_START_MARGIN_S
        assert watch.handler.calls == [("arm", bound), ("cancel",)] and session.own_pid is not None
    finally:
        session.quit()


def test_the_launcher_arms_the_watchdog_for_the_run_and_cancels_it_after_the_light_gate(tmp_path):
    case = Case(tmp_path, budget=10)
    assert case.run(arm="random") == 0
    [(kind, seconds), cancelled] = case.watchdog.events
    overrun = (2.0 * 60 + 3 * (300 + 120 + 90 + 30)) / 60.0  # E1's limits at eval_timeout_s 60
    assert kind == "arm" and seconds == pytest.approx(60.0 * (60.0 + overrun + rs.WATCH_TAIL_MIN))
    assert cancelled == ("cancel", False)  # after the light gate closed: the marker is gone


def test_the_copy_session_hands_on_each_start_s_pid_as_soon_as_it_is_logged(tmp_path):
    # A-S3's review of H1's path, point 3: the marker gets a new HYSYS's id at its start
    backend = fake.FakeHysys()
    copy = tmp_path / "work" / "base.hsc"
    copy.parent.mkdir()
    copy.write_bytes(b"SYNTHETIC copy")
    backend.add_case(str(copy))
    seen = []
    options = dict(
        processes=backend.table, dispatch=backend.dispatch, sleep=backend.clock.sleep,
        clock=backend.clock, timer=backend.clock.timer, poll_s=1.0,
    )
    session = rs.copy_session(copy, pb.sha256_file(copy), None, on_pid=seen.append, **options)
    session.start()
    try:
        assert seen == [session.own_pid] and isinstance(seen[0], int)  # before any open
    finally:
        session.quit()

    def broken(pid):
        raise OSError("the marker cannot be written")

    session = rs.copy_session(copy, pb.sha256_file(copy), None, on_pid=broken, **options)
    session.start()  # a failure to note the id never breaks the start
    try:
        assert session.open(copy) is not None
    finally:
        session.quit()


def test_refusals_and_their_exit_codes(tmp_path, monkeypatch):
    import sys

    case = Case(tmp_path)
    assert case.run(arm="grid") == 2
    monkeypatch.setitem(sys.modules, "sketch2sim.optim.agents", None)  # B-S2's absent
    assert case.run(arm="random", agents=True) == 2
    monkeypatch.undo()
    assert case.run(deadline_min=0) == 2
    broken = tmp_path / "broken_base"
    broken.mkdir()
    assert case.run(base=broken) == 7
    (pb.check_folder(case.base).base_path).write_bytes(b"changed")  # a changed base.hsc
    assert case.run("other") == 7


# -- the dry run and the command line ---------------------------------------------------------


def test_the_dry_run_checks_everything_and_starts_no_hysys(tmp_path):
    case = Case(tmp_path)
    standin = h.StandIn()
    assert case.run(dry_run=True, standin=standin) == 0
    assert standin.sessions == []
    assert any(o.startswith("marker written:") for o in case.output)
    assert any(o.startswith("marker removed:") for o in case.output)
    assert not case.marker.exists()
    folder = case.search_dir()
    assert (folder / "variables.json").is_file()
    assert not (folder / "evaluations.jsonl").exists()
    assert case.manifest()["invocations"][-1]["ended"].startswith("dry run")


def test_the_search_takes_a_base_whose_gate_fails_on_balance_alone(tmp_path):
    # ACCEPTANCE.md, section 3, point 4, option (a) (amendment 18, K7): the search's own check
    # of its base (plain_base.check_folder) takes it; any other failed label is refused (exit 7)
    balance_only = {
        "status": "failed",
        "failure_label": "balance",
        "hidden": {"balance_rel_error": 3e-4, "purity_spec_met": True, "product_flow_kgmole_h": 4.0},
    }
    case = Case(tmp_path)
    case.base = h.write_base(case.tmp, "balance_base", gate_record=balance_only)
    assert case.run(dry_run=True) == 0, case.output
    (tmp_path / "other").mkdir()
    other = Case(tmp_path / "other")
    other.base = h.write_base(other.tmp, "plain_base_ok")  # a good base, then a bad record
    h.rewrite(other.base, "gate_record.json", {"status": "failed", "failure_label": "sentinel", "hidden": {}})
    index = h.read(other.base, pb.INDEX)
    index["gate_status"] = "failed"
    h.rewrite(other.base, pb.INDEX, index)
    assert other.run(dry_run=True) == rs.EXIT_BASE
    assert any("taken only on the label 'balance' alone" in o for o in other.output), other.output


def test_the_dry_run_reports_a_changed_protected_file(tmp_path, monkeypatch):
    case = Case(tmp_path)
    real = rs.LightGate.write

    def write(self, **extra):
        real(self, **extra)
        case.protected[1].write_bytes(b"changed during the dry run")

    monkeypatch.setattr(rs.LightGate, "write", write)
    assert case.run(dry_run=True) == 5
    assert any("CHANGED" in o for o in case.output)


def test_the_command_line_dry_run(tmp_path, capsys, monkeypatch):
    import sys

    monkeypatch.setattr(rs, "_default_engine", lambda *args, **kwargs: StandInEngine())
    case = Case(tmp_path)
    argv = [
        "--base", str(case.base), "--variables", str(case.variables),
        "--workbook", str(case.workbook), "--run-folder", str(case.runs / "cli"),
        "--arm", "lhs", "--seed", "7", "--deadline-min", "5", "--dry-run",
        "--marker", str(case.marker), "--fork-root", str(tmp_path),
        "--protected", str(case.protected[0]), "--protected", str(case.protected[1]),
    ]
    assert bench_main(argv) == 0
    line = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert line["exit"] == 0 and line["arm"] == "lhs" and line["seed"] == 7
    monkeypatch.setitem(sys.modules, "sketch2sim.optim.agents", None)  # B-S2's absent
    assert bench_main([*argv, "--agents", "on"]) == 2
    assert "B-S2's agents are not on this tree" in capsys.readouterr().out


def test_the_launcher_never_names_the_run_specific_modules():
    """The brief's done check, as a test: these names never appear in this stream's
    files (the three of the brief, and the check command of step 7)."""
    root = Path(rs.__file__).parent
    forbidden = (
        "m2_run3_evidence", "m2_run4_evidence", "m2_run6_evidence", "m2_first_e1",
        "m2_driver", "m2_invocation", "hysys_probes",
    )
    for name in ("run_search.py", "plain_base.py", "paper_log.py", "record_check.py"):
        text = (root / name).read_text(encoding="utf-8")
        assert not [f for f in forbidden if f in text], name


def test_the_launcher_takes_its_lookup_from_base_lookup():
    """Brief A-S1 (intake), task 3, point 4: no bench module serves the evaluations."""
    import ast

    tree = ast.parse(Path(rs.__file__).read_text(encoding="utf-8"))
    imported = {
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, (ast.Import, ast.ImportFrom))
        for alias in node.names
    }
    assert "specification_exec" not in imported and "base_lookup" in imported
    assert rs.base_lookup.case_lookup.__module__ == "sketch2sim.optim.base_lookup"


def test_the_default_protected_files_are_found_by_name(tmp_path):
    results = tmp_path / "tools" / "some_probes" / "results"
    results.mkdir(parents=True)
    for name in rs.PROTECTED_NAMES:
        (results / name).write_bytes(b"x")
    assert [p.name for p in rs.default_protected(tmp_path)] == list(rs.PROTECTED_NAMES)
    assert rs.default_marker(tmp_path) == tmp_path / "logs" / "notes_A" / "HYSYS_IN_USE_A-S1.md"
    assert math.isfinite(1.0)


# -- A-S3's opt-in after an unresolved backbone (the ruling of 2 Dec 2026, 21:21) -----------


STANDIN_UNRESOLVED = {"reason": "SYNTHETIC stand-in", "runs": [{"subproblem": 4}], "not_started": [5]}
"""A stand-in of the record that A-S3's engine writes under ``densify_after_unresolved_backbone``."""


def _engine_taking_the_opt_in(seen):
    """The engine of this tree behind a signature that takes A-S3's keyword: the value is
    recorded, the engine is called without it (whether or not it takes it), and then the
    stand-in record is written into the search's ``search.json``."""
    real = rs.engine_search

    def engine_search(evaluate, rows, *, densify_after_unresolved=False, **kwargs):
        seen.append(densify_after_unresolved)
        result = real(evaluate, rows, **kwargs)
        kwargs["record"].set(rs.DENSIFY_RECORD_KEY, STANDIN_UNRESOLVED)
        return result

    return engine_search


def test_the_engine_arm_passes_the_opt_in_and_the_summary_shows_it(tmp_path, monkeypatch):
    seen = []
    monkeypatch.setattr(rs, "engine_search", _engine_taking_the_opt_in(seen))
    case = Case(tmp_path)
    assert case.run() == rs.EXIT_DONE, case.output
    assert seen == [True]
    summary = case.summary()
    assert summary[rs.DENSIFY_KEYWORD] is True
    assert summary[rs.DENSIFY_RECORD_KEY] == STANDIN_UNRESOLVED
    assert case.line()[rs.DENSIFY_RECORD_KEY] == STANDIN_UNRESOLVED


def test_an_engine_without_the_opt_in_gets_no_keyword(tmp_path, monkeypatch):
    real, passed = rs.engine_search, []

    def engine_search(evaluate, rows, **kwargs):
        passed.append(sorted(kwargs))
        return real(evaluate, rows, **kwargs)

    monkeypatch.setattr(rs, "engine_search", engine_search)
    case = Case(tmp_path)
    assert case.run() == rs.EXIT_DONE, case.output
    assert len(passed) == 1 and rs.DENSIFY_KEYWORD not in passed[0]
    assert case.summary()[rs.DENSIFY_KEYWORD] is None


@pytest.mark.skipif(
    rs.DENSIFY_KEYWORD not in inspect.signature(rs.engine_search).parameters,
    reason="the engine of this tree has no densify_after_unresolved (A-S3's opt-in)",
)
def test_the_profile_as_designed_reaches_the_bayesian_phase_and_its_budget(tmp_path, monkeypatch):
    """A bench part test under RULES.md rule 21 (amendment 23, R52): it runs on the cs4 bench
    workbook (``a_s1_helpers.workbook``) with the profile designed for cs4 (solve budget
    282, Morris r 10, Sobol 2(d'+1), 30 calls per backbone run), so what it shows holds
    alone on cs4 (bench input), never in the chain.

    A-S1's reproduction of the rehearsal's end at 190 of 282 search rows (note, row D1-1):
    7 searched variables (purge held), the plateau rule off; the backbone's run 4 ends on
    numerical_identity_unresolved. With the launcher's opt-in the Bayesian phase starts and
    the search ends on its solve budget. Each Bayesian point is scripted from the engine's
    seed of its densify index (as A-S3's test of eb53977 does): the model's acquisition,
    about 2 minutes a row on machine A, would take hours here."""
    from sketch2sim.optim.engine import loop

    def proposal(self, rows, centre, region, frame, required, seed):
        u = 0.2 + 0.6 * ((seed % 9973) / 9973)
        return self.space.x_from_unit([u] * len(self.space.kept)), {}

    monkeypatch.setattr(loop._FourPhaseSearch, "_proposal", proposal)
    case = Case(tmp_path, budget=282, held=("purge",))
    case.workbook = h.workbook(
        tmp_path, budget=282, morris_r=10, sobol_factor=2, backbone=30, name="design.xlsx"
    )
    assert case.run(optimizer={"stopping.hv_window": "1000"}) == rs.EXIT_DONE, case.output
    line = case.line()
    assert (line["stop_rule"], line["rows"]) == (rs.STOP_BUDGET, 282), line
    assert sum(1 for r in case.rows() if r["origin"] == "densify") > 0
    summary = case.summary()
    assert summary[rs.DENSIFY_KEYWORD] is True
    assert summary[rs.DENSIFY_RECORD_KEY]["reason"] == "numerical_identity_unresolved", summary
    assert line[rs.DENSIFY_RECORD_KEY] == summary[rs.DENSIFY_RECORD_KEY]


# -- the opt-in in the pin launcher_search.json (the advising session's word of 2 Dec, 22:07) --


def _pin(case):
    return json.loads((case.search_dir() / "launcher_search.json").read_text(encoding="utf-8"))


def _older_pin(case):
    """The pin as a launcher before the opt-in was pinned wrote it (no such key)."""
    path = case.search_dir() / "launcher_search.json"
    older = {k: v for k, v in _pin(case).items() if k != rs.DENSIFY_KEYWORD}
    path.write_text(json.dumps(older), encoding="utf-8")


def test_the_pin_holds_the_opt_in_and_a_resume_by_another_way_is_refused(tmp_path, monkeypatch):
    real = rs.engine_search

    def engine_without_the_opt_in(evaluate, rows, **kwargs):
        return real(evaluate, rows, **kwargs)

    monkeypatch.setattr(rs, "engine_search", _engine_taking_the_opt_in([]))
    case = Case(tmp_path)
    assert case.run() == rs.EXIT_DONE, case.output
    assert _pin(case)[rs.DENSIFY_KEYWORD] is True
    monkeypatch.setattr(rs, "engine_search", engine_without_the_opt_in)
    assert case.run() == rs.EXIT_RUN_FOLDER
    assert "this search folder was run with" in case.manifest()["invocations"][-1]["ended"]
    (tmp_path / "lhs").mkdir()
    other = Case(tmp_path / "lhs", budget=10)
    assert other.run(arm="lhs") == rs.EXIT_DONE, other.output
    assert _pin(other)[rs.DENSIFY_KEYWORD] is None


def test_an_older_pin_refuses_an_engine_search_only(tmp_path):
    case = Case(tmp_path)
    assert case.run() == rs.EXIT_DONE, case.output
    _older_pin(case)
    assert case.run() == rs.EXIT_RUN_FOLDER
    assert "the build that started it" in case.manifest()["invocations"][-1]["ended"]
    (tmp_path / "random").mkdir()
    other = Case(tmp_path / "random", budget=10)
    assert other.run(arm="random") == rs.EXIT_DONE, other.output
    _older_pin(other)
    assert other.run(arm="random") == rs.EXIT_DONE, other.output  # read as null


# -- the light gate's protected hashes (amendment 21A, 21A.6, R11 and R17) --------------------


def test_the_light_gate_stops_on_a_protected_file_that_is_not_rules_section_5s(tmp_path):
    results = tmp_path / "results"
    results.mkdir()
    named = [results / name for name in rs.PROTECTED_NAMES]
    for path in named:
        path.write_bytes(b"SYNTHETIC: not the protected oracle file")
    gate = rs.LightGate(tmp_path / "notes_A" / "HYSYS_IN_USE_A-S1.md", named, stream="A-S1",
                        command="test", deadline="never", echo=lambda line: None)
    with pytest.raises(rs._Refused, match="not the one RULES.md section 5 names"):
        gate.check()
    other = results / "oracle_a.hsc"  # a protected file of another name has no expected value
    other.write_bytes(b"SYNTHETIC")
    rs.LightGate(tmp_path / "notes_A" / "HYSYS_IN_USE_A-S1.md", [other], stream="A-S1",
                 command="test", deadline="never", echo=lambda line: None).check()


def test_the_expected_protected_hashes_are_those_of_rules_md_section_5():
    rules = (rs.CODE_TREE / "docs" / "optimization" / "sprint" / "RULES.md").read_text(encoding="utf-8")
    section = rules[rules.index("## 5 "):]
    section = section[: section.index("\n## ", 4)]
    for name, digest in rs.PROTECTED_SHA256.items():
        assert f"{name.split('_')[0]} {digest}" in section, name


# -- D3 of amendment 19, 19.3: the chain's cost engine, no strict cost module ----------------


def test_the_launcher_loads_no_strict_cost_module():
    # a fresh interpreter: importing the launcher loads cost_engine and none of the four
    # strict modules (bench modules since A-S2's D1)
    import os
    import subprocess
    import sys

    code = (
        "import sys; import sketch2sim.optim.run_search; "
        "print(sorted(m for m in ('metrics_engine', 'sizing', 'capex_costing', 'column_hydraulics') "
        "if 'sketch2sim.optim.' + m in sys.modules), 'sketch2sim.optim.cost_engine' in sys.modules)"
    )
    env = {**os.environ, "PYTHONPATH": str(rs.CODE_TREE)}
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=rs.CODE_TREE,
                         env=env, check=True)
    assert out.stdout.strip() == "[] True", out.stdout + out.stderr


def test_the_strict_engine_is_not_offered(tmp_path, capsys):
    assert rs.COSTINGS == ("screening",)
    case = Case(tmp_path)
    argv = ["--base", str(case.base), "--variables", str(case.variables), "--workbook", str(case.workbook),
            "--run-folder", str(case.runs / "cli"), "--arm", "random", "--seed", "1", "--deadline-min", "5"]
    with pytest.raises(SystemExit) as caught:
        bench_main([*argv, "--costing", "strict"])
    assert caught.value.code == 2 and "invalid choice: 'strict'" in capsys.readouterr().err


def test_the_energy_plan_comes_from_the_chains_cost_engine(tmp_path, monkeypatch):
    from sketch2sim.optim import cost_engine

    real, products = cost_engine.plan_from_manifest, []

    def plan_from_manifest(manifest, **kwargs):
        products.append(kwargs["product"])
        return real(manifest, **kwargs)

    monkeypatch.setattr(cost_engine, "plan_from_manifest", plan_from_manifest)
    case = Case(tmp_path)
    assert case.run() == rs.EXIT_DONE, case.output
    assert len(products) == 1


def test_a_registered_scoped_engine_is_refused(monkeypatch):
    from sketch2sim.optim import metrics

    registered = {"scoped_versions": ("SYNTHETIC-scoped",), "full_study_version": "SYNTHETIC-study"}
    monkeypatch.setattr(metrics, "registered_costing", lambda: registered, raising=False)

    class Engine:
        read_plan = missing_by_objective = None

        def __init__(self, version):
            self.version = version

        def __call__(self, **kwargs):
            return {}

    for version in registered["scoped_versions"] + (registered["full_study_version"],):
        with pytest.raises(rs._Refused, match="scoped version"):
            rs._check_engine(Engine(version))
    rs._check_engine(Engine("SYNTHETIC-screening"))
    monkeypatch.setattr(metrics, "registered_costing", lambda: None, raising=False)
    rs._check_engine(Engine("SYNTHETIC-scoped"))  # a chain process registers none


def test_the_command_line_takes_the_engine_of_a_bench_module(monkeypatch):
    seen = {}
    monkeypatch.setattr(rs, "run", lambda **kwargs: seen.update(kwargs) or 0)
    argv = ["--base", "b", "--variables", "v", "--workbook", "w", "--run-folder", "r", "--arm", "engine",
            "--seed", "1", "--deadline-min", "5"]

    def engine(settings, plan, base):
        return None

    def finish(search_dir, *, run_id, evaluator=None, bench_report=True):
        return None

    # F1 and F2 of a bench base, handed over by a bench module (amendment 28, 28.2, item 2 (iii));
    # failing first: main took no finish_bench
    assert rs.main(argv, make_engine=engine, finish_bench=finish, prog="python -m SYNTHETIC.bench") == 0
    assert seen["make_engine"] is engine and seen["costing"] == "injected"
    assert seen["finish_bench"] is finish
    assert seen["command"].startswith("python -m SYNTHETIC.bench --base b ")  # the bench's own
    seen.clear()
    assert rs.main(argv) == 0
    assert seen["make_engine"] is None and seen["costing"] == "screening"
    assert seen["finish_bench"] is None
    assert seen["command"].startswith("python -m sketch2sim.optim.run_search --base b ")


# -- D3's ruling (a): one search label from the start to F2, in a fresh interpreter ------------


def _fresh(folder, way):
    """One stand-in run of ``tests/optim/a_s1_fresh_run.py`` in a fresh interpreter (no strict
    cost module loaded and no costing registered at its start, as a launcher process starts),
    in ``folder``: the fixture ``short_tmp_path``, whose short path keeps F2's W9 receipt
    inside Windows' 259 characters where long paths are off (Q10 of ``SUITES_C.md``, entry
    0f76395)."""
    import os
    import subprocess
    import sys

    env = {**os.environ, "PYTHONPATH": str(rs.CODE_TREE)}
    done = subprocess.run([sys.executable, "-m", "tests.optim.a_s1_fresh_run", str(folder), way],
                          capture_output=True, text=True, cwd=rs.CODE_TREE, env=env, timeout=900)
    assert done.returncode == 0, done.stdout[-2000:] + done.stderr[-4000:]
    return json.loads(done.stdout.strip().splitlines()[-1])


def test_a_bench_folder_through_the_launcher_alone_is_refused_before_hysys(short_tmp_path):
    # the fault, failing first: after D3 such a run went on, and F2's bench report, which loads
    # the bench costing, refused the search's identity (ReportError, exit 9)
    result = _fresh(short_tmp_path, "bench-alone")
    assert result["start"] == {"strict_loaded": [], "registered": False}, result
    assert result["exit"] == rs.EXIT_SETTINGS and result["sessions"] == 0, result
    assert rs.BENCH_MODULE in " ".join(result["output"]), result


def test_a_bench_base_through_the_launcher_alone_is_refused_before_hysys(short_tmp_path):
    # amendment 38, 38.2 (i), failing first: a base without handover.json, in a run folder
    # without F2's two hand-written files, passed the refusal of step 0, and the run went on
    # through the whole search and F1 to F2's bench report, which loads the bench costing and
    # then refused the search's identity (ReportError, exit 9)
    result = _fresh(short_tmp_path, "bench-flat")
    assert result["start"] == {"strict_loaded": [], "registered": False}, result
    assert result["exit"] == rs.EXIT_SETTINGS and result["sessions"] == 0, result
    assert rs.BENCH_MODULE in " ".join(result["output"]), result
    assert result["end"] == {"strict_loaded": [], "registered": False}, result
    # refused before C0 writes anything: the run folder is never made (A-S3's review, nit 1)
    assert result["run_folder"] is False, result


def test_a_bench_run_through_the_bench_module_keeps_one_label_to_f2(short_tmp_path):
    result = _fresh(short_tmp_path, "bench-module")
    assert result["start"]["registered"] is False and result["after_setup"]["registered"] is True, result
    assert result["exit"] == 0 and result["report"] is True, result  # F2 took the search's identity
    # F1 and F2 of the bench base came from the bench module, which loads the bench report
    assert result["bench_report_loaded"] == ["nominal_report", "pareto_run"], result


def test_a_chain_run_keeps_the_chains_label_and_loads_no_strict_module_to_its_end(short_tmp_path):
    # failing first: F1's finish_nominal_search tried F2's bench report for a chain base too,
    # whose source binding loads the bench costing (scenario_run), so the chain report that
    # followed refused the search's identity; a chain base now leaves the bench report out
    result = _fresh(short_tmp_path, "chain")
    assert result["exit"] == 0 and result["front_report"] == "chain", result
    assert result["end"] == {"strict_loaded": [], "registered": False}, result
    # amendment 28, 28.2, item 2 (iii), and 29.7, item 5 (a), failing first: the launcher
    # imported nominal_report at its top and pareto_run for F1, so a chain run loaded both; it
    # now takes F1 and the chain report from the chain module's copies
    assert result["bench_report_loaded"] == [], result


def test_the_launcher_imports_neither_module_of_the_bench_report():
    """Amendment 28, 28.2, item 2 (iii), and 29.7, item 5 (a): ``run_search.py`` imports neither
    ``nominal_report`` nor ``pareto_run``: at its top, inside a function or by a written name
    (read with ``ast`` from its file). Failing first: it imported ``nominal_report`` at its top
    for the chain report, and ``pareto_run`` inside ``_run`` for F1."""
    found = []
    for node in ast.walk(ast.parse(Path(rs.__file__).read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            modules = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            modules = [node.module or "", *(a.name for a in node.names)]
        elif isinstance(node, ast.Call) and (
            getattr(node.func, "id", None) == "__import__" or getattr(node.func, "attr", None) == "import_module"
        ):
            modules = [a.value for a in node.args if isinstance(a, ast.Constant) and isinstance(a.value, str)]
        else:
            continue
        found += [(node.lineno, m) for m in modules if {"nominal_report", "pareto_run"} & set(m.split("."))]
    assert found == []


def test_a_bench_base_without_f1_and_f2_from_the_bench_module_is_refused_before_hysys(tmp_path):
    """Amendment 28, 28.2, item 2 (iii): the launcher loads no module of F2's bench report, so a
    bench base (no handover.json) runs only with F1 and F2 handed over by the bench module
    (``finish_bench``). Without them it is refused, exit 2, before C0 writes and before HYSYS,
    at any arm and in a dry run, as guard (i) of 38.2 is, even with the bench costing
    registered (this file's fixture). Failing first: the launcher took no such hook. A hook
    that cannot be called is refused the same way (A-S1's review of proposal 2, finding 2;
    failing first: it passed step 1 and failed only at step 9, after the whole search)."""
    assert "finish_bench" in inspect.signature(rs.run).parameters, "the launcher takes no F1 and F2 of a bench base"
    for hook in (None, "pareto_run.finish_nominal_search"):  # nothing, or a name in place of the function
        for arm, dry_run in (("engine", False), ("random", False), ("engine", True)):
            case = Case(tmp_path / f"{hook is None}_{arm}_{dry_run}")
            standin = h.StandIn()
            assert case.run(arm=arm, standin=standin, dry_run=dry_run, finish_bench=hook) == rs.EXIT_SETTINGS
            assert f"refused: {rs.BENCH_HOOK_REFUSAL}" in case.output, case.output
            assert rs.BENCH_MODULE in rs.BENCH_HOOK_REFUSAL
            assert standin.sessions == [] and not (case.runs / "cs4_s1_test").exists()


@pytest.mark.parametrize("verify", [False, True])
def test_f1_and_f2_of_a_bench_base_that_return_no_outcome_are_f1s_failure(tmp_path, verify):
    """A-S1's review of proposal 2, finding 2: a hook handed over as F1 and F2 of a bench base
    that returns no outcome (here None, as the chain module's copy of F1 does when it is
    called with ``bench_report=True``, running off the end of its cut) is F1's failure: exit
    9, the search stored, the reason on the JSON line and in the manifest, at both calls of
    step 9 (with and without the cold verification). Failing first: the run ended with exit 0,
    with no front, no report and no word of it."""
    case = Case(tmp_path, budget=10)
    assert case.run(arm="engine", verify_front=verify, finish_bench=lambda *a, **k: None) == rs.EXIT_F1
    assert case.line()["front"] == {"verification": None, "error": rs.F1_NO_OUTCOME}
    assert case.manifest()["invocations"][-1]["ended"] == f"stop: F1/F2 failed: {rs.F1_NO_OUTCOME}"


def test_a_bench_hook_that_cannot_take_step_9s_call_is_refused_before_hysys(tmp_path):
    """A-S3's review of proposal 2, nit 1: a hook that can be called but cannot take step 9's
    call of F1 and F2 for a bench base, ``(search_dir, run_id=..., evaluator=...,
    bench_report=True)``, the evaluator only with the cold verification, is refused as a hook
    that cannot be called is: exit 2, before C0 writes and before HYSYS, at any arm and in a
    dry run. A hook that lacks only the evaluator runs without the cold verification. Failing
    first: such a hook passed step 1; at the engine arm it failed only at step 9, after the
    whole search, with a ``TypeError`` (exit 5), and at the random arm and in a dry run it
    passed."""
    from sketch2sim.optim import pareto_run

    def no_bench_report(search_dir, *, run_id, evaluator=None):
        return pareto_run.finish_nominal_search(search_dir, run_id=run_id, evaluator=evaluator)

    def no_evaluator(search_dir, *, run_id, bench_report=True):
        return pareto_run.finish_nominal_search(search_dir, run_id=run_id, bench_report=bench_report)

    refused = ((no_bench_report, False), (no_bench_report, True), (no_evaluator, True), (print, False))
    for i, (hook, verify) in enumerate(refused):
        for arm, dry_run in (("engine", False), ("random", False), ("engine", True)):
            case = Case(tmp_path / f"{i}_{arm}_{dry_run}")
            standin = h.StandIn()
            code = case.run(arm=arm, standin=standin, dry_run=dry_run, verify_front=verify, finish_bench=hook)
            assert code == rs.EXIT_SETTINGS, (hook.__name__, verify, arm, dry_run, case.output[-1:])
            assert f"refused: {rs.BENCH_HOOK_REFUSAL}" in case.output, case.output
            assert standin.sessions == [] and not (case.runs / "cs4_s1_test").exists()
    case = Case(tmp_path / "no_evaluator", budget=10)
    assert case.run(arm="engine", finish_bench=no_evaluator) == rs.EXIT_DONE, case.output  # no --verify-front
    assert "error" not in case.summary()["front"]


# -- amendment 19, 19.2, point 4: the screening table takes the manifest's utility -----------


def test_the_screening_table_takes_the_manifests_utility_over_a_provisional_d0_tag(monkeypatch):
    # a heater that D0 tagged Fired Heat provisionally while the manifest names LP Steam is
    # priced as an exchanger (A-S2's small plant record and screening_sizing, real); failing
    # first: the table was built from D0's tags alone, so the heater was a fired heater
    import types

    from sketch2sim.optim import cost_engine
    from sketch2sim.optim import screening_sizing as ss

    from . import a_s2_helpers as s2

    record = s2.small_plant_record()
    record["tags"]["HEATER"] = {"utility": "Fired Heat"}
    provisional = {"utility": "Fired Heat", "rule": "utility_without_outlet", "provisional": True}
    entry = {"hysys_name": "Q-H", "utility": "LP Steam", "d0_tag": provisional}
    manifest = {"units": {"HEATER": {"energy_stream": entry}}, "streams": {}}
    tables = []
    monkeypatch.setattr(cost_engine, "MetricsEngine", lambda **kwargs: tables.append(kwargs["cost_table"]))
    base = types.SimpleNamespace(d0_record=record, manifest=manifest, physical={})
    rs._default_engine({"sha256": "s"}, "plan", base)
    assert [(s.equipment_class, s.kind) for s in tables[-1]["HEATER"]] == [(ss.EXCHANGER, "heater")]
    # a base in run 6's form (the manifest's utility is D0's tag, no d0_tag): today's table
    manifest["units"]["HEATER"]["energy_stream"] = {"hysys_name": "Q-H", "utility": "Fired Heat"}
    rs._default_engine({"sha256": "s"}, "plan", base)
    assert tables[-1] == ss.build_cost_table(ss.units_from_d0(record))


def test_a_screening_estimate_that_reads_no_manifest_utility_is_refused(monkeypatch):
    import sys
    import types

    import sketch2sim.optim as optim_package

    fake_module = types.SimpleNamespace(units_from_d0=lambda record: "units", build_cost_table=lambda units: "table")
    monkeypatch.delattr(optim_package, "screening_sizing", raising=False)
    monkeypatch.setitem(sys.modules, "sketch2sim.optim.screening_sizing", fake_module)
    base = types.SimpleNamespace(d0_record={}, manifest={}, physical={})
    with pytest.raises(rs._Refused, match="utilities_from_manifest"):
        rs._default_engine({"sha256": "s"}, "plan", base)


# -- amendment 23, R40: the chain report names the energy streams that D0 removed ------------


@pytest.mark.parametrize("recorded", [True, False])
def test_the_chain_report_names_each_unit_built_adiabatic(tmp_path, recorded):
    # failing first: F2's chain report said nothing of a drawn energy stream that D0 removed
    removed = [
        {"unit_id": "R-SYNTH", "member": "SYNTHETIC member", "to": ["pfreactorop"],
         "energy_streams": ["E-SYNTH"], "adiabatic": True},
        {"unit_id": "F-SYNTH", "member": "SYNTHETIC member", "to": ["heaterop"],
         "energy_streams": ["Q-SYNTH"], "adiabatic": False},
    ]
    changes = {pb.HANDOVER_REMOVED: removed} if recorded else {}
    case = Case(tmp_path, budget=12)
    case.base = h.write_base(tmp_path, "chain_base", stage="spec_loop", handover=h.handover_json(**changes))
    assert rs.chain_basis(pb.check_folder(case.base))[pb.HANDOVER_REMOVED] == (removed if recorded else None)
    code = case.run(arm="engine")
    assert code == 0, case.output
    text = (case.search_dir() / "report.md").read_text(encoding="utf-8")
    if recorded:
        assert "- R-SYNTH (pfreactorop): built adiabatic; its drawn energy stream E-SYNTH removed by D0" in text
        assert "- F-SYNTH (heaterop): its drawn energy stream Q-SYNTH removed by D0" in text
    else:  # a base exported before R40: never "none"
        assert "Not recorded: this base's hand-over note was exported before" in text
        assert "None: D0 removed no drawn energy stream." not in text


# -- amendment 22, 22.3, items 9 to 11 and 13: the restart limit, its wait and A4's caps -----


def _session_takes_the_restart_keywords() -> bool:
    """Whether this tree's HysysSession takes A-S3's keywords (cdeb7c2; the build holds it)."""
    from sketch2sim.optim.hysys import HysysSession

    return "max_restarts_without_solve" in inspect.signature(HysysSession.__init__).parameters


@pytest.mark.skipif(
    not _session_takes_the_restart_keywords(),
    reason="A-S3's session keywords of the restart limit (cdeb7c2) are not on this tree",
)
def test_the_restart_limit_and_its_wait_reach_the_session_and_the_stated_overrun(tmp_path, monkeypatch):
    # failing first: the launcher took no such keyword, and its overrun had 3 restarts written in
    case = Case(tmp_path, budget=10)
    standin = h.StandIn()
    seen = []

    def copy_session(path, sha256, log_path=None, *, on_pid=None, watchdog=None, **options):
        seen.append(options)
        return standin.session(path)

    monkeypatch.setattr(rs, "copy_session", copy_session)
    code = case.run(arm="random", standin=standin, make_session=None, restart_limit=12, restart_wait_step_s=30.0)
    assert code == 0, case.output
    assert seen and all(o == {"max_restarts_without_solve": 12, "restart_wait_step_s": 30.0} for o in seen)
    launcher = case.manifest()["invocations"][-1]["launcher"]
    assert (launcher["restart_limit"], launcher["restart_wait_step_s"]) == (12, 30.0)
    # 2 x 60 s, 12 restarts at 300 + 120 + 90 + 30 s, the waits 30, 60, 90 and 8 x 120 s: 129 min
    overrun = (2.0 * 60 + 12 * (300 + 120 + 90 + 30) + (30 + 60 + 90 + 8 * 120)) / 60.0
    (kind, seconds) = case.watchdog.events[0]
    assert kind == "arm" and seconds == pytest.approx(60.0 * (60.0 + overrun + rs.WATCH_TAIL_MIN))
    # a value out of range is refused before any HYSYS start
    other = Case(tmp_path / "zero", budget=10)
    assert other.run(arm="random", restart_limit=0) == rs.EXIT_SETTINGS
    assert any(o.startswith("refused: --restart-limit") for o in other.output), other.output


@pytest.mark.skipif(
    not _session_takes_the_restart_keywords(),
    reason="A-S3's session keywords of the restart limit (cdeb7c2) are not on this tree",
)
def test_f1s_own_limit_follows_the_restart_limit(tmp_path, monkeypatch):
    """A-S1's review of 3 Dec, point 2: F1's cold verification starts its session with the
    run's restart limit and wait, so its own limit is WATCH_F1_MIN plus one evaluation's
    overrun at those values (129 min at 12 restarts and a 30 s step), as the search's limit
    holds the same overrun. Failing first: F1 was armed at WATCH_F1_MIN alone."""
    from sketch2sim.optim import pareto_run

    case = Case(tmp_path, budget=10)
    standin = h.StandIn()
    seen = []

    def copy_session(path, sha256, log_path=None, *, on_pid=None, watchdog=None, **options):
        seen.append(options)
        return standin.session(path)

    monkeypatch.setattr(rs, "copy_session", copy_session)
    monkeypatch.setattr(pareto_run, "finish_nominal_search", lambda *a, **k: stub_outcome())
    code = case.run(
        arm="engine", standin=standin, make_session=None, verify_front=True,
        restart_limit=12, restart_wait_step_s=30.0,
    )
    assert code == 0, case.output
    # the search's session and F1's, each with the run's restart limit and wait
    assert len(seen) >= 2 and all(o == {"max_restarts_without_solve": 12, "restart_wait_step_s": 30.0} for o in seen)
    overrun = (2.0 * 60 + 12 * (300 + 120 + 90 + 30) + (30 + 60 + 90 + 8 * 120)) / 60.0
    arms = [seconds for kind, seconds in case.watchdog.events if kind == "arm"]
    assert arms == [
        pytest.approx(60.0 * (60.0 + overrun + rs.WATCH_TAIL_MIN)),
        pytest.approx(60.0 * (rs.WATCH_F1_MIN + overrun)),
    ], arms


def test_backbone_runs_gives_each_runs_report_with_n_and_its_model_steps():
    """The advising session's ruling of 3 Dec, 02:51 (A-S1's proposal under R45): the key
    ``backbone_runs`` of search.json holds each backbone run's report as the engine gives it,
    with ``n`` (the variables the run searched: its first point in unit coordinates, else
    its selected start) and ``model_steps`` = max(0, objective_calls - (2n + 1)), in a form
    that search.json takes (no numpy scalar, no non-finite number). Failing first: the
    launcher had no such function."""
    import numpy as np

    events = [
        {"densify": "no converged centre"},
        {"backbone_run": 1, "name": "A", "objective_calls": 30, "first_unit": [0.1] * 7, "selected_start_unit": [0.2] * 7},
        {"backbone_run": 2, "name": "B", "objective_calls": 9, "first_unit": None, "selected_start_unit": [0.5] * 3},
        {"subproblem": 1, "drift_check": 40},
        {"backbone_run": 3, "name": "C", "objective_calls": 0, "first_unit": None, "selected_start_unit": None},
        {"backbone_run": 4, "name": "D", "objective_calls": np.int64(16), "first_unit": [np.float64(0.25)] * 7,
         "caps": {"capex": float("inf")}},
    ]
    runs = rs.backbone_runs(events)
    assert [(r["backbone_run"], r["n"], r["model_steps"]) for r in runs] == [(1, 7, 15), (2, 3, 2), (3, None, None), (4, 7, 1)]
    assert runs[0]["name"] == "A" and runs[0]["selected_start_unit"] == [0.2] * 7  # the report as given
    assert runs[3]["objective_calls"] == 16 and runs[3]["caps"] == {"capex": "inf"}
    assert json.loads(json.dumps(runs, allow_nan=False)) == runs  # as search.json takes it
    assert rs.backbone_runs(None) == [] and rs.backbone_runs([{"densify": "x"}]) == []
    assert rs.BACKBONE_RUNS_KEY == "backbone_runs"


def test_an_engine_search_writes_its_backbone_runs_into_search_json(tmp_path, monkeypatch):
    """The ruling of 3 Dec, 02:51: after an engine search returns, search.json holds the key
    ``backbone_runs``, the same runs whose calls paper_summary.json's use beside limits gives
    (R41); a list also when no backbone run ran. Failing first: search.json had no such key."""
    real = rs.engine_search

    @functools.wraps(real)  # the launcher reads the engine's keywords from its signature
    def with_a_run(*args, **kwargs):
        result = real(*args, **kwargs)
        result.events.append({"backbone_run": 99, "name": "SYNTHETIC", "objective_calls": 4, "first_unit": [0.5, 0.5]})
        return result

    monkeypatch.setattr(rs, "engine_search", with_a_run)
    case = Case(tmp_path, budget=12)
    assert case.run(arm="engine") == 0, case.output
    record = json.loads((case.search_dir() / "search.json").read_text(encoding="utf-8"))
    runs = record[rs.BACKBONE_RUNS_KEY]
    assert runs and runs[-1]["backbone_run"] == 99 and (runs[-1]["n"], runs[-1]["model_steps"]) == (2, 0)
    for run in runs:
        steps = None if run["n"] is None else max(0, run["objective_calls"] - (2 * run["n"] + 1))
        assert run["model_steps"] == steps, run
    use = {e["what"]: e["use"] for e in case.summary()[paper_log.USE_KEY]}
    assert [use[f"backbone run {r['backbone_run']}: calls"] for r in runs] == [r["objective_calls"] for r in runs]


def test_the_same_command_on_a_stopped_search_keeps_its_backbone_runs(tmp_path, monkeypatch):
    """A-S1's review of R41 and backbone_runs (3 Dec, point 1): the same command run again on a
    search that has stopped (the launcher asks for it after exit 6 before the cold
    verification, after exit 9, and for A3) does not enter the search: the engine returns its
    stored stop rule with no event, so search.json keeps the backbone runs that the search
    wrote, and the use beside limits gives them (R41). Failing first: the rerun wrote [] over
    them."""
    real = rs.engine_search

    @functools.wraps(real)  # the launcher reads the engine's keywords from its signature
    def with_a_run(*args, **kwargs):
        result = real(*args, **kwargs)
        result.events.append({"backbone_run": 99, "name": "SYNTHETIC", "objective_calls": 4, "first_unit": [0.5, 0.5]})
        return result

    monkeypatch.setattr(rs, "engine_search", with_a_run)
    case = Case(tmp_path, budget=12)
    assert case.run(arm="engine") == 0, case.output
    path = case.search_dir() / "search.json"
    written = json.loads(path.read_text(encoding="utf-8"))[rs.BACKBONE_RUNS_KEY]
    assert written and written[-1]["backbone_run"] == 99
    monkeypatch.setattr(rs, "engine_search", real)  # the rerun's engine adds no event
    assert case.run(arm="engine") == 0, case.output  # the same command on the stopped search
    assert json.loads(path.read_text(encoding="utf-8"))[rs.BACKBONE_RUNS_KEY] == written
    use = {e["what"]: e["use"] for e in case.summary()[paper_log.USE_KEY]}
    assert use["backbone run 99: calls"] == 4


def test_use_beside_limits_gives_each_use_beside_its_limit():
    """Amendment 23, 23.8, A-S1, item 5 (R41; Haochen's point 6): the rows of each phase and
    in all beside the solve budget, the minutes beside the deadline, the restarts in all and
    the most in a row beside the restart limit (the session log's restart events count
    their place in a row), A4's calls and seconds beside its caps, each backbone run's calls
    beside the calls per run. Failing first: the launcher had no such function. Amendment 26,
    26.3, item 1: A4's restarts beside their cap ``max_restarts_by_a4``, only where A4's
    observer ran (failing first: no such entry)."""
    rows = [{"origin": o} for o in ["base"] + ["screening"] * 3 + ["init"] * 2 + ["backbone"] * 4 + ["eps_pair"] * 2]
    events = [
        {"event": "start", "pid": 1},
        {"event": "restart", "count": 1},
        {"event": "restart", "count": 2},
        {"event": "open"},
        {"event": "restart", "count": 1},
    ]
    use = rs.use_beside_limits(
        rows=rows, budget=20, wall_s=600.0, deadline_min=30.0, session_events=events, restart_limit=12,
        a4={"calls": 2, "a4_wall_s": 95.5, "restarts_by_a4": 1},
        a4_caps={"max_calls": 30, "a4_wall_cap_s": 1000.0, "max_restarts_by_a4": 2},
        backbone_runs=[{"backbone_run": 1, "objective_calls": 5}, {"backbone_run": 2, "objective_calls": 3}],
        calls_per_run=5,
    )

    def entry(what, value, limit, unit):
        return {"what": what, "use": value, "limit": limit, "unit": unit}

    assert use == [
        entry("search rows: base", 1, None, "rows"),
        entry("search rows: screening", 3, None, "rows"),
        entry("search rows: init", 2, None, "rows"),
        entry("search rows: backbone", 4, None, "rows"),
        entry("search rows: densify", 0, None, "rows"),
        entry("search rows in all", 10, 20, "rows"),
        entry("minutes of this invocation", 10.0, 30.0, "min"),
        entry("HYSYS restarts of this invocation", 3, None, "restarts"),
        entry("most HYSYS restarts in a row", 2, 12, "restarts"),
        entry("A4 calls", 2, 30, "calls"),
        entry("A4 seconds", 95.5, 1000.0, "s"),
        entry("A4 restarts", 1, 2, "restarts"),
        entry("backbone run 1: calls", 5, 5, "calls"),
        entry("backbone run 2: calls", 3, 5, "calls"),
    ]
    # no A4 observer and no search result (a baseline arm, or a stop before the search's
    # end): no A4 rows and no backbone rows
    plain = rs.use_beside_limits(
        rows=[], budget=10, wall_s=0.0, deadline_min=5.0, session_events=[], restart_limit=3,
        a4=None, a4_caps=None, backbone_runs=None, calls_per_run=5,
    )
    assert [e["what"] for e in plain][5:] == [
        "search rows in all", "minutes of this invocation", "HYSYS restarts of this invocation",
        "most HYSYS restarts in a row",
    ]


def test_the_summary_holds_each_use_beside_its_limit(tmp_path):
    """R41: paper_summary.json's key ``use_beside_limits`` for the engine arm and a baseline
    arm. Failing first: the summary had no such key."""
    from sketch2sim.optim import evaluator as e1

    case = Case(tmp_path / "engine", budget=12)
    assert case.run(arm="engine") == 0, case.output
    summary = case.summary()
    use = summary[paper_log.USE_KEY]
    assert all(list(e) == ["what", "use", "limit", "unit"] for e in use), use
    by = {e["what"]: e for e in use}
    assert sum(by[f"search rows: {o}"]["use"] for o in e1.SEARCH_ORIGINS) == summary["rows"]
    assert by["search rows in all"] == {"what": "search rows in all", "use": summary["rows"], "limit": 12, "unit": "rows"}
    assert by["minutes of this invocation"]["limit"] == 60.0 and by["minutes of this invocation"]["use"] >= 0
    assert by["most HYSYS restarts in a row"]["limit"] == rs.session_restart_defaults()[1]
    assert not [w for w in by if w.startswith("A4 ")]  # no A4 observer in this run
    runs = [e for w, e in by.items() if w.startswith("backbone run ")]
    assert all(e["unit"] == "calls" and e["use"] <= e["limit"] for e in runs), runs
    other = Case(tmp_path / "random", budget=10)
    assert other.run(arm="random") == 0, other.output
    words = [e["what"] for e in other.summary()[paper_log.USE_KEY]]
    assert "search rows in all" in words and not [w for w in words if w.startswith("backbone run ")]


@pytest.mark.skipif(
    not hasattr(monitor, "A4Settings"), reason="A-S3's monitor.A4Settings is not on this tree (the build holds it)"
)
def test_a4s_caps_reach_the_observer_and_need_one(tmp_path, observer_hook):
    # failing first: the launcher took no such keyword; A4's caps stayed monitor's 6 calls and 600 s
    case = Case(tmp_path, budget=12)
    a4 = StubA4(marker=case.marker)
    standin = h.StandIn(fake.FakeHysys(post_kill="unavailable"))
    code = case.run(
        arm="random", crash_drill_after=8, a4_hooks=a4.hooks(), standin=standin, a4_max_calls=30, a4_wall_cap_s=1000.0
    )
    assert code == 0, case.output
    [made] = a4.made
    assert made["settings"] == monitor.A4Settings(max_calls=30, a4_wall_cap_s=1000.0)
    launcher = case.manifest()["invocations"][-1]["launcher"]
    assert (launcher["a4_max_calls"], launcher["a4_wall_cap_s"]) == (30, 1000.0)
    # amendment 26, 26.3, item 1 (failing first): A4's restarts beside their cap in R41's list
    use = {e["what"]: e for e in case.summary()[paper_log.USE_KEY]}
    cap = getattr(made["settings"], "max_restarts_by_a4", None)
    assert use["A4 restarts"] == {"what": "A4 restarts", "use": 0, "limit": cap, "unit": "restarts"}
    # without A4's observer (the agents off, no drill) the caps are refused before any HYSYS start
    other = Case(tmp_path / "plain", budget=10)
    assert other.run(arm="random", a4_max_calls=30) == rs.EXIT_SETTINGS
    assert any(o.startswith("refused: ") and "A4's observer" in o for o in other.output), other.output


def test_a4s_withheld_actions_reach_paper_summary_and_an_older_summary_reads_zero(tmp_path):
    # the advising session's order after A-S3's 01df8e9 (failing first: A4_COUNTS had no
    # "withheld", so paper_summary.json did not show how often a stop was withheld)
    def counts(name, summary):
        folder = tmp_path / name
        folder.mkdir()
        (folder / "a4_summary.json").write_text(json.dumps(summary), encoding="utf-8")
        return rs.a4_counts(folder, "a4_summary.json")

    new = counts("new", {"format": "a-s3-a4-summary-1", "calls": 2, "withheld": {"cluster: stop": 3}})
    assert new["withheld"] == {"cluster: stop": 3} and new["calls"] == 2
    old = counts("old", {"format": "a-s3-a4-summary-1", "calls": 2})  # written before 01df8e9
    assert old["withheld"] == {} and "unreadable" not in old
    assert old["not_decided"] is None  # a count not named in A4_COUNTS_ABSENT reads as before
    old["withheld"]["cluster: stop"] = 1  # each summary gets its own zero
    assert counts("older", {"format": "a-s3-a4-summary-1"})["withheld"] == {}


# -- open point 16 of STRUCTURE.md: one upper_limit entry per outlet that D0 added -----------------
# (Haochen's word of 4 Dec, through the advising session's start word of 13:01; A-S1's proposal
# of 3 Dec, 06:01.) The item is the one D0's own code writes (completion.AddedOutlet), on the
# fake's streams: an added outlet "S16" beside a drawn outlet "Column Bottoms". Its tau comes from
# check B3's record in the chain base's acceptance.json, never from a read of the launcher's own.

OUTLET_ID = "outlet_V-9_vapour"


def outlet_item():
    from sketch2sim.optim import completion

    return completion.AddedOutlet(
        unit_id="V-9", unit_name="V-9 Drum", port="VapourProduct", outlet="vapour",
        hysys_name="S16", drawn="Column Bottoms",
    ).record()


def b3_line(drawn_flow):
    factor = outlet_item()["invariant"][1]["tolerance"]["factor"]
    return {
        "id": "B3",
        "passed": True,
        "read": {
            "units": 1,
            "operations": 1,
            "removed_by_d0": [],
            "outlets": [
                {
                    "term": "V-9:VapourProduct:no_flow", "outlet": "S16", "flow": 0.0,
                    "drawn": "Column Bottoms", "drawn_flow": drawn_flow, "factor": factor,
                    "tau": factor * drawn_flow, "unit": "kgmole/h", "passed": True,
                }
            ],
        },
        "detail": "every unit of the fork record is present; every outlet that D0 added flows within tau",
    }


def outlet_base(tmp_path, *, drawn_flow, b3=True, name="chain_base"):
    """A chain base whose D0 record adds one outlet; B3's record (``b3``) gives the drawn
    outlet's flow."""
    d0 = {**h.D0_RECORD, "completion": {"add_outlets": [outlet_item()]}}
    base = h.write_base(tmp_path, name, stage="spec_loop", d0_record=d0)
    acceptance = h.read(base, "acceptance.json")
    acceptance["blocking"] = [b3_line(drawn_flow)] if b3 else []
    h.rewrite(base, "acceptance.json", acceptance)
    return base


def a1_answer():
    data = h.variables_json(held=HELD)
    for v in data["variables"]:
        v["provenance"] = "derived:A1 stand-in (the fake's test box)"
    return data


def test_a_chain_base_gets_one_outlet_entry_per_added_outlet_after_a1(
    tmp_path, chooser_hook, observer_hook
):
    """Failing first: the launcher wrote A1's answer as it came, so no point of a chain run's
    search was judged on the flow of an outlet that D0 added."""
    case = Case(tmp_path, budget=12)
    case.base = outlet_base(tmp_path, drawn_flow=1e9)  # tau 1000 kgmole/h: every point within
    agents = StubAgents()
    code = case.run(arm="engine", **agents_on(agents))
    assert code == 0, case.output
    run = case.runs / "cs4_s1_test"
    data = json.loads((run / "variables.json").read_text(encoding="utf-8"))
    tau = outlet_item()["invariant"][1]["tolerance"]["factor"] * 1e9
    [entry] = [c for c in data["constraints"] if c["id"].startswith("outlet_")]
    assert entry["id"] == OUTLET_ID and entry["type"] == "upper_limit" and entry["kind"] == "outcome"
    assert entry["read"] == {"object": "stream", "name": "S16", "member": "MolarFlow", "unit": "kgmole/h"}
    assert entry["limit"]["value"] == entry["slack_scale"]["value"] == tau
    # variables.json is A1's answer with the one entry at the end of its constraints
    answer = a1_answer()
    answer["constraints"] = [*answer["constraints"], entry]
    assert data == answer and agents.calls["A1"] == 1
    record = json.loads((run / "agents" / rs.A1_RECORD_FILE).read_text(encoding="utf-8"))
    assert record[rs.OUTLET_ENTRIES_KEY] == [entry]
    launcher = case.manifest()["invocations"][-1]["launcher"]
    assert launcher["outlet_check"] == {"items": 1, "entries": [OUTLET_ID], "tau": {OUTLET_ID: tau}}
    assert launcher["agent_outcomes"]["A1"][rs.OUTLET_ENTRIES_KEY] == [entry]
    assert f"outlets that D0 added: 1 upper_limit entries, tau from check B3's record: {OUTLET_ID} {tau!r} kgmole/h" in case.output
    ok = [r for r in case.rows() if r["gate"].get("status") == "ok"]
    assert ok and all(r["gate"]["slacks"][OUTLET_ID] >= 0 for r in ok)
    # a resume reuses the file, A1 is not asked again, and the check holds it again
    assert case.run(arm="random", seed=2, **agents_on(agents)) == 0, case.output
    assert agents.calls["A1"] == 1 and json.loads((run / "variables.json").read_text(encoding="utf-8")) == data
    assert case.manifest()["invocations"][-1]["launcher"]["outlet_check"]["entries"] == [OUTLET_ID]


def test_a_point_above_tau_is_not_feasible(tmp_path, chooser_hook, observer_hook):
    from sketch2sim.optim.evaluator import is_feasible

    case = Case(tmp_path, budget=10)
    case.base = outlet_base(tmp_path, drawn_flow=1e-3)  # tau 1e-9 kgmole/h; the fake's S16 flows
    case.run(arm="random", **agents_on(StubAgents()))
    ok = [r for r in case.rows() if r["gate"].get("status") == "ok"]
    assert ok, case.output
    for row in ok:
        assert row["gate"]["slacks"][OUTLET_ID] < 0 and not is_feasible(row), row["eval_id"]


def test_no_outlet_entry_without_an_added_outlet_or_on_a_bench_base(
    tmp_path, chooser_hook, observer_hook
):
    case = Case(tmp_path, budget=10)
    case.base = h.write_base(tmp_path, "chain_base", stage="spec_loop")  # no add_outlets item
    assert case.run(arm="random", **agents_on(StubAgents())) == 0, case.output
    run = case.runs / "cs4_s1_test"
    data = json.loads((run / "variables.json").read_text(encoding="utf-8"))
    assert data == a1_answer()
    record = json.loads((run / "agents" / rs.A1_RECORD_FILE).read_text(encoding="utf-8"))
    assert record[rs.OUTLET_ENTRIES_KEY] == []
    assert case.manifest()["invocations"][-1]["launcher"]["outlet_check"] is None
    # a bench base (no acceptance.json): its D0 record's outlets give no entry, as before
    bench = Case(tmp_path / "bench", budget=10)
    d0 = {**h.D0_RECORD, "completion": {"add_outlets": [outlet_item()]}}
    bench.base = h.write_base(tmp_path / "bench", "outlet_bench_base", d0_record=d0)
    assert bench.run(arm="random", **agents_on(StubAgents())) == 0, bench.output
    run = bench.runs / "cs4_s1_test"
    assert json.loads((run / "variables.json").read_text(encoding="utf-8")) == a1_answer()
    assert bench.manifest()["invocations"][-1]["launcher"]["outlet_check"] is None


def test_an_added_outlet_whose_tau_b3_did_not_record_is_refused_before_hysys(
    tmp_path, chooser_hook, observer_hook
):
    case = Case(tmp_path, budget=10)
    case.base = outlet_base(tmp_path, drawn_flow=10.0, b3=False)  # an older record: no outlets
    standin = h.StandIn()
    agents = StubAgents()
    code = case.run(arm="random", standin=standin, **agents_on(agents))
    assert code == rs.EXIT_BASE == 7, case.output
    assert any("the outlets that D0 added" in o and "reads nothing at the base case" in o for o in case.output)
    assert standin.sessions == []
    # before A1 is asked and before the run folder is written, so that the folder can be
    # used once the base is accepted again (A-S1's review of 4 Dec, the launcher, point 1)
    assert agents.calls["A1"] == 0 and not (case.runs / "cs4_s1_test").exists()


def test_a_skeleton_whose_outlet_entry_is_not_b3s_is_refused_before_a1(
    tmp_path, chooser_hook, observer_hook
):
    """Failing first (A-S1's review of 4 Dec, the launcher, point 2): A1 keeps the skeleton's
    constraints, so the launcher adds no entry of an id that the skeleton holds; an entry at
    another tau (a file of an earlier run on another base) is refused before A1 is asked.
    The entry that B3's record gives is taken."""
    from sketch2sim.optim import variables

    case = Case(tmp_path, budget=10)
    case.base = outlet_base(tmp_path, drawn_flow=1e9)
    agents = StubAgents()
    for name, drawn_flow in (("other_tau", 5.0), ("b3_tau", 1e9)):
        data = h.variables_json(held=HELD)
        data["constraints"].append(variables.outlet_entry(outlet_item(), lambda read: drawn_flow))
        skeleton = tmp_path / f"skeleton_{name}.json"
        skeleton.write_text(json.dumps(data), encoding="utf-8")
        standin = h.StandIn()
        on = {**agents_on(agents), "variables": skeleton}  # A1's skeleton (agents_on gives none)
        code = case.run(f"cs4_s1_{name}", arm="random", standin=standin, **on)
        if name == "other_tau":
            assert code == rs.EXIT_SETTINGS == 2, case.output
            assert any(
                f"holds {OUTLET_ID!r}, which is not the entry that check B3's record gives" in o
                for o in case.output
            )
            assert agents.calls["A1"] == 0 and standin.sessions == []
            assert not (case.runs / "cs4_s1_other_tau").exists()
        else:
            assert code == 0, case.output
            assert agents.calls["A1"] == 1
            check = case.manifest(f"cs4_s1_{name}")["invocations"][-1]["launcher"]["outlet_check"]
            assert check["entries"] == [OUTLET_ID]


def test_a_given_file_is_held_to_the_outlets_that_d0_added(tmp_path):
    """The agents off: the file as given. With no outlet entry it runs as before, and the
    launcher says and records so (``record_check``'s item 3 then fails a run of record); an
    entry at another tau than B3's is refused before HYSYS."""
    from sketch2sim.optim import variables

    case = Case(tmp_path, budget=10)
    case.base = outlet_base(tmp_path, drawn_flow=1e9)
    assert case.run(arm="random") == 0, case.output
    check = case.manifest()["invocations"][-1]["launcher"]["outlet_check"]
    assert check["items"] == 1 and check["entries"] == []
    assert any("no point is judged on the flow of an outlet that D0 added" in o for o in case.output)
    data = h.variables_json(held=HELD)
    data["constraints"].append(variables.outlet_entry(outlet_item(), lambda read: 5.0))
    case.variables = tmp_path / "other_tau.json"
    case.variables.write_text(json.dumps(data), encoding="utf-8")
    standin = h.StandIn()
    assert case.run("cs4_s1_other", arm="random", standin=standin) == 2
    assert any("the outlets that D0 added" in o and "is not the writer's" in o for o in case.output)
    assert standin.sessions == []


def test_f1s_watch_limit_is_three_times_the_measured_verification():
    """Pins WATCH_F1_MIN (Haochen's word of 5 Dec, about 19:04 UTC, on the page's point 9:
    amendment 181; rule 24): 375 min, three times F = 125 min, F1's time on machine B's
    whole-case search of 5 Dec taken by its one whole HYSYS process (the advising session's
    message of 16:52 UTC, (1)). Before it: 255 min, three times the verification's 85 min on
    cs4's bench search of 4 Dec (amendment 100)."""
    assert rs.WATCH_F1_MIN == 375.0 == 3 * 125



# -- the user sheet's limits at the beds (amendment 119, 119.5; push 1 of amendment 121) -------
# The stand-in base's D0 record substitutes R-101 by the fake's two beds, as the bench base's
# record does, and the sheet places a temperature limit at R-101. No exit of the fake is typed
# here: a limit lies far above the fake's exits, or is set from the base row of a first run.

SHEET_D0 = {
    **h.D0_RECORD,
    "completion": {
        "substitute_units": [
            {
                "unit_id": "R-101",
                "objects": [
                    {
                        "hysys_name": bed,
                        "type": "pfreactorop",
                        "feeds": [],
                        "products": [outlet],
                    }
                    for bed, outlet in h.BEDS.items()
                ],
                "removed": {"energy_streams": []},
            }
        ]
    },
}
BED_IDS = [f"sheet_limit_lim01_{bed}" for bed in h.BEDS]


def sheet_limit(
    limit_id="lim01",
    *,
    quantity="temperature",
    label="R-101",
    bound="max",
    value=5000.0,
    unit="C",
):
    return {
        "id": limit_id,
        "quantity": quantity,
        "location": {"kind": "unit", "label": label},
        "bound": bound,
        "value": value,
        "unit": unit,
        "provenance": "a test",
    }


def write_sheet(folder, *limits, name="reactions.json"):
    path = Path(folder) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "format": "s2s-reactions-1",
        "case": "standin",
        "version": 1,
        "reactions": [],
        "limits": list(limits),
    }
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def sheet_base(tmp_path, name="sheet_base", *, sheet=None, chain=False, d0=None):
    """A base whose D0 record substitutes R-101 by the two beds: a bench base, or a chain
    base whose hand-over note names ``sheet`` (None: the note names none)."""
    d0 = SHEET_D0 if d0 is None else d0
    if not chain:
        return h.write_base(tmp_path, name, d0_record=d0)
    note = h.handover_json()
    digest = (
        None if sheet is None else hashlib.sha256(Path(sheet).read_bytes()).hexdigest()
    )
    note["chain"]["user_sheet"]["reactions_sha256"] = digest
    return h.write_base(tmp_path, name, stage="spec_loop", d0_record=d0, handover=note)


def settings_data(tmp_path):
    from sketch2sim.optim.settings import load_settings

    return load_settings(h.workbook(tmp_path, name="sheet_settings.xlsx")).data


BED_LIMIT_IDS = ("reactor_bed1_T_max", "reactor_bed2_T_max")


def without_bed_limits(data):
    """The stand-in answer or file without its own limits on the bed outlets' temperature
    (655 C): they are at least as tight as the sheets of these tests and would stand for the
    sheet's entries."""
    return {
        **data,
        "constraints": [c for c in data["constraints"] if c["id"] not in BED_LIMIT_IDS],
    }


class SheetAgents(StubAgents):
    """The stand-in agents, A1 answering without bed limits of its own, so that the sheet's
    entries are added at both beds."""

    def propose(self, base_folder, skeleton, ctx):
        data, outcome = super().propose(base_folder, skeleton, ctx)
        return without_bed_limits(data), outcome


def test_the_sheet_gives_one_entry_per_bed_of_the_unit_it_names_and_names_the_rest(
    tmp_path,
):
    """119.5, points 1 to 3 (no HYSYS): each temperature limit in C at R-101 gives one entry
    per bed in flow order, on the bed outlet's temperature at the sheet's value exactly,
    scaled by the settings' dT_min_C in K; max gives upper_limit and min lower_limit. A
    pressure limit, a temperature in K and a unit with no plug-flow bed are named not applied,
    with why. No sheet given and none named: today's run."""
    from sketch2sim.optim.constraints import parse_constraint

    base = pb.check_folder(sheet_base(tmp_path))
    data = settings_data(tmp_path)
    scale = data["sizing"]["dT_min_C"]["value"]
    sheet = write_sheet(
        tmp_path,
        sheet_limit("lim01", value=655.0),
        sheet_limit("lim02", bound="min", value=500.0),
        sheet_limit("lim03", quantity="pressure", value=3000.0, unit="kPa"),
        sheet_limit("lim04", value=900.0, unit="K"),
        sheet_limit("lim05", label="V-9"),
    )
    plan = rs.sheet_limits_due(base, sheet, None, data)
    assert plan.sha256 == hashlib.sha256(sheet.read_bytes()).hexdigest()
    assert plan.against == "not checked: a bench base holds no handover.json"
    assert [(b.limit.id, b.bed, b.outlet) for b in plan.beds] == [
        (limit_id, bed, outlet)
        for limit_id in ("lim01", "lim02")
        for bed, outlet in h.BEDS.items()
    ]
    for b in plan.beds:
        entry = b.entry
        assert (
            entry["id"] == f"sheet_limit_{b.limit.id}_{b.bed}"
            and entry["kind"] == "outcome"
        )
        assert entry["type"] == (
            "upper_limit" if b.limit.id == "lim01" else "lower_limit"
        )
        assert entry["read"] == {
            "object": "stream",
            "name": b.outlet,
            "member": "Temperature",
            "unit": "C",
        }
        assert entry["limit"]["value"] == (655.0 if b.limit.id == "lim01" else 500.0)
        assert entry["limit"]["unit"] == "C" and b.limit.id in entry["limit"]["note"]
        assert (
            entry["slack_scale"]["value"] == float(scale)
            and entry["slack_scale"]["unit"] == "K"
        )
        assert (
            plan.sha256 in entry["source"]
            and f"limits[{b.limit.index}]" in entry["source"]
        )
        parse_constraint(
            {k: entry[k] for k in ("type", "read", "limit", "source", "slack_scale")}
        )
    whys = {n["limit"]: n["why"] for n in plan.not_applied}
    assert set(whys) == {"lim03", "lim04", "lim05"}
    assert whys["lim03"].startswith("a pressure limit")
    assert "a temperature limit in 'K'" in whys["lim04"]
    assert whys["lim05"].startswith("V-9 has no plug-flow bed")
    assert rs.sheet_limits_due(base, None, None, data) is None


def test_a_bed_of_the_d0_record_that_physical_json_does_not_hold_is_refused(tmp_path):
    """119.5, point 2: the beds come from the D0 record's substitution and each must be a bed
    of physical.json with the same outlet, or the run is refused (exit 7); a sheet that is
    not of the format is refused (exit 2)."""
    data = settings_data(tmp_path)
    sheet = write_sheet(tmp_path, sheet_limit())
    for name, item, words in (
        (
            "unknown_bed",
            {"hysys_name": "R-101 Bed 9", "products": ["S9"]},
            "is not a bed of physical.json",
        ),
        (
            "other_outlet",
            {"hysys_name": "R-101 Bed 1", "products": ["Reactor Effluent"]},
            "has the outlet 'Reactor Effluent'",
        ),
    ):
        objects = [{**item, "type": "pfreactorop", "feeds": []}]
        sub = {
            "unit_id": "R-101",
            "objects": objects,
            "removed": {"energy_streams": []},
        }
        d0 = {**h.D0_RECORD, "completion": {"substitute_units": [sub]}}
        base = pb.check_folder(sheet_base(tmp_path, name, d0=d0))
        with pytest.raises(rs._Refused, match=words) as caught:
            rs.sheet_limits_due(base, sheet, None, data)
        assert caught.value.code == rs.EXIT_BASE == 7
    base = pb.check_folder(sheet_base(tmp_path, "good"))
    bad = tmp_path / "not_a_sheet.json"
    bad.write_text(json.dumps({"format": "other", "limits": []}), encoding="utf-8")
    with pytest.raises(
        rs._Refused, match="is not a reactions file of format"
    ) as caught:
        rs.sheet_limits_due(base, bad, None, data)
    assert caught.value.code == rs.EXIT_SETTINGS == 2


def test_a_bed_held_at_least_as_tight_takes_no_sheet_entry_and_a_looser_one_gets_it_beside(
    tmp_path,
):
    """Amendment 121, change 1: the sheet's entry is left out for a bed only where an entry on
    the same read with the same bound is at least as tight; beside a looser one it is added,
    and the record names the pair. Never a refusal. An entry with the other bound does not
    stand for the sheet's."""
    base = pb.check_folder(sheet_base(tmp_path))
    plan = rs.sheet_limits_due(
        base,
        write_sheet(tmp_path, sheet_limit(value=655.0)),
        None,
        settings_data(tmp_path),
    )
    bed1, bed2 = plan.beds

    def own(bed, entry_id, value):
        entry = json.loads(json.dumps(bed.entry))
        return {
            **entry,
            "id": entry_id,
            "limit": {"value": value, "unit": "C"},
            "source": "A1",
        }

    answer = {"constraints": [own(bed1, "T_bed1", 650.0), own(bed2, "T_bed2", 700.0)]}
    data, added = rs.with_sheet_entries(answer, plan)
    assert [e["id"] for e in added] == [bed2.entry["id"]]
    assert data["constraints"] == [*answer["constraints"], *added]
    record = rs.sheet_check(data, plan, source="fresh")
    [item] = record["applied"]
    assert item["judged_at"] == "bed_outlets" and item["entries"] == [
        "T_bed1",
        bed2.entry["id"],
    ]
    assert item["beds"] == {bed1.bed: ["T_bed1"], bed2.bed: [bed2.entry["id"]]}
    assert item["pairs"] == [
        {
            "bed": bed2.bed,
            "entry": "T_bed2",
            "limit": 700.0,
            "sheet_entry": bed2.entry["id"],
        }
    ]
    assert record["not_applied"] == [] and "inlets" in record["not_judged"]
    low = {**own(bed1, "T_bed1_min", 100.0), "type": "lower_limit"}
    data, added = rs.with_sheet_entries({"constraints": [low]}, plan)
    assert [e["id"] for e in added] == [bed1.entry["id"], bed2.entry["id"]]


def test_a_changed_or_stray_entry_with_the_reserved_prefix_is_refused(tmp_path):
    """119.5, point 4: an entry with the reserved prefix that is not the entry written here is
    refused (exit 2), in the skeleton before A1 and in the file before HYSYS, as for
    ``outlet_``; the entry as code writes it is taken, and none is added beside it."""
    base = pb.check_folder(sheet_base(tmp_path))
    data = settings_data(tmp_path)
    sheet = write_sheet(tmp_path, sheet_limit(value=655.0))
    plan = rs.sheet_limits_due(base, sheet, None, data)
    entry = json.loads(json.dumps(plan.beds[0].entry))
    for held, words in (
        (
            {**entry, "limit": {**entry["limit"], "value": 700.0}},
            "is not the entry that code writes",
        ),
        (
            {**entry, "id": "sheet_limit_lim09_R-101 Bed 1"},
            "stands for no bed limit of the sheet given",
        ),
    ):
        with pytest.raises(rs._Refused, match=words) as caught:
            rs.sheet_check({"constraints": [held]}, plan, source="fresh")
        assert caught.value.code == rs.EXIT_SETTINGS == 2
        skeleton = tmp_path / "skeleton.json"
        skeleton.write_text(json.dumps({"constraints": [held]}), encoding="utf-8")
        with pytest.raises(rs._Refused, match=words):
            rs.sheet_limits_due(base, sheet, skeleton, data)
    kept, added = rs.with_sheet_entries({"constraints": [entry]}, plan)
    assert [e["id"] for e in added] == [plan.beds[1].entry["id"]]
    assert rs.sheet_check(kept, plan, source="fresh")["applied"][0]["entries"] == [
        entry["id"],
        plan.beds[1].entry["id"],
    ]


def test_the_base_rows_slack_is_recorded_per_entry_and_a_row_past_a_limit_gets_one_line():
    """Amendment 121, change 4: each entry of an applied limit gets the base row's signed
    slack (None where the row measured none), and one line names the limit the base row is
    past; the record given is not changed."""
    item = {
        "limit": "lim01",
        "quantity": "temperature",
        "bound": "max",
        "value": 655.0,
        "unit": "C",
        "unit_id": "R-101",
        "entries": ["a", "b"],
    }
    record = {"applied": [item], "not_applied": []}
    out, lines = rs.sheet_base_slacks(
        record, {"gate": {"status": "ok", "slacks": {"a": 1.5, "b": -0.0025}}}
    )
    assert out["applied"][0]["base_row_slack"] == {"a": 1.5, "b": -0.0025}
    assert "base_row_slack" not in item
    assert lines == [
        "the base row is past the user sheet's limit lim01 (temperature max 655 C at R-101): b by "
        "0.0025 K; the sheet's value is kept exactly, with no allowance, and the search goes on"
    ]
    out, lines = rs.sheet_base_slacks(
        record, {"gate": {"status": "failed", "slacks": None}}
    )
    assert out["applied"][0]["base_row_slack"] == {"a": None, "b": None} and lines == []
    assert rs.sheet_base_slacks(None, {}) == (None, [])


def test_a_chain_run_judges_each_bed_at_the_sheets_limit_and_records_it(
    tmp_path, chooser_hook, observer_hook
):
    """Failing first (119.5): no point of a search was judged on the user's reactor
    temperature limit. With --reactions the launcher adds one entry per bed after A1's
    answer, before HYSYS starts; the launcher record holds sheet_limits with where each limit
    is judged and the base row's slack of each entry (amendment 121, changes 4 and 5); a
    resume reuses the file and records the sheet again."""
    case = Case(tmp_path, budget=12)
    sheet = write_sheet(
        tmp_path, sheet_limit(value=5000.0)
    )  # far above the fake's exits
    case.base = sheet_base(tmp_path, "chain_base", sheet=sheet, chain=True)
    agents = (
        SheetAgents()
    )  # A1 without bed limits of its own, which would stand for these
    code = case.run(arm="engine", reactions=sheet, **agents_on(agents))
    assert code == 0, case.output
    run = case.runs / "cs4_s1_test"
    data = json.loads((run / "variables.json").read_text(encoding="utf-8"))
    added = [c for c in data["constraints"] if c["id"].startswith(rs.SHEET_PREFIX)]
    assert [c["id"] for c in added] == BED_IDS
    answer = without_bed_limits(a1_answer())
    assert data == {**answer, "constraints": [*answer["constraints"], *added]}
    record = json.loads(
        (run / "agents" / rs.A1_RECORD_FILE).read_text(encoding="utf-8")
    )
    assert record[rs.SHEET_ENTRIES_KEY] == added
    sheet_record = case.manifest()["invocations"][-1]["launcher"][rs.SHEET_LIMITS_KEY]
    assert sheet_record["sha256"] == hashlib.sha256(sheet.read_bytes()).hexdigest()
    assert (
        sheet_record["against"]
        == "equal to the hand-over note's chain.user_sheet.reactions_sha256"
    )
    [item] = sheet_record["applied"]
    assert (
        item["limit"] == "lim01"
        and item["judged_at"] == "bed_outlets"
        and item["entries"] == BED_IDS
    )
    base_row = next(r for r in case.rows() if r["origin"] == "base")
    assert item["base_row_slack"] == {i: base_row["gate"]["slacks"][i] for i in BED_IDS}
    for bed, entry_id in zip(h.BEDS, BED_IDS):
        assert base_row["gate"]["slacks"][entry_id] == pytest.approx(
            5000.0 - base_row["raw"]["bed_T_out_C"][bed]
        )
    assert sheet_record["not_applied"] == []
    assert any(
        o.startswith("the user sheet's limits (") and "applied lim01" in o
        for o in case.output
    )
    assert not any("the base row is past" in o for o in case.output)
    ok = [r for r in case.rows() if r["gate"].get("status") == "ok"]
    assert ok and all(set(BED_IDS) <= set(r["gate"]["slacks"]) for r in ok)
    assert case.run(arm="random", seed=2, reactions=sheet, **agents_on(agents)) == 0, (
        case.output
    )
    assert agents.calls["A1"] == 1
    again = case.manifest()["invocations"][-1]["launcher"][rs.SHEET_LIMITS_KEY]
    assert again["applied"][0]["entries"] == BED_IDS


def test_the_sheet_is_held_to_the_hand_over_note_and_a_missing_one_is_refused(
    tmp_path, chooser_hook, observer_hook
):
    """119.5, point 1, amendment 121, change 2, and push 2 (121.3, item 2; 126.7, item 6;
    133.3, item 1): on a chain base the sheet's SHA-256 must be the hand-over note's, a sheet
    where the note names none is refused, and so is a missing sheet where the note names one;
    each before A1 is asked, before any session and before the run folder is written (exit 7),
    and the missing sheet is named by the note's SHA-256. Failing first: the missing sheet ran
    on with exit 0 and named the sheet not applied."""
    sheet = write_sheet(tmp_path, sheet_limit(value=5000.0))
    other = write_sheet(tmp_path, sheet_limit(value=4000.0), name="other.json")
    digest = hashlib.sha256(sheet.read_bytes()).hexdigest()
    for name, named, given, words in (
        (
            "other_sheet",
            sheet,
            other,
            "is not the one that the plain base's hand-over note names",
        ),
        ("note_names_none", None, sheet, "names no reactions sheet"),
        (
            "missing",
            sheet,
            None,
            "no sheet given to the search: --reactions is missing, and the hand-over note "
            f"names a reactions sheet (SHA-256 {digest}): give --reactions with that sheet",
        ),
    ):
        case = Case(tmp_path / name, budget=10)
        case.base = sheet_base(tmp_path / name, "chain_base", sheet=named, chain=True)
        agents, standin = StubAgents(), h.StandIn()
        given_sheet = {} if given is None else {"reactions": given}
        code = case.run(arm="random", standin=standin, **given_sheet, **agents_on(agents))
        assert code == rs.EXIT_BASE == 7, case.output
        assert any(words in o for o in case.output), case.output
        assert agents.calls["A1"] == 0 and standin.sessions == []
        assert not (case.runs / "cs4_s1_test").exists()


def test_a_bench_search_judges_the_sheet_and_a_base_row_just_past_it_does_not_stop_it(
    tmp_path, chooser_hook, observer_hook
):
    """Amendment 121, changes 3 and 4: a bench base (no handover.json) takes the sheet with its
    SHA-256 unchecked and its beds from its D0 record, and applies the limit there. The
    sheet's value is kept exactly, so a base row a few mK past it is not feasible: the
    launcher says so in one line, records the base row's slack, and the search goes on to a
    stop rule of its own."""
    from sketch2sim.optim.evaluator import is_feasible

    probe = Case(tmp_path / "probe", budget=10)
    far = write_sheet(tmp_path / "probe", sheet_limit(value=5000.0))
    probe.base = sheet_base(tmp_path / "probe")
    assert probe.run(arm="random", reactions=far, **agents_on(SheetAgents())) == 0, (
        probe.output
    )
    exits = next(r for r in probe.rows() if r["origin"] == "base")["raw"]["bed_T_out_C"]
    hot = max(exits, key=exits.get)
    case = Case(tmp_path / "bench", budget=12)
    sheet = write_sheet(tmp_path / "bench", sheet_limit(value=exits[hot] - 0.002))
    case.base = sheet_base(tmp_path / "bench")
    code = case.run(arm="engine", reactions=sheet, **agents_on(SheetAgents()))
    assert code == 0, case.output
    record = case.manifest()["invocations"][-1]["launcher"][rs.SHEET_LIMITS_KEY]
    assert record["against"] == "not checked: a bench base holds no handover.json"
    [item] = record["applied"]
    assert item["entries"] == BED_IDS
    assert item["base_row_slack"][f"sheet_limit_lim01_{hot}"] == pytest.approx(
        -0.002, abs=1e-9
    )
    base_row = next(r for r in case.rows() if r["origin"] == "base")
    assert not is_feasible(base_row)
    assert any(
        o.startswith("the base row is past the user sheet's limit lim01")
        for o in case.output
    ), case.output
    search = json.loads((case.search_dir() / "search.json").read_text(encoding="utf-8"))
    assert search.get("stop_rule"), search
    assert len([r for r in case.rows() if r["origin"] in SEARCH_ORIGINS]) > 1


def test_an_error_while_the_base_rows_slack_is_read_does_not_stop_the_search(
    tmp_path, chooser_hook, observer_hook, monkeypatch
):
    """The readers' a1_limits-8: the search goes on whatever happens while the base row's
    slack at the sheet's limits is recorded, an error of the slacks' own reading included;
    the launcher says so in one line and the record keeps no slack. Failing first: the run
    ended with exit 5 after its first row."""

    def broken(record, row):
        raise TypeError("stand-in")

    monkeypatch.setattr(rs, "sheet_base_slacks", broken)
    case = Case(tmp_path, budget=12)
    sheet = write_sheet(tmp_path, sheet_limit(value=5000.0))
    case.base = sheet_base(tmp_path)
    code = case.run(arm="engine", reactions=sheet, **agents_on(SheetAgents()))
    assert code == 0, case.output
    assert any(
        "the base row's slack at the sheet's limits could not be recorded: TypeError: stand-in"
        in o
        for o in case.output
    ), case.output
    record = case.manifest()["invocations"][-1]["launcher"][rs.SHEET_LIMITS_KEY]
    assert record["applied"][0]["entries"] == BED_IDS
    assert "base_row_slack" not in record["applied"][0]
    search = json.loads((case.search_dir() / "search.json").read_text(encoding="utf-8"))
    assert search.get("stop_rule"), search


def test_a_min_limit_is_held_by_a_lower_limit_at_least_as_high_only(tmp_path):
    """The readers' a1_limits-7: a min bound gives lower_limit entries, and only a lower_limit
    on the same read at a limit at least as high stands for the sheet's at its bed (an equal
    one included); beside a lower one the sheet's entry is added and the record names the
    pair; an upper_limit does not stand for it."""
    base = pb.check_folder(sheet_base(tmp_path))
    plan = rs.sheet_limits_due(
        base,
        write_sheet(tmp_path, sheet_limit(bound="min", value=500.0)),
        None,
        settings_data(tmp_path),
    )
    bed1, bed2 = plan.beds
    assert bed1.entry["type"] == bed2.entry["type"] == "lower_limit"

    def own(bed, entry_id, value, kind="lower_limit"):
        entry = json.loads(json.dumps(bed.entry))
        return {
            **entry,
            "id": entry_id,
            "type": kind,
            "limit": {"value": value, "unit": "C"},
            "source": "A1",
        }

    answer = {"constraints": [own(bed1, "T_bed1_min", 510.0), own(bed2, "T_bed2_min", 490.0)]}
    data, added = rs.with_sheet_entries(answer, plan)
    assert [e["id"] for e in added] == [bed2.entry["id"]]
    [item] = rs.sheet_check(data, plan, source="fresh")["applied"]
    assert item["beds"] == {bed1.bed: ["T_bed1_min"], bed2.bed: [bed2.entry["id"]]}
    assert item["pairs"] == [
        {"bed": bed2.bed, "entry": "T_bed2_min", "limit": 490.0, "sheet_entry": bed2.entry["id"]}
    ]
    _, added = rs.with_sheet_entries({"constraints": [own(bed1, "T_bed1_eq", 500.0)]}, plan)
    assert [e["id"] for e in added] == [bed2.entry["id"]]
    high = own(bed1, "T_bed1_max", 900.0, kind="upper_limit")
    _, added = rs.with_sheet_entries({"constraints": [high]}, plan)
    assert [e["id"] for e in added] == [bed1.entry["id"], bed2.entry["id"]]


@pytest.mark.parametrize(
    "limits, words",
    [
        (
            (sheet_limit("lim01"), sheet_limit("lim01", value=600.0)),
            "the id 'lim01' is given twice",
        ),
        ((sheet_limit("lim01", value=float("inf")),), "is not a finite number"),
        ((sheet_limit("lim01", value=float("nan")),), "is not a finite number"),
        (
            (sheet_limit("lim.1"), sheet_limit("lim:1", value=600.0)),
            r"give the entry id\(s\) .*sheet_limit_lim_1_R-101 Bed 1.* twice",
        ),
    ],
)
def test_a_sheet_with_an_id_given_twice_or_a_value_not_finite_is_refused(tmp_path, limits, words):
    """The readers' a1_limits-7: a limit id given twice, a value that is not a finite number,
    and two ids that give one entry id once '.' and ':' are written as '_', are each refused
    with the exit of settings, before A1 is asked."""
    base = pb.check_folder(sheet_base(tmp_path))
    sheet = write_sheet(tmp_path, *limits)
    with pytest.raises(rs._Refused, match=words) as caught:
        rs.sheet_limits_due(base, sheet, None, settings_data(tmp_path))
    assert caught.value.code == rs.EXIT_SETTINGS == 2


A_S1_3_LAUNCHER_KEYS = frozenset(
    {
        "arm", "seed", "overrides", "code_commit", "code_dirty", "launcher_version",
        "plain_base", "plain_base_sha256", "base_sha256", "workbook", "workbook_sha256",
        "variables", "variables_sha256", "deadline_min", "verify_front", "costing", "dry_run",
        "agents", "live_llm", "try_of_record", "agent_outcomes", "outlet_check",
        "a4_observer", "crash_drill", "restart_limit", "restart_wait_step_s", "a4_max_calls",
        "a4_wall_cap_s", "command", "marker",
    }
)
"""The keys of the launcher record that LAUNCHER_VERSION a-s1-3 writes, read from the record's
dict in the build 69fe5dea; the initial design rule's key, which only a design writes, aside."""


def test_without_cards_and_reactions_the_launcher_record_gains_only_two_null_keys(tmp_path):
    """The readers' flags-7 (a) and a1_limits-7: a run without --cards and --reactions writes
    the launcher record of a-s1-3 with two keys more, cards and sheet_limits, both null, under
    LAUNCHER_VERSION a-s1-4 and later (a-s1-5: 133.4, item 4 (e); a-s1-6: amendment 146; a-s1-7:
    amendment 152)."""
    case = Case(tmp_path, budget=10)
    assert case.run(arm="random") == 0, case.output
    launcher = case.manifest()["invocations"][-1]["launcher"]
    assert launcher[rs.CARDS_KEY] is None and launcher[rs.SHEET_LIMITS_KEY] is None
    assert set(launcher) - {rs.INIT_RULE_KEY} == A_S1_3_LAUNCHER_KEYS | {
        rs.CARDS_KEY,
        rs.SHEET_LIMITS_KEY,
    }
    assert launcher["launcher_version"] == rs.LAUNCHER_VERSION == "a-s1-7"


def test_with_the_agents_off_nothing_is_added_and_the_file_decides_each_bed(tmp_path):
    """119.5, point 5: the --variables file is used as it is. The stand-in file's own limits
    on both bed outlets (655 C) are at least as tight as a sheet at 5000 C and apply it there;
    a file without them leaves both beds named not applied; one entry at least as tight
    applies the limit at its bed alone."""
    case = Case(tmp_path, budget=10)
    sheet = write_sheet(tmp_path, sheet_limit(value=5000.0))
    case.base = sheet_base(tmp_path)
    assert case.run(arm="random", reactions=sheet) == 0, case.output
    record = case.manifest()["invocations"][-1]["launcher"][rs.SHEET_LIMITS_KEY]
    [item] = record["applied"]
    assert item["entries"] == list(BED_LIMIT_IDS)
    assert item["beds"] == {bed: [i] for bed, i in zip(h.BEDS, BED_LIMIT_IDS)}
    assert item["pairs"] == [] and record["not_applied"] == []
    variables = without_bed_limits(
        json.loads(case.variables.read_text(encoding="utf-8"))
    )
    case.variables = tmp_path / "without_bed_limits.json"
    case.variables.write_text(json.dumps(variables), encoding="utf-8")
    assert case.run("cs4_s1_none", arm="random", reactions=sheet) == 0, case.output
    record = case.manifest("cs4_s1_none")["invocations"][-1]["launcher"][
        rs.SHEET_LIMITS_KEY
    ]
    assert record["applied"] == []
    [named] = record["not_applied"]
    assert named["limit"] == "lim01" and named["beds"] == list(h.BEDS)
    assert named["why"].startswith(
        "the agents off: the --variables file is used as it is"
    )
    bed, outlet = next(iter(h.BEDS.items()))
    variables["constraints"].append(
        {
            "id": "T_bed1_max",
            "kind": "outcome",
            "type": "upper_limit",
            "class": "measurable",
            "read": {
                "object": "stream",
                "name": outlet,
                "member": "Temperature",
                "unit": "C",
            },
            "limit": {"value": 4000.0, "unit": "C"},
            "source": "a test",
            "slack_scale": {"value": 10.0, "unit": "K", "from": "a test"},
        }
    )
    case.variables = tmp_path / "with_entry.json"
    case.variables.write_text(json.dumps(variables), encoding="utf-8")
    assert case.run("cs4_s1_entry", arm="random", reactions=sheet) == 0, case.output
    record = case.manifest("cs4_s1_entry")["invocations"][-1]["launcher"][
        rs.SHEET_LIMITS_KEY
    ]
    assert record["applied"][0]["beds"] == {bed: ["T_bed1_max"]}
    assert record["not_applied"][0]["beds"] == [list(h.BEDS)[1]]


def test_a_resume_that_gains_drops_or_changes_the_sheet_is_refused(
    tmp_path, chooser_hook, observer_hook
):
    """Amendment 126, item 4 (a1_limits-3): A1's record stores the SHA-256 of the sheet that
    its answer was written with (None without one). A resume that drops the sheet, gives
    another or gains one is refused at launch with the exit of settings and no new call of
    A1, and writes nothing: the manifest gains no invocation and A1's record keeps its bytes
    (the readers' e_launch-4); the same resume with the same sheet passes. Without --cards
    the record has no key cards_switch (e_launch-1)."""
    sheet = write_sheet(tmp_path, sheet_limit(value=5000.0))
    other = write_sheet(tmp_path, sheet_limit(value=4000.0), name="other.json")
    digest = hashlib.sha256(sheet.read_bytes()).hexdigest()
    case = Case(tmp_path / "with", budget=10)
    case.base = sheet_base(tmp_path / "with")
    agents = SheetAgents()
    assert case.run(arm="random", reactions=sheet, **agents_on(agents)) == 0, case.output
    a1_file = case.runs / "cs4_s1_test" / "agents" / rs.A1_RECORD_FILE
    record = json.loads(a1_file.read_text(encoding="utf-8"))
    assert record[rs.A1_SHEET_KEY] == digest and rs.A1_CARDS_SWITCH_KEY not in record
    stored, invocations = a1_file.read_bytes(), len(case.manifest()["invocations"])
    other_digest = hashlib.sha256(other.read_bytes()).hexdigest()
    for given, words in (
        (None, f"written with user sheet {digest}, and this resume gives None: give --reactions"),
        (other, f"written with user sheet {digest}, and this resume gives {other_digest}"),
    ):
        assert case.run(arm="random", reactions=given, **agents_on(agents)) == 2
        assert any(words in o for o in case.output), case.output
        assert a1_file.read_bytes() == stored
        assert len(case.manifest()["invocations"]) == invocations
    assert case.run(arm="random", reactions=sheet, **agents_on(agents)) == 0, case.output
    assert agents.calls["A1"] == 1
    plain = Case(tmp_path / "without", budget=10)  # started without the sheet, resumed with it
    plain.base = sheet_base(tmp_path / "without")
    assert plain.run(arm="random", **agents_on(SheetAgents())) == 0, plain.output
    assert plain.run(arm="random", reactions=sheet, **agents_on(SheetAgents())) == 2
    assert any(
        f"written with user sheet None, and this resume gives {digest}" in o for o in plain.output
    ), plain.output


def test_an_a1_record_without_the_keys_reads_them_from_the_launcher_record_that_asked_a1(
    tmp_path, chooser_hook, observer_hook
):
    """A folder started by a build before amendment 126 (A1's record without sheet_sha256
    and cards_switch): the launcher record of the invocation that asked A1 gives the sheet
    (the readers' e_launch-2), so the same resume with the sheet passes and one without it is
    refused."""
    sheet = write_sheet(tmp_path, sheet_limit(value=5000.0))
    digest = hashlib.sha256(sheet.read_bytes()).hexdigest()
    case = Case(tmp_path, budget=10)
    case.base = sheet_base(tmp_path)
    agents = SheetAgents()
    assert case.run(arm="random", reactions=sheet, **agents_on(agents)) == 0, case.output
    a1_file = case.runs / "cs4_s1_test" / "agents" / rs.A1_RECORD_FILE
    record = json.loads(a1_file.read_text(encoding="utf-8"))
    for key in (rs.A1_SHEET_KEY, rs.A1_CARDS_SWITCH_KEY):
        record.pop(key, None)  # cards_switch is written only where --cards is given
    a1_file.write_text(json.dumps(record), encoding="utf-8")
    assert case.run(arm="random", **agents_on(agents)) == 2
    assert any(f"written with user sheet {digest}, and this resume gives None" in o for o in case.output)
    assert case.run(arm="random", reactions=sheet, **agents_on(agents)) == 0, case.output
    assert agents.calls["A1"] == 1


def test_a_resume_is_refused_for_its_sheet_before_its_switch_and_for_both_before_the_try_of_record(
    tmp_path, chooser_hook, observer_hook
):
    """The readers' e_launch-4 (e): a resume that changes the sheet and the switch is refused
    for the sheet first, then for the switch; both come before the try-of-record judgement of
    A1's stored answer (exit 11). A1 is asked once in each folder."""
    sheet = write_sheet(tmp_path, sheet_limit(value=5000.0))
    digest = hashlib.sha256(sheet.read_bytes()).hexdigest()
    case = Case(tmp_path / "sheet", budget=10)
    case.base = sheet_base(tmp_path / "sheet")
    agents = CardsAgents()
    on = {**agents_on(agents), "live_llm": True}
    assert case.run(arm="random", reactions=sheet, cards="a1", **on) == 0, case.output
    for changes, words in (
        ({}, f"written with user sheet {digest}, and this resume gives None"),
        ({"reactions": sheet}, "written with --cards ['a1'], and this resume gives None"),
    ):
        case.output.clear()
        assert case.run(arm="random", **changes, **on) == 2
        assert any(words in o for o in case.output), case.output
    stored = Case(tmp_path / "fallback", budget=12)
    fallback = CardsAgents(a1="fallback")
    on = {**agents_on(fallback), "live_llm": True}
    assert stored.run(arm="engine", cards="a1", **on) == 0, stored.output
    assert stored.run(arm="engine", try_of_record=True, **on) == 2
    assert any("written with --cards ['a1'], and this resume gives None" in o for o in stored.output)
    assert stored.run(arm="engine", try_of_record=True, cards="a1", **on) == 11
    assert any("try of record: A1's stored answer is not from the model" in o for o in stored.output)
    assert agents.calls["A1"] == 1 and fallback.calls["A1"] == 1


def test_an_older_a1_records_sheet_is_never_read_from_a_later_invocation(
    tmp_path, chooser_hook, observer_hook
):
    """The readers' e_launch-2: an A1 record without the keys sheet_sha256 and cards_switch
    takes both from the launcher record of the invocation that asked A1 (its A1 outcome not a
    reused one), never from a resume's: here the invocation that asked A1 has no sheet_limits
    (a launcher before the key, started without a sheet) and a resume gave the sheet, so a
    resume with --reactions is refused. A run folder whose manifest holds no launcher record
    of the invocation that asked A1 (no invocation, or resumes only) is refused with the exit
    of settings, as its sheet and switch are unknown; nothing is written."""
    sheet = write_sheet(tmp_path, sheet_limit(value=5000.0))
    digest = hashlib.sha256(sheet.read_bytes()).hexdigest()
    case = Case(tmp_path, budget=10)
    case.base = sheet_base(tmp_path)
    agents = SheetAgents()
    for _ in range(2):  # the start, which asks A1, and a resume, which reuses its answer
        assert case.run(arm="random", reactions=sheet, **agents_on(agents)) == 0, case.output
    run = case.runs / "cs4_s1_test"
    a1_file = run / "agents" / rs.A1_RECORD_FILE
    record = json.loads(a1_file.read_text(encoding="utf-8"))
    for key in (rs.A1_SHEET_KEY, rs.A1_CARDS_SWITCH_KEY):
        record.pop(key, None)
    a1_file.write_text(json.dumps(record), encoding="utf-8")
    manifest = case.manifest()
    first, second = (e["launcher"] for e in manifest["invocations"])
    assert first["agent_outcomes"]["A1"].get("reused") is None
    assert second["agent_outcomes"]["A1"]["reused"] is True
    assert second[rs.SHEET_LIMITS_KEY]["sha256"] == digest
    del first[rs.SHEET_LIMITS_KEY]
    manifest_file = run / "run_manifest.json"
    manifest_file.write_text(json.dumps(manifest), encoding="utf-8")
    assert case.run(arm="random", reactions=sheet, **agents_on(agents)) == 2
    assert any(
        f"written with user sheet None, and this resume gives {digest}" in o for o in case.output
    ), case.output
    words = "holds no launcher record of the invocation that asked A1"
    for invocations in ([], [manifest["invocations"][1]]):
        held = {**manifest, "invocations": invocations}
        manifest_file.write_text(json.dumps(held), encoding="utf-8")
        assert case.run(arm="random", reactions=sheet, **agents_on(agents)) == 2
        assert any(words in o for o in case.output), case.output
        assert json.loads(manifest_file.read_text(encoding="utf-8")) == held
        case.output.clear()
    assert agents.calls["A1"] == 1


def test_a_variables_file_with_the_sheets_entries_needs_the_sheet(tmp_path, chooser_hook, observer_hook):
    """Amendment 126, item 4 (a1_limits-3, point 3): a --variables file that holds entries of
    the user sheet (the reserved prefix) is refused with the exit of settings where no sheet
    is given, before anything is written: with the agents off, where the search uses it as it
    is, and with the agents on, where it is A1's skeleton and A1 keeps its constraints."""
    case = Case(tmp_path, budget=10)
    case.base = sheet_base(tmp_path)
    variables = json.loads(case.variables.read_text(encoding="utf-8"))
    own = next(c for c in variables["constraints"] if c["id"] == BED_LIMIT_IDS[0])
    variables["constraints"].append({**own, "id": BED_IDS[0]})
    case.variables = tmp_path / "with_sheet_entry.json"
    case.variables.write_text(json.dumps(variables), encoding="utf-8")
    words = (
        f"with_sheet_entry.json holds entries of the user sheet ({BED_IDS[0]}) but no sheet is "
        "given: give --reactions"
    )
    agents, standin = StubAgents(), h.StandIn()
    assert case.run(arm="random", standin=standin) == 2
    on = {**agents_on(agents), "variables": case.variables}
    assert case.run(arm="random", standin=standin, **on) == 2
    assert len([o for o in case.output if words in o]) == 2, case.output
    assert agents.calls["A1"] == 0 and standin.sessions == []
    assert not (case.runs / "cs4_s1_test").exists()


def test_on_a_chain_base_that_names_a_sheet_the_sheets_entries_need_reactions(
    tmp_path, chooser_hook, observer_hook
):
    """The readers' e_launch-4 (h), with push 2 (133.3, item 1; the judge's j_launch-1): on a
    chain base whose hand-over note names a sheet, --reactions left out is refused with exit 7
    before the check of a --variables file that holds the sheet's entries, with the agents off
    and on, before anything is written."""
    sheet = write_sheet(tmp_path, sheet_limit(value=5000.0))
    case = Case(tmp_path, budget=10)
    case.base = sheet_base(tmp_path, "chain_base", sheet=sheet, chain=True)
    variables = json.loads(case.variables.read_text(encoding="utf-8"))
    own = next(c for c in variables["constraints"] if c["id"] == BED_LIMIT_IDS[0])
    variables["constraints"].append({**own, "id": BED_IDS[0]})
    case.variables = tmp_path / "with_sheet_entry.json"
    case.variables.write_text(json.dumps(variables), encoding="utf-8")
    agents, standin = StubAgents(), h.StandIn()
    assert case.run(arm="random", standin=standin) == rs.EXIT_BASE == 7
    on = {**agents_on(agents), "variables": case.variables}
    assert case.run(arm="random", standin=standin, **on) == rs.EXIT_BASE
    words = "--reactions is missing, and the hand-over note names a reactions sheet (SHA-256 "
    assert len([o for o in case.output if words in o and "give --reactions with that sheet" in o]) == 2, (
        case.output
    )
    assert agents.calls["A1"] == 0 and standin.sessions == []
    assert not (case.runs / "cs4_s1_test").exists()


def test_the_command_line_takes_reactions_and_hands_it_to_run(monkeypatch):
    seen = []
    monkeypatch.setattr(rs, "run", lambda **k: seen.append(k) or 0)
    argv = [
        "--base",
        "b",
        "--workbook",
        "w.xlsx",
        "--run-folder",
        "runs/x",
        "--arm",
        "engine",
        "--seed",
        "1",
        "--deadline-min",
        "60",
    ]
    assert rs.main([*argv, "--reactions", "reactions.json"]) == 0
    assert rs.main(argv) == 0
    assert (
        seen[0]["reactions"] == Path("reactions.json") and seen[1]["reactions"] is None
    )


# -- amendment 157, 157.3: the front counts in the run's summary and its JSON line ----------

FRONT_BASE = "SYNTHETIC-base"
FRONT_EPSILON = {
    "capex_MUSD": 0.1,
    "opex_MUSD_y": 0.05,
    "co2e_kg_t": 1.0,
    "energy_GJ_t": 0.1,
    "purity": 0.01,
}
FRONT_COUNTS_EXPECTED = {
    "outside_epsilon_points": 2,
    "outside_epsilon_objective_points": 1,
    "within_epsilon_unknown_points": 0,
    "strict_front_points": 4,
    "distinct_designs": 4,
    "resolved_subjects": 6,
    "resolved_not_delivered": 1,
    "not_delivered_by_disposition": {"verify_failed": 1},
}


def _front_metrics(capex, opex, co2e, purity=0.95):
    return {
        "capex_MUSD": capex,
        "opex_MUSD_y": opex,
        "co2e_kg_t": co2e,
        "energy_GJ_t": 5.0,
        "purity": purity,
    }


def _delivered(eval_id, a, search, verified, within):
    """A delivered point with the keys of ``pareto_front.json`` that the counts read."""
    return {
        "eval_id": eval_id,
        "base_case_id": FRONT_BASE,
        "x": {"a": a, "b": 0.2},
        "metrics_search": search,
        "metrics_verified": verified,
        "verified": True,
        "verification": {
            "re_solved_from": "base.hsc",
            "tolerances": "reporting",
            "max_diff_over_range": 0.0,
            "within_epsilon": within,
        },
    }


def front_standin():
    """157.3, item 3 (a): five delivered points, with F1's rows and dispositions. Point 11 is
    outside epsilon in purity only, and point 12 in capex_MUSD; point 14 plainly dominates
    point 13 (better in capex_MUSD, equal in the other two); points 14 and 15 differ by one
    float step in ``a``. Subject 16 was solved again, did not converge and is not delivered.
    The verify row of another base and the rows of other origins count for nothing."""
    m = _front_metrics
    step = math.nextafter(0.3, 1.0)
    points = [
        _delivered(11, 0.1, m(8.0, 5.0, 40.0), m(8.0, 5.0, 40.0, purity=0.9), False),
        _delivered(12, 0.2, m(10.0, 2.0, 60.0), m(10.5, 2.0, 60.0), False),
        _delivered(13, 0.4, m(12.0, 3.0, 50.0), m(12.0, 3.0, 50.0), True),
        _delivered(14, 0.3, m(11.0, 3.0, 50.0), m(11.0, 3.0, 50.0), True),
        _delivered(15, step, m(11.0, 3.0, 50.0), m(11.0, 3.0, 50.0), True),
    ]
    ok, failed = {"status": "ok"}, {"status": "failed"}
    rows = [{"eval_id": 1, "origin": "base", "base_case_id": FRONT_BASE, "gate": ok}]
    rows += [
        {"eval_id": i, "origin": "init", "base_case_id": FRONT_BASE, "gate": ok}
        for i in range(11, 17)
    ]
    rows += [
        {
            "eval_id": 10 + i,
            "origin": "verify",
            "verifies": i,
            "base_case_id": FRONT_BASE,
            "gate": failed if i == 16 else ok,
        }
        for i in range(11, 17)
    ]
    rows.append(
        {
            "eval_id": 27,
            "origin": "verify",
            "verifies": 17,
            "base_case_id": "SYNTHETIC-other",
            "gate": ok,
        }
    )
    dispositions = {i: "verified_front" for i in range(11, 16)}
    dispositions.update({16: "verify_failed", 2: "dominated"})
    return points, rows, dispositions


def test_front_counts_gives_the_eight_fields_of_structure_4_10():
    """157.3, item 3 (a): the counts of the stand-in's five delivered points, in the order of
    STRUCTURE.md 4.10. Failing first: paper_log had no front_counts."""
    points, rows, dispositions = front_standin()
    counts = paper_log.front_counts(points, rows, dispositions, FRONT_EPSILON, FRONT_BASE)
    assert counts == FRONT_COUNTS_EXPECTED
    assert tuple(counts) == paper_log.FRONT_COUNTS


def test_front_counts_counts_an_unknown_within_epsilon_and_needs_no_rows():
    """STRUCTURE.md 4.10: a point whose within_epsilon is null counts as unknown, not as
    outside; with no rows (the check by hand of 157.3, item 4) nothing was solved again; and an
    objective without a measured epsilon puts no point outside it. Failing first: paper_log had
    no front_counts."""
    points, _, _ = front_standin()
    points[2]["verification"]["within_epsilon"] = None
    counts = paper_log.front_counts(points, [], {}, FRONT_EPSILON, FRONT_BASE)
    assert counts["within_epsilon_unknown_points"] == 1
    assert counts["outside_epsilon_points"] == 2
    assert counts["resolved_subjects"] == counts["resolved_not_delivered"] == 0
    assert counts["not_delivered_by_disposition"] == {}
    no_capex = {k: v for k, v in FRONT_EPSILON.items() if k != "capex_MUSD"}
    counts = paper_log.front_counts(points, [], {}, no_capex, FRONT_BASE)
    assert counts["outside_epsilon_objective_points"] == 0


@pytest.mark.parametrize("given", ["delivery", "no_delivery", "count_fails"])
def test_the_summary_and_the_json_line_carry_f1_s_front_counts(tmp_path, monkeypatch, given):
    """157.3, items 2 and 3 (b): an engine run on the stand-in whose F1 returns an outcome
    writes front.counts into paper_summary.json and into the JSON line: the delivery's counts,
    null where F1 wrote no delivery, and {"error": "Class: text"} where the count fails, the
    exit code unchanged. The F1 failures keep their front (two tests above). Failing first: the
    launcher wrote no counts."""
    from sketch2sim.optim import pareto_run

    points, rows, dispositions = front_standin()
    outcome = types_ns(
        report="report.md",
        finished=True,
        source_notes=[],
        delivery=None if given == "no_delivery" else types_ns(points=tuple(points)),
        verification=types_ns(
            status="verified_front",
            front=[{"eval_id": p["eval_id"]} for p in points],
            rows=tuple(rows),
            dispositions=dispositions,
            epsilon=dict(FRONT_EPSILON),
            base_case_id=FRONT_BASE,
        ),
    )
    monkeypatch.setattr(pareto_run, "finish_nominal_search", lambda *a, **k: outcome)
    if given == "count_fails":

        def fails(*args, **kwargs):
            raise RuntimeError("a synthetic count failure")

        monkeypatch.setattr(paper_log, "front_counts", fails)
    case = Case(tmp_path, budget=10)
    assert case.run(arm="engine") == 0, case.output
    expected = {
        "delivery": FRONT_COUNTS_EXPECTED,
        "no_delivery": None,
        "count_fails": {"error": "RuntimeError: a synthetic count failure"},
    }[given]
    assert case.summary()["front"]["counts"] == expected
    assert case.line()["front"]["counts"] == expected


REPORT_COUNTS = {
    "outside_epsilon_points": 3,
    "outside_epsilon_objective_points": 2,
    "within_epsilon_unknown_points": 1,
    "strict_front_points": 4,
    "distinct_designs": 5,
    "resolved_subjects": 7,
    "resolved_not_delivered": 6,
    "not_delivered_by_disposition": {"dominated": 4, "verify_failed": 2},
}
"""Made-up front counts, each field its own value, so that the report's paragraph is seen to
put each in its place (177.1, item 3)."""


def counts_paragraph(points: int, counts: dict) -> str:
    """The paragraph of front counts that ``report.md`` holds (177.1, item 3; amendment 157,
    157.7, item 1): ``points`` delivered points and the counts of ``front.counts``
    (``STRUCTURE.md`` 4.10), or the error where the count failed. As the report writes a
    cell, an underscore is escaped."""
    if "error" in counts:
        text = f"Front counts (the fields of front.counts): not computed ({counts['error']})."
    else:
        shown = ", ".join(f"{k} = {n}" for k, n in counts["not_delivered_by_disposition"].items())
        text = (
            f"Front counts (the fields of front.counts). Delivered points: {points}. "
            "Outside ε, second solve against search: "
            f"{counts['outside_epsilon_points']} in any reported metric, "
            f"{counts['outside_epsilon_objective_points']} in an objective, "
            f"{counts['within_epsilon_unknown_points']} unknown. "
            f"Not plainly dominated by another delivered point: {counts['strict_front_points']}. "
            f"Distinct designs: {counts['distinct_designs']}. "
            f"Subjects that F1 solved again: {counts['resolved_subjects']}, "
            f"of which not delivered: {counts['resolved_not_delivered']} ({shown or 'none'})."
        )
    return text.replace("_", "\\_")


def delivered(case: Case) -> int:
    """The number of points of the search's ``pareto_front.json``, F1's delivery."""
    front = json.loads((case.search_dir() / "pareto_front.json").read_text(encoding="utf-8"))
    return len(front["points"])


@pytest.mark.parametrize("given", ["counts", "made_up", "count_fails"])
def test_the_chain_report_holds_the_summary_s_front_counts(tmp_path, monkeypatch, given):
    """177.1, item 3 (amendment 157, 157.7, item 1): ``report.md`` of a base made by the chain
    holds one short paragraph of the counts that the summary holds under ``front.counts``,
    from the same function on the same delivery (``STRUCTURE.md`` 4.10): F1's own counts on
    the stand-in; made-up counts, each in its place; and, where the count fails, the error,
    with the run's end unchanged. The bench report takes the same paragraph (the flat
    end-to-end test above). Failing first: the report held no paragraph of counts."""
    if given == "made_up":
        monkeypatch.setattr(paper_log, "front_counts", lambda *a, **k: json.loads(json.dumps(REPORT_COUNTS)))
    elif given == "count_fails":

        def fails(*args, **kwargs):
            raise RuntimeError("a synthetic count failure")

        monkeypatch.setattr(paper_log, "front_counts", fails)
    case = Case(tmp_path, budget=12)
    case.base = h.write_base(tmp_path, "chain_base", stage="spec_loop")
    assert case.run(arm="engine") == 0, case.output
    front = case.summary()["front"]
    assert front["report"] == "chain", front
    counts = front["counts"]
    if given == "made_up":
        assert counts == REPORT_COUNTS
    elif given == "count_fails":
        assert counts == {"error": "RuntimeError: a synthetic count failure"}
    else:
        assert sorted(counts) == sorted(paper_log.FRONT_COUNTS)
    report = (case.search_dir() / "report.md").read_text(encoding="utf-8")
    lines = [line for line in report.splitlines() if line.startswith("Front counts")]
    assert lines == [counts_paragraph(delivered(case), counts)], lines
    if given == "made_up":
        assert lines[0].endswith(
            "unknown. Not plainly dominated by another delivered point: 4. Distinct designs: 5. "
            "Subjects that F1 solved again: 7, of which not delivered: 6 (dominated = 4, "
            "verify\\_failed = 2)."
        )
        assert ": 3 in any reported metric, 2 in an objective, 1 unknown." in lines[0]
    table = "| Subject | Verify row | At limit | Within ε |"  # the delivered points, or none
    before = report.index(table) if table in report else report.index("No verified case was delivered.")
    assert before < report.index(lines[0]) < report.index("Changed front membership.")



# -- the fold of a substituted unit onto its one row of the screening cost (amendment 165) --
#
# Made-up names (RULES.md rule 21). D0 substitutes one unit, CONVERTER, by two plug-flow beds
# and a mixer between them; the spec loop's manifest names the three objects as units of their
# own (by their HYSYS names); the screening cost table holds one row per unit of D0's handle
# table. Before the fold the launcher's engine refused such a base before the first row: "the
# cost table lacks [the three objects]" (machine C's dry run of 5 December).

FOLD_SUBSTITUTION = "made_up_two_beds_and_a_mix"
FOLD_BEDS = ("First bed", "Second bed")
FOLD_D0 = {
    "handle_table": {
        "units": {
            "CONVERTER": {
                "substituted_by": FOLD_SUBSTITUTION,
                "objects": [
                    {"role": "bed", "hysys_name": "First bed", "type": "pfreactorop", "rule": "made up"},
                    {"role": "mixer", "hysys_name": "Quench mix", "type": "mixerop", "rule": "made up"},
                    {"role": "bed", "hysys_name": "Second bed", "type": "pfreactorop", "rule": "made up"},
                ],
                "internal_streams": ["First out", "Mixed"],
            },
            "WARMER": {"hysys_name": "Charge warmer", "type": "heaterop"},
        }
    },
    "structure_operations": {
        "Charge warmer": {
            "type": "heaterop",
            "ports": {"FeedStream": ["Charge"], "ProductStream": ["Warm charge"]},
            "energy": ["Q-warm"],
        },
        "First bed": {
            "type": "pfreactorop",
            "ports": {"Feeds": ["Warm charge"], "Product": ["First out"]},
            "energy": [],
        },
        "Quench mix": {
            "type": "mixerop",
            "ports": {"Feeds": ["First out", "Quench"], "Product": ["Mixed"]},
            "energy": [],
        },
        "Second bed": {
            "type": "pfreactorop",
            "ports": {"Feeds": ["Mixed"], "Product": ["Converted"]},
            "energy": ["Q-cool bed"],
        },
    },
    "tags": {"WARMER": {"utility": "LP Steam"}},
}  # fmt: skip
FOLD_MANIFEST = {
    "streams": {
        "FEED": {
            "hysys_name": "Charge",
            "molar_flow": {"value": 100.0, "unit": "kgmole/h"},
            "composition": {"Light": 0.4, "Heavy": 0.6},
        },
        "QUENCH": {"hysys_name": "Quench"},
        "PRODUCT": {"hysys_name": "Converted"},
    },
    "units": {
        "WARMER": {
            "type": "heaterop",
            "energy_stream": {"hysys_name": "Q-warm", "utility": "LP Steam"},
        },
        "First bed": {"type": "pfreactorop"},
        "Quench mix": {"type": "mixerop"},
        "Second bed": {
            "type": "pfreactorop",
            "energy_stream": {"hysys_name": "Q-cool bed", "utility": "Cooling Water"},
        },
    },
}
FOLD_BED_VARIABLES = (("First_bed_V", "First bed"), ("Second_bed_V", "Second bed"))
"""The two bed variables (id, the bed's HYSYS name), as ``run_search.bed_variables_of`` gives
them."""
FOLD_T_C = {"Charge": 30.0, "Warm charge": 120.0, "First out": 180.0, "Quench": 30.0,
            "Mixed": 150.0, "Converted": 170.0}  # fmt: skip
"""Made-up stream temperatures of the fold's plant (C)."""


def fold_copy(data):
    return json.loads(json.dumps(data))


def fold_plan(manifest=None):
    from sketch2sim.optim import cost_engine

    return cost_engine.plan_from_manifest(
        FOLD_MANIFEST if manifest is None else manifest,
        product="Heavy",
        components=("Light", "Heavy"),
        molecular_weights={"Light": 50.0, "Heavy": 100.0},
        feeds={"FEED": "made_up_feed"},
        credited_streams=(),
    )


def fold_table(d0=None, manifest=None):
    from sketch2sim.optim import screening_sizing as ss

    utilities, provisional = ss.utilities_from_manifest(
        FOLD_MANIFEST if manifest is None else manifest
    )
    return ss.build_cost_table(
        ss.units_from_d0(FOLD_D0 if d0 is None else d0),
        utilities=utilities,
        provisional=provisional,
    )


def fold_physical(volumes=(20.0, 10.0)):
    """The base folder's ``physical.json`` of the fold's plant: each bed's ``volume_m3``."""
    outlets = {"First bed": "First out", "Second bed": "Converted"}
    return {
        "search_settings": [],
        "reporting_settings": [],
        "beds": [
            {"hysys_name": bed, "outlet": outlets[bed], "area_m2": 2.0, "void_fraction": 0.5,
             "volume_m3": volume}
            for bed, volume in zip(FOLD_BEDS, volumes)
        ],
        "reference_flows_kgmole_h": {},
        "feed_materials": {},
        "credited_stream_ids": [],
        "sources": {},
    }  # fmt: skip


def fold_settings(folder):
    """The shipped general template with made-up run inputs and heating values, loaded through
    C0 (A-S2's helper), in ``folder`` only."""
    from sketch2sim.optim.settings import TEMPLATE_PATH, settings_sha256

    from . import a_s2_helpers

    rows = [
        {"component": component, "value": value, "unit": "kJ/mol", "basis": "HHV",
         "source": "Made-up value of a test.", "source_year": 2026}
        for component, value in (("Light", 700.0), ("Heavy", 1400.0))
    ]  # fmt: skip
    run = {"run_name": "made_up_fold", "production_target": 10_000, "product_name": "Heavy",
           "purity_min": 0.9}  # fmt: skip
    data = a_s2_helpers.loaded_template(
        Path(folder), TEMPLATE_PATH, run=run, rows={"tbl_heating_values": rows}
    )
    data["sha256"] = settings_sha256(data)
    return data


def fold_raw(engine, beds=None):
    """A row of every read of the engine's plan, from made-up values; ``beds`` E1's
    ``bed_volumes_m3`` (None: no bed variable wrote one)."""
    raw = {
        "duties_kW": {"WARMER": 800.0, "Second bed": -300.0},
        "power_kW": {},
        "stream_T_C": {},
        "component_flows_kgmole_h": {},
        "costing_stream_P_kPa": {},
        "product": {"heavy_mass_flow_kg_h": 5000.0, "x_heavy": 0.95},
    }
    for entry in engine.read_plan():
        group, key, name = entry["group"], entry["key"], entry["name"]
        if group in ("stream_T_C", "costing_stream_T_C"):
            raw.setdefault(group, {})[key] = FOLD_T_C.get(name, 40.0)
        elif group == "costing_stream_P_kPa":
            raw[group][key] = 600.0
        elif group == "component_flows_kgmole_h":
            raw[group][key] = 10.0
    if beds is not None:
        raw["bed_volumes_m3"] = dict(beds)
    return raw


def test_the_fold_puts_a_substituted_units_objects_on_its_one_row_and_keeps_every_energy_key():
    """Failing first: the engine's plan held the manifest's three objects, which the cost table
    (one row per unit of D0) lacks. The fold maps them onto D0's unit by D0's own keys (the
    objects' HYSYS names); nothing else of the plan changes, so the cooled bed's energy stream
    keeps its key, as E1 reads it."""
    plan, table = fold_plan(), fold_table()
    assert plan.units == ("First bed", "Quench mix", "Second bed", "WARMER")
    assert sorted(table) == ["CONVERTER", "WARMER"]
    fold = rs.fold_screening_units(plan, FOLD_D0, table, beds=FOLD_BED_VARIABLES)
    assert fold.plan.units == ("CONVERTER", "WARMER")
    assert dataclasses.replace(fold.plan, units=plan.units) == plan
    assert [s.key for s in fold.plan.energy_streams] == ["Second bed", "WARMER"]
    assert fold.folded == {"CONVERTER": ("First bed", "Quench mix", "Second bed")}
    assert fold.unnamed == () and fold.unpriced == ()
    assert fold.fold_map == dict.fromkeys(("First bed", "Quench mix", "Second bed"), "CONVERTER")
    line, map_line = fold.lines
    for words in (
        "['First bed', 'Quench mix', 'Second bed'] into D0's unit 'CONVERTER'",
        FOLD_SUBSTITUTION,
        "the sum of the bed volumes of ['First bed', 'Second bed']",
        "['First_bed_V', 'Second_bed_V']",
        "price them; the row's CapEx reads no duty, power or utility): 'Second bed' "
        "(Cooling Water)",
    ):
        assert words in line, line
    assert "fold map" in map_line and str(fold.fold_map) in map_line, map_line


def test_the_fold_leaves_a_base_that_needs_none_as_it_was():
    """A manifest that names D0's substituted unit by its own id (the shape of the bench base)
    gives the very same plan: the engine's configuration hash does not change, and no line is
    printed. A plan or table of another kind (the factory's stand-in tests) passes through."""
    manifest = fold_copy(FOLD_MANIFEST)
    for name in ("First bed", "Quench mix", "Second bed"):
        manifest["units"].pop(name)
    manifest["units"]["CONVERTER"] = {
        "type": "pfreactorop",
        "beds": [{"hysys_name": bed} for bed in FOLD_BEDS],
    }
    plan = fold_plan(manifest)
    fold = rs.fold_screening_units(
        plan, FOLD_D0, fold_table(manifest=manifest), beds=FOLD_BED_VARIABLES
    )
    assert fold.plan is plan and fold.folded == {} and fold.lines == () and fold.unpriced == ()
    stand_in = rs.fold_screening_units("the plan", {}, "the table")
    assert stand_in.plan == "the plan" and stand_in.lines == () and stand_in.unpriced == ()


def test_a_unit_of_the_manifest_on_no_row_or_on_two_rows_is_refused_by_name():
    """(c): every unit of the manifest is on exactly one row of the cost table, or the launcher
    stops and names it."""
    plan, table = fold_plan(), fold_table()
    stray = dataclasses.replace(plan, units=(*plan.units, "STRAY"))
    with pytest.raises(rs._Refused) as caught:
        rs.fold_screening_units(stray, FOLD_D0, table)
    assert caught.value.code == rs.EXIT_SETTINGS
    assert "the manifest's unit 'STRAY' is no unit of D0's handle table" in str(caught.value)
    d0 = fold_copy(FOLD_D0)
    d0["handle_table"]["units"]["OTHER"] = {
        "substituted_by": "made_up_other",
        "objects": [
            {"role": "mixer", "hysys_name": "Quench mix", "type": "mixerop", "rule": "made up"}
        ],
    }
    with pytest.raises(rs._Refused) as caught:
        rs.fold_screening_units(plan, d0, fold_table(d0))
    assert "operation 'Quench mix' stands under D0's units ['CONVERTER', 'OTHER']" in str(
        caught.value
    )


def test_a_fold_whose_row_is_sized_from_its_own_duty_is_refused_with_a_sentence():
    """(c), the fold's limit (STRUCTURE.md section 11): a row sized from a read keyed by its own
    unit (here a heater's duty) cannot fold, as the manifest keys the energy by the objects."""
    d0 = fold_copy(FOLD_D0)
    d0["handle_table"]["units"]["WARMER"] = {
        "substituted_by": "made_up_heater_and_tee",
        "objects": [
            {"role": "heater", "hysys_name": "Charge warmer", "type": "heaterop", "rule": "made up"},
            {"role": "tee", "hysys_name": "Warm split", "type": "teeop", "rule": "made up"},
        ],
    }  # fmt: skip
    d0["structure_operations"]["Warm split"] = {
        "type": "teeop",
        "ports": {"Feeds": ["Warm charge"], "Products": ["Warm A", "Warm B"]},
        "energy": [],
    }
    manifest = fold_copy(FOLD_MANIFEST)
    manifest["units"]["Charge warmer"] = manifest["units"].pop("WARMER")
    manifest["units"]["Warm split"] = {"type": "teeop"}
    with pytest.raises(rs._Refused) as caught:
        rs.fold_screening_units(fold_plan(manifest), d0, fold_table(d0, manifest))
    text = str(caught.value)
    assert "['Charge warmer', 'Warm split'] would fold into D0's unit 'WARMER'" in text, text
    assert "(heater)" in text and "duty" in text, text


def test_a_priced_row_that_no_unit_reaches_stops_and_a_row_without_a_cost_item_is_named():
    """(c) and 166.1, item 3 (c): the engine keeps only the rows of the plan's units, so a priced
    row that no unit of the manifest reaches would lose its CapEx without a word: the launcher
    stops and names it (no base that A-S1 can read holds one). A row without a cost item that no
    unit names is named in a line."""
    d0 = fold_copy(FOLD_D0)
    d0["handle_table"]["units"]["SPARE"] = {"hysys_name": "Spare chiller", "type": "coolerop"}
    d0["structure_operations"]["Spare chiller"] = {"type": "coolerop", "ports": {}, "energy": []}
    with pytest.raises(rs._Refused) as caught:
        rs.fold_screening_units(fold_plan(), d0, fold_table(d0))
    assert caught.value.code == rs.EXIT_SETTINGS
    assert "the rows ['SPARE'] of the cost table are priced" in str(caught.value)
    d0 = fold_copy(FOLD_D0)
    d0["handle_table"]["units"]["BYPASS"] = {"hysys_name": "Bypass valve", "type": "valveop"}
    d0["structure_operations"]["Bypass valve"] = {"type": "valveop", "ports": {}, "energy": []}
    fold = rs.fold_screening_units(fold_plan(), d0, fold_table(d0))
    assert fold.unnamed == ("BYPASS",) and fold.plan.units == ("CONVERTER", "WARMER")
    assert any("rows ['BYPASS'] hold no cost item" in line for line in fold.lines), fold.lines


def test_a_bed_variable_that_no_plug_flow_row_prices_stops_before_the_search():
    """(b): a variable that costs nothing is found before the search starts. A bed variable
    whose bed no plug-flow row of the kept rows holds is refused by the launcher's factory, with
    the variable's id."""
    fold = rs.fold_screening_units(
        fold_plan(), FOLD_D0, fold_table(), beds=(*FOLD_BED_VARIABLES, ("Ghost_V", "Ghost bed"))
    )
    assert fold.unpriced == (("Ghost_V", "Ghost bed"),)
    base = types.SimpleNamespace(
        d0_record=FOLD_D0, manifest=FOLD_MANIFEST, physical=fold_physical()
    )
    with pytest.raises(rs._Refused) as caught:
        rs._default_engine(
            {"sha256": "s"}, fold_plan(), base, bed_variables=(("Ghost_V", "Ghost bed"),)
        )
    assert "costs nothing" in str(caught.value) and "['Ghost_V']" in str(caught.value)
    # amendment 168, 168.3, item 6 (5): the bed's name and the list of rows
    assert "write the beds ['Ghost bed']" in str(caught.value), str(caught.value)
    assert "(its rows: ['CONVERTER', 'WARMER'])" in str(caught.value), str(caught.value)


def test_the_screening_engine_is_built_on_a_folded_base_and_its_reactor_follows_each_bed(
    tmp_path,
):
    """(e) and (b): the launcher's factory builds the engine on the folded base (the shipped
    general template, made-up run inputs); the substituted unit's one row is priced from the
    sum of its beds' volumes and moves with each; without a bed variable each bed is the base
    folder's volume times the scale factor (P12b); the cooled bed's own energy stream stays in
    OpEx under its own key."""
    settings = fold_settings(tmp_path)
    plan = fold_plan()
    base = types.SimpleNamespace(
        d0_record=FOLD_D0, manifest=FOLD_MANIFEST, physical=fold_physical()
    )
    lines: list[str] = []
    engine = rs._default_engine(
        settings, plan, base, bed_variables=FOLD_BED_VARIABLES, echo=lines.append
    )
    assert len(lines) == 2 and "'CONVERTER'" in lines[0] and "fold map" in lines[1], lines
    duties = {e["key"] for e in engine.read_plan() if e["group"] == "duties_kW"}
    assert duties == {"Second bed", "WARMER"}
    utilities = {s.key: s.utility for s in plan.energy_streams}  # E1's, from the manifest

    def point(beds, scale=1.0):
        return engine(
            results=fold_raw(engine, beds), utilities=utilities, settings=settings,
            scale_factor=scale,
        )  # fmt: skip

    def reactor(out):
        return out["e2_breakdown"]["capex_by_unit_MUSD"]["CONVERTER"]["bare_module"]

    at_base = point({"First bed": 20.0, "Second bed": 10.0})
    first = point({"First bed": 26.0, "Second bed": 10.0})
    second = point({"First bed": 20.0, "Second bed": 16.0})
    held = point(None)
    held_larger = point(None, scale=1.5)
    assert set(at_base["e2_breakdown"]["capex_by_unit_MUSD"]) == {"CONVERTER", "WARMER"}
    assert reactor(first) > reactor(at_base) and reactor(second) > reactor(at_base)
    assert reactor(held) == pytest.approx(reactor(at_base))  # 20 + 10 m3 either way
    assert reactor(held_larger) > reactor(held)
    by_unit = [p["e2_breakdown"]["capex_by_unit_MUSD"]["WARMER"] for p in (at_base, first)]
    assert by_unit[0] == by_unit[1]
    assert "Second bed" in at_base["e2_breakdown"]["utility_cost_by_unit_MUSD_y"]


def fold_chain_base(tmp_path, *, stray=False, ports=None):
    """A chain base over the stand-in flowsheet whose D0 record substitutes a made-up unit,
    CONVERTER, by the fake's two beds and a made-up mixer, and whose manifest names the three as
    units of their own; ``stray``: the manifest also names a unit that is on no row; ``ports``:
    each operation's ports in the D0 record (none by default, as the stand-in's)."""
    operations = {
        **h.STRUCTURE_OPERATIONS,
        "Quench mix": {"type": "mixerop", "feeds": [], "products": []},
    }
    for name, given in (ports or {}).items():
        operations[name] = {**operations[name], "ports": given}
    objects = [
        {"role": "bed", "hysys_name": bed, "type": "pfreactorop", "rule": "made up"}
        for bed in h.BEDS
    ]
    objects.append(
        {"role": "mixer", "hysys_name": "Quench mix", "type": "mixerop", "rule": "made up"}
    )
    d0 = {
        **h.D0_RECORD,
        "structure_operations": operations,
        "handle_table": {
            "units": {
                "WARMER": {"hysys_name": next(iter(fake.HEATERS)), "type": "heaterop"},
                "CONVERTER": {"substituted_by": FOLD_SUBSTITUTION, "objects": objects},
                "COLUMN": {"hysys_name": fake.COLUMN, "type": "distillation"},
            }
        },
    }
    stand_in = h.manifest_json(stage=pb.CHAIN_STAGE)
    # the stand-in's units by their type, no tag typed (amendment 168, 168.3, item 6 (6))
    by_type = {unit["type"]: unit for unit in stand_in["units"].values()}
    assert len(by_type) == len(stand_in["units"])
    units = {
        "WARMER": by_type["heaterop"],
        **{bed: {"type": "pfreactorop"} for bed in h.BEDS},
        "Quench mix": {"type": "mixerop"},
        "COLUMN": by_type["distillation"],
    }
    if stray:
        units["STRAY"] = {"type": "mixerop"}
    manifest = {k: v for k, v in stand_in.items() if k != "manifest_sha256"}
    manifest["units"] = units
    manifest["manifest_sha256"] = pb.spec_loop_manifest_sha256(manifest)
    # no credited stream named (the stand-in's None leaves OpEx a gap that stops arm engine)
    physical = {**h.physical_json(), "credited_stream_ids": []}
    return h.write_base(
        tmp_path, "fold_base", stage=pb.CHAIN_STAGE, d0_record=d0, manifest=manifest,
        physical=physical,
    )  # fmt: skip


def test_a_dry_run_on_a_chain_base_with_a_folded_unit_passes_and_names_the_fold(tmp_path):
    """Failing first (the stop of machine C's dry run of 5 Dec, exit 2 before the first row:
    "the cost table lacks [the three objects]"). The launcher's own screening engine (no engine
    given) on the stand-in launcher run's files: its flowsheet is the fake's, its workbook the
    stand-in run's; the substitution, its unit and the mixer are made up."""
    case = Case(tmp_path, budget=10)
    case.base = fold_chain_base(tmp_path)
    code = case.run(dry_run=True, make_engine=None, costing="screening")
    assert code == rs.EXIT_DONE, case.output
    [line] = [o for o in case.output if "folds the manifest's units" in o]
    assert f"{sorted([*h.BEDS, 'Quench mix'])} into D0's unit 'CONVERTER'" in line, line
    assert str(sorted(fake.BED_VOLUMES.values())) in line, line  # both bed variables price it


def test_a_dry_run_whose_manifest_names_a_unit_on_no_row_stops_and_names_it(tmp_path):
    """(c) on the launcher's path: exit 2 before the first row, with the unit's name."""
    case = Case(tmp_path, budget=10)
    case.base = fold_chain_base(tmp_path, stray=True)
    assert case.run(dry_run=True, make_engine=None, costing="screening") == rs.EXIT_SETTINGS
    assert any(
        o.startswith("refused: ") and "the manifest's unit 'STRAY' is no unit" in o
        for o in case.output
    ), case.output


# -- amendment 166, 166.1, item 3: each stop names its unit; the no-op; a held bed; the reads --

FOLD_STOPS = (
    "no_unit_of_d0",
    "an_object_under_two_units",
    "an_object_twice_under_one_unit",
    "a_d0_id_that_is_an_object_of_another_unit",
    "a_unit_by_its_id_and_by_its_objects",
    "a_folded_unit_with_stages_and_a_condenser",
    "a_folded_unit_with_an_efficiency",
    "a_priced_row_that_no_unit_reaches",
)


def fold_stop(case):
    """The plan, the D0 record, the cost table and the provisional tags of one stop of the fold
    (made-up names), and the words that its refusal must hold."""
    from sketch2sim.optim import screening_sizing as ss

    d0, manifest = fold_copy(FOLD_D0), fold_copy(FOLD_MANIFEST)
    units = d0["handle_table"]["units"]
    if case == "no_unit_of_d0":
        manifest["units"]["STRAY"] = {"type": "mixerop"}
        words = "the manifest's unit 'STRAY' is no unit of D0's handle table"
    elif case == "an_object_under_two_units":
        units["OTHER"] = {
            "substituted_by": "made_up_other",
            "objects": [
                {"role": "mixer", "hysys_name": "Quench mix", "type": "mixerop", "rule": "made up"}
            ],
        }
        words = "the operation 'Quench mix' stands under D0's units ['CONVERTER', 'OTHER']"
    elif case == "an_object_twice_under_one_unit":
        units["CONVERTER"]["objects"].append(dict(units["CONVERTER"]["objects"][0]))
        words = "the operation 'First bed' stands under D0's units ['CONVERTER', 'CONVERTER']"
    elif case == "a_d0_id_that_is_an_object_of_another_unit":
        units["Quench mix"] = {"hysys_name": "Side mix", "type": "mixerop"}
        d0["structure_operations"]["Side mix"] = {"type": "mixerop", "ports": {}, "energy": []}
        words = (
            "the manifest's unit 'Quench mix' is D0's unit 'Quench mix' and also an object of "
            "D0's unit 'CONVERTER'"
        )
    elif case == "a_unit_by_its_id_and_by_its_objects":
        manifest["units"]["CONVERTER"] = {"type": "pfreactorop"}
        words = (
            "D0's unit 'CONVERTER' stands in the manifest under its id and as its objects "
            "['First bed', 'Quench mix', 'Second bed'], so it would be costed twice"
        )
    elif case == "a_folded_unit_with_stages_and_a_condenser":
        manifest["units"]["Quench mix"].update(
            energy_streams={"condenser": {"hysys_name": "Q-made-up", "utility": "Cooling Water"}},
            stages={"value": 12},
        )
        words = (
            "the manifest's unit 'Quench mix' would fold into D0's unit 'CONVERTER' but carries "
            "a stage count, a column's condenser or reboiler"
        )
    elif case == "a_folded_unit_with_an_efficiency":
        manifest["units"]["Quench mix"] = {
            "type": "compressor",
            "specs": {"efficiency": {"value": 75, "unit": "%"}},
        }
        words = "'Quench mix' would fold into D0's unit 'CONVERTER' but carries a compressor's"
    else:
        assert case == "a_priced_row_that_no_unit_reaches"
        units["SPARE"] = {"hysys_name": "Spare chiller", "type": "coolerop"}
        d0["structure_operations"]["Spare chiller"] = {
            "type": "coolerop", "ports": {}, "energy": []
        }  # fmt: skip
        words = "the rows ['SPARE'] of the cost table are priced and no unit of the manifest"
    _, provisional = ss.utilities_from_manifest(manifest)
    return fold_plan(manifest), d0, fold_table(d0, manifest), provisional, words


@pytest.mark.parametrize("case", FOLD_STOPS)
def test_each_stop_of_the_fold_names_its_unit(case):
    """166.1, item 3 (a) to (c): each stop of the fold names its unit by the records' own keys
    (made-up names), with exit 2. Repeats are kept, so a set hides no overlap; a unit's stage
    count, a column's duties or an efficiency under a folded unit's name, and a priced row that
    no unit reaches, stop rather than vanish."""
    plan, d0, table, provisional, words = fold_stop(case)
    with pytest.raises(rs._Refused) as caught:
        rs.fold_screening_units(plan, d0, table, beds=FOLD_BED_VARIABLES, provisional=provisional)
    assert caught.value.code == rs.EXIT_SETTINGS
    assert words in str(caught.value), str(caught.value)


def test_the_fold_line_names_the_utility_and_the_provisional_tag_under_a_folded_unit(tmp_path):
    """Amendment 168, 168.3, item 6 (3): a utility or a provisional D0 tag that stands under a
    folded object's name is named in the fold's line. No row reads either (the kinds of row that
    a fold keeps take no class from a utility; OpEx prices the object's own utility), so the
    engine is the engine of the same manifest without the tag (made-up names)."""
    from sketch2sim.optim import screening_sizing as ss

    settings = fold_settings(tmp_path)
    tagged = fold_copy(FOLD_MANIFEST)
    tagged["units"]["Second bed"]["energy_stream"]["d0_tag"] = {
        "utility": "Chilled Water",
        "provisional": True,
    }
    assert ss.utilities_from_manifest(tagged)[1] == {"Second bed": "Chilled Water"}
    engines, lines = [], []
    for manifest in (tagged, FOLD_MANIFEST):
        base = types.SimpleNamespace(
            d0_record=FOLD_D0, manifest=manifest, physical=fold_physical()
        )
        said: list[str] = []
        engines.append(
            rs._default_engine(
                settings, fold_plan(manifest), base, bed_variables=FOLD_BED_VARIABLES,
                echo=said.append,
            )  # fmt: skip
        )
        lines.append(said[0])
    assert "'Second bed' (Cooling Water; D0's provisional tag 'Chilled Water')" in lines[0], lines
    assert "'Second bed' (Cooling Water)" in lines[1], lines
    assert engines[0].configuration_sha256 == engines[1].configuration_sha256


def test_a_bed_that_no_variable_moves_is_priced_at_its_held_volume_times_the_scale_factor(
    tmp_path,
):
    """166.1, item 3, and 165.3 (b): on the folded row a bed that no variable moves is sized from
    the base folder's volume times the point's scale factor and carries FLAG_BED_HELD; the bed
    that a variable moves is the row's own value; the row's CapEx moves with each bed alone."""
    from sketch2sim.optim import screening_sizing as ss

    settings = fold_settings(tmp_path)
    plan = fold_plan()
    base = types.SimpleNamespace(
        d0_record=FOLD_D0, manifest=FOLD_MANIFEST, physical=fold_physical()
    )
    engine = rs._default_engine(settings, plan, base, bed_variables=FOLD_BED_VARIABLES[:1])
    utilities = {s.key: s.utility for s in plan.energy_streams}

    def point(beds, scale):
        return engine(
            results=fold_raw(engine, beds), utilities=utilities, settings=settings,
            scale_factor=scale,
        )  # fmt: skip

    def reactor(out):
        return out["e2_breakdown"]["capex_by_unit_MUSD"]["CONVERTER"]["bare_module"]

    def held_flags(out):
        flags = out["e2_breakdown"]["screening_flags"]["CONVERTER"]
        return [f for f in flags if f.startswith(ss.FLAG_BED_HELD)]

    held = point({"First bed": 20.0}, 1.5)
    given = point({"First bed": 20.0, "Second bed": 10.0 * 1.5}, 1.5)
    assert reactor(held) == pytest.approx(reactor(given))
    [flag] = held_flags(held)
    assert "Second bed" in flag and "First bed" not in flag, flag
    assert held_flags(given) == []
    assert reactor(point({"First bed": 26.0}, 1.5)) > reactor(held)  # the moved bed alone
    assert reactor(point({"First bed": 20.0}, 2.0)) > reactor(held)  # the held bed alone


def test_where_nothing_folds_the_engine_is_the_engine_of_before_the_fold(tmp_path):
    """166.1, item 3 (d): where every unit of the manifest is a unit of D0's handle table, and
    for a unit that D0 substituted by one object (which the manifest names by the unit's id),
    the plan comes back as the very object, byte-equal, no line is printed, and the engine's
    configuration hash is that of the engine built as before the fold (the evaluator's inputs
    hash holds it, so a standing search resumes)."""
    from sketch2sim.optim import cost_engine
    from sketch2sim.optim import screening_sizing as ss

    settings = fold_settings(tmp_path)
    manifest = fold_copy(FOLD_MANIFEST)
    for name in ("First bed", "Quench mix", "Second bed"):
        manifest["units"].pop(name)
    manifest["units"]["CONVERTER"] = {"type": "pfreactorop"}
    one_object = fold_copy(FOLD_D0)
    one_object["handle_table"]["units"]["WARMER"] = {
        "substituted_by": "made_up_heater_as_one",
        "objects": [
            {"role": "heater", "hysys_name": "Charge warmer", "type": "heaterop", "rule": "made up"}
        ],
    }
    for d0 in (FOLD_D0, one_object):
        plan = fold_plan(manifest)
        before = json.dumps(dataclasses.asdict(plan), sort_keys=True)
        base = types.SimpleNamespace(d0_record=d0, manifest=manifest, physical=fold_physical())
        lines: list[str] = []
        engine = rs._default_engine(
            settings, plan, base, bed_variables=FOLD_BED_VARIABLES, echo=lines.append
        )
        table = fold_table(d0, manifest)
        assert rs.fold_screening_units(plan, d0, table).plan is plan and lines == []
        assert json.dumps(dataclasses.asdict(plan), sort_keys=True) == before
        as_before = cost_engine.MetricsEngine(
            settings=settings, plan=plan, cost_table=table, costing_scope="screening",
            base_bed_volumes_m3=rs._held_bed_volumes(ss, base),
        )  # fmt: skip
        assert engine.configuration_sha256 == as_before.configuration_sha256


def test_a_dry_run_with_a_fold_leaves_each_file_of_the_base_folder_as_it_was(tmp_path):
    """166.1, item 3: the base folder's files keep their SHA-256 through a dry run on a base
    whose unit folds (the launcher reads the base folder and writes nothing into it)."""
    case = Case(tmp_path, budget=10)
    case.base = fold_chain_base(tmp_path)
    folder = Path(case.base)

    def digests():
        return {
            str(p.relative_to(folder)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(folder.rglob("*"))
            if p.is_file()
        }

    before = digests()
    code = case.run(dry_run=True, make_engine=None, costing="screening")
    assert code == rs.EXIT_DONE, case.output
    assert digests() == before and len(before) >= 8, before


def fold_ports(mixed):
    """The D0 record's ports of the folded unit's three objects on the stand-in flowsheet: the
    first bed, the mixer (the first bed's outlet and a quench in; ``mixed`` out) and the second
    bed (``mixed`` in), so the folded row reads the stream between the mixer and the second
    bed."""
    first, second = h.BEDS
    feed, quench = sorted(fake.STREAMS)[:2]  # streams that the stand-in's lookup serves
    return {
        first: {"Feeds": [feed], "Product": [h.BEDS[first]]},
        "Quench mix": {"Feeds": [h.BEDS[first], quench], "Product": [mixed]},
        second: {"Feeds": [mixed], "Product": [h.BEDS[second]]},
    }


def test_a_dry_run_whose_folded_row_reads_a_stream_the_base_does_not_serve_stops(tmp_path):
    """166.1, item 3 (e), the risk at row 1: the folded row is priced with the ports of both
    beds, the stream between the mixer and the second bed among them. A stream that the base's
    lookup does not serve would stop E1 at the first row; the dry run finds it without HYSYS
    (exit 2, with the read and the stream)."""
    case = Case(tmp_path, budget=10)
    case.base = fold_chain_base(tmp_path, ports=fold_ports("Made-up mixed"))
    assert case.run(dry_run=True, make_engine=None, costing="screening") == rs.EXIT_SETTINGS
    [line] = [o for o in case.output if o.startswith("refused: ")]
    assert "lookup does not serve" in line and "first row" in line, line
    assert "costing_stream_P_kPa.Made-up mixed (stream 'Made-up mixed')" in line, line
    assert "costing_stream_T_C.Made-up mixed (stream 'Made-up mixed')" in line, line


def test_a_dry_run_whose_folded_row_reads_only_served_streams_passes(tmp_path):
    """166.1, item 3 (e): the same base with a mixed stream that the lookup serves passes the
    dry run, and the fold map stands in its output."""
    served = sorted(fake.STREAMS)[2]
    case = Case(tmp_path, budget=10)
    case.base = fold_chain_base(tmp_path, ports=fold_ports(served))
    code = case.run(dry_run=True, make_engine=None, costing="screening")
    assert code == rs.EXIT_DONE, case.output
    [line] = [o for o in case.output if "fold map" in o]
    assert all(f"'{name}': 'CONVERTER'" in line for name in (*h.BEDS, "Quench mix")), line


def test_two_saves_that_wrote_no_file_in_one_f1_are_both_set_aside(
    short_tmp_path, monkeypatch
):
    """The readers' note on (a) (the advising session's message of 5 Dec, about 20:56 UTC):
    two lost saves in one F1. The launcher with the real F1 and its cold verification on the
    stand-in (the flat base, with the initial design rule); each verify save writes its file
    but the first two, which return and write nothing. The run ends 0 with a verified front;
    front.counts names two subjects as verify_unsaved; the record holds two lines, one for
    each lost case, in their order; a second start of the same command ends 0, solves
    nothing and writes no third line."""
    tmp_path = short_tmp_path
    backend = fake.FakeHysys()
    real_save = backend.save
    lost = []

    def save(path, case_object):
        real_save(path, case_object)
        target = Path(path)
        if target.parent.name == "verified":
            if len(lost) >= 2:
                data = b"SYNTHETIC verified case " + target.name.encode("ascii")
                target.write_bytes(data)
            else:
                lost.append(target.name)  # the save returned and wrote no file

    monkeypatch.setattr(backend, "save", save)
    case = Case(tmp_path, budget=60)
    case.base = h.write_flat_base(tmp_path)
    case.variables = tmp_path / "flat_variables.json"
    case.variables.write_text(
        json.dumps(h.flat_variables_json(held=("T101_P",))), encoding="utf-8"
    )
    start = dict(arm="engine", verify_front=True, init_rule=True)
    assert case.run(standin=h.StandIn(backend), **start) == 0, case.output
    front = case.summary()["front"]
    assert front["verification"] == "verified_front" and front["verified_points"] >= 1
    assert front["counts"]["not_delivered_by_disposition"].get("verify_unsaved") == 2
    record = case.search_dir() / "verified_unsaved.jsonl"
    lines = record.read_text(encoding="utf-8").splitlines()
    assert len(lost) == 2
    assert [json.loads(line)["case"] for line in lines] == [
        f"verified/{n}" for n in lost
    ]
    rows = case.rows()
    assert case.run(standin=h.StandIn(backend), **start) == 0, case.output
    assert case.summary()["front"]["verification"] == "verified_front"
    assert case.rows() == rows
    assert record.read_text(encoding="utf-8").splitlines() == lines
    assert len(lost) == 2


def test_an_f1_stopped_after_a_line_of_unsaved_cases_resumes_and_keeps_its_line(
    short_tmp_path, monkeypatch
):
    """The readers' note on (a) (the advising session's message of 5 Dec, about 20:56 UTC): a
    resume of an F1 that stopped after a line of verified_unsaved.jsonl was written. F1's
    first verify save returns and writes nothing (its line is written, its subject set
    aside); the session refuses the restart for F1's third verify (RestartLimit, (c)): the
    run ends 9 with the line in place. The same command again, with a session that solves and
    saves, ends 0 with a verified front that names the lost subject as verify_unsaved; it
    adds no search row, keeps the first two verify rows, does not solve the lost subject
    again, solves the refused one, and writes no second line."""
    from sketch2sim.optim import evaluator as e1
    from sketch2sim.optim.hysys import RestartLimit

    tmp_path = short_tmp_path
    backend = fake.FakeHysys()
    real_save = backend.save
    lost = []

    def save(path, case_object):
        real_save(path, case_object)
        target = Path(path)
        if target.parent.name == "verified":
            if lost:
                data = b"SYNTHETIC verified case " + target.name.encode("ascii")
                target.write_bytes(data)
            else:
                lost.append(target.name)  # the save returned and wrote no file

    real_evaluate = e1.Evaluator.evaluate
    asked = []
    refuse = [3]  # the verify that meets the limit; emptied for the second start

    def evaluate(self, request, *args, **kwargs):
        if request.origin == "verify":
            asked.append(request.verifies)
            if refuse and len(asked) == refuse[0]:
                raise RestartLimit("42 consecutive restarts with no completed solve")
        return real_evaluate(self, request, *args, **kwargs)

    monkeypatch.setattr(backend, "save", save)
    monkeypatch.setattr(e1.Evaluator, "evaluate", evaluate)
    case = Case(tmp_path, budget=60)
    case.base = h.write_flat_base(tmp_path)
    case.variables = tmp_path / "flat_variables.json"
    case.variables.write_text(
        json.dumps(h.flat_variables_json(held=("T101_P",))), encoding="utf-8"
    )
    start = dict(arm="engine", verify_front=True, init_rule=True)
    assert case.run(standin=h.StandIn(backend), **start) == 9, case.output
    ended = case.manifest()["invocations"][-1]["ended"]
    assert ended.startswith(
        "stop: F1/F2 failed: F1 stopped at the session's restart limit"
    ), ended
    record = case.search_dir() / "verified_unsaved.jsonl"
    [line] = record.read_text(encoding="utf-8").splitlines()
    first = [r for r in case.rows() if r["origin"] == "verify"]
    assert [r["verifies"] for r in first] == asked[:2] and len(asked) == 3
    lost_subject, refused = asked[0], asked[2]
    assert lost == [f"{lost_subject}.hsc"]
    assert json.loads(line)["subject"] == lost_subject
    assert json.loads(line)["case"] == f"verified/{lost[0]}"
    search_rows = [r for r in case.rows() if r["origin"] != "verify"]
    refuse.clear()
    asked.clear()
    assert case.run(standin=h.StandIn(backend), **start) == 0, case.output
    assert case.line()["exit"] == 0
    front = case.summary()["front"]
    assert front["verification"] == "verified_front" and front["verified_points"] >= 1
    assert front["counts"]["not_delivered_by_disposition"].get("verify_unsaved") == 1
    rows = case.rows()
    assert [r for r in rows if r["origin"] != "verify"] == search_rows
    verifies = [r for r in rows if r["origin"] == "verify"]
    assert verifies[: len(first)] == first
    assert refused in asked and lost_subject not in asked
    assert record.read_text(encoding="utf-8").splitlines() == [line]
    assert len(lost) == 1
