# A-S2 hand check: two equipment classes priced by hand and by the code

Brief A-S2, step 1. Two classes of the screening CapEx, priced by hand from Turton et al. (2012), *Analysis, Synthesis, and Design of Chemical Processes*, 4th ed., and by `sketch2sim/optim/screening_sizing.py` on the same invented readings. The readings are round stand-in numbers; none comes from run 6, probe 16 or any test case. The code test is `tests/optim/test_screening_sizing.py::test_hand_check_*` (tolerance 0.5 %).

The Turton e-book has no printed page numbers (HYSYS facts section 17), so its pages are PDF pages of `docs/optimization/Turton's Fourth Edition.pdf`. Towler and Sinnott (2008), *Chemical Engineering Design*, is cited by its printed page. Each Turton row used here was read on the page image on 1 Dec 2026 and agrees with the workbook row the code reads (no disagreement, so nothing to ask).

## Common inputs

| quantity | value | source |
|---|---|---|
| CEPCI of the Table A.1 curves | 397 | Turton, Appendix A.1 (PDF p. 988): the May to September 2001 average; workbook `correlations.cepci` |
| CEPCI target | 800.2 | workbook `economics.cepci_target` (May 2024) |
| index ratio | 800.2 / 397 = 2.015617 | arithmetic |
| total module factor | 1.18 (15 % contingency + 3 % fee) | Turton, section 7.3.7, Eq. 7.15 (PDF p. 233); workbook `economics.contingency_fee_factor` |
| purchased cost | log10 Cp0 = K1 + K2 log10 A + K3 (log10 A)^2 | Turton, Eq. A.1 and Table A.1 (PDF p. 988-991) |
| pressure factor | log10 F_P = C1 + C2 log10 P + C3 (log10 P)^2, P in barg | Turton, Eq. A.3 and Table A.2 (PDF p. 1006-1007) |
| bare module | C_BM = Cp0 (B1 + B2 F_M F_P) | Turton, Eq. A.4 and Table A.4 (PDF p. 1010) |

## Class 1: heat exchanger, fixed tube sheet, carbon steel (a cooler on cooling water)

