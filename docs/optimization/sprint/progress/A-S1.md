# A-S1 progress (search launcher, machine A, branch sprint/a-s1-launcher)

## Working folder and branch

Working folder: `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\a-s1-launcher-7e7198` (a worktree of FORK on machine A). Branch: `sprint/a-s1-launcher` (this worktree holds it: never switch to it in another folder). Git-ignored inputs and run folders live in FORK's main checkout: `runs\cs4_base_run6\`, `runs\cs4_inputs\`, `runs\cs4_s1_*`.

## Questions for Haochen (open; work goes on meanwhile)

1. **Budgets below C0's minimum for the milestone checks.** C0 refuses `optimizer.solve_budget` below 10 (the template row's min), but brief section 5 plans milestone 2 at budget 1 and milestone 3 at budget 5. The launcher now has `--solve-budget N`, a recorded override (provenance `launcher:--solve-budget`; `solve_budget` is outside the search identity, as `run.run_name` is). Is that acceptable for milestones 2 and 3? Meanwhile: yes, with the override visible in `run_manifest.json` and `paper_summary.json`. (The alternative is to run them at budget 10 with an early `--deadline-min`.)
2. ~~The hypervolume reference rule and margin~~: answered, see "Decisions received" (margin 0.5).
3. **The new-case search profile (amendment 3, item 5): one proposed change.** At the profile of amendment 3 (budget 80, `morris_r` 4, `backbone_evals_per_run` 15) the fourth phase (densify, the trust-region BO) gets no evaluation at 4, 5, 7 and 8 searched variables on the stand-in (only at 6, by chance, 10 rows): the backbone's runs take the rest of the budget. PROPOSED: `backbone_evals_per_run` 5 (the workbook row's minimum), everything else unchanged (budget 80, `morris_r` 4). Then every phase gets evaluations at every count from 4 to 8 variables (table "Item 5" below: Morris 18 to 36, Sobol 5 to 7, backbone 9 to 20, BO 27 to 41 rows). The price: shorter COBYQA runs (5 evaluations each instead of 15), more of the budget for the BO phase. Alternative if the backbone must keep 15: a budget of about 150 (the backbone alone then takes about 75 rows). Recommended: backbone 5. Until the answer, the launcher's default stays the workbook's (template 30; cs4's search workbook 15).
4. **F2's report for a new case.** F2 (`nominal_report.py`, reached through `pareto_run.finish_nominal_search`) validates and uses `design_basis.json` and `modelling_register.json` from the run folder's root. A case built from a drawing has neither (the plain base format does not carry them), so its run gets a verified front from F1 but no `report.md`; F2's notes name the two files (stand-in test `test_a_flat_plain_base_end_to_end_through_f1_and_f2`). Two ways: (a) A-S1 adds, additively in `nominal_report.py` (a file RULES.md lets A-S1 edit), a report path for a run without these two files, which writes the report with those two sections marked "not available for a case built from a drawing"; (b) B-S1's spec loop writes both files into the plain base folder, and the launcher copies them into the run folder. Recommended: (a), because (b) would make a stream write a design basis for a test case, which comes close to deciding inputs of a new flowsheet (amendment 5). Until the answer: nothing is built; cs4's runs get the two files from the development case's own sources.

## Decisions received

This section was rewritten on 1 Dec, about 21:40, as amendment 5 ("Progress notes") asks: no quotation, no path outside the repository, nothing of a test.

**Amendment 1 (cost rules approved by Haochen on 1 Dec at 20:12; received about 20:25).** The two rules that touch A-S1:

- The hypervolume frame keeps the margin 0.5: the fixed frame is A-S2's `hv_frame.py`; the "1.1 x base" wording in section 10 of the A-S1 brief is superseded. `paper_log` calls `hv_frame`; it defines no frame of its own.
- A point the estimate cannot size counts as a failed point and is reported: a converged HYSYS point whose screening size or price cannot be computed does not end the search with `ObjectiveMissing`; it is a failed evaluation with its own failure class (`sizing_failed`), reasons kept, counted in the run's report. `engine/loop.py` is not edited (stream A-S3's); the place is agreed with A-S2 under "Requests to other streams". More than about one point in ten failing this way: stop and ask.

Facts the advising session checked the same evening (not decisions): the strict cs4 CapEx is empty at every cs4 point (`sizing.py:1148-1149`), so the cs4 search runs only with A-S2's screening scope (`costing_scope="screening"`); today `Search.run` refuses at the start when CapEx has a named gap (`engine/loop.py:1303-1311`). Wording in any report or figure text built in A-S1's files: "CapEx, study estimate", never "plant cost"; the ledger field stays `capex_basis = "screening_estimate"`.

