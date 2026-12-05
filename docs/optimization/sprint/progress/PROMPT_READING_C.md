State: Reading 3 · commit 61ca97de · READING 3 COMPLETE: 40 items, 23 hints · 2026-12-05 21:28:26 +00:00

# Prompt reading, machine C

The reader is a fresh session on machine C. It read no bench file, no progress note, no plan page and no memory. It judges against the published toluene HDA design (cs4: Turton et al., 4th ed.), recalled from memory, not from any file.

cs4 values the readings are judged against, from recall (rounding may be off): reactor feed 600 °C, outlet about 654 °C, about 25 bar (adiabatic packed bed); toluene conversion per pass 75 %; H2 to toluene about 5 to 1 at the reactor inlet; fresh H2 is 95 % H2 with 5 % CH4; reactor effluent cooled to 38 °C; high-pressure flash at about 24 bar and low-pressure flash at about 2.8 bar, both at 38 °C; recycle gas compressor about 23.9 to 25.5 bar (ratio about 1.07); a small part of the compressed recycle gas (about 43 kmol/h at 41 °C, Turton's stream 7) fed cold at the reactor (where exactly it enters: not certain); gas purge to fuel gas; fired heater ahead of the reactor, steam feed preheater (hps); column feed heated to 90 °C (mps); benzene column T-101: 42 sieve trays, 24 in spacing, 1.5 m diameter, 29 m tall, about 2.5 bar top and 2.8 bar bottom, about 112 °C top and 147 °C bottom, benzene distillate, toluene bottoms recycled to the feed drum; reboiler on mps, condenser and coolers on cooling water.

## Reading 1

Commit of sprint/int-gen-1 read: c75d50c (the brief gave paths at the build 5da8789; every item exists at c75d50c at the same path).

How the files were read: the Markdown and CSV files were read whole, by full path. In the Python files only the text that reaches the model was read (prompt text, user-message template, answer-schema descriptions), the names those texts put in from the same file, and the lines that assemble them. To find those lines without reading the rest, each Python file was first outlined by a stand-alone script in the session's scratch folder (Python's ast parser, run with py -3 -I on the one file by full path; it imports nothing from the project and prints only names and line ranges, no text or comments); then the prompt lines were read by line range.

A rule that computes its value from the drawing's own data (for example "about twice the minimum number of stages") is not counted as a hint even when it would reproduce cs4's number on cs4: it gives each drawing its own value. A fixed number, range, choice or shape that lands on cs4's is counted.

### Item 1. sketch2sim\optim\agents\instructions\basis.md

Last commit that changed it: 20ad3a6

Hint 1.1
- Quote: "A conversion reactor becomes adiabatic plug-flow reactor beds that the user's kinetics drive."
- Why: cs4's reactor R-101 is an adiabatic packed bed (feed about 600 °C, outlet about 654 °C, no coolant). The sentence makes every conversion reactor adiabatic, which is cs4's choice. A drawing whose reactor has a heating or cooling medium (a multitubular reactor with a coolant, a jacketed or isothermal reactor, a cooled CSTR) needs another thermal model, and the wording leaves the model no room to say so.
- General wording: "A conversion reactor becomes plug-flow reactor beds that the user's kinetics drive. Make them adiabatic only when the drawing shows no heating or cooling medium on the reactor; otherwise give the medium or duty that the drawing shows."

Hint 1.2
- Quote: "Choose two beds with a cold-shot mixer between them only when the reactor has exactly two inlets, one of which is a cold shot (a cooler stream fed between the beds to limit the temperature), and one product."
- Why: the only multi-bed form the text allows is exactly cs4's reactor as I recall it: a hot feed from the fired heater plus one small cold stream of recycle gas (Turton's stream 7, about 43 kmol/h at 41 °C, split off the compressor outlet), and one effluent. A reactor with two or more cold shots (multi-bed ammonia or methanol converters) or with interstage coolers has no form, so the wording fits cs4's layout better than the general case. My recall of where stream 7 enters (into the reactor, or into its feed just ahead of it) is not certain: check against the cs4 drawing.
- General wording: "When a reactor has cold-shot inlets, use one bed more than the number of cold shots, with a mixer ahead of each bed after the first; name the feed to the first bed, each cold shot in order, and the product."

Hint 1.3 (layout, weak)
- Quote: "4. **The column**: its number of stages, the basis of that number, and its feed stage, where the sheet does not give them."
- Why: written for a flowsheet with one column, as cs4 has one (the benzene column T-101); the column paragraph then sizes it from "the product purity", again one product for one column. A drawing with a second column (a by-product or recycle column) is not covered by the wording.
- General wording: "4. **Each column**: for every column whose stages the sheet does not give, its number of stages, the basis of that number, and its feed stage."

Looked at, not counted: the property-package sentence (cubic equation of state for hydrocarbons and light gases, activity model for polar liquids at low pressure) fits cs4's H2, CH4, benzene and toluene, but it states both standard branches. "A fired heater is modelled by its process side only, as a heater": cs4 has a fired heater (H-101), but fired heaters are common and the rule is a modelling rule. The tear preference ("the recycle stream that closes the loop just before the mixer where it joins the fresh feed") is the usual general tear rule. "Take about twice that minimum" is a general rule computed from each drawing's own purity and volatility; on cs4 it gives about 20 theoretical stages, near T-101's 42 trays at an efficiency of about 50 %, but it does not carry that number to other drawings.

Verdict: 3 hints

### Item 2. sketch2sim\optim\spec_loop\instructions\builder.md

Last commit that changed it: a10539a

Looked at, not counted: the offered steps "`reaction`, `column`, `recycle`" match cs4's three hard parts, but they are named as what code offers, with no value. The column example pair "`reflux_ratio+distillate_rate`" is the usual easy start pair for any column. "Do not chase a solved number of a published design" warns against cs4-like recall and carries no value.

Verdict: no hint found

### Item 3. sketch2sim\optim\agents\instructions\reviewer.md

Last commit that changed it: 7898bd9

Hint 3.1 (layout, weak)
- Quote: "- the choices that the basis stage made: the property package, the substitutions, the number of reactor beds, the tears, the column's stages and feed stage, with their reasons and origins;"
- Why: "the column's stages and feed stage" is written for one column, as cs4 has one (T-101). Same layout assumption as hint 1.3, judged here on its own.
- General wording: "... the tears, the stages and feed stage of each column, with their reasons and origins;"

Looked at, not counted: the checker lines "B1 to B5" and "M1 to M6" are named without values. "a Recycle near its limit" and the other concern rules are general.

Verdict: 1 hint

### Item 4. SYSTEM_PROMPT in sketch2sim\optim\agents\a1_variables.py

Last commit that changed it: fd2a1dd

Read: SYSTEM_PROMPT (lines 807–821, an f-string) and the one name it puts in from the same file, ABSOLUTE_ZERO_C (line 147, -273.15).

Looked at, not counted: the example "a cooling-water temperature beside a cooler outlet temperature" fits cs4's water-cooled coolers but fits nearly every flowsheet. "A reactor bed's variable is its volume in m3, written as the tube length ..." applies only when a bed exists and carries no value.

Verdict: no hint found

### Item 5. SYSTEM_PROMPT in sketch2sim\optim\agents\a2_strategy.py

Last commit that changed it: 2a1dfc6

Read: SYSTEM_PROMPT (lines 68–83, an f-string) and the one name it puts in from the same file, REASON_MAX (line 54, 300). It also puts in KEEP_DEFAULT, E4_OFFER and LOG_RATIO, imported from another file (see "Not read"); the counts of active variables they set could be tuned to cs4's number of key variables, which this reading cannot judge.

Looked at, not counted: the Morris-screening rules and the log-scale rule are general method, with no process value.

Verdict: no hint found

### Item 6. SYSTEM_PROMPT in sketch2sim\optim\agents\a3_tradeoff.py

Last commit that changed it: b1aba99

Read: SYSTEM_PROMPT (lines 112–121, a plain string; it puts in no name).

Looked at, not counted: "All metrics are minimized except purity, which is maximized." fixes the metric directions for a set whose only maximized metric is one product purity. That matches cs4's single benzene product, but it is the general chain's one-product sheet and carries no value. "TAC-minimal" and "knee" points are general.

Verdict: no hint found

### Item 7. SYSTEM_PROMPT in sketch2sim\optim\agents\a4_correction.py

Last commit that changed it: ddae775

Read: SYSTEM_PROMPT (lines 387–420, an f-string) and the one name it puts in from the same file, MAX_REASON (line 341, 300).

Looked at, not counted: the actions (continue, reset, restart, stop, shrink_bound, relax_limit) and their rules are general run control, with no process value.

Verdict: no hint found

### Item 8. sketch2sim\optim\spec_loop\defaults.csv

Last commit that changed it: 792ea9a

