"""Run 6b: the ceil() hazard in 'real trays = ceil(stages / efficiency)' and the column cost with exact tray counts."""
import math
from fractions import Fraction
from run6_column import column, sp, top, bot  # re-runs run6 printing; ignore that part

print("\n==== run 6b ====")
for n, e in ((42, 0.7), (21, 0.7), (14, 0.7), (7, 0.7), (35, 0.7), (28, 0.7), (30, 0.6), (42, 0.6), (27, 0.9)):
    naive = math.ceil(n / e)
    exact = math.ceil(Fraction(n) / Fraction(str(e)))
    print("  stages %2d, efficiency %.1f: n/e in floating point = %.17g -> ceil %d ; exact arithmetic %d%s" % (
        n, e, n / e, naive, exact, "   <-- differs" if naive != exact else ""))
ref = column(42)
for lab, n in (("42 trays (Turton; today's formula on 42 stages)", 42), ("60 trays (42 stages at 0.7, exact)", 60), ("70 trays (42 stages at 0.6)", 70)):
    Hh, V, sh, tr = column(n)
    print("  %-46s height %.2f m, L/D %.1f, tower volume %.1f m3, shell %.0f k + trays %.0f k = %.0f k USD(2001) (%+.0f %%)" % (
        lab, Hh, Hh / 1.5, V, sh / 1e3, tr / 1e3, (sh + tr) / 1e3, 100 * ((sh + tr) / (ref[2] + ref[3]) - 1)))
