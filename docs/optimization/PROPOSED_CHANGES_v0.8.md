# Changes to the plan v0.6 (review of 2026-11-26): the plan v0.8

Status: approved by Haochen on 2026-11-26 ("Approve all five", on the five recommendations of the brief of that day) and applied in plan v0.8, schemas v0.7, the figure, the facts file, the check sheet, the reference list and the README. Plan section 9.5 records the items. Probe 13 (W17) ran on 2026-11-26 after the approval; its results are section 16 of the facts file and are recorded where the items cite the probe. Apart from that, the text below is the text first written that day to render the approval, except additions made later and marked as such: the entry of 2026-11-26 under "What happened" and the entries "2026-11-26, after probe 13" and "2026-11-26, the book check" that follow it, the notes on open points 1, 3 and 10, the notes at the end of W12 and W13 that name the book check, and the paragraph "Added after the approval" before "Options not taken"; and, added on 2026-11-27, the entry "2026-11-26, decisions 15 and 16" after the book-check entry, the notes at the end of W12, W13 and W14 that name decision 15 and the notes on open points 2 and 3 that name it. Item ids are **W1 to W17**; a citation such as "(W6)" names an item of this list. The ids A1 to A18 and B1 to B10 keep their meaning: items of the change list of 2026-11-11 (`PROPOSED_CHANGES_v0.6.md`).

## What happened

