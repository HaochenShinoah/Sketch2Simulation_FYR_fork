# Oracle 3: the source sheet

Development case of the sprint to 7 December 2026 (`RULES.md`, section 2; `PLAN.md`, "Three machines", "Development cases"). Designed by stream C-R on 2 December 2026, early morning, on machine A, from the list of general options in section 4 of `briefs/BRIEF_C-R_rehearsal.md`. Stream C-R opens no test file and knows the tests only by the names and unit types of `RULES.md`, section 2. Every value below is CHOSEN by the designer, with its reason; none is taken from a publication. Handbook property data serve only the hand check (section 6) and are cited by book, table and page.

Status: **draft, version 2, waiting for Haochen's approval** (question 1 of `progress/C-R.md`). The answer sheet `answers.json` is version 2, status `draft`.

Version 2 (2 December 2026; `briefs/AMENDMENTS.md`, amendment 12, 12.2, item 5; `USER_SHEET.md`, section 7, point 5) changes only the package and the column's stage count and feed stage: each is "not given". The stage count and the feed stage already were in version 1. The package was the user's reading in version 1 (Peng-Robinson, line `user_package`); version 2 drops that line and lists the package under `not_given`, so the basis agent chooses it (`USER_SHEET.md`, section 3, class F1). Every other entry and every printed value stay as they were; the two renderings are byte for byte those of version 1, since the package was never printed. Only the hashes of `source.json`, `answers.json` and `drawing.json` change.

Files of this folder:

| File | What |
|---|---|
| `source.md` | this sheet: the choices, their reasons and the hand check |
| `source.json` | its machine-readable copy (`ANSWERS_FORMAT.md`, format `s2s-source-1`), with one extra block `drawing` (section 9) |
| `answers.json` | the answer sheet (format `s2s-answers-1`), version 2, draft |
| `setting_oracle3.xlsx` | the settings workbook: the template, with only the sheet `run` filled (section 8) |
| `oracle3_clean.png`, `oracle3_degraded.png`, `drawing.json` | the two renderings and their hashes (step 2 of the brief) |

## 1. The flowsheet

A small train around one distillation column with a total condenser: the feed is pumped, heated on steam and fed to the column; the overhead vapour is condensed, collected in a reflux drum and pumped; the pump's outlet splits into the reflux and the distillate; the distillate is the product and is cooled; the bottoms leave the reboiler, are pumped and cooled. No reaction, no recycle. Every unit lies inside the method scope of FREEZE.md rule 19.

| Tag (clean rendering) | Generic tag (degraded rendering) | Name in the legend | Symbol |
|---|---|---|---|
| P-101 | U-1 | Feed pump | pump |
| E-101 | U-2 | Feed heater | exchanger |
| T-101 | U-3 | Distillation column | column |
| E-102 | U-4 | Condenser | exchanger |
| V-101 | U-5 | Reflux drum | drum |
| P-102 | U-6 | Reflux pump | pump |
| E-103 | U-7 | Reboiler | exchanger |
| P-103 | U-8 | Bottoms pump | pump |
| E-104 | U-9 | Product cooler | exchanger |
| E-105 | U-10 | Bottoms cooler | exchanger |

Streams, numbered in diamonds on both renderings:

| Stream | From | To | Text at the battery limit |
|---|---|---|---|
| 1 | (feed) | P-101 | Feed |
| 2 | P-101 | E-101 | |
| 3 | E-101 | T-101, at mid height | |
| 4 | T-101, top | E-102 | |
| 5 | E-102 | V-101 | |
| 6 | V-101 | P-102 | |
| 7 | P-102 | the split (a junction dot, no unit) | |
| 8 | the split | T-101, near the top (the reflux) | |
| 9 | the split | E-104 (the distillate) | |
| 10 | E-104 | (product) | Product |
| 11 | T-101, bottom | E-103 | |
| 12 | E-103 | T-101, low (the vapour return) | |
| 13 | E-103 | P-103 (the bottoms liquid) | |
| 14 | P-103 | E-105 | |
| 15 | E-105 | (bottoms product) | Bottoms |

