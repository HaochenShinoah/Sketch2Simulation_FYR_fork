"""Variants of the desk calculation of Turton's section 23.5.1, one change at a time from the base case.

Base: Table 1.5 streams 6 (600 C) and 7 (41 C) mixed adiabatically (588.46 C); P 25 -> 24 bar linear in the volume;
conversion 0.75 of the toluene fed; ideal gas, concentrations at the local T and P; heat-capacity polynomials and heats
of formation of turton_table231.py; irreversible; rate per litre of reactor; c in mol/L; H2 order 0.5.
For each variant: V at the low inlet, V at the 750 C inlet, outlet temperatures; compared with the book's 257 m3
(text and Figure 23.5), 221 m3 (= 7800 ft3, printed beside it), about 5 m3 and 814 C (text; 813 C in Figure 23.4(b)).
"""
import sys, math, json
sys.path.insert(0, r"<review-scratch>/turton/work/desk")
import hda_pfr_variants as M
from hda_pfr_variants import BASE, mix_T, pfr_volume, R

FT3 = 0.3048 ** 3
M.BASE["nsteps"] = 800          # check_base.py: 500, 2000 and 8000 steps give the same volume to 1e-4 m3
TMIX = mix_T(BASE)
T750 = 1023.15


def run(name, group, desc, cfg=None, Tlow=None, T750_=T750, feed_override=None):
    cfg = dict(cfg or {})
    if feed_override is not None:
        saved = M.TAB15.copy()
        M.TAB15.clear(); M.TAB15.update(feed_override)
    try:
        tl = TMIX if Tlow is None else Tlow
        V1, To1 = pfr_volume(tl, cfg)
        V2, To2 = pfr_volume(T750_, cfg)
    finally:
        if feed_override is not None:
            M.TAB15.clear(); M.TAB15.update(saved)
    m257 = abs(V1 - 257.0) <= 0.03 * 257.0
    m221 = abs(V1 - 7800 * FT3) <= 0.03 * 7800 * FT3
    m5 = 4.5 <= V2 < 5.5
    mT = 812.5 <= To2 - 273.15 <= 815.0
    return dict(name=name, group=group, desc=desc, Tin_low_C=tl - 273.15, V_low=V1, Tout_low_C=To1 - 273.15,
                V_750=V2, Tout_750_C=To2 - 273.15, m257=m257, m221=m221, m5=m5, mT=mT,
                matches_book=(m257 or m221) and m5 and mT)


def bisect(fun, lo, hi, n=60):
    flo = fun(lo)
    for _ in range(n):
        mid = 0.5 * (lo + hi)
        fm = fun(mid)
        if (fm > 0) == (flo > 0):
            lo, flo = mid, fm
        else:
            hi = mid
    return 0.5 * (lo + hi)


rows = []
add = rows.append
add(run("base", "base", "Table 1.5 streams mixed (588.5 C), 25 -> 24 bar, X 0.75, local T and P, Cp polynomials"))
# inlet temperature
add(run("T588", "inlet temperature", "inlet 588.0 C (the text of 23.5.1)", Tlow=588.0 + 273.15))
add(run("T585", "inlet temperature", "inlet 585.0 C (title of Figure 23.5)", Tlow=585.0 + 273.15))
add(run("T600", "inlet temperature", "inlet 600.0 C, mixed composition (no cooling by the quench)", Tlow=600.0 + 273.15))
S6only = dict(M.S6)
add(run("T600_s6", "inlet temperature", "stream 6 alone at 600 C (quench not fed)", Tlow=600.0 + 273.15, feed_override=S6only))
add(run("T7_40.8", "inlet temperature", "stream 7 at 40.8 C (Figure 23.4): mixed %.2f C" % (mix_T(BASE, T7=313.95) - 273.15),
        Tlow=mix_T(BASE, T7=313.95)))
