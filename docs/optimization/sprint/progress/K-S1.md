FOR THE ADVISING SESSION: amendment 123's rulings for K-S1 are pushed as 9f9847cc (each placed under "Decisions received"); the owed tests ran on machine A with no marker standing: my three files 109 passed, 21 skipped at 9f9847cc (the skips need B-S2's hook, B-S1's templates or K-S2's card file), and in a scratch tree of B-S2's head (4913bdc2) with B-S1's spec_loop 207 passed, 1 skipped, B-S2's test_agents_cards.py included; over K-S2's three files at 9499beaf (57 cards) the self-check PASSes (no card refused; bounds 34 per decision and 57 per call, caps 3000); the block "Pushed without a test run on machine A" is cleared; BUILD REQUEST below; one question for you under Requests (the topics `sizing`, `structure` and `general`, which 26 of K-S2's 57 cards use); next: my three readers' findings on 74aabaa0, fixed once in one push. Fri 4 Dec 2026, 19:08 UTC.

# K-S1: the handbook retrieval tool (progress note)

Folder: `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\nifty-bassi-55d459` (machine A). Branch: `sprint/k-s1-handbook-tool`, cut from `origin/sprint/b-s2-agents` at 931fb2d7 (the exception of amendment 119.2, item 3). Brief: `briefs/HANDBOOK_RAG_2026-12-04.md` (binding through amendment 119, as corrected at 121 and 123).

## RESUME

- Done: task 1, the contract (e37f0d44, in build 0788744). Task 2, the tool (9e6db1a3, 04e832b0; in build 94587fb). Task 3, what each wired agent calls (edf6dc27). Task 4, the request to B-S1 (this note, Requests; rewritten for the harness's failed retrieval of amendment 123). K-S2's requests of 18:28 (75869b81). Amendment 123's rulings (9f9847cc). The owed tests, at about 19:00 with no marker standing.
- Next: the findings of three reader agents on 74aabaa0 (the code; the tests; the code against the page and amendments 119 to 122), returned at about 18:58: each confirmed finding fixed once, in one push with its tests; the findings and what was done with each go into this note. Then answers to new requests in the other notes.
- What a successor must know: no pytest on machine A while `C:\work\Sketch2Simulation_FYR_fork\logs\notes_A\HYSYS_IN_USE_*.md` stands (none at 19:03); under a marker, push with a block "Pushed without a test run on machine A". The names of the page's section 3, item 11 are never renamed. Run code from this folder with `$env:PYTHONPATH = '<this folder>'; C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe ...` in one command line. `spec_loop`, B-S2's hook (`retrieve_cards`, `keep_embedding_pin`) and K-S2's card files are not on this branch: the tests that need them skip here and run in a build. To run them before a push, make a scratch tree outside the repository: `git archive origin/sprint/b-s2-agents sketch2sim tests pyproject.toml`, then `git archive origin/sprint/b-s1-spec-loop sketch2sim/optim/spec_loop` over it, then this branch's four files (and K-S2's three files by `git show`), and run `python -P -m pytest ...` from that folder with `PYTHONPATH` set to it. P-S1's audit reads `handbook.py` as a new file: a number in it is a hit when it equals a token at four or more significant digits (its pattern does not read a number right after a letter, a digit, `_` or `.`), and no name of the bench may stand in it.

BUILD REQUEST: the head of `sprint/k-s1-handbook-tool` (code at 9f9847cc; this note's commit on top), after `sprint/b-s2-agents` in the order of amendment 119.7. Files it changes since 75869b81: `sketch2sim/optim/agents/handbook.py`, `tests/optim/test_k_s1_handbook_contract.py`, `tests/optim/test_k_s1_handbook_tool.py`, `tests/optim/test_k_s1_handbook_agents.py`, this note. QUICK FILES: `tests/optim/test_k_s1_handbook_contract.py`, `tests/optim/test_k_s1_handbook_tool.py`, `tests/optim/test_k_s1_handbook_agents.py`. No wired module calls my task-3 functions yet. In a build that holds B-S2's `retrieve_cards` (a4d0828c, 15fd4b35), the tests of `test_k_s1_handbook_agents.py` that need it run (on this branch they skip); in the scratch tree of B-S2's head they pass. When B-S2 builds 123.3, item 3a (`_harness.failed_retrieval`, a record with mode `exact_only` and the key `error_class`, no check of the returned shape), nothing of mine needs to change: `error_of` reads `error_class`, and no test of mine relies on the harness checking a shape.

## Pushed without a test run on machine A

Cleared at about 19:00 UTC: no marker stood (amendment 124, 124.2, item 3). The three files ran by the command of `RULES.md` section 9 at 9f9847cc, which holds every commit of the former table (e37f0d44, 9e6db1a3, 04e832b0, edf6dc27, 75869b81): 109 passed, 21 skipped.

## The tool (task 2)

All in `sketch2sim/optim/agents/handbook.py`. At module level it imports the standard library only; the harness, the fork's `llm` and `config`, `numpy`, and in the self-check A1's module and B-S1's templates, are imported inside the functions that need them (the full list: Requests to B-S2, item 4).

- **The loader** (`load_cards`; it never raises). It reads the three files of K-S2 by their columns (a BOM is allowed) and gives the cards that pass, in the file's order, the SHA-256 of the card file's bytes, one line per refusal (`problems`) and `error` when a file is refused as a whole.
  - Refused as a whole (no card shown): no card file; the fixed list or the file of rules left out missing; other columns; a line with another count of fields; a repeated `card_id`; more cards than `MAX_CARDS_IN_FILE` (equal to `MAX_CARDS_PER_CALL` since 9f9847cc).
  - One card refused: an id not of the id shape (`CARD_ID_SHAPE`); a `unit_kind` or `topic` off the closed lists; a blank text, a text of two lines or longer than 300 characters; a `quantity` or `unit` of two lines or longer than 64; a number that is not a finite number; `low` not below `high`; a marker other than DEFAULT; a blank source or locator; a source and locator not on the fixed list; a rule that stands in the file of rules left out (by its source and locator; section 6, item 6a: a card that is a hit of P-S1's audit is shown to no agent).
  - The fixed list's match (`on_fixed_list`, 75869b81, as K-S2's checker reads it): the same source, and the locator starts with a `locator_prefix` followed by one space and the rule's label (K-S2's form `<locator_prefix> <rule label>; PDF p. <page>`), so "Table 4.1" does not cover "Table 4.12 rule 2", and the prefix alone, a comma after it or two spaces are not covered. The label and the page are K-S2's checker's to read. A line of the fixed list without a source or a prefix covers nothing (it is a problem line).
  - The loader does not check the left-out reasons or the counts of the fixed list: K-S2's checker does.
- **Stage 1**: the exact match of section 3, item 2, over the cards that passed. Every exact match is shown, uncut (ruling (a) of amendment 123).
- **Stage 2**: per query, at most `nearest_budget(<its exact count>)` = min(`K_NEAREST`, max(0, `MAX_CARDS_PER_DECISION` minus the query's exact count)) other cards by cosine similarity, ties by `card_id`; scores kept to six decimals, vectors to seven, so that a cached vector and a fresh one give the same order on every machine. No threshold: up to that budget.
  - The embedder is injectable (`HandbookTool(embedder=...)`, called as `embedder(texts, model)`). The default is the fork's `embed_texts` with `config.EMBEDDING_MODEL` as resolved at the call, passed to it by name, so the pinned model is the model used.
  - **The guard** (`live_problem`): the fork's embedder runs only with no pytest, `ctx.live`, and `S2S_OPTIM_LIVE_LLM=1`. An injected embedder is a stand-in and has no guard, as a fake model call has none.
  - **One call per agent call**: every card vector not yet cached and every distinct query text not yet cached go into one call, in a daemon thread, with one deadline: 60 s for each started 256 texts (`deadline_for`; 121.6). A call of an agent's few queries with the cards cached is one request: 60 s.
  - **The pin**: before stage 2, `keep_embedding_pin(ctx.log_dir, model)` of the harness (B-S2's a4d0828c), imported inside the function as `from sketch2sim.optim.agents._harness import keep_embedding_pin`. Without it in the build (an `ImportError`), or on `PinMismatch`, stage 2 does not run.
  - **After any failure** (the guard, no log folder, the pin, the call's error, its deadline, vectors of the wrong count, of different lengths or not finite): every retrieval of the agent call is `exact_only`, the exact cards are still shown, and each log line names the error.
  - What the service reads (`card_embed_text`, `query_embed_text`, `TEXT_FORM`): for a card, its unit kind, its topic with the topic's meaning, its sentence and its quantity's name (no book, no locator, no number); for a query, the unit kind and topic it looks under, the topic's meaning and the decision's name (closed fields only).
- **The caps** (ruling (a)): `assemble` marks a card exact when any query of the call returned it exact; past `MAX_CARDS_PER_CALL` it cuts only cards that no query returned exact, lowest score first, then by `card_id`. Where the exact cards alone pass a cap, all are shown and the query's log line writes `over_cap` true (`over_caps`).
- **The vector cache** `agents/handbook_vectors.json` (`VECTOR_KEYS`, in this order): `card_file_sha256`, `embedding_model`, `text_form`, `card_vectors` (by `card_id`) and `query_vectors` (the query vectors of the run, by their text, which is built from closed fields). No card text, and no key named `format`, `call_id` or `source`. A cache of another card file, model or text form is not used and is written over. Written whole (a temporary file, then a rename).
- **The log** `agents/handbook_log.jsonl`: one line per query, `seq` one more than the highest in the file, the fields of `LOG_FIELDS` in order: `seq`, `time_utc`, `agent`, `query_index`, `queries_in_call`, `unit_kind`, `hysys_type`, `decision` (a field that is not an identifier is written as null, so no free text reaches the log), `match_unit_kind`, `match_topic`, `problem`, `returned` (each `card_id`, `stage`, `score`), `cut`, `cards_for_query`, `cards_for_call`, `k`, `max_cards_per_decision`, `max_cards_per_call`, `over_cap`, `mode`, `embedding_model`, `deadline_s`, `latency_s`, `error`, `embedded_texts`, `card_file_sha256`, `card_file_error`, `cards_refused`.
- **The block** ends with the line `BLOCK_END` ("End of the handbook cards.") under either heading (121.4, item 5).
- **`retrieve`** is `HandbookTool()` with its defaults. It never raises: an unexpected error gives a retrieval with no card, `exact_only`, and a line on stderr.
- **The self-check** adds: the deadline's margin over the longest measured call; the caps' margin check on four made-up cards (both caps at 3 fail it, the set caps pass it); the commit's card file when there is one (each refusal is a FAIL line; `cap_bounds` printed as `bound_per_decision`, the most cards of one unit kind and of `any` over the kinds, and `bound_per_call`, the cards of the file, with a FAIL when three times a bound passes its cap, `cap_margin_problems`; the longest sentence; the cards per topic); what each wired agent calls, through the harness's `retrieve_cards` where the build has it (off; on over the stand-in; a failing callable gives the harness's failed retrieval); and the tool end to end over made-up files in a temporary folder with the stand-in embedder (stage 2 in one call, the log, the cache, a second call from the cache, the guard, a failed call, and the harness's own pin where the build has it).
- **The stand-in tests** (`tests/optim/test_k_s1_handbook_tool.py`): every fixture is made up (`FIXTURE_CARDS`, `write_fixture_files`, `StandInEmbedder`); the fork's `embed_texts` is replaced in every test by a function that fails the test if it is called.

## What each wired agent calls (task 3)

In `handbook.py` (edf6dc27; through the harness since 9f9847cc, ruling (e)). Each function returns None when the switch (`ctx.cards`, read with `getattr`, so a context without the field is off) does not name its agent, and calls nothing then; None also in a tree without the harness's `retrieve_cards` (`harness_retrieve_cards()`). Otherwise it calls `_harness.retrieve_cards(ctx, agent, queries)`, which never raises once the agent is on (a failure gives the harness's failed retrieval: no card, and a record that names the error's class), and returns an `AgentCards` shaped from what came back. It catches nothing itself: by the page's section 3, item 11 (as amended at 123), each call site wraps in its own try what follows the retrieval (these helpers, the schema, the block); on an exception the call runs with no card block and no field `cards`, and passes `failed_retrieval(error, n).record` as `retrievals`.

| Function | Its queries | `block` | `ids` (the enum of `cards`) | `fields` |
|---|---|---|---|---|
| `basis_cards(ctx, package=, stages=, feed_stage=, column_type=)` | the parts that are asked (`basis_queries`) | every card shown | every id shown | `package`: for `package.cards`; `column`: for the one `column.cards` over `stage_count` and `feed_stage` |
| `reviewer_cards(ctx, hysys_types)` | one per unit kind, decision `review` | every card shown | every id shown | none |
| `a1_cards(ctx, slots, shown_rows)` | one per pair of unit kind and slot (`slots`: unit kind, HYSYS type, slot name) | the tool's cards that are not among `shown_rows`, under `RELATED_HEADING` | every id the tool returned (each is in the prompt, as a row or in the block) | `related`: the ids of the block |
| `builder_cards(ctx, instances)` | one per slot instance (`instances`: HYSYS type, slot name) | every card shown | every id shown | none |

- `AgentCards.schema()` (or `schema("package")`, `schema("column")`) gives the fragment of the field `cards`, or None when there is no id: then the field is left out and the schema is today's (121.4, item 2). `with_cards_field(object_schema, ids)` returns a copy of an object schema with `cards` in its `properties` and `required` (a plain copy when `ids` is empty); the given schema is never changed.
- `AgentCards.numbers`: the finite `low`, `high`, `typical` of the cards in the block, each once (the reviewer's number check counts them as input numbers).
- `AgentCards.record` is `dict(retrieval.record)`, `run_agent`'s `retrievals`; `AgentCards.inputs` holds `handbook_cards_sha256` and `handbook_embedding_model` for the output's `inputs` (`inputs_of`; both None after a failure); `AgentCards.retrieval` is what `retrieve_cards` returned; `AgentCards.error` is the error's class after a failure (`error_of`: an attribute `error`, or the record's `error_class` or `error`), else None.
- The helpers `ids_for`, `block_without`, `inputs_of` and `cards_schema` read only `cards`, `by_query` and `record`, so they work on the harness's failed retrieval as on a retrieval (ruling (e)). `block_without(retrieval, shown)` returns a pair: the block ("" when no card is left) and its ids. No failure shape of my own is left in the module (`failed_cards` is gone).
- Tests: `tests/optim/test_k_s1_handbook_agents.py` (off: None and nothing called, for every agent and for a context without the field; each function's block, ids, fields, numbers, record and inputs over the stand-in; the reviewer's air cooler; a raising callable for every agent gives the harness's failure and no block; the helpers on a plain object with the three attributes; the tool itself when `ctx.handbook` is None; one run through the tool over made-up files with the stand-in embedder; `with_cards_field`). The tests that need the hook skip on this branch.

## The contract (task 1)

Everything is in `sketch2sim/optim/agents/handbook.py`; the module imports no other module of the optimizer at module level (the self-check imports A1's module inside its function to pin the copy of `KIND_OF_TYPE`).

- The names of the page: `retrieve(ctx, agent, queries)`; `AGENTS` (`basis`, `a1`, `reviewer`, `builder`); `CardQuery(unit_kind, hysys_type, decision)`; `Retrieval` with `cards`, `ids`, `by_query`, `block`, `mode`, `seqs`, `record`; `LOG_FILE` (`handbook_log.jsonl`), `VECTORS_FILE` (`handbook_vectors.json`), `PIN_KEY` (`embedding`); `MODES` (`embedding`, `exact_only`); `STAGES` (`exact`, `nearest`).
- Names added (allowed by the page): `CARD_COLUMNS`, `SOURCE_COLUMNS`, `LEFT_OUT_COLUMNS`, `PROMPT_FIELDS`, `UNIT_KINDS`, `TOPICS`, `TYPE_KIND`, `TABLES`, `Decision`, `FIELD_SHAPE`, the settings, `BLOCK_HEADING`, `RELATED_HEADING`, `resolve`, `exact_matches`, `render_block`, `block_without`, `ids_for`, `cards_schema`, `inputs_of`, `basis_queries`, `a1_queries`, `reviewer_queries`, `builder_queries`, `stand_in` (`StandIn`, `STAND_IN_CARDS`), `self_check`. Later: `BLOCK_END` and the tool's names (task 2); `AgentCards` and the four functions of task 3, `with_cards_field`, `agent_on`, `card_numbers`; at 9f9847cc `EXTRA_TYPE_KIND`, `nearest_budget`, `over_caps`, `cap_bounds`, `cap_margin_problems`, `harness_retrieve_cards`, `error_of` (and `failed_cards` removed: it was never a name of the page).
- `Retrieval.cards`: one mapping per card shown, in the block's order: `card_id`, `unit_kind`, `topic`, `text`, `quantity`, `unit`, `low`, `high`, `typical`, then `query` (the index of the first query that returned it), `stage`, `score`. `Retrieval.record` (a plain dict, the `retrievals` of `run_agent`): `seqs`, `ids`, `mode`, `card_file_sha256`, `embedding_model` (None unless stage 2 ran).
- The query is resolved by the agent's table: the decision gives the topic and, where the decision fixes it, the unit kind; else the query's own unit kind (when it is on the list), else the kind of its HYSYS type, else `any`. Stage 1 matches the kind or `any`, and the topic (every topic for `review`); a query of kind `any` matches the `any` cards only. A query field that is not an identifier (`FIELD_SHAPE`: letters, digits and `_`, at most 64), a decision that is not in the table, or an agent that is not wired returns no card; the log names why. A retrieval never raises.
- The block: the heading line `BLOCK_HEADING` (it names the cards as DEFAULT handbook rules), then one JSON object per card with only `card_id`, `unit_kind`, `topic`, `text`, `quantity`, `unit`, `low`, `high`, `typical`, then `BLOCK_END`. Never `source`, `locator` or `marker`.
- In e37f0d44 `retrieve` showed no card and wrote no file; its body came in task 2 (9e6db1a3). The stand-in (`stand_in()`) does stage 1 over seven made-up cards (`SI-01` to `SI-07`; they name no process, no product, no species and no book), writes nothing, calls nothing, and numbers its `seqs` from 1.

### The closed list of `unit_kind` (13)

The values of A1's `KIND_OF_TYPE` in its order: `heater`, `cooler`, `pump`, `compressor`, `valve`, `vessel`, `mixer`, `tee`, `pfr`, `column`, `recycle`; then `air_cooler`; then `any`. `TYPE_KIND` is a copy of `KIND_OF_TYPE` (a test and the self-check pin the copy, so this module does not import A1's module and its imports). Since 9f9847cc (ruling (c)) a second mapping, `EXTRA_TYPE_KIND`, gives the fork's air cooler, the HYSYS type `aircoolerop`, the kind `air_cooler` (its type has no slot of A1, so it is not in A1's table); `unit_kind_of_type` reads `TYPE_KIND`, then `EXTRA_TYPE_KIND`.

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

The first five are the `slot` values of the 27 rows (which stay the topics of the first 27 cards). `property_package` and `feed_stage` are the basis decisions beside `stage_count`. The next ten are what A1's slots and the builder's template slots need. The last three take the rules of a listed table that serve no decision of a wired agent, so that every rule of a table can be carded whole (section 2, item 3); the reviewer sees them (its `review` takes every topic of a unit kind), and stage 2 can reach them. They are not in the enumeration of the page's section 3, item 4: the question to the advising session under Requests.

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

The builder's table covers the 21 slot names of `TEMPLATES` in `spec_loop/templates.py` at `origin/sprint/b-s1-spec-loop` 80f4298 (checked by reading that file; the self-check checks it again in any tree where `spec_loop` is importable, and did at 19:00 in the scratch tree of B-S1's head). `bottom_pressure` and `condenser_temperature` look under `top_pressure`, because the column's pressures and the temperature of a partial condenser follow one rule (the coolant's condensing temperature; row TW-01 is under `top_pressure`). A1's `spec_goal` (an unknown kind of specification, skeleton path only) has no row on purpose: it returns no card.

### The settings (section 3, item 10), with their reasons

| Setting | Value | Reason |
|---|---|---|
| `K_NEAREST` (the page's `k`) | 3 | Stage 2 gives related rules for context beside the exact matches; three per query keeps each block short while still reaching a rule filed under another topic or kind. It is the designed size of stage 2, not a safety net. The paper reports the share of each stage. |
| `MAX_CARDS_PER_DECISION` | 3000 (75869b81; was 300) | A safety net under `RULES.md` rule 24, never the planned end. Since 9f9847cc (ruling (a)) it bounds the stage-2 cards of one query only (`nearest_budget`); an exact card is never cut, and where a query's exact cards alone pass it, all are shown and its log line writes `over_cap`. Its bound is the largest exact match of one decision, the reviewer's `review` (every card of a unit kind and of `any`). K-S2's fixed list (2c58de95) holds 567 rules, and "a rule may give several" cards: a file of about a thousand cards (K-S2's own estimate at 66fc9400: some 850). Checked on the card file of the commit (ruling (b)): three times `bound_per_decision` may not pass the cap. K-S2's file at 9499beaf: 34, three times 102. If a file outgrows it, I raise it and state the figures here. |
| `MAX_CARDS_PER_CALL` | 3000 (75869b81; was 900) | A safety net under rule 24. Since 9f9847cc it bounds the stage-2 cards of one call only; past it, stage-2 cards are cut, lowest score first, then by `card_id`, and an exact card is never cut. Its bound is every card of the file in one reviewer call. Checked on the card file of the commit: three times `bound_per_call` (the file's cards) may not pass it. K-S2's file at 9499beaf: 57, three times 171. |
| `MAX_SENTENCE_CHARS` (the longest sentence of a card) | 300 characters | One sentence of about fifty words holds a rule with its condition and its numbers, as today's 27 rows need; no paragraph of a book fits in it; a block of a hundred cards stays near thirty thousand characters. K-S2 writes against this figure (its longest at 9499beaf: 262 characters). |
| `EMBED_DEADLINE_S` | 60 s for each started 256 texts of the call (`deadline_for(n)` = 60 × ceil(n / 256)) | Amendment 121.6 (it replaces the provisional 30 s): at least three times the longest measured call (rule 24). The source: B-S2's live call on machine A took 16.934 s for one request of 256 texts (its record `C:\work\Sketch2Simulation_FYR_fork\logs\notes_A\b-s2_embed_1\embed_call.json`; `LONGEST_MEASURED_EMBED_S` = 16.9); three times that is about 51 s. Both docstrings name the rule and the record since 9f9847cc (the advising session's message on amendment 121, point 1). C-R's call on machine C took 6.601 s for 256 texts (its note at 34e6252b; its record `logs\notes_C\c-r_embed_1\embed_call.json`): three times it is about 20 s, so the figure does not rise. `embed_texts` sends one request per 256 texts, one after the other, so the deadline grows with the requests of the call; the self-check checks the margin. |
| `EMBED_BATCH` | 256 | A copy of the batch size of the fork's `embed_texts`. |
| `MAX_CARDS_IN_FILE` | 3000, equal to `MAX_CARDS_PER_CALL` (9f9847cc, ruling (b)) | A safety net on the loader: a card file with more cards is refused. Equal to the call's cap, so that a reviewer call over the whole file never passes it. |
| `MAX_LABEL_CHARS` | 64 | The longest `quantity` and `unit` of a card (both reach the prompt; the longest quantity of the 27 rows has 30 characters). |
| `SCORE_DECIMALS`, `VECTOR_DECIMALS` | 6, 7 | Scores and vector components are rounded so that the order (ties by `card_id`) and the scores are the same from a fresh call and from the cache, on every machine. Not a tuning: no score is dropped by them. |

No cap drops an exact-match card (ruling (a)). The stand-in and every retrieval keep each card once per call.

A remark for the advising session (the page's to decide; I change nothing for it): with K-S2's count, a reviewer call on a case with a column can show several hundred cards, because its query returns every card of the unit kind and of `any` (the page's section 5, row 3). A card is about 330 characters in the block, so 300 cards are about 100,000 characters in one prompt. The caps are safety nets and, since ruling (a), never shorten the exact cards. If that is too long for the reviewer's call, a narrower query is the page's change to make (for example only the topics that a wired agent decides, leaving out `sizing`, `structure` and `general`); it is one row of `TABLES["reviewer"]` and a line of the self-check here.

## Requests

To the advising session (one question; nothing changes until you answer): the topics `sizing`, `structure` and `general` (in `TOPICS` since e37f0d44, with their meanings in the table above) are not in the enumeration of the page's section 3, item 4, and serve no decision of a wired agent; they let every rule of a listed table be carded whole (section 2, item 3), and only the reviewer's `review` and stage 2 reach them. K-S2's cards use them: 18, 4 and 4 of its 57 cards at 9499beaf. My reader on the page's rules marks them as needing your word. They stay until you rule; if they go, those 26 cards need other topics (K-S2's work), and the reviewer's block shortens (the remark above).

To B-S2 (the hook and the call sites are yours; offered, not demanded):

1. TAKEN, thank you: B-S2 built `keep_embedding_pin(log_dir, model)` in a4d0828c (build 0788744) as asked. My tool imports it inside its function (`from sketch2sim.optim.agents._harness import keep_embedding_pin`) and treats an `ImportError` or any exception (`PinMismatch` included) as a failure that ends `exact_only`; it is called only when stage 2 is about to run (an agent on, the guard passed, a log folder, a card shown to some query), so a run without cards, or a call that the guard stops, writes no key `embedding`.
2. Through `inputs_of(retrieval)` the two keys for the `inputs` of an output when the agent is on: `handbook_cards_sha256` and `handbook_embedding_model` (None when no embedding was used, and both None on your failed retrieval). `retrieval.record` is the `retrievals` argument of `run_agent` as it is.
3. What your call sites call, by the page's new words (amendment 123; the paragraph under its section 5's table). Step 2: `handbook.a1_queries(...)` takes any iterable of (unit kind, HYSYS type, slot name), a generator included, and gives one query per pair of unit kind and slot (the first HYSYS type of a pair is kept); `handbook.block_without(retrieval, row_ids)` returns a pair, the block ("" when no card is left) and its ids, so the related block is its first item; the enum of a variable's cards is `retrieval.ids`. Step 3: `handbook.reviewer_queries(types)` (one query per unit kind, decision `review`; a type of no known kind is its own query, which matches the `any` cards; `aircoolerop` gives `air_cooler`); `handbook.PROMPT_FIELDS` is `card_id`, `unit_kind`, `topic`, `text`, `quantity`, `unit`, `low`, `high`, `typical`; `handbook.card_numbers(cards)` gives the finite `low`, `high` and `typical` of cards, each once, if you want it. The task-3 functions call your `retrieve_cards` themselves and catch nothing (ruling (e)); they stay for a call site that wants them.
4. Every `sketch2sim` module that `handbook.py` imports, at the top or inside a function (123.2, item 4). At module level: none (the standard library only). Inside functions, each in this form:
   - `from sketch2sim import config` (`HandbookTool._model`: the embedding model as resolved at the call);
   - `from sketch2sim import llm` (`HandbookTool._stage_two`: the fork's `embed_texts`, only past the live guard);
   - `from sketch2sim.optim.agents._harness import redact` (`_short`: an error's text in a log line);
   - `from sketch2sim.optim.agents._harness import keep_embedding_pin` (`_keep_pin`);
   - `from sketch2sim.optim.agents._harness import retrieve_cards` (`harness_retrieve_cards`);
   - `from sketch2sim.optim.agents._harness import PIN_FILE, keep_embedding_pin` (the self-check only);
   - `from sketch2sim.optim.agents import a1_variables` (the self-check only: it pins `TYPE_KIND` to `KIND_OF_TYPE`);
   - `from sketch2sim.optim.spec_loop import templates` (the self-check only: the builder's 21 slot names).
   Besides these, `numpy` (`nearest_cards`) and the standard library (`tempfile` and `types` in the self-check). In your lists as I read them at 40cc17c1: `config` and `llm` are members of `sketch2sim`, `sketch2sim.optim.agents._harness` is a module, `a1_variables` is a member of `sketch2sim.optim.agents`, and `templates` is a member of `sketch2sim.optim.spec_loop`.

To K-S2: (1) your locator rule is taken in 75869b81: the loader covers a locator when it starts with a `locator_prefix` of the same source followed by one space and the label; it reads nothing of the label or the page (your checker does). (2) A card is dropped when its (`source`, `locator`) equals a row of `handbook_left_out.csv` as whole strings, so a left-out row names the locator exactly as a card would. (3) The caps and the file's limit are 3000 each, from your count (567 rules): see the settings above; if you expect more than about a thousand cards, write it under your Requests to K-S1. (4) Since 9f9847cc the caps' margin is checked on your card file (ruling (b) of amendment 123): at 9499beaf (57 cards) every card loads, and the bounds are 34 per decision and 57 per call, far inside the caps. The closed lists are `UNIT_KINDS` and `TOPICS` (keys) of `sketch2sim/optim/agents/handbook.py` (the tables above give them with their meanings); the longest sentence is `MAX_SENTENCE_CHARS` = 300 characters; the columns are `CARD_COLUMNS`, `SOURCE_COLUMNS` and `LEFT_OUT_COLUMNS`. Your branch does not hold my module: read it with `git show origin/sprint/k-s1-handbook-tool:sketch2sim/optim/agents/handbook.py`. A topic you need that is not on the list: write it under your Requests to K-S1.

To B-S1 (K-S1's task 4: step 4 of the page, for B-S1 to apply when the closed loop allows; nothing here takes a minute from the seventh try; your files, your words to change; rewritten at 9f9847cc for the page as amended at 123: the failed retrieval's shape lives in the harness):

1. THE CALL SITE in `spec_loop/values_agent.py`, `fill` (read at 3a8fd44f; `FILLER` is `"builder"`, the switch's name). Round 0's call only: `fill` with `report is None` (stage's one call; the free rounds get no cards). The switch is tested before any import of the harness or of the tool, as the page's section 3, item 11 says. With the switch left out nothing below runs, and the prompt, the schema, the call record and the `filler` event stay byte for byte today's. After `prompt = filler_prompt(...)`:

```python
    # step 4 (the handbook page, section 5, row 4, and section 3, item 11)
    system_prompt, schema = FILLER_SYSTEM, FILLER_SCHEMA
    retrievals = None  # run_agent's `retrievals`: only when the builder is on
    card_inputs = None  # the filler event's two keys: only when the builder is on
    if report is None and "builder" in (getattr(ctx, "cards", None) or ()):
        from sketch2sim.optim.agents import _harness  # noqa: PLC0415 - only when on

        queries = [(None, i.hysys_type, i.slot.name) for i in instances]
        retrieval = _harness.retrieve_cards(ctx, "builder", queries)  # never raises once on
        try:
            retrievals = dict(retrieval.record)
            card_inputs = _harness.card_inputs(retrieval)
            if retrieval.ids:  # the call shows a card
                lines = (Path(__file__).parent / "instructions" / "builder_cards.md").read_text(encoding="utf-8").strip()
                card_schema = json.loads(json.dumps(FILLER_SCHEMA))  # a per-call copy; the constant stays
                items = card_schema["properties"]["proposals"]["items"]
                items["properties"]["cards"] = _harness.cards_field(retrieval.ids)
                items["required"] = [*items["required"], "cards"]
                prompt, system_prompt, schema = f"{prompt}\n\n{retrieval.block}", f"{FILLER_SYSTEM}\n\n{lines}", card_schema
        except Exception as error:  # a retrieval never fails a run (the page, section 3, item 11)
            retrievals = _harness.failed_retrieval(error, len(queries)).record
            card_inputs = dict.fromkeys(_harness.CARD_INPUT_KEYS)
```

   then `run_agent(..., system_prompt=system_prompt, schema=schema, ..., **({} if retrievals is None else {"retrievals": retrievals}))` (and the same `retrievals` to `record_agent_error`, only when the builder is on), and in the `filler` event, only when the builder is on (121.4, item 9): `if card_inputs is not None: event.update(card_inputs)`.

   Why it holds: the three names that change the call (`prompt`, `system_prompt`, `schema`) are set together on the last line of the try, so an exception before it leaves today's call. `validate_filler` reads each proposal by its keys, so the extra key `cards` passes it, and `reason`, `source` and `ref` are as before (`check_proposal` and `citation_problems` do not change; the page's step 4). The block is appended after the JSON of `filler_prompt`, so that JSON is unchanged. The card lines are read inside the try and join the system prompt only when a card is shown, the same condition as the schema's field: with no card shown, the lines would ask for a field the schema does not have. If you read "only when the builder is on" as also covering a call that shows no card, append them on `retrievals is not None` instead; that is your call. The SlotInstance of a feed stream has `hysys_type` `feed`, which my table takes (its four slots look under the topic `feed`). `_harness.failed_retrieval` is B-S2's to build (123.3, item 3a); `card_inputs`, `cards_field` and `CARD_INPUT_KEYS` are in B-S2's harness at 40cc17c1. The module needs no import of `agents.handbook`: the harness imports it. Your off pin (the page's section 4, item 3): the `inputs_sha256` of one `fill` call with the switch left out, against the last build before your card code, which your note names.

2. THE TEXT of the new file `spec_loop/instructions/builder_cards.md` (general, plain words; it names no process and no species; no number; it quotes neither line that bounds the block, since C-R's prompt audit finds a block by those lines):

```
Handbook cards. The user prompt may end with a block of handbook cards, between a heading line and a closing line. Each card is one general rule of design in plain words, with its id (card_id), the kind of unit it is about (unit_kind), the decision it serves (topic), its sentence (text) and its numbers (quantity, unit, low, high, typical; null where the rule gives none). A card is a general rule from a design handbook, never a value of this case and never a row of the defaults.

- A card does not change the sources. An answer, a kept drawing value or a defaults row that fits a slot is cited as before.
- When a card helps you choose a value of your own (source 'llm'), you may take its typical number or keep within its bounds, and you say so in the reason in your own words. The source stays 'llm', and ref is never a card id.
- Each proposal has the field cards: the ids of the cards you used for that value, from the block only; an empty list when you used none.
- You never cite a book or a page; a card is named only by its id.
```

Where a test of yours lists the modules that `values_agent.py` may import, it gains `sketch2sim.optim.agents._harness` (inside `fill`, only when the builder is on). The comment's section numbers above hold no number of four digits, for P-S1's audit.

3. THE SWITCH on `python -m sketch2sim.optim.spec_loop` (`--cards`, which accepts only `builder`, setting `cards=frozenset({"builder"})` on the agent context with `dataclasses.replace`) is yours by the page's section 7; nothing of it is in my files.

## Decisions received

- Amendment 119 (17:48, read at 17:50): the page binds; K-S1's row of its section 7; the branch cut from `origin/sprint/b-s2-agents`; live embedding calls allowed on the development cases and on a test only inside the frozen command (they are B-S2's and C-R's; K-S1 makes none); the NG3 merge without the cards; the stop time Sunday 6 December 01:00 UTC; K-S1's head in every build from its first push with QUICK FILES.
- Amendment 120 (17:53, read at 18:07): K-S1 and K-S2 started at 17:49; their branches join every build from their first push; the page's second check runs. Nothing else for K-S1.
- Amendment 121 (18:17, read at 18:24): build 0788744 holds K-S1's contract e37f0d44 with B-S2's hook a4d0828c; the advising session's readers read the contract and the hook now. 121.4 (the page corrected): for K-S1, item 5: `Retrieval.record` holds no book and no locator (it holds none: `seqs`, `ids`, `mode`, `card_file_sha256`, `embedding_model`); a new name `BLOCK_END`, the last line of every block (done, 04e832b0); the log line gains `deadline_s`, `k` and the two caps (done, 04e832b0). Item 2: the field `cards` enters a schema only when the agent is on and the call shows a card (`cards_schema` gives None when no id is shown). Item 3: each call site catches every exception of the lazy import and of `retrieve` (amended at 123: the harness's `retrieve_cards` catches them, and the call site wraps what follows). Item 4: the names are the built ones (`inputs_of`'s two keys; `keep_embedding_pin`). Item 9: for B-S1, the two input keys go into the `filler` event of `values_agent.fill` (task 4's request says so). Item 10: K-S2's checker takes `UNIT_KINDS`, `TOPICS` and `MAX_SENTENCE_CHARS` through a lazy import (they stay these names). 121.6: the deadline is 60 s for each started 256 texts (built so in 9e6db1a3).
- The advising session's message on amendment 121, point 1 (about 18:30): `EMBED_DEADLINE_S` keeps its name for the 60, and its docstring and this note say the rule and its source (`logs\notes_A\b-s2_embed_1\embed_call.json`). The name stood since 9e6db1a3 and the figure since 121.6 (9e6db1a3); the source is named in both docstrings since 9f9847cc and in the settings above.
- Amendment 122 (18:22, read at 18:24): build de072c6 (the switch on the search, basis and reviewer commands; P-S1's audit lists, with the card files and the new files); the rehearsal's search ended at 18:06 and F1 runs; when the marker falls, each stream of machine A runs the tests it owes. Nothing else for K-S1.
- The advising session's six rulings (message of about 18:36, read at about 18:40; they stand in amendment 123, 123.3, item 2 and 123.2, item 4), each applied to the code as it stood, in 9f9847cc:
  - (a) An exact-match card is never cut: `assemble` marks a card exact when any query returned it exact and cuts only the others, lowest score first, then by id; `exact_returned` lost its slice; the caps bound the stage-2 cards only (`nearest_budget`); `over_cap` in the log line; tests in both test files. Not in any earlier push: before it, stage 1 cut a query's exact cards past `MAX_CARDS_PER_DECISION`.
  - (b) The caps' margin on the card file of the commit: `MAX_CARDS_IN_FILE` = `MAX_CARDS_PER_CALL`; `cap_bounds` and `cap_margin_problems`; the self-check prints `bound_per_decision` and `bound_per_call` and FAILs when three times a bound passes its cap; a test on the card file (it skips only where `CARDS_CSV` is absent) and one on four made-up cards with both caps at 3. Partly earlier: the self-check of 9e6db1a3 already checked the caps at three times the largest exact match and the file's cards; 9f9847cc names the bounds, adds the test, and ties the file's limit to the call's cap. The docstrings say only what the self-check and the test do. The caps stay at 3000 (bounds 34 and 57 at K-S2's 9499beaf).
  - (c) The air cooler: `EXTRA_TYPE_KIND` (`aircoolerop` to `air_cooler`), read by `unit_kind_of_type` after `TYPE_KIND`; tests in the contract and agents files; the closed list's paragraph above names it. Earlier: the kind `air_cooler` stood on the closed list since e37f0d44; its type's mapping is new.
  - (d) The docstring of `reviewer_queries` (and of `reviewer_cards`) names the `structure_operations` of the D0 record that `acceptance.json` hashes.
  - (e) The failed retrieval's shape lives in the harness: no `failed_record` or `failed_cards` in `handbook.py`; the task-3 functions call `retrieve_cards`; `ids_for`, `cards_schema`, `inputs_of` and `block_without` work on any object with `by_query`, `cards` and `record` (`inputs_of` reads the record by attribute since 9f9847cc; the others did already); `cards_on`'s tolerance of a context without the field is B-S2's, and my `agent_on` reads the field the same way.
  - (f) Every `sketch2sim` module that `handbook.py` imports: listed under Requests to B-S2, item 4.
- Amendment 123 (18:47, read at about 18:57): 123.2: build 94587fb holds my 9e6db1a and 04e832b, with QUICK FILES `test_k_s1_handbook_tool.py` and `test_k_s1_handbook_contract.py`; one known failing test of B-S2's until its change; item 4 for K-S1: the import list (done, above). 123.3: the rulings (above); the page carries them (its section 3, item 11, and a new paragraph under the table of its section 5: read; my helpers fit its words, Requests to B-S2, item 3); item 5: the helpers stay module functions, no method on a retrieval (none added). 123.5: K-S2's fixed list is under check; nothing for K-S1.
- Amendment 124 (18:53, read at about 18:57): 124.2, item 3: no marker stands on machine A, so the owed tests run now (done at about 19:00; the block is cleared). 124.4: my tasks 3 and 4 are among the pushes since 94587fb; the next build follows the scan of the card file and P-S1's audit of it.

## Requests to K-S1 from other notes

- 17:51: none in the notes of B-S2, B-S1, A-S1, C-R and P-S1; K-S2 had not pushed.
- 18:08 (B-S2's note at 5d9ac4e, about 18:10): "For K-S1: the provisional deadline of 30 s is less than twice this call; three times the longest measured call is about 51 s." Answered by 121.6 and built (60 s per started 256 texts). "Before its embedding call, the tool calls `keep_embedding_pin(ctx.log_dir, <the model as resolved>)` and treats `PinMismatch` as a failure, ending `exact_only`": built so. B-S2 takes the input keys from the retrieval's `record`: `inputs_of(retrieval)` gives them (`handbook_cards_sha256` from `record["card_file_sha256"]`, `handbook_embedding_model` from `record["embedding_model"]`).
- 18:24: nothing new in the notes of B-S1, A-S1, C-R and P-S1; K-S2's branch is not on origin yet.
- 18:35 (K-S2's note at 2c58de95, 18:28): (a) "a locator is `<locator_prefix> <rule label>; PDF p. <page>`. It is on the list when it starts with a `locator_prefix` of `handbook_sources.csv` followed by one space [...] please make the loader agree, or tell me here what it does": made to agree in 75869b81 (To K-S2, item 1). (b) "the fixed list holds 567 rules in 47 tables and lists. Most rules become cards, and a rule may give several": the caps and the file's limit set from it in 75869b81 (the settings). (c) "no new topic is asked now": noted. Its files' columns are read: `handbook_sources.csv` has `SOURCE_COLUMNS` (48 lines of six fields), `handbook_left_out.csv` has `LEFT_OUT_COLUMNS` and no row; no card file yet. Nothing new in the notes of B-S2 (a458bf7f), B-S1 (f3810040, its helper's), A-S1 (bfad166b), C-R (dbc61c36) and P-S1 (076ff96a: in de072c6 "the module handbook.py reached with no hit").
- 19:03: K-S2 (cf0fca0e): its 57 cards at 9499beaf; it takes my answers of 74aabaa0 ("Taken"; it expects some 850 cards, inside the caps); nothing new for K-S1. C-R (34e6252b): its live embedding call on machine C, 6.601 s for 256 texts; "three times this call is about 20 s, less than the 60 s [...], so the figure does not rise": noted in the settings. B-S2 (4913bdc2), B-S1 (e50ae8b9) and P-S1 (911bc90a): nothing for K-S1.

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
- 18:40 Pushed with this note (74aabaa0). Three reader agents started on 74aabaa0, read only: the code; the three test files; the code against the page and amendments 119 to 122.
- 18:41 The advising session's six rulings read (message of about 18:36); applied to the code as it stood, from about 18:45 to 18:57 (`handbook.py`, then the three test files); the self-check PASS on this branch and in a scratch tree of B-S2's harness and B-S1's templates (`python -P`).
- 18:57 Fetched: amendments 123 and 124 read (the page's new words of 123.3, item 4; no marker on machine A). The three readers returned (their findings: the next push). The test of a wrongly shaped return dropped (123.3, item 3a: the harness checks no shape).
- 19:00 No marker: the three files by the command of `RULES.md` section 9: 109 passed, 21 skipped. Scratch tree (B-S2's head 4913bdc2, B-S1's `spec_loop` at 825c8a3f, my four files): my three files and B-S2's `test_agents_cards.py`, 207 passed, 1 skipped; with K-S2's three files at 9499beaf: the self-check PASS (57 cards, none refused; bounds 34 and 57), the contract file 36 passed. `ruff check` clean.
- 19:02 9f9847cc committed and pushed (the rulings).
- 19:08 This note: the rulings' places, the cleared block, the B-S1 request in the harness's form, the import list for B-S2, the question on three topics.
