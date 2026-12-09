"""An adiabatic plug-flow reactor beside HYSYS (W10; plan sections 7.6 and 9.7).

A small model with its own enthalpy balance, solved as N well-mixed segments in
series (the scheme inferred for HYSYS from fits at 20 segments; see below) and as the
plug-flow limit, for one reaction with a power-law rate on partial pressures or on
concentrations. Beds can be chained with a side feed mixed in adiabatically between
them (the two catalytic beds of R-101 with Quench Gas as the cold shot of the second,
decision 15 (1)), and :func:`close_recycle` is the one-line recycle closure for
what-ifs.

Its three uses (W10): the fixture that checks a kinetic reactor block when D1
builds it (units, rate basis, energy balance, segment scheme); the starting volume
of C2's sizing rule (:func:`volume_for_conversion`, :func:`volume_for_outlet_temperature`
and, for beds sized by a stated maximum temperature such as Problem 13.11's
655 C, :func:`size_beds_to_temperature`); and effect numbers for the register and
the what-if pass. What it never gives: a metric, a bound, an optimum, or a
judgement on whether a law fits the equipment. A number computed here never
replaces a HYSYS result in a metric or in the ledger (rule 2 of the plan); nothing
here costs, optimizes or rates anything, and no function chooses a law.

The physics, stated so that a difference from HYSYS can be read: an ideal-gas
mixture; enthalpies from the standard enthalpy of formation at 298.15 K plus the
integral of the ideal-gas heat capacity (:class:`HeatData`); adiabatic, no work; a
pressure falling linearly with the volume. In the segment scheme each segment is a
well-mixed tank whose rate is evaluated at its own outlet state, its outlet pressure
included: the scheme with which three desk models matched HYSYS on probe 10's sweep at
20 segments within about 0.05 points of conversion, inferred from those fits (facts
file section 15.4). Probe 13 showed on HYSYS itself that the result depends on the
segment count, but its volume steps for 75 % at 40 and 80 segments (1.27 and 0.88 m3)
fall more slowly than 1/n, where these equations halve theirs (1.34 and 0.69 m3): the
plug-flow limit of these equations (201.6 m3 for the coded law) is not confirmed as
HYSYS's, and a number at a segment count other than 20 is this module's, not a HYSYS
value (facts file section 16). The plug-flow limit integrates the extent along the
volume (classic fourth-order Runge-Kutta). The rate law gives the rate of consumption
of the reaction's base component per unit of the volume it is written on, in
kmol/(m3 s); the volume of a :class:`Bed` is that volume (for cs4's catalytic law, the
bed volume: rate basis ``bed_volume``; a void fraction of 1 in HYSYS).

Units: flows in kmol/h (HYSYS's kgmole/h), temperatures in K, pressures in kPa,
volumes in m3, enthalpies in kJ/kmol, heat capacities in kJ/(kmol K). Standard
library only.
"""

from __future__ import annotations

import math
from bisect import bisect_right
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from typing import Literal

