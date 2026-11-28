"""The reactor module beside HYSYS (W10; plan sections 7.6 and 9.7).

The numbers it must reproduce are the desk calculations of 2026-11-26
(``docs/optimization/desk_checks_2026-11-26/``; facts file sections 15.3, 15.4 and
17.5) and, where HYSYS is quoted, the verified results of probes 10 and 11. Probe 13
is not reproduced: its volume steps at 40 and 80 segments fall more slowly than these
equations' 1/n (facts file section 16), so a test at a segment count other than 20
checks the module against the desk models, not against HYSYS. A match with HYSYS shows
that two codes solve the same equations, not that a law fits the equipment (W10).
"""

from __future__ import annotations

import ast
import dataclasses
import math
from pathlib import Path

import pytest

from sketch2sim.optim import reactor as rx

LB, FT, PSI = 0.45359237, 0.3048, 6.894757293  # kmol per lbmol, m per ft, kPa per psi
HDA = {"Toluene": -1.0, "Hydrogen": -1.0, "Benzene": 1.0, "Methane": 1.0}
ORDERS = {"Toluene": 1.0, "Hydrogen": 0.5}

# cs4's coded law: Luyben 2002, as probes 10 and 11 wrote it to HYSYS (facts file
# section 12): A = 3.686e6 lbmol/(ft3 min psia^1.5), E = 90,800 Btu/lbmol.
CODED = rx.Reaction(
    HDA,
    "Toluene",
    rx.PowerLaw(
        A=3.686e6 * LB / (FT**3 * 60.0) / PSI**1.5,
        E_over_R=90800.0 * 2.326 / rx.R_GAS,
        orders=ORDERS,
        basis="partial_pressure",
        source="Luyben 2002 (read as snippets), as coded in probes 10 and 11",
    ),
)
# Turton's catalytic law of Problem 13.11 (4th ed., checked in the full text):
# -r = k c_tol c_H2^0.5 in kmol/(m3 of reactor s), k = 2.833e7 exp(-17,814/T).
CATALYTIC = rx.Reaction(
    HDA,
    "Toluene",
    rx.PowerLaw(A=2.833e7, E_over_R=17814.0, orders=ORDERS, basis="concentration"),
)
# Turton's Table 23.1 (thermal; Zimmerman and York 1964): 3.0e10 exp(-25,164/T) on
# concentrations in mol/L, which is kmol/m3.
TABLE_23_1 = rx.Reaction(
    HDA,
    "Toluene",
    rx.PowerLaw(A=3.0e10, E_over_R=25164.0, orders=ORDERS, basis="concentration"),
)
NIST = rx.NIST_WEBBOOK
NAMES = ("Hydrogen", "Methane", "Benzene", "Toluene")


def stream(values, T_C, P_kPa):
    return rx.Stream(dict(zip(NAMES, values)), T_C + 273.15, P_kPa)


# the probe-11 oracle's two reactor feeds (probe11_cs4_oracle.json, as desk model 3
# holds them): Heated Feed at 600 C and Quench Gas at 45.0 C, kmol/h
HEATED = stream(
    (735.063641451957, 318.5292108902805, 7.682795976800263, 144.19084781982937),
    600.0,
    2500.0,
)
QUENCH = stream(
    (25.211005700913773, 17.04051711113067, 0.3914525780890304, 0.04499969243781018),
    44.99698546493357,
    2500.0,
)
V_ORACLE = 198.85227732851965  # m3 (probe 11, verified)
EFFLUENT_TOLUENE = 36.05895950821691  # kmol/h in the oracle's Reactor Effluent


@pytest.fixture(scope="module")
def mixed():
    return rx.mix([HEATED, QUENCH], NIST)


# --------------------------------------------------------------------------- heat data
@pytest.mark.parametrize(
    ("name", "T", "cp"),
    [
        ("Benzene", 300, 83.02),
        ("Benzene", 900, 201.82),
        ("Toluene", 600, 196.2),
        ("Toluene", 1200, 280.8),
        ("BiPhenyl", 700, 342.14),
    ],
)
def test_the_tables_pass_through_the_webbook_values(name, T, cp):
    assert NIST.species[name].cp(T) == pytest.approx(cp, abs=1e-9)


@pytest.mark.parametrize(
    ("name", "coefficients"),
    [
        ("Hydrogen", (33.066178, -11.363417, 11.432816, -2.772874, -0.158558)),
        ("Methane", (-0.703029, 108.4773, -42.52157, 5.862788, 0.678565)),
    ],
)
def test_the_shomate_species_follow_the_webbook_equation(name, coefficients):
    A, B, C, D, E = coefficients
    for T in (298.15, 450.0, 700.0, 950.0):
        t = T / 1000
        expected = A + B * t + C * t**2 + D * t**3 + E / t**2
        assert NIST.species[name].cp(T) == pytest.approx(expected, rel=1e-13)
    # at 298.15 K: 28.84 J/(mol K) for hydrogen, 35.65 for methane (the fit's value)
    expected_298 = {"Hydrogen": 28.84, "Methane": 35.65}[name]
    assert NIST.species[name].cp(298.15) == pytest.approx(expected_298, abs=0.005)


def test_the_enthalpies_of_formation_are_the_webbook_entries_named():
    # the entries each species' source names, kJ/mol: biphenyl's 180 is the page's
    # average of six values; the four of HDA are also pinned by the heat of reaction
    expected = {
        "Hydrogen": 0.0,
        "Methane": -74.87e3,
        "Benzene": 82.93e3,
        "Toluene": 50.00e3,
        "BiPhenyl": 180.0e3,
    }
    assert {name: species.hf for name, species in NIST.species.items()} == expected


def test_the_cubic_cp_is_its_polynomial_and_the_slope_of_its_enthalpy():
    # cat_bed.py's toluene (Reid, Prausnitz and Poling's form, as the desk recalled it)
    a, b, c, d = -24.35, 5.125e-1, -2.765e-4, 4.911e-8
    cubic = rx.CubicCp(a, b, c, d)
    for T in (300.0, 600.0, 900.0, 1200.0):
        assert cubic.cp(T) == pytest.approx(a + b * T + c * T**2 + d * T**3, rel=1e-13)
        slope = (cubic.dh(T + 1e-3) - cubic.dh(T - 1e-3)) / 2e-3
        assert cubic.cp(T) == pytest.approx(slope, rel=1e-8)


