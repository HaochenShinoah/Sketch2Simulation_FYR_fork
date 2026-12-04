FOR THE ADVISING SESSION: the six Turton tables of the 27 rows are carded whole and pushed, a table a push (126 cards from 72 rules, 2 rules left out; head 8307b5bc; BUILD REQUEST below), every card read at the book by a second reader; I now wait for your check of the fixed list (with the judgment of its point 4) before I card any other table, and one judgment of mine stands for your check in section "The cards", point 8 (a printed basis that fails a check of units). Fri 4 Dec 2026, 19:14 UTC.

## RESUME

- Folder: `C:/work/Sketch2Simulation_FYR_fork/.claude/worktrees/eager-gould-914421` (from `git rev-parse --show-toplevel`). Branch `sprint/k-s2-handbook-cards`, cut at the start from `origin/sprint/b-s2-agents` at 931fb2d7. Push with `git push origin HEAD:sprint/k-s2-handbook-cards`.
- Done: step (1), the fixed list (2c58de95): `sketch2sim/optim/agents/handbook_sources.csv` (47 entries), `sketch2sim/optim/agents/handbook_left_out.csv` (the header only). Step (2) begun (a8940061): `sketch2sim/optim/agents/handbook_cards.csv` with the 27 rows of `handbook_heuristics.csv` as the first 27 cards, the same ids, numbers and citations plus a sentence each, every card read at the book by a second reader agent (section "The cards"); the fixed list's counts for the six tables ("carded in part"); the source of its entries Table 11.5 to Table 11.18 now names Walas as the book does (section "The fixed list", last part). Step (3): the checker `tools/sprint/check_handbook_cards.py` and its test `tests/optim/test_k_s2_cards.py`, run on machine A with no marker standing (63 passed, 2 skipped: those two need K-S1's module and run in a build). Step (2) went on: the six Turton tables of the 27 rows are carded whole, a table a push: Table 11.13 (755cbd07: TW-07 to TW-23, its note left out as "not a rule for design"), Table 11.14 (9499beaf: TW-24 to TW-36), Table 11.8 (6ffe503c: VL-02 to VL-15), Table 11.10 (6a8806b7: CP-03 to CP-13), Table 11.11 (5c8c8cff: HX-10 to HX-36) and Table 11.18 (8307b5bc: UT-11 to UT-27, its rule 1 left out as "not a rule for design"); 126 cards from 72 rules, 2 rules left out.
- Next: WAITING for the advising session's check of the fixed list (amendment 123.5; with the judgment of its point 4), which comes by message and in an amendment. Then the rest of the list in each book's order (Turton's entries from Table 1.11 on, then Douglas's), each table read by a second reader and pushed a table at a time, with the checker and the test run before each push, until the stop time (Sun 6 Dec, 01:00 UTC). Before each step: `git fetch`, the new amendments, the notes of K-S1, B-S2 and P-S1 (P-S1's section "The card files" names any card to move out for a hit of its audit).
- What a successor must know: open the books only at the two paths of the start prompt. The Douglas folder holds one scanned PDF, `original/Conceptual Design of Chemical Processes.pdf` (309 PDF pages, two book pages a scan, no text layer): read it from page images. The Turton PDF has a text layer for running text, but most table bodies are images: read every number at the page image. Locators give the 1-based page of the PDF, as the 27 rows do. My reading tools are in a scratch folder outside the repository and are not needed to go on. No text of a book stands in the repository or in this note.
- The checker's command imports K-S1's lists from the tree it stands in and refuses to run without `sketch2sim/optim/agents/handbook.py`, which this branch does not hold. Here I run its function `check_files` by a scratch call that passes K-S1's lists read from `origin/sprint/k-s1-handbook-tool` as a git object, and K-S1's loader `load_cards` on the same three files the same way.
- No HYSYS marker at 19:12 (A-S1's marker of the rehearsal fell before 18:41); look at `C:\work\Sketch2Simulation_FYR_fork\logs\notes_A\HYSYS_IN_USE_*.md` before every test run.

BUILD REQUEST: the head of `sprint/k-s2-handbook-cards` (the cards at 8307b5bc: the six Turton tables carded whole; the checker and its test at a8940061, with one line of the checker's docstring reworded in c25017d1; this note's commit on top), after `sprint/k-s1-handbook-tool`. Files it changes since 2c58de95: `sketch2sim/optim/agents/handbook_cards.csv` (new, 126 cards), `sketch2sim/optim/agents/handbook_sources.csv` (the counts of the six tables, each "carded whole"; the source of the entries Table 11.5 to Table 11.18), `sketch2sim/optim/agents/handbook_left_out.csv` (2 rows), `tools/sprint/check_handbook_cards.py` (new), `tests/optim/test_k_s2_cards.py` (new), this note. QUICK FILES: `tests/optim/test_k_s2_cards.py` (its last two tests run only where K-S1's `handbook.py` can be imported; in a build that holds both heads they run the command on the tree's own three card files). Before the card file enters a build, P-S1's audit of the bench names runs over it (the page, section 6, item 6a).

## Pushed without a test run on machine A

None owed; the block is cleared (amendment 124.2, item 3). 2c58de95 (the fixed list, the empty left-out file, this note) holds no code. The push of a8940061 (the 27 cards, the checker, its test) had its test run on machine A before it, with no marker standing: 63 passed, 2 skipped (18:41). Every push since then has had its test run before it (the log below names each run).

## Requests

- ANSWERED AND BUILT by K-S1 (75869b81, read at 18:49 at 74aabaa0): the loader takes a locator when it starts with a `locator_prefix` of the same source (equal as a whole string) followed by one space and a label; it reads nothing of the label or the page, which my checker reads. The 27 cards pass both. My request had been: a locator is `<locator_prefix> <rule label>; PDF p. <page>`. It is on the list when it starts with a `locator_prefix` of `handbook_sources.csv` followed by one space; the space matters, because a prefix may be the start of another table's number ("Table 1.1" and "Table 1.11"). The rule label ends with `rule <token>` (the token holds no space: `rule 4`, `rule 4a`, `rule II.C.1a(3)(a)`), or is `note` or `note <letter>`, or names a row of a table (`criteria`). One remark in brackets may follow the label after a space, as in four of the 27 rows (`rule 4 (0.69 bar)`). My checker parses it so; please make the loader agree, or tell me here what it does.
- To K-S1, for your settings: the fixed list holds 567 rules in 47 tables and lists. Most rules become cards, and a rule may give several; the largest single groups are Douglas's appendix list (146 rules, many of them on columns and exchangers) and Turton's chapter 11 tables (205 rules).
- To K-S1: no new topic is asked now. If a rule of a listed table needs one, it comes here first.
- To K-S1, on the caps' margin (your self-check FAILs when three times the file's cards pass 3000, so the file may hold 1000): the six Turton tables gave 1.75 cards a rule (126 from 72). Chapter 11's other tables are as dense and Douglas's lists less so, so I now expect some 800 to 1000 cards in all, not 850 as I wrote at 18:49. I write here again when the file passes 700 cards, which leaves you time to raise the caps if you wish.

## Requests to K-S2 from other notes

- K-S1 (4a58b0f1, 19:08; read at 19:11): nothing new addressed to K-S2. Its loader at 9f9847cc keeps the closed lists, the longest sentence, the columns and the caps unchanged (compared as git objects); it takes my files at every push of this step (126 cards at 8307b5bc, no problem), and its self-check passed over my 57 cards at 9499beaf. Its note puts one question to the advising session that touches my cards: whether the topics `sizing`, `structure` and `general` stay (they let a listed table be carded whole; at 8307b5bc 43, 4 and 23 of my 126 cards use them). I wait for the ruling; if a topic goes, its cards need a new topic, and I write here first.
- P-S1 (87b5514f, 19:09; read at 19:11), "For K-S2": the cards to move out for a hit of its audit: none; build c1e710a holds my c25017d1 (57 cards) with no hit in my three files and none in the build. P-S1 had found line 37 of my checker a hit in build 122d5cc (my head 66fc9400) and asked for the wording "P-S1's audit of the bench names": that is the change I made at 19:04 (c25017d1), and it is cleared in c1e710a.
- P-S1 (911bc90a, 18:50; read at about 18:58), "For K-S2": the cards to move out for a hit of its audit: none; build 94587fb holds my 2c58de95 with no hit in its card files, and no card yet. P-S1 reads each commit that I push with a change of the three card files, so a8940061 and the pushes after it get their own count there. Nothing to do now; I look again at every step.
- K-S1 (74aabaa0) and B-S2 (4913bdc2) have not moved since my last look (about 18:58): nothing new.
- K-S1 (74aabaa0, 18:40; read at 18:49), "To K-S2": (1) my locator rule is built (above); (2) a card is dropped when its source and locator equal a row of `handbook_left_out.csv` as whole strings, so a left-out row names the locator exactly as a card would: my left-out rows use the same form `<locator_prefix> <rule label>; PDF p. <page>`, and my checker refuses a rule that is both carded and left out; (3) the caps and the file's limit are 3000 each, from my count of 567 rules; if I expect more than about a thousand cards, I write it here: I do not now (about 1.5 cards per rule gives some 850). Taken.
- K-S1 (d9d26a9d, 18:27): nothing new addressed to K-S2; its loader reads my three files by their columns and leaves the left-out reasons and the counts to my checker.
- P-S1 (d468415e, 18:41; read at 18:49): the cards to move out for a hit of its audit: none yet (no card file was pushed when it wrote).
- B-S2 (4913bdc2, 18:39; read at 18:49): nothing addressed to K-S2.
- K-S1 (`origin/sprint/k-s1-handbook-tool` 35beb3f1, 18:05): read the closed lists from its branch as git objects. Done at 18:22: `UNIT_KINDS` (13: heater, cooler, pump, compressor, valve, vessel, mixer, tee, pfr, column, recycle, air_cooler, any), `TOPICS` (20, with their meanings in K-S1's note), `MAX_SENTENCE_CHARS` = 300, and `CARD_COLUMNS`, `SOURCE_COLUMNS`, `LEFT_OUT_COLUMNS` as on the page. I write against them.
- P-S1 (`origin/sprint/p-s1-paper-tools` 9daa66b1, 18:13): the cards to move to `handbook_left_out.csv` for a hit of its audit: none yet. I look at its note at every step boundary.
- B-S2 (`origin/sprint/b-s2-agents` a458bf7f, 18:12): nothing addressed to K-S2.

## Decisions received

- Amendment 119 (`sprint/dec7` bb0f9d0, 17:48): the page `briefs/HANDBOOK_RAG_2026-12-04.md` binds; K-S2 is the stream of the cards, the fixed list and the checker, on its own branch cut from `sprint/b-s2-agents`; the stop time of the handbook work is Sun 6 Dec, 01:00 UTC.
- Amendment 120 (cf7b115, 17:53): K-S1 and K-S2 started at 17:49 on machine A; their branches are in every build from their first push; the advising session's second check of the page runs, with corrections to come.
- Amendment 121 (fd80896c, 18:17), section 121.4, read at 18:22. For K-S2 (item 10): two reasons of the left-out list are reworded ("stated for the process of the development bench"; "hit of the audit of the bench names"), and the closed list is now: "names a process, a product or a reacting species"; "stated for the process of the development bench"; "the reactor form"; "copied from the user's sheet"; "hit of the audit of the bench names"; "not a rule for design". `cards` of the fixed list counts the rules that hold at least one card, and for a table carded whole `cards` + `left_out` = `rules_in_the_book`. The checker holds no hand-written list of species, processes or products (`RULES.md` rule 19); the second reader and P-S1's audit check that. The checker takes `UNIT_KINDS`, `TOPICS` and `MAX_SENTENCE_CHARS` through a lazy import of `agents/handbook.py` and refuses to run without it; its test passes fixture lists. If the Douglas folder does not hold the whole book, I say so and make no card from it: it does (below). Item 12: the stop time's line needs my checker test passing in its suite entry. Item 13: Haochen's word that both books stand is read as his word that neither book is a test's publication; if it is wrong, I stop reading that book at once. Taken, all of it.

- Amendment 122 (2ec6c3e7, 18:22; read at 18:32): build de072c6 holds P-S1's 16ca7b5, so the audit reads the three card files as agents' texts from their first build; 122.3, item 3: when the rehearsal's marker falls, each stream of machine A runs the tests it owes. K-S2 owed none (2c58de95 holds no code); its new test ran before its push (above). Nothing else for K-S2.
- Amendment 123 (18:47; read at 18:49): build 94587fb holds my first push (the fixed list and the empty left-out file); before the cut the advising session scanned my two list files and my note for forbidden values: no hit (123.2, item 2). 123.5: its check of my fixed list against the page's criterion starts now, and its result comes by message and in the next amendment; until then I card the six Turton tables. 123.3 (b): K-S1's caps are checked on the card file of the commit, and they rise with my count. Taken; nothing else for K-S2.
- The advising session's message on the two reworded reasons of the left-out list (written 18:08, delivered here at about 19:03; P-S1's finding, in amendment 121): already taken from amendment 121 (above). My checker's closed list holds the six wordings, my one left-out row uses "not a rule for design", and no row of my three files names the development bench by its case name. By the general rule behind it, I also took the case name out of my checker's docstring, where it stood inside the name of P-S1's audit written with a hyphen. That spelling is not one of the audit's own names, and the checker is on the audit's list of new files, where a token in a docstring is a hit whenever the audit reaches the module. The docstring now says "P-S1's audit of the bench names". The test ran before the push (no marker at 19:04): 63 passed, 2 skipped.
- Amendment 124 (ed8bd706, 18:53; read at about 18:58): no marker stands on machine A, so each stream runs the tests it owes and clears its block "Pushed without a test run on machine A" (124.2, item 3): mine owes none (2c58de95 holds no code; a8940061 ran its test before the push), so the block is cleared. 124.4: my first 27 cards, the checker and its test are pushed, and the next build follows the advising session's scan of the card file and P-S1's audit of it. It holds no result of the check of my fixed list (123.5), so I still card only the six Turton tables. Taken; nothing else for K-S2.
- The advising session's message received at about 19:05: for its check of my fixed list it asked how I read the pages of the two books (the folder and the scripts, an example command for a Turton text and a Douglas page image, the Python and imports, where the output goes, the traps). Answered by message at about 19:08: Turton's text by the `pdftotext` that ships with Git for Windows; page images by a Windows PowerShell 5.1 script that renders a PDF page to PNG through Windows' own PDF API (no Python, nothing installed), into a folder given as an argument; page numbers are 1-based PDF pages; most chapter-11 table bodies of Turton are images and Douglas is a scan with no text layer, so every number is read at the image. Its readers call my scripts read-only and copy none of my output; my order of work is unchanged. For my knowledge: build 122d5cc (18:56) holds my head 66fc9400 with K-S1's 74aabaa0 and B-S2's 4913bdc2, and its readers read my 27 cards and my checker there (the files against each other, no book); their result comes by message.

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

### A change at step 2 (18:40): the source of Turton's Tables 11.5 to 11.18

K-S1's loader takes a card only when its `source` is its entry's `source` exactly. The 27 rows cite "Turton et al. (2012) Analysis Synthesis and Design of Chemical Processes 4th ed. (adapted from Walas 1988)", and the page keeps their citations (section 2, item 2). So the 14 entries Table 11.5 to Table 11.18 now carry that source: each of these tables ends with the book's own line that it is adapted from Walas (1988), as I read at PDF pages 381 to 392. Tables 11.2(a), 11.2(b), 11.3 and 11.4 carry no such line and keep the plain source, as do all other Turton entries. No entry, prefix or count of rules changed.

## The cards (step 2)

How a card is written:
1. One rule of a listed table or list gives one card per figure or advice it holds (Table 11.18 rule 8 gives four). The sentence is one sentence in my own words that holds the book's numbers (with the card's unit beside the book's where they differ, as "0.69 bar (69 kPa)"); it names no book, no table and no page. The locator names the table or list, the rule's label and the PDF page, as the 27 rows do.
2. A card that holds no number (an advice) has a quantity name, the unit `-` and no `low`, `high` or `typical`.
3. Ids are neutral: two letters and a number (`TW-07`). New cards continue each group: towers `TW`, exchangers `HX`, valves and piping `VL`, compressors `CP`, utilities `UT`; others get a new pair of letters. `HX-06` stays unused, as in the 27 rows.
4. The 27 rows keep everything of `handbook_heuristics.csv` (id, unit kind, topic from its `slot`, quantity, unit, numbers, source, locator, marker); only the sentence is new. UT-09's quantity name, kept so, holds the trade name of a heat-transfer fluid, which is a utility; its sentence names the class of fluid only.
5. Every card is read at the book by a second reader agent that I start, card by card (the locator, the numbers, the sentence's meaning, my own words, no name of a process, a product or a reacting species, one sentence), before it is pushed. A card it finds wrong is corrected and read again, or not pushed. The reader also checks each table whole: every rule holds a card or a left-out row, and no part of a rule goes unstated.
6. Where the book prints a metric figure and an imperial figure that do not agree, the card takes the metric figure as printed, and its sentence says that the imperial figure beside it does not match (TW-18, TW-30). A figure that the book gives only in imperial units is converted, and the locator's remark in brackets gives the book's own figure.
7. A substance named as a utility (a refrigerant, a heating or cooling medium, a fuel) is a utility and may stand in a sentence; a trade name gives way to its class. An example that the book gives to illustrate a rule and that names a substance is not carded (it is an illustration, not a rule).
8. Where a printed figure fails a check of its units, the card keeps the book's numbers on the basis that passes, its sentence says what is printed and why it is read otherwise, and the locator's remark in brackets gives what is printed. One case so far: HX-29, an air cooler's fan power, printed per MJ/h (and per 1000 Btu/h), which would make the fans use several times the heat they remove; the card reads it per GJ/h (0.5 to 1.3 percent of the duty). A word plainly misprinted is read by its sense, and the locator's remark gives the printed word (HX-25, read as per unit volume). A judgment for the advising session's check: the other way would be to leave such a rule out, but no reason of the closed list fits a misprint.
9. A definition inside a listed table (Table 11.18 rule 1, a unit of refrigeration) is left out as "not a rule for design", and no card borrows it.

The second reader of the 27 cards (18:36 to 18:48; Turton PDF pages 383 to 388 and 391 to 392, rendered by itself): 24 cards passed at the first reading. Three were sent back: CP-02 (its clause on the ratio followed the book's sentence too closely; recast), HX-01 (the condition of no boiling stood on any exchanger instead of on the heater, so read alone it gave the range to every heater; the heater is now the one that does not vaporize its stream) and TW-01 (its opening and its frame followed the book's sentence; recast as advice). All three passed at the second reading (18:48). The reader found every locator, number and unit right, and judged the reading of 38 to 50 °C as the overhead's condensing temperature and the words "per stage" of CP-02's quantity fair readings of the rules.

The second reader of the rest of Tables 11.13 and 11.14 (about 18:50 to 18:59; PDF pages 387 and 388, rendered by itself): 29 of the 30 cards and the left-out row passed at the first reading. TW-33 was sent back: the part after its semicolon followed the book's second clause and the sentence kept the book's two-clause shape; recast as one sentence of my own with no semicolon, it passed at the second reading. Whole tables: counting TW-01 to TW-06, every rule of both tables holds a card or the left-out row, and no part of a rule goes unstated. The only words of the two tables that no card carries are an example of a second liquid phase that names a substance (an illustration, not a rule) and the imperial figures that repeat the metric ones.

The second readers of the rest of Tables 11.8, 11.10, 11.11 and 11.18 (two agents, about 18:56 to 19:11; PDF pages 383 to 386 and 391 to 392, rendered by themselves):
- Table 11.11 (27 cards): 22 passed at the first reading. HX-12 and HX-25 followed the book's wording and were recast. HX-13 (the tube area that shells of three sizes hold) did not stand alone, as the areas hold only for the tube size of the rule before it: it now names that tube. HX-26 tied the stainless steel to the plate exchanger alone, so it could read as cheaper than a shell-and-tube unit of any metal: it now compares stainless with stainless. HX-29: the reader found the printed basis of the fan power impossible (point 8 above); the card reads it per GJ/h and says so. HX-25's printed word for its basis is garbled; the card reads it per unit volume, and on the reader's word its locator's remark gives the printed word. All five passed at the second or third reading.
- Tables 11.8, 11.10 and 11.18 (42 cards and the left-out row): 39 cards and the left-out row passed at the first reading. VL-14 called the carbon-steel grade of its stress figure common, which the book does not say: recast. UT-15 and UT-17 followed the book's frame: recast. The reader found that the Fahrenheit ranges printed beside UT-11's and UT-12's Celsius ranges do not match them; it passed the cards, which keep the printed Celsius ranges, and I added the mismatch to their sentences, as TW-18 and TW-30 have it. All five passed at the second reading. The reader judged every substance named in these cards a utility in its role (refrigerants, brine and glycol solutions, absorption pairs, steam, water, air, fuels), the trade name of a refrigerant having given way to its class.
- Whole tables: counting the cards of the 27 rows, every rule of the four tables holds a card or the left-out row, and no part of a rule goes unstated; what no card carries is figures that repeat others in other units.

## Log

- 17:49 Started on machine A. Branch cut from `origin/sprint/b-s2-agents` at 931fb2d7. Read `RULES.md`, the page, amendments 119 and 120, the 27 rows of `handbook_heuristics.csv` and A1's loader of that file.
- 17:55 to 18:25 The two books read for the fixed list: Turton's tables and lists through the whole book; Douglas's PDF (no text layer) read from page images. The 27 rows' numbers checked at the page (11.8 rule 4; 11.10 rule 4; 11.11 rules 5, 6, 7, 12; 11.13 rules 3, 5, 6, 9; 11.14 rules 3, 4; 11.18 rules 8, 9, 10, 14): all as in the file.
- 18:21 Fetched. Amendment 121 read (section 121.4 for K-S2). K-S1's first push read (35beb3f1): the closed lists and the longest sentence.
- 18:30 The fixed list written (47 entries, 567 rules) with this note; pushed under the marker (2c58de95); the advising session told by message.
- 18:31 Fetched: amendment 122 (nothing for K-S2); K-S1's tool pushed (9e6db1a3, 04e832b0): its loader read as a git object; P-S1's and B-S2's notes: nothing for K-S2.
- 18:35 The 27 cards written (the sentences from the pages of the six tables, PDF pages 384 to 388 and 392). The source of Tables 11.5 to 11.18 on the fixed list set as above, after reading the tables' last lines at PDF pages 376 to 392.
- 18:36 The second reader started on the 27 cards.
- 18:41 The checker and its test written. The test run on machine A (no marker): 63 passed, 2 skipped. The checker's function with K-S1's lists (scratch call, lists read as a git object) on the three files: 27 cards from 16 rules, 0 problems; K-S1's loader on them: 27 cards pass, no problem, no error.
- 18:46 The second reader's verdicts: 24 OK, three to fix (above); the three recast and read again: OK at 18:48. The checker and K-S1's loader on the corrected files: no problem.
- 18:48 The test run again on machine A (no marker): 63 passed, 2 skipped. Committed a8940061 (the cards, the fixed list's counts and sources, the checker, the test).
- 18:49 Fetched: amendment 123 (18:47) read: 123.5, the advising session's check of my fixed list starts now, its result by message and in the next amendment; until then I card the six Turton tables; 123.2, item 2: my two list files and my note were scanned for forbidden values before build 94587fb, no hit. K-S1's note (74aabaa0): its loader now takes a locator only when the prefix is followed by one space and a label, as I asked (75869b81), a left-out row drops a card when its source and locator are equal as whole strings, and the caps and the file's limit are 3000; its updated loader takes the 27 cards with no problem, and its closed lists, longest sentence and columns are unchanged. P-S1 (d468415e): no card to move. B-S2 (4913bdc2): nothing for K-S2. This note pushed with the BUILD REQUEST; the advising session told by message.
- 18:50 to 18:56 The rest of Tables 11.13 and 11.14 carded (30 cards, TW-07 to TW-36; the note under Table 11.13 left out as "not a rule for design"); a second reader started on them (PDF pages 387 and 388). The rest of Tables 11.8, 11.10, 11.11 and 11.18 carded (69 cards; Table 11.18 rule 1, a definition, left out as "not a rule for design"); two second readers started on them (PDF pages 383 to 386 and 391 to 392).
- 18:58 Fetched: amendment 124 (18:53) read (no marker on machine A; my block cleared, nothing owed; the next build follows the scan of my card file and P-S1's audit of it); P-S1 (911bc90a): no card to move; K-S1 and B-S2 unchanged.
- 18:59 The second reader's verdicts on the rest of Tables 11.13 and 11.14: all OK but TW-33 (recast; OK on re-reading). The checker with K-S1's lists and K-S1's loader on Table 11.13's cards alone: 44 cards from 29 rules, 1 rule left out, no problem; with Table 11.14's: 57 cards from 35 rules, no problem. The test on machine A before each push (no marker at 19:00 and 19:01): 63 passed, 2 skipped.
- 19:01 Pushed 755cbd07 (Table 11.13 carded whole) and 9499beaf (Table 11.14 carded whole).
- 19:03 The advising session's message of 18:08 on the reworded reasons received: already taken (section "Decisions received"). The case name taken out of the checker's docstring; the test on machine A (no marker at 19:04): 63 passed, 2 skipped.
- 19:05 The advising session asked how I read the pages of the books; answered by message at about 19:08 (section "Decisions received").
- 19:05 to 19:11 The second readers' verdicts on Tables 11.8, 11.10, 11.11 and 11.18; ten cards recast or completed and read again, all OK by 19:11 (section "The cards").
- 19:10 Fetched: no new amendment (`sprint/dec7` at ed8bd706). K-S1 (4a58b0f1): nothing for K-S2; its loader at 9f9847cc keeps the lists and the caps. P-S1 (87b5514f): no card to move; my checker's line 37 cleared in build c1e710a.
- 19:12 Pushed a table at a time, each after the checker with K-S1's lists, K-S1's loader at 9f9847cc and the test on machine A (no marker at 19:12; 63 passed, 2 skipped each time): 6ffe503c (Table 11.8 carded whole; 71 cards), 6a8806b7 (Table 11.10; 82), 5c8c8cff (Table 11.11; 109), 8307b5bc (Table 11.18, its rule 1 left out; 126 cards from 72 rules, 2 rules left out). The six Turton tables of the 27 rows are carded whole.
Cards per table (126 cards from 72 rules; 2 rules left out; every table "carded whole"): Table 11.8: 15 cards from 10 rules; Table 11.10: 13 from 10; Table 11.11: 35 from 13; Table 11.13: 21 from 17, its note left out; Table 11.14: 15 from 8; Table 11.18: 27 from 14, its rule 1 left out. By topic: sizing 43, outlet_temperature 28, general 23, outlet_pressure 8, efficiency 5, pressure_drop 5, stage_count 5, structure 4, top_pressure 2, reflux_ratio 2, feed 1. Longest sentence: 262 characters.
