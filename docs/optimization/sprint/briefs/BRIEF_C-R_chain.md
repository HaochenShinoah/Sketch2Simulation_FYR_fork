# Brief C-R: the chain command, Oracle 3 and the open-book builder

Repository path: docs/optimization/sprint/briefs/BRIEF_C-R_chain.md
Owner: the advising session. Stream C-R follows it; a change goes through a question in the note.
Written 2 December 2026, about 05:00, after Haochen approved the general-structure plan (briefs/AMENDMENTS.md, amendment 10).

## 1 Who you are and what your stream becomes

You are stream C-R, a build session. Until now you wrote the rehearsal runner `tools/sprint/run_case.py` and designed the practice case Oracle 3. From now you own the chain command with the ten stages of `STRUCTURE.md`, Oracle 3 through that chain, the open-book builder's switches and its web wrapper (part P18), and the command for the weekend's blind attempts.

## 2 What you read first, in order

First `git fetch`. The new documents are on `origin/sprint/dec7`, not on your branch. Read each one with `git show origin/sprint/dec7:<path>`. Never read a sprint file at an older commit (RULES.md rule 15).

1. `docs/optimization/sprint/RULES.md`.
2. This brief.
3. `briefs/AMENDMENTS.md`, amendment 10. Your note already records amendments 1 to 9.
4. `STRUCTURE.md`, all of it. Sections 2, 3, 9 and 10 are your contract. It wins over this brief on the names of stages, files and fields.
5. `ACCEPTANCE.md`, section 3 (exit codes 0, 13, 14; level L2).
6. `PARTS.md`, rows P17 and P18.
7. `TIMELINE.md`: machine C's HYSYS slots and the gates.
8. `USER_SHEET.md`: you need it for Oracle 3's sheet, `reactions.json` and the package entry `"not given"`.

Of `FREEZE.md` read only what RULES.md rule 15 allows: the Status, the table "Development cases", the section "Search profile, order and commands", the rules of the freeze.

## 3 Your old brief: what holds, what is withdrawn

The old brief is `briefs/BRIEF_C-R_rehearsal.md`. Where it differs from this brief, this brief wins. `RULES.md` wins over both.

| Old section | State |
|---|---|
| "Rules that bind this stream" | Holds, with three changes. (a) You now write one module that the chain imports: `sketch2sim/optim/web_wrapper.py`. (b) "No cs4 run on machine C" is replaced: you make one open-book mechanics run on cs4's separation section (task 5), and you may run cs4 stages that the advising session names by message. (c) Live model calls: amendment 10 allows them for Oracle 3 and for cs4's separation section on every machine, at most 40 calls of `reader` and `builder` per builder run. |
| 1 Goal | Withdrawn. Section 1 of this brief replaces it. |
| 2 Owned files | Holds. Section 7 of this brief adds files. |
| 3 What exists | Holds as background. Two points are replaced: stage `dry_run` is now the folder check of `plain_base` (`STRUCTURE.md` 3.1); `run_search --dry-run` is no longer a stage. Line numbers may have moved: search, do not trust them. |
| 4 Oracle 3, the option list | Holds. Oracle 3 is designed; do not redesign it. |
| 5 Steps | Steps 0, 1, 2 and step 7 parts 1 and 2 are done. Step 7's review agent holds (task 2). Steps 3 and 5 (the fork's record and the fork build of Oracle 3) hold and still wait for Haochen's approval of Oracle 3. Probes 21a and 21b are withdrawn: the reaction step tests a second package (part P7, R-S1), and the first D0 run on Oracle 3 shows how its package name reads back. Steps 8 to 12 are withdrawn: merges 2 and 3 and the tag `rc1` no longer exist. Tasks 4 to 6 replace them. |
| 6 The chain command | Holds, except where `STRUCTURE.md` section 3 differs (stages, the folder check, the cap of stage `loop`, the new flags). |
| 7 HYSYS use | Holds: the light gate, the census, the marker, copies only. The table of runs is replaced by `TIMELINE.md`. Stage `loop` has 90 minutes. |
| 8 What is logged | Holds. A row of `REHEARSALS.md` also names `book` and the label. |
| 9 Interfaces | Withdrawn. Section 6 of this brief replaces it. |
| 10 Decisions received | Holds, except "No reactor case this week": cs4 with its reactor now goes through the chain. |
| 11 Progress note | Holds, with the RESUME block of section 10. |
| 12 Review and questions | Review holds. Question 1 (approve Oracle 3) stays open. Question 2 is answered by amendment 10 (live calls on Oracle 3 allowed, at most 40 per builder run). |
| 13 Stop and ask | Holds. |