__all__ = [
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

R_GAS = 8.314462618  # kJ/(kmol K), which is also kPa m3/(kmol K)
T_REF = 298.15  # K, the reference temperature of the enthalpies of formation

_T_SOLVE_LOW, _T_SOLVE_HIGH = 150.0, 3000.0  # K, the bracket of the temperature solve


# --------------------------------------------------------------------------- heat data
def _poly_mul(p: list[float], q: list[float]) -> list[float]:
    out = [0.0] * (len(p) + len(q) - 1)
    for i, a in enumerate(p):
        for j, b in enumerate(q):
            out[i + j] += a * b
    return out


@dataclass(frozen=True)
class CubicCp:
    """cp = a + b T + c T^2 + d T^3 in kJ/(kmol K), T in K (the form of Reid,
    Prausnitz and Poling's polynomials)."""

    a: float
    b: float
    c: float
    d: float

    def cp(self, T: float) -> float:
        return self.a + T * (self.b + T * (self.c + T * self.d))

    def _antiderivative(self, T: float) -> float:
        return T * (self.a + T * (self.b / 2 + T * (self.c / 3 + T * self.d / 4)))

    def dh(self, T: float) -> float:
        """The integral of cp from T_REF to T, kJ/kmol."""
        return self._antiderivative(T) - self._antiderivative(T_REF)


@dataclass(frozen=True)
class ShomateCp:
    """NIST's Shomate form: cp = A + B t + C t^2 + D t^3 + E / t^2 in J/(mol K),
    which is kJ/(kmol K), with t = T / 1000."""

    A: float
    B: float
    C: float
    D: float
    E: float

    def cp(self, T: float) -> float:
        t = T / 1000.0
        return self.A + t * (self.B + t * (self.C + t * self.D)) + self.E / (t * t)

    def _antiderivative(self, T: float) -> float:
        # the integral of cp dT is 1000 times the integral of cp dt
        t = T / 1000.0
        poly = t * (self.A + t * (self.B / 2 + t * (self.C / 3 + t * self.D / 4)))
        return 1000.0 * (poly - self.E / t)

    def dh(self, T: float) -> float:
        return self._antiderivative(T) - self._antiderivative(T_REF)


@dataclass(frozen=True)
class TableCp:
    """A tabulated cp, interpolated as desk model 3 does: the cubic through the four
    table points around T (``reactor_model_3_hysys_segments/vdata_nist.py``). The
    interpolant is one cubic between two consecutive changes of that window, so the
    enthalpy is its exact integral, piece by piece."""

    points: tuple[tuple[float, float], ...]  # (T in K, cp in kJ/(kmol K)), T ascending
    _pieces: tuple = field(init=False, repr=False, compare=False)
    _starts: tuple = field(init=False, repr=False, compare=False)
    _from_ref: tuple = field(init=False, repr=False, compare=False)

    def __post_init__(self) -> None:
        xs = [float(x) for x, _ in self.points]
        if len(xs) < 4 or any(b <= a for a, b in zip(xs, xs[1:])):
            raise ValueError(
                "a cp table needs at least four strictly ascending temperatures"
            )
        n = len(xs)
        # the window starts at index lo = max(0, min(i - 1, n - 4)), where i is the last
        # node at or below T (i = 0 below the table); it changes at x_2 ... x_(n-3)
        starts = [-math.inf] + xs[2 : n - 2]
        pieces = []
        for k in range(len(starts)):
            lo = min(k, n - 4)
            nodes = self.points[lo : lo + 4]
            origin = float(nodes[0][0])
            coeffs = [0.0, 0.0, 0.0, 0.0]  # of the cubic in u = T - origin
            for j, (xj, yj) in enumerate(nodes):
                basis = [1.0]
                denominator = 1.0
                for m, (xm, _) in enumerate(nodes):
                    if m != j:
                        basis = _poly_mul(basis, [-(xm - origin), 1.0])
                        denominator *= xj - xm
                for p, value in enumerate(basis):
                    coeffs[p] += yj * value / denominator
            pieces.append((origin, tuple(coeffs)))
        object.__setattr__(self, "_pieces", tuple(pieces))
        object.__setattr__(self, "_starts", tuple(starts))
        # the integral from T_REF to the start of each piece after the first
        object.__setattr__(
            self, "_from_ref", tuple(self._walk(T_REF, s) for s in starts[1:])
        )

    def _piece(self, T: float) -> int:
        return bisect_right(self._starts, T) - 1

    def _piece_integral(self, k: int, a: float, b: float) -> float:
        origin, (c0, c1, c2, c3) = self._pieces[k]

        def anti(T: float) -> float:
            u = T - origin
            return u * (c0 + u * (c1 / 2 + u * (c2 / 3 + u * c3 / 4)))

        return anti(b) - anti(a)

    def _walk(self, a: float, b: float) -> float:
        """The integral of the interpolant from a to b, piece by piece."""
        if b < a:
            return -self._walk(b, a)
        total, x, k = 0.0, a, self._piece(a)
        while True:
            end = self._starts[k + 1] if k + 1 < len(self._starts) else math.inf
            if b <= end:
                return total + self._piece_integral(k, x, b)
            total += self._piece_integral(k, x, end)
            x, k = end, k + 1

    def cp(self, T: float) -> float:
        origin, (c0, c1, c2, c3) = self._pieces[self._piece(T)]
        u = T - origin
        return c0 + u * (c1 + u * (c2 + u * c3))

    def dh(self, T: float) -> float:
        k = self._piece(T)
        if k == 0:
            return self._walk(T_REF, T)
        return self._from_ref[k - 1] + self._piece_integral(k, self._starts[k], T)


@dataclass(frozen=True)
class Species:
    """One ideal-gas species: its standard enthalpy of formation at 298.15 K (kJ/kmol)
    and its heat capacity, with the range of temperature its data cover (K)."""

    name: str
    hf: float
    heat_capacity: CubicCp | ShomateCp | TableCp
    valid_range: tuple[float, float]
    source: str = ""

    def h(self, T: float) -> float:
        return self.hf + self.heat_capacity.dh(T)

    def cp(self, T: float) -> float:
        return self.heat_capacity.cp(T)


class HeatDataRangeError(ValueError):
    """A temperature outside the range the heat data cover (raised by
    :meth:`HeatData.check_temperature`): the heat capacities are not used beyond their
    range, so the state is refused, not extrapolated."""


@dataclass(frozen=True)
class HeatData:
    """A set of ideal-gas species, keyed by the component names HYSYS uses."""

    species: Mapping[str, Species]
    source: str = ""

    def __post_init__(self) -> None:
        for name, sp in self.species.items():
            if name != sp.name:
                raise ValueError(
                    f"species key {name!r} does not match its name {sp.name!r}"
                )

    @property
    def valid_range(self) -> tuple[float, float]:
        """The temperatures every species of the set covers."""
        low = max(sp.valid_range[0] for sp in self.species.values())
        high = min(sp.valid_range[1] for sp in self.species.values())
        return low, high

    def require(self, names) -> None:
        missing = sorted(set(names) - set(self.species))
        if missing:
            raise ValueError(
                f"no heat data for {missing}; the set holds {sorted(self.species)}"
            )

    def check_temperature(self, T: float, where: str) -> None:
        """Raises :class:`HeatDataRangeError`, naming ``where``, for a T outside the
        range every species covers (1e-9 K of slack at each end)."""
        low, high = self.valid_range
        if not low - 1e-9 <= T <= high + 1e-9:
            raise HeatDataRangeError(
                f"{where}: {T:.2f} K lies outside {low:g} to {high:g} K, the range the "
                "heat data cover"
            )

    def enthalpy(self, flows: Mapping[str, float], T: float) -> float:
        """Total enthalpy of the flows (any molar unit) at T: sum of F_i h_i(T)."""
        return sum(f * self.species[n].h(T) for n, f in flows.items() if f)

    def heat_capacity(self, flows: Mapping[str, float], T: float) -> float:
        return sum(f * self.species[n].cp(T) for n, f in flows.items() if f)

    def temperature(
        self, flows: Mapping[str, float], enthalpy: float, guess: float
    ) -> float:
        """The temperature at which the flows hold the given total enthalpy: Newton's
        method on H(T) - H, inside a bracket that it keeps (cp > 0, so H rises with T).
        A root hit exactly is returned at once, and a Newton step that lands on an edge
        of the bracket is kept (a step below an ulp lands on the edge just set), so a
        converged iterate is never bisected away."""
        low, high = _T_SOLVE_LOW, _T_SOLVE_HIGH
        T = min(max(guess, low), high)
        for _ in range(100):
            residual = self.enthalpy(flows, T) - enthalpy
            if residual == 0:
                return T
            if residual > 0:
                high = T
            else:
                low = T
            slope = self.heat_capacity(flows, T)
            step = residual / slope if slope > 0 else math.inf
            T_next = T - step
            if not low <= T_next <= high:
                T_next = 0.5 * (low + high)
            if abs(T_next - T) < 1e-10 * max(1.0, T):
                return T_next
            T = T_next
        raise ArithmeticError(
            "the temperature from the enthalpy balance did not converge"
        )


# Heat data of the NIST Chemistry WebBook: the values desk model 3 used
# (desk_checks_2026-11-26/reactor_model_3_hysys_segments/vdata_nist.py), with which that
# model gives HYSYS's 198.85 m3 for cs4's coded law as 20 segments (facts file 15.4).
# Checked against the WebBook pages on 2026-11-27 (webbook.nist.gov, gas-phase
# thermochemistry, SI units): every cp value and Shomate coefficient below matches; the
# enthalpies of formation are the WebBook entries named in each source.
_NIST = "NIST Chemistry WebBook, gas-phase thermochemistry data (checked on 2026-11-27)"
NIST_WEBBOOK = HeatData(
    species={
        "Hydrogen": Species(
            "Hydrogen",
            0.0,
            ShomateCp(33.066178, -11.363417, 11.432816, -2.772874, -0.158558),
            (298.0, 1000.0),
            f"{_NIST}: Shomate equation for 298 to 1000 K (Chase 1998); an element, so "
            "its enthalpy of formation is zero",
        ),
        "Methane": Species(
            "Methane",
            -74.87e3,
            ShomateCp(-0.703029, 108.4773, -42.52157, 5.862788, 0.678565),
            (298.0, 1300.0),
            f"{_NIST}: Shomate equation for 298 to 1300 K and the enthalpy of "
            "formation -74.87 kJ/mol (Chase 1998, the first entry of the page)",
        ),
        "Benzene": Species(
            "Benzene",
            82.93e3,
            TableCp(
                (
                    (300, 83.02),
                    (400, 113.52),
                    (500, 139.35),
                    (600, 160.09),
                    (700, 176.78),
                    (800, 190.45),
                    (900, 201.82),
                    (1000, 211.41),
                    (1100, 219.56),
                    (1200, 226.52),
                )
            ),  # fmt: skip
            (298.0, 1200.0),
            f"{_NIST}: ideal-gas cp of the Thermodynamics Research Center (1997); the "
            "enthalpy of formation 82.93 kJ/mol is the entry of Prosen, Gilmont et al. "
            "(1945); the page's first entry is 82.9 +- 0.9 kJ/mol (Roux et al. 2008)",
        ),
        "Toluene": Species(
            "Toluene",
            50.00e3,
            TableCp(
                (
                    (300, 104.4),
                    (400, 139.9),
                    (500, 170.8),
                    (600, 196.2),
                    (700, 217.0),
                    (800, 234.3),
                    (900, 248.9),
                    (1000, 261.2),
                    (1100, 271.8),
                    (1200, 280.8),
                )
            ),  # fmt: skip
            (298.0, 1200.0),
            f"{_NIST}: ideal-gas cp of Draeger (1985); the enthalpy of formation "
            "50.00 kJ/mol is the entry of Prosen, Gilmont et al. (1945); the page's "
            "first entry is 50.1 +- 1.1 kJ/mol (Roux et al. 2008)",
        ),
        "BiPhenyl": Species(
            "BiPhenyl",
            180.0e3,
            TableCp(
                (
                    (300, 167.80),
                    (400, 225.53),
                    (500, 273.62),
                    (600, 311.78),
                    (700, 342.14),
                    (800, 366.75),
                    (900, 387.07),
                    (1000, 404.06),
                    (1100, 418.42),
                    (1200, 430.64),
                )
            ),  # fmt: skip
            (298.0, 1200.0),
            f"{_NIST}: ideal-gas cp of Dorofeeva (1997, unpublished, as the page "
            "cites it); the enthalpy of formation 180 +- 3 kJ/mol, the page's average "
            "of six values",
        ),
    },
    source=_NIST,
)


# --------------------------------------------------------------------------- kinetics
@dataclass(frozen=True)
class PowerLaw:
    """r = A T^beta exp(-E_over_R / T) * prod_i x_i^order_i, in kmol per m3 of the
    volume the law is written on per second.

    ``basis`` names x: ``partial_pressure`` (x_i = y_i P in kPa, as HYSYS's kinetic
    reactions on the partial-pressure basis take it) or ``concentration`` (x_i =
    y_i P / (R T) in kmol/m3, the ideal-gas concentration). ``A`` is in the units that
    make r come out in kmol/(m3 s) for that basis. The law is data: it carries its
    source and is never chosen or changed here."""

    A: float
    E_over_R: float
    orders: Mapping[str, float]
    basis: Literal["partial_pressure", "concentration"]
    beta: float = 0.0
    source: str = ""

    def __post_init__(self) -> None:
        if self.basis not in ("partial_pressure", "concentration"):
            raise ValueError(
                f"basis must be partial_pressure or concentration, got {self.basis!r}"
            )
        if self.A < 0 or not math.isfinite(self.A):
            raise ValueError(f"A must be finite and >= 0, got {self.A!r}")
        if any(order < 0 for order in self.orders.values()):
            raise ValueError("negative orders are not supported")

    def rate(self, fractions: Mapping[str, float], T: float, P: float) -> float:
        scale = P if self.basis == "partial_pressure" else P / (R_GAS * T)
        r = self.A * math.exp(-self.E_over_R / T)
        if self.beta:
            r *= T**self.beta
        for name, order in self.orders.items():
            x = max(fractions.get(name, 0.0), 0.0) * scale
            if order:
                r *= x**order
        return r


@dataclass(frozen=True)
class Reaction:
    """One reaction: stoichiometric coefficients (negative for reactants), the base
    component whose rate of consumption the law gives, and the law. Every species the
    law has an order on is listed in the stoichiometry (an inert the rate depends on,
    with coefficient 0), so that a misspelt name is refused instead of reading as a
    species that is never there, which would make the rate 0 at every volume."""

    stoichiometry: Mapping[str, float]
    base: str
    law: PowerLaw

    def __post_init__(self) -> None:
        if self.stoichiometry.get(self.base, 0.0) >= 0:
            raise ValueError(f"the base component {self.base!r} must be a reactant")
        for name, order in self.law.orders.items():
            if order > 0 and self.stoichiometry.get(name, 0.0) > 0:
                raise ValueError(
                    f"a positive order on the product {name!r} is not supported"
                )
        if self.law.orders.get(self.base, 0.0) <= 0:
            raise ValueError("the law must have a positive order in the base component")
        unknown = sorted(set(self.law.orders) - set(self.stoichiometry))
        if unknown:
            raise ValueError(
                f"the law has orders on {unknown}, which the stoichiometry does not "
                "list (an inert the rate depends on is listed with coefficient 0)"
            )

    @property
    def base_coefficient(self) -> float:
        return -self.stoichiometry[self.base]

    def extent_limit(self, flows: Mapping[str, float]) -> float:
        """The largest extent the reactants allow (kmol per unit time of the flows)."""
        return min(
            max(flows.get(n, 0.0), 0.0) / -nu
            for n, nu in self.stoichiometry.items()
            if nu < 0
        )

    def advance(self, flows: Mapping[str, float], extent: float) -> dict[str, float]:
        out = dict(flows)
        for name, nu in self.stoichiometry.items():
            out[name] = out.get(name, 0.0) + nu * extent
        return out


# --------------------------------------------------------------------------- streams
@dataclass(frozen=True)
class Stream:
    """A gas stream: molar flows in kmol/h, T in K, P in kPa."""

    flows: Mapping[str, float]
    T: float
    P: float

    def __post_init__(self) -> None:
        if any((not math.isfinite(f)) or f < 0 for f in self.flows.values()):
            raise ValueError("molar flows must be finite and >= 0")
        if not (self.T > 0 and self.P > 0):
            raise ValueError("T and P must be positive")

    @property
    def total(self) -> float:
        return sum(self.flows.values())

    def fractions(self) -> dict[str, float]:
        total = self.total
        return {n: f / total for n, f in self.flows.items()}


def mix(streams: Sequence[Stream], heat: HeatData) -> Stream:
    """Adiabatic mixing at the lowest inlet pressure (HYSYS's default for a mixer)."""
    if not streams:
        raise ValueError("nothing to mix")
    flows: dict[str, float] = {}
    for s in streams:
        heat.require(s.flows)
        heat.check_temperature(s.T, "mixer inlet")
        for n, f in s.flows.items():
            flows[n] = flows.get(n, 0.0) + f
    enthalpy = sum(heat.enthalpy(s.flows, s.T) for s in streams)
    guess = sum(s.T * s.total for s in streams) / sum(s.total for s in streams)
    T = heat.temperature(flows, enthalpy, guess)
    return Stream(flows, T, min(s.P for s in streams))


# --------------------------------------------------------------------------- one bed
@dataclass(frozen=True)
class Bed:
    """An adiabatic bed or tube: the volume the law is written on (m3), the pressure
    drop across it (kPa, linear in the volume) and the scheme: N well-mixed segments
    (the scheme inferred for HYSYS from fits at 20 segments, HYSYS's default and cs4's
    manifest value, W2; at other counts the result is this module's, since probe 13
    found HYSYS's steps with N slower than these equations' 1/n) or ``None`` for the
    plug-flow limit of these equations, not confirmed as HYSYS's (facts file section
    16), integrated in ``steps`` Runge-Kutta steps."""

    volume: float
    pressure_drop: float = 0.0
    segments: int | None = 20
    steps: int = 400

    def __post_init__(self) -> None:
        if not (math.isfinite(self.volume) and self.volume >= 0):
            raise ValueError(f"volume must be finite and >= 0, got {self.volume!r}")
        if not (math.isfinite(self.pressure_drop) and self.pressure_drop >= 0):
            raise ValueError(
                f"pressure_drop must be finite and >= 0, got {self.pressure_drop!r}"
            )
        if self.segments is not None and (
            isinstance(self.segments, bool)
            or not isinstance(self.segments, int)
            or self.segments < 1
        ):
            raise ValueError(
                f"segments must be a whole number >= 1 or None, got {self.segments!r}"
            )
        if (
            isinstance(self.steps, bool)
            or not isinstance(self.steps, int)
            or self.steps < 1
        ):
            raise ValueError(f"steps must be a whole number >= 1, got {self.steps!r}")


@dataclass(frozen=True)
class BedResult:
    """One bed: its inlet and outlet, the conversion of the base component fed to it,
    and the temperature at each segment outlet (at each step's end for plug flow), K."""

    inlet: Stream
    outlet: Stream
    bed: Bed
    conversion: float
    temperatures: tuple[float, ...]


def _brent(
    f: Callable[[float], float], a: float, b: float, fa: float, fb: float, xtol: float
) -> float:
    """Brent's root finder on a bracket [a, b] with f(a) and f(b) of opposite sign."""
    if fa == 0:
        return a
    if fb == 0:
        return b
    if fa * fb > 0:
        raise ArithmeticError("the root is not bracketed")
    c, fc = a, fa
    d = e = b - a
    for _ in range(300):
        if fb * fc > 0:
            c, fc = a, fa
            d = e = b - a
        if abs(fc) < abs(fb):
            a, b, c = b, c, b
            fa, fb, fc = fb, fc, fb
        tol = 2 * 2.2e-16 * abs(b) + 0.5 * xtol
        m = 0.5 * (c - b)
        if abs(m) <= tol or fb == 0:
            return b
        if abs(e) >= tol and abs(fa) > abs(fb):
            s = fb / fa
            if a == c:
                p, q = 2 * m * s, 1 - s
            else:
                q, r = fa / fc, fb / fc
                p = s * (2 * m * q * (q - r) - (b - a) * (r - 1))
                q = (q - 1) * (r - 1) * (s - 1)
            if p > 0:
                q = -q
            p = abs(p)
            if 2 * p < min(3 * m * q - abs(tol * q), abs(e * q)):
                e, d = d, p / q
            else:
                d = e = m
        else:
            d = e = m
        a, fa = b, fb
        b += d if abs(d) > tol else math.copysign(tol, m)
        fb = f(b)
    raise ArithmeticError("Brent's method did not converge")


_SCAN_CELLS = 64  # cells of the scan of a segment for a second steady state


def _rises_above_zero(
    f: Callable[[float], float], a: float, b: float, sign: float, tol: float
) -> bool:
    """Whether sign * f rises above 0 inside [a, b]: a golden-section search for the
    largest value of sign * f there (taken to have one maximum in the interval),
    stopped at the first value above 0 or when the interval is narrower than tol."""
    ratio = 0.5 * (math.sqrt(5.0) - 1.0)
    c, d = b - ratio * (b - a), a + ratio * (b - a)
    gc, gd = sign * f(c), sign * f(d)
    for _ in range(200):
        if gc > 0 or gd > 0:
            return True
        if b - a <= tol:
            return False
        if gc > gd:  # the maximum lies in [a, d]
            b, d, gd = d, c, gc
            c = b - ratio * (b - a)
            gc = sign * f(c)
        else:  # in [c, b]
            a, c, gc = c, d, gd
            d = a + ratio * (b - a)
            gd = sign * f(d)
    return gc > 0 or gd > 0


def _steady_states(
    residual: Callable[[float], float], limit: float, f_limit: float
) -> int:
    """The steady states of a well-mixed segment that a scan of its residual finds: the
    zeros and sign changes on a grid of 64 cells over [0, limit]; two more for each
    extremum of the grid on the far side of 0 (a maximum below it or a minimum above it,
    the two ends included) whose golden-section refinement over the cells on either side
    crosses 0, a close pair of roots inside one cell; and the used-up state at the limit
    when the residual is negative there. A pair so close that the grid shows no
    extremum beside it is not found."""
    n = _SCAN_CELLS
    grid = [limit * k / n for k in range(n + 1)]
    values = [residual(x) for x in grid]
    count = sum(1 for v in values if v == 0)
    count += sum(1 for u, v in zip(values, values[1:]) if u * v < 0)
    tol = 1e-12 * limit
    for k, v in enumerate(values):
        beside = [values[j] for j in (k - 1, k + 1) if 0 <= j <= n]
        a, b = grid[max(k - 1, 0)], grid[min(k + 1, n)]
        if v < 0 and all(v > w for w in beside):  # a maximum of the grid below 0
            if _rises_above_zero(residual, a, b, 1.0, tol):
                count += 2
        elif v > 0 and all(v < w for w in beside):  # a minimum of the grid above 0
            if _rises_above_zero(residual, a, b, -1.0, tol):
                count += 2
    if f_limit < 0:
        count += 1
    return count


def _segment(
    flows_in: Mapping[str, float],
    T_in: float,
    P_out: float,
    volume: float,
    reaction: Reaction,
    heat: HeatData,
    check_unique: bool,
) -> tuple[dict[str, float], float]:
    """One well-mixed segment: the extent xi (kmol/s) with xi = V r(outlet state) / nu,
    or the extent limit when a reactant with no order in the law runs out while the
    rate is still positive."""
    flows_s = {n: f / 3600.0 for n, f in flows_in.items()}  # kmol/s
    enthalpy = heat.enthalpy(flows_s, T_in)
    limit = reaction.extent_limit(flows_s)
    nu = reaction.base_coefficient
    state = {"T": T_in}

    def residual(xi: float) -> float:
        out = reaction.advance(flows_s, xi)
        T = heat.temperature(out, enthalpy, state["T"])
        state["T"] = T
        total = sum(out.values())
        fractions = {n: f / total for n, f in out.items()}
        return xi - volume * reaction.law.rate(fractions, T, P_out) / nu

    if limit <= 0 or volume == 0:
        return dict(flows_in), T_in
    # At the limit a reactant is used up. With a positive order in that reactant the
    # rate is 0 there and the residual is the limit itself (> 0): a sure bracket. A law
    # with no order in it (order 0, or no entry) keeps a positive rate there, and the
    # residual can stay below 0 at both ends: the segment then uses that reactant up and
    # its extent is the limit, as plug flow's clamp has it (_plug_flow).
    f_low, f_high = residual(0.0), residual(limit)
    if check_unique and _steady_states(residual, limit, f_high) > 1:
        raise ArithmeticError("a segment has more than one steady state")
    if f_low < 0 and f_high < 0:
        xi = limit
    else:
        xi = _brent(
            residual, 0.0, limit, f_low, f_high, xtol=1e-15 * max(limit, 1e-300)
        )
    out = reaction.advance(flows_s, xi)
    T = heat.temperature(out, enthalpy, state["T"])
    return {n: max(f, 0.0) * 3600.0 for n, f in out.items()}, T


def _plug_flow(
    flows_in: Mapping[str, float],
    T_in: float,
    P_in: float,
    bed: Bed,
    reaction: Reaction,
    heat: HeatData,
) -> tuple[dict[str, float], float, tuple[float, ...]]:
    """d(xi)/dV = r / nu along the bed, RK4 in ``bed.steps`` equal steps."""
    flows_s = {n: f / 3600.0 for n, f in flows_in.items()}
    enthalpy = heat.enthalpy(flows_s, T_in)
    nu = reaction.base_coefficient
    limit = reaction.extent_limit(flows_s)
    state = {"T": T_in}

    def derivative(xi: float, v: float) -> float:
        xi = min(max(xi, 0.0), limit)
        out = reaction.advance(flows_s, xi)
        T = heat.temperature(out, enthalpy, state["T"])
        state["T"] = T
        total = sum(out.values())
        fractions = {n: f / total for n, f in out.items()}
        P = P_in - bed.pressure_drop * v / bed.volume
        return reaction.law.rate(fractions, T, P) / nu

    h = bed.volume / bed.steps
    xi, temperatures = 0.0, []
    for i in range(bed.steps):
        v = i * h
        k1 = derivative(xi, v)
        k2 = derivative(xi + 0.5 * h * k1, v + 0.5 * h)
        k3 = derivative(xi + 0.5 * h * k2, v + 0.5 * h)
        k4 = derivative(xi + h * k3, v + h)
        xi = min(max(xi + h * (k1 + 2 * k2 + 2 * k3 + k4) / 6, 0.0), limit)
        out = reaction.advance(flows_s, xi)
        state["T"] = heat.temperature(out, enthalpy, state["T"])
        temperatures.append(state["T"])
    out = reaction.advance(flows_s, xi)
    return (
        {n: max(f, 0.0) * 3600.0 for n, f in out.items()},
        state["T"],
        tuple(temperatures),
    )


def solve_bed(
    feed: Stream,
    reaction: Reaction,
    heat: HeatData,
    bed: Bed,
    *,
    check_unique: bool = False,
) -> BedResult:
    """The outlet of one adiabatic bed. ``check_unique`` scans each segment for a second
    steady state and raises ArithmeticError if it finds one (a well-mixed segment can
    have several; the scheme then depends on which one a solver lands on). The scan
    counts the sign changes of the segment's residual on a grid of 64 cells, refines
    each extremum of the grid to find a close pair of roots inside one cell (a pair
    beside which the grid shows no extremum is not found), and counts the used-up state
    at the extent limit. Raises :class:`HeatDataRangeError` when the inlet or the outlet
    lies outside the range the heat data cover."""
    names = set(feed.flows) | set(reaction.stoichiometry)
    heat.require(names)
    if bed.pressure_drop >= feed.P:
        raise ValueError("the pressure drop must be smaller than the inlet pressure")
    heat.check_temperature(feed.T, "bed inlet")
    flows = {n: float(feed.flows.get(n, 0.0)) for n in sorted(names)}
    base_in = flows[reaction.base]
    if bed.volume == 0 or base_in == 0:
        return BedResult(
            feed, Stream(flows, feed.T, feed.P - bed.pressure_drop), bed, 0.0, (feed.T,)
        )
    if bed.segments is None:
        out, T, temperatures = _plug_flow(flows, feed.T, feed.P, bed, reaction, heat)
    else:
        profile, T, out = [], feed.T, flows
        segment_volume = bed.volume / bed.segments
        for s in range(bed.segments):
            P_out = feed.P - bed.pressure_drop * (s + 1) / bed.segments
            out, T = _segment(
                out, T, P_out, segment_volume, reaction, heat, check_unique
            )
            profile.append(T)
        temperatures = tuple(profile)
    heat.check_temperature(T, "bed outlet")
    outlet = Stream(out, T, feed.P - bed.pressure_drop)
    return BedResult(
        feed, outlet, bed, 1.0 - out[reaction.base] / base_in, temperatures
    )


# --------------------------------------------------------------------------- bed trains
@dataclass(frozen=True)
class SideFeed:
    """A stream mixed in adiabatically before the next bed (a cold shot)."""

    stream: Stream


@dataclass(frozen=True)
class TrainResult:
    """Beds in series: each bed's result, the train's outlet, and what was fed to it,
    the feed and every side feed together (kmol/h)."""

    beds: tuple[BedResult, ...]
    outlet: Stream
    base_fed: float  # kmol/h of the base component fed, the side feeds included
    fed: Mapping[str, float]  # kmol/h of each species fed, the side feeds included

    def conversion(self, name: str) -> float:
        """1 - outlet / fed for a species fed to the train, of all of it fed, the side
        feeds included (as P11 and Turton's Example 1.3 count the base component's).
        Refuses a species that was not fed, a misspelt name included, instead of
        reading its absence as full conversion."""
        fed = self.fed.get(name, 0.0)
        if not fed > 0:
            raise ValueError(
                f"{name!r} was not fed to the train; it was fed "
                f"{sorted(n for n, f in self.fed.items() if f > 0)}"
            )
        return 1.0 - self.outlet.flows[name] / fed


def solve_train(
    feed: Stream,
    steps: Sequence[Bed | SideFeed],
    reaction: Reaction,
    heat: HeatData,
    *,
    check_unique: bool = False,
) -> TrainResult:
    """Beds in series, each side feed mixed in ahead of the bed that follows it.
    ``check_unique`` is passed to :func:`solve_bed` for every bed."""
    current = feed
    fed = {n: float(f) for n, f in feed.flows.items()}
    beds = []
    for step in steps:
        if isinstance(step, SideFeed):
            current = mix([current, step.stream], heat)
            for n, f in step.stream.flows.items():
                fed[n] = fed.get(n, 0.0) + f
        elif isinstance(step, Bed):
            result = solve_bed(current, reaction, heat, step, check_unique=check_unique)
            beds.append(result)
            current = result.outlet
        else:
            raise TypeError(f"a step is a Bed or a SideFeed, got {type(step).__name__}")
    return TrainResult(tuple(beds), current, fed.get(reaction.base, 0.0), fed)


# --------------------------------------------------------------------------- sizing
def _volume_for(
    feed: Stream,
    reaction: Reaction,
    heat: HeatData,
    quantity: Callable[[BedResult], float],
    target: float,
    pressure_drop: float,
    segments: int | None,
    steps: int,
    volume_hint: float,
    rel_tol: float,
) -> float:
    """The volume at which ``quantity`` (rising with the volume) reaches ``target``.

    The search doubles the volume from ``volume_hint`` while the quantity stays below
    the target, or halves it while the hint already passes it, so that the answer lies
    in a bracket [V/2, V], and closes on it with Brent's method to ``rel_tol`` times V:
    whatever the hint, the answer lies within about 2 rel_tol of the root, relatively.
    A trial bed whose outlet leaves the range the heat data cover counts as past the
    target (the outlet temperature moves away from the inlet's as the volume grows): the
    search bisects back into the range, and refuses the target when no bed inside the
    range reaches it. Inside the bracket every trial bed stays in the range while the
    outlet moves steadily with the volume; one that leaves it raises ArithmeticError.
    The answer is checked by one more solve with each segment scanned for a second
    steady state: ArithmeticError when a segment has several, or when the quantity
    there misses the target by more than 1e-6 * max(1, |target|), as it does when the
    quantity jumps past the target where a segment's steady state changes branch."""
    if not (math.isfinite(volume_hint) and volume_hint > 0):
        raise ValueError(f"volume_hint must be finite and > 0, got {volume_hint!r}")
    if not (math.isfinite(rel_tol) and rel_tol >= 0):
        raise ValueError(f"rel_tol must be finite and >= 0, got {rel_tol!r}")

    def gap(volume: float, check_unique: bool = False) -> float:
        bed = Bed(volume, pressure_drop, segments, steps)
        result = solve_bed(feed, reaction, heat, bed, check_unique=check_unique)
        return quantity(result) - target

    def gap_inside(volume: float) -> float:
        # below a bed that stays inside the heat data's range, a bed that leaves it has
        # an outlet that does not move steadily with the volume
        try:
            return gap(volume)
        except HeatDataRangeError as error:
            raise ArithmeticError(
                f"the bed at {volume:.9g} m3 leaves the range the heat data cover "
                "although a larger one stays inside it: its outlet does not move "
                "steadily with the volume (a segment whose steady state changes branch)"
            ) from error

    low, f_low = 0.0, gap(0.0)  # an inlet outside the heat data's range is refused here
    if f_low >= 0:
        raise ValueError("the target is reached at the inlet already")
    high, f_high = volume_hint, math.nan
    over = None  # a trial volume whose outlet left the range of the heat data
    for _ in range(51):  # the hint times 1, 2, 4, ... 2^50
        try:
            f_high = gap(high)
        except HeatDataRangeError:
            over = high
            break
        if f_high >= 0:
            break
        low, f_low = high, f_high
        high *= 2.0
    else:
        raise ValueError(
            "the target is not reached at any volume tried (up to 2^50 times the hint)"
        )
    while over is not None:  # bisect back into the range of the heat data
        mid = 0.5 * (low + over)
        if not low < mid < over:  # the range's edge is found to float resolution
            t_min, t_max = heat.valid_range
            raise ValueError(
                "the target is not reached by any bed whose outlet stays inside "
                f"{t_min:g} to {t_max:g} K, the range the heat data cover"
            )
        try:
            f_mid = gap(mid)
        except HeatDataRangeError:
            over = mid
            continue
        if f_mid >= 0:
            high, f_high, over = mid, f_mid, None
        else:
            low, f_low = mid, f_mid
    if low == 0.0:  # the hint passes the target already: halve down to [V/2, V]
        for _ in range(2200):  # enough to reach 0 from any float
            half = 0.5 * high
            if half == 0.0:
                break
            f_half = gap_inside(half)
            if f_half < 0:
                low, f_low = half, f_half
                break
            high, f_high = half, f_half
    volume = _brent(gap_inside, low, high, f_low, f_high, xtol=rel_tol * high)
    try:
        miss = gap(volume, check_unique=True)
    except ArithmeticError as error:
        raise ArithmeticError(
            f"the search ends at {volume:.9g} m3, where {error}"
        ) from error
    allowed = 1e-6 * max(1.0, abs(target))
    if not abs(miss) <= allowed:
        raise ArithmeticError(
            f"the search ends at {volume:.9g} m3, where the quantity misses the target "
            f"by {miss:.3g}, more than {allowed:.3g}: it jumps past the target there (a "
            f"segment whose steady state changes branch), or rel_tol {rel_tol:g} is too "
            "loose to meet it"
        )
    return volume


def volume_for_conversion(
    feed: Stream,
    reaction: Reaction,
    heat: HeatData,
    conversion: float,
    *,
    pressure_drop: float = 0.0,
    segments: int | None = 20,
    steps: int = 400,
    volume_hint: float = 1.0,
    rel_tol: float = 1e-10,
) -> float:
    """The volume of one bed at which the law converts the given fraction of the base
    component fed (the starting volume of C2's sizing rule, section 7.4).

    ``volume_hint`` is where the search starts and ``rel_tol`` the tolerance on the
    volume: whatever the hint, the answer lies within about 2 rel_tol of the root,
    relatively. The bed at the answer is solved once more and must meet the target
    within 1e-6 * max(1, |target|), so a rel_tol much looser than the default can be
    refused. Raises ValueError when the target is reached at the inlet already, when no
    volume up to 2^50 times the hint reaches it, or when no bed whose outlet stays
    inside the range the heat data cover reaches it; ArithmeticError when a segment of
    the bed at the answer has more than one steady state, when the conversion there
    misses the target (it jumps past it where a segment's steady state changes branch),
    or when a trial bed leaves the range the heat data cover although a larger one
    stays inside it (its outlet changes branch too)."""
    if not 0 < conversion < 1:
        raise ValueError(f"conversion must lie in (0, 1), got {conversion!r}")
    return _volume_for(
        feed,
        reaction,
        heat,
        lambda r: r.conversion,
        conversion,
        pressure_drop,
        segments,
        steps,
        volume_hint,
        rel_tol,
    )


def volume_for_outlet_temperature(
    feed: Stream,
    reaction: Reaction,
    heat: HeatData,
    T_out: float,
    *,
    pressure_drop: float = 0.0,
    segments: int | None = 20,
    steps: int = 400,
    volume_hint: float = 1.0,
    rel_tol: float = 1e-10,
) -> float:
    """The volume of one adiabatic bed whose exit reaches T_out, for an exothermic
    reaction: the search takes the outlet temperature to rise with the volume, and the
    check of the answer refuses it where it does not (as where a segment's steady state
    changes branch). The hint, the tolerance and the refusals are those of
    :func:`volume_for_conversion`: here T_out is refused when it lies beyond what full
    conversion of the limiting reactant reaches, or beyond what a bed whose outlet stays
    inside the range the heat data cover reaches, and the bed at the answer must meet
    T_out within 1e-6 T_out."""
    return _volume_for(
        feed,
        reaction,
        heat,
        lambda r: r.outlet.T,
        T_out,
        pressure_drop,
        segments,
        steps,
        volume_hint,
        rel_tol,
    )


def size_beds_to_temperature(
    feed: Stream,
    side_feeds: Sequence[Stream],
    reaction: Reaction,
    heat: HeatData,
    T_max: float,
    *,
    pressure_drops: Sequence[float],
    segments: int | None = 20,
    steps: int = 400,
) -> TrainResult:
    """Beds sized one after the other so that each exit reaches T_max, with side feed k
    mixed in ahead of bed k + 1 (Problem 13.11's design rule: two beds, Quench Gas as the
    cold shot of the second, 655 C at the exit of both). The conversion is a result.
    Each volume comes from :func:`volume_for_outlet_temperature`, with its refusals: a
    segment with more than one steady state at the answer, or a T_max beyond full
    conversion or beyond the range the heat data cover."""
    if len(pressure_drops) != len(side_feeds) + 1:
        raise ValueError("one pressure drop per bed: len(side_feeds) + 1 of them")
    steps_out: list[Bed | SideFeed] = []
    current = feed
    for k, drop in enumerate(pressure_drops):
        if k:
            steps_out.append(SideFeed(side_feeds[k - 1]))
            current = mix([current, side_feeds[k - 1]], heat)
        volume = volume_for_outlet_temperature(
            current,
            reaction,
            heat,
            T_max,
            pressure_drop=drop,
            segments=segments,
            steps=steps,
        )
        bed = Bed(volume, drop, segments, steps)
        steps_out.append(bed)
        current = solve_bed(current, reaction, heat, bed).outlet
    return solve_train(feed, steps_out, reaction, heat)


# --------------------------------------------------------------------------- recycle
@dataclass(frozen=True)
class RecycleClosure:
    base_in: float  # kmol/h of the base component entering the reactor
    base_out: float  # kmol/h leaving it
    residual: float  # base_in - fresh - recovery * base_out, kmol/h


def close_recycle(
    base_out_of: Callable[[float], float],
    fresh: float,
    recovery: float = 1.0,
    *,
    tol: float = 1e-9,
) -> RecycleClosure:
    """The one-line recycle closure for what-ifs: the base-component flow into the
    reactor that satisfies base_in = fresh + recovery * base_out(base_in), where
    ``base_out_of`` runs the reactor (or a bed train) with that flow in its feed and
    returns the base component it leaves unconverted. With recovery 1 the reactor
    converts exactly the fresh feed, as at a steady state that recycles all the
    unconverted base component. Everything else in the feed is whatever
    ``base_out_of`` holds it at (a what-if, not a flowsheet)."""
    if not (math.isfinite(fresh) and fresh > 0):
        raise ValueError(f"fresh must be finite and > 0, got {fresh!r}")
    if not 0 <= recovery <= 1:
        raise ValueError(f"recovery must lie in [0, 1], got {recovery!r}")

    def phi(base_in: float) -> float:
        return base_in - fresh - recovery * base_out_of(base_in)

    low = fresh
    f_low = phi(low)
    if f_low >= 0:  # nothing leaves unconverted at the fresh feed alone
        return RecycleClosure(low, base_out_of(low), f_low)
    high = 2.0 * fresh
    f_high = phi(high)
    for _ in range(40):
        if f_high > 0:
            break
        low, f_low = high, f_high
        high *= 2.0
        f_high = phi(high)
    else:
        raise ValueError(
            "no closure: the reactor converts too little of any feed tried"
        )
    base_in = _brent(phi, low, high, f_low, f_high, xtol=tol * fresh)
    base_out = base_out_of(base_in)
    return RecycleClosure(base_in, base_out, base_in - fresh - recovery * base_out)
