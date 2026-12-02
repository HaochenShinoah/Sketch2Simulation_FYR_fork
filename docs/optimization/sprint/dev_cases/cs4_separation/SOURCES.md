# Sources of the user sheet of cs4's separation section (version 1)

Repository path: `docs/optimization/sprint/dev_cases/cs4_separation/SOURCES.md`. Written by the custodian of the cs4 sheet (`progress/CUSTODIAN.md`) on 2 December 2026, under `USER_SHEET.md` (section 7, point 6) and `briefs/BRIEF_CUSTODIAN_cs4_sheet.md` (section 7, task 2). No page image and no text extract of the book is in this folder; each value is given with its page.

**A published design exists; the section's feed is a solved stream of that design.** The feed of this section, stream 9, is an internal stream of the benzene process. The book prints its values only as a line of its solved stream table. Haochen decided on 2 December 2026, about 12:20, for option (a) of `USER_SHEET.md`, section 7, point 6: the feed's flow, composition, temperature and pressure come from that line. This is the one stated exception to the classes F6 and F10 and to point 2 of the source rule. Every run on the section carries this remark. Every other value follows the rules of the cs4 sheet: no property package, no stage count, no feed stage, no condenser temperature.

The workbook `setting_cs4_separation.xlsx` is **version 1**: it was made with `settings new` from the template of today (SHA-256 `7d6eb14088fc4e0a62ca0c52183b52756fe3a8590aa64eda3c300583628973cf`), which still holds rows written for cs4 (`USER_SHEET.md`, section 1). It is for part tests only. Version 2 is made from A-S2's general template (part P12b) when the advising session names its commit; only version 2 or later may feed a chain run of record. The rows this sheet changed are listed under "Workbook rows changed".

## The book and the copy

- Book: R. Turton, R. C. Bailie, W. B. Whiting, J. A. Shaeiwitz, D. Bhattacharyya, *Analysis, Synthesis, and Design of Chemical Processes*, 4th edition (Prentice Hall).
- Copy read: `C:\work\Sketch2Simulation_FYR_fork\docs\optimization\Turton's Fourth Edition.pdf` (git-ignored), 66,800,369 bytes, SHA-256 `e87d786fa7bfc60498888292b35667c7930039b59312a316ff01abc247c27929`, 1306 pages.
- Pages: "PDF p." is the physical page of that file as a viewer counts it (1-based). The copy prints no page numbers and has no page labels, so the column "printed page" reads "none" in every row. The page index holds for this copy only (it begins with an inserted notice); the book's own numbers of tables, figures, examples and problems identify each place in any copy.
- Lines: in text, the line on the rendered page counted from the top of the main text; a heading counts as one line; a displayed equation counts as one line; a figure or table is not counted, its caption is. In a table: the table number, the row as the book labels it, and the column.

## The drawing and the streams of the section

- The drawing is the crop `docs/optimization/sprint/oracle2/cs4_separation.png` as it stands on `origin/sprint/b-s1-spec-loop` (525 x 473 pixels, SHA-256 `aa384c572fa7c4d5811529ddfae41d32550133ad9e8c32213f358632f58608d9`). `oracle2/crop.json` records how it was cut from `images/cs4.png`, the book's Figure 1.3 (PDF p. 51): the box 491, 100, 1016, 573, with three white rectangles over R-101, the diamond of stream 7 and the lines of streams 5 and 7.
- Units on the crop: E-102, V-102, V-103, C-101A/B, E-103, T-101, E-104, V-104, P-102A/B, E-105, E-106. Stream numbers on the crop: 8 to 19. Named ends: "Fuel Gas" (stream 16) and "Benzene" (stream 15). Utility tags: cw, lps, mps. The crop prints no stream value.
- The feed: one stream crosses the edge of the crop into the section, stream 9 (from the left, into E-102).
- Streams that leave the section: 15 (Benzene, the target product), 16 (Fuel Gas), 11 (the bottoms of T-101) and the discharge of C-101A/B (the crop prints no number for it). The line of stream 11 has no arrowhead on the crop; that it leaves follows from its start at the bottom of T-101 and its run off the lower left edge. The discharge of C-101A/B ends in an arrowhead that points to the left edge. In `source.json` the streams 11, 15 and 16 have the role "product"; in the cs4 sheet stream 11 is internal, because there it is a recycle (question S3).

