# Brief A-S2: screening CapEx (machine A)

Written 1 Dec 2026 for a build session (Opus, maximum effort). Follow it literally. Where it says "check", read the code first; line numbers are from commit cfd9cc3 on `sprint/dec7`.

Plan: `C:\work\S2S_handover_2026-11-29\SPRINT_PLAN_2026-12-07.md`. Corrections: `SPRINT_EXECUTION_STATE.md` in the same folder. Read both before step 1.

## 1 Goal

Give every converged row a CapEx, so the engine can search on three objectives. Do it with a new, clearly labelled "screening" costing scope that prices every unit by equipment class from readings E1 already takes, with no cs4 tags in the new code, so it also prices a new simple flowsheet. Keep the strict cs4 costing untouched and report it beside the screening value where it computes; also fix, with A-S1, the objective normalisation and the hypervolume reference point used for the paper.

Done means all of these are true:

- [ ] `sketch2sim/optim/screening_sizing.py` exists and contains no cs4 tag (no "V-101", "T-101", "C-101", "R-101", "E-10", "P-101", "H-101", "HDA", "Benzene", "Toluene"). A test greps the file for these and fails on a hit.
- [ ] Every constant it uses is in one table, marked `DEFAULT`, with a handbook source (book, edition, table or equation, page).
- [ ] `MetricsEngine` accepts `costing_scope="screening"`, reports version `e2-6-screening`, and on the stand-in gives a non-null `metrics.capex_MUSD` for a cs4-shaped plant and for a small non-cs4 plant (feed, pump, heater, flash drum, compressor, cooler, one column).
- [ ] Each screening row carries `e2_breakdown.capex_basis = "screening_estimate"`, the screening breakdown by unit, the per-item flags (including every size priced at a curve edge), and the strict value beside it (`capex_strict_MUSD`, null with its missing reasons where it does not compute).
- [ ] The strict paths (scope None, "cs4", "cs4_full_study") give byte-identical outputs to before. All existing tests in `tests/optim/test_sizing.py`, `test_metrics.py`, `test_metrics_engine.py`, `test_capex_*.py`, `test_settings_*.py` pass unchanged.
- [ ] Hand check written: `docs/optimization/sprint/A-S2_hand_check.md`, two cs4 unit classes priced by hand from Turton and by the code on the same stand-in readings, agreeing within 0.5 %.
- [ ] `sketch2sim/optim/hv_frame.py` gives the fixed paper frame; A-S1 has confirmed the interface in its progress note.
- [ ] One E1 on HYSYS (machine A, copy of the run 6 base, light gate) returned a non-null screening CapEx at the base point, recorded in the progress note.
- [ ] Branch `sprint/a-s2-screening-capex` pushed; progress note current.

## 2 Owned files

New files (A-S2 alone):

- `sketch2sim/optim/screening_sizing.py`
- `sketch2sim/optim/hv_frame.py`
- `tests/optim/test_screening_sizing.py`
- `tests/optim/test_screening_engine.py`
- `tests/optim/test_hv_frame.py`
- `docs/optimization/sprint/A-S2_hand_check.md`
- `docs/optimization/sprint/progress/A-S2.md`
- only if step 8 needs it and Haochen says yes in chat (RULES.md section 10 cuts one-off host scripts): `tools/hysys_probes/screening_e1_cs4.py` (frozen once it has run)
- git-ignored, machine A only: `runs/cs4_screening_*` run folders and the marker `logs/notes_A/HYSYS_IN_USE_A-S2.md`

Existing files A-S2 alone may edit during the sprint (RULES.md section 4):

- `sketch2sim/optim/metrics_engine.py` (sole owner; additive changes only; the strict branches keep their behaviour)
- `tools/optim/build_settings_template.py` (screening rows only; existing rows unchanged)
- `sketch2sim/optim/settings/catalogue.py` and `sketch2sim/optim/settings/capex_inputs.py` (only to accept the new screening rows and keys; cs4 rules unchanged)
- `sketch2sim/optim/evaluator.py` (sole owner in the sprint; additive only). Change it only if E1's raw read plan cannot carry a read group the screening scope needs, or another stream asks for a ledger field through its progress note. Note each change in the progress note, with the full related tests green.

