"""Desk calculation (not a HYSYS run), made on 2026-11-26 for the brief behind decision 15 of the plan:
Turton Problem 13.11's catalytic law in HYSYS's 20-segment scheme.

Uses the desk model 3 (reactor_model_3_hysys_segments: vmodel.py + vdata_nist.py, the data set that gives
198.85 m3 at 20 segments for the coded law) with its rate function swapped for the catalytic law:
-r_tol = k c_tol c_H2^0.5 [kmol/(m3 s)], k = 2.833e7 exp(-17814/T) [m^1.5 kmol^-0.5 s^-1], c = y P / (R T).
Feeds: the probe-11 oracle's reactor feeds as vmodel.py holds them (Heated Feed at 600 C, Quench Gas at 45.0 C).
One bed: both feeds mixed at the inlet, 2500 -> 2400 kPa. Two beds (Problem 13.11): bed 1 fed Heated Feed only,
2500 -> 2450 kPa, sized to 655 C at its exit; Quench Gas mixed in adiabatically; bed 2 2450 -> 2400 kPa, sized
to 655 C at its exit. Argument: the folder of model 3. Standard library only; ran in about 2.5 minutes.
"""
import math
import sys

sys.path.insert(0, sys.argv[1])
import vmodel as vm  # noqa: E402
import vdata_nist  # noqa: E402

vdata_nist.install()
R = vm.R


def thermal(F, T, P, side=False, a2=1.0, a1=1.0, e1=None):
    ft = sum(F)
    y = [max(v, 0.0) / ft for v in F]
    return vm.A1 * math.exp(-vm.E1 / (R * T)) * (y[3] * P) * math.sqrt(y[0] * P), 0.0


def catalytic(F, T, P, side=False, a2=1.0, a1=1.0, e1=None):
    ft = sum(F)
    y = [max(v, 0.0) / ft for v in F]
    c_tol, c_h2 = y[3] * P / (R * T), y[0] * P / (R * T)
    return 2.833e7 * math.exp(-17814.0 / T) * c_tol * math.sqrt(c_h2), 0.0


def run(law):
    vm.rates = law
    out = {}
    Fm, Tm = vm.mix((vm.HEATED, vm.T_HEATED), (vm.QUENCH, vm.T_QUENCH))
    tol_in = vm.TOL_IN
    # one bed, mixed inlet, 2500 -> 2400 kPa, volume for 75 %
    v20 = vm.bisect(lambda v: 1 - vm.cascade(Fm, Tm, vm.CS4_P, v, vm.CS4_DP, 20)[0][3] / tol_in, 0.75, 1, 800, it=50)
    vpf = vm.bisect(lambda v: 1 - vm.ode(Fm, Tm, vm.CS4_P, v, vm.CS4_DP, n=800)[0][3] / tol_in, 0.75, 1, 800, it=45)
    To20 = vm.cascade(Fm, Tm, vm.CS4_P, v20, vm.CS4_DP, 20)[1]
    out["one bed, mixed inlet: V75 20 seg / plug flow"] = (round(v20, 2), round(vpf, 2), "outlet %.2f C" % (To20 - 273.15))
    # Problem 13.11: bed 1 fed Heated Feed only, to 655 C; Quench Gas mixed in; bed 2 to 655 C
    TMAX = 655.0 + 273.15
    for label, solver in (("20 seg", lambda F, T, P, V, dP: vm.cascade(F, T, P, V, dP, 20)), ("plug flow", lambda F, T, P, V, dP: vm.ode(F, T, P, V, dP, n=800))):
        F1, T1 = list(vm.HEATED), vm.T_HEATED
        v1 = vm.bisect(lambda v: solver(F1, T1, 2500.0, v, 50.0)[1], TMAX, 0.5, 400, it=50)
        Fo1, To1, _ = solver(F1, T1, 2500.0, v1, 50.0)
        F2, T2 = vm.mix((Fo1, To1), (vm.QUENCH, vm.T_QUENCH))
        v2 = vm.bisect(lambda v: solver(F2, T2, 2450.0, v, 50.0)[1], TMAX, 0.5, 400, it=50)
        Fo2, To2, _ = solver(F2, T2, 2450.0, v2, 50.0)
        X1 = (vm.HEATED[3] - Fo1[3]) / tol_in
        X = 1 - Fo2[3] / tol_in
        out["two beds (%s)" % label] = dict(V1=round(v1, 2), V2=round(v2, 2), V=round(v1 + v2, 2), X_bed1=round(X1, 4), X=round(X, 4),
                                             T2_in_C=round(T2 - 273.15, 2), T2_out_C=round(To2 - 273.15, 2))
    return out


print("mixed inlet %.2f C" % (vm.mix((vm.HEATED, vm.T_HEATED), (vm.QUENCH, vm.T_QUENCH))[1] - 273.15))
for name, law in (("coded thermal law (Luyben 2002)", thermal), ("Problem 13.11 catalytic law", catalytic)):
    print("==", name)
    for k, v in run(law).items():
        print("  ", k, v)
