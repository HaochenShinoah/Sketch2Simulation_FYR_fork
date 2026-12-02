# Brief P-S1: the audits and the paper tables

Repository path: docs/optimization/sprint/briefs/BRIEF_P-S1_audits.md
Owner: the advising session. Stream P-S1 follows it; a change goes through a question in the note.
Written 2 December 2026, about 05:00, after Haochen approved the general-structure plan (briefs/AMENDMENTS.md, amendment 10).

## 1 Who you are and what your stream becomes

You are stream P-S1, a build session on machine A. You wrote five paper tools under `tools/paper/`, and they are done. From now you own the audits that prove the chain is general (the no-cs4 audit, which is the audit half of part P17, and the audit of saved pages and of the write log in open-book runs, your share of part P18), the table "values by origin", a renderer for `PARTS.md`, and the paper tables at the end.

## 2 What you read first, in order

First `git fetch`. The new documents are on `origin/sprint/dec7`, not on your branch. Read each one with `git show origin/sprint/dec7:<path>`. Never read a sprint file at an older commit (RULES.md rule 15).

1. `docs/optimization/sprint/RULES.md` (rule 20 is the audit you already serve).
2. This brief.
3. `briefs/AMENDMENTS.md`, amendment 10.
4. `STRUCTURE.md`, all of it. Sections 3.3, 4.5, 4.8, 7, 9 and 10 are your contract. It wins over this brief on the names of files and fields.
5. `ACCEPTANCE.md`, section 5 (the fields of `acceptance.json`).
6. `PARTS.md`: rows P17 and P18, and the table's form, which your renderer reads.
7. `TIMELINE.md`: the gates and stage N6.

You do not need `USER_SHEET.md`. Do not read `FREEZE.md` beyond what RULES.md rule 15 allows.

## 3 Your old brief: what holds, what is withdrawn

Your old brief is the section "Brief" of `progress/P-S1.md`. Where it differs from this brief, this brief wins. `RULES.md` wins over both.

- Holds: the five scripts as built, and their rules: no HYSYS, no live model call, no value of a test anywhere, read files only, import nothing from another stream's branch.
- Holds, with one exception: "an output inside a run folder is refused". The two audits of this brief write into `<run folder>/audit/` when the chain calls them. Every other paper tool still refuses an output inside a run folder.
- Withdrawn: "When all five are pushed and reviewed, stop". This brief gives the next work.
- Your question 1 (who owns `tools/paper/`) is answered by amendment 10's owner table: P-S1. If amendment 10 says otherwise, keep the question open and tell the advising session.

## 4 Your parts

| Part | cs4 test | Pass means | Evidence to keep |
|---|---|---|---|
| P17, the audit half (C-R owns the chain command; A-S1 owns `record_check`) | Stage `audit` on the chain run folder of the cs4 command from `images/cs4.png`. Before that: planted hits on stand-ins, and the baseline count on today's integration tree. | `audit/no_cs4_audit.json` reads `hits` 0 for the commit of the run; `method` is named; `token_list_sha256` equals the SHA-256 of the committed token file; `record_check` reads it and prints PASS on the audit line. | `no_cs4_audit.json`; the baseline count in your note; the commit. |
| P18, the audit share (C-R owns the open-book builder) | Offline: C-R's planted value, in two stand-in run folders. Then the one open-book mechanics run on cs4's separation section (never a result). | The plant written with origin `web` is traced to its saved page; the same number written with another origin is flagged; every value with origin `web` names a saved page; the log and the pages agree by hash. | The open-book audit output; the run folder name; the commit. |

Status ladder. The statuses are those of `PARTS.md` section 2. P17 (audit half): `built on stand-ins` when the planted hits are found in your tests; `passes on sprint/int-gen-1` when stage `audit` of a cs4 or section chain run from that branch reads 0 hits; `passed in the chain` when the cs4 run of record reads 0 hits and `record_check` passes. P18 (audit share): `PARTS.md` section 2, rule 5.

## 5 Your tasks, in order

Marked **[A-now]**: can start on Wed 2 Dec morning on machine A, with nothing from any other stream. None of your tasks needs HYSYS or a live model call.

**Task 0 [A-now]. Resume.** Replace "DONE and stopped" at the top of your note by the RESUME block (section 10). Done: pushed.

**Task 1 [A-now]. The no-cs4 audit as a tool, and today's baseline.**

