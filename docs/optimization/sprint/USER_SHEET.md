# The user sheet of a case

Repository path: docs/optimization/sprint/USER_SHEET.md
Owner: the advising session. A change needs Haochen's word. The two changes marked "amendment 12" (section 5, step 6; section 7, point 5) were decisions of the advising session; Haochen confirmed them on 2 December, at about 14:25 (briefs/AMENDMENTS.md, amendment 13).
Written 2 December 2026, about 05:00, after Haochen approved the general-structure plan (briefs/AMENDMENTS.md, amendment 10).

This page defines the user sheet of the general chain. `STRUCTURE.md` says which stage reads which file. `RULES.md` wins over this page. The two frozen tests are outside this page (section 8). This page names no value of any case.

## 1 What the user sheet is, and its files

The user sheet is what a user writes by hand for one case, beside the drawing. The chain gets nothing else about the case. The sheet uses the formats that exist. Only `reactions.json` is new.

| File | Format | Holds | Read by |
|---|---|---|---|
| `setting_<case>.xlsx` | the settings workbook, loader version 0.3 (`sketch2sim/optim/settings/`); made with `python -m sketch2sim.optim.settings new` | sheet `run`: `run_name`, `production_target`, `product_name`, `purity_min`, `operating_hours`; rows of `utilities`, `prices` and `economics` only where the published text prints a value for the case | the chain's stages; the evaluation |
| `answers.json` | `s2s-answers-1` (`ANSWERS_FORMAT.md`) | the components, the product and its purity, the feed values; `"not given"` for the package and for each column's stage count and feed stage | the chain's stages, after the format check |
| `reactions.json` | new: `s2s-reactions-1` (section 2.2); only when the drawing has a reactor | the reactions with their kinetics; the limits that the problem statement sets on a unit | the basis agent; the reaction step |
| `source.json` | `s2s-source-1` (`ANSWERS_FORMAT.md`) | one line per value of `answers.json`, with its place and class; printed values of forbidden classes, classed "comparison only" (section 3) | only the chain's own checks (`answer_check.txt`, `prompt_audit.txt`); never a stage (FREEZE.md rule 17) |

Three records sit beside these files in the same folder. They are not inputs of the build. Only stage `checks` reads one of them (`drawing.json`):

- `SOURCES.md`: the page and the line of every value (section 4).
- `content_audit.txt`: the output of the content audit (section 5).
- `drawing.json`: the SHA-256 of the drawing and of `source.json` (section 7, point 2).

The precedent is Oracle 3. Its folder on `sprint/c-r-rehearsal` holds a workbook, `source.json` and `answers.json`.

A workbook row that the case does not change stays as the template ships it. Such a row is a general table value (origin "default table"), not a case value.

Rows written for cs4. (amendment 179) Until part P12b, `settings new` shipped rows with scope `cs4`, keyed by cs4 unit tags. Since P12b the template that `settings new` copies (`sketch2sim/optim/settings/optim_settings.xlsx`, blob ff12f8e9 at 6438edbd and at c2b8d98b) is the general template, and the rows written for cs4 stand in the bench module `tools/bench/cs4_settings_rows.py`. The rules:

1. Until P12b's general template is on `sprint/dec7`, a case workbook made with `settings new` holds such rows. It is version 1. It is used only for part tests.
2. When the advising session names the commit of P12b's general template, the writer of the sheet makes version 2 with `settings new` from that commit. It enters the same case rows, runs the content audit again (section 5), and records the new hash (section 7, point 3).
3. Only a workbook with no row whose scope is not the general scope (`GENERIC_SCOPE` of `settings/capex_inputs.py`), and no row keyed by the case or by a unit tag of the drawing, may enter a run of record, whatever the case (amendment 23, 23.1, point 5; amendment 140, 140.2, items 1 and 9). This rule does not hold for the two frozen tests, Test 1 and Test 2 (amendment 181, 181.2, item 26). Their workbooks stay as they are, with their rows of scope `cs4`. On Haochen's word at the tag, one line under "Disclosures" of the freeze page names these rows and says that the search does not read them (amendment 182, 182.1, item 7 (b)). The paper says it too.

## 2 What it may hold

### 2.1 The closed list of classes