## The pages this sheet cites, and the rule for comparison-only lines

Cited pages (a value or a reason of this sheet comes from them): PDF pp. 47, 51, 56, 252, 434, 435, 436, 452, 481, 482 and 843. The pages 452, 481 and 482 are cited because they print values of the published design that concern the section: the book's estimate of stream 11, the tray efficiency of T-101 and the property model of the book's results.

One rule: every printed value of a forbidden class (F1 to F10) on a cited page is a comparison-only line of `source.json`, wherever its place is. A place that the crop does not show says so in its label ("outside the crop"); the role of such a stream is "internal", which has no meaning for it. Three kinds of printed values are left out, each named under "Lines of `source.json` that no stage reads": a value that the sheet itself uses, a second print of such a value with the same number, and a value of no forbidden class.

Named in this file but not cited (no value and no reason of the sheet comes from them, and they have no lines): PDF p. 60 with its caption on p. 61 (Figure 1.5, named only to locate the figure), and the tables of question S6.

## Which text gives each value, and why

- **The feed: Table 1.5 (PDF p. 56), column 9**, by option (a) above. The table's caption names Figure 1.3 and Figure 1.5. Used from column 9: the rows "Temperature (°C)", "Pressure (bar)", "Mole Flow (kmol/h)" and the four rows of the component flowrates. The flow is taken as the molar flow, the basis of the component flows of the same column. The row "Mass Flow (tonne/h)" of the column is a second print of the same flow on another basis; it and the row "Vapor Fraction" are comparison-only lines.
- **A second print of the feed's temperature, not used: Figure 23.4 (PDF p. 843).** It prints 652.5 °C for stream 9, where Table 1.5 prints 654 °C. Its table of flowrates prints the same four component flows as Table 1.5; the text under it (line 6) uses 36.1 kmol/h of toluene in stream 9, where both tables print 36.0. The sheet takes Table 1.5, for two reasons. Option (a) names the published stream table. And Figure 23.4 belongs to the statement of another task, the case study of Section 23.5.1 on replacing the reactor; it does not set the design task of this section, so point 3 of the source rule (the problem statement before a solved table) does not move the feed's temperature. The two differing values are comparison-only lines (`c-f23.4-s09-T`, `c-s23.5.1-toluene-out`). Question S1.
- **A bound that is not the feed's temperature: Problem 13.11 (PDF p. 482, lines 9-11).** It prints the highest temperature allowed in the reactor, 655 °C, reached at the exit of its beds, which is where stream 9 begins. It is a bound that the problem sets on a unit outside the crop (class U6 in the cs4 sheet), not a value of the section's feed.
- **The component flows of column 9 do not sum to its printed molar flow.** 652.6 + 442.3 + 116.0 + 36.0 = 1246.9 kmol/h; the table prints 1247.0 kmol/h. The sheet enters the printed molar flow as the flow, and divides each component flow by 1246.9, so that the fractions sum to 1 (the format check asks for it). Question S2.
- **The purity of the product: Example 13.2 (PDF p. 434, lines 37-38; the value on line 38).** It is the user's requirement, recorded with its page and line. Haochen decided this on 2 December 2026 for the cs4 sheet (`USER_SHEET.md`, section 2.1); the section sheet takes it over by `USER_SHEET.md`, section 7, point 6, under which every other value of the section sheet follows sections 2 to 5 unchanged. The example states the purity for the benzene column of this section, T-101 of Figure 1.5. Figure 1.5 (PDF p. 60; its caption on p. 61) is the same flowsheet as the drawing, with flags and control loops: the same unit tags and stream numbers, stream 15 ending at "Benzene". Table 1.5's stream 15 gives the same purity as a solved result (105.2 / 105.6 = 0.996), which is not used.
- **The production target: Table 1.5, row "Mass Flow (tonne/h)", column 15**, the flow of the target product, classed production target (`USER_SHEET.md`, section 2.1, U4). On the pages read, no text of a problem statement sets a production rate, so rule U4 takes the product flow of the stream table. Figure 1.1 (PDF p. 47) prints the same flow as 8210 kg/h, the workbook's own number and unit.
- **Pressures.** Table 1.5 prints "bar" without saying absolute or gauge. Where the book means a gauge pressure it writes "barg" (for example the steam levels of Table 8.3, PDF p. 252). So the sheet reads plain "bar" as absolute, as the cs4 sheet does (question S4).
- **No unit condition of class U9.** On the pages read, no text of a problem statement sets a temperature or a pressure for a unit of the section. Problem 13.11 (PDF p. 482) concerns R-101, which is outside the section. Problem 13.10 (PDF p. 481) and Problem 13.12 (PDF p. 482, lines 13-18) concern T-101; neither prints a temperature or a pressure, and both send the reader to tables of the published design, which stay class F10.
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
| 10 | answers.json | a09 (p02) | pressure, stream 9 | 24.0 | bar, absolute (question S4) | 56 | none | Table 1.5, row "Pressure (bar)", column 9 | stream table, section feed (solved result) |
| 11 | answers.json | property_package | | not given | | | | not printed in a problem statement (the model the book used for its own results is comparison only, F1) | |
| 12 | answers.json | columns: T-101 stages, feed_stage, condenser_type | | not given | | | | not printed in a problem statement | |
| 13 | setting_cs4_separation.xlsx | run.run_name | | cs4_separation_chain | | | | a name, not a value of the case: the brief (section 7, task 2) gives it; the row's source cell keeps the template's text, "set per run by the user" | |
| 14 | setting_cs4_separation.xlsx | run.production_target (source p08) | flow of the product | 8210 (printed 8.21 t/h) | kg/h | 56 | none | Table 1.5, row "Mass Flow (tonne/h)", column 15; 8.21 t/h x 1000 kg/t = 8210 kg/h. `source.json` keeps its one production-target line, `p08`, with the printed value and unit; the workbook takes t/y or kg/h and keeps the converted number; the arithmetic stands here and in the row's source cell (the advising session's ruling of 2 December, 13:34) | stream table, production target |
| 15 | setting_cs4_separation.xlsx | run.product_name | | Benzene | | 434; 51 | none | as row 5 | problem statement |
| 16 | setting_cs4_separation.xlsx | run.purity_min | purity | 0.996 | mol fraction | 434 | none | as row 6 | problem statement |

