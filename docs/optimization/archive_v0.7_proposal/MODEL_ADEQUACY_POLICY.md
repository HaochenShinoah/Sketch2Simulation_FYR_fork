# Model adequacy, kinetic cross-checks and modelling authority

Version 1.0 — 2026-11-15. Companion to plan v0.7 and `MANIFEST_SCHEMAS.md` §13. **Decided:** Haochen approved the researched direction in chat on 2026-11-15: update the source plan, contracts and diagrams. **Implementation status:** planned; this revision implements documentation and its interactive explanation, not D1.3, K1 or a new simulator backend. Existing C0 has not acquired the planned workbook fields.

## 1. The decision this policy supports

The optimizer proposes process designs using a model. A model can converge and conserve mass while giving misleading equipment sizes, duties or rankings. We therefore qualify a model for a declared purpose and domain, rather than label it universally valid.

**Decided:** retain Aspen HYSYS V11 as the production flowsheet evaluator and the source of metric inputs. Add **K1 Python Reactor Checker**, a deterministic auxiliary tool, and **D1.3 Model Adequacy Gate**, a deterministic policy/evidence assessment. C1.1 researches applicability and C2 proposes representations and checks. There is no new unrestricted LLM risk judge, no freely generated solver code in the evaluation loop and no Python replacement of the HYSYS reactor in this revision.

An adequacy conclusion is a bounded engineering argument. Code checks that declared evidence, limits and required tests exist and satisfy the accepted policy; it does not prove that a physical theory is true. An LLM's confidence or repeated answers do not constitute physical uncertainty estimates.

The current intended application is conceptual process design and research benchmarking. Each run must state its actual claims: for example, reproduction of a numerical reference, comparison of operating conditions or equipment-size comparison. A reference suitable for software regression is not automatically suitable for reactor CapEx selection. This policy does not certify construction-ready equipment or replace process-safety analysis.

## 2. Four classes of action

| Class | Example | Authority and evidence required |
|---|---|---|
| Numerical method | Initial guesses, recycle closure order | Existing tested solution/recovery procedures; retain model meaning and the required final tolerances |
| Representation of unchanged equipment | Steady-state heater replacing a dynamic furnace block | Supported typed transform; preserve declared material/energy behaviour, physical equipment identity and utility/cost/emission accounting; demonstrate equivalence for intended quantities and domain |
| Uncertain physical model or parameter | Kinetic applicability, efficiency, omitted pressure dependence | Source/applicability investigation and comparisons under a declared credible scenario set; do not select an assumption because it improves an objective |
| Physical design alternative | A different real quench arrangement or another vessel | Explicitly authorized design family, supported construction transform, complete accounting and its own versioned numerical model |

The plant design and uncertain physics are separate inputs to a calculation. Compare all competing designs under the same declared scenario set. Scenario membership and bounds require physical justification; an agent cannot discard an inconvenient scenario to manufacture an improvement. Evidence can justify removing a contradicted scenario, but the reason is recorded independently of its objective values.

**Decided:** hardcode general proof obligations, input contracts and the response to missing evidence; do not try to enumerate every chemical fact as a rule. Supported equipment/model templates encode reusable obligations. A novel unsupported transform may be proposed for future implementation, but cannot run merely because an agent writes persuasive prose. The numerical stages continue to use typed data and allowlisted operations.

## 3. What D1.3 does, and when

D1.3 has three assessment stages using the same policy:

1. **Base:** after D1.1 stage 1 passes, assess the manifest, model basis, evidence and intended claim. An admissible base may proceed to C3. This does not yet approve unknown future variable bounds.
2. **Search domain:** after C3 and its answers, assess the actual variables, effective bounds, structural choices and production scaling. No nominal optimizer evaluation is authorized outside that assessed domain. Bounded evidence checks may investigate applicability limits under their separate declared protocol. The optimizer starts only after this assessment allows its declared use.
3. **Recommendation:** when F1 has numerically verified candidates, assess the selected candidates and the decision they support against the required model/scenario evidence before F2 issues an engineering recommendation.

