# Manifest schemas (the data contracts between the new agents)

Version 0.5 (2026-11-11; applies the thirteen decisions of 2026-11-08 and 2026-11-09: purity pinned, CO2e per tonne, no financial objective with the financial parameters as set values, no review stages, one behaviour per choice, one settings workbook; this version also applies the change list of 2026-11-11, recorded in section 9.4 of the plan (v0.6) and cited here by item, as (A8a) or (B3), and adds sections 11 and 12). Companion to `AGENT_STRUCTURE_PLAN.md` section 6. One workbook carries every set value into a run (section 10), three files carry a run from the fork's artifacts to the optimizer, three record what the loop did, two carry every LLM-proposed action to the deterministic code that applies it, one describes the knowledge-base rows, and one schema serves the question file of a stopped run and the user's answers to it (section 11); section 12 describes the run folder, the stored stages and the search identity. Every number is a **quantity** `{value, unit, provenance, confidence}` so that a reviewer can see where it came from. Values in the examples are **illustrative placeholders** for the toluene HDA case (cs4, `run_name` `cs4_v12`); milestone M1 fills them from Turton et al. (chapter 1 example) and Douglas (1988).

Provenance vocabulary: `drawing` (read off the sketch by C1; `drawing:<text>` names the drawn label used, as in `drawing:hps`), `user` (given in `answers.json` on a re-run and written to its key by code, never by an LLM; section 11), `workbook:<sheet>.<key>` (a set value read from the settings workbook by C0, section 10; a blank required row that C1.1 fills keeps the `lit:` or `kb:` provenance of its source and is listed in `settings_resolved.json`), `kb:<row>` (knowledge base row), `lit:<citation or URL>` (Knowledge Agent search), `default:<rule>` (documented default), `derived:<rule>` (computed from other fields), `missing`. A source note marked "restated" was not read at the source for these documents (it comes from a secondary text or from recollection) and is checked on the page before it is quoted (plan section 10.2).

Bound and value classes (who may change them): `hard` (never relaxed: metallurgy, flammability, design margins, user-stated limits), `drawing` (frozen as initial values, widened only by a user note or answer), `heuristic` (design rules; G3 may move them), `guess` (LLM proposal without a source; bounds only, listed first in the report, the first rows G3 may move).

