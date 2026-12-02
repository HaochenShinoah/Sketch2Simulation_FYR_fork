# CUSTODIAN: the cs4 user sheet (part P0)

## RESUME (a fresh session reads this block first, then acts)

You continue as the custodian of the cs4 user sheet (part P0 of the sprint plan) on machine A. The brief has come (2 Dec, see "Decisions received"); the task now is its section 5, steps 1 to 13.

1. Working folder: until Wed 2 Dec 13:00 `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\custodian-cs4-sheet-1c6ad8` (a git worktree; local branch `claude/custodian-cs4-sheet-1c6ad8`). From the next account on (about 13:10): the clone `C:\work\custodian_clone` (Haochen makes it once); in it `git fetch`, then `git switch -c claude/custodian-cs4-sheet origin/sprint/custodian-cs4-sheet` (or `git switch claude/custodian-cs4-sheet` and `git pull --ff-only` if that branch exists). Both push as `sprint/custodian-cs4-sheet`.
2. Read, each with `git show origin/sprint/dec7:docs/optimization/sprint/<name>`: `RULES.md` sections 3, 4, 6, 7 and 9; `briefs/BRIEF_CUSTODIAN_cs4_sheet.md`; `USER_SHEET.md`; `ANSWERS_FORMAT.md`. Then this note in full.
3. You may also read only what the brief's section 3 names: `sketch2sim/optim/settings/__main__.py`; the keys of the sheets `run`, `utilities`, `prices`, `economics` in `catalogue.py`; the sheet `readme` of a new workbook; `sketch2sim/optim/design_basis.py` from `class Constant` to `class Reaction` (with the type names it uses: `Text`, `Numbers`, `Provenance`, `Confidence`, `_Slots`); `images/cs4.png`; the textbook PDF in the main checkout (`C:\work\Sketch2Simulation_FYR_fork\docs\optimization\Turton's Fourth Edition.pdf`, git-ignored, by page ranges; see "How this stream reads the PDF"); for the format check only, a scratch copy of `sketch2sim/optim/spec_loop/answers.py` from `origin/sprint/b-s1-spec-loop`.
4. Never read: any run folder, `.hsc` file or anything under `tools\hysys_probes\`; `oracle2/`, `dev_cases/oracle3/` or the sheet of another case; the inputs and code of step D1 (completion block, spec manifest, variables skeleton, modelling register, `tests\optim\fixtures\`, `specification*.py`, `spec_manifest.py`, `register.py`, `completion*.py`); `FACTS.md`, `HYSYS_COM_OPTIMIZATION_FACTS.md` and every other file under `docs/optimization` not named above; `FREEZE.md`, `PLAN.md`, `PARTS.md`, other briefs, other progress notes; Claude's auto-memory, `C:\work\S2S_handover_*`, `C:\work\test sets`, `.env`; the shared notes folder.
5. Never put a page image, a text extract or a copied sentence of the textbook into the repository or a note. A value with its page number is allowed. Rendered page images and text output stay in the session's scratchpad and are deleted after use.
6. Two classes wait for Haochen's word at Wed 13:00 (USER_SHEET.md section 2.1, last line: a temperature or pressure that the problem text itself sets for a unit; section 4 point 9: prices and utility data, U7 and U8). Nothing of them goes into the sheet's files until the advising session sends his answer; their locations and candidates are in "Undecided classes" below.
7. Do the step named in "Next step". Commit (add files by path, never `git add -A`; only `dev_cases/cs4/` and this note) and push after each step: `git push origin HEAD:sprint/custodian-cs4-sheet`. Never merge, rebase, reset, stash or force-push. Install nothing. No HYSYS, no paid model call.

## Working folder and branch

- Machine A. Folder: `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\custodian-cs4-sheet-1c6ad8`.
- Local branch `claude/custodian-cs4-sheet-1c6ad8`, cut from `sprint/dec7` at `0a39ad4`; remote branch `sprint/custodian-cs4-sheet`.

## Custody record (what this stream has read)

- 2026-12-02 03:50 GMT: `docs/optimization/sprint/RULES.md` in full, at `0a39ad4`.
- 2026-12-02 03:55 to 04:10 GMT, the textbook PDF (copy pinned below), read as text in the terminal (`pdftotext`) or as single rendered pages viewed in the session and then deleted. Full text: PDF pages 1-6 (title), 7 and 11 (contents), 46-48, 50, 55-60, 104-107, 112-113, 176-178 (numeric lines), 250-254, 264-271, 433-436, 450-455, 480-483. Keyword lines only: 38-75, 96-125, 189-198, 828-858, and searches over the whole text. Rendered and viewed: PDF pages 47, 51, 56, 58, 59, 60 (with an enlarged crop of the column), 61, 191, 192, 252, 253, 264, 265, 451, 452, 482, 842; rendered but not viewed: 450, 843.
- `images/cs4.png`, viewed once.
- 2 Dec, after the brief's message, from `origin/sprint/dec7` at `d29c419`: `RULES.md` sections 3, 4, 6, 7 and 9; `briefs/BRIEF_CUSTODIAN_cs4_sheet.md`; `USER_SHEET.md`; `ANSWERS_FORMAT.md`. From the worktree (code unchanged between `0a39ad4` and `d29c419`): `sketch2sim/optim/settings/__main__.py`; in `catalogue.py` the sheet list, the spec classes, the keys of `run` and `economics` and the tables of `economics`, `utilities` and `prices` (lines 55-84, 144-440 as key names, 779-1004); in `design_basis.py` lines 134-144 and 213-265 (the type names) and 301-545 (`Constant` to `Reaction`).
- Nothing else: no run folder, no probe file, no `.hsc`, no input of the cs4-only code, no fact file, no part of `FREEZE.md`, no test file, no handover folder, no shared note.
- Exposure to report: at the start of this session the Claude app placed the index of Claude's auto-memory for this repository into the session's context by itself (this stream did not open it). That index names some results and choices of earlier cs4 work of this project. None of it is used here, and none of it is repeated in this note; every location below comes from the textbook pages named, and the classes come from the task's rule. When the brief's message came, the app placed a newer copy of the same index into the context again; that copy names no cs4 number. `RULES.md` names run folders and oracle files (names and hashes only); none was opened.

## Source of every location

- Book: R. Turton, R. C. Bailie, W. B. Whiting, J. A. Shaeiwitz, D. Bhattacharyya, *Analysis, Synthesis, and Design of Chemical Processes*, 4th edition (Prentice Hall).
- Copy used: `docs\optimization\Turton's Fourth Edition.pdf` in the main checkout; 66,800,369 bytes; SHA-256 `e87d786fa7bfc60498888292b35667c7930039b59312a316ff01abc247c27929`; 1306 PDF pages. Its first page is a third-party upload banner; cite the book, not the file.
- Printed page numbers: this copy is an e-book layout with no printed page numbers and no page labels, so no printed page can be read from it. Below, "PDF p." is the 1-based page index (as counted by `pdftotext -f N` and by the Windows PDF API). The book's own numbers (section, table, figure, example, problem) identify each place in any layout.
- The drawing `images/cs4.png` (SHA-256 `f57a595a2ccbd01c6acc83fd64823fc641f6a3c193a2c02d220aa558e3cecf14`) is the book's Figure 1.3, the skeleton PFD (PDF p. 51): the same equipment, names, stream numbers 1 to 19 and utility tags, and no stream values. Figure 1.5 (PDF p. 60; its caption on p. 61) is the same flowsheet with information flags and control loops. Table 1.5 is the flow table of both figures (its caption names both).
- At the start of Section 1.2 (PDF p. 50) the book says that this design is workable but not optimised and is improved on later in the book; its solved numbers are therefore a reference, not a target.

