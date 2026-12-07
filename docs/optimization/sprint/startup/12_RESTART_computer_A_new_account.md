# Restart of the advising session of computer A on a brand-new account: one prompt (Monday 7 December 2026, evening)

Use this for the switch of Monday 7 December 2026, after 19:34 UTC, when the account of the advising session of computer A is used up. This version was written on Haochen's words of that hour (`briefs/AMENDMENTS.md`, amendment 232, section 232.10). It takes the place of the version of Sunday evening (amendment 207), which stays in git. Part 2 of `9_RESTART_computer_A.md`, the guide for the custodian sessions for test inputs, holds unchanged: only you start those, when you need them.

What is different from Sunday's switch: your case-study runs go on in your own PowerShell windows on machines A, B and C, and the switch does not touch them. The new advising session starts two sessions in its first turn, because you said so: the successor of the build session for the workbook inputs, and a paper session. You restart the reading sessions yourself. No session of the old account is continued.

## Before you switch

1. Read the last message of the old advising session. It tells you what runs and what waits for you.
2. Do not restart computer A. Close no PowerShell window of yours in which a run works. Your runs do not depend on the Claude app or on an account.
3. The old advising session's two watches (the memory of computer A, and the notes of machines B and C) end with it. The new session starts them again.
4. Laptops B and C are not part of this. Their sessions go on, and they read the amendments.

## The steps

1. In the Claude app on computer A, sign out and sign in with the new account.
2. Open a new Claude session on the folder `C:\work\Sketch2Simulation_FYR_fork`. Use the model and effort of the old advising session (Fable 5.2, effort max, with ultracode on) and the same permission mode. If the new account does not offer that model, take the strongest one it offers.
3. Copy everything inside the grey box. Paste it as the first message. Change nothing in it.
4. Paste nothing else on computer A at first. The new advising session reads for some minutes, starts the two sessions and reports to you.
5. What you pasted to the old session and what it had not answered yet, paste again to the new one: it cannot read the old chat.
6. The reading sessions are yours: on each machine where you want one, open it by hand with the start text of `17_PROMPT_reading_session_case_studies.md`, as before.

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

Added for this restart (Haochen's words of Monday 7 December, about 19:34 UTC: the account switches; the old session prepares the hand-over for the advising session, the build session and the paper session; he restarts the reading sessions himself):
A. The state folder is the one that startup/9_RESTART_computer_A.md names in part 1, item A. Its state file is SPRINT_EXECUTION_STATE.md. That file is very long: never read it whole. Find the heading that holds the words "HAND-OVER BLOCK of Monday evening" (of Mon 7 Dec) and read that entry and every entry after it. Then, as that block tells you, read of the entry whose heading holds "Entry 264: HAND-OVER BLOCK" the sections B, C, D and I, and of the entry whose heading holds "Entry 283: HAND-OVER BLOCK" the sections A and B: they bind you unchanged except where the block of Monday evening says otherwise. Section C of the block of entry 264 holds the walls that never bend, among them folders and files that you must never open, and how the audit of rule 20 is run and shown. The entries between are history: look one up only when a text cites it.
B. Do not read the pages whole either. briefs/AMENDMENTS.md has thousands of lines: read amendments 194, 205, 209, 215, 222 to 232 and any later one (find a heading with a search for a line that begins "## 232. "), and look up an older amendment only when a text cites it. Read RULES.md whole. Of PARTS.md, TIMELINE.md, STRUCTURE.md and START_PROMPTS.md read the sections that your task names.
C. Where a hand-over block differs from the paragraphs above, the block wins, and the block of Monday evening wins over the blocks of entries 283 and 264. Four examples: nobody on machine A pauses for the usage (Haochen's word); the building has ended and the dates of the paragraphs above are over: what counts now is the seven case-study runs that Haochen starts by hand from a clean clone on machines A, B and C, and the official test after all seven pass; since his first start on machine A no session runs pytest or HYSYS on machine A, except by an amendment that names machine A and the hour; and his clean clone C:\work\s2s_final and the reading sessions' folder C:\work\s2s_reading are his on every machine: you never open, list or change them.
D. Every session of the old account is retired: never continue or message one. Haochen tells you now, with this message, to start two sessions in this first turn (his words of 7 December, about 19:34 UTC, in the old session's words: prepare the build session, the paper session and the advising part): (1) the successor of the build session W-S2 (the workbook inputs), as a new session on W-S2's branch folder and branch, with the first message that amendment 232, section 232.10, item 4 gives; model Opus 5.5, effort max, no ultracode; (2) one paper session, the same way as on the earlier days, with the brief that section F of the block of Monday evening names; model Opus 5.5, effort max, fresh context, no worktree; detach it at once, and never list, read or message it afterwards. The app starts a session only on a turn that Haochen typed, and this is such a turn. Start no other stream: not A-S2 (parked), K-S1, K-S2, W-S1 or a fix session, and none of the older streams, unless an amendment gives one of them an order.
E. Start no session for laptop B or C from here. Start no reading session, and list, message or read none (amendment 194, 194.3): Haochen restarts them himself. Never list, read or message a paper session of an earlier account.
F. Never start a custodian of test inputs, and never ask for, read or pass on its folder. Only Haochen starts those sessions (startup/9_RESTART_computer_A.md, part 2).
G. Haochen starts every run by hand in a PowerShell window of his own; no session starts one, ends one or touches its folder. A marker is a file logs\notes_A\HYSYS_IN_USE_*.md. While a marker stands, no pytest runs on machine A except by an amendment's order, and nobody moves, switches or cleans a worktree folder that a run uses. The advising session's own marker stands there until Haochen says that every test is closed (section C, item 9, of the block of entry 264).
H. Your first work is section D of the block of Monday evening, in its order: start the two watches again; start the two sessions; fetch and read the notes of B-S1, C-R and W-S2; answer what Haochen has pasted or asks; give him the one line before his start of Test6 on machine A when its condition is met; report to him.
I. Set your own look timer (section I, item 2, of the block of entry 264 holds its text). Read the clock with a command in the step that writes a time: the machine's clock is UTC. Tell Haochen only what he must decide or do. Your first report to him: what you read, what you found (his runs on the three machines by the notes and by his words, the two new sessions), and what he must decide or do next.
```

After you send it, the new advising session reads the hand-over block, starts its watches and the two sessions and reports to you what it found and what you must decide or do next.

## The custodian sessions for test inputs

Nothing changes: `9_RESTART_computer_A.md`, part 2, is the guide, and only you start them. On the new account each is a new session on its own folder; each reads its own notes there first.
