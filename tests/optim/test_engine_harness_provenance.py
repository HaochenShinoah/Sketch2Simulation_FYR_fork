"""Pre-solve provenance for the analytical harness. All outputs live in pytest temp directories."""

from __future__ import annotations

import copy
import hashlib
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from threading import Barrier

import pytest

from sketch2sim.optim.engine.harness import nsga2, provenance, runner
from sketch2sim.optim.engine.harness.multiobjective import VEHICLE_SAFETY
from sketch2sim.optim.engine.harness.problems import Outcome, all_problems
from sketch2sim.optim.engine.harness.williams_otto import WilliamsOttoProblem
from sketch2sim.optim.engine.space import Candidate, ObjectiveSpec, SearchSpec


def _begin(out=None, *, problem=VEHICLE_SAFETY, **options):
    return provenance.begin_harness_run(
        problem,
        arm="analytic",
        seed=options.pop("seed", 1),
        settings=options.pop("settings", {"allowance": 20}),
        out=out,
        **options,
    )


def _read(folder, name):
    return json.loads((folder / name).read_bytes())


def _contents(folder):
    return {p.name: p.read_bytes() for p in folder.iterdir()}


def test_scope_and_problem_semantics():
    with _begin() as run:
        values = run.evidence
        spec = VEHICLE_SAFETY.spec()
        assert (
            values["engine_sha256"]["harness/nsga2.py"]
            == hashlib.sha256(
                provenance._OPTIM.joinpath("engine/harness/nsga2.py").read_bytes()
            ).hexdigest()
        )
        assert {"evaluator.py", "variables.py", "settings/loader.py"} <= values[
            "dependency_sha256"
        ].keys()
        assert values["problem"]["objectives"] == [
            {"id": obj.id, "direction": "min", "unit": None} for obj in spec.objectives
        ]
        assert [c["initial"] for c in values["problem"]["candidates"]] == list(
            spec.held.values()
        )
        assert values["problem"]["definition"]["fields"]["failure"] is not None
        assert values["packages"]["pymoo"]
        assert run.replay is None
        values["settings"].clear()
        assert run.evidence["settings"] == {"allowance": 20}
        run.finish([], {"stop": "smoke"})


def test_runs_separate_problem_inputs_and_actual_observations():
    problem = WilliamsOttoProblem("wo", noise_sigma=0.0)
    with (
        _begin(problem=problem) as first,
        _begin(problem=problem) as repeat,
        _begin(seed=2, problem=problem) as seeded,
        _begin(problem=replace(problem, noise_sigma=0.1)) as noisy,
    ):
        assert first.input_sha256 == repeat.input_sha256 != seeded.input_sha256
        assert first.problem_sha256 == seeded.problem_sha256 != noisy.problem_sha256
        assert first.source_run_id != repeat.source_run_id
        assert first.evidence["problem"]["definition"]["fields"]["noise_sigma"] == 0.0
        for run in (first, repeat, seeded, noisy):
            run.finish([], {})


def test_named_output_is_reserved_before_evaluation(tmp_path, monkeypatch):
    problem = all_problems()["vehicle_safety"]
    original = nsga2._Evaluations.__call__
    claims = []

    def observe(self, x):
        claims.append(_read(tmp_path, "run.json")["provenance"])
        return original(self, x)

    monkeypatch.setattr(nsga2._Evaluations, "__call__", observe)
    first = nsga2.run_nsga2(problem, 3, 7, tmp_path, pop_size=4)
    assert len(claims) == 7 and {c["status"] for c in claims} == {"running"}
    assert {c["input_sha256"] for c in claims} == {
        first.run["provenance"]["input_sha256"]
    }
    assert {c["source_run_id"] for c in claims} == {
        first.run["provenance"]["source_run_id"]
    }
    assert [r["generation"] for r in first.rows] == [1] * 4 + [2] * 3
    assert [r["design_role"] for r in first.rows] == ["base"] + [None] * 6
    assert all(r["origin"] == "nsga2" for r in first.rows)
    before = _contents(tmp_path)
    repeat = nsga2.run_nsga2(problem, 3, 7, tmp_path, pop_size=4)
    assert repeat == first and _contents(tmp_path) == before and len(claims) == 7
    with pytest.raises(FileExistsError):
        nsga2.run_nsga2(problem, 4, 7, tmp_path, pop_size=4)
    assert _contents(tmp_path) == before and len(claims) == 7
    ordinary = nsga2.run_nsga2(problem, 3, 4, base_first=False, pop_size=4)
    assert all(r["design_role"] is None for r in ordinary.rows)


