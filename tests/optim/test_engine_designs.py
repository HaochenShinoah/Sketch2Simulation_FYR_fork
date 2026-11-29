"""Tests of E3's two designs and its files (sketch2sim.optim.engine.designs and .record):
the Morris trajectories and the Sobol design of points 6 and 7 of
``orch_decisions_m_optimizer.md``, and the atomic files of the search folder (point 4).
The SALib tests and the SciPy tests skip separately, each through its own fixture."""

from __future__ import annotations

import dataclasses
import json
import math
import os
import sys
import types
import warnings
from pathlib import Path
from types import MappingProxyType

import numpy as np
import pytest

from sketch2sim.optim.engine import designs
from sketch2sim.optim.engine.designs import (
    MORRIS_DELTA,
    MORRIS_LEVELS,
    SOBOL_POWER_OF_TWO_WARNING,
    DesignError,
    Trajectory,
    morris_trajectories,
    sobol_points,
)
from sketch2sim.optim.engine.record import (
    CONFIG_JSON,
    SCREENING_JSON,
    SEARCH_JSON,
    RecordError,
    SearchRecord,
    read_json,
    write_json_atomic,
)

GRID = (0.0, 1 / 3, 2 / 3, 1.0)  # the four Morris levels in unit coordinates (point 6)
BAD_COUNTS = [0, -1, True, np.True_, 2.0, "2", None]
BAD_SEEDS = [-1, True, False, np.True_, 1.5, "0", None]
BAD_ARGS = (  # refused (count, count, seed): below the minimum, a bool, no integer
    [(c, 1, 0) for c in BAD_COUNTS]
    + [(1, c, 0) for c in BAD_COUNTS]
    + [(1, 1, s) for s in BAD_SEEDS]
)


@pytest.fixture
def salib():
    """SALib's Morris sampler; the SALib tests alone skip without it."""
    return pytest.importorskip("SALib.sample.morris")


@pytest.fixture
def qmc():
    """SciPy's quasi-Monte Carlo module; the SciPy tests alone skip without it."""
    return pytest.importorskip("scipy.stats.qmc")


def _suspected(why: str) -> pytest.MarkDecorator:
    """A case this file's author found as a suspected bug, fixed in the module since:
    the mark expects no failure any more (it never skips)."""
    return pytest.mark.skipif(False, reason=f"fixed: {why}")


def _names(folder: Path) -> list[str]:
    return sorted(p.name for p in folder.iterdir())


def _same(a: list[Trajectory], b: list[Trajectory]) -> bool:
    return len(a) == len(b) and all(
        np.array_equal(x.points, y.points) and x.moved == y.moved for x, y in zip(a, b)
    )


def _global_state_kept(before: tuple) -> bool:
    after = np.random.get_state()
    return np.array_equal(before[1], after[1]) and before[2:] == after[2:]


# -- Morris (point 6) -------------------------------------------------------------------


@pytest.mark.parametrize(("d", "r"), [(1, 1), (2, 3), (6, 4)])
def test_r_trajectories_of_d_plus_one_points_on_the_grid(salib, d, r) -> None:
    trajectories = morris_trajectories(d, r, 11)
    assert len(trajectories) == r
    for t in trajectories:
        assert isinstance(t, Trajectory) and t.points.shape == (d + 1, d)
        near = np.isclose(t.points[..., None], GRID, rtol=0.0, atol=1e-12)
        assert near.any(axis=-1).all()
        assert isinstance(t.moved, tuple) and all(type(i) is int for i in t.moved)
        assert sorted(t.moved) == list(range(d))  # every variable once
        for k, i in enumerate(t.moved):
            step = t.points[k + 1] - t.points[k]
            assert np.flatnonzero(step).tolist() == [i]  # exactly one variable moves
            assert step[i] == (MORRIS_DELTA if t.step_is_up(k) else -MORRIS_DELTA)


