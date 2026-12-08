# Case studies in the workbook form

The seven case studies of `case_studies`, `cs4` and `Test1` to `Test6`, in the workbook form: each case gives its answers and its source as two workbooks in place of the JSON files. The JSON folders of `case_studies` stay the record ("Limits" below). Git keeps every file here byte for byte (`.gitattributes`, `case_studies_excel/** -text`).

Before the first run, set up the clone as the section "Before the first run" of `case_studies\README.md` says. That section stands in `case_studies\README.md` alone, and a refusal of the copied run script names it there.

## Words used here

- A run: one start of the run script for one case. In this folder the script first converts the two workbooks into JSON files ("What the conversion writes, and where" below), then starts two commands, one after the other. Line 1 is the chain: the stages from the drawing to the dry run (`checks`, `fork`, `basis`, `d0`, `loop`, `accept`, `export`, `dry_run`). Line 2 is the search, the optimization itself; it starts only after line 1 has ended with exit 0, and not where `-StopAfter` is given.
- A run of record: one of the project's own runs whose results are reported, started from the JSON folders of `case_studies` at one fixed commit.
- `record_check`: a check that the project wrote for an older definition of a run of record. Among other things, it checks that every input of the run is the file that git holds at the run's commit. The seven runs that the project reports do not pass it (`docs/optimization/sprint/ORIGIN.md`, section 5, item 9).
- The cases: `cs4` is the development case. `Test1` to `Test6` come from test sets whose files were kept from the build sessions (the AI coding sessions that wrote most of the code of the optimization layer, `sketch2sim/optim`) until 6 December 2026, about 15:59 UTC (some facts about them had reached build sessions before that minute); since then they are case studies developed with access (`docs/optimization/sprint/ORIGIN.md`, section 3).
- The loaders: the code that reads a JSON file of a case (`answers.json`, `source.json`, `reactions.json`) and checks it against its format before a stage uses it.
- `-Machine B`: `B` is only a short label of the computer, as in the run name `Test1_B1_xl`. Any label of at most 12 letters and digits does.

## The files of one case

| File | What it is |
| --- | --- |
| `downloads/CASE.png`, the drawing | a byte copy of `case_studies\CASE\downloads\CASE.png` |
| `setting_CASE.xlsx`, the settings workbook | a byte copy of `case_studies\CASE\setting_CASE.xlsx`. Do not save it in Excel: these words hold for the seven copied workbooks of this folder, which a test holds equal to their originals, and each run records the workbook's SHA-256, so line 2 refuses a workbook that differs from line 1's. A new case makes its own settings workbook ("A new case", step 3). |
| `case_CASE.xlsx`, the case workbook | the answer sheet (`answers.json`), and the reactions (`reactions.json`) where the case has them (`cs4` alone) |
| `source_CASE.xlsx`, the source workbook | the source sheet (`source.json`), with the case label, the image's file name and the image's SHA-256 of the drawing record (`drawing.json`) |

In `cs4`, `case_cs4.xlsx` becomes `answers.json` and `reactions.json`, and `source_cs4.xlsx` becomes `source.json` and, with the image, `drawing.json` ("What the conversion writes, and where" below). `setting_cs4.xlsx` and `downloads/cs4.png` go to the run as they are. [ANSWERS_FORMAT.md](../docs/optimization/sprint/ANSWERS_FORMAT.md) gives the format of the answer and source sheets, and `case_studies\README.md`, "The files of one case", says what each JSON file is.

A case folder here holds no JSON file. The package's own commands wrote the two workbooks of each case from the JSON files of `case_studies`, never by hand ("From JSON files to workbooks" below). The cell `source_sheet_sha256` of each case workbook is empty: the conversion fills it with the SHA-256 of the source file that it writes. The cell `image_sha256` of each source workbook here is typed, and the conversion checks it against the image. A SHA-256 in either cell is written as 64 hexadecimal digits in lower-case letters, as the cell's note says. The conversion compares a typed hash exactly, so it refuses the same digits in upper-case letters (exit 3).

At the top of this folder stand `run_case_study.ps1` and `show_runs.ps1`, byte copies of the two scripts of `case_studies` (a test holds them equal).

## A new case

1. Make the case folder `case_studies_excel\CASE` beside the seven, where `CASE` is the case label: a short label of letters and digits (`_` and `-` are also taken), beginning with a letter or a digit, of at most 64 characters, since the chain takes no longer label (`CASE_LABEL` in `tools/sprint/run_case.py`).
2. Write the two empty workbooks, from the root of the clone, with the environment of "Before the first run":

   ```powershell
   .venv\Scripts\python.exe -m sketch2sim.optim.case_sheet new case_studies_excel\CASE\case_CASE.xlsx
   .venv\Scripts\python.exe -m sketch2sim.optim.case_sheet source-new case_studies_excel\CASE\source_CASE.xlsx
   ```

