# Proposed changes to the plan v0.5 (design review of 2026-11-11)

Status: approved in full by Haochen on 2026-11-11 and applied in plan v0.6, schemas v0.5, the figure and the README (the README of `C:\work\s2s_optimization`, whose successor is the optimization section of the fork's `README.md`). Plan section 9.4 records the decisions: the 18 items of Part A and the block of Part B are adopted, the three fuller versions of A12, A13 and A16 are not, and the six M5 questions stay open. In this file "P l.N" is a line of the plan v0.5 and "S l.N" a line of the schemas v0.4, both kept in `archive_v0.5/`, beside this file.

"P l.N" is a line of `AGENT_STRUCTURE_PLAN.md`. "S l.N" is a line of `MANIFEST_SCHEMAS.md`. Decisions are cited by number.

**Verdict.** The plan is fit to start M1. Every agent is well defined on its own. The gaps sit between agents and across loop boundaries: what a ledger row is, what a re-run repeats, what a G3 edit invalidates, what a run does when no design is feasible.

**What changes in the structure.**
- No agent is added. One LLM pass is deleted: the frontier critic (A4).
- Seven agents are narrowed: E4 (A5), the knowledge base (A6), G3 (A7), C3 (A8), C1 and C1.1 (A10, A11) and F1 (A4, A16). G2 loses one rung of its ladder (B8).
- One agent moves: C3 runs after the base case is gated (A8c).
- One exit is added: an error exit, beside "finishes" and "stops with a question" (A9). The four stops stay.
- One tolerance is added: ε_g, for constraints (A16c).
- The workbook gains two rows and loses one.

**How to read.**
- Part A: 18 decisions. Each changes a decided clause, an agent, an exit or the build order, so each needs a yes or a no. Lettered points can be answered one by one.
- Part B: 10 contract completions. The plan is silent there or says two things. One approval covers the block, and any entry can be struck on its own.
- Part C: milestone notes, for information.
- Opt-ins: A12, A13 and A16 each name a fuller version that is not proposed by default. Each says what it adds and what it costs.
- Each Part A item ends with a cost in working days and the first milestone that needs it. The days are review estimates, not measurements.
- An item or a clause that names another item falls with a no to that item, unless it says otherwise.

**Cost.**

| | Working days |
|---|---|
| Part A, additions | +11 |
| Part A, removals | -5 |
| Part B | +2 |
| Proposed in all | +8, about 1.6 weeks |
| The three opt-ins, if all are taken | +3 |
| The outer-loop answers at M5 (A17), if all are adopted | about +3 |

By milestone the proposed days fall as M1 +3, M2 +4, M3 +3.5, M4 -1, M5 -1.5. The plan's own estimates sum to 17-19 weeks (P l.351-356), so this is not free. About two thirds of the added days pay for work the plan needs in some form and does not describe: cs5's purity (A1), slack evaluation (A8), answer handling (A10), the re-run rules (A11, A12), and an end for a run with no feasible design (A13).

**Decide before M1**, because they shape the templates and probes M1 writes: A1 with its cs5 afternoon, A2, A3, A8(a) and (b), and the workbook rows `run_name` (A11d), `tr_collapses` (A14b) and `eval_timeout_s` (B7). Every other item can be approved now or at its milestone.

**If time runs short:** no opt-in is taken. After that, B9 and B10 can go, and A12 can fall back to its lookup alone. An interrupted search may then solve its backbone again.

**Terms.**
- Origin: the label on a ledger row that names the step that asked for the solve. The field exists (S l.251); B2 lists its values.
- Search row: a row a search phase asked for. It counts against `solve_budget`.
- Check row: a row that solves a stored point again, to verify it, to measure ε or to test drift. It is not counted.
- Search: one pass through the four phases on one `variables.json`. Its folder holds the ledger, the edits, the reference point, ε and ε_g.
- Search identity: the hash that names a search folder (A11b).

## Part A. Decisions

### Scope of the optimization problem

**A1. Purity where the product leaves a unit with no free specification**
- Today: decision 2 pins purity as a column specification, so "every converged design is on-spec by construction" (P l.23, l.277). cs5, the second case of decision 5, is formaldehyde from methanol: nine units and no distillation column. Its product leaves the absorber A-101, which has no condenser or reboiler and so no specification to bind. The cs5 base case cannot pass the gate as written.
- Change: the pin applies where the product leaves a column with a condenser or a reboiler. Elsewhere C2 binds nothing and C3 emits a `purity_min` outcome constraint: a signed slack, measured with the other stage-2 slacks and scaled by 1 - `purity_min`. The stage-1 purity test of the gate (P l.189) runs only where a pin exists. The slack joins the screening metrics. Code reads the unit type from the flowsheet. No setting chooses.
- Test: a time-boxed afternoon in the GUI on the fork's cs5 case, at M1. It shows whether the absorber's product can meet `purity_min` and which handle moves it.
- Touches: decisions 1 and 2 (narrowed); P l.23, l.189, l.275, l.277, l.285, l.305. Rule 1 holds because no switch exists. With A8 the constraint is a catalogue type. Without A8 it is one more `expr` entry.
- Cost: +2 d, half a day of it the cs5 afternoon. First needed: the afternoon and the catalogue slot at M1; the rest at M3, where cs5 first gets a base case (P l.353).

**A2. The kinetic reactor volume becomes a search variable**
- Today: P l.273, l.332 and l.335 put the volume in the structural tier. Only G3 moves that tier, and G3's menu (P l.200) has no volume edit. So the volume keeps the value D1 sized from a heuristic, in every design of every run. P l.279 says the opposite: "residence time is the intensive quantity the optimizer sees".
- Change: the volume at the reference feed becomes a continuous variable. The costed volume is the written volume times `scale_factor`. The structural tier keeps stage count and feed stage, so decision 6 stands. The validator asserts what exact scaling then needs: a fixed pressure drop, and a duty that is zero or scales with the feed.
- Condition: probe 10 at M1 must show a volume write with the solver held, then a re-solve. If it fails, the volume is declared `fixed` and the report says reactor size was not searched.
- Touches: the derived choice at P l.377; the bold clause at P l.332; P l.273 (the tier list, and its last sentence "Equipment *sizes* are outputs of the metrics engine, never variables", which gains this exception); P l.279, l.335; S l.186-188. The counts at P l.285 and l.309 rise by one candidate.
- Cost: +1 d, and one more screening candidate: 10 rows of 400 on cs4. First needed: M1.

**A3. An intensive third specification on a partial condenser**
- Today: C2's decided clause fixes "the overhead vapour rate on a partial condenser" (P l.185, l.334; S l.139 writes 2 kgmole/h). That is an absolute rate held fixed while the flash upstream moves with x. It is C2's own named failure mode ("picks absolute column rates that break when feeds vary"), and the validator of P l.279 forbids an absolute rate written as a fixed value.
- Change: the third specification is the condenser temperature. If that does not converge, it is a light-gas recovery to the vent. The vapour rate remains a start-up specification only. The M1 column test tries both. If neither converges, the rate stays as a declared exception.
- Touches: the bold clause at P l.185; P l.334; S l.139.
- Cost: +1 d, with the column test time-boxed to half a day. First needed: M1.

### Agents

**A4. Delete the LLM frontier critic; F1 becomes rules only**
- Today: one LLM pass per front point may emit `keep | re_verify | suspect` and trigger a cold re-solve with tightened tolerances (P l.311).
- Why: every item it reads is a number a rule can test (energy-balance closure, approach temperatures, discharge temperature, variables at bounds, iteration counts). Every front point is already re-solved cold at reporting tolerances. The pass adds a third tolerance set, about 20-30 calls at effort `max`, and a step in the report that cannot be reproduced.
- Change: F1 writes rule-based `plausibility_flags` (S l.243). No point is removed by a flag.
- Touches: P l.123 (figure label), l.196, l.311 ("judges' graft adopted"), l.417, l.435.
- Cost: -1 d. First needed: M4.

**A5. Narrow E4 to two fields**
- Today: E4 writes the active subset, the scaling, the objective and constraint mapping, the phase budgets and the warm-start points, and later recommends bound changes (P l.191). It may also raise the Sobol count to 3d (P l.273, l.286).
- Change: E4 writes the kept subset (6-8 variables) and a log-scaling flag per variable. Its inputs are `variables.json` and the screening rows. It is called once after each screening. Its two fields, or the default that replaced them (A9), are stored in the search folder and reused whenever the search is entered again. Code fills every other field of `optimizer_config.json` from the workbook and the decisions, on every run, so a raised `solve_budget` takes effect on a re-run.
- Why: the mapping is fixed by decision 1, the phase budgets and the Sobol count by the workbook, the warm starts by the rule at P l.287, and bound changes belong to G3. Each deleted field is a place where an LLM could change a decided number. The deterministic default config stays as the fallback and as the M6 benchmark arm, so the comparison "LLM configures vs fixed configuration" (P l.191) remains an experiment, on two fields. E4 can be built last.
- Touches: P l.191 (the fields; whether a new base case screens again, and so calls E4 again, is an M5 question under A17); P l.273 and l.286 ("E4 may raise the point count to 3d" goes); S l.223-234.
- Cost: -1 d. First needed: M4.

**A6. The knowledge base changes by hand only**
- Today: answers a user gives on a re-run are written back to the knowledge base (P l.184, l.211, l.336).
- Why: an answer given for one process would be served to later runs of other processes. That is the failure the KB row itself names ("stale or process-specific rows applied generally"). A run's result would depend on which runs came before it.
- Change: delete the three write-back clauses. Answers stay in the run folder with provenance `user`. The KB changes in git, by hand. The run records the KB commit in `run_manifest.json`.
- Touches: P l.184, l.211, l.336; figure edge `KB <--> C11` becomes one-way.
- Cost: -1 d. First needed: M3.

**A7. Delete the component-splitter substitution from G3's menu**
- Today: G3 may "replace a rigorous column by a component splitter at the same recoveries" (P l.200; `splitter_substitute`, S l.221).
- Why: a component splitter has no trays or duties for E2 to cost, the purity pin loses its column, and three variable handles vanish. The result is another problem, not a repaired one. A column the remaining edits cannot converge ends in `stop_with_question`.
- Touches: P l.200, l.344; S l.221.
- Cost: -1.5 d. First needed: M5.

**A8. C3: a typed constraint catalogue, `initial` read back, and a place after the gate**
- Today: each constraint in `variables.json` carries a free-text `expr`, such as "700 - T_out(R-101) >= 0" (S l.191-196). Code cannot evaluate free text. C3 also writes each variable's HYSYS handle and `initial` (P l.186; S l.207) before the case is built. D0 builds the table of names "as HYSYS stores it" afterwards (P l.187), and D1.2 may still change a specification pair, a condenser type or a pressure (P l.190). So C3's rules pass cannot check a handle against the names HYSYS stores. The router already refuses a swap that drops a variable's specification (S l.221). What can still go stale is `initial`, and any bound chosen before a pressure or condenser edit changed the base case.
- Change:
  - (a) A closed catalogue of constraint types replaces `expr`: upper limit, lower limit, ratio limit, temperature approach, duty sign, `purity_min`. An entry names its type, the HYSYS read (object, member, unit), the limit with its source, and the slack scale. C3 picks a type and fills its slots. Code computes the slack.
  - (b) `initial` is read back from the gated base case by code. C3 no longer writes it.
  - (c) C3 runs after the gate. Its inputs become the gated manifest, D0's handle table and the base-case values. Its rules pass then checks every handle against the table and every pair of bounds against the value it must contain. At the base-case build the gate applies stage 1 only. Stage 2 fails no solve today (P l.189), and its slacks are first measured on the base row (A13a). During the build the router's swap guard (S l.221) reads the manifest's `tunable` mark in place of `variables.json`, and the stage-1 purity test reads the pin from the manifest. The chain becomes C2 → D0 → D1 → D1.1 ⇄ D1.2 → C3 → E4.
- Why: (a) gives one evaluation path for slacks, testable on the fake backend. It is the shape variable handles already have. (c) is the order M2 already uses: the variables are written by hand against a base case that exists (P l.352).
- Price of (c): a C3 output rejected three times (A9) is found after the build, not before it. The re-run reuses the stored base case (A11). Three contracts change with the order: the gate's input at the build, the swap guard and the purity test. Point (b) alone already cures `initial`. What (c) adds is the handle check against HYSYS's own names, bounds checked against the base-case values, and one C3 call in place of a call before the build and a possible re-ask after it.
- If (c) is refused: after the gate, code reads `initial` and repeats C3's rules pass against the handle table. A failure there counts as a rejected C3 output (A9): its stored output is discarded, and C3 is asked again with the message.
- Touches: P l.186, l.187, l.189; figure edges `C2 --> C3 --> D0` and `C3 --> E4`; S l.80, l.191-196, l.207, l.221.
- Cost: +0.5 d. First needed: (a) and (b) at M1, where the hand-written `variables.json` already uses the catalogue; (c) at M3.

**A9. A fallback for rejected LLM output, and an error exit**
- Today: validators reject bad LLM output. The plan does not say what follows.
- Change:
  - (a) Two re-asks that carry the validator message, then a fixed fallback per agent.

| agent | after three rejected outputs |
|---|---|
| C1.1 | the entry stays `missing`, which is stop (a) |
| D1.2 | the round counts as failed |
| G3 | the edit counts as refused |
| E4 | the default config |
| F2 | the report without narrative |
| C1, C2, C3 | error exit |

  - (b) Rule 4 gains a third exit. A run finishes, stops with a question, "or exits with an error: a crash, a HYSYS that cannot be restarted, or an LLM output rejected three times. An error exit asks nothing. A re-run reuses what is stored (A11, A12)."
- Touches: rule 4 and decision 7, which both gain the third exit.
- Cost: +0.5 d. First needed: M2 for the error exit, M3 for the re-asks.

### Run level

**A10. Answers are written by code, to a typed target**
- Today: `answers.json` goes back into C1, an LLM (P l.182; figure `U3 --> C1`), and C1.1 reads "user notes and answers" first (P l.183).
- Why: an LLM that re-reads a user's number can alter it. Answers to stops (b), (c) and (d) target the spec manifest or `variables.json`, which C1 never writes.
- Change:
  - (a) `questions.json` and `answers.json` share one schema. Each question carries an id and its typed targets: artifact, key, type, unit, current value. The artifact is the design basis, the manifest or `variables.json`. The user fills a value beside a target. Ids are stable: the same stage, artifact and key give the same id.
  - (b) Code writes each answer to its key after every pass of the stage that writes the artifact, with provenance `user`, so a user's value wins over a later edit by D1.2. No LLM is handed `answers.json`. A stage's stop test runs after its answers are applied.
  - (c) Nothing else is carried over from a stopped run. D1.2's edits are listed in its report. The re-run starts from the manifest as C2 wrote it, plus the answers.
  - (d) No answer is dropped silently. An answer whose key no longer exists is listed in the report as unused. If it answers the latest question, the run stops at that stage and asks again. An answer of the wrong type, or one the artifact's validator rejects, stops the run on the same question, with the message.
  - (e) Answers accumulate in one file. A later `questions.json` repeats the answers already applied, filled in, so the file named in `answers_file` always holds them all.
- A value that comes from the workbook is never a target. The question names its workbook row, and the user fills the row (P l.211), as today.
- Touches: P l.182, l.183, l.211; S l.80; figure edge `U3 --> C1`. Rule 4's sentence stays true: the re-run is the same program with one more input.
- Cost: +2 d. First needed: M3.

**A11. What a re-run keeps; `run_name`**
- Today: "the re-run repeats the whole chain C0 → C3" (S l.80), and M3 plans "input-hash caching" of LLM calls (P l.353). The plan does not say what happens to a gated base case and its ledger when a re-run changes an input. The run folder is `runs/<run_id>/` (P l.215), and a re-run is a new invocation, so the plan does not say which folder it writes to either.
- Change:
  - (a) One rule. A stage's output is stored under the hash of the inputs the stage declares, and it is reused while that hash is unchanged. The cheap deterministic stages simply run again. The rule covers three things.
    - An LLM call: the M3 cache. Only an output its validator accepted is stored. The objective weights leave C1's input list (P l.182), because only F1 and F2 use them (P l.313).
    - The base-case build, D0 to D1.2, as one unit. Its key is the fork's `.hsc`, the name map and the manifest as answered. It stores `base.hsc`, D1.2's edits, the gated manifest and the gate record.
    - A search, under its search identity.
  - (b) The search identity is the hash of the gated manifest, of `variables.json` as answered, and of `settings_resolved.json` without a short list of keys: `run_name`, `notes`, `answers_file`, the three weights, the rows only F2 reads (`n_payback`, the sensitivity table, the reference carbon prices), and the three stop limits `solve_budget`, `hv_plateau_pct` and `hv_window` (with `tr_collapses`, if A14b is refused). A key is on the list only if it cannot change a row: no code in E1, E2 or E3 reads it, or it only decides where the search ends. The list is fixed in code at M2 by this test. The identity also holds a version constant of the evaluation code, and the base-case key one of the build code. Each is bumped by hand when a code change can change a row or a base case. The identity is computed after C3 and its answers, before the base row.
  - (c) A changed identity opens a new search folder beside the old one. Nothing is overwritten. C0 prints the keys that changed and says whether a new search starts. The settings hash of S l.352 stays in every row as a record.
  - (d) `run_name` becomes a required row of the `run` sheet. The run folder is `runs/<run_name>/`. `run_id` stays in every ledger row as the id of the invocation that wrote it. The folder records the hash of the image and of the Descriptor text at first use. The fork's IR and `.hsc` are built once per folder. C0 refuses a changed image or text under the same name.
- Consequences: an answered manifest is a new base case. It is also a new input to C3, so C3 is asked again and its bounds may change. An answered bound or limit is a new search. So is a changed utility price, a changed cost factor or a changed `eval_timeout_s`. Each new search starts at phase 0 with a full budget, and the old folder stays. Only an unchanged re-run, a changed weight or a changed stop limit keeps the ledger (A12).
- Touches: S l.9, l.80; P l.182, l.211, l.215; the `run` sheet. Decision 13 is unchanged apart from the new row.
- Cost: +1 d. First needed: (d) at M1, the base-case store and (b) at M2, the rest at M3.

**A12. Re-entering a search**
- Today: the ledger is "append-only; the optimizer restarts from it" (P l.195). No mechanism is given. A Morris trajectory or a COBYQA run holds internal state the ledger does not store.
- Change:
  - (a) A lookup. Each row stores the requested values exactly as E3 emitted them, and the returned values at full precision. A truncated last line is cut from the file before anything is appended. Before solving, E1 looks the request up in the search's ledger: same base case, same requested values. A check row matches on its origin and the row it checks. A hit returns the stored row and writes nothing. The lookup is active in every run, so a COBYQA start that is already a ledger row costs no solve.
  - (b) Phases 0 to 2 use only the base row and the rows returned to their own requests. Their archive, ideal and nadir, warm starts and caps are then the same in a re-run as in the first run. Phase 3 fits its models on every search row of the ledger, as today. `solve_budget` limits the search rows stored in the ledger, so a served row is not counted twice.
  - (c) A search that a stop rule ended records the rule. E3 is entered again only when the search is unfinished or a stop limit has changed. Otherwise F1 and F2 run on the stored ledger, so a changed weight costs no solve.
  - (d) A search that is entered again starts E3 at phase 0 with the same seed. Phases 0 to 2 are expected to replay through the lookup without a solve. This is an expectation, not a tested promise: a miss is solved live and counted. At the start of phase 3 the stored rows not yet served are taken as data, and the trust region starts at its initial length.
- Opt-in, +1.5 d at M2: a tested resume. A fake-backend test interrupts backbone run 3, re-runs and compares the two ledgers up to the interruption. One kill drill runs on real HYSYS. Tie-breaks and the variable order are fixed in code. Without the opt-in an interrupted search may repeat some solves. A whole cs4 search is about an hour of machine time.
- How a re-run replays G3's stored edits is an M5 question (A17).
- Touches: P l.195; the pseudo-code (P l.239-260); S l.251.
- Cost: +1 d. First needed: M2.

### Inner loop

**A13. The base point is the first ledger row; a run with no feasible design has a defined end**
- Today: no phase of the pseudo-code lists the gated base point, so the one design known to converge is not in the archive. Stage 2 fails no solve (P l.189), so a search can end with no feasible point. F1 and F2 then have no defined output.
- Change:
  - (a) E1 evaluates each base case once at its initial values: origin `base`, counted, an archive member when feasible. The report flags a base row that violates a constraint.
  - (b) Whichever rule ends the loop, F1 runs and the report is written. With no verified feasible point, or a loop that ends before phase 1 does, the run finishes with a diagnostic report and no front. The report lists, per constraint, the violation count and the best slack, then the least-violating point and its variables at a bound. Four stops stay.
- Limit of (b): the user then has no typed way to widen a bound, because only a question exposes the keys of `variables.json`. The `notes` row is the only channel.
- Opt-in, +0.5 d, decided at M4: a fifth stop `no_feasible_design`, owned by F1, rules only. Its question offers every non-hard bound and every constraint limit of `variables.json` as a typed target (A10a). It marks the bounds the least-violating point sits on and the limits it violates. A filled target is a new search (A11).
- Touches: the pseudo-code (P l.239-260); the rows of F1 and F2 (P l.196, l.197). The opt-in also touches P l.211 and figure node Q.
- Cost: +1 d. First needed: (a) at M2, (b) at M4.

**A14. Stop rules**
- Today: the loop stops on a hypervolume plateau "over the last `hv_window` (30) feasible evaluations", on `tr_collapses` (2) trust-region collapses, or on `solve_budget` (P l.291). A capped backbone run can be ended after its first 2d + 1 evaluations (P l.287).
- Change:
  - (a) Scope of the plateau rule. It is tested in phase 3 only, over the feasible `densify` rows of the current base case, and not before `hv_window` of them exist. The improvement is the rise in hypervolume across the window, relative to its value before the window. A rise from zero counts as improving. Zero before and after the window is a plateau. `solve_budget` is checked before every point in every phase, after the lookup (A12). Why: at phase-3 entry the last 30 feasible evaluations are the tail of the backbone, so the rule as written can stop the run before densification starts.
  - (b) Delete the `tr_collapses` stop and its workbook row. One collapse needs at least 42-56 unsuccessful rows: seven halvings from 0.8 to below 0.5^7, each after max(4, d) consecutive failures at q = 1. Two need 84-112 of about 160 densification rows, so the rule can hardly fire before the budget does. On a collapse the length returns to its initial value and the counters to zero, and the centre is chosen again by the rule of P l.288. The models keep every row. This point can be refused alone; the row then stays.
  - (c) Delete the early exit of a capped backbone run. It judges a run that starts outside its caps on the 2d + 1 points of COBYQA's initial interpolation set. Those points are placed around the start. None is chosen to reduce the violation, so the exit acts before COBYQA's first optimizing step. Price: a capped run whose caps cannot be met spends its 30 calls, 13-17 more than today.
- Touches: P l.291; P l.287 (decision 12's five runs stay); the `optimizer` sheet; S l.230-234.
- Cost: -0.5 d. First needed: (b) before M1 for the workbook template, the rest at M2 and M4.

**A15. The reference point when feasible points are few**
- Today: "the point is frozen only after the first 10 feasible evaluations of the pooled designs" (P l.307). If the designs never hold 10, the point is never frozen, although phase 3 needs it. If it waits for backbone or densify rows, it depends on the engine, which breaks the comparison across engines the same paragraph promises.
- Change: the point is frozen when phase 1 ends, over the rows of phases 0 and 1 and the base row. With fewer than 10 feasible rows, the worst values and the range behind the 10 % margin both come from the converged rows. `run_manifest.json` records which rule set the point. In a benchmark it is frozen when phase 1 of every seed has ended.
- Price: with few feasible rows the point is looser, so differences in hypervolume look smaller.
- Touches: the decided paragraph at P l.307; S l.203.
- Cost: 0 d. First needed: M4.

**A16. Verification runs through E1; a tolerance for constraints; delivered files saved by the verify solve**
- (a) One path to HYSYS. F1 has no COM path of its own. Verification, the ε pairs and the drift check are E1 evaluations with origins `verify`, `eps_pair` and `drift_check`. They write ledger rows, are not counted by `solve_budget`, never train a model and get no recovery ladder. `verify` and `eps_pair` rows use the reporting tolerances; `drift_check` rows use the search tolerances. After a row at reporting tolerances E1 writes the search tolerances back, after the save where there is one. A failed verify is listed as unverified, as today. Figure: `F1 --> E1` replaces `F1 <--> HY`.
- (b) What F1 verifies. Today "Each archived point" is re-created (P l.309), and the archive is every feasible row. The candidates become the converged search rows whose worst scaled slack is at least -ε_g, defined in (c), and that no other such row beats by more than ε in every objective. F1 verifies them and reuses its stored `verify` rows. A row that fails verification is listed as unverified. It leaves the pool, and so does a row whose verified slack is below -ε_g. The set is then formed again, with verified metrics and slacks in place of the search values of verified rows, until it stops changing. The reported front is the ε-non-dominated subset of the verified points whose verified slack is at least -ε_g.
- (c) ε_g, the constraint counterpart of ε, measured on the same search-versus-verified pairs: per constraint, the 95th percentile of the difference in scaled slack, printed in the constraint's own unit. A verified slack within ±ε_g is marked `at_limit` and kept. Below -ε_g the point leaves the front and is listed. Why: COBYQA's solutions sit on active constraints, so without ε_g the verified front loses its optima to solver noise. Limit: the pairs are rows of phases 0 and 1, away from the active constraints, so ε_g is probably lenient.
- (d) Delivered files. Delete the search-time `SaveAs` (P l.258), the undefined `archive_candidate` and the `checkpoint` field (S l.262). When F1 verifies a candidate, the same evaluation saves the converged case. The file is named by the `eval_id` of the search row it verifies, is saved before the verify row is appended, and stays in the search folder. So every converged `verify` row has its file. The files of the front points are copied to the delivered `pareto/point_<eval_id>.hsc`. An `eps_pair` row (P l.309) saves nothing, so F1 solves a candidate from phases 0 and 1 once more. The file is at the reference feed, as today, and holds the reporting tolerances. `scale_factor` is in the point's record. Why: a file saved during the search holds a warm state at search tolerances, which is F1's named failure mode ("reports a point whose `.hsc` does not reproduce its metrics", P l.196). A file saved by the verify solve holds exactly the state whose metrics are reported.
- Price: only the candidates F1 verified have an `.hsc`, about 30 files in a cs4 search. Any other row is re-created from its x.
- Opt-in, +1 d at M4: a `deliver` row per front point, at the production target. Cold reopen, write x, multiply the feeds, a kinetic reactor volume (A2) and any declared absolute specification (A3) by `scale_factor`, solve at reporting tolerances, save. Its metrics must match the scaled verified metrics within ε, else the point carries a `scaling_mismatch` flag. This tests exact scaling on every front point, and the delivered file is then at the production target.
- Touches: the decided sentences at P l.307 ("every archived point stores ... `point_k.hsc`") and P l.309; P l.193, l.195, l.196, l.198, l.258, l.287, l.295, l.311; the outputs table (P l.225); S l.262; figure labels LED and OUT.
- Cost: +1 d. First needed: the origins at M2, the rest at M4.

### Outer loop

**A17. A bound edit is not a new base case; the rest of the outer loop is settled at M5**
- Today: P l.200 says every G3 record "bumps `base_case_id`: the GP and the archive restart per base case", so a bound change also restarts the search. S l.9 bumps on an accepted manifest diff only. The plan says two things.
- Change now: S l.9 stands. A `bound` edit is a row of `spec_edits.jsonl` in the search folder, applied by the router. `variables.json` is never rewritten: the bounds in force are its bounds with the bound rows so far. Rows outside a narrowed bound stay in the ledger, the models and the archive. Only a manifest edit makes a new base case.
- Left for M5: six questions about manifest edits and the G3 trigger, each with the answer this review proposes. They are listed after Part C. None needs a decision now: G3 is built at M5 and acts only on repeated failure.
- Touches now: the bold clause at P l.200; S l.9; figure edge `G3 -. bound change .-> C3`, which becomes an edit the router applies.
- Cost: 0 d now. About +3 d at M5 if all six answers are adopted. First needed: M5.

### Build order

**A18. Build M4 before M3**
- Order: M1, M2, M4, M3, M5, M6. The milestone names stay. E4 and the narrative of F2 move into the M3 cell.
- Why: the verified cs4 front is the main result. Today it waits for the LLM set-up agents (M3, 3-4 weeks). M1, M2 and M4 need no LLM agent: hand-written manifests and the default config are enough.
- Guard: M4 is time-boxed to its three weeks. M3 starts when they end, even if densification is unfinished. The cs5 afternoon of A1 already tests the second case at M1.
- Price: the first run from a sketch with no hand-written manifest comes about 3 weeks later.
- This decision can wait until the end of M2.
- Touches: section 8; P l.358; P l.335 ("before building the optimizer" becomes "before the optimizer runs on the output of C3").
- Cost: 0 d. First needed: the end of M2.

## Part B. Contract completions (one approval for the block)

Each entry states a rule the plan needs and does not give, or gives twice. None changes a decision. B8 removes one rung of G2's ladder, B9 gives C2's `MISSING` entries one pass back through C1.1, and B7 adds a workbook row. Any entry can be struck on its own. A clause that names an A item falls with a no to that item; the rest of the entry stands.

**B1. One ledger row per solved point.** E1 is the only writer of `evaluations.jsonl` and appends one row for every point it solves, failures included. Today the pseudo-code returns `FAILED` (P l.249) before its only append (P l.257), although the classifier trains on failures. A converged point with no product flow has no `scale_factor`. It is written as a stage-1 failure with label `no_product`, which joins the labels of S l.246 and gets no recovery ladder.

**B2. Two row families, and the values of `origin`.** Search rows have origin `base`, `screening`, `init`, `backbone` or `densify`. They are counted by `solve_budget`, are training data and are archive members when feasible. Check rows have origin `verify`, `eps_pair` or `drift_check` (and `deliver`, with the opt-in of A16). They carry `verifies: <eval_id>`, are not counted and never train a model. `solve_budget` counts search rows, not solver calls: the retries of the recovery ladder stay inside one row. `backbone_evals_per_run` counts COBYQA calls, a start served from the ledger included (A12).

**B3. Model inputs.** Every row lists every candidate variable, and the requested values are stored in the variables' own units. The GPs and the classifier take all candidates as inputs, scaled by the bounds of `variables.json` and not by the data range. After screening, every proposal holds a dropped variable at its manifest value. Warm starts, trust-region centres and drift-check subjects are chosen among the rows that do the same (origin `base`, `init`, `backbone`, `densify`). Morris rows stay training data and archive members, so "labels from every phase" (P l.275) stays true.

**B4. Trust-region success, and an end for a region that proposes nothing new.** A success is the first feasible row, a feasible row that raises the current base case's hypervolume by more than a relative 1e-3 or from zero, or, while no feasible row exists, a row that lowers the least total violation. Every other row is a failure. So is a proposal served from the ledger. A collapse during which no new row was written ends the loop, and the reason is recorded. Success tolerance 3 and failure tolerance max(4, d) are TuRBO's published constants and stay in code.

**B5. Backbone with no feasible point.** A run then starts from the least-violating converged search row. With fewer than two feasible rows, the ideal and the nadir come from the converged rows, and the cap pair of the fifth run is placed in the largest gap of their non-dominated subset.

**B6. Drift check.** No drift test in phases 0 and 1: the ε pairs record the warm-versus-cold difference there. It starts with phase 2. Its subject is the best point of the running backbone run in phase 2 and the trust-region centre in phase 3. The 1 % test divides by each metric's range over the row set of A15, fixed when phase 1 ends. A drift check that fails stage 1 counts as drift. The ε and ε_g pairs are `eps_pair` rows. They are measured right after phase 1 and include the base row.

**B7. `HysysSession` limits.** `eval_timeout_s` is an absolute workbook value in seconds, fixed at M1 at a multiple of the slowest failed solve measured. It replaces "set from the measured failure time" (P l.198, l.262). A timed-out point is retried once from a reopened base, then written with label `timeout`. In phase 2 that ends the running COBYQA run, by the plan's own rule (P l.287). Three consecutive restarts with no completed solve end the run with an error (A9).

**B8. G2 ladder.** Remove the rung "loosen the recycle sensitivities" (P l.199, l.343). P l.301 says tolerances "are **not** loosened during the search unless M2 measures a material saving". The rung loosens them without that measurement. After a rung that changed a solver setting, E1 writes the search settings back before the next row.

**B9. `MISSING` entries, once around.** P l.185 routes C2's `MISSING` entries to C1.1 and gives no pass count. Code copies the entries to the design basis. C1.1 and C2 each run once more. An entry still missing is stop (a).

**B10. Round limits.** D1.2 keeps three rounds (P l.190). The count restarts after an applied answer. A manifest hash that was already tried at the gate is refused and counts as a round. Earlier rows of `spec_edits.jsonl` are shown to D1.2 and G3.

## Part C. Milestone notes (no approval needed; they follow from A and B)

- **M1.** Probe 10 includes the volume write (A2). The column test tries both third specifications (A3). The GUI afternoon on cs5 is here (A1). `eval_timeout_s` is fixed (B7). `purity_min` is in the constraint catalogue (A1, A8). `run_name` is in the workbook template (A11d). The validator lists which extensive values a manifest may hold (P l.279).
- **M2.** The lookup is tested on the fake backend: the same request twice writes one row (A12). The base row is compared with the regression `.hsc` of M1 (P l.351; A13a). The analytic harness also runs at about 2 % and at 0 % feasible (A13, B5). On the first cs4 Morris run the kept set is recomputed from 4 and from 6 of the 10 trajectories, which fixes `morris_r`. An offline refit without the Morris rows tests B3.
- **M4.** F1 and F2 run on fake ledgers with 0, 1 and 2 feasible points (A13). The opt-ins of A13 and A16 are decided here.
- **M3.** C3 takes its place after the gate (A8c). C1.1's sampling rule and the tools argument of `llm.py` are fixed. F2 cites table cell ids.
- **M5.** The six outer-loop questions below are answered before G3 is built. G3 tests: a fake-backend test of the trigger and the router, one hand-written `stage_count` edit on real HDA, seeded faults on cs4.

## Workbook rows

| Row | Sheet | Change | Item |
|---|---|---|---|
| `run_name` | `run` | new, required | A11d |
| `eval_timeout_s` | `optimizer` | new | B7 |
| `tr_collapses` | `optimizer` | deleted | A14b |

A row `g3_max_edits` waits for M5 (A17). Rule for later rows: a run limit that differs per case gets a row. An algorithm constant stays in code. "Three consecutive restarts" (B7) is such a constant.

## A healthy cs4 run under these rules (budget 400)

With A2 there are 7 candidates and 6 kept. Without A2 there are 6 candidates and 70 screening rows.

| Phase | Search rows |
|---|---|
| Base row (A13a) | 1 |
| 0. Morris, 10 x (7 + 1) | 80 |
| 1. Sobol, 2 x (6 + 1) | 14 |
| 2. Backbone, five COBYQA runs of 30 calls, each start served from the ledger | up to 145 |
| 3. Densification | at least 160 |

Check rows are not counted: about 95 ε pairs, about 12 drift checks and about 30 verify rows, so about 137. Solve time is about 2 minutes for the 400 search rows and about 10 minutes for the check rows. Acquisition in phase 3 adds seconds to tens of seconds per point, so half an hour to over an hour in all. The M2 harness measures it.

## Questions M5 answers before G3 is built (A17)

Each line ends with the answer this review proposes. None is decided now.

1. What follows a manifest edit? No second Morris, and E4 is not called again. The kept set is reused for the handles that survive. A base row and a Sobol design on the kept variables give the new base case its first rows. The backbone runs not yet started and densification then run on it. The router refuses a manifest edit that adds or removes a variable handle, and a bound row that excludes the base case's initial values.
2. What if the new base case fails the gate? The edit is recorded as failed, the parent base case is reopened and the search continues on it. D1.2 is not called.
3. What belongs to a base case, and what to the search? The models, the archive, the trust region and the plateau rule belong to the base case. The budget, the reference point (P l.307), ε and ε_g belong to the search.
4. One reported front, or one per base case? One: the verified ε-non-dominated union, each point with its `base_case_id` and verified from its own base case's file.
5. Who calls G3, and how often? A deterministic rule of G1, checked at phase boundaries, between backbone runs and after every densify row, never inside a COBYQA run. A workbook row `g3_max_edits` limits the records in one search. Stop (d) is left only by an answer.
6. How does a re-run replay stored edits? Each record gains an `after_eval_id` field (S l.214-218). A stored edit is applied after the row it names, and edits recorded during densification are applied in order when phase 3 is entered. The trigger is not evaluated over stored rows.

## Deferred, not proposed now

- M6 benchmark protocol: phases 0 and 1 of every seed run first, the reference point is frozen over the pooled rows (A15), then each seed continues, its first two phases served by the lookup (A12). The M6 cell names the manifests used.
- M5 feed-stage rule after a stage-count edit: round(feed x N_new / N_old).
- M6, optional: re-evaluate the verified cs4 front at other stage counts. In a healthy run G3 never acts, so the trade-off between stages and reflux is not searched. That is decision 6 and it is left as decided.
- M3: wire the fork's LLM call log into the run folder.
- Not planned: re-costing a stored ledger under changed utility prices or cost factors. Such a change is a new search (A11).

## Judged sound and left unchanged

- The LLM stays outside the inner numeric loop.
- The two-stage gate, with failures kept as labels.
- `HysysSession` as the one owner of COM.
- Exact feed scaling in place of an Adjust block.
- The settings freeze.
- Verification from `base.hsc`.
- The order of the four phases; Sobol at 2(d + 1); 30 evaluations per backbone run.
- Decision 6, with G3 as the only mover of the structural tier.
- One frozen reference point.
- Hand-written manifests first.
- A plain Python driver, with no agent framework.

## How this list was checked

- The list went through four drafts. Each of the first three was read against the plan and the schemas by independent reviewers: a re-run trace, an outer-loop trace, a sceptic who argued for "no change", and a first-time reader.
- The fourth draft was checked by two reviewers, one on the agent chain and the inner loop, one on the re-run rules and the header arithmetic. Both judged it fit to show after small edits. Those edits are in this text. They were not checked again.
- A8(c) and the default of A16(d) entered with the fourth draft, so only the last check covers them.
- No HYSYS run was made in this review. A1, A2 and A3 each depend on an M1 test: the cs5 afternoon, probe 10 and the column test.
- The day costs are estimates of this review, not measurements.