def _desk_lagrange_cp(points, T):
    """vdata_nist.lagrange_cp of desk model 3, copied as the reference."""
    n = len(points)
    i = 0
    while i < n - 1 and points[i + 1][0] <= T:
        i += 1
    lo = max(0, min(i - 1, n - 4))
    sel = points[lo : lo + 4]
    total = 0.0
    for a, (xa, ya) in enumerate(sel):
        w = 1.0
        for b, (xb, _) in enumerate(sel):
            if a != b:
                w *= (T - xb) / (xa - xb)
        total += ya * w
    return total


@pytest.mark.parametrize("name", ["Benzene", "Toluene", "BiPhenyl"])
def test_the_table_interpolation_is_desk_model_3s(name):
    table = NIST.species[name].heat_capacity
    for T in [
        250.0,
        298.15,
        300.0,
        333.3,
        499.99,
        500.0,
        512.5,
        777.7,
        1000.0,
        1150.0,
        1250.0,
    ]:
        assert table.cp(T) == pytest.approx(
            _desk_lagrange_cp(table.points, T), rel=1e-12
        )


@pytest.mark.parametrize("name", NAMES + ("BiPhenyl",))
def test_the_enthalpy_is_the_integral_of_the_heat_capacity(name):
    species = NIST.species[name]
    assert species.heat_capacity.dh(rx.T_REF) == pytest.approx(0.0, abs=1e-9)
    assert species.h(rx.T_REF) == species.hf
    for a, b in [(rx.T_REF, 650.0), (480.0, 930.0), (318.0, 512.0)]:
        n = 2000  # Simpson's rule
        width = (b - a) / n
        total = species.cp(a) + species.cp(b)
        for k in range(1, n):
            total += (4 if k % 2 else 2) * species.cp(a + k * width)
        expected = total * width / 3
        got = species.heat_capacity.dh(b) - species.heat_capacity.dh(a)
        assert got == pytest.approx(expected, rel=1e-9)


def test_the_temperature_solve_inverts_the_enthalpy(mixed):
    flows = mixed.flows
    for T in (320.0, 588.0 + 273.15, 930.0):
        assert NIST.temperature(
            flows, NIST.enthalpy(flows, T), guess=600.0
        ) == pytest.approx(T, abs=1e-6)


def test_the_temperature_solve_keeps_a_root_it_hits(mixed):
    # started on its own root, the solve returns it: a residual of 0, or a Newton step
    # onto the edge of the bracket, is kept and not bisected away
    for T in (861.15, 925.0):
        enthalpy = NIST.enthalpy(mixed.flows, T)
        assert NIST.temperature(mixed.flows, enthalpy, guess=T) == T


def test_the_heat_of_reaction_at_298_k_is_that_of_the_webbook_entries():
    # 82.93 - 74.87 - 50.00 kJ/mol (the entries named in each species' source)
    dh = sum(nu * NIST.species[n].hf for n, nu in HDA.items())
    assert dh == pytest.approx(-41.94e3, abs=1e-6)


# --------------------------------------------------------------------------- one bed, coded law
def test_mixing_the_oracle_feeds_gives_the_desk_inlet(mixed):
    # facts file section 15.3: 588.5 C by desk calculation (Turton prints 588 C)
    assert mixed.T - 273.15 == pytest.approx(588.52, abs=0.005)
    assert mixed.P == 2500.0
    enthalpy_in = NIST.enthalpy(HEATED.flows, HEATED.T) + NIST.enthalpy(
        QUENCH.flows, QUENCH.T
    )
    assert NIST.enthalpy(mixed.flows, mixed.T) == pytest.approx(enthalpy_in, rel=1e-12)


def test_the_coded_law_at_the_oracle_volume_as_20_segments(mixed):
    result = rx.solve_bed(
        mixed, CODED, NIST, rx.Bed(V_ORACLE, 100.0, 20), check_unique=True
    )
    # desk model 3: X 0.75001, 653.834 C; HYSYS (probe 11): 0.750000, 653.890 C
    assert result.conversion == pytest.approx(0.75001, abs=2e-5)
    assert result.outlet.T - 273.15 == pytest.approx(653.834, abs=0.01)
    assert abs(result.conversion - 0.75) < 1e-4
    assert abs(result.outlet.T - 273.15 - 653.890) < 0.1
    assert result.outlet.P == pytest.approx(2400.0)
    assert len(result.temperatures) == 20
    assert list(result.temperatures) == sorted(
        result.temperatures
    )  # adiabatic, exothermic


def test_the_volume_for_75_percent_as_20_segments_and_as_plug_flow(mixed):
    v20 = rx.volume_for_conversion(
        mixed, CODED, NIST, 0.75, pressure_drop=100.0, volume_hint=100.0
    )
    vpf = rx.volume_for_conversion(
        mixed, CODED, NIST, 0.75, pressure_drop=100.0, segments=None, volume_hint=100.0
    )
    assert v20 == pytest.approx(198.85, abs=0.005)  # HYSYS: 198.85 m3 (probe 11)
    assert vpf == pytest.approx(
        201.58, abs=0.01
    )  # the desk's plug-flow limit (section 15.4)


def test_probe_10s_sweep_is_matched_as_20_segments_and_missed_as_plug_flow():
    # probe 10 (facts file section 12): Luyben's reactor, 5000 lbmol/h at 1150 F and
    # 521 psia, 9.53 ft x 57 ft, 17 psi; HYSYS's conversion (%) and outlet (C) at
    # fractions of the volume
    hysys = {0.5: (34.842, 642.214), 0.75: (53.665, 653.601), 1.0: (70.563, 663.811),
             1.25: (83.177, 671.427), 1.5: (91.052, 676.179), 1.75: (95.396, 678.799),
             2.0: (97.647, 680.157)}  # fmt: skip
    feed = rx.Stream(
        {n: 5000.0 * LB * z for n, z in zip(NAMES, (0.4169, 0.4922, 0.0080, 0.0829))},
        (1150.0 - 32.0) / 1.8 + 273.15,
        521.0 * PSI,
    )
    volume = math.pi / 4 * (9.53 * FT) ** 2 * 57.0 * FT
    worst_segments = worst_plug = 0.0
    for fraction, (x_hysys, t_hysys) in hysys.items():
        seg = rx.solve_bed(feed, CODED, NIST, rx.Bed(fraction * volume, 17.0 * PSI, 20))
        plug = rx.solve_bed(
            feed, CODED, NIST, rx.Bed(fraction * volume, 17.0 * PSI, None)
        )
        worst_segments = max(worst_segments, abs(100 * seg.conversion - x_hysys))
        worst_plug = max(worst_plug, abs(100 * plug.conversion - x_hysys))
        assert abs(seg.outlet.T - 273.15 - t_hysys) < 0.06
    assert worst_segments < 0.06  # desk model 3: 0.053 points (facts file 15.4)
    assert worst_plug > 0.5  # desk models: up to 0.8 to 0.9 points as plug flow


