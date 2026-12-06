# FIX-D0D progress note

## RESUME

- READ IN (the successor of FIX-D0D on the new account of machine A; Sunday 6 December
  2026, about 20:25 UTC): I read `RULES.md` whole and the amendments 205, 206 and 207 of
  `briefs/AMENDMENTS.md`, both at `origin/sprint/dec7` `61a7761f`, and this note whole,
  RESUME first. Before anything else I checked with git the folder `fix-d0d-974ee2` and
  the branch `sprint/fix-d0d`: `2baeccb1`, equal to origin, no uncommitted file. 205.2,
  205.3 and 207.4, item 2 hold for me: a change that Haochen has not approved goes on a
  branch of its own that the order names, never on this branch. My area (the advising
  session's message of about 20:25 UTC): the product trace; the place of the public stop
  record (the proposal in the last section; nothing built); the reflux fold. The advising
  session's second text check of this note is done (207.6, item 2: no place at
  `2baeccb1`). The hand-over file `FIX-D0D_findings.md` stood in the old account's shared
  notes folder; the new shared notes folder is empty, and I did not look for the old one.
  No HYSYS, no model call, no pytest yet. NEXT: the advising session's order; I start
  nothing by myself.
- A FINDING IN MY FILE, from FIX-LOOP's note (`origin/sprint/fix-loop` at `9d4d49e5`), read
  and confirmed in the code, not mended (no order): `d0_driver.condenser_type` (line 1664
  at `2baeccb1`) returns `str(answer["value"])` for the sheet's column entry
  `condenser_type`. So a row without a value (a DEFAULT row) gives the text `None`, and an
  entry without the key `value` raises a `KeyError`. Its callers: `case.py` (`case.partial`)
  and the basis agent's seam (`agents/basis_agent.py`, lines 384 and 2512). The mend that
  FIX-LOOP names: an entry without a value is read as not given (`answers.carries_value`,
  FIX-LOOP's function, on `sprint/fix-int`, not on this branch). By FIX-LOOP's note no
  opened set holds such a row.
- Stream: FIX-D0D, a build session of Sunday 6 December 2026 on machine A, started by the
  advising session. Folder: `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\fix-d0d-974ee2`
  (a worktree), branch `sprint/fix-d0d`, cut from the ruled commit `9a0297f`.
- Files: `sketch2sim/optim/spec_loop/d0_driver.py`, `reflux_fold.py`, `__main__.py`, and
  their tests (`tests/optim/test_fix_d0d_*.py` new). By the advising session's narrow
  leave (third round): one statement of FIX-LOOP's `stage.py`, in `overhead_draw` alone.
- The binding rule of the advising session's message (Sunday, after my first report): a
  mend changes nothing for a case that runs today; it acts only where today's code raises,
  stops or drops an answer. The commits of code below keep it: each acts only where the
  code of `9a0297f` raised or stopped, or (corrections A and B) where my own mends gave a
  wrong end; no existing pin moved.
- THIRD ROUND (the advising session's decisions and its reviews of `409ba76` and
  `6c17360`, both neutral for the development cases, both to be merged with one
  correction):
  - DONE: correction B (`6c17360`: a tolerated failed read of `FeedStages` kept a
    traceback that gave `stop_b` a wrong public place): `00d3352` (test, failing at
    `95bf478` for that fault alone: 1 failed, 12 passed), `278c042` (the change).
  - DONE: correction A (`409ba76`: `stage.overhead_draw` ended with a `KeyError` on the
    first of two side draws): `61fe75b` (tests, failing at `278c042` for that fault
    alone: 2 failed, 26 passed), `5cf42b6` (the change, one statement of `stage.py`).
  - Decided: task 2's corrected form, choice 1: nothing built (no helper, no twin; NT3
    goes its own way; a rule for a drawing without labels is a question of the format
    for Haochen). Task 3: no change to the fork's coupler (a file of the frozen engine);
    the two findings stay as known limits for the paper.
  - The advising session's quick tests at the integration commit `d0d3bf20`: NT4, NT1,
    NT5 and NT6 pass stage d0 from their kept forks; T2 passes fork, basis and d0
    (`q_T2_base_int1`); ES22's base run was going. In the kept builds of T2, NT1 and NT4
    the fork keys the column by a descriptive name and the sheets name it by a short
    generic label, and the two differ, so the sheets' rows at the column's parts fill no
    slot (FIX-LOOP's task 3 carries the fall-back).
- Tests at `5cf42b6`: every `tests/optim/test_spec_loop_*.py`, `test_fix_d0d_*.py` and
  `test_agents_basis*.py` in one process: 1460 passed, 1 skipped;
  `tests/optim/test_hysys_b_s1_probe33.py` (at `278c042`): 64 passed.
- DONE: the whole of `tests/optim`, once, at `553dfe9` (the code of `5cf42b6`), one
  process, 17:39 to 18:39 UTC: 24 failed, 12422 passed, 5 skipped. The 24 failures are
  all the known `tests/optim/test_m2_*` (amendment 204: 24 at `9a0297f`, the same by
  name at `bf3497e`). The counts agree with the ruled commit's. Amendment 204's suite
  holds 12693 tests in all at `9a0297f` (24 failed, 12663 passed, 6 skipped), which fits
  the whole of `tests`: outside `tests/optim` 283 tests are collected here, so
  `tests/optim` held 12410 there. Here it holds 12451: the 41 tests that this branch adds
  (13 in `test_fix_d0d_error_place.py`, 28 in `test_fix_d0d_product_trace.py`), all
  passing. No new failure. The run of 17:11 UTC at
  `95bf478` was stopped at 32 % (no failure until then) before correction B's edits.
- FOURTH ROUND (the advising session's text check of this note at `b3b95be`): the lines
  that held a set's stream labels or numbers, unit tags, the fork's names from a set's
  build, a species or a printed product name now name the kind (the rule: a note holds
  the sets' labels `NT1` to `NT6`, `T2`, `ES22` and kinds only). I rewrote every such
  line that I found, beyond the places named. The old lines stay in the branch's
  history. Also a proposal, no order: the public stop record names the last frame of
  our own code when a traceback ends outside the repository (last section).
- NEXT: the advising session's second run of its check. Hand-over notes:
  `FIX-D0D_findings.md` in the shared notes folder.

Second round (kept for the record):
- DONE: task 1 (the place of a raise in stage d0): `898a0c1` (tests, failing at `9a0297f`
  for the fault alone: 11 failed, 1 passed), `6c17360` (the change). The advising
  session's addition (the exit 8 of `_fold_on_hysys` when the fold's structure step reads
  back not ok) was already covered by `6c17360`; no new commit (task 1, last section).
- DONE: task 2, first round (the product trace behind the named stop `untraced_product`):
  `66690ee` (tests, failing at `9a0297f` for its two faults alone: 16 failed, 5 passed),
  `409ba76` (the change: every product of the column, a unit with two sides). Not mended,
  reported below: the question `q_draw_<column>`, one line of FIX-LOOP's
  `stage.overhead_draw`, the feed labels of FIX-LOOP's `case.py`.
- NOT BUILT: task 2's role-word form ("a role word returns that product's own stream"),
  stopped by the advising session before I wrote any of it; nothing of it was committed.
- CHECKED, NOT BUILT: task 2's corrected form (a role word followed downstream, with its
  twin in `acceptance.sheet_stream_key`). On the builds it never acts for cs4, Oracle 2 or
  Oracle 3, and (d) holds on every quick-test build; but the twin does not fit:
  `sheet_stream_key` gets only the D0 record's table of streams (no column, no role, no
  connection). The checks and the choices: task 2, last section. The advising session
  decides.
