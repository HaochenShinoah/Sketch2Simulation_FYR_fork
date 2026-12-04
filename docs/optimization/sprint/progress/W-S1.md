FOR THE ADVISING SESSION: your ruling of 21:04, item 3 (b) is built in a5b7886d. Key order alone ends with exit 6 in `roundtrip` and `compare`, each object listed as `key_order`, and the lines end with one line of the counts. 108 stand-in tests pass, and the done line is unchanged. Exit 7 is kept for (c), which I hold: item 6's statement (section "The statement owed by the ruling of 21:04, item 6") finds one reader that tells a missing DEFAULT `value` from `null`. So both absences stay refusals (exit 3) until you rule again. One question is open: should `from-json` write the twin for key order alone and end with 6 (Requests, item 4)? The BUILD REQUEST names a5b7886d and waits for the tag. 21:14 UTC, Fri 4 Dec.

BUILD REQUEST: head a5b7886d of `sprint/w-s1-case-sheet` (the note's commit after it changes this note only). Files: `sketch2sim/optim/case_sheet/` (`__init__.py`, `__main__.py`, `catalogue.py`, `commands.py`, `compare.py`, `convert.py`, `examples.py`, `reader.py`, `selfcheck.py`, `tables.py`, `writer.py`), `tests/optim/test_case_sheet.py`, `tests/optim/test_case_sheet_edges.py`. QUICK FILES: `tests/optim/test_case_sheet.py`, `tests/optim/test_case_sheet_edges.py`. It waits for the tag (A.18: the head enters no build of `sprint/int-gen-1` before it). No HYSYS, no live call, no settings import. After the NG3 merge the head moves to `sprint/w-s1-case-sheet-r2` (the re-cut of section 2, item 6), and this line then names it.

# W-S1: the case workbook (progress note)

Branch folder: `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\nifty-mcnulty-5a7584` (branch `sprint/w-s1-case-sheet`, cut from `origin/sprint/dec7` at `da2e6bb6`).
Run folder: `C:\work\w_s1_run` (a plain export of build `69fe5de`; it stands until the re-cut). Preview folder: `C:\work\case_workbook_preview`.
Brief: `briefs/CASE_WORKBOOK_2026-12-04.md`. Start prompt: `startup/11_PROMPT_case_workbook.md`.

## RESUME

- Done:
  - The package `sketch2sim/optim/case_sheet/`: the catalogue, the strict reader, the writer, the conversion both ways, the comparison, the six commands (`new`, `check`, `to-json`, `from-json`, `roundtrip`, `compare`), `self-check`, and the made-up examples.
  - Two test files: `tests/optim/test_case_sheet.py` (29 tests) and `tests/optim/test_case_sheet_edges.py` (79 tests).
  - The early look, sent at 19:19 UTC. Haochen approved the layout at 19:52 UTC, so it stands unchanged.
  - One review by three reader agents, fixed once in cd30bc79 (section "The review").
  - The done line from cd30bc79 (Log, about 20:04 UTC), and again from b63e4c92's package (Log, 20:49 UTC).
  - 128.8, item 3, in b63e4c92: each refusal names its rule (Decisions taken, item 22). The stand-in test of the two loaders for 128.8, items 2 and 3 is in the same push.
  - The ruling of 21:04, item 3 (b), in a5b7886d: key order alone ends with exit 6 (Decisions taken, item 23). The done line from a5b7886d is unchanged (Log, 21:11 UTC).
- Next:
  - Wait for the advising session's answer to my message of about 21:10: its ruling again on (c), and its answer to Requests, item 4.
    - If (c) stands for both absences or for the limits alone:
      - `from-json`'s refusal of that absence goes; the cell is written empty;
      - `compare.py` lists the absence as `absent_key` at its place, and `roundtrip` and `compare` end with exit 7 when an absence is among the differences and nothing else is, key order apart;
      - the refusal tests of that absence become tests of item 5 (each absence alone, an absence with shuffled keys, each with one real difference);
      - the words of item 4 go into the docstrings, push, and the BUILD REQUEST names the new head.
    - If `from-json` should write the twin for key order alone: it ends with 6, writes the workbook, and its record says so. That waits for the answer.
  - Watch each new amendment for the one that reports the NG3 merge. 128.1, item 2: the merge waits for Haochen's answer on one question. At the next step boundary after that amendment, make the re-cut:
    - `git fetch origin; git switch -c sprint/w-s1-case-sheet-r2 --no-track origin/sprint/dec7; git checkout sprint/w-s1-case-sheet -- sketch2sim/optim/case_sheet "tests/optim/test_case_sheet*.py" docs/optimization/sprint/progress/W-S1.md`;
    - commit, push to `sprint/w-s1-case-sheet-r2`, tell the advising session;
    - delete `C:\work\w_s1_run`, and from then on run in the branch folder;
    - run the tests and the done line once more there, and make the BUILD REQUEST name the new head.
  - 127.3: the bench search starts on R-S1's message or at 22:30 UTC, whichever comes first. From its marker on, no pytest runs on machine A, and a push carries the block "Pushed without a test run on machine A".
- A successor must know:
  - Until the re-cut, the code runs only in the run folder. The branch's tree lacks `spec_loop/answers.py` and `reaction_step.py`.
  - Before each run, copy the package and the two test files into the run folder, byte for byte.
  - Run from that folder: `Push-Location C:\work\w_s1_run; $env:PYTHONPATH = 'C:\work\w_s1_run'; C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe -m sketch2sim.optim.case_sheet self-check; Pop-Location`.
  - Run pytest only when no marker `logs\notes_A\HYSYS_IN_USE_*.md` stands. Use `-p no:cacheprovider --basetemp C:\work\w_s1_run\_pytest`, and name only the two test files.
  - The done line's script ran from the session's scratchpad. It holds nothing more than the commands that the Log names.
- The run folder stands. Its subfolders are mine: `_out` holds the outputs of runs, `done2` among them; `_pytest` holds pytest's temporary files; `_review_a`, `_review_b` and `_review_c` hold the readers' scripts, on made-up data only. Nothing in its exported tree is edited, except the copies of my own files.

## Requests

1. To R-S1 (`sketch2sim/optim/reaction_step.py`), no hurry, after the tag is fine. The words of a limit's quantity (`temperature`, `pressure`) and bound (`max`, `min`) live inside `read_reactions`, so the catalogue cannot import them, as section 2, item 2 of the brief asks. Please give them module-level names (for example `LIMIT_QUANTITIES` and `LIMIT_BOUNDS`).
   - Until then the catalogue holds the two short lists itself, and two stand-in tests pin them against `read_reactions`.
   - The advising session's ruling (126.10, item 2): the catalogue may hold them so, with its two pins, until R-S1 names them.
2. To the advising session, for A.20 (reader A's point 7): a difference of key order alone.
   - Today a JSON file whose keys stand in another order than the formats' order gets no twin. `from-json` refuses it (the line `not_held`, then a line `order` with the place), and `roundtrip` ends with exit 4. This is what A.9 asks: "It also compares key and list order".
   - A test file in custody that a hand or another tool wrote in another order would then give an exit code and nothing else.
   - Should a difference of key order alone, in an object and never in a list, be listed apart as `number_type` is (a line with the place, and exit 0)? Until you rule, I keep A.9 as it reads.
   - ANSWERED: by the advising session's message of 20:36 and by 128.8, item 2. A.9 is changed: the difference is listed apart where a stand-in test shows that the file's loader gives the same result for shuffled keys. Where a loader reads the order of an object's keys, the refusal stays for that object.
   - MY FINDING. I sent it by message at about 20:40. The stand-in test is `test_the_two_loaders_on_shuffled_keys_and_on_the_two_absences`, on made-up files.
     - `reaction_step.read_reactions` gives the same result for shuffled keys.
     - `spec_loop.answers.load_answers` gives an equal dict, but hands each object's keys on in the file's order.
     - In build 29cd860, the basis stage (`sketch2sim/optim/agents/basis_agent.py`) reads both files with `load_sheet`, through `_load_sheet_file` and `completion_run.load_json`.
     - Its `user_prompt` writes `json.dumps(sheet_for_prompt(...))` of each file into the model's prompt, and `sheet_for_prompt` keeps each object's key order.
     - So a loader of the chain reads the order of every object of both files, and the refusal stays for every object.
     - This changes if the advising session rules that the prompt's text does not count, because a twin is never the input of a run of record. Until then, `from-json` refuses (the line `not_held`, then each `order` line with its rule) and `roundtrip` ends with exit 4. The test `test_keys_in_another_order_are_refused_and_named_by_their_object` pins this.
   - RULED AGAIN at 21:04, by message; amendment 130 will write it into A.9 and A.20. The prompt's text counts, so exit 0 stays strict, and key order alone gets an exit code of its own. Built in a5b7886d:
     - `roundtrip` and `compare` list each object as a line `key_order` with its place, end with one line of the counts, and end with exit 6;
     - any other difference wins (exit 4), and any refusal too (exit 3);
     - `from-json` writes no workbook in that case (exit 3: `not_held`, the `key_order` lines, the counts). See Requests, item 4.
3. To the advising session, also for A.20: the refusals of files that the loaders accept. The workbook refuses the cases below, either by the formats' pages or because one cell cannot hold the content:
   - a limit's unit outside the units that `ANSWERS_FORMAT.md` gives temperature and pressure (`USER_SHEET.md` 2.2 names those units);
   - two reactions of one name (the reaction sheets name a reaction by its name);
   - a reactions file without `limits` (an empty sheet reads back as an empty list);
   - a reactions file without `version` (2.2 and N14);
   - a DEFAULT entry with no `value` key (its empty cell reads back as null);
   - a text of spaces alone, or a space at an end of a name or a reference;
   - a limit's id, a question's id or a column's label given twice;
   - a stage count, feed stage or condenser type under `values` that no column holds;
   - an answered question without its id or its answer.
   Each is off the format, or one cell cannot hold it, so I keep them all. Say if any should be taken.
   - ANSWERED: by the message of 20:36 and by 128.8, item 3.
     - The other seven stay refusals, each with a message that names the place and the format's rule. Since b63e4c92 each such line ends with its rule (Decisions taken, item 22), and a stand-in test pins each one with its place.
     - Two absences become listed lines (`absent_key`), on the condition of item 2: a reactions file without `limits`, and a DEFAULT entry with no `value` key.
   - MY FINDING, by the same stand-in test:
     - `read_reactions` reads a file without `limits` as one with `[]`;
     - `load_answers` keeps a DEFAULT entry without `value` apart from one with `null` (alike by `.get`, not as dicts);
     - the basis stage's prompt shows both forms apart, as in item 2.
   - So both stay refusals on the same reading, each line with its rule (`RULE_LIMITS`, `RULE_DEFAULT_VALUE`). The same ruling would change all three.
   - RULED AGAIN at 21:04. The two absences would get a second exit code of their own, (c), on one condition: no code may read a DEFAULT entry with no `value` key differently from one with `value` null. Item 6 asks for a statement before (c) is built. The statement finds one such reader (section "The statement owed by the ruling of 21:04, item 6"). I sent it at about 21:10, and (c) waits for the advising session to rule again. Exit 7 is kept for it. Both absences stay refusals (exit 3, each with its rule) until then.
4. To the advising session (sent at about 21:10): `from-json` and key order alone.
   - Today `from-json` writes no workbook when only the order of an object's keys differs: exit 3, the line `not_held`, the `key_order` lines and the counts.
   - Under A.20, such a test then has no twin, and it leaves custody with exit 3, which a real refusal gives too; `roundtrip` alone tells it by its exit 6.
   - Should `from-json` write the twin in that case and end with 6? Its record would then say that the key order differs. Until you rule, `from-json` stays as built: it writes a workbook only when the workbook holds the content exactly.

No request addressed to W-S1 was found in the progress notes of the other branches at 20:53 UTC (they name W-S1 only where they sum up amendments).

## Decisions received

- Amendment 123 (`da2e6bb6`, read at the start, 18:50 UTC): the stream, its brief and its rules.
- Amendment 124 (`ed8bd706`, read at 19:21 UTC): no marker stands on machine A, so its streams run their owed tests now (124.2, item 3); the W-S1 session started on Haochen's click (124.3). Nothing else for W-S1.
- Amendment 125 (`450bb2b2`, read at 19:21 UTC): nothing for W-S1.
- Amendment 126 (`397a9e6b`, read at 19:51 UTC):
  - 126.9: gate NG3 holds at build 69fe5de. The NG3 merge is made only on Haochen's word, and an amendment will say when the re-cut of W-S1 comes.
  - 126.10, item 2: the early look is with Haochen since 19:44, and I change the layout once on his words. It also holds the ruling on my request (Requests, item 1). My head enters no build before the tag.
  - 126.7, item 7: from the bench search's marker on, no pytest runs on machine A. I look before every test run.
- Haochen's words, written to me directly in this session at about 19:52 UTC: "Thank you I like the workbook layout, you can proceed". So the layout of the early look stands, unchanged. I told the advising session by message at 19:52.
- The advising session's message of 20:36 UTC: its rulings on Requests, items 2 and 3, which 128.8 then wrote down. Its item 4: the custody step (A.20) stays after each test's attempts of record; nothing of the package runs on a test's file before that, and I never see such a file.
- Amendment 127 (`613e327c`, read at 20:41 UTC):
  - 127.3: the bench search starts on R-S1's message or at 22:30 UTC, whichever comes first. Its marker stops every pytest on machine A for about 2.5 hours.
  - 127.10, item 2: every session on machine A keeps its RESUME block current at every push.
- Amendment 128 (`8c93f694`, read at 20:46 UTC). It was written from the messages up to 20:40, so it does not answer my message of about 20:40.
  - 128.1, item 2: the NG3 merge waits for Haochen's answer on one question, so the re-cut does not come yet.
  - 128.1, item 5 and 128.8, item 1: the layout stands.
  - 128.8, items 2 and 3: A.9 is changed, and the brief's sentence with it (Requests, items 2 and 3). The seven refusals stay, each with its place and its rule.
  - 128.8, item 4: the BUILD REQUEST waits for the tag. W-S1's request 1 (module-level names in `reaction_step.py`) comes after the tag.
- Amendment 129 (`78da2235`, read at 21:11 UTC): nothing for W-S1. 129, item 2: no marker stands on machine A; the bench search starts on R-S1's message or at 22:30 UTC. 129, item 3: the NG3 merge still waits for Haochen's answer.
- The advising session's message of 21:04 UTC, which amendment 130 will write into A.9 and A.20:
  - The prompt's text counts, so exit 0 keeps one meaning: a run from the workbook gives every stage and every model prompt what the files gave.
  - `roundtrip` and `compare` list each difference of key order alone as `key_order` and each of the two absences as `absent_key`, each with its place and never a value. They end with one line of the two counts.
  - They end with a code of their own when key order alone differs (b), and with a second code when an absence is among the differences and nothing else is, key order apart (c). Every other refusal keeps its code, and any other difference wins.
  - I choose the two codes: 6 for (b) and 7 for (c), named in this note.
  - The words of item 4 are for the two codes in the docs.
  - The stand-in tests of item 5.
  - The statement owed by item 6, before (c) is built.
  - The done line does not change, and the BUILD REQUEST still waits for the tag.

## Questions for Haochen

1. Not blocking. For the early look, one point of the proposal that the rulings changed: the proposal says that the converter numbers an entry's id where the id cell is empty.
   - Ruling A.1 says that an empty cell means an absent key, and the round trip needs that. So the converter numbers nothing: the person types each id (`a01`, `a02` ...), and `to-json` stops (the loader names the cell) when one is missing.
   - His word of 19:52 approves the layout as it stands, ids typed. The numbering comes only if he asks for it.

## Decisions taken by W-S1 (for the readers)

1. The product sheet has a `purity_rule` cell beside `purity_id`, `purity_source` and `purity_source_ref` (A.1 lists three). The purity is an answer entry, which may have a `rule`, and A.1, item 5 asks one cell for every key.
2. `compositions` and `columns` have no audit cells. Their entries' audit cells are on the entry's row of `values` (or of `answers_to_questions`), so each key keeps exactly one cell.
3. The condenser type has no dropdown of its own. It is typed in the `value` cell of its row of `values`, and that column holds the value of every quantity, so a dropdown there would refuse every other value. Every other closed list of A.13 is a dropdown.
4. `check` refuses a word outside its dropdown's list (code `not_in_list`): a pasted cell passes Excel's dropdown unchecked.
5. A quantity without a unit (stage count, feed stage, condenser type, package, component name) has an empty unit cell, read as the unit `""`. A DEFAULT row's empty value cell is read as `null`.
6. `reactions.json` is written when the case sheet gives `reactions_version` or a reaction sheet has a row. Its `case` is the case sheet's one `case` cell, so `from-json` refuses a reactions file whose `case` differs from the answer file's.
7. `catalyst` is one of the words `true`, `false`, `unknown`, written as `true`, `false` or `"unknown"`. `fitted_range` is `unknown` or `ranges` (the ranges on `fitted_ranges`).
8. `from-json` makes the workbook and reads it back in memory first. It writes it only when it holds both files' content exactly, the order of each object's keys included. Else it prints the line `not_held`, each difference, and the `key_order` lines with their counts (exit 3). With `--record FILE` it also writes a record `sheet_conversion.json` (the custodian's task 7 asks for one in each case folder).
9. No command writes over an existing file (code `exists`), and none leaves a file or a folder of its own behind when it stops part way.
10. A problem line is one JSON object: `code`, then `sheet` and `cell`, or `file` and `where`, or both.
    - A key path names a key of the formats by its name, and a key that names a component, a species or a constant by its position.
    - Exit codes: 0 done, 2 usage, 3 refused (also a fault of a path), 4 the contents differ, 5 internal.
11. Headers are found by their names, so a person may move a column. A single sheet (`case`, `product`) is read from row 2 only.
12. `check` reads the form and the structure only; the real loaders run in `to-json`, on the files it wrote.
13. Key order and list order are compared. Since a5b7886d, a difference of key order alone in an object is listed apart as `key_order` and ends with exit 6 (item 23). The basis stage's prompt reads the order of every object, so it is never exit 0. A list's order stays a difference. The order of a mapping of names (a composition, a stoichiometry) is the order of its rows, so the workbook keeps it.
14. The converter reads a JSON file as strictly as `design_basis.load_json` does (UTF-8; no NaN or Infinity; no number too large for a float; no key twice). A stand-in test holds the two readers equal on ten made-up files.
15. A path is named by its role (`dest`, `record`, `out`, `workbook`, `source`) or by the converter's own fixed file names, never by the name that the user typed.
16. The text rules:
    - A text cell holds no empty text (`empty_text`) and no text of spaces alone (`blank_text`).
    - It holds no control character, no carriage return, no character that XML cannot hold and no escape `_xHHHH_` (`text`).
    - A cell of a name or a reference holds no space at either end (`spaces`). Prose cells (the form, the notes, the provenances, the policy, the units of constants and ranges) may.
    - `from-json` refuses such a text by the same rules.
17. An entry's id, a reaction's name, a set's id within its reaction, a limit's id, a question's id and a column's label each appear once (`duplicate`).
18. A `values` row of quantity `stage_count`, `feed_stage` or `condenser_type` that no `columns` row names is refused (`orphan`): by `ANSWERS_FORMAT.md` such an entry belongs to its column.
19. A `from-json` problem found in the tables names the cell that it would write and the key path that the cell would hold.
20. The reader:
    - It reads from memory, so a workbook is read whatever its file is named.
    - It reads only the cells that the file holds.
    - It refuses a number in a built-in format that openpyxl does not know (the date formats of East Asian locales), and a number in a format that hides it.
    - Any file that openpyxl cannot read is `not_xlsx`.
21. The known limits, also in the package's docstring:
    - A whole float, `-0.0` among them, comes back as an int, and is listed as `number_type`.
    - openpyxl drops `x005F_` from a text of the string table as it reads it.
22. Each line of a refusal names its rule in words (key `rule`), after the place (128.8, item 3).
    - By its code: `not_in_list`, `duplicate`, `empty_text`, `blank_text`, `spaces`, `text`, `order`, `not_held` (`tables.RULES`).
    - Where a general code (`shape`, `empty`, `orphan`) stands for one rule, the line names that rule:
      - a reactions file's version, and its limits;
      - a DEFAULT entry's value;
      - a question's id and its answer;
      - a column's row under `values`;
      - a fitted range's note.
      These are the constants `RULE_*` of `tables.py`.
    - Each rule is a fixed text, never a value. Lines of other codes are unchanged.
23. The exit codes of the ruling of 21:04, item 3. They are free codes: not 0, and not a refusal's (2, 3, 4, 5, and 130 for an interrupt).
    - 6, (b), built in a5b7886d. `roundtrip` and `compare` end with 6 when key order alone differs. Words in the docstrings: "equal in every value; the order of keys in an object differs from the file compared, so the basis agent's prompt would show the same content in another order".
    - 7, (c), kept and not built: the two absences, held under item 6 (the statement below).
    - The lines:
      - the kinds listed apart (`number_type`, `key_order`), then the differences;
      - then, when a `key_order` or an `absent_key` is listed, one line `{"code": "counts", "key_order": N, "absent_key": M}`. The two counts are numbers, never a value of the sheet.
    - Any difference (exit 4) and any refusal (exit 3) win over 6. A number whose type changed is no difference, and it ends with 0 as before.
    - `from-json` writes no workbook when key order alone differs: exit 3, `not_held`, the `key_order` lines and the counts (Requests, item 4).

## The statement owed by the ruling of 21:04, item 6

Which code reads a DEFAULT entry with no `value` key differently from one with `value` null? I read build 29cd860 (`origin/sprint/int-gen-1`) at about 21:05 to 21:09 UTC. I searched every module of `sketch2sim/optim` outside this package for `"value" in`, `"value" not in`, `.get("value", ...)` and `["value"]`, and read the hits in the modules that read `answers.json`.

- It is read differently in `spec_loop/case.py`, `absolute_pressures` (line 327).
  - For a pressure with a gauge basis, a DEFAULT one among them, it runs `float(entry["value"])` inside `try`.
  - It records the error's name and text in its list of the pressures left unconverted: `KeyError` for the missing key, `TypeError` for null. So the record differs.
- It may be read differently in `spec_loop/answers.py`, `AnswerSheet.package` (line 689) and `AnswerSheet.components` (line 693).
  - Both index `entry["value"]`: the missing key raises `KeyError`, where null gives None (for the package, the path of "not given").
  - I have not traced whether a run hands them a DEFAULT package or component. With `known_rules`, a DEFAULT row's rule must exist in the defaults table.
- It is read alike in:
  - `check_answers`: `entry.get("value") is not None` gives the problem `default`;
  - `iter_entries`, which reads no value;
  - the basis agent's readers of the sheet: `given` (`entry.get("value") is not None`) and `_text_value`.
- Other hits read settings rows, source-sheet lines, HYSYS reads or reaction records, not answer entries. Examples: `run_search._override`, `chain_report`, `pareto_run`, `spec_loop/answers.py` line 590, `spec_loop/stage.py` lines 4909 and 4929.
- The limits: `reaction_step.read_reactions` (`data.get("limits") or ()`) and `run_search.py` line 2000 (`data.get("limits") or []`) read a missing `limits` and `[]` alike. I found no other reader of `limits` outside this package.
- So (c) is not "equal for code" for the DEFAULT absence, and I have not built it (item 6: the advising session rules again).

## The review

One review of each piece by three reader agents, between 19:31 and 19:50 UTC (RULES.md section 9). Each was bound by the start prompt's limits: made-up values only, its scripts and outputs in its own subfolder of the run folder, no file of a case or a test.

- Reader A (the conversion: lossless and exact) found no silent loss in `from-json`. Its points:
  - XML characters (fixed);
  - a column's value left under `values` (fixed, item 18);
  - the text rules in one direction only (fixed, item 16; `x005F_` stated as a limit);
  - the reactions version (fixed);
  - texts of spaces (fixed);
  - `-0.0` (stated);
  - the refusals of files that the loaders accept (kept, and put to the advising session as Requests, items 2 and 3);
  - the places of `from-json`'s problems (fixed, item 19).
- Reader B (the reader: strict and fast). Its points, all fixed:
  - a far styled cell made `check` walk the whole sheet;
  - the East Asian built-in formats;
  - texts of spaces and spaces at the ends;
  - keys given twice;
  - a file that is no workbook, or is named otherwise;
  - formats that hide a number;
  - '@' on the header cells;
  - a closed standard output.
- Reader C (the commands: paths, writes, messages). Its points, all fixed:
  - faults of paths ended with exit 5;
  - a stop part way left files;
  - the record could be the destination;
  - a fixed name in `--out`;
  - a question row without its id or its answer;
  - the places of empty cells that a loader names;
  - each file read once;
  - an empty `--record`.
- The fixes are in cd30bc79, with a stand-in test for each in `tests/optim/test_case_sheet_edges.py`.

## The done line (brief section 3, item 5)

From cd30bc79, on the committed files of the three development cases (equal to build 7f2b498's files), into `C:\work\w_s1_run\_out\done2`. For each case:
- `from-json` (with `--record`), `check`, `to-json`, `roundtrip` and `compare` each end with exit 0.
- The converted files hold no CR.
- They differ from the hand files only in the lines of the whole-valued floats: 7 and 1 for cs4, 2 for cs4_separation, 2 for oracle3.

From b63e4c92's package (20:49 UTC, into `C:\work\w_s1_run\_out\done3`), and again from a5b7886d's package (21:11 UTC, into `_out\done4`): the same exit codes, the same counts and the same places. No `key_order` line, and no line of counts.

The numbers whose type changes (float in the hand file, int in the twin), by key:
- cs4, `answers.json`: `values[1].value[0]`, `values[1].value[1]`, `values[1].value[2]`, `values[1].value[3]`, `values[4].value`, `values[5].value[2]`, `values[5].value[3]`.
- cs4, `reactions.json`: `reactions[0].kinetics.parameter_sets[0].constants[0].value`.
- cs4_separation, `answers.json`: `values[0].value`, `values[3].value`.
- oracle3, `answers.json`: `values[3].value`, `values[10].value`.

For the custodian's task 7 (A.6), the command lines in a detached copy at the named commit. Each is one command line, with `$env:PYTHONPATH` set to that copy on the same line:
- `python -m sketch2sim.optim.case_sheet from-json --answers <case folder>\answers.json --reactions <case folder>\reactions.json --record <case folder>\sheet_conversion.json <case folder>\case_cs4.xlsx`
- then `python -m sketch2sim.optim.case_sheet roundtrip --answers <case folder>\answers.json --reactions <case folder>\reactions.json`, which ends with exit 0 and lists the places above as `number_type`.
- For cs4_separation, the same two lines without `--reactions`, with `case_cs4_separation.xlsx`.

## Log

- 18:50 UTC: started; branch cut from `origin/sprint/dec7` at `da2e6bb6`; run folder made as a plain export of `69fe5de`.
- 19:19 UTC: early look written (`new` and `from-json`, both exit 0; `check` and `compare` on the filled workbook, exit 0) and its two paths sent to the advising session.
- 19:22 UTC: a first reading in the run folder, not the done line. For each of the three development cases, `from-json`, `to-json` (the real loaders accept the output) and `roundtrip` end with exit 0. The converted files differ from the hand files only in the lines of the whole-valued floats that the judge counted (8, 2 and 2).
- 19:28 UTC: `tests/optim/test_case_sheet.py`, 29 passed (run folder, no marker). My first pytest run of 19:27 wrote its temporary files under the user's temp folder (made-up values only). Every later run uses `--basetemp` inside the run folder.
- 19:30 UTC: first push, a7593853 (the package, the early look's code, 29 tests, this note).
- 19:31 to 19:50 UTC: the three readers' review.
- 19:51 UTC: amendment 126 read.
- 19:52 UTC: Haochen's words on the layout. I sent the advising session a message.
- About 19:55 to 20:07 UTC: the fix pass.
  - Run-folder results: ruff clean; `self-check` exit 0; both test files, 95 passed (no marker stood).
  - The done line ran into `_out\done2`.
  - Commit cd30bc79, pushed with this note's commit.
- 20:10 UTC: note commit 9be2cc9e pushed (the BUILD REQUEST; Requests, items 2 and 3 put to the advising session).
- 20:36 UTC: the advising session's rulings on Requests, items 2 and 3, by message.
- 20:37 to 20:40 UTC: I read the loaders and the basis stage on `sprint/int-gen-1`. About 20:40: a message to the advising session that the condition does not hold at the basis stage.
- 20:41 UTC: amendment 127 read; no marker stood.
- 20:42 to 20:52 UTC: the rule of each refusal (item 22), the rule added to nine existing tests, and ten new stand-in tests:
  - seven pin a refusal with its place and its rule;
  - one shows the two loaders on made-up files;
  - one shows that the order of a mapping of names is kept;
  - one checks the rule texts.
  The message of b63e4c92 counts them as "ten and one"; the count here is the right one. A probe of the loaders, printing booleans only, wrote its made-up files into `_out\probe128`.
- 20:46 UTC: amendment 128 read; its 128.8 binds, and the brief's A.9 changed with it.
- 20:48 and 20:52 UTC, in the run folder: `self-check` exit 0, ruff clean, 104 and then 105 passed. No marker stood.
- 20:49 UTC: the done line from b63e4c92's package into `_out\done3`: unchanged.
- 20:53 UTC: no request to W-S1 in the other branches' notes.
- 20:56 UTC: commit b63e4c92 and this note's commit (8066e940), pushed. Message to the advising session.
- 21:04 UTC: the advising session's ruling on my finding, by message (Decisions received).
- 21:05 to 21:09 UTC: I read build 29cd860 for item 6's statement.
- About 21:10 UTC: message to the advising session: the statement, (c) held, and Requests, item 4.
- 21:08 to 21:11 UTC: (b) built: exit 6, the `key_order` lines and the counts.
  - Four stand-in tests replace the old order test: identical files; key order alone in `roundtrip` and `compare`; `from-json`; another difference and a refusal winning over key order.
  - Run-folder results at 21:11 UTC: `self-check` exit 0, ruff clean, 108 passed. No marker stood.
- 21:11 UTC: the done line from a5b7886d's package into `_out\done4`: unchanged. Amendment 129 read; no marker.
- 21:14 UTC: commit a5b7886d and this note's commit, pushed.