Section feed from the published solution (option (a)): four values, rows 7 to 10 (`a06` to `a09`). This is the count of the content audit and of the row "section feed from the published solution" of the table "values by origin". The four component names (rows 1 to 4) are read from the same column of the stream table and are outside that count.

### Workbook rows changed

Sheet `run` only: `run_name`, `production_target` (value, unit `kg/h`, source cell), `product_name` (value, source cell), `purity_min` (value, source cell). Every other row of every sheet is as the template ships it, including `run.operating_hours` and every row of `utilities`, `prices` and `economics` (origin "default table"). The `notes` row is blank.

The source cells of the three value rows name the book, the table or the example, the pages and the drawing, because `USER_SHEET.md` asks for the page in a row's source cell. They are source cells, not ids or labels. Whether a stage, or a prompt built from the sheet `run`, reads the column `source` is not known to this stream, which may not read the code (question S7).

### Names that are not values of the case

The workbook's `run_name` (row 13); the ids of the entries of `answers.json` and `source.json`. They carry no value of the book. No id or label in a file that a stage reads (`answers.json`, the value cells of the workbook's changed rows) names the book, a problem, a table, an example or a figure. The content audit lists the names on their own line and gives them no class (the advising session's ruling of 2 December, 13:34).

### Lines of `source.json` that no stage reads

- `p01` to `p12`: the specification lines and the production target (`p08`) behind the rows above; `p04` and `p06` are the printed lines of which `p05` and `p07` are the converted lines.
- Comparison only (159 lines), by the rule above, each from a cited page that was opened:
  - `c-t1.5-sNN-T`, `-P`, `-VF`, `-mass`, `-mole`, `-comp` (109 lines): Table 1.5 (PDF p. 56). For columns 1 to 8 and 10 to 19: every printed value (temperature, pressure, vapor fraction, mass flow, molar flow, component flows), except the mass flow of column 15, which is the production target. For column 9, the feed: the vapor fraction and the mass flow, which the sheet does not use. Streams 1 to 7 are not on the crop. Relative to the section every one of these is a stream-table value that is not a feed value of the sheet. Classes F6 and F10. The table prints "tonne/h"; the lines write `t/h`.
  - `c-e13.2-stage-count`, `c-e13.2-feed-stage`: Figure E13.2 (PDF p. 435), the tray marks of T-101, 42 at the bottom and 20 at the feed. They number actual trays, so the `unit` of the two lines says so. Classes F3 and F4.
  - `c-te13.2-sNN-comp` (4 lines): Table E13.2 (PDF p. 435), the component flows of streams 10, 15, 19 and 11, taken by the book from Table 1.5. The table prints no unit; the `kmol/h` of the four lines is the unit of Table 1.5, and PDF p. 436 gives kmol/h for the same numbers. Class F10.
  - `c-e13.2-spec1-recovery`, `c-e13.2-spec2-recovery`, `c-e13.2-spec1-top`, `c-e13.2-spec1-top-fraction`, `c-e13.2-spec2-top-recovery`: Example 13.2 (PDF p. 435, items 1 and 2 under Table E13.2; PDF p. 436, lines 1-12): the book's two column specifications and the split it works out from them. Class F10. The flows that PDF p. 436 repeats from Table E13.2 are covered by the lines above. PDF p. 436 prints three of these values also as percentages (98 %, 2 %, 1.0 %); they are lines as a fraction or as a flow.
  - `c-f23.4-*` and `c-s23.5.1-*` (15 lines): Figure 23.4 and its text (PDF p. 843, lines 6-17): the second print of stream 9's temperature and the toluene flow that the text uses for stream 9 (see above); stream temperatures and flows around the published reactor, its conversion and catalyst volume, and the sizes and temperatures of the noncatalytic alternatives. The reactor and the streams 6b, b and d of the figure are outside the crop. Classes F6, F9 and F10.
  - `c-p13.11-beds` (line 8), `c-p13.11-quench` (line 9), `c-p13.11-conversion` (lines 1-2), `c-p13.12-package` (line 14): Problems 13.11 and 13.12 (PDF p. 482): the two beds of the reactor, the cold shot before the second bed, the per-pass conversion that Problem 13.11 recalls, and the property model of the book's results. Classes F2, F10 and F1.
  - `c-p13.7-tray-efficiency`: Problem 13.7 (PDF p. 481, line 24): the tray efficiency of the book's design. Class F3.
  - `c-t13.2-sNN-T`, `-P`, `-comp` (15 lines): Table 13.2 (PDF p. 452), every printed value: the book's own simulation inputs for the feed streams 1 and 3 of the whole process and its estimates of the recycle streams 11, 5 and 7. Only stream 11 is on the crop. Classes F7 and F10.
  - `c-f1.1-conversion`, `c-f1.1-mixed-gas`, `c-f1.1-toluene`, `c-f1.1-hydrogen`: Figure 1.1 (PDF p. 47): the per-pass conversion, the mass flow of the off-gas, and the mass flows of the two feeds of the whole process, which are outside the crop. Classes F10 and F6.
  - The `unit` of a comparison-only line whose printed value has no unit, or whose meaning needs a word, holds a short description instead (for example `vapor fraction`).
  - A JSON number drops a final zero that the page prints: 1.90, 1.00, 0.90 and 3.10 of Table 1.5 read 1.9, 1.0, 0.9 and 3.1.
- Printed on the cited pages and left out:
  - Values that the sheet itself uses: the feed values of column 9 of Table 1.5; the purity on PDF pp. 434, 435 and 436.
  - Second prints of a value of the sheet with the same number, which as comparison-only lines would mark the sheet's own values in a prompt: the four component flows of stream 9 in the table of Figure 23.4; the product flow of Figure 1.1 (8210 kg/h, the workbook's production target).
  - Values of no forbidden class: the highest temperature and the rate constants of Problem 13.11 (PDF p. 482), values of the problem statement of the whole case; the utility data of Table 8.3 (PDF p. 252).