Must NOT touch:

- `sketch2sim/optim/sizing.py`, `capex_costing.py`, `metrics.py`, `opex.py`, `energy_co2e.py` (the strict path; A-S2 owns them in RULES.md but keeps them unchanged; call their public and private kernels, do not edit them)
- `sketch2sim/optim/engine/*` (including `loop.py`, `config.py`, `reference.py`, `hypervolume.py`), `monitor.py` (A-S3), `run_search.py`, `plain_base.py`, `paper_log.py` (A-S1), `sketch2sim/optim/agents/*` (B-S2), `sketch2sim/optim/spec_loop/` (B-S1)
- the fork's pipeline (everything in `sketch2sim` outside `sketch2sim\optim`)
- any script in `tools\hysys_probes` that has already run; `tools\hysys_probes\results\probe11_cs4_oracle.hsc` and `probe16_cs4_oracle.hsc` (never opened in place, re-saved or deleted)
- `.venv`, `pyproject.toml` (no installs), `FORK\.env` (never read, print or copy)
- `runs/new_*`, `logs/notes_B`, the test set `C:\work\test sets\final`, anything of a frozen test case

## 3 What exists to build on (checked)

Objectives and the blocker:

- `engine/config.py:85` fixes the objectives `("capex_MUSD", "opex_MUSD_y", "co2e_kg_t")`; `require_process_objectives` at 89-94.
- `engine/loop.py:231-238` raises `ObjectiveMissing` on a converged row with a null objective; `loop.py:1300-1311` refuses at start when `missing` names a gap.

Kernels you can call (in `sizing.py`):

- `lmtd` 207, `terminal_differences` 222 (blank return = condensing utility), `exchanger_area_m2` 247 (A = |Q|/(U F dTlm), Q in kW, U in W/m2 K), `cylinder_from_volume` 260, `compressor_fluid_power_kW` 268.
- `CostSpec` 117-125, `SizedItem` 283-297, `SIZE_KINDS` 303-312 (kW, m2, m3 size units).
- `size_items` 737-966: the unscoped path (scope None) costs classes, but leaves vessels unsized (`FLAG_VESSEL_WAITS`, 900) and columns without diameter (`FLAG_DIAMETER_NOT_PINNED`, 906). Do not route screening through it; write your own sizing.
- `capex_or_missing` 1162-1216 and `class_gaps` 969-985: the unscoped pricing refuses blank B1/B2/F_M.
- `_purchase_at_size` 1023-1050 refuses a size outside [s_min, s_max]. The screening scope must not use it.

In `metrics.py`:

- `correlation_row` 574 (exact class match), `purchased_cost` 675 (Eq. A.1, indexed by CEPCI; out-of-range sizes are computed and flagged, 645-650), `FLAG_SIZE_BELOW_S_MIN` / `FLAG_SIZE_ABOVE_S_MAX` 144-145.
- `_item` 753-810 refuses classes outside `EQ_A4_CLASS_PREFIXES` (119-124: exchangers, pressure vessels, pumps, towers) and any non-blank C1-C3 (765-769). So compressors, motors, fired heaters and trays need the F_BM forms below.
- `column_size` 919-957: real trays = ceil(N / efficiency), height = spacing x trays + allowances.
- `_fp_eq_a3` 318, `_cp0` 311, `_bare_module_factor` 338.

In `capex_costing.py`:

- `module_factors` 839-871: Eq. A.4 `(B1 + B2 F_M F_P, B1 + B2)`, `direct_module` (F_BM, F_BM0), `fired_heater` (F_BM x F_P), `sieve_trays` (count x quantity factor F_q). Reuse its arithmetic through a call; do not edit it.
- `pressure_factors` 652 needs the cs4 assignment shape and side evidence; screening uses its own simpler governing-pressure rule (step 4).

In `metrics_engine.py`:

