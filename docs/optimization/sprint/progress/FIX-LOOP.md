# FIX-LOOP progress (machine A, branch `sprint/fix-loop`)

## RESUME HERE (Sun 6 Dec 2026, written 20:27 UTC): the successor has read in

**READ IN.** I am the successor of build session FIX-LOOP on machine A. The earlier session retired with its account (amendment 207, 207.4, item 2). The advising session of the new account started me at about 20:25 UTC.
- Checked with git before anything else: the folder `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\fix-loop-39c742` holds `sprint/fix-loop` at `9d4d49e5`, equal to `origin/sprint/fix-loop` after a fetch, with no uncommitted file.
- Read whole: `RULES.md` at the head of `sprint/dec7` (`61a7761f`); amendments 205, 206 and 207 at the same head; this note, the predecessor's RESUME block first.
- Read for requests (`RULES.md`, section 7): the notes of FIX-D0E, FIX-D0D and FIX-AGENTS on their branches, the notes of the build-ahead branches `sprint/ahead-cap` and `sprint/ahead-rule-again`, the notes and `REHEARSALS.md` on `sprint/dec7` and `sprint/c-r-rehearsal`, B-S1's note and the suite runner's note. No request to FIX-LOOP is open. The shared notes folder of this group of sessions holds no note.
- In the read-in I opened no set's folder and no quick test's run folder.

**WHAT HOLDS FOR ME.**
- 205.2 and 205.3 hold unchanged (207.4, item 2). My files: `sketch2sim/optim/spec_loop/case.py`, `answers.py`, `stage.py` and `sketch2sim/optim/gate.py`. My area, by the advising session's message: sheet rows without a value, the gate's inputs, the column fall-back.
- A change that Haochen has not approved is never pushed onto `sprint/fix-loop`; it goes on a branch of its own that the order names (207.4, item 2).
- No HYSYS and no live model call (205.3, item 5). Pytest only in this worktree, until Monday 7 December, 08:00 UTC (205.3, item 4), with the main checkout's `.venv` and `PYTHONPATH` set to this worktree in the same command line.
- Every mend is small and general, with a stand-in test first that fails for the fault alone: no new gate, no code for one set, no existing test turned red, no change for a development case (206.5, item 1). No value or word of a set goes into a commit message, a note or a test: labels and kinds only.

