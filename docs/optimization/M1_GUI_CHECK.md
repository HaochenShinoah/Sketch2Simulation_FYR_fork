# M1 afternoons: check sheet for the manual GUI check

**Note of 2026-11-26.** Haochen reported his check on 2026-11-15: "I just checked the two files. Everything basic
is okay, this is saying that everything is converged, properly connected, and most value are in accordance with
Turton." He named no file. Asked on 2026-11-26 which files he opened, he did not recall the names and confirmed
that the files he reviewed are those this sheet names (`probe11_cs4_oracle.hsc` for cs4; `probe12_cs5_drawn.hsc`
and `probe12_cs5_at_purity.hsc` for cs5). His decisions of 2026-11-26 are in the review record at the end of this
sheet; a citation such as "(W12)" names an item of the change list he approved that day,
`PROPOSED_CHANGES_v0.8.md`. Decision 15, which he approved the same evening after the check against Turton's full
text (plan section 9.7; cited as "decision 15 (1)" and so on), is recorded at the end of the review record. The text
between this note and that record is that of 2026-11-13, with dated pointers to the record, dated notes from the
check against Turton's full text and dated notes of 2026-11-27 on decision 15 added; the edits made to this sheet on
2026-11-15 are archived in `archive_v0.7_proposal/` and not adopted (W1).

The two "afternoons in the GUI" of M1 (plan section 8) were done through COM on 2026-11-13 by two scripts:
`tools/hysys_probes/hysys_cs4_oracle.py` (P11) and `tools/hysys_probes/hysys_cs5_absorber.py` (P12). The values
below are from their second runs (P11 `probe11_20261113_011736.jsonl`, P12 `probe12_20261113_012253.jsonl`), made
after a review of the first runs. This sheet lists what to open and what to look for. Each check has the value
the script recorded, so a mismatch is easy to spot. Open the cases in HYSYS V11 with File > Open.
**Do not save over them.** If you change anything, use File > Save As with a new name, because
`probe11_cs4_oracle.hsc` is D1's acceptance target.

*2026-11-27: since decision 15 (4) of 2026-11-26 (plan section 9.7), D1's acceptance target is a new oracle that
probe 14 is to build on a copy of `probe11_cs4_oracle.hsc`; this file is kept unchanged, as the record of the basis
of W12 and the evidence of the register's alternatives, so the rule above stands.*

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

*2026-11-26: S16 here is the fork's IR number for the purge. Turton's stream 16 is the fuel gas, 304.2 kmol/h: the
purge plus S17 and S19 (Table 1.5 and Figure 1.5, checked in the full text).*

**4. Reactor R-101 (a PFR in place of the fork's conversion reactor).**
- Adiabatic, with no energy stream.
- 198.85 m³ (D 3.7 m, L 18.49 m), ΔP 100 kPa.
- Toluene conversion 75.00 % per pass.
- Heated Feed and Quench Gas both enter at the inlet. Turton injects the quench at the side; a PFR cannot.
- Turton's Table 1.7 gives a 2.3 m × 14.2 m vessel (59.0 m³, derived) with a 10 m catalyst bed (41.5 m³ at the
  vessel diameter, derived). The oracle's reactor is 3.4 times the vessel and 4.8 times the bed: see choice (h).

  *2026-11-26: Turton's section 23.5.1 prints the 41.5 m³ for the catalytic reactor (checked in the full text).*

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

*2026-11-26: Turton's E-104 + E-105 is 9420 MJ/h, or 2617 kW (Table 1.7, checked in the full text); the 2616
above is the sum of the two rounded rows.*

