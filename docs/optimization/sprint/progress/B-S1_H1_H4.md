# B-S1's helper session for H1 and H4 (machine B)

A helper session of B-S1 on machine B. It takes H1 and H4 of `B-S1.md`, section "Tasks a second or third session on machine B could take, with their interfaces". It works in B-S1's folder `C:\work\Sketch2Simulation_FYR_fork` on `sprint/b-s1-spec-loop`. It edits only its own files and this note, and commits them by path (rules 1 to 8 of that section). It makes no model call, sets no model variable (amendment 16) and starts no HYSYS.

## Questions for B-S1

None for H1.

## State (16:08 UTC, Wed 2 Dec)

- H1: done (row H1 below).
- Next action: H4, the adapter for R-S1's step calls (`sketch2sim/optim/spec_loop/step_calls.py`, `tests/optim/test_spec_loop_step_calls.py`). Due before the first whole-cs4 run (Fri 20:00).
- Waits on: nobody.

## Done

| Piece | What | Tests | Commit |
|---|---|---|---|
| H1 | **The case-free extract of the verified call list.** `sketch2sim/optim/spec_loop/verified_calls.py`, as H1's interface says: `COLUMNS`, `PATH`, `rows(registry=None)`, `render(rows)`, `check(path=PATH, registry=None)`, and the command `python -m sketch2sim.optim.spec_loop.verified_calls write` or `check` (exit 0 when written or equal, else 1 with each difference printed; `--path` names another file). `sketch2sim/optim/spec_loop/verified_calls.csv` was written by that command. It has 508 rows from the 707 registry entries at `767e28b`: 315 verified, 74 negative, 119 tlb. Sorting is plain tuple order (kind, member, access, status). `check` reads the file as UTF-8 and compares it exactly with `render(rows(registry))`, LF line ends included (`.gitattributes` keeps LF on checkout). It names each lacking or extra line, CR line ends, a byte order mark, a missing last line end, or a reordered or repeated line. **For B-S1:** from this commit on, every registry edit (H2's entries too) needs `... verified_calls write` and the new CSV in the same commit. Otherwise `test_the_shipped_csv_is_current` fails. The file keeps all three statuses, as the interface says. If `builder.md` should carry only the verified rows, filter them when the prompt is built. | `tests/optim/test_spec_loop_verified_calls.py`, 10 tests. Each failed first against a stub module (9 failed, 1 skipped). The 10th also failed first when pointed at a scratch copy of P-S1's token list. The tests cover: the shipped CSV passes `check` and equals the rendering; one row per distinct entry; a stand-in registry's ids, conditions, results, probes and sections appear nowhere in the rows; two statuses of one member give two rows, one status one row; sorting; the header, LF ends and quoting; `check` names each difference; the command's exit codes; no name of task 5 (j)'s four classes in the file (the case's name, unit tags, component names, run ids; component names matched anywhere, so `<Component>Value` is caught), and no number standing alone. The 10th test checks P-S1's audit list `tools/paper/no_cs4_tokens.txt` (name, path, hash-only and species tokens, by the audit's boundary rule) where the tree holds it. It skips on this branch. Run by hand against the list at `sprint/int-gen-1` `0172814`, it passed (0 hits). Then `pytest tests/optim -k "spec_loop or hysys_com_facts or fake_hysys or crop_oracle2 or compare_oracle2"`: 492 passed, 1 skipped. `ruff check` and `ruff format --check` are clean on the two Python files. | this commit |
