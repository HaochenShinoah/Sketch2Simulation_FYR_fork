# REL-S1: progress note (machine A)

## RESUME

- Stream REL-S1, a build session on machine A, started at about 04:54 UTC on Tuesday 8 December 2026. Its order is `briefs/AMENDMENTS.md`, amendment 245 (pushed at the head `bca87735` of `sprint/dec7`). It prepares the branch `release` of this private repository for Haochen's review. Nothing is uploaded and nothing is merged.
- Where it stands: steps 0 to 3 of 245.3 are done and pushed. Next: step 4 (the top `README.md`).

## Working folder and branch

- W = `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\release-prep-3a5d8d`, branch `release`, cut from B = `b7fbab26ed441ec5c5474b03d18e36eb664a93ce`. It is pushed only under the name `release`.
- N = `C:\work\wt_rel_note`, branch `sprint/rel-s1`, cut from `origin/sprint/dec7` at `bca87735`. It holds this note and no other change.
- Python: `C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe`, started from the top of W with `PYTHONPATH` set to W in the same command line.

## Done (step, commit)

| step | commit on `release` | what |
| --- | --- | --- |
| 0 | (no commit) | `git status --short` in W empty; `release` and `sprint/rel-s1` free locally and on `origin`; `release` made at B; N made at `bca87735`; `sketch2sim.__file__` = W's `sketch2sim\__init__.py` |
| 1 | `39a616e2` | the five plan pages (`ANSWERS_FORMAT.md`, `FREEZE.md`, `RULES.md`, `STRUCTURE.md`, `USER_SHEET.md`) checked out from P; each equals its blob at the head `bca87735` of `sprint/dec7`; `FREEZE.md` not opened; first push `git push -u origin release` |
| 2 | `3feac295` | `tools/hysys_probes/results/probe16_cs4_oracle.hsc` copied from the main checkout (read there only): 787185 bytes, SHA-256 `9d5ee289...d048`; `git ls-files -s` and `git hash-object --no-filters` both `d1737fb833e0b156bc65b05635e8eb772efb7651` |
| 3, group 1 | `41cfab77` | 668 files removed: `sprint/progress/`, `sprint/startup/`, `sprint/briefs/`, `sprint/START_PROMPTS.md`, `sprint/setup/MACHINE_SETUP.md`, `archive_v0.5/`, `archive_v0.7_proposal/`, `AUTO_MODE_LOG.md` |
| 3, group 2 | `dd85f6da` | 5 files removed: `sprint/PLAN.md`, `TIMELINE.md`, `REHEARSALS.md`, `FACTS.md`, `setup/run6_base_manifest.sha256` |
| 3, group 3 | `c49a07ad` | 105 files removed: `M1_GUI_CHECK.md`, `M1_RUN_PLAN.md`, `PROPOSED_CHANGES_v0.6.md`, `PROPOSED_CHANGES_v0.8.md`, `W9_DESIGN_PROPOSAL.md`, `desk_checks_2026-11-26/` (100) |
| 3, group 4 | `fd4e3ee1` | 2 files removed: `AGENT_STRUCTURE_PLAN.md`, `agent_structure.svg`; afterwards `git ls-tree -r --name-only HEAD docs` prints 45 paths (23 of `dev_cases/`, 6 of `oracle2/`, the 16 single files of 245.4, item 1) |

### Step 3: the searches before each removal

The order's command, `git grep -n -E 'NAMES' -- sketch2sim tools tests 'case_studies/*.ps1' 'case_studies_excel/*.ps1' ':!case_studies/Test*' ':!case_studies_excel/Test*'`, was run once per group with the names of the group. No stage, no tool of a run and no test opens a file of any of the four groups, so I kept no file against the list. In detail:
- Group 1: about 80 hits, all comments, docstrings or printed texts that name `briefs/HANDBOOK_RAG_2026-12-04.md`, `briefs/AMENDMENTS.md`, `briefs/FIRST_ATTEMPT_RISKS.md`, `progress/<stream>.md` or `START_PROMPTS.md`. The one path constant is `tools/sprint/status.py:45` (`NOTES`), which reads notes at the heads of branches through git, as 245.3, step 3 says. A second search for quoted folder names (`"progress"`, `"briefs"`, `"startup"`, the archives) and for the file names of the group on a line that opens or builds a path found nothing.
- Group 2: comments; `tests/optim/test_run_case.py:937` lists `docs/optimization/sprint/FACTS.md` among the bench paths of `STRUCTURE.md`, section 10, and only resolves the name (`run_case.bench_paths`), it opens no file; `tests/optim/test_status.py` and `tests/paper/test_paper_tables.py` write their own `REHEARSALS.md`; `tools/sprint/status.py:46` and `tools/paper/paper_tables.py` (`--campaign`) as 245.3, step 3 says.
- Group 3: comments, docstrings, record fields (`"source"`, `"run_plan"`) and printed texts; `sketch2sim/optim/plain_base_bench.py` names `M1_RUN_PLAN.md:40` as the source of two DEFAULT caps; `sketch2sim/optim/reactor.py` and `tests/optim/test_reactor.py` cite the desk checks in comments and hold their data inline. A check of every place in the code that builds a path into `docs/` found only pages that stay (`STRUCTURE.md`, `RULES.md`, `FREEZE.md`, `MANIFEST_SCHEMAS.md`, `HYSYS_COM_OPTIMIZATION_FACTS.md`, `PARTS.md`, `dev_cases/`, `oracle2/`) and pages that tests write themselves.
- Group 4: `sketch2sim/optim/__init__.py:8` (docstring), `sketch2sim/optim/pareto_delivery.py:1109` and `:1138` (the text "AGENT_STRUCTURE_PLAN §7.2" written into a run's output), three probe docstrings, and a comment in `tools/optim/build_settings_template.py:89`.

### An incident in step 3 (no wall was crossed)

One of my own extra searches for group 3 lost its path filter: a pattern that held double quotes was passed through Windows PowerShell 5.1, which does not escape them for a native command, so git searched the whole tree, less the two exclusions of the test folders. Its output (404 lines) went to a file of the app (`tool-results\bwqk7xc9q.txt` in this session's folder), of which only a preview of 2 KB came on screen (lines of `benchmarks/` and `docs/HYSYS_COM_FACTS.md`). I counted its lines by folder without printing any: 0 lines from the twelve test folders and 0 lines from `FREEZE.md`. From then on every pattern with a quote goes through a pattern file (`git grep -f`).

## Tests run (245.5), with times (UTC)

| test | start | end | exit |
| --- | --- | --- | --- |
| (b) `tests/optim/test_run_search.py::test_the_expected_protected_hashes_are_those_of_rules_md_section_5`, after step 1 | 05:55:29 | 05:55:37 | 0 (1 passed) |
| (c) `tests/optim/test_run_case.py::test_the_page_that_the_chain_reads_puts_the_bench_workbook_on_the_bench_list`, after step 1 | 05:55:41 | 05:55:47 | 0 (1 passed) |

Each ran alone, from the top of W, as `$env:PYTHONPATH = 'C:/work/Sketch2Simulation_FYR_fork/.claude/worktrees/release-prep-3a5d8d'; & 'C:/work/Sketch2Simulation_FYR_fork/.venv/Scripts/python.exe' -m pytest '<test id>' -q`.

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