def test_the_segment_scheme_tends_to_the_plug_flow_limit(mixed):
    # The desk models' convergence to their own plug-flow limit, as 1/n: probe 13 found
    # HYSYS's steps with the segment count slower than that (facts file section 16), so
    # this checks the module against the desk, not HYSYS's behaviour at 40 or 80.
    def conversion(segments):
        bed = rx.Bed(V_ORACLE, 100.0, segments, steps=800)
        return rx.solve_bed(mixed, CODED, NIST, bed).conversion

    plug = conversion(None)
    gaps = [conversion(n) - plug for n in (20, 40, 80, 640)]
    assert all(g > 0 for g in gaps)  # well-mixed segments convert more here
    assert gaps == sorted(gaps, reverse=True)
    # facts file 15.4: 1.19 points above plug flow at 20 segments, 0.61 at 40, 0.31 at 80
    assert 100 * gaps[0] == pytest.approx(1.19, abs=0.02)
    assert 100 * gaps[1] == pytest.approx(0.61, abs=0.02)
    assert 100 * gaps[2] == pytest.approx(0.31, abs=0.02)
    assert gaps[3] < 5e-4


def test_plug_flow_does_not_depend_on_the_step_count(mixed):
    coarse = rx.solve_bed(mixed, CODED, NIST, rx.Bed(V_ORACLE, 100.0, None, steps=400))
    fine = rx.solve_bed(mixed, CODED, NIST, rx.Bed(V_ORACLE, 100.0, None, steps=1600))
    assert coarse.conversion == pytest.approx(fine.conversion, abs=1e-8)


@pytest.mark.parametrize("segments", [20, None])
def test_the_bed_is_adiabatic_and_conserves_atoms(mixed, segments):
    result = rx.solve_bed(mixed, CODED, NIST, rx.Bed(V_ORACLE, 100.0, segments))
    h_in = NIST.enthalpy(mixed.flows, mixed.T)
    h_out = NIST.enthalpy(result.outlet.flows, result.outlet.T)
    assert h_out == pytest.approx(h_in, rel=1e-10)
    atoms = {
        "Hydrogen": (0, 2),
        "Methane": (1, 4),
        "Benzene": (6, 6),
        "Toluene": (7, 8),
    }

    def count(flows, k):
        return sum(f * atoms[n][k] for n, f in flows.items())

    for k in (0, 1):  # carbon, hydrogen
        assert count(result.outlet.flows, k) == pytest.approx(
            count(mixed.flows, k), rel=1e-12
        )


@pytest.mark.parametrize("segments", [20, None])
def test_the_bed_is_adiabatic_at_volumes_near_the_oracles(mixed, segments):
    # 21 volumes within 1 % of the oracle's: the balance holds at each, not only at
    # V_ORACLE, because the temperature solve keeps a root it hits
    h_in = NIST.enthalpy(mixed.flows, mixed.T)
    for k in range(-10, 11):
        bed = rx.Bed(V_ORACLE * (1 + k / 1000), 100.0, segments)
        result = rx.solve_bed(mixed, CODED, NIST, bed)
        h_out = NIST.enthalpy(result.outlet.flows, result.outlet.T)
        assert h_out == pytest.approx(h_in, rel=1e-10), bed.volume


def test_the_two_rate_bases_agree_when_the_constants_are_converted(mixed):
    # a law on concentrations equals the same law on partial pressures with
    # A_p = A_c / R^1.5 and the factor T^-1.5 (the order sum is 1.5)
    on_p = rx.Reaction(
        HDA,
        "Toluene",
        rx.PowerLaw(
            2.833e7 / rx.R_GAS**1.5, 17814.0, ORDERS, "partial_pressure", beta=-1.5
        ),
    )
    for T in (861.0, 905.0):
        y = mixed.fractions()
        assert CATALYTIC.law.rate(y, T, 2450.0) == pytest.approx(
            on_p.law.rate(y, T, 2450.0), rel=1e-12
        )
    a = rx.solve_bed(mixed, CATALYTIC, NIST, rx.Bed(30.0, 50.0, 20))
    b = rx.solve_bed(mixed, on_p, NIST, rx.Bed(30.0, 50.0, 20))
    # the same equations; the beds agree to the precision of the temperature solve
    assert a.conversion == pytest.approx(b.conversion, rel=1e-8)


def test_a_limiting_reactant_with_no_order_in_the_law_is_used_up():
    # first order in toluene and no order in hydrogen, which runs out first (50 against
    # 100 kmol/h): the rate stays positive when the hydrogen is gone, and a segment that
    # would consume more than is left uses it up, as plug flow's clamp does
    law = rx.Reaction(
        HDA, "Toluene", rx.PowerLaw(2.833e7, 17814.0, {"Toluene": 1.0}, "concentration")
    )
    feed = rx.Stream({"Hydrogen": 50.0, "Toluene": 100.0}, 900.0, 2500.0)
    for volume in (1.0, 500.0):
        for segments in (20, 1, None):
            bed = rx.Bed(volume, 0.0, segments)
            result = rx.solve_bed(feed, law, NIST, bed, check_unique=True)
            assert result.conversion == pytest.approx(0.5, rel=1e-12)
            assert result.outlet.flows["Hydrogen"] == pytest.approx(0.0, abs=1e-9)
            assert result.outlet.T == pytest.approx(993.60, abs=0.005)  # the balance
    # below the volume that uses it up, the segments solve as usual and the sizing works
    assert rx.volume_for_conversion(feed, law, NIST, 0.30) == pytest.approx(
        0.3522, abs=1e-4
    )


# Hydrogen and toluene, 100 kmol/h each, at 520 C: an adiabatic well-mixed segment of
# the coded law has three steady states at volumes from about 45 to 63.155 m3 (counted
# on a grid of 20,000 points on the extent; the outlets lie inside the heat data's range)
MULTI = rx.Stream({"Hydrogen": 100.0, "Toluene": 100.0}, 520.0 + 273.15, 2500.0)