def test_a_morris_seed_repeats_exactly_another_differs_all_levels_occur(salib) -> None:
    state = np.random.get_state()
    first = morris_trajectories(4, 10, 2)
    assert _same(first, morris_trajectories(4, 10, 2))
    assert _same(first, morris_trajectories(np.int64(4), np.int32(10), np.int64(2)))
    assert not _same(first, morris_trajectories(4, 10, 0))
    assert _same(morris_trajectories(2, 2, 0), morris_trajectories(2, 2, 0))  # seed 0
    assert len(morris_trajectories(2, 1, 2**32 - 1)) == 1  # a stream seed is 32-bit
    assert _global_state_kept(state)  # SALib draws from its own default_rng(seed)
    values = np.concatenate([t.points.ravel() for t in first])
    for level in GRID:
        assert np.isclose(values, level, rtol=0.0, atol=1e-12).any()
    ups = [t.step_is_up(k) for t in first for k in range(4)]
    assert 0 < sum(ups) < len(ups)  # both directions


def test_salib_gets_four_levels_unit_bounds_no_selection_and_an_int_seed(
    salib, monkeypatch
) -> None:
    assert MORRIS_LEVELS == 4
    assert MORRIS_DELTA == pytest.approx(2 / 3, rel=0, abs=1e-15)
    assert salib._compute_delta(MORRIS_LEVELS) == MORRIS_DELTA  # SALib 1.6.0's Delta
    real, calls = salib.sample, []

    def spy(problem, N, **kwargs):
        calls.append((dict(problem), N, kwargs))
        return real(problem, N, **kwargs)

    monkeypatch.setattr(salib, "sample", spy)
    morris_trajectories(3, 2, np.int64(7))
    [(problem, n, kwargs)] = calls
    assert problem["num_vars"] == 3 and problem["bounds"] == [[0.0, 1.0]] * 3
    assert len(set(problem["names"])) == 3 and n == 2
    assert kwargs["num_levels"] == MORRIS_LEVELS
    assert kwargs["optimal_trajectories"] is None  # r random trajectories, no selection
    assert type(kwargs["seed"]) is int and kwargs["seed"] == 7


_D = 2 / 3
BROKEN = {  # SALib outputs for d = 2, r = 1 that are no Morris trajectory
    "two_rows_not_three": [[0.0, 0.0], [_D, 0.0]],
    "two_moved": [[0.0, 0.0], [_D, _D], [_D, 0.0]],
    "none_moved": [[0.0, 0.0], [0.0, 0.0], [_D, 0.0]],
    "one_moved_twice": [[0.0, 0.0], [_D, 0.0], [0.0, 0.0]],
}


@pytest.mark.parametrize("name", BROKEN)
def test_a_salib_design_of_another_shape_is_refused(salib, monkeypatch, name) -> None:
    samples = np.array(BROKEN[name])
    monkeypatch.setattr(salib, "sample", lambda problem, N, **kw: samples)
    with pytest.raises(DesignError):
        morris_trajectories(2, 1, 0)


@pytest.mark.parametrize("args", BAD_ARGS)
def test_morris_refuses_bad_counts_and_seeds(salib, args) -> None:
    assert issubclass(DesignError, ValueError)
    with pytest.raises(DesignError):
        morris_trajectories(*args)


def test_step_is_up_reads_the_moved_variable() -> None:
    t = Trajectory(np.array([[1 / 3, 1.0], [1.0, 1.0], [1.0, 1 / 3]]), (0, 1))
    assert t.step_is_up(0) is True and t.step_is_up(1) is False
    assert Trajectory(np.array([[2 / 3], [0.0]]), (0,)).step_is_up(0) is False
    with pytest.raises(DesignError):  # past the last step (session M's fix)
        t.step_is_up(2)
    with pytest.raises(dataclasses.FrozenInstanceError):
        t.moved = (1, 0)  # type: ignore[misc]


@_suspected("step_is_up(-1) compares the first and the last point, no refusal")
def test_step_is_up_refuses_a_negative_step() -> None:
    t = Trajectory(np.array([[0.0], [2 / 3]]), (0,))  # its one step goes up
    with pytest.raises((IndexError, DesignError)):
        t.step_is_up(-1)


