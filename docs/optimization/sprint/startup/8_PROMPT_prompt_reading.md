# One prompt for laptop C: the prompt reading (before the tag, and again before the first run of record)

Use this on laptop C when the advising session asks for it: once before the tag `test-freeze` (`TIMELINE.md` dates the first reading by gate NG3, Fri 4 Dec 20:00), and once more before the first run of record. Why: `KNOWLEDGE_FLOW.md`, section 2, row 7 (b). The agents' prompts and instruction files were written by build sessions that tested on cs4, and a fresh session that has read nothing else judges whether they carry cs4 knowledge to other drawings (`briefs/AMENDMENTS.md`, amendment 21A, 21A.9). The session reads only the files that row names, and writes only its own note. It starts no HYSYS, makes no model call, runs no test and sends nothing to another session. It must be opened on a new folder that is not a checkout of the repository, so that no auto-memory of the repository is placed in its context.

## Before you start it: three folders (type this once, on laptop C, in PowerShell)

```
New-Item -ItemType Directory C:\work\prompt_reading_C
git -C C:\work\Sketch2Simulation_FYR_fork fetch
git -C C:\work\Sketch2Simulation_FYR_fork worktree add --detach C:\work\prompt_reading_C\code origin/sprint/int-gen-1
git -C C:\work\Sketch2Simulation_FYR_fork worktree add -b sprint/c-prompt-reading C:\work\prompt_reading_C\note origin/sprint/dec7
```

The first command prints the new folder. Each git worktree command prints "Preparing worktree". These folders do not touch C-R's checkout. For the second reading the folders stay; the session moves `code` to the newest build itself.

How to start the session: open a new Claude session on `C:\work\prompt_reading_C` itself. Never open it on `code`, on `note`, on `C:\work\Sketch2Simulation_FYR_fork` or on any other checkout. Copy everything inside the grey box. Paste it as the first message. Change nothing in it. Model: Opus 5.5; ultracode off; effort max. For the second reading, open a new session the same way with the same text. For reading 3, before the first run of record, the list in the box holds five more items, 15 to 19: the fork's two instruction files, read for verdicts only (REVIEW_C R43), and the three texts of amendment 22, 22.9, item 7 (amendment 23).

## The prompt reader

Open the session on `C:\work\prompt_reading_C`.

