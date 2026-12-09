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
        a1_table_ids=frozenset,
    )
    values.update(changes)
    return rc.Seams(**values)


class Record:
    def __init__(self, tmp_path: Path):
        self.run = tmp_path / "runs" / "cs4_min_1"
        self.search = self.run / "search" / ("s" * 64)
        self.agents = self.run / "agents"
        self.write()

    def launcher(self):
        return {
            "arm": "engine",
            "seed": 1,
            "agents": True,
            "live_llm": True,
            "try_of_record": True,
            "deadline_min": 1190.0,
            "costing": "screening",
            "verify_front": True,
            "plain_base_sha256": "p" * 64,
            "base_sha256": "b" * 64,
            "code_commit": COMMIT,
            "code_dirty": False,
            "overrides": [
                {"path": "run.run_name", "provenance": "launcher:--run-folder"},
                {"path": "optimizer.seed", "provenance": "launcher:--seed"},
                {"path": "optimizer.sobol_factor", "workbook": 2, "launcher": 13,
                 "provenance": rc.INIT_RULE_PROVENANCE},
            ],
            rc.INIT_RULE_KEY: {
                "searched": 2, "start": 2, "value": 13, "by": "rule", "stored": False,
                "pairs_needed": 42, "pairs_floor": 42,
            },
            "crash_drill": {"after_rows": CRASH_ROW - 1, "given": "init2", "budget": 150},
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
            {
                "run": {"run_name": {"value": "standin_run", "provenance": "launcher:--run-folder"}},
                "optimizer": {
                    "solve_budget": {"value": 150, "provenance": "workbook:optimizer.solve_budget"},
                    "morris_r": {"value": 4, "provenance": "workbook:optimizer.morris_r"},
                    "sobol_factor": {"value": 13, "provenance": rc.INIT_RULE_PROVENANCE},
                    "seed": {"value": 1, "provenance": "launcher:--seed"},
                },
            },
        )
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
        kwargs.setdefault("git_bytes", getattr(kwargs["git"], "blob", None))
        return rc.check(self.run, **kwargs)


def statuses(result):
    return {item["item"]: item["status"] for item in result["items"]}


def details(result, number):
    return " | ".join(result["items"][number - 1]["details"])


