# Progress note: stream C-R, the rehearsal runner

## RESUME

- Machine: A until Wed 2 Dec about 13:00, in the worktree folder `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\c-r-rehearsal-9bb307`, branch `sprint/c-r-rehearsal`. From Wed 14:30: machine C, a fresh session in the main checkout `C:\work\Sketch2Simulation_FYR_fork` (resume prompt at the end of this note); the folder on machine A then stops pushing.
- Brief: `briefs/BRIEF_C-R_chain.md` (amendment 10), with the sections of `briefs/BRIEF_C-R_rehearsal.md` that its section 3 keeps. Read the plan documents with `git show origin/sprint/dec7:<path>`; this branch stays cut at 0a39ad4 (no re-cut needed: no merged code is used).
- Last commit: see `git log -1`; done in the new brief: task 0 (this commit).
- Exact next step: task 1, `tools/sprint/run_case.py` with the ten stages of `STRUCTURE.md` section 2 on stand-ins; then task 2 (one stand-in run through all ten stages, then one review agent); then task 5, parts 1 and 2 (`sketch2sim/optim/web_wrapper.py`; the plant, offline). All on stand-ins.
- Waits on whom: task 3 (the endpoint check) needs the key file on machine C (Haochen, Wed 13:30 to 15:00). Task 4 and Oracle 3's fork stage need Haochen's approval of Oracle 3 (question 1) and its row in FREEZE.md. `TEST_STOP_AFTER` changes only on Haochen's word (amendment 10.12, point 1). Task 5, points 3 and 4: Fri 12:00 on machine C; point 4 also waits for Haochen's decision on the section's feed (USER_SHEET.md section 7, point 6). Probes 21a and 21b are withdrawn.
- Not to start: HYSYS on machine A; task 3 before machine C; Oracle 3's fork stage before the approval.

Brief of 1 December (kept where the new brief says so): `docs/optimization/sprint/briefs/BRIEF_C-R_rehearsal.md`, read with `RULES.md`, every amendment in `briefs/AMENDMENTS.md` and `ANSWERS_FORMAT.md`.

## Questions for Haochen

1. **Oracle 3: approve the source sheet and both images** (brief, section 12, question 1). Step 3 (the fork's record of both renderings, without HYSYS) and step 5 (the fork build of the clean rendering) wait for this, and for Oracle 3's row in FREEZE.md's table "Development cases" with the drawing hashes. Step 3 also needs the key file in the folder it runs from; only you copy it (on machine A this worktree folder, or on machine C the main checkout). Steps 4, 6 and 7 do not wait. Files to look at, all in `docs/optimization/sprint/dev_cases/oracle3/`:
   - `source.md`: the source sheet, every value CHOSEN with its reason, and the hand check (sections 2 and 6);
   - `answers.json`: the answer sheet, version 1, status draft; its four component names (`n-Pentane`, `2-Mpentane`, `n-Hexane`, `n-Heptane`) are still to be checked by hand in the HYSYS component list before it is confirmed;
   - `setting_oracle3.xlsx`: only the sheet `run` filled;
   - `oracle3_clean.png` and `oracle3_degraded.png`: the two renderings; `drawing.json` holds their hashes.

   For the row of Oracle 3 in FREEZE.md's table "Development cases" (the advising session adds it): `source.json` SHA-256 `cc8c3c499acb93559075c873f27881f2235254de627405b5975e06be6c5512c6`; `oracle3_clean.png` `3e13eff878bedbb4c84b0d7c2a8968225274a1108e5fe8b6db62fd6c6f2476fe` (1600 x 1000); `oracle3_degraded.png` `65f890ffa3d6907cb5b9bc0af4b2a2ba4138de225151ae8ec97e64a82c13bc12` (1006 x 644); components n-pentane, 2-methylpentane, n-hexane, n-heptane; Peng-Robinson. A change asked at the approval changes these hashes; this line is then rewritten.
2. ~~Live agent calls on Oracle 3~~: answered by amendment 10, item 9 (live calls allowed on Oracle 3 without asking each time; at most 40 calls of `reader` and `builder` per run of the build stage).
3. **`TEST_STOP_AFTER`** (amendment 10.12, point 1): the `--stop-after` value of a base-case attempt of a test. Today `("loop",)`; `STRUCTURE.md` proposes `("dry_run",)`. The change is prepared behind the one constant, with its test, and is switched only after your word is recorded here under "Decisions received" and FREEZE.md holds the new line.

For the advising session (task 4 of the new brief): is Oracle 3's sheet re-written under `USER_SHEET.md` with the package `"not given"` (`USER_SHEET.md` section 7, point 5)? Until you answer, version 1 stays (it holds the package as the user's reading).