**WHERE THE BRANCH STANDS.**
- Tasks 1, 2 and 3 are done and pushed (the predecessor's block below). Integrations 2 and 3 (`sprint/fix-int`, at `1f0c3088` on origin) hold my code as at `a24125f8` (the code of `332e4b4e`); my head `9d4d49e5` adds a note only.
- In my four files integration 3 differs from this branch in `stage.py` alone: FIX-D0E's two places of the reflux raise (with their import) and FIX-D0D's one statement in `overhead_draw` (206.5, items 2 and 4).
- Not built, as ruled: the feed fall-back (206.5, item 3; 207.2, item 3) and the tee in `derive_drops` (206.5, item 6 (d)).
- Both build-ahead branches change other places of `run_loop_stage` in `stage.py` (FIX-AGENTS: `column_again` and its neighbours; FIX-D0E: the cap guard), on the advising session's leave; Haochen has not approved them (207.1, item 2 (c)). A change of mine at those places would meet them in a merge, so I keep clear of them unless an order names them.

**NEXT.** Nothing is ordered. I wait for the advising session's order and start nothing by myself.

## The predecessor's RESUME block (Sun 6 Dec 2026, written 19:06 UTC; kept as written)

**WHERE FIX-LOOP STANDS.** Build session FIX-LOOP of amendment 205 (205.3), started by the advising session at about 16:08 UTC. Worktree `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\fix-loop-39c742`, branch `sprint/fix-loop`, cut from the ruled commit `9a0297f` (head of `sprint/b-s2-limit23`). Read: `RULES.md` whole; amendments 199 to 205 at the tip of `sprint/dec7` (205 at c3189b9b; nothing newer at 19:06 UTC). My files: `sketch2sim/optim/spec_loop/case.py`, `answers.py`, `stage.py` and `sketch2sim/optim/gate.py` (gate.py unchanged). No HYSYS started, no model call made.

**THE ORDERS (the advising session's message of about 17:00 UTC, over 205.3).** Three tasks, in the order 1, 3, 2, each pushed and its turn ended with `PUSHED: <commit>`. A rule for every mend: it changes nothing for a case that runs today; it acts only where today's code raises, stops or drops an answer; cs4, Oracle 2 and Oracle 3 get the same slots, writes and results; the existing tests of my area stay green unchanged; a mend that would change a development case is reported, not built.

**ITS NEWEST MESSAGE (read at about 17:40 UTC).**
- Task 3 is urgent: the column fall-back first, pushed alone, then the feed fall-back.
- The review of task 1's first form is neutral.
- Task 2 goes into the next integration as it is, with no cure.
- `stage.overhead_draw` stays as it is on this branch: FIX-D0D changes one statement there.
- The loop's column step that comes after task 3 is not built here.

**ITS MESSAGE AFTER THE COLUMN'S PUSH (about 18:05 UTC).** Two builders now work beside FIX-LOOP, on Haochen's approval of 17:38 UTC. My tasks do not change.
- FIX-D0E builds a reflux raise in the rule's call of the column step (`column_step.py`, `templates.py`, `defaults.csv`). In `stage.py` it touches two places only: the read of the defaults rows before the session, and one keyword at the call of `column_step.run`. Both are left as they are here. My hunks in `stage.py` (the purity's read, and the claim's gate inputs before round 0) are about 130 lines after the first place and far before the second.
- FIX-AGENTS builds an end of its own for the builder's free rounds (`free_rounds.py` only).
- Task 3 stays the urgent one.

**ITS RULING (about 18:20 UTC, on my question of 18:08 UTC).**
- The feed fall-back stays out. No opened set needs it: my reader showed this for three sets, and the other sets pass the loop at the integrations with their own labels. It would also turn an existing test of my area red, which the rule for every mend does not allow.
- Task 3 is complete with `ead67df9` and `332e4b4e`.
- The tee in `derive_drops`: not built; the report below stands.
- The second integration (`a40b4645` on `sprint/fix-int`, local) holds my head `a24125f8`. The first integration's suite failure of `a89d3cc8` (my tests-first commit, merged one commit short of its change) needs nothing from me.
- Now: the whole of `tests/optim` at my last commit, its count in this note, a push, and the turn ended with `PUSHED: <commit>`. After that I am free. A further task (the time limits of a column run on a very tall column, in a design round now) may follow; nothing is started on it before an order.

**DONE (each pushed):**
1. Task 1, first form: `c51cae67` (tests), `2974dd2f` (change). Superseded by the sharpened form below.
2. Task 2, the gate's product check before the first round: `a89d3cc8` (the stand-in test, failing at 9a0297f for the fault alone), `8fb6c981` (the change). No cure (the order: the one set it stopped is mended in its own files).
3. Task 1, sharpened form: `293a659e` (the stand-in tests in the ordered form, failing at 9a0297f for the fault alone: 29 of 29), `fbcbfe95` (the change; the section "Task 1").
4. Task 3, complete with the column: `ead67df9` (the stand-in tests, failing at 9a0297f for the fault alone: 2 of 2), `332e4b4e` (the change; the section "Task 3"). The feed fall-back is not built (the ruling).
5. The whole of `tests/optim` once at `a24125f8` (the code as at `332e4b4e`): the count under TEST COUNTS.

**NEXT.** Nothing is ordered. A further task (the time limits of a column run on a very tall column) may follow on an order only. The tee in `derive_drops` is reported (it changes nothing for the development cases), not built.

**TEST COUNTS.** At task 1's change: `tests/optim/test_fix_loop_default_rows.py` 31 passed (29 fail at 9a0297f; the 2 guard cases pass there too); my area, one process (every `tests/optim/test_spec_loop_*.py`, `test_run_case`, `test_agents_basis`, `test_gate`, `test_acceptance` and my two files): 2268 passed, 1 skipped, none failed. At task 3's column change: `tests/optim/test_fix_loop_sheet_names.py` 10 passed (its 2 fault tests fail at 9a0297f; its 8 guard cases pass there too); my area, one process, as above plus `test_fix_loop_gate_early.py` and this file: 2278 passed, 1 skipped, none failed. The whole of `tests/optim` at `a24125f8` (the code as at `332e4b4e`), one process, no parallel workers, the worktree's code left alone: **24 failed, 12423 passed, 5 skipped** (56 minutes on a loaded machine). All 24 failures are in five `test_m2_*` files, outside my area (the section "The whole suite").

**EXISTING TESTS CHANGED:** none. The files `fake_hysys.py`, `conftest.py` and `fixtures/` are unchanged. My own file `test_fix_loop_default_rows.py` was rewritten to the sharpened order (its first form's tests of named rows dropped, as the order drops named rows).

## Task 1: a sheet row that carries no value (a DEFAULT row)

**The fault.** A DEFAULT row carries no `value` (null, or no key) but may carry a unit. Before the mend: a row at a column's part `condenser` ended the mapping with a TypeError (`float(None)`: the drop beside the top in `relate_condenser`, or added to the condenser's pressure where no top is answered); so did a row at a flash drum whose feed pressure is known (`derive_drops`); a row at a column's part `reboiler` stayed in `by_slot` without a value, so `values_agent.fallback_fill` asked a question about it in place of taking the slot's own row.

**The mend (the ordered form).**
- `answers.carries_value(entry)`: whether an entry carries a value.
- `case._kpa`: None for an entry without a value.
- `case.absolute_pressures`: a gauge row without a value is neither converted nor listed as an error.
- `case.answers_by_slot`, in the loop over the sheet's entries right after the gauge test: an entry without a value fills no slot, enters no derivation and counts as used. It is neither in `by_slot` nor in `unmapped`, and the slot it names takes its own row of `defaults.csv` in the fill, as a slot without an answer. The rule that the row names is not read (a test pins that the slot keeps its own row where the rule names another).
- The product's purity: a purity without a value fills no slot (`case`), and the stage asks for it by D0's existing named stop `stage_inputs_missing` (`stage.sheet_purity`; no new stop, 205.3, item 3).
- `answers.AnswerSheet.package` and `components`: a row without a value gives none.
- `values_agent.py` unchanged. The first form's `SlotAnswers.defaults`, `stage.named_defaults` and the key `defaults` of `slots.json` and of the event `slots` are gone: the records are as at 9a0297f.

**Tested.** The three places the order names, each a parametrized case of a stand-in of Oracle 3's train (a flash drum of the file's own between the bottoms pump and the bottoms cooler, so that the drum's feed pressure is known): the row is neither in `by_slot` nor in `unmapped`, and the fill gives the slot's own row. Also: every quantity class at once; a DEFAULT stream pressure in `derive_drops`; a feed's DEFAULT flow and composition; an answered mass flow with a DEFAULT composition (the existing named stop `feed_conversion`); the loop stage on the Oracle 2 crop (a DEFAULT condenser drop runs; a purity without a value is `stage_inputs_missing`).

**What changes for the development cases: nothing.** Every change is behind `carries_value`, which every row of their sheets passes: no sheet of cs4, its separation section, Oracle 2 or Oracle 3 holds a DEFAULT row (checked). The guard test pins Oracle 3's mapping on the stand-in (slots by id, derivations, conversions, no listed answer) and passes at 9a0297f and after the change.

**The eight sets (pure readers, in-process, no HYSYS, rerun at the change).** All eight load, pass checks 1 to 6 and every reader: no refusal and no error. T2's one DEFAULT row and ES22's three are each neither in a slot or a derivation nor listed. The label-only stand-in has no unit types, so it cannot tell whether each row's rule names its slot's own row; on the real build the slot takes its own row either way.

**Faults found in other sessions' files (read only, reported, not changed):**
- FIX-D0D, `spec_loop/d0_driver.py`, `condenser_type` (about line 1605 to 1616): where the sheet's column holds a `condenser_type` entry, it returns `str(answer["value"])`, so a DEFAULT row gives the text "None" (a KeyError where the key is absent). It feeds `case.partial` and the basis agent's seam (`agents/basis_agent.py`, about lines 382 to 384 and 2512). The mend there: read an entry without a value as not given (`answers.carries_value`). No opened set holds a DEFAULT condenser type.
- FIX-D0D's finding 1, `stage.overhead_draw` (`roles[draw]`, a KeyError for a draw that `column_products` lacks): in my file, but FIX-D0D changes that one statement (the advising session's word); left as it is on this branch.

**The review of the first form (neutral).** Its two accepted points (the key `defaults`; the named row at an exchanger's drop) and its optional reason line concern the first form. The sharpened form `fbcbfe95` replaced it: the key and the named rows are gone, and a row without a value is not listed, so the line has no place.
- `agents/basis_agent.py` (`copy_from_sheet.given`) and `spec_loop/values_agent.py`, `free_rounds.py`, `reflux_fold.py`, `writer.py`, `step_calls.py`, `web_values.py`: no reader that fails on a DEFAULT row.

## Task 2: the gate's product check before the first round

**Built.** `stage.gate_claim` builds the claim's gate inputs as `gate_inputs.json` gives them (through `_gate_inputs`: a validation error is the named stop `gate_inputs_invalid`). The stage calls it once right after the component reads (it needs the molecular weights read), before the door, the fill and round 0; `export_parts` calls the same function at release. The stand-in (the crop's chain, its sheet's product moved to the column's top product, which the crop's drawing sends on to its product cooler) stopped at 9a0297f with `gate_inputs_invalid` only after round 0 had written its values; it now stops before any write. No new gate, no new stop; gate.py unchanged.

**No cure (the order).** The one set this stopped is mended in its own files: its sheet will name the stream that leaves the drawing. The analysis of a cure in the stage, kept for the record: the acceptance checker holds the claim's product to the sheet's product stream (`acceptance.py`, about line 757) and the pin to it or to a column's purity draw (about line 769), so a claim product moved by a trace in the stage alone is refused there.

## Task 3: two fall-backs for names of the source sheet (the column built; the feed not built, by the ruling)

**The fault.** A label of the sheet is either the label the drawing prints or, where the drawing prints none, a name the source sheet gives. Where the drawing does not label the column, the fork names it with words of its own. The sheet's label then does not meet that name by `match_unit`, which tries the build's key, then the first word of a unit's name. Before the mend, every value at that column (its top and bottom pressures, the drops at its condenser and reboiler) was listed as unused, so the column's slots took their DEFAULT rows.

**The mend: the column (built).** In `answers_by_slot`, a value at a location of kind `column` whose label meets no unit is placed at the case's column when two things hold:
- the fork's build holds exactly one column: its units of a column type and its `column_products` together name only the case's column;
- the sheet holds exactly one `columns` entry, and it carries this label.

The mend acts only where today's code dropped the value (`match_unit` gave none). With two columns in the build, two column entries, or a column entry of another label, the value is listed as before. The rule is D0's own for the sheet's column entry (`d0_driver._column_answer`, amendment 70, 70.7, item 1 (d)). It conflicts with no test: D0's tests pin the same rule there.

**Readers of the `columns` entry by its label.** None in my files meets that label to the build. D0's `_column_answer` and the basis agent's `sheet_column` already fall back to the sheet's one column entry, and `AnswerSheet.column(label)` has no caller. Nothing more is built for them.

**Tested** (`tests/optim/test_fix_loop_sheet_names.py`). The stand-in is Oracle 3's sheet on the stand-in of its train, with the column's key and name of the file's own words, which no label of the sheet meets.

Two fault tests failed at 9a0297f for the fault alone (the values were listed) and pass after the change:
- the column's top and bottom pressures, and the condenser's drop beside the top;
- the drops at the column's condenser and reboiler parts.

The guards pass at 9a0297f and after:
- Oracle 3 with a label that meets the build;
- a build of two columns;
- a column entry of another label, and a sheet of two column entries;
- cs4 on both fork builds the repository keeps, and the sheets of Oracle 2 and of cs4's separation section on the crop. Each is pinned in full: the slots by id, the derivations, the conversions and the listed answers.

**What changes for the development cases: nothing.**
- cs4's sheets (whole, and its separation section) hold no value at a location of kind column, so the fall-back has nothing to act on. The fork builds of cs4 kept in the repository hold one column, not two as the order supposed; the pins cover it either way.
- In Oracle 2 and Oracle 3 the column's label meets the build, so the fall-back is not reached.

**On a real build (a pure reader, in-process, no HYSYS).** The reader ran T2's sheet on the fork's build and D0 record of the kept run `q_T2_base_int1` (read only), at the commit before the change and at the change:
- before the change, every value at the column was listed as unused;
- after it, they fill the column's top and bottom pressures and the condenser's drop beside the top, and no answer is listed.

The kept runs of NT1 and NT4 stopped in D0, so they hold no D0 record for the reader.

**The feed: not built (the advising session's ruling of about 18:20 UTC), with the conflict found.** The feed fall-back was ordered as: a value at a stream of role `feed` whose label meets no stream takes the case's feed, where the case has one feed and every entry of role `feed` carries this label. It would turn one existing test of my area red: `test_spec_loop_case.py::test_a_feed_answer_that_meets_no_feed_still_fills_nothing` (amendment 70, 70.7, item 1 (c)). It relabels every feed answer of the Oracle 2 crop's sheet to a label that meets no stream and pins that they then fill nothing, which is the very case the fall-back would take. No development case changes. The two ways put to the advising session: that test changes (one feed answer relabelled, so that the fall-back's condition fails and the pin keeps its meaning), or the feed fall-back is left out. The ruling: it is left out, because no opened set needs it and the rule for every mend does not allow an existing test of my area to turn red. Its stand-in tests were drafted and are not committed.

**Who needs the feed fall-back.** None of the three sets that waited for task 3. A pure reader checked each feed answer's label of T2, NT1 and NT4 against the fork's build of its kept run (`q_T2_base_int1`, `q_NT1_base`, `q_NT4_base`, read only) by `match_stream`. Every label meets a stream of the build by its key. On T2's real case (with its D0 record) every feed answer fills its slot today. The fall-back acts only where a label meets no stream, so it would change nothing for them. The other opened sets' kept runs were not named to me, so they were not read.

## A tee in derive_drops (not ordered; report only, not built; the ruling: this report stands)

A rule that passes a tee's feed pressure on to its products changes nothing for the development cases. `derive_drops` derives drops only for heaters, coolers and flash drums fed from a known pressure, and every tee product in those cases goes only to a mixer, a recycle, a compressor or out of the drawing. In cs4 (`tests/optim/fixtures/cs4/d0_record_sample.json`) the tee after C-101AB feeds two mixers, and the tee after V-102's overhead feeds RCY-1 and a stream that leaves the drawing. In the Oracle 2 crop (`tests/optim/b_s1_helpers.py`) the tee feeds a compressor and a stream that leaves the drawing. Oracle 3 has no tee.

## The whole suite

**Of record: the run at the last commit.** The whole of `tests/optim` ran at `a24125f8`, whose code is as at `332e4b4e`, the last code commit. It ran from 18:09 to 19:05 UTC, in one process, from my folder (`sketch2sim` imported from it), with no parallel workers and the worktree's code left alone. Only this note was edited during the run, and no test reads it.

The count: **24 failed, 12423 passed, 5 skipped**.

All 24 failures are in five files outside my area: `test_m2_first_e1_driver.py` (7), `test_m2_run6_evidence.py` (8), `test_m2_first_e1_attestation.py` (5), `test_m2_deferred_run3.py` (3) and `test_m2_first_e1_attempt3.py` (1). Their reasons, one line each:
- The M2 source check `m2_invocation.MissingSource` ("Run 6 historical acceptance is retained; unqualified M2 planning source") names `sketch2sim/optim/completion_exec.py`, or in two tests `sketch2sim/optim/hysys/com_facts.py`. The assertions of the attestation and evidence tests carry the same text.
- One path is not found in `m2_invocation.py` (WinError 3).
- Two regex patterns do not match in `test_m2_run6_evidence.py`.

This branch does not change `completion_exec.py`, `hysys/com_facts.py` or `m2_invocation.py`: they are as at `9a0297f`. The branch changes only `answers.py`, `case.py`, `stage.py`, my three test files and this note. So none of the 24 comes from my change. The first integration's run counted 26 failures; the advising session named two of them as new, and they need nothing from me (its message). The other 24 match this run's count. Their names were not compared, as I do not have that run's list.

**Not of record: an earlier run, stopped.** A run of the whole suite at `8fb6c981` (about 16:45 UTC) was stopped. My worktree did not stay at that commit during it: for short whiles it held the base's three files (the checks at 9a0297f), and from about 17:05 UTC task 1's sharpened code. A test that starts a Python process of its own read whatever the worktree held then.
