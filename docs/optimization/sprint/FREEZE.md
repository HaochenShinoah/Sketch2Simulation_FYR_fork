# Test-case freeze

Repository path: `docs/optimization/sprint/FREEZE.md`. Owner: Haochen and the advising session. Build sessions read this file; they never edit it, except to add a row to the log table at the end.

## Status

- Frozen on 1 December 2026, hashes computed at 19:19 (laptop clock), before any test-facing code was written.
- The freeze takes effect with the commit that adds this file on `sprint/dec7`. That commit is the reference for every later check.
- Hashes are SHA-256, computed read-only with `Get-FileHash -Algorithm SHA256`.
- Files added later the same evening are each frozen with the commit that adds their row: test 2's figure (19:53), then test 2's settings workbook and source sheet and version 2 of test 1's settings workbook (20:55). No work stream for new flowsheets had started at either time.

## Test 1: ES22

Folder: `C:\work\test sets\final\Established\ES22` (every file in it; nothing else in the test set is frozen here).

| File | Size (bytes) | SHA-256 |
|---|---|---|
| `ES22.png` | 75385 | `35F39CA2CD4D87E5864121D5BCF62BBC43F8F51E94AB93DB08C13893C9D70922` |
| `setting_ES22.xlsx` (version 1, never used for a run) | 32794 | `C2A0427632433701968DC466E9742B961BE32EE6086D759418B26F34713D4731` |

Version 1 of the workbook is in an older layout of the project's settings template. The project's loader refuses it (11 missing rows, columns and tables), so it cannot start a run. Version 2 is the file that test 1 runs with. It is the settings template of this repository with the same case values as version 1: the run name, the production target and its unit, the product name, the source note of the operating hours, and the notes. The minimum purity is blank in both. Seven cells differ from the template. Version 1 stays untouched in its folder.

| File | Size (bytes) | SHA-256 |
|---|---|---|
| `C:\work\test sets\setting_ES22_v2.xlsx` (version 2, the run input) | 57193 | `95ED8D6499703ABF3B759FFA7EA25053A4E6E8317330774D3539DE7D818D19B7` |

## Test 2: the benzene column of Matsuda et al. (2010)

Source (citation): Matsuda et al. (2010), "Advanced energy saving in distillation process with self-heat recuperation technology", Chemical Engineering Transactions 21, 31-36, https://www.aidic.it/cet/10/21/006.pdf. Only Figure 1, "Conventional process (Base case)", page 32, and Table 1, page 33, are used. The case was picked on 1 December 2026 from outside the project's test set.

Folder: `C:\work\test sets` (only the files in the table below; the other content of that folder is not part of test 2).

Frozen on: 1 December 2026. The figure was saved at 19:35 and its hash computed at 19:41 (laptop clock, UTC), before any work stream for new flowsheets had started. Each file is frozen with the commit that adds its row.

| File | Size (bytes) | SHA-256 |
|---|---|---|
| `T2.png` | 150500 | `49B5FD7A18546B6586EBBB61BEF14E4290A5CDAB4B56EBA4BCBDE1C8B121726B` |
| `setting_T2.xlsx` | 57186 | `272ED3FE8AE5B4DD84974BF816E0F675AA1464A4749994684F6365B3E26F66E6` |
| `T2_sources.md` | 16449 | `29EC1AB5DD1370CFDD1B9775B032486A4E6293EF054FC09EA02DE7F594283302` |

The settings workbook of test 2 is the settings template of this repository with six cells of its sheet `run` changed (run name, production target and its unit, product name, minimum purity, notes). The source sheet fixes, in its part (b), the values of the paper that may be used as specifications, before the answer-sheet format exists; its part (c) names, without values, what is kept for comparison. Full citation: Matsuda, K., Kawazuishi, K., Kansha, Y., Fushimi, C., Nagao, M., Kunikiyo, H., Masuda, F. and Tsutsumi, A. (2010), Chemical Engineering Transactions 21, 31-36, DOI 10.3303/CET1021006.

Test 3 (optional reactor case): if Haochen freezes one, it gets a table with the same columns here. If not, it is reported as "not attempted".

## Answer sheets (written and hashed before the first run of each test)

| Case | Path (outside the repository) | Version | Size (bytes) | SHA-256 | Hashed on |
|---|---|---|---|---|---|
| ES22 | | 1 | | | |
| Test 2 | | 1 | | | |

## Rules of the freeze