- **2026-11-15.** Haochen reported his check in the GUI: "everything basic is okay", the cases converged, properly connected, most values in accordance with Turton. He named no file. He then asked two questions about the modelling choices of the check sheet (part 7, choices (a) to (h)): whether a Python or MATLAB kinetic model should run beside or in place of HYSYS, and how far the multi-agent system may decide such choices, in particular when a result disagrees with a handbook.
- **2026-11-15 to 2026-11-17.** A ChatGPT session answered in chat (an answer Haochen approved) and then edited the documents: plan "v0.7", schemas "v0.6", the facts file, the check sheet, the figure, the README, and five new files. Those edits are **not adopted**. They are kept, byte for byte, in `archive_v0.7_proposal/` (index: `archive_index.json`).
- **2026-11-25 and 26.** The edits and the two questions were reviewed: eight lenses, each finding re-checked by a second agent, then four agents attacked the draft of this list. No HYSYS run was made. Reactor numbers are desk calculations (`desk_checks_2026-11-26/`).
- **2026-11-26** (added after the approval, as a record). The brief of that day made five recommendations, and Haochen replied "Approve all five": (1) the plan of record: archive the edits of 2026-11-15 to 17, restore the plan, the schemas and the figure of 2026-11-13, and write in what he approves as v0.8, with a change list; (2) the adequacy check: one basis check before the first search row, in place of the three checkpoints of the archived edits, in which code checks typed records (each rate law's regime, range and whether its constants were measured or tuned; each block substitution; whether something in the model opposes every search variable), with one typed question stop that he clears with a source, a changed basis or an acceptance with a reason that is printed on the report, limits with a source as ordinary constraints, so that the loop never stops and the approved ledger and bound-edit rules stay, and at M4 a what-if pass that re-runs the final candidates under each listed alternative and reports whether the choice changes; (3) the reactor basis of choice (h): keep the oracle as Turton's non-catalytic alternative, whose volume and cost are not those of R-101, with either a sourced cap on per-pass conversion or a report line saying that only cost and the effluent limit oppose conversion; (4) trays: tray-efficiency rows in the workbook and real trays in the costing, with T-101 kept at 42 stages or re-based at 25 to 29 stages after one probe; (5) the open items: the names of the two cases he opened, cs5 held at its drawn feed water as a fixed-recipe case, its reactor and absorber being performance blocks on which a search returns bounds, the ten proposals of 2026-11-13 approved, two of which need a number when D1 is built, the archived interactive guide rewritten or left archived, and one small HYSYS probe on copies (segments 20, 40 and 80, and T-101 at 25 to 29 stages). Items W1 to W17 render those five and were written after the approval. The acceptance recorded in W12, point 2, was not asked as a question of its own: the brief reported the range and Turton's finding under its question 2, and the acceptance is read from his approval of recommendation (3), because keeping the oracle on the thermal law uses that law outside the range in which its lineage was measured, as Turton's section 23.5.1 says of his own non-catalytic case (snippets). Put to him later that day as a question of its own, the acceptance is confirmed (the next entry).
- **2026-11-26, after probe 13** (added after the approval, as a record). Four points were put to Haochen, and he answered: "My answer to these questions: 1) The two files you ask me to check (sorry I can't remember the exact file name). I can confirm that the files i reviewed is exactly as you suggested in previous plan.; 2) re-base at 25-29; 3)/4) all confirmed." Recorded as decided: (1) open point 1: the files he reviewed are those the check sheet names (`probe11_cs4_oracle.hsc` for cs4, `probe12_cs5_drawn.hsc` and `probe12_cs5_at_purity.hsc` for cs5); with W12 to W16 this closes the plan's open item on his manual check; (2) open point 3: T-101 is re-based at 25 to 29 stages, the count within that range being fixed when the acceptance manifest of cs4 is written at M1; (3) the three renderings of the paragraph "Added after the approval": confirmed; (4) the acceptance recorded in W12, point 2: confirmed. Plan section 9.5 records the answers.
- **2026-11-26, the book check** (added after the approval, as a record). Haochen provided the full 4th edition of Turton the same day, and every sentence of the documents that cites it was checked against the page (facts file section 17). This answers open point 10. The statements of this list that rest on Turton, in the items below and in the entry of 2026-11-26 above, are confirmed except where corrected; the corrections are recorded in the notes at the end of W12 and W13, in plan section 9.5 and in facts file section 17, and the approved text is unchanged.
- **2026-11-26, decisions 15 and 16** (added after the approval, as a record). After the book check a brief put seven recommendations to Haochen, each with its reasons and its cost, and he replied the same evening: "I approve 1-7". Points 1 to 6 are decision 15, the basis of cs4, and point 7 is decision 16; plan section 9.7 records them, and plan v0.10 and schemas v0.9 applied them on 2026-11-27. Decision 15: (1) in the optimization model R-101 is Turton's catalytic reactor as his Problem 13.11 sets it up (two adiabatic packed beds, Quench Gas as a cold shot at the inlet of the second, each bed sized so that its exit reaches 655 °C) with that problem's law, in place of points 1 and 2 of W12, whose model stays as the register's alternative of the reactor type; (2) the tray efficiency of distillation is 0.6, shipped unflagged; (3) T-101 has 25 stages, the feed at stage 12; (4) D1's acceptance target is a new oracle that probe 14 is to build at the basis of points 1, 3, 5 and 6 on a copy of the oracle, which is kept unchanged; (5) the property package is SRK, and Peng-Robinson, the oracle's, becomes the register's alternative; (6) V-103 flashes at 2.8 bar. Decision 16: the start check of `HysysSession` is the rule of probe 13, failing closed. The problem's law cites no source and states no range, so its set, `turton_problem_13_11`, has role and `fitted_range` `unknown`, and C3.1 raises `basis_unknown` on it; the acceptance is read from Haochen's approval of point 1, which named it among its costs, and confirmed by him on 2026-11-27 as a question of its own, as the acceptance of W12, point 2, was. Decision 15 also bears on these items of this list without changing their text: the role enumeration of W4 gains the value `unknown`, which the report names as it names `converted` and `simulator_calibrated` (W11); the sizing to the reference conversion named in W3 (3) stays for a reactor whose source states no design rule, while each bed of cs4 is sized by the problem's rule and the per-pass conversion is a result, compared with Turton's 75 % as a reference gap; D1 matches the new oracle within the repeatability that probe 14 is to measure (W16.7); and the cost of replacing the catalyst, which E2 does not compute, joins the costing gaps of open point 8 in the register at M2. The brief estimated decision 15 at about 3 working days at M1 and 1 later. No HYSYS run was made for these decisions, and nothing of decision 15 is verified until probe 14 runs; its run plan is put to Haochen before it runs. The notes at the end of W12, W13 and W14 and on open points 2 and 3 say what decision 15 changes there; the approved text is unchanged.

**Verdict of the review.** The chat answer is sound and its principles are kept (W2, W3, W10). The file edits went beyond it: they changed about a dozen approved rules while naming two (among them A17, B1, B3, A11b and A12c), left the words the gate decides on undefined, shipped policy sheets with no defaults, and marked as decided a design the answer itself had put after an M1 investigation. The review also traced the cs4 rate law to its sources, which settles what lay behind choice (h) (W12).

## What changes in the structure

- **One rules step is added:** C3.1, the basis check, after C3 and before the first search row (W6). No LLM agent is added.
- **One stop is added:** stop (e), at C3.1. The four stops of v0.6 stay; there are now five.
- **One rule is added to the header:** rule 8, the optimizer chooses the design and never the physics (W2).
- **One file is added to a run:** `modelling_register.json` (W5). It is a fourth target of answers (W6).
- **Three records gain typed fields:** the kinetics object of the design basis (W4), the completion block of the manifest (W16.1) and a variable of `variables.json` (W8).
- **The workbook gains two rows:** `sizing.tray_efficiency_distillation` and `sizing.tray_efficiency_absorption` (W13).
- **Nothing of v0.6 is withdrawn.** A17 (a bound edit is not a new base case), B1 (one ledger row per solved point), B3 (models scaled by the bounds of `variables.json`), A11b (the search identity) and A12c (a changed weight costs no solve) stand as approved. Decision 3 is narrowed and decision 7 gains a stop; their rows say so.

## Cost

Estimates of the review, not measurements. In working days: W4 +0.5, W5 +0.5, W6 +1.5, W7 +0.5, W8 +0.5, W9 +2, W10 +1.5, W11 +0.5, W13 +0.5, W16 +0.5 (item 1; the other nine remove work or cost nothing), W17 +0.5. In all about **+9 working days**: M1 +4, M2 +1.5, M4 +2.5, M3 +1. The archived v0.7 design was estimated at three to five weeks.

## Part A. The line and the check

### W1. Plan of record

- The edits of 2026-11-15 to 17 are archived in `archive_v0.7_proposal/` and not adopted. The plan, the schemas, the figure, the facts file and the check sheet were restored from the copies of 2026-11-13 (`C:\work\S2S_handover_2026-11-13\plan\`, whose hashes match `handover_index.json`), and this list was applied to them.
- Version labels: plan **v0.8**, schemas **v0.7**. The labels plan v0.7 and schemas v0.6 belong to the archived text and are not reused.
- Lands: plan header, 9.5, 10.4; schemas header; README.

### W2. Rule 8: the optimizer chooses the design, never the physics

A modelling choice belongs to one of four classes, and the class says who decides.

| class | examples | who decides | what checks it |
|---|---|---|---|
| `numerical_method` | solver settings and tolerances, the order in which recycles are closed, the segment count of a plug-flow reactor | code, by a fixed rule per case; the value is a field of the manifest or of the protocol | repeatability and balances |
| `representation` | another block for the same equipment: a heater for the fired heater, a vessel pressure drop for a letdown valve, an added outlet that carries no flow | code, only from D0's closed list of substitutions, each with an invariant | the invariant, checked by code at the base case (W6) |
| `uncertain_physics` | a rate law and its constants, the property package, a tray efficiency | a sourced value, recorded with its regime, range and role (W4). It is never chosen, tuned or varied to improve an objective or to close a gap with a reference, and it is never a search variable. A contradiction goes to the user (W6) | the basis check (W6); the what-if pass (W9) |
| `design_alternative` | another reactor type, a quench that needs other hardware, a stage count | a declared variable of the search, or the user | the search itself |

- A segment count is a fixed manifest field (20 on cs4, the oracle's value). Changing it is a manifest edit and a new base case.
- Rule 2 gains one sentence: a calculation made outside HYSYS (W10) never replaces a HYSYS result in a metric or in the ledger.
- Lands: plan header (rule 8, rule 2), section 1, new section 7.6; schemas 13.

### W3. The reference-case rule (what to do when a result disagrees with a handbook)

A reference case is the textbook or handbook case a base case is built from (Turton's chapter 1 for cs4).

1. Its inputs are reproduced where the model uses them.
2. Its outputs at those inputs are a benchmark. Each compared quantity that differs is a `reference_gap` entry of the register (W5), with an explanation and its evidence, or the label `unexplained`.
3. No value of class `uncertain_physics` is changed to close a gap. A design variable's starting value may be set from a reference output, as decided for the reactor volume (sized to the reference conversion): such a match is labelled `by_construction` and is evidence of nothing.
4. The reference's operating point is not a target of the search. Turton says of his own flowsheet that it is in no way optimized. The report does not present a departure from it as an improvement of the reference process when the model's basis differs from the reference's (W12).

- Lands: plan 7.4 (initial values), 7.6, F2 row; schemas 13.

### W4. Typed kinetics record

The kinetics object of the design basis gains typed fields, filled by C1.1 with sources (by hand at M1):

- `regime`: `homogeneous_gas`, `heterogeneous_catalytic` or `unknown`;
- `rate_basis`: `reactor_volume`, `void_volume`, `bed_volume`, `catalyst_mass` or `unknown`;
- `parameter_sets`: one entry per published set, each with its constants and units, its `role` (`measured`, `converted` from a measured set, or `simulator_calibrated`), its `fitted_range` (temperature, pressure, and what else the source states) and its source, marked "restated" where the source was not read on the page;
- `nominal`: the id of the set the manifest writes;
- the reactor the law is bound to, with a `catalyst` flag (`true`, `false` or `unknown`) and its source.

The property package gets a register entry (W5) with its source and, where a check against reference data exists, the measured deviation. It is report-only.

- Lands: C1.1 row, KB row, 7.4; schemas 1 (the cs4 example carries the values of W12), 9.
- First needed: M1 (hand-written for cs4), M3 (C1.1).

### W5. The register of modelling choices

`modelling_register.json`, in the run folder. Code writes its skeleton from the manifest and `variables.json` on every run: one entry per substitution D0 made, per reaction, per column, per property package, per fixed-conversion reactor and per candidate variable. An LLM agent may add entries (C1.1 and C2, from M3) and never removes one. At M1 and M2 it is written by hand with the acceptance manifest; part 7 of the check sheet is its first version for cs4.

An entry: a stable `id` (class, object and key), `class` (W2), `object`, `statement`, `source`, `alternatives` (what would be run in its place, and whether that needs HYSYS or only E2), for a representation its `invariant`, for a reference comparison its `reference_gap` (W3), the `check` result that C3.1 writes (W6), and the user's `decision` where one was asked.

The register is not part of the base key or of the search identity: no code in E1, E2 or E3 reads it (the test of A11b).

- Lands: plan 6 (run folder, outputs), 7.6; schemas 12, 13.

### W6. The basis check C3.1 and stop (e)

C3.1 is a rules step. It runs once per search, after C3 and its answers and before the base row; at M1 and M2, where the manifests are hand-written, the same rules run as their validator. It reads the design basis, the gated manifest, `variables.json`, the base-case values and the register, and it writes each entry's `check`.

It stops the run, with `questions.json`, on one of five triggers (a closed list):

| trigger | condition |
|---|---|
| `regime_mismatch` | a law of regime `homogeneous_gas` bound to a reactor with `catalyst: true`, or a `heterogeneous_catalytic` law bound to one with `catalyst: false` |
| `rate_basis_mismatch` | the `rate_basis` does not match the volume the manifest hands to HYSYS |
| `basis_unknown` | `regime`, `rate_basis`, `catalyst` or the `fitted_range` of the nominal set is `unknown` on a law that sizes costed equipment |
| `range_exceeded_at_base` | a base-case value lies outside the `fitted_range` of the nominal set |
| `invariant_failed` | the invariant of a substitution fails at the base case (for example a completion outlet that carries flow) |

Each question offers typed answers of three kinds:

- `source`: a value with its source for the field in question (target: the design basis);
- `basis`: another declared basis from the enumeration the question lists, such as a reactor without catalyst or a conversion reactor with a conversion the user fixes (target: the design basis or the manifest; decision 3's own branch);
- `accept`: the named choice is accepted as it stands, with a reason (target: the entry's `decision` in the register). The reason is printed first in the report (W11).

An acceptance changes no HYSYS input, so it rebuilds nothing. Everything else C3.1 finds is recorded and reported, and stops nothing. No stop of this kind exists inside the optimization loop.

- Decision 3 is narrowed: kinetics with a source give a kinetic reactor only if C3.1 finds no contradiction or the user has accepted it. Decision 7 and rule 4 gain stop (e); A10's answers gain a fourth artifact.
- Lands: plan header (rule 4), 4 (block and figure), 5 (new row C3.1; rows C3, F2), 6 (five stops, answers, run folder), 7.6, 8 (M1, M3), 9.1 (decisions 3 and 7); schemas 3, 11, 12, 13.
- First needed: M1 (the rules, as validator of the hand-written cs4 files), M3 (the stop and its questions).

### W7. Validity ranges become bounds and ordinary constraints

Where the base case lies inside a recorded `fitted_range`:

- C3's rules pass clips each variable bound to the range, with the range's source and class `hard`;
- each reached state the range names (a reactor inlet or outlet temperature, a pressure) becomes an outcome constraint of the existing catalogue (`upper_limit` or `lower_limit`) with the range's source.

A point outside such a limit gets its ledger row and a signed slack, as every point does (B1). A range the user accepted as exceeded (W6) is not enforced, and the report says so.

- Lands: C3 row, 7.4; schemas 3.
- First needed: M2 (the hand-written cs4 variables).

### W8. A search variable needs something that opposes it

- Each candidate variable names in `variables.json` what opposes it in the model (`opposed_by`: cost terms, metrics or constraints). A candidate with nothing is not searched: it is declared fixed, and the report says "not searched: no modelled trade-off" (the pattern decision 3 already uses for a conversion reactor).
- After phase 0, code flags a kept variable whose Morris effects have one sign on all three objectives in every trajectory (`one_signed`, a rule-based plausibility flag of A4; no extra solve).
- The report prints every recommended value that lies on a bound or a limit with the bound's source and, where the flag is set, with "no modelled penalty opposes it".

- Lands: C3, F1, F2 rows, 7.2, 7.4; schemas 3, 8.
- First needed: M2.

### W9. The what-if pass (M4; report-only)

After verification, the final candidates (the recommended case, the TAC-minimal design and their nearest neighbours on the front) are evaluated again under each alternative the register lists, and F2 reports per alternative the band of each objective and whether the choice among the candidates changes. An alternative that cannot be run is reported as not testable, never as unchanged. Nothing is removed from the front and no stop follows.

Its design is a proposal of its own, due before M4 is built. It must settle: which alternatives need a HYSYS solve and which only E2 or the reactor module; the record these solves are written to (they are not rows of the nominal ledger and never train a model); how this sits with A16a and with the "not planned" line on re-costing a stored ledger; M4's time box; and the size of an effect that is called material. For that size the anchor is what the study can resolve (the accuracy band of its estimate class, which section 7.3 reads from Turton chapter 7 at M2, and the spread of an objective over the candidates), not a fixed percentage.

- Lands: 7.2, 7.6, M4 cell, F2 row.

### W10. A Python reactor module, beside HYSYS

A small library with tests in `sketch2sim/optim` (standard library): an adiabatic plug-flow reactor with its own enthalpy balance, solved in HYSYS's scheme of N well-mixed segments and as the plug-flow limit, with a one-line recycle closure for what-ifs.

- Uses: the fixture that checks a kinetic reactor block when D1 builds it (units, rate basis, energy balance, segment scheme); the starting volume of C2's sizing rule (the plan already allows shortcut physics computed in Python before HYSYS); effect numbers for the register and the what-if pass.
- Never: a metric, a bound, an optimum, or a judgement on whether a law fits the equipment.
- It is a module, not an agent and not a node of the diagram.

Evidence: independent standard-library models give 198.8 to 203 m³ for 75 % conversion against HYSYS's 198.85 m³, and match HYSYS within about 0.05 points of conversion on probe 10's sweep only when they copy HYSYS's 20 segments (plug-flow limit 201.6 m³). With one irreversible reaction the conversion only rises with temperature and pressure, so a reactor-only model returns the bounds; its sensitivities are about 1.6 times those of the closed flowsheet.

- Lands: rule 2, 7.4, 7.6, M1 cell.

### W11. The report states its basis and limitations first

`report.md` and `basis_sheet.md` open with: the user's acceptances and their reasons (W6); parameter sets whose role is `converted` or `simulator_calibrated`, and sources marked "restated"; ranges exceeded and accepted; the reference gaps, explained or `unexplained` (W3); the variables not searched and the values on a bound (W8); the property-package limits (W4); and the estimate class with its accuracy band (section 7.3).

- Lands: F2 row, 6 (outputs), 7.2.
- First needed: M4.

## Part B. The two cases

### W12. cs4: the reactor is Turton's non-catalytic alternative (choice (h))

What the sources say (book pages read as Google Books snippets are marked; Haochen confirms them on the page):

- The constants cs4 codes are those of Luyben's 2002 HYSYS model. That book states that the reactor has no catalyst and that its pre-exponential factors were varied until the outlet flows were close to Douglas's (section 13.2.2; snippets). So the set is `simulator_calibrated`.
- Luyben, Tyréus and Luyben (1999) credit their expressions to Zimmerman and York (1964) (snippet); E/R = 25,616 K is 50.9 kcal/mol. Zimmerman and York studied the thermal reaction without catalyst at 700 to 950 °C and 1 atm (title and abstracts; the paper itself was not opened).
- The rate form, first order in toluene and half order in hydrogen, is that of the homogeneous reaction (Silsby and Sawyer 1956, abstract; Tsuchiya et al. 1959 and Matsui et al. 1959, read in full; Tsuchiya measured at 585 to 686 °C and 10 to 50 atm).
- Turton's R-101 is a catalyst packed bed (4th edition, Table 1.7, publisher's sample). His section 23.5.1 replaces the catalytic reactor by a non-catalytic one with the rate law of his Table 23.1, 3.0 × 10¹⁰ exp(−25,164/T) c_tol c_H2^0.5 in mol/L and K, range 700 to 950 °C, and finds that at the catalytic reactor's inlet of 588 °C the law is used outside its data and the reactor is much larger than the existing one (snippets). His chapter 6 gives 148.1 kJ/mol for the catalytic reaction (Tarhan 1983; snippet).

What the calculations say (`desk_checks_2026-11-26/`; no HYSYS run):

- At Turton's streams the coded law needs 198.8 to 203 m³ for 75 % conversion (HYSYS: 198.85 m³); Turton's own law needs 176 m³; the 1999 constants 253 m³; the published thermal laws span 167 to 382 m³. In Turton's 41.5 m³ bed and 59.0 m³ vessel the coded law converts 11 % and 16 %.
- The mixed reactor inlet is 588.5 °C, Turton's figure. A quench at 25, 50 or 75 % of the volume would need 12, 21 or 28 % less volume; with no quench in the reactor, 34 % less. The quench position therefore explains at most a factor 1.5 of the gap to Turton's vessel.
- At 621 °C and 35.9 bar, the conditions of the Douglas and Luyben flowsheets, the same law needs 61 m³ (40.5 m³ with no quench in the reactor).

**Decided (2026-11-26).**

1. The oracle is kept. In the optimization model R-101 is a non-catalytic adiabatic plug-flow reactor, Turton's own alternative of section 23.5.1 at his stream conditions. Its volume and cost are results of that model and not those of Turton's R-101; the report says so (W3, W11).
2. The kinetics record of cs4 (W4): regime `homogeneous_gas`, rate basis `reactor_volume`, catalyst `false`; nominal set Luyben 2002 (`simulator_calibrated`); alternatives Luyben, Tyréus and Luyben 1999 (`converted` from Zimmerman and York; volume × 1.27) and Turton Table 23.1 (volume × 0.88). The base case lies outside the measured range of the lineage; Haochen accepted this on 2026-11-26 with the basis of point 1, and the register records it (W6).
3. The model has one irreversible reaction, as Turton's Table 6.6 has (no side reactions). Only the reactor's cost and the effluent temperature limit oppose conversion. By a desk estimate a search inside the bounds of the schemas example leaves the handbook point for the 700 °C limit at 96 to 99 % conversion and 100 to 130 m³. The report states this with the bound's source (W8).
4. Not taken: a catalytic bed with a fixed 75 % conversion and no reactor variables (decision 3's branch for a missing rate law; it would take the reactor out of the search and need a new oracle); a catalytic law calibrated at Turton's point with 148.1 kJ/mol; the thermal process at its own conditions, away from Turton's streams.

Open, to be settled when the cs4 `variables.json` is written at M2: whether per-pass conversion gets a sourced upper limit; whether the effluent limit is Turton's 660 °C (Table 1.7) or the 700 °C of the thermal-process literature; the bounds of the reactor volume.

- Lands: plan 7.4, 9.1 (decision 3), 9.4 (A2 row note), M1 and M2 cells; schemas 1, 2, 3, 13; facts 15; check sheet.
- Added after the approval, as a record (the book check of 2026-11-26; facts file section 17): the Turton statements above were checked in the full text. Corrections: Table 6.6 gives an equilibrium constant and no rate constants, so the irreversibility of point 3 is the model's, not Turton's; Example 6.5 gives the 148.1 kJ/mol citing Tarhan's *Catalytic Reactor Design* and does not itself call it catalytic; section 23.5.1 evaluates the non-catalytic replacement and judges it unattractive for the existing plant, credits Table 23.1 to Zimmerman and York (1964), and reports 257 m³ for the law of that table, which the desk calculation's 176 m³ does not reproduce; the factor × 0.88 holds at the base case only; the mixed inlet of 588.5 °C is a desk calculation from Table 1.5's streams 6 and 7 (Turton's section 23.5.1 gives 588 °C); and the 660 °C of the open question is the temperature Table 1.7 lists for R-101, which Turton does not call a limit. Found by the check, for Haochen: point 4 assumed that Turton gives no catalytic law, but his Problem 13.11 gives one, with 148.1 kJ/mol, whose two-bed design needs 39.0 m³ by a desk calculation against the 41.5 m³ bed of Table 1.7.
- Added after the approval, as a record (decision 15 of 2026-11-26; plan section 9.7): points 1 and 2 are superseded by decision 15 (1). In the optimization model R-101 is Turton's catalytic reactor as his Problem 13.11 sets it up, two adiabatic packed beds with Quench Gas as a cold shot at the inlet of the second, each sized so that its exit reaches 655 °C, with that problem's law; the kinetics record of cs4 has regime `heterogeneous_catalytic`, rate basis `bed_volume`, catalyst `true` (Table 1.7: a catalyst packed bed) and the one set `turton_problem_13_11`, whose role and `fitted_range` are `unknown`. The model of point 1 stays as the register's alternative of the reactor type (`design_alternative`), with the three thermal sets of point 2 recorded there and the oracle, kept unchanged, as its evidence; the acceptance of point 2 is replaced by the one the new set needs (the entry "2026-11-26, decisions 15 and 16") and stays recorded as history. Of what this item leaves open for M2, the effluent limit is settled: 655 °C at the exit of each bed, class `hard`, from Problem 13.11; the sourced cap on per-pass conversion and the bounds, now of the two bed volumes, stay open. By desk calculation the two beds need 41.0 m³ (`cat_segments.py`, 20 segments per bed, 76.3 % overall), against the 41.5 m³ bed of Table 1.7.

### W13. Tray efficiency (choice (f))

- E2 costs real trays: `ceil(N / efficiency)`, with N the stage count of the tray section (condenser and reboiler excluded) and the division guarded against floating-point error (42 / 0.7 must give 60). Column height and tray cost use that count.
- Two workbook rows, both shipped flagged, to be checked against the books like the other flagged rows: `sizing.tray_efficiency_distillation` 0.7 and `sizing.tray_efficiency_absorption` 0.15 (the ranges of the equipment heuristics reproduced in Turton chapter 11: 60 to 90 % and 10 to 20 %; restated).
- An efficiency is class `uncertain_physics`: a workbook constant, never a search variable.
- For cs4: Turton's 42 sieve trays are about 25 to 29 theoretical stages at 0.6 to 0.7. The oracle's 42 stages are costed as 60 trays and about 40 m at 0.7, against Turton's 29 m. Whether T-101 is re-based at 25 to 29 stages is decided after probe 13 (W17); the stage bounds of `variables.json` are stated in stages.
- Lands: decision 13, C0 and E2 rows, 7.3; schemas 10; `sketch2sim/optim/settings` (catalogue, template, tests).
- Added after the approval, as a record (the book check of 2026-11-26; facts file section 17): the ranges are rule 4 of Turton's Table 11.14 (adapted from Walas, 1988), exactly as stated, and are now marked "checked in the full text" instead of "restated"; the absorption row is no longer flagged, and the distillation row stays flagged because for T-101 Turton assumes an efficiency of 0.6 (Problem 13.7, Example 11.2), with which his 42 trays are about 25 theoretical stages, or about 23 with his margin of 10 % (facts file section 17.5, finding 1).
- Added after the approval, as a record (decision 15 of 2026-11-26; plan section 9.7): decision 15 (2) sets the distillation row at 0.6, no longer flagged, on Problem 13.7, Example 11.2(e) and section 21.3.2, where an average plate efficiency of 60 % was measured on an operating benzene–toluene column (checked in the full text); the absorption row is unchanged. T-101 is re-based at 25 stages with the feed at stage 12 (decision 15 (3)): 25 = round(42 × 0.6), costed as ceil(25 / 0.6) = 42 trays, the count of Table 1.7, so that the column's height and tray cost are Turton's. At 0.6 the oracle's 42 stages are costed as 70 trays; the guard example, 42 / 0.7 must give 60, stays the guard's example.

### W14. cs4: choices (a) to (g)

| choice | class | disposition |
|---|---|---|
| (a) heater for the fired heater H-101 | `representation` | kept. Invariant: the duty is the furnace's; fuel, efficiency, furnace cost and emissions are E2's |
| (b) quench mixed at the reactor inlet | `representation` | kept. Turton's own reactor analysis uses the mixed inlet, 588 °C. The register records that a quench inside the reactor would need 12 to 28 % less volume (W12) |
| (c) letdown as a vessel pressure drop | `representation` | kept. Invariant: adiabatic, no work |
| (d) outlet *V-101 Vent*, no flow | `representation` | kept, added by D0 (W16.1). Invariant: no flow, read on every evaluated point |
| (e) condenser at 80 °C | `design_alternative` | kept as the base value with its reason (W16.9). Desk estimate: with 80 °C fixed, the column-pressure variable is feasible only between about 170 and 340 kPa; whether the temperature becomes a variable or follows the pressure is settled with the cs4 variables at M2 |
| (f) 42 trays as 42 stages | `uncertain_physics` | W13 |
| (g) V-103 at 3.0 bar | none | no conflict: Turton's Table 1.7 gives the vessel value and Table 1.5 the stream value |

- Lands: check sheet; schemas 13 (the cs4 register example).
- Added after the approval, as a record (decision 15 of 2026-11-26; plan section 9.7): choice (b) is superseded by decision 15 (1): Quench Gas enters as a cold shot at the inlet of the second of R-101's two beds, which D0 represents as two kinetic PFRs with a mixer between them, a substitution of its closed list with its own invariant, and the quench at the reactor inlet stays with the register's alternative of the reactor type. Choice (g) is superseded by decision 15 (6): V-103 flashes at 2.8 bar, the pressure of Turton's simulation input (Table 13.1) and of its flash gas S17 in Table 1.5, so the letdown of choice (c) takes the liquid from 2390 to 280 kPa; the column feed then reaches T-101 about 14 kPa below the pressure of its feed stage, which the register records with the letdown, and 3.0 bar is the oracle's value and the register's alternative. Choice (f) is settled by decision 15 (2) and (3) (the note at the end of W13).

### W15. cs5 is a fixed-recipe case

- The feed water S1 is held at its drawn value (W16.8).
- The reactor has fixed conversions taken from the drawing and the absorber captures all the formaldehyde at every point the probe logged (53 points), so their variables either cost nothing or change nothing: by W8 they are not searched, and the report says so.
- The limits of the property package (NRTL makes formaldehyde 1.4 to 6.6 times too volatile against Ullmann's data; no hydration chemistry) are register entries and are printed first (W4, W11).
- Reviewed at M3, where cs5 first gets a base case.
- Lands: 9.4 (A1 row note), M3 and M6 cells; check sheet.

### W16. The ten proposals of 2026-11-13 are approved

1. A vessel built with only its drawn outlet (cs4's V-101, cs5's conversion reactor) gets the missing outlet from D0, which records it in the completion block (`add_outlets`); the preflight no longer stops on it. The outlet must carry no flow: an invariant at the base case (W6) and a flow read on every evaluated point, reported as a measurable slack and never as a hidden failure. The type, the tolerance and the scale of that slack are fixed with the constraint catalogue at M1.
2. An adiabatic kinetic reactor is a PFR with no energy stream, as probes 10 and 11 ran it. The zero-duty stream `E-R-101` and C2's "duty 0" wording go.
3. D0 works out which components to add and to remove by comparing the required species with `pkg.Components.Names` read back, not from a typed list.
4. Where the third specification of a partial condenser is a vent recovery, its goal starts at the value read at the converged state (0.585 on cs4), never at a literature value.
5. E1 lowers the column's iteration cap during the search (79 s against 7.6 s per failed point at caps of 10,000 and 1000). The cap and the multiple behind `eval_timeout_s` are fixed when D1 is built.
6. Structural writes (`NumberOfTrays`) are made with the solver running, outside the hold of the E1 sequence, because HYSYS ignores them under the hold.
7. The recycle sensitivity used in the search and D1's tolerance for "matches the oracle" follow the measured repeatability (1.9e-4 in conversion at sensitivity 1, 2.7e-3 at 10). The two values are fixed when D1 is built.
8. cs5: the absorber water S12 is written per unit of methanol feed; S1 is held (W15); C1.1 converts a grade in wt% to a mole fraction before it fills `run.purity_min`.
9. D1's cs4 manifest carries the condenser at 80 °C with its reason (W14 (e)).
10. RCY-1, the gas loop, is closed first in D1's protocol.

- Lands: rows C1.1, C2, D0, D1, D1.1, E1, G1; 7.1 (the E1 sequence), 7.4; 9.4 ("left to a milestone", items 3 and 5); schemas 2, 3; M1 cell.

### W17. Probe 13

One probe on copies of the oracle, run through COM: (1) the segment count of R-101 at 20, 40 and 80 (expected with both recycles closed: conversion 0.7500, then about 0.746 and 0.744; at a fixed reactor feed about 0.744 and 0.741), which also tests the write of `NumberOfSegments`; (2) T-101 at 25 to 29 stages with the oracle's three specifications, to apportion the reflux gap to Turton (subcooled reflux explains about a third of it).

## Part C. Corrections of fact applied with v0.8

No approval is needed for these; each is marked where it is made.

- The "visible against invisible failures" pattern is Foam-Agent's; CRAFTS is cited for the allowlisted router only (plan 7.5).
- Duss and Taylor (2018) is a paper on tray efficiency; it is no longer named as the source of the flooding equations (plan 7.3).
- The distillation paper linked as "Skogestad" in section 10.2 is Bonet et al. (2007).
- The HDA window of section 7.4 pools two process families: catalytic (575 to 650 °C, 2.5 to 6 MPa) and thermal (600 to 660 °C, 3.45 to 6.9 MPa gauge; Ullmann, restated). The windows are now given with their regime.
- "Zimmerman & York ... checked at M3": traced on 2026-11-26 (W12).
- The check sheet and the facts file keep the wording of 2026-11-13 for the rate law ("homogeneous"), now with its sources.
- `REFERENCE_LIST.md` (kept from the archived edits; all 102 entries exist): six corrections, and the sources of W12 are added.

## Open after this list

1. Which two saved cases Haochen opened in the GUI (asked on 2026-11-26). The plan's open item on his manual check is closed by the names together with W12 to W16. Added after the approval, as a record: answered on 2026-11-26; the files he reviewed are those the check sheet names, which closes the item (the entry "2026-11-26, after probe 13" under "What happened").
2. cs4: a sourced upper limit on per-pass conversion, the effluent limit (660 or 700 °C) and the volume bounds (W12; M2). Added after the approval, as a record: decision 15 (1) (plan section 9.7) settles the effluent limit at 655 °C at the exit of each bed of R-101, class `hard`, from Turton's Problem 13.11; the sourced cap on per-pass conversion and the volume bounds, now of the two bed volumes, stay open for M2.
3. cs4: T-101 re-based at 25 to 29 stages or kept at 42 (W13; after probe 13). Added after the approval, as a record: probe 13 has measured it (facts file section 16), and on 2026-11-26 Haochen decided to re-base T-101 at 25 to 29 stages (the same entry). Added after the approval, as a record: decision 15 (3) (plan section 9.7) fixes the count at 25 stages with the feed at stage 12, at the tray efficiency of 0.6 of decision 15 (2) (the entry "2026-11-26, decisions 15 and 16").
4. cs4: the hydrogen-to-aromatics ratio of the oracle is 4.840 on Heated Feed and 4.992 with the quench gas, against the hard minimum 5 of the schemas example (Turton's own streams give 4.851 and 5.004). Where the ratio is read, and whether the limit stays hard, is settled with the cs4 variables (M2).
5. cs4: the oracle lies on two bounds of the schemas example and outside a third (heater outlet 600 °C, recovery 0.99, E-102 outlet 38 °C against a 40 °C bound). A separate search base or changed bounds: M2.
6. The what-if design and the size of a material effect (W9; before M4).
7. The archived interactive guide (`agent_structure.html`) describes v0.7 in 34 of its 57 cards. It stays archived unless Haochen asks for a version written against v0.8.
8. Costing: the shipped correlation table cannot yet compute a vessel's pressure factor (blank cells are read as a factor 1), and Turton's wall-thickness formula has no temperature term, so a reactor wall at 650 to 700 °C is under-costed; a register entry at M2.
9. HYSYS's diphenyl reaction absorbs about five times the heat NIST data give (probe 10, test T6, against an independent balance; cause unknown). cs4 has no diphenyl; to be read in HYSYS before the side reaction is ever used.
10. Turton, 4th edition, to confirm on the page: pp. 151–156 (section 6.4.1, Table 6.6), pp. 800–804 (section 23.5.1, Table 23.1), pp. 414–416 (the stage count his own simulation of T-101 uses) and the heuristics table of chapter 11 (tray efficiencies). Added after the approval, as a record: checked on 2026-11-26 in the full text (the entry "2026-11-26, the book check"); the page ranges are confirmed by the book's index; pp. 414–416 are section 13.5, whose simulation of T-101 is a shortcut column with no stage count; the efficiency ranges are rule 4 of Table 11.14.

**Added after the approval (not approved when written; its three renderings were confirmed later that day): details left to a milestone while the list was applied.** Applying the list to the plan showed details it does not settle (for example whether C3.1's base-case rules run again after a G3 manifest edit, the type and tolerance of the outlet-flow slack, and how the what-if pass sits with A12c), and three of them needed a rendering (a candidate that is not searched is held at its manifest value, as a variable dropped at the screening is; a column takes its efficiency row by unit type; the register is rebuilt on a re-run with the stored decisions merged by entry id). Plan section 9.5 lists them under "Left to a milestone while the list was applied", each with its milestone; Haochen confirms or changes the three renderings; on 2026-11-26 he confirmed all three (the entry "2026-11-26, after probe 13"). The reference list also gained, after the approval, the HYSYS Customization Guide and four references for the methods of the engine (Morris 1991, Sobol' 1967, Ragonneau 2022, Deb et al. 2002), which the plan had used without an entry.

**Options not taken.** The archived gate (three checkpoints, three statuses, policy sheets, identity hashes): W6 takes its place. A search restarted on every bound edit ("successor search"): A17 and B3 stand. A stop for a rule-sized item far from its reference size: W3 records the gap and W11 reports it; no threshold is set.

## How the list was checked

Eight review lenses (plan, schemas, evidence and scripts, references, kinetics sources, model-credibility practice, agent systems, an independent reactor calculation), each followed by a second agent that re-derived or re-opened what the first reported; then four agents with different lenses (consistency with the approved plan, engineering, the case for the archived gate, completeness) attacked the draft of this list, and their findings were worked in. All 102 entries of the reference list were checked against publisher or registry records. No HYSYS run was made; W17 is the first. The evidence of the calculations is in `desk_checks_2026-11-26/`.