**7. Modelling choices to judge** (say if any is wrong for the oracle):
- (a) H-101 is a plain heater. The fork built a dynamic fired heater, which never solves in steady state.
- (b) The quench enters at the PFR inlet.

  *2026-11-27: decided on 2026-11-26 by decision 15 (1) (plan section 9.7): in the optimization model R-101 is
  Turton's catalytic reactor of his Problem 13.11, two adiabatic beds (in HYSYS two PFRs with a mixer between them)
  with Quench Gas mixed in as a cold shot at the inlet of the second; this case keeps the inlet quench, as the
  evidence of the register's alternative of the reactor type.*
- (c) The letdown to V-103 is a vessel pressure drop of 2090 kPa on V-103, not a valve. The fork built no valve.

  *2026-11-27: decided on 2026-11-26 by decision 15 (6) (plan section 9.7): with V-103 at 2.8 bar (choice (g)) the
  vessel pressure drop becomes 2110 kPa, from 2390 to 280 kPa; the column feed then reaches T-101 at 250 kPa, about
  14 kPa below its feed stage, which the register records with the letdown.*
- (d) V-101 got a vapour outlet, *V-101 Vent*, which carries no flow. P11 logged the case without it: the drum's
  liquid and 17 more streams stayed unknown.
- (e) The condenser runs at 80 °C, a chosen value. Turton's 112 °C was not run, and a desk estimate rules it out:
  - it is benzene's bubble point at 2.5 bar (vapour pressure about 246–250 kPa);
  - an equilibrium partial condenser there would vent a large part of the overhead benzene, so recovery 0.99
    could not be met.

  80 °C is above the cooling-water limit (30 + 10 °C), but no rule fixes it. At 80 °C the vent carries
  0.35 kmol/h of benzene and the product 0.33 kmol/h of methane; at 69.7 °C (the vent-recovery 0.50 trial) they
  are 0.18 and 0.40. Whether D1's manifest carries 80 °C, with this reason, is a proposal for your approval.

  *2026-11-26: the decision on this proposal is in the review record at the end of this sheet (W14, W16.9).*
- (f) Turton's 42 trays are used as equilibrium stages.

  *2026-11-27: decided on 2026-11-26 by decision 15 (2) and (3) (plan section 9.7): the tray efficiency is 0.6,
  shipped unflagged, and T-101 has 25 stages with the feed at stage 12, which E2 costs as ceil(25 / 0.6) = 42 trays,
  Turton's count; this case keeps its 42 stages.*
- (g) V-103 runs at 3.0 bar, Turton's vessel pressure. Turton's S17 is at 2.8 bar.

  *2026-11-27: decided on 2026-11-26 by decision 15 (6) (plan section 9.7): V-103 runs at 2.8 bar: Turton's
  simulation input (Table 13.1) flashes it at 2.8 (no unit printed), and Table 1.5 gives S17 at 2.8 bar; 3.0 bar,
  this case's value, is the register's alternative.*
- (h) R-101 is 198.85 m³, against Turton's 59.0 m³ vessel. There are two likely causes (not tested):
  - Luyben's rate law is homogeneous: it is written per unit of reactor volume, not for Turton's catalyst bed;
    *2026-11-26: Turton's catalytic law (his Problem 13.11) is written per m³ of reactor too; what differs is the
    kinetics (facts file section 17.5, finding 4).*
  - the quench mixed at the inlet lowers the inlet temperature below 600 °C, and with it the rate.

  CapEx costs this volume. Should the oracle keep the inlet quench, or use two PFRs in series with the quench
  between them?

  *2026-11-26: the answer to this question is in the review record at the end of this sheet (W12, W14).*

  *2026-11-27: decided on 2026-11-26 by decision 15 (1) and (4) (plan section 9.7): R-101 of the optimization model
  is two PFRs in series with the quench between them, Turton's two catalytic beds of Problem 13.11 with his
  catalytic law, each bed sized so that its exit reaches 655 °C (41.0 m³ in all by a desk calculation, against his
  41.5 m³ bed); this case is kept unchanged, and D1's acceptance target is a new oracle that probe 14 is to build at
  the decided basis.*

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

  HYSYS V11 has no hydration chemistry (no methylene glycol or hemiformal components in its library, from the
  research of 2026-11-12, not from P12), so purity and loss figures are indicative only. Too much volatility
  understates capture, so the capture result is on the safe side.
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

  *2026-11-26: the answer to this question is in the review record at the end of this sheet (W15, W16.8).*
