# Brief A-S3: self-correction, agent A4 (machine A)

Written 1 Dec 2026 (night) for a build session (Opus, maximum effort). Follow it literally. Where it says "check", read the code first. Line numbers are from commit 93ef1f6 on `sprint/dec7` (its code is the same as at 2a11158), and from 70f1118 on `origin/sprint/a-s1-launcher` where a line says "A-S1's branch" (the launcher file was the same at bc307c5, that branch's head at 22:00 on 1 December). A-S1 pushes often: search for the name again before you cite one of its lines. `evaluator.py` differs on A-S2's branch (at 202261f: 69 lines added, 5 removed against `sprint/dec7`), so after merge 1 check the crash-path lines again before you cite them.

Plan: `docs/optimization/sprint/PLAN.md`. Amendments: `briefs/AMENDMENTS.md` (read every amendment that names A-S3 or "all streams", and amendment 6, which sets the minimum target, its definition of done, its gates and the decisions of 1 December). Rules: `RULES.md`. Read all three before step 1. Of `FREEZE.md` read only what RULES.md rule 15 allows.

Start (decided by Haochen on 1 December): Wednesday 2 December, as soon as stream A-S2 has run its one cs4 evaluation on HYSYS (target 14:00) and has parked (its note names the lines of the crash path), and this brief is pushed. A-S3 takes A-S2's place as the second build session of machine A's account. It is not a third session. A-S2 is resumed only if merge 1 shows a fault in its files; A-S3 pauses for that time, at a step boundary (commit, push, note). Stand-ins first.

## 1 Goal

Build agent A4 and the run-level self-correction around it, so that the run of record of the minimum target can show it on HYSYS.

The minimum target of the sprint (set on 1 December; amendment 6 holds the full definition): one cs4 run on HYSYS, made by one launcher command, in which each agent decides from the model. A1, A2 and A3 each give their result from the model, not from the fallback. A4 decides from the model after the crash: the run's own HYSYS is ended once in mid-run, and the search goes on to a front that F1 verifies. A run with the agents off, a run with A1, A2 or A3 on its fallback, and a run in which A4's decision at the crash trigger did not come from the model are steps and do not count. A fallback or an error of A4 at any other trigger does not fail the run; it is counted and reported. Test work is cut before this target. A-S3 builds A4's part of it, the crash drill, and the `e4_chooser` hook that A2 needs.

A4 reacts to three triggers: a crash of HYSYS, a cluster of failed points, and a base case that will not converge. It chooses one action from a closed menu, a check in code accepts or refuses the choice, and code applies it. The menu:

| Action | What code does | Tier |
|---|---|---|
| `continue` | Nothing: the G2 ladder alone, as today. Also the labelled fallback. | 1 |
| `reset` | `once`: close the case so that the next point starts from the stored base copy. `cold_rest_of_run`: every later point starts from the reopened base (`Evaluator.cold_per_evaluation`, one way). | 1 |
| `restart` | `HysysSession.restart()`: end the own HYSYS, start a new one, reopen the copy. | 1 |
| `stop` | Stop the search as a resumable stop, like the wall deadline. | 1 |
| `shrink_bound` | Narrow one searched, non-hard variable for the rest of the search, applied at the Morris-to-Sobol boundary. | 2 |
| `relax_limit` | Move one limit of class heuristic outward by at most 10 %. | 3 |

Structural changes of the flowsheet and "mark region" are not built (RULES.md section 10). Tier 1 is the minimum target's part. Tier 2 comes after a run of record exists, or while HYSYS runs. Tier 3 is cut first: no constraint can carry the class heuristic today (section 3), so it has no target on cs4.

Done means all of these are true:

- [ ] `engine/loop.py` has the keyword `e4_chooser` on `run_search` and `Search`; a stored `e4` still wins on a resume. Pushed alone, first, and also as the branch `sprint/a-s3-hook`.
- [ ] `monitor.py` has `A4Observer`, `CrashDrill`, `A4Stop` and the `observer` keyword of `guarded_search` (section 4, steps 2 and 5). Without an observer, every existing output is unchanged and `tests/optim/test_engine_loop_guard.py` passes unchanged.
- [ ] `sketch2sim/optim/agents/a4_correction.py` exists: the menu, the actions available per trigger (worked out in code), the prompt, the strict schema, the check, the labelled fallback, the decider through B-S2's harness, the events log and the check of the run folder.
- [ ] On the stand-in, through A-S1's launcher (`run_search.run`, arm engine) with a fake model: a drill kill between evaluations gives exactly one row with a crash and a restart `reopened`, exactly one A4 call on it with an accepted action, the action applied and logged with its outcome, the search reaches its budget, F1 and F2 are written. The same with a kill during a pending read.
- [ ] On the stand-in: a cluster gives exactly one A4 call; a failed base row gives a call whose menu holds only `continue`, `reset`, `restart` and `stop`; each illegal answer is refused once with its error fed back; three refusals give the labelled fallback; a resume asks nothing twice and kills nothing twice.
- [ ] On the stand-in, with the launcher's switch set: a fallback at the crash trigger ends the run before the next point; a fallback at a cluster trigger does not, and is counted.
- [ ] One review agent over the crash path (steps 1 to 5) and A-S1's new flags before the first HYSYS use, and one delta review of the later steps before the first full try; the findings of each fixed once.
- [ ] On HYSYS (machine A, light gate), in the run of record: the A4 lines of the minimum target hold (section 6, "The A4 lines of the run of record").
- [ ] Branch pushed; progress note current.

## 2 Owned files

New files (A-S3 alone; all to be built by A-S3):

- `sketch2sim/optim/agents/a4_correction.py`
- `tests/optim/test_a4_correction.py`
- `tests/optim/a_s3_helpers.py` (fakes and FakeHysys subclasses; RULES.md section 4 note)
- `docs/optimization/sprint/progress/A-S3.md`
- git-ignored, machine A only: run folders `runs\cs4_a4_*` and the marker `logs\notes_A\HYSYS_IN_USE_A-S3.md`

Existing files A-S3 alone may edit (RULES.md section 4):

- `sketch2sim/optim/engine/loop.py` (additive: the `e4_chooser` keyword; tier 2's space edit)
- `sketch2sim/optim/monitor.py` (additive: the observer, the drill, `A4Stop`, the `observer` keyword)
- `sketch2sim/optim/recovery.py`: owned, but no change is planned. A change of its ladder table changes `Ladder.version`, which E1 hashes into the search identity (`recovery.py:50-56`, `LADDER_VERSION` at 96).

One file passes to A-S3 in part (decided on 1 December; amendment 6):

- `sketch2sim/optim/evaluator.py` is A-S2's file. Its crash path (`_raise_if_crashed`, `_recover_crash`, `_restart_base`) passes to A-S3 once A-S2 has run its one cs4 evaluation on HYSYS and its note names the lines of the crash path. A-S3's edits there are additive only and for the crash path only. No change is planned for tier 1: an edit is made only for a fault that the kill check H0 or a later run shows. Write each change in the progress note. The rest of the file stays A-S2's. While A-S2 is resumed after merge 1, A-S3 is paused, so the file has one editor at a time.

Must NOT touch:

- `sketch2sim/optim/run_search.py`, `plain_base.py`, `paper_log.py` (on A-S1's branch), `record_check.py` (to be built by A-S1), `pareto_run.py`, `pareto_verification.py`, `pareto_delivery.py`, `nominal_report.py` (A-S1): write requests.
- `sketch2sim/optim/agents/__init__.py`, `_harness.py`, `a1_*.py`, `a2_strategy.py`, `a3_tradeoff.py`, `handbook_heuristics.csv`, `live_check.py`, `tests/optim/agents_guard.py` (all to be built by B-S2) and `case_basis.py` (to be built by C-CB, amendment 6): write requests. If `agents/__init__.py` does not exist on your branch yet, do not create it; until B-S2's branch is merged, keep A4's module importable in tests by your helper (step 3).
- `metrics_engine.py`, `sizing.py`, `settings/*`, and `screening_sizing.py`, `hv_frame.py` (on A-S2's branch) (A-S2); `spec_loop/` (to be built by B-S1); `variables.py`, `constraints.py` (B-S2).
- Frozen: every file under `sketch2sim/optim/engine` other than `loop.py` and `hypervolume.py` (so `backbone.py`, `trust_region.py`, `config.py`, `space.py` stay as they are); `hysys/session.py`, `hysys/processes.py`; `tests/optim/fake_hysys.py`, `conftest.py`, `fixtures/`; `tests/optim/a_s1_helpers.py` (on A-S1's branch; import it, do not edit it).
- The fork's pipeline (everything in `sketch2sim` outside `sketch2sim\optim`); any script in `tools\hysys_probes` that has run; `probe11_cs4_oracle.hsc` and `probe16_cs4_oracle.hsc` (never opened in place, re-saved or deleted); `.venv`, `pyproject.toml`; `FORK\.env` (never read, print or copy).
- Run folders other than `runs\cs4_a4_*`; `logs\notes_B`, `logs\notes_C`; everything that RULES.md rule 15 forbids (the folder of the test inputs, a test's run folder, the advising session's folders).

## 3 What exists to build on (checked)

The run's guard (`monitor.py`):

- `error_exit` 267-292: on any exception it ends each registered own HYSYS and closes each Evaluator, writes "error exit: <kind>" and raises `ErrorExit` (exit code `EXIT_CODE` = 5, line 86). An `EvaluatorStop` passes through unchanged after the cleanup (284-288).
- `Guard` 172-258; `exit_kind` 158-169; `LLM_REJECTED` 93 (A4 does not use it: an agent takes its labelled fallback instead of an error exit).
- `guarded_search` 295-317 only calls `search(evaluator.evaluate, lambda: evaluator.ledger.rows, **kwargs)` and closes the Evaluator. It counts no failures and has no observer. The engine imports neither `monitor` nor `recovery` (docstring 52-55); keep it so.
- "No HYSYS run has used it" (57).

E1's crash path (`evaluator.py`), which A4 joins and does not replace:

- `RPC_GONE` 266: the two codes of a HYSYS that has gone.
- `_raise_if_crashed` 2558-2608 turns them, or a lookup error plus a census that shows the own PID gone, into `_SessionCrash` (351).
- `_recover_crash` 2610-2663: appends a `crash` event (pid, started, error, request) and a `restart` event, writes the row, calls `_restart_base` (2674-2755: `session.restart()`, reopen of the copy, outcome `reopened` with the new pid at 2749-2755). The crash row is a failed row with label `com_error`; its `g1_events` hold `crash` then `restart`.
- `_evaluate_locked` 1994-2066: a stored x is served from the ledger (2017-2019), so a crashed point is never solved again; it stays a failed row. `BudgetSpent` at 2020-2027.
- `_prepare` 2757-2780: when `session.app` is None it restarts; when the case is closed, is not the one E1 saw, or E1's state is `dirty` or `dead`, it reopens the base copy. So an action that closes the case or restarts HYSYS between two evaluations is picked up by E1 without an E1 edit (read, not tested: step 4 tests it).
- After each point the state is `dead`, `dirty` (a failed or timed-out point) or `warm` (2342-2349): after a failed point E1 already reopens the base. So `reset once` matters after converged points; `reset cold_rest_of_run` changes every later point.
- `Evaluator.cold_per_evaluation` 1923-1928: "Switch to cold-per-evaluation for the rest of the run (one way)".
- Origins (164-168): `REFERENCE_ORIGINS` base, screening, init; `OPTIMIZATION_ORIGINS` backbone, densify; `CHECK_ORIGINS` verify, eps_pair, drift_check; `SEARCH_ORIGINS` is the first two together. The ladder history of a row is its slot `recovery` (262; shape in `recovery.py:558-600`: `ended`, `rungs`).
- `EvaluatorStop` 339 ("a stop of the loop, not an error"), `BudgetSpent` 343. The ledger's `search_row_count` is at 1273.

The session (`hysys/session.py`, frozen):

- `MAX_RESTARTS_WITHOUT_SOLVE` = 3 (62). `restart` 711-733 counts first, ends the own process, runs the start check, starts, reopens under `open_timeout_s`; the fourth restart in a row with no completed solve raises `RestartLimit` (719-723), which is an error exit. `completed_solve` 707-709 resets the count.
- `own_pid`, `own_started` 230-232; `restarts_without_solve` 234; `processes` 214; `kill_wait_s` default 30 s (195); `close` 609-612 (needs an open case); `quit` 573-580; `deadline` 651-678.
- 33-35: two things were never run against HYSYS: that a pending call fails after its process is ended, and the start-time and kill checks of `processes.py`.

The process table (`hysys/processes.py`, frozen): `ProcessTable.kill(pid, started)` 81; `WindowsProcessTable.kill` 145-160 checks the identity first and ends a PID only while it is AspenHysys.exe with that start time; `census` 214, `Census` 181.

The ladder (`recovery.py`): `NO_LADDER_LABELS` 101 (timeout, no_product), `LABEL_RUNGS` 119-127 (com_error, over_specified, spec_not_met get no rung), `Ladder` 511. "No HYSYS run has used this module, and no probe has shown a rung curing a failed point" (47-49).

The engine (`engine/loop.py`):

- `default_e4` imported by name at 28. `Search._choose_kept` 281-298 calls `default_e4(result, self.spec)` unless the record holds `e4` (283-288), then builds the `Space` (290-294). `run_search` 1504-1549 has no chooser keyword. `E4Fields` (`engine/config.py:281`) has `source` (286, default "default") and `rules` (287).
- `run` 1287-1442: base row, `choose_kept(screening())`, `initial_design()`, `_freeze_boundary()` (1050), `backbone.run_backbone` (frozen file), `_densify`. Only `BackboneBudgetSpent` and `BudgetSpent` are caught (1413-1418). Any other `EvaluatorStop` leaves `run_search` with the record's `stop_rule` still None.
- Stop rules 98-100: `solve_budget`, `plateau`, `collapse with no new row`; `_preflight` refuses any other stored stop (695-697).
- `inspect_search_history` 1455-1501 rebuilds a `_FourPhaseSearch` from the spec for F1's checks: a change of the search space must be replayed there too (tier 2).

The launcher (`run_search.py` on A-S1's branch, 70f1118; the file is not in the tree of `sprint/dec7` before merge 1):

- `DeadlineReached(e1.EvaluatorStop)` 131; `AskHaochen(e1.EvaluatorStop)` 136 with `TooManyUnsized(AskHaochen)` 140. They pass through the guard and are caught at 1211-1216 (exit 6 "resumable", exit 8). Exit codes 101-109.
- Any other exception, an unknown `EvaluatorStop` included, ends as "error exit: launcher", exit 5 (744-745).
- `run` 644 has the keywords `agents` and `live_llm` (670-671). `--agents on` and `--live-llm` are refused with exit 2 until A-S1's step 7 (794-798); flags declared at 1381-1382. `--variables` is optional in the parser (1340) and still required with `--agents off` (799).
- `with_paper` 1112 wraps the search's `evaluate` (wall deadline, paper line, the unsized-share stop) and `view` 1073 turns an unsized row into a failed row of class `sizing_failed`. `guarded_search` hands `with_paper` the function it gets, so with an observer the paper wrapper sits outside the observer's wrapper: the time A4 takes falls inside the paper line's wall time of the next row (check it in step 6; `a4_events.jsonl` holds A4's own time).
- `build` 1141 makes the Evaluator with `recovery.Ladder(...)` (1161). `start` 1166 starts the session and writes its PID into the marker once (1170; `LightGate.add` 473).
- The engine arm calls `monitor.guarded_search(guard, evaluator, with_paper(engine_search), ...)` at 1186-1198, the baseline arms at 1201-1210; F1 from 1219.
- `copy_session` 567: the session's own log goes to `session_log.jsonl` in the run folder (1069).
- `--morris-r` exists (1366).
- Stand-in kill test: `tests/optim/test_run_search.py:746` on A-S1's branch (arm random, `FakeHysys(post_kill="unavailable")`, kill at the third gate read); it asserts a `com_error` row with a restart in the paper ledger. No engine-arm kill test exists.

Classes (`variables.py`): a variable's class is hard, heuristic or guess (`VARIABLE_CLASSES` 166). An outcome constraint holds class `measurable`, check and hidden entries `hidden` (`CLASS_OF_KIND` 153-155), and `_Classed` refuses any other class (454-465). So no limit of class heuristic can exist in a variables file today.

Failure labels: `gate.py:177-187` (`FAILURE_LABELS`); the launcher adds `sizing_failed` (A-S1's branch, line 111). `engine/rows.py`: `converged` 96, `failure_label` 101.

Stand-in (`tests/optim/fake_hysys.py`, frozen): `FakeHysys` 1242 with `post_kill` in `POST_KILL_FORMS` ("cache", "unavailable", "lookup", 565); `FakeProcessTable.kill` 700 (ends the process, calls `on_kill`); `Region` 593 with the kinds of `KINDS` 574 (for a failure cluster: a region of `column_cap` or `recycle_max_iterations`); `FakeHysys.session` 1380; the RPC codes 104-106; `guard_real_hysys` 74.

What does not exist yet:

- B-S2's harness, `sketch2sim/optim/agents/_harness.py`: `run_agent`, `AgentContext`, `AgentOutcome`, `record_outcome`, `summarize`, `strict_schema_problems`, and `tests/optim/agents_guard.py` (interface in `BRIEF_B-S2_agents.md` section 7, lines 172-215; what A4 needs at 245). To be built by B-S2. No branch `sprint/b-s2-agents` was on origin at 22:00 on 1 December.
- A-S1's step 7 (`--agents on`), the drill flag `--crash-drill-after`, the observer pass-through, the A4 stop exit, the switch for the tries of record and the check command `record_check.py`: to be built by A-S1 (section 7).
- `docs/optimization/sprint/KNOWLEDGE_FLOW.md`: to be written by the advising session.
- Everything named in section 4 as new (`A4Observer`, `A4Settings`, `A4Stop`, `CrashDrill`, the module `a4_correction` with `MENU`, `SCHEMA`, `available_actions`, `build_prompt`, `validate`, `fallback`, `make_decider`, `check_a4`, and the files `a4_events.jsonl`, `a4_summary.json`, `spec_edits.jsonl`): to be built by A-S3.

## 4 Steps (each with its stand-in test before any HYSYS use)

Use `C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe -m pytest ...`. After each step: tests green, commit, push the branch, update the progress note. Steps are cut into pieces of 30 to 60 minutes; never leave work uncommitted longer than that. Hours are estimates from the size of each piece.

Step 0 (0.5 h). Working folder and branch: `git -C C:\work\Sketch2Simulation_FYR_fork fetch`, then `git -C C:\work\Sketch2Simulation_FYR_fork worktree add -b sprint/a-s3-correction C:\work\wt_a-s3 origin/sprint/dec7` (if the folder exists, work in it). Run Python as the main checkout's `.venv` from inside `C:\work\wt_a-s3` and check once that `python -c "import sketch2sim; print(sketch2sim.__file__)"` shows a path under `C:\work\wt_a-s3`. Run `tests/optim/test_engine_loop.py`, `test_engine_loop_guard.py`, `test_evaluator.py`, `test_recovery.py`, `test_hysys_session.py` and record the counts. Write the progress note with the sections of RULES.md section 7. After merge 1, re-cut as `sprint/a-s3-correction-r2` from the merged `sprint/dec7` at a step boundary, to get B-S2's harness and A-S1's launcher.

Step 1 (1 h). The hook for A2. In `engine/loop.py`: keyword `e4_chooser: Callable[[ScreeningResult | None, SearchSpec], E4Fields] | None = None` on `Search.__init__` and on `run_search`, passed through; in `_choose_kept` call `(self.e4_chooser or default_e4)(result, self.spec)` where line 285 calls `default_e4` today. The stored-e4 branch (283-288) stays first: a stored choice is reused on a resume and in F1. Check that a chooser's `E4Fields` with `source` other than "default" is written and read back by `E4Fields.from_json`. Test: a fake chooser is called once with the screening result; its fields are stored; a second run on the same record does not call it; without a chooser the output is byte-identical to before. Push this commit alone: by Wednesday 16:00 if you started by 14:00, and in any case before merge 1 (Wednesday 18:00). Push the same commit as the branch `sprint/a-s3-hook` (`git push origin <commit>:refs/heads/sprint/a-s3-hook`; amendment 6 allows this one extra branch), so that merge 1 takes the hook and nothing that comes after it. Done when: the test passes and the commit is on origin.

Step 2 (3 h, in two parts). The observer in `monitor.py`. Part 2a (2 h, before step 3): the observer's frame, the crash trigger, `A4Stop`, the limits and the `observer` keyword. Part 2b (1 h, after step 5, pushed by Friday 12:00): the cluster and base triggers with the cooldown. Gate G4 (Thursday 20:00) needs part 2a only. New, all additive:

- `class A4Stop(EvaluatorStop)`: the A4 stop; it carries the reason.
- `@dataclass(frozen=True) class A4Settings`: `cluster_window` 10 search rows, `cluster_threshold` 3 stage-1 failures, `cooldown_rows` 10, `max_calls` 6, `max_restarts_by_a4` 2, `a4_wall_cap_s` 600; and `outcome_window` 10, which only sets when an outcome line is written. These values were decided on 1 December (amendment 6, decision 9). They are settings, not handbook values. The advising session lists them in `KNOWLEDGE_FLOW.md` before the tag `test-freeze`. Do not change one without Haochen's word; record the decision in the note under "Decisions received".
- `class A4Observer(*, session, evaluator, events_path, decide, settings=A4Settings(), view=None, drill=None, on_restart=None, stop_on_fallback=False, clock=time.monotonic)` with `wrap(evaluate) -> evaluate` and `close()`. `decide` may be None (agents off, for the crash-only smoke): then each trigger is logged as `not_asked: agents off` and the drill still runs.
  - `wrap` returns a function that, on each call: (a) first runs the pre-hook: the drill if due (step 5), then the decision of a pending trigger and its action; then (b) calls `evaluate(request)`; then (c) passes the returned row through `view` (the launcher's `view`, so that `sizing_failed` counts as failed), and looks for a trigger. A trigger found after row N is decided at the start of the call for row N+1. So the paper line of row N is written before A4 acts, HYSYS is idle while A4 thinks, and a `stop` raises `A4Stop` before the next point.
  - A served row (`result.served`) is never a trigger.
  - Triggers: `crash`: a row whose `g1_events` hold an event `crash` (any origin). `cluster`: at least `cluster_threshold` stage-1 failures among the last `cluster_window` rows of origin in `SEARCH_ORIGINS` (check rows left out), at most one per `cooldown_rows` rows. `base_unconverged`: the row of origin `base` failed stage 1. One trigger per pre-hook; when two are due, crash wins and the other starts its cooldown.
  - Trigger id: SHA-256 of the kind and the sorted `eval_id`s of its window. On a resume the observer rebuilds its window from the ledger and reads `events_path`; it never asks again for a trigger id that has a decision line.
  - Fallbacks (decided by Haochen on 1 December). Only the crash trigger must be decided by the model. At any other trigger a decision whose source is `fallback` is logged with its trigger kind and reason, its action (`continue`) is applied, and the search goes on, whatever `stop_on_fallback` says.
  - `stop_on_fallback=True` (the launcher sets it for the tries of the run of record): when the trigger of kind `crash` ends without a decision from the model, the line is logged and `A4Stop("crash trigger not decided by the model: <reason>")` is raised before the next point. That covers three cases: the decision has source `fallback`; A4's own code failed on that trigger (`a4_error`); the trigger was not asked (a cap was reached before it). Such a run cannot be the run of record, so no HYSYS time is spent on it. Default False: on a test case every labelled fallback is accepted and the search goes on.
  - Limits: after `max_calls` calls, or after `a4_wall_cap_s` seconds spent in A4 calls, a trigger is logged as `not_asked` with its reason and the search goes on. Both caps are checked before a call, never during one. A call is one call of `decide` (one agent call through the harness, with up to three tries of 120 s). A trigger still pending when the search ends is logged as `not_decided: search ended`.
  - Reserve for the crash trigger (amendment 6, A-S3 item 6). While a drill is set and its crash trigger has no decision line, a trigger of another kind is asked only if one call is left after it (`calls + 1 < max_calls`) and it cannot reach the time cap (`a4_time_spent + 3 x 120 s < a4_wall_cap_s`). Otherwise it is logged as `not_asked: reserved for the crash trigger`, counted, and the search goes on. So the crash trigger always finds one call and time under the cap. The caps themselves do not change. Without a drill (on a test, or with the drill off) nothing is reserved.
  - An exception raised by A4's own code (prompt, check, log) is caught and logged as `a4_error` with its traceback and its trigger kind. That trigger is closed without an action and the search goes on. A4 stays on for later triggers, so that an error at an earlier trigger does not take the crash decision away from the model; the caps and the cooldown bound how often this can happen. An error raised by HYSYS or E1 inside an applied action (`SessionError`, `RestartLimit`, `EvaluatorError`) is not caught: G1 and the guard handle it as today. A bug in A4 must never stop a search that tests also run.
- `guarded_search(guard, evaluator, search, /, *, observer=None, **kwargs)`: with an observer it passes `observer.wrap(evaluator.evaluate)` to `search` and calls `observer.close()` in its `finally`, before the Evaluator is closed. Without one, nothing changes.

Test (`test_a4_correction.py`, fake decider, stand-in rows): the three triggers fire on hand-made rows; a served row fires nothing; the cooldown holds; the cap gives `not_asked`; the reserve holds (with a drill set and no crash decision yet, a cluster trigger at 5 calls made, or at 240 s of A4 time spent, is logged as `not_asked: reserved for the crash trigger`, and the crash trigger that follows is asked; without a drill the same cluster trigger is asked); the crash wins over a cluster; an exception in the decider is caught and logged, and the next trigger is asked again; a `SessionError` raised by an applied action passes through; with `stop_on_fallback` a fallback at the crash trigger raises `A4Stop` before the next point, and a fallback at a cluster trigger does not; without it neither stops the search. `test_engine_loop_guard.py` green unchanged. Done when: all of these pass.

Step 3 (3.5 h). The agent, `agents/a4_correction.py`:

- `MENU = ("continue", "reset", "restart", "shrink_bound", "relax_limit", "stop")`.
- `available_actions(trigger, state) -> dict[str, dict]`: worked out in code and shown to the model with its limits. `continue` and `stop`: always. `reset`: always; `cold_rest_of_run` only while E1 is not cold already. `restart`: only while `session.restarts_without_solve <= 1` (one restart stays in reserve under the limit of 3, `session.py:62, 719`), at most `max_restarts_by_a4` per run, and never for a crash trigger (G1 restarted already). `shrink_bound`: only once tier 2 is built and only before the Morris-to-Sobol boundary. `relax_limit`: only for a limit of class heuristic; on cs4 there is none, so it is never offered. For `base_unconverged` the menu is `continue`, `reset`, `restart`, `stop`.
- `build_prompt(trigger, state, available) -> (system, user)`. The model sees: the trigger kind; the rows of the window (eval_id, origin, x as a fraction of each variable's current interval, 0 to 1, failure label, the ladder's `ended` and the rungs tried, g1 events by name); restarts without a solve; budget used and left; the phase; for each variable its id, unit, class and the base point as a fraction of its interval; the available actions with their limits; the earlier A4 decisions and their outcomes. No value in natural units, no bound in natural units, no drawing, no image, no record file of the fork, no text of any case. So no cs4 number and no test value can reach an A4 prompt, and RULES.md rule 16 holds (A4 can propose a bound).
- `SCHEMA` (strict JSON, all keys required, `additionalProperties` false): `action` (enum `MENU`); `reset_mode` (`once` | `cold_rest_of_run` | null); `variable_id` (string | null); `new_lower_u`, `new_upper_u` (number | null, fractions of the current interval); `limit_id` (string | null); `relax_fraction` (number | null); `reason` (string, at most 300 characters). Run B-S2's `strict_schema_problems` on it once the harness exists.
- `validate(answer, trigger, state) -> (A4Decision | None, problems)`: the action is in `available_actions`; the arguments of other actions are null; `reset` names a mode; `shrink_bound`: the variable is searched and not of class hard, `0 <= new_lower_u < u_base < new_upper_u <= 1`, at least one side moved, new width at least 0.5 of the old one, one shrink per variable per run; `relax_limit`: `limit_id` is a limit of class heuristic, `0 < relax_fraction <= 0.10`, outward only, never a hard or measurable limit and never a solver tolerance; `reason` is not blank. Each problem is one plain sentence, fed back by the harness.
- `fallback(reason) -> A4Decision("continue", source="fallback", fallback_reason=reason)`: the G2 ladder only, labelled.
- `make_decider(ctx) -> Callable[[Trigger, State], A4Decision]`: calls `run_agent(agent="A4", ctx=ctx, ...)` with the schema, the check and the fallback. The deadline per try is 120 s (decided on 1 December). It and the effort come from A4's own entry of the pin (B-S2 builds the pin with one entry per agent, amendment 6); the entries are fixed at the first live call. HYSYS is held while A4 thinks, so A4's entry is the short one.
- Until the harness is merged, `a_s3_helpers.py` holds a fake `run_agent` with the same signature (BRIEF_B-S2 section 7). No live call in any test: when `tests/optim/agents_guard.py` exists, use it.

Test: each illegal answer refused once with its problem text (unknown action; action not available for this trigger; shrink of a hard or unsearched variable; interval not inside the old one; base not strictly inside; width cut beyond the limit; second shrink of a variable; relax with no heuristic target; relax above 10 %; restart with no restart in reserve; restart on a crash trigger; blank reason); three refusals give the fallback `continue` with reason `rejected_3`; the logged prompt holds no number other than fractions in [0, 1], counts and ids (a test scans it). Done when: all pass.

Step 4 (2.5 h). The tier-1 actions and the log, in `monitor.py` (they act on the session and E1, which `monitor` already handles):

- `continue`: nothing.
- `reset once`: `session.close()` when a case is open, so that E1's `_prepare` reopens the base copy before the next point. `reset cold_rest_of_run`: `evaluator.cold_per_evaluation()`.
- `restart`: `session.restart()`; then `on_restart(session.own_pid)` so the launcher can write the new PID into the marker.
- `stop`: raise `A4Stop(reason)` before the next point.
- After a G1 restart seen in a crash row, also call `on_restart` with the row's new pid (`evaluator.py:2749-2755`).
- `<search folder>/a4_events.jsonl`, one JSON line per event: `{"event": "crash_drill", "pid", "started", "before_eval_id", "utc"}`; `{"event": "trigger", "trigger_id", "kind", "eval_ids", "failure_labels", "phase", "utc"}`; `{"event": "decision", "trigger_id", "kind", "call_id", "action", "args", "source", "fallback_reason", "tries"}`; `{"event": "applied", "trigger_id", "action", "before_eval_id", "detail"}`; `{"event": "outcome", "trigger_id", "failures_before", "failures_after", "rows_after", "next_converged_eval_id"}` after `outcome_window` search rows or at the end; `{"event": "not_asked" | "not_decided" | "a4_error", "trigger_id", "kind", ...}`. Each outcome also goes to the harness by `record_outcome(ctx, call_id, {"action_outcome": ...})`.
- `<search folder>/a4_summary.json` at `close()`: triggers by kind, calls, decisions by source and action, fallbacks by trigger kind and reason, errors by trigger kind, not asked, outcomes, A4 wall time, drill line. The paper reports the fallbacks and errors at other triggers from this file.

Test (FakeHysys through E1, engine arm, fake decider): `reset once` after a converged point makes E1 reopen the base before the next point (check the session's open count); `cold_rest_of_run` makes every later point start cold; `restart` gives a new PID and the next point solves; `stop` ends the search with `A4Stop` and the record's `stop_rule` still None; a rerun of the same search resumes and asks nothing twice. Done when: all pass. This is the first test of the claim that E1 accepts a case closed or a HYSYS restarted between its evaluations.

Step 5 (2 h). The crash drill, `monitor.CrashDrill(after_rows: int)`, used by the observer's pre-hook. Decided on 1 December (amendment 6, decision 5): the drill may end the run's own HYSYS process once, by the identity-checked kill, and logs it; this rests on the permission of that day that a command may end the HYSYS process it started itself, and no other. Once per search folder: when `evaluator.ledger.search_row_count() >= after_rows` and `a4_events.jsonl` holds no `crash_drill` line, it writes the line (pid, started, the eval_id of the next row, UTC), calls `session.processes.kill(session.own_pid, session.own_started)` (the identity-checked kill, `processes.py:145`; only the run's own process), then waits up to `session.kill_wait_s` until `census(session.processes)` no longer shows that PID running. If it still runs: raise `SessionError` (the error exit). Then the next point meets a gone HYSYS, and G1 records the crash and restarts (`evaluator.py:2610-2663`). The drill never ends a process the session did not start, never runs twice, and never runs without the explicit setting. It is used on cs4 only; no test's command holds it.

Test (`a_s3_helpers.py`, subclass of FakeHysys only if needed): engine arm through `run_search.run` from A-S1's branch once merged (until then, through `monitor.guarded_search` with the engine's `run_search` and an E1 on FakeHysys): (1) drill between evaluations with `post_kill="unavailable"`: exactly one row with `g1_events` [crash, restart `reopened`], label `com_error`; exactly one A4 call with trigger `crash`; its action applied; the search reaches its budget (F1 and F2 are checked through the launcher in step 6). (2) The same with `post_kill="cache"` and the kill during a pending gate read (as the test at `test_run_search.py:746` does on the random arm). (3) A resume after a wall-deadline stop kills nothing and asks nothing twice. Done when: all pass.

Step 6 (2 h, plus about 1 h of A-S1 for its flags). Integration through A-S1's launcher, after its step 7 and the re-cut: `run_search.run(arm="engine", agents=True, ...)` with a fake model for A1 to A4, the drill set, at a small budget. Assert the A4 lines of section 6 on the stand-in run folder with `check_a4` (step 7). One more run with the switch set and a fake model that fails three times at a cluster trigger and answers at the crash trigger: the run goes on to its budget and `check_a4` passes with one counted fallback. Done when: green on the `-r2` branch.

Step 7 (1 h). `a4_correction.check_a4(search_folder) -> list[tuple[str, bool, str]]`: reads the ledger, `a4_events.jsonl`, `session_log.jsonl` and the agents' records and gives pass or fail for each A4 line of the minimum target (section 6), with the counts of line 5 as text. A-S1's check command (`record_check.py`, to be built by A-S1, amendment 6) calls it for the A4 lines. Test: a stand-in folder that passes; one folder per line that fails it; a folder with a fallback at a cluster trigger, which passes and shows the count; a folder with a fallback at the crash trigger, which fails line 4.

Step 8 (2 h, in two parts). Friday 09:00, before the first HYSYS use: one review agent over the crash path (steps 1 to 5) and A-S1's new flags, on the integration tree (section 9). Before the first full try: one delta review of part 2b and of steps 6 and 7. Fix once each.

Step 9 (1 h). The cluster rule replayed on a stored cs4 ledger (milestone 4's search folder, read-only, no model call): how many cluster triggers would fire, at which rows. Write the counts into the progress note, no values of x. Then, on Thursday afternoon before the 20:00 gate and once step 3 is pushed: the live check L4, A4 on stored failure windows, at most 3 calls (one call per stored window, each with up to three tries), into `runs\cs4_a4_livecheck_<UTC>`. B-S2's `live_check.py` runs A1, A2 and A3 only, so the entry point is in A-S3's own file: `python -m sketch2sim.optim.agents.a4_correction --live-check <search folder> --run-folder <full path of runs\cs4_a4_livecheck_<UTC>>`, to be built by A-S3 in this step; it prints only the outcome, the error classes and the field names. It runs at A-S3's pushed commit, detached in the worktree folder `C:\work\wt_a_runs` (RULES.md section 6), where Haochen has put `.env` himself; agree the slot in that folder with A-S1 through the progress notes. It runs under the standing permission for live calls on cs4 on machine A (section 5); its calls are 3 of the 20 calls that amendment 6 allows for the model checks without HYSYS. Write the number of calls into the note. If the stored ledger holds no failure window, use the crash row of the kill check H0.

Tier 1 is steps 0 to 9: about 18.5 h, about 22 h with slips. Gate G4 (Thursday 20:00) needs the crash path only: steps 0, 1, 2a, 3, 4 and 5, about 11.5 h, pushed by Thursday 19:00. At 20:00 the advising session builds the integration tree `sprint/int-cs4-1` from the pushed heads of A-S1, A-S3 and B-S2 (decided on 1 December). Part 2b and steps 6 and 7 follow by Friday 12:00 (merge 2 at 15:00); step 8's delta review comes before the first full try. The integration tree is never merged. Nobody commits on it and nobody re-cuts from it: a fix goes on its owner's branch, and the advising session builds a new tree under the next number.

Step 10 (tier 2, about 5 h; only after a run of record exists, or while a HYSYS run goes on). `shrink_bound`: a decision taken before the Morris-to-Sobol boundary is written to `<search folder>/spec_edits.jsonl` (`edit_id, trigger_id, variable_id, old_u, new_u, boundary: "after_screening", source`) and applied in `loop.py` in `_choose_kept`, before the `Space` is built (290-294), on a copy of the spec (`dataclasses.replace` on the candidates; not tried). `variables.json` is never edited: its hash is part of the search identity. `inspect_search_history` (1455-1501) and F1's replay must read the same file; F1's replay is in `pareto_verification.py` (A-S1): a request. Not checked: whether `backbone.py` and `trust_region.py` accept archive rows outside a shrunk box. Test: Sobol points lie inside the shrunk box; F1's replay accepts the search. Shown on HYSYS only after the minimum target is met.

Step 11 (tier 3, about 2.5 h, cut first). `relax_limit` needs a definition of a limit of class heuristic, which the variables file cannot hold today (section 3). Built only after Haochen's answer (section 10, question 2), on the stand-in only.

## 5 HYSYS use

A-S3 starts HYSYS only through A-S1's launcher on machine A, and only for the crash-only smoke H1. That run, like the live check L4 of step 9, is run detached in the worktree folder `C:\work\wt_a_runs` (RULES.md section 6), never in `C:\work\wt_a-s3`; A-S1 makes that folder, and only one run uses it at a time. Every HYSYS start is under the light gate of RULES.md section 5, all of it: review done and stand-in tests green; no other `HYSYS_IN_USE_*.md` in `logs\notes_A`; the marker `logs\notes_A\HYSYS_IN_USE_A-S3.md` written before and removed after; SHA-256 of `probe11_cs4_oracle.hsc` and `probe16_cs4_oracle.hsc` before and after, equal to the values in RULES.md section 5; the base copied into the run folder; a wall deadline in the command; the session's start check passes. One HYSYS on the machine at a time: agree the slot with A-S1 through the progress notes. The git-ignored folders `runs\` and `logs\` live in the main checkout: from a worktree folder give `--run-folder` and `--marker` by their full path under `C:\work\Sketch2Simulation_FYR_fork`.

Live model calls (decided by Haochen on 1 December; amendment 6, "Live model calls"). No test makes a live call. On machine A, for cs4 only, a standing permission holds, so a run or a check need not wait for his word each time:

- in an agent-driven run: A4's calls within its caps (at most 6 calls and 600 s per run, 120 s per try); A1, A2 and A3 have three tries for each call;
- in the model checks without HYSYS: at most 20 calls in total for all four agents; A-S3's check L4 takes at most 3 of them;
- a call is one agent call through the harness, with up to three tries; every limit counts calls, and the call log shows every try;
- the model is the one that the fork's configuration already uses; its id and settings are fixed at the first live call and written into every run folder (`agents\model_pin.json`). A-S3 names no model.

Every call is logged by the harness. Count A-S3's calls in the note.

Runs, in order:

- H0, Wednesday evening (A-S1's run, not A-S3's): the kill check. In a short run of A-S1's, Haochen ends the run's own AspenHysys.exe once by hand (decided on 1 December; its PID is in the marker). A-S3 reads the run's ledger and `session_log.jsonl` afterwards and records in its note whether the ledger holds one row with a crash and a restart `reopened` and the run reached its budget. This is the first time the crash path meets HYSYS (`session.py:33-35`). If the kill hangs or ends in exit 5: stop and ask (section 10); the fix is the first job of the next day. A fault in the crash path of `evaluator.py` is A-S3's to fix (section 2). Open: whether a fix in the frozen `hysys/session.py` is allowed if the fault is there; until Haochen answers, make no edit there.
- H1, crash-only smoke with the drill, agents off: `run_search --arm random --solve-budget 12 --crash-drill-after 5 --deadline-min 20 --run-folder runs\cs4_a4_drill_<UTC> --marker logs\notes_A\HYSYS_IN_USE_A-S3.md` on the cs4 plain base. It needs A-S1's flag and A-S3's drill in one tree: the integration tree (run detached, after the review, planned for Friday about 10:30) or the tree after merge 2. Expected: about 10 minutes (one evaluation took 45.8 s including the start, per the A-S2 brief, plus one restart). Pass: exit 0, one `crash_drill` line, one crash row with restart `reopened`, the session log shows the old PID ended and a new PID started, no AspenHysys.exe of the run left (census). A failure: stop, record, rerun at most once after a fix.
- H2, Friday morning (A-S1 launches, A-S3 present): the agents-on smoke. Size: `--morris-r 2`, budget 50, the drill after search row 25, deadline 60 min; live model calls under the standing permission. The launcher's switch is off in the smoke, so that every fallback is seen and listed. The rule behind the size: the base row and the Morris rows are 1 + r x (d + 1) search rows (`engine/loop.py:244-266`; d is the number of searched variables), which is 17 rows for r 2 and d 7, and 33 rows for r 4 and d 7. A budget of 30 at r 4 would end inside the screening, before A2 is called. The drill's row count must lie after the last Morris row. A-S3 reads `a4_events.jsonl` and `check_a4`'s lines.
- H3, the tries of the run of record (A-S1 launches, from Friday afternoon to Sunday 18:00; machine A's Friday and Saturday nights go to a try before any paper search): budget 150, deadline 4 h, the drill at a search-row count `K` in the middle third of the budget and after the last Morris row (for budget 150: from 51 to 100; at r 4 the Morris rows end at row 33 for 7 searched variables and at row 37 for 8). A-S1 sets its switch for these tries, and with it `stop_on_fallback`: a try ends early only when the crash trigger gets no decision from the model. A-S3 owns the A4 part: after each try it runs `check_a4`, finds the cause of each failed line, fixes it on its branch with a stand-in test first, and asks for the next try. Open: whether the last slot on Sunday night may use the smaller search profile; until Haochen answers, every try uses budget 150.

## 6 What to log for the paper

- Per run: `a4_events.jsonl`, `a4_summary.json`, A4's records and call lines in `<run folder>/agents/` (the harness writes them: `A4_<call_id>.json` with `action_outcome`, `llm_calls.jsonl`, `model_pin.json`).
- In the progress note and the run folder: the A4 settings and the date of their decision; triggers by kind; actions chosen and applied; outcomes (failures in the window before against the window after); restarts by G1 and by A4; A4 wall time; every fallback and every error of A4, by trigger kind and reason.
- Paper wording to keep honest, first what the run is: on cs4 the search starts from an accepted base case (D1's run 6), not from the spec loop; the crash is induced by the launcher's drill at a search row K that the command fixes, it is not a crash that happened by itself; the candidate handles, the held flags and the base values come from a skeleton file written by hand for cs4, without bounds.
- Paper wording to keep honest, A4's part: the restart after a crash is code (`evaluator.py:2610` `_recover_crash`, `session.py:711` `restart`); A4 decides what follows. The crashed point is not solved again and counts as one failed point. A fallback or an error of A4 at another trigger is given with its count. `relax_limit` has no target on cs4. The base-case trigger is shown on the stand-in only when cs4's base converges. A4's decisions are a demonstration with their count given, not a statistic.

The A4 lines of the run of record (part of the minimum target; `check_a4` checks them):

1. `a4_events.jsonl` holds one `crash_drill` line with the ended PID, its start time, the next eval_id and the UTC time, at a search-row count in the middle third of the budget and after the last Morris row.
2. The E1 ledger holds exactly one row with `g1_events` `crash` and `restart` with outcome `reopened` (label `com_error`, or `timeout` if the kill hit a pending call).
3. `session_log.jsonl` shows the old PID ended and a new PID started.
4. One trigger of kind `crash` whose rows include that row, a decision with source `llm`, an `applied` line and an `outcome` line. The decision's `call_id` has an accepted try in `agents\llm_calls.jsonl` with `live` true and A4's pinned model; a decision without that line fails. A fallback, an `a4_error` line or a `not_asked` line on the crash trigger fails this line.
5. At any other trigger nothing of A4 fails the run: a decision with source `fallback`, an `a4_error` line, a `not_asked` line whose reason is one of the two caps of step 2 or the reserve for the crash trigger, or a `not_decided: search ended` line for a trigger found after the last row. Each is counted in `a4_summary.json` and reported; `check_a4` prints the counts on this line and marks it passed.
6. At least 10 converged rows come after the crash row; the search ends by an engine stop rule (`loop.py:98-100`), not by an error exit and not by an A4 stop.

## 7 Interfaces to other streams

A-S1 (launcher; requests in A-S3's note, addressed to A-S1):

1. With `--agents on`, or with `--crash-drill-after` given: build `monitor.A4Observer(session=..., evaluator=..., events_path=<search folder>/a4_events.jsonl, decide=a4_correction.make_decider(ctx) if agents are on else None, view=view, drill=..., on_restart=lambda pid: light.add(hysys_pid=pid), stop_on_fallback=<the launcher's switch for the tries of record>)` and pass it as `monitor.guarded_search(..., observer=observer)` in both arms (engine 1186-1198, baseline 1201-1210), inside `with_paper`'s wrapping, so that paper lines stay as they are. Without either flag, no observer: the launcher's outputs do not change.
2. The switch for the tries of record (amendment 6): the launcher itself ends a try on a fallback of A1, A2 or A3. For A4 it only passes the switch on as `stop_on_fallback`; the observer ends the try when the crash trigger gets no decision from the model, and never on an A4 fallback at another trigger. On a test the switch is off.
3. `--crash-drill-after K` (whole number, default off): refused when `K < 1` or `K >= solve_budget`; allowed without `--agents on` for the crash-only smoke H1 (then the drill runs and A4 does not). Recorded with the paper fields. Never in FREEZE.md's commands for the tests.
4. Catch `monitor.A4Stop` next to `DeadlineReached` (1211-1213): its own exit code, `ended` = "stop: A4: <reason>; resumable". Today it would end as exit 5 (744-745).
5. After a restart, the new PID goes into the marker through `on_restart` (today only the first PID is written, 1170).
6. `paper_summary.json` carries the counts of `a4_summary.json`.
7. Tier 2 only: F1's replay in `pareto_verification.py` reads `spec_edits.jsonl` the same way `inspect_search_history` does.
8. The check command `record_check.py` (to be built by A-S1, amendment 6) calls `a4_correction.check_a4(search_folder)` and prints its lines with the others.

A-S1 has seen printed test values (AMENDMENTS.md amendment 2): it wires calls and flags only; it writes no prompt and no DEFAULT rule. A4's prompt is A-S3's alone.

B-S2 (harness; requests addressed to B-S2):

1. The interface of `BRIEF_B-S2_agents.md` section 7, unchanged: `run_agent`, `AgentContext`, `AgentOutcome`, `record_outcome`, `summarize`, `strict_schema_problems`, `tests/optim/agents_guard.py`, at merge 1.
2. A pin per agent: `model_pin.json` holds model, effort, output cap and deadline for each agent, so that A4's shorter deadline (120 s per try) is not refused by the rule "a later call with other values in the same folder is refused" (`BRIEF_B-S2_agents.md:164`).
3. The harness catches every exception of a call (not only `LLMError`) and labels it `llm_error`, and its worker thread cannot hold the launcher open, because HYSYS is held while A4 waits.
4. `summarize` counts A4 like the other agents.

B-S2 does not write `a4_correction.py`; A-S3 does not write the harness.

A-S2: parked once it has run its one cs4 evaluation on HYSYS; its note then names the lines of the crash path in `evaluator.py`. From then on the crash path is A-S3's (section 2). A-S2 is resumed only if merge 1 shows a fault in its files; A-S3 pauses for that time.

Advising session: writes this brief, amendment 6 with the minimum target and the rows of RULES.md section 4 (A-S3's start, the crash path of `evaluator.py`). It builds the integration tree of the cs4 path on Thursday at 20:00 from pushed branch heads only. It lists the settings of step 2 in `KNOWLEDGE_FLOW.md` before the tag `test-freeze`.

Tests (decided on 1 December): on a test case all four agents are on and A4 runs as on cs4; a labelled A4 fallback is accepted and counted there; no drill is used. A bug in A4 must not stop a test search (step 2).

## 8 Progress note and resume

Note: `docs/optimization/sprint/progress/A-S3.md`, committed and pushed after every step, with the sections of RULES.md section 7: working folder and branch; done (step, commit); next step; HYSYS runs (folder, hashes before and after, outcome); decisions received (each amendment, and Haochen's answers with date and time, in reported form); requests to other streams (each to one stream by name); questions for Haochen; resume prompt. Also the number of live calls made.

Resume prompt (paste into a new account on machine A):

```
You continue sprint work stream A-S3 on machine A, in the working folder that progress/A-S3.md names.
Read docs/optimization/sprint/RULES.md, briefs/BRIEF_A-S3_self_correction.md, briefs/AMENDMENTS.md and progress/A-S3.md in full.
git fetch; stay on sprint/a-s3-correction (or the -r2 branch the note names) in that folder (never switch to a branch that a worktree folder holds); git pull --ff-only.
Read the requests addressed to A-S3 in the other branches' progress notes and in REHEARSALS.md.
Do the next step named in the progress note, editing only files your stream owns.
Commit and push after each step and update the progress note. HYSYS only under the light gate.
```

## 9 Review

- Before each push: `test_a4_correction.py`, `test_engine_loop.py`, `test_engine_loop_guard.py`, `test_evaluator.py`, `test_recovery.py`, `test_hysys_session.py` green.
- One review agent before the first HYSYS use (H1), over the crash path (steps 1 to 5) and A-S1's new flags; one delta review before the first full try (H3) over what came later. The reviewer checks: the drill can end only the session's own process and only once; an A4 bug cannot stop a search; with the switch set a try ends early only when the crash trigger gets no decision from the model, and a fallback at another trigger never ends a search; no live model call in any test; the outputs without an observer are unchanged; a resume asks nothing twice and kills nothing twice; no cs4 or test number in code, tests, prompts or fixtures; the prompt holds fractions, counts and ids only. Fix once and move on.

## 10 Stop and ask Haochen

Decided on 1 December (amendment 6); do not ask again, and record each in the note under "Decisions received":

- The start: Wednesday, as soon as A-S2 has run its HYSYS evaluation, in A-S2's place on the account.
- The run of record: A4 must decide from the model at the crash trigger; its fallbacks and errors at other triggers are counted and reported and do not fail the run; a trigger past a cap is logged and counted.
- The drill may end the run's own HYSYS once, identity-checked and logged. Haochen ends the run's HYSYS once by hand in the kill check of Wednesday evening.
- The A4 settings of step 2: 3 failures in 10 rows, a 10-row cooldown, at most 6 calls and 2 restarts by A4 per run, 600 s of A4 time per run, 120 s per try.
- `stop`: a resumable stop of the launcher with its own exit code, like the wall deadline; no new stop rule in the engine.
- The crash path of `evaluator.py` passes to A-S3, additive only.
- Live calls on cs4 on machine A: the standing permission of section 5.
- On the tests: all four agents on, a labelled fallback accepted and counted, no drill.

Questions for Haochen (still open; the note records each answer with its date and time):

1. `reset`: two modes, `once` (the next point starts from the base copy) and `cold_rest_of_run` (every later point does). Build both; say if one is not wanted.
2. `relax_limit`: no limit can carry the class heuristic today. Which limits count as heuristic? Until the answer, tier 3 is not built.
3. If the kill check shows a fault in the frozen `hysys/session.py`: is a fix there allowed? Until the answer, no edit there.

Stop and ask when:

- The kill check H0 or the smoke H1 hangs past its deadline, ends in exit 5, or leaves an AspenHysys.exe of the run running.
- A fix would need an edit of `session.py`, `processes.py`, `backbone.py`, `fake_hysys.py` or another frozen file, or of another stream's file whose owner cannot make it.
- The drill would need to end a process that the session did not start.
- A restart by A4 would reach `RestartLimit`, or G1's restart after the drill does not reach `reopened`.
- E1 refuses a case closed or a HYSYS restarted between its evaluations (step 4), so an action cannot be applied without an edit of `evaluator.py` outside the crash path.
- A protected hash differs (stop all work and say so).
- Anything would put a cs4 number, a test value or a drawing into code, a prompt, a test or a fixture.
- A rule here conflicts with RULES.md, another brief or the code.
