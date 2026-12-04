FOR THE ADVISING SESSION: K-S1's contract is pushed at e37f0d44 (handbook.py: the fixed names, the closed lists, the four tables, the settings, a stand-in; `retrieve` shows no card yet); I ask that the head enter the next build (BUILD REQUEST below) and nothing else; next: the loader and the two stages. Fri 4 Dec 2026, 18:06 UTC.

# K-S1: the handbook retrieval tool (progress note)

Folder: `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\nifty-bassi-55d459` (machine A). Branch: `sprint/k-s1-handbook-tool`, cut from `origin/sprint/b-s2-agents` at 931fb2d7 (the exception of amendment 119.2, item 3). Brief: `briefs/HANDBOOK_RAG_2026-12-04.md` (binding through amendment 119).

## RESUME

- Done: task 1, the contract (e37f0d44): `sketch2sim/optim/agents/handbook.py` and `tests/optim/test_k_s1_handbook_contract.py`. The self-check `python -m sketch2sim.optim.agents.handbook --self-check` prints PASS (plain python, no pytest, nothing started; under A-S1's marker).
- Next: task 2 in `handbook.py`: the loader with the fixed-list refusal; stage 1 over the card file; stage 2 with the injectable embedder; the guard (ctx.live, `S2S_OPTIM_LIVE_LLM=1`, no pytest); the one batched `embed_texts` call in a daemon thread with the 30 s deadline; the caches (`agents/handbook_vectors.json`, query vectors per run); the log (`agents/handbook_log.jsonl`); the self-check extended. Tests in `tests/optim/test_k_s1_handbook_tool.py`. Then task 3 (what each wired agent calls), then task 4 (the request to B-S1).
- What a successor must know: no pytest on machine A while `C:\work\Sketch2Simulation_FYR_fork\logs\notes_A\HYSYS_IN_USE_*.md` stands (A-S1's since 17:27, until about 22:00); push then under the night-build rule with the block below. The names of the page's section 3, item 11 are never renamed. Run code from this folder with `$env:PYTHONPATH = '<this folder>'; C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe ...` in one command line. `spec_loop` is not on this branch (it is B-S1's): read it with `git show origin/sprint/b-s1-spec-loop:<path>`.

BUILD REQUEST: head e37f0d44 of `sprint/k-s1-handbook-tool` (after `sprint/b-s2-agents` in the order of amendment 119.7). Files it changes: `sketch2sim/optim/agents/handbook.py` (new), `tests/optim/test_k_s1_handbook_contract.py` (new), this note. QUICK FILES: `tests/optim/test_k_s1_handbook_contract.py`. No module imports `handbook.py` yet, so no other test changes.

## Pushed without a test run on machine A

| Commit | What | Test files owed |
|---|---|---|
| e37f0d44 | the contract | `tests/optim/test_k_s1_handbook_contract.py` (one test skips where `spec_loop` is not in the tree: on this branch it skips; in a build it runs) |

Under the marker each commit above was checked by the self-check only (PASS), and both files parse. Every line of code in it is complete as written.

## The contract (task 1)

Everything is in `sketch2sim/optim/agents/handbook.py`; the module imports no other module of the optimizer at module level (the self-check imports A1's module inside its function to pin the copy of `KIND_OF_TYPE`).

- The names of the page: `retrieve(ctx, agent, queries)`; `AGENTS` (`basis`, `a1`, `reviewer`, `builder`); `CardQuery(unit_kind, hysys_type, decision)`; `Retrieval` with `cards`, `ids`, `by_query`, `block`, `mode`, `seqs`, `record`; `LOG_FILE` (`handbook_log.jsonl`), `VECTORS_FILE` (`handbook_vectors.json`), `PIN_KEY` (`embedding`); `MODES` (`embedding`, `exact_only`); `STAGES` (`exact`, `nearest`).
- Names added (allowed by the page): `CARD_COLUMNS`, `SOURCE_COLUMNS`, `LEFT_OUT_COLUMNS`, `PROMPT_FIELDS`, `UNIT_KINDS`, `TOPICS`, `TYPE_KIND`, `TABLES`, `Decision`, `FIELD_SHAPE`, the settings, `BLOCK_HEADING`, `RELATED_HEADING`, `resolve`, `exact_matches`, `render_block`, `block_without`, `ids_for`, `cards_schema`, `inputs_of`, `basis_queries`, `a1_queries`, `reviewer_queries`, `builder_queries`, `stand_in` (`StandIn`, `STAND_IN_CARDS`), `self_check`.
- `Retrieval.cards`: one mapping per card shown, in the block's order: `card_id`, `unit_kind`, `topic`, `text`, `quantity`, `unit`, `low`, `high`, `typical`, then `query` (the index of the first query that returned it), `stage`, `score`. `Retrieval.record` (a plain dict, the `retrievals` of `run_agent`): `seqs`, `ids`, `mode`, `card_file_sha256`, `embedding_model` (None unless stage 2 ran).
- The query is resolved by the agent's table: the decision gives the topic and, where the decision fixes it, the unit kind; else the query's own unit kind (when it is on the list), else the kind of its HYSYS type, else `any`. Stage 1 matches the kind or `any`, and the topic (every topic for `review`); a query of kind `any` matches the `any` cards only. A query field that is not an identifier (`FIELD_SHAPE`: letters, digits and `_`, at most 64), a decision that is not in the table, or an agent that is not wired returns no card; the log (task 2) will name why. A retrieval never raises.
- The block: the heading line `BLOCK_HEADING` (it names the cards as DEFAULT handbook rules), then one JSON object per card with only `card_id`, `unit_kind`, `topic`, `text`, `quantity`, `unit`, `low`, `high`, `typical`. Never `source`, `locator` or `marker`.
- `retrieve` in this push shows no card and writes no file; its body comes in task 2. The stand-in (`stand_in()`) does stage 1 over seven made-up cards (`SI-01` to `SI-07`; they name no process, no product, no species and no book), writes nothing, calls nothing, and numbers its `seqs` from 1.

### The closed list of `unit_kind` (13)

The values of A1's `KIND_OF_TYPE` in its order: `heater`, `cooler`, `pump`, `compressor`, `valve`, `vessel`, `mixer`, `tee`, `pfr`, `column`, `recycle`; then `air_cooler`; then `any`. `TYPE_KIND` is a copy of `KIND_OF_TYPE` (a test and the self-check pin the copy, so this module does not import A1's module and its imports).

### The closed list of `topic` (20), with the meaning K-S2 writes against

| Topic | Meaning (the decision a card serves) |
|---|---|
| `outlet_temperature` | the outlet temperature of a unit (a heater, a cooler, an exchanger), and the utility or the approach that bounds it |
| `outlet_pressure` | the outlet pressure of a unit (a pump, a compressor, a valve), and the drop or the ratio that sets it |
| `top_pressure` | a column's operating pressure (its top and its bottom pressure), and the condensing temperature that sets it |
| `reflux_ratio` | a column's reflux ratio: its start value or its specification |
| `stage_count` | a column's number of stages or trays, and what turns a count of theoretical stages into trays (efficiency, margin) |
| `property_package` | the thermodynamic model (the property package) of the case |
| `feed_stage` | the stage on which a column's feed enters |
| `pressure_drop` | the pressure drop of a unit (an exchanger, a valve, a vessel, a column's condenser or reboiler) |
| `efficiency` | the efficiency of a pump or a compressor |
| `duty` | the heat duty of an exchanger |
| `split_fraction` | the split of a tee |
| `condenser_type` | a column's condenser: total or partial |
| `distillate_rate` | a column's distillate rate |
| `purity` | a product's purity specification (the fraction of a component) |
| `recovery` | a column's recovery specification |
| `bed_volume` | the volume of a reactor bed |
| `feed` | a feed stream's temperature, pressure, flow or composition (the user's sheet gives them; a rule only fills a gap) |
| `sizing` | a rule that sizes or shapes equipment (dimensions, holdup, velocity, spacing, margins); no wired agent decides it |
| `structure` | a rule on the flowsheet's structure (which units, their order, recycle and purge, the sequence of separations); no wired agent decides it: the drawing fixes the structure |
| `general` | a general rule of design that serves no decision above and is no rule of sizing or of structure (for example the choice of an equipment type) |

The first five are the `slot` values of the 27 rows (which stay the topics of the first 27 cards). `property_package` and `feed_stage` are the basis decisions beside `stage_count`. The next ten are what A1's slots and the builder's template slots need. The last three take the rules of a listed table that serve no decision of a wired agent, so that every rule of a table can be carded whole (section 2, item 3); the reviewer sees them (its `review` takes every topic of a unit kind), and stage 2 can reach them.

### The tables per wired agent (`TABLES`)

| Agent | Decision (its own name) | Topic | Unit kind fixed by the decision |
|---|---|---|---|
| basis | `property_package` | `property_package` | `any` |
| basis | `stage_count`, `feed_stage` | the same | `column` |
| a1 | `outlet_temperature`, `outlet_pressure` | the same | (the slot's kind) |
| a1 | `split_fraction` | `split_fraction` | `tee` |
| a1 | `top_pressure`, `recovery`, `reflux_ratio`, `stage_count` | the same | `column` |
| a1 | `bed_volume` | `bed_volume` | `pfr` |
| a1 (skeleton path, bench only) | `temperature`, `pressure`; `flow`, `feed_ratio`; `product_fraction` | `outlet_temperature`, `outlet_pressure`; `feed`; `purity` (column) | |
| reviewer | `review` | every topic | (the unit kind of the case) |
| builder (feed stream) | `temperature`, `pressure`, `molar_flow`, `composition` | `feed` | `any` |
| builder | `pressure_drop`, `outlet_temperature`, `duty`, `efficiency`, `outlet_pressure` | the same | (the kind of the HYSYS type) |
| builder | `splits` | `split_fraction` | `tee` |
| builder (distillation) | `top_pressure`, `bottom_pressure`, `condenser_temperature` | `top_pressure` | `column` |
| builder (distillation) | `condenser_type` | `condenser_type` | `column` |
| builder (distillation) | `condenser_pressure_drop`, `reboiler_pressure_drop` | `pressure_drop` | `column` |
| builder (distillation) | `start_reflux_ratio`, `final_reflux_ratio` | `reflux_ratio` | `column` |
| builder (distillation) | `start_distillate_rate` | `distillate_rate` | `column` |
| builder (distillation) | `final_purity`, `final_recovery` | `purity`, `recovery` | `column` |

The builder's table covers the 21 slot names of `TEMPLATES` in `spec_loop/templates.py` at `origin/sprint/b-s1-spec-loop` 80f4298 (checked by reading that file; the self-check checks it again in any tree where `spec_loop` is importable). `bottom_pressure` and `condenser_temperature` look under `top_pressure`, because the column's pressures and the temperature of a partial condenser follow one rule (the coolant's condensing temperature; row TW-01 is under `top_pressure`). A1's `spec_goal` (an unknown kind of specification, skeleton path only) has no row on purpose: it returns no card.

### The settings (section 3, item 10), with their reasons

| Setting | Value | Reason |
|---|---|---|
| `K_NEAREST` (the page's `k`) | 3 | Stage 2 gives related rules for context beside the exact matches; three per query keeps each block short while still reaching a rule filed under another topic or kind. It is the designed size of stage 2, not a safety net. The paper reports the share of each stage. |
| `MAX_CARDS_PER_DECISION` | 300 | A safety net under `RULES.md` rule 24, never the planned end. The largest exact match of one decision is the reviewer's `review`: every card of a unit kind and of `any`, which can approach the whole file. Two books' rule tables and lists hold a few hundred rules (K-S2's fixed list will give the count), so 300 is about three times the bound expected. The self-check prints the case-free bound (the largest exact match of one decision over every kind) once the card file is in the tree and fails if 300 is below three times it; I then raise it and say so here. |
| `MAX_CARDS_PER_CALL` | 900 | A safety net under rule 24. A reviewer call on a case with many unit kinds can show every card of the file once; three times a file of a few hundred cards. Stage-2 cards are cut first, lowest score first. The self-check gets the same check against the card file. |
| `MAX_SENTENCE_CHARS` (the longest sentence of a card) | 300 characters | One sentence of about fifty words holds a rule with its condition and its numbers, as today's 27 rows need; no paragraph of a book fits in it; a block of a hundred cards stays near thirty thousand characters. K-S2 writes against this figure. |
| `EMBED_DEADLINE_S` | 30 s | The page's figure until B-S2's and C-R's live calls have measured an embedding call; then at least three times the longest measured call (rule 24), stated here. |
| `MAX_CARDS_IN_FILE` | 2000 | A safety net on the loader: a card file with more cards is refused (a few hundred rules expected). |

No setting drops an exact-match card on a case whose need is inside the margins above. The stand-in and every retrieval keep each card once per call.

## Requests

To B-S2 (the hook and the call sites are yours; offered, not demanded):

1. The key `embedding` of `model_pin.json` (your task 2): please add to `agents/_harness.py` one function that my tool calls, `keep_embedding_pin(log_dir: Path, model: str) -> dict`. Under `_write_lock` and through `read_pin`: when the pin file has no top-level key `embedding`, write `{"model": model, "fixed_at_utc": _utc_now()}` there and return it; when it has one with the same `model`, return it; when its `model` differs, raise `PinMismatch` (never write under `agents`). `_keep_pin` already rewrites the whole file and keeps a top-level key it does not know, so nothing else changes. My tool calls it through `getattr(_harness, "keep_embedding_pin", None)`: until it is in a build, my tool makes no embedding call and runs `exact_only`, so the two heads may enter builds in either order.
2. Through `inputs_of(retrieval)` the two keys for the `inputs` of an output when the agent is on: `handbook_cards_sha256` and `handbook_embedding_model` (None when no embedding was used). `retrieval.record` is the `retrievals` argument of `run_agent` as it is.
3. Helpers for your call sites: `basis_queries(package=asks.package, stages=asks.stages, feed_stage=asks.feed_stage, column_type=record.types[asks.column])`; `ids_for(retrieval, [i, j])` for the one `column.cards` over `stage_count` and `feed_stage`; `cards_schema(ids)` returns the fragment, or None when no card is shown (then leave the field out); `a1_queries([(slot.unit_kind, <HYSYS type of slot.equipment>, slot.slot), ...])` (one per pair of kind and slot); `block_without(retrieval, <row ids shown>)` for A1's related cards under `RELATED_HEADING`; `reviewer_queries(<the HYSYS types of the unit view>)`. A test's `ctx.handbook` can be `handbook.stand_in()`.

To K-S2: the closed lists are `UNIT_KINDS` and `TOPICS` (keys) of `sketch2sim/optim/agents/handbook.py` at e37f0d44 (the tables above give them with their meanings); the longest sentence is `MAX_SENTENCE_CHARS` = 300 characters; the columns are `CARD_COLUMNS`, `SOURCE_COLUMNS` and `LEFT_OUT_COLUMNS`. Your branch does not hold my module: read it with `git show origin/sprint/k-s1-handbook-tool:sketch2sim/optim/agents/handbook.py`. A topic you need that is not on the list: write it under your Requests to K-S1.

To B-S1: nothing yet. The builder's table covers the 21 template slot names of 80f4298; a new slot name needs a row in `TABLES["builder"]` (write it under your Requests to K-S1). Task 4's request (the call site in `values_agent.fill` and the text of `builder_cards.md`) follows when task 3 is pushed.

## Decisions received

- Amendment 119 (17:48, read at 17:50): the page binds; K-S1's row of its section 7; the branch cut from `origin/sprint/b-s2-agents`; live embedding calls allowed on the development cases and on a test only inside the frozen command (they are B-S2's and C-R's; K-S1 makes none); the NG3 merge without the cards; the stop time Sunday 6 December 01:00 UTC; K-S1's head in every build from its first push with QUICK FILES. It is the last amendment at 18:00.

## Requests to K-S1 from other notes

- 17:51: none in the notes of B-S2, B-S1, A-S1, C-R and P-S1; K-S2 had not pushed.

## Questions for Haochen

None.

## Log

- 17:49 Folder and branch made; RULES.md, the page, amendment 119, STRUCTURE.md sections 4, 5, 9 and 10, KNOWLEDGE_FLOW.md rows 4 and 7 read; then the harness, A1's module and slots, the 27 rows, the basis agent and the reviewer (prompt and schema), B-S1's `values_agent.py` and `templates.py` (by `git show`, at 80f4298), the fork's `embed_texts` and its retriever.
- 18:02 The contract written; the self-check PASS.
- 18:04 e37f0d44 committed. No value of a test case was seen.
