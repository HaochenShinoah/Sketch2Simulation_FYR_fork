"""The chain command ``tools/sprint/run_case.py`` on stand-in children (stream C-R; brief
BRIEF_C-R_chain.md, tasks 1 and 2; STRUCTURE.md sections 2 and 3).

Each child is ``tests/optim/c_r_helpers.py`` run as a stand-in child: it writes the
hand-over files of its stage in the forms of STRUCTURE.md section 4 (made-up content). The
process census runs on ``FakeProcessTable``. No HYSYS, no model call, no test file: the case
is made up (``c_r_helpers.make_case``), a test-kind run is checked against a stand-in
freeze page, and the bench list comes from a stand-in page.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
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
        hook_kwargs.setdefault("structure_md", helpers.write_structure_md(tmp_path / "STRUCTURE_made_up.md", ["runs/made_up_bench/"]))
        self.hooks = helpers.hooks_for(run_case, self.plan, self.table, **hook_kwargs)

    def argv(self, *extra: str, kind: str = "development", agents: bool | None = None) -> list[str]:
        argv = [
            "--kind", kind,
            "--case", "madeup",
            "--image", str(self.case["image"]),
            "--workbook", str(self.case["workbook"]),
            "--answers", str(self.case["answers"]),
            "--source-sheet", str(self.case["source"]),
            "--run-folder", str(self.run),
            "--marker", str(self.marker),
            "--deadline-min", "2290",  # above 2250, the least deadline through search (22.4, item 13; 100.2, item 2; 181.2, item 11; 201.1, item 2)
        ]
        if "reactions" in self.case:
            argv += ["--reactions", str(self.case["reactions"])]
        with_agents = (kind == "test") if agents is None else agents  # a test runs with its four agents on
        if with_agents:
            argv += ["--agents", "on", "--live-llm"]
        return [*argv, *extra]

    def main(self, *extra: str, kind: str = "development", agents: bool | None = None) -> int:
        return run_case.main(self.argv(*extra, kind=kind, agents=agents), hooks=self.hooks)

    def lines(self, name: str) -> list[dict]:
        path = self.run / name
        if not path.exists():
            return []
        return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]

    def status(self) -> list[dict]:
        return self.lines("status.jsonl")

    def log(self) -> list[dict]:
        return self.lines("run_case_log.jsonl")

    def children(self) -> list[dict]:
        return self.lines("children.jsonl")

    def argv_of(self, child: str) -> list[str]:
        return next(c["argv"] for c in self.children() if c["child"] == child)

    def json(self, rel: str) -> dict:
        return json.loads((self.run / rel).read_text(encoding="utf-8"))

    def text(self, rel: str) -> str:
        return (self.run / rel).read_text(encoding="utf-8")

    def test_kind(self) -> None:
        """A stand-in freeze page: the drawing and the workbook in the section of the case,
        the sheet files in another section above "Development cases"."""
        self.hooks.freeze_md = helpers.write_freeze_md(self.tmp / "FREEZE_made_up.md", helpers.freeze_sections_of(self.case))

    def case_part(self, *lines: str) -> Path:
        """A made-up case part of the web block list (amendment 22, 22.6), beside the case's
        files; ``none`` unless other lines are given."""
        path = self.case["answers"].parent / "web_block.txt"
        path.write_text("\n".join(["# s2s-web-block-1 case", *(lines or ("none",))]) + "\n", encoding="utf-8")
        return path


def edit_json(path: Path, change) -> None:
    data = json.loads(path.read_text(encoding="utf-8"))
    change(data)
    path.write_text(json.dumps(data), encoding="utf-8")


# ---------------------------------------------------------------- task 2: the whole chain on stand-ins


def test_a_development_run_goes_through_its_stages_in_order(tmp_path):
    setup = Setup(tmp_path)
    assert setup.main() == 0
    assert [line["stage"] for line in setup.status()] == DEVELOPMENT
    assert all(line["exit_code"] == 0 for line in setup.status())
    assert [c["child"] for c in setup.children()] == ["checks", "loader_ask", "loader", "fork", "basis", "d0", "loop", "accept", "reviewer", "export", "dry_run", "audit"]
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
    # written during the fork: an older complete basis block, and a newer loop folder
    # without its result; neither may be read
    planted = {"fork": {"write": {
        "basis/20000101T000000Z-old/basis_block.json": json.dumps({"format": "s2s-basis-block-1"}),
        "loop/29991231T235959Z-unfinished/rounds.jsonl": "{}\n",
    }}}
    setup = Setup(tmp_path, planted)
    assert setup.main() == 0
    run_ids = {line["stage"]: line["run_id"] for line in setup.status()}
    assert run_ids["basis"] != "20000101T000000Z-old" and run_ids["loop"] != "29991231T235959Z-unfinished"
    d0 = setup.json(f"d0/{run_ids['d0']}/d0_record.json")
    assert d0["inputs"]["basis_block"]["run_id"] == run_ids["basis"]
    loop = setup.json(f"loop/{run_ids['loop']}/loop_result.json")
    assert loop["inputs"]["d0"]["run_id"] == run_ids["d0"]
    acceptance = setup.json(f"accept/{run_ids['accept']}/acceptance.json")
    assert acceptance["inputs"]["loop"]["run_id"] == run_ids["loop"]
    assert setup.json("base/handover.json")["chain"]["accept"]["run_id"] == run_ids["accept"]
    assert setup.json("level.json")["evidence"]["run_ids"]["basis"] == run_ids["basis"]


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


def test_a_stop_in_search(tmp_path):
    setup = Setup(tmp_path, {"search": {"exit": 9}})
    assert setup.main("--stop-after", "search") == run_case.EXIT["stopped"]
    public = setup.json("stop_record_public.json")
    assert public["stage"] == "search" and public["error_class"] == "f1_f2_failed"
    search = next(line for line in setup.status() if line["stage"] == "search")
    assert search["exit_code"] == 9
    assert setup.argv_of("search")[setup.argv_of("search").index("--run-folder") + 1].endswith(search["run_id"])
    assert [line["stage"] for line in setup.status()][-1] == "audit"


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
    text = setup.text("freeze_check.txt")
    assert "result: pass" in text and "NOT FOUND" not in text
    assert "FREEZE.md read: a stand-in page" in text


@pytest.mark.parametrize("stop_after", ["checks", "fork", "basis", "d0", "loop", "accept", "export", "search"])
def test_a_test_takes_only_the_stop_after_of_test_stop_after(tmp_path, stop_after):
    setup = Setup(tmp_path)
    assert run_case.TEST_STOP_AFTER == ("dry_run",)
    assert setup.main("--stop-after", stop_after, kind="test") == run_case.EXIT["refused"]
    assert not setup.run.exists()


def test_a_base_case_attempt_of_a_test_ends_after_dry_run(tmp_path):
    """Haochen's answer to C-R's question 3 (2 December, about 16:50 UTC): a base-case
    attempt ends with an accepted, exported and checked base, and audit; no search."""
    setup = Setup(tmp_path)
    setup.test_kind()
    assert setup.main("--stop-after", "dry_run", kind="test") == 0
    assert [line["stage"] for line in setup.status()] == DEVELOPMENT


def test_a_test_runs_with_its_four_agents_on(tmp_path, capsys):
    setup = Setup(tmp_path)
    setup.test_kind()
    assert setup.main(kind="test", agents=False) == run_case.EXIT["refused"]
    assert "--agents on --live-llm" in capsys.readouterr().err
    assert not setup.run.exists()


# ---------------------------------------------------------------- task 1, point 2: deadlines and HYSYS stages


def test_accept_is_a_hysys_stage_with_its_own_deadline_and_loop_has_180_minutes():
    assert "accept" in run_case.HYSYS_STAGES and "accept" in run_case.OWN_DEADLINE
    assert run_case.STAGE_CAP_MIN["loop"] == 180.0 == 2 * 90.0  # amendment 201, 201.1, item 2: twice 90
    assert set(run_case.STAGE_CAP_MIN) == set(run_case.STAGES)


def test_a_stage_past_its_deadline_is_stopped(tmp_path):
    setup = Setup(tmp_path, {"loop": {"sleep_s": 60}}, stage_caps_s={"loop": 1.0})
    assert setup.main() == run_case.EXIT["stopped"]
    loop = next(line for line in setup.status() if line["stage"] == "loop")
    assert loop["timed_out"] is True
    assert setup.json("stop_record_public.json")["error_class"] == "deadline"
    assert setup.json("stop_record.json")["killed_tree"]["pid"] > 0
    assert [line["stage"] for line in setup.status()][-1] == "audit"


def test_the_tree_kill_ends_the_grandchild_too(tmp_path):
    psutil = pytest.importorskip("psutil")
    setup = Setup(tmp_path, {"loop": {"sleep_s": 60, "spawn_s": 60}}, stage_caps_s={"loop": 4.0})
    assert setup.main() == run_case.EXIT["stopped"]
    pid = int(setup.text("grandchild_loop.pid"))
    tree = setup.json("stop_record.json")["killed_tree"]
    assert pid in tree["ended"] and "tree_error" not in tree
    deadline = time.monotonic() + 15
    while psutil.pid_exists(pid) and time.monotonic() < deadline:
        time.sleep(0.1)
    assert not psutil.pid_exists(pid)


def test_the_log_names_the_rule_of_each_deadline(tmp_path):
    """A test, since a development command below its least deadline is refused (amendment
    22, 22.4, item 13); a test has no such floor, so 21 minutes still run."""
    setup = Setup(tmp_path)
    setup.test_kind()
    argv = setup.argv("--stop-after", "dry_run", kind="test")
    argv[argv.index("--deadline-min") + 1] = "21"
    assert run_case.main(argv, hooks=setup.hooks) == 0
    rules = {e["stage"]: e["rule"] for e in setup.log() if e["event"] == "stage_deadline"}
    assert rules["checks"] == "the stage's own deadline (5 min)"
    for stage in ("fork", "basis", "d0", "loop", "accept", "reviewer", "export", "dry_run"):
        assert rules[stage].startswith("what is left of --deadline-min after the audit's reserve"), stage
    assert rules["audit"] == "the audit's own deadline (15 min), always"


def test_a_stage_with_no_time_left_is_not_started(tmp_path, monkeypatch):
    clock = {"left_s": 10_000.0}
    monkeypatch.setattr(run_case.Chain, "left_s", lambda self: clock["left_s"])
    setup = Setup(tmp_path)
    setup.hooks.after_child = lambda child: clock.update(left_s=10.0) if child == "checks" else None
    assert setup.main() == run_case.EXIT["stopped"]
    assert [c["child"] for c in setup.children()] == ["checks", "loader_ask", "loader", "audit"]
    fork = next(line for line in setup.status() if line["stage"] == "fork")
    assert fork["exit_code"] is None and fork["deadline_s"] == 0.0
    assert setup.json("stop_record_public.json") == {"stage": "fork", "error_class": "deadline", "code_file": "tools/sprint/run_case.py", "line": None}


def test_the_reviewer_is_skipped_when_no_time_is_left(tmp_path, monkeypatch):
    clock = {"left_s": 10_000.0}
    monkeypatch.setattr(run_case.Chain, "left_s", lambda self: clock["left_s"])
    setup = Setup(tmp_path)
    setup.hooks.after_child = lambda child: clock.update(left_s=10.0) if child == "accept" else None
    assert setup.main() == run_case.EXIT["stopped"]
    assert "reviewer" not in [c["child"] for c in setup.children()]
    accept = next(line for line in setup.status() if line["stage"] == "accept")
    assert accept["exit_code"] == 0 and accept["reviewer_exit"] is None
    assert any(e["event"] == "reviewer_not_started" for e in setup.log())
    assert setup.json("stop_record_public.json")["stage"] == "export"
    assert [line["stage"] for line in setup.status()][-1] == "audit"


# ---------------------------------------------------------------- amendment 22, 22.4: caps, least deadline, client limit


def test_the_fork_has_95_minutes_and_d0_50_for_every_case(tmp_path):
    """Items 1 and 3 (Haochen's word of 2 December, point 6): the held-out tests too."""
    assert run_case.STAGE_CAP_MIN["fork"] == 95.0 and run_case.STAGE_CAP_MIN["d0"] == 50.0
    development = Setup(tmp_path / "development")
    assert development.main("--stop-after", "d0") == 0
    test = Setup(tmp_path / "test")
    test.test_kind()
    assert test.main("--stop-after", "dry_run", kind="test") == 0
    for setup in (development, test):
        for stage, cap in (("fork", "95"), ("d0", "50")):
            argv = setup.argv_of(stage)
            assert argv[argv.index("--deadline-min") + 1] == cap, stage


@pytest.mark.parametrize(
    ("extra", "least"),
    [
        ((), 460.0),  # checks to dry_run: caps 410 (the loop's 180: 201.1, item 2), the reviewer 15, the reserve 15, 4 graces of 5
        (("--fork-from", "an_earlier_fork"), 360.0),  # a copied fork has no cap and no grace
        (("--stop-after", "checks"), 20.0),
        (("--stop-after", "fork"), 120.0),
        (("--stop-after", "basis"), 150.0),
        (("--stop-after", "d0"), 205.0),
        (("--stop-after", "accept"), 440.0),  # the reviewer's 15 from here on
        (("--stop-after", "search"), 2250.0),  # the search's cap of 1785 (amendment 100, 100.2, item 2; 181.2, item 11)
    ],
)
def test_the_least_deadline_of_a_development_command_is_the_sum_of_item_13(tmp_path, extra, least):
    args = run_case.parse(Setup(tmp_path).argv(*extra))
    assert run_case.least_deadline_min(args) == least


def test_a_test_and_a_search_only_command_have_no_least_deadline(tmp_path):
    setup = Setup(tmp_path)
    assert run_case.least_deadline_min(run_case.parse(setup.argv(kind="test"))) is None
    assert run_case.least_deadline_min(run_case.parse(setup.argv("--search-only", kind="test"))) is None
    assert run_case.least_deadline_min(run_case.parse(setup.argv("--search-only"))) is None


def test_a_development_command_below_its_least_deadline_is_refused_before_any_stage(tmp_path, capsys):
    setup = Setup(tmp_path)
    argv = setup.argv()
    argv[argv.index("--deadline-min") + 1] = "459.5"
    assert run_case.main(argv, hooks=setup.hooks) == run_case.EXIT["refused"]
    err = capsys.readouterr().err
    assert "refused: --deadline-min 459.5 is below 460," in err and "(amendment 22, 22.4, item 13)" in err
    assert not setup.run.exists()
    argv[argv.index("--deadline-min") + 1] = "460"
    assert run_case.main(argv, hooks=setup.hooks) == 0


def test_basis_the_reviewer_and_a_live_search_get_the_client_limit_from_the_harness_pin(tmp_path, monkeypatch):
    """Item 16: S2S_LLM_TIMEOUT of the basis child and of the reviewer child is that agent's
    deadline per try from the harness's pin, never a number of the chain's own. Way (a) of
    C-R's request 4 (amendment 52, 52.7): a search that runs live with the agents on gets the
    longest deadline per try of the whole pin ("*"), the bound to which the launcher holds a
    live run's client limit. Every other child keeps the session's value."""
    monkeypatch.setenv("S2S_LLM_TIMEOUT", "3600")
    asked = []

    def pin(agents, timeout_s):
        asked.append((list(agents), timeout_s))
        return {"basis": 432.0, "reviewer": 123.0, "*": 777.0}

    setup = Setup(tmp_path, pin_reader=pin)
    assert setup.main("--agents", "on", "--live-llm", "--stop-after", "search") == 0
    limits = {c["child"]: c["client_timeout_env"] for c in setup.children()}
    assert limits.pop("basis") == "432.0" and limits.pop("reviewer") == "123.0" and limits.pop("search") == "777.0"
    assert set(limits) == {"checks", "loader_ask", "loader", "fork", "d0", "loop", "accept", "export", "dry_run", "audit"}
    assert set(limits.values()) == {"3600"}
    assert asked[:2] == [(["basis"], 1800.0), (["reviewer"], 900.0)]  # each read within its stage's deadline
    assert len(asked) == 3 and asked[2][0] == ["*"] and asked[2][1] == 1785 * 60  # the search stage's cap
    logged = [(e["child"], e["agent"], e["value_s"]) for e in setup.log() if e["event"] == "client_timeout"]
    assert logged == [("basis", "basis", 432.0), ("reviewer", "reviewer", 123.0), ("search", "*", 777.0)]


@pytest.mark.parametrize("flags", [("--agents", "off"), ("--agents", "off", "--live-llm")])
def test_a_search_that_does_not_run_live_with_the_agents_keeps_the_session_client_limit(tmp_path, monkeypatch, flags):
    """Way (a) acts only on a search that calls the model: with the agents off, with or
    without --live-llm, the search child keeps the session's S2S_LLM_TIMEOUT and the pin is
    not read for it. (--agents on without --live-llm is refused: amendment 27, 27.2, item 5.)"""
    monkeypatch.setenv("S2S_LLM_TIMEOUT", "3600")
    asked = []

    def pin(agents, timeout_s):
        asked.append(list(agents))
        return {"basis": 432.0, "reviewer": 123.0, "*": 777.0}

    setup = Setup(tmp_path, pin_reader=pin)
    assert setup.main(*flags, "--stop-after", "search") == 0
    limits = {c["child"]: c["client_timeout_env"] for c in setup.children()}
    assert limits["search"] == "3600"
    assert ["*"] not in asked


def test_a_live_search_is_not_started_when_the_pin_cannot_be_read(tmp_path):
    """As basis: a pin that cannot be read stops the chain before the search child starts."""

    def pin(agents, timeout_s):
        if list(agents) == ["*"]:
            raise run_case.ChainError("the harness's pin could not be read (exit 1, ImportError)")
        return {"basis": 600.0, "reviewer": 300.0}

    setup = Setup(tmp_path, pin_reader=pin)
    assert setup.main("--agents", "on", "--live-llm", "--stop-after", "search") == run_case.EXIT["stopped"]
    assert "search" not in [c["child"] for c in setup.children()]
    assert setup.json("stop_record_public.json")["stage"] == "search"
    assert setup.json("stop_record_public.json")["error_class"] == "child_not_started"
    assert "ImportError" in setup.json("stop_record.json")["note"]


def test_basis_is_not_started_when_its_pin_cannot_be_read(tmp_path):
    def pin(agents, timeout_s):
        raise run_case.ChainError("the harness's pin could not be read (exit 1, ModuleNotFoundError)")

    setup = Setup(tmp_path, pin_reader=pin)
    assert setup.main() == run_case.EXIT["stopped"]
    assert [c["child"] for c in setup.children()] == ["checks", "loader_ask", "loader", "fork", "audit"]
    assert setup.json("stop_record_public.json") == {"stage": "basis", "error_class": "child_not_started", "code_file": "tools/sprint/run_case.py", "line": None}
    assert "ModuleNotFoundError" in setup.json("stop_record.json")["note"]


def test_the_reviewer_is_not_started_when_its_pin_cannot_be_read(tmp_path):
    def pin(agents, timeout_s):
        if list(agents) == ["reviewer"]:
            raise run_case.ChainError("the harness's pin could not be read (exit 1, AttributeError)")
        return {"basis": 600.0}

    setup = Setup(tmp_path, pin_reader=pin)
    setup.main()
    assert "reviewer" not in [c["child"] for c in setup.children()]
    assert any(e["event"] == "reviewer_not_started" and "AttributeError" in e["reason"] for e in setup.log())
    accept = next(line for line in setup.status() if line["stage"] == "accept")
    assert accept["exit_code"] == 0 and accept["reviewer_exit"] is None
    assert "export" in [line["stage"] for line in setup.status()]


@pytest.mark.parametrize("values", [{}, {"basis": 0.0}, {"basis": -1.0}, {"basis": float("nan")}, {"basis": float("inf")},
                                    {"basis": True}, {"basis": "600"}, {"basis": None}, None, [600.0]])
def test_a_pin_without_a_deadline_per_try_is_a_chain_error(values):
    with pytest.raises(run_case.ChainError, match="no deadline per try for basis"):
        run_case.pin_deadline_s(values, "basis")


def test_a_pin_deadline_is_taken_as_it_stands():
    assert run_case.pin_deadline_s({"basis": 600, "reviewer": 300.0}, "basis") == 600.0
    assert run_case.pin_deadline_s({"basis": 600, "reviewer": 300.0}, "reviewer") == 300.0


def _stand_in_harness(root: Path, body: str) -> Path:
    """A made-up tree that holds only sketch2sim/optim/agents/_harness.py."""
    agents = root / "sketch2sim" / "optim" / "agents"
    agents.mkdir(parents=True)
    for folder in (root / "sketch2sim", root / "sketch2sim" / "optim", agents):
        (folder / "__init__.py").write_text("", encoding="utf-8")
    (agents / "_harness.py").write_text(body, encoding="utf-8")
    return root


def test_the_pin_is_read_from_pin_entry_for_in_a_child_process(tmp_path):
    root = _stand_in_harness(
        tmp_path / "tree",
        "import collections\n"
        "Entry = collections.namedtuple('Entry', 'deadline_s')\n"
        "def pin_entry_for(agent):\n"
        "    return Entry({'basis': 432.0, 'reviewer': 123.0}.get(agent, 900.0))\n"
        "print('a line the reader skips')\n",
    )
    assert run_case.read_agent_pin(["basis", "reviewer"], 120.0, root=root) == {"basis": 432.0, "reviewer": 123.0}


def test_the_longest_deadline_of_the_whole_pin_is_read_in_a_child_process(tmp_path):
    """Way (a): "*" asks for the longest deadline per try over every entry of AGENT_PIN, the
    launcher's own bound; a harness without AGENT_PIN is a chain error that quotes no output."""
    root = _stand_in_harness(
        tmp_path / "tree",
        "import collections\n"
        "Entry = collections.namedtuple('Entry', 'deadline_s')\n"
        "AGENT_PIN = {'A1': Entry(600.0), 'A4': Entry(120.0), 'basis': Entry(650.0)}\n"
        "def pin_entry_for(agent):\n"
        "    return AGENT_PIN[agent]\n",
    )
    assert run_case.read_agent_pin(["*"], 120.0, root=root) == {"*": 650.0}
    assert run_case.read_agent_pin(["A1", "*"], 120.0, root=root) == {"A1": 600.0, "*": 650.0}
    bare = _stand_in_harness(tmp_path / "bare", "def pin_entry_for(agent):\n    return None\n")
    with pytest.raises(run_case.ChainError) as caught:
        run_case.read_agent_pin(["*"], 120.0, root=bare)
    assert "ImportError" in str(caught.value)


@pytest.mark.parametrize(
    ("body", "klass"),
    [
        ("raise RuntimeError('a text the chain never quotes')\n", "RuntimeError"),
        ("def pin_entry_for(agent):\n    return object()\n", "AttributeError"),
        ("", "ImportError"),  # no pin_entry_for
    ],
)
def test_a_pin_that_cannot_be_read_is_a_chain_error_that_quotes_no_output(tmp_path, body, klass):
    root = _stand_in_harness(tmp_path / "tree", body)
    with pytest.raises(run_case.ChainError) as caught:
        run_case.read_agent_pin(["basis"], 120.0, root=root)
    message = str(caught.value)
    assert message.startswith("the harness's pin could not be read") and klass in message
    assert "a text the chain never quotes" not in message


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
    assert s[s.index("--reactions") + 1] == reactions  # amendment 121, 121.3, item 3


def test_the_search_child_gets_the_reactions_sheet_when_the_case_has_one_and_nothing_when_not(tmp_path):
    """Amendment 121, 121.3, item 3: the chain passes its own --reactions path on to the search
    child as --reactions PATH when the case has a reactions sheet (the launcher forms one
    constraint entry per bed of each reactor unit that a temperature limit of the sheet names,
    and checks the file's SHA-256 against the handover's), and passes nothing when it has
    none. The recorded command holds the path and its SHA-256: run_case_command.json for the
    attempt, run_case_command_search.json for a --search-only line, whose search child gets
    the same file. A stopped search's stop_record.json holds the child's line, with the
    flag."""
    setup = Setup(tmp_path / "sheet", reactions=True)
    assert setup.main("--stop-after", "search") == 0
    reactions = setup.case["reactions"].resolve()
    search = setup.argv_of("search")
    assert search.count("--reactions") == 1 and search[search.index("--reactions") + 1] == str(reactions)
    recorded = setup.json("run_case_command.json")
    assert recorded["inputs"]["reactions"] == {"path": str(reactions), "sha256": run_case.sha256_file(reactions)}
    assert recorded["argv"][recorded["argv"].index("--reactions") + 1] == str(setup.case["reactions"])

    none = Setup(tmp_path / "none")
    assert none.main("--stop-after", "search") == 0
    assert "--reactions" not in none.argv_of("search") and "reactions" not in none.json("run_case_command.json")["inputs"]

    attempt = _attempt(tmp_path / "attempt", reactions=True)
    assert _search_only(attempt) == 0
    sheet = attempt.case["reactions"].resolve()
    child = attempt.argv_of("search")
    assert child[child.index("--reactions") + 1] == str(sheet)
    assert attempt.json(run_case.SEARCH_RECORD)["inputs"]["reactions"]["sha256"] == run_case.sha256_file(sheet)

    stopped = Setup(tmp_path / "stopped", {"search": {"exit": 9}}, reactions=True)
    assert stopped.main("--stop-after", "search") == run_case.EXIT["stopped"]
    command = stopped.json("stop_record.json")["command"]  # the search child's line as the chain records it
    assert command[command.index("--reactions") + 1] == str(stopped.case["reactions"].resolve())


def test_the_search_and_only_it_carries_the_fixed_pair_that_keeps_the_plateau_rule_off(tmp_path):
    # amendment 19, 19.4, point 3 (RULED): a search of record ends only on its budget
    # (16B.7, point 2), so the chain's search command holds the launcher's own override
    setup = Setup(tmp_path)
    assert setup.main("--agents", "on", "--live-llm", "--stop-after", "search", "--backbone-evals", "5") == 0
    s = setup.argv_of("search")
    assert s.count("--optimizer") == 2
    assert s[s.index("--optimizer") + 1] == "stopping.hv_window=1000"
    assert s[s.index("--backbone-evals") + 1] == "5"
    others = {c["child"] for c in setup.children()} - {"search"}
    assert others and all("--optimizer" not in setup.argv_of(child) for child in others)


def test_each_flag_reaches_only_the_children_structure_names(tmp_path):
    setup = Setup(tmp_path, reactions=True)
    assert setup.main("--agents", "on", "--live-llm", "--free-rounds", "on", "--web", "--web-block-case", str(setup.case_part()),
                      "--drawing-to-builder", "--cards", "basis,a1,reviewer") == 0
    names = {c["child"]: c["argv"] for c in setup.children()}
    reach = {
        "--reactions": {"basis", "loop", "export"},  # and search (121.3, item 3), which a run without --stop-after search skips
        "--live-llm": {"basis", "loop", "reviewer"},
        "--cards": {"basis", "reviewer"},  # a1's name goes to the search, which a development run without --stop-after search skips
        "--free-rounds": {"loop"},
        "--web": {"loop"},
        "--web-block-case": {"loop"},
        "--block-list": {"audit_open_book"},
        "--drawing-to-builder": {"loop"},
        "--agents": {"loop"},
        "--marker": {"fork", "d0", "loop", "accept"},
    }
    for flag, children in reach.items():
        assert {name for name, argv in names.items() if flag in argv} == children, flag
    assert "audit_open_book" in names


def test_only_the_live_children_get_the_live_switch(tmp_path, monkeypatch):
    monkeypatch.setenv("S2S_OPTIM_LIVE_LLM", "1")  # set in the shell: the chain removes it
    setup = Setup(tmp_path)
    assert setup.main("--stop-after", "search") == 0
    assert [c["child"] for c in setup.children() if c["live_env"] is not None] == []
    live = Setup(tmp_path / "live")
    assert live.main("--agents", "on", "--live-llm", "--stop-after", "search") == 0
    assert {c["child"] for c in live.children() if c["live_env"] == "1"} == {"basis", "loop", "reviewer", "search"}
    assert {c["child"] for c in live.children() if c["live_env"] is None} == {"checks", "loader_ask", "loader", "fork", "d0", "accept", "export", "dry_run", "audit"}


def test_with_agents_off_the_loop_and_the_search_run_without_the_live_switch(tmp_path):
    """B-S1's spec_loop refuses --live-llm without --agents on (its note at 7cfddae); the loop
    and the search have no agent then. Basis and the reviewer still run live."""
    setup = Setup(tmp_path)
    assert setup.main("--agents", "off", "--live-llm", "--stop-after", "search") == 0
    argv = {c["child"]: c["argv"] for c in setup.children()}
    assert "--live-llm" not in argv["loop"] and "--live-llm" not in argv["search"]
    assert argv["loop"][argv["loop"].index("--agents") + 1] == "off"
    assert "--live-llm" in argv["basis"] and "--live-llm" in argv["reviewer"]
    assert {c["child"] for c in setup.children() if c["live_env"] == "1"} == {"basis", "reviewer"}


def test_accept_13_and_14_stop_the_chain_before_export_after_the_reviewer(tmp_path):
    trace = 'Traceback (most recent call last):\n  File "made_up.py", line 3, in f\nMadeUpError: made up\n'
    for code, klass, verdict in ((13, "not_accepted", {"accepted": False, "searchable": False}), (14, "not_searchable", {"accepted": True, "searchable": False})):
        setup = Setup(tmp_path / str(code), {"accept": {"exit": code, "standard": "always", "stderr": trace}}, plan={"acceptance": verdict})
        assert setup.main() == run_case.EXIT["stopped"]
        assert [line["stage"] for line in setup.status()] == ["checks", "fork", "basis", "d0", "loop", "accept", "audit"]
        accept = next(line for line in setup.status() if line["stage"] == "accept")
        assert accept["exit_code"] == code and accept["reviewer_exit"] == 0
        assert setup.json("stop_record_public.json")["error_class"] == klass  # its verdict, not the traceback
        assert setup.json("level.json")["level"] == "L1"


def test_the_reviewer_runs_only_when_acceptance_json_exists(tmp_path):
    setup = Setup(tmp_path, {"accept": {"exit": 2}})
    assert setup.main() == run_case.EXIT["stopped"]
    assert "reviewer" not in [c["child"] for c in setup.children()]


def test_a_failed_audit_is_exit_7_when_every_stage_passed(tmp_path):
    setup = Setup(tmp_path, {"audit": {"exit": 1}})
    assert setup.main() == run_case.EXIT["audit"]
    assert not (setup.run / "stop_record.json").exists()


def test_a_stop_and_a_failed_audit_keep_the_exit_of_the_stop(tmp_path):
    setup = Setup(tmp_path, {"loop": {"exit": 2}, "audit": {"exit": 1}})
    assert setup.main() == run_case.EXIT["stopped"]
    assert setup.json("stop_record_public.json")["stage"] == "loop"


def test_an_error_of_the_chain_is_exit_8_and_still_runs_the_audit(tmp_path):
    setup = Setup(tmp_path)

    def after(child):
        if child == "basis":
            raise RuntimeError("a made-up error of the chain")

    setup.hooks.after_child = after
    assert setup.main() == run_case.EXIT["error"]
    public = setup.json("stop_record_public.json")
    assert public["stage"] == "chain" and public["error_class"] == "RuntimeError"
    assert public["code_file"] == "tools/sprint/run_case.py" and re.fullmatch(r"\d+", public["line"])
    assert [line["stage"] for line in setup.status()][-1] == "audit"


def test_a_fork_stage_that_exits_0_without_an_hsc_is_a_stop(tmp_path):
    setup = Setup(tmp_path, {"fork": {"standard": False}})
    assert setup.main() == run_case.EXIT["stopped"]
    assert setup.json("stop_record_public.json") == {"stage": "fork", "error_class": "no_hsc", "code_file": "tools/sprint/run_case.py", "line": None}


def test_a_child_that_cannot_start_is_a_stop_and_gets_its_second_census(tmp_path):
    setup = Setup(tmp_path)
    stand_in = setup.hooks.child_command
    setup.hooks.child_command = lambda child, argv: [str(tmp_path / "no_such_program.exe")] if child == "d0" else stand_in(child, argv)
    assert setup.main() == run_case.EXIT["stopped"]
    assert setup.json("stop_record_public.json") == {"stage": "d0", "error_class": "child_not_started", "code_file": "tools/sprint/run_case.py", "line": None}
    assert ("after", "d0") in [(e["when"], e["stage"]) for e in setup.log() if e["event"] == "census"]
    # a new HYSYS after a child that never started is not its own: nothing is ended
    other = Setup(tmp_path / "other")
    stand_in_other = other.hooks.child_command
    other.hooks.child_command = lambda child, argv: [str(tmp_path / "no_such_program.exe")] if child == "d0" else stand_in_other(child, argv)
    other.hooks.after_child = lambda child: other.table.start_hysys(777, started=4242) if child == "d0" else None
    assert other.main() == run_case.EXIT["hysys_left"]
    assert other.table.killed == []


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


def test_a_stop_reads_only_the_log_lines_of_its_own_child(tmp_path):
    line = json.dumps({"event": "error", "traceback": 'Traceback (most recent call last):\n  File "made_up.py", line 3, in f\nMadeUpError: of the fork\n'})
    setup = Setup(tmp_path, {"fork": {"write": {"spec_loop_log.jsonl": line + "\n"}}, "d0": {"exit": 8}})
    assert setup.main() == run_case.EXIT["stopped"]
    assert setup.json("stop_record_public.json") == {
        "stage": "d0", "error_class": "error_exit", "code_file": "sketch2sim/optim/spec_loop/__main__.py", "line": None,
    }



# ---------------------------------------------------------------- R27: a named stop's code in its error class


@pytest.mark.parametrize(("stage", "record_stage", "code"), [("d0", "d0_driver", "two_column_feeds"), ("loop", "loop", "drawn_reflux_return")])
def test_a_named_stop_of_d0_or_loop_carries_its_code_in_the_error_class(tmp_path, stage, record_stage, code):
    questions = tmp_path / "runs" / "c_madeup_1" / "questions.json"
    write = {"spec_loop_log.jsonl": helpers.named_stop_line(questions, code), "questions.json": helpers.b_s1_questions(record_stage, code)}
    setup = Setup(tmp_path, {stage: {"exit": 6, "write": write}})
    assert setup.main() == run_case.EXIT["stopped"]
    assert setup.json("stop_record_public.json") == {
        "stage": stage, "error_class": f"named_stop:{code}", "code_file": "sketch2sim/optim/spec_loop/__main__.py", "line": None,
    }
    assert "12.5" not in setup.text("stop_record_public.json") and "stream" not in setup.text("stop_record_public.json")


def test_a_named_stop_reads_its_code_from_the_questions_file_that_its_log_line_names(tmp_path):
    # questions.json holds an earlier stage's record, so the loop's went to questions_loop_<run_id>.json
    second = tmp_path / "runs" / "c_madeup_1" / "questions_loop_20261202T200000.json"
    write = {
        "questions.json": helpers.b_s1_questions("d0_driver", "made_up_earlier"),
        second.name: helpers.b_s1_questions("loop", "product_not_overhead"),
        "spec_loop_log.jsonl": helpers.named_stop_line(second, "made_up_line"),
    }
    setup = Setup(tmp_path, {"loop": {"exit": 6, "write": write}})
    assert setup.main() == run_case.EXIT["stopped"]
    assert setup.json("stop_record_public.json")["error_class"] == "named_stop:product_not_overhead"


def test_a_named_stop_is_not_classed_by_a_traceback_that_its_child_logged_before_it(tmp_path):
    caught = json.dumps({"event": "error", "class": "MadeUpComError", "traceback": 'Traceback (most recent call last):\n  File "made_up.py", line 3, in f\nMadeUpComError: caught; the stage went on\n'})
    questions = tmp_path / "runs" / "c_madeup_1" / "questions.json"
    write = {"spec_loop_log.jsonl": caught + "\n" + helpers.named_stop_line(questions, "no_utility"), "questions.json": helpers.b_s1_questions("d0_driver", "no_utility")}
    setup = Setup(tmp_path, {"d0": {"exit": 6, "write": write}})
    assert setup.main() == run_case.EXIT["stopped"]
    assert setup.json("stop_record_public.json") == {
        "stage": "d0", "error_class": "named_stop:no_utility", "code_file": "sketch2sim/optim/spec_loop/__main__.py", "line": None,
    }


def test_a_named_stop_of_basis_carries_the_code_of_its_questions_json(tmp_path):
    setup = Setup(tmp_path, {"basis": {"exit": 6, "write": {"basis/20261202T200000/questions.json": helpers.b_s2_basis_questions("unit_type")}}})
    assert setup.main() == run_case.EXIT["stopped"]
    assert setup.json("stop_record_public.json") == {
        "stage": "basis", "error_class": "named_stop:unit_type", "code_file": "sketch2sim/optim/agents/basis_agent.py", "line": None,
    }


@pytest.mark.parametrize("code", ["made_up_12", "Made_Up", "made up", "made__up", "_made_up", "made-up", "", "a" * 65, 12, None])
def test_a_code_other_than_letters_joined_by_underscores_stays_out_of_the_error_class(tmp_path, code):
    questions = tmp_path / "runs" / "c_madeup_1" / "questions.json"
    write = {"spec_loop_log.jsonl": helpers.named_stop_line(questions, code), "questions.json": helpers.b_s1_questions("loop", code)}
    setup = Setup(tmp_path, {"loop": {"exit": 6, "write": write}})
    assert setup.main() == run_case.EXIT["stopped"]
    assert setup.json("stop_record_public.json")["error_class"] == "named_stop"
    # no record and no log line: the bare class too
    bare = Setup(tmp_path / "bare", {"basis": {"exit": 6}})
    assert bare.main() == run_case.EXIT["stopped"]
    assert bare.json("stop_record_public.json")["error_class"] == "named_stop"


def test_stop_b_keeps_its_class_beside_a_questions_file(tmp_path):
    setup = Setup(tmp_path, {"loop": {"exit": 7, "write": {"questions.json": helpers.b_s1_questions("loop", "made_up_code")}}})
    assert setup.main() == run_case.EXIT["stopped"]
    assert setup.json("stop_record_public.json")["error_class"] == "stop_b"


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


# ---------------------------------------------------------------- task 1, point 5: --fork-from and the bench list


def test_fork_from_copies_the_fork_folder(tmp_path):
    setup = Setup(tmp_path)
    source = helpers.write_fork_folder(tmp_path / "earlier" / "fork", setup.case["image"])
    assert setup.main("--fork-from", str(source)) == 0
    fork = next(line for line in setup.status() if line["stage"] == "fork")
    assert fork["mode"] == "copied" and fork["exit_code"] == 0 and fork["source"] == str(source.resolve())
    assert fork["child_started"] is False  # a copy: no child (96.6, item 2)
    assert "fork" not in [c["child"] for c in setup.children()]
    assert (setup.run / "fork" / "fork_input.json").read_bytes() == (source / "fork_input.json").read_bytes()
    command = setup.json("run_case_command.json")
    assert command["fork_from"] == str(source.resolve())
    assert command["inputs"]["fork_from"]["sha256"] == hashlib.sha256((source / "fork_input.json").read_bytes()).hexdigest()
    assert any(entry["event"] == "fork_copied" for entry in setup.log())


def test_fork_from_refusals(tmp_path):
    setup = Setup(tmp_path)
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


@pytest.mark.parametrize(("bench", "reason"), [
    ("runs/c_madeup_1/", "the run folder lies under a path of the bench list"),
    ("runs/", "the run folder lies under a path of the bench list"),
    ("case/answers.json", "--answers lies under a path of the bench list"),
    ("case/", "--image lies under a path of the bench list"),
])
def test_a_run_folder_or_an_input_under_the_bench_list_is_refused(tmp_path, monkeypatch, capsys, bench, reason):
    monkeypatch.setattr(run_case, "REPO", tmp_path)
    setup = Setup(tmp_path)
    setup.hooks.structure_md = helpers.write_structure_md(tmp_path / "STRUCTURE_made_up.md", [bench])
    assert setup.main() == run_case.EXIT["refused"]
    assert reason in capsys.readouterr().err
    assert not setup.run.exists()


def test_the_bench_list_is_read_from_the_page_and_refused_when_unreadable(tmp_path):
    with pytest.raises(run_case.Refused):
        run_case.bench_paths(tmp_path / "missing.md")
    page = tmp_path / "no_section.md"
    page.write_text("# nothing\n", encoding="utf-8")
    with pytest.raises(run_case.Refused):
        run_case.bench_paths(page)


def test_the_bench_list_reads_a_bare_name_beside_the_path_before_it(tmp_path):
    page = tmp_path / "page.md"
    page.write_text(
        "## 10 The bench list\n\n| Bench files and folders | What |\n|---|---|\n"
        "| `runs/a/`; `docs/x/answers.json`, `source.json`; `tools/p/` (`b.json`) | made up |\n"
        "| a row without a path | made up |\n\n"
        "| Bench modules | Why |\n|---|---|\n| `made_up/module.py` | not a path of the first table |\n\n## 11 Next\n",
        encoding="utf-8",
    )
    expected = ["runs/a", "docs/x/answers.json", "docs/x/source.json", "tools/p", "tools/p/b.json"]
    assert run_case.bench_paths(page, [tmp_path]) == [(tmp_path / p).resolve() for p in expected]
    assert run_case.bench_paths(page, [tmp_path, tmp_path / "main"])[:2] == [(tmp_path / "runs/a").resolve(), (tmp_path / "main" / "runs/a").resolve()]


# ---------------------------------------------------------------- R19: section 10 as it stands at the head of sprint/dec7

HEAD_BENCH = [
    # row 1: six run folders
    "runs/m1_cs4", "runs/m1_cs4_oracle", "runs/cs4_base_run6", "runs/cs4_base_run6b", "runs/cs4_first_e1_run6", "runs/cs4_full_study",
    # row 2: a run folder; two fixture folders, each with the files named in parentheses after it
    "runs/cs4_inputs",
    "tests/optim/fixtures/cs4_inputs", "tests/optim/fixtures/cs4_inputs/design_basis.json", "tests/optim/fixtures/cs4_inputs/modelling_register.json",
    "tests/optim/fixtures/cs4_inputs/spec_manifest.json", "tests/optim/fixtures/cs4_inputs/variables.json",
    "tests/optim/fixtures/cs4", "tests/optim/fixtures/cs4/cs4_completion.json", "tests/optim/fixtures/cs4/completion_block.json",
    # row 3: the probes' folder, then the four oracle paths, each in full since amendment 23
    "tools/hysys_probes", "tools/hysys_probes/results/probe11_cs4_oracle.hsc", "tools/hysys_probes/results/probe16_cs4_oracle.hsc",
    "tools/hysys_probes/results/probe11_cs4_oracle.json", "tools/hysys_probes/results/probe16_cs4_oracle.json",
    # row 4: the hand sheet and its source sheet beside it; "(on `sprint/b-s1-spec-loop`)" names a branch, not a path
    "docs/optimization/sprint/oracle2/answers.json", "docs/optimization/sprint/oracle2/source.json",
    # row 5: two facts files
    "docs/optimization/HYSYS_COM_OPTIMIZATION_FACTS.md", "docs/optimization/sprint/FACTS.md",
    # rows 6 to 8 (amendment 23; R37): the bench tools, the bench exporter of run 6, the stored cs4 fork records
    "tools/bench", "sketch2sim/optim/plain_base_bench.py", "tests/optim/fixtures/fork_records",
]
"""Every path of the first table of section 10 at ad08096 (the page changed at 5a671df,
amendment 23), as a reader of the page reads it."""


def test_the_bench_list_reads_each_path_of_section_10_as_it_stands_at_the_head(tmp_path):
    page = helpers.write_structure_md_at_head(tmp_path / "STRUCTURE.md")
    assert run_case.bench_paths(page, [tmp_path]) == [(tmp_path / rel).resolve() for rel in HEAD_BENCH]
    main = tmp_path / "main"
    assert run_case.bench_paths(page, [tmp_path, main]) == [(root / rel).resolve() for rel in HEAD_BENCH for root in (tmp_path, main)]
    assert run_case.bench_list(page.read_text(encoding="utf-8"), "a copy") == [(run_case.REPO / rel).resolve() for rel in HEAD_BENCH]


def test_a_path_in_parentheses_before_any_path_of_its_cell_is_read_from_the_root(tmp_path):
    page = tmp_path / "page.md"
    page.write_text(
        "## 10 The bench list\n\n| Bench files and folders | What |\n|---|---|\n"
        "| (`runs/x/`) and `b.json` | made up |\n| (with `tools/y/`) | made up |\n\n## 11 Next\n",
        encoding="utf-8",
    )
    assert run_case.bench_paths(page, [tmp_path]) == [(tmp_path / p).resolve() for p in ("runs/x", "runs/x/b.json", "tools/y")]


def _copy(source: Path, target: Path) -> Path:
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(source.read_bytes())
    return target


@pytest.mark.parametrize(("place", "reason"), [
    ("run folder", "the run folder lies under a path of the bench list (STRUCTURE.md, section 10)"),
    ("answers", "--answers lies under a path of the bench list (STRUCTURE.md, section 10)"),
    ("source", "--source-sheet lies under a path of the bench list (STRUCTURE.md, section 10)"),
    ("fork", "--fork-from lies under a path of the bench list (STRUCTURE.md, section 10)"),
    # R37 (amendment 23, point 4): the rows of tools/bench/ and of the stored cs4 fork records
    ("workbook", "--workbook lies under a path of the bench list (STRUCTURE.md, section 10)"),
    ("fork record", "--fork-from lies under a path of the bench list (STRUCTURE.md, section 10)"),
])
def test_the_bench_list_of_section_10_at_the_head_refuses_with_its_texts(tmp_path, monkeypatch, capsys, place, reason):
    monkeypatch.setattr(run_case, "REPO", tmp_path)
    setup = Setup(tmp_path, structure_md=helpers.write_structure_md_at_head(tmp_path / "STRUCTURE.md"))
    extra: list[str] = []
    if place == "run folder":
        setup.run = tmp_path / "runs" / "m1_cs4_oracle" / "c_madeup_1"
    elif place == "answers":
        setup.case["answers"] = _copy(setup.case["answers"], tmp_path / "docs" / "optimization" / "sprint" / "oracle2" / "answers.json")
    elif place == "source":
        setup.case["source"] = _copy(setup.case["source"], tmp_path / "docs" / "optimization" / "sprint" / "oracle2" / "source.json")
    elif place == "workbook":  # the bench workbook of part P12b (amendment 19), made up here
        setup.case["workbook"] = _copy(setup.case["workbook"], tmp_path / "tools" / "bench" / "cs4_settings" / "optim_settings.xlsx")
    elif place == "fork record":
        fork = tmp_path / "tests" / "optim" / "fixtures" / "fork_records" / "cs4_section" / "fork"
        extra = ["--fork-from", str(helpers.write_fork_folder(fork, setup.case["image"]))]
    else:
        extra = ["--fork-from", str(helpers.write_fork_folder(tmp_path / "tests" / "optim" / "fixtures" / "cs4" / "fork", setup.case["image"]))]
    assert setup.main(*extra) == run_case.EXIT["refused"]
    assert reason in capsys.readouterr().err
    assert not setup.run.exists()


def test_the_page_that_the_chain_reads_puts_the_bench_workbook_on_the_bench_list():
    """R37 (amendment 22, 22.8, item 9; amendment 23, point 4): the page that a run reads
    (this checkout's STRUCTURE.md, else its copy at origin/sprint/dec7) names `tools/bench/`
    in the first table of section 10, so `--workbook tools/bench/cs4_settings/optim_settings.xlsx`
    is refused; so are the stored cs4 fork records and the bench exporter of run 6."""
    text, name = run_case.sprint_page(run_case.STRUCTURE_MD)
    bench = run_case.bench_list(text, name)
    for rel in ("tools/bench/cs4_settings/optim_settings.xlsx", "tests/optim/fixtures/fork_records/cs4_section/fork",
                "sketch2sim/optim/plain_base_bench.py"):
        assert run_case.under(run_case.REPO / rel, bench), (rel, name)


def test_the_texts_of_the_refusals_of_a_page_that_cannot_be_read(tmp_path, monkeypatch):
    missing = tmp_path / "missing.md"
    renamed = helpers.write_structure_md_at_head(tmp_path / "renamed.md", helpers.SECTION_10_AT_HEAD.replace("## 10 The bench list", "## 10 The list", 1))
    unquoted = helpers.write_structure_md_at_head(tmp_path / "unquoted.md", helpers.SECTION_10_AT_HEAD.replace("`", ""))
    for page, text in (
        (missing, f"the bench list cannot be read: {missing} is missing"),
        (renamed, f"the bench list cannot be read: {renamed} has no section 10 on the bench"),
        (unquoted, f"the bench list cannot be read: no path in the first table of {unquoted}"),
    ):
        with pytest.raises(run_case.Refused) as refused:
            run_case.bench_paths(page)
        assert str(refused.value) == text
    monkeypatch.setattr(run_case, "REPO", tmp_path)  # no page here
    monkeypatch.setattr(run_case, "run_git", lambda args, hooks=None: (False, "made up: no such ref"))
    with pytest.raises(run_case.Refused) as refused:
        run_case.sprint_page(run_case.STRUCTURE_MD)
    assert str(refused.value) == f"the bench list cannot be read: docs/optimization/sprint/STRUCTURE.md is missing here and at {run_case.SPRINT_REF}"



def test_a_run_folder_that_is_not_empty_is_refused(tmp_path, capsys):
    setup = Setup(tmp_path)
    setup.run.mkdir(parents=True)
    (setup.run / "left_over.txt").write_text("made up", encoding="utf-8")
    assert setup.main() == run_case.EXIT["refused"]
    assert "the run folder exists and is not empty" in capsys.readouterr().err
    assert [p.name for p in setup.run.iterdir()] == ["left_over.txt"]
    empty = Setup(tmp_path / "empty")
    empty.run.mkdir(parents=True)
    assert empty.main() == 0


# ---------------------------------------------------------------- task 1, point 6: book and remark


def test_book_and_remark_go_into_the_command_record(tmp_path):
    setup = Setup(tmp_path)
    assert setup.main("--remark", "a made-up remark") == 0
    command = setup.json("run_case_command.json")
    assert command["book"] == "closed" and command["remark"] == "a made-up remark"
    assert command["bench_page"] == "a stand-in page"
    assert "audit_open_book" not in [c["child"] for c in setup.children()]
    for flag in ("--web", "--drawing-to-builder"):
        other = Setup(tmp_path / flag.strip("-"))
        extra = ["--web-block-case", str(other.case_part())] if flag == "--web" else []
        assert other.main(flag, *extra, agents=True) == 0  # the builder needs the agents on
        assert other.json("run_case_command.json")["book"] == "open"
        assert other.json("base/handover.json")["book"] == "open"
        audit = next(line for line in other.status() if line["stage"] == "audit")
        assert audit["open_book_audit_exit"] == 0


@pytest.mark.parametrize("flag", ["--web", "--web-block-case", "--drawing-to-builder", "--variables"])
def test_a_test_takes_no_open_book_switch(tmp_path, flag):
    setup = Setup(tmp_path)
    setup.test_kind()
    extra = {"--variables": [flag, str(setup.case["answers"])], "--web-block-case": [flag, str(setup.case_part())]}.get(flag, [flag])
    assert setup.main(*extra, kind="test") == run_case.EXIT["refused"]


def test_the_drawing_to_the_builder_is_refused_without_the_agents_before_any_stage(tmp_path, capsys):
    """Stage loop refuses --drawing-to-builder without --agents on (B-S1's 2eafb5f); the chain
    refuses it at its free checks, before the fork, and not hours later at stage loop."""
    setup = Setup(tmp_path)
    assert setup.main("--drawing-to-builder", "--agents", "off") == run_case.EXIT["refused"]
    assert "refused: --drawing-to-builder needs --agents on (the builder)" in capsys.readouterr().err
    assert not setup.run.exists()
    assert setup.main("--drawing-to-builder", agents=True) == 0
    assert "--drawing-to-builder" in setup.argv_of("loop")


@pytest.mark.parametrize("extra", [(), ("--stop-after", "fork"), ("--stop-after", "search")])
def test_agents_on_without_the_live_switch_is_refused_before_any_stage(tmp_path, capsys, extra):
    """Amendment 27, 27.2, item 5: with --agents on and without --live-llm, every agent call
    ends in llm_disabled (the chain then gives no child the harness's switch
    S2S_OPTIM_LIVE_LLM=1), the first part that fails switches back at once, and the run is
    no run of record (STRUCTURE.md 3.3, step 4). The chain refuses such a command at its free
    checks, before stage basis; with --fork-from, basis would be the first stage."""
    setup = Setup(tmp_path)
    assert setup.main("--agents", "on", *extra) == run_case.EXIT["refused"]
    assert "refused: --agents on needs --live-llm: without it every agent call ends in llm_disabled" in capsys.readouterr().err
    assert not setup.run.exists()
    source = helpers.write_fork_folder(tmp_path / "earlier" / "fork", setup.case["image"])
    assert setup.main("--agents", "on", "--fork-from", str(source), *extra) == run_case.EXIT["refused"]
    assert not setup.run.exists()


def test_agents_on_with_the_live_switch_reaches_basis_and_every_agent_child(tmp_path):
    """27.2, item 5: with --agents on --live-llm the chain itself sets the harness's switch
    for basis, loop and the reviewer, whatever the shell holds (runs_live; Chain.child)."""
    setup = Setup(tmp_path)
    assert setup.main("--agents", "on", "--live-llm") == 0
    assert {c["child"] for c in setup.children() if c["live_env"] == "1"} == {"basis", "loop", "reviewer"}
    assert all("--live-llm" in setup.argv_of(child) for child in ("basis", "loop", "reviewer"))
    assert "--agents on needs --live-llm" in (run_case.__doc__ or "")


def test_the_account_reaches_the_three_children_of_spec_loop_and_the_command_record(tmp_path):
    """B-S1's answer to request 2: the chain passes --account to the children of spec_loop,
    which write it into the marker and into command.jsonl (RULES.md section 5); the other
    children take no such flag."""
    setup = Setup(tmp_path)
    assert setup.main("--account", "machine-Z-account-of-a-stream") == 0
    given = []
    for child in setup.children():
        argv = child["argv"]
        if child["child"] in ("fork", "d0", "loop"):
            assert argv[argv.index("--account") + 1] == "machine-Z-account-of-a-stream", child["child"]
            given.append(child["child"])
        else:
            assert "--account" not in argv, child["child"]
    assert given == ["fork", "d0", "loop"]
    assert setup.json("run_case_command.json")["account"] == "machine-Z-account-of-a-stream"


def test_without_the_account_no_child_gets_one_and_the_record_holds_null(tmp_path):
    setup = Setup(tmp_path)
    assert setup.main() == 0
    assert all("--account" not in child["argv"] for child in setup.children())
    assert setup.json("run_case_command.json")["account"] is None


@pytest.mark.parametrize("account", ["two words", "someone@example.org", "", "_made_up", "a" * 65, "line\nbreak"])
def test_an_account_that_is_not_a_label_is_refused_before_any_stage(tmp_path, capsys, account):
    """The marker holds the account on a line of its own: a label of letters, digits, '.',
    '_' and '-', never an address."""
    setup = Setup(tmp_path)
    assert setup.main("--account", account) == run_case.EXIT["refused"]
    assert "refused: --account is not a label (letters, digits, '.', '_', '-')" in capsys.readouterr().err
    assert not setup.run.exists()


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
    variables = tmp_path / "made_up_variables.json"
    variables.write_text(json.dumps({"variables": []}), encoding="utf-8")
    assert setup.main("--variables", str(variables)) == 0
    command = setup.json("run_case_command.json")
    assert {"commit", "git_status", "machine", "sketch2sim_file", "book", "remark", "fork_from"} <= set(command)
    assert command["sketch2sim_file"] and Path(command["sketch2sim_file"]).name == "__init__.py"
    text = setup.text("freeze_check.txt")
    case = {**setup.case, "variables": variables}
    for name, key in (("image", "image"), ("workbook", "workbook"), ("answers", "answers"), ("source sheet", "source"),
                      ("reactions", "reactions"), ("variables", "variables")):
        digest = hashlib.sha256(case[key].read_bytes()).hexdigest()
        assert command["inputs"][name]["sha256"] == digest, name
        assert command["inputs"][name]["path"] == str(case[key].resolve())
        assert re.search(rf"^{name}: sha256 {digest}: ", text, re.MULTILINE), name


def _fake_exe(folder: Path, name: str = "aspenhysys.exe") -> Path:
    """A made-up file in the place of HYSYS's executable: nothing is ever started."""
    folder.mkdir(parents=True, exist_ok=True)
    exe = folder / name
    exe.write_bytes(b"not a program")
    return exe


@pytest.mark.parametrize("quoted", [False, True])
def test_hysys_is_found_through_its_com_registration_on_any_drive(tmp_path, quoted):
    """On machine C, HYSYS is on D:, not under the system drive's Program Files. Its
    executable comes from the registration of HYSYS.Application (the review of proof 3,
    finding 9). A stand-in registry; nothing is read from the machine's."""
    exe = _fake_exe(tmp_path / "ASPEN" / "Aspen HYSYS V11.0")
    command = f'"{exe}" /Automation' if quoted else f"{exe} /Automation"
    registry = {"HYSYS.Application\\CLSID": "{MADE-UP}", "CLSID\\{MADE-UP}\\LocalServer32": command}
    assert run_case.hysys_executable(registry.get, tmp_path / "no_drive") == exe


def test_hysys_is_found_through_the_current_version_of_its_com_name(tmp_path):
    exe = _fake_exe(tmp_path / "AspenTech" / "V12")
    registry = {
        "HYSYS.Application\\CurVer": "HYSYS.Application.V12",
        "HYSYS.Application.V12\\CLSID": "{MADE-UP}",
        "CLSID\\{MADE-UP}\\LocalServer32": f"{exe} /Automation",
    }
    assert run_case.hysys_executable(registry.get, tmp_path / "no_drive") == exe


def test_without_a_registered_file_hysys_is_looked_for_under_program_files_of_the_drive(tmp_path):
    exe = _fake_exe(tmp_path / "Program Files" / "AspenTech" / "Aspen HYSYS V12.1", "AspenHysys.exe")
    assert run_case.hysys_executable({}.get, tmp_path) == exe
    gone = {"HYSYS.Application\\CLSID": "{MADE-UP}", "CLSID\\{MADE-UP}\\LocalServer32": str(tmp_path / "gone" / "aspenhysys.exe")}
    assert run_case.hysys_executable(gone.get, tmp_path) == exe
    assert run_case.hysys_executable(gone.get, tmp_path / "no_drive") is None


def test_the_hysys_build_line_names_the_found_file_and_its_folder(tmp_path):
    exe = _fake_exe(tmp_path / "ASPEN" / "Aspen HYSYS V11.0")
    line = run_case.hysys_build(False, find=lambda: exe)
    assert line.startswith("aspenhysys.exe") and line.endswith(f", in {exe.parent}")
    assert run_case.hysys_build(False, find=lambda: None) == "not found"
    assert run_case.hysys_build(True, find=lambda: exe) == "not read (stand-in run)"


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


def test_the_level_reads_the_run_ids_of_status_jsonl(tmp_path):
    # an accepted verdict planted in a newer folder that the accept stage did not report
    planted = json.dumps({"accepted": True, "searchable": True})
    setup = Setup(tmp_path, {"accept": {"exit": 13, "standard": "always"}}, plan={"acceptance": {"accepted": False, "searchable": False}})
    assert setup.main() == run_case.EXIT["stopped"]
    accept = next(line for line in setup.status() if line["stage"] == "accept")
    later = setup.run / "accept" / "29991231T235959Z-planted"
    later.mkdir()
    (later / "acceptance.json").write_text(planted, encoding="utf-8")
    level = run_case.level_record(setup.run, {s: 0 for s in run_case.STAGES}, True)
    assert level["evidence"]["run_ids"]["accept"] == accept["run_id"]
    assert level["evidence"]["L2"]["accepted"] is False and level["level"] == "L1"


# ---------------------------------------------------------------- task 1, point 9: the answer check


def test_the_package_may_be_not_given(tmp_path):
    setup = Setup(tmp_path, package="not given")
    assert setup.main() == 0
    assert "result: pass" in setup.text("answer_check.txt")


def test_an_answer_that_repeats_a_comparison_value_fails_the_answer_check(tmp_path):
    setup = Setup(tmp_path)
    edit_json(setup.case["answers"], lambda sheet: sheet["values"].append(
        {"id": "a9", "quantity": "flow", "location": {"kind": "stream", "label": "P9", "role": "product"},
         "value": 2718, "unit": "kg/h", "source": "drawing", "source_ref": "p_flow"}
    ))
    assert setup.main() == run_case.EXIT["checks"]
    text = setup.text("answer_check.txt")
    assert "check 3" in text and "result: FAILED" in text
    assert [c["child"] for c in setup.children()] == ["checks", "loader_ask", "loader", "audit"]


def test_a_product_purity_on_a_mass_basis_fails_check_6(tmp_path):
    setup = Setup(tmp_path)

    def mass(source):
        next(line for line in source["values"] if line["id"] == "p_purity")["basis"] = "mass"

    edit_json(setup.case["source"], mass)
    edit_json(setup.case["answers"], lambda sheet: sheet["product"]["purity"].update(basis="mass"))
    helpers.reseal(setup.case)
    assert setup.main() == run_case.EXIT["checks"]
    text = setup.text("answer_check.txt")
    assert "problem: check 6: product.purity is not an entry with the basis mole" in text
    assert text.count("problem:") == 1
    assert "result: pass" in setup.text("freeze_check.txt")


# ---------------------------------------------------------------- amendment 23, point 10: stage_basis

COLUMN = {"kind": "column", "label": "K9"}


def _give_the_column(sheet: dict, source: dict, stages: dict | None = None, feed: dict | None = None) -> None:
    """Column K9's stage count (12) and feed stage (6), given by the user from two lines of
    the source sheet; ``stages`` and ``feed`` are keys added to the two entries (Haochen's
    point 10 of 3 December, about 00:01: ``stage_basis``; ANSWERS_FORMAT.md, check 6)."""
    for line_id, quantity, value in (("k_stages", "stage_count", 12), ("k_feed", "feed_stage", 6)):
        source["values"].append({"id": line_id, "quantity": quantity, "place": COLUMN, "class": "specification",
                                 "value": value, "unit": "", "reading": "user"})
    sheet["columns"][0]["stages"] = {"id": "a7", "quantity": "stage_count", "location": COLUMN, "value": 12, "unit": "",
                                     "source": "answer", "source_ref": "k_stages", **(stages or {})}
    sheet["columns"][0]["feed_stage"] = {"id": "a8", "quantity": "feed_stage", "location": COLUMN, "value": 6, "unit": "",
                                         "source": "answer", "source_ref": "k_feed", **(feed or {})}


def _sheets(tmp_path: Path, stages: dict | None = None, feed: dict | None = None) -> tuple[dict, dict]:
    files = helpers.make_case(tmp_path / "case")
    sheet = json.loads(files["answers"].read_text(encoding="utf-8"))
    source = json.loads(files["source"].read_text(encoding="utf-8"))
    _give_the_column(sheet, source, stages, feed)
    return sheet, source


def _problems(sheet: dict, source: dict) -> list[str]:
    return run_case.answer_problems(sheet, source, sheet["source_sheet_sha256"], "madeup")


@pytest.mark.parametrize("basis", [None, "trays", "theoretical"])
def test_a_given_stage_count_and_feed_stage_may_carry_stage_basis_trays_or_theoretical(tmp_path, basis):
    keys = {} if basis is None else {"stage_basis": basis}
    sheet, source = _sheets(tmp_path, stages=keys, feed=keys)
    assert _problems(sheet, source) == []


@pytest.mark.parametrize("value", ["tray", "Trays", "theoretical stages", "", None, 12, ["trays"]])
def test_any_other_stage_basis_on_a_stage_count_or_a_feed_stage_fails_check_6(tmp_path, value):
    sheet, source = _sheets(tmp_path / "count", stages={"stage_basis": value}, feed={"stage_basis": "trays"})
    assert _problems(sheet, source) == ["check 6: columns[0].stages (a7): a stage basis outside the list"]
    sheet, source = _sheets(tmp_path / "feed", stages={"stage_basis": "theoretical"}, feed={"stage_basis": value})
    assert _problems(sheet, source) == ["check 6: columns[0].feed_stage (a8): a stage basis outside the list"]


def test_a_stage_basis_under_answers_to_questions_is_checked_as_well(tmp_path):
    """Check 8: checks 2 to 6 apply to every entry under answers_to_questions."""
    sheet, source = _sheets(tmp_path)
    answer = dict(sheet["columns"][0]["stages"], id="a9", stage_basis="theoretical")
    sheet["answers_to_questions"] = [{"id": "q_made_up", "answer": answer}]
    assert _problems(sheet, source) == []
    answer["stage_basis"] = "plates"
    assert _problems(sheet, source) == ["check 6: answers_to_questions[0] (a9): a stage basis outside the list"]


@pytest.mark.parametrize("value", ["trays", "theoretical", "trayz", None])
def test_a_stage_basis_on_an_entry_of_another_quantity_fails_check_6(tmp_path, value):
    """Check 6: the key stage_basis stands only on an entry of quantity stage_count or
    feed_stage; on an entry of another quantity it fails, whatever its value, with one problem
    (amendment 24, 24.4, items 1 and 2; ANSWERS_FORMAT.md at d28e8b4, the row stage_basis and
    check 6). values[0] is the feed's flow."""
    sheet, source = _sheets(tmp_path)
    sheet["values"][0]["stage_basis"] = value
    assert _problems(sheet, source) == [
        "check 6: values[0] (a5): a stage basis on a quantity other than stage_count or feed_stage"
    ]


def test_a_stage_basis_on_another_quantity_under_answers_to_questions_fails_as_well(tmp_path):
    """Check 8 applies check 6 to every entry under answers_to_questions (amendment 24, 24.4)."""
    sheet, source = _sheets(tmp_path)
    answer = dict(sheet["values"][0], id="a9", stage_basis="theoretical")
    sheet["answers_to_questions"] = [{"id": "q_made_up", "answer": answer}]
    assert _problems(sheet, source) == [
        "check 6: answers_to_questions[0] (a9): a stage basis on a quantity other than stage_count or feed_stage"
    ]


def test_the_chain_refuses_a_stage_basis_on_a_flow_before_any_stage(tmp_path):
    """Amendment 24, 24.4: the chain's free stage checks refuses the sheet, so no stage that
    spends starts (with --fork-from, stage basis would make its paid calls before the first
    stage that loads the sheet with B-S1's loader)."""
    setup = Setup(tmp_path)
    sheet = json.loads(setup.case["answers"].read_text(encoding="utf-8"))
    sheet["values"][0]["stage_basis"] = "trays"
    setup.case["answers"].write_text(json.dumps(sheet, indent=1), encoding="utf-8")
    helpers.reseal(setup.case)
    assert setup.main() == run_case.EXIT["checks"]
    assert [c["child"] for c in setup.children()] == ["checks", "loader_ask", "loader", "audit"]
    assert (
        "problem: check 6: values[0] (a5): a stage basis on a quantity other than stage_count or feed_stage"
        in setup.text("answer_check.txt")
    )


def test_a_given_count_with_a_stage_basis_is_compared_with_its_line_as_before(tmp_path):
    """The source sheet's lines carry no stage_basis, so checks 2 and 4 do not compare it; they
    compare the value, the unit and the place as before."""
    sheet, source = _sheets(tmp_path, stages={"stage_basis": "theoretical"})
    sheet["columns"][0]["stages"]["value"] = 13
    assert _problems(sheet, source) == ["check 4: columns[0].stages (a7): value differs from line k_stages"]


@pytest.mark.parametrize(("basis", "passes"), [("theoretical", True), ("plates", False)])
def test_the_chain_checks_the_stage_basis_before_any_stage(tmp_path, basis, passes):
    setup = Setup(tmp_path)
    sheet = json.loads(setup.case["answers"].read_text(encoding="utf-8"))
    source = json.loads(setup.case["source"].read_text(encoding="utf-8"))
    _give_the_column(sheet, source, stages={"stage_basis": basis})
    setup.case["answers"].write_text(json.dumps(sheet, indent=1), encoding="utf-8")
    setup.case["source"].write_text(json.dumps(source, indent=1), encoding="utf-8")
    helpers.reseal(setup.case)
    code = setup.main()
    text = setup.text("answer_check.txt")
    if passes:
        assert code == 0 and "result: pass" in text
    else:
        assert code == run_case.EXIT["checks"]
        assert "problem: check 6: columns[0].stages (a7): a stage basis outside the list" in text
        assert text.count("problem:") == 1
        assert [c["child"] for c in setup.children()] == ["checks", "loader_ask", "loader", "audit"]


def test_a_default_row_needs_a_rule_of_the_code(tmp_path):
    setup = Setup(tmp_path)
    edit_json(setup.case["answers"], lambda sheet: sheet["values"].append(
        {"id": "a9", "quantity": "pressure_drop", "location": {"kind": "unit", "label": "H9"}, "value": None, "unit": "kPa",
         "source": "DEFAULT", "rule": "defaults.csv row NO-SUCH-ROW"}
    ))
    assert setup.main() == run_case.EXIT["checks"]
    assert "problem: check 5: values[2] (a9): its rule is not a rule of the code" in setup.text("answer_check.txt")


def test_rule_exists_takes_a_table_row_or_a_function_of_the_code(tmp_path, monkeypatch):
    monkeypatch.setattr(run_case, "REPO", tmp_path)
    folder = tmp_path / "sketch2sim" / "optim" / "made_up"
    folder.mkdir(parents=True)
    (folder / "defaults.csv").write_text("id,label,quantity\nMADE-UP-DP,DEFAULT,pressure_drop\n", encoding="utf-8")
    (folder / "made_up_rules.py").write_text("def made_up_rule(x):\n    return x\n\n# def other_rule(x)\n", encoding="utf-8")
    assert run_case.rule_exists("defaults.csv row MADE-UP-DP")
    assert run_case.rule_exists("made_up_rules.made_up_rule")
    for rule in ("defaults.csv row MADE-UP", "step_defaults.csv row MADE-UP-DP", "made_up_rules.other_rule", "made_up_rule",
                 "MADE-UP-DP", None, "", "   ", 7, ["defaults.csv row MADE-UP-DP"]):
        assert not run_case.rule_exists(rule), rule


# ---------------------------------------------------------------- task 1, point 10: the prompt audit


def _without_hashes(text: str) -> str:
    """The audit's text without the file hashes and the time it was written, whose digits
    could hold a planted number by chance."""
    return re.sub(r"^written: .*$", "written: <time>", re.sub(r"sha256 [0-9a-f]{64}", "sha256 <hash>", text), flags=re.MULTILINE)


def test_the_prompt_audit_names_planted_values_and_texts_by_id_or_key_only(tmp_path):
    record = helpers.harness_record("builder", "c7", "the heater takes 31.4 kW; see lit:Made-Up Book, PDF p. 999", "{}", tokens_in=2718)
    record["transcript"]["tries"][0]["page"] = "ab2718" + "0" * 58  # a hash is not prompt text
    planted = {
        "fork": {"write": {"fork/outputs/hysys_combined_latest.py": "stream.MassFlow.SetValue(2718, 'kg/h')\n"}},
        "loop": {"write": {"agents/builder_c7.json": json.dumps(record)}},
    }
    setup = Setup(tmp_path, planted, reactions=True)
    assert setup.main() == 0
    text = _without_hashes(setup.text("prompt_audit.txt"))
    assert "  p_flow: fork/outputs/hysys_combined_latest.py: 1" in text
    assert "  q_duty: agents/builder_c7.json: 1" in text
    assert "  reactions.json:reactions[0].provenance: agents/builder_c7.json: 1" in text
    assert "p_flow: agents/builder_c7.json" not in text  # a JSON number and a hash are not searched
    for value in ("2718", "31.4", "Made-Up Book"):
        assert value not in text, value
    assert "result: HITS" in text


def test_the_prompt_audit_finds_nothing_in_clean_records(tmp_path):
    setup = Setup(tmp_path, {"loop": {"write": {"agents/llm_calls.jsonl": json.dumps({"prompt": "no number of the case"}) + "\n"}}}, reactions=True)
    assert setup.main() == 0
    text = setup.text("prompt_audit.txt")
    assert "  agents/basis_c1.json sha256 " in text and "  agents/llm_calls.jsonl sha256 " in text
    assert "result: no hit" in text


NO_CARD_BLOCKS = "card blocks: not read (sketch2sim/optim/agents/handbook.py is not in this tree), so no part is taken as a card block"
"""The audit's line on the card blocks in a tree without the handbook tool's module."""


def _tree_without_cards(tmp_path: Path) -> Path:
    """A made-up tree with neither the handbook tool's module nor a card file: the ``root`` of
    the older audits below (amendment 133, 133.3, item 3 (c), j_chain_t-5), so that their
    result rests on their own made-up files, not on K-S2's card files of this tree, which
    change again (133.5). Each of their helpers hands its tests the whole output, so each
    asserts the line that says that the card blocks were not read (NO_CARD_BLOCKS)."""
    root = tmp_path / "tree"
    root.mkdir(parents=True, exist_ok=True)
    return root


def _audit_one(tmp_path: Path, value, unit: str, prompt: str) -> str:
    """The audit's text for one made-up line classed comparison only and one logged prompt,
    in a tree without the handbook's cards (133.3, item 3 (c))."""
    folder = tmp_path / "run"
    (folder / "agents").mkdir(parents=True, exist_ok=True)
    (folder / "agents" / "llm_calls.jsonl").write_text(json.dumps({"prompt": prompt}) + "\n", encoding="utf-8")
    source = {"values": [{"id": "z1", "quantity": "other", "class": "comparison only", "value": value, "unit": unit}]}
    lines = run_case.prompt_audit(source, folder, {}, root=_tree_without_cards(tmp_path))
    assert NO_CARD_BLOCKS in lines
    return "\n".join(lines)


def _hit(text: str) -> bool:
    return re.search(r"^  z1: agents/llm_calls\.jsonl: \d+$", text, flags=re.MULTILINE) is not None


@pytest.mark.parametrize(
    ("value", "unit", "prompt"),
    [
        (2.5, "kW", "the cooler takes 2.50 kW"),
        (40, "kW", "about 40.0 kW"),
        (0.8, "fraction", "a split of 0.80 to the purge"),
        (1500, "kg/h", "a flow of 1,500.0 kg/h"),
    ],
)
def test_the_prompt_audit_finds_a_number_with_a_final_zero_that_its_json_form_drops(tmp_path, value, unit, prompt):
    """Amendment 14, 14.4, point 1: the printed sheet shows a final zero that the JSON
    number of the source sheet drops; a prompt may carry either form."""
    assert _hit(_audit_one(tmp_path, value, unit, prompt))


@pytest.mark.parametrize(
    ("value", "unit", "prompt"),
    [
        (0.85, "fraction", "a conversion of 85 % per pass"),
        (0.85, "fraction", "a conversion of 85.0% per pass"),
        (85, "%", "a conversion of 0.85 per pass"),
        (99.5, "mol%", "a purity of 0.995"),
        (0.995, "fraction", "a purity of 99.5 mol%"),
        (12, "wt%", "a share of 0.120"),
        (0.4, "mass fraction", "40 per cent of the feed"),
    ],
)
def test_the_prompt_audit_finds_a_fraction_as_a_percentage_and_back(tmp_path, value, unit, prompt):
    """Amendment 14, 14.4, point 2: a sheet prints some values both as a fraction and as a
    percentage; a prompt may carry the other form."""
    assert _hit(_audit_one(tmp_path, value, unit, prompt))


@pytest.mark.parametrize(
    ("value", "unit", "prompt"),
    [
        (0.85, "kW", "85 kW"),
        (85, "kW", "0.85 kW"),
        (2.5, "kW", "2.55 kW"),
        (0.85, "fraction", "0.855 and 850"),
    ],
)
def test_the_prompt_audit_turns_only_fractions_and_percentages(tmp_path, value, unit, prompt):
    """A number in another unit is not searched as a hundredth or a hundredfold of itself,
    and a longer number is no hit."""
    text = _audit_one(tmp_path, value, unit, prompt)
    assert not _hit(text) and "result: no hit" in text


def _line(line_id: str, klass: str, value, unit: str) -> dict:
    return {"id": line_id, "quantity": "other", "class": klass, "value": value, "unit": unit}


def _audit_sheet(tmp_path: Path, lines: list[dict], prompt: str) -> list[str]:
    """The audit's lines for made-up source lines and one logged prompt (no value of a case),
    in a tree without the handbook's cards (133.3, item 3 (c))."""
    folder = tmp_path / "run"
    (folder / "agents").mkdir(parents=True, exist_ok=True)
    (folder / "agents" / "llm_calls.jsonl").write_text(json.dumps({"prompt": prompt}) + "\n", encoding="utf-8")
    audit = run_case.prompt_audit({"values": lines}, folder, {}, root=_tree_without_cards(tmp_path))
    assert NO_CARD_BLOCKS in audit
    return audit


def _hit_lines(lines: list[str], line_id: str) -> list[str]:
    return sorted(line for line in lines if line.startswith(f"  {line_id}: agents/llm_calls.jsonl: "))


def _result(lines: list[str]) -> str:
    return next(line for line in lines if line.startswith("result: "))


def test_a_hit_whose_number_is_also_a_value_of_the_sheet_is_marked_and_the_result_rests_on_the_others(tmp_path):
    """Amendment 16A, 16A.8, point 4, first item: the prompt may hold a value of a
    specification line, which the user gives; a comparison-only line with the same number
    is then no sign of a leak."""
    lines = _audit_sheet(tmp_path, [_line("z1", "comparison only", 40, "kW"), _line("s1", "specification", 40, "C")], "the feed enters at 40.0 C")
    assert _hit_lines(lines, "z1") == ["  z1: agents/llm_calls.jsonl: 1 (also a value of the sheet)"]
    assert "hits: 1" in lines
    assert "hits not also a value of the sheet: 0" in lines
    assert _result(lines) == "result: no hit that is not also a value of the sheet"


def test_a_hit_whose_number_is_no_value_of_the_sheet_is_not_marked_and_counts(tmp_path):
    lines = _audit_sheet(tmp_path, [_line("z1", "comparison only", 41, "kW"), _line("s1", "specification", 40, "C")], "a duty of 41 kW at 40 C")
    assert _hit_lines(lines, "z1") == ["  z1: agents/llm_calls.jsonl: 1"]
    assert "hits not also a value of the sheet: 1" in lines
    assert _result(lines) == "result: HITS, listed above"


def test_only_the_text_of_a_specification_value_is_marked(tmp_path):
    """A comparison-only fraction 0.85 is searched as 0.85 and as 85. A specification of
    85 C explains the text 85, not the text 0.85: the two counts stand on two lines."""
    lines = _audit_sheet(
        tmp_path,
        [_line("z1", "comparison only", 0.85, "fraction"), _line("s1", "specification", 85, "C")],
        "85 C at the inlet; a split of 0.85",
    )
    assert _hit_lines(lines, "z1") == ["  z1: agents/llm_calls.jsonl: 1", "  z1: agents/llm_calls.jsonl: 1 (also a value of the sheet)"]
    assert "hits: 2" in lines and "hits not also a value of the sheet: 1" in lines
    assert _result(lines) == "result: HITS, listed above"


def test_a_number_of_a_composition_or_in_another_unit_of_a_specification_line_is_a_value_of_the_sheet(tmp_path):
    lines = _audit_sheet(
        tmp_path,
        [
            _line("z1", "comparison only", 0.25, "fraction"),
            _line("z2", "comparison only", 1500, "kg/h"),
            _line("s1", "specification", {"Comp-A": 0.25, "Comp-B": 0.75}, "fraction"),
            _line("s2", "specification", 1.5, "t/h"),
        ],
        "x = 0.25 and a feed of 1.5 t/h",
    )
    assert _hit_lines(lines, "z1") == ["  z1: agents/llm_calls.jsonl: 1 (also a value of the sheet)"]
    assert _hit_lines(lines, "z2") == ["  z2: agents/llm_calls.jsonl: 1 (also a value of the sheet)"]
    assert "hits not also a value of the sheet: 0" in lines


def test_a_text_hit_is_never_a_value_of_the_sheet(tmp_path):
    record = helpers.harness_record("builder", "c7", "the heater takes 31.4 kW; see lit:Made-Up Book, PDF p. 999", "{}")
    setup = Setup(tmp_path, {"loop": {"write": {"agents/builder_c7.json": json.dumps(record)}}}, reactions=True)
    assert setup.main() == 0
    lines = setup.text("prompt_audit.txt").splitlines()
    assert "  reactions.json:reactions[0].provenance: agents/builder_c7.json: 1" in lines
    assert "hits not also a value of the sheet: 2" in lines


@pytest.mark.parametrize(("value", "unit"), [(0, "kW"), (1, "fraction"), (1.0, ""), (0.0, "kg/h"), (100, "%"), (0, "mol%")])
def test_a_comparison_only_line_whose_number_is_0_or_1_is_listed_and_counted_and_not_searched(tmp_path, value, unit):
    """Amendment 16A, 16A.8, point 4, second item: such a number cannot show a leak."""
    lines = _audit_sheet(tmp_path, [_line("z1", "comparison only", value, unit), _line("z2", "comparison only", 7.5, "kW")], "0 1 1.0 0.0 100 % 1.00 and 7.5 kW")
    assert "comparison-only lines not searched because the number is 0 or 1: 1 (z1)" in lines
    assert "lines searched: z2" in lines
    assert _hit_lines(lines, "z1") == []
    assert _hit_lines(lines, "z2") == ["  z2: agents/llm_calls.jsonl: 1"]


def test_the_count_of_lines_not_searched_stands_also_when_it_is_0(tmp_path):
    lines = _audit_sheet(tmp_path, [_line("z2", "comparison only", 7.5, "kW")], "no number")
    assert "comparison-only lines not searched because the number is 0 or 1: 0" in lines
    assert _result(lines) == "result: no hit"


def test_a_line_with_several_numbers_is_left_out_only_when_each_is_0_or_1(tmp_path):
    """A 0 or 1 beside other numbers of a line is not searched either; the line's other
    numbers are."""
    lines = _audit_sheet(
        tmp_path,
        [
            _line("z1", "comparison only", {"Comp-A": 1.0, "Comp-B": 0.0}, "fraction"),
            _line("z2", "comparison only", {"Comp-A": 0.0, "Comp-B": 0.6}, "fraction"),
        ],
        "0 and 1 and 0.0, then 0.6",
    )
    assert "comparison-only lines not searched because the number is 0 or 1: 1 (z1)" in lines
    assert "lines searched: z2" in lines
    assert _hit_lines(lines, "z2") == ["  z2: agents/llm_calls.jsonl: 1"]


def test_the_text_0_or_1_of_a_number_in_another_unit_of_its_family_is_not_searched(tmp_path):
    """A thousand kW is also 1 MW. The text 1 cannot show a leak (the reason that 16A.8,
    point 4 gives); the line's other forms are searched."""
    line = [_line("z1", "comparison only", 1000, "kW")]
    assert _hit_lines(_audit_sheet(tmp_path / "a", line, "step 1 of the column"), "z1") == []
    assert _hit_lines(_audit_sheet(tmp_path / "b", line, "a duty of 1,000 kW"), "z1") == ["  z1: agents/llm_calls.jsonl: 1"]


def test_each_0_or_1_left_out_beside_other_numbers_is_counted_on_a_line_of_its_own(tmp_path):
    """Amendment 19, 19.4, point 2 (b): a 0 or 1 beside other numbers of a comparison-only
    line may be left out only when it is counted on a line of its own; a line whose every
    number is 0 or 1 is counted by its own line, not again here."""
    lines = _audit_sheet(
        tmp_path,
        [
            _line("z1", "comparison only", {"Comp-A": 1.0, "Comp-B": 0.0}, "fraction"),
            _line("z2", "comparison only", {"Comp-A": 0.0, "Comp-B": 0.6, "Comp-C": 0.4}, "fraction"),
            _line("z3", "comparison only", {"Comp-A": 0.0, "Comp-B": 1.0, "Comp-C": 0.5}, "fraction"),
            _line("t1", "production target", {"Comp-A": 0.0, "Comp-B": 0.7}, "fraction"),
            _line("z4", "comparison only", 7.5, "kW"),
        ],
        "no number",
    )
    assert "comparison-only lines not searched because the number is 0 or 1: 1 (z1)" in lines
    assert "numbers 0 or 1 beside other numbers of a comparison-only line, not searched: 3 (z2, z3)" in lines


def test_each_text_0_or_1_of_a_number_in_another_unit_is_counted_on_a_line_of_its_own(tmp_path):
    """Amendment 19, 19.4, point 2 (b): a thousand kW is also 1 MW, and a thousand kg/h
    1 t/h; such a text 0 or 1 is left out only when it is counted on a line of its own."""
    lines = _audit_sheet(
        tmp_path,
        [
            _line("z1", "comparison only", 1000, "kW"),
            _line("t1", "production target", 1000, "kg/h"),
            _line("z2", "comparison only", 7.5, "kW"),
        ],
        "no number",
    )
    assert "texts 0 or 1 that a number takes in another unit of its family, not searched: 2 (z1, t1)" in lines


def test_the_two_counts_of_left_out_forms_stand_also_when_they_are_0(tmp_path):
    lines = _audit_sheet(tmp_path, [_line("z2", "comparison only", 7.5, "kW")], "no number")
    assert "numbers 0 or 1 beside other numbers of a comparison-only line, not searched: 0" in lines
    assert "texts 0 or 1 that a number takes in another unit of its family, not searched: 0" in lines



# ---------------------------------------------------------------- R12 (a): the drawing reader's answer and the fork's script


PRINTED = {"x_flow": {"text": "3500 kg/h", "at": [10, 20]}, "x_duty": {"text": "Q 1.2 MW", "at": [30, 40]}, "x_P": {"text": "2.5 bar g", "at": [50, 60]}}
"""Made-up printed texts of a drawing, by line id, as a source sheet's drawing.printed holds them."""


def _drawn_sheet(*extra: dict, printed: dict | None = PRINTED) -> dict:
    """A made-up source sheet whose drawing prints a production target and a comparison-only
    value; ``printed=None`` gives a sheet without drawing.printed (cs4's sheets today)."""
    sheet = {"values": [_line("x_flow", "production target", 3500, "kg/h"), _line("x_duty", "comparison only", 1.2, "MW"), *extra]}
    if printed is not None:
        sheet["drawing"] = {"note": "made up", "printed": printed}
    return sheet


def _audit_files(tmp_path: Path, sheet: dict, files: dict[str, str], sheet_files: dict | None = None) -> list[str]:
    """The audit's lines for a made-up sheet and the made-up run files ``files`` (by their
    path in the run folder), in a tree without the handbook's cards (133.3, item 3 (c))."""
    folder = tmp_path / "run"
    for rel, text in files.items():
        path = folder / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    lines = run_case.prompt_audit(sheet, folder, sheet_files or {}, root=_tree_without_cards(tmp_path))
    assert NO_CARD_BLOCKS in lines
    return lines


def _reader(answer: str, prompt: str = "list every value printed on the made-up drawing") -> str:
    return json.dumps(helpers.harness_record("reader", "r1", prompt, answer))


def _block(lines: list[str], heading: str) -> list[str]:
    """The hit lines under a heading of the audit (up to the next line that is not a hit)."""
    start = next(i for i, line in enumerate(lines) if line.startswith(heading))
    found = []
    for line in lines[start + 1:]:
        if not line.startswith("  "):
            break
        found.append(line)
    return sorted(found)


PROMPTS = "hits in a prompt: "
APART = "hits in the drawing reader's answer or the fork's script, reported apart: "


def test_hits_in_the_readers_answer_and_the_forks_script_are_reported_apart_and_marked_when_the_drawing_prints_them(tmp_path):
    lines = _audit_files(tmp_path, _drawn_sheet(), {
        "agents/reader_r1.json": _reader('{"values": [{"place": "S9", "value": 3500, "unit": "kg/h"}, {"place": "E9", "text": "Q 1.2 MW"}]}'),
        "fork/outputs/build.py": "s9.MassFlow.SetValue(3.5, 't/h')\ne9.Duty.SetValue(1200, 'kW')\n",
    })
    assert f"{PROMPTS}0" in lines and f"{APART}4" in lines
    assert _block(lines, APART) == [
        "  x_duty: agents/reader_r1.json, answer: 1 (printed on the drawing)",
        "  x_duty: fork/outputs/build.py: 1 (printed on the drawing)",
        "  x_flow: agents/reader_r1.json, answer: 1 (printed on the drawing)",
        "  x_flow: fork/outputs/build.py: 1 (printed on the drawing)",
    ]
    assert "hits not also a value of the sheet and not printed on the drawing: 0" in lines
    assert _result(lines) == "result: no hit that is not printed on the drawing"


def test_a_value_that_the_drawing_prints_counts_in_a_prompt_also_in_the_readers_own_prompt(tmp_path):
    lines = _audit_files(tmp_path, _drawn_sheet(), {
        "agents/builder_b1.json": json.dumps(helpers.harness_record("builder", "b1", "the product leaves at 3500 kg/h", "{}")),
        "agents/reader_r1.json": _reader("{}", prompt="list every value printed on it; the duty is 1.2 MW"),
    })
    assert _block(lines, PROMPTS) == ["  x_duty: agents/reader_r1.json, prompts: 1", "  x_flow: agents/builder_b1.json: 1"]
    assert f"{APART}0" in lines
    assert _result(lines) == "result: HITS, listed above"


def test_a_value_in_the_readers_answer_or_the_forks_script_that_the_drawing_does_not_print_counts(tmp_path):
    lines = _audit_files(tmp_path, _drawn_sheet(_line("z9", "comparison only", 41, "kW"), _line("x_reflux", "comparison only", 8.43, "t/h"), printed={**PRINTED, "x_reflux": {"text": "8.4 t/h"}}), {
        "agents/reader_r1.json": _reader('{"values": [{"place": "H9", "value": 41, "unit": "kW"}]}'),
        "fork/outputs/build.py": "reflux.SetValue(8.43, 't/h')  # more digits than the drawing prints\n",
    })
    assert _block(lines, APART) == ["  x_reflux: fork/outputs/build.py: 1", "  z9: agents/reader_r1.json, answer: 1"]
    assert "hits not also a value of the sheet and not printed on the drawing: 2" in lines
    assert _result(lines) == "result: HITS, listed above"


def test_the_readers_answer_quoted_back_in_a_later_try_is_part_of_its_answer(tmp_path):
    base = "list every value printed on the made-up drawing"
    first = "values: 3500 kg/h and Q 1.2 MW"
    feedback = ("\n\n--- Your previous answer (try 1 of 3) was not accepted. ---\nThe checks in code found these problems:\n- not JSON\n"
                f"Your previous answer was:\n{first}\nAnswer again with one JSON object that follows the schema and fixes every problem above.")
    record = helpers.harness_record("reader", "r1", base, first)
    record["transcript"]["tries"][0].update({"outcome": "rejected", "problems": ["not JSON: values: 3500 kg/h"]})
    record["transcript"]["tries"].append({"try": 2, "user_prompt": base + feedback, "answer_text": '{"values": []}', "outcome": "accepted", "problems": []})
    lines = _audit_files(tmp_path, _drawn_sheet(), {"agents/reader_r1.json": json.dumps(record)})
    assert f"{PROMPTS}0" in lines
    assert _block(lines, APART) == ["  x_duty: agents/reader_r1.json, answer: 2 (printed on the drawing)", "  x_flow: agents/reader_r1.json, answer: 3 (printed on the drawing)"]
    assert _result(lines) == "result: no hit that is not printed on the drawing"


def test_a_later_prompt_of_the_reader_that_does_not_begin_with_the_first_is_a_prompt(tmp_path):
    record = helpers.harness_record("reader", "r1", "list every value printed on the made-up drawing", "{}")
    record["transcript"]["tries"].append({"try": 2, "user_prompt": "another made-up prompt: the product leaves at 3500 kg/h", "answer_text": "{}", "outcome": "accepted", "problems": []})
    lines = _audit_files(tmp_path, _drawn_sheet(), {"agents/reader_r1.json": json.dumps(record)})
    assert _block(lines, PROMPTS) == ["  x_flow: agents/reader_r1.json, prompts: 1"]
    assert f"{APART}0" in lines
    assert _result(lines) == "result: HITS, listed above"


def test_the_problems_of_the_readers_tries_in_llm_calls_jsonl_are_part_of_its_answer(tmp_path):
    """The harness logs each try's problems also in agents/llm_calls.jsonl; those of the
    reader's tries are about its answer, those of another agent's tries count."""
    tries = [
        {"call_id": "r1", "agent": "reader", "try": 1, "outcome": "rejected", "validation_errors": ["$.values[0].quantity: '3500 kg/h' is not one of ['flow']"]},
        {"call_id": "b1", "agent": "builder", "try": 1, "outcome": "rejected", "validation_errors": ["p9: the value 3500 does not equal answer 'a1'"]},
    ]
    lines = _audit_files(tmp_path, _drawn_sheet(), {"agents/llm_calls.jsonl": "".join(json.dumps(one) + "\n" for one in tries)})
    assert _block(lines, PROMPTS) == ["  x_flow: agents/llm_calls.jsonl: 1"]
    assert _block(lines, APART) == ["  x_flow: agents/llm_calls.jsonl, the reader's problems: 1 (printed on the drawing)"]
    assert _result(lines) == "result: HITS, listed above"


CAUSES = "hits in the errors' causes, which are no prompt, listed apart and not counted: "
VECTOR = "hits in the vector cache, which is no prompt, listed apart and not counted: "


def test_the_cause_of_an_error_in_llm_calls_jsonl_is_read_apart_from_the_prompts(tmp_path):
    """Amendment 146, 146.4, item 4, and amendment 150, 150.4, item 1: the key error_cause of a
    try's line in agents/llm_calls.jsonl (the class and the shortened text of an error's cause,
    as the harness writes it on a try that ended llm_error, or null) never reaches the model, so
    it is read apart from the prompts, for every agent, the reader too: a hit there is listed
    under a heading of its own, marked "in an error's cause", and never counts (150.4, item 1
    (a)). Every other string of the line stays a prompt, also an entry of validation_errors that
    holds a number on the A3 llm_error line, which the next try's feedback carries (148.2, item
    6; 150.4, item 1 (b)): a change that took the whole error line out of the prompts fails here.
    error_cause null adds nothing. The lines of all hits and of the hits not marked rest on the
    hits in a prompt, inside a card block and reported apart, as P-S1's table reads them."""
    tries = [
        {"call_id": "c1", "agent": "A3", "try": 1, "outcome": "llm_error", "error_class": "APIConnectionError",
         "validation_errors": ["made-up error of the service, code 77"],
         "error_cause": {"class": "ConnectError", "text": "made-up refusal at port 41"}},
        {"call_id": "c1", "agent": "A3", "try": 2, "outcome": "llm_error", "wait_before_s": 120.0, "error_class": "APIConnectionError", "error_cause": None},
        {"call_id": "r1", "agent": "reader", "try": 1, "outcome": "llm_error", "error_class": "APIConnectionError",
         "error_cause": {"class": "ReadTimeout", "text": "a made-up wait of 3500 ms"}},
        {"call_id": "b1", "agent": "builder", "try": 1, "outcome": "rejected", "validation_errors": ["p9: the value 3500 does not equal answer 'a1'"]},
    ]
    sheet = _drawn_sheet(_line("z9", "comparison only", 41, "kW"), _line("z8", "comparison only", 77, "kW"))
    lines = _audit_files(tmp_path, sheet, {"agents/llm_calls.jsonl": "".join(json.dumps(one) + "\n" for one in tries)})
    assert _block(lines, PROMPTS) == ["  x_flow: agents/llm_calls.jsonl: 1", "  z8: agents/llm_calls.jsonl: 1"]
    assert f"{APART}0" in lines
    assert _block(lines, CAUSES) == [
        "  x_flow: agents/llm_calls.jsonl, the errors' causes: 1 (in an error's cause)",
        "  z9: agents/llm_calls.jsonl, the errors' causes: 1 (in an error's cause)",
    ]
    assert f"{VECTOR}0" in lines
    assert "hits: 2" in lines
    assert "hits not also a value of the sheet and not printed on the drawing: 2" in lines
    assert _result(lines) == "result: HITS, listed above"


def test_a_hit_that_lies_only_in_an_errors_cause_does_not_count(tmp_path):
    """Amendment 150, 150.4, item 1 (a): a hit that lies only in an error's cause does not count
    toward the result: marked "in an error's cause" under its heading, it leaves "result: no hit
    that is not ..."."""
    try_line = {"call_id": "c1", "agent": "A3", "try": 1, "outcome": "llm_error", "error_class": "APIConnectionError",
                "error_cause": {"class": "ConnectError", "text": "made-up refusal at port 41"}}
    lines = _audit_files(tmp_path, _drawn_sheet(_line("z9", "comparison only", 41, "kW")), {"agents/llm_calls.jsonl": json.dumps(try_line) + "\n"})
    assert _block(lines, CAUSES) == ["  z9: agents/llm_calls.jsonl, the errors' causes: 1 (in an error's cause)"]
    assert f"{PROMPTS}0" in lines and f"{APART}0" in lines and "hits: 0" in lines
    assert "hits not also a value of the sheet and not printed on the drawing: 0" in lines
    assert _result(lines) == "result: no hit that is not in an error's cause"


def test_the_vector_cache_is_read_apart_and_its_hits_do_not_count(tmp_path):
    """Amendment 151, 151.1: agents/handbook_vectors.json, the run's vector cache, holds no prompt
    (the card file's SHA-256, the embedding model's name, the label of the text form; its queries
    stand as keys): its strings are read apart from the prompts, a hit there is marked "in the
    vector cache" under a heading of its own, and none counts. Its keys are not read, nor a
    string that is only a hash, nor its numbers."""
    cache = {"cards_sha256": "ab" * 32, "model": "made-up-embedding-77", "text_form": "made-up form 41",
             "vectors": {"a made-up query of 3500 kg/h": [0.25, 1.2]}}
    sheet = _drawn_sheet(_line("z9", "comparison only", 41, "kW"), _line("z8", "comparison only", 77, "kW"))
    lines = _audit_files(tmp_path, sheet, {"agents/handbook_vectors.json": json.dumps(cache)})
    assert _block(lines, VECTOR) == [
        "  z8: agents/handbook_vectors.json, the vector cache: 1 (in the vector cache)",
        "  z9: agents/handbook_vectors.json, the vector cache: 1 (in the vector cache)",
    ]
    assert f"{PROMPTS}0" in lines and f"{CAUSES}0" in lines and "hits: 0" in lines
    assert _result(lines) == "result: no hit that is not in the vector cache"


def test_the_audit_names_the_errors_causes_among_the_parts_read_apart(tmp_path):
    """The preamble says how the errors' causes and the vector cache are read (amendment 146,
    146.4, item 4; amendment 150, 150.4, item 1 (a); amendment 151, 151.1), and both headings
    stand also with no hit."""
    lines = _audit_files(tmp_path, _drawn_sheet(), {"agents/llm_calls.jsonl": json.dumps({"call_id": "c1", "agent": "A3", "try": 1}) + "\n"})
    said = [line for line in lines if line.startswith("Amendment 146, 146.4, item 4, and amendment 150, 150.4, item 1 (a): ")]
    text = " ".join(lines)
    assert said and "error_cause" in text and "Amendment 151, 151.1: " in text and "agents/handbook_vectors.json" in text
    assert f"{APART}0" in lines and f"{CAUSES}0" in lines and f"{VECTOR}0" in lines


def test_a_number_that_the_drawing_prints_for_another_line_marks_the_hit_too(tmp_path):
    lines = _audit_files(tmp_path, _drawn_sheet(_line("z5", "comparison only", 2.5, "kW")), {"agents/reader_r1.json": _reader('{"values": [{"place": "V9", "text": "2.5 bar g"}]}')})
    assert _block(lines, APART) == ["  z5: agents/reader_r1.json, answer: 1 (printed on the drawing)"]
    assert _result(lines) == "result: no hit that is not printed on the drawing"


def test_a_sheet_without_drawing_printed_marks_no_hit_and_still_reports_them_apart(tmp_path):
    lines = _audit_files(tmp_path, _drawn_sheet(printed=None), {
        "agents/reader_r1.json": _reader('{"values": [{"place": "S9", "value": 3500, "unit": "kg/h"}]}'),
        "fork/outputs/build.py": "s9.MassFlow.SetValue(3500, 'kg/h')\n",
    })
    assert _block(lines, APART) == ["  x_flow: agents/reader_r1.json, answer: 1", "  x_flow: fork/outputs/build.py: 1"]
    assert _result(lines) == "result: HITS, listed above"


def test_both_marks_name_the_result_when_no_hit_counts(tmp_path):
    lines = _audit_files(tmp_path, _drawn_sheet(_line("s1", "specification", 47, "C"), _line("z1", "comparison only", 47, "kW")), {
        "agents/builder_b1.json": json.dumps(helpers.harness_record("builder", "b1", "the feed enters at 47 C", "{}")),
        "fork/outputs/build.py": "s9.MassFlow.SetValue(3500, 'kg/h')\n",
    })
    assert _block(lines, PROMPTS) == ["  z1: agents/builder_b1.json: 1 (also a value of the sheet)"]
    assert _result(lines) == "result: no hit that is not also a value of the sheet or printed on the drawing"


def test_a_provenance_text_that_the_drawing_prints_is_marked_in_the_readers_answer_and_counts_in_a_prompt(tmp_path):
    notes = tmp_path / "made_up_reactions.json"
    notes.write_text(json.dumps({"reactions": [{"provenance": "made-up tray note"}]}), encoding="utf-8")
    lines = _audit_files(tmp_path, _drawn_sheet(printed={**PRINTED, "x_note": {"text": "see made-up tray note"}}), {
        "agents/reader_r1.json": _reader('{"values": [{"place": "T9", "text": "see made-up tray note"}]}'),
        "agents/builder_b1.json": json.dumps(helpers.harness_record("builder", "b1", "as the made-up tray note says", "{}")),
    }, {"reactions.json": notes})
    assert _block(lines, PROMPTS) == ["  reactions.json:reactions[0].provenance: agents/builder_b1.json: 1"]
    assert _block(lines, APART) == ["  reactions.json:reactions[0].provenance: agents/reader_r1.json, answer: 1 (printed on the drawing)"]
    assert _result(lines) == "result: HITS, listed above"


def test_level_json_holds_the_result_line_of_prompt_audit_txt(tmp_path, monkeypatch):
    planted = Setup(tmp_path / "planted", {"fork": {"write": {"fork/outputs/hysys_combined_latest.py": "stream.MassFlow.SetValue(2718, 'kg/h')\n"}}})
    assert planted.main() == 0
    assert planted.json("level.json")["prompt_audit_result"] == _result(planted.text("prompt_audit.txt").splitlines()) == "result: HITS, listed above"
    clean = Setup(tmp_path / "clean")
    assert clean.main() == 0
    assert clean.json("level.json")["prompt_audit_result"] == "result: no hit"

    def broken(*args, **kwargs):
        raise RuntimeError("a made-up failure of the prompt audit")

    monkeypatch.setattr(run_case, "prompt_audit", broken)
    failed = Setup(tmp_path / "failed")
    assert failed.main() == 0
    assert not (failed.run / "prompt_audit.txt").exists()
    assert failed.json("level.json")["prompt_audit_result"] is None


# ---------------------------------------------------------------- the census, the markers, the records


def test_the_census_ends_only_a_process_new_in_its_second_census(tmp_path):
    setup = Setup(tmp_path)
    setup.table.start_hysys(555, started=42)  # runs before the chain: no HYSYS stage starts
    assert setup.main() == run_case.EXIT["hysys_start"]
    assert setup.json("stop_record_public.json")["error_class"] == "hysys_running"
    assert [c["child"] for c in setup.children()] == ["checks", "loader_ask", "loader", "audit"]
    assert setup.table.killed == []


def test_a_hysys_left_by_its_own_stage_is_ended_by_its_id(tmp_path):
    setup = Setup(tmp_path)
    setup.hooks.after_child = lambda child: setup.table.start_hysys(777, started=4242) if child == "accept" else None
    assert setup.main() == 0
    assert setup.table.killed == [777]
    ended = [entry for entry in setup.log() if entry["event"] == "ended"]
    assert [(e["stage"], e["pid"], e["started"]) for e in ended] == [("accept", 777, 4242)]
    censuses = {(c["when"], c["stage"]) for c in setup.log() if c["event"] == "census"}
    assert censuses == {(when, stage) for when in ("before", "after") for stage in ("fork", "d0", "loop", "accept")}


def test_the_second_census_comes_before_the_reviewer(tmp_path):
    setup = Setup(tmp_path)
    setup.hooks.after_child = lambda child: setup.table.start_hysys(999, started=4242) if child == "reviewer" else None
    assert setup.main() == 0
    assert setup.table.killed == []  # a process new during the reviewer is not the checker's
    events = [(e["event"], e.get("when"), e.get("stage")) for e in setup.log()]
    assert events.index(("census", "after", "accept")) < events.index(("stage_deadline", None, "reviewer"))


def test_a_new_hysys_without_a_start_time_is_never_ended(tmp_path):
    setup = Setup(tmp_path)
    setup.hooks.after_child = lambda child: setup.table.start_hysys(888, started=None) if child == "d0" else None
    assert setup.main() == run_case.EXIT["hysys_left"]
    assert setup.table.killed == []
    assert setup.json("stop_record_public.json")["error_class"] == "hysys_left"


def test_a_census_that_fails_before_a_stage_starts_nothing(tmp_path):
    setup = Setup(tmp_path)
    setup.table.listing_fails = True
    assert setup.main() == run_case.EXIT["hysys_start"]
    assert setup.json("stop_record_public.json")["error_class"] == "census_failed"
    assert [c["child"] for c in setup.children()] == ["checks", "loader_ask", "loader", "audit"]


def test_a_census_that_fails_after_a_stage_ends_nothing(tmp_path):
    setup = Setup(tmp_path)

    def after(child):
        if child == "d0":
            setup.table.start_hysys(777, started=4242)
            setup.table.listing_fails = True

    setup.hooks.after_child = after
    assert setup.main() == run_case.EXIT["hysys_left"]
    assert setup.table.killed == []
    assert any(e["event"] == "census_after_failed" and e["stage"] == "d0" for e in setup.log())
    assert setup.json("stop_record_public.json")["error_class"] == "hysys_left"


def test_a_kill_that_fails_is_exit_6(tmp_path):
    setup = Setup(tmp_path)
    setup.table.kill_fails = True
    setup.hooks.after_child = lambda child: setup.table.start_hysys(777, started=4242) if child == "loop" else None
    assert setup.main() == run_case.EXIT["hysys_left"]
    assert setup.table.killed == []
    assert [(e["stage"], e["pid"]) for e in setup.log() if e["event"] == "not_ended"] == [("loop", 777)]


def test_a_new_hysys_beside_another_streams_marker_is_not_ended(tmp_path):
    setup = Setup(tmp_path)

    def after(child):
        if child == "d0":
            setup.table.start_hysys(777, started=4242)
            setup.marker_dir.mkdir(parents=True, exist_ok=True)
            (setup.marker_dir / "HYSYS_IN_USE_other.md").write_text("in use", encoding="utf-8")

    setup.hooks.after_child = after
    assert setup.main() == run_case.EXIT["hysys_left"]
    assert setup.table.killed == []
    entry = next(e for e in setup.log() if e["event"] == "not_ended")
    assert entry["stage"] == "d0" and entry["pids"] == [777] and "HYSYS_IN_USE_other.md" in entry["reason"]


def test_its_own_marker_does_not_keep_its_own_hysys_alive(tmp_path):
    setup = Setup(tmp_path)

    def after(child):
        if child == "d0":  # the stage left its own marker behind
            setup.table.start_hysys(777, started=4242)
            setup.marker_dir.mkdir(parents=True, exist_ok=True)
            setup.marker.write_text("in use", encoding="utf-8")

    setup.hooks.after_child = after
    assert setup.main() == run_case.EXIT["hysys_start"]  # the next HYSYS stage sees the marker
    assert setup.table.killed == [777]
    assert setup.json("stop_record_public.json") == {"stage": "loop", "error_class": "marker_present", "code_file": "tools/sprint/run_case.py", "line": None}


def _ended_at_its_deadline(tmp_path, *, hysys: bool = True, other_marker: bool = False) -> Setup:
    """A loop stage that wrote its marker (and started HYSYS) before the chain ended it at
    its deadline: the child itself can no longer remove the marker."""
    setup = Setup(tmp_path, {"loop": {"sleep_s": 60}}, stage_caps_s={"loop": 1.0})

    def after(child):
        if child == "loop":
            setup.marker_dir.mkdir(parents=True, exist_ok=True)
            setup.marker.write_text("in use", encoding="utf-8")
            if hysys:
                setup.table.start_hysys(777, started=4242)
            if other_marker:
                (setup.marker_dir / "HYSYS_IN_USE_other.md").write_text("in use", encoding="utf-8")

    setup.hooks.after_child = after
    return setup


def test_the_marker_of_a_child_ended_at_its_deadline_is_removed_when_no_hysys_is_left(tmp_path):
    setup = _ended_at_its_deadline(tmp_path)
    assert setup.main() == run_case.EXIT["stopped"]
    assert setup.table.killed == [777]
    assert not setup.marker.exists()
    removed = [e for e in setup.log() if e["event"] == "marker_removed"]
    assert [(e["stage"], Path(e["marker"]).name) for e in removed] == [("loop", "HYSYS_IN_USE_C-R.md")]
    assert setup.json("stop_record_public.json")["error_class"] == "deadline"
    assert [line["stage"] for line in setup.status()][-1] == "audit"


def test_the_marker_of_a_child_ended_at_its_deadline_stays_when_a_hysys_is_left(tmp_path):
    setup = _ended_at_its_deadline(tmp_path)
    setup.table.kill_fails = True
    assert setup.main() == run_case.EXIT["hysys_left"]
    assert setup.marker.exists()
    kept = [e for e in setup.log() if e["event"] == "marker_kept"]
    assert [e["stage"] for e in kept] == ["loop"] and "HYSYS" in kept[0]["reason"]
    assert not any(e["event"] == "marker_removed" for e in setup.log())


def test_the_marker_of_a_child_ended_at_its_deadline_stays_beside_another_streams_marker(tmp_path):
    setup = _ended_at_its_deadline(tmp_path, hysys=False, other_marker=True)
    assert setup.main() == run_case.EXIT["stopped"]
    assert setup.marker.exists()
    kept = [e for e in setup.log() if e["event"] == "marker_kept"]
    assert [e["stage"] for e in kept] == ["loop"] and "HYSYS_IN_USE_other.md" in kept[0]["reason"]


def test_the_marker_stays_while_the_child_ended_at_its_deadline_has_not_exited(tmp_path, monkeypatch):
    setup = _ended_at_its_deadline(tmp_path, hysys=False)
    real = run_case.run_child

    def not_exited(name, command, **kwargs):
        result = real(name, command, **kwargs)
        if name == "loop":
            result.exit_code = None  # no exit code within 60 s of the kill
        return result

    monkeypatch.setattr(run_case, "run_child", not_exited)
    assert setup.main() == run_case.EXIT["stopped"]
    assert setup.marker.exists()
    kept = [e for e in setup.log() if e["event"] == "marker_kept"]
    assert [e["stage"] for e in kept] == ["loop"] and "not exited" in kept[0]["reason"]


@pytest.mark.parametrize("code", [2, 3])
def test_a_stage_that_refused_before_hysys_ends_nothing(tmp_path, code):
    setup = Setup(tmp_path, {"d0": {"exit": code}})
    setup.hooks.after_child = lambda child: setup.table.start_hysys(777, started=4242) if child == "d0" else None
    assert setup.main() == run_case.EXIT["hysys_left"]
    assert setup.table.killed == []
    entry = next(e for e in setup.log() if e["event"] == "not_ended")
    assert entry["pids"] == [777] and f"exit {code}" in entry["reason"]
    assert setup.json("stop_record_public.json")["stage"] == "d0"


def test_a_marker_present_starts_no_hysys_stage(tmp_path):
    setup = Setup(tmp_path)
    setup.marker_dir.mkdir(parents=True)
    (setup.marker_dir / "HYSYS_IN_USE_other.md").write_text("in use", encoding="utf-8")
    assert setup.main() == run_case.EXIT["hysys_start"]
    assert setup.json("stop_record_public.json")["error_class"] == "marker_present"
    assert [c["child"] for c in setup.children()] == ["checks", "loader_ask", "loader", "audit"]


# ---------------------------------------------------------------- amendment 81, 81.2: the marker folders, one Ctrl+C


def _sibling_marker(setup: Setup, name: str = "HYSYS_IN_USE_other.md", folder: str = "notes_Y") -> Path:
    """A marker in a folder beside the chain's marker folder; a ``notes_*`` folder is one
    that the search child's light gate also reads (run_search.LightGate.foreign_markers)."""
    path = setup.marker_dir.parent / folder / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("in use", encoding="utf-8")
    return path


def test_a_marker_in_a_sibling_notes_folder_starts_no_hysys_stage(tmp_path):
    """81.2, item 2: the chain's check before a HYSYS stage reads the folders of the search
    child's light gate: the marker's folder and its ``notes_*`` siblings."""
    setup = Setup(tmp_path)
    _sibling_marker(setup)
    assert setup.main() == run_case.EXIT["hysys_start"]
    assert setup.json("stop_record_public.json")["error_class"] == "marker_present"
    assert "notes_Y/HYSYS_IN_USE_other.md" in setup.json("stop_record.json")["note"]
    assert [c["child"] for c in setup.children()] == ["checks", "loader_ask", "loader", "audit"]


def test_a_folder_beside_the_marker_folder_that_is_not_a_notes_folder_is_not_read(tmp_path):
    """The light gate reads no other folder, and neither does the chain."""
    setup = Setup(tmp_path)
    _sibling_marker(setup, folder="archive")
    assert setup.main() == 0


@pytest.mark.parametrize("name", ["HYSYS_IN_USE_other.md", "HYSYS_IN_USE_C-R.md"])
def test_a_new_hysys_beside_a_marker_in_a_sibling_notes_folder_is_not_ended(tmp_path, name):
    """81.2, item 2: the second census does not end a new AspenHysys.exe while a marker lies
    in a ``notes_*`` sibling; a marker with the chain's own name in another folder is
    another stream's (the chain's own marker is one path)."""
    setup = Setup(tmp_path)

    def after(child):
        if child == "d0":
            setup.table.start_hysys(777, started=4242)
            _sibling_marker(setup, name)

    setup.hooks.after_child = after
    assert setup.main() == run_case.EXIT["hysys_left"]
    assert setup.table.killed == []
    entry = next(e for e in setup.log() if e["event"] == "not_ended")
    assert entry["stage"] == "d0" and entry["pids"] == [777] and f"notes_Y/{name}" in entry["reason"]


def test_the_marker_of_a_child_ended_at_its_deadline_stays_beside_a_marker_in_a_sibling_notes_folder(tmp_path):
    setup = _ended_at_its_deadline(tmp_path, hysys=False)
    inner = setup.hooks.after_child

    def after(child):
        inner(child)
        if child == "loop":
            _sibling_marker(setup)

    setup.hooks.after_child = after
    assert setup.main() == run_case.EXIT["stopped"]
    assert setup.marker.exists()
    kept = [e for e in setup.log() if e["event"] == "marker_kept"]
    assert [e["stage"] for e in kept] == ["loop"] and "notes_Y/HYSYS_IN_USE_other.md" in kept[0]["reason"]


def test_the_search_stage_meets_a_marker_in_a_sibling_notes_folder_before_its_child(tmp_path):
    """The review's point (b): the search child's gate refuses such a marker with its exit
    5, which the chain does not count as a refusal before HYSYS; the chain's own check now
    refuses first, and no search child starts."""
    setup = _attempt(tmp_path)
    _sibling_marker(setup)
    assert _search_only(setup) == run_case.EXIT["hysys_start"]
    assert setup.json("stop_record_public.json") == {"stage": "search", "error_class": "marker_present", "code_file": "tools/sprint/run_case.py", "line": None}
    assert "search" not in [c["child"] for c in setup.children()]


def _one_ctrl_c(monkeypatch, child: str, *, after_wait: bool = False) -> list[int]:
    """One Ctrl+C while the chain waits for the stand-in ``child``: that wait raises
    KeyboardInterrupt once. By default it raises at once, while the child still runs (as on
    POSIX, where the signal breaks the wait); with ``after_wait`` it raises once the child
    has exited, with the child's own exit code, as on Windows, where the wait is not broken
    and Python raises the interrupt when it returns. Returns the process ids of the
    children it hit."""
    real = subprocess.Popen.wait
    hit: list[int] = []

    def wait(self, timeout=None):
        if not hit and isinstance(self.args, list) and self.args[2:4] == ["child", child]:
            hit.append(self.pid)
            if after_wait:
                real(self, timeout)
            raise KeyboardInterrupt
        return real(self, timeout)

    monkeypatch.setattr(subprocess.Popen, "wait", wait)
    return hit


def _last_line(capsys) -> dict:
    return json.loads(capsys.readouterr().out.strip().splitlines()[-1])


def test_one_ctrl_c_in_a_hysys_stage_ends_its_child_and_its_new_hysys_records_the_stop_and_raises_again(tmp_path, monkeypatch, capsys):
    """81.2, item 1: around the child the chain catches the interrupt, ends the child's tree
    and the stage's new HYSYS as at a deadline (its marker too), writes the stage's line and
    a stop record of class interrupted, runs the audit and its records, prints a last line,
    and raises the interrupt again."""
    setup = Setup(tmp_path, {"loop": {"sleep_s": 30}})

    def after(child):
        if child == "loop":  # the stage wrote its marker and started HYSYS before the Ctrl+C
            setup.marker_dir.mkdir(parents=True, exist_ok=True)
            setup.marker.write_text("in use", encoding="utf-8")
            setup.table.start_hysys(777, started=4242)

    setup.hooks.after_child = after
    hit = _one_ctrl_c(monkeypatch, "loop")
    start = time.monotonic()
    with pytest.raises(KeyboardInterrupt) as caught:
        setup.main()
    assert time.monotonic() - start < 25  # the stand-in's 30 s were cut: its tree was ended
    assert type(caught.value) is KeyboardInterrupt  # exactly: the process ends as an interrupted one
    assert len(hit) == 1
    assert setup.table.killed == [777]
    assert not setup.marker.exists()
    assert any(e["event"] == "marker_removed" and e["stage"] == "loop" for e in setup.log())
    lines = setup.status()
    assert [line["stage"] for line in lines] == ["checks", "fork", "basis", "d0", "loop", "audit"]
    assert lines[-2]["interrupted"] is True and lines[-2]["exit_code"] != 0
    assert setup.json("stop_record_public.json") == {"stage": "loop", "error_class": "interrupted", "code_file": "tools/sprint/run_case.py", "line": None}
    record = setup.json("stop_record.json")
    assert record["killed_tree"] is not None and "Ctrl+C" in record["note"] and "new --run-folder" in record["note"]
    assert (setup.run / "level.json").is_file() and (setup.run / run_case.USE_FILE).is_file()
    end = [e for e in setup.log() if e["event"] == "end"]
    assert len(end) == 1 and end[0]["exit"] is None and end[0]["interrupted"] == "loop"
    captured = capsys.readouterr()
    last = json.loads(captured.out.strip().splitlines()[-1])
    assert last["exit"] is None and last["interrupted"] == "loop" and last["run_folder"] == str(setup.run)
    assert "new --run-folder" in last["note"] and "exit_before" not in last and "hysys_left" not in last
    assert "Ctrl+C: the chain ends what still runs of its child loop" in captured.err and "do not close this window" in captured.err


def test_one_ctrl_c_whose_second_census_leaves_a_hysys_says_so_in_the_last_line(tmp_path, monkeypatch, capsys):
    setup = Setup(tmp_path, {"d0": {"sleep_s": 30}})
    setup.table.kill_fails = True
    setup.hooks.after_child = lambda child: setup.table.start_hysys(777, started=4242) if child == "d0" else None
    _one_ctrl_c(monkeypatch, "d0")
    with pytest.raises(KeyboardInterrupt):
        setup.main()
    assert setup.table.killed == []
    assert [(e["stage"], e["pid"]) for e in setup.log() if e["event"] == "not_ended"] == [("d0", 777)]
    assert "may be left" in setup.json("stop_record.json")["note"]
    last = _last_line(capsys)
    assert last["interrupted"] == "d0" and last["hysys_left"] is True and "check Task Manager" in last["note"]


def test_one_ctrl_c_in_a_search_only_command_says_that_the_attempts_search_is_spent(tmp_path, monkeypatch, capsys):
    """81.2, item 1, the reader's addition: an interrupted search is spent, its folder
    refuses every retry (96.6, item 2: an interrupt is no stop before the child); where the
    process still runs, the stop record and a last line say so. The search's new HYSYS is
    ended as at a deadline."""
    setup = _attempt(tmp_path, {"search": {"sleep_s": 30}})
    setup.hooks.after_child = lambda child: setup.table.start_hysys(777, started=4242) if child == "search" else None
    hit = _one_ctrl_c(monkeypatch, "search")
    capsys.readouterr()
    with pytest.raises(KeyboardInterrupt):
        _search_only(setup)
    assert len(hit) == 1
    assert setup.table.killed == [777]
    assert setup.json("stop_record_public.json")["stage"] == "search"
    assert setup.json("stop_record_public.json")["error_class"] == "interrupted"
    assert "every --search-only retry" in setup.json("stop_record.json")["note"]
    last = _last_line(capsys)
    assert last["interrupted"] == "search" and "every --search-only retry" in last["note"]
    children = len(setup.children())  # the stand-in Ctrl+C came once; waits go on as before
    assert _search_only(setup) == run_case.EXIT["refused"]
    assert "the run folder already holds a search command" in capsys.readouterr().err
    assert len(setup.children()) == children


def test_one_ctrl_c_outside_a_stages_child_is_a_stop_of_the_chain(tmp_path, monkeypatch, capsys):
    """An interrupt while a child of the checks runs: no stage started, the stop record
    names the chain and the child, the audit runs, and the last line follows."""
    setup = Setup(tmp_path)
    _one_ctrl_c(monkeypatch, "loader")
    with pytest.raises(KeyboardInterrupt):
        setup.main()
    # the loader's stand-in may be ended before it writes its own line: only the chain's are read
    children = [c["child"] for c in setup.children()]
    assert children[:2] == ["checks", "loader_ask"] and children[-1] == "audit" and "fork" not in children
    assert setup.json("stop_record_public.json") == {"stage": "chain", "error_class": "interrupted", "code_file": "tools/sprint/run_case.py", "line": None}
    assert "loader" in setup.json("stop_record.json")["note"]
    assert _last_line(capsys)["interrupted"] == "chain"
    assert (setup.run / "level.json").is_file()


def test_one_ctrl_c_in_the_audit_still_writes_the_records_and_the_last_line(tmp_path, monkeypatch, capsys):
    setup = Setup(tmp_path)
    _one_ctrl_c(monkeypatch, "audit")
    with pytest.raises(KeyboardInterrupt):
        setup.main()
    assert [line["stage"] for line in setup.status()] == DEVELOPMENT[:-1]
    assert any(e["event"] == "audit_interrupted" for e in setup.log())
    assert (setup.run / "level.json").is_file() and (setup.run / run_case.USE_FILE).is_file()
    assert not (setup.run / "stop_record.json").exists()  # as after an audit that does not end with 0
    last = _last_line(capsys)
    assert last["interrupted"] == "audit" and last["exit_before"] == run_case.EXIT["done"]
    assert "--search-only line may still follow" in last["note"]


@pytest.mark.parametrize("code", [2, 3])
def test_one_ctrl_c_that_reaches_the_chain_after_a_refusal_before_hysys_ends_nothing(tmp_path, monkeypatch, capsys, code):
    """As on Windows, the interrupt reaches the chain only after its child has exited. A
    child that refused before starting HYSYS keeps its own exit code, so a new
    AspenHysys.exe (here one opened by hand) is not its own and is not ended."""
    setup = Setup(tmp_path, {"d0": {"exit": code}})
    setup.hooks.after_child = lambda child: setup.table.start_hysys(777, started=4242) if child == "d0" else None
    hit = _one_ctrl_c(monkeypatch, "d0", after_wait=True)
    with pytest.raises(KeyboardInterrupt):
        setup.main()
    assert len(hit) == 1
    assert setup.table.killed == []
    entry = next(e for e in setup.log() if e["event"] == "not_ended")
    assert entry["pids"] == [777] and f"exit {code}" in entry["reason"]
    line = next(line for line in setup.status() if line["stage"] == "d0")
    assert line["exit_code"] == code and line["interrupted"] is True
    assert setup.json("stop_record_public.json")["error_class"] == "interrupted"
    assert "may be left" in setup.json("stop_record.json")["note"]
    last = _last_line(capsys)
    assert last["interrupted"] == "d0" and last["hysys_left"] is True and "check Task Manager" in last["note"]


def test_one_ctrl_c_that_reaches_the_chain_after_its_child_ended_on_its_own_ends_nothing(tmp_path, monkeypatch, capsys):
    """As on Windows: the child had ended by itself (no HYSYS of it left, no marker) when
    the interrupt reached the chain. Nothing is new in the second census, nothing is ended,
    and the stage's line keeps the child's own exit code."""
    setup = Setup(tmp_path)
    hit = _one_ctrl_c(monkeypatch, "loop", after_wait=True)
    with pytest.raises(KeyboardInterrupt) as caught:
        setup.main()
    assert type(caught.value) is KeyboardInterrupt
    assert len(hit) == 1
    assert setup.table.killed == []
    assert not any(e["event"] in ("not_ended", "marker_removed", "marker_kept") for e in setup.log())
    line = next(line for line in setup.status() if line["stage"] == "loop")
    assert line["exit_code"] == 0 and line["interrupted"] is True
    assert setup.json("stop_record_public.json")["stage"] == "loop"
    last = _last_line(capsys)
    assert last["interrupted"] == "loop" and "hysys_left" not in last and "new --run-folder" in last["note"]


def test_a_further_ctrl_c_while_the_tree_is_ended_is_the_same_request(tmp_path, monkeypatch):
    setup = Setup(tmp_path, {"loop": {"sleep_s": 30}})
    _one_ctrl_c(monkeypatch, "loop")
    real = run_case.end_child_tree
    calls: list[int] = []

    def end(child):
        calls.append(child.pid)
        if len(calls) == 1:
            raise KeyboardInterrupt  # the second Ctrl+C, while the tree is being ended
        return real(child)

    monkeypatch.setattr(run_case, "end_child_tree", end)
    start = time.monotonic()
    with pytest.raises(KeyboardInterrupt):
        setup.main()
    assert time.monotonic() - start < 25
    assert len(calls) == 2
    line = next(line for line in setup.status() if line["stage"] == "loop")
    assert line["interrupted"] is True and line["exit_code"] is not None
    assert setup.json("stop_record.json")["killed_tree"] is not None


def test_one_ctrl_c_in_a_hysys_stages_second_census_counts_as_a_failed_census(tmp_path, monkeypatch, capsys):
    """The Ctrl+C came while the census after the stage ran (its listing shares the
    console): nothing is ended, the stage's line and its stop record are written, and the
    last line says that a HYSYS may be left."""
    setup = Setup(tmp_path)
    setup.hooks.after_child = lambda child: setup.table.start_hysys(777, started=4242) if child == "d0" else None
    real = run_case.Chain.census

    def census(self, when, stage):
        if (when, stage) == ("after", "d0"):
            raise KeyboardInterrupt
        return real(self, when, stage)

    monkeypatch.setattr(run_case.Chain, "census", census)
    with pytest.raises(KeyboardInterrupt):
        setup.main()
    assert setup.table.killed == []
    assert any(e["event"] == "census_after_interrupted" and e["stage"] == "d0" for e in setup.log())
    lines = setup.status()
    assert [line["stage"] for line in lines] == ["checks", "fork", "basis", "d0", "audit"]
    assert lines[-2]["interrupted"] is True and lines[-2]["exit_code"] == 0
    assert setup.json("stop_record_public.json")["stage"] == "d0"
    assert setup.json("stop_record_public.json")["error_class"] == "interrupted"
    record = setup.json("stop_record.json")  # the re-review's point 1: no tree was ended
    assert "may be left" in record["note"] and "second census, after its child had exited on its own (exit 0)" in record["note"]
    assert "ended what still ran of its tree" not in record["note"] and record["killed_tree"] is None
    last = _last_line(capsys)
    assert last["interrupted"] == "d0" and last["hysys_left"] is True and "check Task Manager" in last["note"]


def test_one_ctrl_c_in_the_reviewer_writes_accepts_line_and_a_stop_record_of_accept(tmp_path, monkeypatch, capsys):
    setup = Setup(tmp_path)
    hit = _one_ctrl_c(monkeypatch, "reviewer")
    with pytest.raises(KeyboardInterrupt):
        setup.main()
    assert len(hit) == 1
    lines = setup.status()
    assert [line["stage"] for line in lines] == ["checks", "fork", "basis", "d0", "loop", "accept", "audit"]
    accept = lines[-2]
    assert accept["exit_code"] == 0 and accept["reviewer_interrupted"] is True and "interrupted" not in accept
    assert setup.json("stop_record_public.json") == {"stage": "accept", "error_class": "interrupted", "code_file": "tools/sprint/run_case.py", "line": None}
    record = setup.json("stop_record.json")
    assert "the reviewer" in record["note"] and record["killed_tree"] is not None
    whats = [entry["what"] for entry in setup.json(run_case.USE_FILE)]
    assert whats[whats.index("accept") + 1] == "reviewer"  # right after accept's, as without an interrupt (point 3)
    last = _last_line(capsys)
    assert last["interrupted"] == "accept" and "new --run-folder" in last["note"]


def test_one_ctrl_c_in_the_audit_after_a_stop_keeps_its_exit_and_its_warning_in_the_last_line(tmp_path, monkeypatch, capsys):
    setup = Setup(tmp_path, {"d0": {"exit": 3}})
    setup.hooks.after_child = lambda child: setup.table.start_hysys(777, started=4242) if child == "d0" else None
    _one_ctrl_c(monkeypatch, "audit")
    with pytest.raises(KeyboardInterrupt):
        setup.main()
    assert setup.table.killed == []
    assert setup.json("stop_record_public.json")["stage"] == "d0"  # d0's stop stands; the audit's interrupt writes none
    last = _last_line(capsys)
    assert last["interrupted"] == "audit" and last["exit_before"] == run_case.EXIT["hysys_left"]
    assert last["hysys_left"] is True and "check Task Manager" in last["note"] and "A stop record stands" in last["note"]


def test_one_ctrl_c_in_the_records_still_ends_with_the_last_line(tmp_path, monkeypatch, capsys):
    setup = Setup(tmp_path)

    def interrupted(*args, **kwargs):
        raise KeyboardInterrupt

    monkeypatch.setattr(run_case, "level_record", interrupted)
    with pytest.raises(KeyboardInterrupt):
        setup.main()
    assert any(e["event"] == "level_failed" and e["error"] == "KeyboardInterrupt" for e in setup.log())
    assert (setup.run / run_case.USE_FILE).is_file()  # the records after it still follow
    end = [e for e in setup.log() if e["event"] == "end"]
    assert len(end) == 1 and end[0]["exit"] is None and end[0]["interrupted"] == "records"
    last = _last_line(capsys)
    assert last["interrupted"] == "records" and last["exit_before"] == run_case.EXIT["done"]


def test_one_ctrl_c_in_a_hysys_stage_outside_the_wait_ends_nothing_and_keeps_the_stages_deadline(tmp_path, monkeypatch, capsys):
    """The re-review's points 1 and 2: an interrupt in the stage but outside the chain's wait
    for its child has no result. Nothing is ended as the stage's own (here a HYSYS opened by
    hand), the stage's line keeps the stage's deadline, and the stop record says where the
    interrupt came."""
    setup = Setup(tmp_path)
    real = run_case.Chain.child

    def child(self, name, *args, **kwargs):
        if name == "d0":
            setup.table.start_hysys(777, started=4242)
            raise KeyboardInterrupt
        return real(self, name, *args, **kwargs)

    monkeypatch.setattr(run_case.Chain, "child", child)
    with pytest.raises(KeyboardInterrupt):
        setup.main()
    assert setup.table.killed == []
    assert any(e["event"] == "not_ended" and "never started" in e["reason"] for e in setup.log())
    line = next(line for line in setup.status() if line["stage"] == "d0")
    assert line["interrupted"] is True and line["exit_code"] is None and line["deadline_s"] > 0
    assert setup.json("stop_record_public.json")["stage"] == "d0"
    note = setup.json("stop_record.json")["note"]
    assert "outside the chain's wait" in note and "may be left" in note
    last = _last_line(capsys)
    assert last["interrupted"] == "d0" and last["hysys_left"] is True


@pytest.mark.parametrize("record", ["stop_record", "marker", "status"])
def test_a_further_ctrl_c_in_a_stages_records_leaves_the_stop_the_stages(tmp_path, monkeypatch, capsys, record):
    """The re-review's point 5: the stage is named first and its stop record written first.
    A further Ctrl+C in one of the stage's records is logged and the next record follows;
    one that stopped the stop record leaves it to note_interrupt, as the stage's, never as
    the chain's."""
    setup = Setup(tmp_path, {"loop": {"sleep_s": 30}})

    def after(child):
        if child == "loop":
            setup.marker_dir.mkdir(parents=True, exist_ok=True)
            setup.marker.write_text("in use", encoding="utf-8")
            setup.table.start_hysys(777, started=4242)

    setup.hooks.after_child = after
    _one_ctrl_c(monkeypatch, "loop")
    method = {"stop_record": "stop", "marker": "marker_after_deadline", "status": "status"}[record]
    real = getattr(run_case.Chain, method)
    fired: list[bool] = []

    def further(self, *args, **kwargs):
        ours = {"stop": lambda: args[2] == "interrupted", "marker_after_deadline": lambda: True, "status": lambda: kwargs.get("interrupted") is True}[method]()
        if ours and not fired:
            fired.append(True)
            raise KeyboardInterrupt
        return real(self, *args, **kwargs)

    monkeypatch.setattr(run_case.Chain, method, further)
    with pytest.raises(KeyboardInterrupt):
        setup.main()
    assert fired
    assert [e["record"] for e in setup.log() if e["event"] == "record_interrupted"] == [record]
    assert setup.json("stop_record_public.json") == {"stage": "loop", "error_class": "interrupted", "code_file": "tools/sprint/run_case.py", "line": None}
    note = setup.json("stop_record.json")["note"]
    assert ("before its stop record was written" in note) == (record == "stop_record")
    assert setup.table.killed == [777]  # the second census ran before the records
    assert setup.marker.exists() == (record == "marker")  # a stopped marker record keeps the marker
    assert any(line["stage"] == "loop" for line in setup.status()) == (record != "status")
    last = _last_line(capsys)
    assert last["interrupted"] == "loop" and "new --run-folder" in last["note"]


@pytest.mark.parametrize("after_wait", [False, True])
def test_a_further_ctrl_c_between_a_stages_end_and_its_records_is_the_same_request(tmp_path, monkeypatch, capsys, after_wait):
    """94.3, item 1: a further Ctrl+C after the stage's wait has ended and before its records
    (here while the chain reads the stage's run ids) is the same request: it is logged, and
    the stage's stop record and line follow as the stage's. The note says that on Windows the
    child may have ended by itself (item 3). Amendment 133, 133.3, item 3 (b) (j_chain_t-3):
    in both forms of the one Ctrl+C (_one_ctrl_c): while the child still runs, as on POSIX,
    so that its tree is ended; and, with ``after_wait``, once the child has ended by itself,
    as on Windows, where the runs of record are: the stage's line then holds the child's own
    exit 0."""
    setup = Setup(tmp_path, {} if after_wait else {"loop": {"sleep_s": 30}})
    hit = _one_ctrl_c(monkeypatch, "loop", after_wait=after_wait)
    real = run_case.Chain.run_ids
    fired: list[bool] = []

    def run_ids(self, stage):
        if hit and stage == "loop" and not fired:
            fired.append(True)
            raise KeyboardInterrupt
        return real(self, stage)

    monkeypatch.setattr(run_case.Chain, "run_ids", run_ids)
    with pytest.raises(KeyboardInterrupt):
        setup.main()
    assert fired
    assert [e["record"] for e in setup.log() if e["event"] == "record_interrupted"] == ["run_id"]
    assert setup.json("stop_record_public.json") == {"stage": "loop", "error_class": "interrupted", "code_file": "tools/sprint/run_case.py", "line": None}
    assert "may have ended by itself" in setup.json("stop_record.json")["note"]
    line = next(line for line in setup.status() if line["stage"] == "loop")
    assert line["interrupted"] is True and (line["exit_code"] == 0) is after_wait  # its own exit 0, or its ended tree's
    assert _last_line(capsys)["interrupted"] == "loop"


def test_a_further_ctrl_c_while_the_chain_writes_its_own_stop_record_is_the_same_request(tmp_path, monkeypatch, capsys):
    """94.3, item 1: one Ctrl+C outside a stage's child (in a child of the checks) and a further
    one while the chain writes its own stop record: logged, the stop record written once
    more, and the audit, the records and the last line still follow."""
    setup = Setup(tmp_path)
    _one_ctrl_c(monkeypatch, "loader")
    real = run_case.Chain.note_interrupt
    fired: list[bool] = []

    def note_interrupt(self, error):
        if not fired:
            fired.append(True)
            raise KeyboardInterrupt
        return real(self, error)

    monkeypatch.setattr(run_case.Chain, "note_interrupt", note_interrupt)
    with pytest.raises(KeyboardInterrupt):
        setup.main()
    assert fired
    assert [e["record"] for e in setup.log() if e["event"] == "record_interrupted"] == ["stop_record"]
    assert setup.json("stop_record_public.json") == {"stage": "chain", "error_class": "interrupted", "code_file": "tools/sprint/run_case.py", "line": None}
    assert any(e["event"] == "interrupted" for e in setup.log())
    assert _last_line(capsys)["interrupted"] == "chain"
    assert (setup.run / "level.json").is_file()


def test_the_public_stop_record_is_written_first(tmp_path, monkeypatch):
    """94.3, item 2: stop_record_public.json comes before stop_record.json, in a stage's stop
    and in the chain's own after one Ctrl+C, so that a Ctrl+C between the two writes leaves
    the public class (tools/paper/results_index.py reads it alone); either file counts as a
    stop record."""
    real = run_case.write_json
    order: list[str] = []

    def write_json(path, data):
        if Path(path).name.startswith("stop_record"):
            order.append(Path(path).name)
        return real(path, data)

    monkeypatch.setattr(run_case, "write_json", write_json)
    stage = Setup(tmp_path / "stage", {"loop": {"exit": 1}})
    assert stage.main() == run_case.EXIT["stopped"]
    assert order == ["stop_record_public.json", "stop_record.json"]
    order.clear()
    chain = Setup(tmp_path / "chain")
    _one_ctrl_c(monkeypatch, "loader")
    with pytest.raises(KeyboardInterrupt):
        chain.main()
    assert order == ["stop_record_public.json", "stop_record.json"]
    (chain.run / "stop_record.json").unlink()
    assert run_case.stop_recorded(chain.run)
    (chain.run / "stop_record_public.json").unlink()
    assert not run_case.stop_recorded(chain.run)
    order.clear()
    error = Setup(tmp_path / "error")

    def after(child):
        if child == "basis":
            raise RuntimeError("a made-up error of the chain")

    error.hooks.after_child = after
    assert error.main() == run_case.EXIT["error"]
    assert order == ["stop_record_public.json", "stop_record.json"]


def test_a_further_ctrl_c_right_after_the_chains_stop_record_still_names_the_chain(tmp_path, monkeypatch, capsys):
    """94.3, item 1 (the review): a further Ctrl+C raised right after the chain's full stop
    record was written, before note_interrupt named the place. The record stands whole, so
    it is not written again; the log line, the notice and the last line name the chain."""
    setup = Setup(tmp_path)
    _one_ctrl_c(monkeypatch, "loader")
    real = run_case.write_json
    fired: list[bool] = []

    def write_json(path, data):
        real(path, data)
        if Path(path).name == "stop_record.json" and not fired:
            fired.append(True)
            raise KeyboardInterrupt

    monkeypatch.setattr(run_case, "write_json", write_json)
    with pytest.raises(KeyboardInterrupt):
        setup.main()
    assert fired
    assert [e["record"] for e in setup.log() if e["event"] == "record_interrupted"] == ["stop_record"]
    assert setup.json("stop_record.json")["stage"] == "chain"
    assert [e["at"] for e in setup.log() if e["event"] == "interrupted"] == ["chain"]
    captured = capsys.readouterr()
    assert "interrupted at chain:" in captured.err
    assert json.loads(captured.out.strip().splitlines()[-1])["interrupted"] == "chain"


def test_a_further_ctrl_c_that_cuts_the_chains_stop_record_has_it_written_again(tmp_path, monkeypatch, capsys):
    """94.3, item 1 (the review): a further Ctrl+C in the write of stop_record.json leaves it
    cut. The second try writes it whole, because it asks whether the file parses, not only
    whether it exists."""
    setup = Setup(tmp_path)
    _one_ctrl_c(monkeypatch, "loader")
    real = run_case.write_json
    fired: list[bool] = []

    def write_json(path, data):
        if Path(path).name == "stop_record.json" and not fired:
            fired.append(True)
            Path(path).write_text('{"stage": "ch', encoding="utf-8")
            raise KeyboardInterrupt
        return real(path, data)

    monkeypatch.setattr(run_case, "write_json", write_json)
    with pytest.raises(KeyboardInterrupt):
        setup.main()
    assert fired
    record = setup.json("stop_record.json")
    assert record["stage"] == "chain" and record["error_class"] == "interrupted"
    assert setup.json("stop_record_public.json")["stage"] == "chain"
    assert _last_line(capsys)["interrupted"] == "chain"


def test_a_further_ctrl_c_in_the_chains_log_line_is_the_same_request(tmp_path, monkeypatch, capsys):
    """94.3, item 1 (the review): a further Ctrl+C while the chain logs its interrupt: it is
    logged as record_interrupted, and the notice and the last line still follow."""
    setup = Setup(tmp_path)
    _one_ctrl_c(monkeypatch, "loader")
    real = run_case.Chain.log
    fired: list[bool] = []

    def log(self, event, *args, **kwargs):
        if event == "interrupted" and not fired:
            fired.append(True)
            raise KeyboardInterrupt
        return real(self, event, *args, **kwargs)

    monkeypatch.setattr(run_case.Chain, "log", log)
    with pytest.raises(KeyboardInterrupt):
        setup.main()
    assert fired
    assert [e["record"] for e in setup.log() if e["event"] == "record_interrupted"] == ["log"]
    captured = capsys.readouterr()
    assert "interrupted at chain:" in captured.err
    assert json.loads(captured.out.strip().splitlines()[-1])["interrupted"] == "chain"


@pytest.mark.parametrize("after_wait", [False, True])
def test_a_further_ctrl_c_in_a_stages_note_leaves_the_short_note(tmp_path, monkeypatch, after_wait):
    """94.3, item 1: a further Ctrl+C while the stage's stop record reads the folder for its
    note: logged as record_interrupted ("note"), and a short note says that the attempt is
    spent. Amendment 133, 133.3, item 3 (b) (j_chain_t-3): in both forms of the one Ctrl+C,
    as in the test of a further Ctrl+C between a stage's end and its records; the note keeps
    the words of the Windows form (94.3, item 3), and with ``after_wait`` the stage's line
    holds the child's own exit 0."""
    setup = Setup(tmp_path, {} if after_wait else {"loop": {"sleep_s": 30}})
    hit = _one_ctrl_c(monkeypatch, "loop", after_wait=after_wait)
    real = run_case.Chain.folder_note
    fired: list[bool] = []

    def folder_note(self, *args, **kwargs):
        if hit and not fired:
            fired.append(True)
            raise KeyboardInterrupt
        return real(self, *args, **kwargs)

    monkeypatch.setattr(run_case.Chain, "folder_note", folder_note)
    with pytest.raises(KeyboardInterrupt):
        setup.main()
    assert fired
    assert [e["record"] for e in setup.log() if e["event"] == "record_interrupted"] == ["note"]
    record = setup.json("stop_record.json")
    assert record["stage"] == "loop"
    assert "A stop record stands: this attempt is spent, and a new attempt needs a new --run-folder." in record["note"]
    assert "may have ended by itself" in record["note"]
    line = next(line for line in setup.status() if line["stage"] == "loop")
    assert line["interrupted"] is True and (line["exit_code"] == 0) is after_wait  # its own exit 0, or its ended tree's


@pytest.mark.parametrize("where", ["note", "line"])
def test_the_last_line_keeps_a_hysys_left_through_a_further_ctrl_c(tmp_path, monkeypatch, capsys, where):
    """94.3, item 1 (the review): a further Ctrl+C while the last line is made, in the
    folder's note ("note") or anywhere in it ("line"), keeps what needs no file: the place,
    that a HYSYS may be left, and the words to check Task Manager."""
    setup = Setup(tmp_path)
    setup.hooks.after_child = lambda child: setup.table.start_hysys(777, started=4242) if child == "d0" else None
    real_census = run_case.Chain.census

    def census(self, when, stage):
        if (when, stage) == ("after", "d0"):
            raise KeyboardInterrupt
        return real_census(self, when, stage)

    monkeypatch.setattr(run_case.Chain, "census", census)
    real_line, real_note = run_case.Chain.interrupt_line, run_case.Chain.folder_note
    state = {"in_line": False, "fired": False}

    def interrupt_line(self, code):
        if where == "line" and not state["fired"]:
            state["fired"] = True
            raise KeyboardInterrupt
        state["in_line"] = True
        return real_line(self, code)

    def folder_note(self, *args, **kwargs):
        if where == "note" and state["in_line"] and not state["fired"]:
            state["fired"] = True
            raise KeyboardInterrupt
        return real_note(self, *args, **kwargs)

    monkeypatch.setattr(run_case.Chain, "interrupt_line", interrupt_line)
    monkeypatch.setattr(run_case.Chain, "folder_note", folder_note)
    with pytest.raises(KeyboardInterrupt):
        setup.main()
    assert state["fired"]
    last = _last_line(capsys)
    assert last["interrupted"] == "d0" and last["hysys_left"] is True
    assert last["note"].startswith("An AspenHysys.exe may be left: check Task Manager.")
    if where == "note":
        assert "this attempt is spent" in last["note"]
        assert [e["record"] for e in setup.log() if e["event"] == "record_interrupted"] == ["last_line_note"]


def test_a_further_ctrl_c_while_an_interrupted_childs_output_is_read_keeps_its_result(tmp_path, monkeypatch):
    """94.3, item 1 (the review): a further Ctrl+C after the interrupted child's tree was
    ended, while the chain reads the child's output: the same request. The child's result
    is kept, without the output's tails, so the second census takes the child as started,
    and the stage's line and stop record hold its exit code and what was ended."""
    setup = Setup(tmp_path, {"loop": {"sleep_s": 30}})
    hit = _one_ctrl_c(monkeypatch, "loop")
    real = run_case._tail
    fired: list[bool] = []

    def tail(path, *args, **kwargs):
        if hit and not fired and Path(path).name.startswith("stage_loop."):
            fired.append(True)
            raise KeyboardInterrupt
        return real(path, *args, **kwargs)

    monkeypatch.setattr(run_case, "_tail", tail)
    with pytest.raises(KeyboardInterrupt):
        setup.main()
    assert fired
    line = next(line for line in setup.status() if line["stage"] == "loop")
    assert line["interrupted"] is True and line["exit_code"] is not None
    record = setup.json("stop_record.json")
    assert record["stage"] == "loop" and record["killed_tree"] is not None
    assert "while the chain waited for the stage's child; the chain ended what still ran of its tree" in record["note"]


def test_when_the_further_ctrl_c_run_out_the_childs_own_exit_code_is_still_read(monkeypatch, capsys):
    """The re-review's point 4: after INTERRUPT_REPEATS further presses the ending stops, and
    the exit code is read from the child itself, so that a refusal before HYSYS still counts."""
    calls: list[int] = []

    def end(child):
        calls.append(1)
        raise KeyboardInterrupt

    class Exited:  # a child that has exited but was not reaped yet
        returncode = None

        def poll(self):
            self.returncode = 3
            return 3

    monkeypatch.setattr(run_case, "end_child_tree", end)
    assert run_case._end_interrupted(Exited(), "d0") == (None, 3)
    assert len(calls) == 1 + run_case.INTERRUPT_REPEATS
    assert capsys.readouterr().err.count("Ctrl+C: the chain ends what still runs of its child d0") == 1


def test_a_test_run_with_a_hash_mismatch_never_starts_a_stage(tmp_path):
    setup = Setup(tmp_path)
    setup.hooks.freeze_md = helpers.write_freeze_md(tmp_path / "FREEZE_made_up.md", {"Test case madeup": ["0" * 64]})
    assert setup.main(kind="test") == run_case.EXIT["checks"]
    text = setup.text("freeze_check.txt")
    assert "NOT FOUND" in text and "result: FAILED" in text
    assert [c["child"] for c in setup.children()] == ["checks", "loader_ask", "loader", "audit"]


def test_a_tests_drawing_and_workbook_must_be_in_the_section_of_its_case(tmp_path):
    setup = Setup(tmp_path)
    sections = helpers.freeze_sections_of(setup.case)
    image, workbook = sections.pop("Test case madeup")
    sections.update({"Test case madeup": [workbook], "Test case another": [image]})
    setup.hooks.freeze_md = helpers.write_freeze_md(tmp_path / "FREEZE_made_up.md", sections)
    assert setup.main(kind="test") == run_case.EXIT["checks"]
    text = setup.text("freeze_check.txt")
    assert re.search(r"^image: sha256 [0-9a-f]{64}: NOT FOUND in the section of the case$", text, re.MULTILINE)
    assert re.search(r"^workbook: sha256 [0-9a-f]{64}: found in the section of the case$", text, re.MULTILINE)
    assert re.search(r"^answers: sha256 [0-9a-f]{64}: found above 'Development cases'$", text, re.MULTILINE)
    # a heading that holds the label only inside a longer label does not name the case
    longer = Setup(tmp_path / "longer")
    longer.hooks.freeze_md = helpers.write_freeze_md(tmp_path / "FREEZE_longer.md", helpers.freeze_sections_of(longer.case, label="madeup2"))
    assert longer.main(kind="test") == run_case.EXIT["checks"]
    assert "0 sections above 'Development cases' name the case" in longer.text("freeze_check.txt")


def test_a_development_run_with_a_changed_drawing_never_starts_a_stage(tmp_path):
    setup = Setup(tmp_path)
    setup.case["image"].write_bytes(b"\x89PNG another drawing")
    assert setup.main() == run_case.EXIT["checks"]
    assert [c["child"] for c in setup.children()] == ["checks", "loader_ask", "loader", "audit"]


def test_a_development_case_needs_its_drawing_record(tmp_path):
    setup = Setup(tmp_path)
    (setup.case["source"].parent / "drawing.json").unlink()
    assert setup.main() == run_case.EXIT["checks"]
    assert "drawing.json beside the source sheet: missing or not readable: FAILED" in setup.text("freeze_check.txt")
    # a drawing record of another source sheet
    other = Setup(tmp_path / "other")
    edit_json(other.case["source"].parent / "drawing.json", lambda d: d["source_sheet"].update(sha256="0" * 64))
    assert other.main() == run_case.EXIT["checks"]
    assert re.search(r"^source sheet: sha256 [0-9a-f]{64}: NOT EQUAL to drawing.json, source_sheet$", other.text("freeze_check.txt"), re.MULTILINE)


def test_the_public_stop_record_holds_no_number(tmp_path):
    setup = Setup(tmp_path, {"loop": {"exit": 2, "stderr": "refused: the made-up feed of 4321 kg/h at 47 C"}})
    assert setup.main() == run_case.EXIT["stopped"]
    public = setup.json("stop_record_public.json")
    assert set(public) == {"stage", "error_class", "code_file", "line"}
    assert all(isinstance(value, str) for value in public.values() if value is not None)
    assert not re.search(r"\d", public["stage"] + public["error_class"])
    assert re.fullmatch(r"[A-Za-z0-9_./-]+", public["code_file"])
    assert public["line"] is None or re.fullmatch(r"\d+", public["line"])
    text = setup.text("stop_record_public.json")
    assert "4321" not in text and "47" not in text


def test_refusals_before_any_stage(tmp_path, capsys):
    setup = Setup(tmp_path)
    assert run_case.main(setup.argv("--fake"), hooks=None) == run_case.EXIT["refused"]
    bad_marker = setup.argv()
    bad_marker[bad_marker.index("--marker") + 1] = str(setup.marker_dir / "marker.md")
    assert run_case.main(bad_marker, hooks=setup.hooks) == run_case.EXIT["refused"]
    bad_reactions = tmp_path / "bad_reactions.json"
    bad_reactions.write_text(json.dumps({"format": "something else"}), encoding="utf-8")
    assert setup.main("--reactions", str(bad_reactions)) == run_case.EXIT["refused"]
    not_json = tmp_path / "not_json.json"
    not_json.write_text("not JSON", encoding="utf-8")
    argv = setup.argv()
    argv[argv.index("--answers") + 1] = str(not_json)
    assert run_case.main(argv, hooks=setup.hooks) == run_case.EXIT["refused"]
    err = capsys.readouterr().err
    for reason in ("refused: --fake runs only under the stand-in tests", "refused: --marker is not named",
                   "refused: --reactions is not an s2s-reactions-1 file", "is not a readable JSON file"):
        assert reason in err, reason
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
                 "--marker", "--deadline-min", "--agents", "--live-llm", "--cards", "--fork-from", "--remark", "--account", "--free-rounds",
                 "--drawing-to-builder", "--web", "--web-block-case", "--stop-after", "--search-only", "--solve-budget", "--morris-r",
                 "--backbone-evals", "--seed", "--variables", "--fake"):
        assert flag in text, flag
    for name in ("run_case_command.json", "freeze_check.txt", "answer_check.txt", "status.jsonl", "run_case_log.jsonl",
                 "stop_record.json", "stop_record_public.json", "prompt_audit.txt", "level.json", "run_case_command_search.json"):
        assert name in text, name
    assert "named_stop:<code>" in text  # R27
    assert "printed on the drawing" in text and "prompt_audit_result" in text  # R12 (a)
    assert "The least --deadline-min of a development command" in text  # amendment 22, 22.4, item 13
    assert "S2S_LLM_TIMEOUT" in text and "pin_entry_for" in text  # amendment 22, 22.4, item 16
    assert "--block-list" in text and "web_block_general.txt" in text and '"web_block"' in text  # amendment 22, 22.6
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


