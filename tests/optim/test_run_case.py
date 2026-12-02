"""The chain command ``tools/sprint/run_case.py`` on stand-in children (stream C-R, step 7).

Each child is ``tests/optim/c_r_helpers.py`` run as a stand-in child, driven by a plan;
the process census runs on ``FakeProcessTable``. No HYSYS, no model call, no test file:
the case is made up (``c_r_helpers.make_case``).
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from tests.optim import c_r_helpers as helpers
from tests.optim.fake_hysys import no_real_hysys  # noqa: F401 - the guard, autouse

run_case = helpers.load_run_case()

ALL_STAGES = ["checks", "fork", "d0", "loop", "dry_run", "search"]
D0_RECORD = {
    "basis_change": {"components_after": ["Comp-Q", "Comp-R"], "package_after": "Package-Q"}
}


def _ok_stages(**changes) -> dict:
    stages = {
        "checks": {"exit": 0},
        "fork": {"exit": 0, "write": {"fork/outputs/made_up_build.hsc": "stand-in case"}},
        "d0": {"exit": 0, "write": {"d0/r1/d0_record.json": json.dumps(D0_RECORD)}},
        "loop": {
            "exit": 0,
            "write": {
                "loop/accept.json": "{}",
                "base/gate_record.json": json.dumps({"status": "ok"}),
                "base/plain_base.json": json.dumps({"format": "s2s-plain-base-1"}),
            },
        },
        "dry_run": {"exit": 0},
        "search": {"exit": 0},
    }
    for stage, step in changes.items():
        stages[stage] = step
    return stages


class Setup:
    def __init__(self, tmp_path: Path, stages: dict | None = None, **hook_kwargs):
        self.case = helpers.make_case(tmp_path / "case")
        self.run = tmp_path / "runs" / "c_madeup_1"
        self.marker_dir = tmp_path / "logs" / "notes_X"
        self.marker = self.marker_dir / "HYSYS_IN_USE_C-R.md"
        self.plan = helpers.write_plan(tmp_path / "plan.json", self.run, stages or _ok_stages())
        self.table = helpers.make_table()
        hook_kwargs.setdefault("grace_s", 0.5)
        self.hooks = helpers.hooks_for(run_case, self.plan, self.table, **hook_kwargs)

    def argv(self, *extra: str, kind: str = "development") -> list[str]:
        return [
            "--kind", kind,
            "--case", "madeup",
            "--image", str(self.case["image"]),
            "--workbook", str(self.case["workbook"]),
            "--answers", str(self.case["answers"]),
            "--source-sheet", str(self.case["source"]),
            "--run-folder", str(self.run),
            "--marker", str(self.marker),
            "--deadline-min", "120",
            *extra,
        ]

    def main(self, *extra: str, kind: str = "development") -> int:
        return run_case.main(self.argv(*extra, kind=kind), hooks=self.hooks)

    def status(self) -> list[dict]:
        path = self.run / "status.jsonl"
        if not path.exists():
            return []
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]

    def children(self) -> list[dict]:
        path = self.run / "children.jsonl"
        if not path.exists():
            return []
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]

    def public(self) -> dict:
        return json.loads((self.run / "stop_record_public.json").read_text(encoding="utf-8"))


def test_the_stages_run_in_order_and_the_chain_ends_done(tmp_path):
    setup = Setup(tmp_path)
    assert setup.main() == 0
    assert [line["stage"] for line in setup.status()] == ALL_STAGES
    assert all(line["exit_code"] == 0 for line in setup.status())
    assert [child["stage"] for child in setup.children()] == ALL_STAGES
    assert not (setup.run / "stop_record.json").exists()
    for name in ("run_case_command.json", "freeze_check.txt", "answer_check.txt", "prompt_audit.txt", "level.json"):
        assert (setup.run / name).is_file(), name
    assert "result: pass" in (setup.run / "freeze_check.txt").read_text(encoding="utf-8")
    assert "result: pass" in (setup.run / "answer_check.txt").read_text(encoding="utf-8")


def test_the_children_get_the_commands_of_the_other_streams(tmp_path):
    setup = Setup(tmp_path)
    assert setup.main("--agents", "on", "--solve-budget", "80", "--morris-r", "4", "--backbone-evals", "15") == 0
    argv = {child["stage"]: child["argv"] for child in setup.children()}
    assert argv["checks"][1:4] == ["-m", "sketch2sim.optim.settings", "check"]
    for stage in ("fork", "d0", "loop"):
        assert argv[stage][1:3] == ["-m", "sketch2sim.optim.spec_loop"]
        assert argv[stage][argv[stage].index("--stage") + 1] == stage
        assert argv[stage][argv[stage].index("--run-folder") + 1] == str(setup.run.resolve())
        assert argv[stage][argv[stage].index("--marker") + 1] == str(setup.marker.resolve())
    for stage in ("dry_run", "search"):
        assert argv[stage][1:3] == ["-m", "sketch2sim.optim.run_search"]
        assert argv[stage][argv[stage].index("--arm") + 1] == "engine"
        assert argv[stage][argv[stage].index("--base") + 1] == str(setup.run.resolve() / "base")
        assert argv[stage][argv[stage].index("--stream") + 1] == "C-R"
        for flag, value in (("--solve-budget", "80"), ("--morris-r", "4"), ("--backbone-evals", "15"), ("--agents", "on"), ("--seed", "1")):
            assert argv[stage][argv[stage].index(flag) + 1] == value
    assert "--dry-run" in argv["dry_run"] and "--dry-run" not in argv["search"]
    assert "--verify-front" in argv["search"]


def test_the_first_exit_code_not_zero_stops_the_chain_and_writes_both_records(tmp_path):
    setup = Setup(tmp_path, _ok_stages(d0={"exit": 6}))
    assert setup.main() == run_case.EXIT["stopped"]
    assert [line["stage"] for line in setup.status()] == ["checks", "fork", "d0"]
    assert [child["stage"] for child in setup.children()] == ["checks", "fork", "d0"]
    public = setup.public()
    assert public == {"stage": "d0", "error_class": "named_stop", "code_file": "sketch2sim/optim/spec_loop/__main__.py", "line": None}
    full = json.loads((setup.run / "stop_record.json").read_text(encoding="utf-8"))
    assert full["exit_code"] == 6 and full["stage"] == "d0"


def test_a_traceback_gives_the_error_class_and_the_code_line(tmp_path):
    trace = (
        "Traceback (most recent call last):\n"
        f'  File "{run_case.REPO / "sketch2sim" / "optim" / "spec_loop" / "d0_driver.py"}", line 566, in d0_arguments\n'
        "    raise TwoColumnFeedsError('made up')\n"
        "TwoColumnFeedsError: made up\n"
    )
    setup = Setup(tmp_path, _ok_stages(d0={"exit": 8, "stderr": trace}))
    assert setup.main() == run_case.EXIT["stopped"]
    assert setup.public() == {
        "stage": "d0",
        "error_class": "TwoColumnFeedsError",
        "code_file": "sketch2sim/optim/spec_loop/d0_driver.py",
        "line": "566",
    }


def test_a_stage_past_its_deadline_is_stopped(tmp_path):
    setup = Setup(tmp_path, _ok_stages(fork={"exit": 0, "sleep_s": 60}), stage_caps_s={"fork": 1.0})
    assert setup.main() == run_case.EXIT["stopped"]
    fork = next(line for line in setup.status() if line["stage"] == "fork")
    assert fork["timed_out"] is True
    assert setup.public()["error_class"] == "deadline"
    full = json.loads((setup.run / "stop_record.json").read_text(encoding="utf-8"))
    assert full["killed_tree"]["pid"] > 0
    assert "d0" not in [line["stage"] for line in setup.status()]


def test_a_fork_stage_that_exits_0_without_an_hsc_is_a_stop(tmp_path):
    setup = Setup(tmp_path, _ok_stages(fork={"exit": 0}))
    assert setup.main() == run_case.EXIT["stopped"]
    assert setup.public() == {"stage": "fork", "error_class": "no_hsc", "code_file": "tools/sprint/run_case.py", "line": None}


def test_the_census_ends_only_a_process_new_in_its_second_census(tmp_path):
    setup = Setup(tmp_path)
    setup.table.start_hysys(555, started=42)  # runs before the chain: the chain must not start
    assert setup.main() == run_case.EXIT["hysys_start"]
    assert setup.public()["error_class"] == "hysys_running"
    assert [child["stage"] for child in setup.children()] == ["checks"]
    assert setup.table.killed == []


def test_a_hysys_left_by_its_own_stage_is_ended_by_its_id(tmp_path):
    setup = Setup(tmp_path)
    started = []

    def after_child(stage):
        if stage == "d0":
            setup.table.start_hysys(777, started=4242)
            started.append(777)

    setup.hooks.after_child = after_child
    assert setup.main() == 0
    assert setup.table.killed == [777]  # not the two dead entries listed before the chain
    log = [json.loads(line) for line in (setup.run / "run_case_log.jsonl").read_text(encoding="utf-8").splitlines()]
    ended = [entry for entry in log if entry["event"] == "ended"]
    assert ended == [{**ended[0], "stage": "d0", "pid": 777, "started": 4242}]
    censuses = [entry for entry in log if entry["event"] == "census"]
    assert {(c["when"], c["stage"]) for c in censuses} >= {("before", "fork"), ("after", "fork"), ("before", "search"), ("after", "search")}


def test_a_new_hysys_without_a_start_time_is_never_ended(tmp_path):
    setup = Setup(tmp_path)
    setup.hooks.after_child = lambda stage: setup.table.start_hysys(888, started=None) if stage == "fork" else None
    assert setup.main() == run_case.EXIT["hysys_left"]
    assert setup.table.killed == []
    assert setup.public()["error_class"] == "hysys_left"


def test_a_marker_present_starts_no_hysys_stage(tmp_path):
    setup = Setup(tmp_path)
    setup.marker_dir.mkdir(parents=True)
    (setup.marker_dir / "HYSYS_IN_USE_other.md").write_text("in use", encoding="utf-8")
    assert setup.main() == run_case.EXIT["hysys_start"]
    assert setup.public()["error_class"] == "marker_present"
    assert [child["stage"] for child in setup.children()] == ["checks"]


def test_a_test_run_with_a_hash_mismatch_never_starts_a_stage(tmp_path):
    setup = Setup(tmp_path)
    assert setup.main(kind="test") == run_case.EXIT["checks"]
    text = (setup.run / "freeze_check.txt").read_text(encoding="utf-8")
    assert "NOT FOUND" in text and "result: FAILED" in text
    assert [child["stage"] for child in setup.children()] == ["checks"]
    assert setup.public()["error_class"] == "check_failed"


def test_a_development_run_with_a_changed_drawing_never_starts_a_stage(tmp_path):
    setup = Setup(tmp_path)
    setup.case["image"].write_bytes(b"\x89PNG another drawing")
    assert setup.main() == run_case.EXIT["checks"]
    assert [child["stage"] for child in setup.children()] == ["checks"]


def test_an_answer_that_repeats_a_comparison_value_fails_the_answer_check(tmp_path):
    setup = Setup(tmp_path)
    sheet = json.loads(setup.case["answers"].read_text(encoding="utf-8"))
    sheet["values"].append(
        {"id": "a9", "quantity": "flow", "location": {"kind": "stream", "label": "P9", "role": "product"},
         "value": 2718, "unit": "kg/h", "source": "drawing", "source_ref": "p_flow"}
    )
    setup.case["answers"].write_text(json.dumps(sheet), encoding="utf-8")
    assert setup.main() == run_case.EXIT["checks"]
    text = (setup.run / "answer_check.txt").read_text(encoding="utf-8")
    assert "check 3" in text and "result: FAILED" in text
    assert [child["stage"] for child in setup.children()] == ["checks"]


@pytest.mark.parametrize("stop_after", ["checks", "fork", "d0", "dry_run", "search"])
def test_a_test_takes_only_stop_after_loop(tmp_path, stop_after):
    setup = Setup(tmp_path)
    assert setup.main("--stop-after", stop_after, kind="test") == run_case.EXIT["refused"]
    assert not setup.run.exists()


def test_stop_after_ends_the_chain_after_that_stage(tmp_path):
    setup = Setup(tmp_path)
    assert setup.main("--stop-after", "loop") == 0
    assert [line["stage"] for line in setup.status()] == ["checks", "fork", "d0", "loop"]


def test_the_source_sheet_is_passed_to_no_child_and_copied_nowhere(tmp_path):
    setup = Setup(tmp_path)
    assert setup.main() == 0
    source = str(setup.case["source"].resolve())
    for child in setup.children():
        assert source not in child["argv"]
        assert not any("source.json" in arg for arg in child["argv"])
    data = setup.case["source"].read_bytes()
    for path in setup.run.rglob("*"):
        if path.is_file():
            assert path.read_bytes() != data, path


def test_the_public_stop_record_holds_no_number(tmp_path):
    setup = Setup(tmp_path, _ok_stages(loop={"exit": 2, "stderr": "refused: the made-up feed of 4321 kg/h at 47 C"}))
    assert setup.main() == run_case.EXIT["stopped"]
    public = setup.public()
    assert set(public) == {"stage", "error_class", "code_file", "line"}
    assert all(isinstance(value, str) for value in public.values() if value is not None)
    assert not re.search(r"\d", public["stage"] + public["error_class"])
    assert re.fullmatch(r"[A-Za-z0-9_./-]+", public["code_file"])
    assert public["line"] is None or re.fullmatch(r"\d+", public["line"])
    text = (setup.run / "stop_record_public.json").read_text(encoding="utf-8")
    assert "4321" not in text and "47" not in text


def test_the_prompt_audit_names_planted_values_by_their_ids_only(tmp_path):
    planted = _ok_stages(
        fork={
            "exit": 0,
            "write": {
                "fork/outputs/made_up_build.hsc": "stand-in case",
                "fork/outputs/hysys_combined_latest.py": "stream.MassFlow.SetValue(2718, 'kg/h')\n",
            },
        },
        search={"exit": 0, "write": {"agents/llm_calls.jsonl": json.dumps({"prompt": "the heater takes 31.4 kW"}) + "\n"}},
    )
    setup = Setup(tmp_path, planted)
    assert setup.main() == 0
    text = (setup.run / "prompt_audit.txt").read_text(encoding="utf-8")
    assert "  p_flow: fork/outputs/hysys_combined_latest.py: 1" in text
    assert "  q_duty: agents/llm_calls.jsonl: 1" in text
    assert "2718" not in text and "31.4" not in text
    assert "result: HITS" in text


def test_the_prompt_audit_finds_nothing_in_clean_records(tmp_path):
    setup = Setup(tmp_path, _ok_stages(search={"exit": 0, "write": {"agents/llm_calls.jsonl": json.dumps({"prompt": "no number of the case"}) + "\n"}}))
    assert setup.main() == 0
    assert "result: no hit" in (setup.run / "prompt_audit.txt").read_text(encoding="utf-8")


def _search_evidence() -> dict:
    lines = []
    for i, origin in enumerate(["base", "screening", "screening", "init", "init", "backbone", "backbone", "densify", "densify", "densify", "densify", "densify"]):
        lines.append({"origin": origin, "eval_index": i, "converged": True, "feasible": True, "capex_MUSD": 1.0 + i, "opex_MUSD_y": 2.0, "co2e_kg_t": 3.0})
    return {
        "search/s1/paper_ledger.jsonl": "".join(json.dumps(line) + "\n" for line in lines),
        "search/s1/paper_summary.json": json.dumps({"exit": 0, "stop_rule": "budget", "front": {"verification": "verified_front", "verified_points": 3}}),
        "search/s1/pareto_front.json": "{}",
        "search/s1/a3_tradeoff.json": json.dumps({"source": "llm"}),
    }


def test_level_json_reads_the_evidence(tmp_path):
    setup = Setup(tmp_path, _ok_stages(search={"exit": 0, "write": _search_evidence()}))
    assert setup.main() == 0
    level = json.loads((setup.run / "level.json").read_text(encoding="utf-8"))
    assert level["level"] == "L4"
    assert level["evidence"]["L1"]["d0_read_back_matches"] is True


def test_level_json_stops_at_l1_without_an_accepted_base(tmp_path):
    setup = Setup(tmp_path, _ok_stages(loop={"exit": 0}))
    assert setup.main("--stop-after", "loop") == 0
    level = json.loads((setup.run / "level.json").read_text(encoding="utf-8"))
    assert level["level"] == "L1"


def test_level_json_stays_at_l0_when_d0_reads_back_other_components(tmp_path):
    record = {"basis_change": {"components_after": ["Comp-Q"], "package_after": "Package-Q"}}
    setup = Setup(tmp_path, _ok_stages(d0={"exit": 0, "write": {"d0/r1/d0_record.json": json.dumps(record)}}))
    assert setup.main("--stop-after", "d0") == 0
    assert json.loads((setup.run / "level.json").read_text(encoding="utf-8"))["level"] == "L0"


def test_refusals_before_any_stage(tmp_path):
    setup = Setup(tmp_path)
    assert run_case.main(setup.argv("--fake"), hooks=None) == run_case.EXIT["refused"]
    no_source = [a for a in setup.argv(kind="test") if a not in ("--source-sheet", str(setup.case["source"]))]
    assert run_case.main(no_source, hooks=setup.hooks) == run_case.EXIT["refused"]
    bad_marker = setup.argv()
    bad_marker[bad_marker.index("--marker") + 1] = str(setup.marker_dir / "marker.md")
    assert run_case.main(bad_marker, hooks=setup.hooks) == run_case.EXIT["refused"]
    assert not setup.run.exists()
    assert setup.main() == 0
    assert setup.main() == run_case.EXIT["refused"]  # one chain per run folder


def test_help_lists_every_flag_file_and_exit_code():
    done = subprocess.run(
        [sys.executable, str(helpers.RUN_CASE), "--help"],
        capture_output=True,
        timeout=120,
        check=True,
        cwd=helpers.ROOT,
    )
    text = done.stdout.decode("utf-8", "replace")
    for flag in ("--kind", "--case", "--image", "--workbook", "--answers", "--source-sheet", "--run-folder", "--marker",
                 "--deadline-min", "--solve-budget", "--morris-r", "--backbone-evals", "--seed", "--agents", "--live-llm",
                 "--variables", "--stop-after", "--fake"):
        assert flag in text, flag
    for name in ("run_case_command.json", "freeze_check.txt", "answer_check.txt", "status.jsonl", "run_case_log.jsonl",
                 "stop_record.json", "stop_record_public.json", "prompt_audit.txt", "level.json"):
        assert name in text, name
    for code in ("0 done", "2 refused", "3 a check failed", "4 a stage stopped", "5 a HYSYS stage", "6 an AspenHysys.exe", "8 an error"):
        assert code in text, code


def test_the_chain_holds_no_case_and_imports_only_the_process_table():
    text = helpers.RUN_CASE.read_text(encoding="utf-8")
    imports = re.findall(r"^\s*(?:from|import) (sketch2sim[\w.]*)", text, flags=re.MULTILINE)
    assert imports == ["sketch2sim.optim.hysys"]
    assert "import processes" in text
    for word in ("oracle", "es22", "test2", "cs4", "crop", "pentan", "toluene", "benzene"):
        assert word not in text.lower(), word
