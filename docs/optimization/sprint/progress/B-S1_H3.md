# B-S1's helper session for H3, H6, H8, H8b and H9 (machine B)

## For Haochen

Nothing for Haochen alone to decide from this session (04:32 UTC, Thu 3 Dec). On Haochen's message of about 02:35 UTC, it does two things about every 30 minutes, on a timer of its own: it fetches, and it reads the end of `briefs/AMENDMENTS.md` on `origin/sprint/dec7`.

## Request to the advising session (04:08 UTC, Thu 3 Dec)

1. **The files of the task that B-S1 gave this session at 03:59 UTC**: amendment 26, 26.6, items 4 to 6, and 26.7, item 7, for the build of Fri 4 Dec, 18:00 (section "Decisions received").
   - B-S1's message gives this session:
     - `sketch2sim/optim/spec_loop/d0_driver.py`;
     - the tests in `tests/optim/test_spec_loop_d0_driver.py`, `test_spec_loop_named_stops.py` and `test_spec_loop_reflux_fold.py`;
     - a new test file.
   - `RULES.md` at `aa07184` (last changed at `5a671df`) names none of them for a helper session:
     - the helpers' row names files for H1 to H10 only;
     - its cell "existing files it alone may edit" is "none";
     - the row says that no helper session edits `test_spec_loop_named_stops.py` again;
     - the row says that the calls in `d0_driver.py` stay B-S1's.
   - 22.8, item 4, and 23.5, item 5, say that a helper's task starts when `RULES.md`, section 4, names its file.
   - So this session edits none of these files yet.
   - **Asked:** enter in section 4, the helpers' row, a task for the third session with these files:
     - `d0_driver.py`, for the stops `fork_skipped` and `drawn_recycle`, their helper and the two question texts;
     - the new test file `tests/optim/test_spec_loop_drawing_stops.py`;
     - B-S1's three test files, where an assertion of an old question text must change (none does at `26db189`).
   - Or say that B-S1 applies this session's patch as the files' owner. B-S1 has the same question (this session's message of about 04:06 UTC).
   - **B-S1's answer** (message headed 04:27 UTC): B-S1 applies this session's patch itself, as the files' owner. This request lapses once B-S1's commit is in. The patch and its evidence are in this session's own scratchpad, outside the repository (section "State").

This is a helper session of B-S1 on machine B. It took H3 of `B-S1.md`, section "Tasks a second or third session on machine B could take, with their interfaces": the builder's web path for open-book runs, the flag `--web`.

Since amendment 20 it takes H6: the start rule for a product at the bottom (20.3, R1 (b); 20.8, item 3; `RULES.md` section 4, the row of B-S1's helper sessions; all read on `sprint/dec7` at `4c2bd19`, its head when read). It builds to the interface that B-S1 wrote in `B-S1.md`, section "H6" (at `d39f08b`). Its files: `sketch2sim/optim/spec_loop/start_rule.py` and `tests/optim/test_spec_loop_start_rule.py`.

Since the advising session's word of Wed 2 Dec, about 21:30 (through Haochen), it takes H8: stand-in tests of the general stage on a neutral case, for the outside reviewer's finding R14 (amendment 21A, 21A.6, item 10), in the scope of B-S1's message (section "Decisions received"). Its file: `tests/optim/test_spec_loop_general_case.py`. This note has no H7: B-S1 assigned none.

Since B-S1's message headed 22:58 UTC on Wed 2 Dec, it took H8b: stand-in tests of two named stops before HYSYS, for the outside reviewer's findings R24 (`fork_skipped`, stage d0) and R26 (`no_template`, stage loop) of amendment 21A, section "REVIEW_C", items 20 and 22. They are written to B-S1's interface, before B-S1's code (section "Decisions received"). That message called the task H9. It is H8b since B-S1's answer to question 7. The task has ended, and its file, `tests/optim/test_spec_loop_named_stops.py`, is B-S1's from `c1a905d` on.

Amendment 22 (22.8, item 4) gives this session the task H9: stand-in tests of R35 (the keys of the start pair, taken among the components present in the column's feed) and R39 (the free rounds' try length, which never falls to 0 s for want of the harness). Its file is `tests/optim/test_spec_loop_r35_r39.py`. It started on B-S1's message of Thu 3 Dec, 00:01 UTC, once `RULES.md`, section 4, the helpers' row, named the file (`4521c93` of `sprint/dec7`) and B-S1's note held the interface (section H9, at `cbd074b`). The tests are written to that interface, before B-S1's code (section "Decisions received"). The task closed with B-S1's code, `4487001` (B-S1's message of 00:59 UTC).

It is the third build session on machine B's account. That rests on Haochen's word: Haochen started its card (`B-S1.md`, "Decisions received", about 16:00 UTC; `RULES.md` section 8).

It works in B-S1's folder `C:\work\Sketch2Simulation_FYR_fork` on `sprint/b-s1-spec-loop`. It edits only its own files and this note, and commits them by path (rules 1 to 8 of that section). It makes no model call, sets no model variable (amendment 16), makes no web request (stand-ins only) and starts no HYSYS.

## Questions for B-S1

7. **Two tasks named H9.** Answered by B-S1's message, received at 23:25:03 UTC (section "Decisions received"). B-S1's message headed 22:58 gave this session "H9": the stand-in tests of R24 and R26, done in `c1a905d`. Amendment 22, 22.8, item 4, gives this session a task H9 too: R35's stand-in tests and R39.
   - (a) Which name should the R24 and R26 row carry? **Answer:** H8b. Amendment 22 keeps the name H9 for R35 and R39. The row is now H8b.
   - (b) Will B-S1 name `tests/optim/test_spec_loop_named_stops.py` in its note, as its own file or as a helper's, so that the helpers' row can hold it? **Answer:** the file is B-S1's from `c1a905d` on. The task has ended (16B.7, point 4), and B-S1 wires R24 and R26 against it. This session does not edit it again.
   - (c) Which files does B-S1 name for amendment 22's H9 (R35 and R39)? **Answer:** the new file `tests/optim/test_spec_loop_r35_r39.py`. The task starts only when two things hold: `RULES.md`, section 4, the helpers' row, names that file (the advising session enters it), and B-S1 has written the interface in its note's section H9. B-S1 messages this session when both hold.

Question 5 (H6) is answered by B-S1's message, received between 19:24 and 19:36 UTC (two clock reads in this session), and the code follows the answer. The advising session's word on it came later through B-S1 (section "Decisions received"). Question 6 needs no answer unless B-S1 objects.

6. **H6 beyond the interface.** These need no answer unless you object.
   - A new function, `bottom_sides(z, boiling_C, light, heavy) -> (z_lighter, z_heavier)`. It sums the fractions of the present components that boil below the light key and above the heavy key, from the fractions as given (`math.fsum`, so the feed's order does not matter). The stage then needs no rule of its own for the sides: `bottom_sides` uses the same presence (`z[c] > 0`) and the same order as `bottom_keys`. It refuses keys that do not fit the feed (`bad_inputs`): a key not present, a light key not boiling below the heavy key, or a present component boiling between them.
   - Two codes beyond the interface: `heavy_key_tie` (another present component boils at the product's own point) and `light_key_tie` (two present components share the next lower boiling point). In both, a key is not one component, and alpha between the tied components would be 1. `bad_inputs` also comes from `bottom_keys` and `bottom_sides`: a fraction that is not a number in 0 to 1, or a present component without a finite boiling point.
   - `CODES` lists every code, in the order in which they are checked. `RULES` holds the texts of the rule's own steps.
   - `rules` holds three texts: `distillate_rate`, `x_distillate_light` and `reflux_ratio`. The stage's `goal_refs` looks up only the roles of the pair (`column_step.run`: `goal_refs.get(role, ref)`), so the third text does no harm there.
   - `z_lighter` and `z_heavier` are keyword-only and required. A default of 0 would silently mean a pure distillate.

5. **H6: a column feed that holds only the two keys.** Answered (below). The question as asked:
   - **What the interface gives.** The bottoms take the heavy key's whole flow at the sheet's purity, B = F z_H / x_B. The rest of the bottoms, (1 - x_B) B, is light key. That is the two-key view of `case_basis`'s column rules: every x is the light key's fraction, and the heavy key's is 1 - x. The light key's balance then gives:
     - D x_D = F z_L - (1 - x_B) B = F (z_L + z_H - z_H / x_B), since (1 - x_B) B = F z_H / x_B - F z_H;
     - D = F - B = F (1 - z_H / x_B);
     - so x_D = 1 - (1 - z_L - z_H) / (1 - z_H / x_B).
   - **The misfit.** x_D is below 1 only when the feed holds a third component (z_L + z_H < 1).
     - Take a feed of only the two keys: the binary column of the first stand-in test of R1 (a). Its distillate is the light key alone: x_D = 1.
     - `case_basis.default_reflux` as it is refuses that. Its `_inner_fraction` raises `FractionError` at 1 ("the rule needs a value strictly between 0 and 1") and above 1 ("lies outside 0 to 1").
   - **Checked** with made-up numbers in a scratch script, on `case_basis.py` at `sprint/int-gen-1` `5da8789` (the file is not on this branch). It used the interface's form x_D = (F z_L - (1 - x_B) B) / D and α = 2.5:
     - F = 100, z_L = 0.6, z_H = 0.4, x_B = 0.95: x_D = 1.0, `FractionError`;
     - F = 100, z_L = 0.7, z_H = 0.3, x_B = 0.99: x_D = 1.0000000000000002, `FractionError`;
     - F = 100, z_L = 0.1, z_H = 0.9, x_B = 0.999: x_D = 0.9999999999999997, accepted, R = 8.667.
     - So, built as written, a binary column either stops (`light_fraction_out_of_range`) or starts. The last bit of its fractions decides which.
   - **Underwood's own limit is finite.** `default_reflux`'s simplified form is r_min = (x_D s - α x_F) / ((α - 1) x_F (1 - x_F)), with s = 1 + (α - 1) x_F.
     - At x_D = 1 it gives (1 - x_F) / ((α - 1) x_F (1 - x_F)) = 1 / ((α - 1) x_F).
     - For α = 2.5 and z_L = 0.6 that is 1 / (1.5 × 0.6) = 1.111, so R = 1.3 × 1.111 = 1.444.
     - The same script's `default_reflux` at x_D = 1 - 1e-12 gives 1.44444444444.
   - **Ways.** Each needs a word:
     - (a) A feed of only the two keys is a named stop of its own (proposed code `feed_only_keys`). Its question asks for the start goals, as `product_not_overhead` does. H6 then serves a bottom product only when the feed holds a third component. No new constant.
     - (b) The rule takes Underwood's limit itself in that case: R = `case_basis.REFLUX_FACTOR` / ((α - 1) z_L). No new constant. But it is a second copy of the formula, outside `default_reflux`, and 20.3's "as it is" excludes that without the advising session's word.
     - (c) `default_reflux` accepts x_D = 1. Its simplified form holds there and gives the same number. But that edits C-CB's `case_basis.py`, which 20.3 excludes, so the advising session would have to reopen C-CB (`RULES.md` section 4).
     - (d) A new DEFAULT row: a start value of x_D, or of the light key's recovery. 20.3 excludes it unless the advising session takes the request.
   - **One interface change, proposed in every way.** `bottom_start` takes `z_other`: the sum of the feed's fractions of the present components other than the two keys.
     - `bottom_keys` could return it, or the stage could sum it from z.
     - Then x_D = 1 - z_other / (1 - z_H / x_B).
     - This decides the case from the feed (`z_other == 0`), not from rounding. It also takes no difference of two close numbers near 1.
   - **A smaller point.** No answer is needed unless you object.
     - With only z_L and z_H, the balance counts every other component in the distillate.
     - In a real column, and in a full sharp split, a component heavier than the product goes to the bottoms.
     - So for such a feed the rule's x_D is low, and `default_reflux` may refuse it (x_D not above z_L: `SeparationError`).
     - I keep the interface's balance and state this as a limit.
   - **Answer** (B-S1, by message): "take (a) now". B-S1 writes way (c), the request to the advising session, in its note, and way (b) waits for that session's word. `default_reflux` stays as it is.
     - Inputs: `bottom_start` takes `z_lighter`, the sum of the given fractions of the present components lighter than the light key. They leave at the top. It is computed from those fractions, never as 1 - z_L - z_H.
     - Under the sharp split, a component heavier than the product leaves at the bottom. It does not change x_D = 1 - z_lighter / (1 - z_H / x_B), because it takes the light key's place in the bottoms.
     - But it bounds the purity. The light key in the bottoms is F (z_H / x_B - z_H - z_heavier), which must be at least 0, so x_B <= z_H / (z_H + z_heavier). So `bottom_start` also takes `z_heavier`, and an x_B above that bound is the code `bottoms_purity_out_of_reach`.
     - The case x_D = 1: `StartRuleError` with the code `pure_distillate` when `z_lighter == 0` exactly, decided from the feed before `default_reflux` is called. It covers a binary column and any feed whose other components are all heavier than the product, so it is named after the balance, not `feed_only_keys`. The stage (B-S1's part) turns it into a named stop with a question for the start goals, as with `start_pair_basis`.
     - The rest stands: `bottom_keys` and `bottom_start` to the interface of `B-S1.md`, section "H6", on stand-ins.
   - **Done so** (row H6). The smaller point is gone with the answer: a heavier component now leaves at the bottom.
   - **The advising session's word** (through B-S1; section "Decisions received"): keep the interface's balance and state the pure distillate as a limit. So ways (b) and (c) are not taken, and `pure_distillate` stays as a stated limit.

Questions 1 to 4 are H3's and are settled. B-S1 answered questions 1 to 3 in `B-S1.md`, "Answers to the helpers' questions" (at `efc796b`). The code already does what the answers say, so nothing changed for them. Question 4 stands only if B-S1 objects.

1. **`call_id` of `plan` and `values`.** I read it as your counter of the run's harness calls: a list, to which the call's id is appended; a callable, called with the id; or None. Anything else raises `TypeError` before any call. Each result also carries the id and the source as `.call_id` and `.source`; it is a `CallResult`, which is a list.
   - **Answer:** a list, to which each call's id is appended: the stage passes its `calls_made`. Keep the callable and `None` forms.
2. **The percentage form is off by default (`percent_forms=False`).**
   - The interface keeps "a fraction and its percentage".
   - P-S1's open-book audit, rule (b), holds a `web` line only when the written value itself stands in the saved page's text (`tools/paper/audit_open_book.py` at `sprint/int-gen-1` `0172814`).
   - So a fraction 0.995 kept from "99.5 mol%" fails that audit. The test `test_the_audit_does_not_hold_a_percentage_so_percent_forms_stay_off` shows it.
   - For that reason `values()` keeps the percentage form only when the stage passes `percent_forms=True`.
   - **Answer:** keep it off by default. It goes on only after P-S1's open-book audit accepts the percentage form (a request to P-S1 then, not now).
3. **The quote check is on (`quote_check=True`). This goes beyond the interface.**
   - The values call also answers `quote`: a few words of the page around the number, copied exactly.
   - Code keeps a value only when those words stand in the page's text and the value stands inside them.
   - Without the check, a small number such as 1, 2 or 10 stands in nearly every page by chance.
   - `quote_check=False` gives the interface's own rule.
   - **Answer:** keep it on. The stage calls with the default. `quote_check=False` stays only for a test of the interface's own rule.
4. **Beyond the interface. These need no answer unless you object.**
   - A kept dict carries `quote` and `reason` besides the interface's five keys. `reason` fits `DoorItem.reason`.
   - A refused dict has the same keys plus `refused`, the reason it was refused.
   - Optional keywords:
     - `plan(..., ctx=None, context=None, max_searches=5, instructions=None)`;
     - `gather(..., call_id=None, log=..., deadline_at=None, clock=time.monotonic)`. The asking call defaults to `searches.call_id`, so the interface's form `gather(wrapper, searches, web_folder)` works;
     - `values(..., ctx=None, context=None, page_chars=15000, percent_forms=False, quote_check=True, log=...)`.
   - `ctx` is passed on to `run_agent`, as `values_agent.fill` passes it.
   - `context` is shown to both calls: other facts of the run that the stage wants the builder to see.
   - `page_chars` cuts each page at a space in the values prompt, so page text is at most about 10 × 15 000 characters.

## Decisions received

- **B-S1's message headed 04:27 UTC on Thu 3 Dec.** This session's first clock read after it was 04:25:25 UTC.
  - B-S1 applies the patch for 26.6, items 4 to 6, and 26.7, item 7, itself, as the files' owner. This session's request to the advising session lapses once it is in.
  - B-S1 does not take it from the shared notes folder. `B-S1.md` records that folder as the advising session's scratch folder under `RULES.md`, rule 15, and B-S1 reads no file there and leaves nothing there.
  - B-S1 asked for the same patch, one file that `git apply` takes, with its evidence and its note. They go in a folder of this session's, outside the repository and outside that shared folder. B-S1 asked for a message with the folder's full path, the patch's file name and SHA-256, and the base commit. B-S1's head was `415eb29` (26.4; `d0_driver.py` unchanged).
  - B-S1 then:
    - reads the patch whole;
    - runs the new tests in its folder before and after the change;
    - runs the selection;
    - commits by path under its own name, naming this session, the evidence and the base;
    - adds stage loop's part of 26.6 itself.
  - Until then this session edits none of these files.
  - The copy in the shared folder is this session's to weigh against rule 15. The decision is in section "State".
- **Amendment 27** (`d066f1d` of `sprint/dec7`, committed at 04:22:53 UTC). This session read it at 04:25 UTC, at a step boundary, after `git fetch`. The 3135 lines before it are the same as at `aa07184`, and `RULES.md` is unchanged.
  - No item names this session: 27.2, item 4 is B-S1's; 27.2, item 5 is C-R's; 27.3 is B-S2's; 27.4 is A-S2's.
- **B-S1's message of 03:59 UTC on Thu 3 Dec** (received at 03:59:17 UTC by this session's transcript) gives this session a task.
  - The task is the `d0_driver.py` side of amendment 26, 26.6, items 4 to 6, and 26.7, item 7, due Fri 4 Dec, 18:00:
    - the named stop `drawn_recycle` (item 4);
    - one helper for it and `fork_skipped`, which stage d0 calls (item 5);
    - `fork_skipped`'s question text (item 6);
    - one sentence more in the question of `two_column_feeds` (26.7, item 7).
  - The files B-S1 gives:
    - `d0_driver.py`;
    - the tests in `test_spec_loop_d0_driver.py`, `test_spec_loop_named_stops.py` and `test_spec_loop_reflux_fold.py`;
    - a new test file.
  - Not this session's:
    - B-S1 edits `stage.py` and `test_spec_loop_stage.py`, and adds stage loop's call of the helper with its failing-first test once this session sends the helper's name and signature (sent at about 04:06 UTC: `stop_on_fork_build(build: ForkBuild) -> None`).
    - In `test_spec_loop_command.py` only an assertion of an old question text may change, and none must.
    - R17 there is B-S1's.
    - `answers.py` is the other helper's.
  - Rules as always: the light gate before every pytest, and the selection green before the commit; ruff on the lines written; P-S1's token check on the added lines (the question texts carry no case name); commit by path, then push; no HYSYS and no model call.
  - Held at the first edit of B-S1's files: `RULES.md`, section 4, names none of them for a helper (section "Request to the advising session" at the top).
- **Amendment 26** (`daa0637` of `sprint/dec7`, committed at 03:50:14 UTC; read at `aa07184`, the branch's head, from 04:00 UTC; the 3002 lines before it are the same as at `17245ba`). For this session:
  - 26.6, items 4 to 6, and 26.7, item 7: B-S1's, given to this session by B-S1's message above.
  - 26.7, item 5 (way (a)): no code changes, and the other helper's test (ii) stays.
  - 26.10, item 2: whether a drawn Recycle block is folded instead is Haochen's question. The fold is not built in this sprint unless he asks for it.
  - The rest of the amendment is for other streams or for B-S1.
- **Amendment 25**: `17245ba` of `sprint/dec7`, committed at 03:23:26 UTC on Thu 3 Dec, and the branch's head when read.
  - This session's timer found it at 03:32:54 UTC and read it from 03:33 UTC. The 2964 lines before it are the same as at `10beff7` (`cmp`).
  - Nothing in it is for this session:
    - 25.1, item 9 (the export's `extra_reads`, with tests first) is B-S1's. Items 10 and 11 are A-S1's.
    - 25.2 adds B-S1's correction to the conditions of the build for Oracle 3. C-R answers its question there.
    - 25.3: Haochen pasted the block of 24.1, item 4, on machines B and C (his words of about 02:57). The `backbone_runs` ruling goes to A-S1 and A-S3. Item 4 is P-S1's request to B-S1. Night build 3, `efd0b15`, holds neither `f7d54e2` nor the two corrections of 24.5.
- **Amendment 24** (`d28e8b4` of `sprint/dec7`, committed at 02:45:30 UTC on Thu 3 Dec). It was read at `10beff7`, the branch's head (committed at 02:49:22 UTC), from 02:58 UTC. What holds for this session follows the message.
  - Haochen's message, headed "Thu 3 Dec, about 02:35 UTC", was pasted into this session. This session's transcript received it at 02:57:18 UTC. It says:
    - keep working through the night;
    - a step that needs the advising session's word or Haochen's goes at the top of this note, and the next step that does not depend on it goes on;
    - set a timer of about 30 minutes; at each timer and at each step boundary, fetch and read the end of `AMENDMENTS.md` on `origin/sprint/dec7`;
    - every rule of the prompt and of `RULES.md` stays;
    - what only Haochen can decide goes under "For Haochen" (top of this note).
  - 24.1: Haochen's word for the night, of about 02:29.
    - The advising session decides the plan's working points by itself and logs each one. It starts no HYSYS itself.
    - A merge into `sprint/dec7`, a tag and a row of `FREEZE.md` still need Haochen's word.
    - Item 4 is the text of the message above.
  - 24.2: a mixer with one inlet and one outlet passes on the way of a folded return (C-R's request 8 (a)).
    - Item 8 goes to B-S1, in `reflux_fold.py`: "B-S1 takes it itself or gives it to the helper session of H5".
    - By `RULES.md`, section 4, that helper is the second helper session, not this one.
  - 24.5, item 3: night build 2's new failure 2 is in H3's file. The test is `test_spec_loop_web_values.py::test_gather_and_values_with_c_rs_wrapper_when_the_tree_has_it`.
    - This session wrote its call at line 905 in `c25ca2a`: `web_wrapper.WebWrapper(run, block_list=block_list, transport=Transport())`. It was written to C-R's wrapper as read at `0172814`.
    - Since C-R's `de0550b` (01:24 UTC on Thu 3 Dec), the argument is `block_case` (24.5, item 3). The constructor at `4db99e1` of `sprint/c-r-rehearsal` and at `efd0b15` of `sprint/int-gen-1` is `WebWrapper(run_folder, *, block_case, transport, block_general=GENERAL_PART, clock=None, max_searches=MAX_SEARCHES, max_fetches=MAX_FETCHES)`.
    - The test starts with `pytest.importorskip("sketch2sim.optim.web_wrapper")`. This branch has no wrapper, so the test skips here and runs only in a build. No other call on this branch passes `block_list=` (`git grep`, 03:00 UTC).
    - The file has been B-S1's since H3 ended (16B.7). The amendment gives the change to B-S1, and this session does not edit it.
    - B-S1 made the change in `36ea6f4` (03:03:26 UTC). The call now passes `block_case` and `block_general`. Each part is a file that starts with its header line.
    - The sketch in "How B-S1 wires `--web`", point 3, used the old keyword too. It now reads `block_case`.
  - 24.6, item 4 (whether `read_back_ok` null is the designed value) and 24.8 (B-S1's two open points of "Budgets and caps", for the build of Fri 4 Dec, 12:00) are B-S1's.
  - 24.3, 24.4, 24.7, 24.9 (the advising session's list for Haochen), 24.10, and 24.5 apart from item 3: nothing for this session.
- **Amendment 23** (the advising session's message from computer A, 3 Dec, about 00:58 UTC, pasted by Haochen and received at 01:01:59 UTC by this session's transcript). The amendment is `5a671df` of `sprint/dec7` (committed at 00:56:55 UTC), the branch's head when this session read it, from 01:02 UTC. The message asks each stream to read 23.1, 23.4, 23.5, 23.8 (its own list) and 23.11, and to record the amendment here. What holds for this session:
  - 23.1: Haochen accepted the ten points on 3 Dec at about 00:01 ("Yes, accept 1 to 10"). In short:
    - the web block list also keeps out this repository, the one it was forked from, their raw-file hosts and their copies;
    - a test's own block entries may be added after the tag;
    - the acceptance checker compares the claimed energy streams and extra reads (R6);
    - the bench table of `STRUCTURE.md`, section 10 (R37, R44);
    - the third development case's workbook is rebuilt from the general template (R50);
    - one budget rule for every case (R41);
    - the run folders of record are kept as zip archives (R31);
    - B-S2's questions 3 to 5 are closed as built;
    - one cell of the general template changes (R48);
    - an answer entry of `stage_count` or `feed_stage` may carry `stage_basis`, `"trays"` or `"theoretical"`.

    The requests go to other streams and to B-S1: point 10 is `check_answers` in `spec_loop/answers.py`; point 4 asks B-S1 to name its two guard tests on the stored fork records as bench part tests. None is a request to this session.
  - 23.4, the outside reviewer's second pass (R34 to R55), for this session's tasks:
    - R35 (item 2) and R39 (item 6) stand as amendment 22 and the ruling of 2 Dec, about 23:59 UTC, say. H9 answered both (`21649cc`), and B-S1's `4487001` closed it.
    - R34 (item 1): the start rule for a product at the bottom, H6's `start_rule.py`, stops every binary column. It stays a stated limit this week, with no code change. B-S1's item 10 in 23.8 keeps the stop `pure_distillate` and its two tests unchanged. The advising session's later choice is open (23.9, item 7, not read).
    - R38 (item 5) is the other helper's H10.
    - Item 23 gives the reviewer's standing of R1 to R33, read against `458b060`. In it, R14 (H8's finding) and R24 and R26 (H8b's) are open for B-S1; they are B-S1's.
  - 23.5: no ruling for this session.
  - 23.8: B-S1's items 1 to 11 are B-S1's. The helpers' list gives H9 the line that `21649cc` answers, with one difference of wording: "first a failing stage test that `builder_try_s()` equals `agents._harness.pin_entry_for("builder").deadline_s`".
    - In the file, that is the control of test (4) and the first run of test (6), on a stand-in pin. They pass on the code before `4487001`, which already returned the pin's value whenever the harness could be imported, so they cannot fail first. B-S1's interface had them as controls (section "Known limits").
    - No test needs the real pin, so none skips (B-S1's message of 00:05 UTC).
    - H9 was pushed on Thu 3 Dec at 00:31, before its date (Fri 4 Dec, 10:00). 23.8 gives this session nothing more.
  - 23.11: nothing for this session. The general template is final at `e6c3355` of `sprint/a-s2-screening-capex` (item 1). Machine A paused at 00:39 for an account switch; machines B and C are not paused (item 7).
  - The message's part for C-R (rebuild the third development case's workbook from that template with `settings new`, and report its SHA-256) is not this session's, and this session does not act on it. The message also says that computer A's account switches now, and that the suite runner and the night build `0f76395` are not affected.
- **H9 closed** (B-S1's message headed "3 Dec, 00:59 UTC", received at 00:59:06 UTC by this session's transcript). B-S1's points:
  - B-S1's code for R35 and R39 is `4487001` (pushed at 00:57 UTC; committed at 00:57:44 UTC). This session's 11 cases pass on it.
  - The 18 tests that R39 broke are settled in B-S1's own files. The stage test's chain gives `builder_try_s` 0.0, and the command test's stand-in harness gets `pin_entry_for`. B-S1's selection: 1045 passed, 15 skipped, 4 xfailed, 0 failed.
  - One change from the interface: the stage takes the try length at the end of its checks before HYSYS (`stage.loop_try_s`). So a missing harness stops the run before HYSYS and before any model call. B-S1 says this session's tests hold either way.
  - Row R35-39 is in `B-S1.md` (`30dfc9c`, committed at 00:58:56 UTC).
  - This session has no task now. A new one starts only when `RULES.md`, section 4, names its file; until then this session stays idle. No reply is owed. Rule 9 stands, and no marker stood at the message.
- **H9 starts** (B-S1's message headed "3 Dec, 00:01 UTC", received at 00:01:03 UTC by this session's transcript). B-S1's points:
  - Task H9 may start: `RULES.md`, section 4, names its file since `4521c93` of `sprint/dec7` (pushed 2 Dec, 23:56:05 UTC). The message is B-S1's word that question 7 waited for. This session read that row at `4521c93`, the head of `sprint/dec7` when read: "For task H9 (the third session: R35's stand-in tests and R39; amendment 22, 22.8, item 4): tests\optim\test_spec_loop_r35_r39.py (new)."
  - The file: `tests/optim/test_spec_loop_r35_r39.py` (new). No other file is edited; other test files' stand-ins may be imported without editing them.
  - The interface: `B-S1.md`, section H9, at `cbd074b` (pushed 00:00:40 UTC); its R35 and R39 bullets are unchanged since `6dc82c8`. B-S1 checked its names against the code at `a36e179`: `stage.keys_of(component, boiling)` at `stage.py:978` and `stage.builder_try_s()` at `:415`.
  - Each test fails first at its own assertion on today's code. R35: `keys_of` gains `feed_z`; the heavy key is taken among the components present in the column's feed; `no_heavy_key` stays when none boils above the product. R39: `builder_try_s` raises `stage.HarnessMissing` when the harness cannot be imported; `LoopDeps.builder_try_s: float | None = None` takes precedence; with the agents off, the try length is 0 and the harness is not imported.
  - Wanted pushed by Thu 3 Dec, 18:00, so that B-S1's code can follow by Fri 4 Dec, 10:00. The rules stand: commit by path and push; no model call and no HYSYS; rule 9, no pytest while any `logs\notes_B\HYSYS_IN_USE_*.md` exists. The task's state goes in this note, and B-S1 is told the commit when the tests are pushed.
- **The advising session's message of 2 Dec, about 23:59 UTC** (written on computer A; pasted in this session's chat, received at 00:03:50 UTC by this session's transcript; amendment 23 is to repeat it). For this session:
  - Item 1: `RULES.md`, section 4, the helpers' row, names the helpers' files since `4521c93`: H9's is `tests\optim\test_spec_loop_r35_r39.py`. Both tasks may start as soon as B-S1's note holds the interface. `tests\optim\test_spec_loop_named_stops.py` (H8b) is B-S1's own file from `c1a905d`.
  - Item 4, R39 ruled, in its words: "builder_try_s raises a named error wherever the agents are on and the harness pin cannot be imported. It returns 0.0 in no tree. A test that needs the pin skips (pytest.importorskip) on a branch without agents\_harness.py."
  - Items 2, 3, 5 and 6 are B-S1's and B-S2's. The message asked for a `git fetch` first: this session had fetched `sprint/dec7` and its own branch at 00:01:25 UTC.
- **The ruling for H9's file** (B-S1's message headed "3 Dec, 00:05 UTC", received at 00:04:58 UTC by this session's transcript). B-S1's points:
  - Section H9's interface stands as written: `builder_try_s()` raises `stage.HarnessMissing` when the harness cannot be imported, and with the agents off the try length is 0 and the harness is not imported.
  - Tests built on a stand-in harness in `sys.modules` (`monkeypatch.setitem`) need no real pin and run on this branch. Any test that needs the real pin of `sketch2sim.optim.agents._harness` skips with `pytest.importorskip("sketch2sim.optim.agents._harness")`: that module is on `sprint/int-gen-1`, not on this branch.
  - One test more, for "returns 0.0 in no tree": with the agents on and the harness missing, the stage must not hand `FreeRounds` the `try_s` 0.0. It stops on `HarnessMissing` before any round. The test fails first on today's code, as the others do.
  - The dates stand: the tests by Thu 3 Dec, 18:00; B-S1's code by Fri 4 Dec, 10:00.
- **Question 7 answered** (B-S1's message, received at 23:25:03 UTC by this session's transcript, read with a command; the next clock read, at 23:25:24 UTC, found no marker). B-S1's points:
  - (a) The R24 and R26 task of `c1a905d` is called H8b in B-S1's note from B-S1's next commit. Amendment 22 keeps the name H9 for R35 and R39. So this note's row H9 is now H8b, with a line saying that B-S1's message of 22:58 called it H9.
  - (b) `tests/optim/test_spec_loop_named_stops.py` is B-S1's from `c1a905d` on: the task has ended (16B.7, point 4), and B-S1 wires R24 and R26 against it. This session does not edit it again. B-S1's note says that B-S1 gave the task by message before entering it in its section of helper tasks, and calls that B-S1's slip. That note (section H8b, at `c99ba3c`) adds that the advising session may instead enter the file in the helpers' row as H8b's; the helper edits it no further either way.
  - (c) Amendment 22's H9 (R35's stand-in tests and R39) will use the new file `tests/optim/test_spec_loop_r35_r39.py`. It does not start until two things hold: `RULES.md`, section 4, the helpers' row, names that file (the advising session enters it), and B-S1 has written the interface in its note's section H9. B-S1 messages this session when both hold.
  - (d) From now on, no pytest on machine B while any file `logs\notes_B\HYSYS_IN_USE_*.md` exists. This is amendment 22, 22.7, item 1, which names machine A; B-S1 applies it to machine B. B-S1 starts task 7's two HYSYS runs, and its marker may stand for up to about 2 hours. A commit made while a marker stands stays local: its tests run once the marker is gone, and then it is pushed.
  - Nothing else is asked of this session now.
- **Amendment 22** (`sprint/dec7` at `ea83504`, its head when read, committed at 23:12:03 UTC). Read after 23:16:24 UTC (this session's clock read before the read): 22.1, 22.3, 22.4, 22.7, 22.8 and 22.12, as the message in this session's chat asked, and also its two opening paragraphs and 22.13. With it, `RULES.md` at the same head: section 4, the helpers' row, and section 6, the bullet on tests while HYSYS runs. For this session:
  - **A new task named H9** (22.8, item 4; 22.12, item 5): R35's stand-in tests and R39 (22.8, item 9), for "the helper of H3, H6 and H8". It starts only when `RULES.md`, section 4, the helpers' row, names its files. At `ea83504` the row gives them as "the files that B-S1 names in its note, entered here by the advising session before the task starts". Its date is B-S1's for the same findings: pushed by Fri 4 Dec, 10:00. Not started. Its file will be `tests/optim/test_spec_loop_r35_r39.py`, and it also waits on B-S1's interface (question 7, (c); bullet above).
  - **The name H9 is now given to two tasks** (question 7). B-S1's message headed 22:58 named the stand-in tests of R24 and R26 "H9" (now row H8b, `c1a905d`, committed at 23:14:37 UTC). That was before this session had read amendment 22, which was pushed 2.5 minutes earlier. Amendment 22 gives the name to R35 and R39. The R24 and R26 tests' file, `tests/optim/test_spec_loop_named_stops.py`, is not in `RULES.md`, section 4, the helpers' row, at `ea83504`: B-S1 assigned it by message. This session edits it no further until B-S1 or the row says whose it is. B-S1 has answered (bullet above): the R24 and R26 task is H8b, and its file is B-S1's.
  - **Question 5 (H6)**, the advising session's word (22.8, item 1). The interface's balance stays. The pure distillate (`pure_distillate`, decided from the feed before `default_reflux` is called) is a stated limit this week. Way (c) is the advising session's later choice: it reopens C-CB's `case_basis.py`, enters only with a stand-in test whose numbers are worked by hand, and comes not before the fold and the gates and not after the build of Fri 18:00. `STRUCTURE.md`, section 11, item 17, holds the stated limit. The outside reviewer's R34 is passed on with it. Nothing changes in `start_rule.py`.
  - **The helper of H3**: "none open" (22.8, item 4). H7 and H8 are done, and `RULES.md`, section 4, names H8's file since that push (22.7, item 6).
  - **This note's list "Budgets and caps"** (22.4, items 6, 18 and 19; section "Budgets and caps"). The cap of 40 `reader` and `builder` calls stays 40 until a build run with free rounds is measured. Then the advising session raises it to three times the measured use (Haochen's point 5). The web limits of `web_values.py` stay until an open-book run is measured. Rule 24 covers them in the one open-book mechanics run on cs4's separation section (part P18), which is never a result (Haochen's point 9). H6 has no limit. Nothing changes in code.
  - **Tests while HYSYS runs** (22.7, item 1; `RULES.md`, section 6). While any marker `logs\notes_A\HYSYS_IN_USE_*.md` stands, no pytest runs on machine A. This session is on machine B, which that bullet does not name. Before each test run it still looks for a marker in `logs\notes_B`: none stood at 23:18:02 UTC. Since B-S1's answer to question 7, (d), the rule holds on machine B too, for `logs\notes_B` (bullet above).
  - Nothing else in 22.1, 22.3, 22.4, 22.7 or 22.12 names this session.
- **H8b's scope and interface** (B-S1's message headed "22:58 UTC", which called the task H9. This session received it before 22:54:55 UTC, its first clock read after the message, so the heading's time is B-S1's own). B-S1's points:
  - H8 is received: row H8 is in `B-S1.md` (`dd9d194`). The file passes at the head, in a selection of 1009 passed, 0 failed, at `aaba2ea` (22:46 to 22:48 UTC). `d0_arguments` keeps `ir=None` as its default, so H8's test (9) holds as written.
  - The task: stand-in tests for R24 and R26 (amendment 21A, section "REVIEW_C", items 20 and 22), owned by B-S1, before its code, due for the build of Thu 3 Dec, 20:00. They are named stops that protect the section run and Oracle 3.
  - Scope: one new file, `tests/optim/test_spec_loop_named_stops.py`, and a row here (row H9 in the message; H8b since B-S1's answer to question 7). Neutral ids only, as in H8, and every expected value given. No edit of any code file or existing test. Each test fails at the head `877380f` at its own assertion, not at collection: the codes and attributes are named literally from the message, and a new name is read with `getattr`. If cheap, a minimal implementation in a scratch export (never committed) shows each test passing with it and failing without. Commit by path, push, the usual checks; no HYSYS, no model call.
  - R24, in `d0_driver.d0_arguments`: after the fold and the `DrawnRefluxReturn` check, before every other check (`UnsupportedUnit` and `TooManyColumns` among them), when the folded build's `skips` is not empty, raise `ForkSkipped`, a `D0DriverStop` with the code `fork_skipped`, whose message names each skip. One question per skip, in the skips' order: `{"id": "q_skip_<unit_key>_<stream_key>", "about": <unit_key>, "asked": <any text>, "unit": <unit_key>, "unit_name": <build.units[unit_key].name, or None if that key is not a unit>, "stream": <stream_key>, "stream_name": <build.streams.get(stream_key)>, "reason": <the fork's reason, unchanged>}`. An empty `skips` changes nothing. Through stage d0 (as `test_spec_loop_fold_wiring.py`'s `run_stage_d0` drives it): exit 6 (`named_stop`), `questions.json` with `"stop": "fork_skipped"` and those questions, no session start, no `fork/outputs/fold_*` folder, the fork's files unchanged. Precedence: a build whose only drawn reflux return the fold does not take stops with that return's stop; a build with a skip and two columns stops `fork_skipped`.
  - R26, in `stage.stop_on_other_order(record)`, after its stops `long_order` and `reaction_part`: any unit of `record["structure_operations"]` whose `"type"` is none of a key of `templates.TEMPLATES` other than `"feed"`, a member of `stage.PLUG_FLOW_TYPES`, or `"recycle"` raises `LoopStop` with the code `no_template`. The message names the units and their types, sorted by unit name. One question per unit, sorted: `{"id": "q_template_<unit>", "about": <unit>, "asked": <any text>, "type": <type>}`. A record whose units all have templates passes as today, and the existing test at `test_spec_loop_stage.py:1763` stays green. Through stage loop: exit 6 before HYSYS and `questions.json` with `"stop": "no_template"`.
  - Tell B-S1 when it is pushed, with the commit and the counts.
- **H8's scope** (B-S1's message, received after `abf1dc8`, committed at 21:48:02 UTC by `git log`, and before 22:08:03 UTC, this session's next clock read). B-S1's points:
  - One new file only, `tests/optim/test_spec_loop_general_case.py`, and a helper of this session's own in a new file if needed (none was needed). No existing file is edited. `tests/optim/b_s1_helpers.py` and the file with `test_each_fault_is_reported` (R21's empty ref) are B-S1's: B-S1 takes those two.
  - Neutral ids and names: no unit, stream or component of a development case, and no word in an id that names its role. No number of a development case, and no expected number worked out by code (`RULES.md` rule 18): every expected value is written by hand in a comment.
  - No HYSYS and no model call: stand-ins only (the fake flowsheet, the stage's own hooks).
  - Cover what R14 asks: the stage's start and `d0_arguments` on a made-up sheet; two components heavier than the light key; the stop `no_heavy_key`; and the stop `product_not_overhead`, whose neutral tests are in `d70963e` already, so they are referred to and not repeated.
  - B-S1 is wiring the fold meanwhile (`__main__.py` stage d0, `d0_driver.py` with `d0_arguments(..., ir=)`, `stage.py` through `reflux_fold.fold_returns`, `templates.py` and `values_agent.py`). A case without a drawn return and without a tee behaves as before. The file runs against the branch head before the push, and this note names that head.
  - Commit by path, push, and tell B-S1 the hash and the count. The task is named H8. B-S1 assigned no H7, and this note has none.
- **The advising session's word on question 5** (H6), through Haochen on Wed 2 Dec at about 21:30 UTC. B-S1 passed it on by message, received between 21:36:10 and 21:43:17 UTC (two clock reads of this session). In its words: "for H6 keep the interface's balance and state the pure-distillate case as a limit, as the helper proposes; my full word on it and on STRUCTURE.md 4.6 comes in the next amendment."
  - H6 keeps the balance the interface states. Ways (b) and (c) of question 5 are not taken, and `case_basis.default_reflux` stays as it is.
  - A feed with nothing lighter than the light key (`z_lighter == 0`) stays the named stop `pure_distillate`. It is now written as a stated limit in `start_rule.py`'s docstring (its section "Stated limits") and in "Known limits" below.
  - `STRUCTURE.md` 4.6 is not touched before the next amendment.
  - B-S1 records the word in `B-S1.md` and closes question 5's request there.
- **H6 finished, and H8 taken** (the advising session, through Haochen, on Wed 2 Dec at about 21:30 UTC, in this session's chat). In its words: "finish H6 with tests whose expected numbers are worked by hand in the test's comments. Then new task H8, in a NEW test file of your own (tests\optim\test_spec_loop_general_case.py): stand-in tests that run the general stage on a small case that is not cs4 and not cs4's section (neutral unit ids, two components, one column, one heater), answering the outside reviewer's finding that the stage's tests run only on cs4's section (amendment 21A, 21A.6, R14 and R21). Each test states which rule of the stage it shows. Edit no file of B-S1's."
  - H6's test file had its numbers worked by hand in the comments, but six tests lacked some of that working, and one comment named the wrong feed. Comments only are added and corrected; no test changes.
- **Amendment 21** (`sprint/dec7` at `cbbfdaa`; 21.1 to 21.4 read, for B-S1's request). Haochen's word of about 19:12: on cs4 no hard budget is set, for the algorithms or for the agents (`RULES.md`, rule 24).
  - For this session it means the list "Budgets and caps" of 21.3, point 1 ("B-S1 and its helpers"), due Thu 3 Dec, 12:00.
  - B-S1 asked for it by message, received between 20:10:48 and 20:22:38 UTC (two clock reads of this session). B-S1 takes it into its own list.
  - The list is the section "Budgets and caps" below. No limit changes in code before the advising session's word (21.3, point 2).
- **Amendment 21A** (`sprint/dec7` at `cbbfdaa`, its head when read). It was read after 20:01:39 UTC, its commit time, and before 20:08:02 UTC, this session's next clock read. Read: 21A.5, 21A.6 and 21A.10, as Haochen's message asked; also its opening paragraphs, 21A.1, 21A.2, 21A.9, 21A.11 and 21A.12, for what they say of H3, H6 and the build.
  - No request of 21A.5, 21A.6 (the reviewer's findings R5 to R33) or 21A.10 names H3, H6 or this session's files. Nothing changes in them.
  - The findings that name B-S1 are B-S1's, in the order of 21A.5, item 3: R24 and R26, then R25, then R14 with R21, and R17. The fold and the gates come first.
  - 21A.5, item 5: the rule and the file of the web block list are owed by the advising session before Thu 3 Dec, 22:00. H3's live open-book run waits on them.
  - 21A.9, point 4: `web_search.md` and `VALUES_SYSTEM` of `web_values.py` are among the texts that the prompt reading on laptop C reads. A finding on them would reach this session through B-S1.
  - 21A.2, point 6: 5da8789 is the build for part tests. H3's three files there are byte for byte those of `c25ca2a`. A clean export of 5da8789 was made, and H6's two files were added to it. There, H3's and H6's test files ran from 20:08:02 to 20:08:07 UTC: 140 passed (68 and 72), none skipped. H3's used the build's real wrapper, harness, audit and token list. H6's used C-CB's `case_basis` and P-S1's token list.
  - 21A.12, item 6, read this note at B-S1's head `d39f08b`. It found the note unmoved since 16:40 and no `start_rule.py`. Both moved since: question 5 at `60e8db9`, and H6 at `101319b`.
  - R14 (21A.6, item 10) asks B-S1 for stand-in tests of the stage's start on a made-up sheet with neutral names. H6's test file holds such feeds (components c1 to c6) and `StandInBasis`, which B-S1 may use (section "How B-S1 wires H6", point 8).

## State (04:32 UTC, Thu 3 Dec)

- The task of 26.6, items 4 to 6, and 26.7, item 7 (B-S1's message of 03:59 UTC; section "Decisions received"): **handed to B-S1**, who applies it as the files' owner (B-S1's message of 04:27 UTC). No file of B-S1's is edited in this folder: `RULES.md`, section 4, still names none of them for a helper (the request at the top of this note).
  - The change, in a clean export of `2122439`. `d0_driver.py` is the same at `77702a8`, the branch's head at 04:20 UTC.
    - `d0_driver.py`: the stop `DrawnRecycle`, code `drawn_recycle`, with one question per unit of type `recycle` in the build's order. Its id is `q_drawn_recycle_<unit>`. It names the block and its two streams and says "draw the two streams as one, without the block", then a new fork run.
    - The helper `stop_on_fork_build(build: ForkBuild) -> None`. It raises `fork_skipped`, then `drawn_recycle`. `d0_arguments` calls it on the folded build, where it raised `fork_skipped` before.
    - The two question texts, as 26.6, item 6, and 26.7, item 7, word them.
    - The new test file `tests/optim/test_spec_loop_drawing_stops.py`: 9 tests, 13 cases. It edits no existing test: no test asserts either old question text.
  - The evidence, in that export, with no marker before or after each run:
    - On `2122439`'s `d0_driver.py`, 13 failed and 0 errored, each at its own assertion (04:17 UTC). The tests' controls passed.
    - With the change, the five stop test files and the command's gave 246 passed and 4 xfailed (04:17:11 to 04:17:43 UTC). The 4 xfails are older, in `test_spec_loop_reflux_fold.py`.
    - The selection (`-k "spec_loop or hysys_com_facts or fake_hysys or crop_oracle2 or compare_oracle2"`) with the change gave 971 passed, 18 skipped, 4 xfailed and 0 failed, all in `tests/optim` (04:18:01 to 04:21:14 UTC).
    - ruff 0.17.4: `check` and `format --check` are clean on both files.
    - P-S1's token list, 107 tokens, the same blob at `08bef00` and at `6d54ef9` of `sprint/p-s1-paper-tools`, finds no hit in the 115 added lines of `d0_driver.py` or in the new file.
  - The same runs on a clean export of `21969c2`, the branch's head at 04:25 UTC (`415eb29` and a note commit of the second session). `d0_driver.py` there is the same blob, `ca09a90`. The patch was applied by `git apply`, with no marker before or after each run.
    - Fail-first: 13 failed and 0 errored, at the same assertions (04:27:19 UTC).
    - With the change: 246 passed and 4 xfailed (04:28:52 UTC).
    - The selection: 978 passed, 18 skipped, 4 xfailed and 0 failed (04:29:00 to 04:31:44 UTC). The 7 cases more than on `2122439` are the new tests of `415eb29` (5 in `test_spec_loop_case.py`, 2 in `test_spec_loop_stage.py`); no case of the earlier run is missing.
  - Handed to B-S1, as B-S1 asked at 04:27 UTC.
    - The folder is in this session's own scratchpad, outside the repository and outside the shared notes folder: `C:\Users\Administrator\AppData\Local\Temp\claude\7d5047c0f11f28ee\4e9c8d0a-1686-4d85-a6f8-b4d8b0f49796\scratchpad\H11_for_B-S1`.
    - It holds `H11_drawing_stops.patch` (SHA-256 `88596b480412db1c646808d66c628ee5b2988fadf271afac56ca0707f4ea4108`, against `2122439`), the junit files of both bases and the hand-over note.
    - `git apply --check` passes on this folder's tree. The repository's `eol=lf` keeps both files in LF under `git apply`.
  - Rule 15 and the shared notes folder: this session takes B-S1's reading. From 04:26 UTC on Thu 3 Dec it reads nothing in the app's shared notes folders and writes nothing there.
    - Its own files there were moved, unopened, to its scratchpad:
      - the copy of 04:20 (`H11_drawing_stops`), at 04:26:48 UTC;
      - its five hand-over notes of tasks H3 to H9, written there from 16:41 UTC on Wed 2 Dec to 00:32 UTC on Thu 3 Dec, at 04:27:10 UTC.
    - By its transcript, it never opened another session's file there. It listed the folder's file names four times and opened only its own notes.
    - The second session's file there was neither opened nor moved.
  - Next action: B-S1 reads, tests and commits the patch, then wires stage loop's call. Until then this session edits none of these files. Once B-S1's commit is in, the request at the top of this note lapses.
  - B-S1 has the helper's name and signature (this session's message of about 04:06 UTC), for stage loop's call in `stage.py`. `stage.fork_record` reads through `d0_driver.fork_fold`, so stage loop can pass the same folded build that stage d0 checks.
- H9 (R35's stand-in tests and R39; amendment 22, 22.8, item 4): done (row H9 below) at `21649cc`, on B-S1's message of 00:01 UTC and the advising session's ruling on R39 (section "Decisions received"). Its 11 cases failed until B-S1's code for R35 and R39 came in, each at its own assertion after its controls, the order B-S1 asked for. **Closed** by B-S1's message of 00:59 UTC: B-S1's code is `4487001`, and the 11 cases pass on it (B-S1's word; this session ran no test after it). The file is B-S1's from that message on (16B.7).
  - The evidence comes from clean exports of `ee558be`, the head when the tests were written. Its code is that of `cbd074b`, where B-S1 wrote the interface: `ee558be` and the two commits before it changed only notes and the other helper's `test_spec_loop_r38_end_reserve.py`. B-S1's `85f285d` (`END_RESERVE_S` 480 s and the switch back) came in while the tests ran. On a clean export of `a127093`, the file fails at the same lines and passes with the same minimal implementation. The head at the commit is `2bdc7ae`, the other helper's part 2 of H10, which changed only `test_spec_loop_r38_end_reserve.py` and that session's note after `a127093`. The last runs were in this folder on `2bdc7ae` (row H9).
  - For B-S1's code: with that minimal implementation, 18 tests of the selection fail that pass today, all from R39 on a branch without the harness. 17 tests of `test_spec_loop_stage.py` run stage `loop` with the agents on (the chain's stand-in `run_agent`) and no try length in the deps. Each run ends at the error exit, and its log's `stage_error` names `HarnessMissing`. The 18th, `test_spec_loop_command.py::test_agents_on_takes_b_s2s_harness_with_a_context_in_the_run_folder`, puts a stand-in harness without `pin_entry_for` in `sys.modules`, and an `agent_seam` that reads the pin raises `AttributeError` there. These are B-S1's files to settle. The ruling's `importorskip` is for a test that needs the real pin; a test with stand-ins can give a try length in the deps instead. R35 alone changes no test of the selection: with only its part of that implementation, the selection's only failures are this file's six cases of R39. B-S1 settled the 18 in B-S1's own files (`4487001`; section "Decisions received").
  - Nothing is left of H9 for this session.
    - Until B-S1's message of 03:59 UTC, amendments 23 (`5a671df`), 24 (`d28e8b4`) and 25 (`17245ba`) gave it no task.
    - On Haochen's message of about 02:35 UTC, it fetches and reads the end of `briefs/AMENDMENTS.md` on `origin/sprint/dec7` about every 30 minutes, on a timer of its own (section "Decisions received").
- Question 7: answered by B-S1 (section "Decisions received").
- Tests on machine B: no pytest while any `logs\notes_B\HYSYS_IN_USE_*.md` exists (question 7, (d); rule 9 in B-S1's message of 00:01 UTC). A commit made while a marker stands stays local until its tests have run with no marker. None stood before each of H9's test runs, from 00:12:25 to 00:27:33 UTC, nor at 00:30:02 UTC, before the commit.
- H8b (the R24 and R26 tests, called H9 in B-S1's message of 22:58): done (row H8b below) at `c1a905d`. The task has ended, and its file is B-S1's from that commit on: this session does not edit it again (question 7, (b)). Its 17 cases fail until B-S1's code for R24 and R26 is in, each at its own assertion. That is the order B-S1 asked for.
  - The head moved after B-S1's message. The other helper session's `3e87af0` ("B-S1 helper H7b", committed at 22:55:35 UTC) changed only `tests/optim/test_spec_loop_reflux_fold.py` and its note, so the code under test is the same at `877380f` and at `3e87af0`. The file failed as it should on clean exports of both.
  - With a minimal implementation of the interface in a scratch export (never committed), all 17 cases pass and the selection has 0 failed (row H8b).
  - Next action: B-S1 wires R24 and R26 against these tests. Nothing is left for this session.
- H8: done (row H8 below) at `6be391a`. It answers R14's request for stand-in tests of the stage's start and of `d0_arguments` on a made-up sheet with neutral names.
  - It passed on the branch head `abf1dc8` (origin's head too, read at 22:08:03 UTC), in a clean export with the file added. It also passed in this folder on `abf1dc8` with B-S1's uncommitted fold wiring as it stood at 22:09:25 UTC.
  - The head moved before the commit. The other helper session's `84051e8` ("B-S1 helper H7", committed at 22:11:56 UTC: `test_spec_loop_reflux_fold.py` and its note `B-S1_H1_H4.md`, no code of the stage) came between this session's last head check (22:11:46) and its commit. So H8's commit `6be391a` sits on `84051e8`. On a clean export of `6be391a`, the file gave 12 passed (22:12:43 to 22:13:00 UTC), and the required selection gave 821 passed, 15 skipped, 4 xfailed, 0 failed (22:13:06 to 22:14:59 UTC; against 813 on `abf1dc8`, the 8 more passed and the 4 xfailed are in `84051e8`'s `test_spec_loop_reflux_fold.py`).
  - The "H7" that B-S1 asked about is that session's, in that commit; this note has none.
  - Not in it, by B-S1's scope: the stop `product_not_overhead` (B-S1's neutral tests, `d70963e`), R21's empty ref and the correction of `b_s1_helpers.py`, line 8 (both B-S1's own).
  - Nothing is left for this session unless B-S1 asks for a change.
- Amendment 21A: received (section "Decisions received"). Of it, this session takes H8's part of R14, by the advising session's word; nothing else.
- Amendment 21: received. The list "Budgets and caps" for B-S1's list is written (section below). B-S1 takes it in by Thu 3 Dec, 12:00.
- H6: done (row H6 below) at `101319b`. The pure distillate is a stated limit, on the advising session's word. The limit's text in the docstring and the last of the hand working in the test comments came in `abf1dc8`.
  - Next action: B-S1 wires the three calls in `stage.py` (section "How B-S1 wires H6"). B-S1 writes by Fri 4 Dec, 10:00, whether H6 enters the build of Fri 12:00.
  - Waits on: B-S1, for the wiring. The advising session's word on the pure distillate came in amendment 22, 22.8, item 1: a stated limit this week, with way (c) its later choice.
  - Until H6 is wired, a product at the bottom stops before HYSYS with `product_not_overhead`, in stage `loop` since B-S1's `d70963e` (row PNO; B-S1's message).
  - Nothing is left for this session unless B-S1 asks for a change.
- H3: done (row H3 below) at `c25ca2a`, and in the build 5da8789. Due NG2 (Fri 12:00).
  - Next action: B-S1 wires `--web` with task 9 (section "How B-S1 wires `--web`" below). Nothing is left for this session unless B-S1 asks for a change.
  - A live open-book run also waits on the web block list. Its rule and its file are owed by the advising session before Thu 3 Dec, 22:00 (amendment 21A, 21A.5, item 5).

## Done

| Piece | What | Tests | Commit |
|---|---|---|---|
| H3 | **The builder's web path for open-book runs.** It lives in `sketch2sim/optim/spec_loop/web_values.py` and `instructions/web_search.md`. It follows H3's interface: three calls that the stage makes, in this order, before the door. **`plan(run_agent, open_slots, *, call_id)`**: one `builder` call (strict schema `web_searches`; system prompt `web_search.md`) that answers `[{"query", "slots"}]`, at most 5. `validate_plan` refuses an answer with too many searches; an empty or repeated query; a query over 200 characters or holding a web address; a search that names no open slot or names a slot that is not open. The harness then falls back to `[]`. No call is made without an open slot. **`gather(wrapper, searches, web_folder, *, max_searches=5, max_pages=10)`**: it runs the searches through `wrapper.search`, then fetches their hits in turn through `wrapper.fetch`, each address once, with the plan's call id. The wrapper saves each page (`<run>/web/pages/<sha256><suffix>`); this module saves nothing. It returns a `Page(url, path, sha256, text)` only for a page that meets all of these: its file lies in the web folder, is named by its SHA-256 and hashes to it; it is HTML or plain text; no earlier page has the same bytes; its text holds a number. A cap ends requests of that kind. Another error of the wrapper is logged and the next request is made. Any other error is raised. **`values(run_agent, open_slots, pages, *, call_id) -> (kept, refused)`**: one `builder` call over the pages' texts, read again from the saved files. Its strict schema is `web_values`: `slot_id`, `value` or `values`, `unit`, `ref`, `quote` and `reason`, with the slot ids, units and page hashes as enums. An answer is kept only when its value stands in the text of the page it names, inside the quoted words. It is kept as `{"slot", "value", "unit", "source": "web", "ref": <SHA-256>, "quote", "reason"}`, at most one per slot. Every other answer is refused, with its reason. **What "stands in" means**: the audit's page text and number tokens, compared as decimals with their sign. The page must print at least the digits written: 2.5 stands in "2.50", 40 in "40.0", 1500 in "1,500". A value never matches part of a longer number or a name: 2.5 is not in "12.5", "2.55" or "2.5.1"; 718 is not in "2,718.5"; 101 is not in "ZX101". It never matches a rounding (37 and 37.3 do not stand for "37.25") or a changed sign. **Logs**: the events `web_search`, `web_fetch`, `web_deadline` and `web_values`. **The prompt** is plain English, with no digit, case name, unit tag or citation. **Imports**: the wrapper is a protocol with `web_wrapper.py`'s names (its errors are taken by class name). The module imports only the standard library. | **The test file.** `tests/optim/test_spec_loop_web_values.py` has 37 tests (68 cases) on stand-ins: a wrapper that saves pages as C-R's does and raises its four error classes by name, and a harness that validates and falls back as B-S2's does. **Failed first.** The file was written before the module. It failed at collection (no module `web_values`), so every test failed first. After the module was written, two tests failed and were fixed in the tests: a quote that did not stand in its own page, and the prompt guard counting the digits of "SHA-256". The token test came after the module. It failed first on the int-gen-1 export, on the module's own docstring: its example of a name holding digits was a token of the list (list line 69). That name is now "ZX101" in the module and the tests. The guard's self-check example, also a token (list line 54), is now "ZX-101". **What they cover**: the audit's page text; the printed forms and the refused ones; the percentage form only on request; the quoted words; the plan's checks, schema, prompt and fallback; the counter; gather's order, limits, caps, failed requests and raised errors; its required call id and folder; its checks of a saved page and its deadline; each kept and each refused form of values; a changed saved file; the cut at `page_chars`; a list slot; the audit's rule (b) holding every kept value but not a percentage; the prompts' plain English; no token of P-S1's list (`tools/paper/no_cs4_tokens.txt`, matched by `audit_no_cs4.py`'s own word pattern) in the two prompts or the module; and no import of `web_wrapper`. Four tests use, where the tree holds them, P-S1's real open-book audit and its token list, C-R's real wrapper and B-S2's strict schemas; they skip here. **Results**: here, 64 passed and 4 skipped. On `sprint/int-gen-1` `0172814` (a scratch export with these files), 68 passed. **End to end on that export** (a scratch script, not committed): plan, gather and values ran through B-S2's real `run_agent` (a fake `ctx.call`: no model, no network) and C-R's real `WebWrapper` (a stand-in transport). Then P-S1's real `audit()` passed: (a), (b), (d) and (e) true, (c) null. `agents/llm_calls.jsonl` held both call ids, and the web log held the plan's. **P-S1's `audit_no_cs4`** over that export found no import hit, no string hit and no comment mention in H3's files. For this run the export's `stage.py` imported `web_values`, in the scratch copy only, so that the audit's walk reaches the module. `web_search.md` is among the texts it searches. **The required selection**, `pytest tests/optim -q -k "spec_loop or hysys_com_facts or fake_hysys or crop_oracle2 or compare_oracle2"`: 590 passed, 9 skipped, 0 failed. The run was in this folder and started at 16:38:35, after `efc796b` (16:38:15). The tree was `efc796b` plus this commit's four files, with nothing else uncommitted but an untracked `.hsc` file that is not H3's. **Lint**: `ruff check` and `ruff format --check` are clean on the two Python files. | `c25ca2a` |
| H6 | **The start rule for a product at the bottom.** It follows amendment 20, 20.3, R1 (b), the interface of `B-S1.md`, section "H6", and B-S1's answer to question 5. It lives in `sketch2sim/optim/spec_loop/start_rule.py`: pure code that imports only the standard library and holds no number but 0 and 1. It adds no DEFAULT. `case_basis` is passed in and used as it is. **`bottom_keys(product, z, boiling_C) -> (light, heavy)`**: the product is the heavy key. The light key is the component present in the feed (`z[c] > 0`) with the next lower normal boiling point. Its stops are `bad_inputs`, `product_not_in_feed`, `heavy_key_tie`, `no_light_key` and `light_key_tie`. **`bottom_sides(z, boiling_C, light, heavy) -> (z_lighter, z_heavier)`** goes beyond the interface (question 6). It sums, with `math.fsum`, the present components' fractions below the light key and above the heavy key. **`bottom_start(F, z_light, z_heavy, x_bottoms, *, z_lighter, z_heavier, alpha, case_basis)`** computes: B = F z_H / x_B; D = F - B; the purity's reach, x_B <= z_H / (z_H + z_heavier); x_D = 1 - F z_lighter / D; and the reflux ratio, `case_basis.default_reflux(alpha, z_L, x_D)`. It returns `bottoms_kgmole_h`, `distillate_kgmole_h`, `x_distillate_light`, `reflux_ratio` and `rules`. Its stops, in order, are `bad_inputs`, `no_distillate`, `bottoms_purity_out_of_reach`, `pure_distillate` (`z_lighter == 0`, before `default_reflux` is called) and `light_fraction_out_of_range`. `case_basis`'s own errors pass through. The stop class is `StartRuleError(ValueError)`, with `code`. The module also holds `CODES` and `RULES`. | **The test file.** `tests/optim/test_spec_loop_start_rule.py` has 35 tests (72 cases) on stand-ins. Every expected number is worked by hand in the comments, from made-up feeds of components c1 to c6: no number of a development case or of a test (rule 18). **Failed first.** The file was written before the module, and its collection failed (no module `start_rule`), so every test failed first. A first version followed the interface as it stood before B-S1's answer. It was rewritten to the answer before the module was written. **What they cover**: the light key among the present components (with an absent component, a heavier one, and the feed in another order); each stop of `bottom_keys` and `bottom_sides`; the sums of the sides; B, D and x_D by hand for three feeds (with a lighter component; with a lighter and a heavier one, where the heavier leaves x_D unchanged; with the purity at its reach); each stop of `bottom_start`, with `default_reflux` not called; a pure product (x_B = 1); `z_lighter` and `z_heavier` required by name; `case_basis`'s errors passing through; and the three calls together. With C-CB's `case_basis` as it is, they cover: the reflux ratio of two feeds, worked by hand through Underwood (15.6/23 and 53.3/63); two separations that `default_reflux` refuses; and the pure distillate it would refuse (`FractionError` at x_D = 1). For the module, they check: every stop's code is listed in `CODES`; it imports only the standard library; it holds no number but 0 and 1; it holds no token of P-S1's list and no case word. **Results**: here, 66 passed and 6 skipped (this branch has no `case_basis.py` and no token list). On `sprint/int-gen-1` `5da8789` (a scratch export with these two files), 72 passed. **P-S1's `audit_no_cs4`** over that export found no import hit, no string hit and no comment mention in `start_rule.py`. For this run the export's `stage.py` imported `start_rule`, in the scratch copy only, so that the audit's walk reaches the module. **The required selection**, `pytest tests/optim -q -k "spec_loop or hysys_com_facts or fake_hysys or crop_oracle2 or compare_oracle2"`, ran twice:<br>- in this folder, from 19:35:58 to 19:37:47 UTC, on `60e8db9`: 722 passed, 15 skipped, 0 failed. The tree also held B-S1's uncommitted edits (five files of `spec_loop` and four of its tests) and H5's untracked `reflux_fold.py`;<br>- on a clean export of `60e8db9` with only H6's two files added: 711 passed, 15 skipped, 0 failed.<br>**Lint**: `ruff check` and `ruff format --check` are clean on the two files. | `101319b` |
| H8 | **Stand-in tests of the general stage on a neutral case** (R14; B-S1's scope, section "Decisions received"). **The case**, made up in the test file and belonging to no development case: a heater Q2 (HYSYS name N-Q2) and a distillation column Q1 (N-Q1) with a partial condenser. Streams W1 to W5 (N1 to N5): W1 feeds Q2, W2 runs from Q2 to Q1, W3 is the distillate and the product, W4 the overhead vapour, W5 the bottoms. The components are Alpha and Beta, and in one variant Alpha, Gamma and Beta (two components heavier than the light key, Gamma listed first). Every number is made up: the feed at 30 C, 300 kPa, 100 kmol/h with Alpha at 0.38; the heater's outlet at 85 C; the top at 250 kPa and the column's drop 15 kPa; the purity 0.95; boiling points of 20, 70 and 120 C; 12 stages fed on stage 6 in the basis block. **How it runs**: the file writes its own fork build (the script in the template's form, the IR, the basis block), its own D0 stand-in (`StandinHysys` on its own inventory) and the loop's stand-in (`FakeSpecFlowsheet`, seeded from D0's record). It runs the command's stages fork, d0 and loop with `--fake` and the agents off (the fallback fill). `case_basis` is a stand-in with made-up arithmetic: alpha = 1 + (Tb_H - Tb_L) / 50, and R = 1.5 / (alpha - 1). **The rules shown, one per test**: (1) the short order up to `built.hsc`, the export and `loop_result.json`; (2) round 0's fill from the sheet and `defaults.csv`, with the derived bottom (250 + 15 = 265 kPa) and the column's preparation (the start cap, every specification off); the partial condenser's temperature is the fill's one question; (3) the start pair: the heavy key by boiling point, alpha on the two keys at the top pressure, D = F z / x_D = 40, R = 1.5; (4) `keep_hysys_default` for the condenser temperature, with three specifications on in each pair; (5) a condenser goal HYSYS does not know: the step's stop `condenser_temperature_unknown`, then the fixed menu, then unsolved; (6) the stop `no_heavy_key` (the product Beta, with nothing boiling above it); (7) with two components heavier than the light key, the heavy key is the next one up by boiling point, not the heaviest or the first listed, and z is the light key's fraction of the whole feed; (8) `d0_arguments` as stage d0 records it: the package, the components and the stages come from the basis block, the specifications are named for the product and drawn on N3, and the heater's utility follows its outlet; (9) `d0_arguments`' utility rule on four outlets: 85 C gives LP Steam, 180 C HP Steam, 250 C Fired Heat, and no outlet Fired Heat, provisional. **Not repeated here**: `product_not_overhead` (B-S1's `d70963e`) and R21's empty ref (B-S1's). | **The test file.** `tests/optim/test_spec_loop_general_case.py` has 9 tests (12 cases). Every expected value is worked by hand in a comment. It edits no existing file and adds no helper file. **Failed first.** The stage's code existed already, so each test was made to fail by breaking its rule in a scratch export of `abf1dc8`, one break at a time, with the file restored after each:<br>- (1) the short order refused; (2) the bottom as top minus drop; (3) D without x_D; (4) HYSYS's goal written back; (5) an unknown goal that is not a stop; (6) any other component as the heavy key; (7) the heaviest component, and then the first heavier one in list order, as the heavy key; (8) the steam rows sorted highest first; (9) the utility rule without dT_min.<br>- 11 breaks, 11 caught, each by its test's own assertion. A first break for (8), the draw by key, failed in D0 itself, in the test's fixture, so it was replaced.<br>**Results**: 12 passed on a clean export of the branch head `abf1dc8` (origin's head too) with this file added. 12 passed in this folder on `abf1dc8` with B-S1's uncommitted fold wiring (`__main__.py`, `d0_driver.py`, `stage.py`, `templates.py`, `values_agent.py`), from 22:09:25 to 22:09:46 UTC. **Token audit**: P-S1's list (`no_cs4_tokens.txt` at `5da8789`, 98 tokens), matched by the audit's own `Matcher` (words and numbers), finds nothing in the file. It holds no name of a development case. **The required selection**, `pytest tests/optim -q -k "spec_loop or hysys_com_facts or fake_hysys or crop_oracle2 or compare_oracle2"`, on the clean export of `abf1dc8` with this file added, from 22:09:20 to 22:11:28 UTC: 813 passed, 15 skipped, 0 failed (801 at `abf1dc8`, and this file's 12). **On the head of the commit**: the commit `6be391a` sits on `84051e8`, the other helper session's, which came after the runs above (section "State"). On a clean export of `6be391a`, the file gave 12 passed and the selection gave 821 passed, 15 skipped, 4 xfailed, 0 failed (22:13:06 to 22:14:59 UTC; against 813 on `abf1dc8`, the 8 more passed and the 4 xfailed are in `84051e8`'s `test_spec_loop_reflux_fold.py`). **Lint**: `ruff check` and `ruff format --check` are clean on the file. | `6be391a` |
| H8b | **Stand-in tests of two named stops before HYSYS**, R24 and R26 (amendment 21A, section "REVIEW_C", items 20 and 22). **The name**: B-S1's message headed 22:58 UTC called this task H9. It is H8b since B-S1's answer to question 7, as amendment 22 keeps H9 for R35 and R39. The task has ended, and the file is B-S1's from this row's commit on. The tests follow B-S1's interface (section "Decisions received") and come before B-S1's code. **R24, `fork_skipped`** (stage d0): when the folded build's `skips` is not empty, `d0_arguments` raises `ForkSkipped`, after the fold and the check of a drawn reflux return and before every other check. It asks one question per skip, in the skips' order. **R26, `no_template`** (stage loop): `stop_on_other_order` stops, after `long_order` and `reaction_part`, on each unit whose type has no template. It asks one question per unit, sorted by name. **The builds.** For R24: the stand-in shapes of `test_spec_loop_reflux_fold.py` (column Q1, tee Q2; streams W1 to W5; names U1 and N1 on), with a valve Q7 (U7), a stream W9 (N9) and three skips in this order:<br>- Q8 and W9: Q8 is no unit, so its `unit_name` is null;<br>- Q7 and W8: W8 is no stream of the build, so its `stream_name` is null;<br>- Q7 and W9.<br>Their reasons are two of the fork template's `SKIP_REASONS`. Stage d0 runs through `test_spec_loop_fold_wiring.py`'s `run_stage_d0` and `FoldSession`. For R26: records of units U1 to U12, written by hand, and stage loop on H8's neutral chain with one unit more in D0's record, N-Q9 of type `expandop`. The types without a template are `expandop` and `heatexop` (both in the fork template's `TYPES`) and `feed`. **The rules shown, one per test**:<br>- (1) the stop: its class, its code, its questions in the skips' order and a message naming each skip. The build is the plain shape, whose return W4 the fold takes;<br>- (2) without skips, the same build gives D0's arguments, with the fold of W4;<br>- (3) the stop comes before every later check: `unsupported_unit`, `too_many_columns`, `energy_units_differ`, `two_column_feeds` and `untraced_product`. Each is reached by the same build without its skips (the control);<br>- (4) a return the fold does not take keeps its own stop, `drawn_reflux_return`: a heater on the way; a skip of the returned stream (the fold's `not_in_ir`); no step 7 and step 9 (the check of a return left in the build). The plain shape with the same skips stops `fork_skipped`;<br>- (5) through stage d0: exit 6 and `questions.json` with the stop and the questions; no session start, no D0, no fold folder, and the fork's files unchanged. The control: the same record without skips is folded on HYSYS;<br>- (6) `no_template` is a `LoopStop`. Its questions are sorted by unit name (the record lists U4 before U3), and its message names the units and their types in that order;<br>- (7) the order `long_order`, `reaction_part`, `no_template`;<br>- (8) a record of the ten templated types and a Recycle passes. One unit more of `expandop`, `heatexop` or `feed` stops;<br>- (9) through stage loop: exit 6 before HYSYS (no session, no `work.hsc`), and `questions.json` with the stage `loop`, the stop and N-Q9's question. | **The test file.** `tests/optim/test_spec_loop_named_stops.py` has 9 tests (17 cases). It imports the stand-ins named in the row and edits no existing file. **Failed first.** On clean exports of `877380f` and of `3e87af0`, each with the file added (23:13:36 to 23:13:52 UTC), 17 failed, with 0 errors. Each case fails at its assertion of the new behaviour, after its controls have passed: `assert None == 'fork_skipped'` where no stop is raised; the later check's own code in (3); `assert 0 == 6` in (5) and (9); and `assert None == 'no_template'` in (6) to (8). **With a minimal implementation** in a scratch export of `3e87af0` (never committed; 22 lines in `d0_driver.py`, 23 in `stage.py`), 17 passed. Nine wrong variants of it were each caught by the tests' own assertions, one at a time:<br>- the skip check before the fold, or after `too_many_columns`;<br>- the questions sorted; a non-unit's `unit_name` as its key; `stream_name` defaulting to its key;<br>- `no_template` before `reaction_part`; its units sorted by type; `feed` counted as a template; `recycle` not allowed.<br>The selection on that export, from 23:08:47 to 23:10:56 UTC: 873 passed, 15 skipped, 4 xfailed, 0 failed. **Token audit**: P-S1's list (`no_cs4_tokens.txt` at `5da8789`, 98 tokens), matched by the audit's own `Matcher`, finds nothing in the file. **The required selection**, `pytest tests/optim -q -k "spec_loop or hysys_com_facts or fake_hysys or crop_oracle2 or compare_oracle2"`, in this folder on `3e87af0` with the file added, from 23:08:47 to 23:10:44 UTC: 856 passed, 15 skipped, 4 xfailed, and this file's 17 failed. **Lint**: `ruff check` and `ruff format --check` are clean on the file. | `c1a905d` |
| H9 | **Stand-in tests of R35 and R39** (amendment 22, 22.8, items 4 and 9). They follow B-S1's interface (`B-S1.md`, section H9, at `cbd074b`) and the advising session's ruling on R39, with the test of "returns 0.0 in no tree" that B-S1 asked for (section "Decisions received"). They come before B-S1's code. **R35, the keys of the start pair**: `stage.keys_of(component, boiling, feed_z)` takes the heavy key among the components present in the column's feed (`feed_z[c] > 0`). A component absent from it (fraction 0, or not given) is never the heavy key, and `no_heavy_key` stops a feed with nothing above the product. **R39, the free rounds' try length**: `builder_try_s()` is the pin's `deadline_s` for `builder`; without the harness it raises `stage.HarnessMissing`, a `RuntimeError`. `LoopDeps.builder_try_s` (default None), when given, is the try length. With the agents off it is 0 and the pin is not read. `__main__.agent_seam` passes the pin's value. **The cases**, all made up: for R35, components c1 to c5 boiling at 10, 40, 60, 90 and 130 C with the product c2, and H8's neutral case (the product Alpha at 20 C, Beta at 70 C with a fraction of 0 in the feed, Gamma at 120 C); for R39, a stand-in harness in `sys.modules` whose pin gives 123.0 s, a try length of 45.0 s in the deps, and stage `loop` on the stage test's chain (`test_spec_loop_stage.py`) with its stand-in `run_agent`. **The rules shown, one per test**:<br>- (1) a component absent from the column's feed is never the heavy key, in three forms: c3 at 0 or not given (the heavy key is c4), and c3 at 0 with c4 not given (c5). The control: c3 at a trace (1e-6) is the heavy key, with no threshold;<br>- (2) no component of the feed boils above the product: `no_heavy_key`, a `LoopStop`. The control: c5, the case's highest, as the product;<br>- (3) in the stage, the column feed's fractions decide: with Beta absent, `start_pair.json` holds the keys Alpha and Gamma, alpha = 1 + (120 - 20) / 50 = 3, R = 1.5 / (3 - 1) = 0.75 and D = 100 × 0.38 / 0.95 = 40 kgmole/h;<br>- (4) `builder_try_s()` gives the pin's 123.0 (the control). Without the harness, its module or its package None in `sys.modules`, it raises `HarnessMissing`, a `RuntimeError`, and the pin is not asked again;<br>- (5) `LoopDeps.builder_try_s` is a field whose default is None;<br>- (6) a try length in the deps is `FreeRounds`' `try_s`, 45.0, and the pin is not read. The control: none given, the pin's 123.0;<br>- (7) with the agents on and the harness missing, no `FreeRounds` is made with a `try_s` of 0: the run stops on `HarnessMissing` before any round (no `pass_test`, no `rounds.jsonl`), at the error exit 8. The control: the agents off, `try_s` 0.0 and the pin not read;<br>- (8) `agent_seam` gives `builder_try_s`, the pin's 123.0. | **The test file.** `tests/optim/test_spec_loop_r35_r39.py` has 8 tests (11 cases). It imports the stand-ins of `test_spec_loop_stage.py` (its fixture `chain`, as `stage_chain`) and of `test_spec_loop_general_case.py` (`neutral_chain`, `THREE`), and edits no existing file. **Failed first.** On a clean export of `ee558be` with the file added (00:14:50 to 00:15:16 UTC), 11 failed and 0 errored, each at its assertion of the new rule after its controls passed: in (1) and (2), today's heavy key c3; in (3), `['Alpha', 'Beta']`; in (4), the 0.0 returned; in (5), no such field; in (6), the run's `TypeError` (`LoopDeps` refuses the keyword `builder_try_s`); in (7), "a FreeRounds was made with try_s [0.0]"; in (8), no key `builder_try_s`. In this folder on `ee558be`, with B-S1's uncommitted edits that these tests do not reach, they failed at the same lines (00:12:25 to 00:12:39 UTC). **With a minimal implementation** in a scratch export of `ee558be` (never committed; 34 lines added and 6 taken out in `stage.py`, 1 line added in `__main__.py`), 11 passed. Fourteen wrong variants of it were each caught by the tests' own assertions, one at a time (00:16:04 to 00:19:07 UTC):<br>- `keys_of` ignoring `feed_z`; a component not given counted as present; a threshold of 1e-3; the heaviest present component instead of the next;<br>- the stage passing only the product's fraction, or counting every component of the case;<br>- `builder_try_s` returning 0.0; `HarnessMissing` not a `RuntimeError`;<br>- the deps' try length ignored; the pin read although the deps give one; the pin read with the agents off; the stage falling back to 0.0 on `HarnessMissing`; the field's default 0.0;<br>- `agent_seam` passing no try length.<br>**Token audit**: P-S1's list, matched by the audit's own `Matcher`, finds nothing in the file: the list at `5da8789` (98 tokens), and the list at `0f76395`, the head of `sprint/int-gen-1` at 00:28 UTC (107 tokens; the list last changed in `6b72859`). **The required selection**, `pytest tests/optim -q -k "spec_loop or hysys_com_facts or fake_hysys or crop_oracle2 or compare_oracle2"`:<br>- on the clean export of `ee558be` with the file added, from 00:16:17 UTC (138 s): 874 passed, 15 skipped, 4 xfailed and 12 failed. The failures are this file's 11 and the other helper's failing-first test of `END_RESERVE_S` (`39dc29d`);<br>- on the clean export of `ee558be` with the minimal implementation, from 00:18:38 UTC (119 s): 867 passed, 15 skipped, 4 xfailed and 19 failed. This file's 11 pass. The 19 are the test of `END_RESERVE_S` and 18 tests that pass today: 17 of `test_spec_loop_stage.py`, whose runs end on `HarnessMissing` (the agents on, no harness on this branch, no try length in the deps), and one of `test_spec_loop_command.py`, whose stand-in harness has no `pin_entry_for` (section "State");<br>- in this folder, on `a127093` with this file and the other helper's uncommitted edit of `test_spec_loop_r38_end_reserve.py`, from 00:20:44 UTC (115 s): 877 passed, 15 skipped, 4 xfailed and 13 failed. The failures are this file's 11 and two of the other helper's tests of R38, which were not committed then and failed in that run;<br>- on a clean export of `a127093` with the file added (00:21:28 to 00:23:01 UTC): 11 failed at the same lines; with the minimal implementation, 11 passed, and the stage's and the command's test files gave 18 failed and 73 passed. Each of the 17 failing stage tests' runs logged `stage_error` with the class `HarnessMissing`;<br>- on a clean export of `a127093` with the file and only R35's part of the minimal implementation (`read_feed_fractions`, `keys_of` with `feed_z`, and the stage's call), from 00:24:13 UTC (124 s): 880 passed, 15 skipped, 4 xfailed and 6 failed. The failures are this file's six cases of R39; its five cases of R35 pass. So R35 changes no other test of the selection;<br>- in this folder on `2bdc7ae`, the head at the commit, with the file added. The file alone: 11 failed at the same lines (00:27:23 to 00:27:33 UTC). The selection, from 00:27:33 to 00:29:24 UTC (107 s): 877 passed, 15 skipped, 4 xfailed and 11 failed, all this file's. The other helper's R38 file, edited again at 00:29:41 UTC, was collected as committed. Nothing else in the folder was uncommitted but this note and an untracked `.hsc` file that is not H9's.<br>**Lint**: `ruff check` and `ruff format --check` are clean on the file. **Closed**: B-S1's code is `4487001`, and the 11 cases pass on it (B-S1's message of 00:59 UTC). | `21649cc` |

## How B-S1 wires `--web`

1. **`__main__.py`.** The flag `--web` makes the run open-book.
   - C-R's `tools/sprint/run_case.py` (`origin/sprint/c-r-rehearsal`, `c056f8c`) already passes `--web` to the stage `loop`, after `--agents`. It also writes `"book": "open"` into `run_case_command.json`.
   - `agent_seam` gives `_harness.AgentContext(log_dir=..., live=..., book="open")`. The harness records the book in each call line.
   - The stage's deps get `web=True`.
   - Without `--web`, nothing below runs.
2. **`stage.py`, `run_stage`: the book.**
   - Use `Door(..., book="open" if deps.web else "closed")`.
   - The two records that write `"book": "closed"` today (lines 1279 and 1358) should write the run's book.
   - Once a value has origin web, P-S1's audit, rule (e), needs `"book": "open"` in each of these files that exists: `run_case_command.json`, `base/handover.json` and `loop/<id>/loop_result.json`.
3. **`stage.py`: the call.** It goes after `calls_made = list(first.call_ids)` and before the pre-round's `door.write`:

   ```python
   web_items: list[DoorItem] = []
   if deps.web:
       from ..web_wrapper import EndpointTransport, WebWrapper  # noqa: PLC0415

       named = {p.slot for p in first.proposals}
       open_slots = [i for i in instances if i.id not in named and <one number>]  # point 4
       searches = web_values.plan(
           deps.run_agent, open_slots, call_id=calls_made, ctx=deps.agent_ctx
       )
       wrapper = WebWrapper(
           folder.path,
           block_case=<the case's part of the block list>,
           transport=EndpointTransport(model=<the run's pinned model>),
       )
       pages = web_values.gather(wrapper, searches, Path(folder.path) / "web", log=log)
       kept, refused = web_values.values(
           deps.run_agent, open_slots, pages, call_id=calls_made, ctx=deps.agent_ctx, log=log
       )
       by_id = {i.id: i for i in instances}
       for k in kept:
           p = by_id[k["slot"]].proposal(k["value"], "web", k["ref"])
           web_items.append(
               DoorItem(
                   p,
                   slot_for(p.object_kind, p.member, p.access, p.slot),
                   k["reason"],
                   by="builder",
                   call_id=kept.call_id,
               )
           )
       # each refused answer counts as a refused try: len(refused)
   ```

   - The pre-round then writes its own items plus `web_items`.
   - The door writes each web item under its own `by` and `call_id`: `writer.py` lines 611 to 612 and 761 to 762 take `item.by` and `item.call_id` when `item.by` is set.
   - The door already refuses `web` in a closed-book run and an empty `ref`.
   - The wrapper's keyword is `block_case`, as in C-R's constructor at `efd0b15` of `sprint/int-gen-1`, read at 03:00 UTC on Thu 3 Dec. Its general part defaults to `GENERAL_PART`, the shipped `web_block_general.txt`.
     - Until amendment 24 (24.5, item 3), this sketch had `block_list=`, the name before C-R's `de0550b`.
     - The form of the two parts is in C-R's note, section "The web wrapper's functions". This session did not read it.
4. **Which slots are open.**
   - In a fallback fill, `first.questions` holds them, each with `slot`, `object`, `quantity` and `unit`. `plan` and `values` take these mappings too.
   - In an LLM fill, `first.questions` is empty (`values_agent.py` line 709). Take the instances that no proposal names.
   - In both cases, leave out:
     - a slot of a group that is already filled;
     - a slot that the DEFAULT sheet leaves to HYSYS (`keep_hysys_default`);
     - a slot whose value is a code, such as `condenser_type`;
     - a list slot such as a composition. No page prints the case's own feed, and the call is not told the list's order.
5. **Calls.**
   - `plan` and `values` each append their call's id to `calls_made`, so `calls_used = len(calls_made)` counts them among the 40.
   - `plan` makes no call without an open slot. `values` makes no call without an open slot or a page.
   - `kept.call_id` is the values call's id, or None when no call was made.
6. **Deadline (optional).** Pass `deadline_at=time.monotonic() + <seconds>` to bound the searches and fetches within the stage's own deadline.
7. **Before a live run.**
   - Until amendment 17 and the block list, `EndpointTransport` refuses without the live switch, and `WebWrapper` without a block list raises `BlockListMissing`.
     - At `efd0b15`, it raises `BlockListMissing` for either part that is not given, is not a file, is not UTF-8 or holds no entry.
   - The stage's tests can use `StandInWrapper` and `StandInHarness` from `tests/optim/test_spec_loop_web_values.py`.

## How B-S1 wires H6 (the start rule for a product at the bottom)

1. **Where.** `stage.py`, `column_action`, for a product whose draw is at the bottom: the side that the stop `product_not_overhead` reads from the fork build's column products. For a product at the top, the top rule (`keys_of`, `start_pair`) stays as it is.
2. **The feed.** The rule needs the column feed's whole composition. Today `read_feed` reads one component's fraction. Read every fraction and pair it with the component order: `z = dict(zip(case.component_order, ComponentMolarFractionValue))`. Read the molar flow as now.
3. **The calls**, with `boiling`, the stage's normal boiling points of every component of the case, as for the top rule (the rule reads only the present components' points):

   ```python
   light, heavy = start_rule.bottom_keys(component, z, boiling)
   z_lighter, z_heavier = start_rule.bottom_sides(z, boiling, light, heavy)
   alpha = case_basis.alpha_from_boiling_points(boiling[light], boiling[heavy], top)
   pair = start_rule.bottom_start(
       flow, z[light], z[heavy], purity,
       z_lighter=z_lighter, z_heavier=z_heavier, alpha=alpha, case_basis=case_basis,
   )
   ```

4. **The start goals.** `column_step.fallback_params` takes its goals from `templates.start_pair`. For the bottom rule they are `{"reflux_ratio": pair["reflux_ratio"], "distillate_rate": pair["distillate_kgmole_h"]}`. The start pair stays `START_PAIR`: the distillate rate and the reflux ratio. Take `rule_refs` from `pair["rules"]`, as now.
5. **The record.** Today `start_pair.json` writes `"z_light": z` and `"x_distillate": purity`. For a bottom product those would hold the heavy key's fraction and the bottoms' purity under the wrong names. For the bottom side, write instead:
   - `"side": "bottom"`, `"keys": [light, heavy]` and the feed's `z`;
   - `"z_lighter"`, `"z_heavier"` and `"x_bottoms": purity`;
   - `"alpha"`, the keys' `"boiling_points_C"` and `"top_kPa"`;
   - `**pair`, whose five keys do not collide with these.
6. **Stops.**
   - Catch `start_rule.StartRuleError` before the handler of `(*basis_errors(case_basis), ValueError)`, since it is a `ValueError`.
   - Turn it into `LoopStop(error.code, str(error), [question]) from error`. Give one question for the start goals, the distillate rate and the reflux ratio to start from, as `product_not_overhead` asks.
   - Its codes are in `start_rule.CODES`. `pure_distillate` is the stop of your answer to question 5.
   - `case_basis`'s own errors still go to `start_pair_basis`.
7. **The final pair** stays `FINAL_PAIR`: the purity with the reflux ratio. The purity is on the traced draw, here the bottoms (`d0_driver`; B-S1's).
8. **Stand-ins for the stage's tests.** `StandInBasis` in `tests/optim/test_spec_loop_start_rule.py` records `default_reflux`'s calls and answers a fixed ratio. The worked examples there give feeds with their expected B, D and x_D.

## Budgets and caps

This is the list of amendment 21, 21.3, point 1, for B-S1's list. Every row is a limit of H3's web path, `sketch2sim/optim/spec_loop/web_values.py`. It was read at `c25ca2a`, whose file is byte for byte the one in the build 5da8789, and the line numbers are of that file. Nothing here changes before the advising session's word (21.3, point 2).

- **They act only on an open-book run.** The web path runs only with `--web`, and the stage refuses `--web` until it calls this path (B-S1's task 9). So none of them has been reached outside stand-in tests, and none has ended a run.
- **None of them can end a run.** Each one only shortens the web step. The build run goes on with the values it has, and an open slot stays open for the stage's next try.
- **No value has been measured**, since no open-book run has been made. So each one's proposal for cs4 is its present value (21.2, point 4), until an open-book run on cs4 has been measured or the advising session names a number. Such a run's web log (`<run>/web/web_log.jsonl`) gives the searches, the fetches and the pages to measure.

| Name | Value | Where it is set | What it protects against | When it is reached | Proposed for cs4 |
|---|---|---|---|---|---|
| `MAX_SEARCHES` | 5 searches per build run | Line 78. It is the default of `plan` (line 316) and of `gather` (line 550). `validate_plan` checks it (lines 263-264) and `gather` cuts to it (line 569). No flag sets it. | Requests without end. It equals C-R's `web_wrapper.MAX_SEARCHES` (5 at 5da8789), so that a plan never asks more than the wrapper serves. | A plan with more searches is refused whole. On the harness's fallback, `plan` gives no search (line 343). | 5, until measured. It changes only together with C-R's cap, which is in C-R's list. |
| `MAX_PAGES` | 10 fetches per build run | Line 80. It is the default of `gather` (line 551), checked at line 617. No flag. | Fetches without end, and a values prompt too long. It equals C-R's `web_wrapper.MAX_FETCHES` (10 at 5da8789). | `gather` makes no further fetch (a failed fetch counts). The values call sees the pages saved so far. | 10, until measured, together with C-R's cap. |
| `QUERY_CHARS` | 200 characters per query | Line 82, checked at lines 275-276. | A query that carries more than a few plain words to the search service. It is a check of the plan, not a budget. | The plan is refused whole, as for `MAX_SEARCHES`. | 200. |
| `PAGE_CHARS` | 15 000 characters of each page's text | Line 84. It is the default of `values` (line 832), applied by `_cut` (lines 710-716). No flag. | A values prompt longer than one call reads well: at most about 10 × 15 000 characters. | The page's text is cut at a space before that point. A value printed further down is not seen (section "Known limits"). | 15 000, until measured. |
| `QUOTE_CHARS` | 300 characters per quote | Line 86, checked at lines 803-804. | A quote so long that it no longer ties the value to one place on the page. It is a check of each answer, not a budget. | That answer is refused, and the stage counts it as a refused try. | 300. |
| `deadline_at` | None of its own | A keyword of `gather` (line 554), checked before each search and each fetch (lines 587-589 and 621-623). | A web step that runs past the stage's deadline. | No further request is made (event `web_deadline`), and `gather` returns the pages it has. | The stage's deadline, which is in B-S1's list (the wall deadline of stage `loop`). |

- **The calls.** `plan` and `values` make one `builder` call each per build run. Both count in the stage's cap of 40 calls of `reader` and `builder` per builder run (amendment 10), which is in B-S1's list. The tries and the budget of each call belong to B-S2's harness and are in B-S2's list.
- **The wrapper's own limits** are C-R's to list. At 5da8789, `sketch2sim/optim/web_wrapper.py` also sets `MAX_HITS` 10, `SEARCH_TIMEOUT_S` 300, `SEARCH_MAX_OUTPUT_TOKENS` 8000, `FETCH_TIMEOUT_S` 30 and `MAX_PAGE_BYTES` 10 000 000 (lines 123 to 134, read only).
- **Not a limit in this sense:** the cut of a logged error text at 300 characters (line 492). It cuts no step.
- **H6** (`start_rule.py`) has no budget, cap, count limit or deadline. Its stops are the rule's own (the codes of `StartRuleError`), not limits. `case_basis.default_reflux` is C-CB's.
- **The answers** (amendment 22, 22.4):
  - Item 19, the web limits: kept until an open-book run is measured. Rule 24 covers them in the one open-book mechanics run on cs4's separation section (part P18), which is never a result (Haochen's point 9).
  - Item 6, the 40 calls: 40 until a build run with free rounds is measured. Then the advising session raises the cap to three times the measured use, without asking again (Haochen's point 5).
  - Item 18, the fill's two calls without a budget: kept, and measured in P5 and P6.
  - So nothing in this list changes in code.

## Known limits

H9:

- **The interface to the letter, and a little beyond it** (for B-S1 to object to):
  - R35's three tests of `keys_of` become two tests and their controls. The trace (1e-6, present all the same) passes on today's code, since today's rule ignores the feed, so it cannot fail first: it is the control inside the test of the absent component. The absent component comes in three forms: a fraction of 0, not given, and two absent in turn.
  - R35 in the stage: a test beyond the three, on H8's neutral case with Beta at a fraction of 0 in the feed. It holds the stage to `feed_z` as "the column feed's mole fractions as the stage reads them before the start pair", through `start_pair.json`.
  - B-S1's third test of R39 (no try length in the deps: `FreeRounds` gets the pin's 123.0) passes on today's code. It is the control of the precedence test, whose second run gives 45.0 in the deps. That test also holds that the pin is not read when the deps give a try length.
  - The missing harness comes in two forms for `builder_try_s()`: its module None in `sys.modules`, the interface's form, and its package None. The stage tests set both, so that either form of import fails.
  - The test of "returns 0.0 in no tree" holds the command's error exit (8) and the class `HarnessMissing` among the classes that the run's log names. That is what the command does today with any error that a stage raises (event `stage_error`). Before any round means: no `pass_test` event and no `rounds.jsonl` in that run.
  - `__main__.agent_seam` is held to give the pin's value under the key `builder_try_s`, the field's name, which `stage_loop` passes on to `LoopDeps`.
- **How the tests reach code that is not there yet.** `keys_of` is called with `feed_z` only when it has a parameter of that name; today's is called without it. So another name for the parameter fails the R35 tests at their assertions, and the message prints the signature. `HarnessMissing` is read with `getattr`. A try length in the deps reaches the stage through `hooks.loop`, as the stage test's stand-ins pass the deps: today `LoopDeps` refuses the keyword, and the run's error shows in the assertion's message.
- **Stand-ins.** The harness is a stand-in module in `sys.modules` (`pin_entry_for`, `AgentContext`, `run_agent`). No test reads the real pin, so none skips (the ruling's `importorskip` is for a test that does). The R39 stage tests run on the stage test's own chain (`test_spec_loop_stage.py`, imported as the fixture `stage_chain`), with its stand-in `run_agent` for the agents on. They run stage `loop` twice on one chain, each run with its own run id and loop folder. `FreeRounds` is wrapped in the stage's module to see each `try_s`.
- **Not covered**: a try length given in the deps with the agents off (the interface says both "when it is given, the stage takes it" and "with the agents off the try length is 0"); the product absent from the column's feed (the interface asks nothing of the light key); two components that boil at one temperature; a column feed whose composition cannot be read; the real pin on `sprint/int-gen-1`.

H8b (called H9 in B-S1's message of 22:58):

- **The interface to the letter.** The tests hold B-S1's message as written: the codes, the class `ForkSkipped`, each question's keys exactly (a question with one key more fails), the skips' order and the sort by unit name. `asked` is free text and is checked only to be non-empty text. The messages are checked by substrings: each skip's unit key and stream key; for `no_template`, the units and their types, in the units' sorted order.
- **Stand-ins.** Stage d0 runs with the fold-wiring test's stand-ins: a recorder in place of D0 and its `FoldSession`. Stage loop runs on H8's neutral chain, where the expander N-Q9 is in D0's record only, not in the fake flowsheet: the stop comes before anything reads it.
- **Borrowed helpers.** The file imports stand-ins of `test_spec_loop_reflux_fold.py` (the other helper session's), `test_spec_loop_fold_wiring.py` (B-S1's) and `test_spec_loop_general_case.py` (H8's), as the fold-wiring test imports the first. A rename in one of them stops this file at collection.
- **Not covered**: the stops of stage d0 before `d0_arguments` (an unreadable build, no basis block), which come before the fold; a skip on a column, which the fork's template refuses; a unit of D0's record without a `"type"`, of which the interface says nothing.

H8:

- **The stand-ins converge readily.** The loop's fake column converges whenever three active specifications have feasible goals, and `case_basis` is a stand-in with made-up arithmetic. So the tests show the stage's rules on a neutral case: which values go where, by which rule. They show no hard separation and none of C-CB's numbers.
- **One shape of case.** One heater and one column with a partial condenser, the agents off (the fallback fill, the fixed menu). A total condenser, a cooler, a pump, a free round of the builder and a mass feed are not covered here. B-S1's chain tests cover the agents and the free rounds on the development case's section.
- **Two components in the base case**, as the advising session asked. The variant with three components covers R14's "two components heavier than the light key".

H6:

- **The reflux rule sees two keys.** `default_reflux` sees the column as its two keys. So the lighter components in the distillate count in x_D as if they were heavy key.
  - With many of them, x_D falls to or below the vapour in equilibrium with the feed, and `default_reflux` refuses the start (`SeparationError`, which the stage turns into `start_pair_basis`).
  - In the tests, x_D = 11/15 with z_L = 0.3 passes at alpha = 3 and is refused at alpha = 8.
- **A pure distillate stops** (`pure_distillate`). That is every column whose feed holds nothing lighter than the light key, a binary column among them. It is a stated limit, on the advising session's word (section "Decisions received"). That session's full word comes in its next amendment.
- **Presence is exact.** A component is present when its fraction is above 0, with no threshold, since a threshold would be a new constant. So a trace counts: as the light key when it boils next below the product, and in `z_lighter`. A lighter trace too small to move x_D below 1 in a float gives `light_fraction_out_of_range`.
- **The fractions are not checked to sum to 1**, since a tolerance would be a new constant. `bottom_sides` sums them as given.

H3:

- **PDF pages are skipped.** A PDF, or any page that is not text, is skipped by its content type. P-S1's audit matches a saved page's bytes as text, and a PDF's text sits in compressed streams. Reading one would need a package, and nothing is installed.
- **No conversion.** A value is kept only as the page prints it: no unit conversion, arithmetic or rounding. A page that prints the value in another unit gives nothing.
- **Page length.** The values call sees at most 10 pages, each cut at 15 000 characters. A value printed further down a long page is not seen.

## Read, and not read

- **Read on this branch:**
  - `B-S1.md`: H3, H6 (at `d39f08b`), the rules for a helper, "Decisions received", "Answers to the helpers' questions" and the RESUME block. At `c99ba3c`, for question 7's answer: the lines that a search for "H8b", "H9", `r35_r39` and `named_stops` finds, its section H8b, and the start of its section H9 (its source, its file and R35's interface);
  - for H3: `values_agent.py`, `proposals.py`, `templates.py`, `writer.py`, `stage.py` and `__main__.py`, all read only;
  - for H6: `templates.py` (`start_pair`), `stage.py` (`keys_of`, `start_proposals`, the column part's action), `column_step.py` (`fallback_params`, `goal_refs`), `case.py` (`TEMPLATE_SPEC_NAMES`) and `d0_driver.py` (`D0DriverStop`), all read only;
  - for H8, all read only, mostly at `abf1dc8` in a scratch export since B-S1 was editing this folder: `stage.py` (`LoopDeps`, `run_loop_stage`, `read_feed`, `overhead_draw`, `keys_of`, `start_proposals`, `basis_errors`, the column part's action and calls), `__main__.py` (`Hooks`, `main`, `stage_d0`, `stage_loop`, `find_build_case`), `d0_driver.py` (`read_fork_build`, `d0_arguments`, `utility_for`, `utility_without_outlet`, `answered_outlet_temperature`, `match_stream`, `match_unit`, `condenser_type`, `load_basis_block`, `resolve_package`, `energy_name`, `D0Arguments.record`), `case.py` (`case_from_d0`, `answers_by_slot`, `_label`, `overhead_of`, `unit_labels`), `templates.py` (the slots), `values_agent.py` (`fallback_fill`), `column_step.py` (`fallback_params`, `_read_goal`, the condenser temperature's `keep_hysys_default`), `answers.py` (the format's tables, `load_answers`), `defaults.csv`, `completion.py` (`PREFLIGHT_ITEMS`); the tests and stand-ins `test_spec_loop_stage.py` (the chain fixture, and B-S1's neutral tests of `product_not_overhead`), `b_s1_helpers.py`, `fake_spec_flowsheet.py`, `standin_fork_build.py`, `test_spec_loop_answers.py` (its made-up sheet), `test_spec_loop_templates.py` and `test_spec_loop_column_step.py`. The settings template's utility rows were read through `d0_driver.utilities_from_workbook`.
  - for H9, all read only, at `cbd074b` and `ee558be` (the code is the same at both): `stage.py` (`LoopStop`, `LoopDeps`, `PlainChooser`, `builder_try_s`, `read_feed`, `overhead_draw`, `keys_of`, the column part's action up to the start pair, the making of `FreeRounds`, `run_loop_stage` from its session start and its `except` clauses), `free_rounds.py` (`FreeRounds`' fields, `try_s` and its one use), `__main__.py` (`error_record`, `stage_loop`, `agent_seam`, the end of `main` with its event `stage_error`, and a search for `run_id`), and `B-S1.md` (section H9, and the lines that a search for "H8b", "H9", `r35_r39` and `named_stops` finds); the tests `test_spec_loop_stage.py` (its module text, `Outcome`, `STOP`, `Harness`, `seed_from`, `chain`, `_log`, `_passes`, `_loop_end`, `_jsonl`, the test with the agents off, `_split_reads_back_different`, `_result` and two tests of the free rounds), `test_spec_loop_command.py` (`_harness_importable` and the test of the stand-in harness), `test_spec_loop_general_case.py` (its constants, `neutral_sheet`, `neutral_chain`, its helpers and its tests (6) and (7)), `standin_fork_build.py` (`no_real_hysys`) and `fake_spec_flowsheet.py` (the lines of `session` and `open` that a search finds). B-S1's uncommitted edits in this folder (`END_RESERVE_S` in `stage.py`, the switch back in `free_rounds.py`) were seen in `git diff`, not used: the tests' evidence comes from clean exports of `ee558be`. At `2bdc7ae`, the other helper's commit message and the names of the files it changed (`git diff --stat` from `a127093`), not the files.
  - for H8b (then called H9), all read only, at `877380f` in a scratch export (the code is the same at `3e87af0`): `d0_driver.py` (`D0DriverStop` and its subclasses, `ForkBuild`, `read_fork_build` with `_PARAMS` and `_read_call`, `reflux_returns`, `RefluxReturn.question`, `fork_fold`, `d0_arguments` up to its loop over the columns, `_check_energy_units`, `match_stream`, `write_questions`, the type sets), `reflux_fold.py` (its module text, `FoldResult.stop`, `_trace`, `_ir_problems`, `_verdict`, `_fold`, `fold_returns`), `stage.py` (`LoopStop`, `fork_record`, `stop_on_other_order`, `run_loop_stage` up to its stop handler), `case.py` (`case_from_d0`), `templates.py` (the keys of `TEMPLATES`) and `__main__.py` (`stage_d0`, `_fold_on_hysys`, `stage_loop`); the tests `test_spec_loop_fold_wiring.py` (its stand-ins, `run_stage_d0` and the test of a named stop), `test_spec_loop_reflux_fold.py` (`shape`, `script`, `ir_of`, `record`, `sheet_of`, `basis_of`) and `test_spec_loop_stage.py` (its two tests of `stop_on_other_order`); the fork template `sketch2sim/instructions/hysys_template_base.py` (`skip` and `SKIP_REASONS`, and by a search the type names `expandop` and `heatexop` in its `TYPES`).
- **Read on `origin/sprint/dec7` at its head when read**, by `git show`:
  - `RULES.md` (for H6 at `4c2bd19`: section 3 and section 4, the row of B-S1's helper sessions);
  - `briefs/AMENDMENTS.md`: amendments 13, 14 and 16; for H6, amendment 20 at `4c2bd19`; amendment 21 at `cbbfdaa` (21.1 to 21.4); amendment 21A at `cbbfdaa` (its opening paragraphs, 21A.1, 21A.2, 21A.5, 21A.6, 21A.9, 21A.10, 21A.11 and 21A.12; not 21A.3, 21A.4, 21A.7 or 21A.8); for H8, R14 and R21 (21A.6, items 10 and 17) again, from this session's copy of that read;
  - `STRUCTURE.md`: sections 7 and 9.
  - at `ea83504` (committed at 23:12:03 UTC; read after 23:16:24 UTC):
    - amendment 22: its two opening paragraphs, 22.1, 22.3, 22.4, 22.7, 22.8, 22.12 and 22.13. Not read: 22.2, 22.5, 22.6, 22.9, 22.10 and 22.11.
    - `RULES.md`: the lines found by a search for "helper", "marker" and "HYSYS_IN_USE". These are, in section 4, the rows of A-S2, the helpers, C-R and R-S1, and the line on progress notes; in section 5, the marker's boxes; in section 6, the bullets on tests while HYSYS runs and on the working folder, and item 9; in section 8, the line on sessions per account.
  - at `4521c93` (committed at 23:56:05 UTC; read at 00:01 UTC on Thu 3 Dec), for H9: `RULES.md`, the lines that a search for "helper", `r35_r39`, `named_stops`, "H8b" and the section headings finds, and section 4's row of the helpers in full. Amendment 23 was not read.
  - at `5a671df` (committed at 00:56:55 UTC on Thu 3 Dec; read from 01:02 UTC), on the advising session's message of about 00:58 UTC: amendment 23's opening paragraph, the headings of its sections, 23.1, 23.4, 23.5, 23.8 (its opening paragraph, B-S1's list and the list of B-S1's two helper sessions) and 23.11. Not read: 23.2, 23.3, 23.6, 23.7, 23.9 and 23.10. Of 23.8's lists of the other streams, only the first 110 characters of some of A-S3's and B-S2's lines, printed by the search for B-S1's list.
  - at `10beff7` (committed at 02:49:22 UTC on Thu 3 Dec; read from 02:58 UTC), on Haochen's message of about 02:35 UTC:
    - the headings of `briefs/AMENDMENTS.md`, and amendment 24 in full (24.1 to 24.10; it came in `d28e8b4`);
    - `RULES.md`: its section headings and section 4 in full (it last changed at `5a671df`).
  - at `17245ba` (committed at 03:23:26 UTC on Thu 3 Dec; read from 03:33 UTC), on this session's timer:
    - amendment 25 in full (25.1 to 25.3);
    - by `cmp`, that the lines before it are the same as at `10beff7`;
    - by blob, that `RULES.md` is unchanged since `10beff7`.
  - at `aa07184` (committed at 03:56:28 UTC on Thu 3 Dec; read from 04:00 UTC), on B-S1's message of 03:59 UTC:
    - amendment 26 in full (26.1 to 26.11; it came in `daa0637`);
    - by `cmp`, that the lines before it are the same as at `17245ba`;
    - by blob, that `RULES.md` is unchanged since `10beff7`.
    - In the same file, the lines that a search for "helper", "while the task runs", "its task's files" and "helper session" finds, and those lines in full where they speak of the helper sessions' files: 16B, item H7, and 16B.7's (a), (b) and (c); 22.8; 23.5, item 5; 23.8, the opening of the helpers' list; 24.2, item 8.
- **Read on `sprint/c-r-rehearsal` at `4db99e1` and on `sprint/int-gen-1` at `efd0b15`** (their heads at 03:00 UTC on Thu 3 Dec), for amendment 24, 24.5, item 3. Read by `git show` and a search, in C-R's `web_wrapper.py`:
  - `WebWrapper.__init__`;
  - the lines that name `BlockListMissing`;
  - `BlockList.from_files`;
  - `GENERAL_PART`.
- **Read on this branch for the task of 26.6 and 26.7** (at `26db189` and before; all read only):
  - `d0_driver.py`: the module text, the stops, `skip_question`, `skip_questions`, `ForkUnit`, `ForkBuild`, `read_fork_build`, `_read_call`, `RefluxReturn`, `reflux_returns`, `_trace_to`, `fork_fold` and `d0_arguments`;
  - `stage.py`: `fork_record`, `WIRED_TYPES`, `built_type`, `listed_recycles`, `r_s1_steps` and `stop_on_other_order` up to its stop `reaction_part`, and the lines that a search for `D0DriverStop` finds;
  - `__main__.py`: `stage_d0` and `Hooks`;
  - `reflux_fold.py`: `_trace` and `WAY_TYPES`;
  - the fork template's `TYPES` around `recycle`;
  - the tests:
    - `test_spec_loop_named_stops.py`;
    - `test_spec_loop_reflux_fold.py`: its helpers up to `live`;
    - `test_spec_loop_fold_wiring.py`: `fork_run`, `fork_files`, `fold_folders` and `run_stage_d0`;
    - `test_spec_loop_d0_driver.py`: its test of `two_column_feeds` and the names of its helpers;
    - `test_spec_loop_command.py`, lines 180 to 200;
  - `B-S1.md`: the lines that a search for "third session", "26.6", "26.7" and `drawn_recycle` finds.
- **Read on this branch for amendment 24**:
  - H3's `test_spec_loop_web_values.py`, from line 886 to 911;
  - the commits that `git log -S block_list` finds for that file;
  - the lines that a `git grep` for `WebWrapper` and `block_list=` finds under `sketch2sim`, `tools` and `tests`;
  - at 03:33 UTC: the commits from `2f4fc17` to `e73dd38`, their messages and the names of the files they changed; `36ea6f4`'s diff of `test_spec_loop_web_values.py`.
- **Read on `sprint/int-gen-1` at `0f76395`** (its head at 00:28 UTC on Thu 3 Dec), for H9: P-S1's `tools/paper/audit_no_cs4.py` and `no_cs4_tokens.txt`, in a scratch export of those two files only, through the audit's own `Matcher`. The list's tokens were not printed.
- **Read on `sprint/int-gen-1` at `5da8789`** (its head when read), by `git show` and a scratch export, for H6:
  - C-CB's `case_basis.py`: `default_reflux`, `alpha_from_boiling_points` and `REFLUX_FACTOR`. It is the same file as on `origin/sprint/c-cb-case-basis`.
  - P-S1's `tools/paper/audit_no_cs4.py` and its list `no_cs4_tokens.txt`, through the audit's own functions (for H8, its `Matcher`). The list's tokens were not printed.
  - For amendment 21A, a second clean export, used only to run H3's and H6's test files (section "Decisions received"). Nothing else in it was opened.
  - For amendment 21, C-R's `sketch2sim/optim/web_wrapper.py`: only its module constants, by `git show` and a search (section "Budgets and caps").
- **Read on `sprint/int-gen-1` at `0172814`** (its head, the build of 15:57), by `git show` and a scratch export:
  - C-R's `web_wrapper.py`;
  - B-S2's `agents/_harness.py`;
  - P-S1's `tools/paper/audit_open_book.py`.
- **Read on `origin/sprint/c-r-rehearsal` at `c056f8c`:**
  - C-R's note `progress/C-R.md`;
  - `tools/sprint/run_case.py`, its flags.
- **Not read:** `FREEZE.md`; anything under `C:\work\test sets`; any test run folder; a publication of a test; a sprint file at an older commit; a folder `C:\work\S2S_handover_*`; a file of Claude's auto-memory; `.env`.