Stand-in readings: duty 1000 kW; process stream cooled from 150 to 60 °C; cooling water from 30 to 40 °C (the workbook's `Cooling Water` row); highest port pressure 10 barg (1101.325 kPa absolute).

| step | hand value | source |
|---|---|---|
| terminal differences | 150 - 40 = 110 K; 60 - 30 = 30 K | counter-current |
| LMTD | (110 - 30) / ln(110 / 30) = 80 / 1.299283 = **61.5724 K** | |
| U (liquid-cooling water) | **500 W/m² K** | Towler and Sinnott, Table 12.1, p. 797: coolers, organic solvents / water, 250-750; the middle (screening DEFAULT) |
| F | 1 | utility exchanger, as the strict path (screening DEFAULT) |
| area | 1000 x 1000 / (500 x 1 x 61.5724) = **32.4821 m²** | inside the curve (10-1000 m²) |
| K1, K2, K3 | 4.3247, -0.3030, 0.1634 | Turton Table A.1, heat exchangers, fixed tube (PDF p. 990) |
| log10 A | 1.511644 | |
| log10 Cp0 | 4.3247 - 0.3030 x 1.511644 + 0.1634 x 1.511644² = 4.240052 | |
| Cp0 (2001, CEPCI 397) | **17,380.1 USD** | |
| Cp0 (CEPCI 800.2) | 17,380.1 x 2.015617 = **35,031.6 USD** | |
| C1, C2, C3 | 0.03881, -0.11272, 0.08183 (5 < P < 140 barg) | Turton Table A.2, fixed tube sheet etc., both shell and tube (PDF p. 1007) |
| F_P at 10 barg | 10^(0.03881 - 0.11272 + 0.08183) = 10^0.00792 = **1.018404** | |
| B1, B2 | 1.63, 1.66 | Turton Table A.4, fixed tube sheet, floating head, ... (PDF p. 1010) |
| F_M | 1.0 | Turton Table A.3 ID 1 (CS shell / CS tube) with Figure A.18 (PDF p. 1009-1010) |
| F_BM | 1.63 + 1.66 x 1.0 x 1.018404 = **3.320550** | Eq. A.4 |
| C_BM | 35,031.6 x 3.320550 = **116,324 USD** | |
| total module | 1.18 x 116,324 = **137,263 USD** | |

## Class 2: centrifugal pump, carbon steel

Stand-in readings: power read 10 kW (taken as the shaft power); highest port pressure 20 barg.

| step | hand value | source |
|---|---|---|
| K1, K2, K3 | 3.3892, 0.0536, 0.1538 | Turton Table A.1, pumps, centrifugal, shaft power 1-300 kW (PDF p. 991) |
| log10 Cp0 at 10 kW | 3.3892 + 0.0536 + 0.1538 = 3.5966 | |
| Cp0 (2001) | 10^3.5966 = **3,950.03 USD** | |
| Cp0 (CEPCI 800.2) | 3,950.03 x 2.015617 = **7,961.74 USD** | |
| C1, C2, C3 | -0.3935, 0.3957, -0.00226 (10 < P < 100 barg) | Turton Table A.2, pumps, centrifugal (PDF p. 1007) |
| log10 20 | 1.301030 | |
| log10 F_P | -0.3935 + 0.3957 x 1.301030 - 0.00226 x 1.301030² = 0.117492 | |
| F_P | **1.310666** | |
| B1, B2 | 1.89, 1.35 | Turton Table A.4, pumps, centrifugal (PDF p. 1010) |
| F_M | 1.55 | Turton Table A.3 ID 38 (carbon steel) with Figure A.18, chart read (PDF p. 1009-1010); the workbook's scoped pump row uses the same read |
| F_BM | 1.89 + 1.35 x 1.55 x 1.310666 = **4.632569** | Eq. A.4 |
| C_BM | 7,961.74 x 4.632569 = **36,883.3 USD** | |
| total module | 1.18 x 36,883.3 = **43,522.3 USD** | |

## Hand against code

| quantity | hand | code | difference |
|---|---|---|---|
| exchanger LMTD (K) | 61.5724 | 61.57242 | < 0.01 % |
| exchanger area (m²) | 32.4821 | 32.48207 | < 0.01 % |
| exchanger Cp0, 2001 (USD) | 17,380.1 | 17,380.08 | < 0.01 % |
| exchanger Cp0, CEPCI 800.2 (USD) | 35,031.6 | 35,031.59 | < 0.01 % |
| exchanger F_P | 1.018404 | 1.018404 | < 0.01 % |
| exchanger F_BM | 3.320550 | 3.320550 | < 0.01 % |
| exchanger C_BM (USD) | 116,324 | 116,324.2 | < 0.01 % |
| exchanger total module (USD) | 137,263 | 137,262.5 | < 0.01 % |
| pump Cp0, 2001 (USD) | 3,950.03 | 3,950.03 | < 0.01 % |
| pump Cp0, CEPCI 800.2 (USD) | 7,961.74 | 7,961.74 | < 0.01 % |
| pump F_P | 1.310666 | 1.310666 | < 0.01 % |
| pump F_BM | 4.632569 | 4.632569 | < 0.01 % |
| pump C_BM (USD) | 36,883.3 | 36,883.3 | < 0.01 % |
| pump total module (USD) | 43,522.3 | 43,522.3 | < 0.01 % |

All agree well inside the 0.5 % of the brief. The code takes the curves, CEPCI and contingency factor from the workbook (loaded through C0 in the test) and B1, B2, F_M and the Eq. A.3 constants from its DEFAULT class rows; the test also checks that the workbook rows are the ones used above.

## Accuracy label

"CapEx, study estimate". Turton Table 7.1 (PDF p. 203) names this a study (major equipment, factored) estimate: the major equipment is listed, roughly sized and costed from generalized charts. His section 7.1 (PDF p. 206) states that the preliminary and study estimates based on a PFD, which his text uses, are accurate in the range of +40 % to -25 %; Table 7.2 (PDF p. 204) files such an estimate under AACE class 4. The ledger keeps `capex_basis = "screening_estimate"`, and rows carry the flag "study estimate (screening, by equipment class)".
