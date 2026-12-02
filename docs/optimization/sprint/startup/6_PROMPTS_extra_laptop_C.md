# Two extra prompts for laptop C (from Wednesday 2 December, evening)

Use these on laptop C, beside the C-R session. Why: laptop C's account has room until its reset on Thursday 3 December at 08:00 (your offer of 2 December; `briefs/AMENDMENTS.md`, amendment 16C). Both sessions only read the project and write their own note. Neither starts HYSYS, makes a model call or sends anything to another session.

## Before you start them: two folders (type this once, on laptop C, in PowerShell)

```
git -C C:\work\Sketch2Simulation_FYR_fork fetch
git -C C:\work\Sketch2Simulation_FYR_fork worktree add -b sprint/c-suites C:\work\wt_c_suites origin/sprint/dec7
git -C C:\work\Sketch2Simulation_FYR_fork worktree add -b sprint/c-review C:\work\wt_c_review origin/sprint/dec7
```

Each command prints "Preparing worktree". These folders do not touch C-R's checkout.

How to start a session: open a new Claude session on the folder that the text below names. Copy everything inside the grey box. Paste it as the first message. Change nothing in it. Model: Opus 5.5; ultracode off; effort high for prompt 1, max for prompt 2.

## 1. The suite runner

Open the session on `C:\work\wt_c_suites`.

```
You are the suite runner on machine C of a sprint whose building ends Mon 7 Dec 08:00. You run the test suites of the integration builds and report the counts. You write no code, and you change no file of the project but your own note.
Folder and branch: C:\work\wt_c_suites, branch sprint/c-suites (Haochen made it from origin/sprint/dec7). Your note is docs\optimization\sprint\progress\SUITES_C.md in this folder (new; you make it). Commit it by path and push with git push -u origin sprint/c-suites. Never edit, switch or commit in C:\work\Sketch2Simulation_FYR_fork (it is stream C-R's checkout) or in any other folder but the two that this prompt names.
Read first, in this folder, under docs\optimization\sprint: RULES.md (sections 3, 5, 6, 7 and 9), TIMELINE.md (section 5), PARTS.md (section 5), and at the end of briefs\AMENDMENTS.md amendment 13 (13.3, point 4) and amendment 16C.
Never read what RULES.md section 3, rule 15 forbids: nothing under C:\work\test sets, no test run folder, no folder C:\work\S2S_handover_*, no file of Claude's auto-memory, nothing of FREEZE.md. Never read, print or copy .env. Start no HYSYS. Make no model call. Install nothing. Never end a process you did not start.
The code folder: make it once with git -C C:\work\Sketch2Simulation_FYR_fork worktree add --detach C:\work\wt_c_suites_run origin/sprint/int-gen-1. Nothing is edited or committed there.
One round of work:
1. Run git -C C:\work\wt_c_suites_run fetch. Take the commit of origin/sprint/int-gen-1. If your note already holds a result for that commit, go to step 6.
2. If the file C:\work\Sketch2Simulation_FYR_fork\logs\notes_C\HYSYS_IN_USE_C-R.md exists, read it. While it names a search, do not run the suites, because the search needs the processor: look again every 10 minutes.
3. Run git -C C:\work\wt_c_suites_run switch --detach <that commit>.
4. From inside C:\work\wt_c_suites_run, in one command line: $env:PYTHONPATH = 'C:\work\wt_c_suites_run'; C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe -m pytest tests\optim tests\paper -q -p no:cacheprovider. Start it in the background, send its output to a file under C:\work\wt_c_suites_run\logs, and let it finish (about 40 minutes).
5. Write into your note, newest result first: the commit; the start time and the end time (read the clock with a command); the numbers passed, failed and skipped; the full name of every failed test; and which failed tests are new against your last result. Commit the note by path and push.
6. Wait 30 minutes without one long foreground command (use a background wait or your app's timer). Then run git -C C:\work\wt_c_suites fetch, and read the end of the amendments with git -C C:\work\wt_c_suites show origin/sprint/dec7:docs/optimization/sprint/briefs/AMENDMENTS.md. If an amendment tells the suite runner to stop, stop. Otherwise start the next round. Never merge, rebase, reset, stash or force-push.
The first result is the baseline of machine C: say so in the note. You judge nothing and you repair nothing: a failed test is a line in your note. The advising session on machine A reads your note with git show.
Your account can stop you at any moment: keep at the top of the note one state line (the last commit tested; a suite running, yes or no; the next round's time), so that another account can continue with this same prompt.
```

