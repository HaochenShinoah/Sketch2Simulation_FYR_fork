# P-S1 progress (the paper tools, machine A, branch sprint/p-s1-paper-tools)

## Questions for Haochen (open; work goes on meanwhile)

1. **Owner of `tools\paper\`.** RULES.md section 4 names Codex (branch `sprint/codex-paper`) as the owner of `tools\paper\`. Codex was never started; the advising session gave the folder to this stream on 2 Dec, about 01:00 (its start message). Please confirm, and let the advising session move the row of section 4 to P-S1 (`sprint/p-s1-paper-tools`), so that merge 2 takes this branch.

## Working folder and branch

Working folder: `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\p-s1-paper-tools-9472cf` (a worktree of FORK on machine A). Branch: `sprint/p-s1-paper-tools`, made at `0a39ad4` (the head of `sprint/dec7` on 2 Dec, 01:00); this worktree holds it, so never switch to it in another folder. Python: FORK's `.venv\Scripts\python.exe`, run from the working folder (`import sketch2sim` resolves inside it).

Files this stream owns (start message of the advising session): everything under `tools\paper\`, the tests under `tests\paper\`, and this note. It edits no other file.

## Brief (the advising session's start message, 2 Dec 2026, about 01:00; in short)

Write five scripts, in this order, each with a stand-in test under `tests\paper\` that needs no HYSYS and no model call. The scripts import nothing from another stream's unmerged branch: they read files.

1. `tools\paper\audit_forbidden.py`: the audit of RULES.md rule 20. It takes the path of a list file (one forbidden string per line; the file lies outside the repository and is never committed, printed or copied) and a set of repository paths; it searches every text file for each entry and prints each hit as file, line number and the entry's line number in the list file, never the entry itself; exit code 1 on any hit. Test: a made-up list in a temporary folder.
2. `tools\paper\load_run.py`: reads one run folder of the launcher into plain tables (evaluations with phase, arm, seed, converged flag, failure class, objectives; the front; the flags; the agents' call counts and fallbacks when present). Stand-in: the launcher's own stand-in end-to-end logic in a temporary checkout of A-S1's branch, or a small fixture that follows `BASE_FOLDER.md` and the ledger's documented fields; the note says which.
3. `tools\paper\figures.py`: from one or several run folders: hypervolume against evaluation count for the engine arm and the random arm (through the fixed frame file of the run folder; several seeds as thin lines with a median); the three pairwise views of the verified front; a bar chart of the capital cost by unit for a chosen point; a table of agent calls, tries and fallbacks. Every label that shows capital cost says "CapEx, study estimate".
4. `tools\paper\reprice_sensitivity.py`: an offline check of the cost estimate on stored rows: the capital cost of one equipment class at a time scaled by 0.75 and by 1.4, then about 1000 random draws with every class scaled independently between those factors (fixed seed); for each point of the verified front, the share of draws in which it stays non-dominated; also the share of capital cost that comes from items priced at the edge of a cost curve or as parallel units.
5. `tools\paper\results_index.py`: one Markdown table per case from a list of run folders: the folder, the commit, the arm and seed, the level reached (RULES.md section 2.1), the size of the front, and for an agent-driven run which agents acted from the model.

Rules: never start HYSYS, make no live model call, write no value of a test case anywhere. Work unattended: questions go to the top of this note. One review agent reads all five scripts before the last push. When all five are pushed and reviewed, stop.

## What this session read (RULES.md rule 15)

- At the head of `origin/sprint/dec7` (`0a39ad4`): RULES.md, briefs/AMENDMENTS.md (amendments 1 to 9), PLAN.md in full; of FREEZE.md only the Status, the section "Search profile, order and commands", the rules of the freeze and the amendments to those rules. A search for the section headings of FREEZE.md showed their titles, which name each test's source; no section of a test, no table of answer or source sheets and no Disclosures were opened, and nothing of a title is used.
- At the heads of the other streams' branches (`git show`, 2 Dec, about 01:05): A-S1 (`c816e48`): `run_search.py`, `paper_log.py`, `BASE_FOLDER.md`, its progress note, its test file, and the output names in `pareto_run.py`, `pareto_verification.py`, `pareto_delivery.py`, `nominal_report.py`; A-S2 (`1a8380c`): `hv_frame.py`, `screening_sizing.py` (the pricing and the item fields), `metrics_engine.py` (the screening breakdown and the flags), `evaluator.py` (the row), its progress note; B-S2 (`efc52d1`): `agents\_harness.py` (the call log, the records, `summarize`), the agent names of A1 to A3 and the output fields of `a3_tradeoff.py`; A-S3 (`66fd67d`): the events log and its counts in `agents\a4_correction.py`.
- In the shared notes folder of the session group (outside the repository) only three notes written by build streams (A-S1, A-S2, A-S3 status notes of 1 Dec); no other file there was opened.
- Nothing under `C:\work\test sets`, nothing under `C:\work\S2S_handover_*`, no run folder, no file of Claude's auto-memory for this repository. This session has seen no value of a test case.

## Decisions received

- **Amendment 1** (cost rules, 1 Dec 20:12): the frame is A-S2's `hv_frame.py` with margin 0.5; an unsized point is a failed point (`sizing_failed`); texts and figure labels say "CapEx, study estimate"; the textbook's accuracy of an estimate of this kind is about +40 % to -25 % on a plant total, and "±30-50 %" is written nowhere. The reprice check (script 4) uses these two factors, 1.4 and 0.75.
- **Amendment 5** (rules for every stream): RULES.md rules 15 to 20; a progress note names a test by its name and unit types only, quotes nobody and gives no path outside the repository other than those RULES.md names; requests travel through git, each addressed to one stream; the resume prompt of RULES.md section 7.
- **Amendment 6** (the minimum target): the record names of the run folder (`agents\model_pin.json`, `agents\llm_calls.jsonl`, `agents\<agent>_<call_id>.json`, `agents\summary.json`, `a3_tradeoff.json`, `a4_events.jsonl`, `a4_summary.json`, `record_check.json`); the results index lists every agent-driven run with its commit, its outcome, which agents acted from the model and the count of A4's fallbacks at other triggers; for the run of record it holds the SHA-256 of `agents\llm_calls.jsonl` and of `record_check.json`; the run with the agents off is the comparison arm. Scripts 3 and 5 follow these names.
- **Amendment 9** (after a test's first attempt): attempt 1 stays blind; this stream reads no run folder of a test attempt.
- Amendments 2, 3, 4, 7 and 8: read; nothing in them is addressed to this stream.

## Done

| Step | What | Tests | Commit |
|---|---|---|---|
| 0 | Branch `sprint/p-s1-paper-tools` made at `0a39ad4`; this note | none yet | 210c28b |
| 1 | `tools\paper\audit_forbidden.py`: `python -m tools.paper.audit_forbidden --list LIST PATH ...`. Prints each hit as `file:line: entry N` (N = the entry's line in the list), never an entry; every printed path has each entry masked as `***`; the list's SHA-256 is printed for the match with FREEZE.md. Three modes: the working tree (default; skips `.git`, `.venv`, the caches, `--exclude` patterns), `--ref REF` (the files of a commit or branch, no checkout: for every progress note at a branch head) and `--diff RANGE` (the added lines with their new line numbers; `--include-removed` also the removed ones). Text: BOM UTF-8/16/32, else no NUL byte (UTF-8, else cp1252); a binary file is skipped and counted, a zip container (`.xlsx`, `.docx`) has its members searched; file and folder names are searched. Case is ignored by default (a superset of a plain search; `--case-sensitive`). Exit 0 none, 1 a hit, 2 refused (a list inside the repository or a searched path, an empty list, a missing path, a git error). Writes no file | `tests\paper\test_audit_forbidden.py`: 11 passed (made-up entries in a temporary folder; throwaway git repositories for `--ref` and `--diff`). Smoke on this worktree with a made-up list: 589 files in 10 s; the only hits are the test file's own made-up entries | b124eb0 |
| 2 | `tools\paper\load_run.py`: `python -m tools.paper.load_run RUN_FOLDER [--search-id ID] [--out DIR]` (a search folder given directly is accepted). Tables: `evaluations` (every E1 row joined with its paper-ledger line: phase by origin, base / Morris / Sobol / COBYQA backbone / trust-region BO on the engine arm and `<arm> design` on a baseline arm, `check (...)` for check rows; arm, seed, converged, feasible, failure class and reasons, restarts, the objectives, timing, x), `front` (the points of `pareto_front.json`, verified values, the linked verify row, knee, TAC-minimal, recommended, A3's choice), `flags` (edge-priced and parallel-unit items, `utility_fallback`, `feed_cost_excluded_no_price`, `sizing_failed`), `capex_items` (each item's class, size, edge, parallel units, bare-module cost and share; the total-module factor taken from the row itself as CapEx over the bare-module sum), `agents` (calls, tries, accepted try, try outcomes, fallbacks by reason, tokens, latency: the harness's `summary.json`, else counted from `llm_calls.jsonl` and the records), `agent_records`, `a4_events`; and `facts` (commit, case from `base_case_id`, arm, seed, budget, rows by phase, exit, stop rule, frame and its SHA-256, which agents acted from the model, A4's fallbacks and errors at other triggers, the SHA-256 of `agents\llm_calls.jsonl` and of `record_check.json`). A torn last line is left out with a note; any other bad line is refused by its number. `--out` inside the run folder is refused (run folders are read-only) | `tests\paper\test_load_run.py`: 8 passed. Stand-in: BOTH ways. The committed tests use run folders that `tests\paper\standin_run.py` writes with made-up numbers (a two-variable problem, four invented cost items) in the layout and fields of A-S1's launcher, A-S2's frame and breakdown, F1/F2, B-S2's harness and A-S3's events, as read at their branch heads. Once, in this session's scratchpad (never committed): A-S1's own end-to-end stand-in (`Case` of `tests\optim\test_run_search.py` at `c816e48`, FakeHysys, budget 30, engine arm seeds 1 and 2, random arm seeds 1 and 2) in an extract of that branch (`git archive`: no checkout, no worktree), then `load_run` on the four folders: phases, arm, seed, convergence, the 10 check rows, the summary, the frame and the empty front with its status `insufficient_calibration` (on the fake every row is infeasible, as A-S1's note says) all read | 4c5c057 |
| 3 | `tools\paper\figures.py`: `python -m tools.paper.figures RUN [RUN ...] --out DIR [--frame FILE] [--point [RUN:]EVAL_ID] [--formats png,svg,pdf]`. Each figure as PNG and SVG (text kept as text) with its data as CSV, and `figures_manifest.json` (inputs with search id, commit and frame; outputs with SHA-256; notes). (1) `hv_curves`: hypervolume against the evaluation count per arm, each seed a thin line, the median of the seeds thick (a run that stopped early keeps its last value); every run through ONE frame: `--frame`, or the runs' own frame files, which must be the same frame, else refused; the curve is recomputed from the paper ledger (feasible and converged, as `paper_log` counts) with the engine's `hypervolume` and checked against the run's own `hv_curve.csv` (a difference is noted); end labels only where they cannot collide, the legend always. (2) `front_<run>`: the three pairwise views of the verified front (F1's verified values), the other feasible search rows in gray, A3's choice (else F1's recommended id, knee, first point) ringed and named. (3) `capex_by_unit_<run>_<id>`: each unit's bare-module cost times the row's own total-module factor (the bars add up to the point's CapEx), units with an edge-priced or parallel item in the second color with a legend; a front point's costs come from its verify row. (4) `agent_calls.csv` / `.md`: calls, tries, accepted try, rejected tries, fallbacks with reasons, tokens, latency, which agents acted from the model; A4 at the crash trigger and its fallbacks, errors and not-asked at other triggers. Every capital-cost label says "CapEx, study estimate". Colors: the first three categorical slots of the reference palette of the `dataviz` guidance (blue, orange, aqua; light mode), gray context, hairline solid grid. That guidance's palette validator could not be run (no Node.js on machine A, and nothing may be installed); the three slots are used unchanged, and the palette's own documentation reports them as passing the all-pairs checks in light mode. The figures were rendered once from stand-in runs and looked at: two layout faults found and fixed (a footnote over the axis label, colliding end labels) | `tests\paper\test_figures.py`: 8 passed (all outputs written; the curves equal the runs' own `hv_curve.csv`; the median is the seeds' median; the SVGs say "CapEx, study estimate"; the bars add up to the point's CapEx and come from F1's linked row; the agent table; different frames refused; an output inside a run folder refused). `tests\paper`: 27 passed | (this commit) |

## Next step

4. `tools\paper\reprice_sensitivity.py` with its stand-in test.

How the advising session runs the audit before a push of `docs\optimization\sprint` (rule 20), from the repository: `.venv\Scripts\python.exe -m tools.paper.audit_forbidden --list <list outside the repository> docs\optimization\sprint --diff origin/sprint/dec7..HEAD`, and for each stream's note `... --list <list> docs\optimization\sprint\progress --ref origin/<branch>`. Exit 1 lists the places; the entries never appear.

## HYSYS runs

None. This stream never starts HYSYS.

## Requests to other streams

None yet.

## Resume prompt

RULES.md section 7's prompt, filled in (this stream has no brief file; its brief is the section "Brief" above):

```
You continue sprint work stream P-S1 on machine A, in the working folder that progress/P-S1.md names.
Read docs/optimization/sprint/RULES.md, briefs/AMENDMENTS.md and progress/P-S1.md (its section "Brief" is the brief) in full.
git fetch; stay on sprint/p-s1-paper-tools in that folder (never switch to a branch that a worktree folder holds); git pull --ff-only.
Read the requests addressed to P-S1 in the other branches' progress notes and in REHEARSALS.md.
Do the next step named in the progress note, editing only files your stream owns.
Commit and push after each step and update the progress note. This stream never starts HYSYS.
```
