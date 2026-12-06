# Restart of the advising session of computer A on a brand-new account: one prompt (Sunday 6 December 2026, evening)

Use this for the switch of Sunday 6 December 2026, after 19:50 UTC, when the account of the advising session of computer A is used up and the next account was never used on this project. This version was written on Haochen's words of that hour (`briefs/AMENDMENTS.md`, amendment 207). It takes the place of the version of Sunday morning (amendment 202), which stays in git. Part 2 of `9_RESTART_computer_A.md`, the guide for the two custodian sessions for test inputs, holds unchanged: only you start those, when you need them.

What is different from the morning's switch: the new advising session starts the four fix sessions of computer A again in its first turn, because you said so. No session of the old account is continued. The new advising session first reads the hand-over block of Sunday evening in its state file, and it finishes what the old session left.

## Before you switch

1. Read the last message of the old advising session. It tells you what runs on computer A and what waits for you.
2. Do not restart computer A. Close no PowerShell window of yours in which a run works.
3. The old session's own runs on computer A (its quick tests and its test suite) may end when you sign out. That is no harm: the new session looks at them first and starts again what the switch has cut.
4. Laptops B and C are not part of this. Their sessions go on, and they read the amendments.

## The steps

1. In the Claude app on computer A, sign out and sign in with the new account.
2. Open a new Claude session on the folder `C:\work\Sketch2Simulation_FYR_fork`. Use the model and effort of the old advising session (Fable 5.2, effort max, with ultracode on) and the same permission mode. If the new account does not offer that model, take the strongest one it offers.
3. Copy everything inside the grey box. Paste it as the first message. Change nothing in it.
4. Paste nothing else on computer A. The new advising session reads for some minutes, starts the four fix sessions and reports to you.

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

Added for this restart (Haochen's words of Sunday 6 December, about 19:50 UTC: the account switches, the hand-over comes first, and the new session starts the sub-sessions again):
A. The state folder is the one that startup/9_RESTART_computer_A.md names in part 1, item A. Its state file is SPRINT_EXECUTION_STATE.md. That file is very long: never read it whole. Find the heading that holds the words "Entry 283: HAND-OVER BLOCK" (of Sun 6 Dec, evening) and read that entry and every entry after it. Then, as that block tells you, find the heading that holds "Entry 264: HAND-OVER BLOCK" and read its sections B, C, D and I: they bind you unchanged except where the block of entry 283 says otherwise. Section C holds the walls that never bend, among them folders and files that you must never open, and how the audit of rule 20 is run and shown. Then read the entries 281 and 282. The entries 265 to 280 are history: look one up only when a text cites it.
B. Do not read the pages whole either. briefs/AMENDMENTS.md has thousands of lines: read amendments 194, 199 to 207 and any later one (find a heading with a search for a line that begins "## 205. "), and look up an older amendment only when a text cites it. Read RULES.md whole. Of PARTS.md, TIMELINE.md, STRUCTURE.md and START_PROMPTS.md read the sections that your task names.
C. Where a hand-over block differs from the paragraphs above, the block wins, and the block of entry 283 wins over the block of entry 264. Three examples: nobody on machine A pauses for the usage (Haochen's word); since 6 December eight sets of test inputs in one folder under C:\work\test sets are open to you as case studies, on Haochen's typed word, and everything else there stays closed (section B of the block of entry 283); and "Start no HYSYS" has for you the exceptions that the block of entry 283 names (your own quick tests of the case studies on machine A, by a worker script).
D. Every session of the old account is retired: never continue or message one. Haochen tells you now, with this message, to start the four fix sessions of machine A again in this first turn (his words of 6 December, about 19:50 UTC: "Remember to tell the new session to restart your subsessions"): FIX-D0E, FIX-AGENTS, FIX-LOOP and FIX-D0D, each as a new session on its own worktree, with the first message that section F of the block of entry 283 gives; model Opus 5.5, effort max, no ultracode. The app starts a session only on a turn that Haochen typed, and this is such a turn. Start no other stream: not A-S2 (parked), K-S1, K-S2 or W-S1, and none of the older streams, unless an amendment gives one of them an order.
E. Start no session for laptop B or C from here. Start no paper session unless Haochen asks for one in his own words; never list, read or message the one of the old account. Start no reading session, and list, message or read none (amendment 194, 194.3).
F. Never start a custodian of test inputs, and never ask for, read or pass on its folder. Only Haochen starts those sessions (startup/9_RESTART_computer_A.md, part 2).
G. Haochen starts every run of record and every test by hand in a PowerShell window of his own; no session starts one, with the one change that section A of the block of entry 283 names (the searches of the case studies on machine A, after the ruling, by your worker). A marker is a file logs\notes_A\HYSYS_IN_USE_*.md. While a marker stands, no pytest runs on machine A except by an amendment's order, and nobody moves, switches or cleans a worktree folder that a run uses. The advising session's own marker stands there until Haochen says that every test is closed (section C, item 9, of the block of entry 264).
H. Your first work is section E of the block of entry 283, in its order: look at what the switch has cut (the worker of the quick tests and the test suite) and start it again; start the four fix sessions; read the results that have come in; report to Haochen; then name the next ruled commit if the block's conditions are met.
I. Set your own look timer (section I, item 2, of the block of entry 264 holds its text). Read the clock with a command in the step that writes a time: the machine's clock is UTC. Tell Haochen only what he must decide or do. Your first report to him: what you read, what you found (the runs on machine A, the results of machine C, the four new sessions), and what he must decide or do next.
```

After you send it, the new advising session reads the hand-over block, looks at the runs on computer A, starts the four fix sessions and reports to you what it found and what you must decide or do next.

## The two custodian sessions for test inputs

Nothing changes: `9_RESTART_computer_A.md`, part 2, is the guide, and only you start them. On the new account each is a new session on its own folder; each reads its own notes there first. You need the custodian of a test when that test's chain run has made its prompt audit (amendment 177, 177.1, item 5): the custodian runs the aid there and gives you the table of counts, and you paste the table to the advising session.
