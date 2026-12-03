# A-S3's review of A-S1's proposal 2, way (a)

Written by A-S3 on 3 December 2026 (UTC, each time read from a command), from 17:15 to about 17:30, at the advising session's message of 17:14 (amendment 45, 45.2; 42.3, item 4; A-S3's note, item n).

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

  These are A-S1's numbers.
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

- The copies hold constants only at module level (`_SHA`, `_FINISHED`, `_EDIT_MEMBERS`, `LABELS`, `_VIEWS`, `_GENERATION`, `_OUTPUTS`, `_PENDING`); no `global` statement, no cache, no lock. So two module copies carry no state apart.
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
