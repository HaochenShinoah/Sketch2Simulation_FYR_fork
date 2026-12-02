# CUSTODIAN: the cs4 user sheet (part P0)

## RESUME (a fresh session reads this block first, then acts)

You continue as the custodian of the cs4 user sheet (part P0 of the sprint plan) on machine A.

1. Working folder: `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\custodian-cs4-sheet-1c6ad8` (a git worktree; local branch `claude/custodian-cs4-sheet-1c6ad8`, pushed as `origin/sprint/custodian-cs4-sheet`). Work only there: `git fetch`, then `git pull --ff-only`.
2. Read in full, in this order: `docs/optimization/sprint/RULES.md` (section 3 holds Haochen's rules), then this note. Once the advising session's message has come (see "Decisions received"), also `docs/optimization/sprint/USER_SHEET.md`, `ANSWERS_FORMAT.md` and `briefs/BRIEF_CUSTODIAN_cs4_sheet.md`, as they stand on `origin/sprint/dec7`.
3. You may also read: the textbook PDF, which exists only in the main checkout (git-ignored, never committed): `C:\work\Sketch2Simulation_FYR_fork\docs\optimization\Turton's Fourth Edition.pdf`, by page ranges (for example `pdftotext -layout -f N -l M <pdf> -` in Git Bash, output to the terminal only); and `images/cs4.png`.
4. Never read: any run folder under `runs`; anything under `tools/hysys_probes` (scripts or results); any `.hsc` file; the inputs of the cs4-only code (a completion block, a spec manifest, a variables skeleton, a modelling register); `docs/optimization/sprint/FACTS.md` and the older fact files in `docs/optimization`; the test sections of `FREEZE.md`; anything under `C:\work\test sets`; any folder `C:\work\S2S_handover_*`; Claude's auto-memory for this repository; `.env`. The shared notes folder of the session group is not on the read list either; do not open its files.
5. Never put a page image, a text extract or a copied sentence of the textbook into the repository or a note. A value with its page number is allowed, and values are written only after the brief has come.
6. Do the step named in "Next step". Commit (add files by path, never `git add -A`) and push after each step: `git push origin HEAD:sprint/custodian-cs4-sheet`. Never merge, rebase, reset, stash or force-push. Install nothing. Start no HYSYS.

## Working folder and branch

- Machine A. Folder: `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\custodian-cs4-sheet-1c6ad8`.
- Local branch `claude/custodian-cs4-sheet-1c6ad8`, cut from `sprint/dec7` at `0a39ad4`; remote branch `sprint/custodian-cs4-sheet`.

## Custody record (what this stream has read)

- 2026-12-02 03:50 GMT: `docs/optimization/sprint/RULES.md` in full, at `0a39ad4`.
- Textbook pages read: listed with the locations below as they are read.
- Exposure to report: at the start of this session the Claude app placed the index of Claude's auto-memory for this repository into the session's context by itself (this stream did not open it). That index names some results and choices of earlier cs4 work of this project. None of it is used here, and none of it is repeated in this note; every location and value of this stream comes from the textbook pages named below.

## Locations in the textbook (step 2; to be filled)

Pending.

## Classes of the printed values (step 3; to be filled)

Classes: (a) a value of the problem statement, which may go into the sheet; (b) a choice the system's agents must make, which stays out; (c) a solved result of the published design, which stays out.

Pending.

## Done (step, commit)

- Step 0: this note created (commit: see `git log` of this file; the first commit of the branch).

## Next step

Preparation steps 1 to 4 of the task: find the locations in the textbook, write the locations table and the class of each location, commit and push. Then stop and wait for the advising session's message with the brief.

## HYSYS runs

None. The custodian starts no HYSYS.

## Decisions received

None yet. Expected: a message from the advising session once `USER_SHEET.md` and `briefs/BRIEF_CUSTODIAN_cs4_sheet.md` are on `origin/sprint/dec7` (about 07:00 on 2 December).

## Requests to other streams

None.

## Questions for Haochen

None yet.

## Resume prompt

```
You continue the custodian stream (part P0: the cs4 user sheet) on machine A, in the worktree folder that progress/CUSTODIAN.md names.
Read docs/optimization/sprint/RULES.md and progress/CUSTODIAN.md in full; once the advising session's message has come, also USER_SHEET.md, ANSWERS_FORMAT.md and briefs/BRIEF_CUSTODIAN_cs4_sheet.md.
git fetch; stay on the folder's branch; git pull --ff-only. Read only what the note's RESUME block allows (the textbook PDF by page ranges, images/cs4.png).
Do the next step named in the note; edit only progress/CUSTODIAN.md and the files the brief gives the custodian.
Commit (add files by path) and push after each step: git push origin HEAD:sprint/custodian-cs4-sheet. Never merge, rebase, reset, stash or force-push.
Copy no sentence, page image or text extract of the textbook into the repository or a note; a value with its page number is allowed.
```