def test_scalar_settings_and_pre_solve_identity(tmp_path, monkeypatch):
    original = runner.StandInEvaluator.evaluate
    observed = []

    def inspect(self, request):
        observed.append(_read(tmp_path, "run.json")["provenance"]["input_sha256"])
        return original(self, request)

    monkeypatch.setattr(runner.StandInEvaluator, "evaluate", inspect)
    summary = runner.run_single_objective("branin_c20", 2, 3, tmp_path)
    record = _read(tmp_path, "run.json")
    assert observed and set(observed) == {summary["input_sha256"]}
    assert summary["source_run_id"] == record["provenance"]["source_run_id"]
    assert (
        _read(tmp_path, "optimizer_config.json")["settings_sha256"]
        == record["provenance"]["settings_sha256"]
    )
    count = len(observed)
    assert runner.run_single_objective("branin_c20", 2, 3, tmp_path) == summary
    assert len(observed) == count


@pytest.mark.parametrize(
    "file", ["run.json", "summary.json", "rows.jsonl", "foreign.txt"]
)
def test_foreign_and_partial_precede_solver(tmp_path, monkeypatch, file):
    (tmp_path / file).write_bytes(b"earlier data")
    monkeypatch.setattr(
        nsga2, "_algorithm", lambda *args: pytest.fail("native solver entered")
    )
    with pytest.raises(FileExistsError, match="already holds"):
        nsga2.run_nsga2(VEHICLE_SAFETY, 3, 3, tmp_path)
    assert _contents(tmp_path) == {file: b"earlier data"}


def test_error_preserves_observed_partial_rows_and_identity(tmp_path):
    seen = []
    with pytest.raises(RuntimeError):
        with _begin(tmp_path) as run:
            seen_id = run.source_run_id
            run.track(seen)
            seen.append({"eval_id": 1, "measured": 2.1})
            run.observe(seen[-1])
            raise RuntimeError("synthetic stop")
    assert _read(tmp_path, "run.json")["provenance"]["status"] == "incomplete"
    assert _read(tmp_path, "run.json")["provenance"]["source_run_id"] == seen_id
    assert _read(tmp_path, "rows.jsonl") == seen[0]
    before = _contents(tmp_path)
    with pytest.raises(FileExistsError):
        _begin(tmp_path)
    assert _contents(tmp_path) == before


def test_digest_changed_in_solver(tmp_path, monkeypatch):
    engine, dependencies = provenance._sources()
    state = {"changed": False}

    def sources():
        effective = {**engine}
        if state["changed"]:
            effective["harness/nsga2.py"] = "0" * 64
        return effective, dependencies

    monkeypatch.setattr(provenance, "_sources", sources)
    original = nsga2._Evaluations.__call__

    def change(self, x):
        state["changed"] = True
        return original(self, x)

    monkeypatch.setattr(nsga2._Evaluations, "__call__", change)
    with pytest.raises(ValueError, match="inputs changed"):
        nsga2.run_nsga2(VEHICLE_SAFETY, 9, 4, tmp_path, pop_size=4)
    assert len((tmp_path / "rows.jsonl").read_bytes().splitlines()) == 4
    record = _read(tmp_path, "run.json")
    assert record["provenance"]["status"] == "incomplete"
    assert record["changed_inputs"]["engine_sha256"]["harness/nsga2.py"] == [
        engine["harness/nsga2.py"],
        "0" * 64,
    ]
    assert (
        record["provenance"]["engine_sha256"]["harness/nsga2.py"]
        == engine["harness/nsga2.py"]
    )
    assert _read(tmp_path, "summary.json")["rows"] == 4
    with pytest.raises(FileExistsError):
        nsga2.run_nsga2(VEHICLE_SAFETY, 9, 4, tmp_path, pop_size=4)


