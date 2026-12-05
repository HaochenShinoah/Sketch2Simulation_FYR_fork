"""Write B-S2's three facts files for the advising session's readers (amendment 181, 181.3, item 9a, and its
message of about 20:25 UTC): the basis agent's six off and on calls from the build 07189bc, A1's six off and
on calls from 61ca97d, and A3's formal live check from 61ca97d.

Every fact comes from the run folders' own records (the call records, agents/llm_answers.jsonl) and from the
outputs of the checks as they ran (the runner logs, the live_check reports and the check scripts' outputs,
named with their SHA-256 under "made_from"). No value of a choice is read into these files: names, counts,
patterns and booleans only. A pattern lists the calls in the order off 1, on 1, off 2, on 2, off 3, on 3;
A is the value of off 1, B the next value met, and so on, so two calls hold the same value exactly when they
hold the same letter. The pair counts are computed from the patterns: within the off arm (3 pairs), within
the on arm (3 pairs) and between the arms (9 pairs).

Usage: python -I -X utf8 b2r4_facts.py <notes_A folder> <scratch folder> <out folder>"""
import hashlib
import json
import re
import sys
from itertools import combinations, product
from pathlib import Path

NOTES, SCRATCH, OUT = (Path(a) for a in sys.argv[1:4])
ORDER = ["off_1", "on_1", "off_2", "on_2", "off_3", "on_3"]
OFF_POS, ON_POS = [0, 2, 4], [1, 3, 5]
MADE_FROM: dict[str, dict[str, str]] = {"basis": {}, "a1": {}, "a3": {}}


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path: Path, group: str) -> str:
    """The file's text, with a byte order mark and CR LF line ends taken out (PowerShell wrote the outputs);
    its SHA-256 is that of the bytes as stored."""
    MADE_FROM[group][label(path)] = sha(path)
    return path.read_bytes().decode("utf-8-sig").replace("\r\n", "\n")


def label(path: Path) -> str:
    """A file's name in made_from: under the notes folder as logs\\notes_A\\..., under this session's scratch
    folder (outside the repository) as scratch\\..."""
    for root, name in ((NOTES, "logs\\notes_A"), (SCRATCH, "scratch")):
        try:
            return name + "\\" + str(path.relative_to(root))
        except ValueError:
            continue
    raise ValueError(f"{path} lies under neither root")


def read_json(path: Path, group: str):
    return json.loads(read(path, group))


def runner_exits(path: Path, group: str) -> dict[str, int]:
    exits = {}
    for line in read(path, group).splitlines():
        m = re.match(r"(\w+) end \S+ exit (-?\d+)", line)
        if m:
            exits[m.group(1)] = int(m.group(2))
    return exits


def answers_log(folder: Path, group: str) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for raw in read(folder / "agents" / "llm_answers.jsonl", group).splitlines():
        if raw.strip():
            row = json.loads(raw)
            out.setdefault(row.get("call_id"), []).append(row)
    return out


def call_facts(record: dict, answered: list[dict]) -> dict:
    accepted = record.get("accepted_try")
    models = sorted({a.get("answered_model") for a in answered if a.get("try") == accepted})
    return {
        "call_id": record["call_id"],
        "model_pinned": (record.get("pin") or {}).get("model"),
        "model_answered": models[0] if len(models) == 1 else models,
        "response_id_filled": all(bool(a.get("response_id")) for a in answered if a.get("try") == accepted),
        "try": accepted,
        "tries": record.get("tries"),
        "code_commit": record.get("code_commit"),
        "started_utc": record.get("started_utc"),
        "finished_utc": record.get("finished_utc"),
    }


def own_check(record: dict) -> dict:
    return {
        "source": record.get("source"),
        "fallback_reason": record.get("fallback_reason"),
        "try_outcomes": record.get("try_outcomes"),
        "problems_per_try": [len(e) for e in record.get("errors") or []],
    }


def pairs(pattern: list[str]) -> dict:
    off = [pattern[i] for i in OFF_POS]
    on = [pattern[i] for i in ON_POS]
    w_off = sum(1 for a, b in combinations(off, 2) if a != b)
    w_on = sum(1 for a, b in combinations(on, 2) if a != b)
    btw = sum(1 for a, b in product(off, on) if a != b)
    return {
        "differing_pairs_within_off_of_3": w_off,
        "differing_pairs_within_on_of_3": w_on,
        "differing_pairs_between_arms_of_9": btw,
        "within_off_at_least_as_often_as_between": (w_off / 3) >= (btw / 9),
    }


