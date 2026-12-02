"""The check command of a run of record (A-S1, step 7 part 3) on stand-in run folders.

Every file is written here in the formats the launcher, B-S2's harness and A-S3's
observer write (record names of amendment 6); B-S2's and A-S3's code is replaced by the
stand-in seams below. No HYSYS, no model, no number of a test case.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from sketch2sim.optim import paper_log
from sketch2sim.optim import record_check as rc

MODEL = "model-standin"
PINS = {
    "A1": {"effort": "high", "max_output_tokens": 32000, "deadline_s": 600.0},
    "A2": {"effort": "medium", "max_output_tokens": 32000, "deadline_s": 300.0},
    "A3": {"effort": "high", "max_output_tokens": 32000, "deadline_s": 600.0},
    "A4": {"effort": "low", "max_output_tokens": 16000, "deadline_s": 120.0},
}
COMMIT = "c" * 40
CRASH_ROW = 30


def write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=1), encoding="utf-8")


def write_lines(path: Path, lines) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(x) + "\n" for x in lines), encoding="utf-8")


def read_lines(path: Path):
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x]


def summarize(agents: Path) -> dict:
    """A stand-in of B-S2's ``summarize``: the counts the check compares."""
    tries = read_lines(agents / rc.CALLS_FILE) if (agents / rc.CALLS_FILE).is_file() else []
    records = [
        record
        for p in sorted(agents.glob("*.json"))
        if (record := json.loads(p.read_text(encoding="utf-8"))).get("format") == rc.RECORD_FORMAT
    ]
    per = {}
    for agent in sorted({t["agent"] for t in tries} | {r["agent"] for r in records}):
        mine = [t for t in tries if t["agent"] == agent]
        recs = [r for r in records if r["agent"] == agent]
        per[agent] = {
            "calls": len({t["call_id"] for t in mine}),
            "tries": len(mine),
            "accepted_on_try": {
                str(n): sum(1 for t in mine if t["outcome"] == "accepted" and t["try"] == n)
                for n in (1, 2, 3)
            },
            "fallbacks": {
                "rejected_3": sum(
                    1 for r in recs if r["source"] == "fallback" and r["fallback_reason"] == "rejected_3"
                ),
                "llm_error": sum(
                    1 for r in recs if r["source"] == "fallback" and r["fallback_reason"] == "llm_error"
                ),
            },
            "tokens": {"total": 10 * len(mine)},
            "latency_s": {"median": 1.0 if mine else None, "max": 1.0 if mine else None},
        }
    return {"agents": per, "totals": {"calls": sum(a["calls"] for a in per.values())}}


class Git:
    """git's answers about the commit: pushed, and the tag absent unless set."""

    def __init__(self, *, pushed=True, tag=None):
        self.pushed, self.tag = pushed, tag
        self.asked = []

    def __call__(self, args):
        self.asked.append(list(args))
        if args[:2] == ["branch", "-r"]:
            return (0, "  origin/sprint/a-s1-launcher\n") if self.pushed else (0, "")
        if args[0] == "rev-parse":
            return (0, "t" * 40) if self.tag is not None else (1, "")
        if args[0] == "merge-base":
            return (0, "") if self.tag == "holds" else (1, "")
        raise AssertionError(args)


def a4_lines(*, failing=()):
    return [(f"A4 line {n}", n not in failing, "stand-in") for n in range(1, 7)]


def seams(**changes):
    values = dict(
        check_a4=lambda search, run_folder=None: a4_lines(),
        a3_recheck=lambda search, rows, base_case_id: [],
        summarize=summarize,
        configured_model=lambda: MODEL,
        pins=PINS,
    )
    values.update(changes)
    return rc.Seams(**values)


