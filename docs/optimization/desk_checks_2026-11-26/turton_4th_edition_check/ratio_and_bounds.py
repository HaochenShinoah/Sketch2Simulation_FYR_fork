"""(a) The volume ratio of the Table 23.1 law to the coded law (Luyben 2002, as turton_table231.py defines it) at the
mixed inlet and at 750 C: is "x 0.88" a constant?  (b) A bound: the documented choices that each raise the volume,
combined (they are not mutually consistent; this is a bound, not an explanation).  (c) The 1999 constants as coded."""
import sys, math
sys.path.insert(0, r"<review-scratch>/turton/work/desk")
import hda_pfr_variants as M
from hda_pfr_variants import BASE, mix_T, pfr_volume, R

M.BASE["nsteps"] = 800
LB, FT, PSI = 0.45359237, 0.3048, 6.894757293168361
A = 3.686e6 * (LB / (FT ** 3 * 60.0)) / PSI ** 1.5          # kmol/(m3 s kPa^1.5), turton_table231.py


def kc_2002(T):   # partial-pressure law -> concentration form: k_c = k_p (RT)^1.5, p in kPa, c in mol/L
    return A * math.exp(-90800.0 * 2.326 / (R * T)) * (R * T) ** 1.5


def kc_1999(T):
    return A * math.exp(-25616.0 / T) * (R * T) ** 1.5


TM = mix_T(BASE)
print("(a) volume for 75 %% at 25 -> 24 bar (desk; plug flow)")
res = {}
for name, cfg in (("Table 23.1", {}), ("Luyben 2002 (coded)", {"k_func": kc_2002}), ("LTL 1999 (as coded)", {"k_func": kc_1999})):
    for Tin in (TM, 1023.15):
        V, To = pfr_volume(Tin, cfg)
        res[(name, Tin)] = V
        print("   %-22s inlet %6.2f C: V = %8.3f m3, outlet %.1f C" % (name, Tin - 273.15, V, To - 273.15))
for Tin in (TM, 1023.15):
    print("   ratio Table 23.1 / coded at inlet %.2f C: %.3f;  LTL 1999 / coded: %.3f" %
          (Tin - 273.15, res[("Table 23.1", Tin)] / res[("Luyben 2002 (coded)", Tin)],
           res[("LTL 1999 (as coded)", Tin)] / res[("Luyben 2002 (coded)", Tin)]))
print("   Turton's own 257 m3 / coded %.1f m3 = %.3f; 7800 ft3 = %.1f m3 -> %.3f" %
      (res[("Luyben 2002 (coded)", TM)], 257.0 / res[("Luyben 2002 (coded)", TM)], 7800 * FT ** 3,
       7800 * FT ** 3 / res[("Luyben 2002 (coded)", TM)]))
print("   against HYSYS's 198.85 m3: 257/198.85 = %.3f, 175.8/198.85 = %.3f" % (257.0 / 198.85, 175.77 / 198.85))

print("\n(b) bound: documented choices that each raise the volume, combined")
s1 = 0.9589   # heats of formation scaled so the outlet is 652.5 C at X 0.749 (run_variants.py)
cfg = {"Pin": 2400.0, "dP": 0.0, "hr_scale": s1, "reversible": True}
V1, T1 = pfr_volume(585.0 + 273.15, cfg)
V2, T2 = pfr_volume(1023.15, cfg)
print("   585 C inlet (Figure 23.5 title), 24 bar throughout, heat of reaction x%.4f, reversible, X 0.75:" % s1)
print("   V = %.1f m3 (outlet %.1f C); at 750 C: V = %.2f m3 (outlet %.1f C)" % (V1, T1 - 273.15, V2, T2 - 273.15))
