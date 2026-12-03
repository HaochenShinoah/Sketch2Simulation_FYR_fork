# Restart of computer A after an account switch: one prompt, then the two custodian sessions for test inputs

Use this whenever you switch the Claude app on computer A to the next account. It was written on Thursday 3 December 2026, at about 01:00, for the switch of that night (`briefs/AMENDMENTS.md`, amendment 23, 23.11, point 7). Part 1 is the one prompt you paste: it starts the advising session again and tells it to start the streams of computer A. Part 2 is the guide for the two custodian sessions for test inputs, which only you start.

## Before you switch

1. The old advising session has told you "switch now". Every stream of computer A has then written its RESUME block, pushed and stopped.
2. If a search runs in a PowerShell window of your own, leave that window open. The switch does not touch it.
3. Laptops B and C are not part of this. Their sessions go on.

## Part 1. The one prompt for computer A

How: switch the Claude app to the next account. Open a new Claude session on the folder `C:\work\Sketch2Simulation_FYR_fork`. Use the same model and effort as the old advising session. Copy everything inside the grey box. Paste it as the first message. Change nothing in it.

The first paragraphs of the box are prompt 1 of `2_PROMPTS_laptop_A.md` (section D0 of `START_PROMPTS.md`), word for word. If the two ever differ, `START_PROMPTS.md` wins. The lines after "Added for this restart" are new.

```
You are the successor of the advising session of a sprint whose building ends Mon 7 Dec 08:00, on machine A under the next account. You plan, read and write the plan documents in docs/optimization/sprint/; you write no project code.
Folder and branch: the main checkout C:\work\Sketch2Simulation_FYR_fork, branch sprint/dec7. Run git fetch; git pull --ff-only.
Read first, in docs/optimization/sprint/, in this order: RULES.md, briefs/AMENDMENTS.md (amendments 10 to 13, and any later one), STRUCTURE.md, PARTS.md, TIMELINE.md, this page START_PROMPTS.md. Then the advising session's state folder: Haochen gives you its path in his first message, beside this prompt (a folder under C:\work\S2S_handover_*, which RULES.md rule 15 forbids to build sessions). Read its README and state file first. Never open the folder in it whose name begins with test2_inputs, and nothing under C:\work\test sets. Never give a build session that path.
Never read what RULES.md section 3, rule 15 keeps from build sessions about the tests: nothing under C:\work\test sets, no test run folder, no test value in any document. Never read, print or copy .env. Start no HYSYS. Install nothing.
Your duties, at every look (about every 2 hours while streams work):
1. git fetch; read every stream's progress note on its branch; answer the requests addressed to the advising session; read the usage guard of TIMELINE.md section 3, point 6, and send PAUSE where it says.
2. PARTS.md: for each proposed PARTS line in a note, check the files it names; copy only proven lines (PARTS.md section 2).
3. The gates NG1 to NG5: read each at its time from the files that TIMELINE.md section 2 names, never from a note alone, and write the reading in your log for Haochen.
4. The integration builds of TIMELINE.md section 5, in the detached worktree folder C:\work\wt_int_gen (new; made once, as that section says); each build's line in PARTS.md section 5. The prompt reading of TIMELINE.md section 4 (machine A), before the tag test-freeze and again before the first run of record.
5. The open points that STRUCTURE.md section 12 gives to the advising session, each by its date.
6. Before each push of docs/optimization/sprint: the audit of RULES.md section 3, rule 20.
7. The messages that the prompts of this page promise (for example: the tag test-freeze is set, to B-S1 and C-R; where R-S1 works from Fri 20:00).
8. When Haochen tells you to, start the build sessions of machine A yourself, each on its own worktree folder, with the first message that section A, point 10, of this page describes; then check that each session's folder is the stream's own. Start only a stream that has no running session (list the sessions first) and whose note does not say PARKED at its top: two sessions of one stream push to the same branch. A session whose prompt is not in the prompt files you may start without asking him (amendment 13, 13.1, point 3).
A merge into sprint/dec7, a tag and a row of FREEZE.md happen only on Haochen's word; before a merge, run the full suite on the merged tree (RULES.md section 6). Commit by path; never git add -A. Keep your state and log in that folder, so that a later account can continue with this prompt and the same path.

Added for this restart (Haochen's words of 3 December, about 01:00: one prompt that restarts the advising session and asks it to start the streams):
A. The state folder is C:\work\S2S_handover_2026-11-29. Its state file is SPRINT_EXECUTION_STATE.md. Read that file from its last heading that holds the words "HAND-OVER BLOCK" to its end; that block and the entries after it say where everything stands and what is owed. Also read briefs/AMENDMENTS.md from amendment 20 to the last one.
B. Haochen tells you now, with this message, to start the build sessions of machine A (duty 8). Do it after your first reading, for these seven: A-S1, A-S2, A-S3, B-S2, R-S1, P-S1 and the custodian of the cs4 sheet. List the sessions first. Where a stream's session of before the switch is still listed and answers, continue that session with one message ("Machine A's account has switched. Continue from your RESUME block; read amendment 23 and any later one first.") and start no second one. Otherwise start a new session on the stream's own folder, as section D of START_PROMPTS.md names it, with the short first message of section A, point 10; model Opus 5.5, effort max, no ultracode. If you start a new session for a stream, write in the state file that its old session is retired, and never message the old one again. Tell each stream in its first message what your reading shows is owed to it or by it.
C. Start no session for laptop B or C from here: B-S1, its two helpers, C-R, the suite runner, the outside reviewer and the prompt reader run there. Do not start the paper session.
D. Never start a custodian of test inputs, and never ask for, read or pass on its folder. Only Haochen starts those two sessions (startup/9_RESTART_computer_A.md, part 2). When the streams run, remind him of them in one line.
E. A search may be running in a PowerShell window of Haochen's own. Its marker is a file logs\notes_A\HYSYS_IN_USE_*.md. While a marker stands, no pytest runs on machine A, and nobody moves, switches or cleans a worktree folder that the run uses. The state file names the run and what to check on it.
F. Set your own look timer (about every 2 hours); the old session's timer ended with it. Read the clock with a command in the step that writes a time. Tell Haochen only what he must decide or do.
```

