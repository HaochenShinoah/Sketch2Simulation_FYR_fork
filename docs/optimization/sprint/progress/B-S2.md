# B-S2 progress (agents A1, A2, A3 and their shared harness)

## Working folder and branch

- Machine A (not machine B), by Haochen's decision of 1 December 2026, about 22:45 (amendment 7, item 1; see "Decisions received").
- Working folder: `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\b-s2-agents-6adc5e` (a worktree folder the app made for this session). It replaces `C:\work\wt_b-s2` everywhere the start prompt names that folder. No `git worktree add` was run.
- Branch: `sprint/b-s2-agents`, cut from the head of `origin/sprint/dec7` at d68d9a9 (amendment 7), checked out only in that folder. Upstream: `origin/sprint/b-s2-agents`.
- Python: `C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe`, run from inside the working folder; `import sketch2sim` resolves to `<working folder>\sketch2sim\__init__.py` (checked 1 Dec, 22:45).

## Questions for Haochen

1. **The key file for L0.** L0 (one live call through the harness, gate G1) runs from the working folder above. `sketch2sim\config.py` reads the key file from the folder a command runs in and from the repository root, which are both this folder. So the key file goes to: `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\b-s2-agents-6adc5e\.env` (git ignores it there). Nothing else is needed from you; the one command is under "L0" below. The session checks only that the file exists; it never reads, prints or copies it.
2. **The pin (amendment 6, B-S2 item 4).** Proposed entries, fixed at L0 unless you or the advising session change them first: see "The pin" below. The effort `high` and the output cap 32000 are the brief's DEFAULT placeholders (brief section 10).

## Done

| Step | What | Tests | Commit |
|---|---|---|---|
| 0 | Branch, working folder, this note | none yet | ab573cf |
| 1 | The harness `sketch2sim/optim/agents/_harness.py` (+ `agents/__init__.py`), the guard `tests/optim/agents_guard.py` (fixture `no_live_llm`, fake `ScriptedModel`), `tests/optim/test_agents_harness.py` | `test_agents_harness.py`: 31 passed; ruff clean | 936acd9 |

## Next step

Step 1b: L0 prepared as one command in `sketch2sim/optim/agents/live_check.py` (subcommand `smoke`), with its stand-in test in `tests/optim/test_agents_live_check.py`; the command written under "L0" below. Then step 2, A2 (`a2_strategy.py`, `tests/optim/test_agents_a2.py`; brief section 4, step 2).

## The harness as built (for A-S1, A-S3, B-S1)

