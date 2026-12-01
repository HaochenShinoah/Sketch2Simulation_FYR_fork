# Brief C-R: the rehearsal runner (machine C, new flowsheets)

Written 1 December 2026, night, for the sprint to Monday 7 December. Read it with `RULES.md`, every amendment in `briefs/AMENDMENTS.md` (C-R runs the code of every other stream, so it reads all of them), `ANSWERS_FORMAT.md` and the section "Three machines" of `PLAN.md`. FORK means `C:\work\Sketch2Simulation_FYR_fork`, the same path on every machine. Line numbers were checked on commit 2a11158 of `sprint/dec7`; lines on other branches name their commit.

## Rules that bind this stream

- C-R opens no test file and no test run folder. It knows the tests only by the names and unit types that `RULES.md` section 2 gives. It does not search for a test, its source or its publication.
- From `FREEZE.md` C-R reads the Status, the rules of the freeze, the table "Development cases" and the section "Search profile, order and commands". It does not read the sections of the tests, the tables of answer sheets and source sheets, or the Disclosures (RULES.md rule 15).
- Of `FACTS.md`, C-R reads only the section `base_case_for_tests`.
- C-R designs Oracle 3 itself, from the list of general options in section 4. It takes no flowsheet, case or operating value from a publication. Handbook property data for its own hand check are allowed, each with book, table and page.
- C-R writes no code that the pipeline imports. A failure in another stream's code becomes a request to that stream and a row in `REHEARSALS.md`. C-R never fixes it itself.
- No installs. No change to `.venv` or `pyproject.toml`. Python is `FORK\.venv\Scripts\python.exe`. Commands run from FORK as the working folder.
- Never read, print or copy `FORK\.env`. Haochen copies it.
- Protected cases: `tools\hysys_probes\results\probe11_cs4_oracle.hsc` and `probe16_cs4_oracle.hsc`. Never open them in place, re-save or delete them.
- A probe script that has run is frozen. A fix is a new probe file.
- HYSYS only under the light gate of section 7, on machine C. Machine C runs one HYSYS at a time and one build session at a time.
- Branch `sprint/c-r-rehearsal`, cut from `sprint/dec7`; after merge 1 the re-cut `sprint/c-r-rehearsal-r2`. Commit and push after every step. Never merge, rebase, reset or force-push. Never commit while the checkout is detached.
- No cs4 run and no paper search on machine C.

## 1. Goal

Find the failures of the new-flowsheet path on a second development case before the test code is frozen, with the same command the tests will use. C-R designs and draws that case (Oracle 3), probes the few HYSYS behaviours that no other development run meets, writes the chain command that runs a case from a drawing to a report in one launch, and runs the other streams' pushed code on Oracle 3.

Oracle 3 also carries part of the Thursday rule (RULES.md section 1): if the cs4 front exists on Thursday night but the crop is late, the tests keep their full run only if the crop or Oracle 3 reaches level L2 (RULES.md section 2.1) by Friday 15:00; otherwise they become base-case attempts.

Done means all of these are true and visible in git or on disk:

