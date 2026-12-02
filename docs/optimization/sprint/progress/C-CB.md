# Progress note: stream C-CB (case basis)

## Questions for Haochen

None open. The question of step 1 (a feed composition whose fractions do not add up to one) is settled without a constant chosen by hand: see "What each function does", item 1.

## Working folder and branch

- Machine A, 1 December 2026, night (amendment 8, item 3). Working folder: the worktree folder that the desktop app made for this session, `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\c-cb-case-basis-54a60b`. It replaces `C:\work\wt_c-cb` of the start prompt; no `git worktree add` was run.
- Branch `sprint/c-cb-case-basis`, cut at 22ec6ac (the head of `sprint/dec7` when the stream started; it holds amendment 8), pushed with upstream.
- Python: `C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe`, run from inside the working folder; `import sketch2sim` resolves to `sketch2sim\__init__.py` of the working folder (checked 1 December).
- Files owned: `sketch2sim\optim\case_basis.py`, `tests\optim\test_case_basis.py`, this note. Nothing else is edited.
- If the stream is reopened later on another machine or account (amendment 6, list "C-CB", item 7), it works in the folder that the advising session names, on this branch.

## Done (step, commit)

- Step 0: branch, signatures fixed (below), this note. Commit 9e4db39.
- Step 1: `sketch2sim/optim/case_basis.py` and `tests/optim/test_case_basis.py`; 122 passed. Commits 2a09b9e and 05f3e06.
- Step 2: one review agent read both files and re-derived every formula; its findings and what was done with each are under "Review" below. `C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe -m pytest tests\optim\test_case_basis.py -q`: 134 passed; `ruff check` and `ruff format --check` clean on both files; a sweep of 1,000,000 calls with random and extreme inputs gave no exception other than the named errors and no result that is not finite. Commit 683d990.
- Step 3: this note lists each function, each DEFAULT with its source and what B-S1 and C-R may rely on (written at step 2, completed here). Parked after the push, 2 December 2026, about 00:35.

## Next step

Parked after the push. The advising session merges the branch at merge 1 (amendment 8, item 3). A later request for a change of the file reaches the stream through the resume prompt of this note.

## Signatures (fixed at step 0; not changed afterwards)

Amendment 4 fixes the names and the first arguments; the details it leaves open are chosen here.

| Function | Arguments | Returns |
|---|---|---|
| `mass_to_molar_feed(flow, unit, composition, basis, molecular_weights)` | `flow` > 0 in `unit`; `unit` one of `"kmol/h"`, `"kg/h"`, `"t/h"` (the flow units of `ANSWERS_FORMAT.md`); `composition` a mapping component -> fraction; `basis` `"mole"` or `"mass"`; `molecular_weights` a mapping component -> kg/kmol, for every component of `composition` | `MolarFeed`: `flow_kmol_h`, `mole_fractions` (same components, same order), `mean_molecular_weight` (kg/kmol), `composition_sum` (the sum of the fractions as given) |
| `to_kpa_abs(value, unit, gauge)` | `unit` one of `"kPa"`, `"bar"`, `"MPa"`; `gauge` a bool (True for a gauge reading), or the `pressure_basis` string `"gauge"` or `"absolute"` | float, kPa absolute |
| `default_stages(alpha, x_distillate, x_bottoms, x_feed)` | light-key mole fractions; `x_feed` added for Kirkbride and the mass balance | `StageEstimate`: `n_min`, `n_from_multiple`, `n_stages`, `clipped`, `kirkbride_ratio`, `n_above_feed`, `feed_stage`, `rule` |
| `default_reflux(alpha, x_feed, x_distillate)` | light-key mole fractions | `RefluxEstimate`: `theta`, `r_min`, `reflux_ratio`, `rule` |
| `alpha_from_boiling_points(tb_light, tb_heavy, pressure)` | normal boiling points in degrees C; `pressure` in kPa absolute | float, the relative volatility |

A bad input raises a subclass of `CaseBasisError` (itself a `ValueError`).

## What each function does

All five are pure: no file read, no HYSYS, no model call. Every number of the file is in `CONSTANTS` (name, value, unit, kind, meaning, book, locator); `kind` is `DEFAULT` for a constant chosen by hand, `equation` for a constant of a cited equation, `unit` for the definition of a unit or of a reference state.

