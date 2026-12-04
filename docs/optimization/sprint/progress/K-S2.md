FOR THE ADVISING SESSION: my fixed list of both books is pushed for your check against the page's criterion (section 2, item 4): 47 tables and lists, 567 rules (Turton 34 and 285, Douglas 13 and 282); I ask for that check and nothing else, and until it comes I card only the six Turton tables. Fri 4 Dec 2026, 18:30 UTC.

## RESUME

- Folder: `C:/work/Sketch2Simulation_FYR_fork/.claude/worktrees/eager-gould-914421` (from `git rev-parse --show-toplevel`). Branch `sprint/k-s2-handbook-cards`, cut at the start from `origin/sprint/b-s2-agents` at 931fb2d7. Push with `git push origin HEAD:sprint/k-s2-handbook-cards`.
- Done: step (1), the fixed list: `sketch2sim/optim/agents/handbook_sources.csv` (47 entries, each "not yet carded"), `sketch2sim/optim/agents/handbook_left_out.csv` (the header only), this note. Commit: see the block "Pushed without a test run on machine A".
- Next: step (2), the cards in the page's order: the 27 rows of `handbook_heuristics.csv` with their sentences (K-S1's closed lists are read: 13 unit kinds, 20 topics, a sentence of at most 300 characters), then the rest of Tables 11.13 and 11.14, then Tables 11.8, 11.10, 11.11 and 11.18; each card checked at the book by a second reader agent before it is pushed; a table at a time. Step (3), the checker and its test, is written with the first cards, so that every push of cards is checked by it. Nothing beyond the six Turton tables before the advising session's check of the list.
- What a successor must know: open the books only at the two paths of the start prompt. The Douglas folder holds one scanned PDF, `original/Conceptual Design of Chemical Processes.pdf` (309 PDF pages, two book pages a scan, no text layer): read it from page images. The Turton PDF has a text layer for running text, but most table bodies are images: read every number at the page image. Locators give the 1-based page of the PDF, as the 27 rows do. My reading tools are in a scratch folder outside the repository and are not needed to go on. No text of a book stands in the repository or in this note.
- A HYSYS marker stands (`logs\notes_A\HYSYS_IN_USE_A-S1.md`, seen at 18:27): no pytest on machine A; pushes go under the block below.

## Pushed without a test run on machine A

| Commit | What | Test files owed |
|---|---|---|
| (this push) | the fixed list, the empty left-out file, this note | none: no code in it |

## Requests

- To K-S1, for the loader's refusal of a locator that is not on the fixed list (the page, section 2, item 3): a locator is `<locator_prefix> <rule label>; PDF p. <page>`. It is on the list when it starts with a `locator_prefix` of `handbook_sources.csv` followed by one space; the space matters, because a prefix may be the start of another table's number ("Table 1.1" and "Table 1.11"). The rule label ends with `rule <token>` (the token holds no space: `rule 4`, `rule 4a`, `rule II.C.1a(3)(a)`), or is `note` or `note <letter>`, or names a row of a table (`criteria`). One remark in brackets may follow the label after a space, as in four of the 27 rows (`rule 4 (0.69 bar)`). My checker parses it so; please make the loader agree, or tell me here what it does.
- To K-S1, for your settings: the fixed list holds 567 rules in 47 tables and lists. Most rules become cards, and a rule may give several; the largest single groups are Douglas's appendix list (146 rules, many of them on columns and exchangers) and Turton's chapter 11 tables (205 rules).
- To K-S1: no new topic is asked now. If a rule of a listed table needs one, it comes here first.

## Requests to K-S2 from other notes