## Locations in the textbook (step 2)

Values are described, not given. "Also" names other places where the same quantity is printed.

| # | Kind | Book place | PDF p. | What is printed there |
|---|---|---|---|---|
| L1 | Feed streams | Table 13.2 (Section 13.5) | 452 | Temperature, pressure and component flows of the two feeds, stream 1 (toluene) and stream 3 (hydrogen with some methane); beside them, starting estimates for three recycle streams (11, 5, 7) |
| L2 | Feed streams | Table 1.5, columns 1 and 3 | 56 | The same two feeds inside the flow summary of the whole process: temperature, pressure, vapour fraction, mass and molar flow, component flows |
| L3 | Feed streams | Figure 1.1 (block flow diagram) | 47 | Mass flows of the toluene and hydrogen feeds; also the reaction equation, a per-pass conversion, and mass flows of the product and of the off-gas |
| L4 | Feed streams | Figure 1.5, flags on streams 1 and 3; Example 1.4 | 60; 61 | Flags with temperature, pressure and mass flow; Example 1.4 reads the flags of stream 1 out in words |
| L5 | Feed streams | Chapter 2, paragraph on feed purity and trace components; Chapter 5, after Example 5.4 | 102; 176 | The methane fraction of the hydrogen feed (pointing to stream 3 of Table 1.5); the toluene feed and the hydrogen in stream 3, quoted from Figure 1.5, with a solved fuel-gas composition beside them |
| L6 | Product purity | Example 13.2, with Figure E13.2 and Table E13.2 | 434; 435-436 | The purity wanted for the benzene product (mol %), stated as the purpose of the benzene column; Table E13.2 repeats the column's feed and products from Table 1.5; two sets of column specifications are compared, one of which cannot be met |
| L7 | Product | Table 1.5, column 15 (and column 16, the fuel gas) | 56 | Product flow and composition; the fuel-gas stream |
| L8 | Product | Figure 1.1; Example 8.8 | 47; 266 | Product mass flow (Example 8.8 quotes it from Table 1.5 for a yearly revenue) |
| L9 | Reaction and kinetics | Problem 13.11 | 482 | The rate law of the catalytic reaction: its form (orders in the toluene and hydrogen concentrations), the rate constant as a pre-exponential factor times an exponential in 1/T, the units of rate and constant; the reaction is said to be kinetically controlled |
| L10 | Reaction | Table 6.6 (caption on p. 191) | 192 | Stoichiometry; correlations in T for the equilibrium constant and for the heat of reaction; both evaluated at the published reactor temperature; two notes on kinetics: no side reactions, kinetically controlled |
| L11 | Kinetics | Example 6.5 | 196 | The activation energy of the reaction in kJ/mol, with a literature citation |
| L12 | Kinetics of another reactor | Table 23.1 (Section 23.5.1) | 842 | A noncatalytic (thermal) rate law with its temperature range, a carbon-formation finding, a selectivity, a hydrogen-to-toluene condition and a by-product yield correlation |
| L13 | Side reaction | Chapter 2, text before Example 2.5 and Example 2.5 | 110-112 | A reversible side reaction of benzene to diphenyl, discussed as a design alternative |
| L14 | Reactor limit | Problem 13.11 | 482 | The highest temperature allowed anywhere in the reactor |
| L15 | Reactor arrangement | Problem 13.11 | 482 | Two adiabatic packed beds in series with a cold-shot quench (stream 7) before the second bed; both beds to reach the highest temperature at their exits; the result to be compared with the catalyst volume of Table 1.7; the per-pass conversion of Problem 13.7 recalled |
| L16 | Reactor feed ratio | Chapter 2, on conversion and on excess reactant | 107; 113 | Hydrogen kept in excess so that the catalyst does not coke; the ratio quoted is computed from Table 1.5 |
| L17 | Reactor, other numbers | Table 1.5 columns 6, 7, 9; Table 1.7 (R-101); Table 13.1 (H-101 and R-101 rows); Section 23.5.1 with Figure 23.4 | 56; 59-60; 451; 843-844 | Reactor inlet and outlet conditions and the quench stream; vessel temperature, pressure, size and catalyst bed; the outlet temperature of the heater and a fixed conversion for a simulation; the catalytic reactor's volume and its hydrogen ratio |
| L18 | Utilities | Table 8.3 (caption on p. 252) | 252-253 | Every utility the site offers with its conditions (steam levels with pressure and temperature, cooling-water supply and return temperatures, refrigeration levels, fired-heater efficiencies, electricity, fuels, water, waste and waste-water treatment), its cost per GJ and per common unit, and footnotes (standard conditions, a highest cooling-water return temperature, condensate credit, heating-value basis) |
| L19 | Utilities | Example 8.7; Table 8.5; Figure 8.7 | 264; 267; 268 | Cost per GJ of fired heating at two heater efficiencies, from the natural-gas price; steam needed per kWh by turbine drives; efficiencies of pump and compressor drives |
| L20 | Utility of each unit | The drawing (Figure 1.3 = cs4.png); Figure 1.5 | 51; 60 | One utility tag per exchanger and for the fired heater (high-, medium- and low-pressure steam, cooling water, fuel gas with air) |
| L21 | Utilities, solved | Example 8.9; Example 8.10 with Table E8.10; Table 1.7 | 268-269; 270-271; 59-60 | Duties, utility flows and yearly utility costs of HDA units and their totals; equipment duties, areas and powers |
| L22 | Prices | Table 8.4 (caption on p. 264) | 265 | Prices in $/kg (August 2008) of common chemicals, benzene and toluene among them, with the shipping basis; hydrogen and methane are not in it |
| L23 | Prices | Example 2.1 | 104-105 | Prices used for the margin of the HDA reaction: benzene and toluene (as in Table 8.4), natural gas (per GJ, per volume and per kg, used to value the methane), hydrogen per kg (set by energy equivalence to natural gas) |
| L24 | Prices | Example 8.10 | 270 | A value of hydrogen per standard m3, used for the yearly hydrogen cost |
| L25 | Economic basis | Examples 8.8 to 8.10 | 266-271 | An assumed stream factor (fraction of the year on stream); yearly toluene cost and benzene revenue from the flows of Table 1.5 |
| L26 | Simulation settings of the published design | Table 13.1 (caption on p. 450); Figure 13.6; Section 13.5 text | 451; 452; 450 and 453 | Per-unit simulator inputs (outlet pressures and temperatures, flash conditions, a fixed conversion, column recoveries, reflux factor and pressure drop); the simulator flowsheet; the property model used for the Chapter 1 results |
| L27 | Property model | Problems 13.12 and 13.26 | 482; 483 | The property model of the published results, named again |
| L28 | Benzene column | Problem 13.7; Table 1.7 (T-101); Figure 1.5 | 481; 60; 60 | The actual tray count and an assumed tray efficiency; the tray type and size; the column symbol in Figure 1.5 marks the top, feed and bottom trays |
| L29 | Other solved analyses | Examples 1.2 and 1.3; Table 6.5 (caption on p. 190); Examples 6.3 and 6.4; Chapter 2 on conversion and yield; Section 23.5.1 | 56-57; 191; 194-195; 106-107; 842-844 | Material balance and per-pass conversion; the process-conditions matrix; equilibrium conversions; overall conversion and yield; the reactor-replacement study |