class Record:
    """A stand-in run folder of a run of record that passes every item."""

    def __init__(self, tmp_path: Path):
        self.run = tmp_path / "runs" / "cs4_min_1"
        self.search = self.run / "search" / ("s" * 64)
        self.agents = self.run / "agents"
        self.write()

    # the parts, each rewritable by a test
    def launcher(self):
        return {
            "arm": "engine",
            "seed": 1,
            "agents": True,
            "live_llm": True,
            "try_of_record": True,
            "deadline_min": 240.0,
            "costing": "screening",
            "verify_front": True,
            "plain_base_sha256": "p" * 64,
            "base_sha256": rc.RECORD_BASE_SHA256,
            "code_commit": COMMIT,
            "code_dirty": False,
            "overrides": [
                {"path": "run.run_name", "provenance": "launcher:--run-folder"},
                {"path": "optimizer.seed", "provenance": "launcher:--seed"},
            ],
            "crash_drill": {"after_rows": CRASH_ROW - 1, "budget": 150},
        }

    def write(self):
        variables = {
            "variables": [
                {"id": "x1", "opposed_by": ["capex_MUSD"], "provenance": "llm:A1"},
                {"id": "x2", "opposed_by": ["opex_MUSD_y"], "provenance": "llm:A1"},
                {"id": "x3", "opposed_by": [], "provenance": "llm:A1"},
            ],
            "structural_tier": [],
        }
        write_json(self.run / "variables.json", variables)
        digest = hashlib.sha256((self.run / "variables.json").read_bytes()).hexdigest()
        write_json(
            self.run / "run_manifest.json",
            {
                "invocations": [
                    {
                        "run_id": "r1",
                        "base_case_id": "cs4-0123456789abcdef",
                        "ended": "done: engine search, stop solve_budget",
                        "launcher": self.launcher(),
                    }
                ]
            },
        )
        write_json(
            self.run / "settings_resolved.json",
            {"optimizer": {"solve_budget": {"value": 150}, "morris_r": {"value": 4}}},
        )
        # the agents' files
        calls = {agent: f"{agent.lower()}-call" for agent in rc.AGENTS}
        write_json(
            self.agents / rc.PIN_FILE,
            {
                "format": rc.PIN_FORMAT,
                "agents": {
                    a: {"model": MODEL, **PINS[a], "harness_version": "b-s2-1", "live": True}
                    for a in rc.AGENTS
                },
            },
        )
        write_lines(
            self.agents / rc.CALLS_FILE,
            [
                {
                    "call_id": calls[a],
                    "agent": a,
                    "try": 1,
                    "requested_model": MODEL,
                    "reasoning_effort": PINS[a]["effort"],
                    "max_output_tokens": PINS[a]["max_output_tokens"],
                    "outcome": "accepted",
                    "stripped_params": [],
                    "live": True,
                }
                for a in rc.AGENTS
            ],
        )
        values = {"A1": variables, "A2": {"kept": ["x1", "x2"]}, "A3": {"recommended_eval_id": 40}}
        for n, agent in enumerate(rc.AGENTS):
            write_json(
                self.agents / f"{agent}_{calls[agent]}.json",
                {
                    "format": rc.RECORD_FORMAT,
                    "agent": agent,
                    "call_id": calls[agent],
                    "started_utc": f"2026-12-04T10:0{n}:00Z",
                    "source": "llm",
                    "fallback_reason": None,
                    "value": values.get(agent, {"action": "continue"}),
                },
            )
        write_json(
            self.agents / rc.A1_INPUT,
            {"path": "skeleton", "variables": [
                {"id": "x1", "held": False, "base_value": 1.0},
                {"id": "x2", "held": False, "base_value": 2.0},
                {"id": "x3", "held": True, "base_value": 3.0},
            ]},
        )
        write_json(self.agents / rc.AGENT_SUMMARY, summarize(self.agents))
        # the search folder
        rows = [{"eval_id": 1, "origin": "base"}]
        for origin, count in (("screening", 12), ("init", 7), ("backbone", 15), ("densify", 15)):
            rows += [{"origin": origin} for _ in range(count)]
        for n, row in enumerate(rows, 1):
            row["eval_id"] = n
            row["gate"] = {"status": "ok"}
            row["metrics"] = {"capex_MUSD": 1.0 + n, "opex_MUSD_y": 2.0, "co2e_kg_t": 3.0}
        rows[CRASH_ROW - 1]["gate"] = {"status": "failed", "failure_label": "com_error"}
        rows[CRASH_ROW - 1]["g1_events"] = [
            {"event": "crash"}, {"event": "restart", "outcome": "reopened", "pid": 200}
        ]
        write_lines(self.search / "evaluations.jsonl", rows)
        write_json(
            self.search / "search.json",
            {
                "stop_rule": "solve_budget",
                "e4": {"source": "llm", "rules": {"kept": "A2: stand-in", "a2_call_id": calls["A2"]}},
            },
        )
        write_lines(
            self.search / paper_log.PAPER_LEDGER,
            [{"eval_id": r["eval_id"], "variables_sha256": digest} for r in rows],
        )
        write_json(
            self.search / paper_log.PAPER_SUMMARY,
            {
                "exit": 0,
                "front": {"verification": "verified_front", "verified_points": 3},
                "light_gate": {"marker_removed": True, "changed": []},
            },
        )
        write_json(
            self.search / rc.FRONT_FILE,
            {"points": [{"eval_id": 40, "verified": True}, {"eval_id": 41, "verified": False}]},
        )
        write_json(
            self.search / rc.A3_FILE,
            {"agent": "A3", "source": "llm", "call_id": calls["A3"], "answer": {"recommended_eval_id": 40}},
        )
        for name in rc.F2_FILES:
            (self.search / name).write_text("stand-in\n", encoding="utf-8")
        write_lines(
            self.search / "a4_events.jsonl",
            [
                {"event": "crash_drill", "pid": 100, "before_eval_id": CRASH_ROW},
                {"event": "trigger", "trigger_id": "t1", "kind": "crash", "eval_ids": [CRASH_ROW], "at_eval_id": CRASH_ROW},
                {"event": "decision", "trigger_id": "t1", "kind": "crash", "call_id": calls["A4"], "source": "llm", "fallback_reason": None, "action": "continue"},
                {"event": "applied", "trigger_id": "t1", "kind": "crash"},
                {"event": "outcome", "trigger_id": "t1", "kind": "crash"},
            ],
        )
        write_json(
            self.search / rc.A4_SUMMARY,
            {"format": "a-s3-a4-summary-1", "fallbacks_by_kind_and_reason": {}, "errors_by_kind": {}, "not_asked": {}, "not_decided": {}},
        )
        write_lines(
            self.run / "work" / "r1" / rc.SESSION_LOG,
            [
                {"event": "start", "pid": 100},
                {"event": "restart", "pid": 100},
                {"event": "start", "pid": 200},
                {"event": "exit", "pid": 200},
            ],
        )

    def edit(self, relative: str, change) -> None:
        path = self.run / relative
        data = json.loads(path.read_text(encoding="utf-8"))
        change(data)
        write_json(path, data)

    def edit_lines(self, relative: str, change) -> None:
        path = self.run / relative
        lines = read_lines(path)
        change(lines)
        write_lines(path, lines)

    def check(self, **kwargs):
        kwargs.setdefault("seams", seams())
        kwargs.setdefault("git", Git())
        return rc.check(self.run, **kwargs)


