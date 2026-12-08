# Restart of the advising session of computer A on a brand-new account: one prompt (Tuesday 8 December 2026, evening)

Use this for the switch of Tuesday 8 December 2026, after about 16:30 UTC, when the account of the advising session of computer A is used up. This version was written on Haochen's words of that hour (`briefs/AMENDMENTS.md`, amendment 250). It takes the place of `12_RESTART_computer_A_new_account.md` (Monday evening), which stays in git. Part 2 of `9_RESTART_computer_A.md`, the guide for the custodian sessions for test inputs, holds unchanged: only you start those, when you need them.

What is different from Monday's switch: no run of yours goes on machine A, and the experiment queues of machines A and B have ended; the last experiment run may still go on machine C under its own session, which the switch does not touch. The new advising session starts one session in its first turn, because you said so: a paper session. Then it reports on the experiments, analyses the results and does the clean-up of the branch `release` with you. No session of the old account is continued.

## Before you switch

1. Read the last message of the old advising session. It tells you what is done and what is still owed to you.
2. Do not restart computer A.
3. The old advising session's watches and its look timer end with it. The new session starts its own.
4. Machines B and C are not part of this. Their sessions go on, and they read the amendments.

## The steps

1. In the Claude app on computer A, sign out and sign in with the new account.
2. Open a new Claude session on the folder `C:\work\Sketch2Simulation_FYR_fork`. Use the model and effort of the old advising session and the same permission mode. If the new account does not offer that model, take the strongest one it offers.
3. Copy everything inside the grey box. Paste it as the first message. Change nothing in it.
4. Paste nothing else on computer A at first. The new advising session reads for some minutes, starts the paper session and reports to you.
5. The old session still owed you two things: the second part of the walk through the tree, and the proposal for the clean-up. The new session knows this from the hand-over block; you do not need to paste your requests again.
6. When your copies of the seven runs are in `C:\work\runs7` on computer A, tell the new session; the same for the experiment runs in `C:\work\runs_exp`.

The box sends the new session to page 12 for the first part of its prompt. That part is prompt 1 of `2_PROMPTS_laptop_A.md` (section D0 of `START_PROMPTS.md`); if the two ever differ, `START_PROMPTS.md` wins. The lines after "Added for this restart" are new, and where they differ from that first part, the added lines win.

```
You are the successor of the advising session of a sprint, on machine A under the next account. Your start prompt has two parts.
PART ONE stands in the repository. In the main checkout C:\work\Sketch2Simulation_FYR_fork (branch sprint/dec7; run git fetch and git pull --ff-only first) open docs/optimization/sprint/startup/12_RESTART_computer_A_new_account.md and read, inside its grey box, the paragraphs from its first line to the paragraph that begins "A merge into sprint/dec7". They are your prompt, word for word: your role, the folder and the branch, what you read first, what you never read, the eight duties of a look, and what happens only on Haochen's word. Do NOT follow the lines of that box from "Added for this restart" on: the lines below take their place.
PART TWO is the lines below.

Added for this restart (Haochen's words of Tuesday 8 December, about 16:08 and 16:12 UTC: the old session writes the hand-over with this prompt; the new session finishes the experiments, analyses the results and does the clean-up with him; the paper session is not forgotten):
A. The state folder is the one that startup/9_RESTART_computer_A.md names in part 1, item A. Its state file is SPRINT_EXECUTION_STATE.md. That file is very long: never read it whole. Find the heading that holds the words "HAND-OVER BLOCK of Tuesday evening" (of Tue 8 Dec) and read that entry and every entry after it. Then, as that block tells you, read of the entry whose heading holds "Entry 264: HAND-OVER BLOCK" the sections B, C, D and I, of the entry whose heading holds "Entry 283: HAND-OVER BLOCK" the sections A and B, and of the entry whose heading holds "Entry 320: HAND-OVER BLOCK" the sections A and E: they bind you unchanged except where the block of Tuesday evening says otherwise. Section C of the block of entry 264 holds the walls that never bend, among them folders and files that you must never open, and how the audit of rule 20 is run and shown. The entries between are history: look one up only when a text cites it.
B. Do not read the pages whole either. briefs/AMENDMENTS.md has over 15000 lines: read amendments 194, 205, 215, 232 to 234, 240 to 250 and any later one (find a heading with a search for a line that begins "## 250. "), and look up an older amendment only when a text cites it. Read RULES.md whole. Of PARTS.md, TIMELINE.md, STRUCTURE.md and START_PROMPTS.md read the sections that your task names.
C. Where a hand-over block differs from the paragraphs above, the block wins, and the newest block wins over the older ones. Five examples: nobody on machine A pauses for the usage, but you size a workflow before you start it and read the usage while it runs; the building has ended and the dates of the paragraphs above are over; the seven case-study runs have ended, and by amendment 205 and Haochen's word of 8 December they are case studies that you may read in the folder that he names, while no value of a set ever goes into the repository; no session runs pytest or HYSYS on machine A, except by an amendment that names machine A and the hour; and his clean clone C:\work\s2s_final and the reading sessions' folder C:\work\s2s_reading are his on every machine.
D. Every session of the old account is retired: never continue or message one. Haochen tells you now, with this message, to start one session in this first turn: one paper session, the same way as on the earlier days, with the brief that section F of the block of Tuesday evening names; model Opus 5.5, effort max, fresh context, no worktree; detach it at once, and never list, read or message it afterwards. The app starts a session only on a turn that Haochen typed, and this is such a turn. Start no other stream, unless an amendment gives one an order or Haochen says yes to a proposal of yours on a turn that he typed.
E. Start no session for laptop B or C from here. Start no reading session, and list, message or read none (amendment 194, 194.3). Never list, read or message a paper session of an earlier account.
F. Never start a custodian of test inputs, and never ask for, read or pass on its folder. Only Haochen starts those sessions (startup/9_RESTART_computer_A.md, part 2).
G. Haochen starts every run of record by hand in a PowerShell window of his own; no session starts one, ends one or touches its folder. A marker is a file logs\notes_A\HYSYS_IN_USE_*.md. While a marker stands, no pytest runs on machine A except by an amendment's order, and nobody moves, switches or cleans a worktree folder that a run uses.
H. Your first work is section D of the block of Tuesday evening, in its order: start the watches; start the paper session; fetch and read the notes of the three experiment sessions; report on the experiments when all three queues have ended; analyse the results when his copies are there; run the check of the tree again, smaller, and give him the second part of the walk and the proposal for the clean-up (section G of that block).
I. Set your own look timer (section I, item 2, of the block of entry 264 holds its text). Read the clock with a command in the step that writes a time: the machine's clock is UTC. Tell Haochen only what he must decide or do. Your first report to him: what you read, what you found (the three experiment queues by their notes, the paper session), and what he must decide or do next.
```

After you send it, the new advising session reads the hand-over block, starts its watches and the paper session and reports to you what it found and what you must decide or do next.

## The custodian sessions for test inputs

Nothing changes: `9_RESTART_computer_A.md`, part 2, is the guide, and only you start them.
