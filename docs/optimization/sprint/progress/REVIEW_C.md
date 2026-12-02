State: read `sprint/int-gen-1` at 7446ff5 (build of Wed 2 Dec 17:45; detached in `C:\work\wt_c_review_code`); area 1 of 6 done, area 2 next; 2026-12-02 18:08 UTC (read with `date -u`).

# REVIEW_C: the outside reviewer's note (machine C)

Branch `sprint/c-review`, folder `C:\work\wt_c_review`. Code read in `C:\work\wt_c_review_code` (made once with `git worktree add --detach`; nothing is edited or committed there). Rules: `RULES.md` section 4 (the reviewer's row) and amendment 16C. This note sends nothing to any stream: the advising session reads it and passes on what it accepts.

## Resume

- Read first, at the head of `origin/sprint/dec7` (c75f8ad): `RULES.md`, `STRUCTURE.md`, `ACCEPTANCE.md`, `KNOWLEDGE_FLOW.md`, `USER_SHEET.md`, `PARTS.md`, `briefs/AMENDMENTS.md` 10 to 19. Of `FREEZE.md` only the section "Development cases".
- Areas: 1 code for one case on the chain's path; 2 pre-feeding; 3 named stops; 4 the acceptance checker against `ACCEPTANCE.md`; 5 records of `PARTS.md` section 3; 6 tests that a wrong implementation would pass.
- Done: area 1 (at 7446ff5). Read on the path, with no finding beyond those below: `tools/sprint/run_case.py` (stage list, flags, deadlines, checks, prompt audit; it holds no case value), `spec_loop/stage.py` (start pair, feed read, export parts), `spec_loop/templates.py`, `spec_loop/column_step.py`, `spec_loop/case.py`, `spec_loop/values_agent.py` (reader prompt), `spec_loop/d0_driver.py` (package aliases, column draw, utility rule, condenser type), `spec_loop/accept.py` (export parts), `plain_base.export_chain`, `agents/basis_agent.py` (package list, stage hint), `agents/instructions/basis.md`, `case_basis.py` (column rules), `reaction_step.py` (kinetics conversion), `completion.py` (the two reactor members), `agents/a1_slots.py`, `screening_sizing.py` (type table), `run_search._default_engine`, `metrics_engine.py` (cs4 branches). The closed lists that `STRUCTURE.md` sections 1 and 11 state (two packages, the bed menu, one column, the template types) are not repeated as findings.
- Areas 3, 4 and 6 each have one read-only review agent of this session (started 17:58 UTC), at 7446ff5. Their findings enter this note only after I check each against the code.
- Next: area 2, then area 5; then the agents' areas 3, 4 and 6.

## Findings (the 20 most serious; most serious first)

### R1. should fix: the column's start assumes the product leaves at the top
- Where: `sketch2sim/optim/spec_loop/stage.py:815` (`keys_of`), with `spec_loop/templates.py:470` (`start_pair`) and `spec_loop/column_step.py:192` (`fallback_params`); `case_basis.py:17` (the column rules take every `x` as the light key's fraction).
- Objection: the start pair takes the product component as the light key that goes overhead: the heavy key is "the component that boils next above it", and the distillate rate is D = F z / x_D. A product drawn at the bottom gets either the named stop `no_heavy_key` (whenever the product is the heaviest component, as in any binary column whose heavier component is the product) or a start that sends the product's whole flow overhead. D0 traces the right draw (`d0_driver.py:821`, `_column_draw`), but the start never reads it. The heavy key is also chosen among all components of the case, not among those in the column's feed. Severity: a blocker for any test whose product leaves at the bottom; I may not read the tests to tell.
- Evidence: read `stage.py` 815 to 861 and 1145 to 1199 at 7446ff5 (`keys_of(component, boiling)`, then `start_proposals(..., x_distillate=purity, ...)`); `templates.py` 470 to 491; `column_step.py` 192 to 220; `d0_driver.py` 821 to 864 and 973 to 983 (each D0 specification carries its `draw`); the fork build gives each column product a role (`d0_driver.py:414`). A grep of `stage.py` for `draw` and `bottom` finds nothing on the start's path. All three development cases take the product overhead (cs4 and its separation section: benzene; Oracle 3: n-Pentane, stream `10`, its lightest component), so no run has met a bottoms product.
- Owner: B-S1 (`stage.py`, `templates.py`, `column_step.py`); C-CB if `case_basis.py`'s rules are to take a bottoms key.
- Request: B-S1, read the side of the product's draw (the column product role that `_column_draw` reaches) into the start pair. For a product at the bottom, take the product as the heavy key, the next lighter component of the column's feed as the light key, and the distillate from the light key's balance; or, until that rule exists, make "product at the bottom" its own named stop with a question. Add a stand-in test: a binary column whose heavier component is the product, which today's start fails.

### R2. should fix: the search command's cost engine is a bench module with branches on cs4 by name
- Where: `sketch2sim/optim/run_search.py:793` (`_default_engine` returns `metrics_engine.MetricsEngine(..., costing_scope="screening")`); `metrics_engine.py:1241`, `:1803`, `:2505`.
- Objection: amendment 19, 19.3 D1 makes `metrics_engine.py` a bench module, and `STRUCTURE.md` section 10 keeps bench modules off the path; at 7446ff5 the search of record still builds its engine from it. The engine computes a strict CapEx beside the screening value only when the plan's unit set equals `sizing.CS4_COST_TABLE`'s (line 1241), and a purge-combustion CO2 only for a tee split to `S16` with the variable `purge` (lines 1803 and 2505). These reach the breakdown, not the three objectives (lines 2024 to 2057), so a cs4 run's record differs from another case's by case identity, not by its inputs.
- Evidence: read `run_search.py` 758 to 799; `metrics_engine.py` 1239 to 1250, 1799 to 1830, 2024 to 2057, 2500 to 2521. `sketch2sim/optim/cost_engine.py` does not exist at 7446ff5 (directory listing).
- Owner: A-S2 (19.3 D1 and D2); A-S1 (19.3 D3).
- Request: tracked by amendment 19, 19.3, steps (2) to (4). A-S2, land `cost_engine.py` and E1's admission by scope; A-S1, point `_default_engine` at it. Until then, every `PARTS.md` row that runs the search says that its engine is a bench module.

### R3. note: a liquid-phase or reversible reaction is a named stop that `STRUCTURE.md` section 11 does not state
- Where: `sketch2sim/optim/reaction_step.py:302` (`GAS_REGIMES`), `:304` (rate per bed or reactor volume only), `:318` (one frequency factor and one activation term per set), `:353` (`phase=VAPOUR_PHASE`); `design_basis.py:430` (`regime` is `homogeneous_gas`, `heterogeneous_catalytic` or `unknown`).
- Objection: the reaction step builds only forward power laws in the gas phase: a liquid-phase reaction, a reaction rate given per catalyst mass or void volume, or a law with a reverse term stops with a question. That is a named stop, not a silent skip, but section 11, item 3 says only "kinetics that the user gives, in plug-flow beds", so a reader of the paper would not know that cs4's kind of reaction (gas phase, catalytic, irreversible) is the only kind the step builds.
- Evidence: read `reaction_step.py` 40 to 70 and 296 to 354; `design_basis.py` 424 to 470.
- Owner: R-S1 (`reaction_step.py`); the advising session for `STRUCTURE.md` section 11.
- Request: advising session, add to `STRUCTURE.md` section 11, item 3: "gas phase only; forward power laws only; rate per bed or reactor volume only (`reaction_step.build_law`)".

### R4. note: the basis instruction picks cs4's bed arrangement from the reactor's inlet pattern
- Where: `sketch2sim/optim/agents/instructions/basis.md:26`.
- Objection: "Choose two beds with a cold-shot mixer between them only when the reactor has exactly two inlets, one of which is a cold shot" is cs4's arrangement written as a rule of the drawing's pattern. So the two-bed answer on cs4 (`PARTS.md` P2: R-101 `conversion_reactor_as_two_beds`) follows from the instruction and shows no choice of the agent. A reactor with two reactant feeds and no cold shot has no line (`conversion_reactor_as_pfr` takes every feed: `completion.py:1450`).
- Evidence: read `basis.md` lines 21 to 31 at 7446ff5; `completion.py` 1372 to 1480. `KNOWLEDGE_FLOW.md` item 8 says the menu was made for cs4, not that the instruction picks from it by pattern.
- Owner: B-S2 (`basis.md`); the advising session (`KNOWLEDGE_FLOW.md`, `PROMPT_READING.md`).
- Request: B-S2, give `basis.md` a line for a reactor with several feeds and no cold shot. Advising session, say in `KNOWLEDGE_FLOW.md` item 8, and in `PROMPT_READING.md` when it is written, that `basis.md` line 26 fixes the bed count from the inlet pattern.

## Answered or moved

(none yet)