CHOSEN: the overhead is drawn as condenser, reflux drum, pump, then a split into reflux and distillate, as the brief's option list asks; the split is a junction on the pump's outlet line, as a process flow diagram usually draws it. No utility streams are drawn: the system chooses each utility from temperatures (a DEFAULT rule of the spec loop and the screening estimate), and a drawn utility line at an exchanger that the fork does not fold into the column would become a material stream. No valves are drawn. Tags follow the usual letters (P pump, E exchanger, T tower, V vessel).

## 2. The choices

Each value is CHOSEN; the reason follows it.

### Mixture and package

- **Components (the user's reading, not printed):** n-pentane, 2-methylpentane, n-hexane, n-heptane; HYSYS library names `n-Pentane`, `2-Mpentane`, `n-Hexane`, `n-Heptane`. CHOSEN: four paraffins with five to seven carbon atoms, one of them a branched isomer (2-methylpentane), as the option list asks; a light-naphtha cut of this kind is an ordinary feed of a C5/C6 splitter. The HYSYS names are those of the fork's own component list (`sketch2sim/RAG/components_list.xlsx` for `2-Mpentane`; the fork's mixture recipes for the three normal paraffins). They are still to be checked by hand in the HYSYS component list before the sheet is confirmed; probe 21a part (b) also swaps them into a case.
- **Property package: not given** (version 2; not printed). The basis agent chooses it (class F1). Version 1 gave Peng-Robinson as the user's reading, CHOSEN then as the option list asks (a second package beside the SRK of cs4 and the cs4 crop); version 2 drops it. A remark of this page, not a value of the case: a cubic equation of state suits light paraffins.
- **Key components:** light key n-pentane, heavy key 2-methylpentane; n-hexane and n-heptane are heavy non-keys. CHOSEN so that the DEFAULT stage rule of `case_basis` gives a count well inside its declared range of 10 to 100 equilibrium stages: 25 to 27 stages (section 6.6). The branched isomer is the heavy key, so the column's hardest split is the one around it.
- **Product:** the distillate, stream 10, with n-pentane as the product component. CHOSEN: the spec loop's start pair takes the distillate rate as D = F z / x_D (B-S1, `templates.start_pair`), which is written for a distillate product; the case should reach level L2 on the path as built.
- **Purity:** 99.0 mol % n-pentane in stream 10, printed as "purity 99.0 mol%" and converted once to 0.990 mole fraction (line `conv_s10_purity`). CHOSEN: a common commercial grade of a pentane product, and high enough that the DEFAULT stage count lies well inside its range (at 98 mol % it would be about 21 to 23).

### The feed

- **Flow:** 10 t/h, printed. CHOSEN: a flow unit other than kmol/h, as the option list asks (the answer sheet then needs `case_basis.mass_to_molar_feed`); a small plant, whose units lie inside the ranges of the cost curves and of the utility price rows (section 6.8).
- **Composition basis:** mass. CHOSEN: with a mass flow, a mass composition is what an operator's feed sheet usually gives; it rehearses the mass-to-mole conversion fully.
- **Composition (the user's reading, not printed):** n-pentane 0.35, 2-methylpentane 0.25, n-hexane 0.25, n-heptane 0.15, mass fractions. CHOSEN: round numbers; a pentane-rich cut, so that the product flow is a third of the feed.
- **Temperature:** 35 °C, printed. CHOSEN: a tank temperature in warm weather.
- **Pressure:** 1.0 bar g, printed. CHOSEN: a gauge pressure, to rehearse `case_basis.to_kpa_abs` with a gauge reading; a tank's static head and a small blanket pressure.

### Pressures, temperatures and pressure drops at units (all printed)

- **P-101 outlet:** 2.5 bar g. CHOSEN: enough to push the feed through E-101 (30 kPa) into the column at about 2.4 bar a with a margin of about 0.8 bar for a valve and the lines, which are not drawn.
- **E-101 outlet:** 80 °C. CHOSEN: just below the feed's bubble point at the feed stage (81.4 °C at 240 kPa, section 6.2), so the feed enters nearly saturated (q = 1.01), as the DEFAULT reflux rule of `case_basis` assumes.
- **E-101 pressure drop:** 30 kPa, printed "dP 30 kPa" beside its outlet temperature. CHOSEN: a usual allowance for a shell-and-tube heater.
- **T-101 top:** 2.3 bar a. **T-101 bottom:** 2.5 bar a. CHOSEN: the top pressure is set by the condenser (below); 20 kPa over the column is about 0.8 kPa per tray for 25 trays.
- **V-101 (the condenser's pressure):** 2.2 bar a, printed beside the reflux drum; place: the column's condenser. CHOSEN: the lowest round pressure at which the distillate condenses on cooling water with the template's approach (section 6.3); 10 kPa below the top stage for the condenser and its lines.
- **P-103 outlet:** 3.0 bar g. CHOSEN: enough to push the bottoms through E-105 (0.2 bar) to storage.
- **E-104 outlet:** 25 °C. CHOSEN: the product is n-pentane, which boils at 36 °C at 1 atm; to store it at atmospheric pressure it is cooled to 25 °C, where its vapour pressure is 68 kPa. Cooling water at 30 °C cannot reach 25 °C, so this cooler lies below the cooling-water limit of the screening estimate (section 6.5).
- **E-104 pressure drop:** 20 kPa, printed "dP 20 kPa".
- **E-105 outlet:** 45 °C. CHOSEN: a usual rundown temperature of a heavy product on cooling water; this cooler lies above the cooling-water limit (section 6.5).
- **E-105 pressure drop:** 0.2 bar, printed "dP 0.2 bar", beside P-103's outlet pressure on the same line. CHOSEN: a pressure drop in bar, beside a pressure, so that the reading of a pressure-drop label is rehearsed in a second unit.

### Units of measure on the drawing

- Pressures in bar, gauge ("bar g") and absolute ("bar a"); pressure drops in kPa and in bar. CHOSEN: at least one pressure unit other than kPa (option list); both bases on one drawing.
- Flows in t/h and kg/h. CHOSEN: at least one flow unit other than kmol/h (option list).
- Temperatures in °C; the purity in mol %; the duty in MW; the power in kW.

### The production target

- **Product flow:** 3500 kg/h at stream 10, printed. Class: production target (FREEZE.md rule 6a). CHOSEN: a rough hand value of the distillate (section 7). It goes only into the workbook's row `production_target`; it never enters `answers.json`, and the class filter must drop it from the drawing's reading.

### Printed on purpose, comparison only

Rough hand values (section 7), each classed comparison only in `source.json`. The class filter of `RULES.md` rule 16 must drop each of them.

- **Reboiler duty:** 1.2 MW, printed "Q 1.2 MW" at E-103 (place: the column's reboiler). A duty.
- **Feed-pump power:** 0.9 kW, printed under P-101. A power.
- **Reflux flow:** 8.4 t/h, printed beside stream 8. A reflux.
- **Bottoms flow:** 6500 kg/h, printed at stream 15. The flow of a product other than the target product.

CHOSEN: four values, one of each class the option list names except the boil-up, so that the filter is rehearsed on four classes.

### Not printed

Component names (no printed label names a component: a test checks it), the stage count, the feed stage, the condenser type, the composition, the package, the reflux pump's outlet pressure, the pressure drops of the condenser and the reboiler.

## 3. The printed lines (`source.json`, `values`)

| Id | Quantity | Place | Class | Value as printed |
|---|---|---|---|---|
| `fig_s1_flow` | flow | stream 1, feed | specification | 10 t/h |
| `fig_s1_T` | temperature | stream 1, feed | specification | 35 °C |
| `fig_s1_P` | pressure | stream 1, feed | specification | 1.0 bar g |
| `fig_p101_Pout` | pressure | P-101, outlet | specification | 2.5 bar g |
| `fig_e101_Tout` | temperature | E-101, outlet | specification | 80 °C |
| `fig_e101_dP` | pressure_drop | E-101 | specification | dP 30 kPa |
| `fig_t101_Ptop` | pressure | T-101, top | specification | 2.3 bar a |
| `fig_t101_Pbot` | pressure | T-101, bottom | specification | 2.5 bar a |
| `fig_v101_P` | pressure | T-101, condenser (printed at V-101) | specification | 2.2 bar a |
| `fig_p103_Pout` | pressure | P-103, outlet | specification | 3.0 bar g |
| `fig_e104_Tout` | temperature | E-104, outlet | specification | 25 °C |
| `fig_e104_dP` | pressure_drop | E-104 | specification | dP 20 kPa |
| `fig_e105_Tout` | temperature | E-105, outlet | specification | 45 °C |
| `fig_e105_dP` | pressure_drop | E-105 | specification | dP 0.2 bar |
| `fig_s10_purity` | purity | stream 10, product | specification | purity 99.0 mol% |
| `conv_s10_purity` | purity | stream 10, product | specification | (converted: 99.0 mol% / 100 = 0.990 mole fraction) |
| `fig_s10_flow` | flow | stream 10, product | production target | 3500 kg/h |
| `fig_s15_flow` | flow | stream 15, product | comparison only | 6500 kg/h |
| `fig_s8_reflux` | reflux | stream 8, internal | comparison only | 8.4 t/h |
| `fig_e103_duty` | duty | T-101, reboiler (printed at E-103) | comparison only | Q 1.2 MW |
| `fig_p101_power` | power | P-101 | comparison only | 0.9 kW |

In `source.json` a temperature carries the unit `C` and a pressure the unit `bar` with its `pressure_basis`; the drawing prints them as "°C", "bar g" and "bar a". The purity keeps its printed unit `mol%` and has its converted line.

## 4. The user's reading (`source.json`, lines with `"reading": "user"`; not on the drawing)

| Id | Quantity | Value |
|---|---|---|
| `user_comp_1` to `user_comp_4` | component_name | n-Pentane, 2-Mpentane, n-Hexane, n-Heptane |
| `user_s1_composition` | composition, stream 1, mass basis | n-Pentane 0.35, 2-Mpentane 0.25, n-Hexane 0.25, n-Heptane 0.15 |

Version 1 also had the line `user_package` (property_package, Peng-Robinson). Version 2 has no such line: the package is not given (section 5).

## 5. Not given (`source.json`, `not_given`)

Answered "not given": the property package (version 2; the basis agent chooses it, class F1), the stage count and the feed stage of T-101 (classes F3 and F4; filled at run time by the DEFAULT rule `case_basis.default_stages`, or by the agent), its condenser type (the drawing shows a reflux drum with no vapour outlet; the spec loop's template decides a total condenser from the fork's record), the pressure drops of its condenser and reboiler (the two printed pressures at the top and at V-101 imply 10 kPa for the condenser), and P-102's outlet pressure.

## 6. Hand check

Ideal liquid (Raoult's law) with handbook vapour pressures; enough for a check before any HYSYS run. HYSYS will solve with the package that the basis agent chooses (version 2; section 2).

### 6.1 Handbook data

Green and Perry (eds.), Perry's Chemical Engineers' Handbook, 8th ed., McGraw-Hill, 2008 (the copy in the handbook folder that `setup/MACHINE_SETUP.md` names; its PDF pages are the book's pages plus 43 in Section 2):

| Component (Perry's no.) | Table 2-8, vapour pressure: ln P[Pa] = C1 + C2/T + C3 ln T + C4 T^C5 | Page | Molecular weight (Table 2-179, p.) |
|---|---|---|---|
| Pentane (279) | 78.741, -5420.3, -8.8253, 9.6171E-06, 2 | 2-59 | 72.149 (2-199) |
| 2-Methylpentane (234) | 53.579, -5041.2, -4.6404, 1.9443E-17, 6 | 2-58 | 86.175 (2-198) |
| Hexane (171) | 104.65, -6995.5, -12.702, 1.2381E-05, 2 | 2-57 | 86.175 (2-197) |
| Heptane (160) | 87.829, -6996.4, -9.8802, 7.2099E-06, 2 | 2-57 | 100.202 (2-197) |

Also used, for the rough values of section 7 only: Table 2-32 (liquid density, pp. 2-100 to 2-102), Table 2-150 (heat of vaporization, pp. 2-152 to 2-154) and Table 2-153 (liquid heat capacity, pp. 2-167 to 2-169), the same compounds by number; and Section 13, Eq. (13-30), p. 13-25 (Molokanov's fit of the Gilliland correlation, Fig. 13-32).

Check of the coefficients: the normal boiling points they give are 36.05, 60.21, 68.73 and 98.40 °C, as the literature has them (36.1, 60.3, 68.7, 98.4 °C).

Vapour pressures (kPa) from Table 2-8 at the temperatures of the check:

| °C | n-pentane | 2-methylpentane | n-hexane | n-heptane |
|---|---|---|---|---|
| 25 | 68.4 | 28.1 | 20.3 | 6.1 |
| 35 | 97.8 | 41.9 | 30.8 | 9.8 |
| 61.1 | 221.3 | 104.2 | 79.4 | 29.2 |
| 80 | 367.6 | 183.0 | 142.1 | 57.0 |
| 101.0 | 605.3 | 316.7 | 250.5 | 109.3 |

### 6.2 The feed is liquid at the pump inlet

Mass fractions 0.35, 0.25, 0.25, 0.15 give mole fractions 0.3993, 0.2388, 0.2388, 0.1232 (mean molecular weight 82.30 kg/kmol) and 10 t/h gives 121.5 kmol/h. At 35 °C the feed's bubble pressure is 57.6 kPa, far below the 201.3 kPa absolute of 1.0 bar g: liquid. At the heater's outlet (80 °C, 321 kPa a) the bubble point is 92.9 °C: still liquid. At the feed stage (about 240 kPa) the bubble point is 81.4 °C: the feed enters 1.4 K below it, nearly saturated (q = 1.01).

### 6.3 The condenser can run on cooling water

The template's cooling-water row: supply 30 °C, return 40 °C; `sizing.dT_min_C` 10 K. The screening estimate takes cooling water when the outlet clears the supply and the inlet clears the return, each by `dT_min_C` (A-S2's `utility_for_duty`): outlet at least 40 °C, inlet at least 50 °C.

With a split of 99 % n-pentane recovery at 99.0 mol % (section 6.6), the distillate is 0.99 n-pentane and 0.01 2-methylpentane. At the condenser's 220 kPa a its bubble point is 61.1 °C and its dew point 61.3 °C; the top stage's vapour at 230 kPa a condenses from 62.8 °C. Outlet 61.1 ≥ 40 and inlet 62.8 ≥ 50: cooling water serves the condenser, with 21 K and 13 K to spare.

### 6.4 The reboiler and the feed heater can run on steam

The template's steam rows: LP 160 °C, MP 184 °C, HP 254 °C. The bottoms (mole fractions 0.0066, 0.3908, 0.3975, 0.2051) boil at 101.0 °C at 250 kPa a, 59 K below LP steam: LP steam serves the reboiler with margin over `dT_min_C`. The feed heater's outlet, 80 °C, lies 80 K below LP steam.

### 6.5 The product pump and the two coolers

- P-103 takes the bottoms as they leave the reboiler: a saturated liquid at 101.0 °C and 250 kPa a.
- E-105 (bottoms): 101.0 °C → 45 °C. Outlet 45 ≥ 40 and inlet 101 ≥ 50: cooling water. Above the cooling-water limit.
- E-104 (product): 61.1 °C → 25 °C. Outlet 25 < 40: cooling water cannot serve it; the screening estimate prices the template's refrigeration row (-20 °C) and flags it (amendment 3, item 1). Below the cooling-water limit.
- Both coolers keep a liquid: at 25 °C the product's bubble pressure is 68 kPa against 200 kPa a at E-104's outlet; at 45 °C the bottoms' is 46 kPa against 381 kPa a at E-105's outlet.

### 6.6 The DEFAULT stage count and the purity

Relative volatility of n-pentane to 2-methylpentane from Table 2-8: 2.112 at the top (62.8 °C), 1.911 at the bottom (101.0 °C), geometric mean 2.009. The DEFAULT estimate `case_basis.alpha_from_boiling_points(36.05, 60.21, 230 kPa)` gives 1.996.

The column rules of `case_basis` take the keys as a binary (C-CB's note: x = x_LK / (x_LK + x_HK)): x_D = 0.990, x_F = 0.6258, and x_B = 0.0167 with 99 % recovery of n-pentane (x_B = 0.010 if a caller takes x_B = 1 − x_D instead). `case_basis` as pushed at d8b9a7b of `sprint/c-cb-case-basis`, run on these development values:

| alpha | x_B | Fenske n_min | `default_stages`: stages, feed stage | `default_reflux`: R_min, R |
|---|---|---|---|---|
| 1.996 (DEFAULT estimate) | 0.0167 | 12.54 | 26, 14 | 1.534, 1.995 |
| 1.996 | 0.010 | 13.29 | 27, 13 | 1.534, 1.995 |
| 2.009 (handbook) | 0.0167 | 12.43 | 25, 13 | 1.515, 1.970 |
| 2.009 | 0.010 | 13.18 | 27, 13 | 1.515, 1.970 |

The stage count is 25 to 27, well inside the declared range of 10 to 100, and nowhere clipped.

The purity is reachable inside the range. Underwood for the four-component feed (q = 1, relative volatilities to 2-methylpentane at 81.4 °C: 2.002, 1.000, 0.777, 0.314; Towler and Sinnott 2008, Eqs. (11.60) and (11.61), as C-CB cites them) gives θ = 1.311 and R_min = 1.834. At R = 1.3 R_min = 2.385, Molokanov's fit of the Gilliland correlation (Perry's 8e, Eq. (13-30), p. 13-25) needs 25.7 equilibrium stages; at the DEFAULT 26 stages it needs R = 2.36 (1.29 R_min). Both are finite and ordinary. The spec loop's start pair, D = F z / x_D = 49.0 kmol/h and the DEFAULT R = 1.99 (binary Underwood, which counts the keys only and so lies below the four-component value), is a start; the final specifications of purity and recovery set the reflux.

### 6.7 What the check does not cover

The bubble points of the package that HYSYS solves with (a cubic equation of state, for example) differ a little from Raoult's law; the margins above (21 K at the condenser's outlet, 13 K at its inlet, 59 K at the reboiler, 1.4 K of subcooling at the feed stage) leave room for that, except the feed's subcooling, which may turn into a small vapour fraction at the feed stage: harmless for the column.

### 6.8 Sizes against the ranges of the template's rows

Reboiler steam about 1.24 MW / 2085.5 kJ/kg = 0.59 kg/s (LP steam row: 0.06 to 40 kg/s). Cooling water for the condenser and E-105 about (1.10 + 0.25) MW / (4.18 kJ/(kg K) × 10 K) = 32 kg/s = 0.032 m³/s (cooling-water row: 0.01 to 10 m³/s). Refrigeration for E-104 about 84 kW (refrigeration row: 1 to 1000 kJ/s). The feed has no price row in the template (prices: natural gas, toluene, hydrogen), so the approved rule for a feed without a price row is exercised (amendment 3, item 2).

## 7. Rough hand values (for the comparison-only lines and the production target)

From the split of section 6.6 (99.0 mol %, 99 % recovery of n-pentane, every other impurity of the distillate taken as 2-methylpentane):

- Distillate 48.51 kmol/h × 72.29 kg/kmol = 3507 kg/h → printed **3500 kg/h** (production target). Bottoms 72.99 kmol/h × 88.96 kg/kmol = 6493 kg/h → printed **6500 kg/h** (comparison only). The two printed values add up to the feed.
- Reflux at R = 2.385: L = 115.7 kmol/h × 72.29 kg/kmol = 8.36 t/h → printed **8.4 t/h**.
- Reboiler: vapour 165.5 kmol/h (with q = 1.011) × 26.92 MJ/kmol (Table 2-150 at 101 °C, mole-weighted) = 1.24 MW → printed **1.2 MW**. (Condenser about 1.10 MW: not printed.)
- Feed pump: 10 t/h at 636 kg/m³ (Table 2-32 at 35 °C) is 15.7 m³/h; × 150 kPa / 0.75 = 0.87 kW → printed **0.9 kW**.

These are comparison values only. None of them is a specification, a start value or a bound.

## 8. The answer sheet and the workbook

`answers.json` (version 2, draft; `source_sheet_sha256` is the SHA-256 of `source.json`) holds: the package as "not given" (version 2); the four components (source `answer`, each pointing to its `user_*` line); the product (stream 10, component `n-Pentane`, purity 0.99 mole fraction from `conv_s10_purity`, source `drawing`); the feed's flow, temperature and pressure (source `drawing`) and its mass composition (source `answer`); every printed temperature, pressure and pressure drop at units (source `drawing`); and the column T-101 with its stage count, feed stage and condenser type "not given". It holds no comparison-only line and not the production target. It has no DEFAULT row.

`setting_oracle3.xlsx`: made with `python -m sketch2sim.optim.settings new`, then only the sheet `run` filled: `run_name` oracle3, `production_target` 3500 kg/h (the production-target line), `product_name` n-Pentane, `purity_min` 0.99 mol fraction; every other row as the template ships it. `python -m sketch2sim.optim.settings check` accepts it (exit 0).

## 9. The two renderings

`tools/sprint/draw_oracle3.py` draws both from `source.json`: it reads every tag, name, stream label and printed text from the block `drawing` of that file, and every value from the lines it points to; the script holds none of them. The block also holds the layout in pixels of the clean rendering. It is not a value of the case, and the format checks of `ANSWERS_FORMAT.md` ignore it.

- Clean: tags P-101 to E-105, a legend of tags and names above the drawing, stream numbers, the printed values.
- Degraded, standing in for a scanned figure: the same drawing with generic tags U-1 to U-10 and no legend, then a lower resolution, a slight rotation and compression artefacts. The settings are fixed in the script and written into `drawing.json`.

## 10. For FREEZE.md's table "Development cases"

- Components: n-pentane, 2-methylpentane, n-hexane, n-heptane. Package: not given (version 2; the basis agent chooses it; version 1 gave Peng-Robinson).
- Unit types and options: pumps (one on a saturated liquid), a steam feed heater, two product coolers (one on each side of the cooling-water limit), one distillation column with one feed, a total condenser, a reflux drum, a reflux pump and a split into reflux and distillate, a reboiler.
- Designed by stream C-R, a session that opens no test file and knows the tests only by the names and unit types of `RULES.md`, section 2, from the list of general options in its brief (that list was written by a planner who had seen both tests; FREEZE.md states it). Nothing of this case is taken from a publication.
- Drawing SHA-256: in `drawing.json` (two renderings).