def test_salib_and_scipy_are_imported_inside_the_two_functions(monkeypatch) -> None:
    names = [v.__name__ for v in vars(designs).values() if type(v) is types.ModuleType]
    assert not [n for n in names if n.split(".")[0] in ("SALib", "scipy")]
    for name in ("SALib", "SALib.sample", "scipy", "scipy.stats"):  # blocked imports
        monkeypatch.setitem(sys.modules, name, None)
    with pytest.raises(DesignError):  # the refusal comes before the import
        morris_trajectories(0, 1, 0)
    with pytest.raises(DesignError):
        sobol_points(1, 0, 0)
    with pytest.raises(ImportError):  # the package is imported at the call
        morris_trajectories(1, 1, 0)
    with pytest.raises(ImportError):
        sobol_points(1, 1, 0)


# -- Sobol (point 7) --------------------------------------------------------------------


def _fake_sobol(short: int = 0, warn: tuple[str, ...] = ()) -> type:
    class Fake:
        def __init__(self, d, **kwargs):
            self.d = d

        def random(self, n):
            for message in warn:
                warnings.warn(message, UserWarning, stacklevel=1)
            return np.zeros((n - short, self.d))

    return Fake


def test_n_sobol_points_never_rounded_and_no_warning_escapes(qmc) -> None:
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        points = sobol_points(14, 6, 3)  # sobol_factor 2 x (d 6 + 1): no power of two
        single = sobol_points(1, 1, 0)
        prefix = sobol_points(5, 6, 3)
    assert [str(w.message) for w in caught] == []
    assert points.shape == (14, 6) and single.shape == (1, 1)
    assert points.dtype == np.float64
    assert (points >= 0.0).all() and (points < 1.0).all()  # in [0, 1)
    assert np.array_equal(prefix, points[:5])  # the first n of one scrambled sequence
    assert np.any(points[0] != 0.0)  # scrambled: the first point is not the origin
    with warnings.catch_warnings(record=True) as caught:  # SciPy's own warning
        warnings.simplefilter("always")
        qmc.Sobol(d=6, scramble=True, rng=3).random(14)
    assert [w.category for w in caught] == [UserWarning]
    assert str(caught[0].message).startswith(SOBOL_POWER_OF_TWO_WARNING)


def test_only_the_power_of_two_warning_is_filtered_and_filters_are_restored(
    qmc, monkeypatch
) -> None:
    loud = (SOBOL_POWER_OF_TWO_WARNING + " n to be a power of 2.", "another warning")
    monkeypatch.setattr(qmc, "Sobol", _fake_sobol(warn=loud))
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        before = list(warnings.filters)
        sobol_points(3, 2, 0)
        assert list(warnings.filters) == before
    assert [str(w.message) for w in caught] == ["another warning"]
    monkeypatch.setattr(qmc, "Sobol", _fake_sobol(short=1))
    with pytest.raises(DesignError):  # SciPy's points of another shape are refused
        sobol_points(4, 2, 0)


def test_a_sobol_seed_repeats_exactly_and_rng_is_the_keyword(qmc) -> None:
    state = np.random.get_state()
    first = sobol_points(7, 3, 11)
    assert np.array_equal(first, sobol_points(7, 3, 11))
    assert np.array_equal(first, sobol_points(np.int64(7), np.int64(3), np.int64(11)))
    assert not np.array_equal(first, sobol_points(7, 3, 12))
    assert np.array_equal(sobol_points(3, 2, 0), sobol_points(3, 2, 0))  # seed 0
    assert sobol_points(3, 2, 2**32 - 1).shape == (3, 2)  # a stream seed is 32-bit
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        assert np.array_equal(first, qmc.Sobol(d=3, scramble=True, rng=11).random(7))
        try:  # the same int under the old seed= gives another scramble (point 7)
            old = qmc.Sobol(d=3, scramble=True, seed=11).random(7)
        except TypeError:  # a later SciPy without seed=
            old = None
    assert old is None or not np.array_equal(first, old)
    assert _global_state_kept(state)


@pytest.mark.parametrize("args", BAD_ARGS)
def test_sobol_refuses_bad_counts_and_seeds(qmc, args) -> None:
    with pytest.raises(DesignError):
        sobol_points(*args)


# -- the files (point 4) ----------------------------------------------------------------

DATA = {
    "seed": 7,
    "numbers": [2**53 + 1, 0.1 + 0.2, 1e300, 5e-324, -0.0],
    "rule": "ε pairs, μ*",
    "nested": {"search_id": "bc-1/s0", "none": None, "flag": True, "empty": []},
}
REFUSED = [math.nan, [1.0, math.inf], {"y": -math.inf}, np.float64("nan"), {1, 2}]
NOT_OBJECTS = ["[]", '[{"seed": 1}]', "0", "false", '"s"', "{"]
NULL = pytest.param("null", marks=_suspected("a stored null opens as an empty record"))