## Working folder and branch

- Machine A, from 2 December about 01:00 until the move: the worktree folder `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\c-r-rehearsal-9bb307` (made by the desktop app), branch `sprint/c-r-rehearsal`, cut at 0a39ad4 (the head of `sprint/dec7`). `import sketch2sim` resolves inside that folder. Nothing is edited, switched or committed in the main checkout of machine A or in another session's folder.
- Machine C, from Wednesday 2 December about 14:30: the main checkout `C:\work\Sketch2Simulation_FYR_fork`, the same branch (resume prompt below). From then on the folder on machine A does not push this branch.

## Done (step, commit)

| Step | What | Tests | Commit |
|---|---|---|---|
| 0 | Branch `sprint/c-r-rehearsal` cut at 0a39ad4 and pushed; this note | none | 9074efc |
| 1 | Oracle 3 designed: `source.md` (choices and hand check), `source.json` (with the block `drawing` that the drawing script reads), `answers.json` (version 1, draft), `setting_oracle3.xlsx` (sheet `run` only; `settings check` exit 0). Paraffins n-pentane, 2-methylpentane (branched, the heavy key), n-hexane, n-heptane; Peng-Robinson; product n-pentane at 99.0 mol % in the distillate; feed 10 t/h on a mass basis; the DEFAULT stage rule of `case_basis` gives 25 to 27 stages on these development values. Both sheets also pass B-S1's own format checks and `check_against_source` (run from a scratch copy of its `answers.py`, not imported) | `test_draw_oracle3.py`: 12 passed | f1b7267 |
| 2 | `tools/sprint/draw_oracle3.py`: reads every tag, name, stream label and printed text, and the layout, from the block `drawing` of `source.json` and holds none; Pillow's own font, so the same bytes on every machine with this venv. `oracle3_clean.png` (tags, legend), `oracle3_degraded.png` (generic tags U-1 to U-10, no legend, scale 0.62, rotation 1.3 degrees, JPEG quality 35), `drawing.json`. Two runs gave the same hashes; both images looked at with the Read tool. Pressure drops are printed "dP" (the bundled font has no Greek capital delta) | `test_draw_oracle3.py`: 19 passed | 03854dd |
| 7, part 1 | `tools/sprint/run_case.py`, the chain command: the checks (`freeze_check.txt`: a test's given files by SHA-256 in FREEZE.md above its table "Development cases", and equal to FREEZE.md at the tag `test-freeze` once it exists; a development case's drawing in a JSON record beside its source sheet and `drawing.json`'s source-sheet hash; `answer_check.txt`: checks 1 to 8 of `ANSWERS_FORMAT.md`, check 7 through `settings check`), then `fork`, `d0`, `loop` (B-S1's command, one run folder for the chain), `dry_run` and `search` (`run_search --arm engine`, the search with `--verify-front` so that F1 re-solves the front), each a child process with its deadline; the census around each HYSYS stage ends only a process new in its own second census, by id and start time; stop records; `prompt_audit.txt`; `level.json`. `tests/optim/c_r_helpers.py` (stand-in children, a made-up case, a process table that starts HYSYS on request) | `test_run_case.py`: 29 passed | 0c19c21 |
| 7, part 2 | `tools/sprint/status.py`, the status page (per stream branch: last commit, the owned note's "Next step", requests by addressee; `--run`); `stop_record_public.json` keys `stage`, `error_class`, `code_file`, `line` (P-S1's request). Not yet reviewed | `test_status.py`: 6 passed; with the files above, 54 passed | c358dcf |

