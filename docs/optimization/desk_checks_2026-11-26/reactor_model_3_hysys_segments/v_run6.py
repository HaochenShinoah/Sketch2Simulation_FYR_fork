"""Verifier run 6: is a volume sweep a substitute for the axial profile of one HYSYS PFR?
Compare, at the same cumulative volume, (i) the state inside a base-volume 20-segment reactor (after k segments, with the
pressure drop spread over the full length) with (ii) the outlet of a shorter reactor that again has 20 segments and the
full pressure drop (what probe 10's sweep measured)."""
import sys
sys.path.insert(0, sys.argv[1])
import vmodel as vm
import vdata_nist
vdata_nist.install()
from vmodel import *

print("probe-10 feed; reactor of 2.0 x V0 with 20 segments (HYSYS-like), state after k segments vs the sweep point of the same volume")
Vfull = 2.0 * P10_V
for k, f in ((5, 0.5), (10, 1.0), (15, 1.5), (20, 2.0)):
    # inside the long reactor: k segments of size Vfull/20, pressure falling linearly over the full length
    Fi, Ti, _ = cascade(P10_F, P10_T, P10_P, Vfull * k / 20, P10_DP * k / 20, k)
    Xi = 100 * (1 - Fi[3] / P10_F[3])
    Fs, Ts, _ = cascade(P10_F, P10_T, P10_P, f * P10_V, P10_DP, 20)
    Xs = 100 * (1 - Fs[3] / P10_F[3])
    xh, th = HYS10[f]
    print("  cumulative volume %.1f V0: inside the 2.0 V0 reactor X %.3f %%, T %.3f C | sweep point (20 segments, full dP) X %.3f %%, T %.3f C [HYSYS sweep %.3f, %.3f] | difference %.3f points, %.3f C" % (f, Xi, Ti - 273.15, Xs, Ts - 273.15, xh, th, Xs - Xi, Ts - Ti))
