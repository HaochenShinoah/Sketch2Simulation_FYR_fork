# Manifest schemas (the data contracts between the new agents)

Version 0.4 (2026-11-09; applies the thirteen decisions of 2026-11-08 and 2026-11-09: purity pinned, CO2e per tonne, no financial objective with the financial parameters as set values, no review stages, one behaviour per choice, one settings workbook). Companion to `AGENT_STRUCTURE_PLAN.md` section 6. One workbook carries every set value into a run (section 10), three files carry a run from the fork's artifacts to the optimizer, three record what the loop did, two carry every LLM-proposed action to the deterministic code that applies it, and one describes the knowledge-base rows. Every number is a **quantity** `{value, unit, provenance, confidence}` so that a reviewer can see where it came from. Values in the examples are **illustrative placeholders** for the toluene HDA case (cs4, run `cs4_v12`); milestone M1 fills them from Turton et al. (chapter 1 example) and Douglas (1988).

Provenance vocabulary: `drawing` (read off the sketch by C1; `drawing:<text>` names the drawn label used, as in `drawing:hps`), `user` (given in `answers.json` on a re-run), `workbook:<sheet>.<key>` (a set value read from the settings workbook by C0, section 10; a blank required row that C1.1 fills keeps the `lit:` or `kb:` provenance of its source and is listed in `settings_resolved.json`), `kb:<row>` (knowledge base row), `lit:<citation or URL>` (Knowledge Agent search), `default:<rule>` (documented default), `derived:<rule>` (computed from other fields), `missing`. A source note marked "restated" was not read at the source for these documents (it comes from a secondary text or from recollection) and is checked on the page before it is quoted (plan section 10.2).

Bound and value classes (who may change them): `hard` (never relaxed: metallurgy, flammability, design margins, user-stated limits), `drawing` (frozen as initial values, widened only by a user note or answer), `heuristic` (design rules; G3 may move them), `guess` (LLM proposal without a source; bounds only, listed first in the report, the first rows G3 may move).

Identity: every run has a `run_id`; every accepted specification manifest has a `manifest_sha256`; every converged base case has a `base_case_id` (bumped on every accepted manifest diff, so points are traceable to the model they were evaluated on).

## 1. `design_basis.json` (C1 → C1.1)

```json
{
  "case": "Toluene Hydrodealkylation",
  "source_run": "C:/work/Sketch2Simulation_FYR_fork/outputs/cs4_v12",
  "product": {
    "name": "Benzene", "stream_id": "S15",
    "target": {"value": 100000, "unit": "t/y", "provenance": "workbook:run.production_target"},
    "operating_hours": {"value": 8000, "unit": "h/y", "provenance": "workbook:run.operating_hours"},
    "purity_min": {"value": 0.995, "unit": "mol fraction", "provenance": "workbook:run.purity_min", "note": "pinned as the column's purity specification (decided); read back as a stage-1 check, never a slack; a blank run.purity_min is filled by C1.1 with the standard grade and a lit: source, or the run stops"}
  },
  "components": {
    "feeds": ["Toluene", "Hydrogen", "Methane"],
    "reaction_species": ["Toluene", "Hydrogen", "Benzene", "Methane"],
    "products": ["Benzene"],
    "combustion": [],
    "required": ["Hydrogen", "Methane", "Benzene", "Toluene"],
    "note": "the fork's cs4 package holds Toluene, Hydrogen, Fuel Gas, Air: Benzene and Methane are added by D0 (the four components of Turton's chapter-1 HDA case; no biphenyl, because the design basis has the single HDA reaction and the drawn flowsheet recycles the column bottoms to V-101, so a heavy by-product would have no outlet); Fuel Gas and Air are dropped once the fired heater is substituted (Components.Remove is not yet exercised; they stay unused if removal is refused)"
  },
  "feeds": [
    {"stream_id": "S1", "name": "Toluene", "composition": {"Toluene": 1.0},
     "T": {"value": 25, "unit": "C", "provenance": "lit:Turton ch.1"},
     "P": {"value": 190, "unit": "kPa", "provenance": "lit:Turton ch.1"},
     "flow": {"value": 108.7, "unit": "kgmole/h", "provenance": "lit:Turton ch.1 (reference feed from the textbook base case; scaled to the target after the solve)"}},
    {"stream_id": "S3", "name": "Hydrogen", "composition": {"Hydrogen": 0.95, "Methane": 0.05},
     "T": {"value": 25, "unit": "C", "provenance": "lit:Turton ch.1"},
     "P": {"value": 2550, "unit": "kPa", "provenance": "lit:Turton ch.1"},
     "flow": {"value": 300, "unit": "kgmole/h", "provenance": "lit:Turton ch.1 (reference feed from the textbook base case; C3 makes its ratio to the toluene feed, 2.76, the tunable H2_to_tol_fresh)"}}
  ],
  "reactions": [
    {"name": "HDA", "type": "kinetic",
     "stoichiometry": {"Toluene": -1, "Hydrogen": -1, "Benzene": 1, "Methane": 1},
     "base_component": "Toluene",
     "kinetics": {"form": "r = k0 exp(-Ea/RT) C_Toluene C_Hydrogen^0.5", "k0": null, "Ea": null, "units": null,
                  "provenance": "lit:<rate law and source filled by C1.1 at M3; a published HDA rate law exists (Zimmerman & York, as used in Luyben's HDA studies)>", "confidence": null,
                  "policy": "decided: kinetics with a source -> kinetic reactor, volume in the structural tier, conversion an output; no kinetics found -> the run stops with questions.json asking for a rate law or a conversion the user fixes"},
     "conversion": {"value": 75, "unit": "%", "provenance": "lit:Douglas 1988", "confidence": 0.6,
                    "role": "initial value only: starting point for the reactor volume; never a specification and never a metric input"}}
  ],
  "operating_windows": [
    {"unit_id": "H-101", "variable": "outlet_temperature", "min": 600, "max": 650, "unit": "C",
     "provenance": "lit:Douglas 1988", "confidence": 0.6, "class": "heuristic"},
    {"unit_id": "R-101", "variable": "outlet_temperature", "max": 700, "unit": "C",
     "provenance": "lit:Douglas 1988 (coking)", "confidence": 0.7, "class": "hard",
     "note": "an outcome constraint on the adiabatic reactor, not a specification"},
    {"unit_id": "R-101", "variable": "pressure", "min": 2500, "max": 3500, "unit": "kPa",
     "provenance": "kb:reactor/hda/pressure", "confidence": 0.5, "class": "heuristic"},
    {"unit_id": "R-101", "variable": "inlet_H2_to_aromatics_ratio", "min": 5, "unit": "mol/mol",
     "provenance": "lit:Araujo et al. 2007", "confidence": 0.7, "class": "hard"}
  ],
  "utilities": {"source": "copied by C1 from settings_resolved.json: sheet utilities, sizing.dT_min_C, and the fuel from the prices row with role fuel (decision 13); C2's utility-assignment rule and C3's temperature bounds, constraints and slack scales read them here",
                "cooling_water": {"supply_T": 30, "return_T": 40, "unit": "C", "provenance": "workbook:utilities.Cooling Water"},
                "steam_levels": {"LP": {"value": 160, "unit": "C", "provenance": "workbook:utilities.LP Steam"}, "MP": {"value": 184, "unit": "C", "provenance": "workbook:utilities.MP Steam"}, "HP": {"value": 254, "unit": "C", "provenance": "workbook:utilities.HP Steam"}},
                "fuel": {"value": "natural_gas", "provenance": "workbook:prices.natural_gas"},
                "refrigeration": {"supply_T": "…", "return_T": "…", "unit": "C", "provenance": "workbook:utilities.Refrigeration"},
                "dT_min": {"value": 10, "unit": "K", "provenance": "workbook:sizing.dT_min_C"},
                "note": "shipped template values from Turton Table 8.3 (restated; checked against the book when the template is filled at M1); the v0.3 schemas example's 45 C return and 125 / 175 / 250 C levels had no source"},
  "prices": {"source": "settings_resolved.json, sheet prices (decision 13): the design basis carries no price values",
             "required_materials": ["toluene", "hydrogen", "natural_gas"],
             "required_without_value": ["prices.toluene", "prices.hydrogen"],
             "note": "a material is required when it is a feed, a sold by-product or the fuel of the design basis; C1 lists them, and a required material with no value or no row is filled by C1.1 with a source or stops the run; no product price: OpEx is utilities + raw materials - by-product credits and there is no revenue metric (decision 4); purge gas is credited at the fuel price"},
  "notes": [],
  "missing": [],
  "stop_rule": "a required datum still missing after C1.1 (kinetics, a feed composition, a purity grade, a required price) ends the run with questions.json at C1.1, before HYSYS starts; nothing in missing may remain when C2 runs",
  "drawing_facts": [{"text": "hps", "near": "E-101", "interpretation": "feed preheater uses high-pressure steam", "provenance": "drawing", "consumer": "units.E-101.energy_stream.utility"}]
}
```

