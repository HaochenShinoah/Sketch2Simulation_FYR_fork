# A-S3's review of B-S2's two additions to A3's tables (commit 6c86dca; amendment 48, 48.10)

**Verdict (3 December, about 19:46): NO BLOCKER. No should-fix. Two remarks, no action needed.** This review answers the advising session's message of about 19:32, which named A-S3 the reviewer. Its points (1) to (5) hold.

On point (6), stated plainly:
- **The text given to A3's model CHANGED.** The change is in the user message only; `SYSTEM_PROMPT` and `SCHEMA` do not change. **So the change goes through the prompt audit on machine C after the push.**
- **The allowed-cells check's code did not change.**
- **The judge's file, `record_check.py`, did not change.** The A3 function it calls, `recheck`, did: it now reads the stored record's format.

## What was read, and how

**The commit.** 6c86dca (parent 1803951) is on B-S2's local branch `sprint/b-s2-a3-format2-held`. A-S3 read it with git: `git show`, `git diff`, and `git archive` into A-S3's scratch folder.

**Its three files, with their blob hashes.** The pushed commit will have another hash. It is this review's object when each of its three files has the hash at 6c86dca (`git rev-parse <commit>:<path>`), or when `git diff --quiet 6c86dca <commit> -- <the three files>` holds.

| File | Hash at 6c86dca | Hash at 1803951 |
|---|---|---|
| `sketch2sim/optim/agents/a3_tradeoff.py` | e05b0a8ddb4588e9bb6a613db5e1336c4030a271 | 616876656a8c635a6dd9c614d2dc32e94faaa0c3 |
| `tests/optim/test_agents_a3.py` | 9a7520dfb5be4e5e66a19ed6c376fc02a2939d6a | b85dd3d85fbaa793fa5db27b29d32979a02e3e6d |
| `tests/optim/b_s2_helpers.py` | 5b81844874d661d3b86d1e6c93bfc5149f9e2ce6 | 522be61a38f0aa5e025dbf756b0ece5a44bc5d65 |

**B-S2's note.** Read at the tip of `origin/sprint/b-s2-agents`, 7731339, in two sections: "Both additions to A3's tables: the exact changes" and "A3's format 2 as built".

**`record_check.py`.** Read at the gate build b8e6c0f, because B-S2's branch does not hold it.

**No pytest ran, and no test function was called.** A-S1's smoke marker has stood on machine A since 19:30.

**What did run.** All of it was read only:
- A3's module from 1803951 and from 6c86dca, each loaded from its own `git archive` export, on copies of three real search folders:
  - the front of D1-2 (`runs\cs4_s1_design_2\search\da532379...`, with its rows);
  - the folder of Wednesday's accepted answer (`logs\notes_A\b-s2_a3_1\search`);
  - the folder of tonight's accepted answer of NG1 (c) (`logs\notes_A\b-s2_a3_2\search`).
  - The two answers' folders ran with the rows of the search they answered (`runs\cs4_s1_fresh_2\search\71416180...\evaluations.jsonl`).
  - On each copy the module called `build_tables` (both formats, in the new code), `build_user_prompt`, `fallback_answer` and `check_answer`. Where a stored answer is present, it also called `recheck`.
- A second script, which imports nothing of the tree, computed the strict points and the hull by another method.

Nothing in the tree, in a run folder or in a notes folder was written.

## Point by point

### (1) A mark on each strictly non-dominated point, and a range table over those points only: HOLDS

**Which points count as strict.** `_strict_points` starts from the verified points of the front whose three objectives are all finite numbers: CapEx, OpEx per year and CO2e per tonne. It keeps each point that no other such point dominates in the plain sense. Dominating means no worse in all three objectives and better in at least one, with no epsilon.
- F1's front uses the epsilon rule (`pareto_verification.py`: a competitor must improve each objective by more than its epsilon).
- So the strict points are the subset of the verified front that 48.10 asks for.