## Not given (what a run needs and the text does not print)

The property package; the stage count, feed stage and condenser type of T-101; the split of stream 8 between the fuel-gas line and C-101A/B; the discharge pressure of C-101A/B (`source.json`, `not_given`). The crop leaves that split free, and nothing in the sheet fixes it; the published split and pressures stand only in comparison-only lines. Every unit's operating conditions are agent choices.

## Questions for Haochen (also in `progress/CUSTODIAN.md`)

- S1. The temperature of stream 9 is printed twice: 654 °C in Table 1.5 (PDF p. 56) and 652.5 °C in Figure 23.4 (PDF p. 843). Option (a) names the stream table, so the sheet takes 654 °C. Accepted?
- S2. The component flows of stream 9 sum to 1246.9 kmol/h, and the table prints a molar flow of 1247.0 kmol/h. The sheet enters 1247.0 kmol/h as the flow and divides the component flows by 1246.9. Accepted? (Both stay inside the rounding of the print.)
- S3. Stream 11 and the discharge of C-101A/B leave the section. Stream 11 has the role "product" in `source.json` (comparison-only lines only). The discharge has no number on the crop and no line in the sheet. Is anything wanted for these two?
- S4. As Q3 of the cs4 sheet: Table 1.5's "bar" is read as absolute.
- S5. As Q4 of the cs4 sheet: the four component names are written as the HYSYS library names Hydrogen, Methane, Benzene, Toluene, from memory of the HYSYS list; they are not checked in HYSYS.
- S6. The comparison-only lines cover the pages that this sheet cites. Table 13.1 (the book's simulator inputs for the units, PDF p. 451), Table 1.7 (the equipment summary, PDF pp. 59-60) and the flags of Figure 1.5 (PDF p. 60) are not cited and have no lines, here or in the cs4 sheet. They hold values of forbidden classes for units of the section, and the problems on the cited pages 481 and 482 send the reader to these tables; the second reader named them as the likeliest source of a leaked value. Should they be added, in a new version of both sheets, so that a prompt that used them can be found?

For the advising session:

- S7. Does a stage, or a prompt built from the workbook's sheet `run`, read the column `source`? The three source cells that this sheet wrote name the book, Table 1.5, Example 13.2 and the pages. If a prompt reads them, its reader learns which published design this is.
- S8. With the feed fixed by option (a), the product flow of the section is a result, and a run cannot reach the production target by scaling a feed. Does a section run treat `production_target` as a requirement, or only as the scale of its results (`ANSWERS_FORMAT.md`: the production target only scales results)?
- S9 (for information). If the prompt audit compares text and not numbers, it should know that a JSON number drops a final zero of the print, and that PDF p. 436 prints three values also as percentages.

## SHA-256 of the sheet files

Version 1, computed with `Get-FileHash -Algorithm SHA256` (written in lower case) on 2 December 2026, after the second reading. The JSON files are written with LF line endings, as the repository checks them out (`.gitattributes`: `eol=lf`), so the hashes hold on every checkout. The status of `answers.json` is "draft" until Haochen has checked the values against the pages and confirmed them in writing (the brief, section 5); a confirmed sheet is a new version with a new hash.

```
225cf3cc489983a19220da1d42fc414c1b6c4901a4094dfcaf48baebf96a068c  setting_cs4_separation.xlsx
9d4ee293e70ef474da44506c864d76c5119ea6bc8e09343496ebc5198142e86f  answers.json
6149394e9429b1f341eb200d84be0240ad159d7f059a376b6c59cef82ac5e887  source.json
701889c3e06c2af2a2165bce2de0de92a03a1f6dbbc7b2ae727065306aa3ac78  drawing.json
```
