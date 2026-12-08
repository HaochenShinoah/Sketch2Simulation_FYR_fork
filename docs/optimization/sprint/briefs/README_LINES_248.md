# The README lines of amendment 248

This page belongs to amendment 248 (248.3, step 3). It gives fifteen places in three README pages of the branch `release`. For each place: the file, the old text and the new text. A text is a whole line or a part of one line. Each old text stands exactly once in its file. Replace the old text by the new text and change nothing else in the line. Keep the line ends as they are (LF).

## A. `README.md`

### A1. The six cases

Old:

```text
- `Test1` to `Test6` are the test cases.
```

New:

```text
- `Test1` to `Test6` are six more cases. They come from six of eight test sets whose files were kept from the build sessions (the AI coding sessions that wrote most of the code of the optimization layer) until 6 December 2026, about 15:59 UTC; some facts about them had reached build sessions before that minute, as [ORIGIN.md](docs/optimization/sprint/ORIGIN.md) lists. Since then they are case studies developed with access, like `cs4`: some of their files were changed, the code was mended after their stops, and the two sets that had not passed the chain at the commit then in use were dropped (one of them had passed it only in two trial runs with changes that were never merged; the project's design log, which is not in this repository, gives no reason of the repository's owner). The runs that the project reports were made after that minute. Attempts that started before it were blind attempts; section 3.4 of that page says what the design log holds of them. Read section 3 of that page before you rely on a result of the six.
```

### A2. The freeze page

Old:

```text
- [FREEZE.md](docs/optimization/sprint/FREEZE.md): the freeze of the tests, with the hashes of their files, the log of the test runs and the disclosures of who saw what.
```

New:

```text
- [FREEZE.md](docs/optimization/sprint/FREEZE.md): the freeze of the eight test sets of that time under their old labels, with the hashes of their files as they were frozen, the table of the development cases, the log of the test runs with the row of the opening, and the disclosures of who saw what. The rename after the opening wrote the new label of the case into the answer sheet and the source sheet (`answers.json`, `source.json`), the drawing record (`drawing.json`) and the settings workbook of each of `Test1` to `Test6`, and some of these files were also changed, so no sheet and no workbook has its frozen hash; only the drawings kept their bytes ([ORIGIN.md](docs/optimization/sprint/ORIGIN.md), 3.1 and 3.3).
```

### A3. The page of the prompt readings

Old:

```text
- [PROMPT_READING.md](docs/optimization/sprint/PROMPT_READING.md): every hint in the agents' prompt texts that fits cs4 better than a general case.
```

New:

```text
- [PROMPT_READING.md](docs/optimization/sprint/PROMPT_READING.md): the first two readings of the agents' prompt texts, with 9 hints that fit cs4 better than a general case. A third reading found 23 hints in 40 items; `KNOWLEDGE_FLOW.md`, section 5, item 16, sums it up, and its full list is not in this tree.
```

### A4. What a sheet never holds

Old:

```text
Each is an agent's choice or a solved result.
```

New:

```text
Each is an agent's choice or a solved result. One case differs, in both of its forms: the answer sheet of `Test2` gives the stage count of its column, which its publication prints, and its feed stage, which is a user's reading of a number that the publication prints. No agent chooses these two in a run of `Test2` ([ORIGIN.md](docs/optimization/sprint/ORIGIN.md), 3.3). `ANSWERS_FORMAT.md` allows an answer entry of a stage count, a feed stage or a property package where the source prints or states it; no answer sheet of the seven cases gives a property package. A source sheet may still list such a value in a line classed comparison only, which only the answer check and the prompt audit of the chain read: the source sheet of `cs4` lists its package, its stage count and its feed stage in this way.
```

### A5. The two HYSYS cases

Old:

```text
the light gate hashes both before and after each HYSYS stage, and no stage reads them ([STRUCTURE.md](docs/optimization/sprint/STRUCTURE.md), section 10). No case folder holds a HYSYS file.
```

New:

