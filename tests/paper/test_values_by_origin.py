"""Stand-in tests of the table "values by origin" (tools/paper/values_by_origin.py).

A made-up chain run folder in the fields of STRUCTURE.md 4.5 (the write log) and 4.8 (the
hand-over note); every name and number is invented. No HYSYS, no model call.
"""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path

from tools.paper import values_by_origin as vo

BUILD = "20261203T100000Z-aaaaaa"


def _line(seq, kind, name, member, value, unit, source, ref, ok=True, back=True):
    return {
        "seq": seq, "time_utc": f"2026-12-03T10:00:{seq:02d}Z", "part": "round0", "round": 0, "hold": 1,
        "object_kind": kind, "object_name": name, "member": member, "access": "set", "value": value,
        "unit": unit, "source": source, "ref": ref, "slot": f"{name}/{member}", "by": "builder",
        "call_id": "c1", "ok": ok, "error": None if ok else {"class": "MadeUp"},
        "read_back": value if back else None, "read_back_ok": back if ok else None,
    }


LOG = [
    _line(1, "stream", "FEED-X", "Temperature", 41.0, "C", "answer", "ans-1"),
    _line(2, "stream", "FEED-X", "Pressure", 300.0, "kPa", "answer", "ans-2"),
    _line(3, "heater", "HX-Q", "OutletTemperature", 120.0, "C", "llm", "c1", ok=False),  # failed, then
    _line(4, "heater", "HX-Q", "OutletTemperature", 125.0, "C", "llm", "c1"),  # written again
    _line(5, "column", "COL-Q", "RefluxRatio", 2.5, "-", "DEFAULT", "COLUMN-R"),
    _line(6, "stream", "FEED-X", "MolarFlow", 77.0, "kmol/h", "drawing", "d-3"),
    _line(7, "column", "COL-Q", "SpecActive", 1, "-", "repair", "switch_pair"),
]


def _values(log):
    last = {}
    for line in log:
        if line["ok"] and line["read_back_ok"]:
            last[(line["object_kind"], line["object_name"], line["member"])] = line
    return [{k: v[k] for k in ("object_kind", "object_name", "member", "value", "unit", "source", "ref")} for v in last.values()]


def make_run(root: Path, *, log=LOG, values=None, counts=None, digest=None, base_copy=True) -> Path:
    run = root / "c_case_1"
    (run / "loop" / BUILD).mkdir(parents=True)
    (run / "base").mkdir()
    (run / "accept" / "20261203T110000Z-bbbbbb").mkdir(parents=True)
    log_path = run / "loop" / BUILD / "write_log.jsonl"
    log_path.write_text("".join(json.dumps(x) + "\n" for x in log), encoding="utf-8")
    sha = hashlib.sha256(log_path.read_bytes()).hexdigest()
    values = _values(log) if values is None else values
    if counts is None:
        counts = {}
        for v in values:
            counts[v["source"]] = counts.get(v["source"], 0) + 1
    handover = {
        "format": "s2s-handover-1",
        "book": "closed",
        "chain": {"write_log_sha256": digest or sha},
        "values": values,
        "origin_counts": counts,
        "fallbacks": [],
    }
    (run / "base" / "handover.json").write_text(json.dumps(handover), encoding="utf-8")
    acceptance = {"format": "s2s-acceptance-1", "accepted": True, "inputs": {"build_run_id": BUILD, "write_log_sha256": sha}}
    (run / "accept" / "20261203T110000Z-bbbbbb" / "acceptance.json").write_text(json.dumps(acceptance), encoding="utf-8")
    if base_copy:
        (run / "base" / "acceptance.json").write_text(json.dumps(acceptance), encoding="utf-8")
    return run


def test_a_consistent_run_prints_one_table_per_origin(tmp_path, capsys):
    run = make_run(tmp_path)
    out = tmp_path / "tables"
    assert vo.main([str(run), "--out", str(out)]) == 0
    text = capsys.readouterr().out
    assert text.count("| PASS |") == 4
    assert "## user sheet (`answer`): 2" in text
    assert "## agent estimate (`llm`): 1" in text and "| 125.0 |" in text and "| 120.0 |" not in text
    assert "## user answer added after a failure (`user_added`): 0" in text  # always printed
    assert "## saved web page" not in text  # an origin without values is left out
    rows = list(csv.DictReader(open(out / "values_by_origin.csv", encoding="utf-8")))
    assert [r["source"] for r in rows] == ["answer", "answer", "drawing", "DEFAULT", "llm", "repair"]
    assert rows[2]["name_in_tables"] == "drawing label" and rows[2]["ref"] == "d-3"
    assert (out / "values_by_origin.md").read_text(encoding="utf-8") == text


def test_a_value_that_is_not_the_last_good_write_fails(tmp_path, capsys):
    values = _values(LOG)
    values[0] = {**values[0], "value": 42.0}  # the hand-over note says 42, the door wrote 41
    run = make_run(tmp_path, values=values)
    assert vo.main([str(run)]) == 1
    text = capsys.readouterr().out
    assert "stream/FEED-X/Temperature: differs from its last good write in value" in text