# ---------------------------------------------------------------- the search of a test as its own command


STAND_IN_STATUS = ""
"""The git status (git status --porcelain) that the commands after an attempt read: a retry
compares its own with the stopped command's record (amendment 117, 117.6, item 2 (b)), which
must not rest on a checkout that another process may change meanwhile."""


def _attempt(tmp_path, stages=None, **kwargs) -> Setup:
    """A finished base-case attempt of a made-up test (--stop-after dry_run); the commands
    after it read STAND_IN_STATUS as git status, the rest of git as it is."""
    setup = Setup(tmp_path, stages, **kwargs)
    setup.test_kind()
    assert setup.main("--stop-after", "dry_run", kind="test") == 0
    real = run_case.git
    setup.hooks.git = lambda args: STAND_IN_STATUS if list(args)[:1] == ["status"] else real(args)
    return setup


def _search_only(setup: Setup, *extra: str, deadline_min: str = "1800") -> int:
    """A test's --search-only line, at --deadline-min 1800 unless ``deadline_min`` gives
    another (amendment 117, 117.6, item 2 (c): a test's search line takes 1800 alone; 181.2, item 11)."""
    argv = setup.argv("--search-only", *extra, kind="test")
    argv[argv.index("--deadline-min") + 1] = deadline_min
    return run_case.main(argv, hooks=setup.hooks)


