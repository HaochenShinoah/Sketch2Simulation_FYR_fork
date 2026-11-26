"""Run 6: tray efficiency (B8) and the cs4 column (B9 f, e). Standard library.

Workbook values are read (tray spacing, allowances, K1-K3 of towers and sieve trays). Antoine constants,
viscosities, the O'Connell fits (Lockett 0.492 (mu a)^-0.245; Seader 0.503 (mu a)^-0.226; Eduljee 51 - 32.5 log10),
Turton's B1/B2 for towers (2.25, 1.82), tray F_BM (stainless sieve 1.8) and the quantity factor are RECALLED.
"""
import math, sys
from read_xlsx import read
WB = r"C:\work\Sketch2Simulation_FYR_fork\sketch2sim\optim\settings\optim_settings.xlsx"
siz = {c[1]: c for rn, c in read(WB, 7) if 1 in c}
sp, top, bot = float(siz["tray_spacing_m"][2]), float(siz["column_top_allowance_m"][2]), float(siz["column_bottom_allowance_m"][2])
cor = {c[1]: c for rn, c in read(WB, 8) if 1 in c}
kt = [float(cor["Towers: Tray and packed"][i]) for i in (6, 7, 8)]
ks = [float(cor["Trays: Sieve"][i]) for i in (6, 7, 8)]
print("workbook: tray spacing %.2f m, allowances %.2f + %.2f m; tower S range %s-%s m3; sieve tray S range %s-%s m2" % (
    sp, top, bot, cor["Towers: Tray and packed"][4], cor["Towers: Tray and packed"][5], cor["Trays: Sieve"][4], cor["Trays: Sieve"][5]))

def cp0(S, K):
    l = math.log10(S)
    return 10 ** (K[0] + K[1] * l + K[2] * l * l)

def column(n_trays, D=1.5):
    Hh = sp * n_trays + top + bot
    V = math.pi / 4 * D * D * Hh
    shell = cp0(V, kt) * (2.25 + 1.82 * 1.0 * 1.0)       # carbon steel, F_P = 1 at 2.5 bar
    trays = cp0(math.pi / 4 * D * D, ks) * n_trays * 1.8  # stainless sieve trays, fq = 1 for N >= 20
    return Hh, V, shell, trays

print("== T-101 costed by the plan's formula at D = 1.5 m (Turton's diameter), 2001 USD")
ref = None
for lab, n in (("42 trays (= Turton; today's formula on 42 stages)", 42), ("42 stages / 0.7 -> ceil = 60 trays", math.ceil(42 / 0.7)),
               ("42 stages / 0.6 -> 70 trays", math.ceil(42 / 0.6)), ("29 stages / 0.7 -> 42 trays", math.ceil(29 / 0.7)),
               ("25 stages / 0.6 -> 42 trays", math.ceil(25 / 0.6)), ("25 stages / 0.7 -> 36 trays", math.ceil(25 / 0.7))):
    Hh, V, sh, tr = column(n)
    tot = sh + tr
    if ref is None:
        ref = tot
    print("  %-48s height %.1f m (L/D %.1f), shell %.0f k, trays %.0f k, sum %.0f k (%+.0f %%)" % (lab, Hh, Hh / 1.5, sh / 1e3, tr / 1e3, tot / 1e3, 100 * (tot / ref - 1)))
print("== the stage-count variable T101_N 15-45 (schema example) mapped to real trays and height")
for eff in (0.7, 0.6):
    for n in (15, 30, 42, 45):
        nt = math.ceil(n / eff)
        Hh = sp * nt + top + bot
        print("  eff %.1f: %2d stages -> %2d trays, %.1f m, L/D %.1f at D 1.5 m" % (eff, n, nt, Hh, Hh / 1.5))
print("  trays per stage step with ceil(N/0.7), N = 15..45:", sorted(set(math.ceil((n + 1) / 0.7) - math.ceil(n / 0.7) for n in range(15, 45))))