def statuses(result):
    return {item["item"]: item["status"] for item in result["items"]}


def details(result, number):
    return " | ".join(result["items"][number - 1]["details"])


def test_a_run_of_record_passes_every_item_with_the_tag_pending(tmp_path):
    record = Record(tmp_path)
    result = record.check()
    assert statuses(result) == {1: "tag pending", **{n: "pass" for n in range(2, 9)}}, result
    assert result["passed"] is True
    assert result["llm_calls_sha256"] == hashlib.sha256(
        (record.agents / rc.CALLS_FILE).read_bytes()
    ).hexdigest()
    assert "4 call ids linked" in details(result, 2)


def test_the_tag_holds_the_commit_or_fails_item_1(tmp_path):
    record = Record(tmp_path)
    assert statuses(record.check(git=Git(tag="holds")))[1] == "pass"
    result = record.check(git=Git(tag="elsewhere"))
    assert statuses(result)[1] == "fail" and "does not hold commit" in details(result, 1)
    result = record.check(git=Git(pushed=False))
    assert statuses(result)[1] == "fail" and "not pushed" in details(result, 1)


def manifest_change(change):
    def apply(data):
        change(data["invocations"][0])

    return "run_manifest.json", apply


ITEM_DAMAGES = {
    "a dirty tree": (1, *manifest_change(lambda e: e["launcher"].update(code_dirty=True)), "code_dirty"),
    "seed 2": (1, *manifest_change(lambda e: e["launcher"].update(seed=2)), "seed is 2"),
    "agents off": (1, *manifest_change(lambda e: e["launcher"].update(agents=False)), "agents is False"),
    "no drill": (1, *manifest_change(lambda e: e["launcher"].update(crash_drill=None)), "no --crash-drill-after"),
    "a budget override": (
        1,
        *manifest_change(lambda e: e["launcher"]["overrides"].append({"provenance": "launcher:--solve-budget"})),
        "overrides beyond",
    ),
    "another base": (1, *manifest_change(lambda e: e["launcher"].update(base_sha256="0" * 64)), "base_sha256"),
    "a short deadline": (1, *manifest_change(lambda e: e["launcher"].update(deadline_min=60.0)), "deadline_min"),
    "not done": (1, *manifest_change(lambda e: e.update(ended="stop: wall deadline reached")), "not done"),
    "a smaller budget": (
        1,
        "settings_resolved.json",
        lambda d: d["optimizer"]["solve_budget"].update(value=80),
        "solve_budget is 80",
    ),
    "a stale summary": (
        2,
        "agents/summary.json",
        lambda d: d["agents"]["A1"].update(tries=2),
        "differs from the counts",
    ),
    "a pin of another model": (
        2,
        "agents/model_pin.json",
        lambda d: d["agents"]["A2"].update(model="another"),
        "pinned model 'another'",
    ),
    "A1 not from the model": (
        3,
        "agents/A1_a1-call.json",
        lambda d: d.update(source="fallback"),
        "not llm",
    ),
    "a bound in A1's input": (
        3,
        "agents/a1_input.json",
        lambda d: d["variables"][0].update(lower=0.0),
        "holds the keys ['lower']",
    ),
    "a held variable searched": (
        3,
        "variables.json",
        lambda d: d["variables"][2].update(opposed_by=["capex_MUSD"]),
        "held in the skeleton but not held now: ['x3']",
    ),
    "e4 by the default": (
        4,
        "search/" + "s" * 64 + "/search.json",
        lambda d: d["e4"].update(source="default"),
        "e4.source is 'default'",
    ),
    "e4 with another A2 call": (
        4,
        "search/" + "s" * 64 + "/search.json",
        lambda d: d["e4"]["rules"].update(a2_call_id="other"),
        "a2_call_id",
    ),
    "A3 fell back": (5, "search/" + "s" * 64 + "/a3_tradeoff.json", lambda d: d.update(source="fallback"), "not llm"),
    "an unverified recommendation": (
        5,
        "search/" + "s" * 64 + "/a3_tradeoff.json",
        lambda d: d["answer"].update(recommended_eval_id=41),
        "not a verified point",
    ),
    "F1 not verified": (
        7,
        "search/" + "s" * 64 + "/paper_summary.json",
        lambda d: d["front"].update(verification="verification_required"),
        "F1: 'verification_required'",
    ),
    "a protected file changed": (
        7,
        "search/" + "s" * 64 + "/paper_summary.json",
        lambda d: d["light_gate"].update(changed=["oracle.hsc"]),
        "protected files changed",
    ),
    "no stop rule": (
        7,
        "search/" + "s" * 64 + "/search.json",
        lambda d: d.update(stop_rule=None),
        "engine stop rule",
    ),
    "an A2 fallback counted": (
        8,
        "agents/summary.json",
        lambda d: d["agents"]["A2"]["fallbacks"].update(rejected_3=1),
        "A2 has 1 fallback",
    ),
}