def test_a_run_of_record_passes_every_item_with_the_tag_pending(tmp_path):
    record = Record(tmp_path)
    result = record.check()
    assert statuses(result) == {1: "tag pending", **{n: "pass" for n in range(2, 9)}}, result
    assert [link["link"] for link in result["links"]] == ["chain"] and result["passed"] is False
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
    "a drill row given as a number": (
        1,
        *manifest_change(lambda e: e["launcher"]["crash_drill"].update(given=CRASH_ROW - 1)),
        "invocation 1: crash_drill.given is 29, not 'init2'",
    ),
    "a drill planned by a launcher before init2": (
        1,
        *manifest_change(lambda e: e["launcher"]["crash_drill"].pop("given")),
        "invocation 1: crash_drill.given is None, not 'init2'",
    ),
    "not a try of record": (
        1,
        *manifest_change(lambda e: e["launcher"].update(try_of_record=False)),
        "invocation 1: try_of_record is False, not True",
    ),
    "a budget override": (
        1,
        *manifest_change(lambda e: e["launcher"]["overrides"].append({"provenance": "launcher:--solve-budget"})),
        "overrides beyond",
    ),
    "a short deadline": (1, *manifest_change(lambda e: e["launcher"].update(deadline_min=60.0)), "deadline_min"),
    "not done": (1, *manifest_change(lambda e: e.update(ended="stop: wall deadline reached")), "not done"),
    "a budget set by the launcher": (
        1,
        "settings_resolved.json",
        lambda d: d["optimizer"]["solve_budget"].update(value=80, provenance="launcher:--solve-budget"),
        "optimizer.solve_budget was set by the launcher (launcher:--solve-budget), not by the run's workbook",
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


def test_item_1_asks_the_drill_for_the_launcher_s_own_word():
    from . import a_s1_helpers as h

    rs = h.launcher()
    assert rc.RECORD_DRILL == rs.DRILL_INIT2 == "init2"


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

    record = Record(tmp_path / "c")
    record.edit_lines(
        "agents/llm_calls.jsonl", lambda lines: lines.append({**lines[0], "call_id": "a1-again"})
    )
    assert "2 call ids of A1, not one" in details(record.check(), 2)

    record = Record(tmp_path / "d")
    record.edit_lines(
        "search/" + "s" * 64 + "/a4_events.jsonl",
        lambda lines: lines[2].update(call_id="a4-missing"),
    )
    assert "A4 call a4-missing: no accepted live try" in details(record.check(), 2)


def test_a4s_withheld_actions_change_no_item(tmp_path):
    record = Record(tmp_path)
    withheld = {
        "event": "action_withheld", "trigger_id": "t2", "kind": "cluster", "action": "stop",
        "reason": "stop is withheld in the last phase", "phase": "densify", "phase_now": "densify",
    }
    record.edit_lines(
        "search/" + "s" * 64 + "/a4_events.jsonl",
        lambda lines: lines.extend([
            {"event": "trigger", "trigger_id": "t2", "kind": "cluster", "eval_ids": [40, 41, 42], "at_eval_id": 42},
            withheld,
            {"event": "decision", "trigger_id": "t2", "kind": "cluster", "call_id": "a4-t2", "source": "llm",
             "fallback_reason": None, "action": "continue"},
        ]),
    )
    record.edit("search/" + "s" * 64 + "/" + rc.A4_SUMMARY, lambda data: data.update(withheld={"cluster: stop": 1}))
    result = record.check()
    assert statuses(result) == {1: "tag pending", **{n: "pass" for n in range(2, 9)}}, result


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


def test_the_crash_decision_is_the_trigger_at_the_drill_s_row(tmp_path):
    events = "search/" + "s" * 64 + "/a4_events.jsonl"
    late = CRASH_ROW + 2
    window = [CRASH_ROW, CRASH_ROW + 1, late]

    record = Record(tmp_path / "a")
    record.edit_lines(events, lambda lines: lines[1].update(eval_ids=window, at_eval_id=late))
    result = record.check()
    assert statuses(result)[8] == "fail", result
    assert f"no crash trigger at the drill's row {CRASH_ROW}" in details(result, 8), result

    record = Record(tmp_path / "b")
    natural = [
        {"event": "trigger", "trigger_id": "t0", "kind": "crash", "eval_ids": window, "at_eval_id": late},
        {"event": "decision", "trigger_id": "t0", "kind": "crash", "call_id": "a4-t0", "source": "fallback",
         "fallback_reason": "llm_error", "action": "continue"},
    ]

    def natural_first(lines):
        lines[1:1] = natural

    record.edit_lines(events, natural_first)
    result = record.check()
    assert statuses(result)[8] == "pass", result
    assert "A4 at the crash trigger" not in details(result, 8), result

    record = Record(tmp_path / "c")

    def at_row_one(lines):
        lines[0]["before_eval_id"] = True
        lines[1].update(eval_ids=[1], at_eval_id=1)

    record.edit_lines(events, at_row_one)
    result = record.check()
    assert statuses(result)[8] == "fail", result
    assert "before_eval_id is True, not a whole number" in details(result, 8), result

def test_item_8_prints_the_search_runs_handbook_retrievals_beside_the_fallbacks(tmp_path):
    record = Record(tmp_path)
    assert "handbook retrievals" not in details(record.check(), 8)
    lines = [
        {"seq": 1, "agent": "a1", "mode": "exact_only"},
        {"seq": 2, "agent": "a1", "mode": "exact_only"},
        {"seq": 3, "agent": "a1", "mode": "embedding"},
    ]
    (record.agents / "handbook_log.jsonl").write_text(
        "".join(json.dumps(x) + "\n" for x in lines) + "{\n", encoding="utf-8"
    )
    result = record.check()
    assert statuses(result)[8] == "pass", result
    assert (
        "handbook retrievals of the search run (agents/handbook_log.jsonl): "
        "a1 3 (embedding 1, exact_only 2); 1 line(s) not readable"
    ) in details(result, 8)

    record = Record(tmp_path / "switched")
    record.edit("run_manifest.json", lambda data: data["invocations"][0]["launcher"].update(cards=["a1"]))
    result = record.check()
    assert statuses(result)[8] == "pass", result
    assert (
        "handbook retrievals of the search run (agents/handbook_log.jsonl): none, no log"
    ) in details(result, 8)


def test_item_8_counts_the_on_calls_without_a_retrieval_and_the_shown_ids_in_a_justification(
    tmp_path,
):
    record = Record(tmp_path)
    text = details(record.check(), 8)
    assert "with cards on" not in text and "card ids shown to A1" not in text
    head = (
        "calls with cards on whose record holds no retrieval (retrievals.seqs [] and an "
        "error_class)"
    )
    shown = "card ids shown to A1 that a justification of variables.json names"

    def a1_retrievals(**retrievals):
        record.edit(
            "agents/A1_a1-call.json",
            lambda d: d.update(cards=["a1"], retrievals={"mode": "exact_only", **retrievals}),
        )

    a1_retrievals(seqs=[], ids=[], error_class="FileNotFoundError")
    result = record.check()
    assert statuses(result)[8] == "pass", details(result, 8)
    assert f"{head}: A1 1 (FileNotFoundError 1); 1 call(s) with cards on in all" in details(result, 8)
    assert f"{shown}: 0 of 0" in details(result, 8)

    a1_retrievals(seqs=[1, 2], ids=["hb-0001", "hb-0002", "hb-0001"], mode="embedding")

    def justified(data):
        data["variables"][0]["justification"] = "the bed's limit, as hb-0002 gives it"

    record.edit("variables.json", justified)
    record.edit("agents/A1_a1-call.json", lambda d: justified(d["value"]))
    digest = hashlib.sha256((record.run / "variables.json").read_bytes()).hexdigest()
    record.edit_lines(
        f"search/{'s' * 64}/{paper_log.PAPER_LEDGER}",
        lambda lines: [line.update(variables_sha256=digest) for line in lines],
    )
    result = record.check()
    assert statuses(result)[8] == "pass", details(result, 8)
    assert f"{head}: none of 1" in details(result, 8)
    assert f"{shown}: 1 of 2 (hb-0002)" in details(result, 8)

    a1_retrievals(seqs=[3], ids=["hb-1"], mode="embedding")

    def justified_12(data):
        data["variables"][0]["justification"] = "the bed's limit, as hb-12 gives it"

    record.edit("variables.json", justified_12)
    record.edit("agents/A1_a1-call.json", lambda d: justified_12(d["value"]))
    digest = hashlib.sha256((record.run / "variables.json").read_bytes()).hexdigest()
    record.edit_lines(
        f"search/{'s' * 64}/{paper_log.PAPER_LEDGER}",
        lambda lines: [line.update(variables_sha256=digest) for line in lines],
    )
    result = record.check()
    assert statuses(result)[8] == "pass", details(result, 8)
    assert f"{shown}: 0 of 1" in details(result, 8), details(result, 8)


def test_item_8_leaves_the_tables_rows_out_of_the_shown_ids_and_says_where_it_cannot_read_it(
    tmp_path,
):
    record = Record(tmp_path)
    shown = "card ids shown to A1 that a justification of variables.json names"

    def justified(data):
        data["variables"][0]["justification"] = "TW-01 and hb-0002 give the bed's limit"

    record.edit(
        "agents/A1_a1-call.json",
        lambda d: d.update(
            cards=["a1"],
            retrievals={"mode": "embedding", "seqs": [1], "ids": ["hb-0001", "TW-01", "hb-0002"]},
        ),
    )
    record.edit("variables.json", justified)
    record.edit("agents/A1_a1-call.json", lambda d: justified(d["value"]))
    digest = hashlib.sha256((record.run / "variables.json").read_bytes()).hexdigest()
    record.edit_lines(
        f"search/{'s' * 64}/{paper_log.PAPER_LEDGER}",
        lambda lines: [line.update(variables_sha256=digest) for line in lines],
    )
    result = record.check(seams=seams(a1_table_ids=lambda: frozenset({"TW-01", "VL-01"})))
    assert statuses(result)[8] == "pass", details(result, 8)
    assert (
        f"{shown}: 1 of 2 (hb-0002); the table's rows left out: 1 of the 3 shown"
        in details(result, 8)
    ), details(result, 8)

    def unreadable():
        raise FileNotFoundError("no handbook_heuristics.csv on this tree")

    result = record.check(seams=seams(a1_table_ids=unreadable))
    assert statuses(result)[8] == "pass", details(result, 8)
    text = details(result, 8)
    assert (
        f"{shown}: no figure, as the table of A1's rows cannot be read (FileNotFoundError: no "
        "handbook_heuristics.csv on this tree; 134.4, item 1)"
    ) in text, text
    assert f"{shown}: 1 of" not in text


WHOLE_ID_CASES = [
    ("as MU-S1 gives it", True),
    ("(MU-S1), as given", True),
    ("as given by MU-S1.", True),
    ("as MU-S10 gives it", False),
    ("as MU-S1-b gives it", False),
    ("as XMU-S1 gives it", False),
    ("as x-MU-S1 gives it", False),
    ("as MU-S1a gives it", False),
    ("as MU-S1_x gives it", False),
]


@pytest.mark.parametrize(("text", "named"), WHOLE_ID_CASES)
def test_a_whole_id_has_neither_a_word_character_nor_a_hyphen_beside_it(text, named):
    assert rc.names_whole_id(text, "MU-S1") is named


def test_the_whole_id_rule_is_live_checks_where_its_module_is_on_the_tree():
    live_check = pytest.importorskip("sketch2sim.optim.agents.live_check")
    for text, named in WHOLE_ID_CASES:
        written = {"variables": [{"justification": text}]}
        assert live_check.in_justification(["MU-S1"], written) == int(named), text


def test_the_tables_row_ids_are_read_through_a1s_loader_from_the_table_the_build_ships(
    tmp_path, monkeypatch
):
    a1_variables = pytest.importorskip("sketch2sim.optim.agents.a1_variables")
    ids = rc.shipped_a1_table_ids()
    assert ids and ids == frozenset(row.row_id for row in a1_variables.load_handbook())
    assert rc.default_seams().a1_table_ids is rc.shipped_a1_table_ids
    monkeypatch.setattr(a1_variables, "HANDBOOK_CSV", tmp_path / "missing.csv")
    with pytest.raises(FileNotFoundError, match="no missing.csv on this tree"):
        rc.shipped_a1_table_ids()


def test_without_a1s_module_the_table_cannot_be_read(monkeypatch):
    import importlib
    import sys

    try:
        agents_package = importlib.import_module("sketch2sim.optim.agents")
    except ImportError:
        agents_package = None
    if agents_package is not None:
        monkeypatch.delattr(agents_package, "a1_variables", raising=False)
    monkeypatch.setitem(sys.modules, "sketch2sim.optim.agents.a1_variables", None)
    with pytest.raises(ImportError):
        rc.shipped_a1_table_ids()


def test_the_search_rows_and_the_session_log(tmp_path):
    record = Record(tmp_path)
    record.edit_lines(
        "search/" + "s" * 64 + "/evaluations.jsonl",
        lambda rows: rows.__setitem__(slice(None), [r for r in rows if r["origin"] != "densify"]),
    )
    result = record.check()
    assert "no rows in the phase(s) densify" in details(result, 7)

    record = Record(tmp_path / "b")
    record.edit_lines(f"work/r1/{rc.SESSION_LOG}", lambda lines: lines.pop())
    assert "HYSYS process(es) [200] of the run have no end" in details(record.check(), 7)

    record = Record(tmp_path / "c")
    for name in rc.F2_FILES[:1]:
        (record.search / name).unlink()
    assert "F2: report.md missing" in details(record.check(), 7)


def test_a_planned_restart_ends_its_own_process_in_the_session_log(tmp_path):
    recycled = [
        {"event": "start", "pid": 100},
        {"event": "restart", "pid": 100},
        {"event": "start", "pid": 200},
        {"event": "recycle", "pid": 200, "quit": True, "killed": False, "opens": 25},
        {"event": "start", "pid": 300},
        {"event": "exit", "pid": 300},
    ]
    record = Record(tmp_path)
    record.edit_lines(f"work/r1/{rc.SESSION_LOG}", lambda lines: lines.__setitem__(slice(None), recycled))
    assert "have no end" not in details(record.check(), 7)

    record = Record(tmp_path / "b")
    record.edit_lines(f"work/r1/{rc.SESSION_LOG}", lambda lines: lines.__setitem__(slice(None), recycled[:-1]))
    assert "HYSYS process(es) [300] of the run have no end" in details(record.check(), 7)


def test_a_missing_file_fails_its_item_by_name(tmp_path):
    record = Record(tmp_path)
    (record.search / rc.A3_FILE).unlink()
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


def test_a_resume_must_keep_a4_s_caps_and_the_restart_limits(tmp_path):
    caps = {"restart_limit": 12, "restart_wait_step_s": 30, "a4_max_calls": 30, "a4_wall_cap_s": 1000}

    def resumed(name, **changed):
        record = Record(tmp_path / name)

        def resume(data):
            first = data["invocations"][0]
            launcher = {**first["launcher"], **caps}
            data["invocations"][0] = {
                **first, "run_id": "r0", "launcher": launcher,
                "ended": "stop: wall deadline reached (240.0 min); resumable",
            }
            data["invocations"].append({**first, "launcher": {**launcher, **changed}})

        record.edit("run_manifest.json", resume)
        return record.check()

    assert "not the same command" not in details(resumed("same"), 1)
    for key, value in (("a4_max_calls", 4), ("a4_wall_cap_s", 600), ("restart_limit", 6),
                       ("restart_wait_step_s", None)):
        result = resumed(key, **{key: value})
        assert statuses(result)[1] == "fail", key
        assert f"invocation 2 is not the same command: {key} differ" in details(result, 1)


def test_a_resume_with_another_handbook_switch_is_not_the_same_command(tmp_path):
    def resumed(name, first, second):
        record = Record(tmp_path / name)

        def resume(data):
            head = data["invocations"][0]
            launcher = {**head["launcher"], "cards": first}
            data["invocations"][0] = {
                **head, "run_id": "r0", "launcher": launcher,
                "ended": "stop: wall deadline reached (240.0 min); resumable",
            }
            data["invocations"].append({**head, "launcher": {**launcher, "cards": second}})

        record.edit("run_manifest.json", resume)
        return record.check()

    assert "not the same command" not in details(resumed("same", ["a1"], ["a1"]), 1)
    for name, first, second in (("given_then_not", ["a1"], None), ("not_then_given", None, ["a1"])):
        result = resumed(name, first, second)
        assert statuses(result)[1] == "fail", name
        assert "invocation 2 is not the same command: cards differ" in details(result, 1)


def test_an_older_folder_without_the_keys_cards_and_sheet_limits_is_the_same_command(tmp_path):
    record = Record(tmp_path)
    assert {"cards", "sheet_limits"}.isdisjoint(record.launcher())

    def resume(data):
        first = data["invocations"][0]
        data["invocations"][0] = {
            **first, "run_id": "r0", "ended": "stop: wall deadline reached (240.0 min); resumable",
        }
        data["invocations"].append(
            {**first, "launcher": {**first["launcher"], "cards": None, "sheet_limits": None}}
        )

    record.edit("run_manifest.json", resume)
    result = record.check()
    assert "not the same command" not in details(result, 1)
    assert "handbook retrievals" not in details(result, 8)


def test_a_resume_with_another_sheet_is_not_the_same_command(tmp_path):
    def resumed(name, first, second):
        record = Record(tmp_path / name)

        def sheet(digest):
            return None if digest is None else {"sha256": digest, "applied": [], "not_applied": []}

        def resume(data):
            head = data["invocations"][0]
            launcher = {**head["launcher"], "sheet_limits": sheet(first)}
            data["invocations"][0] = {
                **head, "run_id": "r0", "launcher": launcher,
                "ended": "stop: wall deadline reached (240.0 min); resumable",
            }
            data["invocations"].append({**head, "launcher": {**launcher, "sheet_limits": sheet(second)}})

        record.edit("run_manifest.json", resume)
        return record.check()

    for name, first, second in (("same", "a" * 64, "a" * 64), ("none", None, None)):
        assert "not the same command" not in details(resumed(name, first, second), 1), name
    for name, first, second in (
        ("other", "a" * 64, "b" * 64), ("given_then_not", "a" * 64, None), ("not_then_given", None, "a" * 64)
    ):
        result = resumed(name, first, second)
        assert statuses(result)[1] == "fail", name
        assert "invocation 2 is not the same command: sheet_limits.sha256 differ" in details(result, 1)


def test_the_initial_design_rule_is_a_function_of_the_searched_count_only():
    import math
    from fractions import Fraction

    from sketch2sim.optim import pareto_verification

    assert rc.F1_MIN_PAIRS == pareto_verification._MIN_PAIRS == 20
    assert (rc.INIT_RULE_LOSS, rc.INIT_RULE_DRILL_ROWS) == (Fraction(1, 2), 1)
    assert rc.INIT_RULE_PAIRS_NEEDED == rc.initial_design_rows_needed() == 42
    assert rc.initial_design_rows_needed(Fraction(2, 3), 1) == 63
    assert rc.initial_design_rows_needed(Fraction(0), 1) == 21
    for loss in (Fraction(0), Fraction(1, 3), Fraction(1, 2), Fraction(2, 3), Fraction(3, 4)):
        for drill in (0, 1, 2):
            need = rc.initial_design_rows_needed(loss, drill)
            assert need - math.ceil(need * loss) - drill >= 20, (loss, drill)
            assert (need - 1) - math.ceil((need - 1) * loss) - drill < 20, (loss, drill)
    at_two = {n: rc.initial_design_factor(n, 2) for n in (1, 2, 3, 4, 5, 6, 7, 8, 10, 20, 26, 27)}
    assert at_two == {1: 20, 2: 13, 3: 10, 4: 8, 5: 6, 6: 5, 7: 5, 8: 5, 10: 5, 20: 3, 26: 3, 27: 2}
    assert [rc.initial_design_factor(n, 1) for n in (27, 33, 34)] == [2, 2, 1]
    assert rc.initial_design_factor(1, 20) == 20
    assert rc.initial_design_factor(3, 12) == 12
    for n in range(1, 40):
        for start in (1, 2, 3):
            value = rc.initial_design_factor(n, start)
            assert rc.initial_design_floor(n, value) >= 42
            assert value == start or rc.initial_design_floor(n, value - 1) < 42
    pairs = ((1, 11), (2, 7), (6, 3), (7, 2), (7, 3), (8, 2), (10, 2))
    assert [rc.initial_design_floor(n, f) for n, f in pairs] == [24, 24, 28, 22, 29, 23, 25]
    for bad in (0, -1, 2.0, True, None, "2"):
        with pytest.raises(ValueError, match="initial design rule"):
            rc.initial_design_factor(bad, 2)
        with pytest.raises(ValueError, match="initial design rule"):
            rc.initial_design_factor(2, bad)
    for loss, drill in (
        (Fraction(1), 1), (Fraction(-1, 2), 1), (0.5, 1),
        (Fraction(1, 2), -1), (Fraction(1, 2), True),
    ):
        with pytest.raises(ValueError, match="initial design rule"):
            rc.initial_design_rows_needed(loss, drill)


def _searched(count):
    def change(data):
        data["variables"] = [
            {"id": f"x{i}", "opposed_by": ["capex_MUSD"] if i <= count else [], "provenance": "llm:A1"}
            for i in range(1, max(count, 3) + 1)
        ]

    return change


def _launcher_edit(change):
    return lambda data: change(data["invocations"][0]["launcher"])


def _sobol(value, provenance):
    return lambda data: data["optimizer"].update(sobol_factor={"value": value, "provenance": provenance})


def test_item_1_accepts_exactly_the_rule_s_value_for_the_run_s_count(tmp_path):
    assert statuses(Record(tmp_path / "fixture").check())[1] == "tag pending"

    def item1(name, *edits):
        record = Record(tmp_path / name)
        for relative, change in edits:
            record.edit(relative, change)
        result = record.check()
        return statuses(result)[1], details(result, 1)

    status, text = item1("eight", ("variables.json", _searched(8)))
    assert status == "fail"
    assert (
        "initial_design holds sobol_factor 13 for 2 searched variables (by 'rule'; pairs 42 of 42); "
        "the rule gives 5 for the 8 of variables.json and the start 2 (pairs 44 of 42)"
    ) in text
    assert "the overrides of optimizer.sobol_factor are" in text and "settings_resolved.json" in text

    many = {"searched": 27, "start": 2, "value": 2, "by": "rule", "stored": False,
            "pairs_needed": 42, "pairs_floor": 42}  # fmt: skip

    def as_many(launcher):
        launcher[rc.INIT_RULE_KEY] = many
        launcher["overrides"] = [o for o in launcher["overrides"] if o["path"] != "optimizer.sobol_factor"]

    status, text = item1(
        "twenty-seven stand",
        ("variables.json", _searched(27)),
        ("run_manifest.json", _launcher_edit(as_many)),
        ("settings_resolved.json", _sobol(2, "workbook:optimizer.sobol_factor")),
    )
    assert (status, text) == (
        "tag pending",
        "the tag sprint-freeze does not exist yet | the handbook switch of this run: cards None (133.3, item 2)",
    )

    status, text = item1("twenty-six", ("variables.json", _searched(26)))
    assert status == "fail" and "the rule gives 3 for the 26 of variables.json" in text

    def other_constants(launcher):
        launcher[rc.INIT_RULE_KEY]["pairs_needed"] = 23

    status, text = item1("needed", ("run_manifest.json", _launcher_edit(other_constants)))
    assert status == "fail"
    assert "(by 'rule'; pairs 42 of 23); the rule gives 13 for the 2 of variables.json" in text

    def before_152(launcher):
        launcher["overrides"][-1]["launcher"] = 7
        launcher[rc.INIT_RULE_KEY].update(value=7, pairs_needed=23, pairs_floor=24)

    status, text = item1(
        "before 152",
        ("run_manifest.json", _launcher_edit(before_152)),
        ("settings_resolved.json", _sobol(7, rc.INIT_RULE_PROVENANCE)),
    )
    assert status == "fail"
    assert (
        "initial_design holds sobol_factor 7 for 2 searched variables (by 'rule'; pairs 24 of 23); "
        "the rule gives 13 for the 2 of variables.json and the start 2 (pairs 42 of 42)"
    ) in text
    assert "settings_resolved.json: optimizer.sobol_factor is 7" in text

    def elsewhere(launcher):
        launcher["overrides"].append({"path": "optimizer.morris_r", "workbook": 4, "launcher": 5,
                                      "provenance": rc.INIT_RULE_PROVENANCE})  # fmt: skip

    status, text = item1(
        "elsewhere",
        ("run_manifest.json", _launcher_edit(elsewhere)),
        ("settings_resolved.json",
         lambda data: data["optimizer"].update(morris_r={"value": 5, "provenance": rc.INIT_RULE_PROVENANCE})),
    )  # fmt: skip
    assert status == "fail"
    assert "overrides beyond the run folder and the seed: ['launcher:initial design rule']" in text
    assert "settings: optimizer.morris_r was set by the launcher (launcher:initial design rule)" in text

    status, text = item1("no record", ("run_manifest.json", _launcher_edit(lambda r: r.pop(rc.INIT_RULE_KEY))))
    assert status == "fail" and "no initial_design record: made by a launcher before the initial design rule" in text

    def another_value(launcher):
        launcher["overrides"][-1]["launcher"] = 6
        launcher[rc.INIT_RULE_KEY]["value"] = 6

    status, text = item1(
        "six",
        ("run_manifest.json", _launcher_edit(another_value)),
        ("settings_resolved.json", _sobol(6, rc.INIT_RULE_PROVENANCE)),
    )
    assert status == "fail" and "the rule gives 13" in text
    assert "the overrides of optimizer.sobol_factor are" in text
    assert "settings_resolved.json: optimizer.sobol_factor is 6" in text

    def by_optimizer(launcher):
        launcher["overrides"][-1] = {"path": "optimizer.sobol_factor", "workbook": 2, "launcher": 7,
                                     "provenance": "launcher:--optimizer sobol_factor"}  # fmt: skip
        launcher[rc.INIT_RULE_KEY].update(start=7, by="--optimizer sobol_factor")

    status, text = item1(
        "optimizer",
        ("run_manifest.json", _launcher_edit(by_optimizer)),
        ("settings_resolved.json", _sobol(7, "launcher:--optimizer sobol_factor")),
    )
    assert status == "fail" and "overrides beyond the run folder and the seed: ['launcher:--optimizer sobol_factor']" in text
    assert "the overrides of optimizer.sobol_factor are" in text and "(by '--optimizer sobol_factor';" in text

    status, text = item1("workbook's", ("settings_resolved.json", _sobol(2, "workbook:optimizer.sobol_factor")))
    assert status == "fail" and "settings_resolved.json: optimizer.sobol_factor is 2" in text
    assert "optimizer.sobol_factor was set by the launcher" not in text


def test_the_command_line_writes_record_check_json(tmp_path, monkeypatch, capsys):
    record = Record(tmp_path)
    chain = chain_for(record, tmp_path)
    monkeypatch.setattr(rc, "default_seams", seams)
    fake = ChainGit(chain, tag="holds")
    monkeypatch.setattr(rc, "git_runner", lambda root: fake)
    monkeypatch.setattr(rc, "git_bytes_runner", lambda root: fake.blob)
    assert rc.main([str(record.run), "--chain-run", str(chain.run), "--fork-root", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "item 1 (one command, one folder, one commit): PASS" in out
    assert "link 13 (the search's workbook): PASS" in out and "fork_written_by: stage" in out
    assert f"audit of the chain run: SHA-256 {_sha(chain.run / AUDIT)}" in out
    assert "PASS: run of record: YES" in out
    stored = json.loads((record.run / rc.OUTPUT).read_text(encoding="utf-8"))
    assert stored["format"] == rc.FORMAT and stored["passed"] is True
    assert [i["status"] for i in stored["items"]] == ["pass"] * 8

    record.edit("search/" + "s" * 64 + "/search.json", lambda d: d.update(stop_rule=None))
    assert rc.main([str(record.run), "--fork-root", str(tmp_path)]) == 1
    assert "FAIL: run of record: NO (a step)" in capsys.readouterr().out


def test_a_folder_that_is_not_a_run_folder_is_exit_2(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rc, "default_seams", seams)
    assert rc.main([str(tmp_path)]) == 2
    assert "no run_manifest.json" in capsys.readouterr().out


def test_without_the_other_streams_modules_the_check_is_refused(tmp_path, monkeypatch):
    import sys

    monkeypatch.setitem(sys.modules, "sketch2sim.optim.agents", None)
    with pytest.raises(rc.RecordCheckError, match="not on this tree"):
        rc.default_seams()


TOKENS = "names: stand-in tokens\n"
CHAIN_COMMIT = "a" * 40
AUDIT = Path("audit") / "standin_audit.json"
TOKEN_PATH = "tools/paper/standin_tokens.txt"
STRUCTURE_TEXT = (
    "### 3.3 The hash chain\n\n"
    "3. Every input path lies outside every path of the first table of section 10 and outside "
    "`docs/made_up/oracle_x/` (the crop image `oracle_x/crop.png` for `--image` excepted). Else FAIL.\n\n"
    "## 10 The bench list\n\n"
    "| Bench files and folders | What it is |\n|---|---|\n"
    "| `runs/bench_case/`, `tests/optim/fixtures/bench_case/` | made-up bench folders |\n"
    "| `docs/made_up/hand_sheet/answers.json`, `source.json` (on `sprint/some-branch`) | a made-up hand sheet |\n\n"
    "| Bench modules | Why |\n|---|---|\n| `x.py` | y |\n\n"
    f"The stage `audit` writes `{AUDIT.as_posix()}` into every chain run folder.\n"
    f"2. The string audit. `{TOKEN_PATH}` (new) holds two classes of tokens.\n\n"
    "## 11 Stated limits\n"
)


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _text_sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def freeze_text(*paths):
    rows = "".join(f"| standin | {Path(p).name} | 1 | {_sha(p)} | 2 Dec |\n" for p in paths)
    return (
        "## Development cases\n\nInputs of development cases written by the custodian (rows):\n\n"
        "| Case | File | Size (bytes) | SHA-256 | Hashed on |\n|---|---|---|---|---|\n" + rows + "\nNext paragraph.\n"
    )


def chain_blobs(chain):
    command = json.loads((chain.run / "run_case_command.json").read_text(encoding="utf-8"))
    blobs = {}
    for entry in (command.get("inputs") or {}).values():
        path = Path(str((entry or {}).get("path") or ""))
        if path.is_file() and path.is_relative_to(chain.root):
            blobs[path.relative_to(chain.root).as_posix()] = path.read_bytes()
    return blobs


class ChainGit(Git):
    def __init__(self, chain, *, dec7=None, freeze=None, structure=STRUCTURE_TEXT, held=None, blobs=None, **kwargs):
        super().__init__(**kwargs)
        self.dec7 = dec7 if dec7 is not None else {COMMIT, CHAIN_COMMIT}
        self.files = {
            rc.FREEZE_FILE: freeze if freeze is not None else freeze_text(chain.answers, chain.source, chain.workbook),
            rc.STRUCTURE_FILE: structure,
            TOKEN_PATH: TOKENS,
        }
        self.held = {CHAIN_COMMIT} if held is None else set(held)
        self.blobs = chain_blobs(chain) if blobs is None else dict(blobs)

    def __call__(self, args):
        args = list(args)
        if args[:2] == ["rev-list", "--first-parent"]:
            self.asked.append(args)
            return (0, "\n".join(sorted(self.dec7))) if args[2:] == [rc.DEC7] else (128, "")
        if args[0] == "show":
            self.asked.append(args)
            commit, path = args[1].split(":", 1)
            return (0, self.files[path]) if path in self.files and commit else (128, "")
        if args[:2] == ["cat-file", "-e"]:
            self.asked.append(args)
            return (0, "") if args[2].removesuffix("^{commit}") in self.held else (128, "")
        if args[:2] == ["cat-file", "-t"]:
            self.asked.append(args)
            commit, path = args[2].split(":", 1)
            return (0, "blob\n") if commit in self.held and path in self.blobs else (128, "")
        return super().__call__(args)

    def blob(self, args):
        args = list(args)
        self.asked.append(args)
        assert args[:2] == ["cat-file", "blob"], args
        commit, path = args[2].split(":", 1)
        return (0, self.blobs[path]) if commit in self.held and path in self.blobs else (128, b"")


def chain_for(record, tmp_path, *, keep_fallback=False, before_export=None, unit_name="Q-7"):
    import shutil

    from sketch2sim.optim.settings import TEMPLATE_PATH

    from .conftest import fill_run
    from .test_plain_base import Chain, _w
    from .test_plain_base import _lines as chain_lines

    chain = Chain(tmp_path / "chainfx")
    run = chain.run
    if not keep_fallback:
        (run / "agents" / "builder_call-9.json").unlink()
    view = _w(run / "fork" / "logs" / "step7_unit_view.json", {"units_unit_view": [{"unit_id": "U-1", "unit_name": unit_name}]})
    topology = _w(run / "fork" / "logs" / "step9_topology.json", {"units": {"U-1": {"name": unit_name}}})
    built = _w(run / "fork" / "outputs" / "drawing.hsc", b"SYNTHETIC built case")
    completed = _w(chain.d0.parent / "completed.hsc", b"SYNTHETIC completed case")
    d0 = json.loads(chain.d0.read_text(encoding="utf-8"))
    d0["inputs"]["hashes"].update(unit_view=_sha(view), topology=_sha(topology), case=_sha(built))
    d0["completed_case"] = {"path": str(completed), "size": completed.stat().st_size, "sha256": _sha(completed)}
    _w(chain.d0, d0)
    acceptance = json.loads(chain.acceptance.read_text(encoding="utf-8"))
    acceptance["inputs"]["d0_record_sha256"] = _sha(chain.d0)
    _w(chain.acceptance, acceptance)
    chain.source = _w(tmp_path / "chainfx" / "sheet" / "source.json", {"format": "standin-source"})
    shutil.copyfile(TEMPLATE_PATH, chain.workbook)
    fill_run(chain.workbook)
    command = json.loads((run / "run_case_command.json").read_text(encoding="utf-8"))
    command.update(agents="on", live_llm=True, kind="development", case="standin", free_rounds="on")
    command["inputs"]["source sheet"] = {"path": str(chain.source), "sha256": _sha(chain.source)}
    command["inputs"]["workbook"] = {"path": str(chain.workbook), "sha256": _sha(chain.workbook)}
    command[rc.CODE_PACKAGE_KEY] = str(chain.root / "sketch2sim" / "__init__.py")
    _w(run / "run_case_command.json", command)
    chain_lines(run / "status.jsonl", [
        {"stage": "fork", "run_id": None, "exit_code": 0},
        {"stage": "basis", "run_id": Chain.BASIS, "exit_code": 0},
        {"stage": "d0", "run_id": Chain.D0, "exit_code": 0},
        {"stage": "loop", "run_id": Chain.LOOP, "exit_code": 0},
        {"stage": "accept", "run_id": Chain.ACCEPT, "exit_code": 0},
    ])
    chain_lines(run / "agents" / "llm_calls.jsonl", [
        {"call_id": c, "agent": a, "try": 1, "outcome": "accepted", "live": True}
        for c, a in (("call-basis", "basis"), ("call-1", "builder"), ("call-2", "builder"))
    ])
    _w(run / AUDIT, {"hits": 0, "code_commit": CHAIN_COMMIT, "token_list_sha256": _text_sha(TOKENS)})
    _w(run / rc.PROMPT_AUDIT, "prompt audit (SYNTHETIC)\nhits: 0\nresult: PASS (SYNTHETIC: no hit)\n")
    if before_export is not None:
        before_export(chain)
    base = chain.export()
    record.edit("run_manifest.json", lambda d: d["invocations"][0]["launcher"].update(
        plain_base=str(base), plain_base_sha256=_sha(base / "plain_base.json"),
        base_sha256=_sha(base / "base.hsc"), workbook_sha256=_sha(chain.workbook),
    ))
    write_json(record.run / AUDIT, {"hits": 0, "code_commit": COMMIT, "token_list_sha256": _text_sha(TOKENS)})
    return chain


def links(result):
    return {link["link"]: link for link in result["links"]}


def link_text(result, link_id):
    return " | ".join(links(result)[link_id]["details"])


def where_lines(result, link_id):
    return [
        d for d in links(result)[link_id]["details"] if ": read from git at " in d or ": the file at the recorded path " in d
    ]


def problem_lines(result, link_id):
    shown = where_lines(result, link_id)
    return [d for d in links(result)[link_id]["details"] if d not in shown]


def test_the_chain_info_names_the_answers_of_the_sheet_that_the_build_did_not_use(tmp_path):
    from .test_plain_base import Chain

    assert rc.UNUSED_KEY == "answers_unused"
    record = Record(tmp_path)
    chain = chain_for(record, tmp_path)
    result = record.check(git=ChainGit(chain))
    assert (
        "answers of the sheet not used: loop_result.json has no key answers_unused (a record written before the key)"
        in result["chain_info"]
    )
    assert result["passed"] is True
    path = chain.run / "loop" / Chain.LOOP / "loop_result.json"
    unused = [{"id": "A-7", "reason": "no slot holds it"}, {"id": "A-9", "reason": "no slot holds it"}]
    write_json(path, {"solved": True, rc.UNUSED_KEY: unused})
    result = record.check(git=ChainGit(chain))
    assert "answers of the sheet not used: 2: A-7, A-9" in result["chain_info"]
    assert "answers of the sheet not used: 2: A-7, A-9" in rc.render(result)
    assert result["passed"] is True
    write_json(path, {"solved": True, rc.UNUSED_KEY: []})
    assert "answers of the sheet not used: 0: none" in record.check(git=ChainGit(chain))["chain_info"]


def test_a_run_of_record_passes_along_the_hash_chain(tmp_path):
    record = Record(tmp_path)
    chain = chain_for(record, tmp_path)
    result = record.check(git=ChainGit(chain))
    assert result["chain_run"] == str(chain.run)
    failed = {k: v["details"] for k, v in links(result).items() if v["status"] != "pass"}
    assert failed == {}, failed
    assert result["passed"] is True
    assert set(links(result)) == {
        1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 13, "run ids", "prompt audit", "record", "chain record", "audit"
    }
    assert result["audit_sha256"] == {"the chain run": _sha(chain.run / AUDIT), "the search": _sha(record.run / AUDIT)}
    info = result["chain_info"]
    assert "fork_written_by: stage" in info and "values with origin user_added: 0" in info
    assert "book: closed" in info and "M7 (review.json): not available" in info
    assert any(line.startswith("label: case study developed with access") for line in info)
    lines = rc.render(result)
    assert lines[-1] == "PASS: run of record: YES" and "link 13 (the search's workbook): PASS" in lines


def _set_launcher(**values):
    return lambda r, c: r.edit("run_manifest.json", lambda d: d["invocations"][0]["launcher"].update(**values))


def _rewrite(attribute, data):
    from .test_plain_base import _w

    return lambda r, c: _w(getattr(c, attribute), data)


def _edit_json(where, change):
    def damage(r, c):
        path = where(c)
        data = json.loads(path.read_text(encoding="utf-8"))
        change(data)
        path.write_text(json.dumps(data), encoding="utf-8")

    return damage


def _base_acceptance_without(key):
    def damage(r, c):
        path = c.run / "base" / "acceptance.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        del data["inputs"][key]
        path.write_text(json.dumps(data), encoding="utf-8")

    return damage


def _block_input(**values):
    def damage(r, c):
        data = json.loads(c.basis.read_text(encoding="utf-8"))
        data["inputs"].update(values)
        c.basis.write_text(json.dumps(data), encoding="utf-8")

    return damage


@pytest.mark.parametrize(
    ("damage", "link_id", "words"),
    [
        (_set_launcher(workbook_sha256="0" * 64), 13, "the search's workbook is not the chain's"),
        (_set_launcher(plain_base_sha256="0" * 64), 10, "plain_base.json is not the folder the search ran on"),
        (_set_launcher(base_sha256="0" * 64), 10, "base.hsc is not the case the search ran on"),
        (lambda r, c: (c.run / "base" / "handover.json").write_text("{}", encoding="utf-8"), 8, "plain_base check"),
        (lambda r, c: (c.run / "fork" / "fork_input.json").write_text("{}", encoding="utf-8"), 1, "fork_input.json"),
        (_rewrite("image", b"another drawing"), 1, "does not hash to plain_base.json's image.sha256"),
        (_rewrite("answers", {"another": "sheet"}), 2, "answers: the file does not hash"),
        (_block_input(answers_sha256="0" * 64), 2, "basis_block.json's inputs.answers_sha256 names another file"),
        (_block_input(unit_view_sha256="0" * 64), 3, "basis_block.json: inputs.unit_view_sha256 is not the fork record's"),
        (lambda r, c: (c.run / "fork" / "logs" / "step7_unit_view.json").write_text("{}", encoding="utf-8"), 3, "unit_view"),
        (lambda r, c: (c.run / "fork" / "outputs" / "drawing.hsc").write_bytes(b"x"), 3, "inputs.hashes.case"),
        (lambda r, c: (c.run / "fork" / "outputs" / "fold_other").mkdir(), 3, "unrecorded files in fork/outputs"),
        (lambda r, c: (c.run / "base" / "gate_inputs.json").write_text("{}", encoding="utf-8"), 7,
         "base/gate_inputs.json is not a byte copy of accept/<run_id>/gate_inputs.json"),
        (lambda r, c: (c.acceptance.parent / "gate_record.json").write_text("{}", encoding="utf-8"), 7,
         "base/gate_record.json is not a byte copy of accept/<run_id>/gate_record.json"),
        (_base_acceptance_without("basis_block_sha256"), 4, "acceptance.json names no basis_block_sha256"),
        (_base_acceptance_without("d0_record_sha256"), 5, "acceptance.json names no d0_record_sha256"),
        (lambda r, c: (c.run / rc.PROMPT_AUDIT).unlink(), "prompt audit", "prompt_audit.txt: missing"),
        (lambda r, c: (c.run / rc.PROMPT_AUDIT).write_text("hits: 0\n", encoding="utf-8"), "prompt audit",
         "prompt_audit.txt: no result line"),
        (_edit_json(lambda c: c.basis, lambda d: d.update(block="not a block")), 4,
         "basis_block.json: the block cannot be read"),
        (_edit_json(lambda c: c.d0, lambda d: d["inputs"]["hashes"].update(completion_block="0" * 64)), 4,
         "d0_record.json was made from another basis block (inputs.hashes.completion_block)"),
        (_edit_json(lambda c: c.run / "base" / "handover.json", lambda d: d["chain"].update(basis_block_sha256="0" * 64)),
         4, "handover.json names another basis_block.json"),
        (_edit_json(lambda c: c.run / "base" / "acceptance.json", lambda d: d["inputs"].update(basis_block_sha256="0" * 64)),
         4, "acceptance.json names another basis_block.json"),
        (_edit_json(lambda c: c.run / "base" / "acceptance.json", lambda d: d["inputs"].update(d0_record_sha256="0" * 64)),
         5, "acceptance.json names another d0_record.json"),
        (lambda r, c: (c.d0.parent / "completed.hsc").write_bytes(b"x"), 5, "completed.hsc does not hash"),
        (lambda r, c: c.write_log.write_text(c.write_log.read_text(encoding="utf-8") + "\n", encoding="utf-8"),
         6, "not the one the checker judged"),
        (lambda r, c: (c.run / "agents" / "model_pin.json").write_text("{}", encoding="utf-8"), 12, "model_pin.json"),
        (lambda r, c: (c.run / "status.jsonl").write_text("", encoding="utf-8"), "run ids", "is not in status.jsonl"),
        (lambda r, c: r.edit(AUDIT.as_posix(), lambda d: d.update(hits=3)), "audit", "reads 3 hits"),
        (lambda r, c: r.edit(AUDIT.as_posix(), lambda d: d.update(token_list_sha256="0" * 64)), "audit", "token_list_sha256"),
        (lambda r, c: (c.run / AUDIT).unlink(), "audit", "missing or unreadable"),
    ],
)
def test_each_broken_link_fails(tmp_path, damage, link_id, words):
    record = Record(tmp_path)
    chain = chain_for(record, tmp_path)
    damage(record, chain)
    result = record.check(git=ChainGit(chain))
    assert links(result)[link_id]["status"] == "fail" and words in link_text(result, link_id), result["links"]
    assert result["passed"] is False and rc.render(result)[-1] == "FAIL: run of record: NO (a step)"


def test_a_run_not_on_dec7s_first_parent_history_fails_and_names_the_commit(tmp_path):
    record = Record(tmp_path)
    chain = chain_for(record, tmp_path)
    result = record.check(git=ChainGit(chain, dec7={COMMIT}))
    assert f"not a commit of sprint/dec7: the chain run ran at {CHAIN_COMMIT}" in link_text(result, "chain record")
    result = record.check(git=ChainGit(chain, dec7={CHAIN_COMMIT}))
    assert f"not a commit of sprint/dec7: the search ran at {COMMIT}" in link_text(result, "chain record")


@pytest.mark.parametrize(
    ("change", "words"),
    [
        (lambda c: c.update(agents="off"), "does not hold --agents on and --live-llm"),
        (lambda c: c.update(live_llm=False), "does not hold --agents on and --live-llm"),
        (lambda c: c.update(git_status=" M x.py"), "git_status is not empty"),
    ],
)
def test_the_chain_run_must_be_a_run_of_record(tmp_path, change, words):
    from .test_plain_base import _w

    record = Record(tmp_path)

    def edit(chain):
        command = json.loads((chain.run / "run_case_command.json").read_text(encoding="utf-8"))
        change(command)
        _w(chain.run / "run_case_command.json", command)

    chain = chain_for(record, tmp_path, before_export=edit)
    result = record.check(git=ChainGit(chain))
    assert words in link_text(result, "chain record") and result["passed"] is False


def test_a_call_without_an_accepted_live_try_fails(tmp_path):
    from .test_plain_base import _lines as chain_lines

    record = Record(tmp_path)

    def not_live(chain):
        chain_lines(chain.run / "agents" / "llm_calls.jsonl", [
            {"call_id": "call-basis", "agent": "basis", "try": 1, "outcome": "accepted", "live": True},
            {"call_id": "call-1", "agent": "builder", "try": 1, "outcome": "accepted", "live": False},
            {"call_id": "call-2", "agent": "builder", "try": 1, "outcome": "rejected", "live": True},
        ])

    chain = chain_for(record, tmp_path, before_export=not_live)
    result = record.check(git=ChainGit(chain))
    assert "calls without an accepted live try in agents/llm_calls.jsonl: call-1, call-2" in link_text(result, "chain record")


def test_a_fallback_of_the_builder_fails_and_one_of_the_reviewer_is_printed(tmp_path):
    from .test_plain_base import _w

    record = Record(tmp_path)
    chain = chain_for(record, tmp_path, keep_fallback=True)
    result = record.check(git=ChainGit(chain))
    assert "a fallback of the builder agent (rejected_3)" in link_text(result, "chain record")

    record = Record(tmp_path / "second")

    def reviewer(chain):
        (chain.run / "agents" / "builder_call-9.json").unlink()
        _w(chain.run / "agents" / "reviewer_call-8.json", {"agent": "reviewer", "call_id": "call-8",
                                                           "source": "fallback", "fallback_reason": "timeout"})

    chain = chain_for(record, tmp_path / "second", keep_fallback=True, before_export=reviewer)
    result = record.check(git=ChainGit(chain))
    assert links(result)["chain record"]["status"] == "pass", result["links"]


def test_the_chain_record_line_prints_the_chain_runs_handbook_retrievals(tmp_path):
    from .test_plain_base import _lines as chain_lines
    from .test_plain_base import _w

    record = Record(tmp_path)

    def log(chain):
        chain_lines(chain.run / "agents" / "handbook_log.jsonl", [
            {"seq": 1, "agent": "basis", "mode": "embedding"},
            {"seq": 2, "agent": "reviewer", "mode": "exact_only"},
            {"seq": 3, "agent": "basis", "mode": "exact_only"},
        ])
        _w(
            chain.run / "agents" / "reviewer_call-8.json",
            {
                "agent": "reviewer",
                "call_id": "call-8",
                "source": "fallback",
                "fallback_reason": "timeout",
            },
        )

    chain = chain_for(record, tmp_path, before_export=log)
    result = record.check(git=ChainGit(chain))
    assert links(result)["chain record"]["status"] == "pass", result["links"]
    assert (
        "handbook retrievals of the chain run (agents/handbook_log.jsonl): "
        "basis 2 (embedding 1, exact_only 1); reviewer 1 (exact_only 1)"
    ) in link_text(result, "chain record")
    assert "a fallback of the reviewer agent (timeout)" in link_text(result, "chain record")


def test_a_bench_check_or_a_bench_base_fails_link_7(tmp_path):
    from . import a_s1_helpers as h

    record = Record(tmp_path)
    chain = chain_for(record, tmp_path)
    acceptance = chain.run / "base" / "acceptance.json"
    data = json.loads(acceptance.read_text(encoding="utf-8"))
    data["inputs"]["inputs_check"] = "bench"
    acceptance.write_text(json.dumps(data), encoding="utf-8")
    assert 'a "bench" check of the checker' in link_text(record.check(git=ChainGit(chain)), 7)

    other = Record(tmp_path / "second")
    bench = h.write_base(tmp_path / "second" / "runs" / "bench_1", "bench_base")
    other.edit("run_manifest.json", lambda d: d["invocations"][0]["launcher"].update(
        plain_base=str(bench), plain_base_sha256=_sha(bench / "plain_base.json"), base_sha256=_sha(bench / "base.hsc")))
    result = other.check(git=ChainGit(chain))
    assert result["chain_run"] == str(bench.parent)
    assert "producer.stage is 'd1': a bench base" in link_text(result, 7) and result["passed"] is False


def test_the_users_sheet_is_checked_against_freeze_md_at_the_runs_commit(tmp_path):
    record = Record(tmp_path)
    chain = chain_for(record, tmp_path)
    git = ChainGit(chain, freeze=freeze_text(chain.answers, chain.source))
    result = record.check(git=git)
    assert problem_lines(result, "record") == [
        f"workbook: {chain.workbook.name} is in no row of FREEZE.md's table of the custodian's inputs at {CHAIN_COMMIT[:12]}"
    ]
    assert [line.split(";")[-1].strip() for line in where_lines(result, "record")] == [
        "the stored form matches", "the stored form matches", "the stored form does not match"
    ]
    assert ["show", f"{CHAIN_COMMIT}:{rc.FREEZE_FILE}"] in git.asked


def test_an_input_on_the_bench_list_or_in_the_hand_sheet_folder_fails(tmp_path):
    from .test_plain_base import _w

    record = Record(tmp_path)

    def bench_input(chain):
        moved = _w(chain.root / "runs" / "bench_case" / "answers.json", chain.answers.read_bytes())
        hand = _w(chain.root / "docs" / "made_up" / "oracle_x" / "source.json", chain.source.read_bytes())
        crop = _w(chain.root / "docs" / "made_up" / "oracle_x" / "crop.png", chain.image.read_bytes())
        command = json.loads((chain.run / "run_case_command.json").read_text(encoding="utf-8"))
        command["inputs"]["answers"]["path"] = str(moved)
        command["inputs"]["source sheet"]["path"] = str(hand)
        command["inputs"]["image"]["path"] = str(crop)
        _w(chain.run / "run_case_command.json", command)

    chain = chain_for(record, tmp_path, before_export=bench_input)
    text = link_text(record.check(git=ChainGit(chain)), "record")
    assert "answers: " in text and "lies under the bench path runs/bench_case/" in text
    assert "source sheet: " in text and "lies under docs/made_up/oracle_x/" in text
    assert "image:" not in text and "sprint/some-branch" not in text


def test_a_search_input_on_the_bench_list_fails(tmp_path):
    from .test_plain_base import _w

    record = Record(tmp_path)
    chain = chain_for(record, tmp_path)
    bench_book = _w(tmp_path / "tools" / "bench" / "cs4_settings" / "optim_settings.xlsx", chain.workbook.read_bytes())
    record.edit("run_manifest.json", lambda d: d["invocations"][0]["launcher"].update(workbook=str(bench_book)))
    row = "| `tools/bench/cs4_settings/` | the bench workbook |\n"
    anchor = "| `docs/made_up/hand_sheet/answers.json`"
    assert STRUCTURE_TEXT.count(anchor) == 1
    structure = STRUCTURE_TEXT.replace(anchor, row + anchor)
    lines = problem_lines(record.check(git=ChainGit(chain, structure=structure)), "record")
    assert lines == [f"search --workbook (invocation 1): {bench_book} lies under the bench path tools/bench/cs4_settings/"]
    assert "search --workbook" not in link_text(record.check(git=ChainGit(chain)), "record")


def test_a_workbook_row_keyed_by_the_case_or_a_unit_tag_fails(tmp_path):
    from . import a_s1_helpers as h

    (tmp_path / "wb").mkdir()
    workbook = h.workbook(tmp_path / "wb")
    keys = rc._workbook_keys(workbook)
    scope = next((v for where, v in keys if where.endswith(".scope") and v.strip()), None)
    tag = next((v for where, v in keys if not where.endswith(".scope") and rc._tag_like(v)), None)
    if scope is None or tag is None:
        pytest.skip("the template holds no row written for a case (P12b)")
    for n, (case, unit_name, keyed) in enumerate(((scope, "Q-7", scope), ("standin", tag, tag))):
        record = Record(tmp_path / str(n))

        def real_workbook(chain, case=case):
            chain.workbook.write_bytes(workbook.read_bytes())
            command = json.loads((chain.run / "run_case_command.json").read_text(encoding="utf-8"))
            command["case"] = case
            command["inputs"]["workbook"]["sha256"] = _sha(chain.workbook)
            (chain.run / "run_case_command.json").write_text(json.dumps(command), encoding="utf-8")

        chain = chain_for(record, tmp_path / str(n), before_export=real_workbook, unit_name=unit_name)
        result = record.check(git=ChainGit(chain))
        text = link_text(result, "record")
        assert f"is keyed by {keyed!r} (the case or a unit tag of the drawing)" in text, (case, unit_name)
        assert links(result)[3]["status"] == "pass"


def test_a_workbook_row_of_a_case_scope_fails_whatever_the_case(tmp_path, monkeypatch):
    from collections import Counter

    from sketch2sim.optim.settings import capex_inputs

    from . import a_s1_helpers as h

    general = getattr(capex_inputs, "GENERIC_SCOPE", "generic")
    (tmp_path / "wb").mkdir()
    workbook = h.workbook(tmp_path / "wb")
    keys = rc._workbook_keys(workbook)
    scoped = [(w, v) for w, v in keys if w.endswith(".scope") and v.strip().casefold() != general.casefold()]
    assert scoped, "the workbook holds no row of a case's scope"
    record = Record(tmp_path / "run")

    def real_workbook(chain):
        chain.workbook.write_bytes(workbook.read_bytes())
        command = json.loads((chain.run / "run_case_command.json").read_text(encoding="utf-8"))
        command["case"] = "standin"
        command["inputs"]["workbook"]["sha256"] = _sha(chain.workbook)
        (chain.run / "run_case_command.json").write_text(json.dumps(command), encoding="utf-8")

    chain = chain_for(record, tmp_path / "run", before_export=real_workbook)
    text = link_text(record.check(git=ChainGit(chain)), "record")
    for value, n in Counter(v for _, v in scoped).items():
        first = next(w for w, v in scoped if v == value)
        noun = "row" if n == 1 else "rows"
        assert f"workbook: {n} {noun} of scope {value!r}, not the general scope {general!r} (the first: {first})" in text
    assert f"of scope {general!r}" not in text
    monkeypatch.setattr(rc, "GENERAL_SCOPE_NAME", "NO_SUCH_GENERAL_SCOPE")
    assert "workbook: the settings loader names no general scope" in link_text(record.check(git=ChainGit(chain)), "record")


def test_without_a_chain_run_the_check_fails(tmp_path):
    record = Record(tmp_path)
    result = record.check()
    assert [link["link"] for link in result["links"]] == ["chain"] and result["passed"] is False
    assert "the launcher names no base folder" in link_text(result, "chain")
    result = record.check(chain_run=tmp_path / "nowhere")
    assert "is not a folder" in link_text(result, "chain")


def test_the_bayesian_phase_after_an_incomplete_backbone_is_named(tmp_path):
    record = Record(tmp_path)
    unresolved = {
        "reason": "numerical_identity_unresolved",
        "runs": [
            {
                "subproblem": 4,
                "name": "SYNTHETIC run",
                "reason": "numerical_identity_unresolved",
                "objective_calls": 19,
                "context": "constraint",
                "candidate_eval_ids": [30, 33],
            }
        ],
        "not_started": [5],
    }
    record.edit("search/" + "s" * 64 + "/search.json", lambda d: d.update({rc.DENSIFY_RECORD_KEY: unresolved}))
    result = record.check()
    assert statuses(result)[7] == "pass", details(result, 7)
    assert (
        "the Bayesian phase started after an incomplete backbone (densify_after_unresolved_backbone): "
        "run 4 (SYNTHETIC run) ended on numerical_identity_unresolved after 19 calls; "
        "not started: [5]; first densify row: eval_id 36"
    ) in details(result, 7)
    assert "incomplete backbone" not in details(Record(tmp_path / "plain").check(), 7)
    record.edit("search/" + "s" * 64 + "/search.json", lambda d: d.update({rc.DENSIFY_RECORD_KEY: "garbled"}))
    result = record.check()
    assert statuses(result)[7] == "fail"
    assert "search.json's densify_after_unresolved_backbone is not a record of runs" in details(result, 7)


def test_item_7_prints_each_backbone_run_from_search_json_or_says_the_key_is_missing(tmp_path):
    assert rc.BACKBONE_RUNS_KEY == "backbone_runs"
    record = Record(tmp_path)
    runs = [
        {"backbone_run": 1, "name": "SYNTHETIC A", "reason": "allowance_spent", "objective_calls": 30, "n": 7, "model_steps": 15},
        {"backbone_run": 2, "name": "SYNTHETIC B", "reason": "solver_finished", "objective_calls": 12, "n": 7, "model_steps": 0},
    ]
    record.edit("search/" + "s" * 64 + "/search.json", lambda d: d.update({rc.BACKBONE_RUNS_KEY: runs}))
    result = record.check()
    assert statuses(result)[7] == "pass", details(result, 7)
    assert (
        "backbone runs (search.json's backbone_runs): run 1 (SYNTHETIC A) ended on allowance_spent after 30 calls, "
        "n 7, 15 model steps; run 2 (SYNTHETIC B) ended on solver_finished after 12 calls, n 7, 0 model steps"
    ) in details(result, 7)
    record.edit("search/" + "s" * 64 + "/search.json", lambda d: d.update({rc.BACKBONE_RUNS_KEY: []}))
    assert "backbone runs (search.json's backbone_runs): none ran" in details(record.check(), 7)
    plain = Record(tmp_path / "plain").check()
    assert "backbone runs: search.json has no key backbone_runs (a record written before the key)" in details(plain, 7)
    assert statuses(plain)[7] == "pass"


def test_item_7_prints_the_use_beside_limits_on_one_line(tmp_path):
    record = Record(tmp_path)
    use = [
        {"what": "search rows in all", "use": 228, "limit": 282, "unit": "rows"},
        {"what": "HYSYS restarts of this invocation", "use": 9, "limit": None, "unit": "restarts"},
        {"what": "A4 calls", "use": None, "limit": 30, "unit": "calls"},
    ]
    record.edit("search/" + "s" * 64 + "/" + paper_log.PAPER_SUMMARY, lambda d: d.update({paper_log.USE_KEY: use}))
    result = record.check()
    assert statuses(result)[7] == "pass", details(result, 7)
    assert (
        "use beside limits: search rows in all 228 of 282 rows; HYSYS restarts of this invocation "
        "9 restarts; A4 calls not known (limit 30 calls)"
    ) in details(result, 7)
    plain = Record(tmp_path / "plain").check()
    assert "use beside limits: paper_summary.json has no key use_beside_limits" in details(plain, 7)
    assert statuses(plain)[7] == "pass"


def test_item_7_lists_each_set_aside_of_f1_as_information(tmp_path):
    assert rc.UNCLAIMED_RECORD == "verified_unclaimed.jsonl"
    record = Record(tmp_path)
    moved = {
        "event": "unclaimed_case_set_aside",
        "subject": 41,
        "case": "verified/41.hsc",
        "moved_to": "verified_unclaimed/41.1.hsc",
        "bytes": 12,
        "sha256": "ab" * 32,
        "verifying_run_id": "r-2",
        "at_utc": "2026-12-04T17:00:00+00:00",
        "why": "no ledger row claims it",
    }
    held = {k: moved[k] for k in ("subject", "case", "moved_to", "verifying_run_id", "at_utc")}
    held.update(event="unclaimed_case_not_moved", error="held")
    torn = '{"event": "unclaimed_case_set'
    (record.search / rc.UNCLAIMED_RECORD).write_text(
        json.dumps(moved) + "\n" + json.dumps(held) + "\n" + torn, encoding="utf-8"
    )
    result = record.check()
    assert statuses(result)[7] == "pass", details(result, 7)
    text = details(result, 7)
    assert (
        "F1 set aside (verified_unclaimed.jsonl line 1): unclaimed_case_set_aside, subject 41, "
        "verified/41.hsc to verified_unclaimed/41.1.hsc, 12 bytes, sha256 " + "ab" * 32 + ", "
        "verifying run r-2, at 2026-12-04T17:00:00+00:00"
    ) in text
    assert (
        "F1 set aside (verified_unclaimed.jsonl line 2): unclaimed_case_not_moved, subject 41, "
        "verified/41.hsc to verified_unclaimed/41.1.hsc, verifying run r-2, "
        "at 2026-12-04T17:00:00+00:00, error: held"
    ) in text
    assert "F1 set aside (verified_unclaimed.jsonl line 3): not a readable line" in text
    plain = Record(tmp_path / "plain").check()
    assert "F1 set aside" not in details(plain, 7)
    assert statuses(plain)[7] == "pass"


def test_item_7_names_the_verifying_run_of_a_set_aside_line_written_before_the_key(tmp_path):
    record = Record(tmp_path)
    older = {
        "event": "unclaimed_case_set_aside",
        "subject": 41,
        "case": "verified/41.hsc",
        "moved_to": "verified_unclaimed/41.1.hsc",
        "run_id": "r-1",
        "at_utc": "2026-12-04T15:00:00+00:00",
    }
    (record.search / rc.UNCLAIMED_RECORD).write_text(json.dumps(older) + "\n", encoding="utf-8")
    result = record.check()
    assert statuses(result)[7] == "pass", details(result, 7)
    assert (
        "F1 set aside (verified_unclaimed.jsonl line 1): unclaimed_case_set_aside, subject 41, "
        "verified/41.hsc to verified_unclaimed/41.1.hsc, verifying run r-1, "
        "at 2026-12-04T15:00:00+00:00"
    ) in details(result, 7)
    assert "verifying run None" not in details(result, 7)


def test_item_7_lists_each_unsaved_case_of_f1_as_information(tmp_path):
    assert rc.UNSAVED_RECORD == "verified_unsaved.jsonl"
    record = Record(tmp_path)
    unsaved = {
        "event": "verified_case_missing",
        "subject": 41,
        "verify_eval_id": 44,
        "case": "verified/41.hsc",
        "verifying_run_id": "r-2",
        "at_utc": "2026-12-05T16:08:00+00:00",
        "why": "its case was not written",
    }
    torn = '{"event": "verified_case_mis'
    (record.search / rc.UNSAVED_RECORD).write_text(
        json.dumps(unsaved) + "\n" + torn, encoding="utf-8"
    )
    result = record.check()
    assert statuses(result)[7] == "pass", details(result, 7)
    text = details(result, 7)
    assert (
        "F1 set aside as not verified (verified_unsaved.jsonl line 1): verified_case_missing, "
        "subject 41, verify row 44, verified/41.hsc, verifying run r-2, "
        "at 2026-12-05T16:08:00+00:00"
    ) in text
    assert (
        "F1 set aside as not verified (verified_unsaved.jsonl line 2): not a readable line"
    ) in text
    plain = Record(tmp_path / "plain").check()
    assert "verified_unsaved.jsonl" not in details(plain, 7)
    assert statuses(plain)[7] == "pass"


FOLD_RUN = "20261202T000000Z-f0f0f0"
FOLD_HEAD = """TYPES = {
    "distillation": ["distillation"],
    "teeop": ["teeop"],
    "pumpop": ["pumpop"],
    "valveop": ["valveop"],
    "coolerop": ["coolerop"],
    "mixerop": ["mixerop"],
}


def connect(unit_key, stream_key, role):
    connect("not", "read", "inside a helper")
"""


def fold_shape(way=(), stage=1, second_inlet=False):
    units = [("Q1", "distillation"), ("Q2", "teeop")]
    streams = ["W1", "W2", "W3"]
    connections = []
    stream = "W2"
    for n, type_ in enumerate(way, 3):
        units.append((f"Q{n}", type_))
        connections.append((f"Q{n}", stream, "single_in"))
        stream = f"W{len(streams) + 1}"
        streams.append(stream)
        connections.append((f"Q{n}", stream, "single_out"))
    connections.append(("Q2", stream, "tee_in"))
    returned, onward = f"W{len(streams) + 1}", f"W{len(streams) + 2}"
    streams += [returned, onward]
    connections += [("Q2", returned, "tee_out"), ("Q2", onward, "tee_out")]
    if second_inlet and way:
        mixed_in = f"W{len(streams) + 1}"
        streams.append(mixed_in)
        connections.append(("Q3", mixed_in, "single_in"))
    feeds = [("Q1", "W1", 5), ("Q1", returned, stage)]
    products = [("Q1", "W2", "distillate"), ("Q1", "W3", "bottoms")]
    return {"units": units, "streams": streams, "connections": connections, "feeds": feeds,
            "products": products, "returned": returned}


def fold_script(shape, extra=()):
    lines = [FOLD_HEAD]
    lines += [f"add_unit({k!r}, {'U' + k[1:]!r}, TYPES[{t!r}])" for k, t in shape["units"]]
    lines += [f"add_stream({s!r}, {'N' + s[1:]!r})" for s in shape["streams"]]
    lines += [f"connect({u!r}, {s!r}, {r!r})" for u, s, r in shape["connections"]]
    lines += [f"connect_column_feed({c!r}, {s!r}, stage={g!r})" for c, s, g in shape["feeds"]]
    lines += [f"connect_column_product({c!r}, {s!r}, {r!r})" for c, s, r in shape["products"]]
    return "\n".join([*lines, *extra]) + "\n"


def fold_ir(shape):
    ends = {s: {"from": None, "to": None} for s in shape["streams"]}
    for unit, stream, role in shape["connections"]:
        ends[stream]["to" if role.endswith("_in") else "from"] = unit
    for column, stream, _ in shape["feeds"]:
        ends[stream]["to"] = column
    for column, stream, _ in shape["products"]:
        ends[stream]["from"] = column
    view, rows = [], {}
    for key, _ in shape["units"]:
        ins = [s for s in shape["streams"] if ends[s]["to"] == key]
        outs = [s for s in shape["streams"] if ends[s]["from"] == key]
        view.append({
            "unit_id": key,
            "unit_name": "U" + key[1:],
            "streams_in": [{"id": s, "name": "N" + s[1:], "from_unit": ends[s]["from"]} for s in ins],
            "streams_out": [{"id": s, "name": "N" + s[1:], "to_unit": ends[s]["to"]} for s in outs],
        })
        rows[key] = {"name": "U" + key[1:], "feeds": ["N" + s[1:] for s in ins], "products": ["N" + s[1:] for s in outs]}
    return {"units_unit_view": view}, {"units": rows, "failed": [], "notes": []}


def without_stream(view, topology, key):
    view, topology = json.loads(json.dumps(view)), json.loads(json.dumps(topology))
    for unit in view["units_unit_view"]:
        for side in ("streams_in", "streams_out"):
            unit[side] = [e for e in unit[side] if e["id"] != key]
    for row in topology["units"].values():
        for side in ("feeds", "products"):
            row[side] = [n for n in row[side] if n != "N" + key[1:]]
    return view, topology


def fold_chain(tmp_path, *, way=(), stage=1, edit=None, extra=(), second_inlet=False):
    shape = fold_shape(way, stage, second_inlet)
    run = tmp_path / "chain"
    outputs, logs = run / "fork" / "outputs", run / "fork" / "logs"
    outputs.mkdir(parents=True)
    (outputs / "hysys_combined_latest.py").write_text(fold_script(shape, extra), encoding="utf-8")
    case = outputs / "U1.hsc"
    case.write_bytes(b"SYNTHETIC built case")
    view, topology = fold_ir(shape)
    write_json(logs / "step7_unit_view.json", view)
    write_json(logs / "step9_topology.json", topology)
    folded_view, folded_topology = without_stream(view, topology, shape["returned"])
    if edit is not None:
        edit(folded_view, folded_topology)
    folder = outputs / f"fold_{FOLD_RUN}"
    write_json(folder / "step7_unit_view.json", folded_view)
    write_json(folder / "step9_topology.json", folded_topology)
    (folder / case.name).write_bytes(b"SYNTHETIC folded copy of the built case")
    names = ("step7_unit_view.json", "step9_topology.json")
    hashes = {
        "original": {"case": _sha(case), **{n: _sha(logs / n) for n in names}},
        "folded": {"case": _sha(folder / case.name), **{n: _sha(folder / n) for n in names}},
    }
    block = {
        "rule": {"id": "reflux_fold", "version": 1},
        "folds": [{"column": "Q1", "returned": shape["returned"], "tee": "Q2", "stage": stage}],
        "not_folded": [],
        "folder": f"fork/outputs/{folder.name}",
        "hashes": hashes,
        "structure": [],
    }
    write_json(folder / rc.FOLD_FILE, block)
    folded = hashes["folded"]
    inputs = {
        "case_path": f"{folder.name}/{case.name}",
        "hashes": {"case": folded["case"], "unit_view": folded[names[0]], "topology": folded[names[1]]},
    }
    write_json(run / "d0" / FOLD_RUN / "d0_record.json", {"inputs": inputs})
    write_json(run / rc.D0_DRIVER.format(run_id=FOLD_RUN), {"fold": block})
    return run


def fold_link(run):
    from types import SimpleNamespace

    found = rc.chain_links(SimpleNamespace(launchers=[]), rc.ChainRun(run), lambda args: (1, ""))
    (line,) = [entry for entry in found if entry["link"] == 3]
    return line


def edit_block(run, change):
    driver = run / rc.D0_DRIVER.format(run_id=FOLD_RUN)
    data = json.loads(driver.read_text(encoding="utf-8"))
    change(data["fold"])
    write_json(driver, data)
    write_json(run / "fork" / "outputs" / f"fold_{FOLD_RUN}" / rc.FOLD_FILE, data["fold"])


def _drop_the_onward_stream(view, topology):
    (tee,) = [u for u in view["units_unit_view"] if u["unit_id"] == "Q2"]
    tee["streams_out"] = []


@pytest.mark.parametrize("way", [(), ("pumpop",), ("valveop", "pumpop")])
def test_link_3_reproduces_a_fold_of_the_rule(tmp_path, way):
    line = fold_link(fold_chain(tmp_path, way=way))
    assert line["status"] == rc.PASS, line["details"]
    assert line["details"] == ["fold: 1 return(s) folded"]


@pytest.mark.parametrize("way", [("mixerop",), ("pumpop", "mixerop", "valveop")])
def test_link_3_reproduces_a_fold_through_a_mixer_with_one_inlet_and_one_outlet(tmp_path, way):
    line = fold_link(fold_chain(tmp_path, way=way))
    assert line["status"] == rc.PASS, line["details"]
    assert line["details"] == ["fold: 1 return(s) folded"]


def test_link_3_refuses_a_fold_through_a_mixer_with_a_second_inlet(tmp_path):
    line = fold_link(fold_chain(tmp_path, way=("mixerop",), second_inlet=True))
    assert line["status"] == rc.FAIL
    assert any(d.startswith("fold not reproduced") for d in line["details"]), line


def test_link_3_refuses_a_fold_that_removes_anything_else(tmp_path):
    line = fold_link(fold_chain(tmp_path, edit=_drop_the_onward_stream))
    assert line["status"] == rc.FAIL
    assert any(d.startswith("fold not reproduced: the folded step 7 and step 9") for d in line["details"]), line


@pytest.mark.parametrize(
    ("way", "stage", "why"),
    [((), 5, "another stage than 1"), (("coolerop",), 1, "not a pump or a valve")],
)
def test_link_3_refuses_a_fold_that_the_rule_does_not_make(tmp_path, way, stage, why):
    line = fold_link(fold_chain(tmp_path, way=way, stage=stage))
    assert line["status"] == rc.FAIL
    assert any(d.startswith("fold not reproduced: returns that the rule does not fold") and why in d
               for d in line["details"]), line


@pytest.mark.parametrize(
    ("damage", "words"),
    [
        (lambda run: edit_block(run, lambda b: b["hashes"]["original"].update(case="0" * 64)),
         "hashes.original.case is not the fork's file"),
        (lambda run: edit_block(run, lambda b: b["hashes"]["folded"].update({"step9_topology.json": "0" * 64})),
         "hashes.folded.step9_topology.json is not the folded copy's"),
        (lambda run: edit_block(run, lambda b: b.update(folder="fork/outputs/fold_other")),
         "the fold record's folder is"),
        (lambda run: edit_block(run, lambda b: b.update(not_folded=[{"code": "drawn_reflux_return"}])),
         "lists returns not folded"),
        (lambda run: edit_block(run, lambda b: b["folds"].append({"column": "Q1", "returned": "W1"})),
         "fold not reproduced: the record folds"),
        (lambda run: write_json(run / "fork" / "outputs" / f"fold_{FOLD_RUN}" / rc.FOLD_FILE, {"another": "record"}),
         "fold_record.json is not the block fold of"),
        (lambda run: write_json(run / "d0" / FOLD_RUN / "d0_record.json", {"inputs": {"hashes": {}}}),
         "d0_record.json: inputs.hashes.case is not the folded copy's"),
        (lambda run: (run / "fork" / "outputs" / "fold_other").mkdir(), "unrecorded files in fork/outputs: fold_other"),
    ],
)
def test_link_3_checks_the_fold_record_and_its_copies(tmp_path, damage, words):
    run = fold_chain(tmp_path)
    damage(run)
    line = fold_link(run)
    assert line["status"] == rc.FAIL and any(words in d for d in line["details"]), line


def test_link_3_reads_the_build_with_its_own_code_and_refuses_what_it_cannot_bind(tmp_path):
    build = rc.read_fold_build(fold_chain(tmp_path / "a") / "fork" / "outputs" / "hysys_combined_latest.py")
    assert build.types["Q2"] == "teeop" and build.feeds["Q1"][1][1] == {"stage": 1, "position": None}
    assert ("not", "read", "inside a helper") not in build.connections
    line = fold_link(fold_chain(tmp_path / "b", extra=("connect('Q2', 'W9', 'tee_out', 'one too many')",)))
    assert line["status"] == rc.FAIL
    assert any(d.startswith("fold not reproduced: ValueError") for d in line["details"]), line


def test_the_prompt_audits_result_line_is_printed(tmp_path):
    record = Record(tmp_path)
    chain = chain_for(record, tmp_path)
    result = record.check(git=ChainGit(chain))
    assert links(result)["prompt audit"] == {
        "link": "prompt audit",
        "name": "the chain run's prompt audit",
        "status": "pass",
        "details": ["result: PASS (SYNTHETIC: no hit)"],
    }
    assert "  - result: PASS (SYNTHETIC: no hit)" in rc.render(result)


def test_the_chain_runs_commit_must_be_the_one_that_made_its_base(tmp_path):
    from .test_plain_base import _w

    record = Record(tmp_path)
    chain = chain_for(record, tmp_path)
    command = json.loads((chain.run / "run_case_command.json").read_text(encoding="utf-8"))
    command["commit"] = "e" * 40
    _w(chain.run / "run_case_command.json", command)
    result = record.check(git=ChainGit(chain, dec7={COMMIT, CHAIN_COMMIT, "e" * 40}))
    assert "run_case_command.json's commit is not plain_base.json's producer.code_commit" in link_text(
        result, "chain record"
    )


def test_a_fallback_of_the_basis_agent_fails_the_run_of_record(tmp_path):
    from .test_plain_base import _w

    record = Record(tmp_path)

    def basis_fallback(chain):
        _w(chain.run / "agents" / "basis_call-7.json", {"agent": "basis", "call_id": "call-7",
                                                        "source": "fallback", "fallback_reason": "timeout"})

    chain = chain_for(record, tmp_path, before_export=basis_fallback)
    result = record.check(git=ChainGit(chain))
    assert links(result)["chain record"]["status"] == "fail"
    assert "a fallback of the basis agent (timeout)" in link_text(result, "chain record")


def test_chaingit_answers_only_dec7s_history(tmp_path):
    record = Record(tmp_path)
    git = ChainGit(chain_for(record, tmp_path))
    assert git(["rev-list", "--first-parent", rc.DEC7])[0] == 0
    assert git(["rev-list", "--first-parent", "origin/main"]) == (128, "")


def test_link_3_takes_the_forks_attempt_cases_and_an_earlier_d0_attempts_fold_folder(tmp_path):
    from .test_plain_base import _lines as chain_lines

    run = fold_chain(tmp_path)
    (run / "fork" / "outputs" / "U1_attempt1.hsc").write_bytes(b"SYNTHETIC first attempt")
    earlier = "20261201T235959Z-e0e0e0"
    (run / "fork" / "outputs" / f"fold_{earlier}").mkdir()
    write_json(run / rc.D0_DRIVER.format(run_id=earlier), {"fold": {"folder": f"fork/outputs/fold_{earlier}"}})
    chain_lines(run / "status.jsonl", [{"stage": "d0", "run_id": earlier, "exit_code": 5},
                                       {"stage": "d0", "run_id": FOLD_RUN, "exit_code": 0}])
    line = fold_link(run)
    assert line["status"] == rc.PASS and line["details"] == ["fold: 1 return(s) folded"], line
    (run / "fork" / "outputs" / "fold_20261201T000000Z-0a0a0a").mkdir()
    line = fold_link(run)
    assert line["status"] == rc.FAIL and "fold: 1 return(s) folded" in line["details"], line
    assert any(d.startswith("unrecorded files in fork/outputs: fold_20261201T000000Z-0a0a0a") for d in line["details"])


OUTLET_ENTRY = {
    "id": "outlet_V-9_vapour",
    "kind": "outcome",
    "type": "upper_limit",
    "class": "measurable",
    "read": {"object": "stream", "name": "S16", "member": "MolarFlow", "unit": "kgmole/h"},
    "limit": {"value": 1e-4, "unit": "kgmole/h", "note": "a stand-in tau"},
    "source": "a stand-in item",
    "slack_scale": {"value": 1e-4, "unit": "kgmole/h", "from": "a stand-in"},
}


def outlet_record(tmp_path, *, listed, in_file):
    record = Record(tmp_path)
    write_json(record.agents / "a1_outcome.json", {"source": "llm", "call_id": "a1-call", "outlet_entries": listed})
    record.edit("variables.json", lambda d: d.update(constraints=[*d.get("constraints", []), *in_file]))
    digest = hashlib.sha256((record.run / "variables.json").read_bytes()).hexdigest()
    record.edit_lines(
        f"search/{'s' * 64}/{paper_log.PAPER_LEDGER}",
        lambda lines: [line.update(variables_sha256=digest) for line in lines],
    )
    return record


def test_item_3_takes_a1s_answer_with_exactly_the_launchers_outlet_entries(tmp_path):
    result = outlet_record(tmp_path, listed=[OUTLET_ENTRY], in_file=[OUTLET_ENTRY]).check()
    assert statuses(result)[3] == "pass", result["items"][2]
    assert "1 outlet entries added by the launcher: ['outlet_V-9_vapour']" in details(result, 3)


@pytest.mark.parametrize(
    ("listed", "in_file", "words"),
    [
        ([], [OUTLET_ENTRY], "variables.json is not the output of the A1 record"),
        ([OUTLET_ENTRY], [], "with the 1 outlet entries of a1_outcome.json"),
        (
            [OUTLET_ENTRY],
            [{**OUTLET_ENTRY, "limit": {**OUTLET_ENTRY["limit"], "value": 1.0}}],
            "with the 1 outlet entries of a1_outcome.json",
        ),
        ([{**OUTLET_ENTRY, "id": "x9"}], [], "outlet_entries is not a list of outlet entries"),
    ],
)
def test_item_3_fails_any_other_difference_from_a1s_answer(tmp_path, listed, in_file, words):
    result = outlet_record(tmp_path / "r", listed=listed, in_file=in_file).check()
    assert statuses(result)[3] == "fail" and words in details(result, 3), details(result, 3)


def test_item_3_fails_a_search_that_ran_with_no_outlet_entry_for_d0s_outlets(tmp_path):
    record = Record(tmp_path)
    check = {"items": 1, "entries": [], "note": "the file holds no outlet entry"}
    record.edit(
        "run_manifest.json",
        lambda d: d["invocations"][-1]["launcher"].update(outlet_check=check),
    )
    result = record.check()
    assert statuses(result)[3] == "fail"
    assert "the search ran with no outlet entry for the 1 outlets that D0 added" in details(result, 3)
    record.edit("run_manifest.json", lambda d: d["invocations"][-1]["launcher"].update(outlet_check=None))
    assert statuses(record.check())[3] == "pass"


def test_item_3_holds_the_outlet_entries_to_the_launchers_check(tmp_path):
    outlet, tau = OUTLET_ENTRY["id"], OUTLET_ENTRY["limit"]["value"]
    record = outlet_record(tmp_path, listed=[OUTLET_ENTRY], in_file=[OUTLET_ENTRY])
    for check, status in (
        ({"items": 1, "entries": [outlet], "tau": {outlet: tau}}, "pass"),
        ({"items": 1, "entries": ["outlet_V-9_other"], "tau": {"outlet_V-9_other": tau}}, "fail"),
        ({"items": 1, "entries": [outlet], "tau": {outlet: 2 * tau}}, "fail"),
    ):
        record.edit("run_manifest.json", lambda d: d["invocations"][-1]["launcher"].update(outlet_check=check))
        result = record.check()
        assert statuses(result)[3] == status, details(result, 3)
        if status == "fail":
            assert "the launcher's outlet_check does not hold variables.json's outlet entries" in details(result, 3)


def test_item_3_names_the_launchers_files_and_keys():
    from sketch2sim.optim import variables

    from . import a_s1_helpers as h

    rs = h.launcher()
    assert rc.A1_OUTCOME == rs.A1_RECORD_FILE and rc.OUTLET_ENTRIES == rs.OUTLET_ENTRIES_KEY
    assert rc.OUTLET_PREFIX == variables.OUTLET_PREFIX


SHEET_ENTRY = {
    "id": "sheet_limit_lim01_R-101 Bed 1",
    "kind": "outcome",
    "type": "upper_limit",
    "class": "measurable",
    "read": {"object": "stream", "name": "R-101 Bed 1 Outlet", "member": "Temperature", "unit": "C"},
    "limit": {"value": 655.0, "unit": "C", "note": "a stand-in limit"},
    "source": "a stand-in sheet",
    "slack_scale": {"value": 10.0, "unit": "K", "from": "a stand-in"},
}


def test_item_3_takes_a1s_answer_with_the_outlet_entries_and_then_the_sheets_entries(tmp_path):
    record = outlet_record(tmp_path, listed=[OUTLET_ENTRY], in_file=[OUTLET_ENTRY, SHEET_ENTRY])
    outcome = {"source": "llm", "call_id": "a1-call", "outlet_entries": [OUTLET_ENTRY]}
    write_json(record.agents / "a1_outcome.json", {**outcome, "sheet_entries": [SHEET_ENTRY]})
    result = record.check()
    assert statuses(result)[3] == "pass", details(result, 3)
    assert (
        f"1 entries of the user sheet's limits added by the launcher: [{SHEET_ENTRY['id']!r}]"
        in details(result, 3)
    )
    write_json(record.agents / "a1_outcome.json", outcome)
    result = record.check()
    assert statuses(result)[3] == "fail"
    assert "variables.json is not the output of the A1 record with the 1 outlet entries" in details(result, 3)
    write_json(record.agents / "a1_outcome.json", {**outcome, "sheet_entries": [OUTLET_ENTRY]})
    assert "sheet_entries is not a list of the sheet's entries" in details(record.check(), 3)


def test_item_7_prints_the_sheets_limits_and_those_not_applied_without_failing(tmp_path):
    record = Record(tmp_path)
    assert "the user sheet's limits" not in details(record.check(), 7)
    sheet = {
        "file": "reactions.json",
        "sha256": "c" * 64,
        "against": "not checked: a bench base holds no handover.json",
        "applied": [{"limit": "lim01", "beds": {"R-101 Bed 1": ["e1"], "R-101 Bed 2": ["e2"]}}],
        "not_applied": [{"limit": "lim02", "why": "a pressure limit: the search judges the temperature limits only"}],
        "not_judged": "the beds' inlets",
    }
    record.edit("run_manifest.json", lambda d: d["invocations"][-1]["launcher"].update(sheet_limits=sheet))
    result = record.check()
    assert statuses(result)[7] == "pass", details(result, 7)
    assert (
        f"the user sheet's limits (SHA-256 {'c' * 64}): applied lim01 at 2 bed outlet(s); not "
        "applied: lim02 (a pressure limit: the search judges the temperature limits only)"
    ) in details(result, 7)


def test_item_7_says_where_no_sheet_was_given_to_the_search(tmp_path):
    record = Record(tmp_path)
    record.edit("run_manifest.json", lambda d: d["invocations"][-1]["launcher"].update(sheet_limits=None))
    result = record.check()
    assert statuses(result)[7] == "pass", details(result, 7)
    assert (
        "the user sheet: none given to the search (where the plain base holds no handover.json, "
        "this check cannot tell whether the case's sheet gives a limit; 121.2, item 5)"
    ) in details(result, 7)


def test_link_2_holds_the_searchs_sheet_to_the_hand_over_note(tmp_path):
    from .test_plain_base import _w

    record = Record(tmp_path / "none")
    chain = chain_for(record, tmp_path / "none")
    result = record.check(git=ChainGit(chain))
    assert links(result)[2]["status"] == "pass", link_text(result, 2)

    named = Record(tmp_path / "named")

    def with_reactions(chain):
        reactions = _w(chain.root / "sheet" / "reactions.json", {"format": "s2s-reactions-1", "limits": []})
        chain.reactions_sha256 = _sha(reactions)
        command = json.loads((chain.run / "run_case_command.json").read_text(encoding="utf-8"))
        command["inputs"]["reactions"] = {"path": str(reactions), "sha256": chain.reactions_sha256}
        _w(chain.run / "run_case_command.json", command)
        block = json.loads(chain.basis.read_text(encoding="utf-8"))
        block["inputs"]["reactions_sha256"] = chain.reactions_sha256
        _w(chain.basis, block)
        acceptance = json.loads(chain.acceptance.read_text(encoding="utf-8"))
        acceptance["inputs"]["basis_block_sha256"] = _sha(chain.basis)
        _w(chain.acceptance, acceptance)
        export = chain.export
        chain.export = lambda **changes: export(reactions=reactions, **changes)

    chain = chain_for(named, tmp_path / "named", before_export=with_reactions)
    result = named.check(git=ChainGit(chain))
    assert links(result)[2]["status"] == "fail"
    assert problem_lines(result, 2) == [
        "invocation 1: the search's user sheet (run_manifest.json holds no sheet_limits: a "
        "launcher record from before the key) is not handover.json's "
        f"chain.user_sheet.reactions_sha256 {chain.reactions_sha256}"
    ]
    named.edit("run_manifest.json", lambda d: d["invocations"][0]["launcher"].update(sheet_limits=None))
    result = named.check(git=ChainGit(chain))
    assert links(result)[2]["status"] == "fail"
    assert problem_lines(result, 2) == [
        "invocation 1: the search's user sheet (run_manifest.json sheet_limits.sha256 None) is not "
        f"handover.json's chain.user_sheet.reactions_sha256 {chain.reactions_sha256}"
    ]
    named.edit(
        "run_manifest.json",
        lambda d: d["invocations"][0]["launcher"].update(sheet_limits={"sha256": chain.reactions_sha256}),
    )
    result = named.check(git=ChainGit(chain))
    assert links(result)[2]["status"] == "pass", link_text(result, 2)
    for second, shown in ((None, "None"), ({"sha256": "f" * 64}, "f" * 64)):

        def resumed(d, second=second):
            first = d["invocations"][0]
            launcher = {**first["launcher"], "sheet_limits": second}
            d["invocations"][1:] = [{**first, "run_id": "r2", "launcher": launcher}]

        named.edit("run_manifest.json", resumed)
        result = named.check(git=ChainGit(chain))
        assert links(result)[2]["status"] == "fail"
        assert problem_lines(result, 2) == [
            f"invocation 2: the search's user sheet (run_manifest.json sheet_limits.sha256 {shown}) "
            f"is not handover.json's chain.user_sheet.reactions_sha256 {chain.reactions_sha256}"
        ]


def test_the_sheets_names_are_the_launchers():
    from . import a_s1_helpers as h

    rs = h.launcher()
    assert rc.SHEET_ENTRIES == rs.SHEET_ENTRIES_KEY and rc.SHEET_PREFIX == rs.SHEET_PREFIX
    assert rc.SHEET_LIMITS == rs.SHEET_LIMITS_KEY


PROFILE = [
    {"path": "optimizer.solve_budget", "workbook": 150, "launcher": 220,
     "provenance": "launcher:--solve-budget"},
    {"path": "optimizer.morris_r", "workbook": 4, "launcher": 4,
     "provenance": "launcher:--optimizer morris_r"},
    {"path": "optimizer.backbone_evals_per_run", "workbook": 15, "launcher": 24,
     "provenance": "launcher:--optimizer backbone_evals_per_run"},
    {"path": "optimizer.stopping.hv_window", "workbook": 30, "launcher": 1000,
     "provenance": "launcher:--optimizer stopping.hv_window"},
    {"path": "optimizer.eval_timeout_s", "workbook": 60.0, "launcher": 120.0,
     "provenance": "launcher:--optimizer eval_timeout_s"},
]


def profile_record(tmp_path, flags):
    record = Record(tmp_path)
    record.edit(
        "run_manifest.json",
        lambda d: [e["launcher"]["overrides"].extend(dict(f) for f in flags) for e in d["invocations"]],
    )

    def settings(data):
        for flag in flags:
            *parents, key = flag["path"].split(".")
            node = data
            for part in parents:
                node = node.setdefault(part, {})
            node[key] = {"value": flag["launcher"], "provenance": flag["provenance"]}

    record.edit("settings_resolved.json", settings)
    return record


def test_item_1_takes_the_profiles_fixed_flags_at_their_values(tmp_path):
    assert rc.PROFILE_FLAGS == {f["path"]: (f["provenance"], f["launcher"]) for f in PROFILE}
    result = profile_record(tmp_path, PROFILE).check()
    assert statuses(result)[1] == "tag pending", details(result, 1)


@pytest.mark.parametrize(
    ("flag", "words"),
    [
        ({**PROFILE[0], "launcher": 150}, "launcher:--solve-budget 150 (the profile's value is 220)"),
        ({**PROFILE[3], "launcher": 30}, "launcher:--optimizer stopping.hv_window 30 (the profile's value is 1000)"),
        ({**PROFILE[1], "launcher": True}, "launcher:--optimizer morris_r True (the profile's value is 4)"),
        ({**PROFILE[4], "launcher": 60.0}, "launcher:--optimizer eval_timeout_s 60.0 (the profile's value is 120)"),
        ({"path": "optimizer.max_restarts_without_solve", "workbook": 2, "launcher": 3,
          "provenance": "launcher:--optimizer max_restarts_without_solve"},
         "['launcher:--optimizer max_restarts_without_solve']"),
        ({**PROFILE[2], "provenance": "launcher:--optimizer morris_r", "launcher": 4},
         "['launcher:--optimizer morris_r']"),
        ({**PROFILE[2], "provenance": "launcher:--optimizer solve_budget", "path": "optimizer.solve_budget",
          "launcher": 220}, "['launcher:--optimizer solve_budget']"),
    ],
    ids=["another_budget", "another_window", "a_bool", "another_limit", "another_flag", "a_table_flag_on_another_path", "another_flag_for_a_path"],
)
def test_item_1_fails_any_other_flag_or_value(tmp_path, flag, words):
    flags = [f for f in PROFILE if f["path"] != flag["path"]] + [flag]
    result = profile_record(tmp_path, flags).check()
    text = details(result, 1)
    assert statuses(result)[1] == "fail" and "overrides beyond the run folder and the seed" in text, text
    assert words in text, text
    assert f"settings: {flag['path']} was set by the launcher ({flag['provenance']})" in text, text


@pytest.mark.parametrize("other", [1189.0, 1191.0, 785.0, 730.0])
def test_the_run_of_records_deadline_is_three_times_the_measured_search_and_no_other(tmp_path, other):
    assert rc.RECORD_DEADLINE_MIN == 1190.0 >= 3 * 396.5
    record = Record(tmp_path)
    record.edit(*manifest_change(lambda e: e["launcher"].update(deadline_min=other)))
    result = record.check()
    assert statuses(result)[1] == "fail" and "deadline_min" in details(result, 1)


@pytest.mark.parametrize(
    ("value", "accepted"),
    [(None, True), (["a1"], True), ([], False), (["b1"], False)],
    ids=["cards_off", "a1_on", "an_empty_list", "another_agent"],
)
def test_item_1_accepts_the_two_values_of_cards_and_fails_another(tmp_path, value, accepted):
    assert rc.RECORD_CARDS == (None, ["a1"])
    record = Record(tmp_path)
    record.edit(*manifest_change(lambda e: e["launcher"].update(cards=value)))
    result = record.check()
    text = details(result, 1)
    if accepted:
        assert statuses(result)[1] in ("pass", "tag pending"), text
        assert f"the handbook switch of this run: cards {value!r} (133.3, item 2)" in text, text
    else:
        assert statuses(result)[1] == "fail", text
        assert f"invocation 1: cards is {value!r}, not one of [None, ['a1']]" in text, text


def test_item_1_reads_a_launcher_record_without_cards_as_null(tmp_path):
    record = Record(tmp_path)
    record.edit(*manifest_change(lambda e: e["launcher"].pop("cards", None)))
    result = record.check()
    assert statuses(result)[1] in ("pass", "tag pending"), details(result, 1)
    assert "the handbook switch of this run: cards None (133.3, item 2)" in details(result, 1)
    assert "not one of" not in details(result, 1), details(result, 1)


def _bytes_sha(data):
    return hashlib.sha256(data).hexdigest()


def test_a_development_chains_inputs_are_read_from_git_at_its_commit_and_each_line_says_where(tmp_path):
    record = Record(tmp_path)
    chain = chain_for(record, tmp_path)
    git = ChainGit(chain)
    bare_git = ChainGit(chain)
    for path in (chain.image, chain.answers, chain.workbook, chain.source):
        path.unlink()
    result = record.check(git=git)
    failed = {k: v["details"] for k, v in links(result).items() if v["status"] != "pass"}
    assert failed == {}, failed
    head = CHAIN_COMMIT[:12]
    assert where_lines(result, 1) == [f"image: read from git at {head}:images/drawing.png; the stored form matches"]
    assert where_lines(result, 2) == [
        f"answers: read from git at {head}:sheet/answers.json; the stored form matches",
        f"workbook: read from git at {head}:sheet/setting.xlsx; the stored form matches",
    ]
    assert [line.split(":", 1)[0] for line in where_lines(result, "record")] == ["answers", "source sheet", "workbook"]
    assert ["cat-file", "blob", f"{CHAIN_COMMIT}:sheet/answers.json"] in git.asked
    bare = rc.check(record.run, seams=seams(), git=bare_git)
    assert links(bare)[1]["status"] == "fail"
    assert f"image: git gave no bytes of images/drawing.png at {head} (exit 127)" in problem_lines(bare, 1)


@pytest.mark.parametrize(
    ("change", "link_id", "words"),
    [
        ("outside", 1, "lies outside the chain's code folder"),
        ("no_commit", 2, f"the local repository does not hold the chain's commit {CHAIN_COMMIT}"),
        ("no_path", 2, f"the chain's commit {CHAIN_COMMIT[:12]} holds no file sheet/answers.json"),
        ("no_package", 1, f"run_case_command.json records no {rc.CODE_PACKAGE_KEY}"),
    ],
)
def test_an_input_that_git_cannot_give_fails_its_link_and_nothing_is_read_in_its_place(tmp_path, change, link_id, words):
    from .test_plain_base import _w

    record = Record(tmp_path)
    chain = chain_for(record, tmp_path)
    command_path = chain.run / "run_case_command.json"
    command = json.loads(command_path.read_text(encoding="utf-8"))
    if change == "outside":
        elsewhere = _w(tmp_path / "elsewhere" / "drawing.png", chain.image.read_bytes())
        command["inputs"]["image"]["path"] = str(elsewhere)
    if change == "no_package":
        del command[rc.CODE_PACKAGE_KEY]
    command_path.write_text(json.dumps(command), encoding="utf-8")
    git = ChainGit(chain, held=set() if change == "no_commit" else None)
    if change == "no_path":
        del git.blobs["sheet/answers.json"]
    result = record.check(git=git)
    lines = problem_lines(result, link_id)
    assert links(result)[link_id]["status"] == "fail" and result["passed"] is False
    assert any(words in line and line.endswith("nothing is read in its place (136.1, item 5)") for line in lines), lines
    assert not any("elsewhere" in " ".join(asked) for asked in git.asked)


def test_only_the_stored_form_counts_and_a_hash_of_another_form_matches_nothing(tmp_path):
    root = tmp_path / "code"
    stored = b'{\n "a": 1\n}\n'
    run = tmp_path / "runs" / "chain_1"
    write_json(run / "run_case_command.json", {
        "kind": "development",
        "commit": CHAIN_COMMIT,
        rc.CODE_PACKAGE_KEY: str(root / "sketch2sim" / "__init__.py"),
        "inputs": {"answers": {"path": str(root / "sheet" / "answers.json"), "sha256": "x"}},
    })
    git = ChainGit(None, freeze="", blobs={"sheet/answers.json": stored})
    inputs = rc.ChainInputs(rc.ChainRun(run), git, git.blob)
    lf, crlf = _bytes_sha(stored), _bytes_sha(stored.replace(b"\n", b"\r\n"))
    where = f"answers: read from git at {CHAIN_COMMIT[:12]}:sheet/answers.json; the stored form"
    assert inputs.held("answers", {crlf}) == (lf, [f"{where} does not match"], [])
    assert inputs.held("answers", {lf}) == (lf, [f"{where} matches"], [])
    assert inputs.get("answers").data == stored
    assert not any(args[0] == "check-attr" for args in git.asked)


def _workbook_record_line(tmp_path, change, *, kind="development", blob=None):
    record = Record(tmp_path)
    chain = chain_for(record, tmp_path)
    git = ChainGit(chain)
    if blob is not None:
        git.blobs["sheet/setting.xlsx"] = blob
    command_path = chain.run / "run_case_command.json"
    command = json.loads(command_path.read_text(encoding="utf-8"))
    command["kind"] = kind
    change(chain, command)
    command_path.write_text(json.dumps(command), encoding="utf-8")
    result = record.check(git=git)
    return chain, links(result)["record"]


def test_a_chain_run_that_names_no_workbook_fails_the_record_line(tmp_path):
    assert rc._workbook_keys(None) == [] and rc._workbook_unread(None) == "workbook: run_case_command.json names no workbook"
    _, line = _workbook_record_line(tmp_path, lambda chain, command: command["inputs"].pop("workbook"))
    assert line["status"] == "fail" and "workbook: run_case_command.json names no workbook" in line["details"], line


def test_a_workbook_path_with_no_file_on_this_machine_fails_the_record_line(tmp_path):
    missing = tmp_path / "none.xlsx"
    assert rc._workbook_keys(missing) == []
    words = f"workbook: {missing} is not a file on this machine: its rows were not checked"
    assert rc._workbook_unread(missing) == words
    chain, line = _workbook_record_line(tmp_path / "run", lambda chain, command: chain.workbook.unlink(), kind="test")
    expected = f"workbook: {chain.workbook} is not a file on this machine: its rows were not checked"
    assert line["status"] == "fail" and expected in line["details"], line


def test_a_workbook_that_the_settings_loader_refuses_fails_the_record_line(tmp_path):
    refused = tmp_path / "refused.xlsx"
    refused.write_bytes(b"SYNTHETIC workbook")
    assert rc._workbook_keys(refused) == []
    words = rc._workbook_unread(refused)
    assert words.startswith(f"workbook: {refused} cannot be read (SettingsError: ") and words.endswith(
        "): its rows were not checked"
    ), words
    _, line = _workbook_record_line(tmp_path / "run", lambda chain, command: None, blob=b"SYNTHETIC workbook")
    shown = f"workbook: {CHAIN_COMMIT[:12]}:sheet/setting.xlsx cannot be read (SettingsError: "
    assert line["status"] == "fail" and any(d.startswith(shown) for d in line["details"]), line
    assert not any("record_check_" in d for d in line["details"]), line


def _git_version():
    import re
    import subprocess

    try:
        out = subprocess.run(["git", "--version"], capture_output=True, text=True, timeout=30).stdout
    except (OSError, subprocess.SubprocessError):
        return None
    found = re.search(r"(\d+)\.(\d+)", out)
    return (int(found.group(1)), int(found.group(2))) if found else None


def test_the_git_questions_hold_on_a_real_repository(tmp_path):
    import subprocess

    if _git_version() is None:
        pytest.skip("no git on this machine")
    repo = tmp_path / "code"
    (repo / "sheet").mkdir(parents=True)
    (repo / ".gitattributes").write_bytes(b"* text=auto eol=lf\n*.png binary\n*.xlsx binary\n")
    written = b'{\r\n "a": 1\r\n}\r\n'
    (repo / "sheet" / "answers.json").write_bytes(written)
    picture = b"\x89PNG\r\n\x1a\n\x00\x01\r\n"
    (repo / "sheet" / "drawing.png").write_bytes(picture)

    def git(*args):
        done = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, timeout=60)
        assert done.returncode == 0, done.stderr
        return done.stdout.strip()

    git("init", "-q")
    git("add", "-A")
    tree = git("write-tree")
    commit = git(
        "-c", "user.name=stand-in", "-c", "user.email=stand-in@example.invalid", "-c", "commit.gpgSign=false",
        "commit-tree", tree, "-m", "inputs",
    )
    run = tmp_path / "runs" / "chain_1"
    write_json(run / "run_case_command.json", {
        "kind": "development",
        "commit": commit,
        rc.CODE_PACKAGE_KEY: str(repo / "sketch2sim" / "__init__.py"),
        "inputs": {
            "answers": {"path": str(repo / "sheet" / "answers.json"), "sha256": _bytes_sha(written)},
            "image": {"path": str(repo / "sheet" / "drawing.png"), "sha256": _bytes_sha(picture)},
            "workbook": {"path": str(repo / "sheet" / "missing.xlsx"), "sha256": "x"},
        },
    })
    inputs = rc.ChainInputs(rc.ChainRun(run), rc.git_runner(repo), rc.git_bytes_runner(repo))
    stored = written.replace(b"\r\n", b"\n")
    assert inputs.get("answers").data == stored
    where = f"answers: read from git at {commit[:12]}:sheet/answers.json; the stored form"
    assert inputs.held("answers", {_bytes_sha(written)}) == (_bytes_sha(stored), [f"{where} does not match"], [])
    assert inputs.held("answers", {_bytes_sha(stored)}) == (_bytes_sha(stored), [f"{where} matches"], [])
    assert inputs.get("image").data == picture
    digest, where, problems = inputs.held("image", {_bytes_sha(picture)})
    assert (digest, problems) == (_bytes_sha(picture), [])
    assert where == [f"image: read from git at {commit[:12]}:sheet/drawing.png; the stored form matches"]
    assert inputs.held("workbook", {"x"})[2] == [
        f"workbook: the chain's commit {commit[:12]} holds no file sheet/missing.xlsx: nothing is read in its "
        "place (136.1, item 5)"
    ]


@pytest.mark.parametrize(
    ("lines", "fails"),
    [
        (["result: HITS, listed above"], True),
        (["result: PASS (SYNTHETIC: no hit)", "result: HITS, listed above"], True),
        (["result: HITS, listed above", "result: PASS (SYNTHETIC: no hit)"], False),
    ],
    ids=["hits", "hits_last", "hits_before_the_last"],
)
def test_a_prompt_audit_whose_last_result_line_reads_hits_fails_the_link(tmp_path, lines, fails):
    record = Record(tmp_path)
    chain = chain_for(record, tmp_path)
    (chain.run / rc.PROMPT_AUDIT).write_text("prompt audit (SYNTHETIC)\nhits: 2\n" + "\n".join(lines) + "\n", encoding="utf-8")
    line = links(record.check(git=ChainGit(chain)))["prompt audit"]
    if fails:
        assert line == {
            "link": "prompt audit",
            "name": "the chain run's prompt audit",
            "status": "fail",
            "details": [
                "prompt_audit.txt: result: HITS, listed above: a run of record needs 'result: no hit' or 'result: "
                "no hit that is not ...', or an amendment that has read its hit lines (133.4, "
                "item 5 (b)), named by --prompt-audit-read <amendment>:<sha256> (155.2, item 2)"
            ],
        }
    else:
        assert line["status"] == "pass" and line["details"] == ["result: PASS (SYNTHETIC: no hit)"], line


AUDIT_HITS = "prompt audit (SYNTHETIC)\nhits: 2\nresult: HITS, listed above\n"
AUDIT_NO_HIT = "prompt audit (SYNTHETIC)\nhits: 0\nresult: PASS (SYNTHETIC: no hit)\n"


def _audit_chain(tmp_path, text):
    record = Record(tmp_path)
    chain = chain_for(record, tmp_path)
    audit = chain.run / rc.PROMPT_AUDIT
    if text is None:
        audit.unlink()
    else:
        audit.write_text(text, encoding="utf-8")
    digest = hashlib.sha256(audit.read_bytes()).hexdigest() if audit.is_file() else "0" * 64
    return record, chain, digest


def _audit_link(record, chain, read=None):
    kwargs = {} if read is None else {"prompt_audit_read": read}
    return links(record.check(git=ChainGit(chain), **kwargs))["prompt audit"]


@pytest.mark.parametrize(
    ("value", "read"),
    [("155:" + "ab" * 32, (155, "ab" * 32)), ("7:" + "AB" * 32, (7, "ab" * 32))],
    ids=["lower", "upper"],
)
def test_the_flag_s_value_is_an_amendment_number_and_a_sha256(value, read):
    assert rc.prompt_audit_read_value(value) == read


@pytest.mark.parametrize(
    "value",
    [
        "155",
        "155:",
        "155:" + "ab" * 31,
        "155:" + "ab" * 33,
        "155:" + "g" * 64,
        "0:" + "ab" * 32,
        "16A:" + "ab" * 32,
        "155 :" + "ab" * 32,
        "155:" + "ab" * 32 + " ",
    ],
)
def test_any_other_value_of_the_flag_is_a_usage_error(tmp_path, capsys, value):
    with pytest.raises(SystemExit) as stop:
        rc.main([str(tmp_path / "no such folder"), "--prompt-audit-read", value])
    assert stop.value.code == 2
    assert "takes N:SHA256, a whole amendment number" in capsys.readouterr().err


def test_the_command_line_gives_the_reading_to_the_check(tmp_path, monkeypatch):
    seen = []

    def check(run_folder, **kwargs):
        seen.append(kwargs.get("prompt_audit_read", "not given"))
        raise rc.RecordCheckError("stand-in")

    monkeypatch.setattr(rc, "check", check)
    assert rc.main([str(tmp_path), "--prompt-audit-read", "157:" + "AB" * 32]) == 2
    assert rc.main([str(tmp_path)]) == 2
    assert seen == [(157, "ab" * 32), None]


@pytest.mark.parametrize(
    ("text", "detail"),
    [
        (None, "prompt_audit.txt: missing"),
        ("prompt audit (SYNTHETIC)\nhits: 0\n", "prompt_audit.txt: no result line"),
    ],
    ids=["missing", "no_result_line"],
)
def test_with_the_flag_a_missing_or_empty_audit_fails_as_today(tmp_path, text, detail):
    record, chain, digest = _audit_chain(tmp_path, text)
    line = _audit_link(record, chain, (157, digest))
    assert (line["status"], line["details"]) == ("fail", [detail])


@pytest.mark.parametrize("text", [AUDIT_HITS, AUDIT_NO_HIT], ids=["hits", "no_hit"])
def test_with_the_flag_an_audit_whose_sha256_differs_fails_whatever_it_reads(tmp_path, text):
    record, chain, digest = _audit_chain(tmp_path, text)
    line = _audit_link(record, chain, (157, "f" * 64))
    assert (line["status"], line["details"]) == (
        "fail",
        [
            f"prompt_audit.txt: SHA-256 {digest[:12]}, where --prompt-audit-read names "
            f"{'f' * 12} as read by amendment 157"
        ],
    )


def test_with_the_flag_an_audit_that_reads_hits_passes_as_read_by_the_amendment(tmp_path):
    record, chain, digest = _audit_chain(tmp_path, AUDIT_HITS)
    assert _audit_link(record, chain, (157, digest)) == {
        "link": "prompt audit",
        "name": "the chain run's prompt audit",
        "status": "pass",
        "details": ["result: HITS, listed above (read by amendment 157)"],
        "prompt_audit_read": {"amendment": 157, "sha256": digest},
    }


def test_with_the_flag_an_audit_with_no_hit_passes_as_today(tmp_path):
    record, chain, digest = _audit_chain(tmp_path, AUDIT_NO_HIT)
    line = _audit_link(record, chain, (157, digest))
    assert (line["status"], line["details"]) == ("pass", ["result: PASS (SYNTHETIC: no hit)"])


def test_the_link_s_entry_holds_the_reading_only_when_the_flag_is_given(tmp_path):
    record, chain, digest = _audit_chain(tmp_path, AUDIT_HITS)
    passing = _audit_link(record, chain, (157, digest))
    failing = _audit_link(record, chain, (158, "e" * 64))
    without = _audit_link(record, chain)
    assert passing["prompt_audit_read"] == {"amendment": 157, "sha256": digest}
    assert failing["status"] == "fail"
    assert failing["prompt_audit_read"] == {"amendment": 158, "sha256": "e" * 64}
    assert without["status"] == "fail" and "prompt_audit_read" not in without
    result = record.check(git=ChainGit(chain), prompt_audit_read=(157, digest))
    written = json.loads(rc.write(tmp_path, result).read_text(encoding="utf-8"))
    [entry] = [e for e in written["links"] if e["link"] == "prompt audit"]
    assert entry["prompt_audit_read"] == {"amendment": 157, "sha256": digest}


def test_a_configured_model_that_cannot_be_read_fails_item_2_and_the_result_is_returned(tmp_path):
    record = Record(tmp_path)

    def unreadable():
        raise RuntimeError("SYNTHETIC: no model configured")

    def broken_check(search, run_folder=None):
        raise RuntimeError("SYNTHETIC: A4's check broke")

    result = record.check(seams=seams(configured_model=unreadable, check_a4=broken_check))
    assert statuses(result)[2] == "fail" and details(result, 2) == (
        "the configured model cannot be read (RuntimeError: SYNTHETIC: no model configured): run record_check "
        "in the run line's own shell (135.3, item 2 (b))"
    )
    assert statuses(result)[6] == "fail" and details(result, 6) == "cannot be checked: RuntimeError: SYNTHETIC: A4's check broke"
    assert len(result["items"]) == 8 and result["passed"] is False


def test_a_recorded_path_with_no_file_on_this_machine_is_named_as_such(tmp_path):
    record = Record(tmp_path)
    chain = chain_for(record, tmp_path)
    command_path = chain.run / "run_case_command.json"
    command = json.loads(command_path.read_text(encoding="utf-8"))
    command["kind"] = "test"
    command_path.write_text(json.dumps(command), encoding="utf-8")
    git = ChainGit(chain)
    chain.image.unlink()
    chain.answers.unlink()
    result = record.check(git=git)
    assert problem_lines(result, 1) == [f"image: {chain.image} is not a file on this machine: not hashed (135.3, item 3)"]
    assert f"answers: {chain.answers} is not a file on this machine: not hashed (135.3, item 3)" in problem_lines(result, 2)
    assert f"answers: {chain.answers} is not a file on this machine: not hashed (135.3, item 3)" in problem_lines(
        result, "record"
    )
    assert not any("does not hash" in d for d in links(result)[1]["details"] + links(result)[2]["details"])