How A-S1 applies the second rule (the smallest place, in A-S1's own file): `run_search.py` hands the engine a view of E1 in which a converged row with a null `capex_MUSD` is a failed row (`gate.status` "failed", `failure_label` "sizing_failed", the reasons under `costing_failure`), both for `evaluate`'s result and for `rows()`. E1's ledger keeps what E1 measured (gate ok, CapEx null, E2's own reasons); F1 already leaves such a row off the front as `missing_objective` (`pareto_verification.py:350`) and the engine's reference point already skips it (`engine/reference.py`, complete objective vectors only), so the three agree without a change to `loop.py`, `evaluator.py` or `pareto_*.py`. The paper ledger marks the row `failure_class` "sizing_failed" with its reasons; the summary counts them; past one in ten (from ten search rows on) the launcher stops with exit 8 ("ask Haochen"). A missing OpEx or CO2e on a converged row is not this rule (it is a set-up gap) and stays the engine's error exit. (Later finding, step 6: this view alone does not satisfy F1's replay; see the request to A-S2.) These rules are now amendment 1 of `docs/optimization/sprint/briefs/AMENDMENTS.md` on `origin/sprint/dec7` (read with `git show`).

**Amendment 2 (1 Dec, about 20:30; received about 20:45): test values stay out of builder-facing documents; RULES.md rule 15.** A-S1's statement: I read the removed section of FACTS.md and one plan file outside the repository once, at the start of this session (1 Dec, about 19:30), as the start prompt and the brief then said. I use nothing of them: no code, test, default, bound or setting of this stream comes from them (checked by a search over every file this stream wrote and over its run folders). I do not read them again. Also asked by that note: search-size settings as logged command-line overrides (done, Done row "O").

**Amendments 3 to 5 (pushed at 93ef1f6 on `origin/sprint/dec7`; the plan approved by Haochen on 1 Dec at about 21:05; received about 21:35).** Read with `git show origin/sprint/dec7:docs/optimization/sprint/briefs/AMENDMENTS.md`. A-S1's part of amendment 3, and its state:
1. Short flags `--morris-r N`, `--backbone-evals N` (same parse, range check and record as `--optimizer`; a key given both ways refused): built at 18e5b70; the tests amendment 3 names are added with the next commit.
2. `--variables` optional with `--agents on` (A1 proposes from the base folder's slots; the run folder keeps A1's `variables.json`); with `--agents off` it stays required: to do.
3. Without `--hv-frame`, the launcher writes `hv_frame.json` into the run folder from the base row with A-S2's `hv_frame.py`, records its SHA-256 and uses it: to do.
4. A plain base end to end with no reactor and no recycle, through the search, F1 and F2, at a small budget (stand-in): to do.
5. Every phase gets evaluations at the new-case profile (budget 80, `morris_r` 4, `backbone_evals_per_run` 15) for 4 to 8 variables: measured, it does not (table below); the one proposed change is under "Questions for Haochen".
6. Paper searches on cs4 on machine A's nights: engine seeds 2 and 3, random seeds 1 to 3 (Latin hypercube only if time allows).
**Amendment 6, the minimum target (pushed at 36cbc4d on `origin/sprint/dec7`; set by Haochen on 1 Dec at about 22:05; received about 22:35).** The sprint's minimum target is one cs4 run on HYSYS driven by all four agents, with the crash drill, ending in a verified front and the report; the agents-off front is a step and the comparison arm. In the run of record A1, A2 and A3 each give their result from the model and A4 decides from the model after the crash; an A4 fallback at another trigger is counted and reported. Standing permission for live model calls on machine A for cs4 only, within amendment 6's limits (per run: three tries per A1, A2, A3 call; A4 within its caps; model checks without HYSYS: at most 20 calls in total, of which A-S3's check of A4 at most 3; A-S1 counts its calls in this note). A-S1's new order of work is under "Next step"; the definition of done (eleven items) is the target of `record_check.py`. A-S1 keeps a section "Tries". A-S1's proposal on the new-case profile (question 3) is noted by the advising session, which changes the documents once, before the tag.

Binding from amendment 5: A-S1 writes no DEFAULT rule and no prompt that decides an input of a new flowsheet (the launcher's DEFAULT constants serve D1 exports of the development case only); progress notes follow its rules; requests travel through git, addressed to one stream by name; the resume prompt is RULES.md section 7's. For information: RULES.md section 1 now names the sprint's minimum target (the cs4 run driven by all four agents, with the crash-recovery demonstration); an amendment 6 will move the launcher's agent hooks (`--agents on`, `--live-llm`) up in A-S1's order of work.

**Item 5, measured on the stand-in** (1 Dec, 21:30 to 22:30; the launcher's engine arm through the fake backend, seed 1, solve budget 80, `morris_r` 4; search rows by origin; checks are the engine's check rows outside the budget):

| searched variables | backbone_evals_per_run | base | Morris | initial (Sobol) | backbone | densify (BO) | checks | CPU time |
|---|---|---|---|---|---|---|---|---|
| 4 | 15 | 1 | 18 | 5 | 56 | 0 | 26 | 5 s |
| 5 | 15 | 1 | 22 | 6 | 51 | 0 | 31 | 6 s |
| 6 | 15 | 1 | 28 | 7 | 34 | 10 | 37 | 127 s |
| 7 | 15 | 1 | 32 | 7 | 40 | 0 | 41 | 6 s |
| 8 | 15 | 1 | 36 | 7 | 36 | 0 | 45 | 6 s |
| 4 | 5 | 1 | 18 | 5 | 20 | 36 | 26 | 187 s |
| 5 | 5 | 1 | 22 | 6 | 10 | 41 | 31 | 325 s |
| 6 | 5 | 1 | 28 | 7 | 12 | 32 | 37 | 375 s |
| 7 | 5 | 1 | 32 | 7 | 13 | 27 | 41 | 366 s |
| 8 | 5 | 1 | 36 | 7 | 9 | 27 | 45 | 343 s |

At backbone 15 the BO phase gets rows only at 6 variables (where the backbone's runs ended early); at backbone 5 all four phases get rows at every count from 4 to 8 (BO: 36, 41, 32, 27, 27 rows). The BO phase costs minutes of GP fitting on the stand-in (on HYSYS the solves dominate). The proposal is question 3.

Item 4's finding (F2 needs `design_basis.json` and `modelling_register.json` in the run folder's root; a case built from a drawing has neither): question 4.

## Done

| Step | What | Tests | Commit |
|---|---|---|---|
| 1 | `sketch2sim\optim\plain_base.py` (format of brief 7.1: `write_plain_base`, `check_folder`, `PlainBase`, `LookupPlan`, CLI `check`); `docs\optimization\sprint\BASE_FOLDER.md` (7.1 verbatim, plus a list of the writer's additive keywords); test helper `tests\optim\a_s1_helpers.py` | `test_plain_base.py`: 37 passed | d29a90a |
| 2 | `plain_base.export_from_d1` and CLI `export-d1`; run once on machine A to `runs\cs4_base_run6\` (no HYSYS) | `test_plain_base.py`: 44 passed (7 new, on a synthetic D1 folder over the suite's stand-in D0 record and manifest, through the real `plan_d1`) | 5c8df8e (code), 1f2678f (note) |
| 3 | cs4 search inputs in `runs\cs4_inputs\` (git-ignored; see below) | `settings check` exit 0; `parse_variables`, `check_ready_for_search`, `check_bounds` accept | 64e8557 (note only) |
| 4-5 | `sketch2sim\optim\run_search.py` (`run()`, the random and LHS arms, the light gate, the CLI) and `sketch2sim\optim\paper_log.py` (paper ledger, HV curve through A-S2's `hv_frame`, summary) | `test_run_search.py`: 25 passed; with `test_plain_base.py` 69 passed (33 s). MILESTONE 1 met on the stand-in: the command end to end for `--arm engine`, `random` and `lhs`, seeds 1 and 2 each | 0b24008 |
| 6 | Review agent's nine findings fixed once (table under "Step 6") | `test_run_search.py`: 42 passed; with `test_plain_base.py` 86 passed (42 s) | 8470fca |
| O | `--optimizer KEY=VALUE` (repeatable; dotted keys such as `stopping.hv_window`): any optimizer setting but the seed, parsed as the workbook's value is, inside the workbook row's own range (`--solve-budget` alone may go below C0's 10), checked by `optimizer_settings` before anything is written, provenance `launcher:--optimizer <key>` in `settings_resolved.json`, `launcher.overrides` in `run_manifest.json` and `overrides` in `paper_summary.json` | `test_run_search.py`: 48 passed; with `test_plain_base.py` 92 passed (44 s) | 3ae5e76 |
| A3 | Amendment 3, items 1 to 4 (item 5: question 3 above; item 6: later this week): (1) short flags `--morris-r`, `--backbone-evals` with the tests the amendment names (identical override records, a key given both ways refused, a value outside the row's range refused); (2) `--variables` optional only with `--agents on`; (3) without `--hv-frame`, `hv_frame.json` written once into the run folder from the base row with A-S2's `hv_frame` (`fixed_frame`, `write_frame`), its SHA-256 in the summary, the curve drawn from it; an unsized base row (or a frame refused) stops after the base row with exit 8; (4) a flat plain base (no reactor, no recycle) end to end through the search, F1 and F2. With them A-S2's requests (rules 1 and 4): the screening basis written once after the base row and used on resume; the reasons of an unsized point read from E1's `gate.sizing_failure` | `test_run_search.py`: 56 passed; with `test_plain_base.py` 100 passed | 18e5b70, 72dcc98, 66eba54 |
| S | Full `tests\optim` suite (started 20:16 on 0b24008, in this worktree): 7421 passed, 3 skipped, 21 failed in 26 min. All 21 are M2 custody tests (`test_m2_run6_evidence`, `test_m2_first_e1_attestation`, `test_m2_first_e1_driver`, `test_m2_first_e1_attempt3`, `test_m2_deferred_run3`) and fail from the worktree, not from this stream's files: they hash working-copy bytes against hashes registered on the main checkout, whose files have CRLF line ends where the worktree's have LF (same git content; for example `run_folder.py`), and `test_m2_deferred_run3` starts `<repo>\.venv\Scripts\python`, which a worktree does not have. None imports a file of this stream. For the checkpoint: run the full suite in the main checkout. | 7421 passed, 21 environment failures | (no commit) |
| D | Haochen's rules of 1 Dec 20:12: the failed-point view (`engine_view`, class `sizing_failed`, exit 8 past one in ten) and `paper_log` on A-S2's real `hv_frame` signatures (`read_frame`, `hypervolume_curve(rows, frame, feasible=...)`, margin 0.5); then `_default_engine` = A-S2's screening factory, with `--costing {screening,strict}` (screening refused with exit 2 while A-S2's code is not on this branch, never a silent fallback) | `test_run_search.py`: 32 passed; with `test_plain_base.py` 76 passed (35 s) | 27b5e0a, 7956d99 |

## Milestone 1 (stand-in), what the tests show

- `test_the_launcher_end_to_end[seed-arm]` (6 runs): base row first; engine search or baseline through the same E1; stop rule (`solve_budget` at budget 12); `finish_nominal_search` for the engine arm (zero solves; its status lands in `paper_summary.json` `front`); `paper_ledger.jsonl` one line per E1 row with every field of brief section 6; `hv_curve.csv`; `paper_summary.json`; the run folder's name and the seed override the workbook in `settings_resolved.json` (provenance `launcher:--run-folder`, `launcher:--seed`); the marker exists while HYSYS runs and is gone after; protected hashes unchanged.
- Same seed gives the same x sequence and the same search folder; another seed gives other points and another search folder (seed is in the search identity), for all three arms.
- The wall deadline gives exit 6 (`ended`: "stop: wall deadline reached ... resumable"); the same command again resumes with every earlier row unchanged and no search row paid twice (random and engine arms). The engine's own check rows (drift checks) re-solve stored points by design and are not budget rows.
- A gap in `missing_by_objective` gives the engine's `ObjectiveMissing` as exit 5 before any E2 call; a FakeHysys kill at the third point gives a `com_error` row whose G1 restart is counted in the paper ledger and the summary; a protected file changed during the run gives exit 5, a "CHANGED" line and a STOP line in the progress note; a foreign `HYSYS_IN_USE_*.md` refuses before any session; `cs4_full_study` as the run folder is exit 4; a broken or changed plain base is exit 7; `--agents on` is exit 2 until step 7.
- On the fake, every row is infeasible (the fixture's outcome entries are not all measured there), so the stand-in HV curve is flat at 0; the curve's code path is exercised, its numbers are not.

## Step 2 run: `runs\cs4_base_run6\` (machine A, 1 Dec, about 20:00)

First export at 5c8df8e (credited streams null); REDONE at 153b32f (clean) with `--credited S16 --credited S17 --credited S19`, after the dry run below showed the default engine blocking OpEx on "the credited streams (H2)". S16, S17 and S19 are the credits M2's own cs4 regression requires (`m2_regression.py:11`, `CREDITS`); the first folder and its dry-run folder (both from this evening, used by nothing) were removed. Current command: `python -m sketch2sim.optim.plain_base export-d1 --d1 runs\m1_cs4\d1\20261130T202437Z-d2037d --d0 runs\m1_cs4\d0\20261128T223211Z-aa7563 --dest runs\cs4_base_run6 --image images\cs4.png --fork-root FORK --product-stream S15 --product-component Benzene --feed S1=toluene --feed S3=hydrogen --credited S16 --credited S17 --credited S19 --design-basis tests\optim\fixtures\cs4_inputs\design_basis.json --registry sketch2sim\optim\hysys\hysys_com_facts.json --workbook sketch2sim\optim\settings\optim_settings.xlsx --case-name cs4`. Exit 0; `check` exit 0.

- `plan_d1` with run 6's three flags ACCEPTED today's sources (no fallback). Its inputs equal the D1 record's `inputs` except `registry_sha256` (record 127c57bd..., today 8181c266...: the registry gained entries since run 6). The brief's "source drift" for the D0 record and the design basis was a comparison of file bytes with D1's canonical-JSON hashes: by D1's own rule they are equal. No question for Haochen from step 2.
- The run-6 D1 and D0 folders hashed before and after: unchanged.
- Settings sets: both recycles' seven settings members as D1 left them (sensitivities 1.0, MaximumIterationsValue 100), plus the column cap: search 1000, reporting 10000 (both DEFAULT constants, `M1_RUN_PLAN.md:40`; D1 writes no cap).
- Beds: area pi/4 x D^2 x 1 tube (D from the manifest; the tube count is DEFAULT 1, which E1 checks on the case), void fractions 1.0 from `match_report.json`. Reference flow of `H2_to_tol_fresh` from the one fixed fresh feed (S1). Credited streams: S16, S17, S19.

| File in `runs\cs4_base_run6\` | SHA-256 |
|---|---|
| base.hsc (= run 6's `base.hsc`) | 7eeda86b51312ef9641214b42dc6c658af2a8d6c21d7183d8a838638616dc7f7 |
| plain_base.json (`plain_base_sha256`) | 656fbcd836b72f8d3f24ef6572dab79d9e3058e85d362eac76fb4f8746a0f263 |
| gate_inputs.json | 881c8927626f9f84a749c7c2b95e7eded6201b43dd0084f07b1e29d7bee717a4 |
| lookup.json | 8c4aaeddd2646e9ac574cfdf696080bbe097b548cdcbfaf052b0c8bb88e8e42d |
| physical.json | f7082f0307f3eb37aac195fb56076b27a93f3fd4a882f0113fd1e33fccc6537a |
| spec_manifest.json (manifest_sha256 4d9490d2...) | e8a0f589f83b27f04d639d877c2144d3645e2fde7abe05556a1b59d8fb489d4f |
| d0_record.json | b493803617efa96e179033f28e07265d34043b216d957e93650e7ea902a39197 |
| gate_record.json | 7b3e331e0f6ed104c00cef9c8b4c9b7c533f2affa9b6a05b28b758e31d5622dd |

Sources: run 6 `d1_record.json` 828a4b61...615, `match_report.json` e809d6bd...796b, D0 `completed.hsc` 1d0309f9...aa20, `images\cs4.png` f57a595a...cf14.

## Step 3: cs4 search inputs in `runs\cs4_inputs\` (machine A, 1 Dec, about 20:05; git-ignored)

Built by a one-off script (its copy is `runs\cs4_inputs\make_cs4_inputs.py`): the variables from `runs\cs4_full_study\variables.json` (sha256 745ab581...1694) with `quench` dropped and `T101_P` held (`opposed_by` []), so 7 searched writes plus `T101_P` and `T101_N` held. Each `initial` checked against run 6's base value (the D1 record's last read-back; the streams also against `conditioning.returned`, after the 605/600 C excursion; the bed volume as tube length x the plain base's area): all equal within relative 1e-9 and inside Haochen's bounds. `parse_variables`, `check_ready_for_search` and `check_bounds` accept the file. No question for Haochen.

| id | lower | initial = run-6 base | upper | held |
|---|---|---|---|---|
| H101_Tout (C) | 575 | 600.0 | 650 | no |
| purge | 0.02 | 0.271984011627907 | 0.3 | no |
| H2_to_tol_fresh (mol/mol) | 1.4 | 2.769089236430543 | 5.5 | no |
| T101_rec | 0.95 | 0.99 | 0.995 | no |
| E102_Tout (C) | 35 | 38.0 | 60 | no |
| R101_V1 (m3) | 30.4173 | 31.038073392511983 | 31.6588 | no |
| R101_V2 (m3) | 12.1799 | 12.428427836366676 | 12.6770 | no |
| T101_P (kPa) | 175 | 250.0 | 325 | yes (opposed_by []) |
| T101_N (structural) | 24 | 25 | 40 | yes |

The workbook `cs4_search.xlsx`: `python -m sketch2sim.optim.settings new`, then run_name `cs4_search` (the launcher writes the run folder's name over it), production_target 100000 t/y, product_name Benzene, purity_min 0.995 (the cs4 run inputs of `runs\cs4_first_e1_run6\optim_settings.xlsx`), solve_budget 150, morris_r 4, backbone_evals_per_run 15; sobol_factor 2, eval_timeout_s 60 and the CapEx rows as the template gives (A-S2 has not pushed its screening rows yet). `python -m sketch2sim.optim.settings check` exit 0 (it notes prices.hydrogen and prices.toluene dated outside the cost year).

| File in `runs\cs4_inputs\` | SHA-256 |
|---|---|
| cs4_search_variables.json | 7e298165c3d10a050ab41a01384eadbdb41ee5a8e7ee395343888b4f5652adc7 |
| cs4_search.xlsx | b9a957c73e9bcc2459feceac7a7b9732d4444a865e2af2afca5f9dd1a4546c8b |
| make_cs4_inputs.py | e7d944d49cff3eef1beba8a6e5e28b471b313d2ff9a5174cc86dd03fc6e56cc2 |

## Dry run on the real cs4 inputs (machine A, 1 Dec, about 20:19; no HYSYS)

`python -m sketch2sim.optim.run_search --base runs\cs4_base_run6 --variables runs\cs4_inputs\cs4_search_variables.json --workbook runs\cs4_inputs\cs4_search.xlsx --run-folder runs\cs4_s1_dry --arm random --seed 1 --solve-budget 1 --deadline-min 15 --marker <scratchpad>\notes_A\HYSYS_IN_USE_A-S1.md --dry-run`: exit 0, run_id 20261201T201910Z-b339c9, search_id b5f72ae3...0fcf. The marker was pointed at the session's scratchpad so that FORK's `logs\notes_A` stayed untouched tonight. Every check passed: plain base and image hash, variables, C0 with the three overrides, the hashed copy, the default engine (`MetricsEngine` e2-3) and its read plan (power 2, duties 7, stream T 5, component flows 3, bed outlet T 2), the search folder, the protected files.

Protected files (found by name under FORK's `tools`; SHA-256 read on 1 Dec about 20:19, equal to RULES.md section 5's expected values):

| File | SHA-256 |
|---|---|
| probe11_cs4_oracle.hsc | e53fc107678c3ff87753acf06b2b65ff5dd0d1a6f9244fba43337fb9245b2b60 |
| probe16_cs4_oracle.hsc | 9d5ee289261abe28edbc5327f8cddb3e477fe4bc6bd982b27445c8744636d048 |

The default engine on these settings: `missing_by_objective` names `capex_MUSD` only (18 gaps, for example "E-103: area: not computed: no shipped U service fits (H5)" and "T-101 trays: diameter: not computed, the flooding equations' source is not pinned yet"). So `--arm engine` stops with `ObjectiveMissing` (exit 5) until A-S2's screening CapEx is wired in; milestone 2 runs `--arm random` meanwhile, as brief section 5 foresees.

## Step 6: the review and its fixes (1 Dec, about 20:20 to 21:00)

One review agent read the diff 075121c..153b32f (and the delta of 27b5e0a), the brief and the M2 driver's paid run; the stand-in tests passed in its copy (69). Its findings and what was done, once (commit 8470fca):

| # | Finding | Done |
|---|---|---|
| 1 | must fix: `LightGate.close` not fail-safe (an unreadable protected file raised; marker left, no STOP line) | fixed: unreadable counts as CHANGED, STOP line first, marker removed in a `finally` |
| 2 | must fix before `--verify-front` on HYSYS: no deadline around the cold verification; one evaluation can overrun the deadline by E1's own limits | fixed: no second HYSYS after the deadline (exit 6, resumable); the marker's deadline line states the worst overrun (about 29 min at eval_timeout_s 60). Not done: a deadline inside F1's few verify solves (bounded by F1) |
| 3 | arm not pinned to the search folder (a second arm or base into the same folder mixes rows) | fixed: `launcher_search.json` pins arm, seed, base and plain-base hashes (and the LHS budget); a differing resume is exit 4 |
| 4 | a failed F1/F2 exits 0 (exit 5 under `--verify-front`) | fixed: exit 9 in both modes; `front` in the JSON line |
| 5 | some errors escape as exit 1 with no JSON line and no `ended` | fixed: any other error is exit 5 with `ended` "error exit: launcher: ..." and the line; HV-curve errors are only noted |
| 6 | protected-file discovery accepts a subset; FORK silently falls back to the worktree | fixed: each name exactly once; no git, no FORK: refused unless `--fork-root` |
| 7 | guards of the M2 driver dropped: copy re-hash before every open; late start; handles unchecked; no session log | fixed: `copy_session` (only the working copy, SHA-256 before every open and reopen, `work\<run_id>\session_log.jsonl`); the engine's named gaps refuse before HYSYS; handles checked against the lookup before C0 |
| 8 | gate order: foreign-marker check after C0 and only one folder; marker not created exclusively; paper ledger opened before E1's lock | fixed: checked before C0 over every `logs\notes_*`; `open(..., "x")`; paper ledger opened after E1 holds the lock |
| 9 | rule 4: `plain_base.py` quoted probe-11 timings | fixed: the citation only |

Light gate, as the reviewer counted RULES.md section 5's boxes: the launcher covers the foreign-marker check, the marker, the copy of the base (and opening only it), the deadline (between evaluations), the start through `HysysSession`'s check, and after the run: own HYSYS ended, hashes compared, marker removed, STOP line on a change. Left to the operator: the review and green tests, FREEZE.md hashes for a test case, comparing the protected hashes with RULES.md's expected values (done by hand on 1 Dec, see the dry run above), the detached start of long runs, and the note, commit and push.

NEW GAP found by fix 4 (to close before milestone 4, not tonight): with an unsized point inside the Morris design, the engine arm's search runs through, but F1 refuses ("the stored Morris report differs from the returned effects", now exit 9): F1 replays the engine's Morris report from E1's raw ledger, where the point is converged with a null CapEx, while the engine saw the failed-point view. See "Requests to other streams" for the two ways to close it. The random and LHS arms are not affected (no F1).

## Next step

**Wednesday 2 Dec, morning, FIRST (asked by the advising session on 1 Dec about 22:50; approved by Haochen): the one cs4 E1 with the screening cost, which counts as A-S2's one cs4 E1.** Only when the advising session says that `origin/sprint/int-e1-1` (this branch's head of about 08:00 plus A-S2's) is pushed. Finish before 12:30; no HYSYS on machine A between 13:00 and 15:00 (the licence check). No model call, so no key file.

1. In `C:\work\wt_a_runs` (never commit there): `git fetch`; `git checkout --detach origin/sprint/int-e1-1`; `git log -1`; `git status` (clean). Check with FORK's python, run from that folder, that `import sketch2sim` resolves inside `C:\work\wt_a_runs`.
2. Stand-in tests on that tree first: `C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe -m pytest tests\optim\test_run_search.py tests\optim\test_plain_base.py tests\optim\test_screening_engine.py tests\optim\test_hv_frame.py -q -p no:cacheprovider` (all green, or stop and write the failure at the top of this note).
3. The light gate (RULES.md section 5): no `HYSYS_IN_USE_*.md` in FORK's `logs\notes_*`; the two protected hashes equal RULES.md's values (the launcher hashes them before and after and refuses a missing one; compare with the table under "Dry run on the real cs4 inputs").
4. The command, first with `--dry-run`, then without it (from `C:\work\wt_a_runs`; F = `C:\work\Sketch2Simulation_FYR_fork`):
   `F\.venv\Scripts\python.exe -m sketch2sim.optim.run_search --base F\runs\cs4_base_run6 --variables F\runs\cs4_inputs\cs4_search_variables.json --workbook F\runs\cs4_inputs\cs4_search.xlsx --run-folder F\runs\cs4_s1_e1 --arm engine --costing screening --seed 1 --solve-budget 1 --deadline-min 15 --fork-root F --marker F\logs\notes_A\HYSYS_IN_USE_A-S1.md`
   (without `--hv-frame` the launcher writes `F\runs\cs4_s1_e1\hv_frame.json` from the base row; copy it unchanged to `F\runs\cs4_inputs\hv_frame.json` afterwards: every later cs4 run and arm passes that one file with `--hv-frame`.)
5. Record under "HYSYS runs" and address one line to A-S2 under "Requests to other streams": the commit of `int-e1-1`, the run folder and run_id, the exit code and the JSON line; whether CapEx at the base point is a number; its value with the per-unit breakdown (`e2_breakdown.capex_by_unit_MUSD`, `capex_screening_items`); the flags (flat-priced at a curve edge, parallel units, the material classes of `screening_basis.json`); OpEx and CO2e; the protected hashes before and after; the time taken.
6. If it fails: the stage and the error at the top of this note. Cause in A-S1's files: fix on this branch (a stand-in test first) and tell the advising session, which rebuilds the integration branch. Cause in A-S2's files: a request to A-S2; never edit them.

Amendment 6 sets the order (all times this week; details in AMENDMENTS.md section 6, "A-S1"):

1. Wednesday: A1's base values without HYSYS: CHOSEN, the launcher gives A1 the skeleton's `initial` values (option 1 of amendment 6, A-S1 item 1), because step 3 checked each of them against run 6's read-backs (relative 1e-9) and the definition of done (item 10) already says that on cs4 the base values come from the skeleton file. No new base folder. Built with step 7's A1 hook.
2. Wednesday, after A-S2's one cs4 E1 (target 14:00) and merge 1 (18:00): re-cut as `sprint/a-s1-launcher-r2` from the merged `sprint/dec7` at a step boundary; run this stream's tests on it, F1's replay test with a sizing failure inside the Morris rows among them (it must pass with A-S2's E1 marking). Then, evening, on HYSYS under the light gate: milestone 2 (one evaluation), the smoke with the agents off (milestone 3), the kill check (arm random, budget 12, 20 minutes; Haochen ends the run's own HYSYS once by hand; its process id is in the marker; recorded: one row with a crash and a restart `reopened`, the budget reached, the restart's time, any licence message), then, if the smoke passed, milestone 4 unattended (agents off, the comparison arm).
3. Thursday: step 7 behind a module seam (stubs with the signatures of B-S2's brief, section 7): A1 before the variables are parsed, once per run folder; A2's chooser through `e4_chooser`; A3 after F1 (and on a rerun of a finished folder without an A3 record); A4's observer in `monitor.guarded_search`, both arms; `--crash-drill-after K` (the row counts of the base and Morris rows logged); A4's stop with its own resumable exit code; the switch for tries of record; `--live-llm` refused when `sketch2sim.config.LLM_TIMEOUT` exceeds the pin's longest deadline. A-S1 writes no prompt and no DEFAULT rule. Thursday 14:00 to 19:00: the model checks without HYSYS, detached in `C:\work\wt_a_runs` (made, see "Notes"), into `runs\cs4_agentcheck_*`, under the standing permission (at most 20 calls with A-S3's at most 3); only outcomes, error classes, field names and call counts go into this note.
4. Friday morning: one review agent over the agent hooks and A-S3's crash path; then the agents-on smoke detached from the integration tree (Morris r 2, budget 50, drill after search row 25, 60 minutes). By 15:00: `record_check.py` with its tests. Then the tries (section "Tries"), agent-driven tries before any paper search.
5. Before the first full try: show on the stand-in that cs4's settings (budget 150, Morris r 4, backbone 15) give rows in all four phases at 7 and 8 searched variables. DONE (1 Dec, 22:40 to 23:10; the launcher's engine arm on the fake backend, seed 1): at 7 variables base 1, Morris 32, Sobol 7, backbone 47, BO 63 rows (43 check rows; 948 s of CPU); at 8 variables base 1, Morris 36, Sobol 7, backbone 47, BO 59 (47 check rows; 861 s). Every phase gets rows at both counts: the cs4 workbook needs no change.

Older text of this section, kept for the commands: milestone 2 on HYSYS (light gate): run folder `runs\cs4_s1_e1`, `--solve-budget 1`, `--deadline-min 15`, `--marker C:\work\Sketch2Simulation_FYR_fork\logs\notes_A\HYSYS_IN_USE_A-S1.md` (the default when run from FORK; give it explicitly from a worktree), base `runs\cs4_base_run6`, variables `runs\cs4_inputs\cs4_search_variables.json`, workbook `runs\cs4_inputs\cs4_search.xlsx`. Before the checkpoint merge brings A-S2's code: `--arm random --costing strict` (strict CapEx is null at every cs4 point, so the one row is counted `sizing_failed`; budget 1 is below the one-in-ten stop's ten rows). With A-S2's code on the branch: `--arm engine` with the default `--costing screening` (A-S2's step 8 wants exactly this one E1 through the launcher). After it: `hv_frame.write_frame` to `runs\cs4_inputs\hv_frame.json` from the screening base row (needs A-S2's `hv_frame` on the branch).

Command for milestone 2 before the merge (from FORK or the worktree; check the light gate list in RULES.md section 5 first):

```
.venv\Scripts\python.exe -m sketch2sim.optim.run_search --base runs\cs4_base_run6 --variables runs\cs4_inputs\cs4_search_variables.json --workbook runs\cs4_inputs\cs4_search.xlsx --run-folder runs\cs4_s1_e1 --arm random --costing strict --seed 1 --solve-budget 1 --deadline-min 15 --marker logs\notes_A\HYSYS_IN_USE_A-S1.md --dry-run
```

(first with `--dry-run`, then without it.)

## Tries

One row per try of the minimum target (amendment 6, A-S1 item 7), written when the try starts (folder, commit, command) and completed when it ends, so that a try stopped by hand is listed too. Folders `runs\cs4_min_<n>`.

| # | folder | commit | command | started | outcome | agents that acted from the model |
|---|---|---|---|---|---|---|
| (none yet) | | | | | | |

## Notes

- `C:\work\wt_a_runs` (RULES.md section 6, amendment 6): made by A-S1 on 1 Dec at about 22:40 with `git worktree add --detach C:\work\wt_a_runs origin/sprint/dec7` (detached at 36cbc4d). Used for detached runs at pushed commits (A-S1's model checks and agent smoke, A-S3's two runs), one run at a time; nothing is edited or committed there. It has no `.env`: Haochen copies it himself.
- Paths named in the rules or the brief that do not exist on machine A (1 Dec, night): `logs\notes_A` (the marker folder; `logs\` exists). It is made when the first marker is written (milestone 2).
- The test helper is named `tests\optim\a_s1_helpers.py` (RULES.md section 4 says `tests\optim\<stream>_helpers.py`; `A-S1` is not a Python module name).
- `plain_base.py` imports `evaluator` (for `SETTING_MEMBERS` and `write_kind`), `gate`, `spec_manifest`, `specification` (in the exporter) and `settings`. None of the run-specific evidence modules. The brief's `rg` check over the three files finds nothing; `test_run_search.py::test_the_launcher_never_names_the_run_specific_modules` keeps it so.
- The default protected files are found by name (`probe11_cs4_oracle.hsc`, `probe16_cs4_oracle.hsc`) in the probe results folder under FORK's `tools`, and the default marker is FORK's `logs\notes_A\HYSYS_IN_USE_A-S1.md`, where FORK is the main checkout found through `git rev-parse --git-common-dir` (so a run from a worktree still uses machine A's one marker folder). `--protected` and `--marker` override both.
- `base_case_id` of a launcher run is `<case_name>-<first 16 hex of base.hsc's SHA-256>` (cs4: `cs4-7eeda86b51312ef9`).
- The run order inside `run()`: arguments; plain base (`check_folder`, image hash); run folder name; variables (`parse_variables`, `check_ready_for_search`, `check_bounds`, `SearchSpec.from_variables`); C0 with the overrides (`load_settings`, deep copy, `dataclasses.replace`, `RunFolder`, `check_inputs`, `begin_invocation`, `freeze_settings`, `launcher={...}` by `update_invocation`); the hashed copy to `work\<run_id>\base.hsc`; the energy plan, `make_engine` and the science reads (the engine's read plan plus one `bed_T_out_C` per bed); the search folder `search\<search_id>` with `variables.json` and the attribution; the light gate's check (and, for `--dry-run`, marker written and removed, then exit 0); the marker; `monitor.error_exit` with the session, E1 and `guarded_search`; F1/F2 for the engine arm; the protected hashes again and the marker removed; the paper ledger reconciled, the HV curve and the summary.
- Interface with A-S2 (confirmed here, as A-S2's brief asks; checked against A-S2's pushed `hv_frame.py` at 9ca99d7): `paper_log` reads the frame with `hv_frame.read_frame(path)` (the file `write_frame` makes: format, frame, sha256; the hash is checked) and calls `hv_frame.hypervolume_curve(rows, frame, feasible=...)` with the search rows in E1 order, each with `metrics` holding the three objectives, and the paper's own feasibility (`reference.measured_feasible`, converged; a `sizing_failed` point is never counted). It never normalises or picks a reference itself. `paper_summary.json` records the frame's digest (`hv_frame_sha256`), the file's hash, and the axis labels ("CapEx, study estimate (MUSD)", "OpEx (MUSD/y)", "CO2e (kg/t)"). Until the merge the module is not on this branch: the summary says so in `hv_note` and no curve is written.
- The engine factory (A-S2's progress note, "For A-S1"): `screening_sizing.build_cost_table(screening_sizing.units_from_d0(d0_record))`, then `MetricsEngine(settings, plan, cost_table=table, costing_scope="screening")`. The launcher passes the engine's read plan to E1 in E1's mapping form (every entry by group and key, the same `Read` fields) plus one `bed_T_out_C` per bed, as the M2 driver did; E1's screening admission compares the costing groups with the engine's own read plan, which these equal. To check at the merge: one stand-in E1 through `run_search` with A-S2's real engine (A-S2's `test_screening_engine.py` has an E1 on FakeHysys to copy).

## HYSYS runs

None (tonight is stand-in work only).

## Requests to other streams

- B-S1 (for your searches on machine B; nothing to build): a frozen test workbook is never copied and edited, so the launcher takes the search size from the command line as logged overrides (since 3ae5e76 on `sprint/a-s1-launcher`): `--solve-budget N` and `--optimizer KEY=VALUE`, repeatable, for any optimizer setting but the seed (for example `--optimizer morris_r=4 --optimizer backbone_evals_per_run=15 --optimizer sobol_factor=2`; nested keys as `stopping.hv_window=20`). Each value must lie inside the workbook row's own range (C0's minimum of 10 for `solve_budget` is the one exception, through `--solve-budget`); each is recorded with its provenance in `settings_resolved.json`, `run_manifest.json` and `paper_summary.json`. Also for machine B: `--marker logs\notes_B\HYSYS_IN_USE_B-S1.md`, `--costing strict` until A-S2's screening code is on your branch, and `--run-folder runs\new_<case>_search_<n>`. The JSON line and exit codes are in `run_search.py`'s docstring (0, 2-9).
- A-S2 (done on A-S2's side: factory named, `hv_frame.py` pushed; A-S1 wired both, see Notes). Please keep `hypervolume_curve(rows, frame, feasible=...)` and `read_frame(path)` as pushed at 9ca99d7.
- A-S2, for Haochen's rule "a point the estimate cannot size counts as a failed point" (Decisions received, 1 Dec 20:12): A-S1's side is the engine view in `run_search.py` (no change needed in `evaluator.py`, `loop.py` or `pareto_*.py`; your note's warning that a null screening CapEx "still stops the search (`loop.py` 231-238)" is answered by it). It relies on what your screening engine already does at 08f13fa, please keep it so: (1) at a point where an item cannot be sized or priced, the engine RETURNS (never raises) with `metrics.capex_MUSD` null and the reasons as "missing: ..." texts under `flags["capex_MUSD"]` (E1 stores them as `e2_flags`; the view copies them into the row's `costing_failure.reasons` and the paper line's `failure_reasons`); (2) `missing_by_objective` names `capex_MUSD` only for a static gap, when no point can be costed (that still refuses the search at the start, as it should); (3) OpEx and CO2e stay computed at such a point when they can be.
- ANSWERS to A-S2's requests (A-S2's note, "Requests to other streams", read at 58da6a4):
  - Rule 4 (E1 marks an unsized point `sizing_failed` with `gate.sizing_failure.reasons`): DONE at 72dcc98. Counted in `paper_summary.json` (`sizing_failed`, `sizing_failed_share`); the run stops with exit 8 past one search row in ten (from ten rows on); an unsized base row makes no frame and stops after the base row with exit 8; the paper line's `failure_reasons` reads `gate.sizing_failure.reasons`. The same string "sizing_failed" is used until `evaluator.SIZING_FAILED` reaches this branch with merge 1. Counting it in F2's `report.md` as well: with question 4 (F2 for a new case), not before.
  - Review S4 (an optional `engine_version` argument to `search_identity` so that a screening search's identity names `e2-6-screening`): YES, wanted, on one condition: E1's own identity (`SearchIdentity._for_evaluator`) must derive the same version from its `metrics_engine`, because the launcher refuses a run whose E1 identity differs from its own (`evaluator.search_identity != identity`). The launcher then passes `engine_version=engine.version`. Tell A-S1 the commit; A-S1 adds the argument the same day.
  - Rule 3 (margin 0.5): DONE (paper_log through `hv_frame`, 27b5e0a; the frame from the base row, 72dcc98).
  - Rule 1 (the screening basis): DONE at 72dcc98: after the base row `screening_sizing.write_screening_basis(<run folder>/screening_basis.json, engine)` once; a run resumed in a new process builds the engine with `material_classes` from that file; its SHA-256 is in `paper_summary.json`.
- A-S2, closed (step 6's gap, answered by A-S2's E1 marking at 04d7967): the launcher's view alone is not enough once F1 runs. F1 replays the engine's Morris report (and its other phases) from E1's raw ledger, where an unsized point is converged with a null CapEx; the engine saw it failed; F1 refuses ("the stored Morris report differs from the returned effects", `engine/loop.py:776`/`878`). Two ways to close it; A-S1 prefers (a): (a) E1 itself stores such a row as failed: in `evaluator.py` (yours, additive), when the screening engine returns a null `capex_MUSD` at a point whose stage 1 passed, write the row with `gate.status` "failed", `gate.failure_label` "sizing_failed" and the reasons kept (for example `gate.costing_failure`), after G2's ladder and without starting it; then the engine, F1 and the paper all read one truth and the launcher's view becomes a no-op. Please check whether anything validates `failure_label` against `gate.FAILURE_LABELS` (B-S1's `gate.py`, kept unchanged) before you choose it. (b) If (a) cannot be additive: A-S1 adds an optional `row_view` keyword to `pareto_run.finish_nominal_search` and `pareto_verification.verify_front` (files RULES.md lets A-S1 edit, additive only) and passes the launcher's view, so F1 replays from the same rows as the engine. Say which, and A-S1 does its part.

## Resume prompt

RULES.md section 7's prompt, filled in (it replaces the brief's, as amendment 5 says):

```
You continue sprint work stream A-S1 on machine A, in the working folder that progress/A-S1.md names.
Read docs/optimization/sprint/RULES.md, briefs/BRIEF_A-S1_launcher.md, briefs/AMENDMENTS.md and progress/A-S1.md in full.
git fetch; stay on sprint/a-s1-launcher in that folder (never switch to a branch that a worktree folder holds); git pull --ff-only.
Read the requests addressed to A-S1 in the other branches' progress notes and in REHEARSALS.md.
Do the next step named in the progress note, editing only files your stream owns.
Commit and push after each step and update the progress note. HYSYS only under the light gate.
```

Python is FORK's `.venv\Scripts\python.exe`, run from the working folder with `-m pytest` (check that `import sketch2sim` resolves inside the working folder). RULES.md, AMENDMENTS.md and the other streams' notes are read at the head of `origin/sprint/dec7` and of their branches (`git show`), never at an older commit.
