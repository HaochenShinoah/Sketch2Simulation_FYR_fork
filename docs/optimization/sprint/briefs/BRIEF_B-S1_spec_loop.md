# Brief B-S1: the spec loop (machine B, new flowsheets)

Written 1 December 2026, evening, for the sprint to Monday 7 December. Read with `docs/optimization/sprint/PLAN.md` and `briefs/AMENDMENTS.md`. FORK means `C:\work\Sketch2Simulation_FYR_fork`. Line numbers were checked on commit cfd9cc3 (branch `sprint/dec7`).

## Rules that bind this stream

- No pre-fed HYSYS file or calculated data for a test case. Test cases are frozen by hash and never tuned on.
- cs4 is the oracle (development) case. Nothing of a test case or of the oracle's numbers goes into code, prompts or fixtures. The oracle record is read only by the comparison script, after a run.
- Handbook constants carry the label `DEFAULT` wherever they are stored, written or logged.
- Never read, print or copy `FORK\.env`.
- Protected cases: `tools\hysys_probes\results\probe11_cs4_oracle.hsc` and `tools\hysys_probes\results\probe16_cs4_oracle.hsc`. Never open them in place, re-save or delete them. Work on copies.
- Probe scripts and run drivers in `tools\hysys_probes` that have run are frozen. New ones are new files.
- No installs. No change to `.venv` or `pyproject.toml`. Use `FORK\.venv\Scripts\python.exe`.
- The fork's pipeline files (everything in `sketch2sim` outside `sketch2sim\optim`) are not changed.
- HYSYS only under the light gate (section 5).
- Commit on your own branch `sprint/b-s1-spec-loop` (cut from `sprint/dec7`), push it after every step. Never merge, rebase, reset or force-push.
- Development cases only: the cs4 crop ("Oracle 2") and copies of the run-6 base. ES22 and every other test case are out of scope for this brief. Test attempts are launched by Haochen with `tools\sprint\run_case.py` (FREEZE.md rule 20); this stream gets only the public stop record of an attempt (RULES.md rule 17).

## 1. Goal

Build the route from the fork's built, unspecified HYSYS case to a converged base case for a new flowsheet with no reaction and no recycle. Code templates give each unit type its degrees of freedom; a language-model agent fills the values; code checks every write against the COM registry, writes under the solver hold, reads what is unsolved and allows at most three repair rounds; rules accept the result and write it as a plain base folder. Prove it on the crop of cs4's separation section and compare the result with the probe-16 oracle record.

Done means all of these are true and visible in git or on disk:

