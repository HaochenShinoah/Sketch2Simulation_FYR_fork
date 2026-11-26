"""Generate the offline HTML guide and SVG from shared embedded content.

From the repository: python tools/optim/generate_architecture.py
For a preview elsewhere: add --output-dir PATH. No third-party packages needed.
"""

import argparse
import json
from pathlib import Path

from architecture_figure import FIGURE_NODE_IDS, render_figure

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--output-dir", type=Path)
args = parser.parse_args()
OUT = args.output_dir or Path(__file__).resolve().parents[2] / "docs" / "optimization"
OUT.mkdir(parents=True, exist_ok=True)
cards = []


def add(
    id,
    title,
    kind,
    status,
    purpose,
    inputs,
    outputs,
    how,
    example,
    limits,
    related=(),
    source="Plan §5",
):
    cards.append(
        {
            "id": id,
            "title": title,
            "kind": kind,
            "status": status,
            "purpose": purpose,
            "inputs": inputs,
            "outputs": outputs,
            "how": how,
            "example": example,
            "limits": limits,
            "related": list(related),
            "source": source,
        }
    )


add(
    "U1",
    "Process sketch",
    "input",
    "Existing input",
    "Describe the process the system should build.",
    "An image of the flowsheet, its equipment, streams and any written values.",
    "A shared image for the existing pipeline and C1.",
    "The diagram supplies topology and some operating data. Missing data remain explicit until a sourced value or a typed user answer resolves them.",
    "An HDA sketch shows a toluene feed, hydrogen recycle, reactor and benzene column.",
    "An unreadable label or missing reaction law is not permission to invent a number.",
    ["A", "C1"],
)
add(
    "U2",
    "Settings workbook",
    "input",
    "Core template built · assurance extension planned M1",
    "Keep user-set numbers and operating policy in one place.",
    "Run name, target, purity, cost basis, utilities, prices, emissions, optimizer settings; planned assurance policy.",
    "Validated and frozen settings through C0.",
    "Users supply an .xlsx at invocation start. Required policy values are owner decisions; the Knowledge Agent cannot invent them. The model_assurance section is approved design, not implemented in the current template.",
    "Set benzene purity as a mole fraction and name the permitted model use and check budget.",
    "A run has no interactive approval pause. Missing essential values produce questions and end the run.",
    ["C0", "D13"],
)
add(
    "U3",
    "Typed answers",
    "input",
    "Contract planned",
    "Resume a stopped problem with traceable answers.",
    "A filled questions.json, saved as answers.json and named in the workbook.",
    "Code-applied values at typed targets with user provenance.",
    "Deterministic code checks target identity, type and units and applies answers after relevant agent passes. LLMs never receive the answers file directly.",
    "Resolve whether a drawn vessel has a vent or provide a supported source for a rate law.",
    "An answer cannot directly set an adequacy pass or waive contradictory evidence into a pass.",
    ["Q", "C1", "C2", "D13"],
)
add(
    "A",
    "Existing sketch-to-case pipeline",
    "llm",
    "Built upstream pipeline · unchanged",
    "Turn a process image into a connected HYSYS case and its intermediate representation.",
    "Process sketch; component knowledge and code-generation instructions.",
    "Built .hsc, structured IR, topology map and execution logs.",
    "A1 describes; A1.1 checks; A2 extracts; A3 normalizes; B1 chooses basis; B2 creates objects; B3 connects; B4 runs generated code; B4.1 repairs runtime failures. Open the individual steps below for their roles.",
    "Translate the drawn HDA reactor and separator connections into HYSYS operations and streams.",
    "A built and connected case is not necessarily specified, converged, costed or adequate for an engineering claim. The new layer starts at this saved-case boundary.",
    ["A1", "A11", "A2", "A3", "B1", "B2", "B3", "B4", "B41", "HSC"],
    "Plan §§2–3",
)
for id, title, purpose, how in [
    (
        "A1",
        "Descriptor",
        "Read the sketch as a process description.",
        "A vision LLM describes equipment, streams and annotations; later extraction uses this description and the image.",
    ),
    (
        "A11",
        "Description Validator",
        "Check the initial description against the image.",
        "The validation pass identifies missing or inconsistent descriptions before structured extraction.",
    ),
    (
        "A2",
        "Extractor",
        "Create a structured inventory and topology.",
        "An LLM outputs units, feed streams, intermediate streams and products in a machine-readable representation.",
    ),
    (
        "A3",
        "Normalization",
        "Make extracted connectivity consistent with implementation conventions.",
        "Deterministic normalizers handle mixing, coupled column equipment and splitting before object creation.",
    ),
    (
        "B1",
        "Basis Agent",
        "Generate the thermodynamic basis and component setup.",
        "Uses retrieved component knowledge and the existing template to create basis code.",
    ),
    (
        "B2",
        "Instantiation Agent",
        "Create unit operations and streams.",
        "Generates calls using verified HYSYS type strings and the structured equipment inventory.",
    ),
    (
        "B3",
        "Configuration Agent",
        "Connect the instantiated objects.",
        "Generates stream-to-port connections from the normalized topology and unit view.",
    ),
    (
        "B4",
        "Executor",
        "Run and inspect the generated script.",
        "Deterministic process execution captures runtime outputs and structural connection checks.",
    ),
    (
        "B41",
        "Runtime Fixer",
        "Repair generated-code execution failures.",
        "Receives a runtime issue packet, proposes code repairs, and retries within the existing pipeline's bounds.",
    ),
]:
    add(
        id,
        title,
        "rules" if id in ("A3", "B4") else "llm",
        "Built upstream · unchanged",
        purpose,
        "Previous pipeline stage, image/IR or generated script as appropriate.",
        "The next intermediate artifact or built case.",
        how,
        "On HDA, retain the benzene-column feed and product connections through generation.",
        "These stages establish a built flowsheet; they do not certify physical-model adequacy. This extension leaves their existing files unchanged.",
        ["A", "HSC"],
        "Plan §§2–3; pipeline.py",
    )
