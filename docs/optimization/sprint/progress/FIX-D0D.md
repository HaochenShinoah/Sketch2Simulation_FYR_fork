# FIX-D0D progress note

## RESUME

- Stream: FIX-D0D, a build session of Sunday 6 December 2026 on machine A, started by the
  advising session. Folder: `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\fix-d0d-974ee2`
  (a worktree), branch `sprint/fix-d0d`, cut from the ruled commit `9a0297f`.
- Files: `sketch2sim/optim/spec_loop/d0_driver.py`, `reflux_fold.py`, `__main__.py`, and
  their tests (`tests/optim/test_fix_d0d_*.py` new).
- DONE: task 1 (the place of a raise in stage d0): `898a0c1` (tests, failing at `9a0297f`
  for the fault alone: 11 failed, 1 passed), `6c17360` (the change).
- DONE: task 2 (the product trace behind the named stop `untraced_product`): `66690ee`
  (tests, failing at `9a0297f` for its two faults alone: 16 failed, 5 passed), `409ba76`
  (the change). Not mended, reported below: the NT3 stop's assumed reason (reason 1, a
  label that the drawing does not print), the question `q_draw_<column>`, one line of
  FIX-LOOP's `stage.overhead_draw`, the feed labels of FIX-LOOP's `case.py`.
- DONE: task 3 (the forms of a drawn reflux return that the fold takes or stops), by
  reading; no code changed: the forms A to J with their places, the six drawings (and
  NT4), and the sets' product labels (a gap between the format and `match_stream` for a
  drawing that prints no label: NT3, NT1).
- RUNNING: the whole of `tests/optim`, once, at `23c7e16` (the code of `409ba76`; the
  commits after it change this note only), one process, started about 16:50 UTC in the
  background beside two other sessions' whole runs; its counts follow here when it ends.
- NEXT: wait for the advising session's quick-test folders (NT3's fork build confirms or
  refutes reason 1) and its decisions on the reported items. Hand-over for the advising
  session and FIX-LOOP: `FIX-D0D_findings.md` in the shared notes folder.
- Tests at `409ba76`: every `tests/optim/test_spec_loop_*.py`, `test_fix_d0d_*.py` and
  `test_agents_basis*.py` in one process: 1453 passed, 1 skipped.

## Task 1: the place of a raise in stage d0

What changed (`6c17360`):

1. `__main__.stage_d0`: the event `d0_error` (a `CompletionError` of D0) logs
   `error_record(error)` (class, traceback) with the whole text, as before. Before, it logged
   the text alone.