## Classes of the printed values (step 3)

Classes: (a) a value of the problem statement, which may go into the sheet; (b) a choice the system's agents must make, which stays out; (c) a solved result of the published design, which stays out.

| # | Class | Remark |
|---|---|---|
| L1 | (a) for streams 1 and 3; (c) for the recycle estimates | The feed values agree with L2 to L5. |
| L2 | (a) for columns 1 and 3 only; (c) for every other column | The same feed quantities as the problem-input table L1, printed here in a solved table; they agree. |
| L3 | (a) for the feed flows and the reaction equation; product flow: see Q4; (c) for the off-gas flow and the per-pass conversion | Feed flows agree with L2 (mass units). |
| L4 | (a) for the flags of streams 1 and 3; (c) for all other flags | Agree with L2. |
| L5 | (a) for the feed values; (c) for the fuel-gas composition | Agree with L2. |
| L6 | (a) for the purity wanted; (c) for Table E13.2; (b) for the column specifications | The same purity follows from the composition of column 15 of Table 1.5 (solved); they agree. |
| L7 | (c) for the composition and for column 16; product flow: see Q4 | |
| L8 | Product flow: see Q4 | The same flow as L7. |
| L9 | (a) | The cs4 rate law. Its exponent is the same activation energy as L11, in other units; they agree after conversion. |
| L10 | (a) for the stoichiometry, the two correlations and the two notes; (c) for the evaluation temperature and the two values at it | That temperature is the published reactor temperature. |
| L11 | (a) | See L9. |
| L12 | Stays out | Data of a noncatalytic reactor in another problem; it would contradict the catalytic law L9. |
| L13 | Stays out | Not part of the cs4 problem: L9 and L10 give one reaction and state no side reactions. |
| L14 | (a) | The only numeric limit on the catalytic reactor found in the pages read. Different from the reactor temperatures of L17 (solved). |
| L15 | (b) for the bed count, the quench arrangement and the instruction to design both beds to the limit; (c) for the recalled per-pass conversion and the catalyst volume | Printed in the problem statement itself, yet the bed count is on the list of agent choices: see Q2. |
| L16 | (a) only as a qualitative requirement (hydrogen in excess against coking), without a number; (c) for the ratio quoted | No numeric minimum hydrogen-to-toluene ratio is printed as a requirement for the catalytic reactor (the ratio conditions of Table 23.1 belong to the noncatalytic reactor, L12); the number given is the published design's. |
| L17 | (c); the Table 13.1 rows (b) | |
| L18 | (a) | General utility data of the book, not specific to the HDA. |
| L19 | (a) as general handbook data (DEFAULT where used) | Example 8.7 repeats the fired-heater rows of Table 8.3; they agree. |
| L20 | (b) unless decided otherwise: see Q5 | Printed on the drawing itself. RULES.md rule 18 names "a utility choice" as the output of a DEFAULT rule. |
| L21 | (c) | |
| L22 | (a) | The price source for benzene and toluene. |
| L23 | (a) | Benzene and toluene agree with L22. The hydrogen price here and the one in L24 disagree after unit conversion: see Q3. Methane is valued at the natural-gas price of Table 8.3. |
| L24 | (a) | See L23 and Q3. |
| L25 | (a) for the stream factor (an economic assumption, not a design result); (c) for the yearly amounts | Example 8.8 lists the two prices with their labels swapped and cites "Table 8.5"; its arithmetic follows Table 8.4. Take prices from L22. |
| L26 | (b) for the settings and the property model; (c) for their numbers | |
| L27 | (b) | |
| L28 | (b) for the tray count, tray efficiency and feed tray; (c) for the tray type and size | The tray efficiency is printed in the statement of Problem 13.7: see Q2. |
| L29 | (c) | |

