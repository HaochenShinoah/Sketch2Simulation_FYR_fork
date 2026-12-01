# Test-case freeze

Repository path: `docs/optimization/sprint/FREEZE.md`. Owner: Haochen and the advising session. Build sessions read this file and never edit it. Rows of the log table are added by Haochen, or by the advising session on his word, from the rows that the custody-side readers write in `ATTEMPTS_B.md` and `ATTEMPTS_C.md`.

## Status

- Frozen on 1 December 2026, hashes computed at 19:19 (laptop clock), before any test-facing code was written.
- The freeze takes effect with the commit that adds this file on `sprint/dec7`. That commit is the reference for the rows it holds; each check before a test run compares with this file at the tag `test-freeze` (rule 7).
- Hashes are SHA-256, computed read-only with `Get-FileHash -Algorithm SHA256`.
- Files added later the same evening are each frozen with the commit that adds their row: test 2's figure (19:53), then test 2's settings workbook and source sheet and version 2 of test 1's settings workbook (20:53). No work stream for new flowsheets had started at either time.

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

## Test 2: the conventional column of Matsuda et al. (2010)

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

## Answer sheets (drafted by the custodian, confirmed by Haochen, hashed before the tag; rule 4)

| Case | Path (outside the repository) | Version | Size (bytes) | SHA-256 | Hashed on |
|---|---|---|---|---|---|
| ES22 | | 1 | | | |
| Test 2 | | 1 | | | |

## Source sheets (written and hashed before any answer sheet exists; rule 17)

Test 2's source sheet is `T2_sources.md`, the file already in test 2's table above. Its size and hash are not repeated here. The other rows are to come.

| Case | File (outside the repository) | Size (bytes) | SHA-256 | Hashed on |
|---|---|---|---|---|
| ES22 | source sheet | to come | to come | to come |
| ES22 | machine-readable copy | to come | to come | to come |
| Test 2 | source sheet: `T2_sources.md` | in test 2's table | in test 2's table | 1 December 2026, with the commit of 20:53 |
| Test 2 | machine-readable copy | to come | to come | to come |

## Development cases (entered before each case's first run; rule 12)

| Case | Source | Drawing SHA-256 | Components | Package | Unit types and options | Designed by |
|---|---|---|---|---|---|---|
| cs4 (Oracle 1) | the fork's `images/cs4.png`; Turton's HDA plant | `f57a595a2ccbd01c6acc83fd64823fc641f6a3c193a2c02d220aa558e3cecf14` | toluene, hydrogen, methane, benzene | SRK | reactor, fired heater, coolers, flash drums, compressor, one column with a partial condenser, two recycles | the fork's authors |
| The cs4 crop (Oracle 2) | a script crop of `images/cs4.png` (`docs/optimization/sprint/oracle2/crop.json`) | (from `crop.json`, when committed) | as cs4's separation section | SRK | compressor, coolers, flash drums, one column with a partial condenser | stream B-S1 |
| Oracle 3 | `docs/optimization/sprint/dev_cases/oracle3/source.md`; every value chosen by its designer, none from a publication | (from `drawing.json`, when committed; two renderings) | (from `source.md`) | Peng-Robinson | pumps, steam heater, coolers, one column with a total condenser and a reflux drum | stream C-R, a session that opens no test file and knows the tests only by the names and unit types of `RULES.md`, from a list of general options |

The overlap of each development case with each test (shared components, package, unit types) is written by the custodian before the tag, kept with the test inputs, hashed here, and published after the last attempt closes. The note also states which development case shares components with a test, and whether the session that chose the test knew it.

| File (outside the repository) | Size (bytes) | SHA-256 | Hashed on |
|---|---|---|---|
| overlap note | | | |
| list of forbidden values for the audit script | | | |

## Search profile, order and commands (written before the tag; rules 15, 20 and 22)

The lines below are the plan before the tag. The profile, the order and the two literal command lines are confirmed here in the commit that gets the tag, and they do not change after it.