@pytest.mark.parametrize("damage", sorted(ITEM_DAMAGES))
def test_each_damage_fails_its_item(tmp_path, damage):
    number, relative, change, words = ITEM_DAMAGES[damage]
    record = Record(tmp_path)
    record.edit(relative, change)
    result = record.check()
    assert statuses(result)[number] == "fail", (damage, result["items"][number - 1])
    assert words in details(result, number)
    assert result["passed"] is False


def test_the_call_log_and_its_links(tmp_path):
    record = Record(tmp_path)
    record.edit_lines("agents/llm_calls.jsonl", lambda lines: lines[0].update(live=False))
    result = record.check()
    assert statuses(result)[2] == "fail"
    assert "A1 call a1-call try 1: not live" in details(result, 2)
    assert "A1 call a1-call: no accepted live try" in details(result, 2)

    record = Record(tmp_path / "b")
    record.edit_lines("agents/llm_calls.jsonl", lambda lines: lines[1].update(stripped_params=["reasoning"]))
    assert "accepted with stripped_params" in details(record.check(), 2)

    record = Record(tmp_path / "c")  # a second A1 call in the log
    record.edit_lines(
        "agents/llm_calls.jsonl", lambda lines: lines.append({**lines[0], "call_id": "a1-again"})
    )
    assert "2 call ids of A1, not one" in details(record.check(), 2)

    record = Record(tmp_path / "d")  # A4's decision names a call with no accepted try
    record.edit_lines(
        "search/" + "s" * 64 + "/a4_events.jsonl",
        lambda lines: lines[2].update(call_id="a4-missing"),
    )
    assert "A4 call a4-missing: no accepted live try" in details(record.check(), 2)


