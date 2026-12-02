# B-S1's helper session for H3, H6, H8 and H9 (machine B)

This is a helper session of B-S1 on machine B. It took H3 of `B-S1.md`, section "Tasks a second or third session on machine B could take, with their interfaces": the builder's web path for open-book runs, the flag `--web`.

Since amendment 20 it takes H6: the start rule for a product at the bottom (20.3, R1 (b); 20.8, item 3; `RULES.md` section 4, the row of B-S1's helper sessions; all read on `sprint/dec7` at `4c2bd19`, its head when read). It builds to the interface that B-S1 wrote in `B-S1.md`, section "H6" (at `d39f08b`). Its files: `sketch2sim/optim/spec_loop/start_rule.py` and `tests/optim/test_spec_loop_start_rule.py`.

Since the advising session's word of Wed 2 Dec, about 21:30 (through Haochen), it takes H8: stand-in tests of the general stage on a neutral case, for the outside reviewer's finding R14 (amendment 21A, 21A.6, item 10), in the scope of B-S1's message (section "Decisions received"). Its file: `tests/optim/test_spec_loop_general_case.py`. This note has no H7: B-S1 assigned none.

Since B-S1's message headed 22:58 UTC on Wed 2 Dec, it takes H9: stand-in tests of two named stops before HYSYS, for the outside reviewer's findings R24 (`fork_skipped`, stage d0) and R26 (`no_template`, stage loop) of amendment 21A, section "REVIEW_C", items 20 and 22. They are written to B-S1's interface, before B-S1's code (section "Decisions received"). Its file: `tests/optim/test_spec_loop_named_stops.py`. Amendment 22 (22.8, item 4) gives the name H9 to another task of this session, R35's stand-in tests and R39, which starts only when `RULES.md`, section 4, names its files (question 7).

It is the third build session on machine B's account. That rests on Haochen's word: Haochen started its card (`B-S1.md`, "Decisions received", about 16:00 UTC; `RULES.md` section 8).

It works in B-S1's folder `C:\work\Sketch2Simulation_FYR_fork` on `sprint/b-s1-spec-loop`. It edits only its own files and this note, and commits them by path (rules 1 to 8 of that section). It makes no model call, sets no model variable (amendment 16), makes no web request (stand-ins only) and starts no HYSYS.

## Questions for B-S1

7. **Two tasks named H9** (open). B-S1's message headed 22:58 gave this session "H9": the stand-in tests of R24 and R26, done in `c1a905d` (row H9). Amendment 22, 22.8, item 4, gives this session a task H9 too: R35's stand-in tests and R39. That one starts only when `RULES.md`, section 4, names its files.
   - (a) Which name should the R24 and R26 row carry? This note keeps "H9" until B-S1 answers.
   - (b) Will B-S1 name `tests/optim/test_spec_loop_named_stops.py` in its note, as its own file or as a helper's, so that the helpers' row can hold it? This session edits it no further until then.
   - (c) Which files does B-S1 name for amendment 22's H9 (R35 and R39)? This session starts when the advising session has entered them in `RULES.md`.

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

- **Amendment 22** (`sprint/dec7` at `ea83504`, its head when read, committed at 23:12:03 UTC). Read after 23:16:24 UTC (this session's clock read before the read): 22.1, 22.3, 22.4, 22.7, 22.8 and 22.12, as the message in this session's chat asked, and also its two opening paragraphs and 22.13. With it, `RULES.md` at the same head: section 4, the helpers' row, and section 6, the bullet on tests while HYSYS runs. For this session:
  - **A new task named H9** (22.8, item 4; 22.12, item 5): R35's stand-in tests and R39 (22.8, item 9), for "the helper of H3, H6 and H8". It starts only when `RULES.md`, section 4, the helpers' row, names its files. At `ea83504` the row gives them as "the files that B-S1 names in its note, entered here by the advising session before the task starts". Its date is B-S1's for the same findings: pushed by Fri 4 Dec, 10:00. Not started.
  - **The name H9 is now given to two tasks** (question 7). B-S1's message headed 22:58 named the stand-in tests of R24 and R26 "H9" (row H9, `c1a905d`, committed at 23:14:37 UTC). That was before this session had read amendment 22, which was pushed 2.5 minutes earlier. Amendment 22 gives the name to R35 and R39. The R24 and R26 tests' file, `tests/optim/test_spec_loop_named_stops.py`, is not in `RULES.md`, section 4, the helpers' row, at `ea83504`: B-S1 assigned it by message. This session edits it no further until B-S1 or the row says whose it is.
  - **Question 5 (H6)**, the advising session's word (22.8, item 1). The interface's balance stays. The pure distillate (`pure_distillate`, decided from the feed before `default_reflux` is called) is a stated limit this week. Way (c) is the advising session's later choice: it reopens C-CB's `case_basis.py`, enters only with a stand-in test whose numbers are worked by hand, and comes not before the fold and the gates and not after the build of Fri 18:00. `STRUCTURE.md`, section 11, item 17, holds the stated limit. The outside reviewer's R34 is passed on with it. Nothing changes in `start_rule.py`.
  - **The helper of H3**: "none open" (22.8, item 4). H7 and H8 are done, and `RULES.md`, section 4, names H8's file since that push (22.7, item 6).
  - **This note's list "Budgets and caps"** (22.4, items 6, 18 and 19; section "Budgets and caps"). The cap of 40 `reader` and `builder` calls stays 40 until a build run with free rounds is measured. Then the advising session raises it to three times the measured use (Haochen's point 5). The web limits of `web_values.py` stay until an open-book run is measured. Rule 24 covers them in the one open-book mechanics run on cs4's separation section (part P18), which is never a result (Haochen's point 9). H6 has no limit. Nothing changes in code.
  - **Tests while HYSYS runs** (22.7, item 1; `RULES.md`, section 6). While any marker `logs\notes_A\HYSYS_IN_USE_*.md` stands, no pytest runs on machine A. This session is on machine B, which that bullet does not name. Before each test run it still looks for a marker in `logs\notes_B`: none stood at 23:18:02 UTC.
  - Nothing else in 22.1, 22.3, 22.4, 22.7 or 22.12 names this session.