Identity: every run folder has a `run_name` (a required row of the workbook's `run` sheet; the folder is `runs/<run_name>/`), and every invocation in it has a `run_id`, which stays in every ledger row as the id of the invocation that wrote it (A11d); every accepted specification manifest has a `manifest_sha256`; every converged base case has a `base_case_id` (bumped on every accepted manifest diff, so points are traceable to the model they were evaluated on; only a manifest edit makes a new base case: a `bound` edit is a row of `spec_edits.jsonl` in the search folder and `variables.json` is never rewritten, A17, section 4); every stored base-case build has a base key and every search a search id (section 12).

## 1. `design_basis.json` (C1 → C1.1)

```json
{
  "case": "Toluene Hydrodealkylation",
  "source_run": "runs/cs4_v12/fork",
  "product": {
    "name": "Benzene", "stream_id": "S15",
    "target": {"value": 100000, "unit": "t/y", "provenance": "workbook:run.production_target"},
    "operating_hours": {"value": 8000, "unit": "h/y", "provenance": "workbook:run.operating_hours"},
    "purity_min": {"value": 0.995, "unit": "mol fraction", "provenance": "workbook:run.purity_min", "note": "pinned as the column's purity specification (decided), because the product is the liquid distillate of T-101, a column with a condenser or a reboiler (A1; the distillate reaches the product stream S15 through the product cooler E-105, which does not change its composition); where pinned it is read back as a stage-1 check, never a slack; a product that is not the draw of such a column has no pin, and purity_min is then an outcome constraint (section 3); a blank run.purity_min is filled by C1.1 with the standard grade and a lit: source, or the run stops"}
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
                  "policy": "decided: kinetics with a source -> kinetic reactor, its volume at the reference feed a continuous variable (A2; M1 probe 10 verified the volume write on 2026-11-12), conversion an output; no kinetics found -> the run stops with questions.json asking for a rate law or a conversion the user fixes"},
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

Rules: C1 may only write `drawing`, `workbook:` or `missing` (a feed flow neither drawn nor given is `missing`; C1.1 fills it from a textbook base case with `lit:`, or else with `default:` a reference feed from the target and the stoichiometry); C1.1 may only fill `missing` entries (in the design basis, among the workbook's blank required rows and among the required prices with no value), with `lit:` or `kb:` provenance (`default:` only for values held in the design basis itself, never for a workbook row or a price, since those fills are written to `settings_resolved.json`), and must cite; a required entry still `missing` after C1.1 stops the run with `questions.json` (stop (a) of plan section 6; an entry whose fill the validator rejected three times stays `missing`, which is this stop, while a C1 output rejected three times ends the run in the error exit, A9a). The example shows the file after C1.1, so `missing` is empty and C1's list of unpriced materials stays in `prices.required_without_value`. The user's `answers.json` on a re-run sets the design-basis entries that a question offers as typed targets (A10a), never a set value of `settings_resolved.json`: code, not an LLM, writes each filled answer to its key after every pass of C1 and of C1.1, with provenance `user`, which only code writes; no LLM is handed `answers.json`, and C1.1's stop test runs after the answers are applied (A10b; section 11 gives the schema of the file and its rules). A set value (the production target, the operating hours, the purity, a utility level or a price, including a blank row that C1.1 filled) changes only through its row in the workbook and keeps provenance `workbook:`. Either way, on the re-run C0 re-reads the workbook, its `answers_file` row included, the cheap deterministic stages run again, and a stage's stored output is reused while the hash of the inputs it declares is unchanged, the accepted outputs of C1 and C1.1 among them (A11a; section 12). There is no review stage (decided).

## 2. `spec_manifest.json` (C2 → D0/D1; edited only through `spec_edit.json` records and through the answers code applies)

One entry per stream and unit of the fork's IR, keyed by IR id, with the HYSYS object name from `step9_topology.json`. `role` is `fixed` (a design decision), `tunable` (a continuous decision variable, listed in `variables.json.variables` by `variable_id`; validation fails if a tunable has no variable or a variable no tunable, a check C3's rules pass makes once `variables.json` exists, section 3; a kinetic reactor's volume at the reference feed is `tunable`, A2), `structural` (a structural-tier variable, listed in `variables.json.structural_tier` by `variable_id`: a column stage count; not in the optimizer's `x` in round one, changed between runs by G3, whose edit bumps `base_case_id`; the same one-to-one validation applies), `derived` (computed from other fields), or `estimate` (initial guess for a tear stream).

```json
{
  "manifest_sha256": "<filled by the validator>",
  "name_map_source": "logs/cs4_v12/step9_topology.json",
  "component_order": "<written by D0 from pkg.Components.Names after completion, never typed by hand>",
  "completion": {
    "add_components": ["Benzene", "Methane"],
    "remove_components": ["Fuel Gas", "Air"],
    "substitute_units": [{"unit_id": "H-101", "from": "dynamicfiredheaterop", "to": "heaterop", "reason": "the dynamic furnace never solves in steady state (verified)", "fuel_accounting": "metrics engine: duty / furnace efficiency (workbook:utilities.Fired Heat), fuel priced at workbook:prices.natural_gas"},
                         {"unit_id": "R-101", "from": "conversionreactorop", "to": "pfreactorop", "reason": "kinetics with a source found (decided policy): kinetic reactor, its volume at the reference feed a continuous variable (A2)", "status": "COM path verified by M1 probe 10 on 2026-11-12: pfreactorop solved with a kinetic reaction set once E' was written besides A, E, beta and A' = 0 (beta' was not needed; the base case writes all six), and the volume written with the solver held re-solves, so A2 holds (facts file section 12)"}],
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
                        "product_temperature": {"value": 225, "unit": "C", "role": "fixed", "note": "a degree of freedom this example fixes (preheat split between HP steam and fired heat): it is not among the candidates of variables.json; a run that opens it marks it tunable here, and C3 then lists E101_Tout in variables.json, where a candidate stays listed whether or not the Morris screening keeps it (B3)"}},
              "energy_stream": {"hysys_name": "Q-E-101", "utility": "HP Steam", "provenance": "drawing:hps", "confidence": 0.9}},
    "H-101": {"hysys_name": "H-101 Feed Heater", "type": "heaterop (substituted)",
              "specs": {"PressureDrop": {"value": 70, "unit": "kPa", "role": "fixed"},
                        "product_temperature": {"value": 620, "unit": "C", "role": "tunable", "variable_id": "H101_Tout"}},
              "energy_stream": {"hysys_name": "Q-H-101", "utility": "Fired Heat (1000)", "provenance": "derived:fired heater on the drawing", "confidence": 1.0}},
    "R-101": {"hysys_name": "R-101 Reactor", "type": "pfreactorop (substituted)", "reaction_set": "HDA", "mode": "adiabatic",
              "specs": {"PressureDrop": {"value": 0, "unit": "kPa", "role": "fixed"},
                        "energy_stream_duty": {"value": 0, "unit": "kW", "role": "fixed", "note": "adiabatic: the outlet temperature is a result, gated by the 700 C limit"},
                        "volume": {"value": 9.6, "unit": "m3", "role": "tunable", "variable_id": "R101_V", "provenance": "derived:PFR design equation at the 75 % starting conversion (placeholder until M1)", "note": "the volume at the reference feed, a continuous variable (A2): the costed volume is the written volume x scale_factor (residence time is the intensive quantity); conversion is an output; written through the tube length at a fixed diameter (M1 probe 10)"}},
              "energy_stream": {"hysys_name": "E-R-101 Reactor", "utility": null}},
    "E-102": {"hysys_name": "E-102 Reactor Effluent Cooler", "type": "coolerop",
              "specs": {"PressureDrop": {"value": 30, "unit": "kPa", "role": "fixed"},
                        "product_temperature": {"value": 45, "unit": "C", "role": "tunable", "variable_id": "E102_Tout"}},
              "energy_stream": {"hysys_name": "Q-E-102", "utility": "Cooling Water", "provenance": "derived:cheapest utility clearing the outlet by dT_min", "confidence": 0.8}},
    "T-101": {"hysys_name": "T-101 Benzene Column", "type": "distillation", "condenser_type": "partial",
              "dof_rule": "2 specs + 1 per additional overhead product: vapour vent (S19) and liquid distillate (Benzene Product) -> 3 active specs (purity, recovery, condenser temperature; the vapour rate is a start-up specification only, A3)",
              "pressures": {"top": {"value": 230, "unit": "kPa", "role": "tunable", "variable_id": "T101_P"},
                            "bottom": {"value": 260, "unit": "kPa", "role": "derived:top+30"}},
              "stages": {"value": 30, "role": "structural", "variable_id": "T101_N", "note": "round one: changed between runs by G3", "lower_bound_rule": "about 2 x N_min from the FUG pre-computation at the pinned purity and the highest allowed recovery"},
              "feed_stage": {"value": 15, "role": "derived:N/2", "status": "verified on a standalone column (probe 8): DeleteFeedStream + AddFeedStream at the new stage, then re-specify; SpecifyFeedLocation is accepted without effect; T-101's feed is an upstream product, so the re-attachment goes through the fork's swap helper (M1 probe)"},
              "specs": [{"name": "Benzene purity", "type": "clmcompfracspec", "component": "Benzene", "draw": "Benzene Product (bound through the column-internal copy, cf.MaterialStreams.Item)",
                         "goal": 0.995, "active": true, "role": "fixed", "source": "design_basis.product.purity_min", "note": "purity pinned (decided): on-spec by construction; a column that cannot reach it does not converge (stage-1 failure, about 8.7 s, probe 9)"},
                        {"name": "Benzene recovery", "type": "clmcomprecoveryspec", "component": "Benzene", "draw": "Benzene Product (bound through the column-internal copy, cf.MaterialStreams.Item)",
                         "goal": 0.98, "active": true, "role": "tunable", "variable_id": "T101_rec", "status": "verified (probe 9): created with Specifications.Add, bound with IncludedComponents.Add and SpecifiedDraw, converged"},
                        {"name": "Condenser temperature", "type": "<a column temperature specification on the condenser; its COM type string is found at the M1 column test>", "goal": {"value": "…", "unit": "C"}, "active": true, "role": "fixed", "note": "the third specification on a partial condenser is intensive (A3); if the condenser temperature does not converge, a light-gas recovery to the vent takes its place; the M1 column test tries both, and if neither converges the vapour rate stays active as a declared exception"},
                        {"name": "Ovhd Vap Rate", "type": "template", "goal": {"value": 2, "unit": "kgmole/h"}, "active": false, "role": "startup only: derived from the vent of dissolved light gases, active with the reflux ratio and the distillate rate for the first convergence, then deactivated (A3)"},
                        {"name": "Reflux Ratio", "type": "template", "goal": 1.5, "active": false, "role": "startup only: active with the distillate rate and the vapour rate for the first convergence, then deactivated; the reflux ratio is an output (decided)"},
                        {"name": "Distillate Rate", "type": "template", "goal": {"value": 105, "unit": "kgmole/h"}, "active": false, "role": "startup only: derived from the recovery goal and the benzene in the column feed, active with the reflux ratio and the vapour rate for the first convergence, then deactivated"}],
              "energy_streams": {"condenser": {"hysys_name": "Q-Condenser", "utility": "Cooling Water"}, "reboiler": {"hysys_name": "Q-Reboiler", "utility": "MP Steam"}}},
    "TEE_FROM_V-102_OVERHEAD": {"hysys_name": "Tee from V-102 (overhead)", "type": "teeop",
              "splits": [{"to": "S8", "fraction": 0.9}, {"to": "S16", "fraction": 0.1, "role": "tunable", "variable_id": "purge"}]},
    "RCY-1": {"type": "recycle", "tear_stream": "S8", "max_iterations": 20, "sensitivities": "default 10 during the search, tightened for the final solve"},
    "RCY-2": {"type": "recycle", "tear_stream": "S11", "max_iterations": 20}
  },
  "reaction_sets": {"HDA": {"reactions": ["HDA"], "fluid_package": "Basis-1"}},
  "dof_ledger": [{"unit_id": "T-101", "needs": ["condenser_type", "top pressure", "bottom pressure", "3 specs"], "status": "PROVIDED"},
                 {"unit_id": "R-101", "needs": ["reaction set (HDA, kinetic)", "adiabatic duty or outlet T", "pressure drop", "volume (kinetic reactor; a continuous variable at the reference feed, R101_V)"], "status": "PROVIDED", "note": "the volume is a derived starting value, never MISSING: C2 sizes it by rule from the sourced rate law at the 75 % starting conversion, so only the rate law itself can be missing (stop_rule); probe 10 settled it: a PFR's specified pair is tube length and diameter (its volume is calculated), so besides the volume D1 writes a fixed diameter (derived:L/D, not a second variable), and the volume is written through the length"},
                 {"unit_id": "V-101", "needs": ["pressure drop"], "status": "DEFAULT:0 kPa"}],
  "solve_order": ["D0 completion", "feeds", "tears as fixed feeds (RCY-1, RCY-2 estimates)", "V-101", "P-101A/B", "MIXER_TO_E-101", "E-101", "H-101", "R-101", "E-102", "V-102", "C-101A/B", "TEE", "V-103", "E-103", "T-101 (reflux ratio + vapour rate + distillate rate first; the purity, recovery and condenser-temperature specs after the first convergence)", "E-105", "close:RCY-1", "close:RCY-2"]
}
```

What D0 and D1 do with it: **D0 (case completion, deterministic)** opens the `.hsc`, runs the preflight, adds and removes components inside `StartBasisChange` / `EndBasisChange`, substitutes the fired heater, creates and attaches energy streams, inserts a Recycle operation at every tear (cycle detection on the IR graph; one tear per fundamental cycle at a stream that cuts every branch of it), writes `component_order` from the package, builds the handle table of the names as HYSYS stores them, against which C3's rules pass later checks every handle (A8c), and bumps `base_case_id`. **D1 (specification)** then holds the solver, writes streams in `solve_order`, writes unit specs and utility tags, builds the reaction set (`ReactionPackageManager`, verified), writes the tear estimates, releases, runs columns, gates, saves `base.hsc`.

Three rules shape what C2 writes here. Purity (A1): the purity pin of the example applies where the product leaves a column with a condenser or a reboiler; code reads the unit type from the flowsheet, and no setting chooses. The unit that counts is the one whose draw the product is: in cs4 the product stream S15 leaves the product cooler E-105, and the pin sits on the distillate of T-101 (the examples call that draw `Benzene Product`, a placeholder that M1 replaces: in the fork's cs4 case the name belongs to S15). How code follows a product stream back through units that do not change its composition is left open until M1 (plan section 9.4), where it is fixed with the cs5 afternoon described below. Where the product leaves any other unit, as in cs5, whose product leaves the absorber A-101, C2 binds nothing: the manifest holds no pinned purity specification, the stage-1 purity test of the gate does not run, and C3 emits a `purity_min` outcome constraint instead (section 3). The test is a time-boxed afternoon in the GUI on the fork's cs5 case at M1, which shows whether the absorber's product can meet `purity_min` and which handle moves it. Reactor volume (A2): a kinetic reactor's `volume` is the volume at the reference feed and is `tunable`, a continuous variable of the search; the costed volume is the written volume × `scale_factor`. The validator asserts what exact scaling then needs, a fixed pressure drop and a duty that is zero or scales with the feed, and from M1 it lists which extensive values a manifest may hold. The condition is M1 probe 10, which must show a volume write with the solver held, then a re-solve; if it fails, the volume is declared `fixed` and the report says reactor size was not searched. Probe 10 showed it on 2026-11-12 (`HYSYS_COM_OPTIMIZATION_FACTS.md` section 12). Third specification (A3): on a partial condenser the third active specification is the condenser temperature; if that does not converge, it is a light-gas recovery to the vent; the overhead vapour rate remains a start-up specification only. The M1 column test tries both; if neither converges, the rate stays as a declared exception.

The manifest in the run. A C2 output rejected three times ends the run in the error exit (A9a). Code copies the `MISSING` entries of the `dof_ledger` to the design basis; C1.1 and C2 each run once more, and an entry still missing is stop (a) (B9). The base case is built and gated before C3 writes `variables.json` (A8c): during the build the router's swap guard reads the manifest's `tunable` marks (section 4), the stage-1 purity test reads the pin from the manifest, and the gate applies stage 1 only. Code writes each filled answer that targets the manifest to its key after every pass of C2 and of D1.2, with provenance `user`, so a user's value wins over a later edit by D1.2 (A10b; section 11). The run folder keeps the manifest as C2 wrote it with the answers applied; the base-case build, D0 to D1.2, is stored as one unit under its base key, with the gated manifest, and is reused while that key is unchanged (A11a; section 12).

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
     "provenance": "derived:design_basis.utilities (cooling-water supply 30 C + dT_min 10 K)", "confidence": 0.8, "class": "heuristic", "justification": "separator temperature; the lower bound keeps E-102 on cooling water"},
    {"id": "R101_V", "equipment": "R-101", "kind": "continuous", "unit": "m3", "lower": 5, "upper": 20, "initial": 9.6,
     "hysys_handle": {"object": "operation", "name": "R-101 Reactor", "member": "TubeLengthValue (written as V / (pi/4 x D^2 x N) at the fixed TubeDiameterValue; verified in M1 probe 10, where TotalVolume was refused while length and diameter were the specified pair)", "written_as": "the volume at the reference feed; the costed volume is the written volume x scale_factor"},
     "provenance": "derived:residence-time window around the base-case conversion", "confidence": 0.6, "class": "heuristic", "justification": "kinetic reactor only (decided policy); conversion is an output",
     "status": "a continuous variable: M1 probe 10 showed the volume write with the solver held, then a re-solve, on 2026-11-12, so the condition of A2 holds (facts file section 12)"}
  ],
  "structural_tier": [
    {"id": "T101_N", "equipment": "T-101", "kind": "integer", "unit": "stages", "lower": 15, "upper": 45, "initial": 30,
     "hysys_handle": {"object": "tray_section", "name": "T-101 Benzene Column/Main Tower", "member": "NumberOfTrays"},
     "status": "stage count verified writable; the feed is re-created at N/2 (delete and re-add, verified in probe 8); N changes between runs (G3) in round one"}
  ],
  "constraints": [
    {"id": "purity_spec_met", "kind": "check", "class": "hidden", "handled_by": "stage-1 gate (label spec_not_met), which runs this test only where a pin exists (A1) and, during the base-case build, reads the pin from the manifest (A8c): the mole fraction of Benzene in S15 must be within 1e-4 of the pinned purity_min (design_basis.product.purity_min, workbook:run.purity_min); purity is pinned as a column spec, so a mismatch means the spec is inactive; never a slack"},
    {"id": "reactor_T_max", "kind": "outcome", "type": "upper_limit", "class": "measurable",
     "read": {"object": "stream", "name": "Reactor Effluent", "member": "Temperature", "unit": "C"},
     "limit": {"value": 700, "unit": "C"}, "source": "operating_windows (hard)", "slack_scale": {"value": 10, "unit": "K", "from": "design_basis.utilities.dT_min (workbook:sizing.dT_min_C)"}},
    {"id": "h2_ratio", "kind": "outcome", "type": "ratio_limit", "class": "measurable",
     "read": {"numerator": {"object": "stream", "name": "Heated Feed", "member": "ComponentMolarFlowValue", "components": ["Hydrogen"]},
              "denominator": {"object": "stream", "name": "Heated Feed", "member": "ComponentMolarFlowValue", "components": ["Toluene", "Benzene"]}, "unit": "mol/mol", "note": "H2 / aromatics at the reactor inlet"},
     "limit": {"min": 5, "unit": "mol/mol"}, "source": "operating_windows (hard)", "slack_scale": {"value": 5, "unit": "mol/mol", "from": "the limit itself"}},
    {"id": "condenser_utility", "kind": "outcome", "type": "temperature_approach", "class": "measurable",
     "read": {"object": "stream", "name": "Benzene Product", "member": "Temperature", "unit": "C", "note": "the column-internal copy of the liquid distillate (cf.MaterialStreams.Item), which leaves the condenser at the condenser temperature; with that temperature an active specification (A3) the read is a specified value, and what the constraint then measures is left open until the M1 column test (plan section 9.4)"},
     "limit": {"supply_T": {"value": 30, "unit": "C", "from": "design_basis.utilities.cooling_water.supply_T (workbook:utilities.Cooling Water)"},
               "dT_min": {"value": 10, "unit": "K", "from": "design_basis.utilities.dT_min (workbook:sizing.dT_min_C)"}},
     "source": "plausibility rule", "slack_scale": {"value": 10, "unit": "K", "from": "design_basis.utilities.dT_min (workbook:sizing.dT_min_C)"}},
    {"id": "production", "kind": "equality", "enforced_by": "evaluator:exact scaling of the reference feed, so that the mass flow of Benzene in S15 equals the target (all tunables are intensive, except the reactor volume, which is written at the reference feed and costed x scale_factor, A2; assert at validation)"},
    {"id": "convergence", "kind": "hidden", "class": "hidden", "handled_by": "stage 1 of the gate passes; feasibility classifier (labels from every phase; steers densification); in a backbone COBYQA run a failure the G2 ladder cannot recover ends the run, its best point kept"}
  ],
  "objectives": [{"id": "capex_MUSD", "direction": "min", "unit": "MUSD (total module cost in the workbook's economics.cost_year; not annualized)"},
                 {"id": "opex_MUSD_y", "direction": "min", "unit": "MUSD/y (utilities + raw materials - by-product credits at the workbook's run.operating_hours)"},
                 {"id": "co2e_kg_t", "direction": "min", "unit": "kg CO2e per tonne of Benzene (scope 1 + 2)"}],
  "reported": ["energy_GJ_t", "purity", "recovery", "co2e_annual_t_y"],
  "identifier_rule": "one name per quantity everywhere: the objective ids are the ledger and Pareto-record metric keys",
  "reference_point": {"policy": "per problem, frozen when phase 1 ends (A15): component-wise worst feasible value over the rows of phases 0 and 1 and the base row + 10 % of the range, minimization convention; with fewer than 10 feasible rows the worst values and the range behind the 10 % margin both come from the converged rows; in a benchmark it is frozen when phase 1 of every seed has ended, over these rows of all seeds and engines; stored in search.json; run_manifest.json records the rule that set the point"}
}
```

