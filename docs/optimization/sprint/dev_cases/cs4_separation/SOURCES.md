# Sources of the user sheet of cs4's separation section (version 1)

Repository path: `docs/optimization/sprint/dev_cases/cs4_separation/SOURCES.md`. Written by the custodian of the cs4 sheet (`progress/CUSTODIAN.md`) on 2 December 2026, under `USER_SHEET.md` (section 7, point 6) and `briefs/BRIEF_CUSTODIAN_cs4_sheet.md` (section 7, task 2). No page image and no text extract of the book is in this folder; each value is given with its page.

**A published design exists; the section's feed is a solved stream of that design.** The feed of this section, stream 9, is an internal stream of the benzene process. The book prints its values only as a line of its solved stream table. Haochen decided on 2 December 2026, about 12:20, for option (a) of `USER_SHEET.md`, section 7, point 6: the feed's flow, composition, temperature and pressure come from that line. This is the one stated exception to the classes F6 and F10 and to point 2 of the source rule. Every run on the section carries this remark. Every other value follows the rules of the cs4 sheet: no property package, no stage count, no feed stage, no condenser temperature.

The workbook `setting_cs4_separation.xlsx` is **version 1**: it was made with `settings new` from the template of today (SHA-256 `7d6eb14088fc4e0a62ca0c52183b52756fe3a8590aa64eda3c300583628973cf`), which still holds rows written for cs4 (`USER_SHEET.md`, section 1). It is for part tests only. Version 2 is made from A-S2's general template (part P12b) when the advising session names its commit; only version 2 or later may feed a chain run of record. The rows this sheet changed are listed under "Workbook rows changed".

## The book and the copy

- Book: R. Turton, R. C. Bailie, W. B. Whiting, J. A. Shaeiwitz, D. Bhattacharyya, *Analysis, Synthesis, and Design of Chemical Processes*, 4th edition (Prentice Hall).
- Copy read: `C:\work\Sketch2Simulation_FYR_fork\docs\optimization\Turton's Fourth Edition.pdf` (git-ignored), 66,800,369 bytes, SHA-256 `e87d786fa7bfc60498888292b35667c7930039b59312a316ff01abc247c27929`, 1306 pages.
- Pages: "PDF p." is the physical page of that file as a viewer counts it (1-based). The copy prints no page numbers and has no page labels, so the column "printed page" reads "none" in every row.
- Lines: in text, the line on the rendered page counted from the top of the main text; a heading counts as one line; a displayed equation counts as one line; a figure or table is not counted, its caption is. In a table: the table number, the row as the book labels it, and the column.

## The drawing and the streams of the section

- The drawing is the crop `docs/optimization/sprint/oracle2/cs4_separation.png` as it stands on `origin/sprint/b-s1-spec-loop` (525 x 473 pixels, SHA-256 `aa384c572fa7c4d5811529ddfae41d32550133ad9e8c32213f358632f58608d9`). `oracle2/crop.json` records how it was cut from `images/cs4.png`, the book's Figure 1.3 (PDF p. 51): the box 491, 100, 1016, 573, with three white rectangles over R-101, the diamond of stream 7 and the lines of streams 5 and 7.
- Units on the crop: E-102, V-102, V-103, C-101A/B, E-103, T-101, E-104, V-104, P-102A/B, E-105, E-106. Stream numbers on the crop: 8 to 19. Named ends: "Fuel Gas" (stream 16) and "Benzene" (stream 15). Utility tags: cw, lps, mps. The crop prints no stream value.
- The feed: one stream crosses the edge of the crop into the section, stream 9 (from the left, into E-102).
- Streams that leave the section: 15 (Benzene, the target product), 16 (Fuel Gas), 11 (the bottoms of T-101, off the lower left edge) and the discharge of C-101A/B (to the left; the crop prints no number for it). In `source.json` the streams 11, 15 and 16 have the role "product"; in the cs4 sheet stream 11 is internal, because there it is a recycle (question S3).

## Which text gives each value, and why

