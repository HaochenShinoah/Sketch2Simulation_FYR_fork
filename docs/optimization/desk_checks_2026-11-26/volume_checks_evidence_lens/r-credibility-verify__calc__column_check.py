"""Verifier's check of the T-101 shortcut numbers (Turton Table 1.5 values read from the publisher sample)."""
import math
F, D, B, L = 142.2, 105.6, 35.7, 185.2
xD, xB = 105.2 / 105.6, 1.1 / 35.7
print("L/D =", round(L / D, 3), " xD =", round(xD, 4), " xB =", round(xB, 4))
for a in (2.2, 2.28, 2.5):
    nmin = math.log((xD / (1 - xD)) * ((1 - xB) / xB)) / math.log(a)
    rmin = (F / D) / (a - 1)
    R = L / D
    X = (R - rmin) / (R + 1)
    Y = 1 - math.exp(((1 + 54.4 * X) / (11 + 117.2 * X)) * ((X - 1) / math.sqrt(X)))
    N = (nmin + Y) / (1 - Y)
    print(f"alpha {a}: Nmin {nmin:.2f}, Rmin(heuristic) {rmin:.3f}, Gilliland-Molokanov N at L/D 1.754 = {N:.1f}; 2*Nmin = {2*nmin:.1f}; trays at eff 0.6 with 10 % margin = {2*nmin/0.6*1.1:.0f}")
print("42 trays as theoretical stages:", {e: round(42 * e, 1) for e in (0.55, 0.6, 0.65, 0.7)})
print("height by plan line 400 with N = 42:", 0.6 * 42 + 1.27 + 3.0, "m; with N = 25:", 0.6 * 25 + 1.27 + 3.0, "m")
# O'Connell (Duss & Taylor 2018 eq. 2) and modified form (eq. 13), mu in mPa s
for mu in (0.20, 0.22, 0.24, 0.27, 0.30):
    for a in (2.28, 2.4):
        print(f"mu {mu:.2f} cP, alpha {a}: original {0.503 * (a * mu) ** -0.226:.3f}, modified {0.503 * mu ** -0.226 * a ** -0.08:.3f}")
# subcooled reflux: P11 returns reflux at 80 C to a top tray near 112 C
cpL, lam, dT = 0.150, 28.6, 32.0   # kJ/mol/K, kJ/mol (benzene near 112 C; handbook-order values recalled), K
f = 1 + cpL * dT / lam
print(f"internal/external reflux factor ~ {f:.3f}; P11 external L/D 1.186 -> internal ~ {1.186 * f:.2f} (Turton 1.75 at saturated reflux)")
print("duty ratios: condenser", round(2146.77 / 2315.3, 3), " reboiler", round(2211.46 / 2512.5, 3))
