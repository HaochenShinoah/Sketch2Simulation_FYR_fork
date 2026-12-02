State: Reading 1 · commit c75d50c · on item 14 of 14 (user-message templates and answer-schema descriptions; first file a1_variables.py); items 1–13 done · 2026-12-02 20:38:40 +00:00

# Prompt reading, machine C

The reader is a fresh session on machine C. It read no bench file, no progress note, no plan page and no memory. It judges against the published toluene HDA design (cs4: Turton et al., 4th ed.), recalled from memory, not from any file.

cs4 values the readings are judged against, from recall (rounding may be off): reactor feed 600 °C, outlet about 654 °C, about 25 bar (adiabatic packed bed); toluene conversion per pass 75 %; H2 to toluene about 5 to 1 at the reactor inlet; fresh H2 is 95 % H2 with 5 % CH4; reactor effluent cooled to 38 °C; high-pressure flash at about 24 bar and low-pressure flash at about 2.8 bar, both at 38 °C; recycle gas compressor about 23.9 to 25.5 bar (ratio about 1.07); gas purge to fuel gas; fired heater ahead of the reactor, steam feed preheater (hps); column feed heated to 90 °C (mps); benzene column T-101: 42 sieve trays, 24 in spacing, 1.5 m diameter, 29 m tall, about 2.5 bar top and 2.8 bar bottom, about 112 °C top and 147 °C bottom, benzene distillate, toluene bottoms recycled to the feed drum; reboiler on mps, condenser and coolers on cooling water.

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

### Not read

Files and names that a prompt refers to or puts in and that this reading did not open:

- sketch2sim\optim\engine\config.py: KEEP_DEFAULT, E4_OFFER, LOG_RATIO (put into A2's SYSTEM_PROMPT, item 5).
- case_basis: STAGE_RANGE_MIN, STAGE_RANGE_MAX (named in the notes of defaults.csv rows COLUMN-STAGES-MIN and COLUMN-STAGES-MAX, item 8; the rows say they are the same ends, 10 and 100).
- The HYSYS registry entries named in defaults.csv (item 8): pump.AdiabaticEfficiencyValue.get, compressor.CompAdiabaticEffValue.get, vessel.VesselPressureDrop.GetValue.call.2, condenser.VesselPressureDropValue.put, reboiler.VesselPressureDropValue.put (the registry file was not opened).
- The HYSYS registry entries named in step_defaults.csv (item 9): pfr.TubeDiameterValue.put, pfr.PressureDropValue.put, pfr.NumberOfSegments.get, pfr.NumberOfSegments.put, recycle.FlowSensitivityValue.get "and its five siblings".
- Code names in step_defaults.csv (item 9): recycle_step.cold_seed, reaction_step (mode closed_loop).
