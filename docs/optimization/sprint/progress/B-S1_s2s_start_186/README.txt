C:\work\s2s_start - THE WHOLE CASE'S LINES FOR A PERSON ON MACHINE B (amendment 186, 186.3, item 5 (b))
Prepared by B-S1 on Sat 5 Dec 2026; nothing here has been started. Haochen starts every step by hand (185.1, item 6 (c));
B-S1 starts none of them, not even with -Trial (185.4, item 6). A refusal starts nothing: tell B-S1 its message.

WHAT LIES HERE
  tpl\            the six scripts' templates, their places marked @@...@@. A template is never started.
  fill_person.py  B-S1's filler. When the amendment that names the tag's commit stands, B-S1 writes
                  1_worktree.ps1, 2_chain.ps1, 3_lineA_dry.ps1, 4_lineA_start.ps1, 5_record_check.ps1 and
                  6_lineA_resume.ps1 into this folder from tpl\ and says so in its note and in its chat. Until then there
                  is no script here to start.
  tools\          the small readers that the scripts call: read_table.py (the fork's table and effort in the run's own
                  environment), least_deadline.py (the build's least --deadline-min for the chain's line), check_f62.py with
                  r_s1_fork62_list.json (the stored fork against R-S1's list), beds_read.py (the beds after the chain).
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

THE STEPS (in one PowerShell window on machine B; each script checks before its line, stops with a message where a check
fails, and reports after its line)
  0. The clean copy C:\work\s2s_run stands, by the numbered steps that the advising session gives when the tag stands.
  1. powershell -NoProfile -ExecutionPolicy Bypass -File C:\work\s2s_start\1_worktree.ps1
     Then BY HAND: copy C:\work\s2s_run\.env into C:\work\s2s_run_cs4\.env (188.3, item 4: the worktree is its own root,
     and the code reads the key file there, never from the copy).
  2. powershell -NoProfile -ExecutionPolicy Bypass -File C:\work\s2s_start\2_chain.ps1 -Trial
     (every check, F62-1 copied once and checked, the line printed, nothing started), then the same line without -Trial:
     the chain to dry_run, with the stored fork (187.2, item 5). It names its run folder new_cs4_rec_<stamp>.
  3. Tell B-S1 in its chat: "the chain new_cs4_rec_<stamp> has ended". B-S1 reads the chain's folder and answers GO or NO GO
     for line A, with the reason (186.3, item 5 (c)). On NO GO nothing more is typed.
  4. On GO: powershell -NoProfile -ExecutionPolicy Bypass -File C:\work\s2s_start\3_lineA_dry.ps1 -Which whole -Chain new_cs4_rec_<stamp>
     Line A's dry run, no search: it stores the line once and prints the line of step 5 with the search's name.
  5. The line that step 4 printed: ...\4_lineA_start.ps1 -RunName new_whole_search_rec_<stamp> -Folder C:\work\s2s_run_cs4
     The search of record; the window waits for the launcher (about 8 to 8.5 hours). A second start of the same folder is
     refused; after an exit 9 nothing is typed, not step 6 either, before the advising session's word.
  5b. ONLY AFTER EXIT 9, AND ONLY ON THE ADVISING SESSION'S WORD (188.9, item 3; A-S1's parts (8) and (12)), in the same
     window: powershell -NoProfile -ExecutionPolicy Bypass -File C:\work\s2s_start\6_lineA_resume.ps1 -RunName new_whole_search_rec_<stamp> -Word '<the word: its amendment and item, or its message and hour>'
     The same stored line once more in the same folder. It checks A-S1's four conditions (the start's ended names F1's stop
     at the session's restart limit; no marker and no AspenHysys left; the same folder, commit, line and run folder; the
     word, once) and stops where one fails. A second resume is refused: if it ends 9 again, report and type nothing more.
  6. Tell B-S1 the launcher's exit (after an exit 9: only on the advising session's word, after 5b or in its place). Then:
     powershell -NoProfile -ExecutionPolicy Bypass -File C:\work\s2s_start\5_record_check.ps1 -RunName new_whole_search_rec_<stamp> -Chain new_cs4_rec_<stamp>
     It fetches in the copy (git fetch -q origin --tags), then runs the record check: no HYSYS, no model call.

WHAT THE SCRIPTS REFUSE (among other things)
  a marker in the copy's, the worktree's or the main checkout's logs\notes_*; a HYSYS, or a pytest, chain or launcher
  process; a model or effort variable of the fork in the window (185.3, item 6); S2S_LOOP_CALL_LIMIT; a code folder that is
  not at the commit or not clean; no key file in the worktree; a fork table or effort, read once in the run's own
  environment, other than 187.2, item 2's (step 2); F62-1's folder or its copy not equal to R-S1's list (step 2); a
  protected case not found once in the copy, or not at its pinned
  SHA-256 (steps 1 and 2); the copy not a full clone detached at the commit that the tag names, or its status other than
  the one untracked protected case (step 1); a resume without -Word, without one exit 9 of step 5 whose ended names F1's
  stop at the session's restart limit, after a record check, with a stored line other than the started one, or a second
  resume (step 5b).
