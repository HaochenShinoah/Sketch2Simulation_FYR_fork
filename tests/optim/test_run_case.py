"""The chain command ``tools/sprint/run_case.py`` on stand-in children (stream C-R; brief
BRIEF_C-R_chain.md, tasks 1 and 2; STRUCTURE.md sections 2 and 3).

Each child is ``tests/optim/c_r_helpers.py`` run as a stand-in child: it writes the
hand-over files of its stage in the forms of STRUCTURE.md section 4 (made-up content). The
process census runs on ``FakeProcessTable``. No HYSYS, no model call, no test file: the case
is made up (``c_r_helpers.make_case``), and a test-kind run is checked against a stand-in
freeze page.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

from tests.optim import c_r_helpers as helpers
from tests.optim.fake_hysys import no_real_hysys  # noqa: F401 - the guard, autouse

run_case = helpers.load_run_case()

DEVELOPMENT = ["checks", "fork", "basis", "d0", "loop", "accept", "export", "dry_run", "audit"]
TEST_KIND = ["checks", "fork", "basis", "d0", "loop", "accept", "export", "dry_run", "search", "audit"]


class Setup:
    def __init__(self, tmp_path: Path, stages: dict | None = None, *, package=None, reactions: bool = False, plan: dict | None = None, **hook_kwargs):
        self.tmp = tmp_path
        self.case = helpers.make_case(tmp_path / "case", package=package, reactions=reactions)
        self.run = tmp_path / "runs" / "c_madeup_1"
        self.marker_dir = tmp_path / "logs" / "notes_X"
        self.marker = self.marker_dir / "HYSYS_IN_USE_C-R.md"
        self.plan = helpers.write_plan(tmp_path / "plan.json", self.run, stages or {}, **(plan or {}))
        self.table = helpers.make_table()
        hook_kwargs.setdefault("grace_s", 0.5)
        self.hooks = helpers.hooks_for(run_case, self.plan, self.table, **hook_kwargs)

    def argv(self, *extra: str, kind: str = "development") -> list[str]:
        argv = [
            "--kind", kind,
            "--case", "madeup",
            "--image", str(self.case["image"]),
            "--workbook", str(self.case["workbook"]),
            "--answers", str(self.case["answers"]),
            "--source-sheet", str(self.case["source"]),
            "--run-folder", str(self.run),
            "--marker", str(self.marker),
            "--deadline-min", "120",
        ]
        if "reactions" in self.case:
            argv += ["--reactions", str(self.case["reactions"])]
        return [*argv, *extra]

    def main(self, *extra: str, kind: str = "development") -> int:
        return run_case.main(self.argv(*extra, kind=kind), hooks=self.hooks)

    def lines(self, name: str) -> list[dict]:
        path = self.run / name
        if not path.exists():
            return []
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]

    def status(self) -> list[dict]:
        return self.lines("status.jsonl")

    def children(self) -> list[dict]:
        return self.lines("children.jsonl")

    def argv_of(self, child: str) -> list[str]:
        return next(c["argv"] for c in self.children() if c["child"] == child)

    def json(self, rel: str) -> dict:
        return json.loads((self.run / rel).read_text(encoding="utf-8"))

    def test_kind(self) -> None:
        """A stand-in freeze page that holds the hashes of the made-up files."""
        hashes = [hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in self.case.values()]
        self.hooks.freeze_md = helpers.write_freeze_md(self.tmp / "FREEZE_made_up.md", hashes)


# ---------------------------------------------------------------- task 2: the whole chain on stand-ins


def test_a_development_run_goes_through_its_stages_in_order(tmp_path):
    setup = Setup(tmp_path)
    assert setup.main() == 0
    assert [line["stage"] for line in setup.status()] == DEVELOPMENT
    assert all(line["exit_code"] == 0 for line in setup.status())
    assert [c["child"] for c in setup.children()] == ["checks", "fork", "basis", "d0", "loop", "accept", "reviewer", "export", "dry_run", "audit"]
    assert setup.json("level.json")["level"] == "L2"


def test_the_folder_tree_equals_the_layout_of_structure_3_1(tmp_path):
    setup = Setup(tmp_path)
    assert setup.main("--stop-after", "search") == 0
    top = {p.name for p in setup.run.iterdir()}
    for name in ("run_case_command.json", "status.jsonl", "run_case_log.jsonl", "freeze_check.txt", "answer_check.txt",
                 "prompt_audit.txt", "level.json", "fork", "basis", "d0", "loop", "accept", "base", "search", "audit"):
        assert name in top, name
    assert {"outputs", "logs", "fork_input.json"} <= {p.name for p in (setup.run / "fork").iterdir()}
    run_ids = {line["stage"]: line["run_id"] for line in setup.status()}
    for stage, files in (
        ("basis", ["basis_block.json"]),
        ("d0", ["d0_record.json", "completed.hsc"]),
        ("loop", ["write_log.jsonl", "proposals.jsonl", "rounds.jsonl", "fill.jsonl", "slots.json", "steps", "checkpoints", "loop_result.json", "built.hsc", "export"]),
        ("accept", ["acceptance.json", "accepted.hsc", "gate_inputs.json", "gate_record.json", "gate_record_nopin.json", "review.json"]),
    ):
        assert run_ids[stage] and re.match(r"\d{8}T\d{6}", run_ids[stage]), stage
        made = {p.name for p in (setup.run / stage / run_ids[stage]).iterdir()}
        assert set(files) <= made, (stage, set(files) - made)
    assert {"acceptance.json", "handover.json", "plain_base.json", "base.hsc"} <= {p.name for p in (setup.run / "base").iterdir()}
    assert (setup.run / "search" / run_ids["search"] / "run_manifest.json").is_file()
    assert (setup.run / "audit" / "no_cs4_audit.json").is_file()


def test_each_stage_reads_the_newest_complete_result_of_the_stage_before(tmp_path):
    setup = Setup(tmp_path)
    # an older complete basis block and an incomplete newer loop folder must not be read
    older = setup.run / "basis" / "20000101T000000Z-old"
    older.mkdir(parents=True)
    (older / "basis_block.json").write_text(json.dumps({"format": "s2s-basis-block-1"}), encoding="utf-8")
    future = setup.run / "loop" / "29991231T235959Z-unfinished"
    future.mkdir(parents=True)
    assert setup.main() == 0
    run_ids = {line["stage"]: line["run_id"] for line in setup.status()}
    assert run_ids["basis"] != "20000101T000000Z-old"
    d0 = setup.json(f"d0/{run_ids['d0']}/d0_record.json")
    assert d0["inputs"]["basis_block"]["run_id"] == run_ids["basis"]
    loop = setup.json(f"loop/{run_ids['loop']}/loop_result.json")
    assert loop["inputs"]["d0"]["run_id"] == run_ids["d0"]
    acceptance = setup.json(f"accept/{run_ids['accept']}/acceptance.json")
    assert acceptance["inputs"]["loop"]["run_id"] == run_ids["loop"]
    assert setup.json("base/handover.json")["chain"]["accept"]["run_id"] == run_ids["accept"]


@pytest.mark.parametrize("stage", ["fork", "basis", "d0", "loop", "accept", "export", "dry_run"])
def test_a_stop_in_any_stage_still_runs_audit_and_writes_both_records(tmp_path, stage):
    setup = Setup(tmp_path, {stage: {"exit": 2}})
    assert setup.main() == run_case.EXIT["stopped"]
    stages = [line["stage"] for line in setup.status()]
    assert stages == DEVELOPMENT[: DEVELOPMENT.index(stage) + 1] + ["audit"]
    public = setup.json("stop_record_public.json")
    assert public["stage"] == stage
    assert (setup.run / "stop_record.json").is_file()
    assert (setup.run / "prompt_audit.txt").is_file() and (setup.run / "level.json").is_file()


def test_a_failed_check_starts_no_stage_and_still_runs_audit(tmp_path):
    setup = Setup(tmp_path, {"checks": {"exit": 2}})
    assert setup.main() == run_case.EXIT["checks"]
    assert [line["stage"] for line in setup.status()] == ["checks", "audit"]
    assert setup.json("stop_record_public.json")["error_class"] == "check_failed"


# ---------------------------------------------------------------- task 1, point 1: which stages run


def test_search_runs_for_a_development_case_only_with_stop_after_search(tmp_path):
    setup = Setup(tmp_path)
    assert setup.main("--stop-after", "search") == 0
    assert [line["stage"] for line in setup.status()] == TEST_KIND
    search = next(line for line in setup.status() if line["stage"] == "search")
    assert setup.argv_of("search")[setup.argv_of("search").index("--run-folder") + 1] == str(setup.run.resolve() / "search" / search["run_id"])
    assert setup.json("level.json")["level"] == "L4"


def test_a_test_runs_on_to_search_then_audit(tmp_path):
    setup = Setup(tmp_path)
    setup.test_kind()
    assert setup.main(kind="test") == 0
    assert [line["stage"] for line in setup.status()] == TEST_KIND
    text = (setup.run / "freeze_check.txt").read_text(encoding="utf-8")
    assert "result: pass" in text and "NOT FOUND" not in text


@pytest.mark.parametrize("stop_after", ["checks", "fork", "basis", "d0", "accept", "export", "dry_run", "search"])
def test_a_test_takes_only_the_stop_after_of_test_stop_after(tmp_path, stop_after):
    setup = Setup(tmp_path)
    assert run_case.TEST_STOP_AFTER == ("loop",)
    assert setup.main("--stop-after", stop_after, kind="test") == run_case.EXIT["refused"]
    assert not setup.run.exists()


def test_a_base_case_attempt_of_a_test_ends_after_loop(tmp_path):
    setup = Setup(tmp_path)
    setup.test_kind()
    assert setup.main("--stop-after", "loop", kind="test") == 0
    assert [line["stage"] for line in setup.status()] == ["checks", "fork", "basis", "d0", "loop", "audit"]


def test_the_prepared_change_to_dry_run_is_one_constant(tmp_path, monkeypatch):
    monkeypatch.setattr(run_case, "TEST_STOP_AFTER", ("dry_run",))
    setup = Setup(tmp_path)
    setup.test_kind()
    assert setup.main("--stop-after", "loop", kind="test") == run_case.EXIT["refused"]
    assert setup.main("--stop-after", "dry_run", kind="test") == 0
    assert [line["stage"] for line in setup.status()] == DEVELOPMENT


# ---------------------------------------------------------------- task 1, point 2: deadlines and HYSYS stages


def test_accept_is_a_hysys_stage_with_its_own_deadline_and_loop_has_90_minutes():
    assert "accept" in run_case.HYSYS_STAGES and "accept" in run_case.OWN_DEADLINE
    assert run_case.STAGE_CAP_MIN["loop"] == 90.0
    assert set(run_case.STAGE_CAP_MIN) == set(run_case.STAGES)


def test_a_stage_past_its_deadline_is_stopped(tmp_path):
    setup = Setup(tmp_path, {"loop": {"sleep_s": 60}}, stage_caps_s={"loop": 1.0})
    assert setup.main() == run_case.EXIT["stopped"]
    loop = next(line for line in setup.status() if line["stage"] == "loop")
    assert loop["timed_out"] is True
    assert setup.json("stop_record_public.json")["error_class"] == "deadline"
    assert setup.json("stop_record.json")["killed_tree"]["pid"] > 0
    assert [line["stage"] for line in setup.status()][-1] == "audit"


# ---------------------------------------------------------------- task 1, point 3: the child commands


def test_the_child_commands_are_those_of_structure_3_1(tmp_path):
    setup = Setup(tmp_path, reactions=True)
    assert setup.main("--agents", "on", "--live-llm", "--free-rounds", "off", "--stop-after", "search",
                      "--solve-budget", "80", "--morris-r", "4", "--backbone-evals", "15") == 0
    run = str(setup.run.resolve())
    reactions = str(setup.case["reactions"].resolve())
    a = setup.argv_of
    assert a("checks")[1:4] == ["-m", "sketch2sim.optim.settings", "check"]
    for stage in ("fork", "d0", "loop"):
        assert a(stage)[1:3] == ["-m", "sketch2sim.optim.spec_loop"]
        assert a(stage)[a(stage).index("--stage") + 1] == stage
        assert a(stage)[a(stage).index("--run-folder") + 1] == run
        assert "--marker" in a(stage) and "--deadline-min" in a(stage)
    assert a("basis")[1:3] == ["-m", "sketch2sim.optim.agents.basis_agent"]
    assert a("basis")[3:] == ["--run-folder", run, "--answers", str(setup.case["answers"].resolve()), "--reactions", reactions, "--live-llm"]
    assert a("accept")[1:3] == ["-m", "sketch2sim.optim.acceptance"]
    assert {"--run-folder", "--answers", "--marker", "--deadline-min"} <= set(a("accept")) and "--bench" not in a("accept")
    assert a("reviewer")[1:] == ["-m", "sketch2sim.optim.agents.reviewer", "--run-folder", run, "--live-llm"]
    assert a("export")[1:4] == ["-m", "sketch2sim.optim.plain_base", "export-chain"]
    assert a("export")[a("export").index("--kind") + 1] == "development"
    assert a("export")[a("export").index("--reactions") + 1] == reactions
    assert a("dry_run")[1:] == ["-m", "sketch2sim.optim.plain_base", "check", str(setup.run.resolve() / "base")]
    s = a("search")
    assert s[1:3] == ["-m", "sketch2sim.optim.run_search"] and "--verify-front" in s and "--dry-run" not in s
    for flag, value in (("--arm", "engine"), ("--base", str(setup.run.resolve() / "base")), ("--stream", "C-R"),
                        ("--agents", "on"), ("--seed", "1"), ("--solve-budget", "80"), ("--morris-r", "4"), ("--backbone-evals", "15")):
        assert s[s.index(flag) + 1] == value, flag
    assert a("audit")[1:] == [str(run_case.REPO / "tools" / "paper" / "audit_no_cs4.py"), "--run-folder", run]


def test_each_flag_reaches_only_the_children_structure_names(tmp_path):
    setup = Setup(tmp_path, reactions=True)
    assert setup.main("--agents", "on", "--live-llm", "--free-rounds", "on", "--web", "--drawing-to-builder") == 0
    names = {c["child"]: c["argv"] for c in setup.children()}
    reach = {
        "--reactions": {"basis", "loop", "export"},
        "--live-llm": {"basis", "loop", "reviewer"},
        "--free-rounds": {"loop"},
        "--web": {"loop"},
        "--drawing-to-builder": {"loop"},
        "--agents": {"loop"},
        "--marker": {"fork", "d0", "loop", "accept"},
    }
    for flag, children in reach.items():
        assert {name for name, argv in names.items() if flag in argv} == children, flag
    assert "audit_open_book" in names


def test_accept_13_and_14_stop_the_chain_before_export_after_the_reviewer(tmp_path):
    for code, klass, verdict in ((13, "not_accepted", {"accepted": False, "searchable": False}), (14, "not_searchable", {"accepted": True, "searchable": False})):
        setup = Setup(tmp_path / str(code), {"accept": {"exit": code, "standard": "always"}}, plan={"acceptance": verdict})
        assert setup.main() == run_case.EXIT["stopped"]
        assert [line["stage"] for line in setup.status()] == ["checks", "fork", "basis", "d0", "loop", "accept", "audit"]
        accept = next(line for line in setup.status() if line["stage"] == "accept")
        assert accept["exit_code"] == code and accept["reviewer_exit"] == 0
        assert setup.json("stop_record_public.json")["error_class"] == klass
        assert setup.json("level.json")["level"] == "L1"


def test_the_reviewer_runs_only_when_acceptance_json_exists(tmp_path):
    setup = Setup(tmp_path, {"accept": {"exit": 2}})
    assert setup.main() == run_case.EXIT["stopped"]
    assert "reviewer" not in [c["child"] for c in setup.children()]


def test_a_failed_audit_is_exit_7_when_every_stage_passed(tmp_path):
    setup = Setup(tmp_path, {"audit": {"exit": 1}})
    assert setup.main() == run_case.EXIT["audit"]
    assert not (setup.run / "stop_record.json").exists()


def test_a_fork_stage_that_exits_0_without_an_hsc_is_a_stop(tmp_path):
    setup = Setup(tmp_path, {"fork": {"standard": False}})
    assert setup.main() == run_case.EXIT["stopped"]
    assert setup.json("stop_record_public.json") == {"stage": "fork", "error_class": "no_hsc", "code_file": "tools/sprint/run_case.py", "line": None}


def test_a_traceback_gives_the_error_class_and_the_code_line(tmp_path):
    trace = (
        "Traceback (most recent call last):\n"
        f'  File "{run_case.REPO / "sketch2sim" / "optim" / "spec_loop" / "d0_driver.py"}", line 566, in d0_arguments\n'
        "    raise TwoColumnFeedsError('made up')\n"
        "TwoColumnFeedsError: made up\n"
    )
    setup = Setup(tmp_path, {"d0": {"exit": 8, "stderr": trace}})
    assert setup.main() == run_case.EXIT["stopped"]
    assert setup.json("stop_record_public.json") == {
        "stage": "d0", "error_class": "TwoColumnFeedsError", "code_file": "sketch2sim/optim/spec_loop/d0_driver.py", "line": "566",
    }


# ---------------------------------------------------------------- task 1, point 4: the flags


def test_the_source_sheet_is_required_for_both_kinds(tmp_path):
    setup = Setup(tmp_path)
    for kind in ("development", "test"):
        argv = setup.argv(kind=kind)
        i = argv.index("--source-sheet")
        with pytest.raises(SystemExit):
            run_case.main(argv[:i] + argv[i + 2:], hooks=setup.hooks)


def test_the_source_sheet_is_passed_to_no_child_and_copied_nowhere(tmp_path):
    setup = Setup(tmp_path)
    assert setup.main("--stop-after", "search") == 0
    source = str(setup.case["source"].resolve())
    for c in setup.children():
        assert source not in c["argv"] and not any("source.json" in arg for arg in c["argv"])
    data = setup.case["source"].read_bytes()
    for path in setup.run.rglob("*"):
        if path.is_file():
            assert path.read_bytes() != data, path


# ---------------------------------------------------------------- task 1, point 5: --fork-from


def test_fork_from_copies_the_fork_folder(tmp_path):
    setup = Setup(tmp_path)
    source = helpers.write_fork_folder(tmp_path / "earlier" / "fork", setup.case["image"])
    setup.hooks.structure_md = helpers.write_structure_md(tmp_path / "STRUCTURE_made_up.md", ["runs/made_up_bench/"])
    assert setup.main("--fork-from", str(source)) == 0
    fork = next(line for line in setup.status() if line["stage"] == "fork")
    assert fork["mode"] == "copied" and fork["exit_code"] == 0 and fork["source"] == str(source.resolve())
    assert "fork" not in [c["child"] for c in setup.children()]
    assert (setup.run / "fork" / "fork_input.json").read_bytes() == (source / "fork_input.json").read_bytes()
    command = setup.json("run_case_command.json")
    assert command["fork_from"] == str(source.resolve())
    assert command["inputs"]["fork_from"]["sha256"] == hashlib.sha256((source / "fork_input.json").read_bytes()).hexdigest()
    assert any(entry["event"] == "fork_copied" for entry in setup.lines("run_case_log.jsonl"))


def test_fork_from_refusals(tmp_path):
    setup = Setup(tmp_path)
    setup.hooks.structure_md = helpers.write_structure_md(tmp_path / "STRUCTURE_made_up.md", ["runs/made_up_bench/"])
    good = helpers.write_fork_folder(tmp_path / "ok" / "fork", setup.case["image"])
    # a folder without its fork_input.json
    bare = tmp_path / "bare"
    bare.mkdir()
    assert setup.main("--fork-from", str(bare)) == run_case.EXIT["refused"]
    # built from another drawing
    other = tmp_path / "other.png"
    other.write_bytes(b"another made-up drawing")
    wrong = helpers.write_fork_folder(tmp_path / "wrong" / "fork", other)
    assert setup.main("--fork-from", str(wrong)) == run_case.EXIT["refused"]
    # a test takes no --fork-from
    setup.test_kind()
    assert setup.main("--fork-from", str(good), kind="test") == run_case.EXIT["refused"]
    assert not setup.run.exists()


def test_fork_from_under_a_bench_path_is_refused(tmp_path, monkeypatch):
    monkeypatch.setattr(run_case, "REPO", tmp_path)
    setup = Setup(tmp_path)
    setup.hooks.structure_md = helpers.write_structure_md(tmp_path / "STRUCTURE_made_up.md", ["runs/made_up_bench/", "tests/made_up/fixtures/"])
    inside = helpers.write_fork_folder(tmp_path / "runs" / "made_up_bench" / "x" / "fork", setup.case["image"])
    assert setup.main("--fork-from", str(inside)) == run_case.EXIT["refused"]
    outside = helpers.write_fork_folder(tmp_path / "runs" / "c_made_up_fork" / "fork", setup.case["image"])
    assert run_case.bench_paths(setup.hooks.structure_md) == [(tmp_path / "runs/made_up_bench").resolve(), (tmp_path / "tests/made_up/fixtures").resolve()]
    assert setup.main("--fork-from", str(outside)) == 0


def test_the_bench_list_is_read_from_the_page_and_refused_when_unreadable(tmp_path):
    with pytest.raises(run_case.Refused):
        run_case.bench_paths(tmp_path / "missing.md")
    page = tmp_path / "no_section.md"
    page.write_text("# nothing\n", encoding="utf-8")
    with pytest.raises(run_case.Refused):
        run_case.bench_paths(page)


# ---------------------------------------------------------------- task 1, point 6: book and remark


def test_book_and_remark_go_into_the_command_record(tmp_path):
    setup = Setup(tmp_path)
    assert setup.main("--remark", "a made-up remark") == 0
    command = setup.json("run_case_command.json")
    assert command["book"] == "closed" and command["remark"] == "a made-up remark"
    assert "audit_open_book" not in [c["child"] for c in setup.children()]
    for flag in ("--web", "--drawing-to-builder"):
        other = Setup(tmp_path / flag.strip("-"))
        assert other.main(flag) == 0
        assert other.json("run_case_command.json")["book"] == "open"
        assert other.json("base/handover.json")["book"] == "open"
        audit = next(line for line in other.status() if line["stage"] == "audit")
        assert audit["open_book_audit_exit"] == 0


@pytest.mark.parametrize("flag", ["--web", "--drawing-to-builder", "--variables"])
def test_a_test_takes_no_open_book_switch(tmp_path, flag):
    setup = Setup(tmp_path)
    setup.test_kind()
    extra = [flag] if flag != "--variables" else [flag, str(setup.case["answers"])]
    assert setup.main(*extra, kind="test") == run_case.EXIT["refused"]


# ---------------------------------------------------------------- task 1, point 7: status and the hash chain


def test_status_holds_each_stages_run_id_and_exit_code(tmp_path):
    setup = Setup(tmp_path)
    assert setup.main() == 0
    for line in setup.status():
        assert set(line) >= {"stage", "start", "end", "exit_code", "deadline_s", "timed_out", "run_id", "mode"}
        if line["stage"] in ("basis", "d0", "loop", "accept"):
            assert (setup.run / line["stage"] / line["run_id"]).is_dir()
        else:
            assert line["run_id"] is None


def test_the_command_record_and_freeze_check_start_the_hash_chain(tmp_path):
    setup = Setup(tmp_path, reactions=True)
    assert setup.main() == 0
    command = setup.json("run_case_command.json")
    assert {"commit", "git_status", "machine", "sketch2sim_file", "book", "remark", "fork_from"} <= set(command)
    assert command["sketch2sim_file"] and Path(command["sketch2sim_file"]).name == "__init__.py"
    text = (setup.run / "freeze_check.txt").read_text(encoding="utf-8")
    for name, key in (("image", "image"), ("workbook", "workbook"), ("answers", "answers"), ("source sheet", "source"), ("reactions", "reactions")):
        digest = hashlib.sha256(setup.case[key].read_bytes()).hexdigest()
        assert command["inputs"][name]["sha256"] == digest, name
        assert command["inputs"][name]["path"] == str(setup.case[key].resolve())
        assert re.search(rf"^{name}: sha256 {digest}: ", text, re.MULTILINE), name


# ---------------------------------------------------------------- task 1, point 8: the levels


def test_level_l1_needs_the_read_back_of_the_basis_block(tmp_path):
    record = {"basis_change": {"components_after": ["Comp-Q"], "package_after": "Package-Q"}}
    setup = Setup(tmp_path / "b", {"d0": {"write": {"d0/29990101T000000Z-x/d0_record.json": json.dumps(record)}}})
    assert setup.main("--stop-after", "d0") == 0
    level = setup.json("level.json")
    assert level["level"] == "L0" and level["evidence"]["L1"]["d0_read_back_matches_the_basis_block"] is False


def test_level_l2_needs_accepted_searchable_and_the_folder_check(tmp_path):
    setup = Setup(tmp_path)
    assert setup.main() == 0
    level = setup.json("level.json")
    assert level["level"] == "L2" and level["evidence"]["L2"]["accepted"] and level["evidence"]["L2"]["searchable"]
    stop = Setup(tmp_path / "dry", {"dry_run": {"exit": 7}})
    assert stop.main() == run_case.EXIT["stopped"]
    assert stop.json("level.json")["level"] == "L1"
    assert stop.json("stop_record_public.json")["error_class"] == "base_refused"


# ---------------------------------------------------------------- task 1, point 9: the package "not given"


def test_the_package_may_be_not_given(tmp_path):
    setup = Setup(tmp_path, package="not given")
    assert setup.main() == 0
    assert "result: pass" in (setup.run / "answer_check.txt").read_text(encoding="utf-8")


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
    assert [c["child"] for c in setup.children()] == ["checks", "audit"]


# ---------------------------------------------------------------- task 1, point 10: the prompt audit


def test_the_prompt_audit_names_planted_values_and_texts_by_id_or_key_only(tmp_path):
    planted = {
        "fork": {"write": {"fork/outputs/hysys_combined_latest.py": "stream.MassFlow.SetValue(2718, 'kg/h')\n"}},
        "loop": {"write": {"agents/llm_calls.jsonl": json.dumps({"prompt": "the heater takes 31.4 kW; see lit:Made-Up Book, PDF p. 999"}) + "\n"}},
    }
    setup = Setup(tmp_path, planted, reactions=True)
    assert setup.main() == 0
    text = (setup.run / "prompt_audit.txt").read_text(encoding="utf-8")
    assert "  p_flow: fork/outputs/hysys_combined_latest.py: 1" in text
    assert "  q_duty: agents/llm_calls.jsonl: 1" in text
    assert "  reactions.json:reactions[0].provenance: agents/llm_calls.jsonl: 1" in text
    for value in ("2718", "31.4", "Made-Up Book"):
        assert value not in text, value
    assert "result: HITS" in text


def test_the_prompt_audit_finds_nothing_in_clean_records(tmp_path):
    setup = Setup(tmp_path, {"loop": {"write": {"agents/llm_calls.jsonl": json.dumps({"prompt": "no number of the case"}) + "\n"}}}, reactions=True)
    assert setup.main() == 0
    assert "result: no hit" in (setup.run / "prompt_audit.txt").read_text(encoding="utf-8")


# ---------------------------------------------------------------- the census, the marker, the records


def test_the_census_ends_only_a_process_new_in_its_second_census(tmp_path):
    setup = Setup(tmp_path)
    setup.table.start_hysys(555, started=42)  # runs before the chain: no HYSYS stage starts
    assert setup.main() == run_case.EXIT["hysys_start"]
    assert setup.json("stop_record_public.json")["error_class"] == "hysys_running"
    assert [c["child"] for c in setup.children()] == ["checks", "audit"]
    assert setup.table.killed == []


def test_a_hysys_left_by_its_own_stage_is_ended_by_its_id(tmp_path):
    setup = Setup(tmp_path)
    setup.hooks.after_child = lambda child: setup.table.start_hysys(777, started=4242) if child == "accept" else None
    assert setup.main() == 0
    assert setup.table.killed == [777]
    log = setup.lines("run_case_log.jsonl")
    ended = [entry for entry in log if entry["event"] == "ended"]
    assert [(e["stage"], e["pid"], e["started"]) for e in ended] == [("accept", 777, 4242)]
    censuses = {(c["when"], c["stage"]) for c in log if c["event"] == "census"}
    assert censuses == {(when, stage) for when in ("before", "after") for stage in ("fork", "d0", "loop", "accept")}


def test_a_new_hysys_without_a_start_time_is_never_ended(tmp_path):
    setup = Setup(tmp_path)
    setup.hooks.after_child = lambda child: setup.table.start_hysys(888, started=None) if child == "d0" else None
    assert setup.main() == run_case.EXIT["hysys_left"]
    assert setup.table.killed == []
    assert setup.json("stop_record_public.json")["error_class"] == "hysys_left"


def test_a_marker_present_starts_no_hysys_stage(tmp_path):
    setup = Setup(tmp_path)
    setup.marker_dir.mkdir(parents=True)
    (setup.marker_dir / "HYSYS_IN_USE_other.md").write_text("in use", encoding="utf-8")
    assert setup.main() == run_case.EXIT["hysys_start"]
    assert setup.json("stop_record_public.json")["error_class"] == "marker_present"
    assert [c["child"] for c in setup.children()] == ["checks", "audit"]


def test_a_test_run_with_a_hash_mismatch_never_starts_a_stage(tmp_path):
    setup = Setup(tmp_path)
    setup.hooks.freeze_md = helpers.write_freeze_md(tmp_path / "FREEZE_made_up.md", ["0" * 64])
    assert setup.main(kind="test") == run_case.EXIT["checks"]
    text = (setup.run / "freeze_check.txt").read_text(encoding="utf-8")
    assert "NOT FOUND" in text and "result: FAILED" in text
    assert [c["child"] for c in setup.children()] == ["checks", "audit"]


def test_a_development_run_with_a_changed_drawing_never_starts_a_stage(tmp_path):
    setup = Setup(tmp_path)
    setup.case["image"].write_bytes(b"\x89PNG another drawing")
    assert setup.main() == run_case.EXIT["checks"]
    assert [c["child"] for c in setup.children()] == ["checks", "audit"]


def test_the_public_stop_record_holds_no_number(tmp_path):
    setup = Setup(tmp_path, {"loop": {"exit": 2, "stderr": "refused: the made-up feed of 4321 kg/h at 47 C"}})
    assert setup.main() == run_case.EXIT["stopped"]
    public = setup.json("stop_record_public.json")
    assert set(public) == {"stage", "error_class", "code_file", "line"}
    assert all(isinstance(value, str) for value in public.values() if value is not None)
    assert not re.search(r"\d", public["stage"] + public["error_class"])
    assert re.fullmatch(r"[A-Za-z0-9_./-]+", public["code_file"])
    assert public["line"] is None or re.fullmatch(r"\d+", public["line"])
    text = (setup.run / "stop_record_public.json").read_text(encoding="utf-8")
    assert "4321" not in text and "47" not in text


def test_refusals_before_any_stage(tmp_path):
    setup = Setup(tmp_path)
    assert run_case.main(setup.argv("--fake"), hooks=None) == run_case.EXIT["refused"]
    bad_marker = setup.argv()
    bad_marker[bad_marker.index("--marker") + 1] = str(setup.marker_dir / "marker.md")
    assert run_case.main(bad_marker, hooks=setup.hooks) == run_case.EXIT["refused"]
    bad_reactions = tmp_path / "bad_reactions.json"
    bad_reactions.write_text(json.dumps({"format": "something else"}), encoding="utf-8")
    assert setup.main("--reactions", str(bad_reactions)) == run_case.EXIT["refused"]
    assert not setup.run.exists()
    assert setup.main() == 0
    assert setup.main() == run_case.EXIT["refused"]  # one chain per run folder


# ---------------------------------------------------------------- task 1, point 11 and the help


def test_help_lists_every_stage_flag_file_and_exit_code():
    done = subprocess.run([sys.executable, str(helpers.RUN_CASE), "--help"], capture_output=True, timeout=120, check=True, cwd=helpers.ROOT)
    text = done.stdout.decode("utf-8", "replace")
    for stage in run_case.STAGES:
        assert re.search(rf"^  {stage}\b", text, re.MULTILINE), stage
    for flag in ("--kind", "--case", "--image", "--workbook", "--answers", "--source-sheet", "--reactions", "--run-folder",
                 "--marker", "--deadline-min", "--agents", "--live-llm", "--fork-from", "--remark", "--free-rounds",
                 "--drawing-to-builder", "--web", "--stop-after", "--solve-budget", "--morris-r", "--backbone-evals",
                 "--seed", "--variables", "--fake"):
        assert flag in text, flag
    for name in ("run_case_command.json", "freeze_check.txt", "answer_check.txt", "status.jsonl", "run_case_log.jsonl",
                 "stop_record.json", "stop_record_public.json", "prompt_audit.txt", "level.json"):
        assert name in text, name
    for code in ("0 done", "2 refused", "3 a check failed", "4 a stage stopped", "5 a HYSYS stage", "6 an AspenHysys.exe", "7 every stage ran", "8 an error"):
        assert code in text, code


def test_the_chain_holds_no_case_and_imports_only_the_process_table():
    text = helpers.RUN_CASE.read_text(encoding="utf-8")
    imports = re.findall(r"^\s*(?:from|import) (sketch2sim[\w.]*)", text, flags=re.MULTILINE)
    assert imports == ["sketch2sim.optim.hysys"]
    assert "import processes" in text
    # the only mentions of the letters cs4: the file names of P-S1's audit tool and of its
    # output, which STRUCTURE.md 3.1 fixes; no case name, path or value
    assert text.count("audit_no_cs4.py") + text.count("no_cs4_audit.json") == text.lower().count("cs4")
    for word in ("oracle", "es22", "test2", "crop", "pentan", "toluene", "benzene", "m1_", "run6", "fixtures"):
        assert word not in text.lower(), word
