# A-S2 progress: screening CapEx and the fixed hypervolume frame (machine A)

Branch `sprint/a-s2-screening-capex`, cut from `sprint/dec7` at 075121c. Brief: `docs/optimization/sprint/briefs/BRIEF_A-S2_screening_capex.md`.

## Decisions received

Relayed on 1 Dec 2026 (received about 20:22, laptop clock) by the advising session (`local_32b3db0d`); Haochen's answer of 1 Dec, 20:12, to the card "Use the four recommended cost rules for the screening estimate?", in his words: "Yes, all four".

1. A unit hotter than 400 °C is priced as stainless steel. Build: the material class is fixed once per run at the base point from the hottest stream at the unit's ports; above 400 °C the stainless-steel factors of the same book tables (DEFAULT, table and page); written into the run folder and used at every point of the run. General rule, no case tag.
2. A unit larger than its price curve covers is priced as several equal units: n = ceil(S / s_max), each at S / n, flagged with the true size and n. Below s_min: the edge, flagged, unchanged. (Answers question 2.)
3. The hypervolume frame keeps the margin 0.5. (Answers question 1; A-S1 is told that "1.1 x base" is superseded.)
4. A point the estimate cannot size counts as a failed point and is reported: a converged point whose screening size or price cannot be computed returns as a failed evaluation with its own failure class (for example `sizing_failed`), reasons kept, counted in the report; not by editing `engine/loop.py` (A-S3's); the smallest place in A-S2's or A-S1's files, agreed through "Requests to other streams". More than about one point in ten failing this way: stop and ask.

Also from that message (the advising session's checks, not Haochen's decisions): the strict cs4 CapEx is null at every cs4 point, so the factor-of-2 comparison cannot fire; keep per-unit sizes and costs in every row for an offline re-pricing; fix every sizing basis once per run (material class, column vapour-rate rule, drum rule) and write it into the run folder; texts and figures say "CapEx, study estimate" (ledger keeps `screening_estimate`); quote the book's own accuracy (Turton 4th ed., section 7.1, PDF p. 206: +40 % to -25 %), never the plan's older symmetric range; question 3: keep the class rows in `SCREENING_DEFAULTS` this week (Haochen not yet asked); NOT approved: the rotary-compressor curve below 450 kW (keep the flagged edge). Order: rules 2 and 3, then 4, then 1.

Integrity note received 1 Dec 2026 (about 20:25, laptop clock; the advising session's note of 20:21): the section "simple_test_cases" of FACTS.md at 075121c held values printed on a test case's drawing; commit cdf6f11 on `sprint/dec7` replaces it; RULES.md rule 15 forbids reading `C:\work	est sets` and `C:\work\S2S_handover_*`.

- Did this session read that section? **Yes.** At the start (1 Dec, evening) it read FACTS.md in full, that section included, because the start message said to read the parts the brief points to and the file is short. It has not read the file again since, and will not.
- Did anything built use a value from it? **No.** Every constant comes from Turton (4th ed.) or Towler and Sinnott with its page; the cost rules are Haochen's general rules and the brief's. The rotary-compressor curve was never built. One coincidence, disclosed and removed: the small stand-in plant of the tests gave its made-up light component a molecular weight of 44 (a round number; propane's is 44.1, and that test case is a C3 splitter; the section itself holds no molecular weights). It is 50 now; a 300 kW stand-in cooler duty and a 300 kPa stand-in pressure, also round numbers of no relation to the test case, were changed to 350 kW and 320 kPa so that no stand-in number equals one of that section. No assertion depended on them.
- Also disclosed: as the brief instructed (section "Plan"), this session read `C:\work\S2S_handover_2026-11-29\SPRINT_PLAN_2026-12-07.md` and `SPRINT_EXECUTION_STATE.md` once at the start, before rule 15; the second names test 2's published source and its printed feed and purity. Nothing of it is used, and neither folder will be read again. This session never opened anything under `C:\work	est sets`.
- The full decision text is in `docs/optimization/sprint/briefs/AMENDMENTS.md` on `origin/sprint/dec7` (not read yet; the relayed message above was followed).

## Questions for Haochen (open)

1. **Screening class rows in the workbook** (former question 3): kept in `SCREENING_DEFAULTS` meanwhile, as the advising session confirmed; moving them into the workbook needs four existing assertions changed (`test_settings_template.py::test_the_tables_of_section_10`, `test_capex_settings.py::test_scoped_rows_match_each_approved_purchase`, `test_pressure_branches_match_the_approved_intervals_and_coefficients`, `test_sizing_scopes_and_worked_vs_assumed`).
2. **A compressor below the 450 kW curve**: priced at the flagged edge (the rotary-compressor curve is not approved).

## Done

| step | what | tests | commit |
|---|---|---|---|
| 0 | Branch created from `origin/sprint/dec7` (075121c); `import sketch2sim` resolves inside the worktree. Baseline of the related existing tests (`test_sizing`, `test_metrics`, `test_metrics_engine`, `test_capex_*` (4 files), `test_settings_*` (9 files)) | 1037 passed, 319 s | 7798bcc |
| 7 | `sketch2sim/optim/hv_frame.py`: `fixed_frame(base_metrics, *, margin=0.5)`, `normalise(row_metrics, frame)`, `hypervolume_curve(rows, frame, *, feasible=None)` (index = 1-based position in `rows`; default feasibility E1's `is_feasible`; through `engine.hypervolume.hypervolume`), `write_frame(path, frame) -> sha256` (never overwrites), `read_frame(path) -> (frame, sha256)` (refuses a hash mismatch), `frame_sha256`. Rule z = (f - f_base) / abs(f_base), reference z = +margin; a zero, missing or non-finite base objective raises `FrameError` (ask Haochen). Tests `tests/optim/test_hv_frame.py` (made-up numbers, a negative OpEx) | 13 passed | 9ca99d7 |
| rule 1 | `screening_sizing`: `material_threshold_C` 400 (DEFAULT, Haochen's rule) and stainless-steel rows `class_ss:<class>` beside the carbon-steel ones (Turton 4th ed., read on the page images: exchangers and kettle reboiler F_M 2.70, Table A.3 ID 5; vessels and towers 3.10, ID 20; centrifugal pump 2.30, ID 39 (chart read); sieve trays F_BM 1.85, Table A.6 ID 61; centrifugal compressor F_BM 5.75, ID 2 (chart read); fired-heater tubes 2.80, ID 55; each with its carbon-steel base F_BM0; the drive keeps 1.50); `material_classes(table, stream_T_C)` (the hottest temperature read at a unit's ports; above 400 C stainless, otherwise carbon steel; no read: carbon steel, `hottest_C` None); every costed port's temperature joins the read plan; `price_screening(..., materials=)`; `screening_basis(engine)` and `write_screening_basis(path, engine)` (`screening_basis.json`: material classes, threshold, column vapour-rate rule, drum rule, defaults hash; written once). `metrics_engine`: `MetricsEngine(..., costing_scope="screening", material_classes=None)`: given classes are used as they are; otherwise the engine decides them at its first priced point (the base row) and keeps them for the run; property `material_classes`; rows carry `screening_material_classes`, `screening_material_basis` (given / decided at this point / decided at an earlier point) and `screening_material_evidence`. The classes are not in the configuration hash, so a resumed run that passes the stored classes keeps its identity. Column vapour rule and drum rule are fixed by unit type (no switch between points) | 52 passed; `test_metrics_engine.py`, `test_evaluator.py`, `test_capex_evaluator_integration.py`: 711 passed | this commit |
| rule 4 | `evaluator.py` (additive): `SIZING_FAILED = "sizing_failed"`; after costing, a screening engine's converged point with a null CapEx becomes a failed evaluation (`gate.status` failed, `gate.failure_label` `sizing_failed`, `gate.sizing_failure.reasons` = the CapEx flags), its `raw` and `scale_factor` kept; the G2 ladder skips this class; `engine/loop.py` untouched (its `converged` is false, so no ObjectiveMissing). Docstring and hand check now quote Turton's +40 % / -25 % (section 7.1, PDF p. 206). Test on FakeHysys: forced null price gives `sizing_failed`, reasons and reads kept, ladder not called | 48 passed; `test_evaluator.py`, `test_capex_evaluator_integration.py`, `test_metrics_engine.py`: 711 passed | 04d7967 |
| rules 2, 3 | Rule 2: a size above its curve is priced as n = ceil(S / s_max) equal units of S / n (`priced_as_parallel_units`, `parallel_units` and the true size in `capex_screening_items`, list `capex_screening_parallel_items`); a vessel priced as n units takes each unit's Eq. A.2 diameter from its own volume at L/D 3. Below s_min unchanged (the edge). Rule 3: margin 0.5 is `hv_frame.DEFAULT_MARGIN` already. | 47 passed | abcf554 |
| 6 | `metrics_engine.py` (additive): `MetricsEngine(..., costing_scope="screening")`, version `e2-6-screening` (`SCREENING_VERSION`, `SCREENING_SCOPE`, property `costing_scope`). The screening table carries its pricing rule (`ScreeningCostTable.pricing` = `screening_sizing`), so the engine module imports nothing new and the unchanged whitelist test `test_the_engine_imports_only_k_modules_metrics_and_economics` passes. Build: static gaps (a costed item without its planned duty or power, a column without its stage count, a reactor with no volume rule, a missing MW or sizing row) go to `missing_by_objective`; an item whose planned utility contradicts its class is refused. Read plan adds `stream_T_C` (exchanger ends, drum vapour outlets, column tops and bottoms), `costing_stream_P_kPa` (every port of a costed unit) and `component_flows_kgmole_h` keyed `screening:<stream>/<component>` (drum outlets, column tops). Row: `metrics.capex_MUSD` = screening total module, flag `study estimate (screening, by equipment class)`; `e2_breakdown` adds `capex_basis` = `screening_estimate`, `capex_screening_by_unit_MUSD` (= `capex_by_unit_MUSD`, so `ledger_derived` holds), `capex_screening_items` (per item: true and priced size, curve range, edge, F_P with its rule and pressure, factors, costs), `capex_screening_edge_items`, `capex_screening_edge_share`, `screening_flags`, `screening_defaults_sha256`, `capex_strict_MUSD` and `capex_strict_missing` (the class-based strict path beside it: on the development unit set its static gaps make it null, listed; elsewhere `no strict cost table`). Configuration hash adds the scope and `screening_defaults_sha256` (screening only). `evaluator.py` (additive, around line 1797): a screening engine's costing reads are admitted when they equal its read plan, with no cs4 binding; otherwise E1 behaves as before. Also: a drum with no flow is a zero size priced at the curve's lower edge; Eq. A.2 without a diameter takes it from the priced volume at L/D 3 (both flagged). Tests `tests/optim/test_screening_engine.py`: small plant of another shape, development-shaped plant (unit ids of the fixture manifest, made-up names and reads), static gaps, refusals, hash, a golden digest of the strict engine's outputs (equal to commit 075121c's engine on invented reads: d5ef93ec...), and one E1 evaluation on FakeHysys (admission, merged port reads, non-null screening CapEx) | A-S2 47 passed; with the 16 related files and `test_evaluator.py`: 1660 passed (335 s) | 08f13fa |
| 1-5 | `sketch2sim/optim/screening_sizing.py` (no case tag; a test greps it): the constants table `SCREENING_DEFAULTS` (each entry value, unit, DEFAULT, source; class rows for 10 classes from Turton Tables A.2-A.6, U for two new services and the drum, column and Trouton constants from Turton Table 11.6 and Towler and Sinnott Table 12.1, Fig. 11.29, sections 8.6 and 8.10), `units_from_d0`, `build_cost_table` (by HYSYS TypeName; unknown type -> `ScreeningTypeError`), the kernels (exchanger area, drum, column vapour rate and diameter, ideal-gas density, Eq. A.3 and Eq. A.2, governing pressure), `utility_for_duty`, `size_screening` (from one point's reads) and `price_screening` (edge pricing with `priced_at_curve_edge_below/above`, the true size kept; any missing size gives None with reasons). Hand check `docs/optimization/sprint/A-S2_hand_check.md`: fixed-tube cooler and centrifugal pump, hand and code agree within 0.01 %. Tests `tests/optim/test_screening_sizing.py` with the stand-in helper `tests/optim/a_s2_helpers.py` (made-up names: a development-shaped record and a small plant of another shape) | 24 passed | 0d4e47a |

## Next step

1. One review agent over the `metrics_engine.py` and `evaluator.py` change before any HYSYS use (brief section 9), fix once.
2. Step 8 (Wednesday after lunch, light gate): one E1 at the cs4 base with the screening scope, preferably through A-S1's `run_search.py` with budget 1 once A-S1 has wired the factory.

## Offline replay of the stored first E1 on run 6 (step 6, last part; numbers kept here only)

Read-only: `runs/cs4_first_e1_run6/search/6d7596b6.../evaluations.jsonl` (its one row, origin base, gate ok), its `settings_resolved.json`, and D0's `runs/m1_cs4/d0/20261128T223211Z-aa7563/d0_record.json`, through `size_screening` and `price_screening` (script in the session scratchpad, not committed). The stored row predates the screening reads, so the drum outlets' and the column top's component flows are absent: V-101, V-102, V-103, the T-101 shell and its trays wait (so no total CapEx offline; the HYSYS E1 of step 8 reads them). The 11 other items price:

| item | class | size | priced at | edge | P (barg) | F_P | F_BM | C_BM (MUSD) |
|---|---|---|---|---|---|---|---|---|
| C-101A/B | compressor | 57.85 kW fluid | 450 | below | - | - | 2.75 | 0.832 |
| C-101A/B drive | explosion-proof motor | 77.14 kW | 77.14 | - | - | - | 1.50 | 0.095 |
| E-101 | fixed tube | 91.84 m² | 91.84 | - | 24.49 | 1.097 | 3.451 | 0.159 |
| E-102 | fixed tube | 276.8 m² | 276.8 | - | 22.99 | 1.089 | 3.438 | 0.251 |
| E-103 | fixed tube | 6.085 m² | 10 | below | 1.79 | 1.0 | 3.29 | 0.102 |
| E-105 | fixed tube | 25.43 m² | 25.43 | - | 1.49 | 1.0 | 3.29 | 0.111 |
| H-101 | fired heater | 11,200 kW | 11,200 | - | 24.19 | 1.006 | 2.162 | 3.886 |
| P-101A/B | centrifugal pump | 20.5 kW | 20.5 | - | 24.79 | 1.425 | 4.872 | 0.052 |
| R-101 | vertical vessel | 66.2 m³ (both beds) | 66.2 | - | 23.99 | 7.72 (D 3.04 m from L/D 3) | 16.3 | 1.537 |
| T-101/cond | fixed tube | 108 m² | 108 | - | 1.79 | 1.0 | 3.29 | 0.161 |
| T-101/reb | kettle reboiler | 113.2 m² | 100 | above | 1.79 | 1.0 | 3.29 | 0.650 |

- Bare-module sum of the priced items 7.83 MUSD (x 1.18 = 9.24 MUSD): a partial sum for orientation only, not a CapEx.
- Edge-priced (as replayed before rule 2): 3 items (C-101A/B below, E-103 below, the reboiler above), 1.58 of the 7.83 MUSD priced (about 20 %), under the brief's stop line of one half. C-101A/B at the 450 kW edge is the largest single overestimate (57.85 kW of fluid power). Under rule 2 the reboiler (113.2 m², curve to 100 m²) becomes two kettle reboilers of 56.6 m².
- The strict CapEx of that row was null (19 reasons, as recorded before the sprint).
- Watch at step 8: R-101's Eq. A.2 diameter comes from L/D 3 (3.04 m); the fired heater dominates the priced sum.

## For A-S1 (interface)

- No workbook row is needed: build `cs4_search.xlsx` from the template as it is (question 3 above).
- Engine factory: `table = screening_sizing.build_cost_table(screening_sizing.units_from_d0(d0_record), utilities=<unit id -> utility, optional, for a D0 record without tags>)`, then `MetricsEngine(settings=..., plan=..., cost_table=table, costing_scope="screening")`. Pass `engine.read_plan()` as E1's `raw_reads` unchanged (it now holds `costing_stream_P_kPa` and `screening:` flow keys; E1 refuses a plan without them).
- `hv_frame`: see step 7 above; please confirm the interface in your progress note.
- Note for the launcher: a converged row whose screening CapEx is null (for example a heater whose outlet passes its steam temperature, a terminal difference at or below 0) still stops the search (`loop.py` 231-238); the flags name the item.

## HYSYS runs

None (tonight is stand-in work only).

## Requests to other streams

- To A-S1 (rule 4): rows E1 turns into failed evaluations carry `gate.failure_label = "sizing_failed"` (import `evaluator.SIZING_FAILED`) with `gate.sizing_failure.reasons`. Please count them in `paper_summary.json` and in the report, and stop the run (exit, ask Haochen) when more than about 1 search row in 10 fails this way. A base row that fails this way cannot make the HV frame: stop and ask.
- To A-S1 (rule 3): `hv_frame.DEFAULT_MARGIN` 0.5 is decided; the "1.1 x base" wording of your brief is superseded.
- To A-S1 (rule 1): after the base row, write the run's basis once with `screening_sizing.write_screening_basis(<run folder>/screening_basis.json, engine)` (it refuses before the first priced point and never overwrites). When a run is resumed in a new process, build the engine with `material_classes=<the stored screening_basis.json material_classes>`, so every point of the run keeps the base point's classes. Same file for every arm and seed of a case? No: each run decides at its own base row, which is the same point for all arms (the base case), so the classes agree; record the file's SHA-256 in the paper summary.

## Notes

- Paths checked on this machine (1 Dec, evening): the run 6 base folder `runs\m1_cs4\d1\20261130T202437Z-d2037d` holds `base.hsc`, `d1_record.json`, `gate_record.json`, `match_report.json`, `spec_manifest.json` (no `d0_record.json`; the cs4 D0 record is `runs\m1_cs4\d0\20261128T223211Z-aa7563\d0_record.json`). A-S1's plain base folder `runs\cs4_base_run6` and `docs\optimization\sprint\BASE_FOLDER.md` do not exist yet. Read only; nothing of them goes into code, tests or fixtures.
- E1 admits the costing read groups (`costing_stream_P_kPa`, ...) only for the scoped cs4 engines (`evaluator.py` 1792-1821). The screening scope's port-pressure reads therefore need an additive change in `evaluator.py` (A-S2 owns it), planned with step 6.

## Resume prompt

```
You continue work stream A-S2 (screening CapEx) on machine A, repo C:\work\Sketch2Simulation_FYR_fork.
git fetch; switch to branch sprint/a-s2-screening-capex and pull. Never merge, rebase, reset or force-push.
Read docs/optimization/sprint/RULES.md, briefs/BRIEF_A-S2_screening_capex.md and progress/A-S2.md in full.
Continue at the "next action" in the progress note; tests on the stand-in first; commit, push and update the note after each step.
Never read .env; never open probe11/probe16 .hsc in place; HYSYS only under the light gate in the brief.
Stop and ask Haochen on any point in the brief's section 10.
```
