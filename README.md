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
| `S2S_DESCRIPTOR_MODEL`, `S2S_EXTRACTOR_MODEL` | vision models for Steps 1 and 3 | `gpt-6-astra` |
| `S2S_DESCRIPTION_VALIDATOR_MODEL` | Step 2 | `gpt-6-astra` |
| `S2S_BASIS_MODEL`, `S2S_INSTANTIATION_MODEL` | code agents (simpler) | `gpt-6-astra` |
| `S2S_CONFIGURATION_MODEL`, `S2S_FIXER_MODEL` | code agents (harder) | `gpt-6-astra` |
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
| Descriptor | Gemini 3 Flash (Ollama cloud) | `gpt-6-astra` |
| Description Validator | Qwen3-VL 8B (local) | `gpt-6-astra` |
| Extractor | Gemini 3 Flash (Ollama cloud) | `gpt-6-astra` |
| Basis / Instantiation | Qwen2.5-Coder 7B (local) | `gpt-6-astra` |
| Configuration / Fixer | Qwen3-Coder 30B (local) | `gpt-6-astra` |
| RAG embeddings | all-MiniLM-L6-v2 (local) | `text-embedding-3-small` |

Decoding follows the paper where the API allows it (temperature 0, seed 42 in Chat Completions mode). Reasoning models accept sampling parameters only with reasoning effort `none`, so with the default effort (`max`) the temperature is not sent. The effort is the top of the API's ladder; if a model rejects a level, the call is retried one level lower (`max` → `xhigh` → `high` → …), the accepted level is remembered for that model, and the change is recorded in `logs/llm_calls.jsonl`, as is any other parameter a model rejects, so every run stays auditable. The `gpt-6-astra` id was current in October 2026 (openai SDK 3.35); check the OpenAI model page when a model is retired and override with the `S2S_*_MODEL` variables.

---

## Optimization layer (in progress)

