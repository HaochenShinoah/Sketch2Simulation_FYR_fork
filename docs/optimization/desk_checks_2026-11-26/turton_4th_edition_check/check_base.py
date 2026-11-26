"""Check that hda_pfr_variants.py reproduces turton_table231.py (175.8 m3 / 655 C and 3.1 m3 / 814 C)."""
import sys
sys.path.insert(0, r"<review-scratch>/turton/work/desk")
from hda_pfr_variants import BASE, mix_T, pfr_volume, Keq

Tm = mix_T(BASE)
print("mixed inlet (Table 1.5 streams 6 at 600 C + 7 at 41 C): %.3f C" % (Tm - 273.15))
print("mixed inlet with stream 7 at 40.8 C (Figure 23.4): %.3f C" % (mix_T(BASE, T7=313.95) - 273.15))
for Tin in (Tm, 1023.15):
    for n in (500, 2000, 8000):
        V, Tout = pfr_volume(Tin, {"nsteps": n})
        print("inlet %.2f C, nsteps %d: V = %.4f m3, outlet %.2f C" % (Tin - 273.15, n, V, Tout - 273.15))
print("K_eq at 861.65 K = %.1f, at 926.75 K = %.1f, at 1087 K = %.1f" % (Keq(861.65), Keq(926.75), Keq(1087.0)))