- [ ] `docs\optimization\sprint\oracle2\cs4_separation.png`, `crop.json` and `answers.json` are committed; `answers.json` is approved by Haochen (the date and time of his approval in the progress note).
- [ ] Probe 20 ran on machine B under the light gate; its log is in `tools\hysys_probes\results\probe20_*.jsonl`; its findings are entries `P20` in `hysys_com_facts.json` and section 31 of `docs\optimization\HYSYS_COM_OPTIMIZATION_FACTS.md`; the registry test passes.
- [ ] `sketch2sim\optim\spec_loop\` exists with templates, proposal check, held writer, status reader, value agent, loop, acceptance and plain-base writer; all its tests pass on the stand-in.
- [ ] The fork built the crop and D0 completed it on machine B (run folder under `runs\new_oracle2\`).
- [ ] One spec-loop run on the crop ended with `accepted: true`: every stream known, column converged with 0 degrees of freedom, gate stage 1 `status: ok`, purity target met, save-reopen-reread equal.
- [ ] `runs\new_oracle2\<run_id>\base\` is a plain base folder that A-S1's `plain_base.check_folder` accepts (tested on the stand-in and on the real folder).
- [ ] `oracle2_comparison.md` in that run folder compares the crop base case with the probe-16 record, stream by stream.
- [ ] `docs\optimization\sprint\progress\B-S1.md` is current and pushed.

## 2. Owned files and folders

New files (this stream creates them and alone edits them):

- `sketch2sim\optim\spec_loop\__init__.py`
- `sketch2sim\optim\spec_loop\__main__.py` (the command)
- `sketch2sim\optim\spec_loop\templates.py` (degrees of freedom per unit type)
- `sketch2sim\optim\spec_loop\defaults.csv` (handbook constants, every row `DEFAULT`, with a source column)
- `sketch2sim\optim\spec_loop\components.py` (formula table of common light hydrocarbons and gases, `DEFAULT`; molecular weights from `specification.ATOMIC_WEIGHTS`)
- `sketch2sim\optim\spec_loop\proposals.py` (the Proposal model and the registry check)
- `sketch2sim\optim\spec_loop\writer.py` (held writes)
- `sketch2sim\optim\spec_loop\status.py` (the lookup and the unsolved report)
- `sketch2sim\optim\spec_loop\values_agent.py` (prompt, schema, check and fallback for the value filler)
- `sketch2sim\optim\spec_loop\loop.py` (`run_spec_loop`)
- `sketch2sim\optim\spec_loop\accept.py` (rules and `write_plain_base`)
- `sketch2sim\optim\spec_loop\d0_driver.py` (runs D0 on a fork build of a new case; pattern: the frozen run-2 driver, read only)
- `tools\hysys_probes\hysys_b_s1_probe20.py` (new probe; frozen once it has run)
- `tools\sprint\crop_oracle2.py`, `tools\sprint\compare_oracle2.py`
- `tests\optim\fake_spec_flowsheet.py` (stand-in flowsheet for new unit types; imports from `tests\optim\fake_hysys.py`, does not edit it)
- `tests\optim\test_spec_loop_*.py`, `tests\optim\test_crop_oracle2.py`, `tests\optim\test_compare_oracle2.py`
- `docs\optimization\sprint\oracle2\*` and `docs\optimization\sprint\progress\B-S1.md`
- `runs\new_*` (git-ignored, machine B only), `logs\notes_B\HYSYS_IN_USE_B-S1.md` (git-ignored, temporary)
- `tools\hysys_probes\results\probe20_*.jsonl` (the probe's log)

Existing files this stream alone may edit during the sprint:

- `sketch2sim\optim\hysys\hysys_com_facts.json` (add `P20` entries only; never change an existing entry)
- `sketch2sim\optim\hysys\com_facts.py`: only `_PROBE` (line 43, today `P(?:[1-9]|1[0-9])`, so `P20` is refused) and the section range check `1 <= s <= 30` (line 175). Widen to `P(?:[1-9]|[1-9][0-9])` and `1 <= s <= 60`, and update the error text at line 166.
- `tests\optim\test_hysys_com_facts.py`: line 224 uses `P20` as the example of a refused probe and line 444 matches the old text. Change the example to `P100` and the matched text.
- `docs\optimization\HYSYS_COM_OPTIMIZATION_FACTS.md`: new section 31 for probe 20, then regenerate the appendix with `python -m sketch2sim.optim.hysys.com_facts render --facts docs\optimization\HYSYS_COM_OPTIMIZATION_FACTS.md` (a test checks that it is current; since 958b597 the command takes the page's path, amendment 32).
- Other streams that qualify a COM member send their entries to B-S1 through their progress note; B-S1 adds them. Nobody else edits these four files.

Must NOT touch:

- Anything in `sketch2sim` outside `sketch2sim\optim` (the fork's pipeline).
- `tests\optim\fake_hysys.py` (shared stand-in; import from it only).
- `sketch2sim\optim\hysys\session.py`, `processes.py`, `gate.py`, `completion.py`, `completion_exec.py`, `completion_run.py`, `specification.py`, `specification_exec.py`, `spec_manifest.py`, `variables.py`, `constraints.py`. Use them as they are. If one has a bug that blocks you, stop and ask.
- A-S1: `sketch2sim\optim\run_search.py`, `plain_base.py`, `paper_log.py`, `runs\cs4_*`. A-S2: `screening_sizing.py`, `metrics_engine.py`, `sizing.py`, the settings template. A-S3: `monitor.py`, `engine\loop.py`, `agents\a4_correction.py`. B-S2: `sketch2sim\optim\agents\*` (including `_harness.py`) and its handbook CSV.
- `runs\m1_cs4\*` (read copies only), the protected `.hsc` files, frozen probe scripts, the test set folder, `.env`, `.venv`, `pyproject.toml`.

## 3. What exists to build on (checked)

Session and solver hold, `sketch2sim\optim\hysys\session.py`:
- `HysysSession` class at line 168; the start check of decision 16 in `start()` lines 417-439 (refuses through `census(...).may_start`).
- `open` 594 (makes the path absolute), `hold` 614, `release` 620, `holding()` context 625-635, `save_as` 637 (refuses while held), `deadline(seconds)` 650-678 (kills only its own PID on expiry, raises `SessionTimeout`), `restart` 711 (three restarts without a solve end the run).
- Inject `dispatch`, `processes`, `clock`, `timer` for stand-in tests (constructor 183-198).

COM registry, `sketch2sim\optim\hysys\com_facts.py` and `hysys_com_facts.json` (678 entries, HYSYS V11 build 110395):
- `load_registry` 187; `Registry.require_verified(kind, member, access)` 102 raises `UnverifiedMember`; `Registry.check(uses)` 116 lists problems.
- Verified writes you will use (registry ids): `material_stream.Temperature.SetValue.call`, `material_stream.Pressure.SetValue.call`, `material_stream.MolarFlow.SetValue.call.2` (note `.call` is negative: E_ACCESSDENIED on a calculated stream), `material_stream.ComponentMolarFraction.SetValues.call`; `heater.PressureDrop.SetValue.call`, `cooler.PressureDrop.SetValue.call`, `energy_stream.HeatFlow.SetValue.call`; `pump.AdiabaticEfficiencyValue.put`; `compressor.CompAdiabaticEffValue.put`; `vessel.VesselPressureDrop.SetValue.call`; `tee.SplitsValue.put`; `tray_section.NumberOfTrays.put`, `tray_section.TopStagePressure.SetValue.call`, `tray_section.BottomStagePressure.SetValue.call`, `condenser.CondenserType.put`, `condenser.VesselPressureDropValue.put`, `reboiler.VesselPressureDropValue.put`; `column_flowsheet.Specifications.Item.get`, `column_specification.GoalValue.put`, `column_specification.Goal.SetValue.call`, `column_specification.IsActive.put`, `column_flowsheet.Run.call`, `column_flowsheet.Reset.call`, `column_flowsheet.MaximumIterations.put`; `solver.CanSolve.put`.
- Verified reads for the status: `real_variable.IsKnown.get` (unsolved reads -32767), `column_flowsheet.CfsConverged.get`, `column_flowsheet.DegreesOfFreedom.get`, `column_flowsheet.IsValid.get`, `column_specification.ErrorValue.get`, `column_flowsheet.RefluxRatio.get`, `unit_operation.AttachedProducts.Names.get`.
- Not usable as written today: `unit_operation.Status.get` is negative (no per-unit status). `heater.DutyValue.put`, `pump.ProductPressureValue.put`, `compressor.ProductPressureValue.put` are type-library only. There is no valve entry at all. There is no molecular-weight entry. Probe 20 decides these.
- Silent failures to guard against: `solver.CanSolve.put.2` returns with no exception and leaves an outlet unknown; `solver.CanSolve.put.3` and `column_flowsheet.Run.call.6`: an infeasible purity runs to the 10,000-iteration cap (about 40 s). So: IsKnown reads after every release, a deadline on every release, column cap 1000 while searching for a start.

D0, the case completion (generic for one simple column):
- `completion_run.run_d0(session, *, folder, run_id, case_path, ir, block, required, package, columns, energy_streams, timeouts, log)` at `completion_run.py:1281`; `check_arguments` 537 (per column exactly `{specs, stages, feed_stage}`); `read_block` 355 (the completion block; no answer keys).
- `completion_exec.py`: `SPEC_TYPES = ("clmcompfracspec", "clmcomprecoveryspec")` (D0 creates and binds one of each, without goals); `ENERGY_PORT_TYPES` = pumpop, compressor, heaterop, coolerop; a column must have exactly one feed (848-853).
- `completion.py:150-165`: D0's port table knows pumpop, compressor, expandop, valveop, heaterop, coolerop, mixerop, teeop and the two-phase vessels.
- D0 passed on HYSYS first time on cs4 (run 2). On a case with no reaction set its reaction-set read is a first execution (`completion_exec.py:2099`).

Gate stage 1 (mass balance), `sketch2sim\optim\gate.py`:
- `GateInputs` 517: `columns`, `recycles`, `feeds`, `products`, `energy_streams`, `product` (stream, component), `pin` (stream, component, value), `component_order`, `molecular_weights` (data, line 539), `extra_reads`.
- `run_gate(*, lookup, solver, inputs, outcome=None, constraints=None, path=None, read_guard=None, stage2_reader=None)` 1445. At the base case pass `constraints=None` (stage 1 only). Use `read_guard=lambda: session.deadline(s)`; do not wrap `run_gate` itself in a deadline (docstring).
- `Lookup = Callable[[str, str], Any]` at 295. The cs4 lookup is `specification_exec.case_lookup` at 1704; write a generic equivalent in `spec_loop\status.py`, do not import the cs4 plan.
- `gate_record` 1388 gives `status`, `failure_label`, `hidden` (`unknown`, `sentinels`, `columns`, `degrees_of_freedom`, `balance_rel_error`, `purity_spec_met`, `product_flow_kgmole_h`, ...). Run 6's `gate_record.json` shows the shape with `status: ok`.
- `specification.FORMULAS` (305) holds only Toluene, Hydrogen, Methane, Benzene. Do not edit it. Pass molecular weights as data from `spec_loop\components.py` (or from HYSYS if probe 20 verifies a read).

Language model: `sketch2sim\llm.py:168` `chat(model, system_prompt, user_prompt, *, images_b64, json_schema, schema_name, seed, reasoning_effort, log_label, ...)`. Do not call it directly: B-S2's `agents\_harness.py` wraps it (schema, check, errors fed back, 3 tries, fallback, log). Until B-S2 pushes, use a local fake with the signature in section 7.

Fork pipeline: `python -m sketch2sim.pipeline <image> --output-dir <dir> --log-dir <dir> [--no-execute]` (`pipeline.py:360-393`). Without `--no-execute` it runs the generated script on HYSYS.

Run folders: `sketch2sim\optim\run_folder.py`: `RunFolder(runs_root, run_name)` 200, `new_run_id` 72, `sha256_file` 83, `write_json_atomic` 165. A blank run name is refused.

Stand-in: `tests\optim\fake_hysys.py`: `FakeHysys` 1242 (`dispatch` 1357), `SERVED` members 200, `UNKNOWN = -32767.0` 451, `RealVariable.IsKnown` 862, `ColumnFlowsheet.CfsConverged` 1037 and `DegreesOfFreedom` 1042. It is cs4-shaped and strict (a member not served raises `UnverifiedMember`). It has no valve, pump outlet or compressor outlet writes. Build `tests\optim\fake_spec_flowsheet.py` on its classes (`RealVariable`, `FakeProcessTable`, `VirtualClock`, the error helpers) for a small acyclic flowsheet whose units solve in order once their degrees of freedom are written, and leave products at `UNKNOWN` otherwise.

Oracle record: `tools\hysys_probes\results\probe16_cs4_oracle.json` (a JSON file, safe to read): `snapshot.streams`, `snapshot.duties_kW`, `snapshot.column`, `snapshot.package`, `structure_operations` (19 operations). The separation section there is: E-102, V-102, Tee from V-102 (overhead), C-101AB, V-103, E-103, T-101, E-105. Read it only in `compare_oracle2.py`.

The drawing: `FORK\images\cs4.png`, 1016 x 573 px, RGB, SHA-256 `f57a595a2ccbd01c6acc83fd64823fc641f6a3c193a2c02d220aa558e3cecf14`. It prints stream numbers 1-19 and unit tags only, no temperatures or pressures. Pillow 13.0.0 is in `.venv`.

## 4. Steps in order

Each step ends with its tests green on the stand-in, a commit, a push and a progress-note update. No step uses HYSYS before its stand-in test passes.

Step 0. Branch and note. `git pull`, then `git switch -c sprint/b-s1-spec-loop origin/sprint/dec7` (or switch to it if it exists, then pull). Create `docs\optimization\sprint\progress\B-S1.md` from the template in section 8. Test: none. Push.

Step 1. The crop (Oracle 2 drawing). Write `tools\sprint\crop_oracle2.py`. It opens `images\cs4.png` with Pillow, checks its SHA-256 against the value above, crops the box `(515, 100, 1016, 573)` (left, top, right, bottom, in source pixels), paints white rectangles listed in the script over anything left of R-101 and of streams 5 and 7, and saves `docs\optimization\sprint\oracle2\cs4_separation.png` as PNG with no resizing. It writes `crop.json`: source path, source SHA-256, box, white rectangles, output size, output SHA-256, script SHA-256. Then look at the output with the Read tool and adjust the box and rectangles until: visible are C-101A/B with its label, E-102, V-102, V-103, E-103, T-101, E-104, V-104, P-102A/B, E-106, E-105, the diamonds 8 to 19, "Fuel Gas" and "Benzene"; not visible are the legend row at the top, V-101, P-101A/B, E-101, H-101, R-101, "Toluene", "Hydrogen" and the diamonds 1 to 7. Stream 9 must enter at the left edge as the feed. Add no text to the image. Record the final box in the progress note. Test `tests\optim\test_crop_oracle2.py`: on a synthetic image, the box and rectangles are applied and `crop.json` hashes match the files.

Step 2. The answer sheet, draft. Write `docs\optimization\sprint\oracle2\answers.json` with only what a test drawing would print or a user would answer, under the same limits as FREEZE.md rules 5 and 6: package `SRK` (decision 15); components; the feed (stream 9) temperature, pressure and component flows; the temperatures and pressures that Turton's HDA flow diagram prints at units and streams (the figure, not the stream table), and unit operating pressures a user would give (for example from the equipment table); benzene purity of stream 15; T-101 stage count and feed stage. Every other stream-table value is for comparison only and stays out of the sheet. Source for every number: Turton 4th ed., the HDA stream and equipment tables in Appendix B (find the table numbers and pages in `docs\optimization\Turton's Fourth Edition.pdf` and cite them per value); stage count from decision 15. Never take a number from the probe-16 record, run 6 or any `.hsc`. No duties, reflux ratio, boil-up or other flows: those are for comparison only. Mark the sheet `status: draft` and ask Haochen to approve it (stop-and-ask item). Test: a schema test that each value has `value`, `unit`, `source`.

