# s2s_optimization

Planning and probing workspace for the simulator-in-the-loop optimization layer on top of
`C:\work\Sketch2Simulation_FYR_fork`. Decision of 2026-11-08: the layer is built **directly inside the fork as one
tree** (`sketch2sim/optim/`, new agents in `sketch2sim/agents/`). At the start of milestone M1 the documents below
move to the fork's `docs/optimization/` and the probes to `tools/hysys_probes/`, and this folder is retired.

| path | what it is |
|---|---|
| `docs/AGENT_STRUCTURE_PLAN.md` | **the plan file** (v0.5, 2026-11-09): scope, the gap, position of the new layer, block diagram (Mermaid), agent table, inputs/outputs, the hard parts (optimization loop, Pareto frontier, metrics, variables, self-correction), build order, the ten decisions of 2026-11-08 (section 9.1), decision 11 on tree search (9.2) and decisions 12–13 on the capital metric and the settings workbook (9.3), evidence |
| `docs/agent_structure.svg` | the block diagram as a figure (same ids as the plan; v0.5) |
| `docs/HYSYS_COM_OPTIMIZATION_FACTS.md` | what was verified live on HYSYS V11 on 2026-10-29 for specifying, solving, reading, failing and resetting a case through COM; the companion of the fork's `docs/HYSYS_COM_FACTS.md` |
| `docs/MANIFEST_SCHEMAS.md` | the data contracts between the new agents (design basis, specification manifest, variables, spec edits, optimizer configuration, gate record, ledger row, Pareto point, knowledge-base rows, settings workbook) with an illustrative HDA example; v0.4 follows the decisions (purity pinned, CO2e per tonne, financial parameters as set values with no financial objective, no review stages, one settings workbook) |
| `probe/hysys_loop_probe.py` | probe 1: stream/unit specification, solve timing, failure signals, reopen |
| `probe/hysys_column_rxn_probe.py` | probe 2: converging column, specs, infeasible spec, Reset, stage count, reaction sets, reactor, Adjust, utility tags, snapshot |
| `probe/hysys_hda_loop_probe.py` | probe 3: HDA-like recycle flowsheet as a black box (timing, no-purge failure, conversion change, Adjust) |
| `probe/hysys_metric_reads_probe.py` | probe 4: the read paths the metrics engine needs (compressor and pump power, exchanger UA / duty / LMTD, air cooler, fired heater without an energy stream, stream enthalpy flow, column internals object), Recycle sensitivity defaults, Adjust re-solve behaviour |
| `probe/hysys_metric_reads_probe2.py` | probe 5: clean follow-up of probe 4 (one small flowsheet per unit): heater duty spec, Adjust re-solve behaviour, exchanger specs and UA / duty / LMTD / area, air-cooler duty by enthalpy difference, dynamic fired heater vs heater with fuel accounting, compressor efficiency and head, Recycle sensitivity defaults, column-internals reads on a converged column |
| `probe/hysys_firedheater_effect_probe.py` | probe 6: does an unsolved dynamic fired heater stop the rest of a case from solving; the heater replacement; compressor efficiency re-solve; column-internals reads on a converged column |
| `probe/hysys_spec_add_probe.py`, `probe/hysys_spec_bind_probe.py`, `probe/hysys_spec_draw_probe.py` | probes 7–9: creating and binding recovery / purity column specs (`clmcomprecoveryspec`, `clmcompfracspec`, `IncludedComponents`, `SpecifiedDraw` through the column-internal stream), moving a feed stage (delete + re-add), inserting a Recycle into a wired loop (`Feeds.Remove`), adding a component to a live package |
| `probe/results/` | one JSONL per probe run (every step with timings and raw COM results), the saved `.hsc` cases, stdout logs |

Still to probe (M1, probe 10): a kinetic reactor (PFR) solved through COM with a kinetic reaction set; the probes built kinetic reactions but solved only a conversion reactor.

Decisions 12 and 13 (2026-11-09): the optimizer keeps the total module cost as its CapEx objective; the grass-roots cost, annualized CapEx, the straight-line charge, TAC, cost per tonne and the implied carbon price are derived reporting columns, with the interest rate, plant life, depreciation period, salvage and payback, like every other number a user may set (run inputs, cost basis, utilities, prices, emission factors, reference carbon prices, sizing constants, correlation coefficients, optimizer budget), as set values in one settings workbook (`optim_settings.xlsx`, read by the deterministic loader C0; the command line takes the image and the workbook path; no GUI). The ε-constraint backbone gains augmented anchors and a CapEx-plus-CO2e cap pair.

Running a probe (HYSYS must be closed; uses the fork's virtual environment for `pywin32`):

```bash
C:/work/Sketch2Simulation_FYR_fork/.venv/Scripts/python.exe -X utf8 probe/hysys_hda_loop_probe.py
```

Set `PROBE_VISIBLE=1` to watch the HYSYS window; `PROBE_WATCHDOG=<seconds>` bounds the run.
