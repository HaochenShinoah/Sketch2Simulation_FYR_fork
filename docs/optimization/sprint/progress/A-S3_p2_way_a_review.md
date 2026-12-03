# A-S3's review of A-S1's proposal 2, way (a)

Written by A-S3 on 3 December 2026 (UTC, each time read from a command), from 17:15 to about 17:30, with an addendum at about 17:35 on A-S1's four points for A-S3 (its review file at `c1147bc`), at the advising session's message of 17:14 (amendment 45, 45.2; 42.3, item 4; A-S3's note, item n).

**NO BLOCKER. No should-fix. Two nits, both optional (below).**

## What was read, and how

- The code under review is on A-S1's local branch `sprint/a-s1-p2-local`, at `81d3226`, in the shared repository. A-S3 read it with `git show` and `git diff` and changed nothing there. Proposal 2 alone is `git diff 6f18e4e 81d3226`, 7 files:
  - `sketch2sim/optim/chain_report.py` (new, 2231 lines);
  - `sketch2sim/optim/run_search.py`;
  - `tools/bench/run_search_strict.py`;
  - four test files.
- The 13 local commits `4340473..81d3226` are proposal 1's 2, the guards' 5 and proposal 2's 6. The guards' five commits carry the same code as the five that A-S3 reviewed this afternoon (`0affbe7` to `3ca9894`): each pair has the same `git patch-id` over `sketch2sim`, `tools` and `tests`.
- A-S1's own account is its note at `ef16f7f`, section "Proposal 2, way (a)".
- Not read: the files in the shared notes folder of the session group. `RULES.md`, section 3, rule 15 bars a build session from the advising session's folders, and A-S3's note counts that folder as one of them. The same commits were read from git instead.
- The trees, in A-S3's scratch folder:
  - the tip: an export of the build `2ee713c`, with A-S1's 12 changed files at `81d3226` laid over it;
  - the before tree: the same export, with A-S1's 10 changed files at `6f18e4e` (proposal 1 and the guards, without proposal 2) laid over it.
  - Each laid file is equal at `2ee713c` and at `4340473`, so no other stream's change is lost.
- The runs: pytest and the stand-in only, each in a fresh process, from 17:18:23 to 17:26:30. No HYSYS started and no marker stood. Each script refused to start while a marker stood.

## The advising session's five points

**1. No line of `pareto_run.py` or `nominal_report.py` is taken out or changed.** HOLDS.
- `git diff 6f18e4e 81d3226` over the two files prints nothing.
- Over all 13 commits, `nominal_report.py` is unchanged, and `pareto_run.py` gains only guard (ii)'s 8 lines. Those 8 lines are their own commit (`017d545`, the same patch as the reviewed `192474a`), as 45.2 asks.

**2. The chain report's four names are copied, not moved, and the copies are held equal.** HOLDS.
- The four originals (`CHAIN_LEFT_OUT`, `chain_basis_section`, `_removals_section` and `write_chain_report`) stay in `nominal_report.py`. Nothing calls them now.
- A-S3's own comparison, written without reading A-S1's test (`p2_ast_equal.py`; `ast` only, no import), checked the chain module's top-level names against `pareto_run.py` and `nominal_report.py`:
  - 62 of the 63 names are equal by `ast.dump`;
  - the 63rd, `finish_nominal_search`, differs only by the original's F2 part after `if not bench_report:`. That is the cut as A-S1's note describes it.
  - The chain module's other top-level statements are its docstring, its imports and the two strings that document two copied constants.
- Is A-S1's `ast` test strict enough? YES. A-S3 changed one file at a time in its tip tree, ran the test's two `ast` tests (`-k "equals_its_original or holds_the_copies"`) and restored the file. Script `p2_mutate.py`, 17:18:23 to 17:18:50; 10 of 10 as expected:

  | Change | Result |
  |---|---|
  | none | 2 passed |
  | copy: a string in `_num`'s body | fails (ast) |
  | copy: `_table`'s default `empty=` | fails (ast) |
  | copy: `_pin`'s default `optional=False` to `True` | fails (ast) |
  | copy: `_hash_or_none` removed (a missing name) | both fail |
  | copy: a name added on the copy's side only | fails (the module holds the copies only) |
  | copy: a comment line added inside `_num` (`ast` equal, text not) | fails (the text check) |
  | original: the same string changed in `nominal_report._num` | fails (ast) |
  | original: a name added on the original's side, reached by nothing | 2 passed (correct: nothing to copy) |
  | original: `pareto_run._pin`'s default, inside F1's part | fails (ast) |

  - A name added on the original's side that a copied original does reach changes that original's body, so the first test fails on it.
  - The third test holds each imported name to the very object its original uses. The fourth runs both copies on one stand-in search and compares the files byte for byte.
  - Its one limit is nit 2 below.

**3. The bench module `tools/bench/run_search_strict.py`: does a bench run give the same report, and is the one changed line inside the condition?**
- The change is (a) to (d) of A-S1's note, as named there before it was rebuilt:
  - a docstring paragraph;
  - one import, `from sketch2sim.optim import pareto_run`, after `metrics_engine`'s import, so the costing is still registered first;
  - `launcher.setdefault("finish_bench", pareto_run.finish_nominal_search)` in `run()`;
  - in `main()`, the keyword `finish_bench=pareto_run.finish_nominal_search` added to the existing call of `run_search.main`.
  - No line is removed. That last call is the one existing line that changes.
- THE SAME REPORT: YES, as far as a run without HYSYS can show it. A-S3 ran A-S1's stand-in driver `tests.optim.a_s1_fresh_run`, way `bench-module`, once on the before tree and once on the tip, into the same folder (`p2_compare.py`, 17:26:19 to 17:26:30).
  - The driver takes a flat bench base with F2's two hand-written files through the bench module to F2's bench report, on the fake backend: no HYSYS, no model call. It follows the bench module's path through step 9 to F2. A real bench run on HYSYS was not made for the review.
  - Both runs: exit 0, the report written, one session, the costing registered after the set-up and at the end, and the same search folder, so the same search identity.
  - Each run wrote 52 files. Their names are the same once the run's hash in two names is replaced.
  - 38 files are equal byte for byte, and 2 more once the run ids are replaced (the evaluations and F2's sources record).
  - F2's 5 report files (`report.md`, `basis_sheet.md`, `pareto_front.json`, `plots/fronts.html` and `report_evidence/nominal_report.json`) are equal once the run ids and the 64-character hashes are replaced. The hashes that differ are the verification's digest and the F1 front's: digests over records that hold the run's ids. The presentation settings' hash is the same.
  - The run's own records (the manifest, the two settings records, the paper ledger and its summary) differ only in run ids, hashes, times and wall times. The two workbooks differ only in their document properties' times.
  - No file differs in any other way.
- By the code, a bench base's step 9 calls the same function object as before, `pareto_run.finish_nominal_search`, with the same arguments (`search_dir, run_id=..., [evaluator=...,] bench_report=True`). Before, the launcher imported it itself at step 9; now the bench module hands it over. Neither bench file changed.
  - The bench module now imports `pareto_run`, and with it `nominal_report`, at its own import rather than at step 9.
  - Neither import registers anything: `pareto_run` imports `scenario_run` only in its `main()` (guard (ii)), and `nominal_report` imports `scenario_evidence` and `scenario_run` only inside functions.
  - The costing is registered by `metrics_engine`'s import, the line before, as before. So the search identity's label is the same.
  - `test_a_bench_run_through_the_bench_module_keeps_one_label_to_f2`, a fresh interpreter through the bench module to F2, passes at the tip.
- THE CHANGED LINE: A-S3 takes it as INSIDE the condition.
  - It adds one keyword to the one call, removes nothing, and leaves every bench command with the same order of refusals and the same call into the launcher, plus the hook that the launcher now needs.
  - A form that keeps every existing line as it is would need a dead second `return` line, or a registration in the launcher's module at the bench module's import. The registration is the import-time pattern behind the label fault of 38.2. Both are worse than the keyword.
  - If "additive only" is read to the letter: `RULES.md`, section 4, names the one line that A-S1 may replace in `pareto_run.py` (the import of `m2_invocation`) as an exception. That reading is the advising session's to rule. A-S3 asks for no change.

**4. A chain run reaches no bench module: how was the audit run, and on which tree?**
- A-S1's way, from its note: `tools/paper/audit_no_cs4.py --root <tree>`, on exports of `2ee713c` with its files laid over. This is the tree part of the audit, from the audit's entry points, by `ast` (standard library only; it imports no module of the chain).
- A-S3 ran each tree's own audit the same way, on its own exports (`--root <tree> --out <file>`):

  | Tree | Exit | Hits | Modules | Allowances | Bench modules reached |
  |---|---|---|---|---|---|
  | tip | 0 | 0 (0 import, 0 string) | 119 | 30 (4 hash only, 26 the audit's own name) | `chain_report` only; none of `nominal_report`, `pareto_run`, `scenario_run` |
  | `2ee713c` alone | 1 | 16 (6 import, 10 string) | 123 | 30 | all three |

  These are A-S1's numbers. Its review file at `c1147bc` (committed at the advising session's request; read from git at 17:31) gives the same account of both rounds: P-S1's tool with `--root`, on exports of `2ee713c` with one local commit's files laid over, each laid file first checked equal at `2ee713c` and at `4340473`.
- By file (A-S1's round 1, and A-S3's audit of its before tree, 17:31:48 to 17:31:56):
  - at `2ee713c`, the 16 hits are 15 in `nominal_report.py` (6 import, 9 string) and 1 string in `plain_base.py`;
  - on the before tree (proposal 1 and the guards), they are the same 15 and guard (ii)'s import of `scenario_run` inside `pareto_run.main()`, known under A-S3's item k. Proposal 1 removes `plain_base.py`'s hit.
  - So the tip's 0 needs proposal 1 and proposal 2 together. Proposal 2 clears the before tree's 16, because the chain no longer reaches either bench file.
- A-S3's own reach check (`p2_reach.py`) follows every import, also inside functions, so it over-reaches on purpose. At the tip, from `sketch2sim.optim.run_search`, it reaches 67 modules and none of `nominal_report`, `pareto_run`, `scenario_run`, `scenario_evidence` or `metrics_engine`; at `2ee713c` it reaches 91, all five among them. From the bench module it reaches both bench modules through its new import.
- No code outside the tests starts the launcher on a bench base without the bench module:
  - `acceptance.py` and `tools/bench/acceptance_bench.py` take only the launcher's helpers (`fork_root`, `default_protected`, `LightGate`);
  - `tools/sprint/run_case.py` starts the launcher on its run folder's base, made by the chain.
- What the tree part does not cover: a run of record's audit also reads the paths in the run's own records (`--run-folder`). That part depends on the run, not on this code.

**5. A bench base started without the hook; a hook that cannot be called, or that returns None.** The product code is right.
- Step 1 (`run_search.py`, line 1724 at `81d3226`) refuses a bench base whose `finish_bench` is None or cannot be called: exit 2, with `BENCH_HOOK_REFUSAL`, which names the bench module.
  - The refusal comes right after guard (i), so before the drill check, the run name, the settings, A1, any write and any HYSYS, at every arm and in a dry run.
  - Without a registered costing, guard (i) refuses first, as before.
  - A base made by the chain never meets either check and never uses the hook.
  - Test `test_a_bench_base_without_f1_and_f2_from_the_bench_module_is_refused_before_hysys` covers None and a string, at three arms and modes: no session, no run folder.
- A hook that returns None: step 9 calls `_require_outcome`, whose `ValueError(F1_NO_OUTCOME)` is F1's failure: exit 9, the search stored, the reason on the JSON line and in the manifest. This holds at both calls, with and without the cold verification. In the cold verification the error is held as `f1_error` inside the error-exit guard, as F1's other `ValueError`s are, so the guard ends normally and the census follows. Test `test_f1_and_f2_of_a_bench_base_that_return_no_outcome_are_f1s_failure`, both cases.
- The one case left: nit 1.

## Further checks (no finding)

- The chain module binds 13 names at module level, the same 13 that A-S1 lists:
  - `_SHA`, `_FINISHED`, `_EDIT_MEMBERS`, `BENCH_REPORT_LEFT_OUT`, `LABELS`, `PLOT`, `_CHART_STYLE`;
  - `_FALLBACK_SCRIPT`, `_VIEWS`, `_GENERATION`, `_OUTPUTS`, `_PENDING`, `CHAIN_LEFT_OUT`.
- Four of them are of mutable types: the sets `_FINISHED` and `_OUTPUTS`, and the dicts `_EDIT_MEMBERS` and `LABELS`.
  - The module only reads them: membership tests, lookups and `.get`.
  - There is no store into them, no augmented assignment, no mutating call and no `global` statement (`p2_state.py`, `ast`).
  - So the two copies carry no state apart.
- Neither original binds a builtin name at module level, nor does the copy.
- The test that held the guards' fault, `test_pareto_run.py`, still passes whole.
- A-S3's own paths:
  - A-S3's files are untouched;
  - `test_a4_correction.py` alone passes whole at the tip (it reaches the launcher through `Case.run`, which now also hands over the hook);
  - the crash smoke's path (the bench module, a bench base, the random arm) passes step 1 with the bench module's hook and never calls F1, so it is unchanged. Tonight's rerun runs from the gate build, without proposal 2.
- The test files on the tip tree, each alone, in a fresh process (`p2_files.sh`):

  | File | Time | Result |
  |---|---|---|
  | `test_chain_report.py` | 17:19:28 to 17:19:36 | 4 passed |
  | `test_run_search_strict.py` | 17:19:36 to 17:20:04 | 7 passed |
  | `test_a4_correction.py` | 17:20:04 to 17:22:38 | 172 passed |
  | `test_pareto_run.py` | 17:22:39 to 17:23:40 | 24 passed |
  | `test_run_search.py` | 17:23:40 to 17:26:03 | 132 passed |

## A-S1's points for A-S3 (its review file at `c1147bc`; addendum of about 17:35)

**1. The F1 cut: is that the line, and does the original do anything after it, with `bench_report=False`, that the copy drops?** It is the line, and the copy drops nothing (`p2_cut.py`, `ast`, on the tip tree).
- In the original, `if not bench_report:` (`pareto_run.py`, lines 664 to 667) holds one statement: the return of the outcome with `BENCH_REPORT_LEFT_OUT`.
- It stands inside the outer `with ExitStack() as custody:` (lines 578 to 699), which is the function's last statement. No `try` or `finally` encloses it, and nothing follows the `with`.
- So with `bench_report=False`, the original returns there, and leaving the `with` closes the custody in the copy as in the original.
- Lines 668 to 699 (F2) run only with `bench_report=True`.
- Up to the cut, the two functions have the same outline, statement for statement. `_report_inputs` is among those statements.

**2. The stand-in reaches little of F1. Is the `ast` equality enough, or should a test with a calibrated stand-in be asked for?** Enough, in A-S3's view, so it asks for no such test.
- A copy runs as its original on every path, not only on the stand-in's, when four things hold. Each holds here:
  - The same code: `ast` and text equal (the first test, and the mutation table above).
  - The same names:
    - every free name is a copy, an import or a builtin (the second test);
    - each import is the very object the original uses (the third test);
    - no import of the module reaches a bench module, also inside a function (`p2_reach.py` and the audit).
  - The same state: the module-level names are only read ("Further checks").
  - No look at itself:
    - the module uses no `__name__`, `__module__`, `__qualname__`, `__class__`, `globals`, `eval`, `exec`, `sys`, `importlib`, `inspect` or `pickle`;
    - its `type(...)` calls only test values against `int` and `float`;
    - its one `getattr` reads a file attribute (`p2_state.py`).
- The one identity that differs is that of the four classes defined twice.
  - The launcher names none of them.
  - In both copies, `StoredRunError` and `ReportError` derive from `ValueError`, and the launcher catches them as `ValueError`.
- So the cold verification in the copy is the original's code with the original's objects.
- A calibrated stand-in would test F1 itself, not the copy. It would reach the copy's one known gap (nit 2, a shadowed builtin) only if that gap lay on its path. If A-S1 wants to spend more on this, nit 2's fix covers more than such a test.

**3. Is there a caller that starts a bench base some other way?** None in the tree of `2ee713c` (point 4 above).
- The bench module hands the hook over.
- `run_case.py` starts a chain base.
- `acceptance.py` and `acceptance_bench.py` use only the launcher's helpers.
- In the tests, `Case` and `bench_main` hand the hook over.
- A caller that started a bench base some other way would now be refused at step 1, before HYSYS.

**4. The module-level names.** A-S3 reads the same 13 as constants: none is written after its binding ("Further checks").
- `_PENDING` is the same file name in both copies.
- So a pending report left by either copy is the same file to every reader. The original's readers look for it (`nominal_report.py`, lines 2602, 2622 and 2707).

## Nits (optional; neither blocks)

1. A hook that can be called but does not take step 9's arguments is refused by nothing before HYSYS.
   - Example: a function without `bench_report`. It fails only at step 9, after the whole search, with a `TypeError`.
   - `run()`'s last handler then ends the run as an error exit: exit 5, `error exit: launcher: TypeError: ...`, written into the manifest. That is not F1's failure (exit 9).
   - No path of the tree hands such a hook: the bench module hands `pareto_run.finish_nominal_search`.
   - If wanted: step 1 could also bind the hook's signature to step 9's call (`inspect.signature(hook).bind(path, run_id="", evaluator=None, bench_report=True)`) and refuse it with `BENCH_HOOK_REFUSAL`.
2. `tests/optim/test_chain_report.py`, `_free` subtracts every builtin name.
   - So a module-level binding in an original that shadows a builtin used by a copy, such as a future `from math import pow`, would be held by neither the second test nor the third.
   - No such binding exists today: A-S3 checked the three files with `ast`.
   - If wanted: subtract a builtin only where the original module does not bind the name. A-S1's own reviewer noted a related limit of `_free` (a name bound in an inner scope counts as local for the whole function).

A-S1's own informational points stand as it wrote them. The manifest names no source of F1 and F2 for a bench base, but the recorded command names the bench module, so the source can be read from it. A caller that registers the costing and hands the hook itself can pass the bench module's refusals, as before.

## Re-read of A-S1's fixes of the two nits (about 17:49; the advising session's message of about 17:45)

Read from git: `git diff 81d3226 bf3cfee`, 3 files, in the commits `fe4dbef` (the tests, first), `e97f98d` (nit 1) and `bf3cfee` (nit 2). No test was run; the checks were `ast` scripts. A-S1's round 2 runs the tests.

**No blocker, no should-fix. Both nits are closed. One new nit, optional and for later.**

- Nit 1, CLOSED. Step 1 now binds the hook's signature to step 9's call: `(search_dir, run_id=..., bench_report=True)`, with `evaluator=` only with the cold verification. These are exactly step 9's two calls.
  - A signature that cannot be read or bound is refused with `BENCH_HOOK_REFUSAL`: exit 2, before any write and before HYSYS.
  - `pareto_run.finish_nominal_search` binds, and so does every hook that the tests hand over or patch in. `print` reaches only a stand-in launcher.
  - The new test covers four wrong hooks, at three arms and modes. It also runs a hook without the evaluator to exit 0, without the cold verification. By reading, it fails on `fe4dbef`, where step 1 checked only `callable`.
- Nit 2, CLOSED. A builtin's name now counts as the builtin only where the copy's original leaves it unbound at its top.
  - `_top_bound` collects imports, definitions and assignments, also inside an `if`, a `try`, a `with` or a loop, and the names of `global` statements.
  - By reading, the new test fails on `fe4dbef`'s rule, which subtracted every builtin: `pow` and `repr`, bound at the top of a stand-in original, went unreported.
  - Neither original binds a name at its top in a way `_top_bound` cannot see: no `match`, no star import, no walrus in a comprehension, a default or a decorator (`p2_cross.py`).
- Nit 3, optional, for later; no change is needed before the build.
  - `_unknown_uses` subtracts the copies of both originals from each copy's free names.
  - So suppose a copy from `pareto_run.py` came to use a name copied from `nominal_report.py`, while `pareto_run.py` binds that name to something else. No test would hold it.
  - Today no copy uses a name copied from the other original: 0 of 63, with 19 from `pareto_run.py` and 44 from `nominal_report.py` (`p2_cross.py`).
  - If wanted: subtract only the names copied from the same original, and those that the original itself imports from the other one. This can go with the cleanup of the dead originals.
- The advising session ruled at about 17:45 that the bench module's one changed line is inside the condition of 45.2, item 1 (point 3 above). Amendment 47 will carry the ruling.
