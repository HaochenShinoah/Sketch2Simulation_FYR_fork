# A-S2 progress: screening CapEx and the fixed hypervolume frame (machine A)

Branch `sprint/a-s2-screening-capex`, cut from `sprint/dec7` at 075121c. Brief: `docs/optimization/sprint/briefs/BRIEF_A-S2_screening_capex.md`.

## Questions for Haochen (open; the brief's default is used meanwhile)

1. **Hypervolume margin.** The brief proposes reference z = +0.5 (margin 0.5) on z = (f - f_base) / |f_base|. A-S1's brief, section 10, also names "1.1 x base" (that is a margin of 0.1). Which margin? Meanwhile: 0.5.
2. **A size above a cost curve's range.** The brief prices it at s_max and flags it (`priced_at_curve_edge_above`, true size kept). The alternative is parallel units (n = ceil(S / s_max), each at S / n). Meanwhile: the edge, as the brief says.
3. **Screening class rows in the workbook (brief step 2) against "existing tests unchanged" (brief section 1).** Adding screening rows to the template breaks existing assertions that must pass unchanged: `test_settings_template.py::test_the_tables_of_section_10` (exactly 4 rows in `tbl_u_by_service`), `test_capex_settings.py::test_scoped_rows_match_each_approved_purchase` (the item set equals the cs4 purchases), `test_pressure_branches_match_the_approved_intervals_and_coefficients` and `test_sizing_scopes_and_worked_vs_assumed` (exact row sets). Filling B1/B2/F_M on the shared `correlations` rows would change the unscoped strict path (scope None). Meanwhile: the screening class factors (B1, B2, F_M or F_BM, the Eq. A.3 constants) and the two new U services live in one table in `screening_sizing.py`, each marked DEFAULT with its book, table and page; every value the workbook already holds (Table A.1 curves, CEPCI, contingency factor, the four U services, minimum approach, hold-ups, L/D, tray spacing, flooding fraction, tray efficiency) is read from the settings, never repeated in code. The workbook and C0 are unchanged, so A-S1's cs4 search workbook is the template as it is. Should the class rows move into the workbook (that needs the four assertions above changed)?

## Done

| step | what | tests | commit |
|---|---|---|---|
| 0 | Branch created from `origin/sprint/dec7` (075121c); `import sketch2sim` resolves inside the worktree. Baseline of the related existing tests (`test_sizing`, `test_metrics`, `test_metrics_engine`, `test_capex_*` (4 files), `test_settings_*` (9 files)) | 1037 passed, 319 s | 7798bcc |
| 7 | `sketch2sim/optim/hv_frame.py`: `fixed_frame(base_metrics, *, margin=0.5)`, `normalise(row_metrics, frame)`, `hypervolume_curve(rows, frame, *, feasible=None)` (index = 1-based position in `rows`; default feasibility E1's `is_feasible`; through `engine.hypervolume.hypervolume`), `write_frame(path, frame) -> sha256` (never overwrites), `read_frame(path) -> (frame, sha256)` (refuses a hash mismatch), `frame_sha256`. Rule z = (f - f_base) / abs(f_base), reference z = +margin; a zero, missing or non-finite base objective raises `FrameError` (ask Haochen). Tests `tests/optim/test_hv_frame.py` (made-up numbers, a negative OpEx) | 13 passed | 9ca99d7 |
| 6 | `metrics_engine.py` (additive): `MetricsEngine(..., costing_scope="screening")`, version `e2-6-screening` (`SCREENING_VERSION`, `SCREENING_SCOPE`, property `costing_scope`). The screening table carries its pricing rule (`ScreeningCostTable.pricing` = `screening_sizing`), so the engine module imports nothing new and the unchanged whitelist test `test_the_engine_imports_only_k_modules_metrics_and_economics` passes. Build: static gaps (a costed item without its planned duty or power, a column without its stage count, a reactor with no volume rule, a missing MW or sizing row) go to `missing_by_objective`; an item whose planned utility contradicts its class is refused. Read plan adds `stream_T_C` (exchanger ends, drum vapour outlets, column tops and bottoms), `costing_stream_P_kPa` (every port of a costed unit) and `component_flows_kgmole_h` keyed `screening:<stream>/<component>` (drum outlets, column tops). Row: `metrics.capex_MUSD` = screening total module, flag `study estimate (screening, by equipment class)`; `e2_breakdown` adds `capex_basis` = `screening_estimate`, `capex_screening_by_unit_MUSD` (= `capex_by_unit_MUSD`, so `ledger_derived` holds), `capex_screening_items` (per item: true and priced size, curve range, edge, F_P with its rule and pressure, factors, costs), `capex_screening_edge_items`, `capex_screening_edge_share`, `screening_flags`, `screening_defaults_sha256`, `capex_strict_MUSD` and `capex_strict_missing` (the class-based strict path beside it: on the development unit set its static gaps make it null, listed; elsewhere `no strict cost table`). Configuration hash adds the scope and `screening_defaults_sha256` (screening only). `evaluator.py` (additive, around line 1797): a screening engine's costing reads are admitted when they equal its read plan, with no cs4 binding; otherwise E1 behaves as before. Also: a drum with no flow is a zero size priced at the curve's lower edge; Eq. A.2 without a diameter takes it from the priced volume at L/D 3 (both flagged). Tests `tests/optim/test_screening_engine.py`: small plant of another shape, development-shaped plant (unit ids of the fixture manifest, made-up names and reads), static gaps, refusals, hash, a golden digest of the strict engine's outputs (equal to commit 075121c's engine on invented reads: d5ef93ec...), and one E1 evaluation on FakeHysys (admission, merged port reads, non-null screening CapEx) | A-S2 47 passed; related existing set: see below | this commit |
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
- Edge-priced: 3 items (C-101A/B below, E-103 below, the reboiler above), 1.58 of the 7.83 MUSD priced (about 20 %), under the brief's stop line of one half. C-101A/B at the 450 kW edge is the largest single overestimate (57.85 kW of fluid power).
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

None yet.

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