- (f) **Flammability.** The drawn reactor feed is 24.7 mol% methanol, or 29.6 % on a steam-free basis. That lies
  inside methanol's flammable range in air (about 6–36 mol%, per the research notes; the effect of the steam was
  not evaluated). This is a design-basis point, not part of this test.

## What to send back

For each case, say whether it is OK. Name anything that looks wrong: a value, a spec, a modelling choice above.
For cs4, also say whether choices (a)–(h) are acceptable for the acceptance target, and answer the question in (h).
For cs5, answer the question in 4(e).

## Review record: the check of 2026-11-15 and the decisions of 2026-11-26

Haochen's report of 2026-11-15 is quoted in the note at the top. With it he asked two questions about the
modelling choices of part 7: whether a Python or MATLAB kinetic model should run beside or in place of HYSYS, and
how far the multi-agent system may decide such choices, in particular when a result disagrees with a handbook.
The review of 2026-11-25 and 26 led to the change list `PROPOSED_CHANGES_v0.8.md` (items W1 to W17), which
Haochen approved on 2026-11-26 and which plan v0.8 applies (plan section 9.5 records the items, and section 7.6
holds the rules). W10 answers the first question: a Python reactor module beside HYSYS and never in its place. It
is a module, not an agent, and it never gives a metric, a bound, an optimum, or a judgement on whether a law fits
the equipment. W2 and W3 answer the second: the class of a choice says who decides; a gap to a reference case is
recorded, with an explanation or the label `unexplained`, and no value of class `uncertain_physics` is changed to
close it. This record gives what the list decides for the two cases of this sheet.

**No HYSYS run was made in the review.** The values above are those the probes recorded on 2026-11-13. Where this
record adds a calculated number, it is a desk calculation (`desk_checks_2026-11-26/`) and is marked as such. Book
pages read as Google Books snippets are marked "read as snippets"; Haochen confirms them on the page (for Turton,
the pages were checked in the full text of the 4th edition on 2026-11-26: see below).

**cs4: choices (a) to (h).** Part 7 is the first version of the cs4 register of modelling choices,
`modelling_register.json` (W5; its schema is `MANIFEST_SCHEMAS.md` section 13). A modelling choice belongs to one
of four classes, and the class says who decides (rule 8, W2). Three of them occur here:
- `representation`: another block for the same equipment. Code decides, only from the closed list of
  substitutions of D0 (case completion), each with an invariant that code checks at the base case (W6).
- `uncertain_physics`: a rate law and its constants, the property package, a tray efficiency. It is a sourced
  value: never chosen, tuned or varied to improve an objective or to close a gap with a reference, and never a
  search variable.
- `design_alternative`: a declared variable of the search, or the user, decides.

