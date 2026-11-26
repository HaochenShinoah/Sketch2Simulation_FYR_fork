"""Run 12: order of magnitude of the cs4 objectives at the oracle, to judge the 5 % / 30 % thresholds of B5.

Duties and flows: probe11_cs4_oracle.json. Natural gas 3.72 USD/GJ (HHV), electricity 0.0813 USD/kWh, steam and
cooling-water formula constants, furnace 0.85 and boiler 0.80 efficiencies, 8000 h/y, CEPCI 800.2: the shipped workbook.
ASSUMED by me (the workbook has no value): toluene 0.90 USD/kg, hydrogen 1.50 USD/kg; steam latent heats 1700
(HP) and 2000 (MP) kJ/kg; NCV/HHV of natural gas 0.90; purge gas credited at the fuel price on its lower heating value.
Emission factor 56.1 kg CO2/GJ (NCV) from plan section 7.3; grid 0.348 kg/kWh.
"""
import json
d = json.load(open(r"C:\work\Sketch2Simulation_FYR_fork\tools\hysys_probes\results\probe11_cs4_oracle.json"))
q = d["snapshot"]["duties_kW"]; s = d["snapshot"]["streams"]
H = 8000.0
ng = 3.72            # USD/GJ HHV
cepci = 800.2
# raw materials
tol = s["Toluene"]["F_kgmole_h"] * 92.14
h2s = s["Hydrogen"]["flows_kgmole_h"]
h2 = h2s["Hydrogen"] * 2.016 + h2s["Methane"] * 16.043
def opex(p_tol, p_h2):
    raw = (tol * p_tol + h2 * p_h2) * H / 1e6
    # purge credit: S16 + Flash Gas + Drum Gas, lower heating values MJ/kmol
    lhv = {"Hydrogen": 241.8, "Methane": 802.3, "Benzene": 3169.0, "Toluene": 3772.0}
    gj = sum(sum(s[n]["flows_kgmole_h"][c] * lhv[c] for c in lhv) for n in ("S16", "Flash Gas", "Drum Gas")) / 1000.0
    credit = gj / 0.90 * ng * H / 1e6
    fuel = q["Q-H-101"] * 3.6e-3 / 0.85 / 0.90 * ng * H / 1e6
    ms = q["Q-E-101"] / 1700.0 + q["Q-Reboiler"] / 2000.0        # kg/s steam capacity
    def steam_price(p_barg):   # USD/kg, Ulrich-Vasudevan with the workbook constants
        return 2.7e-5 * ms ** -0.9 * cepci + 0.0034 * p_barg ** 0.05 * ng
    hp = q["Q-E-101"] / 1700.0 * 3600 * steam_price(41) * H / 1e6
    mp = q["Q-Reboiler"] / 2000.0 * 3600 * steam_price(10) * H / 1e6
    cw_kW = q["Q-E-102"] + q["Q-Condenser"] + q["Q-E-103"] * 0 + q["Q-E-105"]
    qv = cw_kW / (4.18 * 10 * 1000)                               # m3/s
    cw_price = (0.0001 + 3e-5 / qv) * cepci + 0.003 * ng          # USD/m3
    cw = qv * 3600 * cw_price * H / 1e6
    el = (q["Q-P-101AB"] + q["Q-C-101AB"]) * 0.0813 * H / 1e6
    util = fuel + hp + mp + cw + el
    return raw, credit, util, dict(fuel=fuel, hp=hp, mp=mp, cw=cw, el=el)
for pt, ph in ((0.90, 1.50), (0.45, 0.75)):
    raw, credit, util, parts = opex(pt, ph)
    tot = raw + util - credit
    print("toluene %.2f USD/kg, hydrogen %.2f USD/kg: raw materials %.1f MUSD/y, purge credit %.1f, utilities %.2f (%s) -> OpEx %.1f MUSD/y; utilities = %.1f %% of OpEx; 5 %% of OpEx = %.2f MUSD/y = %.0f %% of all utilities" % (
        pt, ph, raw, credit, util, ", ".join("%s %.2f" % kv for kv in parts.items()), tot, 100 * util / tot, 0.05 * tot, 100 * 0.05 * tot / util))
# what a 1-point loss of toluene selectivity is worth
print("1 %% of the toluene feed at 0.90 USD/kg = %.2f MUSD/y" % (0.01 * tol * 0.90 * H / 1e6))
# CO2e shares (scope 1 + 2), kg/h
fired = q["Q-H-101"] * 3.6e-3 / 0.85 * 56.1
steam = (q["Q-E-101"] + q["Q-Reboiler"]) * 3.6e-3 / 0.80 * 56.1
grid = (q["Q-P-101AB"] + q["Q-C-101AB"]) * 0.348
tot = fired + steam + grid
print("CO2e at the oracle: fired %.0f, steam %.0f (reboiler part %.0f), grid %.0f kg/h -> reboiler share %.0f %%, H-101 share %.0f %%" % (
    fired, steam, q["Q-Reboiler"] * 3.6e-3 / 0.80 * 56.1, grid, 100 * q["Q-Reboiler"] * 3.6e-3 / 0.80 * 56.1 / tot, 100 * fired / tot))
