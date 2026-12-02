# Sources of the cs4 user sheet (version 1)

Repository path: `docs/optimization/sprint/dev_cases/cs4/SOURCES.md`. Written by the custodian of the cs4 sheet (`progress/CUSTODIAN.md`) on 2 December 2026, under `USER_SHEET.md` and `briefs/BRIEF_CUSTODIAN_cs4_sheet.md`. No page image and no text extract of the book is in this folder; each value is given with its page.

The workbook `setting_cs4.xlsx` is **version 1**: it was made with `settings new` from the template of today, which still holds rows written for cs4 (`USER_SHEET.md`, section 1). It is for part tests only. Version 2 is made from A-S2's general template (part P12b) when the advising session names its commit; only version 2 or later may feed a chain run of record. The rows this sheet changed are listed under "Workbook rows changed".

## The book and the copy

- Book: R. Turton, R. C. Bailie, W. B. Whiting, J. A. Shaeiwitz, D. Bhattacharyya, *Analysis, Synthesis, and Design of Chemical Processes*, 4th edition (Prentice Hall).
- Copy read: `C:\work\Sketch2Simulation_FYR_fork\docs\optimization\Turton's Fourth Edition.pdf` (git-ignored), 66,800,369 bytes, SHA-256 `e87d786fa7bfc60498888292b35667c7930039b59312a316ff01abc247c27929`, 1306 pages.
- Pages: "PDF p." is the physical page of that file as a viewer counts it (1-based). The copy prints no page numbers and has no page labels, so the column "printed page" reads "none" in every row.
- Lines: in text, the line on the rendered page counted from the top of the main text, a displayed equation counting as one line. In a table: the table number, the row as the book labels it, and the column.
- The drawing `images/cs4.png` is the book's Figure 1.3 (PDF p. 51), the skeleton flow diagram of the case: units, stream numbers 1 to 19, the names of the feeds and products, utility tags, and no stream value.

## Which text is the problem statement, and why

- **Problem statement: Problem 13.11 (PDF p. 482, lines 1 to 12).** It sets the case's design task: the reactor R-101 of the flowsheet of Figure 1.5 (the same flowsheet as the drawing, Figure 1.3), simulated with a printed catalytic rate law and kept under a printed highest temperature. It builds on Problem 13.7 (PDF p. 481), which asks for the whole flowsheet to be simulated.
- **The purity of the product: Example 13.2 (PDF p. 434, line 38).** Problem 13.11 states no product purity. Example 13.2 states, for the benzene column of the same flowsheet (Figure 1.5), the purity that the benzene product must have. It is the only text of the book found that states this requirement; it is used as part of the problem statement (question Q1 below). Table 1.5's stream 15 gives the same purity as a solved result (105.2 / 105.6 = 0.996), which is not used.
- **The equation of the reaction: Table 6.6 (PDF p. 192), row "Reaction Stoichiometry".** Problem 13.11 names the reaction (the catalytic hydrodealkylation of toluene, line 3) but prints no equation. Table 6.6, the book's table of reaction data for this process, prints it, and states that there are no side reactions and that the reaction is kinetically controlled, which agrees with the single law of Problem 13.11. Figure 1.1 (PDF p. 47) prints the same equation under the block flow diagram of the process. The two agree (question Q2).
- **Stream table: Table 1.5 (PDF p. 56).** Its caption names Figure 1.3 and Figure 1.5. Used: the feed lines, columns 1 (toluene) and 3 (hydrogen), and the mass flow of column 15 (the benzene product) as the production target. Every other line is a solved result of the published design and is classed comparison only in `source.json`.
- **Not used, though they print the same feed values:** Table 13.2 (PDF p. 452), the feed specifications of the book's own simulation (Section 13.5), which agree with Table 1.5's feed lines; Figure 1.1 (PDF p. 47), whose feed and product mass flows agree with Table 1.5. The book's own simulation inputs (Tables 13.1 and 13.2) stay out (`BRIEF_CUSTODIAN_cs4_sheet.md`, section 4).

### Why the rate law of Problem 13.11, from the pages alone

The book prints two rate laws for this reaction: in Problem 13.11 (PDF p. 482) and in Table 23.1 (PDF p. 842).