**What format 2 writes:**
- the flags of each strict point gain `strict`, with no number;
- the table `strict_front` holds the strict points' ids, as ids;
- `counts/strict_front_points` holds their number, written also when it is 0;
- `ranges_strict` holds, over the strict points only, the minimum, the maximum and the span, plus the span in percent of the minimum when the minimum is above 0. It covers the three objectives, energy per tonne, purity and TAC per year (`STRICT_RANGES`).

**Checked:**
- On the three folders, the code's strict ids equal those of A-S3's own dominance test. That test compares every pair and imports nothing of the tree.
- The points flagged `strict` are exactly those ids.
- On D1-2, the strict ids and the spans equal the advising session's numbers. By the note rules they are not written here.

### (2) The switch prices along the lower convex hull of TAC against CO2e (both per tonne of product), as table cells: HOLDS

**The walk.** `_carbon_steps` builds the steps as follows:
- It starts at the point of least TAC per tonne. Ties go to the lower CO2e, then to the lower id.
- Each step goes to the point of lower CO2e with the least price. The price is the TAC increase per tonne over the CO2e decrease per tonne, times 1000, in USD per tonne of CO2e.
- Ties within 1e-9 go to the lower CO2e, so a point in the middle of a straight run is passed over.
- The walk ends when no point has lower CO2e.

This is the gift-wrapping walk of the lower hull, from the TAC minimum toward lower CO2e. The units hold: USD per tonne of product over kg CO2e per tonne of product, times 1000, gives USD per tonne of CO2e.

**The cells:**
- `carbon_steps/start_eval_id`;
- for each step k: `k.from_eval_id`, `k.to_eval_id`, `k.switch_price_USD_tCO2e`, `k.tac_USD_t_increase` and `k.co2e_kg_t_decrease`;
- `counts/carbon_steps`, only when there is at least one step. With no step, the prompt says so (`NO_STEP_NOTE`).

**Checked:**
- On the three folders, A-S3 built its own lower hull by another method: the monotone chain, with points on a straight run dropped. It gives the same start, the same steps and the same prices, within 1e-12 relative (1e-9 absolute).
- The prices rise from step to step, as they must on a convex hull.
- On D1-2, the start, the steps and the prices equal the advising session's numbers.
- A-S3 recomputed by hand the hand values of the strict-point test and of the six-point step test, and they agree.

### (3) The recheck in A3's own file reads the stored record's format: HOLDS

**What changed.**
- `recheck` takes `format` from the stored record, or format 1 when the key is missing. It builds the tables in that format and compares them with the stored SHA-256 and the answer, as before.
- A format that A3 does not know is one problem, named as such.
- `write_tradeoff` writes the format of the tables it used.
- Format 1's name is the very string that the old code wrote (`b-s2-a3-1`), so every answer stored before the change reads as format 1.

**Checked.** On copies of tonight's accepted answer and of Wednesday's, `recheck` gives no problem under the new code, as under the old.

**Item 5 of `record_check.py`** (read at b8e6c0f) asks four things:
- the stored answer's source is the model (`llm`);
- the recommended point is a verified point of the front;
- `seams.a3_recheck`, which is `a3_tradeoff.recheck`, gives no problem;
- the run holds exactly one A3 record, of source `llm`, with the stored answer's call id.

None of them reads the tables' format. Only the third touches the changed code, and it gives no problem on tonight's answer. So that answer still passes item 5. This is shown by reading; the judge was not run.

### (4) Additive: format 1's cells and behaviour unchanged, nothing outside A3's own files changes: HOLDS, with one disclosed test helper

**Format 1 is unchanged.** On the three folders, the new code with `table_format=FORMAT_1` gives exactly the old code's output:
- the same cells (every cell, in order, with its value and id mark);
- the same SHA-256 and the same flags;
- the same user message, word for word;
- the same fallback answer.