Quantities printed in more than one place, in short: the two feeds (L1 to L5; they agree), the product purity (L6 and the solved L7; they agree), the activation energy (L9 and L11; they agree), the benzene and toluene prices (L22, L23, L25; L25 mislabels them), the hydrogen price (L23 and L24; they disagree), the per-pass conversion (L3, L15, L17, L26, L29; always the published result), the property model (L26, L27), and the reactor temperature (the limit L14 against the solved temperatures of L17: different quantities, only the limit may go in).

## Done (step, commit)

- Step 0: this note created and pushed (`8fc5bb7`).
- Preparation steps 1 to 4: locations and classes written (`f16e603`).
- Brief received; message recorded, RESUME block brought up to the brief (`2a49055`).
- Brief section 5, steps 1 to 5: folder `docs/optimization/sprint/dev_cases/cs4/` with `source.json`, `answers.json` (version 1, draft), `reactions.json` (`18fbbbb`; rewritten with LF line endings in `c9bce53`, because `.gitattributes` checks text out with `eol=lf` and a CRLF file would change its hash on checkout).
- Step 6: `setting_cs4.xlsx` version 1 from `settings new` (template SHA-256 `7d6eb140...` at the copy), sheet `run` filled in rows `run_name`, `production_target`, `product_name`, `purity_min`; loader check exit 0 (`dd6a486`).
- Steps 7 and 8: `SOURCES.md` with the page and line of every value and the hashes of version 1 (`ddebeb1`).
- Step 9: content audit run once before the review: every check clean except "reviewer remarks: pending" (format check: only the expected `property_package` problem; F1 to F11 all 0; 22 template rows with scope `cs4`, expected in version 1). `content_audit.txt` is committed after the review (step 10).