def _tree_bytes(root: Path) -> dict[str, bytes]:
    """Every file under ``root``, by its relative path, with its bytes."""
    return {str(path.relative_to(root)): path.read_bytes() for path in sorted(root.rglob("*")) if path.is_file()}


def test_a_search_only_run_goes_on_from_a_finished_base_case_attempt(tmp_path):
    setup = _attempt(tmp_path)
    attempt_record = (setup.run / "run_case_command.json").read_bytes()
    attempt_audit = (setup.run / "audit" / "no_cs4_audit.json").read_bytes()
    assert _search_only(setup) == 0
    assert [line["stage"] for line in setup.status()] == [*TEST_KIND[:-2], "audit", "search", "audit"]
    children = [c["child"] for c in setup.children()]
    assert children.count("search") == 1 and children.count("checks") == 1 and children.count("fork") == 1
    assert (setup.run / "run_case_command.json").read_bytes() == attempt_record
    record = setup.json("run_case_command_search.json")
    assert record["search_only"] is True and record["stages"] == ["search", "audit"]
    assert (setup.run / "audit" / "attempt_no_cs4_audit.json").read_bytes() == attempt_audit
    assert (setup.run / "audit" / "no_cs4_audit.json").is_file()
    assert (setup.run / "attempt_prompt_audit.txt").is_file() and (setup.run / "prompt_audit.txt").is_file()
    assert setup.json("attempt_level.json")["level"] == "L2"
    assert setup.json("level.json")["evidence"]["run_ids"]["search"] is not None


