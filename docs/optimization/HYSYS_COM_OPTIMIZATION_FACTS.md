# HYSYS COM facts for the optimization layer

Companion to the fork's `docs/HYSYS_COM_FACTS.md` (which covers *building* a case: creation, attachment, column templates, save/open, PFD). This file covers what an **optimizer in the loop** needs: specifying streams and units, solving, detecting convergence and failure, reading results, reaction sets, columns as decision objects, the Adjust block, utilities/carbon tags, reset and checkpoint cost.

Verified live on **Aspen HYSYS V11** (`ProgramBuild` 110395, Windows 11, pywin32 late-bound `DispatchEx("HYSYS.Application")`, Python 3.13) on **2026-10-29** by nine probe scripts, now in `tools/hysys_probes/` (one JSONL log per run in `tools/hysys_probes/results/`; the logs record the paths under `C:\work\s2s_optimization\probe\`, where the probes ran):

- **P1** = `hysys_loop_probe.py` (feed → heater → cooler → flash; evaluation loop timing; failure signals; first column attempt; reset by reopen)
- **P2** = `hysys_column_rxn_probe.py` (converging column, specs, infeasible spec, Reset, stage count; reaction set; reactor; Adjust; utility tags; snapshot; reopen-and-solve)
- **P3** = `hysys_hda_loop_probe.py` (HDA-like recycle flowsheet as a black box; section 9)
- **P4** / **P5** = `hysys_metric_reads_probe.py` / `hysys_metric_reads_probe2.py` (metric read paths: compressor, pump, exchanger, air cooler, fired heater, stream enthalpy, column internals, Recycle defaults, Adjust behaviour; section 10)
- **P6** = `hysys_firedheater_effect_probe.py` (does an unsolved dynamic fired heater block the case; the heater replacement; compressor efficiency re-solve; section 10)
- **P7** / **P8** / **P9** = `hysys_spec_add_probe.py` / `hysys_spec_bind_probe.py` / `hysys_spec_draw_probe.py` (creating and binding recovery / purity column specs, moving a feed stage, inserting a Recycle into a wired loop, adding a component to a live package; section 10)
- **TLB** = `hysys.tlb` of the V11 install run through `win32com.client.makepy` (731 classes; member tables extracted to `members.json` in the session scratchpad). A member listed from TLB exists in the type library; only "verified" rows were executed.

Legend: **verified** = executed live with the stated result; **negative** = executed and failed, or accepted with no effect; **TLB** = present in the type library, not executed; numbers are wall-clock seconds on this laptop with HYSYS invisible.

---

## 1. Lifecycle and timing

| item | result | source |
|---|---|---|
| `DispatchEx("HYSYS.Application")` | new `AspenHysys.exe`; **77 s** (P1, first start of the day) and **19.7 s** (P2) until the object returns; `hysys.Visible = False` accepted; `SimulationCases.Add` works at once; `hysys.ProgramBuild` = "110395" | P1, P2 |
| `case.SaveAs(path)` | 0.2 s for a 320 KB case; `case.SaveCopyAs(path, True)` 0.1 s; `case.SaveSnapshotFile(path)` 0.08 s (writes a 321 KB file) | P2 |
| `case.Close(False)` then `hysys.SimulationCases.Open(path)` | close 0.03–0.06 s, **open 4.1–4.5 s**; the handle returned by `Open` works after `Activate()`: a value set on it re-solves in 0.017 s and the column reads `CfsConverged` True straight after opening (the solution is stored in the `.hsc`) | P1, P2 |
| `hysys.SimulationCases.Item(0)` after reopening | **negative**: a `SetValue` through that handle raised E_FAIL (P1); use the handle `Open` returns | P1 |
| `hysys.Quit()` | returns at once; process gone after ~5 s | P1, P2 |
| built-in Optimizer | `case.IsOptimizerRunning()` and `case.GetCaseOptimizerStatus()` exist, but **no Optimizer object is exposed** in the type library (no class name contains "Optim"): the HYSYS optimizer cannot be configured through COM; the search must live in Python | TLB, P1 |

**Consequence:** keep one HYSYS process and one open case for a whole optimization run (start-up costs 20–80 s, reopen 4 s, an evaluation tens of milliseconds); checkpoint with `SaveAs`/`SaveSnapshotFile`; reset by reopening the base case only when a solve leaves the case in a bad state.

## 2. Solver control

| item | result | source |
|---|---|---|
| `case.Solver.CanSolve = False / True` | holds / releases; many values can be written while held, one solve on release | P1, P2 |
| `case.Solver.IsSolving` | readable; for the probe flowsheets the solve had finished by the time the `SetValue` call returned (waited ≤ 0.01 s), i.e. the calls were effectively synchronous | P1, P2 |
| timing, flash flowsheet (feed → heater → cooler → separator) | **0.023–0.043 s per evaluation** (set two temperatures, solve, read duty and flows), solver active or hold-and-release; one outlier of 7.4 s in 16 evaluations | P1 |
| timing, 10-stage benzene/toluene column | `cf.Run()` 0.03 s cold (3 iterations); **0.044–0.068 s per reflux-ratio change** including read-back (2 iterations warm) | P2 |
| timing, conversion reactor | solve < 0.1 s | P2 |
| `Solver` members | `CanSolve`, `IsSolving`, `IsForgetting`, `Mode` (0 steady state, 1 dynamic) | TLB |

## 3. Variables (`RealVariable`) and streams

| item | result | source |
|---|---|---|
| set | `var.SetValue(value, "C" / "kPa" / "kgmole/h" / "kW")`; composition `stream.ComponentMolarFraction.SetValues([...], "")` in **fluid-package component order** | P1, P2 |
| read | `var.GetValue(unit)`; `var.Value` (internal units: C, kPa, kgmole/s, kJ/h for HeatFlow); vectors `stream.ComponentMolarFractionValue`, `stream.ComponentMolarFlowValue` (kgmole/s) | P1, P2 |
| unknown sentinel | an unsolved or unspecified value reads **-32767** and `var.IsKnown` is False (e.g. `VapourFraction.Value` while the solver is held; column products after an infeasible spec) | P1, P2 |
| free a spec | `var.Erase()` (dependent values turn -32767; the column's `DegreesOfFreedom` rises to 1) | P1, P2 |
| other members | `CanModify`, `State`, `CalcBy`, `IsInconsistent`, `Calculate(val, unit)`, `Description` | TLB |
| input validation | `Temperature.SetValue(-300, "C")` → COM error E_INVALIDARG (-2147024809) immediately | P1 |
| writing a calculated value | `Hot.MolarFlow.SetValue(...)` on a heater product → E_ACCESSDENIED (-2147024891) immediately, nothing changes | P1 |
| silent physical nonsense | heater outlet set colder than its inlet solves with a **negative duty** and no warning (-36 kW) | P1 |

**Consequence:** COM raises synchronously for out-of-range and over-specified writes (cheap to catch), but physical sanity (duty signs, approach temperatures, purity bounds) is the evaluator's job; every read must treat -32767 / `IsKnown` False as "not solved".

## 4. Heater / cooler and energy streams

| item | result | source |
|---|---|---|
| pressure drop | `op.PressureDrop.SetValue(0, "kPa")` (also `PressureDropValue` put) | P1 |
| outlet specification | set the product stream temperature; alternatives from TLB: `DutyValue`, `ProductTemperatureValue`, `ProductPressureValue`, `PutDeltaTValue(val, unit)` | P1, TLB |
| duty read | `energy_stream.HeatFlow.GetValue("kW")` | P1 |
| `DeltaT`, `FeedTemperature`, `FeedPressure`, `ProductPressure` | readable | TLB |

## 5. Distillation column as a decision object

Creation and attachment are in the fork's facts file (template load, `AddFeedStream`, product members). What the optimizer needs on top:

| item | result | source |
|---|---|---|
| condenser type | `cf.Operations.Item("Condenser").CondenserType = 1` turns the template's `partialcondenser` into `totalcondenser` (a `FeederBlock_Ovhd Vapour` appears); enum: PartialCondenser 0, TotalCondenser 1, ThreePhaseCondenser 2 | P2, TLB |
| pressures | `tray.TopStagePressure.SetValue(180, "kPa")`, `tray.BottomStagePressure.SetValue(200, "kPa")` accepted and read back; `cond.VesselPressureDropValue = 0`, `reb.VesselPressureDropValue = 0` accepted; with these the column has `DegreesOfFreedom` 0 and runs | P2 |
| **negative** pressure members | `Condenser.Pressure`, `Condenser.OperatingPressure` do not exist; `Condenser.VesselPressure` is read-only (E_ACCESSDENIED on `SetValue`, reads -32767 before the solve) | P1, P2 |
| specifications | `specs = cf.Specifications` (collection with `Names`, `Item`, `Add`, `Remove`); template specs: Reflux Ratio (`clmrefluxspec`), Ovhd Vap Rate (`clmdrawspec`), Distillate Rate (`clmdrawspec`), Reflux Rate (`clmliquidflowspec`), Btms Prod Rate (`clmdrawspec`) | P2 |
| set a spec | dimensionless: `spec.GoalValue = 2.0`; with units: `spec.Goal.SetValue(50, "kgmole/h")`; `spec.IsActive = True/False`; `cf.ActiveSpecifications.Names` lists the active set; `cf.DegreesOfFreedom` reads 0 when fully specified | P2 |
| **negative** spec members | `spec.IsEstimate` does not exist (`IsUsedAsEstimate` does); `spec.GoalValue` / `CurrentValue` raise E_FAIL while the spec is empty or the column unsolved | P1, P2 |
| run | `cf.Run()` is synchronous (0.03 s for the 10-stage B/T column, 3 iterations); `cf.CfsConverged` True; `cf.SolvingStatus` False afterwards; `cf.CurrentIteration`, `cf.EquilibriumError` (~1e-5), `cf.HeatSpecError` (~1e-8), `cf.IsValid`, `cf.RefluxRatio` readable | P2 |
| infeasible spec | Distillate Rate = whole feed: `Run()` returns after 5 ms, **no exception**, `CfsConverged` False, product streams -32767, `CurrentIteration` 2; restoring the spec and `Run()` re-converges in 11 ms | P2 |
| silent "not run" state | a column with missing information (P1: partial condenser without a vapour product and the vapour-rate spec deactivated) never runs: `Run()` returns, nothing raised, `CfsConverged` stays False and products stay -32767; only `DegreesOfFreedom` / `IsValid` / the product `IsKnown` flags tell | P1, P2 |
| `cf.Reset()` | clears the solution (`CfsConverged` False); `Run()` re-converges from scratch in 14 ms | P2 |
| stage count | `tray.NumberOfStages` is read-only; `tray.NumberOfTrays = 15` changes the stage count (reads back 15) and the column re-solves in 0.03 s; the feed stays on stage 5 (`FeedStages` object) | P2, TLB |
| duties | `cf.EnergyStreams.Item("Q-Condenser" / "Q-Reboiler").HeatFlow.GetValue("kW")`; the column object has no `CondenserDuty` / `CondenserEnergyStream` members (negative); the Condenser and Reboiler sub-operations have an `EnergyStream` put member (TLB, untested) | P1, P2, TLB |
| sizing reads | `tray.ColumnDiameter.GetValue("m")` reads 1.5 (template default, not a sizing result); `tray.TopStageTemperature` / `BottomStageTemperature` readable; a column internals object `Internals-1@Main Tower@<col>` exists in `case.UtilityObjects` | P2 |
| algorithm | `cf.ColumnAlgorithm` 0 (HYSIM Inside-Out; enum 1 Modified HYSIM I/O, 2 Newton-Raphson I/O, 4 Simultaneous Correction, 5 Sparse Continuation), `cf.MaximumIterations` 10000, `cf.DampingFactor`, `cf.ClearAllEstimates()`, `cf.UpdateFromSolution()`, `cf.Pressures`/`PressuresValue`, stage profiles (`NetMolarLiquidFlows`, `LiquidMoleFractions`, ...) | P2, TLB |
| other spec classes | `ColumnComponentFractionSpec`, `ColumnComponentRecoverySpec`, `ColumnTemperatureSpec`, `ColumnDutySpec`, `ColumnRefluxSpec`, `ColumnDrawSpec`, ... exist; creating one through `Specifications.Add(name, type)` is **untested** | TLB |

## 6. Reaction sets and reactors

| item | result | source |
|---|---|---|
| where reactions live | `rpm = case.BasisManager.ReactionPackageManager` (members `Reactions`, `ReactionSets`, `Components`); **negative**: `case.BasisManager.Reactions` does not exist | P1, P2 |
| create a conversion reaction | `rxn = rpm.Reactions.Add("HDA", "conversionrxn")` inside `StartBasisChange()`/`EndBasisChange()`; **negative** type strings: "Conversion", "conversion", "Conversion Reaction" (E_FAIL) | P2 |
| reactants and stoichiometry | `rxn.Reactants.Add("Toluene")` (collection: Count/Item/Names/Add/Remove/RemoveAll); `rxn.ReactantStoichCoefValue = (-1, -1, 1, 1)` in the order the reactants were added; reads back; `rxn.BalanceErrorValue` 0.0; `rxn.BalanceStoichiometry()` exists | P2, TLB |
| conversion | `rxn.ConversionCoefficientsValue = (75, 0, 0)` (percent; C0 + C1·T + C2·T²) → `rxn.Conversion` reads 75 | P2 |
| base component | `rxn.BaseComponent = "Toluene"` → type mismatch (-2147352571); P3 tests an index; without it the reactor still converted 75 % of toluene (first reactant) | P2 |
| reaction set | `rset = rpm.ReactionSets.Add("Set-1")`; `rset.ActiveReactions.Add("HDA")`; `rset.AssociateFluidPackage(pkg)`; `pkg.ReactionPackage.ReactionSets.Names` → ["Set-1"] | P2 |
| reactor | `rx = flowsheet.Operations.Add("R-100", "conversionreactorop")`; `rx.ReactionSet = rset` (reads back "Set-1"); `rx.PressureDropValue = 0`; isothermal = specify the vapour product temperature; result for feed [Bz 0, Tol 0.5, H2 0.45, CH4 0.05]: vapour [0.375, 0.125, 0.075, 0.425], duty -519 kW, `rx.RxnPercentConversionValue` [75.0], `rx.ComponentTotalReactedValue` readable | P2 |
| reactor members | `VolumeValue` (put), `ConversionValue` (put), `ConversionCoefficientsValue` (put), `HeatOfReactionValue`, `EnergyStream`, `VesselType` | TLB |
| kinetic reactions | `KineticReaction` class: `ForwardFrequencyFactor`, `ForwardActivationEnergy`, `ForwardTemperatureExponent`, reverse equivalents, `ComponentForwardOrderValue`, `Basis`, `BasisUnits`, `RateUnits`, `MinTemperatureValue`/`MaxTemperatureValue`, `ReactionPhase`; type string tested in P3 | TLB, P3 |
| changing conversion at run time | after `StartBasisChange` → new `ConversionCoefficientsValue` → `EndBasisChange` the products read -32767 immediately (P2): the flowsheet does not re-solve by itself within the poll; P3 re-tests with `CanSolve` toggling | P2, P3 |

## 7. Adjust, Recycle, Tee, Spreadsheet

| item | result | source |
|---|---|---|
| Adjust members | `AdjustedVariable` / `TargetVariable` (put a `RealVariable`), `TargetValueValue` (internal units), `ToleranceValue`, `StepSizeValue`, `MaximumIterationsValue`, `AdjustedVarMinValue` / `MaxValue`, `SolutionType` (0), `UseEqualTarget`, `SolveAdjust()`, `Reset()`, `IterationNumberValue`, `NumberOfIterationsValue` | P2, TLB |
| Adjust run | P2 called `SolveAdjust()` while the flowsheet was unsolved → nothing happened (feed unchanged, target -32767); P3 re-tests on a solved HDA flowsheet | P2, P3 |
| Recycle members | `RecycleConvergence` (enum: Unconverged 0, Converged 1, Ignored 2, MaxIterations 3), `IterationNumberValue`, `MaximumIterationsValue` (put), `RecycleAccelType` (put), `FlowSensitivityValue` / `TempSensitivityValue` / `PresSensitivityValue` / `CompSensitivityValue` / `EnthSensitivityValue` / `VapFracSensitivityValue` (put), `UseComponentSensitivities`; `FeedStream` / `ProductStream` | TLB, P3 |
| Tee | `SplitsValue` (put a tuple of fractions in product order) | TLB, P3 |
| Spreadsheet | `Cell(tagOrX, y)`, `Imports`, `Exports`, `MoveCell`; a per-case spreadsheet can hold derived KPIs, but Python-side arithmetic needs none of it | TLB |

## 8. Status, utilities, costing hooks

| item | result | source |
|---|---|---|
| `case.GetFlowsheetStatus(flags)` | returns an **int bitfield** that changes with state (0 empty case; 16/17 after the column solved; 3 after the infeasible spec; 1 with a missing feed spec; 22 with the reactor); undocumented, not used as the convergence oracle; `GetFlowsheetObjectTypeAndName(0)` → None | P2 |
| object-level status | the type library has `StatusLevel_enum` (0 OK, 1 missing optional info, 2 warning, 3 missing required info, 4 error) and `FlashStatus_enum` (0 OK, 1 TempNotFound, 2 PressNotFound, 3 VFNotFound, 4 FlashNotPossible, 5 FlashNeeded); no unit operation in the probes exposed a `Status` member, so the practical oracle is: `CfsConverged`, `RecycleConvergence`, `DegreesOfFreedom`, `IsKnown` / -32767 on the product streams and duties | P1, P2, TLB |
| utilities | `case.ProcessUtilityManager.UtilityName` → 22 built-in utilities (LP/MP/HP Steam, Hot Oil, Fired Heat (1000), Fired Heat (2000), Very High Temperature, Refrigerant 1–4 and their Generation variants, Cooling Water, Air, LP/MP/HP Steam Generation, Very Low Temperature, Power); per-utility `UnitCostValue`, `InletTemperatureValue` / `OutletTemperatureValue`, `FuelCO2EmissionFactorValue`, `FuelEfficiencyFactorValue`, `CO2EmissionDataSourceValue`, `UltimateFuelSourceValue`; `EnableCarbonTracking` True by default | P2 |
| utility tag on an energy stream | `q.SetUtilityTagName("LP Steam")`; `q.GetUtilityTagName()` "LP Steam", `GetUtilityTagType()` "Hot", `GetUtilityTagUnitCost()` 1.9e-06 (internal cost per kJ, i.e. 1.9 USD/GJ default) | P2 |
| **negative** | `q.CostFactorValue` raises on an energy stream; `UtilityObjects.Add(name, "Tray Sizing" / "traysizing" / ...)` E_FAIL for every type string tried | P2 |
| sizing/cost classes | `TraySizingUtility` (Diameter, FloodingPercent, SectionHeight, TraySpacing, ... read; a few puts), `VesselSizing` (Diameter, TotalLength, ShellThickness, BaseCost, TotalCost, ChemicalEngineeringIndex, MaterialType, LiquidResidenceTime...), `EnvelopeUtility`, `PinchUtility`, `ProcessUtilityManager` | TLB |

## 9. HDA-like recycle flowsheet as a black box (P3)

Flowsheet built through COM only (`tools/hysys_probes/results/probe3_hda_<stamp>.hsc`): toluene feed + hydrogen feed + recycle gas → mixer → heater (620 °C) → conversion reactor (reaction set from section 6, isothermal) → cooler (40 °C) → separator → tee (purge 10 % / recycle 90 %) → Recycle op → back to the mixer; separator liquid → valve (200 kPa) → 10-stage column with a total condenser, reflux ratio 1.5 and a distillate-rate spec. 9 operations, 15 streams.

| item | result | source |
|---|---|---|
| build time | 8.7 s for the whole flowsheet (the column template load is ~0.9 s; the rest is ~60 COM calls) | P3 |
| first solve (recycle + column) | **0.46 s**: recycle `Converged` after 3 iterations, column converged after 10 iterations; one `cf.Run()` (0.03 s) after the main solve | P3 |
| evaluation loop (reactor T, purge fraction, reflux ratio, distillate rate changed under `CanSolve=False`, then released) | **0.23–0.25 s per evaluation**, all 8 converged (recycle 0 extra iterations warm; column converged); benzene in distillate 56–58 kgmole/h; quiescence polling needed 2 polls of 0.15 s, i.e. the solve finished inside the `CanSolve = True` call | P3 |
| tee split as a variable | `tee.SplitsValue = (purge, 1 - purge)` accepted and read back | P3 |
| unconvergeable case (purge = 0, methane accumulates) | detected in **0.55 s**: `RecycleConvergence` = **MaxIterations** (10 iterations, the default `MaximumIterationsValue`), purge flow 0, column still converged, no exception, no hang; restoring the purge re-converged in 0.34 s (3 iterations) | P3 |
| conversion as a variable | `StartBasisChange` → `rxn.ConversionCoefficientsValue = (c, 0, 0)` → `EndBasisChange` → `CanSolve = True` re-solves the recycle flowsheet in 0.36–0.40 s (benzene 60.3 → 69.3 → 68.7 kgmole/h for 60 / 90 / 75 %); the `CanSolve` toggle is what P2 was missing | P3 |
| Adjust (production target) | `AdjustedVariable = TolFeed.MolarFlow`, `TargetVariable = Dist.MolarFlow`, `TargetValueValue = 80/3600` (internal kgmole/s), tolerance / step / iteration limits / min–max accepted, `SolveAdjust()` runs **synchronously (21 iterations, 0.18 s)** and moved the feed from 100 to 69 kgmole/h; the test target was unreachable by construction (the distillate rate was pinned by the column's own flow spec), so the column ended unconverged. Lesson: an Adjust needs a target the adjusted variable really controls, and column product specs must be recoveries or purities, not absolute rates, when feeds vary | P3 |
| other reaction types | `rpm.Reactions.Add(name, "kineticrxn")` works (members: Arrhenius forward/reverse frequency factors, activation energies, temperature exponents, component orders, `Basis`, `BasisUnits`, `RateUnits`, `MinTemperatureValue` / `MaxTemperatureValue`, `ReactionPhase`); `"simpleraterxn"` and `"equilibriumrxn"` are accepted too; `"kinetic"` and `"Kinetic"` are not (E_FAIL) | P3 |
| base component | `rxn.BaseComponent = <index or name>` → type mismatch in every form tried; it reads back as the first reactant added, which is what HYSYS used | P3 |
| Recycle op live members | `FeedStream` / `ProductStream`, `RecycleConvergence`, `MaximumIterationsValue`, `RecycleAccelType`, `SimRecycleType`, `WegsteinCount`, `IterationNumberValue`, sensitivities | P3 |
| physics that converges on nonsense | the total condenser on a column fed with dissolved H2/CH4 converged at a distillate temperature of **-161 °C** at 180 kPa: HYSYS happily solved a cryogenic condenser. A plausibility gate (condenser temperature versus the cheapest utility that can serve it, partial condenser when light ends are present) is the evaluator's job, not the solver's | P3 |
| save | `SaveAs` 0.2 s (351 KB) | P3 |

## 10. Read paths for the metrics engine (P4, P5)

**P4** = `hysys_metric_reads_probe.py` → `tools/hysys_probes/results/probe4_20261029_050422.jsonl`; **P5** = `hysys_metric_reads_probe2.py` → `tools/hysys_probes/results/probe5_*.jsonl` (one small flowsheet per unit so that one unsolved unit cannot hide another's reads). Member names below are from the live type information of the created objects; `*Value` members return plain numbers (internal units) or tuples, the bare members are `RealVariable`s with `GetValue(unit)`.

| unit / object | verified reads and writes | notes |
|---|---|---|
| compressor (`compressor`) | power from the attached energy stream `HeatFlow.GetValue("kW")` (169.7 kW for 500 kgmole/h of 60/40 H2/CH4 from 2500 to 3500 kPa, outlet 78 °C); members `CompAdiabaticEffValue` / `CompPolytropicEffValue` (get/put), `EfficiencyType`, `EnergyValue`, `AdiabaticHeadValue`, `PolytropicHeadValue`, `FeedPressureValue` / `ProductPressureValue` (put) | the efficiency member is `CompAdiabaticEff…`, not `AdiabaticEfficiency…` | P4 |
| pump (`pumpop`) | power from the energy stream (3.6 kW for 100 kgmole/h liquid from 200 to 1200 kPa); members `AdiabaticEfficiencyValue` (put), `WorkValue`, `HeadValue`, `FeedPressureValue` / `ProductPressureValue` (put) | | P4 |
| heat exchanger (`heatexop`) | `TubeSidePressureDrop.SetValue(20, "kPa")`, `ShellSidePressureDrop.SetValue(...)` accepted (`TubeSideDeltaP` does not exist); the template specs are `<name> Heat Balance` and `<name> UA` (type `exchspec`, both active); with the two pressure drops and one outlet temperature the exchanger solved at once: cold outlet 97.9 °C, `UA.GetValue("kJ/C-h")` 17 337, `Duty.GetValue("kW")` 412.1, `Lmtd.GetValue("C")` 85.6, `FtFactorValue` 0.892, `HeatTransferAreaValue` 60.3, `MinimumApproach` 90 °C; `Area` reads -32767 (no geometry) | P4's -32767 reads came from a case with an unsolved dynamic fired heater (section 10, P6); on its own the exchanger is fine | P5 |
| air cooler (`aircoolerop`) | outlet temperature on the product stream, `PressureDrop.SetValue`, `AirInletTemperature.SetValue(25, "C")`, `AirOutletTemperature.SetValue(45, "C")` accepted and the unit solved; no `Duty` member and no energy stream: duty = `HeatFlow` difference of the process stream (1418.4 − (−893.8) = 2312 kW); `OveralUAValue` 38.1 (computed; note the spelling), `AirOutletTemperatureValue` 45, `FanCurrentAirFlowValue` [100] | | P4, P5 |
| fired heater (`dynamicfiredheaterop`) | `RadInlet.Add`, `RadOutlet.Add`, `BurnerFeed =`, `CombustionProduct =` attach (as in the fork's facts); outlet temperature on the process product and flue temperature / pressure accepted; members are those of the **dynamic furnace model** (zone heat-transfer coefficients, wall heat capacities, air-to-fuel limits, `ExcessAirPercentValue`, `CombustionEfficiencyValue`, `FuelsIn`) with no duty member | **does not solve in steady state** from process and fuel specifications: the process outlet flow and the flue stream stay -32767 in P4, P5 and P6, `ExcessAirPercentValue` / `CombustionEfficiencyValue` read E_FAIL, and setting the excess air changes nothing. It does **not** block the rest of the case: a column beside it converged, re-ran and re-solved after a spec change (P6). `flowsheet.Operations.Remove("H-100")` removed it (verified). The replacement works: a `heaterop` on the same streams with `PressureDrop.SetValue(50, "kPa")` and the outlet at 600 °C solved at once, its energy stream read **4891 kW**, equal to the enthalpy difference 6141 − 1250 kW; fuel, furnace efficiency and flue-gas CO2 then belong to the metrics engine | P4, P5, P6 |
| material stream enthalpy | `stream.HeatFlow.GetValue("kW")` and `HeatFlowValue` (973.96 kW for 100 kgmole/h of 50/50 benzene/toluene at 50 °C) are verified reads; `MolarEnthalpy`, `MassEnthalpy`, `MassHeatCapacity`, `MassHeatOfVap` exist | the energy-balance route for units without an energy stream; the heater's `DutyValue` reads in kW (1000.0 after `energy.HeatFlow.SetValue(1000, "kW")`) | P4, P5 |
| heater with a duty spec | `energy_stream.HeatFlow.SetValue(1000, "kW")` on the attached energy stream specifies the duty; the outlet solved to 161.5 °C and the stream enthalpies read 974 → 1974 kW | an outlet temperature or a duty are both valid heater specs | P5 |
| column internals | every column carries a utility object `Internals-1@Main Tower@<col>` of type `tpsartraysizingutility` in `case.UtilityObjects` with per-section tuples `DiameterValue`, `SectionHeightValue`, `TraySpacingValue` (put), `FloodingPercentValue`, `MaxFloodingPercentSpecdValue` (put), `CalculationStatusValue`, `SectionPressureDropValue`, downcomer and weir geometry; `UtilityObjects.Add(name, type)` with any tray-sizing type string fails (section 8); `SectionNames` is not enumerable | **negative for sizing**: the tuples are empty even on a converged column (P6: `DiameterValue` [], `SectionHeightValue` [], `CalculationStatusValue` [], `FloodingPercentValue` E_FAIL), so HYSYS's tray sizing is not computed unless the utility is run from the GUI; `tray.ColumnDiameter` reads the template default 1.5 m. Column diameter therefore comes from the Python sizing (vapour loads from `cf.NetMolarVapourFlowsValue`, top / bottom stage T and P from the tray section) | P4, P5, P6 |
| Recycle sensitivities | defaults read back: `FlowSensitivityValue` 10, `TempSensitivityValue` 10, `PresSensitivityValue` 10, `CompSensitivityValue` 10, `EnthSensitivityValue` 10, `VapFracSensitivityValue` 10, `MaximumIterationsValue` 10, `RecycleAccelType` 0, `SimRecycleType` 1, `WegsteinCountValue` 3, `WegsteinMinBoundValue` −20, `WegsteinMaxBoundValue` 0, `UseComponentSensitivities` False; `FlowSensitivityValue = 20` writes and reads back | the sensitivities are plain numbers whose default is 10 (consistent with the "multiplier, default 10" description, whose semantics are still from the Operations Guide, not verified here) | P5 |
| Adjust re-solve behaviour | on a solved heater (fixed duty 1000 kW): `SolveAdjust()` ran its 50 iterations (step 5 °C, tolerance 0.01 °C) **without converging** (inlet driven to −188 °C, outlet 132 °C against a 120 °C target); changing `TargetValueValue` to 140 **re-solved automatically** without another call (outlet 139.997 °C); a later duty change drove the inlet to −273.15 °C (the variable's floor) because no `AdjustedVarMin` / `MaxValue` were set | the Adjust is live once created (no `SolveAdjust()` needed after changes) but needs bounds and a monotone, feasible target; the Python-side secant on the feed flow remains the default for the production target | P5 |
| compressor efficiency | `CompAdiabaticEffValue = 80` re-solves the unit: power 169.7 → 159.1 kW (P5 read it too early), 85 → 149.7 kW with a `CanSolve` toggle; `CompAdiabaticEff.SetValue(70, "%")` raises (use the `*Value` member) | efficiency is a usable variable or a fixed design-basis value | P5, P6 |
| column specs beyond the template (`Specifications.Add`) | `cf.Specifications.Add("Bz recovery", "clmcomprecoveryspec")` and `Add("Bz fraction", "clmcompfracspec")` create specs (the class-style names `ColumnComponentRecoverySpec` / `ColumnComponentFractionSpec` raise E_FAIL); members: `IncludedComponents` (collection: `Add("Benzene")` verified), `SpecifiedDraw` / `SpecifiedDrawVar`, `SpecifiedStage`, `Phase`, `FlowBasis` (recovery) / `FractionBasis` (fraction, reads 9), `Goal` / `GoalValue` (0.99 and 0.995 read back), `IsActive`, `CurrentValue`, `ErrorValue`; the new spec appears in `Specifications.Names` | **binding verified in P9**: the draw is the column-internal copy of the product stream, `spec.SpecifiedDraw = cf.MaterialStreams.Item("Dist")` (the main-flowsheet stream object raises E_INVALIDARG, a name a type mismatch, the other internal streams E_INVALIDARG; the template's own Distillate Rate spec reports `SpecifiedDraw.name` = "Dist" the same way). With `IncludedComponents.Add("Benzene")`, `GoalValue = 0.99` and Reflux Ratio + recovery active (Distillate Rate off) the column **converged in 14 ms**: distillate 64.3 kgmole/h, benzene 0.770, spec `CurrentValue` 0.99004, `ErrorValue` 2.2e-5. A **purity spec** (`clmcompfracspec`, goal 0.995) bound the same way at reflux ratio 2 on 10 stages is infeasible: the run took **8.7 s and ended unconverged** (`CurrentValue` 0.952, `ErrorValue` −3.25), i.e. an infeasible column spec costs far more than a feasible one and shows up as a hidden failure. `FlowBasis` / `FractionBasis` puts raise for 0–3 (leave the defaults) | P7, P8, P9 |
| feed stage move | `tray.SpecifyFeedLocation(cf.FeedStreams.Item("ColFeed"), 7)` returns without error **and without effect** (stage stays `5__Main Tower`); `tray.FeedStages` is a collection (`Names` → `["5__Main Tower"]`); the working path is **`tray.DeleteFeedStream(cf.FeedStreams.Item("ColFeed"))` (also deletes the exported main-flowsheet stream) → `tray.AddFeedStream("ColFeed", 7, False)` → re-specify the new stream → `Run()`**: converged, `cf.FeedColumnStages.Names` → `["Condenser", "7__Main Tower", "Reboiler"]`, distillate benzene 0.904 vs 0.917 on stage 5 | in a flowsheet the upstream unit's product must be re-attached to the re-created stream (the fork's helper swap); cost of a feed-stage change ≈ one stream re-creation plus a column run | P8 |
| Recycle insertion into a directly wired loop | `mixer.Feeds.Remove(<stream object>)` detaches the wired recycle stream (feeds `["Fresh", "RecycleGas"]` → `["Fresh"]`); add an estimate stream as the new mixer feed; `recycle.FeedStream = <tee product>`, `recycle.ProductStream = <estimate stream>`; the loop converged (`RecycleConvergence` 1 after 6 iterations, flows closed: estimate 400 = recycle 400, purge 100 for 100 fresh) | this is the D0 "tear insertion" primitive; `Operations.Remove(name)` (P6) is the companion for removing units | P7 |
| adding a component to a live package | `pkg.Components.Add("Biphenyl")` inside `StartBasisChange` / `EndBasisChange` on a case with specified streams and a converged column: composition vectors grow from 4 to 5 entries with the existing fractions kept and 0 appended, and the column re-converges (benzene 0.9037) | the D0 "complete the basis" primitive | P7, P8 |
| column convergence next to logical operations | the same column recipe converged in P2, P3 and P6 (alone, beside a dynamic fired heater, after a spec change, after removing a unit) but not in P4 and P5, the two cases that also held an unconverged Adjust block | build and converge columns before adding Adjust blocks; the Python-side secant for the production target avoids the question | P4, P5, P6 |

---

## 11. What this means for the design

1. **The loop is cheap where it matters.** Setting variables, solving and reading results through COM cost tens of milliseconds on small flowsheets; HYSYS start-up (20–80 s) and reopen (4 s) are the expensive operations. Keep one process and one case open for the whole run; budget evaluations in the hundreds to thousands, not tens.
2. **Failure is signalled, not raised.** An infeasible column spec or a missing specification leaves `CfsConverged` False and -32767 sentinels without any exception; an impossible value or an over-specification raises at once. The evaluator must read convergence flags and sentinels after every solve and must never trust "no exception".
3. **Columns are fully scriptable** (condenser type, pressures, specs, stage count, Reset/Run, iteration counters), so column variables (reflux ratio, distillate rate, stages, pressure) can be decision variables directly.
4. **Reaction sets are fully scriptable** (`conversionrxn`, stoichiometry, conversion, set, attach), so a Specification agent can write reactions from a manifest; kinetic reactions have the full Arrhenius member set in the type library.
5. **HYSYS can price utilities and track CO2 itself** (utility tags, unit costs, emission factors), which gives a second, independent source for OpEx/CO2 next to our own Python cost model; CapEx still needs our own correlations (HYSYS exposes only `VesselSizing` costs and no APEA automation).
6. **No built-in optimizer through COM**, so the search algorithm lives in Python; the Adjust block (production target) and Recycle block (tear stream) are scriptable and their convergence enums are readable. The Adjust re-solves on its own once created but can diverge without bounds, and columns did not converge in the two cases that held an unconverged Adjust: add Adjusts last, or keep the production target in a Python-side secant.
7. **Two model substitutions are forced by HYSYS itself.** The fork's fired heater (`dynamicfiredheaterop`) never solves in steady state, so the specification layer models fired heaters as heaters and the metrics engine prices fuel, efficiency and flue-gas CO2; HYSYS's tray-sizing object is not computed through COM, so column diameters come from the Python sizing equations fed by the column's internal vapour and liquid flows.
8. **Every metric read has a verified path**: energy-stream duties (heaters, coolers, condenser, reboiler, compressors, pumps), stream enthalpy flows for units without an energy stream (air cooler), exchanger `UA` / `Duty` / `Lmtd` / `FtFactor`, compressor and pump efficiencies (read and write), column stage temperatures and internal flows, product compositions, utility tags and costs.
