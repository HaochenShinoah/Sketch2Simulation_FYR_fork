# REL-S1: progress note (machine A)

## RESUME

- Stream REL-S1, a build session on machine A, started at about 04:54 UTC on Tuesday 8 December 2026. Its order is `briefs/AMENDMENTS.md`, amendment 245 (pushed at the head `bca87735` of `sprint/dec7`). It prepares the branch `release` of this private repository for Haochen's review. Nothing is uploaded and nothing is merged.
- Where it stands: amendments 245 and 248 are done. `release` ends at `ad01a3d1ec25c74d78ba8cdde46ee7f21be49a7e` (248.3, step 3; the steps 4 to 9 of 248.3 changed nothing). REL-S1 now waits for a later amendment, from the line `## 249.` (248.3, step 10), and does no step of 245 or of 248 a second time.
- Earlier: steps 0 to 11 of 245.3 were done and pushed, and `release` ended at `5f134530ab74e0c5ddb7bee817745453eea4072c` (step 5 (e), its last change). Read since: 246 (for the experiment sessions; it does not name REL-S1) and 247 (07:45 UTC, head `029b2071`), which names REL-S1 only to record that it finished 245 and waits (247.1, item 6), and says that the advising session's four pages "come by amendment 248, which names REL-S1" (247.5, item 3). 247 gives REL-S1 no step, so REL-S1 waits for `## 248.`.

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
| 8 | (no commit) | the five searches at `9e492c65` (below) |
| 9 | (no commit) | the three lists hold at `9e492c65`, again at `8072171c` after the mends, and at the final head `5f134530` (below) |
| 10 | `8072171c` | the review by three read-only agents; mends of `README.md` and `case_studies/README.md` (below) |
| 5 (e) | `5f134530` | the two numbers of the path length, computed again from the final tree: 77 and 180 (below); the last change of the branch |
| 11 | (on this branch alone) | this note; one line to the advising session |
| 248: 1 | (no commit) | W clean at `5f134530`; P2 = `8d9da063dcb5131788a3b2aa96822e595dfe1aa3` |
| 248: 2 | `5e320be6`, `6c574725`, `15aa5ece`, `c48a0ba8` | the advising session's four files from P2, one commit each, with their four ids (below) |
| 248: 6 (c) | (no commit) | the bench-list test, after the push of step 2: 1 passed |
| 248: 3 | `ad01a3d1` | the fifteen places of the three READMEs, by a script in N (below) |
| 248: 6 | (no commit) | the two tests of the case folders, after the push of step 3: 18 and 60 passed |
| 248: 4, 5, 7, 8, 9 | (no commit) | the links, the count 48, the three lists, the five searches and the two numbers hold (below) |
| 248: 10 | (on this branch alone) | this note; one line to the advising session |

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
- AGAIN after the mends of step 10, at `8072171c` (06:52:09 to 06:52:10 UTC), and at the final head `5f134530` (06:52:57 UTC): (a), (b) and (c) print the same paths as above; under `docs` still 780 deletions and 5 modifications. With them: search (d) on the three READMEs again (`README.md` 2, the same lines 123 and 312; the case READMEs 0) and search (c) again (`README.md` 1, `web_block_general.txt` 1, `test_web_wrapper.py` 4): the mends brought no word of the sprint and no address.

### Step 10: the review, by three read-only agents

Each agent was told the walls (no test folder, no `FREEZE.md`, nothing run, nothing changed); none changed a file. Their tasks: (1) the three READMEs read as a stranger, every path, file name, link and option of a command held against the tree, with the two exceptions of step 4; (2) the removals held against 245.4 and against the code; (3) step 9, with the protected file.

(3) STEP 9: all its checks hold at `9e492c65`. (a), (b) and (c) print what my run printed; the protected file is the blob `d1737fb833e0b156bc65b05635e8eb772efb7651`, 787185 bytes, added by `release` alone, binary to git (no change of line ends) and no LFS pointer; the four changed text files have LF in the index and in W; no commit touches a path outside what (a) to (c) allow; no merge, no rename; `git status --short` empty. One of its outputs (a `git log --name-status` of 69 KB, file names only) went into a file of the app's tool results, which it did not open.

(2) THE REMOVALS: no finding. The 780 deletions under `docs/` are exactly the paths of the four groups at B (668 + 5 + 105 + 2), each removal commit holds its own group alone, and nothing under `docs/` was added. `git ls-tree -r --name-only HEAD docs` prints the 45 paths of 245.4, item 1 (`dev_cases/` 23: `cs4` 8, `cs4_separation` 7, `oracle3` 8; `oracle2/` 6; the 16 single files); the 40 other than the five pages are unchanged since B, and the five pages have their blob ids at P. No stage, no tool of a run and no test opens a removed file from the tree, and no test or tool imports or starts one of the 81 `.py` and 14 `.ps1` files that left with the groups; the three tools of 245.3, step 3 behave as the order says. Its three side remarks are items 2 and 3 of "What I would still change" below.

