# Answer sheets and source sheets: the format

Repository path: `docs/optimization/sprint/ANSWERS_FORMAT.md`. Owner: the advising session. Written 1 December 2026.

This page defines two JSON files that every new case uses, development case or test:

- `source.json`: the machine-readable copy of a source sheet. It lists every value that the source prints, with its place and its class. It is written before any answer sheet exists.
- `answers.json`: the user's answer sheet. It holds only lines of the source sheet that are classed specification, plus DEFAULT rows and the literal "not given".

The page names no case. It is frozen with the tag `test-freeze`: every attempt after the tag uses the format as it stands at the tag. A change after the tag is a dated amendment and is listed with the next attempt.

Who reads the files: the chain command `tools\sprint\run_case.py` (it writes `answer_check.txt` and `prompt_audit.txt`), stream B-S1's `d0_driver` and value agent, and the class filter of `RULES.md`, section 3, rule 16, which uses the same quantity classes.

## Common parts

### Place (in `source.json`) and location (in `answers.json`)

Both have the same shape:

| Field | Values | Required |
|---|---|---|
| `kind` | `"stream"`, `"unit"`, `"column"` or `"case"` | yes |
| `label` | the label as the drawing prints it, or a name the source sheet gives where the drawing prints none | yes |
| `role` | streams only: `"feed"`, `"product"` or `"internal"` | for streams |
| `port` | units only: `"inlet"` or `"outlet"` | no |
| `part` | columns only: `"top"`, `"bottom"`, `"condenser"` or `"reboiler"` | no |

### Quantity classes (a closed list)

| Quantity | May be a specification (FREEZE.md rule 5) | Note |
|---|---|---|
| `temperature` | yes | |
| `pressure` | yes | carries `pressure_basis` |
| `pressure_drop` | yes | |
| `flow` | only at a stream with role `feed` | a flow at any other stream is comparison only, except the target product's flow, classed production target |
| `composition` | only at a stream with role `feed` | carries `basis` |
| `purity` | yes | carries `basis`; the workbook holds a mole fraction |
| `stage_count` | yes, when the source prints or states it | |
| `feed_stage` | yes, when the source prints or states it | |
| `condenser_type` | yes, when the source prints or states it | `"total"` or `"partial"` |
| `property_package` | yes, when the source prints or states it | |
| `component_name` | yes, when the source prints or states it | |
| `duty` | no | comparison only |
| `power` | no | comparison only |
| `reflux` | no | a reflux flow or a reflux ratio; comparison only |
| `boil_up` | no | comparison only |
| `other` | no | any printed value not named above; comparison only |

### Units

In `answers.json` a number carries one of these units:

| Quantity | Units |
|---|---|
| `flow` | `kmol/h`, `kg/h`, `t/h` |
| `temperature` | `C` |
| `pressure`, `pressure_drop` | `kPa`, `bar`, `MPa` |
| `composition`, `purity` | `fraction` |
| `stage_count`, `feed_stage` | `""` (a count) |

Two more fields go with some units:

- `basis`: `"mole"` or `"mass"`, for a composition or a purity.
- `pressure_basis`: `"absolute"` or `"gauge"`, for a pressure.

In `source.json` a value keeps the unit the source prints, whatever it is. A line classed specification whose printed unit is not in the list above gets a second line, converted once in the source sheet, with `converted_from` (the id of the printed line) and `arithmetic` (the conversion written out). A purity printed on a mass basis is converted to a mole fraction the same way.

## `source.json`

| Field | Meaning |
|---|---|
| `format` | `"s2s-source-1"` |
| `case` | the case's label |
| `citation` | the source, as text |
| `values` | a list, one entry per printed value (below) |
| `not_given` | a list of the values a run needs and the source does not give, each with its place, quantity and answer: a DEFAULT rule that exists before the tag, or `"not given"` |

Each entry of `values`:

| Field | Meaning |
|---|---|
| `id` | unique in the file, for example `"p01"` |
| `quantity` | one of the quantity classes |
| `place` | as above |
| `class` | `"specification"` or `"comparison only"`; one more value, `"production target"`, for the one line that holds the printed flow of the target product (FREEZE.md rules 5 and 6a) |
| `value` | a number, a text, or for a composition an object of component to fraction |
| `unit` | as printed (see Units) |
| `basis`, `pressure_basis` | where the quantity needs them |
| `converted_from`, `arithmetic` | only on a converted line |
| `reading` | optional: `"user"` when the line is the user's own reading of the source, not a printed value. A basis (`basis`, `pressure_basis`) that the source does not print, but the writer reads from the book's conventions, does not make the line a reading: the value is printed. The reading of the basis is recorded with its reason in the case's `SOURCES.md`. |
| `value_added_in_copy` | optional: `true` when the source sheet names the line without its value and this copy adds the value from the cited source (FREEZE.md rule 17) |