Reassess after any relevant model, physical-asset mapping, source/evidence, policy, checker, scaling or domain change. This includes accepted G3 edits and narrowed or moved effective bounds: a narrower interval can invalidate earlier comparative claims even if its points were previously covered. Stored evidence can be reused when all dependencies and its applicability still match.

| Status | Meaning and permitted action |
|---|---|
| `qualified` | Required evidence/checks support the named claims within the recorded domain. Continue with those claims only |
| `conditional` | Evidence supports a narrower claim explicitly authorized by the run's initial policy. Continue only within those limits; prominently retain limitations. No unresolved critical contradiction, invariant violation or missing evidence necessary for that narrower claim is permitted |
| `needs_evidence` | Missing/contradictory evidence, unassessed domain, incomplete tests, missing policy or exhausted check budget prevents the requested claim. Stop with `questions.json` and a diagnostic report; preserve artifacts |

Reason codes distinguish missing evidence, contradicted assumptions, out-of-domain requests, unsupported transforms and exhausted budgets. `needs_evidence` is not a hidden solver failure and is not a successful assurance test. A user cannot answer `qualified=true` or waive a failed invariant; answers provide factual/source data, supported model choices or permitted narrower purposes, after which the same assessment runs again.

**Decided:** the initial policy, accepted supported transformations, criteria, budget and allowed conditional claims are fixed before the tests whose outcomes they judge. An agent cannot expand a tolerance or downgrade the intended claim after seeing an unfavourable result. A changed policy is an explicit input revision with a new identity, and the previous result remains in the record.

At recommendation-stage insufficiency, preserve the computed numerical front as a research artifact but stop before publishing an unsupported recommended design. F1 does not delete individual points because an LLM dislikes their plausibility. F2 can explain the numerical result and why its engineering interpretation remains unsupported. Conditional results label the affected claims and limitations; they are not relabelled unconditionally verified designs.

## 4. Evidence and meaningful comparisons

Every important assumption records a stable id, physical meaning, action class, affected quantities, source location, source/data revision, applicable domain, omissions, alternatives and evidence dependencies. References distinguish:

- specified input or user requirement;
- calibration target and the parameters fitted to it;
- independent observation, with measurement conditions and uncertainty where known;
- another simulation's benchmark results;
- engineering heuristic;
- numerical implementation cross-check;
- sensitivity/scenario evidence.

A model fitted to a target is not independently validated by reproducing that target. Programs sharing kinetics, property data or a temperature profile can share a systematic error. Record shared dependencies instead of treating program count or LLM consensus as independence. Unknown source uncertainty stays unknown; it must not become zero or an invented probability distribution.

Compare like quantities: component versus total flow, vessel versus catalyst-bed volume, real trays versus equilibrium stages, pressure at the same physical location, consistent cost basis and production target, and the same reflux-ratio definition. Keep failures and contradictory evidence in the assessment rather than report only agreeing runs.

Select tests that could distinguish consequential hypotheses. Begin with controlled comparisons at the same feeds, model inputs and physical size; vary one explanation at a time, then test interactions when the decision may depend on them. For equal-performance sizing comparisons, report the fitting target separately from quantities used to assess validity. Simulated alternatives reveal sensitivity; choosing which represents reality still needs external physical evidence or an explicitly bounded claim.

**Decided:** there is no universal percentage agreement test. The workbook criteria distinguish numerical comparison tolerances from decision materiality, tied to named quantities and the intended claim. Assess feasibility changes, important size/duty changes, changes in Pareto dominance and changes in the declared recommendation rule. A small objective improvement is not established when credible scenarios reverse its sign. A large absolute error can still leave a narrow comparative conclusion stable; the report must state exactly what survives.

Finite scenarios establish behaviour at those scenarios. They do not prove robustness over an unsampled continuous uncertainty set, and no full robust optimizer is introduced here. Model discrepancy must not inflate F1's numerical epsilon/epsilon_g or train E3's solver-feasibility classifier as a convergence failure.

