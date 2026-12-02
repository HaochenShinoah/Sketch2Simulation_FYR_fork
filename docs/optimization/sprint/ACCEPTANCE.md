# ACCEPTANCE: when a built case may go to the search

Repository path: docs/optimization/sprint/ACCEPTANCE.md
Owner: the advising session (the two lists and every pass rule). Stream A-S1 owns the checker's code. A change needs Haochen's word. Section 8 holds the amendment of 2 December, which he confirmed.
Written 2 December 2026, about 05:00, after Haochen approved the general-structure plan (briefs/AMENDMENTS.md, amendment 10).

Stage `accept` of the chain (`STRUCTURE.md`, section 2) judges the case that the build stage saved. It uses two lists. The blocking list decides. The benchmark list is printed and counted, and never decides. This follows Haochen's words: "use whether a case converge as the only judgement ... make these problems ... as benchmark". `RULES.md` wins over this page. This page was revised at about 06:15, after two challengers read it and their findings were checked against the code.

## 1 The blocking list (code decides; a case that fails one line does not go to the search)

The checker opens a copy of `loop/<run_id>/built.hsc` in a HYSYS session of its own, under the light gate. It reads B1, B2 and the flow of B4 through stage 1 of the gate that exists (`gate.run_gate`), run with no pin and no constraints. Every member named in this table is verified in the registry `hysys/hysys_com_facts.json`.