```text
the light gate hashes both before and after each HYSYS stage and opens them for nothing else, and no stage opens them as a HYSYS case ([STRUCTURE.md](docs/optimization/sprint/STRUCTURE.md), section 10). `probe16_cs4_oracle.hsc` entered git on 8 December 2026: the seven runs that the project reports hashed a copy that git did not hold then. The light gate refuses a start where a copy has another SHA-256 than the one that the code expects (`PROTECTED_SHA256` in `sketch2sim/optim/run_search.py`, and the same two values in `PROTECTED` in `sketch2sim/optim/spec_loop/__main__.py`, which refuses in the same way), and the committed file has that SHA-256 ([DATA.md](docs/optimization/sprint/DATA.md), section 6). No case folder holds a HYSYS file.
```

### A6. The tree drawing

Old:

```text
# the pages of the general chain and of its tests, the development
```

New:

```text
# the pages of the general chain and of the test sets, the development
```

### A7. The line of the origin page

Old:

```text
where the code comes from, and the order of the development and the tests.
```

New:

```text
where the code comes from, and the order of the development and of the work with the test sets.
```

## B. `case_studies_excel/README.md`

### B1. The cases

Old:

```text
- The test cases: `Test1` to `Test6`. `cs4` is the development case.
```

New:

```text
- The cases: `cs4` is the development case. `Test1` to `Test6` come from test sets whose files were kept from the build sessions (the AI coding sessions that wrote most of the code of the optimization layer, `sketch2sim/optim`) until 6 December 2026, about 15:59 UTC (some facts about them had reached build sessions before that minute); since then they are case studies developed with access (`docs/optimization/sprint/ORIGIN.md`, section 3).
```

### B2. The record check

Old:

```text
- `record_check`: the project's check of a run of record. Among other things, it checks that every input of the run is the file that git holds at the run's commit.
```

New:

```text
- `record_check`: a check that the project wrote for an older definition of a run of record. Among other things, it checks that every input of the run is the file that git holds at the run's commit. The seven runs that the project reports do not pass it (`docs/optimization/sprint/ORIGIN.md`, section 5, item 9).
```

### B3. What no file may hold

Old:

```text
the property package, a column's stage count and its feed stage among them)
```

New:

```text
the property package, a column's stage count and its feed stage among them; but the case `Test2` gives the last two, as `docs/optimization/sprint/ORIGIN.md`, 3.3, says)
```

### B4. The source files

Old:

```text
of five of the six test cases, which no prompt reads.
```

New:

```text
of five of the six cases `Test1` to `Test6`, which no prompt reads.
```

### B5. The record check and a run from a workbook

Old:

```text
and it is not changed for runs from workbooks, so such a run does not pass it.
```

New:

```text
and it is not changed for runs from workbooks. No run of the run script passes it, in either form (`docs/optimization/sprint/ORIGIN.md`, section 5, item 9).
```

## C. `case_studies/README.md`

### C1. A run in the workbook form

Old:

```text
A run in the workbook form is a development run, not a run of record (one of the project's own runs whose results are reported, started from the JSON folders here at one fixed commit),
```

New:

```text
A run in the workbook form is a development run and not a run of record (one of the project's own runs whose results are reported, started from the JSON folders here at one fixed commit; the runs of record were development runs as well, as every run of the script is),
```

### C2. The numbers of a test's search line

Old:

```text
its search line carries the four numbers of a test's search line:
```

New:

```text
its search line carries the four numbers that the project had fixed for the search line of a held-out test (a line with `--kind test`; `docs/optimization/sprint/ORIGIN.md` says what the held-out tests were):
```

### C3. Lines of the source sheets that were changed

Old:

```text
production target from the settings workbook, and the prompt audit looks for its value in every prompt.
```

New:

```text
production target from the settings workbook, and the prompt audit looks for its value in every prompt. In the source sheets of `Test1` to `Test6` some lines were changed or added after the six sets were opened to the build sessions on 6 December 2026, about 15:59 UTC (`docs/optimization/sprint/ORIGIN.md`, 3.3, lists the kinds of change).
```
