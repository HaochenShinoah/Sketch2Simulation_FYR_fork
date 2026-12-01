"""The search space of E3: the candidates, the held values, the one map between the unit
cube and a variable's own unit, and the one source of the seeds.

The renderings are the orchestrator's answers to session M's brief
(``orch_decisions_m_optimizer.md``, 2026-11-28, auto mode, for Haochen's confirmation):

* **Searched and held** (points 8 and 6 (d)). A candidate of ``variables.json`` whose
  ``opposed_by`` list is empty is "not searched: no modelled trade-off" (W8): it is held
  at its ``initial`` in every request, Morris rows included, and is left out of d for
  Morris, Sobol, the trust region and the model inputs. A candidate with no
  ``opposed_by`` at all is refused: the file still waits (``variables.waiting``). A
  dropped variable (screened out) is held at its ``initial`` too, the value E1's
  ``base_request`` sends (A8b: "code reads it back from the gated base case").
* **The map** (point 6 (a)). :func:`to_x` maps a unit coordinate u to a variable's own
  unit, linear or log; it clips to [lower, upper] and returns exactly ``lower`` at u = 0
  and exactly ``upper`` at u = 1, because E1 refuses any x outside the bounds and that
  refusal is the error exit. Morris, Sobol and the acquisition all go through it.
* **Seeds** (point 6). :func:`stream_seed` derives every seed from ``optimizer.seed``
  with numpy's ``SeedSequence``, one stream per phase (:data:`SEED_STREAMS`), so that a
  re-entered search with the same seed rebuilds the same requests (A12d).

numpy and the standard library only.
"""

from __future__ import annotations

import math
import numbers
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field

import numpy as np

from sketch2sim.optim.variables import OUTLET_PREFIX, VariablesFile

__all__ = [
    "SEED_STREAMS",
    "Candidate",
    "ObjectiveSpec",
    "SearchSpec",
    "Space",
    "SpaceError",
    "purity_min_entry",
    "stream_seed",
    "to_u",
    "to_x",
]

SEED_STREAMS: dict[str, int] = {"morris": 0, "sobol": 1, "densify": 2}
"""The seed streams of a search, one per phase that draws random numbers (point 6)."""


class SpaceError(ValueError):
    """A variables file, a coordinate or a bound the search space refuses."""


# -- seeds ----------------------------------------------------------------------------------


def stream_seed(seed: int, stream: str, index: int = 0) -> int:
    """The seed of one draw: ``optimizer.seed`` spawned into the named stream and the
    draw's index, as one unsigned 32-bit int (SALib, SciPy and torch all take it)."""
    if isinstance(seed, bool) or not isinstance(seed, numbers.Integral) or seed < 0:
        raise SpaceError(f"the seed must be a non-negative integer, not {seed!r}")
    if not isinstance(stream, str) or stream not in SEED_STREAMS:
        raise SpaceError(f"stream {stream!r} is none of {', '.join(SEED_STREAMS)}")
    if isinstance(index, bool) or not isinstance(index, numbers.Integral) or index < 0:
        raise SpaceError(f"the index must be a non-negative integer, not {index!r}")
    sequence = np.random.SeedSequence(
        entropy=int(seed), spawn_key=(SEED_STREAMS[stream], int(index))
    )
    return int(sequence.generate_state(1, dtype=np.uint32)[0])


# -- the map between the unit cube and a variable's unit (point 6 (a)) ------------------------


def _bounds(lower: float, upper: float, log: bool) -> tuple[float, float]:
    lo, up = float(lower), float(upper)
    if not (math.isfinite(lo) and math.isfinite(up) and lo < up):
        raise SpaceError(f"bounds must be finite with lower < upper, not [{lo}, {up}]")
    if log and not lo > 0:
        raise SpaceError(f"a log-scaled variable needs lower > 0, not {lo}")
    return lo, up


def to_x(u: float, lower: float, upper: float, log: bool = False) -> float:
    """The value at unit coordinate ``u``: linear, or log when ``log``; clipped to
    [lower, upper], exactly ``lower`` at u = 0 and exactly ``upper`` at u = 1. A ``u``
    outside [0, 1] is clipped first."""
    lo, up = _bounds(lower, upper, log)
    value = float(u)
    if not math.isfinite(value):
        raise SpaceError(f"a unit coordinate must be finite, not {value!r}")
    value = min(max(value, 0.0), 1.0)
    if value == 0.0:
        return lo
    if value == 1.0:
        return up
    span = math.log(up) - math.log(lo) if log else 0.0
    if log and span > 0:
        x = math.exp(math.log(lo) + value * span)
    else:  # linear, or log bounds whose logs round together
        x = lo * (1.0 - value) + up * value  # no overflow for finite bounds
    return min(max(x, lo), up)