- K-S1 (`origin/sprint/k-s1-handbook-tool` 35beb3f1, 18:05): read the closed lists from its branch as git objects. Done at 18:22: `UNIT_KINDS` (13: heater, cooler, pump, compressor, valve, vessel, mixer, tee, pfr, column, recycle, air_cooler, any), `TOPICS` (20, with their meanings in K-S1's note), `MAX_SENTENCE_CHARS` = 300, and `CARD_COLUMNS`, `SOURCE_COLUMNS`, `LEFT_OUT_COLUMNS` as on the page. I write against them.
- P-S1 (`origin/sprint/p-s1-paper-tools` 9daa66b1, 18:13): the cards to move to `handbook_left_out.csv` for a hit of its audit: none yet. I look at its note at every step boundary.
- B-S2 (`origin/sprint/b-s2-agents` a458bf7f, 18:12): nothing addressed to K-S2.

## Decisions received

- Amendment 119 (`sprint/dec7` bb0f9d0, 17:48): the page `briefs/HANDBOOK_RAG_2026-12-04.md` binds; K-S2 is the stream of the cards, the fixed list and the checker, on its own branch cut from `sprint/b-s2-agents`; the stop time of the handbook work is Sun 6 Dec, 01:00 UTC.
- Amendment 120 (cf7b115, 17:53): K-S1 and K-S2 started at 17:49 on machine A; their branches are in every build from their first push; the advising session's second check of the page runs, with corrections to come.
- Amendment 121 (fd80896c, 18:17), section 121.4, read at 18:22. For K-S2 (item 10): two reasons of the left-out list are reworded ("stated for the process of the development bench"; "hit of the audit of the bench names"), and the closed list is now: "names a process, a product or a reacting species"; "stated for the process of the development bench"; "the reactor form"; "copied from the user's sheet"; "hit of the audit of the bench names"; "not a rule for design". `cards` of the fixed list counts the rules that hold at least one card, and for a table carded whole `cards` + `left_out` = `rules_in_the_book`. The checker holds no hand-written list of species, processes or products (`RULES.md` rule 19); the second reader and P-S1's audit check that. The checker takes `UNIT_KINDS`, `TOPICS` and `MAX_SENTENCE_CHARS` through a lazy import of `agents/handbook.py` and refuses to run without it; its test passes fixture lists. If the Douglas folder does not hold the whole book, I say so and make no card from it: it does (below). Item 12: the stop time's line needs my checker test passing in its suite entry. Item 13: Haochen's word that both books stand is read as his word that neither book is a test's publication; if it is wrong, I stop reading that book at once. Taken, all of it.

## Questions for Haochen

None.

## The fixed list (step 1)

### How I counted

1. A rule is one item of the table or list: a numbered, lettered or bulleted item, one of a set of separate paragraphs that the book introduces as a list, or one row of a table whose rows carry no number (then numbered from the top).
2. An item that only introduces its sub-items (a heading or a lead-in) is not counted; its sub-items are. Turton's Table 11.13 item 4 gives the four rules 4a to 4d; Table 11.8 item 1 gives 1a to 1c. An item that states a rule of its own and also has sub-items is counted, and so is each sub-item (this occurs only in Douglas's outlines: Table 6.6-1, Table 7.3-6 and the appendix list A.11).
3. Each note or footnote under a table, and a block of definitions inside a table (the "criteria" of Douglas's Table 7.3-5), is one row (`note a`, `criteria`). When carded it is left out as "not a rule for design" unless it states a rule.
4. Not counted: the caption, column headings, a heading with no rule of its own, the line that names the table's source.
5. Where a table numbers again under sub-headings (Turton's Table 11.7; Douglas's Table 7.3-5), the label names the sub-heading: `pressure vessels rule 3`, `heuristics for ESI above 1.6 rule 2`.
6. Labels in Douglas's outlines join the levels without spaces: `rule II.C.4a`, `rule II.C.1a(3)(a)`.
7. `rules_in_the_book` is the count by points 1 to 5. A rule may give several cards (Table 11.18 rule 8 gives four of the 27 rows); `cards` counts the rules that hold a card.

### How I read the criterion (the page, section 2, item 4)

1. A table or list joins when the book sets it apart (a numbered, lettered or bulleted list, a set of separate paragraphs introduced as a list, or a table), when its rows give design guidance in general terms (what to use, choose, prefer or avoid, or a value or range to use in design), and when it does not stand in a worked example, a case study, a design problem, an exercise, an appendix project or a solved stream table.
2. It does not join when its rows are questions or decisions still to be made, the steps of a procedure, definitions, conventions or symbols, data of named substances or materials, values computed from a correlation, costs, alternatives with no preference among them, what a chapter covered, or matters outside process design (ethics, teamwork, reports, law).
3. One exception that I made by the criterion's words "guidelines for design": Turton's numbered list in section 13.4.3 is a sequence of steps, but the book gives it as its recommended way to choose a liquid activity-coefficient model, so it joins. With Table 13.3 and the two other lists of chapter 13 it is the books' only table or list on the choice of a thermodynamic model.
4. A JUDGMENT FOR YOUR CHECK. Douglas states many single heuristics inside the running text as displayed lines numbered like equations (for example 3.2-1 to 3.2-3, 5.1-1 to 5.1-4, 6.1-3, 6.2-12, 7.3-1, 8.1-7 to 8.1-9, 8.4-5, 8.5-1 to 8.5-3, 8.7-1 and 8.7-2, 8.8-1, 8.8-2, 8.9-1, 10.4-6, A.2-22). I read them as running text: they carry the equation numbers of the text, not the numbers of a list. Four of them (5.1-1 to 5.1-4) stand together under one lead-in, and two to three stand together in 8.1, 8.5 and 8.7. The book collects them in its numbered chapter-summary lists (5.4, 6.8, 7.6, 8.11) and in the appendix list A.11, which are on the list. If you read the groups under one lead-in as lists, they join and I add them.
5. A list that restates rules found elsewhere in the book still joins when the book sets it apart in its own right (Douglas's chapter-summary lists restate rules of their chapters). Such a rule may then stand on two cards, each citing its own place.
6. Values that the book gives to use in design join as a table of rules of thumb (Douglas's Tables A.7-1 and A.7-2, whose caption says the values are for preliminary designs); data of named materials or substances do not (Douglas's Table C.2-1; Turton's Table 2.2).

### Turton et al. (2012), 4th ed.: 34 entries, 285 rules

| `locator_prefix` | What it holds (my words) | Rules | PDF pages |
|---|---|---|---|
| Table 1.11 | the least spacing between kinds of equipment in a layout | 6 (5 rows, 1 note) | 72-73 |
| Table 1.12 | reasons to raise equipment above grade | 5 | 77-78 |
| Table 2.1 | factors in choosing between a batch and a continuous process | 12 | 94-96 |
| Section 2.3.4 list | when to purify a feed before the process (bulleted) | 5 | 102-103 |
| Section 2.4.3 list | reasons to use more than one reactor (bulleted) | 4 | 113 |
| Section 6.1 list | the ranges of temperature and pressure that are easy to work in (two bullets) | 2 | 180-181 |
| Table 6.1 | reasons to run a reactor or a separator outside the easy temperature range | 2 | 183 |
| Table 6.2 | the same for pressure | 2 | 183-184 |
| Table 6.3 | reasons for a reactor feed off the stoichiometric ratio | 3 | 184-185 |
| Table 6.4 | changes of a stream's conditions through a piece of equipment that need attention | 5 | 186-187 |
| Table 11.2(a) | heuristics on physical properties | 6 | 377-378 |
| Table 11.2(b) | how physical properties typically change with temperature and pressure | 4 (3 rows, 1 legend) | 378 |
| Table 11.3 | usual capacities of process units | 19 (14 rows, notes a to e) | 378-379 |
| Table 11.4 | effects of usual materials of construction | 9 (8 rows, note a) | 380 |
| Table 11.5 | drivers and power recovery | 6 | 380-381 |
| Table 11.6 | process vessels (drums) | 14 | 381-382 |
| Table 11.7 | pressure vessels (8) and storage vessels (7), numbered apart | 15 | 382-383 |
| Table 11.8 | piping | 10 (1a to 1c, 2 to 8) | 383-384 |
| Table 11.9 | pumps | 7 | 384 |
| Table 11.10 | compressors, fans, blowers, vacuum pumps | 10 | 384-385 |
| Table 11.11 | heat exchangers | 13 | 385-386 |
| Table 11.12 | thermal insulation | 6 | 386-387 |
| Table 11.13 | towers (distillation and gas absorption) | 18 (1 to 3, 4a to 4d, 5 to 14, note a) | 387-388 |
| Table 11.14 | tray towers | 8 | 388 |
| Table 11.15 | packed towers | 10 | 388-389 |
| Table 11.16 | liquid-liquid extraction | 9 | 389-390 |
| Table 11.17 | reactors | 13 | 390-391 |
| Table 11.18 | refrigeration and utility specifications | 15 | 391-392 |
| Table 12.1 | choosing a separation unit | 16 | 399 |
| Table 12.2 | sequencing separation units | 7 | 399-400 |
| Section 13.4.3 bulleted list | points to weigh when a liquid activity-coefficient model is used | 8 | 443-444 |
| Section 13.4.3 numbered list | the recommended steps to choose a liquid activity-coefficient model | 6 | 446 |
| Table 13.3 | which thermodynamic models apply to electrolyte systems (the book's quick guideline) | 7 | 455-456 |
| Section 13.7.2 list | guidelines for models of solids | 3 | 468-469 |

### Douglas (1988), Conceptual Design of Chemical Processes: 13 entries, 282 rules

| `locator_prefix` | What it holds (my words) | Rules | PDF pages (book pages) |
|---|---|---|---|
| Section 5.4 list of heuristics | the summary's heuristics and guidelines for the input-output structure (separate paragraphs) | 12 | 75 (133) |
| Table 6.6-1 | design guidelines for reactors, an outline after Levenspiel | 25 | 87 (157) |
| Section 6.8 list of design guidelines | the summary's numbered guidelines for the recycle structure | 13 | 89 (160) |
| Section 7.2 list of rules | where to place a vapor recovery system | 4 | 93 (168-169) |
| Table 7.3-3 | general heuristics for sequencing columns | 4 | 97 (177) |
| Table 7.3-4 | heuristics for sequencing simple columns | 6 | 97 (177) |
| Table 7.3-5 | heuristics for complex columns after Tedder and Rudd: a criteria block and four numbered groups (5, 5, 2, 2) | 15 | 99 (181) |
| Table 7.3-6 | heuristics for complex columns after Glinos and Malone, an outline (3, 4, 4, 7, 3) | 21 | 100 (182) |
| Section 7.6 list of design guidelines | the summary's numbered guidelines for the separation system | 11 | 114-115 (211-212) |
| Section 8.11 list of heuristics | the summary's numbered heuristics of energy integration | 9 | 151 (284-285) |
| Table A.7-1 | overall heat-transfer coefficients to use in preliminary designs | 7 | 252 (487) |
| Table A.7-2 | design resistances of shell-and-tube exchangers by kind of fluid | 9 (8 rows, 1 note) | 252 (487) |
| Section A.11 list | the appendix's summary list of shortcut equipment-design guidelines, an outline in seven parts (I 1, II 76, III 37, IV 2, V 9, VI 20, VII 1) | 146 | 262-266 (507-515) |

The criteria block of Table 7.3-5, note rows and headings are counted as said above. Most rules of Table 6.6-1 are on the reactor form, which gets no card (the page, section 2, item 10); the table is on the list because the criterion takes it, not for its cards.

### Looked at and not on the list, with the reason

Turton:
- Table 11.1 (the steps of a procedure); the tables of conventions and symbols of chapter 1 (1.1 to 1.4, 1.6, 1.8 to 1.10); Tables 1.5 and 1.7 (the bench process's own data); the layout steps of section 1.5 and the lists of roles and of drawing kinds in chapter 1 (procedures and descriptions).
- Chapter 2: the steps of 2.3.1 (a procedure, worked on the bench process); the factors of 2.3.2 (facts for reading a drawing); the generic blocks of 2.3.3 (descriptions); the information bullets of 2.3.5; the three recycle structures of 2.4.2 (alternatives) and its question bullets; Table 2.2 (data of named refrigerants); the lists of Example 2.6 (a worked example); the summary bullets of 2.8 (what the chapter covered).
- Chapter 6: the numbered lists of 6.2 (they explain the rows of Table 6.1); the indented paragraphs on steam and water (not a list); boxed single statements anywhere in the book (single statements, not lists).
- Chapters 12 to 15: the reactor and separator questions of 12.2 and 12.3 (questions); the key considerations of 13.6.1 (questions); the list of 14.3.3 (in the discussion of a worked example, and it restates Table 11.13 item 4); the list of 15.10 (differences of methods).
- Chapter 17's tuning rules (running text); Table 20.1 (relations of performance, not rules); the tables of chapter 24 and of chapters 25, 28 and 29 (ethics, teamwork, reports); chapter 26 (safety, its hazard study of the bench process) and chapter 27.
- Data and cost tables of chapters 7 to 10 and of Appendix A; every table of an example, a problem or an appendix project (Appendices B and C).

Douglas:
- The single heuristics displayed like equations in the running text (point 4 of my reading: for your check).
- The guidelines for choosing a batch process in chapter 4 (running text under run-in headings).
- Questions: the decision lists of 5.4, 6.8, 7.3 and 7.6, and the hierarchy of decisions in chapters 1 and 13.
- Alternatives: the options for removing light ends in 7.3 (ordered by cost, the preference in the running text) and Table 7.3-7 (operations other than distillation, a bare list).
- Procedures: the decomposition of chapter 1, the steps of 4.3, Table 5.2-2, the procedures of chapter 8, the retrofit steps of 11.3, the procedures of chapter 13.
- Summaries with no rule: 1.3, 2.7, 3.5 (the topics covered), 4.3, 9.5, the summary of chapter 10, 11.3, 12.4.
- Worked examples, the case study and exercises: every example and table on the bench process in chapters 4 to 12 and Appendix B (its case study); Table 10.1-1 (the data and equations of a worked optimization).
- Data and costs: Table A.3-1 (values computed from a flooding correlation), Table C.2-1 (safe ranges of named materials), the data tables of Appendix A's examples, the selectivity data of chapter 4, the list of chemicals and the simulator tables of Appendix D, the cost tables of chapters 2 and 9 and of Appendix E, the conversion factors of Appendix F.

### The Douglas folder holds the whole book (the page, section 2, item 9)

The folder holds `original/Conceptual Design of Chemical Processes.pdf` (309 scanned pages, two book pages a scan), `img/` (eight page images) and an empty `text/`. The PDF runs from the contents (PDF pages 4 to 6) and the preface through chapters 1 to 13 and appendices A to F to the index. The printed page numbers run without a gap: the left book page is twice the PDF page less 18 at every page I read (PDF pages 10, 75, 87, 89, 93, 97, 99, 100, 101, 114, 115, 151, 170, 237, 252, 262 to 266, 282 and 309). So both books stand, and cards may come from both.

## Log

- 17:49 Started on machine A. Branch cut from `origin/sprint/b-s2-agents` at 931fb2d7. Read `RULES.md`, the page, amendments 119 and 120, the 27 rows of `handbook_heuristics.csv` and A1's loader of that file.
- 17:55 to 18:25 The two books read for the fixed list: Turton's tables and lists through the whole book; Douglas's PDF (no text layer) read from page images. The 27 rows' numbers checked at the page (11.8 rule 4; 11.10 rule 4; 11.11 rules 5, 6, 7, 12; 11.13 rules 3, 5, 6, 9; 11.14 rules 3, 4; 11.18 rules 8, 9, 10, 14): all as in the file.
- 18:21 Fetched. Amendment 121 read (section 121.4 for K-S2). K-S1's first push read (35beb3f1): the closed lists and the longest sentence.
- 18:30 The fixed list written (47 entries, 567 rules) with this note; pushed under the marker; the advising session told by message.

Cards per table: none yet.