## Next step

Steps 1 to 9 of the brief's section 5 are done (see "Done"). Now step 10: one reviewer subagent (it reads only `USER_SHEET.md`, the sheet's files, `SOURCES.md` and the PDF) comments; fix what it finds, then repeat steps 8 and 9 (hashes, content audit with its remark count), commit `content_audit.txt`, finish this note (step 11: hashes of every file of the folder, the verdict, a proposed status line for P0), push, and tell the advising session the commit and the verdict (step 13). If a fresh session takes over during step 10, it starts a new reviewer with the same limits. Do not start the later tasks of the brief's section 7 until a message of the advising session names one.

## HYSYS runs

None. The custodian starts no HYSYS.

## Decisions received

- 2 Dec 2026, message of the advising session (session `local_32b3db0d-3163-4422-8584-e6563abb5390`): the brief is pushed on `origin/sprint/dec7` (`briefs/BRIEF_CUSTODIAN_cs4_sheet.md`). Read with `git show origin/sprint/dec7:...`, in this order: `RULES.md` (sections 3, 4, 6, 7, 9), the brief, `USER_SHEET.md`, `ANSWERS_FORMAT.md`; read nothing that the brief's section 3 does not name. First task: the brief's section 5, steps in order from step 1 (the cs4 sheet, a page reference for every value). Do not start the later tasks of section 7 (`drawing.json`, `dev_cases/cs4_separation/`, the web block list, assisted answers), each only when a message names it; no pick of unseen drawings without an order citing Haochen's word; no HYSYS, no paid model call. Keep the RESUME block current; commit and push after every step. Machine A changes account at about Wed 13:00. Two points of `USER_SHEET.md` are not decided until Haochen comes at 13:00: section 2.1 (a temperature or pressure that the problem text itself sets for a unit) and section 4 point 9 (where prices and utility data may come from). Write the rest of the sheet now; for these two classes write the locations and the candidates into this note and put nothing of them into the sheet's files until his answer is sent. This folder is kept until about 13:00; a later session works in the clone the brief names.