- Interface of brief section 7, with one change for the per-agent pin (amendment 6, B-S2 item 3 (c)): `AgentContext(log_dir, live=False, model=None, effort=None, max_output_tokens=None, deadline_s=None, call=None)`. A field left at `None` takes the fork's configuration's model and the agent's own entry of `_harness.AGENT_PIN` (A1, A2, A3, A4, L0), so one context serves every agent of a run. A4 gets 120 s and effort `low` from its entry unless A-S3 asks for another entry (a request in A-S3's note).
- `run_agent(...)` as in brief section 7. Fallback reasons: `rejected_3`, `llm_error`, `deadline`, `pin_not_kept` (the outcome of the last try), `llm_disabled` (no call made). Under pytest a call without `ctx.call` raises `LiveCallRefused`, live or not. A live call needs `ctx.live` and `S2S_OPTIM_LIVE_LLM=1`, and a live call that names another model than the configuration's raises `PinMismatch`.
- Images: only `agent="reader"` may send `images_b64` (B-S1's reader call); any other agent name raises `HarnessError` (RULES.md rule 16).
- `agents\model_pin.json` = `{"format": "b-s2-pin-1", "agents": {<agent>: {model, effort, max_output_tokens, deadline_s, harness_version, live, api, client_timeout_s, background, fixed_at_utc, first_call_id, code_commit}}}`. A later call of the same agent must repeat `model, effort, max_output_tokens, deadline_s, harness_version, live`, else `PinMismatch` before any try.
- `agents\llm_calls.jsonl`: one line per try with the fields `_harness.TRY_FIELDS` (brief section 6, plus `deadline_s`, `n_images`, `llm_duration_s`, `error_class`, `harness_version`). `agents\<agent>_<call_id>.json`: format `b-s2-agent-record-1`, with `source`, `fallback_reason`, `tries`, `try_outcomes`, `errors`, `accepted_try`, `answer`, `value`, `pin`, `live`, `mode`, and the transcript. `record_outcome(ctx, call_id, {...})` sets `action_outcome` and appends to `action_outcomes`.
- `summarize(log_dir)`: per agent `calls` (distinct call ids in `llm_calls.jsonl`), `records`, `tries`, `live_tries`, `accepted_on_try` {"1","2","3"}, `outcomes`, `source_llm`, `fallbacks` by reason, `tokens` {input, output, reasoning, total}, `latency_s` {median, max}; plus `totals`.

## The pin (proposed; fixed at L0)

| Agent | Model | Effort | Output cap | Deadline per try |
|---|---|---|---|---|
| A1 | the one model the fork's configuration uses (`config.model_table()`, every role but embeddings; `gpt-6-astra` by default, config.py 180-198); the harness names no model | high | 32000 | 600 s |
| A2 | same | medium | 32000 | 300 s (HYSYS is held while A2 thinks) |
| A3 | same | high | 32000 | 600 s |
| A4 (A-S3's agent; its entry is held in the harness for A-S3) | same | low | 16000 | 120 s (decision 9) |
| L0 (the harness smoke) | same | high | 32000 | 600 s |

L0 checks the strict schema at effort `high` with nothing stripped. `medium` and `low` are not checked by L0 (one call); a rejection of either would show as a try with the outcome `pin_not_kept` in the first model check of A2 (A-S1) and of A4 (A-S3), before any run of record.

## L0

(prepared in step 1; the one command goes here)

## HYSYS runs

None. This stream never starts HYSYS and opens no `.hsc`.

## Live model calls

None so far (count: 0). L0 waits for the key file (question 1).

## Decisions received

- **Machine A** (Haochen, 1 Dec, about 22:45; amendment 7, item 1): B-S2 runs on machine A from Tuesday night, in its own worktree folder, on `sprint/b-s2-agents`; it never starts HYSYS; its model checks fall under machine A's standing permission (amendment 6); everything before the first live call is done on stand-ins; the first live call waits for the key file, which only Haochen copies (Wednesday 13:00 or later). Machine A runs four build sessions on one account this night and morning (amendment 7, item 4); steps are kept small and pushed one by one.
- **Amendment 1** (cost rules, A-S2 and A-S1): received; nothing for B-S2.
- **Amendment 2** (test values stay out of builder-facing documents): received. This session never read the section `simple_test_cases` of `FACTS.md` (only the heading list of `FACTS.md` and its section `four_agents`, which the brief points to). From `FREEZE.md` it read the Status, the table "Development cases", the section "Search profile, order and commands" and the rules of the freeze; a heading listing of `FREEZE.md` showed the titles of its other sections, none of which was opened, and nothing of those titles is used.
- **Amendment 3** (a new case through the cost estimate and the launcher): received; A-S1's item 2 makes `--variables` optional with `--agents on`, so A1's slot path (`a1_slots.py`) is what a new case uses.
- **Amendment 4** (the input side of a new case): received. The harness passes `images_b64` only to the reader call of B-S1's value agent; A1 to A3 and the filler send none, and a harness test asserts it. A1 also runs offline on the crop's and Oracle 3's `base_reads.json` once their base folders exist (test-side work, after A1 to A3 are pushed). The `case_basis.py` part is moved to C-CB by amendment 6.
- **Amendment 5** (rules for every stream): received. Progress notes name a test by name and unit types only; requests travel through git; the resume prompt is RULES.md section 7's (below); handover pointers read as PLAN.md and AMENDMENTS.md.
- **Amendment 6** (the minimum target): received. Order of work: the harness, L0, A2, A1 on cs4's path, A3, then `summarize`. Due: A2 Wednesday 17:00, A1 Thursday 18:00, A3 Friday 11:00, integration Friday 12:00. `case_basis.py` is not this stream's file. Harness additions (a) every exception of a model call is a failed try `llm_error`; (b) the call runs in a daemon thread; (c) `model_pin.json` holds one entry per agent; (d) a try with non-empty `stripped_params` is a failed try `pin_not_kept`. The model is the fork's configuration's; no stream names another (so the brief's override `S2S_OPTIM_AGENT_MODEL` is not built). A1 drops `lower`, `upper`, `class`, `confidence`, `justification` from a skeleton before it builds a prompt and writes `agents\a1_input.json`; a held variable stays held. A3's number check accepts a number written with fewer digits when the table value rounds to it; counts are table cells. New file `agents\live_check.py`. The model checks of A1 to A3 on cs4 run on machine A by A-S1, and B-S2 gets back error classes and field names only.
- **Amendment 7** (Wednesday starts at 13:00): received. Gate G1 moves to Wednesday 14:00 (harness pushed; the first live call accepted once the key file is in place). Merge 1 stays at 18:00 for machine A's streams, B-S2 included.

## Requests to other streams

None yet.

Read at this step (1 Dec, about 22:50, `git fetch`): `progress/A-S1.md` at f09cbe3 and `progress/A-S2.md` on `origin/sprint/a-s2-screening-capex`; neither holds a request to B-S2. A-S1 chose to give A1 the skeleton's `initial` values as its base values for cs4 (amendment 6, A-S1 item 1, option 1).

## Resume prompt

```
You continue sprint work stream B-S2 on machine A, in the working folder that progress/B-S2.md names.
Read docs/optimization/sprint/RULES.md, briefs/BRIEF_B-S2_agents.md, briefs/AMENDMENTS.md and progress/B-S2.md in full.
git fetch; stay on sprint/b-s2-agents in that folder (never switch to a branch that a worktree folder holds); git pull --ff-only.
Read the requests addressed to B-S2 in the other branches' progress notes and in REHEARSALS.md.
Do the next step named in the progress note, editing only files your stream owns.
Commit and push after each step and update the progress note. HYSYS only under the light gate.
```
