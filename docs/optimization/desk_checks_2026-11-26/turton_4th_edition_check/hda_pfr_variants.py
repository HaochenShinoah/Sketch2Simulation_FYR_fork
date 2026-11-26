"""Turton 4th ed., section 23.5.1: noncatalytic adiabatic PFR with the law of Table 23.1,
-r_tol = 3.0e10 exp(-25,164/T) c_tol c_H^0.5  [mol/(L reactor s)], T in K, c in mol/L.

Desk re-calculation, standard library only. The thermodynamic data (heat-capacity polynomials, heats of formation)
are those of the project's turton_table231.py (Reid, Prausnitz and Poling, recalled there); the entropies used only by
the reversible variant are NIST gas-phase values recalled here (not read at the source).

The volume for a target conversion is integrated in conversion: dV/dX = F_tol0 / (-r_tol), with T(X) from the
adiabatic enthalpy balance and P linear in the fraction of the volume (iterated on the total volume), which is the
pressure profile of turton_table231.py.
"""
import math

R = 8.314462618                      # J/(mol K) = kPa L/(mol K)
CP = {"H2": (27.14, 9.274e-3, -1.381e-5, 7.645e-9), "CH4": (19.25, 5.213e-2, 1.197e-5, -1.132e-8),
      "B": (-33.92, 4.739e-1, -3.017e-4, 7.130e-8), "T": (-24.35, 5.125e-1, -2.765e-4, 4.911e-8)}
HF = {"H2": 0.0, "CH4": -74.87e3, "B": 82.93e3, "T": 50.17e3}        # J/mol at 298.15 K
S0 = {"H2": 130.68, "CH4": 186.25, "B": 269.20, "T": 320.99}         # J/(mol K), 298.15 K, 1 bar (recalled)
T0 = 298.15


def cp(c, T, cfg):
    if cfg.get("cp_const_at") is not None:
        T = cfg["cp_const_at"]
    a, b, cc, d = CP[c]
    return a + b * T + cc * T * T + d * T ** 3


def h(c, T, cfg):
    hf = HF[c] * cfg.get("hr_scale", 1.0)
    if cfg.get("cp_const_at") is not None:
        return hf + cp(c, T, cfg) * (T - T0)
    a, b, cc, d = CP[c]
    return hf + a * (T - T0) + b / 2 * (T * T - T0 * T0) + cc / 3 * (T ** 3 - T0 ** 3) + d / 4 * (T ** 4 - T0 ** 4)


def H(fl, T, cfg):
    return sum(fl[c] * h(c, T, cfg) for c in fl)


def solveT(fl, Ht, cfg, Tg=900.0):
    T = Tg
    for _ in range(100):
        dT = -(H(fl, T, cfg) - Ht) / sum(fl[c] * cp(c, T, cfg) for c in fl)
        T += dT
        if abs(dT) < 1e-10:
            break
    return T


def Keq(T):
    """Dimensionless K of C7H8 + H2 = C6H6 + CH4 (no mole change), ideal gas, from the data above."""
    dH = HF["B"] + HF["CH4"] - HF["T"] - HF["H2"]
    dS = S0["B"] + S0["CH4"] - S0["T"] - S0["H2"]
    a, b, cc, d = [CP["B"][i] + CP["CH4"][i] - CP["T"][i] - CP["H2"][i] for i in range(4)]
    dHT = dH + a * (T - T0) + b / 2 * (T * T - T0 * T0) + cc / 3 * (T ** 3 - T0 ** 3) + d / 4 * (T ** 4 - T0 ** 4)
    dST = dS + a * math.log(T / T0) + b * (T - T0) + cc / 2 * (T * T - T0 * T0) + d / 3 * (T ** 3 - T0 ** 3)
    return math.exp(-(dHT - T * dST) / (R * T))


# ---- streams (kmol/h) ----
S6 = {"H2": 735.4, "CH4": 317.3, "B": 7.6, "T": 144.0}             # Table 1.5, stream 6: 600 C, 25.0 bar
S7 = {"H2": 25.2, "CH4": 16.95, "B": 0.37, "T": 0.04}              # Table 1.5, stream 7: 41 C, 25.5 bar
F6B = {"H2": 760.6, "CH4": 334.3, "B": 8.0, "T": 144.0}            # Figure 23.4, stream 6b
TAB15 = {c: S6[c] + S7[c] for c in S6}


def mix_T(cfg, T6=873.15, T7=314.15):
    return solveT(TAB15, H(S6, T6, cfg) + H(S7, T7, cfg), cfg)


def c_ideal(P_kPa, T_K):
    return P_kPa / (R * T_K)          # mol/L


BASE = dict(A=3.0e10, EoR=25164.0, nH=0.5, nT=1.0, feed="table15", X=0.75, Pin=2500.0, dP=100.0,
            conc="local", R_conc=None, conc_factor=1.0, rate_factor=1.0, reversible=False,
            cp_const_at=None, hr_scale=1.0, T_offset_rate=0.0, isothermal=False, nsteps=4000)