def to_u(x: float, lower: float, upper: float, log: bool = False) -> float:
    """The unit coordinate of the value ``x`` (the inverse of :func:`to_x`), clipped to
    [0, 1]: exactly 0 at ``lower`` and exactly 1 at ``upper``."""
    lo, up = _bounds(lower, upper, log)
    value = float(x)
    if not math.isfinite(value):
        raise SpaceError(f"a value must be finite, not {value!r}")
    if value <= lo:
        return 0.0
    if value >= up:
        return 1.0
    span = math.log(up) - math.log(lo) if log else 0.0
    if log and span > 0:
        u = (math.log(value) - math.log(lo)) / span
    else:  # scaled first, so that the width cannot overflow
        scale = max(abs(lo), abs(up))
        u = (value / scale - lo / scale) / (up / scale - lo / scale)
    return min(max(u, 0.0), 1.0)


# -- the candidates and what the search reads of variables.json -------------------------------


@dataclass(frozen=True)
class Candidate:
    """A candidate variable: its bounds and ``initial`` in its own unit, and whether it is
    searched (a non-empty ``opposed_by``, point 8)."""

    id: str
    lower: float
    upper: float
    initial: float
    searched: bool = True

    def __post_init__(self) -> None:
        _bounds(self.lower, self.upper, False)
        initial = float(self.initial)
        if not (math.isfinite(initial) and self.lower <= initial <= self.upper):
            raise SpaceError(
                f"{self.id}: initial {self.initial!r} must lie in "
                f"[{self.lower}, {self.upper}]"
            )


@dataclass(frozen=True)
class ObjectiveSpec:
    """An objective: its id (the ledger's metric key) and its direction."""

    id: str
    direction: str = "min"

    def __post_init__(self) -> None:
        if self.direction not in ("min", "max"):
            raise SpaceError(f"{self.id}: direction must be 'min' or 'max'")


def purity_min_entry(file: VariablesFile) -> str | None:
    """The id of the file's ``purity_min`` outcome entry, or None: the purity is pinned
    unless the file holds one (plan 7.1, "Purity pinned"; schemas section 3)."""
    ids = [e.id for e in file.outcome_entries() if e.constraint.type == "purity_min"]
    if len(ids) > 1:
        raise SpaceError(f"more than one purity_min entry: {ids}")
    return ids[0] if ids else None


def _slack_ids(names: Sequence[str], field_name: str) -> tuple[str, ...]:
    if isinstance(names, (str, bytes)) or not isinstance(names, Sequence):
        raise SpaceError(f"{field_name} must be an ordered sequence of slack IDs")
    ids = tuple(names)
    if any(not isinstance(name, str) or not name.strip() for name in ids):
        raise SpaceError(f"{field_name} must contain nonblank slack IDs")
    if len(set(ids)) != len(ids):
        raise SpaceError(f"{field_name} IDs repeat")
    return ids


@dataclass(frozen=True)
class SearchSpec:
    """The search inputs and the two views of measured outcome constraints.

    Parsed variables always supply the full ordered ``required_slacks`` tuple. Only
    older direct synthetic constructors leave it unspecified (``None``). Their GP
    targets and explicitly supplied synthetic outcomes retain their declared order.
    """

    candidates: tuple[Candidate, ...]
    objectives: tuple[ObjectiveSpec, ...]
    gp_slacks: tuple[str, ...] = ()
    purity_min: str | None = None
    required_slacks: tuple[str, ...] | None = None

    def __post_init__(self) -> None:
        ids = [c.id for c in self.candidates]
        if not ids:
            raise SpaceError("a search needs at least one candidate")
        if len(set(ids)) != len(ids):
            raise SpaceError(f"candidate ids repeat: {ids}")
        if not self.searched:
            raise SpaceError("no candidate is searched: every opposed_by is empty")
        if not self.objectives:
            raise SpaceError("a search needs at least one objective")
        gp = _slack_ids(self.gp_slacks, "gp_slacks")
        object.__setattr__(self, "gp_slacks", gp)
        if self.required_slacks is not None:
            required = _slack_ids(self.required_slacks, "required_slacks")
            if not set(gp).issubset(required):
                raise SpaceError("gp_slacks must be a subset of required_slacks")
            object.__setattr__(self, "required_slacks", required)

    @classmethod
    def from_variables(cls, file: VariablesFile) -> SearchSpec:
        """The spec of a parsed file. The GP-output slacks are the outcome entries but the
        completion outlets ("not a GP output", ``constraints_outlet_brief.md``, point 5)."""
        candidates = []
        for v in file.variables:
            bounds = v.numeric_bounds()
            if bounds is None or v.initial is None or v.opposed_by is None:
                raise SpaceError(
                    f"{v.id}: its bounds, initial and opposed_by must be set before a "
                    "search (variables.waiting lists what waits)"
                )
            candidates.append(
                Candidate(v.id, bounds[0], bounds[1], v.initial, bool(v.opposed_by))
            )
        if not file.objectives:
            raise SpaceError("variables.json lists no objective")
        objectives = tuple(ObjectiveSpec(o.id, o.direction) for o in file.objectives)
        required = tuple(entry.id for entry in file.outcome_entries())
        gp = tuple(name for name in required if not name.startswith(OUTLET_PREFIX))
        return cls(tuple(candidates), objectives, gp, purity_min_entry(file), required)

    @property
    def searched(self) -> tuple[str, ...]:
        """The ids of the searched candidates, in the file's order (point 8)."""
        return tuple(c.id for c in self.candidates if c.searched)

    @property
    def not_searched(self) -> tuple[str, ...]:
        """The ids held at ``initial`` because nothing opposes them (W8)."""
        return tuple(c.id for c in self.candidates if not c.searched)

    @property
    def held(self) -> dict[str, float]:
        """Every candidate's ``initial``: the base row's x and every held value."""
        return {c.id: float(c.initial) for c in self.candidates}

    def candidate(self, variable_id: str) -> Candidate:
        for c in self.candidates:
            if c.id == variable_id:
                return c
        raise SpaceError(f"{variable_id!r} is not a candidate")