def header(name: str, build: str, note_block: str) -> dict:
    return {
        "format": "b-s2-check-facts-1",
        "what": name,
        "build": build,
        "machine": "A (no HYSYS)",
        "order": "the advising session's order of about 20:25 UTC on Sat 5 Dec; amendment 181, 181.3, item 9a",
        "note": f"docs/optimization/sprint/progress/B-S2.md, {note_block}",
        "pattern_order": ["off 1", "on 1", "off 2", "on 2", "off 3", "on 3"],
        "judged_against_cs4": False,
    }


# ----------------------------------------------------------------------------------------------- basis
def basis_facts() -> dict:
    r2 = SCRATCH / "r2_run"
    exits = runner_exits(r2 / "runner.log", "basis")
    replay = {}
    for line in read(r2 / "replay.txt", "basis").splitlines():
        m = re.match(r"\s*(off|on) (\d): call (\S+); answer dict; check gives (\w+) with (\d+) problems; "
                     r"finalize\(draft\) equals the written block \(cards and card inputs left out\): (True|False)",
                     line)
        if m:
            replay[f"{m.group(1)}_{m.group(2)}"] = (m.group(3), m.group(4), int(m.group(5)), m.group(6) == "True")
    assert sorted(replay) == sorted(ORDER), replay
    calls = []
    for k in ORDER:
        arm = k.split("_")[0]
        out_line = read(r2 / f"{k}.out.txt", "basis").splitlines()[0]
        m = re.match(r"basis: run (\S+): exit (\d+), (.+?); call (\S+): source (\w+), tries (\d+)", out_line)
        assert m, out_line
        run_id, call_id = m.group(1), m.group(4)
        folder = NOTES / f"b-s2_cards_basis_{arm}_r2"
        record = read_json(folder / "agents" / f"basis_{call_id}.json", "basis")
        answered = answers_log(folder, "basis").get(call_id, [])
        rp = replay[k]
        assert rp[0] == call_id, (k, rp, call_id)
        fact = {
            "call": k.replace("_", " "),
            "arm": arm,
            "run_folder": f"logs\\notes_A\\{folder.name}",
            "run_id": run_id,
            **call_facts(record, answered),
            "exit_code": exits[k],
            "run_report": m.group(3),
            "cards_shown": len((record.get("retrievals") or {}).get("ids") or []) if arm == "on" else None,
            "checks": {
                "the_call_itself": own_check(record),
                "replay_without_a_call": {
                    "problems": rp[2],
                    "result_type": rp[1],
                    "accepted_draft_equals_written_block": rp[3],
                    "how": "b2r2_replay.py: each stored answer handed to the same check as in the call; "
                           "card fields left out of the comparison (the replay's plan was the off one)",
                },
                "check_file": {
                    "applies": False,
                    "why": "the basis agent has no check_file; the stage writes its block only from an "
                           "accepted draft (STRUCTURE.md 4.3)",
                },
                "questions_json_in_the_folder": any(folder.rglob("questions.json")),
            },
        }
        calls.append(fact)
    # The choices that differ, from b2r2_choices.py's output (patterns only).
    text = read(r2 / "choices.txt", "basis")
    runs_line = next(line for line in text.splitlines() if line.startswith("runs:"))
    assert "['off 1', 'on 1', 'off 2', 'on 2', 'off 3', 'on 3']" in runs_line, runs_line
    choices, parts = {}, {}
    for line in text.splitlines():
        m = re.match(r"\s+'([^']+)': source \['(\w+)'\]; pattern ((?:[A-Z] ){5}[A-Z])", line)
        if m:
            choices[m.group(1)] = (m.group(2), m.group(3).split())
            continue
        m = re.match(r"\s*(part \w+|columns\['[^']+'\]\.\w+): pattern ((?:[A-Z] ){5}[A-Z])", line)
        if m:
            parts[m.group(1)] = m.group(2).split()
    assert len(choices) == 10, choices
    differing = {name: {"source": src, "pattern": " ".join(p), **pairs(p)}
                 for name, (src, p) in choices.items() if len(set(p)) > 1}
    derived = {name: {"pattern": " ".join(p), **pairs(p)}
               for name, p in parts.items() if ".hysys_" in name and len(set(p)) > 1}
    same = sorted(name for name, (_, p) in choices.items() if len(set(p)) == 1)
    data = header("the basis agent's six off and on calls on whole cs4 (the order of about 17:20 UTC)",
                  "07189bca (sprint/int-gen-1)", "the block of about 17:35 UTC (Sat 5 Dec)")
    data.update({
        "calls": calls,
        "choices_in_each_block": len(choices),
        "choices_that_differ_in_any_pair": differing,
        "numbers_derived_from_them_that_differ": derived,
        "choices_the_same_in_all_six": same,
        "by_design_of_the_arms": "the on blocks' inputs hold handbook_cards_sha256 and handbook_embedding_model; "
                                 "the off blocks' inputs hold no card key",
        "scripts": ["b-s2_check_onoff.py", "b2r2_replay.py", "b2r2_choices.py", "b2r2_prompt_check.py"],
    })
    return data


