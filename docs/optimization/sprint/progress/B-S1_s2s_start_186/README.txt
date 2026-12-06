C:\work\s2s_start - THE WHOLE CASE'S LINES FOR A PERSON ON MACHINE B (amendment 186, 186.3, item 5 (b))
Prepared by B-S1 on Sat 5 Dec 2026; nothing here has been started. Haochen starts every step by hand (185.1, item 6 (c));
B-S1 starts none of them, not even with -Trial (185.4, item 6). A refusal starts nothing: tell B-S1 its message.
Changed by B-S1 for amendment 189, 189.2 (5 Dec): the chain's line, the window's and the key file's S2S_ names, the gate's
message, a stop at a second chain folder, the STEP 6 line, fill_person.py's refusals, and the lines below on how to start.
Changed by B-S1 for amendment 190, 190.6, item 3 (6 Dec): the last lines of steps 5 and 5b by the launcher's exit, step 5b's
-NonInteractive, its word, its window and its once, and step 6 after a resume.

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

HOW EACH SCRIPT IS STARTED, AND WHAT FOLLOWS A STOP (amendment 189, 189.2, item 5)
  - Start each script only in the printed form powershell -NoProfile -ExecutionPolicy Bypass -File ..., never as
    .\script.ps1, with & or with a dot: otherwise the script's variables stay in the window, and the start helper refuses
    the next test there. Open a new window for a test.
  - After any refusal or a failed dry run, type nothing more and tell B-S1 the message. Copy the last screen lines of step 2
    into B-S1's chat: the chain's screen output is kept in no file.
  - After exit 1, 5 or 6 of a command a marker or a HYSYS may stay. Haochen alone clears them, after he told B-S1. The
    meaning of each exit stands in A-S1's part (8) and in the exit table of tools\sprint\run_case.py.
  - Where the window holds OPENAI_API_KEY, steps 2, 4, 5 and 5b print one fact line: it is set, and it wins over the key
    file (sketch2sim/config.py). No stop.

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
  3. Tell B-S1 in its chat: "the chain new_cs4_rec_<stamp> has ended". B-S1 reads the chain's folder and answers GO or NO GO
     for line A, with the reason (186.3, item 5 (c)). On NO GO nothing more is typed.
  4. On GO: powershell -NoProfile -ExecutionPolicy Bypass -File C:\work\s2s_start\3_lineA_dry.ps1 -Which whole -Chain new_cs4_rec_<stamp>
     Line A's dry run, no search: it stores the line once and prints the line of step 5 with the search's name.
  5. The line that step 4 printed: ...\4_lineA_start.ps1 -RunName new_whole_search_rec_<stamp> -Folder C:\work\s2s_run_cs4
     The search of record; the window waits for the launcher. Do not close the window, press no Ctrl+C, and keep the machine
     awake (70.3, item 3). The rehearsals took about 6 to 8 hours; the outer limit is about 34 hours (1190 and 836 minutes;
     188.5, item 1). If the window closes or a Ctrl+C happens, type nothing and tell B-S1. A second start of the same folder
     is refused. Its last lines differ by the launcher's exit (190.6, item 3): after exit 0, tell B-S1 the exit, then step 6
     with the line that it prints; after exit 9, stop, tell B-S1, type neither step 5b nor step 6, and wait for the advising
     session's word, which says 5b or 6; after any other exit, report it, type nothing, and leave the marker as it is.
  5b. ONLY AFTER EXIT 9, AND ONLY ON THE ADVISING SESSION'S WORD (188.9, item 3; A-S1's parts (8) and (12)), in the same
     window: powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass -File C:\work\s2s_start\6_lineA_resume.ps1 -RunName new_whole_search_rec_<stamp> -Word '<the word: its amendment and item, or its message and hour>'
     Copy the word as the advising session gives it, with no apostrophe and no double quote in it (-NonInteractive makes a
     missing -Word an error, not a prompt; 190.6, item 3).
     The same stored line once more in the same folder. It checks A-S1's four conditions (the start's ended names F1's stop
     at the session's restart limit; no marker and no AspenHysys left; the same folder, commit, line and run folder; the
     word, once), the two protected cases at their pins and the worktree's key file (its existence), and stops where one
     fails; every check comes before its first line of resume.txt. Press no Ctrl+C and do not close the window; the search
     does not run again; F1 has up to 836 minutes from its start; keep the machine awake (190.6, item 3).
     Once: a launcher that ends at once uses up the one resume (Start-Process makes resume.out.txt). If the resume's launcher
     ends with any exit other than 0, the one resume is used: report to B-S1, type nothing more, and leave the marker as it
     is. After exit 0, tell B-S1 the exit, then step 6 with the line that it prints. After exit 9 again, stop, tell B-S1,
     and type neither step 5b (a second resume is refused) nor step 6 before the advising session's word.
  6. Tell B-S1 the launcher's exit. Run 5_record_check.ps1 after exit 0 alone (of step 5, or of 5b); after any other exit
     tell B-S1 the exit and wait for the advising session's word (after an exit 9 the record check cannot pass: its item 1
     needs an ended that begins with done:, and its output file would block the resume). The line that step 5 (or 5b)
     prints after exit 0 alone, with the chain's own run folder taken from the stored line's --base:
     powershell -NoProfile -ExecutionPolicy Bypass -File C:\work\s2s_start\5_record_check.ps1 -RunName new_whole_search_rec_<stamp> -Chain new_cs4_rec_<stamp> -Folder C:\work\s2s_run_cs4
     It fetches in the copy (git fetch -q origin --tags), then runs the record check: no HYSYS, no model call. Its item 1
     says TAG PENDING until a tag sprint-freeze holds the commit: that is no fault, the tag of the nine runs is test-freeze.
     After a resume (resume.out.txt in the run's logs folder), it demands exactly one line "launcher exit" in resume.txt and
     prints it; otherwise it stops with "the resume has not ended" (190.6, item 3).

WHAT THE SCRIPTS REFUSE (among other things)
  a marker in the copy's, the worktree's or the main checkout's logs\notes_*; a HYSYS, or a pytest, chain or launcher
  process (the gate's message names each: the marker's path, AspenHysys, or the process's kind and id); a model or effort
  variable of the fork in the window (185.3, item 6); any other S2S_ name in the window but S2S_LOOP_CALL_LIMIT and, in
  steps 4, 5 and 5b, the stored line's two (S2S_OPTIM_LIVE_LLM, S2S_LLM_TIMEOUT), each named with the line that clears it
  (189.2, item 3); a line of the worktree's key file that names an S2S_ variable (steps 2 and 4; of each line only the name
  before its first = is read); a code folder that is not at the commit or not clean; no key file in the worktree (steps 2,
  4 and 5b check that it exists); a chain folder new_cs4_rec_* in the worktree without -SecondChain (step 2); a fork table or
  effort, read once in the run's own
  environment, other than 187.2, item 2's (step 2); F62-1's folder or its copy not equal to R-S1's list (step 2); a
  protected case not found once in the copy, or not at its pinned
  SHA-256 (steps 1, 2 and 5b); the copy not a full clone detached at the commit that the tag names, or its status other than
  the one untracked protected case (step 1); a resume without -Word, without one exit 9 of step 5 whose ended names F1's
  stop at the session's restart limit, after a record check, with a stored line other than the started one, or a second
  resume (step 5b); after a resume, a resume.txt without exactly one line "launcher exit" (step 6).
  S2S_LOOP_CALL_LIMIT is not refused: each script removes it from its own process (the build's default pool).