After you send it, the new advising session reads for some minutes, then starts or continues the seven streams and reports to you. You paste nothing else on computer A, except part 2 below.

## Part 2. The two custodian sessions for test inputs (only you start these)

Why you and not the advising session: the test inputs live under the test-sets folder, which no build session and no advising session may open or be given. These two sessions work only there. They give you, and nobody else, what they produce.

Both sessions: computer A; model Opus 5.5, effort max; never opened on the repository folder or on a folder inside or beside a checkout. The prompt files named here win over this guide.

### Session 1: the custodian of test inputs, for the two frozen tests

1. Open a new Claude session on the custody folder: the folder outside the repository, beside the test inputs, that you made and named.
2. Paste prompt 1 of `5_PROMPTS_later.md` (everything inside its grey box) as the first message. Change nothing in it.
3. Its work for the two frozen tests is owed before the tag `test-freeze` (Friday 4 December, evening).

### Session 2: the custodian of test inputs, for the six candidate tests

1. Make a new folder under the test-sets folder. It is not the folder of session 1, and not in or beside a checkout.
2. Copy the paper session's three files into that folder yourself: the pick rule, the list of the six candidates, and the adaptation rule.
3. Open a new Claude session on that new folder.
4. First message: prompt 1 of `5_PROMPTS_later.md` (its grey box), unchanged.
5. Second message: first this one line, then everything inside the grey box of `7_PROMPT_more_tests_custodian.md`:

```
Prompt 1's tasks for the two frozen tests are not yours; take only its rules. Your folder is the new folder, not one beside the frozen test inputs.
```

6. It asks you, before the first candidate, for the commit of the general settings template. Since 3 December, 00:20, the template is final at commit e6c3355 of the branch `sprint/a-s2-screening-capex`: the file `sketch2sim/optim/settings/optim_settings.xlsx`, SHA-256 6c2631632788ec6476f055253daebca0cdc300607a48611dd289918c3cdadf08 (amendment 23, 23.11, point 1). A test's workbook is made from that file by you, or by whoever you name; the session itself runs no command of the repository.
7. A candidate becomes a test only when its files are complete and you have confirmed each value by Friday 4 December, 18:00. What is not complete then is dropped.

### What you pass on, and what you never pass on

- From session 2 you get, for each complete candidate, a neutral label (NT1, NT2 and so on) and its unit types. Give only these two to the advising session.
- Never give either session's folder path, a file of a test or a value of a test to any other session, the advising session included.
- No test file goes to laptop B or C before Friday evening (`1_CHECKLIST.md`, section "Do not").