# ----------------------------------------------------------------------------------------------- A1
def a1_facts() -> dict:
    r3 = SCRATCH / "r3_run"
    exits = runner_exits(r3 / "runner.log", "a1")
    check_text = read(r3 / "a1_check.txt", "a1")
    replay = {}
    for m in re.finditer(r"== (off|on) (\d): folder (\S+);.*?\n  call (\S+):.*?\n.*?replay: check_answer gives (\w+) with "
                         r"(\d+) problems; draft equals the written variables\.json: (True|False); check_file of the "
                         r"written file: (\d+) problems", check_text, flags=re.S):
        replay[f"{m.group(1)}_{m.group(2)}"] = (m.group(3), m.group(4), m.group(5), int(m.group(6)),
                                                m.group(7) == "True", int(m.group(8)))
    assert sorted(replay) == sorted(ORDER), replay
    calls = []
    for k in ORDER:
        arm = k.split("_")[0]
        folder = NOTES / f"b-s2_cards_a1_{k}_r2"
        report_text = read(r3 / f"{k}.out.txt", "a1")
        report = json.loads(report_text[report_text.index("{"):])
        call_id = report["call_id"]
        recs = []
        for p in sorted((folder / "agents").glob("*.json")):
            if not p.name.startswith("A1_"):  # the call records only (glob is blind to case on Windows)
                continue
            r = read_json(p, "a1")
            if isinstance(r, dict) and r.get("agent") == "A1" and r.get("call_id") == call_id and "answer" in r:
                recs.append(r)
        assert len(recs) == 1, (k, len(recs))
        record = recs[0]
        answered = answers_log(folder, "a1").get(call_id, [])
        rp = replay[k]
        assert rp[0] == folder.name and rp[1] == call_id, (k, rp)
        shown = len((record.get("retrievals") or {}).get("ids") or []) if arm == "on" else None
        if arm == "on":
            assert shown == report["cards"]["shown"], (k, shown, report["cards"])
        calls.append({
            "call": k.replace("_", " "),
            "arm": arm,
            "run_folder": f"logs\\notes_A\\{folder.name}",
            **call_facts(record, answered),
            "exit_code": exits[k],
            "cards_shown": shown,
            "checks": {
                "the_call_itself": {
                    **own_check(record),
                    "live_check_file_problems": report.get("file_problems"),
                    "held_by_fallback": report.get("held_by_fallback"),
                    "fallback_problems": report.get("fallback_problems"),
                },
                "replay_without_a_call": {
                    "problems": rp[3],
                    "result_type": rp[2],
                    "draft_equals_written_variables_json": rp[4],
                    "how": "b-s2_a1_check_r2.py: the slots built again from the base, each stored answer handed "
                           "to a1_variables.check_answer, the validate of propose",
                },
                "check_file": {"problems": rp[5], "of": "the written variables.json"},
            },
            "counts": {key: report.get(key) for key in ("variables", "kept", "structural", "reactor_variables",
                                                        "reactor_kept", "no_slot", "not_offered")},
        })
    # The choices that differ: patterns from b-s2_a1_check_r2.py's output; pair counts computed from the
    # patterns and checked against b-s2_a1_spread_r2.py's output.
    choices = {}
    for m in re.finditer(r"  (variable|structural) '([^']+)': named ((?:[A-Z] ){5}[A-Z]);(?: keep ((?:[A-Z] ){5}[A-Z]);)?"
                         r" range ((?:[A-Z] ){5}[A-Z])(?: \(lower ((?:[A-Z] ){5}[A-Z]); upper ((?:[A-Z] ){5}[A-Z])\))?",
                         check_text):
        choices[m.group(2)] = {
            "kind": m.group(1),
            "named": m.group(3).split(),
            "keep": m.group(4).split() if m.group(4) else None,
            "range": m.group(5).split(),
            "lower": m.group(6).split() if m.group(6) else None,
            "upper": m.group(7).split() if m.group(7) else None,
        }
    assert len(choices) == 14, len(choices)
    spread = {}
    for m in re.finditer(r"(range|keep)\s+(\S+): differing pairs within off (\d)/3, within on (\d)/3, between (\d)/9;",
                         read(r3 / "spread.txt", "a1")):
        spread[(m.group(1), m.group(2))] = (int(m.group(3)), int(m.group(4)), int(m.group(5)))
    differing = {}
    for vid, c in choices.items():
        entry = {"kind": c["kind"]}
        for what in ("named", "keep", "range"):
            p = c[what]
            if p is None or len(set(p)) == 1:
                continue
            counts = pairs(p)
            got = spread.get((what, vid))
            assert got == (counts["differing_pairs_within_off_of_3"], counts["differing_pairs_within_on_of_3"],
                           counts["differing_pairs_between_arms_of_9"]), (what, vid, got, counts)
            entry[what] = {"pattern": " ".join(p), **counts}
            if what == "range":
                entry[what]["lower_pattern"] = " ".join(c["lower"]) if c["lower"] else None
                entry[what]["upper_pattern"] = " ".join(c["upper"]) if c["upper"] else None
        if len(entry) > 1:
            differing[vid] = entry
    names_differ = [vid for vid, c in choices.items() if len(set(c["named"])) > 1]
    keep_differ = [vid for vid, c in choices.items() if c["keep"] and len(set(c["keep"])) > 1]
    range_differ = [vid for vid, c in choices.items() if len(set(c["range"])) > 1]
    not_as_often = [vid for vid in range_differ if not differing[vid]["range"]["within_off_at_least_as_often_as_between"]]
    assert len(spread) == len(keep_differ) + len(range_differ), (len(spread), keep_differ, range_differ)
    data = header("A1's six off and on calls on the bench base runs\\cs4_base_run6b (the order of about 19:15 UTC)",
                  "61ca97de (sprint/int-gen-1)", "the block of about 19:35 UTC (Sat 5 Dec)")
    data.update({
        "calls": calls,
        "ids_offered": len(choices),
        "the_ids_shown_in_the_three_on_calls_are_the_same_and_in_the_same_order":
            "== the ids shown in the three on calls are the same and in the same order: True" in check_text,
        "ids_answered_that_were_not_offered":
            "none" if "== ids answered that were not offered: none" in check_text else "see the check output",
        "choices_that_differ_in_any_pair": differing,
        "summary": {
            "named_differ": names_differ,
            "keep_differ": keep_differ,
            "range_differ": len(range_differ),
            "range_within_off_at_least_as_often_as_between": len(range_differ) - len(not_as_often),
            "range_not_within_off_as_often": not_as_often,
        },
        "scripts": ["b-s2_check_onoff.py", "b-s2_a1_check_r2.py", "b-s2_a1_spread_r2.py", "b-s2_a1_justif.py"],
    })
    return data


