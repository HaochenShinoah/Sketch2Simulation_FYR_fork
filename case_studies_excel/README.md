# Case studies in the workbook form

The seven case studies of `case_studies`, `cs4` and `Test1` to `Test6`, in the workbook form: each case gives its answers and its source as two workbooks in place of the JSON files. The JSON folders of `case_studies` stay the record ("Limits" below). Git keeps every file here byte for byte (`.gitattributes`, `case_studies_excel/** -text`).

Before the first run, set up the clone as the section "Before the first run" of `case_studies\README.md` says. That section stands in `case_studies\README.md` alone, and a refusal of the copied run script names it there.

## The files of one case

| File | What it is |
| --- | --- |
| `downloads/CASE.png`, the drawing | a byte copy of `case_studies\CASE\downloads\CASE.png` |
| `setting_CASE.xlsx`, the settings workbook | a byte copy of `case_studies\CASE\setting_CASE.xlsx`. Do not save it in Excel: each run records its SHA-256, line 2 refuses a workbook that differs from line 1's, and a test holds it equal to its original. |
| `case_CASE.xlsx`, the case workbook | the answer sheet (`answers.json`), and the reactions (`reactions.json`) where the case has them (`cs4` alone) |
| `source_CASE.xlsx`, the source workbook | the source sheet (`source.json`), with the case label, the image's file name and the image's SHA-256 of the drawing record (`drawing.json`) |

A case folder here holds no JSON file. The package's own commands wrote the two workbooks of each case from the JSON files of `case_studies` (`from-json --empty-pin` and `source-from-json`), never by hand. The cell `source_sheet_sha256` of each case workbook is empty: the conversion fills it with the SHA-256 of the source file that it writes. The cell `image_sha256` of each source workbook here is typed, and the conversion checks it against the image.

At the top of this folder stand `run_case_study.ps1` and `show_runs.ps1`, byte copies of the two scripts of `case_studies` (a test holds them equal).

## A new case

1. Make the case folder `case_studies_excel\CASE` beside the seven, where `CASE` is the case label.
2. Write the two empty workbooks, from the root of the clone, with the environment of "Before the first run":

   ```powershell
   .venv\Scripts\python.exe -m sketch2sim.optim.case_sheet new case_studies_excel\CASE\case_CASE.xlsx
   .venv\Scripts\python.exe -m sketch2sim.optim.case_sheet source-new case_studies_excel\CASE\source_CASE.xlsx
   ```

3. Put the drawing as `downloads\CASE.png` and the settings workbook as `setting_CASE.xlsx` into the case folder.
4. Fill the source workbook first. Each header cell has a note: point at the cell to read it. In sheet `source`, type the case label into the cell `case`, the source into `citation`, and `downloads/CASE.png` into `image_file`. Leave `image_sha256` empty: the conversion fills it with the image's SHA-256. In sheet `lines`, one line of the source per row, each with an id of its own: type `p01` in the first row and drag it down, and Excel counts on. A value made of parts (a composition or a list) goes into sheet `parts`, one row per part. Sheet `not_given` records what the source does not give.
5. Fill the case workbook. Its cell `case` holds the same case label: the conversion refuses two workbooks that name different cases. Leave its cell `source_sheet_sha256` empty. In an entry whose source is `drawing` or `answer`, the cell `source_ref` names the id of the source's line (for the package and the purity, the cells `package_source_ref` and `purity_source_ref`). Left empty, such a cell is filled by the conversion with the id of the one line that has the entry's quantity, value, unit, bases and place, and the conversion stops where no line or more than one line has them.
6. Check the case workbook alone, then both workbooks together by the conversion into a new folder of your own. The command makes the folder, and it refuses a file of its names that stands there already, so give each check a new folder, or delete the old one first:

   ```powershell
   .venv\Scripts\python.exe -m sketch2sim.optim.case_sheet check case_studies_excel\CASE\case_CASE.xlsx
   .venv\Scripts\python.exe -m sketch2sim.optim.case_sheet case-to-json --case-workbook case_studies_excel\CASE\case_CASE.xlsx --source-workbook case_studies_excel\CASE\source_CASE.xlsx --image case_studies_excel\CASE\downloads\CASE.png --out runs\CASE_check
   ```

   Exit 0 means that the two workbooks convert and that the loaders accept the JSON files written. The chain's own answer check comes later, at the first stage of a run (`checks`). At any other exit the command prints lines that name the place (the sheet and the cell where it has one), never a value.
7. Commit the files of the case folder, added by name, before the first run ("Limits" below).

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

## What the conversion writes, and where

At the real start, before line 1, the script converts the two workbooks with `case-to-json` into the folder `runs\RUNNAME.sheets`. Neither `-PrintOnly` nor `-SearchOnly` converts. The conversion writes, in this order:

- `source.json`;
- `answers.json`, its pin `source_sheet_sha256` filled with the SHA-256 of that `source.json`;
- `reactions.json`, where the case workbook holds a reaction;
- `drawing.json`, with the case, the source file and its SHA-256, and the image's file name and its SHA-256;
- the record `sheet_conversion.json`, with the SHA-256 of each workbook, of the image and of each file written.

The converter's output goes to `runs\RUNNAME.sheets.console.txt`. The two lines then take `--answers` and `--source-sheet` from that folder, and `--reactions` where the conversion wrote that file. `case_studies\README.md`, "The workbook form", says the rest: what the window shows, a failed conversion, and `-SearchOnly`.

## Limits

- A run from this folder is a development run under a name of its own: the default run name ends with `_xl`, as in `Test1_B1_xl`. It is not a run of record: the JSON folders of `case_studies` stay the record. The record check (`record_check`) reads each input of a run from git at the run's commit, and it is not changed for runs from workbooks, so such a run does not pass it.
- A converted file is equal by value to the JSON file of `case_studies`, not a byte copy. Every file that the converter writes has one layout (indent 2, ASCII, one line feed at the end, a fixed key order), and the same workbooks give the same bytes on every conversion.
- A whole number that a JSON file writes with a decimal point, as 2.0, comes back as a whole number, 2. This changes no value. Such numbers stand in cs4's answers (7) and reactions (1), whose text reaches a prompt, so a prompt of a run from this folder may differ from the JSON run's in these numbers and in its spacing. They also stand in the source files of cs4 and of five of the six sets, which no prompt reads.
- A workbook keeps no order of a line's keys: its columns give one fixed order. In the source files of `Test1` to `Test6` in `case_studies`, some lines hold their keys in another order than the converter writes. The two files are equal by value. So `source-compare` of these six source workbooks ends with exit 6 and says so in its lines (`key_order`, and a closing line `counts`); its lines also name the places of the whole numbers of the item above (`number_type`). `cs4` ends with exit 0, with `number_type` lines alone. Neither changes a value, and the run does not read the order of keys: no prompt reads `source.json`, only the chain's own checks read it, a line by its keys, and the pin of a converted case is the SHA-256 of the converted source file.
- `cs4`: the cell `image_file` of its source workbook holds `downloads/cs4.png`, the image's place in the case folder, and so does its converted `drawing.json`; cs4's `drawing.json` in `case_studies` names `images/cs4.png`, the original place. No check reads the name: the run checks the image by its SHA-256 alone.
- The script runs only with a clean git status. After you save a workbook or add a case folder, commit the files, added by name, before the script starts. Opening a workbook without saving changes nothing.