Rules: C1 may only write `drawing`, `user`, `workbook:` or `missing` (a feed flow neither drawn nor given is `missing`; C1.1 fills it from a textbook base case with `lit:`, or else with `default:` a reference feed from the target and the stoichiometry); C1.1 may only fill `missing` entries (in the design basis, among the workbook's blank required rows and among the required prices with no value), with `lit:` or `kb:` provenance (`default:` only for values held in the design basis itself, never for a workbook row or a price, since those fills are written to `settings_resolved.json`), and must cite; a required entry still `missing` after C1.1 stops the run with `questions.json`. The example shows the file after C1.1, so `missing` is empty and C1's list of unpriced materials stays in `prices.required_without_value`. The user's `answers.json` on a re-run may overwrite any design-basis entry that is not a set value of `settings_resolved.json` (provenance becomes `user`). A set value (the production target, the operating hours, the purity, a utility level or a price, including a blank row that C1.1 filled) changes only through its row in the workbook and keeps provenance `workbook:`. Either way, the re-run repeats the whole chain C0 → C3, and C0 re-reads the workbook, its `answers_file` row included. There is no review stage (decided).

## 2. `spec_manifest.json` (C2 → D0/D1; edited only through `spec_edit.json`)

One entry per stream and unit of the fork's IR, keyed by IR id, with the HYSYS object name from `step9_topology.json`. `role` is `fixed` (a design decision), `tunable` (a continuous decision variable, listed in `variables.json.variables` by `variable_id`; validation fails if a tunable has no variable or a variable no tunable), `structural` (a structural-tier variable, listed in `variables.json.structural_tier` by `variable_id`: a column stage count or a kinetic reactor's volume; not in the optimizer's `x` in round one, changed between runs by G3, whose edit bumps `base_case_id`; the same one-to-one validation applies), `derived` (computed from other fields), or `estimate` (initial guess for a tear stream).

```json
{
  "manifest_sha256": "<filled by the validator>",
  "name_map_source": "logs/cs4_v12/step9_topology.json",
  "component_order": "<written by D0 from pkg.Components.Names after completion, never typed by hand>",
  "completion": {
    "add_components": ["Benzene", "Methane"],
    "remove_components": ["Fuel Gas", "Air"],
    "substitute_units": [{"unit_id": "H-101", "from": "dynamicfiredheaterop", "to": "heaterop", "reason": "the dynamic furnace never solves in steady state (verified)", "fuel_accounting": "metrics engine: duty / furnace efficiency (workbook:utilities.Fired Heat), fuel priced at workbook:prices.natural_gas"},
                         {"unit_id": "R-101", "from": "conversionreactorop", "to": "pfreactorop", "reason": "kinetics with a source found (decided policy): kinetic reactor, volume in the structural tier", "status": "COM path to verify in M1 probe 10 (kinetic reaction sets are verified, a solved kinetic reactor is not)"}],
    "energy_streams": [{"unit_id": "P-101A/B"}, {"unit_id": "E-101"}, {"unit_id": "H-101"}, {"unit_id": "C-101A/B"}, {"unit_id": "E-102"}, {"unit_id": "E-103"}, {"unit_id": "E-105"}, {"unit_id": "R-101", "existing": "E-R-101 Reactor"}],
    "tears": [
      {"stream_id": "S8", "name": "Separator Gas", "cuts": "recycle gas + quench gas loop", "recycle_unit": "RCY-1",
       "estimate": {"T": 40, "P": 2500, "unit_T": "C", "unit_P": "kPa", "molar_flow": 2000, "composition": {"Hydrogen": 0.6, "Methane": 0.4}}},
      {"stream_id": "S11", "name": "Column Bottoms", "cuts": "toluene recycle to V-101", "recycle_unit": "RCY-2",
       "estimate": {"T": 140, "P": 200, "unit_T": "C", "unit_P": "kPa", "molar_flow": 35, "composition": {"Toluene": 0.95, "Benzene": 0.05}}}
    ],
    "preflight": ["no column with external condenser or reboiler units", "no unattached streams", "every product and reaction species in the package", "every tear cuts a cycle of the IR graph"]
  },
  "streams": {
    "S1": {"hysys_name": "Toluene", "T": {"value": 25, "unit": "C", "role": "fixed"}, "P": {"value": 190, "unit": "kPa", "role": "fixed"},
           "molar_flow": {"value": 108.7, "unit": "kgmole/h", "role": "fixed", "note": "reference feed; the production target is met by exact scaling after the solve"}, "composition": {"Toluene": 1.0}},
    "S3": {"hysys_name": "Hydrogen", "T": {"value": 25, "unit": "C", "role": "fixed"}, "P": {"value": 2550, "unit": "kPa", "role": "fixed"},
           "molar_flow": {"value": 300, "unit": "kgmole/h", "role": "tunable", "variable_id": "H2_to_tol_fresh", "note": "2.76 x the reference toluene feed of 108.7 kgmole/h"}, "composition": {"Hydrogen": 0.95, "Methane": 0.05}}
  },
  "units": {
    "E-101": {"hysys_name": "E-101 Feed Preheater", "type": "heaterop",
              "specs": {"PressureDrop": {"value": 30, "unit": "kPa", "role": "fixed"},
                        "product_temperature": {"value": 225, "unit": "C", "role": "fixed", "note": "candidate variable (preheat split between HP steam and fired heat) left out of this example after the Morris screening; a run that keeps it adds E101_Tout to variables.json"}},
              "energy_stream": {"hysys_name": "Q-E-101", "utility": "HP Steam", "provenance": "drawing:hps", "confidence": 0.9}},
    "H-101": {"hysys_name": "H-101 Feed Heater", "type": "heaterop (substituted)",
              "specs": {"PressureDrop": {"value": 70, "unit": "kPa", "role": "fixed"},
                        "product_temperature": {"value": 620, "unit": "C", "role": "tunable", "variable_id": "H101_Tout"}},
              "energy_stream": {"hysys_name": "Q-H-101", "utility": "Fired Heat (1000)", "provenance": "derived:fired heater on the drawing", "confidence": 1.0}},
    "R-101": {"hysys_name": "R-101 Reactor", "type": "pfreactorop (substituted)", "reaction_set": "HDA", "mode": "adiabatic",
              "specs": {"PressureDrop": {"value": 0, "unit": "kPa", "role": "fixed"},
                        "energy_stream_duty": {"value": 0, "unit": "kW", "role": "fixed", "note": "adiabatic: the outlet temperature is a result, gated by the 700 C limit"},
                        "volume": {"value": 9.6, "unit": "m3", "role": "structural", "variable_id": "R101_V", "provenance": "derived:PFR design equation at the 75 % starting conversion (placeholder until M1)", "note": "scaled with the feed by the exact-scaling rule (residence time is the intensive quantity); conversion is an output"}},
              "energy_stream": {"hysys_name": "E-R-101 Reactor", "utility": null}},
    "E-102": {"hysys_name": "E-102 Reactor Effluent Cooler", "type": "coolerop",
              "specs": {"PressureDrop": {"value": 30, "unit": "kPa", "role": "fixed"},
                        "product_temperature": {"value": 45, "unit": "C", "role": "tunable", "variable_id": "E102_Tout"}},
              "energy_stream": {"hysys_name": "Q-E-102", "utility": "Cooling Water", "provenance": "derived:cheapest utility clearing the outlet by dT_min", "confidence": 0.8}},
    "T-101": {"hysys_name": "T-101 Benzene Column", "type": "distillation", "condenser_type": "partial",
              "dof_rule": "2 specs + 1 per additional overhead product: vapour vent (S19) and liquid distillate (Benzene Product) -> 3 active specs (purity, recovery, vapour rate)",
              "pressures": {"top": {"value": 230, "unit": "kPa", "role": "tunable", "variable_id": "T101_P"},
                            "bottom": {"value": 260, "unit": "kPa", "role": "derived:top+30"}},
              "stages": {"value": 30, "role": "structural", "variable_id": "T101_N", "note": "round one: changed between runs by G3", "lower_bound_rule": "about 2 x N_min from the FUG pre-computation at the pinned purity and the highest allowed recovery"},
              "feed_stage": {"value": 15, "role": "derived:N/2", "status": "verified on a standalone column (probe 8): DeleteFeedStream + AddFeedStream at the new stage, then re-specify; SpecifyFeedLocation is accepted without effect; T-101's feed is an upstream product, so the re-attachment goes through the fork's swap helper (M1 probe)"},
              "specs": [{"name": "Benzene purity", "type": "clmcompfracspec", "component": "Benzene", "draw": "Benzene Product (bound through the column-internal copy, cf.MaterialStreams.Item)",
                         "goal": 0.995, "active": true, "role": "fixed", "source": "design_basis.product.purity_min", "note": "purity pinned (decided): on-spec by construction; a column that cannot reach it does not converge (stage-1 failure, about 8.7 s, probe 9)"},
                        {"name": "Benzene recovery", "type": "clmcomprecoveryspec", "component": "Benzene", "draw": "Benzene Product (bound through the column-internal copy, cf.MaterialStreams.Item)",
                         "goal": 0.98, "active": true, "role": "tunable", "variable_id": "T101_rec", "status": "verified (probe 9): created with Specifications.Add, bound with IncludedComponents.Add and SpecifiedDraw, converged"},
                        {"name": "Ovhd Vap Rate", "type": "template", "goal": {"value": 2, "unit": "kgmole/h"}, "active": true, "role": "derived:vent of dissolved light gases"},
                        {"name": "Reflux Ratio", "type": "template", "goal": 1.5, "active": false, "role": "startup only: active with the distillate rate for the first convergence, then deactivated; the reflux ratio is an output (decided)"},
                        {"name": "Distillate Rate", "type": "template", "goal": {"value": 105, "unit": "kgmole/h"}, "active": false, "role": "startup only: derived from the recovery goal and the benzene in the column feed, active with the reflux ratio for the first convergence, then deactivated"}],
              "energy_streams": {"condenser": {"hysys_name": "Q-Condenser", "utility": "Cooling Water"}, "reboiler": {"hysys_name": "Q-Reboiler", "utility": "MP Steam"}}},
    "TEE_FROM_V-102_OVERHEAD": {"hysys_name": "Tee from V-102 (overhead)", "type": "teeop",
              "splits": [{"to": "S8", "fraction": 0.9}, {"to": "S16", "fraction": 0.1, "role": "tunable", "variable_id": "purge"}]},
    "RCY-1": {"type": "recycle", "tear_stream": "S8", "max_iterations": 20, "sensitivities": "default 10 during the search, tightened for the final solve"},
    "RCY-2": {"type": "recycle", "tear_stream": "S11", "max_iterations": 20}
  },
  "reaction_sets": {"HDA": {"reactions": ["HDA"], "fluid_package": "Basis-1"}},
  "dof_ledger": [{"unit_id": "T-101", "needs": ["condenser_type", "top pressure", "bottom pressure", "3 specs"], "status": "PROVIDED"},
                 {"unit_id": "R-101", "needs": ["reaction set (HDA, kinetic)", "adiabatic duty or outlet T", "pressure drop", "volume (kinetic reactor; structural tier, R101_V)"], "status": "PROVIDED", "note": "the volume is a derived starting value, never MISSING: C2 sizes it by rule from the sourced rate law at the 75 % starting conversion, so only the rate law itself can be missing (stop_rule); probe 10 settles whether the PFR also needs a length or diameter (then derived:L/D, not a second variable)"},
                 {"unit_id": "V-101", "needs": ["pressure drop"], "status": "DEFAULT:0 kPa"}],
  "solve_order": ["D0 completion", "feeds", "tears as fixed feeds (RCY-1, RCY-2 estimates)", "V-101", "P-101A/B", "MIXER_TO_E-101", "E-101", "H-101", "R-101", "E-102", "V-102", "C-101A/B", "TEE", "V-103", "E-103", "T-101 (reflux ratio + vapour rate + distillate rate first, purity and recovery specs after the first convergence)", "E-105", "close:RCY-1", "close:RCY-2"]
}
```

What D0 and D1 do with it: **D0 (case completion, deterministic)** opens the `.hsc`, runs the preflight, adds and removes components inside `StartBasisChange` / `EndBasisChange`, substitutes the fired heater, creates and attaches energy streams, inserts a Recycle operation at every tear (cycle detection on the IR graph; one tear per fundamental cycle at a stream that cuts every branch of it), writes `component_order` from the package, and bumps `base_case_id`. **D1 (specification)** then holds the solver, writes streams in `solve_order`, writes unit specs and utility tags, builds the reaction set (`ReactionPackageManager`, verified), writes the tear estimates, releases, runs columns, gates, saves `base.hsc`.

## 3. `variables.json` (C3 → E4/E3/E1)

```json
{
  "variables": [
    {"id": "H101_Tout", "equipment": "H-101", "kind": "continuous", "unit": "C", "lower": 600, "upper": 650, "initial": 620,
     "hysys_handle": {"object": "stream", "name": "Heated Feed", "member": "Temperature", "setter": "SetValue"},
     "provenance": "lit:Douglas 1988", "confidence": 0.6, "class": "heuristic", "justification": "furnace outlet is the reactor inlet temperature; the reactor is adiabatic"},
    {"id": "purge", "equipment": "TEE_FROM_V-102_OVERHEAD", "kind": "continuous", "unit": "-", "lower": 0.02, "upper": 0.3, "initial": 0.1,
     "hysys_handle": {"object": "operation", "name": "Tee from V-102 (overhead)", "member": "SplitsValue", "index": 1},
     "provenance": "kb:tee/purge_fraction", "confidence": 0.5, "class": "heuristic", "justification": "methane build-up vs hydrogen loss"},
    {"id": "H2_to_tol_fresh", "equipment": "S3", "kind": "continuous", "unit": "mol/mol", "lower": 1.4, "upper": 5.5, "initial": 2.76,
     "hysys_handle": {"object": "stream", "name": "Hydrogen", "member": "MolarFlow", "setter": "SetValue", "written_as": "ratio x the reference toluene feed (108.7 kgmole/h), so the written flow is 150-600 kgmole/h and the variable stays intensive"},
     "provenance": "derived:reactor-inlet ratio window", "confidence": 0.6, "class": "heuristic", "justification": "fresh hydrogen per fresh toluene; the reactor-inlet H2/aromatics ratio >= 5 is an outcome constraint, not a specification"},
    {"id": "T101_rec", "equipment": "T-101", "kind": "continuous", "unit": "-", "lower": 0.95, "upper": 0.99, "initial": 0.98,
     "hysys_handle": {"object": "column_spec", "name": "T-101 Benzene Column", "spec": "Benzene recovery", "member": "GoalValue"},
     "provenance": "kb:column/recovery", "confidence": 0.6, "class": "heuristic", "justification": "purity is pinned, so the recovery is the column's remaining operational degree of freedom: product loss (raw-material cost) against reboiler duty; the reflux ratio is an output"},
    {"id": "T101_P", "equipment": "T-101", "kind": "continuous", "unit": "kPa", "lower": 150, "upper": 400, "initial": 230,
     "hysys_handle": {"object": "tray_section", "name": "T-101 Benzene Column/Main Tower", "member": "TopStagePressure", "setter": "SetValue"},
     "provenance": "kb:column/pressure", "confidence": 0.6, "class": "heuristic", "justification": "condenser must be served by cooling water"},
    {"id": "E102_Tout", "equipment": "E-102", "kind": "continuous", "unit": "C", "lower": 40, "upper": 60, "initial": 45,
     "hysys_handle": {"object": "stream", "name": "Cooled Reactor Effluent", "member": "Temperature", "setter": "SetValue"},
     "provenance": "derived:design_basis.utilities (cooling-water supply 30 C + dT_min 10 K)", "confidence": 0.8, "class": "heuristic", "justification": "separator temperature; the lower bound keeps E-102 on cooling water"}
  ],
  "structural_tier": [
    {"id": "T101_N", "equipment": "T-101", "kind": "integer", "unit": "stages", "lower": 15, "upper": 45, "initial": 30,
     "hysys_handle": {"object": "tray_section", "name": "T-101 Benzene Column/Main Tower", "member": "NumberOfTrays"},
     "status": "stage count verified writable; the feed is re-created at N/2 (delete and re-add, verified in probe 8); N changes between runs (G3) in round one"},
    {"id": "R101_V", "equipment": "R-101", "kind": "continuous", "unit": "m3", "lower": 5, "upper": 20, "initial": 9.6,
     "hysys_handle": {"object": "operation", "name": "R-101 Reactor", "member": "VolumeValue (type library; exercised in M1 probe 10)"},
     "status": "kinetic reactor only (decided policy); bounds from the residence-time window around the base-case conversion; scaled with the feed by the exact-scaling rule"}
  ],
  "constraints": [
    {"id": "purity_spec_met", "kind": "check", "expr": "abs(mole_fraction(Benzene, S15) - purity_min) <= 1e-4", "params": {"purity_min": "design_basis.product.purity_min (workbook:run.purity_min)"}, "class": "hidden", "handled_by": "stage-1 gate (label spec_not_met): purity is pinned as a column spec, so a mismatch means the spec is inactive; never a slack"},
    {"id": "reactor_T_max", "kind": "outcome", "expr": "700 - T_out(R-101) >= 0", "class": "measurable", "source": "operating_windows (hard)", "slack_scale": {"value": 10, "unit": "K", "from": "design_basis.utilities.dT_min (workbook:sizing.dT_min_C)"}},
    {"id": "h2_ratio", "kind": "outcome", "expr": "H2/aromatics at the reactor inlet - 5 >= 0", "class": "measurable", "source": "operating_windows (hard)", "slack_scale": {"value": 5, "unit": "mol/mol", "from": "the limit itself"}},
    {"id": "condenser_utility", "kind": "outcome", "expr": "T_condenser - (T_cw_supply + dT_min) >= 0", "params": {"T_cw_supply": "design_basis.utilities.cooling_water.supply_T (workbook:utilities.Cooling Water)", "dT_min": "design_basis.utilities.dT_min (workbook:sizing.dT_min_C)"}, "class": "measurable", "source": "plausibility rule", "slack_scale": {"value": 10, "unit": "K", "from": "design_basis.utilities.dT_min (workbook:sizing.dT_min_C)"}},
    {"id": "production", "kind": "equality", "expr": "mass_flow(Benzene, S15) == target", "enforced_by": "evaluator:exact scaling of the reference feed (all tunables are intensive; assert at validation)"},
    {"id": "convergence", "kind": "hidden", "expr": "gate passes", "class": "hidden", "handled_by": "feasibility classifier (labels from every phase; steers densification); in a backbone COBYQA run a failure the G2 ladder cannot recover ends the run, its best point kept"}
  ],
  "objectives": [{"id": "capex_MUSD", "direction": "min", "unit": "MUSD (total module cost in the workbook's economics.cost_year; not annualized)"},
                 {"id": "opex_MUSD_y", "direction": "min", "unit": "MUSD/y (utilities + raw materials - by-product credits at the workbook's run.operating_hours)"},
                 {"id": "co2e_kg_t", "direction": "min", "unit": "kg CO2e per tonne of Benzene (scope 1 + 2)"}],
  "reported": ["energy_GJ_t", "purity", "recovery", "co2e_annual_t_y"],
  "identifier_rule": "one name per quantity everywhere: the objective ids are the ledger and Pareto-record metric keys",
  "reference_point": {"policy": "per problem, fixed before any benchmark run (component-wise worst feasible value over the pooled screening and initial designs, phases 0 and 1, of all seeds and engines + 10 % of the range, minimization convention), stored in run_manifest.json"}
}
```

Validation before any HYSYS time: every handle resolves in the name map and the member is in the verified table; `lower < initial < upper`; units match the member; no two variables write the same handle; every `tunable` in the spec manifest has a variable and vice versa; the production-target policy matches the manifest (exact scaling only when no extensive spec is written); every measurable constraint has a `slack_scale` (plan section 7.1, scale discipline), and every constant a user may set names its workbook row (plan rule 7).

## 4. `spec_edit.json` (D1.2 and G3 → deterministic router → D1)

Every LLM-proposed change to the specification manifest is one of these records; the router refuses anything else.

```json
{"edit_id": "e-017", "author": "G3", "base_case_id": "bc-003", "manifest_sha256": "<before>",
 "op": "stage_count", "target": {"unit_id": "T-101", "member": "stages"},
 "old": {"stages": 30, "feed_stage": 15}, "new": {"stages": 36, "feed_stage": 18},
 "guard": {"bound_class_touched": null, "hard_bound_violated": false, "structural_bounds_kept": "15 <= 36 <= 45 (T101_N)"},
 "reason": "column_unconverged failures cluster at T101_rec > 0.98 on bc-003: the pinned purity 0.995 with that recovery is out of reach on 30 stages; raise the stage count to 36 and re-create the feed at N/2; the active specs stay purity + recovery + vapour rate and the reflux ratio stays an output", "outcome": "<filled by D1.1: pass | fail>"}
```

`op` ∈ {`spec_type`, `spec_pair_swap`, `condenser_type`, `estimate`, `tolerance`, `pressure`, `algorithm`, `bound`, `stage_count`, `purge`, `recycle_estimate`, `splitter_substitute`, `feed_stage`, `stop_with_question`}. `feed_stage` is verified on a standalone column (probe 8); the in-flowsheet re-attachment is an M1 probe. `stop_with_question` ends the run with `questions.json` (decided: no human in the loop). An edit that touches a `hard` bound is refused by the router, and so is a `spec_pair_swap` whose `new` list omits the purity spec, drops the recovery spec while its `variable_id` is in `variables.json`, or contains `Reflux Ratio` (decided: purity pinned, the reflux ratio an output; the reflux-ratio + distillate-rate set of the first convergence is D1's own protocol, never a `spec_edit`).

## 5. `optimizer_config.json` (E4 → E3; a deterministic default exists so E4 is optional)

```json
{"engine": "screening -> sobol -> epsilon_constraint_cobyqa -> trust_region_qlognehvi (the one fixed sequence; decided)", "sequential": true,
 "active_variables": ["H101_Tout", "purge", "H2_to_tol_fresh", "T101_rec", "T101_P", "E102_Tout"],
 "scaling": {"purge": "log"}, "objectives": ["capex_MUSD", "opex_MUSD_y", "co2e_kg_t"], "outcome_constraints": ["reactor_T_max", "h2_ratio", "condenser_utility"],
 "phases": [{"name": "screening", "design": "morris", "morris_r": 10, "failed_endpoints": "effects dropped; mu* over the surviving effects, normalized by each metric's range"}, {"name": "init", "design": "sobol", "points": 14, "rule": "sobol_factor x (d + 1), d = 6 kept variables"},
            {"name": "backbone", "solver": "cobyqa", "runs": ["min capex_MUSD (augmented)", "min opex_MUSD_y (augmented)", "min co2e_kg_t (augmented)", "min opex_MUSD_y | capex_MUSD <= ideal + 0.5 range", "min opex_MUSD_y | capex_MUSD <= cap_a, co2e_kg_t <= cap_b (largest gap of the archive front)"], "augmentation_delta": 0.001, "normalization": "ideal-nadir of the archive, refreshed after the anchors; caps dimensionless f/cap - 1 <= 0; measurable slacks divided by their slack_scale (variables.json); TAC never in the loop", "backbone_evals_per_run": 30, "warm_start": "the archive point best for the run's own subproblem (capped run: least violating, ties by lowest OpEx)", "on_hidden_failure": "end_run_keep_best (COBYQA callback)", "early_exit": "capped run with no archived point inside its caps and none in its first 2d + 1 evaluations; unspent budget to densify"},
            {"name": "densify", "acquisition": "qLogNEHVI", "classifier": "always on: one variational GP classifier; log P(feasible | x) added to the log acquisition", "trust_region": "SCBO", "q": 1, "budget_solves": "remainder", "normalization": "ideal-nadir frame of the archive frozen when this phase starts; objectives and the reference point of run_manifest.json (objective units) mapped into it and negated for BoTorch; slacks divided by their slack_scale"}],
 "solve_budget": 400, "from_workbook": ["solve_budget", "morris_r", "sobol_factor", "backbone_evals_per_run", "augmentation_delta", "cap_fraction_capex", "cobyqa_radius_init", "cobyqa_radius_final", "hv_plateau_pct", "hv_window", "tr_collapses", "seed"], "settings_sha256": "…",
 "benchmark_baselines": ["nsga2", "random"],
 "warm_starts": [], "stopping": {"hv_plateau_pct": 1.0, "hv_window": 30, "tr_collapses": 2}, "reference_point": "from run_manifest.json"}
```

## 6. `gate_record.json` (D1.1 → ledger, G1, G2)

```json
{"status": "ok | failed", "failure_label": null,
 "hidden": {"solver_idle": true, "sentinels": 0, "columns": {"T-101": true}, "recycles": {"RCY-1": "Converged", "RCY-2": "Converged"}, "balance_rel_error": 2.1e-6, "purity_spec_met": true, "com_error": null, "timeout": false},
 "slacks": {"reactor_T_max": 31.4, "h2_ratio": 0.6, "condenser_utility": 12.3, "duty_sign": {"H-101": 8400, "E-102": 9100}},
 "plausibility_flags": []}
```

`failure_label` ∈ {`com_error`, `timeout`, `recycle_unconverged`, `column_unconverged`, `sentinel`, `balance`, `over_specified`, `spec_not_met`} for hidden failures; measurable violations never produce a failure label, they produce negative slacks; a duty-sign slack is the duty in its required direction in kW (negative when the sign is wrong), scaled by the base-case magnitude of that duty.

## 7. Evaluation ledger row (`evaluations.jsonl`, written by E1)

```json
{"eval_id": 137, "run_id": "r-2026-10-29-a", "base_case_id": "bc-003", "manifest_sha256": "…", "origin": "densify",
 "x": {"H101_Tout": 627.5, "purge": 0.084, "H2_to_tol_fresh": 2.87, "T101_rec": 0.985, "T101_P": 236.0, "E102_Tout": 41.0},
 "gate": {"status": "ok", "failure_label": null, "slacks": {"reactor_T_max": 31.4, "h2_ratio": 0.6, "condenser_utility": 12.3}},
 "recovery_rung": 0, "n_solves": 1, "solve_s": 0.31, "acq_s": 4.8, "scale_factor": 1.52,
 "raw": {"duties_kW": {"E-101": 2210, "H-101": 8400, "E-102": -9100, "T-101/cond": -2300, "T-101/reb": 2450}, "power_kW": {"C-101A/B": 410, "P-101A/B": 4},
         "utilities": {"E-101": "HP Steam", "H-101": "Fired Heat (1000)", "E-102": "Cooling Water", "T-101/cond": "Cooling Water", "T-101/reb": "MP Steam"},
         "product": {"benzene_mass_flow_kg_h": 12500, "x_benzene": 0.9950}, "reactor_T_out_C": 668.6, "reflux_ratio": 1.62, "reactor_volume_m3": 9.6},
 "e2_breakdown": {"sizes": {"T-101": {"diameter_m": 1.4, "height_m": 22.3}}, "capex_by_unit_MUSD": {"T-101": {"bare_module": 1.9, "base_bare_module": 1.6}, "H-101": {"bare_module": 2.4, "base_bare_module": 2.0}}, "utility_cost_by_unit_MUSD_y": {"H-101": 1.1, "T-101/reb": 1.4}},
 "metrics": {"capex_MUSD": 9.8, "opex_MUSD_y": 123.1, "energy_GJ_t": 5.9, "co2e_kg_t": 312, "co2e_annual_t_y": 31200, "purity": 0.9950, "recovery": 0.9850},
 "derived": {"capex_grassroots_MUSD": 13.3, "capex_annualized_MUSD_y": 1.59, "capex_straight_line_MUSD_y": 0.98, "tac_MUSD_y": 124.69, "tac_USD_t": 1247,
             "annualization": {"interest_rate": 0.10, "n_life": 10, "crf": 0.16275, "n_dep": 10, "salvage_MUSD": 0, "cost_year": 2024, "price_years": [2024], "mixed_basis": false, "settings_sha256": "…"}},
 "tolerances": "search", "checkpoint": "pareto/point_41.hsc"}
```

`origin` is the `optimizer_config.json` phase that proposed the point (`screening`, `init`, `backbone`, `densify`); `scale_factor` is the exact feed scaling that met the production target; `n_solves` counts every HYSYS solve the point cost (retries included); `acq_s` is the optimizer's time to propose the point. `derived` holds the reporting columns of decision 12, computed from `metrics`, E2's breakdown and the `settings_resolved.json` entries `interest_rate`, `n_life`, `n_dep`, `salvage_MUSD`, `grassroots_factor`, `cost_year`, `production_target`, `operating_hours` and `basis_flags`; they are never objectives, and the grass-roots cost is derivable because the breakdown stores the base bare-module costs beside the bare-module costs; `mixed_basis` is true when a price the row used is dated outside the cost year (C0's `basis_flags`), and every column that adds CapEx to OpEx is then reported with that flag. F1 recomputes the same columns from the verified metrics (section 8).

## 8. Pareto point record (`pareto/point_k.json`, written by F1)

```json
{"point": 41, "eval_id": 137, "base_case_id": "bc-003", "x": {"…": "…"},
 "metrics_search": {"capex_MUSD": 9.8, "opex_MUSD_y": 123.1, "co2e_kg_t": 312.0}, "metrics_verified": {"capex_MUSD": 9.8, "opex_MUSD_y": 123.2, "co2e_kg_t": 312.6},
 "verified": true, "verification": {"re_solved_from": "base.hsc", "tolerances": "reporting", "max_diff_over_range": 0.0019, "within_epsilon": true}, "slacks_verified": {"reactor_T_max": 31.1, "h2_ratio": 0.6, "condenser_utility": 12.2},
 "derived": {"capex_grassroots_MUSD": 13.3, "capex_annualized_MUSD_y": 1.59, "capex_straight_line_MUSD_y": 0.98, "tac_MUSD_y": 124.79, "tac_USD_t": 1248, "implied_carbon_price_USD_tCO2e": 38.5,
             "annualization": {"interest_rate": 0.10, "n_life": 10, "crf": 0.16275, "n_dep": 10, "salvage_MUSD": 0, "cost_year": 2024, "price_years": [2024], "mixed_basis": false}},
 "hsc": "pareto/point_41.hsc", "knee": false, "tac_minimal": false, "notes": "lowest CO2e per tonne on the front; purity pinned at 0.995"}
```

`derived` is recomputed by F1 from `metrics_verified`, the base bare-module costs in E2's breakdown of the verification re-solve (for the grass-roots cost) and the same `settings_resolved.json` entries as in section 7; the implied carbon price is 1000 × (tac_USD_t,k − tac_USD_t,min) / (co2e_kg_t,min − co2e_kg_t,k), where min is the TAC-minimal front point (equivalently TAC in USD/y over the annual CO2e in t/y), in USD per tonne of CO2e avoided, and is undefined (null) for that point and for every front point whose CO2e is not lower than its (the denominator is zero or negative). Differences between search and verified metrics are fractions of each metric's archive range, never of its value, because OpEx may be negative. The reported front is computed from `metrics_verified` only; ε is the 95th percentile of |metrics_search − metrics_verified| over the converged points of the pooled screening and initial designs (phases 0 and 1), each re-created from `base.hsc` at the reporting tolerances (`AGENT_STRUCTURE_PLAN.md` section 7.2).

## 9. Knowledge base rows (extends `FinalYearResearch/RAG/Equipment_constraints.xlsx`)

| column | meaning | example |
|---|---|---|
| `equipment` | unit class in the fork's `TYPES` key vocabulary (`heater`, `tee`, `separator`, `column_distillation`, `reactor_conversion`, ...) so rows join to the IR | `reactor_conversion` |
| `parameter` | what is bounded | `outlet_temperature`, `recovery`, `purge_fraction` |
| `bound_type` | `min`, `max`, `typical`, `initial` | `max` |
| `process_family` | `general` or a named process / reaction | `hydrodealkylation` |
| `value`, `unit` | the number | `700`, `C` |
| `class` | `hard` / `heuristic` | `hard` |
| `source` | citation or URL | `Douglas 1988 ch.5` |
| `confidence` | 0–1 | `0.6` |
| `notes` | why | `coking above 700 C` |

The existing 14 rows keep their meaning; `source`, `class`, `confidence` and `notes` are mandatory for new rows, and `reaction_type` is renamed `process_family`. A second sheet holds reaction data (`reaction`, `stoichiometry`, `conversion_range`, `kinetics`, `source`). Utility levels, prices and emission factors are no longer knowledge-base rows: they are set values in the settings workbook (section 10), and C1.1 fills a required price that is blank or has no row from the literature with a source.

## 10. Settings workbook (`optim_settings.xlsx` → C0 → `settings_resolved.json`)

One `.xlsx`, read once per run by the deterministic loader C0 (decision 13; `AGENT_STRUCTURE_PLAN.md` sections 6 and 9.3). The template ships with the package at `sketch2sim/optim/settings/optim_settings.xlsx` and is copied per project. Sheet names stay under 31 characters. Scalar parameters sit in one Excel Table per sheet in long form, one row per parameter, with the columns `key | value | unit | category | required | min | max | source | source_year | note`; tabular data (utilities, prices, emission factors, reference carbon prices, U values, correlation coefficients) sit in wide Tables with one row per item. In the long-form tables the `value` cell of every numeric key holds a plain number in the unit of its `unit` column, and in the wide Tables every numeric column does; the schema declares the few text keys and text columns (for example `product_name`, `region`, `answers_file`, `notes`, `price_method`, `material`, `basis`, `label`, `source`), and a string anywhere else is refused.

| sheet | content (shipped defaults in brackets) | form |
|---|---|---|
| `readme` | generated from the loader's pydantic schema: every key with its meaning, unit and allowed range; the three rules below | text |
| `run` | `production_target` (its `unit` cell `t/y` or `kg/h`), `product_name` (text), `purity_min` (required; a blank cell goes to C1.1, which supplies the standard grade with a source or stops the run), `operating_hours` [8000], `notes` (optional text), `weight_capex`, `weight_opex`, `weight_co2e` [1, 1, 1], `region` (text: selects the price and grid emission-factor rows), `answers_file` (optional text: the filled `answers.json` of a stopped run, blank on a first run) | long |
| `economics` | `cost_year` [2024], `cepci_target` [800.2, the May 2024 value; the 2024 annual average is entered when read; each correlation row carries its own basis index], `contingency_fee_factor` [1.18], `grassroots_factor` [0.50], `interest_rate` [0.10, real], `n_life` [10], `n_dep` [10], `salvage_MUSD` [0], `n_payback` [3], `tax_rate` (optional, unused this round); Table `tbl_annualization_sensitivity` (`label`, `interest_rate`, `n_life`, `source`, `source_year`) [project set values 15 % / 10 y and 3 % / 20 y; the payback figure comes from `n_payback`]; Table `tbl_reference_carbon_prices` (`label`, `value`, `unit` [`EUR/t CO2e`, `GBP/t CO2e` or `USD/t CO2e`], `fx_to_USD`, `fx_date`, `year`, `basis` [allowance price, or appraisal value used with a 3 % social discount rate], `source`) [EU ETS 2025 average about 74 EUR/t; UK ETS 2026 official price 49.41 GBP/t; UK appraisal central value 2025 about 312 GBP/t] | long + tables |
| `utilities` | one row per utility (`LP Steam`, `MP Steam`, `HP Steam`, `Cooling Water`, `Fired Heat`, `Electricity`, `Refrigeration`): `hysys_utility_tag` (the HYSYS utility name E2 joins on, for example `Fired Heat (1000)`), supply and return temperature or pressure [Turton Table 8.3, restated, checked at M1], `price_method` (fixed per utility, not a choice, so not in brackets: `ulrich_vasudevan` for LP, MP and HP steam, cooling water and refrigeration; `market` for electricity; blank for `Fired Heat`, whose duty is priced as duty / furnace efficiency at the `prices` fuel price; the pydantic model fixes the value per row and C0 refuses any other), the constants of the row's Ulrich–Vasudevan formulas a = a0 + a1·X^ax·T^at and b = b0 + b1·Y^by·T^bt (`a0`, `a1`, `ax`, `at`, `b0`, `b1`, `by`, `bt`, with `x_quantity` naming the plant capacity X of that utility and `x_min` / `x_max` its validity range; Y is the steam pressure and T the refrigeration temperature in K; E2 evaluates a and b for every evaluation from the scaled HYSYS loads) or a dated `price` with its `unit`, `source_year` and `source` (market rows), boiler or furnace efficiency with its `heating_value` basis (NCV or HHV), source, source_year | wide |
| `prices` | one row per material: `material`, `role` (`raw_material`, `by_product`, `fuel`), `value`, `unit` (`USD/t` or `USD/GJ`), `heating_value` (`HHV` or `NCV`, required on a `USD/GJ` row), `basis` (annual average, spot or contract), `source_year`, `region`, `source`; the shipped values are cost-year annual averages where one is published; a material is required when it is a feed, a sold by-product or the fuel of the design basis (C1 lists them), and a required material with a blank `value` or no row is a question for C1.1 | wide |
| `emissions` | one row per factor: `stream` (natural-gas combustion, grid electricity, process vent), `region` (`global` for fuel factors; one row per region for grid electricity), `value`, `unit` (`kg CO2e/GJ` or `kg CO2e/kWh`), `basis` (NCV or HHV; scope; location-based), `ncv_over_gcv` (per fuel: E2 uses it to put fuel energy, price and factor on one heating-value basis), `year`, `revision`, `gwp_basis` [AR5 GWP100], `source` | wide |
| `sizing` | Table `tbl_u_by_service` (`service`, `U_W_m2K`, `source`, `source_year`); `tray_spacing_m` [0.6], `column_top_allowance_m` [1.27], `column_bottom_allowance_m` [3], `flooding_fraction` [0.80], `vessel_L_over_D` [3], `holdup_min_reflux` [5], `holdup_min_feed` [10], `design_pressure_margin_fraction` [0.10] and `design_pressure_margin_kPa` [170] (Turton chapter 7, restated: the larger applies), `dT_min_C` [10, heuristic], `refrigeration_cop_fraction` [0.6, flagged unsourced], `primary_energy_factor_electricity` [1.9, reporting only] | table + long |
| `correlations` | one row per Turton Appendix A entry: `equipment_class`, `size_basis`, `size_unit`, `s_min`, `s_max`, `K1`, `K2`, `K3`, `C1`, `C2`, `C3`, `B1`, `B2`, `F_M`, `cost_year` [2001], `cepci` [397, Turton's May–September 2001 survey average; E2 indexes each row by its own `cepci` to `economics.cepci_target`], `source` (table and edition), `note`; seeded from OpenPyTEA's MIT-licensed transcription, completed and re-checked by hand | wide |
| `optimizer` | `solve_budget` [400], `morris_r` [10], `sobol_factor` [2: the initial design has `sobol_factor` × (d + 1) points for the d variables kept after screening; E4 may raise it up to 3d within `solve_budget`], `backbone_evals_per_run` [30], `augmentation_delta` [0.001], `cap_fraction_capex` [0.5], `cobyqa_radius_init` [0.1, in scaled variables], `cobyqa_radius_final` [0.001, in scaled variables; M2 sets it from the measured HYSYS repeatability], `hv_plateau_pct` [1.0], `hv_window` [30], `tr_collapses` [2], `seed` [0] | long |

Three rules for the template, the first two enforced by the loader: **no formulas in value cells** (openpyxl does not evaluate formulas and strips cached values on save, so every derived quantity such as CRF, the CEPCI ratio or a steam price is computed in Python); **plain numbers in the stated unit** (a percent-formatted cell is refused; 10 % is written as 0.10); **no sheet protection** (a property of the shipped template, not a loader check: Excel's protection blocks table expansion, so the loader's validation and the frozen snapshot are the guard). C0 refuses formula cells, percent-formatted cells, non-numeric cells under numeric keys and columns, numbers stored as text, merged or hidden rows inside a Table and duplicate keys (after whitespace and case normalization); validates with a pydantic model (`extra='forbid'`, ranges from the `min` / `max` columns, a unit allow-list per key, relations: `n_dep ≤ n_life`, `0 ≤ interest_rate < 1`, `operating_hours ≤ 8760`, one `region` across prices and grid emission factors, the price method fixed per utility row, a declared heating-value basis on every per-GJ fuel quantity with the fuel's `ncv_over_gcv` present; a price dated outside `cost_year` is recorded in `basis_flags`, not refused); passes blank `required` rows to C1.1 (C1 adds the required prices with no value or no row); copies the workbook into the run folder; and writes `settings_resolved.json`, which C1.1 completes (every value it fills carries its `source` and `source_year`); C0's pydantic model then re-validates the completed values (C1.1's fills against the `min` / `max` ranges where the row has them, the unit allow-list and the relations; every price C1.1 supplies dated outside `cost_year` is added to `basis_flags`, not refused; a fill that fails counts as unsourced, so the run stops at C1.1's stop with `questions.json`, answered by filling the workbook row), and the file is hashed and frozen before D0 opens HYSYS:

```json
{"workbook": "optim_settings.xlsx", "workbook_sha256": "…", "loader_version": "0.1", "read_at": "2026-11-09T10:00:00Z",
 "run": {"production_target": {"value": 100000, "unit": "t/y", "provenance": "workbook:run.production_target"},
         "product_name": "Benzene", "purity_min": {"value": 0.995, "unit": "mol fraction", "provenance": "workbook:run.purity_min"},
         "operating_hours": {"value": 8000, "unit": "h/y", "provenance": "workbook:run.operating_hours"},
         "weights": {"capex_MUSD": 1, "opex_MUSD_y": 1, "co2e_kg_t": 1}, "region": "US", "notes": "", "answers_file": null},
 "economics": {"cost_year": 2024,
               "cepci_target": {"value": 800.2, "unit": "-", "provenance": "workbook:economics.cepci_target", "source": "Chemical Engineering, Sep 2024 (May 2024 final); the 2024 annual average is entered when read", "source_year": 2024},
               "contingency_fee_factor": 1.18, "grassroots_factor": 0.50,
               "interest_rate": 0.10, "n_life": 10, "crf": 0.16275, "n_dep": 10, "salvage_MUSD": 0, "n_payback": 3, "payback_charge": 0.33333,
               "sensitivity": [{"label": "project set value: 15 % / 10 y (cf. Towler, restated)", "interest_rate": 0.15, "n_life": 10, "crf": 0.19925},
                               {"label": "project set value: 3 % / 20 y (Green Book social rate)", "interest_rate": 0.03, "n_life": 20, "crf": 0.06722}],
               "reference_carbon_prices": [{"label": "EU ETS allowance, 2025 average", "value": 74.4, "unit": "EUR/t CO2e", "year": 2025, "fx_to_USD": "…", "fx_date": "…", "basis": "allowance price", "source": "LSEG, via the 2026-11-09 research"},
                                           {"label": "UK ETS official carbon price, 2026", "value": 49.41, "unit": "GBP/t CO2e", "year": 2026, "fx_to_USD": "…", "fx_date": "…", "basis": "allowance price", "source": "UK ETS Authority determination for 2026"},
                                           {"label": "UK appraisal central value, 2025", "value": 312.19, "unit": "GBP/t CO2e", "year": 2025, "fx_to_USD": "…", "fx_date": "…", "basis": "appraisal value used with a 3 % social discount rate", "source": "DESNZ carbon values, Oct 2026 (2025 prices)"}]},
 "utilities": {"Cooling Water": {"hysys_utility_tag": "Cooling Water", "supply_T_C": 30, "return_T_C": 40, "price_method": "ulrich_vasudevan", "a0": 7e-5, "a1": 2.5e-5, "ax": -1, "at": 0, "b0": 0.003, "b1": 0, "by": 0, "bt": 0, "x_quantity": "q, the plant's cooling-water capacity, m3/s", "x_min": "…", "x_max": "…", "provenance": "workbook:utilities.Cooling Water", "source": "Ulrich & Vasudevan 2006 Table 1 (a = 7e-5 + 2.5e-5 q^-1, b = 0.003); levels from Turton Table 8.3 (restated)", "source_year": 2006},
               "Fired Heat": {"hysys_utility_tag": "Fired Heat (1000)", "efficiency": 0.85, "heating_value": "NCV", "provenance": "workbook:utilities.Fired Heat", "source": "flagged unsourced (plan section 10.2)"},
               "Electricity": {"hysys_utility_tag": "…", "price_method": "market", "price": "…", "unit": "USD/kWh", "source_year": 2024, "provenance": "workbook:utilities.Electricity", "source": "EIA US industrial price, cost-year annual average (read at M1)"},
               "…": "one object per row of the utilities sheet"},
 "prices": {"toluene": {"value": 950, "unit": "USD/t", "provenance": "lit:<filled by C1.1 with source and date>", "source_year": 2026, "confidence": 0.5},
            "hydrogen": {"value": 2000, "unit": "USD/t", "provenance": "lit:<filled by C1.1 with source and date>", "source_year": 2025, "confidence": 0.4},
            "natural_gas": {"value": 4.0, "unit": "USD/GJ", "heating_value": "HHV", "provenance": "workbook:prices.natural_gas", "source": "EIA US industrial price, 2024 annual average (illustrative value; read at M1)", "source_year": 2024}},
 "blank_rows_filled_by_C11": ["prices.toluene", "prices.hydrogen"],
 "basis_flags": ["prices.toluene", "prices.hydrogen"],
 "emissions": {"natural_gas_combustion": {"value": 56.15, "unit": "kg CO2e/GJ", "basis": "NCV", "ncv_over_gcv": 0.9025, "gwp_basis": "AR5 GWP100", "region": "global", "year": 2006, "source": "IPCC 2006 Vol. 2 Ch. 2 Table 2.2: 56.1 kg CO2/GJ + CH4 1 g/GJ + N2O 0.1 g/GJ; ncv_over_gcv from DESNZ fuel properties (44.695 / 49.521 GJ/t)"},
               "grid_electricity": {"value": 0.3497, "unit": "kg CO2e/kWh", "basis": "location-based", "gwp_basis": "AR5 GWP100", "region": "US", "year": 2023, "revision": "Rev. 2 (12 Jun 2025)", "source": "EPA eGRID2023 summary table, CO2e column (0.348 kg CO2/kWh in the CO2 column)"}},
 "sizing": {"tray_spacing_m": 0.6, "column_top_allowance_m": 1.27, "column_bottom_allowance_m": 3, "flooding_fraction": 0.8, "vessel_L_over_D": 3, "holdup_min_reflux": 5, "holdup_min_feed": 10, "design_pressure_margin_fraction": 0.10, "design_pressure_margin_kPa": 170, "dT_min_C": 10, "refrigeration_cop_fraction": 0.6, "primary_energy_factor_electricity": 1.9,
            "u_by_service_W_m2K": {"gas-gas": 200, "gas-cooling water": 250, "condensing organic-cooling water": 800, "steam-light organics": 1000}},
 "correlations": [{"equipment_class": "exchanger, fixed tube sheet", "size_basis": "area", "size_unit": "m2", "s_min": 10, "s_max": 1000,
                   "K1": "…", "K2": "…", "K3": "…", "C1": "…", "C2": "…", "C3": "…", "B1": "…", "B2": "…", "F_M": "…", "cost_year": 2001, "cepci": 397,
                   "source": "Turton et al. 2018 Table A.1 (seeded from OpenPyTEA cost_correlations.csv, MIT; re-checked against the book)"},
                  "… one object per row of the correlations sheet"],
 "optimizer": {"solve_budget": 400, "morris_r": 10, "sobol_factor": 2, "backbone_evals_per_run": 30, "augmentation_delta": 0.001, "cap_fraction_capex": 0.5,
               "cobyqa_radius_init": 0.1, "cobyqa_radius_final": 0.001,
               "stopping": {"hv_plateau_pct": 1.0, "hv_window": 30, "tr_collapses": 2}, "seed": 0},
 "sha256": "<sha256 of the canonical JSON of every key except workbook, workbook_sha256, read_at and sha256>"}
```

`settings_resolved.json` is the semantic identity of a run's settings: its `sha256`, computed over the canonical JSON of every key except `workbook`, `workbook_sha256` and `read_at` (sorted keys, no NaN) once C1.1's fills have been re-validated and before D0 opens HYSYS (no agent writes the file afterwards), goes into `run_manifest.json` and every ledger row, so a workbook re-saved by Excel without a changed parameter does not change the run's identity, and the JSON, not the binary workbook, is what a reviewer reads in git. In the file every scalar is stored as `{value, unit, provenance, source, source_year}`; the example abbreviates most of them to bare numbers. The workbook is never written by the code: C1.1's fills live in this file only, and the user's own values keep provenance `workbook:`.