1. Problem 13.11 is the text that sets the design task of the case's reactor: it asks for the reactor of Figure 1.5 to be simulated with its law (line 8), and its law is that of the catalytic reaction (line 3) in a packed bed (line 8). The case's reactor R-101 is that catalytic packed bed.
2. Table 23.1 belongs to Section 23.5.1 (PDF p. 842), a study of replacing the catalytic reactor of the process by a noncatalytic one; its law is the thermal (noncatalytic) one, with its own temperature range. It describes another reactor than the case's.
3. Example 6.5 (PDF p. 196) prints an activation energy of the reaction that agrees with the exponent of Problem 13.11: 17814 K x 8.314 J/(mol K) = 148.1 kJ/mol. Table 23.1's exponent is a different number.

## Values of the sheet

Text types: "problem statement", "stream table, feed line", "stream table, production target". Printed page: none in this copy (see above).

| # | File | Id or key | Quantity | Value | Unit | PDF p. | Printed p. | Line or table cell | Text type |
|---|---|---|---|---|---|---|---|---|---|
| 1 | answers.json | a01 (source p14) | component_name | Hydrogen | | 56 | none | Table 1.5, row "Hydrogen" of the component flowrates, columns 1 and 3; HYSYS library name: the user's reading | stream table, feed line |
| 2 | answers.json | a02 (p15) | component_name | Methane | | 56 | none | Table 1.5, row "Methane", columns 1 and 3; HYSYS name: user's reading | stream table, feed line |
| 3 | answers.json | a03 (p16) | component_name | Benzene | | 56 | none | Table 1.5, row "Benzene", columns 1 and 3; HYSYS name: user's reading | stream table, feed line |
| 4 | answers.json | a04 (p17) | component_name | Toluene | | 56 | none | Table 1.5, row "Toluene", columns 1 and 3; HYSYS name: user's reading | stream table, feed line |
| 5 | answers.json | product.stream, product.component | product | stream 15, Benzene | | 434; 51 | none | Example 13.2, line 38 (the benzene product); the drawing labels stream 15 "Benzene" (Figure 1.3) | problem statement |
| 6 | answers.json | a05 = product.purity (p12, converted from p11) | purity | 0.996 (printed 99.6) | fraction, mole basis (printed mol%) | 434 | none | Example 13.2, line 38; 99.6 / 100 = 0.996 | problem statement |
| 7 | answers.json | a06 (p03) | flow, stream 1 | 108.7 | kmol/h | 56 | none | Table 1.5, row "Mole Flow (kmol/h)", column 1 | stream table, feed line |
| 8 | answers.json | a07 (p05, converted from p04) | composition, stream 1 | Toluene 1.0; Hydrogen, Methane, Benzene 0.0 | fraction, mole basis | 56 | none | Table 1.5, rows "Hydrogen", "Methane", "Benzene", "Toluene" of the component flowrates (kmol/h), column 1; 108.7 / 108.7 = 1.0 | stream table, feed line |
| 9 | answers.json | a08 (p01) | temperature, stream 1 | 25 | C | 56 | none | Table 1.5, row "Temperature (°C)", column 1 | stream table, feed line |
| 10 | answers.json | a09 (p02) | pressure, stream 1 | 1.90 (written 1.9) | bar, absolute (Q3) | 56 | none | Table 1.5, row "Pressure (bar)", column 1 | stream table, feed line |
| 11 | answers.json | a10 (p08) | flow, stream 3 | 301.0 | kmol/h | 56 | none | Table 1.5, row "Mole Flow (kmol/h)", column 3 | stream table, feed line |
| 12 | answers.json | a11 (p10, converted from p09) | composition, stream 3 | Hydrogen 0.950166; Methane 0.049834; Benzene, Toluene 0.0 | fraction, mole basis | 56 | none | Table 1.5, component rows, column 3: 286.0 / 301.0 = 0.950166; 15.0 / 301.0 = 0.049834 | stream table, feed line |
| 13 | answers.json | a12 (p06) | temperature, stream 3 | 25 | C | 56 | none | Table 1.5, row "Temperature (°C)", column 3 | stream table, feed line |
| 14 | answers.json | a13 (p07) | pressure, stream 3 | 25.5 | bar, absolute (Q3) | 56 | none | Table 1.5, row "Pressure (bar)", column 3 | stream table, feed line |
| 15 | answers.json | property_package | | not given | | | | not printed in the problem statement (the model the book used for its own results is comparison only, F1) | |
| 16 | answers.json | columns: T-101 stages, feed_stage, condenser_type | | not given | | | | not printed in the problem statement | |
| 17 | reactions.json | reactions[0].name, type | reaction | hydrodealkylation of toluene; kinetic | | 482 | none | Problem 13.11, lines 3-4 (the catalytic reaction, kinetically controlled) | problem statement |
| 18 | reactions.json | reactions[0].stoichiometry | stoichiometry | Toluene -1, Hydrogen -1, Benzene +1, Methane +1 | | 192 (also 47) | none | Table 6.6 (caption p. 191), row "Reaction Stoichiometry"; Figure 1.1, the reaction line under the diagram; the reaction named in Problem 13.11, line 3 (Q2) | problem statement |
| 19 | reactions.json | reactions[0].base_component | | Toluene | | 482 | none | Problem 13.11, line 5: the law gives the rate of toluene | problem statement |
| 20 | reactions.json | kinetics.orders | order | Toluene 1; Hydrogen 0.5 | | 482 | none | Problem 13.11, line 5 (displayed equation) | problem statement |
| 21 | reactions.json | kinetics.rate_basis | | reactor_volume | | 482 | none | Problem 13.11, line 5: the rate is per m3 of reactor | problem statement |
| 22 | reactions.json | kinetics.regime; kinetics.reactor (unit_id, catalyst) | | heterogeneous_catalytic; R-101, catalyst true | | 482; 51 | none | Problem 13.11, line 3 (catalytic) and line 8 (packed bed); R-101 is the reactor's label on the drawing | problem statement |
| 23 | reactions.json | parameter_sets[0].constants.k0 | pre-exponential factor | 2.833 x 10^7 (written 28330000.0) | m^1.5/(kmol^0.5 s) | 482 | none | Problem 13.11, line 7 (displayed equation) | problem statement |
| 24 | reactions.json | parameter_sets[0].constants.E_over_R | activation temperature in the exponent | 17814 | K | 482 | none | Problem 13.11, line 7 (displayed equation: the exponent is -17814 / T(K)) | problem statement |
| 25 | reactions.json | parameter_sets[0].role, fitted_range | | unknown, unknown | | 482 | none | Problem 13.11 states neither the origin of the constants nor a range | problem statement |
| 26 | reactions.json | limits[0] lim01 | temperature, max, R-101 | 655 | C | 482 | none | Problem 13.11, lines 9-10 (the highest temperature in the reactor) | problem statement |
| 27 | setting_cs4.xlsx | run.run_name | | cs4_chain | | | | set by the brief, section 5, step 6; not a value of the case | |
| 28 | setting_cs4.xlsx | run.production_target (source p13) | flow of the product | 8210 (printed 8.21 t/h) | kg/h | 56 | none | Table 1.5, row "Mass Flow (tonne/h)", column 15; 8.21 t/h x 1000 kg/t = 8210 kg/h | stream table, production target |
| 29 | setting_cs4.xlsx | run.product_name | | Benzene | | 434; 51 | none | as row 5 | problem statement |
| 30 | setting_cs4.xlsx | run.purity_min | purity | 0.996 | mol fraction | 434 | none | as row 6 | problem statement |

