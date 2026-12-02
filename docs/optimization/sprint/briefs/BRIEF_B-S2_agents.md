# Brief B-S2: agents A1, A2, A3 and their shared harness (machine B, stand-in only)

Repository path: `docs/optimization/sprint/briefs/BRIEF_B-S2_agents.md`. Written 1 December 2026 for the sprint to Monday 7 December. Read with `docs/optimization/sprint/PLAN.md` and `briefs/AMENDMENTS.md`, and with `docs/optimization/sprint/FREEZE.md`. Follow it literally. Where it is silent, stop and ask (section 10).

FORK = `C:\work\Sketch2Simulation_FYR_fork`. Python = `FORK\.venv\Scripts\python.exe`. Your branch = `sprint/b-s2-agents`, cut from `sprint/dec7`.

---

## 1. Goal

Build one shared harness that calls the fork's `llm.py` unchanged with a JSON schema, checks the answer in code, feeds the errors back, tries three times, then takes a labelled fallback, and logs every call into the run folder. On it, build three thin agents: A1 proposes search variables and bounds, A2 chooses the optimizer's two strategy fields after Morris, A3 writes the trade-off text and picks one verified front point. The model makes only closed, checkable choices; all arithmetic stays in code; every agent works on the stand-in with a fake model and costs nothing until Haochen allows live calls.

Done means all of these are true:

- [ ] `sketch2sim/optim/agents/_harness.py` exists; `run_agent(...)` (section 7) passes its tests: 3 tries, errors fed back, fallback labelled, log lines written, live call refused under pytest.
- [ ] `a1_variables.py`, `handbook_heuristics.csv`, `a2_strategy.py`, `a3_tradeoff.py` exist with their tests green.
- [ ] Each agent has three tested paths: accepted on try 1; accepted on try 2 or 3 after fed-back errors; fallback after 3 rejections (and after an `LLMError`).
- [ ] A2's output is accepted by the engine: a stand-in test runs `engine.loop.run_search` with A2's chooser in place of `default_e4` and the search passes `choose_kept` (section 4, step 4).
- [ ] No test, fixture or prompt holds a cs4 oracle number or anything of a test case (section 2, rules).
- [ ] `FORK\.venv\Scripts\python.exe -m pytest tests/optim/test_agents_*.py -q` is green at every push; the whole `tests/optim` is green at the end of each day.
- [ ] `docs/optimization/sprint/progress/B-S2.md` is current, committed and pushed.
- [ ] The few live checks (section 5) are listed for Haochen; none was run without his word in chat.

## 2. Owned files, and files not to touch

New files (this stream alone writes them):

- `sketch2sim/optim/agents/__init__.py` (empty or exports only)
- `sketch2sim/optim/agents/_harness.py`
- `sketch2sim/optim/agents/a1_slots.py` (rule table: candidate slots per unit kind)
- `sketch2sim/optim/agents/a1_variables.py`
- `sketch2sim/optim/agents/handbook_heuristics.csv`
- `sketch2sim/optim/agents/a2_strategy.py`
- `sketch2sim/optim/agents/a3_tradeoff.py`
- `tests/optim/agents_guard.py` (the test guard fixture, imported by the agent tests)
- `tests/optim/test_agents_harness.py`, `test_agents_a1.py`, `test_agents_a2.py`, `test_agents_a3.py`
- `docs/optimization/sprint/progress/B-S2.md`

Existing files this stream may edit: none. Everything it needs is imported.

Must NOT touch:

- `sketch2sim/llm.py`, `sketch2sim/config.py` and every other file of the fork's pipeline (sketch2sim outside `sketch2sim/optim`).
- `sketch2sim/optim/engine/loop.py` and `sketch2sim/optim/monitor.py` (A-S3 owns both from Thursday); `sketch2sim/optim/run_search.py`, `plain_base.py`, `paper_log.py` (A-S1); `sketch2sim/optim/spec_loop/` and `runs/new_*` (B-S1); `metrics_engine.py`, `evaluator.py`, `sizing.py`, `screening_sizing.py`, `hv_frame.py`, `settings/*`, `tools/optim/build_settings_template.py` (A-S2). `variables.py` and `constraints.py`: RULES.md lets B-S2 add a missing check; this brief plans no edit.
- `tests/conftest.py`, `tests/optim/conftest.py`, `tests/optim/fake_hysys.py` (shared; import, never edit).
- `tools/hysys_probes/**` (frozen once run), `.venv`, `pyproject.toml`, `.gitignore`.
- `FORK\.env`: never read, print or copy it. Note that `import sketch2sim.config` loads it into `os.environ` (config.py:128-131). Never print `os.environ`, a config value that holds a key, or a request header. The harness log holds no key and no header.
- `tools\hysys_probes\results\probe11_cs4_oracle.hsc` and `probe16_cs4_oracle.hsc`: never opened, saved or deleted. B-S2 opens no `.hsc` at all.
- The test set (`C:\work\test sets\final`) and the test answer sheets: never opened by this stream.

Rules that bind every file you write:

- No pre-fed HYSYS file or calculated data for a test case. Test cases are frozen by hash (FREEZE.md) and never tuned on.
- cs4 is the oracle (development) case. No cs4 oracle number (run 6 reads, probe 16 values, the full-study bounds in `runs\cs4_full_study\variables.json`) and nothing of a test case goes into code, prompts, the handbook CSV or fixtures. Tests use a made-up flowsheet with made-up names (for example `HX-1`, `FL-1`, `COL-1`, `TEE-1`) and round made-up numbers.
- Handbook constants carry the marker `DEFAULT` in the CSV and the provenance prefix `default:` in `variables.json` (design_basis.py:134-142 accepts `default:<...>`).
- No installs. Use the Python above. No change to `.venv` or `pyproject.toml`.
- Commit on your own branch and push it. Never merge, rebase, reset or force-push.

## 3. What exists to build on (checked on 1 December)

The LLM layer (unchanged):

- `sketch2sim/llm.py:202-336` `complete(model, system_prompt, user_prompt, *, json_schema=..., schema_name=..., max_output_tokens=..., reasoning_effort=..., log_label=...) -> LLMResult`. Use `complete`, not `chat` (llm.py:168-199 returns text only). `LLMResult` (llm.py:153-162) holds `text, model, api, usage, stripped_params, omitted_params, finish, duration_s`.
- `complete` raises `LLMError` on refusal (llm.py:265-267, 311-313), a failed response (305-310) and a truncated answer (330-335). The harness counts each as a failed try.
- A schema is sent with `"strict": True` (llm.py:398-406, 455-463). So every schema must set `additionalProperties: false` and list every property in `required`; a nullable field is typed `["number", "null"]`. If the model rejects the schema, llm.py silently downgrades to `json_object` (llm.py:562-580), so the code check must never rely on the schema alone.
- `LLMResult.model` is the id that was requested, not a served snapshot id; llm.py does not read one. Log it as "requested model id" and say so in the paper.
- Temperature is dropped for reasoning models at an effort other than "none" (llm.py:231-237), and `seed` is sent only in chat mode (llm.py:451-452). Reruns are therefore not bit-identical. The log makes each run auditable.
- `llm.set_call_log` (llm.py:132-135) is a process-wide global. Do not use it; the harness writes its own log from `LLMResult`.
- Models come from `config.py:189-198` (all default to `gpt-6-astra`, config.py:180-186); effort defaults to "max" (config.py:227) and the timeout to 3600 s (config.py:209). The harness passes its own pinned model, effort and output cap on every call.
- Pattern to copy: `sketch2sim/agents/basis_agent.py:239-275` (one `llm.chat` call, code owns the critical part). The fork's test fake `tests/conftest.py:286-332` (`FakeLLM`) and the opt-in fixture `fake_llm` (tests/conftest.py:345-365) patch `llm.chat`; the autouse `_pinned_config` (tests/conftest.py:394-407) pins config in every test. No module in `sketch2sim/optim` imports `llm` today (grep: no match).

A1 (variables and constraints):