C3 writes this file after the base case has passed the gate (A8c; the chain is C2 → D0 → D1 → D1.1 ⇄ D1.2 → C3 → E4), from the gated manifest, D0's handle table and the base-case values, with the design basis and the knowledge base; until C3 takes this place at M3 the file is written by hand against a base case that exists, in the same order, and it uses the catalogue below from M1. C3 does not write `initial`: code reads it back from the gated base case (A8b). Validation, by C3's rules pass: every handle is in D0's handle table, which holds the names as HYSYS stores them, and the member is in the verified table; every pair of bounds contains the value it must contain, the base-case value (`lower < initial < upper`); units match the member; no two variables write the same handle; every `tunable` in the spec manifest has a variable and vice versa; the production-target policy matches the manifest (exact scaling only when no extensive spec is written, apart from the extensive values the validator's list allows, the reactor volume at the reference feed among them, A2; section 2); every measurable constraint has a type of the catalogue below with its slots filled, among them a `slack_scale` (plan section 7.1, scale discipline), and every constant a user may set names its workbook row (plan rule 7).

After C3. A C3 output rejected three times ends the run in the error exit (A9a); it is found after the build, not before it, and the re-run reuses the stored base case (section 12). Code writes each filled answer that targets this file to its key after C3's pass (A10b; section 11); the file as answered is part of the search identity, so an answered bound or limit is a new search (A11b; section 12). Once written and answered, the file is never rewritten: a `bound` edit of G3 is a row of `spec_edits.jsonl`, and the bounds in force are the bounds of this file with the `bound` rows so far (A17; section 4). `variables` lists every candidate variable, seven on cs4 (the reactor volume among them, since M1 probe 10 verified its write, A2): the subset kept after screening, six on cs4, is E4's field `active_variables` of `optimizer_config.json` (A5; section 5), every ledger row lists all candidates (section 7), and the models take them scaled by the bounds of this file (B3).

