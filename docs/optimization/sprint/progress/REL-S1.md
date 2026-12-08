# REL-S1: progress note (machine A)

## RESUME

- Stream REL-S1, a build session on machine A, started at about 04:54 UTC on Tuesday 8 December 2026. Its order is `briefs/AMENDMENTS.md`, amendment 245 (pushed at the head `bca87735` of `sprint/dec7`). It prepares the branch `release` of this private repository for Haochen's review. Nothing is uploaded and nothing is merged.
- Where it stands: steps 0 to 9 of 245.3 are done and pushed, except step 5 (e) (the two numbers of the path length), which is the last change of the branch. Step 10 (the review by three read-only agents) runs. Then: the mends, step 9 again, step 5 (e), step 11.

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
| 4 | `695d24a6` | the top `README.md` written again in the order (a) to (k) of step 4; every link, path and name on it checked against `git ls-files` (below) |
| 5 | `ff1e8ebc` | the two case READMEs (below); no script and no test changed; LF line ends kept (0 CR in each file); (e) waits to be the last change of the branch |
| 6 | `0d8f67f4` | `tests/optim/test_case_sheet_tokens.py`: `ruff check` on the file alone passed; the test passed (1 passed, not skipped) |
| 7 | `9e492c65` | ruff 0.17.4; `ruff check sketch2sim tests tools` exit 1 with 38 findings in 19 files, none in my test file: `.github/workflows/lint.yml` removed, with the Lint badge of `README.md` and the line of its project structure that named the workflow |

### Step 4: the top `README.md`