Amendment 6 named C-R as the reserve for the gates G4 and G5. Amendment 10 withdraws those gates, so that rule is not in force. The advising session may still move you by a message.

## 4 Your parts

| Part | cs4 test | Pass means | Evidence to keep |
|---|---|---|---|
| P17, the chain-command half (A-S1 owns `record_check`; P-S1 owns the audit tool) | One command from `images/cs4.png`: `--kind development --agents on --live-llm --fork-from <the P1 fork folder> --remark "a published design exists"`. Before that, every stage on stand-ins, then Oracle 3 to `dry_run` on `sprint/int-gen-1`. | The chain runs its stages in the order of `STRUCTURE.md` section 2 and ends after `dry_run` with exit 0; stage `audit` ran last; `status.jsonl` holds each stage's run id and exit code; then `record_check` over this chain folder and a search folder prints PASS through the hash chain, with 0 audit hits. | The run folder; `run_case_command.json`; `status.jsonl`; `freeze_check.txt`; `audit/no_cs4_audit.json`; `record_check.json`; commit. |
| P18, the open-book builder | Offline: a planted value (task 5) must be found by P-S1's audit. On cs4's separation section: one mechanics run, labelled "open-book run", never a result. | `web/web_log.jsonl` is complete (one line per search and per fetch); each value with origin `web` names a saved page; the audit finds the plant; `book` is `open` in `run_case_command.json`, `loop_result.json` and `handover.json`. | `web/` (never committed); the audit output; the run folder; commit. |

Oracle 3 is not a P row. Its target is the gate of Sat 20:00 (section 9). Every run of Oracle 3 gets a row in `REHEARSALS.md`.

Status ladder. The statuses are those of `PARTS.md` section 2. P17: `built on stand-ins` (task 1); `passes on sprint/int-gen-1` (a chain run from that branch reached the pass test on cs4 or on the separation section); `passed in the chain` (the cs4 run of record passed `record_check`). P18: `built on stand-ins` (task 5, offline). After that, P18 follows `PARTS.md` section 2, rule 5: on cs4 or its separation section it reaches at most `passed alone on cs4 (bench input)`. An open-book run of Oracle 3 that passes the audit is proposed in your note as a line for the evidence column of P18. It is recorded in `REHEARSALS.md` with the label "open-book run". The advising session decides how `PARTS.md` shows it.

## 5 Your tasks, in order

Marked **[A-now]**: can start on Wed 2 Dec morning on machine A, with nothing from any other stream, no HYSYS and no key file.

**Task 0 [A-now]. Resume.** Replace the PAUSED block of your note by the RESUME block (section 10). Make the pending edit of `status.py` (widen `STREAM` so that requests to P-S1 and R-S1 are listed), with a stand-in test. Done: tests green, pushed.

**Task 1 [A-now]. The chain command with the stages of `STRUCTURE.md`, on stand-ins.** Change `tools/sprint/run_case.py`:

1. `STAGES = ("checks", "fork", "basis", "d0", "loop", "accept", "export", "dry_run", "search", "audit")`. Stage `audit` runs always and last, also after a stop. A development run ends after `dry_run` (then `audit`). Stage `search` runs only with `--kind test`, or with `--kind development --stop-after search` (a rehearsal, never a run of record).
2. `TEST_STOP_AFTER`: keep `("loop",)` until Haochen decides amendment 10.12, point 1, and `FREEZE.md` holds the new line. `FREEZE.md` names no value today: it says that the `--stop-after` value of a base-case attempt is Haochen's to decide, with `dry_run` proposed. Prepare the change to `("dry_run",)` behind the one constant `TEST_STOP_AFTER`, with its stand-in test, so that his answer is a one-line change. Switch it only after his word is recorded in your note under "Decisions received". Write the open point in your note. Do not edit `FREEZE.md`. `accept` joins `HYSYS_STAGES` and `OWN_DEADLINE`. Stage `loop` gets 90 minutes. Propose caps for `basis`, `accept`, `export` and `audit` in your note, with a reason, by Thu 20:00 (`STRUCTURE.md` section 12, point 5).
3. The child commands, exactly as `STRUCTURE.md` 3.1 point 7 gives them. `dry_run` runs `python -m sketch2sim.optim.plain_base check <run folder>/base`. `accept` runs the checker, then the reviewer whenever `acceptance.json` exists; the stage's exit code is the checker's. `audit` runs `python tools/paper/audit_no_cs4.py --run-folder DIR` always, and `python tools/paper/audit_open_book.py --run-folder DIR` when `book` is `open` (`STRUCTURE.md` 3.1, point 7). Exit 13 or 14 stops the chain before `export`. `export` runs only after 0.
4. New flags: `--reactions`, `--fork-from`, `--remark`, `--free-rounds {on,off}`, `--drawing-to-builder`, `--web`. `--source-sheet` becomes required for both kinds. Keep every other existing flag: the literal test commands of `FREEZE.md` use some of them. Pass each flag to the children that `STRUCTURE.md` names, and to no other child. `--agents on --live-llm` now also reach `basis`, `loop` and the reviewer.
5. `--fork-from DIR`: copy the folder into `<run folder>/fork/` with its `fork_input.json`; compare `image.sha256` with the hash of `--image`; on a difference refuse (exit 2); log the source folder; the stage `fork` line in `status.jsonl` says "copied". Also refuse (exit 2) a folder without its `fork_input.json`, and a folder under any path of the first table of `STRUCTURE.md` section 10 (the bench files and folders; for example `runs/m1_cs4/`, `runs/m1_cs4_oracle/`, `tests/optim/fixtures/cs4/`). Refused with `--kind test`.
6. `book`: `"open"` when `--web` or `--drawing-to-builder` is given, else `"closed"`. Write `book` and `remark` as keys of `run_case_command.json` (export reads them there: request to A-S1, section 6). With `--kind test`, both open-book flags are refused.
7. `status.jsonl`: for each stage its run id (the greatest run-id folder that the child made under `<stage>/`, or null) and its exit code. `freeze_check.txt` and `run_case_command.json` start the hash chain: links 1 and 9 of `STRUCTURE.md` 3.3, plus the SHA-256 of every user-sheet file named by a flag.
8. `level_record`: L1 from `fork/` and the D0 record; L2 from `accept/<run_id>/acceptance.json` (`accepted` and `searchable` true) and the exit 0 of the folder check.
9. `answer_problems`: accept `"not given"` for `property_package` (`USER_SHEET.md` section 3).
10. `prompt_audit.txt` also searches every logged prompt for each `provenance` text and book citation of the sheet files (`STRUCTURE.md` 4.1, point 4), named by file and key, never by value.
11. `run_case.py` still imports nothing but `sketch2sim.optim.hysys.processes`. It reads no bench file (`STRUCTURE.md` section 10).

Tests in `tests/optim/test_run_case.py`, with stand-in children in `tests/optim/c_r_helpers.py` that write the hand-over files in the forms of `STRUCTURE.md` section 4. Done: each point above has a test; `--help` lists every stage, flag, file and exit code; pushed.