## Undecided classes: locations and candidates (nothing of them is in the sheet's files)

Until Haochen's answer comes through the advising session (Wed 2 Dec, 13:00), these stay out of `dev_cases/cs4/`. Each candidate is a value with its page; none was entered anywhere.

### A. A temperature or pressure that the problem text itself sets for a unit (`USER_SHEET.md` section 2.1, last line)

- Problem 13.11, PDF p. 482, lines 10-11: both beds are to be designed so that each reaches the highest temperature at its exit. Candidate: the outlet temperature of each bed of R-101 = 655 °C. It presumes two beds, which is F2 and stays out; read for one bed it would be "R-101 outlet at 655 °C", which is an interpretation, not the printed text.
- No other text of the problem statement (Problem 13.11, Example 13.2) sets a temperature or pressure for a unit. Table 13.1 (the book's simulation settings) and the flags of Figure 1.5 are tables and drawings of the published design (F10), not this class.
- The highest temperature itself (655 °C, PDF p. 482, lines 9-10) is read as U6, a bound (`USER_SHEET.md` names "the reactor's highest temperature" as the example of U6), and is in `reactions.json` as `lim01`. If Haochen reads it as class A instead, it comes out of `reactions.json`.

### B. Prices and utility data, U7 and U8 (`USER_SHEET.md` section 4, point 9)

All candidates come from general tables or worked examples of the same book, outside the case's problem statement. The workbook rows stay as the template ships them (origin "default table").

- Table 8.3 (PDF pp. 252-253), utilities delivered to the battery limit (no date printed in the table): low-pressure steam 5 barg, 160 °C: 13.28 $/GJ (27.70 $/1000 kg) with credit for power, 14.05 $/GJ (29.29 $/1000 kg) without; medium-pressure steam 10 barg, 184 °C: 14.19 $/GJ (28.31 $/1000 kg) with, 14.83 $/GJ (29.59 $/1000 kg) without; high-pressure steam 41 barg, 254 °C: 17.70 $/GJ (29.97 $/1000 kg); steam made in the process: credit 12.33 $/GJ; cooling water 30 °C to 40 °C or 45 °C: 0.354 $/GJ (14.8 $/1000 m3, for a rise of 10 °C; return at most 45 °C); refrigerated water 5 °C to 15 °C: 4.43 $/GJ (0.185 $/1000 kg); refrigerant at -20 °C: 7.89 $/GJ; at -50 °C: 13.11 $/GJ; electricity: 16.8 $/GJ (0.06 $/kWh); fired heat on natural gas: 12.33 $/GJ at 90 % and 13.88 $/GJ at 80 % efficiency; natural gas 11.1 $/GJ (lower heating value) or 0.42 $/std m3; fuel oil no. 2: 14.2 $/GJ; coal: 1.72 $/GJ. Note: the template's steam, cooling-water and refrigeration rows are priced by the Ulrich-Vasudevan method; Table 8.3's prices would enter as dated market prices, so their rows need a price-method decision as well.
- The utility of each unit, as the drawing prints it (Figure 1.3 = `images/cs4.png`, PDF p. 51): E-101 high-pressure steam; H-101 fuel gas with air; E-102, E-104, E-105 cooling water; E-103 low-pressure steam; E-106 medium-pressure steam. (The drawing is an input of the chain anyway; this is listed so that the decision on utilities covers it.)
- Table 8.4 (PDF p. 265), August 2008 averages: benzene 0.919 $/kg, toluene 1.033 $/kg (both by barge, Gulf Coast). Hydrogen and methane are not in it.
- Example 2.1 (PDF pp. 104-105): benzene 0.919 $/kg and toluene 1.033 $/kg (as Table 8.4); natural gas 11.10 $/GJ = 0.302 $/kg, used for the methane; hydrogen 1.000 $/kg, set at the energy-equivalent cost of natural gas.
- Example 8.10 (PDF p. 270): hydrogen at 0.118 $/std m3. With the book's standard conditions (Table 8.3 footnote: 1.013 bar, 15 °C), 1 std m3 of hydrogen is 0.0852 kg, so 0.118 $/std m3 = 1.38 $/kg, which disagrees with Example 2.1's 1.000 $/kg.
- Examples 8.8 to 8.10 (PDF pp. 266-271): a stream factor of 0.95, which gives 0.95 x 8760 = 8322 operating hours per year. Example 8.9 also assumes a fired-heater efficiency of 0.90, a natural-gas heating value of 0.0377 GJ/m3 and electric-drive efficiencies of 0.90 (compressor) and 0.86 (pump) read from Figure 8.7; these are handbook constants, DEFAULT if used.
- Not candidates: Example 8.10's yearly utility and raw-material costs, its fixed capital (from Problem 7.21) and its cost of manufacture are solved results of the published design (F10).
- No price or credit is printed for the fuel-gas stream 16 in the problem text; Example 2.1 values methane at the natural-gas price (question Q7).

## Requests to other streams

None.

## Questions for Haochen (through the advising session)

Questions about the sheet (also in `dev_cases/cs4/SOURCES.md`):

- Q1. The product purity comes from Example 13.2 (PDF p. 434, line 38), an example rather than a numbered problem; it is the one text found that states the purity wanted for the case's product. Accepted as part of the problem statement?
- Q2. Problem 13.11 names the reaction but prints no equation; the stoichiometry is taken from Table 6.6 (PDF p. 192), with Figure 1.1 (PDF p. 47) agreeing. Accepted?
- Q3. Table 1.5 prints pressures in "bar" without saying absolute or gauge; the book writes gauge as "barg" (Table 8.3). The sheet reads them as absolute. Accepted?
- Q4. The component names Hydrogen, Methane, Benzene, Toluene are written as HYSYS library names from memory of the HYSYS list; this stream starts no HYSYS, so they are not checked in its component list. Please check them before the sheet is confirmed.
- Q5. Undecided class B (prices and utilities): which of the places listed above may be the source, and for hydrogen, Example 2.1 or Example 8.10?
- Q6. Undecided class A: the bed-outlet instruction of Problem 13.11; and is the highest temperature (`lim01`) rightly read as U6?
- Q7. Fuel-gas stream 16: should the sheet carry a value for it once Q5 is decided, and from which place?

Questions kept from the preparation (answered in part by the brief):

- Q8. This PDF copy carries no printed page numbers; the sheet gives the PDF page index with the book's own table, figure, example and problem numbers. Enough?
- Q9. Printed inside problem statements but kept out of the sheet as the brief's section 4 says: the two-bed arrangement with the cold shot (Problem 13.11), the tray efficiency (Problem 13.7), the per-pass conversion (recalled in Problem 13.11). They are comparison-only lines of `source.json` where they stand on a cited page (the tray efficiency's page, PDF p. 481, is not cited).

