State: second pass, asked by the advising session through Haochen at about 21:30, on `sprint/int-gen-1` at 02ebc53 (build of Wed 2 Dec 21:09; detached in `C:\work\wt_c_review_code`) and the pages at 987666a (amendments 20 to 21B); the first pass read 5da8789 and 14b5602; 2026-12-02 21:34 UTC (read with `date -u`).

# REVIEW_C: the outside reviewer's note (machine C)

Branch `sprint/c-review`, folder `C:\work\wt_c_review`. Code read in `C:\work\wt_c_review_code` (made once with `git worktree add --detach`; nothing is edited or committed there). Rules: `RULES.md` section 4 (the reviewer's row) and amendment 16C. This note sends nothing to any stream: the advising session reads it and passes on what it accepts.

## Resume

- The pages: `origin/sprint/dec7` moved from c75f8ad to 14b5602 (amendment 19A) at about 18:10. Since then the copies in this folder are older than the head: read every file of `docs\optimization\sprint` (this note excepted) only with `git -C C:\work\wt_c_review show origin/sprint/dec7:docs/optimization/sprint/<file>`, after a fetch, and read no diff of them that shows old lines. Read at c75f8ad: `RULES.md`, `STRUCTURE.md`, `ACCEPTANCE.md`, `KNOWLEDGE_FLOW.md`, `USER_SHEET.md`, `PARTS.md`, `briefs/AMENDMENTS.md` 10 to 19. Read at 14b5602: the lines that 19A added to `RULES.md`, `STRUCTURE.md` and `ACCEPTANCE.md`, all of `ACCEPTANCE.md`, and amendment 19A. Of `FREEZE.md` only the section "Development cases" (19A changed only its Disclosures, which I do not read).
- The development cases: read from `origin/sprint/custodian-cs4-sheet` (c68fdf3; cs4 and its separation section, version 2) and `origin/sprint/c-r-rehearsal` (82ce4b1; Oracle 3). The same files stand at 5da8789.
- Areas: 1 code for one case on the chain's path; 2 pre-feeding; 3 named stops; 4 the acceptance checker against `ACCEPTANCE.md`; 5 records of `PARTS.md` section 3; 6 tests that a wrong implementation would pass.
- Done: area 1 (at 7446ff5; R1 to R4). Read on the path, with no finding beyond those below: `tools/sprint/run_case.py` (stage list, flags, deadlines, checks, prompt audit; it holds no case value), `spec_loop/stage.py` (start pair, feed read, export parts), `spec_loop/templates.py`, `spec_loop/column_step.py`, `spec_loop/case.py`, `spec_loop/values_agent.py` (reader prompt), `spec_loop/d0_driver.py` (package aliases, column draw, utility rule, condenser type), `spec_loop/accept.py` (export parts), `plain_base.export_chain`, `agents/basis_agent.py` (package list, stage hint), `agents/instructions/basis.md`, `case_basis.py` (column rules), `reaction_step.py` (kinetics conversion), `completion.py` (the two reactor members), `agents/a1_slots.py`, `screening_sizing.py` (type table), `run_search._default_engine`, `metrics_engine.py` (cs4 branches). The closed lists that `STRUCTURE.md` sections 1 and 11 state (two packages, the bed menu, one column, the template types) are not repeated as findings.
- Done: area 4 (R5 to R11). A read-only review agent of this session read `acceptance.py`, `gate.py`, `plain_base.py` and `record_check.py` against `ACCEPTANCE.md` line by line at 7446ff5; I checked each of its findings in the code myself, and again at 5da8789 (none of these four files changed). Its table: B1 to B4, M1 to M6, section 3 points 1, 2 and 6, section 4 point 3 (apart from R6), section 5 (apart from R5) and section 8 entries 1 to 4 and 6 are built as written; the reviewer agent cannot change `accepted` or the exit code; `run_case.py` never passes `--bench`; `acceptance.py` holds no case name and no case number.
- Done: area 2 (at 5da8789; R12, R13). The search list: every number of every line of the three source sheets that is not a specification (cs4 467 lines, its separation section 462, Oracle 3 26 lines; compositions taken number by number; 0 and 1 left out), in four forms: as printed, rounded to 3 and to 4 significant digits, and in the other units of its family (t/h and kg/h; MW, kW and W; bar, kPa and MPa; C and K). Searched as whole numbers, with forms of at least 3 digits, in every `.py`, `.md`, `.csv`, `.json` and `.txt` file under `sketch2sim`, `tools/sprint`, `tools/paper` and `tests/optim` (351 files; not the bench folders of `STRUCTURE.md` section 10, not `sketch2sim/instructions` and `sketch2sim/RAG`), and in every cell of the shipped settings template `sketch2sim/optim/settings/optim_settings.xlsx`. I read each hit on the chain's path and in the agents' texts (`defaults.csv`, `step_defaults.csv`, `handbook_heuristics.csv`, `basis.md`, `reviewer.md`, `builder.md`, `web_search.md`, the system prompts of the reader, the filler, A1 to A4): each is a deadline, a cap, a table or equation number, or a cited handbook value that differs in quantity from the line it matched (for example `UT-10`, fused salt up to 600 C, beside cs4's reactor feed at 600 C; the template's spiral-tube K3 0.243 beside cs4's steam cost 0.243). No comparison-only value of a development case reaches a prompt, a default, a bound or a start value of the chain's code. On the chain's path A1 gets no constraint and the three default objectives (`a1_variables.py:737`); its constraints come only from a skeleton, which is bench only. What the search cannot see: the prompts of a run, which only `prompt_audit.txt` searches (R12). Tests: the hits in tests of general modules are book examples or stand-in fixtures; they go to area 6.
- Done: area 6 (at 5da8789; R14 to R22). A read-only review agent read the tests of the chain's modules for cases that a wrong implementation would pass (no test was run, by rule); I checked each of its nine findings in the code and the tests myself. Checked with no finding: the no-cs4 audit's test plants a bench import and string tokens and finds each; `check_proposal`'s other refusals; B1 to B5 and the claim's mismatch in `test_acceptance.py`; the basis agent's and the reviewer's refusals; the harness's live flag; `record_check`'s links 1, 2, 3, 5, 6, 10, 12 and 13 and its audit link; the recycle step's cap, drops and order. Not read for time: the tests of `a1_slots`, `a1_variables`, `web_wrapper`, `status`, `free_rounds`, `column_step`, `values_agent` and `case_basis`. The list holds the 20 most serious; R21 and R22 wait below it.
- Done: area 3 (at 5da8789; R23 to R30). A read-only review agent followed each unit type that the fork's reader can give through the stages. I checked each of its findings in the code myself, by reading; nothing was run. Its table, also by reading only:
  - These reach every stage: a pump, a steam heater, a cooler, a valve, a tee, a mixer, a tank, a column with a partial condenser, and a reflux drum that the fork folds into its column.
  - A column with a total condenser stops at `no_top_pressure` with the agents off when the sheet gives its top pressure by part (R25).
  - A reflux drawn as a line stops at `d0`, and no answer lifts the stop (R23).
  - A product at the bottom gives a wrong start or `no_heavy_key` (R1).
  - A stream that the fork skips at one unit ends `d0` with exit 8 (R24).
  - A bed or a Recycle that D0 adds gets no slot and no stop in the loop (R26).
  - These are named stops at `basis`: a heat exchanger with two sides, no column or two or more, and every other type without a template.

  The agent found nothing wrong in these (I did not check each): the 13 stop codes of `d0_driver.py` test types and topology, not names; the basis stops `unit_type`, `column_count` and `agent_fallback` write `questions.json` and exit 6 before any model call; a `LoopStop` is caught with `questions.json`; `acceptance.py` and `plain_base.py` hold no type of a case; `screening_sizing.TYPE_KIND` covers every template type and refuses an unknown one; no cs4 name stands in a stop's condition.
- Done: area 5 (R31 to R33). I read `PARTS.md` at 14b5602 (sections 2 and 3) and checked, for each row with a passed status (P1, P2, P3, P7, P9, P10, P13, P15), what its column "Evidence" names against its column "Evidence kept". Each named commit exists on a pushed branch. Each named folder is git-ignored, and I did not look for it. The one committed hash list that a row names (R-S1's, for P3's chain half) agrees with the row. I read no file of a stream's branch at an older commit than its head.
- The list: 33 findings are open. The list holds the 20 most serious; the others wait below it, least serious last.
- Running: none from the first pass. Both of its agents (areas 3 and 6, started 17:58 UTC) have reported.
- Second pass (asked at about 21:30, on 02ebc53 and 987666a). Its three parts:
  - (1) Each open finding again: fixed, partly, or still open.
  - (2) The code new since 5da8789, each part judged general or written around one case: `spec_loop/reflux_fold.py` and `start_rule.py`; the named stop `product_not_overhead`; the base labelled only `balance` (`plain_base.py`, `acceptance.py`, `evaluator.py`); the new line of `agents/instructions/basis.md`; the cost changes.
  - (3) Amendments 20 to 21B themselves: a rule written around one case, or a claim that the code does not support.

  Started 21:40 UTC. Three read-only agents are running: amendments 20 to 21B without 20.2, 20.3 and 21A.6; the cost changes and the agents' texts, with R2, R4, R13, R22, R28 and R30; the tests of the new code, with R14 to R22. I read `reflux_fold.py`, `start_rule.py`, the `balance` base, 20.1 to 20.3 and 21A.6, and check the other findings myself. A successor who finds this line unchanged starts the three parts again, as written here.
- Next: on each new build of `sprint/int-gen-1` (switch the code folder, write its commit in the state line) and each new head of `sprint/dec7`, check each open finding again, and move what is answered to the list "Answered or moved", with the commit that answers it.

## Second pass: the state of each open finding at 02ebc53 and 987666a

How read: the code with `git -C C:\work\wt_c_review_code diff 5da8789 02ebc53 -- <file>` (code only) and at 02ebc53, the pages at 987666a, and the stream branches at their heads of 21:45 UTC. The due dates are those of amendment 21A, 21A.6. These files are the same at 02ebc53 as at 5da8789 (`git diff --stat` lists none of them): `run_search.py`, `record_check.py`, `gate.py`, `base_lookup.py`, `metrics_engine.py`, `reaction_step.py`, `spec_loop/case.py`, `spec_loop/d0_driver.py`, `spec_loop/answers.py`, `spec_loop/status.py`, `spec_loop/step_calls.py`, `spec_loop/templates.py`, `spec_loop/proposals.py`, `spec_loop/defaults.csv`, `agents/reviewer.py`.

| Finding | State | At 02ebc53 (pages at 987666a) | Due |
|---|---|---|---|
| R23 | partly | The fold is built (`spec_loop/reflux_fold.py`, the helper's task H5), and stage `basis` folds through it (`agents/basis_agent.py:293` to 319 and 602 to 611). Stage `d0` still stops before anything is folded (`d0_driver.py:1140` to 1147, unchanged). Stage `loop` reads the fork's own build and step 7 (`stage.py:1011` to 1020). `record_check`'s link 3 does not know the fold (the file is unchanged). Ruled by amendment 20, 20.2; the limit is stated in `STRUCTURE.md` section 11, item 16. | every piece Thu 3 Dec 18:00; the build of Thu 20:00 |
| R1 | partly | (a) is built. A product drawn anywhere but at the top is the named stop `product_not_overhead` before HYSYS (`stage.py:856` to 898, called at 1131). (b) is built but not wired (`stage.py:867`): `spec_loop/start_rule.py`. It stops every binary column (R34). The top rule stays as it is, as 20.3, R1 rules. | (b): B-S1's word, Fri 4 Dec 10:00 |
| R26 | partly | A Recycle or a plug-flow bed in the D0 record is a named stop before HYSYS (`stage.stop_on_other_order`, `stage.py:958` to 980, called at 1023). Not built: a stop for any other type that has neither a template nor a step (`values_agent.py:283` still skips it). `step_calls` still has no caller in the chain. | the build of Thu 20:00 |
| R5 | fixed | `plain_base.balance_only` (`plain_base.py:876` to 896) decides "only `balance`" from the label and the gate's hidden reads of the two later labels. `judge` (`acceptance.py:1160`), `check_folder` (`plain_base.py:945` and 1022 to 1036) and E1 (`evaluator.py:967`, a copy of the same rule, and 3372 to 3410) take such a base. Commits: A-S1 8378467; A-S2 6c4f48e, 6a73e23. Tests that a wrong rule fails: `test_acceptance.py:297` (balance alone gives 0; with `spec_not_met` or `no_product`, 14). Moved to "Answered or moved". | |
| R6 | open | `acceptance.py:551` and 687 are unchanged. | Fri 4 Dec 10:00, after Haochen's word (21A.8, item 1) |
| R12 | open in the build | (a) is built at 8b50990 on `sprint/c-r-rehearsal`. 02ebc53 does not hold that commit (`git merge-base --is-ancestor`), so `run_case.py:1271` is still the old audit here. (b): `record_check.py` is unchanged. (c), the custodian's lists: not checked. | (a) Thu 3 Dec 18:00; (b) and (c) Fri 4 Dec 10:00 |
| R31 | partly | Hash lists are committed on the stream branches: 12 on `sprint/r-s1-steps` (P1's fork folder among them), 10 on `sprint/b-s2-agents` (`b-s2_basis_1` among them), 2 on `sprint/b-s1-spec-loop`, 1 on `sprint/a-s1-launcher`; none on `sprint/a-s3-correction` (P15). P1's three fork files (the build script, step 7, step 9) now stand in the build as the fold's guard fixtures, `tests/optim/fixtures/fork_records/cs4_p1/` (kept byte for byte, `-text`), and their SHA-256 equal R-S1's list for P1's folder (`R-S1_fork_20261202T072600Z_sha256.json`: step 7 9e80ecfb..., step 9 c3da5c95..., the script 879a4e2b...). No row of `PARTS.md` cites any of them yet (21A.7, item 2, comes in a later push). Where the folders are kept is put to Haochen (21A.8, item 3). | Fri 4 Dec 18:00 |
| R25 | open | `spec_loop/case.py` is unchanged. | Fri 4 Dec 10:00 |
| R24 | open | `d0_driver.py` is unchanged. | the build of Thu 20:00 |
| R7 | open | `acceptance.py:1549` to 1560 are unchanged in substance. | Fri 4 Dec 10:00 |
| R8 | open | `acceptance.py:1347` and 1360 are unchanged in substance. | Fri 4 Dec 10:00 |
| R9 | open | `record_check.py` is unchanged. | Fri 4 Dec 10:00 |
| R32 | partly | `PROMPT_READING.md` now exists on `origin/sprint/c-prompt-reading` (89aa3c5). It is not on `sprint/dec7`, and rows P2, P13 and P15 still name it as missing. The SHA-256 of P1's `step9_topology.json` now stands in R-S1's committed list (c3da5c95...); the row does not cite it yet. The corrections 21A.7, items 3 and 4, come in a later push. | the first reading by NG3, Fri 20:00 |
| R17 | partly | Probe 33's test changes a protected file during its run and asserts exit 5 through spec_loop's own `Gate` (`test_hysys_b_s1_probe33.py:1315` to 1324; the probe makes `command.Gate`, `hysys_b_s1_probe33.py:1169`; 2405f46). Still untested: `spec_loop/__main__.py:1422` and 1423, and `acceptance.py:1824` to 1826 (`main` now takes `make_session`, 7c009ba, so the test is easy). `run_search.py` is unchanged, so `LightGate.check` still compares its hashes with nothing. | Fri 4 Dec 10:00 (code), 18:00 (tests) |
| R27 | fixed | daf3f82, which 02ebc53 holds through ec0495a: the class is `named_stop:<code>`, read from the stage's record (`run_case.py:1059` to 1081 and 1850 to 1878). A fold's stop keeps one class for its nine reasons (`reflux_fold.py:69` to 79). | |
| R30 | open, and wider | 7 (b) is still undecided (`USER_SHEET.md`, line 144). Three new stops ask questions that no stage reads: `product_not_overhead` (`q_product_side_<column>`, `stage.py:886`; `grep -rn q_product_side` finds only that line), and the fold's `drawn_reflux_return` and `drawn_boilup_return` (`reflux_fold.py:491`). | Haochen, before Sat 20:00 |
| R29 | partly | 64870f1 adds a guard test that the fork's step 7 keeps no type, so it carries no mark of a unit typed by its ports, and stage `basis` has nothing to stop on. The stated limit (21A.7, item 7) is not in the pages yet. | the page: a later push |
| R33 | open | `p1_fork_run.py` is on no branch, and `RULES.md` section 4 gives it no path yet (21A.7, item 5). Its run folder's hash list is now committed (`R-S1_fork_20261202T072600Z_sha256.json` on `sprint/r-s1-steps`): the hash, not the text. | Fri 4 Dec 12:00 |
| R3 | answered | `STRUCTURE.md` section 11, item 3 at 987666a states the limit. | |
| R10 | open | `plain_base.py:569` to 581 are unchanged. | Fri 4 Dec 10:00 |
| R11 | open | `acceptance.py:884` to 886 are unchanged. | Fri 4 Dec 10:00 (code) |
| R14 | open, one point answered | `b_s1_helpers.py` is unchanged: its line 8 still says "Names are the stand-in's own", and the stage tests still read `oracle2/answers.json`. `keys_of` and `no_heavy_key` are still untested. Answered: the stop `product_not_overhead` is tested on neutral builds (`test_spec_loop_stage.py:1813` and 1828; d70963e). But its chain test (1875 to 1896) uses the bench sheet again, with "Toluene" and "T-101". | Fri 4 Dec 18:00 |
| R15 | open | `record_check.py` and its test are unchanged (the stand-in `ChainGit`, `test_record_check.py:618` to 634). | Fri 4 Dec 18:00 |
| R16 | open | `export_chain` is unchanged in substance (now `plain_base.py:1339`); the damage test is now `test_plain_base.py:616` to 633, the same. | Fri 4 Dec 10:00 (code), 18:00 (tests) |
| R18 | open | `r_s1_helpers.py:265` to 298 and `test_reaction_step.py:102` to 104 are unchanged; no test uses `LoggedBlock`. | Fri 4 Dec 12:00 |
| R19 | partly | daf3f82: the reader is tested on the real table (`test_run_case.py:660` to 683) and the refusals by their texts (703 to 746). `test_fork_from_refusals` (591 to 606) still asserts only exit codes. The table that it reads leaves bench files out (R37). | Fri 4 Dec 18:00 |
| R20 | open | `a_s1_helpers.py:380` to 398 are unchanged, and the new K7 test (`test_run_search.py:1986` to 2006) copies the bench workbook too. | Fri 4 Dec 18:00 |
| R21 | open | `proposals.py` is unchanged; no test gives an empty `ref`. | Fri 4 Dec 18:00 |
| R22 | fixed | 64870f1: `CHAIN_MODULES` lists `reviewer` (`test_agents_a1_note.py:421`). | |

Pending: the cost and agents' texts agent's part (R2, R4, R13, R28 and R30's basis half), and my check of the amendments agent's ten points (amendments 20 to 21B). New in this pass so far: R34 (the start rule stops every binary column; the tests agent found it too), R35, and R36 to R39 (the tests agent's, each checked by me).

## Findings (the 20 most serious; most serious first)

### R23. blocker: a reflux drawn as a line back to the column is a named stop that nothing can answer, and Oracle 3 meets it at `d0`
- Where: `sketch2sim/optim/spec_loop/d0_driver.py:156` to 162 (`DrawnRefluxReturn`), 1055 to 1094 (`reflux_returns`), 1140 to 1147 (the stop, before any other check of D0's arguments), 1034 (the question id `q_reflux_return_<column>_<stream>`).
- Objection: a drawing may show a column's reflux as a line from its top product back to its top through a tee, as most process flow diagrams do. Then `d0` stops with `drawn_reflux_return`. The condition is general (topology only), and the stop is named. But no stage reads the answer to its question, and the class's own text says the handling "waits for the advising session's ruling". The pages at 14b5602 hold no ruling, so such a drawing cannot reach an accepted base case. Oracle 3, the one development case that is not cs4, is such a drawing. Its fork build reads the reflux as T-101 → S7 → "Reflux split" → S8 → T-101 (C-R's request 4, `REHEARSALS.md` at 82ce4b1, line 22), so its later stages cannot pass `d0` from that fork folder. I may not know whether a test's drawing draws its reflux this way.
- Evidence: `returns = reflux_returns(build)`, then `if returns: raise DrawnRefluxReturn(...)`; `grep -rn q_reflux_return sketch2sim tools` finds only the question's own line; `git grep -i "reflux return" origin/sprint/dec7 -- docs/optimization/sprint/` finds nothing. Found by the area 3 agent; checked by me (read only; nothing run).
- Owner: the advising session (the ruling); then B-S1 (`d0_driver.py`).
- Request: advising session, answer C-R's request 4 before the tests. Then B-S1 folds such a return into the column's own reflux in the reader of the fork's build, as C-R's option (a) says: the returned stream is no feed, and the tee's onward stream carries the top product. Find the return by topology, as `reflux_returns` does, and test it on a stand-in whose names are not Oracle 3's.

### R1. should fix: the column's start assumes the product leaves at the top
- Where: `sketch2sim/optim/spec_loop/stage.py:815` (`keys_of`), with `spec_loop/templates.py:470` (`start_pair`) and `spec_loop/column_step.py:192` (`fallback_params`); `case_basis.py:17` (the column rules take every `x` as the light key's fraction).
- Objection: the start pair takes the product component as the light key that goes overhead: the heavy key is "the component that boils next above it", and the distillate rate is D = F z / x_D. A product drawn at the bottom gets either the named stop `no_heavy_key` (whenever the product is the heaviest component, as in any binary column whose heavier component is the product) or a start that sends the product's whole flow overhead. D0 traces the right draw (`d0_driver.py:962`, `_column_draw`), and since 5da8789 the fork build's reader also keeps each column product's role (`d0_driver.py:552` to 555), but the start never reads either. The heavy key is also chosen among all components of the case, not among those in the column's feed. Severity: a blocker for any test whose product leaves at the bottom; I may not read the tests to tell.
- Evidence: read `stage.py` 815 to 861 and 1145 to 1199 (`keys_of(component, boiling)`, then `start_proposals(..., x_distillate=purity, ...)`); `templates.py` 470 to 491; `column_step.py` 192 to 220; `d0_driver.py` 962 and 1225 to 1250 at 5da8789 (each D0 specification carries its `draw`). A grep of `stage.py` for `draw`, `bottom` and `role` finds nothing on the start's path. All three development cases take the product overhead (cs4 and its separation section: benzene; Oracle 3: n-Pentane, stream `10`, its lightest component), so no run has met a bottoms product. The area 3 agent found the same on its own (its finding 2).
- Owner: B-S1 (`stage.py`, `templates.py`, `column_step.py`); C-CB if `case_basis.py`'s rules are to take a bottoms key.
- Request: B-S1, read the side of the product's draw (the column product role that `_column_draw` reaches) into the start pair. For a product at the bottom, take the product as the heavy key, the next lighter component of the column's feed as the light key, and the distillate from the light key's balance; or, until that rule exists, make "product at the bottom" its own named stop with a question. Add a stand-in test: a binary column whose heavier component is the product, which today's start fails.

### R34. should fix: the start rule for a product at the bottom stops every binary column, the first stand-in case that R1 (a) names
- Where: `sketch2sim/optim/spec_loop/start_rule.py:314` to 320 (`pure_distillate` when `z_lighter == 0`) and 321 (x_D = 1 - F z_lighter / D); `sketch2sim/optim/case_basis.py:653` to 698 (`default_reflux`), 678 (`_inner_fraction` refuses x_D = 1). At 02ebc53; the rule is not wired yet (`stage.py:867`).
- Objection: under the rule's sharp split, a feed with no component lighter than the light key gives a distillate of the light key alone, x_D = 1. The rule then stops by name before it calls `default_reflux`, which takes x_D only strictly below 1. So a binary column whose heavier component is the product gets no start even when the rule is wired. That is the textbook case of a product at the bottom, and the first stand-in case of amendment 20, 20.3, R1 (a). The refusal is an input check, not the method. The Underwood minimum that `default_reflux` computes, r_min = (x_D s - alpha x_F) / ((alpha - 1) x_F (1 - x_F)) with s = 1 + (alpha - 1) x_F, is 1 / ((alpha - 1) x_F) at x_D = 1: finite and positive for alpha above 1.
- Evidence: `if z_up == 0.0: raise StartRuleError("pure_distillate", ...)`; the module's text, lines 35 to 39 ("the two keys alone ... That is the named stop `pure_distillate`"); `tests/optim/test_spec_loop_start_rule.py:532` to 539 asserts the stop for the binary feed c2 0.4, c3 0.6 at x_B 0.95. The value at x_D = 1 is worked by hand from the formula in `case_basis.py:666` and 667; nothing was run.
- Owner: the helper session of task H6 and B-S1 (`start_rule.py`); C-CB (`case_basis.py`, which 20.3, R1 (b) leaves unedited); the advising session (the ruling).
- Request: advising session, rule how the bottom rule starts a binary column. Either `default_reflux` takes x_D = 1 (C-CB; the formula holds there), or the bottom rule takes the light key's fraction in the distillate from a stated recovery. Until then, `STRUCTURE.md` section 11, item 17 says that a binary column whose product leaves at the bottom stops even with the start rule.

### R26. should fix: the loop has no stop for a unit that has no template, and R-S1's steps have no caller in the chain
- Where: `sketch2sim/optim/spec_loop/values_agent.py:278` and 279 (`for slot in TEMPLATES.get(unit.hysys_type, ())`); `spec_loop/status.py:134` (`solved`); `spec_loop/step_calls.py` (no module of the chain imports it); `spec_loop/stage.py:1462` to 1470 (the export reads the beds only from `steps/*_reaction.json`).
- Objection: D0 may add a bed by substitution (`pfreactorop`) or a Recycle for a tear. Neither gets a value slot or a stop: `instances_for` skips any type without a template, and the loop's pass test reads only unknown streams and unconverged columns. At 5da8789 no module of the chain imports `step_calls`, `reaction_step` or `recycle_step`; only the probes under `tools/hysys_probes` do. So nothing stops a case with a reactor or a Recycle. Its beds are never sized, and `physical.json` lists none. It runs on to the loop's limit (exit 12, `limit_reached`) or to the checker's B2 (exit 13), with no named stop. `PARTS.md` P7 and P9 plan the steps on whole cs4 from Friday.
- Evidence: the lines above. `grep -rn "step_calls\|reaction_step\|recycle_step" --include=*.py sketch2sim tools` finds, outside the three modules, only `tools/hysys_probes`. The path to exit 12 or 13 is reasoned from the code, not run. Found by the area 3 agent; checked by me.
- Owner: B-S1, with R-S1.
- Request: B-S1, wire `step_calls` into `run_loop_stage`. Until then, make any unit of the case that has neither a template nor a step a named `LoopStop` before round 0.

### R6. should fix: the builder's claim names the energy streams and extra reads that both gates judge, and the checker compares neither
- Where: `sketch2sim/optim/acceptance.py:550` (`claim_problems`) and `:686` (`checked_claim`); `gate.py:1037` and `:1040`; `acceptance.py:1701`.
- Objection: `ACCEPTANCE.md` section 4, point 3 says the checker trusts no file that the builder wrote. But the claim's `energy_streams` and `extra_reads` go unchanged into both gates, into the lookup plan and into the checked `gate_inputs.json` that the base and the search take. A claim that leaves out an energy stream whose duty is unknown avoids the label `sentinel` and can read SEARCHABLE yes. The page's list of compared fields (columns, Recycles, feeds, products, component order, product, pin) leaves these two out, so code and page share the gap.
- Evidence: `claim_problems` compares only the listed fields; `checked_claim` replaces only the weights and the pin; the gate reads `_duty_read(e) for e in inputs.energy_streams` and `inputs.extra_reads`; the checker already holds the D0 record's energy streams (`places.energy_streams`, line 509). Found by the area 4 agent; checked by me.
- Owner: A-S1; the advising session for the page.
- Request: A-S1, build `energy_streams` from the D0 record (the main flowsheet's energy streams and the one column's condenser and reboiler) and `extra_reads` from D0's read terms, and count any difference of the claim as `gate_inputs_mismatch`. Advising session, add the two fields to section 4, point 3.

### R12. should fix: the prompt audit cannot tell a value printed on the drawing from a leak, and nothing acts on its result
- Where: `tools/sprint/run_case.py:1185` (`prompt_audit`), `:1176` (`logged_prompt_files`), `:2014` (the file is written; its result changes no exit code); `run_case.py`'s `level_record` and `sketch2sim/optim/record_check.py` never read `prompt_audit.txt`.
- Objection: the audit is the only check that no comparison-only value reached a prompt of a run (`STRUCTURE.md` section 10, point 2). It searches every logged transcript, answers included, and the fork's script. Oracle 3's drawing prints its production target and all four of its comparison-only values ("3500 kg/h", "6500 kg/h", "8.4 t/h", "Q 1.2 MW", "0.9 kW": `source.json`, `drawing.printed`). The drawing reader must list them (`values_agent.py:147`, "List every value printed on it"), and its answer is logged in its transcript (`agents/_harness.py:906`). So on every Oracle 3 run with the agents on, the result line reads HITS whether or not a value leaked into a later prompt. The fork, which read "their stream numbers and printed values" (`progress/C-R.md` at 82ce4b1, proof 3), may put them into its script too. Oracle 3 is the case that `KNOWLEDGE_FLOW.md` item 10 counts as evidence. cs4's source sheet does not record which of its values the drawing prints, so the same holds there unseen. The result reaches neither `level.json` nor `record_check`. And a value that a prompt holds rounded (0.969 for 0.9692) is not searched.
- Evidence: read `run_case.py` 1040 to 1066 and 1150 to 1250 at 5da8789; `values_agent.py` 147 to 152 and 634 to 700 (the reader gets the image; the filler does not); `_harness.py` 895 to 918 (the transcript holds each try's prompt and answer; the image is not logged, only `n_images`); Oracle 3's `source.json` at 82ce4b1, `drawing.printed` of the lines `fig_s10_flow`, `fig_s15_flow`, `fig_s8_reflux`, `fig_e103_duty`, `fig_p101_power`; `grep -c prompt_audit record_check.py` reads 0.
- Owner: C-R (`run_case.py`; Oracle 3's sheets); A-S1 (`record_check.py`); the custodian (cs4's sheets).
- Request: C-R, report hits in the reader's answer and in the fork's script apart from hits in any other prompt, marked "printed on the drawing" when the hit's text is a printed text of the drawing (for Oracle 3 from `drawing.printed`), and rest the result line on the other hits; write the result into `level.json`. A-S1, let `record_check` print the result line of `prompt_audit.txt`. Custodian, record in cs4's sheets which comparison-only values the drawing prints. Advising session, say in `KNOWLEDGE_FLOW.md` what the audit shows for a drawing that prints comparison values.

### R31. should fix: no passed row of `PARTS.md` can be checked again from the repository; its folders are git-ignored and almost none of their files is hashed in a committed file
- Where: `docs/optimization/sprint/PARTS.md` at 14b5602, section 3, column "Evidence" of the rows with a passed status: P1 (line 41), P2 (42), P3 (43), P7 (47), P9 (49), P10 (50), P13 (54), P15 (56); `.gitignore` at 14b5602, lines 2 and 4 (`logs/`, `runs/`).
- Objection: each passed row names folders under `runs\` or `logs\notes_A\` of machine A. Both are git-ignored, nothing under them is tracked at 14b5602 or at 5da8789, and no page says where they are kept for a reader of the published repository (`PLAN.md` line 171 names a "results index per case" for Monday, not the folders). Such a reader can check only the commits of code that the rows name (all 22 exist on pushed branches) and one committed hash list: R-S1's `progress/R-S1_chain_20261202T153613Z_sha256.json` (P3's chain half). Its SHA-256 equals the row's `b52e3a5e…`, and it lists every file of that run folder, among them `d0_record.json` (`ad14a090…`, as the row says) and `completed.hsc`. Row by row:
  - P1: `runs/cs4_r-s1_fork_20261202T072600Z` and R-S1's note at 10d3cf1, with no hash. R-S1's note at its head (03b2efc, line 326) gives the full SHA-256 of the folder's own list `files_sha256.json`, which lies in the folder.
  - P2: `logs\notes_A\b-s2_basis_1`, with the full SHA-256 of its `basis_block.json`; the section's call by an 8-digit prefix.
  - P3: the bench half's folder, with no hash; the chain half as above.
  - P7: three folders, and the list `files_sha256.json` of a fourth by a prefix.
  - P9: four folders, with no hash.
  - P10: `runs/cs4_s1_accept_1`, with no hash of the four `acceptance.json` and two prefixes.
  - P13: the bench base and two folders under `logs\notes_A\`, by prefixes.
  - P15: four folders, with no hash.

  So the rows' claims stand on what the advising session's readers saw on machine A, and their own record is not committed either.
- Evidence: `git show origin/sprint/dec7:.gitignore`; `git ls-tree -r origin/sprint/dec7 -- runs logs` and the same at `origin/sprint/int-gen-1` list nothing; `git branch -r --contains` for each named commit; R-S1's hash list read at the head of `origin/sprint/r-s1-steps`. I did not look for the folders (they are on other machines).
- Owner: the advising session (`PARTS.md`); each stream for the hash lists of its folders.
- Request: each stream, for every folder that a passed row names, commit a hash list in R-S1's form (every file with its full SHA-256) on its branch. Advising session, cite that list in the row by its full hash, and say in `PARTS.md` section 2 where the folders of record are kept for a reader of the published repository (for example an archive whose SHA-256 the repository holds).

### R2. should fix: the search command's cost engine is a bench module with branches on cs4 by name
- Where: `sketch2sim/optim/run_search.py:793` (`_default_engine` returns `metrics_engine.MetricsEngine(..., costing_scope="screening")`); `metrics_engine.py:1241`, `:1803`, `:2505`.
- Objection: amendment 19, 19.3 D1 (confirmed by Haochen with 19A, C3) makes `metrics_engine.py` a bench module, and `STRUCTURE.md` section 10 keeps bench modules off the path; at 5da8789 the search of record still builds its engine from it. The engine computes a strict CapEx beside the screening value only when the plan's unit set equals `sizing.CS4_COST_TABLE`'s (line 1241), and a purge-combustion CO2 only for a tee split to `S16` with the variable `purge` (lines 1803 and 2505). These reach the breakdown, not the three objectives (lines 2024 to 2057), so a cs4 run's record differs from another case's by case identity, not by its inputs. `STRUCTURE.md` section 10 lists these names; the finding stands until they leave the path.
- Evidence: read `run_search.py` 758 to 799; `metrics_engine.py` 1239 to 1250, 1799 to 1830, 2024 to 2057, 2500 to 2521. `sketch2sim/optim/cost_engine.py` does not exist at 5da8789; A-S2's step (0) (3ae71ef, the manifest's utilities in `screening_sizing.py`) is in.
- Owner: A-S2 (19.3 D1 and D2); A-S1 (19.3 D3).
- Request: tracked by amendment 19, 19.3, steps (2) to (4). A-S2, land `cost_engine.py` and E1's admission by scope; A-S1, point `_default_engine` at it. Until then, every `PARTS.md` row that runs the search says that its engine is a bench module.

### R25. should fix: the code's own mapping ignores a column's pressure that the sheet gives by part, so with the agents off such a sheet stops at `no_top_pressure`
- Where: `sketch2sim/optim/spec_loop/case.py:382` to 385 (the top pressure only from the overhead stream), 390 (a drum located as a unit), 401 to 411 (a value located on a column maps only as `pressure_drop`); `spec_loop/stage.py:1123` to 1128 (`fallback_fill` from `mapped.by_slot`) and 1180 and 1181 (`no_top_pressure`).
- Objection: `ANSWERS_FORMAT.md` (at 14b5602, line 26) lets a value sit on a column's `part`: top, bottom, condenser or reboiler. The mapping never reads `part`, so a pressure given at the column's top, bottom or condenser has no slot. The top pressure is filled only from an overhead-vapour stream (cs4's partial-condenser layout) or from a drum drawn as a unit. Oracle 3 gives T-101's three pressures by part (a14 top, a15 bottom, a16 condenser). With the agents off, or after a fallback of the filler, its loop stops at `no_top_pressure`. With the agents on, the slot is filled only if the filler, which gets the whole sheet (`stage.py:1108` to 1116), maps a14 itself.
- Evidence: `if key and key == overhead_key and quantity == "pressure":`; `if case.drum and label == case.drum and loc.get("kind") == "unit":`; `and loc.get("kind") == "unit"`; Oracle 3's `answers.json` at 82ce4b1, entries a14 to a16. Found by the area 3 agent; checked by me.
- Owner: B-S1.
- Request: B-S1, map `kind: column` with part `top` or `bottom` to `<column>:top_pressure` and `bottom_pressure`, and part `condenser` to the top pressure through the condenser's pressure drop. Add a stand-in test.

### R24. should fix: a stream that the fork leaves unattached at one unit ends `d0` with exit 8, not with a named stop
- Where: `sketch2sim/optim/spec_loop/d0_driver.py:557` (the fork's `skip()` goes into `build.skips`, which nothing reads); `sketch2sim/optim/completion.py:692` to 700 (`name_map`); `spec_loop/__main__.py:982` to 984.
- Objection: the fork's `skip(unit, stream, reason)` leaves a stream of the unit view unattached at one unit. Each of its three reasons is a port shortage at that unit (`sketch2sim/instructions/hysys_template_base.py:217` to 221). The IR still lists the stream at both ends. So `name_map` finds the stream by its other end, then raises `NameResolutionError` ("which one of its units does not list"). D0 logs this as `d0_error` and ends with exit 8, with no `questions.json`. Only a stream that no unit lists is taken as unattached. D0 has read the skip before HYSYS opens, and drops it.
- Evidence: `build.skips.append(...)` is the only use of `skips`; the sides of `name_map` come from the IR's `to_unit` and `from_unit` (`completion.py:621` to 627); `except CompletionError as error: log("d0_error", ...)`, then `code = EXIT["error"]`. Read only; not run. Found by the area 3 agent; checked by me.
- Owner: B-S1.
- Request: B-S1, when `build.skips` is not empty, stop D0 by name before HYSYS opens, with a question that gives the unit, the stream and the fork's reason. Add a stand-in test.

### R28. should fix: a sheet that gives a column fewer than 10 stages is refused at `basis` with exit 2
- Where: `sketch2sim/optim/agents/basis_agent.py:101` (`SHEET_BASIS = "trays"`), 553 to 558; `sketch2sim/optim/spec_loop/defaults.csv:12` and 13 (`COLUMN-STAGES-MIN` 10, `COLUMN-STAGES-MAX` 100).
- Objection: a stage count that the sheet gives is the user's input. Outside 10 to 100 it is refused, with exit 2 and no `questions.json`. The floor's own source says "easy separations, fewer than 10 equilibrium stages", so a short column is a real column. The row's note calls the use of the book's bound as a range end "this table's choice". The sheet's count is also taken as trays (`SHEET_BASIS`), while the bound counts equilibrium stages.
- Evidence: `if stages is not None and not low <= stages["value"] <= high: raise BasisInputError(...)`; `except BasisInputError ...: return EXIT["refused"]` (lines 1334 to 1336). Found by the area 3 agent; checked by me.
- Owner: B-S2 (`basis_agent.py`); B-S1 (`defaults.csv`).
- Request: B-S2, take a count that the sheet gives as it stands, or make a count outside the range a named stop with a question until the advising session rules on the floor.

### R14. should fix: the spec_loop tests run on cs4's separation section from the bench hand sheet, so a stage written for cs4 passes them
- Where: `tests/optim/b_s1_helpers.py:42` to 92 (`UNITS`, `STREAMS`, `CONNECTIONS`) and `:455` to 467 (`crop_basis_block` reads `oracle2/answers.json`); `tests/optim/fake_spec_flowsheet.py:44` to 58; `tests/optim/test_spec_loop_stage.py:37`, 168 to 172, 257, 279, 290 to 296; `tests/optim/test_spec_loop_d0_driver.py:27`, 116 to 131, 432 to 434. Code: `sketch2sim/optim/spec_loop/stage.py:815` (`keys_of`); `spec_loop/d0_driver.py:962` (`_column_draw`).
- Objection: the tests of the start pair, of D0's arguments and of the export read `oracle2/answers.json`, a bench file (`STRUCTURE.md` at 14b5602, line 331). They run on a stand-in build of cs4's section, with its tags (T-101, V-102, V-103, C-101A/B, E-102, E-103, E-105) and its four components. They pin the values that this sheet and this stand-in give: the purity 0.996, Benzene and Toluene as keys, SRK, T-101's 25 stages with the feed on stage 12, LP Steam, `Q-C-101AB`, the tee split 0.9 and 23 trays. A stage that holds any of these values passes. Only one component boils above the product, so a `keys_of` that takes the heaviest component instead of the next one also passes. No test reaches the stop `no_heavy_key`. The only test of the draw expects the distillate ("Top Product"), and no stand-in has a product at the bottom (R1). The helper's text says "Names are the stand-in's own".
- Evidence: the lines above at 5da8789; `return component, heavier[0][1]`; `grep -rn no_heavy_key tests/optim` finds nothing. `RULES.md` rule 21 lets a part test use bench input, with the status "passed alone on cs4 (bench input)". Found by the area 6 agent; checked by me.
- Owner: B-S1.
- Request: B-S1, run the tests of `stage.py` and `d0_driver.py` on a made-up sheet with other names and other numbers. It needs a column whose product leaves at the bottom (R1), two components that boil above the light key, and a case that stops with `no_heavy_key`. Keep the bench sheet only in tests named as bench part tests (rule 21), and correct the helper's text.

### R7. should fix: a claim that names a stream the D0 record lacks ends the check with exit 8, not 13
- Where: `sketch2sim/optim/acceptance.py:1553` to 1555; `base_lookup.py:76`; `gate.py:1490` to 1492.
- Objection: section 4, point 3 and section 8, entry 1.3 make every mismatch "not accepted", exit 13. The checker runs both gates on the claim whatever its problems are. A claim that names a column, Recycle, feed, product or pin stream outside the D0 record makes the lookup raise `LookupError`; the gate re-raises any error that is not a COM error or a timeout, and the check ends with exit 8 and no `acceptance.json`.
- Evidence: `if claim is not None:` then `reader.gate(...)` twice, with `problems` unread; `raise LookupError(f"the base folder's lookup serves no {word} named {name!r}")`; `if not (is_com_error(error) or is_timeout(error)): raise`. Found by the area 4 agent; checked by me.
- Owner: A-S1.
- Request: A-S1, when the claim has problems, record both gates as "not run" (or run them on inputs taken from the D0 record), and end with 13 and `gate_inputs_mismatch`. Stand-in test: a claim with a foreign stream name.

### R8. should fix: a case that has lost a Recycle or its column ends the check with exit 8, so B2 and B3 cannot fail it
- Where: `sketch2sim/optim/acceptance.py:1341` and `:1354` (unguarded lookups in `LiveReader.read`), called at `:1551` outside any `try`.
- Objection: B2 ("the Recycles of the case are those of the D0 record") and B3 should fail such a case with 13. The reader looks up each Recycle and the column by name before `read_case` lists the operations, and a missing object raises out of the check: exit 8, no verdict. The bench copy (c) of section 6 deleted a leaf unit, so this path never ran.
- Evidence: `flowsheet = self.lookup("column_flowsheet", column.name)`, `op = self.lookup("recycle", recycle.name)`; B2's comparison (line 812) and `read_case` (line 1361) come after them; only the read after the reopen is caught (lines 1561 to 1569). Read only; HYSYS's behaviour on a missing name was not run. Found by the area 4 agent; checked by me.
- Owner: A-S1.
- Request: A-S1, run `read_case` first and read a Recycle or column that the case lacks as absent, so that its line fails. Stand-in tests: a deleted Recycle fails B2, a deleted column fails B3, each with exit 13.

### R9. should fix: nothing checks again that the base's gate files are the checker's
- Where: `sketch2sim/optim/record_check.py:915` to 930; `acceptance.py:1215` to 1235.
- Objection: section 4, point 3 and `STRUCTURE.md` 4.8 put the checker's `gate_inputs.json` and `gate_record.json` into the base, not the builder's. `export_chain` takes them from the accept folder, but `acceptance.json` hashes only the claim, and `record_check` never reads either file, so its PASS does not cover this link.
- Evidence: the word `gate_inputs` does not occur in `record_check.py`; the fields written into `acceptance.json` (lines 1215 to 1235). Found by the area 4 agent; checked by me.
- Owner: A-S1.
- Request: A-S1, `record_check` FAILs unless `base/gate_inputs.json` and `base/gate_record.json` are byte copies of the files in the accept folder that `acceptance.json` names.

### R32. should fix: rows P1, P2, P13 and P15 hold a passed status without items that their own column "Evidence kept" names
- Where: `docs/optimization/sprint/PARTS.md` at 14b5602, section 3, column "Evidence kept" against column "Evidence": P1 (line 41), P2 (42), P13 (54), P15 (56); section 2, rule 2 (line 28: a line is copied "when they prove the line").
- Objection: P2, P13 and P15 name "the commit of `PROMPT_READING.md`" as kept evidence. Each row says that the file does not exist yet, and no remote branch holds it, yet each holds `passed alone on cs4 (bench input)`. P2 also names the SHA-256 of `basis_diff.json` and the file `agents/llm_calls.jsonl`, and its evidence gives neither. P1 names "the topology file's SHA-256", and the row gives none. R-S1's committed hash list holds `fork/logs/step9_topology.json` of the copy that P3's chain half used, said to equal P1's, but P1's row does not cite it. P10 names `PROMPT_READING.md` only for its reviewer half, which stays `built on stand-ins`.
- Evidence: the two columns of each row; `git ls-tree -r --name-only` of every remote branch finds no `PROMPT_READING.md`.
- Owner: the advising session (`PARTS.md`; `PROMPT_READING.md` is its own debt, as the rows say).
- Request: advising session, write `PROMPT_READING.md` or take it out of "Evidence kept" with a reason. Until each named item exists, say in the row which item is missing. Cite in P1's row the hash of `step9_topology.json`.

### R15. should fix: `record_check`'s run-of-record line is tested with a fake git that answers any reference, and three of its conditions have no failing case
- Where: `tests/optim/test_record_check.py:633` to 635 (`ChainGit`), 772 to 778, 781 to 800, 820 to 840. Code: `sketch2sim/optim/record_check.py:687` (`DEC7`), 703 (`CHAIN_AGENTS`), 1137 to 1139 (`dec7_commits`), 1146, 1151, 1170 to 1172.
- Objection: `ChainGit` gives the set of dec7 commits for `rev-list --first-parent`, whatever reference follows. So a `dec7_commits` that reads `HEAD` or `origin/sprint/int-gen-1` passes, and a run from the build branch would read as a commit of dec7. Three other changes also pass every test. Dropping `or command.get("live_llm") is not True` passes, because the only case sets `agents="off"`. Dropping the comparison with `producer.code_commit` passes, because no case tests it. `CHAIN_AGENTS = ("builder",)` passes, because only a fallback of the builder is tested, not one of the basis agent.
- Evidence: `if args[:2] == ["rev-list", "--first-parent"]: self.asked.append(args); return 0, "\n".join(sorted(self.dec7))`; `asked` is asserted only for the `show` of `FREEZE.md` (line 869); `producer` and `live_llm` occur in the test file only in the stand-in's own record (lines 126 and 665). Found by the area 6 agent; checked by me.
- Owner: A-S1.
- Request: A-S1, let `ChainGit` answer only `rev-list --first-parent origin/sprint/dec7` and refuse any other reference. Add three cases: `live_llm` false with the agents on, a commit other than `producer.code_commit`, and a fallback of the basis agent.

### R16. should fix: the hash-chain tests assert only the link's number, so a single check can be deleted unseen
- Where: `tests/optim/test_plain_base.py:563` to 580 (the stand-in test behind `PARTS.md` P11's "`export` refuses when a recorded hash differs"); `tests/optim/test_record_check.py:752`. Code: `sketch2sim/optim/plain_base.py:1378` to 1411 (`export_chain`); `record_check.py:980` to 990.
- Objection: in `export_chain` each damage trips several checks, and the test asks only that "link N" is in the message. So each of these checks can be deleted with every test still passing:
  - the canonical comparison of link 4 (lines 1408 and 1409);
  - either check of link 1 (1378 to 1381);
  - any two of the three checks of the answers file (1388 to 1397);
  - the workbook's entry (no test changes the workbook);
  - "the checker judged another D0 record" (1398 and 1399; no test changes the D0 record).

  In `record_check`, the damage for link 4 appends a space to `basis_block.json`. The file's hash changes but its block does not, so the comparison that `STRUCTURE.md` 3.3, point 3 names (lines 980 and 981) can be deleted too. Lines 984 and 990 skip their comparison when `acceptance.json` lacks the key, though `ACCEPTANCE.md` section 5 makes both hashes fields of `inputs`.
- Evidence: the damages are parametrized with `words` "link 1" to "link 7" and checked by `assert words in str(caught.value)`; the link-4 damage is `c.basis.write_text(c.basis.read_text(...) + " ", ...)`. `grep -rn "made from another basis block\|checker judged another D0\|records another workbook\|names another drawing" tests/optim` finds nothing. See also `ACCEPTANCE.md` at 14b5602, line 71. Found by the area 6 agent; checked by me.
- Owner: A-S1.
- Request: A-S1, give each check its own damage, each asserting its own sentence. The damages: a block changed with its file hashes written again; a changed workbook; a changed `d0_record.json`; a `freeze_check.txt` without the drawing's hash; an `acceptance.json` without the two keys. Also let `record_check` FAIL when either key is missing.

### R17. should fix: the stop after a HYSYS stage in which a protected file changed (exit 5) is untested in two commands, and stage accept never compares the hashes with `RULES.md` section 5
- Where: `sketch2sim/optim/spec_loop/__main__.py:440` (`hashes_after`), 474, 652 to 659, 1358 and 1359; `sketch2sim/optim/acceptance.py:1745` to 1748; `sketch2sim/optim/run_search.py:602` to 614 (`LightGate.check`). Tests: `tests/optim/test_spec_loop_command.py:156` to 162; `tests/optim/test_acceptance.py:1282` to 1297.
- Objection: the spec_loop command and the checker each end with exit 5 when a protected file's hash changes during the stage, but no test changes a file during a stage of either. So each of these wrong versions passes every test: a `hashes_after` that is always False, a `main` without lines 1358 and 1359, or a checker without `if changed: return EXIT_PROTECTED`. The only protected-file test of spec_loop changes the expected hash, so the command refuses before the stage. The search's own close is tested (`test_run_search.py:1638` to 1652). There is also a gap in the code. The light gate of stage accept and of the search (`LightGate.check`) hashes the files before and after the stage, but never compares them with the hashes that `RULES.md` section 5 gives, as spec_loop's gate does (`__main__.py:85` to 88). A file changed before the stage passes it.
- Evidence: `grep -rn "hash_after\|EXIT_PROTECTED\|hashes_after" tests/` finds nothing; `if gate.changed: code = EXIT["hash_after"]`; `self.before = {str(p): _sha256(p) for p in self.protected}`; `RULES.md` at 14b5602, line 130 ("A mismatch: stop and ask"). Found by the area 6 agent; checked by me.
- Owner: B-S1 (spec_loop); A-S1 (`acceptance.py`, `run_search.py`).
- Request: B-S1 and A-S1, for each command, a stand-in test that changes a protected file during the stage and asserts exit 5 and no accepted record. A-S1, compare the hashes taken before the stage with those of `RULES.md` section 5, or say why not.

### R18. should fix: the reaction step's tests never pass through the real door, and the stand-in door checks neither the hold nor the record
- Where: `tests/optim/r_s1_helpers.py:267` to 298 (`FakeBlock`); `tests/optim/test_reaction_step.py:102` to 104 (every run). Code: `sketch2sim/optim/spec_loop/writer.py:926` to 961 (`hold`, `release`, `wait_idle`) and 1140 to 1163 (`_problems`); `sketch2sim/optim/reaction_step.py:749` to 752.
- Objection: `FakeBlock` checks only that a label is a verified registry id. Its `hold`, `release` and `wait_idle` only log. The real door refuses each of these:
  - a second hold;
  - a release with no hold;
  - a wait under the hold ("holds the solver: nothing solves");
  - a write with an empty ref or an unknown source;
  - a solver-free member written under the hold.

  So a reaction step that waits under its hold (line 749 moved below line 752), or that releases twice, passes `test_reaction_step.py`, and the error is first met on HYSYS. The recycle tests pin the order of hold, release and wait (`test_recycle_step.py:141` to 145); the reaction tests do not. No test of either step uses `writer.LoggedBlock`.
- Evidence: `def wait_idle(self) -> None: self.log.append({"label": "wait_idle"})`; `if self.hold_no: raise SessionError(... "holds the solver: nothing solves")`; `grep -rln LoggedBlock tests/optim` finds nothing. Found by the area 6 agent; checked by me.
- Owner: R-S1 (`reaction_step.py` and its tests); B-S1 owns the door.
- Request: R-S1, run one reaction-step test and one recycle-step test through `writer.LoggedBlock` on the fake, or give `FakeBlock` the door's checks of the hold and of the record.

## Below the twenty (least serious; each moves up when a place frees)

### R27. should fix: the public stop record gives every stop of `d0` and of the loop the same class
- Where: `tools/sprint/run_case.py:984` to 1013 (`error_class_and_code`), 1016 to 1021 (`public_record`), 287 to 300 (`SPEC_LOOP_EXITS`, `BASIS_EXITS`).
- Objection: a named stop leaves no traceback, so its class is its exit's name ("named_stop", "stop_b" or "refused"), and its place is the stage's module with no line. `d0` and `loop` share one module, so one class covers every stop of D0 and of the loop. Rule 17 (`RULES.md` at 14b5602, line 85) lets a build session write a fix after a test stops only when a stand-in test or a development run "shows the same error class". With a class this coarse, almost any stop meets that condition. The record also does not say which stop the test met.
- Evidence: `klass = EXIT_NAMES.get(stage, {}).get(result.exit_code, "exit_unknown")`; `code = CHILD_MODULE.get(result.child, RUN_CASE)`. `run_case.py` never opens a `questions.json`: its only `answers_to_questions` is the sheet's (line 798). Each stage writes the stop's code into its record (`"stop": stop.code`, `stage.py:1021`, `d0_driver.py:1406`). Found by the area 3 agent; checked by me.
- Owner: C-R.
- Request: C-R, add the stop's code to the class, for example `named_stop:drawn_reflux_return`. It is a word of the code, not a number of the case.

### R30. note: most named stops ask questions that no stage reads back
- Where: `sketch2sim/optim/agents/basis_agent.py:120` to 129 (the question ids and their text); `spec_loop/d0_driver.py:1034` and D0's other `q_*` ids (1164, 1180, 1218, 978); `spec_loop/answers.py:352` to 354.
- Objection: an answer under `answers_to_questions` is read back by its id only for the package and for a column's stages and feed stage, at `basis`. Other questions have no reader: the basis questions on tears, a substitution, the column count and a unit's type, and D0's `q_unit_*`, `q_columns`, `q_column_feeds_*`, `q_draw_*` and `q_reflux_return_*`. `answers.py` takes those entries only as located values. So these stops end a case for good, though their `questions.json` asks for an answer. An answer added after a test's failure (`USER_SHEET.md` section 6) cannot lift them. Point 7 (b) of that section (where such an answer goes) is still not decided at 14b5602; Haochen decides it before Sat 20:00.
- Evidence: the basis text reads "the others have no place in `s2s-answers-1` yet (section 6, point 7 (b))"; `answers.py` reads `yield f"answers_to_questions[{i}]", item["answer"]`; `USER_SHEET.md` at 14b5602, line 144. Found by the area 3 agent; checked by me.
- Owner: the advising session (7 (b)); B-S2 and B-S1.
- Request: advising session, decide 7 (b), or let `questions.json` mark these stops as ones that no answer can lift.

### R4. note: the basis instruction picks cs4's bed arrangement from the reactor's inlet pattern
- Where: `sketch2sim/optim/agents/instructions/basis.md:26`.
- Objection: "Choose two beds with a cold-shot mixer between them only when the reactor has exactly two inlets, one of which is a cold shot" is cs4's arrangement written as a rule of the drawing's pattern. So the two-bed answer on cs4 (`PARTS.md` P2: R-101 `conversion_reactor_as_two_beds`) follows from the instruction and shows no choice of the agent. A reactor with two reactant feeds and no cold shot has no line (`conversion_reactor_as_pfr` takes every feed: `completion.py:1450`).
- Evidence: read `basis.md` lines 21 to 31; `completion.py` 1372 to 1480. `KNOWLEDGE_FLOW.md` item 8 says the menu was made for cs4, not that the instruction picks from it by pattern.
- Owner: B-S2 (`basis.md`); the advising session (`KNOWLEDGE_FLOW.md`, `PROMPT_READING.md`).
- Request: B-S2, give `basis.md` a line for a reactor with several feeds and no cold shot. Advising session, say in `KNOWLEDGE_FLOW.md` item 8, and in `PROMPT_READING.md` when it is written, that `basis.md` line 26 fixes the bed count from the inlet pattern.

### R29. note: a unit outside the closed lists can reach the chain typed by its ports, and pass every stage
- Where: `sketch2sim/optim/agents/basis_agent.py:1207` and 1208 (the `unit_type` stop reads only the type that the fork chose); `sketch2sim/instructions/instantiation_instructions_simple_v5.txt:116` to 121.
- Objection: the fork's instructions type an unknown unit by its ports. One in and two out is a separator; N in and one out is a mixer; one in and one out is a heater, a valve or a separator. So a unit that no closed list holds can arrive as a flash drum or a mixer, and the stop of `STRUCTURE.md` section 1 never sees it. The fork is frozen (rule 10).
- Evidence: `outside = {u: t for u, t in record.types.items() if t not in buildable}`; the instructions read "Unknown equipment: do NOT invent a type. Decide by topology:". I did not check whether the fork's record marks a unit typed this way. Found by the area 3 agent; checked by me.
- Owner: the advising session; B-S2.
- Request: advising session, rule whether a unit typed by its ports counts as outside the closed lists. B-S2, if the fork's record marks such a unit, stop on it by name.

### R33. note: the script that wrote P1's `fork_input.json`, the fork input of every cs4 chain run, is kept outside the repository
- Where: `docs/optimization/sprint/PARTS.md` at 14b5602, line 41 (P1: "`fork_input.json` was written by R-S1's wrapper, with `written_by` "hand""); `progress/R-S1.md` at the head of `origin/sprint/r-s1-steps` (03b2efc), line 438.
- Objection: every chain run on cs4 takes P1's folder with `--fork-from` (`PARTS.md` section 2, rule 6), so its `fork_input.json` is an input of each run of record on cs4. The wrapper `p1_fork_run.py` that wrote it is "kept outside the repository (scratch ...)" and copied into the run folder on machine A. The repository holds its SHA-256, not its text, so a reader cannot see how the record was made.
- Evidence: R-S1's note, line 438, gives the wrapper's SHA-256 "before the review".
- Owner: R-S1.
- Request: R-S1, commit `p1_fork_run.py` as it ran (bench code under `tools/`, if the advising session so classes it), with the SHA-256 of the copy in the run folder, and cite it in P1's row.

### R3. note: a liquid-phase or reversible reaction is a named stop that `STRUCTURE.md` section 11 does not state
- Where: `sketch2sim/optim/reaction_step.py:302` (`GAS_REGIMES`), `:304` (rate per bed or reactor volume only), `:318` (one frequency factor and one activation term per set), `:353` (`phase=VAPOUR_PHASE`); `design_basis.py:430` (`regime` is `homogeneous_gas`, `heterogeneous_catalytic` or `unknown`).
- Objection: the reaction step builds only forward power laws in the gas phase: a liquid-phase reaction, a reaction rate given per catalyst mass or void volume, or a law with a reverse term stops with a question. That is a named stop, not a silent skip, but section 11, item 3 says only "kinetics that the user gives, in plug-flow beds", so a reader of the paper would not know that cs4's kind of reaction (gas phase, catalytic, irreversible) is the only kind the step builds.
- Evidence: read `reaction_step.py` 40 to 70 and 296 to 354; `design_basis.py` 424 to 470.
- Owner: R-S1 (`reaction_step.py`); the advising session for `STRUCTURE.md` section 11.
- Request: advising session, add to `STRUCTURE.md` section 11, item 3: "gas phase only; forward power laws only; rate per bed or reactor volume only (`reaction_step.build_law`)".

### R13. note: the settings catalogue names cs4, and every workbook made from the template carries the word
- Where: `sketch2sim/optim/settings/catalogue.py:1179` (`_col("scope", "text", "The equipment scope, e.g. cs4.", True)`); the shipped template `sketch2sim/optim/settings/optim_settings.xlsx`, sheet `readme`, cell H163.
- Objection: a chain module's text names the case, and the readme of every workbook made from the template (a test's too) prints it. The loader does not read the readme sheet, so no value follows from it; the string audit reads `catalogue.py`, not the workbook.
- Evidence: every cell of the template at 5da8789, read from the file's XML: this is its only case word, and no number of the template equals a comparison-only value of a development case beyond a chance match of a correlation constant. I did not run the audit, so I cannot say whether its count holds this line.
- Owner: A-S2 (`catalogue.py`, the template; `RULES.md` section 4, A-S2's row, third exception, on the advising session's word).
- Request: A-S2, replace "e.g. cs4" with a case-free example and rebuild the template.

### R10. note: the search's folder check takes a bench or unsearchable acceptance
- Where: `sketch2sim/optim/plain_base.py:569` (`_check_acceptance`).
- Objection: `check_folder`, the search's entry check, asks of `acceptance.json` only its format, `accepted` and the case's hash. An `inputs_check` of `"bench"` or `searchable` false passes it; only `export_chain` (lines 1336 to 1342) and `record_check` (line 920) refuse them. Today the gate-status checks of `check_folder` stop an unsearchable base anyway; a bench acceptance is stopped only by `record_check`, after the search.
- Evidence: read lines 569 to 581. Found by the area 4 agent; checked by me.
- Owner: A-S1.
- Request: A-S1, `_check_acceptance` also requires `inputs_check == "ok"` and `searchable` true.

### R11. note: B5 counts a value unknown before and after as equal, and B1, B2 and B4 are read by the checker's own reader
- Where: `sketch2sim/optim/acceptance.py:883` (`_close`: `return a is b` for two unknowns) and `:1336` to 1360.
- Objection: section 1 asks that each value read again equals the value before; an unknown on both sides passes B5 without a word. Section 1 also says B1, B2 and the flow of B4 are read through stage 1 of `gate.run_gate`; the code reads them itself and uses the gate for M1 only. The pass rules still hold, but the gate's idle test also reads each column's `SolvingStatus`, and B1 does not.
- Evidence: read lines 883 to 909 and 1331 to 1360; `gate.py` 1087 (`SolvingStatus` read per column) and 1198 to 1205 (the idle test). Found by the area 4 agent; checked by me.
- Owner: A-S1; the advising session for the page.
- Request: A-S1, name such values in B5's detail. Advising session, say in section 1 which reader decides B1, B2 and B4.

### R19. note: the reader of the bench list is tested only on a made-up page with one path per row
- Where: `tests/optim/c_r_helpers.py:378` to 381 (`write_structure_md`); `tests/optim/test_run_case.py:42`, 511 to 537. Code: `tools/sprint/run_case.py:591` to 614 (`bench_list`), 1461 to 1478 (`check_fork_from`).
- Objection: every test page has one path per row, so a reader that takes only the first path of a row passes. On the real table (`STRUCTURE.md` section 10 at 14b5602, lines 328 to 332), such a reader would miss:
  - five of the six run folders of the first row, among them `runs/m1_cs4_oracle/`;
  - `tests/optim/fixtures/cs4_inputs/` and `tests/optim/fixtures/cs4/`;
  - `oracle2/source.json` and `FACTS.md`.

  The real rows' other tokens are not exercised either. `results/probe11_cs4_oracle.hsc` is read as a path from the checkout's root, and the branch name `sprint/b-s1-spec-loop` is read as a path. Both are harmless today, because `tools/hysys_probes/` is listed whole. `test_fork_from_refusals` asserts only the exit code. Without the check "holds no fork_input.json", `_load_json` still refuses with the same code.
- Evidence: ``rows = "\n".join(f"| `{item}` | made up |" for item in bench)``; the table's rows at 14b5602. Found by the area 6 agent; checked by me.
- Owner: C-R.
- Request: C-R, run `bench_list` on a copy of that table as it stands at the head of `origin/sprint/dec7` and assert its paths, and assert the texts of the refusals.

### R20. note: the search's tests read the cs4 bench workbook and cs4's names
- Where: `tests/optim/a_s1_helpers.py:380` to 398 (`CS4_BENCH_WORKBOOK`, `workbook_source`), 418 (every workbook is copied from it), 36 (feeds of toluene and hydrogen), 97 (`H2_to_tol_fresh`), 437 (`R101_V1`); `tests/optim/test_run_search.py:200` (every `Case`).
- Objection: every launcher test copies `tools/bench/cs4_settings/optim_settings.xlsx`, a bench file (`STRUCTURE.md` section 10, the paragraph of amendment 19), so a `run_search` that needs a cs4 row passes. Amendment 16B.7, point 4 gives the bench workbook to A-S2's tests whose assertions name a row written for cs4; the others keep `TEMPLATE_PATH`. While the search's engine is the bench `metrics_engine` (R2), some launcher tests may need those rows. I could not tell which without running them.
- Evidence: "the cs4 bench workbook, because the stand-in bases here are cs4-shaped and the stand-in engine reports the price of toluene" (lines 391 and 392). `test_record_check.py:902` uses the workbook as 16B.7 allows: there the cs4 rows must fail. Found by the area 6 agent; checked by me.
- Owner: A-S1.
- Request: A-S1, name the tests that need a cs4 row, and give the others the template and made-up names.

### R21. note: `check_proposal`'s refusal of a proposal with no reference has no failing test
- Where: `sketch2sim/optim/spec_loop/proposals.py:155` to 158; `tests/optim/test_spec_loop_templates.py:107` to 170 (`test_each_fault_is_reported`).
- Objection: a `check_proposal` without the check passes every test. Only the door's own refusal of an empty ref is tested (`test_spec_loop_writer_status.py:1378` to 1381).
- Evidence: no test holds "names no reference" or `ref=""` for a proposal. Found by the area 6 agent; checked by me.
- Owner: B-S1.
- Request: B-S1, add a case with an empty `ref` to `test_each_fault_is_reported`.

### R22. note: B-S2's import guard leaves out the reviewer agent
- Where: `tests/optim/test_agents_a1_note.py:420` (`CHAIN_MODULES`); `sketch2sim/optim/agents/reviewer.py:44`.
- Objection: stage accept runs the reviewer, but a bench import added to `reviewer.py` passes the guard. Today it imports only `run_folder` and `_harness` of the project. P-S1's import audit of a run would still list such an import.
- Evidence: `CHAIN_MODULES = ("_harness", "a1_slots", "a1_variables", "a2_strategy", "a3_tradeoff", "basis_agent")`. Found by the area 6 agent; checked by me.
- Owner: B-S2.
- Request: B-S2, add `reviewer` to `CHAIN_MODULES`.

### R35. note: amendment 20 lets a general correction of the top rule in only if the three development cases keep their starts
- Where: `docs/optimization/sprint/briefs/AMENDMENTS.md` at 987666a, line 1883 (20.3, R1, third point); code: `sketch2sim/optim/spec_loop/stage.py:1192` (the boiling order over every component of the case) and 1318 (`keys_of`), at 02ebc53.
- Objection: the top rule takes its heavy key from every component of the case, not from the column's feed (R1). The ruling says the candidates "are narrowed to the components present in the column's feed only if a test shows that the starts on cs4, on its separation section and on Oracle 3 stay the same". So whether a general rule is corrected depends on what it does to the developed cases. A strong outside reader would call that a rule chosen around those cases. The narrowing follows from the definition of the keys, which are adjacent in volatility among the components of the column's feed, as 20.3, R1 (b) itself rules for the bottom rule.
- Evidence: the ruling's text; `boiling = {c: float(props[c]["tb_C"]) for c in case.component_order}`; `start_rule.py:14` to 17 (the bottom rule takes its keys among the components present in the column's feed).
- Owner: the advising session; B-S1 (`stage.py`).
- Request: advising session, decide the top rule's candidates by the definition of the keys, and report the starts of the development cases as a result, not as a condition. B-S1, then take the heavy key among the components of the column's feed, as `start_rule.bottom_keys` does.

### R36. should fix: a test of stage basis fails in the build, and no test runs stage basis through the real fold
- Where: `tests/optim/test_agents_basis.py:523` to 535 (`test_until_the_fold_is_built_each_return_found_stops_by_d0s_name`), 555 to 568, 1005 to 1014; code `sketch2sim/optim/agents/basis_agent.py:278` to 280 (`fold=` in `load_seam`), 285 (`FOLD_MODULE`), 293 to 319 (`fold_from_spec_loop`), 1410 (`load_fork_record(folder, seam, sheet.answers)`); `spec_loop/reflux_fold.py:648` and 335 (`_ways(build)` reads `build.column_feeds`). At 02ebc53.
- Objection: the test assumes that the fold's module is absent ("the module of the fold is not in this checkout"). In the build it is there, and it imports: every name that it takes from `completion`, `completion_exec`, `hysys` and `d0_driver` exists. So `fold_from_spec_loop(d0)` returns the real fold, which reads `object().column_feeds` and raises `AttributeError`, and line 535 expects None where it gets the fold. The build was merged with no test run (02ebc53's message: "merge only: no test ran on machine A"). The other side is open too: no test reaches the real fold through `load_seam`. Each of these wrong versions passes every test:
  - `fold=None` in `load_seam`;
  - a misspelled `FOLD_MODULE`, which falls back to detection without a word (the seam test puts its stand-in under `ba.FOLD_MODULE` itself, line 563);
  - line 1410 without `sheet.answers`, so that stage `basis` never stops on an added answer that names the return, as stage `d0` will.
- Evidence: `fold = ba.fold_from_spec_loop(d0)  # the module of the fold is not in this checkout`; `view, topo, build = {"units_unit_view": []}, {"units": {}}, object()`; `assert ba.fold_from_spec_loop(SimpleNamespace()) is None`; `except ImportError: module = None`. The `load_seam` test asserts only `package_list` and `stage_range`. Read only; not run. Found by the tests agent; checked by me.
- Owner: B-S2.
- Request: B-S2, make that test force the fallback (`monkeypatch.setitem(sys.modules, ba.FOLD_MODULE, None)`). Add two stage tests through `load_seam()` on neutral records: a foldable return (folded, no tear asked), and an added answer that names the return (the stop). The suite runner of machine C (21A.2): run `test_agents_basis.py` on 02ebc53 and record the result.

### R37. should fix: the bench list that the chain and the audit read leaves out the bench files of amendments 12 and 19 and the new cs4 fork records
- Where: `tools/sprint/run_case.py:638` to 682 (`bench_list` reads `tables[0]` only) and 1559 to 1571 (the input check); `STRUCTURE.md` at 987666a, section 10: lines 328 to 334 (the first table), 345 and 347 (the paragraphs of amendments 12 and 19), 355 (the audit counts "the first table above"); `tools/paper/no_cs4_tokens.txt:85` to 144 (its bench paths end with amendment 12's two files); `tests/optim/fixtures/fork_records/cs4_p1/` and `cs4_section/` (new at 02ebc53).
- Objection: section 10 names five bench files only in paragraphs, not in its table:
  - three of amendment 19: `tools/bench/cs4_settings_rows.py`, `tools/bench/cs4_settings/optim_settings.xlsx` and `tools/bench/p12b_price_sheet.py`;
  - two of amendment 12.

  The chain's input check and the audit's read only the table. So `--workbook tools/bench/cs4_settings/optim_settings.xlsx`, the cs4 bench workbook, passes both. The page says "P-S1 adds bench path tokens for them to its token list", but the list holds none of the three. The new fork records of cs4 are bench input too: they hold cs4's unit tags and names, such as `T-101` and "Benzene Column", six lines in each script. Tests of chain modules read them (`test_spec_loop_reflux_fold.py` and `test_spec_loop_d0_driver.py`), and no page or token names their folder. Their guard asserts only that nothing is found, as amendment 20, 20.2.2, point 12 asks, so it cannot let cs4-shaped code pass.
- Evidence: `for row in tables[0] if tables else []:`; `if under(path, bench): raise Refused(...)`; `path tools/bench/acceptance_bench.py` is the token list's last bench path. Read only; not run. Found by the tests agent; checked by me.
- Owner: the advising session (`STRUCTURE.md` section 10); C-R (`run_case.py`); P-S1 (the token list); B-S1 (the guard tests).
- Request:
  - Advising session: put every bench file and folder into the first table of section 10, the fork records included.
  - P-S1: add their tokens.
  - C-R: add a test that `--workbook` under the bench workbook is refused.
  - B-S1: name the two guard tests on the cs4 records as bench part tests (rule 21).

### R38. should fix: the read-back after the fold removes the stream, and step 7's ends check, have no failing test
- Where: `sketch2sim/optim/spec_loop/reflux_fold.py:916` to 920 (`line["ok"] = gone and onward`) and 407 to 414 (step 7's `to_unit` and `from_unit`); tests `tests/optim/test_spec_loop_reflux_fold.py:701` to 704 (the stand-in `Remove` always drops the stream), 726 to 735 and 741 to 749 (each mode acts only on `DeleteFeedStream`), 856 to 862; `tests/optim/test_hysys_b_s1_probe33.py` (its stand-in removal raises).
- Objection: the structure step's read-back shows that the case was changed as the fold record says (amendment 20, 20.2.2, point 8). No stand-in `Remove` keeps the stream or leaves the tee with other outlets. So `line["ok"] = True` at line 920 passes every test, and probe 33's verdict rests on that `ok`. No test changes step 7's `to_unit` or `from_unit` either, so the ends check can be deleted unseen.
- Evidence: the lines above. `grep -n to_unit tests/optim/test_spec_loop_reflux_fold.py` finds only the stand-in record's own builder (lines 158 and 168). Read only. Found by the tests agent; checked by me.
- Owner: B-S1 (the helper session of task H5).
- Request: B-S1, add three cases, each failing first: a mode whose `Remove` keeps the stream, one whose tee reads other outlets, and a step 7 record with a wrong `to_unit`.

### R39. note: the free rounds' time guard falls to 0 s, with no message, when the harness's pin cannot be imported, and no test pins it
- Where: `sketch2sim/optim/spec_loop/stage.py:338` to 347 (`builder_try_s`) and 1495.
- Objection: `builder_try_s` keeps a free round from starting inside the end reserve (review T9-r, finding 6). On an `ImportError` it returns 0.0, and no test calls it. So a renamed `pin_entry_for`, or `return 0.0`, passes every test and turns the guard off. The free-rounds test sets the try's length by hand (`test_spec_loop_free_rounds.py:934`).
- Evidence: `except ImportError: return 0.0`; `grep -n builder_try_s tests/optim/*.py` finds nothing. Found by the tests agent; checked by me.
- Owner: B-S1.
- Request: B-S1, add a stage test that `try_s` equals `pin_entry_for("builder").deadline_s` with the agents on, and on the int-gen builds treat a missing harness as an error, not as 0 s.

## Answered or moved

- R5 (should fix; a base whose only gate label is `balance` was not searchable): fixed at 02ebc53. A-S1 8378467 (`plain_base.balance_only`, `plain_base.py:876` to 896, decides from the label and the gate's hidden reads; `judge`, `acceptance.py:1160`; `check_folder`, `plain_base.py:945` and 1022 to 1036; the export and the search's base check) and A-S2 6c4f48e and 6a73e23 (E1 costs such a base row by a second read: `evaluator.py:967`, 3372 to 3410). Tests: `test_acceptance.py:297` (balance alone gives exit 0 and SEARCHABLE yes; with `spec_not_met` or `no_product`, 14), `test_plain_base.py:213`, 230 and 256, `test_screening_engine.py:1408`, 1459 and 1499, `test_run_search.py:1986`. Read, not run. R10 stays open.
- From the area 3 agent: its finding 2 (a product at the bottom) is R1; its note on `metrics_engine.py` (cs4 names on the search's path) is R2.
- From the area 4 agent: the three benchmark rules in `acceptance.py` (M4 the worse of its two parts; M1 the worse of its two parts for a case with no reaction; CONVERGED ONLY yes on a sign `fail` of M4, lines 1037, 1076 to 1078 and 1120 to 1124) ran ahead of `ACCEPTANCE.md` at c75f8ad. Answered: `ACCEPTANCE.md` at 14b5602 holds them (section 2, M1 and M4; section 3, point 2; section 8, entry 6; amendment 19A, C7), and 7446ff5 holds d87a0fb. Left: the code's comments cite "ACCEPTANCE.md, section 8; amendment 19"; they could cite entry 6 and 19A.
- From the area 4 agent, too small for the list (A-S1): the module text of `acceptance.py` (lines 29 to 31) still says the weight rule waits for Haochen's word, which section 8, entry 3 records at 15:53; a wall deadline inside a read block ends with exit 4 (`SessionTimeout`), not 11.