def test_simultaneous_writers(tmp_path):
    barrier = Barrier(2)

    def attempt():
        try:
            arm = _begin(tmp_path)
        except FileExistsError:
            barrier.wait(timeout=15)
            return False
        with arm:
            barrier.wait(timeout=15)
            arm.finish([], {})
            return True

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(lambda _: attempt(), range(2))) == [False, True]
    assert _read(tmp_path, "run.json")["provenance"]["status"] == "complete"


def test_verifier_checks_observations_and_inputs(tmp_path):
    rows = [{"eval_id": 1, "value": 3.125}]
    with _begin(tmp_path) as run:
        for row in rows:
            run.observe(row)
        _, _, record = run.finish(rows, {"rows": 1})
    assert (
        provenance.validate_provenance(record, rows=rows)["input_sha256"]
        == run.input_sha256
    )
    with pytest.raises(ValueError):
        provenance.validate_provenance(record, rows=[{"eval_id": 1, "value": 99}])
    bad = copy.deepcopy(record)
    bad["provenance"]["settings"]["allowance"] = 45
    bad["record_sha256"] = provenance._digest(
        {k: v for k, v in bad.items() if k != "record_sha256"}
    )
    with pytest.raises(ValueError):
        provenance.validate_provenance(bad)
    (tmp_path / "summary.json").write_text("{}")
    before = _contents(tmp_path)
    with pytest.raises(FileExistsError, match="digest mismatch"):
        _begin(tmp_path)
    assert _contents(tmp_path) == before


def test_explicitly_incomplete_unavailable_on_reentry(tmp_path):
    with _begin(tmp_path) as run:
        _, summary, record = run.finish([], {"reason": "unmeasured"}, complete=False)
    assert summary["reason"] == "unmeasured"
    with pytest.raises(ValueError):
        provenance.validate_provenance(record)
    with pytest.raises(FileExistsError):
        _begin(tmp_path)


def test_hard_interruption_retains_the_durable_observation(tmp_path):
    script = """from pathlib import Path
import os, sys
from sketch2sim.optim.engine.harness.multiobjective import VEHICLE_SAFETY
from sketch2sim.optim.engine.harness.provenance import begin_harness_run
with begin_harness_run(VEHICLE_SAFETY, arm='analytic', seed=1, settings={'allowance':20}, out=Path(sys.argv[1])) as run:
    run.observe({'eval_id': 1, 'value': 3.0})
    os._exit(17)
"""
    process = subprocess.run(
        [sys.executable, "-B", "-c", script, str(tmp_path)], check=False
    )
    assert process.returncode == 17
    claim = _read(tmp_path, "run.json")["provenance"]
    assert claim["status"] == "running"
    assert _read(tmp_path, claim["source_run_id"] + ".rows.partial") == {
        "eval_id": 1,
        "value": 3.0,
    }
    before = _contents(tmp_path)
    with pytest.raises(FileExistsError):
        _begin(tmp_path)
    assert _contents(tmp_path) == before


def test_equal_coordinate_observations_stay_separate(tmp_path):
    rows = [{"eval_id": 1, "x": {"x1": 0.5}}, {"eval_id": 2, "x": {"x1": 0.5}}]
    with _begin(tmp_path / "first") as first:
        for row in rows:
            first.observe(row)
        first.finish(rows, {"rows": 2})
    with _begin(tmp_path / "other") as separate:
        assert separate.source_run_id != first.source_run_id
        for row in rows:
            separate.observe(row)
        _, _, record = separate.finish(rows, {"rows": 2})
    assert (
        provenance.validate_provenance(record, rows=rows)["input_sha256"]
        == first.input_sha256
    )
    assert not any(p.name.endswith(".partial") for p in tmp_path.iterdir())


