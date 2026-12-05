# Restart of computer A on a brand-new account, after a restart of the machine: one prompt (Saturday 5 December 2026)

Use this once, for the switch of Saturday 5 December 2026. It was written at about 13:40 UTC on Haochen's words of that hour (`briefs/AMENDMENTS.md`, amendment 177, 177.3, item 1). For this switch it takes the place of part 1 of `9_RESTART_computer_A.md`. Part 2 of that file, the guide for the two custodian sessions for test inputs, holds unchanged: only you start those, when you need them.

What is different from the earlier switches: the account is new, so no session of the old account is continued. The new advising session starts every stream of computer A again, each from its own progress note.

## Before you restart

1. The old advising session has told you "restart now". Every stream of computer A has then written its RESUME block, pushed and stopped.
2. No search runs on computer A, and no marker stands.
3. Laptops B and C are not part of this. Their sessions go on, and they read amendment 177.

## The steps

1. Restart computer A.
2. Open the Claude app and sign in with the new account.
3. Open a new Claude session on the folder `C:\work\Sketch2Simulation_FYR_fork`. Use the model and effort of the old advising session (Fable 5.2, effort max, with ultracode on). If the new account does not offer that model, take the strongest one it offers.
4. Copy everything inside the grey box. Paste it as the first message. Change nothing in it.
5. Paste nothing else on computer A. The new advising session reads for some minutes, starts the streams and reports to you.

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

Added for this restart (Haochen's words of Saturday 5 December, about 13:20 UTC: a brand-new account, a prompt as before that restarts the session and its sub-sessions, and a restart of machine A):
A. The state folder is the one that startup/9_RESTART_computer_A.md names in part 1, item A. Its state file is SPRINT_EXECUTION_STATE.md. That file is very long: never read it whole. Find its last heading that holds the words "HAND-OVER BLOCK" (entry 235, of Sat 5 Dec, 13:33 UTC) and read from there to the end. That block binds you: its section B holds the rules that never bend, among them folders and files that you must never open, and how the audit of rule 20 is run and shown.
B. Do not read the pages whole either. briefs/AMENDMENTS.md has thousands of lines: read amendments 174 to 177 and any later one (find a heading with a search for a line that begins "## 177. "), and look up an older amendment only when a text cites it. Of PARTS.md read sections 1 and 2 and a row only when you work on it. Read RULES.md and TIMELINE.md whole. Read of STRUCTURE.md and of START_PROMPTS.md the sections that your task names.
C. Where the hand-over block differs from the paragraphs above, the block wins. Two examples: nobody on machine A pauses for the usage (Haochen's word), and the baseline of the audit is the one the block names.
D. Haochen tells you now, with this message, to start the build sessions of machine A (duty 8), in the order of the block's section E, item 1: A-S1 first, alone, at once after you have read the block and amendment 177; then P-S1 and B-S2; then A-S3, R-S1 and the custodian of the cs4 sheet. Every session of the old account is retired: never continue or message one. Start a new session for each stream on the stream's own folder, as section D of START_PROMPTS.md names it, with the short first message of section A, point 10; model Opus 5.5, effort max, no ultracode. Tell each stream in its first message to read its RESUME block and amendment 177, and what the block says is owed by it. Do not start A-S2 (parked), K-S1, K-S2 or W-S1 unless an amendment gives one of them an order.
E. Start no session for laptop B or C from here: B-S1, its helpers, C-R, the suite runner, the outside reviewer and the prompt reader run there. Do not start the paper session.
F. Never start a custodian of test inputs, and never ask for, read or pass on its folder. Only Haochen starts those two sessions (startup/9_RESTART_computer_A.md, part 2). Remind him of them in one line when a test's chain run comes near (amendment 177, 177.1, item 5).
G. No search runs on machine A now. When Haochen starts a search of record in a PowerShell window of his own, its marker is a file logs\notes_A\HYSYS_IN_USE_*.md. While a marker stands, no pytest runs on machine A, and nobody moves, switches or cleans a worktree folder that the run uses.
H. Today's clock: machines B and C wait for the build with the backbone's start rule, machine C until 16:45 UTC and machine B until 18:00 UTC (amendment 177, 177.3). So start A-S1 first and read the rest while it works. The block's section E gives the order of everything else.
I. Set your own look timer (about every 2 hours). Read the clock with a command in the step that writes a time: the machine's clock is UTC. Tell Haochen only what he must decide or do. Your first report to him: what you read, which sessions you started, and what he must decide or do next.
```

After you send it, the new advising session reads the hand-over block, starts A-S1 and then the other streams, and reports to you. The next thing it brings you is the stop time's draft (about 18:00 to 19:00 UTC), then the question for the second merge.

## The two custodian sessions for test inputs

Nothing changes: `9_RESTART_computer_A.md`, part 2, is the guide, and only you start them. On the new account each is a new session on its own folder; each reads its own notes there first. You need the custodian of a test when that test's chain run has made its prompt audit (amendment 177, 177.1, item 5): the custodian runs the aid there and gives you the table of counts, and you paste the table to the advising session.