| choice, as the saved case shows it | class | decided on 2026-11-26 | item |
|---|---|---|---|
| (a) H-101 is a plain heater, in place of a fired heater | `representation` | Kept. Invariant: the duty is the furnace's; fuel, efficiency, furnace cost and emissions are E2's (the metrics engine's). | W14 |
| (b) *Quench Gas* enters R-101 at the inlet, with *Heated Feed* | `representation` | Kept. Turton's own reactor analysis uses the mixed inlet, 588 °C (section 23.5.1; his simulation of section 13.5 mixes the streams too; checked in the full text). The register records that a quench inside the reactor would need 12 to 28 % less volume (desk calculation; see (h) below). *2026-11-27: superseded by decision 15 (1): two beds, with the quench at the inlet of the second (at the end of this record).* | W14, W12; decision 15 (1) |
| (c) the letdown to V-103 is a vessel pressure drop of 2090 kPa, not a valve | `representation` | Kept. Invariant: adiabatic, no work. *2026-11-27: decision 15 (6) makes the drop 2110 kPa, from 2390 to 280 kPa (at the end of this record).* | W14; decision 15 (6) |
| (d) V-101 has the vapour outlet *V-101 Vent*, which carries no flow | `representation` | Kept. D0 adds the missing outlet of a vessel built with only its drawn outlet and records it in the completion block (`add_outlets`); the preflight no longer stops on it. Invariant: no flow, at the base case; the flow is read on every evaluated point and reported as a measurable slack, never as a hidden failure (the type, the tolerance and the scale of that slack are fixed with the constraint catalogue at M1). | W14, W16.1 |
| (e) the condenser of T-101 runs at 80 °C | `design_alternative` | Kept as the base value. The proposal of item (e) is approved: D1's cs4 manifest carries 80 °C with its reason. Desk calculation (an estimate): with 80 °C fixed, the column-pressure variable is feasible only between about 170 and 340 kPa. Whether the temperature becomes a variable or follows the pressure is settled with the cs4 variables at M2. | W14, W16.9 |
| (f) T-101 has 42 stages, for Turton's 42 trays | `uncertain_physics` | A tray efficiency is a workbook constant, never a search variable: `sizing.tray_efficiency_distillation`, 0.7, shipped flagged (rule 4 of Turton's Table 11.14 gives 60 to 90 % for distillation, checked in the full text; for T-101 he assumes 0.6 in Problem 13.7 and Example 11.2, so 0.7 is not yet confirmed for cs4: facts file section 17.5). E2 costs real trays, `ceil(N / efficiency)` with N the stage count of the tray section. Turton's 42 sieve trays are about 25 to 29 theoretical stages at 0.6 to 0.7; the oracle's 42 stages are costed as 60 trays and a column about 40 m high at 0.7, against Turton's 29 m (desk calculation). Probe 13 ran on 2026-11-26 (W17; facts file section 16): at 29 stages L/D is 1.44 and the reboiler duty within 2 % of Turton's, and, by W13's rule, 29 stages at 0.7 are costed as 42 trays. On these results Haochen decided on 2026-11-26 that T-101 is re-based at 25 to 29 stages (open point 3). *2026-11-27: decision 15 (2) and (3) set the efficiency at 0.6, shipped unflagged, and the count at 25 (at the end of this record).* | W13; decision 15 (2), (3) |
| (g) V-103 runs at 3.0 bar; Turton's S17 is at 2.8 bar | none | No conflict: Turton's Table 1.7 gives the vessel value and Table 1.5 the stream value (his simulation flashes V-103 at 2.8 bar: facts file section 17.5, finding 3). *2026-11-27: superseded by decision 15 (6): V-103 runs at 2.8 bar, and 3.0 bar is the register's alternative (at the end of this record).* | W14; decision 15 (6) |
| (h) R-101 is 198.85 m³; Turton's vessel is 59.0 m³ | `uncertain_physics` (the rate law) | The oracle is kept, with the inlet quench of (b). In the optimization model R-101 is a non-catalytic adiabatic plug-flow reactor, Turton's own alternative at his stream conditions. The answer and the numbers follow this table. *2026-11-27: superseded by decision 15 (1) and (4) (at the end of this record).* | W12; decision 15 (1), (4) |

No decision of 2026-11-26 changes the saved case: the oracle is kept (W12, point 1); the review made no HYSYS
run, and probe 13 worked on copies and left the oracle unchanged. Decision 15 (4) keeps it unchanged too: probe 14
is to build the new oracle on a copy. (2026-11-27: probe 14 worked on a copy, and the oracle's sha256 was the same
before and after its run; the run stopped in its part 2, before it built the new oracle: facts file section 18.)

