# A-S1 progress (search launcher, machine A, branch sprint/a-s1-launcher)

Questions for Haochen: none open.

## Done

| Step | What | Tests | Commit |
|---|---|---|---|
| 1 | `sketch2sim\optim\plain_base.py` (format of brief 7.1: `write_plain_base`, `check_folder`, `PlainBase`, `LookupPlan`, CLI `check`); `docs\optimization\sprint\BASE_FOLDER.md` (7.1 verbatim, plus a list of the writer's additive keywords); test helper `tests\optim\a_s1_helpers.py` | `tests\optim\test_plain_base.py`: 37 passed | see git log (step 1 commit) |

## Next step

Step 2: `plain_base.export_from_d1` and its CLI `export-d1`; test on a synthetic D1-shaped folder; then run the export once on machine A to `runs\cs4_base_run6\` (no HYSYS) and record every hash here.

Then step 4 (`run_search.run`, stand-in, `--arm`/`--seed`), step 5 (CLI and light gate), and `paper_log.py`: the first milestone for tonight is the launcher end to end on the stand-in, with `--arm` and `--seed`, its tests green. Step 3 (cs4 search inputs in `runs\cs4_inputs\`) can run alongside.

## Notes

- Paths named in the rules or the brief that do not exist on machine A (1 Dec, night): `logs\notes_A` (the marker folder; `logs\` exists). It is made when the first marker is written (milestone 2).
- The test helper is named `tests\optim\a_s1_helpers.py` (RULES.md section 4 says `tests\optim\<stream>_helpers.py`; `A-S1` is not a Python module name).
- `plain_base.py` imports `evaluator` (for `SETTING_MEMBERS` and `write_kind`), `gate`, `spec_manifest` and `settings.loader.canonical_json`. None of the run-specific evidence modules.

## HYSYS runs

None (tonight is stand-in work only).

## Requests to other streams

None.

## Resume prompt

```
You are build session A-S1 (search launcher) on machine A, FORK C:\work\Sketch2Simulation_FYR_fork.
git fetch; git switch sprint/a-s1-launcher; git pull --ff-only. Read docs\optimization\sprint\RULES.md, briefs\BRIEF_A-S1_launcher.md and progress\A-S1.md in full.
Continue from "Next step" in the progress note. Follow the brief's rules: no .env, protected .hsc never opened, frozen probes, no installs, no edits outside owned files.
HYSYS only under the light gate (start check, copy of base, deadline, protected hashes before/after, marker in logs\notes_A).
After each step: tests green, update the progress note, commit, push this branch only. Never merge, rebase, reset or force-push.
Opus, maximum effort. Stop and ask Haochen on any item of the brief's section 10.
```
