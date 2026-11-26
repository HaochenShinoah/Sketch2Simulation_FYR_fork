import importlib.util, io, contextlib, os
here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("vp", os.path.join(here, "verify_pfr.py"))
m = importlib.util.module_from_spec(spec)
with contextlib.redirect_stdout(io.StringIO()):
    spec.loader.exec_module(m)
V0, *_ = m.volume_for(0.75)
for phi in (0.78, 0.8, 0.85, 0.9, 0.95):
    V, Tout, Tpk, _, ex = m.volume_for(0.75, phi, Vguess=V0 * (1 - 0.4 * phi))
    print(f"phi={phi}: V={V:.1f} ({(V/V0-1)*100:+.1f} %), T_out={Tout:.1f}, peak={Tpk:.1f}, T before quench={ex[1]:.1f}")
# CAPCOST vertical vessel purchased-cost ratio (K1,K2,K3 = 3.4974, 0.4485, 0.1074; volume in m3)
import math
def cp0(V): 
    l = math.log10(V); return 10 ** (3.4974 + 0.4485 * l + 0.1074 * l * l)
print("purchased cost ratio 198.85 / 59.0:", round(cp0(198.85) / cp0(59.0), 2), " 198.85/41.5:", round(cp0(198.85)/cp0(41.5), 2))
for v in (176.0, 157.8, 143.3):
    print(f"cost {v} vs 199.6: {cp0(v)/cp0(199.6)-1:+.1%}")
# bare-module ratio with pressure factor (Turton eq.: Fp = ((P+1)D/(2(850-0.6(P+1)))+0.00315)/0.0063, P barg)
def fp(P, D): return ((P + 1) * D / (2 * (850 - 0.6 * (P + 1))) + 0.00315) / 0.0063
for FM in (1.0, 3.1):
    for label, D_big in (("same L/D", (4 * 198.85 / (math.pi * 14.2 / 2.3)) ** (1 / 3)), ("P11 D=3.7", 3.7), ("same L 14.2", math.sqrt(4 * 198.85 / (math.pi * 14.2)))):
        small = cp0(59.0) * (2.25 + 1.82 * FM * fp(24.0, 2.3))
        big = cp0(198.85) * (2.25 + 1.82 * FM * fp(24.0, D_big))
        print(f"FM={FM}, {label} (D={D_big:.2f} m): bare-module ratio = {big/small:.2f}")