def test_check_unique_refuses_a_segment_with_several_steady_states():
    # one segment of 50 m3: X = 0.0888, 0.4560 and 0.7498
    with pytest.raises(ArithmeticError, match="more than one steady state"):
        rx.solve_bed(MULTI, CODED, NIST, rx.Bed(50.0, 0.0, 1), check_unique=True)
    # 63.153 m3, near the fold: X = 0.2033 and 0.2071, a close pair inside one cell of
    # the scan's grid, and 0.8239
    with pytest.raises(ArithmeticError, match="more than one steady state"):
        rx.solve_bed(MULTI, CODED, NIST, rx.Bed(63.153, 0.0, 1), check_unique=True)
    # a train passes the check on to each of its beds: a first bed of 10 m3 has one
    # steady state, a second of 50 m3 after it three (X = 0.10, 0.43 and 0.75 of the
    # toluene fed to it); without the check the train solves silently
    steps = [rx.Bed(10.0, 0.0, 1), rx.Bed(50.0, 0.0, 1)]
    rx.solve_train(MULTI, steps[:1], CODED, NIST, check_unique=True)
    with pytest.raises(ArithmeticError, match="more than one steady state"):
        rx.solve_train(MULTI, steps, CODED, NIST, check_unique=True)
    assert len(rx.solve_train(MULTI, steps, CODED, NIST).beds) == 2
    # outside the window there is one steady state, and the scan passes
    for volume, x in ((44.0, 0.07063), (63.16, 0.82395), (70.0, 0.84405)):
        bed = rx.Bed(volume, 0.0, 1)
        result = rx.solve_bed(MULTI, CODED, NIST, bed, check_unique=True)
        assert result.conversion == pytest.approx(x, abs=1e-5)
    # without the check the solver returns one of the three states, silently
    plain = rx.solve_bed(MULTI, CODED, NIST, rx.Bed(50.0, 0.0, 1)).conversion
    assert min(abs(plain - x) for x in (0.08876, 0.45603, 0.74977)) < 1e-4


def test_the_sizing_refuses_a_bed_with_several_steady_states():
    # As one segment, 40 % and an exit at 850 K lie on the middle branch only, at
    # volumes with three steady states: the conversion jumps from the low branch to the
    # high one near 63.1 m3, and the search ends on the jump. It raises instead of
    # returning a volume whose bed misses the target.
    with pytest.raises(ArithmeticError, match="steady state"):
        rx.volume_for_conversion(MULTI, CODED, NIST, 0.40, segments=1)
    with pytest.raises(ArithmeticError, match="steady state"):
        rx.volume_for_outlet_temperature(MULTI, CODED, NIST, 850.0, segments=1)
    with pytest.raises(ArithmeticError, match="steady state"):
        rx.size_beds_to_temperature(
            MULTI, [], CODED, NIST, 850.0, pressure_drops=[0.0], segments=1
        )
    # a bed that meets its target on the branch the solver lands on is refused too when
    # the segment has other steady states: the target is what the plain solve gives at
    # 58 m3, inside the window, and the search starts there
    x_58 = rx.solve_bed(MULTI, CODED, NIST, rx.Bed(58.0, 0.0, 1)).conversion
    with pytest.raises(ArithmeticError, match="58 m3, where a segment has more than"):
        rx.volume_for_conversion(MULTI, CODED, NIST, x_58, segments=1, volume_hint=58.0)
    # the same feed at 560 C as two segments, to 80 %: a trial bed inside the bracket
    # (30.9 m3) lands on a hotter branch, beyond the heat data's range, though the bed
    # of 31 m3 stays inside it; that is refused as a change of branch, not as a range
    hotter = rx.Stream(MULTI.flows, 560.0 + 273.15, MULTI.P)
    with pytest.raises(ArithmeticError, match="steady state changes branch"):
        rx.volume_for_conversion(hotter, CODED, NIST, 0.8, segments=2)
    # as 20 segments each has one steady state, and the bed at the answer meets 40 %
    volume = rx.volume_for_conversion(MULTI, CODED, NIST, 0.40)
    result = rx.solve_bed(MULTI, CODED, NIST, rx.Bed(volume), check_unique=True)
    assert result.conversion == pytest.approx(0.40, abs=1e-9)


# --------------------------------------------------------------------------- sizing
def test_a_hint_above_the_answer_keeps_the_tolerance_relative(mixed):
    # a hint that passes the target already is halved until the bracket is [V/2, V]
    v = rx.volume_for_conversion(
        mixed, CODED, NIST, 0.75, pressure_drop=100.0, volume_hint=1e6
    )
    assert v == pytest.approx(198.85, abs=0.005)
    # a small volume from a large hint lies within rel_tol of the root, not of the hint
    near = rx.volume_for_conversion(
        mixed, CODED, NIST, 1e-9, pressure_drop=100.0, volume_hint=1e-9
    )
    far = rx.volume_for_conversion(
        mixed, CODED, NIST, 1e-9, pressure_drop=100.0, volume_hint=1e4
    )
    assert far == pytest.approx(near, rel=1e-8)


def test_a_trial_bed_beyond_the_heat_data_counts_as_past_the_target(mixed):
    # The oracle's mixed composition at 645 C: from the default hint the search tries
    # 64 m3, whose outlet (1002.5 K) leaves the heat data's range (hydrogen's Shomate
    # fit ends at 1000 K); it bisects back into the range, to the answer's 982.5 K.
    feed = rx.Stream(mixed.flows, 645.0 + 273.15, 2500.0)
    with pytest.raises(rx.HeatDataRangeError, match="bed outlet"):
        rx.solve_bed(feed, CODED, NIST, rx.Bed(64.0, 100.0))
    v = rx.volume_for_conversion(feed, CODED, NIST, 0.75, pressure_drop=100.0)
    assert v == pytest.approx(36.9558, abs=1e-4)
    # a hint whose trials all stay inside the range gives the same volume
    assert v == pytest.approx(
        rx.volume_for_conversion(
            feed, CODED, NIST, 0.75, pressure_drop=100.0, volume_hint=40.0
        ),
        rel=1e-9,
    )
    outlet = rx.solve_bed(feed, CODED, NIST, rx.Bed(v, 100.0)).outlet
    assert outlet.T == pytest.approx(982.518, abs=1e-3)
    # the catalytic law, to an exit of 980 K: its 32 m3 trial reaches 1001.3 K
    assert rx.volume_for_outlet_temperature(
        feed, CATALYTIC, NIST, 980.0, pressure_drop=100.0
    ) == pytest.approx(16.1743, abs=1e-4)


