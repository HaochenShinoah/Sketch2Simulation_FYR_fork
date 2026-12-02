# R-S1 progress: the general steps (reaction step, recycle step)

## RESUME (a fresh session, under any account, starts here)

Kept current at every commit. State at the last update (2 December, about 04:00): **step 0 done; preparation items 1 to 4 (reading only) in progress; waiting for the advising session's message with the brief `briefs/BRIEF_R-S1_steps.md` (expected on `origin/sprint/dec7` at about 07:00).**

1. Where: on machine A the working folder `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\r-s1-steps-90ab16` (a worktree folder the Claude app made; local branch `claude/r-s1-steps-90ab16`), pushed to the remote branch `sprint/r-s1-steps`. Push always with the explicit refspec `git push origin HEAD:sprint/r-s1-steps` (the local and remote names differ, so a bare `git push` is refused). On machine C (from about Wednesday 14:30) a fresh session works in the folder the advising session names; if it names none, `git fetch` then `git worktree add C:\work\wt_r-s1 -b sprint/r-s1-steps origin/sprint/r-s1-steps`, and work only there. Python: `C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe`, run from the working folder. First: `git fetch`; `git status` (clean); `git log -1` equal to `origin/sprint/r-s1-steps`; `git pull --ff-only` if behind.
2. Read, in this order: this block; "Next step"; "Decisions received" (newest first); "Requests to other streams"; the preparation sections below (the map of D1's typed steps, the proposed interface, the fork command). Then, at the head of `origin/sprint/dec7` (with `git show`): `docs/optimization/sprint/RULES.md` in full (it wins over everything; its section 3 has no exceptions), `briefs/BRIEF_R-S1_steps.md`, `briefs/AMENDMENTS.md` (every amendment that names R-S1, amendment 10 first), and the new plan's documents `STRUCTURE.md`, `PARTS.md`, `TIMELINE.md`.
3. Never read: `.env`; anything under `C:\work\test sets`; any folder `C:\work\S2S_handover_*`; the files of the shared notes folder of this group of sessions (the advising session's folders, rule 15); Claude's auto-memory for this repository; a file of `docs/optimization/sprint` at an older commit; of FREEZE.md anything but Status, "Development cases", "Search profile, order and commands" and the rules of the freeze; FACTS.md's section `simple_test_cases`.
4. Orders come from the advising session (the session that started this stream). Record each under "Decisions received" in your own words: no quotation of Haochen, no test value, no cs4 number (name a cs4 number by its file, line and constant instead).
5. No HYSYS, no live model call and no code under `sketch2sim` until the brief has arrived and says so; HYSYS only under the light gate (RULES.md section 5). Commit after every step (add files by path; never `git add -A`), push, update this block. Never merge, rebase, reset, stash or force-push.
6. Then do the first item of "Next step" whose condition holds.

## Working folder and branch

- Machine A, until about Wednesday 2 December 14:30. Working folder: `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\r-s1-steps-90ab16`. Local branch `claude/r-s1-steps-90ab16`, cut at `0a39ad4` (the head of `origin/sprint/dec7` at 03:50 on 2 December); remote branch `sprint/r-s1-steps` (pushed with `git push -u origin HEAD:sprint/r-s1-steps`).
- Machine C, from about Wednesday 14:30: a fresh session continues from this note (see RESUME, item 1).
- Git-ignored folders (`runs\`, `logs\`) are named by their full path under `C:\work\Sketch2Simulation_FYR_fork`.
- Stream R-S1 is not yet in RULES.md section 4 (it is new with the plan of 2 December). Until the brief or an amendment gives its rows, R-S1 owns only this note and edits no other file.

## Done

| Step | What | Tests | Commit |
|---|---|---|---|
| 0 | Branch cut at `0a39ad4`; this note with the RESUME block. | none (no code) | (this commit) |

## Next step

1. Preparation item 1: read step D1 (`specification.py`, `specification_exec.py`, `spec_manifest.py`, `reactor.py`, `register.py`), step D0 (`completion.py`, `completion_exec.py`, `completion_run.py`), `hysys/session.py`, and FACTS.md's verified call list for reaction sets, kinetic reactors and recycles. Reading only.
2. Preparation item 2: write the map of D1's typed steps (reaction set from the kinetics; attach to the plug-flow reactors; size the beds; activate the recycles) into this note. Commit, push.
3. Preparation item 3: propose the interface of the two general steps (reaction step, recycle step). Commit, push.
4. Preparation item 4: the exact command that starts the fork's pipeline on `images/cs4.png` (not run). Commit, push.
5. Then stop and wait for the advising session's message with the brief. Do not start HYSYS. Do not write code under `sketch2sim`.

## HYSYS runs

None.

## Decisions received

- 2 December, about 03:50 (the advising session's start message): R-S1 is a new build stream on machine A until about Wednesday 14:30, then a fresh session on machine C continues from this note. Its work: take the typed steps out of D1 (written only for cs4) and make them general steps with no case name: a reaction step and a recycle step. The plan of 2 December (approved by Haochen): one general chain from the drawing is the only structure presented; cs4 is its test bench; D1 is a bench and never on the path of a presented run. Until the brief arrives: step 0 and four preparation items, reading only (no HYSYS, no live model call, no code under `sketch2sim`). Push only to `sprint/r-s1-steps`.

## Requests to other streams

None.

## Questions for Haochen

None.

## Resume prompt

```
You continue sprint work stream R-S1 on machine <A|C>, in the working folder that progress/R-S1.md names.
Read docs/optimization/sprint/RULES.md, briefs/BRIEF_R-S1_steps.md, briefs/AMENDMENTS.md and progress/R-S1.md in full.
git fetch; stay on sprint/r-s1-steps in that folder (never switch to a branch that a worktree folder holds); git pull --ff-only.
Read the requests addressed to R-S1 in the other branches' progress notes and in REHEARSALS.md.
Do the next step named in the progress note, editing only files your stream owns.
Commit and push (git push origin HEAD:sprint/r-s1-steps) after each step and update the progress note. HYSYS only under the light gate.
```
