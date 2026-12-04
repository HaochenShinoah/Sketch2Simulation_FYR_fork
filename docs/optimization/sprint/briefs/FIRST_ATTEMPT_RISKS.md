# First-attempt risks of a test (56.1, item 8): the full texts

This page holds, in full, what the advising session's check of the risks of a test's first attempt found.
It was made on Fri 4 Dec 2026: six agents held the thirteen known points against the code, three finders
looked for new points (the test kind's own path; operations and environment; generality for an unseen
flowsheet), and a refuter tried to refute each finder's findings. Everything was read against the code at
commit 6da4cf3. No file of a test was read, and FREEZE.md was not opened. The texts below are the agents'
own: only characters outside ASCII were replaced, paths of scratch scripts were masked, a list is
shown one item per line, and one folder name that an agent used as an example was replaced by a neutral word. Amendment 70 gives the condensed list by owner.

## The thirteen known points

### Point 1: heading count per label above 'Development cases'

Still true:
```text
yes
```

Code now:
```text
tools/sprint/run_case.py at 6da4cf3. Line 447: DEV_TABLE_HEADING = re.compile(r"^##\s+Development cases\b", re.MULTILINE). Lines 949-954 (freeze_sections): region = text[: match.start()] (first match only); parts = re.split(r"^(##\s[^\n]*)$", region, flags=re.MULTILINE); return region, {parts[i].strip(): parts[i + 1] ...}. Lines 977-981: word = re.compile(rf"(?<![A-Za-z0-9]){re.escape(args.case)}(?![A-Za-z0-9])", re.IGNORECASE); mine = [heading for heading in sections if word.search(heading)]; if len(mine) != 1: ... "{len(mine)} sections above 'Development cases' name the case in their heading: FAILED". Line 982: own = sections[mine[0]].lower() if len(mine) == 1 else "". So the earlier line numbers 929 and 953-958 are now 947-954 and 977-982.
```

Fails when:
```text
(a) Two or more distinct '## ' headings above the first '## Development cases' line contain the label as a word. Any character outside [A-Za-z0-9] counts as a boundary, so a custody heading naming 'test2_extra...', 'es22.png' or 'es22/test2' counts. One such heading naming both labels counts for both. (b) No heading names it, e.g. 'ES-22', 'es 22' or 'Test 2'; the check ignores case, so 'ES22' does count. (c) A line inside the test's section that starts with '##' plus whitespace ('## ', a tab, or a bare '##', whose \s takes the newline so the next line becomes the heading) ends that section. Hashes below it then belong to the new section. '### ' subheadings do NOT split (the third '#' is not \s). A '## ' line inside a fenced code block also splits. (d) Two headings with identical text collapse into one dict key (line 954). The count is then 1, but `own` is the body of the LATER one, so hashes in the first are 'NOT FOUND'. (e) A heading such as '## Development cases ...' placed earlier on the page cuts the region at that point (\b, first match). If there is no such line, or the page at the tag cannot be read (git show fails, lines 937-940), line 974 gives 'cannot be read or has no heading', FAILED.
```

Chain does:
```text
check_arguments passes. main makes the run folder (line 2819) and writes run_case_command.json (line 2825). run_checks (line 2776) writes freeze_check.txt with the FAILED line and 'result: FAILED' (line 1013). The answer check still runs its children 'checks' (settings check of the workbook), 'loader_ask' and 'loader'; tests/optim/test_run_case.py lines 2017-2019 assert this order. chain.stop('checks', ..., 'check_failed', ...) at line 2807 writes the stop records. Exit code 3 (line 2835; docstring line 276: 'a check failed ... no stage started'). The 'audit' child still runs in finally (line 2852), and level.json and the use file are written. No HYSYS stage has started (HYSYS_STAGES, line 322, never reached) and no model call is made. The run folder is used up: a rerun into it is refused with exit 2 (lines 1930-1931, 'the run folder exists and is not empty'). Whether this exit 3 counts as one of the three attempts is a FREEZE.md rule that this checker cannot read; the advising session should settle it. Both tests fail the same way if one shared heading names both labels.
```

Who can test:
```text
- advising session
- custodian
- C-R
```

Test or action:
```text
Advising session, on the candidate commit before the tag and again on 'test-freeze' after it, on the machine that runs the tests. The script (a scratch script of the check, not committed) is standard library only and uses the regexes of lines 447 and 953-954 and 977-978 unchanged. It prints counts only, never a heading or a hash, and I did NOT run it (I may not open FREEZE.md). Run: C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe -I -X utf8 <that path> count <REV>. Pass when: 'heading Development cases found: yes'; for es22 and for test2, 'sections naming it 1' AND 'headings naming it, repeats counted 1' (this catches (d)); and '64-hex strings in its section' at least 2. A count below 2 also shows case (c), a '## ' line that cut the section. C-R adds stand-in tests to tests/optim/test_run_case.py with helpers.write_freeze_md (tests/optim/c_r_helpers.py line 369): (i) sections = helpers.freeze_sections_of(case) plus a section 'Custody rows madeup' gives EXIT['checks'] and '2 sections above'; (ii) a heading 'madeup_inputs custody' also gives a count of 2; (iii) a hand-written page with '## Notes' between the image row and the workbook row of 'Test case madeup' gives 'workbook ... NOT FOUND in the section of the case'; (iv) the same split written as '### Notes' passes. Run them on machine C with pytest -k freeze (stand-ins, no HYSYS). Existing coverage is only 'madeup2 is not madeup' (lines 2033-2036).
```

Cost if missed:
```text
stops the attempt before HYSYS
```

Note:
```text
Code side of the literal line: --case must be exactly es22 or test2. It must match the heading word with case ignored (line 977), but it must also equal the answer sheet's and the source sheet's 'case' field EXACTLY, case-sensitive, or answer_check fails, again with exit 3 (line 1082: 'the case labels of --case, the answer sheet and the source sheet differ'). It must also match CASE_LABEL (line 600) or the run is refused with exit 2. The tests of line 2014 and line 2026 show a test-kind run is checked against the page at the tag (or the checkout's page when no tag exists, lines 941-942), so the count must be right on the page the tag points to.
```

### Point 2: drawing and workbook hashes in the label's own section

Still true:
```text
yes
```

Code now:
```text
tools/sprint/run_case.py at 6da4cf3, lines 983-988: for name, digest in hashes.items(): if name in ("image", "workbook"): found, place = digest in own, "in the section of the case" / else: found, place = digest in region.lower(), "above 'Development cases'"; ok &= found. `own` is the lowercased body of the one heading naming the case (line 982), and that body runs from the heading to the next line matching ^##\s (line 953). Names come from input_files, lines 915-924: 'image' = --image, 'workbook' = --workbook. Docstring lines 191-194 say the same. The earlier lines 958-961 are now 983-986.
```

Fails when:
```text
The SHA-256 of the drawing (--image) or of the workbook (--workbook) is not in that section's text as one unbroken 64-character string. Ways this happens: it is only in another section (another test's, a custody section, the preamble before the first heading), a '## ' line between the heading and the row cuts it off, or it is written wrapped, spaced or truncated. Upper case is fine, since both sides are lowercased. The file named on the literal line is not byte-identical to the file that was hashed (re-saved workbook, re-exported PNG, a different copy path). Point 1 failed (count not 1): `own` is empty and both are NOT FOUND. The hash is read from the page at the tag (lines 937-940), so a row entered after the tag does not count once the tag exists on the running machine.
```

Chain does:
```text
freeze_check.txt gets 'image: sha256 <hex>: NOT FOUND in the section of the case' (or workbook), then 'result: FAILED'. Then, as in point 1, the children checks, loader_ask, loader and audit run, chain.stop writes 'check_failed', and the exit code is 3 (lines 2805-2807, 2835). No HYSYS stage has started and no model is called. The run folder is used up (a rerun into it gets exit 2, lines 1930-1931). Note that freeze_check.txt in the run folder then holds the test file's SHA-256 next to its name (line 988); no value of the test.
```

Who can test:
```text
- custodian
- advising session
- C-R
```

Test or action:
```text
The custodian, on Haochen's word (no HYSYS, no model), on the machine and checkout that run the tests, uses the same script (a scratch script of the check, not committed). Copy it outside any test folder first if that folder may be cleared. Run once per test, with the paths copied character for character from that test's literal command line: C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe -I -X utf8 freeze_probe.py files <REV> <label> image=<--image path> workbook=<--workbook path> answers=<--answers path> "source sheet=<--source-sheet path>" [reactions=<--reactions path>]. REV is the candidate commit before the tag and test-freeze after it. It prints only yes/NO per file name and 'result: pass/FAILED', so the custodian reports just that and the exit code. The advising session can only check part of it without files: count mode gives '64-hex strings in its section' at least 2 for each label. C-R's stand-in (iii) of point 1 covers the mechanism; the existing test at lines 2022-2031 already covers 'image in another test's section gives NOT FOUND'.
```

Cost if missed:
```text
stops the attempt before HYSYS
```

Note:
```text
The hash only has to appear somewhere in the section body: a table row, prose or an HTML comment. A hash from the section's custody rows also counts. If the same heading text appears twice, the second body wins (line 954).
```

### Point 3: sheet hashes anywhere above 'Development cases'

Still true:
```text
partly
```

Code now:
```text
tools/sprint/run_case.py at 6da4cf3, lines 986-987: else: found, place = digest in region.lower(), "above 'Development cases'". `region` is ALL text before the first '## Development cases' line (line 951). That includes the preamble, the test's own section and every other section. Docstring lines 193-194: 'the other files' anywhere above that table'. The files concerned (input_files, lines 915-924): 'answers' (--answers), 'source sheet' (--source-sheet), and 'reactions' only if the line gives --reactions. --variables and --web-block-case are refused for --kind test, with exit 2 before any folder is made (lines 1880-1891). The page is read at the tag when the tag exists (lines 937-940), otherwise from the checkout (lines 941-942). The earlier lines 962-963 are now 986-987.
```

Fails when:
```text
TRUE part: the SHA-256 of the answer sheet, of the source sheet, and of the reactions file when given, must stand somewhere above the table as one unbroken 64-hex string. A hash only in the table 'Development cases' or below it, or only on a later commit, gives 'NOT FOUND above Development cases'. Once the tag exists, only the page at the tag counts, so each sheet must be entered before the tag. NOT TRUE part: 'under a heading that holds no label' is not required. A sheet hash in the test's own section, or in the preamble, passes. Other cases that fail: an answer sheet re-saved after its hash was entered, or a source sheet changed after its hash was entered. A changed source sheet fails twice: its own hash, and also the answer sheet's source_sheet_sha256, which is compared in answer_problems (line 1068 onward), so answer_check fails too. Both failures give exit 3. A reactions file given on the line but never entered also fails. The rule covers every sheet file, not only answer sheets.
```

Chain does:
```text
Same as points 1 and 2. freeze_check.txt gets 'answers: sha256 <hex>: NOT FOUND above 'Development cases'' (or 'source sheet'/'reactions') and 'result: FAILED'. The checks, loader_ask, loader and audit children run, the stop is 'check_failed', and the exit code is 3 (lines 2805-2807, 2835). HYSYS is not started and no model is called. The run folder is used up (lines 1930-1931).
```

Who can test:
```text
- custodian
- advising session
- C-R
- Haochen
```

Test or action:
```text
The custodian runs the same files-mode command as in point 2. The answers=, 'source sheet=' and, if on the line, reactions= items must each print 'yes'. Run it on the candidate commit, and again on test-freeze on the running machine once the tag is set and before the first attempt. The advising session (count mode) can compare '64-hex strings above it' with the number of files the page should hold for both tests: for each test its drawing, its workbook, its answers, its source sheet and its reactions if any, plus any other hashes it knows are above the table. Haochen enters every sheet row above the '## Development cases' line before he sets the tag. C-R adds stand-in tests: (v) answers' hash moved below '## Development cases' gives 'answers: ... NOT FOUND above'; (vi) the sheet hashes placed inside 'Test case madeup' pass. Test (vi) records that the 'no label in the heading' rule is not required.
```

Cost if missed:
```text
stops the attempt before HYSYS
```

Note:
```text
Code side of the literal line: --answers, --source-sheet and (if used) --reactions must name exactly the files whose hashes are on the page. The line must not carry --variables, --fork-from, --fake, --web, --web-block-case or --drawing-to-builder (exit 2, lines 1883-1891). It must carry --agents on --live-llm (line 1893). --stop-after must be absent or dry_run (lines 351, 1881). --run-folder must be new or empty (line 1930). One gap, not a failure: if the tag is missing on the running machine, the checkout's page is read (line 942). A row added after the tag would then still pass this check.
```

### Point 4: the case field must equal --case exactly, letter case included

Still true:
```text
yes
```