3. Put the drawing as `downloads\CASE.png` into the case folder. Make the settings workbook `setting_CASE.xlsx` from the template that the repository ships, fill its sheet `run` (`run_name` first, then `production_target` with its unit, `t/y` or `kg/h`, `product_name`, `purity_min` where the case sets one, and `operating_hours`) and the rows of `utilities`, `prices` and `economics` only where the published text prints a value for the case, save it, and check it:

   ```powershell
   .venv\Scripts\python.exe -m sketch2sim.optim.settings new case_studies_excel\CASE\setting_CASE.xlsx
   .venv\Scripts\python.exe -m sketch2sim.optim.settings check case_studies_excel\CASE\setting_CASE.xlsx
   ```

   `new` copies the template and refuses a file that stands already; `check` says `accepted` when the workbook loads. The section "The settings workbook" of the top `README.md` of the repository, and section 1 of `docs/optimization/sprint/USER_SHEET.md`, say what this workbook holds. It is yours: save it in Excel while you fill it. Once a run has started, leave it as it is, since line 2 refuses a workbook that differs from line 1's.
4. Fill the source workbook first. Each header cell has a note: point at the cell to read it. In sheet `source`, type the case label into the cell `case`, the source into `citation`, and `downloads/CASE.png` into `image_file`. Leave `image_sha256` empty: the conversion fills it with the image's SHA-256 (a typed one is 64 hexadecimal digits in lower-case letters). In sheet `lines`, one line of the source per row, each with an id of its own: type `p01` in the first row and drag it down, and Excel counts on. A value made of parts (a composition or a list) goes into sheet `parts`, one row per part. Sheet `not_given` records what the source does not give.
5. Fill the case workbook. Its sheets, in their order: `case`, one row: the case label in `case` (the same as in the source workbook: the conversion refuses two workbooks that name different cases), `answers_version` 1, `status` `draft` (or `confirmed`, once the user has confirmed each value), and `package` `not given`, since the agent chooses the property package (section 3 of `docs/optimization/sprint/USER_SHEET.md` lists what no file that a stage reads may hold, the property package, a column's stage count and its feed stage among them; but the case `Test2` gives the last two, as `docs/optimization/sprint/ORIGIN.md`, 3.3, says); `reactions_version` only where the case has reactions; leave `source_sheet_sha256` empty. `components`: one component per row, by its HYSYS library name. `product`: the product stream's label on the drawing, its component, and its purity as a mole fraction. `values`: one answer entry per row, the feed values and the values that a row of `columns` names. `compositions`: the fractions of each composition, one row per component. `columns`: one distillation column per row, where the drawing has one, with `stages` and `feed_stage` `not given`. `answers_to_questions`: assisted answers only, after a failed run, from version 2; leave it empty at first. The seven sheets from `reactions` to `limits` hold the reactions and the limits on a unit, only where the drawing has a reactor (of the seven cases here, `cs4` alone). Each header cell has a note, and `docs/optimization/sprint/USER_SHEET.md` says what a case may hold and where each value must come from. In an entry whose source is `drawing` or `answer`, the cell `source_ref` names the id of the source's line (for the package and the purity, the cells `package_source_ref` and `purity_source_ref`). Left empty, such a cell is filled by the conversion with the id of the one line that has the entry's quantity, value, unit, bases and place, and the conversion stops where no line or more than one line has them.
6. Check the case workbook alone, then both workbooks together by the conversion into a new folder of your own. The command makes the folder, and it refuses a file of its names that stands there already, so give each check a new folder, or delete the old one first:

   ```powershell
   .venv\Scripts\python.exe -m sketch2sim.optim.case_sheet check case_studies_excel\CASE\case_CASE.xlsx
   .venv\Scripts\python.exe -m sketch2sim.optim.case_sheet case-to-json --case-workbook case_studies_excel\CASE\case_CASE.xlsx --source-workbook case_studies_excel\CASE\source_CASE.xlsx --image case_studies_excel\CASE\downloads\CASE.png --out runs\CASE_check
   ```

   Exit 0 means that the two workbooks convert and that the loaders accept the JSON files written. The chain's own answer check comes later, at the first stage of a run (`checks`). At any other exit the command prints one line for each problem ("Exit codes and output lines" below).
7. Commit the files of the case folder, added by name, before the first run ("Limits" below).

## Exit codes and output lines

Each command of the package, `python -m sketch2sim.optim.case_sheet COMMAND`, ends with one of these exit codes:

| Exit | Meaning |
| --- | --- |
| 0 | done |
| 2 | a usage error: the command or a flag is missing, unknown, or not allowed with another; the command prints its usage and the line `{"code": "usage"}` |
| 3 | refused: a problem of an input file, of a path, of a workbook or of a loader, one line for each; the command leaves no file written |
| 4 | the contents differ (`roundtrip`, `compare` and `source-compare`) |
| 5 | an error of the converter itself: the line `{"code": "internal"}`; for `self-check`, one line `self_check` for each check that fails |
| 6 | equal in every value, but the keys of an object stand in another order than in the file compared (lines `key_order`); `from-json` and `source-from-json` have written the workbook all the same |
| 7 | equal in every value that the code reads, but the empty list of limits of a reactions file is written in the other form (a line `absent_key`); `from-json` has written the workbook all the same |
| 130 | stopped by Ctrl+C; the command removes what it had written |

Each line of the output is one JSON object. It names the problem by a code word and its place, never a value. For example, `check` prints this line for a made-up case workbook whose cell `status` holds a word that is not in its list:

```text
{"code": "not_in_list", "sheet": "case", "cell": "D2", "rule": "a cell with a list holds one of the words of its list, which are the formats' words"}
```

`code` names the kind of problem. `sheet` and `cell` give its place in a workbook; for a missing column, `sheet` and, in `where`, the column's name. Any other place is given by `file`, the role of a file (as `source_workbook` or `image`), and by `where`: a key path inside the file; the word `file` for the whole file, or `loader` where a loader stops with an error other than its own refusal; the role of a path of the command line (as `dest`, the workbook to write, or `out`, the folder of `case-to-json`); the name of a file that the command writes, where it stands already (as `answers.json`); or the flag `image_file`. A line of a loader's refusal may also give `loader_code`, the loader's own word for the problem. `rule` gives the rule that the place breaks, where the line has one.

## From JSON files to workbooks

The two workbooks of each case here were written from the JSON files of `case_studies` by these commands, from the root of the clone (`CASE` is the case label):

```powershell
.venv\Scripts\python.exe -m sketch2sim.optim.case_sheet from-json --answers case_studies\CASE\answers.json --empty-pin case_studies_excel\CASE\case_CASE.xlsx
.venv\Scripts\python.exe -m sketch2sim.optim.case_sheet source-from-json --source case_studies\CASE\source.json --drawing case_studies\CASE\drawing.json case_studies_excel\CASE\source_CASE.xlsx
```

For `cs4`, the first command also takes `--reactions case_studies\cs4\reactions.json` (before `--empty-pin`), and the second also takes `--image-file downloads/cs4.png` (before the workbook's name), since cs4's drawing record names the image's original place ("Limits" below). `--empty-pin` leaves the cell `source_sheet_sha256` empty, so that the conversion fills it; `--image-file` gives the text of the cell `image_file` in place of the drawing record's. Each command refuses a workbook that stands already (exit 3). When the workbooks here were written, `from-json` also got a record file, `--record FILE`, in a folder outside the clone; the lines here leave it out, and the workbook is the same without it. `from-json` ended with exit 0 for all seven cases. `source-from-json` ended with exit 0 for `cs4` and with exit 6 for `Test1` to `Test6`, for the reason of the item on the order of keys in "Limits", and it wrote each workbook. Each workbook was then compared with the files that it came from:

```powershell
.venv\Scripts\python.exe -m sketch2sim.optim.case_sheet compare --workbook case_studies_excel\CASE\case_CASE.xlsx --answers case_studies\CASE\answers.json --empty-pin
.venv\Scripts\python.exe -m sketch2sim.optim.case_sheet source-compare --workbook case_studies_excel\CASE\source_CASE.xlsx --source case_studies\CASE\source.json --drawing case_studies\CASE\drawing.json
```

For `cs4`, `compare` also takes `--reactions case_studies\cs4\reactions.json`. With `--empty-pin`, `compare` leaves the pin out and says so in one line (`not_compared`). `compare` ends with exit 0 for all seven cases; for `source-compare`, see "Limits".

## Filter, do not sort

The sheets `lines`, `parts` and `not_given` of a source workbook carry an auto filter, and `lines` keeps `id`, `quantity`, `kind` and `label` in view. Filter to find rows; do not sort.

- Clear every filter (Data, Clear) before you save. A row that a filter hides is a hidden row, and the converter refuses a hidden row (exit 3).
- A sort of `lines` or `not_given` changes the order of the lines in the converted file, and a compare with the JSON case then ends with exit 4. A sort of `parts` changes the order of an object's keys where it moves a key of the object before another, and the compare then ends with exit 6 (exit 0 where it moves none). The run reads the lines by their id, so a sort changes no value.
- A sort by id does not bring back the order. If you sorted by mistake, close the workbook without saving.

## Running a case of this folder

The run script takes its case folders from its own folder, and `show_runs.ps1` shows every run of the clone's `runs` folder. So these two lines, from the root of the clone, run a case of this folder and show the runs:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\case_studies_excel\run_case_study.ps1 -Case Test1 -Machine B
powershell -NoProfile -ExecutionPolicy Bypass -File .\case_studies_excel\show_runs.ps1
```

Begin with `-PrintOnly` at the end of the first line: it prints the converter's line and the two lines of the run, and it starts nothing and writes nothing. The parameters are those of `case_studies\README.md`, "Running one case". The usage lines inside the two copied scripts name `case_studies`, since the copies are byte copies; the same lines work with `case_studies_excel` in its place.

A run whose line 2 ends with exit 0 also gets a results page, `runs\RUNNAME.results.html` beside the run folder (as `runs\Test1_B1_xl.results.html`), with its own console file `runs\RUNNAME.results.console.txt`; the window then shows `results page: runs\RUNNAME.results.html` once, just above the closing lines. Where no page is written, the window shows no such line, and where the step ran, its console file says why. The page step never changes the script's exit code, also after a Ctrl+C during the step (unlike a Ctrl+C during the conversion, below, which ends with exit 2). To build the page of a run by hand, start `.venv\Scripts\python.exe -m sketch2sim.optim.results_page --run runs\RUNNAME` from the root of the clone. `case_studies\README.md`, "Where the results go", says when a page is made.

## What the conversion writes, and where

At the real start, before line 1, the script converts the two workbooks with `case-to-json` into the folder `runs\RUNNAME.sheets`. Neither `-PrintOnly` nor `-SearchOnly` converts. The conversion writes, in this order:

- `source.json`;
- `answers.json`, its pin `source_sheet_sha256` filled with the SHA-256 of that `source.json`;
- `reactions.json`, where the case workbook holds a reaction;
- `drawing.json`, with the case, the source file and its SHA-256, and the image's file name and its SHA-256;
- the record `sheet_conversion.json`, with the SHA-256 of each workbook, of the image and of each file written.

The converter's output goes to `runs\RUNNAME.sheets.console.txt`. The two lines then take `--answers` and `--source-sheet` from that folder, and `--reactions` where the conversion wrote that file. A Ctrl+C during the conversion stops the converter too: it ends with exit 130, or with -1073741510 (0xC000013A) where the Ctrl+C comes before the converter's own handler, and the script takes either code as its own stop. The script waits for the converter's end, shows `run RUNNAME: this script stopped while the converter ran; converter exit N; no line started`, starts no line and ends with exit 2. `case_studies\README.md`, "The workbook form", says the rest: what the window shows, a failed conversion, and `-SearchOnly`.

## Limits

- A run from this folder is a development run under a name of its own: the default run name ends with `_xl`, as in `Test1_B1_xl`. It is not a run of record: the JSON folders of `case_studies` stay the record. The record check (`record_check`) reads each input of a run from git at the run's commit, and it is not changed for runs from workbooks. No run of the run script passes it, in either form (`docs/optimization/sprint/ORIGIN.md`, section 5, item 9).
- A converted file is equal by value to the JSON file of `case_studies`, not a byte copy. Every file that the converter writes has one layout (indent 2, ASCII, one line feed at the end, a fixed key order), and the same workbooks give the same bytes on every conversion.
- A whole number that a JSON file writes with a decimal point, as 2.0, comes back as a whole number, 2. This changes no value. Such numbers stand in cs4's answers (7) and reactions (1), whose text reaches a prompt, so a prompt of a run from this folder may differ from the JSON run's in these numbers and in its spacing. They also stand in the source files of cs4 and of five of the six cases `Test1` to `Test6`, which no prompt reads.
- A workbook keeps no order of a line's keys: its columns give one fixed order. In the source files of `Test1` to `Test6` in `case_studies`, some lines hold their keys in another order than the converter writes. The two files are equal by value. So `source-compare` of these six source workbooks ends with exit 6 and says so in its lines (`key_order`, and a closing line `counts`); its lines also name the places of the whole numbers of the item above (`number_type`). `cs4` ends with exit 0, with `number_type` lines alone. Neither changes a value, and the run does not read the order of keys: no prompt reads `source.json`, only the chain's own checks read it, a line by its keys, and the pin of a converted case is the SHA-256 of the converted source file.
- `cs4`: the cell `image_file` of its source workbook holds `downloads/cs4.png`, the image's place in the case folder, and so does its converted `drawing.json`; cs4's `drawing.json` in `case_studies` names `images/cs4.png`, the original place. No check reads the name: the run checks the image by its SHA-256 alone.
- The script runs only with a clean git status. After you save a workbook or add a case folder, commit the files, added by name, before the script starts. Opening a workbook without saving changes nothing.
