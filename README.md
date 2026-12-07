# Sketch2Simulation (OpenAI API fork)

[![Lint](https://github.com/HaochenShinoah/Sketch2Simulation_FYR_fork/actions/workflows/lint.yml/badge.svg)](https://github.com/HaochenShinoah/Sketch2Simulation_FYR_fork/actions/workflows/lint.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Sketch2Simulation converts a process sketch image into an executable Aspen HYSYS Python script through a multi-agent pipeline (Bahamdan, Pajak, Hedengren, del Rio Chanona, *Sketch2Simulation: Automating Flowsheet Generation via Multi Agent Large Language Models*, arXiv:2603.24629, 2026).

This fork of [OptiMaL-PSE-Lab/Sketch2Simulation](https://github.com/OptiMaL-PSE-Lab/Sketch2Simulation) differs from the original in two ways:

1. **Every model call goes through the OpenAI API.** The original mixed Ollama-cloud (Gemini 3 Flash) with locally served Qwen models and a local sentence-transformer for retrieval. Here one client layer (`sketch2sim/llm.py`) serves all seven agents and the RAG embeddings, so the pipeline runs on an ordinary laptop with an API key and no GPU.
2. **The two agent instruction files are included.** `instantiation_instructions_simple_v5.txt` and `configuration_instructions_simple_v5.txt` were withheld from the original release; this fork ships recreated versions (see [Instruction files](#instruction-files) for how they were built and what is and is not verified).

> **Prerequisites:** a licensed installation of **Aspen HYSYS** with COM access (Windows) is needed for the execution stage (Step 9). Steps 1–8 run anywhere and can be stopped before execution (`execute=False`) to inspect the generated script.

---

## Pipeline overview

| Step | Agent / module | What it does | Backed by |
|------|----------------|--------------|-----------|
| 1 | Descriptor | Describes the process in the sketch | vision LLM |
| 2 | Description Validator | Flags repetition, contradictions, nonsense | LLM (JSON) |
| 3 | Extractor | Description (+ sketch) → JSON intermediate representation | vision LLM, Structured Outputs |
| 4A | Mixing-points normalizer | Inserts explicit mixers in front of single-inlet units that receive several streams; recognises fired heaters (by name, or a heater with a flue gas out or a fuel stream in, which tags the unit "fired heater"), keeps their burner streams out of the process pass and merges fuel + air into one burner feed through `MIXER_TO_<unit>_BURNER`; a heater or cooler drawn with two inlets and two outlets is tagged "heat exchanger" and only the inlets that no outlet continues are mixed; heat-duty labels drawn as streams (Q-trim, Q-101) are dropped | rules |
| 4B | Coupling normalizer | Folds condenser / reflux drum / reflux pump / reboiler into their column (runs before the tees are inserted, so the reflux return still reaches the column); drops the utility streams of the folded units (cooling water, steam) and the internal reflux line of the column, listed under `removed_streams` | rules |
| 4C | Splitting-points normalizer | Inserts explicit tees after single-outlet units or vessel ports that feed several streams; the flue gas of a fired heater is never teed | rules |
| 5 | Basis Agent | Case name, property package, HYSYS component list | LLM + RAG (OpenAI embeddings) |
| 6 | Instantiation Agent | Unit operations and material streams (template Steps 4–5) | LLM + instruction file |
| 7 | Unit IN/OUT view | Unit-centric view of the stream graph | rules |
| 8 | Configuration Agent | Connects streams to unit ports (template Step 6) | LLM + instruction file |
| 9 | Executor + Fixer | Runs the script against HYSYS, one HYSYS instance per attempt (every attempt quits its instance; set `S2S_HYSYS_KEEP_OPEN=1` to keep a successful one open); on failure the Fixer repairs Steps 2–6 from the runtime log (3 retries) | HYSYS COM + LLM |

The orchestration lives in `sketch2sim/pipeline.py` (`PipelineConfig` / `run_pipeline`); each agent is a one-node LangGraph graph as in the original.

---

## Setup

### 1. Install

```bash
git clone https://github.com/HaochenShinoah/Sketch2Simulation_FYR_fork.git
cd Sketch2Simulation_FYR_fork
python -m venv .venv
.venv\Scripts\activate            # Windows   (source .venv/bin/activate elsewhere)
pip install -e ".[dev,notebook]"  # or: pip install -r requirements.txt
```

`pywin32` is installed automatically on Windows only. Nothing else is platform specific.

### 2. Configure the API key

```bash
# Windows (PowerShell): setx OPENAI_API_KEY "sk-..."   then open a new terminal
export OPENAI_API_KEY=sk-...
```

A `.env` file in the repository root (`OPENAI_API_KEY=sk-...`, one `KEY=value` per line) is read automatically; it is git-ignored.

Optional variables (all have defaults, see `sketch2sim/config.py`):

| Variable | Purpose | Default |
|----------|---------|---------|
| `S2S_DESCRIPTOR_MODEL`, `S2S_EXTRACTOR_MODEL` | vision models for Steps 1 and 3 | `gpt-6.2-astra` |
| `S2S_DESCRIPTION_VALIDATOR_MODEL` | Step 2 | `gpt-6.2-astra` |
| `S2S_BASIS_MODEL`, `S2S_INSTANTIATION_MODEL` | code agents (simpler) | `gpt-6.2-astra` |
| `S2S_CONFIGURATION_MODEL`, `S2S_FIXER_MODEL` | code agents (harder) | `gpt-6.2-astra` |
| `S2S_EMBEDDING_MODEL` | RAG embeddings | `text-embedding-3-small` |
| `S2S_LLM_REASONING_EFFORT` | reasoning effort for reasoning-capable models (`none`, `minimal`, `low`, `medium`, `high`, `xhigh`, `max`); a level the model rejects is retried one level lower and the change is logged | `max` |
| `S2S_LLM_TEMPERATURE`, `S2S_LLM_SEED` | deterministic decoding of the paper (dropped automatically where a model rejects them) | `0.0`, `42` |
| `S2S_OPENAI_API_MODE` | `responses` (default) or `chat` for OpenAI-compatible gateways | `responses` |
| `S2S_OPENAI_STORE` | `1` lets the Responses API keep responses server-side for 30 days | `0` |
| `OPENAI_BASE_URL`, `OPENAI_ORG_ID`, `OPENAI_PROJECT_ID` | alternative endpoint / org / project | unset |
| `S2S_*_MAX_OUTPUT_TOKENS` | per-agent output caps (reasoning tokens count against them, so they are sized for effort `max`); a cap above the model's maximum is clamped to the maximum the API reports and the change is logged | 32k–128k |
| `S2S_LLM_TIMEOUT`, `S2S_LLM_MAX_RETRIES` | per-request timeout (s) and SDK retries on transient errors | `3600`, `3` |
| `S2S_LLM_BACKGROUND`, `S2S_LLM_POLL_INTERVAL` | `1` runs Responses API calls in background mode (submit, then poll every N s), so a proxy or firewall that drops idle connections cannot kill a long reasoning call; the stored response is deleted after retrieval unless `S2S_OPENAI_STORE=1` | `1`, `5` |
| `S2S_EXECUTOR_TIMEOUT`, `S2S_PYTHON_EXECUTABLE` | HYSYS script timeout (s) and interpreter | `600`, current interpreter |
| `S2S_HSC_DIR` | where the generated script saves the `.hsc` | `outputs/` |
| `S2S_HSC_SUFFIX` | suffix of the case file of one attempt (`_attemptN`); set by the executor, not by hand | unset |
| `S2S_HYSYS_KEEP_OPEN` | `0` quits every HYSYS instance the scripts start (open the saved `.hsc` to look at the flowsheet); `1` keeps the instance of a successful run open, which must then be closed before the next run (a script started next to an open HYSYS attaches to it instead of starting its own process, and `SimulationCases.Add` fails) | `0` |
| `S2S_STRICT_CONNECTIONS` | `0` → missing stream connections do not fail the script | `1` |

### 3. Aspen HYSYS (execution stage only)

Install HYSYS, open it once interactively, and check that `python -c "from win32com.client import Dispatch; Dispatch('HYSYS.Application')"` opens it from the project environment. Run the pipeline with HYSYS closed.

---

## How to run

**Notebook:** open `run_workflow.ipynb` from the repository root, pick the kernel of the virtual environment, edit the `PipelineConfig` cell (image, models, `execute`) and run all cells.

**Command line:**

```bash
python -m sketch2sim.pipeline images/cs1.png                 # full run incl. HYSYS
python -m sketch2sim.pipeline images/cs3.png --no-execute    # stop after the merged script
python -m sketch2sim.pipeline images/cs2.png --text-only-extractor   # extractor sees text only (release-code behaviour)
```

Outputs:

- `logs/step*_…` – every intermediate artefact (description, validation, extraction, normalised structures, unit view, prompts, raw model outputs)
- `logs/llm_calls.jsonl` – one line per model call (model, tokens, duration, parameters dropped)
- `outputs/hysys_basis_*.py`, `hysys_instantiation_*.py`, `hysys_configuration_*.py`, `outputs/hysys_combined_latest.py` – generated scripts
- `outputs/<case name>_attemptN.hsc` and `outputs/<case name>_attemptN_topology.json` – the case each attempt saved and the per-unit feeds/products read back from it; the successful attempt is copied to `outputs/<case name>.hsc`

"Success" means the generated script built and saved the case with every listed stream attached, verified by reading the unit ports back (`AttachedFeeds` / `AttachedProducts`) after each connection and again before saving (exit code 0). A connection that HYSYS accepts without attaching anything counts as a failure, and the topology JSON lets a run be audited without opening HYSYS. As in the paper, the case is built, not solved.

**What HYSYS still reports.** A built case still shows "Required Info" messages: energy streams, reaction sets, column specifications and stream conditions (temperature, pressure, flow, composition) are not part of this pipeline, so pumps ask for an energy stream, reactors for a reaction set, columns for specifications and feed streams for conditions. This is the expected state of a case that is built, not specified; it does not mean a connection is missing.

---

## Instruction files

`sketch2sim/instructions/` contains three files the code agents work with:

- `hysys_template_base.py` – the script skeleton with the Step 1–7 markers. Compared with the original it has a helper block (Step 3b) that the agents call instead of writing raw COM calls: `add_unit`, `add_stream`, `connect`, `connect_energy`, `connect_column_feed`, `connect_column_product`, `skip`. `TYPES` holds one verified HYSYS type string per equipment category and `PORTS` one verified port member per connection role; `add_unit` loads the column template (`LoadColumnTemplate`) right after creating a column, and every helper reads the attachment back from the unit's `AttachedFeeds` / `AttachedProducts` and logs it. `finish_connections()` re-checks every attachment and makes the script exit with code 2 when a listed connection could not be made, which triggers the Fixer with the exact COM error texts. The file head and Step 1 (HYSYS start-up with its retry and PID log), Step 3b and Step 7 (summary, save, exit code) are owned by the template: the pipeline re-inserts them from the basis output (a verbatim copy of the template with the case name filled in) before every execution, so the Fixer can only change Steps 2–6 of the agents' code.
- `instantiation_instructions_simple_v5.txt` – how to map sketch equipment to the `TYPES` categories, naming rules, what not to do, worked examples (case studies 1 and 4).
- `configuration_instructions_simple_v5.txt` – port roles per unit category, outlet roles from `connect_point`, column feed/product rules, worked examples.

**How verified these are.** The original files were written against a live HYSYS V11; this fork's versions were first recreated from the paper, the released code and public HYSYS automation code, and then **verified live on Aspen HYSYS V11 on 2026-10-22**: a discovery run over every template category and port member (`logs/hysys_com_discovery.md`) plus a series of column, fired-heater, separator and lifecycle experiments whose results are recorded, with the negative results, in [`docs/HYSYS_COM_FACTS.md`](docs/HYSYS_COM_FACTS.md). Every type string in `TYPES` and every port member in `PORTS` creates or attaches what it claims on V11, including the ones that were guesses before: `sep3op` (3-phase separator), `kineticreactorop` / `pfreactorop` (CSTR / PFR), `threephase` / `liqliqextractor` (3-phase column / extractor), the fired-heater members `RadInlet.Add / RadOutlet.Add / CombustionProduct / BurnerFeed`, the column recipe (`Operations.Add` creates an empty shell; `LoadColumnTemplate` installs `Main Tower` / `Condenser` / `Reboiler`; feeds through `AddFeedStream` on the tray section, products through `TopVapourProduct / TopLiquidProduct / TopWaterProduct / BtmLiquidProduct`, side draws through `AddDrawStream`), and the fact that a 2-phase vessel accepts `HeavyLiquidProduct` without attaching anything, which is why the helper block verifies every attachment by reading the ports back. Still unverified: the product members of `kineticreactorop` and `pfreactorop` (`Product` on the PFR), connections on the shortcut column (`shdistop` has no `ColumnFlowsheet`), and the `rebabs` / `refabs` / `liqliqex` template names (their no-argument form was verified).

**Re-checking on another HYSYS version.** Run, with HYSYS closed:

```bash
python tools/hysys_discover_com_api.py            # writes logs/hysys_com_discovery.{json,md}
python tools/hysys_discover_com_api.py --visible  # show the HYSYS window
```

It reads `TYPES` and `PORTS` from the template, starts its own HYSYS instance (`DispatchEx`, retrying `SimulationCases.Add` while HYSYS starts), creates a scratch case, tries every candidate type string in the template's order, lists the stream-port members of every object HYSYS creates, probes every template port member with real streams and reads `AttachedFeeds` / `AttachedProducts` back after each probe, so the report distinguishes "attached" from "accepted but not attached"; columns get their template loaded and their feed, product and side-draw members probed the same way. At the end it quits its instance and waits until the process has exited. The report says per category whether the template's first choice worked; use it to edit `TYPES` / `PORTS` and the instruction files when a HYSYS version behaves differently.

---

## Models

Defaults are set in `sketch2sim/config.py` and can be overridden per agent through the environment. The original mapping is kept for reference.

| Agent | Original (paper) | This fork (default) |
|-------|------------------|---------------------|
| Descriptor | Gemini 3 Flash (Ollama cloud) | `gpt-6.2-astra` |
| Description Validator | Qwen3-VL 8B (local) | `gpt-6.2-astra` |
| Extractor | Gemini 3 Flash (Ollama cloud) | `gpt-6.2-astra` |
| Basis / Instantiation | Qwen2.5-Coder 7B (local) | `gpt-6.2-astra` |
| Configuration / Fixer | Qwen3-Coder 30B (local) | `gpt-6.2-astra` |
| RAG embeddings | all-MiniLM-L6-v2 (local) | `text-embedding-3-small` |

Decoding follows the paper where the API allows it (temperature 0, seed 42 in Chat Completions mode). Reasoning models accept sampling parameters only with reasoning effort `none`, so with the default effort (`max`) the temperature is not sent. The effort is the top of the API's ladder; if a model rejects a level, the call is retried one level lower (`max` → `xhigh` → `high` → …), the accepted level is remembered for that model, and the change is recorded in `logs/llm_calls.jsonl`, as is any other parameter a model rejects, so every run stays auditable. The `gpt-6.2-astra` id was in the model list of the OpenAI API on 2 December 2026, when it replaced `gpt-6-astra` as the default; check the OpenAI model page when a model is retired and override with the `S2S_*_MODEL` variables.

---

## Optimization layer (in progress)

A simulator-in-the-loop, multi-objective optimization layer is being built on top of the pipeline (final-year project, Imperial College London; the brief is Dr A. del Rio Chanona's project 24). Case completion starts from the `.hsc` that Step 9 saves. The layer completes, specifies and converges the case, and searches the design with Aspen HYSYS deciding every number: *the LLM proposes, deterministic code validates, the simulator decides*. It tracks CapEx, OpEx, energy, CO2e per tonne of product and product purity; the optimizer drives on CapEx, OpEx and CO2e per tonne, and a run delivers a Pareto set with a saved `.hsc` and a results record per point, plus one recommended case. The layer lives in `sketch2sim/optim/`, with new one-node agents planned in `sketch2sim/agents/` from M3. Decision 18 schedules one split at M3, once commit `a31976a` is tagged and Haochen releases the pipeline files. C1 and C1.1 then prepare the design basis between the fork's reading steps (1–4C) and building steps (5–9) in a layer run. The standalone command keeps its nine steps.

Decision 17 withdrew decision 14 and restored the four-phase search on 2026-11-29. Morris screening (phase 0) and the Sobol initial design (phase 1) precede the five COBYQA backbone runs planned for M2's test on HDA (phase 2, row origin `backbone`). M4 adds Bayesian densification with trust-region qLogNEHVI (phase 3, row origin `densify`). At commit `cef9fd9`, the implemented optimizer still runs single-objective qLogNEI after Sobol and records those rows with origin `bayes`. [Plan section 9.8](docs/optimization/AGENT_STRUCTURE_PLAN.md#98-decisions-17-and-18-the-cobyqa-backbone-returns-and-the-forks-pipeline-is-split-once-for-the-design-basis-haochen-2026-11-29)

**Run 2a, full-study cs4 qualification, 1 December 2026 (Codex).** The newly built case and its clean reopen each matched all 208 probe-16 readings. The pressure and quench controls met their local checks when moved and restored. Nine plant readings fell outside their saved-reference bands after restoration. The case remains unqualified for the full search. This run spent zero E1 evaluations. [Run 2a result](docs/optimization/M1_RUN_PLAN.md#124-run-2a-result-on-1-december-2026)

**First native E1 evaluation, 1 December 2026.** M2 recorded one paid evaluation of the accepted Run 6 cs4 case. All 53 physical comparisons passed at the reference feed. Stage 1 passed. Stage 2 found the point infeasible because both reactor outlets exceeded 655 °C, by 0.003045 and 0.000643 °C. The private final census found no running Aspen process. Haochen’s shell observed supervisor exit 0. Its final publication remained unverified. The full cs4 search still needs its own approval and paid base. [Measured result and host evidence](docs/optimization/M1_RUN_PLAN.md#114-first-e1-result-on-1-december-2026)

| path | what it is |
|---|---|
| `docs/optimization/AGENT_STRUCTURE_PLAN.md` | the plan of record (v0.12, 2026-11-29): scope, the gap, block diagram, agent table, inputs and outputs, the hard parts (section 7.6: the modelling choices and the basis check), build order (section 8), the first thirteen decisions, the change list of 2026-11-11 (section 9.4), the change list of 2026-11-26 (section 9.5), decision 14 (section 9.6), decisions 15 and 16 (section 9.7), the restored COBYQA backbone and the M3 pipeline split (decisions 17 and 18, section 9.8), an arranged copy of a saved case for reading and block diagrams with one box per unit (decisions 19 and 20, section 9.9), and the evidence |
| `docs/optimization/MANIFEST_SCHEMAS.md` | the data contracts (v0.11): design basis, specification manifest, variables, spec edits, optimizer configuration, gate record, ledger row, Pareto point, knowledge-base rows, the settings workbook (section 10), the question and answer files, the run folder with its stored stages and the search identity (section 12), and `modelling_register.json` and the basis check (section 13) |
| `docs/optimization/HYSYS_COM_OPTIMIZATION_FACTS.md` | what probes 1–9 (2026-10-29), probe 10 (2026-11-12), probes 11 and 12 (2026-11-13) and probe 13 (2026-11-26) verified live on HYSYS V11 for completing, specifying, solving, reading, failing and resetting a case through COM (2026-11-27: and probe 14, section 18, and probe 15, section 19; 2026-11-28: and probe 17, section 20, probe 18, section 21, and probe 19, section 22; and run 2, D0 on the fork's cs4 build, section 23; 2026-11-29: and probe 16, the acceptance oracle on SRK with the two catalytic beds, section 24; 2026-11-30, D1's held reaction-law read on the completed case in Run 3, section 25); section 15 records the review of 2026-11-26 (document, source and desk work, no HYSYS run), and section 17 the check of Turton's 4th edition; the companion of `docs/HYSYS_COM_FACTS.md` |
| `docs/optimization/M1_GUI_CHECK.md` | the check sheet for the manual GUI check of the two M1 afternoons (the cs4 oracle and the cs5 absorber), with the values the probes recorded, the modelling choices to judge and its review record (the check of 2026-11-15 and the decisions of 2026-11-26) |
| `docs/optimization/PROPOSED_CHANGES_v0.6.md` | the change list of 2026-11-11 (A1–A18, B1–B10) with the argument for each item |
| `docs/optimization/PROPOSED_CHANGES_v0.8.md` | the change list of 2026-11-26 (W1–W17, the corrections of fact of its Part C and the points left open), approved by Haochen on that day |
| `docs/optimization/REFERENCE_LIST.md` | the reference list: the works behind plan section 10.2, checked entry by entry against registry and publisher records on 2026-11-25, and the sources of the HDA rate laws of cs4 with their read status (W12; decision 15 (1)) |
| `docs/optimization/agent_structure.svg` | the block diagram (plan v0.12) |
| `docs/optimization/desk_checks_2026-11-26/` | scripts and outputs of the desk calculations of the review of 2026-11-26 (the reactor and column numbers of W10 and W12 to W14 and the expected values of W17; in `turton_4th_edition_check/`, those of the book check and of the brief behind decision 15; no HYSYS run); records, not maintained code |
| `docs/optimization/M1_RUN_PLAN.md` | the run plan of probe 14 (the acceptance oracle at the basis of decision 15), of D0 on the real cs4 build and of D1's acceptance, proposed on 2026-11-27 for Haochen's approval; no run is made before he approves it (2026-11-27: run 1 approved with three amendments and run, stopped in its part 2; run 1a, probe 15, proposed, then approved, amended and run, ended by its deadline in the switch to SRK while a message box of HYSYS stood; 2026-11-28: run 1b, probe 17, decided by the orchestrator in auto mode under Haochen's delegation of 2026-11-27, for his confirmation, run, and stopped at the first step of its remedy for that box, section 2.3; run 1c, probe 18, the way past the box that Haochen chose that day, run, and stopped at its step 3.r101_set: the switch to SRK with no set listed returned, the set was re-created and its `AssociateFluidPackage` returned, and R-101's set did not read back, section 2.4; run 1d, probe 19, decided by the orchestrator in auto mode for Haochen's confirmation, run, and ended with exit code 0: the release after the re-creation returned, the law's reads came back after it, R-101's set did not, and the loop did not converge, R-101 converting no toluene, section 2.5; the oracle probe P16 is now run 1e; run 2, D0 on the fork's cs4 build, its entry written in auto mode for Haochen's confirmation, run that evening on the orchestrator's go-ahead and ended with exit code 0: D0 completed the case, section 3.1; run 3 on 2026-11-30 exited 9 at the held stoichiometry read, section 4.2) |
| `docs/optimization/archive_v0.5/` | the plan (v0.5), the schemas (v0.4), the figure and the old workspace readme as of 2026-11-09, cited by line ("P l.N", "S l.N") in the change list of 2026-11-11; they are records, so the paths inside them name the old workspace `C:\work\s2s_optimization` |
| `docs/optimization/archive_v0.7_proposal/` | the edits of 2026-11-15 to 17, not adopted (W1): the plan "v0.7", the schemas "v0.6", the facts file, the check sheet, the figure, the reference list and this README as they then stood, with `MODEL_ADEQUACY_POLICY.md`, `agent_structure.html`, `generate_architecture.py` and `architecture_figure.py`; records, kept byte for byte and listed in `archive_index.json` |
| `tools/hysys_probes/` | the nine probes of 2026-10-29, probe 10 of 2026-11-12, probes 11 and 12 of 2026-11-13, probe 13 of 2026-11-26, probe 14 of 2026-11-27 (stopped in its part 2), probe 15 (written on 2026-11-27 and, amended, run that night; its deadline ended it while a message box of HYSYS stood), probe 17 (written and run on 2026-11-28 as run 1b; it stopped at the first step of its remedy for that box; the number 16 is kept for the oracle probe, not yet written; 2026-11-29: written and run as run 1e, facts file section 24), probe 18 (written and run on 2026-11-28 as run 1c; it re-created the set on SRK after the switch and stopped when R-101's set did not read back), probe 19 (written and run on 2026-11-28 as run 1d; it made probe 18's sequence again and released the solver after it), the driver of run 2, `hysys_cs4_run2_d0.py` (written and run on 2026-11-28; D0 completed the fork's cs4 build) and `results/` (one JSONL log and one stdout log per run, and from probe 13 on a record JSON (probe 14's, probe 15's, probe 17's, probe 18's and probe 19's are named `_summary.json`, and probes 15, 17, 18 and 19 keep their stderr too; run 2's files are named `run2_<stamp>`, with a copy of D0's record); the saved `.hsc` cases are git-ignored, except `probe11_cs4_oracle.hsc`, the cs4 oracle of probe 11, which decision 15 (4) keeps unchanged as the record of the basis of W12 and the evidence of the register's alternatives; D1's acceptance target is now the oracle that probe 14 is to build (2026-11-29: probe 16 built it, `probe16_cs4_oracle.hsc`, git-ignored while its `.gitignore` exception waits for Haochen: facts file section 24)); kept byte-identical to the runs the facts rest on (probes 10, 11 and 12 as of their run 2; their run 1s ran earlier versions, not kept: probe 10's never wrote E′ and β′, and probes 11 and 12 were revised after a review of their first runs), so ruff skips this folder |
| `sketch2sim/optim/`, `tests/optim/` | the layer's code and its tests (no HYSYS, no API key needed) |

**Run 3 on 30 November 2026.** D1 exited 9 before the first solver release. After `EndBasisChange`, both reaction handles returned the correct toluene coefficient and three unreadable coefficients. The run produced no accepted base or comparison with the probe-16 oracle. HYSYS quit cleanly. Haochen approved the narrow offline change and stand-in tests for this held-read pattern. A successor HYSYS run needs its own authorization. [Run 3 result](docs/optimization/M1_RUN_PLAN.md#42-run-3-result-on-30-november-2026) · [Measured COM facts](docs/optimization/HYSYS_COM_OPTIMIZATION_FACTS.md#25-run-3-stopped-during-the-held-reaction-law-read-r3)

**COM registry update of 2026-11-30.** Nine verified entries from run 2 and probe 16 bring the total to 558 (342 verified, 91 negative and 125 from the type library). Probe 16 measured V-103's pressure-drop read after solver release. D1's immediate read-back of that pressure drop under the hold still awaits its first execution. Run 3 ended before it. [COM facts and registry](docs/optimization/HYSYS_COM_OPTIMIZATION_FACTS.md)

**Status.** The build order is M1, M2, M4, M3, M5, M6 (plan section 8). Done: the first action of M1 (2026-11-12): the documents and probes moved here, `sketch2sim/optim/`, the optional dependency group `optim`, the settings workbook template and its loader C0; probe 10 (2026-11-12): a kinetic PFR with the HDA rate law solved through COM, and its volume written with the solver held, then re-solved, so the reactor volume is a search variable (A2); the two afternoons in the GUI, run through COM on 2026-11-13 as probes 11 and 12 (check sheet `docs/optimization/M1_GUI_CHECK.md`): the fork's cs4 build completed and converged with both recycles at 75 % per-pass conversion, the probe-11 oracle, D1's acceptance target until decision 15 (4), with the condenser temperature as the column's third specification (A3); and the fork's cs5 build, whose absorber product meets `purity_min` (37 wt% formaldehyde, 0.2606 mol fraction) while the absorber water is at most about 69.47 kmol/h, at the drawn feed water and the conversions derived from the drawing (A1). Haochen reported his check of the saved cases in the GUI on 2026-11-15. The review of 2026-11-25 and 26 (documents, sources and desk calculations; no HYSYS run) led to the change list `docs/optimization/PROPOSED_CHANGES_v0.8.md` (W1 to W17), which Haochen approved on 2026-11-26 and which plan v0.8 and schemas v0.7 apply: one rules step, the basis check C3.1, with one new stop, stop (e); rule 8, the optimizer chooses the design and never the physics; the register of modelling choices, `modelling_register.json`, in the run folder; a typed kinetics record in the design basis; two tray-efficiency rows in the settings workbook, added on 2026-11-26 (`sizing.tray_efficiency_distillation`, `sizing.tray_efficiency_absorption`); the ten proposals of 2026-11-13, approved (W16); and for cs4, R-101 modelled as Turton's own non-catalytic alternative (section 23.5.1, where he judges it unattractive for the existing plant unless the catalyst is very costly), its volume and cost being results of that model, with Haochen's acceptance of a base case outside the range in which the rate law's lineage was measured (W12; its points 1 and 2 are superseded by decision 15 (1), plan section 9.7). Probe 13 (W17) ran on 2026-11-26 (facts file section 16): HYSYS solves its PFR in segments, and the write of `NumberOfSegments` works; T-101 converges at 29, 27 and 25 stages with the oracle's specifications, with L/D 1.44, 1.53 and 1.65 against Turton's 1.75 (1.19 at 42 stages), and at 27 to 29 stages its reboiler duty is within 2 % of his. Haochen answered four points on 2026-11-26, after the approval (plan section 9.5): the files he reviewed in the GUI are those the check sheet names; T-101 is re-based at 25 to 29 stages, the count fixed with the acceptance manifest of cs4 at M1; and the three renderings and the acceptance of W12, point 2, are confirmed. Turton's 4th edition was checked in the full text on 2026-11-26 (facts file section 17): the cited pages are confirmed, what the documents took from snippets is confirmed with a few corrections, and of the eleven findings that bear on decisions (plan section 9.5), decision 15 settles the four that the acceptance manifest of cs4 needs (below). Decisions 15 and 16, approved by Haochen on 2026-11-26 ("I approve 1-7", on the seven recommendations of the brief that followed the book check) and applied on 2026-11-27 (plan section 9.7; plan v0.10, schemas v0.9), were made without a HYSYS run. Decision 15 sets the basis of cs4: in the optimization model R-101 is Turton's catalytic reactor as his Problem 13.11 sets it up, two adiabatic packed beds with Quench Gas mixed in as a cold shot at the inlet of the second, each bed sized so that its exit reaches 655 °C, with that problem's rate law (decision 15 (1), which supersedes W12, points 1 and 2, the model of W12 staying as the register's alternative of the reactor type; by desk calculation the two beds need 41.0 m³, against the 41.5 m³ catalyst bed of Table 1.7); the workbook's tray efficiency of distillation becomes 0.6, shipped unflagged (decision 15 (2)); T-101 has 25 stages, with the feed at stage 12 (decision 15 (3)); D1's acceptance target is a new oracle that probe 14 is to build at this basis on a copy of the probe-11 oracle, which is kept unchanged (decision 15 (4)); the property package is SRK, with which Turton computed the results of his chapter 1 (decision 15 (5)); and V-103 flashes at 2.8 bar, as in Turton's simulation (decision 15 (6)). The problem's law cites no source and states no range, so C3.1 raises `basis_unknown` on it; the acceptance is read from Haochen's approval of point 1, which named it among its costs, and confirmed by him on 2026-11-27 as a question of its own. Nothing of decision 15 is verified until probe 14 runs (2026-11-27: probe 14 ran; see below). Decision 16 makes the rule of probe 13, failing closed, the start check of `HysysSession`: an `AspenHysys.exe` entry that `tasklist` lists with no thread is a process that has ended, which is logged and never touched, and the session refuses to start when any entry is running, when `tasklist` fails or when the thread count of a listed entry cannot be read. Built on 2026-11-27, with no HYSYS run: the reactor module of W10 (`sketch2sim/optim/reactor.py`), whose tests reproduce the desk results (198.85 m³ as 20 segments for the coded law, 201.58 m³ as plug flow, Problem 13.11's beds at 29.82 + 11.19 m³) and which never gives a metric, a bound, an optimum or a judgement on a law; `HysysSession` with the start check of decision 16 (`sketch2sim/optim/hysys/`; a process is known by its PID and its start time, so a kill reaches only the session's own process; deadlines, a watchdog on `Quit` and the restart limit of A9b), tested against a stand-in object model, its first live run probe 14's (facts file section 18), and the first live kill of its deadline probe 15's (section 19); and the registry of verified COM members, `sketch2sim/optim/hysys/hysys_com_facts.json` (456 entries extracted from the facts file and checked entry by entry; 463 after the rows of probe 14 of 2026-11-27, 466 after those of probe 15, 471 after those of probe 17 of 2026-11-28, 499 after those of probe 18, 511 after those of probe 19, 526 after those of run 2, under the token `R2`, 549 after those of probe 16: 333 verified, 91 negative, 125 from the type library), rendered into the facts file's appendix, with the check that the validator imports. An adversarial review of this code confirmed 37 findings by reproduction, all fixed and re-verified. The settings template ships the distillation tray efficiency at 0.6. Probe 14 (run 1 of the run plan `docs/optimization/M1_RUN_PLAN.md`, approved on 2026-11-27 with three amendments) ran that evening and stopped in its part 2, where the release of the solver after the switch to SRK did not return; what its parts 0 and 1 measured is the facts file's section 18, and no oracle exists yet. Probe 15 (run 1a, approved and, from its last check before the run, amended on 2026-11-27) repeated that switch the same night: the write of the package did not return while a message box of HYSYS stood (HYSYS ran with `Visible = False`), "The attached reaction set (HDA Set) is not supported for the selected property package; it will be detached.", and the session's deadline ended it at 120 s; nothing was saved (facts file section 19). Probe 17 (run 1b, decided by the orchestrator on 2026-11-28 in auto mode under Haochen's delegation, for his confirmation) tried a remedy on a fresh copy of the probe-11 oracle: inside a basis change with the solver held, `ReactionSets.Remove("HDA Set")` on the package's collection returned; after it the case's reaction sets read empty as well as the package's, and R-101's set read raised; the probe stopped there by its rule, before the switch, and saved nothing (facts file section 20; that the removal took the set off the package and deleted it from the case is inferred from reads made only after it). Probe 18 (run 1c, the way past the box that Haochen chose on 2026-11-28) made the same removal on another fresh copy, after which the case's reactions read empty too, and then switched the package to SRK and re-created the set: with no reaction set listed, the switch returned and read back "SRK" (the write, its read-back and two reads took 0.017 s; no monitor sample fell in it); HDA Set and its reaction HDA were re-created in probe 11's order, and the set's `AssociateFluidPackage` returned; after `EndBasisChange` the reaction's stoichiometry, read by name, read the sentinel −32767 and its six Arrhenius parameters raised, and R-101's set, written with the case's HDA Set (found by name), did not read back, where the probe stopped by its rule (exit code 7); nothing was saved (facts file section 21; that no box held the switch is inferred from its return, and whether the set is associated as a solve needs, and whether the reaction's reads and R-101's come back after a release or a solve, are untested; 2026-11-28, later still: run 1d tested whether those reads come back after a release: facts file section 22). Next in M1: the probe that builds the oracle (P16), whose recipe is proposed with probe 15's result (2026-11-28: Haochen chose the way past the box, a probe that re-creates the set on SRK after the switch: probe 18, run 1c, `M1_RUN_PLAN.md` section 2.4; P16 becomes run 1d (2026-11-28, later: run 1e; run 1d is probe 19, decided in auto mode for Haochen's confirmation: run plan section 2.5); 2026-11-28, later: of that section's lines, its result paragraph applies "3.r101_set refused or not reading back: R-101 does not take the new set this way; waits for Haochen" (its trigger, a read-back that failed, is met; whether R-101 took the set is not known: the write returned, and which call of each read-back raised is not separated: facts file section 21) and, for the law that differs after `EndBasisChange`, "P16 is not written before the record is read" (a line whose other conditions, every step passing, the release returning and step 4 converging, were not reached; the result paragraph applies it)); run 1d (probe 19, 2026-11-28, decided by the orchestrator in auto mode for Haochen's confirmation) made probe 18's sequence again and released the solver after it, and ended with exit code 0: the release returned in 28.96 s; the law's reads came back after it, through a lookup and through the build's handle alike; R-101's set still raised; T-101 did not converge and R-101 converted no toluene (facts file section 22; run plan section 2.5, whose lines "mixed answers" and "the loop reads unconverged" apply: how P16's part 2 is built waits for Haochen); run 2 (2026-11-28, `M1_RUN_PLAN.md` section 3.1) ran D0, the case completion, on HYSYS for the first time and ended with exit code 0: on a copy of the fork's cs4 build, the switch to SRK inside one basis change (the fork's package read no reaction set, and the switch returned with no box: inferred from its return, since no monitor sample fell in it), the structural hold with the two beds and the quench mixer, its release, the five utility tags, T-101 at 25 stages with its feed at stage 12 and its two inactive specifications, D0's own check of the completed inventory against its plan and the save all held, and HYSYS quit (facts file section 23); run 1e (probe 16, 2026-11-29, `M1_RUN_PLAN.md` section 2.6, on Haochen's decisions of 2026-11-28 and the orchestrator's go-ahead in auto mode) built the acceptance oracle and ended with exit code 0: after HDA Set's removal and the switch to SRK the catalytic set was built, and R-101 was replaced by two new PFRs whose set, written with the handle `ReactionSets.Add` returned, read back at every read; the first release on SRK returned in 1.18 s, and the beds reacted; the oracle `tools/hysys_probes/results/probe16_cs4_oracle.hsc` (conversion 0.784, beds of 31.04 and 12.43 m³, both exits at 655.0 °C, T-101 at 25 stages) was saved with its record and part 8's tolerance as D1's acceptance target (facts file section 24); the hand-written kinetics record and register of cs4 under decision 15, with the rules of C3.1 as their validator (W4 to W6); D0, D1, D1.1, the constraint catalogue and the validator. The probes:

| probe | what it established |
|---|---|
| `hysys_loop_probe.py` | 1: stream and unit specification, solve timing, failure signals, reopen |
| `hysys_column_rxn_probe.py` | 2: a converging column, specs, an infeasible spec, Reset, stage count, reaction sets, reactor, Adjust, utility tags, snapshot |
| `hysys_hda_loop_probe.py` | 3: an HDA-like recycle flowsheet as a black box (timing, no-purge failure, conversion change, Adjust) |
| `hysys_metric_reads_probe.py`, `hysys_metric_reads_probe2.py` | 4, 5: the read paths of the metrics engine (compressor and pump power, exchanger UA / duty / LMTD, air cooler, stream enthalpy flow, column internals), Recycle defaults, Adjust re-solves, the fired heater replaced by a heater with fuel accounting |
| `hysys_firedheater_effect_probe.py` | 6: whether an unsolved dynamic fired heater stops the rest of a case; the heater replacement; compressor efficiency re-solve |
| `hysys_spec_add_probe.py`, `hysys_spec_bind_probe.py`, `hysys_spec_draw_probe.py` | 7–9: recovery and purity column specs, moving a feed stage, inserting a Recycle into a wired loop, adding a component to a live package |
| `hysys_kinetic_pfr_probe.py` | 10: a kinetic PFR with the HDA rate law (A, E and A′ = 0 alone do not solve; E′ is needed even at A′ = 0; the probe writes all six Arrhenius parameters), the reactor volume written through the tube length with the solver held and re-solved (A2), exact scaling, bad volumes, the reversible side reaction; `--selftest` checks its constants without HYSYS |
| `hysys_cs4_oracle.py` | 11: the fork's cs4 build completed (benzene added, five unused components removed, the fired heater and the reactor substituted, a vapour outlet on V-101, two recycles, T-101 resized and its feed re-created), specified from Turton and converged with both recycles: the oracle `results/probe11_cs4_oracle.hsc`; the third specification of a partial condenser (A3); repeatability at two recycle settings; failed points timed as E1 runs them; recycle-closure orders |
| `hysys_cs5_absorber.py` | 12: the fork's cs5 build completed (NRTL, formaldehyde and the gases added, two conversion reactions, a liquid outlet on the reactor) and solved at the drawing's point; the absorber water and the other handles swept against `purity_min` (A1); the phase split of the absorber's gas feed; NRTL against two of Ullmann's VLE points |
| `hysys_cs4_segments_stages.py` | 13: on copies of the cs4 oracle, R-101's `NumberOfSegments` written (20, 40, 80) and the volume for 75 % at 40 and 80 segments; T-101 at 29, 27 and 25 stages with the oracle's specifications (HYSYS moves the feed in proportion on a resize); an `AspenHysys.exe` that tasklist lists with no thread is counted as ended |
| `hysys_cs4_acceptance_oracle.py` | 14 (run 1 of the run plan, 2026-11-27): SRK read back on a new package; the catalytic law of Turton's Problem 13.11 solved in a standalone PFR on both bases (on SRK the concentration basis matches the ideal-gas reactor module only with A × Zbar^−1.5); the copy of the cs4 oracle read as saved; stopped in part 2, where the release of the solver after the switch to SRK on the converged closed loop did not return, and the watchdog ended the run (facts file section 18) |
| `hysys_cs4_srk_switch_watch.py` | 15 (run 1a of the run plan, 2026-11-27, as amended): probe 14's part 2 repeated with T-101 capped at 1000 iterations and the recycles at 20, each call logged and bounded, the release under a deadline of 330 s, and a monitor of the HYSYS process's CPU time and windows outside COM (`M1_RUN_PLAN.md` section 2.2); the write of the package to SRK did not return while a message box of HYSYS said that the reaction set would be detached, and the session's deadline ended it, the first time its kill acted (facts file section 19) |
| `hysys_cs4_srk_remedy_watch.py` | 17 (run 1b of the run plan, 2026-11-28, decided by the orchestrator in auto mode for Haochen's confirmation): a remedy for probe 15's message box tried on a copy of the cs4 oracle, inside a basis change with the solver held (HDA Set off the package, the switch to SRK, HDA Set associated again), with probe 15's harness and every call of its steps under a deadline (`M1_RUN_PLAN.md` section 2.3); `ReactionSets.Remove("HDA Set")` on the package's collection returned, after it the case's reaction sets read empty as well as the package's (that the removal deleted the set is inferred: the reads came only after it), and the probe stopped before the switch (facts file section 20) |
| `hysys_cs4_srk_recreate_watch.py` | 18 (run 1c of the run plan, 2026-11-28, the way past probe 15's box that Haochen chose): on a copy of the cs4 oracle, inside one basis change with the solver held, `Remove("HDA Set")` on the package's collection, the package switched to SRK, and HDA Set and its kinetic reaction HDA re-created in probe 11's order and the set associated with the package; after `EndBasisChange`, R-101's set written through a fresh handle with the case's HDA Set (found by name); probe 17's harness with three changes from its review (a COM error raised outside the probe's guards ends the run as a stop, the windows are sampled at every stop, the inputs are checked before HYSYS starts), every call of its steps under a deadline (`M1_RUN_PLAN.md` section 2.4); the removal returned as in probe 17; with no reaction set listed the switch returned and read back "SRK", in 0.017 s with its reads (no monitor sample fell in it; that no box held it is inferred from its return), the set and the reaction were re-created and the set's `AssociateFluidPackage` returned, after `EndBasisChange` the reaction's stoichiometry, read by name, read the sentinel −32767 and its six Arrhenius parameters raised, and R-101's set did not read back after its write, where the probe stopped (facts file section 21) |
| `hysys_cs4_srk_release_watch.py` | 19 (run 1d of the run plan, 2026-11-28, decided by the orchestrator in auto mode for Haochen's confirmation): probe 18's sequence made again, its reads after `EndBasisChange` and R-101's read-back recorded instead of stopping the run, then the release and probe 14's sequence, each part under its own deadline (`M1_RUN_PLAN.md` section 2.5); the release returned in 28.96 s, the law's reads came back after it through a lookup and through the build's handle alike (the heat of reaction −41,952), R-101's set still raised, T-101 did not converge at its cap of 1000, RCY-2 read Unconverged (0), and R-101 converted no toluene (facts file section 22) |
| `hysys_cs4_run2_d0.py` | run 2 of the run plan (2026-11-28, its entry written in auto mode for Haochen's confirmation): the driver of D0, the case completion, on a copy of the fork's cs4 build (the input checks, the census, the copy into `runs/m1_cs4/fork/`, `HysysSession`, D0's twelve deadlines and a watchdog of 3100 s, probe 19's monitor, the end checks, and D0's record compared with the stand-in sample); exit code 0: D0 completed the case, its inventory equal to its plan, and HYSYS quit (facts file section 23) |
| `hysys_cs4_srk_beds_oracle.py` | 16 (run 1e of the run plan, 2026-11-29, on Haochen's decisions of 2026-11-28 and the orchestrator's go-ahead in auto mode): probe 14's acceptance oracle built on a copy of the cs4 oracle with probe 19's harness, part 5 merged into part 2 (`M1_RUN_PLAN.md` section 2.6); part 0 chose the concentration basis on SRK; in one basis change with the solver held, HDA Set removed, the package switched to SRK and the catalytic set and reaction built; R-101 removed and two new PFRs and a quench mixer built, each bed on the new set through the handle `ReactionSets.Add` returned, before the first release on SRK, which returned in 1.18 s; each bed read its set at every read and reacted; V-103 at 2.8 bar, T-101 at 25 stages and the beds tuned to 655 °C in the closed loop; the oracle `results/probe16_cs4_oracle.hsc` saved with its record and part 8's tolerance; exit code 0 (facts file section 24) |

Running a probe (HYSYS closed; `PROBE_VISIBLE=1` shows the HYSYS window, `PROBE_WATCHDOG=<seconds>` bounds the run):

```bash
.venv/Scripts/python.exe -X utf8 tools/hysys_probes/hysys_hda_loop_probe.py
```

**Settings workbook and the loader C0 (decision 13).** Every number a user may set (run inputs, cost basis, economic set values, utilities, prices, emission factors, reference carbon prices, sizing constants, cost correlations, optimizer settings) lives in one workbook, never in code. The template ships at `sketch2sim/optim/settings/optim_settings.xlsx` with sourced defaults (its `readme` sheet lists every key, its range and the values still to check against the books). Start a workbook from it, name the run in the `run` sheet (`run_name`, plus the production target, the product and, optionally, the purity) and check it:

```bash
python -m sketch2sim.optim.settings new my_run.xlsx
```

```bash
python -m sketch2sim.optim.settings check my_run.xlsx
```

C0 reads the workbook once with openpyxl and refuses, listing every cell problem at once, a formula cell, an Excel error value, a number shown through a percent or thousands-scaling format, text or a unit typed into a numeric cell, a number stored as text, a date in any locale's format where a number belongs, a merged or hidden row inside a Table, a hidden data sheet, a duplicate key (case and spaces ignored), a value outside a Table, an unknown or missing sheet, Table, column or key, and a blank `run_name` (decided 2026-11-12). It then validates ranges, units and relations with a pydantic model and lists blank required rows for the Knowledge Agent C1.1 (built at M3; until then fill them by hand). Every list in the frozen file has one canonical order, so sorting a Table in Excel changes nothing. For one invocation:

```bash
python -m sketch2sim.optim.settings run images/cs4.png my_run.xlsx
```

This resolves the run folder `runs/<run_name>/` (git-ignored), refuses an image or Descriptor text that differs from the one the folder recorded at first use, copies the workbook in and freezes `settings_resolved.json` with its sha256, then says which settings keys changed since the last frozen state and whether they start a new search. The folder holds `run_manifest.json`, the workbook copy, `settings_resolved.json`, every frozen state under `settings/<sha256>.json`, and (decided 2026-11-12) the fork's IR and `.hsc` themselves under `fork/logs` and `fork/outputs`; later stages add `llm/`, `base/<base key>/` and `search/<search id>/` (MANIFEST_SCHEMAS.md section 12).

The numeric toolchain of the later milestones (botorch, scipy's COBYQA, pymoo, moocore, SALib, plotly; M2 pins the versions) is the optional dependency group `optim`; C0 needs only the core dependencies:

```bash
pip install -e ".[optim]"
```

---

## Project structure

```text
.
├── run_workflow.ipynb                  # notebook entry point (PipelineConfig + run_pipeline)
├── requirements.txt / pyproject.toml   # dependencies, ruff, pytest; `pip install -e .`
├── images/                             # case-study sketches cs1–cs4
├── tools/hysys_discover_com_api.py     # HYSYS COM probe with read-back (Windows; re-run on a new HYSYS version)
├── tools/hysys_probes/                 # optimization layer: the probes (1–9 of 2026-10-29, 10 of 2026-11-12, 11 and 12 of 2026-11-13, 13 of 2026-11-26; 2026-11-28: and 14 and 15 of 2026-11-27, 17, 18 and 19 of 2026-11-28) and their results
├── tools/optim/                        # optimization layer: builder of the settings workbook template
├── docs/HYSYS_COM_FACTS.md             # COM facts verified on Aspen HYSYS V11 (2026-10-22), incl. negative results
├── docs/optimization/                  # optimization layer: plan, schemas, facts, M1 check sheet, change lists, reference list, figure, desk checks, archives
├── tests/                              # offline test-suite (fake LLM, fake COM); no API key needed
│   └── optim/                          # tests of the optimization layer
├── runs/                               # optimization runs, one folder per run_name (git-ignored)
└── sketch2sim/
    ├── config.py                       # models, decoding, timeouts (env-driven)
    ├── llm.py                          # the only module that talks to the OpenAI API
    ├── pipeline.py                     # the nine steps; CLI `python -m sketch2sim.pipeline`
    ├── agents/                         # descriptor, validator, extractor, basis, instantiation,
    │                                   # configuration, fixer, executor
    ├── mixing_points_normalizer.py, splitting_points_normalizer.py, coupling_normalizer.py,
    │   merge_simulation_scripts.py
    ├── utils/                          # orchestration, logging, unit-view helpers
    ├── RAG/                            # components_list.xlsx, mixture_recipes.txt, embedding cache
    ├── instructions/                   # hysys_template_base.py + the two instruction files
    └── optim/                          # optimization layer: run folder, economics helpers and
        └── settings/                   # the settings workbook template + loader C0
```

## Development

```bash
ruff check sketch2sim/ tests/ tools/ && ruff format --check sketch2sim/ tests/ tools/
pytest -q      # runs the whole pipeline on case study 1 with a fake model, and executes the generated script against a fake COM layer
```

## Status

Research/prototype workflow, ported to the OpenAI API. Steps 1–8 are exercised offline by the tests; Step 9 and the HYSYS COM type strings and member names were confirmed live on Aspen HYSYS V11 on 2026-10-22 (`docs/HYSYS_COM_FACTS.md`); re-run `tools/hysys_discover_com_api.py` before trusting them on another HYSYS version. The optimization layer is at milestone M1 ([Optimization layer](#optimization-layer-in-progress)).

## Case studies

The folder `case_studies` holds seven case studies of the optimization layer: `cs4`, the development case, from the parent project's drawing, and `Test1` to `Test6`, with the script that runs one of them and the script that shows where the runs stand. A case runs from its drawing, its settings workbook and its answer sheet to an accepted base case, and then to a search with a front and a report.

In a new PowerShell window, in the clone's top folder, first print the two command lines (this starts nothing):

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File case_studies\run_case_study.ps1 -Case cs4 -PrintOnly
```

Then start the run with the same line without `-PrintOnly`.

Before the first run you need: Windows, Aspen HYSYS V11, Python 3.13, the clone's `.venv`, a key file `.env`, and the protected file `tools/hysys_probes/results/probe16_cs4_oracle.hsc`, which git does not hold and which you copy by hand. Use a git clone, not a zip. Clone into a short folder, as in `C:\s2s`. A long path can break a run on Windows.

See [case_studies/README.md](case_studies/README.md) for the steps, the files of a case, what the window shows and where the results go.
