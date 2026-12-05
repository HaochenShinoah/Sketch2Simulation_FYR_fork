"""Stand-in tests of the paper's figures (tools/paper/figures.py).

Run folders from ``standin_run`` (made-up numbers). No HYSYS, no model call.
"""

from __future__ import annotations

import csv
import json
import statistics

import pytest

from tools.paper import figures as fg
from tools.paper import load_run as lr

from . import standin_run as s


@pytest.fixture
def four_runs(tmp_path):
    """Two engine seeds (agents on) and two random seeds, one frame file for all."""
    runs = tmp_path / "runs"
    runs.mkdir()
    folders = [
        s.write_run(runs, "cs_engine_1", seed=1, agents=True, frame="outside"),
        s.write_run(runs, "cs_engine_2", seed=2, frame="outside"),
        s.write_run(runs, "cs_random_1", arm="random", seed=1, frame="outside"),
        s.write_run(runs, "cs_random_2", arm="random", seed=2, frame="outside"),
    ]
    return runs, folders


def _rows(path):
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def test_every_figure_and_its_data_is_written(four_runs, tmp_path, capsys):
    runs, folders = four_runs
    out = tmp_path / "figures"
    assert fg.main([*map(str, folders), "--out", str(out)]) == 0
    printed = capsys.readouterr().out
    for name in (
        "hv_curves.png", "hv_curves.svg", "hv_curves.csv", "hv_median.csv",
        "front_cs_engine_1.png", "front_cs_engine_1.svg", "front_cs_engine_1.csv",
        "front_cs_engine_2.png", "agent_calls.csv", "agent_calls.md", "figures_manifest.json",
    ):
        assert (out / name).is_file(), name
    # the CapEx bars: A3's choice on the run with the agents, the recommended id on the other
    bars = sorted(p.name for p in out.glob("capex_by_unit_*.svg"))
    assert len(bars) == 2 and all("cs_engine" in b for b in bars)
    assert "no delivered epsilon-front and no --point" in printed  # the random runs (amendment 162, 162.3, item 5)
    manifest = json.loads((out / "figures_manifest.json").read_text(encoding="utf-8"))
    assert len(manifest["inputs"]) == 4 and manifest["frame_sha256"]
    assert manifest["outputs"]["hv_curves.png"]
    assert not any("differs from its own" in n for n in manifest["notes"])


def test_the_curves_match_the_runs_own_and_the_median_is_the_seeds_median(four_runs, tmp_path):
    runs, folders = four_runs
    out = tmp_path / "figures"
    assert fg.main([*map(str, folders), "--out", str(out), "--formats", "png"]) == 0
    curves = _rows(out / "hv_curves.csv")
    for folder in folders:
        t = lr.load_run(folder)
        mine = {int(r["eval_index"]): float(r["hv"]) for r in curves if r["run"] == folder.name}
        with open(t.search_folder / "hv_curve.csv", encoding="ascii") as handle:
            own = {int(r["eval_index"]): float(r["hv_feasible_normalised"]) for r in csv.DictReader(handle)}
        assert mine == pytest.approx(own)
    median = _rows(out / "hv_median.csv")
    for arm in ("engine", "random"):
        seeds = [
            [float(r["hv"]) for r in curves if r["arm"] == arm and r["seed"] == str(seed)]
            for seed in (1, 2)
        ]
        got = [float(r["median_hv"]) for r in median if r["arm"] == arm]
        assert got == pytest.approx([statistics.median(pair) for pair in zip(*seeds, strict=True)])
        assert all(r["runs"] == "2" for r in median if r["arm"] == arm)


def test_capital_cost_is_labelled_as_a_study_estimate(four_runs, tmp_path):
    runs, folders = four_runs
    out = tmp_path / "figures"
    assert fg.main([str(folders[0]), "--out", str(out), "--formats", "svg"]) == 0
    for svg in (*out.glob("capex_by_unit_*.svg"), *out.glob("front_*.svg")):
        text = svg.read_text(encoding="utf-8")
        assert "CapEx, study estimate" in text
        assert "plant cost" not in text.lower()