| Id | Class | Where | Rule |
|---|---|---|---|
| U1 | Feed conditions | `answers.json` `values`, at a stream with role `feed`: flow, composition, temperature, pressure | from the problem statement, or from a feed line of the stream table |
| U2 | Component names | `answers.json` `components` | the species that the problem statement or the feed lines name, written as HYSYS library names; the HYSYS name is a line of `source.json` marked `"reading": "user"` |
| U3 | The product and its purity | `answers.json` `product`; workbook `product_name`, `purity_min` | the product stream's drawing label, the component, the purity as a mole fraction (a mass purity is converted once, with its arithmetic) |
| U4 | Production target | workbook `production_target` only | a rate that the problem statement sets; else the stream table's product flow, classed `production target` (FREEZE.md rule 6a); never in `answers.json` |
| U5 | Kinetics | `reactions.json` `reactions` | the stoichiometry, the rate law, the orders and the constants as the problem text prints them, in its units |
| U6 | Limits | `reactions.json` `limits` | a bound that the problem statement sets on a unit, for example the reactor's highest temperature |
| U7 | Utilities | workbook `utilities` | the conditions and prices of a utility, where the text prints them for the case, or from the book's general tables (section 4, point 9) |
| U8 | Prices and economics | workbook `prices`, `economics`; `operating_hours` | where the text prints them for the case, or from the book's general tables (section 4, point 9); the page goes into the row's `source` cell |
| U9 | Unit conditions set by the problem text | `answers.json` `values`, at a location of kind `unit` or `column` (`ANSWERS_FORMAT.md`): quantity `temperature` or `pressure` | a value that the problem text itself sets for a unit, with its page and line; a value from a solved table stays forbidden |

A condenser type goes into `columns` only when the problem statement prints it. Else it is `"not given"`.

Decided by Haochen on 2 December, about 12:20 (`briefs/AMENDMENTS.md`, amendment 11, decision 6): a temperature or a pressure that the problem statement's own text sets for a unit may go into the sheet, as class U9, with its page and line. A value from a solved table stays forbidden (F10). A bound on a unit stays class U6. A condition that the problem text gives for each bed of a reactor presumes a number of beds, and the number of beds is an agent choice (F2): it stays out of the sheet, and may stand in `source.json` only as a comparison-only line (decided by Haochen on 2 December, about 14:25; `briefs/AMENDMENTS.md`, amendment 13).

The product purity (U3) is the user's requirement. It is recorded with its page and line, like every other value. For cs4 this was decided by Haochen on 2 December, about 12:20 (amendment 11, decision 4).

### 2.2 The file `reactions.json` (new format)

No format of the sheet has a place for kinetics or for limits. This file reuses the record that exists: each reaction is one object in the shape of `Reaction` in `sketch2sim/optim/design_basis.py` (name, type, stoichiometry, base component, kinetics record, conversion).

| Field | Meaning |
|---|---|
| `format` | `"s2s-reactions-1"` |
| `case`, `version` | as in `answers.json` |
| `reactions` | a list of `Reaction` objects. Constants keep the printed units; nothing is converted. A field that the text does not state is `"unknown"`, where `design_basis.py` allows it. `kinetics.reactor.unit_id` is the reactor's label on the drawing. Every `provenance` is `"lit:<book>, PDF p. <n>"`. A kinetic reaction carries no `conversion`. |
| `limits` | a list of objects: `id`, `quantity` (`temperature` or `pressure`), `location` (the place shape of `ANSWERS_FORMAT.md`, kind `unit`), `bound` (`max` or `min`), `value`, `unit` (the units of `ANSWERS_FORMAT.md`), `pressure_basis` for a pressure, `provenance` |

The reader is `reaction_step.read_reactions` (R-S1, new file `sketch2sim/optim/reaction_step.py`). It checks each entry with `design_basis.Reaction`. The chain command takes the file with `--reactions` (C-R; `STRUCTURE.md` 3.1, point 3).

## 3 What it may never hold

No file that a stage reads holds these classes. The one exception is an assisted answer of section 6 (fallback A): an entry under `answers_to_questions` with the origin `user_added`. It is added only after an agent failed, and it is counted in every report.

| Id | Class | Why |
|---|---|---|
| F1 | the property package | agent choice (the basis agent) |
| F2 | the number of reactor beds | agent choice |
| F3, F4 | a column's stage count; its feed stage | agent choice (the default rule of `case_basis.py`, or the agent) |
| F5 | the condenser temperature | agent choice |
| F6 | an internal flow: any flow that is not at a feed (the production target of the workbook excepted) | solved result |
| F7 | tear compositions, tear estimates, split fractions | agent choice |
| F8 | duties and powers | solved result |
| F9 | bed volumes and other reactor sizes | solved result or agent choice |
| F10 | any other solved result: a stream-table line that is not a feed's; an equipment table; an input or a result of the book's own simulation; a temperature or pressure of an internal stream or a unit taken from a table; a per-pass conversion of a kinetic reaction | solved result |
| F11 | free text: the workbook's `notes` row stays blank | free text cannot be checked by class |

