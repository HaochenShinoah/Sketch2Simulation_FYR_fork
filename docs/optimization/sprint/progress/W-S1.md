FOR THE ADVISING SESSION: restarted on machine A's new account at 15:44 UTC, I build nothing and wait for the tag, and the BUILD REQUEST (f045734b of `sprint/w-s1-case-sheet-r2`) is still right: checked against my head and against the builds c2b8d98 and 07189bca, where the names my package takes from the fork are unchanged and the version 3 files of cs4 and cs4_separation give the done line's same exit codes and places (Log, Sat 5 Dec). I ask nothing. 15:50 UTC, Sat 5 Dec.

BUILD REQUEST: head f045734b of `sprint/w-s1-case-sheet-r2` (the note's commit after it changes this note only). Files: `sketch2sim/optim/case_sheet/` (`__init__.py`, `__main__.py`, `catalogue.py`, `commands.py`, `compare.py`, `convert.py`, `examples.py`, `reader.py`, `selfcheck.py`, `tables.py`, `writer.py`), `tests/optim/test_case_sheet.py`, `tests/optim/test_case_sheet_edges.py`. QUICK FILES: `tests/optim/test_case_sheet.py`, `tests/optim/test_case_sheet_edges.py`. It waits for the tag (A.18: the head enters no build of `sprint/int-gen-1` before it). No HYSYS, no live call, no settings import. Since the re-cut of 22:03 UTC (section 2, item 6) the head is on `sprint/w-s1-case-sheet-r2`; `sprint/w-s1-case-sheet` stays at ccd3578f and takes no more commits. Checked again on Sat 5 Dec at 15:46 to 15:49 UTC: still right for the head and for the builds c2b8d98 (named, amendment 178) and 07189bca (cut at about 15:29, not yet named) (Log).

# W-S1: the case workbook (progress note)

Branch folder: `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\nifty-mcnulty-5a7584`. Since 22:03 UTC its branch is `sprint/w-s1-case-sheet-r2`, re-cut from the merged `origin/sprint/dec7` at `cb231c6f` (amendment 130). Before that it was `sprint/w-s1-case-sheet`, cut from `origin/sprint/dec7` at `da2e6bb6`, last head ccd3578f.
Run folder: none since 22:05 UTC. `C:\work\w_s1_run` (a plain export of build `69fe5de`) is deleted, and the code runs in the branch folder. Preview folder: `C:\work\case_workbook_preview`.
Brief: `briefs/CASE_WORKBOOK_2026-12-04.md`. Start prompt: `startup/11_PROMPT_case_workbook.md`.

## RESUME

- Done:
  - The package `sketch2sim/optim/case_sheet/`: the catalogue, the strict reader, the writer, the conversion both ways, the comparison, the six commands (`new`, `check`, `to-json`, `from-json`, `roundtrip`, `compare`), `self-check`, and the made-up examples.
  - Two test files: `tests/optim/test_case_sheet.py` (29 tests) and `tests/optim/test_case_sheet_edges.py` (82 tests).
  - The early look, sent at 19:19 UTC. Haochen approved the layout at 19:52 UTC, so it stands unchanged.
  - One review by three reader agents, fixed once in cd30bc79 (section "The review").
  - The done line from cd30bc79 (Log, about 20:04 UTC), and again from b63e4c92's package (Log, 20:49 UTC).
  - 128.8, item 3, in b63e4c92: each refusal names its rule (Decisions taken, item 22). The stand-in test of the two loaders for 128.8, items 2 and 3 is in the same push.
  - The ruling of 21:04, item 3 (b), in a5b7886d: key order alone ends with exit 6 (Decisions taken, item 23). The done line from a5b7886d is unchanged (Log, 21:11 UTC).
  - The ruling of 21:11 in 325ac52b: a reactions file without `limits` ends with exit 7, `from-json` writes the twin at 6 and at 7, and a DEFAULT entry without its `value` key stays a refusal (Decisions taken, items 8 and 23). The done line from 325ac52b's package is unchanged (Log, 21:23 UTC).
  - The re-cut of amendment 130 at 22:03 UTC (Fri 4 Dec): `sprint/w-s1-case-sheet-r2` at f045734b. In the branch folder at 22:04: 111 passed, `self-check` exit 0, `ruff check` clean. The done line at 22:05 is unchanged. The run folder was deleted at 22:05.
  - Sat 5 Dec, 15:44 to 15:50 UTC: the restart on machine A's new account. Amendments 132 to 178 read (Decisions received): none rules on the package. The BUILD REQUEST was checked against the head and against the builds c2b8d98 and 07189bca, and it is still right (Log).
- Next:
  - Nothing is owed before the tag beyond keeping the BUILD REQUEST current. Build nothing new and change no code without an order (the advising session's start message of Sat 5 Dec).
  - Wait for Haochen, who may write in this session's chat, or for a message of the advising session. The advising session says when the amendment that reports the tag is pushed.
  - Watch each new amendment for a ruling on W-S1.
  - After the tag: the head joins the next build with its QUICK FILES named (section 2, item 7), and R-S1 takes request 1.
- A successor must know:
  - The advising session is a new session since Sat 5 Dec, about 13:45 UTC (amendment 178). Its id comes in its start message to the W-S1 session. The id in `startup/11_PROMPT_case_workbook.md` is retired: never message it.
  - Nobody pauses for the account's usage (Haochen's word, in the advising session's start message of Sat 5 Dec). Keep the reading light all the same.
  - If Haochen asks in the chat how he runs the tool himself, give him the exact command lines as numbered steps, with placeholders for his paths (the custodian's lines under "The done line" are the model). No file, no name and no content of a test comes to this session (rule 15). If his words would bring one, stop, tell him that rule 15 keeps the session blind and that he runs the tool himself, and tell the advising session. If his words change a rule, the plan or another owner's file, tell the advising session in one or two sentences before acting.
  - Since the re-cut the code runs in the branch folder: `Push-Location <branch folder>; $env:PYTHONPATH = '<branch folder>'; C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe -m sketch2sim.optim.case_sheet self-check; Pop-Location`.
  - Run pytest only when no marker `logs\notes_A\HYSYS_IN_USE_*.md` stands, with `-p no:cacheprovider`, naming only the two test files. Its `--basetemp` was `C:\work\w_s1_run\_pytest` until 22:05. It is now `<branch folder>\.w_s1_pytest` (Requests, item 5). That folder is never added, and it is deleted after each run, so the branch folder's git status reads empty at every push.
  - The checks are `self-check`, `ruff check` (now in the branch folder) and pytest. `ruff format` is not one of them: at its defaults it would rewrap most files of the package.
  - The done line's script ran from the session's scratchpad, with the root folder as a parameter since the re-cut. It holds nothing more than the commands that the Log names. Its outputs go in `C:\work\w_s1_out` (for example `-Out C:\work\w_s1_out\done7`), outside the repository, and that folder is deleted after each run (Requests, item 5).
- The run folder is gone: deleted at 22:05 UTC with its subfolders (the outputs of runs, pytest's temporary files, and the readers' scripts on made-up data).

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
   - RULED A THIRD TIME at 21:11 (item 4 below): `from-json` writes the twin when key order alone differs, and ends with 6. Built in 325ac52b.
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
   - RULED AGAIN at 21:11, built in 325ac52b. (c) covers the limits absence alone:
     - a reactions file without `limits`, against the twin's empty list, is listed as `absent_key` at `limits` and ends with exit 7, also with key order, and `from-json` writes its twin;
     - a DEFAULT entry without its `value` key stays a refusal (exit 3, `RULE_DEFAULT_VALUE`), and gets no twin;
     - the constant `RULE_LIMITS` is gone: the line `absent_key` carries the rule of its code.
4. To the advising session (sent at about 21:10): `from-json` and key order alone.
   - Today `from-json` writes no workbook when only the order of an object's keys differs: exit 3, the line `not_held`, the `key_order` lines and the counts.
   - Under A.20, such a test then has no twin, and it leaves custody with exit 3, which a real refusal gives too; `roundtrip` alone tells it by its exit 6.
   - Should `from-json` write the twin in that case and end with 6? Its record would then say that the key order differs. Until you rule, `from-json` stays as built: it writes a workbook only when the workbook holds the content exactly.
   - ANSWERED at 21:11: yes. Built in 325ac52b. `from-json` writes the twin and ends with 6, and with 7 for the limits absence, after the listed lines and the line of counts. Its record counts the two kinds under `listed`.

5. To the advising session (sent at 22:08 UTC): where temporary files go now that the run folder is gone.
   - Until 22:05, pytest's `--basetemp` and the done line's outputs were in `C:\work\w_s1_run`, one of the two folders outside my worktree that the start prompt lets me touch. Since it was deleted, I touch only `C:\work\case_workbook_preview` there.
   - I propose two places. Pytest's `--basetemp` goes in a folder of the branch folder, `.w_s1_pytest`, which is never added (made-up values only). A later done line's outputs go in a new folder `C:\work\w_s1_out`, outside the repository, deleted after each run. Or name other places.
   - Not blocking: no run is due before the tag, and the bench search's marker stops pytest from about 22:40.
   - ANSWERED by the advising session's message after 22:08: yes to both.
     - Pytest's `--basetemp` goes in `.w_s1_pytest` inside the branch folder. It is never added, and it is deleted after each run, so the branch folder's git status reads empty at every push.
     - A done line's outputs go in `C:\work\w_s1_out`, outside the repository, deleted after each run.
     - No run is owed before the tag.

No request addressed to W-S1 was found in the progress notes of the other branches at 21:24 UTC, nor at 22:06 UTC (R-S1's note takes request 1 after the tag) (they name W-S1 only where they sum up amendments; P-S1 will add the package's files to its `NEW_FILES` later, which asks nothing of W-S1).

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
- The advising session's message of 21:11 UTC, its second ruling, which amendment 130 will also write into A.9 and A.20:
  - item 1: `from-json` writes the twin at 6, after the `key_order` lines and the line of counts;
  - item 2: (c) covers the limits absence alone (a reactions file without `limits` against the twin's empty list): the line `absent_key`, exit 7, and `from-json` writes the twin; key order with it also gives 7. I say in this note how I searched for other readers of `limits`;
  - item 3: a DEFAULT entry without a `value` key stays a refusal (exit 3, its rule named) with no twin, pinned by a stand-in test;
  - item 4: the workbook's stated limit for the DEFAULT entry, in my own words;
  - item 5: the precedence: any other difference gives its refusal (3), else the limits absence gives 7, else key order alone gives 6, else 0;
  - item 6: the words for 7;
  - item 7: the tests of 21:04, item 5, with three changes: the DEFAULT absence alone gives 3, the limits absence alone gives 7, and `from-json` writes the twin at 6 and at 7 and none at 3.
- Amendment 130 (`cb231c6f`, read at 22:02 UTC):
  - 130.1: the NG3 merge is made (merge commit a91a3329, pushed at 21:58:50). `sprint/dec7` holds the code of build 69fe5de. It does not hold the case workbook, which reaches it by a second merge before the tag, on Haochen's word.
  - 130.2, item 1: W-S1 re-cuts as its brief says.
  - 130.6: the brief's A.9, A.20 and the command table's row of `roundtrip` carry the exit codes 6 and 7, as ruled at 21:04 and 21:11. The precedence is my reading, taken. The done line does not change, and the head waits for the tag (A.18).
  - 130.7, item 2: the bench search starts at about 22:40 UTC, and its marker stands for about 2.5 hours.
- The advising session's message of about 22:02 UTC:
  - the merge is pushed: re-cut at a step boundary, delete the run folder, and run in the branch folder;
  - read A.9, A.20 and the table's row against 325ac52b, and say in one line if a word does not match;
  - run pytest now, before the marker.
- The advising session's answers to my message of 22:08 (read at about 22:32 UTC). Nothing is to be built:
  - A.9 (iii): my code stands, and the brief was wrong in one word. Its text now says that `from-json` and `roundtrip` refuse a DEFAULT entry with no `value` key (exit 3, a `shape` line), and that `compare`, which converts no file, lists it as a difference (exit 4). A list of limits written as null splits the same way. The precedence sentence is unchanged. The corrected brief comes with amendment 132.
  - The temporary places: yes to both (Requests, item 5).
  - The marker: A-S1's search on machine A is expected to start between 22:50 and 23:10 UTC (the section's first full run, then the bench search behind it, until about 03:00 UTC). From the marker on, no pytest runs on machine A; the self-check may still run.
  - Next: nothing before the tag, beyond keeping the BUILD REQUEST current.
- Amendment 131 (`38ad77fc`, read at 22:33 UTC): nothing for W-S1. 131.3, item 5: from the first marker on, no pytest runs on machine A, and a push carries the block "Pushed without a test run on machine A".
- The advising session's start message of Sat 5 Dec, about 15:41 UTC (the new advising session; Haochen asked for the restart at about 15:41). It changes five points of the start prompt:
  - (a) the folder and `sprint/w-s1-case-sheet-r2` stand: no branch is made and nothing is switched, and `sprint/w-s1-case-sheet` takes no commit;
  - (b) `C:\work\w_s1_run` does not stand, the code runs in the branch folder, and `C:\work\case_workbook_preview` stands;
  - (c) the advising session has a new id, and the id in the prompt is retired;
  - (d) the prompt's marker of "now and until about 22:00 UTC" was Friday's. I look for a marker `logs\notes_A\HYSYS_IN_USE_*.md` before any test run. Machine A's full suite runs in `C:\work\wt_int_gen` until about 16:20 UTC on Sat 5 Dec: touch nothing there;
  - (e) nobody pauses for the account's usage (Haochen's word).
  - What I owe: check the BUILD REQUEST against the head, write the state line, then commit and push the note. Then I wait for Haochen in the chat or for a message. I build nothing new and change no code without an order. No tag exists yet: Haochen decides the profile of the runs of record tonight, then the second merge into `sprint/dec7` and the tag follow on his word.
- Amendment 132 (`sprint/dec7`, written at 22:42 UTC Fri; its W-S1 lines read at 15:46 UTC Sat): 132.6, item 1: A.9 (iii) is corrected as the advising session's answer of 22:08 said, and my code at f045734b stands. 132.6, item 2: the re-cut and the two temporary places are recorded as I proposed them.
- Amendments 133 to 178 (`sprint/dec7` at 6438edbd; read at 15:45 to 15:47 UTC Sat 5 Dec, by their headings and by the lines that name W-S1, `case_sheet`, the case workbook or its brief; 177 and 178 whole). None rules on the package, its tests, its brief or its BUILD REQUEST. The lines that name W-S1 are machine A's holds, all past:
  - 134.3, item 3, and 136.1, item 3: no new pytest on machine A during the section's rehearsal search of Friday night. 139.3, item 1: that hold ended at 00:37 UTC on Saturday. A test window stays open until the next search is announced by message, with at least ten minutes' notice.
  - 143.1, item 1: machine A's sessions might stop on the account's usage. That has passed: machine A changed its account (177.3, item 1).
  - 178.7, item 1: A-S2, K-S1, K-S2 and W-S1 had no order and no session. This restart follows.
  - From 177 and 178, for the record only: c2b8d98 is the named build, read by machine A's full suite (178.1). A search resumes only on the build that started it (177.2, item 5). A merge, a tag, a row of `FREEZE.md`, the values of the stop time's amendment and the cap of `RULES.md`, section 9, each stay Haochen's own word (177.1, item 10; 178.7, item 3).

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
8. `from-json` makes the workbook and reads it back in memory first. Since 325ac52b (the ruling of 21:11) it writes it when it holds both files' content:
   - exactly (exit 0);
   - with the keys of an object in another order (6), or a reactions file's missing `limits` as an empty list (7). It then prints the `key_order` and `absent_key` lines and the line of counts.
   Else it writes nothing: the line `not_held`, then each difference (exit 3). With `--record FILE` it also writes a record `sheet_conversion.json` (the custodian's task 7 asks for one in each case folder), which counts the two kinds under `listed`.
9. No command writes over an existing file (code `exists`), and none leaves a file or a folder of its own behind when it stops part way.
10. A problem line is one JSON object: `code`, then `sheet` and `cell`, or `file` and `where`, or both.
    - A key path names a key of the formats by its name, and a key that names a component, a species or a constant by its position.
    - Exit codes: 0 done, 2 usage, 3 refused (also a fault of a path), 4 the contents differ, 5 internal, 6 key order alone, 7 the limits absence (item 23).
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
    - By its code: `not_in_list`, `duplicate`, `empty_text`, `blank_text`, `spaces`, `text`, `key_order`, `absent_key`, `not_held` (`tables.RULES`). Since 325ac52b the rule of `not_held` reads "a workbook is written only when it holds every value of the files".
    - Where a general code (`shape`, `empty`, `orphan`) stands for one rule, the line names that rule:
      - a reactions file's version;
      - a DEFAULT entry's value;
      - a question's id and its answer;
      - a column's row under `values`;
      - a fitted range's note.
      These are the constants `RULE_*` of `tables.py`.
    - Each rule is a fixed text, never a value. Lines of other codes are unchanged.
23. The exit codes of the rulings of 21:04 and 21:11. They are free codes: not 0, and not a refusal's (2, 3, 4, 5, and 130 for an interrupt).
    - 6, (b), built in a5b7886d: key order alone. Words in the docstrings: "equal in every value; the order of keys in an object differs from the file compared, so the basis agent's prompt would show the same content in another order".
    - 7, (c), built in 325ac52b: a reactions file without `limits` against an empty list, alone or with key order. Words in the docstrings: "equal in every value that code reads; the reactions file's empty list of limits is written in the other form, which the basis agent's prompt shows".
    - The lines of `roundtrip` and `compare`:
      - the kinds listed apart (`number_type`, `key_order`, `absent_key`), then the differences;
      - then, when a `key_order` or an `absent_key` is listed, one line `{"code": "counts", "key_order": N, "absent_key": M}`. The two counts are numbers, never a value of the sheet.
      - `from-json` prints the `key_order` and `absent_key` lines and the line of counts when it ends with 6 or 7.
    - The precedence of item 5, as I read it together with 21:04, item 3 (d) ("keep every other refusal and its code as built"). Amendment 130.6, item 5 takes it, and the brief's A.9 carries it:
      - a refusal ends with 3 in every command, and nothing is compared (`compare` converts no file, so it refuses only a file or a workbook that it cannot read);
      - any other difference ends with 4 in `roundtrip` and `compare`, as built, and with 3 in `from-json` (the line `not_held`, nothing written);
      - else the limits absence gives 7; else key order alone gives 6; else 0. A number whose type changed is no difference.
    - A null list of limits (`"limits": null`) stays a refusal (`shape`). Both readers read null as empty too (`or ()`, `or []`), but the ruling gives 7 to the missing key only. A stand-in test pins this.
    - `compare` converts no file, so a file whose DEFAULT entry leaves `value` out is not refused there. Against any workbook it is a difference (`extra` at that `value`, exit 4). A stand-in test pins this too.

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
- The limits: `reaction_step.read_reactions` (`data.get("limits") or ()`) and `run_search.py` line 2000 (`data.get("limits") or []`) read a missing `limits` and `[]` alike. I found no other reader of `limits` outside this package (the next section says how I searched).
- So (c) is not "equal for code" for the DEFAULT absence, and I have not built it (item 6: the advising session rules again).
- RULED at 21:11: (c) covers the limits absence alone, built in 325ac52b. The DEFAULT absence stays a refusal (Decisions taken, item 23).

## How I searched for other readers of `limits` (the ruling of 21:11, item 2)

I ran three searches with `git grep` from the branch folder, first at about 21:05 to 21:09 UTC and again at 21:25 UTC, on `origin/sprint/int-gen-1` at build `29cd860c`. A reader can repeat them by giving `29cd860c` in place of the branch. The folders: every Python file of the build (`sketch2sim/`, `tools/`, `docs/`), without this package and without `tests/`.

1. The key as a string: `git grep -n -E "[\"']limits[\"']" 29cd860c -- "*.py" ":!sketch2sim/optim/case_sheet/*" ":!tests/*"`.
   - Readers of the key: `sketch2sim/optim/reaction_step.py` line 382 (`read_reactions`: `data.get("limits") or ()`) and `sketch2sim/optim/run_search.py` line 2000 (`read_sheet_limits`: `data.get("limits") or []`). Both read a missing key and `[]` alike.
   - The probes `tools/hysys_probes/hysys_r_s1_probe23*` to `probe31` write what `read_reactions` returns into their records. They read no key of the file.
   - Not this file: `tools/paper/paper_tables.py` reads the format `s2s-test-limits-1`, and `docs/optimization/archive_v0.7_proposal/generate_architecture.py` writes the text of a figure.
2. The bare name: `git grep -n -w "limits" 29cd860c -- "*.py" ":!sketch2sim/optim/case_sheet/*" ":!tests/*"`, leaving out the hits of search 1 (365 lines outside `docs/`). Each hit is one of these:
   - another thing of that name: the engine's `stop_limits`, the settings columns' `limits`, the case runner's time limits, prose;
   - the tuple that `read_reactions` returns: the spec loop's `plan.limits` (`spec_loop/stage.py` line 1806), the probes, `reaction_step`'s own `_target`;
   - `run_search`'s own list after line 2000.
3. The whole file: `git grep -n -E "reactions\.json|REACTIONS_FILE|reactions_path" 29cd860c -- "*.py" ":!sketch2sim/optim/case_sheet/*" ":!tests/*"`.
   - The basis agent's `load_sheet` (`sketch2sim/optim/agents/basis_agent.py` line 606) reads only `format` and `reactions`, and its prompt writes the whole file (line 1133). This is where the absence shows, and why it ends with 7 and not 0.
   - The case runner's prompt audit (`tools/sprint/run_case.py`, `sheet_texts` at line 1668, called at line 1820 with the files of line 3456) walks every key of the file for provenance texts. A missing key and an empty list give it nothing alike.
   - The spec loop (`spec_loop/__main__.py` line 1239) hashes the file and hands its path on to `read_reactions` (`spec_loop/stage.py` line 1806).
   - The file's SHA-256 is recorded by the basis agent (line 619), by `run_search` (line 2120) and by the spec loop. A twin's bytes differ from the hand file's in any case, so the hash tells no absence apart.
   - The probes `tools/hysys_probes/hysys_b_s1_probe34.py` and `probe35.py` and `hysys_r_s1_probe31_long_order.py` pass the file on, call `read_reactions`, or copy it.

No other reader of the key was found.

## The workbook's stated limit for a DEFAULT entry (the ruling of 21:11, item 4)

The workbook writes a DEFAULT entry's value as `null`: the value cell stays empty, and an empty value cell reads back as `null`. A file whose DEFAULT entry leaves the key `value` out has no twin. `from-json` refuses it (exit 3) and names the rule, because some code of the chain reads a missing key otherwise than `null` (the statement above). A new case loses nothing by this: the `null` form is the one that every reader takes, so a person who fills the workbook gives the chain the form it reads. The package's docstring says the same under "Known limits".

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

From b63e4c92's package (20:49 UTC, into `C:\work\w_s1_run\_out\done3`), from a5b7886d's package (21:11 UTC, into `_out\done4`), and from 325ac52b's package (21:23 UTC, into `_out\done5`): the same exit codes, the same counts and the same places. No `key_order` or `absent_key` line, and no line of counts. After the re-cut, the done line ran in the branch folder at f045734b, on the merged tree's own development cases (22:05 UTC, into `_out\done6` of the run folder, deleted right after): unchanged again.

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
- 21:13 UTC: commit a5b7886d and this note's commit, pushed.
- 21:11 UTC (read after the push of 21:13): the advising session's second ruling, by message (Decisions received).
- About 21:14 to 21:22 UTC: the ruling built:
  - `absent_key` and exit 7;
  - `from-json` writes the twin at 6 and at 7, with the counts in its record;
  - the DEFAULT refusal kept;
  - the docstrings, and the rule of `not_held`.
  - The tests: two rewritten (the twin at 6 with its record; the limits absence alone at 7). Three are new: key order with the limits absence; a null list of limits refused; another difference and a refusal winning over the absence. Three are widened: the DEFAULT refusal (alone and with shuffled keys, no twin, `compare` 4), the record test, the rules test.
- 21:22 UTC, in the run folder: `self-check` exit 0, `ruff check` clean, 111 passed. No marker stood.
- 21:23 UTC: the done line from 325ac52b's package into `_out\done5`: unchanged.
- 21:24 UTC: no amendment after 129; no request to W-S1 in the other branches' notes. Commit 325ac52b.
- 21:25 to 21:27 UTC: the three searches for readers of `limits` run again on 29cd860c, for this note.
- 21:28 UTC: this note's commit, pushed with 325ac52b. Message to the advising session.
- 22:02 UTC: the advising session's message: the NG3 merge is pushed. Fetched; amendment 130 read (`sprint/dec7` at cb231c6f). No marker stood.
- 22:03 UTC: the re-cut. `git switch -c sprint/w-s1-case-sheet-r2 --no-track origin/sprint/dec7`, then `git checkout sprint/w-s1-case-sheet --` the package, the two test files and this note. The 14 files were checked byte-equal to ccd3578f. One commit, f045734b, pushed to `sprint/w-s1-case-sheet-r2`.
- 22:04 UTC, in the branch folder, no marker: 111 passed (`--basetemp` still in the run folder), `self-check` exit 0, `ruff check` clean. The import-order finding that ruff gave in the branch folder before the merge is gone.
- 22:05 UTC: the done line from the branch folder's code and development cases, into the run folder's `_out\done6`: unchanged. Then `C:\work\w_s1_run` was deleted with everything in it; the branch folder has no untracked file.
- 22:06 UTC: the brief's A.9, A.20 and the table's row of `roundtrip` (at cb231c6f) read against 325ac52b. One word of A.9 (iii) differs ("it stays a difference": `from-json` and `roundtrip` refuse that file with exit 3, and only `compare` gives 4). The rest matches. No new request to W-S1 in the other notes.
- 22:08 UTC: this note's commit (7a86bb67), pushed. Message to the advising session.
- Between 22:08 and 22:32 UTC: the advising session's answers (Decisions received). Nothing is to be built.
- 22:33 UTC: fetched; amendment 131 read, nothing for W-S1. No marker stood.
- 22:34 UTC: this note's commit (9deafa11), pushed. It changes the note only, so the BUILD REQUEST stays f045734b. No message, because the BUILD REQUEST did not change.
- Sat 5 Dec, 15:44 UTC: restarted on machine A's new account by the advising session's start message (Haochen's word of about 15:41). The branch folder is on `sprint/w-s1-case-sheet-r2` at 0a9a5ceb, with an empty status. No marker stood. `C:\work\w_s1_run` does not stand, and `C:\work\case_workbook_preview` stands. Fetched: `sprint/dec7` at 6438edbd (amendment 178), `sprint/int-gen-1` at 07189bca.
- 15:45 to 15:47 UTC: amendments 132 to 178 read as the start message asks (Decisions received). No request to W-S1 in the notes of C-R (at 8b6656d0), P-S1 (at 8bc14caa) and the custodian of the cs4 sheet (at f74c6b5f). The shared notes folder holds nothing for W-S1.
- 15:46 to 15:49 UTC: the BUILD REQUEST checked.
  - `git diff f045734b 0a9a5ceb` changes this note only. The package's 11 files and the two test files are the ones the line names.
  - Of the fork's code, the package and its tests take names only from `design_basis.py`, `spec_loop/answers.py` and `reaction_step.py`. From cb231c6f (the re-cut's base) to c2b8d98 and to 07189bca, the first two are unchanged. `reaction_step.py` changed (975 lines). Its `read_reactions`, `ReactionStepError`, `FORMAT` and `Limit` are unchanged by syntax tree. These are the names my files take, and everything that `read_reactions` reaches in its module.
  - `tests/conftest.py` gains one `delenv` of `S2S_LOOP_CALL_LIMIT`, which my files do not read.
  - The tests use made-up examples only, and no file of a development case.
  - The development cases cs4 and cs4_separation changed only in three lines at the head of their `answers.json`: version 3, status `confirmed`, and the sheet's hash. Their blobs, a4baa3f1 and 4475d22d, are the same at c2b8d98 and at 07189bca. `reactions.json` and oracle3 are unchanged. `confirmed` is in the closed list `STATUSES`, which is unchanged, and the examples already use it.
  - The no-cs4 audit (`tools/paper/audit_no_cs4.py` at 07189bca) walks from the chain's entry points. Neither its code nor `STRUCTURE.md` names `case_sheet`, so it does not reach the package. No token of its list `no_cs4_tokens.txt` occurs in my 13 files (a search that ignores case).
- 15:47 UTC, in the branch folder, no marker: the done line's commands on the version 3 files, taken with `git show` from 07189bca into `C:\work\w_s1_out\v3`. `roundtrip` exits 0 for cs4 and for cs4_separation, with the `number_type` places that this note lists: 7 and 1 for cs4, 2 for cs4_separation. `from-json` with `--record`, then `check`, exit 0 for both. `C:\work\w_s1_out` was deleted right after, and the branch folder's status was empty. No pytest ran: the code has not changed since f045734b (111 passed in this folder at 22:04 UTC Fri), and the branch folder still holds the fork's code of cb231c6f.
- 15:51 UTC: this note's commit, pushed. It changes the note only, so the BUILD REQUEST stays f045734b. No message: the BUILD REQUEST did not change, and this session's report reaches the advising session when its turn ends.