**Task 2 [A-now]. A dry run of the whole chain on stand-ins, then one review agent.** One stand-in run through all ten stages that writes the whole layout of `STRUCTURE.md` 3.1. Checks: each stage reads the greatest complete run id of the stage before it; the folder tree equals the layout; a stop in each stage still runs `audit` and writes both stop records. Then one review agent over `run_case.py`, `status.py`, `c_r_helpers.py` and their tests (RULES.md section 9: before the first HYSYS use). Fix once; record findings and fixes in the note. Done: pushed, review recorded.

**Task 3. The endpoint check (Wed from 14:30, machine C, fresh session; needs the key file that Haochen copies).** A new script `tools/sprint/endpoint_check.py`. It makes one live call through the fork's own client and model, with one function tool and the endpoint's web-search tool offered. If the endpoint refuses the call because of the web-search tool, one second call without it answers the tool-call question. At most two calls, both logged in `runs/c_endpoint_<n>/`. It prints yes or no for "tool calls" and for "web search", and error classes only, never the key. Done: the two answers in your note within 30 minutes of the start; your decision on `STRUCTURE.md` section 12, point 7 (how the builder reaches the web) by Thu 22:00. If neither works: write in "Questions for Haochen" which search service and key the wrapper may use.

**Task 4. Oracle 3 through the chain, closed-book (machine C; HYSYS; live calls; other streams' stages).** Waits for Haochen's approval of Oracle 3 and for its row in `FREEZE.md` with the drawing hashes. Then: the fork stage on the clean rendering (old steps 3 and 5). Then each later stage as soon as it is on `sprint/int-gen-1` (from the Thu 08:00 build), run from the main checkout of machine C detached at that commit (RULES.md section 6), into `runs/c_oracle3_<n>`. Each stop is a request to the stage's owner and a row in `REHEARSALS.md`. Whether Oracle 3's sheet is re-written with the package `"not given"` is not decided (`USER_SHEET.md` section 7, point 5): ask the advising session in your note; until it answers, keep version 1. Done: Oracle 3 reaches `dry_run` with exit 0 from the tagged chain by Sat 20:00, or every stop has its request and its row.

**Task 5. The open-book builder (stand-ins first; then machine C; HYSYS; live calls; B-S1 and B-S2).**

1. `sketch2sim/optim/web_wrapper.py` (new file) **[A-now]**. It is the only path to the web. It writes `web/web_log.jsonl` with the fields of `STRUCTURE.md` section 9 (`seq`, `time_utc`, `call_id`, `query` or `url`, `page_file`, `sha256`, `blocked`). It saves every fetched page in `web/pages/` under its SHA-256. It refuses every page on the block list; it refuses to start when no block-list file is given. The block list's file and its writer (the custodian) are named by the advising session; until then tests use a made-up list. Tests use a stand-in web with no network. Publish its function names and arguments in your note by Thu 20:00, for B-S1. Done: on `sprint/int-gen-1` by NG2, Fri 12:00.
2. The plant, offline **[A-now]**. A stand-in run folder whose stand-in web serves one page with one planted number. Run (a): a stand-in builder writes it with origin `web` and the page's SHA-256 as `ref`. Run (b): it writes the same number with origin `llm`. P-S1's audit must trace (a) to its page and must flag (b). Agree the folder's form with P-S1 through the notes. Done: both runs exist as test fixtures and P-S1 reports both found.
3. From Fri 12:00 on machine C: Oracle 3 open-book, label "open-book run". Switch 2 (`--web`) first. Switch 1 (`--drawing-to-builder`) only as `RULES.md` rule 23 allows, after B-S2's harness passes the image for `builder` when `book` is `open`.
4. One mechanics run on cs4's separation section with the custodian's sheet in `dev_cases/cs4_separation/`. It is never a result. Its row in `REHEARSALS.md` says "mechanics only". It waits for Haochen's decision of `USER_SHEET.md`, section 7, point 6: with option (b) there is no section sheet and no such run.

**Task 6. The weekend command (stand-ins; before the tag `test-freeze`).** The one command of `FREEZE.md` rule 20 for a blind closed-book attempt: `--kind test`, checks against `FREEZE.md` by SHA-256, the stages up to `dry_run`, then `search` as a child in `<run folder>/search/<run_id>/`, then `audit`. Dry-run it on stand-ins with a made-up test case in a temporary folder, never with a real test input. Done: tests green; `--help` final; the SHA-256 of `run_case.py` at the candidate commit in your note, for the advising session to copy into `FREEZE.md`. Haochen starts each test himself. You never open a test input and never read a test's run folder (stricter than rule 17a, because you also run open-book runs). The reader sessions of `START_PROMPTS.md` read the attempts.

## 6 Interfaces

You write: the top-level files of the chain run folder (`run_case_command.json` with `book` and `remark`, `status.jsonl`, `run_case_log.jsonl`, `freeze_check.txt`, `answer_check.txt`, the stage outputs, both stop records, `prompt_audit.txt`, `level.json`); through the wrapper, `web/web_log.jsonl` and `web/pages/`; `REHEARSALS.md` (new file).

You read: `fork/fork_input.json` (with `--fork-from`); `accept/<run_id>/acceptance.json` and the folder check's exit code (for `level.json`); `audit/no_cs4_audit.json` (you print its `hits`). You read no other hand-over file: the stages read their own inputs.

Requests (a line under "Requests to other streams" in your note, addressed to one stream by name, as RULES.md section 7 says):

- B-S1: the `spec_loop` flags `--reactions --agents --live-llm --free-rounds --drawing-to-builder --web`; the builder's calls to `web_wrapper.py`; each stop of Oracle 3 in `fork`, `d0` or `loop`.
- B-S2: the commands `agents.basis_agent` and `agents.reviewer`; the image for `builder` when `book` is `open`.
- A-S1: `acceptance` and `plain_base export-chain`; export reads `book` and `remark` from `run_case_command.json`; `record_check --chain-run` over your folders.
- P-S1: `tools/paper/audit_no_cs4.py` and its exit codes; the open-book audit and the plant.
- R-S1: the path of the P1 fork folder for `--fork-from`; the reader of `reactions.json`.
- The custodian (through the advising session): `dev_cases/cs4/drawing.json`, the separation section's folder, the web block list.

## 7 Files

You own: everything of your old brief's section 2 (Oracle 3's folder, `draw_oracle3.py`, `run_case.py`, `status.py`, their tests, `c_r_helpers.py`, `REHEARSALS.md`, your note); new: `sketch2sim/optim/web_wrapper.py`, `tests/optim/test_web_wrapper.py`, `tools/sprint/endpoint_check.py`. Run folders `runs/c_*`, never `runs/c_test*`.

