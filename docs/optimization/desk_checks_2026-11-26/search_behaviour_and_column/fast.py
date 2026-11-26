"""Faster solvers on top of rt_model (same equations): a Newton segment solver and a secant loop closure."""
import math
from rt_model import *


def seg_fast(F0, Tin, P0, V, dP, nseg=20, a1=1.0, eR=None):
    """Same scheme as rt_model.segments (rate and pressure at each segment's outlet), solved by safeguarded secant."""
    F, T = list(F0), Tin
    vs = V / nseg
    for s in range(nseg):
        P = P0 - dP * (s + 1.0) / nseg
        Hin = H(F, T)
        Fin = F
        cap = Fin[3] * (1 - 1e-13)

        def g(m, tg):
            Fo = apply(Fin, m)
            To = T_of_H(Fo, Hin, tg)
            return m - rates(Fo, To, P, False, a1, eR)[0] * vs, To

        lo, hi = 0.0, cap
        glo, _ = g(lo, T)
        ghi, _ = g(hi, T + 50.0)
        # g(lo) < 0 (rate positive at zero extent), g(hi) > 0 (rate ~ 0 at full conversion)
        m = min(cap * 0.5, -glo)  # explicit estimate
        Tg = T
        for it in range(60):
            gm, Tg = g(m, Tg)
            if gm < 0:
                lo, glo = m, gm
            else:
                hi, ghi = m, gm
            if hi - lo < 1e-13 * max(cap, 1e-30) or abs(gm) < 1e-16:
                break
            # regula falsi step with bisection safeguard (Illinois-like)
            mn = lo - glo * (hi - lo) / (ghi - glo)
            if not (lo < mn < hi) or it % 3 == 2:
                mn = 0.5 * (lo + hi)
            m = mn
        F = apply(Fin, m)
        T = T_of_H(F, Hin, Tg)
    return F, T


def root(fun, lo, hi, tol=1e-7, it=60):
    """Bracketed regula falsi with bisection safeguard; fun(lo) and fun(hi) of opposite sign."""
    flo, fhi = fun(lo), fun(hi)
    if flo * fhi > 0:
        raise ValueError("no bracket: f(%g)=%g f(%g)=%g" % (lo, flo, hi, fhi))
    for i in range(it):
        m = lo - flo * (hi - lo) / (fhi - flo)
        if not (lo < m < hi) or i % 3 == 2:
            m = 0.5 * (lo + hi)
        fm = fun(m)
        if flo * fm <= 0:
            hi, fhi = m, fm
        else:
            lo, flo = m, fm
        if abs(hi - lo) < tol * max(1.0, abs(hi)):
            break
    return 0.5 * (lo + hi)
