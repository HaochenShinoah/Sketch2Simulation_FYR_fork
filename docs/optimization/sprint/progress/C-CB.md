# Progress note: stream C-CB (case basis)

## Questions for Haochen

None yet.

## Working folder and branch

- Machine A, 1 December 2026, night (amendment 8, item 3). Working folder: the worktree folder that the desktop app made for this session, `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\c-cb-case-basis-54a60b`. It replaces `C:\work\wt_c-cb` of the start prompt; no `git worktree add` was run.
- Branch `sprint/c-cb-case-basis`, cut at 22ec6ac (the head of `sprint/dec7` when the stream started; it holds amendment 8), pushed with upstream.
- Python: `C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe`, run from inside the working folder; `import sketch2sim` resolves to `sketch2sim\__init__.py` of the working folder (checked 1 December).
- Files owned: `sketch2sim\optim\case_basis.py`, `tests\optim\test_case_basis.py`, this note. Nothing else is edited.
- If the stream is reopened later on another machine or account (amendment 6, list "C-CB", item 7), it works in the folder that the advising session names, on this branch.

## Done (step, commit)

- Step 0: branch, signatures fixed (below), this note. Commit 9e4db39.
- Step 1: `sketch2sim/optim/case_basis.py` and `tests/optim/test_case_basis.py`; `pytest tests\optim\test_case_basis.py -q`: 122 passed. Commit 2a09b9e.

## Next step

Step 2: one review agent over both files (running), fixes, push. Step 3: this note lists each function, each DEFAULT with its source, and what B-S1 and C-R may rely on; then stop ("parked after the push").

## Signatures (fixed at step 0; not changed afterwards)

Amendment 4 fixes the names and the first arguments; the details it leaves open are chosen here.

| Function | Arguments | Returns |
|---|---|---|
| `mass_to_molar_feed(flow, unit, composition, basis, molecular_weights)` | `flow` > 0 in `unit`; `unit` one of `"kmol/h"`, `"kg/h"`, `"t/h"` (the flow units of `ANSWERS_FORMAT.md`); `composition` a mapping component -> fraction; `basis` `"mole"` or `"mass"`; `molecular_weights` a mapping component -> kg/kmol, for every component of `composition` | `MolarFeed`: `flow_kmol_h`, `mole_fractions` (same components, same order), `mean_molecular_weight` (kg/kmol), `composition_sum` (the sum of the fractions as given) |
| `to_kpa_abs(value, unit, gauge)` | `unit` one of `"kPa"`, `"bar"`, `"MPa"`; `gauge` a bool (True for a gauge reading) | float, kPa absolute |
| `default_stages(alpha, x_distillate, x_bottoms, x_feed)` | light-key mole fractions; `x_feed` added for Kirkbride and the mass balance | `StageEstimate`: `n_min`, `n_stages`, `feed_stage`, ... (step 1 lists the fields) |
| `default_reflux(alpha, x_feed, x_distillate)` | light-key mole fractions | `RefluxEstimate`: `r_min`, `reflux_ratio`, ... |
| `alpha_from_boiling_points(tb_light, tb_heavy, pressure)` | normal boiling points in degrees C; `pressure` in kPa absolute | float, the relative volatility |

A bad input raises a subclass of `CaseBasisError` (itself a `ValueError`).

## HYSYS runs

None. This stream never starts HYSYS, opens no .hsc file and makes no model call.

## Decisions received

- 1 December 2026, about 23:35, on Haochen's word (relayed by the session that started this one): C-CB runs on machine A tonight, in the worktree folder the app made, and stops when the file and its tests are pushed and reviewed. Amendment 8, item 3, records it; the file is merged at merge 1. Amendment 8, item 4: if the account's weekly usage reaches about 80 %, B-S1 and C-CB pause first, at a step boundary.
- Amendment 1 (cost rules) and amendment 3 (a new case through the cost estimate and the launcher): received; nothing in them for this stream.
- Amendment 2: received. This stream has not read `FACTS.md`, in any version.
- Amendment 4, section "B-S2: the new file case_basis.py": this stream's task (moved here by amendment 6): the five functions, the rules for the file, the stand-in tests.
- Amendment 5: received (rules 15 to 20 of RULES.md, progress notes, requests through git, the six-line resume prompt).
- Amendment 6, list "C-CB", items 1 to 7: received. Rules 18 and 19 bind this stream.
- Amendment 7: received; its merge 1b for this file is replaced by amendment 8, item 3 (merge 1).

## What this stream read

- In full: `RULES.md`, `briefs/AMENDMENTS.md`, `ANSWERS_FORMAT.md`, `START_PROMPTS.md`. `PLAN.md`: the section "Three machines" (its parts "Role of each machine", "New and changed streams", "Development cases"). `FREEZE.md`: the Status, the table "Development cases" and the rules of the freeze only. `FACTS.md`: not read.
- A listing of the headings of `FREEZE.md` showed the heading lines of the test sections; one of them names the source of a test. Nothing under those headings was read, the source was not opened, and nothing of it is used.
- At the start of the session the desktop app placed the index of Claude's auto-memory for this repository in the session's context. No memory file was opened, and nothing of it is used.
- The books, read in place and never copied: the textbook PDF under `docs\optimization` of the main checkout, and five books of the handbook folder that `setup/MACHINE_SETUP.md` names. Step 3 lists each page cited.

## Requests to other streams

None. Read at step 0 (1 December, about 23:55), at the branch heads of A-S1, A-S2, A-S3, A-S3's hook, B-S1 and B-S2: no request addressed to C-CB. C-R has no branch yet.

## Resume prompt

```
You continue sprint work stream C-CB on machine A, in the working folder that progress/C-CB.md names.
Read docs/optimization/sprint/RULES.md, briefs/AMENDMENTS.md (amendments 4, 6 and 8, in the place of a brief) and progress/C-CB.md in full.
git fetch; stay on sprint/c-cb-case-basis in that folder (never switch to a branch that a worktree folder holds); git pull --ff-only.
Read the requests addressed to C-CB in the other branches' progress notes and in REHEARSALS.md.
Do the next step named in the progress note, editing only files your stream owns.
Commit and push after each step and update the progress note. HYSYS only under the light gate.
```