def test_a_target_beyond_the_heat_data_is_refused(mixed):
    # 99 % on the same feed needs an outlet of 1003.0 K, above the range: the same
    # species with their range widened (the numbers unchanged) reach it at 68.83 m3
    feed = rx.Stream(mixed.flows, 645.0 + 273.15, 2500.0)
    message = "not reached by any bed whose outlet stays inside 298 to 1000 K"
    with pytest.raises(ValueError, match=message) as refusal:
        rx.volume_for_conversion(feed, CODED, NIST, 0.99, pressure_drop=100.0)
    assert not isinstance(refusal.value, rx.HeatDataRangeError)  # not a trial's outlet
    wide = rx.HeatData(
        {
            name: dataclasses.replace(species, valid_range=(250.0, 1500.0))
            for name, species in NIST.species.items()
        }
    )
    v = rx.volume_for_conversion(feed, CODED, wide, 0.99, pressure_drop=100.0)
    assert v == pytest.approx(68.827, abs=1e-3)
    assert rx.solve_bed(feed, CODED, wide, rx.Bed(v, 100.0)).outlet.T > 1000.0
    # an exit temperature beyond the range, from an inlet inside it
    warm = rx.Stream(HEATED.flows, 700.0 + 273.15, HEATED.P)
    with pytest.raises(ValueError, match=message):
        rx.volume_for_outlet_temperature(warm, CODED, NIST, 1010.0)


# --------------------------------------------------------------------------- the catalytic beds
def test_problem_13_11s_two_beds_as_20_segments_each():
    # cat_segments.py (decision 15 (1)): 29.82 + 11.19 = 41.0 m3, 76.34 % overall, the
    # second bed's inlet at 642.37 C; Turton's Table 1.7 bed: 41.5 m3
    train = rx.size_beds_to_temperature(
        HEATED, [QUENCH], CATALYTIC, NIST, 655.0 + 273.15, pressure_drops=[50.0, 50.0]
    )
    first, second = train.beds
    assert first.bed.volume == pytest.approx(29.82, abs=0.005)
    assert second.bed.volume == pytest.approx(11.19, abs=0.005)
    assert first.bed.volume + second.bed.volume == pytest.approx(41.00, abs=0.01)
    assert train.conversion("Toluene") == pytest.approx(0.7634, abs=1e-4)
    assert second.inlet.T - 273.15 == pytest.approx(642.37, abs=0.005)
    for bed in train.beds:  # each bed is sized to the 655 C maximum at its exit
        assert bed.outlet.T == pytest.approx(655.0 + 273.15, abs=1e-6)
    assert train.outlet.P == pytest.approx(2400.0)
    assert train.base_fed == pytest.approx(
        HEATED.flows["Toluene"] + QUENCH.flows["Toluene"]
    )


def test_problem_13_11s_two_beds_as_plug_flow():
    train = rx.size_beds_to_temperature(
        HEATED, [QUENCH], CATALYTIC, NIST, 655.0 + 273.15, pressure_drops=[50.0, 50.0],
        segments=None,
    )  # fmt: skip
    assert sum(b.bed.volume for b in train.beds) == pytest.approx(40.97, abs=0.01)


def test_one_catalytic_bed_fed_the_mixed_streams(mixed):
    v = rx.volume_for_conversion(
        mixed, CATALYTIC, NIST, 0.75, pressure_drop=100.0, volume_hint=10.0
    )
    assert v == pytest.approx(50.21, abs=0.01)  # cat_segments.py


def test_a_train_counts_every_side_feed_in_what_it_was_fed():
    # a side feed with 20 kmol/h of toluene, so that the conversion of all toluene fed
    # (0.357) is told apart from that of the first bed's feed alone (0.268)
    side = rx.Stream(
        {"Hydrogen": 100.0, "Methane": 0.0, "Benzene": 0.0, "Toluene": 20.0},
        400.0,
        2450.0,
    )
    train = rx.solve_train(
        HEATED, [rx.Bed(15.0, 25.0), rx.SideFeed(side), rx.Bed(10.0, 25.0)], CATALYTIC,
        NIST,
    )  # fmt: skip
    fed = {name: HEATED.flows[name] + side.flows[name] for name in NAMES}
    assert train.fed == pytest.approx(fed, rel=1e-15)
    assert train.base_fed == pytest.approx(fed["Toluene"], rel=1e-15)
    out = train.outlet.flows
    for name in NAMES:  # 1 - outlet / fed for each species fed, products included
        assert train.conversion(name) == pytest.approx(
            1.0 - out[name] / fed[name], rel=1e-12
        )
    assert train.conversion("Toluene") == pytest.approx(0.3575, abs=1e-4)
    first_feed_only = 1.0 - out["Toluene"] / HEATED.flows["Toluene"]
    assert abs(train.conversion("Toluene") - first_feed_only) > 0.05
    assert train.beds[1].inlet.P == 2450.0  # mixed at the lowest pressure
    for name in ("Water", "toluene"):  # not fed, or misspelt: refused, not 1.0
        with pytest.raises(ValueError, match="not fed"):
            train.conversion(name)


def test_three_beds_take_each_side_feed_ahead_of_its_own_bed():
    second_shot = rx.Stream(
        {n: 0.5 * f for n, f in QUENCH.flows.items()}, 330.0, 2500.0
    )
    side_feeds = [QUENCH, second_shot]
    train = rx.size_beds_to_temperature(
        HEATED, side_feeds, CATALYTIC, NIST, 655.0 + 273.15,
        pressure_drops=[20.0, 20.0, 20.0],
    )  # fmt: skip
    assert [b.bed.volume for b in train.beds] == pytest.approx(
        [29.5364, 10.8780, 8.0207], abs=1e-4
    )
    for k, side in enumerate(side_feeds):  # side feed k goes ahead of bed k + 2
        expected = rx.mix([train.beds[k].outlet, side], NIST)
        inlet = train.beds[k + 1].inlet
        assert inlet.T == pytest.approx(expected.T, rel=1e-12)
        assert inlet.P == expected.P
        assert inlet.flows == pytest.approx(expected.flows, rel=1e-12)
    assert train.beds[2].inlet.T - 273.15 == pytest.approx(648.852, abs=1e-3)
    for bed in train.beds:
        assert bed.outlet.T == pytest.approx(655.0 + 273.15, abs=1e-6)
    assert train.base_fed == pytest.approx(
        sum(s.flows["Toluene"] for s in (HEATED, QUENCH, second_shot))
    )