| new 0 | Task 0 of `BRIEF_C-R_chain.md`: the RESUME block; `STREAM` of `status.py` widened to `[A-Z]-(?:S\d|R|CB)`, so that requests to P-S1 and R-S1 are listed | `test_status.py`: 7 passed | (this commit) |

## Next step

See the RESUME block at the top: task 1 of the new brief.

Tonight and Wednesday morning on machine A only the steps that need no HYSYS and no live model call: 0, 1, 2, 7, and probes 21a and 21b written, green on the stand-in and reviewed by one review agent, but not run.

## HYSYS runs

None. No HYSYS is started on machine A by this stream.

## Paid model calls

0.

## Decisions received

- 2 December 2026, about 06:10 (message of the advising session): the pause ends on Haochen's word. He approved the plan of one general structure at about 03:37 and allowed building to start. Amendment 10 (2 December, about 03:40) is received: one general chain from the drawing and the user sheet (`STRUCTURE.md`); cs4 is the test bench and never presented from run 6; C-R owns the chain command with the ten stages, Oracle 3 through the chain, the open-book builder's wrapper and switches (parts P17 and P18) and the weekend command; new brief `BRIEF_C-R_chain.md`; probes 21a and 21b withdrawn; old steps 8 to 12 withdrawn; the gates are NG1 to NG5; live calls on Oracle 3 and on cs4's separation section allowed (at most 40 of `reader` and `builder` per builder run); stage `loop` 90 minutes; rules 21 to 23 of RULES.md (the bench rule, no cs4 value in general code or agent texts, open-book runs). First tasks on machine A: task 0, tasks 1 and 2, task 5 parts 1 and 2, on stand-ins; no HYSYS on machine A; stop at about Wed 13:00 with everything pushed; from 88 % of the account's week, pause at a step boundary.
- 2 December 2026, early morning (after about 02:40): PAUSED on Haochen's word, relayed by the advising session; no new step, no review agent, no HYSYS, no model call until resume. Only complete and green work was committed (c358dcf).
- 2 December 2026, early morning (about 01:00): the stream started on machine A, in the worktree folder the app made, on Haochen's word of 1 December, late evening, that the night is used to push the work forward (relayed by the advising session). On machine A it does only the steps that need no HYSYS and no live model call. It moves to machine C on Wednesday at about 14:30.
- Amendment 1 (cost rules of the screening estimate): received. Read for what Oracle 3 exercises in the estimate.
- Amendment 2 (test values stay out of builder-facing documents): received. This stream read `FACTS.md` only at the head of `sprint/dec7` (0a39ad4), and only its section `base_case_for_tests`.
- Amendment 3 (a new case through the cost estimate and the launcher): received. Oracle 3's cold cooler takes the refrigeration row and its feed has no price row; both flags must show in the ledger.
- Amendment 4 (the input side of a new case): received. `case_basis.py` read with `git show origin/sprint/c-cb-case-basis:sketch2sim/optim/case_basis.py` at d8b9a7b; never imported from that branch. Its declared DEFAULT stage range is 10 to 100 equilibrium stages.
- Amendment 5 (rules for every stream): received. Rules 15 to 20; progress notes name a test by its name and unit types only; requests through git; one stream per folder; the six-line resume prompt; the two permissions of 1 December (the chain command may end the AspenHysys.exe it started itself, by its recorded id, and no other; C-R runs the fork's paid model calls for Oracle 3 without asking each time and counts them here).
- Amendment 6 (the minimum target): received. C-R's steps do not change while the gates hold; C-R is the named reserve (it parks at a step boundary if gate G4 or G5 is missed); requests to B-S2 wait until A1 to A3 are pushed; a request about `case_basis.py` goes to C-CB.
- Amendment 7 (Wednesday starts at 13:00): received. Machines B and C from Wednesday 13:00; C-R on machine C from about 14:30.
- Amendment 8 (B-S1 and C-CB on machine A on Tuesday night): received. Machine C starts C-R only. If the account's weekly usage reaches about 80 %, B-S1 and C-CB pause first.
- Amendment 9 and RULES.md rule 17a (after a test's attempt 1; re-labelling a test as a case study): received; nothing in them for this stream now.

## Requests to other streams

None yet.

## Requests received

Read on 2 December at about 01:10, at the branch heads of A-S1 c816e48, A-S2 1a8380c, A-S3 66fd67d, B-S1 abc7720, B-S2 c53e727 and C-CB d8b9a7b: no request addressed to C-R.

Read again on 2 December at about 02:20 (status page), at the heads of A-S1 484f7d3, A-S2 1a8380c, A-S3 d6ecc9d, B-S1 6a43f95, B-S2 886cfb3, C-CB d8b9a7b and P-S1 635eb21:

- P-S1 (the paper tools): `results_index.py` reads `level.json` by its key `level` and `stop_record_public.json` by the keys `stage`, `error_class`, `code_file` and `line`; the chain folder holds the launcher's run folder itself or one level down. Done at c358dcf: `level.json` has `level` (a string `L0` to `L4`, or null before L0); `stop_record_public.json` has exactly `stage`, `error_class`, `code_file` and `line`, where `line` is a string of digits or null, so that the record holds no JSON number (brief, step 7); the launcher's run folder is the chain's run folder itself (`run_search --run-folder <run folder>`, its searches under `search/<id>/`).

## What this stream read

- In full, at 0a39ad4 of `sprint/dec7`: `RULES.md`, `briefs/BRIEF_C-R_rehearsal.md`, `briefs/AMENDMENTS.md`, `ANSWERS_FORMAT.md`, the C-R block and the introduction of `START_PROMPTS.md`, `PLAN.md` from its section "Three machines" to the end, and sections 1 to 10 of `briefs/BRIEF_B-S1_spec_loop.md`.
- `FREEZE.md`: the Status, the table "Development cases", the section "Search profile, order and commands", the rules of the freeze and the section "Amendments to the rules". A listing of the headings of `FREEZE.md` showed the heading lines of the test sections; one of them names the source of a test. Nothing under those headings was read, the source was not opened or searched for, and nothing of it is used.
- `FACTS.md`: only the section `base_case_for_tests`.
- `case_basis.py` and the note `progress/C-CB.md` at the head of `origin/sprint/c-cb-case-basis` (d8b9a7b); in the other streams' notes, only the lines that name C-R.
- At the start of the session the desktop app placed the index of Claude's auto-memory for this repository in the session's context. No memory file was opened, and nothing of it is used.
- The shared notes folder of the session group (outside the repository) was listed by file name only. No note in it was opened: RULES.md rule 15 keeps build sessions out of the advising session's folders, and requests travel through git.

## What exists only on machine A

Nothing that the stream needs: every file of the stream is committed and pushed after each step. Kept on machine A and not needed on machine C: the worktree folder itself and its local branch `claude/c-r-rehearsal-9bb307` (the app's, unused, at 0a39ad4). This list is checked again before the move.

## Resume prompt (machine C, from Wednesday 2 December about 14:30)

```
You continue sprint work stream C-R on machine C, in the main checkout C:\work\Sketch2Simulation_FYR_fork.
There: git fetch; git switch sprint/c-r-rehearsal (no worktree folder on machine C holds it); git pull --ff-only.
Read docs/optimization/sprint/RULES.md, briefs/BRIEF_C-R_rehearsal.md, briefs/AMENDMENTS.md and progress/C-R.md in full.
Read the requests addressed to C-R in the other branches' progress notes and in REHEARSALS.md.
Do the next step named in the progress note, editing only files your stream owns.
Commit and push after each step and update the progress note. HYSYS only under the light gate.
```
