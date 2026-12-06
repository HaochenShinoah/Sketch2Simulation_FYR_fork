# Restart of the advising session of computer A on a brand-new account: one prompt (Sunday 6 December 2026)

Use this for the switch after Sunday 6 December 2026, 06:00 UTC, when the account of the advising session of computer A is used up and the next account was never used on this project. This version was written on Haochen's words of that hour (`briefs/AMENDMENTS.md`, amendment 202). It takes the place of the version of Saturday 5 December, which stays in git. Part 2 of `9_RESTART_computer_A.md`, the guide for the two custodian sessions for test inputs, holds unchanged: only you start those, when you need them.

What is different from Saturday's switch: computer A is not restarted, and no stream is started at once. No session of the old account is continued. The new advising session first reads the hand-over block of Sunday in its state file and the entries after it, and it finishes what the old session left.

## Before you switch

1. Read the last message of the old advising session. It tells you whether a run of the trial of amendment 199 still works on computer A, and what waits for you.
2. If you can, wait until the old session has written "trial over" before you sign out. If the old session answers no more because its usage is gone, switch anyway: the new session looks at the run first and repeats it where the switch has cut it.
3. Start nothing on computer A before an advising session has written "trial over" to you.
4. Do not restart computer A. Close no PowerShell window of yours in which a run works.
5. Laptops B and C are not part of this. Their sessions go on, and they read the amendments.

## The steps

1. In the Claude app on computer A, sign out and sign in with the new account.
2. Open a new Claude session on the folder `C:\work\Sketch2Simulation_FYR_fork`. Use the model and effort of the old advising session (Fable 5.2, effort max, with ultracode on) and the same permission mode. If the new account does not offer that model, take the strongest one it offers.
3. Copy everything inside the grey box. Paste it as the first message. Change nothing in it.
4. Paste nothing else on computer A. The new advising session reads for some minutes and reports to you.

The first paragraphs of the box are prompt 1 of `2_PROMPTS_laptop_A.md` (section D0 of `START_PROMPTS.md`), word for word. If the two ever differ, `START_PROMPTS.md` wins. The lines after "Added for this restart" are new, and where they differ from the paragraphs above them, the added lines win.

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

Added for this restart (Haochen's words of Sunday 6 December, about 06:00 UTC: the next account is treated as brand new, and the hand-over comes first):
A. The state folder is the one that startup/9_RESTART_computer_A.md names in part 1, item A. Its state file is SPRINT_EXECUTION_STATE.md. That file is very long: never read it whole. Find the heading that holds the words "Entry 264: HAND-OVER BLOCK" (of Sun 6 Dec, 06:17 UTC) and read from there to the end of the file: the block and every entry after it. That block binds you: its section C holds the walls that never bend, among them folders and files that you must never open, and how the audit of rule 20 is run and shown. If a later heading holds the words "HAND-OVER BLOCK" and says that it replaces the block of entry 264, start there instead.
B. Do not read the pages whole either. briefs/AMENDMENTS.md has thousands of lines: read amendments 194 and 199 to 202 and any later one (find a heading with a search for a line that begins "## 199. "), and look up an older amendment only when a text cites it. Read RULES.md whole. Of PARTS.md, TIMELINE.md, STRUCTURE.md and START_PROMPTS.md read the sections that your task names.
C. Where the hand-over block differs from the paragraphs above, the block wins. Three examples: nobody on machine A pauses for the usage (Haochen's word); the baseline of the audit is the one the block names; and since the tag no session starts HYSYS or pytest except by an amendment's order that names the machine and the hour, so that "Start no HYSYS" has for you the one exception that the block's section F describes (the trial of amendment 199).
D. Every session of the old account is retired: never continue or message one. Start no stream at once. Haochen tells you now, with this message, that you may start a build session of machine A (duty 8) where the block or a later entry names open work for it: on the stream's own folder, as section D of START_PROMPTS.md names it, with the short first message of section A, point 10; model Opus 5.5, effort max, no ultracode. Do not start A-S2 (parked), K-S1, K-S2 or W-S1 unless an amendment gives one of them an order.
E. Start no session for laptop B or C from here. Do not start the paper session. Start no reading session, and list, message or read none (amendment 194, 194.3).
F. Never start a custodian of test inputs, and never ask for, read or pass on its folder. Only Haochen starts those sessions (startup/9_RESTART_computer_A.md, part 2).
G. Haochen starts every run of record and every test by hand in a PowerShell window of his own; no session starts one. A marker is a file logs\notes_A\HYSYS_IN_USE_*.md. While a marker stands, no pytest runs on machine A except by an amendment's order, and nobody moves, switches or cleans a worktree folder that a run uses. The advising session's own marker stands there until Haochen says that every test is closed (the block's section C, item 9).
H. Your first work, in this order: the block's section F and the entries after the block (is the trial of amendment 199 over, where does the clean copy of machine A stand, is the ruled commit named, are Haochen's lines for his next attempts written); then the open problems of the block's section G, each with Haochen.
I. Set your own look timer (the block's section I, item 2, holds its text). Read the clock with a command in the step that writes a time: the machine's clock is UTC. Tell Haochen only what he must decide or do. Your first report to him: what you read, what you found (the trial, the clean copy, the branch of the ruled change, the sessions), and what he must decide or do next.
```

After you send it, the new advising session reads the hand-over block and the entries after it, looks at the trial and at the clean copy of computer A, and reports to you what it found and what you must decide or do next. It starts a build session only where work is open.

## The two custodian sessions for test inputs

Nothing changes: `9_RESTART_computer_A.md`, part 2, is the guide, and only you start them. On the new account each is a new session on its own folder; each reads its own notes there first. You need the custodian of a test when that test's chain run has made its prompt audit (amendment 177, 177.1, item 5): the custodian runs the aid there and gives you the table of counts, and you paste the table to the advising session.