## 5. K1: a deliberately small reactor checker

K1 accepts a typed, sourced reactor specification and produces rate/profile/balance/comparison evidence. Python is selected because the project already uses it. A tested SciPy integrator is appropriate for the initial small model; stiffness, units, tolerances and event termination are explicit. A richer library is admitted only when its property and kinetic conventions match the specified purpose. MATLAB or IDAES replacement is outside this revision.

Required inputs include reaction stoichiometry and orders, forward/reverse rate definitions, rate basis and units, applicability ranges, feeds, thermodynamic closure, energy boundary condition, pressure model, geometry/catalyst basis and quench representation. Missing indispensable data causes a question; it does not authorize an invented heat capacity, catalyst density or rate-law parameter.

The first implementation proceeds from rate/unit checks and isothermal conversion to an independent enthalpy balance, then matched-condition profile comparisons and held-out operating points. Required outputs include numerical status, species and energy residuals, temperature/conversion profiles, relevant maximum temperature, invalid-domain events and explicit shared dependencies with the comparison model. Tolerance refinement and simple limiting cases check numerical implementation.

Probe 10's existing RK4 function uses a temperature-versus-conversion slope derived from HYSYS. It is useful implementation evidence, but not independent thermal validation. Preserve that probe unchanged and write a new checker/probe for new evidence. A pure rate per volume does not establish whether the fitted law is applicable to a catalyst bed; its source and fitting basis decide that question.

K1 neither writes nominal HYSYS state nor supplies E2's production metrics. It has no COM access. HYSYS comparison cases are run sequentially through HysysSession by the bounded model-check runner on working copies, then closed/restored before nominal search resumes. HYSYS remains one process at a time. A reactor-only optimum is not the flowsheet optimum; candidate suggestions require full-flowsheet evaluation.

## 6. Physical assets, simulator blocks and domain monitoring

The model basis maps simulator blocks to physical assets. Two PFR blocks and a mixing junction may approximate sections of one physical reactor with internal quench. E2 must aggregate that mapping: count its vessel shell once, retain total relevant volume/catalyst inventory and include actual quench equipment. Two actual reactor vessels are a different design. Unmapped or ambiguously mapped cost-bearing blocks cannot yield a qualified equipment-cost claim.

The same principle applies to a furnace modelled by a heater: preserve fuel, utility, emissions and furnace costing identity. An implicit pressure reduction requires evidence of equivalence to the intended throttling/flash boundary and does not erase a real valve's accounting.

Completion outlets declared negligible at the reference point require a physical boundary disposition and a domain monitor. If their flow becomes material, material/product/emissions accounting and the permitted representation must be reassessed. The numerical result is not secretly made infeasible or discarded; a distinct adequacy event stops or restricts use according to policy. Outlet temperature is not automatically an adequate thermal constraint for a segmented/quench reactor; use the relevant profile maximum when required by the physical claim. If the necessary profile readback/model is unsupported, record the missing capability and restrict/stop that claim rather than substitute an outlet value and label the check complete.

Production scaling must preserve the model's declared validity, including reaction/catalyst inventory, geometry, pressure-drop and heat-transfer assumptions. Assess both reference and scaled states used in the metrics. Existing exact-scaling rules are not automatically evidence of physical similarity for every new representation.

## 7. Execution, budgets, identities and exits

`MANIFEST_SCHEMAS.md` §13 defines the typed records. The nominal evaluation ledger remains E1's single-writer record for one frozen optimization problem. Model/scenario checks, including their failures, use a separate append-only evidence journal with their own model/scenario ids, candidate references, elapsed time and resource counters. They never become nominal training rows, Pareto points, acquisition rewards or new ledger origins.

