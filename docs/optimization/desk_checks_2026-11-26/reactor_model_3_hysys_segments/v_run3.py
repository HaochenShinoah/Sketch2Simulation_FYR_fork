"""Verifier run 3 (my code, NIST-table data set): side-reaction energetics, closed loop, quench position,
activation energy, selectivity, Araujo cross-check, volume response."""
import sys, math
sys.path.insert(0, sys.argv[1])
import vmodel as vm
import vdata_nist
vdata_nist.install()
from vmodel import *

sect = sys.argv[2] if len(sys.argv) > 2 else "DEFGHIJ"

if "D" in sect:
    print("[D] probe 10 with 2 Bz <-> BP + H2 (per-diphenyl factors %.2f / %.2f)" % (A2F, A2R))
    base_o, base_To, _ = ode(P10_F, P10_T, P10_P, P10_V, P10_DP, n=2000)
    base_c, base_Tc, _ = cascade(P10_F, P10_T, P10_P, P10_V, P10_DP, 20)
    X0o, X0c = 100 * (1 - base_o[3] / P10_F[3]), 100 * (1 - base_c[3] / P10_F[3])
    print("  no side reaction: ODE X1 %.3f T %.3f ; 20-seg X1 %.3f T %.3f ; HYSYS 70.563 663.811" % (X0o, base_To - 273.15, X0c, base_Tc - 273.15))
    for hf in (180.0, 182.0, 300.0, 310.0, 320.0):
        vm.HF["BP"] = hf
        for a2 in (1.0, 0.5):
            Fo, To, _ = ode(P10_F, P10_T, P10_P, P10_V, P10_DP, side=True, a2=a2, n=2000)
            Fc, Tc, _ = cascade(P10_F, P10_T, P10_P, P10_V, P10_DP, 20, side=True, a2=a2)
            X1o, X2o = 100 * (1 - Fo[3] / P10_F[3]), 100 * 2 * Fo[4] / P10_F[2]
            X1c, X2c = 100 * (1 - Fc[3] / P10_F[3]), 100 * 2 * Fc[4] / P10_F[2]
            print("  HF_BP %.0f a2 %.1f: ODE X1 %.3f X2 %.3f T %.3f (dX1 %+.3f dT %+.3f) | 20-seg X1 %.3f X2 %.3f T %.3f (dX1 %+.3f dT %+.3f)" % (hf, a2, X1o, X2o, To - 273.15, X1o - X0o, To - base_To, X1c, X2c, Tc - 273.15, X1c - X0c, Tc - base_Tc))
    vm.HF["BP"] = 180.0
    print("  HYSYS: a2 1.0: X1 69.453 X2 26.725 T 660.860 (dX1 -1.110, dT -2.951); a2 0.5: 69.907 16.604 661.996 (dX1 -0.656, dT -1.815)")
    # direct energy balance on HYSYS's logged numbers: which HF_BP closes it?
    for lab, X1, X2, Tout in (("HYSYS per-benzene A", 69.45309568583798, 26.725317243414754, 660.8599551744991), ("HYSYS half A", 69.90717537262512, 16.60424425629835, 661.995646503127), ("published (UniSim)", 69.60, 24.22, (1222.0 - 32) / 1.8)):
        x1 = X1 / 100 * P10_F[3]
        x2 = X2 / 100 * P10_F[2] / 2
        Fo = apply(P10_F, x1, x2)
        Hin = Htot(P10_F, P10_T)
        vm.HF["BP"] = 0.0
        H0 = Htot(Fo, Tout + 273.15)
        hf_needed = (Hin - H0) / (1000.0 * x2)
        vm.HF["BP"] = 180.0
        dh2_T = (vm.hs("BP", Tout + 273.15) + vm.hs("H2", Tout + 273.15) - 2 * vm.hs("Bz", Tout + 273.15)) / 1000
        print("  %s: BP formed %.3f kmol/h; HF_BP that closes the adiabatic balance = %.0f kJ/mol -> dH2(298) = %+.0f kJ/mol (NIST %+.1f); NIST dH2 at T_out = %+.1f" % (lab, x2 * 3600, hf_needed, hf_needed - 2 * vm.HF["Bz"], 180.0 - 2 * vm.HF["Bz"], dh2_T))
    # sensitivity of that inference to a 0.05 C / 0.05 point error in the main-reaction balance
    x1 = 0.7056309951130372 * P10_F[3]
    Fo = apply(P10_F, x1, 0.0)
    print("  main-reaction-only closure check: my adiabatic T at HYSYS X1 = %.3f C (HYSYS 663.811)" % (T_from_H(Fo, Htot(P10_F, P10_T), 900.0) - 273.15))

