# A-S1 progress (search launcher, machine A, branch sprint/a-s1-launcher)

Questions for Haochen: none open.

## Done

| Step | What | Tests | Commit |
|---|---|---|---|
| 1 | `sketch2sim\optim\plain_base.py` (format of brief 7.1: `write_plain_base`, `check_folder`, `PlainBase`, `LookupPlan`, CLI `check`); `docs\optimization\sprint\BASE_FOLDER.md` (7.1 verbatim, plus a list of the writer's additive keywords); test helper `tests\optim\a_s1_helpers.py` | `test_plain_base.py`: 37 passed | d29a90a |
| 2 | `plain_base.export_from_d1` and CLI `export-d1`; run once on machine A to `runs\cs4_base_run6\` (no HYSYS) | `test_plain_base.py`: 44 passed (7 new, on a synthetic D1 folder over the suite's stand-in D0 record and manifest, through the real `plan_d1`) | 5c8df8e (code), this note in the next commit |

## Step 2 run: `runs\cs4_base_run6\` (machine A, 1 Dec, about 20:00)

Command (from the worktree, code at 5c8df8e, clean): `python -m sketch2sim.optim.plain_base export-d1 --d1 runs\m1_cs4\d1\20261130T202437Z-d2037d --d0 runs\m1_cs4\d0\20261128T223211Z-aa7563 --dest runs\cs4_base_run6 --image images\cs4.png --fork-root FORK --product-stream S15 --product-component Benzene --feed S1=toluene --feed S3=hydrogen --design-basis tests\optim\fixtures\cs4_inputs\design_basis.json --registry sketch2sim\optim\hysys\hysys_com_facts.json --workbook sketch2sim\optim\settings\optim_settings.xlsx --case-name cs4`. Exit 0; `check` exit 0.

- `plan_d1` with run 6's three flags ACCEPTED today's sources (no fallback). Its inputs equal the D1 record's `inputs` except `registry_sha256` (record 127c57bd..., today 8181c266...: the registry gained entries since run 6). The brief's "source drift" for the D0 record and the design basis was a comparison of file bytes with D1's canonical-JSON hashes: by D1's own rule they are equal. No question for Haochen from step 2.
- The run-6 D1 and D0 folders hashed before and after: unchanged.
- Settings sets: both recycles' seven settings members as D1 left them (sensitivities 1.0, MaximumIterationsValue 100), plus the column cap: search 1000, reporting 10000 (both DEFAULT constants, `M1_RUN_PLAN.md:40`; D1 writes no cap).
- Beds: area pi/4 x D^2 x 1 tube (D from the manifest; the tube count is DEFAULT 1, which E1 checks on the case), void fractions 1.0 from `match_report.json`. Reference flow of `H2_to_tol_fresh` from the one fixed fresh feed (S1). Credited streams: null (none named).

| File in `runs\cs4_base_run6\` | SHA-256 |
|---|---|
| base.hsc (= run 6's `base.hsc`) | 7eeda86b51312ef9641214b42dc6c658af2a8d6c21d7183d8a838638616dc7f7 |
| plain_base.json (`plain_base_sha256`) | 8b589bf0d220d2fc61d7da26907627d09bef721575fc38db7e1ed1676199895d |
| gate_inputs.json | 881c8927626f9f84a749c7c2b95e7eded6201b43dd0084f07b1e29d7bee717a4 |
| lookup.json | 8c4aaeddd2646e9ac574cfdf696080bbe097b548cdcbfaf052b0c8bb88e8e42d |
| physical.json | 58d2fe4c1b537fc3551720344090ceb5c4b8369f5ba701d42450606ab34c1a6e |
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

## Next step

Step 4 (`run_search.run` on the stand-in, `--arm`/`--seed`, with `paper_log.py`), then step 5 (CLI and light gate). Tonight's milestone: the launcher end to end on the stand-in, its tests green. `hv_frame.json` waits for milestone 2 and A-S2's `hv_frame.py`.

## Notes

- Paths named in the rules or the brief that do not exist on machine A (1 Dec, night): `logs\notes_A` (the marker folder; `logs\` exists). It is made when the first marker is written (milestone 2).
- The test helper is named `tests\optim\a_s1_helpers.py` (RULES.md section 4 says `tests\optim\<stream>_helpers.py`; `A-S1` is not a Python module name).
- `plain_base.py` imports `evaluator` (for `SETTING_MEMBERS` and `write_kind`), `gate`, `spec_manifest`, `specification` (in the exporter) and `settings`. None of the run-specific evidence modules.

## HYSYS runs

None (tonight is stand-in work only).

## Requests to other streams

None.

## Resume prompt

```
You are build session A-S1 (search launcher) on machine A, FORK C:\work\Sketch2Simulation_FYR_fork.
git fetch; git switch sprint/a-s1-launcher; git pull --ff-only. Read docs\optimization\sprint\RULES.md, briefs\BRIEF_A-S1_launcher.md and progress\A-S1.md in full.
Continue from "Next step" in the progress note. Follow the brief's rules: no .env, protected .hsc never opened, frozen probes, no installs, no edits outside owned files.
HYSYS only under the light gate (start check, copy of base, deadline, protected hashes before/after, marker in logs\notes_A).
After each step: tests green, update the progress note, commit, push this branch only. Never merge, rebase, reset or force-push.
Opus, maximum effort. Stop and ask Haochen on any item of the brief's section 10.
```