- [ ] `docs\optimization\sprint\dev_cases\oracle3\` holds `source.md`, `source.json`, `answers.json`, `setting_oracle3.xlsx`, `oracle3_clean.png`, `oracle3_degraded.png` and `drawing.json` (the hashes). Haochen has approved the source sheet and both images, and the case has its row in FREEZE.md's table "Development cases".
- [ ] `REHEARSALS.md` summarises the fork's record of both renderings, made without HYSYS: the unit list, the column's feeds after the fork's folding, what the reader made of the pressure-drop labels and of the printed comparison-only values, and whether the fork's script writes any of them.
- [ ] Probes 21a and 21b ran on machine C under the light gate. Their logs are in `tools\hysys_probes\results\probe21a_*.jsonl` and `probe21b_*.jsonl`. Their registry entries (P21) and the proposed deadline rule went to B-S1 as requests.
- [ ] `tools\sprint\run_case.py` and `tools\sprint\status.py` exist, with their tests green on the stand-in, reviewed by one review agent.
- [ ] Oracle 3 has been run through D0 and the spec loop at a pushed B-S1 commit, each run with a row in `REHEARSALS.md`.
- [ ] After merge 2 (Friday 15:00): Oracle 3 end to end by `run_case.py` with a search of 30.
- [ ] Overnight from `rc1`: the rehearsal of record of Oracle 3 with the new-case search profile, logged with the level it reached. This is machine C's logged rehearsal for the freeze rule on rehearsals; without it, test 2 cannot run on machine C.
- [ ] `docs\optimization\sprint\progress\C-R.md` is current and pushed.

## 2. Owned files and folders

New files (C-R creates them and alone edits them):

- `docs\optimization\sprint\dev_cases\oracle3\*`
- `tools\sprint\draw_oracle3.py` (the drawing script)
- `tools\sprint\run_case.py` (the chain command)
- `tools\sprint\status.py` (the status page)
- `tools\hysys_probes\hysys_c_r_probe21a.py` and `hysys_c_r_probe21b.py` (each frozen once it has run)
- `tools\hysys_probes\results\probe21a_*.jsonl`, `probe21b_*.jsonl`
- `tests\optim\test_draw_oracle3.py`, `test_c_r_probe21.py`, `test_run_case.py`, `test_status.py`, `c_r_helpers.py`
- `docs\optimization\sprint\REHEARSALS.md` (the rehearsal log; every stream reads it)
- `docs\optimization\sprint\progress\C-R.md`
- Run folders `runs\c_*` on machine C, never `runs\c_test*` (git-ignored); the marker `logs\notes_C\HYSYS_IN_USE_C-R.md` (git-ignored, temporary)

Existing files C-R may edit: none. Registry entries go to B-S1 as a request.

Must NOT touch:

- Anything in `sketch2sim` (the fork's pipeline and the optimization layer alike). C-R reads it and runs it.
- `tests\optim\fake_hysys.py`, `tests\optim\standin_fork_build.py`, `tests\optim\conftest.py`: import from them only; extend by subclassing in `c_r_helpers.py`.
- Every file of another stream (RULES.md section 4), every frozen probe, `FREEZE.md`, `RULES.md`, `PLAN.md`, the briefs.
- `C:\work\test sets`, `runs\c_test*`, `runs\new_test_*`, the protected `.hsc` files, `.env`, `.venv`, `pyproject.toml`.

## 3. What exists to build on (checked)

The fork's command line, `sketch2sim\pipeline.py`:

- `python -m sketch2sim.pipeline <image> --output-dir <dir> --log-dir <dir> [--no-execute] [--text-only-extractor] [--max-retries N]` (`cli`, 359-393). `--no-execute` stops after the merged script and needs no HYSYS (372-376).
- `main` returns 0 whenever `cli` returns (396-399). The exit code does not say whether HYSYS built the case. A caller judges the fork stage by its files.
- It makes paid model calls from the start (`llm.require_api_key()`, 162) and logs them to `<log-dir>\llm_calls.jsonl` (166). The record: `step3_extraction.json` (220), `step4B_coupled_structure.json` (241), `step4C_splitting_points_normalized.json` (248-249), `step7_unit_view.json` (288). The merged script is `<output-dir>\hysys_combined_latest.py` (307).
- `sketch2sim\config.py`: `.env` is loaded from the current working folder at import (87-93), so runs start in FORK. The generated script writes its `.hsc` into the output folder (`S2S_HSC_DIR`, 65-68). With `S2S_HYSYS_KEEP_OPEN` at its default "0" every script quits the HYSYS it started; "1" leaves it open (69-74). The executor's script timeout is `S2S_EXECUTOR_TIMEOUT`, 600 s by default (60).
- The property package: the fork's script writes `fluidpkg.PropertyPackageName = property_package` (`sketch2sim\instructions\hysys_template_base.py`, 100-101; `ensure_property_package`, 700). The instructions say the COM spelling of Peng-Robinson is "PengRob" and that HYSYS reads it back as "Peng-Robinson" (`sketch2sim\instructions\instantiation_instructions_simple_v5.txt`, 200-201). Not yet checked on HYSYS by any probe.

D0 and its checks, `sketch2sim\optim\completion_exec.py`, `completion_run.py`, `completion.py`:

- `change_basis(session, *, required, package, change_timeout_s, release_timeout_s, log)` at `completion_exec.py:1171`: in one basis change it adds the missing species, removes the others, writes the package name, then reads both back (1235-1271). A package that reads back other than the string written is the error exit (1275-1279). A reaction set attached to the package is refused before any write (1243-1251).
- A column must have exactly one feed (`completion_exec.py:848-853`). `SPEC_TYPES = ("clmcompfracspec", "clmcomprecoveryspec")` (580). Energy streams are added on `pumpop`, `compressor`, `heaterop`, `coolerop` only (585). `read_case` (357) and `structure_operations` (440) read a built case.
- `completion.py`: `COLUMN_TYPES` (77-86); "Column -> condenser -> drum -> pump is the longest chain the fork itself folds into a column" (105-110); the port table `PORTS` (150-166).
- `completion_run.run_d0` (1281) and `check_arguments` (537): per column exactly `{specs, stages, feed_stage}`.

Session and processes, `sketch2sim\optim\hysys\session.py` and `processes.py`:

- `HysysSession` (session.py:168); its start check refuses through `census(...).may_start` (417-439); `quit` ends only its own process (573-581); `open` 594, `hold` 614, `release` 620, `holding` 626, `save_as` 637, `deadline(seconds)` 651.
- `processes.py`: `IMAGE = "AspenHysys.exe"` (46); `WindowsProcessTable` (112); `kill(pid, started)` ends a PID only while it is still an AspenHysys.exe with that start time (145-177); `Census` with `may_start` and `started` (181-196); `census(table)` (214).

COM registry, `sketch2sim\optim\hysys\hysys_com_facts.json` (678 entries, HYSYS V11 build 110395):

- `fluid_package.PropertyPackageName.get`: "NRTL" written reads back "NRTL - Ideal". So a written name and its read-back can differ.
- `fluid_package.Components.Add.call` and `.Remove.call`: verified inside a basis change.
- `condenser.CondenserType.put`: writing 1 turned a partial condenser into a total condenser (enum: partial 0, total 1, three-phase 2).
- `application.SimulationCases.Add.call`: verified; a new case works at once. Frozen pattern, read only: `tools\hysys_probes\hysys_cs4_acceptance_oracle.py`, 1019-1026 (the Add, retried) and 1111 (`FluidPackages.Add()`).
- No entry for a molecular-weight read, a boiling-point read or a mass-flow write. Probe 21a decides these for Peng-Robinson.

Settings, `sketch2sim\optim\settings\__main__.py`:

- `python -m sketch2sim.optim.settings new <dest>` copies the template (40-60); `check <workbook>` reads and validates it and writes nothing (61-79). Exit codes 0, 2, 3, 4 (docstring 11-13). The template is `sketch2sim\optim\settings\optim_settings.xlsx` (`loader.py:76`).

The cooling-water limit of the screening estimate, `sketch2sim\optim\screening_sizing.py` on `origin/sprint/a-s2-screening-capex` (commit 8d1be05):

- `utility_for_duty` (1066): a cooling duty takes the cooling-water row only when the outlet clears the row's supply temperature and the inlet clears its return temperature, each by `sizing.dT_min_C` (1113); otherwise it raises `RefrigerationRefused` (1115). Amendment 3, approved, turns that refusal into the template's refrigeration row, priced and flagged. To be built by A-S2.
- The supply and return temperatures and `dT_min_C` are rows of the settings template. C-R reads them there, never from a test.

The launcher, `sketch2sim\optim\run_search.py` on `origin/sprint/a-s1-launcher` (commit 18e5b70):

- Usage and exit codes in the docstring (1-35, 101-109): 0 done; 2 inputs refused; 3 blank rows; 4 run folder; 5 error exit; 6 wall deadline; 7 plain base refused; 8 too many uncosted points; 9 F1/F2 failed.
- `main` (1264): `--variables` is still required (1270); `--dry-run` (1283) does every check up to the search folder and starts no HYSYS (1002-1008); `--solve-budget` (1284-1286), `--morris-r` (1294-1296), `--backbone-evals` (1297-1301), `--marker` (1303), `--hv-frame` (1304), `--agents` (1310), `--live-llm` (1311).
- `--variables` optional with `--agents on`, and `hv_frame.json` written from the base row: to be built by A-S1 (amendment 3).
- `plain_base.check_folder` has no command of its own. `run_search --dry-run` runs it: exit 7 means the base folder was refused.

To be built by other streams (C-R uses them only once they are pushed):

- `python -m sketch2sim.optim.spec_loop --case <c> --image <png> --answers <json> --settings <xlsx> --run-folder <dir> --marker <md> --deadline-min <n> [--stage fork|d0|loop|all] [--fake]`, with `d0_driver.py` and its package alias table: to be built by B-S1 (brief step 9, amendment 4).
- `sketch2sim\optim\case_basis.py` (`default_stages`, `default_reflux`, the declared DEFAULT stage range): to be built by B-S2 (amendment 4). It reaches `sprint/dec7` at merge 1. C-R never imports it from another branch; before merge 1 it may read it with `git show`.
- `docs\optimization\sprint\ANSWERS_FORMAT.md`: the fields of `answers.json` and `source.json` and the units of measure allowed (written by the advising session on 1 December; not one of the files still to be built).

Stand-in: `tests\optim\fake_hysys.py`: `guard_real_hysys` (74), `VirtualClock` (639), `FakeProcessTable` (673), `FakeHysys` (1242). Pattern of a stand-in fork build: `tests\optim\standin_fork_build.py`.

## 4. Oracle 3: the list of general options

C-R chooses the mixture, every number, every tag and the layout. The list names classes of choices only. Inside each class C-R picks, and `source.md` says why. Every value carries the mark CHOSEN and a short reason.

Units:

- One distillation column with one feed and a total condenser. The overhead is drawn as condenser, reflux drum, pump, then the split into reflux and distillate. A reboiler.
- Around it: a feed pump, a feed heater on steam, a product pump on a saturated liquid, two product coolers.
- One cooler outlet lies above the cooling-water limit of the screening estimate and one lies below it (section 3, from the template's rows).

Choices C-R makes, each stated in `source.md`:

- The mixture: three or more paraffins with five to seven carbon atoms, at least one of them a branched isomer. The property package is Peng-Robinson.
- The key components, chosen so that the DEFAULT stage rule of `case_basis` gives a count well inside its declared range.
- Units of measure on the drawing: at least one pressure unit other than kPa and at least one flow unit other than kmol/h, chosen among those `ANSWERS_FORMAT.md` lists.
- The composition basis of the feed (mole or mass), stated.
- The comparison-only quantities the drawing prints on purpose: at least two, chosen among a duty, a power, a reflux flow, a boil-up flow and the flow of a product other than the target product. They are rough hand values and are classed comparison only in `source.json`. The class filter of RULES.md rule 16 must drop them.
- What else the drawing prints: the feed's flow, temperature and pressure; temperatures and pressures at units; some pressure drops written beside pressures.
- The product, its purity, and a printed flow of that product. The flow is used only as the production target of the workbook (FREEZE.md rule 6a). In `source.json` its line is classed "production target" (`ANSWERS_FORMAT.md`); it never enters `answers.json`, and the class filter must drop it from the drawing reading, so that this drop is rehearsed too.

Not printed on the drawing: component names, the stage count, the feed stage.

In the answer sheet, from lines of `source.json` that are marked as the user's reading and are not on the drawing: the components by HYSYS library name, the feed composition on the stated basis and the package. The product and its purity come from their printed lines. The stage count and the feed stage are "not given".

Two renderings from one source: a clean one, and a degraded one (lower resolution, compression artefacts, a slight rotation, generic tags) that stands in for a scanned figure.

The hand check in `source.md`, before any HYSYS run:

- The feed is liquid at the pump inlet.
- The condenser can run on cooling water: the distillate's bubble point at the top pressure clears the template's cooling-water rows by `dT_min_C`. If not, raise the column pressure.
- The reboiler and the feed heater can run on the template's steam rows: the bottoms' bubble point at the bottom pressure stays below a steam supply by `dT_min_C`.
- The product pump takes a saturated liquid.
- One cooler outlet is above the cooling-water limit and the other below it.
- The purity is reachable inside the declared stage range.

Vapour pressures for the check come from a handbook, cited by book, table and page. The workbook's feed has no price row (only the sheet `run` is filled), so the approved rule for a feed without a price row is exercised too.

The case takes nothing from a publication. The freeze rule on development cases holds; the advising session checks it when it adds the row to the table "Development cases".

## 5. Steps in order

Each step ends with its tests green on the stand-in, a commit, a push and an updated progress note. Hours are session hours; HYSYS run times are given apart. Run folders are `runs\c_*` on machine C.

| Step | When | Hours | What |
|---|---|---|---|
| 0 | Wed 2 Dec 09:00 | 0.25 | Branch and note |
| 1 | Wed morning | 1 to 1.5 | Oracle 3's source sheet, answer sheet, workbook |
| 2 | Wed morning | 1 to 1.5 | `draw_oracle3.py`, both renderings |
| 3 | Wed midday | 0.5 | The fork's record of both renderings, no HYSYS |
| 4 | Wed early afternoon | 1.5, run 0.25 | Probe 21a |
| 5 | Wed afternoon | run 0.2 to 0.5 | The fork build of the clean rendering |
| 6 | written Wed afternoon; run after merge 1 | 1.5, run 0.5 | Probe 21b |
| 7 | Wed evening to Thu | 2 to 3 | `run_case.py` and `status.py` on the stand-in |
| 8 | Thu 3 Dec | run 0.1 to 0.7 each | D0 and the spec loop on Oracle 3 |
| 9 | Thu night or Fri morning | 0.5, run 0.3 | Dry-run gap list, one small search |
| 10 | Fri 4 Dec after merge 2 | run 1.5 to 3 | End to end, search of 30 |
| 11 | Fri after `rc1` | run up to 5 | The rehearsal of record |
| 12 | Sat 5, Sun 6 | on request | Fix checks on Oracle 3 |

Step 0. Branch and note. `git fetch`, then `git switch -c sprint/c-r-rehearsal origin/sprint/dec7` in the main checkout (or switch to it if it exists, then `git pull --ff-only`). Create `progress\C-R.md` with the sections of RULES.md section 7. Read the amendments and `ANSWERS_FORMAT.md`. Test: none. Push. Done when: the branch is on origin and the note names the working folder.

Step 1. Oracle 3's inputs. Choose inside each class of section 4. Write `source.md` (every value CHOSEN, with its reason and the hand check), `source.json` and `answers.json` in the format of `ANSWERS_FORMAT.md`. Make the workbook with `python -m sketch2sim.optim.settings new docs\optimization\sprint\dev_cases\oracle3\setting_oracle3.xlsx`, fill only the sheet `run`, then `python -m sketch2sim.optim.settings check` on it (exit 0). Test in `test_draw_oracle3.py`: both JSON files load and carry the fields of `ANSWERS_FORMAT.md`; every value of `source.json` has a class; every answer that is not DEFAULT points to a specification line of `source.json`; the production-target line is not in `answers.json`; no component name appears among the printed labels. Done when: the files are pushed and the card for Haochen (question 1, section 12) is at the top of the note.

Step 2. The drawing. `tools\sprint\draw_oracle3.py`: Pillow, deterministic, no model call. It reads every label and value from `source.json` and holds none itself. It draws `oracle3_clean.png` and `oracle3_degraded.png` and writes `drawing.json` (the SHA-256 of `source.json`, of the script and of both images; the image sizes; the degradation settings, fixed in the script). Look at both images with the Read tool. Test: on a small synthetic source, two runs give the same hashes, and `drawing.json` matches the files. Done when: both images are pushed and look right to the eye.

Step 3. The fork's record, without HYSYS, for each rendering: `python -m sketch2sim.pipeline <png> --no-execute --output-dir runs\c_oracle3_ir_<n> --log-dir runs\c_oracle3_ir_<n>\logs`, under a 20-minute wall deadline. Only after Haochen has approved the source sheet and both images (question 1) and Oracle 3's row in the table "Development cases" of FREEZE.md holds the drawing hashes: a development case is entered there before its first run. Until then go on with steps 4, 6 and 7. These are paid model calls (approved, section 10); count them in the note. Summarise in `REHEARSALS.md`: the unit list (`step3_extraction.json`), the column's feeds after folding (`step4C_splitting_points_normalized.json`), what the reader made of the pressure-drop labels and of the comparison-only values, and whether `hysys_combined_latest.py` writes any comparison-only value. Note also whether `--no-execute` ran with no HYSYS open. Test: none. Done when: two rows in `REHEARSALS.md`, and any finding that concerns B-S1 is a request in the note.

Step 4. Probe 21a: written, green on the stand-in, one review agent, then run (section 7). Each part on its own case: a new case the probe adds (`SimulationCases.Add`, a fluid package with a few components of Oracle 3's own mixture and Peng-Robinson, as the frozen pattern does) or a copy in the run folder; never a protected file.

- (a) The package names of the method scope written as D0 writes them, and the exact string each reads back. At least the spelling the fork's script writes ("PengRob") and "Peng-Robinson".
- (b) The component swap the way D0 does it: `completion_exec.change_basis` with Oracle 3's library names, and once with one name that does not exist, to record the error class.
- (c) A molecular-weight read and a normal-boiling-point read of a component.
- (d) One mass-flow write on a feed stream, recorded only.

Test in `test_c_r_probe21.py`: each part logs before and after, keeps its deadline, refuses a protected path, a path under `C:\work\test sets` and a path under `runs\c_test*`. Done when: the log is in `results\probe21a_<stamp>.jsonl`, the script is frozen, and the request to B-S1 (the P21 entries and the package alias) is in the note by Wednesday evening.

Step 5. The fork build of the clean rendering on HYSYS: the same command as step 3 without `--no-execute`, into `runs\c_oracle3_fork_<n>`, with a process census before and after (section 7). The condition of step 3 holds here too. Done when: an `.hsc` exists in the run folder and the run has its row in `REHEARSALS.md`.

Step 6. Probe 21b. Written and reviewed on Wednesday afternoon; run after merge 1 from the re-cut branch `sprint/c-r-rehearsal-r2` (cut from the merged `sprint/dec7`, so it holds `case_basis`). If merge 1 is late, the run moves to Thursday morning. On a copy of step 5's build:

- (e) The column's feeds after the fork's folding, read with `read_case`.
- (f) The total condenser: the condenser-type write, the two column specifications created the way D0 creates them, a start on reflux ratio and distillate rate, then the switch to purity and recovery.
- (g) The column at four stage counts spread over the DEFAULT stage range that `case_basis` declares, each started from `case_basis.default_reflux`, with the time per release at the iteration cap of the B-S1 brief (cap 1000, release deadline 120 s). Out of it: a proposed general rule for the release deadline by stage count.

Test: as step 4, in the same test file. Done when: the log is in `results\probe21b_<stamp>.jsonl`, the script is frozen, the requests to B-S1 (P21 entries; the deadline rule by Thursday 12:00) and to B-S2 (what `default_reflux` gave) are in the note.

Step 7. `run_case.py` and `status.py` (section 6), on the stand-in. Tests in `test_run_case.py` and `test_status.py` with `--fake` (stand-in child commands from `c_r_helpers.py`): stages run in order; the first exit code that is not zero stops the chain and writes both stop records; a stage that passes its deadline is stopped; a fork stage that exits 0 without an `.hsc` is a stop; the census logic ends only a PID that is new in the second census (with `FakeProcessTable`); a test run with a hash mismatch never starts a stage; with `--kind test`, `--stop-after` other than `loop` is refused; the source sheet is passed to no child command; `stop_record_public.json` holds no number; `prompt_audit.txt` finds a planted comparison value and a planted production-target value, and names each by its line id only. One review agent before the first HYSYS use. Done when: both scripts are pushed with green tests and their `--help` text lists every flag, file and exit code.

Step 8. Oracle 3 through D0, then the spec loop, at a pushed B-S1 commit that holds the real `case_basis` (not a stub). Run from the main checkout, detached at that commit (RULES.md section 6); copy the inputs to `runs\c_oracle3_inputs` first; record the commit and `git status`. Use `run_case.py --kind development --stop-after loop` once it exists, else B-S1's command stage by stage. One row in `REHEARSALS.md` per run; each stop is a request to its owner. Return the checkout to the branch afterwards. Done when: at least one run reached L2, or every stop is a request with its owner's answer pending.

Step 9. On Oracle 3's accepted base folder: `run_search --dry-run` and the list of objective gaps it names; then one search with a budget of 10 at most. Done when: the gap list is in `REHEARSALS.md` and each gap is a request.

Step 10. After merge 2 (Friday 15:00): Oracle 3 end to end by `run_case.py`, search of 30, agents on, F1/F2, A3. Requests to owners by 19:00. Done when: the run's row in `REHEARSALS.md` names the level reached.

Step 11. After `rc1` (Friday 21:00): the rehearsal of record from `rc1`, one launch, with the new-case search profile of FREEZE.md: `--solve-budget 80 --morris-r 4 --backbone-evals 15 --seed 1 --deadline-min 300 --agents on`, plus `--live-llm` if question 2 is answered yes. Run folder `runs\c_oracle3_rc1`. Done when: its row in `REHEARSALS.md` names `rc1`, the level and the outcome. Between `rc1` and the tag, every failure found here is a request and a row.

Step 12. Saturday and Sunday, on request: the check of a general fix on Oracle 3, only when no test attempt holds machine C's HYSYS (no `HYSYS_IN_USE_*.md` in `logs\notes_C`) and no attempt runs from the main checkout. From the tag the main checkout is for runs only; it returns to the commit it was on. A fix to C-R's own scripts after the tag follows the freeze rule on general changes and is written in the worktree folder `C:\work\wt_C-R`.

Cut first when late: step 9's search; then the stage counts of (g) beyond the first two; then the HYSYS build of the degraded rendering (never planned beyond its record without HYSYS). If C-R falls behind, `run_case.py` comes first: the overnight rehearsals and both tests depend on it.

## 6. The chain command and the status page

`tools\sprint\run_case.py`:

- One launch runs, in order: the checks, the fork build, D0, the spec loop, the search (A1, Morris, A2, the four phases), F1/F2, A3, the prompt audit, and the level reached.
- It calls the existing commands as child processes, each with its deadline, and stops at the first exit code that is not zero. It imports no stage of the pipeline. Its one import from `sketch2sim` is `sketch2sim.optim.hysys.processes` (`census`, `WindowsProcessTable` and its identity-checked `kill`), so that it never writes a process killer of its own.
- Stages and their commands: the fork and D0 and the loop through B-S1's command (`--stage fork`, `--stage d0`, `--stage loop`); the search through `run_search` (`--dry-run` first, then the search with `--arm engine` and the flags passed through); the workbook check through `python -m sketch2sim.optim.settings check`.
- Flags: `--kind development|test`, `--case`, `--image`, `--workbook`, `--answers`, `--source-sheet` (required for a test), `--run-folder`, `--marker`, `--solve-budget`, `--morris-r`, `--backbone-evals`, `--seed`, `--deadline-min`, `--agents`, `--live-llm`, `--fake` (stand-in children), and `--stop-after <stage>`: any stage for a development case; for a test only `--stop-after loop`, used when FREEZE.md's literal command line holds it (the base-case attempts of checkpoint 1, RULES.md section 1).
- Deadlines: the wall deadlines of section 7's table per stage (fork 45 min, D0 20 min, spec loop 40 min); the search gets the profile's 4 hours or what is left of `--deadline-min` after a reserve of 15 minutes for the audit, whichever is shorter, and the log says which.
- Checks before the first stage. For a test: `freeze_check.txt` (every given file found in the case's tables of FREEZE.md and the answer sheet, by SHA-256; the commit; `git status`; the machine; the HYSYS build) and `answer_check.txt` (every answer is a specification line of the source sheet or a DEFAULT row; the workbook loads). For a development case the same checks run against its own `drawing.json` and `source.json`. A mismatch: no stage starts.
- The source sheet is read only by these checks and by the prompt audit. It is never passed to a child command and never copied into a stage's folder (FREEZE.md rule 17).
- Around each stage that can start HYSYS it takes a process census before and after. It may end only an AspenHysys.exe whose process id is new in its own second census, that is, one its own stage started; it ends it by that recorded id and start time, logs it, and never touches any other process. It sets `S2S_HYSYS_KEEP_OPEN=0` for the fork stage.
- A fork stage that exits 0 without an `.hsc` in its output folder is a stop.
- It writes one line per stage to `status.jsonl`: stage, start, end, exit code, deadline. No value of the case.
- On a stop it writes `stop_record.json` (everything) and `stop_record_public.json` (stage, error class, code file and line; no message text and no number).
- After the last stage it searches every logged prompt and the fork's script for every value of the source sheet classed comparison only or production target, and writes `prompt_audit.txt`. The file names a hit by the id of the source-sheet line, never by its value (FREEZE.md rule 18).
- It writes `level.json`: the level of RULES.md section 2.1 that the evidence files show.
- It holds no path, name or value of any case.

`tools\sprint\status.py`: one screen for all machines. After `git fetch` it shows, per stream branch on origin, the last commit and its time, the "Next step" line of its progress note and every request addressed to a named stream; with `--run <run folder>`, the stage lines of that folder's `status.jsonl`. It writes nothing.

## 7. HYSYS use (machine C only)

The light gate, every time:

1. `git fetch`; the working folder is on the branch, or detached at the commit, that the run names.
2. SHA-256 of `tools\hysys_probes\results\probe11_cs4_oracle.hsc` and `probe16_cs4_oracle.hsc` equal to the values in RULES.md section 5. A mismatch: stop and ask.
3. The inputs of the run are development files of this stream. No file under `C:\work\test sets` is named anywhere in the command.
4. No `HYSYS_IN_USE_*.md` in `logs\notes_C`. Write the marker `logs\notes_C\HYSYS_IN_USE_C-R.md`: stream, account, command, start time, deadline, input copy.
5. `HysysSession.start()` checks by itself. Before a stage that lets the fork's pipeline start HYSYS: `census(WindowsProcessTable())`, go on only when `may_start` is true, record the process ids.
6. Work on a copy in the run folder. Never open a protected file.
7. A wall deadline on every run (table below) and a deadline on every release.
8. After: HYSYS ended (the session's own, or one that a stage of this run started, by its recorded id); the protected hashes again; the marker removed; the run and its outcome in `REHEARSALS.md` and the progress note; commit and push.

| Run | When | Input | Wall deadline |
|---|---|---|---|
| Fork record, no HYSYS (each rendering) | Wed midday | the PNG | 20 min |
| Probe 21a | Wed early afternoon | new cases the probe makes | 30 min |
| Fork build of the clean rendering | Wed afternoon | the clean PNG | 45 min |
| Probe 21b | after merge 1 | copy of the fork build | 45 min |
| D0 on Oracle 3 | Thu | copy of the fork build | 20 min |
| Spec loop on Oracle 3, each run | Thu | D0's completed copy | 40 min |
| Dry run and search of 10 | Thu night or Fri morning | Oracle 3's base folder | 1 h |
| End to end, search of 30 | Fri after merge 2 | the clean PNG | 3 h |
| The rehearsal of record | Fri night from `rc1` | the clean PNG | 5 h |

Run folders: `c_oracle3_ir_<n>`, `c_oracle3_inputs`, `c_oracle3_fork_<n>`, `c_probe21a_<id>`, `c_probe21b_<id>`, `c_oracle3_<n>`, `c_oracle3_rc1`.

If C-R moves to machine B (PLAN.md, "Three machines"): the marker is `logs\notes_B\HYSYS_IN_USE_C-R.md`, the run folders are `runs\new_oracle3_*`, and the working folders are those of RULES.md section 6. The advising session writes the start prompt for that case.

## 8. What is logged

In every run folder, and summarised in `REHEARSALS.md` and the progress note:

- the commit, `git status`, the input hashes, the run id, the wall time, HYSYS restarts, the protected hashes before and after, the marker times;
- the census before and after each stage that can start HYSYS, and every process the chain ended, with its id and start time;
- the count of paid model calls (from each `llm_calls.jsonl`);
- per stage: exit code, deadline, time; on a stop both stop records;
- `prompt_audit.txt`, `dropped_drawing_values.json` (written by B-S1's code), `level.json`.

A row of `REHEARSALS.md`: date, case, machine, commit, kind of run, stage reached, level, failure (error class, file, line), change made and its owner, run folder. A section "Requests" below the table lists each request with the stream it is addressed to.

## 9. Interfaces to the other streams

- B-S1 (machine B): C-R runs its command and `d0_driver`. Requests to B-S1: the P21 registry entries and the package alias from probe 21a (Wednesday evening); the release-deadline rule from probe 21b (Thursday 12:00); every stop of Oracle 3 in D0 or the spec loop. B-S1 adds P21 entries; C-R never edits the registry.
- B-S2 (machine B): `case_basis` and the harness. Requests: what `default_stages` and `default_reflux` gave on Oracle 3 and how the column behaved from that start.
- A-S1 (machine A): `run_search`. C-R needs `--variables` optional with `--agents on` and `hv_frame.json` from the base row (amendment 3) before step 10. Gaps from the dry run go to A-S1.
- A-S2 (machine A): the screening estimate. Oracle 3's cold cooler takes the refrigeration row and its feed has no price row; both flags must show in the ledger. A missing flag is a request.
- The reader of test attempts: reads what `run_case.py` writes (`status.jsonl`, `freeze_check.txt`, `answer_check.txt`, `prompt_audit.txt`, `level.json`, `stop_record_public.json`). Their names and formats are in `run_case.py --help` and do not change after the tag.
- The advising session: adds Oracle 3's row to FREEZE.md's table "Development cases"; writes the SHA-256 of `run_case.py` and the literal command lines into FREEZE.md from its `--help`.
- Requests travel through git only (RULES.md section 7): at the start of every step, `git fetch` and read the requests addressed to C-R in the other branches' progress notes.

## 10. Decisions received (1 December 2026)

- The cost rules of amendment 1: stainless steel above 400 C; equal units in parallel above a cost curve's range; hypervolume margin 0.5; a point that cannot be sized is a failed point and is reported.
- A feed with no price row is left out of OpEx in the screening scope, flagged, the same at every point; a price row applies only to a stream named as a purchased feed.
- A cooler or condenser that cooling water cannot serve is priced from the template's refrigeration row and flagged, never refused.
- C-R may run the fork's paid model calls for Oracle 3 without asking each time. It counts them in its note.
- The chain command may end the AspenHysys.exe process that it started itself, by its recorded process id, and never any other process.
- The Thursday rule: if the cs4 front exists on Thursday night but the crop is late, the tests keep their full run if the crop or Oracle 3 reaches L2 by Friday 15:00; otherwise they become base-case attempts.
- No reactor case this week. Test 3 is "not attempted" unless a clean case is frozen later.

## 11. Progress note and resume

Path: `docs\optimization\sprint\progress\C-R.md`. Sections as RULES.md section 7: Working folder and branch; Done (step, commit); Next step; HYSYS runs (folder, hashes before and after, outcome); Decisions received; Requests to other streams (each addressed to one stream by name); Questions for Haochen; Resume prompt. Also the count of paid model calls. Commit and push it after every step.

Resume prompt (paste into a new account on machine C):

```
You continue sprint work stream C-R on machine C, in the working folder that progress/C-R.md names.
Read docs/optimization/sprint/RULES.md, briefs/BRIEF_C-R_rehearsal.md, briefs/AMENDMENTS.md and progress/C-R.md in full.
git fetch; stay on sprint/c-r-rehearsal (or the re-cut branch progress/C-R.md names) in that folder (never switch to a branch that a worktree folder holds); git pull --ff-only.
Read the requests addressed to C-R in the other branches' progress notes and in REHEARSALS.md.
Do the next step named in the progress note, editing only files your stream owns.
Commit and push after each step and update the progress note. HYSYS only under the light gate.
```

## 12. Review and questions

Review:

- One review agent for each piece that starts HYSYS, before its first HYSYS use: probe 21a, probe 21b, `run_case.py`. Fix once and move on; record findings and fixes in the note. After the review a probe starts without waiting for Haochen.
- Before each push: `FORK\.venv\Scripts\python.exe -m pytest tests\optim\test_draw_oracle3.py tests\optim\test_c_r_probe21.py tests\optim\test_run_case.py tests\optim\test_status.py -q`.

Questions for Haochen (write each at the top of the note and go on with what does not depend on it):

1. Oracle 3's source sheet and its two images: approve them, so that the row in "Development cases" can be completed before the first run of the fork on Oracle 3 (step 3). Steps 3 and 5 wait for this; steps 4, 6 and 7 do not.
2. The approval of decision D3 covers the fork's paid calls. May the agents' live model calls (`--live-llm`) in steps 10 and 11 also run without asking each time? Without it those runs use the agents' fallbacks, and the rehearsal of record differs from the test command in that flag.

## 13. Stop and ask Haochen

- A protected-file hash differs, or a marker of another run is in `logs\notes_C`.
- An AspenHysys.exe runs that no stage of this run started, or the census cannot be read.
- `run_case.py` would have to end a process it did not start.
- D0 refuses Oracle 3's package string and B-S1 cannot solve it with an alias: a change in the frozen `completion_exec.py` is Haochen's decision.
- A fix would need a change in a file C-R does not own and the owner cannot make it before the next merge.
- Anything would bring a test file, a test run folder or a value of a test into C-R's work.
