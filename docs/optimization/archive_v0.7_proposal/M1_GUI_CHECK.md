# M1 afternoons: check sheet for the manual GUI check

**Review update — 2026-11-15.** Haochen reports that two saved files have basic convergence, connections and most reference values checked. The exact two filenames were not recorded, so this does not mark every case below individually approved. The modelling choices in cs4 §7 and cs5 §4 remain questions of evidence and intended use. The approved plan now uses [model-adequacy policy](MODEL_ADEQUACY_POLICY.md) and D1.3/K1 to assess them; it does not automatically approve each earlier case-specific proposal. See the additional checklist at the end. Original probe measurements below remain unchanged.

The two "afternoons in the GUI" of M1 (plan section 8) were done through COM on 2026-11-13 by two scripts:
`tools/hysys_probes/hysys_cs4_oracle.py` (P11) and `tools/hysys_probes/hysys_cs5_absorber.py` (P12). The values
below are from their second runs (P11 `probe11_20261113_011736.jsonl`, P12 `probe12_20261113_012253.jsonl`), made
after a review of the first runs. This sheet lists what to open and what to look for. Each check has the value
the script recorded, so a mismatch is easy to spot. Open the cases in HYSYS V11 with File > Open.
**Do not save over them.** If you change anything, use File > Save As with a new name, because
`probe11_cs4_oracle.hsc` is D1's acceptance target.

## cs4 (HDA): `tools/hysys_probes/results/probe11_cs4_oracle.hsc`

Built from the fork's cs4_v12 case. Targets: Turton et al. 4th ed., Table 1.5 (streams) and Table 1.7 (equipment).
Rate law: Luyben 2002 (probe 10).

**1. Everything solved.**
- No unit is yellow or red.
- RCY-1 (Separator Gas) and RCY-2 (Column Bottoms) are both converged. Their six sensitivities read 1 (the HYSYS
  default is 10), and their iteration limit reads 100.
- T-101 is converged.

**2. Basis.**
- Peng–Robinson package with Toluene, Hydrogen, Methane and Benzene. The fork's case held Toluene, Hydrogen,
  Methane, Ethane, Propane, n-Butane, Nitrogen and Air. Benzene was added and the five extras were removed.
- Reaction set *HDA Set* with the kinetic reaction *HDA*:
  - partial-pressure basis, vapour phase;
  - A = 54,355.9 and E = 211,200.8 kJ/kgmole;
  - forward orders: toluene 1, H2 0.5;
  - A′ = 0, with E′ = E written as well.

**3. Key streams against Turton.** Stream numbers are Turton's (Table 1.5). The fork's IR numbers some streams
differently: its S8 is *Separator Gas*, the branch after the purge tee.

