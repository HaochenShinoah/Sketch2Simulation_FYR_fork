"""The log tool ``tests/optim/b_s2_basis_diff.py`` on made-up blocks (brief B-S2, task 5).
Every name here is made up and belongs to no case."""

from __future__ import annotations

import hashlib
import json
import os
import time

import pytest

from tests.optim import b_s2_basis_diff as diff

BENCH = {
    "property_package": {"from": "Package A", "to": "Package B", "status": "done"},
    "substitute_units": [
        {"unit_id": "R-9", "from": "conversionreactorop", "to": ["pfreactorop", "mixerop", "pfreactorop"],
         "hysys_names": ["R-9 one", "R-9 mix", "R-9 two"],
         "streams": {"feed": "S2", "cold_shot": "Q1", "product": "S5"}},
        {"unit_id": "H-9", "from": "dynamicfiredheaterop", "to": "heaterop"},
    ],
    "energy_streams": [{"unit_id": "H-9"}, {"unit_id": "C-9"}],
    "tears": [{"stream_id": "S12", "recycle_unit": "RCY-1"}, {"stream_id": "S20", "recycle_unit": "RCY-2"}],
    "preflight": ["a", "b"],
}


def agent_file(package="Package B", tears=("S12", "S30")):
    return {
        "format": "s2s-basis-block-1",
        "package": package,
        "block": {
            "property_package": {"to": package},
            "substitute_units": [
                {"unit_id": "R-9", "from": "conversionreactorop", "to": ["pfreactorop"]},
                {"unit_id": "H-9", "from": "dynamicfiredheaterop", "to": ["heaterop"]},
            ],
            "energy_streams": [{"unit_id": "H-9"}, {"unit_id": "E-9"}],
            "tears": [{"stream_id": s, "recycle_unit": f"RCY-{i + 1}"} for i, s in enumerate(tears)],
        },
        "required": ["Comp-A", "Comp-B"],
        "columns": {"COL-9": {"stages": 10, "feed_stage": 5}},
        "choices": [],
        "call_id": "c-1",
        "inputs": {},
    }


def write_check(tmp_path, *runs):
    folder = tmp_path / "check"
    for run_id, data in runs:
        path = folder / "basis" / run_id / diff.BLOCK_FILE
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(data), encoding="utf-8")
    bench = tmp_path / "bench_block.json"
    bench.write_text(json.dumps(BENCH), encoding="utf-8")
    return folder, bench


def test_compare_names_what_differs():
    out = diff.compare(agent_file(), BENCH)
    assert out["package"] == {"agent": "Package B", "bench": "Package B", "same": True}
    subs = out["substitute_units"]
    assert subs["both"] == ["H-9", "R-9"] and subs["agent_only"] == [] and subs["bench_only"] == []
    assert subs["per_unit"]["H-9"]["to"]["same"] is True  # a bench text and a list of one name
    assert subs["per_unit"]["R-9"]["to"]["same"] is False and subs["per_unit"]["R-9"]["streams"]["same"] is False
    assert subs["per_unit"]["R-9"]["hysys_names"] == {"agent": 0, "bench": 3}
    assert out["tears"] == {"both": ["S12"], "agent_only": ["S30"], "bench_only": ["S20"]}
    assert out["energy_streams"] == {"both": ["H-9"], "agent_only": ["E-9"], "bench_only": ["C-9"]}
    assert out["counts"]["tears"] == {"agent": 2, "bench": 2, "both": 1}
    assert out["not_in_a_completion_block"]["required"] == ["Comp-A", "Comp-B"]
    assert diff.compare(agent_file(package="Package A"), BENCH)["package"]["same"] is False


def test_the_tool_writes_once_and_prints_only_the_path_and_the_hash(tmp_path, capsys):
    older, newer = agent_file(package="Package A"), agent_file()
    # the newer run id is written first and the older one gets the later folder time, so
    # only an order by run id (never by folder time) picks the newer block
    folder, bench = write_check(tmp_path, ("20261202T110000Z-bbbbbb", newer), ("20261202T100000Z-aaaaaa", older))
    later = time.time() + 3600
    for path in (folder / "basis" / "20261202T100000Z-aaaaaa", folder / "basis" / "20261202T100000Z-aaaaaa" / diff.BLOCK_FILE):
        os.utime(path, (later, later))
    by_time = max((folder / "basis").iterdir(), key=lambda p: p.stat().st_mtime)
    assert by_time.name == "20261202T100000Z-aaaaaa"  # the folder time points at the older run
    before = {p: p.read_bytes() for p in (*folder.rglob("*.json"), bench)}
    assert diff.main(["--check-folder", str(folder), "--bench", str(bench)]) == 0
    out = capsys.readouterr().out.strip().splitlines()
    path = folder / diff.DIFF_FILE
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    assert out == [f"basis diff: wrote {path} sha256 {digest}"]  # one line: no name, value or count
    record = json.loads(path.read_text(encoding="utf-8"))
    assert record["format"] == diff.DIFF_FORMAT
    assert record["agent_block"]["path"].startswith("basis") and "20261202T110000Z-bbbbbb" in record["agent_block"]["path"]
    assert record["diff"]["package"]["agent"] == "Package B"  # the newest run id, never the folder time
    assert {p: p.read_bytes() for p in before} == before  # the inputs are untouched
    assert diff.main(["--check-folder", str(folder), "--bench", str(bench)]) == 2  # once per folder
    assert "exists" in capsys.readouterr().err


@pytest.mark.parametrize("case", ["no_block", "bad_bench", "bad_block"])
def test_unreadable_inputs_are_refused(tmp_path, capsys, case):
    folder, bench = write_check(tmp_path, ("20261202T100000Z-aaaaaa", agent_file()))
    if case == "no_block":
        (folder / "basis" / "20261202T100000Z-aaaaaa" / diff.BLOCK_FILE).unlink()
    elif case == "bad_bench":
        bench.write_text("{not json", encoding="utf-8")
    else:
        (folder / "basis" / "20261202T100000Z-aaaaaa" / diff.BLOCK_FILE).write_text("[1, 2]", encoding="utf-8")
    assert diff.main(["--check-folder", str(folder), "--bench", str(bench)]) == 2
    assert "refused" in capsys.readouterr().err
    assert not (folder / diff.DIFF_FILE).exists()


def test_the_default_bench_block_is_the_stored_fixture():
    assert diff.BENCH_BLOCK.name == "cs4_completion.json" and diff.BENCH_BLOCK.is_file()