Constraint catalogue (A8a). A measurable constraint, an entry of kind `outcome`, carries no free text. It names its `type`, one of six in a closed catalogue, the HYSYS read (`read`: object, name, member and unit, the shape a variable's `hysys_handle` already has), the limit (`limit`) with its `source`, and the `slack_scale`. C3 picks the type and fills its slots; code computes the signed slack, which is zero or positive when the constraint is met, and the engine uses the slack divided by its `slack_scale` (plan section 7.1, scale discipline). The six types and what an entry names are decided; the slot names inside `read` and `limit` are a rendering of that rule and are fixed in code at M1, where the hand-written `variables.json` first uses the catalogue.

| `type` | signed slack that code computes | slots C3 fills |
|---|---|---|
| `upper_limit` | `limit` − the read | `read` (object, name, member, unit); `limit` (value, unit) with its `source`; `slack_scale` (for a temperature limit the minimum approach `dT_min`, as in `reactor_T_max`) |
| `lower_limit` | the read − `limit` | as `upper_limit` |
| `ratio_limit` | the ratio of two reads against its limit: the ratio − `min`, or `max` − the ratio | `read` (`numerator` and `denominator`, each an object, a name, a member and the components it sums; the unit of the ratio); `limit` (`min` or `max`) with its `source`; `slack_scale` (the limit itself, as in `h2_ratio`) |
| `temperature_approach` | the margin by which the read temperature clears a second temperature, less the minimum approach; in `condenser_utility` the read − `supply_T` − `dT_min` | `read`; `limit` (the second temperature and the minimum approach, each with where it comes from) with its `source`; `slack_scale` (the minimum approach) |
| `duty_sign` | the duty in its required direction, negative when the sign is wrong; the limit is zero (the `duty_sign` slacks of section 6) | `read` (the duty of an energy stream) and the direction the duty must have; `limit` (zero) with its `source`; `slack_scale` (the base-case magnitude of that duty) |
| `purity_min` | the read purity of the product − `purity_min` | `read` (the product stream and the product component); `limit` (`purity_min`) with its `source` (`workbook:run.purity_min`); `slack_scale` (1 − `purity_min`) |

The entries of kind `check`, `equality` and `hidden` have no type and no slack; each names the code that enforces it (`handled_by`, `enforced_by`). `purity_spec_met` is the stage-1 purity test: it is present only where a pin exists (A1), and during the base-case build the gate reads the pin from the manifest (A8c). No slack is measured at the base-case build, where this file does not exist yet and the gate applies stage 1 only (section 2): stage 2 fails no solve, and the slacks are first measured on the base row (A8c, A13a).

cs4 pins its purity, so the example holds no entry of type `purity_min`. A product that is not the draw of a column with a condenser or a reboiler, such as cs5's, which leaves the absorber A-101, has no pin: C2 binds nothing, there is no `purity_spec_met` entry, and C3 emits one `purity_min` entry (A1). Its slack is measured with the other stage-2 slacks and joins the screening metrics. As an illustration of the type only:

```json
{"id": "purity_min", "kind": "outcome", "type": "purity_min", "class": "measurable",
 "read": {"object": "stream", "name": "<the product stream>", "member": "ComponentMolarFractionValue", "components": ["<the product>"], "unit": "mol fraction"},
 "limit": {"value": "…", "unit": "mol fraction"}, "source": "design_basis.product.purity_min (workbook:run.purity_min)",
 "slack_scale": {"value": "…", "unit": "mol fraction", "from": "1 - purity_min"}}
```

## 4. `spec_edit.json` (D1.2 and G3 → deterministic router → D1)

Every LLM-proposed change to the specification manifest or to a bound in force is one of these records; the router refuses anything else. Each record is one row of a `spec_edits.jsonl`: D1.2's rows are stored with the base-case build (`base/<base key>/`) and G3's rows in the search folder (`search/<search id>/`; section 12).

```json
{"edit_id": "e-017", "author": "G3", "base_case_id": "bc-003", "manifest_sha256": "<before>",
 "op": "stage_count", "target": {"unit_id": "T-101", "member": "stages"},
 "old": {"stages": 30, "feed_stage": 15}, "new": {"stages": 36, "feed_stage": 18},
 "guard": {"bound_class_touched": null, "hard_bound_violated": false, "structural_bounds_kept": "15 <= 36 <= 45 (T101_N)"},
 "reason": "column_unconverged failures cluster at T101_rec > 0.98 on bc-003: the pinned purity 0.995 with that recovery is out of reach on 30 stages; raise the stage count to 36 and re-create the feed at N/2; the active specs stay purity + recovery + condenser temperature and the reflux ratio stays an output", "outcome": "<filled by D1.1: pass | fail>"}
```

`op` ∈ {`spec_type`, `spec_pair_swap`, `condenser_type`, `estimate`, `tolerance`, `pressure`, `algorithm`, `bound`, `stage_count`, `purge`, `recycle_estimate`, `feed_stage`, `stop_with_question`}. `feed_stage` is verified on a standalone column (probe 8); the in-flowsheet re-attachment is an M1 probe. `stop_with_question` ends the run with `questions.json` (decided: no human in the loop); the menu holds no component-splitter substitution, and a column the remaining edits cannot converge ends in `stop_with_question` (A7). An edit that touches a `hard` bound is refused by the router, and so is a `spec_pair_swap` whose `new` list omits the purity spec of a column that carries the pin, drops the recovery spec while it carries a variable (during the base-case build the guard reads the manifest's `tunable` mark, because C3 has not yet written `variables.json`; afterwards it reads `variables.json`; A8c), or contains `Reflux Ratio` (decided: purity pinned, the reflux ratio an output; the reflux-ratio + distillate-rate set of the first convergence, with the vapour rate on a partial condenser (A3), is D1's own protocol, never a `spec_edit`).

A `bound` edit is a row of `spec_edits.jsonl` in the search folder, applied by the router (A17). It changes no manifest and makes no new base case, and `variables.json` is never rewritten: the bounds in force are its bounds with the `bound` rows so far, and rows outside a narrowed bound stay in the ledger, the models and the archive. Only a manifest edit makes a new base case. D1.2 keeps three rounds, and the count restarts after an applied answer; an edit that gives a manifest hash already tried at the gate is refused and counts as a round; the earlier rows of `spec_edits.jsonl` are shown to D1.2 and to G3 (B10). An output the validator rejects is asked for again twice, with the validator's message; after three rejected outputs D1.2's round counts as failed and G3's edit counts as refused (A9a). D1.2's edits are not carried into the re-run of a stopped run: they are listed in its report, and the re-run starts from the manifest as C2 wrote it, plus the answers (A10c; section 11); a gated base-case build stored under an unchanged base key is reused with its edits (A11a; section 12). Six questions about G3's manifest edits and its trigger, among them how a re-run replays stored edits, are open until M5 (plan section 9.4).

## 5. `optimizer_config.json` (code, with two fields from E4 → E3; a deterministic default exists so E4 is optional)

```json
{"engine": "screening -> sobol -> epsilon_constraint_cobyqa -> trust_region_qlognehvi (the one fixed sequence; decided)", "sequential": true,
 "active_variables": ["H101_Tout", "purge", "H2_to_tol_fresh", "T101_rec", "T101_P", "E102_Tout"], "scaling": {"purge": "log"},
 "objectives": ["capex_MUSD", "opex_MUSD_y", "co2e_kg_t"], "outcome_constraints": ["reactor_T_max", "h2_ratio", "condenser_utility"],
 "phases": [{"name": "screening", "design": "morris", "morris_r": 10, "failed_endpoints": "effects dropped; mu* over the surviving effects, normalized by each metric's range"}, {"name": "init", "design": "sobol", "points": 14, "rule": "sobol_factor x (d + 1), d = 6 kept variables"},
            {"name": "backbone", "solver": "cobyqa", "runs": ["min capex_MUSD (augmented)", "min opex_MUSD_y (augmented)", "min co2e_kg_t (augmented)", "min opex_MUSD_y | capex_MUSD <= ideal + 0.5 range", "min opex_MUSD_y | capex_MUSD <= cap_a, co2e_kg_t <= cap_b (largest gap of the archive front)"], "augmentation_delta": 0.001, "normalization": "ideal-nadir of the archive, refreshed after the anchors; caps dimensionless f/cap - 1 <= 0; measurable slacks divided by their slack_scale (variables.json); TAC never in the loop", "backbone_evals_per_run": 30, "warm_start": "among the rows of origin base, init, backbone and densify that phases 0 to 2 use (the base row and the rows returned to their own requests): the archive point best for the run's own subproblem (capped run: least violating, ties by lowest OpEx); with no feasible point, the least-violating converged row among them", "on_hidden_failure": "end_run_keep_best (COBYQA callback)"},
            {"name": "densify", "acquisition": "qLogNEHVI", "classifier": "always on: one variational GP classifier; log P(feasible | x) added to the log acquisition", "trust_region": "SCBO", "q": 1, "budget_solves": "remainder", "normalization": "ideal-nadir frame of the archive frozen when this phase starts; objectives and the reference point of search.json (objective units) mapped into it and negated for BoTorch; slacks divided by their slack_scale"}],
 "solve_budget": 400, "from_workbook": ["solve_budget", "morris_r", "sobol_factor", "backbone_evals_per_run", "augmentation_delta", "cap_fraction_capex", "cobyqa_radius_init", "cobyqa_radius_final", "hv_plateau_pct", "hv_window", "seed"], "settings_sha256": "…",
 "benchmark_baselines": ["nsga2", "random"],
 "stopping": {"hv_plateau_pct": 1.0, "hv_window": 30}, "reference_point": "from search.json"}
```

E4 writes two fields of this file, the two on the example's second line (A5): `active_variables`, the kept subset (6–8 variables), and `scaling`, the log-scaling flag per variable (a variable listed with `log` is log-scaled). Its inputs are `variables.json` and the screening rows, and it is called once after each screening; whether a new base case screens again, and so calls E4 again, is an M5 question (plan section 9.4). The two fields, or the deterministic default used in their place (the fallback after three rejected outputs, A9a, and the M6 benchmark arm), are stored in the search folder (`search.json`, section 12) and reused whenever the search is entered again. Code fills every other field from the workbook (the `from_workbook` keys) and the decisions, on every run, so a raised `solve_budget` takes effect on a re-run; the budget of each phase and the point count of the initial design come from the workbook, never from E4.

The rules behind the example's strings. After screening every proposal holds a dropped variable at its manifest value; warm starts, trust-region centres and drift-check subjects are chosen among the rows that do the same (origin `base`, `init`, `backbone`, `densify`); and the GPs and the classifier take all candidates as inputs, scaled by the bounds of `variables.json` and not by the data range (B3). Phases 0 to 2 use only the base row and the rows returned to their own requests, so their archive, ideal and nadir, warm starts and caps are the same in a re-run as in the first run; phase 3 fits its models on every search row of the ledger (A12b). With no feasible point a backbone run starts from the least-violating converged row among the rows a warm start is chosen from; with fewer than two feasible rows the ideal and the nadir come from the converged rows, and the cap pair of the fifth run is placed in the largest gap of their non-dominated subset (B5). A capped backbone run is not ended early on its caps: a run whose caps cannot be met spends its calls (A14c). Like every backbone run it still ends at the first stage-1 failure the G2 ladder cannot recover, a point written with label `timeout` after its one retry included (B7). `solve_budget` counts search rows (section 7), and `backbone_evals_per_run` counts COBYQA calls, a start served from the ledger included (B2). Where the product has no purity pin (section 6), the `purity_min` constraint is one of the `outcome_constraints`, and its slack joins the screening metrics (A1). The loop ends by `solve_budget`, by the plateau rule of `stopping`, which is tested in phase 3 only, over the feasible `densify` rows of the current base case and not before `hv_window` of them exist (A14a), or by a trust-region collapse during which no new row was written (B4). Any other collapse is no stop: the length returns to its initial value and the counters to zero, the centre is chosen again and the models keep every row (A14b). The rule that ended the search is recorded in `search.json` (A12c), and plan section 7.1 gives the rules in full.

## 6. `gate_record.json` (D1.1 → ledger, G1, G2)

```json
{"status": "ok | failed", "failure_label": null,
 "hidden": {"solver_idle": true, "sentinels": 0, "columns": {"T-101": true}, "recycles": {"RCY-1": "Converged", "RCY-2": "Converged"}, "balance_rel_error": 2.1e-6, "purity_spec_met": true, "com_error": null, "timeout": false},
 "slacks": {"reactor_T_max": 31.4, "h2_ratio": 0.6, "condenser_utility": 12.3, "duty_sign": {"H-101": 8400, "E-102": 9100}},
 "plausibility_flags": []}
```

`failure_label` ∈ {`com_error`, `timeout`, `recycle_unconverged`, `column_unconverged`, `sentinel`, `balance`, `over_specified`, `spec_not_met`, `no_product`} for hidden failures; measurable violations never produce a failure label, they produce negative slacks; a duty-sign slack is the duty in its required direction in kW (negative when the sign is wrong), scaled by the base-case magnitude of that duty; the two `duty_sign` slacks of this example belong to two entries of type `duty_sign` in `variables.json`, for H-101 and E-102, that the examples of sections 3, 5, 7 and 8 leave out.

`no_product` is a converged point with no product flow: it has no `scale_factor`, is written as a stage-1 failure and gets no recovery ladder (B1). A timed-out point is retried once from a reopened base, then written with label `timeout`; the limit is the workbook's `eval_timeout_s` (section 10; B7). The stage-1 purity test (`purity_spec_met`, label `spec_not_met`) runs only where a pin exists, that is where the product is the draw of a column with a condenser or a reboiler (section 2 says which unit counts); elsewhere the purity is the `purity_min` outcome constraint, a signed slack among `slacks`, scaled by 1 − `purity_min` (section 3; A1). At the base-case build the gate applies stage 1 only: the purity test reads the pin from the manifest, and the slacks are first measured on the base row (section 7; A8c). `plausibility_flags` are rule-based: F1 writes them, no point is removed by a flag, and the report lists them (A4). Which file holds the flags F1 writes is left open until M4 (plan section 9.4): A4 names this field, but the gate record is written by D1.1 and E1 is the only writer of the ledger (B1).

## 7. Evaluation ledger row (`evaluations.jsonl`, written by E1)

```json
{"eval_id": 137, "run_id": "r-2026-10-29-a", "base_case_id": "bc-003", "manifest_sha256": "…", "origin": "densify",
 "x": {"H101_Tout": 627.5, "purge": 0.084, "H2_to_tol_fresh": 2.87, "T101_rec": 0.985, "T101_P": 236.0, "E102_Tout": 41.0, "R101_V": 9.6},
 "gate": {"status": "ok", "failure_label": null, "slacks": {"reactor_T_max": 31.4, "h2_ratio": 0.6, "condenser_utility": 12.3}},
 "recovery_rung": 0, "n_solves": 1, "solve_s": 0.31, "acq_s": 4.8, "scale_factor": 1.52,
 "raw": {"duties_kW": {"E-101": 2210, "H-101": 8400, "E-102": -9100, "T-101/cond": -2300, "T-101/reb": 2450}, "power_kW": {"C-101A/B": 410, "P-101A/B": 4},
         "utilities": {"E-101": "HP Steam", "H-101": "Fired Heat (1000)", "E-102": "Cooling Water", "T-101/cond": "Cooling Water", "T-101/reb": "MP Steam"},
         "product": {"benzene_mass_flow_kg_h": 12500, "x_benzene": 0.9950}, "reactor_T_out_C": 668.6, "reflux_ratio": 1.62, "reactor_volume_m3": 14.6},
 "e2_breakdown": {"sizes": {"T-101": {"diameter_m": 1.4, "height_m": 22.3}}, "capex_by_unit_MUSD": {"T-101": {"bare_module": 1.9, "base_bare_module": 1.6}, "H-101": {"bare_module": 2.4, "base_bare_module": 2.0}}, "utility_cost_by_unit_MUSD_y": {"H-101": 1.1, "T-101/reb": 1.4}},
 "metrics": {"capex_MUSD": 9.8, "opex_MUSD_y": 123.1, "energy_GJ_t": 5.9, "co2e_kg_t": 312, "co2e_annual_t_y": 31200, "purity": 0.9950, "recovery": 0.9850},
 "derived": {"capex_grassroots_MUSD": 13.3, "capex_annualized_MUSD_y": 1.59, "capex_straight_line_MUSD_y": 0.98, "tac_MUSD_y": 124.69, "tac_USD_t": 1247,
             "annualization": {"interest_rate": 0.10, "n_life": 10, "crf": 0.16275, "n_dep": 10, "salvage_MUSD": 0, "cost_year": 2024, "price_years": [2024], "mixed_basis": false, "settings_sha256": "…"}},
 "tolerances": "search"}
```

E1 is the only writer of `evaluations.jsonl` and appends one row for every point it solves, failures included (B1); the row of a failed point carries its stage-1 label in `gate` (section 6). A search has one ledger, in its search folder (section 12). `origin` names the step that asked for the solve, and it sorts the rows into two families (B2). Search rows have origin `base` (the first row of a search: E1 evaluates each base case once at its initial values, A13a), `screening`, `init`, `backbone` or `densify` (the four phases of `optimizer_config.json`): they are counted by `solve_budget`, are training data and are archive members when feasible. Check rows solve a stored point again: a `verify` row verifies a candidate of the front (section 8), the `eps_pair` rows measure ε and ε_g right after phase 1 on the converged rows of phases 0 and 1, the base row included, and a `drift_check` row tests warm-start drift, from phase 2 on (B6). A check row carries `verifies`, the `eval_id` of the row it checks, is not counted, never trains a model and gets no recovery ladder (A16a). `solve_budget` counts the search rows stored in the ledger, not solver calls: the retries of the recovery ladder stay inside one row (`n_solves`), and a row served by the lookup below is not counted twice. A `bound` edit of G3 removes no row: rows outside a narrowed bound stay in the ledger, the models and the archive (A17; section 4).

`x` lists every candidate variable of `variables.json`, in the variables' own units (B3): the row stores these requested values exactly as E3 emitted them, and the returned values at full precision (A12a; the example rounds its numbers). On cs4 that is seven values, the reactor volume `R101_V` among them: a continuous candidate, written at the reference feed and costed at the written volume times `scale_factor` (A2; probe 10 verified the volume write at M1). `raw` holds the results scaled to the production target, so its `reactor_volume_m3` is that costed volume (9.6 m3 × 1.52 = 14.6 m3). In this example the screening kept six of the seven and dropped `R101_V`, so every proposal after screening holds it at its manifest value (section 5). `run_id` is the id of the invocation that wrote the row; the run folder is named by `run_name` (A11d; section 12). `tolerances` is `search` on search rows and on `drift_check` rows, and `reporting` on `verify` and `eps_pair` rows (A16a). `scale_factor` is the exact feed scaling that met the production target; a converged point with no product flow has no `scale_factor` and is written as a stage-1 failure with label `no_product` (B1); `n_solves` counts every HYSYS solve the point cost (retries included); `acq_s` is the optimizer's time to propose the point. `derived` holds the reporting columns of decision 12, computed from `metrics`, E2's breakdown and the `settings_resolved.json` entries `interest_rate`, `n_life`, `n_dep`, `salvage_MUSD`, `grassroots_factor`, `cost_year`, `production_target`, `operating_hours` and `basis_flags`; they are never objectives, and the grass-roots cost is derivable because the breakdown stores the base bare-module costs beside the bare-module costs; `mixed_basis` is true when a price the row used is dated outside the cost year (C0's `basis_flags`), and every column that adds CapEx to OpEx is then reported with that flag. F1 recomputes the same columns from the verified metrics (section 8).