- `VERSION` 72, `SCOPED_VERSION` 76, `FULL_STUDY_VERSION` 77.
- `READ_MEMBERS` 101-110 (duties_kW, power_kW, stream_T_C, component_flows_kgmole_h, all verified); `COSTING_READ_MEMBERS` 121-125 (stream pressure kPa, stream T, top-stage T); `PHASE_READS` 142-170 (liquid and vapour molar flow, vapour molar density; no liquid density is qualified).
- `EnginePlan` 325-339 (units, columns as `(n_stages, has_cond_or_reb)`, compressor_efficiency, molecular_weights).
- `MetricsEngine.__init__` 706-870: the cost table must cover `plan.units` (820-822); the cs4 binding check refuses any unit set other than `CS4_COST_TABLE` (829-836); `self._scope` 824 and 840.
- the evaluation body 1397-1483: `size_items`, then `capex_or_missing`, then the flags and `out_metrics`.
- `_costing_binding` 1578 and the D0 lookup `d0.operation_of(uid)` 1608 (defined at `specification.py:1234`, returns (HYSYS name, TypeName)); the D0 record's `structure_operations[name]` has `type` and `ports` (used at 1609-1621).

Settings:

- `tools/optim/build_settings_template.py`: `SIZING` 316-390 already has `tray_spacing_m` 0.6, allowances, `flooding_fraction` 0.8, tray efficiencies, `vessel_L_over_D` 3, `holdup_min_reflux` 5, `holdup_min_feed` 10. `U_BY_SERVICE` 912-940 has four services from Sinnott Table 12.1. `CORRELATIONS` 949-974 (Turton Table A.1, K1-K3, s_min, s_max, CEPCI 397). The cs4 factor rows `_cs4_capex_items` 981-1160 (B1, B2, F_M, F_BM by class, from Turton 4th ed. Tables A.4 to A.6 and Fig. A.18).
- `settings/capex_inputs.py:22-56` ties classes to cs4 items (`CS4_CLASSES`); `SIZING_BASIS` 67-81 already holds a `("generic", "gas_gas", ...)` row, so a non-cs4 scope exists in the sizing table.
- `settings/catalogue.py:436-520`: the closed list of `sizing` keys; a new key must be added here or C0 refuses it.

Paper frame:

- `engine/reference.py:1-20, 55-65, 102-130`: the engine's own reference point (worst + 10 % of range, per search and per seed) and ideal-nadir frame. Both depend on the rows of each search, so they are not comparable across arms or seeds. Leave them as they are for the engine; the paper needs a fixed frame (step 7).
- `engine/hypervolume.py:95` `hypervolume(points, reference)` for minimised points.

Stand-in: `tests/optim/fake_hysys.py` (no physics; numbers are fixtures). Existing engine tests (`tests/optim/test_metrics_engine.py`) show how a plan and raw reads are built without HYSYS.

## 4 Steps (each with its stand-in test before any HYSYS use)

Use `C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe -m pytest ...`. After each step: tests green, commit, push the branch, update the progress note.

Step 0. Branch. `git fetch`, `git switch -c sprint/a-s2-screening-capex origin/sprint/dec7` (or switch to it if it exists, then `git pull`). Run the current suite for the files in section 2 and record the count.

Step 1. Hand check (first milestone). Pick two classes: one heat exchanger (area from duty, U by service, LMTD) and one pump (shaft power). Invent round stand-in readings (for example duty 1000 kW, process 150 to 60 C, cooling water 30 to 40 C; pump 10 kW). Never use run 6 or probe-16 numbers. In `A-S2_hand_check.md`, compute by hand: LMTD, area, Cp0 = 10^(K1 + K2 log S + K3 (log S)^2) from the workbook's Turton Table A.1 row, CEPCI ratio, F_P by Eq. A.3 (or 1 at ambient), F_BM = B1 + B2 F_M F_P, then x the contingency factor. Write each number with its table and page. The code test (`test_screening_sizing.py::test_hand_check_*`) asserts the same numbers within 0.5 %. Stop and ask if a workbook row disagrees with the book.

