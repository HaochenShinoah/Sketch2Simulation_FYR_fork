# B-S1 progress (the spec loop: from a new drawing to a converged base case)

## Questions for Haochen

1. **Approve the crop's answer sheet (brief step 2; needed before the first spec-loop run on the crop).** `docs\optimization\sprint\oracle2\answers.json`, version 1, status draft, 26 entries; each entry and its textbook line are listed in `docs\optimization\sprint\oracle2\SOURCE_NOTES.md` (table "The draft answer sheet"). Please confirm each value or correct it, and check by hand in HYSYS: the component names Hydrogen, Methane, Benzene, Toluene and the package name SRK. Three readings of B-S1's need your word: (a) Turton's pressures are read as absolute; (b) the stage count 25 and feed stage 12 come from decision 15 (3) (42 trays and feed tray 20 at the efficiency 0.6 of Problem 13.7); (c) the condenser is partial (V-104's vent, stream 19). On your yes, B-S1 sets status `confirmed` and records the date and time here.
3. **A stage count answered "not given" (for a later case; the crop gives its count).** D0 must resize the column before anything upstream is solved, and `case_basis.default_stages` needs the light key's mole fraction in the column feed, which is not known before a solve. Today `d0_driver` stops such a case by name (`StageInputsMissing`, with `questions.json`) unless the caller passes the inputs. Proposed, for your word: D0 resizes to a provisional count from `default_stages` with the feed fraction taken from the answer sheet's feed (the light and heavy key's share of the feed, a DEFAULT reading), and the spec loop re-runs `default_stages` once on the solved column feed and resizes before the final specifications (`tray_section.NumberOfTrays.put` is verified). Nothing is built for it until you answer.
2. **The brief's pointer to Appendix B (for your information; nothing waits on it).** The HDA tables are in chapter 1 of the 4th edition (Figure 1.5, Tables 1.5 and 1.7) and Turton's simulation inputs in Table 13.1 (section 13.5); Appendix B is on the book's CD and holds other processes. The sheet cites those pages. Following the brief, every stream-table value other than the feed's is classed comparison only for the crop; temperatures and pressures of the figure, of Table 13.1 and of Table 1.7 are classed specification (FREEZE.md rule 5).

## Working folder and branch

- Branch: `sprint/b-s1-spec-loop`, cut from the head of `origin/sprint/dec7` at 22ec6ac (amendment 8). Upstream: `origin/sprint/b-s1-spec-loop`.
- Machine A, until Wednesday 2 December, about 14:00 (amendment 8, item 1): working folder `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\b-s1-spec-loop-4de3e3` (a worktree folder the app made for this session; it holds the branch). Python: `C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe`, run from inside that folder; `import sketch2sim` resolves to `<working folder>\sketch2sim\__init__.py` (checked 1 Dec, about 23:50).
- Machine B, from Wednesday about 14:00: working folder the main checkout `C:\work\Sketch2Simulation_FYR_fork` (RULES.md section 6). The first time there: `git fetch`, then `git switch sprint/b-s1-spec-loop` (it creates the local branch from origin), then `git pull --ff-only`. Machine A's worktree folder is then left alone (nothing is committed there again).
- Git-ignored inputs, read where they lie in machine A's main checkout and copied before any use that could change them, never committed: the textbook PDF `docs\optimization\Turton's Fourth Edition.pdf`; the cs4 base folder `runs\m1_cs4\d1\20261130T202437Z-d2037d` (run 6); the protected `tools\hysys_probes\results\probe16_cs4_oracle.hsc` (read never; copied only by a light-gated run). `tools\hysys_probes\results\probe16_cs4_oracle.json` is tracked in git and is read only by `compare_oracle2.py`.

## Next step

1. Step 6 on the stand-in: `spec_loop\writer.py` (`write_held`: every write of a set of checked proposals inside the solver hold, each logged, a COM error on one write recorded without stopping the others, the release under its deadline; the column's template writes the condenser-temperature specification as a third one when the condenser is partial) and `spec_loop\status.py` (`make_lookup`, `read_status` -> `UnsolvedReport`), tested on `FakeSpecFlowsheet`. Then step 7 (`values_agent.py`: the reader call, the class filter with `dropped_drawing_values.json`, the filler without image, on a fake harness with B-S2's `run_agent` signature), step 8 (`loop.py`, `accept.py`, the export with A-S1's `plain_base`, read at its branch head).
2. Probe 20 is ready to run (its review is fixed). Its command, now with `--account`, is under "HYSYS runs". On machine A only under the conditions of "Decisions received" (start before 12:00 on Wednesday); otherwise on machine B.
3. The real runs (fork build, D0 on the crop) wait for machine B and Haochen's word: the fork's build makes paid model calls and needs the key file. The d0 stage's command needs `--deadline-min 46`: D0's step bounds (run 2's) and the session's start and quit add up to 45.5 minutes; D0 on the crop is expected to take about 5 (the brief's table says 20 minutes as the wall deadline).

## Done

| Step | What | Tests | Commit |
|---|---|---|---|
| 0 | Branch `sprint/b-s1-spec-loop`, this note | none | c8839a5 |
| 5 | `spec_loop\templates.py` (slots per HYSYS type: feed, heater, cooler, pump, compressor, valve, flash drum, mixer, tee, distillation; registry member, unit, range, DEFAULT row, group; the valve's own pressure drop waits for probe 20; a partial condenser keeps a condenser-temperature specification beside every pair; the start pair D = F z / x_D with the reflux from `case_basis.default_reflux`; the release deadline and the column cap from `defaults.csv`), `spec_loop\defaults.csv` (every row DEFAULT with its source: Turton 4th ed. Table 11.11 rule 5, PDF page 386, for exchanger drops, 20 kPa; HYSYS's own pump and compressor efficiencies kept, no value written, with Turton Tables 11.9 and 11.10 named; no drop in flash drums, condenser and reboiler; the brief's 120 s release deadline and caps 1000 and 10000 until probe 21b), `spec_loop\proposals.py` (`Proposal`, `check_proposal`); the crop's draft sheet gains V-104's printed temperature (112 °C) as the condenser temperature (26 entries, still version 1, draft) | `test_spec_loop_templates.py`: 11 passed | 61d4b1a |
| 1 | The crop: `tools\sprint\crop_oracle2.py` (checks the drawing's SHA-256, paints three white rectangles, crops, saves PNG with no resizing; `--verify` recomputes and compares), `docs\optimization\sprint\oracle2\cs4_separation.png` and `crop.json`, `tests\optim\test_crop_oracle2.py` | `test_crop_oracle2.py`: 10 passed | a9422dd |
| 9a | `sketch2sim\optim\spec_loop\d0_driver.py`: the fork's generated script read by code (`ast`; units with their HYSYS types, streams, connections, column feeds and products, any value the build wrote), D0's arguments from it and the answer sheet (package alias table; the sheet's components in full; per column D0's two specs on the product component, drawn on the column product the product stream comes from; stages answered, or `case_basis.default_stages` logged DEFAULT; utilities by the DEFAULT rule `utility_by_temperature`, built only from the settings workbook's utility rows and `sizing.dT_min_C`, the outlet end of A-S2's costing rule), named stops with `questions.json` (unknown package, two column feeds, fired heater or reactor, no utility, no stage inputs); `tests\optim\b_s1_helpers.py` (a crop-shaped stand-in fork build, its IR and D0 inventory, the `case_basis` stub with C-CB's signatures read at 05f3e06) | `test_spec_loop_d0_driver.py`: 18 passed, D0's own `check_arguments` passes on the crop's arguments | 017be24 |
| 9b | `sketch2sim\optim\spec_loop\__main__.py`: the command with `--case --image --answers --settings --run-folder --marker --deadline-min --stage --fake`; `command.jsonl` and `spec_loop_log.jsonl` in the run folder; the light gate around a HYSYS stage; stage `fork` (the fork's pipeline with a process census before and after; a HYSYS left behind is recorded, never ended, exit 9); stage `d0` (d0_driver, then `completion_run.run_d0` with run 2's step bounds); stage `loop` not built (exit 10); `--fake` only under the stand-in tests | `test_spec_loop_command.py`: 8 passed: `--stage d0 --fake` runs end to end on `StandinHysys` holding the crop-shaped build (D0's preflight passes, `d0_record.json` written); a fake run writes only into its folder; the marker is written and removed. With the stream's other tests and `test_completion_run.py`, `test_fake_hysys.py`: 428 passed | 670bbd4 |
| 3 | Probe 20 written, not run: `tools\hysys_probes\hysys_b_s1_probe20.py` (parts a to f; g not run: run 6 has no conversion reactor), the stand-in `tests\optim\fake_spec_flowsheet.py` (`FakeSpecFlowsheet`, on `fake_hysys.py`'s classes, which it does not edit), `tests\optim\test_spec_loop_probe20.py`. One review agent (2 Dec, 02:05 to about 05:15) found 3 blockers, fixed once: (1) the wall deadline was only checked between parts: now a watchdog at the wall kills only the session's own process (never a pending start), hashes the protected cases, writes `probe20_gate.json`, removes the marker only when no own HYSYS remains, and ends the probe; the parts end 4 minutes before it, and a restart happens only when a start, a reopen and one part still fit; (2) each alternative member was written in the same hold as the Erase before it (probe 10 saw such writes refused until a release): now each member is tried on a unit of its own (3 valves, 2 heaters, 2 pumps, 2 compressors); (3) part (d) switched off all active specifications, leaving run 6's partial-condenser T-101 one short: now only D0's two types are switched off and the condenser temperature stays on, with the degrees of freedom read after the release. Also fixed: a failed start or restart is a non-zero exit; the case is closed unsaved before the Quit; every kill is logged and later calls marked `after_kill`; part (e) counts a name only when it reads a finite number other than -32767; the marker's path must be absolute and the marker names the account (`--account`); an OS error after the marker removes it; the start pair is used only above zero; `IsSolving` is read after every release. The finding on the partial condenser also changed the templates (a third specification) and the crop's sheet (V-104's temperature) | `test_spec_loop_probe20.py`: 16 passed (the wall watchdog, a release deadline, a gate failure after the marker and a start error now tested); the stream's tests with `test_fake_hysys.py` and `test_hysys_com_facts.py`: 294 passed | 84c3a2f, fixes in this commit |
| 2 | The crop's source sheet `oracle2\source.json` (177 lines from Turton 4th ed.: Figure 1.5, Tables 1.5, 1.7 and 13.1, Example 13.2, section 13.5, Problem 13.7) and draft answer sheet `oracle2\answers.json` (version 1, status draft, 25 entries; approval question 1 above), `oracle2\SOURCE_NOTES.md`; the format check `sketch2sim\optim\spec_loop\answers.py` (`load_answers` with named errors `UnitNotAllowed`, `MissingSource`, `ComparisonOnly`, `BadBasis`, `BadLocation`, `BadValue`, `BadDefaultRow`; `check_against_source`, checks 1 to 6 of ANSWERS_FORMAT.md) | `test_spec_loop_answers.py`: 22 passed | baf15a4 |

## HYSYS runs

None so far.

Probe 20, planned: on machine A on Wednesday 2 December only if A-S1's note at its branch head records that its one cs4 evaluation of that morning is finished, no `logs\notes_A\HYSYS_IN_USE_*.md` exists, the start is before 12:00 and the review's fixes are pushed; otherwise on machine B. The script checks the protected hashes before and after, run 6's base hash before the copy, writes and removes the marker, and keeps a 30-minute wall deadline. Command on machine A, from this worktree folder (the run folder, the base and the protected cases are found in the main checkout):

```
C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe tools\hysys_probes\hysys_b_s1_probe20.py --marker C:\work\Sketch2Simulation_FYR_fork\logs\notes_A\HYSYS_IN_USE_B-S1.md --account <the account's name>
```

On machine B, from the main checkout: the same with `--marker C:\work\Sketch2Simulation_FYR_fork\logs\notes_B\HYSYS_IN_USE_B-S1.md`. After the run: commit the log `tools\hysys_probes\results\probe20_<stamp>.jsonl`, freeze the script, then the P20 registry entries, facts section 31 and the appendix (brief step 4).

Protected hashes expected on every machine (RULES.md section 5): probe11 `e53fc107678c3ff87753acf06b2b65ff5dd0d1a6f9244fba43337fb9245b2b60`, probe16 `9d5ee289261abe28edbc5327f8cddb3e477fe4bc6bd982b27445c8744636d048`.

## Only on machine A

Nothing yet (no run folder, no probe result).

## Notes for the next account

- The crop's two coolers (E-102 and E-105, outlet 38 °C) take Refrigeration under the DEFAULT rule `utility_by_temperature`: the settings workbook's cooling water is supplied at 30 °C and `sizing.dT_min_C` is 10 K, so cooling water would need an outlet of at least 40 °C. A-S2's costing rule (`screening_sizing.utility_for_duty`) gives the same at each point. Turton cools both with cooling water. The rule is the workbook's; nothing is changed by hand. D0 writes the utility tag only; it is reported here so that a reader of the crop's OpEx is not surprised.
- D0 runs on a crop-shaped stand-in end to end (`--stage d0 --fake`): preflight P1 to P4 pass, the answer sheet's components are added and the others removed, the energy streams are added and tagged, the column is resized and gets its two specifications, the case is saved and `d0_record.json` written. The real crop build's shape is known only after the fork builds it.
- `case_basis.py` is on C-CB's branch (read at 05f3e06; merged at merge 1). Until B-S1 re-cuts after merge 1, `d0_driver` imports it only on the paths that need it (a mass feed, a stage count "not given"), and the tests use the stub in `tests\optim\b_s1_helpers.py`.

## Crop box

- Box `(491, 100, 1016, 573)` (left, top, right, bottom in source pixels of `images\cs4.png`, right and bottom exclusive), output 525 x 473 px, output SHA-256 `aa384c572fa7c4d5811529ddfae41d32550133ad9e8c32213f358632f58608d9` (from `crop.json`; this is the drawing hash for Oracle 2's row in FREEZE.md's table "Development cases").
- The brief's first box started at column 515, which cut the label "C-101A/B" (it starts at column 494). Column 491 is the first column of stream 9's horizontal run, so stream 9 enters at the left edge as the feed; stream 9's vertical stub under R-101 (columns 489-490) and stream 6 (to column 489) stay outside.
- White rectangles (source pixels): `(491, 250, 522, 371)` R-101 inside the box with its heads, the arrowhead of stream 6, the arrow of stream 7 into R-101 and the line of streams 5 and 7 above stream 9; `(491, 296, 535, 331)` diamond 7; `(491, 378, 527, 446)` the line of streams 5 and 7 below stream 9, the corner and line of stream 5, and the label R-101.
- Looked at with the Read tool: visible are C-101A/B with its label, E-102, V-102, V-103, E-103, T-101, E-104, V-104, P-102A/B, E-106, E-105, the diamonds 8 to 19, "Fuel Gas" and "Benzene"; not visible are the legend row, V-101, P-101A/B, E-101, H-101, R-101, "Toluene", "Hydrogen" and the diamonds 1 to 7. The compressor's discharge ends in its arrow to the left of its valve (the gas that leaves the section; no number is printed there), and stream 11 leaves at the left edge along the bottom.

## Rehearsals

None (FREEZE.md rule 13: one row per run of the complete command on the crop).

## Decisions received

- **Machine A first, then machine B** (Haochen's word, 1 December, about 23:35; amendment 8, items 1, 2 and 4): B-S1 started on machine A on 1 December, in its own worktree folder, with the steps that need no HYSYS and no live model call, and moves to machine B on Wednesday 2 December at about 14:00, where Haochen pastes the resume prompt of this note into a new session in machine B's main checkout. Probe 20 may run on HYSYS on machine A on Wednesday morning, once, if A-S1's note at its branch head records that its one cs4 evaluation of that morning is finished and no file `logs\notes_A\HYSYS_IN_USE_*.md` exists; it starts before 12:00 and ends by 12:30 (30-minute deadline), with the marker `logs\notes_A\HYSYS_IN_USE_B-S1.md` and a run folder `runs\new_*` in machine A's main checkout; otherwise it waits for machine B. No stream on machine A starts HYSYS between 13:00 and 15:00 on Wednesday. Up to six build sessions run on machine A's account tonight; if the weekly usage reaches about 80 %, B-S1 and C-CB pause first, at a step boundary. The fork's build of the crop needs paid model calls and the key file, which only Haochen copies: it waits for him.
- **Amendment 1** (cost rules; A-S2 and A-S1): received; nothing for B-S1.
- **Amendment 2** (test values stay out of builder-facing documents): received. This session has not read `FACTS.md` at all (its brief points to no section of it). From `FREEZE.md` it read the Status, the table "Development cases", the section "Search profile, order and commands", the rules of the freeze and their dated amendments; a listing of `FREEZE.md`'s headings showed the titles of its other sections, none of which was opened, and nothing of those titles is used. The app put the index of Claude's auto-memory for this repository into this session's context when it started (RULES.md rule 15 forbids reading those files); the session opened no memory file, writes none, and uses nothing of that index. The app also named a shared notes folder of the session group in the start message; it is the advising session's scratch folder (RULES.md rule 15): its file names were listed once, no file in it was read.
- **Amendment 3** (a new case through the cost estimate and the launcher): received; nothing to build for B-S1. The launcher takes `--solve-budget`, `--morris-r`, `--backbone-evals` and `--dry-run` (A-S1's note).
- **Amendment 4** (the input side of a new case; eleven changes to the brief): received. The answer sheet follows `ANSWERS_FORMAT.md`; no `components.py` (molecular weights from a probe-verified HYSYS read, else from the one whole published table of `case_basis`, else a named stop); step 9 before steps 5 to 8, with a stub of `case_basis` until the re-cut after merge 1; the template rules (total condenser when the fork's record shows no overhead vapour product; pump outlet member from probe 20; the column's start pair from code); release deadline and column cap by stage count (DEFAULT from probe 21b, brief values until then); `d0_driver` for a new case (package alias table, the sheet's components replace the fork's, a second column feed is a named stop with `questions.json`, mass feeds through `case_basis.mass_to_molar_feed`, "not given" stages through `case_basis.default_stages`, `physical.json` with `credited_stream_ids: []` and a material id per feed); the class filter of RULES.md rule 16 (reader call, filter in code, `dropped_drawing_values.json`, filler without image, acceptance refuses a dropped-class source, fork-built specs of a dropped class replaced or deactivated and the unit reset); repair-menu items only when fired before the tag; `--settings`, `--run-folder`, `--marker`; `run_search --dry-run` after `export_base`; P21 entries on C-R's request.
- **Amendment 5** (rules for every stream): received. Progress notes name a test by name and unit types only; requests travel through git; the resume prompt is RULES.md section 7's; handover pointers read as `PLAN.md` and `AMENDMENTS.md`.
- **Amendment 6** (the minimum target): received. B-S1's steps do not change; its requests to B-S2 wait until A1 to A3 are pushed, its requests to A-S1 wait behind A-S1's step 7; `case_basis.py` comes from stream C-CB.
- **Amendment 7** (Wednesday starts at 13:00): received. No stream on machine A starts HYSYS between 13:00 and 15:00 on Wednesday; merge 1b at about 21:30 brings C-CB's `case_basis.py` and B-S1's first pieces.
- **Amendment 8** (B-S1 and C-CB on machine A tonight): received; see the first item.

## Requests to other streams

None sent.

Requests addressed to B-S1 (read 1 Dec, about 23:50, at the branch heads of A-S1 c816e48, A-S2 1a8380c, A-S3 aaed692, A-S3's hook 2627489, B-S2 0d5e2c0; C-CB and C-R have no note yet):

- B-S2, `base_reads.json` keys (`column_spec|<column>/<spec name>|GoalValue|-` for a column specification's goal, `operation|<tee>|SplitsValue[<index>]|-` for a tee's split) and whether `spec_manifest.json` marks values `tunable` with a `variable_id`: accepted; built with `export_base` (step 8), and the answer on `tunable` is given there.
- B-S2, the reader call uses `agent="reader"`, the filler `agent="A1"` with A1's pin entry: accepted; built in `values_agent.py` (step 7).
- A-S1, the launcher's flags for searches on machine B (`--solve-budget`, `--optimizer`, `--marker logs\notes_B\HYSYS_IN_USE_B-S1.md`, `--costing strict` until A-S2's screening code is on this branch, `--run-folder runs\new_<case>_search_<n>`): noted, nothing to build; used at step 11.

## Resume prompt

On machine A (tonight, until Wednesday about 14:00):

```
You continue sprint work stream B-S1 on machine A, in the working folder that progress/B-S1.md names for machine A.
Read docs/optimization/sprint/RULES.md, briefs/BRIEF_B-S1_spec_loop.md, briefs/AMENDMENTS.md and progress/B-S1.md in full.
git fetch; stay on sprint/b-s1-spec-loop in that folder (never switch to a branch that a worktree folder holds); git pull --ff-only.
Read the requests addressed to B-S1 in the other branches' progress notes and in REHEARSALS.md.
Do the next step named in the progress note, editing only files your stream owns.
Commit and push after each step and update the progress note. HYSYS only under the light gate.
```

On machine B (from Wednesday about 14:00; Haochen pastes this one):

```
You continue sprint work stream B-S1 on machine B, in the working folder that progress/B-S1.md names for machine B (the main checkout).
Read docs/optimization/sprint/RULES.md, briefs/BRIEF_B-S1_spec_loop.md, briefs/AMENDMENTS.md and progress/B-S1.md in full.
git fetch; switch to sprint/b-s1-spec-loop in that folder if it is not checked out (never where a worktree folder holds it); git pull --ff-only.
Read the requests addressed to B-S1 in the other branches' progress notes and in REHEARSALS.md.
Do the next step named in the progress note, editing only files your stream owns.
Commit and push after each step and update the progress note. HYSYS only under the light gate.
```