add(
    "HSC",
    "Built case + topology",
    "store",
    "Existing build artifacts",
    "Provide a stable boundary between topology generation and optimization.",
    "Saved case, IR and topology JSON from the existing pipeline.",
    "The input case and name map consumed by C1/C2/D0.",
    "A run folder keeps the build under fork/logs and fork/outputs. Hashes identify the exact inputs used.",
    "The archived cs4 toluene-hydrodealkylation build enters D0.",
    "The starting case may contain missing components, unsolved equipment or unsuitable simulation blocks.",
    ["D0", "C1", "C2"],
)
add(
    "C0",
    "Settings Loader",
    "rules",
    "Built M1 · model_assurance not yet implemented",
    "Reject ambiguous input before paying for a simulator solve.",
    "Workbook, image and recorded descriptor text.",
    "settings_resolved.json, workbook copy, run identity and input hashes.",
    "Reads Excel Tables, rejects unsafe cell formats/formulas and wrong units, validates relationships, accepts sourced C1.1 fills, then freezes a canonical settings hash. Reports whether changed settings require a new search.",
    "Refuse a purity stored as a formatted percentage where a decimal mole fraction is required.",
    "This loader does not launch optimization. Blank required rows await C1.1 or user input; a blank run name is rejected. New assurance policy support remains planned.",
    ["U2", "C11", "CACHE"],
    "Plan §5; settings/loader.py; schemas §§10,12–13",
)
add(
    "C1",
    "Design-Basis Extractor",
    "llm",
    "Planned M3",
    "Transcribe what the drawing and workbook actually specify.",
    "Image, descriptor, IR, selected run/utility settings.",
    "design_basis.json with feeds, reactions, products and provenance.",
    "Binds a number to an identified stream or unit, distinguishes drawing/workbook/missing values, and preserves physical equipment identity separately from the chosen simulation block.",
    "Record a labelled feed temperature without treating it as the reactor outlet temperature.",
    "Extraction cannot invent kinetics or resolve conflicting sources by confidence alone.",
    ["C11", "MB", "U3"],
)
add(
    "C11",
    "Knowledge Agent",
    "llm",
    "Planned M3",
    "Fill evidence gaps and assess whether a source applies to this process.",
    "Design basis, missing DoF entries, blank required rows, process context and curated knowledge.",
    "Sourced values and model-basis evidence, or questions.json.",
    "Uses notes, curated knowledge, literature and qualified textbook defaults in the stated order. Records source, units, year, assumptions, uncertainty and competing interpretations. Proposes bounded checks through the authorized router.",
    "Compare whether an HDA rate law's temperature and pressure range covers the proposed reactor domain.",
    "Repeated LLM agreement measures response stability, not physical uncertainty. It cannot invent assurance thresholds or approve new chemistry or transformations.",
    ["KB", "C2", "MB", "K1", "Q", "ASSURE"],
    "Plan §§5,7.4,7.6",
)
add(
    "KB",
    "Curated knowledge base",
    "store",
    "Planned M3",
    "Retrieve reusable engineering constraints and evidence.",
    "Versioned unit heuristics, chemistry/process cards and hard limits.",
    "Relevant sourced records for C1.1 and C3.",
    "Uses exact-key retrieval then embeddings; each entry retains source, class, confidence and notes. The run records the knowledge-base commit.",
    "Retrieve a reaction's stoichiometry and validity range rather than a vaguely similar chemistry.",
    "Updated by hand in version control, never silently learned from run answers; applicability must still be checked.",
    ["C11", "C3"],
)
add(
    "C2",
    "Specification Synthesizer",
    "llm",
    "Planned M3; manual manifest first",
    "Translate an engineering basis into a complete, permitted simulator specification.",
    "Design basis, built case/IR, DoF rules and sourced evidence.",
    "spec_manifest.json, completion instructions, DoF ledger and model_basis.json contributions.",
    "Allocates independent specifications, identifies tears and supported substitutions, and proposes checks when a handbook and the chosen representation disagree. Deterministic validators enforce structure, units, allowed COM handles and extensive-value rules.",
    "Start a partial condenser on reflux/rate specifications, then use purity, recovery and condenser temperature as the final specified set.",
    "No free topology redesign, unsupported component-splitter repair or objective-driven choice of favourable physics. Missing DoF evidence gets one bounded return to C1.1.",
    ["D0", "D1", "C11", "MB", "ASSURE"],
)
add(
    "D0",
    "Case completion",
    "rules",
    "Planned M1; probe evidence exists",
    "Make the built topology ready for a specified steady-state calculation.",
    "Built .hsc, topology name map and manifest completion block.",
    "Completed case, verified handle table and base-build artifacts.",
    "Checks ports and components; performs authorized component changes and substitutions; attaches energy streams and recycle tears; reads actual HYSYS names back. All COM goes through HysysSession.",
    "Add benzene and replace an unsuitable dynamic fired-heater block with the supported steady-state representation.",
    "Executed probe shortcuts are not automatic design approvals. A missing vent decision or unsupported transformation follows the preflight question path.",
    ["D1", "HY", "Q", "ASSET"],
)
add(
    "D1",
    "Specification writer",
    "rules",
    "Planned M1; converged oracle probe exists",
    "Apply a reproducible convergence protocol.",
    "Completed case and validated specification manifest.",
    "Specified case, object statuses and base.hsc when the build passes.",
    "Writes under solver hold except verified exceptions, reads every write back, solves open loop, activates units in sequence, converges columns on start-up specs, switches final specs and closes recycles last.",
    "Recreate the feed after a column stage-count change; then close the HDA recycles in the verified order.",
    "A COM call returning successfully does not prove that HYSYS applied the value. Never overwrite the regression oracle.",
    ["D11", "HY", "D12"],
)
add(
    "D11",
    "Convergence & plausibility gate",
    "rules",
    "Planned M1",
    "Distinguish failed calculations from measured process violations.",
    "Solved values, flags, manifest and, once available, the constraint catalogue.",
    "Stage-1 failure label or stage-2 signed slacks.",
    "Stage 1 checks convergence, unknown/sentinel values, mass balance, pinned specs and nonzero product. Stage 2 computes measurable margins on converged results. Base build uses stage 1 only; stage-2 slacks first appear on E1's base row.",
    "An unconverged column is a hidden failure; a converged reactor above its temperature limit has a measured negative slack.",
    "Model inadequacy is neither a solver failure nor a process slack; D1.3 handles it separately.",
    ["D13", "E1", "CLASSIFIER", "D12"],
)
add(
    "D12",
    "Spec Fixer",
    "llm",
    "Planned M3",
    "Diagnose base-case numerical failures within a bounded edit menu.",
    "Gate failure record, manifest, allowed edits and previous attempts.",
    "One typed spec_edit record, applied by deterministic code.",
    "Proposes an allowed spec/estimate/solver adjustment. Router validates and applies it, D1 rebuilds and D1.1 rechecks; at most three rounds, with previously attempted hashes refused.",
    "Suggest a supported column spec pair when the first pair fails to converge.",
    "Cannot invent a new process design or silently override typed user values. Exhausted rounds end with questions and a report.",
    ["D1", "D11", "Q", "G3"],
)
add(
    "BASE",
    "Gated base case",
    "store",
    "Planned M1 store; oracle exists",
    "Keep an immutable numerical starting point.",
    "D0–D1.2 completed build, gated manifest and edit history.",
    "base.hsc, base_case_id, gate record and reusable build artifacts.",
    "Inputs and code version identify a build. Reopening base.hsc gives verification and recovery a known starting state.",
    "Reconstruct the cs4 point from its manifest and compare with the preserved probe-11 oracle.",
    "A numerically gated base is not yet a domain-wide engineering qualification; D1.3 checks the declared use.",
    ["D13", "E1", "CACHE"],
)
add(
    "MB",
    "Model basis & evidence",
    "store",
    "Planned v0.7 · M1 manual / M3 agents",
    "Make modelling assumptions and claim scope inspectable.",
    "Sourced assumptions, physical assets, block mappings, intended use, validity ranges and policy hash.",
    "model_basis.json plus separately identified model-check and scenario records.",
    "Separates numerical implementation, calibration, handbook benchmarking and independent physical evidence. Records what each comparison can establish and where it applies.",
    "Distinguish several numerical reactor segments from several actual pressure vessels when costing and interpreting a handbook diagram.",
    "Scenario results do not enter the nominal training ledger or Pareto front. Agreement of two implementations using the same rate law is not independent experimental validation.",
    ["D13", "K1", "ASSET", "ASSURE"],
    "Plan §7.6; schemas §13; MODEL_ADEQUACY_POLICY.md",
)
add(
    "D13",
    "Model Adequacy Gate",
    "rules",
    "Planned v0.7 · M1 foundation / M4 recommendation",
    "Check whether the declared evidence procedure supports the intended claim.",
    "Model basis, owner-defined policy, passed base, actual C3 domain, recommendation candidates and evidence.",
    "qualified, conditional or needs_evidence; scoped claim and separate assurance records.",
    "Runs three checkpoints: base before C3; actual search bounds/structure/scaling before optimization; proposed recommendations before delivery. Bounded checks run sequentially on copies, preserving nominal state. Conditional use requires initial authorization and no unresolved critical contradiction.",
    "A model may reproduce the oracle at one point yet lack evidence for a high-temperature reactor region proposed by C3.",
    "This is deterministic evidence checking, not a physical-truth judge. Essential evidence gaps stop with questions. Out-of-domain requests/results stay in an assurance journal, not as nominal rows or solver-failure labels.",
    ["K1", "MB", "C3", "E3", "F1", "F2", "Q", "ASSURE"],
    "Plan §§7.6,9.5; schemas §13",
)
add(
    "K1",
    "Python Reactor Checker",
    "rules",
    "Planned M1 foundation",
    "Independently implement supported reactor calculations as auxiliary evidence.",
    "Sourced kinetics with units/rate basis, geometry, conditions, thermal assumptions and bounded typed request.",
    "Profiles, numerical checks, comparisons and limitations with input/source/code hashes.",
    "Checks unit conversions and rate basis and integrates the supported reactor model. An independent thermal comparison must solve its own enthalpy balance with documented properties, not reuse a HYSYS temperature-versus-conversion slope. Compare fixed geometry and/or explicitly calibrated equal-performance sizing; label calibration separately.",
    "Integrate the same HDA PFR rate law in Python and compare conversion and temperature profile against HYSYS without changing the nominal case.",
    "Independent code is not independent physical evidence. Probe 10 reused a HYSYS temperature-versus-conversion slope; that is not an independent thermal check. Probe 11 tuned volume to 75% conversion; that is calibration. No COM, production mutation, new autonomous chemistry, optimizer costs or replacement of E2 metrics.",
    ["D13", "MB", "ASSET"],
    "Plan §7.6; schemas §13",
)
add(
    "C3",
    "Variable & Bounds Agent",
    "llm",
    "Planned M3; manual variables first",
    "Define admissible degrees of freedom after the base is numerically and evidentially checked.",
    "Gated manifest, D0 handle table, base values, design basis, KB and base adequacy assessment.",
    "variables.json with candidate handles, sourced bounds and catalogue constraints.",
    "Deterministic DoF rules generate candidate slots; the LLM fills permitted bounds and choices with sourced limits, not an unrestricted variable list. Rules validate handles and bounds, and code reads initial values from the gated case. D1.3 then assesses the actual proposed domain.",
    "Treat HDA reactor volume as a continuous variable while keeping column tray count in the controlled structural tier.",
    "No free-text constraint expressions; hard bounds are never relaxed. Base acceptance does not authorize arbitrary extrapolation.",
    ["D13", "E4", "MORRIS", "ASSET"],
)
add(
    "E4",
    "Search Strategist",
    "llm",
    "Planned M3; deterministic fallback first",
    "Configure two restricted search choices after screening.",
    "variables.json and screening rows.",
    "Kept variable subset and one log-scaling flag per variable.",
    "Interprets screening evidence once. Code fixes the algorithm order, phase budgets, objectives, constraints and warm starts. After three rejected outputs, deterministic defaults replace E4's choices and are saved.",
    "Keep six informative HDA variables and use a log coordinate for a positive variable spanning decades.",
    "Never proposes individual points, chooses an optimizer mode, changes a bound or sets the solve budget. Its benefit versus fixed configuration is an M6 experiment.",
    ["MORRIS", "E3", "LLM"],
)
add(
    "E3",
    "Numeric optimizer",
    "numeric",
    "Planned M2 backbone / M4 full engine",
    "Choose operating/design points that improve three competing objectives.",
    "Qualified domain, fixed configuration and authorized nominal ledger.",
    "One candidate x at a time: every candidate variable, in physical units, plus row origin.",
    "Fixed sequence: Morris → Sobol → five ε-constraint COBYQA runs → trust-region qLogNEHVI. All candidates remain model inputs; screened-out variables are held at manifest values. q=1 means one simulator evaluation at a time.",
    "Find designs trading larger separation capital against lower operating cost and CO2e per tonne of benzene.",
    "Does not use LLM-generated costs. Failed solves train only the hidden-feasibility classifier; uncertainty about physics stays in D1.3 records.",
    ["MORRIS", "SOBOL", "COBYQA", "GP", "CLASSIFIER", "QLOG", "TR", "HV", "E1"],
    "Plan §7.1",
)
add(
    "E1",
    "Evaluator",
    "rules",
    "Planned M2",
    "Turn a candidate into one traceable simulator evaluation.",
    "Candidate x, origin, qualified domain, base and frozen settings.",
    "Raw HYSYS results, flags, slacks, scale factor and one ledger row for each authorized nominal solved point.",
    "Check current domain authorization before cache reuse; then lookup; hold/write/read back; release and wait; stage-1 gate; read; exact scaling under audited assumptions; stage-2 slacks; metrics; append. Verification reopens base and saves the exact verified case.",
    "Evaluate a different separator pressure and reactor volume, then scale the computed product rate to the production target.",
    "Lookup hits cost no new row; retries stay within one row. No-product points cannot be scaled. Adequacy violations have separate records and must not contaminate the nominal ledger.",
    ["E2", "D11", "D13", "HY", "LED", "SCALE", "G1"],
)
add(
    "E2",
    "Metrics Engine",
    "rules",
    "Planned M2; CRF helpers only built",
    "Compute engineering objectives from HYSYS results and declared constants.",
    "Simulator duties, flows, compositions, loads and structural reads; frozen cost/utility/emissions settings.",
    "CapEx, annual variable OpEx, CO2e/t, energy, purity checks and derived reporting columns.",
    "Sizes and costs actual physical assets, consumes C2's declared energy_stream.utility assignments, and applies the specified eligibility checks, sourced cost correlations and emission factors. E2 never guesses a utility inside the metrics calculation. TAC and annualized capital are derived reporting values, never inner-loop objectives.",
    "Cost the scaled physical PFR volume and column shell/trays while charging utilities from the solved duties.",
    "A simulation block is not automatically a costed vessel. K1/scenario calculations cannot replace nominal HYSYS metrics; incomplete correlation constants remain a data gap.",
    ["SCALE", "ASSET", "F2", "E1"],
    "Plan §7.3",
)
add(
    "LED",
    "Evaluation ledger",
    "store",
    "Planned M2",
    "Preserve the evidence behind every nominal search result.",
    "Only E1 appends evaluations.jsonl.",
    "Search rows, separate check-row origins and exact lookup records.",
    "Search origins are base, screening, init, backbone and densify; these count toward solve_budget. Verify, eps_pair and drift_check rows are check rows: no training and no solve-budget count. Assurance/scenario events are in separate stores.",
    "Two requests for exactly the same point in the same search return the existing row instead of solving twice.",
    "Changed model/policy/domain opens a successor search; predecessor rows, models and front stay historical, not pooled. A budget in rows is not a wall-time or raw COM-call budget.",
    ["CACHE", "VERIFY", "E1", "E3"],
)
add(
    "F1",
    "Pareto Archive & Verifier",
    "rules",
    "Planned M4",
    "Deliver reproducible non-dominated numerical trade-offs.",
    "Nominal ledger, frozen reporting constants and repeatability tolerances.",
    "Verified ε-Pareto front, hypervolume history, flags and one saved .hsc per reported point.",
    "Selects candidate rows, requests cold-base verification through E1, then rebuilds the front using verified metrics/slacks until stable. Requests D1.3's recommendation checkpoint separately.",
    "A promising low-cost point leaves the reported front if it fails reproducibility or verified constraint slack is too negative.",
    "No LLM reviewer vetoes points. Plausibility flags alone remove none. Qualification controls recommendation claims while retaining numerical archive evidence; scenarios are not pooled.",
    ["VERIFY", "HV", "D13", "F2"],
)
add(
    "F2",
    "Trade-off Reporter",
    "llm",
    "Planned M4 plots/rules · M3 narrative",
    "Explain the computed trade-offs and the evidence limits.",
    "Verified archive, settings, chosen weights, numerical flags and separate adequacy/scenario records.",
    "Plots, tables, report and an adequately supported recommendation, or diagnostic report.",
    "Code computes pairwise fronts, parallel coordinates, knee/selection information, TAC and sensitivities. The LLM narrates cited table values; after three rejected outputs the report omits narrative.",
    "Explain how higher capital reduces utility demand, then separately state whether the reactor evidence supports the recommended conditions.",
    "Cannot invent numbers, hide failed verification or recommend outside authorized scope. No verified feasible result means a diagnostic report, not a fabricated front.",
    ["F1", "D13", "ASSURE", "LLM", "OUT"],
)
add(
    "G1",
    "Run Monitor",
    "rules",
    "Planned M2",
    "Detect process, timeout and hidden numerical failures.",
    "HYSYS process health, timing, convergence flags and read-back values.",
    "Failure labels and bounded process/reopen actions.",
    "Uses an absolute workbook timeout; a timeout gets one retry from reopened base. Three consecutive restarts without a completed solve end in error. Only the process started by the session can be terminated.",
    "Detect that HYSYS remains solving beyond the authorized evaluation timeout.",
    "Does not label an uncertain rate law as a crashed or unconverged solve; model evidence belongs to D1.3.",
    ["G2", "HY", "D13"],
)
add(
    "G2",
    "Recovery Ladder",
    "rules",
    "Planned M2",
    "Use cheap deterministic recovery before requesting diagnosis.",
    "Failed search evaluation, last converged state and recorded solver settings.",
    "Recovered requested point or a labelled failure with recovery history.",
    "Bounded order: re-solve → continuation with a smaller step → supported column reset/estimate/damping/algorithm actions → reopen base. Restore search settings after solver-setting changes.",
    "Use a halfway step toward a difficult recovery target before attempting the requested target again.",
    "No tolerance loosening, no ladder on check rows or no-product points; timeout already has its specific retry. Intermediate recovery steps do not become fabricated successful requested points.",
    ["G3", "E1", "COBYQA", "VERIFY"],
)
add(
    "G3",
    "Convergence Diagnoser",
    "llm",
    "Planned M5",
    "Propose a rare, bounded repair when numerical failures cluster.",
    "Failure cluster, settings, recovery history and prior spec edits.",
    "One allowed spec_edit applied by deterministic router, or questions.",
    "Closed menu includes non-hard bound edits, permitted spec/condenser changes, feed/stage count, purge and recycle estimates. A manifest edit rebuilds and re-gates the numerical base. A bound edit preserves numerical base identity but invalidates domain assurance and opens a successor search when the domain changes.",
    "Move an admissible feed stage after repeated column failures, then assess the changed model/domain before optimization restarts.",
    "No component-splitter substitution or unrestricted topology redesign. Successor searches do not pool predecessor rows/models/front and do not reset invocation assurance/edit/work caps. Detailed trigger/continuation limits remain M5 work.",
    ["D1", "D13", "CACHE", "Q", "LLM"],
    "Plan §§7.5–7.6,9.5; v0.7 supersedes A17 reuse",
)
add(
    "HY",
    "Aspen HYSYS / HysysSession",
    "simulator",
    "HYSYS available; production session planned M1",
    "Compute the nominal process physics through one controlled COM session.",
    "Verified read/write commands from authorized deterministic modules.",
    "Solved physical quantities, flags and saved cases.",
    "One process, one open case and sequential work; refuse a second running instance, record the owned PID, wait for quiescence, quit cleanly. COM is Windows' application automation interface.",
    "Write a pressure while held, release the solver and check both column and recycle convergence rather than assuming the call finished the calculation.",
    "NumberOfTrays and SaveAs have verified solver-state exceptions. K1 does not use COM. HYSYS solves the declared equations; physical adequacy needs separate evidence.",
    ["D1", "E1", "D13", "K1"],
)
add(
    "Q",
    "Questions + stopped-run report",
    "input",
    "Contract planned",
    "End cleanly when essential information or authorized action is missing.",
    "Missing datum/preflight/spec-repair/model-evidence/diagnoser stop.",
    "questions.json and report.md with typed targets and provenance.",
    "The run ends; it does not wait for a human mid-run. A later invocation supplies workbook changes or typed answers and reuses only still-valid artifacts.",
    "Ask for missing reactor thermal assumptions when a handbook comparison cannot distinguish heat removal from adiabatic operation.",
    "A question is not an approval bypass; answers cannot directly force an adequacy status.",
    ["U3", "D13", "CACHE"],
)
add(
    "OUT",
    "Verified result + scoped claim",
    "input",
    "Planned M4 / M6",
    "Deliver results that can be inspected and reproduced.",
    "Verified numerical front, separate model qualification and computed report.",
    "One .hsc and JSON record per front point, plots, recommended case when supported, or diagnostic report.",
    "State separately what converged, what reproduces, what matches a reference, and what evidence supports the declared engineering use.",
    "A benzene design can be numerically Pareto-optimal while its recommendation remains conditional on a named model-validity limitation.",
    "No supported recommendation is delivered with an essential unresolved adequacy gap; numerical archive evidence is retained.",
    ["F1", "F2", "D13"],
)


