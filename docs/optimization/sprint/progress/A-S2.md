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
| 7 | `sketch2sim/optim/hv_frame.py`: `fixed_frame(base_metrics, *, margin=0.5)`, `normalise(row_metrics, frame)`, `hypervolume_curve(rows, frame, *, feasible=None)` (index = 1-based position in `rows`; default feasibility E1's `is_feasible`; through `engine.hypervolume.hypervolume`), `write_frame(path, frame) -> sha256` (never overwrites), `read_frame(path) -> (frame, sha256)` (refuses a hash mismatch), `frame_sha256`. Rule z = (f - f_base) / abs(f_base), reference z = +margin; a zero, missing or non-finite base objective raises `FrameError` (ask Haochen). Tests `tests/optim/test_hv_frame.py` (made-up numbers, a negative OpEx) | 13 passed | this commit |
| 1-5 | `sketch2sim/optim/screening_sizing.py` (no case tag; a test greps it): the constants table `SCREENING_DEFAULTS` (each entry value, unit, DEFAULT, source; class rows for 10 classes from Turton Tables A.2-A.6, U for two new services and the drum, column and Trouton constants from Turton Table 11.6 and Towler and Sinnott Table 12.1, Fig. 11.29, sections 8.6 and 8.10), `units_from_d0`, `build_cost_table` (by HYSYS TypeName; unknown type -> `ScreeningTypeError`), the kernels (exchanger area, drum, column vapour rate and diameter, ideal-gas density, Eq. A.3 and Eq. A.2, governing pressure), `utility_for_duty`, `size_screening` (from one point's reads) and `price_screening` (edge pricing with `priced_at_curve_edge_below/above`, the true size kept; any missing size gives None with reasons). Hand check `docs/optimization/sprint/A-S2_hand_check.md`: fixed-tube cooler and centrifugal pump, hand and code agree within 0.01 %. Tests `tests/optim/test_screening_sizing.py` with the stand-in helper `tests/optim/a_s2_helpers.py` (made-up names: a development-shaped record and a small plant of another shape) | 24 passed | 0d4e47a |

## Next step

Step 6: the `costing_scope="screening"` engine in `metrics_engine.py` (version `e2-6-screening`), its read plan (stream T, port pressures, component flows of drum outlets and column tops), the additive `evaluator.py` admission of the screening engine's port-pressure reads, `tests/optim/test_screening_engine.py` (cs4-shaped and small plant; golden strict-path outputs unchanged), then the offline replay of the stored run 6 / first E1 reads into this note only.

## For A-S1 (interface, as of steps 1-5)

- The screening scope needs no workbook row: build `cs4_search.xlsx` from the template as it is (question 3 above).
- The cost table: `screening_sizing.build_cost_table(screening_sizing.units_from_d0(d0_record))` reads `handle_table.units`, `structure_operations` and, if present, `tags` of D0's record. The engine factory (`MetricsEngine(..., costing_scope="screening")`) comes with step 6.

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