def test_a_search_only_run_gets_all_of_its_deadline_but_the_audit(tmp_path):
    """A development attempt's search line, which takes any deadline (a test's takes 1800
    alone: amendment 117, 117.6, item 2 (c); 181.2, item 11): at 1900, above the stage's cap of
    1785 and the reserve, its search gets more than 1884, so the cap does not cut it (179.8,
    item 8 (2); 184.1, item 6 (5))."""
    setup = Setup(tmp_path)
    assert setup.main() == 0
    argv = setup.argv("--search-only")
    argv[argv.index("--deadline-min") + 1] = "1900"
    assert run_case.main(argv, hooks=setup.hooks) == 0
    search = setup.argv_of("search")
    assert float(search[search.index("--deadline-min") + 1]) > 1884  # not cut to the stage's 1785


def test_a_tests_search_line_at_1800_gives_its_search_the_stages_1785(tmp_path):
    """Amendment 100, 100.2, item 2 (Haochen's word on the set of 98.5, item 1), with the numbers
    of amendment 181, 181.2, item 11: the search stage's cap is 1785 and a test's search line
    takes --deadline-min 1800, so that its search gets the cap's 1785 after the audit's reserve
    of 15, and the audit its own 15."""
    assert run_case.STAGE_CAP_MIN["search"] == 1785.0 and run_case.RESERVE_MIN == 15.0
    setup = _attempt(tmp_path)
    argv = setup.argv("--search-only", kind="test")
    argv[argv.index("--deadline-min") + 1] = "1800"
    assert run_case.main(argv, hooks=setup.hooks) == 0
    search = setup.argv_of("search")
    assert 1784.0 < float(search[search.index("--deadline-min") + 1]) <= 1785.0
    assert [c["child"] for c in setup.children()][-2:] == ["search", "audit"]  # the audit after the search