def rate(cfg, fl, Ft, T, P, Tin, Pin):
    """-r_tol in kmol/(m3 s) = mol/(L s)."""
    if cfg.get("k_func") is not None:
        k = cfg["k_func"](T)
    else:
        k = cfg["A"] * math.exp(-cfg["EoR"] / (T - cfg["T_offset_rate"]))
    if cfg["conc"] == "local":
        Tc, Pc = T, P
    elif cfg["conc"] == "inlet":
        Tc, Pc = Tin, Pin
    elif cfg["conc"] == "local_T_inlet_P":
        Tc, Pc = T, Pin
    else:
        raise ValueError(cfg["conc"])
    Rc = cfg["R_conc"] if cfg["R_conc"] is not None else c_ideal
    ctot = Rc(Pc, Tc) * cfg["conc_factor"]                          # mol/L
    cT = ctot * fl["T"] / Ft
    cH = ctot * max(fl["H2"], 0.0) / Ft
    r = k * cT ** cfg["nT"] * cH ** cfg["nH"]
    if cfg["reversible"]:
        Q = (fl["B"] * fl["CH4"]) / (max(fl["T"], 1e-12) * max(fl["H2"], 1e-12))
        r *= (1.0 - Q / Keq(T))
    return r * cfg["rate_factor"]


def _setup(cfg_in):
    cfg = dict(BASE)
    cfg.update(cfg_in)
    feed = TAB15 if cfg["feed"] == "table15" else F6B
    return cfg, feed


def pfr_volume(Tin, cfg_in, Xt=None):
    """Volume (m3) and outlet temperature (K) for conversion Xt of the toluene fed."""
    cfg, feed = _setup(cfg_in)
    Xt = cfg["X"] if Xt is None else Xt
    Ft = sum(feed.values())
    F0 = feed["T"] / 3600.0                                         # kmol/s
    H0 = H(feed, Tin, cfg)

    def state(x):
        return {"H2": feed["H2"] - feed["T"] * x, "CH4": feed["CH4"] + feed["T"] * x,
                "B": feed["B"] + feed["T"] * x, "T": feed["T"] * (1 - x)}

    Tlast = [Tin]

    def T_of(x):
        if cfg["isothermal"]:
            return Tin
        T = solveT(state(x), H0, cfg, Tlast[0])
        Tlast[0] = T
        return T

    Vtot = 200.0
    for _ in range(60):
        n = cfg["nsteps"]
        hx = Xt / n
        x = 0.0
        v = 0.0
        Tlast[0] = Tin

        def f(x, v):
            fl = state(x)
            T = T_of(x)
            P = cfg["Pin"] - cfg["dP"] * min(v / Vtot, 1.0)
            return F0 / rate(cfg, fl, Ft, T, P, Tin, cfg["Pin"])

        for _ in range(n):
            k1 = f(x, v)
            k2 = f(x + hx / 2, v + hx * k1 / 2)
            k3 = f(x + hx / 2, v + hx * k2 / 2)
            k4 = f(x + hx, v + hx * k3)
            v += hx * (k1 + 2 * k2 + 2 * k3 + k4) / 6
            x += hx
        done = abs(v - Vtot) < 1e-9 * max(v, 1.0)
        Vtot = v
        if done:
            break
    Tout = T_of(Xt)
    return Vtot, Tout


def profile(Tin, cfg_in, Vs, Vtot=None):
    """(V, X, T, -r_tol, y_tol) at the volumes Vs, integrating in volume (for comparison with Figure 23.5)."""
    cfg, feed = _setup(cfg_in)
    Ft = sum(feed.values())
    F0 = feed["T"] / 3600.0
    H0 = H(feed, Tin, cfg)
    if Vtot is None:
        Vtot = pfr_volume(Tin, cfg_in)[0]

    def state(x):
        return {"H2": feed["H2"] - feed["T"] * x, "CH4": feed["CH4"] + feed["T"] * x,
                "B": feed["B"] + feed["T"] * x, "T": feed["T"] * (1 - x)}

    Tg = [Tin]

    def dxdv(v, x):
        fl = state(x)
        T = Tin if cfg["isothermal"] else solveT(fl, H0, cfg, Tg[0])
        Tg[0] = T
        P = cfg["Pin"] - cfg["dP"] * min(v / Vtot, 1.0)
        r = rate(cfg, fl, Ft, T, P, Tin, cfg["Pin"])
        return r / F0, T, r

    targets = sorted(Vs)
    out = []
    x = 0.0
    v = 0.0
    n = 20000
    hv = max(targets) / n
    ti = 0
    while ti < len(targets) and targets[ti] <= 0:
        _, T, r = dxdv(0.0, 0.0)
        out.append((0.0, 0.0, T, r, feed["T"] / Ft))
        ti += 1
    for _ in range(n):
        k1 = dxdv(v, x)[0]
        k2 = dxdv(v + hv / 2, x + hv * k1 / 2)[0]
        k3 = dxdv(v + hv / 2, x + hv * k2 / 2)[0]
        k4 = dxdv(v + hv, x + hv * k3)[0]
        x += hv * (k1 + 2 * k2 + 2 * k3 + k4) / 6
        v += hv
        while ti < len(targets) and v >= targets[ti] - 1e-9:
            _, T, r = dxdv(v, x)
            out.append((v, x, T, r, feed["T"] * (1 - x) / Ft))
            ti += 1
    return out, Vtot