- **H9's scope and interface** (B-S1's message headed "22:58 UTC". This session received it before 22:54:55 UTC, its first clock read after the message, so the heading's time is B-S1's own). B-S1's points:
  - H8 is received: row H8 is in `B-S1.md` (`dd9d194`). The file passes at the head, in a selection of 1009 passed, 0 failed, at `aaba2ea` (22:46 to 22:48 UTC). `d0_arguments` keeps `ir=None` as its default, so H8's test (9) holds as written.
  - The task: stand-in tests for R24 and R26 (amendment 21A, section "REVIEW_C", items 20 and 22), owned by B-S1, before its code, due for the build of Thu 3 Dec, 20:00. They are named stops that protect the section run and Oracle 3.
  - Scope: one new file, `tests/optim/test_spec_loop_named_stops.py`, and row H9 here. Neutral ids only, as in H8, and every expected value given. No edit of any code file or existing test. Each test fails at the head `877380f` at its own assertion, not at collection: the codes and attributes are named literally from the message, and a new name is read with `getattr`. If cheap, a minimal implementation in a scratch export (never committed) shows each test passing with it and failing without. Commit by path, push, the usual checks; no HYSYS, no model call.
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

## State (23:19 UTC, Wed 2 Dec)

- Amendment 22: received (section "Decisions received"). Its task H9 (R35's stand-in tests and R39) is not started.
  - It starts when `RULES.md`, section 4, the helpers' row, names its files: B-S1 names them in its note, and the advising session enters them. It is due pushed by Fri 4 Dec, 10:00.
  - Waits on: B-S1 (question 7) and the advising session.
- H9 as B-S1 named it (the R24 and R26 tests; question 7 asks for its name): done (row H9 below) at `c1a905d`. Its 17 cases fail until B-S1's code for R24 and R26 is in, each at its own assertion. That is the order B-S1 asked for.
  - The head moved after B-S1's message. The other helper session's `3e87af0` ("B-S1 helper H7b", committed at 22:55:35 UTC) changed only `tests/optim/test_spec_loop_reflux_fold.py` and its note, so the code under test is the same at `877380f` and at `3e87af0`. The file failed as it should on clean exports of both.
  - With a minimal implementation of the interface in a scratch export (never committed), all 17 cases pass and the selection has 0 failed (row H9).
  - Next action: B-S1 builds R24 and R26 to these tests. Nothing is left for this session unless B-S1 asks for a change.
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
| H9 | **Stand-in tests of two named stops before HYSYS**, R24 and R26 (amendment 21A, section "REVIEW_C", items 20 and 22). They follow B-S1's interface (section "Decisions received") and come before B-S1's code. **R24, `fork_skipped`** (stage d0): when the folded build's `skips` is not empty, `d0_arguments` raises `ForkSkipped`, after the fold and the check of a drawn reflux return and before every other check. It asks one question per skip, in the skips' order. **R26, `no_template`** (stage loop): `stop_on_other_order` stops, after `long_order` and `reaction_part`, on each unit whose type has no template. It asks one question per unit, sorted by name. **The builds.** For R24: the stand-in shapes of `test_spec_loop_reflux_fold.py` (column Q1, tee Q2; streams W1 to W5; names U1 and N1 on), with a valve Q7 (U7), a stream W9 (N9) and three skips in this order:<br>- Q8 and W9: Q8 is no unit, so its `unit_name` is null;<br>- Q7 and W8: W8 is no stream of the build, so its `stream_name` is null;<br>- Q7 and W9.<br>Their reasons are two of the fork template's `SKIP_REASONS`. Stage d0 runs through `test_spec_loop_fold_wiring.py`'s `run_stage_d0` and `FoldSession`. For R26: records of units U1 to U12, written by hand, and stage loop on H8's neutral chain with one unit more in D0's record, N-Q9 of type `expandop`. The types without a template are `expandop` and `heatexop` (both in the fork template's `TYPES`) and `feed`. **The rules shown, one per test**:<br>- (1) the stop: its class, its code, its questions in the skips' order and a message naming each skip. The build is the plain shape, whose return W4 the fold takes;<br>- (2) without skips, the same build gives D0's arguments, with the fold of W4;<br>- (3) the stop comes before every later check: `unsupported_unit`, `too_many_columns`, `energy_units_differ`, `two_column_feeds` and `untraced_product`. Each is reached by the same build without its skips (the control);<br>- (4) a return the fold does not take keeps its own stop, `drawn_reflux_return`: a heater on the way; a skip of the returned stream (the fold's `not_in_ir`); no step 7 and step 9 (the check of a return left in the build). The plain shape with the same skips stops `fork_skipped`;<br>- (5) through stage d0: exit 6 and `questions.json` with the stop and the questions; no session start, no D0, no fold folder, and the fork's files unchanged. The control: the same record without skips is folded on HYSYS;<br>- (6) `no_template` is a `LoopStop`. Its questions are sorted by unit name (the record lists U4 before U3), and its message names the units and their types in that order;<br>- (7) the order `long_order`, `reaction_part`, `no_template`;<br>- (8) a record of the ten templated types and a Recycle passes. One unit more of `expandop`, `heatexop` or `feed` stops;<br>- (9) through stage loop: exit 6 before HYSYS (no session, no `work.hsc`), and `questions.json` with the stage `loop`, the stop and N-Q9's question. | **The test file.** `tests/optim/test_spec_loop_named_stops.py` has 9 tests (17 cases). It imports the stand-ins named in the row and edits no existing file. **Failed first.** On clean exports of `877380f` and of `3e87af0`, each with the file added (23:13:36 to 23:13:52 UTC), 17 failed, with 0 errors. Each case fails at its assertion of the new behaviour, after its controls have passed: `assert None == 'fork_skipped'` where no stop is raised; the later check's own code in (3); `assert 0 == 6` in (5) and (9); and `assert None == 'no_template'` in (6) to (8). **With a minimal implementation** in a scratch export of `3e87af0` (never committed; 22 lines in `d0_driver.py`, 23 in `stage.py`), 17 passed. Nine wrong variants of it were each caught by the tests' own assertions, one at a time:<br>- the skip check before the fold, or after `too_many_columns`;<br>- the questions sorted; a non-unit's `unit_name` as its key; `stream_name` defaulting to its key;<br>- `no_template` before `reaction_part`; its units sorted by type; `feed` counted as a template; `recycle` not allowed.<br>The selection on that export, from 23:08:47 to 23:10:56 UTC: 873 passed, 15 skipped, 4 xfailed, 0 failed. **Token audit**: P-S1's list (`no_cs4_tokens.txt` at `5da8789`, 98 tokens), matched by the audit's own `Matcher`, finds nothing in the file. **The required selection**, `pytest tests/optim -q -k "spec_loop or hysys_com_facts or fake_hysys or crop_oracle2 or compare_oracle2"`, in this folder on `3e87af0` with the file added, from 23:08:47 to 23:10:44 UTC: 856 passed, 15 skipped, 4 xfailed, and this file's 17 failed. **Lint**: `ruff check` and `ruff format --check` are clean on the file. | `c1a905d` |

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
           block_list=<the custodian's block list>,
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
  - `B-S1.md`: H3, H6 (at `d39f08b`), the rules for a helper, "Decisions received", "Answers to the helpers' questions" and the RESUME block;
  - for H3: `values_agent.py`, `proposals.py`, `templates.py`, `writer.py`, `stage.py` and `__main__.py`, all read only;
  - for H6: `templates.py` (`start_pair`), `stage.py` (`keys_of`, `start_proposals`, the column part's action), `column_step.py` (`fallback_params`, `goal_refs`), `case.py` (`TEMPLATE_SPEC_NAMES`) and `d0_driver.py` (`D0DriverStop`), all read only;
  - for H8, all read only, mostly at `abf1dc8` in a scratch export since B-S1 was editing this folder: `stage.py` (`LoopDeps`, `run_loop_stage`, `read_feed`, `overhead_draw`, `keys_of`, `start_proposals`, `basis_errors`, the column part's action and calls), `__main__.py` (`Hooks`, `main`, `stage_d0`, `stage_loop`, `find_build_case`), `d0_driver.py` (`read_fork_build`, `d0_arguments`, `utility_for`, `utility_without_outlet`, `answered_outlet_temperature`, `match_stream`, `match_unit`, `condenser_type`, `load_basis_block`, `resolve_package`, `energy_name`, `D0Arguments.record`), `case.py` (`case_from_d0`, `answers_by_slot`, `_label`, `overhead_of`, `unit_labels`), `templates.py` (the slots), `values_agent.py` (`fallback_fill`), `column_step.py` (`fallback_params`, `_read_goal`, the condenser temperature's `keep_hysys_default`), `answers.py` (the format's tables, `load_answers`), `defaults.csv`, `completion.py` (`PREFLIGHT_ITEMS`); the tests and stand-ins `test_spec_loop_stage.py` (the chain fixture, and B-S1's neutral tests of `product_not_overhead`), `b_s1_helpers.py`, `fake_spec_flowsheet.py`, `standin_fork_build.py`, `test_spec_loop_answers.py` (its made-up sheet), `test_spec_loop_templates.py` and `test_spec_loop_column_step.py`. The settings template's utility rows were read through `d0_driver.utilities_from_workbook`.
  - for H9, all read only, at `877380f` in a scratch export (the code is the same at `3e87af0`): `d0_driver.py` (`D0DriverStop` and its subclasses, `ForkBuild`, `read_fork_build` with `_PARAMS` and `_read_call`, `reflux_returns`, `RefluxReturn.question`, `fork_fold`, `d0_arguments` up to its loop over the columns, `_check_energy_units`, `match_stream`, `write_questions`, the type sets), `reflux_fold.py` (its module text, `FoldResult.stop`, `_trace`, `_ir_problems`, `_verdict`, `_fold`, `fold_returns`), `stage.py` (`LoopStop`, `fork_record`, `stop_on_other_order`, `run_loop_stage` up to its stop handler), `case.py` (`case_from_d0`), `templates.py` (the keys of `TEMPLATES`) and `__main__.py` (`stage_d0`, `_fold_on_hysys`, `stage_loop`); the tests `test_spec_loop_fold_wiring.py` (its stand-ins, `run_stage_d0` and the test of a named stop), `test_spec_loop_reflux_fold.py` (`shape`, `script`, `ir_of`, `record`, `sheet_of`, `basis_of`) and `test_spec_loop_stage.py` (its two tests of `stop_on_other_order`); the fork template `sketch2sim/instructions/hysys_template_base.py` (`skip` and `SKIP_REASONS`, and by a search the type names `expandop` and `heatexop` in its `TYPES`).
- **Read on `origin/sprint/dec7` at its head when read**, by `git show`:
  - `RULES.md` (for H6 at `4c2bd19`: section 3 and section 4, the row of B-S1's helper sessions);
  - `briefs/AMENDMENTS.md`: amendments 13, 14 and 16; for H6, amendment 20 at `4c2bd19`; amendment 21 at `cbbfdaa` (21.1 to 21.4); amendment 21A at `cbbfdaa` (its opening paragraphs, 21A.1, 21A.2, 21A.5, 21A.6, 21A.9, 21A.10, 21A.11 and 21A.12; not 21A.3, 21A.4, 21A.7 or 21A.8); for H8, R14 and R21 (21A.6, items 10 and 17) again, from this session's copy of that read;
  - `STRUCTURE.md`: sections 7 and 9.
  - at `ea83504` (committed at 23:12:03 UTC; read after 23:16:24 UTC):
    - amendment 22: its two opening paragraphs, 22.1, 22.3, 22.4, 22.7, 22.8, 22.12 and 22.13. Not read: 22.2, 22.5, 22.6, 22.9, 22.10 and 22.11.
    - `RULES.md`: the lines found by a search for "helper", "marker" and "HYSYS_IN_USE". These are, in section 4, the rows of A-S2, the helpers, C-R and R-S1, and the line on progress notes; in section 5, the marker's boxes; in section 6, the bullets on tests while HYSYS runs and on the working folder, and item 9; in section 8, the line on sessions per account.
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