# pressure
add(run("P25", "pressure", "25 bar, no pressure drop", {"dP": 0.0}))
add(run("P24", "pressure", "24 bar, no pressure drop", {"Pin": 2400.0, "dP": 0.0}))
add(run("P25.5_24", "pressure", "25.5 -> 24 bar (stream 7's pressure at the inlet)", {"Pin": 2550.0, "dP": 150.0}))
add(run("Pgauge", "pressure", "25 and 24 bar read as gauge (absolute 26.01 -> 25.01 bar)", {"Pin": 2601.325, "dP": 100.0}))
# composition
add(run("F6b", "composition", "Figure 23.4(a) stream 6b: H2 760.6, CH4 334.3, B 8.0, T 144.0", {"feed": "fig234"}))
# conversion
add(run("X0.749", "conversion", "X = 0.749 (text of 23.5.1)", {"X": 0.749}))
add(run("X36.1", "conversion", "X = 1 - 36.1/144.0 = 0.7493", {"X": 1 - 36.1 / 144.0}))
# thermal
add(run("Cp_const", "heat capacity", "heat capacities constant at their inlet values (861.6 K)", {"cp_const_at": TMIX}))

def hr_target(Tout_C, X):
    def g(s):
        V, To = pfr_volume(TMIX, {"hr_scale": s, "X": X})
        return (To - 273.15) - Tout_C
    return bisect(g, 0.5, 1.5, n=40)
s1 = hr_target(652.5, 0.749)
add(run("dHr_652.5", "heat of reaction", "heats of formation scaled x%.4f so the outlet is 652.5 C at X 0.749 (Figure 23.4(a))" % s1,
        {"hr_scale": s1, "X": 0.749}))
s2 = hr_target(653.5, 0.747)
add(run("dHr_653.5", "heat of reaction", "heats of formation scaled x%.4f so the outlet is 653.5 C at X 0.747 (Figure 23.5)" % s2,
        {"hr_scale": s2, "X": 0.747}))
add(run("isothermal", "heat of reaction", "isothermal at the inlet temperature (no temperature rise; a bound)", {"isothermal": True}))
# concentrations
add(run("c_inlet", "concentrations", "concentrations at the inlet T and P throughout (constant density)", {"conc": "inlet"}))
add(run("c_localT_P25", "concentrations", "concentrations at the local T and the inlet P", {"conc": "local_T_inlet_P"}))
# reversible
add(run("reversible", "reversible", "reversible, K(T) from the same Cp data and recalled entropies (K = 269 at 862 K, 61 at 1087 K)",
        {"reversible": True}))
# rate units
add(run("eps0.5", "rate basis", "rate per litre of gas in a packed bed of voidage 0.5 (rate x 0.5)", {"rate_factor": 0.5}))
add(run("eps0.4", "rate basis", "rate per litre of gas in a packed bed of voidage 0.4 (rate x 0.4)", {"rate_factor": 0.4}))
add(run("rate_per_m3", "rate units", "rate read as mol/(m3 s) instead of mol/(L s) (x 1e-3)", {"rate_factor": 1e-3}))
add(run("c_mol_m3", "rate units", "c in mol/m3 put in the law, rate read as mol/(m3 s) (x 1000^1.5/1000)", {"conc_factor": 1000.0, "rate_factor": 1e-3}))
add(run("c_lbmol_ft3", "rate units", "c in lbmol/ft3 with k unconverted, rate converted back (x 1/4.0)",
        {"conc_factor": 1 / 16.01846, "rate_factor": 16.01846}))