- **The feed: Table 1.5 (PDF p. 56), column 9**, by option (a) above. The table's caption names Figure 1.3 and Figure 1.5. Used from column 9: the rows "Temperature (°C)", "Pressure (bar)", "Mole Flow (kmol/h)" and the four rows of the component flowrates. Not used: its rows "Vapor Fraction" and "Mass Flow (tonne/h)".
- **A second print of the feed's temperature, not used: Figure 23.4 (PDF p. 843).** It prints 652.5 °C for stream 9, where Table 1.5 prints 654 °C. Its table of flowrates prints the same four component flows as Table 1.5; the text under it (line 6) uses 36.1 kmol/h of toluene in stream 9, where both tables print 36.0. Option (a) names the published stream table, so the sheet takes Table 1.5. The two differing values are comparison-only lines (`c-f23.4-s09-T`, `c-s23.5.1-toluene-out`). Question S1.
- **The component flows of column 9 do not sum to its printed molar flow.** 652.6 + 442.3 + 116.0 + 36.0 = 1246.9 kmol/h; the table prints 1247.0 kmol/h. The sheet enters the printed molar flow as the flow, and divides each component flow by 1246.9, so that the fractions sum to 1 (the format check asks for it). Question S2.
- **The purity of the product: Example 13.2 (PDF p. 434, lines 37-38; the value on line 38).** It is the user's requirement, recorded with its page and line (decided by Haochen on 2 December 2026 for the cs4 sheet; `USER_SHEET.md`, section 2.1). The example states it for the benzene column of this section, T-101 of Figure 1.5, the same flowsheet as the drawing. Table 1.5's stream 15 gives the same purity as a solved result (105.2 / 105.6 = 0.996), which is not used.
- **The production target: Table 1.5, row "Mass Flow (tonne/h)", column 15**, the flow of the target product, classed production target (`USER_SHEET.md`, section 2.1, U4).
- **Pressures.** Table 1.5 prints "bar" without saying absolute or gauge; the sheet reads it as absolute, as the cs4 sheet does (question Q3 of the cs4 sheet).
- **No unit condition of class U9.** On the pages read, no text of a problem statement sets a temperature or a pressure for a unit of the section. (The instruction of Problem 13.11, PDF p. 482, concerns R-101, which is outside the section.)
- **A label in the book's figure.** Figure E13.2 (PDF p. 435) labels the reflux drum V-102; Figure 1.3 and the crop label it V-104. The sheet follows the drawing. No value depends on it.

## Values of the sheet

Text types: "stream table, section feed (solved result)", "problem statement", "stream table, production target". Printed page: none in this copy (see above).