## Resume prompt

```
You continue the custodian stream (part P0: the cs4 user sheet) on machine A, in the worktree folder that progress/CUSTODIAN.md names.
Read docs/optimization/sprint/RULES.md and progress/CUSTODIAN.md in full; once the advising session's message has come, also USER_SHEET.md, ANSWERS_FORMAT.md and briefs/BRIEF_CUSTODIAN_cs4_sheet.md.
git fetch; stay on the folder's branch; git pull --ff-only. Read only what the note's RESUME block allows (the textbook PDF by page ranges, images/cs4.png).
Do the next step named in the note; edit only progress/CUSTODIAN.md and the files the brief gives the custodian.
Commit (add files by path) and push after each step: git push origin HEAD:sprint/custodian-cs4-sheet. Never merge, rebase, reset, stash or force-push.
Copy no sentence, page image or text extract of the textbook into the repository or a note; a value with its page number is allowed.
```

## How this stream reads the PDF (nothing installed)

- Text: Git Bash has `pdftotext` (`/ucrt64/bin`). Print one range to the terminal only: `pdftotext -layout -f 482 -l 482 "C:/work/Sketch2Simulation_FYR_fork/docs/optimization/Turton's Fourth Edition.pdf" -`. Tables, figures and equations are images in this copy and do not come out as text.
- Images: render one page to a PNG in the session's scratchpad with the Windows PDF API from Windows PowerShell 5.1, view it with the Read tool, delete it afterwards. The script used (run with `powershell.exe -NoProfile -ExecutionPolicy Bypass -File render_pages.ps1 -PdfPath <pdf> -OutDir <scratchpad>\pages -PageList "56,482"`):