**Format 2 only appends.** It begins with format 1's cells, in the same order. It adds only cells of the tables `strict_front`, `ranges_strict` and `carbon_steps`, and two keys of `counts`. The format-2 fallback prefers `ranges_strict` and adds a statement of the steps. It passes `check_answer` on the three folders.

**Unchanged, `ast`-equal to 1803951:** `SYSTEM_PROMPT` (with the same SHA-256), `SCHEMA`, `check_answer`, `text_problems`, `numbers_in` and `matches`. The commit touches only its three files. `record_check.py`, `live_check.py` and the harness are untouched.

**The one file outside A3's own: `tests/optim/b_s2_helpers.py`.** It is the obedient stand-in's test helper, and B-S2's note discloses the change.
- `_json_after` now skips lines until one starts with `{` or `[`.
- Every header it is called with is followed by a JSON list or object: A1's objectives, variables and structural entries, and A3's tables. So for each of them it reads the same value as before.
- The one difference is A3's tables in format 2, which it now finds after the two new lines. The change is additive.

### (5) The tests fail on the old code: HOLDS

**What `test_agents_a3.py` gains.**
- Its 19 cases become 30. There are 9 new functions, 2 of them with 2 parameters each, so 11 new cases.
- One line of one existing test changes: the table `counts` gains the two new counts.
- No test is removed. At module level, only helpers, constants and an import of `hashlib` are added, and nothing already there changes.

**Why each fails on 1803951's A3 file.**
- Each of the 11 new cases needs the new interface: `table_format`, `FORMAT_1`, the format-2 cells or the prompt's new lines.
- The changed line fails there too, since the old tables have no such counts.
- This agrees with B-S2's failing-first run: 12 fail, and the others pass.

**The format-1 pin pins today's tables.** It holds two SHA-256 values and the Spearman values, computed by 2ee713c's code. The equality of format 1 on three real folders (point 4) backs it.

### (6) What changed, plainly

**The text given to A3's model: CHANGED.** For format-2 tables:
- the user message's flags line gains `strict`;
- two lines follow the tables' header: the strict note, then the steps note, which gains one sentence when there is no step;
- the JSON of the tables holds the new cells.

`SYSTEM_PROMPT` and `SCHEMA` do not change. **So the change goes through the prompt audit on machine C after the push.** B-S2's note says the same.

**The allowed-cells check: its code did not change.** What it allows grows: it admits every number of the tables, so now also the switch prices, the step sizes and the strict ranges. One new test shows that a switch price or a strict span passes the check and that a made-up price fails it.

**The judge: `record_check.py` did not change.** The A3 function it calls, `recheck`, did: it now builds the tables of the stored record's format. For a format-1 record it builds exactly the old tables (point 4), so its result on every answer stored before the change is the same as before.

**The live check, `live_check.py`, did not change.** It calls `write_tradeoff`, which now builds format 2 by default, so Friday's live check of A3 sends the new text.

## The spot check of D1-2

The new code ran on a copy of D1-2's front. Its results equal the numbers of the advising session's message:
- the strict ids;
- the start of the steps;
- the steps, with their prices;
- the spans of the strict ranges.

By the note rules, the numbers are not written here.

## Remarks (no action needed)

**R1, the default of `A3Tables.table_format`.** The field defaults to format 2.
- Only tests build `A3Tables` by hand, and they build it from a format-2 build, so the format is right.
- Suppose a table built by hand from format-1 cells left the field out. It would be written as format 2. The recheck would then build format 2 and report that the tables changed, so the slip could not pass silently.

**R2, the pytest run that is owed.**
- B-S2's plain script called the 30 cases of `test_agents_a3.py`, and the A3 tests of `test_agents_helpers.py` and `test_agents_live_check.py`.
- `test_agents_e2e.py` also calls `recheck`, after a chain run with the obedient stand-in, which reads the tables through the changed helper.
- That file falls within B-S2's planned set (`test_agents_*.py`), so nothing needs adding. It is named here so that its result is read with the rest.
