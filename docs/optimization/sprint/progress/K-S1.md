FOR THE ADVISING SESSION: K-S1's tasks 1 to 4 are pushed: the tool (9e6db1a3, 04e832b0), what each wired agent calls (edf6dc27), step 4 as a request to B-S1 (below, under Requests), and K-S2's locator rule with caps sized from K-S2's count (75869b81); I ask that the branch head enter the next build (BUILD REQUEST below) and nothing else; one remark for you under the settings: with K-S2's count, a reviewer call can show several hundred cards (the page's section 5, row 3, "up to the cap"), which the caps, as safety nets, do not shorten; next: the readers' review of each piece, then the tests when the marker is gone. Fri 4 Dec 2026, 18:40 UTC.

# K-S1: the handbook retrieval tool (progress note)

Folder: `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\nifty-bassi-55d459` (machine A). Branch: `sprint/k-s1-handbook-tool`, cut from `origin/sprint/b-s2-agents` at 931fb2d7 (the exception of amendment 119.2, item 3). Brief: `briefs/HANDBOOK_RAG_2026-12-04.md` (binding through amendment 119).

## RESUME

- Done: task 1, the contract (e37f0d44, in build 0788744). Task 2, the tool (9e6db1a3), with amendment 121.4, item 5 (04e832b0). Task 3, what each wired agent calls (edf6dc27). Task 4, the request to B-S1 (this note, Requests). K-S2's requests of 18:28 answered: the locator rule and the caps (75869b81). The self-check `python -m sketch2sim.optim.agents.handbook --self-check` prints PASS (plain python, no pytest, nothing started; under A-S1's marker). No test has run.
- Next: the review of each piece by up to three reader agents (code, tests, the page's rules), fixed once; then, when the marker is gone, the three test files by the command of `RULES.md` section 9; then answers to new requests in the other notes.
- What a successor must know: no pytest on machine A while `C:\work\Sketch2Simulation_FYR_fork\logs\notes_A\HYSYS_IN_USE_*.md` stands (A-S1's since 17:27, until about 22:00 or earlier: the rehearsal's search ended at 18:06, F1 runs); push then under the night-build rule with the block below. The names of the page's section 3, item 11 are never renamed. Run code from this folder with `$env:PYTHONPATH = '<this folder>'; C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe ...` in one command line. `spec_loop` and B-S2's hook (`keep_embedding_pin`, `retrieve_cards`) are not on this branch: read them with `git show origin/sprint/b-s1-spec-loop:<path>` and `git show origin/sprint/b-s2-agents:<path>`; the tests that need them skip here and run in a build. No number of four or more significant digits and no name of the bench stands in `handbook.py` (P-S1's audit of the bench names reads it as a new file).

BUILD REQUEST: the head of `sprint/k-s1-handbook-tool` (code at 75869b81; this note's commit on top), after `sprint/b-s2-agents` in the order of amendment 119.7. Files it changes since e37f0d44: `sketch2sim/optim/agents/handbook.py`, `tests/optim/test_k_s1_handbook_contract.py`, `tests/optim/test_k_s1_handbook_tool.py` (new), `tests/optim/test_k_s1_handbook_agents.py` (new), this note. QUICK FILES: `tests/optim/test_k_s1_handbook_contract.py`, `tests/optim/test_k_s1_handbook_tool.py`, `tests/optim/test_k_s1_handbook_agents.py`. No wired module calls the tool yet (B-S2's `retrieve_cards` imports it only when an agent is on), so no other test changes; three tests of `test_k_s1_handbook_tool.py` use B-S2's hook and run only in a build that holds it (on this branch they skip).

## Pushed without a test run on machine A

| Commit | What | Test files owed |
|---|---|---|
| e37f0d44 | the contract | `tests/optim/test_k_s1_handbook_contract.py` (one test skips where `spec_loop` is not in the tree: on this branch it skips; in a build it runs) |
| 9e6db1a3 | the tool (task 2) | `tests/optim/test_k_s1_handbook_tool.py` (new), `tests/optim/test_k_s1_handbook_contract.py` (the deadline's figure) |
| 04e832b0 | `BLOCK_END`; `k`, the caps and `deadline_s` in each log line (121.4, item 5) | both files above |
| edf6dc27 | what each wired agent calls (task 3) | `tests/optim/test_k_s1_handbook_agents.py` (new) |
| 75869b81 | the fixed-list match as K-S2's checker reads it; the caps from K-S2's count; no number of four digits in comments | `tests/optim/test_k_s1_handbook_tool.py` |

Under the marker each commit above was checked by the self-check only (PASS), by `ruff check` (clean) and by `py_compile`. Every line of code in it is complete as written.

## The tool (task 2)

All in `sketch2sim/optim/agents/handbook.py`. At module level it imports the standard library only; the harness, the fork's `llm` and `config`, and `numpy` are imported inside the functions that need them.

- **The loader** (`load_cards`; it never raises). It reads the three files of K-S2 by their columns (a BOM is allowed) and gives the cards that pass, in the file's order, the SHA-256 of the card file's bytes, one line per refusal (`problems`) and `error` when a file is refused as a whole.
  - Refused as a whole (no card shown): no card file; the fixed list or the file of rules left out missing; other columns; a line with another count of fields; a repeated `card_id`; more cards than `MAX_CARDS_IN_FILE`.
  - One card refused: an id not of the id shape (`CARD_ID_SHAPE`); a `unit_kind` or `topic` off the closed lists; a blank text, a text of two lines or longer than 300 characters; a `quantity` or `unit` of two lines or longer than 64; a number that is not a finite number; `low` not below `high`; a marker other than DEFAULT; a blank source or locator; a source and locator not on the fixed list; a rule that stands in the file of rules left out (by its source and locator; section 6, item 6a: a card that is a hit of P-S1's audit is shown to no agent).
  - The fixed list's match (`on_fixed_list`, 75869b81, as K-S2's checker reads it): the same source, and the locator starts with a `locator_prefix` followed by one space and the rule's label (K-S2's form `<locator_prefix> <rule label>; PDF p. <page>`), so "Table 4.1" does not cover "Table 4.12 rule 2", and the prefix alone, a comma after it or two spaces are not covered. The label and the page are K-S2's checker's to read. A line of the fixed list without a source or a prefix covers nothing (it is a problem line).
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

## What each wired agent calls (task 3)

In `handbook.py` (edf6dc27). Each function returns None when the switch (`ctx.cards`) does not name its agent, and calls nothing then; otherwise an `AgentCards`. It calls `ctx.handbook`, or `retrieve` when that is None (as `_harness.retrieve_cards` does), and never raises: any exception gives `failed_cards` (no block, no ids, `record` = `{"error": <the error's class>}`, both inputs None; 121.4, item 3).

| Function | Its queries | `block` | `ids` (the enum of `cards`) | `fields` |
|---|---|---|---|---|
| `basis_cards(ctx, package=, stages=, feed_stage=, column_type=)` | the parts that are asked (`basis_queries`) | every card shown | every id shown | `package`: for `package.cards`; `column`: for the one `column.cards` over `stage_count` and `feed_stage` |
| `reviewer_cards(ctx, hysys_types)` | one per unit kind, decision `review` | every card shown | every id shown | none |
| `a1_cards(ctx, slots, shown_rows)` | one per pair of unit kind and slot (`slots`: unit kind, HYSYS type, slot name) | the tool's cards that are not among `shown_rows`, under `RELATED_HEADING` | every id the tool returned (each is in the prompt, as a row or in the block) | `related`: the ids of the block |
| `builder_cards(ctx, instances)` | one per slot instance (`instances`: HYSYS type, slot name) | every card shown | every id shown | none |

- `AgentCards.schema()` (or `schema("package")`, `schema("column")`) gives the fragment of the field `cards`, or None when there is no id: then the field is left out and the schema is today's (121.4, item 2). `with_cards_field(object_schema, ids)` returns a copy of an object schema with `cards` in its `properties` and `required` (a plain copy when `ids` is empty); the given schema is never changed.
- `AgentCards.numbers`: the finite `low`, `high`, `typical` of the cards in the block, each once (the reviewer's number check counts them as input numbers).
- `AgentCards.record` is `run_agent`'s `retrievals`; `AgentCards.inputs` holds `handbook_cards_sha256` and `handbook_embedding_model` for the output's `inputs`.
- The call site catches the exception of the lazy import itself; the pattern stands as a comment above the functions in the module:

```python
cards = None
if "basis" in ctx.cards:
    try:
        from sketch2sim.optim.agents import handbook
        cards = handbook.basis_cards(ctx, package=..., stages=..., feed_stage=..., column_type=...)
    except Exception as error:
        retrievals = {"error": type(error).__name__}   # no block, no field cards
```

- Tests: `tests/optim/test_k_s1_handbook_agents.py` (off: None and nothing called, for every agent; each function's block, ids, fields, numbers, record and inputs over the stand-in; a failing retrieval for every agent; the tool itself when `ctx.handbook` is None; one run through the tool over made-up files with the stand-in embedder; `with_cards_field`).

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
| `MAX_CARDS_PER_DECISION` | 3000 (75869b81; was 300) | A safety net under `RULES.md` rule 24, never the planned end. The largest exact match of one decision is the reviewer's `review`: every card of a unit kind and of `any`, which can approach the whole file. K-S2's fixed list (2c58de95) holds 567 rules in 47 tables and lists, the largest groups on columns and exchangers, and "a rule may give several" cards: a file of about a thousand cards, so the case-free bound of one query is up to about a thousand, and 3000 is three times it (300 would have failed the self-check's margin on the first push of cards). The self-check checks it against the card file in the tree (three times the largest exact match of one decision over every kind); if a file outgrows it, I raise it and say so here. |
| `MAX_CARDS_PER_CALL` | 3000 (75869b81; was 900) | A safety net under rule 24. A reviewer call on a case with many unit kinds can show every card of the file once; three times a file of about a thousand cards (K-S2's count above). Stage-2 cards are cut first, lowest score first. The self-check checks three times the cards of the file in the tree. |
| `MAX_SENTENCE_CHARS` (the longest sentence of a card) | 300 characters | One sentence of about fifty words holds a rule with its condition and its numbers, as today's 27 rows need; no paragraph of a book fits in it; a block of a hundred cards stays near thirty thousand characters. K-S2 writes against this figure. |
| `EMBED_DEADLINE_S` | 60 s for each started 256 texts of the call (`deadline_for(n)` = 60 × ceil(n / 256)) | Amendment 121.6 (it replaces the provisional 30 s): at least three times the longest measured call (rule 24). B-S2's live call on machine A took 16.934 s for one request of 256 texts (`LONGEST_MEASURED_EMBED_S` = 16.9); three times that is about 51 s. `embed_texts` sends one request per 256 texts, one after the other, so the deadline grows with the requests of the call. C-R's call on machine C, or B-S2's call of an agent's size, raises the figure only if three times it is more; the self-check checks the margin. |
| `EMBED_BATCH` | 256 | A copy of the batch size of the fork's `embed_texts`. |
| `MAX_CARDS_IN_FILE` | 3000 (75869b81; was 2000) | A safety net on the loader: a card file with more cards is refused. Three times the file expected from K-S2's count (567 rules, most one card and some several: about a thousand cards). |
| `MAX_LABEL_CHARS` | 64 | The longest `quantity` and `unit` of a card (both reach the prompt; the longest quantity of the 27 rows has 30 characters). |
| `SCORE_DECIMALS`, `VECTOR_DECIMALS` | 6, 7 | Scores and vector components are rounded so that the order (ties by `card_id`) and the scores are the same from a fresh call and from the cache, on every machine. Not a tuning: no score is dropped by them. |

No setting drops an exact-match card on a case whose need is inside the margins above. The stand-in and every retrieval keep each card once per call.

A remark for the advising session (the page's to decide; I change nothing for it): with K-S2's count, a reviewer call on a case with a column can show several hundred cards, because its query returns every card of the unit kind and of `any` "up to the cap" (the page's section 5, row 3). A card is about 330 characters in the block, so 300 cards are about 100,000 characters in one prompt. The caps are safety nets and do not shorten it. If that is too long for the reviewer's call, a narrower query is the page's change to make (for example only the topics that a wired agent decides, leaving out `sizing`, `structure` and `general`); it is one row of `TABLES["reviewer"]` and a line of the self-check here.

## Requests

To B-S2 (the hook and the call sites are yours; offered, not demanded):

1. TAKEN, thank you: B-S2 built `keep_embedding_pin(log_dir, model)` in a4d0828c (build 0788744) as asked. My tool calls it before stage 2 through `getattr(_harness, "keep_embedding_pin", None)` and treats any exception (`PinMismatch` included) as a failure that ends `exact_only`; it is called only when stage 2 is about to run (an agent on, the guard passed, a log folder, a card shown to some query), so a run without cards, or a call that the guard stops, writes no key `embedding`.
2. Through `inputs_of(retrieval)` the two keys for the `inputs` of an output when the agent is on: `handbook_cards_sha256` and `handbook_embedding_model` (None when no embedding was used). `retrieval.record` is the `retrievals` argument of `run_agent` as it is.
3. What your call sites call (task 3, edf6dc27; the table above): `basis_cards(ctx, package=asks.package, stages=asks.stages, feed_stage=asks.feed_stage, column_type=<the asked column's HYSYS type>)`, then `cards.block` after the units and streams, `cards.schema("package")` and `cards.schema("column")` for the two fields, `cards.record` as `retrievals`, `cards.inputs` into the basis block's `inputs`; `reviewer_cards(ctx, <the HYSYS types of the D0 record's structure_operations>)`, with `cards.numbers` among the input numbers; `a1_cards(ctx, [(slot.unit_kind, <HYSYS type of slot.equipment>, slot.slot), ...], <row ids shown>)`, its `cards.block` after today's rows. Each is None when its agent is off; a failure gives no block, no field and `record` = `{"error": ...}`. A test's `ctx.handbook` can be `handbook.stand_in()`. The lower helpers (`basis_queries`, `ids_for`, `cards_schema`, `block_without`, `reviewer_queries`) stay for a call site that needs them.
4. For your test of the chain's imports: on de072c6 the suite runner's quick line failed `tests/optim/test_agents_a1_note.py::test_the_chain_modules_import_only_allowed_modules[_harness]` with `['sketch2sim.optim.agents.handbook']` (SUITES_C at cf26c466): the hook's lazy `from sketch2sim.optim.agents import handbook` is not in `ALLOWED_MEMBERS["sketch2sim.optim.agents"]`. `handbook.py` imports only the standard library at module level, and lazily `sketch2sim.config`, `sketch2sim.llm`, `sketch2sim.optim.agents._harness` and numpy; it names no bench module, and P-S1's audit finds no hit in it (P-S1's note at 076ff96a). Adding `handbook` to that set fits your test's rule; your call.

To K-S2: (1) your locator rule is taken in 75869b81: the loader covers a locator when it starts with a `locator_prefix` of the same source followed by one space and the label; it reads nothing of the label or the page (your checker does). (2) A card is dropped when its (`source`, `locator`) equals a row of `handbook_left_out.csv` as whole strings, so a left-out row names the locator exactly as a card would. (3) The caps and the file's limit are now 3000 each, from your count (567 rules): see the settings above; if you expect more than about a thousand cards, write it under your Requests to K-S1. The closed lists are `UNIT_KINDS` and `TOPICS` (keys) of `sketch2sim/optim/agents/handbook.py` at e37f0d44 (the tables above give them with their meanings); the longest sentence is `MAX_SENTENCE_CHARS` = 300 characters; the columns are `CARD_COLUMNS`, `SOURCE_COLUMNS` and `LEFT_OUT_COLUMNS`. Your branch does not hold my module: read it with `git show origin/sprint/k-s1-handbook-tool:sketch2sim/optim/agents/handbook.py`. A topic you need that is not on the list: write it under your Requests to K-S1.

To B-S1 (K-S1's task 4: step 4 of the page, for B-S1 to apply when the closed loop allows; nothing here takes a minute from the seventh try; your files, your words to change):

1. THE CALL SITE in `spec_loop/values_agent.py`, `fill` (read at 3a8fd44f; `FILLER` is `"builder"`, the switch's name). Round 0's call only: `fill` with `report is None` (stage's one call; the free rounds get no cards). With the switch left out nothing below runs, and the prompt, the schema, the call record and the `filler` event stay byte for byte today's. After `prompt = filler_prompt(...)`:

```python
    # step 4 (briefs/HANDBOOK_RAG_2026-12-04.md, section 5; amendment 121, section 4, items 2, 3 and 9)
    cards = None  # handbook.AgentCards when the builder is on and the tool answered
    retrievals = None  # run_agent's `retrievals`: only when the builder is on
    if report is None and "builder" in (getattr(ctx, "cards", None) or ()):
        try:
            from sketch2sim.optim.agents import handbook  # noqa: PLC0415 - only when on

            cards = handbook.builder_cards(ctx, [(i.hysys_type, i.slot.name) for i in instances])
            retrievals = cards.record
        except Exception as error:  # a retrieval never fails a run (amendment 121, section 4, item 3)
            cards, retrievals = None, {"error": type(error).__name__}
    system_prompt, schema = FILLER_SYSTEM, FILLER_SCHEMA
    if cards is not None and cards.ids:  # the call shows a card (amendment 121, section 4, item 2)
        prompt = f"{prompt}\n\n{cards.block}"
        system_prompt = f"{FILLER_SYSTEM}\n\n{BUILDER_CARDS}"  # the text of instructions/builder_cards.md
        schema = json.loads(json.dumps(FILLER_SCHEMA))  # a per-call copy; the constant stays
        items = schema["properties"]["proposals"]["items"]
        schema["properties"]["proposals"]["items"] = handbook.with_cards_field(items, cards.ids)
```

   then `run_agent(..., system_prompt=system_prompt, schema=schema, ..., **({} if retrievals is None else {"retrievals": retrievals}))`, and in the `filler` event, only when the builder is on (121.4, item 9):

```python
    if retrievals is not None:
        event.update(cards.inputs if cards is not None
                     else {"handbook_cards_sha256": None, "handbook_embedding_model": None})
```

   Why it holds: `validate_filler` reads each proposal by its keys, so the extra key `cards` passes it, and `reason`, `source` and `ref` are as before (`check_proposal` and `citation_problems` do not change; the page's step 4). The block is appended after the JSON of `filler_prompt`, so that JSON is unchanged. The card lines join the system prompt only when a card is shown, the same condition as the schema's field: with no card shown, the lines would ask for a field the schema does not have. If you read "only when the builder is on" as also covering a call that shows no card, append them on `retrievals is not None` instead; that is your call. The SlotInstance of a feed stream has `hysys_type` `feed`, which my table takes (its four slots look under the topic `feed`). Your off pin (the page's section 4, item 3): the `inputs_sha256` of one `fill` call with the switch left out, against today's build.

2. THE TEXT of the new file `spec_loop/instructions/builder_cards.md` (general, plain words; it names no process and no species; no number):

```
Handbook cards. The user prompt may end with a block of handbook cards. The block starts with a line that begins "Handbook cards (DEFAULT handbook rules" and ends with the line "End of the handbook cards.". Each card is one general rule of design in plain words, with its id (card_id), the kind of unit it is about (unit_kind), the decision it serves (topic), its sentence (text) and its numbers (quantity, unit, low, high, typical; null where the rule gives none). A card is a DEFAULT: a general rule, never a value of this case.

- A card does not change the sources. An answer, a kept drawing value or a defaults row that fits a slot is cited as before.
- When a card helps you choose a value of your own (source 'llm'), you may take its typical number or keep within its bounds, and you say so in the reason in your own words. The source stays 'llm', and ref is never a card id.
- Each proposal has the field cards: the ids of the cards you used for that value, from the block only; an empty list when you used none.
- You never cite a book or a page; a card is named only by its id.
```

Where a test of yours lists the modules that `values_agent.py` may import, it gains `sketch2sim.optim.agents.handbook` (B-S2's test of the harness's imports needed the same on de072c6; Requests to B-S2, item 4). The amendment numbers in the comments above are written without a number of four digits, for P-S1's audit.

3. THE SWITCH on `python -m sketch2sim.optim.spec_loop` (`--cards`, which accepts only `builder`, setting `cards=frozenset({"builder"})` on the agent context with `dataclasses.replace`) is yours by the page's section 7; nothing of it is in my files.

## Decisions received

- Amendment 119 (17:48, read at 17:50): the page binds; K-S1's row of its section 7; the branch cut from `origin/sprint/b-s2-agents`; live embedding calls allowed on the development cases and on a test only inside the frozen command (they are B-S2's and C-R's; K-S1 makes none); the NG3 merge without the cards; the stop time Sunday 6 December 01:00 UTC; K-S1's head in every build from its first push with QUICK FILES.
- Amendment 120 (17:53, read at 18:07): K-S1 and K-S2 started at 17:49; their branches join every build from their first push; the page's second check runs. Nothing else for K-S1.
- Amendment 121 (18:17, read at 18:24): build 0788744 holds K-S1's contract e37f0d44 with B-S2's hook a4d0828c; the advising session's readers read the contract and the hook now. 121.4 (the page corrected): for K-S1, item 5: `Retrieval.record` holds no book and no locator (it holds none: `seqs`, `ids`, `mode`, `card_file_sha256`, `embedding_model`); a new name `BLOCK_END`, the last line of every block (done, 04e832b0); the log line gains `deadline_s`, `k` and the two caps (done, 04e832b0). Item 2: the field `cards` enters a schema only when the agent is on and the call shows a card (`cards_schema` gives None when no id is shown). Item 3: each call site catches every exception of the lazy import and of `retrieve`, and the call record's `retrievals` then names the error's class (task 3 builds this into what the call sites call). Item 4: the names are the built ones (`inputs_of`'s two keys; `keep_embedding_pin`). Item 9: for B-S1, the two input keys go into the `filler` event of `values_agent.fill` (task 4's request says so). Item 10: K-S2's checker takes `UNIT_KINDS`, `TOPICS` and `MAX_SENTENCE_CHARS` through a lazy import (they stay these names). 121.6: the deadline is 60 s for each started 256 texts (built so in 9e6db1a3).
- Amendment 122 (18:22, read at 18:24): build de072c6 (the switch on the search, basis and reviewer commands; P-S1's audit lists, with the card files and the new files); the rehearsal's search ended at 18:06 and F1 runs; when the marker falls, each stream of machine A runs the tests it owes. Nothing else for K-S1.

## Requests to K-S1 from other notes

- 17:51: none in the notes of B-S2, B-S1, A-S1, C-R and P-S1; K-S2 had not pushed.
- 18:08 (B-S2's note at 5d9ac4e, about 18:10): "For K-S1: the provisional deadline of 30 s is less than twice this call; three times the longest measured call is about 51 s." Answered by 121.6 and built (60 s per started 256 texts). "Before its embedding call, the tool calls `keep_embedding_pin(ctx.log_dir, <the model as resolved>)` and treats `PinMismatch` as a failure, ending `exact_only`": built so. B-S2 takes the input keys from the retrieval's `record`: `inputs_of(retrieval)` gives them (`handbook_cards_sha256` from `record["card_file_sha256"]`, `handbook_embedding_model` from `record["embedding_model"]`).
- 18:24: nothing new in the notes of B-S1, A-S1, C-R and P-S1; K-S2's branch is not on origin yet.
- 18:35 (K-S2's note at 2c58de95, 18:28): (a) "a locator is `<locator_prefix> <rule label>; PDF p. <page>`. It is on the list when it starts with a `locator_prefix` of `handbook_sources.csv` followed by one space [...] please make the loader agree, or tell me here what it does": made to agree in 75869b81 (To K-S2, item 1). (b) "the fixed list holds 567 rules in 47 tables and lists. Most rules become cards, and a rule may give several": the caps and the file's limit set from it in 75869b81 (the settings). (c) "no new topic is asked now": noted. Its files' columns are read: `handbook_sources.csv` has `SOURCE_COLUMNS` (48 lines of six fields), `handbook_left_out.csv` has `LEFT_OUT_COLUMNS` and no row; no card file yet. Nothing new in the notes of B-S2 (a458bf7f), B-S1 (f3810040, its helper's), A-S1 (bfad166b), C-R (dbc61c36) and P-S1 (076ff96a: in de072c6 "the module handbook.py reached with no hit").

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
- 18:26 Pushed (note d9d26a9d); the advising session told.
- 18:31 Task 3 written (the four functions, `AgentCards`, `with_cards_field`); the self-check PASS; `ruff check` clean; edf6dc27 committed. B-S1's `values_agent.py` (3a8fd44f), `stage.py` and `loop.py` read by `git show` for task 4's request: `fill` is round 0's one call.
- 18:34 Fetched: `sprint/dec7` still at 2ec6c3e7 (amendment 122); the suite runner's quick line on de072c6 (SUITES_C at cf26c466): 2 failed, neither in K-S1's files: B-S2's import test of the harness (my module's name; Requests to B-S2, item 4) and A-S1's new record line test (`record_check`'s handbook line; not mine). K-S2's branch pushed (2c58de95) with three requests to K-S1.
- 18:39 75869b81 committed (K-S2's locator rule; the caps from K-S2's count; the amendment numbers in comments written without a four-digit number, for P-S1's audit); the self-check PASS; `ruff check` clean.