if "E" in sect:
    print("\n[E] reactor alone vs toluene recycle closed (20-segment model, oracle volume)")
    H0 = [735.063641451957, 318.5292108902805, 7.682795976800263]
    # toluene leaving the plant other than by reaction, per kmol/h unconverted (oracle): purge 0.3165 + product 0.1910 + flash gas 0.0238 + drum gas 0.0003
    loss = (0.31650949915088394 + 0.19100164865814218 + 0.02380158447599206 + 0.00026334934521885607) / 36.05895950821691
    print("  loss fraction of unconverted toluene: %.5f" % loss)

    def reactor(th, tol_heated):
        heated = kmolh(H0 + [tol_heated, 0.0])
        Fm, Tm = mix((heated, th + 273.15), (QUENCH, T_QUENCH))
        Fc, Tc, _ = cascade(Fm, Tm, CS4_P, CS4_V, CS4_DP, 20)
        tin = heated[3] + QUENCH[3]
        return 1 - Fc[3] / tin, Tc - 273.15

    for th, hys in ((595.0, 0.6640780033326629), (600.0, 0.75), (605.0, 0.8268544677171961)):
        Xo, To = reactor(th, 144.19084781982937)
        X = 0.75
        for it in range(400):
            tol_total = 108.7 / (X + loss * (1 - X))
            Xn, Tn = reactor(th, tol_total - 0.04499969243781018)
            if abs(Xn - X) < 1e-9:
                break
            X = 0.5 * X + 0.5 * Xn
        print("  heated %.0f C: alone X %.4f (dX %+.4f) | closed X %.4f (dX %+.4f), toluene to reactor %.1f kmol/h | HYSYS %.4f (dX %+.4f) | alone/HYSYS response ratio %s" % (th, Xo, Xo - 0.75, X, X - 0.75, tol_total, hys, hys - 0.75, ("%.2f" % ((Xo - 0.75) / (hys - 0.75))) if th != 600 else "-"))

if "J" in sect:
    print("\n[J] volume response at the oracle: reactor alone (20-seg, feed frozen) vs HYSYS closed loop (x1.02: 0.76022, x0.98: 0.73937)")
    Fm, Tm = mix((HEATED, T_HEATED), (QUENCH, T_QUENCH))
    for f, hys in ((1.02, 0.7602243281621556), (0.98, 0.7393738877964556)):
        Fc, Tc, _ = cascade(Fm, Tm, CS4_P, f * CS4_V, CS4_DP, 20)
        X = 1 - Fc[3] / TOL_IN
        print("  V x%.2f: alone X %.4f (dX %+.4f) ; HYSYS %.4f (dX %+.4f) ; ratio %.2f" % (f, X, X - 0.75, hys, hys - 0.75, (X - 0.75) / (hys - 0.75)))

if "F" in sect:
    print("\n[F] quench position (ODE), same feeds; volume for X = 0.75 and temperatures")

    def run_q(frac, V, n=800):
        if frac <= 0:
            Fm, Tm = mix((HEATED, T_HEATED), (QUENCH, T_QUENCH))
            Fo, To, tmx = ode(Fm, Tm, CS4_P, V, CS4_DP, n=n)
            return 1 - Fo[3] / TOL_IN, To, tmx
        F1, T1, t1 = ode(HEATED, T_HEATED, CS4_P, frac * V, CS4_DP * frac, n=max(50, int(n * frac)))
        Fm, Tm = mix((F1, T1), (QUENCH, T_QUENCH))
        if frac >= 1:
            return 1 - Fm[3] / TOL_IN, Tm, max(t1, T1)
        F2, T2, t2 = ode(Fm, Tm, CS4_P - CS4_DP * frac, (1 - frac) * V, CS4_DP * (1 - frac), n=max(50, int(n * (1 - frac))))
        return 1 - F2[3] / TOL_IN, T2, max(t1, t2)

    v0 = None
    for frac in (0.0, 0.25, 0.5, 0.75, 1.0):
        v = bisect(lambda V: run_q(frac, V)[0], 0.75, 20, 400, it=40)
        X, To, tmx = run_q(frac, v)
        Xo, Too, tmxo = run_q(frac, CS4_V)
        v0 = v0 or v
        print("  quench at %.2f V: V75 %.1f m3 (ratio %.3f), final T_out %.2f C, peak %.2f C | at 198.85 m3: X %.4f T_out %.2f peak %.2f" % (frac, v, v / v0, To - 273.15, tmx - 273.15, Xo, Too - 273.15, tmxo - 273.15))