Before it solves, E1 looks the request up in the search's ledger: same base case, same requested values; a check row matches on its origin and the row it checks (A12a). A hit returns the stored row and writes nothing; a miss is solved live, and a search row is then counted (A12d). The lookup is active in every run, so a COBYQA start that is already a ledger row costs no solve, and a re-run that keeps its ledger is served every request that is already a row (section 12). `solve_budget` is checked before every point in every phase, after the lookup (A14a). A truncated last line is cut from the file before anything is appended.

A check row has the same fields and adds `verifies`. The row below is the `verify` row of the search row above, written by a later invocation of the same run folder:

```json
{"eval_id": 512, "run_id": "r-2026-10-30-a", "base_case_id": "bc-003", "manifest_sha256": "…", "origin": "verify", "verifies": 137,
 "x": {"H101_Tout": 627.5, "purge": 0.084, "H2_to_tol_fresh": 2.87, "T101_rec": 0.985, "T101_P": 236.0, "E102_Tout": 41.0, "R101_V": 9.6},
 "gate": {"status": "ok", "failure_label": null, "slacks": {"reactor_T_max": 31.1, "h2_ratio": 0.6, "condenser_utility": 12.3}},
 "recovery_rung": 0, "n_solves": 1, "scale_factor": 1.52,
 "metrics": {"capex_MUSD": 9.8, "opex_MUSD_y": 123.2, "energy_GJ_t": 5.9, "co2e_kg_t": 312.6, "co2e_annual_t_y": 31260, "purity": 0.9950, "recovery": 0.9850},
 "tolerances": "reporting", "…": "the other fields of a search row"}
```