| # | File | Id or key | Quantity | Value | Unit | PDF p. | Printed p. | Line or table cell | Text type |
|---|---|---|---|---|---|---|---|---|---|
| 1 | answers.json | a01 (source p09) | component_name | Hydrogen | | 56 | none | Table 1.5, row "Hydrogen" of the component flowrates, column 9; HYSYS library name: the user's reading | stream table, section feed (solved result) |
| 2 | answers.json | a02 (p10) | component_name | Methane | | 56 | none | Table 1.5, row "Methane", column 9; HYSYS name: user's reading | stream table, section feed (solved result) |
| 3 | answers.json | a03 (p11) | component_name | Benzene | | 56 | none | Table 1.5, row "Benzene", column 9; HYSYS name: user's reading | stream table, section feed (solved result) |
| 4 | answers.json | a04 (p12) | component_name | Toluene | | 56 | none | Table 1.5, row "Toluene", column 9; HYSYS name: user's reading | stream table, section feed (solved result) |
| 5 | answers.json | product.stream, product.component | product | stream 15, Benzene | | 434; 51 | none | Example 13.2, lines 37-38 (the benzene product); the crop, a part of Figure 1.3, labels stream 15 "Benzene" | problem statement |
| 6 | answers.json | a05 = product.purity (p07, converted from p06) | purity | 0.996 (printed 99.6) | fraction, mole basis (printed mol%) | 434 | none | Example 13.2, lines 37-38, the value on line 38; 99.6 / 100 = 0.996; the user's requirement | problem statement |
| 7 | answers.json | a06 (p03) | flow, stream 9 | 1247.0 | kmol/h | 56 | none | Table 1.5, row "Mole Flow (kmol/h)", column 9 | stream table, section feed (solved result) |
| 8 | answers.json | a07 (p05, converted from p04) | composition, stream 9 | Hydrogen 0.5233780 (written 0.523378); Methane 0.3547197; Benzene 0.0930307; Toluene 0.0288716 | fraction, mole basis | 56 | none | Table 1.5, rows "Hydrogen" (652.6), "Methane" (442.3), "Benzene" (116.0) and "Toluene" (36.0) of the component flowrates (kmol/h), column 9; each divided by their sum, 1246.9; rounded to seven decimals | stream table, section feed (solved result) |
| 9 | answers.json | a08 (p01) | temperature, stream 9 | 654 | C | 56 | none | Table 1.5, row "Temperature (°C)", column 9 | stream table, section feed (solved result) |
| 10 | answers.json | a09 (p02) | pressure, stream 9 | 24.0 | bar, absolute (Q3 of the cs4 sheet) | 56 | none | Table 1.5, row "Pressure (bar)", column 9 | stream table, section feed (solved result) |
| 11 | answers.json | property_package | | not given | | | | not printed in a problem statement (the model the book used for its own results is comparison only, F1) | |
| 12 | answers.json | columns: T-101 stages, feed_stage, condenser_type | | not given | | | | not printed in a problem statement | |
| 13 | setting_cs4_separation.xlsx | run.run_name | | cs4_separation_chain | | | | a name, not a value of the case: the brief (section 7, task 2) gives it; the row's source cell keeps the template's text, "set per run by the user" | |
| 14 | setting_cs4_separation.xlsx | run.production_target (source p08) | flow of the product | 8210 (printed 8.21 t/h) | kg/h | 56 | none | Table 1.5, row "Mass Flow (tonne/h)", column 15; 8.21 t/h x 1000 kg/t = 8210 kg/h. No converted line in `source.json`: the format allows one line classed production target and t/h is one of its units, so `p08` stays the only line; the workbook takes t/y or kg/h, hence the conversion here and in the row's source cell (Q8 of the cs4 sheet) | stream table, production target |
| 15 | setting_cs4_separation.xlsx | run.product_name | | Benzene | | 434; 51 | none | as row 5 | problem statement |
| 16 | setting_cs4_separation.xlsx | run.purity_min | purity | 0.996 | mol fraction | 434 | none | as row 6 | problem statement |

Section feed from the published solution (option (a)): rows 7 to 10, four values (`a06` to `a09`). The four component names (rows 1 to 4) are read from the same column.

### Workbook rows changed

Sheet `run` only: `run_name`, `production_target` (value, unit `kg/h`, source cell), `product_name` (value, source cell), `purity_min` (value, source cell). Every other row of every sheet is as the template ships it, including `run.operating_hours` and every row of `utilities`, `prices` and `economics` (origin "default table"). The `notes` row is blank.

### Names that are not values of the case

The workbook's `run_name` (row 13); the ids of the entries of `answers.json` and `source.json`. They carry no value of the book. No id or label in a file that a stage reads (`answers.json`, the workbook's changed rows) names the book, a problem, a table, an example or a figure. The content audit lists them on their own line (question Q9 of the cs4 sheet).

### Lines of `source.json` that no stage reads