**(h): the answer, and what the reactor now is (W12; decided on 2026-11-26).** *2026-11-27: superseded for the
optimization model and for D1's target by decision 15 (1) and (4), at the end of this record; this part stays as the
record of W12.*
- **The question of item (h): keep the inlet quench (W14, choice (b)).** Turton's own reactor analysis (his
  section 23.5.1; checked in the full text) uses the mixed inlet, 588 °C, and the oracle is kept. Two PFRs in
  series are not acceptance work. The register records what a quench inside the reactor would change (the third
  number below).
- **What the reactor now is (W12, point 1).** In the optimization model R-101 is a non-catalytic adiabatic
  plug-flow reactor, Turton's own alternative of section 23.5.1 at his stream conditions (he judges the
  replacement unattractive for the existing plant). Its volume and cost are results of that model and not those
  of Turton's R-101; the report says so (W3, W11). The bases not taken are listed in W12, point 4. Its rate
  constants are Luyben's 2002 set, not the law of Turton's Table 23.1 (the kinetics record below).
- **The three numbers that matter.** They are desk calculations, except 198.85 m³ itself, which probe 11 recorded.
  - **198.85 m³** is the oracle's volume for 75 % conversion (part 4). In the desk calculations the coded law
    needs 198.8 to 203 m³ at Turton's streams.
  - **176 m³** is what the law of Turton's Table 23.1 (checked in the full text) needs at the same streams (desk
    calculation; Turton's section 23.5.1 reports 257 m³ for it, which the desk does not reproduce: facts file
    section 17.4).
  - **12 to 28 % less volume** is what a quench inside the reactor, at 25 to 75 % of its volume, would need (desk
    calculation; with no quench in the reactor, 34 % less). The quench position therefore explains at most a
    factor 1.5 of the gap to Turton's vessel.
- **The rate law (W12).** The wording of 2026-11-13, "homogeneous", stands, now with its sources (the facts file,
  section 15, gives them in full). The coded constants are those of Luyben's 2002 HYSYS model; that book states
  that the reactor has no catalyst and that its pre-exponential factors were varied until the outlet flows were
  close to Douglas's (section 13.2.2; read as snippets). The rate form of part 2, first order in toluene and half
  order in hydrogen, is that of the homogeneous reaction (Silsby and Sawyer 1956, abstract; Tsuchiya et al. 1959
  and Matsui et al. 1959, read in full). Turton's R-101 is a catalyst packed bed (4th edition, Table 1.7,
  checked in the full text).
- **The kinetics record of cs4 (W12, point 2; W4).** `regime` is `homogeneous_gas`, `rate_basis` is
  `reactor_volume` and `catalyst` is `false`; the `nominal` set is Luyben 2002, with the role
  `simulator_calibrated`. The alternatives are Luyben, Tyreus and Luyben 1999 (`converted` from Zimmerman and
  York; volume × 1.27, desk calculation) and Turton Table 23.1 (volume × 0.88 at the base case, desk calculation).
  The base case lies outside the range in which the lineage of the nominal set was measured: it descends, through
  the constants of 1999, from Zimmerman and York's law, measured at 700 to 950 °C and 1 atm (title and abstracts;
  the paper itself was not opened; the temperature range is also in Turton's Table 23.1, which credits them),
  while R-101 runs from 588.5 °C at the mixed inlet (desk calculation) to 653.9 °C at the outlet, at 2500 to
  2400 kPa (probe 11). Haochen accepted this on 2026-11-26 on the basis of point 1, and confirmed it the same day
  when it was put to him as a question of its own; the register records it (W6).
- **What opposes conversion (W12, point 3).** The model has one reaction, as Turton's Table 6.6 has (no side
  reactions), and makes it irreversible (Table 6.6 gives an equilibrium constant; checked in the full text). In
  the model only the reactor's cost and the effluent temperature limit oppose conversion. By a desk estimate a
  search inside the bounds of the schemas example moves away from the handbook point (75 % conversion) until the
  effluent reaches the 700 °C limit, where it ends at 96 to 99 % conversion and 100 to 130 m³. The report states
  this with the bound's source (W8).