# The data of cat_bed.py (desk_checks_2026-11-26/turton_4th_edition_check/): the cubic
# heat capacities of Reid, Prausnitz and Poling as the desk recalled them, J/(mol K),
# and its enthalpies of formation, with Table 1.5's streams 6 and 7, plug flow at
# constant pressure. They are the desk's data, not checked here; the test checks that
# the module's equations and numerics give the desk's results on the desk's data.
RPP = rx.HeatData(
    species={
        name: rx.Species(name, hf, rx.CubicCp(*coeffs), (250.0, 1500.0))
        for name, hf, coeffs in (
            ("Hydrogen", 0.0, (27.14, 9.274e-3, -1.381e-5, 7.645e-9)),
            ("Methane", -74.87e3, (19.25, 5.213e-2, 1.197e-5, -1.132e-8)),
            ("Benzene", 82.93e3, (-33.92, 4.739e-1, -3.017e-4, 7.130e-8)),
            ("Toluene", 50.17e3, (-24.35, 5.125e-1, -2.765e-4, 4.911e-8)),
        )
    },
    source="cat_bed.py's data",
)
S6 = stream((735.4, 317.3, 7.6, 144.0), 600.0, 2500.0)
S7 = stream(
    (25.2, 16.95, 0.37, 0.04), 41.0, 2450.0
)  # bed 2 runs at 24.5 bar in cat_bed.py


def test_cat_bed_desk_results_are_reproduced_on_its_data():
    # cat_bed_output.txt: bed 1 28.63 m3 to 655 C, quench to 642.3 C, bed 2 10.40 m3,
    # 39.03 m3 in all at 75.2 % overall
    train = rx.size_beds_to_temperature(
        S6, [S7], CATALYTIC, RPP, 655.0 + 273.15, pressure_drops=[0.0, 0.0], segments=None,
        steps=800,
    )  # fmt: skip
    first, second = train.beds
    assert first.bed.volume == pytest.approx(28.63, abs=0.01)
    assert second.inlet.T - 273.15 == pytest.approx(642.3, abs=0.05)
    assert second.bed.volume == pytest.approx(10.40, abs=0.01)
    assert first.bed.volume + second.bed.volume == pytest.approx(39.03, abs=0.01)
    assert train.conversion("Toluene") == pytest.approx(0.752, abs=5e-4)
    # one bed fed streams 6 and 7 mixed, at 25 bar: 47.96 m3 (catalytic law) and
    # 170.54 m3 (Table 23.1's thermal law)
    feed = rx.mix([S6, rx.Stream(S7.flows, S7.T, 2500.0)], RPP)
    for reaction, expected in ((CATALYTIC, 47.96), (TABLE_23_1, 170.54)):
        v = rx.volume_for_conversion(
            feed, reaction, RPP, 0.75, segments=None, steps=800, volume_hint=10.0
        )
        assert v == pytest.approx(expected, abs=0.02)


# --------------------------------------------------------------------------- recycle closure
def _toluene_out(T_heated, volume):
    def run(toluene):
        heated = rx.Stream({**HEATED.flows, "Toluene": toluene}, T_heated, HEATED.P)
        feed = rx.mix([heated, QUENCH], NIST)
        return rx.solve_bed(feed, CODED, NIST, rx.Bed(volume, 100.0, 20)).outlet.flows[
            "Toluene"
        ]

    return run


# the toluene the oracle converts per hour, of which the quench brings 0.045 kmol/h
CONVERTED = HEATED.flows["Toluene"] + QUENCH.flows["Toluene"] - EFFLUENT_TOLUENE
FRESH = CONVERTED - QUENCH.flows["Toluene"]


def test_the_closure_returns_the_oracle_at_the_oracle():
    closure = rx.close_recycle(_toluene_out(HEATED.T, V_ORACLE), FRESH)
    assert closure.base_in == pytest.approx(HEATED.flows["Toluene"], abs=0.01)
    assert abs(closure.residual) < 1e-6
    assert closure.base_in - closure.base_out == pytest.approx(FRESH, abs=1e-6)


@pytest.mark.parametrize(
    ("volume", "heater_C", "hysys_pct"),
    # probe 11's closed-loop tune points and moves (verified; facts file section 13)
    [
        (180.0, 600.0, 69.61),
        (220.0, 600.0, 80.16),
        (V_ORACLE, 605.0, 82.69),
        (V_ORACLE, 595.0, 66.41),
    ],
)
def test_the_closure_follows_hysyss_closed_loop(volume, heater_C, hysys_pct):
    # The closure moves only the toluene of Heated Feed and holds the gas loop, so it
    # is a what-if, not a flowsheet: the desk's closure on other heat data came within
    # 0.55 points of these HYSYS values (search_behaviour_and_column/run2_out.txt).
    closure = rx.close_recycle(_toluene_out(heater_C + 273.15, volume), FRESH)
    x = 1 - closure.base_out / (closure.base_in + QUENCH.flows["Toluene"])
    assert abs(100 * x - hysys_pct) < 0.6


def test_the_reactor_alone_answers_more_strongly_than_the_closed_loop(mixed):
    # facts file 15.3: about 1.6 times the closed flowsheet's sensitivity to the volume
    def fixed(volume):
        return rx.solve_bed(mixed, CODED, NIST, rx.Bed(volume, 100.0, 20)).conversion

    def loop(volume):
        c = rx.close_recycle(_toluene_out(HEATED.T, volume), FRESH)
        return 1 - c.base_out / (c.base_in + QUENCH.flows["Toluene"])

    dv = 2.0
    ratio = (fixed(V_ORACLE + dv) - fixed(V_ORACLE - dv)) / (
        loop(V_ORACLE + dv) - loop(V_ORACLE - dv)
    )
    assert 1.4 < ratio < 1.9


def test_a_recovery_below_one_recycles_less():
    full = rx.close_recycle(_toluene_out(HEATED.T, V_ORACLE), FRESH, recovery=1.0)
    part = rx.close_recycle(_toluene_out(HEATED.T, V_ORACLE), FRESH, recovery=0.9)
    assert part.base_in < full.base_in
    assert abs(part.residual) < 1e-6


# --------------------------------------------------------------------------- refusals and W10
def test_a_zero_volume_bed_changes_nothing_but_the_pressure(mixed):
    result = rx.solve_bed(mixed, CODED, NIST, rx.Bed(0.0, 50.0))
    assert result.conversion == 0.0 and result.outlet.T == mixed.T
    assert result.outlet.P == mixed.P - 50.0


@pytest.mark.parametrize(
    "kwargs",
    [
        {"volume": -1.0},
        {"volume": math.inf},
        {"volume": 1.0, "pressure_drop": -5.0},
        {"volume": 1.0, "segments": 0},
        {"volume": 1.0, "segments": 2.5},
        {"volume": 1.0, "segments": True},
        {"volume": 1.0, "steps": 0},
    ],
)
def test_a_meaningless_bed_is_refused(kwargs):
    with pytest.raises(ValueError):
        rx.Bed(**kwargs)