How I checked it: a script of mine (in the session's scratchpad, not in the tree) takes every link target and every path-like code span of the page and looks each up in `git ls-files`; the paths inside the command blocks and the structure block I checked by hand against `git ls-files` and `git ls-tree`; every code name of the kept sections (the `S2S_*` variables, the helper names of the template, the HYSYS type strings and port members, the CLI flags `--no-execute`, `--text-only-extractor`, `--visible`, `--run`, the settings commands `new` and `check`, the phase words of the run script) with `git grep -c` in `sketch2sim`, `tools` and the run script: each exists. What the page names and the tree does not hold:
- the three links of item (k): `docs/optimization/sprint/DATA.md`, `ORIGIN.md`, `READING_A_RUN.md` (the order's exception);
- the old address `HaochenShinoah/Sketch2Simulation_FYR_fork`, in the Lint badge (line 3) and in the clone line (the order's exception);
- `AGENT_STRUCTURE_PLAN.md`, in the one sentence on the design log, whose words the order gives (a third exception, from the order's own text);
- `C:\s2s`, the example of a short clone folder; `.venv\Scripts\python.exe`, which the install makes;
- what a run writes: `runs\RUNNAME` with its console files and results page, `logs/...`, `outputs/...`, `questions.json` (each named as written by a run), and the placeholders `RUNNAME` and `FILE.xlsx`.

Changes inside the pipeline sections that step 4 (j) keeps:
1. Opening: "differs from the original in two ways" became "in three ways", with the new point 3 (the layer). Points 1 and 2 are word for word.
2. "Instruction files", paragraph "How verified these are": "(`logs/hysys_com_discovery.md`)" became "(made with `tools/hysys_discover_com_api.py`, below; its report is not part of this repository)": the tree holds no `logs/`. The comment `# writes logs/hysys_com_discovery.{json,md}` in the command block below it stays: it says what the tool writes, which stays true.
3. "Status": the sentence "The optimization layer is at milestone M1 ([Optimization layer](#optimization-layer-in-progress))." is out (the order).
4. "Setup", "1. Install" (three recipes) gave way to the one recipe of item (c); with it went "`pywin32` is installed automatically on Windows only. Nothing else is platform specific.", which described the `pip install -e` recipes.
5. The sections "Pipeline overview", "Configure the API key" (was "2. Configure the API key"), "Aspen HYSYS (execution stage only)", "How to run", "Instruction files", "Models" and "Status" now stand as subsections of "The pipeline of the original project", and the prerequisites note moved from the head of the page into that section; no other word of them changed. The anchor `#instruction-files` of point 2 still works.
6. "Development" (`ruff check ... && ruff format --check ...`; `pytest -q`) gave way to the section "Tests" of item (i). A ruff line follows only if step 7 ends with exit 0.
7. "Case studies" gave way to the sections of items (b) to (g); its line on the protected file is now the order's line, in "The cases of this repository".
8. "Project structure" is written again for the tree of `release` (`images/` holds `cs1.png` to `cs9.png`; no `runs/`, which the tree does not hold).

Sentences of my own: at the head of the pipeline section, that its commands start `python` and that a window without an active environment writes `.venv\Scripts\python.exe` in its place (the one recipe activates nothing); in "Clone and install", what the `.env` of a case run may not hold and what the window may not set (from `case_studies/README.md`, items 4 of "Before the first run" and the refusals); a short subsection "The settings workbook" (the template, its sheets as `openpyxl` lists them, the commands `new` and `check`), because the removed section held the only paragraph on it and `case_studies_excel/README.md` points to that paragraph (step 5 mends the pointer).

Left out, where I was not sure: whether the test suite needs HYSYS or may run beside a HYSYS run (the page says only that it needs no key and no network, from the docstring of `tests/conftest.py`, and that the tests of the layer use stand-ins of HYSYS); what each phase of the search does; how long a run takes or costs (245.2, item 5). The suite itself was not run on `release` (245.5, item 4).

Kept on purpose: the example command `-Case Test1 -Machine B`, word for word from `case_studies/README.md` (step 5 (c) keeps `-Machine` with its values in commands). Step 8 (d) will find the word "amendments" once in the top README: it stands in the order's own sentence on the design log, and stays.

### Step 5: the two case READMEs

What I read in the code for (a): `tools/sprint/run_case.py`, its docstring (lines 67 to 71: "The source sheet is never passed to a child and never copied into the run folder: only the checks and the prompt audit read it"), `Chain.command` (lines 3716 to 3722: `raise ChainError("the source sheet would be passed to a child")` where a child's command would name `--source-sheet`'s path), `run_checks` (lines 4447 to 4479: the chain itself loads the source sheet for the answer check; its children, the workbook's check and the loader of the answer sheet, do not get it), `answer_problems` (lines 1571 to 1657: checks 2 and 4 hold an entry of source `drawing` or `answer` equal to the `specification` line that `source_ref` names; check 3 refuses an entry that names a line of another class or repeats a line classed `comparison only` or `production target` (`AUDITED_CLASSES`, line 1073), and an entry of a quantity kept for comparison (`COMPARISON_QUANTITIES`: `duty`, `power`, `reflux`, `boil_up`, `other`)), the prompt audit's own description (lines 417 to 457 and the head that it writes, lines 2452 to 2474), and `sketch2sim/optim/case_sheet/catalogue.py` (the three classes; one line at most classed `production target`, "the printed flow of the target product"). From cs4: the keys of its three sheets and the classes of its source lines, counted by a script that printed no value (`answers.json`'s `property_package` is `"not given"`; `source.json` has the classes `specification`, `comparison only` and `production target`). For the excel folder: the names of `case_studies_excel/cs4/` and the docstrings of `case_sheet/__init__.py` and `catalogue.py` (the case workbook holds `answers.json` and `reactions.json`; the source workbook holds `source.json` and the image's part of `drawing.json`).

The changes, in `case_studies/README.md`: the first paragraph ("in the sets' form" out; "No case folder holds a HYSYS file, a stored fork or a result of a run"); after the table of "The files of one case", five items on `answers.json`, `source.json`, the refusal in `Chain.command`, the prompt audit and `drawing.json`; "Before the first run", items 5 and 6, as the order words them (item 5 keeps the refusal's facts and the hash check, which stay true); "tell the authors" (three places) became "open an issue in the repository"; "from the authors" went with the old item 5. The heading "Before the first run" and its six items stand in their order. In `case_studies_excel/README.md`: "The sets:" became "The test cases:", and "five of the six sets" became "five of the six test cases"; after the table, the cs4 workbooks and the JSON file that each becomes, with a relative link to `ANSWERS_FORMAT.md`; the pointer to the paragraph "Settings workbook and the loader C0" of the top README (which left with the section of the history) now points to its new section "The settings workbook"; "The build also gave `from-json` a record file" became "When the workbooks here were written, `from-json` also got a record file". No session name and no amendment number stood in either page; `-Machine B` stays in the commands, as do the install file's name and the refused run names (`a_test`, `new_test`, `c_test`).

Left as it stands: the refusal line "the clone holds a change other than the protected file" and the line on a git worktree (the script's own rule, which did not change); `A4's two caps` (A4 is the name of an agent in the code).

### Step 6: the token test

`tests/optim/test_case_sheet_tokens.py` copies the form of `test_no_file_of_the_package_holds_a_token_of_the_audit` of `tests/optim/test_results_page.py`: the matcher of `tools/paper/audit_no_cs4.py` over `tools/paper/no_cs4_tokens.txt`, loaded by `tests/optim/r_s1_helpers.p_s1_matcher`; every line of every file of `sketch2sim/optim/case_sheet/`; the twelve file names fixed in a list; a hit named by file and line alone. Before the commit: `-m ruff check tests/optim/test_case_sheet_tokens.py` printed "All checks passed!" (exit 0), then the test ran alone (table of tests above). No hit.

### Step 7: the lint

From the top of W with the main checkout's Python: `-m ruff --version` printed `ruff 0.17.4` (the workflow named 0.17.1). `-m ruff check sketch2sim tests tools` ended with exit 1: 38 findings in 19 files (15 under `sketch2sim/optim`, 19 under `tests/optim`, 2 under `tests/paper`, 1 under `tools/bench`, 1 under `tools/paper`, counted per finding), none in my new test file. Per rule (`--statistics`): I001 12, F401 10, UP037 5, F811 5, F841 3, UP012 2, F541 1 (30 fixable with `--fix`). As the order says for exit 1: the workflow file is removed, with the Lint badge; the line `.github/workflows/lint.yml` of the README's project structure went too, since the page names only what the tree holds. No code and no other test changed for the lint. The old address now stands in the top README in the clone line alone.

### Step 8: the searches (after steps 3 to 7, at `9e492c65`)

Each ran as `git grep -c -I <flags> -f <pattern file> -- . ':!case_studies/Test*' ':!case_studies_excel/Test*' ':!docs/optimization/sprint/FREEZE.md'` (search (d) on the three READMEs alone), with the order's patterns put into a pattern file each (one pattern per line), so that no quote of PowerShell 5.1 can cost the path filter. Counts per file; no line printed.
- (a) `-i -E`, `c:.{1,2}users` and `[/]c/users/`: exactly the nine probe scripts, with the counts of the order: `tools/hysys_probes/hysys_cs4_run3_d1.py` 1, `hysys_cs4_run4_d1.py` 1, `hysys_owner_conditioned_d1_host.py` 4, `hysys_owner_diagnostic_host.py` 4, `hysys_owner_first_e1_attempt2.py` 4, `hysys_owner_first_e1_attempt3.py` 4, `hysys_owner_first_e1_host.py` 4, `hysys_owner_run2a_host.py` 2, `hysys_run2a_supervisor.py` 2. No other file; no README. Unchanged (frozen), under "waits".
- (b) `-E`, the mail pattern: twelve files, all under `tests/`, none changed: `tests/optim/test_case_study_scripts.py` 1, `tests/optim/test_prompt_audit_aid.py` 1, `tests/optim/test_record_check.py` 1, `tests/optim/test_run_case.py` 1, `tests/optim/test_run_case_freeze_tag.py` 1, `tests/optim/test_start_test.py` 3, `tests/optim/test_status.py` 2, `tests/optim/test_web_wrapper.py` 1, `tests/paper/test_audit_forbidden.py` 1, `tests/paper/test_audit_no_cs4.py` 1, `tests/paper/test_render_parts.py` 1, `tests/paper/web_block_cases.json` 1.
- (c) `-F`, `HaochenShinoah/Sketch2Simulation_FYR_fork`: `README.md` 1 (line 26, the clone line), `sketch2sim/optim/web_block_general.txt` 1 (line 159, the web block list), `tests/optim/test_web_wrapper.py` 4 (lines 670, 673, 676, 680). All under "waits for the name".
- (d) `-E`, `advising session`, `[Aa]mendment`, `[A-Z]-S[0-9]`, `EXP-[ABC]`, in `README.md`, `case_studies/README.md`, `case_studies_excel/README.md`: `README.md` 2, the two case READMEs 0. The two lines of `README.md`: line 123, the file name `A-S2_hand_check.md` (a file of the tree, no word of the sprint), and line 312, the word "amendments" in the order's own sentence on the design log. Nothing to mend.
- (e) `-E`, `sk-[A-Za-z0-9_-]{20,}`: `tests/optim/test_endpoint_check.py` 1 and `tests/optim/test_web_wrapper.py` 1, as expected (made-up keys of tests). No other file.

### Step 9: what must not have changed (first run, at `9e492c65`)

- (a) `git diff --name-only b7fbab26ed441ec5c5474b03d18e36eb664a93ce HEAD -- sketch2sim tools case_studies case_studies_excel`: `case_studies/README.md`, `case_studies_excel/README.md`, `tools/hysys_probes/results/probe16_cs4_oracle.hsc`. Holds.
- (b) `... -- tests`: `tests/optim/test_case_sheet_tokens.py`. Holds.
- (c) `... -- . ':!docs' ':!tests' ':!sketch2sim' ':!tools' ':!case_studies' ':!case_studies_excel'`: `.github/workflows/lint.yml` (removed by step 7) and `README.md`. Holds.
- Beside the order's three lists: `git diff --name-status` under `docs` gives 780 deletions (668 + 5 + 105 + 2) and 5 modifications (the five pages of step 1), no addition.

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
| (d) `tests/optim/test_case_studies.py -q --tb=no`, after step 5 | 06:23:21 | 06:23:24 | 0 (18 passed) |
| (d) `tests/optim/test_case_studies_excel.py -q --tb=no`, after step 5 | 06:23:28 | 06:23:33 | 0 (60 passed) |
| (a) `tests/optim/test_case_sheet_tokens.py`, step 6, before its commit | 06:24:27 | 06:24:32 | 0 (1 passed) |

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