- `sketch2sim/optim/variables.py`: `Variable` (385-441; slots `id, equipment, kind, unit, lower, upper, initial, hysys_handle, provenance, confidence, class, justification, status, opposed_by, note`), `Handle` (357-382), `parse_variables` (756-824), `check_ready_for_search` (858-864), `check_bounds` (867-882, strict `lower < initial < upper`), `read_initial` (1179-1209), `with_initial` (1212-1235). `SEARCH_SLOTS` (197-211) lists what a search needs. `VARIABLE_CLASSES` = hard, heuristic, guess (166-168).
- `sketch2sim/optim/constraints.py:734` `parse_constraint`; the six types at constraints.py:131-138; `Read` (224-238); `Reader = Callable[[Handle], ReadValue]` (280).
- `sketch2sim/optim/evaluator.py:1284-1334` `write_kind(variable)`: the only handle shapes E1 can write (set_value on `stream` or `tray_section` with `SetValue`; `column_spec` `GoalValue`; two-outlet tee `SplitsValue` index 0/1; `ratio_flow`; `bed_length`). Anything else raises `EvaluatorError`. A1 offers only slots that `write_kind` accepts.
- `sketch2sim/optim/hysys/com_facts.py`: `load_registry()` (187), `Registry.require_verified` (102-114), `Registry.check(uses)` (116-125). Registry object kinds are e.g. `material_stream`, `tee`, `heater`, `column_specification`, `tray_section` (count in `hysys_com_facts.json`). `specification.py:344-358` `KIND_OF_TYPE` maps a HYSYS TypeName to the registry kind (no valve entry).
- `sketch2sim/optim/specification.py:1307` `read_d0_record(record) -> D0Record`; `D0Record.operations: Mapping[str, Operation(type, feeds, products)]` (1191-1195, 1227); `operation_of` (1234).
- Provenance forms: `drawing`, `user`, `missing`, or prefixes `drawing:`, `workbook:`, `kb:`, `lit:`, `default:`, `derived:` (design_basis.py:134-142, 213-222).
- Gap A1 fills: the cs4 fixture `tests/optim/fixtures/cs4_inputs/variables.json` has no bounds (FACTS.md, four_agents finding 3).

A2 (strategy):

- `sketch2sim/optim/engine/config.py:280-322` `E4Fields(active_variables, scaling, source="default", rules={})`. Note: the fields are `active_variables` and `scaling` (values "log"/"linear"), not "kept" and "log_flags" as FACTS.md words it. There is no backbone choice: decision 17 fixes the four phases and E4 chooses only these two fields (config.py:17-18). A2 returns these two fields only.
- `default_e4(result, spec)` (config.py:342-374) and its rules: `KEEP_DEFAULT = 6` (58), `E4_OFFER = 8` (62; "E4 may keep 6, 7 or 8 of the default's ranked first 8, always with the under-sampled ones", config.py:15-16), `NO_METRIC_RULE` (65), `NO_MU_RULE` (68), `LOG_RATIO = 10.0` (71), `log_flags` (325-339).
- `_config_fields` (config.py:525-555) refuses scaling keys outside `active_variables` and values other than log/linear.
- `ScreeningResult` (engine/screening.py:115-140): `r, variables, metrics, usable, skipped, ranges, effects, survived, mu_star, normalized, score, trajectory_eval_ids`, and `undersampled(v)` (138).
- The call site: `engine/loop.py:281-298` `Search._choose_kept` calls `default_e4(result, self.spec)` (285) unless the record already holds `e4` (283-288, so a replay reuses the stored choice). `loop.py:1371` runs `self.choose_kept(self.screening())`. `loop.py:23-28` imports `default_e4` by name, so a test can monkeypatch `sketch2sim.optim.engine.loop.default_e4`.
- `monitor.py:93` `LLM_REJECTED = "llm_rejected"` exists for an agent's error exit. In this sprint the agents take the labelled fallback instead (decision for Haochen, recommended in FACTS.md); they do not raise it.

A3 (multi-objective):