```powershell
param([string]$PdfPath, [string]$OutDir, [string]$PageList, [int]$Width = 1600)
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
$null = [Windows.Storage.StorageFolder, Windows.Storage, ContentType = WindowsRuntime]
$null = [Windows.Data.Pdf.PdfDocument, Windows.Data.Pdf, ContentType = WindowsRuntime]
$null = [Windows.Data.Pdf.PdfPageRenderOptions, Windows.Data.Pdf, ContentType = WindowsRuntime]
$null = [Windows.Storage.Streams.IRandomAccessStream, Windows.Storage.Streams, ContentType = WindowsRuntime]
$m = [System.WindowsRuntimeSystemExtensions].GetMethods()
$op = ($m | ? { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
$act = ($m | ? { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncAction' })[0]
function W($o, [Type]$t) { $k = $op.MakeGenericMethod($t).Invoke($null, @($o)); $null = $k.Wait(-1); $k.Result }
function A($a) { $k = $act.Invoke($null, @($a)); $null = $k.Wait(-1) }
if (-not (Test-Path $OutDir)) { $null = New-Item -ItemType Directory -Path $OutDir }
$doc = W ([Windows.Data.Pdf.PdfDocument]::LoadFromFileAsync((W ([Windows.Storage.StorageFile]::GetFileFromPathAsync($PdfPath)) ([Windows.Storage.StorageFile])))) ([Windows.Data.Pdf.PdfDocument])
$dir = W ([Windows.Storage.StorageFolder]::GetFolderFromPathAsync((Resolve-Path $OutDir).Path)) ([Windows.Storage.StorageFolder])
foreach ($p in ($PageList -split '[,; ]+' | ? { $_ } | % { [int]$_ })) {
    $page = $doc.GetPage([uint32]($p - 1)); $o = New-Object Windows.Data.Pdf.PdfPageRenderOptions; $o.DestinationWidth = [uint32]$Width
    $f = W ($dir.CreateFileAsync(("p{0:D4}.png" -f $p), [Windows.Storage.CreationCollisionOption]::ReplaceExisting)) ([Windows.Storage.StorageFile])
    $s = W ($f.OpenAsync([Windows.Storage.FileAccessMode]::ReadWrite)) ([Windows.Storage.Streams.IRandomAccessStream])
    A ($page.RenderToStreamAsync($s, $o)); $s.Dispose(); $page.Dispose()
}
```
