# A-S3 progress: self-correction, agent A4 (machine A)

## Working folder and branch

- Working folder: `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\a-s3-correction-67bbe6` (a worktree folder that the Claude app made for this session; it replaces `C:\work\wt_a-s3` of the brief and the start prompt, by the advising session's instruction of 1 December, about 22:50). No `git worktree add` was run. A new account continues in this folder.
- Branch: `sprint/a-s3-correction`, cut at `d68d9a9` (the head of `origin/sprint/dec7` at 23:00 on 1 December, which holds amendment 7), pushed with upstream. The one extra branch is `sprint/a-s3-hook` (step 1's commit alone).
- Python: `C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe`, run from the working folder; `import sketch2sim` resolves to `<working folder>\sketch2sim\__init__.py` (checked 1 December, about 23:00).
- Git-ignored folders (`runs\`, `logs\`) are named by their full path under `C:\work\Sketch2Simulation_FYR_fork`.

## Done

| Step | What | Tests | Commit |
|---|---|---|---|
| 0 | Branch cut at `d68d9a9`; this note. Baseline before any edit: `test_engine_loop.py` 84, `test_engine_loop_guard.py` 12, `test_evaluator.py` 577, `test_recovery.py` 234, `test_hysys_session.py` 161: 1068 passed (61 s). | 1068 passed | `2e6e814` |
| 1 | The `e4_chooser` hook (`engine/loop.py`): keyword on `Search.__init__` and `run_search`, passed through; `_choose_kept` calls `(self.e4_chooser or default_e4)(result, self.spec)` after the stored-e4 branch, which stays first. A chooser's fields go through `_chosen_e4`: refused (ConfigError, or the `Space`'s own refusal) before any E4 write unless they are `E4Fields` that `E4Fields.from_json` reads back. An exception of the chooser passes through (error exit). Tests in `tests/optim/test_a4_correction.py` (11): the chooser is called once with the Morris result and the spec; its fields (source `llm`) are stored and read back; a dropped candidate is held after E4; a rerun of the finished record asks nothing and writes nothing; a resume after E4 replays the stored Morris report against the stored choice and never asks again; refused fields leave no E4 behind. Without a chooser the search folder is byte-identical to the code before the edit: the four files of a stand-in search (three candidates, budget 40, a fixed clock) had equal SHA-256 before and after, checked by hand with a scratch script; the test compares a run without the keyword with a run whose chooser is `default_e4`. Pushed alone, and the same commit as `sprint/a-s3-hook`. | `test_a4_correction.py`, `test_engine_loop.py`, `test_engine_loop_guard.py`, `test_evaluator.py`, `test_recovery.py`, `test_hysys_session.py`, `test_engine_four_phase.py`, `test_engine_config.py`: 1332 passed | `2627489` (also `origin/sprint/a-s3-hook`) |

## Next step

Step 2a on stand-ins (brief section 4, step 2, part 2a), in `monitor.py`, additive only: `A4Stop(EvaluatorStop)`; `A4Settings` (the values of amendment 6, decision 9); `A4Observer` with `wrap(evaluate)` and `close()`, the crash trigger, the trigger id, the caps and the reserve for the crash trigger, `stop_on_fallback`, the `a4_error` catch, `not_asked` and `not_decided` lines; the `observer` keyword of `guarded_search`. The decider is a plain callable (the fake decider in the tests); the menu and the agent come in step 3. Tests in `test_a4_correction.py`; `test_engine_loop_guard.py` unchanged and green. Then step 3 (the agent module, against the harness interface behind a seam), step 4 (the tier-1 actions and the events log), step 5 (the drill).

## HYSYS runs

None. No HYSYS tonight or on Wednesday morning (the advising session's instruction of 1 December, about 22:50; amendment 7).

## Live model calls

0 (no live call tonight or on Wednesday morning: the key file is copied by Haochen only, from Wednesday 13:00).

## Decisions received

- **1 December, about 22:50, relayed by the advising session (decided by Haochen at about 22:45; amendment 7, item 2):** A-S3 starts on Tuesday night, 1 December, on stand-ins, not on Wednesday afternoon. `evaluator.py` is not A-S3's file until A-S2's progress note at its branch head says that A-S2 has run its cs4 evaluation and has parked; until then A-S3 does not edit it at all. At 23:00 A-S2's note (at `fac0ebc`) names the crash-path lines but says that its evaluation has not run yet, so A-S2 has not parked.
- **The same instruction, other points:** work in the worktree folder the app made (above); no HYSYS and no live model call tonight or on Wednesday morning (stand-ins only; H1 and the model check L4 come on the days the brief gives); build against the harness interface of `BRIEF_B-S2_agents.md` sections 6 and 7 behind a small seam until B-S2 pushes `sprint/b-s2-agents`, then read it with `git show origin/sprint/b-s2-agents:<path>`; work unattended, questions at the top of this note; commit and push after every step, with an exact "Next step"; machine A runs four build sessions on one account tonight (amendment 7, item 4), so steps stay small.
- **Amendment 7 (1 December, about 22:45; all streams):** Wednesday starts at 13:00 for machines B and C; B-S2 builds on machine A tonight (branch `sprint/b-s2-agents`); A-S2 runs its one cs4 E1 on Wednesday morning with its own driver and then parks; four build sessions on machine A until A-S2 parks; no stream on machine A starts HYSYS between 13:00 and 15:00 on Wednesday; merge 1 at 18:00 takes A-S3's hook branch; gate G1 moves to Wednesday 14:00. Item 8, decided by the advising session on Haochen's leave: the last full slot on Sunday night may use the smaller search profile if no full run has passed by Sunday 18:00 (the paper says so); a fault that the kill check shows in the frozen `hysys/session.py` may be fixed there by A-S3, as a small reviewed change with a stand-in test, logged (after the tag `test-freeze` as a general fix under FREEZE.md rule 9). This answers the brief's question 3.
- **Amendment 6 (1 December, about 22:05; the minimum target).** One cs4 run on HYSYS driven by all four agents, with the crash drill; A4 must decide from the model at the crash trigger; a fallback or an error of A4 at any other trigger is counted and reported and does not fail the run. Decisions that bind A-S3: (3a) A-S3 takes A-S2's place as the second build session of machine A's account (changed by amendment 7 for tonight); (5) the drill may end the run's own HYSYS once, by the identity-checked kill, logged; (6) Haochen ends the run's HYSYS once by hand in the kill check; (8) `evaluator.py` passes to A-S3 for the crash path, additive only, once A-S2 has parked; (9) A4's settings: a cluster is 3 failed points among the last 10 search rows, a cooldown of 10 rows, at most 6 calls and 2 restarts by A4 per run, 600 s of A4 time per run, 120 s per try (settings, not handbook values; not changed without Haochen's word); (10) on the tests all four agents are on, a labelled fallback is accepted and counted, no drill. The list "A-S3", items 1 to 11 (hook first and alone, also as `sprint/a-s3-hook`; the crash path by Thursday 19:00 for gate G4; the menu in tiers; `stop` a resumable launcher stop with no new engine stop rule; the reserve of calls and time for the crash trigger; the switch for the tries ends a run only when the crash trigger gets no decision from the model; the drill kills only the own HysysSession's process once per run folder; A-S3 writes A4's prompt alone, with fractions, counts and ids only; A-S3's own runs are H1 and L4, detached in `C:\work\wt_a_runs`). The standing permission for live calls on cs4 on machine A (A4 within its caps; model checks without HYSYS at most 20 calls in all, A-S3's check L4 at most 3). The record names of A4: `<search folder>\a4_events.jsonl` and `a4_summary.json`.
- **Amendment 5 (1 December, about 21:00; all streams):** RULES.md rules 15 to 20; the rules for progress notes (a test named by its name and unit types only; no quotation of Haochen; no path outside the repository other than those RULES.md names); requests through git; one stream per folder; the six-line resume prompt; the merge times; the code freeze by the tag `test-freeze`; two permissions of Haochen (the chain command may end the HYSYS it started; C-R's paid calls for Oracle 3).
- **Amendment 4 (1 December, about 21:00; B-S1 and B-S2):** the fork's record files and generated script reach the prompt of A4 only through the class filter of RULES.md rule 16. A4's prompt reads none of them (brief step 3).
- **Amendment 3 (1 December, about 21:00; A-S2 and A-S1):** nothing for A-S3 to build.
- **Amendment 2 (1 December, 20:30; all streams):** this session never read the section `simple_test_cases` of `FACTS.md`, at any version.
- **Amendment 1 (1 December, 20:12; A-S2 and A-S1):** rule 4 (an unsized point is a failed point) is built without an edit of `engine/loop.py` (A-S3's file); A-S3 has nothing to do for it.
- **Reading record (RULES.md rule 15).** The sprint documents were first read at `36cbc4d`, the commit the app's worktree was made at, before this session saw that `origin/sprint/dec7` had moved to `d68d9a9`; the only change between the two is amendment 7, read at the head. A grep of FREEZE.md's headings showed the headings of the tests' sections; those sections, the tables of answer sheets and source sheets and the Disclosures were not read. The files of the shared notes folder of this group of sessions were not opened (rule 15: the advising session's folders). No value of a test was seen.

## Requests to other streams

- To A-S1 (launcher, step 7): the hook is on `origin/sprint/a-s3-hook` at `2627489` (merge 1 takes it). Pass A2's chooser as `loop.run_search(..., e4_chooser=a2_strategy.make_e4_chooser(ctx))` in the engine arm only; without `--agents on` pass nothing, so the outputs stay as they are.
- To B-S2 (A2): `make_e4_chooser(ctx)` should never raise: an exception of the chooser passes through the hook and ends the run with the error exit. Its fields must be `E4Fields` that `E4Fields.from_json(e4.as_json())` reads back (a non-empty list of distinct searched ids; `scaling` values `log` or `linear` only, and `log` only for a kept id; `source` and the `rules` values strings), or the hook refuses them before anything is written.
- The requests of the brief's section 7 to A-S1 (the observer, the drill flag, the A4 stop exit, the switch, the marker on restart, the paper counts, `check_a4` in `record_check.py`) and to B-S2 (the harness interface unchanged, a pin per agent, every exception caught, A4 counted by `summarize`) are written here with the exact signatures once step 2a fixes them.

## Questions for Haochen

1. `reset` (brief section 10, question 1): two modes, `once` (the next point starts from the base copy) and `cold_rest_of_run` (every later point does). Both are being built; say if one is not wanted.
2. `relax_limit` (question 2): no limit can carry the class heuristic today. Which limits count as heuristic? Until the answer, tier 3 is not built.
3. A fix in the frozen `hysys/session.py` after a fault in the kill check (question 3): answered by amendment 7, item 8 (above). Kept here until the note's next rewrite.

## Resume prompt

```
You continue sprint work stream A-S3 on machine A, in the working folder that progress/A-S3.md names.
Read docs/optimization/sprint/RULES.md, briefs/BRIEF_A-S3_self_correction.md, briefs/AMENDMENTS.md and progress/A-S3.md in full.
git fetch; stay on sprint/a-s3-correction (or the -r2 branch the note names) in that folder (never switch to a branch that a worktree folder holds); git pull --ff-only.
Read the requests addressed to A-S3 in the other branches' progress notes and in REHEARSALS.md.
Do the next step named in the progress note, editing only files your stream owns.
Commit and push after each step and update the progress note. HYSYS only under the light gate.
```