def algo(
    id, title, purpose, how, why, example, limits, llm, related=(), source="Plan §7.1"
):
    add(
        id,
        title,
        "algorithm",
        "Planned · fixed project design, not yet benchmark-proven",
        purpose,
        "Qualified search domain, declared settings and relevant nominal simulator records.",
        "The next documented search or verification decision.",
        how,
        example,
        limits,
        related,
        source,
    )
    cards[-1].update(why=why, llm=llm)


algo(
    "MORRIS",
    "01 · Morris screening",
    "Learn which candidate variables materially move the model's outputs before optimization.",
    "Turn one operating knob at a time and measure the resulting change in a model output per change in that knob. Repeat these small steps in different parts of the domain: r randomized trajectories; d candidates require r × (d + 1) points. μ* is the mean ABSOLUTE elementary effect. Normalize each metric's μ* by its range over converged screening points. Drop effects with failed endpoints, report surviving counts, and retain variables with fewer than half of r valid effects because the evidence cannot screen them out. Keep the important 6–8 variables; all candidate values remain in ledger/model inputs.",
    "Reduces the active search dimension while using a controlled simulator budget. Screening is separate from the initial space-filling design; it is not an optimizer itself.",
    "Seven HDA candidates with r=10 cost 80 planned screening rows. A purge fraction that strongly moves CO2e should not be dropped simply because it barely changes CapEx.",
    "Domain/step-dependent sensitivity is not causality or physical uncertainty. A small effect in this domain does not prove irrelevance elsewhere; failed endpoints can bias the surviving evidence.",
    "E4 may choose the permitted kept subset and log-scaling flags after seeing these rows. Code computes trajectories/effects and enforces the retention rules; LLMs do not manufacture sensitivity scores.",
    ["E4", "SOBOL", "GP"],
    "Plan §7.1 phase 0; SALib Morris documentation",
)
algo(
    "SOBOL",
    "02 · Sobol initial design",
    "Cover the retained operating domain before local optimization.",
    "Generate points that spread through the retained operating box with fewer clusters and empty gaps than ordinary random draws. This repeatable, seeded pattern is called a low-discrepancy Sobol sequence. Count = sobol_factor × (d + 1), with shipped factor 2. Dropped variables stay at their manifest values. At completion, freeze the hypervolume reference input and request ε/ε_g comparison pairs.",
    "Space-filling coverage supplies initial metric ranges, feasible points and failure labels beyond Morris' trajectories, using few expensive solves.",
    "Six kept HDA variables give 2 × (6 + 1) = 14 initial points, each setting temperatures, pressures, ratios and volume together.",
    "This is Sobol sampling, not Sobol sensitivity-index analysis. Sparse points cannot thoroughly cover a high-dimensional domain and may encounter solver failures.",
    "Numeric code chooses every point and the workbook supplies its count. E4 cannot replace the sequence or budget.",
    ["MORRIS", "COBYQA", "HV", "VERIFY"],
)
algo(
    "COBYQA",
    "03 · ε-constraint + COBYQA",
    "Build useful extremes and trade-offs before Bayesian densification.",
    "COBYQA means Constrained Optimization BY Quadratic Approximations: it fits small curved surfaces to nearby simulation results, then searches those surfaces for a better feasible point without needing HYSYS derivatives. Run five local subproblems: three normalized single-objective minima with a small augmentation of the other two objectives; then OpEx under a CapEx cap at the workbook fraction of its range (shipped 0.5); then OpEx under CapEx and CO2e caps placed in the largest front gap. COBYQA builds local quadratic models in a trust region and handles measurable constraints. Warm-start from the best eligible converged point for that subproblem, or the least-violating one if none is feasible.",
    "HYSYS through COM does not provide reliable optimizer gradients. Local derivative-free search can rapidly establish anchors; deliberate caps reach trade-offs beyond the unconstrained extremes. Its suitability and phase budgets must still be measured in the M2 harness.",
    "Ask how low OpEx can go if total module cost is capped. Five 30-call runs are illustrative workbook defaults; a cached starting point is still a COBYQA call but no new search row.",
    "Local search is not a global-optimality guarantee. An unrecoverable stage-1 failure ends that run through the callback: no fabricated giant penalty is fitted as a process cost. A capped run has no separate infeasible-cap early exit. These ε caps are not the verification tolerances.",
    "The algorithm, five subproblems, caps and warm-start rules are fixed by code and the plan; no LLM chooses individual points or redefines objectives.",
    ["QLOG", "VERIFY", "G2", "HV"],
    "Plan §7.1 phase 2; SciPy minimize(method='COBYQA')",
)
algo(
    "GP",
    "Gaussian-process surrogates",
    "Predict expensive simulator objectives and constraint slacks between observed points.",
    "A Gaussian process (GP) is a fitted response surface that predicts both an output and how uncertain that prediction is between tested designs. Use a separate GP for each of the three objectives and each measurable constraint margin. Fit on converged nominal search rows from all phases, including Morris, never on check rows. All candidates are inputs, normalized by the search's frozen effective bounds; outcomes are standardized. Predict a mean and uncertainty for an untried point.",
    "A probabilistic approximation makes exploration versus exploitation explicit when each HYSYS evaluation is expensive and the data budget is small.",
    "Predict that an untried separator pressure might reduce operating cost, but retain uncertainty because nearby pressures have few observations.",
    "Surrogate uncertainty is conditional on its data and statistical model. It does not measure whether the HYSYS rate law or thermodynamics represent reality. Failed solves are not assigned fake objective values; scenarios are never pooled.",
    "Python fits the GPs. E4's only influence is the permitted active subset/log coordinates; it does not adjust a GP's targets using narrative judgment.",
    ["CLASSIFIER", "QLOG", "D13"],
)
algo(
    "CLASSIFIER",
    "Hidden-feasibility classifier",
    "Learn where the numerical simulation is likely to return usable results.",
    "This is a learned success/failure map of the operating domain: it estimates whether a proposed calculation will return usable numerical results. One variational GP classifier, fitted to binary outcomes, learns the stage-1 labels from nominal search rows of every phase. Its probability multiplies expected hypervolume improvement, implemented by adding log P to the log-acquisition. Measurable process constraints are handled by separate slack GPs.",
    "Avoids wasting expensive solves in crash/non-convergence regions without corrupting cost regressors with artificial penalties. The classifier is always on in densification, not switched by a failure-rate threshold.",
    "Learn that a particular low-pressure/high-recovery column region frequently fails to converge.",
    "The plan's P(feasible | x) is hidden numerical feasibility only, not probability of process safety, outcome-constraint satisfaction or correct physics. Sparse/imbalanced labels can be poorly calibrated. It is not a random forest.",
    "Gates label outcomes and numeric code fits probabilities; the LLM cannot relabel a failure to improve the score.",
    ["D11", "GP", "QLOG", "D13"],
)
algo(
    "QLOG",
    "04 · qLogNEHVI densification",
    "Spend remaining solves where they may add useful Pareto trade-offs.",
    "For each possible next design, use the surrogate to imagine plausible cost/emission outcomes and estimate how much they would improve the current set of trade-offs. Hypervolume measures that improvement; average over predictive uncertainty rather than trusting one guessed output. NEHVI means noisy expected hypervolume improvement. Discount candidates likely to violate measured constraints or fail numerically; the hidden-success probability enters as log P in the log-space score. Select one point (q=1) inside the trust region, run HYSYS, and update the models from its real result.",
    "Balances improving known trade-offs with exploring uncertain ones across three objectives. The log-space acquisition addresses numerical pathologies of very small improvement values; it does NOT log-transform CapEx or OpEx.",
    "After locating a cheap-but-energy-intensive and an expensive-but-efficient design, sample a point likely to improve the gap between them.",
    "No global-optimum guarantee. Acquisition fitting/optimization itself costs wall time, so M2 times it and M6 compares equal wall time as well as solve rows. q=1 preserves one sequential HYSYS instance.",
    "Numeric code proposes points. E4 configures only its two allowed fields; F2 explains results afterward. Neither LLM steers individual acquisition requests.",
    ["TR", "GP", "CLASSIFIER", "HV", "BASELINES"],
    "Plan §7.1 phase 3; NEHVI and log-EI primary papers",
)
algo(
    "TR",
    "Trust-region adaptation",
    "Concentrate local Bayesian search in a tractable part of the domain while allowing restarts.",
    "A trust region is a temporary box around a promising design where the local surrogate is used to choose the next experiment; it is not a statement that the chemistry is trustworthy. Use one SCBO/TuRBO-style region centered on an eligible archive point with largest hypervolume contribution, or least total violation when no feasible point exists. Three consecutive successes expand it; max(4,d) failures shrink it. Success means first feasible point, sufficient relative hypervolume gain (>10^-3 or from zero), or reduced violation before feasibility. A lookup duplicate is failure/no progress. On collapse reset length/counters and select the centre again; retain current-search data.",
    "Local modelling helps when many points fail and a sparse global surrogate is difficult to optimize. The region adapts using measured progress instead of LLM intuition.",
    "Contract around a promising HDA temperature/recovery neighborhood after several unsuccessful steps, then restart when the region collapses.",
    "A restart does not certify a global result. No fixed collapse-count stop exists; collapse with no new ledger row does stop. It cannot cross hard bounds or the D1.3-qualified domain.",
    "All success tests, counters and center selection are deterministic. G3 may propose a permitted bound edit outside this inner loop, requiring domain reassessment and a successor identity.",
    ["QLOG", "G3", "HV", "CACHE"],
)
algo(
    "HV",
    "Hypervolume & stopping",
    "Measure numerical front progress with a fixed ruler.",
    "For minimization, hypervolume is the objective-space area/volume dominated by feasible designs relative to a fixed worse reference. Freeze that reference after base+Morris+Sobol (with the plan's converged-row fallback when few feasible rows exist). Stop on solve_budget, a phase-3-only plateau after hv_window feasible densify rows, or a collapse that writes no new row. Shipped plateau values are 1% over 30 feasible densify rows; they are settings, not guarantees.",
    "Rewards both improved values and spread across trade-offs. Freezing the reference prevents apparent progress caused simply by moving the measuring boundary.",
    "In two objectives, picture the area of a staircase below and left of a worse reference point; this project uses the analogous volume for three objectives.",
    "Budget exhaustion or a plateau means the run stopped under its rules, not that the global optimum was proved. Retries, check rows and model checks consume work even when not counted by solve_budget; report their cost separately.",
    "Code computes hypervolume and stopping. F2 can explain the curve but cannot declare convergence by prose or alter its thresholds.",
    ["F1", "VERIFY", "QLOG", "LED"],
    "Plan §§7.1–7.2",
)
algo(
    "VERIFY",
    "ε-Pareto verification & drift",
    "Avoid presenting a warm-start artifact as a reproducible optimum.",
    "After Sobol, compare nominal search points with cold-base reporting-tolerance solves (eps_pair); measure objective ε and constraint ε_g from 95th-percentile discrepancies. F1 requests verify rows through E1, recomputes the front using verified metrics/slacks until stable, and saves the very case used for each verified result. From phase 2, periodic cold-base drift checks at search tolerances can switch the remaining run to cold-per-evaluation.",
    "Recycle/column history and solver tolerances can shift results enough to create spurious dominance. A saved verified state connects each reported number to an inspectable file.",
    "A candidate near a condenser-utility constraint may be marked at_limit when verified slack is within ±ε_g; a slack below −ε_g leaves the reported front.",
    "These tolerances describe sampled numerical repeatability, not physical/model-form uncertainty or guaranteed statistical confidence. They are distinct from ε-constraint objective caps and cannot waive a physical-model contradiction. No ladder or model training on check rows.",
    "F1 is rules-only; no subjective LLM filter removes points. The reporter describes the computed flags. D1.3 independently qualifies claims.",
    ["F1", "E1", "D13", "COBYQA", "HV"],
    "Plan §§7.1–7.2, A16",
)
algo(
    "BASELINES",
    "NSGA-II & random baselines",
    "Test whether the chosen engine earns its complexity.",
    "NSGA-II (Non-dominated Sorting Genetic Algorithm II) maintains a group of candidate designs, combines and perturbs their variables, then keeps good trade-offs while preserving diversity; random search samples without a learned surrogate. M6 compares them against the fixed engine across multiple seeds at both equal new-search-row budget and equal wall time. Also compare E4's two-field configuration against its deterministic default.",
    "Generic population search and chance establish concrete reference performance; wall time includes acquisition overhead that an evaluation-only comparison can hide.",
    "Compare verified feasible hypervolume achieved on HDA and the second case after the same solve budget and time allowance.",
    "These are benchmark arms, not selectable production modes. Population methods can require many simulator calls; sparse outcomes should be reported honestly.",
    "The E4 ablation isolates the LLM's permitted contribution rather than attributing the entire numerical optimizer to an agent.",
    ["E4", "E3", "HV"],
    "Plan §8 M6",
)
algo(
    "SCALE",
    "Exact production scaling",
    "Compare candidate designs at the same product target.",
    "Solve at a reference feed and scale extensive outputs by target/product rate only when the manifest's extensivity audit permits it. Kinetic reactor volume is written at reference feed and costed as that volume × scale_factor; pressure-drop and thermal assumptions must satisfy the scaling contract. D1.3 checks the scaled domain too.",
    "Avoids an uncontrolled Adjust block repeatedly solving the plant while making the production basis explicit and auditable.",
    "A case producing half the required product implies twice the permitted extensive capacity, including physical reactor volume under the stated scaling assumptions.",
    "Not valid for arbitrary fixed absolute rates, UA, geometry-dependent pressure drop or unqualified scale regimes. Zero product has no scale factor. A scaling claim is a model assumption to audit, not a universal physical law.",
    "Validators and E1 perform scaling; C2 must supply permitted specifications. An LLM cannot declare unsupported scaling exact.",
    ["E1", "E2", "D13", "ASSET"],
)
algo(
    "ASSURE",
    "Model uncertainty vs search uncertainty",
    "Separate better solutions to a model from better evidence about the model.",
    "D1.3 assesses base, actual search domain and recommendations under a declared evidence policy. C1.1/C2 research sources and propose supported bounded checks; K1 and HYSYS-copy scenarios return separate evidence. Status is qualified, explicitly authorized conditional, or needs_evidence. Runtime domain exceedance is assurance stop (e), not a solver-failure label.",
    "An optimizer can exploit a modelling weakness. Explicit evidence scope prevents a numerical optimum being promoted into an unsupported engineering claim.",
    "A handbook's reactor volume differs: first compare feed basis, conversion, thermal assumptions, physical vessel count and calibration before claiming either model is wrong.",
    "Neither multi-LLM consensus nor agreement of two codes using one rate law proves physical validity. Scenario uncertainty never widens ε/ε_g or enters nominal GP training/Pareto pooling. Conditional claims need authorization and no unresolved critical contradiction.",
    "Research and interpretation stay in C1.1/C2; deterministic policy gates claims. No autonomous free-redesign 'risk agent' is added.",
    ["D13", "MB", "K1", "VERIFY", "GP"],
    "Plan §7.6; MODEL_ADEQUACY_POLICY.md",
)
algo(
    "ASSET",
    "Physical asset vs simulation block",
    "Avoid confusing numerical representation with equipment to be built and costed.",
    "The model basis maps physical assets to simulation blocks and supported transformations. A numerical segment is not automatically a separate vessel; an equilibrium stage is not automatically one physical tray. Geometry, stage efficiency, heat removal and quench assumptions need explicit evidence for the declared use.",
    "Different representations can match conversion while implying different capital, temperature limits and operability. The distinction prevents accidental double-counting and false handbook disagreement.",
    "A discretized PFR with several calculation segments may still represent one physical pressure vessel; a quench between actual reactors is a different physical arrangement.",
    "K1 may test supported interpretations but cannot authorize a new topology. E2 costs declared physical assets from nominal HYSYS results, with source-supported mappings.",
    "C1 preserves identity; C1.1 researches evidence; C2 proposes supported representations; validators and D1.3 enforce authority and limits.",
    ["C2", "D0", "E2", "K1", "D13"],
    "Plan §7.6; schemas §13",
)
algo(
    "CACHE",
    "Identity, reuse & successor searches",
    "Reuse work only while its meaning remains unchanged.",
    "Hash immutable stage inputs and record code/data provenance. A changed effective model, policy or search domain opens a successor search with inherited bound-edit prefix and frozen effective bounds. A bound-only edit keeps numerical base_case_id; a manifest edit rebuilds it. Predecessor rows, trained models and front stay historical, not pooled. Evidence-only requalification may reuse rows if model/policy/domain are unchanged.",
    "Prevents a result from one set of assumptions silently answering a different engineering question while retaining a complete audit trail.",
    "G3 narrows a non-hard temperature bound: reassess D1.3, start a successor identity and normalize coordinates within its new effective bounds.",
    "Successors do not reset invocation-level assurance/edit/work caps. Detailed bounded continuation is M5 work. A filename or model confidence alone is not a valid cache key.",
    "Code controls identity/invalidation. Accepted LLM artifacts are reused by declared input hashes, not repeatedly regenerated without a reason.",
    ["C0", "BASE", "G3", "LED", "D13"],
    "Plan §§6,7.6,9.5; schemas §§12–13",
)
algo(
    "LLM",
    "Where the LLM helps—and its limits",
    "Use language reasoning where evidence and structured proposals are needed.",
    "LLMs extract a basis, research sourced data, synthesize typed specifications, propose bounded fixes, choose E4's two configuration fields and explain computed tables. Deterministic validators check outputs; a rejected output is re-asked twice before the node's fixed fallback. The numeric optimizer chooses individual points and HYSYS supplies nominal physical quantities.",
    "Language reasoning can connect drawings, references and engineering conventions; strict contracts keep that reasoning from replacing numerical evidence.",
    "C1.1 notices different heat-removal assumptions in a handbook; C2 proposes a supported comparison, K1 computes it and D1.3 records what it establishes.",
    "No invented costs, unsourced rate constants, unrestricted topology changes, confidence-as-validation or subjective F1 filtering. The design uses gpt-6-astra at max through the existing LLM layer; the added production agents are still planned M3/M5.",
    "The project principle is: LLM proposes, deterministic code validates, simulator decides numerical outcomes; evidence policy limits the engineering claim.",
    ["C11", "C2", "E4", "F2", "G3", "D13"],
    "Plan §§3,5,7.6",
)