def test_meaningless_inputs_are_refused(mixed):
    with pytest.raises(ValueError, match="pressure drop"):
        rx.solve_bed(mixed, CODED, NIST, rx.Bed(1.0, 3000.0))
    with pytest.raises(ValueError, match="no heat data"):
        rx.solve_bed(
            rx.Stream({**mixed.flows, "Water": 1.0}, mixed.T, mixed.P),
            CODED,
            NIST,
            rx.Bed(1.0),
        )
    with pytest.raises(ValueError, match="outside"):
        rx.solve_bed(rx.Stream(mixed.flows, 1100.0, mixed.P), CODED, NIST, rx.Bed(1.0))
    with pytest.raises(ValueError):
        rx.Stream({"Toluene": -1.0}, 500.0, 100.0)
    with pytest.raises(ValueError):
        rx.PowerLaw(1.0, 1.0, ORDERS, "mass_fraction")
    with pytest.raises(ValueError, match="reactant"):
        rx.Reaction(HDA, "Benzene", CODED.law)
    with pytest.raises(ValueError, match="product"):
        rx.Reaction(
            HDA,
            "Toluene",
            rx.PowerLaw(1.0, 1.0, {"Toluene": 1, "Benzene": 1}, "concentration"),
        )
    with pytest.raises(ValueError):
        rx.volume_for_conversion(mixed, CODED, NIST, 1.0)
    with pytest.raises(ValueError):
        rx.close_recycle(lambda b: b, 0.0)


def test_each_range_check_refuses_on_its_own(mixed):
    # the inlet: a bed of zero volume returns before the outlet check, so only the
    # inlet check can refuse it
    too_hot = rx.Stream(mixed.flows, 1100.0, mixed.P)
    for volume in (1.0, 0.0):
        with pytest.raises(rx.HeatDataRangeError, match="bed inlet"):
            rx.solve_bed(too_hot, CODED, NIST, rx.Bed(volume))
    # the outlet: an inlet inside the range whose bed leaves it
    warm = rx.Stream(HEATED.flows, 700.0 + 273.15, HEATED.P)
    for segments in (20, None):
        with pytest.raises(rx.HeatDataRangeError, match="bed outlet: 1059.86 K"):
            rx.solve_bed(warm, CODED, NIST, rx.Bed(100.0, 50.0, segments))
    # the mixer's inlets, alone and as a side feed in a train
    with pytest.raises(rx.HeatDataRangeError, match="mixer inlet"):
        rx.mix([rx.Stream(HEATED.flows, 1100.0, HEATED.P), QUENCH], NIST)
    shot = rx.SideFeed(rx.Stream(HEATED.flows, 1100.0, 2500.0))
    with pytest.raises(rx.HeatDataRangeError, match="mixer inlet"):
        rx.solve_train(
            rx.Stream(HEATED.flows, 873.15, 2500.0),
            [rx.Bed(1.0, 10.0), shot, rx.Bed(1.0, 10.0)],
            CODED,
            NIST,
        )


def test_a_law_that_the_module_cannot_solve_is_refused():
    with pytest.raises(ValueError, match="positive order in the base"):
        rx.Reaction(
            HDA, "Toluene", rx.PowerLaw(1.0, 1.0, {"Hydrogen": 0.5}, "concentration")
        )
    with pytest.raises(ValueError, match="positive order in the base"):
        rx.Reaction(
            HDA,
            "Toluene",
            rx.PowerLaw(1.0, 1.0, {"Toluene": 0.0, "Hydrogen": 0.5}, "concentration"),
        )
    with pytest.raises(ValueError, match="negative orders"):
        rx.PowerLaw(1.0, 1.0, {"Toluene": 1.0, "Hydrogen": -0.5}, "concentration")


def test_a_law_on_a_species_outside_the_reaction_is_refused():
    # HYSYS's 'Hydrogen' misspelt: a rate on a species that is never there would be 0
    # at every volume
    with pytest.raises(ValueError, match="H2"):
        rx.Reaction(
            HDA,
            "Toluene",
            rx.PowerLaw(1.0, 1.0, {"Toluene": 1.0, "H2": 0.5}, "concentration"),
        )
    # an inert the rate depends on is listed with coefficient 0
    inert = rx.Reaction(
        {**HDA, "Nitrogen": 0.0},
        "Toluene",
        rx.PowerLaw(1.0, 1.0, {"Toluene": 1.0, "Nitrogen": 0.5}, "concentration"),
    )
    assert inert.law.orders["Nitrogen"] == 0.5


def test_a_sizing_request_that_cannot_hold_is_refused(mixed):
    for T_out in (mixed.T - 5.0, mixed.T):  # reached at the inlet already
        with pytest.raises(ValueError, match="inlet already"):
            rx.volume_for_outlet_temperature(mixed, CATALYTIC, NIST, T_out)
    for drops in ([50.0], [50.0, 50.0, 50.0]):  # one pressure drop per bed
        with pytest.raises(ValueError, match="one pressure drop per bed"):
            rx.size_beds_to_temperature(
                HEATED, [QUENCH], CATALYTIC, NIST, 655.0 + 273.15, pressure_drops=drops
            )
    for hint in (0.0, -1.0, math.inf):
        with pytest.raises(ValueError, match="volume_hint"):
            rx.volume_for_conversion(mixed, CODED, NIST, 0.5, volume_hint=hint)


def test_an_unreachable_exit_temperature_is_refused(mixed):
    # full conversion of the toluene in this feed stops well below 1000 K
    with pytest.raises(ValueError, match="at any volume tried"):
        rx.volume_for_outlet_temperature(mixed, CATALYTIC, NIST, 990.0, volume_hint=1.0)