1. `tools/paper/audit_no_cs4.py` (new file). The chain calls it as `python tools/paper/audit_no_cs4.py --run-folder DIR` (a script path; make that work). Add `--root DIR` (the tree to audit; default: the repository that holds the script) and `--out FILE` (instead of `<run folder>/audit/no_cs4_audit.json`). Standard library only. It imports no module of the chain and writes nothing into the audited tree.
2. The entry points: every command of `STRUCTURE.md` 3.1 point 7 and 3.2, `tools/sprint/run_case.py`, and the fork's pipeline that stage `fork` starts. An entry point that does not exist in the tree is listed as "missing", not as a hit.
3. The import audit. You choose the method and name it in `method`. Proposed: walk the source with `ast` from the entry points, through every `import` and `from ... import` inside `sketch2sim` and `tools`, including imports inside functions; list each dynamic import (`importlib.import_module`, `__import__`) with file and line. A module of the bench list of `STRUCTURE.md` section 10 that is reached is a hit. The four parser modules of section 10 are "listed", not hits. Also list every input path of the run folder's `run_case_command.json` (`--image`, `--answers`, `--reactions`, `--source-sheet`, `--workbook`, `--fork-from`); a path under the bench list is a hit (`STRUCTURE.md` section 10, point 1).
4. The string audit. Tokens come from `tools/paper/no_cs4_tokens.txt` (new file). Search them in the code of every listed module and in every text that an agent reads: system prompts and schema texts in code, `agents/instructions/*.md`, `spec_loop/instructions/*.md`, `defaults.csv`, `step_defaults.csv`, `handbook_heuristics.csv`. In the new files of `STRUCTURE.md` section 2, a token in a comment or a docstring is a hit. In an older shared module it is a `comment_mention`, with file and line. Do not search the user prompts of a run.
5. "Allowed" holds one thing only: the light gate's two protected file names, opened to be hashed (`STRUCTURE.md` section 10). Add no other exception. A hit you think is wrong goes into your note as a question.
6. Output: the fields of `STRUCTURE.md` section 10, exactly: `format` (`"s2s-no-cs4-audit-1"`, unless `STRUCTURE.md` names another), `code_commit` (with a mark when the tree is dirty), `method`, `modules`, `import_hits`, `string_hits` (each: file, line, token, class, place), `comment_mentions`, `listed`, `allowed`, `hits` (a number), `token_list_sha256`. It prints the count and the hits. In what it prints, and in your note, a token is named by its class and its line number in the token file, never by its text.
7. Exit codes: 0 no hit; 1 one or more hits; 2 refused or an error. The chain records the code; a hit does not stop the chain. Tell C-R these codes in your note.
8. The token file. Two classes, as `STRUCTURE.md` section 10 gives them. Class `names`: the cs4 case name, unit tags, run ids, bench paths, oracle file names. Class `values and species`: cs4's component names and its distinctive numbers, which you take from the text bench files of section 10 (never open a `.hsc` file). Before the first count, write your rule for choosing numbers at the head of the file. After the baseline, change the list only on the advising session's word, never to lower a count. The file holds no value of test 1 or test 2. Its head says: data for the audit only; no agent reads it; no module imports it.
9. Tests in `tests/paper/test_audit_no_cs4.py`, on a made-up tree with made-up tokens in a temporary folder: a bench import at the top and one inside a function; a dynamic import; a token in code, in an instruction file, in a comment of a new file (a hit) and in a comment of an old file (a mention); the allowed hash-only names; a missing entry point; exit codes.
10. The baseline: run it with `--root C:\work\wt_int_cs4` (the advising session's integration tree; read only; it has no `tools/paper/` and no `run_case.py`). Write the output to `logs\notes_A\p_s1_audit_baseline.json` in your worktree folder (git-ignored). In your note: the count per file and class, and the fork's own files (`sketch2sim` outside `sketch2sim/optim`) counted apart, because RULES.md rule 10 freezes them.

Done: tests green; the tool and the token file pushed; the baseline count in your note. The advising session uses it to replace the list "Chain modules that hold cs4 names" in `STRUCTURE.md` section 10.

**Task 2 [A-now]. The table "values by origin".** `tools/paper/values_by_origin.py` (new file). Input: a chain run folder. It reads `base/handover.json` (`values`, `origin_counts`, `chain.write_log_sha256`) and the write log `loop/<run_id>/write_log.jsonl` of the run id that `acceptance.json` names under `inputs`. It checks: the write log hashes to `chain.write_log_sha256`; the last line with `ok` and `read_back_ok` true per (`object_kind`, `object_name`, `member`) equals the entry of `values`; `origin_counts` equals the counts of `values`; every `source` is on the closed list of `STRUCTURE.md` section 7. It prints one table per origin, with the "name in tables" of that list, the count, and each value with its `ref`. The count of `user_added` is always printed, also when it is 0. Only if Haochen chooses option (a) of `USER_SHEET.md`, section 7, point 6 (the advising session tells you): the feed values of cs4's separation section are printed in their own row, "section feed from the published solution". How the tool tells them apart is not decided: propose it in your note (for example by the text type "stream table, section feed (solved result)" in the sheet's `SOURCES.md`, or by a mark in `source.json`); the advising session decides. Output: Markdown and CSV to `--out`, outside the run folder. Test on a made-up folder in the fields of `STRUCTURE.md` 4.5 and 4.8, with one mismatch and one unknown origin. Done: pushed, green.

