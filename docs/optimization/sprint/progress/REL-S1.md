# REL-S1: progress note (machine A)

## RESUME

- Stream REL-S1, a build session on machine A, started at about 04:54 UTC on Tuesday 8 December 2026. Its order is `briefs/AMENDMENTS.md`, amendment 245 (pushed at the head `bca87735` of `sprint/dec7`). It prepares the branch `release` of this private repository for Haochen's review. Nothing is uploaded and nothing is merged.
- Where it stands: step 0 is done. Next: step 1 of 245.3 (the five plan pages from P).

## Working folder and branch

- W = `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\release-prep-3a5d8d`, branch `release`, cut from B = `b7fbab26ed441ec5c5474b03d18e36eb664a93ce`. It is pushed only under the name `release`.
- N = `C:\work\wt_rel_note`, branch `sprint/rel-s1`, cut from `origin/sprint/dec7` at `bca87735`. It holds this note and no other change.
- Python: `C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe`, started from the top of W with `PYTHONPATH` set to W in the same command line.

## Done (step, commit)

| step | commit on `release` | what |
| --- | --- | --- |
| 0 | (no commit) | `git status --short` in W empty; `release` and `sprint/rel-s1` free locally and on `origin`; `release` made at B; N made at `bca87735` |

## Tests run (245.5), with times (UTC)

(none yet)

## HYSYS runs

None. This stream starts no HYSYS.

## Decisions received, and my own

- Before the order: W (then at `main`, `a31976a8`) had no `docs/optimization/sprint/`, so I read RULES.md, sections 3, 5, 6, 7 and 9 at the head of `origin/sprint/dec7` (`70313961`).
- Haochen's yes of about 04:43 UTC and the advising session's decisions: amendment 245, 245.1 and 245.2.

## Requests to other streams

None.

## Questions for Haochen

None of my own. The list "Waits for Haochen" (below, filled in at step 11) holds his open decisions.

## Resume prompt

```
You continue sprint work stream REL-S1 on machine A: the branch release (worktree W) and this note (worktree C:\work\wt_rel_note).
Read docs/optimization/sprint/RULES.md, briefs/AMENDMENTS.md from the line "## 245." to the end, and progress/REL-S1.md in full.
git fetch; stay on release in W and on sprint/rel-s1 in C:\work\wt_rel_note; never switch the main checkout.
Never open a file in case_studies\Test1..Test6 or case_studies_excel\Test1..Test6, nor FREEZE.md.
Do the next step of 245.3 that this note names; commit by path, push release and this note after each step.
No HYSYS; pytest only on the tests that 245.5 names, one at a time, with times in this note.
```