A simulator-in-the-loop, multi-objective optimization layer is being built on top of the pipeline (final-year project, Imperial College London; the brief is Dr A. del Rio Chanona's project 24). It starts from the `.hsc` that Step 9 saves, completes, specifies and converges the case, and searches the design with Aspen HYSYS deciding every number: *the LLM proposes, deterministic code validates, the simulator decides*. It tracks CapEx, OpEx, energy, CO2e per tonne of product and product purity; the optimizer drives on CapEx, OpEx and CO2e per tonne, and a run delivers a Pareto set with a saved `.hsc` and a results record per point, plus one recommended case. The fork's nine steps stay as they are: the layer is the sub-package `sketch2sim/optim/` and, from M3, new one-node agents in `sketch2sim/agents/`.

| path | what it is |
|---|---|
| `docs/optimization/AGENT_STRUCTURE_PLAN.md` | the plan of record (v0.8, 2026-11-26): scope, the gap, block diagram, agent table, inputs and outputs, the hard parts (section 7.6: the modelling choices and the basis check), build order (section 8), the thirteen decisions, the change list of 2026-11-11 (section 9.4) and the change list of 2026-11-26 (section 9.5), evidence |
| `docs/optimization/MANIFEST_SCHEMAS.md` | the data contracts (v0.7): design basis, specification manifest, variables, spec edits, optimizer configuration, gate record, ledger row, Pareto point, knowledge-base rows, the settings workbook (section 10), the question and answer files, the run folder with its stored stages and the search identity (section 12), and `modelling_register.json` and the basis check (section 13) |
| `docs/optimization/HYSYS_COM_OPTIMIZATION_FACTS.md` | what probes 1–9 (2026-10-29), probe 10 (2026-11-12), probes 11 and 12 (2026-11-13) and probe 13 (2026-11-26) verified live on HYSYS V11 for completing, specifying, solving, reading, failing and resetting a case through COM; section 15 records the review of 2026-11-26 (document, source and desk work, no HYSYS run); the companion of `docs/HYSYS_COM_FACTS.md` |
| `docs/optimization/M1_GUI_CHECK.md` | the check sheet for the manual GUI check of the two M1 afternoons (the cs4 oracle and the cs5 absorber), with the values the probes recorded, the modelling choices to judge and its review record (the check of 2026-11-15 and the decisions of 2026-11-26) |
| `docs/optimization/PROPOSED_CHANGES_v0.6.md` | the change list of 2026-11-11 (A1–A18, B1–B10) with the argument for each item |
| `docs/optimization/PROPOSED_CHANGES_v0.8.md` | the change list of 2026-11-26 (W1–W17, the corrections of fact of its Part C and the points left open), approved by Haochen on that day |
| `docs/optimization/REFERENCE_LIST.md` | the reference list: the works behind plan section 10.2, checked entry by entry against registry and publisher records on 2026-11-25, and the sources of the cs4 rate law with their read status (W12) |
| `docs/optimization/agent_structure.svg` | the block diagram (v0.8) |
| `docs/optimization/desk_checks_2026-11-26/` | scripts and outputs of the desk calculations of the review of 2026-11-26 (the reactor and column numbers of W10 and W12 to W14 and the expected values of W17; in `turton_4th_edition_check/`, those of the book check; no HYSYS run); records, not maintained code |
| `docs/optimization/archive_v0.5/` | the plan (v0.5), the schemas (v0.4), the figure and the old workspace readme as of 2026-11-09, cited by line ("P l.N", "S l.N") in the change list of 2026-11-11; they are records, so the paths inside them name the old workspace `C:\work\s2s_optimization` |
| `docs/optimization/archive_v0.7_proposal/` | the edits of 2026-11-15 to 17, not adopted (W1): the plan "v0.7", the schemas "v0.6", the facts file, the check sheet, the figure, the reference list and this README as they then stood, with `MODEL_ADEQUACY_POLICY.md`, `agent_structure.html`, `generate_architecture.py` and `architecture_figure.py`; records, kept byte for byte and listed in `archive_index.json` |
| `tools/hysys_probes/` | the nine probes of 2026-10-29, probe 10 of 2026-11-12, probes 11 and 12 of 2026-11-13, probe 13 of 2026-11-26 and `results/` (one JSONL log and one stdout log per run; the saved `.hsc` cases are git-ignored, except `probe11_cs4_oracle.hsc`, the cs4 oracle that is D1's acceptance target); kept byte-identical to the runs the facts rest on (probes 10, 11 and 12 as of their run 2; their run 1s ran earlier versions, not kept: probe 10's never wrote E′ and β′, and probes 11 and 12 were revised after a review of their first runs), so ruff skips this folder |
| `sketch2sim/optim/`, `tests/optim/` | the layer's code and its tests (no HYSYS, no API key needed) |

**Status.** The build order is M1, M2, M4, M3, M5, M6 (plan section 8). Done: the first action of M1 (2026-11-12): the documents and probes moved here, `sketch2sim/optim/`, the optional dependency group `optim`, the settings workbook template and its loader C0; probe 10 (2026-11-12): a kinetic PFR with the HDA rate law solved through COM, and its volume written with the solver held, then re-solved, so the reactor volume is a search variable (A2); the two afternoons in the GUI, run through COM on 2026-11-13 as probes 11 and 12 (check sheet `docs/optimization/M1_GUI_CHECK.md`): the fork's cs4 build completed and converged with both recycles at 75 % per-pass conversion, the oracle that is D1's acceptance target, with the condenser temperature as the column's third specification (A3); and the fork's cs5 build, whose absorber product meets `purity_min` (37 wt% formaldehyde, 0.2606 mol fraction) while the absorber water is at most about 69.47 kmol/h, at the drawn feed water and the conversions derived from the drawing (A1). Haochen reported his check of the saved cases in the GUI on 2026-11-15. The review of 2026-11-25 and 26 (documents, sources and desk calculations; no HYSYS run) led to the change list `docs/optimization/PROPOSED_CHANGES_v0.8.md` (W1 to W17), which Haochen approved on 2026-11-26 and which plan v0.8 and schemas v0.7 apply: one rules step, the basis check C3.1, with one new stop, stop (e); rule 8, the optimizer chooses the design and never the physics; the register of modelling choices, `modelling_register.json`, in the run folder; a typed kinetics record in the design basis; two tray-efficiency rows in the settings workbook, added on 2026-11-26 (`sizing.tray_efficiency_distillation`, `sizing.tray_efficiency_absorption`); the ten proposals of 2026-11-13, approved (W16); and for cs4, R-101 modelled as Turton's own non-catalytic alternative (section 23.5.1, where he judges it unattractive for the existing plant), its volume and cost being results of that model, with Haochen's acceptance of a base case outside the range in which the rate law's lineage was measured (W12). Probe 13 (W17) ran on 2026-11-26 (facts file section 16): HYSYS solves its PFR in segments, and the write of `NumberOfSegments` works; T-101 converges at 29, 27 and 25 stages with the oracle's specifications, with L/D 1.44, 1.53 and 1.65 against Turton's 1.75 (1.19 at 42 stages), and at 27 to 29 stages its reboiler duty is within 2 % of his. Next in M1: the hand-written kinetics record and register of cs4, with the rules of C3.1 as their validator (W4 to W6); the reactor module (W10); `HysysSession`, D0, D1, D1.1, the constraint catalogue and the validator. Haochen answered four points on 2026-11-26, after the approval (plan section 9.5): the files he reviewed in the GUI are those the check sheet names; T-101 is re-based at 25 to 29 stages, the count fixed with the acceptance manifest of cs4 at M1; and the three renderings and the acceptance of W12, point 2, are confirmed. Turton's 4th edition was checked in the full text on 2026-11-26 (facts file section 17): the cited pages are confirmed, what the documents took from snippets is confirmed with a few corrections, and eleven findings that bear on decisions wait for Haochen (plan section 9.5). The probes:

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
├── tools/hysys_probes/                 # optimization layer: the probes (1–9 of 2026-10-29, 10 of 2026-11-12, 11 and 12 of 2026-11-13, 13 of 2026-11-26) and their results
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