**Task 3 [A-now]. The audit of an open-book run.** `tools/paper/audit_open_book.py` (new file). Input: a chain run folder. Checks: (a) every file in `web/pages/` has a line in `web/web_log.jsonl` and hashes to its `sha256`; every logged page exists; (b) every write-log line with `source` `web` has a `ref` that is the SHA-256 of a saved page whose line reads `blocked` false, and the page's text holds the value (state your matching rule in the output's `method`); (c) every number of a saved page that equals a value written with another origin is listed as "web number with another origin"; (d) every `call_id` of the web log is a line of `agents/llm_calls.jsonl`; (e) `book` reads `open` wherever a value has origin `web`. A failure of (a), (b), (d) or (e) fails the audit; (c) is printed with its count for a reader. The plant: C-R makes two stand-in run folders. In one, the planted number has origin `web` and must be traced by (b). In the other, the same number has origin `llm` and must appear under (c). Agree the folders' form with C-R through the notes. The chain calls it as `python tools/paper/audit_open_book.py --run-folder DIR`, only when `book` is `open`; it then writes `<run folder>/audit/open_book_audit.json` (`STRUCTURE.md`, sections 2 and 3.1, point 7, names both). Done: both plants found in your tests; on `sprint/int-gen-1` by NG2, Fri 12:00.

**Task 4 [A-now]. A renderer for `PARTS.md`.** `tools/paper/render_parts.py` (new file). It reads `PARTS.md` from the working tree or from a ref (`--ref origin/sprint/dec7`). It prints the table. For each evidence entry it checks: a repository path exists at that ref; a run folder exists on this machine (else "not on this machine"); a commit exists (`git cat-file -e`). It writes nothing into the repository. Test on a made-up table. Done: pushed, green; the advising session can use it at each look.

**Task 5. The audit on the integration branch (from the first build, Thu 08:00; needs `sprint/int-gen-1`).** Run task 1's tool on `sprint/int-gen-1` at each new integration build, and on every chain run folder the advising session names. Write the counts per file and class into your note. With A-S1, propose who runs the audit on a search run folder (the launcher at its end, or a person; `STRUCTURE.md` section 12, point 9) by Thu 20:00.

**Task 6. The paper tables (stage N6, Mon 02:00 to 08:00; prepared on stand-ins from Sat).** One command, `tools/paper/paper_tables.py` (new file), that writes: the table "values by origin" per case; the audit counts per run (hits, mentions, listed, allowed); `PARTS.md` rendered with its evidence checked; the campaign counts (started, converged, accepted, front) from `REHEARSALS.md`, the "Rehearsals" sections of the progress notes and, for the tests, only the fixed-column rows of `ATTEMPTS_B.md` and `ATTEMPTS_C.md`; the agent calls of the chain (`basis`, `reader`, `builder`, `reviewer`) beside those of the search (A1 to A4), by extending `load_run.py`. Every started run is counted. Done: all pushed by Mon 08:00.

## 6 Interfaces

You write: `audit/no_cs4_audit.json` and `audit/open_book_audit.json` in a chain run folder, only when the chain calls you; `tools/paper/no_cs4_tokens.txt`; paper outputs outside run folders.

You read: the source tree of the commit under audit; `loop/<run_id>/write_log.jsonl`; `base/handover.json`; `accept/<run_id>/acceptance.json`; `web/web_log.jsonl`, `web/pages/`; `agents/llm_calls.jsonl`; `run_case_command.json`; `status.jsonl`; `PARTS.md`; `REHEARSALS.md`. Never a test's run folder.