def test_changed_bound_configuration_taints_an_in_memory_run():
    configuration = {"limit": 20}
    with pytest.raises(ValueError, match="inputs changed"):
        with _begin(settings=configuration) as run:
            configuration["limit"] = 21
            run.finish([], {})


def test_reservation_and_optional_file_integrity(tmp_path):
    config = "search.json"
    with _begin(tmp_path, extra_files=(config,)) as run:
        (tmp_path / config).write_text('{"bridge":"evaluated"}')
        run.finish([], {"rows": 0})
    with _begin(tmp_path, extra_files=(config,)) as reused:
        assert reused.replay[1]["rows"] == 0
    (tmp_path / config).write_text('{"bridge":"changed"}')
    with pytest.raises(FileExistsError, match="digest mismatch"):
        _begin(tmp_path, extra_files=(config,))


def test_genuine_seeded_rerun_keeps_a_distinct_observation_sequence(tmp_path):
    problem = VEHICLE_SAFETY
    first = nsga2.run_nsga2(problem, 4, 5, tmp_path / "first", pop_size=4)
    second = nsga2.run_nsga2(problem, 4, 5, tmp_path / "second", pop_size=4)
    assert [r["x"] for r in first.rows] == [r["x"] for r in second.rows]
    ids = [provenance.validate_provenance(r.run, rows=r.rows) for r in (first, second)]
    assert ids[0]["source_run_id"] != ids[1]["source_run_id"]
    assert ids[0]["input_sha256"] == ids[1]["input_sha256"]


def test_completed_native_run_reopens_in_a_fresh_interpreter(tmp_path):
    folder = tmp_path / "fresh"
    program = """from sketch2sim.optim.engine.harness.nsga2 import run_nsga2
from sketch2sim.optim.engine.harness.multiobjective import VEHICLE_SAFETY
import sys
r = run_nsga2(VEHICLE_SAFETY, 7, 4, sys.argv[1], pop_size=4)
print(r.run['provenance']['source_run_id'])
"""
    cmd = [sys.executable, "-B", "-c", program, str(folder)]
    first = subprocess.run(cmd, capture_output=True, text=True, check=True)
    before = _contents(folder)
    second = subprocess.run(cmd, capture_output=True, text=True, check=True)
    assert (
        first.stdout.strip()
        == second.stdout.strip()
        == _read(folder, "run.json")["provenance"]["source_run_id"]
    )
    assert before == _contents(folder)


@pytest.mark.parametrize(
    "extra",
    [("../data.json",), ("other/row.json",), ("Run.json",), ("abc.json", "ABC.json")],
)
def test_extra_artifacts_cannot_escape_or_alias_the_reserved_paths(tmp_path, extra):
    with pytest.raises(ValueError, match="artifact names"):
        _begin(tmp_path, extra_files=extra)
    assert not list(tmp_path.iterdir())


def _offset_problem(offset=0.0, *, decimal_base=False):
    class Analytical:
        name = "offset_analytic"

        def spec(self):
            lo, hi, initial = (0.1, 0.9, 0.11) if decimal_base else (0.0, 1.0, 0.25)
            return SearchSpec(
                (Candidate("x", lo, hi, initial),),
                (ObjectiveSpec("f1"), ObjectiveSpec("f2")),
                (),
            )

        def evaluate(self, x):
            return Outcome(
                False,
                slacks={},
                scaled_slacks={},
                objectives={"f1": float(x[0]) + offset, "f2": 1.0 - float(x[0])},
            )

    return Analytical()


def test_callable_digest_independent_of_inspector_references():
    def nested(value, *, bias=(2.0, -0.0)):
        def inner(x):
            return 2j + x if x in {1, 2, 3} else bias

        return inner(value)

    first = provenance._parameter(nested)
    code = nested.__code__
    retained = [code.co_code, code.co_names, code.co_consts]
    current = provenance._parameter(nested)
    assert retained and first == current
    for child in code.co_consts:
        if hasattr(child, "co_consts"):
            retained.extend([child.co_code, child.co_names, child.co_consts])
    assert provenance._parameter(nested) == first
    assert provenance._code_digest(nested.__code__) != provenance._code_digest(
        (lambda value: value).__code__
    )


