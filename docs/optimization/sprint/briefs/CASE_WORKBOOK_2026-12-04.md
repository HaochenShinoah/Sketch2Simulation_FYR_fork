# The case workbook: the user's sheet as one Excel workbook, and its converter (4 December 2026)

Repository path: docs/optimization/sprint/briefs/CASE_WORKBOOK_2026-12-04.md
Owner: the advising session. `RULES.md` wins over this page. Each ruling here is the advising session's, and Haochen may take it back.
This page binds through amendment 123 of `briefs/AMENDMENTS.md`, which points to it and enters the new stream W-S1 into `RULES.md`. It is the brief of W-S1.
Written Fri 4 Dec 2026, about 18:30 to 19:00 UTC, from: Haochen's words (section 0); the paper session's proposal, version 2, which reached the advising session as the text of a message (Appendix B); and the advising session's check of that proposal against the code of build a3db70d and against the plan's pages (three checkers and a judge: Appendix A). Where Appendix B differs from sections 1 to 5 or from Appendix A, they win; where Appendix A differs from sections 1 to 5, the sections win. A builder names functions, not lines, and checks each place at its own base.

## 0 Haochen's words

1. To the advising session, about 17:00: "I want to change the user input to the MAS, from one excel workbook and several .json file, into several excel workbook, as it will be not natural for user to prepare a .json files."
2. To the paper session, about 17:00: "To clarify: basically merge answer.json and reaction.json to a excel workbook, something a human can prepare by himself."
3. To the paper session, about 17:04, on its five recommendations: "Yes, all five". The five: (1) `source.json` may stay a JSON file; (2) the converter is built now on a side branch, and the option on the chain command is added when that file may change; (3) the tests keep their frozen JSON files for the runs of record; (4) the builder shows him the empty template and the filled one of cs4 early, and he says what is unnatural; (5) a run with no publication and no `source.json` is future work.
4. To the advising session, about 17:08: "I agree with it's most point, especially as most of it's part is in the very front of the whole thing, so you can do it after the test. But the change is mandatory to me, so please also do it asap with out affecting other session."

## 1 What is built, and what is not

1. STEP A, this stream, now: one new package, `sketch2sim/optim/case_sheet/`. It holds the case workbook `case_{case}.xlsx`, which is the user's form of `answers.json` and `reactions.json`, and one converter with six commands (`new`, `check`, `to-json`, `from-json`, `roundtrip`, `compare`) and a self-check.
2. Nothing else changes. No reader changes. The formats `s2s-answers-1` and `s2s-reactions-1` do not change, and `ANSWERS_FORMAT.md` does not change. The settings workbook does not change. `source.json` and `drawing.json` stay JSON files.
3. THE JSON FILES STAY THE FILES OF RECORD, for the development cases and for both tests. A workbook is a twin of them. Every attempt of record of a test reads its frozen JSON files.
4. STEP B is not this stream's work: the option `--case-workbook` on the chain command (`tools/sprint/run_case.py`, C-R's file), after the tag, at a merge that the advising session names (Appendix A, A.5).
5. Not built: a run with no publication and no `source.json` (future work).

## 2 The rules of this stream

