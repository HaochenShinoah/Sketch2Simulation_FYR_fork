# CUSTODIAN: the cs4 user sheet (part P0)

## RESUME (a fresh session reads this block first, then acts)

Open questions for Haochen (through the advising session; full wording under "Questions for Haochen"):

- From the first sheet, still open: Q2 (the stoichiometry is taken from Table 6.6), Q3 ("bar" in Table 1.5 is read as absolute), Q4 (the four HYSYS names are not yet checked in HYSYS), Q8 (the production target is printed in t/h and entered in kg/h), Q9 (names that are not values), Q10 (the PDF page index stands in place of printed page numbers).
- New on 2 Dec, 13:20 UTC, for the new version of the sheet (brief section 7, task 6): N1 (the form of the class U9 entry for the bed-outlet temperature of Problem 13.11, without the bed count), N2 (Table 8.3 prints two prices for low- and medium-pressure steam, and the template prices steam by a method), N3 (the text type of the purity rows in `SOURCES.md`).

You continue as the custodian of the cs4 user sheet (part P0 of the sprint plan) on machine A, in the clone `C:\work\custodian_clone`. Where it stands (Wed 2 Dec, 13:20 UTC): the brief's section 5, steps 1 to 13, are done. The sheet folder `docs/optimization/sprint/dev_cases/cs4/` is version 1, at commit `14f8ac3` (2 Dec, 11:21 UTC; `git log -1 -- docs/optimization/sprint/dev_cases/cs4`), with content audit PASS; `answers.json` stays "draft" until Haochen confirms the values. At 13:10 UTC a session of the next account took the stream over in the clone: the six files of the folder, the drawing and the PDF have the SHA-256 values this note gives, and the loader check ends with exit 0. Haochen's decisions of 2 December, about 12:20, have reached this stream through the brief and `USER_SHEET.md` (read at `27511ba`; see "Decisions received"). Nothing of them is in the sheet's files yet, and no message has named a task of the brief's section 7. The stream waits for a message of the advising session that names one: task 6 (the new version of the cs4 sheet), task 1 (`drawing.json`), task 2 (`dev_cases/cs4_separation/`, on a message that cites amendment 11), or the commit of A-S2's general template for workbook version 2. Start nothing of section 7 without such a message.