# ----------------------------------------------------------------------------------------------- A3
def a3_facts() -> dict:
    r3a = SCRATCH / "r3_a3"
    runner = read(r3a / "runner.log", "a3")
    exits = runner_exits(r3a / "runner.log", "a3")
    before = dict(re.findall(r"^before (\S+) ([0-9a-f]{64})$", runner, flags=re.M))
    after = dict(re.findall(r"^after (\S+) ([0-9a-f]{64})$", runner, flags=re.M))
    counts_before = re.search(r"^before files (.+)$", runner, flags=re.M).group(1)
    counts_after = re.search(r"^after files (.+)$", runner, flags=re.M).group(1)
    report = json.loads(read(r3a / "a3.out.txt", "a3"))
    folder = NOTES / "b-s2_a3_3"
    recs = []
    for p in sorted((folder / "agents").glob("*.json")):
        if not p.name.startswith("A3_"):  # the call record only
            continue
        r = read_json(p, "a3")
        if isinstance(r, dict) and r.get("agent") == "A3" and r.get("call_id") == report["call_id"] and "answer" in r:
            recs.append(r)
    assert len(recs) == 1, len(recs)
    record = recs[0]
    answered = answers_log(folder, "a3").get(report["call_id"], [])
    check = read(r3a / "a3_check.txt", "a3")

    def flag(pattern: str) -> bool:
        found = re.search(pattern, check, flags=re.M)
        assert found, pattern
        return found.group(1) == "True"

    m = re.search(r"check_answer on the record's answer: problems (\d+) \| checked equals the written answer (True|False)",
                  check)
    dev = re.findall(r"dev call_(\d): (\S+) \| commit (\w+) \| inputs equal (True|False) \| system equal (True|False) "
                     r"\| user equal (True|False) \| schema equal (True|False)", check)
    assert len(dev) == 5, dev
    data = header("A3's formal live check (103.3, item 4), the seventh call of the order of about 19:15 UTC",
                  "61ca97de (sprint/int-gen-1)", "the block of about 19:40 UTC (Sat 5 Dec)")
    data.pop("pattern_order")
    data.update({
        "calls": [{
            "call": "A3 formal",
            "run_folder": f"logs\\notes_A\\{folder.name}",
            "input": "runs\\cs4_agents_220_1\\search\\a9b3bde3328c285ae1def55eeb4ebbaef1ce7ae610010169b79d9422f87263d6 "
                     "(the bench search's verified front, read only)",
            **call_facts(record, answered),
            "exit_code": exits["a3"],
            "cards_shown": None,
            "checks": {
                "the_call_itself": own_check(record),
                "the_runs_recheck": {"problems": report.get("recheck_problems")},
                "replay_without_a_call": {
                    "check_answer_problems": int(m.group(1)),
                    "checked_answer_equals_written_answer": m.group(2) == "True",
                    "recheck_problems": int(re.search(r"^recheck problems (\d+)$", check, flags=re.M).group(1)),
                    "copies_equal_the_source": [flag(r"^copy pareto_front\.json equal to the source's: (True|False)$"),
                                                flag(r"^copy hv_history\.csv equal to the source's: (True|False)$")],
                    "tables_sha256_equal_to_the_written": flag(r"tables sha equal to the written (True|False) \|"),
                    "table_sources_equal": flag(r"\| sources equal (True|False)$"),
                    "system_prompt_equal_to_the_record": flag(r"^system prompt \S+ \d+ chars \| equal to the record's (True|False)$"),
                    "user_prompt_equal_to_the_record": flag(r"^user prompt \S+ \d+ chars \| equal to the record's (True|False)$"),
                    "schema_equal_to_the_record": flag(r"^schema \S+ \| equal to the record's (True|False)$"),
                    "inputs_sha256_equal_to_the_record": flag(r"^inputs \S+ \| equal to the record's (True|False)$"),
                    "how": "b-s2_a3_check_r3.py, run with the build's code",
                },
                "check_file": {
                    "applies": False,
                    "why": "A3 has no check_file; its recheck reads the written a3_tradeoff.json again",
                },
            },
            "counts": {"tradeoffs": report.get("tradeoffs"), "relations": report.get("relations")},
            "source_files_unchanged": {
                "sha256_before_equals_after": before == after and len(before) == 4,
                "files": {name: h[:12] for name, h in sorted(before.items())},
                "file_counts_before": counts_before,
                "file_counts_after": counts_after,
            },
            "same_input_as_the_five_development_calls_of_506bd451": all(
                all(x == "True" for x in row[3:]) for row in dev),
            "development_calls": [row[1] for row in dev],
        }],
        "choices_that_differ_in_any_pair": "one call: no pair",
        "scripts": ["b-s2_a3_check_r3.py"],
    })
    return data


OUT.mkdir(parents=True, exist_ok=True)
for name, make, group in (("B-S2_facts_basis_r2_07189bca.json", basis_facts, "basis"),
                          ("B-S2_facts_a1_r2_61ca97de.json", a1_facts, "a1"),
                          ("B-S2_facts_a3_formal_61ca97de.json", a3_facts, "a3")):
    data = make()
    data["made_from"] = dict(sorted(MADE_FROM[group].items()))
    data["made_by"] = "b2r4_facts.py"
    path = OUT / name
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(name, "bytes", path.stat().st_size, "sha256", sha(path), "calls", len(data["calls"]))