Step 2. Constants table and class rows. In `screening_sizing.py` write `SCREENING_DEFAULTS`: each entry `(value, unit, "DEFAULT", source)`. At least: U by service for the services a simple plant needs (add liquid-cooling water, steam-liquid heating, kettle reboiler, condenser if missing; Sinnott Table 12.1 ranges, value at the middle), F = 1 for utility exchangers, minimum approach 10 K, holdup minutes (reuse the workbook's 5 and 10), fill fraction 0.5, L/D 3, Souders-Brown K for drums and for tray columns (Turton or Sinnott, cite the figure), flooding fraction (workbook 0.8), liquid density for hydrocarbons (flagged; no liquid density read is qualified), molar latent heat for the column fallback, drive efficiency. Prefer the workbook where it already has a row; then a value in code must not duplicate it. In `build_settings_template.py` add class factor rows under scope `screening` (one per class, not per tag) for: fixed-tube or floating-head exchanger, kettle reboiler, centrifugal pump, vertical and horizontal vessel, tray tower, sieve trays, centrifugal compressor (direct module), drive motor, fired heater. Copy B1/B2/F_M/F_BM from the existing cs4 rows where the class matches (carbon steel); a class with no checked row gets a row with its source, marked DEFAULT. Extend `catalogue.py` / `capex_inputs.py` only as far as C0 needs to accept them. Test: `test_settings_template.py` and `test_capex_settings.py` green; a new test loads the template through C0 and finds every screening class.

Step 3. Cost table by class. `build_cost_table(units: Mapping[str, ScreenUnit]) -> dict[str, tuple[CostSpec, ...] | str]` maps the HYSYS TypeName to items: heater/cooler -> exchanger by area; fired heater -> fired duty; pump -> shaft power; compressor -> fluid power plus a drive; flash/separator -> vessel by volume; column -> shell (tower volume), sieve trays (tray area), condenser and reboiler (area); PFR or CSTR -> vertical vessel by volume, flagged "catalyst not costed"; mixer, tee, valve, recycle and other logical operations -> `NO_COST_ITEM` with a reason. An unknown TypeName raises a named error (never a silent zero). `units_from_d0(d0_record: Mapping) -> dict[str, ScreenUnit]` reads `structure_operations` (type, ports) and the column read-back. Test: a cs4-shaped stand-in record and a non-cs4 stand-in record (made-up names) both map fully.

Step 4. Screening sizing kernels, pure floats:

- exchanger: area from |duty|, U by service, F = 1, LMTD from process inlet/outlet T and the utility row's supply/return. A terminal difference <= 0 is a flagged sizing failure, not a zero.
- pump: shaft power = |power read|. Compressor: fluid power = power x efficiency (DEFAULT 0.75 when the plan has none, flagged). Drive: shaft power.
- vessel: liquid volume rate = sum(component molar flow x MW) / DEFAULT liquid density; V = rate x holdup / fill fraction; D, L from L/D 3; vapour check: D >= sqrt(4 Qv / (pi u_max)), u_max = K sqrt((rho_L - rho_V)/rho_V), rho_V from the vapour molar density read when qualified, else ideal gas from P, T, MW (flagged). Take the larger diameter.
- column: V = D (R + 1) when reflux ratio and distillate rate are read; else V = |condenser duty| / DEFAULT molar latent heat (flagged). Diameter from Souders-Brown at the flooding fraction; height from `metrics.column_size`; tray area pi D^2 / 4; tray count from `column_size`.
- governing pressure: the highest port pressure of the unit (kPa abs to barg); Eq. A.3 for exchangers and pumps with the class's C1-C3; Eq. A.2 for vessels and towers with the computed D. Write the rule into the flags.
Test each kernel with hand values; negative or missing inputs give a flagged gap, never an exception that kills the row.

Step 5. Screening pricing. `price_screening(settings, items) -> ScreeningCapex`. Cp0 by `metrics.purchased_cost`. A size below s_min is priced at s_min; above s_max at s_max; both flagged `priced_at_curve_edge_below` / `priced_at_curve_edge_above` with the true size kept in the breakdown. Factors through `capex_costing.module_factors` arithmetic (Eq. A.4, direct module, fired heater, sieve trays). Total module = contingency factor x sum of bare-module costs. Any item still without a size makes the screening CapEx null with reasons (no partial sum). Test: in range, below, above, a missing size, a non-Eq.-A.4 class.

Step 6. Engine scope. In `metrics_engine.py` add `SCREENING_VERSION = "e2-6-screening"` and a keyword `costing_scope: str | None = None` on `MetricsEngine`. With "screening": skip the cs4 unit-set refusal (829-836) for the screening table only; size and price with `screening_sizing`; put the screening value in `metrics.capex_MUSD`; also run the strict path when its inputs exist and write `e2_breakdown.capex_strict_MUSD` (or null plus `capex_strict_missing`). Add `capex_basis`, `capex_screening_by_unit_MUSD`, `screening_flags`, `screening_defaults_sha256` (hash of `SCREENING_DEFAULTS`) to `e2_breakdown`; include the screening table and defaults in the configuration hash (863-870). Add a flag on `capex_MUSD`: "study estimate (screening, by equipment class)". Check that E1's row validation accepts the new breakdown keys (`evaluator.py` around 1801-1821 and the schema check); if it refuses, see section 2. Default scope None keeps every existing output identical. Tests: `test_screening_engine.py` on a cs4-shaped plan and on the small non-cs4 plan, plus a golden comparison that strict-scope outputs did not change. Then replay offline: read the stored raw reads of the run 6 base / first E1 from the git-ignored run folders (read-only), compute the screening CapEx, and write the result only into the progress note (never into code, tests or fixtures).

Step 7. Paper frame, agreed with A-S1. `hv_frame.py`:
- `fixed_frame(base_metrics: Mapping[str, float], *, margin: float = 0.5) -> dict` returns `{"objectives": ["capex_MUSD","opex_MUSD_y","co2e_kg_t"], "base": {...}, "scale": {c: abs(base_c)}, "reference": {c: margin}, "margin": margin, "rule": "z = (f - f_base) / |f_base|; reference z = +margin"}`. Refuse a zero or non-finite base value (stop and ask).
- `normalise(row_metrics, frame) -> tuple[float, float, float]`.
- `hypervolume_curve(rows, frame) -> list[tuple[int, float]]` (evaluation index, hypervolume of the feasible converged rows so far, via `engine.hypervolume.hypervolume`).
- `write_frame(path, frame)` writes `hv_frame.json` with its SHA-256.
The frame is computed once per case from the base row's screening metrics, before any search arm or seed, and the same file is used for every arm and seed. The engine's internal frame is not changed. Tests on made-up numbers (including a negative OpEx).

Step 8. HYSYS confirmation (section 5).

## 5 HYSYS use

- One run only: one E1 at the cs4 base with `costing_scope="screening"`, plus the extra reads if qualified (stream pressure on all costed ports; column reflux ratio and distillate rate; liquid and vapour phase reads). Check each member in `hysys_com_facts.json` first; an unverified member is a read probe question, not a guess.
- Machine A only. Preferred route: A-S1's `run_search.py` with the base point only (budget 1), once A-S1 has it green on FakeHysys. Fallback: a new driver `tools/hysys_probes/screening_e1_cs4.py`, reviewed by one review agent before it runs, frozen after.
- Light gate, all of it (RULES.md section 5): the session's start check passes; work on a copy of `FORK\runs\m1_cs4\d1\20261130T202437Z-d2037d\base.hsc` (or of A-S1's `runs\cs4_base_run6\base.hsc`) inside a new run folder `runs/cs4_screening_e1_<UTC>`; SHA-256 of both protected .hsc before and after (must match the values in RULES.md section 5); the marker `logs/notes_A/HYSYS_IN_USE_A-S2.md` written before and removed after; only one HYSYS process on the machine (no other `HYSYS_IN_USE_*.md` in `logs/notes_A`). Through the launcher: `--run-folder runs\cs4_screening_e1_<UTC> --marker logs\notes_A\HYSYS_IN_USE_A-S2.md`.
- Expected duration: about 1 to 3 minutes (one evaluation took 45.8 s including the start). Deadline: 20 minutes wall time. On timeout or a crash: stop, record, do not retry more than once.
- When: Wednesday 2 Dec after lunch (plan day 2).