- `pareto_delivery.py:81-90` `FrontDelivery.as_json()` = `pareto_front.json`: `points` (each with `eval_id, x, metrics_verified, derived, verified, at_limit, knee, tac_minimal`; 752-774) and `selection` (`objective_order, ideal, nadir, knee_ids, knee_basis, extreme_ids, tac_minimal_ids, recommended_ids, carbon_by_baseline`; 1007-1020).
- `nominal_report.py:202-245` `design_diagnostics(rows, base_case_id)` returns Spearman correlations on the screening and init cohort (not on the front); label it that way.
- F2 writes `report.md`, `basis_sheet.md`, `hv_history.csv` (nominal_report.py:3575-3577) under a publication lock. A3 never writes those files; it writes its own (section 7).
- `pareto_run.py:670` passes `design_basis=None`. A3 does not need the design basis.

Stand-in:

- `tests/optim/fake_hysys.py:53-74` `GUARDED` and `guard_real_hysys`: the pattern for a guard fixture. The module is cs4-shaped (`CS4_VARIABLES`, line 325); B-S2 tests do not reuse its cs4 numbers as agent inputs.

FACTS.md references I could not confirm: "25 general handbook rows" at `kb_handbooks.md` 93-99 (those lines list handbooks and editions, not rows). The CSV is written by this stream (step 3).

## 4. Steps in order (each with its stand-in test; no HYSYS in this stream)

Run tests with `FORK\.venv\Scripts\python.exe -m pytest <files> -q`. Commit and push after each step, then update the progress note.

Step 0 (15 min). `git fetch`; `git switch -c sprint/b-s2-agents origin/sprint/dec7`. Read this brief, FREEZE.md and the files in section 3. Write the first progress note. Push.

Step 1 (Tue night to Wed morning, 2-3 h). The harness and the guard.
- `tests/optim/agents_guard.py`: fixture `no_live_llm` that monkeypatches `llm.complete`, `llm.chat` and `llm.get_client` to raise `AssertionError("live LLM call in a test")`, and sets `OPENAI_API_KEY` to a dummy with `monkeypatch.setenv`. Every agent test module uses it (`pytestmark = pytest.mark.usefixtures("no_live_llm")`).
- `_harness.py` per section 7. Built-in guard: when `os.environ` holds `PYTEST_CURRENT_TEST` and no fake `call` was injected, `run_agent` raises `LiveCallRefused` before any network use. Live calls also need `live=True` and the environment flag `S2S_OPTIM_LIVE_LLM=1`; otherwise the fallback is taken with reason `llm_disabled`.
- Tests (fake `call` returning scripted `LLMResult`s): valid on try 1; invalid JSON then valid; schema-valid but code-invalid three times then fallback `rejected_3`; `LLMError` on every try then fallback `llm_error`; the errors of try n appear in the prompt of try n+1; one log line per try with every field of section 6; a model id different from the run folder's pin is refused; a deadline overrun counts as a failed try and goes to fallback; `strict_schema_problems(schema)` flags a missing `required` or `additionalProperties`.