### Workbook rows changed

Sheet `run` only: `run_name`, `production_target` (value, unit `kg/h`, source cell), `product_name` (value, source cell), `purity_min` (value, source cell). Every other row of every sheet is as the template ships it, including `run.operating_hours` and every row of `utilities`, `prices` and `economics` (origin "default table"; see the questions on U7 and U8). The `notes` row is blank.

### Lines of `source.json` that no stage reads

- `p01` to `p17`: the specification lines and the production target (`p13`) behind the rows above; `p04`, `p09` and `p11` are the printed lines of which `p05`, `p10` and `p12` are the converted lines.
- Comparison only (111 lines), all from cited pages:
  - `c-t1.5-sNN-T`, `-P`, `-VF`, `-mass`, `-mole`, `-comp` (101 lines): Table 1.5 (PDF p. 56), every printed value of columns 2 and 4 to 19 (temperature, pressure, vapor fraction, mass flow, molar flow, component flows), except the mass flow of column 15, which is the production target. Classes F6 and F10.
  - `c-p13.11-beds` (line 8), `c-p13.11-quench` (line 9), `c-p13.11-conversion` (lines 1-2): Problem 13.11 (PDF p. 482): the two beds, the cold shot of stream 7 before the second bed, the per-pass conversion of Problem 13.7 that it recalls. Classes F2 and F10.
  - `c-p13.12-package` (line 14): Problem 13.12 (PDF p. 482): the property model of the book's results. Class F1.
  - `c-t6.6-T-C`, `c-t6.6-T-K`, `c-t6.6-Kp`, `c-t6.6-dH`: Table 6.6 (PDF p. 192), row "At the Reaction Conditions of 600 °C (873 K)": the published reactor temperature and the two values the table gives at it. Class F10.
  - `c-f1.1-conversion`, `c-f1.1-mixed-gas`: Figure 1.1 (PDF p. 47): the per-pass conversion and the off-gas mass flow. Classes F10 and F6.
  - The `unit` of a comparison-only line whose printed value has no unit holds a short description instead (for example `vapor fraction`).
