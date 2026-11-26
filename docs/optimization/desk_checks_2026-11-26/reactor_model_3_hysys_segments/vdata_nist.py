"""Second data set for the verifier's model: the tabulated values the first investigator took from the NIST
WebBook (copied from r-agents/scripts/k1_hda.py; the WebBook itself could not be reached from this machine on
2026-11-25, so the table values are NOT re-verified against the source, only against my recollection and against
the RPP polynomials). Interpolation and integration are my own: 4-point Lagrange for Cp, and a precomputed
cumulative enthalpy by composite Gauss-Legendre on a 1 K grid.
"""
import vmodel as vm

SHOMATE = {
    "H2": (33.066178, -11.363417, 11.432816, -2.772874, -0.158558),
    "CH4": (-0.703029, 108.4773, -42.52157, 5.862788, 0.678565),
}
TAB = {
    "Bz": [(300, 83.02), (400, 113.52), (500, 139.35), (600, 160.09), (700, 176.78), (800, 190.45), (900, 201.82), (1000, 211.41), (1100, 219.56), (1200, 226.52)],
    "Tol": [(300, 104.4), (400, 139.9), (500, 170.8), (600, 196.2), (700, 217.0), (800, 234.3), (900, 248.9), (1000, 261.2), (1100, 271.8), (1200, 280.8)],
    "BP": [(300, 167.80), (400, 225.53), (500, 273.62), (600, 311.78), (700, 342.14), (800, 366.75), (900, 387.07), (1000, 404.06), (1100, 418.42), (1200, 430.64)],
}
HF_NIST = {"H2": 0.0, "CH4": -74.87, "Bz": 82.93, "Tol": 50.00, "BP": 180.0}


def lagrange_cp(sp, T):
    pts = TAB[sp]
    n = len(pts)
    # pick the 4 nearest nodes around T
    i = 0
    while i < n - 1 and pts[i + 1][0] <= T:
        i += 1
    lo = max(0, min(i - 1, n - 4))
    sel = pts[lo:lo + 4]
    tot = 0.0
    for a, (xa, ya) in enumerate(sel):
        w = 1.0
        for b, (xb, _) in enumerate(sel):
            if a != b:
                w *= (T - xb) / (xa - xb)
        tot += ya * w
    return tot


def cp(sp, T):
    if sp in SHOMATE:
        A, B, C, D, E = SHOMATE[sp]
        t = T / 1000.0
        return A + B * t + C * t * t + D * t ** 3 + E / (t * t)
    return lagrange_cp(sp, T)


_GRID0, _GRID1 = 250, 1400
_CUM = {}
for _sp in vm.SP:
    acc = [0.0]
    g = 0.5773502691896257
    for k in range(_GRID0, _GRID1):
        m = k + 0.5
        acc.append(acc[-1] + 0.5 * (cp(_sp, m - 0.5 * g) + cp(_sp, m + 0.5 * g)))
    _CUM[_sp] = acc


def _int_to(sp, T):
    x = T - _GRID0
    k = int(x)
    k = max(0, min(k, _GRID1 - _GRID0 - 1))
    frac = x - k
    base = _CUM[sp][k]
    # within-cell integral by 2-point Gauss
    g = 0.5773502691896257
    a = _GRID0 + k
    m = a + 0.5 * frac
    return base + 0.5 * frac * (cp(sp, m - 0.5 * frac * g) + cp(sp, m + 0.5 * frac * g))


def hs(sp, T):
    return 1000.0 * vm.HF[sp] + _int_to(sp, T) - _int_to(sp, vm.T0)


def install(hf=None):
    """Switch the verifier's model to the NIST-table data set."""
    vm.cp = cp
    vm.hs = hs
    vm.HF.update(hf or HF_NIST)