1. NEW FILES ONLY: the package `sketch2sim/optim/case_sheet/`, the tests `tests/optim/test_case_sheet*.py`, and the note `progress/W-S1.md`. No existing file is edited. In particular: not `tools/paper/audit_no_cs4.py` (P-S1's file; its line comes with step B), not `pyproject.toml` (`RULES.md` rule 9; the template is written by code, so no package data is needed), nothing under `sketch2sim/optim/settings/` (frozen), not `tools/sprint/run_case.py`.
2. ITS OWN STRICT READER, on openpyxl and the standard library. It imports nothing from `sketch2sim.optim.settings`. Its closed lists (units, bases, kinds, roles, ports, parts, condenser types, sources, statuses, and those of the reactions sheet) are imported from the loaders, never copied: `sketch2sim.optim.spec_loop.answers`, the Literal types of `sketch2sim.optim.design_basis`, and the reader `read_reactions` of `sketch2sim.optim.reaction_step` (Appendix A, A.7). After `to-json`, the converter runs the real loaders on what it wrote and stops if one refuses.
3. THE EMPTY TEMPLATE IS WRITTEN BY CODE (`new`): no binary file is in git.
4. NO NAME OF A CASE, A SPECIES OR A PROCESS in the package's code, comments or docstrings. No value of a development case or of an oracle in a test: stand-in tests use made-up values, such as the example of `ANSWERS_FORMAT.md`, and no file of a development case is copied into `tests/`. With step B the package becomes general code under `RULES.md` rule 22 and under the audit of the bench names.
5. A MESSAGE NAMES THE SHEET AND THE CELL, NEVER A VALUE. Every command's messages give a code, the sheet, the cell or the key, and nothing of the content, and no command prints a traceback. The tool is later run on a test's files in custody, and from there only an exit code and a cell name may leave.
6. THE BRANCH is `sprint/w-s1-case-sheet`, cut from `origin/sprint/dec7` at the stream's start (`RULES.md` section 6). Until the NG3 merge is pushed (planned for tonight; an amendment reports it), `sprint/dec7` lacks `sketch2sim/optim/spec_loop/answers.py`, `sketch2sim/optim/reaction_step.py` and the `dev_cases` folders, so in the branch folder the package cannot yet import its closed lists or run the real loaders. Until then W-S1 writes, commits and pushes in its branch folder, and RUNS in a run folder of its own, `C:\work\w_s1_run\`: a plain export, with no git folder, of the tree of build 69fe5de (the build on which gate NG3 is read, and whose heads the NG3 merge brings into `sprint/dec7`), into which it copies its package and its test files byte for byte before each run. Nothing in the run folder is edited by hand and nothing is committed from it. When the amendment that reports the NG3 merge is pushed, W-S1 re-cuts at a step boundary as `sprint/w-s1-case-sheet-r2` from the merged `origin/sprint/dec7` (`RULES.md` section 6, point 6: a new branch, its files brought over by path in one commit, no merge and no rebase), deletes the run folder, and runs in its branch folder from then on.
7. NOT IN THE BUILDS BEFORE THE TAG. The head enters no build of `sprint/int-gen-1` before the tag, so it can touch no try and no other stream's suite reading. Its tests run on machine A, in the run folder (after the re-cut: in the branch folder), by pytest on its own test files only, and only when no marker `logs\notes_A\HYSYS_IN_USE_*.md` stands. The self-check (plain Python, no pytest, everything in memory, nothing started) may run under a marker. After the tag the head joins the next build with its QUICK FILES named. It enters `sprint/dec7` only on Haochen's word, at a merge.
8. No HYSYS, no live call, no file of a test, no `FREEZE.md`.

## 3 The work, in order

1. THE FIRST PIECE IS THE EARLY LOOK (Haochen's point 4). Build the catalogue of sheets and columns (Appendix A, A.1 and A.2), the command `new` and the command `from-json`. Then run `new`, and `from-json` on the bench case's committed `answers.json` and `reactions.json` (in the run folder: `docs\optimization\sprint\dev_cases\cs4\`), into the new folder `C:\work\case_workbook_preview\`, which is outside the repository; commit nothing of it. Message the advising session the two paths. Haochen opens both in Excel and says what is unnatural, and the layout changes once from his words.
2. `check` and `to-json`, with the cell rules (A.7, A.9), the byte layout (A.4), the record `sheet_conversion.json`, and the run of the real loaders on the output.
3. `roundtrip` and `compare` (A.9, A.15), and the option that fills an empty source-line cell from `--source-sheet` (A.10).
4. Stand-in tests for each piece; one review of each piece by up to three reader agents, fixed once (`RULES.md` section 9); the note; a BUILD REQUEST that waits for the tag.
5. THE DONE LINE: for each of the three development cases (cs4, cs4_separation, oracle3), `from-json`, then `to-json`, then `roundtrip` end with exit 0 and equal content by value, run by W-S1 on the committed files into a folder outside the repository. The note lists, by key and never by value, the numbers whose type changes (a whole-valued float comes back as an int).

## 4 Who does what later (none of it is W-S1's)

1. The custodian of the cs4 sheet makes the twins of cs4 and of cs4_separation, on a message of the advising session that names the commit of this stream's branch (A.6). Its brief gets that task then.
2. C-R makes oracle3's twin (its case folder) and builds step B, after the tag (A.5).
3. Haochen: one hand step on the cs4 workbook (open it in Excel, save it, `check`, `to-json`, `compare`: A.15); each test's twin in custody, after that test's attempts of record are over, by numbered steps that the advising session gives him then (A.20); his word on the changes of `USER_SHEET.md` (A.16).
4. The advising session: the drafts of the page changes for Haochen's word; the entry of the rule 19 list (A.17); the `PARTS.md` entry with the first push; its audit of forbidden values over the new files before the head enters a build.

## 5 Stated limits

1. A twin differs from a hand-written JSON file in bytes wherever the hand file writes a whole number as a float: a cell keeps no mark of int or float. So the JSON files of record stay the record, and a twin's hashes are recorded beside them, in no row of the freeze.
2. A float that needs 17 significant digits does not survive a cell. `from-json` stops on such a value and names the cell.
3. `roundtrip` uses openpyxl in both directions. That a save in Excel keeps the content is shown only by the hand step of A.15.
4. Haochen asked for the feature, and he has seen the tests. The paper session drafted the proposal. The advising session arranged it. So the workbook input is an entry of the rule 19 list (A.17). It holds no handbook value and changes no value that a stage reads.

## Appendix A The rulings of the check

The judge's final texts, A.1 to A.20, and seven points that all three checkers missed, A.21 to A.27. Each changes or completes one place of the proposal (Appendix B); the line "Where" names that place by the proposal's own section numbers. A name in curly brackets is a placeholder: {C} is the commit of W-S1's branch that the advising session names. Five texts carry a change by the advising session (A.7, A.17, A.18, A.19, A.24), so that they say what sections 1 to 5 say.

The judge's summary: I checked the findings at a3db70d. The proposal's core holds: one converter, no reader changes, JSON stays the record. Most findings stand. The changes I made: (1) twins: the hand files are exactly json.dumps(indent=2)+LF, but a whole-valued float comes back as an int through openpyxl/Excel, so cs4 (8 numbers), cs4_separation (2) and oracle3 (2) get new hashes. That refutes wb_build-2's byte-equal acceptance and the type-strict roundtrip in wb_forms7. (2) Step A edits no existing file; the NEW_FILES line goes with step B (P-S1's file). (3) dec7 at cf7b115 lacks spec_loop/answers.py, so the branch is cut after the NG3 merge. (4) oracle3 is C-R's. (5) Before the tag, a test of the new branch can run nowhere unless a machine is named.

### A.1

Where: section 4, items 1 and 5 (the sheet table; 'every key has exactly one place'); the case sheet's one version cell

1. The sheets and their columns. An empty cell means that the key is absent. Rows keep their order: it gives the list order and the order of a mapping's keys. The converter writes an entry's keys in the order of ANSWERS_FORMAT.md and design_basis.py.
- case (single cells): case, answers_version, reactions_version, status, source_sheet_sha256. The package: package ('not given' or a name), package_id, package_source, package_source_ref, package_rule. Its place and unit are as ANSWERS_FORMAT.md fixes them.
- components: value (the HYSYS name), id, source, source_ref, rule. The location is always {kind case, label = case}.
- product (single cells): stream, component, purity, purity_id, purity_source, purity_source_ref. The purity's location is {kind stream, label = stream, role product}, its basis is mole and its unit is fraction.
- values (one row per entry): id, quantity, kind, label, role, port, part, value, unit, basis, pressure_basis, stage_basis, source, source_ref, rule. A composition entry is one row here with an empty value cell.
- compositions: entry_id (the id of a row of quantity composition), component, fraction. A zero is typed 0. An empty cell is an error.
- columns: label, stages, feed_stage, condenser_type. Each cell is 'not given' or the id of a values-shaped row of that quantity at that column. Such a row belongs to the column and is not written under values.
- answers_to_questions: question_id, then 'not given' or the columns of values for the answer entry.
- reactions (one row per reaction): name, type, base_component, form, regime, rate_basis, reactor_unit_id, catalyst (true, false or unknown), reactor_provenance, reactor_note, nominal, kinetics_provenance, confidence, kinetics_note, policy, conversion_value, conversion_unit, conversion_provenance, conversion_confidence, conversion_role.
- stoichiometry and orders: reaction, component, number.
- parameter_sets: reaction, set_id, role, fitted_range ('unknown' or 'ranges'), fitted_range_note, provenance, note.
- fitted_ranges: reaction, set_id, quantity (temperature, pressure or another name), min, max, unit.
- constants: reaction, set_id, constant, value, unit.
- limits: id, quantity, label, port, bound, value, unit, pressure_basis, provenance. The location kind is always unit.

5. Every key of s2s-answers-1, of design_basis.Reaction (each optional key included) and of the limits of USER_SHEET.md 2.2 has exactly one cell. Each file keeps its own version (ruling N14). from-json refuses a file that holds a key or a shape these sheets cannot hold. The builder's acceptance test: from-json and then to-json, on the example of ANSWERS_FORMAT.md and on a made-up reactions file that uses every optional key, gives parsed content equal to the input, with numbers compared by value. The made-up file has a fitted range with bounds and other ranges, two parameter sets, catalyst 'unknown', a conversion reaction, and a limit with pressure_basis.

### A.2

Where: section 4, item 3 (the audit columns, 'may stay hidden')

3. The audit columns stand at the right of each table, always visible, with a one-line note in the header row. On the answer sheets (case, components, product, values, compositions, columns, answers_to_questions) they are id, source, source_ref and rule. An answer entry has no provenance key. On the reaction sheets they are each record's own provenance and note columns of item 1. No reaction sheet has a source or source_ref column. check refuses a hidden row or column inside a table and a hidden sheet.

### A.3

Where: 'THE FILES, IN SHORT' (step A); section 6, step A; section 12, row 2 and its last sentence; section 8

Step A changes no existing file. Its files are all new: sketch2sim/optim/case_sheet/ and tests/optim/test_case_sheet*.py. tools/paper/audit_no_cs4.py is not edited in step A, for three reasons: it is P-S1's file, the chain and the search both run it, and its import walk does not reach a package that no entry point imports. When step B makes the chain start the converter, P-S1 adds each file of the package to NEW_FILES in the same build, and the advising session adds the same files to STRUCTURE.md section 2. Until then the package and its tests hold no case name or value (RULES.md rules 4 and 22). The advising session's reader of each push searches them with the no-cs4 token list.

### A.4

Where: section 5, rule 3 and the to-json row; section 7, item 2; section 11, item 4

Rule 3:
- to-json writes each file as bytes: json.dumps(obj, indent=2, ensure_ascii=True) followed by one LF. It writes with write_bytes, never in text mode, because text mode on Windows writes CRLF.
- Keys follow the order of ANSWERS_FORMAT.md and USER_SHEET.md 2.2. An absent optional key is left out, never written as null.
- The hand files of the development cases have exactly this layout. A twin still differs from them in bytes wherever a hand file writes a whole number as a float (1.0). A cell keeps no int/float mark: openpyxl and Excel both store it as 1, and it is read back as an int. This is the case in cs4's answers.json and reactions.json, cs4_separation's answers.json and oracle3's answers.json.
- So a twin's content is equal by value and its hash is new.

Answer to 11.4: the development cases' answers.json, reactions.json and source.json stay as they are, and every run of record reads them. A twin is not a file of record and gets no row in FREEZE.md. Only if a run of record is to read converted files (step B) are their SHA-256 entered in the table 'Inputs of development cases written by the custodian', each row naming the file as the converted twin of {file}, made by case_sheet at commit {C}. Without such a row, link 2 of record_check fails that run.

### A.5

Where: section 6, step B; section 8 (step B hours); section 11, item 3; section 12, row 4

Step B is C-R's work, after the tag, at a merge that the advising session names. Estimate: 5 to 8 hours, plus one development run to dry_run.
- --case-workbook XLSX takes the place of --answers and --reactions. A command gives one or the other, never both, and --case-workbook is refused with --kind test.
- run_case.py imports only sketch2sim.optim.hysys, and a test pins that. So the converter runs as a child command, python -m sketch2sim.optim.case_sheet to-json, before stage checks, with its own deadline and its line in status.jsonl.
- check_arguments refuses an input inside the run folder and a run folder that is not empty. C-R therefore proposes the one fixed place of the converted files and the change of those checks for exactly those paths. The advising session rules on both.
- run_case_command.json keeps the converted files under inputs 'answers' and 'reactions', and the workbook's path and SHA-256 under 'case workbook'.
- No new hash link: link 2 stays the JSON files. A development run of record from the workbook form passes record_check only when the converted files' SHA-256 are rows of FREEZE.md's custodian table. to-json is byte-deterministic, so these equal the custodian's committed twins.
- --search-only compares the recorded input hashes, so it reads the same converted files.
- In the same build, P-S1 adds the package to NEW_FILES, and the advising session changes STRUCTURE.md section 2 and the sections that fix the chain's inputs and flags.

### A.6

Where: section 7, item 2; section 8 (the custodian, three workbooks); section 12, row 3

New task 7 in the custodian's brief, started by a message of the advising session that names commit {C} of the new stream's branch: 'The workbook twins.
1. At {C}, in a detached copy in a folder that the advising session names (git -C C:\work\custodian_clone worktree add --detach {folder} {C}; PYTHONPATH set to that folder on the same command line), run from-json and then roundtrip (exit 0) for cs4 (answers.json, reactions.json) and for cs4_separation (answers.json).
2. Commit case_cs4.xlsx and case_cs4_separation.xlsx, with one sheet_conversion.json in each case folder.
3. At the foot of each SOURCES.md add: "twin of answers.json version N (and reactions.json version M); not a file of record; roundtrip exit 0 at commit {C}", with the SHA-256 of each new file.
4. No JSON file of the case changes.
The assisted answers come first.' Section 6 of the brief gains this one exception.
Oracle 3's folder is C-R's and holds source.md, not SOURCES.md. Its twin is optional: C-R makes it after the tag, in that folder, and records the hashes in source.md.

### A.7

Where: section 2, item 6; section 9, item 6 (the settings reader and a second catalogue); section 12, row 1

The package has its own strict reader on openpyxl and the standard library. It imports nothing from sketch2sim.optim.settings and edits no file there.

It reads with data_only=False. It refuses the following, naming the sheet and the cell and never a value:
- a formula or an error value;
- a percent or scaled number format;
- number text in a number column;
- a number, boolean or date in a text column, and a date anywhere;
- merged cells, or hidden rows, columns or sheets;
- an unknown or missing sheet or column, a cell outside a table, a duplicate key.

Its closed lists are imported from sketch2sim.optim.spec_loop.answers and from the Literal types of sketch2sim.optim.design_basis, never copied.

The branch is cut from origin/sprint/dec7 at the stream's start, before the NG3 merge, when dec7 still lacks spec_loop/answers.py and reaction_step.py. Section 2, item 6 says how the stream runs its code until that merge (a run folder with the tree of build 69fe5de) and how it re-cuts afterwards (RULES.md section 6, point 6).

### A.8

Where: section 4, item 8; section 5 ('new {dest}: copies the empty template'); section 12, row 1 (pyproject.toml)

new {dest} writes the empty workbook from the catalogue in code, with openpyxl: the headers, the notes, the dropdowns from the closed lists, and '@' on every text column. No .xlsx file of the package is in git, no script is added under tools, and pyproject.toml does not change (RULES.md rule 9). Tests without Excel open the written file with openpyxl. They check the sheets, the headers, each dropdown's range and list, '@' on every text column, and that check accepts the empty workbook.

### A.9

Where: section 5, rule 2; section 9, items 1 and 2

to-json writes answers_version, reactions_version, stage_count and feed_stage as int, and stops on a number that is not whole. Every other number is written as the cell holds it.
The cell rules:
- A label, id, source_ref, component, constant name or form cell must be a text cell. A number, boolean or formula there stops the run, naming the cell.
- A value cell must be a number cell. Number text there stops the run.
- catalyst comes from the dropdown true/false/unknown and is written as true, false or "unknown".
roundtrip compares numbers by value (1 equals 1.0) and keeps the other types apart: a bool is not a number, an absent key is not null, text is compared exactly. It also compares list order. EXIT 0 STAYS STRICT (amendment 130, which replaces the wording of amendment 128): it is given only when nothing differs, key order included, because the basis stage writes each file's content into the model's prompt in the file's own key order (W-S1's finding, read at build 29cd860 in `basis_agent.py`). Two kinds of difference are listed apart and get an exit code of their own, since only the exit code leaves custody (A.20). (i) Key order alone in an object: a line `key_order` with the place for each, the twin is written, and `from-json`, `roundtrip` and `compare` end with exit 6: equal in every value, and the basis agent's prompt would show the same content in another order. (ii) A reactions file without `limits` against the twin's empty list, with or without (i): a line `absent_key` with the place, the twin is written, and the commands end with exit 7: code reads the two forms alike, and the basis agent's prompt shows the difference. Where one of the two is listed, one last line gives the two counts. (iii) A DEFAULT entry with no `value` key against the twin's `value` null is neither of the two, because code reads the two forms differently (`spec_loop/case.py` and `spec_loop/answers.py`, W-S1's reading); the workbook writes a DEFAULT entry with `value` null, and a file that leaves the key out has no twin. So `from-json` and `roundtrip` REFUSE such a file (exit 3, a `shape` line), and `compare`, which converts no file, lists it as a difference (exit 4). A list of limits written as null splits the same way: a refusal with 3 in `from-json` and `roundtrip`, a `type` difference with 4 in `compare`. (Amendment 132 corrects the wording of amendment 130 here, which called the first case a difference in every command; W-S1's code at f045734b is as this text says.) THE PRECEDENCE: a refusal ends with 3 in every command; any other difference ends with 4 in `roundtrip` and `compare` and with 3 in `from-json`, which then writes nothing; else (ii) gives 7; else (i) gives 6; else 0. A number whose type changed is no difference, as before. A stand-in test pins each case.

### A.10

Where: section 4, item 4 (the converter fills the source line); section 5, to-json

Add to item 4. When a source-line cell is empty, to-json takes --source-sheet. It first checks that the SHA-256 of that file equals the case sheet's source_sheet_sha256, and stops otherwise. It compares with Python equality on the parsed JSON: quantity, value, unit, basis, pressure_basis, and location equal to place, absent keys included. It searches every line of every class. It fills only on exactly one match, stops on none or more than one (naming the cell), and never overwrites a typed id. sheet_conversion.json lists each filled entry id. The chain's answer check runs unchanged on the result.

### A.11

Where: section 2, item 4

Add to item 4: also spec_loop/__main__.py, spec_loop/d0_driver.py, spec_loop/case.py, spec_loop/reflux_fold.py, spec_loop/values_agent.py, acceptance.py, plain_base.py (export-chain) and record_check.py. Each keeps or compares a hash of the bytes. Step A changes none of them.

### A.12

Where: section 5 (roundtrip, from-json); section 7, item 3

The converter writes only the files that a command names (dest, --out). roundtrip keeps its intermediate workbook in memory (io.BytesIO) and writes nothing. No command writes any value, id or label of the sheet to a temporary folder, a log or the console, and none prints a traceback. A problem line names the sheet, the cell and a code, as the check command of spec_loop/answers.py does.

### A.13

Where: section 10, point 4; section 4, items 6 and 8; section 8 (the builder, stand-in tests)

Dropdowns hold only the closed lists of ANSWERS_FORMAT.md and design_basis.py: units, bases, kinds, roles, ports, parts, condenser types, sources, statuses, regimes, rate bases and set roles. Component names and the package are free text, and the template offers no list of either.
Stand-in tests use made-up values, such as the example of ANSWERS_FORMAT.md, and no file of a development case is copied into tests.
For point 4, the builder runs from-json on the committed dev_cases/cs4/answers.json and reactions.json into a folder outside the repository. It gives Haochen that path and the empty template's path, and commits neither. The committed case_cs4.xlsx is the custodian's (task 7).

### A.14

Where: section 6, step A ('runs to-json once, and starts the chain with the converted files'); section 7, item 2

to-json --out names a folder outside the repository and outside every run folder, except for the custodian's committed twins. The converted files stay unchanged while the run's record is used. No workbook is open in Excel inside the checkout when a run starts.

### A.15

Where: section 5 (roundtrip); section 7, item 4 ('both forms hold the same content by the round-trip check'); section 9, item 1

After the custodian's cs4 workbook exists, Haochen does one step by hand. He opens it in Excel, saves it, runs check and then to-json into a folder outside the repository, and compares the result with the committed files: compare --workbook X --answers A [--reactions R], exit 0 only when the content is equal by value. The paper's sentence of section 7, item 4, stands only after this comparison.

### A.16

Where: section 7, item 1; section 12, row 5 (the pages)

ANSWERS_FORMAT.md does not change. The workbook form is described in the package's docstring and in USER_SHEET.md. Changes to USER_SHEET.md need Haochen's word before the custodian's task 7:
- section 1 gets a row for case_{case}.xlsx;
- section 2.2 says that each file counts its own version (ruling N14);
- section 5 gets a step 'case_sheet check ends with exit 0 and roundtrip equals';
- section 7 names the twin and sheet_conversion.json as records beside the files of record, with no FREEZE.md row.
STRUCTURE.md changes only with step B. PARTS.md gets an entry with the first push, outside the 20 parts of the chain until step B. The rule 19 entry is due before the tag. The run guide names both workbooks when it is written.

### A.17

Where: section 7, item 6; section 12, row 5 (KNOWLEDGE_FLOW.md)

The workbook input is an entry of the rule 19 list. The advising session writes it into the list outside the repository before the tag: who asked for it, who drafted it, who arranged it, and what each had seen of a test. It has no handbook value and changes no value that a stage reads. The list's SHA-256 enters KNOWLEDGE_FLOW.md section 4, and FREEZE.md at the tag step. A new item in KNOWLEDGE_FLOW.md section 5 follows on Haochen's word.

### A.18

Where: section 6, step A ('can be built at any time'); section 8, item 4; section 10, item 2

The new stream's head enters no build of sprint/int-gen-1 before the tag. Its tests run on its own branch only, and never on machine A while a marker stands. They run on machine A in the stream's own folders (section 2, items 6 and 7); the package needs no HYSYS and no model call. After the tag the head joins the next build, with its QUICK FILES named. It enters sprint/dec7 on Haochen's word, at the NG5 merge or at the Monday 07:00 fix merge. The logged try at that merge is the custodian's round trips of cs4 and cs4_separation at the merged commit, beside the full suite.

### A.19

Where: section 8 (owner A-S2); section 11, point 1

A new stream, W-S1 (the case workbook), with a row in RULES.md section 4: 'sketch2sim\optim\case_sheet\ (package); tests\optim\test_case_sheet*.py; its note progress\W-S1.md | none | none (no HYSYS, no live call)'.
RULES.md section 8 names machine A for it, on Haochen's words of about 17:00 and 17:08 (section 0).
Its branch is sprint/w-s1-case-sheet, cut as section 2, item 6 says.
On machine A no pytest runs while a marker stands, and pushes made without a test run follow the block 'Pushed without a test run on machine A'.
Its start prompt goes in startup/11_PROMPT_case_workbook.md, and the brief goes in briefs/.

### A.20

Where: section 7, items 3 and 5; section 10, item 3

Haochen makes each test's twin in custody after that test's attempts of record are over. He uses the tool at commit {C} in a detached copy. Twin and output stay in custody; only the twin's SHA-256, {C} and the exit code leave it. A failure is reported as an exit code only. An exit 6 or 7 (A.9) is reported as that code and is no failure: a twin exists, and the code says what differs. No fix follows from it unless a general stand-in test shows the same fault. Every session that holds a test's files is told:
- nothing it prepared changes;
- the frozen JSON stays the input of every attempt;
- no FREEZE.md hash and no ATTEMPTS column changes;
- it runs nothing until Haochen names {C}.

### A.21

openpyxl writes a number with '%.16g' (from knowledge of its code, not read here). A float that needs 17 significant digits therefore changes in value through from-json, and not only in type. roundtrip catches it, because it compares by value. from-json should stop with the cell named on any float that '%.16g' does not reproduce. No development value is affected (none has more than 15 digits).

### A.22

Section 9, item 6, third point, answered: the settings row run.answers_file (settings/catalogue.py:320-329) is not affected. Only pareto_run.py:481 and chain_report.py:510 read it, and only to test that it is blank. It is the old answers file of the earlier system, not s2s-answers-1.

### A.23

USER_SHEET.md 2.2 says that reactions.json's version is 'as in answers.json'. Ruling N14 (cs4 SOURCES.md) says that each file counts its own version, and cs4 has 2 and 1. The page needs fixing when USER_SHEET.md changes, and the case sheet needs two version cells.

### A.24

The base of the new branch: origin/sprint/dec7 (cf7b1151) lacks spec_loop/answers.py, reaction_step.py, run_case.py, audit_no_cs4.py and the dev_cases folders. A branch cut from it now cannot import the closed lists or run load_answers or read_reactions until the NG3 merge. Section 2, item 6 answers it.

### A.25

If the new head is kept out of the int-gen builds before the tag (wb_rules6), no session runs pytest on machine A while a marker stands. The builder's tests then have no place to run unless Haochen names a machine. The arrangement must name it. Section 2, item 7 names it: machine A, the stream's own folders.

### A.26

The page's line numbers of run_case.py are of d818136. At a3db70d the parser is at 2167-2193 and check_arguments starts at 2197. The brief should cite functions (check_arguments, freeze_check, input_files), not lines.

### A.27

Section 7, item 2's chain run 'from the workbook form' to dry_run is possible only with step B. In step A a chain run reads converted JSON, which is not the path of record, and it would take HYSYS time from the other streams before the tag. It belongs to step B's acceptance, after the tag.

## Appendix B The paper session's proposal, version 2 (the text of its message of Fri 4 Dec, about 17:20 UTC)

Kept as a record and for the reasons behind the design. It binds nobody where sections 1 to 5 or Appendix A say otherwise; its line numbers are of build d818136, and its section 8 (owners and hours) and its step A (which edited two existing files) are replaced by sections 2 to 4.

Paper session, answer to your message of 17:17 UTC, point (2): the workbook proposal's full text, Haochen's words with their times, and for each part the files of the repository it would change (section 12). Nothing in it is of a test. It replaces my message of about 17:02 UTC, which carried the same text with section 10 still as recommendations, if that one reaches you. Points (1) and (3) are noted, thank you.

HAOCHEN'S WORDS TO ME ON THIS MATTER (times in UTC, from my clock)
- About 16:53: "can we change the input for user, from one excel book and several .json file, to two excel book? As it is not natural for user to input .json file. That should be very easy, I think meanly involve two parts, one is changing the setting workbook prepared, another is change the MAS part who read this file. Of course, the MAS can convert setting work book into excel files in its process. Make a proposal for the advising sessions on this matter."
- About 17:00: "To clarify: basically merge answer.json and reaction.json to a excel workbook, something a human can prepare by himself. Thank you"
- About 17:04: "Yes, all five". This was his whole answer to my question "Do my five recommendations stand as your decisions?". He gave no other words on the five points, so their wording is mine, and all five have this one time. The five points as they stood before him in my chat message:
  1. "source.json may stay a JSON file."
  2. "Build the converter now on a side branch; add the option to the chain command when that file may change."
  3. "The tests keep their frozen JSON for the runs of record."
  4. "The builder shows you the empty template and cs4's filled one early, and you say what is unnatural."
  5. "A run with no publication and no source.json is future work."
His words to you of about 17:00 and 17:08 (mandatory, as soon as possible without affecting the other sessions, may land after the tests) fit points 2 and 3. His "Yes, all five" is not a word to start a build; that word is the one he gave you.

THE FILES, IN SHORT (the table is section 12)
- Step A, the workbook and the converter: new files only (a package sketch2sim/optim/case_sheet/ and tests in tests/optim/), plus one line in tools/paper/audit_no_cs4.py (the tuple NEW_FILES, line 151). No file that a chain command or a search command runs.
- Step B, the option on the chain command: tools/sprint/run_case.py and its tests; sketch2sim/optim/record_check.py only if the workbook's hash enters a hash link.
- The development cases: new files in the three case folders, and the foot of SOURCES.md there.
- The pages: USER_SHEET.md, ANSWERS_FORMAT.md, STRUCTURE.md 3.1, PARTS.md, KNOWLEDGE_FLOW.md, and the tables of FREEZE.md if a converted twin is listed.

THE PROPOSAL'S FULL TEXT

### Proposal: two Excel workbooks as the user's input (the case workbook)

**For:** the advising session. **From:** the paper session (AI-written; nothing is built or changed by this note). **Date:** Fri 4 Dec 2026, 17:00 UTC; sections 1, 4 and 6 changed at 17:01 UTC after Haochen's clarification; section 7, item 6, and section 12 added at 17:17 UTC at the advising session's request. **Status:** a proposal on Haochen's request; he decided the five points of section 10 at about 17:04 UTC. It carries no word of his for a build. No reviewer agent read it; section 9 lists what I did not check. Nothing in it is of a test. It is not on the path to the tag.

#### 1 What Haochen asked for

His words in the paper session's chat, about 16:53 UTC:

> "can we change the input for user, from one excel book and several .json file, to two excel book? As it is not natural for user to input .json file. That should be very easy, I think meanly involve two parts, one is changing the setting workbook prepared, another is change the MAS part who read this file. Of course, the MAS can convert setting work book into excel files in its process. Make a proposal for the advising sessions on this matter."

I read his last sentence as: the system may convert the new workbook into the JSON files inside its own process. Section 3 is built on that reading.

His clarification, about 17:00 UTC:

> "To clarify: basically merge answer.json and reaction.json to a excel workbook, something a human can prepare by himself."

So the scope is the two files `answers.json` and `reactions.json`, and the measure is that a person can fill the workbook alone. Section 4 is written to that measure.

#### 2 What a user writes today (code read at build `d818136`; `USER_SHEET.md` and `ANSWERS_FORMAT.md` read on `sprint/dec7`)

1. The chain command takes five files of a case (`tools/sprint/run_case.py:2168-2173`): `--image`, `--workbook` (the settings workbook), `--answers`, `--source-sheet`, and `--reactions` when the drawing has a reactor.
2. The files (`USER_SHEET.md`, section 1):

| File | Who writes it | Who reads it |
|---|---|---|
| `setting_{case}.xlsx` | the user, from the template of `python -m sketch2sim.optim.settings new` | the stages and the evaluation |
| `answers.json` (`s2s-answers-1`) | the user, by hand | the stages, after the format check |
| `reactions.json` (`s2s-reactions-1`) | the user, by hand | the Basis agent and the reaction step |
| `source.json` (`s2s-source-1`) | the writer of the sheet, before the answers | only the chain's own checks, never a stage |
| `drawing.json` | the writer of the sheet | stage `checks` (the hashes of the image and of `source.json`) |

3. The JSON forms are not small for a user. Every entry of `answers.json` carries an id, a quantity class, a place, a value, a unit, its bases, a source and the id of its line in `source.json`. A reaction carries nested records: stoichiometry, orders, and parameter sets whose constants each have a value and a unit.
4. The two files are named in many places: `agents/basis_agent.py`, `spec_loop/answers.py` (the builder's loader), `spec_loop/stage.py`, `reaction_step.py` (`read_reactions`), `tools/sprint/run_case.py` (the answer check, the prompt audit, the record) and `tools/paper/values_by_origin.py`.
5. Two pages fix the formats. `ANSWERS_FORMAT.md` is frozen with the tag `test-freeze`. A change of `USER_SHEET.md` needs Haochen's word. The two tests keep their own frozen files (`USER_SHEET.md`, section 8).
6. The settings workbook already has what a second workbook needs: a strict reader on openpyxl (`sketch2sim/optim/settings/workbook.py`), a catalogue of sheets and tables (`catalogue.py`), the commands `new` and `check`, and a script that builds the template (`tools/optim/build_settings_template.py`). openpyxl is already a requirement (`pyproject.toml:20`).

#### 3 The proposal in one paragraph

Add a second workbook, the case workbook `case_{case}.xlsx`, as the user's form of `answers.json` and `reactions.json`. One converter in code turns it into exactly those two files. Every stage, check and audit keeps reading the JSON files as today. So no reader changes, the two JSON formats do not change, and the settings workbook does not change. The user writes two workbooks, and the JSON files become something the system makes.

#### 4 The case workbook: made for a person

1. The sheets follow how a person thinks of a case. Each is a plain table with one header row.

| Sheet | One row per | What the person types |
|---|---|---|
| `case` | (single cells) | the case label, the version, the status, the SHA-256 of the source sheet, and the package (`not given` in the template) |
| `components` | component | the HYSYS library name |
| `values` | value of a feed stream or of a unit | the stream or unit, what it is (flow, temperature, pressure, pressure drop), the value, its unit and basis |
| `compositions` | feed stream and component | the fraction and its basis |
| `product` | (single cells) | the product stream, the product component, the purity and its basis |
| `columns` | column | the label, the stage count and the feed stage (`not given` in the template), the condenser type |
| `reactions` | reaction | the name, the type, the base component, the form of the rate law, the regime, the rate basis, the reactor's label on the drawing, catalyst yes or no |
| `stoichiometry`, `orders` | reaction and component | the coefficient; the order |
| `constants` | reaction, parameter set and constant | the value and its unit; the set's role and fitted range |
| `limits` | limit | where, maximum or minimum, the value, its unit and basis |
| `answers_to_questions` | answered question (optional; only after a failure, `USER_SHEET.md`, section 6) | the question's id and the answer |

2. What the person does not type: the format markers; the quantity class and the place of an entry, which follow from the sheet and the column; and the ids of the entries, which the converter numbers where the id cell is empty.
3. The columns of the audit sit at the right of each table and may stay hidden: the id, the source (`drawing`, `answer` or `DEFAULT`), the id of the line in the source sheet, the provenance text.
4. An option, to be confirmed by a reader of the answer check before it is built: where the source-line cell is empty, the converter fills it with the one line of the source sheet that has the same quantity, place, value, unit and bases, and it stops when no line or more than one line fits. Checks 2 and 4 would then hold what they hold today: a value passes only when such a specification line exists. Without this option the person types the id of the source line for every value.
5. Every key of the two JSON formats still has exactly one place in the workbook, so the conversion loses nothing; `from-json` puts a hand-chosen id into the id cell. The literal `"not given"` is typed as text. A DEFAULT row has an empty value cell.
6. The closed lists of `ANSWERS_FORMAT.md` (units, bases, kinds, roles, condenser types) are dropdown lists in the template. Text columns are formatted as text, so that Excel does not turn a label into a date or a number.
7. The SHA-256 of the source sheet stays a cell that the writer fills. If the converter computed it, check 1 of the answer check would lose its meaning.
8. The template ships empty and names no case. A script builds it, as for the settings template.

#### 5 The converter

One small package (for example `sketch2sim/optim/case_sheet/`), on openpyxl and the standard library, with five commands:

| Command | What it does |
|---|---|
| `new {dest}` | copies the empty template |
| `check {workbook}` | reads and validates; writes nothing; names the sheet and the cell of each problem, never a value |
| `to-json {workbook} --out {folder}` | writes `answers.json`, and `reactions.json` when the workbook holds a reaction, in one fixed layout (key order, indentation, number form); also a small record `sheet_conversion.json` with the SHA-256 of the workbook and of each file written, and the converter's version |
| `from-json --answers {file} [--reactions {file}] {dest}` | writes a workbook from existing files; refuses a key it does not know, so that nothing is dropped silently |
| `roundtrip --answers {file} [--reactions {file}]` | `from-json`, then `to-json`, then compares the parsed content with the original (numbers by value, text exactly, booleans as booleans); exit 0 only when equal, 6 or 7 for the two kinds that A.9 lists apart, 4 for any other difference |

Rules:

1. The converter checks form only. The format check of the answers, the answer check against the source sheet and `Reaction.model_validate` stay where they are, and run on the converted files.
2. The same workbook always gives the same bytes. A workbook file's own hash changes with every save in Excel, so the identity of the content is the hash of the converted files. The record keeps both.
3. A hand-written JSON file and its converted twin have the same parsed content but not the same bytes, because the hand layout differs. So the hashes of a converted twin are new, while its content and its `version` number are unchanged. How the freeze's tables list such a twin is the advising session's to decide.

#### 6 Three steps for the system

**Step A: the converter as its own tool; the chain command does not change.** The user fills the two workbooks, runs `to-json` once, and starts the chain with the converted files as today. No file that a frozen or rehearsed command runs is changed. So this step can be built at any time, also after the tag.

**Step B: one option on the chain command.** `run_case.py --case-workbook {xlsx}` takes the place of `--answers` and `--reactions`. The command calls the same converter first, writes the two files into the run folder, records the three hashes, and then runs as today with those paths. The places that use the paths today are `run_case.py:1077-1082`, `:2259-2265`, `:2366-2426`, `:3353-3373` and `:3454-3456`. This is what Haochen describes: the system converts the workbook in its own process. It touches C-R's file, which tonight's rehearsal runs, so its time is the advising session's to set.

**What stays JSON after both steps:** `source.json` and `drawing.json`. They are records of the audit (the printed values of the publication with their classes; the hashes). A user does not think in them, and no stage reads `source.json`. The chain command still needs `--source-sheet`.

**Step C, not proposed now: a user with no publication.** The converter could write a `source.json` from the workbook's own rows, each line marked as the user's reading, and the chain could compute `drawing.json`. Then a user needs the drawing and two workbooks, and nothing else. It changes what the answer check means for such a run, since there is no publication to compare with, so such a run would carry its own label. It is a larger change of the checks. With steps A and B a person can prepare the case workbook alone, but the run still needs the source sheet of the publication for the audit; only step C removes that for a person with a problem of his own. I would leave step C as future work unless Haochen asks for it.

#### 7 The freeze, the tests, and what the paper may say

1. The JSON formats do not change. `ANSWERS_FORMAT.md` gets one added section on the workbook form; no field changes. `USER_SHEET.md` changes in section 1 (the table of files), in section 5 (the audit: one hash line for the workbook, and "the converter ends with exit 0" beside step 2) and in section 7.
2. Development cases. The custodian makes `case_cs4.xlsx`, `case_cs4_separation.xlsx` and `case_oracle3.xlsx` with `from-json`, runs `roundtrip`, and records the hashes. cs4's sheet has a reaction, so it covers `reactions.json`. One chain run from the workbook form on the separation section, to `dry_run` (about 14 min of HYSYS, as amendment 72.5 is cited to me), shows the whole path. The cases' JSON files of record need not move.
3. The two tests. Their frozen files are not touched. My recommendation: every attempt of record keeps reading the frozen JSON files, on the path that was rehearsed. Haochen makes the workbook form of each test's sheet in custody with `from-json` and `roundtrip`; the paper session writes him the numbered steps when the tool exists. No session sees a test's sheet for this.
4. What the paper may then say. The user gives a drawing and two Excel workbooks. The system converts the case workbook into the files its stages read. For the benchmark cases a source sheet of the publication sits beside them for the audit. For the tests: their sheets were written and frozen in the JSON form before the workbook form existed, and both forms hold the same content by the round-trip check. If step B is not merged, the paper says that the conversion is a separate command.
5. A run of a test from the workbook form is possible only as Haochen's decision, as a new version of that test's inputs, and after step B was tried on a development case. I do not recommend it: a fault on a new path would cost one of a test's three attempts.
6. Who asked and who drafted (`RULES.md` rule 19). Haochen asked for this feature; he has seen the tests. The paper session drafted this note; it read six candidate tests on Haochen's word on 2 December (`KNOWLEDGE_FLOW.md`, section 5, item 15). Nothing of a test is used in it. The feature changes no value that a stage reads, and `roundtrip` shows that for every sheet.

#### 8 Work, owners and time (estimates, nothing measured)

| Work | Suggested owner | Hours |
|---|---|---|
| The template, its catalogue and its build script | A-S2 (it did part P12b, the general settings template) | 3 to 4 |
| The converter with its five commands and stand-in tests | A-S2 | 5 to 7 |
| Step B: the option on the chain command, with tests | C-R | 2 to 3 |
| The workbooks of the three development cases, the round trips, the hashes | the custodian | 1 to 2 |
| The pages (section 7, item 1; `STRUCTURE.md` 3.1; the run guide) | advising session | 2 to 3 |
| Readers, builds, a suite reading | advising session, suite runner | one build cycle for step A; one more for step B |

1. **The sum.** Step A is about 11 to 16 session hours. Step B is about 2 to 3 more, plus its build cycle.
2. **Why it is more than a small edit.** The idea is simple, because no reader changes. The work is in the two formats, which have many fields, and in Excel's own typing, which needs care.
3. **What it needs.** No HYSYS at all, and no live model call. On machine A no pytest runs while the rehearsal's marker stands (amendment 116), so the builder's tests run elsewhere or later.
4. **Its place in the queue.** The tag, the closed loop and the RAG build come first. This build is on none of their paths.

#### 9 Risks, and what I did not check

1. **Excel changes what was typed** (a label read as a date, 1.0 saved as 1, a space at the end). The template's cell formats, the strict reader, `check`, and the comparison rules of `roundtrip`.
2. **A count or a version comes back as 3.0.** The converter writes a whole number as an integer where the format's field is a count, a version or a stoichiometric coefficient. The loaders' own checks run afterwards.
3. **The workbook and the JSON drift apart** when someone edits the JSON after the conversion. `sheet_conversion.json` holds both hashes. With step B the chain converts at every run, so there is no second copy to edit.
4. **A second way into the chain command shortly before the tag.** Step A changes no command. Step B waits for the advising session's time.
5. **The claim outruns the build.** Section 7, item 4, gives the wording for each state.
6. **Not checked by me:**
   - `FREEZE.md` (not opened; its rules are cited only as `USER_SHEET.md` and `RULES.md` cite them);
   - whether the settings reader can read a second catalogue as it stands, or needs a small generalisation (I read only its list of functions);
   - whether the settings workbook's optional row that names an `answers.json` (`catalogue.py:327`) is affected;
   - the inside of `spec_loop/answers.py`;
   - the tests' sheets, which are closed to me.

#### 10 Haochen's decisions

The paper session asked him in chat whether its five recommendations stand as his decisions. His answer, about 17:04 UTC: "Yes, all five". So each point below is decided as it was recommended. This settles these five points. It is not his word to start a build; that word is his to give to the advising session. The advising session reports his words to it of about 17:00 and 17:08 UTC: the change is mandatory, it should be done as soon as possible without affecting the other sessions, and it may land after the tests.

1. **May `source.json` stay a JSON file?** Decided, as recommended: yes. It is the audit's record of the publication, not the user's input, and no stage reads it.
2. **Step A only, or A and B?** Decided, as recommended: A now, on a side branch, by a session that is free; B at the first merge where the chain command may change, which the advising session names.
3. **The tests.** Decided, as recommended: their attempts of record keep the frozen JSON files, and Haochen makes their workbook form in custody for the paper's statement.
4. **The look of the template.** Haochen is its first user. Decided, as recommended: the builder sends him the empty template and cs4's filled one before the converter is finished, and he says what is unnatural.
5. **Step C** (no publication, no `source.json`). Decided, as recommended: future work, one sentence in the paper.

#### 11 Left to the advising session

1. The owners and the times.
2. Whether step A's package needs a try under `FREEZE.md` rule 9, or nothing because no command of the freeze runs it.
3. Where the converted files sit in a run folder (step B), and whether the workbook's hash enters a hash link.
4. How the freeze's tables list a converted twin (section 5, rule 3).
5. The page amendments, the row in `PARTS.md`, and the custodian's brief for the three workbooks.

#### 12 Which files of the repository each part changes (code at `d818136`)

| Part | New files | Existing files changed | Not changed |
|---|---|---|---|
| 1. The case workbook's catalogue and the empty template (step A) | `sketch2sim/optim/case_sheet/__init__.py`, `catalogue.py` (names for example) | none, if `new` writes the empty workbook from the catalogue in code; `pyproject.toml` (one line of package data, lines 56 to 59) only if a binary template is shipped, as the settings package does | `sketch2sim/optim/settings/*` |
| 2. The converter and its commands (step A) | `sketch2sim/optim/case_sheet/__main__.py`, `convert.py`, `workbook.py` (names for example); `tests/optim/test_case_sheet_*.py` | `tools/paper/audit_no_cs4.py`: the tuple `NEW_FILES` (line 151), so that the no-cs4 audit covers the new package (P-S1) | `spec_loop/answers.py`, `spec_loop/stage.py`, `reaction_step.py`, `agents/basis_agent.py`, `tools/sprint/run_case.py`, `tools/paper/values_by_origin.py`, every file of the fork |
| 3. The development cases in the workbook form (the custodian) | in `docs/optimization/sprint/dev_cases/cs4/`, `cs4_separation/` and `oracle3/`: `case_{case}.xlsx` and `sheet_conversion.json` | the foot of `SOURCES.md` in `cs4/` and `cs4_separation/` (the new hashes); `content_audit.txt` there, if the audit is run again | `answers.json`, `reactions.json`, `source.json`, `drawing.json`, `setting_{case}.xlsx` |
| 4. Step B, the option on the chain command (C-R) | none | `tools/sprint/run_case.py`: the parser (lines 2168 to 2173), the start-up reads (2255 to 2266), the manifest's files (1077 to 1082), the record's sheet files (3454 to 3456), and its tests in `tests/optim/`; `sketch2sim/optim/record_check.py` only if the workbook's hash enters a hash link | every stage; the lines that pass the two paths on (2366 to 2426, 3353 to 3373) need no edit when the command sets the two paths to the converted files |
| 5. The pages (the advising session) | a brief for the builder and one for the custodian in `briefs/` | `USER_SHEET.md` (sections 1, 5 and 7), `ANSWERS_FORMAT.md` (one added section), `STRUCTURE.md` 3.1 (lines 66 to 80, for step B), `PARTS.md` (one row), `KNOWLEDGE_FLOW.md` (who asked and who drafted: section 7, item 6, of this note), the tables of `FREEZE.md` if a converted twin is listed | the formats `s2s-answers-1`, `s2s-reactions-1` and `s2s-source-1` |
| 6. The tests' sheets in the workbook form (Haochen, in custody) | none in the repository | none | the tests' frozen files |

Step A therefore changes one existing file, `tools/paper/audit_no_cs4.py`, and no file that a chain command or a search command runs. The line numbers of `run_case.py` are those of build `d818136`.