## 6 What to log for the paper

- In every ledger row (through E2): `capex_basis`, screening CapEx and its breakdown by unit, the strict CapEx or its missing reasons, every item flag (edge-priced items with their true size and the curve range), `screening_defaults_sha256`, engine version.
- In the progress note and the run folder: the hand-check table (two classes, hand vs code, percent difference); the count of edge-priced items at the base; the share of CapEx from edge-priced items; the screening vs strict comparison where strict computes.
- The constants table as a paper appendix: name, value, unit, DEFAULT, source.
- `hv_frame.json` per case with its hash, and the margin used.
- The accuracy label: "study estimate"; check the class and range in Turton Table 7.1 before writing a number.

## 7 Interface to other streams

- A-S1 (launcher): A-S1 defines the "plain base folder" (A-S1 brief section 7.1, pushed as `docs/optimization/sprint/BASE_FOLDER.md`). A-S2 reads from it, read-only: `plain_base.json`, `d0_record.json` (`structure_operations`: type and ports per operation), `spec_manifest.json` (`units[*].stages.value`, `energy_streams{condenser, reboiler}`, compressor `specs.efficiency`), `gate_record.json`. There is no `d1_record.json` in the folder; `units_from_d0` and the column data must come from these files only. A-S1 builds the engine with `MetricsEngine(settings=..., plan=..., cost_table=screening_sizing.build_cost_table(screening_sizing.units_from_d0(d0_record)), costing_scope="screening")`, and calls `hv_frame.fixed_frame(base_row["metrics"])` once after the base row, then `hv_frame.hypervolume_curve` when writing the front. A-S1 records the frame hash in the ledger header.
- B-S1 (spec loop, new cases): writes the same plain base folder; its `d0_record.json` holds each unit's TypeName and ports, and its `spec_manifest.json` each column's stage count and condenser/reboiler energy streams.
- Paper frame: `hv_frame.py` is the only definition of the normalisation and reference; A-S1's `paper_log.py` calls it. The margin 0.5 is proposed; Haochen confirms it before A-S1's milestone 4. A-S2 also gives `screening_sizing.utility_for_duty(settings, process_in_C: float, process_out_C: float, *, heating: bool) -> str`: the cheapest utility row of the workbook whose supply temperature clears the process end by the DEFAULT 10 K approach; refrigeration is refused with a named error.
- B-S2 (agents): A3 may cite only numbers from the F2 tables; the screening flags and `capex_basis` are in those rows.
- Workbook: A-S2 owns the template code; A-S1 builds its cs4 search workbook from the template after step 2 is pushed. Tell A-S1 in both progress notes when step 2 lands.

