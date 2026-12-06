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
- NEXT: task 3 (the forms of a drawn reflux return that the fold takes or stops), then the
  whole of `tests/optim` once at the last commit.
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

1. NT3's reason 1 is not a code fault: no small general mend can map a label that the
   drawing does not print to a stream that the fork names at run time. The choices are
   on the input side or in the format, and both are the advising session's call. (i) The
   set's files: a sheet cannot name the fork's run-time ids. Labels written into the
   drawing would change what the set tests. (ii) The format: a product named by its place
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