def test_different_closed_over_method_cannot_replay_old_measurements(tmp_path):
    first = nsga2.run_nsga2(_offset_problem(), 0, 4, tmp_path, pop_size=4)
    same = nsga2.run_nsga2(_offset_problem(), 0, 4, tmp_path, pop_size=4)
    assert same == first
    shifted = _offset_problem(50.0)
    before = _contents(tmp_path)
    with pytest.raises(FileExistsError, match="different run inputs"):
        nsga2.run_nsga2(shifted, 0, 4, tmp_path, pop_size=4)
    assert _contents(tmp_path) == before
    measured = nsga2.run_nsga2(shifted, 0, 4, pop_size=4)
    assert (first.rows[0]["metrics"]["f1"], measured.rows[0]["metrics"]["f1"]) == (
        0.25,
        50.25,
    )
    assert (
        first.run["provenance"]["problem_sha256"]
        != measured.run["provenance"]["problem_sha256"]
    )


@dataclass(frozen=True)
class _MethodSource:
    gain: float

    def evaluate(self, x, offset=0.25):
        return Outcome(
            False,
            slacks={},
            scaled_slacks={},
            objectives={"f1": self.gain * float(x[0]) + offset, "f2": float(x[0])},
        )


def test_method_defaults_and_bound_receivers_are_inputs():
    zero, ten = _offset_problem(), _offset_problem()
    zero.evaluate, ten.evaluate = _MethodSource(0).evaluate, _MethodSource(10).evaluate
    assert provenance._problem_inputs(zero) != provenance._problem_inputs(ten)

    def with_default(bias):
        def evaluate(x, *, offset=bias):
            return x + offset

        return evaluate

    zero.evaluate, ten.evaluate = with_default(0), with_default(50)
    assert provenance._problem_inputs(zero) != provenance._problem_inputs(ten)


def test_unknown_binding_before_reservation(tmp_path):
    problem = _offset_problem()
    unknown = object()

    def callback(x):
        return unknown

    problem.evaluate = callback
    with pytest.raises(ValueError, match="unidentified"):
        nsga2.run_nsga2(problem, 7, 3, tmp_path)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("persist", [False, True])
@pytest.mark.parametrize(
    "fault",
    [
        "missing",
        "extra",
        "reordered",
        "duplicate",
        "metric",
        "gate",
        "identity",
        "timing",
        "tracked_view",
    ],
)
def test_seal_requires_original_paid_evidence(tmp_path, persist, fault):
    folder = tmp_path if persist else None
    rows = [
        {
            "eval_id": 1,
            "origin": "base",
            "metrics": {"f1": 1672.42058375},
            "gate": {"status": "ok", "slacks": {"z": 1.0}},
            "acq_s": None,
        },
        {
            "eval_id": 2,
            "origin": "eps_pair",
            "verifies": 1,
            "metrics": {"f1": 1672.5},
            "gate": {"status": "ok", "slacks": {"z": 0.999}},
            "acq_s": None,
        },
    ]
    original = copy.deepcopy(rows)
    with pytest.raises(ValueError, match="observ"):
        with _begin(folder) as run:
            run.track(rows)
            for row in rows:
                run.observe(row)
            if fault == "missing":
                rows.pop()
            elif fault == "extra":
                rows.append({**rows[0], "eval_id": 3})
            elif fault == "reordered":
                rows.reverse()
            elif fault == "duplicate":
                rows[1] = rows[0]
            elif fault == "metric":
                rows[0]["metrics"]["f1"] += 100.0
            elif fault == "gate":
                rows[0]["gate"]["slacks"]["z"] = -1.0
            elif fault == "identity":
                rows[1]["verifies"] = 2
            elif fault == "timing":
                rows[0]["acq_s"] = 0.0
            elif fault == "tracked_view":
                rows.clear()
                run.finish(original, {})
            run.finish(rows, {})
    if persist:
        assert _read(folder, "run.json")["provenance"]["status"] == "incomplete"
        for path in (folder / "rows.jsonl", next(folder.glob("*.rows.partial"))):
            assert [json.loads(v) for v in path.read_bytes().splitlines()] == original