@pytest.mark.parametrize("search_only", [False, True])
def test_every_search_carries_the_limit_of_one_evaluation_beside_the_plateau_pair(tmp_path, search_only):
    """Amendment 100, 100.2, item 2 (98.5, item 2): 120 s for one evaluation, in place of the
    placeholder 60 s, is a fixed flag of the profile: on a development search (a rehearsal)
    and on a test's search alike, after the plateau pair and before the profile's flags."""
    if search_only:
        setup = _attempt(tmp_path)
        assert _search_only(setup, "--solve-budget", "7") == 0
    else:
        setup = Setup(tmp_path)
        assert setup.main("--stop-after", "search", "--solve-budget", "7") == 0
        search = setup.argv_of("search")
        assert search[search.index("--deadline-min") + 1] == "1785"  # a rehearsal's search: the stage's cap
    s = setup.argv_of("search")
    assert [s[i + 1] for i, flag in enumerate(s) if flag == "--optimizer"] == ["stopping.hv_window=1000", "eval_timeout_s=120"]
    assert max(i for i, flag in enumerate(s) if flag == "--optimizer") < s.index("--solve-budget")
    assert s[s.index("--solve-budget") + 1] == "7"
    assert run_case.SEARCH_FIXED == ("--optimizer", "stopping.hv_window=1000", "--optimizer", "eval_timeout_s=120")


# ---------------------------------------------------------------- amendment 130, 130.3, item 2: A4's caps on a test's search line

A4_CAP_FLAGS = ("--a4-max-calls", "--a4-wall-cap-s")


def _a4_caps(line: list[str]) -> list[str]:
    """The flags of A4's caps in a child's line, each with its value, in their order."""
    return [item for i, flag in enumerate(line) if flag in A4_CAP_FLAGS for item in line[i : i + 2]]


def test_a_tests_search_line_carries_a4s_caps(tmp_path):
    """Amendment 130, 130.3, item 2: the search of every held-out test takes A4's caps, 30
    calls and 1000 s of A4's time per run. The chain's line of the search child carries
    them once, after the fixed flags, beside --agents on and --live-llm (A4's observer,
    which the launcher needs for them); no other child's line carries them."""
    assert run_case.TEST_A4_CAPS == ("--a4-max-calls", "30", "--a4-wall-cap-s", "1000")
    setup = Setup(tmp_path)
    setup.test_kind()
    assert setup.main(kind="test") == 0
    s = setup.argv_of("search")
    assert _a4_caps(s) == list(run_case.TEST_A4_CAPS)
    assert s.index("--a4-max-calls") > max(i for i, flag in enumerate(s) if flag == "--optimizer")
    assert s[s.index("--agents") + 1] == "on" and "--live-llm" in s
    others = {c["child"] for c in setup.children()} - {"search"}
    assert others and not any(_a4_caps(setup.argv_of(child)) for child in others)


RESTART_FLAGS = ("--restart-limit", "--restart-wait-step-s")


def _restart_flags(line: list[str]) -> list[str]:
    """The restart flags in a child's line, each with its value, in their order."""
    return [item for i, flag in enumerate(line) if flag in RESTART_FLAGS for item in line[i : i + 2]]


def test_a_tests_search_line_carries_the_restart_pair(tmp_path):
    """Amendment 180, 180.5, item 4 (180.3, items 3 and 4): the chain's line of a test's search
    child carries the restart limit and the wait step of SEARCH_RESTART once, after the fixed
    flags and A4's caps; no other child's line carries them; a development line's search
    child carries neither and runs at the session's defaults."""
    assert run_case.SEARCH_RESTART == ("--restart-limit", "42", "--restart-wait-step-s", "30")
    assert (run_case.SEARCH_RESTART_LIMIT, run_case.SEARCH_RESTART_WAIT_STEP_S) == (42, 30.0)
    setup = Setup(tmp_path)
    setup.test_kind()
    assert setup.main(kind="test") == 0
    s = setup.argv_of("search")
    assert _restart_flags(s) == list(run_case.SEARCH_RESTART)
    assert s.index("--restart-limit") > s.index("--a4-wall-cap-s") > max(i for i, flag in enumerate(s) if flag == "--optimizer")
    others = {c["child"] for c in setup.children()} - {"search"}
    assert others and not any(_restart_flags(setup.argv_of(child)) for child in others)
    assert run_case.search_restart(run_case.parse(setup.argv(kind="test"))) == (42, 30.0)
    assert run_case.search_restart(run_case.parse(setup.argv())) is None
    development = run_case.child_command(run_case.parse(setup.argv()), "search", 10.0, tmp_path / "d")
    assert not _restart_flags(development)


def test_a_tests_search_only_line_and_its_stop_record_carry_the_a4_caps(tmp_path):
    """130.3, item 2: a test's --search-only command gives its search child the caps too,
    before the profile's flags, and a search that stops keeps that line in its stop record."""
    setup = _attempt(tmp_path, {"search": {"exit": 9}})
    assert _search_only(setup, "--solve-budget", "7") == run_case.EXIT["stopped"]
    s = setup.argv_of("search")
    assert _a4_caps(s) == list(run_case.TEST_A4_CAPS)
    assert s.index("--a4-wall-cap-s") < s.index("--solve-budget")
    assert _a4_caps(setup.json("stop_record.json")["command"]) == list(run_case.TEST_A4_CAPS)
    assert _restart_flags(s) == list(run_case.SEARCH_RESTART)  # 180.5, item 4
    assert _restart_flags(setup.json("stop_record.json")["command"]) == list(run_case.SEARCH_RESTART)


def test_a_retry_of_a_tests_stopped_search_carries_the_a4_caps(tmp_path):
    """130.3, item 2, with 117.6, item 2 (b): the caps come from --kind test, not from a flag
    of the chain's own line, so a retry of a test's search that stopped before its child
    started has the stopped command's line and gives its child the same caps."""
    setup = _attempt(tmp_path)
    other = setup.marker_dir / "HYSYS_IN_USE_other.md"
    setup.marker_dir.mkdir(parents=True, exist_ok=True)
    other.write_text("in use", encoding="utf-8")
    assert _search_only(setup) == run_case.EXIT["hysys_start"]  # stopped before its child
    assert "search" not in {c["child"] for c in setup.children()}
    other.unlink()
    assert _search_only(setup) == 0
    assert (setup.run / "search_stopped_1" / run_case.SEARCH_RECORD).is_file()  # a retry
    assert _a4_caps(setup.argv_of("search")) == list(run_case.TEST_A4_CAPS)
    assert _restart_flags(setup.argv_of("search")) == list(run_case.SEARCH_RESTART)  # 180.5, item 4


@pytest.mark.parametrize("how", ["agents off", "agents on", "search only"])
def test_no_development_search_line_carries_the_a4_caps(tmp_path, how):
    """130.3, item 2: on any case but a test A4 keeps its own cap (6 calls per run): the
    search line of a development case carries neither flag, in a rehearsal (--stop-after
    search) with its agents off (no A4 observer: the launcher would refuse the caps) or on,
    and on a --search-only command after a development attempt; nor does it carry the restart
    pair (180.5, item 4; 184.1, item 8 (a))."""
    setup = Setup(tmp_path)
    if how == "search only":
        assert setup.main() == 0
        real = run_case.git
        setup.hooks.git = lambda args: STAND_IN_STATUS if list(args)[:1] == ["status"] else real(args)
        assert setup.main("--search-only") == 0
    else:
        assert setup.main("--stop-after", "search", agents=(how == "agents on")) == 0
    s = setup.argv_of("search")
    assert _a4_caps(s) == [] and s[s.index("--agents") + 1] == ("on" if how == "agents on" else "off")
    assert not _restart_flags(s)


@pytest.mark.parametrize("flags", [("--stop-after", "dry_run"), ("--stop-after", "search")])
def test_search_only_takes_no_stop_after(tmp_path, capsys, flags):
    setup = _attempt(tmp_path)
    capsys.readouterr()
    assert _search_only(setup, *flags) == run_case.EXIT["refused"]
    assert "refused: --search-only takes no --stop-after" in capsys.readouterr().err


def test_search_only_refuses_a_folder_without_a_base_case_attempt(tmp_path, capsys):
    setup = Setup(tmp_path)
    setup.test_kind()
    setup.run.mkdir(parents=True)
    assert _search_only(setup) == run_case.EXIT["refused"]
    assert "refused: --search-only: the run folder holds no base-case attempt (no run_case_command.json)" in capsys.readouterr().err
    assert setup.children() == []


def test_search_only_refuses_an_input_that_differs_from_the_attempt(tmp_path, capsys):
    setup = _attempt(tmp_path)
    setup.case["workbook"].write_bytes(setup.case["workbook"].read_bytes() + b"\0")
    capsys.readouterr()
    assert _search_only(setup) == run_case.EXIT["refused"]
    assert "refused: --search-only: the files that the flags name differ from the attempt's" in capsys.readouterr().err
    assert [c["child"] for c in setup.children()].count("search") == 0


def test_search_only_refuses_an_attempt_that_stopped(tmp_path, capsys):
    setup = Setup(tmp_path, {"loop": {"exit": 12}})
    setup.test_kind()
    assert setup.main("--stop-after", "dry_run", kind="test") != 0
    capsys.readouterr()
    assert _search_only(setup) == run_case.EXIT["refused"]
    assert "refused: --search-only: the attempt did not end stage dry_run with exit 0" in capsys.readouterr().err


def test_search_only_refuses_a_folder_that_holds_a_search(tmp_path, capsys):
    setup = _attempt(tmp_path)
    assert _search_only(setup) == 0
    capsys.readouterr()
    assert _search_only(setup) == run_case.EXIT["refused"]
    assert "refused: --search-only: the run folder already holds a search command" in capsys.readouterr().err


def test_search_only_refuses_another_commit(tmp_path, capsys):
    setup = _attempt(tmp_path)
    real = run_case.git
    setup.hooks.git = lambda args: "0" * 40 if list(args)[:1] == ["rev-parse"] else real(args)
    capsys.readouterr()
    assert _search_only(setup) == run_case.EXIT["refused"]
    assert "refused: --search-only: the attempt ran at another commit" in capsys.readouterr().err


@pytest.mark.parametrize(("search_exit", "error_class"), [(2, "inputs_refused"), (6, "wall_deadline")])
def test_a_search_only_command_whose_search_stopped_leaves_the_folder_unsearchable(tmp_path, capsys, search_exit, error_class):
    """F4 and E3 (amendment 70, 70.6, item 3): a --search-only command whose search child
    stops (exit 2, the launcher refused its inputs; exit 6, its wall deadline, which the
    launcher itself could resume) ends with exit 4 and a stop record. A second --search-only
    on the same folder is refused before any child: the search's child had started, so it
    is no retry of 96.6, item 2; the last line says that the search is spent."""
    setup = _attempt(tmp_path, {"search": {"exit": search_exit}})
    capsys.readouterr()
    assert _search_only(setup) == run_case.EXIT["stopped"]
    assert "every --search-only retry of it is refused" in _last_line(capsys)["note"]
    assert setup.json("stop_record_public.json")["error_class"] == error_class
    assert [line["child_started"] for line in setup.status() if line["stage"] == "search"] == [True]
    assert (setup.run / run_case.SEARCH_RECORD).is_file()
    children = len(setup.children())
    assert _search_only(setup) == run_case.EXIT["refused"]
    err = capsys.readouterr().err
    assert "refused: --search-only: the run folder already holds a search command" in err
    assert f"(stage search, class {error_class}) is no stop of the search before its child" in err
    assert len(setup.children()) == children


# ---------------------------------------------------------------- amendment 96, 96.6, item 2: the retry


def _stop_before_the_search_child(setup: Setup, how: str) -> int:
    """One --search-only command of the attempt in ``setup`` whose search stops before its
    child process starts: ``marker`` (a marker in the marker's folder), ``census`` (an
    AspenHysys.exe runs), ``census_failed`` (the process table cannot be listed), ``pin``
    (the harness's pin cannot be read, so the child is not started), ``left`` (as ``pin``,
    while an AspenHysys.exe that is not the stage's own starts, so the second census leaves
    it: exit 6), ``figures`` (the launcher's figures for the chain's wait cannot be read, so
    the child is not started; amendment 117, 117.6, item 2 (a)) or ``deadline`` (no time
    left for the stage). The cause is taken away again before the return; returns the
    command's exit code."""
    other = setup.marker_dir / "HYSYS_IN_USE_other.md"
    wait = setup.hooks.verify_wait_s
    if how == "marker":
        setup.marker_dir.mkdir(parents=True, exist_ok=True)
        other.write_text("in use", encoding="utf-8")
    elif how == "census":
        setup.table.start_hysys(555, started=42)
    elif how == "census_failed":
        setup.table.listing_fails = True
    elif how in ("pin", "left"):

        def pin(agents, timeout_s):
            if list(agents) == ["*"]:
                raise run_case.ChainError("the harness's pin could not be read (exit 1, ImportError)")
            return helpers.stand_in_pin(agents, timeout_s)

        setup.hooks.pin_reader = pin
        if how == "left":
            setup.hooks.after_child = lambda child: setup.table.start_hysys(777, started=4242) if child == "search" else None
    elif how == "figures":

        def figures(eval_timeout_s, timeout_s, restart=None):
            raise run_case.ChainError("the launcher's figures could not be read (exit 1, ImportError)")

        setup.hooks.verify_wait_s, setup.hooks.launcher_reader = None, figures
    else:
        setup.hooks.stage_caps_s = {"search": 0.0}
    try:
        return _search_only(setup)
    finally:
        other.unlink(missing_ok=True)
        setup.table.processes.pop(555, None)
        setup.table.processes.pop(777, None)
        setup.table.listing_fails = False
        setup.hooks.pin_reader = helpers.stand_in_pin
        setup.hooks.after_child = lambda child: None
        setup.hooks.stage_caps_s = {}
        setup.hooks.verify_wait_s, setup.hooks.launcher_reader = wait, None


@pytest.mark.parametrize(
    ("how", "code", "klass"),
    [
        ("marker", 5, "marker_present"),
        ("census", 5, "hysys_running"),
        ("census_failed", 5, "census_failed"),
        ("pin", 4, "child_not_started"),
        ("left", 6, "child_not_started"),
        ("figures", 4, "child_not_started"),
        ("deadline", 4, "deadline"),
    ],
)
def test_a_search_stopped_before_its_child_starts_again_in_the_same_folder(tmp_path, capsys, how, code, klass):
    """96.6, item 2: a --search-only command whose search stopped before its child process
    started (a marker, an AspenHysys.exe running, a census that failed, a child that could
    not start, also with a new AspenHysys.exe left that was not its own (exit 6), launcher's
    figures that could not be read (117.6, item 2 (a)), no time
    left) may be followed by a retry in the same folder, and its last line says so (after
    the words on a HYSYS left, where one was). The retry moves the stopped command's records
    into search_stopped_1 under their own names; the attempt's records and exit codes stay
    as they are; the stop's line of search says that its child did not start, the retry's
    that it did."""
    setup = _attempt(tmp_path)
    before = len(setup.children())
    capsys.readouterr()
    assert _stop_before_the_search_child(setup, how) == code
    note = _last_line(capsys)["note"]
    assert "may follow in this run folder" in note
    assert note.startswith("An AspenHysys.exe may be left: check Task Manager. ") is (how == "left")
    public = setup.json("stop_record_public.json")
    assert (public["stage"], public["error_class"]) == ("search", klass)
    assert [c["child"] for c in setup.children()[before:]] == ["audit"]
    search = [line for line in setup.status() if line["stage"] == "search"]
    assert len(search) == 1 and search[0]["child_started"] is False and search[0]["exit_code"] is None
    attempt = {name: (setup.run / name).read_bytes() for name in run_case.KEPT_AS.values()}
    stopped = {name: (setup.run / name).read_bytes() for name in run_case.STOPPED_SEARCH_FILES if (setup.run / name).is_file()}
    assert {run_case.SEARCH_RECORD, "stop_record.json", "stop_record_public.json", "level.json", run_case.USE_FILE, "prompt_audit.txt", "audit/no_cs4_audit.json"} <= set(stopped)

    assert _search_only(setup) == 0
    kept = setup.run / "search_stopped_1"
    assert {name: (kept / name).read_bytes() for name in stopped} == stopped
    assert {name: (setup.run / name).read_bytes() for name in run_case.KEPT_AS.values()} == attempt
    assert not (setup.run / "stop_record.json").exists() and not (setup.run / "stop_record_public.json").exists()
    assert setup.json(run_case.SEARCH_RECORD)["search_only"] is True  # the retry's own record
    assert (setup.run / run_case.SEARCH_RECORD).read_bytes() != stopped[run_case.SEARCH_RECORD]
    assert [c["child"] for c in setup.children()[before:]] == ["audit", "search", "audit"]
    lines = setup.status()
    assert [line["stage"] for line in lines][-4:] == ["search", "audit", "search", "audit"]
    assert [line["child_started"] for line in lines if line["stage"] == "search"] == [False, True]
    retry = [e for e in setup.log() if e["event"] == "search_retry"]
    assert len(retry) == 1 and retry[0]["folder"] == "search_stopped_1" and retry[0]["moved"][-1] == run_case.SEARCH_RECORD
    resumed = [e["attempt_exit_codes"] for e in setup.log() if e["event"] == "search_only"]
    assert len(resumed) == 2 and resumed[1] == resumed[0]  # the attempt's codes, not the stopped command's
    level = setup.json("level.json")
    assert level["evidence"]["run_ids"]["search"] is not None and level["attempt"]["counts"] is True


def test_each_stop_before_the_child_keeps_its_records_in_a_folder_of_its_own(tmp_path):
    """Two stops before the child in a row (a marker, then the census), then the search: each
    stopped command's records lie in its own folder, numbered in order; the attempt's
    records are still its own, byte for byte; the use file holds each stopped command's own
    entries, marked with its folder's name, and no "what" twice."""
    setup = _attempt(tmp_path)
    attempt_level = (setup.run / "level.json").read_bytes()
    assert _stop_before_the_search_child(setup, "marker") == run_case.EXIT["hysys_start"]
    assert _stop_before_the_search_child(setup, "census") == run_case.EXIT["hysys_start"]
    assert _search_only(setup) == 0
    kept = run_case.kept_search_commands(setup.run)
    assert [path.name for path in kept] == ["search_stopped_1", "search_stopped_2"]
    classes = [json.loads((path / "stop_record_public.json").read_text(encoding="utf-8"))["error_class"] for path in kept]
    assert classes == ["marker_present", "hysys_running"]
    assert [line["child_started"] for line in setup.status() if line["stage"] == "search"] == [False, False, True]
    assert (setup.run / "attempt_level.json").read_bytes() == attempt_level
    assert setup.json("attempt_level.json")["level"] == "L2"
    assert setup.json("level.json")["evidence"]["run_ids"]["search"] is not None
    whats = [use["what"] for use in setup.json(run_case.USE_FILE)]
    assert len(whats) == len(set(whats))
    own = ["search", "audit", "chain_search_only"]
    assert [w for w in whats if w.startswith(run_case.STOPPED_SEARCH)] == [f"search_stopped_{n} {w}" for n in (1, 2) for w in own]
    assert whats[-3:] == own and whats[:-9] and all(w.startswith(run_case.ATTEMPT_MARK) for w in whats[:-9])


def test_a_ctrl_c_in_the_audit_after_a_stop_before_the_child_leaves_the_retry_open(tmp_path, monkeypatch, capsys):
    """The search stopped at a marker, then one Ctrl+C came in its audit: the search's child
    never started, an interrupted audit writes no stop record, and the end line was written,
    so the last line says that a retry may follow, and it runs."""
    setup = _attempt(tmp_path)
    setup.marker_dir.mkdir(parents=True, exist_ok=True)
    other = setup.marker_dir / "HYSYS_IN_USE_other.md"
    other.write_text("in use", encoding="utf-8")
    hit = _one_ctrl_c(monkeypatch, "audit")
    capsys.readouterr()
    with pytest.raises(KeyboardInterrupt):
        _search_only(setup)
    assert len(hit) == 1
    last = _last_line(capsys)
    assert last["interrupted"] == "audit" and "may follow in this run folder" in last["note"]
    other.unlink()
    assert _search_only(setup) == 0
    assert (setup.run / "search_stopped_1" / "stop_record_public.json").is_file()


def test_a_ctrl_c_before_the_search_child_is_no_stop_before_the_child(tmp_path, capsys):
    """One Ctrl+C in the search stage outside the chain's wait (here while the harness's pin
    is read): the chain holds no result and cannot tell whether the child had started, so
    the line of search says null, the stop record's class is interrupted, and a retry is
    refused."""
    setup = _attempt(tmp_path)

    def pin(agents, timeout_s):
        if list(agents) == ["*"]:
            raise KeyboardInterrupt
        return helpers.stand_in_pin(agents, timeout_s)

    setup.hooks.pin_reader = pin
    capsys.readouterr()
    with pytest.raises(KeyboardInterrupt):
        _search_only(setup)
    assert "every --search-only retry of it is refused" in _last_line(capsys)["note"]
    search = [line for line in setup.status() if line["stage"] == "search"]
    assert len(search) == 1 and search[0]["child_started"] is None and search[0]["interrupted"] is True
    setup.hooks.pin_reader = helpers.stand_in_pin
    assert _search_only(setup) == run_case.EXIT["refused"]
    assert "(stage search, class interrupted) is no stop of the search before its child" in capsys.readouterr().err


def _rewrite_lines(path: Path, change) -> None:
    lines = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    path.write_text("".join(json.dumps(line) + "\n" for line in change(lines)), encoding="utf-8")


@pytest.mark.parametrize(
    ("change", "why"),
    [
        ("no_end_line", "has no end line after its start line"),
        ("a_childs_result", "its stop record holds a child's result"),
        ("an_unknown_start", "does not say that its child did not start"),
        ("a_lost_line", "status.jsonl holds 0 lines of search for 1 search commands"),
    ],
)
def test_a_retry_is_refused_unless_the_records_show_that_the_child_never_started(tmp_path, capsys, change, why):
    """The retry rests on the stopped command's own records; each of these, made by hand
    after a stop at a marker, refuses it before any child: no end line after the last start
    line (the command may still run, or it was ended from outside); a stop record with a
    child's result (a child ended at its deadline is of class deadline too); a line of search
    whose child may have started; a search command without its line."""
    setup = _attempt(tmp_path)
    assert _stop_before_the_search_child(setup, "marker") == run_case.EXIT["hysys_start"]
    if change == "no_end_line":
        _rewrite_lines(setup.run / "run_case_log.jsonl", lambda lines: lines[:-1] if lines[-1]["event"] == "end" else pytest.fail("no end line"))
    elif change == "a_childs_result":
        (setup.run / "stop_record_public.json").write_text(json.dumps({**setup.json("stop_record_public.json"), "error_class": "deadline"}), encoding="utf-8")
        (setup.run / "stop_record.json").write_text(json.dumps({**setup.json("stop_record.json"), "error_class": "deadline", "started": "2026-12-04T15:00:00Z"}), encoding="utf-8")
    elif change == "an_unknown_start":
        _rewrite_lines(setup.run / "status.jsonl", lambda lines: [{**line, "child_started": None} if line["stage"] == "search" else line for line in lines])
    else:
        _rewrite_lines(setup.run / "status.jsonl", lambda lines: [line for line in lines if line["stage"] != "search"])
    children = len(setup.children())
    capsys.readouterr()
    assert _search_only(setup) == run_case.EXIT["refused"]
    err = capsys.readouterr().err
    assert "refused: --search-only: the run folder already holds a search command, and its search may not start again" in err
    assert why in err
    assert len(setup.children()) == children
    assert not (setup.run / "search_stopped_1").exists()


# ---------------------------------------------------------------- amendment 22, 22.6: the web block list

GENERAL_PART = helpers.ROOT / "sketch2sim" / "optim" / "web_block_general.txt"