- `p01` to `p12`: the specification lines and the production target (`p08`) behind the rows above; `p04` and `p06` are the printed lines of which `p05` and `p07` are the converted lines.
- Comparison only (138 lines), each from a page that was opened:
  - `c-t1.5-sNN-T`, `-P`, `-VF`, `-mass`, `-mole`, `-comp` (107 lines): Table 1.5 (PDF p. 56), every printed value of columns 1 to 8 and 10 to 19 (temperature, pressure, vapor fraction, mass flow, molar flow, component flows), except the mass flow of column 15, which is the production target. Streams 1 to 7 are not on the crop: their label reads "N (outside the crop)" and their role is internal. Relative to the section every one of these is a stream-table line that is not the feed's. Classes F6 and F10.
  - `c-e13.2-stage-count`, `c-e13.2-feed-stage`: Figure E13.2 (PDF p. 435), the tray marks of T-101 (bottom tray and feed tray). Classes F3 and F4.
  - `c-te13.2-sNN-comp` (4 lines): Table E13.2 (PDF p. 435), the component flows of streams 10, 15, 19 and 11, taken by the book from Table 1.5. Class F10.
  - `c-e13.2-spec1-recovery`, `c-e13.2-spec2-recovery`, `c-e13.2-spec1-top`, `c-e13.2-spec1-top-fraction`, `c-e13.2-spec2-top-recovery`: Example 13.2 (PDF p. 435, items 1 and 2 under Table E13.2; PDF p. 436, lines 1-12): the book's two column specifications and the split it works out from them. Class F10. The flows that PDF p. 436 repeats from Table E13.2 are covered by the lines above.
  - `c-f23.4-*` and `c-s23.5.1-*` (15 lines): Figure 23.4 and its text (PDF p. 843, lines 6-17): the second print of stream 9's temperature and the toluene flow that the text uses for stream 9 (see above); stream temperatures and flows around the published reactor, its conversion and catalyst volume, and the sizes and temperatures of the noncatalytic alternatives. They are on a cited page; the reactor is outside the crop (label "R-101 (outside the crop)"). Classes F6, F9 and F10.
  - From other pages that the cs4 sheet cites, repeated here because their place is the case, a unit of the section or a stream of the section (5 lines): `c-p13.12-package` (Problem 13.12, PDF p. 482, line 14: the property model of the book's results, class F1); `c-p13.7-tray-efficiency` (Problem 13.7, PDF p. 481, line 24: the tray efficiency of the book's design, class F3); `c-t13.2-s11-T`, `-P`, `-comp` (Table 13.2, PDF p. 452: the book's estimate of stream 11 for its own simulation, class F10). The other values of these three pages concern the reactor and the recycle streams outside the section and are lines of the cs4 sheet only.
  - The `unit` of a comparison-only line whose printed value has no unit, or whose meaning needs a word, holds a short description instead (for example `vapor fraction`).
- Printed on the cited pages and neither used nor comparison only, because they are of no forbidden class or because listing them would mark the sheet's own values: the vapor fraction and the mass flow of column 9 of Table 1.5 (values of the feed line that the sheet does not use); the four component flows of stream 9 in the table of Figure 23.4 (the same values as the feed line); the purity on PDF pp. 435 and 436 (the value used).

## Not given (what a run needs and the text does not print)

The property package; the stage count, feed stage and condenser type of T-101 (`source.json`, `not_given`). Every unit's operating conditions are agent choices.

## Questions for Haochen (also in `progress/CUSTODIAN.md`)

- S1. The temperature of stream 9 is printed twice: 654 °C in Table 1.5 (PDF p. 56) and 652.5 °C in Figure 23.4 (PDF p. 843). Option (a) names the stream table, so the sheet takes 654 °C. Accepted?
- S2. The component flows of stream 9 sum to 1246.9 kmol/h, and the table prints a molar flow of 1247.0 kmol/h. The sheet enters 1247.0 kmol/h as the flow and divides the component flows by 1246.9. Accepted?
- S3. Stream 11 and the discharge of C-101A/B leave the section. Stream 11 has the role "product" in `source.json` (comparison-only lines only). The discharge has no number on the crop and no line in the sheet. Is anything wanted for these two?
- S4. As Q3 of the cs4 sheet: Table 1.5's "bar" is read as absolute.
- S5. As Q4 of the cs4 sheet: the four component names are written as the HYSYS library names Hydrogen, Methane, Benzene, Toluene, from memory of the HYSYS list; they are not checked in HYSYS.
- S6. The comparison-only lines cover the pages that this sheet cites. Table 13.1 (the book's simulator inputs for the units, PDF p. 451) and Table 1.7 (the equipment summary, PDF pp. 59-60) are not cited and have no lines, here or in the cs4 sheet. Should they be added, so that a prompt that used them can be found?

## SHA-256 of the sheet files

Version 1, computed with `Get-FileHash -Algorithm SHA256` (written in lower case) on 2 December 2026. The JSON files are written with LF line endings, as the repository checks them out (`.gitattributes`: `eol=lf`), so the hashes hold on every checkout.

```
9d703fa63de8e1e2b15c85986c1f165cb4ae1db102eb60b4f3bd2149c0df0fc6  setting_cs4_separation.xlsx
8149036c7ce199d73d718698caf6a5acedfc2120df34d458e0ad360c6164d570  answers.json
90048767c7538d8ff9de774bf6020e5fd3489f238462697d02bb363e53d68cd2  source.json
528ec4145d62658bb76ac971771be3b758f5ed6003922b4529bffb91c3489a59  drawing.json
```
