C:\work\s2s_start - THE WHOLE CASE'S LINES FOR A PERSON ON MACHINE B (amendment 186, 186.3, item 5 (b))
Prepared by B-S1 on Sat 5 Dec 2026; nothing here has been started. Haochen starts every step by hand (185.1, item 6 (c));
B-S1 starts none of them, not even with -Trial (185.4, item 6). A refusal starts nothing: tell B-S1 its message.
Changed by B-S1 for amendment 189, 189.2 (5 Dec): the chain's line, the window's and the key file's S2S_ names, the gate's
message, a stop at a second chain folder, the STEP 6 line, fill_person.py's refusals, and the lines below on how to start.
Changed by B-S1 for amendment 190, 190.6, item 3 (6 Dec): the last lines of steps 5 and 5b by the launcher's exit, step 5b's
-NonInteractive, its word, its window and its once, and step 6 after a resume.
Changed by B-S1 for amendment 192, 192.3 (6 Dec): the key's name, the account's names as a fact line, the key file's names in
steps 5 and 5b, the window's git and Python names, the lines that clear a name, and the lines on how to start and after a
stop.
Changed by B-S1 for amendment 193, 193.2 (6 Dec): step 6 reads the launcher's last exit and stops unless it is 0; step 5's
checks before its first line; the texts after an exit 9; steps 5, 5b and 6 in short sentences; the rules for a marker or a
HYSYS that stays, for the word of step 5b, for a launcher line that says run the same command, and for the stamp.
Changed by B-S1 for amendment 194, 194.5, item 7 (6 Dec): the advising session's word in steps 5b and 6 (and in step 5
after any other exit, 194.5, item 5), the first words of the line on a refusal, and one number for the search's length.
Changed by B-S1 for amendment 198, 198.2, item 4 (b) (6 Dec): under step 5 what its script checks and what it does not;
under steps 5 and 5b what to do while they run, and after a red error that follows the line 'launcher started'.
Changed by B-S1 for amendment 199, 199.5, item 1 (6 Dec): step 5's older sentence on the checks that come before the first
line of start.txt (193.2, item 2) struck.
Changed by B-S1 for amendment 203, 203.3, items 1 and 3 (6 Dec): the second try of line A, its four scripts and its lines
(the section THE SECOND TRY OF LINE A at the end); the first try ended with exit 11 and is kept as a step.