# The public surface, reviewed against W10: never a metric, a bound, an optimum or a
# judgement on whether a law fits the equipment. That cannot be checked by a machine:
# a new public name, constant or result member is reviewed against W10 before it is
# added to these lists, and the test fails until it is.
REVIEWED_API = [
    "R_GAS",
    "T_REF",
    "NIST_WEBBOOK",
    "CubicCp",
    "ShomateCp",
    "TableCp",
    "Species",
    "HeatData",
    "HeatDataRangeError",
    "PowerLaw",
    "Reaction",
    "Stream",
    "Bed",
    "SideFeed",
    "BedResult",
    "TrainResult",
    "RecycleClosure",
    "mix",
    "solve_bed",
    "solve_train",
    "volume_for_conversion",
    "volume_for_outlet_temperature",
    "size_beds_to_temperature",
    "close_recycle",
]
REVIEWED_MEMBERS = {
    "CubicCp": {"a", "b", "c", "d", "cp", "dh"},
    "ShomateCp": {"A", "B", "C", "D", "E", "cp", "dh"},
    "TableCp": {"points", "cp", "dh"},
    "Species": {"name", "hf", "heat_capacity", "valid_range", "source", "h", "cp"},
    "HeatData": {
        "species",
        "source",
        "valid_range",
        "require",
        "check_temperature",
        "enthalpy",
        "heat_capacity",
        "temperature",
    },
    "HeatDataRangeError": set(),
    "PowerLaw": {"A", "E_over_R", "orders", "basis", "beta", "source", "rate"},
    "Reaction": {
        "stoichiometry",
        "base",
        "law",
        "base_coefficient",
        "extent_limit",
        "advance",
    },
    "Stream": {"flows", "T", "P", "total", "fractions"},
    "Bed": {"volume", "pressure_drop", "segments", "steps"},
    "SideFeed": {"stream"},
    "BedResult": {"inlet", "outlet", "bed", "conversion", "temperatures"},
    "TrainResult": {"beds", "outlet", "base_fed", "fed", "conversion"},
    "RecycleClosure": {"base_in", "base_out", "residual"},
}
# the names the module imports (standard library only), reviewed like the rest
REVIEWED_IMPORTS = {
    "annotations",
    "math",
    "bisect_right",
    "Callable",
    "Mapping",
    "Sequence",
    "dataclass",
    "field",
    "Literal",
}
# members a class gets from these built-in bases are not the module's
BUILTIN_BASES = (object, BaseException, Exception, ValueError, ArithmeticError)


def test_the_public_api_is_the_one_reviewed_against_w10():
    assert rx.__all__ == REVIEWED_API
    # every public name the module defines is exported (a constant included), so none
    # escapes the review by being left out of __all__
    tree = ast.parse(Path(rx.__file__).read_text(encoding="utf-8"))
    defined, imported = set(), set()

    def visit(statements):
        # module-level statements, and those inside module-level if / try / with blocks
        for node in statements:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                defined.add(node.name)
            elif isinstance(node, (ast.Assign, ast.AnnAssign)):
                targets = (
                    node.targets if isinstance(node, ast.Assign) else [node.target]
                )
                defined.update(
                    n.id
                    for t in targets
                    for n in ast.walk(t)
                    if isinstance(n, ast.Name)
                )
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                imported.update((a.asname or a.name).split(".")[0] for a in node.names)
            for block in ("body", "orelse", "finalbody", "handlers"):
                if not isinstance(
                    node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
                ):
                    inner = getattr(node, block, None)
                    if isinstance(inner, list):
                        visit(
                            [s for h in inner for s in getattr(h, "body", [h])]
                            if block == "handlers"
                            else inner
                        )

    visit(tree.body)
    assert {n for n in defined if not n.startswith("_")} == set(REVIEWED_API)
    # an imported name is public too (an alias could carry a bound or an optimum)
    assert {n for n in imported if not n.startswith("_")} == REVIEWED_IMPORTS
    # the public members of every exported class, inherited ones included: methods,
    # properties and fields
    members = {}
    for name in REVIEWED_API:
        obj = getattr(rx, name)
        if isinstance(obj, type):
            own_and_inherited = {
                m
                for m in dir(obj)
                if not m.startswith("_")
                and not any(
                    m in vars(base) for base in BUILTIN_BASES if base in obj.__mro__
                )
            }
            if dataclasses.is_dataclass(obj):
                own_and_inherited |= {f.name for f in dataclasses.fields(obj)}
            members[name] = {m for m in own_and_inherited if not m.startswith("_")}
    assert members == REVIEWED_MEMBERS
    # a second tripwire on the words of W10's subjects
    words = (
        "cost",
        "capex",
        "opex",
        "tac",
        "optim",
        "bound",
        "fit",
        "metric",
        "objective",
        "score",
        "judge",
    )
    names = set(rx.__all__).union(*REVIEWED_MEMBERS.values())
    for name in names:
        assert not any(w in name.lower() for w in words), name


# --------------------------------------------------------------------------- re-verification of 2026-11-27
# Cases the re-verifiers of the code review found that no earlier test reached: each
# one fails on a mutant of the fixed module (a scan without the refinement of a grid
# minimum, a bisect-back that gives up at an out-of-range midpoint, a final check
# without the miss test).
def _equal_feed(T_C, hydrogen=100.0, toluene=100.0):
    return rx.Stream({"Hydrogen": hydrogen, "Toluene": toluene}, T_C + 273.15, 2500.0)


@pytest.mark.parametrize("volume", [52.0431, 52.0478])
def test_a_close_pair_just_above_a_fold_is_found_by_the_scan(volume):
    # one segment at 515 C: two steady states lie within one scan cell, above the lower
    # fold (52.0426 m3, X 0.631), so only the refinement of the grid minimum sees them
    with pytest.raises(ArithmeticError, match="more than one steady state"):
        rx.solve_bed(
            _equal_feed(515.0), CODED, NIST, rx.Bed(volume, 0.0, 1), check_unique=True
        )


def test_a_sizing_search_continues_past_an_out_of_range_midpoint():
    # Heated Feed at 660 C mixed with Quench Gas: the first midpoint of the bisect-back
    # (48 m3) has its outlet at 1000.7 K, outside the heat data, yet a bed inside the
    # range reaches 75 % (the false refusal of finding 8 must not come back)
    hot = rx.Stream(HEATED.flows, 660.0 + 273.15, HEATED.P)
    feed = rx.mix([hot, QUENCH], NIST)
    volume = rx.volume_for_conversion(feed, CODED, NIST, 0.75, pressure_drop=100.0)
    assert volume == pytest.approx(34.5653, abs=1e-3)
    bed = rx.solve_bed(feed, CODED, NIST, rx.Bed(volume, 100.0, 20))
    assert bed.outlet.T <= 1000.0 and bed.conversion == pytest.approx(0.75, abs=1e-6)


def test_a_search_that_ends_past_a_fold_is_refused_by_the_miss_check():
    # one segment, H2:toluene 200:100 at 540 C: the search ends just past a fold where
    # the scan sees one state, and the bed there converts 0.855, not 0.8
    with pytest.raises(ArithmeticError, match="misses the target"):
        rx.volume_for_conversion(
            _equal_feed(540.0, hydrogen=200.0), CODED, NIST, 0.8, segments=1
        )
