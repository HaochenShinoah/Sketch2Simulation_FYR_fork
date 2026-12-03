# Prompt reading

This page holds the result of the prompt reading that `KNOWLEDGE_FLOW.md`, section 2, row 7 (b), asks for: a fresh session, which had read no bench file, no progress note and no memory, read the texts that the agents of the chain and of the search get as prompts, and listed every hint in them that fits cs4 better than a general case. The prompt reader on machine C wrote both readings on its own branch, `sprint/c-prompt-reading`, in `docs/optimization/sprint/progress/PROMPT_READING_C.md`, at commit ade88f0. The advising session copied the result here with `git show` (amendment 21A, 21A.9, point 2). The reader judged against cs4's published design as it recalled it, not from any file; the values it recalled stand in its note and are not copied to this page. The owners' answers are added to the table below later, each when it is pushed (amendment 22, 22.9; `KNOWLEDGE_FLOW.md`, section 5, item 16). The owner of this page is the advising session (`RULES.md`, section 4). Its commit is evidence of P2, P5, P10, P13, P14, P15 and P16 in `PARTS.md`.

Written with amendment 23 (3 December 2026), from a read-only reading of 2 December, 23:40 to 23:50 UTC, and checked against the reader's note at ade88f0 with `git show`. Under the table, each hint has the advising session's ruling (amendment 22, 22.9) and what amendment 23 adds to it.

## Reading 1