def test_write_json_atomic_writes_lf_ascii_json_and_replaces(tmp_path) -> None:
    path = tmp_path / "out.json"
    write_json_atomic(str(path), DATA)
    raw = path.read_bytes()
    raw.decode("ascii")  # ensure_ascii
    assert raw.endswith(b"\n") and b"\r" not in raw
    back = read_json(path)
    assert back == DATA and list(back) == list(DATA)  # the order of the parts is kept
    assert type(back["seed"]) is int and math.copysign(1.0, back["numbers"][4]) == -1
    write_json_atomic(path, {"seed": 2})
    assert read_json(str(path)) == {"seed": 2}
    assert _names(tmp_path) == ["out.json"]  # no temporary file is left


@pytest.mark.parametrize("bad", REFUSED)
def test_write_json_atomic_refuses_nan_and_keeps_the_old_file(tmp_path, bad) -> None:
    error = TypeError if isinstance(bad, set) else ValueError
    path = tmp_path / SEARCH_JSON
    write_json_atomic(path, {"seed": 1})
    before = path.read_bytes()
    with pytest.raises(error):
        write_json_atomic(path, {"x": bad})
    with pytest.raises(error):
        write_json_atomic(tmp_path / "new.json", {"x": bad})
    assert path.read_bytes() == before
    assert _names(tmp_path) == [SEARCH_JSON]


def test_each_record_write_is_fsynced_beside_its_file_then_replaced(
    tmp_path, monkeypatch
) -> None:
    assert SEARCH_JSON == "search.json" and SCREENING_JSON == "screening.json"
    assert CONFIG_JSON == "optimizer_config.json"
    files = [SEARCH_JSON, CONFIG_JSON, SCREENING_JSON]
    events, held = [], []
    real_fsync, real_replace = os.fsync, os.replace

    def fsync(fd):
        events.append("fsync")
        real_fsync(fd)

    def replace(src, dst):
        src, dst = Path(src), Path(dst)
        assert src.parent == dst.parent and src != dst  # a temporary file beside it
        events.append(dst.name)
        held.append(json.loads(src.read_text(encoding="utf-8")))
        real_replace(src, dst)

    def refuse(src, dst):
        raise PermissionError("the file is held open")

    monkeypatch.setattr(os, "fsync", fsync)
    monkeypatch.setattr(os, "replace", replace)
    record = SearchRecord(tmp_path)
    record.set("seed", 3)
    record.write_config({"engine": "e"})
    record.write_screening({"kept": ["u0"]})
    assert events == [x for name in files for x in ("fsync", name)]
    assert held == [{"seed": 3}, {"engine": "e"}, {"kept": ["u0"]}]
    assert _names(tmp_path) == sorted(files)
    monkeypatch.setattr(os, "replace", refuse)
    with pytest.raises(PermissionError):
        record.set("seed", 4)
    assert read_json(tmp_path / SEARCH_JSON) == {"seed": 3}  # a failed replace keeps it


@pytest.mark.parametrize(
    "content",
    [b'{"seed": 1', b"", b"\xff\xfe{}", b"{'seed': 1}", b'{"a": 1} {"b": 2}', None],
    ids=["cut", "empty", "not_utf8", "single_quotes", "two_values", "a_folder"],
)
def test_read_json_refuses_what_is_no_json(tmp_path, content) -> None:
    path = tmp_path / "stored.json"
    if content is None:
        path.mkdir()
    else:
        path.write_bytes(content)
    with pytest.raises(RecordError):
        read_json(path)


@_suspected("read_json reads NaN, which write_json_atomic refuses to write")
def test_read_json_refuses_nan(tmp_path) -> None:
    path = tmp_path / SEARCH_JSON
    path.write_text('{"reference_point": {"opex_MUSD_y": NaN}}', encoding="utf-8")
    with pytest.raises(RecordError):
        read_json(path)


