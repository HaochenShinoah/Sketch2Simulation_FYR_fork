# B-S2 progress (agents A1, A2, A3 and their shared harness)

## Working folder and branch

- Machine A (not machine B), by Haochen's decision of 1 December 2026, about 22:45 (amendment 7, item 1; see "Decisions received").
- Working folder: `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\b-s2-agents-6adc5e` (a worktree folder the app made for this session). It replaces `C:\work\wt_b-s2` everywhere the start prompt names that folder. No `git worktree add` was run.
- Branch: `sprint/b-s2-agents`, cut from the head of `origin/sprint/dec7` at d68d9a9 (amendment 7), checked out only in that folder. Upstream: `origin/sprint/b-s2-agents`.
- Python: `C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe`, run from inside the working folder; `import sketch2sim` resolves to `<working folder>\sketch2sim\__init__.py` (checked 1 Dec, 22:45).

## Questions for Haochen

1. **The key file for L0.** L0 (one live call through the harness, gate G1) runs from the working folder above. `sketch2sim\config.py` reads the key file from the folder a command runs in and from the repository root, which are both this folder. So the key file goes to: `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\b-s2-agents-6adc5e\.env` (git ignores it there). Nothing else is needed from you; the one command is under "L0" below. The session checks only that the file exists; it never reads, prints or copies it.
2. **The pin (amendment 6, B-S2 item 4).** Proposed entries, fixed at L0 unless you or the advising session change them first: see "The pin" below. The effort `high` and the output cap 32000 are the brief's DEFAULT placeholders (brief section 10).
3. **A1's fallback constants.** `FALLBACK_SPAN` 0.25 (base +- 25 % for a positive ratio-scale quantity) and `FALLBACK_CONFIDENCE` 0.3 are the brief's placeholders (brief section 4, step 3; FACTS.md, four_agents), not handbook values. They act only in a fallback, which makes a run a step (amendment 6). Keep them, or name the handbook value that replaces them.
4. **The structural tier (the column's stage count) gets its bounds from the model too.** It is held during every search this week, but `check_ready_for_search` needs its `lower`, `upper` and `initial`, and decision 11 says the model sets every bound; so A1 asks the model for whole-number bounds around its base value, and code checks them. The other way: copy the skeleton's structural entries unchanged. Built as the first; say if you want the second.
5. **The fallback's temperature half-width.** The brief asks for "base +- the CSV's DEFAULT temperature span" for a temperature; no handbook prints a span to search, so the table's row HX-06 uses the minimum approach of Turton Table 11.11, rule 6 (10 K) as that half-width. Keep, or name another value.

## Done

| Step | What | Tests | Commit |
|---|---|---|---|
| 0 | Branch, working folder, this note | none yet | ab573cf |
| 1 | The harness `sketch2sim/optim/agents/_harness.py` (+ `agents/__init__.py`), the guard `tests/optim/agents_guard.py` (fixture `no_live_llm`, fake `ScriptedModel`), `tests/optim/test_agents_harness.py` | `test_agents_harness.py`: 31 passed; ruff clean | 936acd9 |
| 1b | L0 prepared: `sketch2sim/optim/agents/live_check.py` subcommand `smoke`, `tests/optim/test_agents_live_check.py`; the command under "L0" | `test_agents_*.py`: 38 passed | 8e4d260 |
| 2 | A2: `sketch2sim/optim/agents/a2_strategy.py` (`choose_e4`, `make_e4_chooser`, `call_a2`, `check_answer`), `tests/optim/test_agents_a2.py`, with the integration test in the stand-in four-phase search (`engine.loop.default_e4` monkeypatched with A2's chooser; the record's `e4.source` is `llm`, the search reaches its stop rule) | `test_agents_*.py`: 56 passed (A2: 18) | 55f9abe |
| 3a | A1 on cs4's path (the skeleton path): `sketch2sim/optim/agents/a1_variables.py` (`load_base_inputs`, `propose`, `skeleton_slots`, `build_input`, `check_answer`, `fallback_file`, `load_handbook`), `tests/optim/test_agents_a1.py` on a made-up flowsheet and base folder | `test_agents_*.py`: 85 passed (A1: 29) | 5ba756e |
| 3b | `sketch2sim/optim/agents/handbook_heuristics.csv`: 28 general rows by unit kind (valve, compressor, heater, cooler, air cooler, column, any), every one DEFAULT with table, rule and PDF page of Turton et al. 2012, 4th ed., chapter 11 (Tables 11.8, 11.10, 11.11, 11.13, 11.14, 11.18; physical PDF pages 384 to 392; the e-book prints no page numbers), read on the page images in the handbook folder; numbers and locators only, no text quoted, no row tied to a process or mixture. A1: a row is shown with a slot of its unit kind and slot name; it may be cited when it is in the slot's unit; its range binds the bounds only when it is a range of the slot's own quantity | `test_agents_*.py`: 89 passed (A1: 33) | 2016bcc |
| 4 | A3: `sketch2sim/optim/agents/a3_tradeoff.py` (`build_tables`, `check_answer`, `fallback_answer`, `write_tradeoff`, `recheck`, `render_markdown`), `tests/optim/test_agents_a3.py` on a made-up front of four points | `test_agents_*.py`: 107 passed (A3: 18) | bbcce17 |
| 5a | `live_check` subcommands `a1`, `a2`, `a3` (A-S1's model checks without HYSYS): stored inputs read only (A3 on a copy of the front files), outputs only in the check's own run folder, printed: outcome, error classes, problem counts, field names; `screening_from_folder` rebuilds A2's Morris result from a stored search folder | `test_agents_*.py`: 112 passed (live_check: 12) | 88e5c27 |
| 3c | A1's slot path: `sketch2sim/optim/agents/a1_slots.py` (`slots_for`, `slot_id`), A1 generalized for a file without a skeleton (the three process objectives, no constraint; `base_read_keys`), `tests/optim/test_agents_a1_slots.py` on a made-up pump, heater, mixer, flash drum, tee, valve and column | `test_agents_*.py`: 118 passed (slots: 6) | 247ef46 |
| 3d | A-S3's request: A2's chooser never raises inside a run; a fault of A2's own code or a refused pin gives `default_e4` labelled `a2_fallback: agent_error`, recorded by the new `_harness.record_agent_error` (fallback reason `agent_error`, counted by `summarize`); every A2 output round-trips through `E4Fields.from_json` | `test_agents_a2.py` + harness: 52 passed | 054d0e8 |

## Next step

Step 5b: the integration of brief section 4, step 5, once A-S3's `e4_chooser` keyword (in `engine/loop.py`) and A-S1's agent hooks (in `run_search.py`) are on a pushed branch: pull nothing into this branch; read them with `git show`, then a stand-in end-to-end test in `tests/optim/test_agents_*.py` that drives A1, the engine with A2's chooser through `e4_chooser`, and A3 on the stand-in, and `summarize` on that run folder. At 23:45 on 1 Dec A-S3's hook is on `origin/sprint/a-s3-hook` (2627489: `run_search(..., e4_chooser=...)`, the chooser's fields checked through `E4Fields.from_json`); A2's integration test already passes the chooser as `e4_chooser` when the engine has the keyword (4997748) and patches `default_e4` until then. A-S1's agent hooks (its step 7) are not on origin yet. Until then: answer requests (`git fetch`, the other notes), keep the suite green, and L0 when the key file is in place (question 1). After step 5: one review agent over the B-S2 diff (brief section 9); not earlier, because tonight four sessions share machine A's account (amendment 7, item 4).

Order changed on 1 Dec, 23:25: A3 and the `live_check` subcommands come before A1's slot path, because the minimum target needs A3 and A-S1's model checks, while the slot path serves only new cases, which are the stretch goal (RULES.md section 1, order of priority).

## A1's slot path as built (a new case, no skeleton)

- Slots by unit kind, following B-S1's spec-loop templates (BRIEF_B-S1_spec_loop.md, step 5) so that no slot over-specifies a unit: heater or cooler: the outlet temperature on the product stream; pump or compressor: the outlet pressure on the product stream; a two-outlet tee: the split of outlet 0; a column: the top-stage pressure on `<column>/<tray section>` (the D0 record's `columns`), each active spec of recovery or reflux type (from `spec_manifest.json` when it lists the column's specs with `active` and a `role` other than `fixed`, else from the D0 record's `handle_table`), and the stage count as a structural entry. Mixers, flash drums, valves and any other TypeName get no slot; `A1Result.no_slot` lists each with its reason, and a slot without a base value is listed there too.
- Two departures from the brief's list, with the reason: no heater or cooler outlet pressure (B-S1's template specifies their pressure drop, so writing the outlet pressure would over-specify the unit), and no flash feed temperature or pressure (the feed of a flash drum is the product of the unit before it, whose own slot already writes it, or of a mixer or valve, whose outlet is calculated).
- Without a skeleton the file holds the three process objectives (`capex_MUSD`, `opex_MUSD_y`, `co2e_kg_t`) and no constraint; the model's optional catalogue constraints of the brief are not built (open, after the stand-in end-to-end test).

## A1 as built (skeleton path)

- Call (A-S1, step 7): `inputs = a1_variables.load_base_inputs(<base folder>, skeleton=<the --variables file>)`, then `result = a1_variables.propose(inputs, ctx, reader=<reader or None>)`; write `result.variables_json` to `<run folder>\variables.json`. `result.outcome.source` is `llm` or `fallback` (the switch for tries of record ends on `fallback`). `propose` raises `A1InputError` before any call when a handle is not one E1 writes, its write is not a verified registry entry, a slot has no base value, or `agents\a1_input.json` exists already (A1 runs once per folder).
- Base values, in this order: `base_reads.json` of the base folder (key `<object>|<name>|<member>|<unit>`), the `reader` (called with `constraints.Read(object, name, member = the leading identifier, unit = the variable's unit)`), the skeleton's own `initial`. A `Read` carries no `index` and no `spec`, so a reader cannot tell two specs of one column apart; on cs4 `reader=None` makes A1 take the skeleton's `initial` values, which A-S1 checked against run 6 (A-S1's note, "Next step" 1). `a1_input.json` names the source of each base value.
- Held: a skeleton variable with `opposed_by: []` is held and stays held; the model's `keep: false` holds a variable at its base value with `opposed_by: []` (never removed). A kept variable carries the model's `opposed_by`, which must name objective or outcome-constraint ids.
- The skeleton's handles are copied unchanged into the output (E1's `write_kind` reads `written_as`); the prompt gets only their structural fields and `written_as_rule: true`. Constraints, objectives, `reported`, `identifier_rule` and `reference_point` are copied unchanged; constraints reach the prompt without `class` and without free text (`note`, `from`, `source`, `slack_scale`, `handled_by`, `enforced_by`).
- Registry mapping found (amendment 6, B-S2 item 5; `hysys_com_facts.json` and `evaluator.Evaluator._write`, 1 Dec): E1's write kind -> the verified registry entry it uses: `set_value` on a stream -> `material_stream` `<Member>.SetValue` (call); `set_value` on a tray section -> `tray_section` `<Member>.SetValue` (call), e.g. `TopStagePressure.SetValue`; `ratio_flow` -> `material_stream` `MolarFlow.SetValue` (call); `tee_split` -> `tee` `SplitsValue` (put); `spec_goal` -> `column_specification` `GoalValue` (put); `bed_length` -> `pfr` `TubeLengthValue` (put). An `operation` handle of a `tee_split` or `bed_length` must also be a `teeop` or `pfreactorop` in the D0 record's `structure_operations` (`specification.KIND_OF_TYPE`). The registry names stream writes as `Temperature.SetValue`, `Pressure.SetValue`, `MolarFlow.SetValue` with access `call`; it has no `put` entry for them.

## A2 as built

- The model sees, per searched variable: score (largest normalized mu*), rank, normalized mu* per usable metric, effects survived of r, the under-sampled flag, bounds, upper/lower and whether a log scale is allowed; then the default's choice and its rules, and what it may choose. No drawing, no case text.
- Checked in code: ids distinct and searched; at d <= 6 every searched id kept; at d > 6, `min(6, n_scored)` to `min(8, n_scored)` of the default's ranked first 8, plus every under-sampled or no-mu* variable (the default keeps all of those whatever their rank), nothing else; a log scale only for a kept id with lower > 0; a non-empty reason (cut to 300 characters).
- Output: `E4Fields(active in the file's order, {id: "log"}, source "llm", rules {"kept": "A2: <reason>", <must-keep id>: default_e4's own text, "a2_call_id": <call id>})`. Fallback: `default_e4(result, spec)` with `rules["a2_fallback"] = <reason>` and `rules["a2_call_id"]`. No usable metric or no result: A2 is not called; `default_e4` with `rules["a2_not_called"]`.
- Read-back of a stored search folder (amendment 6, B-S2 item 7): yes, for A2. The search folder's `screening.json` (`loop.Search._screening_json`) holds `r`, `metrics_used`, `metrics_skipped`, `ranges`, and per variable `effects_survived`, `mu_star`, `normalized_mu_star` and `score`; with the folder's `variables.json` (`SearchSpec.from_variables`) that is everything A2's prompt and check use. It does not hold the effects themselves (only their counts per metric), so the rebuilt `ScreeningResult` serves A2 and `live_check`, not the engine's `one_signed`. `live_check a2 --search-folder <folder>` (step 5a, 88e5c27) does that for A-S1's model check.

## The harness as built (for A-S1, A-S3, B-S1)

- Interface of brief section 7, with one change for the per-agent pin (amendment 6, B-S2 item 3 (c)): `AgentContext(log_dir, live=False, model=None, effort=None, max_output_tokens=None, deadline_s=None, call=None)`. A field left at `None` takes the fork's configuration's model and the agent's own entry of `_harness.AGENT_PIN` (A1, A2, A3, A4, L0), so one context serves every agent of a run. A4 gets 120 s and effort `low` from its entry unless A-S3 asks for another entry (a request in A-S3's note).
- `run_agent(...)` as in brief section 7. Fallback reasons: `rejected_3`, `llm_error`, `deadline`, `pin_not_kept` (the outcome of the last try), `llm_disabled` (no call made), and `agent_error` (written by `record_agent_error` when an agent's own code fails around the call; A2 uses it so that its chooser never raises). Under pytest a call without `ctx.call` raises `LiveCallRefused`, live or not. A live call needs `ctx.live` and `S2S_OPTIM_LIVE_LLM=1`, and a live call that names another model than the configuration's raises `PinMismatch`.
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

Prepared (step 1b). One call through the harness with a tiny strict schema (an enum, an integer, a nullable number, an array of objects) and no case data; it fixes the pin entry of the agent `L0` and shows whether the model takes the strict schema at effort `high` with nothing stripped. It waits for the key file (question 1). The one command, in PowerShell, from the working folder:

```
cd C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\b-s2-agents-6adc5e; $env:S2S_OPTIM_LIVE_LLM='1'; $env:S2S_LLM_TIMEOUT='600'; C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe -m sketch2sim.optim.agents.live_check smoke --live --log-dir C:\work\Sketch2Simulation_FYR_fork\logs\notes_A\b-s2_L0
```

- It refuses (exit 2, no call) without the flag, without a key, or with a client time limit above 600 s, and refuses a second live L0 into the same folder unless `--again` is given. Exit 0: accepted with nothing stripped; exit 1: the fallback (the tries say why).
- It prints one JSON object: call id, source, fallback reason, per try the outcome, error class, `finish`, `stripped_params`, `omitted_params`, seconds and token counts, and the pin entry. No prompt, key or header.
- The log stays in `C:\work\Sketch2Simulation_FYR_fork\logs\notes_A\b-s2_L0` (git-ignored, machine A's notes folder): `llm_calls.jsonl`, `L0_<call id>.json`, `model_pin.json`.
- Dry run done on 1 Dec, about 23:00 (the same command without `--live` and without the flag): it printed the plan with model `gpt-6-astra` (the configuration's default; the key file may change it if it sets the models), api `responses`, background mode on, client limit 600 s; it named the two missing things (the flag, the key) and made no folder.
- After L0: its outcome, the pin entry and the token counts go into this note; if the schema was downgraded or the effort lowered, the same hour, under "Questions for Haochen", and the pin is set to what the model accepts before any other live call (amendment 6, B-S2 item 4; PLAN.md gate G1).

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

Answers to requests addressed to B-S2 (read 1 Dec, about 23:40, at the branch heads of A-S1, A-S2, A-S3 and A-S3's hook branch):

- A-S3, "`make_e4_chooser(ctx)` should never raise; its fields must be `E4Fields` that `E4Fields.from_json(e4.as_json())` reads back": done at 054d0e8. A fault of A2's own code or a refused pin returns `default_e4`'s fields labelled `rules["a2_fallback"] = "agent_error"` with an error record (`_harness.record_agent_error`); the pytest guard's `LiveCallRefused` alone passes through (it never happens outside a test). The llm, fallback and not-called outputs are checked to round-trip through `E4Fields.from_json` (ids distinct and searched, `scaling` values `log` only, for kept ids, every `rules` value a string).
- A-S3, the requests of its brief section 7 (harness interface unchanged, a pin per agent, every exception caught, A4 counted by `summarize`): all on `sprint/b-s2-agents` since 936acd9; `summarize` counts A4 like the others, and now also the fallback reason `agent_error`.

- **A-S1** (for your model checks without HYSYS, Thursday 14:00 to 19:00, run detached at a B-S2 commit at or after 88e5c27 in `C:\work\wt_a_runs`, which needs the key file; amendment 6, A-S1 item 6). One command per agent, PowerShell, from that folder; each prints only outcomes, error classes, problem counts and field names, and refuses a run folder that holds a record of its agent already (`--again` overrides). The client limit must not exceed the agent's deadline per try (A1 and A3 600 s, A2 300 s):
  - A1: `$env:S2S_OPTIM_LIVE_LLM='1'; $env:S2S_LLM_TIMEOUT='600'; C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe -m sketch2sim.optim.agents.live_check a1 --live --base <the cs4 plain base folder> --skeleton <the skeleton variables file> --run-folder <runs\cs4_agentcheck_a1, full path>`. With no `base_reads.json` in the base folder, A1 takes each base value from the skeleton's `initial` (your choice of 1 Dec); a variable without one is refused before any call. The skeleton may hold bounds: A1 drops `lower`, `upper`, `class`, `confidence` and `justification` before the prompt.
  - A2: `$env:S2S_OPTIM_LIVE_LLM='1'; $env:S2S_LLM_TIMEOUT='300'; ... live_check a2 --live --search-folder <milestone 4's search folder> --run-folder <runs\cs4_agentcheck_a2, full path>` (reads `screening.json` and `variables.json` there, read only).
  - A3: `$env:S2S_OPTIM_LIVE_LLM='1'; $env:S2S_LLM_TIMEOUT='600'; ... live_check a3 --live --search-folder <milestone 4's search folder> --run-folder <runs\cs4_agentcheck_a3, full path>` (copies `pareto_front.json` and `hv_history.csv` into `<run folder>\search`, reads `evaluations.jsonl` read only, then re-runs A3's check).
  - In `run_search.py` (your step 7): A1 = `a1_variables.load_base_inputs(base, skeleton=<--variables>)` then `a1_variables.propose(inputs, ctx, reader=None)` (see "A1 as built"); A2 = `a2_strategy.make_e4_chooser(ctx)` into `e4_chooser`; A3 = `a3_tradeoff.write_tradeoff(<search folder>, <ledger rows>, base_case_id, ctx)`, and `a3_tradeoff.recheck(...)` for the check command's line 5; `_harness.summarize(<run folder>\agents)` for `summary.json`. One `AgentContext(log_dir=<run folder>\agents, live=...)` serves all three: each agent takes its own pin entry.
- **A-S3**: A4's pin entry in `_harness.AGENT_PIN` is effort `low`, output cap 16000, deadline 120 s (decision 9). If A4 needs another effort or cap, write it in your note before A4's first live call: the entries are fixed at each agent's first live call in a folder. `run_agent(agent="A4", ...)` and `record_outcome(ctx, call_id, {...})` are on `sprint/b-s2-agents` since 936acd9.
- **B-S1** (for your plain base folder's `base_reads.json`, which A1 reads offline for a new case): A1 looks up `<object>|<name>|<member>|<unit>` as BASE_FOLDER.md gives it, with two refinements, most specific first: a column specification's goal under `column_spec|<column>/<spec name>|GoalValue|-`, and a tee's split under `operation|<tee>|SplitsValue[<index>]|-`, because the plain key cannot tell two specs of one column, or the two outlets of a tee, apart. Please write those keys (or name yours in your note). A1's slots are the values your templates specify (heater or cooler outlet T, pump or compressor outlet P, tee split, column top pressure and its recovery or reflux spec, stage count); if your `spec_manifest.json` marks values `tunable` with a `variable_id` (as D1's does), say so: A1 would then take its slots from those marks.
- **B-S1**: the reader call of the value agent uses `agent="reader"`, the one agent name that may send `images_b64`; any other name (the filler's `A1` included) raises `HarnessError` when given an image. The filler's calls take A1's pin entry (effort `high`, 600 s).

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