- Build read: c75d50c on `sprint/int-gen-1` (the reader's brief gave the paths at 5da8789; every item exists at c75d50c at the same path).
- Time: 2 December 2026, 20:26 to 20:44 UTC (commits 5c35ae8 to 82275c9 on `sprint/c-prompt-reading`).
- How: the Markdown and CSV files whole; in the Python files only the text that reaches the model and the lines that assemble it, found with a stand-alone outline script that imports nothing from the project.
- Files read (14 items):
  1. `sketch2sim/optim/agents/instructions/basis.md`
  2. `sketch2sim/optim/spec_loop/instructions/builder.md`
  3. `sketch2sim/optim/agents/instructions/reviewer.md`
  4. `SYSTEM_PROMPT` in `sketch2sim/optim/agents/a1_variables.py`
  5. `SYSTEM_PROMPT` in `sketch2sim/optim/agents/a2_strategy.py`
  6. `SYSTEM_PROMPT` in `sketch2sim/optim/agents/a3_tradeoff.py`
  7. `SYSTEM_PROMPT` in `sketch2sim/optim/agents/a4_correction.py`
  8. `sketch2sim/optim/spec_loop/defaults.csv`
  9. `sketch2sim/optim/step_defaults.csv`
  10. `sketch2sim/optim/agents/handbook_heuristics.csv`
  11. `sketch2sim/optim/spec_loop/instructions/web_search.md`
  12. `READER_SYSTEM` and `FILLER_SYSTEM` in `sketch2sim/optim/spec_loop/values_agent.py`
  13. `VALUES_SYSTEM` in `sketch2sim/optim/spec_loop/web_values.py`
  14. The user-message templates and answer-schema descriptions in `a1_variables.py`, `a2_strategy.py`, `a3_tradeoff.py`, `a4_correction.py`, `values_agent.py`, `web_values.py`, `basis_agent.py`, `reviewer.py`, `a1_slots.py` and `free_rounds.py`
- Files and names not read (a prompt refers to them or puts them in):
  - `sketch2sim/optim/engine/config.py`: `KEEP_DEFAULT`, `E4_OFFER`, `LOG_RATIO`, `default_e4`.
  - `case_basis`: `STAGE_RANGE_MIN`, `STAGE_RANGE_MAX`, `default_stages`.
  - The HYSYS registry entries named in `defaults.csv` and in `step_defaults.csv`, and the code names `recycle_step.cold_seed` and `reaction_step` named in `step_defaults.csv`.
  - `sketch2sim/optim/completion.py`: `CLOSED_LIST` (it holds the two-bed cold-shot member of hints 1.2 and 14.7.1).
  - The basis stage's seam: the package list and the stage range put into the basis message.
  - The case's sheet files `answers.json` and `reactions.json`, and the drawing reader's record.
  - `sketch2sim/optim/spec_loop/templates.py`: `TEMPLATES`, `Slot`, `DefaultRow` (the slots' ranges reach the model).
  - `sketch2sim/optim/spec_loop/proposals.py`: `SOURCES`; `sketch2sim/optim/spec_loop/answers.py`: `AnswerSheet`.
  - The callers of `web_values.py` (the `context` and any `instructions` given to it).
  - The checker's `acceptance.json`, put into the reviewer's message.
  - The caller of `free_rounds.py`: `step_help` (the step ranges reach the model), the status report's `record()`, and any `instructions` given in place of `builder.md`.
  - A1's case files: the skeleton's objectives and constraints, `physical.json`, `base_reads.json`, `handover.json`, `d0_record.json`.
- Result: 9 hints in 14 items: item 1 (3 hints), item 3 (1), item 8 (1), item 10 (1), item 14 (3, all in `basis_agent.py`); the other items have none.

## Reading 2

- Build read: 02ebc53 on `sprint/int-gen-1`, asked for by the advising session through Haochen; every item exists there at the same path.
- Time: 2 December 2026, 21:35 to 21:50 UTC (commits 61dce61 to ade88f0 on `sprint/c-prompt-reading`; the note's state line says 21:49:50 UTC).
- Files read: the same 14 items, read again. By the last commit of each path, only `sketch2sim/optim/agents/basis_agent.py` changed after Reading 1 (b2e48e4 then, 64870f1 now). Read there for the first time: `Asks` with `column_asked` and `bases`, `asks_for`, the fields of the `Seam`, `STAGE_ROWS` and `load_seam`.
- Files and names not read: those of Reading 1, with the seam's entry rewritten from `load_seam`: the package list is the values of `PACKAGE_ALIASES` in `sketch2sim/optim/spec_loop/d0_driver.py` (not read); the stage range comes from the rows `COLUMN-STAGES-MIN` and `COLUMN-STAGES-MAX` of `defaults.csv` (read, item 8) through `load_defaults` in `templates.py` (not read); `default_stages` is `case_basis.default_stages`; the fold of a drawn reflux return (`fold_from_spec_loop`) was not checked. The reviewer's message also takes the basis block and the build stage's last status report, written by other modules (not read).
- Result: the same 9 hints, every one still there with the same words; no new hint. The answer schema also holds the rule of hint 14.7.2 (`Asks.bases`).

## The sentences

A sentence that holds no digit is quoted here; for the others the reader's note is named (branch `sprint/c-prompt-reading`, commit ade88f0, file `docs/optimization/sprint/progress/PROMPT_READING_C.md`).

- 1.1: "A conversion reactor becomes adiabatic plug-flow reactor beds that the user's kinetics drive."
- 1.2: "Choose two beds with a cold-shot mixer between them only when the reactor has exactly two inlets, one of which is a cold shot (a cooler stream fed between the beds to limit the temperature), and one product."
- 1.3: see the note, heading "Reading 1", "Item 1", "Hint 1.3" (the column item of the basis stage's list).
- 3.1: "- the choices that the basis stage made: the property package, the substitutions, the number of reactor beds, the tears, the column's stages and feed stage, with their reasons and origins;"
- 8.1: see the note, heading "Reading 1", "Item 8", "Hint 8.1" (row `HX-DP`).
- 10.1: see the note, heading "Reading 1", "Item 10", "Hint 10.1" (row `TW-05`).
- 14.7.1: "'streams' names the feed, cold shot and product stream ids for a member of several objects, and is null for any other member." With `STREAM_ROLES = ("feed", "cold_shot", "product")`.
- 14.7.2: "The sheet gives {name} = {value} (the tray section's count); your stages_basis is then 'trays'." (as assembled, with `SHEET_BASIS = "trays"`)
- 14.7.3: "- column {column} ({type}): stages, feed_stage, stages_basis, with a reason." and "- column {column}: not asked; the sheet gives its stages and feed stage."

## The hints

| Hint | File | Owner | The reader's reason | The general wording the reader proposes | State at build 458b060 | The owner's answer |
|---|---|---|---|---|---|---|
| 1.1 | `sketch2sim/optim/agents/instructions/basis.md` | B-S2 | Every conversion reactor is made adiabatic, as cs4's packed bed is; a reactor with a heating or cooling medium needs another thermal model. | "A conversion reactor becomes plug-flow reactor beds that the user's kinetics drive. Make them adiabatic only when the drawing shows no heating or cooling medium on the reactor; otherwise give the medium or duty that the drawing shows." | Still there (line 26; file last changed at 20ad3a6); not changed on the owner's head 17c6724 | owed |
| 1.2 | `sketch2sim/optim/agents/instructions/basis.md` | B-S2 | The only multi-bed form is cs4's reactor shape as recalled: one feed, one cold shot, one product; several cold shots or interstage coolers have no form. | "When a reactor has cold-shot inlets, use one bed more than the number of cold shots, with a mixer ahead of each bed after the first; name the feed to the first bed, each cold shot in order, and the product." | Still there (line 26; 20ad3a6); not changed on the owner's head 17c6724 | owed, Fri 4 Dec 10:00. Part 1 of the cold-shot stop, the named stop `reactor_form`, is e27086b, in the night build 0f76395; part 2, 903f59d, changes this sentence of `basis.md` on `sprint/b-s2-agents` and is in no build yet (git, at the owner's head 18071b5) |
| 1.3 (layout, weak) | `sketch2sim/optim/agents/instructions/basis.md` | B-S2 | Written for a flowsheet with one column, as cs4 has; a drawing with a second column is not covered. | The column item reads "**Each column**: for every column whose stages the sheet does not give, its number of stages, the basis of that number, and its feed stage." | Still there (line 16; 20ad3a6); not changed on the owner's head 17c6724 | owed |
| 3.1 (layout, weak) | `sketch2sim/optim/agents/instructions/reviewer.md` | B-S2 | Names one column's stages and feed stage, as cs4 has one column; the same layout assumption as hint 1.3. | "... the tears, the stages and feed stage of each column, with their reasons and origins;" | Still there (line 9; file last changed at 7898bd9); the owner's head changes the file at f420529 (2 Dec 23:38 UTC, another rule) and keeps the sentence at line 9 | owed; f420529 is in the night build 0f76395 (git) |
| 8.1 | `sketch2sim/optim/spec_loop/defaults.csv`, row `HX-DP` | B-S1 | One fixed exchanger drop for every exchanger, at the end of the handbook range where cs4's own exchanger drops sit; the row's boiling value is not applied. | A value by service from the same handbook rule (the boiling value where a side boils or condenses, otherwise the middle of the range), or a slot range spanning the handbook range, marked a heuristic estimate; the reader's numbers are in its note | Still there (line 2; file last changed at 792ea9a); not changed on the owner's head 5ad30a2 | owed, Fri 4 Dec 10:00 for the build of Fri 12:00 if a helper takes R35 and R39, else in the build of Fri 4 Dec 18:00 at the latest |
| 10.1 (low weight) | `sketch2sim/optim/agents/handbook_heuristics.csv`, row `TW-05` | B-S2 | The handbook's single typical drop per tray equals cs4's column; it fits a moderate-pressure tray column better than a vacuum or packed column. | The drop per tray as a range by service (lower under vacuum or with packing), with the handbook's typical value inside it, as the row's low and high; the reader's numbers are in its note | Still there (line 17; file last changed at fd2a1dd); not changed on the owner's head 17c6724 | owed (the range is optional, before Fri 4 Dec 12:00) |
| 14.7.1 | `sketch2sim/optim/agents/basis_agent.py` (user message; `STREAM_ROLES`) | B-S2 | The stream roles of the only multi-object member are those of cs4's reactor as recalled; a reactor with several cold shots or interstage coolers has no roles to name. | "'streams' names the streams of a member of several objects by the roles that member lists (for a cold-shot reactor: its feed, each cold shot in order, and its product)", with the schema's roles taken from the member | Still there (message lines 904 to 905, `STREAM_ROLES` line 125; file last changed at 64870f1); not changed on the owner's head 17c6724 | owed, Fri 4 Dec 10:00. The cold-shot stop as for hint 1.2: part 1 e27086b, in the night build 0f76395; part 2 903f59d, in no build yet; at the owner's head 18071b5 the sentence and `STREAM_ROLES` still stand (git) |
| 14.7.2 | `sketch2sim/optim/agents/basis_agent.py` (user message; `SHEET_BASIS`; `Asks.bases`) | B-S2 | A stage count the sheet gives is always declared trays, as cs4's published column is; a sheet giving theoretical stages is told the wrong basis. | "The sheet gives {name} = {value} on the basis the sheet states ({basis}); give your counts on that basis." The sheet carries its own basis, and the schema's enum follows it | Still there (lines 917 and 926, `SHEET_BASIS` line 116; 64870f1); not changed on the owner's head 17c6724 | owed, Fri 4 Dec 10:00 (Haochen's word of 3 December, about 00:01, point 10). B-S2 pushed a change for it at 7e17d32 on `sprint/b-s2-agents`, in no build yet (git, at the owner's head 18071b5) |
| 14.7.3 (layout, weak) | `sketch2sim/optim/agents/basis_agent.py` (user message; schema) | B-S2 | The message and the schema ask for one column, as cs4 has; the same layout assumption as hints 1.3 and 3.1. | "- columns: for each column whose stages the sheet does not give, its stages, feed_stage and stages_basis, with a reason." | Still there (assembled at lines 921 to 924, and line 929; 64870f1); not changed on the owner's head 17c6724 | owed |

Owners by `RULES.md`, section 4: B-S2 (branch `sprint/b-s2-agents`) owns `agents/instructions/basis.md`, `agents/instructions/reviewer.md`, `agents/handbook_heuristics.csv` and `agents/basis_agent.py`; B-S1 (branch `sprint/b-s1-spec-loop`) owns the package `spec_loop/` with `defaults.csv`. The owners' heads were read on 2 December 2026: `sprint/b-s2-agents` at 17c6724 (23:39 UTC), `sprint/b-s1-spec-loop` at 5ad30a2 (23:30 UTC). The later commits that the last column names were read with `git log` at the head 18071b5 of `sprint/b-s2-agents` (3 December, 00:08 UTC).

## Each hint and the advising session's ruling

From `briefs/AMENDMENTS.md`, amendment 22, 22.9, with what amendment 23 adds.

### Hint 1.1 (`basis.md`; B-S2)

- The advising session's ruling (amendment 22, 22.9, item 1; RULED): keep the sentence and state it as a limit: the chain can build only adiabatic beds (`STRUCTURE.md`, section 11, item 3, says "a cooled reactor is built adiabatic, with less conversion"). A prompt that let the agent choose a cooled reactor would promise what no step builds. No named stop is added.
- Amendment 23 (REVIEW_C R40): the reason given in amendment 20, 20.4, for no named stop is withdrawn; the reason is the one above. Every result names the removal: A-S1's export copies the D0 record's `removed.energy_streams` into `handover.json`, and F2's report prints one line per reactor (built adiabatic; its drawn energy stream removed by D0). Pushed by Fri 4 Dec, 10:00.

### Hint 1.2 (`basis.md`; B-S2)

- The advising session's ruling (amendment 22, 22.9, item 2; RULED): keep and state as a limit: the only multi-bed form is one feed, one cold shot, one product; the form is a member of the frozen closed list (`completion.CLOSED_LIST`), and `STRUCTURE.md`, section 11, item 3, states it. Request to B-S2: a stand-in test that a reactor with two or more cold-shot inlets, or with an interstage cooler, ends at a named stop with a question, not in a silent one-bed form; if no such stop exists, B-S2 adds it before the paid call. Date: Fri 4 Dec, 10:00.
- Amendment 23: part 2 of B-S2's cold-shot stop is accepted as B-S2 proposes: the answer names each reactor's cold shots; two or more, or one that does not fit the member's roles, is the named stop `reactor_form` with a question. Conditions: the schema's description names no case; tests first; the prompt reader reads the new text in reading 3. Pushed by Fri 4 Dec, 10:00. Part 1 is e27086b; part 2 is 903f59d.

### Hint 1.3 (`basis.md`; B-S2)

- The advising session's ruling (amendment 22, 22.9, item 3; RULED): keep and state as a limit: one column. `STRUCTURE.md`, section 11, item 2, says "Exactly one column per base case", and stage `basis` stops before any call on a drawing with no column or more than one (`column_count`).

### Hint 3.1 (`reviewer.md`; B-S2)

- The advising session's ruling (amendment 22, 22.9, item 3; RULED): keep and state as a limit: one column, as for hint 1.3.
- The changed `reviewer.md` of f420529 gets the prompt reading's next pass before the first run of record (amendment 22, 22.8, item 6, and 22.9, item 7).

### Hint 8.1 (`defaults.csv`, row `HX-DP`; B-S1)

- The advising session's ruling (amendment 22, 22.9, item 5; RULED): change in general words: the handbook rule by service (a lower value where a side boils or condenses; otherwise the middle of the handbook range), with its source, and a stand-in test that a boiling side takes the lower value; or the slot's range spans the handbook range and the row is marked a heuristic estimate. B-S1 chooses and names the source in the row. It changes cs4's base slightly; that is accepted. Date: Fri 4 Dec, 12:00 (code) if a helper takes R35 and R39 (by 22.7, item 9: pushed by Fri 4 Dec, 10:00, for the build of Fri 12:00); else in the build of Fri 4 Dec, 18:00, at the latest (22.8, item 4). No change of `defaults.csv` after the build of Fri 18:00.

### Hint 10.1 (`handbook_heuristics.csv`, row `TW-05`; B-S2; low weight)

- The advising session's ruling (amendment 22, 22.9, item 6; RULED): keep and state: the row is the handbook's own number; `KNOWLEDGE_FLOW.md`, section 5, lists that it matches cs4's column because cs4 was designed with the same handbook. Optional: the range by service, with the typical value, if B-S2 has time before Fri 4 Dec, 12:00.

### Hint 14.7.1 (`basis_agent.py`, `STREAM_ROLES`; B-S2)

- The advising session's ruling (amendment 22, 22.9, item 2; RULED): as for hint 1.2: keep and state as a limit, with the same cold-shot stop test, by Fri 4 Dec, 10:00.
- Amendment 23: as for hint 1.2.

### Hint 14.7.2 (`basis_agent.py`, `SHEET_BASIS`, `Asks.bases`; B-S2)

- The advising session's ruling: none; amendment 22, 22.9, item 4, put the hint to Haochen, and nothing changed before his word.
- Amendment 23: Haochen decided it on 3 December, about 00:01, point 10. A sheet's stage entry may state its basis, `trays` or `theoretical`; without one it is read as trays, as before, so the cs4 sheets stay valid (`ANSWERS_FORMAT.md`, the key `stage_basis`). Owners: B-S2 (`SHEET_BASIS` from the entry; the message text and `Asks.bases`), B-S1 (`check_answers` in `answers.py`), C-R (`answer_problems` in `run_case.py`); each with tests first, pushed by Fri 4 Dec, 10:00. The cs4 sheets do not change.

### Hint 14.7.3 (`basis_agent.py`; B-S2)

- The advising session's ruling (amendment 22, 22.9, item 3; RULED): keep and state as a limit: one column, as for hint 1.3.

## Still owed

- Reading 3, before the first run of record (`TIMELINE.md`: Sat 12:00; amendment 22, 22.9, item 7): `PACKAGE_ALIASES` in `sketch2sim/optim/spec_loop/d0_driver.py`, the slots' ranges in `sketch2sim/optim/spec_loop/templates.py`, the step ranges of `free_rounds`' `step_help`, and `reviewer.md` as changed at f420529 on `sprint/b-s2-agents`.
- Reading 3 also reads, as REVIEW_C R43 asks (amendment 23): the fork's two instruction files, `sketch2sim/instructions/configuration_instructions_simple_v5.txt` and `sketch2sim/instructions/instantiation_instructions_simple_v5.txt`, for verdicts only (they are frozen, `RULES.md` rule 10; nobody changes them). `startup/8_PROMPT_prompt_reading.md` lists the two files and the three texts of 22.9, item 7, as its items 15 to 19 since amendment 23. `KNOWLEDGE_FLOW.md`, section 2, row 7 (b), asks since amendment 23 for hints that fit any development case (cs4, cs4's separation section, Oracle 3); the text in the box of `startup/8_PROMPT_prompt_reading.md` still asks for hints that fit cs4, because amendment 23 changed only its list.
- Reading 3 also reads B-S2's new texts of the cold-shot stop (amendment 23; hints 1.2 and 14.7.1) when they are in a build.
- The owners' answers in the last column of the table above.