2. `d0_driver.make_fold`: each part of the fold's structure step that does not hold (the
   registry's refusal before any call; a call that failed or read back wrong; the solver
   still busy after the release; the case not as the fold leaves it after the release; a
   save without a file) raises `FoldFailed` at the line that found it and catches it there.
   The event `fold_failed` carries its class, its text (the block's `error`, as before) and
   its traceback (`raise_record`). The block, the close without a save and the return are
   as before; an error of that close still adds its text to the block's error and is raised
   again with the block.
3. An error that the structure step catches keeps its traceback beside its text:
   `reflux_fold._apply` (a call: the line's `traceback`), `reflux_fold._read` and
   `d0_driver.folded_form` (reads: the read's `traceback`).

How the chain's public record reads it (`tools/sprint/run_case.py`, read only):
`run_stage` passes `error_class_and_code` the tail of `spec_loop_log.jsonl` written since the
stage began. `error_class_and_code` unescapes the JSON (`\\` and `\"`), takes the last
`File "...", line N` of the child's error output, else of that log text, and gives
`file:line` relative to the checkout. The last such frame of stage d0 is now the raise of
the `CompletionError` (its innermost frame), or the line of `make_fold` that raised
`FoldFailed` (each part its own line). The new test file checks this with the module's own
`error_class_and_code` on the stage's log. The error class of the public record still comes
from the exit code's name (`error_exit`), since the log's JSON lines hold no line that
begins with a class name.

No existing test changed.

## Task 2: the product trace behind the named stop `untraced_product`

The trace (`d0_driver._column_draw`) follows the answer sheet's product stream upstream to a
product of the column. Its five reasons for the stop, in the code's order: (1) no stream of
the fork's build has the sheet's label (`match_stream`: the key, the key `S<label>`, or a
name equal after normalizing); (2) the trace runs in a loop; (3) a stream has no producer;
(4) a stream comes from another column; (5) a unit on the way has not one inlet.

What changed (`409ba76`), two general defects found by reading:

1. (a) `ForkBuild.column_products` is keyed by role, so a column's second side draw
   overwrites its first there (`product_places`, keyed by stream, keeps both). A product
   traced to the first side draw met reason 3, and the stop's question left that draw out.
   Now `ForkBuild.products_of(column)` gives every product of the column with its role
   (`product_places`, then `column_products`; `reflux_fold._products` now returns it, the
   same table as before), `_column_draw` reads it, and `ForkBuild.producer` gives the
   column as the producer of each of its products.
2. (b) A unit with two sides (a heat exchanger, a fired heater) always has two inlets, so a
   product that leaves one side met reason 5. Now `_column_draw` passes a unit with more
   than one inlet through the one inlet on the side that the stream leaves, when the
   unit's type has two sides (`d0_driver.TWO_SIDES`, the same table as
   `agents.basis_agent.TWO_SIDES`; a test keeps the two equal) and the `connect` roles give
   that side (`same_side_inlets`). The other side is never crossed. A unit with two inlets
   on the stream's side, roles that give no side, or a unit without sides (a mixer) stops
   as before, with the same text.

No new named stop and no new gate. A trace that passed before passes the same way; only a
trace that stopped at a second side draw or at a unit with two sides changes. None of the
three cs4 fork records under `tests/optim/fixtures/fork_records/` has a side draw. No
existing test changed. The new file `tests/optim/test_fix_d0d_product_trace.py` holds 21
tests failing or guarding at `9a0297f` (16 failed, 5 passed) and one test added with the
change (the table of sides equals the basis agent's).

### NT3: which reason its trace meets (by reading; the fork's build was not in my hands)

The order of `d0_arguments` puts `check_column_feeds` before the trace, so at the stop the
column had one feed: the fork did not keep the drawn reflux as a second column feed (a
drawn drum on the way back is never folded, and two feeds would have stopped as
`two_column_feeds` first). The drawing prints controller tags only: no unit and no stream
label. The sheet names its product by a one-letter label of the source's table. The fork's
own stream ids are `S<n>`, with descriptive names (its instructions, step 6 and step 7).
So `match_stream` finds no stream: I assume **reason 1**. Reasons 2, 3 and 4 need a loop,
an unconnected stream or a second column, which the drawing does not have. Reason 5 would
need the condenser kept as a heat exchanger with its coolant (two inlets) and the reflux
not fed back; that form now passes (mend (b)).

How to confirm in the quick test's fork folder: in `hysys_combined_latest.py`, look for an
`add_stream` whose key or name is the sheet's product label. If there is none, reason 1
holds and my mends do not move NT3's stop.

### Reported, not mended

1. NT3's reason 1 has no small general mend: no code can map a label that the drawing does
   not print to a stream that the fork names at run time. It is no input fault either:
   `ANSWERS_FORMAT.md` allows such a label ("a name the source sheet gives where the
   drawing prints none"). It is a gap between the format and the code (the label table
   under task 3; NT1 is the other set it touches). The choices are on the input side or
   in the format, and both are the advising session's call. (i) The set's files: a sheet
   cannot name the fork's run-time ids. Labels written into the drawing would change what
   the set tests. (ii) The format: a product named by its place
   (the column's top or bottom, as the format's column places already allow for other
   entries), with the trace going downstream from that column product. That changes
   `answers.py` (`product.purity.location` must be the product stream today), FIX-LOOP's
   readers and mine, and the format page. Not small.
2. The question `q_draw_<column>` of the stop asks "which product of the column the answer
   sheet's product comes from", and no class of the answer format can answer it
   (`answers_to_questions` entries are spec quantities at a place), so no code reads it.
   It stays as it is (no new stop, no new gate); an answer needs the format change of
   item 1 (ii).
3. FIX-LOOP's `stage.overhead_draw` (`stage.py`, about lines 1356 to 1361) reads the draw's
   role from `column_products` alone: `roles[draw]`. With mend (a), a product drawn from
   the first of two side draws now passes D0 and would raise a `KeyError` there, in place
   of the named stop `product_not_overhead` that such a product should meet. One line
   for FIX-LOOP: build `roles` from `build.product_places` too (it exists at `9a0297f`),
   or from `build.products_of(column)` after the merge. No development case and no set
   that I read has two side draws.
4. FIX-LOOP's `case.py` maps the sheet's feed entries by label (or `match_stream`), with no
   fallback for a column with one feed. On a drawing without labels the feed label meets
   the same mismatch as the product label in item 1, as soon as NT3 passes D0.
5. A limit of the trace, unchanged: it passes any unit with one inlet, a drum included,
   so the column draw that carries the specs can differ in composition from the sheet's
   product when a drum or a flash lies between them.

## Task 3: the forms of a drawn reflux return, for NT1, NT5, NT6, NT2, NT3 and T2

By reading, at `409ba76`; the fork's builds of the sets were not in my hands. Places are
in `sketch2sim/optim/spec_loop/reflux_fold.py` unless named otherwise. No code changed for
task 3: every refusal below comes from the fold's rule (amendment 20, 20.2.2; amendment 24,
24.2, item 4) or from the fork's normaliser, and no small mend of my files changes one
without changing that rule. The fold's existing tests pin each outcome of the list
(`tests/optim/test_spec_loop_reflux_fold.py`: a tee straight after the distillate, a pump
or a valve or a mixer before the tee, every stop of `STOPS` with the case of no stage, a
top way without a tee, a mixer with two inlets on the way, a skipped connection of the
return, the boilup stops).

### What reaches the fold

Stage d0 always gives D0 the fork's step 7 and step 9 (`__main__.stage_d0`, `load_ir`), so
the fold runs first on every set (`d0_driver.d0_arguments` -> `fork_fold` ->
`fold_returns`; its first stop is raised, a boilup stop before a reflux stop, line 710).
What the fold sees depends on the fork's normaliser
(`sketch2sim/coupling_normalizer.py`). It folds a column's condenser into the column
only when the extraction's name of the unit contains "condenser", and the reboiler only
when it contains "reboiler" (`find_integrated_attachments`). It folds the drum and the
pump downstream of a recognised condenser by their names ("drum", "reflux",
"accumulator"; "pump"; "reflux pump") or by a reflux edge back to the column
(`_find_overhead_system`). A reflux line that then runs from the folded system back into
the column becomes a loop on the column and is dropped (`apply_coupling`); so a reflux
drawn straight from the pump (the junction read as the pump's second outlet) completes the
chain condenser -> drum -> pump -> column, and the whole overhead is folded. After the
coupling (`sketch2sim/pipeline.py`, lines 235 and 247) the splitting normaliser
(`sketch2sim/splitting_points_normalizer.py`) inserts a tee `TEE_FROM_<unit>` after a pump,
valve, heater or cooler with several outlets, found by a hint word in the unit's id, name
or tags, and one tee per port of a drum. A unit whose id, name and tags hold no such word
keeps its second outlet, which the configuration skips ("single-port unit, no free port").

### The forms and what the code does with each

| Form in the fork's build | Outcome | Place |
|---|---|---|
| A. Condenser, drum and pump all folded (chain complete, or names); the reflux dropped as a loop | nothing to fold; D0 goes on (cs4's form) | `fold_returns` finds no way |
| B. Drum and pump folded, the split kept as a tee: distillate -> tee -> stage 1, tee -> product | folded | `_trace`, `_verdict` returns None |
| C. Pump (or valve, or mixer with one inlet) before the tee (Oracle 3: a pump and a tee) | folded | `WAY_TYPES` (line 87) |
| B or C, the return placed by `position`, or on another stage, or with no stage | `drawn_reflux_return`: `enters_by_position` or `not_stage_1` | lines 463, 465 |
| D. A unit between the tee and the column (a valve or pump on the reflux leg after the split) | `drawn_reflux_return`: `unit_after_tee` | line 458 |
| E. A drum, a cooler or an unfolded condenser with one inlet and one outlet before the tee | `drawn_reflux_return`: `unit_on_the_way` | line 461 |
| F. The way starts at the column's `overhead_vapour` (condenser not folded, the column's top stream named as a vapour) | `drawn_reflux_return`: `overhead_vapour` | line 456 |
| G. A top way without a tee (all the drum's liquid returns, through a pump or a valve) | not a return (line 312); two column feeds | `d0_driver.check_column_feeds`: `two_column_feeds` |
| H. On the way a unit with not one inlet (a condenser drawn as an exchanger with its coolant in and out; a mixer with two inlets), or a unit that is no tee with not one outlet (a drum with a vapour line; an unfolded reboiler with a return and a product) | not a return (lines 297, 301); two column feeds | as G |
| I. A split on the outlet of an unfolded unit whose id, name and tags hold no hint word of the splitting normaliser (no tee inserted) | the fork skips one connection of the unit | `d0_driver.stop_on_fork_build`: `fork_skipped` |
| J. A return from the bottoms (reboiler not folded) through a tee or a heater | `drawn_boilup_return` (`bottoms_loop`), always a stop | line 454; else as H |

### The six drawings (and NT4)

- NT1: no tags or names at all (the drawing prints only "FEED"). Overhead: condenser
  (exchanger with CW), drum, pump, a junction to the reflux at the top and the product.
  Reboiler: an exchanger with steam on the column's bottom. Everything hangs on the names
  that the extraction invents. "Condenser", "reflux drum", "reflux pump" and "reboiler"
  give form A, or B with the junction as a tee: it runs. Without them: E or F (condenser
  as a cooler), H (with its CW drawn as streams), J; I only when the pump's invented
  name and tags hold no hint word.
- NT5, NT6: tags E-101/D-101/P-101/E-102 (E-201/... in NT6), no unit names, a junction
  after the pump with "Reflux" on the return. Reboiler E-102 drawn with the bottoms in, a
  return to the column and the product out. With the names as above: A or B, it runs.
  With the tags alone as names: the condenser is not recognised, so nothing of the
  overhead is folded: E, F or H, or I when the pump keeps two outlets with no hint word.
  The reboiler is then H (two outlets), so `two_column_feeds`.
- NT2: a simulator screenshot; the column icon carries its own condenser and reboiler,
  and no return is drawn. The fold finds nothing. The product line (pump, valve) passes
  the trace.
- NT3: condenser (exchanger, coolant valve), drum, vapour product through a valve; the
  drum's liquid through a pump and a flow valve back to the top, with no split. Kept,
  that is form G or H, so `two_column_feeds`. The stop observed in stage d0 was
  `untraced_product` after `check_column_feeds`, so in that run the column had one feed:
  the return was not in the build (form A, the extraction giving the reflux straight from
  the pump).
- T2 (no image in the opened folder; read from its readings and places): feed pump and
  heater, condenser E2, drum, reflux pump P2, a split to the reflux and product 2 (with a
  cooler), reboiler E3 with its return, bottoms pump and cooler: the shape of Oracle 3.
  It gives form B or C if the condenser and reboiler are recognised by name, as Oracle 3's
  legend makes them. With the tags alone: E, F or H, and J or H for the reboiler.
- NT4 (not in the list, but it draws a loop): "Cond1" with a split to the reflux and the
  product, and a kettle "Reb1" with its return. Neither tag holds the normaliser's word,
  so the outcome hangs on the extraction's names as for NT5.

### Reported, not mended (task 3)

1. The outcome of NT1, NT5, NT6, T2 and NT4 hangs on the unit names that the extraction
   gives (the normaliser's words), which only the quick tests show: in each fork folder,
   `hysys_overrides` (`integrated_overhead_system`, `integrated_condenser`,
   `integrated_reboiler`) of the column in the structured JSON. A general mend there would
   recognise a condenser and a reboiler by place and utility (the exchanger on the
   column's overhead line, or bottoms line, whose other side carries a coolant or steam)
   and not by name only. That is `coupling_normalizer.py` (fork code, nobody's file in the
   four fix sessions): the advising session's call.
2. Forms D, E, F and the "no stage" case of `not_stage_1` are refusals of the fold's narrow
   rule (amendment 20, 20.2.2, point 2; amendment 24, 24.2, item 4). A wider rule is the
   advising session's decision, not a small mend. Form G (no tee) would also need units
   removed, which the fold's preferred form excludes (20.2.2, point 4).
3. A return through a unit with two sides (form H with an exchanger) could be traced on the
   same side, as the product trace now is (task 2, mend (b)). It would only turn
   `two_column_feeds` into `drawn_reflux_return` (`unit_on_the_way`), a stop either way, and
   `record_check._return_of` mirrors `_trace` and would have to change with it. Not done.

### The sets' product labels (task 2, reason 1, for all eight)

`match_stream` (the product, and the feeds in FIX-LOOP's `case.py`) takes the sheet's label
as the build's stream key, as `S<label>`, or as a stream name equal after normalizing.
`ANSWERS_FORMAT.md` allows as a label "a name the source sheet gives where the drawing
prints none". The code cannot resolve such a name, because the fork names those streams
itself:

| Set | Product label | On the drawing | Expected match |
|---|---|---|---|
| NT1 | a role word | no (the drawing prints "FEED" only) | only if the fork names the stream with that exact word |
| NT2 | a stream number | yes | by key |
| NT3 | one letter | no (controller tags only) | none: reason 1 |
| NT4 | a stream tag | yes | by key |
| NT5, NT6 | the product's printed name | yes, beside the stream number | by name, if the fork keeps the printed text as the name; the printed stream number would match by key more surely |
| T2 | a stream number | yes | by key |
| ES22 | one letter | printed, by its source sheet (no image in the opened folder) | by key |

This is a gap between the format and the code, not an input fault of NT1 or NT3. The sets
follow the format. Choices for the advising session: (i) the format admits only printed
labels for the product and the feeds, which leaves NT1 and NT3 without a runnable label;
(ii) a general rule for a drawing without labels (the product by its column place, a
format change shared by `answers.py`, FIX-LOOP's readers and mine; see task 2, item 1). For
NT5 and NT6 the sheet could name the printed stream number in place of the printed name,
an input change.