Step 3. Probe 20, written and tested on the stand-in. Write `tools\hysys_probes\hysys_b_s1_probe20.py`. It works on a copy of the run-6 `base.hsc` placed in `runs\new_probe20\<run_id>\work.hsc` (never on a protected file), under the light gate, and records every call as JSONL in `tools\hysys_probes\results\probe20_<stamp>.jsonl`. Parts, each with its own deadline and each logged before and after:
  - (a) valve: `Operations.Add(name, "valveop")`; attach a new feed stream with known T, P, flow, composition and a new product stream; try the outlet pressure on the product stream (`Pressure.SetValue`), then `PressureDrop.SetValue` on the valve (and the `PressureDropValue` put if listed); read product IsKnown, T, P after release.
  - (b) heater duty: add a heater with an energy stream; `heater.DutyValue.put` against `energy_stream.HeatFlow.SetValue`; read outlet T.
  - (c) pump and compressor outlet: `ProductPressureValue.put` against the product stream's `Pressure.SetValue`, on new units added by the probe.
  - (d) T-101 starting specs on the copy: `Specifications.Item("Reflux Ratio").GoalValue.put`, `Specifications.Item("Distillate Rate").Goal.SetValue(x, "kgmole/h")`, `IsActive.put` to switch to the purity and recovery specs, `Run`, `CfsConverged`, `DegreesOfFreedom`, `RefluxRatio.get`, cap 1000.
  - (e) molecular weight: try a stream molecular-weight read and a component molecular-weight read from the fluid package; record names that work.
  - (f) an unsolved signal: leave the valve's outlet unspecified, release, read the product's IsKnown and the -32767 value.
  - (g) optional, only with time left before the deadline: the conversion-reactor members the plan lists for Test 3, read only.
  Test on the stand-in: a test drives the probe's functions against `fake_spec_flowsheet.FakeSpecFlowsheet` and checks that each part logs, respects its deadline, and never names a protected path (the script refuses any path under `tools\hysys_probes\results` ending in `_oracle.hsc`). One review agent reviews the script before its run. Push.