- Search profile of every new case, development or test: `--solve-budget 80 --morris-r 4 --backbone-evals 15 --seed 1`, all four phases, search deadline 4 hours. It may be changed once, before the tag, if the stand-in shows that a phase gets no evaluations.
- Order: ES22 on machine B, 30 minutes after the tag; test 2 on machine C, one hour after ES22's start (on machine B after ES22's attempt has ended, if rule 8 rules machine C out).
- `tools/sprint/run_case.py`, SHA-256 at the tag: (filled at the tag).
- Command for ES22, on machine B (the literal line is written here before the tag, from the command's own help):

```
.venv\Scripts\python.exe tools\sprint\run_case.py --kind test --case es22 --image <drawing> --workbook <workbook v2> --answers <answer sheet> --source-sheet <machine-readable source sheet> --run-folder runs\new_test_es22_a<N> --marker logs\notes_B\HYSYS_IN_USE_test.md --solve-budget 80 --morris-r 4 --backbone-evals 15 --seed 1 --deadline-min 300 --agents on --live-llm
```

- Command for test 2, on machine C: the same line with `--case test2`, test 2's files, `--run-folder runs\c_test2_a<N>` and `--marker logs\notes_C\HYSYS_IN_USE_test.md`. If rule 8 moves test 2 to machine B: `--run-folder runs\new_test_t2_a<N>` and `--marker logs\notes_B\HYSYS_IN_USE_test.md`.
- If checkpoint 1 or the reserve rule (`RULES.md`, section 1) turns a test into a base-case attempt, the profile and the two command lines are rewritten here for a run that ends at the base case (`--stop-after loop`), before the tag.

## Rules of the freeze

1. The test files stay where they are. They are not copied into the repository, into a run folder of a build session, or into a fixture. Machines B and C get them by a copy Haochen makes by hand to the same path; the hashes must match the tables above.
2. Nothing of a test case goes into code, prompts or fixtures: no drawing content, no numbers, no component lists, no file paths hard-coded for a test. Build sessions do not open the test drawings or workbooks.
3. A test case is run only by the complete command, from three inputs: the drawing, the settings workbook and the user's written answer sheet. No pre-fed HYSYS file and no calculated data are given to it.
4. The answer sheet is drafted by the custodian (rule 16), confirmed by Haochen, kept outside the repository, and hashed in the table above before the tag. It holds only lines of the source sheet that are classed specification, and DEFAULT rows (rule 17). After that it changes only to answer a question that a run wrote in `questions.json`. Such an answer obeys rules 5, 6 and 17: a value classed comparison only, or one the source does not give, is answered "not given" or with a DEFAULT row that existed before the tag. Each change is a new version, hashed and listed before the next attempt, and it counts toward the limit of rule 10.
5. Values of a test case that may be used as specifications (in the settings workbook, in the answer sheet, or read by the command from the drawing). They are printed on the test drawing or classed "specification" in the test's source sheet (rule 17): the feed (flow, composition, temperature, pressure); the temperatures and pressures printed at units and streams (for example a cooler outlet temperature or a compressor discharge pressure), and a printed pressure drop; the product purity; and, when the source prints or states them, a column's number of stages, feed stage and condenser type, the property package and the component names. A printed number of stages and feed stage are the starting design: the search may change them, and when a source prints none, a DEFAULT rule of the system sets them. The flow of the one target product may be used only as the production target of the settings workbook (rule 6a).
6. Printed values kept for comparison only: duties and powers; reflux and boil-up; the flow of every product other than the target product of rule 5; and every stream-table value not named in rule 5. None of them is a specification, a starting value or a bound. None is in a settings workbook, an answer sheet, a prompt or a fixture. They are read only after the test is closed (rule 21). They never reach an agent that proposes a specification, a search variable or a bound. The drawing readers (the fork's own reader, and the reader step of the value agent) see the whole drawing; their output passes the class filter of `RULES.md`, section 3, rule 16, which keeps only the kinds named in rule 5 and removes every other printed number, by a general rule on the kind of quantity. The flow of the target product is removed too (rule 6a). What the filter removes is logged in the run folder.
6a. The production target of a test's settings workbook is the flow of the one target product, as the test's source gives it. It only scales results to a production rate. It is never written into HYSYS, never given to an agent or to the spec loop as a specification, and never an acceptance rule for the base case. Purity in a workbook is a mole fraction, as the workbook format defines; where a source prints a purity on a mass basis, the source sheet converts it once and shows the arithmetic.
7. Before each test run, the chain command recomputes the SHA-256 of every file in the case's tables and of the current answer sheet, and compares them with this file at the tag. Any mismatch: stop, no run. The output of the check is saved in the run folder as `freeze_check.txt`, with the commit, the output of `git status`, the machine and the HYSYS build.
8. Every test run starts under the light gate, on machine B for ES22 and on machine C for test 2, from the tag `test-freeze` or from a logged fix commit, by the command of rule 20. A machine runs a test only after one rehearsal of a development case by the same command on that machine is logged as rule 13 says. If machine C has no such rehearsal, test 2 runs on machine B after ES22's attempt has ended, and the log says so. The commit id goes into the log table.
9. After the tag, only general changes are allowed: a change that is not specific to a test case and holds no test value. Its owner writes it only after a failing stand-in test, or a development-case run, that shows the same error class is committed (`RULES.md`, section 3, rule 17). Before the test is run again, the change is tried on every development case whose command runs the changed file (cs4 when the file is on cs4's path; the cs4 crop or Oracle 3 for the new-flowsheet path), and the result is logged. A change that makes a development case worse is not used.
10. Each test has at most three attempts. A rerun with no change counts as an attempt, unless a log line written by code shows a licence refusal, a HYSYS crash before the first solve, or a machine restart. A hang or a deadline counts as an attempt. Haochen classifies a failure in the log before anyone reads the results of that run. No attempt is deleted or hidden; a run that stops is reported as a stop at its stage. Each attempt reports the level it reached (`RULES.md`, section 2.1). The paper reports each test's level at attempt 1 first, then its best level and the attempt that reached it; attempts 2 and 3 are reported as informed by the test.
11. Test-facing code is frozen by the git tag `test-freeze` on a pushed commit of `sprint/dec7`. The candidate `rc1` is tagged on Friday 4 December at 21:00, and both new-flowsheet development cases are rehearsed from it overnight. Between `rc1` and the tag only failures found on development cases are fixed, each logged as rule 13 says. Haochen sets the tag on Saturday 5 December by 10:00, at the latest 12:00, before attempt 1 of any test. After the tag, rule 9 applies to every change.
12. Development cases. Each is entered in the table "Development cases" before its first run. A development case may share unit types, options and a property-package family with a test. It does not come from the publication or the test-set entry of a test. It does not have the component set of a test. It is not made by tracing, cropping or restyling a test drawing. It takes no number from a test source or from a test's comparison values.
13. Rehearsals. The complete command may be run on development cases on any machine, as often as needed, until the tag. Each rehearsal keeps its run folder and gets a row with the date, case, machine, commit, stage reached, failure, change made and its owner: in `docs/optimization/sprint/REHEARSALS.md` for the runs of stream C-R, and in the section "Rehearsals" of `progress/B-S1.md` for the runs of stream B-S1 on the cs4 crop (each stream writes only its own file).
14. Attempt 1 of both tests runs from the same tag, with no change to code, prompts, settings defaults or model ids between the two. Test 2's attempt 1 starts at its logged time whatever ES22 shows. A delay is logged with its reason, and nothing is committed, or copied to that machine, in between.
15. The order of the attempts 1 is fixed in this file before the tag and is not changed after a result is seen. A general change made after one test's attempt is listed when the other test is next run.
16. Custody. From 2 December a custodian session drafts and keeps every test input (source sheets, workbooks, answer sheets) and reads the test attempts. It writes no code, brief or prompt for a build stream. Haochen checks every value against the source and confirms it in writing. The session that drafted an input is named under Disclosures.
17. Source sheet. For each test, before any answer sheet exists, a source sheet is written outside the repository and hashed in this file, with a machine-readable copy in the format of `ANSWERS_FORMAT.md`. It lists every printed value of the source with its place and its class: specification (rule 5), comparison only (rule 6) or, for the one printed flow of the target product, production target (rule 6a). The machine-readable copy holds the value of every line, comparison-only lines included, taken from the cited source; where the source sheet names a line without its value, the copy adds the value and marks the line. For each value a run needs and the source does not give, it names the answer: a DEFAULT rule that exists before the tag, or "not given". A reading of the source that is the user's own judgement is recorded in it as the user's reading. Before each attempt the chain command checks the answer sheet against it, loads the workbook, and writes `answer_check.txt`. The source sheet is read only by the chain command's own checks (`answer_check.txt`, `prompt_audit.txt`); it is never passed to a stage and never copied into a stage's folder.
18. After each attempt the chain command searches every logged prompt and the fork's generated script for every value of the source sheet classed comparison only or production target, and writes `prompt_audit.txt`. The file names a hit by the id of the source-sheet line, never by its value. A hit is reported with the attempt.
19. Method scope. The system is developed and tested on: pump, heater, cooler, compressor, valve, flash drum, one distillation column with one feed and a total or partial condenser; no reaction; no recycle. Development cases are chosen to cover this list; the tests were chosen to fall inside it. A development case may be added because a test uses a unit type or an option. It is never added or tuned because of a test's numbers or comparison values.
20. One command. A test attempt is one launch of `tools/sprint/run_case.py --kind test`. Its SHA-256 at the tag and the literal command line of each test are in the section "Search profile, order and commands". Haochen launches it. A session may read its output; it changes no flag and reruns no stage. Any deviation from the literal command is an attempt with a logged change.
21. Closure. A test is closed when its front and report are written, or three attempts are used, or Haochen closes it in the log. A closed test gets no further attempt. The comparison with the printed values (level L5) is made after closure and reported as it is. After both tests are closed, each test's source sheet, answer sheets, workbook, check files, the fork's record and script, the LLM call log and the stop records are committed under `docs/optimization/sprint/evidence/<test>/`. The drawings are named by citation and hash only.
22. A frozen settings workbook is never copied and edited for a run. The search profile of a test run (the evaluation budget and the sizes of the search phases) is given on the command line as logged overrides. Its values are in the section "Search profile, order and commands" and are fixed there before the tag.

## Amendments to the rules

Made on 1 December 2026 in two steps: at 20:53 (commit 2a11158), and later the same evening (marked 21:10 in the table below: written from then on, after the plan for three machines was approved at about 21:00, checked the same night, and committed at about 21:40). Both steps came after both test cases had been chosen and seen by the advising session, before any test run, before any answer sheet existed and before any work stream for new flowsheets had started. The step of 20:53 came before any test-facing code existed. The wording as first frozen is in the git history (commit 075121c); the wording of 20:53 is in commit 2a11158.

| Rule | When | Change | Reason |
|---|---|---|---|
| 1 | 21:10 | machine C added | a third machine runs test 2 |
| 4 | 21:10 | the answer sheet is limited to the source sheet; a new version counts as an attempt | closes the path by which an answer to a run's question could bring in a comparison value |
| 5 | 20:53 and 21:10 | 20:53: a printed number of stages and feed stage may be used, as the starting design; a printed pressure drop is classed with the pressures it connects; the flow of the one target product may be the production target. 21:10: adds, when the source prints or states them, the condenser type, the property package and the component names; a printed pressure drop is a specification without the condition of 20:53; the values are those classed "specification" in the source sheet (rule 17); the sentences of 20:53 on scaling the reference feed are replaced by rule 6a | the first wording did not class these; they are design data of the same kind as a printed temperature |
| 6 | 20:53 and 21:10 | 20:53: names the flow of every product other than the target product; none of these values is a specification, a starting value or a bound; printed results are removed from the drawing reading before any specification is written, and what was removed is listed in the run folder. 21:10: read only after closure (rule 21); names which agents may never see them and how the drawing readers are filtered | a test that stops early has no front; the drawing itself prints comparison values |
| 6a | 21:10 | new: the production target is the flow of the one target product, as the test's source gives it; what the target may and may not do; the purity basis of a workbook | a settings workbook needs a production rate, and a source may give the flow of the target product; the rule fixes what that number may and may not do |
| 7 | 21:10 | the chain command makes the check and records more | one command for every attempt |
| 8 | 21:10 | machine B or C; from the tag; one logged rehearsal on the machine first | three machines |
| 9 | 21:10 | a failing stand-in test or development run comes first; the development cases to check are named | keeps knowledge of a test out of a fix |
| 10 | 21:10 | at most three attempts; what counts as one; reporting order | stops reruns from becoming tuning |
| 11 | 21:10 | the code freeze is a tag set on Saturday morning, moved from Friday 22:00 | one night of rehearsal on the exact commit; no test had run |
| 12 to 21 | 21:10 | new | asked for by the integrity review of the three-machine plan |
| 22 | 20:53 and 21:10 | 20:53: new, as rule 12: a frozen settings workbook is never copied and edited; the search-size settings come from the command line as logged overrides. 21:10: renumbered to 22; the settings are named the search profile and are fixed in this file before the tag | a frozen workbook keeps its hash for every run, and the search settings stay on record |
| 9, 10, 21 | 23:50 | after a test's attempt 1 has ended, the owners of the code may read that attempt's run folder; after three attempts a test may be re-labelled as a case study (text below) | decided by Haochen before any test run: attempt 1 stays blind; later attempts were already reported as informed by the test; a re-labelled case is reported as developed with access |

### Amendment of 1 December 2026, about 23:50 (rules 9, 10 and 21; `RULES.md`, section 3, rules 15 and 17)

Decided by Haochen before any test run. Where a rule above says otherwise, this text holds.

1. Attempt 1 of each test stays blind. Until a test's attempt 1 has ended, no build session reads anything of that test beyond its name and unit types.
2. After a test's attempt 1 has ended, the owners of the code may read the run folder of that test's ended attempts (the logs, the fork's record and script, the check files, the stop record) to find the cause of a stop. They still do not open the test's drawing, settings workbook, source sheet or answer sheet. A fix stays a general change under rule 9: it holds no value of the test, it is shown first by a stand-in test or a development-case run, and it is checked on the development cases before the next attempt. A value of the test that an owner has seen in a run folder is never written into code, a prompt, a default or a document. Attempts 2 and 3 are reported as informed by the test's run, as rule 10 says.
3. Re-labelling. After a test has used its three attempts without reaching level L4, Haochen may re-label it as a case study. The date and time are written into the log table before any build session opens the test's inputs. From then on the case is a development case: sessions may read its inputs and develop on it. The paper reports its held-out result first (the level at attempt 1, and the best level of attempts 1 to 3), and then, separately and under the label "developed with access", what the case reached afterwards and what had to change. A re-labelled case is never called a test result.
4. A test that is not re-labelled is closed as rule 21 says.

## Log of test runs (empty until the first run)

| Date | Case | Attempt | Machine | Commit | Answer-sheet version | Failure class (set by Haochen before the results are read) | Level reached | Outcome (stage reached or stop) |
|---|---|---|---|---|---|---|---|---|
| | | | | | | | | |

## Disclosures

- 1 December 2026. `FACTS.md`, as first committed at 19:33 (commit 075121c), held the case-selection notes on test 1: its mixture, its property package, its unit tags, and values printed on its drawing (its feed, its stage numbers, and reflux and duty figures). They were removed in commit cdf6f11 (20:21), before any work stream for new flowsheets had started. Two work streams had started between about 19:30 and 19:45, as their progress notes give it (A-S1, the search launcher, and A-S2, the screening cost estimate; both work on the development case cs4), and could read the file until then. Both were told to use nothing of it and to say in their progress notes whether they had read it. The earlier text stays visible in the git history.
- Streams A-S1 and A-S2 both stated in their progress notes that they had read that section of `FACTS.md` once at their start, and that they use nothing of it. Both work on cs4 only, but A-S2's screening estimate and A-S1's launcher are also on the path of every new case.
- `FACTS.md` as corrected at cdf6f11 still named the mixture class and the property package of test 1 in one line of its section `simple_test_cases`. The line is replaced in the commit that adds this bullet. Until then streams A-S1 and A-S2 could read it. The earlier text stays visible in the git history.
- From commit 075121c (19:33) until the commit that adds this bullet, `briefs/BRIEF_B-S2_agents.md` named the mixture of test 1 in its list of handbook rows to leave out. When the line was corrected, on 1 December at about 21:30, the remote held no branch of stream B-S2. The earlier text stays visible in the git history.
- The first briefs of A-S1 and A-S2 pointed to plan files of the advising session outside the repository. Both streams read them once at their start, before `RULES.md`, section 3, rule 15 existed. As their progress notes state, one of those files named the published source of test 2 and described its printed feed and purity. Both state that they use nothing of it. The pointers are taken out of both briefs in the commit that adds this bullet. The progress note of A-S2 of 1 December also named the mixture of test 1 in its statement on `FACTS.md`; the stream is asked to rewrite those lines (`briefs/AMENDMENTS.md`, amendment 5), and the earlier text stays visible in the history of its branch.
- Claude's auto-memory for this repository on machine A, which the advising session writes, held notes that name content of both tests (found by the integrity review of 1 December). Whether a build session on machine A opened those files is not known; `RULES.md`, section 3, rule 15 forbids it from the commit that adds this bullet. Machines B and C have their own memory. The readers of test attempts and the custodian work in folders outside the repository's checkouts for the same reason.
- The advising session picks the cases and writes this freeze, so it has seen both test drawings. Build sessions have not: `RULES.md`, section 3, rule 15.
- Test 2 was picked by the advising session, against the criteria no reaction, no recycle, one column, a published source outside the project's test set. The session knew the limits of the system when it picked. Its second choice is recorded with the test inputs.
- Test 2's settings workbook and source sheet were drafted by the advising session, which also writes the rules and the briefs, from Figure 1 and Table 1 of the source. Two independent agents checked them against both; Haochen confirmed the workbook's values. From 2 December a custodian session handles every test input (rule 16). One cell of the source's table is read as a transcription error; the source sheet gives the reason. One component is printed without its isomer. This is open: Haochen settles its library name in the answer sheet.
- The version of this file committed at 2a11158 (20:53) named two components of test 2 by name, a third by its formula, and one printed value, in its disclosure on test 2's drafting. The heading of test 2's section had named one of these components since the commit of 19:53. Both were corrected the same evening, before any work stream for new flowsheets had started. The earlier text stays visible in the git history.
- Test 1's workbook exists in two versions (see its section), because the settings loader refuses the older layout of version 1. Version 2 was built by the advising session from the current template and version 1's case values; Haochen approved this. Its production target is the value the test set gave.
- A reactor case as a third test was looked for on 1 December. No published case with a simple flowsheet figure and fully printed kinetics was found that is free of earlier work in this repository. Unless such a case is frozen here later, test 3 is reported as "not attempted".
- 1 December 2026, evening: the rules of the freeze were amended after both tests had been chosen and before any test run (section "Amendments to the rules").
- Oracle 3 is designed by a build session (stream C-R) that opens no test file and knows the tests only by the names and unit types that `RULES.md` gives, from a list of options (`briefs/BRIEF_C-R_rehearsal.md`, section 4). The list fixes more than classes: the property package; the mixture family, with a branched isomer; the unit list, with a steam feed heater and two product coolers, one on each side of the cooling-water limit; the condenser type; units of measure other than kPa and kmol/h; that comparison-only values are printed; that the component names and the stage count are not printed; the label kinds. That list was written by a planner who had seen both tests, and the unit list of Oracle 3 was chosen to cover the unit types of the tests. Each of these picks is listed in `KNOWLEDGE_FLOW.md` before the tag.
- General features and DEFAULT values that were asked for by a planner who had seen the tests are listed in `KNOWLEDGE_FLOW.md` before the tag, each with its handbook citation.
- From commit 93ef1f6 (21:35) until the commit that adds this bullet (about 22:40 the same evening), `RULES.md` (the case table), `PLAN.md` (the list of cases) and one start prompt named the published source of test 2, and the custodian's start prompt stated one fact about its components. They were taken out in that commit. At that time the remote held no branch of a stream for new flowsheets. `RULES.md`, section 3, rule 15 forbids a build session to open a publication a test is taken from.
- 1 December 2026, about 22:00: the minimum target of the sprint was set (`RULES.md`, section 1; `briefs/AMENDMENTS.md`, amendment 6). It concerns the development case cs4 only. The two tests are the stretch goal: when time is short, test work gives way first, and a test may then be a base-case attempt, settled in this file before the tag.
