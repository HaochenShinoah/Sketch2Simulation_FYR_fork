# Brief A-S1: the reusable search launcher (machine A, cs4)

Written 1 December 2026 for the sprint to Monday 7 December. Read with `SPRINT_PLAN_2026-12-07.md` and `SPRINT_EXECUTION_STATE.md` (both in `C:\work\S2S_handover_2026-11-29`). FORK means `C:\work\Sketch2Simulation_FYR_fork`. Python is always `FORK\.venv\Scripts\python.exe`. Line numbers were checked on branch `sprint/dec7` at cfd9cc3.

## 1. Goal and done

One command, `python -m sketch2sim.optim.run_search`, runs a whole search from a plain base folder, a variables file, a settings workbook and a run folder. It builds E1 (`evaluator.Evaluator`) on a `HysysSession` (or on the stand-in), runs the existing four-phase engine through `monitor.guarded_search`, or a random / Latin-hypercube baseline through the same evaluator at the same budget, and then F1/F2 through `pareto_run`. It writes a paper ledger (seed, arm, index, wall time, objectives, commit, settings hash) and a hypervolume-against-evaluations curve, and it never imports the run-specific evidence modules.

Done means all of these are true and visible:

- [ ] `sketch2sim\optim\run_search.py`, `plain_base.py` and `paper_log.py` exist on branch `sprint/a-s1-launcher`, pushed.
- [ ] `tests\optim\test_plain_base.py` and `tests\optim\test_run_search.py` pass, and the existing suite still passes (`.venv\Scripts\python.exe -m pytest tests\optim -q`).
- [ ] `rg "m2_run3_evidence|m2_run4_evidence|m2_run6_evidence|m2_first_e1|m2_driver|m2_invocation|hysys_probes" sketch2sim\optim\run_search.py sketch2sim\optim\plain_base.py sketch2sim\optim\paper_log.py` finds nothing.
- [ ] Milestone 1: on the stand-in, one test runs the command end to end (base row, engine search, stop rule, `finish_nominal_search`, paper ledger, HV curve) for `--arm engine`, `--arm random` and `--arm lhs`, each with two seeds.
- [ ] Milestone 2: one evaluation on HYSYS from a copy of the run-6 base on machine A, exit 0, the base row converged, protected hashes unchanged.
- [ ] Milestone 3: a five-evaluation smoke search on HYSYS, exit 0 or a recorded stop, feasible share written in the progress note.
- [ ] Milestone 4: the 150-evaluation cs4 engine search as a plain process with a 4 h deadline, then F1/F2; the ledger, front and HV curve are in the run folder.
- [ ] `runs\cs4_base_run6\` (plain base folder) exists on machine A, and its `plain_base.json` passes `plain_base.check_folder`.
- [ ] `docs\optimization\sprint\BASE_FOLDER.md` (section 7.1, verbatim) is pushed; B-S1 and B-S2 bind to it.
- [ ] `docs\optimization\sprint\progress\A-S1.md` is current and pushed.

## 2. Owned files

New files (this stream alone writes them):

- `sketch2sim\optim\run_search.py`: the CLI and the run orchestration.
- `sketch2sim\optim\plain_base.py`: the plain base folder format: `PlainBase` (reader), `check_folder`, `write_plain_base` (the writer B-S1 calls), and `export_from_d1` (cs4 exporter).
- `sketch2sim\optim\paper_log.py`: the paper ledger, the fixed HV reference and the HV curve.
- `tests\optim\test_plain_base.py`, `tests\optim\test_run_search.py`.
- `docs\optimization\sprint\BASE_FOLDER.md` (the format of section 7.1; binding for B-S1 and B-S2 once pushed).
- `docs\optimization\sprint\progress\A-S1.md` (committed).
- Git-ignored, machine A only: `runs\cs4_base_run6\`, `runs\cs4_inputs\` (search workbook, search variables, `hv_frame.json`), every `runs\cs4_s1_*\` run folder, and the marker `logs\notes_A\HYSYS_IN_USE_A-S1.md`.

Existing files RULES.md lets this stream edit: `pareto_run.py`, `nominal_report.py`, `pareto_verification.py`, `pareto_delivery.py`, `engine\hypervolume.py`. The plan needs none of them. If one is needed: additive only, its existing tests green, and a note in the progress note. Any other existing module: write the need into the progress note and stop (section 10).

Must NOT touch:

- `sketch2sim\optim\metrics_engine.py`, `evaluator.py`, `sizing.py`, `screening_sizing.py`, `hv_frame.py`, `settings\*`, `tools\optim\build_settings_template.py` (A-S2 owns them).
- `sketch2sim\optim\engine\loop.py`, `monitor.py`, `recovery.py`, `agents\a4_correction.py` (A-S3 owns them from Thursday).
- `sketch2sim\optim\agents\*` (B-S2), `sketch2sim\optim\spec_loop\` and `runs\new_*` (B-S1).
- `m2_driver.py` and every other existing module not named above: read only.
- The fork's pipeline (everything in `sketch2sim` outside `sketch2sim\optim`), `tools\hysys_probes\*` (frozen), `.venv`, `pyproject.toml`, `FORK\.env` (never read, print or copy).
- `tools\hysys_probes\results\probe11_cs4_oracle.hsc` and `probe16_cs4_oracle.hsc`: never opened, re-saved or deleted.
- `runs\m1_cs4\**` (the run-6 D1 folder and its D0 folder): read and copy only.

## 3. What exists to build on (checked)

The template to copy, without its custody checks, is `m2_driver._run_paid` (`m2_driver.py:1169-1689`). Do NOT import `m2_driver`: it imports `m2_run6_evidence`, `m2_run4_evidence`, `m2_run3_evidence`, `m2_first_e1_attestation` and `m2_first_e1_point` at module level (`m2_driver.py:34-70`). Copy the small pieces you need instead.

- Plan sources. `reconstruct_d1_plan` (`m2_driver.py:601-684`) calls `run6.check_paths` and `run6.plan_sha256` for run 6, so it is off limits. Its core is `specification.plan_d1(manifest, d0_record, design_basis, product=..., registry=..., utilities=..., case_file=..., run3_acceptance, partial_held_stoichiometry, conditioned_cs4)` (`specification.py:2529-2541`). Run 6 used all three flags True and `product=("S15", "Benzene")` (`m2_driver.py:663-674`).
- Source drift, found while writing this brief. The run-6 `d1_record.json` names input hashes that today's files do not have: d0_record 9883de0b... (file today b4938036...), design basis ff043013... (fixture today 2b8d5a87...), registry 127c57bd... (file today 893bfd1a...). Only the completed case matches (1d0309f9...). So `plan_d1` with today's files may refuse or differ. Plan-free fallbacks exist: `specification.gate_inputs(spec, d0, product=...)` (`specification.py:1609-1611`), `specification._lookup_names(spec, d0)` (`specification.py:2931-2965`), `specification.read_d0_record` (`specification.py:1307`) and `spec_manifest.parse_manifest` (`spec_manifest.py:1112`).
- Lookup. `specification_exec.case_lookup(session, plan)` (`specification_exec.py:1704-1739`) uses only `plan.lookup_names`, and through `_navigate` (`specification_exec.py:1654-1692`) `plan.column`. `plan.operation_kinds` is read only when a log is given (`_kind`, 1695-1701). So a small frozen dataclass with `lookup_names` and `column` is enough. Pass no `log`.
- Evaluator. Keyword constructor at `evaluator.py:1624-1651`. It needs `session` (started), `lookup`, `base_case_path`, `search_folder` (must exist), `variables`, `inputs` (`gate.GateInputs`, `gate.py:517-540`), frozen `settings`, `run_id`, `base_case_id`, `manifest_sha256`, `search_settings` and `reporting_settings` with the same members (1727-1731), `bed_areas_m2` and `reference_flows_kgmole_h` keyed by variable id (1688-1696), `raw_reads`, `utilities`, `metrics_engine`, `bed_void_fractions`, `ladder`, `clock`, `sleep`. Leave `first_e1_point` and `first_e1_pin` as None. Ledger name `evaluations.jsonl` (139). Origins: `base`, `screening`, `init`, `backbone`, `densify`, plus check origins (162-166). `Request(x, origin)` (541-561). `Ledger.search_row_count()` counts search origins (1273-1275). Rows carry `g1_events` (1050, 1119).
- Scoped engines. If the engine version is `e2-4-cs4-capex` or `e2-5-cs4-full-study`, the evaluator demands the authenticated cs4 costing plan (`evaluator.py:1797-1821`). The strict cs4 CapEx path also requires `d0.run_name == "m1_cs4"` (`metrics_engine.py:1594`). A run folder named `cs4_full_study` switches to the full-study engine (`metrics_engine.py:80-84`): the launcher refuses that name.
- Energy plan and engine. `metrics_engine.plan_from_manifest(manifest, product, components, molecular_weights, feeds, credited_streams, cs4_d1_plan=None, ...)` (`metrics_engine.py:1788-1897`) reads only `units[*].energy_stream{hysys_name, utility}`, `units[*].energy_streams{condenser, reboiler}`, `units[*].stages.value`, `units[*].beds[*].hysys_name`, compressor `specs.efficiency`, and `streams[*].{hysys_name, molar_flow, composition}`. Every stream with `molar_flow` must be in `feeds` (1873-1883). `MetricsEngine(settings=, plan=, cost_table=sizing.CS4_COST_TABLE)` (`metrics_engine.py:706-714`); `missing_by_objective` (962).
- Science reads. `m2_driver._science_reads` (`m2_driver.py:1000-1024`) is 25 lines: `engine.read_plan()`, `evaluator._check_raw_reads`, plus one `bed_T_out_C` read per bed outlet. Re-implement it in `run_search.py` from the plain base folder's bed list.
- Guard and search. `monitor.error_exit(run_folder)` (`monitor.py:268-294`; exit code 5, kinds 98-107); `monitor.guarded_search(guard, evaluator, search, **kwargs)` calls `search(evaluator.evaluate, lambda: evaluator.ledger.rows, **kwargs)` and always closes the evaluator (`monitor.py:295-317`). The kwargs m2 passes are at `m2_driver.py:1673-1685`. `engine.loop.run_search(evaluate, rows, *, base_case_id, spec, settings, record, search_id, settings_sha256, missing, search_identity, ...)` (`loop.py:1504-1549`). It raises `ObjectiveMissing` on a named gap before any row (`loop.py:1303-1311`) and on a converged row without an objective (`loop.py:231-238`). `SearchSpec.from_variables` (`engine/space.py:216-238`) holds every variable whose `opposed_by` is empty at `initial`. `optimizer_settings(settings)` (`engine/config.py:270`); the seed is `optimizer.seed` (`engine/config.py:142`). `random_proposer` (`loop.py:1562`) is a phase-2 test proposer, not a baseline arm. `engine.rows.converged` (`engine/rows.py:96`).
- Session. `HysysSession(processes, dispatch, *, visible, log, ...)` (`hysys/session.py:183-199`); `start()` runs the start check and raises `StartRefused` if any HYSYS runs (`session.py:417-445`); `restart` (711). The evaluator opens `base_case_path` itself on its first point.
- Settings and run folder. `settings.loader.load_settings` (`loader.py:263`), `freeze_settings` (`loader.py:1069-1100`), `run_c0` (`loader.py:1103-1149`). `RunFolder(runs_root, run_name)` (`run_folder.py:203`), `check_inputs(image)` (307), `begin_invocation` (384-420), `update_invocation` (422-434). `optimizer.seed` is part of the search identity; `run.run_name` and `optimizer.solve_budget` are not (`loader.py:82-94`).
- Front and report. `pareto_run.finish_nominal_search(search_folder, *, run_id, evaluator=None)` (`pareto_run.py:543-681`): the folder must be `runs/<name>/search/<search id>`, the first ledger row must be `base`, and the invocation must hold the search attribution (`_selected_snapshot`, 88-96). Its CLI: `python -m sketch2sim.optim.pareto_run <search_folder> --run-id <id>` (684-700). m2 writes that attribution with `folder.update_invocation(base_case_id=, search_id=, manifest_sha256=, settings_identity_sha256=)` (`m2_driver.py:1520-1526`).
- Hypervolume. `engine/hypervolume.hypervolume(points, reference)` (`hypervolume.py:95`), `engine/reference.measured_feasible(row, required)` (`reference.py:182`), `objective_value(row, id)` (`reference.py:68`).
- Stand-in. `tests\optim\fake_hysys.FakeHysys` (`fake_hysys.py:1242`): `add_case(path)` (1325), `session(**kw)` (1380), `lookup(word, name)` (1464), `clock`, `post_kill`. The complete Evaluator wiring on the fake is `tests\optim\test_recovery.py:931-1183` (`INPUTS`, `AREAS`, `FLOWS`, `SEARCH_SET`, `REPORTING_SET`, `BedStandIn`, `stand_in`, `build`). Copy that pattern; its numbers are the fake's synthetic boxes, not oracle numbers.
- cs4 inputs. Base: `runs\m1_cs4\d1\20261130T202437Z-d2037d\` holds `base.hsc`, `d1_record.json`, `gate_record.json` (status ok), `match_report.json` (`void_fractions`), `spec_manifest.json` (`manifest_sha256` 4d9490d2...). Its D0 folder is `runs\m1_cs4\d0\20261128T223211Z-aa7563\` (`d0_record.json`, `completed.hsc`). Haochen's approved bounds: `runs\cs4_full_study\variables.json` (9 variables plus T101_N, 10 constraints). The image is `FORK\images\cs4.png`.

## 4. Steps, each tested on the stand-in first

Branch first: `git fetch`, `git switch -c sprint/a-s1-launcher origin/sprint/dec7`. Commit and push after every step, together with the progress note.

Step 1. `plain_base.py`: the format of section 7, with `check_folder(path) -> PlainBase`, `write_plain_base(dest, *, base_hsc, gate_inputs, lookup, physical, manifest, d0_record, gate_record, case_name, kind, producer, image, product, notes) -> Path`, and `PlainBase.lookup_plan()` returning the small `lookup_names` / `column` dataclass.
Test: write a folder from the fake's synthetic inputs in `tmp_path`, read it back, and refuse each of these: a changed file hash, a missing key, a gate status other than ok, a search and a reporting set that name different members, a run name `cs4_full_study`. Then copy section 7.1 verbatim into `docs\optimization\sprint\BASE_FOLDER.md` and push it in the same step (B-S1 and B-S2 wait for nothing, but adopt it once it is there).

Step 2. `plain_base.export_from_d1(d1_dir, d0_dir, dest, *, image, product_stream_id, product_component, feeds, credited, design_basis, registry, workbook)`, with a CLI `python -m sketch2sim.optim.plain_base export-d1 ...`. It copies `base.hsc` (after checking its SHA-256 against the hash taken at the start), writes `gate_inputs.json`, `lookup.json` and `physical.json`, and copies `spec_manifest.json`, `d0_record.json` and `gate_record.json`. It tries `specification.plan_d1` with the run-6 flags first. If that refuses, it uses the plan-free functions of section 3 and writes `"plan_source": "fallback"` with the refusal text into `notes`. Search and reporting settings come from the D1 record's recycle and column writes; the search column cap is a named constant `SEARCH_COLUMN_CAP = 1000  # DEFAULT: M1_RUN_PLAN.md:40`. Bed area is pi/4 x D^2 x tubes from the manifest bed `diameter`; void fractions come from `match_report.json`. The reference flow is the manifest's fresh-feed `molar_flow`.
Test: on a synthetic D1-shaped folder in `tmp_path` (fake names, made-up numbers), the export gives the same `GateInputs` as `test_recovery.INPUTS`-style inputs. Then run the export once on machine A to `runs\cs4_base_run6\`. No HYSYS is needed. Record every hash in the progress note.

Step 3. cs4 search inputs in `runs\cs4_inputs\` (git-ignored):
- `cs4_search_variables.json`: from `runs\cs4_full_study\variables.json`. Drop `quench`. Hold `T101_P` (set `opposed_by` to []) because its condenser link needs `cs4_study_controls`, which E1 never applies. That leaves 7 searched writes plus T101_N held. Keep Haochen's bounds. Check that each `initial` equals the run-6 base value (the D1 record's read-backs; for example `Heated Feed` Temperature, the tee split, bed TubeLengthValue x area). If any differs, or lies outside its bounds, stop and ask.
- `cs4_search.xlsx`: a copy of the template through `python -m sketch2sim.optim.settings new`, with `solve_budget` 150, `morris_r` 4, `backbone_evals_per_run` 15, `sobol_factor` as the template gives, and a run name that is not `cs4_full_study`. Make the CapEx rows whatever A-S2's screening scope needs once A-S2 has pushed; until then, keep the template's rows.
Test: `python -m sketch2sim.optim.settings check runs\cs4_inputs\cs4_search.xlsx` exits 0, and `variables.parse_variables`, `check_ready_for_search` and `check_bounds` accept the variables file.

Step 4. `run_search.py`, the core function. `run(*, base: Path, variables: Path, workbook: Path, run_folder: Path, arm: str, seed: int, deadline_min: float, verify_front: bool, make_session=None, make_engine=None, clock=None, sleep=None) -> int`. In order:
1. `check_folder(base)`; refuse a run folder named `cs4_full_study`.
2. C0 with overrides: `load_settings(workbook)`. Set `run.run_name` to the run folder's name and `optimizer.seed` to `--seed`, each with `provenance` `launcher:--run-folder` / `launcher:--seed`, in a deep copy of `loaded.data`, then `dataclasses.replace(loaded, data=...)`. Then `RunFolder(run_folder.parent, run_folder.name)`, `check_inputs(image)`, `begin_invocation`, `freeze_settings`. Write `launcher={arm, seed, overrides, code_commit, code_dirty, launcher_version}` with `update_invocation`.
3. Copy `base.hsc` to `<run folder>\work\<run_id>\base.hsc`, checking the SHA-256 before and after.
4. Energy plan and engine: through `make_engine(settings, energy_plan, plain_base)`. The default calls `MetricsEngine(settings=settings, plan=energy_plan)`, or A-S2's screening engine once it exists (section 7.4). Science reads as in section 3.
5. Search folder `<run folder>\search\<search_id>`, where `search_id` is `evaluator.search_identity(manifest_sha256, variables, settings)`. Copy `variables.json` into it. Record the attribution with `update_invocation`.
6. `with monitor.error_exit(folder) as guard:` start the session (`make_session(copy_path)`, then `session.start()`), and `guard.register(session=session)`. Build the Evaluator (`recovery.Ladder(hysys_gone=lambda: session.app is None, clock=clock)`).
7. Arm `engine`: `monitor.guarded_search(guard, evaluator, timed(run_search), base_case_id=, spec=SearchSpec.from_variables(vars), settings=optimizer_settings(settings), record=SearchRecord(search_dir), search_id=, search_identity=, settings_sha256=, missing=engine.missing_by_objective)`. Arms `random` and `lhs`: `guarded_search(guard, evaluator, baseline_search, ...)`. `baseline_search` evaluates the base row (origin `base`), then draws seeded points over the searched variables' bounds, held variables at `initial`, origin `init`. LHS uses one stratum per evaluation. It stops when `ledger.search_row_count()` reaches `optimizer.solve_budget`.
8. `timed` wraps `evaluate`. Before each call it checks the wall deadline and raises `DeadlineReached`. After each call it appends one paper row (section 6).
9. After the guard: arm `engine`, call `finish_nominal_search(search_dir, run_id=run_id)` (zero solves). With `--verify-front`, build a second Evaluator on the same inputs in a new guard and pass it. Every arm: `paper_log.hv_curve(...)`.
10. Exit codes: 0 done; 2 settings refused; 3 blank rows; 4 run folder; 5 monitor error exit; 6 deadline reached (resumable); 7 plain base folder refused. Print one JSON line: run_id, arm, seed, search_id, stop_rule, rows, exit.
Tests (stand-in, `tmp_path` only): engine arm end to end with a test engine that returns all three objectives (in the test file only, `version` set). Random and LHS reach exactly the budget. Same seed gives the same x sequence; another seed does not. The deadline gives exit 6, and rerunning the same command resumes without paying twice for a row. A gap in `missing_by_objective` gives the engine's `ObjectiveMissing` as exit 5. A FakeHysys with a kill mid-run gives a restart recorded in the paper ledger. The protected-hash check fails if a protected file changes.

Step 5. The CLI and the light gate inside the launcher: `python -m sketch2sim.optim.run_search --base B --variables V --workbook W --run-folder R --arm {engine,random,lhs} --seed N --deadline-min M [--verify-front] [--dry-run] [--protected P ...] [--marker M] [--agents {off,on}] [--live-llm]`. The default protected list is the two oracle `.hsc` files. `--marker` defaults to `FORK\logs\notes_A\HYSYS_IN_USE_A-S1.md`; machine B passes `logs\notes_B\HYSYS_IN_USE_<stream>.md`. `--agents` (default off) and `--live-llm` are accepted from step 5 on and refused with exit 2 if given before step 7 wires them. Before starting HYSYS: refuse if any `HYSYS_IN_USE_*.md` exists in the marker's folder, hash the protected files, write the marker (who, what, deadline, PID once known). After the run, even on error: hash again, compare, remove the marker, and print the comparison. A changed hash is exit 5 plus a STOP line in the progress note. `--dry-run` does steps 1-5 and every check, but starts no HYSYS.
Test: `--dry-run` on the stand-in folder; marker created and removed; a changed protected file is reported.

Step 6. Review: one review agent over the diff (section 9), then milestone 2.

Step 7 (Thu-Fri, after B-S2 pushes its agents and A-S3 pushes the `e4_chooser` keyword in `loop.py`). With `--agents on`: build `AgentContext(log_dir=<run folder>\agents, live=--live-llm)`; call `a1_variables.propose` before the search (the `--variables` file is the skeleton; the written `<run folder>\variables.json` is what the search uses); pass `a2_strategy.make_e4_chooser(ctx)` as `e4_chooser` to `engine.loop.run_search`; call `a3_tradeoff.write_tradeoff` after `finish_nominal_search`. Test on the stand-in with B-S2's fake model only (never a live call in a test). Review agent again before the first agent run on HYSYS.

## 5. HYSYS use (machine A only, light gate each time)

Each run: `git pull` first. Check that no other session holds HYSYS (no `HYSYS_IN_USE_*.md` in `logs\notes_A`, and the start check passes). Work only on the launcher's copy of `runs\cs4_base_run6\base.hsc`. The protected hashes are checked before and after. Today they are probe11 e53fc107678c3ff8... and probe16 9d5ee289261abe28...; compare them with the full values in RULES.md section 5. Write the marker. Set the deadline. Long runs start as a plain detached process, `Start-Process -NoNewWindow` with stdout and stderr redirected into the run folder, not inside the Claude session.

| Run | Command (key flags) | Expected | Deadline |
|---|---|---|---|
| M2 one evaluation | `--arm engine --seed 1`, workbook copy with `solve_budget` 1, run folder `runs\cs4_s1_e1` | about 46 s including HYSYS start (M1_RUN_PLAN.md:1142) | 15 min |
| M3 smoke | `solve_budget` 5, `runs\cs4_s1_smoke` | 5-10 min | 20 min |
| M4 full search | `solve_budget` 150, `runs\cs4_s1_engine_seed1` | 1-2.5 h, plus F1 | 4 h |
| Paper arms (Thu-Sat, nights) | engine seeds 2 and 3; `random` and `lhs` seed 1 (more seeds if time allows), same workbook | 1-2.5 h each | 4 h each |

Milestones 2 and 3 need A-S2's screening CapEx: without it, the engine stops on null CapEx (`loop.py:1303-1311`). If A-S2 is not ready, run milestone 2 anyway with `--arm random` and a budget of 1. That shows the session, copy, lookup, write, solve and read path; record the CapEx gap as expected. The seed and arm matrix is booked before Test 2 when machine time is short (SPRINT_EXECUTION_STATE.md, correction 2). If a failed column point costs 79 s at cap 10,000 (M1_RUN_PLAN.md:40), keep the search cap at 1000. The base sits on the 655 C bed limits (stage-2 infeasible base row), so write the feasible share after the smoke run before you start milestone 4.

## 6. What to log for the paper

`paper_log.py` writes `<search folder>\paper_ledger.jsonl`, one line per E1 row, joined on `eval_id`. Fields:

- `seed`, `arm`, `eval_index` (1-based, search rows only), `eval_id`, `origin`, `wall_s` (around each `evaluate`), `t_since_start_s`;
- `converged` (`engine.rows.converged`), `feasible` (`reference.measured_feasible` with the spec's required slacks), `failure_class` (`gate.failure_label` or null), `restarts` (restart events in the row's `g1_events`);
- `x` (all variables), `capex_MUSD`, `opex_MUSD_y`, `co2e_kg_t`, plus energy and product purity when the row has them, and `capex_basis` and its flags if A-S2 writes them;
- `code_commit` and `code_dirty` (git, at launch), `settings_sha256`, `settings_identity_sha256`, `variables_sha256`, `base_sha256`, `plain_base_sha256`, `launcher_version`.

The HV frame is fixed before any HYSYS search. One definition only: A-S2's `hv_frame.py` (`fixed_frame`, `normalise`, `hypervolume_curve`, `write_frame`; rule z = (f - f_base) / |f_base|, reference z = +margin, margin 0.5 proposed). `paper_log.py` calls it; it never defines its own rule. Write `runs\cs4_inputs\hv_frame.json` with `hv_frame.write_frame` after milestone 2, from that base row; every arm and seed uses that same file, and its SHA-256 goes into `paper_summary.json`. Until A-S2 pushes `hv_frame.py`, tests use a stub with the same signatures in `tests\optim\test_run_search.py`. Haochen confirms the rule and the margin before milestone 4 (section 10). After every run, `hv_curve.csv` holds `eval_index, hv_feasible_normalised, n_feasible`. The run summary `paper_summary.json` holds the arm, seed, budget, rows, checks, stop rule, wall time, restarts, feasible share, final HV, front size and exit code.

## 7. Interface to the other streams (exact)

### 7.1 The plain base folder (B-S1 writes the same format through `write_plain_base`)

One folder, never edited after writing. Files:

- `base.hsc`: the gated, saved base case.
- `plain_base.json`, the index:
  - `format`: `"s2s-plain-base-1"`
  - `case_name`: str. `kind`: `"development"` or `"test"`.
  - `producer`: `{"stage": "d1" | "spec_loop", "run_id": str, "code_commit": str}`
  - `image`: `{"path": str, "sha256": str}`; the path is relative to FORK for development cases and absolute for a test case (test files stay where they are, FREEZE.md rule 1)
  - `base`: `{"file": "base.hsc", "sha256": str, "size": int}`
  - `manifest_sha256`: str. For D1 bases, the manifest's own field. For spec-loop bases, the SHA-256 of the canonical JSON of `spec_manifest.json` without that key.
  - `gate_status`: `"ok"` (anything else is refused).
  - `product`: `{"stream_id": str, "stream": HYSYS name, "component": str}`
  - `files`: `{"gate_inputs": "gate_inputs.json", "lookup": "lookup.json", "physical": "physical.json", "manifest": "spec_manifest.json", "d0_record": "d0_record.json", "gate_record": "gate_record.json"}`
  - `sha256`: `{file name: SHA-256}` for each of those six files, and for `base_reads.json` when present.
  - `optional`: `{"base_reads": "base_reads.json"}` or `{}`.
  - `notes`: list of str (for example the plan source, and DEFAULT values used).
- `gate_inputs.json`: `gate.GateInputs.model_dump(mode="json")`. Keys: `columns`, `recycles`, `feeds`, `products`, `energy_streams`, `product`, `pin`, `component_order`, `molecular_weights`, `extra_reads`.
- `lookup.json`: `{"names": {"stream": [...], "energy_stream": [...], "column_energy_stream": [...], "column_flowsheet": [...], "recycle": [...], "operation": [...]}, "column": HYSYS column name or null}`. One column at most in this sprint.
- `physical.json`:
  - `search_settings` and `reporting_settings`: lists of `[kind, name, member, value]`, with the same `(kind, name, member)` set in both;
  - `beds`: `[{"hysys_name", "outlet", "area_m2", "void_fraction"}]`, which may be empty;
  - `reference_flows_kgmole_h`: `{variable id: value}`, which may be empty (only for `ratio_flow` variables);
  - `feed_materials`: `{manifest stream id: material id}` (all streams with `molar_flow`);
  - `credited_stream_ids`: list or null;
  - `sources`: `{key: text}`, where each value came from; values that are handbook constants start with `DEFAULT:`.
- `spec_manifest.json`: at least the keys `plan_from_manifest` reads (section 3) plus `manifest_sha256`.
- `d0_record.json`: D0's record (A-S2's class cost table reads it).
- `gate_record.json`: the stage-1 gate record with `status` ok.
- `base_reads.json` (optional): `{"<object>|<name>|<member>|<unit>": value}`, values read from the gated base by the producer (A1 uses them offline). No other file belongs in the folder; producer-side records (proposals, rounds, inputs) stay in the producer's run folder.

The launcher maps bed areas and void fractions to the variable ids whose `hysys_handle.name` is the bed. It never takes case numbers from code.

### 7.2 Function signatures others call

- `plain_base.write_plain_base(dest: Path, *, base_hsc: Path, gate_inputs: gate.GateInputs, lookup: Mapping, physical: Mapping, manifest: Mapping, d0_record: Mapping, gate_record: Mapping, case_name: str, kind: str, producer: Mapping, image: Path, product: Mapping, notes: Sequence[str] = ()) -> Path` (B-S1).
- `plain_base.check_folder(path: Path) -> PlainBase` (B-S1 calls it before handing a base over).
- `run_search.run(...) -> int` (section 4, step 4; step 7 adds keywords `agents: bool = False, live_llm: bool = False`, and step 5 adds `marker: Path`). A-S3 adds its phase hook and the `e4_chooser` keyword in `loop.py`, not here. B-S1 runs the CLI on machine B with `--run-folder runs\new_<case>_search_<n>` and `--marker logs\notes_B\HYSYS_IN_USE_B-S1.md`.

### 7.3 Run-folder outputs others read

`runs\<name>\run_manifest.json` (C0), `settings_resolved.json`, `search\<id>\evaluations.jsonl`, `search.json`, `variables.json`, `paper_ledger.jsonl`, `hv_curve.csv`, `paper_summary.json`, and F1/F2's front and `report.md`. Codex's figure scripts and A3 read only these.

### 7.4 With A-S2 (metrics)

The launcher has one seam, `make_engine(settings, energy_plan, plain_base) -> engine`. The engine must be callable, declare `version` and `configuration_sha256`, give `read_plan()` and `missing_by_objective`, and must not be the scoped cs4 versions (`evaluator.py:1797-1821`). A-S2 names the screening factory and the workbook rows in its own progress note. A-S1 then wires it in `_default_engine` and reruns the stand-in test. If the factory needs a change in `evaluator.py`, A-S2 makes it (sole owner, additive only); a change that is not additive: both streams stop and ask.

## 8. Progress note and resume

Progress note: `docs\optimization\sprint\progress\A-S1.md`. Commit and push it after every step. It holds: the step done, the test count, the commit, the hashes (base, protected files, inputs), runs (run folder, run_id, exit, rows, wall time, feasible share), open problems, and the next step.

Resume prompt (paste into a new account on machine A):

```
You are build session A-S1 (search launcher) on machine A, FORK C:\work\Sketch2Simulation_FYR_fork.
git fetch; git switch sprint/a-s1-launcher; git pull --ff-only. Read docs\optimization\sprint\RULES.md, briefs\BRIEF_A-S1_launcher.md and progress\A-S1.md in full.
Continue from "Next step" in the progress note. Follow the brief's rules: no .env, protected .hsc never opened, frozen probes, no installs, no edits outside owned files.
HYSYS only under the light gate (start check, copy of base, deadline, protected hashes before/after, marker in logs\notes_A).
After each step: tests green, update the progress note, commit, push this branch only. Never merge, rebase, reset or force-push.
Opus, maximum effort. Stop and ask Haochen on any item of the brief's section 10.
```

(The orchestrator copies this brief to `docs\optimization\sprint\briefs\BRIEF_A-S1_launcher.md`; until it is there, read it from the scratch path the orchestrator gives.)

## 9. Review

One review agent for everything that touches HYSYS (steps 4-5 and every later fix), before milestone 2 and again before milestone 4. It reads the diff, this brief, and `m2_driver._run_paid` for missed guards. The stream's own tests (`test_plain_base.py`, `test_run_search.py`) and the existing `tests\optim` suite are green before each push. Fix the review findings once, record them in the progress note, and move on.

## 10. Stop and ask Haochen

- `plan_d1` refuses with today's sources, and the plan-free export gives `GateInputs` or lookup names that differ from the D1 record's objects.
- A run-6 base value of a searched variable is outside Haochen's approved bounds, or a bound has to change.
- The HV reference rule (base-row normalisation, 1.1 x base) before milestone 4.
- Any change needed in an existing module outside the five RULES.md lets this stream edit (`evaluator.py`, `loop.py`, `monitor.py`, the settings loader: ask the owner through the progress note first), or a new ledger origin for baseline rows.
- A protected file's hash changes, HYSYS will not start, or the start check finds a HYSYS the session did not start.
- The smoke run's feasible share is 0 of 5, or milestone 4 would not finish before Thursday's checkpoint.