1. `mass_to_molar_feed(flow, unit, composition, basis, molecular_weights) -> MolarFeed`. The fractions must add up to one within the rounding of their own digits: the sum may miss one by at most half a unit in the last decimal place of each fraction as given (0.333 three times passes; 0.2 and 0.3 do not), plus the rounding of the floats; a whole-number fraction is exact. Beyond that: `FractionError`. Within it, the fractions are divided by their sum, and the sum as given is returned as `composition_sum` for the caller's log. The digits are those of the number's shortest decimal form, which are the digits it was written with when it was read from text. On a mass basis x_i = (w_i/M_i) / sum_j (w_j/M_j). The mean molecular weight is sum_i x_i M_i; a flow in kg/h or t/h divided by it is the flow in kmol/h; a flow given in kmol/h keeps its value. No DEFAULT.
2. `to_kpa_abs(value, unit, gauge) -> float`. Multiplies by `KPA_PER_UNIT[unit]` and, for a gauge reading, adds `ATMOSPHERE_KPA` (DEFAULT). The result must be a finite number above zero. A pressure drop has no basis: convert its unit with `KPA_PER_UNIT`.
3. `default_stages(alpha, x_distillate, x_bottoms, x_feed) -> StageEstimate` (rule `case_basis.default_stages`). Fenske's minimum n_min; `STAGE_MULTIPLE` x n_min rounded up to a whole stage; clipped to the declared range `STAGE_RANGE_MIN` to `STAGE_RANGE_MAX`, both ends included (`clipped` is None, `"low"` or `"high"`); a separation whose n_min reaches the range's end raises `SeparationError`. Feed stage by Kirkbride, with N_r and N_s as the equation defines them (stages above the feed; stages below it, the reboiler included), so N_r + N_s = n_stages and the feed enters stage N_r + 1. N_r = n_stages x r / (1 + r) is rounded to the nearest whole stage and kept between 1 and n_stages - 2. The logarithms are summed, so no product overflows. Two float effects are stated in the docstring: a multiple within float rounding of a whole number may round up to one stage more, and an exact tie of N_r at a half may go either way. When the count is clipped at the high end it is less than twice n_min, so the start reflux of `default_reflux` (paired with twice n_min) is low for it.
4. `default_reflux(alpha, x_feed, x_distillate) -> RefluxEstimate` (rule `case_basis.default_reflux`). Underwood for a saturated-liquid feed (q = 1), binary, heavy key as reference: theta = alpha / s with s = 1 + (alpha - 1) x_F; r_min = alpha x_D / (alpha - theta) + (1 - x_D) / (1 - theta) - 1, computed in its simplified form (x_D s - alpha x_F) / ((alpha - 1) x_F (1 - x_F)), which has no difference of close numbers in a denominator; `reflux_ratio` = `REFLUX_FACTOR` x r_min. A non-positive r_min (the distillate no richer than the vapour in equilibrium with the feed), or one beyond the range of a float, raises `SeparationError`.
5. `alpha_from_boiling_points(tb_light, tb_heavy, pressure) -> float` (rule `case_basis.alpha_from_boiling_points`). Ideal mixture, alpha the ratio of the vapour pressures. Each vapour pressure from ln P = A - B/T with B from Trouton's rule (dH = `TROUTON_RATIO` x R x Tb) and A from P(Tb) = `NORMAL_BOILING_PRESSURE_KPA`, so ln(P_i/P_nb) = 10 (1 - Tb_i/T). The top is at the light key's boiling point at the column pressure and the bottom at the heavy key's; alpha is the geometric mean of the two: ln alpha = (10 - ln(P/P_nb)) (Tb_heavy - Tb_light) (1/Tb_light + 1/Tb_heavy) / 2, boiling points in kelvin. An estimate that is 1 in floating point raises `VolatilityError`; one beyond the range of a float raises `InputValueError`.

## Every DEFAULT with its source (each page read by this stream in the book named)