- DONE: task 3: the forms A to J (by reading), and the two forms that the readers named,
  judged with the six quick-test builds (task 3, last section): no small mend in my files
  for either; a small general mend for each in the fork's `coupling_normalizer.py`, which
  is in no fix session's list.
- The quick tests at `9a0297f` (read only, `C:\work\wt_b-s2_runs\runs\q_NT<n>_base`): NT2
  passed D0. NT3 stopped at `untraced_product` (its product label, a letter of the source's
  table, is on no stream), NT6 too (run at 17:02 UTC: its product label was then the
  product's printed name, which the fork's stream name does not equal; its sheet now names
  the printed stream number, which matches the fork's key `S<number>`).
  NT1, NT4 and NT5 ended with exit 8 at `d0_error`: the border feed's refusal of
  `completion_exec.py` (raised at line 900, FIX-D0E's file). Their public record names
  `__main__.py` with no line; with `6c17360` it names that raise.
- Tests at `409ba76`: every `tests/optim/test_spec_loop_*.py`, `test_fix_d0d_*.py` and
  `test_agents_basis*.py` in one process: 1453 passed, 1 skipped.

## Third round: corrections A and B of the reviews

### Correction B: a read whose failure the fold tolerates keeps its text alone

The fault (found by the advising session's reviewer in `6c17360`): a failed read of the
tray section's `FeedStages` fails no check of the fold (`reflux_fold._apply`,
`d0_driver.folded_form`), but since `6c17360` it kept a `traceback` in the events
`fold_structure` and `fold_read_back`. When stage d0 then ended with an exit that logs no
traceback of its own (`stop_b`, exit 7), `run_case.error_class_and_code` took the last
frame of that tolerated read as the public record's code place.

What changed (`278c042`): `reflux_fold._read` takes a keyword `place` (default True); with
`place=False` a failed read is recorded as `{"error": ...}` alone, as at the ruled commit.
The structure step's read of `FeedStages` passes `place=False`. `d0_driver.folded_form`'s
`get` takes the same keyword, and its read of `FeedStages` passes `place=False`. Every
other read and call keeps its traceback: each of their failures fails a check, so the fold
fails and `fold_failed` (the raise in `make_fold`) is the stage's last frame.

Tests (`00d3352`, `tests/optim/test_fix_d0d_error_place.py`): a fold that holds with a
failed `FeedStages` read, then D0 returns `stop_b`. The read is kept as its text alone in
both events, the stage's log holds no frame, and `error_class_and_code` gives
`("stop_b", "sketch2sim/optim/spec_loop/__main__.py")`. At `95bf478`: 1 failed (at the
read's traceback), 12 passed. The helper `_public_place` of the same file (this branch's
own) now asserts the class `error_exit` before it returns, the advising session's line;
both of its callers end with exit 8.

### Correction A: the loop stage's check reads the role of every product of the column

The fault (named in my note as task 2, "Reported, not mended", item 3, and confirmed by the
review of `409ba76`): `stage.overhead_draw` built its table of roles from
`build.column_products` alone, which holds only the last of two side draws. Since mend (a)
D0 traces a product from the first side draw, so stage loop ended there with an unnamed
`KeyError`, where the ruled commit gave the named stop `untraced_product`.

What changed (`5cf42b6`), by the advising session's narrow leave for one statement of
FIX-LOOP's file: in `stage.overhead_draw` alone, the roles are
`{build.streams.get(stream, stream): role for stream, role in build.products_of(column).items()}`.
A product from the first side draw now gets the role `side_draw` and meets the named stop
`product_not_overhead`. No other line of `stage.py` changed. For a column whose roles are
each given once (every development case, every set), `products_of` gives the same pairs as
`column_products`, so the check returns the same role as before.

Tests (`61fe75b`, `tests/optim/test_fix_d0d_product_trace.py`, the neutral build
`SIDE_DRAWS`): a product from the first of two side draws, through its cooler or the draw
itself, is `LoopStop` `product_not_overhead` with the role `side_draw` and the draw `Side
one`; guards: the distillate and the bottoms keep their roles, and a product from the
second side draw is the named stop as before. At `278c042`: 2 failed (`KeyError: 'Side
one'`, `stage.py` line 1361), 26 passed.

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

### The exit 8 of `_fold_on_hysys` (the advising session's addition)

`__main__._fold_on_hysys` (lines 969 to 1003) returns exit 8 with no traceback of its own
when `make_fold` returns a structure that reads back not ok. Since `6c17360` every not-ok
return of `make_fold` goes through its `failed()`, which logs the event `fold_failed` before
the return: the class `FoldFailed`, the text, and the traceback of the line of `make_fold`
that found the fault (`raise_record`). The two exception paths of `_fold_on_hysys` log
`error_record` with the traceback already (`fold_session_error`, `fold_unexpected_error`).
So that path's log names its place, `d0_driver.py:<the line of the raise>`, and
`error_class_and_code` takes it for the public record. The test
`test_a_fold_that_reads_back_wrong_logs_the_line_that_found_it`
(`tests/optim/test_fix_d0d_error_place.py`) pins this through `stage_d0`. I add no second
line in `_fold_on_hysys`: a traceback taken there would end in `__main__.py` and hide the
more precise line, and a line without one names no place. No new stop and no new exit code.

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

### The corrected form (a) to (d): checked on the builds, not built

The advising session's form: one helper in `d0_driver.py`, the last rule of
`match_stream`, with its twin in `acceptance.sheet_stream_key`. (a) It acts only when the
three rules give nothing, the build holds one column, and the label, normalized, equals a
role key of that column's products. (b) It follows the role's stream downstream while a
unit takes the stream in and has one material outlet, and returns the stream that no unit
takes in. (c) It returns nothing when a unit on the way has more outlets, when the way
comes back, or when it ends in the column. (d) The draw that `_column_draw` traces from
the returned stream is the role's own product.

The call sites fit. `stage.py` reads the product (line 2880, `product_key`) and the
overhead draw (line 1355) through `d0_driver.match_stream`, on the same folded build as
stage d0 (`stage.fork_record` -> `d0_driver.fork_fold`). So do `case.py` (lines 439, 724)
and `reflux_fold.py` (lines 367, 596, 610).

The check: a scratch script outside the repository, with (a) to (c) as written, on the
build as stage d0 folds it (`read_fork_build`, `fork_fold` with the fork's step 7 and step
9); nothing written. The quick-test builds were read in `C:\work\wt_b-s2_runs\runs`, the
sheets in the test set folder.

| Build | Labels that `match_stream` gets (product; streams of values) | Today | The helper |
|---|---|---|---|
| cs4: the three fork records of `tests/optim/fixtures/fork_records/`, each with the sheets of `dev_cases/cs4` and `dev_cases/cs4_separation` | `15`; `1`, `3` or `9` | `S15` (the trace gives the column's distillate); `S1`, `S3`, `S9`; on `cs4_section`, `1` and `3` give none | never acts: `15` matches; `1` and `3` are no role key |
| Oracle 2: the crop of `tests/optim/b_s1_helpers.py`, sheet `oracle2/answers.json` | `15`; `9`, `10`, `13`, `14` | `S15`, `S9`, `S10`; `13` and `14` none | never acts: no role key |
| Oracle 3: its fork script is not on the tree; its run `progress/C-R_c_oracle3_9` passed D0 with this sheet | `10`; `1` | matched in that run (the trace gave `Reflux pump discharge`) | never acts: printed numbers are no role key |
| NT1 quick test | a role word; the feed's printed label | by key: the fork keyed both streams with these words | not asked |
| NT2 | a printed stream number; the feed's printed tag | by `S<number>`; by key | not asked |
| NT3 | a letter of the source's table, for the product and for the feed | none (its stop) | nothing: no role key |
| NT4 | a printed stream tag; the feed's name | by key | not asked |
| NT5 (its sheet now names printed stream numbers) | a printed stream number, for the product and for the feed | by `S<number>` | not asked |
| NT6 (as NT5; its run still had the product's printed name) | as NT5 | by `S<number>` | not asked |

(d), probed with each role word of the one column on the quick-test builds: on NT3, the
top role (`overhead_vapour`) returns the column's top vapour product itself (no unit takes
it in), and `_column_draw` gives back that product, the role's own; the bottom role
returns the bottoms pump's outlet, and the draw comes back to the column's bottoms. On NT2,
the bottom role walks from the column's bottoms through a pump and a valve to the end of
the product line, and the draw comes back to the bottoms. On NT5 and NT6 it returns the
products themselves. On NT1, NT4 and NT2's top role, today's rules already match (the
fork's key, or a stream named after the role).

Why not built: the twin does not fit. `acceptance.sheet_stream_key(streams, label)`
receives only the D0 record's `handle_table["streams"]`: per key, `hysys_name`, `type`
(`material_stream`) and `rule` (`exact`), as NT2's D0 record shows. It has no column, no
product role and no connection. Its one caller, `places_from` (`acceptance.py` line 621),
would have to pass the D0 record's `structure_operations` (feeds, products and the
column's ports). The twin would need a map from HYSYS's port names (`TopLiquidProduct`,
`TopVapourProduct`, `BtmLiquidProduct`, `SideDraws`) to the fork's role words
(`distillate`, `overhead_vapour`, `bottoms`, `side_draw`). That is outside the one
function. The two would then read different sources (the fork's script, D0's reading), so
the test that keeps them equal (`test_the_checker_resolves_a_sheet_label_exactly_as_the_builder_does`)
could compare them only on a stand-in. Without the twin, a role-word label passes D0 and
the loop and then fails acceptance B4 ("the sheet's product stream ... has no handle in
the D0 record").

The helper alone would not make NT3 run either: its feed label (a letter of the source's
table) is not printed and is no column product, so FIX-LOOP's `case.py` (line 439) still
leaves the feed's values without their slots (item 4 above).

Choices, the advising session's:

1. Leave it. NT3 waits for its own way.
2. Give me the one call in `places_from` and the map of ports to role words. I build the
   helper and the twin, tests first, with a stand-in test that compares the two on one
   small build and its D0 reading. NT3 still needs its feed label.

The advising session's decision (third round): choice 1. No role-word helper and no twin;
no rule of the acceptance checker changes for the sets. NT3 goes its own way (a probe copy
of its sheet carries the kept fork's names). A rule for a drawing without labels is a
question of the format, which the advising session brings to Haochen.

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

- NT1: no unit tags or names at all (the drawing prints one stream label, at the feed).
  Overhead: condenser (exchanger with cooling water), drum, pump, a junction to the reflux
  at the top and the product. Reboiler: an exchanger with steam on the column's bottom.
  Everything hangs on the names that the extraction invents. Names that hold the
  normaliser's words (condenser, reflux drum, reflux pump, reboiler) give form A, or B
  with the junction as a tee: it runs. Without them: E or F (condenser as a cooler), H
  (with its cooling water drawn as streams), J; I only when the pump's invented name and
  tags hold no hint word.
- NT5, NT6: letter-and-number tags for the condenser, the drum, the pump and the
  reboiler, no unit names, a junction after the pump with the return labelled as the
  reflux. The reboiler is drawn with the bottoms in, a return to the column and the
  product out. With the names as above: A or B, it runs.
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
  heater, condenser, drum, reflux pump, a split to the reflux and the product (with a
  cooler), reboiler with its return, bottoms pump and cooler: the shape of Oracle 3.
  It gives form B or C if the condenser and reboiler are recognised by name, as Oracle 3's
  legend makes them. With the tags alone: E, F or H, and J or H for the reboiler.
- NT4 (not in the list, but it draws a loop): a tagged condenser with a split to the reflux
  and the product, and a tagged kettle reboiler with its return. Neither tag holds the
  normaliser's word, so the outcome hangs on the extraction's names as for NT5.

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

### The two forms that the readers named, judged with the six quick-test builds

What the six builds show (each quick test's `fork/logs/step3_extraction.json`,
`step4B_coupled_structure.json` and `fork/outputs/hysys_combined_latest.py`, at `9a0297f`):

- Names. The extraction gave every drawn condenser and reboiler a name that holds the
  coupler's word (condenser, reboiler), whatever its printed tag. The printed tags were
  letter-and-number tags in NT4, NT5 and NT6, plain numbers in NT1, and none in NT2 and
  NT3; none of them holds the coupler's word.
- Coupling. The coupler folded the whole overhead and the reboiler in all six. NT6's
  column, for one, has an `integrated_overhead_system` of its condenser, drum and pump,
  and an `integrated_reboiler`.
- What is left. The builds hold the column alone (NT1, NT4, NT5, NT6), or the column with
  product-line units (NT2: pumps and valves; NT3: the bottoms pump). No build holds a drawn
  return, so the fold had nothing to take (form A).
- NT3's extraction left out the drawing's control valves. Its units are the column,
  condenser, reflux drum, reflux pump, reboiler and bottoms pump.

1. A valve between the reflux pump and the column. Today the outcome depends on where the
   valve sits:
   - Between the pump and the split (pump -> valve -> tee -> column): folded, form C
     (`valveop` is in `WAY_TYPES`).
   - On the reflux leg after the split (tee -> valve -> column): `drawn_reflux_return`,
     `unit_after_tee`, form D.
   - No split (the reflux leaves through the valve, the product leaves elsewhere): form G.
     The coupler never folds the valve. `_find_overhead_system` takes a pump by its name
     or by a return straight to the column (`returns_to_column`). So the build keeps the
     valve (and an unnamed pump) between a column product and a second column feed. The
     fold finds no tee on that way (line 312), and `check_column_feeds` stops with
     `two_column_feeds`.

   No small mend exists in my files. D0 would have to remove the valve beside the return
   stream, in four places: the HYSYS structure step, the folded step 7, the folded step 9
   and `record_check._return_of`. The fold's preferred form excludes that (amendment 20,
   20.2.2, point 4).

   A small general mend exists in the fork's `coupling_normalizer._find_overhead_system`.
   A return that reaches the column through units with one inlet and one outlet (valves),
   fed only from the overhead system, would count as a return, and those units would be
   folded with the system. The reflux then becomes the internal loop that `apply_coupling`
   drops (form A). The mend acts only where the build keeps two column feeds today, which
   is a stop. A pump that returns straight to the column must still come before one that
   returns through a valve. cs4 (its overhead folded whole), Oracle 2 (no return) and
   Oracle 3 (pump -> junction -> tee -> column, no valve) would keep their builds. This is
   fork code, in no fix session's list.

2. A condenser or reboiler whose printed tag holds no word of the coupler. The printed tag
   does not decide. `find_integrated_attachments` reads only the extraction's `name` of a
   unit that the column feeds (`unit_names`, line 328; the words at lines 359 and 363),
   never its id or its `tags`. In all six builds that name held the word. The stop comes
   only when the name lacks the word too (an exchanger named as a cooler, or by its bare
   tag). Then the exchanger
   stays in the build, and the fold meets form E, F or H (`drawn_reflux_return`, or
   `two_column_feeds`), or form J for a reboiler with its return.

   No small mend exists in my files: D0 would have to remove the exchanger, the drum and
   the pump.

   Two general mends exist in the fork's coupler:
   - (i) Small: a second pass that reads the words in the unit's `tags`, run only when no
     unit that the column feeds has the word in its name. The extraction put "condenser"
     and "reboiler" in the tags of NT1, NT4 and NT5. In NT2, NT3 and NT6 the tags hold
     the printed tag or nothing, so this pass would not help there.
   - (ii) Larger: recognise the two units by place and utility. The condenser is the
     exchanger on the column's top vapour line whose liquid comes back to the column; the
     reboiler is the one fed from the column's bottom that sends vapour back.

   Either mend acts only where today no unit has the word in its name. Oracle 3's
   extraction names its condenser "Condenser" (`progress/R-S1_oracle3_model_1_graph.json`).
   For cs4 I found no extraction on the tree to check. This is fork code, in no fix
   session's list.

I built none of these: the advising session's order was to build nothing without its word.

The advising session's decision (third round): no change now. `coupling_normalizer.py` is a
file of the frozen engine (it changes only on Haochen's word), and in all six quick-test
builds the coupler folded the whole overhead and the reboiler, so no set needs it today.
The two findings (a valve on the reflux leg; a condenser or reboiler whose extracted name
lacks the coupler's word) stay as known limits for the paper.

### The sets' product labels (task 2, reason 1, for all eight)

`match_stream` (the product, and the feeds in FIX-LOOP's `case.py`) takes the sheet's label
as the build's stream key, as `S<label>`, or as a stream name equal after normalizing.
`ANSWERS_FORMAT.md` allows as a label "a name the source sheet gives where the drawing
prints none". The code cannot resolve such a name, because the fork names those streams
itself:

| Set | Product label | On the drawing | Expected match |
|---|---|---|---|
| NT1 | a role word | no (the drawing prints one stream label only, at the feed) | only if the fork names the stream with that exact word |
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

Since then, the sheets of NT5 and NT6 name the printed stream numbers. Both match by key
on the quick-test builds (`S<number>`), and the trace reaches the distillate. NT6's quick
test of 17:02 UTC still had the product's printed name, which is not equal to the fork's
stream name (the printed name with a word added), so it stopped at `untraced_product`.

## Proposal (fourth round; no order, nothing built): the public record names the last frame of our own code

The case (the advising session's quick test at the third integration): stage d0 ended with
exit 8 because HYSYS failed while the case file was opened (a remote procedure call that
failed). The traceback runs through our open of the case (`sketch2sim/optim/hysys/session.py`,
`HysysSession.open`) into `win32com`'s dispatch code in the virtual environment's
`site-packages`, and ends in the COM layer's generated stub, a frame whose "file" is a
pseudo name in angle brackets, at line 2. `tools/sprint/run_case.py`,
`error_class_and_code`, takes the last `File "...", line N` of the text, and `_relative`
gives a path outside `REPO` as its bare name. So the record names the stub, with its line
2, and no file of the repository.

The rule, small and general (in `run_case.py`, which is not one of my files):

1. Of the frames of the last traceback, take the last one that is our own code.
2. A frame is our own code when its path resolves to an existing `.py` file under `REPO`,
   and no part of its path relative to `REPO` is `site-packages` or begins with a dot.
   The dot rule matters because `.venv` lies under `REPO` in the main checkout. The file
   test leaves out pseudo files such as the stub or `<string>`.
3. When no frame of that traceback is our own (an error wholly inside a library), keep
   today's choice: the last frame.

"The last traceback" is the last log line (or the last block of the child's error output)
that holds frames, from its last `Traceback (most recent call last):` on. Frames of an
earlier event never count: one of them might be ours while the final error is not. The
helper is a few lines (`_own(path)`), used where `frames[-1]` is taken today. Every record
whose last frame is already ours stays as it is: the raise of a `CompletionError`, the
raise of `FoldFailed` in `make_fold`, and every stand-in test of
`test_fix_d0d_error_place.py`.

A limit: `error_record` and `traceback_text` keep the last 2000 characters of a traceback.
If a long chain of library frames pushes our frame out of those characters, the rule finds
no frame of ours, and today's choice stands.

Not proposed: making stage d0 log one extra line that `run_case`'s pattern would take as
the last frame. That would bend every event's form to one tool's regular expression, and
the place is that tool's choice.

The test idea (stand-ins, no HYSYS, no COM). Each test hands `error_class_and_code` a log
text or an error output built in the test:

- A traceback whose frames are an own file at a known line (a module of `sketch2sim`
  that exists), then a file under a `site-packages` folder, then a stub frame
  `<COMObject Open>` at line 2. The place is the own file and its line.
- The same with the library frame under `REPO/.venv/Lib/site-packages`. Still the own
  frame.
- A traceback with no own frame. The last frame, as today.
- Two logged tracebacks: an earlier event with an own frame, then a last event with no
  own frame. The last event's last frame, not the earlier own frame.
- A chained traceback (`During handling of the above exception ...`) whose last block
  holds an own frame. That frame.
- The tests of `test_fix_d0d_error_place.py` stay as they are, green.
