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

import hashlib
import itertools
import json
import math
from pathlib import Path

import pytest

from sketch2sim.optim import gate, paper_log
from sketch2sim.optim import plain_base as pb
from sketch2sim.optim import run_search as rs
from sketch2sim.optim.engine.hypervolume import hypervolume
from sketch2sim.optim.evaluator import SEARCH_ORIGINS, Ledger

from . import a_s1_helpers as h
from . import fake_hysys as fake
from .fake_hysys import no_real_hysys  # noqa: F401  (the autouse guard)

OBJECTIVES = ("capex_MUSD", "opex_MUSD_y", "co2e_kg_t")
HELD = ("purge", "H2_to_tol_fresh", "T101_rec", "T101_P", "R101_V1", "R101_V2")
"""Held at initial in most runs (empty opposed_by): the search moves H101_Tout and
E102_Tout, so a small budget reaches every phase it can."""


# -- the two stand-ins of this file ---------------------------------------------------------


class StandInEngine:
    """E2's stand-in: SYNTHETIC objectives from the two duties and the bed volumes."""

    version = "a-s1-standin-engine-1"
    configuration_sha256 = None

    def __init__(self, missing=None):
        self.missing_by_objective = dict(missing or {})
        self.calls = 0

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

    def __call__(self, *, results, utilities, settings):
        self.calls += 1
        heater = abs(results["duties_kW"]["H-101"])
        cooler = abs(results["duties_kW"]["E-102"])
        beds = sum((results.get("bed_volumes_m3") or {}).values())
        capex = 1.0 + 0.02 * beds + 1e-4 * cooler
        return {
            "metrics": {
                "capex_MUSD": capex,
                "opex_MUSD_y": 0.5 + 1e-4 * heater + 2e-5 * cooler,
                "energy_GJ_t": 1e-3 * (heater + cooler),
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
    """The signatures of A-S2's ``hv_frame`` (A-S2 brief, step 7), for tests only."""

    @staticmethod
    def fixed_frame(base_metrics, *, margin=0.5):
        return {
            "objectives": list(OBJECTIVES),
            "base": {k: base_metrics[k] for k in OBJECTIVES},
            "scale": {k: abs(base_metrics[k]) for k in OBJECTIVES},
            "reference": {k: margin for k in OBJECTIVES},
            "margin": margin,
            "rule": "z = (f - f_base) / |f_base|; reference z = +margin",
        }

    @staticmethod
    def normalise(row_metrics, frame):
        return tuple(
            (row_metrics[k] - frame["base"][k]) / frame["scale"][k] for k in OBJECTIVES
        )

    @classmethod
    def hypervolume_curve(cls, rows, frame):
        points, curve = [], []
        for row in rows:
            if row["feasible"] and row["converged"]:
                points.append(cls.normalise(row["metrics"], frame))
            reference = [frame["reference"][k] for k in OBJECTIVES]
            curve.append((row["eval_index"], hypervolume(points, reference) if points else 0.0))
        return curve

    @staticmethod
    def write_frame(path, frame):
        Path(path).write_text(json.dumps(frame, indent=1), encoding="utf-8")


# -- the setting of one launcher run -------------------------------------------------------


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

    def run(self, name="cs4_s1_test", *, arm="engine", seed=1, standin=None, engine=None, **changes):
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
            echo=self.output.append,
        )
        arguments.update(changes)
        self.last_standin = standin
        return rs.run(**arguments)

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
    assert summary["hv_frame_sha256"] == hashlib.sha256(case.frame.read_bytes()).hexdigest()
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


def test_a_foreign_marker_refuses_before_hysys(tmp_path):
    case = Case(tmp_path)
    case.marker.parent.mkdir(parents=True)
    (case.marker.parent / "HYSYS_IN_USE_A-S2.md").write_text("A-S2 holds HYSYS", encoding="utf-8")
    standin = h.StandIn()
    assert case.run(standin=standin) == 5
    assert standin.sessions == []  # no HYSYS started
    assert "another run holds HYSYS" in case.manifest()["invocations"][-1]["ended"]


def test_refusals_and_their_exit_codes(tmp_path):
    case = Case(tmp_path)
    assert case.run("cs4_full_study") == 4
    assert case.run(arm="grid") == 2
    assert case.run(agents=True) == 2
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


def test_the_dry_run_reports_a_changed_protected_file(tmp_path, monkeypatch):
    case = Case(tmp_path)
    real = rs.LightGate.write

    def write(self, **extra):
        real(self, **extra)
        case.protected[1].write_bytes(b"changed during the dry run")

    monkeypatch.setattr(rs.LightGate, "write", write)
    assert case.run(dry_run=True) == 5
    assert any("CHANGED" in o for o in case.output)


def test_the_command_line_dry_run(tmp_path, capsys):
    case = Case(tmp_path)
    argv = [
        "--base", str(case.base), "--variables", str(case.variables),
        "--workbook", str(case.workbook), "--run-folder", str(case.runs / "cli"),
        "--arm", "lhs", "--seed", "7", "--deadline-min", "5", "--dry-run",
        "--marker", str(case.marker), "--fork-root", str(tmp_path),
        "--protected", str(case.protected[0]), "--protected", str(case.protected[1]),
    ]
    assert rs.main(argv) == 0
    line = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert line["exit"] == 0 and line["arm"] == "lhs" and line["seed"] == 7
    assert rs.main([*argv, "--agents", "on"]) == 2


def test_the_launcher_never_names_the_run_specific_modules():
    """The brief's done check, as a test: these names never appear in the three files."""
    root = Path(rs.__file__).parent
    forbidden = (
        "m2_run3_evidence", "m2_run4_evidence", "m2_run6_evidence", "m2_first_e1",
        "m2_driver", "m2_invocation", "hysys_probes",
    )
    for name in ("run_search.py", "plain_base.py", "paper_log.py"):
        text = (root / name).read_text(encoding="utf-8")
        assert not [f for f in forbidden if f in text], name


def test_the_default_protected_files_are_found_by_name(tmp_path):
    results = tmp_path / "tools" / "some_probes" / "results"
    results.mkdir(parents=True)
    for name in rs.PROTECTED_NAMES:
        (results / name).write_bytes(b"x")
    assert [p.name for p in rs.default_protected(tmp_path)] == list(rs.PROTECTED_NAMES)
    assert rs.default_marker(tmp_path) == tmp_path / "logs" / "notes_A" / "HYSYS_IN_USE_A-S1.md"
    assert math.isfinite(1.0)