A line classed `"production target"` has one use: the production target of the settings workbook, which only scales results. It never enters `answers.json`, and the class filter of `RULES.md` rule 16 drops it from the drawing reading like a comparison-only value.

Example (made-up names and numbers that belong to no case; `Comp-A` to `Comp-C` stand where HYSYS library names would go):

```json
{
  "format": "s2s-source-1",
  "case": "example",
  "citation": "an invented drawing for this page",
  "values": [
    {"id": "p01", "quantity": "flow", "place": {"kind": "stream", "label": "F-1", "role": "feed"},
     "class": "specification", "value": 1000, "unit": "kg/h"},
    {"id": "p02", "quantity": "composition", "place": {"kind": "stream", "label": "F-1", "role": "feed"},
     "class": "specification", "value": {"Comp-A": 0.5, "Comp-B": 0.3, "Comp-C": 0.2},
     "unit": "fraction", "basis": "mass"},
    {"id": "p03", "quantity": "temperature", "place": {"kind": "stream", "label": "F-1", "role": "feed"},
     "class": "specification", "value": 40, "unit": "C"},
    {"id": "p04", "quantity": "pressure", "place": {"kind": "stream", "label": "F-1", "role": "feed"},
     "class": "specification", "value": 5, "unit": "bar", "pressure_basis": "gauge"},
    {"id": "p05", "quantity": "purity", "place": {"kind": "stream", "label": "P-1", "role": "product"},
     "class": "specification", "value": 0.95, "unit": "fraction", "basis": "mole"},
    {"id": "p06", "quantity": "condenser_type", "place": {"kind": "column", "label": "COL-1", "part": "condenser"},
     "class": "specification", "value": "total", "unit": ""},
    {"id": "p07", "quantity": "duty", "place": {"kind": "column", "label": "COL-1", "part": "condenser"},
     "class": "comparison only", "value": 500, "unit": "kW"},
    {"id": "p08", "quantity": "reflux", "place": {"kind": "column", "label": "COL-1", "part": "top"},
     "class": "comparison only", "value": 2000, "unit": "kg/h"},
    {"id": "p09", "quantity": "flow", "place": {"kind": "stream", "label": "P-1", "role": "product"},
     "class": "production target", "value": 400, "unit": "kg/h"},
    {"id": "p10", "quantity": "property_package", "place": {"kind": "case", "label": "example"},
     "class": "specification", "value": "Package-X", "unit": "", "reading": "user"},
    {"id": "p11", "quantity": "component_name", "place": {"kind": "case", "label": "example"},
     "class": "specification", "value": "Comp-A", "unit": "", "reading": "user"},
    {"id": "p12", "quantity": "component_name", "place": {"kind": "case", "label": "example"},
     "class": "specification", "value": "Comp-B", "unit": "", "reading": "user"},
    {"id": "p13", "quantity": "component_name", "place": {"kind": "case", "label": "example"},
     "class": "specification", "value": "Comp-C", "unit": "", "reading": "user"}
  ],
  "not_given": [
    {"quantity": "stage_count", "place": {"kind": "column", "label": "COL-1"}, "answer": "not given"},
    {"quantity": "feed_stage", "place": {"kind": "column", "label": "COL-1"}, "answer": "not given"}
  ]
}
```

## `answers.json`

| Field | Meaning |
|---|---|
| `format` | `"s2s-answers-1"` |
| `case` | the case's label, the same as in `source.json` |
| `version` | 1, then 2, 3 ... (each version is hashed before it is used) |
| `status` | `"draft"` or `"confirmed"` (confirmed by the user, value by value) |
| `source_sheet_sha256` | the SHA-256 of the `source.json` it answers from |
| `property_package` | an answer entry whose value is the package's name as HYSYS lists it |
| `components` | a list of answer entries, each value a HYSYS library name, checked by hand in the HYSYS component list before the sheet is hashed |
| `product` | `stream` (its label), `component` (a HYSYS library name) and `purity` (an answer entry with `basis` `"mole"`) |
| `values` | a list of answer entries, one per value slot (below) |
| `columns` | per column: `label`, `stages`, `feed_stage` and `condenser_type`, each an answer entry or the literal `"not given"` |
| `answers_to_questions` | optional, from version 2 on: a list with one object per answered question, `{"id": <id>, "answer": <an answer entry, or "not given">}`. `id` is the question's id in the failed run's `questions.json`, or `failure:<run folder name>` where that run wrote none (`USER_SHEET.md`, section 6, point 4). An entry whose answer is `"not given"` fills nothing. |