F1 asks E1 for a `verify` row for each candidate of the front (plan section 7.2) and reuses its stored `verify` rows (A16b). The same evaluation saves the converged case as `verified/<eval_id>.hsc` in the search folder, here `verified/137.hsc`: the file is named by the `eval_id` of the search row it verifies and is saved before the verify row is appended, so every converged `verify` row has its file (A16d). Only a `verify` evaluation saves a case: no field of a row names a file, and a search row or an `eps_pair` row saves nothing. After a row at reporting tolerances E1 writes the search tolerances back, after the save where there is one (A16a). A failed verify is listed as unverified in the report, and a `drift_check` that fails stage 1 counts as drift (B6).

## 8. Pareto point record (`pareto/point_<eval_id>.json`, written by F1)

```json
{"eval_id": 137, "base_case_id": "bc-003", "x": {"…": "…"},
 "metrics_search": {"capex_MUSD": 9.8, "opex_MUSD_y": 123.1, "co2e_kg_t": 312.0}, "metrics_verified": {"capex_MUSD": 9.8, "opex_MUSD_y": 123.2, "co2e_kg_t": 312.6},
 "verified": true, "verification": {"re_solved_from": "base.hsc", "tolerances": "reporting", "max_diff_over_range": 0.0019, "within_epsilon": true}, "slacks_verified": {"reactor_T_max": 31.1, "h2_ratio": 0.6, "condenser_utility": 12.3}, "at_limit": [], "scale_factor": 1.52,
 "derived": {"capex_grassroots_MUSD": 13.3, "capex_annualized_MUSD_y": 1.59, "capex_straight_line_MUSD_y": 0.98, "tac_MUSD_y": 124.79, "tac_USD_t": 1248, "implied_carbon_price_USD_tCO2e": 38.5,
             "annualization": {"interest_rate": 0.10, "n_life": 10, "crf": 0.16275, "n_dep": 10, "salvage_MUSD": 0, "cost_year": 2024, "price_years": [2024], "mixed_basis": false}},
 "hsc": "pareto/point_137.hsc", "knee": false, "tac_minimal": false, "notes": "lowest CO2e per tonne on the front; purity pinned at 0.995"}
```

F1 writes one record for each point of the reported front and copies the point's case beside it, both named by the `eval_id` of the search row (A16d): `pareto/point_<eval_id>.json` and `pareto/point_<eval_id>.hsc`, here `point_137`. `metrics_search` comes from that search row; `metrics_verified`, `slacks_verified` and `scale_factor` come from its `verify` row, the ledger row whose `verifies` is this `eval_id` (section 7), and the `verification` block records how that row was solved and how far its metrics lie from the search row's. The case is a copy of `verified/<eval_id>.hsc`, the file the verify evaluation saved, so it holds exactly the state whose metrics are reported: it is at the reference feed and holds the reporting tolerances, and the record gives its `scale_factor`. Only the candidates F1 verified have an `.hsc` (about 30 files in a cs4 search); any other row is re-created from its `x`. `at_limit` lists the constraints whose verified slack lies within ±ε_g, none in this example (A16c): ε_g is the constraint counterpart of ε, measured on the same search-versus-verified pairs, per constraint the 95th percentile of the difference in scaled slack, and printed in the constraint's own unit. A point with such a slack is kept; a point with a verified slack below −ε_g leaves the front and is listed in the report.

`derived` is recomputed by F1 from `metrics_verified`, the base bare-module costs in E2's breakdown of the verification re-solve (for the grass-roots cost) and the same `settings_resolved.json` entries as in section 7; the implied carbon price is 1000 × (tac_USD_t,k − tac_USD_t,min) / (co2e_kg_t,min − co2e_kg_t,k), where min is the TAC-minimal front point (equivalently TAC in USD/y over the annual CO2e in t/y), in USD per tonne of CO2e avoided, and is undefined (null) for that point and for every front point whose CO2e is not lower than its (the denominator is zero or negative). Differences between search and verified metrics are fractions of each metric's archive range, never of its value, because OpEx may be negative. The reported front is computed from `metrics_verified` only: it is the ε-non-dominated subset of the verified points whose verified slack is at least −ε_g (A16b); ε is the 95th percentile of |metrics_search − metrics_verified| over the `eps_pair` rows of the ledger, that is over the converged points of the pooled screening and initial designs (phases 0 and 1) and the base row, each re-created from `base.hsc` at the reporting tolerances right after phase 1 (B6; `AGENT_STRUCTURE_PLAN.md` section 7.2); ε and ε_g are stored in `search.json` (section 12).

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

The knowledge base changes in git, by hand (A6): no run writes to it. An answer a user gives stays in the run folder with provenance `user` (section 11), and each invocation records the knowledge-base commit it read in `run_manifest.json` (section 12).

## 10. Settings workbook (`optim_settings.xlsx` → C0 → `settings_resolved.json`)

One `.xlsx`, read once per run by the deterministic loader C0 (decision 13; `AGENT_STRUCTURE_PLAN.md` sections 6 and 9.3). The template ships with the package at `sketch2sim/optim/settings/optim_settings.xlsx` and is copied per project. Sheet names stay under 31 characters. Scalar parameters sit in one Excel Table per sheet in long form, one row per parameter, with the columns `key | value | unit | category | required | min | max | source | source_year | note`; tabular data (utilities, prices, emission factors, reference carbon prices, U values, correlation coefficients) sit in wide Tables with one row per item. In the long-form tables the `value` cell of every numeric key holds a plain number in the unit of its `unit` column, and in the wide Tables every numeric column does; the schema declares the few text keys and text columns (for example `run_name`, `product_name`, `region`, `answers_file`, `notes`, `price_method`, `material`, `basis`, `label`, `source`), and a string anywhere else is refused.