Hint 8.1 (general citation that lands on cs4's value)
- Row: `HX-DP,DEFAULT,pressure_drop,20,kPa,value,"Turton et al., Analysis, Synthesis, and Design of Chemical Processes, 4th ed. (2012), Table 11.11 (Heuristics for Heat Exchangers), rule 5, PDF page 386",the lower end of 0.2 to 0.62 bar for services other than boiling; rule 5 gives 0.1 bar for boiling`
- Why: the rule is a general handbook rule, but it gives a range, and the row picks one end of it for every exchanger. That end, 0.2 bar, is the drop of cs4's own exchangers as I recall its stream table (fired heater H-101 25.2 to 25.0 bar, column feed heater E-103 2.8 to 2.6 bar; E-101 about 0.3 bar and E-102 about 0.1 bar), which were set by the same book's heuristic. One fixed value for every exchanger, taken at the end of the range where cs4 sits, carries cs4's drop to other drawings. The row's note also says the boiling value is 0.1 bar but the row does not apply it.
- General wording: a value by service, from the same rule: "10 kPa where a side boils or condenses; otherwise the middle of 20 to 62 kPa, about 40 kPa", or let the slot's range span 10 to 62 kPa and say that the value is a heuristic estimate.

Looked at, not counted: PUMP-EFF and COMP-EFF write no value and keep HYSYS's own 75 percent; cs4's compressor C-101 is listed at about 75 percent in my recall, but a simulator default kept for every drawing is not carried from cs4. VESSEL-DP, CONDENSER-DP and REBOILER-DP (0 kPa) are modelling choices with no cs4 value. COLUMN-STAGES-MIN and COLUMN-STAGES-MAX (10 and 100, Seider) are a wide general range that does not land on T-101 (42 trays, about 20 to 25 theoretical stages). RELEASE-S, RELEASE-PER-STAGE-S and the four column caps are run limits ("a flowsheet of a few dozen units" is general).

Verdict: 1 hint

### Item 9. sketch2sim\optim\step_defaults.csv

Last commit that changed it: 6fb0890

Looked at, not counted: PFR-DIAMETER (1.0 m) and PFR-PRESSURE-DROP (0 kPa) are stated modelling conventions and do not land on cs4's reactor (R-101 about 2.3 m across, about 1 bar drop, as I recall). BED-TRIALS, BED-TRIALS-MAX, BED-SIZE-TOL-K and BED-PASSES-MAX describe sizing each bed until its exit lies within 1 K of a temperature limit, repeated on the closed loop "because sizing a later bed moves an earlier bed's outlet". That method fits cs4's adiabatic, temperature-limited bed(s) inside a gas recycle, but the rows carry no cs4 value; whether the method suits other reactors is a question about the code, not judged here. RECYCLE-CAP-MAX's example "as when a column solves in every pass" fits cs4's toluene loop through T-101 but is common to any loop with a column. PFR-SEGMENTS, PFR-SEGMENTS-MAX, STEP-RELEASE-S, RECYCLE-SENSITIVITY, RECYCLE-CAP-MIN and RECYCLE-SEED-FRACTION are run limits or simulator defaults.

Verdict: no hint found

### Item 10. sketch2sim\optim\agents\handbook_heuristics.csv

Last commit that changed it: fd2a1dd

Hint 10.1 (general citation that lands on cs4's value; low weight)
- Row: `TW-05,column,top_pressure,pressure_drop_per_tray,kPa,,,0.7,Turton et al. (2012) Analysis Synthesis and Design of Chemical Processes 4th ed. (adapted from Walas 1988),Table 11.14 rule 3 (0.007 bar); PDF p. 388,DEFAULT`
- Why: the row reproduces the handbook's own single number, and that number is exactly cs4's column: T-101 runs from about 2.5 bar at the top to about 2.8 bar at the bottom over 42 trays, 0.3 bar / 42 = 0.0071 bar a tray. As a fixed typical value it fits cs4's moderate-pressure sieve-tray column better than a vacuum column (lower drop a tray) or a packed column, where another drawing would need another value. The weight is low because cs4 was itself designed with this handbook rule.
- General wording: give the drop a tray as a range by service, for example "0.3 to 1.0 kPa a tray (lower under vacuum or with packing; the handbook's typical 0.7 kPa)", with low 0.3 and high 1.0 instead of the single typical value.

Looked at, not counted:
- HX-07 (cooling water in at 30 °C) and UT-02 / UT-04 (steam at 10 barg 186 °C, at 41.3 barg 252 °C) land on cs4's utilities (cooling water from 30 °C; mps about 184 °C on E-103 and the reboiler; hps about 254 °C on E-101). They are not counted: 30 °C lies inside the file's own general supply range (UT-05, 27 to 32 °C), and the steam rows are the handbook's list of four standard levels, not a choice among them.
- UT-10 (fused-salt heating below 600 °C) has cs4's reactor feed temperature (600 °C) as its number, but it is the limit of a heating medium, a different quantity. The same handbook rule also names direct firing for high temperatures, which has no row; a heater outlet above 400 °C thus meets only the 600 °C salt limit, which is cs4's heater outlet. Noted, not counted.
- TW-02 (reflux 1.2 to 1.5 times the minimum), TW-03 (twice the minimum stages) and TW-04 (10 % more trays) are relative rules: on cs4 they give about 24 theoretical stages, near T-101's 42 trays at an efficiency of about 55 %, but each drawing gets its own value.
- TW-01 (condensing at 38 to 50 °C with cooling water) does not land on cs4, whose benzene condenses at about 112 °C at 2.5 bar. TW-06 (tray efficiency 0.6 to 0.9) is a general range; cs4's 42 trays suggest about 0.5 to 0.6.
- VL-01, CP-01, CP-02, HX-01 to HX-05, HX-08, HX-09, UT-01, UT-03, UT-05 to UT-09 are general handbook values or ranges that do not land on a cs4 design value (cs4's compressor ratio is about 1.07, far from CP-02's 4; its coolers approach cooling water by about 8 K, not HX-04's 10 K).

Verdict: 1 hint

### Item 11. sketch2sim\optim\spec_loop\instructions\web_search.md

Last commit that changed it: c25ca2a

Looked at, not counted: the text holds no process value, range or example. "Do not search for this flowsheet's own published design, its source or its drawing" and "Put no value of your input into a query" guard against carrying a case's numbers; letting component names stand in a query is general.

Verdict: no hint found

### Item 12. READER_SYSTEM and FILLER_SYSTEM in sketch2sim\optim\spec_loop\values_agent.py

Last commit that changed it: a10539a

Read: READER_SYSTEM (lines 151–156) and FILLER_SYSTEM (lines 444–450), both plain strings that put in no name.

Looked at, not counted: both texts are general (list what is printed; fill each slot from answer, drawing, default row or own estimate) and hold no process value or example.

Verdict: no hint found

### Item 13. VALUES_SYSTEM in sketch2sim\optim\spec_loop\web_values.py

Last commit that changed it: c25ca2a

Read: VALUES_SYSTEM (lines 94–106), a plain string that puts in no name.

Looked at, not counted: the text is a general rule for quoting values from saved pages, with no process value or example.

Verdict: no hint found

### Item 14. User-message templates and answer-schema descriptions

Each file is judged on its own. For a1_slots.py, which makes no model call, the text it carries into A1's user message was read through its constants: lines 52–85 by range, and for lines 90–474 only the string and number constants (listed by a second stand-alone ast script that prints no code).

#### 14.1 sketch2sim\optim\agents\a1_variables.py

Last commit that changed it: fd2a1dd

Read: build_user_prompt (824–840); build_input (745–804), which assembles its data; objectives_of and constraints_of (733–742); DEFAULT_OBJECTIVES (170–174); HandbookRow.as_prompt (213–225); Slot.prompt_handle (553–561); build_schema (843–893, no descriptions); CLASSES (148).

Looked at, not counted: the default objectives (capex_MUSD, opex_MUSD_y, co2e_kg_t "per tonne of product") are general; handbook rows reach the model without book and page.

Verdict: no hint found

#### 14.2 sketch2sim\optim\agents\a2_strategy.py

Last commit that changed it: 2a1dfc6

Read: build_user_prompt (153–203); SCHEMA (57–66, no descriptions).

Looked at, not counted: screening statistics only. The message puts in KEEP_DEFAULT, LOG_RATIO and the rule text of default_e4 from another file (see "Not read").

Verdict: no hint found

#### 14.3 sketch2sim\optim\agents\a3_tradeoff.py

Last commit that changed it: b1aba99

Read: build_user_prompt (441–453); OBJECTIVES, METRICS, MAXIMIZED, DERIVED, SPEARMAN_NOTE (59–63); A3Tables.as_prompt (151–155); SCHEMA (65–110, no descriptions).

Looked at, not counted: "Objectives (minimized): ... Also reported: energy_GJ_t (minimized), purity (maximized)." is general (same remark as item 6).

Verdict: no hint found

#### 14.4 sketch2sim\optim\agents\a4_correction.py

Last commit that changed it: ddae775

Read: build_prompt (483–537); _TRIGGER_TEXT (422–433); _TRIED (435); _row_for_prompt (443–480); available_actions (305–334); MENU, RESET_MODES (62–78); SCHEMA (347–373; its one description: "why, in plain words; at most {MAX_REASON} characters").

Looked at, not counted: run control only, no process value.

Verdict: no hint found

#### 14.5 sketch2sim\optim\spec_loop\values_agent.py

Last commit that changed it: a10539a

Read: the reader's user message (700–701: "List every printed value with the classes: " and CLASSES, 69–86); READER_SCHEMA (107–149); filler_prompt (487–535); FILLER_SCHEMA (452–484); REPAIR_MENU (87–93); the two calls in fill (696–707, 723–747). No schema descriptions.

Looked at, not counted: JSON of the slots, answers, kept drawing values and default rows (id, value, unit, rule only). The slots' ranges come from another file (see "Not read").

Verdict: no hint found

#### 14.6 sketch2sim\optim\spec_loop\web_values.py

Last commit that changed it: c25ca2a

Read: plan_prompt (293–306); values_prompt (742–758); slot_view (154–178); _cut and _shown (710–739); plan_schema (226–249); values_schema (656–694); INSTRUCTIONS (90: web_search.md, item 11); the two calls (328–344, 846–860). No schema descriptions.

Looked at, not counted: JSON payloads of open slots, pages and the caller's context; no fixed process text.

Verdict: no hint found

#### 14.7 sketch2sim\optim\agents\basis_agent.py

Last commit that changed it: b2e48e4

Read: user_prompt (800–890); answer_schema and _object (893–940, no descriptions); system_prompt (791–792: basis.md, item 1); the constants 107–160 (STAGE_BASES, SHEET_BASIS, STREAM_ROLES, PLUG_FLOW_TYPE, DROPPED_KEYS, META_KEYS, CITATION_TEXT, STAGE_HINT_INPUTS and others); sheet_for_prompt (383–412); stage_hint (762–771).

Hint 14.7.1
- Quote (user message): "'streams' names the feed, cold shot and product stream ids for a member of several objects, and is null for any other member." With the schema's stream roles, STREAM_ROLES = ("feed", "cold_shot", "product").
- Why: the only member with several objects is described by the roles of cs4's reactor as I recall it: one feed, one cold shot, one product (the hot feed, the cold recycle-gas stream and the effluent of R-101; see hint 1.2 and its uncertainty). A reactor with two or more cold shots, or with interstage coolers, has no roles to name.
- General wording: "'streams' names the streams of a member of several objects by the roles that member lists (for a cold-shot reactor: its feed, each cold shot in order, and its product)", with the schema's roles taken from the member.

Hint 14.7.2
- Quote (user message, as lines 870–880 assemble it, SHEET_BASIS = "trays"): "The sheet gives {name} = {value} (the tray section's count); your stages_basis is then 'trays'."
- Why: every stage count or feed stage that a sheet gives is declared a count of trays. cs4's published column is given as 42 sieve trays, a tray count, so the rule fits cs4's sheet. A drawing whose problem statement gives theoretical stages (as many textbook and simulation exercises do) is told the wrong basis.
- General wording: "The sheet gives {name} = {value} on the basis the sheet states ({basis}); give your counts on that basis." The sheet would then carry its own basis.

Hint 14.7.3 (layout, weak)
- Quote (user message, as assembled): "- column {column} ({type}): stages, feed_stage, stages_basis, with a reason." and "- column {column}: not asked; the sheet gives its stages and feed stage."
- Why: one column, as cs4 has (T-101); the schema's column object also takes a single unit id. Same layout assumption as hints 1.3 and 3.1, judged here on its own.
- General wording: "- columns: for each column whose stages the sheet does not give, its stages, feed_stage and stages_basis, with a reason."

Looked at, not counted: the stage-rule line always reads "no hint is offered ..." (stage_hint is called with nothing known), which is general. "Number of stages of a column: from {low} to {high}." takes its range from the seam (10 to 100 by defaults.csv). sheet_for_prompt removes provenance, citations and the case label, which protects against leaks and carries nothing.

Verdict: 3 hints

#### 14.8 sketch2sim\optim\agents\reviewer.py

Last commit that changed it: 7898bd9

Read: user_prompt (430–458); ReviewInputs.shown (145–160); SCHEMA (404–423, no descriptions); the constants 56–92 (KINDS, MAX_REMARKS, MAX_TEXT, CHECK_KEYS, VERDICT_IDS and others); system_prompt (426–427: reviewer.md, item 3).

Looked at, not counted: labels around the checker's JSON; "none: this check had no write log (a bench check)" names the bench path but carries no value. The checker's result itself is data from another file (see "Not read").

Verdict: no hint found

#### 14.9 sketch2sim\optim\agents\a1_slots.py

Last commit that changed it: 2a1dfc6

Read: the constants 52–85 (OUTLET_T_KINDS, OUTLET_P_KINDS, SPEC_WORDS, NOTE_MEMBERS, NOTE_UNITS, BED_WRITTEN_AS, TRAY_SECTION_DEFAULT = "Main Tower"); for 90–474 the string and number constants only.

Looked at, not counted: the variables it makes (heater and cooler outlet temperature, pump and compressor outlet pressure, tee split, column top pressure, column recovery or reflux goal, bed volume, tray count) are cs4's levers (reactor feed temperature, flash temperature, reactor pressure, purge split, column pressure and reflux, reactor volume), but also the usual levers of most flowsheets, and no value comes with them. The only numbers in 90–474 are 0, 1, 2 and 32767. BED_WRITTEN_AS reaches the model only as a flag (written_as_rule, item 14.1).

Verdict: no hint found

#### 14.10 sketch2sim\optim\spec_loop\free_rounds.py

Last commit that changed it: a10539a

Read: FreeRounds.ask (510–577: the user message, a JSON of part, pass test, status, checkpoints, steps, step_params, slots, minutes and calls left, menu); ANSWER_SCHEMA (56–116, no descriptions); MENU, STEPS, CALL_LIMIT, FIXED_ORDER, INSTRUCTIONS (44–53: builder.md, item 2); the pass tests whose detail the message carries (867–940).

Looked at, not counted: the pass tests check convergence, degrees of freedom, known outlets, "met" and Recycle states, with no threshold. The steps reaction, column and recycle are cs4's three hard parts but general names. step_params comes from the caller (see "Not read").

Verdict: no hint found

Item 14 in all: 3 hints (all in basis_agent.py).

### Not read

Files and names that a prompt refers to or puts in and that this reading did not open:

- sketch2sim\optim\engine\config.py: KEEP_DEFAULT, E4_OFFER, LOG_RATIO (put into A2's SYSTEM_PROMPT, item 5).
- case_basis (a module; the text gives no path): STAGE_RANGE_MIN, STAGE_RANGE_MAX (named in the notes of defaults.csv rows COLUMN-STAGES-MIN and COLUMN-STAGES-MAX, item 8; the rows say they are the same ends, 10 and 100).
- The HYSYS registry entries named in defaults.csv (item 8): pump.AdiabaticEfficiencyValue.get, compressor.CompAdiabaticEffValue.get, vessel.VesselPressureDrop.GetValue.call.2, condenser.VesselPressureDropValue.put, reboiler.VesselPressureDropValue.put (the registry file was not opened).
- The HYSYS registry entries named in step_defaults.csv (item 9): pfr.TubeDiameterValue.put, pfr.PressureDropValue.put, pfr.NumberOfSegments.get, pfr.NumberOfSegments.put, recycle.FlowSensitivityValue.get "and its five siblings".
- Code names in step_defaults.csv (item 9): recycle_step.cold_seed, reaction_step (mode closed_loop).
- sketch2sim\optim\engine\config.py: default_e4 (its rule text, put into A2's user message, item 14.2).
- sketch2sim\optim\completion.py: CLOSED_LIST (the members of the closed list of substitutions, put into the basis agent's user message, item 14.7; it holds the two-bed cold-shot member of hints 1.2 and 14.7.1).
- The basis stage's seam (load_seam in basis_agent.py loads it from other modules): package_list (the property packages put into the basis message), stage_range (the stage range put in; case_basis), default_stages (case_basis.default_stages; not used while nothing is known).
- The case's sheet files answers.json and reactions.json (put into the basis message after sheet_for_prompt), and the drawing reader's record (units, streams, cycles).
- sketch2sim\optim\spec_loop\templates.py: TEMPLATES, Slot, DefaultRow (each slot's quantity, unit, range, group and default row, put into the filler's message and into both web calls, items 14.5 and 14.6). The slots' ranges reach the model and could carry case values; they are worth a reading.
- sketch2sim\optim\spec_loop\proposals.py: SOURCES (an enum of the filler's and the builder's schemas).
- sketch2sim\optim\spec_loop\answers.py: AnswerSheet (the answer entries in the filler's message).
- web_values.py's callers: the `context` given to plan() and values(), and any `instructions` given to plan() in place of web_search.md (caller not identified).
- The checker's acceptance.json (blocking lines B1–B5 and benchmark lines M1–M6 with their detail texts), put into the reviewer's message (item 14.8); written by another module.
- free_rounds.py's caller: step_help (the step_params shown to the builder: the names, units and ranges of the parameters of the reaction, column and recycle steps), the status report's record(), and any `instructions` given in place of builder.md (item 14.10). The step ranges reach the model and are worth a reading.
- A1's case files: the skeleton's objectives and constraints (inputs.skeleton, the bench path) and the slots' context and base values from physical.json, base_reads.json, handover.json and d0_record.json (items 14.1 and 14.9).

### Result of Reading 1

9 hints in 14 items: item 1 (3), item 3 (1), item 8 (1), item 10 (1), item 14 (3, all in basis_agent.py); the other items have none. They fall into four groups:

1. The reactor (hints 1.1, 1.2, 14.7.1): every conversion reactor becomes adiabatic plug-flow beds (cs4's adiabatic packed bed), and the only multi-bed form, with its stream roles, is cs4's shape as I recall it: one feed, one cold shot, one product. My recall that cs4's R-101 takes a cold stream of recycle gas (Turton's stream 7) is not certain; check it against the cs4 drawing.
2. The column's stage basis (hint 14.7.2): a stage count that the sheet gives is always taken as trays, as cs4's 42 sieve trays are.
3. One column (hints 1.3, 3.1, 14.7.3; weak): the texts are written for a flowsheet with a single column, as cs4 has.
4. Handbook values that land on cs4 (hints 8.1, 10.1): the exchanger pressure drop fixed at 20 kPa, the low end of the handbook range, where cs4's exchangers sit; 0.7 kPa per tray, exactly T-101's 0.3 bar over 42 trays.

## Reading 2

Commit of sprint/int-gen-1 read: 02ebc53 (asked for by the advising session through Haochen, 2 Dec about 21:30; Reading 1 read c75d50c). Every item exists at 02ebc53 at the same path.

How the files were read: as in Reading 1, every item read again at 02ebc53, with the same two stand-alone ast scripts for the Python files. By the last commit of each path, only sketch2sim\optim\agents\basis_agent.py changed after Reading 1 (b2e48e4 then, 64870f1 now); every other item has the same last commit as in Reading 1.

In each entry below, "Why" is kept short; the longer reasoning of a hint that Reading 1 already gave stands there.

### Item 1. sketch2sim\optim\agents\instructions\basis.md

Last commit that changed it: 20ad3a6 (the same as in Reading 1)

The text at 02ebc53 is, line for line, the 40 lines that Reading 1 read. The new line that the advising session names must therefore have come before c75d50c (after the build 5da8789 that the brief named), and Reading 1 has already judged it. Which line it is cannot be told here without a diff, which the brief forbids. The subject of the merge c75d50c, which git switch printed, names "B-S2's basis line".

Hint 1.1 (still there, same words)
- Quote: "A conversion reactor becomes adiabatic plug-flow reactor beds that the user's kinetics drive."
- Why: every conversion reactor is made adiabatic, as cs4's packed bed R-101 is; a drawing whose reactor has a heating or cooling medium needs another thermal model.
- General wording: "A conversion reactor becomes plug-flow reactor beds that the user's kinetics drive. Make them adiabatic only when the drawing shows no heating or cooling medium on the reactor; otherwise give the medium or duty that the drawing shows."

Hint 1.2 (still there, same words)
- Quote: "Choose two beds with a cold-shot mixer between them only when the reactor has exactly two inlets, one of which is a cold shot (a cooler stream fed between the beds to limit the temperature), and one product."
- Why: the only multi-bed form is cs4's reactor shape as I recall it (hot feed, one cold stream of recycle gas, Turton's stream 7, one effluent); a reactor with several cold shots or interstage coolers has no form. Recall of where stream 7 enters is not certain: check against the cs4 drawing.
- General wording: "When a reactor has cold-shot inlets, use one bed more than the number of cold shots, with a mixer ahead of each bed after the first; name the feed to the first bed, each cold shot in order, and the product."

Hint 1.3 (layout, weak; still there, same words)
- Quote: "4. **The column**: its number of stages, the basis of that number, and its feed stage, where the sheet does not give them."
- Why: written for one column, as cs4 has (T-101).
- General wording: "4. **Each column**: for every column whose stages the sheet does not give, its number of stages, the basis of that number, and its feed stage."

Looked at, not counted: as in Reading 1 (the property-package sentence, the fired-heater rule, the tear preference, "take about twice that minimum").

Verdict: 3 hints

### Item 2. sketch2sim\optim\spec_loop\instructions\builder.md

Last commit that changed it: a10539a (the same as in Reading 1)

The text at 02ebc53 is, line for line, the 49 lines that Reading 1 read.

Looked at, not counted: as in Reading 1 (the offered steps `reaction`, `column`, `recycle`; the example pair `reflux_ratio+distillate_rate`; "Do not chase a solved number of a published design").

Verdict: no hint found

### Item 3. sketch2sim\optim\agents\instructions\reviewer.md

Last commit that changed it: 7898bd9 (the same as in Reading 1)

The text at 02ebc53 is, line for line, the 25 lines that Reading 1 read.

Hint 3.1 (layout, weak; still there, same words)
- Quote: "- the choices that the basis stage made: the property package, the substitutions, the number of reactor beds, the tears, the column's stages and feed stage, with their reasons and origins;"
- Why: "the column's stages and feed stage" is written for one column, as cs4 has (T-101).
- General wording: "... the tears, the stages and feed stage of each column, with their reasons and origins;"

Looked at, not counted: as in Reading 1 (B1 to B5 and M1 to M6 named without values; the concern rules).

Verdict: 1 hint

### Item 4. SYSTEM_PROMPT in sketch2sim\optim\agents\a1_variables.py

Last commit that changed it: fd2a1dd (the same as in Reading 1)

Read: SYSTEM_PROMPT (lines 807–821) and ABSOLUTE_ZERO_C (line 147, -273.15); the same text as in Reading 1.

Looked at, not counted: as in Reading 1 (the cooling-water example; the reactor bed's variable).

Verdict: no hint found

### Item 5. SYSTEM_PROMPT in sketch2sim\optim\agents\a2_strategy.py

Last commit that changed it: 2a1dfc6 (the same as in Reading 1)

Read: SYSTEM_PROMPT (lines 68–83) and REASON_MAX (line 54, 300); the same text as in Reading 1. It still puts in KEEP_DEFAULT, E4_OFFER and LOG_RATIO from another file (see "Not read" of this reading).

Looked at, not counted: as in Reading 1 (Morris-screening and log-scale rules).

Verdict: no hint found

### Item 6. SYSTEM_PROMPT in sketch2sim\optim\agents\a3_tradeoff.py

Last commit that changed it: b1aba99 (the same as in Reading 1)

Read: SYSTEM_PROMPT (lines 112–121), a plain string; the same text as in Reading 1.

Looked at, not counted: as in Reading 1 ("All metrics are minimized except purity, which is maximized."; knee and TAC-minimal points).

Verdict: no hint found

### Item 7. SYSTEM_PROMPT in sketch2sim\optim\agents\a4_correction.py

Last commit that changed it: ddae775 (the same as in Reading 1)

Read: SYSTEM_PROMPT (lines 387–420) and MAX_REASON (line 341, 300); the same text as in Reading 1.

Looked at, not counted: as in Reading 1 (run control only).

Verdict: no hint found

### Item 8. sketch2sim\optim\spec_loop\defaults.csv

Last commit that changed it: 792ea9a (the same as in Reading 1)

The file at 02ebc53 is, row for row, the header and 14 rows that Reading 1 read.

Hint 8.1 (general citation that lands on cs4's value; still there, same row)
- Row: `HX-DP,DEFAULT,pressure_drop,20,kPa,value,"Turton et al., Analysis, Synthesis, and Design of Chemical Processes, 4th ed. (2012), Table 11.11 (Heuristics for Heat Exchangers), rule 5, PDF page 386",the lower end of 0.2 to 0.62 bar for services other than boiling; rule 5 gives 0.1 bar for boiling`
- Why: one value for every exchanger, taken at the end of the handbook's range where cs4's own exchanger drops sit (about 0.2 bar on H-101 and E-103, as I recall the stream table).
- General wording: a value by service, from the same rule: "10 kPa where a side boils or condenses; otherwise the middle of 20 to 62 kPa, about 40 kPa", or let the slot's range span 10 to 62 kPa and say that the value is a heuristic estimate.

Looked at, not counted: as in Reading 1 (PUMP-EFF, COMP-EFF, the zero drops, the stage range 10 to 100, the run limits).

Verdict: 1 hint

### Item 9. sketch2sim\optim\step_defaults.csv

Last commit that changed it: 6fb0890 (the same as in Reading 1)

The file at 02ebc53 is, row for row, the header and 13 rows that Reading 1 read.

Looked at, not counted: as in Reading 1 (PFR-DIAMETER and PFR-PRESSURE-DROP conventions; the bed-sizing rows that size each bed to an exit-temperature limit, a method that fits cs4's adiabatic bed(s) but carries no cs4 value; the run limits).

Verdict: no hint found

### Item 10. sketch2sim\optim\agents\handbook_heuristics.csv

Last commit that changed it: fd2a1dd (the same as in Reading 1)

The file at 02ebc53 is, row for row, the header and 27 rows that Reading 1 read.

Hint 10.1 (general citation that lands on cs4's value; low weight; still there, same row)
- Row: `TW-05,column,top_pressure,pressure_drop_per_tray,kPa,,,0.7,Turton et al. (2012) Analysis Synthesis and Design of Chemical Processes 4th ed. (adapted from Walas 1988),Table 11.14 rule 3 (0.007 bar); PDF p. 388,DEFAULT`
- Why: the handbook's single typical value is exactly cs4's column (about 0.3 bar over T-101's 42 trays, 0.0071 bar a tray); as one fixed value it fits a moderate-pressure sieve-tray column like T-101 better than a vacuum or packed column.
- General wording: give the drop a tray as a range by service, for example "0.3 to 1.0 kPa a tray (lower under vacuum or with packing; the handbook's typical 0.7 kPa)", with low 0.3 and high 1.0 instead of the single typical value.

Looked at, not counted: as in Reading 1 (HX-07, UT-02, UT-04 on cs4's utilities; UT-10's 600 °C and the missing direct-firing row; the relative column rules; the other general rows).

Verdict: 1 hint

### Item 11. sketch2sim\optim\spec_loop\instructions\web_search.md

Last commit that changed it: c25ca2a (the same as in Reading 1)

The text at 02ebc53 is, line for line, the 33 lines that Reading 1 read.

Looked at, not counted: as in Reading 1 (no process value, range or example; the rules against searching the published design and against putting input values into a query).

Verdict: no hint found

### Item 12. READER_SYSTEM and FILLER_SYSTEM in sketch2sim\optim\spec_loop\values_agent.py

Last commit that changed it: a10539a (the same as in Reading 1)

Read: READER_SYSTEM (lines 151–156) and FILLER_SYSTEM (lines 444–450); the same text as in Reading 1, plain strings that put in no name.

Looked at, not counted: as in Reading 1 (general texts with no process value or example).

Verdict: no hint found

### Item 13. VALUES_SYSTEM in sketch2sim\optim\spec_loop\web_values.py

Last commit that changed it: c25ca2a (the same as in Reading 1)

Read: VALUES_SYSTEM (lines 94–106); the same text as in Reading 1, a plain string that puts in no name.

Looked at, not counted: as in Reading 1 (a general rule for quoting values from saved pages).

Verdict: no hint found

### Item 14. User-message templates and answer-schema descriptions

Each file is judged on its own and read as in Reading 1 (for a1_slots.py: lines 52–85 by range, and the string and number constants of lines 90–474). By the last commit of each path, only basis_agent.py (14.7) changed after Reading 1. Each of the other nine files has the same last commit as in Reading 1, so the same text, and its line ranges below are those of Reading 1.

#### 14.1 sketch2sim\optim\agents\a1_variables.py

Last commit that changed it: fd2a1dd (the same as in Reading 1)

Read: build_user_prompt (824–840); build_input (745–804), which assembles its data; objectives_of and constraints_of (733–742); DEFAULT_OBJECTIVES (170–174); HandbookRow.as_prompt (213–225); Slot.prompt_handle (553–561); build_schema (843–893, no descriptions); CLASSES (148). The same text as in Reading 1.

Looked at, not counted: as in Reading 1 (the default objectives capex_MUSD, opex_MUSD_y and co2e_kg_t "per tonne of product" are general; handbook rows reach the model without book and page).

Verdict: no hint found

#### 14.2 sketch2sim\optim\agents\a2_strategy.py

Last commit that changed it: 2a1dfc6 (the same as in Reading 1)

Read: build_user_prompt (153–203); SCHEMA (57–66, no descriptions). The same text as in Reading 1.

Looked at, not counted: as in Reading 1 (screening statistics only). The message still puts in KEEP_DEFAULT, LOG_RATIO and the rule text of default_e4 from another file (see "Not read" of this reading).

Verdict: no hint found

#### 14.3 sketch2sim\optim\agents\a3_tradeoff.py

Last commit that changed it: b1aba99 (the same as in Reading 1)

Read: build_user_prompt (441–453); OBJECTIVES, METRICS, MAXIMIZED, DERIVED, SPEARMAN_NOTE (59–63); A3Tables.as_prompt (151–155); SCHEMA (65–110, no descriptions). The same text as in Reading 1.

Looked at, not counted: as in Reading 1 ("Objectives (minimized): ... Also reported: energy_GJ_t (minimized), purity (maximized)." is general).

Verdict: no hint found

#### 14.4 sketch2sim\optim\agents\a4_correction.py

Last commit that changed it: ddae775 (the same as in Reading 1)

Read: build_prompt (483–537); _TRIGGER_TEXT (422–433); _TRIED (435); _row_for_prompt (443–480); available_actions (305–334); MENU and RESET_MODES (62–78); SCHEMA (347–373; its one description: "why, in plain words; at most {MAX_REASON} characters"). The same text as in Reading 1.

Looked at, not counted: as in Reading 1 (run control only, no process value).

Verdict: no hint found

#### 14.5 sketch2sim\optim\spec_loop\values_agent.py

Last commit that changed it: a10539a (the same as in Reading 1)

Read: the reader's user message (700–701: "List every printed value with the classes: " and CLASSES, 69–86); READER_SCHEMA (107–149); filler_prompt (487–535); FILLER_SCHEMA (452–484); REPAIR_MENU (87–93); the two calls in fill (696–707, 723–747). No schema descriptions. The same text as in Reading 1.

Looked at, not counted: as in Reading 1 (JSON of the slots, answers, kept drawing values and default rows: id, value, unit, rule only). The slots' ranges still come from another file (see "Not read" of this reading).

Verdict: no hint found

#### 14.6 sketch2sim\optim\spec_loop\web_values.py

Last commit that changed it: c25ca2a (the same as in Reading 1)

Read: plan_prompt (293–306); values_prompt (742–758); slot_view (154–178); _cut and _shown (710–739); plan_schema (226–249); values_schema (656–694); INSTRUCTIONS (90: web_search.md, item 11); the two calls (328–344, 846–860). No schema descriptions. The same text as in Reading 1.

Looked at, not counted: as in Reading 1 (JSON payloads of open slots, pages and the caller's context; no fixed process text).

Verdict: no hint found

#### 14.7 sketch2sim\optim\agents\basis_agent.py

Last commit that changed it: 64870f1 (changed; b2e48e4 in Reading 1)

The parts that reach the model have moved, and each has the same length as in Reading 1: user_prompt 800–890 then, 846–936 now; answer_schema and _object 893–940 then, 939–986 now; system_prompt 791–792 then, 837–838 now; stage_hint 762–771 then, 808–817 now; sheet_for_prompt 383–412 then, 399–428 now; the constants 107–160 then, 111–164 now. Every text of these parts that Reading 1 quoted or named is there with the same words. Whether any other word changed cannot be told without a diff, which the brief forbids, so all of the text was judged again on its own.

Read: user_prompt (846–936) with _stream (841–843); answer_schema and _object (939–986, no descriptions); system_prompt (837–838) with SCHEMA_NAME and INSTRUCTIONS (86–87: "basis_answer"; basis.md, item 1); the constants 111–164 (STAGE_BASES, SHEET_BASIS, STREAM_ROLES, PLUG_FLOW_TYPE, SUBSTITUTED_FROM, STAGE_HINT_INPUTS, DROPPED_KEYS, META_KEYS, CITATION_TEXT and others); sheet_for_prompt (399–428); stage_hint (808–817); the call (1502–1512). Read in this reading, not in Reading 1: Asks with column_asked and bases (775–794) and asks_for (797–805), which decide what the message asks and the schema's enums; the Seam's fields (214–239), STAGE_ROWS (242) and load_seam (245–282), which give the package list and the stage range that the message puts in.

Hint 14.7.1 (still there, same words)
- Quote (user message, lines 903–905): "'streams' names the feed, cold shot and product stream ids for a member of several objects, and is null for any other member." With the schema's stream roles, STREAM_ROLES = ("feed", "cold_shot", "product") (line 125).
- Why: the only member with several objects is described by the roles of cs4's reactor as I recall it (one feed, one cold shot, one product); a reactor with two or more cold shots or with interstage coolers has no roles to name. The uncertainty of hint 1.2 stands.
- General wording: "'streams' names the streams of a member of several objects by the roles that member lists (for a cold-shot reactor: its feed, each cold shot in order, and its product)", with the schema's roles taken from the member.

Hint 14.7.2 (still there, same words)
- Quote (user message, as lines 916–926 assemble it, SHEET_BASIS = "trays", line 116): "The sheet gives {name} = {value} (the tray section's count); your stages_basis is then 'trays'."
- Why: every stage count or feed stage that a sheet gives is declared a count of trays, as cs4's 42 sieve trays are; a sheet that gives theoretical stages is told the wrong basis. Seen in this reading: the schema holds the same rule, since Asks.bases (792–794) offers only "trays" as stages_basis once the sheet gives one of the two counts ("theoretical" or "trays" only when it gives neither). Same hint, not counted again.
- General wording: "The sheet gives {name} = {value} on the basis the sheet states ({basis}); give your counts on that basis." The sheet would then carry its own basis, and the schema's enum would follow it.

Hint 14.7.3 (layout, weak; still there, same words)
- Quote (user message, lines 921–924 and 929): "- column {column} ({type}): stages, feed_stage, stages_basis, with a reason." and "- column {column}: not asked; the sheet gives its stages and feed stage."
- Why: one column, as cs4 has (T-101); the schema's column object takes a single unit id (line 977), and Asks holds one column (line 783).
- General wording: "- columns: for each column whose stages the sheet does not give, its stages, feed_stage and stages_basis, with a reason."

Looked at, not counted: as in Reading 1, the stage-rule line always reads "Stage rule: no hint is offered; ..." (stage_hint is called with nothing known and returns None, line 811), and sheet_for_prompt removes provenance, citations, notes and the case label. "Number of stages of a column: from {low} to {high}.": at 02ebc53 load_seam takes the range from the rows COLUMN-STAGES-MIN and COLUMN-STAGES-MAX of spec_loop\defaults.csv (STAGE_ROWS, line 242; lines 259–263, through templates.load_defaults), where Reading 1's "Not read" named case_basis for it. The two rows hold 10 and 100 (item 8), a wide general range that does not land on T-101. "Property packages: ..." puts in the values of d0_driver.PACKAGE_ALIASES (another file; see "Not read" of this reading).

Verdict: 3 hints

#### 14.8 sketch2sim\optim\agents\reviewer.py

Last commit that changed it: 7898bd9 (the same as in Reading 1)

Read: user_prompt (430–458); ReviewInputs.shown (145–160); SCHEMA (404–423, no descriptions); the constants 56–92 (KINDS, MAX_REMARKS, MAX_TEXT, CHECK_KEYS, VERDICT_IDS and others); system_prompt (426–427: reviewer.md, item 3). The same text as in Reading 1.

Looked at, not counted: as in Reading 1 (labels around the checker's JSON; "none: this check had no write log (a bench check)" names the bench path but carries no value). The checker's result and the basis stage's choices are data from other files (see "Not read" of this reading).

Verdict: no hint found

#### 14.9 sketch2sim\optim\agents\a1_slots.py

Last commit that changed it: 2a1dfc6 (the same as in Reading 1)

Read: the constants 52–85 (OUTLET_T_KINDS, OUTLET_P_KINDS, SPEC_WORDS, NOTE_MEMBERS, NOTE_UNITS, BED_WRITTEN_AS, TRAY_SECTION_DEFAULT = "Main Tower"); for 90–474 the string and number constants only. The same text as in Reading 1.

Looked at, not counted: as in Reading 1 (the variables it makes are cs4's levers but also the usual levers of most flowsheets, and no value comes with them; the only numbers in 90–474 are 0, 1, 2 and 32767; BED_WRITTEN_AS reaches the model only as a flag, written_as_rule, item 14.1).

Verdict: no hint found

#### 14.10 sketch2sim\optim\spec_loop\free_rounds.py

Last commit that changed it: a10539a (the same as in Reading 1)

Read: FreeRounds.ask (510–577: the user message, a JSON of part, pass test, status, checkpoints, steps, step_params, slots, minutes and calls left, menu); ANSWER_SCHEMA (56–116, no descriptions); MENU, STEPS, CALL_LIMIT, FIXED_ORDER, INSTRUCTIONS (44–53: builder.md, item 2); the pass tests whose detail the message carries (867–940). The same text as in Reading 1.

Looked at, not counted: as in Reading 1 (the pass tests check convergence, degrees of freedom, known outlets, "met" and Recycle states, with no threshold; the steps reaction, column and recycle are general names). step_params still comes from the caller (see "Not read" of this reading).

Verdict: no hint found

Item 14 in all: 3 hints (all in basis_agent.py), the same 3 as in Reading 1.

### Not read

These are the files and names that a prompt refers to or puts in and that this reading did not open. They are those of Reading 1, except the entry for the basis stage's seam, which is rewritten from load_seam (basis_agent.py 245–282, read in this reading).

- sketch2sim\optim\engine\config.py: KEEP_DEFAULT, E4_OFFER, LOG_RATIO (put into A2's SYSTEM_PROMPT, item 5), and default_e4 (its rule text, put into A2's user message, item 14.2).
- case_basis (a module; the text gives no path): STAGE_RANGE_MIN, STAGE_RANGE_MAX. They are named in the notes of defaults.csv rows COLUMN-STAGES-MIN and COLUMN-STAGES-MAX (item 8), and the rows say they are the same ends, 10 and 100.
- The HYSYS registry entries named in defaults.csv (item 8): pump.AdiabaticEfficiencyValue.get, compressor.CompAdiabaticEffValue.get, vessel.VesselPressureDrop.GetValue.call.2, condenser.VesselPressureDropValue.put, reboiler.VesselPressureDropValue.put.
- The HYSYS registry entries named in step_defaults.csv (item 9): pfr.TubeDiameterValue.put, pfr.PressureDropValue.put, pfr.NumberOfSegments.get, pfr.NumberOfSegments.put, recycle.FlowSensitivityValue.get "and its five siblings". The same file names the code recycle_step.cold_seed and reaction_step (mode closed_loop).
- sketch2sim\optim\completion.py: CLOSED_LIST, the members of the closed list of substitutions, put into the basis agent's user message (item 14.7). It holds the two-bed cold-shot member of hints 1.2 and 14.7.1.
- The basis stage's seam, as load_seam builds it at 02ebc53:
  - package_list: the values of PACKAGE_ALIASES in sketch2sim\optim\spec_loop\d0_driver.py. This is the "Property packages" list of the basis message. It bounds the model's choice of package and is worth a reading.
  - stage_range: the rows COLUMN-STAGES-MIN and COLUMN-STAGES-MAX of spec_loop\defaults.csv (read, item 8: 10 and 100), loaded by load_defaults in sketch2sim\optim\spec_loop\templates.py (not read). Reading 1 named case_basis here.
  - default_stages: case_basis.default_stages (not used while nothing is known).
  - fold: fold_from_spec_loop over d0_driver, the fold of a drawn reflux return (B-S1's reflux_fold.fold_returns, as the Seam's docstring names it). This reading did not check whether the units and streams that the basis message lists come from a folded record: fold_from_spec_loop, folded_from and load_fork_record in basis_agent.py are code, not prompt text.
- The case's sheet files answers.json and reactions.json (put into the basis message after sheet_for_prompt), and the drawing reader's record (units, streams, cycles).
- sketch2sim\optim\spec_loop\templates.py: TEMPLATES, Slot, DefaultRow. These give each slot's quantity, unit, range, group and default row, which go into the filler's message and into both web calls (items 14.5 and 14.6). The slots' ranges reach the model and could carry case values, so they are worth a reading.
- sketch2sim\optim\spec_loop\proposals.py: SOURCES (an enum of the filler's and the builder's schemas).
- sketch2sim\optim\spec_loop\answers.py: AnswerSheet (the answer entries in the filler's message).
- web_values.py's callers: the `context` given to plan() and values(), and any `instructions` given to plan() in place of web_search.md (caller not identified).
- The checker's acceptance.json (blocking lines B1–B5 and benchmark lines M1–M6 with their detail texts), the basis block (the basis stage's choices) and the build stage's last status report. All three go into the reviewer's message (item 14.8) and are written by other modules.
- free_rounds.py's caller (item 14.10): step_help, the status report's record(), and any `instructions` given in place of builder.md. step_help is the step_params shown to the builder: the names, units and ranges of the parameters of the reaction, column and recycle steps. Those step ranges reach the model and are worth a reading.
- A1's case files (items 14.1 and 14.9): the skeleton's objectives and constraints (inputs.skeleton, the bench path), and the slots' context and base values from physical.json, base_reads.json, handover.json and d0_record.json.

### The 9 hints of Reading 1 at 02ebc53

The advising session asked whether the text of each hint of Reading 1 is still there at 02ebc53.

| Hint | Where at 02ebc53 | Text at 02ebc53 |
|---|---|---|
| 1.1 | basis.md | still there, same words |
| 1.2 | basis.md | still there, same words |
| 1.3 (layout, weak) | basis.md | still there, same words |
| 3.1 (layout, weak) | reviewer.md | still there, same words |
| 8.1 | defaults.csv, row HX-DP | still there, same row |
| 10.1 (low weight) | handbook_heuristics.csv, row TW-05 | still there, same row |
| 14.7.1 | basis_agent.py, user message lines 903–905; STREAM_ROLES, line 125 | still there, same words |
| 14.7.2 | basis_agent.py, user message lines 916–926; SHEET_BASIS, line 116 | still there, same words; the schema also holds its rule (Asks.bases, lines 792–794) |
| 14.7.3 (layout, weak) | basis_agent.py, user message lines 921–924 and 929; schema line 977 | still there, same words |

All 9 are still there; none was removed or reworded. Reading 2 found no new hint.

### Result of Reading 2

9 hints in 14 items at 02ebc53, the same 9 as in Reading 1: item 1 (3), item 3 (1), item 8 (1), item 10 (1), item 14 (3, all in basis_agent.py). The other items have none.

- Only basis_agent.py changed after Reading 1 (64870f1). Its prompt parts kept their lengths and every text that Reading 1 quoted. The parts this reading read there for the first time (Asks, asks_for, the seam) add no hint. They do show that the answer schema also holds hint 14.7.2's rule: once the sheet gives a count, "trays" is the only basis the model may give. The stage range in the basis message now comes from defaults.csv (10 to 100), which is not a hint.
- basis.md is, line for line, the text that Reading 1 read at c75d50c (last commit 20ad3a6 in both readings). The new line that the advising session names is therefore older than c75d50c, and Reading 1 judged it with the rest of the file. Which line it is cannot be told here without a diff.
- The four groups of Reading 1 stand: the reactor (1.1, 1.2, 14.7.1); the column's stage basis (14.7.2); one column (1.3, 3.1, 14.7.3; weak); handbook values that land on cs4 (8.1, 10.1).
- Not opened and worth a reading (see "Not read"): PACKAGE_ALIASES in spec_loop\d0_driver.py (the package list that the basis agent chooses from), templates.py (the slots' ranges) and free_rounds' step_help (the step ranges).

## Reading 3

Commit read: 61ca97de (sprint/int-gen-1, the build of Sat 5 Dec, about 17:07). After git fetch and git switch --detach 61ca97de in code, git rev-parse --short=8 HEAD printed 61ca97de. The marks in the item headings (changed, unchanged, new) are the brief's and compare with Reading 2 (02ebc535).

Reader: a fresh session on machine C. It read no bench file, no progress note but this note, no plan page and no memory, and opened only the files of the brief's list, each by its full path.

How the files were read: Markdown, text and CSV files whole, with the file-reading tool. Each Python file was read in parts from the top with the same tool until the named parts were found (no outline script, no search, no Python run); only the named parts, the names they put in from the same file and the lines that assemble them are judged. Order: items 1 to 20, then 22 to 40, then 21 in its nine parts.

cs4 values judged against (Turton et al., 4th ed., recalled, not read from any file; rounding may be off): the values in the paragraph at the top of this note, which agree with this reader's own recall, and these: fresh toluene about 108.7 kmol/h, fresh gas 286 kmol/h H2 with 15 kmol/h CH4; benzene product about 105 kmol/h at about 99.5 mol %; reactor R-101 about 2.3 m across and 14.2 m tall with a 10 m catalyst bed; fired heater H-101 about 27 GJ/h; recycle compressor C-101 about 49 kW, centrifugal; high-pressure flash V-102 at about 23.9 bar and 38 °C; the purge is roughly a quarter to a third of the high-pressure flash vapour; the column's reflux ratio is not recalled with any confidence.

### Reading 3, item 1. sketch2sim\optim\agents\instructions\basis.md (changed since the last reading)

Last commit that changed it: acbaa5f6

Read whole (40 lines).

Hint 1.1
- Quote: "A conversion reactor becomes adiabatic plug-flow reactor beds that the user's kinetics drive."
- Why: cs4's R-101 is an adiabatic packed bed (about 600 °C in, about 654 °C out, no heating or cooling medium). The sentence makes every conversion reactor adiabatic. A drawing whose reactor has a coolant or a heating medium (a multitubular reactor in a salt or boiling-water bath, a jacketed or isothermal reactor) needs another thermal model, and the wording leaves no room for it.
- General wording: "A conversion reactor becomes plug-flow reactor beds that the user's kinetics drive. Make them adiabatic only when the drawing shows no heating or cooling medium on the reactor; otherwise give the medium or duty that the drawing or the sheet shows."

Hint 1.2
- Quote: "Choose two beds with a cold-shot mixer between them when the reactor has exactly two inlets, one of which is its one cold shot, and one product."
- Why: the only multi-bed form is the shape of cs4's reactor as recalled: a hot feed from the fired heater, one small cold stream of compressed recycle gas (Turton's stream 7, about 43 kmol/h at 41 °C) and one effluent. The rule exists for that one shape. New since Reading 2: the next sentences send every other cold-shot shape (two or more cold shots, or one cold shot beside two or more other inlets) to the one-bed member, and code then stops and asks the user. So the form is no longer forced on other shapes, but it is still the only multi-bed form offered, and it is cs4's. Where stream 7 enters (between beds in the reactor, or into the effluent just after it) is not recalled with certainty: check against the cs4 drawing.
- General wording: "When a reactor has cold-shot inlets, use one bed more than the number of cold shots, with a mixer ahead of each bed after the first; name the feed to the first bed, each cold shot in order, and the product."

Hint 1.3 (layout, weak)
- Quote: "4. **The column**: its number of stages, the basis of that number, and its feed stage, where the sheet does not give them." and, in the column paragraph: "Estimate the minimum number of stages from the product purity and the relative volatility that you expect for the key components at the column's conditions, then take about twice that minimum."
- Why: both are written for a flowsheet with one column that makes the sheet's one product, which is cs4's layout (T-101, benzene overhead). A drawing with a second column, or with a column whose split is not the product (a stabilizer, a recycle column), gets no decision for it, or is sized from a purity that is not its own.
- General wording: "4. **Each column**: for every column whose stages the sheet does not give, its number of stages, the basis of that number, and its feed stage." and "Estimate the minimum number of stages from the split that the column must make (the purity or recovery of its key components) and the relative volatility ..."

Looked at, not counted:
- The property-package sentence (a cubic equation of state for hydrocarbons and light gases, an activity-coefficient model for strongly polar liquids at low pressure) fits cs4's H2, CH4, benzene and toluene, but states both standard branches.
- "A fired heater is modelled by its process side only, as a heater.": cs4 has one (H-101), but fired heaters are common and this is a modelling rule.
- The tear rules (rewritten since Reading 2: candidates ranked by recycle streams, by units left without fresh feed and by links cut; each side of an exchanger or fired heater a unit of its own; "a tee that the tear alone feeds counts in neither"; "Prefer the recycle stream that closes the loop just before the mixer where it joins the fresh feed") are general graph rules. They fit cs4's gas loop with its purge tee, but carry no cs4 value, and every drawing with a purged gas recycle or a process-heated exchanger needs them.
- "take about twice that minimum" is computed from each drawing's own purity and volatility; "A reactor replaced by beds must have exactly one product stream in the graph." is a property of plug-flow beds; "for example a reaction product that the reactions list omits" is a general example.

Verdict: 3 hints

### Reading 3, item 2. sketch2sim\optim\spec_loop\instructions\builder.md (changed since the last reading)

Last commit that changed it: e7c6b814

Read whole (51 lines).

Hint 2.1 (layout, weak)
- Quote: "The start goals are your own estimates, with the reason in `reason`; a purity goal is the user sheet's purity." With, in "How to choose": "A column that does not converge: start it on an easy pair of specifications, then move to the pair that holds the product's purity."
- Why: every column's purity goal is the sheet's one product purity. That fits cs4, whose one column (T-101) makes the product (benzene overhead) at the sheet's purity. A drawing with a second column, or a column whose split is not the product (a stabilizer, a recycle or by-product column), is given the product's purity for a split that needs another goal. Same layout assumption as hint 1.3, judged here on its own.
- General wording: "a purity goal is the purity that the sheet sets for the product stream of that column; where the sheet sets none for it, the goal is your own estimate with its reason." and "... then move to the pair that holds the purity of that column's product."

Looked at, not counted:
- The order in which loops close: "Then each recycle closes in a part of its own: the loops without a column first, the loops through a column after the column's final pair." It fits cs4's two loops (the gas loop without a column, the toluene loop through T-101), but it is a general build order with no value.
- The example start pair `reflux_ratio+distillate_rate`, the fallback order of final pairs "(purity with the distillate rate after purity with the reflux ratio)", the ramp of the purity goal in halved steps and `condenser_temperature_C` "for a partial condenser only" are general column practice with no value.
- The order of sources ("Prefer the user sheet, then a kept drawing value, then a default row; estimate only what none of them gives."), the steps `reaction`, `column`, `recycle` named as what code offers, the bed report (volume, outlet temperature, conversion, target) and "Do not chase a solved number of a published design" carry no value.

Verdict: 1 hint

### Reading 3, item 3. sketch2sim\optim\agents\instructions\reviewer.md (changed since the last reading)

Last commit that changed it: f420529e

Read whole (24 lines).

Hint 3.1 (layout, weak)
- Quote: "- the choices that the basis stage made: the property package, the substitutions, the number of reactor beds, the tears, the column's stages and feed stage, with their reasons and origins;"
- Why: "the column's stages and feed stage" is written for one column, as cs4 has one (T-101). Same layout assumption as hint 1.3, judged here on its own.
- General wording: "... the tears, the stages and feed stage of each column, with their reasons and origins;"

Looked at, not counted: the five blocking lines B1 to B5 and the benchmark lines M1 to M6 are named without values; "the gate's results with and without the purity pin" names one purity but no value; the list of origins and proposers, the concern rules ("a Recycle near its limit", "many values set by default rows or by an agent") and the rules on numbers ("no value from your own knowledge of a process") are general.

Verdict: 1 hint

### Reading 3, item 4. SYSTEM_PROMPT in sketch2sim\optim\agents\a1_variables.py (changed since the last reading)

Last commit that changed it: 53ee7900

Read: SYSTEM_PROMPT (lines 879–893, an f-string) and the two names it puts in from the same file: ABSOLUTE_ZERO_C (line 196, -273.15) and LEAVE_OUT_RULE (lines 218–221: "Leaving a variable out of the search is allowed: answer it with keep false, and it stays at its base value."). Lines 1–349 and 860–999 were read to find them.

Looked at, not counted: the physical sides (pressures, flows, volumes and ratios above 0; a split fraction strictly between 0 and 1; a temperature above absolute zero) are physics. The example "a cooling-water temperature beside a cooler outlet temperature" fits cs4's water-cooled coolers but nearly every flowsheet too. "A reactor bed's variable is its volume in m3, written as the tube length (volume divided by the bed's flow area in context); its context also gives the void fraction." applies only where a bed exists and carries no value. The advice on ranges ("wide enough to show the trade-offs and narrow enough that the base case still converges at the edges", "Hold a variable when no trade-off opposes it") and LEAVE_OUT_RULE are general.

Verdict: no hint found

### Reading 3, item 5. SYSTEM_PROMPT in sketch2sim\optim\agents\a2_strategy.py (unchanged since the last reading)

Last commit that changed it: 2a1dfc6f

Read: SYSTEM_PROMPT (lines 68–83, an f-string) and the one name it puts in from the same file, REASON_MAX (line 54, 300). Its other names, KEEP_DEFAULT, E4_OFFER and LOG_RATIO, are imported from sketch2sim\optim\engine\config.py (lines 41–48), which is item 27 and is judged there. Lines 1–110 were read to find them.

Looked at, not counted: the Morris-screening reading (normalized mu*, the score as the largest normalized mu*, under-sampled variables), the rule "keep {KEEP_DEFAULT}, {KEEP_DEFAULT + 1} or {E4_OFFER} of the {E4_OFFER} highest-ranked variables" and the log-scale rule ("upper / lower >= {LOG_RATIO:g}", a decade) are general search method. cs4's published design has no count of searched variables for them to land on; whether the counts were tuned on runs of a development case cannot be told from the text.

Verdict: no hint found

### Reading 3, item 6. SYSTEM_PROMPT in sketch2sim\optim\agents\a3_tradeoff.py (changed since the last reading)

Last commit that changed it: 42542a90

Read: SYSTEM_PROMPT (lines 158–168), a plain string that puts in no name. Lines 1–170 were read to find it.

Looked at, not counted: "All metrics are minimized except purity, which is maximized." fixes the directions for a metric set with one product purity; that matches cs4's one benzene product, but it is the general chain's one-product sheet and carries no value. The cite rules, "Weigh the selection's recommended, knee and TAC-minimal points" and "Write 2 to 5 short trade-off statements" are general.

Verdict: no hint found

### Reading 3, item 7. SYSTEM_PROMPT in sketch2sim\optim\agents\a4_correction.py (changed since the last reading)

Last commit that changed it: 2ec43589

Read: SYSTEM_PROMPT (lines 593–634, an f-string) and the two names it puts in from the same file: LAST_PHASE (line 96, "trust-region BO") and MAX_REASON (line 547, 300). Lines 1–718 were read to find them.

Looked at, not counted: the triggers (crash, cluster, unconverged base) and the actions (continue, reset once or cold for the rest of the run, restart, stop, shrink_bound with at least half of the width kept, relax_limit) are general run control. The text names no unit, process, failure or value of any flowsheet.

Verdict: no hint found

### Reading 3, item 8. sketch2sim\optim\spec_loop\defaults.csv (changed since the last reading)

Last commit that changed it: 9e77a9d8

Read whole: the header and 19 rows.

Hint 8.1 (general citation that lands on cs4's value)
- Row: `HX-DP-PHASE,DEFAULT,pressure_drop,10,kPa,value,"Turton et al., Analysis, Synthesis, and Design of Chemical Processes, 4th ed. (2012), Table 11.11 (Heuristics for Heat Exchangers), rule 5, PDF page 386","rule 5's 0.1 bar for boiling, taken also where a side condenses (the advising session's ruling of a lower value where a side boils or condenses); an exchanger takes it when its product goes straight into a vapour-liquid separator"`
- Why: the handbook rule gives 0.1 bar for boiling only; the row extends it, by a ruling, to condensing service and applies it to every exchanger whose product goes straight into a vapour-liquid separator. In cs4 that is exactly the reactor-effluent cooler E-102, which partly condenses the effluent into the high-pressure flash V-102, and cs4's own drop there is 0.1 bar as recalled (about 24.0 bar at the reactor outlet, about 23.9 bar at V-102). So the row puts cs4's E-102 drop on every cooler or condenser that feeds a separator in another drawing, where the handbook alone would give 0.2 to 0.62 bar (HX-DP, 41 kPa). The handbook citation does not make it general: the part that lands on cs4 is the ruling's extension, not the handbook's words. The recall of E-102's drop is not certain: check against cs4's stream table.
- General wording: "10 kPa where the exchanger's process side boils (rule 5 as written); every other exchanger, a cooler or partial condenser ahead of a separator included, takes HX-DP (41 kPa) unless the sheet gives its drop." Or a slot range of 10 to 62 kPa with the value marked as a heuristic estimate.

Looked at, not counted:
- HX-DP (41 kPa, "the middle of 0.2 to 0.62 bar") no longer lands on cs4: cs4's other exchangers drop about 0.2 to 0.3 bar as recalled (H-101 25.2 to 25.0 bar, E-101 about 0.3 bar). Reading 2's hint on this row (20 kPa, the low end) is gone.
- PUMP-EFF and COMP-EFF write no value and keep HYSYS's 75 percent; cs4's C-101 is about 75 percent, but a simulator default kept for every drawing carries nothing from cs4. VESSEL-DP, CONDENSER-DP and REBOILER-DP (0 kPa) are modelling choices.
- COLUMN-STAGES-MIN and COLUMN-STAGES-MAX (10 and 100) are a wide range that does not land on T-101 (42 trays).
- CONDENSER-P-TOL (1 kPa), RELEASE-S (240 s), RELEASE-PER-STAGE-S, the four column caps, COLUMN-PURITY-STEPS (4) and COLUMN-PURITY-HALVINGS (3) are run limits. CALLS_PER_PART (48 calls) was set from counts of calls in loop runs of "the whole case" (which case is not named); it is a call budget, not a process value, and carries no cs4 design value to another drawing.

Verdict: 1 hint

### Reading 3, item 9. sketch2sim\optim\step_defaults.csv (changed since the last reading)

Last commit that changed it: e0d22a32

Read whole: the header and 23 rows.

Looked at, not counted:
- PFR-DIAMETER (1.0 m) and PFR-PRESSURE-DROP (0 kPa) are stated modelling conventions and do not land on cs4's reactor (R-101 about 2.3 m across, about 1 bar drop as recalled).
- The bed-sizing rows (BED-TRIALS 45, BED-TRIALS-MAX 90, BED-TRIALS-MIN 3, BED-SIZE-TOL-K 1 K, BED-CONV-FULL 0.999, BED-VOLUME-MAX-RATIO 2^17, BED-FIRST-STEP-DOUBLINGS 0.125, BED-LOOP-HALVINGS-MAX 6, BED-PASSES-MAX 12, BED-PASS-TIME-MARGIN 3) describe sizing each bed until its exit lies within 1 K of a temperature limit, repeated on the closed loop "because sizing a later bed moves an earlier bed's outlet". The method fits a multi-bed adiabatic reactor inside a gas recycle, as cs4 is modelled, but also ammonia- or methanol-type loops, and no row carries a cs4 value. Several budgets are set from "a measured run" (15 doublings, a fourth pass, half a doubling); the runs are not named, and the numbers are search budgets and step sizes, not process values.
- BED-BASE-TRACE (1e-4, argued with "a heat of reaction up to 300 kJ per mol" and "a gas whose molar heat capacity is at least 30 J/(mol K)") uses general bounds; cs4's heat of reaction (about 42 to 50 kJ/mol) is far inside them.
- PFR-SEGMENTS, PFR-SEGMENTS-MAX, STEP-RELEASE-S, RECYCLE-SENSITIVITY, RECYCLE-CAP-MIN (10), RECYCLE-CAP-MAX (50), RECYCLE-CAP-DEFAULT (30), RECYCLE-SEED-FRACTION (0.01), RECYCLE-PASS-S (10 s) and RECYCLE-PASS-MARGIN (3) are run limits or simulator defaults.

Verdict: no hint found

### Reading 3, item 10. sketch2sim\optim\agents\handbook_heuristics.csv (unchanged since the last reading)

Last commit that changed it: fd2a1dd3

Read whole: the header and 27 rows. The model sees row_id, unit_kind, slot, quantity, unit, low, high and typical (HandbookRow.as_prompt, a1_variables.py lines 285–297), not source, locator or marker.

Hint 10.1 (general citation that lands on cs4's value; low weight)
- Row: `TW-05,column,top_pressure,pressure_drop_per_tray,kPa,,,0.7,Turton et al. (2012) Analysis Synthesis and Design of Chemical Processes 4th ed. (adapted from Walas 1988),Table 11.14 rule 3 (0.007 bar); PDF p. 388,DEFAULT`
- Why: the handbook's single typical value is exactly cs4's column as recalled: about 0.3 bar from the top (about 2.5 bar) to the bottom (about 2.8 bar) of T-101 over 42 trays, 0.0071 bar a tray. As one fixed value it fits a moderate-pressure sieve-tray column like T-101 better than a vacuum column or a packed column, which would need a lower value. The weight is low: cs4 was itself designed with this handbook rule, and every design made with the same handbook lands on it too.
- General wording: give the drop a tray as a range by service, for example low 0.3 and high 1.0 kPa ("lower under vacuum or with packing"), with the handbook's 0.7 kPa as typical.

Looked at, not counted:
- HX-07 (cooling water in at 30 °C), UT-02 and UT-04 (steam at 10 barg, 186 °C, and at 41.3 barg, 252 °C) land on cs4's utilities (cooling water from 30 °C; medium-pressure steam on the column feed heater and reboiler; high-pressure steam on E-101), but 30 °C lies inside the file's own supply range (UT-05, 27 to 32 °C) and the steam rows list all four standard levels, with no choice among them. With HX-04 (10 K approach) they give a cooler outlet of 40 °C, not cs4's 38 °C.
- UT-10 (fused-salt heating up to 600 °C) has the number of cs4's reactor feed temperature (H-101's outlet, 600 °C), but it is the limit of another heating medium. The same handbook rule names direct firing for higher temperatures and the file has no row for it, so a heater whose outlet lies above 400 °C meets only this 600 °C limit; since A1 must keep a base value strictly inside its bounds, the row does not push a bound onto 600 °C. Noted, not counted.
- HX-01, HX-02 (20 to 62 kPa) and HX-03 (10 kPa, boiling, for a heater) are the handbook's rule 5 as written; cs4's exchangers lie inside the range but the range is the handbook's whole span.
- TW-02 (reflux 1.2 to 1.5 times the minimum), TW-03 (twice the minimum stages) and TW-04 (10 % more trays) are relative rules that give each drawing its own value. TW-01 (condensing at 38 to 50 °C with cooling water) does not land on cs4 (benzene condenses at about 112 °C at 2.5 bar). TW-06 (tray efficiency 0.6 to 0.9) is general and does not land (cs4's 42 trays suggest about 0.5 to 0.6).
- VL-01, CP-01, CP-02 (ratio 4 a stage; cs4's C-101 is about 1.07), HX-04, HX-05, HX-08, HX-09, UT-01, UT-03, UT-05 to UT-09 are general values or ranges that do not land on a cs4 design value.

Verdict: 1 hint

### Reading 3, item 11. sketch2sim\optim\spec_loop\instructions\web_search.md (unchanged since the last reading)

Last commit that changed it: c25ca2a4

Read whole (32 lines).

Looked at, not counted: the text holds no process, species, value, range or example. "Ask for general engineering knowledge that a reference prints: property data of the components, design rules of thumb, typical operating values for this kind of unit in this kind of service." is general; "Do not search for this flowsheet's own published design, its source or its drawing." and "Put no value of your input into a query" guard against carrying a case's numbers; letting component names stand in a query is general.

Verdict: no hint found

### Reading 3, item 12. READER_SYSTEM, FILLER_SYSTEM, CLASSES and REPAIR_MENU in sketch2sim\optim\spec_loop\values_agent.py (changed since the last reading)

Last commit that changed it: 3a8fd44f

Read: CLASSES (lines 73–90), REPAIR_MENU (91–97), READER_SYSTEM (159–164) and FILLER_SYSTEM (479–488); the two texts are plain strings that put in no name. Lines 1–200 and 400–599 were read to find them.

Looked at, not counted: both texts are general ("List every value printed on it ... Do not compute, convert or guess a value"; "give one value in the slot's unit with its source: 'answer' ..., 'drawing' ..., 'DEFAULT' ..., or 'llm' ..."; a tee's splits in the order of the slot's products). CLASSES (temperature, pressure, pressure drop, flow, composition, purity, stage count, feed stage, condenser type, property package, component name, duty, power, reflux, boil-up, other) and REPAIR_MENU (change_one_value, switch_spec_pair, reset_and_run, raise_cap_once, stop) are general lists with no value.

Verdict: no hint found

### Reading 3, item 13. VALUES_SYSTEM in sketch2sim\optim\spec_loop\web_values.py (changed since the last reading)

Last commit that changed it: 9e77a9d8

Read: VALUES_SYSTEM (lines 98–110), a plain string that puts in no name. Lines 1–160 were read to find it.

Looked at, not counted: the text is a general rule for quoting values from saved pages ("Answer a slot only where a page prints the value of that slot's quantity for that kind of object, in the slot's unit", "Never convert a unit, compute, round or estimate"), with no process, species, value or example.

Verdict: no hint found

### Reading 3, item 14. User-message templates, answer-schema descriptions and check texts (changed since the last reading)

Each file is judged on its own. In each, the parts named below were read (the brief's named parts, the user message's template and the lines that assemble it, the schema and its descriptions, the problem texts of its check).

#### 14.1 sketch2sim\optim\agents\a1_variables.py

Last commit that changed it: 53ee7900

Read: build_user_prompt (896–916, with the card block `related` after the handbook rows); build_input (817–876), which assembles its data, with objectives_of and constraints_of (805–814), DEFAULT_OBJECTIVES (242–246) and HandbookRow.as_prompt (285–297); build_schema (919–976: no descriptions; the field `cards` from the harness's cards_field, item 26); check_answer (1143–1247) with _physical_problems (982–992), check_file (1120–1140), NO_ANSWER (1058) and LEAVE_OUT_LINE (212–215).

Looked at, not counted: the message's labels ("Objectives (all minimized unless stated):", "Handbook rows (DEFAULT values with their sources; each slot lists the rows that fit it):", "Give keep and bounds for every variable and bounds for every structural entry.") and the default objectives (capex_MUSD, opex_MUSD_y, co2e_kg_t "per tonne of product") are general. The problem texts name bounds, base values, classes, rows and ids, with no process value ("the bounds [...] must contain the base value ... strictly", "a reflux ratio stays above 0", "whole-number bounds with 1 <= lower < ... < upper"). A slot's `context` comes from the slots (a1_slots.py, 14.9) and the case's files.

Verdict: no hint found

#### 14.2 sketch2sim\optim\agents\a2_strategy.py

Last commit that changed it: 2a1dfc6f

Read: build_user_prompt (153–203); SCHEMA (57–66, no descriptions); check_answer (206–266).

Looked at, not counted: screening statistics, ranks, bounds and counts only. The message puts in the default's rule text (`default.rules.get('kept')`) and KEEP_DEFAULT, E4_OFFER and LOG_RATIO from sketch2sim\optim\engine\config.py (item 27). The problem texts ("keeps {count} of the highest-ranked list; keep {low} to {high} of them", "cannot be log-scaled: its lower bound is not above 0") are general.

Verdict: no hint found

#### 14.3 sketch2sim\optim\agents\a3_tradeoff.py

Last commit that changed it: 42542a90

Read: build_user_prompt (806–827) with OBJECTIVES, METRICS, MAXIMIZED, SPEARMAN_NOTE (83–87), STRICT_NOTE, STEPS_NOTE, NO_STEP_NOTE (90–108); SCHEMA (111–156, no descriptions); check_answer (680–733) with text_problems (608–677) and WORDS_ROUTE (602).

Looked at, not counted: "Objectives (minimized): ... Also reported: energy_GJ_t (minimized), purity (maximized)." is general (one purity, as in item 6). The notes on strict points and on the carbon-price steps of TAC against CO2e are general method. The problem texts are about cites, numbers, ids and Spearman signs.

Verdict: no hint found

#### 14.4 sketch2sim\optim\agents\a4_correction.py

Last commit that changed it: 2ec43589

Read: build_prompt (697–757) with _TRIGGER_TEXT (636–647), _row_for_prompt (657–694) and available_actions (504–540); SCHEMA (553–579; its one description: "why, in plain words; at most {MAX_REASON} characters"); validate (793–845), _why_not_available (760–790), shrink_problems (855–891) and _relax_problems (894–908).

Looked at, not counted: run control only (restarts, resets, the Morris-to-Sobol boundary, fractions of an interval); no process value.

Verdict: no hint found

#### 14.5 sketch2sim\optim\spec_loop\values_agent.py

Last commit that changed it: 3a8fd44f

Read: the reader's user message (893–894: "List every printed value with the classes: " and CLASSES); READER_SCHEMA (115–157, no descriptions); validate_reader (212–224); filler_prompt (525–588); FILLER_SCHEMA (490–522, no descriptions); validate_filler (591–677) with citation_problems (684–725), _order_note (728–733) and answer_conflict (790–825); the two calls in fill (888–946).

Looked at, not counted: the filler's message is JSON of the slots (id, object, quantity, unit, range, group, default row; a composition's components, a tee's products), the answers (with `derived`, item 29), the kept drawing values and the default rows (id, value, unit, rule; the run rows such as CALLS_PER_PART left out). The problem texts ("fill exactly one slot of the group", "the value does not equal answer ... in ...", "a composition's values follow the case's component order") are general. The slots' ranges come from templates.py (item 18); check_proposal's texts are item 33.

Verdict: no hint found

#### 14.6 sketch2sim\optim\spec_loop\web_values.py

Last commit that changed it: 9e77a9d8

Read: slot_view (158–182); plan_schema (230–253, no descriptions); validate_plan (256–294); plan_prompt (297–310); the plan call (313–349), whose system prompt is web_search.md (item 11); values_schema (669–707); _validate_values (710–720); _cut and _shown (723–752); values_prompt (755–771); the problem texts of _judge (774–809). VALUES_SYSTEM is item 13.

Looked at, not counted: the two messages carry the slots (id, object, quantity, unit, range), the case's `context` and the saved pages; the problem texts are about the answer's form (ids, slots, queries, pages and units). None names a process, a species, a number of a design or an example.

Verdict: no hint found

#### 14.7 sketch2sim\optim\agents\basis_agent.py

Last commit that changed it: 263ae15a

Read: the constants (141–247); the copy of the sheet's stage counts and their basis (880–966); Asks (969–1002); stage_hint (1005–1014); card_queries; system_prompt (1067–1071: basis.md, with basis_cards.md after it when the cards are on, items 1 and 22); user_prompt (1079–1187); answer_schema (1199–1248, no descriptions; the field `cards` from the harness, item 26); check_answer (1866–2136) with its helpers, among them cold_shot_misfit, member_stream_problems, tear_problems, FORM_LIMIT (1286–1290), TWO_SIDES (1426–1434), FEED_RULE (1441–1448) and the feed check's texts (about 1760–1863). The hints keep Reading 2's numbers.

Hint 14.7.1 (reactor form; layout)
- Text (user_prompt, lines 1144–1148): "- substitutions: one entry for each of these units and for no other: {units}. 'cold_shots' lists the ids of a conversion reactor's inlets that are cold shots, and is empty when none is and for every other unit. 'streams' names the feed, cold shot and product stream ids for a member of several objects, and is null for any other member." It goes with STREAM_ROLES = ("feed", "cold_shot", "product") (line 201) and with three texts of check_answer:
  - the problem at lines 1949–1952, `f"{where}: with {'the cold shot ' + repr(cold[0]) if cold else 'no cold shot'} the reactor becomes {'two beds' if cold else 'one bed'}, not {member.id!r}"`;
  - FORM_LIMIT (1286–1290), "the closed list builds a conversion reactor as one adiabatic bed when no inlet is a cold shot, or as two beds with one cold shot between them when the reactor has exactly two inlets and one product; no member builds this form";
  - the question of the stop reactor_form (2111–2113), "the reactor's form with the cold shots {cold} that the basis agent reads: one adiabatic bed with no cold shot, or two beds with one cold shot between the reactor's two inlets and its one product".
- Why: the message and the checks know only one form with more than one bed, and it is cs4's reactor as drawn. R-101 has two inlets, the heated feed and the cold recycle gas (stream 7 as recalled), and one product. One cold shot means two beds, and the streams have just three roles: feed, cold shot and product.
  - A drawing with another shape has no form here. Examples: a reactor with two or more cold shots (a three-bed quench converter), or a side feed that is not a cold shot.
  - Such a reactor now stops by name (reactor_form) and is no longer pressed into cs4's form. So the hint is weaker than in Reading 2, but the one multi-bed form offered is still cs4's (as with hints 1.1 and 1.2 in basis.md).
- General wording: "'cold_shots' lists the ids of a reactor's inlets that are cold shots, in their order along the reactor, and is empty when none is; the reactor becomes one bed more than it has cold shots, with each cold shot mixed in between two beds. 'streams' names the role of each stream of a member of several objects." In FORM_LIMIT and the question: "a conversion reactor is built as beds in series, one more than its cold shots; any other side feed stops by name."

Hint 14.7.3 (one column; layout, weak)
- Text (user_prompt, lines 1172–1180, as written). The line is built from these parts:
  - `f"- column {column} ({record.types[column]}): {', '.join(parts)}"`;
  - `", stages_basis"` where the stages are asked;
  - `", with a reason."`;
  - `f" The sheet gives {', '.join(given)}; your stages_basis is then {plan.copied.basis!r}."` where the sheet gives a count.
  - Where the column is not asked, the line is instead `f"- column {column}: not asked; the sheet gives its stages and feed stage."`.

  It goes with answer_schema's column entry, whose unit id takes the one column (line 1236), and with the stop name STOP_COLUMN_COUNT = "column_count" (line 156; I did not read the code that uses it).
- Why: the message asks about exactly one column, as cs4 has one (T-101, benzene from toluene). A drawing with a train of columns has no line for its second one. The hint is weak: many simple flowsheets also have one column. It is the same one-column layout as hints 1.3, 2.1 and 3.1.
- General wording: "- columns: for each column of the drawing, {column} ({type}): stages, feed_stage, stages_basis, with a reason.", with one schema entry for each column.

Looked at, not counted:
- Reading 2's hint 14.7.2 (the stage basis) is resolved.
  - SHEET_BASIS = "trays" (line 188) now applies only where the sheet's entry states no basis. An entry may state "stage_basis": "trays" or "theoretical".
  - COUNTED (line 194) names the basis in the message ("the tray section's count", "theoretical stages"). The basis comes from the sheet.
  - The docstring of SHEET_BASIS names hint 14.7.2.
- The package line ("- package: the name of one package of the list, with a reason."; the packages come from PACKAGE_ALIASES in d0_driver.py, item 17) is general.
- The tear rule ("one of the streams that rank first on one of its cycles", "a stream of one of its cycles that can take a Recycle") is general.
- add_species, TWO_SIDES, FEED_RULE, the feed check's texts and tear_problems' texts are general.
- The stage range that the checks use (10 to 100) comes from defaults.csv (item 8).

Verdict: 2 hints (14.7.1; 14.7.3, weak)

#### 14.8 sketch2sim\optim\agents\reviewer.py

Last commit that changed it: 263ae15a

Read: the constants (88–128); shown (184–204); check_answer (499–546); SCHEMA (549–568); answer_schema (571–581); system_prompt (584–586); user_prompt (589–623).

Looked at, not counted: the message's template and the problem texts name no process, unit tag, value or example; they are about the answer's form and its ids.

Verdict: no hint found

#### 14.9 sketch2sim\optim\agents\a1_slots.py

Last commit that changed it: 2a1dfc6f

Read whole (1–475) to find its names: the constants (52–85) and slots_for (156–348), which makes A1's slots and their context.

Looked at, not counted:
- The slots are general:
  - a heater's or cooler's outlet temperature;
  - a pump's or compressor's outlet pressure;
  - a tee's split;
  - a column's top pressure, its recovery and reflux spec goals, and its stage count;
  - a bed's volume, with its flow area and void fraction as context.
- The only numbers are 0, 1, 2 and -32767.
- The bed-volume slot follows the bed form of hints 1.1 and 14.7.1 and adds nothing to them.

Verdict: no hint found

#### 14.10 sketch2sim\optim\spec_loop\free_rounds.py

Last commit that changed it: 9e77a9d8

Read (I read the file in parts, lines 1–1719, to find these):
- MENU (line 70), with LOOP_SLOTS, STEPS, CALL_LIMIT (79), HISTORY_SHOWN and FIXED_ORDER.
- ANSWER_SCHEMA (171–231, no descriptions).
- The problem texts of Slots.item (362–372), check (703–800) and _column_cap_problem (802–820).
- ask (823–923), which sends the message: part, pass_test, status, last_result, last_step_result, history, checkpoints, steps, step_params, slots, composition_values_order, splits_values_order, minutes_left, calls_left, menu.
- remember (1127–1176), which writes the history entries.
- The pass tests pass_round0, pass_column, pass_column_start, pass_reaction, pass_open_loop and pass_recycle (1434–1570).
- ERROR_VIEW, BED_VIEW, RECYCLE_VIEW and LINE_VIEW (1575–1616).
- last_result (1624–1672), _error_view (1679–1694) and _result_view (1697–1711).

Looked at, not counted:
- The menu (write, call_step, reset, set_cap, stop) and the steps (reaction, column, recycle) are general.
- CALL_LIMIT (55) was set from runs of "the whole case" (which case is not named). It is a budget of model calls, not a value of a design.
- The views are lists of keys with no value:
  - BED_VIEW: name, solved, met, sizing_met, volume_m3, outlet_temperature_C, conversion, search_end, short_of_band, trial_budget;
  - RECYCLE_VIEW: recycle, state, iterations, max_iterations, others, columns_converged, recycles;
  - ERROR_VIEW: class, code, problems, text, fatal, case_changed;
  - LINE_VIEW: seq, slot, object_name, member, value, unit, ok, error, read_back, read_back_ok.
- The pass tests show flags and counts only (converged, degrees_of_freedom, products_known, final_pair_active, purity_goal_is_sheet, active_pair, start_pair, solved, every_recycle_ignored, writes, failed_seq, refused).
- The problem texts of check name the action, its slots, the checkpoint and the cap's range, with no number of a design.
- The docstring of _column_cap_problem names a run "for NG3". A docstring does not reach the model, so I did not judge it.

Verdict: no hint found

Item 14 in all: 2 hints (14.7.1, and the weak 14.7.3), both in basis_agent.py.

Verdict for item 14: 2 hints

### Reading 3, item 15. sketch2sim\instructions\configuration_instructions_simple_v5.txt (new; for verdicts only)

Last commit that changed it: 970f7e69

Read whole (364 lines). This is frozen fork text, so I list the hints and propose no wording.

Hint 15.1 (an example drawn from cs4: its column)
- Text (section 7.1, lines 302–312):
```
7.1 Case study 4, T-101 Benzene Column after coupling (paper, Figure 10)
streams_in:  S10 "Column Feed" (side)
streams_out: S14 "Product Flow" (side, integrated_via P-102),
             S11 "Recycle Toluene" (bottom, integrated_via E-106),
             S19 "Fuel Gas" (overhead, integrated_via V-104)

# --- T-101 (Benzene Column) ---
connect_column_feed("T-101", "S10")
connect_column_product("T-101", "S14", "distillate")        # product flow via the reflux pumps (JSON order kept)
connect_column_product("T-101", "S11", "bottoms")           # recycle toluene via the reboiler
connect_column_product("T-101", "S19", "overhead_vapour")   # fuel gas from the reflux drum
```
- Why: the worked column example is cs4's T-101, with its own tags: reflux pumps P-102, reboiler E-106, reflux drum V-104. It also has its three products:
  - the benzene product drawn from the reflux pumps, as the distillate;
  - the toluene recycled from the reboiler, as the bottoms;
  - a fuel gas from the reflux drum, as overhead vapour.

  On cs4 the configuration agent can copy this answer, and it learns to connect another drawing's column from cs4's. A string search finds the tags.

Hint 15.2 (an example drawn from cs4: its fired heater)
- Text (lines 314–320):
```
The fired heater H-101 of the same sketch, with S4 "Preheated Feed" in, S6 "Hot Feed" out
and S20 "Flue Gas" out:

# --- H-101 (Feed Heater) ---
connect("H-101", "S4", "fired_in")
connect("H-101", "S6", "fired_out")
connect("H-101", "S20", "flue_gas_out")
```
- Why: this is cs4's feed heater H-101, the fired heater that brings the preheated reactor feed to the reactor's inlet temperature, with its own streams. It is the only fired-heater example. A string search finds the tag.

Hint 15.3 (an example drawn from cs4: its reactor)
- Text (lines 322–327):
```
and the reactor R-101 with S6 in and S7 "Reactor Effluent" out (gas-phase dealkylation):

# --- R-101 (Reactor) ---
connect("R-101", "S6", "multi_in")
connect("R-101", "S7", "vapour_out")   # gas-phase reaction: single effluent leaves the top port
connect_energy("R-101")
```
- Why: this is cs4's reactor R-101 with cs4's reaction (gas-phase dealkylation), and it is the only reactor example. It shows section 3's rule on cs4's own unit: a single effluent of a gas-phase reaction leaves by "vapour_out". A string search finds the tag.

Hint 15.4 (an example drawn from cs4, with no tag; weak)
- Text (section 3, lines 148–150): "A stream in streams_in that carries integrated_via (e.g. recycle toluene coming from an absorbed reboiler) is an ordinary inlet of the current unit: use the unit's inlet role; integrated_via only documents where it came from."
- Why: the example is cs4's toluene recycle, which leaves T-101 through its absorbed reboiler E-106 (S11 in 7.1). The rule itself is general (it fits any column bottoms recycled upstream), so the weight is low. But the example is cs4's own stream, and it carries no tag that a string search for cs4's units would find.

Looked at, not counted:
- Section 3's list of gas-phase reactions ("hydrogen co-feed, cracking, dealkylation, reforming, oxidation, combustion, or a gas-like stream name") includes cs4's reaction: dealkylation with a hydrogen co-feed. The rule it serves (a single effluent of a gas-phase reaction is "vapour_out") is right for any gas-phase reactor.
- The heat-exchanger pairing example ("Reactor effluent" -> "Cooled reactor effluent") is a general naming rule, and so is the rule that the inlet "Mixer outlet to <unit>" made by the normaliser is the process side. The names are common to many drawings.
- The worked examples of section 6 (case study 1, crude oil desalting) and section 7.2 (case study 3, a crude column with side cuts) come from other case studies of the paper.
- The template facts (10 stages on the default template; side draws on stages 2, 4, 6 and 8) are simulator template values, not cs4's.
- No text names Oracle 3.

Verdict: 4 hints

### Reading 3, item 16. sketch2sim\instructions\instantiation_instructions_simple_v5.txt (new; for verdicts only)

Last commit that changed it: 970f7e69

Read whole (294 lines). This is frozen fork text, so I list the hints and propose no wording. Hints are counted by example block, as in item 15.

Hint 16.1 (example lines drawn from cs4: its units' categories)
- Text (section 2.5, lines 143–151):
```
2.5 Example lines
        add_unit("CRUDE_OIL_PUMP", "Crude Oil Pump", TYPES["pump"])
        add_unit("MIXER_TO_MIXING_VALVE", "Mixer to MIXING_VALVE", TYPES["mixer"])
        add_unit("E-101", "Feed Preheater", TYPES["heater"])            # 1 process stream in, 1 out
        add_unit("H-101", "Feed Heater", TYPES["fired_heater"])         # furnace
        add_unit("V-102", "High-Pres. Phase Sep.", TYPES["separator"])
        add_unit("V-104", "Caustic Settler", TYPES["separator"])        # two liquid outlets, no vapour: 2-phase vessel
        add_unit("V-105", "Three-Phase Separator", TYPES["separator_3phase"])  # vapour + two liquids
        add_unit("T-101", "Benzene Column", TYPES["column_distillation"])
```
- Why: four of the eight lines are cs4's units, with cs4's tags and names:
  - E-101 "Feed Preheater" as a heater with one process stream;
  - H-101 "Feed Heater" as a fired heater;
  - V-102 "High-Pres. Phase Sep." (the high-pressure flash) as a separator;
  - T-101 "Benzene Column" as a distillation column.

  On cs4 the instantiation agent can copy these answers. The other lines come from other cases (the crude desalting of case study 1, a caustic settler, a three-phase separator). A string search finds the tags.

Hint 16.2 (an example drawn from cs4: its column and its fired heater)
- Text (section 6, lines 253–270):
```
6. COLUMN EXAMPLE - case study 4, aromatics plant (paper, Figure 10)
--------------------------------------------------------------------
  unit T-101 "Benzene Column" [distillation column, tray column]
  hysys_overrides: integrated_reboiler {unit_id: E-106}, integrated_overhead_system
                   {unit_ids: [E-104, V-104, P-102]}, skip_unit_ids [E-106, E-104, V-104, P-102]
  -> one line:   add_unit("T-101", "Benzene Column", TYPES["column_distillation"])
  Streams that used to leave E-104 / V-104 / P-102 / E-106 now leave T-101 in STRUCTURED_JSON
  (e.g. S14 "Product Flow", S19 "Fuel Gas", S11 "Recycle Toluene"): create them with
  add_stream like any other stream. Do not create E-104, V-104, P-102 or E-106: they are
  no longer in STRUCTURED_JSON.units.
  The normaliser folds the whole overhead system when it recognises the condenser and a
  reflux drum / reflux pump that carry only reflux, vent and distillate streams. When it
  recognised only the condenser, hysys_overrides reads integrated_condenser {unit_id: E-104}
  and the drum and pump are still listed in STRUCTURED_JSON.units: then create them like
  any other unit (V-104 "Reflux Drum" -> TYPES["separator"], P-102 "Reflux Pumps" ->
  TYPES["pump"]). Rule 2.2 always wins: the unit list in STRUCTURED_JSON decides what exists.
  The fired heater of the same sketch is a real furnace:
        add_unit("H-101", "Feed Heater", TYPES["fired_heater"])
```
- Why: the only column example is cs4's T-101 with its whole overhead system and reboiler: condenser E-104, reflux drum V-104, reflux pumps P-102, reboiler E-106. It names cs4's products (benzene product, fuel gas, recycle toluene) and how cs4's equipment folds into the column, and it ends with cs4's fired heater. A string search finds the tags.

Looked at, not counted:
- The category table (2.3) lists "hydrodealkylation", cs4's reactor kind, among other reactor kinds ("fixed bed, packed bed, catalytic, Merox, hydrotreater, hydrodealkylation, conversion" -> "reactor_conversion"). The rule maps every reactor not stated otherwise to a conversion reactor, so it steers no drawing to a choice that it would not get anyway.
- The rule for unique names gives the example "Cooler (E-105)". E-105 is also a cs4 tag (the product cooler as recalled), but the example only shows how to make a name unique and carries no design choice.
- 4.5, "the COM spelling of Peng-Robinson is "PengRob"", is a spelling fact for the Fixer. Peng-Robinson is a common package for hydrocarbon processes, so naming it carries no choice that only cs4 needs.
- The heat-exchanger rule's example ("a feed preheater that the reactor effluent passes through") is a feed-effluent exchanger, which is not cs4's layout (E-101 is steam-heated as recalled).
- The fired-heater row's note ("this is what the paper's Figures 9 and 10 show") cites the figures, but the rule itself is general.
- Sections 5 and 6b are other case studies of the paper (1 and 3).
- No text names Oracle 3.

Verdict: 2 hints

### Reading 3, item 17. PACKAGE_ALIASES in sketch2sim\optim\spec_loop\d0_driver.py (new; the block is the same as at 02ebc535)

Last commit that changed it: 8fac9dab

Read: PACKAGE_ALIASES (lines 89–96), a literal that no other line builds:
```
PACKAGE_ALIASES: Mapping[str, str] = {
    "srk": "SRK",
    "soave-redlich-kwong": "SRK",
    "soave redlich kwong": "SRK",
    "peng-robinson": "Peng-Robinson",
    "peng robinson": "Peng-Robinson",
    "pr": "Peng-Robinson",
}
```
I read lines 1–180 to find it. The other constants in those lines are not part of this item and were not judged.

Looked at, not counted:
- The list holds two packages, SRK and Peng-Robinson. Both are cubic equations of state that fit cs4's light-gas and aromatic system, but they fit every hydrocarbon process just as well, so the list carries no value of cs4.
- A drawing that needs an activity model or a special package (aqueous, polar or electrolyte systems) finds no package in it. Per the module's docstring, an unknown name is the named stop UnknownPackage, so such a drawing is stopped, not steered to cs4's package. This is a limit of scope, worth knowing.
- Where the model sees the names in this order, SRK comes first. I do not recall cs4's package with enough certainty to say that the order lands on it.

Verdict: no hint found

### Reading 3, item 18. TEMPLATES, Slot, T_RANGE, P_RANGE, DP_RANGE, FEED_SLOTS and SPEC_PAIRS in sketch2sim\optim\spec_loop\templates.py (new; changed since 02ebc535)

Last commit that changed it: e7c6b814

Read:
- the class Slot (lines 49–82);
- T_RANGE (-200 to 1200 °C), P_RANGE (1 to 100000 kPa) and DP_RANGE (0 to 50000 kPa) (85–87);
- FEED_SLOTS (89–132);
- TEMPLATES (195–429), with _exchanger (155–192) and PHASE_CHANGE_DP (135), which build it;
- SPEC_PAIRS (436–448).

I read lines 1–459 to find them. The module docstring, SEPARATOR_TYPES and by_service (138–152) lie among them; they are not named parts and were not judged.

Looked at, not counted:
- The ranges are wide physical bounds that land on no design: temperature, pressure and pressure drop as above; flow 1e-6 to 1e7 kgmole/h; a duty of ±1e6 kW; efficiency 1 to 100 %; reflux ratio 0.01 to 1000; purity, recovery, split and composition 0 to 1.
- The templates hold the usual degrees of freedom of each unit type:
  - an exchanger's pressure drop, with its outlet temperature or its duty;
  - a pump's or compressor's efficiency and outlet pressure;
  - a valve's outlet pressure or pressure drop;
  - a flash drum's pressure drop;
  - a tee's splits;
  - a column's top and bottom pressure, condenser type, the condenser and reboiler drops, the start goals, the final purity with a second goal (recovery or reflux ratio), and a partial condenser's temperature.
- The default rows that the slots cite (HX-DP, HX-DP-PHASE, PUMP-EFF, COMP-EFF, VESSEL-DP, CONDENSER-DP, REBOILER-DP) are rows of defaults.csv. Hint 8.1 lies in the row HX-DP-PHASE (item 8); the slot only names it.
- SPEC_PAIRS keeps the order "reflux_ratio + distillate_rate" (the start pair), then "purity + reflux_ratio", "purity + recovery" and "purity + distillate_rate". This is the common practice of starting a column on an easy pair and moving to a purity spec. A column template with one purity goal is general: it fits any column with one key product, not only cs4's benzene column.

Verdict: no hint found

### Reading 3, item 19. flat_help and the texts a column step gives back, in sketch2sim\optim\spec_loop\column_step.py (new; flat_help the same as at 02ebc535, the file changed)

Last commit that changed it: ad6db40c

Read:
- flat_help (lines 303–332), with the names it puts in from the same file: GOAL_SLOTS (95–109) and FLAT_GOAL (270);
- the problem texts of check_params (175–267);
- FINAL_ON_UNCONVERGED_TEXT (667–671), RAMP_AT_SHEET (676) and ORDER_AT_SHEET (953–956);
- ramp_text (854–913), with _began (682–688);
- pairs_text (975–995).

I read lines 1–1019 to find them. FINAL_HALF_WRITES (627–631), another text that the step gives back, was read in passing; it is general.

Looked at, not counted:
- flat_help shows the column's name, the pairs that its specifications allow (from templates.SPEC_PAIRS, item 18), each start goal's unit and range (from the template's slots), the cap's range (rows COLUMN-CAP-MIN and COLUMN-CAP-MAX of defaults.csv, item 8) and a partial condenser's temperature range. Its one sentence, "one start_goal_<role> for each role of the start pair, in its unit; a purity goal is the sheet's purity; a role of the final pair that the start pair does not hold takes the sheet's purity, and no other role can", is general.
- "A purity goal is the sheet's purity" is the same phrase as in hint 2.1. Here it is the goal of the one column that the step runs, and the step works per column, so it stands for any column whose product purity the sheet gives. I did not count it again.
- The problem texts of check_params name parameters, pairs, roles, ranges and the sheet's purity, with no number of a design. Examples: "start_pair is one of [...]", "start_goals['purity'] {value} is not the sheet's purity {purity}", "iteration_cap is a whole number in [{lo}, {hi}]".
- The stop texts ("the column has not converged, and the final half switches a converged column only: call both halves (half both), which put the column on the start pair and its goals first"; "the column holds the final pair at the sheet's purity already"; "the column stands converged on a pair that holds the purity at the sheet's goal, so the order takes no next pair") are general.
- ramp_text and pairs_text report how far a ramp got (start, steps, halvings, the step that failed, the time left, where the column stands), each from the run's own values.
- The docstring of check_params names "the rerun of NG1 (a)". A docstring does not reach the model, so I did not judge it.

Verdict: no hint found

### Reading 3, item 20. The builder's help texts and the part names in sketch2sim\optim\spec_loop\stage.py (new)

Last commit that changed it: 9e77a9d8

Read:
- HALF_LEFT_OUT (lines 1410–1413) and HALF_HELP (1436–1465);
- with_column (1496–1506);
- long_order_plan (1836–1927), with the part names it gives through OrderPlan.parts (1801–1805) and order_of_parts (1676–1699);
- RECYCLE_CAP_ROWS (1930–1932) and recycle_cap_range (1935–1945);
- reaction_help (2475–2493) and recycle_help (2496–2510);
- the lines of column_after that build `shown` (3622–3627).

I read lines 1–3745 to find them. The other functions in those lines are not named parts and were not judged.

Hint 20.1 (one column in the order of parts; layout, weak)
- Text (order_of_parts, lines 1686–1699, the part names that long_order_plan gives):
```
    bed = ["reaction"] if beds else []
    if not without and not through:
        return ["round0", *bed, "column", "open_loop"]
    return [
        "round0",
        *bed,
        "column_start",
        "open_loop",
        *(f"{step_calls.RECYCLE_PART}{uid}" for uid in without),
        *(["reaction_resize"] if beds else []),
        "column_final",
        *(f"{step_calls.RECYCLE_PART}{uid}" for uid in through),
        *(["reaction_closed"] if beds else []),
    ]
```
- Why: the builder sees these names as its parts and checkpoints. The order has one column part (short order), or one pair of them (long order), for the whole flowsheet. That fits cs4, which has one column (T-101) with one recycle loop through it (the toluene recycle) and one loop without a column (the gas recycle).
  - A drawing with a train of columns has no part for its second column.
  - The rest of the order is general: reaction first, the column started, loops without a column closed, then the column's final pair, loops through a column, and the closed reaction. It suits any reactor–separator–recycle flowsheet with any number of loops, and the reaction parts come only with a bed.
  - The hint is weak, and it is the same one-column layout as hints 1.3, 2.1, 3.1 and 14.7.3.
- General wording: one pair of column parts per column (for example column_start:<column> and column_final:<column>), each loop through a column closing after its column's final part. Or state the limit in the text that the builder gets: "this build runs one column; a drawing with more stops by name".

Looked at, not counted:
- reaction_help is general:
  - "the trials of one bed's sizing: a whole number from 1 to the row BED-TRIALS-MAX of R-S1's step_defaults.csv (left out: the row's default)";
  - for each bed: "the bed's volume, m3, above 0 (left out: the first-volume rule)", "the tube diameter, m, above 0", "the bed's pressure drop, kPa", and "a whole number from 1 to the row PFR-SEGMENTS-MAX".
  - It shows no value. The bed form is that of hint 1.1.
- recycle_help is general:
  - "the Recycle's cap: a whole number from {low} to {high} (left out: the row RECYCLE-CAP-DEFAULT)", with the range read through RECYCLE_CAP_ROWS and recycle_cap_range from the rows RECYCLE-CAP-MIN and RECYCLE-CAP-MAX of step_defaults.csv (item 9: 10 and 50);
  - one sensitivity for all, or one by name (flow, temperature, pressure, composition, enthalpy, vapour_fraction), "a number above 0".
- HALF_HELP and HALF_LEFT_OUT describe the halves of step column (start, final with the ramp of the purity goal, both) in general words. They name the stops RAMP_NO_START, RAMP_STOPPED and FINAL_ON_UNCONVERGED of column_step.py (item 19). column_after's `shown` is flat_help (item 19) with these texts under "half". with_column only merges two step tables.
- Seen in passing, not judged (outside the named parts): column_after's refusal text "final_pair holds purity in part {part}: from column_final on the column ends on the pair that holds the product's purity" has the phrase "the product's purity" of hint 2.1. web_step (line 3040) gives web_values the context {"components": the case's component order}.

Verdict: 1 hint (20.1, weak)

### Reading 3, item 22. sketch2sim\optim\agents\instructions\basis_cards.md (new)

Last commit that changed it: 40cc17c1

Read whole (9 lines).

Hint 22.1 (one column; layout, weak)
- Text: "The cards were looked up only for those of the property package, the column's number of stages and its feed stage that you are asked to choose here." With: "Where the schema has them, `package.cards` and `column.cards` list the card_ids that the choice rests on, each once, and are empty when it rests on none."
- Why: the advice speaks of one column ("the column's number of stages", `column.cards`), as cs4 has one (T-101). A drawing with two columns has no place for the second column's cards. This is the same layout as hint 3.1 ("the column's stages and feed stage" in reviewer.md) and hint 14.7.3. It is weak because it steers no number.
- General wording: "The cards were looked up only for the property package and for the number of stages and the feed stage of each column that you are asked to choose here." And "`package.cards` and each column's `cards` list ...".

Looked at, not counted: the rest is general and steers away from a case's numbers:
- "A card is no value of this case: it names no flowsheet, and the user's sheet, the flowsheet, the lists and the range given come first";
- "A rule given relative to another quantity (a multiple of a minimum, for example) gives no number by itself";
- "no answer is refused for the cards that it names or leaves out".

Verdict: 1 hint (22.1, weak)

### Reading 3, item 23. sketch2sim\optim\agents\instructions\reviewer_cards.md (new)

Last commit that changed it: 2bcd65b7

Read whole (10 lines).

Looked at, not counted: the text speaks of "the kinds of unit that this case holds", "a check id or a name of the inputs" and the cards' own numbers ("The numbers of the cards shown count as numbers of the inputs: a remark may repeat them, in the card's unit"). It names no unit, column, layout or number, and it keeps the cards apart from the case ("A card is no value of this case: it names no flowsheet").

Verdict: no hint found

### Reading 3, item 24. sketch2sim\optim\agents\instructions\a1_cards.md (new)

Last commit that changed it: fc5a8968

Read whole (10 lines).

Looked at, not counted: the advice on ranges is general:
- "Use a card where its rule bears on a range, and leave it where it does not";
- "A rule given relative to another quantity gives no number by itself";
- "a card of the block is no handbook row".

It names no unit kind, slot, number or order that lands on cs4.

Verdict: no hint found

### Reading 3, item 25. The code that writes a card block, in sketch2sim\optim\agents\handbook.py (new)

Last commit that changed it: 1fc06ed8

Read:
- PROMPT_FIELDS (line 139);
- BLOCK_HEADING (447–450), RELATED_HEADING (452–455) and BLOCK_END (458);
- Card.as_prompt (503–505);
- render_block (605–617) and block_without (620–630);
- the line of assemble that sets the block (791, `block=render_block(cards),`).

I read lines 1–999 in parts to find them. That part also took in STAND_IN_CARDS (lines 945–971), which the brief says not to read: I came on it before I knew where it lay. I did not judge it, and I stopped reading the file there, so FIXTURE_CARDS was not read.

Looked at, not counted:
- The headings steer the model away from treating a card as a value of the case:
  - "Handbook cards (DEFAULT handbook rules: general rules of design in plain words, each named by its card_id; a card is no value of this case):";
  - "Related handbook cards, for context only (DEFAULT handbook rules: ...; a card is no value of this case):";
  - "End of the handbook cards."
- The block shows one JSON object per card with only the nine fields of PROMPT_FIELDS (card_id, unit_kind, topic, text, quantity, unit, low, high, typical), never the source, locator or marker.
- Nothing in these lines names a unit, a process or a number. The cards' own content is item 21.

Verdict: no hint found

### Reading 3, item 26. sketch2sim\optim\agents\_harness.py (new)

Last commit that changed it: ac3370a8

Read:
- MAX_TRIES (line 112);
- cards_field (828–839);
- with_card_lines (868–872) and with_card_lines_where_read (875–884);
- _feedback (1036–1051);
- the lines that assemble the feedback and the problems that it lists: run_agent's lines 1223–1241 and 1285–1287, _check (1314–1334), and the problem texts of schema_problems (508–544), which _check puts in.

I read lines 1–1346 in parts to find them. The other parts of those lines (the pin, the strict check of a schema, the retrieval of cards, the waits after a connection error, the call records) are not named in the brief and were not judged.

Looked at, not counted:
- _feedback's own text is general. It goes after the user message of the next try:
  - "--- Your previous answer (try {attempt} of {MAX_TRIES}) was not accepted. ---";
  - after a deadline: "No answer arrived within {deadline_s:g} s. Answer directly and briefly.";
  - after a failed call: "The call failed before an answer arrived ({problems}).";
  - after a setting that the model layer dropped: "The call did not keep the pinned settings; answer again in the same form.";
  - otherwise: "The checks in code found these problems:", one line "- {problem}" for each, then "Your previous answer was:" and the answer, cut at _MAX_ECHO (20000 characters);
  - last: "Answer again with one JSON object that follows the schema and fixes every problem above."
  - The only advice is to answer briefly after a deadline and to fix the problems listed. It names no unit, value or process.
- MAX_TRIES = 3 shows only as "try n of 3".
- deadline_s is the agent's own deadline in seconds (settings_for, from the agent's pin entry in this file). A call's time is no value of a design, so its values were not looked up.
- The problems listed are the agent's own check texts (item 14, for the agents on the list) or the harness's structural ones:
  - _check: "the answer is not valid JSON ({error})", "the answer must be one JSON object, not {type}", "the check in code failed: {class}: {error}";
  - schema_problems: "missing key {key}", "key {key} is not in the schema", "{value} is not one of {enum}", "expected {types}, got {type}", "matches none of the allowed forms";
  - run_agent: "no answer within {deadline} s", "{error class}: {error}", "the model layer returned {class}, not an LLMResult", "stripped by the model layer: {params}".
  - None names a bound or a value of a process. The enum in "is not one of" is the agent's own schema (item 14).
- After a connection error with a schedule of waits, the next try sends the same message again, with no feedback (lines 1285–1287).
- with_card_lines puts the card lines of the agent's own file (basis_cards.md, reviewer_cards.md or a1_cards.md: items 22–24) after the system prompt and a blank line. with_card_lines_where_read gives the system prompt alone when that file cannot be read. Neither adds a text of its own.
- cards_field is the schema of the answer's field cards: {"type": "array", "items": {"type": "string", "enum": the ids shown}}, with no description, and no field when no card is shown. It adds only the card ids shown.

Verdict: no hint found

### Reading 3, item 27. sketch2sim\optim\engine\config.py (new)

Last commit that changed it: 5162cde9

Read:
- KEEP_DEFAULT (line 58), E4_OFFER (62), NO_MU_RULE (68) and LOG_RATIO (71);
- default_e4 (342–374) and its rule texts, with NO_METRIC_RULE (65), which it puts in.

I read lines 1–459 in parts to find them. The other texts of those lines (the module docstring, the settings, the texts of the four phases of optimizer_config.json) are not named in the brief and were not judged.

Looked at, not counted:
- KEEP_DEFAULT = 6: the default keeps the 6 highest normalized mu*, and every candidate when there are 6 or fewer. Its docstring says that every worked count of the approved texts keeps 6. It is a setting of the screening method, the same for any drawing, not a value of a process design; it does not land on cs4.
- E4_OFFER = 8: "E4 may keep 6, 7 or 8 of the default's ranked first 8" (docstring). The same kind of count.
- LOG_RATIO = 10.0: a kept variable is log-scaled when lower > 0 and upper >= 10 × lower, a span of one decade. General.
- The rule texts of default_e4 are general:
  - "phase 0 empty (harness): every searched candidate kept";
  - NO_METRIC_RULE: "no usable metric: nothing screened out";
  - "d <= 6: every searched candidate kept" and "the 6 highest normalized mu*";
  - "fewer than half of its r effects: kept";
  - NO_MU_RULE: "no mu* on any usable metric: kept, the evidence cannot screen it out".
  - They name no variable, unit or process. The variables are the case's own searched candidates, ranked by the screening's scores, ties by their order.

Verdict: no hint found

### Reading 3, item 28. sketch2sim\optim\completion.py (new)

Last commit that changed it: c3d4ac7a

Read:
- the class Member (1486–1494);
- CLOSED_LIST (1500–1527), with ADDED_OUTLET (1497), which it puts in.

I read lines 1–1717 in parts to find them. The rest of those lines (the IR graph, the names read back, the preflight checks, the component sets, the invariants, and the build functions that CLOSED_LIST holds as callables) is not named in the brief and was not judged.

Hint 28.1 (the reactor form: two beds around a cold shot)
- Text: `Member("conversion_reactor_as_two_beds", "conversionreactorop", ("pfreactorop", "mixerop", "pfreactorop"), ("bed_1", "quench_mixer", "bed_2"), _conversion_reactor_as_two_beds)`
- Why: this is the only member that splits a reactor into beds, and it is cs4's R-101 as drawn: one conversion reactor with two feeds (the heated feed and the cold recycle gas), rendered as two adiabatic beds with the cold shot mixed in between. It has exactly two beds and one quench mixer.
  - A drawing whose reactor has three beds, an interbed cooler, or a cold shot at the inlet has no member. One whose reactor has two feeds is steered to cs4's form.
  - This is the same form as hints 1.1 and 14.7.1.
- General wording: a member for n adiabatic beds (n taken from the drawing or the basis), with, between two beds, either a quench mixer for each side feed or an interbed exchanger. Or state the limit in the text: "this build splits a reactor only into two beds around one cold shot; another reactor stops by name".

Looked at, not counted:
- Member holds an id, the type it replaces, the types it puts in, the roles of the new objects and the callable that plans it. General.
- "fired_heater_as_heater" (dynamicfiredheaterop -> heaterop, role heater): cs4 has a fired heater (H-101), but a fired feed heater is common to many designs, and the member takes any furnace's process side. General.
- "conversion_reactor_as_pfr" (conversionreactorop -> pfreactorop, role pfr): one PFR for one reactor. General.
- ADDED_OUTLET, "added_outlet" (no types, no roles): the outlet that D0 adds to a vessel or reactor drawn with only one of its two phase outlets. General.
- Seen in passing, not judged (docstrings outside the named parts; they do not reach the model):
  - NAME_RULES's docstring names "cs4's IR stream Fuel Gas, S16";
  - name_map's docstring names "cs4's E-R-101 Reactor among R-101's feeds";
  - _fired_heater_as_heater's docstring names "on cs4 the burner mixer, with Fuel gas and Air";
  - component_key's docstring names Biphenyl, one of cs4's species, and cs8's CO₂.

Verdict: 1 hint (28.1)

### Reading 3, item 29. sketch2sim\optim\spec_loop\case.py (new)

Last commit that changed it: 8fac9dab

Read:
- _derived (360–373);
- the texts passed to it as how, with the words they put in: in answers_by_slot (562–568 and 578–584, with the words at 507–508 and 554–556), in relate_condenser (671–677) and in derive_drops (760–766 and 780–786).

I read the whole file (804 lines) in parts to find them. The rest (the module docstring, the mapping of answers to slots, the named stops and their questions) is not named in the brief and was not judged.

Looked at, not counted:
- _derived makes an entry {id, quantity, location {kind: unit, label}, value, unit: kPa, derived: how}, absolute for a pressure. It adds no text of its own.
- The how texts are arithmetic on the answers' ids, with the unit's words:
  - the column's top pressure: "{id} (the reflux drum {drum}) + {drop id}" or "{id} (the condenser of {column}) + {drop id}". The drop is the one answered at part condenser, else the DEFAULT row CONDENSER-DP (answers_by_slot's fallback: ("CONDENSER-DP", 0.0));
  - the column's bottom pressure: "{top id} + {column drop id}";
  - the condenser's drop: "{top id} (the top of {column}) minus {id} (the reflux drum {drum})", or the same with "(the condenser of {column})";
  - a heater's, cooler's or flash drum's drop: "{ids in} minus {ids out}". A pressure carried through an unanswered flash drum upstream adds the row id VESSEL-DP (its DEFAULT drop).
- Each is a general relation: top = the pressure after the condenser + the condenser's drop; bottom = top + the column's drop; a drop = the pressure in minus the pressure out. They fit any column with a condenser and a reflux drum, and any exchanger or drum. None names a unit of cs4 or a value.
- Seen in passing, not judged (code, not a text): CaseObjects holds one column, and case_from_d0 keeps the first column of D0's record (line 285, `break`). This is the one-column layout of hints 1.3, 2.1, 3.1, 14.7.3, 20.1 and 22.1, but it reaches the model as no text of this file.

Verdict: no hint found

### Reading 3, item 30. sketch2sim\optim\spec_loop\step_calls.py (new)

Last commit that changed it: 9e77a9d8

Read:
- REACTION_PARTS (56–63);
- STAGE_KEYS_REFUSED_TEXT (105–108).

I read lines 1–250 to find them. The rest of those lines (the module docstring, the other codes and keys, round 0's seed and the closing order) is not named in the brief and was not judged.

Looked at, not counted:
- REACTION_PARTS: {"reaction": ("build", None), "reaction_resize": ("closed_loop", 1), "reaction_closed": ("closed_loop", None)}. Its docstring says that None in mode closed_loop means the row BED-PASSES-MAX of step_defaults.csv (item 9) caps the passes.
  - The three parts are general: build the reactor, resize it once inside the loop, then close it. They suit any reactor with a recycle. They name no number of beds, no quench and no form.
- STAGE_KEYS_REFUSED_TEXT: "the stage's own keys of this call were refused by the step's check (see the step file)". General.

Verdict: no hint found

### Reading 3, item 31. sketch2sim\optim\reaction_step.py (new)

Last commit that changed it: a49dbdc0

Read:
- SHORT_OF_BAND (319–320) and SEARCH_ENDS (339–341), with the names they put in (USED_UP, NO_BASE and FIRST_BASE_ABSENT at 234–236, VOLUME_CAP 240, EXIT_LEVELLED 245, PAST_LIMIT_BOUND 256, CONVERTED_AT_START 280, LOOP_BOUND 287, LOOP_FELL 300, HELD_SHORT 307);
- the problem texts of check_params (942–1040), with those it puts in from the same file: the row readers _budget_min, _passes_cap, _pass_time_margin, _volume_ratio, _trace, _first_step and _halvings (721–833), _guard_problems (1043–1092), and build_law, frequency_factor, activation_energy and _dimensions (480–638); and the constants they name (MODES, PARAM_KEYS, CLOSED_LOOP_KEYS, BED_KEYS, GAS_REGIMES, RATE_VOLUMES, NO_BED, PASS_TIME_MIN = 3.0, HALVINGS_MAX = 29).

I read lines 1–1097 in parts to find them. The module docstring and the docstrings of the names are long accounts of the sizing rules; they are not named in the brief and were not judged.

Looked at, not counted:
- SEARCH_ENDS: "in_band", "trial_budget_used", "two_steps_no_closer", "unknown_twice", "unknown_at_start", "no_limit", "used_up_by_an_earlier_bed", "no_base_component_reaches_the_reactor", "first_base_component_absent", "volume_cap", "exit_levelled", "past_limit_bound", "converted_at_start", "loop_bound", "loop_fell", "held_short". Names of how a bed's sizing by trial ended. They hold no number and no form.
- SHORT_OF_BAND: "base_component_converted", "exit_no_closer", "exit_levelling_off", "used_up_by_an_earlier_bed", "conversion_levelling_off", "short_at_full_conversion". Why a bed met short of its exit-temperature band cannot come closer. General to an adiabatic bed sized towards a temperature limit; the limit is the user sheet's, not a number of the code.
  - "used_up_by_an_earlier_bed" needs a reactor of more than one bed. The only such form is the two-bed form of hint 28.1, but the end itself is general to any multi-bed reactor.
- The problem texts of check_params are general:
  - the mode, the object and its keys: "params: unknown key ..." with " (mode closed_loop keeps each bed's geometry; beds are given in mode build)", "max_passes: only mode closed_loop sizes in passes", "max_passes: ... is not a whole number from 1 to {cap} (row BED-PASSES-MAX)";
  - the rows of step_defaults.csv (item 9): "is not a whole number from 1 to the row BED-TRIALS-MAX", "is not a number of at least 3 (rule 24)", "is not a number above 1" (BED-VOLUME-MAX-RATIO), "is not a mole fraction from 0 up to 1" (BED-BASE-TRACE), "is not a number above 0 and at most 1" (BED-FIRST-STEP-DOUBLINGS), "is not a whole number from 0 to 29" (BED-LOOP-HALVINGS-MAX);
  - the beds: "no_plug_flow_bed: the D0 record holds no plug-flow bed of a reactor (met is never true for an empty list of beds)", "beds.{name}: not a plug-flow bed of the D0 record", "{where}: a whole number from 1 to {PFR-SEGMENTS-MAX}", "{where}: below 0", "{where}: not above 0", "trial_budget: a whole number from 1 to {BED-TRIALS-MAX}";
  - the caller's keys (_guard_problems): "loop_guard: not true or false", "{where}: not a number from 2**-H to 1 (H the row BED-LOOP-HALVINGS-MAX)", "{where}.short_of_band: not None and not one of {SHORT_OF_BAND}", and the like;
  - the reactions (build_law and the unit rules): "{name}: the step builds kinetic reactions only", "{name}: regime {regime}: is the reaction in the gas phase?", "{name}: rate per {basis}: no rule yet (the step takes a law per bed or reactor volume)", "{name}: the set {id} must hold one frequency factor and one activation term in K or an energy per amount (found ...): which constant is which, in which unit?", "k0's unit {unit} fits neither the concentration nor the partial-pressure basis for an order sum of {n}: which basis and unit does the source give?", "the activation term's unit {unit}: no rule converts it", "{name}: species {missing} are not in the D0 record's components".
  - The step takes only kinetic gas-phase reactions (GAS_REGIMES: homogeneous_gas, heterogeneous_catalytic). That fits cs4's gas-phase dealkylation, but a gas-phase kinetic PFR is a common class of reactor, and the text states the limit as a question about the sheet, which the builder cannot change. No bound in these texts lands on a cs4 value; the numbers shown are the rows of item 9.

Verdict: no hint found

### Reading 3, item 32. sketch2sim\optim\recycle_step.py (new)

Last commit that changed it: 6869499e

Read: the problem texts of check_params (243–304), with those it puts in from the same file: _estimate_problems (221–240), _seed_fraction (409–416), _default_cap (419–429) and _pass_rows (432–448), and the constants they name (MODES, SEED_KEYS, CLOSE_KEYS, ESTIMATE_KEYS, COMPOSITION_SUM_TOL = 1e-6, COLD_SEED, SENSITIVITIES' keys, MARGIN_MIN = 3.0).

I read lines 1–629 in parts to find them. The rest of those lines (the module docstring, the loop test, the calls, the deadline of a release, the cold seed) is not named in the brief and was not judged.

Looked at, not counted: the problem texts are general.
- The mode and the object: "mode {mode} is not one of ('seed', 'close')", "params: not an object", "params: unknown key {k}", "the D0 record holds no Recycle with an estimate stream", "params.recycle: {value} is not a Recycle of the D0 record".
- An estimate (mode seed): "{where}: neither the answer 'cold_seed' nor an object with at least one of ('T_C', 'P_kPa', 'molar_flow_kgmole_h', 'composition')"; "{where}.T_C: {v} is not a finite number above absolute zero" (above -273.15); "P_kPa ... above 0"; "molar_flow_kgmole_h ... not below 0"; "{where}.composition: not an object of component fractions", "{c} is not a component of the case", "{c}: {v} is not a fraction", "the fractions sum to {sum}, not 1".
- The cap and the rows (mode close): "params.max_iterations: {cap} is not a whole number from {low} to {high}" (the rows RECYCLE-CAP-MIN and RECYCLE-CAP-MAX of item 9: 10 and 50); the row RECYCLE-CAP-DEFAULT "is not a whole number from {low} to {high}"; RECYCLE-SEED-FRACTION "is not a fraction above 0"; RECYCLE-PASS-S "is not a number of seconds above 0"; RECYCLE-PASS-MARGIN "is not a number of at least 3 (rule 24)".
- The sensitivities: "params.sensitivity: unknown key {k}" and "params.sensitivity.{k}: {v} is not a finite number above 0".
- No bound lands on cs4's recycle: the physical bounds are those of any stream, and the cap's range is item 9's.

Verdict: no hint found

### Reading 3, item 33. sketch2sim\optim\spec_loop\proposals.py (new)

Last commit that changed it: 48a12e38

Read: SOURCES (23–38) and the problem texts of check_proposal (110–188), with _range_problems (80–107), which it puts in, and FRACTION_TOLERANCE = 1e-6. The file is short (196 lines); I read it whole to find them.

Looked at, not counted:
- SOURCES: "drawing", "answer", "DEFAULT", "rule", "llm", "repair", "web", "user_added". The closed list of origins. General.
- The problem texts of check_proposal are general:
  - the member: "{kind}.{member} ({access}) is not the slot's {kind}.{member} ({access})", "{kind}.{member} waits for probe {pending}", and the registry's own text for a member not verified;
  - the unit and the source: "unit {unit} is not the slot's {unit}", "source {source} is not one of {SOURCES}";
  - a DEFAULT: "DEFAULT {ref} is no row of defaults.csv", "DEFAULT {ref} writes no value (rule {rule})", "DEFAULT {ref} is {value}, not {value}", "slot {name} takes DEFAULT {default} (or by service ...), not {ref}";
  - the reference: "the proposal names no reference (answer id, defaults row or call id)", "an llm value's reference is the call id of its model call, and this write names no model call (its reference is {ref})", "an llm value's reference is its call id {id}, set by the code, not {ref}";
  - the range (_range_problems): "condenser type code {value} is not 0 or 1", "{slot} must be a list of numbers", "{slot} item {v} lies outside [0, 1]", "{slot} sums to {sum}, not 1", "value {value} is not a finite number", "value {value} lies outside the physical range [{lo}, {hi}] of {slot}".
  - The bounds shown are the slot's own range (templates.py, item 18: T_RANGE, P_RANGE, DP_RANGE, wide) and the rows of defaults.csv (item 8). No bound of this file lands on a cs4 value.

Verdict: no hint found

### Reading 3, item 34. sketch2sim\optim\spec_loop\writer.py (new)

Last commit that changed it: 9e77a9d8

Read: the problem texts of Door.problems (472–512), with those of _tee_order (514–575), which it puts in. check_proposal's texts, which it also puts in, are item 33.

I read lines 1–578 in parts to find them. The rest of those lines (the held writes, the settle poll, the door's set-up) is not named in the brief and was not judged.

Looked at, not counted: the problem texts are general.
- "origin web is refused in a closed-book run".
- A value with no slot: "{kind}.{member}: no template slot; only a code action of source repair is written without one", "source {source} is not one of {SOURCES}", "the proposal names no reference", "{kind}.{member} ({access}) is not verified in the registry".
- A tee's split (_tee_order): "tee {name}: unit_operation.AttachedProducts.Names (get) is not verified in the registry, so the order of its products is not read before SplitsValue"; "tee {name}: its products could not be read before SplitsValue ({error}), so the order of its fractions is not known"; "tee {name}: SplitsValue takes its fractions in the order of the tee's products in the open case, [...], and this value was given in the order of D0's record, [...]; while the two orders differ the door writes no split on this tee, whatever the order of the value".
- No bound, value or unit of a process. The tee check holds for any splitter.

Verdict: no hint found

### Reading 3, item 35. sketch2sim\optim\web_wrapper.py (new)

Last commit that changed it: de0550ba

Read: SEARCH_PROMPT (204–207) and the lines that assemble the search call, search_request (860–875), with SEARCH_MAX_OUTPUT_TOKENS, SOURCES_INCLUDE and SEARCH_EFFORT, which it puts in.

I read lines 1–220 and 760–1033 to find them. The rest of those lines (the module docstring, the log, the block list, the fetch) is not named in the brief and was not judged. Lines 221–759 were not read.

Looked at, not counted:
- SEARCH_PROMPT: "Search the web for the query below. Then list the pages that you found, one per line, each with its address and its title.\n\nQuery: {query}". It carries no process knowledge: no process, species, unit, value or source.
- search_request sends that text as the whole input, with the endpoint's web-search tool and no other, an output cap of 8000 tokens, no stored response, the sources asked for, and the effort "low" for a reasoning model. No system text is added.
- The only thing put in is the query, which the builder's web values step writes (items 11 and 13).

Confirmed: SEARCH_PROMPT carries no process knowledge.

Verdict: no hint found

### Reading 3, item 36. sketch2sim\optim\agents\live_check.py (new)

Last commit that changed it: 9bc5f3a8

Read: SMOKE_SYSTEM (81–84) and SMOKE_USER (85–88).

I read lines 1–200 to find them. SMOKE_SCHEMA (62–80) and check_smoke (92–103) stand beside them and were seen; the rest (the module docstring, the answered model, the live checks) is not named in the brief and was not judged.

Looked at, not counted:
- SMOKE_SYSTEM: "You are the test of a structured-output harness. Answer with one JSON object that follows the schema exactly."
- SMOKE_USER: 'Set "status" to "ok". Set "sum" to the sum of 2 and 3. Set "half" to null. Set "items" to two entries in this order: name "a" with value 1, then name "b" with value 2.'
- Both carry no process knowledge: no process, unit, species or value of a design. SMOKE_SCHEMA (status, sum, half, items with name and value) has no description, and check_smoke's texts only repeat the task.

Confirmed: SMOKE_SYSTEM and SMOKE_USER carry no process knowledge.

Verdict: no hint found

### Reading 3, item 37. tools\sprint\endpoint_check.py (new)

Last commit that changed it: 9fd113ea

Read: INSTRUCTIONS (84–87), PROMPT (88–94) and FUNCTION_DESCRIPTION (95), with FUNCTION_NAME (79), which PROMPT puts in, and the descriptions of FUNCTION_PARAMETERS (96–104), which go with the function.

I read lines 1–200 to find them. The rest of those lines (the module docstring, the run folder, the redaction) is not named in the brief and was not judged.

Looked at, not counted:
- INSTRUCTIONS: "You are taking part in a check of the tools that this endpoint offers. Follow the user's steps exactly and keep the answer short."
- PROMPT: "Step 1: if you have a web search tool, use it to find the page of the official Python documentation that describes the standard-library module json. Step 2: call the function report_page with the title and the address of that page. If you have no web search tool, call the function with the title and the address that you know for that page. Do not answer in plain text."
- FUNCTION_DESCRIPTION: "Report one web page: its title and its address." The parameters: "the title of the page", "the address of the page".
- None carries process knowledge: the task is a page of Python's documentation, with no process, unit, species or value.

Confirmed: INSTRUCTIONS, PROMPT and FUNCTION_DESCRIPTION carry no process knowledge.

Verdict: no hint found

### Reading 3, item 38. The fork's own agents, sketch2sim\agents\ (new; for verdicts only)

Frozen fork code: hints would be listed with no wording. In each file I read the prompt texts (the system prompt, the template of the user message, the descriptions of the answer schema) and the lines that assemble them. The files are short, and I read each whole to find them; the other lines (graph set-up, output checks, splicing into the template) were not judged, except the check texts that the fixer sends back to the model.

#### 38.1 sketch2sim\agents\descriptor_agent.py

Last commit that changed it: a31976a8

Read: DESCRIPTOR_SYSTEM_PROMPT (16–19), _build_prompt (48–73), describe_image and run_descriptor (76–91).

Looked at, not counted: the rules for reading a drawing are general:
- "Labels pointing at the inside of a vessel (coalescer section, catalyst bed, demister) describe internals, not separate equipment";
- "A storage tank or feed drum at the start of the process, drawn with only an outlet, is fed by the process feed; say so. This never applies to reflux drums, accumulators or knock-out drums downstream of a condenser or separator";
- "Mention flue gas from fired heaters and water drawn from condensers as streams";
- "Labels starting with Q (Q-trim, Q-101, Qcond) are heat duties, not streams";
- "When a line joins another line before a unit, say which unit the combined stream enters"; "Quote tray or stage numbers written on columns".
- cs4 has a fired heater (H-101) and a reflux drum (V-104), but both are common to many drawings, and the rules name no unit, number or layout of cs4. cs4 has no water draw and no Q labels.

Verdict: no hint found

#### 38.2 sketch2sim\agents\extractor_agent.py

Last commit that changed it: a31976a8

Read: EXTRACTION_JSON_SCHEMA (23–100, no descriptions), EXTRACTOR_SYSTEM_PROMPT (102–124), _IMAGE_NOTE (126–130) and run_extractor (142–162).

Looked at, not counted: the same general rules as 38.1, in the form of the IR (feed, intermediate and product streams; connect_point overhead, bottom, side or unknown; "stage: the tray/stage number where a stream enters or leaves a column when the drawing states it; otherwise null"; 'If a stream has a number, use "S" plus the number'; "Flue gas leaving a fired heater and water drawn from a column condenser are material product streams"). The image note: "The diagram is the primary source of truth". Nothing lands on cs4.

Verdict: no hint found

#### 38.3 sketch2sim\agents\basis_agent.py

Last commit that changed it: 970f7e69

Read: _system_prompt (193–214), _user_prompt (217–230), _build_knowledge_base (100–119), _extract_materials and _clean_name (56–97, which give the feed materials), _basis_part (233–236) and generate_basis_script (239–264).

Looked at, not counted:
- The package rule: '"PengRob" for Peng-Robinson, the default for hydrocarbon and oil & gas processes; otherwise "SRK", "NRTL", "UNIQUAC", "Wilson", "Antoine", "ASME Steam", "Amine Pkg", "Sour PR", "Chao Seader", "Grayson Streed"'. A general handbook rule that fits many designs, cs4 among them; no hint by the brief's rule.
- "If KB says 'No matches found.' then replace that material with: components.extend(["Water"])". A general fallback; not cs4's.
- The rest is the form of Steps 1–3 and the user message (process description, feed materials, KB, template). No unit, number or layout.

Verdict: no hint found

#### 38.4 sketch2sim\agents\configuration_agent.py

Last commit that changed it: 970f7e69

Read: _build_system_prompt (92–123), _build_user_prompt (126–147) and generate_configuration_script (262–282).

Looked at, not counted: the prompt asks to connect the streams exactly as units_unit_view lists them, with skip(...) where a unit has no free port, and one connect_energy line for a reactor ("instruction block, section 4.4"). General. The instruction block that the user message carries is the files that the caller passes; configuration_instructions_simple_v5.txt is item 15 (4 hints), judged there.

Verdict: no hint found

#### 38.5 sketch2sim\agents\instantiation_agent.py

Last commit that changed it: 3d499c0d

Read: _build_system_prompt (143–158), _build_user_prompt (161–176) and generate_instantiation_script (190–210).

Looked at, not counted: the prompt asks to fill Steps 4–5 with the units and streams of STRUCTURED_JSON, "Use only valid HYSYS COM types listed in the instruction block". General. The instruction block is the files that the caller passes; instantiation_instructions_simple_v5.txt is item 16 (2 hints), judged there.

Verdict: no hint found

#### 38.6 sketch2sim\agents\fixer_agent.py

Last commit that changed it: 970f7e69

Read: FIXER_SYSTEM_PROMPT (22–46), _build_fixer_prompt (138–170), _call_fixer_llm and fix_code_text (186–224), the re-ask in fix_code_file (241–280), and the problem texts of validate_fixed_script (71–135) that the re-ask sends back.

Looked at, not counted: the prompt and the re-ask are general ("Fix only the issues explicitly listed in the validator issues report", "Never replace a column connection by skip()", "a column must stay a column", "Steps 4-6 may only call the helpers", the markers). The instruction texts it carries are those of items 15 and 16.

Verdict: no hint found

#### 38.7 sketch2sim\agents\description_validator_agent.py

Last commit that changed it: 3d499c0d

Read: DESCRIPTION_VALIDATOR_SYSTEM_PROMPT (23–56) and run_description_validator (103–114).

Looked at, not counted: the checks are general ("repetition loops", "nonsense or self-contradictions", "confusing units, such as using kW like a flowrate or kmol/hr like a heat duty"), with no unit, number or layout of a case.

Verdict: no hint found

Verdict for item 38: no hint found in any of the seven files.

### Reading 3, item 39. sketch2sim\RAG\mixture_recipes.txt (new; for verdicts only)

Last commit that changed it: 3d499c0d

Read whole (136 lines, 11 recipes).

Looked at, not counted: the recipes are generic mixtures, each with HYSYS components and fractions:
- Crude Oil (heptane, hexane, pentanes, butane, toluene 0.07, benzene 0.03);
- Jet Fuel (alias "Jet fuel feed"), Fuel Oil, Diesel Blend and Naphtha (n-pentane, n-hexane, n-heptane and toluene, 0.25 each);
- Demulsifier Agent, Caustic Solution (aliases "Fresh caustic batch", "Caustic batch"; water 0.90, NaOH 0.10) and Sour Water;
- Natural Gas (Sweet) and Natural Gas (Sour);
- Compressed air (alias "Air"; nitrogen 0.79, oxygen 0.21).

None is a cs4 feed: cs4's feeds are toluene and hydrogen with some methane, which need no recipe. cs4's drawing has combustion air to its fired heater, which the alias "Air" would match, but air is a feed of many designs and the recipe is the standard composition. The toluene and benzene in Crude Oil and Naphtha are generic fractions, not cs4's.

Verdict: no hint found

### Reading 3, item 40. sketch2sim\instructions\hysys_template_base.py (new; for verdicts only)

Last commit that changed it: a31976a8

Read whole (843 lines). The basis agent gets Steps 1–3 (up to the Step 3b marker), and the instantiation, configuration and fixer agents get the whole script as their current script (item 38), so every line, comments and docstrings included, reaches a model.

Hint 40.1 (a cs4 unit tag in an example; weak)
- Text: `units = {}  # Instantiation Agent must fill, for example: add_unit("P-101", "Feed Pump", TYPES["pump"])`
- Why: P-101 is cs4's tag, and cs4's P-101 is its (toluene) feed pump, so the example's tag and role are cs4's. It is weak: in Turton's numbering P-101 is the first pump of any unit-100 drawing, often a feed pump, and the stream example beside it, `add_stream("S1", "Crude oil")`, is not cs4's. A string search on cs4's tags finds it.

Looked at, not counted:
- Step 2: `property_package = "FILL_PROPERTY_PACKAGE"  # Basis Agent must fill, e.g. "PengRob"`. Peng-Robinson is the common choice for hydrocarbons, a general rule (as in 38.3).
- The helpers: TYPES, COLUMN_TEMPLATES, PORTS and the column product members are HYSYS's type strings and port members, general.
- SKIP_REASONS: "single-port unit, no free port", "no free vessel port", "single burner feed". The last fits a fired heater drawn with both fuel and air into its one burner feed, as cs4's H-101 is drawn, but that is common to drawn furnaces.
- The defaults in code: a feed with no stage goes to the middle stage (n_stages // 2); side draws go to stages 2, 4, 6 and 8 "on the default 10-stage tower"; a stream name with gas, vapour, vent, off-gas or purge is drawn as vapour, and one with water, aqueous, brine or sour as water. General.
- ensure_property_package treats "pengrob", "pr" and "pengrobinson" as one name. General.
- The comment of the helper block cites docs/HYSYS_COM_FACTS.md (listed under "Not read" for items 15 and 16).

Verdict: 1 hint (40.1, weak)

### Reading 3, item 21. sketch2sim\optim\agents\handbook_cards.csv (new)

Last commit that changed it: 9cd9f123

Read in the nine parts of lines that the brief sets. The model sees only card_id, unit_kind, topic, text, quantity, unit, low, high and typical, so only those are judged, not source, locator or marker. A card that repeats a row of item 10 is judged again here, on this file's own text.

#### Item 21, part 1 (lines 1–100): VL-01 to HX-28

Line 1 is the header. Lines 2–100 hold 99 cards, the first VL-01 and the last HX-28, as the brief gives. All are Turton et al. (2012), Tables 11.8 to 11.18 (adapted from Walas 1988).

Hint 21.1 (TW-05; general citation that lands on cs4's value; low weight; as 10.1)
- Card: TW-05 (column, top_pressure): "Each tray of a tray column costs a pressure drop of roughly 0.007 bar (0.7 kPa), about 7.6 cm of water." (pressure_drop_per_tray, kPa, typical 0.7)
- Why: as in 10.1, the one typical value is exactly cs4's column as recalled: about 0.3 bar from the top (about 2.5 bar) to the bottom (about 2.8 bar) of T-101 over 42 trays, 0.0071 bar a tray. As one fixed value it fits a moderate-pressure sieve-tray column like T-101 better than a vacuum column or a packed column. The weight is low: cs4 was itself designed with this handbook rule.
- General wording: "Each tray of a tray column costs a pressure drop of about 0.3 to 1.0 kPa, less under vacuum or with packing; the handbook's typical value is 0.7 kPa.", with low 0.3, high 1.0 and typical 0.7.

Looked at, not counted:
- HX-07 (cooling water in at 30 °C), UT-02 (steam at 10 barg, 186 °C) and UT-04 (steam at 41.3 barg, 252 °C) land on cs4's utilities, as in item 10. But 30 °C lies inside UT-05's supply range (27 to 32 °C), and the steam cards list all four standard levels with no choice among them.
- UT-10 (fused salts as heat-transfer fluid below 600 °C) has the number of cs4's reactor feed temperature (600 °C), but it is the limit of another heating medium. Noted, not counted, as in item 10.
- HX-01 and HX-02 (20 to 62 kPa) and HX-03 (10 kPa in boiling service) are the handbook's rule 5 as written. cs4's E-102 drops about 0.1 bar (hint 8.1), but E-102 condenses, and these cards give a cooler 20 to 62 kPa, so they do not carry cs4's value to a cooler.
- HX-24 (a double-pipe exchanger for a duty of 9.3 to 18.6 m2) holds cs4's two double-pipe exchangers (E-103 about 11 m2, E-105 about 12 m2, as recalled). But it is the handbook's own range, and it sets no simulated value.
- TW-17 (reflux drum holdup), TW-24 (tray spacing 0.5 to 0.6 m), TW-29 (sieve-tray hole area 10 %), TW-34 (weirs 5 cm) and TW-35 are general sizing rules that fit T-101's sieve trays as they fit most columns. TW-32 ("valve trays usually beat sieve trays") steers away from cs4's sieve trays, if at all.
- TW-01 (condensing at 38 to 50 °C with cooling water) does not land on cs4 (benzene condenses at about 112 °C at 2.5 bar).
- TW-02, TW-03 and TW-04 are relative rules that give each drawing its own value. TW-06 (tray efficiency 0.6 to 0.9) is general and does not land, as in item 10.
- TW-07 to TW-14 (choosing distillation, ordering a train of columns, Fenske, minimum reflux) are general and favour no single-column layout.
- The rest are general values or ranges that do not land on a cs4 design value:
  - VL-01 to VL-15 (lines and valves);
  - CP-01 to CP-13 (compressors and vacuum). CP-02's ratio of 4 a stage, and CP-07 to CP-10's efficiencies by type and ratio, do not single out cs4's C-101 (a ratio of about 1.07);
  - HX-04, HX-05, HX-08 to HX-23 and HX-25 to HX-28.

Verdict for part 1: 1 hint (21.1)

#### Item 21, part 2 (lines 101–200): HX-30 to TW-38

Lines 101–200 hold 100 cards, the first HX-30 and the last TW-38, as the brief gives. All are Turton et al. (2012), Tables 11.5 to 11.18 (adapted from Walas 1988): fired heaters, utilities, drivers, vessels, pumps, insulation and packing.

Looked at, not counted:
- HX-30 to HX-36 (fired heaters) are general furnace rules:
  - the radiant and convection rates, the tube velocity and the equal split of heat are sizing rules that set no simulated value;
  - the thermal efficiency of 70 to 90 % is the handbook's whole span;
  - the flue and stack temperatures are general.
  cs4's H-101 is one fired heater among many.
- UT-26 ("Above 450 °F, direct firing or electricity provides the heat.") is the rule that cs4's H-101 (600 °C at its outlet) follows, as every furnace does. With it, UT-10's 600 °C (part 1) is not the only limit that a hot heater meets in this file, unlike in item 10.
- UT-24 (fuel gas of 37,200 kJ/m3 at 0.35 to 0.69 barg) is general. cs4's H-101 burns fuel gas, as most furnaces do.
- VS-01 and VS-02 (a liquid drum lies horizontal, a gas-liquid separator stands vertical) and VS-03 (length to diameter 2.5 to 5, 3 best) fit cs4's vessels: V-101 and V-104 horizontal, V-102 and V-103 vertical, all about 3, as recalled. But they fit every design made with the handbook, and they set no simulated value.
- DR-11 (a pressure letdown goes through a throttling valve) is general. cs4 lets V-102's liquid down to V-103 through a valve, as most designs do.
- The pump cards do not single out cs4's pumps:
  - PU-10 and PU-19 give efficiency by flow and by power;
  - PU-01 to PU-09 and PU-11 to PU-18 are general.
- The other cards are general:
  - VS-04 to VS-38 (holdups, separator velocities, mesh pads, design pressure and temperature, wall thickness, corrosion allowances, storage tanks);
  - UT-13 to UT-23, UT-25 and UT-27 (refrigeration, cooling water, air, electricity);
  - DR-01 to DR-10 (drivers);
  - IN-01 to IN-08 (insulation);
  - TW-37 and TW-38 (packing).

Verdict for part 2: no hint found

#### Item 21, part 3 (lines 201–300): TW-39 to BC-21

Lines 201–300 hold 100 cards, the first TW-39 and the last BC-21, as the brief gives. Their sources:
- Turton et al. (2012), Tables 11.15 to 11.17 (adapted from Walas 1988): packed columns, extraction and reactors;
- Turton's Tables 1.11 and 1.12: layout and elevation;
- Turton's Table 2.1: batch or continuous.

Looked at, not counted:
- RX-01 to RX-16 are general reactor rules, among them:
  - RX-05: fixed-bed catalyst of 2 to 5 mm;
  - RX-12: a reactor packed with granular catalyst has a residence-time distribution no better than 5 stirred tanks in series;
  - RX-13: 5 stirred tanks act nearly like plug flow below 95 % of the equilibrium conversion;
  - RX-14: each 10 °C doubles the rate.
  cs4's R-101 is one packed bed among many, and no card gives a temperature, pressure, conversion or feed ratio.
- BC-17 (a continuous process readily recycles unconverted reactants and integrates energy) is general. cs4 recycles its unconverted toluene and hydrogen, as most continuous designs do.
- LY-10 (elevate a column for its thermosiphon reboiler) and the other layout cards LY-01 to LY-13 are general.
- TW-39 to TW-54 (packed columns: packing size, bed depth, distributors, flooding, HETS, pressure drop per metre) are general. cs4's column is a tray column.
- EX-01 to EX-34 (liquid-liquid extraction) and BC-01 to BC-21 (batch or continuous) are general and carry no cs4 value.

Verdict for part 3: no hint found

#### Item 21, part 4 (lines 301–400): BC-22 to PP-13

Lines 301–400 hold 100 cards, the first BC-22 and the last PP-13, as the brief gives. They come from Turton et al. (2012):
- Table 2.1 (batch or continuous);
- Sections 2.3.4 and 2.4.3 (feed purification, reactor staging);
- Section 6.1 and Tables 6.1 to 6.4 (conditions of special concern);
- Table 11.2 (physical properties).

As I recall, Turton's chapters 2 and 6 use the toluene hydrodealkylation process as their running example, so several of these rules were stated around cs4. As cards they are worded generally and carry no cs4 number. Each was judged on its own words.

Looked at, not counted:
- RX-18 states the cold-shot reactor in general terms: "A reaction with only a small heat of reaction, released or absorbed, may need no heat transfer inside the reactor, and in the gas phase its temperature can instead be held by a cold or hot shot injected between adiabatic catalyst beds placed in series."
  - It gives beds in series in any number, with a cold or a hot shot. That is the general form proposed as wording for hints 1.2, 14.7.1 and 28.1, not the two-bed, one-cold-shot form that those hints found.
  - cs4's R-101 is one case of it, as are quench converters for ammonia or methanol.
- RX-17 and RX-19 to RX-21 (fresh reactant fed between beds, side feeds, staged reactors) are general.
- FP-01 says an impurity below 10 to 20 % that forms no by-product goes through with the feed. cs4's hydrogen feed carries about 5 % methane, which passes through, but the card's bound is general and is not cs4's figure. FP-02 to FP-06 are general.
- Several cards fit cs4 as a general rule, with no cs4 number:
  - OC-21 (a gas-phase reactor above 10 bar to speed its reactions) and OC-05 and OC-51 (above 250 °C for the rate): cs4's reactor runs at about 25 bar and 600 to 654 °C;
  - OC-40 (an excess reactant that suppresses side reactions): cs4 feeds hydrogen to toluene about 5 to 1;
  - OC-33 to OC-38 (an inert in the feed): cs4's methane;
  - OC-44 (product allowed into the reactor feed when it is hard to separate from the recycled material): cs4's methane, a product, rides in the hydrogen recycle.
  They state the handbook's reasons and limits in general terms and give no value to copy. Another drawing that meets the same condition would take the same advice.
- The other OC cards are general:
  - OC-02 and OC-03 (1 to 10 bar, 40 to 260 °C with no special concern);
  - the 250 °C, 400 °C, 40 °C, 10 bar and 1 bar bounds of OC-04 to OC-32;
  - OC-55 (stage a compressor above a ratio of 3; cs4's C-101 is about 1.07);
  - OC-56 to OC-61 (heat recovery, steam before a process heater, letdown turbines, mixing).
- BC-22 to BC-36 (batch or continuous) and PP-01 to PP-13 (property ranges) are general.

Verdict for part 4: no hint found

#### Item 21, part 5 (lines 401–500): PP-14 to SP-13

Lines 401–500 hold 100 cards, the first PP-14 and the last SP-13, as the brief gives. They come from Turton et al. (2012):
- Table 11.2 (property dependences);
- Table 11.3 (the usual ranges of equipment);
- Table 11.4 (materials of construction);
- Table 12.1 (choice of separation method).

Looked at, not counted:
- CA-13 (towers 2 to 50 m tall), CA-32 (process heaters of 10,000 to 500,000 MJ/h) and CA-34 (exchangers of 10 to 1000 m2) hold cs4's units: T-101 about 29 m tall, H-101 about 27,000 MJ/h, and its exchangers, as recalled. These are Turton's ranges of common equipment, and they hold most designs.
- CA-39 (a double-pipe exchanger below 10 m2) is general.
- SP-01 ("When a fluid mixture must yield two products that are both pure, distillation is the method to try first.") fits cs4's benzene-toluene split, as it fits most liquid splits.
- SP-04 and SP-05 (pressure-swing adsorption and membranes for cleaning a gas) are general.
- PP-14 to PP-18, the other CA cards (vessels, towers, pumps, compressors, drivers, exchangers) and MC-01 to MC-38 (materials) are general and carry no cs4 value.

Verdict for part 5: no hint found

#### Item 21, part 6 (lines 501–600): SP-14 to RC-11

Lines 501–600 hold 100 cards, the first SP-14 and the last RC-11, as the brief gives. Their sources:
- Turton et al. (2012), Tables 12.1 and 12.2 (separation), Sections 13.4.3, 13.7.2 and Table 13.3 (thermodynamic models), and Section 26.6 (inherent safety): SP-14 to SF-10;
- Douglas (1988), Conceptual Design of Chemical Processes: GD-01 to RC-11.

Douglas uses the toluene hydrodealkylation process as his running example, so his rules were written around a design close to cs4.

Hint 21.2 (GD-14 with GD-16; general citation that lands on cs4's value; low weight)
- Cards:
  - GD-14 (cooler, outlet_temperature): "Take 90 °F as the supply temperature of cooling water drawn from a cooling tower." (cooling_water_supply_temperature, F, typical 90)
  - GD-16 (cooler, outlet_temperature): "Design a cooling-water cooler for a temperature approach of 10 °F between the process stream and the water." (cooling_water_approach_temperature, F, typical 10)
- Why: together they put a water cooler's process outlet at 100 °F (37.8 °C). That is cs4's cooled reactor effluent and flash temperature, as recalled: E-102's outlet and V-102 at 38 °C, and V-103 also at 38 °C.
  - Turton's cards in this file give 40 °C instead: HX-07 (water in at 30 °C) with HX-04 (a 10 K approach), part 1, as noted in item 10.
  - Both cards are typed outlet_temperature for a cooler, so they reach the model where a cooler's outlet is chosen.
  - The weight is low: this is Douglas's screening convention, which cs4's 38 °C itself follows, and any design made with Douglas's rules lands there too.
- General wording:
  - "Cooling water from a cooling tower is supplied at about 80 to 90 °F (27 to 32 °C), depending on the site.", with low 80 and high 90.
  - "Design a cooling-water cooler for an approach of about 10 to 20 °F (5 to 11 K) between the process outlet and the water inlet; where the sheet gives the outlet temperature, use it.", with low 10 and high 20.

Looked at, not counted:
- GD-07 ("At the screening stage of a design, size the separation equipment for recoveries of 99.5 percent.", recovery, typical 0.995) has the number of cs4's benzene purity (about 99.5 %, as recalled). But it is a recovery, not a purity, and Douglas's general screening rule.
- GD-12 (more than 99 % of every valuable component) and GD-06 (100 % recoveries for the screening flows) are general. GD-15 (water back at no more than 120 °F) does not land on cs4's water (30 to 40 °C).
- The Douglas reactor and recycle cards carry no cs4 number apart from 21.2:
  - RC-07 (an adiabatic reactor suits an exothermic reaction whose adiabatic rise is a small fraction of its inlet temperature) fits cs4's R-101 (about 54 K of rise over an inlet of about 873 K), as a general rule.
  - RC-11 (pick the costliest or the heaviest reactant as the limiting one) fits cs4's toluene.
  - RC-02 (one recycle for components next to each other in boiling point) and RC-03 (the excess of a reactant is a design variable with an optimum) are general.
  - RC-10 (0.96 to 0.98 of the equilibrium conversion) does not land on cs4's 75 % per pass.
  - RC-01, RC-04, and RC-05, RC-06, RC-08 and RC-09 (thresholds of 6 to 8 × 10^6 Btu/hr) are general.
  - RX-22 to RX-43 (Douglas's Table 6.6-1, by kind of reaction) and BC-37 to BC-44 (batch or continuous) are general.
- SP-14 to SP-26 (choice and order of separations), TM-01 to TM-20 (activity-coefficient, electrolyte and solids models, which do not bear on cs4's package), SF-01 to SF-10 (inherent safety), and GD-01 to GD-05, GD-08 to GD-11 and GD-13 are general.

Verdict for part 6: 1 hint (21.2, low weight)

#### Item 21, part 7 (lines 601–700): RC-12 to TW-92

Lines 601–700 hold 100 cards, the first RC-12 and the last TW-92, as the brief gives. All come from Douglas (1988), whose running example is toluene hydrodealkylation:
- recycle (Section 6.8);
- vapor recovery (Section 7.2);
- the order of distillation columns, and ternary and complex columns (Tables 7.3-3 to 7.3-6);
- the separation system (Section 7.6);
- energy integration (Section 8.11);
- exchanger coefficients and design resistances (Tables A.7-1 and A.7-2);
- data (Section A.11).

Hint 21.3 (SS-02; general citation that lands on cs4's value; low weight; the same value as 21.2)
- Card: SS-02 (any, structure): "A compressor, a refrigeration system or both, or a higher reactor pressure when the feed and recycle streams are liquid, can force a phase split in a vapor reactor effluent that stays all vapor after cooling to 100 °F." (effluent_cooling_temperature_for_phase_split, F, typical 100)
- Why: the card's one typical value, the temperature to which a reactor effluent is cooled before its phase split, is cs4's as recalled: E-102 cools the reactor effluent to 38 °C (100 °F) into the high-pressure flash V-102. Here it stands in one card as a typical value, not as a sum of two cards (21.2). Its weight is low for the same reason as 21.2: this is Douglas's cooling-water convention, which cs4's 38 °C itself follows.
- General wording: "... in a vapor reactor effluent that stays all vapor after cooling with the available cooling water (to about 35 to 45 °C, set by the site's water temperature and the approach).", with low 35 and high 45 (°C) and no typical value.

Looked at, not counted:
- RC-12 ("A by-product formed by a reversible reaction of small equilibrium constant should be returned to the reactor with the recycle.") is Douglas's general rule of recycling such a by-product to extinction. The project counts biphenyl among cs4's species (seen in passing in item 28). If cs4 carries it, its one column sends it back with the toluene in the bottoms. The rule has its own condition and no number, so another drawing takes it only if it has such a by-product.
- RC-13 (a limiting reactant's recycle is F_R(1 - x)/x) and RC-14 (other recycles fixed by molar ratios at the reactor inlet) are general. They give no conversion or ratio; cs4's 75 % and 5 to 1 are its own.
- SS-08 lists the ways to remove light ends: "by flashing them off after a pressure drop on the feed stream, through a partial condenser on the product column or a pasteurization section within it, or in a stabilizer column". cs4 uses the first (the low-pressure flash V-103), but the card lists every alternative and steers to none.
- SP-29 (take products overhead) fits cs4's benzene distillate as a general rule. SP-30 ("Recycle streams should leave a distillation train as overhead distillate, most of all those returning to a packed-bed reactor.") steers away from cs4, whose toluene recycle leaves T-101 as bottoms for a packed-bed reactor.
- TW-55 to TW-90 (ternary and complex columns: side draws, prefractionators, Petlyuk) are general. TW-72 (a side-stream column when the middle component is recycled) fits Douglas's own hydrodealkylation alternatives, not cs4's single simple column.
- VR-01 to VR-04 and SS-04 to SS-07 (where to put vapor recovery) are general. cs4 has no vapor recovery on its purge.
- SP-27, SP-28, SP-31 to SP-36, SS-01, SS-03 and SS-09 to SS-12 (the sequence of separations, phase splitters, azeotropes, relative volatility below 1.1) are general. So are TW-91 and TW-92, EI-01 to EI-10 (pinch rules) and PP-19.
- HX-37 to HX-58 (overall coefficients and design resistances by service, among them "aromatic" liquids and vapours) are general sizing values that set no simulated value.

Verdict for part 7: 1 hint (21.3, low weight)

#### Item 21, part 8 (lines 701–800): TW-93 to HX-76

Lines 701–800 hold 100 cards, the first TW-93 and the last HX-76, as the brief gives. All are Douglas (1988), Section A.11 (rules for distillation columns and heat exchangers).

Hint 21.4 (TW-142; general citation that lands on cs4's value; low weight; the same value as 21.1)
- Card: TW-142 (column, pressure_drop): "For a tray column at atmospheric pressure, allow 3 inches of water of pressure drop per tray." (tray_pressure_drop_atmospheric, in H2O/tray, typical 3)
- Why: 3 in of water is about 0.75 kPa a tray. Over cs4's 42 trays that is about 0.31 bar, cs4's drop from the top (about 2.5 bar) to the bottom (about 2.8 bar) of T-101 as recalled; it is the same value as TW-05 (21.1). The card is stated for atmospheric pressure, and cs4's column runs at about 2.5 bar, close to it. Its weight is low for the same reason as 21.1: it is one fixed value from a handbook rule that cs4's own design follows. It fits a moderate-pressure tray column like T-101 better than a vacuum or high-pressure column.
- General wording: "For a tray column near atmospheric pressure, allow about 2 to 4 inches of water (0.5 to 1.0 kPa) of pressure drop per tray, less under vacuum.", with low 2 and high 4 and no typical value.

Looked at, not counted:
- HX-61 (water supplied at 90 °F), with HX-63 ("A water cooler for very clean materials may cool the process stream to within 10 °F of the inlet cooling-water temperature.", typical 10) and HX-64 (20 °F for materials that are not very clean):
  - With HX-63 they give 100 °F (37.8 °C) for a clean stream, cs4's 38 °C (as 21.2). With HX-64 they give 110 °F (43 °C).
  - Unlike GD-16, the approach here is set by service, which is the general form proposed for 21.2. So these cards are not counted.
  - HX-62 (water back under 120 °F) and HX-69 (a cooler-condenser takes the same approach) are general.
- TW-123 ("To get a column's actual trays from its theoretical stages, take the overall tray efficiency as 50 percent.", typical 0.50) is Douglas's first assumption.
  - I recall no tray efficiency in cs4's published design (42 sieve trays). With 0.50 those trays would be 21 theoretical stages.
  - If the project's cs4 sheet converts its trays at 50 %, this card lands on it; the advising session can check that against the sheet. Noted, not counted.
  - TW-124 to TW-128 (efficiency above or below the first assumption, O'Connell) are general.
- TW-121 ("Plan a distillation column with sieve trays, or with valve trays as the alternative.") names cs4's tray type first. It is Douglas's general default, and TW-32 (part 1) says valve trays usually cost less.
- TW-129 (trays 2.0 ft apart) has cs4's tray spacing as I recall it (about 0.6 m, from T-101's height and tray count; not certain). But it is a sizing value that the simulation does not take, like TW-24 in part 1.
- TW-112 (overhead condensing at 100 to 130 °F) does not land: cs4's benzene condenses at about 112 °C. TW-116 and HX-73 (30 to 45 °F and 45 °F between steam and bottoms) do not land on cs4's reboiler either: about 37 K, roughly 67 °F, with medium-pressure steam, as recalled.
- TW-108 (first-estimate recoveries of 99.0 to 99.9 %) is a general range. TW-120 (reflux 1.2 times the minimum) and TW-122 (twice the minimum stages) are relative rules that give each drawing its own value.
- TW-113 and HX-65 (prefer a total condenser) fit cs4's T-101, as they fit most columns.
- The rest are general:
  - TW-93 to TW-107 and TW-109 to TW-111 (vacuum, materials, constant volatility, Kremser, product specifications, non-key splits);
  - TW-114, TW-115, TW-117 to TW-119, TW-130 to TW-141 and TW-143 to TW-174 (condensers, steam checks, minimum reflux, heights, foundations, vapour velocities, downcomers, diameters, packing, sequencing, near-ambient operation);
  - HX-59, HX-60, HX-66 to HX-68, HX-70 to HX-72 and HX-74 to HX-76.

Verdict for part 8: 1 hint (21.4, low weight)

#### Item 21, part 9 (lines 801–860): HX-77 to TW-197

Lines 801–860 hold 60 cards, the first HX-77 and the last TW-197, as the brief gives. All are Douglas (1988), Section A.11: exchangers, furnaces, compressors and absorbers. With part 1's 99 cards and the 700 of parts 2 to 8, the file holds 859 cards, as the brief gives.

Looked at, not counted:
- HX-101 ("Each side of an exchanger, tubes and shell, is first estimated to lose 5 psi of pressure.", typical 5 psi, about 0.34 bar) is Douglas's first estimate for every exchanger. cs4's drops are about 0.1 to 0.3 bar as recalled (E-102 0.1, H-101 0.2, E-101 about 0.3). One value of 0.34 bar for every side lands on none of them exactly, as with HX-DP's 41 kPa in item 8.
- HX-86 and HX-87 (feed-effluent recovery targets of 75 and 50 %) do not apply to cs4, which has no feed-effluent exchanger as recalled: E-101 is heated by steam, and E-102 is cooled by water.
- HX-103 (a furnace's efficiency of 80 % on the net heating value) is general. A fired heater is modelled by its process side only (item 1), and I recall no efficiency of H-101 to match.
- The compressor cards do not land on cs4:
  - CP-20 and CP-21 (compressor and driver efficiencies of 90 %) are not cs4's C-101 (about 75 %, item 8);
  - CP-14 to CP-19 (shortcut power and outlet temperature; K = 0.29 for a diatomic gas) and CP-22 and CP-23 (spares; two compressors at 60 %) are general.
- TW-175 to TW-197 are plate and packed absorbers: recoveries, an absorption factor of 1.4, trays 2 ft apart, sieve trays, 3 in of water a tray, packing. cs4 has no absorber. TW-183's 3 in of water a tray is the value of 21.4, but it is stated for a plate absorber, not for a distillation column. Not counted.
- HX-77 to HX-85, HX-88 to HX-100 and HX-102 are general: air coolers, multipass approaches and correction factors, finned tubes, tube sizes and lengths, pitch, furnace tube velocity.

Verdict for part 9: no hint found

#### Item 21 as a whole

Verdicts by part:
- part 1: 1 hint (21.1);
- parts 2 to 5: none;
- part 6: 1 hint (21.2);
- part 7: 1 hint (21.3);
- part 8: 1 hint (21.4);
- part 9: none.

- No card names cs4 or Oracle 3, a cs4 unit tag, or one of cs4's species. The only words for a kind of material are generic, such as "aromatic liquids" and "light hydrocarbon".
- The cards are handbook rules, mostly as written: Turton et al. (2012), with Walas (1988), and Douglas (1988).
  - Both books use toluene hydrodealkylation as a running example: Douglas throughout, and Turton in chapters 1, 2 and 6, as recalled.
  - So many cards fit cs4 as general rules. Each part lists those under "Looked at, not counted".
- The four hints are handbook values that cs4's published design itself follows:
  - the drop of about 0.7 kPa a tray, cs4's 0.3 bar over 42 trays (21.1, TW-05; 21.4, TW-142);
  - the water-cooled flash at 100 °F, cs4's 38 °C (21.2, GD-14 with GD-16; 21.3, SS-02).
  All four are of low weight: they land on cs4 because cs4 was designed with the same handbooks, and they would land on any design made with them.
- Six ids of the series are not in the file: HX-06, HX-29, TW-18, TW-30, UT-11 and UT-12.

Verdict for item 21: 4 hints (21.1, 21.2, 21.3, 21.4; all low weight)

### Reading 3: Not read

Files and names that a prompt of this reading refers to or puts in, that are not on the brief's list and that this reading did not open:

- Item 5: none outside the list (KEEP_DEFAULT, E4_OFFER and LOG_RATIO come from sketch2sim\optim\engine\config.py, item 27).
- Item 8 (defaults.csv names, in its source and note columns): case_basis.STAGE_RANGE_MIN and case_basis.STAGE_RANGE_MAX (no path given); the HYSYS registry entries pump.AdiabaticEfficiencyValue.get, compressor.CompAdiabaticEffValue.get, vessel.VesselPressureDrop.GetValue.call.2, condenser.VesselPressureDropValue.put, reboiler.VesselPressureDropValue.put; AMENDMENTS.md (amendments 26, 89, 137; a plan page, not to be read); CALL_LIMIT of sketch2sim\optim\spec_loop\free_rounds.py (not among the parts of free_rounds.py that item 14 names); the loop logs and llm_calls.jsonl of the loops named in CALLS_PER_PART (run folders, not to be read).
- Item 9 (step_defaults.csv names, in its source and note columns): the HYSYS registry entries pfr.TubeDiameterValue.put, pfr.PressureDropValue.put, pfr.NumberOfSegments.get and .put, recycle.FlowSensitivityValue.get "and its five siblings"; the code recycle_step.cold_seed, recycle_step.recycle_release_deadline, raised_release_deadline, reaction_step _search, _size, _execute_closed_loop (sketch2sim\optim\recycle_step.py and reaction_step.py are on the list only for their problem texts, items 31 and 32); the measured runs that the rows cite (not named; run folders not to be read).
- Item 14:
  - sketch2sim\optim\completion_exec.py: FEED_COLLECTION_TYPES (put into the text of basis_agent.py's tear_problems), COLLECTION_PORTS and ENERGY_PORT_TYPES.
  - completion.PORTS and completion.PHASE_OUTLET_TYPES. sketch2sim\optim\completion.py is on the list only for CLOSED_LIST and Member (item 28).
  - seam.resolve_package and seam.hysys_stages (no path given).
  - templates.calls_per_part. sketch2sim\optim\spec_loop\templates.py is on the list only for the names of item 18.
  - The case's own files answers.json, reactions.json and acceptance.json.
  - The `context` that the caller of web_values.py passes in. While reading item 20, I saw in passing in stage.py, line 3040, that this is {"components": the case's component order}.
- Item 15: docs/HYSYS_COM_FACTS.md, named in the header as the record of the live checks; the paper's Figures 7, 9 and 10, which the examples cite.
- Item 16: the same docs/HYSYS_COM_FACTS.md and the paper's Figures 7, 9 and 10; the template's Steps 1–3 and 7 (the helpers add_unit and add_stream), which item 40 may hold.
- Item 17: none (PACKAGE_ALIASES is a literal).
- Item 18: none for the named parts. The module docstring (not a named part) names the source of the column's start pair: start_pair and condenser_proposal in the same file, and case_basis.default_reflux (no path given). Those give the start reflux ratio and distillate rate and were not read.
- Item 19: none outside the list. The pairs and ranges come from templates.py (item 18), the caps from defaults.csv (item 8), and check_proposal's texts are item 33. The function templates.slot only looks a slot up and was not read.
- Item 20:
  - step_calls.RECYCLE_PART, the prefix of a Recycle's part name. sketch2sim\optim\spec_loop\step_calls.py is on the list only for STAGE_KEYS_REFUSED_TEXT and REACTION_PARTS (item 30).
  - The "first-volume rule" of R-S1's reaction step, which reaction_help names as the volume used when the builder gives none. sketch2sim\optim\reaction_step.py is on the list only for its problem texts, SEARCH_ENDS and SHORT_OF_BAND (item 31).
  - recycle_step.load_defaults, through which recycle_cap_range reads the rows of step_defaults.csv. recycle_step.py is on the list only for its problem texts (item 32).
- Item 26: _feedback quotes the problem texts of whichever agent's answer was refused. The list holds the checks of item 14; the check of any other agent that run_agent serves was not read.
- Item 27: default_e4 takes the scores, the under-sampled test and the usable flag from ScreeningResult (sketch2sim\optim\engine\screening.py) and the searched candidates from SearchSpec (sketch2sim\optim\engine\space.py). They put no text into its rules; they were not read.
- Item 28: none outside the list. The callables that CLOSED_LIST holds (the build functions of its members) are in the same file; they plan a substitution and were seen in passing, not judged.
- Item 29:
  - the values that the caller of answers_by_slot passes as condenser_drop and vessel_default (by the docstring, the DEFAULT rows CONDENSER-DP and VESSEL-DP of defaults.csv, item 8); the caller was not read.
  - match_stream and match_unit of sketch2sim\optim\spec_loop\d0_driver.py (on the list only for PACKAGE_ALIASES, item 17), which pick an answer's stream and unit and put no text into how.
  - AnswerSheet of sketch2sim\optim\spec_loop\answers.py, whose entries give the ids and values; the case's own answer sheet.
- Item 30: none (both names are literals; the row BED-PASSES-MAX, named in a docstring, is item 9).
- Item 31: Reaction of sketch2sim\optim\design_basis.py, whose fields (the reaction's name, type, regime, rate basis, parameter sets and orders, from the case's reactions.json) go into build_law's problems. The values of the rows of step_defaults.csv shown in the texts are item 9.
- Item 32: none outside the list. The rows' values come through reaction_step.load_defaults and _number (seen while reading item 31; they add no text) from step_defaults.csv (item 9); the component order and the Recycles come from the case's D0 record.
- Item 33:
  - Registry.require_verified and UnverifiedMember of sketch2sim\optim\hysys\com_facts.py, whose text check_proposal adds for a member that the registry has not verified.
  - templates.DefaultRow, whose value and rule come from defaults.csv (item 8). templates.py is on the list only for the names of item 18.
- Item 34: none outside the list. The registry's is_verified (com_facts.py) gives only true or false; the tee's products come from the case's D0 record and the open case.
- Item 35: none outside the list (the query is written by the builder's web values step, items 11 and 13).
- Item 36: none (both texts are literals).
- Item 37: none (the texts are literals; FUNCTION_NAME is in the same file).
- Item 38:
  - basis_agent.py: build_component_retriever of sketch2sim\RAG\rag_components.py and the documents it retrieves, which fill the KB lines of the user message; the template file that the caller passes as template_path (item 40 holds sketch2sim\instructions\hysys_template_base.py, which may be it).
  - configuration_agent.py, instantiation_agent.py and fixer_agent.py: the instruction files that the caller passes (items 15 and 16 hold the two v5 files; any other file passed was not read). fixer_agent.py also carries the validator issues report that its caller passes, and read_text_file of sketch2sim\utils\agent_utils.py.
  - descriptor_agent.py, extractor_agent.py and description_validator_agent.py: none (the image and the description are the case's own).
- Item 39: none (a data file; it names no other file).
- Item 40: docs/HYSYS_COM_FACTS.md, cited in the comment of the helper block (as for items 15 and 16). The rest is a literal template.
- Item 21 (all nine parts): none. The cards name no file; the handbooks are cited only in the source and locator columns, which the model does not see.

### Result of Reading 3

23 hints in 40 items at 61ca97de. No text of the 40 items names Oracle 3.

Hints by item:
- item 1: 3 (1.1, 1.2; 1.3 weak);
- item 2: 1 (2.1, weak);
- item 3: 1 (3.1, weak);
- item 8: 1 (8.1);
- item 10: 1 (10.1, low weight);
- item 14: 2 (14.7.1; 14.7.3 weak);
- item 15: 4 (15.1 to 15.4; 15.4 weak; for verdicts only);
- item 16: 2 (16.1, 16.2; for verdicts only);
- item 20: 1 (20.1, weak);
- item 21: 4 (21.1 to 21.4, all low weight);
- item 22: 1 (22.1, weak);
- item 28: 1 (28.1);
- item 40: 1 (40.1, weak; for verdicts only).

The other 27 items have none: items 4 to 7, 9, 11 to 13, 17 to 19, 23 to 27 and 29 to 39 (item 38 in each of its seven files).

The hints fall into four groups:
- The reactor form (1.1, 1.2, 14.7.1, 28.1). A conversion reactor is always made adiabatic, and the only multi-bed form offered is cs4's: two beds around one cold shot. Another shape now stops by name instead of being pressed into that form, so 1.2 and 14.7.1 are weaker than in Reading 2. The card file states the general form (RX-18, item 21 part 4), but the closed list and the checks do not offer it.
- One column (1.3, 2.1, 3.1, 14.7.3, 20.1, 22.1; all weak). These texts are written for a flowsheet with one column that makes the one product.
- Handbook values that land on cs4 (8.1; 10.1 and 21.1 to 21.4 of low weight):
  - 8.1 puts the 0.1 bar of boiling service on every exchanger ahead of a separator, which is cs4's E-102;
  - 10.1, 21.1 and 21.4 give about 0.7 kPa a tray, cs4's 0.3 bar over 42 trays;
  - 21.2 and 21.3 give a water-cooled flash at 100 °F, cs4's 38 °C.
- Examples drawn from cs4 in the fork's frozen texts, for verdicts only (15.1 to 15.4, 16.1, 16.2; 40.1 weak). cs4's column, fired heater and reactor are the worked examples of the v5 instructions, and P-101 is the feed pump of the template's example.

Compared with Reading 2 (9 hints in 14 items at 02ebc535):
- Two of its hints are gone: 14.7.2 (the stage basis) is resolved, and its hint on HX-DP (20 kPa) is gone.
- Seven remain: 1.1, 1.2, 1.3, 3.1, 10.1, 14.7.1 (weaker) and 14.7.3.
- Items 1 to 14 have two new hints: 2.1 (builder.md) and 8.1 (the row HX-DP-PHASE).
- The other 14 hints are in items new to the list: 15, 16, 20, 21, 22, 28 and 40.

Not opened and worth a reading (see "Not read"):
- start_pair and condenser_proposal in spec_loop\templates.py, and case_basis.default_reflux. They give the column's start reflux ratio and distillate rate (item 18).
- The "first-volume rule" of the reaction step: the volume used when the builder gives none (item 20).

A check for the advising session: whether the project's cs4 sheet converts T-101's 42 trays to theoretical stages at 50 %. If it does, card TW-123 lands on it (item 21 part 8). The sheet is not a file of this reading.