Step 4. Probe 20 run on machine B (section 5). Then add entries `P20` to the registry (after the regex and range change), write facts section 31, regenerate the appendix, run `tests\optim\test_hysys_com_facts.py` and `tests\optim\test_fake_hysys.py`. Push. Freeze the probe script (never edit it after the run; a fix is a new probe file).

Step 5. Templates and proposals. `templates.py`: one template per HYSYS type, each a list of slots `(object_kind, member, access, unit, physical range, default source)`:
  - feed material stream: T, P, molar flow, composition (4 slots);
  - heaterop / coolerop: pressure drop (DEFAULT allowed), and one of outlet T (product stream) or duty (energy stream);
  - pumpop: efficiency (DEFAULT 0.75 allowed), outlet P;
  - compressor: adiabatic efficiency (DEFAULT 0.75 allowed), outlet P;
  - valveop: outlet P or pressure drop (member as probe 20 found);
  - flashtank / sep: vessel pressure drop (DEFAULT 0 kPa allowed), adiabatic;
  - mixerop: none;
  - teeop: n-1 split fractions;
  - distillation (one feed, condenser and reboiler): stages, feed stage, top and bottom stage pressure, condenser type, condenser and reboiler pressure drop, then two active specs: start on reflux ratio plus distillate rate, final on purity (`clmcompfracspec`) plus recovery or reflux ratio.
  `proposals.py`: `Proposal` (section 7) and `check_proposal(p, registry, template) -> list[str]`: member verified in the registry for that kind and access, unit allowed for that member, value inside the physical range, source one of `drawing | answer | DEFAULT | llm | repair`, DEFAULT values present in `defaults.csv`. Tests: every template slot names a verified member (a test over the real registry); a refused member, a wrong unit, an out-of-range value and an unknown source are each reported.