def test_an_unknown_origin_is_shown_apart_and_fails(tmp_path, capsys):
    log = [*LOG, _line(8, "cooler", "CL-Q", "OutletTemperature", 35.0, "C", "guess", "g-1")]
    run = make_run(tmp_path, log=log)
    assert vo.main([str(run)]) == 1
    text = capsys.readouterr().out
    assert "origin 'guess' is not on the closed list (1 value(s))" in text
    assert "## not on the closed list (`guess`): 1" in text


def test_hash_counts_and_coverage_mismatches_fail(tmp_path, capsys):
    run = make_run(tmp_path, digest="0" * 64)
    assert vo.main([str(run)]) == 1
    assert "chain.write_log_sha256 is 0000" in capsys.readouterr().out
    run2 = make_run(tmp_path / "b", counts={"answer": 2, "llm": 1})
    assert vo.main([str(run2)]) == 1
    assert "origin_counts" in capsys.readouterr().out
    run3 = make_run(tmp_path / "c", values=_values(LOG)[:-1])  # the switch is missing from values
    assert vo.main([str(run3)]) == 1
    assert "column/COL-Q/SpecActive: written and read back, but not in values" in capsys.readouterr().out


def test_the_accept_folder_is_read_when_the_base_has_no_copy(tmp_path, capsys):
    run = make_run(tmp_path, base_copy=False)
    assert vo.main([str(run)]) == 0
    capsys.readouterr()


def test_refusals_exit_2(tmp_path, capsys):
    run = make_run(tmp_path)
    assert vo.main([str(run), "--out", str(run / "tables")]) == 2
    (run / "base" / "handover.json").unlink()
    assert vo.main([str(run)]) == 2
    assert "handover.json is missing" in capsys.readouterr().err


def test_an_entry_of_values_that_is_no_object_fails_and_a_bad_log_is_refused(tmp_path, capsys):
    counts = {"answer": 2, "llm": 1, "DEFAULT": 1, "drawing": 1, "repair": 1}
    run = make_run(tmp_path, values=[*_values(LOG), "a stray text"], counts=counts)
    assert vo.main([str(run)]) == 1
    assert "values[6] is not an object" in capsys.readouterr().out
    run2 = make_run(tmp_path / "b")
    (run2 / "loop" / BUILD / "write_log.jsonl").write_bytes(b"\xff\xfe not UTF-8\n")
    assert vo.main([str(run2)]) == 2
    assert "cannot be read (UnicodeDecodeError)" in capsys.readouterr().err


# -- the section feed (amendment 12, 12.2, item 10) and the cold seeds (amendment 11, 11.3) --------

ANSWERS = {
    "format": "s2s-answers-1",
    "values": [
        {"id": "ans-1", "quantity": "temperature", "location": {"kind": "stream", "label": "FEED-X", "role": "feed"}},
        {"id": "ans-2", "quantity": "pressure", "location": {"kind": "stream", "label": "FEED-X", "role": "feed"}},
        {"id": "ans-9", "quantity": "temperature", "location": {"kind": "unit", "label": "HX-Q", "role": "outlet"}},
    ],
}


def make_section_run(root: Path, *, remark=vo.SECTION_REMARK, log=None, sha=None, argv_style="pair") -> tuple[Path, Path]:
    log = log or [*LOG, _line(8, "heater", "HX-Q", "Duty", 9.0, "kW", "answer", "ans-9")]
    run = make_run(root, log=log)
    answers = root / "sheet" / "answers.json"
    answers.parent.mkdir(parents=True)
    answers.write_text(json.dumps(ANSWERS), encoding="utf-8")
    handover = json.loads((run / "base" / "handover.json").read_text(encoding="utf-8"))
    handover["remark"] = remark
    handover["chain"]["user_sheet"] = {"answers_sha256": sha or hashlib.sha256(answers.read_bytes()).hexdigest()}
    (run / "base" / "handover.json").write_text(json.dumps(handover), encoding="utf-8")
    written = "sheet/answers.json"  # relative: found from a folder above the run folder
    argv = ["--answers", written] if argv_style == "pair" else [f"--answers={written}"]
    (run / "run_case_command.json").write_text(json.dumps({"argv": ["--kind", "development", *argv]}), encoding="utf-8")
    return run, answers


def test_a_section_run_prints_the_section_feed_in_its_own_row(tmp_path, capsys):
    run, _ = make_section_run(tmp_path)
    out = tmp_path / "tables"
    assert vo.main([str(run), "--out", str(out)]) == 0
    text = capsys.readouterr().out
    assert text.count("| PASS |") == 5
    assert f"## {vo.SECTION_ROW} (`answer`): 2" in text
    assert "## user sheet (`answer`): 1" in text  # the value at a unit stays a user-sheet value
    assert "| ans-1 |" in text.split("## user sheet")[0] and "| ans-9 |" in text.split("## user sheet")[1]
    rows = {r["ref"]: r["row"] for r in csv.DictReader(open(out / "values_by_origin.csv", encoding="utf-8"))}
    assert rows["ans-1"] == rows["ans-2"] == vo.SECTION_ROW and rows["ans-9"] == ""
    run2, _ = make_section_run(tmp_path / "b", argv_style="equals")
    assert vo.main([str(run2)]) == 0
    assert f"## {vo.SECTION_ROW} (`answer`): 2" in capsys.readouterr().out