## 8 Progress note and resume

Note: `docs/optimization/sprint/progress/A-S2.md`, committed and pushed after every step. Content: last finished step, test count, commit, open questions, next action, HYSYS runs with run folder and gate hashes.

Resume prompt (paste into a new account on machine A):

```
You continue work stream A-S2 (screening CapEx) on machine A, repo C:\work\Sketch2Simulation_FYR_fork.
git fetch; switch to branch sprint/a-s2-screening-capex and pull. Never merge, rebase, reset or force-push.
Read docs/optimization/sprint/RULES.md, briefs/BRIEF_A-S2_screening_capex.md and progress/A-S2.md in full.
Continue at the "next action" in the progress note; tests on the stand-in first; commit, push and update the note after each step.
Never read .env; never open probe11/probe16 .hsc in place; HYSYS only under the light gate in the brief.
Stop and ask Haochen on any point in the brief's section 10.
```

## 9 Review

- Before each push: its own tests and the related existing tests green (list in section 1).
- One review agent for anything that touches HYSYS: the step-8 driver (or the launcher call) and the `metrics_engine.py` change, before the HYSYS run. The reviewer checks: no cs4 tags or oracle numbers in new code, tests or fixtures; strict path unchanged; light gate complete; every constant DEFAULT with a source. Fix once and move on.

## 10 Stop and ask Haochen

- A workbook Turton row disagrees with the book in the hand check.
- The screening value at the cs4 base is null, or more than half of it comes from edge-priced items.
- The strict and screening values differ by more than a factor of 2 where strict computes.
- A needed read member is not verified in the registry, or the HYSYS run fails twice.
- The fixed frame cannot be built (a base objective is zero or missing), or A-S1 disagrees with the frame rule or the margin 0.5.
- Any change would touch a file in the "must not touch" list.
