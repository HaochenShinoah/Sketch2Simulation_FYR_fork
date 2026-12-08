# REL-S2: the clean-up of the tree of `release` (amendment 251, part 1)

## RESUME

- Stands at: step 0 of 251.3 done. Next: step 1 (the record before the removal).
- Order: `briefs/AMENDMENTS.md`, amendment 251 (commit `f146b41` of `sprint/dec7`), section 251.3, steps 0 to 9, with 251.4 (machine A and the hour for pytest).
- Walls: those of REL-S2's start message (the sets, FREEZE.md, other folders, machine A, git, no install).

## Working folder and branch

- W: `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\rel-s2-cleanup-06d49d`, branch `release-cleanup`, cut from R = `ad01a3d1ec25c74d78ba8cdde46ee7f21be49a7e` (the head of `origin/release`), pushed with upstream.
- N: `C:\work\wt_rel2_note`, branch `sprint/rel-s2` (from `origin/sprint/dec7` at `f146b41`); this note is its one changed file.
- Temp folder of steps 3 and 8: `C:\work\rel2_tmp` (made in step 3, removed in step 8 (f)).
- Python: `C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe` with `PYTHONPATH` = W in the same command line. Check of 0 (c): Python 3.13.17, `sketch2sim.__file__` = `W\sketch2sim\__init__.py`.

## Done (step, commit)

- Step 0: (a) `git status --short` printed nothing; `git branch --list release-cleanup sprint/rel-s2` and `git ls-remote origin refs/heads/release-cleanup refs/heads/sprint/rel-s2` printed nothing; N did not exist. `git switch -c release-cleanup ad01a3d1` in W. (b) N made by `git worktree add --no-track -b sprint/rel-s2`. (c) the Python check above. (d) `git push -u origin release-cleanup` (the branch at R).

## pytest runs (251.4, item 3)

(none yet)

## Next step

- Step 1: `tests/optim/test_case_studies.py` and `tests/optim/test_case_studies_excel.py`, each with `-q --tb=no`, at R.

## HYSYS runs

- None. No HYSYS, no run of a case and no live model call in this stream.

## Decisions received

- Amendment 251 (251.2: Haochen's words of 8 December, about 16:46 to 17:12 UTC; 251.3: the order; 251.4: pytest on machine A).

## Requests to other streams

- None.

## Questions for Haochen

- None.

## Notes on the walls

- Before the order, while I looked for the newest amendment's number, one search printed the heading lines of amendments 246 to 250 of `briefs/AMENDMENTS.md`. Since then I read only the line number of `## 251.` and the text from that line on. No file of a set, no line of `FREEZE.md` and no value of a set was opened or printed.

## Resume prompt

```
You continue sprint work stream REL-S2 on machine A, in the working folder that progress/REL-S2.md names (W, branch release-cleanup; the note in N, branch sprint/rel-s2).
Read docs/optimization/sprint/RULES.md, briefs/AMENDMENTS.md from the line "## 251." on, and progress/REL-S2.md in full.
git fetch; stay on release-cleanup in W (never switch to release); git pull --ff-only.
Keep the walls of REL-S2's start message: never open a file of the sets Test1 to Test6 or FREEZE.md.
Do the next step named in the RESUME block, editing only the files that amendment 251 names.
Commit by path and push after each step and update this note. No HYSYS, no case run, no live model call.
```