- Printed on the cited pages and neither used nor comparison only, because they are not of a forbidden class: the mass flows and vapor fractions of the feed columns 1 and 3 of Table 1.5 (they agree with the molar values used); the feed and product mass flows of Figure 1.1 (they agree with Table 1.5); the correlations of Table 6.6 for the equilibrium constant and the heat of reaction (thermodynamic data; the problem's law is kinetically controlled and they are not part of U5).

## Not given (what a run needs and the text does not print)

The property package; the stage count, feed stage and condenser type of T-101; the number of beds, arrangement and size of R-101 (`source.json`, `not_given`). Every unit's operating conditions other than the feeds and the reactor's highest temperature are agent choices.

## Questions for Haochen (also in `progress/CUSTODIAN.md`)

- Q1. The product purity comes from Example 13.2 (an example in the book, not a numbered problem), the one text found that states the purity wanted for the case's product. Is it accepted as part of the problem statement?
- Q2. Problem 13.11 names the reaction but prints no equation; the stoichiometry is taken from Table 6.6 (PDF p. 192), with Figure 1.1 (PDF p. 47) agreeing. Accepted?
- Q3. Table 1.5 prints pressures in "bar" without saying absolute or gauge; the book writes gauge pressures as "barg" (Table 8.3, PDF p. 252). The sheet reads them as absolute. Accepted?
- Q4. The four component names are written as the HYSYS library names Hydrogen, Methane, Benzene, Toluene, from memory of the HYSYS list; this stream may not start HYSYS, so they are not checked in its component list.
- Q5 (not decided, `USER_SHEET.md` section 4, point 9). Places found for utilities and prices, none entered: Table 8.3 (PDF pp. 252-253), the utilities and their costs; Table 8.4 (PDF p. 265), the prices of benzene and toluene; Example 2.1 (PDF pp. 104-105), prices used for the HDA reaction, among them hydrogen per kg and methane valued as natural gas; Example 8.10 (PDF p. 270), a value of hydrogen per standard m3, which does not agree with Example 2.1 after conversion; Examples 8.8 to 8.10 (PDF pp. 266-271), an assumed stream factor (operating hours). The candidate values are in the custodian's note.
- Q6 (not decided, `USER_SHEET.md` section 2.1, last line). Problem 13.11, lines 10-11, asks that both beds reach the highest temperature at their exits: a temperature that the problem text sets for a unit, which also presumes two beds (F2). Not in the sheet.
- Q7. No price or credit is printed for the fuel-gas stream 16 in the problem text; Example 2.1 values methane at the natural-gas price. Should the sheet carry a value for it once Q5 is decided?

## SHA-256 of the sheet files

Version 1, computed with `Get-FileHash -Algorithm SHA256` on 2 December 2026. The JSON files are written with LF line endings, as the repository checks them out (`.gitattributes`: `eol=lf`), so the hashes hold on every checkout.

```
620b07de09921bd1829bef180250e8e6966ac227d17a4ba743e9842a9d20c1b8  setting_cs4.xlsx
ffdad51481f65c998ac42342502f8c731fa8ada4bcb12cc164ef63920036b172  answers.json
66a3c8e1a88cb361279acb9b2684eab93cf5afae6b17ed01825b4a89a74ebfea  source.json
d6f3cbcf46557181cc2e9d2ec81ba28e8c7beff806854e90c1e4eb81351025eb  reactions.json
```