def test_a4s_lines_and_its_decision_at_the_crash(tmp_path):
    record = Record(tmp_path)
    result = record.check(seams=seams(check_a4=lambda search, run_folder=None: a4_lines(failing=(4,))))
    assert statuses(result)[6] == "fail" and "A4 line 4" in details(result, 6)

    record.edit_lines(
        "search/" + "s" * 64 + "/a4_events.jsonl",
        lambda lines: lines[2].update(source="fallback", fallback_reason="llm_error"),
    )
    result = record.check()
    assert statuses(result)[8] == "fail" and "a fallback (llm_error)" in details(result, 8)


def test_the_search_rows_and_the_session_log(tmp_path):
    record = Record(tmp_path)
    record.edit_lines(
        "search/" + "s" * 64 + "/evaluations.jsonl",
        lambda rows: rows.__setitem__(slice(None), [r for r in rows if r["origin"] != "densify"]),
    )
    result = record.check()
    assert "no rows in the phase(s) densify" in details(result, 7)

    record = Record(tmp_path / "b")
    record.edit_lines(f"work/r1/{rc.SESSION_LOG}", lambda lines: lines.pop())  # no exit of 200
    assert "HYSYS process(es) [200] of the run have no end" in details(record.check(), 7)

    record = Record(tmp_path / "c")
    for name in rc.F2_FILES[:1]:
        (record.search / name).unlink()
    assert "F2: report.md missing" in details(record.check(), 7)


def test_a_missing_file_fails_its_item_by_name(tmp_path):
    record = Record(tmp_path)
    (record.search / rc.A3_FILE).unlink()  # A3 did not run
    result = record.check()
    assert statuses(result)[5] == "fail" and details(result, 5) == "a3_tradeoff.json is missing"


def test_a3s_recheck_runs_on_the_stored_answer(tmp_path):
    record = Record(tmp_path)
    seen = {}

    def recheck(search, rows, base_case_id):
        seen.update(search=search, rows=len(rows), base_case_id=base_case_id)
        return ["the tables changed since A3 answered"]

    result = record.check(seams=seams(a3_recheck=recheck))
    assert statuses(result)[5] == "fail" and "the tables changed" in details(result, 5)
    assert seen == {"search": record.search, "rows": 50, "base_case_id": "cs4-0123456789abcdef"}


def test_a_resume_must_be_the_same_command(tmp_path):
    record = Record(tmp_path)

    def resume(data):
        first = data["invocations"][0]
        data["invocations"].insert(0, {**first, "run_id": "r0", "ended": "stop: wall deadline reached (240.0 min); resumable"})
        data["invocations"][1] = {**first, "launcher": {**first["launcher"], "code_commit": "d" * 40}}

    record.edit("run_manifest.json", resume)
    result = record.check()
    assert statuses(result)[1] == "fail"
    assert "not the same command: code_commit differ" in details(result, 1)
    assert "2 commits" in details(result, 1)


def test_the_command_line_writes_record_check_json(tmp_path, monkeypatch, capsys):
    record = Record(tmp_path)
    monkeypatch.setattr(rc, "default_seams", seams)
    monkeypatch.setattr(rc, "git_runner", lambda root: Git(tag="holds"))
    assert rc.main([str(record.run), "--fork-root", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "item 1 (one command, one folder, one commit): PASS" in out
    assert "run of record: YES" in out
    stored = json.loads((record.run / rc.OUTPUT).read_text(encoding="utf-8"))
    assert stored["format"] == rc.FORMAT and stored["passed"] is True
    assert [i["status"] for i in stored["items"]] == ["pass"] * 8

    record.edit("search/" + "s" * 64 + "/search.json", lambda d: d.update(stop_rule=None))
    assert rc.main([str(record.run), "--fork-root", str(tmp_path)]) == 1
    assert "run of record: NO (a step)" in capsys.readouterr().out


def test_a_folder_that_is_not_a_run_folder_is_exit_2(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rc, "default_seams", seams)
    assert rc.main([str(tmp_path)]) == 2
    assert "no run_manifest.json" in capsys.readouterr().out


def test_without_the_other_streams_modules_the_check_is_refused(tmp_path, monkeypatch):
    import sys

    monkeypatch.setitem(sys.modules, "sketch2sim.optim.agents", None)
    with pytest.raises(rc.RecordCheckError, match="not on this tree"):
        rc.default_seams()