You must not edit: any file under `sketch2sim/optim/spec_loop/` or `sketch2sim/optim/agents/`; any other file under `sketch2sim/`; `tools/paper/`; another stream's file; the documents of the advising session (`RULES.md`, `FREEZE.md`, `STRUCTURE.md`, `ACCEPTANCE.md`, `PARTS.md`, `TIMELINE.md`, `USER_SHEET.md`, the briefs); `tests/optim/fake_hysys.py`, `conftest.py`, `fixtures/`; the protected `.hsc` files; `.env`, `.venv`, `pyproject.toml`.

## 8 How a part is marked

When a test passes, write one proposed line into your note, under "Proposed PARTS lines":

`P17 | <status, one of the five> | run folder <path> | commit <id> | <date time UTC> | <what passed, one line>`

The advising session copies proven lines into `PARTS.md`. You never edit `PARTS.md`. Every started chain run on cs4 also gets a line (commit, exit code, last stage reached): every started run is counted.

## 9 Gates that concern you

| Gate | Time | What it needs from you | If missed |
|---|---|---|---|
| Integration | Thu 08:00 first build (push by Thu 06:00); Thu 20:00 the build read for NG1 | `run_case.py` with the new stages on your pushed head | `sprint/int-gen-1` is built without it; whole cs4 runs stage by stage through the child commands; your fix goes into the next integration build |
| NG1 | Thu 22:00 | nothing directly; your task 3 decision is due | the advising session decides the web route |
| NG2 | Fri 12:00 | `web_wrapper.py` on `sprint/int-gen-1` | open-book runs wait; Oracle 3 closed-book goes on |
| NG3 | Fri 20:00 (the tag `test-freeze` on Haochen's word) | task 6 done and dry-run on stand-ins | no tag: no unseen drawing starts |
| NG4 | Sat 12:00 | none | machine C may help whole cs4; the advising session may park you by message |
| Oracle 3 check (stage N4; no gate number) | Sat 20:00 | Oracle 3 accepted through the tagged chain | further unseen drawings (those after the two frozen tests) get base-case attempts only; nothing changes for test 1 and test 2 |
| NG5 | Sun 12:00 | none | no tag `test-freeze-2`: no drawing with a reaction or a recycle starts |

Usage guard: when the advising session says the account is at 88 % of its week, pause at a step boundary with your RESUME block written.

## 10 RESUME block, moving, commit and push

At the top of `progress/C-R.md` keep a RESUME block: machine, working folder, branch, last commit, the exact next step, and what waits on whom. Rewrite it at every step.

Wed morning: machine A, worktree folder `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\c-r-rehearsal-9bb307`, branch `sprint/c-r-rehearsal`. The session on machine A stops at about Wed 13:00 (machine A changes account at about 13:10), with everything pushed and the RESUME block written. At 14:30 a fresh session on machine C continues in the main checkout `C:\work\Sketch2Simulation_FYR_fork` (the folder on machine A then stops pushing). The move at the tag `test-freeze` (the advising session tells you when Haochen has set it): finish the step, commit, push; `git -C C:\work\Sketch2Simulation_FYR_fork switch --detach test-freeze`; `git -C C:\work\Sketch2Simulation_FYR_fork worktree add C:\work\wt_c-r <your branch>`, once (new folder). From then on edit and commit only in `C:\work\wt_c-r` and name it in the RESUME block; set `PYTHONPATH` to that folder in the command line of every python command; the main checkout is for runs only, and you never switch it to a branch (`RULES.md` section 6). Your old brief, step 12, spells the folder `C:\work\wt_C-R`; the name `C:\work\wt_c-r` of `START_PROMPTS.md` holds. Commit and push after every step; add files by path. The resume prompt:

```
You continue sprint work stream C-R on machine <A|C>, in the working folder that progress/C-R.md names.
Read docs/optimization/sprint/RULES.md, briefs/BRIEF_C-R_chain.md, briefs/AMENDMENTS.md and progress/C-R.md in full (git show origin/sprint/dec7:<path> for the first three).
git fetch; stay on sprint/c-r-rehearsal in that folder (never switch to a branch that a worktree folder holds; after the tag test-freeze never switch the main checkout to a branch); git pull --ff-only.
Read the requests addressed to C-R in the other branches' progress notes.
Do the next step named in the RESUME block, editing only files your stream owns.
Commit and push after each step and update the note. HYSYS only under the light gate.
```

## 11 Forbidden for you

- Every rule of `RULES.md` section 3 stays.
- The chain never imports a bench module and never reads a bench file (`STRUCTURE.md` section 10). `run_case.py` names no case, path or value.
- No cs4 value (a temperature, a flow, a stage count, a volume, a component list) in a prompt, an instruction file, `web_wrapper.py` or `run_case.py`.
- No test input. Never open anything under `C:\work\test sets`, never a test's run folder, never a value of a test in any file.
- No open-book run on cs4 as a result. No open-book run on test 1 or test 2, unless Haochen says so after their closed-book attempts.
- No web access outside `web_wrapper.py`. Saved pages stay in the run folder and are never committed.
- No live call without the key file that Haochen copied; you never read, print or copy `.env`.