def test_the_front_is_named_an_epsilon_front(four_runs, tmp_path):
    """Amendment 157, 157.4, item 5 (``STRUCTURE.md``, 4.10): the delivered set is an
    epsilon-front, and the front's title and legend say so."""
    runs, folders = four_runs
    out = tmp_path / "figures"
    assert fg.main([str(folders[0]), "--out", str(out), "--formats", "svg"]) == 0
    text = (out / "front_cs_engine_1.svg").read_text(encoding="utf-8")
    n = lr.load_run(folders[0]).facts["front_points"]
    assert f"Epsilon-front of cs_engine_1: {n} points" in text and "epsilon-front (F1)" in text
    assert "verified front" not in text.lower()


def test_the_capex_bars_add_up_to_the_points_capex_and_mark_flagged_units(four_runs, tmp_path):
    runs, folders = four_runs
    t = lr.load_run(folders[0])
    point = next(p for p in t.front if p["a3_recommended"])
    out = tmp_path / "figures"
    assert fg.main([str(folders[0]), "--out", str(out), "--formats", "png"]) == 0
    bars = _rows(out / f"capex_by_unit_cs_engine_1_{point['eval_id']}.csv")
    assert sum(float(b["capex_MUSD"]) for b in bars) == pytest.approx(point["capex_MUSD"])
    assert {b["source_row"] for b in bars} == {str(point["verify_eval_id"])}  # F1's linked row
    flagged = {b["unit"] for b in bars if b["edge_items"] or b["parallel_items"]}
    assert flagged == {"PU-A", "CO-A"}
    # a chosen point by --point RUN:EVAL_ID, here the base row
    out2 = tmp_path / "figures2"
    assert fg.main([str(folders[0]), "--out", str(out2), "--point", "cs_engine_1:1", "--formats", "png"]) == 0
    bars = _rows(out2 / "capex_by_unit_cs_engine_1_1.csv")
    assert sum(float(b["capex_MUSD"]) for b in bars) == pytest.approx(s.objectives(0.5, 0.5)["capex_MUSD"])


def test_the_agent_table_counts_calls_tries_and_fallbacks(four_runs, tmp_path):
    runs, folders = four_runs
    out = tmp_path / "figures"
    assert fg.main([str(folders[0]), "--out", str(out), "--formats", "png"]) == 0
    rows = {r["agent"]: r for r in _rows(out / "agent_calls.csv")}
    assert rows["A2"]["tries"] == "2" and rows["A2"]["accepted_on_try_2"] == "1"
    assert rows["A4"]["fallbacks"] == "1" and rows["A4"]["calls"] == "2"
    assert rows["A1"]["acted_from_model"] == "model"
    md = (out / "agent_calls.md").read_text(encoding="utf-8")
    # amendment 155, 155.3, item 4: A4's ends not from the model at other crashes in a column of their own
    assert "| run | A4 at the crash trigger | A4 not from the model at other crashes | A4 fallbacks at other kinds of " in md
    assert "| cs_engine_1 | model at the crash | 0 | 1 | 0 | 0 |" in md