Code now:
```text
tools/sprint/run_case.py at 6da4cf3. Line 1081-1082: `if not (sheet.get("case") == source.get("case") == case): problems.append("the case labels of --case, the answer sheet and the source sheet differ")`. This is plain string equality: letter case, spaces and every byte count. Two earlier checks pass mixed case. Line 600 `CASE_LABEL = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,63}")` is checked at line 1860. Line 977, the heading check in freeze_check: `word = re.compile(rf"(?<![A-Za-z0-9]){re.escape(args.case)}(?![A-Za-z0-9])", re.IGNORECASE)`. B-S1's loader does not compare the case. Line 2020 runs it on the answer sheet only (`[python, "-m", LOADER_MODULE, "check", str(args.answers)]`), and sketch2sim/optim/spec_loop/answers.py:428 only asks that `case` is a non-empty string. The pair check in answers.py:619 (`check_against_source`) is not called by the chain. The only caller of answer_problems is run_checks at line 2780: `answer_problems(sheet, source, sha256_file(args.source_sheet), args.case)`.
```

Fails when:
```text
The literal line's --case differs by any byte from the `case` field of answers.json or of source.json. Examples: `--case es22` with a sheet holding "ES22" or "Es22"; "es22 " with a trailing space; or the two sheets disagreeing with each other. Such a line gets through CASE_LABEL (1860) and the heading check (977, which ignores letter case), so freeze_check.txt reads `result: pass` and answer_check.txt fails.
```

Chain does:
```text
check_arguments passes. main creates the run folder and writes run_case_command.json (2819-2825). run_checks (2776-2807) does four things. It writes freeze_check.txt with `result: pass`. It runs the workbook's check (`python -m sketch2sim.optim.settings check`, line 2018) and B-S1's loader. It writes answer_check.txt with `problem: the case labels of --case, the answer sheet and the source sheet differ` and `result: FAILED`. It then calls chain.stop("checks", ..., "check_failed", ...), which writes stop_record.json and stop_record_public.json (2807). main sets code = EXIT["checks"] = 3 (2834-2835, EXIT at 458-467). In `finally` it runs the audit and writes prompt_audit.txt, level.json and the use file (2850-2875). It prints `{"exit": 3, "run_folder": ...}`. HYSYS has not started: HYSYS_STAGES = ("fork", "d0", "loop", "accept", "search") (line 322), and stage checks starts only the settings check and the loader. No model is called either. The run folder is used up: it is now non-empty, and check_arguments refuses it again (1931, `the run folder exists and is not empty: give a new --run-folder`). Under PLAN.md line 188 (rule 10) this counts as an attempt: the only exceptions are a licence refusal, a HYSYS crash before the first solve and a machine restart. A fix to the sheet is "a new answer-sheet version", which also counts as an attempt and changes the hash rows on the page.
```

Who can test:
```text
- custodian
- Haochen
- C-R
```

Test or action:
```text
Custodian, on Haochen's word, at the checkout that will be tagged (call it <T>). The command needs no HYSYS and no model and prints yes/no only. Paste each argument exactly as it stands in the literal line on the page. If the line uses relative paths, run from the folder the line assumes. PowerShell:
& "<T>\.venv\Scripts\python.exe" -I -X utf8 -c "import sys,json; sys.path.insert(0, sys.argv[4]); import run_case as rc; a=json.load(open(sys.argv[1],encoding='utf-8')); s=json.load(open(sys.argv[2],encoding='utf-8')); p=rc.answer_problems(a,s,rc.sha256_file(sys.argv[2]),sys.argv[3]); print('case labels equal:', not any(x.startswith('the case labels') for x in p)); print('check 1 passes:', not any(x.startswith('check 1:') for x in p)); print('check 5 passes:', not any(x.startswith('check 5:') for x in p)); print('problems in all:', len(p))" "<--answers as in the line>" "<--source-sheet as in the line>" "<--case as in the line>" "<T>\tools\sprint"
Importing run_case pulls in only the standard library and sketch2sim.optim.hysys.processes/session; win32com is imported lazily (session.py:91), so the import starts nothing. Report the four lines for each test (es22 and test2). The answer must be True / True / True / 0.
What the literal line must hold (for the advising session to compare with the page): `--case` exactly equal, letter case included, to the `case` string of both sheets. Exactly one "## " heading above "## Development cases" may contain that label as a whole word (978-981). The boundary class excludes only letters and digits, so a second heading such as "es22-old" or "es22.v1" also matches and fails the freeze check (`2 sections ... name the case`).
C-R: add a stand-in test where the sheets hold "MadeUp" and the command gives `--case madeup`. Expect freeze_check pass, answer_check FAILED, exit 3, and no HYSYS child. No such test exists at 6da4cf3: tests/optim/test_run_case.py:1281 calls answer_problems with matching labels.
```

Cost if missed:
```text
stops the attempt before HYSYS
```

Note:
```text
The cost is an attempt, not HYSYS time: there is no exception for exit 3 in PLAN.md rule 10 (line 188). Fixing it needs either a new sheet version (which counts) or a new command row (Haochen).
```

### Point 5: check 1: source_sheet_sha256 equals the source sheet's SHA-256

Still true:
```text
yes
```

Code now:
```text
tools/sprint/run_case.py at 6da4cf3, lines 1083-1084: `if sheet.get("source_sheet_sha256") != source_sha256: problems.append("check 1: source_sheet_sha256 is not the SHA-256 of the source sheet")`. source_sha256 is `sha256_file(args.source_sheet)` (2780), which is `hashlib.sha256(Path(path).read_bytes()).hexdigest()` (646-651): lowercase hex of the raw bytes of the exact file that --source-sheet names, resolved at 1915. The test is exact string equality. B-S1's loader also refuses a digest that is not lowercase: answers.py:434-436, `_SHA256 = re.compile(r"[0-9a-f]{64}")` at 140, giving the problem `format (loader): format, ...`. For a test, freeze_check only asks that the source sheet's hash appears somewhere above "Development cases" (986-987: `found, place = digest in region.lower(), "above 'Development cases'"`). It never compares that hash with answers.json's field.
```

Fails when:
```text
There are three ways. (a) source.json gets new bytes after answers.json's source_sheet_sha256 was written: a new version, a re-save, a BOM or line-end change from an editor or from a copy between machines. If the page's row was renewed for the new source.json but answers.json's field was not, freeze_check passes and only check 1 fails. CUSTODIAN.md shows that this field has had to be renewed by hand each time (e.g. lines 384, 421, 554). (b) The literal --source-sheet names another copy of source.json whose bytes differ, for example from another folder or machine. (c) The digest is written in uppercase. If the bytes changed after the page row as well, freeze_check fails too; the outcome is the same.
```

Chain does:
```text
The same as point 4. The run gets as far as stage checks and writes answer_check.txt with `problem: check 1: ...` and `result: FAILED` (and freeze_check.txt FAILED too in case (a) without a renewed page row). It writes stop_record.json with class check_failed (2807) and exits with code 3 (2834-2835). HYSYS has not started (HYSYS_STAGES at 322) and no model has been called. The run folder is used up (1931), and the attempt counts (PLAN.md line 188).
```

Who can test:
```text
- custodian
- C-R
```

Test or action:
```text
Custodian: use the command given in point 4 and report the line `check 1 passes: True`. If a stdlib-only check is preferred, run at any checkout:
& "C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe" -I -X utf8 -c "import sys,json,hashlib; a=json.load(open(sys.argv[1],encoding='utf-8')); h=hashlib.sha256(open(sys.argv[2],'rb').read()).hexdigest(); print('check 1:', a.get('source_sheet_sha256')==h)" "<--answers as in the line>" "<--source-sheet as in the line>"
Run it on the very files and paths of the literal line, on the machine that runs the test, after the files' last copy to that machine. Then compare the same file's SHA-256 with the page's row by eye (yes/no). Repeat after any copy of the inputs between machines. Line ends stay LF only inside git, by .gitattributes `* text=auto eol=lf`, and this machine has core.autocrlf=true; files outside git get no such protection.
What the literal line must hold: --source-sheet must name exactly the file whose hash answers.json holds (the same bytes, not a sibling copy), and --answers must name the answers.json that holds that hash.
C-R: add a stand-in test where answers.json carries the hash of an earlier source.json while the page holds the new one. Expect freeze pass, answer_check FAILED with `check 1:`, exit 3, and no HYSYS. No test at 6da4cf3 makes check 1 fail: test_run_case.py:1281 passes the sheet's own field as the hash.
```

Cost if missed:
```text
stops the attempt before HYSYS
```

Note:
```text
Neither the advising session nor B-S1/A-S1 can test this without the test files: it is a property of the two files' bytes. Only the custodian can decide it.
```

### Point 6: check 5: every DEFAULT rule exists in the attempt's code

Still true:
```text
yes
```

Code now:
```text
tools/sprint/run_case.py at 6da4cf3. rule_exists is at 1017-1045 and is called at 1132-1133: `if not rule_exists(entry.get("rule")): problems.append(f"check 5: {label}: its rule is not a rule of the code")`. There are two accepted forms. The table form (1024): `re.fullmatch(r"(defaults\.csv|step_defaults\.csv) row (\S+)", rule)`. Every file with exactly that name under `REPO / "sketch2sim"` is searched (rglob, 1027), and a row matches when `(row.get("id") or "").strip() == row_id` (1030). The function form (1035): `re.fullmatch(r"([A-Za-z_]\w*)\.([A-Za-z_]\w*)", rule)`, with `^def {function}\(` at column 0 (1038) in any `{module}.py` under `REPO / "sketch2sim" / "optim"` (1039). REPO = Path(__file__).resolve().parents[2] (314), so the files read are the working tree of the checkout that runs run_case.py. The tables at 6da4cf3 are sketch2sim/optim/spec_loop/defaults.csv and sketch2sim/optim/step_defaults.csv. iter_entries (1048-1065) brings DEFAULT rows from property_package, components, product.purity, values, column stages/feed_stage/condenser_type and answers_to_questions. B-S1's loader does not enforce this check: its CLI (answers.py:787-802) calls check_lines without known_rules, so check 5 lives only in run_case.
```

Fails when:
```text
Any DEFAULT row whose rule string does not resolve at the attempt's checkout. Cases: (a) a merge after the sheet was written renames or deletes a row id in either table, renames a function, moves it into a class, or renames or deletes its module file. (b) The rule is written in the code's own reference form, e.g. "step_defaults.csv:PFR-DIAMETER" (reaction_step.py:997 logs `ref=f"step_defaults.csv:{row}"`) or "defaults.csv:HX-DP"; these fail the ` row ` pattern at 1024. (c) The rule names the wrong table, e.g. a step_defaults.csv id given as "defaults.csv row X", because rglob matches the exact file name (1027). (d) The rule has a package path ("spec_loop.templates.f": only one dot is allowed, 1035), the function is a method or nested def, or it is written "def f (" (1038). (e) The id differs in letter case. (f) The checkout that runs the test has an uncommitted edit to a table or module: rule_exists reads the disk, and freeze_check only lists `git status --porcelain` without failing on it (962-963). After the tag, PLAN.md line 75 allows general changes, so a rename merged after the tag breaks attempts 2 and 3 if they run from a later commit.
```

Chain does:
```text
The same path as points 4 and 5. answer_check.txt gets `problem: check 5: <where> (<id>): its rule is not a rule of the code` and `result: FAILED`. stop_record.json is written with class check_failed (2807) and the exit code is 3 (2834-2835). HYSYS has not started (322) and no model has been called. The run folder is used up (1931) and the attempt counts (PLAN.md line 188). The success path has never been exercised. No development sheet holds a DEFAULT row: `git grep -c DEFAULT` over dev_cases/*/answers.json and oracle2/answers.json finds none. The only positive test, test_run_case.py:1387-1397, runs with REPO monkeypatched to tmp_path. The only chain-level test, test_run_case.py:1381-1384, is the negative case "defaults.csv row NO-SUCH-ROW".
```

Who can test:
```text
- custodian
- advising session
- B-S1
- C-R
```

Test or action:
```text
Custodian (decides it), at the checkout to be tagged <T>, after the last merge before the tag, on the machine that runs the test, with a clean `git -C <T> status --porcelain`. Run the command of point 4 and report `check 5 passes: True`. A narrower form that prints counts only:
& "<T>\.venv\Scripts\python.exe" -I -X utf8 -c "import sys,json; sys.path.insert(0, sys.argv[2]); import run_case as rc; a=json.load(open(sys.argv[1],encoding='utf-8')); rows=[e for w,e in rc.iter_entries(a) if isinstance(e,dict) and e.get('source')=='DEFAULT']; print('DEFAULT rows:', len(rows), 'rules missing:', sum(not rc.rule_exists(e.get('rule')) for e in rows))" "<--answers as in the line>" "<T>\tools\sprint"
Repeat it before attempt 2 and attempt 3 if they run from a newer commit.
Advising session: a read-only rename guard that opens no test file. Let S be the commit at which the custodian wrote the test sheets (the custodian names it; if unknown, use the oldest candidate) and T the tag candidate. Then:
(1) `git -C C:\work\Sketch2Simulation_FYR_fork diff -U0 S T -- sketch2sim/optim/spec_loop/defaults.csv sketch2sim/optim/step_defaults.csv`: no row id may be removed (a `-` line whose id has no matching `+` line).
(2) `git -C C:\work\Sketch2Simulation_FYR_fork diff -U0 S T -- sketch2sim/optim | Select-String '^-def '`: each hit must reappear as `+def <same name>(` in a file of the same base name.
(3) `git -C C:\work\Sketch2Simulation_FYR_fork diff --name-status -M S T -- sketch2sim/optim | Select-String '^(D|R)'`: no module may be deleted or renamed.
Any hit goes to the custodian as a name-only question ("is X used as a rule?").
B-S1 (owner of both tables): make no id renames or removals in defaults.csv or step_defaults.csv from now to the end of the tests; add rows only.
C-R: add a stand-in test that runs rule_exists against the real tree, without monkeypatching REPO, for `defaults.csv row HX-DP`, `step_defaults.csv row PFR-DIAMETER` (both present at 6da4cf3) and one existing <module>.<function>. Also add a negative test for the reference form `step_defaults.csv:PFR-DIAMETER`.
```

Cost if missed:
```text
stops the attempt before HYSYS
```

Note:
```text
The rule forms are written down only in the run_case.py docstring (lines 199-201) and in ANSWERS_FORMAT.md line 204 (`"rule": "defaults.csv row <row_id>"`). ANSWERS_FORMAT.md line 167 says only "the name of a DEFAULT rule that exists in the code before the tag". A sheet author who copies the code's log form `step_defaults.csv:<row>` therefore fails at the first attempt.
```

### Point 7: the checks of a test have never run on the test files

Still true:
```text
yes
```

Code now:
```text
tools/sprint/run_case.py at 6da4cf3. Line 351: `TEST_STOP_AFTER: tuple[str, ...] = ("dry_run",)`. Lines 1880-1882: `if args.kind == "test": if args.stop_after not in (None, *TEST_STOP_AFTER): raise Refused(...)`. Lines 2111-2112: `if args.kind == "test": last = args.stop_after or "search"`, so a test runs on to fork, basis, d0, loop, accept, export and dry_run, and to search when no --stop-after is given. Lines 2833-2840: when the checks pass (`checks_ok`), main goes straight into `for stage in planned_stages(args): chain.run_stage(stage)`. The checks are in run_checks (2770-2808): freeze_check (957-1014, test branch 969-989), answer_problems (1068-1154), the workbook child `-m sketch2sim.optim.settings check WORKBOOK` (2018) and the loader child `-m sketch2sim.optim.spec_loop.answers check ANSWERS` (2020). The test branch of freeze_check has only run against a stand-in page (tests/optim/test_run_case.py:94 `self.hooks.freeze_md = helpers.write_freeze_md(...)`, :215 `"FREEZE.md read: a stand-in page"`). tests/optim/test_run_case.py:218-223 confirms that --stop-after checks with --kind test is refused and no folder is made.
```

Fails when:
```text
The first time any check meets the real page and the real test files is attempt 1. Any of these fails it: (a) in the region above "## Development cases", the number of "## " headings that name the label is not exactly 1. The match is `(?<![A-Za-z0-9])LABEL(?![A-Za-z0-9])`, ignoring case (977-981). '_' is not a letter or digit, so a second heading that holds, for example, test2_extra also counts for test2. (b) The SHA-256 of the image or the workbook is not inside the case's own section (984-985). (c) The SHA-256 of answers, the source sheet or reactions is not found anywhere above "Development cases" (987). (d) No heading "## Development cases", or the page cannot be read: after the tag it is read through `git show test-freeze:docs/optimization/sprint/FREEZE.md`, before the tag from the checkout (937-944, 973-976). (e) answer_problems: the formats s2s-answers-1 and s2s-source-1, case labels equal to --case, source_sheet_sha256, product.purity with basis mole, and checks 2 to 6 and 8 for each entry (1077-1153). (f) The workbook check does not end with 0, for example blank rows give exit 3 (2792-2794). (g) The loader exits 3, or exits with neither 0 nor 3, or its `check --help` ask fails (2760-2767).
```

Chain does:
```text
A failed check returns exit 3 (EXIT["checks"], 461; main 2834-2835). chain.stop writes a stop record of class "check_failed" (2807). freeze_check.txt and answer_check.txt end with "result: FAILED" (2777, 2804), and the audit, prompt_audit.txt and level.json still run (2850-2870). stdout ends with `{"exit": 3, "run_folder": ...}` (2876). The run folder was already made at 2819 and holds run_case_command.json (2825), so this attempt's folder is used up. HYSYS has not started and no census was taken: the census and the marker check come only inside run_stage for HYSYS stages (2425-2433). A mistaken `--stop-after checks` on a test costs nothing: it is refused with exit 2 at 1881-1882, before any file is read and before the mkdir at 2819.
```

Who can test:
```text
- custodian of the test inputs
- C-R
- advising session
- Haochen
```

Test or action:
```text
Custodian, on Haochen's word, in PowerShell from C:\work\Sketch2Simulation_FYR_fork at the build to be tagged, with nothing else running on the machine:
1. `.venv\Scripts\python.exe -m sketch2sim.optim.settings check "<test workbook>"; $LASTEXITCODE` should print 0. This command reads the workbook and writes nothing (settings/__main__.py:42).
2. `.venv\Scripts\python.exe -m sketch2sim.optim.spec_loop.answers check "<test answers.json>"; $LASTEXITCODE` should print 0. Exit 3 prints code/where lines only, no values (answers.py:787-805).
3. Get `(Get-FileHash -Algorithm SHA256 -LiteralPath "<file>").Hash.ToLower()` for the image, workbook, answers, source sheet and reactions. On the page, the image and workbook hashes must be in the case's own "## " section, and the other hashes anywhere above "## Development cases". Exactly one heading above that table may name the label under the regex of line 977.
4. Checks 1 to 6 and 8 (answer_problems) have no command of their own. The only way to run them, and all the checks together, through the real code without HYSYS is a held marker: give the test's literal flags, but use a --run-folder outside runs\ that is not an attempt folder, and a --marker in a private folder (for example C:\custody_scratch\m\HYSYS_IN_USE_hold.md) that already holds that file. Expect exit 5. status.jsonl then has the checks line with exit 0, freeze_check.txt and answer_check.txt end with "result: pass", and the stop record has class marker_present at fork (2426-2428). There is no census and no HYSYS. Report only the exit code and the two result lines. Whether this run counts as an attempt is Haochen's ruling.
C-R first proves step 4 on a development case on machine C: `--kind development --stop-after dry_run --deadline-min 400` with the held marker; expect exit 5 at fork. C-R can also run `--kind test --agents on --live-llm` on the cs4 inputs into a scratch folder. Expect exit 3, and freeze_check.txt reading "FREEZE.md read: this checkout's page ..." with "0 sections ..." and not the line-974 message, which shows that the real page parses. This run needs the advising session's leave, because it is a kind-test run.
Advising session: run a counting script on the page that prints no heading. For each of es22 and test2, count the headings above "## Development cases" that match the regex of line 977 (expect 1), and count the 64-hex strings in that section (expect at least 2).
```

Cost if missed:
```text
stops the attempt before HYSYS
```

Note:
```text
B-S1 owns the loader and answer_problems, but can check them only on stand-ins and not on the test files. A-S1 has no part in this point.
```

### Point 8: the tag branch of freeze_page has never run

Still true:
```text
yes
```

Code now:
```text
tools/sprint/run_case.py at 6da4cf3. freeze_page, lines 932-944: L937 `ok, _ = run_git(["rev-parse", "-q", "--verify", f"refs/tags/{FREEZE_TAG}"], hooks)`; L938-940 if ok: `run_git(["show", f"{FREEZE_TAG}:{FREEZE_MD.as_posix()}"], hooks)` and return `(text if ok else None), f"its copy at the tag {FREEZE_TAG}"`; L941-944 otherwise the working-tree file `(REPO / FREEZE_MD).read_text(...)`, labelled "this checkout's page (the tag test-freeze does not exist)". FREEZE_TAG = "test-freeze" at L446. run_git, lines 702-713: L704-705 a hook short-circuits it (`if hooks is not None and hooks.git is not None: return True, hooks.git(args)`); L708 runs `git` with cwd=REPO and timeout=60; L712-713 any non-zero exit returns False. So any failure of rev-parse is taken to mean that the tag does not exist (git missing from PATH, a dubious-ownership refusal, a timeout), and the page then comes silently from the working tree. freeze_check, lines 957-990: L969-971 reads the page and writes "FREEZE.md read: <where_from>". L961 records `commit: git rev-parse HEAD`, but nothing compares HEAD with the tag. L972-976: an unreadable page gives "FREEZE.md cannot be read or has no heading 'Development cases': FAILED". L978-980: not exactly one section names the case, FAILED. L989: "NOT FOUND" for each hash. Nothing in tools/ or sketch2sim/ names the tag except run_case.py L192, L446 and L933-944; record_check and the launcher hold no tag check. The chain itself never fetches. Tests: every stand-in test sets hooks.freeze_md, so freeze_page returns at L935-936 before L937 (tests/optim/test_run_case.py L94, L2014, L2026, L2034). No test reaches L937-940; git grep for "freeze_page" or "refs/tags" under tests/ finds nothing. On this machine (git 2.56.0.windows.2) remote.origin.fetch is only +refs/heads/*:refs/remotes/origin/*, there is no tagOpt, and no local tag test-freeze exists yet. The documented procedure is plain `git fetch --tags` (START_PROMPTS.md L322, L340), then `git switch --detach test-freeze` (L32, L59; BRIEF_B-S1_builder.md L129). Since git 2.20, fetch without --force rejects an update to an existing tag ("would clobber existing tag").
```

Fails when:
```text
(a) The tag is moved after a machine fetched it: Haochen deletes it, re-creates it on a later commit and pushes with force. A later `git fetch` or `git fetch --tags` on machine B or C rejects the update, and the local refs/tags/test-freeze stays on the old commit. If the run's operator misses the fetch's rejection line, `git switch --detach test-freeze` then puts the main checkout on the old commit (old code), and freeze_page reads the old page. (a1) The test's section or hashes were added or changed in the move: freeze_check.txt shows "NOT FOUND" or "0 sections ... name the case", and the run exits 3. (a2) Only the code changed in the move: the hashes are found and the attempt runs the old code with "result: pass" and nothing wrong in it. (b) The tag is on the machine and the operator force-fetches it, but HEAD is not the tag's commit (the checkout is still detached at an earlier commit, or left on a branch). The page is read from the tag and the code from HEAD; the check passes, and nothing but the "commit:" line of freeze_check.txt shows the mismatch. (c) The tag is absent locally: a clone with --no-tags, or a tag on a commit that no fetched branch carries. Or rev-parse fails for any other reason. The page then comes silently from the working tree, labelled "(the tag test-freeze does not exist)". It passes if that page holds the hashes, even when it is an uncommitted or later edit. (d) The tag exists but its commit holds no docs/optimization/sprint/FREEZE.md, or `git show` fails or times out: text None leads to L974 FAILED, exit 3.
```

Chain does:
```text
In the failing cases (a1, d): stage checks writes freeze_check.txt with "result: FAILED". The children still run: the settings workbook check (sketch2sim/optim/settings/__main__.py) and B-S1's loader, neither of which starts HYSYS or calls a model. answer_check.txt is written, and chain.stop("checks", ..., "check_failed", ...) runs (L2805-2807). main sets code = EXIT["checks"] = 3 (L461, L2832-2833) and no later stage runs. In `finally`, the audit, prompt_audit.txt, level.json and the use record are still written (L2848-2870). It prints {"exit": 3, "run_folder": ...}. HYSYS has not started and no model has been called. The run folder now holds run_case_command.json and the check files, so it is used up: a second command with the same folder is refused with exit 2, "the run folder exists and is not empty: give a new --run-folder" (L1930-1931). Whether the attempt counts against the three is the rules' call; the folder is spent either way. In the silent cases (a2, b, c): exit 0 at checks, then fork and HYSYS start and the attempt runs to its end on the wrong code or the wrong page provenance. Only freeze_check.txt ("commit:" and "FREEZE.md read:") and run_case_command.json record it.
```

Who can test:
```text
- C-R
- Haochen
- custodian
- advising session
```

Test or action:
```text
1) C-R adds a stand-in test that exercises the real tag branch, with no test file. In a pytest with tmp_path: `git init` a temporary repository; write docs/optimization/sprint/FREEZE.md with a made-up section "## Test case madeup" holding "0"*64 and a "## Development cases" heading; commit it; `git tag test-freeze`; then overwrite the working-tree page with different text. Use monkeypatch.setattr(run_case, "REPO", tmp_repo) and leave hooks None, or a Hooks with freeze_md=None and git=None. Assert that run_case.freeze_page(None) returns the tagged text and "its copy at the tag test-freeze". Second case: delete the tag and assert the working-tree text and "(the tag test-freeze does not exist)". Third case: tag a commit without the page and assert (None, ...), and that freeze_check then gives "FREEZE.md cannot be read" and result FAILED. Optionally a fourth: a bare "origin" in tmp_path; move the tag there with force; show that `git fetch --tags` in the clone leaves the old tag, and that `git fetch origin +refs/tags/test-freeze:refs/tags/test-freeze` moves it. None of this needs HYSYS or a model. 2) Haochen: set the tag once, on the commit the tests run from, and never move it. If it must move, tell every machine, and have each run the forced fetch of step 3 before any attempt. 3) Before each attempt 1, on the run machine (by the run's operator, the custodian on Haochen's word, or Haochen), all from PowerShell: `git -C C:\work\Sketch2Simulation_FYR_fork fetch origin "+refs/tags/test-freeze:refs/tags/test-freeze"`; `git -C C:\work\Sketch2Simulation_FYR_fork rev-parse "test-freeze^{commit}"`; `git -C C:\work\Sketch2Simulation_FYR_fork ls-remote origin "refs/tags/test-freeze*"` (the ^{} line for an annotated tag); `git -C C:\work\Sketch2Simulation_FYR_fork rev-parse HEAD`; `git -C C:\work\Sketch2Simulation_FYR_fork status --porcelain`. Go only if the three commit ids are equal and the status is empty. 4) The custodian, after the tag and on Haochen's word, runs the SHA-256 check of START_PROMPTS.md L322/L340 against `git show test-freeze:docs/optimization/sprint/FREEZE.md`, not the working-tree page, and reports yes or no per file. 5) The advising session, after the tag: compare the ls-remote id with each machine's rev-parse id, reported by its operator; and after attempt 1, read freeze_check.txt for "FREEZE.md read: its copy at the tag test-freeze" and a commit equal to the tag's. The literal command lines on the page hold no tag flag (run_case.py has none), so nothing on the page's command line needs to match this point.
```

Cost if missed:
```text
wrong but silent
```

Note:
```text
Two outcomes. A moved tag with changed rows gives exit 3 at checks before HYSYS (one run folder spent). A moved tag with changed code, a HEAD that is not the tag, or a missing tag (silent working-tree fallback) runs the attempt to its end with no warning but the "commit:" and "FREEZE.md read:" lines of freeze_check.txt. The smallest code fix (B-S1's or C-R's call, not made here) would be a kind-test refusal at check_arguments (L1880) or at freeze_check: refuse unless the tag exists, `rev-parse test-freeze^{commit}` equals HEAD and `status --porcelain` is empty; and treat a failed rev-parse as an error, not as "the tag does not exist". Line numbers are from 6da4cf3.
```

### Point 9: the literal base line needs --stop-after dry_run

Still true:
```text
yes
```

Code now:
```text
tools/sprint/run_case.py at 6da4cf3: TEST_STOP_AFTER at line 351: `TEST_STOP_AFTER: tuple[str, ...] = ("dry_run",)`. check_arguments (1857) lets a test through with no --stop-after, lines 1880-1882: `if args.stop_after not in (None, *TEST_STOP_AFTER): raise Refused(...)`. planned_stages, lines 2107-2112: `if args.kind == "test": last = args.stop_after or "search"`, so a test with no flag runs on to search. The docstring at lines 54-55 says the same: "A test runs on to search, unless --stop-after dry_run makes it a base-case attempt". No code compares argv with the page. freeze_check (957-1000) checks only the SHA-256 of the input files, and command_record (2663, "argv" at 2669) only records the line. --stop-after has `choices=STOP_AFTER` (line 1846, STOP_AFTER = STAGES[:-1] at 357), so a misspelt value such as dry-run is an argparse error (exit 2) before anything is written.
```

Fails when:
```text
The literal base line of a test on the page holds no `--stop-after dry_run`, or holds `--search-only`, and is pasted as written. The run is then one command: checks, fork, basis, d0, loop, accept, export, dry_run and then search. Search gets min(240, what is left of --deadline-min minus 15) (stage_deadline_s, 2245-2263), and no planned search deadline is used. The run folder's run_case_command.json records stages [...,"dry_run","search","audit"] (2693).
```

Chain does:
```text
No refusal and no message. HYSYS starts at fork. If time is left after dry_run, search runs inside the attempt and the chain can exit 0, with a search shorter than planned. If no time is left, it is exit 4 "no time left before the stage: not started" (2420-2423), with stop_record.json written. Either way, the test's separate --search-only line then refuses with exit 2 ("its last stage before audit is not dry_run" at 1973-1974, or "already holds a search" at 1984-1985, or "holds a stop record" at 1986-1987). Nothing is written by that refusal, but the attempt's folder is used up and the planned order (base, then a separate search) is broken.
```

Who can test:
```text
- advising session
- custodian of the test inputs
- Haochen
```

Test or action:
```text
Text check of the section "Search profile, order and commands". The advising session can run it as a counting script that prints no heading; the custodian can run it by eye. For each test it must hold exactly two run_case.py lines. (a) Base line: holds `--kind test`, exactly one `--stop-after dry_run` (an ASCII underscore, not dry-run), no `--search-only`, and `--agents on --live-llm`. (b) Search line: the same line with `--search-only` in place of `--stop-after dry_run`, and its own `--deadline-min`. Report the counts per test: lines with `--kind test`, lines with `--stop-after dry_run`, lines with `--search-only`, and lines with both (must be 0). Optional, by the custodian on Haochen's word (no HYSYS, no model; it prints only stage names), from the repo root at the commit to be tagged: `.venv\Scripts\python.exe -I -X utf8 -c "import sys; sys.path[:0]=['.','tools/sprint']; import run_case as r; a=r.parse(sys.argv[1:]); print(r.planned_stages(a), a.search_only)" <the arguments of the literal base line after run_case.py>`. It must print the list ending in 'dry_run' with no 'search', and False. Haochen rewrites the line if a count is wrong.
```

Cost if missed:
```text
wrong but silent
```

Note:
```text
This point needs the page, not the code. The code is as at 1552ec5 in substance; only the line numbers moved (TEST_STOP_AFTER 338 -> 351, check_arguments 1857 is unchanged). A test with no --stop-after is legal by design, so the chain gives no warning.
```

### Point 10: --deadline-min 300 lies below the chain's least deadline of 370

Still true:
```text
yes
```

Code now:
```text
Docstring, tools/sprint/run_case.py lines 153-159: the least deadline is "370 from checks to dry_run ... A test (its deadline is Haochen's word at the tag) and --search-only have no such least deadline." least_deadline_min, lines 2125-2140: `if args.kind != "development" or getattr(args, "search_only", False): return None`. Caps at 362-373: checks 5, fork 95, basis 30, d0 50, loop 90, accept 30, export 10, dry_run 10, plus reviewer 15, reserve 15 and grace 5 for each of fork, d0, loop and accept (OWN_DEADLINE, 323). That is 320 + 15 + 15 + 20 = 370. stage_deadline_s, 2245-2263: `room = self.left_s() - RESERVE_MIN * 60.0`, and the deadline is min(cap, room). run_stage, 2418-2423: `if deadline_s <= 0: ... self.stop(stage, None, "deadline", RUN_CASE, "no time left before the stage: not started")`. reviewer, 2528-2536: "skipped when no time is left". It only logs reviewer_not_started and does not stop the chain. A child that keeps its own deadline may run for deadline + GRACE_S (300 s) (child, 2346-2347), and that grace also eats --deadline-min.
```

Fails when:
```text
The test's base line uses --deadline-min 300. With 300, dry_run starts only if checks through export end within 285 min of wall time (300 - 15 reserve). Any stage starts with less than its cap once the elapsed time exceeds 285 minus that cap. Example: fork, basis, d0 and loop together using about 270 min (their caps) leaves about 15 min for accept (cap 30), then about 0 for the reviewer, export and dry_run. A stage cut below its cap that needs its full cap times out.
```

Chain does:
```text
Exit 4. stop_record_public.json holds stage X and class "deadline" (not started, 2422-2423), or a timed-out child (2459-2465). HYSYS has run by then (fork, d0, loop and accept are HYSYS stages, 322). The run folder is used up (not empty, 1930-1931), and the --search-only line refuses afterwards (exit 2, 1982-1983 or 1986-1987). A reviewer that is cut to 0 is skipped silently: the chain may still exit 0 with no reviewer verdict (wrong but silent).
```

Who can test:
```text
- advising session
- C-R
- Haochen
```

Test or action:
```text
C-R: from the use_beside_limits.json of every finished development run of cs4, its separation section and Oracle 3 through dry_run, sum "use" over the entries checks, fork, basis, d0, loop, accept, reviewer and export (the wall minutes before dry_run starts). Report the largest sum and the largest single "use" of each stage. If the largest sum is not well below 285, --deadline-min 300 can cut a test, since a test drawing may be larger than cs4. The advising session reads C-R's table against the deadline on the page. Haochen then sets the test's --deadline-min to at least 370 (the chain's own least deadline for the same stages), or keeps 300 knowingly. A development command cannot rehearse 300: it is refused (exit 2, 1872-1879).
```

Cost if missed:
```text
stops the attempt after HYSYS time
```

Note:
```text
Unchanged in substance from 1552ec5; only line numbers moved. If point 9 is also missed (no --stop-after), the same 300 also has to cover search, which gets only what is left.
```

### Point 11: the refusals of the --search-only command

Still true:
```text
partly
```

Code now:
```text
The refusals are as stated. check_search_only, tools/sprint/run_case.py lines 1953-1987: no --fork-from (1957-1958); closed book (1959-1960); run_case_command.json present (1962-1963); no run_case_command_search.json yet (1967-1968); same kind and case (1969-1971); `stages[-2] == "dry_run"` (1973-1974); `record.get("commit") != git(["rev-parse", "HEAD"])` refuses (1975-1976); the SHA-256 of every input by name (1977-1980); dry_run exit 0 in status.jsonl (1982-1983); no search line (1984-1985); no stop record (1986-1987). --search-only with --stop-after refuses (1870-1871). The test rule still requires `--agents on --live-llm` (1893-1894). check_search_only does not restrict --search-only to tests. NO LONGER TRUE: the S2S_LLM_TIMEOUT condition. The chain now sets it for the search child itself: Chain.child, lines 2355-2356: `if sets_client_timeout(self.args, child): env[CLIENT_TIMEOUT_ENV] = str(self.client_timeout_s(child, deadline_s))`. CLIENT_TIMEOUT_AGENTS at 379 gives search PIN_LONGEST, which is max over AGENT_PIN = 600 today (sketch2sim/optim/agents/_harness.py 224-234). sets_client_timeout (332-339) is true for search when it runs live with --agents on. run_search.py at 1650-1657 refuses only `if hooks.llm_timeout_s > longest`, and 600 > 600 is false. A .env value cannot override it: sketch2sim/config.py line 122 is `if override or key not in os.environ:` and override is False (130-131). NEW (a hazard at a first attempt): main writes run_case_command_search.json right after the checks pass (2821-2823). So any later stop of the search command, at exit 4 or 5, makes every retry in that folder refuse at 1967-1968.
```

Fails when:
```text
(a) Exit 2, cheap: HEAD differs from the attempt's commit. For example, custody rows of FREEZE.md are committed, or a pull or checkout happens, in the checkout that ran the attempt. The same refusal comes when the search line differs in --kind or --case, when an input file is changed, renamed or left out (for example --reactions given in one line and not the other: the key sets differ, 1977-1980), when --stop-after is given, or when --agents on --live-llm is missing. (b) Costly: the checks pass, and then at the search command a HYSYS_IN_USE_*.md lies in the marker's folder, an AspenHysys.exe runs, or the census fails. That gives exit 5 before HYSYS starts (2425-2433). Or the harness's pin cannot be read, which gives exit 4 "child_not_started" (2446-2448, 2455-2457). (c) The attempt had stopped, or ran without --stop-after dry_run: refused (see point 9).
```

Chain does:
```text
(a) main prints `refused: --search-only: ...` to stderr and returns 2 before folder.mkdir (2814-2819). Nothing is written, HYSYS is not started, and a fixed line can run again. (b) run_case_command_search.json, a status.jsonl line for search and stop_record*.json are written (2422/2427/2432, stop() at 2624-2640), then exit 5 or 4. HYSYS is not started by this command, but the attempt's base (with its HYSYS time) can no longer be searched: a second --search-only refuses with exit 2, "the run folder already holds a search command" (1968), and also "holds a stop record" (1987). The test then needs a new attempt.
```

Who can test:
```text
- C-R
- A-S1
- custodian of the test inputs
- advising session
- Haochen
```

Test or action:
```text
C-R, on machine C, with Oracle 3 as a development case. Code does not restrict --search-only to tests. (1) Run the base: `python tools/sprint/run_case.py --kind development --case <oracle3> ... --run-folder R1 --marker <...HYSYS_IN_USE_C.md> --deadline-min 370 --agents on --live-llm --stop-after dry_run`. Expect exit 0. (2) Run the same line with `--search-only` in place of `--stop-after dry_run` and `--deadline-min 60`. Run it in a shell where `$env:S2S_LLM_TIMEOUT='3600'` is set, to show that the chain's value wins. Expect: run_case_log.jsonl has a "client_timeout" event with child search, value_s 600 and source "max(AGENT_PIN[*].deadline_s)"; run_search does not exit 2; run_case_command_search.json exists. (3) Repeat (2): expect exit 2 "already holds a search command" and no new file. (4) Hazard probe: on a fresh base attempt R2, put an empty file HYSYS_IN_USE_C.md in the marker's folder before the --search-only. Expect exit 5, then a second --search-only refuses at 1968. Report that the hazard is confirmed. A-S1: confirm that run_search.py 1650-1657 accepts a client limit equal to the longest pin deadline (600 = 600). Custodian, by text check: the search line equals the base line except `--search-only` for `--stop-after dry_run` and its own `--deadline-min`. That means the same --kind test, --case, --image, --workbook, --answers, --source-sheet, the same --reactions or none in both, the same --run-folder, a --marker named HYSYS_IN_USE_<stream>.md, --agents on --live-llm, and no --fork-from, --variables, --web or --drawing-to-builder. Report yes or no. Advising session and Haochen, as an order of work: run the base and the search from one checkout fixed at the tag; commit custody rows from another checkout; before each --search-only, check that no AspenHysys.exe runs and that no HYSYS_IN_USE_*.md lies in the marker folder. Ask the owner of run_case.py whether run_case_command_search.json should be written only after the HYSYS census passes, so that an exit 5 leaves the search retryable.
```

Cost if missed:
```text
stops the attempt after HYSYS time
```

Note:
```text
At 1552ec5 the shell or .env needed S2S_LLM_TIMEOUT of 600 or less. At 6da4cf3 that is not needed: the chain sets the variable from the pin, and .env cannot override it. Other conditions are unchanged. The cost rating is for case (b), where the attempt's base HYSYS time is lost; case (a) is cheap and can be retried.
```

### Point 12: a marker in a sibling notes folder

Still true:
```text
partly
```

Code now:
```text
The marker name still sets the search's --stream: run_case.py 2072 `stream = MARKER_NAME.fullmatch(args.marker.name).group(1)`, passed at 2082-2083 (`"--marker", str(args.marker), "--stream", stream`). MARKER_NAME (599) is `HYSYS_IN_USE_([A-Za-z0-9][A-Za-z0-9_.-]*)\.md`, checked at 1865-1866 before anything runs (exit 2 if wrong). The chain's own check still looks only in the marker's folder: markers() 2283-2285 `folder = self.args.marker.parent; ... folder.glob("HYSYS_IN_USE_*.md")`, used before every HYSYS stage at 2426-2428 (exit 5, class marker_present). run_search still looks in the sibling folders too: LightGate.foreign_markers 641-650 `folders |= {p for p in folder.parent.glob("notes_*") if p.is_dir()}`, called at 1729-1731 before C0 writes anything and again in check() 654-658, giving EXIT_ERROR = 5 (150). WHAT IS NO LONGER TRUE: it does not stop only the search. acceptance.py 1922-1936 builds `rs.LightGate(...)` and calls `held = light.foreign_markers()` -> `raise rs._Refused(EXIT_REFUSED, ...)` (EXIT_REFUSED = 2, line 88), so stage accept also refuses on a marker in a sibling notes_* folder. Only fork, d0 and loop (spec_loop/__main__.py 455-461, `self.marker.parent.glob("HYSYS_IN_USE_*.md")`) and the chain look in the marker's folder alone.
```

Fails when:
```text
A file HYSYS_IN_USE_*.md sits in another folder named notes_* beside the test's marker folder. Example: the line's --marker is <checkout>\logs\notes_A\HYSYS_IN_USE_<s>.md and there is a <checkout>\logs\notes_B\HYSYS_IN_USE_x.md (or notes_<anything>), for instance one left by a crashed run or written by another session that uses the same checkout's logs folder. The chain's check (2426) and the AspenHysys census do not see it. logs/ is git-ignored (.gitignore line 2), so a fresh clone has no such file. A clone that has been worked in may have one. Read on machine A just now: C:\work\Sketch2Simulation_FYR_fork\logs holds only notes_A, with no marker in it; C:\work\wt_int_gen and C:\work\wt_int_gen_b have no logs\notes_* folder. Machines B and C were not read.
```

Chain does:
```text
(a) One-command test (no --stop-after; TEST_STOP_AFTER = ("dry_run",) at 351 allows both forms), with the marker there from the start: checks, fork, basis, d0 and loop run with HYSYS. At accept the chain's own check passes. acceptance refuses with exit 2 before its HYSYS and before it writes its work folder (1935-1938). end_new_hysys (2559-2594) finds no new HYSYS. Because exit_code != 0 (2463-2468), the chain returns EXIT stopped = 4 with stop class `refused`, location sketch2sim/optim/acceptance.py, and writes stop_record.json and stop_record_public.json. The run folder of that attempt is used up after the fork, d0 and loop HYSYS time. (b) Marker there only at search (one-command form, or the --search-only command of the two-command form): run_search exits 5 at 1729-1731, before C0 and before HYSYS. The chain stops with 4, class `error_exit` (RUN_SEARCH_EXITS 5, line 499), and records a search line in status.jsonl plus the stop records. With --search-only, run_search_command.json (SEARCH_RECORD, 423) is written at 2822 before the stage. A second --search-only on that folder is then refused by 1967-1968 (`already holds a search command`), 1984-1985 (`already holds a search`) and 1986-1987 (stop record). So the base-case attempt's folder can no longer give its search, and a search needs a new attempt. (c) A marker of the same folder (notes_A) is caught by the chain at 2426: exit 5 before that stage's HYSYS. In the one-command form that still happens after earlier HYSYS stages if the marker appears in the middle of the run.
```

Who can test:
```text
- Haochen
- custodian
- A-S1
- B-S1
- C-R
- advising session
```

Test or action:
```text
1) Before each test command, on the test machine (Haochen, or the custodian on his word; needs no HYSYS and no model). Let P be the parent of the folder in the literal --marker, e.g. <checkout>\logs. Run in PowerShell: `Get-ChildItem -Path '<P>' -Directory -Filter 'notes_*' | ForEach-Object { Get-ChildItem -Path $_.FullName -Filter 'HYSYS_IN_USE_*.md' -File }` (must print nothing), then `Get-Process AspenHysys -ErrorAction SilentlyContinue` (must print nothing). Report yes or no. During the test, no other session may run run_search, acceptance or spec_loop with a marker under that same P. Give the tests their own checkout or worktree, whose logs folder no other session uses. 2) Advising session: compare the literal lines with the code. They must give --marker as an absolute path <checkout at test-freeze>\logs\notes_<machine>\HYSYS_IN_USE_<stream>.md. Its name must match `HYSYS_IN_USE_([A-Za-z0-9][A-Za-z0-9_.-]*)\.md`, and the group is what the search gets as --stream. The file must not exist, and its grandparent folder must be a logs folder used by no other stream. If the page uses the two-command form, the --search-only line must name the same marker path as the attempt line (check_search_only, 1953-1990, does not compare the marker). 3) C-R, rehearsal on machine C with the small practice case (Oracle 3, development kind, agents as usual). Create <C-checkout>\logs\notes_Z\HYSYS_IN_USE_stray.md beside its own notes_C folder, then run the usual development command. Expected: exit 4. stop_record_public.json names stage accept with class `refused` (not search). status.jsonl shows fork, d0 and loop exit 0 and no accept work folder. No AspenHysys.exe is left. Remove the stray file afterwards. This confirms that a sibling marker ends the attempt at accept. 4) A-S1 and B-S1: the gate is already covered at unit level by tests/optim/test_run_search.py 1849-1859 (notes_A and notes_B, exit 5, no HYSYS, C0 wrote nothing). B-S1 can confirm that a matching test exists for acceptance.py 1935, or add one in its own tree. Neither runs anything on machine A while a HYSYS run is in flight.
```

Cost if missed:
```text
stops the attempt after HYSYS time
```

Note:
```text
The earlier wording ('stops only the search') is out of date at 6da4cf3. acceptance.py 1922-1936 uses run_search's LightGate.foreign_markers, so a stray marker in a sibling notes_* folder that is there from the start stops the attempt at accept, after fork, d0 and loop have used HYSYS time. It does not first reach the search. The gap between the two checks is unchanged: the chain (run_case.py 2283-2285) and spec_loop (__main__.py 455-461) look only in the marker's own folder, while acceptance and run_search also look in the notes_* siblings. The cheapest guard is the listing in step 1 just before each command, plus a checkout for the tests whose logs folder no other session uses.
```

### Point 13: paths, folders and the used-up attempt folder

Still true:
```text
partly
```

Code now:
```text
tools/sprint/run_case.py at 6da4cf3.
Relative paths: line 1915 `path = path.resolve()` (inputs), 1926 `args.marker = args.marker.resolve()` and 1927 `args.run_folder = args.run_folder.resolve()` all resolve against the current directory, and the script path given to python is relative to it too. The docstring at 12-13 says "Run it from the repository's root". The chain itself does not need that directory: REPO comes from __file__ (314), children run with `cwd=REPO` (1210) and get absolute paths (2011-2103), and the pages are read from REPO (798, 942).
Quoting: the parser takes no positional arguments (1821-1854, `parser.parse_args(argv)`).
The used-up folder: the refusals of check_arguments (1857-1950) all come before `folder.mkdir(parents=True, exist_ok=True)` at 2819. run_case_command.json is written at 2825, and run_checks runs at 2833. A second try in the same folder is refused at 1930-1931: "the run folder exists and is not empty: give a new --run-folder". The only reuse is --search-only (1928-1929, 1953-1987), which requires dry_run with exit 0 (1982-1983), so a folder whose checks failed can never be resumed.
No code names or counts a<N>: a search of tools and sketch2sim found no pattern for it, so a<N> is a convention of the page alone.
```

Fails when:
```text
(a) Wrong current directory with a relative script path: python cannot open the file, exit 2, nothing made. With an absolute script path but relative inputs: "--image is not a file" and similar, exit 2 (1917-1918), nothing made. With absolute inputs but a relative --run-folder or --marker: the folder is made under the wrong directory, and the marker check looks in the wrong folder, where markers() returns [] when the folder is missing (2283-2285). This is silent.
(b) An unquoted path with a space: argparse says "unrecognized arguments", exit 2, before check_arguments, nothing made. In PowerShell 5.1, a quoted path that ends in '\' escapes the closing quote: the next arguments are swallowed and the result is an argparse exit 2, or an OSError at the mkdir at 2819 (outside the try, so a traceback with exit 1). Nothing is made either way.
(c) The run folder is reused after a try that made it: exit 2 at 1930-1931.
(d) After the folder is made, other state uses it up with no HYSYS. A failed check gives exit 3. Any HYSYS_IN_USE_*.md in the marker's folder, including a stale copy of the run's own marker, gives exit 5 at fork with class marker_present (2426-2428). A running AspenHysys.exe, or a failed census, gives exit 5 with class hysys_running or census_failed (2429-2433).
(e) The line runs from another checkout or worktree, for example C:\work\wt_int_gen with the same layout. REPO is that checkout (314). Nothing compares HEAD with test-freeze: FREEZE_TAG is used only at 937-940, and the tag's page is read whatever HEAD is, so the freeze check still passes. The commit is only recorded (961, 2684). This is silent.
```

Chain does:
```text
Exit 2 from check_arguments prints "refused: ..." to stderr and makes no folder (2814-2817; tests/optim/test_run_case.py:222 `assert not setup.run.exists()`). An argparse error also exits 2 and makes no folder. Exit 3 (failed check) and exit 5 (marker or HYSYS found at fork) leave a<N> holding run_case_command.json, freeze_check.txt, answer_check.txt, status.jsonl, a stop record, audit records and level.json. HYSYS has not started in any of these cases. The next try needs a<N+1>. Case (e) runs the whole attempt, with HYSYS, on the wrong code and still exits 0.
```

Who can test:
```text
- advising session
- custodian of the test inputs
- C-R
- Haochen
```

Test or action:
```text
Advising session: check each literal line on the page against this list.
(1) It starts with `Set-Location C:\work\Sketch2Simulation_FYR_fork`, or the checkout that holds the tag. If not, every path on it, the script included, is absolute.
(2) The interpreter is that checkout's `.venv\Scripts\python.exe`, because sys.executable is passed to every child (2013). A quoted interpreter path needs `&` in front.
(3) Every path with a space is in double quotes, and no quoted path ends in '\'. A --remark with spaces is quoted.
(4) --run-folder is a new a<N> for each try, numbered above every earlier folder of that test, including folders of failed checks. The --search-only line names exactly its attempt's folder and the same files, without --stop-after.
(5) The --marker file name matches HYSYS_IN_USE_<stream>.md (599, 1865) and lies in that machine's logs\notes_<machine>.
(6) --kind test, --case equal to the sheets' label, --agents on --live-llm, --stop-after dry_run or none, no --variables, --fork-from, --web, --web-block-case, --drawing-to-builder or --fake (1880-1894), and --deadline-min above 15 (1867).
Custodian, on Haochen's word, from the root, just before the run: for every input path on the literal line, `Test-Path -LiteralPath "<path>"` should be True. For --run-folder it should be False, or the folder empty. `Get-ChildItem logs\notes_<machine>\HYSYS_IN_USE_*.md` should find nothing, and `Get-Process AspenHysys -ErrorAction SilentlyContinue` should show none. Report yes or no.
C-R on machine C, with a development case and no HYSYS:
(a) Run the same line shape from C:\. Expect exit 2 and no folder.
(b) Run `--kind development --stop-after checks --deadline-min 30 --case <wrong label>` into runs\rehearse\a1. Expect exit 3 with a1 not empty. Run it again into a1 and expect exit 2 with the 'not empty' message.
(c) Copy the inputs into a folder whose name has a space, quote the paths, and run with --stop-after checks. Expect exit 0.
(d) Run with a stale marker file in the marker folder and --stop-after dry_run --deadline-min 400. Expect exit 5 at fork.
Haochen: rule whether a try that ends with exit 2 (nothing made) or with exit 3 or 5 (folder used, no HYSYS) counts as one of the three attempts. Confirm the tests run from the tagged checkout itself, because the chain does not check HEAD against test-freeze.
```

Cost if missed:
```text
stops the attempt before HYSYS
```

Note:
```text
Most outcomes stop before HYSYS. Two are silent instead: a relative --run-folder or --marker under the wrong directory, and a line run from another checkout or worktree, where HEAD is not compared with test-freeze and the attempt runs to the end on the wrong code.
```

## The test kind's own path (F1 to F12)

### F1: record_check item 1 can never pass for a test's search

Title (as the finder wrote it):
```text
A test's search can never pass record_check item 1, whatever line run_case builds
```

Where:
```text
sketch2sim/optim/record_check.py:95-96, 366, 373-375, 376-382, 393 (at 6da4cf3); sketch2sim/optim/run_search.py:1743-1748; tools/sprint/run_case.py:421 (SEARCH_FIXED), 2072-2097 (search command), 2418 with 2255 (search-only deadline)
```

Fails when:
```text
Item 1 wants deadline_min exactly 240.0, a crash_drill record with after_rows, and no override except launcher:--run-folder and launcher:--seed. A test's search fails all three. (1) run_case never passes --crash-drill-after, and run_search refuses it on a test base (1743: 'the crash drill is never part of a test's run'). (2) With --search-only, run_case passes --deadline-min = (D*60 - elapsed - 900)/60 formatted :g, for example 284.999, so it is never 240.0. (3) Every chain search carries SEARCH_FIXED '--optimizer stopping.hv_window=1000', plus --solve-budget/--morris-r/--backbone-evals in the raised profile. Each is recorded with the provenance 'launcher:--optimizer ...' or 'launcher:--solve-budget', which fails at line 382, and again through settings_resolved.json at line 393. tests/optim/test_record_check.py:356-359 asserts these exact failures, so the behaviour is intended for a development run of record and was never adapted to a test.
```

Chain does:
```text
Nothing during the run: record_check is not called by run_case (no reference in run_case.py). After the search, run by hand, it prints FAIL on item 1 and exits 1. The test's evidence then shows as not of record, after all the HYSYS time is spent.
```

Exercised by a development run:
```text
no
```

Who can test:
```text
- A-S1
- advising session
```

Test or action:
```text
A-S1 runs record_check against any finished development chain search (it reads files only). Item 1 already fails on the SEARCH_FIXED override, and a stand-in folder with kind test shows the other two causes. Decide before the tag whether item 1 gets a kind-test branch (no drill, the deadline of the search-only line, the SEARCH_FIXED pair and the frozen profile as allowed overrides). Because record_check only reads files, a fixed checker could be run again later on the same attempt folder without HYSYS.
```

Cost if missed:
```text
stops the attempt after HYSYS time
```

Confidence:
```text
high
```

Refuter's verdict (confirmed):
```text
yes
```

Refuter's reason:
```text
Partly confirmed. The code is as claimed, but the failure is a by-design limit of the cs4 run-of-record check. It does not stop or downgrade a test attempt, and it is not specific to tests. record_check is never called by the chain, and the test levels L0-L5 (RULES.md:52-64) do not use it. Every chain search fails item 1 on the drill and SEARCH_FIXED, development ones included, and A-S1 already wrote this down (A-S1.md:551, 583, 921). Cause (2) applies only to --search-only: a full test chain (--kind test without --stop-after, run_case.py:2111-2112) passes min(240, room), which can be exactly 240.
```

Refuter's evidence:
```text
record_check.py:94-96 RECORD_DEADLINE_MIN = 240.0, OWN_OVERRIDES = ("launcher:--run-folder", "launcher:--seed"); :373-375 'no --crash-drill-after'; :376-382 overrides; :393 _launcher_settings. run_search.py:1743-1748 refuses the drill on a test base; :556 provenance f"launcher:--optimizer {key}"; :1770 'launcher:--solve-budget'. run_case.py:421 SEARCH_FIXED; :2073-2097 no --crash-drill-after; :2418 whole = args.deadline_min for search-only, then :2255 room = left_s - 900. RULES.md:9-11 says record_check belongs to the cs4 minimum target. A-S1.md:921: 'On a smoke its item 1 fails by design'.
```

### F2: record_check looks for sprint-freeze, not test-freeze

Title (as the finder wrote it):
```text
record_check looks for the tag 'sprint-freeze', not 'test-freeze'
```

Where:
```text
sketch2sim/optim/record_check.py:90 (FREEZE_TAG = "sprint-freeze"), 402-417; tools/sprint/run_case.py:446 (FREEZE_TAG = "test-freeze")
```

Fails when:
```text
After Haochen sets test-freeze, record_check still asks rev-parse refs/tags/sprint-freeze. It finds no such tag and reports TAG PENDING with the note 'the tag sprint-freeze does not exist yet'. It never checks whether test-freeze holds the commit of the test.
```

Chain does:
```text
Item 1 reads PENDING instead of PASS or FAIL (PENDING does not fail), so a test run at a commit outside the tag would go unnoticed.
```

Exercised by a development run:
```text
no
```

Who can test:
```text
- A-S1
- advising session
```

Test or action:
```text
A-S1 aligns the name, or the advising session rules that record_check's tag is a different one. A test with the stand-in git callable and the tag test-freeze present shows the PENDING line.
```

Cost if missed:
```text
wrong but silent
```

Confidence:
```text
high
```

Refuter's verdict (confirmed):
```text
no
```

Refuter's reason:
```text
The two names are as quoted, but that is by design, not a mistake. sprint-freeze is the planned tag of the runs of record, set on Mon 7 Dec 08:00 (RULES.md:29; PLAN.md:171, 232). test-freeze is the tests' tag (RULES.md:22, 26). record_check is the check of the runs of record, and no test level depends on it, so its PENDING line cannot let a test commit pass unnoticed in the tests' own evidence.
```

Refuter's evidence:
```text
record_check.py:90 FREEZE_TAG = "sprint-freeze"; run_case.py:446 FREEZE_TAG = "test-freeze". RULES.md:29: 'tag sprint-freeze (it holds the commit of the runs of record)'. RULES.md:52-64: the levels name only freeze_check, answer_check and the stage records.
```

### F3: chain-record link fails off dec7's first-parent line or with untracked file

Title (as the finder wrote it):
```text
The chain-record link fails a test that runs at a build commit, or from the main checkout on machine A
```

Where:
```text
sketch2sim/optim/record_check.py:780 (DEC7 = origin/sprint/dec7), 1605-1608, 1616-1625; tools/sprint/run_case.py:2685 (git status --porcelain, untracked files included); sketch2sim/optim/plain_base.py:257 (code_dirty uses --untracked-files=no); .gitignore:10 (!tools/hysys_probes/results/probe16_cs4_oracle.hsc)
```

Fails when:
```text
(a) The link requires the chain's commit and the search's commit to be on the first-parent history of origin/sprint/dec7. 6da4cf3 lies only on origin/sprint/int-gen-1: 'git branch -r --contains 6da4cf3' gives only that branch, and it is not in 'rev-list --first-parent origin/sprint/dec7'. A non-fast-forward merge also leaves build commits off the first-parent list. So test-freeze must name a commit on dec7's first-parent line, and the tests must run there. (b) The link requires run_case_command.json's git_status to be empty. run_case records 'git status --porcelain' including untracked files. The main checkout on machine A holds an untracked tools/hysys_probes/results/probe16_cs4_oracle.hsc, which .gitignore line 10 un-ignores and git does not track at 6da4cf3. A test started from that checkout records a non-empty git_status. The launcher's code_dirty stays False, because it ignores untracked files, so only this link fails.
```

Chain does:
```text
Nothing at run time. record_check reports 'not a commit of sprint/dec7' and/or 'run_case_command.json's git_status is not empty' as FAIL after the search.
```

Exercised by a development run:
```text
unknown
```

Who can test:
```text
- advising session
- A-S1
- Haochen
```

Test or action:
```text
Before the tag, Haochen and the advising session choose a tag commit on origin/sprint/dec7's first-parent line (check with git rev-list --first-parent). They also decide that tests run from a checkout whose 'git status --porcelain' is empty, such as a clean worktree, or that the untracked .hsc is committed or moved. A-S1 can run record_check on a development chain run made from the main checkout and from a build worktree to see both lines.
```

Cost if missed:
```text
stops the attempt after HYSYS time
```

Confidence:
```text
high
```

Refuter's verdict (confirmed):
```text
yes
```

Refuter's reason:
```text
Partly confirmed. The code facts hold: 6da4cf3 is only on origin/sprint/int-gen-1 and not in the first-parent list of origin/sprint/dec7. The .hsc file is untracked and un-ignored, and run_case records 'git status --porcelain' with untracked files while plain_base uses --untracked-files=no. Two corrections: the failure is only a record_check FAIL after the run (freeze_check.txt prints the git status but does not fail on it), and the rules already plan for this. They put test-freeze on the NG3 --no-ff merge commit and start runs of record from it with an empty git status, so the risk is a departure from that plan, not a defect of the code.
```

Refuter's evidence:
```text
git branch -r --contains 6da4cf3 lists only origin/sprint/int-gen-1. rev-list --first-parent origin/sprint/dec7 holds no 6da4cf3. record_check.py:780 DEC7; :1605-1607 dec7_commits; :1615-1616 'git_status is not empty'; :1622-1625 NOT_DEC7. run_case.py:2685 'git_status': git(["status", "--porcelain"]). plain_base.py:257 --untracked-files=no. .gitignore:10 un-ignores probe16_cs4_oracle.hsc; git cat-file says it is not in 6da4cf3. RULES.md:146-148: --no-ff merges; 'The tag test-freeze follows ... starts from this merge commit, with an empty git status'.
```

### F4: any search-only stop after its argument checks makes the folder unsearchable

Title (as the finder wrote it):
```text
Any unsuccessful search-only command makes the attempt folder unsearchable for good, even a refusal before HYSYS or a 'resumable' wall-deadline stop
```

Where:
```text
tools/sprint/run_case.py:2819-2823 (SEARCH_RECORD written before any stage), 1966-1968, 1982-1987 (refusals), 2426-2435 (marker and census stops write a 'search' status line and a stop record), 2449-2456 (child_not_started, e.g. pin read ChainError), 2464-2468 (non-zero exit writes stop_record.json); sketch2sim/optim/run_search.py:2431 ('resumable: run the same command')
```

Fails when:
```text
The search-only command gets past its argument checks and then ends in any of these ways: a HYSYS marker in the marker's folder; a running AspenHysys.exe in the census; an unreadable agent pin; run_search exit 2 (LLM timeout, an override outside a row's range, a missing hook), exit 5 (light-gate protected files, ObjectiveMissing), exit 7 (plain base or image) or exit 6 (wall deadline); a chain timeout. After that the folder holds run_case_command_search.json, a status line of stage search and a stop record. Every later --search-only is refused at 1968, 1985 or 1987. run_search's own 'resumable' advice cannot be taken through the chain.
```

Chain does:
```text
It exits 2, 4, 5 or 8 for the first command and refuses (exit 2) every retry. The only way on is a new base-case attempt in a<N+1>, which repeats fork, basis, d0, loop, accept, export and dry_run (and, under the rule of three, may count as another attempt).
```

Exercised by a development run:
```text
no
```

Who can test:
```text
- C-R
- A-S1
- advising session
```

Test or action:
```text
C-R runs the stand-in suite with --kind test --search-only and a stand-in search child that exits 2, then 6, then again with a marker present, and confirms that the second command is refused. The advising session and Haochen decide before the tag whether a search that ended before starting HYSYS, or by wall deadline, may be resumed in the same folder (a ruled flag, or run_search's own resume line), and how such a stop is counted.
```

Cost if missed:
```text
stops the attempt before HYSYS
```

Confidence:
```text
high
```

Refuter's verdict (confirmed):
```text
yes
```

Refuter's reason:
```text
Confirmed. SEARCH_RECORD is written as soon as the arguments pass, before any stage. Every stop path of stage search writes a 'search' status line and a stop record, and check_search_only refuses any of the three. So any end of a --search-only command other than its own argument refusal makes that folder unsearchable, including a refusal before HYSYS and run_search's 'resumable' deadline stop. Only a stand-in test covers this (test_run_case.py:2213); no HYSYS run has.
```

Refuter's evidence:
```text
run_case.py:2815-2823 (check_arguments, then mkdir, then write_json(folder / SEARCH_RECORD, ...)). :1967-1968 'already holds a search command'; :1984-1987 'already holds a search' and 'holds a stop record'. :2426-2435 marker and census stops call status('search', ...) and stop(). :2454-2456 child_not_started; :2464-2468 non-zero or timed out. run_search.py:2431 '(resumable: run the same command)'.
```

### F5: search-only deadline never ran with HYSYS; grace cuts post-deadline work

Title (as the finder wrote it):
```text
The search-only deadline rule never ran with HYSYS, and the chain's 300 s grace cuts run_search's post-deadline work
```

Where:
```text
tools/sprint/run_case.py:2418 with 2245-2262 (search gets --deadline-min - 15 - elapsed, not the 240 cap), 2347 and 372 (child killed at deadline + GRACE_S 300 s); sketch2sim/optim/run_search.py:998-1005 (overrun_s), 2224-2227 (deadline checked only before each evaluation), 2455 (F1's only deadline check is at its start), 2468 (WATCH_F1_MIN 240), 2551 (A3 model call), 2557 with 221 (own audit up to 900 s), then the paper records
```

Fails when:
```text
(a) With the raised profile (--solve-budget 220 --morris-r 4 --backbone-evals 24, expected over 300 min on a large case), a search-only --deadline-min of about 315 or less leaves the search under 300 min. It then stops with exit 6: no F1, no F2, no A3, level at most L3, record check FAIL, and by F4 no resume. (b) When the budget ends just before the wall deadline, F1's cold verification starts (start check only) and then A3 runs, run_search's own audit (up to 900 s) runs and paper_summary.json is written. None of this is bounded by the wall deadline. A single evaluation may itself overrun the deadline by 2*eval_timeout_s + restart_limit*540 s (about 29 min at the workbook's 60 s and 3 restarts). The chain kills the tree 300 s after the deadline, so paper_summary.json and the front can be missing. WATCH_F1_MIN has no effect under the chain.
```

Chain does:
```text
run_child times out, end_child_tree kills run_search (HYSYS is left to the census), and the stage records timed_out with a stop record. level.json drops (L3 needs paper_summary.json), and F4 applies.
```

Exercised by a development run:
```text
no
```

Who can test:
```text
- A-S1
- C-R
- Haochen
- advising session
```

Test or action:
```text
Haochen and the advising session set the search-only line's --deadline-min from a measured time: the search at 220/4/24 on the largest development case, plus F1 (front points x evaluation time), plus A3, plus 15 min of run_search's own audit, plus margin. C-R can measure on cs4 through the chain with --kind development --stop-after search, where the cap is 240, so the measurement must read paper_summary.json wall_s and the F1 time. A-S1 judges whether GRACE_S should cover run_search's post-deadline work for search-only.
```

Cost if missed:
```text
stops the attempt after HYSYS time
```

Confidence:
```text
medium
```

Refuter's verdict (confirmed):
```text
yes
```

Refuter's reason:
```text
Partly confirmed. Part (b) holds: the deadline is checked only before each evaluation and before F1 starts. Once F1 has started, it, A3 and the audit (AUDIT_LIMIT_S 900) are not bounded by the wall deadline, while the chain's outer limit is deadline + GRACE_S 300 s. This also holds for a full test chain and for a development --stop-after search, not only for --search-only. Part (a) is conditional: it fails only if the search-only --deadline-min is set too low, and C-R is already sizing that deadline at about 599+ min (C-R.md:99). The overrun figure is right: 2*60 + 3*540 s is about 29 min plus waits. No chain search has run with HYSYS (C-R.md:101).
```

Refuter's evidence:
```text
run_search.py:2224-2227 'if wall() >= deadline_at' before each evaluate; :2455 F1's start check only; :2468 watch.arm(60*(WATCH_F1_MIN + overrun_min)); :230 WATCH_F1_MIN = 240.0; :236 SESSION_LIMITS_S = (300,120,90,30); :221 AUDIT_LIMIT_S = 900.0. run_case.py:2347 outer = deadline_s + GRACE_S; :372 GRACE_S = 300.0.
```

### F6: the pool of 40 model calls binds harder on larger flowsheets

Title (as the finder wrote it):
```text
The loop's limit of 40 model calls binds harder on a test with more parts than cs4, and the set_cap fault is in the build
```

Where:
```text
sketch2sim/optim/spec_loop/free_rounds.py:65 (CALL_LIMIT = 40), 71-86 (limit = min(fill + calls_per_part*parts, 40)), 567; sketch2sim/optim/spec_loop/defaults.csv:18 (CALLS_PER_PART 13, '2 + 13 x 3 = 41'); tools/sprint/run_case.py:480 (exit 12 limit_reached)
```

Fails when:
```text
The pool is one per run and capped at 40. cs4's order of 3 parts already reaches 41, so the cap binds. A test whose order has 4 or more parts (columns, recycles, reactions) gets about 9 calls or fewer per part, against 13 for cs4. At 6da4cf3 a builder that repeats set_cap on a column in the free rounds writes the cap and runs nothing, which spent the 40 calls in tonight's separation run. A test attempt built from 6da4cf3, or any build without B-S1's fix, can hit 'call limit: 40 of 40'.
```

Chain does:
```text
spec_loop exits 12 (limit_reached). The chain stops with exit 4 after fork, basis and d0 have used their HYSYS time. The attempt ends at level L1.
```

Exercised by a development run:
```text
yes
```

Who can test:
```text
- B-S1
- C-R
- Haochen
```

Test or action:
```text
B-S1's fix (the record of a part's earlier actions; set_cap on columns) must be in the tag commit, and C-R confirms it on the separation section and on whole cs4 by reading loop_result.json's call use per part. Haochen decides before the tag whether the cap of 40 (RULES.md section 9, '40 until that number is raised') stays for tests whose order has more parts than cs4's. The custodian can answer yes or no to 'does the test's drawing have more than three columns, recycles or reactors' without giving values.
```

Cost if missed:
```text
stops the attempt after HYSYS time
```

Confidence:
```text
high
```

Refuter's verdict (confirmed):
```text
yes
```

Refuter's reason:
```text
Confirmed as a known limit that a development run has already hit, so it is not first-attempt-only. The pool is min(fill + calls_per_part*parts, 40) for each run of stage loop, and cs4's 2 + 13*3 = 41 already meets the cap. An order of 4 parts gives about 9.5 calls per part. The set_cap fault is the one named in amendment 67 (head d43df799), which ended tonight's run at its 40th call.
```

Refuter's evidence:
```text
free_rounds.py:65 CALL_LIMIT = 40; :71-89 'limit': min(form, cap); :564-565 'call limit: ... of ... model calls used'. defaults.csv CALLS_PER_PART 13 '(2 + 13 x 3 = 41)'. run_case.py:480 12: "limit_reached".
```

### F7: a test's plain base re-reads the absolute drawing path in the search

Title (as the finder wrote it):
```text
Plain base of kind test: the absolute image path is read again by the search, while the chain compares only hashes
```

Where:
```text
sketch2sim/optim/plain_base.py:1231-1240 (export: test image stored as str(image.resolve())), 748-756 (check of the image record), 927-946 (image_path and check_image use the absolute path for a test), 679-685 and 1360 (label None for a closed-book test); sketch2sim/optim/run_search.py:1734-1738; tools/sprint/run_case.py:1976-1979 (search-only compares the flags' files by SHA-256 only)
```

Fails when:
```text
Between the base-case command and the search-only command, the drawing is moved, renamed, or re-copied by the custodian. Or the search-only line names a copy with the same bytes at another path, or runs on another machine. check_search_only passes because the hashes match, but run_search opens the absolute path stored in plain_base.json and refuses with 'the image ... is not a file' (exit 7, base_refused). These test-kind branches of plain_base (absolute path, label None) have never run outside stand-in tests: development images are stored relative to FORK.
```

Chain does:
```text
The search stage ends with exit 7 (base_refused) before HYSYS, and by F4 the attempt's search is used up.
```

Exercised by a development run:
```text
no
```

Who can test:
```text
- B-S1
- A-S1
- C-R
- custodian
```

Test or action:
```text
B-S1 or C-R runs 'python -m sketch2sim.optim.plain_base export-chain --kind test' and then 'plain_base check' on a copy of a finished development run folder (no HYSYS), and A-S1 runs run_search's plain-base and image checks on it. The custodian's procedure must keep each test's drawing at one fixed absolute path, unchanged, from attempt start until the search-only command ends.
```

Cost if missed:
```text
stops the attempt before HYSYS
```

Confidence:
```text
medium
```

Refuter's verdict (confirmed):
```text
yes
```

Refuter's reason:
```text
Confirmed, with corrected line labels. The export stores str(image.resolve()) for a test (plain_base.py:927-940). Lines 1226-1238 are the index check that a test path must be absolute, and image_path/check_image (745-756) open that absolute path for a test. check_search_only compares only the SHA-256 of the files the flags name (run_case.py:1976-1979). A drawing moved after the base-case command therefore passes the chain's check and is then refused by run_search with exit 7. The test-kind branch has never run on real files.
```

Refuter's evidence:
```text
plain_base.py:938-940 'else: image_text = str(image.resolve())'; :747-748 'if self.kind == "test": return Path(path)'; :755-756 'the image {path} is not a file'. run_search.py:1734-1738 check_image raises _Refused(EXIT_BASE, ...); :152 EXIT_BASE = 7.
```

### F8: costing coverage of unit types is checked only inside the search

Title (as the finder wrote it):
```text
Costing coverage of the test's unit types is only checked inside the search
```

Where:
```text
sketch2sim/optim/run_search.py:2072-2079 (ObjectiveMissing before any solve, exit 5), 2236-2242 and 167-168 (TooManyUnsized after at least 10 rows if more than 1 in 10 unsized, exit 8); sketch2sim/optim/sizing.py:341, 415, 760-761 (cs4-scoped costing paths)
```

Fails when:
```text
The test's accepted base holds a unit type, or a unit/objective combination, that the screening costing cannot price. Then run_search refuses with ObjectiveMissing before any solve, or stops after 10 or more rows with TooManyUnsized. The development cases are costed by construction. A test with units outside cs4's set meets this first in the search, after the whole base-case attempt.
```

Chain does:
```text
The search stage exits 5 (error_exit) or 8 (too_many_uncosted). The stop record is written, and by F4 the folder cannot be searched again.
```

Exercised by a development run:
```text
partly
```

Who can test:
```text
- A-S2
- C-R
- custodian
```

Test or action:
```text
A-S2 lists the HYSYS unit types and sizes the screening costing prices in general scope. C-R runs a stand-in case with common units outside cs4 (pump, compressor, flash, reactor, heat exchanger) through accept, export, dry_run and a short search (--solve-budget 12) to see that no ObjectiveMissing appears. The custodian answers yes or no to 'does each test hold only unit types on A-S2's list'.
```

Cost if missed:
```text
stops the attempt after HYSYS time
```

Confidence:
```text
medium
```

Refuter's verdict (confirmed):
```text
yes
```

Refuter's reason:
```text
Confirmed as to where the check happens. No stage before search builds the cost engine: plain_base and run_case contain no costing or missing_by_objective check. ObjectiveMissing (exit 5) is raised in run_search before any solve, and TooManyUnsized (an AskHaochen, exit 8) after 10 or more rows. The cited sizing.py lines are cs4-scoped branches; they do not by themselves prove a gap for other units, and I did not check the generic costing path's coverage.
```

Refuter's evidence:
```text
run_search.py:2072-2079 engine.missing_by_objective leads to 'ObjectiveMissing before any solve', EXIT_ERROR (= 5, line 150); :2236-2241 TooManyUnsized with SIZING_STOP_MIN_ROWS 10 and SIZING_STOP_SHARE 0.1 (lines 167-168); :153 EXIT_ASK = 8. sizing.py:341 and :415 'if scope == "cs4"'; :760-761 cs4_full_study and cs4 scope.
```

### F9: workbook rules enforced only by record_check and run_search

Title (as the finder wrote it):
```text
Workbook rules that only record_check enforces, plus optimizer ranges that run_search enforces in the search
```

Where:
```text
sketch2sim/optim/record_check.py:1519-1525 (keys equal to the case label or a unit tag), 1552-1573 (rows of a scope other than the general one, R50); sketch2sim/optim/run_search.py:548-555 (--optimizer value outside the workbook row's range: exit 2); tools/sprint/run_case.py:2797-2799 (stage checks only test that the workbook loads, check 7)
```

Fails when:
```text
The custodian's test workbook has scope rows other than the general scope, for example copied from a cs4 workbook with scope cs4, or an item/scope key equal to the test label or a unit tag of its drawing. The record check then fails after the run. Or its optimizer rows' min/max exclude the chain's values: hv_window 1000 from SEARCH_FIXED (the template's range is exactly 1 to 1000), morris_r 4 (template 2-100) or backbone_evals_per_run 24 (template 5-1000). run_search then refuses with exit 2 at the start of the search-only command, which by F4 uses up the search.
```

Chain does:
```text
Stage checks pass. The search stage refuses (exit 2, inputs_refused) before HYSYS, or record_check fails afterwards.
```

Exercised by a development run:
```text
partly
```

Who can test:
```text
- custodian
- A-S1
```

Test or action:
```text
Before the tag, the custodian checks each test workbook for yes or no on four points: (1) every scope cell is the general scope (settings.capex_inputs.GENERIC_SCOPE); (2) no key cell equals the test label or a unit tag of the drawing; (3) the optimizer rows' min/max hold hv_window 1000, morris_r 4, backbone_evals_per_run 24 and the line's solve_budget; (4) the workbook is the template unchanged in those rows.
```

Cost if missed:
```text
stops the attempt after HYSYS time
```

Confidence:
```text
medium
```

Refuter's verdict (confirmed):
```text
yes
```

Refuter's reason:
```text
Confirmed, and conditional on a test workbook that differs from the template. --morris-r and --backbone-evals go through _optimizer_override, so all three values are range-checked (exit 2), and the template's rows do hold them: hv_window 1..1000, morris_r 2..100, backbone_evals_per_run 5..1000. The scope and key rules (R50) exist only in record_check, which no test level uses. Stage checks test only that the workbook loads.
```

Refuter's evidence:
```text
run_search.py:545-555 'lies outside the workbook row's range' leads to EXIT_SETTINGS; :2784-2785 morris_r and backbone_evals_per_run are passed as optimizer overrides. Template optim_settings.xlsx rows: 'hv_window | 30 | ... | 1 | 1 | 1000', 'morris_r | 10 | ... | 2 | 100', 'backbone_evals_per_run | 30 | ... | 5 | 1000'. record_check.py:1517-1525 and :1552-1573. run_case.py:2793-2795 'check 7: the settings workbook does not load'.
```

### F10: the answer checks can run on test files through the development kind

Title (as the finder wrote it):
```text
The answer checks, B-S1's loader and the workbook check can be run on the test files without HYSYS, through the development kind
```

Where:
```text
tools/sprint/run_case.py:2107-2122 (planned_stages: --stop-after checks gives no stage), 2125-2141 (least deadline 5 + 15 = 20), 2770-2805 (answer_check.txt is computed and written independently of freeze_check), 573-585 and 1088-1121 (content rules a test sheet meets first: temperature only 'C'; pressure kPa/bar/MPa; flow kmol/h, kg/h, t/h; product purity on a mole basis; flow and composition only on feed streams)
```

Fails when:
```text
Point 7 holds for --kind test. However, 'run_case.py --kind development --stop-after checks' on the test files runs the workbook check, the loader ask, the loader and checks 1 to 8, and writes answer_check.txt with pass or FAILED. It starts no HYSYS and calls no model (agents off by default). freeze_check.txt will read FAILED, because the development branch wants drawing.json, but that does not affect answer_check.txt. A test sheet from a drawing printed in other units (degF, K, atm, psia, lbmol/h) or with mass-basis purity fails these content rules at attempt 1.
```

Chain does:
```text
With --kind test, a failed content rule ends the attempt at stage checks (exit 3) and uses up a<N>. With the development dry check, nothing is used up.
```

Exercised by a development run:
```text
yes
```

Who can test:
```text
- custodian
- Haochen
```

Test or action:
```text
With Haochen's word, the custodian runs from the repository root: run_case.py --kind development --stop-after checks --case <label> with the test's four files, a new run folder outside the repo's bench paths, a marker named HYSYS_IN_USE_<x>.md and --deadline-min 30. The custodian reports only the result lines of answer_check.txt (pass or FAILED, with problem codes but no values). Haochen decides whether a development-kind record of a test label is acceptable. The run also runs the no-cs4 audit child and writes prompt_audit.txt, both without a model.
```

Cost if missed:
```text
stops the attempt before HYSYS
```

Confidence:
```text
high
```

Refuter's verdict (confirmed):
```text
yes
```

Refuter's reason:
```text
Confirmed. --stop-after checks is allowed for development (STOP_AFTER = STAGES[:-1]), planned_stages returns [] for it, and the least deadline is 5 + 15 = 20. answer_problems takes no kind argument. answer_check.txt is written whatever freeze_check returns, and the development freeze branch fails without a drawing.json. The content rules are as listed (UNITS; purity basis mole; flow and composition only on feed streams).
```

Refuter's evidence:
```text
run_case.py:2107-2123 'elif last == "checks": run = []'; :2125-2140 least_deadline_min; :1068 def answer_problems(sheet, source, source_sha256, case); :2775-2805 answer_check.txt written independently; :985-993 development branch 'drawing.json beside the source sheet: missing ... FAILED'; :573-585 UNITS; :1089-1090 purity basis mole; :1119-1121 flow/composition feed only.
```

### F11: a reactions file needs its own hash row above the table

Title (as the finder wrote it):
```text
A reactions file for a test needs its own hash row above 'Development cases'
```

Where:
```text
tools/sprint/run_case.py:915-929 (input_files includes reactions), 980-990 (every file other than image and workbook must be found above 'Development cases'), 1922-1925 (format s2s-reactions-1); sketch2sim/optim/record_check.py:803-804 (SHEET_INPUTS includes reactions)
```

Fails when:
```text
A test passes --reactions, but the SHA-256 of reactions.json is not entered on the page above 'Development cases'. Or the file's format key is not s2s-reactions-1. The first fails the freeze check (exit 3). The second is refused at argument checks (exit 2, no folder made).
```

Chain does:
```text
Exit 3 uses up a<N>. Exit 2 makes no folder.
```

Exercised by a development run:
```text
partly
```

Who can test:
```text
- custodian
- advising session
```

Test or action:
```text
The custodian confirms, yes or no, whether either test uses reactions.json and, if so, that its SHA-256 row stands above 'Development cases' under a heading without a label. The advising session's count script can confirm the number of hash rows.
```

Cost if missed:
```text
stops the attempt before HYSYS
```

Confidence:
```text
medium
```

Refuter's verdict (confirmed):
```text
yes
```

Refuter's reason:
```text
Confirmed. input_files adds reactions when given. In the test branch of freeze_check every file other than image and workbook must be found somewhere in the text above 'Development cases'. A file whose format is not s2s-reactions-1 is refused at the argument checks, before any folder is made.
```

Refuter's evidence:
```text
run_case.py:923-924 files["reactions"] = args.reactions; :984-988 'found, place = digest in region.lower(), "above 'Development cases'"'; :1922-1925 'reactions.get("format") != "s2s-reactions-1"' raises Refused.
```

### F12: a refusal at the argument checks makes no attempt folder

Title (as the finder wrote it):
```text
A refusal at the argument checks makes no attempt folder; only stage checks and later stages use a<N> up
```

Where:
```text
tools/sprint/run_case.py:2813-2819 (check_arguments, and its exit 2 return, come before folder.mkdir), 1857-1951 (everything refused with exit 2: label, marker name, deadline, test flags, files, JSON objects, reactions format, a non-empty run folder, bench list, input paths, search-only conditions), 1930 (an existing empty folder is accepted)
```

Fails when:
```text
This sharpens point 13. After exit 2, the folder a<N> does not exist (or stays empty), so the same a<N> can be given again. After exit 3 (freeze or answer check) or any stage, the folder holds files and is refused. For --search-only, exit 2 leaves the attempt's folder untouched; every later stop uses up the search (F4).
```

Chain does:
```text
Exit 2 with 'refused: ...' on stderr and no run folder.
```

Exercised by a development run:
```text
yes
```

Who can test:
```text
- advising session
- Haochen
```

Test or action:
```text
Haochen states the counting rule using the exit codes: exit 2 is no attempt, exit 3 and later are an attempt, or as he decides. The rule should be written into the custodian's procedure before the tag.
```

Cost if missed:
```text
minor
```

Confidence:
```text
high
```

Refuter's verdict (confirmed):
```text
yes
```

Refuter's reason:
```text
Confirmed. check_arguments runs, and returns EXIT['refused'] on Refused, before folder.mkdir. An existing empty run folder is accepted, so the same a<N> can be given again after an exit 2. A --search-only exit 2 writes nothing into the attempt's folder.
```

Refuter's evidence:
```text
run_case.py:2813-2819 'check_arguments(args, hooks) ... return EXIT["refused"]' then 'folder.mkdir(parents=True, exist_ok=True)'; :1929-1930 refuses only when 'args.run_folder.exists() and (not ... is_dir() or any(args.run_folder.iterdir()))'.
```

What the finder of this part did not cover (its own list, not a field of the point above):
```text
- tools/paper/audit_no_cs4.py and audit_open_book.py were not opened (a folder named paper is off limits). It is unknown whether the no-cs4 audit can flag tokens of a test's own process, and whether it reads the renamed audit/attempt_no_cs4_audit.json in a search-only folder.
- FREEZE.md was not read; the literal test lines and the search-only line's --deadline-min are unknown, so F5's threshold is stated against the expected search time only.
- Not traced to the end: spec_loop's fork, d0 and loop internals, acceptance.py and the reviewer, for any test-only path beyond the case label. The fork pipeline runs from the main checkout's working tree (spec_loop/__main__.py:803-812), not the tag commit; this was noted but not followed.
- prompt_audit: in search-only, the audit also reads the search agents' prompts (run_case.py:1566-1572). Whether base reads in A1-A4 prompts produce hits against test sheet values is not checked. The audit does not gate the exit code.
- In search-only, stage_audit.out.txt and stage_audit.err.txt are overwritten (they are not in KEPT_AS, run_case.py:428-433). This is minor and not listed.
- Whether any development chain run has passed record_check at 6da4cf3 is not known; F1 suggests item 1 fails for every chain search.
- The image formats accepted by the fork pipeline: it uses PIL (sketch2sim/agents/descriptor_agent.py:27-41), so a PDF drawing would fail. This was not checked further.
```

## Operations and environment (E1 to E14)

### E1: commit, tag and clean tree are recorded but never checked

Title (as the finder wrote it):
```text
Commit, tag and clean tree are recorded but never checked by the first command; the main checkouts of B and C are build checkouts until the switch at the tag
```

Where:
```text
tools/sprint/run_case.py@6da4cf3:958-965 (freeze_check writes commit and 'git status --porcelain' only), 932-944 (freeze_page: with no local refs/tags/test-freeze it reads the working tree's FREEZE.md), 2684-2685 (command_record); RULES.md:153 ('A test attempt runs from the tag or from a fix commit'), 163-165; START_PROMPTS.md:32 (B-S1) and :59 (C-R) switch the main checkout to test-freeze only 'from the tag on (the advising session tells you)'; RULES.md:105 (B-S1's helper sessions work 'in B-S1's folder'); reader prompts START_PROMPTS.md:322 and :340 check only hashes and a rehearsal, not the commit
```

Fails when:
```text
Haochen starts attempt 1 before B-S1 or C-R has run 'git switch --detach test-freeze' in the main checkout, or B-S1's helper sessions left uncommitted edits to tracked files there (git switch --detach carries non-conflicting edits into the detached tree), or the tag is not yet fetched on the test machine (then freeze_check reads the working tree's page, which may lack the last rows and fail the check with exit 3, burning a<N>)
```

Chain does:
```text
Runs whatever HEAD and working tree the main checkout holds; it writes the commit and git status into freeze_check.txt and run_case_command.json and goes on. plain_base.code_identity (plain_base.py:244-266, --untracked-files=no) only marks code_dirty in the launcher record. The attempt then counts, from the wrong code
```

Exercised by a development run:
```text
partly
```

Who can test:
```text
- Haochen
- advising session
- B-S1
- C-R
```

Test or action:
```text
Immediately before each of the two commands, on the test machine: git -C C:\work\Sketch2Simulation_FYR_fork rev-parse HEAD 'test-freeze^{commit}' (two equal ids); git -C C:\work\Sketch2Simulation_FYR_fork status --porcelain (expected exactly one line: '?? tools/hysys_probes/results/probe16_cs4_oracle.hsc'); git -C C:\work\Sketch2Simulation_FYR_fork worktree list (main checkout shows '(detached HEAD)'). Add these three lines to Haochen's start list (TIMELINE.md section 7, row 'After the tag'). The advising session confirms in B-S1's and C-R's notes that the switch is done and that no helper session still edits in the main checkout of B
```

Cost if missed:
```text
wrong but silent
```

Confidence:
```text
high
```

Refuter's verdict (confirmed):
```text
yes
```

Refuter's reason:
```text
The code is as claimed. freeze_check (run_case.py:958-965) only writes `rev-parse HEAD` and `status --porcelain`, and nothing in the first command compares HEAD with test-freeze. The one commit comparison is check_search_only:1975, and it only compares the search with the attempt. C-R's detached main-checkout runs cover the form only partly. Correction: the 'tag not fetched' branch is minor. The readers run `git fetch --tags` (START_PROMPTS.md:322/340), and switching to the tag needs it locally. When the checkout is detached at the tag, its working-tree FREEZE.md is the tag's page. The real risk is a wrong HEAD or a dirty tree.
```

Refuter's evidence:
```text
run_case.py@6da4cf3:961-963 'commit: {git([rev-parse, HEAD])}', 'git status --porcelain:'; 936-944 freeze_page falls back to REPO/FREEZE_MD; 1975 'the attempt ran at another commit' (search-only only); plain_base.py:256-267 code_identity --untracked-files=no only returns a dirty flag; START_PROMPTS.md:32/59 switch 'From the tag test-freeze on'; RULES.md:153, 163-165.
```

### E2: no other HYSYS on the test machine during the whole test

Title (as the finder wrote it):
```text
The machine must stay free of every other HYSYS from the first stage of the attempt to the end of --search-only; the chain holds no marker between stages or between its two commands
```

Where:
```text
tools/sprint/run_case.py@6da4cf3:81-83 ('the chain itself holds no marker'), 2425-2433 (before every HYSYS stage: any HYSYS_IN_USE_*.md in the marker's folder, or any AspenHysys.exe in the census, gives exit 5 and a stop record); START_PROMPTS.md:34 (B-S1 starts every whole-cs4 run on B, watching markers only), :61 ('Machine C's HYSYS is yours alone ... you wait for no other stream'); TIMELINE.md:87 (B: 'then the tag ...; then whole cs4'), :111-112 (C: test 2 Sat 00:00, Oracle 3 through the tagged chain Sat 12:00); C-R.md (origin/sprint/c-r-rehearsal):1477 (a test attempt takes about 11 to 17 h; test 2 ends about Sat 11:40 to 16:50); 6_PROMPTS_extra_laptop_C.md:29 (the suite runner waits only for HYSYS_IN_USE_C-R.md); 5_PROMPTS_later.md:20 (Haochen checks component names by hand in the HYSYS component list)
```

Fails when:
```text
During stage basis (up to 30 min, no HYSYS, no marker), during export or dry_run, or between the attempt and --search-only, another session's light gate sees no marker and starts HYSYS (B-S1's whole cs4 on B, C-R's Oracle 3 or other run on C), or Haochen leaves a HYSYS open by hand, or an orphan AspenHysys.exe remains from a crashed development run
```

Chain does:
```text
The next HYSYS stage (d0, loop, accept or search) refuses: exit 5, a status line and stop_record_public.json with error class hysys_running or marker_present. By RULES.md 2.1 (L0: 'stopped at a named stage') this is an attempt. The suite runner's 40-minute pytest also runs beside a test on C, because the test's marker is not HYSYS_IN_USE_C-R.md (CPU load only)
```

Exercised by a development run:
```text
no
```

Who can test:
```text
- advising session
- Haochen
- B-S1
- C-R
```

Test or action:
```text
The advising session writes a hold, by amendment: no HYSYS start by B-S1, C-R or any other session on the test machine from the start of the attempt's command to the end of its --search-only, and no suite round on C while a test's folder has no 'audit' line after 'search' in status.jsonl. Haochen, before each command: Get-Process AspenHysys -ErrorAction SilentlyContinue (empty). Dry: C-R starts a development chain run and checks that its own light gate would start during the chain's basis stage. If it would, the hold is the only protection
```

Cost if missed:
```text
stops the attempt after HYSYS time
```

Confidence:
```text
high
```

Refuter's verdict (confirmed):
```text
yes
```

Refuter's reason:
```text
Confirmed. The chain holds no marker of its own. Before each HYSYS stage (fork, d0, loop, accept, search) it refuses with exit 5 and a stop record if any HYSYS_IN_USE_*.md is in the marker's folder or the census sees any AspenHysys.exe (may_start: nothing running). Basis (cap 30 min), export and dry_run run without HYSYS, and so does the gap between the two commands. Nothing then stops another session's gate from starting. C's suite runner waits only for HYSYS_IN_USE_C-R.md, while C-R's proposed test marker is HYSYS_IN_USE_test.md (C-R.md:903).
```

Refuter's evidence:
```text
run_case.py@6da4cf3:81-83; 322 HYSYS_STAGES=(fork,d0,loop,accept,search); 361 basis 30.0; 2425-2433 marker_present / hysys_running -> EXIT['hysys_start']=5; processes.py:194-196 may_start; 6_PROMPTS_extra_laptop_C.md:29; C-R.md:1477 '11 to 17 h'.
```

### E3: --search-only can run once per attempt folder

Title (as the finder wrote it):
```text
--search-only can run once per attempt folder: any stop after its argument checks loses the attempt's search for good
```

Where:
```text
tools/sprint/run_case.py@6da4cf3:2818-2823 (with --search-only, run_case_command_search.json is written before any stage), 2425-2433 (marker or HYSYS refusal writes a 'search' status line and a stop record), 1967-1968 ('already holds a search command'), 1984-1985 ('already holds a search'), 1986-1987 ('holds a stop record')
```

Fails when:
```text
The search command gets past check_arguments and then stops before or at its start: a marker in the marker's folder, any AspenHysys.exe running, a failed census, a pin that cannot be read (ChainError, 'child_not_started'), a run_search refusal (a sibling marker, known point 12; S2S_LLM_TIMEOUT; plain base check). The plain base check fails if anyone opened base\*.hsc in HYSYS between the commands and it was saved or changed (run_search.py@6da4cf3:1733-1736 calls pb.check_folder)
```

Chain does:
```text
Any second --search-only on that folder is refused (exit 2) by three separate checks. The base-case attempt can no longer reach L3 or L4, and only a new attempt folder a<N+1> remains, at the cost of an attempt
```

Exercised by a development run:
```text
no
```

Who can test:
```text
- C-R
- advising session
- Haochen
```

Test or action:
```text
C-R adds a stand-in test to tests/optim/test_run_case.py: a finished attempt, then --search-only with a marker present, then a second --search-only, which is refused. The advising session writes beside the literal lines that the search line is started once, only after the checks of E2 and E5, and that nobody opens or copies anything under the attempt's base\ before it. If a retry path is wanted, C-R proposes one (for example, no SEARCH_RECORD and no stop record when the stage refused before starting its child)
```

Cost if missed:
```text
stops the attempt after HYSYS time
```

Confidence:
```text
high
```

Refuter's verdict (confirmed):
```text
yes
```

Refuter's reason:
```text
Confirmed. With --search-only, main writes run_case_command_search.json (2818-2821) before any stage. A refusal at the stage (marker, census, child_not_started, run_search exit) writes a 'search' status line and a stop record. Each of 1967-1968, 1984-1985 and 1986-1987 then refuses a second --search-only. Correction: a refusal inside check_arguments (for example a missing --image) writes nothing, so the search can be retried after one. Also, the S2S_LLM_TIMEOUT cause is largely gone: eeff7b9 is in 6da4cf3, so the chain sets the search's client limit from the pin.
```

Refuter's evidence:
```text
run_case.py@6da4cf3:2816-2821; 1967 'already holds a search command'; 1984 'already holds a search'; 1986 'holds a stop record'; 2466-2470 stop on a nonzero child exit; run_search.py:1729-1736 foreign_markers then pb.check_folder/check_image; run_case.py:332-339, 380 CLIENT_TIMEOUT_AGENTS includes search.
```

### E4: the chain's stage search and --search-only never ran on HYSYS

Title (as the finder wrote it):
```text
The chain's own stage search and the --search-only mode have never run on HYSYS on any machine
```

Where:
```text
tools/sprint/run_case.py@6da4cf3:2068-2093 (child_command 'search': search/<run_id> nesting, --stream from the marker name, SEARCH_FIXED), 2353-2374 (client limit read from the pin in a child), 2478-2491 (resume_attempt renames the attempt's level.json and audit files); REHEARSALS.md (origin/sprint/c-r-rehearsal):11-14 (all rows --stop-after fork or dry_run); B-S1.md:1460-1462 (chain runs --stop-after dry_run); TIMELINE.md:94 and AMENDMENTS.md 62.3 (NG3 evaluation and C-R's timing search start run_search directly, not through run_case)
```

Fails when:
```text
In a test's search line: a fault in the chain-side wiring that only a real child shows (paths of the nested search folder, the pin reader's child on that machine, the stream name 'test', resume_attempt with real files, use_beside_limits and level.json rewritten over a real attempt)
```

Chain does:
```text
The test's search is the first real run of this code path. A fault stops the search after the base-case attempt's hours, and E3 makes it final for that folder
```

Exercised by a development run:
```text
no
```

Who can test:
```text
- C-R
- B-S1
- advising session
```

Test or action:
```text
Before the tag, C-R on machine C, from the candidate commit, detached main checkout: Oracle 3's Friday line into runs\c_oracle3_4 (--kind development --fork-from ... --stop-after dry_run), then the same line with --search-only in place of --stop-after and without --fork-from. check_search_only leaves fork_from out of its comparison (run_case.py:1983-1985), so this is allowed. Use a small --solve-budget. B-S1 does the same once on machine B on the section, from the main checkout (not from C:\work\wt_b_runs)
```

Cost if missed:
```text
stops the attempt after HYSYS time
```

Confidence:
```text
high
```

Refuter's verdict (confirmed):
```text
yes
```

Refuter's reason:
```text
Confirmed. All 4 REHEARSALS.md rows stop at fork or dry_run. B-S1's chain runs use --stop-after dry_run, and its evaluations start run_search directly (B-S1.md:1461). C-R's own risk table says 'C-R has run no search' (C-R.md:999). The search branch of child_command (2068-2093), the search/<run_id> nesting (2436-2437) and resume_attempt (2478-2491) have run only under stand-in tests. The proposed development rehearsal is allowed: check_search_only leaves fork_from out of its comparison (1979) and refuses --fork-from only on the search line.
```

Refuter's evidence:
```text
REHEARSALS.md rows 1-4 '--stop-after fork' / '--stop-after dry_run'; C-R.md:999 'no (C-R has run no search)'; run_case.py@6da4cf3:1957-1958, 1978-1980 'if name != "fork_from"'.
```

### E5: a sibling marker stops stage accept of the first command

Title (as the finder wrote it):
```text
A marker in any sibling logs\notes_* folder also stops stage accept of the FIRST command, after fork, d0 and loop have run (this corrects known point 12)
```

Where:
```text
sketch2sim/optim/acceptance.py@6da4cf3:1928-1937 (rs.LightGate(...).foreign_markers() then refuse); sketch2sim/optim/run_search.py@6da4cf3:641-650 (foreign_markers reads the marker's folder and every notes_* sibling), 493-495 (default marker logs\notes_A\HYSYS_IN_USE_A-S1.md when --marker is omitted, on any machine); tools/sprint/run_case.py@6da4cf3:2283-2285 and spec_loop/__main__.py@6da4cf3:455-458 (these check only the marker's own folder); C-R.md:889 (the ES22 lines carry --marker logs\notes_B\...)
```

Fails when:
```text
A stale HYSYS_IN_USE_*.md lies in another notes folder of the test machine's main checkout. Examples: a run_search started without --marker on B or C, which writes into logs\notes_A; a marker kept after 'HYSYS LEFT BEHIND'. Or test 1 moves to machine C with the literal --marker in logs\notes_B, which makes C-R's notes_C a sibling
```

Chain does:
```text
The chain's and spec_loop's checks pass, fork, d0 and loop run (hours), and then accept exits 2 'light gate: ... another run holds HYSYS'. Stage accept stops and the attempt ends at about L1
```

Exercised by a development run:
```text
no
```

Who can test:
```text
- Haochen
- advising session
```

Test or action:
```text
Before each command: Get-ChildItem C:\work\Sketch2Simulation_FYR_fork\logs -Recurse -Filter 'HYSYS_IN_USE_*.md' (empty). The --marker folder must be the running machine's own (notes_B on B, notes_C on C). The advising session corrects the text of known point 12 and the literal lines if test 1 moves
```

Cost if missed:
```text
stops the attempt after HYSYS time
```

Confidence:
```text
high
```

Refuter's verdict (confirmed):
```text
yes
```

Refuter's reason:
```text
Confirmed. acceptance.py builds rs.LightGate and refuses on foreign_markers(), which reads the marker's folder and every notes_* sibling (run_search.py:641-650). The chain's own check (run_case.py:2283-2285) and spec_loop's gate (455-458) look only at the marker's own folder. A stale marker in a sibling notes folder therefore passes the chain's checks for fork, d0 and loop, and stops accept with exit 2. run_search's default marker is logs\notes_A\HYSYS_IN_USE_A-S1.md (493-495), so a launcher run without --marker on B or C writes into notes_A. No development run has met a sibling marker.
```

Refuter's evidence:
```text
acceptance.py@6da4cf3:1928-1937 'light gate: ... another run holds HYSYS'; run_search.py:641-650 'folder.parent.glob("notes_*")'; run_case.py:2283-2285 'folder.glob("HYSYS_IN_USE_*.md")'; spec_loop/__main__.py:455-458.
```

### E6: the test lines set no environment variables

Title (as the finder wrote it):
```text
The test lines carry no environment variables, unlike every live development run on B and C: the model names and the fork's and loop's client limit come from .env or the defaults
```

Where:
```text
B-S1.md (origin/sprint/b-s1-spec-loop):1463-1469 and 1574 (live runs 'with S2S_OPTIM_LIVE_LLM=1 and the six model variables', some with S2S_LLM_TIMEOUT=600, set in the command line); C-R.md:150 (the run line's six model variables); C-R.md:889-907 (the proposed test lines set none); sketch2sim/config.py@6da4cf3:130-131 (.env from the cwd and the checkout; existing variables win), 181-199 (defaults gpt-6.2-astra), 205-210 (S2S_LLM_TIMEOUT default 3600 'at reasoning effort max'); sketch2sim/llm.py@6da4cf3:778-795 (a background call is cancelled at the limit); tools/sprint/run_case.py@6da4cf3:329-339, 374-380 (the chain sets S2S_LLM_TIMEOUT only for basis, the reviewer and a live search; fork and loop keep the session's); sketch2sim/optim/agents/_harness.py@6da4cf3:251-262 (configured_model: more than one model id across roles raises PinMismatch)
```

Fails when:
```text
(a) The main checkout's .env on B or C holds S2S_*_MODEL lines with another or older id, which every rehearsal masked by setting the variables in the shell. (b) S2S_LLM_TIMEOUT=600 is put into .env or the shell, following the old advice of known point 11. The fork's pipeline calls at effort max are then cancelled at 600 s
```

Chain does:
```text
(a) It silently runs another model, or mixed ids make the live agents fail with PinMismatch. (b) The fork stage fails and the attempt stops at fork
```

Exercised by a development run:
```text
no
```

Who can test:
```text
- Haochen
```

Test or action:
```text
Haochen himself (no session reads .env), on A, B and C: Select-String -Path C:\work\Sketch2Simulation_FYR_fork\.env -Pattern '^\s*S2S_' . Expected: no S2S_ model line, or all gpt-6.2-astra; no S2S_LLM_TIMEOUT; no S2S_OPTIM_LIVE_LLM. In the PowerShell window he will use: Get-ChildItem env:S2S_* (empty). After the attempt, the reader can name the model from model_pin.json without values of the case
```

Cost if missed:
```text
stops the attempt after HYSYS time
```

Confidence:
```text
medium
```

Refuter's verdict (confirmed):
```text
yes
```

Refuter's reason:
```text
Confirmed. config.py loads .env from the cwd and then from the checkout, and variables already set win (130-131). Model ids default to gpt-6.2-astra (181-199) and LLM_TIMEOUT to 3600 (210). Every development chain run sets the six model variables in its shell: B-S1.md:1420-1423 (command 1) and C-R.md:420/1086/1148. C-R's proposed test lines set none (C-R.md:889-907). configured_model raises PinMismatch on mixed ids (_harness.py:251-262). Point (b) applies only to fork and loop: since eeff7b9 (in 6da4cf3) the chain sets the client limit for basis, the reviewer and a live search from the pin.
```

Refuter's evidence:
```text
config.py@6da4cf3:130-131, 185-199, 210; _harness.py:251-262; run_case.py:332-339, 380; llm.py:780-795 cancel at LLM_TIMEOUT; B-S1.md:1574 (old key may not reach the 6.2 series).
```

### E7: the fork stage never ran on machine B; RAG cache missing there

Title (as the finder wrote it):
```text
The fork stage (tests cannot take --fork-from) has never run on machine B, and on C only twice on 2 Dec; the RAG embedding cache is absent where the fork never ran
```

Where:
```text
tools/sprint/run_case.py@6da4cf3:1883-1892 (--fork-from refused for a test); B-S1.md:1460-1462 (every B chain run used --fork-from, from C:\work\wt_b_runs), :1478 (B-S1's only fork build ran on machine A); REHEARSALS.md:11 and :13 (C: a411009 and 5da8789); sketch2sim/RAG/rag_components.py@6da4cf3:33, 148-166 (cache under sketch2sim\RAG\cache; on a miss it embeds the whole component list); .gitignore@6da4cf3:13 (cache git-ignored); spec_loop/__main__.py@6da4cf3:787-830 (the pipeline in a child, HYSYS started by the generated script). Machine A's main checkout holds sketch2sim\RAG\cache\embeddings_4ded28d79a64076284e92e45.npy
```

Fails when:
```text
Test 1's attempt 1 runs on B (or a test runs from a build whose fork wrapper changed since 5da8789): the first embedding build, the first HYSYS start from a generated script and the first executor run on that machine all happen inside the test
```

Chain does:
```text
A fault in the fork child is a stop at fork (up to 95 min cap) and counts as an attempt
```

Exercised by a development run:
```text
partly
```

Who can test:
```text
- Haochen
- B-S1
- C-R
```

Test or action:
```text
Haochen: Get-ChildItem C:\work\Sketch2Simulation_FYR_fork\sketch2sim\RAG\cache on B and C, and copy embeddings_4ded28d79a64076284e92e45.npy from A by hand where it is missing (a derived file of the shipped component list, no test data). On his word (paid calls): one development fork without --fork-from on the machine that runs test 1, from the tag commit, from the main checkout (for example --stop-after fork on a development drawing)
```

Cost if missed:
```text
stops the attempt after HYSYS time
```

Confidence:
```text
medium
```

Refuter's verdict (confirmed):
```text
yes
```

Refuter's reason:
```text
Partly right. A test refuses --fork-from (run_case.py:1883-1892). Every B chain run copied a fork (B-S1.md:1460/1462), B-S1's only fork build ran on machine A (B-S1.md:1478), and B-S1.md:73 reports no fork build. Machine B has therefore never run the fork, and ES22 is planned on B (C-R.md:885). The RAG cache is git-ignored (.gitignore:13) and built on a miss (rag_components.py:148-166). A holds embeddings_4ded28d79a64076284e92e45.npy. Correction: C ran the fork twice from its main checkout (REHEARSALS rows 1 and 3), so C should already hold the cache. The first-time risk is B's.
```

Refuter's evidence:
```text
run_case.py@6da4cf3:1883-1892; rag_components.py:33, 148-166; ls of A's sketch2sim\RAG\cache shows the .npy; REHEARSALS.md rows 1 and 3 'fork exit 0'.
```

### E8: the kind-test branches never ran on a real base

Title (as the finder wrote it):
```text
The kind-test branches of the plain base (absolute drawing path) and of freeze_check have never run on a real base; a full kind-test dry rehearsal on a development case is possible before the tag
```

Where:
```text
sketch2sim/optim/plain_base.py@6da4cf3:753-757 and 1239-1240 (a test's image is stored as an absolute path), 927-946 (check_image reads it again); sketch2sim/optim/run_search.py@6da4cf3:1733-1736 (the search checks the image before anything); tools/sprint/run_case.py@6da4cf3:932-944 (with no local tag, the working tree's FREEZE.md is read), 969-990 (test branch of freeze_check); REHEARSALS.md:11-14 (all --kind development)
```

Fails when:
```text
Between the attempt and the search, or before attempts 2 and 3, the test drawing is moved, renamed or re-copied under another path or drive letter. Or a fault sits in the test-only export and check code
```

Chain does:
```text
run_search refuses with 'plain base: the image ... is not a file' (EXIT_BASE). The search stage stops, and E3 makes that final for the folder
```

Exercised by a development run:
```text
no
```

Who can test:
```text
- C-R
- advising session
- Haochen
```

Test or action:
```text
Before the tag (the tag would switch freeze_page to the tag's page), C-R on machine C, in a worktree detached at the candidate commit: prepend to that worktree's FREEZE.md, without reading it, one '## oracle3 kind-test rehearsal' section that holds the SHA-256 of Oracle 3's drawing, workbook, answers.json and source.json. Then run --kind test --case oracle3 ... --stop-after dry_run, then --search-only, with a small budget. This exercises the test branch of freeze_check, the live fork, export --kind test, check_image and E4 in one go (paid calls: on Haochen's word). Haochen keeps the test inputs at the exact paths of the literal lines until the test is closed
```

Cost if missed:
```text
stops the attempt after HYSYS time
```

Confidence:
```text
medium
```

Refuter's verdict (confirmed):
```text
yes
```

Refuter's reason:
```text
Partly right. All rehearsals are --kind development, so the test branches of plain_base (absolute image path, 753-757, 1239-1240, 929-930), of freeze_check (969-990) and of the export have run only under stand-in tests. The failure scenario is narrower than claimed. If the drawing moves and the literal line is unchanged, check_arguments refuses '--image is not a file' (1917-1918) before writing SEARCH_RECORD, so the search can be retried after the file is put back. Only a search line re-pointed to a new path passes the hash comparison and then fails in check_image. A later attempt re-exports, so a move before attempt 2 or 3 does no harm.
```

Refuter's evidence:
```text
plain_base.py@6da4cf3:753-757, 927-939 'the image {path} is not a file'; run_case.py:1912-1918, 1979-1981; run_search.py:1733-1736.
```

### E9: machine B's rehearsal record is empty in the reader's form

Title (as the finder wrote it):
```text
The rehearsal record that the reader on machine B checks is empty in the form it looks for; B's chain runs ran from C:\work\wt_b_runs, not from the main checkout
```

Where:
```text
START_PROMPTS.md:322 (reader B, check (2): B-S1.md section 'Rehearsals' or a REHEARSALS.md row whose machine is B); B-S1.md:1551-1553 ('## Rehearsals / None'); REHEARSALS.md:11-14 (machine C rows only); B-S1.md:1456-1469 (B's chain runs listed under 'HYSYS runs', all 'from C:\work\wt_b_runs'); START_PROMPTS.md:340 (reader C: 'Without such a rehearsal, test 2 does not run on machine C')
```

Fails when:
```text
At the tag the reader on B reports 'no rehearsal logged on machine B'
```

Chain does:
```text
Nothing in code. By FREEZE rules 8 and 13, as the readers' prompts restate them, test 1 does not start on B, or starts against the rule
```

Exercised by a development run:
```text
no
```

Who can test:
```text
- B-S1
- advising session
```

Test or action:
```text
B-S1 logs the planned post-merge section chain run (TIMELINE.md:87) as a row of its 'Rehearsals' section, in the form the reader checks. Better, B-S1 runs it from B's main checkout detached at the merge commit, the form of the test. The advising session confirms the row exists before Haochen's word on the tag
```

Cost if missed:
```text
stops the attempt before HYSYS
```

Confidence:
```text
medium
```

Refuter's verdict (confirmed):
```text
yes
```

Refuter's reason:
```text
Confirmed as the state of the branch now. Reader B's check (2) looks for B-S1.md's 'Rehearsals' section or a machine-B row of REHEARSALS.md (START_PROMPTS.md:322). At origin/sprint/b-s1-spec-loop that section reads 'None' (B-S1.md:1551-1553). REHEARSALS.md has only machine-C rows. B's chain runs are listed under 'HYSYS runs', from C:\work\wt_b_runs. TIMELINE.md:87 plans the post-merge section run, but nothing yet says it will be logged in the form the reader checks.
```

Refuter's evidence:
```text
B-S1.md:1553 'None (FREEZE.md rule 13: one row per run of the complete command on the crop)'; B-S1.md:1460/1462 'in the background from C:\work\wt_b_runs'; START_PROMPTS.md:340 'Without such a rehearsal, test 2 does not run on machine C'.
```

### E10: the tests are started by hand in an interactive console

Title (as the finder wrote it):
```text
The tests are started by hand in an interactive console, while every development chain run was started by a session in the background
```

Where:
```text
START_PROMPTS.md:324 and :341 ('Haochen launches the literal command ... himself'); B-S1.md:1460-1469 ('in the background'); C-R.md (origin/sprint/c-r-rehearsal):9-16 (a Ctrl+C reaches every process of a console; 'never ending its console: then no finally runs, the run's HYSYS is left behind and the marker stays'); MACHINE_SETUP.md:24 (power checklist covers sleep only); C-R.md:1477 (11 to 17 h per attempt with search)
```

Fails when:
```text
In the 11 to 17 h of a test the console is closed, or gets a Ctrl+C (in PowerShell, Ctrl+C without a selection interrupts). Or Windows Update restarts the laptop overnight. Or the command is started from an elevated (Administrator) window, unlike all the HYSYS COM runs so far
```

Chain does:
```text
The chain and its children end without cleanup. A HYSYS is left behind and the marker stays, so the stage stops, and E3 applies to a search
```

Exercised by a development run:
```text
no
```

Who can test:
```text
- Haochen
```

Test or action:
```text
Haochen pauses Windows Update on B and C for the weekend (Settings, Windows Update, Pause). He starts each command in its own non-elevated PowerShell window that nobody touches, or with Start-Process and output to a file. Once before the tag, he starts a development chain the same way to see the form work
```

Cost if missed:
```text
stops the attempt after HYSYS time
```

Confidence:
```text
medium
```

Refuter's verdict (confirmed):
```text
yes
```

Refuter's reason:
```text
Confirmed as an operational risk, not a code fault. The tests are launched by Haochen himself (START_PROMPTS.md:324/341), while every development chain run was started 'in the background' by a session (B-S1.md:1460-1469). C-R.md:13 says that ending the console runs no finally, leaves HYSYS behind and keeps the marker. MACHINE_SETUP.md:24 covers sleep only. Haochen reports his sleep and VPN settings checked; Windows Update is not mentioned.
```

Refuter's evidence:
```text
START_PROMPTS.md:324 'Haochen launches the literal command ... himself'; C-R.md:13 'never ending its console: then no finally runs'; run_case.py@6da4cf3:2840-2850 catches only Exception (KeyboardInterrupt goes to finally).
```

### E11: HYSYS licence seats and VPN for parallel long runs

Title (as the finder wrote it):
```text
HYSYS licence seats and VPN for three simultaneous long runs plus any fourth copy
```

Where:
```text
MACHINE_SETUP.md:20 and :119 (licence checked for three copies at once, on Wed); B-S1.md:1475 ('machine B's VPN had been down, so HYSYS had failed its license'); TIMELINE.md:68-70, 87-91, 111 (A runs of record, B whole cs4, C test 2 at the same hours); 5_PROMPTS_later.md:20 (hand checks in the HYSYS component list)
```

Fails when:
```text
A fourth HYSYS is opened (Haochen's hand check of component names, an orphan) while A, B and C each hold one, if the licence allows only three. Or the VPN drops during a test
```

Chain does:
```text
The next HYSYS start in the test fails inside a stage, which is a stop and counts as an attempt
```

Exercised by a development run:
```text
partly
```

Who can test:
```text
- Haochen
```

Test or action:
```text
Haochen reads the seat count in the licence manager, opens no HYSYS by hand during a test's run, and makes sure the VPN on the test machine reconnects by itself (he reports VPN settings checked)
```

Cost if missed:
```text
stops the attempt after HYSYS time
```

Confidence:
```text
low
```

Refuter's verdict (confirmed):
```text
yes
```

Refuter's reason:
```text
Weakly confirmed. The licence was checked for three copies at once (MACHINE_SETUP.md:20, 119), and B's HYSYS once failed its licence when the VPN was down (B-S1.md:1475). Correction: a fourth HYSYS opened by hand on the test machine itself is a census refusal (E2) at the next stage, not only a licence matter. Haochen reports the VPN settings of the 3 machines checked. Seat count beyond three is unknown.
```

Refuter's evidence:
```text
MACHINE_SETUP.md:20 'the licence must allow all copies at once'; B-S1.md:1475 'machine B's VPN had been down, so HYSYS had failed its license'.
```

### E12: long paths are off on machine C; the search nests deeper

Title (as the finder wrote it):
```text
Long paths are off on machine C; the chain nests the search one level deeper, near the 259-character limit
```

Where:
```text
AMENDMENTS.md (sprint/dec7):2052 and 3427 (LongPathsEnabled 0 on C; on A it is 1); tools/sprint/run_case.py@6da4cf3:2436-2437 (search_run = <run folder>\search\<23-char run id>); sketch2sim/optim/nominal_report.py@6da4cf3:2523-2526 (report_evidence\f2\sources\<64 hex>.json). Measured on machine A: the deepest file below a launcher's --run-folder in the 23 development search folders is 168 characters
```

Fails when:
```text
Test 2 on C, measured: 'C:\work\Sketch2Simulation_FYR_fork\runs\c_test2_a1\search\<run id>\' (82) + 168 = 250 characters. ES22's folder name gives 256, if test 1 runs on C or B has long paths off. A file deeper or longer than those seen on A crosses 259
```

Chain does:
```text
FileNotFoundError in F2 or later, after the whole search
```

Exercised by a development run:
```text
no
```

Who can test:
```text
- Haochen
- C-R
```

Test or action:
```text
Haochen: Get-ItemProperty HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem -Name LongPathsEnabled on B and C, and turns it on where it is 0 (his own admin action, AMENDMENTS 22.10 item 3). Or C-R's run of E4 on C shows the deepest path
```

Cost if missed:
```text
stops the attempt after HYSYS time
```

Confidence:
```text
low
```

Refuter's verdict (confirmed):
```text
yes
```

Refuter's reason:
```text
The facts hold, but this is a margin risk, not a shown failure. AMENDMENTS.md reports LongPathsEnabled 0 on C (self-reported) and 1 on A. The chain nests the search as <run folder>\search\<23-char id> (run_case.py:2436-2437, 641-643). I re-measured the deepest relative file path under A's development run folders: it is 168 characters. With an 82-character prefix that gives 250, under 259, so a failure needs a path longer than any seen on A.
```

Refuter's evidence:
```text
AMENDMENTS.md:2052 'LongPathsEnabled 0'; run_case.py@6da4cf3:2436 'self.folder / "search" / new_run_id()'; nominal_report.py:2523-2526 report_evidence\f2\sources\<pin>.json; my scan of runs\*: max relative path 168.
```

### E13: the go rule 'exit 0' clashes with the audit's exit 7

Title (as the finder wrote it):
```text
The written go rule for the search ('after the attempt has ended with exit 0') clashes with the audit's exit 7
```

Where:
```text
C-R.md (origin/sprint/c-r-rehearsal):893 ('Its search, after the attempt has ended with exit 0'); tools/sprint/run_case.py@6da4cf3:2836-2843 (the audit always runs; a hit turns exit 0 into 7), 1953-1987 (check_search_only does not look at the chain's exit code); REHEARSALS.md:11-14 (audit exit 1 in development rows); tools/paper/audit_no_cs4.py@6da4cf3:77-79 ('a hit does not stop the chain')
```

Fails when:
```text
The no-cs4 audit finds a hit at the tag commit (code-side), and the attempt ends dry_run with 0 but the command with 7
```

Chain does:
```text
Nothing blocks the search. Read literally, the procedure holds the search and leaves the attempt at L2 until someone rules on it
```

Exercised by a development run:
```text
yes
```

Who can test:
```text
- advising session
- C-R
```

Test or action:
```text
The advising session reads 'hits' in audit\no_cs4_audit.json of the last development chain run from the tag commit. It writes the go rule beside the literal lines: dry_run exit 0 in status.jsonl and no stop record, whatever the audit's code
```

Cost if missed:
```text
minor
```

Confidence:
```text
medium
```

Refuter's verdict (confirmed):
```text
yes
```

Refuter's reason:
```text
Confirmed and minor. The quoted text is at C-R.md:892, not 893. In main's finally (2850-2858), an audit code other than 0 turns exit 0 into 7. check_search_only reads only the dry_run status line and stop records, never the chain's exit code, so nothing blocks the search. Development runs show exit 7 from audit hits (REHEARSALS rows 1 and 4). B-S1's run at b7c9242 had 0 hits, so at the tag the clash may not arise.
```

Refuter's evidence:
```text
run_case.py@6da4cf3:2852-2854 'if code == EXIT["done"] and audit_code != 0: code = EXIT["audit"]'; 465 'audit': 7; 1982-1983; audit_no_cs4.py:77-78 'a hit does not stop the chain'.
```

### E14: git status is never empty because probe16 is untracked

Title (as the finder wrote it):
```text
The git status of every chain run is never empty, because probe16 is un-ignored but untracked; record_check rejects a non-empty status
```

Where:
```text
.gitignore@6da4cf3:10 ('!tools/hysys_probes/results/probe16_cs4_oracle.hsc'); git status on machine A now shows '?? tools/hysys_probes/results/probe16_cs4_oracle.hsc'; REHEARSALS.md:11-14 ('git status: only the untracked protected copy'); sketch2sim/optim/record_check.py@6da4cf3:1616-1617 ('run_case_command.json's git_status is not empty'); TIMELINE.md:137 and RULES.md:148-149 (runs of record need an empty git status)
```

Fails when:
```text
A test's chain folder, or a chain run of record on B, is put through record_check, or a reader or reviewer reads 'git status not empty' as a dirty tree
```

Chain does:
```text
It records the line and goes on. record_check reports a problem for every such run
```

Exercised by a development run:
```text
yes
```

Who can test:
```text
- advising session
- A-S1
```

Test or action:
```text
The advising session writes the expected status of a test command as exactly that one line (see E1). A-S1 either lets record_check ignore that one path, or Haochen accepts the wording. Check it on a copied B chain run folder in C:\work\from_machine_B
```

Cost if missed:
```text
minor
```

Confidence:
```text
high
```

Refuter's verdict (confirmed):
```text
yes
```

Refuter's reason:
```text
Confirmed. .gitignore:10 un-ignores probe16_cs4_oracle.hsc and the file is not tracked (git ls-files: 0), so `git status --porcelain` always lists it in a main checkout that holds the protected copy: A now, and C per REHEARSALS 'only the untracked protected copy'. record_check._chain_record_line flags any non-empty git_status (1616-1617). RULES.md:148-149 ask for an empty git status for runs of record, which cannot hold while the copy lies there untracked.
```

Refuter's evidence:
```text
.gitignore@6da4cf3:10 '!tools/hysys_probes/results/probe16_cs4_oracle.hsc'; record_check.py@6da4cf3:1616-1617 'run_case_command.json's git_status is not empty'; gitStatus '?? tools/hysys_probes/results/probe16_cs4_oracle.hsc'.
```

What the finder of this part did not cover (its own list, not a field of the point above):
```text
- FREEZE.md (closed): the literal lines at the tag, the paths the test files will have, the order and machine of test 1, and whether the answer sheets and source.json are in the copy list of MACHINE_SETUP step 9 were not read
- The contents of any .env, whether long paths have since been turned on on C or are on on B, whether sketch2sim\RAG\cache exists on B and C, and the HYSYS licence seat count were not seen (only Haochen can check them)
- Whether B-S1's helper sessions still edit in B's main checkout at the tag, and the current HEAD of B's and C's main checkouts, were not checked
- Method-side limits seen but out of scope: the builder's 40-call cap in stage loop (amendment 67's stop at the 40th call), the search cap of 240 min against the tests' profile, A4's client limit of 600 s in a live search (set from the longest pin) against its 120 s deadline per try
- No code was run; all findings are from source at 6da4cf3, docs in the working tree (sprint/dec7 d43df799) and progress notes on origin branches; the path-length figures come from listing development run folders on machine A only
```

## Generality for an unseen flowsheet (F3-1 to F3-10)

### F3-1: the property package must be SRK or Peng-Robinson

Title (as the finder wrote it):
```text
The property package must be SRK or Peng-Robinson. The checks stage does not test this, so any other package stops the run at stage basis, after the fork has run
```

Where:
```text
sketch2sim/optim/spec_loop/d0_driver.py:89-96 (PACKAGE_ALIASES: srk, soave-redlich-kwong, soave redlich kwong, peng-robinson, peng robinson, pr) and :846-860 (resolve_package raises UnknownPackage). agents/basis_agent.py:831-841 turns it into BasisInputError "answers.json: the package ... is not in the package list", and main returns EXIT['refused']=2 (about :1899-1901). spec_loop/answers.py:269 checks only the format of property_package. ANSWERS_FORMAT.md:147 says 'the package's name as HYSYS lists it' (an open list).
```

Fails when:
```text
The sheet names any other package or spelling: NRTL, UNIQUAC, Wilson, PRSV, Sour PR, 'Peng-Robinson (PR)', 'SRK EOS', or an en dash in Peng-Robinson. The key only lower-cases the name and collapses spaces.
```

Chain does:
```text
checks passes, then the fork runs (cap 95 min, model and HYSYS), then basis exits 2 (refused) and the chain stops (exit 4). An attempt is used.
```

Exercised by a development run:
```text
no
```

Who can test:
```text
- custodian (yes/no: is the sheet's package value one of the six keys of d0_driver.py:89-96 after lower-casing; no code needed)
- C-R (stand-in sheet with NRTL to confirm the exit and its timing)
```

Test or action:
```text
Custodian checks the package against the six alias keys before the tag. A general fix would be to call resolve_package in stage checks, which needs no HYSYS. Paper line: 'two property packages (SRK, Peng-Robinson)'. STRUCTURE.md section 1 says 'two today', but section 11 does not list it.
```

Cost if missed:
```text
stops the attempt after HYSYS time
```

Confidence:
```text
high
```

Refuter's verdict (confirmed):
```text
yes
```

Refuter's reason:
```text
The code matches the finding. Only these six keys are accepted: srk, soave-redlich-kwong, soave redlich kwong, peng-robinson, peng robinson, pr. Basis raises BasisInputError and exits EXIT['refused'], and the checks stage tests only that property_package is present. One correction: the risk exists only if the test sheet gives a package. All three development sheets say "not given", so the path where a package is given has never run. With "not given", the agent picks from the list and nothing stops.
```

Refuter's evidence:
```text
d0_driver.py:89-96 PACKAGE_ALIASES; :846-860 resolve_package key=' '.join(lower().split()) else UnknownPackage; basis_agent.py:831-841 BasisInputError 'answers.json: the package ... is not in the package list'; :1899-1901 'except BasisInputError ... return EXIT["refused"]'; run_case.py:1085-1086 only 'property_package is missing'; answers.py:269-270 non-empty string only; ANSWERS_FORMAT.md:147 'the package's name as HYSYS lists it'; dev_cases cs4/cs4_separation/oracle3 answers.json:7 "property_package": "not given".
```

### F3-2: refused kinetics are found only inside HYSYS, not as a named stop

Title (as the finder wrote it):
```text
Kinetics forms that the reactions format accepts but the reaction step refuses are found only inside HYSYS, and they become free rounds, not a named stop
```

Where:
```text
sketch2sim/optim/design_basis.py:430-433 and :496 accept type 'conversion', regime 'unknown', and rate_basis 'catalyst_mass' or 'void_volume'. reaction_step.py:105-144 (read_reactions, the only check before HYSYS, called at spec_loop/stage.py:1515-1530) checks the format only. The law is checked in reaction_step.build_law :296-330 ('the step builds kinetic reactions only'; regime not in GAS_REGIMES; rate_basis not in RATE_VOLUMES; k0 and Ea not exactly one each; units with 'no rule reads'). It runs inside run() :657-707 with the case open. The error class 'stop' is not fatal, and free_rounds.py:867-872 ends the stage only on fatal. STRUCTURE.md section 11 item 3 says 'any other law is a named stop with a question', which the code does not do.
```

Fails when:
```text
The reactions file gives a conversion reaction, a liquid-phase or 'unknown' regime, a rate per catalyst mass, or a k0 or Ea unit outside _AMOUNT/_LENGTH/_TIME/_PRESSURE/_ENERGY_PER_AMOUNT (reaction_step.py:150-165). Also: the drawing has a conversion reactor (substituted to beds) and the command gives no --reactions. That is LoopStop 'reaction_part' at stage.py:1441-1450, exit 6, after fork, basis and d0.
```

Chain does:
```text
fork, basis and d0 run. In the loop, part 'reaction' fails its pass test. The builder's free rounds cannot change the reactions file, so the stage ends at the 40-call limit or at the builder's stop: exit 12 (limit_reached or unsolved), chain exit 4.
```

Exercised by a development run:
```text
no
```

Who can test:
```text
- custodian (on Haochen's word: run read_reactions and then build_law on each reaction of the test's reactions.json; no HYSYS, no model; report pass or fail)
- C-R (stand-in reactions.json with type 'conversion' or rate_basis 'catalyst_mass' through the chain)
- B-S1 (a general pre-HYSYS call of build_law in long_order_plan)
```

Test or action:
```text
Run build_law on the reactions before the tag, or make it a named stop before HYSYS. Correct the text of STRUCTURE.md limit 3, or the code. Paper line: only gas-phase forward power laws with Arrhenius constants, per bed or reactor volume.
```

Cost if missed:
```text
stops the attempt after HYSYS time
```

Confidence:
```text
high
```

Refuter's verdict (confirmed):
```text
yes
```

Refuter's reason:
```text
Largely right. design_basis accepts type 'conversion', regime 'unknown' and rate_basis 'catalyst_mass'/'void_volume'/'unknown'. Before HYSYS, read_reactions and basis' Reaction.model_validate check only the format. build_law runs only inside reaction_step.run, called in the loop with the case open. A failure returns a non-fatal error, so free rounds go on rather than a named stop, which contradicts STRUCTURE.md 11.3. Two corrections: 'liquid-phase' is not a value the format accepts at all (the regime Literal holds only homogeneous_gas, heterogeneous_catalytic and unknown). And the early failure comes back as class 'refused' (check_params calls build_law at :466-469), not 'stop'. Both are fatal False. cs4 runs used valid kinetics, so this refusal path has not run.
```

Refuter's evidence:
```text
design_basis.py:430-433 regime/rate_basis Literals, :496 type Literal['kinetic','conversion']; reaction_step.py:105-144 read_reactions format only; :296-305 'the step builds kinetic reactions only', GAS_REGIMES, RATE_VOLUMES; :466-469 check_params calls build_law; :680-683 record error {'class':'refused',...,'fatal':False}; free_rounds.py:867-872 raise only on error.get('fatal'); stage.py:1515-1530 long_order_plan calls only read_reactions; stage.py:1440-1452 LoopStop 'reaction_part' when beds and no --reactions; STRUCTURE.md 11 item 3 'any other law is a named stop with a question'; basis_agent.py:552-556 model_validate only.
```

### F3-3: unit types outside the closed list stop at basis

Title (as the finder wrote it):
```text
Unit types outside the closed list stop at basis as 'unit_type', including a drawn PFR or CSTR, expander, air cooler, pipe, component splitter and a drawn Recycle
```

Where:
```text
agents/basis_agent.py:1697-1722: buildable = templates.TEMPLATES keys (except 'feed') plus SUBSTITUTED_FROM. SUBSTITUTED_FROM (:147) is only dynamicfiredheaterop and conversionreactorop (completion.py:1500-1525). templates.py:195-302 has the keys heaterop, coolerop, pumpop, compressor, valveop, flashtank, mixerop, tankop, teeop, distillation. The fork can emit many more types (sketch2sim/instructions/hysys_template_base.py:133-166): expandop, heatexop, aircoolerop, sep3op, equilibrium, gibbs, kinetic and pfr reactors, absorber, reboiledabsorber, refluxedabsorber, threephase, liqliqextractor, fractop, recycle, adjust, setop, spreadsheetop, pipeseg. The fork's own reader makes unknown equipment a heater, valve, separator and so on (STRUCTURE.md limit 18).
```

Fails when:
```text
The fork types any unit outside the list. Not stated in limit 1: a PFR drawn as a PFR (pfreactorop) stops, even though D0 builds PFR beds from a conversion reactor; kinetic, Gibbs and equilibrium reactors; expander; air cooler; pipe; component splitter. A drawn Recycle also stops here as 'unit_type', so the 'drawn_recycle' stop of d0_driver.py:224-317 cannot be reached through the chain. STRUCTURE.md limit 19 names the wrong stop and stage.
```

Chain does:
```text
basis exits 6 (named stop 'unit_type', questions.json) before its model call but after the fork (cap 95 min). Chain exit 4.
```

Exercised by a development run:
```text
partly
```

Who can test:
```text
- custodian (yes/no: does the drawing hold a unit outside heater, cooler, pump, compressor, valve, flash drum, tank, mixer, tee, one distillation column, conversion reactor, fired heater)
- C-R (stand-in drawing with a PFR or an expander, to confirm the stop)
```

Test or action:
```text
Custodian yes/no before the tag. Correct limit 19's stage and stop name. Paper line: the full closed list of unit types, including that a drawn PFR or CSTR is not buildable.
```

Cost if missed:
```text
stops the attempt after HYSYS time
```

Confidence:
```text
high
```

Refuter's verdict (confirmed):
```text
yes
```

Refuter's reason:
```text
Confirmed. buildable = templates.TEMPLATES keys (heaterop, coolerop, pumpop, compressor, valveop, flashtank, mixerop, tankop, teeop, distillation) plus SUBSTITUTED_FROM (dynamicfiredheaterop, conversionreactorop). Any other type, pfreactorop drawn as a PFR among them, is the named stop 'unit_type' at basis, after the fork. The template base's TYPES lists many more types the fork can emit. For a drawn Recycle, basis checks the types of the units in the unit view, while d0's DrawnRecycle reads build.units. So the claim that limit 19's stop is unreachable holds as long as the fork's unit view lists the recycle unit, which is likely but not shown here.
```

Refuter's evidence:
```text
basis_agent.py:147 SUBSTITUTED_FROM; :317 unit_types=TEMPLATES minus 'feed'; :700 types from graph.units; :1697-1722 STOP_UNIT_TYPE; completion.py:1498-1523 CLOSED_LIST from types dynamicfiredheaterop, conversionreactorop; templates.py:196-302 keys; hysys_template_base.py:133-166 TYPES incl. expandop, aircoolerop, pfreactorop, kineticreactorop, recycle, pipeseg, fractop; d0_driver.py:274-286 recycle_questions over build.units; STRUCTURE.md limit 19 'named stop drawn_recycle in stage d0'.
```

### F3-4: the product must trace to the single column

Title (as the finder wrote it):
```text
The product must be a product of the one column, traced upstream through single-inlet units only (UntracedProduct). STRUCTURE.md section 11 does not state this
```

Where:
```text
spec_loop/d0_driver.py:344 (class UntracedProduct) and :1116-1160 (_column_draw: the stop when the label matches no build stream, when the way meets a unit with 0 or several inlets, another column or a loop, or ends without reaching a column product). match_stream :885-896 tries the key, 'S'+label, then the normalised stream name. stage.py:1142-1185: a side or water draw is 'product_not_overhead'. stage.py:2104-2112: 'product_stream'. basis does not test it.
```

Fails when:
```text
The sheet's product stream is a flash-drum vapour or liquid, a reactor outlet, or a stream after a mixer with two inlets or after a two-sided exchanger. The same happens when the fork names the product stream so that neither 'S'+label nor the normalised name matches the sheet's label.
```

Chain does:
```text
fork, then basis (a paid model call), then d0 exits 6 (named stop untraced_product, questions.json) before D0's HYSYS session. Chain exit 4.
```

Exercised by a development run:
```text
partly
```

Who can test:
```text
- custodian (yes/no: does the product stream leave the column directly or only through units with one inlet)
- C-R (stand-in with the product taken after a flash drum)
```

Test or action:
```text
Custodian yes/no. Paper line: the product of interest is a top or bottom product of the single column.
```

Cost if missed:
```text
stops the attempt after HYSYS time
```

Confidence:
```text
high
```

Refuter's verdict (confirmed):
```text
yes
```

Refuter's reason:
```text
The trace in _column_draw matches the finding. It stops on a label with no stream, a producer with 0 or several inlets, another column, a loop, or no producer. It is called in d0's argument building after basis and before D0's HYSYS session. One correction: a flash-drum vapour or liquid downstream of the column does not stop, because the drum has one inlet and the trace passes through it to the column product. Only units with 0 or several inlets, or products that do not come from the column, stop. Development cases trace their product cleanly.
```

Refuter's evidence:
```text
d0_driver.py:343-348 UntracedProduct; :1116-1160 _column_draw ('len(inlets) != 1', 'another column', 'loop', 'no producer'); :1422-1447 called after resolve_package in the arguments; :885-896 match_stream tries label, 'S'+label, normalised name; stage.py:2104-2112 LoopStop 'product_stream'.
```

### F3-5: feed answers map only by literal label equality

Title (as the finder wrote it):
```text
Feed answers map only by literal equality with the fork's stream key minus 'S'+digits. A non-numeric feed label silently drops the feed's temperature, pressure, flow and composition
```

Where:
```text
spec_loop/case.py:167-170 (_label: only r'S(\d+)' is stripped) and :270 (case.feeds = _label(key)). :427-436 maps only 'if loc.get("role") == "feed" and label in feed_labels' (literal, unlike match_stream). Otherwise the entry falls through and is listed in out.unmapped (:584-598), shown as answers_unused (stage.py:2956), and stops nothing. The fork's extractor makes the ids: 'If a stream has a number, use "S" plus the number' (sketch2sim/agents/extractor_agent.py:115); other ids are free text.
```

Fails when:
```text
A feed label is alphanumeric (for example '1A', so the key is 'S1A' and the label stays 'S1A' while the sheet says '1A'), is a name ('F-1', 'Fresh feed'), or the fork gives the stream an id other than 'S'+printed number.
```

Chain does:
```text
No stop. The feed's slots are filled by the values agent ('llm') or by DEFAULT, so the case is built and accepted on a made-up feed. record_check prints answers_unused.
```

Exercised by a development run:
```text
partly
```

Who can test:
```text
- custodian (yes/no: is every feed label in answers.json a plain integer)
- C-R (stand-in drawing with a feed labelled '1A' or 'F-1'; check slots.json 'unmapped')
```

Test or action:
```text
Custodian yes/no. The advising session reads answers_unused of every test attempt before trusting it. A general fix: match feeds with match_stream instead of the literal set.
```

Cost if missed:
```text
wrong but silent
```

Confidence:
```text
high
```

Refuter's verdict (confirmed):
```text
yes
```

Refuter's reason:
```text
Confirmed. _label strips only the regex S(\d+), and feed entries map only when the label is literally in feed_labels. Otherwise the entry falls through: match_stream finds the key, but a feed has no producer, so nothing maps. It lands in out.unmapped and answers_unused without stopping, and D0 takes no feed values from the sheet. One correction: a name label such as 'F-1' works if the fork's id is exactly 'F-1'. It fails only when the fork's id differs from the sheet label literally, for example 'S1A' against '1A', or case or spacing differences. Development feeds are plain numbers.
```

Refuter's evidence:
```text
case.py:167-170 _label re.fullmatch(r'S(\d+)'); :261 feeds = {s: _label(...)}; :403 feed_labels = set(case.feeds.values()); :430 'if loc.get("role") == "feed" and label in feed_labels'; :444-447 produced_by.get(key) else continue; :584-598 unmapped; stage.py:2956 answers_unused; extractor_agent.py:115 'If a stream has a number, use "S" plus the number'.
```

### F3-6: the feed price id is built from the fork's stream key

Title (as the finder wrote it):
```text
The feed price lookup uses a material id built from the fork's stream key, which the frozen workbook must predict
```

Where:
```text
spec_loop/stage.py:3404-3428 (feed_material_ids: 'feed_' + label lower-cased, non [a-z0-9_] replaced by '_'), used at :3630 with case.feeds labels (case.py:270, from the fork's IR key). A feed with no price row is left out of OpEx with the flag feed_cost_excluded_no_price (cost_engine.py:110; STRUCTURE.md limit 24).
```

Fails when:
```text
The test workbook's prices table names a feed under any id other than feed_<fork label>, for example feed_fresh_toluene where the fork read 'S1', so the id is feed_1. The same happens if the fork gives a different id than the drawing's number.
```

Chain does:
```text
No stop. OpEx is low by the feed cost at every search point, with a flag.
```

Exercised by a development run:
```text
partly
```

Who can test:
```text
- custodian (yes/no: for each feed label of the sheet, does the workbook hold a prices row 'feed_<label as transformed>')
- C-R (stand-in with a non-numeric feed label)
```

Test or action:
```text
Custodian yes/no before the tag. After an attempt, read the flag on opex_MUSD_y.
```

Cost if missed:
```text
wrong but silent
```

Confidence:
```text
medium
```

Refuter's verdict (confirmed):
```text
yes
```

Refuter's reason:
```text
Confirmed as stated. The material id is 'feed_' plus the label in lower case, with every character outside [a-z0-9_] replaced, and the label is the fork-derived case.feeds value. A workbook price row under any other id leaves the feed unpriced, which the cost engine flags with feed_cost_excluded_no_price and does not stop on. It is silent apart from that flag. cs4's numeric feeds exercise only the plain-number case.
```

Refuter's evidence:
```text
stage.py:3403-3428 feed_material_ids ('1 -> feed_1', 'F-1 -> feed_f_1'); stage.py:3630 feed_materials=feed_material_ids(list(case.feeds.values())); cost_engine.py:110 FLAG_FEED_EXCLUDED = 'feed_cost_excluded_no_price'.
```

### F3-7: the build stage has 40 model calls whatever the flowsheet's size

Title (as the finder wrote it):
```text
Model-call pool of the build stage: at most 40 calls whatever the flowsheet's size
```

Where:
```text
spec_loop/free_rounds.py:65 (CALL_LIMIT = 40) and :71-89 (limit = min(fill_calls + CALLS_PER_PART x parts, 40)). defaults.csv:18 (CALLS_PER_PART 13). stage.py:2265. free_rounds.py:566-567 ('call limit: ... model calls used'). Also defaults.csv RELEASE-S 120 s and RELEASE-PER-STAGE-S 0, and the loop's wall cap of 90 min (tools/sprint/run_case.py:363).
```

Fails when:
```text
Even the short order (4 parts) gives 2 + 52, which is capped to 40. Each Recycle adds two parts (recycle:<name> plus its place in the order), and a reactor adds three, with no more calls. A flowsheet with more Recycles or reactor beds than cs4 shares the same 40 calls and 90 minutes.
```

Chain does:
```text
loop exits 12 (limit_reached or wall_deadline 11), chain exit 4.
```

Exercised by a development run:
```text
yes
```

Who can test:
```text
- C-R (calls used per part on cs4 and Oracle 3 runs, from loop_result.json call_limit)
- Haochen (raise the cap of 40: RULES.md section 9)
```

Test or action:
```text
Read the calls per part measured on cs4, with 2 Recycles and 2 beds. Decide whether 40 holds for a larger loop count. Paper line: a fixed call budget and a fixed wall time per build stage.
```

Cost if missed:
```text
stops the attempt after HYSYS time
```

Confidence:
```text
medium
```

Refuter's verdict (confirmed):
```text
yes
```

Refuter's reason:
```text
The code is as claimed: CALL_LIMIT 40, limit = min(fill_calls + 13 x parts, 40), and the loop's wall cap is 90 min. One correction: defaults.csv describes the order that has run as 3 parts (2 + 13 x 3 = 41), not 4. Development runs already exercise this, so it is a standing limit for larger flowsheets, not a point that fails only at a first attempt.
```

Refuter's evidence:
```text
free_rounds.py:65 CALL_LIMIT = 40; :71-89 call_limit min(form, cap); defaults.csv:18 CALLS_PER_PART 13 '(2 + 13 x 3 = 41)'; :10-11 RELEASE-S 120, RELEASE-PER-STAGE-S 0; stage.py:2265 call_limit(len(calls_made), len(plan.parts), per_part); run_case.py:363 'loop': 90.0.
```

### F3-8: an answered condenser type is matched with no fallback

Title (as the finder wrote it):
```text
An answered condenser type is matched to the column only by match_unit, with no fallback. The basis stage falls back to the sheet's only column entry, so the two can disagree
```

Where:
```text
spec_loop/d0_driver.py:1579-1583 (_column_answer: match_unit(build, col['label']) only; match_unit :867-882 needs the normalised key or the first word of the unit's name) and :1596-1606 (condenser_type: otherwise 'partial' only when the fork's column has an 'overhead_vapour' product). agents/basis_agent.py:769-781 (sheet_column: label, id or built name, else the only entry). hysys_stages :1586-1593 takes one tray off for a partial condenser.
```

Fails when:
```text
The sheet's column label (for example 'Column T-1' or 'Distillation column') matches neither the fork's unit key nor the first word of its name. The stage count is still copied by basis, but an answered condenser type is ignored. The type then comes from the fork's drawing reading, so the stage conversion moves by one tray and a partial or total condenser may be built against the sheet.
```

Chain does:
```text
No stop. The column is built with the guessed condenser type.
```

Exercised by a development run:
```text
unknown
```

Who can test:
```text
- C-R (stand-in sheet whose column label differs from the fork's unit id, with condenser_type answered)
- custodian (yes/no: does the sheet answer condenser_type at all; if not, nothing is at risk)
```

Test or action:
```text
Custodian yes/no. If yes, check the D0 record's condenser against the sheet after the attempt. A general fix: the same fallback in _column_answer as in sheet_column.
```

Cost if missed:
```text
wrong but silent
```

Confidence:
```text
medium
```

Refuter's verdict (confirmed):
```text
yes
```

Refuter's reason:
```text
Confirmed. _column_answer uses only match_unit (the normalised key or the first word of the name), with no fallback to the only entry. sheet_column falls back to the sheet's only column entry. Basis, D0 and case.py all decide partial or total through the same condenser_type, so they agree with each other. Still, an answered condenser type is ignored whenever the label fails match_unit, while basis copies the stage counts. Correction to 'exercised: unknown': no development sheet answers condenser_type (all say "not given"), so this path has never run.
```

Refuter's evidence:
```text
d0_driver.py:1579-1583 _column_answer; :1596-1606 condenser_type; :867-882 match_unit; basis_agent.py:769-781 sheet_column 'else the sheet's only column entry'; basis_agent.py:1808 seam.condenser_type(...); case.py:272 condenser_type(build, column_id, sheet); dev_cases cs4:201, cs4_separation:142, oracle3:287 "condenser_type": "not given".
```

### F3-9: the reader call sends the drawing's raw bytes as image/jpeg

Title (as the finder wrote it):
```text
The reader call sends the drawing's raw bytes, not resized and labelled image/jpeg. The fork re-encodes its copy
```

Where:
```text
spec_loop/stage.py:2209 (base64 of Path(deps.image).read_bytes()). sketch2sim/llm.py:174 and :208 (image_mime default 'image/jpeg'; the harness passes none, agents/_harness.py:806-818). The fork instead converts to RGB JPEG with a capped width (sketch2sim/agents/descriptor_agent.py:25-41).
```

Fails when:
```text
The test drawing is a large or high-resolution file. A request-size or pixel limit of the endpoint refuses only the reader call: the fork passes, and the reader fails in stage loop.
```

Chain does:
```text
The reader call fails, the fill has fewer kept drawing values or falls back, and the run goes on with fewer values (wrong but mostly silent). Only an endpoint error that the harness treats as fatal would stop it.
```

Exercised by a development run:
```text
partly
```

Who can test:
```text
- custodian (yes/no: is the drawing a PNG under a few MB, about the size of cs4's)
- C-R (stand-in PNG of a large size)
```

Test or action:
```text
Custodian yes/no on the format and size. No paper line.
```

Cost if missed:
```text
minor
```

Confidence:
```text
low
```

Refuter's verdict (confirmed):
```text
yes
```

Refuter's reason:
```text
The code is as claimed: the reader sends the raw bytes, and the mime defaults to image/jpeg. The fork instead re-encodes to an RGB JPEG with a capped width. Correction: the mislabel itself has already run on development cases. Oracle 3's drawings are PNGs of 58 KB and 124 KB, sent labelled as JPEG. What remains is the size-limit case, which is speculative and minor.
```

Refuter's evidence:
```text
stage.py:2209 base64.b64encode(Path(deps.image).read_bytes()); llm.py:174,208 image_mime: str = 'image/jpeg'; descriptor_agent.py:25-41 encode_image_to_jpeg_b64; dev_cases/oracle3/oracle3_clean.png 58561 bytes, oracle3_degraded.png 123511 bytes.
```

### F3-10: fixed slot ranges refuse answers outside them

Title (as the finder wrote it):
```text
Fixed value ranges of the slots refuse any answer outside them
```

Where:
```text
spec_loop/templates.py:85-87 (T -200..1200 C, P 1..100000 kPa, dP 0..50000 kPa), :89-131 (molar flow 1e-6..1e7 kgmole/h), and the exchanger duty in _exchanger (-1e6..1e6 kW). These are checked by check_proposal on every answer and agent value (STRUCTURE.md section 7, item 3).
```

Fails when:
```text
A sheet value lies outside a range, for example a vacuum below 1 kPa absolute or an exchanger duty above 1 GW. The answer is refused, the slot is filled from another origin or left open, and the case is built without the user's value.
```

Chain does:
```text
The proposal is refused and logged in proposals.jsonl. No stop unless the slot then stays open.
```

Exercised by a development run:
```text
no
```

Who can test:
```text
- custodian (yes/no: does every sheet value lie inside these ranges)
```

Test or action:
```text
Custodian yes/no. No paper line beyond 'slot ranges'.
```

Cost if missed:
```text
minor
```

Confidence:
```text
medium
```

Refuter's verdict (confirmed):
```text
yes
```

Refuter's reason:
```text
Confirmed. T_RANGE is (-200, 1200), P_RANGE (1, 100000) kPa, DP_RANGE (0, 50000) kPa, molar flow 1e-6 to 1e7, and exchanger duty -1e6 to 1e6 kW. check_proposal applies _range_problems to every proposal. The range check runs on every development run, but no out-of-range sheet value has ever been tested. Such a value is unlikely, so this is minor.
```

Refuter's evidence:
```text
templates.py:85-87 T_RANGE, P_RANGE, DP_RANGE; templates.py:~118-119 1e-6, 1e7; templates.py:180-190 duty slot -1e6, 1e6 kW; proposals.py:110 check_proposal, :187 problems += _range_problems(slot, proposal.value).
```

What the finder of this part did not cover (its own list, not a field of the point above):
```text
- Inside the fork pipeline (sketch2sim.pipeline): how the drawing is read, and the parse of the fork script by read_fork_build. A fresh fork output is less exercised, because every cs4 chain run since 2 Dec uses --fork-from F62-1 (STRUCTURE.md limit 13), while a test must fork fresh (run_case.py:96, '--fork-from development only').
- Limits already stated in STRUCTURE.md section 11 and not repeated here: one column (basis_agent.py:1724-1748, 'column_count'), one feed per column (d0_driver.py:1293-1322), stage count 10 to 100 (defaults.csv COLUMN-STAGES-MIN/MAX; 'stage_range'), a side-draw product (stage.py:1167), no_heavy_key, drawn reflux fold rules, fork_skipped.
- Component names: matched only by the NFKC, case and punctuation-free key (completion.py:868-878), with no synonym table. A wrong library name ends D0 at stop (b), exit 7. ANSWERS_FORMAT.md:148 makes this a hand check of the custodian.
- Product purity on a mass basis is refused by the answer check (answers.py:505-506). It is caught at stage checks, before the fork.
- The free-round set_cap fault of amendment 67 is a known fault and is being fixed; it was not re-examined.
- Acceptance B and M lines, the export-chain and dry_run checks beyond their one-column and feed_materials rules, the screening cost classes and a1_slots (search stage) were only skimmed. screening_sizing.py:671 raises ScreeningTypeError for a type outside TYPE_KIND, but after D0's substitutions every buildable type is in TYPE_KIND.
- Whether a partial condenser has run through the whole chain could not be confirmed from PARTS.md without opening run folders.
```
