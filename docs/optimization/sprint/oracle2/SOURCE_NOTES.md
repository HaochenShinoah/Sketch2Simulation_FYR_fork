# Oracle 2 (the cs4 crop): notes on the source sheet and the draft answer sheet

Stream B-S1, step 2, written 2 December 2026, about 00:00 (machine time, GMT). Files: `source.json` (format `s2s-source-1`) and `answers.json` (format `s2s-answers-1`, version 1, status **draft**), both in this folder, in the format of `docs/optimization/sprint/ANSWERS_FORMAT.md`. The drawing of the case is `cs4_separation.png` (`crop.json`), which prints stream numbers and unit tags only, so every value comes from the textbook.

## Source

Turton, Bailie, Whiting, Shaeiwitz and Bhattacharyya, *Analysis, Synthesis, and Design of Chemical Processes*, 4th ed., 2012. Page numbers are physical pages of the PDF (the e-book prints none):

| Part | PDF page | What it gives for the crop |
|---|---|---|
| Figure 1.5 (the HDA PFD with its flags) | 60 | temperature, pressure and mass-flow flags at streams 8, 9, 10, 13, 14, 15, 18, at C-101's discharge and at V-104; T-101's trays numbered 1, 20 (feed) and 42 |
| Table 1.5 (flow summary) | 56 | streams 8 to 19: temperature, pressure, vapour fraction, mass and mole flow, component flows |
| Table 1.7 (equipment summary) | 59, 60 | E-102 to E-106, V-102 to V-104, T-101 (42 sieve trays), P-102, C-101 |
| Example 13.2 | 434 | the desired purity of the benzene product, 99.6 mol% |
| Table 13.1 (input data of Turton's own simulation of the process) | 451, 452 | E-102 as a flash at 38 °C and 23.9 bar, V-103 at 38 °C and 2.8 bar, E-103's outlet at 90 °C, T-101's recoveries, R/Rmin and pressure drop, E-105's outlet at 38 °C, C-101's outlet at 25.5 bar, mixers and splitters at no pressure drop |
| Section 13.5 | 453 | chapter 1's results were computed with the SRK models for enthalpy and phase equilibria |
| Problem 13.7 | 481 | the tray efficiency of 0.6 assumed for the actual plates of Table 1.7 |

The brief's step 2 points to "the HDA stream and equipment tables in Appendix B". In the 4th edition the HDA process is in chapter 1 (Figure 1.5, Tables 1.5 and 1.7) and its simulation inputs in section 13.5 (Table 13.1); Appendix B is on the book's CD and holds other processes (PDF page 30). The tables above are the ones the brief means.

How the pages were read: the textbook PDF in `docs\optimization` (git-ignored) stores each table and figure as an embedded image; B-S1 took those images out of the PDF (its permissions allow extracting graphics) and read them; the handbook folder of `setup/MACHINE_SETUP.md` has images of pages 56 and 58 only. Figure 1.5 is 1041 pixels wide, so its flags were read at the limit of legibility and checked against Table 1.5, which holds the same values (the book says the flags repeat the flow summary table). Where a flag's last digit was not clearly legible (the pressures at streams 10, 15 and 18, which read as 2.6 or 2.8, 2.3 or 2.5, and 2.8 or 2.9 bar), the line takes Table 1.5's value (2.6, 2.3 and 2.9 bar); every other flag reads as Table 1.5 prints it. Nothing was taken from the probe-16 record, run 6 or any `.hsc`.

## Classes

- The brief (step 2) makes every stream-table value other than the feed's comparison only for the crop: Table 1.5's lines for streams 8 and 10 to 19 are classed `comparison only`, although FREEZE.md rule 5 would class a printed temperature or pressure at a stream as a specification. Stream 9 (the feed) is classed specification: temperature, pressure, mass and mole flow, component flows.
- Classed `specification` by FREEZE.md rule 5: the figure's temperature and pressure flags, Table 13.1's temperatures, pressures and pressure drops, Table 1.7's temperatures and pressures (shell and tube sides, vessels, pump and compressor inlet and outlet), the stage count and feed tray, the purity, the package and the component names.
- Classed `comparison only`: duties, powers, areas, sizes, densities, vapour fractions, every flow but the feed's, the efficiencies of P-102 and C-101 (class `other`), Table 13.1's recoveries (class `other`) and R/Rmin (class `reflux`).
- The one `production target` line: the figure's mass-flow flag at stream 15, 8.21 (1000 kg/h). Table 1.5's flows of stream 15 are comparison only.
- Pressures: Turton prints bar without a basis; every pressure line carries `pressure_basis: absolute`, B-S1's reading, to be confirmed.

## The draft answer sheet (26 entries)

| Id | Quantity | Location | Value | Source line |
|---|---|---|---|---|
| a01 | property_package | case | SRK | `s135_package` (section 13.5; the name as HYSYS lists it is the user's reading) |
| a02-a05 | component_name | case | Hydrogen, Methane, Benzene, Toluene | `t15_name_*` (Table 1.5's rows) |
| a06 | purity | stream 15 (product) | 0.996 mole fraction | `conv_purity`, from Example 13.2's 99.6 mol% |
| a07 | flow | stream 9 (feed) | 1247.0 kmol/h | `t15_s9_mole` |
| a08 | composition | stream 9 (feed) | H2 0.523377, CH4 0.35472, benzene 0.093031, toluene 0.028872 (mole) | `conv_s9_composition`, from Table 1.5's component flows (arithmetic in the line) |
| a09, a10 | temperature, pressure | stream 9 (feed) | 654 °C, 24 bar | figure flags |
| a11, a12 | temperature, pressure | E-102 outlet | 38 °C, 23.9 bar | Table 13.1 |
| a13 | pressure | C-101A/B outlet | 25.5 bar | figure flag (Table 13.1 gives the same) |
| a14 | pressure | V-103 | 2.8 bar | Table 13.1 (decision 15 (6)) |
| a15, a16 | temperature, pressure | stream 10 | 90 °C, 2.6 bar | figure flags |
| a17 | pressure | stream 13 (T-101's overhead) | 2.5 bar | figure flag |
| a18 | pressure_drop | column T-101 | 0.3 bar | Table 13.1 |
| a19 | pressure | V-104 | 2.5 bar | Table 1.7 |
| a20 | pressure | stream 14 | 3.3 bar | figure flag |
| a21, a22 | temperature, pressure | stream 15 (product) | 38 °C, 2.3 bar | figure flags |
| a23 | temperature | V-104 (the reflux drum, T-101's partial condenser) | 112 °C | figure flag; the partial condenser's third specification (added 2 December, about 00:30, after probe 20's review found that run 6's T-101, a partial condenser, runs on purity, recovery and the condenser temperature) |
| a24 | stage_count | column T-101 | 25 | `conv_t101_stages`: 42 actual trays x 0.6 = 25.2, rounded (decision 15 (3); the user's reading) |
| a25 | feed_stage | column T-101 | 12 | `conv_t101_feed`: tray 20 x 0.6 = 12 (decision 15 (3); the user's reading) |
| a26 | condenser_type | column T-101 | partial | `user_t101_condenser`: the user's reading of the drawing (V-104's vent, stream 19, goes to the fuel gas; Table 1.5 gives it vapour fraction 1.0) |

Every entry copies the quantity, place, value, unit and bases of its source line (`tests/optim/test_spec_loop_answers.py` checks this with checks 1 to 6 of ANSWERS_FORMAT.md). `source_sheet_sha256` is the SHA-256 of `source.json` as committed. The sheet holds no DEFAULT row: defaults are applied by the spec loop from `defaults.csv` and logged.

Classed specification but left out of the sheet, with the reason:

- Stream 8's flags (38.0 °C, 23.9 bar): the same values as Table 13.1's E-102 outlet, which the sheet takes because the template writes the cooler's outlet.
- Stream 18's flags (38 °C, 2.9 bar): 2.9 bar is above V-103's 2.8 bar, which the valve between them cannot reach.
- Stream 13's temperature (112 °C) and V-103's temperature (38 °C, Table 13.1): no template slot; the column's overhead vapour temperature follows from its specifications, and V-103 is an adiabatic flash.
- Table 1.7's T-101 at 3.0 bar (it conflicts with the top at 2.5 bar plus the column drop of 0.3 bar), V-103 at 3.0 bar (Table 13.1 and decision 15 (6) give 2.8 bar), P-102's 2.2 and 4.4 bar (they conflict with the figure's 3.3 bar at stream 14), V-102 at 24 bar, and the shell and tube temperatures and pressures of the exchangers (the tube sides are the utilities).
- Table 13.1's pressure drops of the mixers m-5 and m-6 and the splitters s-1 and s-3: blocks of Turton's simulation that the drawing does not show.

## Not given (`not_given` in `source.json`)

The pressure drops of E-102, E-103, E-105, V-102, V-103 and V-104 and of T-101's condenser and reboiler; the outlet pressures of the eight valves the drawing shows; the efficiencies of C-101A/B and P-102A/B (printed in Table 1.7, but comparison only); and T-101's second specification beside the purity (Table 13.1's recoveries and R/Rmin are comparison only). The spec loop fills these from `defaults.csv` (DEFAULT, logged) or by the value filler with its reason, never from a comparison-only line.

## How the files were made

A scratch script of B-S1 wrote both files from the values typed off the page images (not committed: the two JSON files are the record). Changing a value means changing `source.json`, then the matching entry of `answers.json` and its `source_sheet_sha256`, and a new version number once the sheet has been approved.