def test_a_record_without_a_folder_stays_in_memory(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    record = SearchRecord(None)
    assert record.folder is None and record.data == {}
    assert record.get("seed") is None and record.get("seed", "none") == "none"
    record.set("seed", 3)
    record.write_config({"objectives": ["opex_MUSD_y"]})
    record.write_screening({"kept": []})
    assert record.get("seed") == 3 and record.data == {"seed": 3}
    assert _names(tmp_path) == []


def test_set_writes_search_json_and_a_new_record_reads_it_back(tmp_path) -> None:
    limits = {"solve_budget": 400, "hv_plateau_pct": 1.0, "hv_window": 25}
    record = SearchRecord(str(tmp_path))
    assert _names(tmp_path) == []  # opening an empty folder writes nothing
    assert read_json(tmp_path / SEARCH_JSON) is None  # a missing file
    assert read_json(tmp_path / "no_folder" / SEARCH_JSON) is None
    record.set("search_id", "bc-1/s0")
    record.set("seed", 0)
    record.set("stop_limits", limits)  # the shape of OptimizerSettings.stop_limits()
    record.set("stop_rule", None)
    record.set("stop_rule", "solve_budget")  # set again: replaced in its place
    stored = read_json(tmp_path / SEARCH_JSON)
    assert list(stored) == ["search_id", "seed", "stop_limits", "stop_rule"]
    before = (tmp_path / SEARCH_JSON).read_bytes()
    again = SearchRecord(tmp_path)
    assert (tmp_path / SEARCH_JSON).read_bytes() == before  # opening only reads
    assert again.data == record.data == stored
    assert type(again.get("seed")) is int and again.get("seed") == 0  # point 4
    assert again.get("stop_limits") == limits  # A12c compares this after reopening
    assert again.get("e4") is None
    assert _names(tmp_path) == [SEARCH_JSON]  # E1's ledger is never written here


def test_write_config_and_write_screening_write_their_own_files(tmp_path) -> None:
    record = SearchRecord(tmp_path)
    config = MappingProxyType({"engine": "e", "objectives": ["opex_MUSD_y"]})
    record.write_config(config)  # any Mapping
    record.write_screening({"not_searched": [], "kept": ["u0", "u1"]})
    record.write_screening({"kept": ["u2"]})  # replaced
    with pytest.raises(ValueError):
        record.write_config({"engine": math.nan})
    assert read_json(tmp_path / CONFIG_JSON) == dict(config)
    assert read_json(tmp_path / SCREENING_JSON) == {"kept": ["u2"]}
    assert record.data == {}
    assert _names(tmp_path) == sorted([CONFIG_JSON, SCREENING_JSON])


def test_a_missing_folder_or_a_file_is_refused(tmp_path) -> None:
    assert issubclass(RecordError, ValueError)
    missing = tmp_path / "search"
    with pytest.raises(RecordError):
        SearchRecord(missing)
    assert not missing.exists()  # the caller makes the folder
    a_file = tmp_path / "a_file"
    a_file.write_text("{}", encoding="utf-8")
    with pytest.raises(RecordError):
        SearchRecord(a_file)


@pytest.mark.parametrize("text", [*NOT_OBJECTS, NULL])
def test_a_stored_search_json_that_is_no_object_is_refused(tmp_path, text) -> None:
    (tmp_path / SEARCH_JSON).write_text(text, encoding="utf-8")
    with pytest.raises(RecordError):
        SearchRecord(tmp_path)


@_suspected("SearchRecord('') takes the working directory as its folder")
def test_an_empty_folder_name_is_refused(tmp_path, monkeypatch) -> None:
    monkeypatch.chdir(tmp_path)
    with pytest.raises(RecordError):
        SearchRecord("")


@_suspected("a refused set() keeps its value in memory, so every later set() fails")
def test_a_refused_set_leaves_the_record_as_it_was(tmp_path) -> None:
    record = SearchRecord(tmp_path)
    record.set("seed", 1)
    with pytest.raises(ValueError):
        record.set("reference_point", {"opex_MUSD_y": math.nan})
    assert read_json(tmp_path / SEARCH_JSON) == {"seed": 1}
    assert record.get("reference_point") is None
    record.set("stop_rule", "solve_budget")
    assert read_json(tmp_path / SEARCH_JSON) == {"seed": 1, "stop_rule": "solve_budget"}