WHAT LIES HERE
  tpl\            the six scripts' templates, their places marked @@...@@. A template is never started.
  fill_person.py  B-S1's filler. When the amendment that names the tag's commit stands, B-S1 writes
                  1_worktree.ps1, 2_chain.ps1, 3_lineA_dry.ps1, 4_lineA_start.ps1, 5_record_check.ps1 and
                  6_lineA_resume.ps1 into this folder from tpl\ and says so in its note and in its chat. Until then there
                  is no script here to start.
  tools\          the small readers that the scripts call: read_table.py (the fork's table and effort in the run's own
                  environment), least_deadline.py (the build's least --deadline-min for the chain's line), check_f62.py with
                  r_s1_fork62_list.json (the stored fork against R-S1's list), beds_read.py (the beds after the chain).
  *_try2.ps1      the second try's copies of steps 4, 5, 5b and 6 (amendment 203), written by B-S1 with its make_try2.py;
                  see THE SECOND TRY OF LINE A at the end.
  README.txt      this page.

THE PLACES
  C:\work\s2s_run       the clean copy (186.2, item 5), FORK for these runs: its .venv is the interpreter, its tools\*\results
                        hold the two protected cases, and its logs\notes_B holds the runs' marker HYSYS_IN_USE_B-S1.md while
                        HYSYS runs (A-S1's line A for a person, part (11)).
  C:\work\s2s_run_cs4   its detached worktree at the tag's commit (186.2, item 6): the code folder and the window's folder;
                        its runs\ holds the run folders (186.2, item 7), which B-S1 reads; its .env is the key file.
  C:\work\s2s_run_cs4\runs\new_cs4_try_f62_20261203T2159Z
                        the copy of the stored fork F62-1 (187.2, items 5 and 6): step 2 copies it once from machine B's
                        main checkout and checks the folder and its copy against R-S1's list; the chain's --fork-from names
                        its fork folder.
  The fork's table for the runs is 187.2, item 2's: every role on gpt-6.2-astra, the effort max (the defaults of the code;
  nothing in the window and no line of the key file sets them).
  Every script takes -Folder (default C:\work\s2s_run_cs4) and finds the copy from it through git; it refuses the copy
  itself, a folder below the worktree's top, and a worktree of machine B's main checkout.

HOW EACH SCRIPT IS STARTED, AND WHAT FOLLOWS A STOP (amendment 189, 189.2, item 5)
  - Start each script only in the printed form powershell -NoProfile -ExecutionPolicy Bypass -File ..., never as
    .\script.ps1, with & or with a dot: started in another way, the names that a script sets (PYTHONPATH, S2S_LLM_TIMEOUT
    and others) stay in the window, and the start helper refuses the next test there. No right click with "Run with
    PowerShell": it closes the window at the end, and the messages are lost (192.3, item 7). Open a new window for a test.
  - Unless a line below says otherwise, after any refusal or a failed dry run, type nothing more and tell B-S1 the message.
    Copy the last screen lines of step 2 into B-S1's chat: the chain's screen output is kept in no file.
  - After a stop that prints lines Remove-Item Env:NAME, each on a line of its own: tell B-S1 the whole message first; type
    those lines only when B-S1 says so; then start the same step again (192.3, items 5 and 7).
  - After a stop of the gate that names a process: wait two minutes and start the same step again; if it stops again, tell
    B-S1 the process id (192.3, item 7).
  - If step 4 stops with "the logs folder exists": wait one minute and start step 4 again (192.3, item 7).
  - After exit 1, 5 or 6 of a command a marker or a HYSYS may stay. Leave them: Haochen clears them only on the advising
    session's word (193.2, item 5). The meaning of each exit stands in A-S1's part (8) and in the exit table of
    tools\sprint\run_case.py.
  - A launcher line that says run the same command is not for you (193.2, item 5).
  - A script's own exit code means nothing: read its last lines (193.2, item 7).
  - Where the window holds OPENAI_API_KEY, steps 2, 4, 5 and 5b print one fact line: it is set, and it wins over the key
    file (sketch2sim/config.py). No stop.
  - Steps 2, 4, 5 and 5b print one fact line that names which of OPENAI_BASE_URL, OPENAI_ORG_ID and OPENAI_PROJECT_ID the
    window holds and which a line of the key file sets (names only; no stop; 192.3, item 2). Steps 2 and 4 stop where
    neither the window nor a line of the key file names OPENAI_API_KEY: the key line has the form OPENAI_API_KEY=..., the
    name, the equal sign and the key, with nothing before the name (192.2, item 5; 192.3, item 1).

THE STEPS (in one PowerShell window on machine B; each script checks before its line, stops with a message where a check
fails, and reports after its line)
  0. The clean copy C:\work\s2s_run stands, by the numbered steps that the advising session gives when the tag stands.
  1. powershell -NoProfile -ExecutionPolicy Bypass -File C:\work\s2s_start\1_worktree.ps1
     Then BY HAND: copy C:\work\s2s_run\.env into C:\work\s2s_run_cs4\.env (188.3, item 4: the worktree is its own root,
     and the code reads the key file there, never from the copy).
     If step 1 stops after its line "the line:", tell B-S1. On the advising session's word the worktree is removed with
     git -C C:\work\s2s_run worktree remove C:\work\s2s_run_cs4, and step 1 starts again.
  2. powershell -NoProfile -ExecutionPolicy Bypass -File C:\work\s2s_start\2_chain.ps1 -Trial
     (every check, F62-1 copied once and checked, the line printed, nothing started), then the same line without -Trial:
     the chain to dry_run (--stop-after dry_run in its line, 189.2, item 1), with the stored fork (187.2, item 5). It names
     its run folder new_cs4_rec_<stamp>. Where a folder new_cs4_rec_* stands in the worktree already, it stops: a second
     start would begin a second live chain of record; its switch -SecondChain is given on the advising session's word alone.
  3. Tell B-S1 in its chat: "the chain new_cs4_rec_<stamp> has ended", with its exit and the last lines of the window (192.3,
     item 7). B-S1 reads the chain's folder and answers GO or NO GO for line A, with the reason (186.3, item 5 (c)); a GO
     gives the full line of step 4 with the chain's name in it (192.2, item 3). On NO GO nothing more is typed.
  4. On GO: powershell -NoProfile -ExecutionPolicy Bypass -File C:\work\s2s_start\3_lineA_dry.ps1 -Which whole -Chain new_cs4_rec_<stamp>
     Type the line that B-S1's GO gives (192.2, item 3). Line A's dry run, no search: it stores the line once and prints the
     line of step 5 with the search's name.
  5. The line that step 4 printed: ...\4_lineA_start.ps1 -RunName new_whole_search_rec_<stamp> -Folder C:\work\s2s_run_cs4
     The search of record; the window waits for the launcher: about 8 to 8.5 hours with a healthy F1 (186.2, item 3). Do
     not press Ctrl+C. Do not close the window. Keep the machine awake (70.3, item 3). If the window closes or a Ctrl+C
     happens: type nothing and tell B-S1. A second start of the same folder is refused: this folder was
     started once; step 5 does not start it again (193.2, item 5).
     Read the last line (193.2, item 4). EXIT 0: tell B-S1, then type the step 6 line that the script printed. EXIT 9:
     stop. Tell B-S1. Type nothing. Wait for the advising session's word. It tells you what to type next. Any other exit:
     stop. Tell B-S1. Type nothing. Leave the marker and any HYSYS. Wait for the advising session's word. It tells you
     what to type next (194.5, item 5).
     Step 5 is the script of the first fill. It checks the window's S2S_ names, the gate, the stored line, the dry run and
     its record. It does not check the key file, the git and Python names or the two protected cases. Steps 2 and 4
     checked the key file's S2S_ names. The launcher reads the protected cases itself (198.2, item 4 (b)).
     While step 5 or 5b runs, do not open start.txt or resume.txt in a program that locks files (for example Excel or
     Word). If a red error follows the line 'launcher started', the launcher still runs. Type nothing. Do not close the
     window. Tell B-S1 the process id from that line (198.2, item 4 (b)).
  5b. Only after EXIT 9, and only when the advising session's word says step 5b (188.9, item 3; A-S1's parts (8) and (12);
     193.2, item 4). In the same window. The word for step 5b gives the full line:
     powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass -File C:\work\s2s_start\6_lineA_resume.ps1 -RunName new_whole_search_rec_<stamp> -Word '<the word: its amendment and item, or its message and hour>'
     The advising session gives a word with no apostrophe and no double quote. Copy it exactly, between the single quotes
     after -Word (193.2, item 5; -NonInteractive makes a missing -Word an error, not a prompt; 190.6, item 3).
     The same stored line once more in the same folder. It checks A-S1's four conditions (the start's ended names F1's stop
     at the session's restart limit; no marker and no AspenHysys left; the same folder, commit, line and run folder; the
     word, once), the two protected cases at their pins and the worktree's key file, and stops where one fails; every
     check comes before its first line of resume.txt. The search does not run again; F1 has up to 836 minutes from its
     start (190.6, item 3).
     You can use step 5b one time. A resume that ends at once also uses it. Do not press Ctrl+C. Do not close the window.
     Keep the machine awake. If the window closes or a Ctrl+C happens: type nothing and tell B-S1; the one resume is used.
     When it ends: EXIT 0: tell B-S1, then type the step 6 line that it printed. Any other exit, also EXIT 9: stop. Tell
     B-S1. Type nothing. Leave the marker and any HYSYS. Wait for the advising session's word. It tells you what to type
     next (194.5, item 7).
     While step 5 or 5b runs, do not open start.txt or resume.txt in a program that locks files (for example Excel or
     Word). If a red error follows the line 'launcher started', the launcher still runs. Type nothing. Do not close the
     window. Tell B-S1 the process id from that line (198.2, item 4 (b)).
  6. Type step 6 only when the last line of step 5 or of step 5b says EXIT 0. Type the line that the script printed. Never
     type step 6 after EXIT 9 (193.2, item 4). The line, with the chain's own run folder taken from the stored line's --base:
     powershell -NoProfile -ExecutionPolicy Bypass -File C:\work\s2s_start\5_record_check.ps1 -RunName new_whole_search_rec_<stamp> -Chain new_cs4_rec_<stamp> -Folder C:\work\s2s_run_cs4
     In the lines of steps 5b and 6, new_whole_search_rec_<stamp> is the run folder that step 4 printed and
     new_cs4_rec_<stamp> the chain of step 2; the word for step 5b and the last line of step 5 or 5b give the full line
     (193.2, item 5).
     Before its gate and its fetch the script reads the last launcher exit: the one line "launcher exit" in start.txt, or
     after a resume (resume.out.txt in the run's logs folder) the one line in resume.txt. It stops unless that exit is 0
     (193.2, item 1). After that stop type nothing and tell B-S1. Wait for the advising session's word. It tells you what
     to type next (194.5, item 7). Where the exit is 0, the script fetches in the copy (git fetch -q origin --tags) and runs
     the record check: no HYSYS, no model call. Its item 1 says TAG PENDING until a tag sprint-freeze holds the commit:
     that is no fault, the tag of the nine runs is test-freeze.

WHAT THE SCRIPTS REFUSE (among other things)
  a marker in the copy's, the worktree's or the main checkout's logs\notes_*; a HYSYS, or a pytest, chain or launcher
  process (the gate's message names each: the marker's path, AspenHysys, or the process's kind and id); a model or effort
  variable of the fork in the window (185.3, item 6); any other S2S_ name in the window but S2S_LOOP_CALL_LIMIT and, in
  steps 4, 5 and 5b, the stored line's two (S2S_OPTIM_LIVE_LLM, S2S_LLM_TIMEOUT), each named with the line that clears it
  (189.2, item 3), and any git or Python name of the test helper's list but PYTHONPATH (steps 2, 4, 5 and 5b; 192.3, item 4);
  a line of the worktree's key file that names an S2S_ variable or a name of another form (steps 2, 4, 5 and 5b; of each line
  only the name before its first = is read; 192.3, items 3 and 6); neither the window nor a line of the key file naming
  OPENAI_API_KEY (steps 2 and 4; 192.3, item 1); a code folder that is not at the commit or not clean; no key file in the
  worktree (steps 2, 4, 5 and 5b check that it exists); a chain folder new_cs4_rec_* in the worktree without -SecondChain
  (step 2); a fork table or
  effort, read once in the run's own
  environment, other than 187.2, item 2's (step 2); F62-1's folder or its copy not equal to R-S1's list (step 2); a
  protected case not found once in the copy, or not at its pinned
  SHA-256 (steps 1, 2, 5 and 5b); the copy not a full clone detached at the commit that the tag names, or its status other than
  the one untracked protected case (step 1); a resume without -Word, without one exit 9 of step 5 whose ended names F1's
  stop at the session's restart limit, after a record check, with a stored line other than the started one, or a second
  resume (step 5b); a start.txt without exactly one line "launcher exit", after a resume a resume.txt without exactly
  one such line, or a last launcher exit other than 0 (step 6; 190.6, item 3; 193.2, item 1).
  S2S_LOOP_CALL_LIMIT is not refused: steps 2, 4, 5 and 5b remove it from their own process (the build's default pool);
  steps 1 and 6 hold no such line (192.3, item 7).

THE SECOND TRY OF LINE A (amendment 203, 6 Dec)
  The first try, new_whole_search_rec_20261206T0259Z, ended with exit 11 at 10:05:48 UTC: not of record, because the
  model's host did not answer the last agent's call. It is kept as a step. For it type nothing: neither step 5b nor step 6.
  Nobody changes, moves or deletes a file of its run folder or of its logs folder
  new_whole_search_rec_20261206T0259Z_logs (203.2, item 1). Never give a script of one try a run folder of the other:
  steps 4, 5 and 5b refuse it, but they write the refusal into that run's logs folder.
  Line A is started again as a second try of record, by Haochen's hand, at an hour of his choice: the same line,
  unchanged, at the tag, in a fresh run folder, with its dry run first. The chain is not run again: the dry run names
  the chain of step 2, new_cs4_rec_20261206T0147Z. No code changes and no flag is added. Nothing is set in the window
  that the first try did not have (203.2, items 2 and 3).
  The second try has its own scripts of steps 4, 5, 5b and 6: 3_lineA_dry_try2.ps1, 4_lineA_start_try2.ps1,
  6_lineA_resume_try2.ps1 and 5_record_check_try2.ps1. Each is a copy of its first script and differs from it in two
  names alone, each replaced wherever it stands in the script: the run folder new_whole_search_rec2_<stamp> in place of
  new_whole_search_rec_<stamp>, so that its log files lie in new_whole_search_rec2_<stamp>_logs (203.3, item 1); and the
  four scripts' names, each replaced by its second try's name, in the lines of the next step that the scripts print (3
  lines) and in comments (7 lines), so that each copy prints the line of the next copy (beyond the letter of 203.3, item
  1). The copies' comments are the first scripts' comments with these two renames. Every rule above holds for the copies
  as for the first scripts. The first scripts stay as they are.
  In the second try type only this section's lines and the lines that the _try2 scripts print. Never type
  3_lineA_dry.ps1 or 4_lineA_start.ps1 again, and do not bring back earlier lines with the arrow keys. Where a rule
  above says start step 4 again, that is 3_lineA_dry_try2.ps1.
  Steps 4 and 5 of both tries are the scripts of the first fill (step 4 with its fix of 6 Dec, 02:47 UTC). They check
  the window's S2S_ names and its model and effort names, the gate, and in step 4 that the key file exists and names no
  S2S_ variable; they print the fact line on OPENAI_API_KEY. They do not check the window's git and Python names, print
  no line on the account's names, and do not stop where no OPENAI_API_KEY is named: where the sections above say so of
  steps 4 and 5, it holds for step 5b alone.
  Keep machine B awake, on power and on its network until step 5 prints its last line: about 7 hours, maybe longer
  (203.4, item 2).
  OPENAI_API_KEY is set for the Windows account (its user scope): the first try's window held it (steps 4 and 5 each
  printed the fact line "the window holds OPENAI_API_KEY"), and a new PowerShell window holds it as well. Type the
  second try in a new PowerShell window, or in the first try's window if it is still open. Never type the key, or a line
  that sets it. If step 4 of the second try prints no such fact line, type nothing more and tell B-S1.
  4. powershell -NoProfile -ExecutionPolicy Bypass -File C:\work\s2s_start\3_lineA_dry_try2.ps1 -Which whole -Chain new_cs4_rec_20261206T0147Z
     The dry run is the check before the start (203.2, item 4). Go on only where its lines show "dry run: ... UTC, exit
     0", the launcher's sentence "dry run: every check passed; no HYSYS started", no line above the last one that says
     "this folder is not started", and as the last line the line of step 5. Otherwise type nothing more and tell B-S1.
  5. In the same window, the line that step 4 printed as its last line:
     powershell -NoProfile -ExecutionPolicy Bypass -File C:\work\s2s_start\4_lineA_start_try2.ps1 -RunName new_whole_search_rec2_<stamp> -Folder C:\work\s2s_run_cs4
     <stamp> is the one that step 4 printed. The search of record; the window waits for the launcher, about 7 hours.
     All that step 5 above says holds. Read the last line (203.3, item 3). EXIT 0: tell B-S1, then type the step 6 line
     that the script printed (194.5, item 5). EXIT 9: stop. Tell B-S1. Type nothing. Wait for the advising session's
     word: it says step 5b, step 6 or line A again (194.5, item 6; 194.6). Any other exit: stop. Tell B-S1. Type nothing.
  5b. Only after EXIT 9 and only on the advising session's word, which gives the full line with
     C:\work\s2s_start\6_lineA_resume_try2.ps1 and the run folder new_whole_search_rec2_<stamp>.
  6. Only after EXIT 0 of step 5 or 5b of the second try: the line that it printed, with
     C:\work\s2s_start\5_record_check_try2.ps1.