1. Working folder: the clone `C:\work\custodian_clone` (a clone of its own, not a worktree folder of the main checkout; Haochen made it). At the start: `git fetch`; `git switch claude/custodian-cs4-sheet`; `git pull --ff-only`. If that local branch does not exist: `git switch -c claude/custodian-cs4-sheet origin/sprint/custodian-cs4-sheet`. Push: `git push origin HEAD:sprint/custodian-cs4-sheet`. Never edit or commit anywhere else. The old worktree folder (`C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\custodian-cs4-sheet-1c6ad8`, local branch `claude/custodian-cs4-sheet-1c6ad8`) is no longer used.
2. Read, each with `git show origin/sprint/dec7:docs/optimization/sprint/<name>`: `RULES.md` sections 3, 4, 6, 7 and 9; `briefs/BRIEF_CUSTODIAN_cs4_sheet.md`; `USER_SHEET.md`; `ANSWERS_FORMAT.md`. Then this note in full.
3. You may also read only what the brief's section 3 names: `sketch2sim/optim/settings/__main__.py`; the keys of the sheets `run`, `utilities`, `prices`, `economics` in `catalogue.py`; the sheet `readme` of a new workbook; `sketch2sim/optim/design_basis.py` from `class Constant` to `class Reaction` (with the type names it uses: `Text`, `Numbers`, `Provenance`, `Confidence`, `_Slots`); `images/cs4.png`; the textbook PDF in the main checkout (`C:\work\Sketch2Simulation_FYR_fork\docs\optimization\Turton's Fourth Edition.pdf`, git-ignored, by page ranges; see "How this stream reads the PDF"); for the format check only, a scratch copy of `sketch2sim/optim/spec_loop/answers.py` from `origin/sprint/b-s1-spec-loop`. For task 2 of the brief's section 7 only, and only once a message names it: the crop `docs/optimization/sprint/oracle2/cs4_separation.png` and `oracle2/crop.json` from `origin/sprint/b-s1-spec-loop`, written into the scratch folder; every other file of `oracle2/` stays forbidden.
4. Never read: any run folder, `.hsc` file or anything under `tools\hysys_probes\`; `oracle2/`, `dev_cases/oracle3/` or the sheet of another case; the inputs and code of step D1 (completion block, spec manifest, variables skeleton, modelling register, `tests\optim\fixtures\`, `specification*.py`, `spec_manifest.py`, `register.py`, `completion*.py`); `FACTS.md`, `HYSYS_COM_OPTIMIZATION_FACTS.md` and every other file under `docs/optimization` not named above; `FREEZE.md`, `PLAN.md`, `PARTS.md`, other briefs, other progress notes; Claude's auto-memory, `C:\work\S2S_handover_*`, `C:\work\test sets`, `.env`; the shared notes folder.
5. Never put a page image, a text extract or a copied sentence of the textbook into the repository or a note. A value with its page number is allowed. Rendered page images and text output stay in the session's scratchpad and are deleted after use.
6. The two classes that waited for Haochen are decided (2 Dec, about 12:20; `USER_SHEET.md` sections 2.1 and 4, point 9; brief section 4). A temperature or a pressure that the problem statement's own text sets for a unit may go into `answers.json` as class U9, with its page and line; a value from a solved table stays forbidden, and a bound on a unit stays class U6. A price or a utility row may come from the textbook's general tables, each value with its page; a worked example is not a general table. The purity stays, as the user's requirement, with its page and line. Nothing of this is in the sheet's files yet: it goes in with the new version (brief section 7, task 6), which starts only on a message of the advising session. The locations and candidates are in "The two classes decided on 2 December" below.
7. Environment: Python is `C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe`, run from the clone as `$env:PYTHONPATH = 'C:\work\custodian_clone'; <command>` in one command line. Install nothing. Never read, print or copy `.env`. No HYSYS, no paid model call, no project command that writes a file except `settings new` (brief section 5, step 6).
8. Do the step named in "Next step". Commit after each step that leaves a file complete (add files by path, never `git add -A`; only `dev_cases/cs4/`, this note, and the files that a later task of the brief's section 7 names) and push: `git push origin HEAD:sprint/custodian-cs4-sheet`. Never merge, rebase, reset, stash or force-push. When the advising session says PAUSE: finish the step, write this block, commit, push, stop. A question for Haochen goes at the top of this note.

## Working folder and branch

- Machine A. Folder: the clone `C:\work\custodian_clone` (from Wed 2 Dec, 13:10 UTC; Haochen made it). It is not a worktree folder of the main checkout.
- Local branch `claude/custodian-cs4-sheet`, made from `origin/sprint/custodian-cs4-sheet` at `14f8ac3`; pushed as `sprint/custodian-cs4-sheet`.
- Python: `C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe` (3.13), run from the clone with `$env:PYTHONPATH = 'C:\work\custodian_clone'` in the same command line. Checked on 2 Dec, 13:15 UTC: `sketch2sim` is then imported from the clone (`C:\work\custodian_clone\sketch2sim\__init__.py`).
- The textbook PDF is read in place in the main checkout. `pdftotext` is at `/ucrt64/bin/pdftotext` in Git Bash (version 4.06).
- Until Wed 2 Dec, about 13:00 (no longer used): the worktree folder `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\custodian-cs4-sheet-1c6ad8`.
  Its local branch was `claude/custodian-cs4-sheet-1c6ad8`, cut from `sprint/dec7` at `0a39ad4`; it pushed to the same remote branch `sprint/custodian-cs4-sheet`.

## Custody record (what this stream has read)

- 2026-12-02 03:50 GMT: `docs/optimization/sprint/RULES.md` in full, at `0a39ad4`.
- 2026-12-02 03:55 to 04:10 GMT, the textbook PDF (copy pinned below), read as text in the terminal (`pdftotext`) or as single rendered pages viewed in the session and then deleted. Full text: PDF pages 1-6 (title), 7 and 11 (contents), 46-48, 50, 55-60, 104-107, 112-113, 176-178 (numeric lines), 250-254, 264-271, 433-436, 450-455, 480-483. Keyword lines only: 38-75, 96-125, 189-198, 828-858, and searches over the whole text. Rendered and viewed: PDF pages 47, 51, 56, 58, 59, 60 (with an enlarged crop of the column), 61, 191, 192, 252, 253, 264, 265, 451, 452, 482, 842; rendered but not viewed: 450, 843.
- `images/cs4.png`, viewed once.
- 2 Dec, after the brief's message, from `origin/sprint/dec7` at `d29c419`: `RULES.md` sections 3, 4, 6, 7 and 9; `briefs/BRIEF_CUSTODIAN_cs4_sheet.md`; `USER_SHEET.md`; `ANSWERS_FORMAT.md`. From the worktree (code unchanged between `0a39ad4` and `d29c419`): `sketch2sim/optim/settings/__main__.py`; in `catalogue.py` the sheet list, the spec classes, the keys of `run` and `economics` and the tables of `economics`, `utilities` and `prices` (lines 55-84, 144-440 as key names, 779-1004); in `design_basis.py` lines 134-144 and 213-265 (the type names) and 301-545 (`Constant` to `Reaction`).
- 2 Dec, 04:30 to 06:55 GMT, writing the sheet: rendered and viewed again PDF pages 56 (Table 1.5, enlarged), 192, 434, 435, 452 (Table 13.2, enlarged), 482, 843; text: 196, 436, 481, 843. The sheet `readme` of the new workbook; of its sheet `run` the rows `run_name` to `notes` (key, unit, source and note cells, and whether each value cell is blank). A scratch copy of `sketch2sim/optim/spec_loop/answers.py` from `origin/sprint/b-s1-spec-loop` at `baf15a4`, for the format check. The content audit's code reads every table of the workbook to count the rows with scope `cs4`; it prints only their sheet rows, not their cells.
- The reviewer subagent of step 10 read only `USER_SHEET.md`, the sheet's files (of the workbook only the `run` rows), `SOURCES.md`, `content_audit.txt` and the PDF; it reported that no number about the process reached it from outside these.
- Nothing else: no run folder, no probe file, no `.hsc`, no input of the cs4-only code, no fact file, no part of `FREEZE.md`, no test file, no handover folder, no shared note.
- Exposure to report: at the start of this session the Claude app placed the index of Claude's auto-memory for this repository into the session's context by itself (this stream did not open it). That index names some results and choices of earlier cs4 work of this project. None of it is used here, and none of it is repeated in this note; every location below comes from the textbook pages named, and the classes come from the task's rule. When the brief's message came, the app placed a newer copy of the same index into the context again; that copy names no cs4 number. `RULES.md` names run folders and oracle files (names and hashes only); none was opened. The workbook's `readme` sheet (allowed reading) lists remarks on template rows written for cs4, with their sources (for example a remark on sizing a storage drum that cites Table 1.7); no number of a project run was seen in it, and the middle part of its printout was cut by the terminal's output limit and not seen. None of it is used in the sheet.
- 2 Dec, 13:10 to 13:20 UTC, the session of the next account, in the clone: the RESUME block of this note; then, from `origin/sprint/dec7` at `27511ba`, `RULES.md` sections 3, 4, 6, 7 and 9 (found by their heading lines; no other section was opened), `briefs/BRIEF_CUSTODIAN_cs4_sheet.md`, `USER_SHEET.md` and `ANSWERS_FORMAT.md` in full; then this note in full. Of the sheet folder only the file names, sizes and SHA-256 values; no sheet file was opened. Of the PDF and of `images/cs4.png` only the size and the SHA-256; no page was read and the drawing was not viewed. The loader check ran with its output discarded (exit code only).
- Exposure to report for that session: at its start the Claude app placed into the context the subject lines of the last five commits of `sprint/dec7` (they name plan files, `PARTS.md`, part numbers and builds, and no cs4 number) and the path of an auto-memory folder for the clone; no memory index and no memory file was shown, and that folder was neither opened nor written. `RULES.md` sections 3 and 4 (allowed reading) name run folders, probe files and oracle files, by name only. Nothing of this is used in the sheet.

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
- Step 9: content audit run once before the review: every check clean except "reviewer remarks: pending" (format check: only the expected `property_package` problem; F1 to F11 all 0; 22 template rows with scope `cs4`, expected in version 1).
- Step 10: one reviewer subagent (second reading, `USER_SHEET.md` section 5, step 8); 10 remarks, all answered (see "Second reading"); steps 8 and 9 repeated; content audit **PASS**; `source.json`, `answers.json`, `reactions.json`, `SOURCES.md` and `content_audit.txt` committed (`4888786`).
- Step 11: this note (hashes, verdict, questions, proposed status line for P0) (`b61cd4f`).
- 2 Dec, 11:20 UTC, on the advising session's message: the two ids of `reactions.json` that named the textbook's problem renamed to `k1`; format check and content audit run again (PASS; the audit now also scans every id and label for a naming of the book); hashes updated in `SOURCES.md`, `content_audit.txt` and this note (the commit "Custodian: neutral ids in reactions.json", `14f8ac3`).
- 2 Dec, 13:10 to 13:20 UTC, account change: the stream continues in the clone `C:\work\custodian_clone` on the local branch `claude/custodian-cs4-sheet`. Checked there: the SHA-256 of the six files of `dev_cases/cs4/`, of `images/cs4.png` and of the PDF equal the values in this note; the loader check ends with exit 0; Python imports `sketch2sim` from the clone. The brief and `USER_SHEET.md` read again at `27511ba`, and this note brought up to them (folder, custody record, decisions, questions, next step). No sheet file changed; no task of section 7 started (the commit "Custodian: account change, the stream continues in the clone").

## Second reading (step 10): the reviewer's remarks and the answers

1. No `source.json` line converts the production target (8.21 t/h to 8210 kg/h). Answer: not changed; `check_source` refuses a second line classed production target, and t/h is a unit of the format, so `p13` stays the one line; the arithmetic stands in `SOURCES.md` row 29 and in the row's source cell; format question Q8.
2. `kinetics.form` had no row in `SOURCES.md`. Fixed: row 20.
3. Names fit no class U1 to U8 (`run_name`, `kinetics.nominal`, `parameter_sets[0].id`), and two free-text `note` fields in `reactions.json`. Fixed: the notes are removed; the names are listed in `SOURCES.md` ("Names that are not values of the case") and on their own line of the audit, which no longer counts `run_name` as a value; `SOURCES.md` row 28 now matches the source cell; rule question Q9.
4. Missing comparison-only lines on cited pages: Table 13.2's recycle estimates (PDF p. 452), Problem 13.7's tray efficiency (p. 481), Example 13.2's column specifications (p. 435). Fixed: added, together with Figure E13.2's tray marks and Table E13.2 (p. 435), the split worked out on p. 436, Table 23.1 (p. 842) and Figure 23.4 with its text (p. 843): 48 more lines, 159 in all. Table 13.2's feed columns are not listed, because they repeat the feed values used and would mark them as leaks (said in `SOURCES.md`).
5. The purity's reason left out two facts of Example 13.2 (its data come from Table 1.5; on p. 435 the purity is the specification of the book's own column simulation). Fixed: both are in the reason and in Q1; rows 5, 6, 30 and 31 say the text type is provisional until Q1; the line reference reads lines 37-38, the value on line 38.
6. The feed choice: on the pages, Problem 13.7 names Tables 13.1 and 13.2 as its data. Fixed: `SOURCES.md` says the choice of Table 1.5's feed lines is made by rule (`USER_SHEET.md` section 3, F10; section 4, point 2; the brief's section 4), not by the pages; values unchanged.
7. The rate-law reason, point 2, did not follow from p. 842 alone. Fixed: it cites p. 843, lines 9-10 (Table 23.1's law sizes a noncatalytic reactor) and the temperature range of Table 23.1 against the highest temperature of Problem 13.11; p. 843's printed values are comparison-only lines. Point 3 (Example 6.5, p. 196: 148.1 kJ/mol, which agrees with 17814 K x 8.314 J/(mol K)) is dropped from `SOURCES.md`, so as not to cite one more page of published-design numbers; it stays here as a check.
8. The stoichiometry's nuance (equals sign in Table 6.6, arrow in Figure 1.1) and no page for it in `reactions.json`. Fixed in `SOURCES.md`: the direction follows Problem 13.11's law, which has no reverse term; the record has no provenance field for the stoichiometry, so row 18 gives the page (and p. 843 as a third print).
9. The citation of `source.json` implied that Problem 13.11 prints the equation. Fixed.
10. The audit's list of pages opened was short. Fixed: it lists 47, 51, 56, 191, 192, 252, 434, 435, 436, 452, 481, 482, 842, 843.

## The sheet folder (version 1), after the id rename of 2 Dec, 11:20

The two ids of `reactions.json` that named the textbook's problem (`kinetics.nominal` and `parameter_sets[0].id`) are now the neutral `k1` (the advising session's request, see "Decisions received"); every provenance field and page reference is unchanged. Only `reactions.json` changed among the four sheet files; `SOURCES.md` and `content_audit.txt` carry the new hash. Before the rename the folder stood at `4888786` (audit PASS at 06:52 UTC).

Content audit: **PASS** (2 Dec, 11:20 UTC). Loader check exit 0; format check: only the expected `property_package` problem (format change pending); F1 to F11 all 0; rows written for a case: 22 (scope `cs4`, in the template's sizing and correlations sheets; expected in version 1, P12b pending); values outside U1 to U8: 0; ids and labels that name the book, a problem, a table, an example or a figure: 0 (a new line of the audit, which scans every id and label of `answers.json`, `reactions.json` and the changed `run` rows, provenance fields excepted); values without page and line: 0; values from a solved table: 0; reviewer remarks 10, all answered.

Book citations that remain in the files a stage reads, none of them an id or a label: the provenance fields of `reactions.json` (as `USER_SHEET.md` section 2.2 requires), and the source cells of the three changed `run` rows (`production_target`, `product_name`, `purity_min`), which name Table 1.5, Example 13.2 and PDF pages; many template rows' source cells also cite books. `source.json`, read only by the chain's checks, has comparison-only ids and four place labels that name tables, figures, problems and examples (`c-t1.5-...`, `c-p13.11-...`, `c-e13.2-...`, `6b (Figure 23.4)` and so on); `answers.json` refers only to its lines `p01` to `p17`.

```
620b07de09921bd1829bef180250e8e6966ac227d17a4ba743e9842a9d20c1b8  setting_cs4.xlsx
ffc8a58b52e63bd048eaaa1f13634b36a836cb7a8cf870bb6b5685077c1f8b52  answers.json
a26b499047209ce5b4bde57157e0b4750ac789d89e6cdcf26a54969b81263cdf  source.json
a48658bda947ff83fd0964da0089563e10d032d465298742c400fb7d3b497658  reactions.json
15cababd2d42f762b27e60cb9c5c820719ebbecd8cf90a8232bc186197b60e21  SOURCES.md
17c4228b6c7561c0714c0228224797b9f647eed9ab3b809d41692bf3bf5e5638  content_audit.txt
```

The JSON and Markdown files are LF on disk, as `.gitattributes` (`eol=lf`) checks them out, so these hashes hold on every checkout; the workbook is binary. Checked in the clone `C:\work\custodian_clone` on 2 Dec, 13:14 UTC: all six values are the same there.

Proposed status line for P0 (first half), for the advising session to copy into `PARTS.md` once checked: "P0, cs4 sheet: `dev_cases/cs4/` written from the textbook (Problem 13.11, Example 13.2, Table 1.5, Table 6.6), version 1 (workbook for part tests only, P12b pending), content audit PASS (2 Dec, 11:20 UTC, after the ids were made neutral) on `sprint/custodian-cs4-sheet`; `answers.json` draft until Haochen confirms; `drawing.json` not yet written (brief section 7, task 1, on the advising session's message); the prices and utility rows from the book's general tables and the unit temperature of class U9 (decided by Haochen on 2 December) are not yet in the sheet: they go into the new version (brief section 7, task 6, on the advising session's message)."

## Next step

Steps 1 to 13 of the brief's section 5 are done. Wait for a message of the advising session. Expected next, each only when a message names it:

1. Brief section 7, task 6: a new version of the cs4 sheet, from Haochen's decisions of 2 December (they are in the brief and in `USER_SHEET.md`; the task still needs its message).
   - (a) Prices and utility rows. A row of `prices` or `utilities` gets a value only where Table 8.3 (PDF pp. 252-253) or Table 8.4 (PDF p. 265) prints one, with the page in the row's `source` cell and a row in `SOURCES.md` of the text type "general table". Every other row stays as the template ships it. In the places this note lists, hydrogen, the stream factor and a value for the fuel gas are printed only in worked examples (Example 2.1, Examples 8.8 to 8.10), which are not general tables; so they stay out, and `operating_hours` stays as shipped. If the message leaves N2 open: enter only a row for which the table prints one value of the quantity that the row holds, leave the others as shipped, and list them in the report.
   - (b) Class U9. The unit temperature that Problem 13.11 sets (PDF p. 482, lines 10-11): one line of `source.json` classed specification and one entry of `answers.json` `values`, in the form that the answer to N1 gives. If the message leaves N1 open: enter it in the form N1 proposes and say so in the report (the sheet is a draft until Haochen confirms each value). The bound `lim01` stays in `reactions.json` as class U6.
   - (c) The purity stays, as the user's requirement. The remarks "provisional" in `SOURCES.md` go; the text type is the one that the answer to N3 gives ("problem statement" if N3 stays open).
   - Then the brief's steps 7 to 12: `SOURCES.md`, the hashes, the content audit (the class reading is now U1 to U9), a second reading by one reviewer subagent, this note, commit and push. `answers.json` becomes version 2, with the SHA-256 of the new `source.json` set last. `drawing.json` is written again if it exists by then.
2. Brief section 7, task 1: `drawing.json` (case `cs4`; `source_sheet` with `source.json` and its SHA-256; `images` with `images/cs4.png` and its SHA-256, `f57a595a2ccbd01c6acc83fd64823fc641f6a3c193a2c02d220aa558e3cecf14`, checked again in the clone), in the exact form the message gives. Its SHA-256 then goes to the foot of `SOURCES.md` and into this note. It is written again for every new version of `source.json`.
3. The commit of A-S2's general template (part P12b): workbook version 2 with `settings new` from that commit, the same rows entered from the list of changed rows in `SOURCES.md` (today the four `run` rows), steps 7 to 12 again, the new hashes. Only version 2 or later may feed a chain run of record.
4. Brief section 7, task 2 (`dev_cases/cs4_separation/`): only on a message that cites amendment 11 (Haochen's decision of option (a) for the section's feed). It is due Thu 3 Dec, 20:00, or 12 hours after that message, whichever is later. It follows steps 1 to 11 of the brief's section 5 without step 5; the feed's values come from the line of the published stream table for each stream that crosses the edge of the crop, with the text type "stream table, section feed (solved result)"; `run_name` is `cs4_separation_chain`.
5. Tasks 3 (the web block list) and 4 (assisted answers, from Sat 5 Dec, 20:00) only on their messages; task 5 (the pick of further unseen drawings) only on an order that cites Haochen's word.

The stream works in the clone `C:\work\custodian_clone` (RESUME block, point 1).

## HYSYS runs

None. The custodian starts no HYSYS.

## Decisions received

- 2 Dec 2026, message of the advising session (session `local_32b3db0d-3163-4422-8584-e6563abb5390`): the brief is pushed on `origin/sprint/dec7` (`briefs/BRIEF_CUSTODIAN_cs4_sheet.md`). Read with `git show origin/sprint/dec7:...`, in this order: `RULES.md` (sections 3, 4, 6, 7, 9), the brief, `USER_SHEET.md`, `ANSWERS_FORMAT.md`; read nothing that the brief's section 3 does not name. First task: the brief's section 5, steps in order from step 1 (the cs4 sheet, a page reference for every value). Do not start the later tasks of section 7 (`drawing.json`, `dev_cases/cs4_separation/`, the web block list, assisted answers), each only when a message names it; no pick of unseen drawings without an order citing Haochen's word; no HYSYS, no paid model call. Keep the RESUME block current; commit and push after every step. Machine A changes account at about Wed 13:00. Two points of `USER_SHEET.md` are not decided until Haochen comes at 13:00: section 2.1 (a temperature or pressure that the problem text itself sets for a unit) and section 4 point 9 (where prices and utility data may come from). Write the rest of the sheet now; for these two classes write the locations and the candidates into this note and put nothing of them into the sheet's files until his answer is sent. This folder is kept until about 13:00; a later session works in the clone the brief names.
- 2 Dec 2026, about 11:20, message of the advising session: two ids of `reactions.json` named the textbook's problem; an id reaches the prompts of the basis agent and the builder agent (code removes provenance fields before a sheet file enters a prompt, not ids). Rename them to neutral ones, keep every provenance field and page reference, run the format check and the content audit again, update the SHA-256 lines of `SOURCES.md` and `content_audit.txt`, commit by path, push; report the new commit in one line and whether any other id or label in a file that a stage reads names the book, a problem number, a table or an example. Start nothing else; the questions to Haochen (the class of the purity value and the two undecided points) wait for him at 13:00. Done: ids renamed to `k1` (see "Done").
- 2 Dec 2026, about 13:10 UTC, the start-up prompt of the next account's session (the user pasted it into the Claude app; it names no task of section 7): continue as the custodian in the clone `C:\work\custodian_clone`, on the local branch `claude/custodian-cs4-sheet`, pushed as `sprint/custodian-cs4-sheet`; this folder replaces the old worktree folder and goes into the RESUME block. Read the RESUME block, then from `origin/sprint/dec7` `RULES.md` (sections 3, 4, 6, 7, 9), the brief, `USER_SHEET.md` and `ANSWERS_FORMAT.md`, then the rest of this note; the brief's "Do not read" list holds in full. Python from the main checkout's venv with `PYTHONPATH` set to the clone; nothing installed; `.env` never read; the PDF read in place by page ranges. No HYSYS, no paid model call, no project command that writes a file except `settings new`. Work: the next step of the brief's section 5 that the RESUME block names. `drawing.json` and `dev_cases/cs4_separation/` are this stream's files (`RULES.md` section 4); each later task of section 7 starts only when a message of the advising session names it, and the pick of further unseen drawings only on an order that cites Haochen's word. Files: only `dev_cases/cs4/`, this note and the files that a later task names; commit by path after each complete step; never merge, rebase, reset, stash or force-push. On PAUSE: finish the step, write the RESUME block, commit, push, stop. A question for Haochen goes at the top of this note. Done: see "Done" (account change).
- Haochen's decisions of 2 December, about 12:20, as the brief and `USER_SHEET.md` carry them at `27511ba` (this stream does not read `briefs/AMENDMENTS.md`; the decision numbers are those that the two files give). None is carried out yet: each belongs to a task of section 7 that waits for its message.
  - Decision 1 (`USER_SHEET.md` section 7, point 6; brief section 7, task 2): option (a) for cs4's separation section. The feed's values come from the line of the published stream table, as the one stated exception to F6, F10 and section 4, point 2: class "specification", role `feed`, text type "stream table, section feed (solved result)". The audit counts them on their own line. Every run on the section carries the remark that a published design exists and that its feed is a solved stream of that design.
  - Decision 4 (`USER_SHEET.md` section 2.1; brief section 7, task 6): the product purity is the user's requirement. It is recorded with its page and line, like every other value.
  - Decision 5 (`USER_SHEET.md` section 4, point 9; brief section 4): a price or a utility row may come from the textbook's general tables, each value with its page in the row's `source` cell and a row in `SOURCES.md` of the text type "general table". The advising session's reading, not his word: a worked example is not a general table. A row with no such source stays as the template ships it.
  - Decision 6 (`USER_SHEET.md` section 2.1): a temperature or a pressure that the problem statement's own text sets for a unit may go into the sheet as class U9 (`answers.json` `values`, at a location of kind `unit` or `column`), with its page and line. A value from a solved table stays forbidden (F10). A bound on a unit stays class U6.

## The two classes decided on 2 December: locations and candidates (nothing of them is in the sheet's files yet)

Haochen decided both classes on 2 December, about 12:20 (see "Decisions received"). The values still stay out of `dev_cases/cs4/` until a message of the advising session names the brief's section 7, task 6. Each candidate is a value with its page; none was entered anywhere. Under each class, "After the decision" says what the new version takes.

### A. A temperature or pressure that the problem text itself sets for a unit (now class U9, `USER_SHEET.md` section 2.1)

- Problem 13.11, PDF p. 482, lines 10-11: both beds are to be designed so that each reaches the highest temperature at its exit. Candidate: the outlet temperature of each bed of R-101 = 655 °C. It presumes two beds, which is F2 and stays out; read for one bed it would be "R-101 outlet at 655 °C", which is an interpretation, not the printed text.
- No other text of the problem statement (Problem 13.11, Example 13.2) sets a temperature or pressure for a unit. Table 13.1 (the book's simulation settings) and the flags of Figure 1.5 are tables and drawings of the published design (F10), not this class.
- The highest temperature itself (655 °C, PDF p. 482, lines 9-10) is read as U6, a bound (`USER_SHEET.md` names "the reactor's highest temperature" as the example of U6), and is in `reactions.json` as `lim01`. If Haochen reads it as class A instead, it comes out of `reactions.json`.
- After the decision: class U9 takes the first candidate, the only one. Proposed entry for the new version: quantity `temperature`, location of kind `unit` with label `R-101` and port `outlet`, the value of the first candidate, unit `C`; it points to a new specification line of `source.json` with the same place; its row in `SOURCES.md` has the text type "problem statement" (PDF p. 482, lines 10-11). The bed count stays out (F2), so the entry names the unit's outlet and no bed: question N1. The highest temperature stays `lim01`, class U6 (a bound on a unit stays class U6).

### B. Prices and utility data, U7 and U8 (`USER_SHEET.md` section 4, point 9)

All candidates come from general tables or worked examples of the same book, outside the case's problem statement. The workbook rows stay as the template ships them (origin "default table") until the new version is made.

After the decision: Table 8.3 and Table 8.4 are general tables and may be the source of a row. Example 2.1 and Examples 8.7 to 8.10 are worked examples and may not (the advising session's reading of decision 5). So the candidates of the first and third bullets below may go in, and those of the fourth, fifth and sixth stay out; the hydrogen row and `operating_hours` stay as the template ships them. The utility of each unit (second bullet) is no workbook row: a row keyed by a unit tag of the drawing may not enter a run of record (`USER_SHEET.md` section 1, rule 3), and the drawing itself carries the tags. Open before a steam price is entered: question N2.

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

The open ones are also listed at the top of this note. Questions about the sheet, numbered as in `dev_cases/cs4/SOURCES.md` (its wording is the reference). Where one of Haochen's decisions of 2 December, about 12:20, answers a question, the answer follows it, as the brief and `USER_SHEET.md` carry it:

- Q1. The purity comes from Example 13.2 (PDF p. 434, lines 37-38), an example, the one text found that states the purity wanted. Two facts for the decision: its stream data come from Table 1.5 (line 39), and on p. 435 it uses the purity as the top specification of the book's own column simulation (a class F10 names). Accepted as part of the problem statement? Until then the text type of the purity and the product is provisional. **Answered (decision 4):** the purity is the user's requirement and stays, recorded with its page and line. Left over: N3.
- Q2. Problem 13.11 prints no equation; the stoichiometry is taken from Table 6.6 (PDF p. 192), with Figure 1.1 (p. 47) and p. 843 agreeing, the direction from Problem 13.11's law. Accepted?
- Q3. Table 1.5's "bar" is read as absolute (the book writes gauge as "barg", Table 8.3). Accepted?
- Q4. The HYSYS names Hydrogen, Methane, Benzene, Toluene are from memory of the HYSYS list, not checked in HYSYS. Please check them before the sheet is confirmed.
- Q5. Class B (prices and utilities): which of the places listed under "The two classes decided on 2 December" may be the source, and for hydrogen, Example 2.1 or Example 8.10? **Answered (decision 5):** the book's general tables may be the source (Table 8.3, Table 8.4), each value with its page. A worked example is not a general table (the advising session's reading), so neither hydrogen price goes in, and the hydrogen row stays as the template ships it. Left over: N2.
- Q6. Class A: the bed-outlet instruction of Problem 13.11; and is the highest temperature (`lim01`) rightly read as U6? **Answered (decision 6):** a temperature or a pressure that the problem text itself sets for a unit may go in, as class U9; a bound on a unit stays class U6, so `lim01` stays. Left over: N1.
- Q7. Fuel-gas stream 16: a value for it once Q5 is decided, and from which place? **Answered in effect (decision 5):** in the places this note lists, no general table prints a value for the fuel gas of the process (Table 8.3 prices natural gas, not this stream), so its row stays as the template ships it.
- Q8. The format allows one production-target line in `source.json`, so the conversion of 8.21 t/h to 8210 kg/h has no line of its own; allow a converted production-target line, or let the workbook take t/h?
- Q9. The audit's class reading has no place for names that are not values (`run_name`, the record's ids); the audit lists them on their own line. Should `USER_SHEET.md` say so?

New on 2 Dec, 13:20 UTC, for the new version of the sheet (brief section 7, task 6):

- N1. Class U9 and Problem 13.11. The problem text (PDF p. 482, lines 10-11) sets the exit temperature of each of its two beds at the highest temperature allowed (655 °C). The bed count is class F2 and stays out of the sheet. Proposed entry: one temperature at unit `R-101`, port `outlet`, 655 °C, with that page and those lines, and no word about beds. Is this the entry that decision 6 means? If not, no U9 value goes in: no other text of the problem statement sets a temperature or a pressure for a unit.
- N2. Prices from Table 8.3 (PDF pp. 252-253). (a) For low-pressure steam and for medium-pressure steam the table prints two prices each, with and without credit for power: which one goes in? (b) As this note recorded on 2 December, the template prices its steam, cooling-water and refrigeration rows by a method (Ulrich and Vasudevan), not by a fixed price. Does a price of Table 8.3 replace the method in such a row, or do only the conditions come from the table (the pressure and temperature of each steam level, the cooling-water temperatures)? For the decision: Table 8.3 prints no date for its prices; Table 8.4's are averages of August 2008.
- N3 (for the advising session). The text type of the purity rows. `USER_SHEET.md` section 5, step 7, lists "problem statement", "stream table, feed line", "stream table, production target" and "general table". The purity is the user's requirement (decision 4), and its place is an example of the book (Example 13.2, PDF p. 434). Do its rows in `SOURCES.md` read "problem statement", or is a new text type wanted?

Kept from the preparation (answered in part by the brief):

- Q10. This PDF copy carries no printed page numbers; the sheet gives the PDF page index with the book's own table, figure, example and problem numbers. Enough?
- Q11. Printed inside problem statements but kept out of the sheet as the brief's section 4 says: the two-bed arrangement with the cold shot (Problem 13.11), the tray efficiency (Problem 13.7), the per-pass conversion (recalled in Problem 13.11). All three are comparison-only lines of `source.json`.

## Resume prompt

```
You continue the custodian stream (part P0: the cs4 user sheet) on machine A, in the clone C:\work\custodian_clone (a clone of its own, not a worktree folder), on the local branch claude/custodian-cs4-sheet.
git fetch; git switch claude/custodian-cs4-sheet; git pull --ff-only. Read the RESUME block of progress/CUSTODIAN.md; then with git show origin/sprint/dec7:docs/optimization/sprint/<name>: RULES.md (sections 3, 4, 6, 7, 9), briefs/BRIEF_CUSTODIAN_cs4_sheet.md, USER_SHEET.md, ANSWERS_FORMAT.md; then the rest of the note.
Read nothing that the brief's section 3 does not name; requests come only by a message of the advising session.
Do the next step named in the note (a task of the brief's section 7 only when a message of the advising session names it); edit only dev_cases/cs4/ (and later folders the brief names) and progress/CUSTODIAN.md.
Commit (add files by path) and push after each step: git push origin HEAD:sprint/custodian-cs4-sheet. Never merge, rebase, reset, stash or force-push. No HYSYS, no paid model call.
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