if "G" in sect:
    print("\n[G] rate multiplier needed for X = 0.75 in the 41.5 m3 bed, and the activation-energy variant")
    Fm, Tm = mix((HEATED, T_HEATED), (QUENCH, T_QUENCH))
    m0 = bisect(lambda mult: 1 - ode(Fm, Tm, CS4_P, 41.5, CS4_DP, a1=mult, n=800)[0][3] / TOL_IN, 0.75, 1.0, 30.0, it=40)
    target = 0.75 * TOL_IN / HEATED[3]
    m1 = bisect(lambda mult: 1 - ode(HEATED, T_HEATED, CS4_P, 41.5, CS4_DP, a1=mult, n=800)[0][3] / HEATED[3], target, 1.0, 30.0, it=40)
    print("  multiplier on A: inlet quench %.2f ; quench after the reactor %.2f" % (m0, m1))
    for lab, e in (("E/R 25,402 K", None), ("E/R 25,616 K", 25616.0 * R)):
        vo = bisect(lambda V: 1 - ode(Fm, Tm, CS4_P, V, CS4_DP, e1=e, n=800)[0][3] / TOL_IN, 0.75, 50, 900, it=40)
        vc = bisect(lambda V: 1 - cascade(Fm, Tm, CS4_P, V, CS4_DP, 20, e1=e)[0][3] / TOL_IN, 0.75, 50, 900, it=40)
        va = bisect(lambda V: 1 - ode(HEATED, T_HEATED, CS4_P, V, CS4_DP, e1=e, n=800)[0][3] / HEATED[3], target, 20, 900, it=40)
        Fo, To, _ = ode(HEATED, T_HEATED, CS4_P, va, CS4_DP, e1=e, n=800)
        print("  %s: V75 inlet quench ODE %.1f, 20-seg %.1f ; quench after reactor %.1f m3 (reactor outlet %.1f C)" % (lab, vo, vc, va, To - 273.15))
    print("  exp(-(25616-25402)/T) at 861.7 K (588.5 C): %.3f ; at 927 K: %.3f" % (math.exp(-214 / 861.7), math.exp(-214 / 927.0)))

if "H" in sect:
    print("\n[H] selectivity: Luyben reversible diphenyl kinetics (probe-10 feed, adiabatic, ODE) vs Douglas S = 1 - 0.0036/(1-x)^1.544")
    for xt in (0.5, 0.7, 0.75, 0.8, 0.9, 0.95):
        v = bisect(lambda V: 1 - ode(P10_F, P10_T, P10_P, V, P10_DP, side=True, n=600)[0][3] / P10_F[3], xt, 5, 600, it=40)
        Fo, To, _ = ode(P10_F, P10_T, P10_P, v, P10_DP, side=True, n=600)
        S = (Fo[2] - P10_F[2]) / (P10_F[3] - Fo[3])
        print("  x %.2f: V %.1f m3, S_Luyben %.4f, S_Douglas %.4f, T_out %.1f C" % (xt, v, S, 1 - 0.0036 / (1 - xt) ** 1.544, To - 273.15))

if "I" in sect:
    print("\n[I] Araujo et al. nominal optimum reactor: RIN 1201.2 F, 500 psia -> ROUT 1277.2 F (Aspen Plus)")
    rin = kmolh([1807.4 * LB, 2910.2 * LB, 45.09 * LB, 316.39 * LB, 0.0105 * LB])
    for dp in (0.0, 17.0):
        Fo, To, _ = ode(rin, f2k(1201.2), 500.0 * PSI, P10_V, dp * PSI, side=True, n=2000)
        lb = [v * 3600 / LB for v in Fo]
        print("  dP %.0f psi: T_out %.1f F; Bz %.2f Tol %.3f BP %.4f lbmol/h; X %.4f" % (dp, (To - 273.15) * 1.8 + 32, lb[2], lb[3], lb[4], 1 - Fo[3] / rin[3]))
    # energy balance on Araujo's own outlet composition: what T_out do NIST data give, and with HF_BP = 310?
    x1 = (316.39 - 16.573) * LB / 3600
    x2 = (9.4572 - 0.0105) * LB / 3600
    Fo = apply(rin, x1, x2)
    for hf in (180.0, 310.0):
        vm.HF["BP"] = hf
        To = T_from_H(Fo, Htot(rin, f2k(1201.2)), 950.0)
        print("  adiabatic T at Araujo's outlet composition with HF_BP %.0f: %.1f F (Aspen Plus table 1277.2 F)" % (hf, (To - 273.15) * 1.8 + 32))
    vm.HF["BP"] = 180.0
