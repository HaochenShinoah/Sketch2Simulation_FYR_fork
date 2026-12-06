# FIX-D0D progress note

## RESUME

- Stream: FIX-D0D, a build session of Sunday 6 December 2026 on machine A, started by the
  advising session. Folder: `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\fix-d0d-974ee2`
  (a worktree), branch `sprint/fix-d0d`, cut from the ruled commit `9a0297f`.
- Files: `sketch2sim/optim/spec_loop/d0_driver.py`, `reflux_fold.py`, `__main__.py`, and
  their tests (`tests/optim/test_fix_d0d_*.py` new).
- DONE: task 1 (the place of a raise in stage d0): `898a0c1` (tests, failing at `9a0297f`
  for the fault alone: 11 failed, 1 passed), `6c17360` (the change).
- NEXT: task 2 (the named stop `untraced_product`), then task 3 (the forms of a drawn reflux
  return that the fold takes or stops).
- Tests at `6c17360`: every `tests/optim/test_spec_loop_*.py` and the new file in one
  process: 1255 passed, 1 skipped. The whole of `tests/optim` is owed once at the last commit.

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