Step 6. Writer and status. `writer.py`: `write_held(session, lookup, proposals, *, release_deadline_s) -> WriteResult`: all writes inside `session.holding()`, each call logged; the release inside `session.deadline(release_deadline_s)`; a COM error on one write is recorded and does not stop the others. `status.py`: `make_lookup(session)` and `read_status(lookup, plan) -> UnsolvedReport`: per unit, its product streams' T, P, molar flow IsKnown; per column CfsConverged, DegreesOfFreedom, IsValid and active-spec ErrorValue. Tests on `FakeSpecFlowsheet`: writes in hold are solved on release; an unspecified valve leaves its product unknown and the report names it; a deadline expiry in the stand-in gives `SessionTimeout` and a logged event.

Step 7. Value agent. `values_agent.py`: builds the filler's prompt from the template slots, the answer sheet, the kept values of the reader step (amendment 4, item 7; never the image) and `defaults.csv`; JSON schema = a list of `{slot_id, value, unit, source, reason}`; the check is `check_proposal` on each item plus "every slot filled once"; the fallback fills each slot from the answer sheet, then from `DEFAULT` rows, and leaves the rest as open questions (never invents a value). In a repair round the prompt adds the `UnsolvedReport` and the closed repair menu: change one value inside its range; switch the column's spec pair (reflux+distillate, then purity+reflux, then purity+recovery); column Reset then Run; raise the column cap from 1000 to 10000 once; stop. The prompt holds no number from a test case or the oracle record; a test greps the prompt builder's output for the oracle record's stream values and fails on a match. Tests with a fake harness: good answer accepted; bad answer fed back and corrected on try 2; three bad answers give the fallback, counted and logged.