**cs5: points 4(a) to 4(f).** cs5 is a fixed-recipe case (W15; decided on 2026-11-26). This is reviewed at M3,
where cs5 first gets a base case.
- 4(a), S13 temperature and E-103 duty: stays as the sheet says.
- 4(b), formaldehyde volatility: the text stays. The limits of the property package (NRTL makes formaldehyde 1.4
  to 6.6 times too volatile against Ullmann's data; no hydration chemistry) are register entries, and the report
  prints them first (W15; W4, W11).
- 4(c), methanol in the product: stays as the sheet says.
- 4(d), the other handles: the spans stay. The reactor has fixed conversions taken from the drawing, and the
  absorber captures all the formaldehyde at every point the probe logged (53 points). Their variables therefore
  either cost nothing or change nothing: by W8 they are not searched, and the report says so (W15).
- 4(e), S1 as a variable: answered. The feed water S1 is held at its drawn value (W15, W16.8).
- 4(f), flammability: stays as the sheet says, a design-basis point and not part of this test.

Also approved for cs5, with the ten proposals of 2026-11-13 (W16): the absorber water S12 is written per unit of
methanol feed, and C1.1 converts a grade in wt% to a mole fraction before it fills `run.purity_min` (W16.8); the
outlet *Liquid from reactor* of part 1 is one that D0 adds, under the no-flow invariant of cs4's choice (d)
(W16.1).

**Answered by Haochen on 2026-11-26, after the approval** (plan section 9.5, his answers of that day).
- **The files** (open point 1 of the change list): he did not recall the names, and confirmed that the files he
  reviewed are those this sheet names. With W12 to W16 this closes the plan's open item on his manual check.
- **T-101** (open point 3): re-based at 25 to 29 stages, on the results of probe 13 below (W13). The count within
  that range is fixed when the acceptance manifest of cs4 is written at M1 (2026-11-27: decision 15 (3) of the same
  evening fixed it at 25 for that manifest; at the end of this record).
- **The three renderings** of plan section 9.5 (a candidate that is not searched is held at its manifest value; a
  column takes its efficiency row by unit type; on a re-run the register's stored decisions are merged by entry
  id) and **the acceptance of W12, point 2** (the kinetics record above): confirmed (2026-11-27: the acceptance that
  decision 15 (1) needs replaces it; at the end of this record).

**Checked on 2026-11-26 in the full text of Turton's 4th edition** (open point 10; facts file section 17).
- The page ranges of open point 10, pp. 151–156 (section 6.4.1, Table 6.6), pp. 800–804 (section 23.5.1, Table
  23.1) and pp. 414–416 (section 13.5), are confirmed by the book's index. Sections 6.4.1 and 23.5.1, Tables 1.5,
  1.7, 6.6 and 23.1 and Figure 1.5 say what this sheet cites. Two corrections are of substance: Table 6.6 gives an
  equilibrium constant and no rate constants, and section 23.5.1 reports 257 m³ for the law of Table 23.1, where
  the desk calculation gets 176 m³. Smaller ones are made in place: as dated notes in parts 3 to 7, and in the text
  of this record.
- Turton's own simulation of T-101 (section 13.5, Table 13.1) is a shortcut column with no stage count; for T-101
  he assumes an efficiency of 0.6 (Problem 13.7, Example 11.2). The efficiency ranges are rule 4 of Table 11.14.
  (2026-11-27: decision 15 (2) takes 0.6; at the end of this record.)
- For Haochen (facts file section 17.5): Turton's results of chapter 1 are SRK, the oracle's Peng-Robinson; his
  simulation flashes V-103 at 2.8 bar; his Problem 13.11 gives a catalytic law for R-101 (148.1 kJ/mol, two beds,
  at most 655 °C).
  (2026-11-27: decided the same evening by decision 15 (1), (5) and (6); at the end of this record.)

**Still open for Haochen** (the open points of the change list that concern this sheet).
- **cs4, settled with the cs4 variables at M2** (open points 2, 4 and 5):
  - whether per-pass conversion gets a sourced upper limit, whether the effluent limit is the 660 °C Turton's
    Table 1.7 lists for R-101 or the 700 °C of the thermal-process literature, and the bounds of the reactor
    volume (W12; 2026-11-27: of these, the effluent limit is settled by decision 15 (1), 655 °C at the exit of each
    bed, and the volume bounds are now those of the two bed volumes; at the end of this record);
  - where the hydrogen-to-aromatics ratio is read, and whether its limit stays hard: the oracle has 4.840 on
    *Heated Feed* and 4.992 with the quench gas (desk calculation from the recorded streams), against the hard
    minimum 5 of the schemas example; Turton's own streams give 4.851 and 5.004;
  - a separate search base or changed bounds: the oracle lies on two bounds of the schemas example and outside a
    third (heater outlet 600 °C, recovery 0.99, E-102 outlet 38 °C against a 40 °C bound).

**Probe 13 ran on 2026-11-26** (W17; verified: the facts file, section 16). It worked on copies of the oracle,
run through COM; the oracle file itself was not opened and is unchanged (same sha256 before and after).
- R-101's segment count: the write of `NumberOfSegments` with the solver running is accepted. At the oracle's
  volume, with both recycles closed, 40 segments give 0.7466 and 80 give 0.7442 (predicted by desk calculation:
  about 0.746 and 0.744); back at 20, 0.7499, which is 0.00012 from the oracle's 0.7500 and inside the
  repeatability of 1.87e-4 that probe 11 recorded at the oracle's inputs. The volume for 75 % is 200.12 m³ at
  40 segments and 201.00 m³ at 80, against 198.85 m³ at 20. The oracle keeps 20 segments (W2).
- T-101 with the oracle's three specifications converged at every stage count, each in about 0.5 s. HYSYS moved the
  feed itself, in proportion (stage 20 to 14, 13 and 12):

| stages (feed stage) | L/D | condenser, kW | reboiler, kW |
|---|---|---|---|
| 42 (20), the oracle | 1.186 | 2147 | 2211 |
| 29 (14) | 1.442 | 2398 | 2463 |
| 27 (13) | 1.530 | 2485 | 2550 |
| 25 (12) | 1.650 | 2603 | 2668 |
| Turton, 42 sieve trays (Table 1.7; L/D from Example 11.2(e) and his streams 12 and 15) | 1.75 | 2315 | 2513 |

Fewer stages close much of the reflux gap of part 5 (45 % of it at 29 stages, 82 % at 25); how the rest divides
with the subcooled reflux was not measured. At 27 to 29 stages the reboiler duty is within 2 %
of Turton's, and by W13's rule (arithmetic, not a run) 29 stages at the shipped tray efficiency of 0.7 are costed as
ceil(29 / 0.7) = 42 trays, Turton's number. On these results Haochen decided on 2026-11-26 that T-101 is
re-based at 25 to 29 stages (open point 3; above); decision 15 (3) then fixed the count at 25, and decision 15 (2)
the efficiency at 0.6 (below).

**Decided by Haochen on 2026-11-26, after the book check** (decision 15; plan section 9.7). On the findings of the
check (facts file section 17.5) a brief put seven recommendations to him that day, each with its reasons and its
cost, and he approved all seven the same evening ("I approve 1-7"): points 1 to 6 are decision 15, the basis of cs4;
point 7, decision 16, is the start check of `HysysSession` and does not concern this sheet. No HYSYS run was made
for them: the numbers below that no probe recorded are desk calculations
(`desk_checks_2026-11-26/turton_4th_edition_check/`) or facts of the book, checked in the full text, and nothing of
decision 15 is verified until probe 14 runs (2026-11-27: probe 14 ran and stopped in its part 2; only its part 0 is
verified, SRK read back on a new package and the catalytic law solved on both bases in a standalone PFR: facts file
section 18). For the choices of part 7:
- **(b) and (h), the reactor (decision 15 (1)).** In the optimization model R-101 is Turton's catalytic reactor of
  his Problem 13.11: two adiabatic packed beds, *Quench Gas* mixed in as a cold shot at the inlet of the second,
  each bed sized so that its exit reaches 655 °C; the per-pass conversion is a result, compared with Turton's 75 %
  as a reference gap. In HYSYS the beds are two kinetic PFRs with no energy stream and a mixer between them, a
  substitution of D0's closed list with its invariant, each of 20 segments, 2.3 m in diameter and with 50 kPa of
  pressure drop. The law is that of Problem 13.11 (148.1 kJ/mol, per m³ of reactor), the only set of the kinetics
  record of cs4, `turton_problem_13_11`, whose role and fitted range are `unknown`: C3.1 raises `basis_unknown` on
  it, and Haochen's acceptance is read from his approval of point 1 (W6) and confirmed by him on 2026-11-27 as a
  question of its own. By desk calculation the two beds need 41.0 m³ (29.8 and 11.2 m³; 76.3 % overall), against the
  41.5 m³ catalyst bed of Table 1.7. The model of W12 (one PFR without catalyst, the inlet quench of this case,
  Luyben's 2002 law) stays as the register's alternative of the reactor type, with this case as its evidence. The
  effluent limit is settled: 655 °C at the exit of each bed. At M2 the two bed volumes take the place of the reactor
  volume, and the quench split becomes a candidate.
- **(c) and (g), V-103 (decision 15 (6)).** V-103 runs at 2.8 bar: Turton's simulation input (Table 13.1) flashes it
  at 2.8 (no unit printed), and Table 1.5 gives its flash gas S17 at 2.8 bar. The letdown becomes a vessel pressure
  drop of 2110 kPa (2390 to 280 kPa); the column feed then reaches T-101 at 250 kPa, about 14 kPa below its feed
  stage, which the register records with the letdown. W14 (g) is superseded on this point: 3.0 bar is this case's
  value and the register's alternative.
- **(f), T-101 (decision 15 (2) and (3)).** The tray efficiency is 0.6, shipped unflagged (Turton's Problem 13.7,
  Example 11.2(e) and section 21.3.2, checked in the full text), and T-101 has 25 stages with the feed at stage 12,
  which E2 costs as ceil(25 / 0.6) = 42 trays, Turton's count. At 25 stages probe 13 measured L/D 1.650, the
  condenser at 2603 kW and the reboiler at 2668 kW (table above), against Turton's 1.75, 2315 and 2513 kW: reference
  gaps of the register.
- **The property package (decision 15 (5)).** SRK: Turton's section 13.5 states that the results of chapter 1 were
  computed with SRK (checked in the full text). Peng-Robinson, this case's package, is the register's alternative;
  D0 sets the package that the design basis names.
- **D1's match (decision 15 (4)).** D1's acceptance target is a new oracle that probe 14 is to build on a copy of
  this case at the decided basis (the two catalytic beds, T-101 at 25 stages with the feed at stage 12, SRK, V-103
  at 2.8 bar), with both recycles closed and its repeatability measured; D1 matches it within that repeatability
  (W16.7). This case is kept unchanged, as the record of the basis of W12 and the evidence of the register's
  alternatives; a second regression, D1 rebuilt at the old basis against this case, is optional. Probe 14 is a HYSYS
  run, and its plan is put to Haochen before it runs; he may look at its case in the GUI, as he did on 2026-11-15,
  and D1 does not need it.