All simulator executions still use HysysSession and the same process safety rules. Count every model-check attempt, retries and a timed-out attempt against its dedicated check budget; the stopwatch includes start/open/solve/close time. Each execution deadline is the lesser of its per-attempt limit and remaining campaign time. A watchdog must interrupt a hung owned worker; a timer checked only after COM returns is insufficient. Never start work after a cap is reached. Emergency cleanup has a finite infrastructure-watchdog deadline and may exceed the campaign execution deadline; record that overhead and never launch further work to disguise it. Failure to restore a known nominal state is an infrastructure error. Preserve partial evidence, label incomplete coverage and return `needs_evidence` when a required check cannot finish. Do not silently reduce the scenario set. Document both nominal optimization solves and auxiliary check costs so benchmarking remains fair.

Only E1 commits nominal ledger rows. If a post-solve domain check raises an adequacy event, preserve the candidate and raw result in the separate assurance journal; do not add it as an ordinary training sample or a solver failure. A changed model cannot reuse those rows without explicit re-evaluation under the newly accepted model. Candidate/scenario comparisons use separate cases and restore nominal state; nominal lookup keys cannot be satisfied by scenario results.

The numerical base-build cache is separate from evidence qualification. Changing evidence/policy invalidates the adequacy cache even when the numerical base file need not be rebuilt. A changed executable representation/manifest still creates a new base case. The effective model basis, policy and actual qualified domain participate in search identity; evidence changes trigger reassessment before reuse. If only evidence changes and reassessment preserves those three inputs, numerical rows may remain reusable. A changed domain, including an accepted G3 bound edit, opens a successor search while preserving predecessor records historically; no cross-search training/archive pooling is introduced. Bound-only changes keep the numerical base. This explicitly supersedes the earlier same-search bound-edit reuse rule. Inherited bound edits and resulting effective bounds are immutable successor inputs, used for its normalization. M5 must implement finite invocation-level continuation/edit/work limits before automatic restarts; opening successors cannot silently reset assurance budgets. The implementation must not replay cached approval after new contradictory evidence.

The existing run exits remain finish, question-stop or error; add named stop **(e)** for D1.3 insufficiency. No live human approval stage is introduced. Missing policy/essential source information produces a question; invalid technical artifacts still use their existing validation/error paths. An infrastructure failure is not physical evidence for or against a model.

## 8. cs4/cs5 priorities and acceptance experiments

**User-reported observation, 2026-11-15:** Haochen checked two saved files and found basic convergence, connections and most values satisfactory. The exact two filenames were not stated; do not mark all three saved cases individually checked or interpret this as acceptance of every choice in `M1_GUI_CHECK.md` §7. The current update authorizes the assessment method, not the ten earlier pending case-specific proposals.

**Research:** Turton fourth edition Table 1.7 specifies a catalyst packed bed and 42 sieve trays. The source does not establish equivalence to the present kinetic implementation or 42 equilibrium stages. **Verified implementation fact:** P11 tunes volume to achieve 75% conversion, so conversion agreement is calibration evidence. The 198.85 m³ versus approximately 59 m³ vessel discrepancy is material to the intended CapEx claim; its causes remain unisolated.

| Priority | Question and proposed acceptance evidence |
|---|---|
| M1 | Trace kinetic basis/units/applicability to the original source; distinguish source simulation reproduction from experimental validation. Do not mix incompatible kinetics and catalyst geometry merely to match an outlet |
| M1 | Compare inlet-quench and physically justified segmented representations at fixed total size, feeds and pressure drop; compare conversion, relevant peak temperature and profiles. Then compare size at a common performance target without calling that fit independent validation |
| M1 | Clarify actual/theoretical stage count and pressure locations. Source efficiency or preserve defensible alternatives; do not invent an efficiency to reproduce a handbook duty |
| M1 | Reconcile oracle values with illustrative bounds: 600°C heater outlet at the lower bound, 0.99 recovery at the upper bound, E-102 at 38°C below the illustrated 40°C utility bound. Preserve the oracle; justify a separate search base if needed |
| M2 | Test D1.3 domain invalidation, budget exhaustion, contradictory evidence, scenario isolation and asset aggregation using fake backends; compare K1/HYSYS at held-out points |
| M4 | Check representative verified candidates against required model scenarios; report stable and conditional conclusions separately and count auxiliary simulation cost |
| M3 | Automate assumption/evidence extraction and bounded test proposals in C1.1/C2 using the contracts established manually in M1 |
| M5/M6 | Reassess after supported edits and evaluate whether assurance detects converged but misleading models; compare against a convergence-only baseline and count false alarms and extra solves |