An answer entry:

| Field | Meaning |
|---|---|
| `id` | unique in the file, for example `"a01"` |
| `quantity` | one of the quantity classes; never a class that is comparison only |
| `location` | the same shape as `place` |
| `value` | a number, a text, or for a composition an object of component to fraction; `null` on a DEFAULT row |
| `unit` | one of the units of this page |
| `basis`, `pressure_basis` | where the quantity needs them |
| `stage_basis` | optional, on an entry of quantity `stage_count` or `feed_stage`: `"trays"` or `"theoretical"`, the basis on which the sheet gives the count; an entry without the key is read as trays, as before; any other value fails check 6 (Haochen's word of 3 December, about 00:01, point 10; amendment 23); the key on an entry of another quantity fails check 6 too (amendment 24, 24.4) |
| `source` | `"drawing"` (printed on the drawing), `"answer"` (given by the user from the source, or the user's own reading recorded in the source sheet) or `"DEFAULT"` |
| `source_ref` | for `"drawing"` and `"answer"`: the id of the `source.json` line it comes from |
| `rule` | for `"DEFAULT"`: the name of a DEFAULT rule that exists in the code before the tag |

A DEFAULT row carries no value: the run computes it and logs it (`RULES.md`, section 3, rule 18). (amendment 28) A column's `stages` or `feed_stage` given as `"not given"` is chosen at stage `basis` by the basis agent, inside the rows `COLUMN-STAGES-MIN` and `COLUMN-STAGES-MAX` of `defaults.csv`, with its basis and a reason; the basis block logs it with source `llm` and the call id (`STRUCTURE.md` 4.3). From the ruled commit `9a0297f` on, a `stages` that the sheet gives in the column's entry, or in an entry under `answers_to_questions` with the question id `basis.column.ID.stages` (ID is the column's id), is taken as given, inside that range or outside it (amendment 199, 199.1, item 2; amendment 204, 204.1, item 1). Such a count has no upper bound: only the stage deadlines stop a column that HYSYS cannot solve in time (204.4, item 1). It is refused only when its tray section holds fewer than 2 trays: below 2 on the trays basis, below 3 theoretical stages with a total condenser, or below 4 with a partial condenser. Then stage `basis` ends at the named stop `stage_range`, with that question. Where the column's entry gives a count of at least 2 trays, the stage keeps it and does not read an answer to that question (204.4, item 5). A feed stage above the count stays a refused input (199.1, item 2). At the tag, a given count outside the range ends at that stop (amendment 27, 27.3, items 1 and 2). The rule `case_basis.default_stages` would only be a hint in the agent's prompt when its inputs are known before a solve; a sheet of this format does not give them, so the hint is not offered and the rule fills nothing. (The earlier sentence, that the general stage rule of `case_basis` fills such a count and logs it as DEFAULT, described the design before B-S1's 24f939a of 2 December.) A stage count that a sheet gives in an entry without the key `stage_basis`, or with `stage_basis` `"trays"`, is the number of trays of the column's tray section: neither a condenser nor a reboiler is counted (amendment 23). (amendment 27) Each tray of such a count is simulated as one equilibrium stage, because no tray efficiency enters the simulation; the workbook's tray efficiency only sizes and costs the column. So a count of actual trays is not an entry of this quantity. A feed stage that a sheet gives in such an entry is the feed tray, counted from the top tray of that section (amendment 23). Both are used as given, with no conversion (decided by Haochen on 2 December, about 14:25; `briefs/AMENDMENTS.md`, amendment 13). An entry with `stage_basis` `"theoretical"` gives its count, or its feed stage, on the basis of theoretical stages (Haochen's word of 3 December, about 00:01, point 10; amendment 23). The owners of the code that reads the key: B-S1 (`check_answers` in `sketch2sim/optim/spec_loop/answers.py`), C-R (`answer_problems` in `tools/sprint/run_case.py`) and B-S2 (the basis stage in `sketch2sim/optim/agents/basis_agent.py`, which takes the basis from the entry into its message and its answer schema); each pushes its change by Fri 4 Dec, 10:00, with tests first (amendment 23). The sheets of cs4 and of its separation section do not change for this (amendment 23).

Example (it answers the example above):

```json
{
  "format": "s2s-answers-1",
  "case": "example",
  "version": 1,
  "status": "confirmed",
  "source_sheet_sha256": "<SHA-256 of the source.json above>",
  "property_package": {"id": "a01", "quantity": "property_package", "location": {"kind": "case", "label": "example"},
                       "value": "Package-X", "unit": "", "source": "answer", "source_ref": "p10"},
  "components": [
    {"id": "a02", "quantity": "component_name", "location": {"kind": "case", "label": "example"},
     "value": "Comp-A", "unit": "", "source": "answer", "source_ref": "p11"},
    {"id": "a03", "quantity": "component_name", "location": {"kind": "case", "label": "example"},
     "value": "Comp-B", "unit": "", "source": "answer", "source_ref": "p12"},
    {"id": "a04", "quantity": "component_name", "location": {"kind": "case", "label": "example"},
     "value": "Comp-C", "unit": "", "source": "answer", "source_ref": "p13"}
  ],
  "product": {"stream": "P-1", "component": "Comp-A",
              "purity": {"id": "a05", "quantity": "purity", "location": {"kind": "stream", "label": "P-1", "role": "product"},
                         "value": 0.95, "unit": "fraction", "basis": "mole", "source": "drawing", "source_ref": "p05"}},
  "values": [
    {"id": "a06", "quantity": "flow", "location": {"kind": "stream", "label": "F-1", "role": "feed"},
     "value": 1000, "unit": "kg/h", "source": "drawing", "source_ref": "p01"},
    {"id": "a07", "quantity": "composition", "location": {"kind": "stream", "label": "F-1", "role": "feed"},
     "value": {"Comp-A": 0.5, "Comp-B": 0.3, "Comp-C": 0.2}, "unit": "fraction", "basis": "mass",
     "source": "drawing", "source_ref": "p02"},
    {"id": "a08", "quantity": "temperature", "location": {"kind": "stream", "label": "F-1", "role": "feed"},
     "value": 40, "unit": "C", "source": "drawing", "source_ref": "p03"},
    {"id": "a09", "quantity": "pressure", "location": {"kind": "stream", "label": "F-1", "role": "feed"},
     "value": 5, "unit": "bar", "pressure_basis": "gauge", "source": "drawing", "source_ref": "p04"},
    {"id": "a10", "quantity": "pressure_drop", "location": {"kind": "unit", "label": "H-1"},
     "value": null, "unit": "kPa", "source": "DEFAULT", "rule": "defaults.csv row <row_id>"}
  ],
  "columns": [
    {"label": "COL-1", "stages": "not given", "feed_stage": "not given",
     "condenser_type": {"id": "a11", "quantity": "condenser_type", "location": {"kind": "column", "label": "COL-1", "part": "condenser"},
                        "value": "total", "unit": "", "source": "drawing", "source_ref": "p06"}}
  ]
}
```

In the example the package and the component names are the user's own reading: the drawing prints none of them, so each answer points to a line of `source.json` marked `"reading": "user"`. The duty and the reflux flow of `source.json` do not appear: they are comparison only. The product flow does not appear either: it is the workbook's production target and nothing else.

## Checks (`answer_check.txt`)

Before the first stage of a run, the chain command checks the answer sheet against the source sheet and writes the result to `answer_check.txt`. A run with a failed check does not start. (amendment 26, 26.8) From C-R's and B-S1's changes of that amendment on, the chain command also loads the answer sheet with the builder's own loader (`spec_loop/answers.py`) and lists what the loader refuses, by code and place and without a value of the sheet. Until then the loader refuses such a sheet only at the start of the builder's first stage, which in a run with `--fork-from` comes after stage `basis`.

1. `source_sheet_sha256` equals the SHA-256 of the `source.json` given to the command.
2. Every entry with source `"drawing"` names, in `source_ref`, a line of `source.json` classed specification, with the same quantity, place, value, unit and bases (or the converted line of that value).
3. No entry carries a quantity class that is comparison only, and no entry repeats a line of `source.json` classed comparison only or production target.
4. Every entry with source `"answer"` names, in `source_ref`, a line of `source.json` classed specification (a printed line, or a line marked `"reading": "user"`) and matches it as in check 2. A package name and a component name are no exception (FREEZE.md rule 4).
5. Every DEFAULT row has `value` null and names a rule that exists in the code at the tag.
6. Every unit and basis is one of this page's, and every `stage_basis` is `"trays"` or `"theoretical"` (amendment 23) and stands on an entry of quantity `stage_count` or `feed_stage` (amendment 24, 24.4).
7. The settings workbook loads.
8. Checks 2 to 6 apply to every entry under `answers_to_questions`.

The component names are also compared with what D0 reads back from HYSYS (level L1 of `RULES.md`, section 2.1).