# H2 order
add(run("nH1", "H2 order", "first order in H2", {"nH": 1.0}))
add(run("nH0", "H2 order", "zero order in H2", {"nH": 0.0}))
# gas constant / unit slips in the concentration
add(run("R_bar_as_atm", "unit slip", "bar read as atm with R = 0.08206 L atm/(mol K) (c x 1.013)", {"conc_factor": 1.01325}))
add(run("R_atm_with_0.08314", "unit slip", "P in atm with R = 0.08314 L bar/(mol K) (c x 0.987)", {"conc_factor": 1 / 1.01325}))
add(run("T_rankine_in_c", "unit slip", "T in degrees Rankine in c = P/(RT) (c x 1/1.8)", {"conc_factor": 1 / 1.8}))
add(run("T_celsius_in_c", "unit slip", "T in degrees Celsius in c = P/(RT) (k with T in K)", {"R_conc": lambda P, T: P / (R * (T - 273.15))}))
add(run("R_10.73", "unit slip", "R = 10.73 (psia ft3/(lbmol R)) with kPa and K (c x 0.775)", {"conc_factor": 8.314462618 / 10.7316}))
add(run("Vm_22.4_noT", "unit slip", "molar volume 22.414 L/mol corrected for P but not for T (c at 273.15 K)", {"R_conc": lambda P, T: P / (R * 273.15)}))
add(run("T_273", "unit slip", "K = C + 273 in the rate constant", {"T_offset_rate": 0.15}))
# activation temperature
add(run("E_25667", "rate constant", "E/R = 25,667 K (the by-product exponent of Table 23.1, item 6)", {"EoR": 25667.0}))
add(run("E_25616_A3.0", "rate constant (not this book)", "E/R = 25,616 K (Luyben, Tyreus and Luyben 1999) with A = 3.0e10", {"EoR": 25616.0}))
add(run("E_25616_A3.5", "rate constant (not this book)", "E/R = 25,616 K with A = 3.5e10 (Zimmerman and York as quoted by Roberts, per the documents)",
        {"EoR": 25616.0, "A": 3.5e10}))

# diagnostic fits (not explanations)
fac257 = bisect(lambda f: pfr_volume(TMIX, {"rate_factor": f})[0] - 257.0, 0.3, 1.0, n=50)
add(run("fit_factor_257", "fit (diagnostic)", "constant rate factor x%.4f chosen to give 257 m3 (25 -> 24 bar)" % fac257, {"rate_factor": fac257}))
fac221 = bisect(lambda f: pfr_volume(TMIX, {"rate_factor": f})[0] - 7800 * FT3, 0.3, 1.0, n=50)
add(run("fit_factor_221", "fit (diagnostic)", "constant rate factor x%.4f chosen to give 220.9 m3 = 7800 ft3" % fac221, {"rate_factor": fac221}))
Peff = bisect(lambda p: pfr_volume(TMIX, {"Pin": p, "dP": 0.0})[0] - 257.0, 1000.0, 2500.0, n=50)
add(run("fit_Peff_257", "fit (diagnostic)", "constant pressure %.0f kPa chosen to give 257 m3" % Peff, {"Pin": Peff, "dP": 0.0}))
add(run("fig235_factor", "fit (diagnostic)", "25 bar, no drop, rate x0.675 (Figure 23.5's plotted rate / law, mean along its path)",
        {"dP": 0.0, "rate_factor": 0.675}))
add(run("fig235_dT12", "fit (diagnostic)", "25 bar, no drop, rate constant at 12 K below the local temperature (fits Figure 23.5's ends)",
        {"dP": 0.0, "T_offset_rate": 12.0}))

print("Desk re-calculation of Turton 4th ed., section 23.5.1 (Table 23.1 law), one change at a time.")
print("Book: 257 m3 (7800 ft3 = %.1f m3) at the catalytic inlet; about 5 m3 and 814 C (813 C in Figure 23.4(b)) at 750 C.\n" % (7800 * FT3))
hdr = "%-20s %-30s %8s %9s %8s %9s %8s  %s" % ("variant", "group", "Tin C", "V_low m3", "Tout C", "V_750 m3", "Tout C", "matches")
print(hdr)
print("-" * len(hdr))
for r in rows:
    tags = []
    if r["m257"]: tags.append("257")
    if r["m221"]: tags.append("221")
    if r["m5"]: tags.append("~5")
    if r["mT"]: tags.append("814")
    print("%-20s %-30s %8.2f %9.1f %8.1f %9.2f %8.1f  %s" % (r["name"], r["group"][:30], r["Tin_low_C"], r["V_low"], r["Tout_low_C"],
                                                         r["V_750"], r["Tout_750_C"], ",".join(tags) + ("  BOOK" if r["matches_book"] else "")))
print()
for r in rows:
    print("%-20s %s" % (r["name"], r["desc"]))
json.dump(rows, open(r"<review-scratch>/turton/work/desk/variants_results.json", "w"), indent=1)