algo(
    "RECOMMEND",
    "Choosing a recommended design",
    "Turn a set of verified trade-offs into a transparent, preference-dependent recommendation.",
    "First retain the numerically verified front under the measured repeatability tolerances. Pareto comparison asks whether another feasible design is no worse in every objective and better in at least one. Normalize CapEx, OpEx and CO2e using the declared ideal/nadir ranges, so dollars do not overwhelm emissions just because the numbers are larger. A fixed achievement-scalarizing rule uses the workbook weights to select one compromise. Separately show the objective extremes, knee/high-trade-off points and the minimum-TAC (total annualized cost) design. D1.3 then checks what the selected candidates may support as engineering claims.",
    "A three-objective process has several reasonable compromises. An explicit rule makes the selection reproducible and keeps economic preferences separate from numerical search and evidence about chemistry.",
    "One benzene design may require more installed capital but save utility cost and CO2e. Changing the declared preference can select a different verified point. The minimum-TAC design can also change with interest rate and plant life even though the underlying three-objective front is unchanged.",
    "A knee is a useful summary, not a uniquely correct choice. Selection weights express preferences, not probabilities or scientific confidence. A new selection may need counted recommendation checks even when no nominal re-solve is required. The inner loop still uses unannualized CapEx, annual variable OpEx and CO2e/t; TAC is a reporting comparison.",
    "Code selects and calculates. F2's LLM explains computed tables and limitations; it cannot choose a favorite point by persuasive prose or replace the user's weights. Missing adequacy evidence prevents an unsupported recommendation.",
    ["F1", "F2", "HV", "VERIFY", "D13"],
    "Plan §§7.2,9.3; model-adequacy policy §3",
)
for card in cards:
    if card["id"] in ("F1", "F2"):
        card["related"].append("RECOMMEND")