| Constant | Value | Used by | Source |
|---|---|---|---|
| `ATMOSPHERE_KPA` | 101.325 kPa | `to_kpa_abs` (gauge readings) | Perry's Chemical Engineers' Handbook, 8th ed. (2008), Table 1-14, p. 1-20 (1 atm = 101,325 N/m2); also Section 10, p. 10-8 (the standard barometric pressure) |
| `TROUTON_RATIO` | 10 (latent heat at the normal boiling point over R Tb) | `alpha_from_boiling_points` | Perry's 8th ed., Section 4, p. 4-13 (Trouton's rule) |
| `STAGE_MULTIPLE` | 2 | `default_stages` | Seider et al., Product and Process Design Principles, 4th ed. (2017), Section 13.2, Step 4, p. 388 (N/Nmin about 2 at R/Rmin = 1.3). The same value: Turton et al., 4th ed. (2012), Table 11.13, item 6 (PDF p. 387); Couper et al., Chemical Process Equipment, 2nd ed. (2005), Rules of thumb, distillation item 6 (p. xii) |
| `REFLUX_FACTOR` | 1.3 | `default_reflux` | Seider 4th ed., Section 13.2, Step 4, p. 388 (R/Rmin typically 1.1 to 1.5; 1.3 goes with N/Nmin about 2). Inside the 1.2 to 1.5 of Turton 4th ed., Table 11.13, item 5 (PDF p. 387) |
| `STAGE_RANGE_MIN` | 10 equilibrium stages | `default_stages` | Seider 4th ed., Section 13.2, Step 4, p. 388: the book names 10 as the bound of the easy separations when it chooses R/Rmin (the higher R/Rmin for them). Using it as the end of a range is this file's choice; the book does not clip |
| `STAGE_RANGE_MAX` | 100 equilibrium stages | `default_stages` | Seider 4th ed., Section 13.2, Step 4, p. 388: the book names 100 as the bound of the difficult separations (the lower R/Rmin for them). Using it as the end of a range is this file's choice |

The declared DEFAULT stage range is 10 to 100 equilibrium stages, both ends included.

Not DEFAULTs, listed with their sources too: `KIRKBRIDE_EXPONENT` 0.206 (the Kirkbride equation, Towler and Sinnott, Chemical Engineering Design (2008), Eq. (11.62), p. 676); `NORMAL_BOILING_PRESSURE_KPA` 101.325 kPa (the pressure of a normal boiling point, Perry's 8th ed., Section 2, p. 2-471); the unit definitions `KG_PER_TONNE` 1000 (Seider 4th ed., p. 436), `KPA_PER_BAR` 100 (Perry's 8th ed., Table 1-5, p. 1-12), `KPA_PER_MPA` 1000 (Perry's 8th ed., Table 1-3, p. 1-2), `KELVIN_AT_0C` 273.15 (Perry's 8th ed., Table 1-11, p. 1-18).

