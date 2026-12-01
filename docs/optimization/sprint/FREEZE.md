# Test-case freeze

Repository path: `docs/optimization/sprint/FREEZE.md`. Owner: Haochen and the advising session. Build sessions read this file; they never edit it, except to add a row to the log table at the end.

## Status

- Frozen on 1 December 2026, hashes computed at 19:19 (laptop clock), before any test-facing code was written.
- The freeze takes effect with the commit that adds this file on `sprint/dec7`. That commit is the reference for every later check.
- Hashes are SHA-256, computed read-only with `Get-FileHash -Algorithm SHA256`.

## Test 1: ES22

Folder: `C:\work\test sets\final\Established\ES22` (every file in it; nothing else in the test set is frozen here).

| File | Size (bytes) | SHA-256 |
|---|---|---|
| `ES22.png` | 75385 | `35F39CA2CD4D87E5864121D5BCF62BBC43F8F51E94AB93DB08C13893C9D70922` |
| `setting_ES22.xlsx` | 32794 | `C2A0427632433701968DC466E9742B961BE32EE6086D759418B26F34713D4731` |

## Test 2: the benzene column of Matsuda et al. (2010)

Source (citation): Matsuda et al. (2010), "Advanced energy saving in distillation process with self-heat recuperation technology", Chemical Engineering Transactions 21, 31-36, https://www.aidic.it/cet/10/21/006.pdf. Only Figure 1, "Conventional process (Base case)", page 32, and Table 1, page 33, are used. The case was picked on 1 December 2026 from outside the project's test set.

Folder: `C:\work\test sets` (only the files in the table below; the other content of that folder is not part of test 2).

Frozen on: 1 December 2026. The figure was saved at 19:35 and its hash computed at 19:41 (laptop clock, UTC), before any work stream for new flowsheets had started. Each file is frozen with the commit that adds its row.

| File | Size (bytes) | SHA-256 |
|---|---|---|
| `T2.png` | 150500 | `49B5FD7A18546B6586EBBB61BEF14E4290A5CDAB4B56EBA4BCBDE1C8B121726B` |

To be added the same evening, each with its hash: the settings workbook of test 2 (same format as test 1's) and its source sheet (the printed values of the paper that may be used as specifications under rule 5, fixed before the answer-sheet format exists).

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
5. Printed values of a test drawing that may be used as specifications (in the answer sheet or read by the command): the feed (flow, composition, temperature, pressure); the temperatures and pressures printed at units and streams (for example a cooler outlet temperature or a compressor discharge pressure); the product purity.
6. Printed values kept for comparison after the run only: duties and powers, reflux, boil-up, distillate and bottoms flows, and every stream-table value not named in rule 5. They are read only after the run has written its front and report (F1/F2 and A3), and they never reach an agent of that run.
7. Before each test run, the session recomputes the SHA-256 of every file in the case's table and of the current answer sheet, and compares them with this file at the freeze commit. Any mismatch: stop, no run. The output of the check is saved in the run folder as `freeze_check.txt`.
8. Every test run starts under the light gate on machine B, from a commit that is pushed. The commit id goes into the log table.
9. After a run, only general changes are allowed: a change that is not specific to the test case and holds no test value. Each is tried on an oracle case first (cs4, or the cs4 crop), and the oracle result is logged before the test is run again.
10. A rerun is reported as attempt N, with the reason and the general change named. No attempt is deleted or hidden; a run that stops is reported as a stop at its stage.
11. From Friday 4 December, 22:00, test-facing code is frozen. After that, rule 9 applies to every change.

## Log of test runs (empty until the first run)

| Date | Case | Attempt | Commit | Answer-sheet version | Outcome (stage reached or stop) |
|---|---|---|---|---|---|
| | | | | | |

## Disclosures

- 1 December 2026. `FACTS.md`, as first committed at 19:33 (commit 075121c), held the case-selection notes with values printed on the drawing of test 1: its feed, its stage numbers, and reflux and duty figures. They were removed in the commit that adds this note (about 20:30), before any work stream for new flowsheets had started. Two work streams had started at 19:45 (A-S1, the search launcher, and A-S2, the screening cost estimate; both work on the development case cs4) and could read the file for about three quarters of an hour. Both were told to use nothing of it and to say in their progress notes whether they had read it. The earlier text stays visible in the git history.
- The advising session picks the cases and writes this freeze, so it has seen both test drawings. Build sessions have not: `RULES.md`, section 3, rule 15.