PAGE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Sketch2Simulation · Architecture explorer</title>
<style>
:root{color-scheme:light;--ink:#203657;--muted:#526176;--line:#cbd4df;--teal:#237a70;--bg:#fff}
*{box-sizing:border-box}html{scroll-behavior:smooth}body{margin:0;font:15px/1.6 Arial,Helvetica,sans-serif;color:var(--ink);background:#fff}button,input{font:inherit}button,a{touch-action:manipulation}button{cursor:pointer}a{color:#244d7d}button:focus-visible,a:focus-visible,input:focus-visible,summary:focus-visible{outline:3px solid #927536;outline-offset:3px}
header{max-width:1840px;margin:auto;padding:25px 32px 19px;border-bottom:1px solid var(--line)}header .eyebrow{font-size:11px;letter-spacing:.16em;text-transform:uppercase;color:var(--muted)}h1{font-family:Georgia,'Times New Roman',serif;font-size:30px;font-weight:400;line-height:1.2;margin:8px 0}header p{margin:0;max-width:1100px;color:var(--muted);font-size:14px}.meta{display:flex;gap:20px;flex-wrap:wrap;margin-top:10px;font-size:12px;color:var(--muted)}.page-nav{display:flex;gap:24px;flex-wrap:wrap;margin-top:12px;font-size:13px}.page-nav a{text-decoration:none;border-bottom:1px solid #a7b5c6}
.shell{max-width:1840px;margin:auto;padding:20px 32px 30px;display:block}main{min-width:0}.intro{display:flex;justify-content:space-between;gap:20px;align-items:center;margin:0 0 12px}.intro h2{font-size:17px;margin:0;font-weight:600}.intro p{margin:3px 0 0;font-size:13px;color:var(--muted)}.downloads{display:flex;gap:9px;flex-shrink:0}.smallbtn,.controls button{border:1px solid #afbdce;background:#fff;color:var(--ink);padding:5px 12px;font-size:12px;border-radius:2px;text-decoration:none}.smallbtn:hover,.controls button:hover{background:#f1f4f8}.diagram-wrap{background:white;border:1px solid var(--line);overflow:hidden}.toolbar{padding:9px 13px;display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;border-bottom:1px solid var(--line);background:#f8fafc}.legend{display:flex;gap:17px;flex-wrap:wrap;font-size:12px;color:var(--muted)}.legend span:before{content:'';display:inline-block;width:20px;border-top:2px solid var(--color);vertical-align:middle;margin-right:6px}.legend .dashed:before{border-top-style:dashed}.controls{display:flex;align-items:center;gap:6px}.zoom-label{font-size:12px;min-width:42px;text-align:center}.diagram-scroll{overflow:auto;overscroll-behavior-x:contain}.diagram-scroll svg{display:block;width:100%;height:auto}.node{cursor:pointer;outline:none}.caption{padding:12px 18px;margin:0;border-top:1px solid var(--line);font-family:Georgia,'Times New Roman',serif;color:#24334a;font-size:15px;line-height:1.5}.figure-notes{font:12px/1.55 Arial,sans-serif;color:var(--muted);display:block;margin-top:4px}.status{margin:12px 0 24px;padding:9px 12px;border-left:3px solid #a3afbf;background:#f7f8fa;font-size:12px;color:#48566c}.status strong{color:#24334a}
.directory{margin:24px 0;border:1px solid var(--line)}.directory>summary{cursor:pointer;padding:12px 16px;font-size:16px;font-weight:600;background:#f4f6fa}.directory[open]>summary{border-bottom:1px solid var(--line)}aside{background:#fff;position:static;display:block}.searchbox{padding:15px 16px;display:grid;grid-template-columns:minmax(220px,1fr) auto;gap:7px 20px;border-bottom:1px solid var(--line)}label{font-weight:600;font-size:13px;grid-column:1}.searchbox input{grid-column:1;border:1px solid #a7b5c6;border-radius:2px;width:100%;padding:8px 11px;color:var(--ink);background:#fff}.filters{grid-column:2;grid-row:2;display:flex;gap:5px;flex-wrap:wrap;align-items:center}.filters button{border:1px solid var(--line);background:#fff;color:#344b6a;padding:6px 10px;font-size:12px;border-radius:2px}.filters button[aria-pressed=true]{color:#fff;background:#263f65;border-color:#263f65}#count{grid-column:1/-1;margin:0;color:var(--muted);font-size:12px}#index{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:0;max-height:350px;overflow:auto;padding:7px}.index-item{border:0;border-bottom:1px solid #edf0f4;background:#fff;text-align:left;color:var(--ink);padding:10px;display:block;width:100%;border-radius:0}.index-item:hover{background:#f2f5f9}.index-item small{display:block;color:var(--muted);font-size:11px}.index-item strong{font-size:13px;font-weight:600}
.section{margin-top:30px;scroll-margin-top:15px}.section h2{font-family:Georgia,'Times New Roman',serif;font-size:23px;font-weight:400;margin:0 0 8px}.section>p{font-size:14px;color:var(--muted);margin:0 0 15px}.algorithm-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:0;border-top:1px solid var(--line);border-left:1px solid var(--line)}.algorithm-card{background:#fff;text-align:left;border:0;border-right:1px solid var(--line);border-bottom:1px solid var(--line);border-radius:0;padding:17px 19px;color:var(--ink)}.algorithm-card:hover{background:#f5f7fa}.algorithm-card strong{display:block;font-size:15px;margin-bottom:5px}.algorithm-card span{display:block;color:var(--muted);font-size:13px;line-height:1.6}.algorithm-card em{display:block;color:#36567e;font-style:normal;font-size:12px;margin-top:10px}.principles{display:grid;grid-template-columns:repeat(3,1fr);gap:24px}.principles div{border-top:2px solid #91a4bc;padding:12px 0;font-size:14px}.principles strong{display:block;margin-bottom:6px;font-size:15px}.glossary{display:grid;grid-template-columns:repeat(4,1fr);gap:18px}.glossary div{border-top:1px solid var(--line);padding:11px 0;font-size:13px}.glossary b{display:block;color:#294b70;margin-bottom:4px}.sources{border-top:1px solid var(--line);padding-top:16px;font-size:13px}.sources ul{padding-left:18px;margin:7px 0}.sources a{overflow-wrap:anywhere}footer{font-size:12px;color:var(--muted);padding:25px 0 0}
dialog{border:1px solid #b5c1cf;padding:0;border-radius:3px;width:min(840px,calc(100vw - 32px));max-height:90dvh;color:var(--ink);box-shadow:0 14px 55px #10213a35;overflow:auto}dialog::backdrop{background:#20304775}.dialog-head{position:sticky;top:0;background:#f7f9fc;border-bottom:1px solid var(--line);padding:22px 28px 17px;z-index:2}.dialog-tag{font-size:11px;letter-spacing:.09em;color:#506581;text-transform:uppercase;padding-right:42px}.dialog-head h2{font-family:Georgia,'Times New Roman',serif;font-size:28px;font-weight:400;line-height:1.25;margin:7px 42px 10px 0}.close{position:absolute;right:17px;top:17px;border:1px solid #b5c1cf;width:32px;height:32px;border-radius:2px;background:white;font-size:22px;line-height:1}.badge{display:inline-block;color:#57667a;font-size:12px}.dialog-body{padding:23px 28px 29px}.purpose{font-size:18px!important;line-height:1.55;margin-bottom:20px!important}.io{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin:17px 0 23px}.io div{border-top:2px solid #a8b8ce;background:#f6f8fb;padding:12px 14px;font-size:14px}.dialog-body h3{font-size:13px;letter-spacing:.05em;color:#355371;margin:23px 0 7px;text-transform:uppercase}.dialog-body p{margin:0;font-size:15px;line-height:1.7}.dialog-body .limit{border-left:3px solid #9c6970;padding:12px 16px;background:#faf6f6;margin-top:22px}.limit h3{margin-top:0}.related{display:flex;flex-wrap:wrap;gap:7px;margin:12px 0}.related button{border:1px solid #bdcad9;background:#f7f9fc;color:#294b70;border-radius:2px;padding:6px 10px;font-size:13px}.detail-source{font-size:12px!important;color:var(--muted);margin-top:20px!important}#empty{padding:15px;font-size:13px;grid-column:1/-1}.sr-only{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0,0,0,0)}
@media(max-width:1000px){#index,.glossary{grid-template-columns:repeat(3,minmax(0,1fr))}.algorithm-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.shell{padding:16px 20px}header{padding:20px}.diagram-scroll svg{min-width:1000px}.legend{font-size:11px}}
@media(max-width:600px){header,.shell{padding:16px}h1{font-size:26px}.meta{gap:5px 15px}.intro{display:block}.downloads{margin-top:12px}.searchbox{display:block}.filters{margin-top:10px}#count{margin-top:9px}label{display:block;margin-bottom:7px}#index{grid-template-columns:1fr 1fr}.algorithm-grid,.principles,.glossary,.io{grid-template-columns:1fr}.dialog-head,.dialog-body{padding-left:20px;padding-right:20px}.dialog-head h2{font-size:25px}.toolbar{align-items:flex-start}.controls{width:100%}.caption{font-size:14px}}
@media(prefers-reduced-motion:reduce){*{scroll-behavior:auto!important;transition:none!important}}
@media print{@page{size:A3 landscape;margin:10mm}header,.intro,.toolbar,.status,.directory,.section,footer,dialog{display:none!important}.shell{padding:0;max-width:none}.diagram-wrap{border:0;overflow:visible}.diagram-scroll{overflow:visible}.diagram-scroll svg{width:100%!important;min-width:0!important}.caption{border:0;font-size:11pt;padding:6mm 0 0}.figure-notes{font-size:8pt}}
</style></head><body>
<header><div class="eyebrow">Sketch2Simulation · Research architecture</div><h1>Multi-agent system for simulation-based process design</h1><p>Interactive companion to the architecture figure. Select an agent, numerical method or data artifact for its description.</p><div class="meta"><span>Architecture v0.7</span><span>M1 in progress</span><span>Aspen HYSYS V11 · sequential evaluation</span><span>Figure revised 17 November 2026</span></div><nav class="page-nav" aria-label="Document sections"><a href="#figure">Architecture</a><a href="#methods">Optimization methods</a><a href="#directory" id="showIndex">Component index</a><a href="#references">References</a></nav></header>
<div class="shell">
<main><div class="intro" id="figure"><div><h2>System architecture</h2><p>Layered workflow and controlled feedback paths. Click a circular node to open its explanation.</p></div><div class="downloads"><a class="smallbtn" href="agent_structure.svg" download>Download SVG</a><button class="smallbtn" id="printFigure">Print figure</button></div></div>
<div class="diagram-wrap"><div class="toolbar"><div class="legend"><span style="--color:#243d65">Main workflow</span><span class="dashed" style="--color:#8b454c">Validation / recovery</span><span class="dashed" style="--color:#237a70">Simulator interface</span></div><div class="controls"><button id="zoomOut" aria-label="Zoom diagram out">−</button><button id="fit">Fit width</button><button id="actual">Reading size</button><button id="zoomIn" aria-label="Zoom diagram in">+</button><output id="zoomLabel" class="zoom-label" aria-live="polite">Fit</output></div></div><div class="diagram-scroll" id="diagram">__SVG__</div><p class="caption"><strong>Figure 1.</strong> Multi-agent architecture for chemical flowsheet design, simulation and optimization.<span class="figure-notes">D1.3 is shown at its three assessment points; each occurrence refers to the same component. The figure summarizes the architecture. Detailed contracts and additional data dependencies are in the source plan.</span></p></div>
<div class="status"><strong>Designed ≠ implemented.</strong> The upstream sketch-to-case pipeline and C0 settings foundation exist. Added production agents, the optimizer, HysysSession and model-assurance/K1 components are planned. Successful HYSYS probes are evidence, not finished production modules. The new <code>model_assurance</code> workbook section is not yet implemented.</div><details class="directory" id="directory"><summary>Component and algorithm index</summary><aside aria-label="Component and algorithm index"><div class="searchbox"><label for="search">Find a component or idea</label><input id="search" type="search" placeholder="Try: reactor, Morris, uncertainty" autocomplete="off"><div class="filters"><button data-filter="all" aria-pressed="true">All</button><button data-filter="agent" aria-pressed="false">Components</button><button data-filter="algorithm" aria-pressed="false">Algorithms & ideas</button></div><p id="count" role="status" aria-live="polite"></p></div><nav id="index" aria-label="Search results"></nav></aside></details><section class="section" id="methods"><h2>Optimization methods</h2><p>A fixed numerical sequence. Open each method for an engineering explanation, the project rationale, limitations and the precise LLM role.</p><div class="algorithm-grid" id="algorithms"></div></section>
<section class="section"><h2>Three different questions</h2><div class="principles"><div><strong>Did the equations solve?</strong>D1.1 checks flags, known values, balances and pinned specifications. Measured process violations remain signed slacks.</div><div><strong>Can the numbers be reproduced?</strong>F1 re-solves selected candidates from the base. Numerical ε tolerances concern repeatability, not uncertain physics.</div><div><strong>Do the equations support this claim?</strong>D1.3 checks the declared evidence procedure and domain. Qualified, conditional and needs_evidence are scoped statuses.</div></div></section>
<section class="section"><h2>Engineering choices & system boundaries</h2><p>Why model identity, scaling and evidence stay separate from the optimizer's score.</p><div class="algorithm-grid" id="concepts"></div></section>
<section class="section"><h2>A short glossary</h2><div class="glossary"><div><b>LLM</b>A language model interprets text/images and proposes structured outputs. It is not a process simulator or a source of measured performance.</div><div><b>Manifest</b>A machine-readable instruction record: what objects, specifications, units and values a deterministic writer should apply.</div><div><b>COM</b>Windows' interface for controlling applications. HysysSession uses it to read and write HYSYS values.</div><div><b>Gate & slack</b>A gate applies explicit checks. A signed slack is a constraint margin: positive is within a limit, negative violates it under the chosen convention.</div><div><b>Pareto front</b>Trade-offs for which no other feasible design is no worse in every objective and better in at least one. There may be no single universally best design.</div><div><b>RAG</b>Retrieval-augmented generation: provide relevant sourced knowledge to the LLM. Retrieval does not itself prove applicability.</div><div><b>Surrogate</b>A statistical approximation trained on simulator results to make expensive search more efficient. Its uncertainty is not model-form uncertainty.</div><div><b>Oracle & qualification</b>The saved regression oracle is a numerical reference. Qualification means a declared evidence policy is met for a named use; neither is universal physical truth.</div></div></section>
<section class="section sources" id="references"><strong>Plan of record & further reading</strong><p>This educational view summarizes <a href="AGENT_STRUCTURE_PLAN.md">AGENT_STRUCTURE_PLAN.md</a> §§4–8 and <a href="MANIFEST_SCHEMAS.md">MANIFEST_SCHEMAS.md</a> §13. The canonical documents control if a summary differs. See <a href="MODEL_ADEQUACY_POLICY.md">MODEL_ADEQUACY_POLICY.md</a> for the evidence procedure.</p><ul><li><a href="https://salib.readthedocs.io/en/latest/_modules/SALib/analyze/morris.html">SALib: Morris analysis</a> — μ* is the mean absolute elementary effect.</li><li><a href="https://docs.scipy.org/doc/scipy/reference/optimize.minimize-cobyqa.html">SciPy: COBYQA</a> — derivative-free constrained optimization.</li><li><a href="https://arxiv.org/abs/2105.08195">Daulton et al.: noisy expected hypervolume improvement</a> and <a href="https://arxiv.org/abs/2310.20708">Ament et al.: numerically robust log-EI formulations</a>.</li><li><a href="https://botorch.readthedocs.io/en/stable/acquisition.html">BoTorch acquisition documentation</a>. These references explain the methods; this project's superiority remains a benchmark question.</li></ul><p>All explanatory content and interactions are bundled in this file. External reference links require internet access; the guide itself does not.</p></section>
<footer>Build order: M1 → M2 → M4 → M3 → M5 → M6. New v0.7 assurance work is approved design with scope and schedule still to be implemented. No deployment or external service is used.</footer></main></div>
<dialog id="details" aria-labelledby="detailTitle"><div class="dialog-head"><button class="close" id="close" aria-label="Close details">×</button><div class="dialog-tag" id="detailTag"></div><h2 id="detailTitle"></h2><span class="badge" id="detailStatus"></span></div><div class="dialog-body" id="detailBody"></div></dialog>
<script id="cardData" type="application/json">__DATA__</script><script>
'use strict';
const cards=JSON.parse(document.getElementById('cardData').textContent), byId=new Map(cards.map(c=>[c.id,c]));
const label=id=>({C11:'C1.1',D11:'D1.1',D12:'D1.2',D13:'D1.3',A11:'A1.1',B41:'B4.1'}[id]||id);
const search=document.getElementById('search'), index=document.getElementById('index'), dialog=document.getElementById('details');
let filter='all', returnFocus=null, zoom=1;
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
function renderIndex(){const q=search.value.trim().toLowerCase(), visible=cards.filter(c=>(filter==='all'||(filter==='algorithm'?c.kind==='algorithm':c.kind!=='algorithm'))&&(`${label(c.id)} ${c.title} ${c.purpose} ${c.how} ${c.example} ${c.limits} ${c.why||''} ${c.llm||''}`).toLowerCase().includes(q));index.innerHTML=visible.length?visible.map(c=>`<button class="index-item" data-card="${c.id}"><strong>${esc(c.kind==='algorithm'?c.title:label(c.id)+' · '+c.title)}</strong><small>${esc(c.kind==='algorithm'?'Algorithm / engineering concept':c.kind+' · '+c.status.split(' · ')[0])}</small></button>`).join(''):'<p id="empty">No matching item. Try a method, component ID or engineering term.</p>';document.getElementById('count').textContent=`${visible.length} of ${cards.length} items`}
function paragraph(title,body){return `<h3>${esc(title)}</h3><p>${esc(body)}</p>`}
function openCard(id){const c=byId.get(id);if(!c)return;if(!dialog.open)returnFocus=document.activeElement;document.getElementById('detailTag').textContent=c.kind==='algorithm'?'Algorithm & engineering guide':`${label(c.id)} / ${c.kind}`;document.getElementById('detailTitle').textContent=c.title;document.getElementById('detailStatus').textContent=c.status;document.getElementById('detailBody').innerHTML=`<p class="purpose">${esc(c.purpose)}</p>${c.kind==='algorithm'?'':`<div class="io"><div><b>Inputs</b><br>${esc(c.inputs)}</div><div><b>Outputs</b><br>${esc(c.outputs)}</div></div>`}${paragraph('How it works',c.how)}${c.why?paragraph('Why this project chose it',c.why):''}${paragraph('Engineering example',c.example)}${c.llm?paragraph('Where the LLM fits',c.llm):''}<div class="limit">${paragraph('Limits & failure behavior',c.limits)}</div><h3>Explore connected ideas</h3><div class="related">${c.related.filter(id=>byId.has(id)).map(id=>`<button data-card="${id}">${esc(byId.get(id).kind==='algorithm'?byId.get(id).title:label(id)+' · '+byId.get(id).title)}</button>`).join('')}</div><p class="detail-source">Source: ${esc(c.source)}. This is a design explanation; the implementation status is shown above.</p>`;if(!dialog.open)dialog.showModal();dialog.scrollTop=0;document.getElementById('close').focus();}
document.addEventListener('click',e=>{const b=e.target.closest('[data-card]');if(b)openCard(b.dataset.card)});document.querySelectorAll('svg .node').forEach(n=>n.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();openCard(n.dataset.card)}}));document.getElementById('close').onclick=()=>dialog.close();dialog.addEventListener('click',e=>{if(e.target===dialog){const r=dialog.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)dialog.close()}});dialog.addEventListener('close',()=>{if(returnFocus&&document.contains(returnFocus))returnFocus.focus()});search.addEventListener('input',renderIndex);document.querySelectorAll('[data-filter]').forEach(b=>b.addEventListener('click',()=>{filter=b.dataset.filter;document.querySelectorAll('[data-filter]').forEach(x=>x.setAttribute('aria-pressed',String(x===b)));renderIndex()}));
function tile(c){return `<button class="algorithm-card" data-card="${c.id}"><strong>${esc(c.title)}</strong><span>${esc(c.purpose)}</span><em>Method · rationale · example · LLM role ↗</em></button>`}
document.getElementById('algorithms').innerHTML=['MORRIS','SOBOL','COBYQA','GP','CLASSIFIER','QLOG','TR','HV','VERIFY','BASELINES'].map(id=>tile(byId.get(id))).join('');document.getElementById('concepts').innerHTML=['SCALE','ASSURE','ASSET','CACHE','LLM','RECOMMEND'].map(id=>tile(byId.get(id))).join('');
const figure=document.querySelector('#diagram svg'), figureBox=document.getElementById('diagram'), naturalWidth=Number(figure.getAttribute('viewBox').split(/\s+/)[2]); function setZoom(v){zoom=Math.min(Math.max(3,naturalWidth/figureBox.clientWidth),Math.max(.5,v));figure.style.width=(zoom*100)+'%';figure.style.minWidth='0';document.getElementById('zoomLabel').textContent=Math.round(zoom*100)+'%'}document.getElementById('zoomIn').onclick=()=>setZoom(zoom+.2);document.getElementById('zoomOut').onclick=()=>setZoom(zoom-.2);document.getElementById('fit').onclick=()=>{setZoom(1);document.getElementById('zoomLabel').textContent='Fit'};document.getElementById('actual').onclick=()=>setZoom(naturalWidth/figureBox.clientWidth);document.getElementById('printFigure').onclick=()=>window.print();document.getElementById('showIndex').addEventListener('click',()=>document.getElementById('directory').open=true);zoom=figure.getBoundingClientRect().width/figureBox.clientWidth;if(zoom>1.01)document.getElementById('zoomLabel').textContent=Math.round(zoom*100)+'%';renderIndex();
</script></body></html>"""

data = json.dumps(cards, ensure_ascii=False).replace("</", "<\\/")
(OUT / "agent_structure.svg").write_text(render_figure(cards), encoding="utf-8")
(OUT / "agent_structure.html").write_text(
    PAGE.replace("__SVG__", render_figure(cards, interactive=True)).replace(
        "__DATA__", data
    ),
    encoding="utf-8",
)
print(
    f"Generated {len(cards)} detail cards and {len(FIGURE_NODE_IDS)} core figure components."
)
