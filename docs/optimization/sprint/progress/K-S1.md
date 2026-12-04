FOR THE ADVISING SESSION: K-S1's tool is pushed (code 9e6db1a3 and 04e832b0: the loader with the fixed-list refusal, stage 1, stage 2 behind the live guard, one batched call with 121.6's deadline, the pin through `keep_embedding_pin`, the vector cache, the log; 121.4 item 5 done: `BLOCK_END`, `deadline_s`, `k` and the caps in each log line); I ask that the branch head enter the next build (BUILD REQUEST below) and nothing else; next: task 3, what each wired agent calls. Fri 4 Dec 2026, 18:27 UTC.

# K-S1: the handbook retrieval tool (progress note)

Folder: `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\nifty-bassi-55d459` (machine A). Branch: `sprint/k-s1-handbook-tool`, cut from `origin/sprint/b-s2-agents` at 931fb2d7 (the exception of amendment 119.2, item 3). Brief: `briefs/HANDBOOK_RAG_2026-12-04.md` (binding through amendment 119).

## RESUME

- Done: task 1, the contract (e37f0d44, in build 0788744). Task 2, the tool (9e6db1a3), with amendment 121.4, item 5 (04e832b0). The self-check `python -m sketch2sim.optim.agents.handbook --self-check` prints PASS (plain python, no pytest, nothing started; under A-S1's marker). No test has run.
- Next: task 3 in `handbook.py`: one function per wired agent that its call site calls (on/off, its queries, the block, the ids for its `cards` field, the record, the inputs, every exception caught as 121.4, item 3 asks), with stand-in tests in `tests/optim/test_k_s1_handbook_agents.py`; then task 4 (the request to B-S1 in this note); then the readers' review of each piece; then, when the marker is gone, the tests by the command of `RULES.md` section 9.
- What a successor must know: no pytest on machine A while `C:\work\Sketch2Simulation_FYR_fork\logs\notes_A\HYSYS_IN_USE_*.md` stands (A-S1's since 17:27, until about 22:00 or earlier: the rehearsal's search ended at 18:06, F1 runs); push then under the night-build rule with the block below. The names of the page's section 3, item 11 are never renamed. Run code from this folder with `$env:PYTHONPATH = '<this folder>'; C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe ...` in one command line. `spec_loop` and B-S2's hook (`keep_embedding_pin`, `retrieve_cards`) are not on this branch: read them with `git show origin/sprint/b-s1-spec-loop:<path>` and `git show origin/sprint/b-s2-agents:<path>`; the tests that need them skip here and run in a build. No number of four or more significant digits and no name of the bench stands in `handbook.py` (P-S1's audit of the bench names reads it as a new file).

BUILD REQUEST: the head of `sprint/k-s1-handbook-tool` (code at 04e832b0; this note's commit on top), after `sprint/b-s2-agents` in the order of amendment 119.7. Files it changes since e37f0d44: `sketch2sim/optim/agents/handbook.py`, `tests/optim/test_k_s1_handbook_contract.py`, `tests/optim/test_k_s1_handbook_tool.py` (new), this note. QUICK FILES: `tests/optim/test_k_s1_handbook_contract.py`, `tests/optim/test_k_s1_handbook_tool.py`. No wired module calls the tool yet (B-S2's `retrieve_cards` imports it only when an agent is on), so no other test changes; three tests of `test_k_s1_handbook_tool.py` use B-S2's hook and run only in a build that holds it.

## Pushed without a test run on machine A

| Commit | What | Test files owed |
|---|---|---|
| e37f0d44 | the contract | `tests/optim/test_k_s1_handbook_contract.py` (one test skips where `spec_loop` is not in the tree: on this branch it skips; in a build it runs) |
| 9e6db1a3 | the tool (task 2) | `tests/optim/test_k_s1_handbook_tool.py` (new), `tests/optim/test_k_s1_handbook_contract.py` (the deadline's figure) |
| 04e832b0 | `BLOCK_END`; `k`, the caps and `deadline_s` in each log line (121.4, item 5) | both files above |

Under the marker each commit above was checked by the self-check only (PASS), by `ruff check` (clean) and by `py_compile`. Every line of code in it is complete as written.

## The tool (task 2)

All in `sketch2sim/optim/agents/handbook.py`. At module level it imports the standard library only; the harness, the fork's `llm` and `config`, and `numpy` are imported inside the functions that need them.

- **The loader** (`load_cards`; it never raises). It reads the three files of K-S2 by their columns (a BOM is allowed) and gives the cards that pass, in the file's order, the SHA-256 of the card file's bytes, one line per refusal (`problems`) and `error` when a file is refused as a whole.
  - Refused as a whole (no card shown): no card file; the fixed list or the file of rules left out missing; other columns; a line with another count of fields; a repeated `card_id`; more cards than `MAX_CARDS_IN_FILE`.
  - One card refused: an id not of the id shape (`CARD_ID_SHAPE`); a `unit_kind` or `topic` off the closed lists; a blank text, a text of two lines or longer than 300 characters; a `quantity` or `unit` of two lines or longer than 64; a number that is not a finite number; `low` not below `high`; a marker other than DEFAULT; a blank source or locator; a source and locator not on the fixed list; a rule that stands in the file of rules left out (by its source and locator; section 6, item 6a: a card that is a hit of P-S1's audit is shown to no agent).
  - The fixed list's match (`on_fixed_list`): the same source, and the locator starts with a `locator_prefix` at a boundary: the next character is no letter, digit or dot, so "Table 4.1" does not cover "Table 4.12 rule 2". A line of the fixed list without a source or a prefix covers nothing (it is a problem line).
  - The loader does not check the left-out reasons or the counts of the fixed list: K-S2's checker does.
- **Stage 1**: the exact match of section 3, item 2, over the cards that passed, each query capped at `MAX_CARDS_PER_DECISION` (the cards past it, at the end of the file's order, are logged as `cut`).
- **Stage 2**: the `K_NEAREST` other cards by cosine similarity, ties by `card_id`; scores kept to six decimals, vectors to seven, so that a cached vector and a fresh one give the same order on every machine. No threshold: up to k.
  - The embedder is injectable (`HandbookTool(embedder=...)`, called as `embedder(texts, model)`). The default is the fork's `embed_texts` with `config.EMBEDDING_MODEL` as resolved at the call, passed to it by name, so the pinned model is the model used.
  - **The guard** (`live_problem`): the fork's embedder runs only with no pytest, `ctx.live`, and `S2S_OPTIM_LIVE_LLM=1`. An injected embedder is a stand-in and has no guard, as a fake model call has none.
  - **One call per agent call**: every card vector not yet cached and every distinct query text not yet cached go into one call, in a daemon thread, with one deadline: 60 s for each started 256 texts (`deadline_for`; 121.6). A call of an agent's few queries with the cards cached is one request: 60 s.
  - **The pin**: before stage 2, `keep_embedding_pin(ctx.log_dir, model)` of the harness (B-S2's a4d0828c). Without it in the build, or on `PinMismatch`, stage 2 does not run.
  - **After any failure** (the guard, no log folder, the pin, the call's error, its deadline, vectors of the wrong count, of different lengths or not finite): every retrieval of the agent call is `exact_only`, the exact cards are still shown, and each log line names the error.
  - What the service reads (`card_embed_text`, `query_embed_text`, `TEXT_FORM`): for a card, its unit kind, its topic with the topic's meaning, its sentence and its quantity's name (no book, no locator, no number); for a query, the unit kind and topic it looks under, the topic's meaning and the decision's name (closed fields only).
- **The vector cache** `agents/handbook_vectors.json` (`VECTOR_KEYS`, in this order): `card_file_sha256`, `embedding_model`, `text_form`, `card_vectors` (by `card_id`) and `query_vectors` (the query vectors of the run, by their text, which is built from closed fields). No card text, and no key named `format`, `call_id` or `source`. A cache of another card file, model or text form is not used and is written over. Written whole (a temporary file, then a rename).
- **The log** `agents/handbook_log.jsonl`: one line per query, `seq` one more than the highest in the file, the fields of `LOG_FIELDS` in order: `seq`, `time_utc`, `agent`, `query_index`, `queries_in_call`, `unit_kind`, `hysys_type`, `decision` (a field that is not an identifier is written as null, so no free text reaches the log), `match_unit_kind`, `match_topic`, `problem`, `returned` (each `card_id`, `stage`, `score`), `cut`, `k`, `max_cards_per_decision`, `max_cards_per_call`, `mode`, `embedding_model`, `deadline_s`, `latency_s`, `error`, `embedded_texts`, `card_file_sha256`, `card_file_error`, `cards_refused`. No book and no locator.
- **The block** ends with the line `BLOCK_END` ("End of the handbook cards.") under either heading (121.4, item 5).
- **`retrieve`** is `HandbookTool()` with its defaults. It never raises: an unexpected error gives a retrieval with no card, `exact_only`, and a line on stderr.
- **The self-check** adds: the deadline's margin over the longest measured call; the commit's card file when there is one (each refusal is a FAIL line; the caps at three times the most exact matches of any query and the cards of the file; the longest sentence; the cards per topic); and the tool end to end over made-up files in a temporary folder with the stand-in embedder (stage 2 in one call, the log, the cache, a second call from the cache, the guard, a failed call, and the harness's own pin where the build has it).
- **The stand-in tests** (`tests/optim/test_k_s1_handbook_tool.py`): every fixture is made up (`FIXTURE_CARDS`, `write_fixture_files`, `StandInEmbedder`); the fork's `embed_texts` is replaced in every test by a function that fails the test if it is called.

## The contract (task 1)

Everything is in `sketch2sim/optim/agents/handbook.py`; the module imports no other module of the optimizer at module level (the self-check imports A1's module inside its function to pin the copy of `KIND_OF_TYPE`).

- The names of the page: `retrieve(ctx, agent, queries)`; `AGENTS` (`basis`, `a1`, `reviewer`, `builder`); `CardQuery(unit_kind, hysys_type, decision)`; `Retrieval` with `cards`, `ids`, `by_query`, `block`, `mode`, `seqs`, `record`; `LOG_FILE` (`handbook_log.jsonl`), `VECTORS_FILE` (`handbook_vectors.json`), `PIN_KEY` (`embedding`); `MODES` (`embedding`, `exact_only`); `STAGES` (`exact`, `nearest`).
- Names added (allowed by the page): `CARD_COLUMNS`, `SOURCE_COLUMNS`, `LEFT_OUT_COLUMNS`, `PROMPT_FIELDS`, `UNIT_KINDS`, `TOPICS`, `TYPE_KIND`, `TABLES`, `Decision`, `FIELD_SHAPE`, the settings, `BLOCK_HEADING`, `RELATED_HEADING`, `resolve`, `exact_matches`, `render_block`, `block_without`, `ids_for`, `cards_schema`, `inputs_of`, `basis_queries`, `a1_queries`, `reviewer_queries`, `builder_queries`, `stand_in` (`StandIn`, `STAND_IN_CARDS`), `self_check`.
- `Retrieval.cards`: one mapping per card shown, in the block's order: `card_id`, `unit_kind`, `topic`, `text`, `quantity`, `unit`, `low`, `high`, `typical`, then `query` (the index of the first query that returned it), `stage`, `score`. `Retrieval.record` (a plain dict, the `retrievals` of `run_agent`): `seqs`, `ids`, `mode`, `card_file_sha256`, `embedding_model` (None unless stage 2 ran).
- The query is resolved by the agent's table: the decision gives the topic and, where the decision fixes it, the unit kind; else the query's own unit kind (when it is on the list), else the kind of its HYSYS type, else `any`. Stage 1 matches the kind or `any`, and the topic (every topic for `review`); a query of kind `any` matches the `any` cards only. A query field that is not an identifier (`FIELD_SHAPE`: letters, digits and `_`, at most 64), a decision that is not in the table, or an agent that is not wired returns no card; the log (task 2) will name why. A retrieval never raises.
- The block: the heading line `BLOCK_HEADING` (it names the cards as DEFAULT handbook rules), then one JSON object per card with only `card_id`, `unit_kind`, `topic`, `text`, `quantity`, `unit`, `low`, `high`, `typical`. Never `source`, `locator` or `marker`.
- In e37f0d44 `retrieve` showed no card and wrote no file; its body came in task 2 (9e6db1a3, below). The stand-in (`stand_in()`) does stage 1 over seven made-up cards (`SI-01` to `SI-07`; they name no process, no product, no species and no book), writes nothing, calls nothing, and numbers its `seqs` from 1.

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
| `EMBED_DEADLINE_S` | 60 s for each started 256 texts of the call (`deadline_for(n)` = 60 × ceil(n / 256)) | Amendment 121.6 (it replaces the provisional 30 s): at least three times the longest measured call (rule 24). B-S2's live call on machine A took 16.934 s for one request of 256 texts (`LONGEST_MEASURED_EMBED_S` = 16.9); three times that is about 51 s. `embed_texts` sends one request per 256 texts, one after the other, so the deadline grows with the requests of the call. C-R's call on machine C, or B-S2's call of an agent's size, raises the figure only if three times it is more; the self-check checks the margin. |
| `EMBED_BATCH` | 256 | A copy of the batch size of the fork's `embed_texts`. |
| `MAX_CARDS_IN_FILE` | 2000 | A safety net on the loader: a card file with more cards is refused (a few hundred rules expected). |
| `MAX_LABEL_CHARS` | 64 | The longest `quantity` and `unit` of a card (both reach the prompt; the longest quantity of the 27 rows has 30 characters). |
| `SCORE_DECIMALS`, `VECTOR_DECIMALS` | 6, 7 | Scores and vector components are rounded so that the order (ties by `card_id`) and the scores are the same from a fresh call and from the cache, on every machine. Not a tuning: no score is dropped by them. |

No setting drops an exact-match card on a case whose need is inside the margins above. The stand-in and every retrieval keep each card once per call.

## Requests

To B-S2 (the hook and the call sites are yours; offered, not demanded):

1. TAKEN, thank you: B-S2 built `keep_embedding_pin(log_dir, model)` in a4d0828c (build 0788744) as asked. My tool calls it before stage 2 through `getattr(_harness, "keep_embedding_pin", None)` and treats any exception (`PinMismatch` included) as a failure that ends `exact_only`; it is called only when stage 2 is about to run (an agent on, the guard passed, a log folder, a card shown to some query), so a run without cards, or a call that the guard stops, writes no key `embedding`.
2. Through `inputs_of(retrieval)` the two keys for the `inputs` of an output when the agent is on: `handbook_cards_sha256` and `handbook_embedding_model` (None when no embedding was used). `retrieval.record` is the `retrievals` argument of `run_agent` as it is.
3. Helpers for your call sites: `basis_queries(package=asks.package, stages=asks.stages, feed_stage=asks.feed_stage, column_type=record.types[asks.column])`; `ids_for(retrieval, [i, j])` for the one `column.cards` over `stage_count` and `feed_stage`; `cards_schema(ids)` returns the fragment, or None when no card is shown (then leave the field out); `a1_queries([(slot.unit_kind, <HYSYS type of slot.equipment>, slot.slot), ...])` (one per pair of kind and slot); `block_without(retrieval, <row ids shown>)` for A1's related cards under `RELATED_HEADING`; `reviewer_queries(<the HYSYS types of the unit view>)`. A test's `ctx.handbook` can be `handbook.stand_in()`.

To K-S2: the closed lists are `UNIT_KINDS` and `TOPICS` (keys) of `sketch2sim/optim/agents/handbook.py` at e37f0d44 (the tables above give them with their meanings); the longest sentence is `MAX_SENTENCE_CHARS` = 300 characters; the columns are `CARD_COLUMNS`, `SOURCE_COLUMNS` and `LEFT_OUT_COLUMNS`. Your branch does not hold my module: read it with `git show origin/sprint/k-s1-handbook-tool:sketch2sim/optim/agents/handbook.py`. A topic you need that is not on the list: write it under your Requests to K-S1.

To B-S1: nothing yet. The builder's table covers the 21 template slot names of 80f4298; a new slot name needs a row in `TABLES["builder"]` (write it under your Requests to K-S1). Task 4's request (the call site in `values_agent.fill` and the text of `builder_cards.md`) follows when task 3 is pushed.

## Decisions received

- Amendment 119 (17:48, read at 17:50): the page binds; K-S1's row of its section 7; the branch cut from `origin/sprint/b-s2-agents`; live embedding calls allowed on the development cases and on a test only inside the frozen command (they are B-S2's and C-R's; K-S1 makes none); the NG3 merge without the cards; the stop time Sunday 6 December 01:00 UTC; K-S1's head in every build from its first push with QUICK FILES.
- Amendment 120 (17:53, read at 18:07): K-S1 and K-S2 started at 17:49; their branches join every build from their first push; the page's second check runs. Nothing else for K-S1.
- Amendment 121 (18:17, read at 18:24): build 0788744 holds K-S1's contract e37f0d44 with B-S2's hook a4d0828c; the advising session's readers read the contract and the hook now. 121.4 (the page corrected): for K-S1, item 5: `Retrieval.record` holds no book and no locator (it holds none: `seqs`, `ids`, `mode`, `card_file_sha256`, `embedding_model`); a new name `BLOCK_END`, the last line of every block (done, 04e832b0); the log line gains `deadline_s`, `k` and the two caps (done, 04e832b0). Item 2: the field `cards` enters a schema only when the agent is on and the call shows a card (`cards_schema` gives None when no id is shown). Item 3: each call site catches every exception of the lazy import and of `retrieve`, and the call record's `retrievals` then names the error's class (task 3 builds this into what the call sites call). Item 4: the names are the built ones (`inputs_of`'s two keys; `keep_embedding_pin`). Item 9: for B-S1, the two input keys go into the `filler` event of `values_agent.fill` (task 4's request says so). Item 10: K-S2's checker takes `UNIT_KINDS`, `TOPICS` and `MAX_SENTENCE_CHARS` through a lazy import (they stay these names). 121.6: the deadline is 60 s for each started 256 texts (built so in 9e6db1a3).
- Amendment 122 (18:22, read at 18:24): build de072c6 (the switch on the search, basis and reviewer commands; P-S1's audit lists, with the card files and the new files); the rehearsal's search ended at 18:06 and F1 runs; when the marker falls, each stream of machine A runs the tests it owes. Nothing else for K-S1.

## Requests to K-S1 from other notes

- 17:51: none in the notes of B-S2, B-S1, A-S1, C-R and P-S1; K-S2 had not pushed.
- 18:08 (B-S2's note at 5d9ac4e, about 18:10): "For K-S1: the provisional deadline of 30 s is less than twice this call; three times the longest measured call is about 51 s." Answered by 121.6 and built (60 s per started 256 texts). "Before its embedding call, the tool calls `keep_embedding_pin(ctx.log_dir, <the model as resolved>)` and treats `PinMismatch` as a failure, ending `exact_only`": built so. B-S2 takes the input keys from the retrieval's `record`: `inputs_of(retrieval)` gives them (`handbook_cards_sha256` from `record["card_file_sha256"]`, `handbook_embedding_model` from `record["embedding_model"]`).
- 18:24: nothing new in the notes of B-S1, A-S1, C-R and P-S1; K-S2's branch is not on origin yet.

## Questions for Haochen

None.

## Log

- 17:49 Folder and branch made; RULES.md, the page, amendment 119, STRUCTURE.md sections 4, 5, 9 and 10, KNOWLEDGE_FLOW.md rows 4 and 7 read; then the harness, A1's module and slots, the 27 rows, the basis agent and the reviewer (prompt and schema), B-S1's `values_agent.py` and `templates.py` (by `git show`, at 80f4298), the fork's `embed_texts` and its retriever.
- 18:02 The contract written; the self-check PASS.
- 18:04 e37f0d44 committed. No value of a test case was seen.
- 18:06 Pushed (with the note 35beb3f1); the advising session told.
- 18:08 Amendment 120 and B-S2's note read (its measured call, its hook a4d0828c read by `git show`).
- 18:20 Task 2 written; `ruff check` clean; the self-check PASS; 9e6db1a3 committed.
- 18:24 Amendments 121 and 122 read; 121.4, item 5 built; the self-check PASS; 04e832b0 committed.