Where a file that a stage reads does give a column's stage count or feed stage (for example an assisted answer of section 6), its answer entry may state its basis with the key `stage_basis`, `"trays"` or `"theoretical"`; without the key the count is read as trays, as before, so the cs4 sheets do not change (`ANSWERS_FORMAT.md`, the answer entry; Haochen's word of 3 December, about 00:01, point 10; amendment 23). From the ruled commit `9a0297f` on, such a count is taken as given, inside the range 10 to 100 of the rows `COLUMN-STAGES-MIN` and `COLUMN-STAGES-MAX` of `defaults.csv` or outside it; that range binds only a count that the basis agent chooses. Stage `basis` refuses a given count only when its tray section holds fewer than 2 trays after the conversion, and then ends at the named stop `stage_range`, with its question (amendment 199, 199.1, item 2; amendment 204, 204.1, item 1). A feed stage above the count stays a refused input (199.1, item 2). At the tag, a given count outside 10 to 100 ends at that stop (amendment 27, 27.3, items 1 and 2).

In `source.json`, a printed value of F1 to F10 may appear only with class `"comparison only"`. Then `prompt_audit.txt` can find it in a logged prompt. It is never classed `"specification"`.

A format change is needed for F1. Today `ANSWERS_FORMAT.md` asks for a package entry, and both checkers refuse `"not given"` there: `check_answers` in `sketch2sim/optim/spec_loop/answers.py` (branch `sprint/b-s1-spec-loop`) and `answer_problems` in `tools/sprint/run_case.py` (branch `sprint/c-r-rehearsal`). The change: `property_package` may be the literal `"not given"`, as a column's `stages` already may. Owners: `ANSWERS_FORMAT.md`, the advising session; `answers.py`, B-S1; `run_case.py`, C-R. It lands before the tag `test-freeze`. Until it lands, the format check of a general sheet reports this one problem, and the audit lists it as "expected: format change pending".

## 4 The source rule