Step 2 (Wed, 3-4 h). A2.
- `a2_strategy.py`: builds the user prompt from the `ScreeningResult` (per variable: score, normalized mu* per usable metric, survived of r, undersampled flag, bounds and the default's rank) and the default's own choice. Schema: `{"active_variables": [str], "log_variables": [str], "reason": str}`.
- Validator (all in code): ids are distinct and in `spec.searched`; with d <= 6 every searched id is kept; with d > 6 the kept set has 6, 7 or 8 ids, all from the default's ranked first `E4_OFFER`, plus every id the default kept by `undersampled` or `NO_MU_RULE`; when `result` is None or has no usable metric, A2 is not called and the default is returned; "log" only for kept ids with `lower > 0`; the built `E4Fields` passes `_config_fields` (build it through `build_config` with the test settings). Output `E4Fields(..., source="llm", rules={"kept": "A2: <reason, at most 300 chars>"})`.
- Fallback: `default_e4(result, spec)` with `rules["a2_fallback"] = <reason label>`.
- `make_e4_chooser(ctx) -> Callable[[ScreeningResult | None, SearchSpec], E4Fields]`.
- Tests: synthetic `ScreeningResult`s (built with `engine.screening.screen` on made-up trajectories, or directly) for d = 4, 7 and 10; each rule violated once; fallback equals `default_e4` exactly. Integration test: monkeypatch `sketch2sim.optim.engine.loop.default_e4` with the chooser (fake model) and run the existing stand-in four-phase search the way `tests/optim/test_engine_four_phase.py` does; assert the record's `e4.source == "llm"` and the search passes `choose_kept`.

Step 3 (Wed afternoon to Thu, 8-10 h). A1.
- `handbook_heuristics.csv`: about 25 general rows, columns `row_id, unit_kind, slot, quantity, unit, low, high, typical, source, locator, marker`. `marker` is always `DEFAULT`. Sources: the general handbooks in `C:\work\S2S_kb_sources\` and Turton 4e (FORK docs, git-ignored): Turton ch. 11, Couper ch. 0, Seider ch. 6, Kister, Towler. Rows are general rules of thumb by unit kind (for example a cooler outlet approach, a flash pressure range, a column reflux ratio as a multiple of minimum, a compressor ratio per stage, a pump or compressor efficiency, a tee split range). No process-specific row (no row tied to a named process or mixture, cs4's included). Write the number and a short locator only; quote no text.
- `a1_slots.py`: a rule table, unit kind -> candidate slots, each slot = handle template + unit + write kind. Only shapes that `evaluator.write_kind` accepts: heater/cooler outlet T and P on the product stream (`stream`, `SetValue`); compressor or pump outlet P on the product stream; flash feed T/P on the feed stream; tee split (`operation`, `SplitsValue`, index 0/1); column spec goals (`column_spec`, `GoalValue`); column top pressure (`tray_section`, `SetValue`, name `<column>/<section>`). Unit kinds come from `D0Record.operations` through `KIND_OF_TYPE`; a TypeName outside it gets no slot and is listed in the result as `no_slot`.
- `a1_variables.py`: `load_base_inputs(base_folder) -> A1Inputs` (the one place that reads the plain base folder, section 7); `propose(inputs, ctx, *, reader) -> A1Result`. The LLM sees the slots, the base value of each slot (read by code through `reader`), the handbook rows that match each slot, and any user answers; it returns for each slot `keep` (bool), `lower`, `upper`, `class` (heuristic or guess; never hard), `handbook_row` (row_id or null), `justification`, `confidence`, `opposed_by`, plus optional catalogue `constraints` (outcome entries of the six types). Code writes `id`, `equipment`, `kind`, `unit`, `hysys_handle`, `initial` (from the base read, via `with_initial`) and `provenance` (`default:<row_id>` when a row is named, else `derived:a1 <slot>`).
- A1 validator, in this order: `parse_variables` (no `VariablesError`); `check_ready_for_search`; `check_bounds` empty (`lower < initial < upper` against the base read); `write_kind` for every continuous variable; every handle's member is verified for `put` in the registry (map handle object to registry kind: `stream` -> `material_stream`, `operation` -> `KIND_OF_TYPE[type]`, `column_spec` -> `column_specification`, `tray_section` -> `tray_section`; first check by grep how the registry names stream writes such as `Temperature` and `SetValue`, and write down the mapping you find in the progress note); a named handbook row exists, fits the slot's kind and unit, and the bounds lie inside its `[low, high]` when it gives them; at least one variable kept; skeleton constraints kept unchanged.
- When a skeleton variables file is given (cs4 has one; it is passed separately, not read from the base folder), A1 keeps its ids and handles and fills only the search slots; without one (a new flowsheet), the slots come from `a1_slots.py`.
- Fallback (labelled, Haochen to confirm): for each slot with a matching handbook row, the row's `[low, high]` clipped to contain the base value; otherwise base +-25% for positive ratio-scale quantities (pressure absolute, flow, split clipped inside (0, 1)) and base +- the CSV's DEFAULT temperature span for temperatures; `class = "guess"`, `confidence = 0.3`, provenance `default:a1_fallback`. The fallback output also passes the validator; if it does not, the slot is dropped and listed.
- Tests: a made-up flowsheet (heater, flash, tee, column) as a small `d0_record`-shaped dict and a dict reader; accepted on try 1; rejected for each validator rule once (bounds not containing the base, unknown handbook row, unwritable handle, `hard` class, bounds outside the row); fallback path; skeleton path; the written `variables.json` re-parses with `load_variables`.

Step 4 (Thu, 4-6 h). A3.
- `a3_tradeoff.py`: `build_tables(search_folder, rows, base_case_id) -> A3Tables` reads `pareto_front.json`, `hv_history.csv` if present, and `design_diagnostics(rows, base_case_id)`; flattens them into a table of cells `{table, key, value}`.
- Schema: `{"tradeoffs": [{"text": str, "cites": [{"table": str, "key": str, "value": number}]}], "relations": [{"a": str, "b": str, "direction": "conflict" | "agree"}], "recommended_eval_id": int, "reason": str}`.
- Validator: every cite names an existing cell and its value matches within 1% relative (exact for ids); every number written in any text (regex on digits) equals a cited or tabled value within 1%, or is an `eval_id` on the front; `recommended_eval_id` is a point of `pareto_front.json` with `verified: true`; each relation's direction agrees with the sign of the Spearman value for that pair (negative = conflict for two minimized objectives), and a pair whose value is None may not be stated.
- Fallback: a rules-only text built from `selection` (`recommended_ids[0]`, else the first `knee_ids`, else the first `tac_minimal_ids`), labelled `fallback`.
- Tests: a made-up front of 4 points; a hallucinated number is rejected; a wrong direction is rejected; an id off the front is rejected; fallback text holds only table numbers.

Step 5 (Fri, by 18:00). Integration with the other streams (section 7): A-S1's `run_search.py` calls A1 before the search and A3 after `pareto_run`; A-S3 adds the `e4_chooser` hook to `loop.py`. B-S2 supplies the functions and a stand-in end-to-end test only when those hooks exist on a pushed branch (pull it; do not edit their files). Then `summarize(log_dir)` (section 6) is tested on a stand-in run folder.

Friday 22:00: test-facing code is frozen (FREEZE.md rule 11). After that, general fixes only, each tried on cs4 first.

## 5. HYSYS use and live LLM checks

HYSYS: none in this stream. B-S2 starts no HYSYS, opens no `.hsc` and runs no probe. The light gate does not apply to its own work. When A1-A3 run on HYSYS, they run inside A-S1's agent-driven cs4 run on machine A (Friday), under A-S1's gate and deadline.

Live model calls cost money and need Haochen's word in chat, each time. Tests always use the fake. The live checks to ask for, in this order, all on cs4 (the oracle), never on a test case before its frozen run:

| Id | When | What | Machine | Calls (max) |
|---|---|---|---|---|
| L0 | Wed, after step 1 | Harness smoke: one call with a tiny strict schema; confirms the pinned model accepts the schema and returns usage | B | 1 |
| L1 | Thu, after A-S1's cs4 search | A2 on the stored cs4 Morris result, if `screening.json` can be read back into a `ScreeningResult`; otherwise inside the Friday run | B (or A on Fri) | 3 |
| L2 | Thu night | A3 on the cs4 front of Thursday's search (`pareto_front.json` plus the ledger); offline, no HYSYS | B | 3 |
| L3 | Fri | A1 on the cs4 run-6 base: inside A-S1's agent-driven run (needs base reads), or offline if the base folder holds `base_reads.json` | A | 3 |

Each live call: deadline 600 s per try, output cap 32000 tokens (DEFAULT), the pinned model and effort. Record the cost (tokens) of each in the progress note.

## 6. What to log for the paper

Per try, one JSON line in `<run_folder>/agents/llm_calls.jsonl`:
`call_id, agent, try (1-3), timestamp_utc, requested_model, api, reasoning_effort, max_output_tokens, schema_name, schema_sha256, system_prompt_sha256, user_prompt_sha256, usage (input, output, reasoning tokens as returned), duration_s, finish, stripped_params, omitted_params, outcome ("accepted" | "rejected" | "llm_error" | "deadline"), validation_errors (list), code_commit, live (bool)`.

Per agent call, one record `<run_folder>/agents/<agent>_<call_id>.json`: inputs digest, final source (`llm` | `fallback`), `fallback_reason` (`rejected_3` | `llm_error` | `deadline` | `llm_disabled`), tries, the accepted answer or the fallback value, and the full prompt and answer texts (the transcript). For A4 the record also takes `action_outcome` later (section 7).

Also `<run_folder>/agents/model_pin.json` (model id, effort, output cap, harness version) written at the first call; a later call with other values in the same folder is refused.

`summarize(log_dir) -> dict` gives per agent: calls, tries, accepted on try 1/2/3, fallbacks by reason, total tokens, median and max latency. The paper reports this table and the fallback rate.

Experiments this enables (run by A-S1 on machine A): A1 bounds against hand bounds; A2 against `default_e4` at equal budget; A3's pick against the rules-only pick.

## 7. Interfaces (exact)

Harness (`sketch2sim/optim/agents/_harness.py`):

```python
HARNESS_VERSION = "b-s2-1"
DEFAULT_MODEL = "gpt-6-astra"        # DEFAULT; override S2S_OPTIM_AGENT_MODEL; Haochen confirms
DEFAULT_EFFORT = "high"              # DEFAULT; Haochen confirms
DEFAULT_MAX_OUTPUT_TOKENS = 32000    # DEFAULT
MAX_TRIES = 3

class LiveCallRefused(RuntimeError): ...

@dataclass(frozen=True)
class AgentContext:
    log_dir: Path                     # <run_folder>/agents
    live: bool = False                # also needs env S2S_OPTIM_LIVE_LLM=1
    model: str = DEFAULT_MODEL
    effort: str = DEFAULT_EFFORT
    max_output_tokens: int = DEFAULT_MAX_OUTPUT_TOKENS
    deadline_s: float = 600.0         # per try; the call runs in a worker thread
    call: Callable[..., llm.LLMResult] | None = None   # tests inject a fake

@dataclass(frozen=True)
class AgentOutcome:
    agent: str                        # "A1" | "A2" | "A3" | "A4"
    call_id: str
    value: Any
    source: str                       # "llm" | "fallback"
    fallback_reason: str | None
    tries: int
    errors: tuple[tuple[str, ...], ...]

def run_agent(*, agent: str, ctx: AgentContext, system_prompt: str, user_prompt: str,
              schema: dict, schema_name: str,
              validate: Callable[[Any], tuple[Any | None, list[str]]],
              fallback: Callable[[str], Any],
              images_b64: tuple[str, ...] = ()) -> AgentOutcome: ...
# images_b64 is passed through to llm.complete (llm.py:207) only for the reader call of B-S1's value agent.
# The filler and the agents A1 to A3 send no image (RULES.md rule 16). Test the harness with one image
# on a reader-type call, and assert that the calls of A1 to A3 carry none.
def record_outcome(ctx: AgentContext, call_id: str, outcome: Mapping[str, Any]) -> None: ...
def strict_schema_problems(schema: dict) -> list[str]: ...
def summarize(log_dir: Path) -> dict: ...
```

`validate` gets the parsed JSON and returns `(value, problems)`; empty `problems` means accepted. `fallback(reason)` returns the labelled default.

Agents:

```python
# a1_variables.py
def load_base_inputs(base_folder: Path, skeleton: Path | None = None) -> A1Inputs
def propose(inputs: A1Inputs, ctx: AgentContext, *, reader: Reader,
            answers: Mapping[str, Any] | None = None) -> A1Result
#   A1Result: variables_json (dict), outcome (AgentOutcome), no_slot (tuple[str, ...])
#   The caller writes variables_json to <run_folder>/variables.json; A1 never writes into the base folder.

# a2_strategy.py
def choose_e4(result: ScreeningResult | None, spec: SearchSpec, ctx: AgentContext) -> E4Fields
def make_e4_chooser(ctx: AgentContext) -> Callable[[ScreeningResult | None, SearchSpec], E4Fields]

# a3_tradeoff.py
def build_tables(search_folder: Path, rows: Sequence[Mapping], base_case_id: str) -> A3Tables
def write_tradeoff(search_folder: Path, rows: Sequence[Mapping], base_case_id: str,
                   ctx: AgentContext) -> A3Result
#   writes <search_folder>/a3_tradeoff.json and a3_tradeoff.md; never report.md
```

What B-S2 reads from the "plain base folder" (A-S1 brief section 7.1, pushed as `docs/optimization/sprint/BASE_FOLDER.md`; B-S1's spec loop writes the same): `plain_base.json` (index and hashes; check them), `d0_record.json` (A1 needs `operations` through `specification.read_d0_record`), `gate_record.json` (status ok), `lookup.json`, and the optional `base_reads.json` (`{"<object>|<name>|<member>|<unit>": value}`). `base.hsc` is never opened by B-S2. There is no `d1_record.json` and no `variables.json` in the folder: the skeleton variables file (cs4) is passed separately (A-S1's `--variables`), so `load_base_inputs(base_folder, skeleton: Path | None = None)`. If `base_reads.json` is absent, base values come only through `reader`. If A-S1 pushes a different format, only `load_base_inputs` changes.

What other streams call:

- A-S1 (`run_search.py`, A-S1 brief step 7): flags `--agents {off,on}` (default off) and `--live-llm` (also needs `S2S_OPTIM_LIVE_LLM=1`). With `--agents on`: `AgentContext(log_dir=<run_folder>/agents, live=...)`; `a1_variables.propose` before the search, with `--variables` as the skeleton; `make_e4_chooser(ctx)` passed to the engine; `a3_tradeoff.write_tradeoff` after `pareto_run`.
- A-S3 (`loop.py`, from Thursday): add a keyword `e4_chooser: Callable[[ScreeningResult | None, SearchSpec], E4Fields] | None = None` to `run_search` and `Search`; at loop.py:285 call `(self.e4_chooser or default_e4)(result, self.spec)`. The stored-e4 replay branch stays as it is.
- A4 (A-S3, from Thursday) needs from the harness: `run_agent` with a closed menu schema (an `enum` of actions plus typed arguments) and a code validator; a short `deadline_s` (for example 120 s) and a lower effort, since HYSYS is held while A4 thinks; `fallback` = the G2 ladder only, labelled; `record_outcome(ctx, call_id, {...})` to add the action's result after it is applied; `summarize` counts A4 like the others. A4 lives in `sketch2sim/optim/agents/a4_correction.py`, owned by A-S3; B-S2 does not write it.

## 8. Progress note and resume

Progress note: `docs/optimization/sprint/progress/B-S2.md`, committed and pushed after every step. It holds: branch and last commit, steps done, tests run and their counts, open questions, the registry mapping found in step 3, live checks asked for and their answers, and the resume prompt below with the next step filled in.

Resume prompt (a new account pastes this):

```
You continue work stream B-S2 (agents A1-A3 and their harness) in C:\work\Sketch2Simulation_FYR_fork on machine B.
Read docs/optimization/sprint/RULES.md, briefs/BRIEF_B-S2_agents.md, FREEZE.md and progress/B-S2.md in full.
git fetch; git switch sprint/b-s2-agents; git pull --ff-only. Never merge, rebase, reset or force-push. Never read .env.
Run FORK\.venv\Scripts\python.exe -m pytest tests/optim/test_agents_*.py -q and confirm the count in the note.
Continue at the step the note names as next. No HYSYS. No live LLM call without Haochen's word in chat.
After each step: tests green, commit, push, update the note.
```

## 9. Review

B-S2 does not touch HYSYS, so no review agent is required by the light rules. Before each push its own tests are green. Once, after step 5 and before Friday 22:00, run one review agent over the B-S2 diff (correctness of the validators, the guard, and the no-oracle-number rule); fix once and move on. When A-S1's run puts the agents on HYSYS, A-S1's review agent covers that path.

## 10. When to stop and ask Haochen

- Before any live LLM call (L0-L3, and any other). State the agent, the case (cs4), the maximum number of calls and the output cap.
- The pinned model id and the effort (`gpt-6-astra`, `high` are DEFAULT placeholders).
- A1 after 3 rejections: labelled fallback (recommended) or stop.
- If a validator rule would need a cs4 or test-case number to pass.
- If the plain base folder gives no route to the D0 record, or a hook in `loop.py` or `run_search.py` is not there by Friday noon.
- If any step would need a change to a file in section 2's "must not touch" list.
- If a protected `.hsc` hash or a FREEZE.md hash looks changed (report; do nothing else).