For cs5, retain the documented property-model limitations and pre-condensed absorber feed. Water dilution behaviour at the tested conditions does not establish that stages/pressure are generally unimportant or validate industrial formalin performance. Fixed conversions cannot establish selectivity changes with feed-water adjustment.

## 9. Research basis and limits of the inference

The following sources support the method. The application to this MAS is a **decided design inference**, not a claim that the sources prescribe this architecture.

| Source | Evidence used and limit |
|---|---|
| [NASA-STD-7009B (2024)](https://standards.nasa.gov/sites/default/files/standards/NASA/B/1/NASA-STD-7009B-Final-3-5-2024.pdf), §§4.2–4.3 and Appendix E | Separates verification, validation/domain and credibility in use. Methodological precedent, not a regulatory requirement for this project |
| [FDA computational-model credibility guidance (2023)](https://www.fda.gov/media/154985/download), §VI | Relates required credibility to model influence/consequence and distinguishes calibration from independent validation. Transferred engineering reasoning, not medical-device compliance |
| [Brynjarsdóttir & O'Hagan (2014)](https://www.tonyohagan.co.uk/academic/pdf/simmach.pdf) | Ignoring model discrepancy can bias calibrated parameters/predictions; parameter and discrepancy effects can be confounded. This does not justify inventing a discrepancy distribution |
| [Olofsson et al. (2021)](https://arxiv.org/abs/2102.03782) | Designs informative experiments to distinguish rival models under uncertainty. Our first implementation uses bounded targeted comparisons, not their full experiment-design algorithm |
| [Smith & Winkler (2006)](https://doi.org/10.1287/mnsc.1050.0451) | Selection among uncertain value estimates can produce optimistic selected estimates. Supports separating design optimization from convenient uncertain assumptions |
| [Turton et al., 4th ed., publisher sample](https://ptgmedia.pearsoncmg.com/images/9780132618120/samplepages/0132618125.pdf), Example 1.3 and Table 1.7 | Includes both reactor feeds in conversion and specifies packed-bed and sieve-tray equipment. The schematic does not establish a precise axial quench fraction; no such fraction is invented here |
| [SciPy solve_ivp](https://docs.scipy.org/doc/scipy/reference/generated/scipy.integrate.solve_ivp.html), [Cantera PFR](https://cantera.org/stable/reference/reactors/pfr.html), [IDAES PFR](https://idaes-pse.readthedocs.io/en/stable/reference_guides/model_libraries/generic/unit_models/pfr.html) | Numerical libraries implement balances/integration with explicit closure assumptions. Solver choice alone does not supply missing chemistry or validate a model |
| [CRAFTS (2026 preprint)](https://arxiv.org/abs/2608.01369) | Demonstrates bounded roles, typed artifacts and deterministic construction/execution gates. Its workflow success is not universal physical validity |

## 10. Review cases that implementation must pass

- A converged, mass-balanced reactor with an unsupported rate basis is not automatically qualified for sizing.
- A second solver sharing HYSYS's temperature profile is labelled dependent evidence, not independent thermal validation.
- Changing evidence, checker version or effective bounds cannot reuse an obsolete adequacy decision.
- An uncertain model cannot become an optimizer-controlled variable because it reduces cost.
- Two numerical reactor segments representing one vessel do not double the shell cost; two real vessels do not collapse into one asset.
- A newly material outlet and an upstream temperature peak cannot disappear behind a reference-point assumption.
- Missing or exhausted checks produce an incomplete assessment, not a pass or a solver failure.
- A finite tested scenario set does not produce a claim of continuous-domain robust optimality.
- A failed recommendation assessment preserves the numerical front and explains the limitation without publishing an unsupported recommendation.
- No assurance workflow changes the existing upstream pipeline or launches concurrent HYSYS instances.