print("== O'Connell-type estimates for benzene-toluene at T-101 (Antoine vapour pressures; viscosity 0.20-0.24 cP assumed)")
def psat_b(tc): return 10 ** (6.90565 - 1211.033 / (tc + 220.790)) * 0.133322   # kPa
def psat_t(tc): return 10 ** (6.95464 - 1344.800 / (tc + 219.482)) * 0.133322
for tc in (112.0, 130.0, 148.0):
    a = psat_b(tc) / psat_t(tc)
    for mu in (0.20, 0.24):
        x = mu * a
        print("  %5.0f C: alpha %.2f, mu %.2f cP -> Lockett %.2f, Seader/Duss-Taylor original %.2f, Eduljee %.2f" % (
            tc, a, mu, 0.492 * x ** -0.245, 0.503 * x ** -0.226, (51 - 32.5 * math.log10(x)) / 100))

print("== B9(e): reflux drum as an equilibrium flash (Raoult for benzene, Henry for methane, hydrogen insoluble)")
print("   benzene vapour pressure: 80 C %.1f kPa, 112 C %.1f kPa; boiling point at 250 kPa:" % (psat_b(80), psat_b(112)), end=" ")
lo, hi = 80.0, 140.0
for _ in range(50):
    m = 0.5 * (lo + hi)
    if psat_b(m) < 250: lo = m
    else: hi = m
print("%.1f C" % lo)
# oracle: check the Henry constant implied by the record
x_ch4 = 0.33284511484768514 / 105.3930339069419
y_ch4 = 0.4706769405325842 / 0.844108756239457
Hc = y_ch4 * 250 / x_ch4
print("   oracle drum at 80 C, 250 kPa: y_benzene %.3f (Raoult with x 0.995: %.3f); implied Henry constant of methane %.0f kPa" % (
    0.3496035383863774 / 0.844108756239457, 0.995 * psat_b(80) / 250, Hc))
LIGHT_CH4, LIGHT_H2, D_LIQ = 0.8035220553802688, 0.026694338552406084, 105.4   # kmol/h in the column feed; liquid distillate
BENZ_FEED = 105.92538139375773
def drum(tc, P, Hc=Hc, xb=0.995):
    """Returns benzene to the vent (kmol/h) and methane mole fraction in the liquid. Solves the methane split."""
    pb = xb * psat_b(tc)
    if pb >= P:
        return None
    # unknown: methane in vent v (kmol/h); y_ch4 = v/(v + h2 + b), b = benzene in vent = yb/(1-yb) * (v + h2)
    yb = pb / P
    lo, hi = 0.0, LIGHT_CH4
    for _ in range(80):
        v = 0.5 * (lo + hi)
        tot = (v + LIGHT_H2) / (1 - yb)
        ych4 = v / tot
        x = (LIGHT_CH4 - v) / D_LIQ
        if ych4 * P / Hc > x:   # too much methane in the gas for this liquid -> more must dissolve
            hi = v
        else:
            lo = v
    v = 0.5 * (lo + hi)
    b = yb / (1 - yb) * (v + LIGHT_H2)
    return b, (LIGHT_CH4 - v) / D_LIQ
print("   T C   P kPa   benzene to vent kmol/h (%% of feed benzene)   methane in product mol%%")
for P in (250.0, 150.0, 400.0):
    for tc in (40.0, 50.0, 60.0, 70.0, 80.0, 90.0, 95.0, 100.0, 105.0, 110.0, 112.0):
        r = drum(tc, P)
        if r is None:
            print("   %5.0f  %5.0f   above the bubble point of the distillate: no liquid product" % (tc, P)); continue
        b, x = r
        print("   %5.0f  %5.0f   %7.2f (%5.2f %%)%s   %.2f%s" % (tc, P, b, 100 * b / BENZ_FEED,
              "  > 1 % allowance of recovery 0.99" if b / BENZ_FEED > 0.01 else "", 100 * x, "  (leaves < 0.2 % for toluene)" if x > 0.003 else ""))