def test_extra_native_timing_requires_actual_generation_annotation():
    with pytest.raises(ValueError, match="final row differs"):
        with _begin() as run:
            row = {"eval_id": 1, "origin": "nsga2", "acq_s": None}
            run.observe(row)
            row["acq_s"] = 10.0
            run.finish([row], {})
    with provenance.begin_harness_run(
        VEHICLE_SAFETY, arm="nsga2", seed=1, settings={}
    ) as run:
        row = {"eval_id": 1, "origin": "nsga2", "generation": 1, "acq_s": None}
        run.observe(row)
        run.finalize_nsga_acquisition(1, 0.01)
        row["acq_s"] = 0.01
        _, _, sealed = run.finish([row], {})
        assert provenance.validate_provenance(sealed, rows=[row])["version"] == 3


def test_normalized_base_is_physically_exact_in_native_solver_and_reporting():
    from sketch2sim.optim.engine.harness.results import (
        BenchmarkRun,
        compare_multiobjective,
    )
    from sketch2sim.optim.engine.space import to_u, to_x

    assert to_x(to_u(0.11, 0.1, 0.9), 0.1, 0.9) != 0.11
    problem = _offset_problem(decimal_base=True)
    measured = nsga2.run_nsga2(problem, 5, 4, pop_size=4)
    first = measured.rows[0]
    assert first["x"] == problem.spec().held == {"x": 0.11}
    assert first["metrics"]["f1"] == 0.11
    assert first["design_role"] == "base"
    report = compare_multiobjective(
        [BenchmarkRun(measured.run, measured.rows, True)],
        expected={("nsga2", 5): measured.run["provenance"]["input_sha256"]},
        budget=4,
    )
    assert report["reference_sources"][0]["eval_id"] == 1
    unforced = nsga2.run_nsga2(problem, 5, 4, pop_size=4, base_first=False)
    assert all(r["design_role"] is None for r in unforced.rows)
    assert first["x"] != unforced.rows[0]["x"]


def test_nested_callable_dataclass_captures_its_effective_method():
    def make_slack(delta):
        @dataclass(frozen=True)
        class Shift:
            def __call__(self, x, u):
                return float(x[0]) + delta

        return Shift()

    base = all_problems()["branin_c20"]
    direct = replace(base, slack=make_slack(0.0))
    changed = replace(base, slack=make_slack(50.0))
    assert provenance._problem_inputs(direct) != provenance._problem_inputs(changed)


def test_captured_container_kind_affects_callable_identity():
    def method(value):
        def shift(x):
            return isinstance(value, tuple)

        return shift

    assert provenance._parameter(method([1])) != provenance._parameter(method((1,)))


def test_duplicate_observation_invalidates_even_when_caller_catches_it(tmp_path):
    row = {"eval_id": 1, "x": {"x1": 0.11}}
    with _begin(tmp_path) as run:
        run.observe(row)
        with pytest.raises(ValueError, match="unique"):
            run.observe(row)
        with pytest.raises(ValueError, match="finished"):
            run.finish([row], {})
    assert _read(tmp_path, "run.json")["provenance"]["status"] == "incomplete"
    assert [
        json.loads(line)
        for line in next(tmp_path.glob("*.rows.partial")).read_bytes().splitlines()
    ] == [row]


def _class_calibrated(bias, *, inherited=False):
    class Plain:
        name = "class_calibrated"
        offset = bias

        def spec(self):
            return SearchSpec(
                (Candidate("x", 0.0, 1.0, 0.25),),
                (ObjectiveSpec("f1"), ObjectiveSpec("f2")),
                (),
            )

        def evaluate(self, x):
            return Outcome(
                False,
                slacks={},
                scaled_slacks={},
                objectives={"f1": float(x[0]) + self.offset, "f2": 1.0 - float(x[0])},
            )

    if not inherited:
        return Plain()

    class Calibration(Plain):
        constants = {"annualized": [bias]}

        @property
        def offset(self):
            return self.calibrated_offset()

        def calibrated_offset(self):
            return self.constants["annualized"][0]

    class DeliveredModel(Calibration):
        pass

    return DeliveredModel()