(1) THE STRANGER: every path, link target (less the three pages of step 4 (k)), anchor, parameter, subcommand, flag and exit code of the three pages exists and matches the code. It did not check the hash of probe16 (the page's value equals the constants of the code) or what `case_studies_excel/README.md` says of the test cases (the walls). Its points, in its own numbering; I checked each in the code before a mend:
- List 1, item 1: "its run names end with `_xl`": only a default name gets the suffix (`case_studies/run_case_study.ps1`, lines 452 to 455). Mended in `README.md`: "its default run names".
- List 1, item 2: the refusals of `-PrintOnly`: before it reaches `-PrintOnly` (line 611), the script also refuses a closed run name and `-StopAfter` given with `-SearchOnly` (lines 459 to 471). Mended in `case_studies/README.md`.
- List 2, item 1: my sentence of step 4 on `.env` ("the run script refuses them"): the script never opens `.env` (line 46; lines 586 to 594) and refuses `PYTHONPATH` and `S2S_*` in the window alone (lines 644 to 648). Mended in `README.md`.
- List 2, item 2: the label "case study developed with access" goes with `--kind development`, not with the case (`sketch2sim/optim/plain_base.py`, line 1360; `STRUCTURE.md`, section 4.8, the field `label`), and the run script starts every case with that kind (`case_studies/README.md`, "The two lines"). One sentence added to the line on cs4 in `README.md`.
- List 2, item 3: `ask Haochen` stands in messages of the code that the window prints word for word (`tools/sprint/run_case.py`, lines 917 and 1889, among others). One sentence added to "After a stop" in `case_studies/README.md`: there, a reader opens an issue.
- List 2, item 4: the first stage is `checks`, and the pipeline is stage 2. Mended in `README.md`, point 3 of the opening.
- List 2, item 5: the path length: step 5 (e) below. Its remark that a run writes longer paths is item 1 of "What I would still change".
- List 2, item 6: the window also shows `phase: base` (`$BudgetOrigins`, line 125; the phase is the origin of the newest budgeted row, lines 343 and 364 to 366). Mended in `README.md`.
- List 2, item 7: "Nobody opens this file" (`case_studies/README.md`, item 5, word for word from B) beside "the light gate hashes it": now "Never open it in HYSYS". The order's line on the two bench files in `README.md` ("no stage reads them") stays word for word: the light gate is no stage, and the same sentence says that it hashes both.
- List 2, item 8: `spec_loop/` was "the build stage", while the window's word "build" means line 1: now "the stages fork, d0 and loop" (`tools/sprint/run_case.py`, lines 23 to 29). Mended in the project structure of `README.md`.
- List 2, item 9: `tools/paper/` served "the paper", which elsewhere on the page is the paper of the original project: now "the authors' paper on this layer".
- List 2, item 10: "The JSON folders stay the record": now the sentence says what a run of record is, in the words of `case_studies/README.md`, "The workbook form".
- List 2, item 11 (optional): "light gate" and "bench files" are glossed nowhere: left. The line in `README.md` is the order's and says in the same sentence what the gate does with the two files; item 5 of the case README says it too. Item 6 of "What I would still change".
- List 2, item 12 (optional): "a stored fork" and "the fork's script": now "a stored output of the stage `fork`", and the fork's script with its folder `fork\outputs\*.py` (`tools/sprint/run_case.py`, line 419).
- List 2, items 13 and 14 (optional): "A4's two caps" and `level: LEVEL`: glossed from `STRUCTURE.md` (A4's triggers: a crash, a cluster of failed points, a base case that did not converge; its caps on calls and on time) and from `RULES.md`, section 2.1 (the levels).
- List 2, item 15: the dated result of the live COM verification in the kept section "Instruction files": kept, by step 4 (j) (it is no run of the layer). Item 7 of "What I would still change".

The mends are commit `8072171c` (14 lines changed in the two files; LF kept, 0 CR); no script and no test changed. Then step 9 again (above).

### Step 5 (e): the two numbers of the path length (the last change of the branch)

The command, in PowerShell, from the top of W:

```powershell
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; foreach ($ref in 'b7fbab26ed441ec5c5474b03d18e36eb664a93ce', 'HEAD') { git -c core.quotePath=false ls-tree -r --name-only $ref | Sort-Object Length -Descending | Select-Object -First 1 | ForEach-Object { '{0} {1} {2}' -f $_.Length, (259 - $_.Length - 2), $_ } }
```

It prints the length N of the longest path of the tree below the clone's folder, then 259 - N - 2, then the path. At B: `197 60` and a path under `docs/optimization/sprint/progress/` (a copy of a search's `launcher_search.json`, which group 1 removed): the two numbers of the sentence at B, so 259 - N - 2 is the rule of the sentence (259 - N - 1 would give one character more than the sentence gave at B). At `8072171c`, whose tree is the final one (the commit of (e) changes no path): `77 180 docs/optimization/sprint/dev_cases/cs4_separation/setting_cs4_separation.xlsx`, the only path of 75 characters or more. Commit `5f134530`: in item 2 of "Before the first run", 197 became 77 and 60 became 180; LF kept (0 CR).

### Step 3: the searches before each removal

The order's command, `git grep -n -E 'NAMES' -- sketch2sim tools tests 'case_studies/*.ps1' 'case_studies_excel/*.ps1' ':!case_studies/Test*' ':!case_studies_excel/Test*'`, was run once per group with the names of the group. No stage, no tool of a run and no test opens a file of any of the four groups, so I kept no file against the list. In detail:
- Group 1: about 80 hits, all comments, docstrings or printed texts that name `briefs/HANDBOOK_RAG_2026-12-04.md`, `briefs/AMENDMENTS.md`, `briefs/FIRST_ATTEMPT_RISKS.md`, `progress/<stream>.md` or `START_PROMPTS.md`. The one path constant is `tools/sprint/status.py:45` (`NOTES`), which reads notes at the heads of branches through git, as 245.3, step 3 says. A second search for quoted folder names (`"progress"`, `"briefs"`, `"startup"`, the archives) and for the file names of the group on a line that opens or builds a path found nothing.
- Group 2: comments; `tests/optim/test_run_case.py:937` lists `docs/optimization/sprint/FACTS.md` among the bench paths of `STRUCTURE.md`, section 10, and only resolves the name (`run_case.bench_paths`), it opens no file; `tests/optim/test_status.py` and `tests/paper/test_paper_tables.py` write their own `REHEARSALS.md`; `tools/sprint/status.py:46` and `tools/paper/paper_tables.py` (`--campaign`) as 245.3, step 3 says.
- Group 3: comments, docstrings, record fields (`"source"`, `"run_plan"`) and printed texts; `sketch2sim/optim/plain_base_bench.py` names `M1_RUN_PLAN.md:40` as the source of two DEFAULT caps; `sketch2sim/optim/reactor.py` and `tests/optim/test_reactor.py` cite the desk checks in comments and hold their data inline. A check of every place in the code that builds a path into `docs/` found only pages that stay (`STRUCTURE.md`, `RULES.md`, `FREEZE.md`, `MANIFEST_SCHEMAS.md`, `HYSYS_COM_OPTIMIZATION_FACTS.md`, `PARTS.md`, `dev_cases/`, `oracle2/`) and pages that tests write themselves.
- Group 4: `sketch2sim/optim/__init__.py:8` (docstring), `sketch2sim/optim/pareto_delivery.py:1109` and `:1138` (the text "AGENT_STRUCTURE_PLAN §7.2" written into a run's output), three probe docstrings, and a comment in `tools/optim/build_settings_template.py:89`.

### An incident in step 3 (no wall was crossed)

One of my own extra searches for group 3 lost its path filter: a pattern that held double quotes was passed through Windows PowerShell 5.1, which does not escape them for a native command, so git searched the whole tree, less the two exclusions of the test folders. Its output (404 lines) went to a file of the app (`tool-results\bwqk7xc9q.txt` in this session's folder), of which only a preview of 2 KB came on screen (lines of `benchmarks/` and `docs/HYSYS_COM_FACTS.md`). I counted its lines by folder without printing any: 0 lines from the twelve test folders and 0 lines from `FREEZE.md`. From then on every pattern with a quote goes through a pattern file (`git grep -f`).

## Amendment 248: the order of 10:38 UTC (P2 = `8d9da063dcb5131788a3b2aa96822e595dfe1aa3`)

Read from its line (line 15259 of `briefs/AMENDMENTS.md` at `8d9da063`) to the end, after 246 and 247 (RESUME). The advising session's message of the same minute named it too.

- STEP 1. `git fetch origin`; `git status --short` printed nothing; `git rev-parse HEAD` printed `5f134530ab74e0c5ddb7bee817745453eea4072c`; `git log origin/sprint/dec7 -1 --format=%H --grep='^Amendment 248:'` printed one line, `8d9da063dcb5131788a3b2aa96822e595dfe1aa3`: P2, then also the head of `sprint/dec7`.
- STEP 2. `git checkout P2 -- ` the four paths. `git ls-files -s`: `DATA.md` `b8c744c1099b06e68fb99b94e9b9d17644a38351`, `ORIGIN.md` `3c0e0d91869c4cc41e10bae7fd1394d9f669a4c2`, `READING_A_RUN.md` `a57fa72fa10842315bda9b21e5221b12b133443c`, `STRUCTURE.md` `3211fbc481a2bd634c44b044e83aaa24ba44e439`: the four ids of 248.2. `git diff --cached --numstat HEAD -- docs/optimization/sprint/STRUCTURE.md`: 23 added, 0 removed. Four commits, one path each, in the order of the command (`git commit -m ... -- PATH`, the other paths staged meanwhile): `5e320be6` `DATA.md`, `6c574725` `ORIGIN.md`, `15aa5ece` `READING_A_RUN.md`, `c48a0ba8` `STRUCTURE.md`. After them `git status --short` printed nothing, and `git diff --stat P2 HEAD -- ` the four paths printed nothing. Pushed (`5f134530..c48a0ba8`). I changed no word of the four files and did not read them; the searches of step 8 found no hit in them.
- STEP 6, TEST (c), after the push of step 2 and before step 3: 1 passed (table of tests).
- STEP 3. `git rev-parse P2:docs/optimization/sprint/briefs/README_LINES_248.md` printed `977a315d1b1f3c45a34f892e02952710b14c9f22`. THE SCRIPT is `C:\work\wt_rel_note\rel_s1_readme_places_248.py`, a file in N that is never committed, called from the top of W with the project's Python: `-I rel_s1_readme_places_248.py check W P2`, then the same with `apply`. It takes the page from `git show P2:PATH` as bytes, decoded as UTF-8; looks for headings only outside the fenced blocks; tests every place before it changes a file; and reads and writes the three READMEs as bytes. It prints names, line numbers and lengths, never a text. ITS CHECK: the page has 220 lines and 0 CR; 15 places, 7 + 5 + 3; each old text stands exactly once in its file (overlapping finds counted too); no two places of a file overlap; each stands on a line of its own: A1 line 102 (a whole line), A2 106 (whole), A3 108 (whole), A4 85 (part of the line), A5 113 (part), A6 303 (part), A7 110 (part); B1 12 (whole), B2 11 (whole), B3 50 (part), B4 139 (part), B5 137 (part); C1 195 (part), C2 180 (part), C3 24 (part). THE APPLY: 0 CR before and after in each file, and the same number of LF (314, 142, 201). `git diff --numstat HEAD -- ` the three paths: `7 7 README.md`, `3 3 case_studies/README.md`, `5 5 case_studies_excel/README.md`. Commit `ad01a3d1`; `git ls-files --eol`: `i/lf` for all three. Pushed (`c48a0ba8..ad01a3d1`).
- STEP 6, THE TWO LATER TESTS, after the push of step 3: 18 passed and 60 passed (table of tests).
- STEP 4, THE LINKS of `README.md` (my link check of 245.3, step 4): each of its 21 links to a file of the tree has its target in `git ls-files`, the three new pages among them. Its two other links are external (the licence badge, the original project). The old address stands in the clone command alone, which is no link. Beside the order, by heading lines and names alone: the sections that the new texts cite stand (`ORIGIN.md` 3, 3.1, 3.3, 3.4 and 5; `DATA.md` 6; `KNOWLEDGE_FLOW.md` 5), and the names `PROTECTED_SHA256` (`sketch2sim/optim/run_search.py`) and `PROTECTED` (`sketch2sim/optim/spec_loop/__main__.py`) exist.
- STEP 5, THE COUNT: `git ls-tree -r --name-only HEAD docs` prints 48 paths: the 45 and the three new pages.
- STEP 7 (step 9 of 245.3 at `ad01a3d1`), the three lists, as at `5f134530`: (a) `case_studies/README.md`, `case_studies_excel/README.md`, `tools/hysys_probes/results/probe16_cs4_oracle.hsc`; (b) `tests/optim/test_case_sheet_tokens.py`; (c) `.github/workflows/lint.yml`, `README.md`.
- STEP 8 (the searches of 245.3, step 8, at `ad01a3d1`, counts per file): no count differs from "Step 8" above. (a) the nine probe scripts, 1, 1, 4, 4, 4, 4, 4, 2, 2, and no other file; (b) the same twelve files under `tests/`, with the same counts; (c) `README.md` 1, `sketch2sim/optim/web_block_general.txt` 1, `tests/optim/test_web_wrapper.py` 4; (d) `README.md` 2, the two case READMEs 0; (e) `tests/optim/test_endpoint_check.py` 1, `tests/optim/test_web_wrapper.py` 1.
- STEP 9: the command of "Step 5 (e)" above printed `197 60` at B and `77 180 docs/optimization/sprint/dev_cases/cs4_separation/setting_cs4_separation.xlsx` at `ad01a3d1`: the same two numbers, so nothing changed.

## Commits on `release`, one line each

| commit | step | what it does |
| --- | --- | --- |
| `39a616e2` | 1 | takes the five plan pages from P, word for word |
| `3feac295` | 2 | commits the protected file `tools/hysys_probes/results/probe16_cs4_oracle.hsc` (blob `d1737fb8`) |
| `41cfab77` | 3, group 1 | removes 668 files |
| `dd85f6da` | 3, group 2 | removes 5 files |
| `c49a07ad` | 3, group 3 | removes 105 files |
| `fd4e3ee1` | 3, group 4 | removes `AGENT_STRUCTURE_PLAN.md` and `agent_structure.svg` |
| `695d24a6` | 4 | writes the top `README.md` again |
| `ff1e8ebc` | 5 | mends the two case READMEs |
| `0d8f67f4` | 6 | adds `tests/optim/test_case_sheet_tokens.py` |
| `9e492c65` | 7 | removes `.github/workflows/lint.yml`, the Lint badge and the line of the project structure that named the workflow |
| `8072171c` | 10 | mends `README.md` and `case_studies/README.md` after the review |
| `5f134530` | 5 (e) | the two numbers of the path length: 77 and 180 |
| `5e320be6` | 248: 2 | adds `docs/optimization/sprint/DATA.md` from P2 |
| `6c574725` | 248: 2 | adds `docs/optimization/sprint/ORIGIN.md` from P2 |
| `15aa5ece` | 248: 2 | adds `docs/optimization/sprint/READING_A_RUN.md` from P2 |
| `c48a0ba8` | 248: 2 | takes `docs/optimization/sprint/STRUCTURE.md` from P2 (23 lines added) |
| `ad01a3d1` | 248: 3 | the fifteen places of the three READMEs |

All are pushed; `origin/release` is `ad01a3d1ec25c74d78ba8cdde46ee7f21be49a7e`. No merge commit, no tag, no other branch name.

## Kept against a list

None. No stage, no tool of a run and no test opens a file of the four groups (step 3 above; agent (2) of step 10 found the same), so every file of the four groups is gone.

## My first answer's list of 19 points, whole

Sent at 05:35 UTC (an earlier form of 04:58 UTC had 12 points; the advising session asked for a list, and this one stands in its place), word for word:

```text
REL-S1 list: what should not go public as it stands at b7fbab26 (no test value; no file opened inside the test folders).
1. README.md l.3 and l.43–44: the lint badge and the clone URL name the private repo HaochenShinoah/Sketch2Simulation_FYR_fork.
2. README.md l.153–234, "Optimization layer (in progress)": out-of-date development journal. l.155: supervisor, "project 24", "Haochen releases the pipeline files". l.159: a Codex run. l.161: "still needs its own approval and paid base". l.165–177: table of internal records. l.180–184: run 3, the registry and the long Status paragraph (orchestrator, auto mode, approvals). l.186–204: probe table.
3. README.md l.244: the tree lists images cs1–cs4, but the repo holds cs1–cs9. l.277 says "at milestone M1". l.291 needs the probe16 .hsc, "copy by hand". l.123 and l.128 cite logs/hysys_com_discovery.*, which is git-ignored and not in the tree.
4. case_studies/README.md l.29: installs from docs\optimization\sprint\setup\requirements_machine_A.txt, an internal folder; the top README (l.47) uses pyproject.toml or requirements.txt.
5. case_studies/README.md l.40–41: probe16_cs4_oracle.hsc "from the authors"; git does not hold it, so a public clone passes no HYSYS stage.
6. case_studies/README.md l.23: Python 3.13, but CI uses 3.12 and pyproject.toml says 3.10 or later. l.24: "longest path 197 characters" changes with the tree.
7. case_studies/README.md l.48 and l.147: -Machine B. l.53 and l.121: the closed prefixes a_test, new_test and c_test. l.191 and l.193 point into docs/optimization/sprint (dev_cases/cs4/SOURCES.md; STRUCTURE.md section 10).
8. case_studies_excel/README.md l.46 and l.48: docs/optimization/sprint/USER_SHEET.md. l.14 and l.113: -Machine B. l.91: a record "in a folder outside the clone".
9. docs/optimization/sprint/ (696 files): the coordination archive of the sessions, which needs a decision to keep, curate or drop. It holds RULES.md; briefs/ with AMENDMENTS.md; startup/ (prompts per laptop, 9_ and 12_RESTART_computer_A*, custodian prompts 7_ and 13_); FREEZE.md (I do not read its test sections); progress/ (612 files: notes, run-folder copies, .patch and .diff files, 29 nested .gitattributes). The READMEs need USER_SHEET.md, setup/, dev_cases/cs4/SOURCES.md and STRUCTURE.md from it.
10. docs/optimization/AUTO_MODE_LOG.md: the orchestrator's auto-mode log.
11. Run logs that may hold local user paths or account or response ids: 84 .jsonl and .log files under docs/optimization/sprint/progress/ (llm_calls.jsonl, executor_run_*.log, step0_run_config.json) and 28 under tools/hysys_probes/results/. Also run_workflow.ipynb (outputs?). The 10 under benchmarks/m2/ are benchmark output.
12. Third-party text to check (not opened):
   - tests/optim/fixtures/first_e1/attempt3_scientific_sources.zip
   - docs/optimization/desk_checks_2026-11-26/turton_4th_edition_check/ and kinetics_laws_recheck/turton_table231*: book excerpts?
   - sketch2sim/optim/agents/handbook_cards.csv, handbook_sources.csv, handbook_left_out.csv, handbook_heuristics.csv and instructions/*_cards.md
13. Drawings (not opened): images/cs5.png–cs9.png have no stated provenance. case_studies(_excel)/Test1–6/downloads/*.png come from publications: permission?
14. tools/hysys_probes/results/probe11_cs4_oracle.hsc: a binary Aspen HYSYS case and a bench or oracle file (rule 21).
15. LICENSE l.3: the copyright line names only OptiMaL-PSE-Lab; a line of the authors' own for the new code is a decision.
16. .github/workflows/lint.yml l.3–7 and l.23–31: runs on every push to main: ruff, then pip install -e ".[dev]" and pytest -q on ubuntu-latest, without the optim extras and without Windows. Risk of a red badge (not checked).
17. pyproject.toml l.8: the description says "(OpenAI API fork)". Any change needs the order (RULES section 3, rule 9).
18. The top .gitignore and .gitattributes: nothing found.
19. Checked by git blob ids only: no test-folder file is copied elsewhere in the tree, and images/cs5–cs9 are not copies of test files.
Going on waiting; I change no file, make no branch and run no test.
```

What became of each point at the head of `release`:
1. The Lint badge left with step 7. The clone line keeps the old address (the order's exception): it waits for the name.
2. The section left with step 4.
3. The project structure names what the tree holds, `cs1.png` to `cs9.png` (step 4, change 8); "at milestone M1" is out (change 3); the line on the protected file is the order's line on the two bench files, and probe16 is in the tree (step 2); the sentence on `logs/hysys_com_discovery.md` names the tool now (change 2), and the comment of the command block (the old line 128) stays, since it says what the tool writes.
4. Kept: the order chose the one recipe of the case README, and the install file stays (245.4, item 1); the top README now gives the same recipe.
5. The file is in the tree (step 2); item 5 of "Before the first run" says so (step 5 (b)).
6. Python 3.13 against 3.10 waits for Haochen (the Python number); the CI's 3.12 left with the workflow. The path length: 77 and 180 (step 5 (e)).
7. `-Machine B` and the refused run names stay, as technical words (step 5 (c)); the two pointers into `docs/optimization/sprint` reach pages that stay (`dev_cases/cs4/SOURCES.md`, `STRUCTURE.md`).
8. `USER_SHEET.md` stays (step 1), so the links hold; line 14 says what `-Machine B` is; "a folder outside the clone" stays (now line 93): it says where the record file of the earlier conversion went.
9. Curated by 245.4: groups 1 and 2 left; 45 files stay under `docs/`.
10. Left with group 1.
11. The logs under `progress/` left with group 1. The 28 under `tools/hysys_probes/results/`, `run_workflow.ipynb` and the 10 files of `benchmarks/m2/` stay; the searches of step 8 found in them no user-folder path, no mail address and no key; account or response ids were not searched (the order gives no pattern for them).
12. The archive is settled (245.7, item 5: the project's own code). The desk checks left with group 3. The handbook tables wait for Haochen (245.7, item 4 (f)).
13. They wait for Haochen (245.7, item 4 (f)).
14. Stays; the first page names both HYSYS cases of cs4 plainly as bench files (245.7, item 4 (g)).
15. Waits for Haochen.
16. Removed by step 7.
17. Waits for Haochen.
18. Nothing to do.
19. Checked again at the final head `5f134530` by blob ids alone (`git ls-tree -r -z HEAD`, read by a script of mine that opens no file): 42 blob ids inside the twelve test folders, 778 outside, none in both.

## Waits for Haochen

1. THE NAME of the new repository, with its places at the head of `release`: the title line `# Sketch2Simulation (OpenAI API fork)` (`README.md`, line 1); the clone line (`README.md`, line 26, the old address); `sketch2sim/optim/web_block_general.txt`, line 159 (the block list of the web); `tests/optim/test_web_wrapper.py`, lines 670, 673, 676 and 680 (they check that line). The Lint badge is gone (step 7).
2. THE SENTENCE ON TIME AND COST: the README holds none (245.2, item 5).
3. ~~THE FOUR PAGES of the advising session: `docs/optimization/sprint/DATA.md`, `ORIGIN.md` and `READING_A_RUN.md` (the README links them already; the tree lacks them) and the new rows of `STRUCTURE.md`.~~ Done by amendment 248, step 2 (commits `5e320be6`, `6c574725`, `15aa5ece` and `c48a0ba8`); the pages wait for Haochen's review as the rest of the branch does.
4. `pyproject.toml`: the description (line 8) says "(OpenAI API fork)", and `requires-python` (line 10) says 3.10 and later.
5. `LICENSE`, line 3: the copyright line names only OptiMaL-PSE-Lab.
6. THE PYTHON NUMBER: the badge is out; `pyproject.toml` says 3.10 and later; the one recipe needs 3.13.
7. THE LINT'S VERSION: the workflow named 0.17.1, the set of the main checkout holds 0.17.4. The workflow is removed (step 7, exit 1 with 38 findings, all in files that I may not change); `git revert 9e492c65` brings back the file, the badge and the line.
8. THE NINE PROBE SCRIPTS under `tools/hysys_probes/`, frozen, each with a path into his user folder (step 8 (a)): `hysys_cs4_run3_d1.py` 1, `hysys_cs4_run4_d1.py` 1, `hysys_owner_conditioned_d1_host.py` 4, `hysys_owner_diagnostic_host.py` 4, `hysys_owner_first_e1_attempt2.py` 4, `hysys_owner_first_e1_attempt3.py` 4, `hysys_owner_first_e1_host.py` 4, `hysys_owner_run2a_host.py` 2, `hysys_run2a_supervisor.py` 2.
9. THE BLOCK LIST OF THE WEB: `sketch2sim/optim/web_block_general.txt`, line 159, names the old address (item 1).
10. From 245.7, item 3: a machine for the full suite on the tree of `release`; his own step with the audit of forbidden values; his word for the upload; then a fresh clone and the final run.

## What I would still change (none of it is mine to change under this order)

1. THE PATH RULE of item 2 of "Before the first run" counts the tree alone, as the order says. A run writes deeper paths below the clone's folder: at B the longest path of the tree (197 characters) was a copy, under `progress/`, of a run's own file `.../search/<64 hex digits>/launcher_search.json`. So the new limit of 180 holds for a fresh clone and not for the folder of a run: by the names at B, such a file of a run lies about 106 characters below the clone's folder (`runs\Test1_B1\search\<64 hex digits>\launcher_search.json`), so a clone in a folder much longer than about 150 characters would likely break a run. A later page could give the longest path that a run writes (I may not open a run folder), or keep a margin for it.
2. `.gitattributes`, lines 5 and 6, still hold the rule for the removed folder `docs/optimization/archive_v0.7_proposal/`: it matches nothing now and does no harm. Step 2 forbids a change of `.gitattributes`, and step 9 (c) allows none, so it stays (agent (2)).
3. Comments that name removed pages: `pyproject.toml`, line 28, and `.gitignore`, line 9, beside those in the code (245.4, item 6). The README's sentence on the design log answers for them. A later clean-up must leave `sketch2sim/optim/__init__.py` alone (its SHA-256 is pinned in `sketch2sim/optim/m2_run6_evidence.py`, line 39, and in three probe scripts) and `tools/paper/no_cs4_tokens.txt` (every audit records its hash, and `record_check` checks it) (agent (2)).
4. The 38 findings of the lint (none in my file): with the workflow gone, nothing checks them on GitHub; mending them changes code that the seven runs tested, which no order allows.
5. `tools/paper/render_parts.py` will report the six evidence paths of `PARTS.md` as missing (245.7, item 4 (h)).
6. The words "light gate" and "bench file" are explained on no page of the three, beyond what the gate does with the two files (`STRUCTURE.md`, section 10, and `RULES.md`, section 5, define them). One plain sentence on the first page would help a stranger.
7. The section "Instruction files" of the kept pipeline part states the dated result of a live COM verification of October; step 4 (j) keeps it. It is no run of the layer; whether it stays is Haochen's call.

## Tests run (245.5 and 248.3, step 6), with times (UTC)

| test | start | end | exit |
| --- | --- | --- | --- |
| (b) `tests/optim/test_run_search.py::test_the_expected_protected_hashes_are_those_of_rules_md_section_5`, after step 1 | 05:55:29 | 05:55:37 | 0 (1 passed) |
| (c) `tests/optim/test_run_case.py::test_the_page_that_the_chain_reads_puts_the_bench_workbook_on_the_bench_list`, after step 1 | 05:55:41 | 05:55:47 | 0 (1 passed) |
| (d) `tests/optim/test_case_studies.py -q --tb=no`, after step 5 | 06:23:21 | 06:23:24 | 0 (18 passed) |
| (d) `tests/optim/test_case_studies_excel.py -q --tb=no`, after step 5 | 06:23:28 | 06:23:33 | 0 (60 passed) |
| (a) `tests/optim/test_case_sheet_tokens.py`, step 6, before its commit | 06:24:27 | 06:24:32 | 0 (1 passed) |
| (c) `tests/optim/test_run_case.py::test_the_page_that_the_chain_reads_puts_the_bench_workbook_on_the_bench_list`, 248.3, step 6, after the push of step 2 | 10:39:54 | 10:39:57 | 0 (1 passed) |
| (d) `tests/optim/test_case_studies.py -q --tb=no`, 248.3, step 6, after the push of step 3 | 10:41:33 | 10:41:37 | 0 (18 passed) |
| (d) `tests/optim/test_case_studies_excel.py -q --tb=no`, 248.3, step 6, after the push of step 3 | 10:41:42 | 10:41:51 | 0 (60 passed) |

Each ran alone, from the top of W, as `$env:PYTHONPATH = 'C:/work/Sketch2Simulation_FYR_fork/.claude/worktrees/release-prep-3a5d8d'; & 'C:/work/Sketch2Simulation_FYR_fork/.venv/Scripts/python.exe' -m pytest '<test id>' -q`.

## HYSYS runs

None. This stream starts no HYSYS.

## Decisions received, and my own

- Before the order: W (then at `main`, `a31976a8`) had no `docs/optimization/sprint/`, so I read RULES.md, sections 3, 5, 6, 7 and 9 at the head of `origin/sprint/dec7` (`70313961`).
- Haochen's yes of about 04:43 UTC and the advising session's decisions: amendment 245, 245.1 and 245.2.
- Mine, in the night, with nobody to ask (each is written above where it applies): in step 10 I mended only what the code bears out, in my own files, and left the order's own words (the line on the two bench files) and the pipeline section that step 4 (j) keeps; in step 5 (e) I took the rule 259 - N - 2 from the two numbers that the sentence held at B; I left `.gitattributes` as it is (step 2 forbids a change, and step 9 (c) allows none).
- Mine in 248: the script of step 3 runs with `-I` (it imports nothing of the project and needs no `PYTHONPATH`), prints no text of a place, and tests all fifteen places before it writes a file; beside step 4 I checked, by heading lines and names alone, that the sections and the two names that the new texts cite exist. I did not read the four files of step 2.

## Requests to other streams

None.

## Questions for Haochen

None of my own. The list "Waits for Haochen" (above) holds his open decisions.

## Resume prompt

```
You continue sprint work stream REL-S1 on machine A: the branch release (worktree W) and this note (worktree C:\work\wt_rel_note).
Read docs/optimization/sprint/RULES.md, briefs/AMENDMENTS.md from the line "## 245." to the end, and progress/REL-S1.md in full.
git fetch; stay on release in W and on sprint/rel-s1 in C:\work\wt_rel_note; never switch the main checkout.
Never open a file in case_studies\Test1..Test6 or case_studies_excel\Test1..Test6, nor FREEZE.md.
Amendments 245 and 248 are done: never do a step of them a second time. Read AMENDMENTS.md from the line "## 249." to the end:
an amendment that names REL-S1 is the next order; if none does, wait for one as 245.3, step 11 says.
No HYSYS; no pytest beyond what an order names, one at a time, with times in this note.
```
