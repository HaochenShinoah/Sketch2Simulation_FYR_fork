# R-S1 progress: the general steps (reaction step, recycle step)

## RESUME (a fresh session, under any account, starts here)

Kept current at every commit. State at the last update (2 December, about 05:00): **step 0 and preparation item 1 done; items 2 to 4 (reading only) in progress; waiting for the advising session's message with the brief `briefs/BRIEF_R-S1_steps.md` (expected on `origin/sprint/dec7` at about 07:00).**

1. Where: on machine A the working folder `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\r-s1-steps-90ab16` (a worktree folder the Claude app made; local branch `claude/r-s1-steps-90ab16`), pushed to the remote branch `sprint/r-s1-steps`. Push always with the explicit refspec `git push origin HEAD:sprint/r-s1-steps` (the local and remote names differ, so a bare `git push` is refused). On machine C (from about Wednesday 14:30) a fresh session works in the folder the advising session names; if it names none, `git fetch` then `git worktree add C:\work\wt_r-s1 -b sprint/r-s1-steps origin/sprint/r-s1-steps`, and work only there. Python: `C:\work\Sketch2Simulation_FYR_fork\.venv\Scripts\python.exe`, run from the working folder. First: `git fetch`; `git status` (clean); `git log -1` equal to `origin/sprint/r-s1-steps`; `git pull --ff-only` if behind.
2. Read, in this order: this block; "Next step"; "Decisions received" (newest first); "Requests to other streams"; the preparation sections below (the map of D1's typed steps, the proposed interface, the fork command). Then, at the head of `origin/sprint/dec7` (with `git show`): `docs/optimization/sprint/RULES.md` in full (it wins over everything; its section 3 has no exceptions), `briefs/BRIEF_R-S1_steps.md`, `briefs/AMENDMENTS.md` (every amendment that names R-S1, amendment 10 first), and the new plan's documents `STRUCTURE.md`, `PARTS.md`, `TIMELINE.md`.
3. Never read: `.env`; anything under `C:\work\test sets`; any folder `C:\work\S2S_handover_*`; the files of the shared notes folder of this group of sessions (the advising session's folders, rule 15); Claude's auto-memory for this repository; a file of `docs/optimization/sprint` at an older commit; of FREEZE.md anything but Status, "Development cases", "Search profile, order and commands" and the rules of the freeze; FACTS.md's section `simple_test_cases`.
4. Orders come from the advising session (the session that started this stream). Record each under "Decisions received" in your own words: no quotation of Haochen, no test value, no cs4 number (name a cs4 number by its file, line and constant instead).
5. No HYSYS, no live model call and no code under `sketch2sim` until the brief has arrived and says so; HYSYS only under the light gate (RULES.md section 5). Commit after every step (add files by path; never `git add -A`), push, update this block. Never merge, rebase, reset, stash or force-push.
6. Then do the first item of "Next step" whose condition holds.

## Working folder and branch

- Machine A, until about Wednesday 2 December 14:30. Working folder: `C:\work\Sketch2Simulation_FYR_fork\.claude\worktrees\r-s1-steps-90ab16`. Local branch `claude/r-s1-steps-90ab16`, cut at `0a39ad4` (the head of `origin/sprint/dec7` at 03:50 on 2 December); remote branch `sprint/r-s1-steps` (pushed with `git push -u origin HEAD:sprint/r-s1-steps`).
- Machine C, from about Wednesday 14:30: a fresh session continues from this note (see RESUME, item 1).
- Git-ignored folders (`runs\`, `logs\`) are named by their full path under `C:\work\Sketch2Simulation_FYR_fork`.
- Stream R-S1 is not yet in RULES.md section 4 (it is new with the plan of 2 December). Until the brief or an amendment gives its rows, R-S1 owns only this note and edits no other file.

## Done

| Step | What | Tests | Commit |
|---|---|---|---|
| 0 | Branch cut at `0a39ad4`; this note with the RESUME block. | none (no code) | `d2b6219` |
| P1 | Preparation item 1, reading only: D1, D0, the session, the registry; the record is the section "Preparation 1" below. | none (no code) | (this commit) |

## Next step

1. Preparation item 2: write the map of D1's typed steps (reaction set from the kinetics; attach to the plug-flow reactors; size the beds; activate the recycles) into this note. Commit, push.
2. Preparation item 3: propose the interface of the two general steps (reaction step, recycle step). Commit, push.
3. Preparation item 4: the exact command that starts the fork's pipeline on `images/cs4.png` (not run). Commit, push.
4. Then stop and wait for the advising session's message with the brief. Do not start HYSYS. Do not write code under `sketch2sim`.

## HYSYS runs

None.

## Decisions received

- 2 December, about 03:50 (the advising session's start message): R-S1 is a new build stream on machine A until about Wednesday 14:30, then a fresh session on machine C continues from this note. Its work: take the typed steps out of D1 (written only for cs4) and make them general steps with no case name: a reaction step and a recycle step. The plan of 2 December (approved by Haochen): one general chain from the drawing is the only structure presented; cs4 is its test bench; D1 is a bench and never on the path of a presented run. Until the brief arrives: step 0 and four preparation items, reading only (no HYSYS, no live model call, no code under `sketch2sim`). Push only to `sprint/r-s1-steps`.

## Requests to other streams

None.

## Questions for Haochen

None.

## Preparation 1: what was read (2 December, about 04:00 to 05:00; at commit `0a39ad4`)

Reading only: no HYSYS, no live model call, no code written. No test value was seen.

- D1: `sketch2sim/optim/specification.py` (the planner `plan_d1` 2529, the member table `MEMBERS` 553, the step classes 1711 to 1931, `_unit_writes` 2237, `_bed_plans` 2879, `_blocks` 2969, `hysys_law` 1071, `reactor_check` 3340, the named defaults 194 to 454); `specification_exec.py` (the steps of `_Run` 533 to 1163, `wait_quiescent` 1166, `build_reaction_set` 1195, `_after_end` 1344, `_first_release_law` 1485, `run_d1` 2163, `_finish` 2452, `_read_oracle` 2601, the run-6 conditioning 1953 to 2161); `spec_manifest.py` (`Bed` 619, `Reactor` 641, `Recycle` 836, `ReactionSet` 930, `closure_order` 1783, `BED_SPEC_KEYS` 295, `ORACLE_RECORD_PATH` 349); `reactor.py` (the law, the bed, `solve_bed` 793, the sizing functions 899 to 1125, `close_recycle` 1136); `register.py` (classes, triggers, `kinetics_entry_id` 138).
- D0: `completion.py` (the closed list of substitutions 1500: a conversion reactor becomes one PFR, 1450, or two beds with a cold-shot mixer, 1372); `completion_exec.py` (`change_basis` 1171, `build_structure` 1414: the beds and the recycles D0 builds); `completion_run.py` (`run_d0`'s steps, `check_arguments` 537).
- `sketch2sim/optim/hysys/session.py`: `open` 594, `hold` 614, `release` 620, `save_as` 637, `deadline` 651, `restart` 711.
- `docs/optimization/sprint/FACTS.md` at `0a39ad4`, its sections `capex_and_objectives`, `base_case_for_tests`, `four_agents`, `native_search` (not `simple_test_cases`). **It holds no call list for reaction sets, kinetic reactors and recycles.** What it says on them: line 74 (the verified writes of streams, heaters, coolers, pumps, compressors, vessels, tees and columns only), line 75 (`RecycleConvergence` 0 to 3 is a usable signal), line 94 (a recycle's closure order and tear estimates have no rule yet; with one recycle, close it last from its open-loop estimate). The verified calls are in the registry `sketch2sim/optim/hysys/hysys_com_facts.json` (678 entries: 449 verified, 107 negative, 122 type library only) and in D1's member table `specification.MEMBERS` (178 rows, each naming its registry entry). If the advising session meant another list, it names the file and R-S1 reads it.
- For item 3's alignment (reading only): probe 16's trial sizing in `tools/hysys_probes/hysys_cs4_srk_beds_oracle.py` (frozen; `length_at` 3586, `tune_bed` 3619, `tune_both` 3713, `bracket_for` 3793, `close_recycles` 3815, `part6` 3867); `docs/optimization/sprint/ANSWERS_FORMAT.md` (it has no block for kinetics); `design_basis.py` (`Kinetics` 425, `Reaction` 492); B-S1's writer at `origin/sprint/b-s1-spec-loop` (`spec_loop/writer.py`: `write_held`, `Proposal`).

What the registry says about the calls the two general steps need (ids as the registry writes them):

- Reaction set and kinetic reaction: `reaction_package_manager.ReactionSets.Add.call`, `Reactions.Add.call` (type strings that work: `kineticrxn`, `conversionrxn`, `simpleraterxn`, `equilibriumrxn`; `kinetic`, `Kinetic`, `Conversion` raise E_FAIL: `.call.2` negative), `kinetic_reaction.Reactants.Add.call`, the puts and gets of `ReactantStoichCoefValue`, `ComponentForwardOrderValue`, `ComponentReverseOrderValue`, `Basis` (2 partial pressure, 3 concentration; 3 is the default), `BasisUnits`, `RateUnits`, the six Arrhenius members, `ReactionPhase`, `reaction_set.ActiveReactions.Add.call`, `reaction_set.AssociateFluidPackage.call`, `basis_manager.StartBasisChange.call` and `EndBasisChange.call`: all verified, as one sequence, but only on cs4's cases (probes P10, P11, P14, P16; D1's runs R3, R4, R6). P10: with only A, E and A' = 0 written the plug-flow reactor did not solve; it solved once beta' and E' were written too, so the reverse terms are always written.
- Plug-flow reactor: `pfr.ReactionSet.put` verified on new beds (`.put.3`, P16) and on D0's beds under the hold through the `ReactionSets.Add` handle (`.put.4`, R4); negative on a reactor whose set had been removed and re-created under the same name (`.put.2`, P18/P19): a general step uses a new set name and the `Add` handle. `pfr.TubeLengthValue.put` under the hold verified: V = pi/4 D^2 L N reads back exactly after the release and is monotone in L; a length of 0 or below is accepted silently and leaves the product unknown (`.put.3` negative). `pfr.NumberOfTubes.get` reads 1 by default (no put was ever executed). `pfr.NumberOfSegments.put` verified only with the solver running (P13); under the hold untested. `pfr.TubeDiameterValue.put`, `pfr.PressureDropValue.put` verified.
- Recycle: `recycle.IsIgnored.put` True and False verified (True: the estimate acts as a fixed feed, `RecycleConvergence` reads 2; False closes the loop at the next release); `recycle.RecycleConvergence.get` 0 Unconverged, 1 Converged, 2 Ignored, 3 MaxIterations; `MaximumIterationsValue.put` and the six sensitivity puts under the hold verified; `IterationNumberValue.get` verified.

## Resume prompt

```
You continue sprint work stream R-S1 on machine <A|C>, in the working folder that progress/R-S1.md names.
Read docs/optimization/sprint/RULES.md, briefs/BRIEF_R-S1_steps.md, briefs/AMENDMENTS.md and progress/R-S1.md in full.
git fetch; stay on sprint/r-s1-steps in that folder (never switch to a branch that a worktree folder holds); git pull --ff-only.
Read the requests addressed to R-S1 in the other branches' progress notes and in REHEARSALS.md.
Do the next step named in the progress note, editing only files your stream owns.
Commit and push (git push origin HEAD:sprint/r-s1-steps) after each step and update the progress note. HYSYS only under the light gate.
```