| Id | The line | What is read from HYSYS | Pass rule |
|---|---|---|---|
| B1 | Solver idle; every column converged, with its products known | `Solver.IsSolving`; per column `CfsConverged` and `DegreesOfFreedom`; `IsKnown` of the temperature, pressure and molar flow of each column product | The solver is idle. Every column reads converged. Every product value is known. The degrees of freedom are recorded. |
| B2 | Every recycle converged; none ignored or at its limit | per Recycle operation: `RecycleConvergence`, `IsIgnored`, `IterationNumberValue`, `MaximumIterationsValue` | Every Recycle reads Converged. None reads Ignored or MaxIterations. `IsIgnored` is false. The Recycles of the case are those of the D0 record. A case with no Recycle passes. |
| B3 | Every drawn unit still present, apart from logged D0 changes | the operations of the case with their type names, read with D0's own reader `completion_exec.read_case` | Every unit of the fork record is present under the name and the type that the D0 record's handle table gives. A unit that D0 replaced is present as the objects that the handle table lists for it. |
| B4 | The product stream has flow, and its purity specification is active | the product stream's `MolarFlow` (`IsKnown` and the value); on the column, the list `ActiveSpecifications.Names` | The flow is known and above zero. The list holds the name of the component-fraction specification on the product component, as the D0 record's `columns` names it. `IsActive` is not read: the registry holds its read from the type library only, not verified. |
| B5 | Save, reopen, re-read works | after `SaveAs` to `accepted.hsc`, `Close` and `Open`: the reads of B1 to B4 again; the temperature, pressure and molar flow of every stream that enters or leaves the flowsheet | The reopened case passes B1 to B4. Each value read again equals the value before the save within 1e-6 relative (the tolerance of B-S1's existing save-and-reopen rule). |

The product stream and the product component come from the user sheet (`answers.json`, `product`). The D0 record's handle table gives their HYSYS names. Stage `basis` makes a named stop (`questions.json`, reason `column_count`) when the fork record has no column or more than one; the build stage never receives such a case. So B4 always has one column to read.

## 2 The benchmark list (printed on every run; counted in the paper; never blocking: but see section 3, point 4)

Each line M1 to M6 prints `pass`, `fail` or `not measured`, with its number. M7 prints `info`.

| Id | What is read | What is printed, and when it reads `pass` |
|---|---|---|
| M1 | the mass balance of the gate's stage 1: the component molar flows of every feed and product stream times the molecular weights, less each Recycle's own mismatch | The relative error overall, with the gate's status and label: `pass` when the error is at most `gate.BALANCE_REL_TOL`. Per component, the flow in less the flow out: `pass` or `fail` only for a case with no reaction; else the numbers alone. |
| M2 | every value that HYSYS marks as set by the user, compared with the write log and the D0 record | `pass` when each such value has a line with an origin. Today `not measured`: the registry holds `real_variable.CanModify` from the type library only, not verified. |
| M3 | the component names and the package name of the case (`fluid_package.Components.Names`, `PropertyPackageName`) | `pass` when they equal `required` and `package` of the basis block |
| M4 | every heater and cooler: the inlet and outlet temperature and the duty | `pass` when each heater's outlet is hotter than its inlet and each cooler's outlet is colder. The duties are printed with their signs. A-S1 fixes the expected sign per unit type from a verified read, with its source; until then the sign part reads `not measured`. |
| M5 | every pump and compressor: the inlet and outlet pressure | `pass` when each outlet pressure is above its inlet pressure |
| M6 | the product stream's mole fraction of the product component | The number, beside the sheet's purity: `pass` when it is at least the purity less `gate.PURITY_PIN_TOL`. |
| M7 | the reviewer agent's remarks (`review.json`) | The number of notes and of concerns, with the status `info`. It is not a line of `acceptance.json`: the report and `record_check` print it from `review.json`. |

## 3 The printed result; "converged only" is its own line

The checker prints these four lines at its end and writes the same into `acceptance.json`:

```
ACCEPTED: yes | no               B1 <pass|fail> B2 <..> B3 <..> B4 <..> B5 <..>
CONVERGED ONLY: yes | no | -
BENCHMARK: <p> pass, <f> fail, <n> not measured (of 6)
SEARCHABLE: yes | no             gate with the pin: <status> <label>
```

1. ACCEPTED reads yes only when B1 to B5 all pass and the claim `export/gate_inputs.json` matches the checked inputs (section 4, point 3; section 8). Nothing else changes it.
2. CONVERGED ONLY reads yes when the case is accepted and one of M1, M3, M5 and M6 reads `fail` or `not measured`, or the temperature part of M4 reads `fail`. It reads no when the case is accepted and none of these does. It reads "-" when the case is not accepted. M2 and the sign part of M4 stay outside this rule until a probe verifies their reads: today they read `not measured` on every case, and with them the line would read yes on every case. The BENCHMARK line counts them. A case with "yes" is counted as converged, not as checked.
3. SEARCHABLE reads yes when the gate's stage 1, run a second time with the pin of the checked `gate_inputs.json`, reads `ok`, or when its only failure label is `balance` (point 4). The search's base row goes through the same gate with the same pin. The checker writes both records: `gate_record.json` (with the pin; it goes into the base folder) and `gate_record_nopin.json`. ACCEPTED never depends on the pin.
4. Decided by Haochen on 2 December 2026, about 16:50: option (a) (section 8, entry 5; `briefs/AMENDMENTS.md`, amendment 18, K7; `STRUCTURE.md`, section 12, point 1). The search takes only a searchable base. The gate with the pin fails on the labels `balance` (which is M1), `spec_not_met` (which is M6), `sentinel` and `over_specified`. A base whose only gate label is `balance` is taken by the folder check (`plain_base.check_folder`) and by the search. For such a base the line SEARCHABLE reads yes and prints the label `balance` beside the gate's status, and the checker's exit code is 0. The label stays in `acceptance.json` (field `gate`, `with_pin`, `failure_label`; section 5), so that it can be counted. Who prints the count in the search's report and in the paper is not decided here. The advising session names the owner in its next amendment. A case that is accepted and whose gate with the pin reads any other label is not searchable: it is counted as accepted, and the chain stops before `export`. Until A-S1's code for this rule is on `sprint/int-gen-1`, `plain_base.check_folder` refuses a base with the label `balance` too.
5. Level L2 of `RULES.md`, section 2.1, means: ACCEPTED yes, SEARCHABLE yes, and `plain_base.check_folder` accepts `base/`. The purity of L2 is the pin. The allowed source of every written value is checked at the door (`STRUCTURE.md`, section 7). Amendment 10 writes these words into `RULES.md`.
6. Exit codes of the checker: 0 accepted and searchable; 13 not accepted; 14 accepted, not searchable. Any other end gives no verdict (`STRUCTURE.md`, 3.1, point 8).

## 4 Who writes what

1. A-S1 writes the checker: `sketch2sim/optim/acceptance.py` (new file) and its tests. The command (new): `python -m sketch2sim.optim.acceptance --run-folder DIR --answers JSON --marker MD --deadline-min N [--bench]`.
2. The builder's session (B-S1) writes no line of the checker, of its tests or of this page. The same holds for R-S1, which writes steps that the builder calls. Neither edits the checker to make a case pass. A request goes into the stream's progress note, addressed to A-S1.
3. The checker trusts no file that the builder wrote. It takes its places from the D0 record, the fork record and the user sheet. `loop/<run_id>/export/gate_inputs.json` is a claim: before use the checker compares its columns, Recycles, feed and product streams and component order with the D0 record, and its product and pin with the user sheet. A mismatch is "not accepted", with the reason `gate_inputs_mismatch`. The checker reads each molecular weight itself, from HYSYS, through a member that probe 20 verifies, and records its source. It compares the claim's weights with them, and it uses its own reads in both gates and in the checked `gate_inputs.json` (section 8, entry 3). There is no table fallback: `case_basis.py` holds no species list, and the checker never uses the formula table of `specification.py` (bench) or a list of the case's own species (`STRUCTURE.md`, section 12, point 11). Until probe 20 has run and B-S1 has written the verified members in its note, the checker refuses with exit 2 and the reason "molecular weights not verified". So probe 20 is a condition of the HYSYS half of P10 (section 6) and of gate NG3. The checker writes `gate_inputs.json` (as checked) and the two gate records; the stage `export` puts the checked file and `gate_record.json`, not the builder's files, into the base folder.
4. B-S2 writes the reviewer agent: `sketch2sim/optim/agents/reviewer.py` (new file), with a command of its own: `python -m sketch2sim.optim.agents.reviewer --run-folder DIR [--live-llm]`. Stage `accept` starts it after the checker, whenever `acceptance.json` exists. It reads `acceptance.json`, the counts by origin, the basis block's choices and the last status report. It writes only `review.json`; nobody rewrites `acceptance.json` after the checker. It comments and never decides: no code reads `review.json` to decide anything. A failed reviewer call (its labelled fallback: no remarks) changes neither `accepted` nor the stage's exit code.

## 5 The fields of `acceptance.json`

File: `<run folder>/accept/<run_id>/acceptance.json`. The stage `export` puts a byte copy into the base folder.

| Field | Type | Meaning |
|---|---|---|
| `format` | text | `"s2s-acceptance-1"` |
| `run_id`, `time_utc`, `code_commit`, `checker_version` | text | of this check |
| `case` | object | `built_sha256` (of `built.hsc` as read); `path` and `sha256` of `accepted.hsc` after the save |
| `inputs` | object | the run id of the build stage's result; the SHA-256 of `d0_record.json`, `answers.json`, step 7, step 9, `write_log.jsonl`, `basis_block.json` and the claim `export/gate_inputs.json`; `inputs_check` (`"ok"`, the mismatches, or `"bench"`); `molecular_weights_source` (the registry id of the member through which the checker read the weights; named in section 8); `molecular_weights` (each component's weight as read, or null when not read) and `molecular_weights_claim` (each component's claimed weight and its relative difference from the read) |
| `blocking` | list of 5 | each: `id`, `passed`, `read` (the values read), `detail` |
| `accepted` | true or false | all five passed, and the claim matched the checked inputs (section 8) |
| `converged_only` | true, false or null | section 3, point 2 |
| `benchmark` | list of 6 | M1 to M6, each: `id`, `status` (`"pass"`, `"fail"` or `"not measured"`), `value`, `detail` |
| `gate` | object | `with_pin` (`status`, `failure_label`) and `no_pin` (`status`, `failure_label`, `balance_rel_error`) |
| `searchable` | true or false | true when the status of the gate with the pin is `ok`, or when its only failure label is `balance` (section 3, point 4) |

## 6 The bench test of the checker (part P10)

Before the checker judges any case of the builder, A-S1 runs it on bench inputs, on machine A, under the light gate:

1. A copy of `base.hsc` of the bench base folder `runs/cs4_base_run6/` (git-ignored; made from run 6 by `export_from_d1`). It must print ACCEPTED: yes. The bench inputs, exactly: the claim is that folder's `gate_inputs.json`; the D0 record is that folder's `d0_record.json`; the fork record is the stored fork files in `tests/optim/fixtures/cs4/`; the answers file is `docs/optimization/sprint/dev_cases/cs4/answers.json` (new; the custodian) at its recorded hash. The HYSYS part of P10 waits for this file and for probe 20 (section 4, point 3). A bench run has no write log and no basis block: the flag `--bench` allows null for these two hashes and writes `inputs_check: "bench"`. A file with `"bench"` never passes `record_check`. With `--bench`, a claimed weight that differs from the read is recorded and is not a mismatch (section 8, entry 3). With `--bench`, a pin purity of the claim that differs from the sheet's purity is recorded and is not a mismatch (section 8, entry 4).
2. Three broken copies of it. Each must print ACCEPTED: no, and fail on the intended line: (a) one Recycle set to ignored: B2; (b) the purity specification switched off, with another specification switched on in its place: B4; (c) one unit operation deleted: B3.
3. A-S1 makes the copies with a bench script (new file, A-S1), on copies only. It records each edit and each SHA-256 in its progress note. The protected oracle files are never opened.
4. The benchmark list is printed for all four cases. Each line B1 to B5 also has one passing and one failing stand-in test.
5. These are bench inputs. After this test the status of part P10 is "passed alone on cs4 (bench input)". The checker's own code and the bench flag hold no cs4 name; the bench script is a bench file.

## 7 When this page is fixed

1. This page is committed on `sprint/dec7` before the builder's first HYSYS run. A builder run is a run of stage `loop` on HYSYS, on any case. A probe is not a builder run.
2. Until the checker is on `sprint/int-gen-1` and has passed the bench test, a result of the build stage is reported as "solved, not judged".
3. After the builder's first HYSYS run, a pass rule changes only by a dated amendment at the end of this page, with the reason and the list of the runs judged before it. A blocking line changes only on Haochen's word. No change is made to let one failed case pass.

## 8 Points recorded after the builder's first HYSYS run

The builder's first HYSYS run was on Wed 2 Dec at 08:33 (part P4). Section 7, point 3, holds from that run on. The checker had judged no case on HYSYS when entries 1 and 2 were written.

1. 2 December 2026. Three points of the checker as A-S1 built it. Each reads or changes a pass rule. Haochen confirmed all three on 2 December, at about 14:25 (his words: "Confirm all"; `briefs/AMENDMENTS.md`, amendment 12, 12.5, item 3, and amendment 13). This entry is the dated amendment that section 7, point 3, asks for. Runs judged by the checker before it: none.
   1. Line B4, the draw. B4's text names no draw. A-S1's checker takes "the component-fraction specification on the product component" as the column's one specification of that type on the product component, at any draw. Reason: on a flowsheet with a unit between the column and the sheet's product stream (a product cooler, for example), the specification sits at the column's draw, not at the product stream.
   2. Section 4, point 3, the pin. A-S1's checker accepts the claim's pin when its component and its purity are the sheet's, and its stream is the sheet's product stream or the draw of the specification of entry 1. Any other stream is a mismatch. Reason: the same as for entry 1. Benchmark line M6 always reads the sheet's product stream.
   3. A claim that differs from the checked inputs. Section 3, point 1, says that only B1 to B5 decide ACCEPTED. Section 4, point 3, says that a mismatch is "not accepted", with the reason `gate_inputs_mismatch`. The two sentences differ. A-S1's checker follows section 4, point 3. Decided: section 4, point 3, holds. Section 3, point 1, and section 5 now say the same. A mismatch ends with the exit code of "not accepted", 13.
2. 2 December 2026, about 14:00, by the advising session (`briefs/AMENDMENTS.md`, amendment 12; confirmed by Haochen with that amendment). A name, not a pass rule: the field `inputs.molecular_weights_source` of section 5.
3. 2 December 2026, by the advising session; confirmed by Haochen on 2 December 2026, about 15:53 (`briefs/AMENDMENTS.md`, amendments 16A and 16B). The claim's molecular weights (section 4, point 3). Reason: the bench claim takes its weights from the bench formula table, the chain's builder reads them from the case, and the two must not be judged on different weights. The checker runs both gates with the weights it reads itself, never with the claim's, and writes these weights into the checked `gate_inputs.json`. A claimed weight that differs from the read by more than 1e-6 relative (`acceptance.WEIGHT_REL_TOL`) is a mismatch (`gate_inputs_mismatch`). The builder reads the same verified member on the same case, so such a difference means that the weight was not read from the case (`STRUCTURE.md`, section 12, point 11). With `--bench`, such a difference is recorded and is not a mismatch. A component whose weight HYSYS does not give is a mismatch in every run, with or without `--bench`. For that component alone, the gates use the claim's weight, and the record says so. Runs judged by the checker before Haochen's word of about 15:53: none. The first run under this entry is the bench test P10-1 of section 6 (2 December, 16:05 to 16:09:29, at 0172814; A-S1's progress note).
4. 2 December 2026, by the advising session; confirmed by Haochen on 2 December 2026, about 16:16. The pin purity of a bench claim (section 6). Reason: the bench base of run 6 was built for another purity than the cs4 sheet asks, and the bench test must still show that the unbroken copy is accepted and that each broken copy fails on its own line. With `--bench`, a pin purity of the claim that differs from the sheet's purity is recorded in `acceptance.json`, with both values and the difference, and it is not a mismatch; the gate with the pin then runs with the claim's pin. Without `--bench` such a difference is a mismatch, and the gate with the pin takes the sheet's purity. `--bench` records exactly two differences without counting them: the molecular weights (entry 3) and the pin purity (this entry). Any further difference between a bench claim and the sheet is a mismatch. Runs judged by the checker before this entry: the bench test of 2 December, 16:05 to 16:09 (A-S1's note, P10-1), whose unbroken copy read ACCEPTED no; it is kept as a record, and the test is run again.
5. 2 December 2026, by the advising session; decided by Haochen on 2 December 2026, about 16:50 (`briefs/AMENDMENTS.md`, amendment 16A, 16A.9, item 13, and amendment 18, K7). A base whose only gate label is `balance` (section 3, point 4). Reason: the label `balance` is benchmark line M1, and the benchmark list never blocks; without this entry the gate with the pin would block the search on M1. The rule: a base whose gate with the pin reads only the label `balance` is taken by `plain_base.check_folder`, by `export` and by the search. SEARCHABLE reads yes and prints the label beside the gate's status. The checker's exit code is 0. The label is printed and counted. A base with any other label stays not searchable (exit 14). Runs judged by the checker before this entry: the bench tests P10-1 (2 December, 16:05 to 16:09) and P10-2 (16:45:21 to 16:47:57) of section 6 (A-S1's note). For P10-2, A-S1's note gives the gate labels `ok`, `recycle_unconverged`, `column_unconverged` and `sentinel`; none reads `balance`. The labels of P10-1 were not checked when this entry was written.