def test_only_the_exact_remark_makes_a_section_run(tmp_path, capsys):
    run, _ = make_section_run(tmp_path, remark=vo.SECTION_REMARK + ".")
    assert vo.main([str(run)]) == 0
    text = capsys.readouterr().out
    assert vo.SECTION_ROW not in text and "## user sheet (`answer`): 3" in text
    assert text.count("| PASS |") == 4


def test_a_section_run_with_another_sheet_fails_and_without_a_sheet_is_refused(tmp_path, capsys):
    run, _ = make_section_run(tmp_path / "a", sha="0" * 64)
    assert vo.main([str(run)]) == 1
    assert "chain.user_sheet.answers_sha256 is 0000" in capsys.readouterr().out
    run2, answers2 = make_section_run(tmp_path / "b")
    answers2.unlink()
    assert vo.main([str(run2)]) == 2
    assert "is not found; pass --answers" in capsys.readouterr().err
    moved = tmp_path / "elsewhere.json"
    moved.write_text(json.dumps(ANSWERS), encoding="utf-8")
    assert vo.main([str(run2), "--answers", str(moved)]) == 0  # the same bytes, named by hand
    capsys.readouterr()


def test_cold_seeds_are_counted_by_origin_rule_and_the_recycle_step(tmp_path, capsys):
    seed = [
        {**_line(8, "stream", "TEAR-E", "Temperature", 60.0, "C", "rule", "cold_seed"), "by": "step:recycle"},
        {**_line(9, "stream", "TEAR-E", "Pressure", 200.0, "kPa", "rule", "cold_seed"), "by": "step:recycle"},
        {**_line(10, "valve", "VL-Q", "PressureDrop", 50.0, "kPa", "rule", "HANDBOOK-1"), "by": "rule"},
        {**_line(11, "stream", "TEAR-F", "Temperature", 70.0, "C", "llm", "c2"), "by": "step:recycle"},
    ]
    run = make_run(tmp_path, log=[*LOG, *seed])
    out = tmp_path / "tables"
    assert vo.main([str(run), "--out", str(out)]) == 0
    text = capsys.readouterr().out
    assert "Cold seeds (origin `rule` on a stream, written by the recycle step): 2 value(s) on 1 stream(s)." in text
    assert text.count("(cold seed) |") == 2
    rows = [r for r in csv.DictReader(open(out / "values_by_origin.csv", encoding="utf-8")) if r["row"] == vo.COLD_SEED_ROW]
    assert [r["member"] for r in rows] == ["Pressure", "Temperature"]
    run2 = make_run(tmp_path / "b")
    assert vo.main([str(run2)]) == 0
    assert "Cold seeds (origin `rule` on a stream, written by the recycle step): 0 value(s) on 0 stream(s)." in capsys.readouterr().out


def test_cold_seeds_by_the_recycle_steps_record_and_the_chains_recorded_sheet(tmp_path, capsys):
    seed = [
        {**_line(8, "material_stream", "TEAR-E", "Temperature", 60.0, "C", "rule", "x"), "by": "rule"},
        {**_line(9, "recycle", "RCY-1", "MaxIterations", 20, "-", "rule", "y"), "by": "step:recycle"},  # no stream
        {**_line(10, "material_stream", "TEAR-G", "Pressure", 90.0, "kPa", "rule", "z"), "by": "rule"},  # outside
    ]
    run = make_run(tmp_path, log=[*LOG, *seed])
    steps = run / "loop" / BUILD / "steps"
    steps.mkdir()
    (steps / "3_recycle.json").write_text(json.dumps({"step": "recycle", "n": 3, "write_seq": [8, 9]}), encoding="utf-8")
    assert vo.main([str(run)]) == 0
    assert "written by the recycle step): 1 value(s) on 1 stream(s)." in capsys.readouterr().out
    # the sheet: the path that the chain recorded under inputs.answers wins over argv
    run2, answers = make_section_run(tmp_path / "s")
    command = json.loads((run2 / "run_case_command.json").read_text(encoding="utf-8"))
    command["argv"] = ["--answers", "no/such/answers.json"]
    command["inputs"] = {"answers": {"path": str(answers), "sha256": "recorded"}}
    (run2 / "run_case_command.json").write_text(json.dumps(command), encoding="utf-8")
    out = tmp_path / "tables"
    assert vo.main([str(run2), "--out", str(out)]) == 0
    rows = {r["ref"]: r["name_in_tables"] for r in csv.DictReader(open(out / "values_by_origin.csv", encoding="utf-8"))}
    assert rows["ans-1"] == vo.SECTION_ROW and rows["ans-9"] == "user sheet"
