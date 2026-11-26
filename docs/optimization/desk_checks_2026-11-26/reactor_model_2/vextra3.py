"""vextra3.py - verifier: does the fingerprint of the HYSYS scheme depend on the gas constant used in exp(-E/RT)?  And the
plug-flow / 20-segment results with R = 8.314 (a rounded value some codes use)."""
import math, sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vmodel as m
K0 = 273.15
PSI = 6.894757293168361
F1 = 5000.0 * 0.45359237
X1 = {"h2": 0.4169, "ch4": 0.4922, "bz": 0.0080, "tol": 0.0829}
FEED1 = {s: F1 * X1[s] for s in m.SP}
T1 = (1150.0 - 32.0) / 1.8 + K0
P1 = 521.0 * PSI
V1 = math.pi / 4.0 * (9.53 * 0.3048) ** 2 * (57.0 * 0.3048)
DP1 = 17.0 * PSI
SWEEP = [0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0]
HX1 = [34.842019088878196, 53.66546335037742, 70.56305469568278, 83.17709209505229, 91.05213575812253, 95.39613713875723, 97.64656399116916]
HT1 = [642.2143742214939, 653.6005317514503, 663.8110752262304, 671.426800432907, 676.1787117837545, 678.7991206175553, 680.1566033781029]
th = m.svna()
out = {}
for Rk in (8.314462618, 8.31451, 8.3145, 8.314, 8.3144):
    # scale E so that exp(-E_eff/(R_model T)) = exp(-E/(Rk T))
    Eeff = m.E_SI * m.R / Rk
    res = {}
    for n in (19, 20, 21):
        d = []
        for i, f in enumerate(SWEEP):
            v = f * V1
            Tf = (lambda xi, i=i: T1 + (HT1[i] + K0 - T1) / (HX1[i] / 100.0) * xi / FEED1["tol"])
            Fo, To = m.section_S(th, FEED1, T1, 0.0, v, lambda vv, v=v: P1 - DP1 * vv / v, n, m.A_SI, Eeff, "outlet", "outlet", Tf)
            d.append(100 * (1 - Fo["tol"] / FEED1["tol"]) - HX1[i])
        res[n] = d
    out[str(Rk)] = res
    print("R = %-12s HYSYS-slope diagnostic, implicit: N=19 max %.3f | N=20 %s max %.3f | N=21 max %.3f" % (
        Rk, max(abs(x) for x in res[19]), " ".join("%+.3f" % x for x in res[20]), max(abs(x) for x in res[20]), max(abs(x) for x in res[21])))
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "verify_extra3.json"), "w"), indent=1)