1. Every value comes only from the published problem statement of the case or from its published stream table. Prices and utility data may also come from the book's general tables (point 9).
2. The problem statement is the text that sets the design task. From the stream table, only the feed lines are used, and the product flow as the production target (U4). Every other line of the stream table is a solved result (F10). The one stated exception is the feed of cs4's separation section (section 7, point 6, decided by Haochen on 2 December).
3. Where the same quantity is printed in the problem statement and in a solved table, only the problem statement's value is used.
4. Each value has a page and a line. Page: the PDF's physical page as the viewer shows it, and the printed page number where the page prints one. Line: in text, the line on the page, counted from the top of the main text; in a table, the table number, the row and the column.
5. A conversion (of a unit, from a mass basis to a mole basis, from component flows to fractions) is one line of `source.json` with `converted_from` and `arithmetic` (`ANSWERS_FORMAT.md`).
6. Never from: a probe result; an oracle file; run 6 or any other run folder; a `.hsc` file; the hand-written cs4 inputs (completion block, spec manifest, variables skeleton, modelling register, design-basis fixture); the code of step D1; `FACTS.md`; a progress note; the sheet of another case; Claude's memory; any other project file.
7. A value that the text does not print is `"not given"`, or a DEFAULT row that names a rule in the code. Nobody estimates it for the sheet.
8. Copyright: no page image and no text extract goes into the repository. A value with its page number is fine. The textbook PDF stays git-ignored.
9. Prices and utility data (U7, U8). Decided by Haochen on 2 December, about 12:20 (amendment 11, decision 5): a price or a utility row may come from the textbook's general tables, each value with its page. The page goes into the row's `source` cell. Its row in `SOURCES.md` has the text type "general table", with the table number. (The advising session's reading, not his word: a worked example of the book is not a general table, so its values stay out of the sheet.) A row for which neither the problem statement nor a general table gives a value stays as the template ships it (origin "default table").

## 5 The content audit

The writer of the sheet runs steps 1 to 7. Step 8 is a second reader.

1. `FORK\.venv\Scripts\python.exe -m sketch2sim.optim.settings check <workbook>` ends with exit 0.
2. Each JSON file reads as UTF-8 JSON.
3. Format check: `check_source` and `check_against_source` of `spec_loop/answers.py` (it imports the standard library only). Until that file is on `sprint/dec7`, copy it with `git show origin/sprint/b-s1-spec-loop:sketch2sim/optim/spec_loop/answers.py` into a scratch folder outside the repository, and run the copy there.
4. Each entry of `reactions` in `reactions.json` passes `Reaction.model_validate` of `sketch2sim/optim/design_basis.py`.
5. Class checks by rule: `property_package` is `"not given"`; each column's `stages` and `feed_stage` are `"not given"`; every entry of `values` is at a stream with role `feed`, or is a temperature or a pressure of class U9 whose row in `SOURCES.md` has the text type "problem statement"; the `notes` row is blank; `reactions.json` holds no field outside section 2.2; no line of `source.json` of class F1 to F10 is classed specification. Rows written for a case (section 1): no workbook row has a scope other than the general scope (`GENERIC_SCOPE` of `settings/capex_inputs.py`), and no row is keyed by the case or by a unit tag of the drawing (amendment 140, 140.2, item 1). A hit is FAIL, except in version 1, where the line reads "expected: P12b pending". An entry under `answers_to_questions` (an assisted answer, section 6) is outside these class checks: the audit lists each one and prints the line "assisted answers: N". The sheet's own entries (`property_package`, `stages`, `feed_stage`) stay `"not given"` in an assisted sheet too.
6. Class reading: the auditor reads every value of the files that a stage reads, and gives each value one class of U1 to U9. A value that fits none is a hit. A name that is not a value (`run_name`, an id) gets no class: the audit lists such names on a line of their own (the advising session, 2 December; amendment 12, 12.2, item 11; confirmed by Haochen, amendment 13).
7. Source check: every value has a row in `SOURCES.md` with its page, its line and its text type ("problem statement", "stream table, feed line", "stream table, production target" or, for a price or utility row, "general table"; for the section sheet of section 7, point 6, also "stream table, section feed (solved result)"; for the product and its purity (U3), where the problem statement does not print them, "user's requirement", with the place where the book states it; for a stoichiometry that the problem statement names but does not print, "reaction data table", with the table, only after Haochen accepts that table for the case). The two text types "user's requirement" and "reaction data table" are new (decided by Haochen on 2 December 2026, about 15:53; amendment 16B). The auditor opens each page and compares.
8. A reviewer agent that did not write the sheet repeats steps 6 and 7 from the files, `SOURCES.md`, this page and the PDF. Where the book prints more than one text for the same quantity (for example two rate laws), it also checks the reason that `SOURCES.md` gives for the text taken. It comments. The writer fixes. The reviewer never decides.

The audit writes `content_audit.txt` in the case folder, in this layout. A hit names the file and the id or key, never the value.

```
CONTENT AUDIT  case <case>  <date and time, UTC>  by <session>
file <name>  sha256 <hash>                  (one line per file of the sheet)
values checked <n>  (workbook rows changed <a>; answers.json entries <b>; reactions.json values <c>)
loader check: exit <code>
format check: <n> problems  (each: file, id, text)
F1 <count> ... F11 <count>  (each hit: file, id or key)
rows written for a case: <count>  (each: sheet, key; in version 1: expected: P12b pending)
values outside U1 to U9: <count>
values without page and line: <count>
values from a solved table: <count>
reviewer remarks: <count>; all answered: yes | no
VERDICT: PASS | FAIL
```

PASS means: the loader check ends with exit 0; the format check shows no problem except the pending F1 change; every F count is 0; "rows written for a case" is 0 (in version 1 it may read "expected: P12b pending"); the last three counts are 0; every remark is answered.

## 6 Assisted answers (fallback A)

1. Only after an agent failed: a run folder of the chain shows the stage's stop, and the part's row in `PARTS.md` records it.
2. Only from Sat 20:00.
3. The custodian writes each one. Haochen confirms each one in writing.
4. Each goes into a new version of `answers.json`, hashed before use, under `answers_to_questions`. Its question id is the id in the failed run's `questions.json`; where that run wrote none, it is `failure:<run folder name>`. The matching line of `source.json` is added, or re-classed specification, in a new version of `source.json`.
5. Its origin is "user answer added after a failure". The table "values by origin" and the report count each one.
6. It obeys the source rule of section 4. A value that the published text does not print cannot be added.
7. Not decided (Haochen decides before Sat 20:00): (a) whether another table or section of the same book (an equipment table, the book's own simulation inputs) may be the source of an assisted answer; until he decides, it may not; (b) where a class without a place in `s2s-answers-1` goes, for example the number of reactor beds.

## 7 Where a sheet lives

1. Folder: `docs/optimization/sprint/dev_cases/<case>/`, on the branch of the session that writes it.
2. cs4: `docs/optimization/sprint/dev_cases/cs4/` (new folder; owner: the custodian; branch `sprint/custodian-cs4-sheet`). Files: `setting_cs4.xlsx`, `answers.json`, `source.json`, `reactions.json`, `SOURCES.md`, `content_audit.txt`, and `drawing.json`. `drawing.json` is the record that stage `checks` reads beside the source sheet (`STRUCTURE.md` 3.1, point 2): `source_sheet` (`file`, and the SHA-256 of this `source.json`) and `images` (the file `images/cs4.png` and its SHA-256). It is written after `source.json` is final, and again for each new version of `source.json`. The brief is `briefs/BRIEF_CUSTODIAN_cs4_sheet.md`.
3. The SHA-256 of each file (`Get-FileHash -Algorithm SHA256`) stands at the foot of `SOURCES.md` and in the writer's progress note. The advising session copies each one into FREEZE.md, table "Inputs of development cases written by the custodian", one row per file.
4. A change is a new version with a new hash and a new row. A chain run records the hashes of the sheet it read.
5. Oracle 2's hand sheet (`oracle2/answers.json` and `source.json` on `sprint/b-s1-spec-loop`) stays bench (`STRUCTURE.md` section 10; `RULES.md` section 2). It holds values of the classes F1, F3, F4 and F5 and values from the book's own simulation inputs. A chain run on the section reads the sheet of point 6 instead. Oracle 3's sheet gets a version 2 before its first run. Only its package and each column's stage count and feed stage change, each to `"not given"` (decided by the advising session on 2 December; `briefs/AMENDMENTS.md`, amendment 12, 12.2, item 5; confirmed by Haochen, amendment 13).
6. cs4's separation section: `docs/optimization/sprint/dev_cases/cs4_separation/` (new folder; owner: the custodian; branch `sprint/custodian-cs4-sheet`; due Thu 20:00, or 12 hours after the advising session's message that cites Haochen's decision of option (a) (amendment 11), whichever is later). Files: `setting_cs4_separation.xlsx`, `answers.json`, `source.json`, `drawing.json`, `SOURCES.md`, `content_audit.txt`. The section has no reactor, so it has no `reactions.json`. `drawing.json` has the form of point 2. Its image is the crop `docs/optimization/sprint/oracle2/cs4_separation.png` (B-S1's branch), with its SHA-256.
   The section's feed is each stream that crosses the edge of the crop into the section. In cs4 such a stream is an internal stream. The book prints its values only as a line of the solved stream table, a result of the published design. Sections 3 (F6, F10) and 4 (point 2) forbid that line. So the section's feed needs a rule. Decided by Haochen on 2 December, about 12:20 (`briefs/AMENDMENTS.md`, amendment 11, decision 1): option (a), with the remark and the disclosure below.
   (a) The feed's values (flow, composition, temperature, pressure) come from that line of the published stream table. This is the one stated exception to F6, F10 and section 4, point 2. Each value is a line of `source.json` with class `"specification"` and role `feed`. Its row in `SOURCES.md` gives the page, the table, the row and the column, with the text type "stream table, section feed (solved result)". `content_audit.txt` counts these values on their own line, "section feed (solved result): <count>", not under "values from a solved table". Their origin in the write log is `answer`. The table "values by origin" prints them in their own row, "section feed from the published solution". Every run on the section carries the remark "a published design exists; its feed is a solved stream of that design". `KNOWLEDGE_FLOW.md` and the paper's Disclosures state it. Every other value of the section sheet follows sections 2 to 5 unchanged: no package, no stage count, no condenser temperature.
   Option (b), no section sheet and fallback B withdrawn, was not taken.
   The custodian writes this folder when the advising session's message that cites amendment 11 names the task. B-S1 task 10, B-S2 task 7 (the section's basis block) and C-R task 5, point 4 no longer wait for a decision. They wait only for this folder.

## 8 The two frozen tests

Test 1 and test 2 keep their own frozen files, rules and labels (FREEZE.md). This page changes nothing for them. Their sheets follow FREEZE.md rules 4 to 6 and 17. How the chain treats a package entry in a test's sheet is a matter for `STRUCTURE.md`.