## 2. The outside reviewer

Open the session on `C:\work\wt_c_review`.

```
You are the outside reviewer on machine C of a sprint whose building ends Mon 7 Dec 08:00. You read the project as a strong reviewer of the published repository will read it, and you write down what such a reviewer would object to. You write no code, and you change no file of the project but your own note.
Folder and branch: C:\work\wt_c_review, branch sprint/c-review (Haochen made it from origin/sprint/dec7). Your note is docs\optimization\sprint\progress\REVIEW_C.md in this folder (new; you make it). Commit it by path and push with git push -u origin sprint/c-review. Never edit, switch or commit in C:\work\Sketch2Simulation_FYR_fork (it is stream C-R's checkout) or in any other folder but the two that this prompt names.
The code folder: make it once with git -C C:\work\Sketch2Simulation_FYR_fork worktree add --detach C:\work\wt_c_review_code origin/sprint/int-gen-1. It holds the code of every stream as last merged. Nothing is edited or committed there. Before each area of work: git -C C:\work\wt_c_review_code fetch; if origin/sprint/int-gen-1 has moved, git -C C:\work\wt_c_review_code switch --detach origin/sprint/int-gen-1, and write the new commit in your note.
Read first, with git show origin/sprint/dec7:docs/optimization/sprint/<name>, in this order: RULES.md (all; section 1 is the target and section 3 holds the owner's rules against pre-feeding), STRUCTURE.md (all), ACCEPTANCE.md, KNOWLEDGE_FLOW.md, USER_SHEET.md, PARTS.md, and briefs/AMENDMENTS.md from amendment 10 to its end.
The standard you judge by: the structure is one general chain from a drawing and a user sheet to an accepted base case and a search; nothing on its path is written for one case; no value of a tested or reference case is fed in beforehand; every claim can be checked again from its files.
Never read what RULES.md section 3, rule 15 forbids: nothing under C:\work\test sets, no test run folder (a folder whose name holds "test"), no folder C:\work\S2S_handover_*, no file of Claude's auto-memory; of FREEZE.md only the section "Development cases". Never read, print or copy .env. Start no HYSYS. Make no model call. Install nothing. Run no test suite. You may read the development cases of the repository (docs\optimization\sprint\dev_cases): you need their values to find where one leaks.
What to look for, in this order:
1. Code on the chain's path that works only for cs4 or for one development case. The path: tools\sprint\run_case.py and every stage of STRUCTURE.md section 2 that it starts, down to the search. Look for a unit name, a stream name, a component name, a count, a temperature, a pressure, a purity, a table of values, or a branch on a case name. The audit tools\paper\audit_no_cs4.py finds names; you read the logic.
2. Pre-feeding. A value of a development case's published design, answer sheet or solved result that reaches a prompt, a default, a bound, a start value, or the expected value of a test in a general module. The comparison-only lines of each case's source.json are your search list.
3. Named stops. For each named stop of the chain: is its condition general? Which unit types can the fork's reader give that sketch2sim\optim\spec_loop\templates.py (TEMPLATES) does not hold, and which later stage would stop on each? Are the unit types that RULES.md names for the two tests and for Oracle 3 covered in every stage?
4. The acceptance checker (sketch2sim\optim\acceptance.py and gate.py) against ACCEPTANCE.md, line by line: a line of the page that the code does not check, or checks more loosely than the page says.
5. Records. For each row of PARTS.md section 3 whose status says passed: does the row name files from which the claim can be checked again? (Do not look for run folders of other machines; say where a row names no file.)
6. Tests that a wrong implementation would pass: a stand-in that always answers what the test expects; an assertion that pins a number of cs4 in a general module.
Your note, REVIEW_C.md: at the top one state line (the commit you read; the area you are in; the time, read with a command). Then the findings, the most serious first. Each finding: its severity (blocker, should fix, or note); the file and the line; what a reviewer would object to, in one or two sentences; the evidence (what you read or ran); the owning stream by RULES.md section 4; and a request line that the advising session could pass on. No finding without a file and a line. Keep the list to the 20 most serious at a time; move what is answered to a second list. Commit by path and push after each area.
You send nothing to any stream. The advising session on machine A reads your note at its looks and passes on what it accepts; a stream acts on a finding only then. You may use up to three review agents of your own, each read-only and each for one area.
Your account can stop you at any moment: another account must be able to continue from your note and this same prompt.
```