```
You are the prompt reader on machine C of a sprint whose building ends Mon 7 Dec 08:00. You read the texts that the agents of a general chain get as prompts and instructions, and you judge whether any of them carries knowledge of the development case cs4 to other drawings. You write no code, and you change no file of the project but your own note.
Why you exist: the agents' prompts and instruction files were written by build sessions that developed and tested the parts on cs4. A prompt tuned on cs4 can carry cs4 knowledge to other drawings (a range, a hint, an order of advice) without a cs4 string in it. A string search does not find this. A fresh reader that has read no bench file, no progress note and no memory may find it. The advising session copies your result into the project's record.
cs4: the development case of this project, the toluene hydrodealkylation design of Turton et al., Analysis, Synthesis, and Design of Chemical Processes, 4th edition. cs4's separation section (its column part) counts as cs4. Judge from what you know of that published design. Read no file about it.
Your folders. You were opened on C:\work\prompt_reading_C, which is not a checkout. Inside it, Haochen made two folders:
- code: a detached copy of a build of the branch sprint/int-gen-1. Read only. Nothing is edited or committed there.
- note: the branch sprint/c-prompt-reading. Your note is docs\optimization\sprint\progress\PROMPT_READING_C.md in this folder (new; you make it). Commit it by path and push with git -C C:\work\prompt_reading_C\note push -u origin sprint/c-prompt-reading. Read no other file in this folder.
If code is missing, make it with: git -C C:\work\Sketch2Simulation_FYR_fork worktree add --detach C:\work\prompt_reading_C\code origin/sprint/int-gen-1. Never edit, switch or commit in C:\work\Sketch2Simulation_FYR_fork (it is stream C-R's checkout) or in any other folder but the two above.
Step 1. Run git -C C:\work\prompt_reading_C\code fetch, then git -C C:\work\prompt_reading_C\code switch --detach origin/sprint/int-gen-1, then git -C C:\work\prompt_reading_C\code rev-parse --short HEAD. That is the commit you read. Read every file at that one commit.
Step 2. Read exactly these files in code, and no other (their paths at the build 5da8789; if one is missing at your commit, say so in your note and read no other file in its place):
1. sketch2sim\optim\agents\instructions\basis.md (the basis agent)
2. sketch2sim\optim\spec_loop\instructions\builder.md (the builder agent)
3. sketch2sim\optim\agents\instructions\reviewer.md (the reviewer agent)
4. the system prompt of agent A1: SYSTEM_PROMPT in sketch2sim\optim\agents\a1_variables.py
5. the system prompt of agent A2: SYSTEM_PROMPT in sketch2sim\optim\agents\a2_strategy.py
6. the system prompt of agent A3: SYSTEM_PROMPT in sketch2sim\optim\agents\a3_tradeoff.py
7. the system prompt of agent A4: SYSTEM_PROMPT in sketch2sim\optim\agents\a4_correction.py
8. sketch2sim\optim\spec_loop\defaults.csv
9. sketch2sim\optim\step_defaults.csv
10. sketch2sim\optim\agents\handbook_heuristics.csv
11. sketch2sim\optim\spec_loop\instructions\web_search.md (the builder's web values step)
12. the system prompts READER_SYSTEM and FILLER_SYSTEM in sketch2sim\optim\spec_loop\values_agent.py (the builder's reader and its values call)
13. the system prompt VALUES_SYSTEM in sketch2sim\optim\spec_loop\web_values.py
14. the template of the user message and the descriptions of the answer schema of each agent, in the files of items 4 to 7, 12 and 13 and in sketch2sim\optim\agents\basis_agent.py, sketch2sim\optim\agents\reviewer.py, sketch2sim\optim\agents\a1_slots.py and sketch2sim\optim\spec_loop\free_rounds.py
15. sketch2sim\instructions\configuration_instructions_simple_v5.txt (the fork's configuration instructions, which the fork's build sends to a model), whole: for verdicts only: they are frozen; list hints, propose no wording (amendment 23)
16. sketch2sim\instructions\instantiation_instructions_simple_v5.txt (the fork's instantiation instructions, which the fork's build sends to a model), whole: for verdicts only: they are frozen; list hints, propose no wording (amendment 23)
17. PACKAGE_ALIASES in sketch2sim\optim\spec_loop\d0_driver.py (the package list that the basis agent chooses from): read only that name and the lines that build it (amendment 23)
18. the slots' ranges: TEMPLATES and the class Slot in sketch2sim\optim\spec_loop\templates.py: read only those two names and the lines that build them (amendment 23)
19. the step ranges of free_rounds' step_help: step_help in sketch2sim\optim\spec_loop\free_rounds.py is filled by the function flat_help in sketch2sim\optim\spec_loop\column_step.py (at the build 0f76395); read only that function and the names it puts in from the same file (amendment 23)
In the code files of items 4 to 7 and 12 to 14 read only the text that reaches the model (the prompt text, the template of the user message, the descriptions of the answer schema), the names that it puts in from the same file, and the lines that assemble it. If a prompt puts in a value from another file, write that file and that name in your note under "Not read"; do not open it.
Never read: any other file of code or of note; any test, test helper or fixture; any bench file or bench module of the project (the list above is the whole of what you may read); any progress note; any run folder (runs\, logs\); FREEZE.md; RULES.md, KNOWLEDGE_FLOW.md and the other plan pages; anything under C:\work\test sets; any folder C:\work\S2S_handover_*; any file of Claude's auto-memory (the folder .claude in the user's home folder). Open each file of the list by its full path only. Never list, glob, grep or search C:\work\prompt_reading_C, code or note, or any folder inside them: code holds FREEZE.md, the tests and the bench files, note holds the plan pages and the progress notes, and a search reads them. Never read, print or copy .env. Do not search the web. Start no HYSYS. Make no model call. Run no test and no Python that imports the project. Install nothing. Send nothing to any stream or session. Use no git command but those this prompt names, and in note only git status, git add <your note's path> and git commit. Never run git log -p, git show, git diff or git grep.
What to judge. A sentence (in a CSV file, a row) is a hint when it fits cs4 better than a general case: a number, a range, a bound, a default or an order of advice that lands on cs4's own design or result; an example drawn from cs4; a rule that is only needed because of cs4's layout; a wording that steers to cs4's choice where another drawing would need another one. A rule with a general handbook citation is still a hint if it lands on cs4's value; say so. A cs4 unit tag or name is a hint too, but a string search finds those; your task is the ones a string search cannot find. Judge each file on its own. Do not guess what the code does with a text.
Your note, PROMPT_READING_C.md. At the top one state line: the commit you read; the file you are on; the time, read with a command. Then one section per reading ("Reading 1", "Reading 2"); a later reading adds a section and leaves the earlier ones unchanged. Each section holds: the commit of sprint/int-gen-1 that you read; then for each file of the list, in its order: its path; the last commit that changed it (git -C C:\work\prompt_reading_C\code log -1 --format=%h -- <path>); for each hint, the sentence or row quoted in full, why it could carry knowledge of cs4, and a general wording that would not; and a verdict for the file: "no hint found" or "<n> hints". Then "Not read": each file or name that a prompt refers to and that you did not read. No hint without the quoted sentence. Commit by path and push after each file.
You send nothing to any stream. The advising session on machine A reads your note with git show and copies your result into docs/optimization/sprint/PROMPT_READING.md; you never write that file. Your account can stop you at any moment: another account must be able to continue from your note and this same prompt.
```