Requests (a line under "Requests to other streams" in your note, addressed to one stream by name, as RULES.md section 7 says):

- C-R: stage `audit` calls `audit_no_cs4.py` with `--run-folder`, and `audit_open_book.py` with `--run-folder` when `book` is `open`; the two plant folders.
- A-S1: `record_check` reads `hits`, `code_commit` and `token_list_sha256`; open point 9.
- B-S1: the write-log fields of `STRUCTURE.md` 4.5, and `ref` as the page's SHA-256 for origin `web`.
- B-S2: where the system prompts and schema texts of the agents stand in code, so the string audit finds them.
- The advising session: the token list after the baseline; a hit you think is wrong.

## 7 Files

You own: everything under `tools/paper/` and `tests/paper/`, and `progress/P-S1.md`. New files: `audit_no_cs4.py`, `no_cs4_tokens.txt`, `values_by_origin.py`, `audit_open_book.py`, `render_parts.py`, `paper_tables.py`, and a test file for each under `tests/paper/`.

You must not edit: anything under `sketch2sim/`; `tools/sprint/`; another stream's file; `PARTS.md`, `STRUCTURE.md`, `ACCEPTANCE.md` and every other document of the advising session; the integration tree `C:\work\wt_int_cs4`. To clear a hit in someone else's file, write a request to its owner.

## 8 How a part is marked

When a test passes, write one proposed line into your note, under "Proposed PARTS lines":

`P17 | <status, one of the five> | run folder <path or "stand-ins"> | commit <id> | <date time UTC> | <what passed, one line>`

The advising session copies proven lines into `PARTS.md`. You never edit `PARTS.md`.

## 9 Gates that concern you

| Gate | Time | What it needs from you | If missed |
|---|---|---|---|
| Integration | Thu 08:00 first build (push by Thu 06:00); Thu 20:00 the build read for NG1 | the audit tool and the token file on your pushed head; the baseline count in your note | a cs4 chain run without the audit is a part test only, never a run of record |
| NG2 | Fri 12:00 | `audit_open_book.py` on `sprint/int-gen-1` | open-book runs wait for their audit before they are reported |
| NG3 | Fri 20:00 | your latest count on `sprint/int-gen-1`, for the advising session's decision on who clears the cs4 names (`STRUCTURE.md` section 12, point 2) | the decision is taken on the last count in your note |
| NG5 | Sun 12:00 | task 6 ready on stand-ins | the tables are made by hand from the tools you have |
| N6 | Mon 02:00 to 08:00 | the paper tables; all pushed by Mon 08:00 | each part is reported by its row in `PARTS.md` |

Usage guard: when the advising session says the account is at 88 % of its week, pause at a step boundary with your RESUME block written.

## 10 RESUME block, moving, commit and push

At the top of `progress/P-S1.md` keep a RESUME block: machine, working folder, branch, last commit, the exact next step, and what waits on whom. Rewrite it at every step. Your working folder is `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\p-s1-paper-tools-9472cf` on machine A, branch `sprint/p-s1-paper-tools`. A new account continues in that folder. Commit and push after every step; add files by path. The resume prompt:

```
You continue sprint work stream P-S1 on machine A, in the working folder that progress/P-S1.md names.
Read docs/optimization/sprint/RULES.md, briefs/BRIEF_P-S1_audits.md, briefs/AMENDMENTS.md and progress/P-S1.md in full (git show origin/sprint/dec7:<path> for the first three).
git fetch; stay on sprint/p-s1-paper-tools in that folder (never switch to a branch that a worktree folder holds); git pull --ff-only.
Read the requests addressed to P-S1 in the other branches' progress notes.
Do the next step named in the RESUME block, editing only files your stream owns.
Commit and push after each step and update the note. This stream never starts HYSYS.
```

## 11 Forbidden for you

- Every rule of `RULES.md` section 3 stays.
- No HYSYS. No live model call.
- No test input. Never open anything under `C:\work\test sets`, never a test's run folder, never a value of a test in the token file or in any other file.
- No cs4 value or name outside the token file and your tests. Your tools' code holds no token: the token file is their only list.
- The audit never weakens: no "allowed" entry beyond the light gate's hash-only names; no token removed to lower a count; no file outside `tools/paper/` edited to clear a hit.
- The audit never loads a module of the chain and never writes into the tree it audits.