def test_runs_in_different_frames_are_refused(tmp_path, capsys):
    a = s.write_run(tmp_path, "cs_engine_1", frame="run")
    b = s.write_run(tmp_path, "cs_random_1", arm="random", frame="run")
    frame_b = b / "hv_frame.json"
    data = json.loads(frame_b.read_text(encoding="utf-8"))
    data["frame"]["margin"] = 0.6
    data["frame"]["reference"] = {k: 0.6 for k in s.OBJECTIVES}
    data["sha256"] = s.canonical_sha(data["frame"])
    frame_b.write_text(json.dumps(data), encoding="utf-8")
    [search_b] = (b / "search").iterdir()
    summary = json.loads((search_b / "paper_summary.json").read_text(encoding="utf-8"))
    summary["hv_frame_sha256"] = data["sha256"]
    (search_b / "paper_summary.json").write_text(json.dumps(summary), encoding="utf-8")
    assert fg.main([str(a), str(b), "--out", str(tmp_path / "f")]) == 2
    assert "different frames" in capsys.readouterr().err
    # one --frame for both: refused too, because run b was drawn in another frame
    assert fg.main([str(a), str(b), "--out", str(tmp_path / "f"), "--frame", str(a / "hv_frame.json")]) == 2


def test_an_output_folder_inside_a_run_folder_is_refused(tmp_path):
    a = s.write_run(tmp_path, "cs_engine_1")
    assert fg.main([str(a), "--out", str(a / "figures")]) == 2
    assert not (a / "figures").exists()


def test_the_median_keeps_a_shorter_curves_last_value():
    assert fg.median_curve([[0.0, 1.0, 2.0], [0.0, 3.0]]) == [0.0, 2.0, 2.5]
    assert fg.median_curve([]) == []


# -- the review's findings (2 Dec) ----------------------------------------------------------------


def test_a3s_choice_is_the_point_ringed_and_the_default_capex_point(tmp_path):
    folder = s.write_run(tmp_path, "cs_engine_1", agents=True)
    t = lr.load_run(folder)
    chosen = t.facts["a3_recommended_eval_id"]
    assert chosen is not None and chosen != next(p["eval_id"] for p in t.front if p["recommended"])
    out = tmp_path / "figures"
    assert fg.main([str(folder), "--out", str(out), "--formats", "png"]) == 0
    marked = [r for r in _rows(out / "front_cs_engine_1.csv") if r["marked"] == "1"]
    assert [int(r["eval_id"]) for r in marked] == [chosen]
    assert (out / f"capex_by_unit_cs_engine_1_{chosen}.csv").is_file()


def test_a_recorded_frame_whose_file_is_lost_is_still_checked_against_frame(tmp_path, capsys):
    runs = tmp_path / "runs"
    runs.mkdir()
    a = s.write_run(runs, "cs_engine_1", frame="outside", frame_named="nowhere/hv_frame.json")
    assert fg.main([str(a), "--out", str(tmp_path / "f1")]) == 2
    assert "give it with --frame" in capsys.readouterr().err
    # the right frame by hand: accepted, and the run's own curve is compared
    assert fg.main([str(a), "--out", str(tmp_path / "f2"), "--frame", str(runs / "inputs" / "hv_frame.json")]) == 0
    # another frame by hand: refused, although the run's own file is not found
    other = tmp_path / "other_frame.json"
    s.write_frame(other, {"capex_MUSD": 9.0, "opex_MUSD_y": 9.0, "co2e_kg_t": 9.0})
    assert fg.main([str(a), "--out", str(tmp_path / "f3"), "--frame", str(other)]) == 2
    assert "cannot share this figure" in capsys.readouterr().err


def test_a_front_file_that_the_run_does_not_vouch_for_draws_no_front(tmp_path, capsys):
    """Amendment 165, 165.6, item 2: no front figure from a ``pareto_front.json`` that the
    summary does not vouch for; one line says that it stands in the folder and why."""
    folder = s.without_delivery(s.write_run(tmp_path, "cs_engine_9"))
    out = tmp_path / "figures"
    assert fg.main([str(folder), "--out", str(out)]) == 0
    printed = capsys.readouterr().out
    assert "no point of a delivered epsilon-front; no front views" in printed
    shown = [line for line in printed.splitlines() if "stands in the folder" in line]
    assert len(shown) == 1 and "pareto_front.json stands in the folder with 14 point(s) and is not shown" in shown[0]
    assert not list(out.glob("front_*"))