The equations: Fenske, Towler and Sinnott Eq. (11.58), p. 675 (the minimum includes the reboiler), and Seider Eq. (13.1), p. 387; Kirkbride, Towler and Sinnott Eq. (11.62), p. 676, with N_r and N_s as defined there (the book's Example 11.8, p. 681, splits the stages without the reboiler instead; the definition is followed); Underwood, Towler and Sinnott Eqs. (11.60) and (11.61), pp. 675-676, with q as defined in Section 11.5, p. 655; the geometric mean of the top and bottom relative volatilities, Towler and Sinnott, p. 675; the vapour-pressure form ln P = A - B/T, Perry's 8th ed., Eq. (4-141), p. 4-13; the relative volatility of an ideal mixture as the ratio of vapour pressures, Turton 4th ed., Table 11.13, item 2 (PDF p. 387). No worked example of a book is used in the tests: every check is a hand calculation on made-up numbers.

## What B-S1 and C-R may rely on

- The five names, their arguments and their result types above, fixed since step 0. `KPA_PER_UNIT` converts the unit of a pressure drop.
- Every bad input raises a subclass of `CaseBasisError` (a `ValueError`), and no other exception for arguments of the documented types: `UnknownUnitError` (a unit, a composition basis or a pressure basis outside its list), `FractionError` (a fraction outside 0 to 1, at 0 or 1 where a rule needs an inner value, or a composition that misses one beyond the rounding of its digits), `VolatilityError` (alpha of 1 or less, a light key that does not boil first, or an estimate that rounds to 1), `SeparationError` (fractions out of the order x_bottoms < x_feed < x_distillate, an Underwood minimum that is not a positive finite number, a Fenske minimum at or beyond 100 stages), `InputValueError` (a flow, composition, molecular weight, pressure or temperature missing or out of range, or a result beyond the range of a float).
- Units: flows `"kmol/h"`, `"kg/h"`, `"t/h"`; pressures `"kPa"`, `"bar"`, `"MPa"`; molecular weights in kg/kmol; boiling points in degrees C; the column pressure of `alpha_from_boiling_points` in kPa absolute (the output of `to_kpa_abs`). The arguments carry no unit, so a boiling point in kelvin or a pressure in bar passes unnoticed: convert first.
- The column rules see a binary of the two keys: every `x` is the light key's mole fraction and the heavy key's is 1 - x. For a stream with more components, a caller that passes x = x_LK / (x_LK + x_HK) keeps the key ratio of the Fenske equation exact; the Kirkbride B/D and the Underwood root then count the two keys only, an approximation.
- Stages are equilibrium stages counted as Fenske counts them: the reboiler is one, a partial condenser is one, a total condenser none. Stage 1 is the top stage, stage `n_stages` the reboiler, and `feed_stage` lies between 2 and `n_stages` - 1. If the simulator counts trays without the condenser and the reboiler (B-S1 checks this against its probe), a total condenser gives `n_stages` - 1 trays with the feed on tray `feed_stage`, and a partial condenser gives `n_stages` - 2 trays with the feed on tray `feed_stage` - 1.
- A value filled by a rule is logged as DEFAULT under the rule's name, a key of `DEFAULT_RULES` (`case_basis.default_stages`, `case_basis.default_reflux`, `case_basis.alpha_from_boiling_points`, `case_basis.to_kpa_abs`); `DEFAULT_RULES` also names the DEFAULT constants each rule reads, and a test checks it against each function's code. These names may stand in the `rule` field of an answer sheet's DEFAULT row (`ANSWERS_FORMAT.md`).
- `case_basis` holds no species table: amendment 4, item 2's "one whole published table" does not exist in it. Molecular weights and boiling points come from a verified HYSYS read; a component without one takes the named stop of that item. If a table is wanted, it is a request to C-CB.
- No function of the file has been run on a value of any case, development or test; the tests use made-up numbers only.
- For `KNOWLEDGE_FLOW.md` (amendment 6, advising session, item 6): the five functions and their DEFAULTs are the table above.

## Review (step 2)

One review agent read the two files as committed at 2a09b9e, re-derived Fenske, B/D, the orientation of Kirkbride, the Underwood root and r_min (equal to the pinch formula for a binary at q = 1), the Trouton and vapour-pressure steps and the geometric mean (a second way at 10 atm, through the top and bottom temperatures), and the conversions, and recomputed every hand calculation of the tests: all right. It checked the cited pages of Perry's, Seider, Towler and Sinnott and Couper in the text; Turton's Table 11.13 is an image in the PDF, which this stream read. It read nothing of a test. Its findings and what was done:

1. A composition was divided by any sum (0.5 and 1.8 passed). Done: the sum may miss one only by the rounding of the fractions' own digits; beyond that `FractionError`. No tolerance chosen by hand, and no signature change (the agent proposed a keyword argument).
2. Rounding: the docstring said "halves up", but float noise decides exact ties, and the rounding up of a multiple that is a whole number in exact arithmetic. Done: the docstring states both effects; the tests stay off ties. The feed-stage convention now cites Towler and Sinnott's definition under Eq. (11.62), and notes that the book's Example 11.8 differs.
3. 101.325 kPa served as the gauge DEFAULT and as the pressure of a normal boiling point. Done: a separate `NORMAL_BOILING_PRESSURE_KPA` (kind unit, Perry's 8th ed., p. 2-471), and a test that checks `DEFAULT_RULES` against the DEFAULT names in each rule's code.
4. With more than two components, Kirkbride's B/D and the Underwood root count the keys only. Done: stated in the module docstring and above; no new argument (signatures fixed).
5. Edge cases raised an exception that was not a named error, or returned infinity: alpha one bit above 1 in `default_reflux`, overflow in `alpha_from_boiling_points`, infinite results of `to_kpa_abs` and `mass_to_molar_feed`, a NaN in Kirkbride. Done: Fenske and Kirkbride as sums of logarithms, the simplified Underwood form, finite checks, a test for each. The sweep of 1,000,000 calls found none left.
6. With the high clip, N/Nmin falls below 2 and the start reflux of 1.3 x Rmin is low for that column. Done: stated in the docstring and above; `n_min` and `n_stages` are in the result for the log.
7. Seider names 10 and 100 when it chooses R/Rmin, not as a range. Done: the `meaning` of both constants says the range is this file's choice.
8. Arguments without units (kelvin or bar passed unnoticed). Not taken: a keyword argument would change the signatures fixed at step 0; the units are written in the docstrings and above.
9. Missing tests (Fenske minimum just below and above 100, alpha just above 1, overflow, the composition limit; the hand calculations at 10 atm and 0.5 atm through the top and bottom temperatures). Done.
10. Small points. Done: the two unused book strings removed (the module docstring lists all five books); the Kirkbride wording. Not taken: a read-only mapping for `mole_fractions`, which would break `dataclasses.asdict` in a caller's log.

## HYSYS runs

None. This stream never starts HYSYS, opens no .hsc file and makes no model call.

## Decisions received

- 1 December 2026, about 23:35, on Haochen's word (relayed by the session that started this one): C-CB runs on machine A tonight, in the worktree folder the app made, and stops when the file and its tests are pushed and reviewed. Amendment 8, item 3, records it; the file is merged at merge 1. Amendment 8, item 4: if the account's weekly usage reaches about 80 %, B-S1 and C-CB pause first, at a step boundary.
- Amendment 1 (cost rules) and amendment 3 (a new case through the cost estimate and the launcher): received; nothing in them for this stream.
- Amendment 2: received. This stream has not read `FACTS.md`, in any version.
- Amendment 4, section "B-S2: the new file case_basis.py": this stream's task (moved here by amendment 6): the five functions, the rules for the file, the stand-in tests.
- Amendment 5: received (rules 15 to 20 of RULES.md, progress notes, requests through git, the six-line resume prompt).
- Amendment 6, list "C-CB", items 1 to 7: received. Rules 18 and 19 bind this stream.
- Amendment 7: received; its merge 1b for this file is replaced by amendment 8, item 3 (merge 1).
- Amendment 9 and RULES.md rule 17a (at 0a39ad4 of `sprint/dec7`; after a test's attempt 1 the owners of the code may read its run folder; a test may be re-labelled as a case study): received on 2 December at about 00:25; nothing in them for this stream now.

## What this stream read

- In full: `RULES.md`, `briefs/AMENDMENTS.md`, `ANSWERS_FORMAT.md`, `START_PROMPTS.md`, at 22ec6ac; at 0a39ad4, the new lines of `RULES.md` and `briefs/AMENDMENTS.md`. `PLAN.md`: the section "Three machines" (its parts "Role of each machine", "New and changed streams", "Development cases"). `FREEZE.md`: the Status, the table "Development cases" and the rules of the freeze only, at 22ec6ac; its lines added at 0a39ad4 were not read. `FACTS.md`: not read.
- A listing of the headings of `FREEZE.md` showed the heading lines of the test sections; one of them names the source of a test. Nothing under those headings was read, the source was not opened, and nothing of it is used.
- At the start of the session the desktop app placed the index of Claude's auto-memory for this repository in the session's context. No memory file was opened, and nothing of it is used.
- The books, read in place and never copied: the textbook PDF under `docs\optimization` of the main checkout (searched as text; its Table 11.13 is an image, read from the page images of that PDF, physical pages 386 to 388, which the handbook folder holds beside its copy of the book), and the four books of Perry, Seider, Towler and Sinnott, and Couper in the handbook folder that `setup/MACHINE_SETUP.md` names. The pages cited above are the pages read. Of the handbook folder, only its listing of folder names and the folders of these five books were opened.

## Requests to other streams

None. Read at steps 0, 1 and 2 (last on 2 December at about 00:25, at the branch heads of A-S1 c816e48, A-S2 1a8380c, A-S3 66fd67d, A-S3's hook 2627489, B-S1 017be24 and B-S2 efc52d1): no request addressed to C-CB. C-R has no branch yet.

## Resume prompt

```
You continue sprint work stream C-CB on machine A, in the working folder that progress/C-CB.md names.
Read docs/optimization/sprint/RULES.md, briefs/AMENDMENTS.md (amendments 4, 6 and 8, in the place of a brief) and progress/C-CB.md in full.
git fetch; stay on sprint/c-cb-case-basis in that folder (never switch to a branch that a worktree folder holds); git pull --ff-only.
Read the requests addressed to C-CB in the other branches' progress notes and in REHEARSALS.md.
Do the next step named in the progress note, editing only files your stream owns.
Commit and push after each step and update the progress note. HYSYS only under the light gate.
```