1. The test files stay where they are. They are not copied into the repository, into a run folder of a build session, or into a fixture. Machine B gets them by a copy Haochen makes by hand to the same path; its hashes must match the table above.
2. Nothing of a test case goes into code, prompts or fixtures: no drawing content, no numbers, no component lists, no file paths hard-coded for a test. Build sessions do not open the test drawings or workbooks.
3. A test case is run only by the complete command, from three inputs: the drawing, the settings workbook and the user's written answer sheet. No pre-fed HYSYS file and no calculated data are given to it.
4. The answer sheet is written by Haochen, kept outside the repository, and hashed in the table above before the first run. After that it changes only to answer a question that a run wrote in `questions.json`. Each such change is a new version, hashed and listed before the next attempt.
5. Values of a test case that may be used as specifications (in the settings workbook, in the answer sheet, or read by the command from the drawing). They are printed on the test drawing or, for test 2, listed in part (b) of its source sheet: the feed (flow, composition, temperature, pressure); the temperatures and pressures printed at units and streams (for example a cooler outlet temperature or a compressor discharge pressure), and a printed pressure drop that equals the difference of two such pressures; the product purity; a column's number of stages and feed stage, as the starting design (the search may change them; when a drawing prints none, a general rule of the system sets them); and the flow of the one target product, used only as the production target of the settings workbook. The run meets that target exactly by scaling the reference feed. So the printed feed flow is a reference, and the target-product flow is an input, not a comparison value.
6. Printed values kept for comparison after the run only: duties and powers; reflux and boil-up; the flow of every product other than the target product of rule 5; and every stream-table value not named in rule 5. None of them is a specification, a starting value or a bound. None is in a settings workbook, an answer sheet, part (b) of a source sheet, a prompt or a fixture. The comparison reads them only after the run has written its front and report (F1/F2 and A3). A frozen drawing prints some of them. When the command reads a drawing, it removes every printed number that is not of a kind named in rule 5, by a general rule on the kind of quantity, before any agent that writes specifications gets the reading. The run folder lists the removed labels.
7. Before each test run, the session recomputes the SHA-256 of every file in the case's table and of the current answer sheet, and compares them with this file at the freeze commit. Any mismatch: stop, no run. The output of the check is saved in the run folder as `freeze_check.txt`.
8. Every test run starts under the light gate on machine B, from a commit that is pushed. The commit id goes into the log table.
9. After a run, only general changes are allowed: a change that is not specific to the test case and holds no test value. Each is tried on an oracle case first (cs4, or the cs4 crop), and the oracle result is logged before the test is run again.
10. A rerun is reported as attempt N, with the reason and the general change named. No attempt is deleted or hidden; a run that stops is reported as a stop at its stage.
11. From Friday 4 December, 22:00, test-facing code is frozen. After that, rule 9 applies to every change.
12. A frozen settings workbook is never copied and edited for a run. The search-size settings of a test run (the evaluation budget and the sizes of the search phases) are given on the command line as logged overrides. Their values for the tests are written into this file before the first test attempt.

Rules 5 and 6 were reworded, and rule 12 added, on 1 December 2026 at 20:55, before any test-facing code existed. The changes: the flow of the target product may be the production target (test 1's workbook already used it so); a printed stage count and feed stage are the starting design; a printed pressure drop is treated like the pressures it connects; printed results are removed from the drawing reading before any specification is written; search-size settings come from the command line.

## Log of test runs (empty until the first run)

| Date | Case | Attempt | Commit | Answer-sheet version | Outcome (stage reached or stop) |
|---|---|---|---|---|---|
| | | | | | |

## Disclosures

- 1 December 2026. `FACTS.md`, as first committed at 19:33 (commit 075121c), held the case-selection notes with values printed on the drawing of test 1: its feed, its stage numbers, and reflux and duty figures. They were removed in commit cdf6f11 (20:21), before any work stream for new flowsheets had started. Two work streams had started at 19:45 (A-S1, the search launcher, and A-S2, the screening cost estimate; both work on the development case cs4) and could read the file for about three quarters of an hour. Both were told to use nothing of it and to say in their progress notes whether they had read it. The earlier text stays visible in the git history.
- The advising session picks the cases and writes this freeze, so it has seen both test drawings. Build sessions have not: `RULES.md`, section 3, rule 15.
- Test 2's settings workbook and source sheet were drafted by the advising session from Figure 1 and Table 1 of the source and checked against both by two independent agents; Haochen confirmed the workbook's values. Table 1 prints the purity 99.94 on the row "Toluene"; it is read as the benzene content of the overhead product, and the source sheet gives the reason. The component "C8H18" is printed without an isomer; the choice is recorded in the answer sheet before the first run.
- Test 1's workbook exists in two versions (see its section). Version 2 was built by the advising session from the current template and version 1's case values; Haochen approved this.
- A reactor case as a third test was looked for on 1 December. No published case with a simple flowsheet figure and fully printed kinetics was found that is free of earlier work in this repository. Unless such a case is frozen here later, test 3 is reported as "not attempted".