| sheet | content (shipped defaults in brackets) | form |
|---|---|---|
| `readme` | generated from the loader's pydantic schema: every key with its meaning, unit and allowed range; the three rules below | text |
| `run` | `run_name` (required text: the name of the run folder `runs/<run_name>/`, section 12; A11d), `production_target` (its `unit` cell `t/y` or `kg/h`), `product_name` (text), `purity_min` (required; a blank cell goes to C1.1, which supplies the standard grade with a source or stops the run), `operating_hours` [8000], `notes` (optional text), `weight_capex`, `weight_opex`, `weight_co2e` [1, 1, 1], `region` (text: selects the price and grid emission-factor rows), `answers_file` (optional text: the filled `answers.json` of a stopped run, blank on a first run; section 11) | long |
| `economics` | `cost_year` [2024], `cepci_target` [800.2, the May 2024 value; the 2024 annual average is entered when read; each correlation row carries its own basis index], `contingency_fee_factor` [1.18], `grassroots_factor` [0.50], `interest_rate` [0.10, real], `n_life` [10], `n_dep` [10], `salvage_MUSD` [0], `n_payback` [3], `tax_rate` (optional, unused this round); Table `tbl_annualization_sensitivity` (`label`, `interest_rate`, `n_life`, `source`, `source_year`) [project set values 15 % / 10 y and 3 % / 20 y; the payback figure comes from `n_payback`]; Table `tbl_reference_carbon_prices` (`label`, `value`, `unit` [`EUR/t CO2e`, `GBP/t CO2e` or `USD/t CO2e`], `fx_to_USD`, `fx_date`, `year`, `basis` [allowance price, or appraisal value used with a 3 % social discount rate], `source`) [EU ETS 2025 average about 74 EUR/t; UK ETS 2026 official price 49.41 GBP/t; UK appraisal central value 2025 about 312 GBP/t] | long + tables |
| `utilities` | one row per utility (`LP Steam`, `MP Steam`, `HP Steam`, `Cooling Water`, `Fired Heat`, `Electricity`, `Refrigeration`): `hysys_utility_tag` (the HYSYS utility name E2 joins on, for example `Fired Heat (1000)`), supply and return temperature or pressure [Turton Table 8.3, restated, checked at M1], `price_method` (fixed per utility, not a choice, so not in brackets: `ulrich_vasudevan` for LP, MP and HP steam, cooling water and refrigeration; `market` for electricity; blank for `Fired Heat`, whose duty is priced as duty / furnace efficiency at the `prices` fuel price; the pydantic model fixes the value per row and C0 refuses any other), the constants of the row's Ulrich–Vasudevan formulas, taken from the process-module row of the article's Table 1 (decided 2026-11-12: the total module cost leaves the utility plants out, and the process-module price recovers their capital), a = a0 + a1·X^ax·T^at and b = b0 + b1·Y^by·T^bt (`a0`, `a1`, `ax`, `at`, `b0`, `b1`, `by`, `bt`, with `x_quantity` naming the plant capacity X of that utility and `x_min` / `x_max` its validity range; Y is the steam pressure and T the refrigeration temperature in K; E2 evaluates a and b for every evaluation from the scaled HYSYS loads) or a dated `price` with its `unit`, `source_year` and `source` (market rows), boiler or furnace efficiency with its `heating_value` basis (NCV or HHV), source, source_year | wide |
| `prices` | one row per material: `material`, `role` (`raw_material`, `by_product`, `fuel`), `value`, `unit` (`USD/t` or `USD/GJ`; the fuel row is priced in `USD/GJ`, and a region has at most one fuel row), `heating_value` (`HHV` or `NCV`, required on a `USD/GJ` row), `basis` (annual average, spot or contract), `source_year`, `region`, `source`; the shipped values are cost-year annual averages where one is published; a material is required when it is a feed, a sold by-product or the fuel of the design basis (C1 lists them), and a required material with a blank `value` or no row is a question for C1.1 | wide |
| `emissions` | one row per factor: `stream` (a fuel's combustion factor, named `<fuel>_combustion` after the fuel's `prices` material, as `natural_gas_combustion`; `grid_electricity`; `process_vent`), `region` (`global` for fuel factors; one row per region for grid electricity), `value`, `unit` (`kg CO2e/GJ` or `kg CO2e/kWh`), `basis` (NCV or HHV; scope; location-based), `ncv_over_gcv` (per fuel: E2 uses it to put fuel energy, price and factor on one heating-value basis), `year`, `revision`, `gwp_basis` [AR5 GWP100], `source` | wide |
| `sizing` | Table `tbl_u_by_service` (`service`, `U_W_m2K`, `source`, `source_year`); `tray_spacing_m` [0.6], `column_top_allowance_m` [1.27], `column_bottom_allowance_m` [3], `flooding_fraction` [0.80], `vessel_L_over_D` [3], `holdup_min_reflux` [5], `holdup_min_feed` [10], `design_pressure_margin_fraction` [0.10] and `design_pressure_margin_kPa` [170] (Turton chapter 7, restated: the larger applies), `dT_min_C` [10, heuristic], `refrigeration_cop_fraction` [0.6, flagged unsourced], `primary_energy_factor_electricity` [1.9, reporting only] | table + long |
| `correlations` | one row per Turton Appendix A entry: `equipment_class`, `size_basis`, `size_unit`, `s_min`, `s_max`, `K1`, `K2`, `K3`, `C1`, `C2`, `C3`, `B1`, `B2`, `F_M`, `cost_year` [2001], `cepci` [397, Turton's May–September 2001 survey average; E2 indexes each row by its own `cepci` to `economics.cepci_target`], `source` (table and edition), `note`; seeded from OpenPyTEA's MIT-licensed transcription, completed and re-checked by hand | wide |
| `optimizer` | `solve_budget` [400], `morris_r` [10], `sobol_factor` [2: the initial design has `sobol_factor` × (d + 1) points for the d variables kept after screening], `backbone_evals_per_run` [30], `augmentation_delta` [0.001], `cap_fraction_capex` [0.5], `cobyqa_radius_init` [0.1, in scaled variables], `cobyqa_radius_final` [0.001, in scaled variables; M2 sets it from the measured HYSYS repeatability], `hv_plateau_pct` [1.0], `hv_window` [30], `eval_timeout_s` [60, in seconds: the per-point timeout of `HysysSession` (B7); a placeholder, which M1 replaces by a multiple of the slowest failed solve measured (probe 9: 8.7 s for an infeasible column specification)], `seed` [0] | long |

Three rules for the template, the first two enforced by the loader: **no formulas in value cells** (openpyxl does not evaluate formulas and strips cached values on save, so every derived quantity such as CRF, the CEPCI ratio or a steam price is computed in Python); **plain numbers in the stated unit** (a number shown through a percent format, or through a format that divides it by 1000 or more such as `#,##0.0,,`, is refused; 10 % is written as 0.10); **no sheet protection** (a property of the shipped template, not a loader check: Excel's protection blocks table expansion, so the loader's validation and the frozen snapshot are the guard). C0 refuses formula cells and Excel error values, numbers shown through a percent or a thousands-scaling format, non-numeric cells under numeric keys and columns (dates among them, in any locale's date format: openpyxl reads Excel's East Asian built-in date formats as plain numbers, so C0 reads the format id), numbers stored as text, numbers in text cells, merged or hidden rows and hidden columns inside a Table, hidden data sheets, duplicate keys (after whitespace and case normalization), unknown or missing sheets, Tables, columns and key rows, a duplicate column, a Table on another sheet, without a header row or with a totals row, a row without its key and any value outside a Table, and, row by row, a changed `required` flag, a `min` above its `max` or on a text key, a row with a value but no `source` or `source_year` (the `run` sheet's user inputs excepted), a `run_name` that cannot name a folder (letters, digits, `.`, `_` and `-`, at most 64 characters, no Windows device name) and a material id that is not lower-case letters, digits and `_` (the list as M1 built it on 2026-11-12; a cell holding only spaces counts as blank); validates with a pydantic model (`extra='forbid'`, ranges from the `min` / `max` columns, a unit allow-list per key, relations: `n_dep ≤ n_life`, `0 ≤ interest_rate < 1`, `operating_hours ≤ 8760`, one `region` across prices and grid emission factors, the price method fixed per utility row, a declared heating-value basis on every per-GJ fuel quantity with the fuel's `ncv_over_gcv` present, the fuel priced in `USD/GJ` (fired duty is priced as duty / furnace efficiency, and the Ulrich–Vasudevan b term, at the fuel price per GJ) and its factor the `emissions` row `<fuel>_combustion` (added at M1, 2026-11-12); a price dated outside `cost_year` is recorded in `basis_flags`, not refused); passes blank `required` rows to C1.1 (C1 adds the required prices with no value or no row; a blank `run_name` cannot take that path, because no source can fill a folder name and the question file is written into the folder the name selects: A11d makes the row required, and C0 refuses a blank `run_name`, decided by Haochen on 2026-11-12); resolves the run folder `runs/<run_name>/` from the `run_name` row, refuses a changed image or a changed Descriptor text under the same name (A11d), prints the settings keys that changed and says whether they start a new search (A11c; section 12); copies the workbook into the run folder; and writes `settings_resolved.json`, which C1.1 completes (every value it fills carries its `source` and `source_year`); C0's pydantic model then re-validates the completed values (C1.1's fills against the `min` / `max` ranges where the row has them, the unit allow-list and the relations; every price C1.1 supplies dated outside `cost_year` is added to `basis_flags`, not refused; a fill that fails counts as unsourced, so the run stops at C1.1's stop with `questions.json`, answered by filling the workbook row), and the file is hashed and frozen before D0 opens HYSYS:

```json
{"workbook": "optim_settings.xlsx", "workbook_sha256": "…", "loader_version": "0.1", "read_at": "2026-11-09T10:00:00Z",
 "run": {"run_name": "cs4_v12", "production_target": {"value": 100000, "unit": "t/y", "provenance": "workbook:run.production_target"},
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
 "utilities": {"Cooling Water": {"hysys_utility_tag": "Cooling Water", "supply_T_C": 30, "return_T_C": 40, "price_method": "ulrich_vasudevan", "a0": 1.0e-4, "a1": 3.0e-5, "ax": -1, "at": 0, "b0": 0.003, "b1": 0, "by": 0, "bt": 0, "x_quantity": "q, the plant's cooling-water capacity, m3/s", "x_min": 0.01, "x_max": 10, "provenance": "workbook:utilities.Cooling Water", "source": "Ulrich & Vasudevan 2006 Table 1, process-module row (a = 1.0e-4 + 3.0e-5 q^-1, b = 0.003; decided 2026-11-12); levels from Turton Table 8.3 (restated)", "source_year": 2006},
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
               "stopping": {"hv_plateau_pct": 1.0, "hv_window": 30}, "eval_timeout_s": 60, "seed": 0},
 "sha256": "<sha256 of the canonical JSON of every key except workbook, workbook_sha256, read_at and sha256>"}
```

`settings_resolved.json` is the semantic identity of a run's settings: its `sha256`, computed over the canonical JSON of every key except `workbook`, `workbook_sha256` and `read_at` (sorted keys, no NaN) once C1.1's fills have been re-validated and before D0 opens HYSYS (no agent writes the file afterwards), goes into `run_manifest.json` and, as a record, into every ledger row (A11c), so a workbook re-saved by Excel without a changed parameter does not change the hash, and the JSON, not the binary workbook, is what a reviewer reads in git. This hash is not the search identity: the search id, which names a search folder and so decides whether a re-run keeps its ledger, is a different hash (section 12; A11b). The search id takes the gated manifest, `variables.json` as answered, a version constant of the evaluation code and this file without the keys that cannot change a row: `run.run_name`, `run.notes`, `run.answers_file`, the weights, the rows only F2 reads and the three stop limits. In the file every scalar is stored as `{value, unit, provenance, source, source_year}`; the example abbreviates most of them to bare numbers. The workbook is never written by the code: C1.1's fills live in this file only, and the user's own values keep provenance `workbook:`.

Which values get a row: a run limit that differs per case gets a row, and an algorithm constant stays in code. The three consecutive restarts with no completed solve that end a run with an error (B7) and the trust-region success and failure tolerances (B4) are such constants. A row `g3_max_edits` waits for M5, where the outer-loop questions are answered (A17; plan section 9.4). The example's `optimizer.eval_timeout_s` of 60 is the `optimizer` sheet's placeholder, which M1 replaces (B7).

## 11. `questions.json` and `answers.json` (one schema; written by code at a stop, filled by the user)

A run that stops writes `questions.json` in the run folder (plan section 6). The user fills the `answer` cells, saves the file as `answers.json` and names it in the `run` sheet's `answers_file` row; the two files share this schema (A10). The example shows the file of a second stop: one question is open, one was answered after an earlier stop and is repeated with its answer, and one is answered in the workbook.

```json
{"run_name": "cs4_v12", "run_id": "r-2026-11-11-b", "stop": "a", "stage": "C1.1",
 "questions": [
  {"id": "C1.1:design_basis:reactions.HDA.kinetics", "stage": "C1.1", "state": "open",
   "why": "the kinetic reactor needs a rate law with a source; without one the user fixes a conversion (decided)",
   "searched": ["kb:reactor/hda", "three literature queries: a rate law without the units of k0"],
   "candidates": [{"value": {"k0": "…", "Ea": "…"}, "source": "lit:<citation>", "note": "units of k0 not stated in the source"}],
   "targets": [
    {"artifact": "design_basis", "key": "reactions.HDA.kinetics.k0", "type": "number", "unit": "as written in kinetics.units", "current": null, "answer": null},
    {"artifact": "design_basis", "key": "reactions.HDA.kinetics.Ea", "type": "number", "unit": "kJ/kmol", "current": null, "answer": null},
    {"artifact": "design_basis", "key": "reactions.HDA.kinetics.units", "type": "string", "unit": null, "current": null, "answer": null},
    {"artifact": "design_basis", "key": "reactions.HDA.type", "type": "enum: kinetic | conversion", "unit": null, "current": "kinetic", "answer": null},
    {"artifact": "design_basis", "key": "reactions.HDA.conversion.value", "type": "number", "unit": "%", "current": 75, "answer": null}]},
  {"id": "C1.1:design_basis:feeds.S3.composition", "stage": "C1.1", "state": "applied",
   "why": "the hydrogen make-up composition is neither drawn nor found with a source",
   "searched": ["…"], "candidates": [],
   "targets": [
    {"artifact": "design_basis", "key": "feeds.S3.composition.Hydrogen", "type": "number", "unit": "mol fraction", "current": 0.95, "answer": 0.95},
    {"artifact": "design_basis", "key": "feeds.S3.composition.Methane", "type": "number", "unit": "mol fraction", "current": 0.05, "answer": 0.05}]},
  {"id": "C1.1:workbook:prices.toluene", "stage": "C1.1", "state": "open",
   "why": "toluene is a feed of the design basis, its price row is blank and no dated price with a source was found",
   "searched": ["…"], "candidates": [], "workbook_row": "prices.toluene", "targets": []}]}
```

Fields. `stop` ∈ {`a`, `b`, `c`, `d`} is the stop of plan section 6 and `stage` the agent that stopped. A question's `id` is `<stage>:<artifact>:<key>`: the stage that asks, the artifact and the key the question is about (for several targets the common parent key of the missing datum; the targets of an alternative may lie outside it, as `reactions.HDA.type` and `reactions.HDA.conversion.value` do in the first question), so the same gap has the same id in every invocation of the run folder. `why`, `searched` and `candidates` say why the datum is required, what was searched and which values were found with their sources. A question that is asked again because its answer was refused carries the validator's message in `message`. A target names one value the user may set: `artifact` ∈ {`design_basis`, `spec_manifest`, `variables`}, `key` (a path into the artifact's JSON; a list item is named by the field that identifies it: `id` in `variables.json`; `name`, `stream_id`, `unit_id` or `variable_id` in the design basis and the manifest; an item of `operating_windows` by its `unit_id` and `variable`), `type` (`number`, `string`, `boolean` or an enumeration written out), `unit`, `current` (the value in the artifact when the run stopped) and `answer` (blank until the user fills it). A question may offer alternative targets, as the first one does (a rate law, or the reaction type `conversion` with a fixed conversion): the user fills the targets of one alternative, a target left blank keeps its value, and the stage's stop test decides whether the gap is closed. A set value of the workbook is never a target: the question names its row in `workbook_row`, and the user fills the row in the workbook (section 10).

Rules (A10; the letters are the change list's). (a) The two files share this one schema: each question carries an id and its typed targets, and the user fills a value beside a target. (b) Code, not an LLM, applies the answers: after every pass of the stage that writes an artifact (C1 and C1.1 for the design basis, C2 and D1.2 for the manifest, C3 for `variables.json`) each filled `answer` is written to its key with provenance `user`, so a user's value wins over a later edit by D1.2; no LLM is handed `answers.json`; a stage's stop test runs after its answers are applied. (c) Nothing else is carried over from a stopped run: D1.2's edits are listed in its report, and the re-run starts from the manifest as C2 wrote it, plus the answers. (d) No answer is dropped silently. An answer whose key no longer exists is listed in the report as unused; if it answers the latest question, the run stops at that stage and asks again. An answer of the wrong type, or one the artifact's validator rejects, stops the run on the same question, with the validator's message. (e) Answers accumulate in one file: a later `questions.json` repeats the questions already answered, with `state` `applied` and their answers filled in, so the file named in `answers_file` always holds every answer of the run folder. `state` ∈ {`open`, `applied`}.

## 12. Run folder, stored stages and search identity

Layout (A11, A16d). The folder names below `runs/<run_name>/`, which copy of a file the folder keeps (the workbook copy, `settings_resolved.json`, the files F1 and F2 derive) and the entries of `run_manifest.json` and `search.json` that the change list does not name are a rendering of the approved rules and are fixed in code where each is first built; the rules are what is decided.

```text
runs/<run_name>/                 one folder per run_name (a required row of the run sheet)
  run_manifest.json              the image and Descriptor-text hashes at first use; one entry per invocation (run_id)
  optim_settings.xlsx            copy of the workbook, as read by the invocation
  settings_resolved.json         as frozen by the invocation
  fork/                          the fork's IR (fork/logs, its --log-dir) and .hsc (fork/outputs, its --output-dir), built once or copied in once (decided 2026-11-12)
  llm/<agent>/<input hash>.json  the accepted output of an LLM call
  design_basis.json              as C1.1 left it, answers applied
  spec_manifest.json             as C2 wrote it, answers applied
  questions.json, report.md      written by an invocation that stops
  base/<base key>/               base.hsc, the gated manifest, gate_record.json, D1.2's spec_edits.jsonl
  search/<search id>/            variables.json as answered, optimizer_config.json, evaluations.jsonl,
                                 spec_edits.jsonl (G3's rows), search.json, verified/<eval_id>.hsc,
                                 pareto/, pareto_front.json, hv_history.csv, report.md, plots/,
                                 recommended.hsc, basis_sheet.md
```

`run_manifest.json` holds, for the folder, `run_name` and the sha256 of the image and of the Descriptor text at first use; and, per invocation, `run_id`, the models, the seeds, the settings `sha256`, the knowledge-base commit (A6), the HYSYS build, the fork commit, the base key and the search id it used, the budget, the reference point with the rule that set it (A15), how the invocation ended (finished, stop (a) to (d), or error exit) and the timings. C0 refuses a changed image or a changed Descriptor text under the same `run_name` (A11d). `search.json` holds what belongs to the search: the search id with the hashes it was made from, the seed, E4's two fields or the default that replaced them (A5), the frozen reference point and the rule that set it, ε and ε_g with the pairs they were measured on, and the rule that ended the search (A12c, B4). The settings `sha256` in every ledger row says which settings state a row was made with; whether the folder keeps the file of an older state is part of the rendering. The files F1 and F2 derive (`pareto/`, `pareto_front.json`, `hv_history.csv`, the report, the plots, `recommended.hsc`, `basis_sheet.md`) are produced again by every invocation that reaches F1, from what the folder stores (A12c); the ledger and `spec_edits.jsonl` are only appended. Where the files of a base case made by a G3 manifest edit are kept is settled with the M5 questions (plan section 9.4).

Stored stages (A11a). One rule: a stage's output is stored under the hash of the inputs the stage declares, and is reused while that hash is unchanged; the cheap deterministic stages simply run again.

| stage | hash of | stored | note |
|---|---|---|---|
| an LLM call | the inputs the agent declares in its row of plan section 5 (for C1: the image, the Descriptor text, the IR and the entries of `settings_resolved.json` that its row lists, not the whole file; the objective weights are not among them, because only F1 and F2 use them; which entries an agent declares, entry by entry, is fixed at M3: plan section 9.4) | the output its validator accepted | the M3 cache; a rejected output is never stored; how a re-run replays G3's stored edits is an M5 question |
| the base-case build, D0 to D1.2, as one unit | the fork's `.hsc`, the name map, the manifest as answered and a version constant of the build code (the base key) | `base.hsc`, D1.2's edits, the gated manifest and the gate record | the stored build records its `base_case_id` |
| a search | the search identity | the search folder | a changed identity opens a new search folder beside the old one; nothing is overwritten |

Search identity (A11b). The search id is the sha256 of the gated manifest's `manifest_sha256`, of `variables.json` as answered, of the canonical JSON of `settings_resolved.json` without the keys listed below, and of a version constant of the evaluation code. The keys left out are `run.run_name`, `run.notes`, `run.answers_file`, `run.weights`, the rows only F2 reads (`economics.n_payback` with its derived `payback_charge`, `economics.sensitivity`, `economics.reference_carbon_prices`), the three stop limits (`optimizer.solve_budget`, `optimizer.stopping.hv_plateau_pct`, `optimizer.stopping.hv_window`) and the four keys the settings hash already leaves out (`workbook`, `workbook_sha256`, `read_at`, `sha256`). A key is on this list only if it cannot change a row: no code in E1, E2 or E3 reads it, or it only decides where the search ends. The list is fixed in code at M2 by this test. The two version constants are bumped by hand when a code change can change a row or a base case. The identity is computed after C3 and its answers, before the base row. C0 prints the settings keys that changed and says whether they start a new search (A11c); the settings `sha256` of section 10 stays in every row as a record.

What a change costs. An answered manifest is a new base case and a new input to C3: C3 is asked again and its bounds may change. An answered bound or limit is a new search, and so is a changed utility price, a changed cost factor or a changed `eval_timeout_s`. Each new search starts at phase 0 with a full budget, and the old folder stays. Only an unchanged re-run, a changed weight or a changed stop limit keeps the ledger: E1's lookup then serves every request that is already a row (section 7, A12a), E3 is entered again only when the search is unfinished or a stop limit has changed, and otherwise F1 and F2 run on the stored ledger, so a changed weight costs no solve (A12c).