@dataclass(frozen=True)
class Space:
    """The searched candidates with the kept subset and its log flags: before screening
    every searched candidate is kept and nothing is log-scaled (E4's flags come after
    phase 0, point 6)."""

    spec: SearchSpec
    kept: tuple[str, ...] = ()
    log: frozenset[str] = field(default_factory=frozenset)

    def __post_init__(self) -> None:
        searched = self.spec.searched
        kept = self.kept or searched
        unknown = [k for k in kept if k not in searched]
        if unknown:
            raise SpaceError(f"kept {unknown} are not searched candidates")
        if len(set(kept)) != len(kept):
            raise SpaceError(f"kept ids repeat: {list(kept)}")
        if not set(self.log) <= set(kept):
            raise SpaceError(
                f"log-scaled {sorted(set(self.log) - set(kept))} are not kept"
            )
        for variable_id in self.log:
            c = self.spec.candidate(variable_id)
            _bounds(c.lower, c.upper, True)
        # the kept ids in the file's order
        object.__setattr__(self, "kept", tuple(s for s in searched if s in kept))
        object.__setattr__(self, "log", frozenset(self.log))

    @property
    def searched(self) -> tuple[str, ...]:
        return self.spec.searched

    @property
    def dropped(self) -> tuple[str, ...]:
        """The searched candidates screened out, held at ``initial`` (B3)."""
        return tuple(s for s in self.spec.searched if s not in self.kept)

    def kept_indices(self) -> list[int]:
        """The positions of the kept ids among the searched ones (the model inputs)."""
        return [i for i, s in enumerate(self.spec.searched) if s in self.kept]

    def x_from_unit(
        self,
        coords: Mapping[str, float] | Sequence[float],
        ids: Sequence[str] | None = None,
    ) -> dict[str, float]:
        """A request's x: every candidate at its held value but those named, which are
        mapped from their unit coordinates through :func:`to_x` (log where flagged).
        ``coords`` is a mapping, or a sequence over ``ids`` (default: the kept ids)."""
        if isinstance(coords, Mapping):
            named = dict(coords)
        else:
            order = tuple(self.kept if ids is None else ids)
            values = list(coords)
            if len(values) != len(order):
                raise SpaceError(
                    f"{len(values)} coordinates for {len(order)} variables"
                )
            named = dict(zip(order, values, strict=True))
        searched = set(self.spec.searched)
        x = self.spec.held
        for variable_id, u in named.items():
            if variable_id not in searched:
                raise SpaceError(f"{variable_id!r} is not searched: it is held")
            c = self.spec.candidate(variable_id)
            x[variable_id] = to_x(u, c.lower, c.upper, variable_id in self.log)
        return x

    def unit_inputs(self, x: Mapping[str, float]) -> np.ndarray:
        """The model inputs of one x: the unit coordinate of every searched candidate,
        in the file's order, the kept ones through their log flags (B3; point 11)."""
        out = []
        for variable_id in self.spec.searched:
            c = self.spec.candidate(variable_id)
            if variable_id not in x:
                raise SpaceError(f"x names no value for {variable_id!r}")
            out.append(to_u(x[variable_id], c.lower, c.upper, variable_id in self.log))
        return np.asarray(out, dtype=float)

    def unit_matrix(self, xs: Iterable[Mapping[str, float]]) -> np.ndarray:
        """:meth:`unit_inputs` of several x, one row each."""
        rows = [self.unit_inputs(x) for x in xs]
        return np.asarray(rows, dtype=float).reshape(len(rows), len(self.spec.searched))