@pytest.mark.parametrize("inherited", [False, True])
def test_native_class_calibration_controls_replay(tmp_path, inherited):
    def problem(offset):
        return _class_calibrated(offset, inherited=inherited)

    initial = nsga2.run_nsga2(problem(0.0), 1, 4, tmp_path, pop_size=4)
    first_input = initial.run["provenance"]
    assert initial.rows[0]["metrics"]["f1"] == 0.25
    assert nsga2.run_nsga2(problem(0.0), 1, 4, tmp_path, pop_size=4) == initial
    before = _contents(tmp_path)
    with pytest.raises(FileExistsError, match="different run inputs"):
        nsga2.run_nsga2(problem(50.0), 1, 4, tmp_path, pop_size=4)
    assert _contents(tmp_path) == before
    alternate = nsga2.run_nsga2(problem(50.0), 1, 4, pop_size=4)
    assert alternate.rows[0]["metrics"]["f1"] == 50.25
    assert alternate.run["provenance"]["source_run_id"] != first_input["source_run_id"]
    assert (
        alternate.run["provenance"]["problem_sha256"] != first_input["problem_sha256"]
    )


def test_native_changed_then_restored_class_value_keeps_only_incomplete_evidence(
    tmp_path, monkeypatch
):
    problem = _class_calibrated(0.0, inherited=True)
    original = nsga2._Evaluations.__call__

    def change_one(self, point):
        if len(self.rows) != 1:
            return original(self, point)
        problem.constants["annualized"][0] = 50.0
        try:
            return original(self, point)
        finally:
            problem.constants["annualized"][0] = 0.0

    monkeypatch.setattr(nsga2._Evaluations, "__call__", change_one)
    with pytest.raises(ValueError, match="class calibration changed"):
        nsga2.run_nsga2(problem, 2, 4, tmp_path, pop_size=4)
    incomplete = _read(tmp_path, "run.json")
    assert incomplete["provenance"]["status"] == "incomplete"
    rows = [json.loads(v) for v in (tmp_path / "rows.jsonl").read_bytes().splitlines()]
    assert len(rows) == 2
    assert rows[0]["metrics"]["f1"] == 0.25
    assert rows[1]["metrics"]["f1"] == rows[1]["x"]["x"] + 50.0
    assert problem.offset == 0.0
    with pytest.raises(FileExistsError):
        nsga2.run_nsga2(problem, 2, 4, tmp_path, pop_size=4)


def test_unverifiable_class_descriptor_is_refused_before_solving(tmp_path, monkeypatch):
    problem = _class_calibrated(1.0)

    class Setting:
        def __get__(self, instance, owner):
            raise AssertionError("a custom descriptor must not execute")

    type(problem).offset = Setting()
    monkeypatch.setattr(
        nsga2, "_algorithm", lambda *args: pytest.fail("native solver was entered")
    )
    with pytest.raises(ValueError, match="unverifiable class calibration descriptor"):
        nsga2.run_nsga2(problem, 1, 4, tmp_path, pop_size=4)
    assert not list(tmp_path.iterdir())


def test_older_class_unbound_seal_cannot_be_read_as_current_evidence():
    with _begin() as run:
        _, _, record = run.finish([], {})
    record["provenance"]["version"] = 2
    record["provenance"]["input_sha256"] = provenance._digest(
        {key: record["provenance"][key] for key in provenance._INPUT_FIELDS}
    )
    record["record_sha256"] = provenance._digest(
        {key: value for key, value in record.items() if key != "record_sha256"}
    )
    with pytest.raises(ValueError, match="provenance"):
        provenance.validate_provenance(record, rows=[])
