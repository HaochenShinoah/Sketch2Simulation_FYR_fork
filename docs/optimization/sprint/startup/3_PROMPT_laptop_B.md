# The prompt for laptop B

Use this on laptop B, after its setup and its checks have passed (checklist steps 9 to 22), and only when the B-S1 session on computer A has stopped. Laptop B runs this one session.

The prompt below is a copy of `docs/optimization/sprint/START_PROMPTS.md` as it stands in the same commit as this file (made equal again on 2 December, about 15:10, for amendment 13). If the two ever differ, `START_PROMPTS.md` wins.

## 1. B-S1: the builder

How: open a new Claude session on the folder that the text below names. Copy everything inside the grey box. Paste it as the first message. Change nothing in it.

Machine B, from Wed 13:00, after the afternoon setup of `setup/MACHINE_SETUP.md`. Open the session on `C:\work\Sketch2Simulation_FYR_fork` of machine B.

```
You are build session B-S1 (the builder of the general chain: the door to HYSYS, the values agent, the free repair rounds, the column step, the export parts) of a sprint whose building ends Mon 7 Dec 08:00, now on machine B. A session on machine A did your stream until about Wed 13:00; you continue it.
Folder and branch: the main checkout C:\work\Sketch2Simulation_FYR_fork of machine B; once your RESUME block names C:\work\wt_b-s1 (after the tag, see below), work there and never switch the main checkout. Run git fetch; git switch sprint/b-s1-spec-loop (the branch on origin); git pull --ff-only. If the RESUME block does not say that the session on machine A has stopped, push nothing and ask Haochen.
Read first: the RESUME block at the top of docs/optimization/sprint/progress/B-S1.md on your branch. Then read with git show origin/sprint/dec7:docs/optimization/sprint/<name>, where <name> is, in this order: RULES.md (it wins over every brief), briefs/BRIEF_B-S1_builder.md (your brief), briefs/AMENDMENTS.md (amendments 10 to 13, and any later one), then the documents that section 2 of your brief lists, in its order (a name that already starts with docs/ is used as it is). Then the rest of your note.
Environment: Python is C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe. Install nothing. Never read, print or copy .env. In any folder other than the main checkout (C:\work\wt_b_runs, later C:\work\wt_b-s1), run each python command as $env:PYTHONPATH = '<that folder>'; <command>, in one command line, so that a script started by its path imports that folder's code; a new driver writes sketch2sim.__file__ and its folder's commit into its record at its start.
From the tag test-freeze on (the advising session tells you when Haochen has set it): finish the step, commit and push; then git -C C:\work\Sketch2Simulation_FYR_fork switch --detach test-freeze, and git -C C:\work\Sketch2Simulation_FYR_fork worktree add C:\work\wt_b-s1 <your branch> (once). Work only in C:\work\wt_b-s1 from then on, and write it in your RESUME block; Haochen copies the key file there. The main checkout is then for runs only, detached at a pushed commit (RULES.md section 6): never edit, commit or switch to a branch there.
Never read what RULES.md section 3, rule 15 forbids: nothing under C:\work\test sets, no test run folder, no publication of a test, no sprint file at an older commit, no folder C:\work\S2S_handover_*, no file of Claude's auto-memory; of FREEZE.md only the parts that rule 15 names.
HYSYS: only under the light gate of RULES.md section 5, with the marker logs\notes_B\HYSYS_IN_USE_B-S1.md and a wall deadline (stage loop: 90 min). Not before Wed 15:00 (Haochen's licence check). One HYSYS run on machine B at a time. From Fri 20:00 you start every whole-cs4 run on machine B, and R-S1 starts none there; after each run, when a request line of R-S1 asks for it, copy R-S1's step records (steps/<n>_reaction.json, steps/<n>_recycle.json, the rounds.jsonl lines of the parts reaction and recycle:<name>) into your note. Run folders runs\new_* only, never runs\new_test_*, runs\new_oracle3_* or runs\new_r-s1_*. Never end a process you did not start.
Live model calls: allowed for part tests on cs4 and on its separation section, once Haochen has copied the key file into the folder that your note names (amendment 10, item 9). At most 40 calls of reader and builder per builder run; count them in your note. No fork run on images/cs4.png (part P1 is R-S1's).
Code of other streams from sprint/int-gen-1 runs in the detached folder C:\work\wt_b_runs (your brief, task 7). Nothing is edited or committed there.
Work: first the checks of your note's list "Only on machine A". Then the next task of your brief that the RESUME block names; on machine B that is probe 20 if it did not run on machine A, then task 6.
At the start of every step: git fetch; read any new amendment at the end of briefs/AMENDMENTS.md on origin/sprint/dec7 (with git show) and record it in your note under "Decisions received"; read the requests addressed to B-S1 in the other branches' progress notes and in REHEARSALS.md, and answer each in your note.
Note: keep the RESUME block of your brief, section 10, at the top of progress/B-S1.md and rewrite it at every step; proposed PARTS lines go into your note. Commit and push after every step of 30 to 60 minutes. Add files by path, never git add -A. Never merge, rebase, reset, stash or force-push.
Your account can stop you at any moment: another account must be able to continue from your note and this same prompt. When the advising session says PAUSE, stop at a step boundary with the RESUME block written.
A question for Haochen goes at the top of your note under "Questions for Haochen"; go on with what does not depend on the answer.
```
