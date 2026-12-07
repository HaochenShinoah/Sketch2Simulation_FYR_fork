# Start here: Wednesday 2 December 2026, afternoon

This folder holds everything you need to start the afternoon: one checklist, and every prompt you paste. You need no other file.

| File | What it is |
|---|---|
| `1_CHECKLIST.md` | Every step in order, for computer A and for laptops B and C: the commands, the copies by hand, the checks, and what to do if a step fails |
| `2_PROMPTS_laptop_A.md` | The prompts for computer A after the account change: the adviser's successor first, then each stream |
| `3_PROMPT_laptop_B.md` | The one prompt for laptop B (the builder, stream B-S1) |
| `4_PROMPTS_laptop_C.md` | The one prompt for laptop C (stream C-R; stream R-S1 stays on computer A) |
| `5_PROMPTS_later.md` | Prompts for later: the custodian of test inputs today at 16:00; the readers of test attempts on Friday evening |
| `6_PROMPTS_extra_laptop_C.md` | Two extra prompts for laptop C from Wednesday evening: a suite runner and an outside reviewer (amendment 16C) |
| `7_PROMPT_more_tests_custodian.md` | One more prompt for the custodian of test inputs from Wednesday evening: the six candidate tests (amendment 20) |
| `8_PROMPT_prompt_reading.md` | One prompt for laptop C: the prompt reading of `KNOWLEDGE_FLOW.md`, section 2, row 7 (b), before the tag and again before the first run of record (amendment 21A) |
| `9_RESTART_computer_A.md` | For every account switch on computer A: the one prompt that restarts the advising session and tells it to start the streams of computer A, and the guide for the two custodian sessions for test inputs, which only you start (amendment 23) |
| `10_PROMPTS_handbook_sessions.md` | The prompts for the two handbook sessions on computer A, K-S1 (the handbook retrieval tool) and K-S2 (the handbook cards), from Friday 4 December (amendment 119) |
| `11_PROMPT_case_workbook.md` | The prompt for the case workbook session on computer A, W-S1, from Friday 4 December (amendment 123) |
| `12_RESTART_computer_A_new_account.md` | For a switch of the advising session of computer A to a brand-new account, in its version of Monday evening, 7 December 2026 (amendment 232): the one prompt that starts the advising session again while your case-study runs go on. Computer A is not restarted. The new session reads the hand-over block of Monday evening in its state file, starts the successor of the build session for the workbook inputs and a paper session, and reports to you. You restart the reading sessions yourself. The versions of Sunday (amendments 202 and 207) stay in git |
| `13_PROMPT_custodian_all_tests.md` | From Saturday 5 December: the one prompt for the one custodian session for the test inputs of all eight test sets, which only you start. It covers the checks of the files, the lines of the freeze page before the tag, and the checks before an attempt (amendment 179, 179.10). It takes the place of the guide in `9_RESTART_computer_A.md`, part 2, for the work before the tag. |
| `14_PROMPT_prompt_reading_3.md` | From Saturday 5 December: the one prompt for laptop C for the prompt reading before the tag (reading 3, on the build 61ca97d). Its list holds 40 items in place of the 19 of file 8: the handbook cards, the card instruction files, the code that writes a card block and the fork's own prompts are on it. A second session continues from the note with the same box (amendment 183) |
| `15_PROMPT_reading_session.md` | From Sunday 6 December: one prompt for each machine for the reading session of the runs of the paper. You open it by hand on machines A, B and C, on the folder `C:\work\attempts_clone`. It looks at a run's stage lines, runs the reading tool `tools/paper/run_measures.py` on a finished run after your line, and opens no file of a run and no result file (amendments 186, 188, 190, 193, 194, 195 and 197) |
| `16_GUIDE_case_study_runs.md` | From Monday 7 December: your guide in numbered steps for the seven case-study runs (`cs4` and `Test1` to `Test6`) from a clean clone of the ruled commit on machines A, B and C: the clone and its checks, the starts by `case_studies\run_case_study.ps1`, what the window shows, and what to do after an end or a stop (amendment 222) |
| `17_PROMPT_reading_session_case_studies.md` | From Monday 7 December: the start text of the reading session of the case-study runs, one for each machine. You open it by hand on the folder `C:\work\s2s_reading`. It tells you where each run stands (chain or search, and the stage) and reports a run after its end or stop (amendment 222) |
| `18_PROMPT_workbook_inputs.md` | From Monday 7 December: the prompt for the workbook inputs session on computer A, W-S2. The advising session starts it through the app, so you paste nothing. It builds the converter from workbooks to the JSON inputs as the first step of the run script, a workbook for the source file, and the folder `case_studies_excel` with the seven cases in workbooks (amendment 226) |
| `19_GUIDE_reading_a_run.md` | From Monday 7 December: how to read the output of one finished run, for a reader who is new to the project: the level, the result files of the search in reading order, the base case and how the chain built it, how the run went, and the traps; every line only reads (amendment 232) |
| `20_RESTART_laptop_B_light_watch.md` | From Monday 7 December, evening: for the switch of the session of laptop B to a new account with little usage left. It holds your steps on laptop B and the one start text for a new session there with a small duty, the light watch: one script reads the memory of laptop B once a minute, and the session works only at a memory warning, once in four hours for one line, or when you write to it. It builds nothing. For this switch it takes the place of file 3 (amendment 233) |

On laptops B and C you can read these files in a browser before the clone exists:
https://github.com/HaochenShinoah/Sketch2Simulation_FYR_fork/tree/sprint/dec7/docs/optimization/sprint/startup

## The afternoon in eight steps

1. Computer A: switch the Claude app to the next account. (Checklist step 3.)
2. Computer A: start the adviser's successor with prompt 1 of file 2, and give it the path of the state folder. (Step 4.)
3. Computer A: make the custodian's clone; copy the key file into the folders named; start every stream of computer A, or tell the successor to start them. (Steps 5 to 7.)
4. Laptops B and C: first check that Git and Python 3.13 are there, and install them if they are not (steps 9a to 9d). Then the install of the project, five commands on each. Copy the files by hand while it installs. (Steps 9 to 14.)
5. Laptops B and C: the checks and the test suite. (Steps 15 to 19.)
6. All three machines: open HYSYS on all three at once (the licence check). Then copy the key file to B and C. (Steps 20 to 22.)
7. Laptop B: start B-S1 with file 3. Laptop C: start C-R only, with prompt 2 of file 4; never R-S1. (Steps 23 and 24.)
8. 16:00, computer A: start the custodian of test inputs with prompt 1 of file 5. (Step 26.)

## Already decided

On 2 December at about 12:20 you confirmed nine decisions. Amendment 11 in `docs/optimization/sprint/briefs/AMENDMENTS.md` records them, and the sessions read it at their start. You do not need to repeat them to any session. At about 14:25 you confirmed amendment 12 and gave computer A more work: amendment 13 records it (R-S1 stays on computer A; all of computer A's streams run at the same time).

## Three rules that never change

1. Only you copy the key file `.env`. Never through a chat, a session, git, e-mail or a cloud folder.
2. Never type a command that is meant for laptop B or C on computer A. The one command for computer A is the custodian's clone (checklist step 5).
3. A merge into `sprint/dec7` and a tag happen only on your word.

## If you are unsure

Ask the adviser's successor on computer A. It has the plan, the state of every stream and the open points.

The prompts in files 2 to 5 are copies of `docs/optimization/sprint/START_PROMPTS.md` as it stands in the same commit as this file (made equal again on 2 December, about 15:10, for amendment 13). If they ever differ, `START_PROMPTS.md` wins.