| stream | what to check | recorded | Turton |
|---|---|---|---|
| Toluene (S1) | feed | 108.7 kmol/h, 25 °C, 1.9 bar | same |
| Hydrogen (S3) | feed | 301.0 kmol/h, 95/5 H2/CH4, 25.5 bar | same |
| Toluene Feed (S2) | pump outlet | 144.1 kmol/h, 60.4 °C, 25.8 bar | 144.2 kmol/h, 59 °C |
| Heated Feed (S6) | reactor inlet | 1205.5 kmol/h, 600 °C, 25.0 bar | 1204.4 kmol/h, 600 °C |
| Reactor Effluent (S9) | reactor outlet | 653.9 °C, 24.0 bar; benzene 116.25, toluene 36.06 kmol/h | 654 °C; 116.0 / 36.0 |
| V-102 outlet to tee (S8) | V-102 overhead, before the purge tee (HYSYS's *Separator Gas* is the branch after it) | 1103.1 kmol/h, 38 °C, 23.9 bar | 1100.8 kmol/h |
| S16 | purge (27.2 % of Turton's S8) | 300.0 kmol/h | 299.4 kmol/h (derived) |
| Recycle Gas (S5) | recycle | 760.4 kmol/h, **45 °C** | 758.8 kmol/h, 41 °C |
| Column Feed (S10) | to T-101 | 141.6 kmol/h, 90 °C, 2.7 bar | 142.2 kmol/h, 2.6 bar |
| Column Bottoms (S11) | recycle to V-101 | 35.4 kmol/h, 149.7 °C; benzene 0.71, toluene 34.68 | 35.7 kmol/h, 147 °C; 1.1 / 34.6 |
| Benzene (S15) | product | 105.4 kmol/h, 38 °C; benzene 104.87, **methane 0.33**, toluene 0.19 | 105.6 (105.2 benzene, 0.4 toluene) |
| Drum Gas (S19) | vent | 0.84 kmol/h at **80 °C**: methane 0.47, **benzene 0.35** | 0.90 kmol/h at 112 °C, no benzene |
| Flash Gas (S17) | V-103 gas | 3.46 kmol/h, 38.4 °C, 3.0 bar | 4.06 kmol/h, 38 °C, 2.8 bar |

**4. Reactor R-101 (a PFR in place of the fork's conversion reactor).**
- Adiabatic, with no energy stream.
- 198.85 m³ (D 3.7 m, L 18.49 m), ΔP 100 kPa.
- Toluene conversion 75.00 % per pass.
- Heated Feed and Quench Gas both enter at the inlet of the current single-block representation. Turton shows a side quench. A segmented PFR representation could place mixing between sections, but its physical location and equivalence require evidence; no halfway position is established.
- Turton's Table 1.7 gives a 2.3 m × 14.2 m vessel (59.0 m³, derived) with a 10 m catalyst bed (41.5 m³ at the
  vessel diameter, derived). The oracle's reactor is 3.4 times the vessel and 4.8 times the bed: see choice (h).

**5. Column T-101.**
- 42 stages with the feed on stage 20 (Turton's tray 20); top 250 kPa, bottom 280 kPa.
- Active specs:
  - Benzene Purity 0.995 (`clmcompfracspec` on Benzene Product);
  - Benzene Recovery 0.99 (`clmcomprecoveryspec`);
  - Condenser Temperature 80 °C (`clmtempspec` on the condenser stage).
- The reflux ratio is an output.
  - HYSYS's *Reflux Ratio* reads 1.176. That is reflux / (distillate + vent) = 125.0 / (105.4 + 0.84).
  - As L/D, Turton's basis, it is 1.186, against Turton's 1.75 (derived from his streams 12 and 15).
  - Most of the gap is probably Turton's 42 real trays modelled here as 42 equilibrium stages (an estimate: no run
    separates the causes). In the column trials the condenser temperature, 69.7 to 91.4 °C, moved L/D by only
    about 1 %. The product here holds 0.18 mol% toluene against Turton's 0.38 %, a sharper split that needs more
    reflux, not less: methane takes part of the 0.5 % impurity allowance.

**6. Duties (kW): HYSYS against Turton.**

| unit | HYSYS | Turton |
|---|---|---|
| P-101 | 14.1 | 14.2 |
| E-101 | 4142 | 4219 |
| H-101 | 7497 | 7511 |
| C-101 | 50.1 | 49.1 |
| E-102 | 12,919 | 12,961 |
| E-103 | 284 | 293 |
| E-105 | 161 | 301 |
| condenser (Turton E-104) | 2147 | 2315 |
| reboiler (Turton E-106) | 2211 | 2513 |
| condenser + E-105 | 2307 | 2616 |

E-105 is lower because the product leaves the condenser at 80 °C, not 112 °C. The lower condenser and reboiler
duties are consistent with the lower reflux (item 5), but no run separates the causes.

**7. Modelling choices to judge** (say if any is wrong for the oracle):
- (a) H-101 is a plain heater. The fork built a dynamic fired heater, which never solves in steady state.
- (b) The quench enters at the PFR inlet.
- (c) The letdown to V-103 is a vessel pressure drop of 2090 kPa on V-103, not a valve. The fork built no valve.
- (d) V-101 got a vapour outlet, *V-101 Vent*, which carries no flow. P11 logged the case without it: the drum's
  liquid and 17 more streams stayed unknown.
- (e) The condenser runs at 80 °C, a chosen value. Turton's 112 °C was not run, and a desk estimate rules it out:
  - it is benzene's bubble point at 2.5 bar (vapour pressure about 246–250 kPa);
  - an equilibrium partial condenser there would vent a large part of the overhead benzene, so recovery 0.99
    could not be met.

  80 °C is above the cooling-water limit (30 + 10 °C), but no rule fixes it. At 80 °C the vent carries
  0.35 kmol/h of benzene and the product 0.33 kmol/h of methane; at 69.7 °C (the vent-recovery 0.50 trial) they
  are 0.18 and 0.40. Whether D1's manifest carries 80 °C, with this reason, is a proposal for your approval.
- (f) Turton's 42 trays are used as equilibrium stages.
- (g) V-103 runs at 3.0 bar, Turton's vessel pressure. Turton's S17 is at 2.8 bar.
- (h) R-101 is 198.85 m³, against Turton's 59.0 m³ vessel. There are two likely causes (not tested):
  - the rate law is expressed per unit of reactor volume; its source applicability to Turton's catalyst and volume basis has not been established (volumetric units alone do not establish a homogeneous mechanism);
  - the quench mixed at the inlet lowers the inlet temperature below 600 °C, and with it the rate.

  CapEx costs this volume. Should the oracle keep the inlet quench, or use two PFRs in series with the quench
  between them?

**8. Optional live test.** Change *Heated Feed* to 605 °C, then back to 600 °C. Each change re-converges in about
1 s. The conversion moves from 75.00 to about 82.7 %, then back to 74.998 %.
- The script repeated such moves away from the oracle's inputs and back (605 / 595 °C, volume ±2 %).
- Five readings at the oracle's inputs spanned 74.985–75.004 % at the saved sensitivity 1, a spread of 0.019 points.
- At the default sensitivity 10, four readings spanned 74.83–75.10 %, a spread of 0.27 points.
- A "matches the oracle" test should therefore allow about ±0.02 points of conversion at sensitivity 1, or about
  ±0.3 points at 10.

**Measured by the scripts (no GUI check needed; the values are in `probe11_cs4_oracle.json`, and the iteration
counts and intermediate states in the run-2 log `probe11_20261113_011736.jsonl`).**
- Warm re-solves at the oracle: 0.8–1.5 s at sensitivity 1 and 0.3–0.8 s at 10.
- A failing column point, the way the evaluator runs it (release, then `cf.Run()` on the unconverged column):
  - at purity 0.99999: 39.8 s + 39.3 s = **79.1 s**, both attempts ending at the column's 10,000-iteration cap;
  - with the cap written to 1000 (it can be written): 7.6 s.

  A zero-length reactor fails in 0.017 s. All of these recover in a single solve.
- Recycle closure from the open-loop checkpoint:
  - From Turton-valued tear estimates, all three orders converge (RCY-1 first, RCY-2 first, both at once) and land
    within about 1e-4 of each other in conversion.
  - From the schema example's earlier placeholder estimates, since replaced there by the Turton values (RCY-1
    2000 kmol/h at 40 °C; sensitivity 10, 20 iterations, the column's iteration cap at 1000), all three also
    converge, in 9–10 s.
  - Closing RCY-2 first, though, passes through an unconverged state: the column fails while RCY-1's poor estimate
    is still a fixed feed. So close RCY-1 first, or both together.

## cs5 (formaldehyde)

Two files:
- `tools/hysys_probes/results/probe12_cs5_drawn.hsc`: the drawing's own operating point;
- `tools/hysys_probes/results/probe12_cs5_at_purity.hsc`: the same case with the absorber water S12 cut to
  60 kmol/h.

**1. Basis.**
- NRTL (vapour: ideal; HYSYS shows "NRTL - Ideal") with H2O, Methanol, Formaldehyde, Hydrogen, Oxygen and
  Nitrogen. The fork's case had Peng–Robinson with H2O, Methanol and Air.
- Reaction set *Formaldehyde Set*, two conversion reactions in one rank, both based on methanol:
  - *Oxidation*: 77.8 % of the methanol fed;
  - *Dehydrogenation*: 22.2 %.

  Together they convert all the methanol and reproduce the drawing's reactor outlet.
- The reactor got a liquid outlet, *Liquid from reactor*, which carries no flow. P12 logged the case without it:
  the reactor outlet and the four streams after it stayed unknown.

**2. Drawn point.**

| stream | recorded | drawing |
|---|---|---|
| Mixed water and methanol (S4) | 298.15 K (25.0 °C) | 305.55 K |
| Compressed air (S7), at 71.6 % adiabatic efficiency | 447.24 K | 447.29 K |
| Process feed to reactor (S8) | 421.33 K | 421.85 K |
| Product from reactor (S9) | 229.1 kmol/h at 965.66 K (692.5 °C), 2.65 bar | 229.11 kmol/h at 965.66 K |
| Cooled product to absorber (S11) | 26 °C, vapour fraction 0.483 | "MIXED" |
| Absorbed product (S13) | 619.0 kmol/h, **12.56 wt% formaldehyde** (x 0.0793), 298.47 K (25.3 °C) | 619.03 kmol/h, 314.63 K (41.5 °C) |
| Vapour from absorber (S14) | 110.1 kmol/h | 110.08 kmol/h |

- The absorber has 10 stages at 265 kPa. Its process water S12 is 500 kmol/h at 25 °C.
- E-103 (the product cooler-condenser) removes 1817 kW.

**3. At-purity case.**
- `purity_min` is 0.2606 mol fraction formaldehyde in S13: the 37 wt% formalin grade, methanol-free. The plan and
  C0 store `purity_min` as a mole fraction.
- At S12 = 60 kmol/h, S13 reaches 38.65 wt% (x 0.2743). All the formaldehyde is still in S13.
- The limit is S12 at most about 69.47 kmol/h (69.46 on the mass basis), from the water balance at the logged
  points; the logged points at exactly 69.5 kmol/h with the other inputs as drawn just miss (x 0.26052). That
  holds only at the drawn feed water S1 = 33 kmol/h and the 77.8 / 22.2 split derived from the drawing.
- S1 moves the product strength just as S12 does. At S12 = 69.5, S1 at 20 / 33 / 45 kmol/h gives
  39.3 / 37.0 / 35.1 wt%.

**4. To judge.**
- (a) **S13 temperature and E-103 duty.** S13 stays at about 25 °C, against 41.5 °C on the drawing.
  - The cause is upstream. E-103 cools S11 to 26 °C and condenses almost all the water and formaldehyde. Of S11's
    110.6 kmol/h of vapour, 108.8 kmol/h is H2, O2 and N2.
  - Only 0.95 kmol/h of formaldehyde (1.9 %) reaches A-101 as vapour; 98.1 % enters as liquid, at 53.3 wt%.
  - A-101 therefore mostly dilutes that condensate with S12, and S13 follows the inlet temperatures. With the gas
    inlet at 45 °C, S13 reaches 44.3 °C at 69.5 kmol/h of water.
  - The package shows no heat of mixing for methanol and water: the mixer outlet stays at 25.0 °C, where the
    drawing's S4 is 305.55 K. Formaldehyde's heat of solution was not tested, but it is probably missing too, and
    it would belong in E-103's duty, not in A-101. The review estimated that E-103's 1817 kW is then about 0.5 MW
    low (an estimate, not measured).
  - So judge E-103's duty and the S11 phase split, not A-101's temperature. The drawing marks S11 "MIXED" but still
    shows S13 at 41.5 °C.
- (b) **Formaldehyde volatility.** NRTL makes formaldehyde too volatile at both of the checks against Ullmann's
  data:
  - over 40 wt% at 30 °C, the formaldehyde partial pressure is 1.99 kPa against 0.30 kPa (6.6 times);
  - over a boiling 47.5 wt% solution at 101.3 kPa, the vapour is 44.3 wt% formaldehyde (32.7 kPa, 100.7 °C)
    against 33.1 wt% (23.4 kPa), 1.4 times.

  The research of 2026-11-12 did not establish usable hydration chemistry in the current HYSYS V11 setup
  (not a P12 test), so purity and loss figures are indicative only. Overpredicted volatility may reduce capture
  in a matched comparison, but coupled thermal, phase and reaction omissions prevent a general claim that
  this whole flowsheet is conservative.
- (c) **Methanol in the product.** None is left, because the conversion is complete, so no methanol limit can bind.
- (d) **The other handles.** Each moves purity by about 0.15 wt-points at most (the largest span is 0.153):
  - stage count 5–20;
  - system pressure 300–600 kPa (A-101 at 265–565 kPa);
  - gas inlet 26–45 °C;
  - water 5–25 °C.

  These spans hold only for this cold, pre-condensed feed, not for an absorber fed hot gas.
- (e) **S1 as a variable.** The reactor has fixed conversions, derived from the drawing (standing in for the
  answer decision 3 asks for), and a specified outlet temperature. So S1 has no modelled effect on selectivity or
  on the reactor temperature, and cutting S1 raises the strength (item 3). A variable on S1 would very likely run
  to its lower bound (a desk argument; the S1 sweep logged no duties). Should S1 be held at its drawn value?
- (f) **Flammability.** The drawn reactor feed is 24.7 mol% methanol, or 29.6 % on a steam-free basis. That lies
  inside methanol's flammable range in air (about 6–36 mol%, per the research notes; the effect of the steam was
  not evaluated). This is a design-basis point, not part of this test.

## What to send back

For each case, say whether it is OK. Name anything that looks wrong: a value, a spec, a modelling choice above.
For cs4, also say whether choices (a)–(h) are acceptable for the acceptance target, and answer the question in (h).
For cs5, answer the question in 4(e).

## Remaining manual evidence checklist under plan v0.7

These are recorded observations and modelling evidence, not a request to approve a model merely because its units are green. Use copies of the saved cases. Keep the original `.hsc` files and probe scripts unchanged. D1.3 and K1 are planned, so complete this evidence manually before their automation exists.

- [ ] Record the exact filenames/build and date for the two cases already checked; record any third case separately.
- [ ] In the cs4 reactor, record both feed connections, their component flows and temperatures, reaction basis/rate units, energy mode, pressure drop, geometry and any accessible axial profile. Distinguish Heated Feed at 600°C from the temperature after mixing with Quench Gas. Use both feeds in conversion and inlet-ratio calculations.
- [ ] Confirm 75% conversion was obtained by tuning volume. Record it as a calibration target, not an independent validation of 198.85 m³. Trace the original rate-law conditions, catalyst/volume basis and fitted data; a missing source is an open evidence item.
- [ ] Record Turton's 14.2 m × 2.3 m vessel and 10 m catalyst bed separately. Do not interchange vessel, bed and catalyst volume. For a future segmented case, identify whether blocks represent one vessel or multiple physical vessels before costing them.
- [ ] In T-101, record stage-count convention (including condenser/reboiler), feed-stage numbering, pressure locations and any efficiency settings. Turton specifies 42 sieve trays; that is not automatically 42 equilibrium stages. Keep a sourced explanation or explicitly assessed alternatives.
- [ ] Record the actual condenser specification, vent/product component losses, and reflux-ratio definition. Treat the 112°C feasibility argument above as an untested hypothesis; do not force a match to that number by silently altering other specifications.
- [ ] Confirm each added completion outlet and document where it would physically go if it carried flow. Later domain tests must monitor these outlets, with material, product-loss and emissions accounting if they become significant.
- [ ] For cs5, record S11 phase/component split, S13 composition basis and temperature, fixed conversions, and current property method. Keep dilution sensitivity separate from validation of an industrial absorber or formalin chemistry.
- [ ] Record contradictions and unavailable readbacks. A blank entry means unassessed, not zero or approved. GUI observations establish simulator state; source applicability and physical validation require separate evidence.

After these observations, compare alternative models under a predeclared protocol on separate working copies: first fixed feeds/size/pressure conditions, then equal-performance sizing; inspect peak temperature, conversion, duties, relevant losses and physical asset cost. The plan does not ask the user to manually optimize by trial and error. Policy budgets, meaningful agreement/materiality criteria and permitted narrower claims are explicit inputs before testing, not values adjusted to make results pass.

Keep the numerical oracle even if a model alternative becomes the engineering search base. Resolve the illustrative search bounds separately: 600°C is on the displayed lower bound, 0.99 recovery on the upper bound and the oracle's 38°C E-102 outlet below the displayed 40°C utility limit. Record whether the physical/utility basis or the search base must change; do not broaden bounds silently.
