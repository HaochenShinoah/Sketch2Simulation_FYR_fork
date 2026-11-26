"""vextra5.py - verifier: the eight thermodynamic variants at the oracle (4 data sets x ideal gas / own Peng-Robinson departure),
20 implicit segments and plug flow, and the volume for 75 %. Reuses the definitions of vextra.py (own code)."""
import io, os, sys, json, contextlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
with contextlib.redirect_stdout(io.StringIO()):
    import vextra as e          # runs its checks silently, gives SETS, PR, run_real, constants
import vmodel as m
K0 = 273.15
rows = {}
eos = e.PR(e.CRIT_POLING)
for key, th in e.SETS.items():
    # ideal gas
    q = m.vessel(th, e.HOT, e.THOT, e.QUE, e.TQ, e.VOR, e.PIN, e.DP, method="Q")
    s = m.vessel(th, e.HOT, e.THOT, e.QUE, e.TQ, e.VOR, e.PIN, e.DP, method="S", n=20)
    vq = m.V_for_X(th, e.HOT, e.THOT, e.QUE, e.TQ, e.PIN, e.DP, 0.75, method="Q", lo=50.0, hi=600.0)
    vs = m.V_for_X(th, e.HOT, e.THOT, e.QUE, e.TQ, e.PIN, e.DP, 0.75, method="S", n=20, lo=50.0, hi=600.0)
    rows[key + " | ideal"] = (100 * s["X"] - e.HX2, s["T_out"] - K0 - e.HT2, vq, vs)
    # PR
    sp = e.run_real(th, eos, e.HOT, e.THOT, 2500.0, e.QUE, e.TQ, 2550.0, e.VOR, e.PIN, e.DP, "seg")
    vqp = m.brent(lambda v: e.run_real(th, eos, e.HOT, e.THOT, 2500.0, e.QUE, e.TQ, 2550.0, v, e.PIN, e.DP, "pf")["X"] - 0.75, 150.0, 260.0, tol=1e-8)
    vsp = m.brent(lambda v: e.run_real(th, eos, e.HOT, e.THOT, 2500.0, e.QUE, e.TQ, 2550.0, v, e.PIN, e.DP, "seg")["X"] - 0.75, 150.0, 260.0, tol=1e-8)
    rows[key + " | PR"] = (100 * sp["X"] - e.HX2, sp["T_out"] - K0 - e.HT2, vqp, vsp)
for k, v in rows.items():
    print("%-22s 20 seg dX %+.3f pt, dT %+.3f K | V75 plug flow %.2f m3 (%+.2f %%), 20 seg %.2f m3 (%+.2f %%)" % (k, v[0], v[1], v[2], 100 * (v[2] / e.VOR - 1), v[3], 100 * (v[3] / e.VOR - 1)))
print("ranges: dX %+.2f..%+.2f pt; dT %+.2f..%+.2f K; V75 plug flow %.1f..%.1f; V75 20 seg %.1f..%.1f (%+.2f..%+.2f %%)" % (
    min(v[0] for v in rows.values()), max(v[0] for v in rows.values()), min(v[1] for v in rows.values()), max(v[1] for v in rows.values()),
    min(v[2] for v in rows.values()), max(v[2] for v in rows.values()), min(v[3] for v in rows.values()), max(v[3] for v in rows.values()),
    100 * (min(v[3] for v in rows.values()) / e.VOR - 1), 100 * (max(v[3] for v in rows.values()) / e.VOR - 1)))
json.dump(rows, open(os.path.join(HERE, "verify_extra5.json"), "w"), indent=1)