Step 8. Loop and acceptance. `loop.py`: `run_spec_loop` (signature in section 7): fill, check, write held, release, read status; while something is unsolved and rounds < 3, repair. `accept.py`: the rules, all required: (1) gate stage 1 via `run_gate(..., constraints=None)` gives `status: ok` (no unknowns, no sentinels, balance within the gate's tolerance, columns converged, 0 degrees of freedom); (2) product target: purity on the product stream at or above the answer sheet's value (pin); (3) `save_as` into the run folder's `base\base.hsc`, close, reopen, re-read the gate's streams: equal within 1e-6 relative; (4) every written value has a source. Then `export_base` (section 7), which calls A-S1's `plain_base.write_plain_base`. Tests on the stand-in: a crop-like fake flowsheet (cooler, flash, tee, compressor, flash, heater, column, cooler) accepted in round 0; one seeded failure fixed in round 1; a failure that persists stops after round 3 with `accepted: false` and a stop record; the plain base folder passes `plain_base.check_folder` (until A-S1 pushes `plain_base.py`, a test-only stub in `tests\optim\test_spec_loop_accept.py` that follows section 7 exactly; `git show origin/sprint/a-s1-launcher:sketch2sim/optim/plain_base.py` tells you when it is there).

Step 9. D0 driver and the command. `d0_driver.py` builds D0's arguments for a new case from the fork's IR and the answer sheet (package, required components, one column's `{specs, stages, feed_stage}`, energy streams with utilities by a temperature rule marked DEFAULT) and calls `run_d0`. `__main__.py`: `python -m sketch2sim.optim.spec_loop --case oracle2 --image <png> --answers <json> --deadline-min <n> [--stage fork|d0|loop|all] [--fake]`. It creates `runs\new_<case>\<run_id>\` with `fork\`, `d0\`, `loop\`, `base\`. Test: `--fake` end to end on the stand-in, with a stand-in fork build (see `tests\optim\standin_fork_build.py` for the pattern).

Step 10. HYSYS runs on the crop (section 5): fork build, D0, then the spec loop (2-3 runs). After each run, `tools\sprint\compare_oracle2.py <run folder>` writes `oracle2_comparison.md`. Its test (`test_compare_oracle2.py`) uses a synthetic record with made-up numbers, never the probe-16 JSON. Fix what breaks with general changes only, each tested on the stand-in first.

Step 11 (Friday). The crop end to end with the same command, then A-S1's `run_search.py` on the crop's plain base folder with a small search (budget 30), if A-S1 and B-S2 have pushed what it needs: `--base runs\new_oracle2\<run_id>\base --run-folder runs\new_oracle2_search_<n> --marker logs\notes_B\HYSYS_IN_USE_B-S1.md` plus the flags of A-S1 brief step 5. 22:00 Friday: test-facing code frozen; after that, general fixes only, each tried on the crop first.

## 5. HYSYS use (machine B only)

The light gate, every time:
1. `git pull`; check you are on `sprint/b-s1-spec-loop`.
2. Protected files: compute SHA-256 of `tools\hysys_probes\results\probe11_cs4_oracle.hsc` and `probe16_cs4_oracle.hsc`. Expected (machine A, 1 Dec): probe11 `e53fc107678c3ff87753acf06b2b65ff5dd0d1a6f9244fba43337fb9245b2b60`, probe16 `9d5ee289261abe28edbc5327f8cddb3e477fe4bc6bd982b27445c8744636d048`. A mismatch: stop and ask.
3. Freeze check: the input image and answer sheet are not among the frozen test files (compare with the freeze file in `docs\optimization\sprint\`).
4. No `HYSYS_IN_USE_*.md` in `logs\notes_B\` (one HYSYS user per machine). Write `logs\notes_B\HYSYS_IN_USE_B-S1.md`: stream, account, command, start time, deadline, input copy path.
5. Start check: `HysysSession.start()` refuses on its own; for the fork pipeline, which starts HYSYS itself, run `census(WindowsProcessTable())` first and go on only when `may_start` is true; record the listed PIDs.
6. Work on a copy in the run folder. Never open a protected file.
7. A wall deadline for the whole run (below) and a deadline on every release.
8. After: quit HYSYS (session) or, for the pipeline, list processes again; a new AspenHysys.exe left behind is recorded and Haochen is asked before anything is killed. Hashes of the protected files again. Remove the marker. Log both hash checks in the run folder.

Runs:

| Run | When | Input copy | Expected | Wall deadline |
|---|---|---|---|---|
| Probe 20 | Wed morning, after 09:00 first contact | run-6 `base.hsc` copy | 15 min | 30 min |
| Fork build of the crop | Wed | the crop PNG | 10-30 min | 45 min |
| D0 on the crop build | Wed | the fork's `.hsc` copy | 5 min | 20 min |
| Spec loop on the crop, 2-3 runs | Thu | D0's completed copy | 10-20 min each | 40 min each |
| Crop end to end plus search budget 30 | Fri | new fork build | about 1 h | 2 h |

Per release: 120 s deadline; column cap 1000 until the final spec pair converges.

## 6. What to log for the paper

In every run folder (`runs\new_oracle2\<run_id>\`), and summarised in the progress note:
- git commit, settings and answer-sheet SHA-256, crop SHA-256, run id, wall time, HYSYS restarts.
- `proposals.jsonl`: every proposal (object, member, value, unit, source, reason), its check verdict and its write result.
- `rounds.jsonl`: per round the unsolved report, the repair action chosen, the time per release.
- `llm_calls.jsonl` through the harness: tries, validation errors, fallback taken, tokens, latency, model id.
- counts: values by source (drawing, answer, DEFAULT, llm, repair), fallbacks, repair rounds used.
- `gate_record.json`, the acceptance verdict per rule, the save-reopen comparison.
- `oracle2_comparison.md`: per stream of the section, T, P, molar flow and benzene fraction against the probe-16 record, with relative deviation; duties and reflux for comparison only. State: "converged and self-consistent, not proven correct".
- the protected-file hashes before and after, the marker times.

## 7. Interfaces to the other streams

Plain base folder: A-S1 defines it (A-S1 brief section 7.1; pushed as `docs\optimization\sprint\BASE_FOLDER.md`, binding once there). B-S1 writes exactly that format, through A-S1's `plain_base.write_plain_base`, into `runs\new_<case>\<run_id>\base\`:

```
base.hsc            the accepted case, saved with the solver free
plain_base.json     format "s2s-plain-base-1"; kind "development" (crop) or "test";
                    producer {"stage": "spec_loop", "run_id", "code_commit"};
                    manifest_sha256 = SHA-256 of the canonical JSON of spec_manifest.json without that key
gate_inputs.json    gate.GateInputs.model_dump(mode="json") (molecular weights from components.py, DEFAULT)
lookup.json         {"names": {stream, energy_stream, column_energy_stream, column_flowsheet, recycle, operation}, "column": name or null}
physical.json       search_settings / reporting_settings (same (kind, name, member) set), beds [] (no reactor),
                    reference_flows_kgmole_h {}, feed_materials, credited_stream_ids, sources ("DEFAULT: ..." for handbook values)
spec_manifest.json  the keys metrics_engine.plan_from_manifest reads: units[*].energy_stream{hysys_name, utility},
                    units[*].energy_streams{condenser, reboiler}, units[*].stages.value, compressor specs.efficiency,
                    streams[*].{hysys_name, molar_flow, composition} (feeds only carry molar_flow); plus manifest_sha256
d0_record.json      D0's record from d0_driver (structure_operations with type and ports; A-S2's cost table reads it)
gate_record.json    gate.gate_record(...) with status "ok"
base_reads.json     optional: {"<object>|<name>|<member>|<unit>": value} from the accepted base (for A1 offline)
```

Nothing else goes into `base\`. B-S1's own records (`proposals.jsonl`, `rounds.jsonl`, the acceptance verdicts, every written value with its source) stay in `loop\` of the run folder. A conflict that needs a change in A-S1's code: write it under Requests in the progress note; if A-S1 cannot make it, stop and ask.

Functions (B-S1 owns):

```python
@dataclass(frozen=True)
class Proposal:
    object_kind: str      # registry kind, e.g. "material_stream"
    object_name: str      # HYSYS name, e.g. "Column Feed"
    member: str           # registry member, e.g. "Temperature.SetValue"
    access: str           # "put" or "call"
    value: float | list[float] | str | bool
    unit: str             # "C", "kPa", "kgmole/h", "" ...
    source: str           # "drawing" | "answer" | "DEFAULT" | "llm" | "repair"
    ref: str              # answer key, defaults.csv row id, or llm call id

def run_spec_loop(session: HysysSession, *, case_path: Path, plan: CasePlan,
                  answers: dict, filler: ValueFiller, registry: Registry,
                  out_dir: Path, max_rounds: int = 3,
                  release_deadline_s: float = 120.0, wall_deadline_s: float = 2400.0,
                  log: Callable[[str, dict], None]) -> SpecLoopResult

def export_base(out_dir: Path, *, session: HysysSession, result: SpecLoopResult,
                gate_record: dict, d0_record: dict, case_name: str, kind: str,
                image: Path, product: dict) -> Path
    # in accept.py; builds gate_inputs, lookup, physical and the manifest, then
    # returns plain_base.write_plain_base(out_dir / "base", base_hsc=..., gate_inputs=...,
    #   lookup=..., physical=..., manifest=..., d0_record=..., gate_record=...,
    #   case_name=..., kind=..., producer={"stage": "spec_loop", ...}, image=..., product=..., notes=...)

def read_status(lookup: Lookup, plan: CasePlan) -> UnsolvedReport
```

`SpecLoopResult`: `accepted: bool`, `rounds: int`, `unsolved: UnsolvedReport | None`, `proposals: list[Proposal]`, `stop_reason: str | None`.

The harness (B-S2 owns; B-S1 calls it; B-S2 brief section 7). If B-S2 pushes a different signature, only `values_agent.py` adapts:

```python
from sketch2sim.optim.agents._harness import AgentContext, AgentOutcome, run_agent
run_agent(*, agent: str, ctx: AgentContext, system_prompt: str, user_prompt: str,
          schema: dict, schema_name: str,
          validate: Callable[[Any], tuple[Any | None, list[str]]],
          fallback: Callable[[str], Any],
          images_b64: tuple[str, ...] = ()) -> AgentOutcome
# the value filler uses agent="A1" (A1's base-case part in the plan); ctx.log_dir = <run folder>\loop\agents
```

A4 (A-S3, from Thursday) may later replace the repair choice: `run_spec_loop` takes the repair chooser as part of `filler`, so A-S3 can pass its own without editing `loop.py`.

Registry: other streams send new COM entries to B-S1 (in their progress note, as JSON entries); B-S1 adds them.

## 8. Progress note and resume

Path: `docs\optimization\sprint\progress\B-S1.md`. Commit and push it after every step. It holds: branch and last commit; steps done (with test counts); the step in progress and its next action; HYSYS runs (run folder, outcome, hashes checked); open questions for Haochen; the crop box; anything another account must know.

Resume prompt (paste into a new account on machine B):

```
You continue work stream B-S1 (spec loop) in C:\work\Sketch2Simulation_FYR_fork on machine B.
Read docs\optimization\sprint\RULES.md, briefs\BRIEF_B-S1_spec_loop.md and progress\B-S1.md in full.
git fetch; git switch sprint/b-s1-spec-loop; git pull --ff-only; never merge, rebase, reset or force-push; never read .env.
Continue at the step the progress note names; stand-in tests before any HYSYS; HYSYS only under the light gate of brief section 5.
After each step: tests green, commit, push, update the progress note with a fresh resume line.
Stop and ask Haochen on any item of brief section 10.
```

## 9. Review

- One review agent for each piece that touches HYSYS: probe 20, `writer.py`, `status.py`, `loop.py`, `accept.py`, `d0_driver.py`, `__main__.py`. The review happens before the first HYSYS run of that piece. Fix once and move on; record the findings and fixes in the progress note.
- Before each push: the stream's own tests green (`tests\optim\test_spec_loop_*.py`, `test_crop_oracle2.py`, `test_compare_oracle2.py`, `test_hysys_com_facts.py`, `test_fake_hysys.py`), with `FORK\.venv\Scripts\python.exe -m pytest <files> -q`.

## 10. Stop and ask Haochen

- To approve `answers.json` before the first spec-loop run.
- A protected-file hash differs, or a marker from another session is present.
- An AspenHysys.exe that this session did not start is running, or one is left after a run.
- A fix would need a change outside the owned files (session, gate, D0, fork pipeline, another stream's file).
- A required value has no source in the drawing, the answers or `defaults.csv`.
- A-S1's plain base format conflicts with what the spec loop can write.
- The crop fails the spec loop after its 3 repair rounds on two runs in a row.
- Anything would touch a test case before its freeze allows it.