def _sha(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def test_web_needs_its_case_part_and_the_case_part_needs_web(tmp_path, capsys):
    setup = Setup(tmp_path)
    assert setup.main("--web", agents=True) == run_case.EXIT["refused"]
    assert "refused: --web needs --web-block-case PATH, the case part of the web block list" in capsys.readouterr().err
    assert setup.main("--web-block-case", str(setup.case_part()), agents=True) == run_case.EXIT["refused"]
    assert "refused: --web-block-case is the case part of the web block list: it goes with --web only" in capsys.readouterr().err
    assert setup.main("--web", "--web-block-case", str(tmp_path / "no_such_part.txt"), agents=True) == run_case.EXIT["refused"]
    assert "refused: --web-block-case is not a file" in capsys.readouterr().err
    assert not setup.run.exists()


@pytest.mark.parametrize("agents", [("--agents", "off"), ()])
def test_web_is_refused_without_the_agents_before_any_stage(tmp_path, capsys, agents):
    """Stage loop refuses --web without --agents on (B-S1's 41e88dd, row WEB: its web step is
    the builder's plan and values calls); the chain refuses it at its free checks, before the
    fork and before the reader of the two parts, and not hours later at stage loop. (Its other
    refusal, --web outside stage loop, cannot be met: the chain gives --web to its loop child
    only, which runs with --stage loop.)"""
    setup = Setup(tmp_path)
    part = str(setup.case_part())
    assert setup.main("--web", "--web-block-case", part, *agents) == run_case.EXIT["refused"]
    assert "refused: --web needs --agents on (the builder's plan and values calls)" in capsys.readouterr().err
    assert not setup.run.exists()
    assert setup.main("--web", "--web-block-case", part, agents=True) == 0
    loop = setup.argv_of("loop")
    assert loop[loop.index("--stage") + 1] == "loop"
    assert loop[loop.index("--agents") + 1] == "on"
    assert "--web" in loop


@pytest.mark.parametrize(("lines", "line"), [
    (["press.example.net", "made-up words of a title"], 3),
    (["none", "press.example.net"], 2),
    (["*.press.example.net"], 2),
])
def test_a_case_part_that_is_not_well_formed_is_refused_before_any_stage(tmp_path, capsys, lines, line):
    setup = Setup(tmp_path)
    part = setup.case_part(*lines)
    assert setup.main("--web", "--web-block-case", str(part), agents=True) == run_case.EXIT["refused"]
    err = capsys.readouterr().err
    assert f"the case part of the web block list (amendment 22, 22.6) is missing, cannot be read or is not well formed, line {line}" in err
    for text in lines:
        assert text not in err, text
    assert not setup.run.exists()


def test_the_two_parts_are_hashed_into_the_command_record_and_the_case_part_goes_to_loop(tmp_path):
    setup = Setup(tmp_path)
    part = setup.case_part("press.example.net", "text: A Made Up Title")
    assert setup.main("--web", "--web-block-case", str(part), agents=True) == 0
    command = setup.json("run_case_command.json")
    assert command["web_block"] == {"general": _sha(GENERAL_PART), "case": _sha(part)}
    assert command["inputs"]["web block case"] == {"path": str(part.resolve()), "sha256": _sha(part)}
    loop = setup.argv_of("loop")
    at = loop.index("--web")
    assert loop[at:at + 3] == ["--web", "--web-block-case", str(part.resolve())]
    closed = Setup(tmp_path / "closed")
    assert closed.main() == 0
    assert closed.json("run_case_command.json")["web_block"] is None
    assert "--web-block-case" not in closed.argv_of("loop")


def test_stage_audit_gives_the_open_book_audit_both_parts_that_the_run_used(tmp_path):
    setup = Setup(tmp_path)
    part = setup.case_part()
    assert setup.main("--web", "--web-block-case", str(part), agents=True) == 0
    audit = setup.argv_of("audit_open_book")
    assert audit[audit.index("--run-folder"):] == [
        "--run-folder", str(setup.run), "--block-list", str(GENERAL_PART), "--block-list", str(part.resolve())]
    drawing = Setup(tmp_path / "drawing")
    assert drawing.main("--drawing-to-builder", agents=True) == 0
    assert "--block-list" not in drawing.argv_of("audit_open_book")  # no web, no block list: P-S1's check (f) reads "not run"


def test_the_parts_are_read_by_the_wrappers_own_reader_in_a_child_process(tmp_path):
    case = tmp_path / "case_part.txt"
    case.write_text("# s2s-web-block-1 case\n# a made-up case with no published source\nnone\n", encoding="utf-8")
    assert run_case.read_block_parts(GENERAL_PART, case, 120.0) == {"general": _sha(GENERAL_PART), "case": _sha(case)}
    bad = tmp_path / "bad_part.txt"
    bad.write_text("# s2s-web-block-1 case\nnone\npress.example.net\n", encoding="utf-8")
    with pytest.raises(run_case.Refused) as caught:
        run_case.read_block_parts(GENERAL_PART, bad, 120.0)
    assert "the case part" in str(caught.value) and "line 2" in str(caught.value) and "BlockListMalformed" in str(caught.value)
    assert "press.example.net" not in str(caught.value)
    with pytest.raises(run_case.Refused) as caught:
        run_case.read_block_parts(tmp_path / "no_general.txt", case, 120.0)
    assert "the general part" in str(caught.value) and "BlockListMissing" in str(caught.value)
    assert "PIN_SCRIPT" not in run_case.BLOCK_SCRIPT and "read_block_part" in run_case.BLOCK_SCRIPT


# ---------------------------------------------------------------- amendment 23, point 6: use beside limits


def _uses(setup: Setup) -> list[dict]:
    uses = json.loads((setup.run / "use_beside_limits.json").read_text(encoding="utf-8"))
    assert isinstance(uses, list)
    return uses


def _by_what(uses: list[dict]) -> dict[str, dict]:
    return {use["what"]: use for use in uses}


def test_the_record_holds_each_stage_s_minutes_beside_its_cap(tmp_path):
    """Amendment 23, 23.1, point 6, and 23.8, item 8 (Haochen's point 6; rule 24): the chain
    writes use_beside_limits.json into its run folder, a list of {"what", "use", "limit",
    "unit"} in the form of A-S1's key in paper_summary.json, which P-S1's table "use beside
    limits" reads (its CHAIN_USE_FILE): one entry per line of status.jsonl, the stage's
    minutes beside its cap; the reviewer after the stage accept that ran it; last, the
    command's minutes beside --deadline-min. "given" is the deadline the child got."""
    setup = Setup(tmp_path)
    assert setup.main() == 0
    uses = _uses(setup)
    assert [use["what"] for use in uses] == ["checks", "loader", *DEVELOPMENT[1:6], "reviewer", *DEVELOPMENT[6:], "chain"]
    caps = {**run_case.STAGE_CAP_MIN, "loader": run_case.STAGE_CAP_MIN["checks"], "reviewer": run_case.REVIEWER_CAP_MIN, "chain": 2290.0}
    for use in uses:
        assert list(use) == ["what", "use", "limit", "unit", "given"], use
        if use["what"] == "loader":  # what is left of the deadline of checks (amendment 26, 26.8, item 6)
            assert use["unit"] == "min" and use["limit"] == caps["loader"] and 0.0 < use["given"] <= use["limit"], use
            continue
        assert use["unit"] == "min" and use["limit"] == caps[use["what"]] == use["given"], use
        assert isinstance(use["use"], float) and 0.0 <= use["use"] < 2.0, use
    assert [use["what"] for use in uses if use["what"] in run_case.STAGES] == [line["stage"] for line in setup.status()]
    assert uses[-1]["use"] >= max(use["use"] for use in uses[:-1])
    assert run_case.USE_FILE == "use_beside_limits.json" and run_case.USE_FILE in (run_case.__doc__ or "")


def test_the_use_is_the_child_s_minutes_from_its_start_to_its_end():
    entry = run_case.use_entry("loop", "2026-12-03T03:00:00.000000Z", "2026-12-03T03:01:30.600000Z", 10800.0, 10500.0)
    assert entry == {"what": "loop", "use": 1.51, "limit": 180.0, "unit": "min", "given": 175.0}
    assert run_case.use_entry("fork", "2026-12-03T03:00:00.000000Z", "2026-12-03T03:00:00.000000Z", None, None) == {
        "what": "fork", "use": 0.0, "limit": None, "unit": "min", "given": None}


def test_the_record_is_written_on_a_stop_too_with_the_cap_in_force(tmp_path):
    """A stage past its deadline: its use stands beside the cap it had (a stand-in cap of
    1 s here; the chain ends it after its grace). A sheet that fails the checks: the checks,
    the audit and the command. The record is written on every end."""
    setup = Setup(tmp_path, {"loop": {"sleep_s": 60}}, stage_caps_s={"loop": 1.0})
    assert setup.main() == run_case.EXIT["stopped"]
    uses = _uses(setup)
    assert [use["what"] for use in uses] == ["checks", "loader", "fork", "basis", "d0", "loop", "audit", "chain"]
    loop = _by_what(uses)["loop"]
    assert loop["limit"] == loop["given"] == round(1.0 / 60, 4)
    assert loop["use"] >= loop["limit"]
    failed = Setup(tmp_path / "failed")
    edit_json(failed.case["answers"], lambda sheet: sheet["values"][0].update(stage_basis="trays"))
    helpers.reseal(failed.case)
    assert failed.main() == run_case.EXIT["checks"]
    assert [use["what"] for use in _uses(failed)] == ["checks", "loader", "audit", "chain"]


def test_a_stage_cut_by_the_deadline_shows_the_deadline_it_was_given(tmp_path):
    """"limit" is the stage's cap; "given" is less when --deadline-min left less (what is
    left after the audit's reserve)."""
    setup = Setup(tmp_path)
    setup.test_kind()
    argv = setup.argv("--stop-after", "dry_run", kind="test")
    argv[argv.index("--deadline-min") + 1] = "21"
    assert run_case.main(argv, hooks=setup.hooks) == 0
    uses = _by_what(_uses(setup))
    assert uses["checks"]["limit"] == uses["checks"]["given"] == 5.0
    caps = {**run_case.STAGE_CAP_MIN, "reviewer": run_case.REVIEWER_CAP_MIN}
    for stage in ("fork", "basis", "d0", "loop", "accept", "reviewer", "export", "dry_run"):
        assert uses[stage]["limit"] == caps[stage], stage
        assert 0.0 < uses[stage]["given"] < 6.0, stage
    assert uses["audit"]["limit"] == uses["audit"]["given"] == 15.0
    assert uses["chain"]["limit"] == uses["chain"]["given"] == 21.0


def test_a_stage_with_no_time_left_shows_no_deadline_given(tmp_path, monkeypatch):
    clock = {"left_s": 10_000.0}
    monkeypatch.setattr(run_case.Chain, "left_s", lambda self: clock["left_s"])
    setup = Setup(tmp_path)
    setup.hooks.after_child = lambda child: clock.update(left_s=10.0) if child == "checks" else None
    assert setup.main() == run_case.EXIT["stopped"]
    uses = _uses(setup)
    assert [use["what"] for use in uses] == ["checks", "loader", "fork", "audit", "chain"]
    assert _by_what(uses)["fork"] == {"what": "fork", "use": 0.0, "limit": 95.0, "unit": "min", "given": 0.0}


def test_a_copied_fork_has_no_cap(tmp_path):
    setup = Setup(tmp_path)
    source = helpers.write_fork_folder(tmp_path / "earlier" / "fork", setup.case["image"])
    assert setup.main("--fork-from", str(source)) == 0
    fork = _by_what(_uses(setup))["fork"]
    assert fork["limit"] is None and fork["given"] is None and fork["unit"] == "min"


def test_the_open_book_audit_stands_after_the_audit(tmp_path):
    setup = Setup(tmp_path)
    part = setup.case_part()
    assert setup.main("--web", "--web-block-case", str(part), agents=True) == 0
    uses = _uses(setup)
    assert [use["what"] for use in uses][-3:] == ["audit", "audit_open_book", "chain"]
    assert _by_what(uses)["audit_open_book"]["limit"] == run_case.STAGE_CAP_MIN["audit"]


def test_a_search_only_command_adds_its_entries_to_the_attempt_s(tmp_path):
    """--search-only: the attempt's record is kept as attempt_use_beside_limits.json; the
    new record holds the attempt's entries, each "what" marked "attempt " (P-S1's request of
    3 December, about 08:28 UTC: no "what" stands twice in one run folder's record), then the
    search (beside the whole --deadline-min, as the search of a finished attempt is not cut
    to the stage's cap), the audit and the command's own minutes, "chain_search_only"."""
    setup = _attempt(tmp_path)
    attempt = (setup.run / "use_beside_limits.json").read_bytes()
    whats = [use["what"] for use in json.loads(attempt)]
    assert whats == ["checks", "loader", *TEST_KIND[1:6], "reviewer", *TEST_KIND[6:8], "audit", "chain"]
    assert _search_only(setup) == 0
    assert (setup.run / "attempt_use_beside_limits.json").read_bytes() == attempt
    uses = _uses(setup)
    assert uses[:len(whats)] == [{**use, "what": "attempt " + use["what"]} for use in json.loads(attempt)]
    assert [list(use) for use in uses[:len(whats)]] == [["what", "use", "limit", "unit", "given"]] * len(whats)
    assert [use["what"] for use in uses[len(whats):]] == ["search", "audit", "chain_search_only"]
    assert len({use["what"] for use in uses}) == len(uses)  # "audit" and "attempt audit"
    search = uses[len(whats)]
    assert search["limit"] == 1800.0 and 1784.0 < search["given"] <= 1785.0  # a test's search line (117.6, item 2 (c))


# ---------------------------------------------------------------- amendment 26, 26.8: B-S1's loader at stage checks

LOADER_PROBLEMS = (
    json.dumps({"code": "basis", "where": "values[2]"})
    + "\n"
    + json.dumps({"code": "unit", "where": "values[0]"})
    + "\n"
)


def _refusing_loader(**extra) -> dict:
    """The stand-in of B-S1's command on a sheet it refuses: its fixed code, two problems with codes of B-S1's ERRORS."""
    return {"exit": run_case.LOADER_REFUSED, "stdout": LOADER_PROBLEMS, "standard": False, **extra}


def test_stage_checks_runs_b_s1_s_loader_on_the_answer_sheet_after_the_workbook_check(tmp_path):
    """Amendment 26, 26.8, items 6 and 7: stage checks also runs B-S1's command on the answer
    sheet, as a second child after settings check, with the sheet's path alone; no child
    gets the source sheet (item 10)."""
    setup = Setup(tmp_path)
    assert setup.main() == 0
    assert [c["child"] for c in setup.children()][:4] == ["checks", "loader_ask", "loader", "fork"]
    argv = setup.argv_of("loader")
    assert argv == [sys.executable, "-m", run_case.LOADER_MODULE, "check", str(setup.case["answers"])]
    assert str(setup.case["source"]) not in argv
    checks = setup.status()[0]
    assert checks["stage"] == "checks" and checks["exit_code"] == 0 and checks["loader_exit"] == 0
    text = setup.text("answer_check.txt")
    assert "B-S1's loader, the answer sheet loads: yes" in text and text.rstrip().endswith("result: pass")
    assert run_case.CHILD_MODULE["loader"] == run_case.LOADER_MODULE.replace(".", "/") + ".py"
    assert run_case.LOADER_MODULE in (run_case.__doc__ or "")


def test_a_sheet_that_only_the_loader_refuses_stops_at_checks_and_basis_never_starts(tmp_path):
    """Amendment 26, 26.8, item 8: with --fork-from, a sheet that only B-S1's loader refuses
    stops at checks, and stage basis (whose paid calls came first before) never starts. Each
    problem stands in answer_check.txt as "format (loader): <code>, <where>"."""
    setup = Setup(tmp_path, {"loader": _refusing_loader()})
    source = helpers.write_fork_folder(tmp_path / "earlier" / "fork", setup.case["image"])
    assert setup.main("--fork-from", str(source), agents=True) == run_case.EXIT["checks"]
    assert [c["child"] for c in setup.children()] == ["checks", "loader_ask", "loader", "audit"]
    assert [line["stage"] for line in setup.status()] == ["checks", "audit"]
    assert setup.status()[0]["loader_exit"] == run_case.LOADER_REFUSED
    text = setup.text("answer_check.txt")
    assert "check 7, the workbook loads: yes" in text
    assert "B-S1's loader, the answer sheet loads: NO" in text
    assert "problem: format (loader): basis, values[2]" in text
    assert "problem: format (loader): unit, values[0]" in text
    assert text.rstrip().endswith("result: FAILED")


def test_the_loader_s_other_keys_never_reach_the_chain_s_records(tmp_path):
    """26.8, item 7: only a problem's code and its place are listed, never a value of the
    sheet, even if a line of the loader held one; a line that is not such an object is not
    copied."""
    line = json.dumps({"code": "value", "where": "values[1]", "value": 987.654, "message": "987.654 is above 500"})
    setup = Setup(tmp_path, {"loader": {"exit": run_case.LOADER_REFUSED, "stdout": line + "\nnot json 987.654\n", "standard": False}})
    assert setup.main() == run_case.EXIT["checks"]
    assert "problem: format (loader): value, values[1]" in setup.text("answer_check.txt")
    for name in ("answer_check.txt", "run_case_log.jsonl", "status.jsonl", "stop_record_public.json", "use_beside_limits.json", "level.json"):
        if (setup.run / name).is_file():
            assert "987.654" not in setup.text(name), name


def test_a_loader_that_ends_with_another_code_fails_the_check(tmp_path):
    """26.8, item 7: exit 0 loads and the fixed code refuses; any other end is a failed check
    of its own (a crash; a build without the command is found by the ask before, 31.3, item 3)."""
    setup = Setup(tmp_path, {"loader": {"exit": 1, "standard": False, "stderr": "Traceback (most recent call last):\nModuleNotFoundError: made up\n"}})
    assert setup.main() == run_case.EXIT["checks"]
    assert [c["child"] for c in setup.children()] == ["checks", "loader_ask", "loader", "audit"]
    text = setup.text("answer_check.txt")
    assert f"problem: format (loader): the check ended with exit 1, neither 0 nor {run_case.LOADER_REFUSED}" in text
    assert "ModuleNotFoundError" not in text


def test_a_refusal_that_names_no_problem_still_fails_the_check(tmp_path):
    setup = Setup(tmp_path, {"loader": {"exit": run_case.LOADER_REFUSED, "standard": False}})
    assert setup.main() == run_case.EXIT["checks"]
    assert "problem: format (loader): the loader refuses the sheet and names no problem" in setup.text("answer_check.txt")


def test_the_loader_gets_what_is_left_of_the_deadline_of_checks(tmp_path):
    """26.8, item 6: inside the cap of checks. A loader that outlives what is left is ended
    and fails the check."""
    setup = Setup(tmp_path, {"checks": {"sleep_s": 1.0}, "loader": {"sleep_s": 30.0, "standard": False}}, stage_caps_s={"checks": 4.0})
    began = time.monotonic()
    assert setup.main() == run_case.EXIT["checks"]
    assert time.monotonic() - began < 20.0
    deadline = next(e for e in setup.log() if e["event"] == "stage_deadline" and e["stage"] == "loader")
    assert 0.0 < deadline["deadline_s"] < 4.0
    assert "problem: format (loader): the check did not end within its deadline" in setup.text("answer_check.txt")
    loader = _by_what(_uses(setup))["loader"]
    assert loader["limit"] == round(4.0 / 60.0, 4) and loader["given"] < loader["limit"]


def test_no_time_left_for_the_loader_is_a_failed_check(tmp_path):
    setup = Setup(tmp_path, {"checks": {"sleep_s": 30.0}}, stage_caps_s={"checks": 2.0})
    assert setup.main() == run_case.EXIT["checks"]
    assert [c["child"] for c in setup.children()] == ["checks", "audit"]
    assert "problem: format (loader): not run, no time was left of the deadline of checks" in setup.text("answer_check.txt")
    assert setup.status()[0]["loader_exit"] is None


def test_a_test_kind_command_runs_the_loader_too(tmp_path):
    """26.8, item 6: in both modes."""
    setup = Setup(tmp_path, {"loader": _refusing_loader()})
    setup.test_kind()
    assert setup.main(kind="test") == run_case.EXIT["checks"]
    assert [c["child"] for c in setup.children()] == ["checks", "loader_ask", "loader", "audit"]
    assert "problem: format (loader): basis, values[2]" in setup.text("answer_check.txt")


def test_the_loader_s_minutes_stand_after_the_entry_of_checks(tmp_path):
    """Rule 24 (23.1, point 6): the loader's minutes beside the cap of checks, whose
    deadline it shares."""
    setup = Setup(tmp_path)
    assert setup.main() == 0
    uses = _uses(setup)
    assert [use["what"] for use in uses][:3] == ["checks", "loader", "fork"]
    loader = _by_what(uses)["loader"]
    assert loader["limit"] == run_case.STAGE_CAP_MIN["checks"] and 0.0 < loader["given"] <= loader["limit"]


# ---------------------------------------------------------------- amendment 31, 31.3, item 3: the loader's exit 0 counts only when the check ran

B_S1_CHECK_USAGE = (
    "usage: python -m sketch2sim.optim.spec_loop.answers check [-h] PATH\n"
    "\n"
    "positional arguments:\n"
    "  PATH        the answer sheet, a JSON file\n"
)
NOT_SHOWN = f"problem: {run_case.LOADER_LABEL}: not run, the module shows no command check (asked with check --help: "


def test_stage_checks_asks_the_module_for_the_command_before_the_check(tmp_path):
    """Amendment 31, 31.3, item 3: before B-S1's check, stage checks asks the module for the
    command (``check --help``), with what is left of the deadline of checks. The check's
    exit 0 counts as "the sheet loads" because the ask showed the command."""
    setup = Setup(tmp_path)
    assert setup.main() == 0
    assert [c["child"] for c in setup.children()][:4] == ["checks", "loader_ask", "loader", "fork"]
    assert setup.argv_of("loader_ask") == [sys.executable, "-m", run_case.LOADER_MODULE, "check", "--help"]
    assert setup.status()[0]["loader_exit"] == 0
    text = setup.text("answer_check.txt")
    assert "B-S1's loader, the answer sheet loads: yes" in text and text.rstrip().endswith("result: pass")
    asked = [e for e in setup.log() if e["event"] == "loader_ask"]
    assert len(asked) == 1 and asked[0]["exit_code"] == 0 and asked[0]["command_shown"] is True
    assert run_case.CHILD_MODULE["loader_ask"] == run_case.CHILD_MODULE["loader"]


def test_a_module_without_the_command_does_not_pass_the_sheet(tmp_path):
    """31.3, item 3: a tree that holds the chain's call and not B-S1's command (a tree before
    eb83f5d): the module ends with exit 0 and prints nothing, to the ask as to the check.
    That exit 0 is not "the sheet loads": the check is not run, the loader's check fails and
    says why, and with --fork-from stage basis never starts."""
    setup = Setup(tmp_path, {"loader_ask": {"stdout": "", "standard": False}, "loader": {"standard": False}})
    source = helpers.write_fork_folder(tmp_path / "earlier" / "fork", setup.case["image"])
    assert setup.main("--fork-from", str(source), agents=True) == run_case.EXIT["checks"]
    assert [c["child"] for c in setup.children()] == ["checks", "loader_ask", "audit"]
    assert [line["stage"] for line in setup.status()] == ["checks", "audit"]
    assert setup.status()[0]["loader_exit"] is None
    text = setup.text("answer_check.txt")
    assert "B-S1's loader, the answer sheet loads: NO" in text
    assert NOT_SHOWN + "exit 0, no usage line naming check)" in text
    assert text.rstrip().endswith("result: FAILED")
    asked = [e for e in setup.log() if e["event"] == "loader_ask"]
    assert len(asked) == 1 and asked[0]["exit_code"] == 0 and asked[0]["command_shown"] is False


def test_a_usage_line_that_names_no_check_does_not_show_the_command(tmp_path):
    setup = Setup(tmp_path, {"loader_ask": {"stdout": "usage: python -m made.up.module [-h] {run} ...\n", "standard": False}})
    assert setup.main() == run_case.EXIT["checks"]
    assert [c["child"] for c in setup.children()] == ["checks", "loader_ask", "audit"]
    assert NOT_SHOWN + "exit 0, no usage line naming check)" in setup.text("answer_check.txt")


def test_an_ask_that_ends_with_another_code_fails_and_the_check_is_not_run(tmp_path):
    """A tree without the module: Python ends with exit 1. A usage line does not help an ask
    that does not end with exit 0; the error's text is not copied."""
    setup = Setup(
        tmp_path,
        {"loader_ask": {"exit": 1, "stdout": B_S1_CHECK_USAGE, "standard": False, "stderr": "Traceback (most recent call last):\nModuleNotFoundError: made up\n"}},
    )
    assert setup.main() == run_case.EXIT["checks"]
    assert [c["child"] for c in setup.children()] == ["checks", "loader_ask", "audit"]
    text = setup.text("answer_check.txt")
    assert NOT_SHOWN + "exit 1)" in text
    assert "ModuleNotFoundError" not in text
    assert setup.status()[0]["loader_exit"] is None


def test_the_ask_runs_inside_what_is_left_of_the_deadline_of_checks(tmp_path):
    """26.8, item 6, with 31.3, item 3: an ask that outlives what is left of the deadline of
    checks is ended, and the check is not run."""
    setup = Setup(tmp_path, {"checks": {"sleep_s": 1.0}, "loader_ask": {"sleep_s": 30.0, "standard": False}}, stage_caps_s={"checks": 4.0})
    began = time.monotonic()
    assert setup.main() == run_case.EXIT["checks"]
    assert time.monotonic() - began < 20.0
    assert [c["child"] for c in setup.children()] == ["checks", "loader_ask", "audit"]
    assert NOT_SHOWN + "no answer within the deadline of checks)" in setup.text("answer_check.txt")
    loader = _by_what(_uses(setup))["loader"]
    assert loader["limit"] == round(4.0 / 60.0, 4) and loader["given"] < loader["limit"]


def test_the_loader_s_minutes_run_from_the_ask_s_start_to_the_check_s_end(tmp_path):
    """Rule 24 (23.1, point 6): one entry "loader" for the ask and the check together."""
    setup = Setup(tmp_path, {"loader_ask": {"sleep_s": 2.4}})
    assert setup.main() == 0
    uses = _uses(setup)
    assert [use["what"] for use in uses][:3] == ["checks", "loader", "fork"]
    assert _by_what(uses)["loader"]["use"] >= 0.04


def test_the_command_is_shown_only_by_a_usage_line_that_names_check():
    shown = run_case.check_command_shown
    assert shown(B_S1_CHECK_USAGE)
    assert shown("usage: python -m sketch2sim.optim.spec_loop.answers [-h] {check} ...\n")
    assert not shown("")
    assert not shown("usage: python -m made.up.module [-h] {run} ...\n")
    assert not shown("usage: python -m made.up.module checks [-h]\n")
    assert not shown("check\n")
    assert not shown("the check ran\nusage\n")


# ---------------------------------------------------------------- amendment 33, 33.4, item 3 (a) and (b): the guard on the real module; colour

B_S1_LOADER = helpers.ROOT / "sketch2sim" / "optim" / "spec_loop" / "answers.py"
COLOURED_USAGE = (
    "\x1b[1;34musage: \x1b[0m\x1b[1;35mpython -m sketch2sim.optim.spec_loop.answers check\x1b[0m [\x1b[32m-h\x1b[0m] \x1b[32mPATH\x1b[0m\n"
    "\n"
    "\x1b[1;34mpositional arguments:\x1b[0m\n"
)
COLOUR_KEYS = ("NO_COLOR", "PYTHON_COLORS", "FORCE_COLOR")


def test_a_coloured_usage_line_still_shows_the_command():
    """33.4, item 3 (b): the argparse of Python 3.14 and later colours its usage line on a
    terminal, or anywhere under FORCE_COLOR or PYTHON_COLORS=1; the ANSI escape sequences are
    taken out before the line is read, so colour neither shows nor hides the command."""
    shown = run_case.check_command_shown
    assert shown(COLOURED_USAGE)
    assert shown("\x1b[1musage:\x1b[m python -m sketch2sim.optim.spec_loop.answers \x1b[1mcheck\x1b[m [-h] PATH\n")
    assert not shown("\x1b[1;34musage: \x1b[0m\x1b[1;35mpython -m made.up.module\x1b[0m [-h] {run} ...\n")
    assert not shown("\x1b[1;34musage: \x1b[0mpython -m made.up.module \x1b[1mchecks\x1b[0m [-h]\n")
    assert not shown("\x1b[1;34mcheck\x1b[0m\n")


def test_the_ask_runs_with_colour_off_whatever_the_chain_s_environment(tmp_path, monkeypatch):
    """33.4, item 3 (b): the ask's child gets NO_COLOR=1 and PYTHON_COLORS=0 and no
    FORCE_COLOR, also when the chain's own environment forces colour; every other child keeps
    the chain's environment."""
    monkeypatch.setenv("FORCE_COLOR", "1")
    monkeypatch.setenv("PYTHON_COLORS", "1")
    monkeypatch.delenv("NO_COLOR", raising=False)
    setup = Setup(tmp_path)
    assert setup.main() == 0
    colour = {c["child"]: c["colour_env"] for c in setup.children()}
    assert colour["loader_ask"] == {"NO_COLOR": "1", "PYTHON_COLORS": "0", "FORCE_COLOR": None}
    for child in ("checks", "loader", "fork", "loop"):
        assert colour[child] == {"NO_COLOR": None, "PYTHON_COLORS": "1", "FORCE_COLOR": "1"}, child
    assert run_case.ASK_ENV == {"NO_COLOR": "1", "PYTHON_COLORS": "0"}


@pytest.mark.skipif(
    not B_S1_LOADER.is_file(),
    reason="B-S1's sketch2sim/optim/spec_loop/answers.py is not in this tree; each build's suite runs this seam (amendment 33, 33.4, item 3 (a))",
)
def test_the_guard_lets_the_check_run_on_b_s1_s_real_module(tmp_path):
    """33.4, item 3 (a): the ask runs as the chain runs it (its command, environment and
    folder) against B-S1's real module of this tree, and the guard accepts the answer: exit 0
    and a usage line that names check. The check itself, and every other child, stay the
    stand-ins. A tree whose module has no command (a build before eb83f5d) fails here."""
    setup = Setup(tmp_path)
    stand_in = setup.hooks.child_command
    setup.hooks.child_command = lambda child, argv: argv if child == "loader_ask" else stand_in(child, argv)
    assert setup.main() == 0, setup.text("answer_check.txt")
    asked = [e for e in setup.log() if e["event"] == "loader_ask"]
    assert len(asked) == 1 and asked[0]["exit_code"] == 0 and asked[0]["command_shown"] is True, asked
    assert [c["child"] for c in setup.children()][:3] == ["checks", "loader", "fork"]  # the real module answered the ask
    answer = (setup.run / "stage_loader_ask.out.txt").read_text(encoding="utf-8")
    assert run_case.check_command_shown(answer)
    text = setup.text("answer_check.txt")
    assert "B-S1's loader, the answer sheet loads: yes" in text and text.rstrip().endswith("result: pass")


# ---------------------------------------------------------------- the real children's parsers

SEAM_CHILDREN = tuple(child for child in run_case.CHILD_MODULE if child != "loader_ask")  # the ask: the test above


@pytest.mark.parametrize("child", SEAM_CHILDREN)
def test_each_real_child_takes_the_command_line_that_the_chain_gives_it(tmp_path, child):
    """STRUCTURE.md 3.1, point 7, held against the real children of this tree, which the
    stand-ins cannot show: the chain's command line of the child, in its fullest form (every
    optional flag of the chain set) and in its leanest (a test's, whose search line alone
    carries A4's caps: amendment 130, 130.3, item 2), is one that the child's own argparse
    parser takes: its subcommand and positional arguments, every flag (with the chain's value
    among the choices, where the parser names them), no flag twice that the parser keeps
    once, and every option that the parser requires. The parser is read from the module's
    text (``c_r_helpers.read_parser``); nothing of the child runs. Skipped where the module is
    not in this tree (this branch) or no parser can be read from its text; each build's suite
    runs it. A tree from before 41e88dd fails here (spec_loop without --web-block-case), and
    one from before de072c6 (basis_agent, reviewer and run_search without --cards: the
    handbook page, section 4, item 1; amendment 121, 121.4, item 8)."""
    relative = run_case.CHILD_MODULE[child]
    path = helpers.ROOT / relative
    if not path.is_file():
        pytest.skip(f"{relative} is not in this tree; each build's suite runs this seam")
    parser = helpers.read_parser(path.read_text(encoding="utf-8"))
    if not parser:
        pytest.skip(f"no argparse parser can be read from the text of {relative}")
    setup = Setup(tmp_path, reactions=True)
    fullest = run_case.parse(setup.argv(
        "--account", "made-up", "--free-rounds", "on", "--drawing-to-builder", "--web",
        "--web-block-case", str(tmp_path / "web_block.txt"), "--solve-budget", "10", "--morris-r", "2",
        "--backbone-evals", "3", "--variables", str(tmp_path / "variables.json"), "--cards", ",".join(run_case.CARDS_CHILD), agents=True,
    ))
    lean_argv = setup.argv(kind="test", agents=False)
    at = lean_argv.index("--reactions")
    leanest = run_case.parse(lean_argv[:at] + lean_argv[at + 2:])
    assert leanest.reactions is None and leanest.account is None and not leanest.web and not leanest.live_llm
    search_run = setup.run / "search" / "20261203T000000Z-madeup"
    most = run_case.child_command(fullest, child, 10.0, search_run)
    least = run_case.child_command(leanest, child, 10.0, search_run)
    assert ("--cards" in most) is (child in run_case.CARDS_CHILD.values()) and "--cards" not in least
    assert ("--a4-max-calls" in least) is (child == "search") and "--a4-max-calls" not in most
    for command in (most, least):
        problems = helpers.command_problems(parser, command, least)
        assert not problems, f"{relative}: {'; '.join(problems)} (the chain's line: {' '.join(command[1:])})"


# ---------------------------------------------------------------- amendment 133, 133.3, item 3 (a): each child's whole line without cards and without a sheet


def test_without_cards_and_without_a_sheet_each_child_line_of_a_test_is_the_one_written_here(tmp_path):
    """Amendment 133, 133.3, item 3 (a) (j_chain_t-1): with --cards and the reactions sheet both
    left out, the whole line of each child that the chain names (CHILD_MODULE), as
    child_command gives it on a test's line: a flag more or less, or two flags in another
    order, fail here, and so does a changed module, fixed flag or value of run_case.py, since
    every flag and fixed value is written out and only the interpreter and the paths come from
    the setup (and the two audit scripts' paths from the checkout, helpers.ROOT). The search
    line holds A4's caps after the two --optimizer pairs (amendment 130,
    130.3, item 2). A test never runs the open-book audit (its book is closed: --web and
    --drawing-to-builder are for a development case only); its line here is the one that
    child_command gives it on any line without --web."""
    setup = Setup(tmp_path)
    args = run_case.parse(setup.argv(kind="test"))
    assert args.cards is None and args.reactions is None
    py, run, marker = sys.executable, str(setup.run), str(setup.marker)
    image, answers, workbook = (str(setup.case[name]) for name in ("image", "answers", "workbook"))
    s_run = setup.run / "search" / "20261203T000000Z-madeup"
    want = {
        "checks": [py, "-m", "sketch2sim.optim.settings", "check", workbook],
        "loader": [py, "-m", "sketch2sim.optim.spec_loop.answers", "check", answers],
        "loader_ask": [py, "-m", "sketch2sim.optim.spec_loop.answers", "check", "--help"],
        "fork": [
            py, "-m", "sketch2sim.optim.spec_loop", "--case", "madeup", "--image", image, "--answers", answers,
            "--settings", workbook, "--run-folder", run, "--marker", marker, "--deadline-min", "10", "--stage", "fork",
        ],
        "basis": [py, "-m", "sketch2sim.optim.agents.basis_agent", "--run-folder", run, "--answers", answers, "--live-llm"],
        "d0": [
            py, "-m", "sketch2sim.optim.spec_loop", "--case", "madeup", "--image", image, "--answers", answers,
            "--settings", workbook, "--run-folder", run, "--marker", marker, "--deadline-min", "10", "--stage", "d0",
        ],
        "loop": [
            py, "-m", "sketch2sim.optim.spec_loop", "--case", "madeup", "--image", image, "--answers", answers,
            "--settings", workbook, "--run-folder", run, "--marker", marker, "--deadline-min", "10", "--stage", "loop",
            "--agents", "on", "--live-llm",
        ],
        "accept": [py, "-m", "sketch2sim.optim.acceptance", "--run-folder", run, "--answers", answers, "--marker", marker, "--deadline-min", "10"],
        "reviewer": [py, "-m", "sketch2sim.optim.agents.reviewer", "--run-folder", run, "--live-llm"],
        "export": [
            py, "-m", "sketch2sim.optim.plain_base", "export-chain", "--run-folder", run, "--case", "madeup", "--kind", "test",
            "--image", image, "--answers", answers, "--workbook", workbook,
        ],
        "dry_run": [py, "-m", "sketch2sim.optim.plain_base", "check", str(setup.run / "base")],
        "search": [
            py, "-m", "sketch2sim.optim.run_search", "--base", str(setup.run / "base"), "--workbook", workbook,
            "--run-folder", str(s_run), "--arm", "engine", "--seed", "1", "--deadline-min", "10", "--verify-front",
            "--marker", marker, "--stream", "C-R", "--agents", "on", "--live-llm",
            "--optimizer", "stopping.hv_window=1000", "--optimizer", "eval_timeout_s=120",
            "--a4-max-calls", "30", "--a4-wall-cap-s", "1000",
            "--restart-limit", "42", "--restart-wait-step-s", "30",
        ],
        "audit": [py, str(helpers.ROOT / "tools" / "paper" / "audit_no_cs4.py"), "--run-folder", run],
        "audit_open_book": [py, str(helpers.ROOT / "tools" / "paper" / "audit_open_book.py"), "--run-folder", run],
    }
    assert set(want) == set(run_case.CHILD_MODULE)  # every child that the chain names: a new one fails here until written out
    for child, line in want.items():
        assert run_case.child_command(args, child, 10.0, s_run) == line, child


# ---------------------------------------------------------------- amendment 96, 96.6, item 1: the count of attempts


def _attempt_of(setup: Setup) -> dict:
    return setup.json("level.json")["attempt"]


def test_a_run_writes_its_start_line_first_and_its_folder_counts_as_an_attempt(tmp_path):
    """96.6, item 1: the first line of run_case_log.jsonl is the start line, written before
    anything that can fail with exit 1; level.json's key attempt says that the folder counts,
    with the chain's exit and the HYSYS stages whose child ran."""
    setup = Setup(tmp_path)
    assert setup.main() == 0
    log = setup.log()
    assert log[0]["event"] == "start" and log[0]["pid"] == os.getpid()
    assert (log[0]["kind"], log[0]["case"], log[0]["search_only"]) == ("development", "madeup", False)
    assert log[-1]["event"] == "end" and log[-1]["exit"] == 0
    attempt = _attempt_of(setup)
    assert attempt["counts"] is True and attempt["exit"] == 0 and attempt["interrupted"] is None
    assert attempt["hysys_stages"] == ["fork", "d0", "loop", "accept"]
    assert log[-1]["attempt"] == attempt  # the end line's verdict, made again from the final state


@pytest.mark.parametrize("fails", ["level", "use"])
def test_the_end_line_holds_the_verdict_where_level_json_could_not(tmp_path, monkeypatch, fails):
    """The review of 96.6, item 1: the verdict stands in the end line too, made from the
    final state: where level.json could not be written (an error in its evidence), and where
    one Ctrl+C came after it (in the use file), which counts though level.json, written
    before it, gives the exit."""
    setup = Setup(tmp_path, {"checks": {"exit": 2}})  # the checks fail: exit 3
    if fails == "level":

        def broken_level(*args, **kwargs):
            raise AttributeError("a made-up error in the evidence")

        monkeypatch.setattr(run_case, "level_record", broken_level)
        assert setup.main() == run_case.EXIT["checks"]
        assert not (setup.run / "level.json").exists()
        end = setup.log()[-1]
        assert end["event"] == "end" and end["exit"] == 3
        assert end["attempt"]["counts"] is True and end["attempt"]["exit"] == 3
        return
    real = run_case.write_json

    def broken_write(path, data):
        if Path(path).name == run_case.USE_FILE:
            raise KeyboardInterrupt
        return real(path, data)

    monkeypatch.setattr(run_case, "write_json", broken_write)
    with pytest.raises(KeyboardInterrupt):
        setup.main()
    assert setup.json("level.json")["attempt"]["exit"] == 3  # written before the interrupt
    end = setup.log()[-1]
    assert end["event"] == "end" and end["exit"] is None and end["interrupted"] == "records"
    assert end["attempt"]["counts"] is True and end["attempt"]["interrupted"] == "records"


def test_an_exit_1_before_the_chains_try_leaves_its_start_line_and_uses_up_the_folder(tmp_path, monkeypatch, capsys):
    """96.6, item 1: an error between the folder and the chain's try (here in Chain itself)
    ends the command with exit 1 and no level.json; the start line is in the folder already,
    with no end line after it, and the same --run-folder is refused again."""
    setup = Setup(tmp_path)

    def broken(self, args, hooks):
        raise RuntimeError("a made-up error before the chain's try")

    with monkeypatch.context() as patch:
        patch.setattr(run_case.Chain, "__init__", broken)
        with pytest.raises(RuntimeError):
            setup.main()
    assert [line["event"] for line in setup.log()] == ["start"]
    assert not (setup.run / "level.json").exists()
    capsys.readouterr()
    assert setup.main() == run_case.EXIT["refused"]  # the folder is not empty: a new attempt needs a new one
    assert "the run folder exists and is not empty" in capsys.readouterr().err


def test_one_ctrl_c_counts_as_an_attempt(tmp_path, monkeypatch):
    """96.6, item 1: an interrupt counts, wherever it came; level.json says where, with no exit."""
    setup = Setup(tmp_path, {"loop": {"sleep_s": 30}})
    _one_ctrl_c(monkeypatch, "loop")
    with pytest.raises(KeyboardInterrupt):
        setup.main()
    attempt = _attempt_of(setup)
    assert attempt["counts"] is True and attempt["exit"] is None and attempt["interrupted"] == "loop"
    assert attempt["hysys_stages"][:2] == ["fork", "d0"] and "interrupt" in attempt["why"]


@pytest.mark.parametrize("where", ["checks", "loop"])
def test_a_refusal_counts_only_after_hysys_stages(tmp_path, monkeypatch, where):
    """96.6, item 1, with F12: a refusal of the chain (exit 2) after HYSYS stages counts as an
    attempt; one before any HYSYS stage had started HYSYS does not. Stand-ins: the refusal is
    raised in stage checks, or at the start of loop after fork and d0 have run."""
    setup = Setup(tmp_path)

    def refuse(*_args, **_kwargs):
        raise run_case.Refused("a made-up input that changed after the argument checks")

    if where == "checks":
        monkeypatch.setattr(run_case, "run_checks", refuse)
    else:
        real = run_case.Chain.run_stage

        def run_stage(self, stage):
            return refuse() if stage == where else real(self, stage)

        monkeypatch.setattr(run_case.Chain, "run_stage", run_stage)
    assert setup.main() == run_case.EXIT["refused"]
    attempt = _attempt_of(setup)
    assert attempt["exit"] == run_case.EXIT["refused"] and attempt["interrupted"] is None
    if where == "checks":
        assert attempt["counts"] is False and attempt["hysys_stages"] == [] and "F12" in attempt["why"]
    else:
        assert attempt["counts"] is True and attempt["hysys_stages"] == ["fork", "d0"]
        assert "after the HYSYS stages fork, d0" in attempt["why"]


def test_a_hysys_start_refusal_counts_before_and_after_hysys_stages(tmp_path):
    """96.6, item 1, with F12 (exit 3 and later): exit 5 counts at the first HYSYS stage (an
    AspenHysys.exe that runs before the chain) and after HYSYS stages (a marker that d0's
    stand-in left behind, seen at loop)."""
    before = Setup(tmp_path / "before")
    before.table.start_hysys(555, started=42)
    assert before.main() == run_case.EXIT["hysys_start"]
    attempt = _attempt_of(before)
    assert attempt["counts"] is True and attempt["hysys_stages"] == [] and "F12" in attempt["why"]

    after = Setup(tmp_path / "after")

    def marker(child):
        if child == "d0":
            after.marker_dir.mkdir(parents=True, exist_ok=True)
            after.marker.write_text("in use", encoding="utf-8")

    after.hooks.after_child = marker
    assert after.main() == run_case.EXIT["hysys_start"]
    attempt = _attempt_of(after)
    assert attempt["counts"] is True and attempt["hysys_stages"] == ["fork", "d0"]
    assert "after the HYSYS stages fork, d0" in attempt["why"]


def test_a_checks_failure_and_a_copied_fork_count_without_a_hysys_stage(tmp_path):
    """F12: exit 3 counts as an attempt; a fork copied with --fork-from is no HYSYS stage."""
    failed = Setup(tmp_path / "failed", {"checks": {"exit": 2}})
    assert failed.main() == run_case.EXIT["checks"]
    attempt = _attempt_of(failed)
    assert attempt["counts"] is True and attempt["exit"] == run_case.EXIT["checks"] and attempt["hysys_stages"] == []
    assert failed.json("level.json")["level"] is None  # the level stays apart from the count
    assert run_case.hysys_stages_started(tmp_path / "nowhere") == []
    copied = tmp_path / "copied"
    copied.mkdir()
    (copied / "status.jsonl").write_text(
        json.dumps({"stage": "fork", "exit_code": 0, "mode": "copied"}) + "\n"
        + json.dumps({"stage": "d0", "exit_code": 3}) + "\n"
        + json.dumps({"stage": "loop", "exit_code": None, "timed_out": True}) + "\n"
        + json.dumps({"stage": "accept", "exit_code": None}) + "\n",
        encoding="utf-8",
    )
    assert run_case.hysys_stages_started(copied) == ["loop"]  # d0 refused before HYSYS; accept never started


def test_a_search_only_command_keeps_its_folder_as_its_attempts(tmp_path):
    """96.6, item 1: the search of a finished base-case attempt is that attempt's second
    command (amendment 18, K6): its own start line, and its level.json says the folder counts
    as the attempt's, beside the attempt's own verdict in attempt_level.json."""
    setup = _attempt(tmp_path)
    assert setup.json("level.json")["attempt"]["counts"] is True
    assert _search_only(setup) == 0
    assert setup.json("attempt_level.json")["attempt"]["counts"] is True
    attempt = _attempt_of(setup)
    assert attempt["counts"] is True and "second command" in attempt["why"]
    assert [line["search_only"] for line in setup.log() if line["event"] == "start"] == [False, True]


# ---------------------------------------------------------------- amendment 117, 117.6, item 2 (a): the wait for the search


def test_the_chain_waits_for_the_searchs_cold_verification_beyond_its_deadline(tmp_path):
    """117.6, item 2 (a): the launcher may start its cold verification F1 at any time before
    its own deadline and arms it for WATCH_F1_MIN and one evaluation's overrun, so the chain
    waits for the search child its deadline, that wait and the grace. Stand-ins: a deadline of
    1 s, a wait of 8 s for F1, a grace of 0.5 s; the child ends after about 2 s, inside the
    wait. The wait stands in the log ("search_wait") and on the search's line
    ("verify_wait_s"; "deadline_s" the whole wait). Without it the same child is ended at its
    deadline and grace: a stop of class deadline."""
    stages = {"search": {"sleep_s": 2.0}}
    setup = _attempt(tmp_path / "waits", stages, stage_caps_s={"search": 1.0}, verify_wait_s=8.0)
    assert _search_only(setup) == 0
    search = [line for line in setup.status() if line["stage"] == "search"]
    assert len(search) == 1 and search[0]["timed_out"] is False and search[0]["exit_code"] == 0
    assert search[0]["verify_wait_s"] == 8.0 and search[0]["deadline_s"] == 9.5
    wait = [e for e in setup.log() if e["event"] == "search_wait"]
    assert len(wait) == 1
    assert (wait[0]["deadline_s"], wait[0]["verify_s"], wait[0]["grace_s"], wait[0]["wait_s"]) == (1.0, 8.0, 0.5, 9.5)
    assert wait[0]["source"] == "a stand-in (Hooks.verify_wait_s)"
    assert not run_case.stop_recorded(setup.run)

    cut = _attempt(tmp_path / "cut", stages, stage_caps_s={"search": 1.0}, verify_wait_s=0.0)
    assert _search_only(cut) == run_case.EXIT["stopped"]
    line = [line for line in cut.status() if line["stage"] == "search"][-1]
    assert line["timed_out"] is True and line["deadline_s"] == 1.5 and line["verify_wait_s"] == 0.0
    assert cut.json("stop_record_public.json")["error_class"] == "deadline"


def test_a_search_that_ends_past_the_chains_deadline_within_its_wait_is_no_stop(tmp_path, monkeypatch):
    """117.6, item 2 (a): a search (and its F1) that ends after the chain's own --deadline-min
    but within the chain's wait for it is no stop. No time left is asked only before a stage
    starts (Chain.run_stage), search is the last stage before the audit (planned_stages),
    and the audit always gets its own 15 minutes (Chain.stage_deadline_s): the audit runs, no
    stop record is written, and the command ends with exit 0. Stand-in: the chain's time
    left turns to less than nothing while the search child runs."""
    setup = _attempt(tmp_path)
    clock = {"left_s": run_case.TEST_SEARCH_DEADLINE_MIN * 60.0}
    monkeypatch.setattr(run_case.Chain, "left_s", lambda self: clock["left_s"])
    setup.hooks.after_child = lambda child: clock.update(left_s=-600.0) if child == "search" else None
    assert _search_only(setup) == 0
    assert not run_case.stop_recorded(setup.run)
    audit = [e for e in setup.log() if e["event"] == "stage_deadline" and e["stage"] == "audit"][-1]
    assert audit["deadline_s"] == 900.0 and audit["rule"] == "the audit's own deadline (15 min), always"
    assert [c["child"] for c in setup.children()][-2:] == ["search", "audit"]
    assert setup.log()[-1]["event"] == "end" and setup.log()[-1]["exit"] == 0


def test_the_searchs_wait_rests_on_the_launchers_figures(tmp_path):
    """117.6, item 2 (a): without a stand-in wait the chain asks for the launcher's figures,
    at the fixed limit of one evaluation (120 s) and within at most the cap of checks, and
    waits WATCH_F1_MIN plus the overrun beyond the search's deadline (made-up figures of 0.05
    and 0.025 min here: 4.5 s); the log names the figures and their source. A test's line
    passes the restart pair, and the figures are asked at it (180.5, item 4)."""
    asked = []

    def figures(eval_timeout_s, timeout_s, restart=None):
        asked.append((eval_timeout_s, timeout_s, restart))
        return {"watch_f1_min": 0.05, "overrun_min": 0.025, "eval_timeout_s": eval_timeout_s, "restart": [42, 30.0, 120.0]}

    setup = _attempt(tmp_path, verify_wait_s=None, launcher_reader=figures)
    assert _search_only(setup) == 0
    assert len(asked) == 1 and asked[0][0] == 120.0 and 0.0 < asked[0][1] <= run_case.STAGE_CAP_MIN["checks"] * 60.0
    assert asked[0][2] == (run_case.SEARCH_RESTART_LIMIT, run_case.SEARCH_RESTART_WAIT_STEP_S)
    wait = [e for e in setup.log() if e["event"] == "search_wait"][-1]
    assert wait["verify_s"] == pytest.approx(4.5) and (wait["watch_f1_min"], wait["overrun_min"]) == (0.05, 0.025)
    assert wait["eval_timeout_s"] == 120.0 and wait["restart"] == [42, 30.0, 120.0] and "run_search.py" in wait["source"]
    assert "SEARCH_RESTART" in wait["source"]
    search = [line for line in setup.status() if line["stage"] == "search"][-1]
    assert search["verify_wait_s"] == pytest.approx(4.5)
    assert search["deadline_s"] == pytest.approx(wait["deadline_s"] + 4.5 + 0.5, abs=1e-3)


def test_a_development_searchs_wait_is_asked_at_the_sessions_defaults(tmp_path):
    """180.5, item 4 (amendment 184, 184.1, item 8 (b)): a development command with
    --stop-after search passes no restart flag to its search, so the chain asks the launcher's
    figures once with restart=None, and the search_wait entry's source names the session's
    defaults and not SEARCH_RESTART."""
    asked = []

    def figures(eval_timeout_s, timeout_s, restart=None):
        asked.append((eval_timeout_s, timeout_s, restart))
        return {"watch_f1_min": 0.05, "overrun_min": 0.025, "eval_timeout_s": eval_timeout_s, "restart": [3, 0.0, 120.0]}

    setup = Setup(tmp_path, verify_wait_s=None, launcher_reader=figures)
    assert setup.main("--stop-after", "search") == 0
    assert len(asked) == 1 and asked[0][0] == 120.0 and asked[0][2] is None
    assert not _restart_flags(setup.argv_of("search"))
    wait = [e for e in setup.log() if e["event"] == "search_wait"][-1]
    assert wait["restart"] == [3, 0.0, 120.0] and wait["verify_s"] == pytest.approx(4.5)
    assert "session_restart_defaults" in wait["source"] and "SEARCH_RESTART" not in wait["source"]


def _search_events(setup: Setup) -> list[dict]:
    """The log's entries from the last command's start line on."""
    log = setup.log()
    start = max(i for i, entry in enumerate(log) if entry["event"] == "start")
    return log[start:]


def test_the_launchers_figures_are_read_before_the_search_stages_marker_check_and_census(tmp_path):
    """117.6, item 2 (a), the review's finding 1: the figures are read when the search stage
    begins, before its marker check and its first census, so that the read (a child process)
    does not widen the time between the census and the launcher's start. A read that fails
    while a marker stands is the read's stop (child_not_started, exit 4), and no census of
    the stage ran."""
    seen: list[list[dict]] = []

    def figures(eval_timeout_s, timeout_s, restart=None):
        seen.append(_search_events(setup))
        return {"watch_f1_min": 0.05, "overrun_min": 0.025, "eval_timeout_s": eval_timeout_s, "restart": [3, 0.0, 120.0]}

    setup = _attempt(tmp_path / "read", verify_wait_s=None, launcher_reader=figures)
    assert _search_only(setup) == 0
    assert len(seen) == 1 and not [e for e in seen[0] if e["event"] == "census"]
    after = _search_events(setup)
    assert [e["when"] for e in after if e["event"] == "census" and e["stage"] == "search"] == ["before", "after"]

    def fails(eval_timeout_s, timeout_s, restart=None):
        raise run_case.ChainError("the launcher's figures could not be read (exit 1, ImportError)")

    failing = _attempt(tmp_path / "fails", verify_wait_s=None, launcher_reader=fails)
    failing.marker_dir.mkdir(parents=True, exist_ok=True)
    (failing.marker_dir / "HYSYS_IN_USE_other.md").write_text("in use", encoding="utf-8")
    assert _search_only(failing) == run_case.EXIT["stopped"]
    public = failing.json("stop_record_public.json")
    assert (public["stage"], public["error_class"]) == ("search", "child_not_started")
    assert not [e for e in _search_events(failing) if e["event"] == "census"]
    assert "search" not in [c["child"] for c in failing.children()]


def test_one_ctrl_c_in_the_read_of_the_launchers_figures_names_the_search_and_ends_nothing(tmp_path, capsys):
    """117.6, item 2 (a), with the review's finding 1: one Ctrl+C in the read of the
    figures, before the stage's marker check and census, is one outside the child's wait:
    the stop record and the last line name the search, its line says interrupted, nothing is
    ended, and no census of the stage ran."""

    def figures(eval_timeout_s, timeout_s, restart=None):
        raise KeyboardInterrupt

    setup = _attempt(tmp_path, verify_wait_s=None, launcher_reader=figures)
    capsys.readouterr()
    with pytest.raises(KeyboardInterrupt):
        _search_only(setup)
    public = setup.json("stop_record_public.json")
    assert (public["stage"], public["error_class"]) == ("search", "interrupted")
    assert setup.table.killed == []
    assert not [e for e in _search_events(setup) if e["event"] == "census"]
    line = [line for line in setup.status() if line["stage"] == "search"][-1]
    assert line["interrupted"] is True and line["exit_code"] is None
    last = _last_line(capsys)
    assert last["interrupted"] == "search" and "hysys_left" not in last  # the line names hysys_left only when true


def _stand_in_launcher(root: Path, body: str) -> Path:
    """A made-up tree that holds only sketch2sim/optim/run_search.py."""
    optim = root / "sketch2sim" / "optim"
    optim.mkdir(parents=True)
    for folder in (root / "sketch2sim", optim):
        (folder / "__init__.py").write_text("", encoding="utf-8")
    (optim / "run_search.py").write_text(body, encoding="utf-8")
    return root


STAND_IN_LAUNCHER = (
    "SESSION_LIMITS_S = (300, 120, 90, 30)\n"
    "WATCH_F1_MIN = 17.0\n"
    "def session_restart_defaults():\n"
    "    return True, 2, 10.0, 60.0\n"
    "def overrun_s(timeout_s, restart_limit, wait_step_s, wait_max_s):\n"
    "    waits = sum(min(wait_step_s * (n - 1), wait_max_s) for n in range(2, restart_limit + 1))\n"
    "    return 2.0 * timeout_s + restart_limit * sum(SESSION_LIMITS_S) + waits\n"
    "print('a line the reader skips')\n"
)
"""A made-up launcher: its own F1 limit, restart defaults and overrun rule (the form of
run_search.py's overrun_s)."""


def test_the_launchers_figures_are_read_from_its_own_code_in_a_child_process(tmp_path):
    """117.6, item 2 (a): WATCH_F1_MIN, and overrun_s at the limit of one evaluation and the
    session's restart defaults, are the launcher's own, read in a child process (the chain
    imports nothing of the pipeline), at the 120 s of the search's fixed flag; a development
    line passes no restart flag, so its launcher runs at those defaults; a test's line passes
    the restart pair, and the overrun is read at it with the session's longest wait (180.5,
    item 4)."""
    assert run_case.fixed_eval_timeout_s() == 120.0
    root = _stand_in_launcher(tmp_path / "tree", STAND_IN_LAUNCHER)
    figures = run_case.read_launcher_wait(120.0, 120.0, root=root)
    assert figures["watch_f1_min"] == 17.0 and figures["eval_timeout_s"] == 120.0
    assert figures["overrun_min"] == pytest.approx((2 * 120.0 + 2 * 540 + 10.0) / 60.0)
    assert figures["restart"] == [2, 10.0, 60.0] and figures["takes_restarts"] is True
    at_pair = run_case.read_launcher_wait(120.0, 120.0, restart=(42, 30.0), root=root)
    waits = sum(min(30.0 * (n - 1), 60.0) for n in range(2, 43))
    assert at_pair["overrun_min"] == pytest.approx((2 * 120.0 + 42 * 540 + waits) / 60.0)
    assert at_pair["restart"] == [42, 30.0, 60.0] and at_pair["watch_f1_min"] == 17.0
    setup = Setup(tmp_path / "setup")
    search = run_case.child_command(run_case.parse(setup.argv(kind="test")), "search", 10.0, tmp_path / "s")
    assert _restart_flags(search) == list(run_case.SEARCH_RESTART)
    development = run_case.child_command(run_case.parse(setup.argv()), "search", 10.0, tmp_path / "d")
    assert not [flag for flag in development if flag.startswith("--restart")]


@pytest.mark.parametrize(
    ("body", "klass"),
    [
        ("raise RuntimeError('a text the chain never quotes')\n", "RuntimeError"),
        ("WATCH_F1_MIN = 17.0\n", "ImportError"),  # no overrun_s
        (STAND_IN_LAUNCHER.replace("return True, 2, 10.0, 60.0", "return None"), "TypeError"),
    ],
)
@pytest.mark.parametrize("restart", [None, (42, 30.0)])  # 184.1, item 8 (c)
def test_launcher_figures_that_cannot_be_read_are_a_chain_error_that_quotes_no_output(tmp_path, body, klass, restart):
    root = _stand_in_launcher(tmp_path / "tree", body)
    with pytest.raises(run_case.ChainError) as caught:
        run_case.read_launcher_wait(120.0, 120.0, restart=restart, root=root)
    message = str(caught.value)
    assert message.startswith("the launcher's figures could not be read") and klass in message
    assert "a text the chain never quotes" not in message


@pytest.mark.parametrize("figures", [{}, {"watch_f1_min": -1.0}, {"watch_f1_min": float("nan")}, {"watch_f1_min": float("inf")},
                                     {"watch_f1_min": True}, {"watch_f1_min": "255"}, {"watch_f1_min": None}, None, [255.0]])
def test_a_launcher_figure_that_is_no_number_of_minutes_is_a_chain_error(figures):
    with pytest.raises(run_case.ChainError, match="the launcher's figures give no watch_f1_min"):
        run_case.launcher_minutes(figures, "watch_f1_min")
    assert run_case.launcher_minutes({"watch_f1_min": 255}, "watch_f1_min") == 255.0


RUN_SEARCH = helpers.ROOT / "sketch2sim" / "optim" / "run_search.py"


@pytest.mark.skipif(
    not RUN_SEARCH.is_file(),
    reason="the launcher sketch2sim/optim/run_search.py is not in this tree; each build's suite runs this seam (117.6, item 2 (a))",
)
def test_the_launcher_of_this_tree_gives_the_figures_of_its_f1_watch():
    """117.6, item 2 (a), held against the launcher of this tree: its figures are read in a
    child process at the fixed limit of one evaluation, and it arms F1 for WATCH_F1_MIN plus
    the overrun at its restart figures, as the chain's wait reads them. A launcher that arms
    F1 otherwise fails here, and the chain's wait must follow it."""
    figures = run_case.read_launcher_wait(run_case.fixed_eval_timeout_s(), 300.0)
    assert figures["eval_timeout_s"] == 120.0
    assert run_case.launcher_minutes(figures, "watch_f1_min") > 0 and run_case.launcher_minutes(figures, "overrun_min") > 0
    text = RUN_SEARCH.read_text(encoding="utf-8")
    assert re.search(r"watch\.arm\(\s*60\.0 \* \(WATCH_F1_MIN \+ overrun_min\)", text)
    assert re.search(r"overrun_min = overrun_s\(timeout_s, restart_n, restart_step_s, restart_most_s\) / 60\.0", text)
    pair = (run_case.SEARCH_RESTART_LIMIT, run_case.SEARCH_RESTART_WAIT_STEP_S)  # 180.5, item 4
    at_pair = run_case.read_launcher_wait(run_case.fixed_eval_timeout_s(), 300.0, restart=pair)
    assert at_pair["takes_restarts"] is True and at_pair["restart"][:2] == list(pair)
    assert run_case.launcher_minutes(at_pair, "overrun_min") > run_case.launcher_minutes(figures, "overrun_min")
    for flag in run_case.SEARCH_RESTART[::2]:
        assert f'"{flag}"' in text  # the launcher's parser takes the flag


# ---------------------------------------------------------------- amendment 117, 117.6, item 2 (b): the retry's line


def test_a_retry_whose_line_differs_from_the_stopped_commands_is_refused(tmp_path, capsys):
    """117.6, item 2 (b): a retry takes up the stopped search command's line: its flags but
    --deadline-min, and git status, as run_case_command_search.json holds them. Else it is
    refused (exit 2) before it writes anything, and the refusal names each key that differs."""
    setup = _attempt(tmp_path)
    assert _stop_before_the_search_child(setup, "marker") == run_case.EXIT["hysys_start"]
    before = _tree_bytes(setup.run)
    capsys.readouterr()
    assert _search_only(setup, "--seed", "2", "--solve-budget", "9") == run_case.EXIT["refused"]
    assert (
        "refused: --search-only: the retry's line differs from the stopped search command's record "
        "(run_case_command_search.json) in --solve-budget, --seed: only --deadline-min may differ "
        "(amendment 117, 117.6, item 2 (b))"
    ) in capsys.readouterr().err
    real = run_case.git
    setup.hooks.git = lambda args: " M made_up.py" if list(args)[:1] == ["status"] else real(args)
    assert _search_only(setup) == run_case.EXIT["refused"]
    assert "(run_case_command_search.json) in git_status: only --deadline-min may differ" in capsys.readouterr().err
    assert _tree_bytes(setup.run) == before


def test_a_retry_compares_its_line_like_with_like(tmp_path, monkeypatch):
    """117.6, item 2 (b), like with like: the stopped command's line is parsed as the retry's
    is, so the flags in another order, "--flag=value", a default given (--seed 1) and a
    relative --run-folder make the same line, and the retry runs."""
    setup = _attempt(tmp_path)
    assert _stop_before_the_search_child(setup, "marker") == run_case.EXIT["hysys_start"]
    monkeypatch.chdir(tmp_path)
    case = setup.case
    argv = [
        "--deadline-min=1800", "--search-only", "--seed", "1", "--live-llm", "--agents=on",
        f"--run-folder={os.path.relpath(setup.run, tmp_path)}", "--marker", str(setup.marker),
        "--source-sheet", str(case["source"]), "--answers", str(case["answers"]),
        "--workbook", str(case["workbook"]), "--image", str(case["image"]),
        "--case", "madeup", "--kind", "test",
    ]
    assert run_case.main(argv, hooks=setup.hooks) == 0
    assert [line["child_started"] for line in setup.status() if line["stage"] == "search"] == [False, True]


def test_a_retry_may_change_its_deadline_alone(tmp_path):
    """117.6, item 2 (b): --deadline-min is the one flag that a retry may change (here the
    search line of a development attempt, which takes any deadline; a test's takes 1800)."""
    setup = Setup(tmp_path)
    assert setup.main() == 0
    real = run_case.git
    setup.hooks.git = lambda args: STAND_IN_STATUS if list(args)[:1] == ["status"] else real(args)
    setup.marker_dir.mkdir(parents=True, exist_ok=True)
    other = setup.marker_dir / "HYSYS_IN_USE_other.md"
    other.write_text("in use", encoding="utf-8")
    assert setup.main("--search-only") == run_case.EXIT["hysys_start"]
    other.unlink()
    argv = setup.argv("--search-only")
    argv[argv.index("--deadline-min") + 1] = "2000"
    assert run_case.main(argv, hooks=setup.hooks) == 0
    search = setup.argv_of("search")
    assert float(search[search.index("--deadline-min") + 1]) > 1980  # the retry's own deadline, less the reserve


# ---------------------------------------------------------------- amendment 117, 117.6, item 2 (c): a test's search line


def test_a_tests_search_line_is_refused_without_its_deadline_of_1800(tmp_path, capsys):
    """117.6, item 2 (c): a test's --search-only line takes --deadline-min 1800 (100.2, item
    2, with the numbers of 181.2, item 11: the stage's cap of 1785 and the audit's reserve of
    15), a retry included; with any other, the old 1680 among them, it is refused (exit 2)
    before it writes anything."""
    assert run_case.TEST_SEARCH_DEADLINE_MIN == run_case.STAGE_CAP_MIN["search"] + run_case.RESERVE_MIN == 1800.0
    setup = _attempt(tmp_path)
    before = _tree_bytes(setup.run)
    capsys.readouterr()
    for deadline in ("1500", "1680", "1799", "1800.5"):
        assert _search_only(setup, deadline_min=deadline) == run_case.EXIT["refused"]
        err = capsys.readouterr().err
        assert "refused: a test's --search-only line takes --deadline-min 1800 " in err
        assert f"not {deadline} (amendment 117, 117.6, item 2 (c))" in err
    assert _tree_bytes(setup.run) == before
    assert _stop_before_the_search_child(setup, "marker") == run_case.EXIT["hysys_start"]
    capsys.readouterr()
    assert _search_only(setup, deadline_min="1200") == run_case.EXIT["refused"]  # a retry too
    assert "not 1200 (amendment 117, 117.6, item 2 (c))" in capsys.readouterr().err
    assert _search_only(setup) == 0


# ---------------------------------------------------------------- amendment 117, 117.6, item 2 (d): one command per folder


@pytest.mark.parametrize("folder", ["new", "empty"])
def test_of_two_commands_started_into_one_new_folder_exactly_one_goes_on(tmp_path, monkeypatch, capsys, folder):
    """117.6, item 2 (d), the race stood in for without a second process: both commands pass
    their argument checks while the folder is still new (or empty); the other one (run here
    inside this one's checks) creates run_case_log.jsonl first and runs to its end; this one
    is refused (exit 2) before it writes anything, and starts no child."""
    setup = Setup(tmp_path)
    if folder == "empty":
        setup.run.mkdir(parents=True)
    real = run_case.check_arguments
    other: list[int] = []
    after_other: dict[str, bytes] = {}

    def checks(args, hooks):
        real(args, hooks)
        if not other:  # the command started at the same moment takes the folder first
            other.append(-1)
            other[0] = run_case.main(setup.argv(), hooks=setup.hooks)
            after_other.update(_tree_bytes(setup.run))

    monkeypatch.setattr(run_case, "check_arguments", checks)
    capsys.readouterr()
    assert setup.main() == run_case.EXIT["refused"]
    assert other == [0]
    assert "refused: another command took this run folder first" in capsys.readouterr().err
    assert _tree_bytes(setup.run) == after_other
    assert [line["event"] for line in setup.log()].count("start") == 1
    assert [c["child"] for c in setup.children()].count("checks") == 1


def test_of_two_search_only_lines_started_into_one_folder_exactly_one_goes_on(tmp_path, monkeypatch, capsys):
    """117.6, item 2 (d): a --search-only line takes its folder's lock before it reads the
    folder; the other line, started at the same moment (run here inside this one's checks,
    after this one took the lock), is refused (exit 2) before it writes anything; this one
    goes on, and the search runs once."""
    setup = _attempt(tmp_path)
    real = run_case.check_arguments
    other: list[int] = []
    trees: list[dict[str, bytes]] = []

    def checks(args, hooks):
        real(args, hooks)
        if not other:
            other.append(-1)
            trees.append(_tree_bytes(setup.run))
            other[0] = _search_only(setup)
            trees.append(_tree_bytes(setup.run))

    monkeypatch.setattr(run_case, "check_arguments", checks)
    capsys.readouterr()
    assert _search_only(setup) == 0
    assert other == [run_case.EXIT["refused"]] and trees[0] == trees[1]
    assert "refused: --search-only: another command of this run folder still runs" in capsys.readouterr().err
    assert [c["child"] for c in setup.children()].count("search") == 1
    assert [line["search_only"] for line in setup.log() if line["event"] == "start"] == [False, True]


def test_a_search_only_line_is_refused_while_another_command_holds_its_folder(tmp_path, capsys):
    """117.6, item 2 (d): while another command of the folder holds its lock (stood in for by
    run_case's own hold, which a --search-only line that still runs keeps), a --search-only
    line is refused (exit 2) before it writes anything. The lock is the operating system's: it
    goes with its holder, a crash included (stood in for by its release), and blocks no later
    line."""
    setup = _attempt(tmp_path)
    holder = argparse.Namespace(run_folder=setup.run)
    run_case.hold_run_folder(holder)
    try:
        assert getattr(holder, "folder_hold", None) is not None  # the file system takes the lock
        before = _tree_bytes(setup.run)
        capsys.readouterr()
        assert _search_only(setup) == run_case.EXIT["refused"]
        assert "another command of this run folder still runs" in capsys.readouterr().err
        assert _tree_bytes(setup.run) == before
    finally:
        run_case.release_run_folder(holder)  # as the end of its process does
    assert holder.folder_hold is None
    assert _search_only(setup) == 0


def test_a_search_only_line_is_refused_while_its_attempt_still_runs(tmp_path, capsys):
    """117.6, item 2 (d): a command holds its folder's lock from the moment it creates
    run_case_log.jsonl to its end. A --search-only line started while the attempt still runs,
    here in its audit, after its dry_run ended with exit 0 (so every record that the line
    reads would let it go on), is refused; after the attempt's end it goes on."""
    setup = Setup(tmp_path)
    setup.test_kind()
    early: list[int] = []
    setup.hooks.after_child = lambda child: early.append(_search_only(setup)) if child == "audit" else None
    assert setup.main("--stop-after", "dry_run", kind="test") == 0
    assert early == [run_case.EXIT["refused"]]
    assert "refused: --search-only: another command of this run folder still runs" in capsys.readouterr().err
    setup.hooks.after_child = lambda child: None
    assert _search_only(setup) == 0


# ---------------------------------------------------------------- amendment 117, 117.6, item 3 (i): the verdict's words


def test_a_folder_lock_that_the_file_system_does_not_take_is_logged_and_the_command_goes_on(tmp_path, monkeypatch):
    """117.6, item 2 (d), the review's finding 4: where the file system takes no lock (_lock
    gives None), a command and a --search-only line of its folder go on, and each one's log
    says, after its start line, that it held its folder without the lock."""
    monkeypatch.setattr(run_case, "_lock", lambda fd: None)
    setup = _attempt(tmp_path)
    assert _search_only(setup) == 0
    events = [e["event"] for e in setup.log() if e["event"] in ("start", "folder_lock_unavailable")]
    assert events == ["start", "folder_lock_unavailable", "start", "folder_lock_unavailable"]


def test_a_ctrl_c_while_the_folder_is_let_go_after_the_last_line_keeps_the_exit_code(tmp_path, monkeypatch, capsys):
    """117.6, item 2 (d), the review's finding 6: a Ctrl+C while the command lets its
    folder's lock go, after its last line, does not take the place of its exit code (the end
    of the process lets the lock go as well)."""
    setup = Setup(tmp_path)
    real = run_case.release_run_folder

    def release(args):
        real(args)
        raise KeyboardInterrupt

    monkeypatch.setattr(run_case, "release_run_folder", release)
    capsys.readouterr()
    assert setup.main() == 0
    assert _last_line(capsys)["exit"] == 0


def test_the_verdict_of_a_search_only_line_says_the_folder_counts_as_one_attempt(tmp_path):
    """117.6, item 3 (i): the verdict of a --search-only line, in level.json and in its end
    line, says that the folder counts as one attempt (a search command adds none: 111.5,
    item 1)."""
    setup = _attempt(tmp_path)
    assert "counts as one attempt" not in setup.json("level.json")["attempt"]["why"]
    assert _search_only(setup) == 0
    for attempt in (setup.json("level.json")["attempt"], setup.log()[-1]["attempt"]):
        assert attempt["counts"] is True and "the folder counts as one attempt" in attempt["why"]


# ---------------------------------------------------------------- the handbook's switch --cards (briefs/HANDBOOK_RAG_2026-12-04.md, section 4)


@pytest.mark.parametrize(
    ("cards", "reach"),
    [
        ("basis,a1,reviewer", {"basis": "basis", "reviewer": "reviewer", "search": "a1"}),
        (" reviewer , basis", {"basis": "basis", "reviewer": "reviewer"}),
        ("a1", {"search": "a1"}),
    ],
)
def test_each_name_of_cards_reaches_its_own_child_only(tmp_path, cards, reach):
    """The page, section 4, item 1; amendment 121, 121.4, item 8; 122.2: the chain forwards
    --cards child by child, each child with its own name only: basis to the basis agent,
    reviewer to the reviewer, a1 to the search. No other child gets the flag, and no child
    gets it without one of its own names."""
    setup = Setup(tmp_path, reactions=True)
    assert setup.main("--cards", cards, "--stop-after", "search", agents=True) == 0
    given = {c["child"]: c["argv"] for c in setup.children() if "--cards" in c["argv"]}
    assert {child: argv[argv.index("--cards") + 1] for child, argv in given.items()} == reach
    assert all(argv.count("--cards") == 1 for argv in given.values())


def test_without_cards_no_child_gets_the_switch_and_the_command_record_holds_null(tmp_path):
    """The page, section 4, item 2: left out, the switch names no agent, so every child's
    command line is today's, and run_case_command.json holds "cards": null (121.4, item 1)."""
    setup = Setup(tmp_path, reactions=True)
    assert setup.main("--stop-after", "search", agents=True) == 0
    assert [c["child"] for c in setup.children() if "--cards" in c["argv"]] == []
    assert setup.json("run_case_command.json")["cards"] is None


def test_the_command_record_holds_the_names_of_cards_in_the_switchs_order(tmp_path):
    """121.4, items 1 and 4: run_case_command.json holds the names of --cards in the switch's
    order (basis, a1, reviewer, builder), whatever the order of the line, which it keeps as
    given."""
    setup = Setup(tmp_path)
    assert setup.main("--cards", "reviewer,a1,basis", agents=True) == 0
    record = setup.json("run_case_command.json")
    assert record["cards"] == ["basis", "a1", "reviewer"]
    assert record["argv"][record["argv"].index("--cards") + 1] == "reviewer,a1,basis"


@pytest.mark.parametrize(("extra", "recorded"), [((), None), (("--cards", "reviewer,a1,basis"), ["basis", "a1", "reviewer"])])
def test_a_search_only_line_passes_only_a1_and_its_record_holds_its_cards(tmp_path, extra, recorded):
    """A --search-only line may carry --cards and, by the chain's own rule (no ruling names
    it), name the other agents too; only a1 reaches a child, the search (the page, section 4,
    item 1: each child gets its own names only). run_case_command_search.json holds the line's
    names as run_case_command.json holds the attempt's (121.4, item 1), null without."""
    setup = _attempt(tmp_path)
    before = len(setup.children())
    assert _search_only(setup, *extra) == 0
    children = setup.children()[before:]
    assert [c["child"] for c in children] == ["search", "audit"]
    search, audit = (c["argv"] for c in children)
    assert (search[search.index("--cards") + 1] if "--cards" in search else None) == ("a1" if recorded else None)
    assert "--cards" not in audit
    assert setup.json(run_case.SEARCH_RECORD)["cards"] == recorded
    assert setup.json("run_case_command.json")["cards"] is None  # the attempt's own record


@pytest.mark.parametrize(
    ("cards", "reason"),
    [
        ("builder", "refused: --cards builder: the chain does not forward this name yet"),
        ("basis,builder", "refused: --cards builder: the chain does not forward this name yet"),
        ("basis,made-up-agent", "refused: --cards names no agent of the switch: made-up-agent;"),
        ("a1,basis,a1", "refused: --cards names a1 twice"),
        ("", "refused: --cards holds an empty name"),
        ("basis,,reviewer", "refused: --cards holds an empty name"),
        ("reviewer,", "refused: --cards holds an empty name"),
    ],
)
def test_the_refusals_of_cards_come_before_anything_is_written(tmp_path, capsys, cards, reason):
    """The page, section 4, item 1: the chain refuses (exit 2), before it writes anything, a
    name that is not one of the four, a name given twice, an empty list or name; and builder,
    which it does not forward yet (122.2: B-S1's flag on stage loop is in no build), with a
    refusal that says why."""
    setup = Setup(tmp_path)
    assert setup.main("--cards", cards, agents=True) == run_case.EXIT["refused"]
    err = capsys.readouterr().err
    assert reason in err
    assert ("B-S1's flag on python -m sketch2sim.optim.spec_loop" in err) is cards.endswith("builder")
    assert not setup.run.exists()


@pytest.mark.parametrize("flags", [(), ("--live-llm",), ("--agents", "off", "--live-llm")])
def test_cards_without_the_agents_on_and_the_live_switch_is_refused_before_anything_is_written(tmp_path, capsys, flags):
    """As the open-book switches are refused without --agents on: the cards go to the agents'
    live calls, so --cards needs --agents on --live-llm (exit 2, nothing written)."""
    setup = Setup(tmp_path)
    assert setup.main("--cards", "basis", *flags) == run_case.EXIT["refused"]
    assert "refused: --cards needs --agents on --live-llm" in capsys.readouterr().err
    assert not setup.run.exists()


def test_a_retry_takes_up_the_cards_of_the_stopped_search_command(tmp_path, capsys):
    """117.6, item 2 (b): --cards is one of the flags that a retry takes up from the stopped
    search command's record, compared as parsed: the same names in another order make the
    same line; other names, or none, are refused (exit 2) before anything is written."""
    setup = _attempt(tmp_path)
    other = setup.marker_dir / "HYSYS_IN_USE_other.md"
    setup.marker_dir.mkdir(parents=True, exist_ok=True)
    other.write_text("in use", encoding="utf-8")
    assert _search_only(setup, "--cards", "reviewer,a1") == run_case.EXIT["hysys_start"]  # stopped before its child
    other.unlink()
    before = _tree_bytes(setup.run)
    capsys.readouterr()
    for extra in (("--cards", "a1"), ()):
        assert _search_only(setup, *extra) == run_case.EXIT["refused"]
        assert "(run_case_command_search.json) in --cards: only --deadline-min may differ" in capsys.readouterr().err
    assert _tree_bytes(setup.run) == before
    assert _search_only(setup, "--cards", "a1, reviewer") == 0
    search = setup.argv_of("search")
    assert search[search.index("--cards") + 1] == "a1"


# ---------------------------------------------------------------- the handbook's cards in prompt_audit.txt (the page, section 6, item 5; 121.4, item 5)


STAND_IN_HANDBOOK = (
    "raise RuntimeError('the chain reads this module as text and never runs it')\n"
    "BLOCK_HEADING = (\n"
    "    'Made-up cards (general rules in plain words, each named by its card_id;'\n"
    "    ' no value of this case):'\n"
    ")\n"
    "RELATED_HEADING: str = 'Related made-up cards, for context only:'\n"
    "BLOCK_END = 'End of the made-up cards.'\n"
)
"""A made-up handbook tool module: the three lines of a card block, under the names of K-S1's
module (one an implicit concatenation, one annotated), after a line that fails if it runs."""
CARD_HEADING = "Made-up cards (general rules in plain words, each named by its card_id; no value of this case):"
CARD_RELATED = "Related made-up cards, for context only:"
CARD_END = "End of the made-up cards."

STAND_IN_CARD_FILES = {
    "handbook_sources.csv": (
        "source,locator_prefix,rules_in_the_book,cards,left_out,note\n"
        "A Made-Up Handbook of Design (1999),Table 9.9,3,2,1,made up\n"
    ),
    "handbook_cards.csv": (
        "card_id,unit_kind,topic,text,quantity,unit,low,high,typical,source,locator,marker\n"
        'k07,vessel,hold-up,a made-up rule,time,min,5,10,,Another Made-Up Book (2001),"Fig. 8.8, note 3",DEFAULT\n'
    ),
    "handbook_left_out.csv": (
        "source,locator,reason\n"
        'A Made-Up Handbook of Design (1999),"Table 9.9, rule 7, p. 98",a made-up reason\n'
    ),
    "handbook_heuristics.csv": (
        "row_id,unit_kind,slot,quantity,unit,low,high,typical,source,locator,marker\n"
        'h01,column,stages,count,,10,20,15,A Made-Up Handbook of Design (1999),"Table 9.9, rule 2, p. 99",DEFAULT\n'
    ),
}
"""Made-up card files: made-up book titles and locators, in the columns of K-S2's files and
of A1's rows."""

CARDS = "hits inside a card block, listed apart: "


def _stand_in_cards(root: Path, module: str | None = STAND_IN_HANDBOOK, files: dict[str, str | bytes] | None = None) -> Path:
    """A made-up tree that holds only what the prompt audit reads of the handbook's cards:
    sketch2sim/optim/agents/handbook.py (``module``; none when None) and the card files
    ``files`` (STAND_IN_CARD_FILES when None)."""
    agents = root / "sketch2sim" / "optim" / "agents"
    agents.mkdir(parents=True)
    if module is not None:
        (agents / "handbook.py").write_text(module, encoding="utf-8")
    for name, body in (STAND_IN_CARD_FILES if files is None else files).items():
        if isinstance(body, bytes):
            (agents / name).write_bytes(body)
        else:
            (agents / name).write_text(body, encoding="utf-8")
    return root


def _audit_cards(tmp_path: Path, root: Path, prompt: str | None, *lines: dict, files: dict[str, str] | None = None) -> list[str]:
    """The audit's lines for made-up source lines, one logged prompt (a line of
    agents/llm_calls.jsonl; none when None) and the made-up run files ``files`` (by their path
    in the run folder), with the handbook's cards of the made-up tree at ``root``."""
    folder = tmp_path / "run"
    written = dict(files or {})
    if prompt is not None:
        written["agents/llm_calls.jsonl"] = json.dumps({"prompt": prompt}) + "\n"
    for rel, text in written.items():
        (folder / rel).parent.mkdir(parents=True, exist_ok=True)
        (folder / rel).write_text(text, encoding="utf-8")
    return run_case.prompt_audit({"values": list(lines)}, folder, {}, root=root)


def test_hits_inside_a_card_block_are_listed_apart_keep_their_marks_and_count(tmp_path):
    """The page, section 6, item 5; 121.4, item 5: a card block runs from BLOCK_HEADING or
    RELATED_HEADING to the next BLOCK_END of the handbook tool's module, read from its text
    (which never runs: its first line would fail). A sheet's value inside a block is listed
    apart from the prompt's other hits, keeps its mark and counts toward the result; a
    heading with no last line after it starts no block."""
    root = _stand_in_cards(tmp_path / "tree", files={})
    prompt = "\n".join([
        "the made-up cooler takes 41 kW",
        CARD_HEADING,
        '{"card_id": "k07", "text": "a made-up duty of 41 kW, at a feed of 47 C"}',
        CARD_END,
        CARD_RELATED,
        '{"card_id": "k08", "text": "41 kW again, in a related card"}',
        CARD_END,
        CARD_HEADING,
        "a heading with no last line after it: 41 kW here is prompt text",
    ])
    lines = _audit_cards(tmp_path, root, prompt, _line("z1", "comparison only", 41, "kW"),
                         _line("z2", "comparison only", 47, "kW"), _line("s1", "specification", 47, "C"))
    assert ("card blocks: 2, each from BLOCK_HEADING or RELATED_HEADING to the next BLOCK_END of "
            "sketch2sim/optim/agents/handbook.py") in lines
    assert _block(lines, PROMPTS) == ["  z1: agents/llm_calls.jsonl: 2"]
    assert _block(lines, CARDS) == ["  z1: agents/llm_calls.jsonl: 2", "  z2: agents/llm_calls.jsonl: 1 (also a value of the sheet)"]
    assert f"{CARDS}2" in lines and "hits: 3" in lines and "hits not also a value of the sheet: 2" in lines
    assert _result(lines) == "result: HITS, listed above"


def test_a_card_block_in_a_harness_records_prompt_is_found_in_the_form_that_the_harness_writes(tmp_path):
    """The review of the cards' build, L4a: the harness writes a call's prompt into its record
    agents/<agent>_<call_id>.json, under transcript.tries[].user_prompt, and into
    agents/llm_calls.jsonl only its SHA-256. A card block in that prompt is found as in any
    prompt: a value inside it is listed apart from the prompt's other hits."""
    root = _stand_in_cards(tmp_path / "tree", files={})
    prompt = "\n".join([
        "the units and streams of the made-up case: a cooler of 41 kW",
        CARD_HEADING,
        '{"card_id": "k07", "text": "a made-up duty of 41 kW"}',
        CARD_END,
    ])
    record = helpers.harness_record("basis", "c9", prompt, '{"package": "made-up"}')
    logged = {"call_id": "c9", "agent": "basis", "try": 1, "outcome": "accepted", "user_prompt_sha256": record["prompt_sha256"]}
    lines = _audit_cards(tmp_path, root, None, _line("z1", "comparison only", 41, "kW"), files={
        "agents/basis_c9.json": json.dumps(record),
        "agents/llm_calls.jsonl": json.dumps(logged) + "\n",
    })
    assert ("card blocks: 1, each from BLOCK_HEADING or RELATED_HEADING to the next BLOCK_END of "
            "sketch2sim/optim/agents/handbook.py") in lines
    assert _block(lines, PROMPTS) == ["  z1: agents/basis_c9.json: 1"]
    assert _block(lines, CARDS) == ["  z1: agents/basis_c9.json: 1"]
    assert _result(lines) == "result: HITS, listed above"


def test_a_hit_inside_a_card_block_of_the_readers_answer_or_the_forks_script_stays_apart(tmp_path):
    """The page's "listed apart from other prompt text" (section 6, item 5) splits a prompt's
    hits only, and amendment 21A, 21A.6, item 8 keeps the drawing reader's answer and the
    fork's script apart (the review of the cards' build, L2): a hit there stays with the hits
    reported apart, on one line with the part's other hits, inside a card block too."""
    root = _stand_in_cards(tmp_path / "tree", files={})
    block = [CARD_HEADING, "a made-up card: 41 kW", CARD_END]
    lines = _audit_cards(tmp_path, root, None, _line("z1", "comparison only", 41, "kW"), files={
        "agents/reader_r1.json": _reader("\n".join(["41 kW", *block])),
        "fork/outputs/build.py": "\n".join(["e9.Duty.SetValue(41, 'kW')", *(f"# {line}" for line in block)]) + "\n",
    })
    assert ("card blocks: 2, each from BLOCK_HEADING or RELATED_HEADING to the next BLOCK_END of "
            "sketch2sim/optim/agents/handbook.py") in lines
    assert _block(lines, APART) == ["  z1: agents/reader_r1.json, answer: 2", "  z1: fork/outputs/build.py: 2"]
    assert f"{PROMPTS}0" in lines and f"{CARDS}0" in lines and "hits: 2" in lines
    assert _result(lines) == "result: HITS, listed above"


def test_a_book_title_or_a_locator_of_the_card_files_is_a_hit_named_by_file_column_and_row(tmp_path):
    """The page, section 6, item 5: a book title or a locator found in a prompt is a hit. Each
    text of the columns source, locator and locator_prefix of the card files is searched as
    plain text; a hit is named by the file, the column and the row where the text stands first
    (its card_id or row_id, else the row's number), never by its text; it takes no mark,
    counts, and inside a card block is listed with that block's hits. The whole locator
    counts, not its table's prefix as well (the review of the cards' build, L3)."""
    root = _stand_in_cards(tmp_path / "tree")
    prompt = "\n".join([
        "as A Made-Up Handbook of Design (1999) puts it in Table 9.9, rule 2, p. 99",
        CARD_HEADING,
        '{"card_id": "k07", "text": "a made-up rule, after Fig. 8.8, note 3"}',
        CARD_END,
    ])
    lines = _audit_cards(tmp_path, root, prompt)
    assert "book titles and locators of the card files under sketch2sim/optim/agents/, searched as plain text: 6" in lines
    for name in STAND_IN_CARD_FILES:
        assert f"  {name}: rows 1, book titles 1, locators 1" in lines
    assert _block(lines, PROMPTS) == [
        "  handbook_heuristics.csv:locator of row_id h01: agents/llm_calls.jsonl: 1",
        "  handbook_sources.csv:source of row 1: agents/llm_calls.jsonl: 1",
    ]
    assert _block(lines, CARDS) == ["  handbook_cards.csv:locator of card_id k07: agents/llm_calls.jsonl: 1"]
    assert "hits: 3" in lines and "hits not also a value of the sheet and not printed on the drawing: 3" in lines
    assert _result(lines) == "result: HITS, listed above"
    text = "\n".join(lines)
    for words in ("Made-Up Handbook", "Made-Up Book", "Table 9.9", "Fig. 8.8", "p. 99", "p. 98"):
        assert words not in text, words


def test_a_locator_counts_once_where_a_longer_one_begins_and_never_inside_a_longer_number(tmp_path):
    """The review of the cards' build, L3: a text that ends in a digit is found only where no
    digit, and no dot or comma before a digit, follows it, so a table's number inside a longer
    number is no hit; and where a longer listed text begins at the same place, only it counts
    there, so a whole locator gives one hit line, not a second one for its table's prefix."""
    root = _stand_in_cards(tmp_path / "tree")
    whole = _audit_cards(tmp_path / "whole", root, "the made-up rule of Table 9.9, rule 2, p. 99, and no other")
    assert _block(whole, PROMPTS) == ["  handbook_heuristics.csv:locator of row_id h01: agents/llm_calls.jsonl: 1"]
    longer = _audit_cards(tmp_path / "longer", root, "Table 9.95 and Table 9.9.4 are other made-up tables; Table 9.9 is ours")
    assert _block(longer, PROMPTS) == ["  handbook_sources.csv:locator_prefix of row 1: agents/llm_calls.jsonl: 1"]
    assert "hits: 1" in whole and "hits: 1" in longer


def test_a_book_title_or_a_locator_outside_a_harness_records_transcript_is_a_hit(tmp_path):
    """Amendment 121, 121.4, item 5 (the review of the cards' build, M1): K-S1's
    Retrieval.record holds no book and no locator because the prompt audit reads every
    agents/*.json, so the book titles and locators are searched in every string of a harness
    record, also outside its transcript (its retrievals, value, errors): a part of its own,
    "<file>, outside the transcript", which no other search reads, so a sheet's value there is
    no hit. That part of the drawing reader's record is apart: its answer stands there too."""
    root = _stand_in_cards(tmp_path / "tree")
    record = helpers.harness_record(
        "basis", "c9", "a made-up prompt that shows no card", "{}", cards=["basis"],
        retrievals={"column.stage_count": {"mode": "exact_only", "ids": ["k07"], "note": "after Fig. 8.8, note 3"}},
        value={"duty": "41 kW"},
    )
    reader = helpers.harness_record("reader", "r1", "list every value printed on the made-up drawing", "{}",
                                    value={"note": "see A Made-Up Handbook of Design (1999)"})
    lines = _audit_cards(tmp_path, root, None, _line("z1", "comparison only", 41, "kW"), files={
        "agents/basis_c9.json": json.dumps(record),
        "agents/reader_r1.json": json.dumps(reader),
    })
    assert _block(lines, PROMPTS) == ["  handbook_cards.csv:locator of card_id k07: agents/basis_c9.json, outside the transcript: 1"]
    assert _block(lines, APART) == ["  handbook_sources.csv:source of row 1: agents/reader_r1.json, outside the transcript: 1"]
    assert not [line for line in lines if line.startswith("  z1: ")]  # a sheet's value is searched in the transcript alone
    assert "hits: 2" in lines and _result(lines) == "result: HITS, listed above"


def test_a_locator_in_an_errors_cause_or_in_the_vector_cache_takes_the_records_mark_and_does_not_count(tmp_path):
    """Amendment 160, 160.2, item 3 (c), on amendment 150, 150.4, item 1 (a) and amendment 151,
    151.1: a locator of the card files found in an error's cause (key error_cause of a line of
    llm_calls.jsonl) or in the vector cache (agents/handbook_vectors.json) is a hit of that
    record, as any hit there: it takes the record's mark, stands under the record's heading,
    named by file, column and row, never by its text, and does not count, so the result is "no
    hit that is not" and the two records' marks."""
    root = _stand_in_cards(tmp_path / "tree")
    try_line = {"call_id": "c1", "agent": "A3", "try": 1, "outcome": "llm_error", "error_class": "APIConnectionError",
                "error_cause": {"class": "ConnectError", "text": "made-up refusal after Fig. 8.8, note 3"}}
    cache = {"cards_sha256": "ab" * 32, "model": "made-up model", "text_form": "made-up form after Fig. 8.8, note 3"}
    lines = _audit_cards(tmp_path, root, None, files={
        "agents/llm_calls.jsonl": json.dumps(try_line) + "\n",
        "agents/handbook_vectors.json": json.dumps(cache),
    })
    assert _block(lines, CAUSES) == [
        "  handbook_cards.csv:locator of card_id k07: agents/llm_calls.jsonl, the errors' causes: 1 (in an error's cause)",
    ]
    assert _block(lines, VECTOR) == [
        "  handbook_cards.csv:locator of card_id k07: agents/handbook_vectors.json, the vector cache: 1 (in the vector cache)",
    ]
    assert f"{PROMPTS}0" in lines and f"{CARDS}0" in lines and f"{APART}0" in lines and "hits: 0" in lines
    assert "hits not also a value of the sheet and not printed on the drawing: 0" in lines
    assert _result(lines) == "result: no hit that is not in an error's cause or in the vector cache"
    assert "Fig. 8.8" not in "\n".join(lines)


@pytest.mark.parametrize(
    ("module", "why"),
    [
        (None, "sketch2sim/optim/agents/handbook.py is not in this tree"),
        (
            "BLOCK_HEADING = 'a'\nRELATED_HEADING = 'b'\nBLOCK_END = ' '.join(['made', 'up'])\n",
            "BLOCK_END of sketch2sim/optim/agents/handbook.py: no literal string that is not empty at the module's top level",
        ),
        ("def made_up(:\n", "sketch2sim/optim/agents/handbook.py cannot be read (SyntaxError)"),
    ],
)
def test_a_tree_without_the_tool_or_the_card_files_says_so_and_audits_as_before(tmp_path, module, why):
    """The page, section 6, item 5: where the module is missing, or a line of a card block
    cannot be read from its text, one line says so and no part is taken as a card block; a
    card file that is missing or cannot be read is said so and skipped; the hits and the
    result are those of an audit without the cards."""
    root = _stand_in_cards(tmp_path / "tree", module, files={"handbook_heuristics.csv": b"\xff\xfe not a text of UTF-8\n"})
    prompt = "\n".join(["the made-up cooler takes 41 kW", CARD_HEADING, "a made-up card: 41 kW", CARD_END])
    lines = _audit_cards(tmp_path, root, prompt, _line("z1", "comparison only", 41, "kW"))
    assert f"card blocks: not read ({why}), so no part is taken as a card block" in lines
    assert "book titles and locators of the card files under sketch2sim/optim/agents/, searched as plain text: 0" in lines
    for name in ("handbook_sources.csv", "handbook_cards.csv", "handbook_left_out.csv"):
        assert f"  {name}: not in this tree, skipped" in lines
    assert "  handbook_heuristics.csv: cannot be read (UnicodeDecodeError), skipped" in lines
    assert _block(lines, PROMPTS) == ["  z1: agents/llm_calls.jsonl: 2"]
    assert f"{CARDS}0" in lines and "hits: 1" in lines
    assert _result(lines) == "result: HITS, listed above"


# ---------------------------------------------------------------- amendment 217, 217.2, item 9: the switch --search-nets


def _search_line(setup: Setup, *extra: str, kind: str = "development") -> list[str]:
    """The search child's line that child_command gives on the setup's line with ``extra``
    (the agents on and the live switch), at a made-up search folder and 10 minutes."""
    args = run_case.parse(setup.argv(*extra, kind=kind, agents=True))
    return run_case.child_command(args, "search", 10.0, setup.run / "search" / "20261207T000000Z-madeup")


def _case_study_line_2(setup: Setup, *extra: str) -> int:
    """Line 2 of a case study (217.2, item 5 (e)) after its line 1 in the setup's folder: the
    development attempt's --search-only line with ``extra``, the agents on and the live switch,
    at --deadline-min 1800; git status read as STAND_IN_STATUS, as after an attempt."""
    real = run_case.git
    setup.hooks.git = lambda args: STAND_IN_STATUS if list(args)[:1] == ["status"] else real(args)
    argv = setup.argv("--search-only", *extra, agents=True)
    argv[argv.index("--deadline-min") + 1] = "1800"
    return run_case.main(argv, hooks=setup.hooks)


def test_search_nets_test_gives_a_development_search_line_the_four_flags_of_a_tests_line(tmp_path):
    """217.2, item 9 (b): with --search-nets test a development case's search line carries
    TEST_A4_CAPS and SEARCH_RESTART exactly as a test's line does, at the same places (after the
    fixed flags, before the profile's flags): the two lines are the same line. The case study's
    two lines: line 1 (--stop-after dry_run) runs no search and records the switch; line 2
    (--search-only) gives its search child the four flags and values at those places, and its
    record holds the switch."""
    setup = Setup(tmp_path)
    profile = ("--solve-budget", "7", "--morris-r", "2")
    switched = _search_line(setup, "--search-nets", "test", *profile)
    assert switched == _search_line(setup, *profile, kind="test")
    assert _a4_caps(switched) == list(run_case.TEST_A4_CAPS) and _restart_flags(switched) == list(run_case.SEARCH_RESTART)
    assert switched.index("--restart-wait-step-s") < switched.index("--solve-budget")
    assert setup.main("--stop-after", "dry_run", "--search-nets", "test", agents=True) == 0
    assert "search" not in {c["child"] for c in setup.children()}
    assert setup.json("run_case_command.json")["search_nets"] == "test"
    assert _case_study_line_2(setup, "--search-nets", "test", "--solve-budget", "7") == 0
    s = setup.argv_of("search")
    assert _a4_caps(s) == list(run_case.TEST_A4_CAPS) and _restart_flags(s) == list(run_case.SEARCH_RESTART)
    assert s.index("--restart-limit") > s.index("--a4-wall-cap-s") > max(i for i, flag in enumerate(s) if flag == "--optimizer")
    assert s.index("--restart-wait-step-s") < s.index("--solve-budget")
    record = setup.json(run_case.SEARCH_RECORD)
    assert record["search_nets"] == "test" and "--search-nets" in record["argv"]


def test_search_nets_kind_builds_every_search_line_as_at_4a2554f(tmp_path):
    """217.2, item 9 (a): without the switch, and with --search-nets kind (the default), the
    search line is the one of 4a2554f, written out here: a development case's line carries
    neither net, a test's both; search_restart gives the pair to a test's line alone. The test
    prints the search child's line without the switch and with --search-nets test."""
    setup = Setup(tmp_path)
    py, marker, workbook = sys.executable, str(setup.marker), str(setup.case["workbook"])
    development = [
        py, "-m", "sketch2sim.optim.run_search", "--base", str(setup.run / "base"), "--workbook", workbook,
        "--run-folder", str(setup.run / "search" / "20261207T000000Z-madeup"), "--arm", "engine", "--seed", "1",
        "--deadline-min", "10", "--verify-front", "--marker", marker, "--stream", "C-R", "--agents", "on", "--live-llm",
        "--optimizer", "stopping.hv_window=1000", "--optimizer", "eval_timeout_s=120",
    ]
    test = [*development, "--a4-max-calls", "30", "--a4-wall-cap-s", "1000", "--restart-limit", "42", "--restart-wait-step-s", "30"]
    for kind, want, pair in (("development", development, None), ("test", test, (42, 30.0))):
        for extra in ((), ("--search-nets", "kind")):
            assert run_case.parse(setup.argv(*extra, kind=kind, agents=True)).search_nets == "kind"
            assert _search_line(setup, *extra, kind=kind) == want, (kind, extra)
            assert run_case.search_restart(run_case.parse(setup.argv(*extra, kind=kind, agents=True))) == pair
    switched = _search_line(setup, "--search-nets", "test")
    assert switched == test
    print("\nthe search child's line without the switch:", subprocess.list2cmdline(_search_line(setup)))
    print("the search child's line with --search-nets test:", subprocess.list2cmdline(switched))


def test_search_nets_on_a_line_that_never_reaches_the_search_is_recorded_and_changes_nothing(tmp_path):
    """217.2, item 9 (d) and (f): on line 1 (--stop-after dry_run) the switch changes no
    child's line, no stage and no least deadline; the command's record holds it (key
    "search_nets" and the command line), and "kind" where it is left out."""
    setup = Setup(tmp_path)
    s_run = setup.run / "search" / "20261207T000000Z-madeup"
    plain = run_case.parse(setup.argv("--stop-after", "dry_run", agents=True))
    switched = run_case.parse(setup.argv("--stop-after", "dry_run", "--search-nets", "test", agents=True))
    for child in run_case.CHILD_MODULE:
        if child != "search":
            assert run_case.child_command(switched, child, 10.0, s_run) == run_case.child_command(plain, child, 10.0, s_run), child
    assert run_case.planned_stages(switched) == run_case.planned_stages(plain)
    assert run_case.least_deadline_min(switched) == run_case.least_deadline_min(plain) == 460.0
    assert setup.main("--stop-after", "dry_run", "--search-nets", "test", agents=True) == 0
    assert [line["stage"] for line in setup.status()] == DEVELOPMENT
    record = setup.json("run_case_command.json")
    assert record["search_nets"] == "test" and record["argv"][-2:] == ["--search-nets", "test"]
    other = Setup(tmp_path / "plain")
    assert other.main(agents=True) == 0
    assert other.json("run_case_command.json")["search_nets"] == "kind"


@pytest.mark.parametrize(
    "kind, flags, reason",
    [
        ("test", (), "refused: --search-nets test is for a development case only"),
        ("development", (), "refused: --search-nets test needs --agents on --live-llm"),
        ("development", ("--live-llm",), "refused: --search-nets test needs --agents on --live-llm"),
        ("development", ("--agents", "off", "--live-llm"), "refused: --search-nets test needs --agents on --live-llm"),
    ],
)
def test_search_nets_test_is_refused_with_a_test_and_without_the_agents_on_and_the_live_switch(tmp_path, capsys, kind, flags, reason):
    """217.2, item 9 (c): --search-nets test is refused (exit 2) before anything is written
    with --kind test (a test's line carries the nets by its kind) and on a line without
    --agents on --live-llm (the launcher refuses A4's caps without A4's observer)."""
    setup = Setup(tmp_path)
    setup.test_kind()
    assert setup.main("--search-nets", "test", *flags, kind=kind) == run_case.EXIT["refused"]
    assert reason in capsys.readouterr().err
    assert not setup.run.exists()


def test_search_nets_test_waits_for_the_search_child_as_a_tests_line_does(tmp_path):
    """217.2, item 9 (b): with the switch search_restart gives the pair, so the chain asks the
    launcher's figures at it and waits for the search child as for a test's: the same figures,
    the same source and the same wait for the cold verification. So on the case study's line 2
    (after its line 1) and on a development line through search, each with the switch."""

    def reader(asked: list):
        def figures(eval_timeout_s, timeout_s, restart=None):
            asked.append(restart)
            overrun = 0.025 if restart is None else 0.05
            return {"watch_f1_min": 0.05, "overrun_min": overrun, "eval_timeout_s": eval_timeout_s, "restart": [*(restart or (3, 0.0)), 120.0]}

        return figures

    asked_test: list = []
    asked_study: list = []
    asked_through: list = []
    test = _attempt(tmp_path / "test", verify_wait_s=None, launcher_reader=reader(asked_test))
    assert _search_only(test) == 0
    study = Setup(tmp_path / "study", verify_wait_s=None, launcher_reader=reader(asked_study))
    assert study.main("--stop-after", "dry_run", "--search-nets", "test", agents=True) == 0
    assert _case_study_line_2(study, "--search-nets", "test") == 0
    through = Setup(tmp_path / "through", verify_wait_s=None, launcher_reader=reader(asked_through))
    assert through.main("--stop-after", "search", "--search-nets", "test", agents=True) == 0
    pair = (run_case.SEARCH_RESTART_LIMIT, run_case.SEARCH_RESTART_WAIT_STEP_S)
    assert asked_test == asked_study == asked_through == [pair]
    keys = ("verify_s", "watch_f1_min", "overrun_min", "eval_timeout_s", "restart", "source")
    waits = [[e for e in setup.log() if e["event"] == "search_wait"][-1] for setup in (test, study, through)]
    for wait in waits[1:]:
        assert {key: wait[key] for key in keys} == {key: waits[0][key] for key in keys}
    assert "SEARCH_RESTART" in waits[1]["source"] and waits[1]["verify_s"] == pytest.approx(6.0)
    lines = [[line for line in setup.status() if line["stage"] == "search"][-1] for setup in (test, study, through)]
    assert lines[1]["verify_wait_s"] == lines[2]["verify_wait_s"] == lines[0]["verify_wait_s"] == pytest.approx(6.0)
    assert run_case.search_restart(run_case.parse(study.argv("--search-nets", "test", agents=True))) == pair
    for setup in (study, through):  # the search child's line carries the nets beside the wait (220.7's review, point 3 (b))
        assert _a4_caps(setup.argv_of("search")) == list(run_case.TEST_A4_CAPS)
        assert _restart_flags(setup.argv_of("search")) == list(run_case.SEARCH_RESTART)


@pytest.mark.parametrize("first, second", [("test", "kind"), ("kind", "test")])
def test_search_nets_line_2_with_another_value_than_its_line_1_is_refused(tmp_path, capsys, first, second):
    """The advising session's order after amendment 218 (amendment 220, 220.7), on 217.2, item 9 (d)
    and (e): line 2 (--search-only) must carry the --search-nets of its attempt's line 1, as
    that line's own record gives it. Line 1 at test and line 2 at kind (or without the flag)
    is refused, and line 1 at kind and line 2 at test too (exit 2, nothing written); with the
    same value line 2 runs, its search with the nets or without them as line 1 named."""
    setup = Setup(tmp_path)
    assert setup.main("--stop-after", "dry_run", "--search-nets", first, agents=True) == 0
    before = _tree_bytes(setup.run)
    capsys.readouterr()
    refused = [("--search-nets", second)] + ([()] if first == "test" else [])
    for extra in refused:
        assert _case_study_line_2(setup, *extra) == run_case.EXIT["refused"]
        err = capsys.readouterr().err
        assert (
            f"refused: --search-only: --search-nets {second} differs from the attempt's line (run_case_command.json: "
            f"--search-nets {first}); give the same value"
        ) in err
    assert _tree_bytes(setup.run) == before
    assert "search" not in {c["child"] for c in setup.children()}
    assert _case_study_line_2(setup, "--search-nets", first) == 0
    s = setup.argv_of("search")
    assert bool(_a4_caps(s)) is bool(_restart_flags(s)) is (first == "test")


@pytest.mark.parametrize("first, second", [(("--search-nets", "kind"), ()), ((), ("--search-nets", "kind"))], ids=["kind-then-none", "none-then-kind"])
def test_search_nets_line_2_passes_where_both_lines_mean_the_default_in_different_forms(tmp_path, first, second):
    """Amendment 220, 220.7: line 2 is held against line 1 by the value as parsed, so a line 1
    with --search-nets kind and a line 2 without the flag, or the other way round, both mean the
    default: line 2 runs, its search carries no net, and its record holds kind."""
    setup = Setup(tmp_path)
    assert setup.main("--stop-after", "dry_run", *first, agents=True) == 0
    assert _case_study_line_2(setup, *second) == 0
    s = setup.argv_of("search")
    assert not _a4_caps(s) and not _restart_flags(s)
    assert setup.json(run_case.SEARCH_RECORD)["search_nets"] == "kind"


def test_search_nets_a_folder_of_another_commit_is_refused_for_its_commit_first(tmp_path, capsys):
    """Amendment 220, 220.7 (the review of 5ba17f6, point 2): check_search_only holds the switch
    against line 1 only after the commit, so a run folder of another commit is refused for that
    reason first, even where its line 1 named another --search-nets."""
    setup = Setup(tmp_path)
    assert setup.main("--stop-after", "dry_run", "--search-nets", "test", agents=True) == 0
    edit_json(setup.run / "run_case_command.json", lambda record: record.update(commit="0" * 40))
    capsys.readouterr()
    assert _case_study_line_2(setup) == run_case.EXIT["refused"]
    err = capsys.readouterr().err
    assert "refused: --search-only: the attempt ran at another commit" in err and "--search-nets" not in err


def test_search_nets_line_2_is_refused_where_its_attempts_line_does_not_parse(tmp_path, capsys):
    """Amendment 220, 220.7 (the order after amendment 218): where the attempt's recorded command line
    cannot be parsed, its --search-nets cannot be held against line 2's, so line 2 is refused
    (exit 2) before anything is written."""
    setup = Setup(tmp_path)
    assert setup.main("--stop-after", "dry_run", agents=True) == 0
    edit_json(setup.run / "run_case_command.json", lambda record: record.update(argv=["--kind"]))
    before = _tree_bytes(setup.run)
    capsys.readouterr()
    assert _case_study_line_2(setup) == run_case.EXIT["refused"]
    assert "refused: --search-only: the attempt's command line (run_case_command.json) does not parse" in capsys.readouterr().err
    assert _tree_bytes(setup.run) == before


def test_search_nets_the_launchers_parser_takes_a_development_search_line_with_the_switch(tmp_path):
    """The seam of the reader's note (the order after amendment 218): the launcher's own argparse
    parser, read from the text of its module (c_r_helpers.read_parser; nothing of it runs),
    takes a development case's search line with --search-nets test in its fullest form, the
    four added flags among it, as test_each_real_child_takes_the_command_line_that_the_chain_gives_it
    shows for the other lines."""
    relative = run_case.CHILD_MODULE["search"]
    path = helpers.ROOT / relative
    if not path.is_file():
        pytest.skip(f"{relative} is not in this tree; each build's suite runs this seam")
    parser = helpers.read_parser(path.read_text(encoding="utf-8"))
    if not parser:
        pytest.skip(f"no argparse parser can be read from the text of {relative}")
    setup = Setup(tmp_path, reactions=True)
    switched = run_case.parse(setup.argv(
        "--solve-budget", "10", "--morris-r", "2", "--backbone-evals", "3", "--variables", str(tmp_path / "variables.json"),
        "--cards", "a1", "--search-nets", "test", agents=True,
    ))
    lean_argv = setup.argv(kind="test", agents=False)
    at = lean_argv.index("--reactions")
    leanest = run_case.parse(lean_argv[:at] + lean_argv[at + 2:])
    search_run = setup.run / "search" / "20261207T000000Z-madeup"
    line = run_case.child_command(switched, "search", 10.0, search_run)
    assert _a4_caps(line) == list(run_case.TEST_A4_CAPS) and _restart_flags(line) == list(run_case.SEARCH_RESTART)
    problems = helpers.command_problems(parser, line, run_case.child_command(leanest, "search", 10.0, search_run))
    assert not problems, f"{relative}: {'; '.join(problems)} (the chain's line: {' '.join(line[1:])})"


@pytest.mark.parametrize("stopped, retry", [("test", "kind"), ("kind", "test")])
def test_search_nets_a_retry_with_another_value_of_the_switch_is_refused(tmp_path, capsys, stopped, retry):
    """217.2, item 9 (e), with 117.6, item 2 (b): the switch is one of the flags that a retry
    takes up from the stopped search command's record (only --deadline-min is free,
    RETRY_FREE): a retry with the other value, or without the flag where the stopped command
    gave test, is refused (exit 2) before anything is written; with the same value it runs."""
    setup = Setup(tmp_path)
    switch = ("--search-nets", stopped)
    assert setup.main("--stop-after", "dry_run", *switch, agents=True) == 0
    real = run_case.git
    setup.hooks.git = lambda args: STAND_IN_STATUS if list(args)[:1] == ["status"] else real(args)
    other = setup.marker_dir / "HYSYS_IN_USE_other.md"
    setup.marker_dir.mkdir(parents=True, exist_ok=True)
    other.write_text("in use", encoding="utf-8")
    assert setup.main("--search-only", *switch, agents=True) == run_case.EXIT["hysys_start"]  # stopped before its child
    assert "search" not in {c["child"] for c in setup.children()}
    other.unlink()
    before = _tree_bytes(setup.run)
    capsys.readouterr()
    refused = [("--search-nets", retry)] + ([()] if stopped == "test" else [])
    for extra in refused:
        assert setup.main("--search-only", *extra, agents=True) == run_case.EXIT["refused"]
        assert "(run_case_command_search.json) in --search-nets: only --deadline-min may differ" in capsys.readouterr().err
    assert _tree_bytes(setup.run) == before
    assert setup.main("--search-only", *switch, agents=True) == 0
    assert (setup.run / "search_stopped_1" / run_case.SEARCH_RECORD).is_file()  # a retry
    s = setup.argv_of("search")
    assert bool(_a4_caps(s)) is bool(_restart_flags(s)) is (stopped == "test")


def test_search_nets_the_texts_of_the_module_say_what_the_switch_does():
    """217.2, item 9 (g): the usage block, the passage on the chain's wait for the search child
    and the docstrings of SEARCH_RESTART, TEST_A4_CAPS and search_restart say what the switch
    does and cite amendment 217; the rehearsal stays for a line without the switch, and a
    development case's --search-only line with --search-nets test is a case study's search line."""
    doc = run_case.__doc__
    flat = " ".join(doc.split())
    assert "--search-nets" in flat and "amendment 217, 217.2, item 9" in flat
    assert "never a run of record, on a line without --search-nets test" in flat
    assert "a development case's --search-only line with --search-nets test is the search line of a case study" in flat
    wait = " ".join(doc.split("\nThe search child's wait (", 1)[1].split("\nThe least --deadline-min", 1)[0].split())  # the passage alone
    assert "--search-nets test" in wait and "217" in wait
    assert "--search-nets test" in run_case.search_restart.__doc__ and "217" in run_case.search_restart.__doc__
    text = helpers.RUN_CASE.read_text(encoding="utf-8")
    for name in ("SEARCH_RESTART", "TEST_A4_CAPS"):
        docstring = " ".join(text.split(f"\n{name}: tuple[str, ...] = ", 1)[1].split('"""', 2)[1].split())
        assert "--search-nets test" in docstring and "217" in docstring, name
