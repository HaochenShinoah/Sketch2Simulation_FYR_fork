"""The acceptance checker of the chain's stage ``accept`` (ACCEPTANCE.md; STRUCTURE.md,
section 2, row 6, and section 4.7; brief A-S1, intake, task 2).

``python -m sketch2sim.optim.acceptance --run-folder DIR --answers JSON --marker MD
--deadline-min N [--bench]``

It judges the case that the build stage saved, ``loop/<run_id>/built.hsc`` of the
complete build result with the greatest run id, by two lists. The blocking list (B1 to
B5) decides; the benchmark list (M1 to M6) is printed and counted and never decides. It
writes into ``accept/<run_id>/``: ``acceptance.json``, ``accepted.hsc`` (the copy that B5
saves), ``gate_inputs.json`` (the claim as checked), ``gate_record.json`` (stage 1 of the
gate with the pin) and ``gate_record_nopin.json``.

Exit codes: 0 accepted and searchable; 13 not accepted; 14 accepted, not searchable. Any
other end gives no verdict: 2 refused, 3 start refused, 4 session, 5 a protected file
changed, 8 error, 9 a HYSYS left behind, 11 wall deadline (STRUCTURE.md, 3.1, point 8).

It trusts no file that the builder wrote. Its places come from the D0 record, the fork
record and the user sheet (:func:`places_from`). ``export/gate_inputs.json`` is a claim:
its columns, Recycles, feed and product streams, component order, energy streams and extra
reads are compared with the D0 record, and its product and pin with the user sheet, before
it is used (:func:`claim_problems`); a column's condenser and reboiler energy streams, which
the D0 record cannot name, are checked by their count and by the checker's own read of the
column's flowsheet (:func:`column_energy_problems`, :meth:`LiveReader.column_energy`;
amendment 23, R6); a mismatch is "not accepted" with the reason
``gate_inputs_mismatch``. Molecular weights come only from HYSYS, through the member that a
probe has verified (:data:`MOLECULAR_WEIGHT_MEMBER`, reached by :data:`MOLECULAR_WEIGHT_PATH`);
while the registry of the tree does not hold every member of that path as verified, the
command refuses with exit 2, "molecular weights not verified", before any HYSYS start. There
is no table fallback. Both gates run with the weights that the checker read, never the
claim's, and the checked ``gate_inputs.json`` holds them; a claimed weight beyond relative
1e-6 of the read is a mismatch (with ``--bench`` only recorded), and a weight that HYSYS
does not give is a mismatch in every run (the advising session's rule of 2 December, 15:48,
amendment 16A, waiting for Haochen's word).

This module holds the checker's judgement (pure functions over plain readings) and its
command. The HYSYS side, which reads a case, is a seam (:class:`CaseReader`): the live
reader runs over an open case; the stand-in tests give readings directly. The module
holds no name of any case.
"""

from __future__ import annotations

import datetime as dt
import sys
import hashlib
import json
import math
import re
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

from sketch2sim.optim import gate

__all__ = [
    "CHECKER_VERSION",
    "EXIT_ACCEPTED",
    "EXIT_NOT_ACCEPTED",
    "EXIT_NOT_SEARCHABLE",
    "FORMAT",
    "MOLECULAR_WEIGHT_MEMBER",
    "MOLECULAR_WEIGHT_PATH",
    "CaseReader",
    "ChainInputs",
    "Line",
    "OutletPlace",
    "Places",
    "Reading",
    "check_claim",
    "claim_problems",
    "column_energy_problems",
    "d0_reads",
    "find_inputs",
    "judge",
    "outlet_flows",
    "outlet_places",
    "places_from",
    "read_key",
    "render",
]

FORMAT = "s2s-acceptance-1"
CHECKER_VERSION = "a-s1-acceptance-3"
"""3 since open point 16 of ``STRUCTURE.md`` (Haochen's word of 4 Dec): B3 also judges the
no-flow term of each outlet that D0 added and records both flows and tau. 2 since amendment
23, R6: the claim's energy streams and extra reads are compared with the D0 record
(``ACCEPTANCE.md``, section 8, entry 7); 1 judged P10-1 to P10-3 without them."""

EXIT_ACCEPTED = 0
EXIT_REFUSED = 2
EXIT_START = 3
EXIT_SESSION = 4
EXIT_PROTECTED = 5
EXIT_ERROR = 8
EXIT_LEFT_BEHIND = 9
EXIT_DEADLINE = 11
EXIT_NOT_ACCEPTED = 13
EXIT_NOT_SEARCHABLE = 14
PENDING_FILE = "acceptance.pending.json"
"""The record's name until the session has quit and the light gate has closed."""

REREAD_REL_TOL = 1e-6
"""B5: a value read again after the save and the reopen equals the value before within
this relative tolerance (the tolerance of the builder's existing save-and-reopen rule)."""

WEIGHT_REL_TOL = 1e-6
"""A claimed molecular weight equals the one the checker read from HYSYS within this
relative tolerance; it does not loosen (the advising session's rule of 2 December, 15:48:
the chain's builder reads the same verified member on the same case)."""

MOLECULAR_WEIGHT_MEMBER: tuple[str, str, str] = ("component", "MolecularWeightValue", "get")
"""The (object kind, member, access) through which the checker reads each component's
molecular weight from HYSYS: the member that probe 20 verified, as the builder's stream
named it in its note (ACCEPTANCE.md, section 4, point 3; STRUCTURE.md, section 12,
point 11). It reads the weight as a plain number (kg/kgmole)."""

MOLECULAR_WEIGHT_PATH: tuple[tuple[str, str, str], ...] = (
    ("simulation_case", "BasisManager", "get"),
    ("basis_manager", "FluidPackages.Item", "get"),
    ("fluid_package", "Components.Item", "get"),
    MOLECULAR_WEIGHT_MEMBER,
)
"""Every member on the way to a weight: the case's basis manager, its first fluid package,
the package's component by the name HYSYS stores, then the weight. The command refuses
before any HYSYS start (exit 2, "molecular weights not verified") while the registry of the
tree it runs from does not hold a verified entry for each of them (:func:`weights_unverified`)."""

SESSION_GONE_HRESULTS: frozenset[int] = frozenset(
    {
        -2147023170,  # RPC_S_CALL_FAILED
        -2147023174,  # RPC_S_SERVER_UNAVAILABLE
        -2147417848,  # RPC_E_DISCONNECTED
        -2147418111,  # RPC_E_CALL_REJECTED
        -2147417846,  # RPC_E_SERVERCALL_RETRYLATER
    }
)
"""COM's codes of a server that has gone or does not answer now. A read that raises one of
them says nothing about the case: the check ends with no verdict."""

MW_NOT_VERIFIED = "molecular weights not verified"
MISMATCH = "gate_inputs_mismatch"
GATE_NOT_RUN = "not run"
CONVERGED = "Converged"
STREAM_MEMBERS: tuple[tuple[str, str], ...] = (
    ("Temperature", "C"),
    ("Pressure", "kPa"),
    ("MolarFlow", "kgmole/h"),
)
"""The three values of a stream that B1 needs known and B5 compares after the reopen."""

HEATER_TYPES = ("heaterop",)
COOLER_TYPES = ("coolerop",)
MOVER_TYPES = ("pumpop", "compressor")
RECYCLE_TYPE = "recycle"
PURITY_SPEC_TYPE = "clmcompfracspec"
REACTOR_TYPES = frozenset(
    {"conversionreactorop", "equilibriumreactorop", "gibbsreactorop", "kineticreactorop", "pfreactorop"}
)
"""HYSYS's reactor types (the builder's list of reactor types). A case holding one of them,
or any type whose name holds "reactor" or begins with "cstr", has a reaction: M1 then
prints its numbers per component and judges none of them (ACCEPTANCE.md, section 2)."""

EXPECTED_DUTY_SIGN = {"heaterop": 1, "coolerop": 1}
"""M4's sign part (ACCEPTANCE.md, section 2): the sign that a working unit's duty has, per
unit type, read in kW through its energy stream's ``HeatFlow.GetValue`` (a heater that
heats and a cooler that cools both read a duty above zero; :data:`DUTY_SIGN_SOURCE`)."""
DUTY_SIGN_SOURCE = (
    "probe P1 of 29 Oct 2026 (its results file probe_20261029_041746.jsonl; registry entry "
    "energy_stream.HeatFlow.GetValue.call, verified): step read.A, a heater heating its feed "
    "to 600 C reads +2226.06 kW and a cooler cooling that stream from 600 to 40 C reads "
    "+2188.56 kW through their energy streams; step fail.heater_negative_duty, a heater whose "
    "outlet is set below its inlet (10 C) reads -35.96 kW"
)
"""Where :data:`EXPECTED_DUTY_SIGN` comes from: a verified read, with its source."""
COMPONENT_FLOW_UNIT = "kgmole/h"
"""M1's per-component flows are printed in this unit; HYSYS's vector reads kgmole/s
(``material_stream.ComponentMolarFlowValue.get``)."""
DUTY_ERROR_PREFIX, FLOWS_ERROR_PREFIX = "duty:", "flows:"
"""The keys of ``Reading.read_errors``: ``duty:<unit>`` (M4) and ``flows:<stream>`` (M1)."""

LOOP_DIR, D0_DIR, BASIS_DIR, ACCEPT_DIR, FORK_DIR = "loop", "d0", "basis", "accept", "fork"
UNIT_VIEW = Path("logs") / "step7_unit_view.json"
TOPOLOGY = Path("logs") / "step9_topology.json"


class AcceptanceError(Exception):
    """A refusal before any verdict (exit 2), with the reason."""


class CheckDeadline(AcceptanceError):
    """The wall deadline of the check (``--deadline-min``) is reached: no verdict (exit 11)."""


def seconds_left(deadline_at: float | None, cap: float) -> float:
    """The seconds of a HYSYS block: ``cap``, cut to what is left of the wall deadline;
    :class:`CheckDeadline` when nothing is left."""
    if deadline_at is None:
        return float(cap)
    left = deadline_at - time.monotonic()
    if left <= 0:
        raise CheckDeadline("the wall deadline of the check is reached")
    return min(float(cap), left)


def _json(path: Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha256_file(path: str | Path | None) -> str | None:
    if path is None:
        return None
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


# -- the inputs of one check ---------------------------------------------------------------


def _run_ids(stage_dir: Path) -> list[Path]:
    """The run folders of a stage, greatest run id first (a run id begins with a UTC
    time stamp, so the order of the names is the order of the runs)."""
    if not stage_dir.is_dir():
        return []
    return sorted((p for p in stage_dir.iterdir() if p.is_dir()), key=lambda p: p.name, reverse=True)


def latest_complete(stage_dir: Path, complete: Callable[[Path], bool]) -> Path | None:
    """The complete result with the greatest run id (STRUCTURE.md, 3.1: folder times are
    never used)."""
    return next((p for p in _run_ids(stage_dir) if complete(p)), None)


def _solved(folder: Path) -> bool:
    path = folder / "loop_result.json"
    if not path.is_file():
        return False
    try:
        return _json(path).get("solved") is True
    except (OSError, ValueError):
        return False


@dataclass(frozen=True)
class ChainInputs:
    """The files one check reads, found in the chain's run folder."""

    run_folder: Path
    loop: Path
    built: Path
    claim: Path
    write_log: Path | None
    d0_record: Path
    basis_block: Path | None
    unit_view: Path
    topology: Path
    answers: Path

    def hashes(self) -> dict[str, str | None]:
        return {
            "d0_record": sha256_file(self.d0_record),
            "answers": sha256_file(self.answers),
            "unit_view": sha256_file(self.unit_view),
            "topology": sha256_file(self.topology),
            "write_log": sha256_file(self.write_log),
            "basis_block": sha256_file(self.basis_block),
            "gate_inputs_claim": sha256_file(self.claim),
        }


def find_inputs(run_folder: str | Path, answers: str | Path, *, bench: bool = False) -> ChainInputs:
    """The inputs of a check, or :class:`AcceptanceError` naming what is missing. With
    ``bench`` the write log and the basis block may be absent (ACCEPTANCE.md, section 6,
    point 1)."""
    run = Path(run_folder)
    problems: list[str] = []
    loop = latest_complete(run / LOOP_DIR, _solved)
    if loop is None:
        raise AcceptanceError(f"{run / LOOP_DIR}: no build result with solved true")
    d0 = latest_complete(run / D0_DIR, lambda p: (p / "d0_record.json").is_file())
    basis = latest_complete(run / BASIS_DIR, lambda p: (p / "basis_block.json").is_file())
    built, claim = loop / "built.hsc", loop / "export" / "gate_inputs.json"
    write_log = loop / "write_log.jsonl"
    unit_view, topology = run / FORK_DIR / UNIT_VIEW, run / FORK_DIR / TOPOLOGY
    for path, what in (
        (built, "the built case"),
        (claim, "the claim export/gate_inputs.json"),
        (unit_view, "the fork record's unit view"),
        (topology, "the fork record's topology"),
        (Path(answers), "the answers file"),
    ):
        if not path.is_file():
            problems.append(f"{what} is missing: {path}")
    if d0 is None:
        problems.append(f"{run / D0_DIR}: no D0 record")
    if not bench:
        if not write_log.is_file():
            problems.append(f"the write log is missing: {write_log}")
        if basis is None:
            problems.append(f"{run / BASIS_DIR}: no basis block")
    if problems:
        raise AcceptanceError("; ".join(problems))
    return ChainInputs(
        run_folder=run,
        loop=loop,
        built=built,
        claim=claim,
        write_log=write_log if write_log.is_file() else None,
        d0_record=d0 / "d0_record.json",
        basis_block=(basis / "basis_block.json") if basis is not None else None,
        unit_view=unit_view,
        topology=topology,
        answers=Path(answers),
    )


# -- the places, from the D0 record, the fork record and the user sheet ----------------------


@dataclass(frozen=True)
class ColumnPlace:
    unit_id: str
    name: str
    feeds: tuple[str, ...]
    products: tuple[str, ...]
    purity_spec: str | None
    purity_draw: str | None = None
    """the stream at which the D0 record's purity specification draws (a pin may name it)"""


@dataclass(frozen=True)
class RecyclePlace:
    unit_id: str
    name: str
    inlet: str | None
    outlet: str | None


@dataclass(frozen=True)
class UnitPlace:
    unit_id: str
    objects: tuple[tuple[str, str], ...]
    """(HYSYS name, type name) of each object the case must hold for this unit."""


@dataclass(frozen=True)
class OutletPlace:
    """An outlet that D0 added (a ``completion.add_outlets`` item of the D0 record) and its
    no-flow term, which B3 judges at the base case (open point 16 of ``STRUCTURE.md``)."""

    term: str
    """the term's id, ``<unit id>:<port>:no_flow`` (``completion.AddedOutlet.invariant``)"""
    unit_id: str
    outlet: str
    """the added outlet's HYSYS name: the stream of the term's ``read``"""
    drawn: str
    """the drawn outlet's HYSYS name: the stream of the tolerance's ``of``"""
    factor: float
    """tau = factor x |the drawn outlet's flow|"""


@dataclass(frozen=True)
class Places:
    units: tuple[UnitPlace, ...]
    columns: tuple[ColumnPlace, ...]
    recycles: tuple[RecyclePlace, ...]
    feeds: tuple[str, ...]
    products: tuple[str, ...]
    energy_streams: tuple[str, ...]
    component_order: tuple[str, ...]
    product_stream: str | None
    product_component: str | None
    purity: float | None
    heaters: tuple[tuple[str, str, str, str | None], ...]
    """(name, type, inlet stream, outlet stream) of each heater and cooler."""
    movers: tuple[tuple[str, str, str, str], ...]
    """(name, type, inlet stream, outlet stream) of each pump and compressor."""
    stream_names: tuple[str, ...] = ()
    """every material stream of the D0 record's operations (the lookup's names)"""
    operation_names: tuple[str, ...] = ()
    problems: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    """Places that the inputs do not give, by the id of the line that needs them (B3:
    the units; B4: the product); each fails that line."""
    removed_units: tuple[str, ...] = ()
    """units of the fork record that D0 removed as a logged change (a substitution's
    ``removed.units`` other than its own unit): B3 does not look for them"""
    heater_energy: Mapping[str, str | None] = field(default_factory=dict)
    """each heater's and cooler's one energy stream, as the D0 record's operations name it
    (None when they name none or several): M4 reads the unit's duty through it"""
    has_reaction: bool = False
    """whether an operation of the D0 record is a reactor (:func:`is_reactor_type`): M1
    then judges no component's balance (ACCEPTANCE.md, section 2)"""
    reads: tuple[tuple[Any, ...], ...] = ()
    """the D0 record's read terms (:func:`d0_reads`): the claim's ``extra_reads``
    (amendment 23, R6 (c))"""
    outlets: tuple[OutletPlace, ...] = ()
    """the outlets that D0 added, with their no-flow terms (:func:`outlet_places`): B3
    reads both flows of each and judges the term"""


def is_reactor_type(kind: Any) -> bool:
    """A reactor of HYSYS: one of :data:`REACTOR_TYPES`, or a type whose name holds
    "reactor" or begins with "cstr" (wider than the list, so that a reactor type the list
    lacks makes M1 print numbers instead of judging them)."""
    text = str(kind or "").lower()
    return text in REACTOR_TYPES or "reactor" in text or text.startswith("cstr")


def _streams(op: Mapping[str, Any], key: str) -> list[str]:
    energy = set(op.get("energy") or ())
    return [s for s in op.get(key) or () if s not in energy]


def _normalized(text: Any) -> str:
    return "".join(ch for ch in str(text).lower() if ch.isascii() and ch.isalnum())


def sheet_stream_key(streams: Mapping[str, Any], label: Any) -> str | None:
    """The D0 record's stream key for a stream label of the user sheet, by the chain's
    rule, exactly as the builder resolves it (``spec_loop.d0_driver.match_stream``): the
    key itself; else the key ``S<label>`` (the fork keys a stream that the drawing numbers
    as ``S`` and its number); else the first key, in the record's order, whose stream name
    equals the label once both are lower-cased and kept to letters and digits; None when
    nothing matches. A test compares the two functions wherever both are on the tree, so
    that they cannot drift apart (the checker imports no line of the builder)."""
    if label is None:
        return None
    for candidate in (str(label), f"S{label}"):
        if candidate in streams:
            return candidate
    want = _normalized(label)
    for key, entry in streams.items():
        if isinstance(entry, Mapping) and _normalized(entry.get("hysys_name", "")) == want:
            return key
    return None


def read_key(read: Any) -> tuple[Any, ...] | None:
    """A read as the claim's ``extra_reads`` and the D0 record's read terms are compared:
    (object, name, member, unit, components); None for a value that is no read (amendment
    23, 23.11, item 3, R6 (c))."""
    if isinstance(read, Mapping):
        get = read.get
    elif hasattr(read, "member"):

        def get(key: str) -> Any:
            return getattr(read, key, None)

    else:
        return None
    components = get("components")
    return (
        get("object"),
        get("name"),
        get("member"),
        get("unit"),
        tuple(components) if components else None,
    )


def d0_reads(d0_record: Mapping[str, Any]) -> tuple[tuple[Any, ...], ...]:
    """Every ``read``, ``total``, ``parts`` item and relative ``tolerance.of`` of the
    invariant terms of the D0 record's ``completion.substitute_units`` and
    ``completion.add_outlets``, each once, in the record's order (:func:`read_key`): the
    reads that the builder's claim names as ``extra_reads`` (amendment 23, R6 (c))."""
    completion = d0_record.get("completion") if isinstance(d0_record, Mapping) else None
    found: list[tuple[Any, ...]] = []
    for block in ("substitute_units", "add_outlets"):
        items = completion.get(block) if isinstance(completion, Mapping) else None
        for item in items if isinstance(items, list) else ():
            terms = item.get("invariant") if isinstance(item, Mapping) else None
            for term in terms if isinstance(terms, list) else ():
                if not isinstance(term, Mapping):
                    continue
                tolerance = term.get("tolerance")
                relative = isinstance(tolerance, Mapping) and tolerance.get("rule") == "relative"
                parts = term.get("parts")
                for read in (
                    term.get("read"),
                    term.get("total"),
                    *(parts if isinstance(parts, list) else ()),
                    tolerance.get("of") if relative else None,
                ):
                    key = read_key(read) if isinstance(read, Mapping) else None
                    if key is not None and key not in found:
                        found.append(key)
    return tuple(found)


OUTLET_FLOW = ("stream", "MolarFlow", "kgmole/h")
"""(object, member, unit) of both reads of an added outlet's no-flow term: the outlet's
flow and the drawn outlet's (``completion.AddedOutlet.invariant``; ``variables.OUTLET_READ``)."""


def _outlet_flow_read(read: Any) -> str | None:
    """The stream's name when ``read`` reads a stream's whole ``MolarFlow`` in kgmole/h (no
    ``components``, as ``variables`` holds it); None otherwise."""
    if not isinstance(read, Mapping) or read.get("components") is not None:
        return None
    if (read.get("object"), read.get("member"), read.get("unit")) != OUTLET_FLOW:
        return None
    name = read.get("name")
    return name if isinstance(name, str) and name else None


def _finite_above_zero(value: Any) -> bool:
    """Whether a value is a finite number above 0 (a bool is not one, nor an integer too
    large for a float)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return False
    try:
        return math.isfinite(float(value)) and value > 0
    except OverflowError:
        return False


def outlet_places(d0_record: Mapping[str, Any]) -> tuple[tuple[OutletPlace, ...], tuple[str, ...]]:
    """The outlets that D0 added, from the D0 record's ``completion.add_outlets`` items
    (open point 16 of ``STRUCTURE.md``), and the problems of the items that B3 cannot
    judge. Each item has exactly one term of kind ``read`` and form ``zero`` whose ``when``
    holds ``every_point`` (the term that ``variables.outlet_entry`` writes the search's
    entry from): it has an id, its ``read`` is the outlet's ``MolarFlow`` in kgmole/h, and
    its tolerance is relative, with a finite factor above 0, to the ``MolarFlow`` in
    kgmole/h of the drawn outlet (the ``of``). An item that breaks this is a problem of B3,
    so the case is not accepted (exit 13)."""
    completion = d0_record.get("completion") if isinstance(d0_record, Mapping) else None
    items = completion.get("add_outlets") if isinstance(completion, Mapping) else None
    if items is None:
        return (), ()
    if not isinstance(items, list):
        return (), ("the D0 record's completion.add_outlets is not a list",)
    found: list[OutletPlace] = []
    problems: list[str] = []
    for i, item in enumerate(items):
        if not isinstance(item, Mapping):
            problems.append(f"add_outlets.{i}: not an object")
            continue
        label = f"add_outlets.{i} ({item.get('unit_id')}:{item.get('port')})"
        terms = item.get("invariant")
        flows = [
            t
            for t in (terms if isinstance(terms, list) else ())
            if isinstance(t, Mapping)
            and t.get("kind") == "read"
            and t.get("form") == "zero"
            and isinstance(t.get("when"), (list, tuple))
            and "every_point" in t["when"]
        ]
        if len(flows) != 1:
            problems.append(
                f"{label}: {len(flows)} no-flow terms (kind read, form zero, when every_point), not one"
            )
            continue
        term = flows[0]
        outlet = _outlet_flow_read(term.get("read"))
        tolerance = term.get("tolerance")
        relative = isinstance(tolerance, Mapping) and tolerance.get("rule") == "relative"
        drawn = _outlet_flow_read(tolerance.get("of")) if relative else None
        factor = tolerance.get("factor") if relative else None
        wrong = []
        if not (isinstance(term.get("id"), str) and term["id"]):
            wrong.append("it has no id")
        if outlet is None or outlet != item.get("hysys_name"):
            wrong.append("its read is not the added outlet's MolarFlow in kgmole/h")
        if drawn is None:
            wrong.append("its tolerance is not relative to a stream's MolarFlow in kgmole/h")
        if not _finite_above_zero(factor):
            wrong.append(f"its factor {factor!r} is not a finite number above 0")
        if wrong:
            problems.append(f"{label}: the term {term.get('id')!r}: " + "; ".join(wrong))
            continue
        found.append(OutletPlace(str(term.get("id")), str(item.get("unit_id")), outlet, drawn, float(factor)))
    return tuple(found), tuple(problems)


def places_from(d0_record: Mapping[str, Any], unit_view: Mapping[str, Any], answers: Mapping[str, Any]) -> Places:
    """The places of the check (ACCEPTANCE.md, section 4, point 3). Feeds and products of
    the flowsheet are the streams that the D0 record's read-back operations feed and never
    produce, and produce and never feed; energy streams are left out."""
    problems: dict[str, list[str]] = {"B3": [], "B4": []}
    table = d0_record.get("handle_table") or {}
    operations: Mapping[str, Any] = d0_record.get("structure_operations") or {}
    produced = {s for op in operations.values() for s in _streams(op, "products")}
    fed = {s for op in operations.values() for s in _streams(op, "feeds")}
    energy = sorted({s for op in operations.values() for s in op.get("energy") or ()})
    # the units of the fork record, each as the objects the handle table gives
    units: list[UnitPlace] = []
    records = unit_view.get("units_unit_view") if isinstance(unit_view, Mapping) else None
    if not isinstance(records, list):
        problems["B3"].append("the fork record's unit view has no units_unit_view list")
        records = []
    handles = table.get("units") or {}
    removed = sorted(
        {
            str(unit)
            for entry in (d0_record.get("completion") or {}).get("substitute_units") or ()
            if isinstance(entry, Mapping)
            for unit in ((entry.get("removed") or {}).get("units") or ())
            if str(unit) != str(entry.get("unit_id"))
        }
    )
    for record in records:
        uid = record.get("unit_id") if isinstance(record, Mapping) else None
        entry = handles.get(uid) if uid is not None else None
        if not isinstance(entry, Mapping):
            if str(uid) in removed:  # "apart from logged D0 changes" (B3)
                continue
            problems["B3"].append(f"the fork record's unit {uid!r} has no handle in the D0 record")
            continue
        if isinstance(entry.get("objects"), list):
            objects = tuple((o.get("hysys_name"), o.get("type")) for o in entry["objects"])
        else:
            objects = ((entry.get("hysys_name"), entry.get("type")),)
        units.append(UnitPlace(str(uid), objects))
    # the columns, with the product purity specification the D0 record names
    product = answers.get("product") if isinstance(answers, Mapping) else None
    product = product if isinstance(product, Mapping) else {}
    label, component = product.get("stream"), product.get("component")
    streams = table.get("streams") or {}
    key = sheet_stream_key(streams, label)
    stream_entry = streams.get(key) if key is not None else None
    product_stream = stream_entry.get("hysys_name") if isinstance(stream_entry, Mapping) else None
    if product_stream is None:
        problems["B4"].append(f"the sheet's product stream {label!r} has no handle in the D0 record")
    purity_entry = product.get("purity")
    purity = purity_entry.get("value") if isinstance(purity_entry, Mapping) else None
    if not (isinstance(purity, (int, float)) and not isinstance(purity, bool) and 0 < purity < 1):
        problems["B4"].append("the sheet's product purity is not a mole fraction between 0 and 1")
        purity = None
    elif isinstance(purity_entry, Mapping) and purity_entry.get("basis") not in (None, "mole"):
        problems["B4"].append("the sheet's product purity is not on a mole basis")
    columns: list[ColumnPlace] = []
    for uid, column in (d0_record.get("columns") or {}).items():
        name = column.get("hysys_name")
        op = operations.get(name) or {}
        # B4: "the component-fraction specification on the product component, as the D0
        # record's columns names it"; its draw may be a column product upstream of the
        # sheet's product stream (a product cooler between), so the draw is not tested
        specs = [
            s
            for s in column.get("specs") or ()
            if s.get("type") == PURITY_SPEC_TYPE and component in (s.get("component") or ())
        ]
        columns.append(
            ColumnPlace(
                str(uid),
                str(name),
                tuple(_streams(op, "feeds")),
                tuple(_streams(op, "products")),
                specs[0].get("name") if len(specs) == 1 else None,
                specs[0].get("draw") if len(specs) == 1 else None,
            )
        )
    recycles = []
    for uid, recycle in (d0_record.get("recycles") or {}).items():
        name = recycle.get("hysys_name")
        op = operations.get(name) or {}
        feeds, outs = _streams(op, "feeds"), _streams(op, "products")
        recycles.append(
            RecyclePlace(
                str(uid),
                str(name),
                feeds[0] if len(feeds) == 1 else None,
                outs[0] if len(outs) == 1 else None,
            )
        )
    heaters, movers, heater_energy = [], [], {}
    for name, op in operations.items():
        kind = op.get("type")
        feeds, outs = _streams(op, "feeds"), _streams(op, "products")
        if kind in HEATER_TYPES + COOLER_TYPES and feeds and outs:
            heaters.append((name, kind, feeds[0], outs[0]))
            own = list(op.get("energy") or ())
            heater_energy[name] = own[0] if len(own) == 1 else None
        elif kind in MOVER_TYPES and feeds and outs:
            movers.append((name, kind, feeds[0], outs[0]))
    outlets, outlet_problems = outlet_places(d0_record)
    problems["B3"].extend(outlet_problems)
    return Places(
        units=tuple(units),
        columns=tuple(columns),
        recycles=tuple(recycles),
        feeds=tuple(sorted(fed - produced)),
        products=tuple(sorted(produced - fed)),
        energy_streams=tuple(energy),
        component_order=tuple(d0_record.get("component_order") or ()),
        product_stream=product_stream,
        product_component=component,
        purity=purity,
        heaters=tuple(heaters),
        movers=tuple(movers),
        stream_names=tuple(sorted(fed | produced)),
        operation_names=tuple(operations),
        problems={k: tuple(v) for k, v in problems.items()},
        removed_units=tuple(removed),
        heater_energy=heater_energy,
        has_reaction=any(is_reactor_type(op.get("type")) for op in operations.values()),
        reads=d0_reads(d0_record),
        outlets=outlets,
    )


# -- the claim ---------------------------------------------------------------------------


def pin_purity_differs(claim: gate.GateInputs, places: Places) -> bool:
    pin = claim.pin
    return pin is not None and (
        places.purity is None or not math.isclose(pin.value, places.purity, rel_tol=0, abs_tol=1e-12)
    )


def pin_purity_record(claim: gate.GateInputs | None, places: Places, *, bench: bool) -> dict[str, Any] | None:
    """``inputs.pin_purity`` of ``acceptance.json``: the claim's pin purity, the sheet's,
    their difference, and whether it counts as a mismatch (``ACCEPTANCE.md``, section 8,
    entry 4: with ``--bench`` a difference is recorded and not counted)."""
    if claim is None or claim.pin is None:
        return None
    sheet = places.purity
    return {
        "claim": claim.pin.value,
        "sheet": sheet,
        "difference": None if sheet is None else claim.pin.value - sheet,
        "counted": pin_purity_differs(claim, places) and not bench,
    }


def claim_problems(claim: gate.GateInputs, places: Places, *, bench: bool = False) -> list[str]:
    """Where the builder's ``export/gate_inputs.json`` differs from the D0 record and the
    user sheet (ACCEPTANCE.md, section 4, point 3). Molecular weights are compared with the
    weights read from HYSYS by :func:`weight_problems`. With ``bench``, a pin purity that
    is not the sheet's is recorded and not counted (``ACCEPTANCE.md``, section 8, entry 4);
    every other difference counts, the pin's stream and component among them."""
    problems = []
    want_columns = {c.name: (sorted(c.feeds), sorted(c.products)) for c in places.columns}
    got_columns = {c.name: (sorted(c.feeds), sorted(c.products)) for c in claim.columns}
    if want_columns != got_columns:
        problems.append(f"columns: the claim gives {got_columns}, the D0 record {want_columns}")
    want_recycles = {r.name: (r.inlet, r.outlet) for r in places.recycles}
    got_recycles = {r.name: (r.inlet, r.outlet) for r in claim.recycles}
    if want_recycles != got_recycles:
        problems.append(
            f"recycles: the claim gives {got_recycles}, the D0 record {want_recycles}"
        )
    for what, got, want in (
        ("feeds", sorted(claim.feeds), list(places.feeds)),
        ("products", sorted(claim.products), list(places.products)),
    ):
        if got != want:
            problems.append(f"{what}: the claim gives {got}, the D0 record {want}")
    if tuple(claim.component_order) != places.component_order:
        problems.append(
            f"component order: the claim gives {list(claim.component_order)}, the D0 "
            f"record {list(places.component_order)}"
        )
    if (claim.product.stream, claim.product.component) != (
        places.product_stream,
        places.product_component,
    ):
        problems.append(
            f"product: the claim gives {claim.product.stream!r} / {claim.product.component!r}, "
            f"the sheet {places.product_stream!r} / {places.product_component!r}"
        )
    pin = claim.pin
    if pin is None:
        problems.append("pin: the claim gives none")
    elif (
        pin.stream not in {places.product_stream, *(c.purity_draw for c in places.columns if c.purity_draw)}
        or pin.component != places.product_component
        or places.purity is None
        or (pin_purity_differs(claim, places) and not bench)
    ):
        problems.append(
            f"pin: the claim gives {pin.stream!r} / {pin.component!r} / {pin.value!r}, the "
            f"sheet {places.product_stream!r} / {places.product_component!r} / {places.purity!r}"
        )
    # R6 (amendment 23, 23.1, point 3, and the ruling of about 00:30, 23.11, item 3): (a)
    # the main flowsheet's energy streams are the D0 record's set; (b) beyond it, at most
    # two names for each column of the D0 record (a column's condenser and reboiler, which
    # stage D0 cannot name: it runs before the column is built), none with no column, and
    # each shown by the read of one column's own flowsheet (column_energy_problems, after
    # LiveReader.column_energy): a stated limit, checked by count and by that read, not by
    # name against the D0 record; (c) the extra reads are the D0 record's read terms
    main = set(places.energy_streams)
    claimed = set(claim.energy_streams)
    left_out = sorted(main - claimed)
    if left_out:
        problems.append(f"energy streams: the claim leaves out {left_out} of the D0 record")
    beyond = sorted(claimed - main)
    if beyond and not places.columns:
        problems.append(
            f"energy streams: the claim names {beyond}, which no operation of the D0 record "
            "holds, and the D0 record has no column"
        )
    elif len(beyond) > 2 * len(places.columns):
        problems.append(
            f"energy streams: the claim names {beyond} beyond the D0 record's set, more than "
            f"two for each of its {len(places.columns)} column(s)"
        )
    want = set(places.reads)
    got = {read_key(r) for r in claim.extra_reads}
    if got != want:
        problems.append(
            f"extra reads: the claim gives {sorted(got - want, key=repr)} beyond the D0 "
            f"record's read terms and leaves out {sorted(want - got, key=repr)}"
        )
    return problems


def beyond_main(claim: gate.GateInputs, places: Places) -> list[str]:
    """The claim's energy streams that no operation of the D0 record's main flowsheet
    holds, sorted: each must be shown by the read of one column's own flowsheet (R6 (b))."""
    return sorted(set(claim.energy_streams) - set(places.energy_streams))


def column_energy_problems(found: Mapping[str, Sequence[str]]) -> list[str]:
    """R6 (b) after the read (amendment 23, 23.11, item 3): ``found`` gives, for each
    claimed energy stream beyond the D0 record's set, the columns whose own flowsheet the
    read found it in (:meth:`LiveReader.column_energy`). Each must be in exactly one
    column's flowsheet, and no column may hold more than two such names (its condenser
    and its reboiler); each difference is a mismatch."""
    problems = []
    nowhere = sorted(name for name, columns in found.items() if not columns)
    if nowhere:
        problems.append(f"energy streams: the read finds {nowhere} in no column's flowsheet")
    several = {name: sorted(columns) for name, columns in sorted(found.items()) if len(columns) > 1}
    if several:
        problems.append(
            f"energy streams: the read finds {several} in more than one column's flowsheet"
        )
    held: dict[str, list[str]] = {}
    for name, columns in sorted(found.items()):
        if len(columns) == 1:
            held.setdefault(columns[0], []).append(name)
    for column, names in sorted(held.items()):
        if len(names) > 2:
            problems.append(
                f"energy streams: the read finds {names} in the flowsheet of column "
                f"{column!r}, more than two"
            )
    return problems


def tree_registry() -> Any:
    """The registry of the tree this module runs from; :class:`AcceptanceError` (exit 2,
    no traceback) when it cannot be read."""
    from sketch2sim.optim.hysys.com_facts import load_registry

    try:
        return load_registry()
    except Exception as error:  # noqa: BLE001 - RegistryError, OSError, a JSON error
        raise AcceptanceError(
            f"{MW_NOT_VERIFIED}: the registry cannot be read: {type(error).__name__}: {error}"
        ) from None


def weights_unverified(registry: Any = None) -> list[str]:
    """One line for each member of :data:`MOLECULAR_WEIGHT_PATH` that no verified entry of
    the registry covers (the registry of the tree this module runs from when None). The
    command reads no weight, and starts no HYSYS, while this list is not empty."""
    registry = tree_registry() if registry is None else registry
    return list(registry.check(MOLECULAR_WEIGHT_PATH))


def weights_source(registry: Any = None) -> str:
    """The id of the registry's verified entry of :data:`MOLECULAR_WEIGHT_MEMBER`, written
    as ``inputs.molecular_weights_source`` (ACCEPTANCE.md, section 5)."""
    registry = tree_registry() if registry is None else registry
    return str(registry.require_verified(*MOLECULAR_WEIGHT_MEMBER)[0].id)


def session_failure(error: BaseException) -> bool:
    """True for a COM error whose HRESULT, or HYSYS's own code in its ``excepinfo``, says
    that the server has gone or does not answer now (:data:`SESSION_GONE_HRESULTS`)."""
    info = getattr(error, "excepinfo", None)
    scode = info[5] if isinstance(info, tuple) and len(info) > 5 else None
    return getattr(error, "hresult", None) in SESSION_GONE_HRESULTS or scode in SESSION_GONE_HRESULTS


def no_verdict(error: BaseException) -> bool:
    """True when ``error`` says nothing about the case: a ``SessionError`` of the session (a
    timeout among them: the deadline killed its HYSYS) or a COM error of a lost server."""
    try:
        from sketch2sim.optim.hysys.session import SessionError
    except ImportError:  # pragma: no cover - the session module is part of this tree
        return session_failure(error)
    return isinstance(error, SessionError) or session_failure(error)


def weight_problems(
    claim: gate.GateInputs, weights: Mapping[str, float], *, bench: bool = False
) -> list[str]:
    """The claim's molecular weights against those read from HYSYS. A component whose
    weight HYSYS does not give is a mismatch in every run. A claimed weight beyond
    :data:`WEIGHT_REL_TOL` of the read is a mismatch: the chain's builder reads the same
    verified member on the same case, so a difference means that its weight was not read
    from the case. With ``--bench`` (a claim made without HYSYS) that difference is only
    recorded (:func:`weight_comparison`). The rule of the advising session of 2 December,
    15:48 (amendment 16A)."""
    problems = []
    for component in claim.component_order:
        got, read = claim.molecular_weights.get(component), weights.get(component)
        if read is None:
            problems.append(f"molecular weight of {component!r}: not read from HYSYS")
        elif not bench and (got is None or not math.isclose(got, read, rel_tol=WEIGHT_REL_TOL)):
            problems.append(
                f"molecular weight of {component!r}: the claim gives {got!r}, HYSYS {read!r}"
            )
    return problems


def weight_comparison(claim: gate.GateInputs, weights: Mapping[str, float]) -> dict[str, dict[str, Any]]:
    """``inputs.molecular_weights_claim`` of ``acceptance.json``: per claimed component, the
    claim's weight, its relative difference from the weight read (None when not read), and
    which weight the gates use (``read``; ``claim`` for a component whose weight HYSYS did not
    give)."""
    out: dict[str, dict[str, Any]] = {}
    for component in claim.component_order:
        got, read = claim.molecular_weights.get(component), weights.get(component)
        out[component] = {
            "claim": got,
            "relative_difference": None if read is None or got is None else abs(got - read) / abs(read),
            "gate_uses": "read" if read is not None else "claim",
        }
    return out


def checked_claim(
    claim: gate.GateInputs,
    weights: Mapping[str, float],
    places: Places | None = None,
    *,
    bench: bool = False,
) -> gate.GateInputs:
    """The claim as both gates take it and as the checked ``gate_inputs.json`` holds it:
    every molecular weight as the checker read it from HYSYS, never the claim's; the claim's
    own only for a component whose weight HYSYS did not give (a mismatch in any run). The
    pin's purity is the sheet's, except with ``bench``, where the gate with the pin runs with
    the claim's pin (``ACCEPTANCE.md``, section 8, entry 4)."""
    used = {c: weights.get(c, w) for c, w in claim.molecular_weights.items()}
    update: dict[str, Any] = {"molecular_weights": used}
    if not bench and places is not None and places.purity is not None and claim.pin is not None:
        update["pin"] = claim.pin.model_copy(update={"value": places.purity})
    return claim.model_copy(update=update)


def check_claim(
    path: Path, places: Places, *, bench: bool = False
) -> tuple[gate.GateInputs | None, list[str]]:
    """The claim parsed as ``GateInputs`` and its problems against the places."""
    try:
        claim = gate.GateInputs.model_validate(_json(path))
    except (OSError, ValueError) as error:
        return None, [f"the claim is not valid gate inputs: {error}"]
    return claim, claim_problems(claim, places, bench=bench)


# -- the readings of one case state ---------------------------------------------------------


@dataclass
class Reading:
    """What the checker reads from the open case, as plain values (one state: before the
    save, or after the reopen). Unknown or unreadable values are None."""

    solver_idle: bool | None = None
    columns: dict[str, dict[str, Any]] = field(default_factory=dict)
    """per column: ``converged`` (bool), ``degrees_of_freedom`` (int), ``active`` (the
    names of ``ActiveSpecifications``)."""
    streams: dict[str, dict[str, Any]] = field(default_factory=dict)
    """per stream: for each of :data:`STREAM_MEMBERS` ``{"known": bool, "value": float}``."""
    recycles: dict[str, dict[str, Any]] = field(default_factory=dict)
    """per Recycle: ``state`` (text of ``RecycleConvergence``), ``ignored`` (bool),
    ``iterations``, ``max_iterations``."""
    operations: dict[str, str] = field(default_factory=dict)
    """every operation of the case: HYSYS name to type name (D0's own reader)."""
    components: list[str] | None = None
    package: str | None = None
    product_fraction: float | None = None
    duties: dict[str, float | None] = field(default_factory=dict)
    """per heater and cooler: its duty in kW, read through its energy stream (M4)."""
    component_flows: dict[str, list[float] | None] = field(default_factory=dict)
    """per feed, product and Recycle stream: its component molar flows in
    :data:`COMPONENT_FLOW_UNIT`, in the D0 record's component order (M1)."""
    read_errors: dict[str, str] = field(default_factory=dict)
    """a benchmark read that HYSYS refused (a plain COM error), by ``duty:<unit>`` or
    ``flows:<stream>``: that value is then not measured, and the text is kept."""


class CaseReader(Protocol):
    """The HYSYS side of one check (the live reader opens the working copy; a stand-in
    gives readings directly)."""

    def read(self, places: Places, *, benchmark_reads: bool = True) -> Reading: ...

    def gate(self, inputs: gate.GateInputs) -> dict[str, Any]: ...

    def molecular_weights(self, components: Sequence[str]) -> tuple[dict[str, float], str]: ...

    def column_energy(self, places: Places, names: Sequence[str]) -> dict[str, list[str]]: ...

    def save_reopen(self, path: Path) -> None: ...


# -- the judgement --------------------------------------------------------------------------


@dataclass(frozen=True)
class Line:
    id: str
    passed: bool
    read: dict[str, Any]
    detail: str

    def as_json(self) -> dict[str, Any]:
        return {"id": self.id, "passed": self.passed, "read": self.read, "detail": self.detail}


def _value(reading: Reading, stream: str, member: str) -> tuple[bool, float | None]:
    entry = (reading.streams.get(stream) or {}).get(member) or {}
    return entry.get("known") is True, entry.get("value")


def line_b1(reading: Reading, places: Places) -> Line:
    problems = []
    if reading.solver_idle is not True:
        problems.append("the solver is not idle")
    columns, known = {}, {}
    for column in places.columns:
        state = reading.columns.get(column.name) or {}
        columns[column.name] = {
            "converged": state.get("converged"),
            "degrees_of_freedom": state.get("degrees_of_freedom"),
        }
        if state.get("converged") is not True:
            problems.append(f"column {column.name} is not converged")
        for stream in column.products:
            flags = {m: _value(reading, stream, m)[0] for m, _ in STREAM_MEMBERS}
            known[stream] = flags
            unknown = [m for m, ok in flags.items() if not ok]
            if unknown:
                problems.append(f"{stream}: {', '.join(unknown)} not known")
    if not places.columns:
        problems.append("the D0 record names no column")
    return Line(
        "B1",
        not problems,
        {"solver_idle": reading.solver_idle, "columns": columns, "products_known": known},
        "; ".join(problems) or "solver idle; every column converged; its products known",
    )


def line_b2(reading: Reading, places: Places) -> Line:
    problems = []
    expected = {r.name for r in places.recycles}
    in_case = {n for n, t in reading.operations.items() if t == RECYCLE_TYPE}
    if reading.operations and in_case != expected:
        problems.append(
            f"the case holds the Recycles {sorted(in_case)}, the D0 record {sorted(expected)}"
        )
    read = {}
    for recycle in places.recycles:
        state = reading.recycles.get(recycle.name) or {}
        read[recycle.name] = dict(state)
        if state.get("state") != CONVERGED:
            problems.append(f"{recycle.name} reads {state.get('state')!r}, not Converged")
        if state.get("ignored") is not False:
            problems.append(f"{recycle.name}: IsIgnored is {state.get('ignored')!r}, not false")
    return Line(
        "B2",
        not problems,
        {"recycles": read},
        "; ".join(problems) or ("every Recycle converged" if read else "no Recycle"),
    )


def line_b3(reading: Reading, places: Places) -> Line:
    problems = list(places.problems.get("B3", ()))
    missing = []
    for unit in places.units:
        for name, kind in unit.objects:
            got = reading.operations.get(name)
            if got is None:
                missing.append(f"{unit.unit_id}: {name!r} is not in the case")
            elif got != kind:
                missing.append(f"{unit.unit_id}: {name!r} is a {got}, not a {kind}")
    problems += missing
    outlets, outlet_problems = outlet_flows(reading, places)
    problems += outlet_problems
    read: dict[str, Any] = {
        "units": len(places.units),
        "operations": len(reading.operations),
        "removed_by_d0": list(places.removed_units),
    }
    passed_text = "every unit of the fork record is present"
    if places.outlets:
        read["outlets"] = outlets
        passed_text += "; every outlet that D0 added flows within tau"
    return Line("B3", not problems, read, "; ".join(problems) or passed_text)


def _known_flow(reading: Reading, stream: str) -> float | None:
    """A stream's ``MolarFlow`` in kgmole/h as a finite number, or None when it is not
    known, is HYSYS's empty value (-32767) or is no finite number."""
    known, value = _value(reading, stream, "MolarFlow")
    if not known or isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    value = float(value)
    return None if not math.isfinite(value) or gate.is_sentinel(value) else value


def outlet_flows(reading: Reading, places: Places) -> tuple[list[dict[str, Any]], list[str]]:
    """B3's judgement of each outlet that D0 added (open point 16 of ``STRUCTURE.md``):
    tau = the term's factor x |the drawn outlet's flow|, both flows in kgmole/h, and the
    term passes when |the added outlet's flow| <= tau (its form ``zero``, as
    ``basis_check.check_term`` judges it). The term fails when either flow is unknown
    (not known, or -32767) or when tau is not above 0 (the drawn outlet does not flow):
    tau is then not formed, as ``variables.outlet_tolerance`` refuses it for the search.
    Returns the record of each outlet (B3's ``read``; the search's tau comes from it) and
    the problems."""
    record: list[dict[str, Any]] = []
    problems: list[str] = []
    for place in places.outlets:
        flow, drawn = _known_flow(reading, place.outlet), _known_flow(reading, place.drawn)
        tau: float | None = None
        wrong = []
        if drawn is None:
            wrong.append(f"the drawn outlet {place.drawn!r} has no known flow, so tau is not formed")
        else:
            tau = place.factor * abs(drawn)
            if not (math.isfinite(tau) and tau > 0):
                wrong.append(
                    f"tau = {place.factor!r} x |{drawn!r}| kgmole/h is not above 0: the drawn "
                    f"outlet {place.drawn!r} does not flow"
                )
                tau = None
        if flow is None:
            wrong.append(f"the flow of {place.outlet!r} is not known")
        elif tau is not None and abs(flow) > tau:
            wrong.append(
                f"{place.outlet!r} flows {flow!r} kgmole/h, above tau = {tau!r} kgmole/h "
                f"({place.factor!r} x |{drawn!r}| of {place.drawn!r})"
            )
        record.append(
            {
                "term": place.term,
                "outlet": place.outlet,
                "flow": flow,
                "drawn": place.drawn,
                "drawn_flow": drawn,
                "factor": place.factor,
                "tau": tau,
                "unit": OUTLET_FLOW[2],
                "passed": not wrong,
            }
        )
        problems += [f"{place.term}: {w}" for w in wrong]
    return record, problems


def line_b4(reading: Reading, places: Places) -> Line:
    problems = list(places.problems.get("B4", ()))
    flow_known, flow = (False, None)
    if places.product_stream is not None:
        flow_known, flow = _value(reading, places.product_stream, "MolarFlow")
        if not flow_known:
            problems.append(f"the product stream's flow is not known")
        elif not (isinstance(flow, (int, float)) and flow > 0):
            problems.append(f"the product stream's flow is {flow!r}, not above zero")
    holders = [c for c in places.columns if c.purity_spec is not None]
    active: dict[str, Any] = {}
    if len(holders) != 1:
        problems.append("the D0 record names no single purity specification on the product component")
    else:
        column = holders[0]
        names = (reading.columns.get(column.name) or {}).get("active")
        active[column.name] = names
        if not isinstance(names, list) or column.purity_spec not in names:
            problems.append(f"{column.purity_spec!r} is not among the active specifications of {column.name}")
    return Line(
        "B4",
        not problems,
        {"product_flow": flow, "product_flow_known": flow_known, "active": active},
        "; ".join(problems) or "the product flows; its purity specification is active",
    )


def _close(a: Any, b: Any) -> bool:
    if a is None or b is None:
        return a is b
    return math.isclose(float(a), float(b), rel_tol=REREAD_REL_TOL, abs_tol=0.0) or (a == b == 0)


def line_b5(before: Reading, after: Reading | None, places: Places, error: str | None = None) -> Line:
    if after is None:
        return Line("B5", False, {}, error or "the case was not saved and reopened")
    problems = []
    for line in (line_b1(after, places), line_b2(after, places), line_b3(after, places), line_b4(after, places)):
        if not line.passed:
            problems.append(f"after the reopen {line.id}: {line.detail}")
    differ, unknown = [], []
    for stream in places.feeds + places.products:
        for member, _unit in STREAM_MEMBERS:
            a, b = _value(before, stream, member), _value(after, stream, member)
            if not a[0] and not b[0]:  # named in the detail (amendment 21A, 21A.6, R11)
                unknown.append(f"{stream}.{member}")
            elif a[0] != b[0] or not _close(a[1], b[1]):
                differ.append(f"{stream}.{member}: {a[1]!r} then {b[1]!r}")
    if differ:
        problems.append("values differ after the reopen: " + "; ".join(differ))
    detail = "; ".join(problems) or "saved, reopened and read again: equal"
    if unknown:
        detail += "; unknown before and after, so not compared: " + ", ".join(unknown)
    return Line(
        "B5",
        not problems,
        {"compared": len(places.feeds + places.products) * len(STREAM_MEMBERS), "unknown_both": unknown},
        detail,
    )


def _bench(id_: str, status: str, value: Any, detail: str) -> dict[str, Any]:
    return {"id": id_, "status": status, "value": value, "detail": detail}


_RANK = {"pass": 0, "not measured": 1, "fail": 2}


def _worst(*statuses: str) -> str:
    """The status of a line made of parts: ``fail`` over ``not measured`` over ``pass``."""
    return max(statuses, key=lambda s: _RANK[s])


def _finite(value: Any) -> float | None:
    """A read value as a finite float, or None (no number, NaN or infinite)."""
    if isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def component_balance(reading: Reading, places: Places) -> dict[str, Any]:
    """M1's part per component (ACCEPTANCE.md, section 2): for each component, in
    :data:`COMPONENT_FLOW_UNIT`, the flow in (the feeds) less the flow out (the products),
    less what each Recycle takes in beyond what it gives out (``recycle_inlet_less_outlet``;
    a Recycle whose outlet holds more than its inlet makes that much, which then leaves in
    the products). So ``difference`` is the gate's residual of ``gate._balance`` (products
    less feeds plus each Recycle's inlet less its outlet) with its sign turned, per
    component and in moles. For a case with no reaction each component's difference passes
    when it is at most ``gate.BALANCE_REL_TOL`` times the feeds' whole molar flow: on that
    scale a trace component (a flow below that bound) can vanish and still pass. A case
    with a reaction gets its numbers alone (``numbers only``). ``not measured`` when a
    stream's flows were not read, or nothing enters. A STATED LIMIT: a reaction is seen
    only by the type of a unit (:func:`is_reactor_type`); a reaction held by a unit of
    another type (a reaction set on a column or a separator) is not seen, and that case's
    components are then judged, and may fail although the case is right."""
    order = list(places.component_order)
    out: dict[str, Any] = {
        "reaction": places.has_reaction,
        "unit": COMPONENT_FLOW_UNIT,
        "tolerance": gate.BALANCE_REL_TOL,
        "read_errors": {
            k: v for k, v in reading.read_errors.items() if k.startswith(FLOWS_ERROR_PREFIX)
        },
    }
    unread = sorted(f"{r.name}: no inlet or no outlet" for r in places.recycles if not (r.inlet and r.outlet))
    if not order or unread:
        out.update(status="not measured", components=None, unread=unread or ["no component order"])
        return out
    tear = [s for r in places.recycles for s in (r.inlet, r.outlet)]
    needed = [*places.feeds, *places.products, *tear]
    vectors = {n: reading.component_flows.get(n) for n in needed}
    unread = sorted({n for n, v in vectors.items() if v is None or len(v) != len(order)})
    if unread:
        out.update(status="not measured", components=None, unread=unread)
        return out

    def total(names: Sequence[str], i: int) -> float:
        return math.fsum(vectors[n][i] for n in names)

    feed_total = math.fsum(total(places.feeds, i) for i in range(len(order)))
    judged = not places.has_reaction and feed_total > 0
    components = {}
    for i, name in enumerate(order):
        flow_in, flow_out = total(places.feeds, i), total(places.products, i)
        inlet_less_outlet = math.fsum(vectors[r.inlet][i] - vectors[r.outlet][i] for r in places.recycles)
        difference = flow_in - flow_out - inlet_less_outlet
        status = None
        if judged:
            status = "pass" if abs(difference) <= gate.BALANCE_REL_TOL * feed_total else "fail"
        components[name] = {
            "in": flow_in,
            "out": flow_out,
            "recycle_inlet_less_outlet": inlet_less_outlet,
            "difference": difference,
            "status": status,
        }
    if places.has_reaction:
        status = "numbers only"
    elif not judged:
        status = "not measured"  # nothing enters: no scale for the differences
    else:
        status = "fail" if any(c["status"] == "fail" for c in components.values()) else "pass"
    out.update(status=status, components=components, feed_total=feed_total)
    return out


def duty_signs(reading: Reading, places: Places) -> tuple[str, list[str], list[str]]:
    """M4's sign part: ``pass`` when every heater's and cooler's duty has the sign of
    :data:`EXPECTED_DUTY_SIGN` for its type, ``fail`` when one has not (zero included),
    ``not measured`` when one was not read; with the names of the wrong and the unread."""
    wrong, unread = [], []
    for name, kind, _inlet, _outlet in places.heaters:
        duty, sign = reading.duties.get(name), EXPECTED_DUTY_SIGN.get(kind)
        if duty is None or sign is None or not math.isfinite(duty):
            unread.append(name)
        elif not duty * sign > 0:
            wrong.append(name)
    return ("fail" if wrong else ("not measured" if unread else "pass")), wrong, unread


def benchmark(
    reading: Reading,
    places: Places,
    gate_nopin: Mapping[str, Any] | None,
    basis_block: Mapping[str, Any] | None,
) -> list[dict[str, Any]]:
    """M1 to M6 (ACCEPTANCE.md, section 2): each ``pass``, ``fail`` or ``not measured``."""
    hidden = (gate_nopin or {}).get("hidden") or {}
    error = hidden.get("balance_rel_error")
    if isinstance(error, (int, float)) and not isinstance(error, bool):
        overall = "pass" if error <= gate.BALANCE_REL_TOL else "fail"
        detail = f"relative error {error:.3g}; gate {gate_nopin.get('status')} {gate_nopin.get('failure_label')}"
    else:
        error, overall, detail = None, "not measured", "the gate gave no balance"
    per = component_balance(reading, places)
    failing = [c for c, v in (per.get("components") or {}).items() if v["status"] == "fail"]
    detail += f"; per component ({COMPONENT_FLOW_UNIT}): {per['status']}" + (
        f" {failing}" if failing else ""
    )
    # Haochen's word of 2 Dec, about 17:40 (ACCEPTANCE.md, section 8; amendment 19): for a
    # case with no reaction M1 is the worse of its overall part and its part per
    # component; with a reaction, the overall part alone (the numbers per component printed)
    m1 = _bench("M1", overall if places.has_reaction else _worst(overall, per["status"]), error, detail)
    m1["per_component"] = per
    m2 = _bench(
        "M2", "not measured", None, "CanModify is not a verified read (ACCEPTANCE.md, M2)"
    )
    if basis_block is None or reading.components is None or reading.package is None:
        m3 = _bench("M3", "not measured", None, "no basis block, or the names were not read")
    else:
        want = sorted(basis_block.get("required") or ())
        ok = sorted(reading.components) == want and reading.package == basis_block.get("package")
        m3 = _bench(
            "M3",
            "pass" if ok else "fail",
            {"components": reading.components, "package": reading.package},
            "" if ok else f"the basis block gives {want} and {basis_block.get('package')!r}",
        )
    temps, wrong, missing = {}, [], []
    for name, kind, inlet, outlet in places.heaters:
        t_in, t_out = _value(reading, inlet, "Temperature")[1], _value(reading, outlet, "Temperature")[1]
        temps[name] = {"in": t_in, "out": t_out, "duty": reading.duties.get(name)}
        if t_in is None or t_out is None:
            missing.append(name)
        elif (kind in HEATER_TYPES and not t_out > t_in) or (kind in COOLER_TYPES and not t_out < t_in):
            wrong.append(name)
    temperature = "fail" if wrong else ("not measured" if missing else "pass")
    sign, wrong_sign, unsigned = duty_signs(reading, places)
    notes = [
        f"{text}: {names}"
        for text, names in (
            ("wrong direction", wrong),
            ("temperatures not read", missing),
            ("duty of the wrong sign", wrong_sign),
            ("duty not read", unsigned),
        )
        if names
    ]
    # Haochen's word of 2 Dec, about 17:40 (ACCEPTANCE.md, section 8; amendment 19): M4
    # passes when both its temperature part and its sign part pass (the sign expected per
    # unit type from a verified read, with its source: EXPECTED_DUTY_SIGN, DUTY_SIGN_SOURCE)
    m4 = _bench(
        "M4",
        _worst(temperature, sign),
        {
            "temperature": temperature,
            "sign": sign,
            "sign_source": DUTY_SIGN_SOURCE,
            "units": temps,
            "read_errors": {
                k: v for k, v in reading.read_errors.items() if k.startswith(DUTY_ERROR_PREFIX)
            },
        },
        "; ".join(notes) or "every heater heats and every cooler cools, each with the duty's expected sign",
    )
    pressures, low, unread = {}, [], []
    for name, _kind, inlet, outlet in places.movers:
        p_in, p_out = _value(reading, inlet, "Pressure")[1], _value(reading, outlet, "Pressure")[1]
        pressures[name] = {"in": p_in, "out": p_out}
        if p_in is None or p_out is None:
            unread.append(name)
        elif not p_out > p_in:
            low.append(name)
    m5 = _bench(
        "M5",
        "fail" if low else ("not measured" if unread else "pass"),
        pressures,
        f"outlet not above inlet: {low}" if low else "",
    )
    fraction = reading.product_fraction
    if fraction is None or places.purity is None:
        m6 = _bench("M6", "not measured", fraction, "the product's mole fraction was not read")
    else:
        ok = fraction >= places.purity - gate.PURITY_PIN_TOL
        m6 = _bench("M6", "pass" if ok else "fail", fraction, f"the sheet's purity {places.purity}")
    return [m1, m2, m3, m4, m5, m6]


def converged_only(accepted: bool, bench: Sequence[Mapping[str, Any]]) -> bool | None:
    """ACCEPTANCE.md, section 3, point 2."""
    if not accepted:
        return None
    by_id = {b["id"]: b for b in bench}
    if any(by_id[i]["status"] in ("fail", "not measured") for i in ("M1", "M3", "M5", "M6")):
        return True
    # M4 by its parts, each on "fail": the temperatures, and the sign of the duties (Haochen's
    # word of 2 Dec, about 17:40; ACCEPTANCE.md, section 8; its read is verified by probe
    # P1); M2 stays outside (no verified read)
    m4 = by_id["M4"]["value"] or {}
    return m4.get("temperature") == "fail" or m4.get("sign") == "fail"


def _gate_summary(record: Mapping[str, Any] | None, *, balance: bool) -> dict[str, Any]:
    """A gate's status and label for ``acceptance.json``; a gate that did not run (no claim,
    or a claim with problems: amendment 21A, 21A.6, R7) reads ``not run``."""
    if record is None:
        out: dict[str, Any] = {"status": GATE_NOT_RUN, "failure_label": None}
        if balance:
            out["balance_rel_error"] = None
        return out
    out = {"status": record.get("status"), "failure_label": record.get("failure_label")}
    if balance:
        out["balance_rel_error"] = (record.get("hidden") or {}).get("balance_rel_error")
    return out


def judge(
    *,
    places: Places,
    before: Reading,
    after: Reading | None,
    gate_nopin: Mapping[str, Any] | None,
    gate_pin: Mapping[str, Any] | None,
    basis_block: Mapping[str, Any] | None,
    inputs_problems: Sequence[str],
    reopen_error: str | None = None,
) -> dict[str, Any]:
    """The verdict of one check, as the fields ``blocking`` to ``searchable`` of
    ``acceptance.json``, with ``exit`` (0, 13 or 14) and ``reasons``."""
    blocking = [line_b1(before, places), line_b2(before, places), line_b3(before, places), line_b4(before, places)]
    blocking.append(line_b5(before, after, places, reopen_error))
    lines_pass = all(line.passed for line in blocking)
    reasons = [] if not inputs_problems else [MISMATCH]
    accepted = lines_pass and not inputs_problems
    bench = benchmark(before, places, gate_nopin, basis_block)
    from sketch2sim.optim.plain_base import balance_only

    # ACCEPTANCE.md, section 3, point 4 (option (a), section 8, entry 5): a gate with the pin
    # that fails on the label "balance" alone is searchable; SEARCHABLE then prints the
    # label beside the gate's status, and the label stays in "gate" to be counted
    searchable = bool(gate_pin) and (gate_pin.get("status") == "ok" or balance_only(gate_pin))
    if not accepted:
        code = EXIT_NOT_ACCEPTED
    else:
        code = EXIT_ACCEPTED if searchable else EXIT_NOT_SEARCHABLE
    return {
        "blocking": [line.as_json() for line in blocking],
        "accepted": accepted,
        "converged_only": converged_only(accepted, bench),
        "benchmark": bench,
        "gate": {
            "with_pin": _gate_summary(gate_pin, balance=False),
            "no_pin": _gate_summary(gate_nopin, balance=True),
        },
        "searchable": searchable,
        "exit": code,
        "reasons": reasons,
    }


def render(verdict: Mapping[str, Any]) -> list[str]:
    """The four lines that the checker prints (ACCEPTANCE.md, section 3)."""
    lines = {b["id"]: ("pass" if b["passed"] else "fail") for b in verdict["blocking"]}
    accepted = "yes" if verdict["accepted"] else "no"
    tail = " ".join(f"{i} {lines[i]}" for i in ("B1", "B2", "B3", "B4", "B5"))
    if verdict.get("reasons"):
        tail += " (" + ", ".join(verdict["reasons"]) + ")"
    only = {True: "yes", False: "no", None: "-"}[verdict["converged_only"]]
    counts = {s: sum(1 for b in verdict["benchmark"] if b["status"] == s) for s in ("pass", "fail", "not measured")}
    pin = verdict["gate"]["with_pin"]
    return [
        f"ACCEPTED: {accepted}{' ' * (15 - len(accepted))}{tail}",
        f"CONVERGED ONLY: {only}",
        f"BENCHMARK: {counts['pass']} pass, {counts['fail']} fail, {counts['not measured']} not measured (of 6)",
        f"SEARCHABLE: {'yes' if verdict['searchable'] else 'no'}{' ' * 13}gate with the pin: {pin['status']} {pin['failure_label']}",
    ]


def acceptance_record(
    *,
    run_id: str,
    code_commit: str | None,
    inputs: ChainInputs,
    built_sha256: str,
    accepted_path: Path | None,
    verdict: Mapping[str, Any],
    inputs_check: Any,
    weights_source: str | None,
    weights_read: Mapping[str, float | None] | None = None,
    weights_claim: Mapping[str, Any] | None = None,
    pin_purity: Mapping[str, Any] | None = None,
    now: Callable[[], dt.datetime] = lambda: dt.datetime.now(dt.timezone.utc),
) -> dict[str, Any]:
    """``acceptance.json`` (ACCEPTANCE.md, section 5; ``inputs.molecular_weights`` and
    ``inputs.molecular_weights_claim`` by the advising session's rule of 2 December, 15:48:
    each weight as read, null when not read; each claimed weight with its relative
    difference from the read and the weight the gates used)."""
    return {
        "format": FORMAT,
        "run_id": run_id,
        "time_utc": now().isoformat(timespec="seconds"),
        "code_commit": code_commit,
        "checker_version": CHECKER_VERSION,
        "case": {
            "built_sha256": built_sha256,
            "path": None if accepted_path is None else str(accepted_path),
            "sha256": sha256_file(accepted_path) if accepted_path is not None and accepted_path.is_file() else None,
        },
        "inputs": {
            "build_run_id": inputs.loop.name,
            **{f"{k}_sha256": v for k, v in inputs.hashes().items()},
            "inputs_check": inputs_check,
            "molecular_weights_source": weights_source,
            "molecular_weights": None if weights_read is None else dict(weights_read),
            "molecular_weights_claim": None if weights_claim is None else dict(weights_claim),
            "pin_purity": None if pin_purity is None else dict(pin_purity),
        },
        "blocking": verdict["blocking"],
        "accepted": verdict["accepted"],
        "converged_only": verdict["converged_only"],
        "benchmark": verdict["benchmark"],
        "gate": verdict["gate"],
        "searchable": verdict["searchable"],
    }


# -- the HYSYS side: the lookup and the live reader -------------------------------------------


def lookup_plan_for(
    places: Places,
    claimed_energy: Sequence[str] = (),
    found: Mapping[str, str] | None = None,
) -> Any:
    """The names the checker's lookup serves (``base_lookup``), from the D0 record's
    operations. A claimed energy stream that no operation of the main flowsheet holds is
    reached through a column's own flowsheet (a column's condenser and reboiler duties):
    through the D0 record's one column, or, with ``found`` (each such name and the one
    column whose flowsheet the checker's read found it in, :meth:`LiveReader.column_energy`;
    amendment 23, R6 (b)), through its own column. The gate reads every energy stream that
    its inputs name."""
    from sketch2sim.optim.plain_base import LookupPlan

    main_energy = set(places.energy_streams)
    columns = [c.name for c in places.columns]
    beyond = [e for e in claimed_energy if e not in main_energy]
    if found is not None:
        own = {e: found[e] for e in beyond if e in found}
    elif len(columns) == 1:
        own = {e: columns[0] for e in beyond}
    else:
        own = {}
    column_energy = frozenset(own)
    recycles = {r.name for r in places.recycles}
    return LookupPlan(
        lookup_names={
            "stream": frozenset(places.stream_names),
            "energy_stream": frozenset(main_energy) | column_energy,
            "column_energy_stream": column_energy,
            "column_flowsheet": frozenset(columns),
            "recycle": frozenset(recycles),
            "operation": frozenset(places.operation_names)
            | frozenset(recycles)
            | frozenset(columns),
        },
        column=columns[0] if len(columns) == 1 else None,
        energy_columns=own if found is not None else {},
    )


READ_MEMBERS: tuple[tuple[str, str, str], ...] = (
    ("solver", "IsSolving", "get"),
    ("column_flowsheet", "CfsConverged", "get"),
    ("column_flowsheet", "DegreesOfFreedom", "get"),
    ("column_flowsheet", "ActiveSpecifications.Names", "get"),
    ("column_flowsheet", "EnergyStreams.Item", "get"),
    ("material_stream", "Temperature", "get"),
    ("material_stream", "Pressure", "get"),
    ("material_stream", "MolarFlow", "get"),
    ("material_stream", "ComponentMolarFractionValue", "get"),
    ("material_stream", "ComponentMolarFlowValue", "get"),
    ("energy_stream", "HeatFlow.GetValue", "call"),
    ("real_variable", "IsKnown", "get"),
    ("real_variable", "GetValue", "call"),
    ("recycle", "RecycleConvergence", "get"),
    ("recycle", "IsIgnored", "get"),
    ("recycle", "IterationNumberValue", "get"),
    ("recycle", "MaximumIterationsValue", "get"),
    ("simulation_case", "SaveAs", "call"),
    ("simulation_case", "Close", "call"),
    ("application", "SimulationCases.Open", "call"),
)
"""The (object kind, member, access) of each read of the live reader, as the registry
lists them; each must be verified there (``test_acceptance.py`` checks it). The operations
with their types, the components and the package are read by D0's own reader,
``completion_exec.read_case``."""


def _absent_stream() -> dict[str, Any]:
    """A stream of the D0 record that the case does not hold: each member unknown."""
    return {member: {"known": False, "value": None} for member, _unit in STREAM_MEMBERS}


class LiveReader:
    """The checker's reads over a ``HysysSession`` with the working copy open. Every read
    of one state runs under the session's deadline (``read_s`` seconds)."""

    def __init__(
        self,
        session: Any,
        places: Places,
        plan: Any,
        *,
        read_s: float = 120.0,
        deadline_at: float | None = None,
    ) -> None:
        from sketch2sim.optim import base_lookup

        self.session, self.places, self.read_s = session, places, float(read_s)
        self.deadline_at = deadline_at
        self.lookup = base_lookup.case_lookup(session, plan)

    def _stream(self, name: str) -> dict[str, Any]:
        obj = self.lookup("stream", name)
        out = {}
        for member, unit in STREAM_MEMBERS:
            variable = getattr(obj, member)
            known = bool(variable.IsKnown)
            out[member] = {
                "known": known,
                "value": float(variable.GetValue(unit)) if known else None,
            }
        return out

    def read(self, places: Places, *, benchmark_reads: bool = True) -> Reading:
        """One state's readings. ``benchmark_reads`` False leaves out M4's duties and M1's
        component flows: the read after the reopen, whose readings serve B5 alone."""
        from sketch2sim.optim import completion_exec

        with self.session.deadline(seconds_left(self.deadline_at, self.read_s)):
            reading = Reading()
            case = self.session.case
            reading.solver_idle = not bool(case.Solver.IsSolving)
            # the case first: a column, Recycle or stream of the D0 record that the case
            # lacks reads as absent, so that B1 to B4 fail on it (a verdict, 13), where its
            # lookup ended the check before (amendment 21A, 21A.6, R7 and R8)
            case_reading = completion_exec.read_case(self.session)
            present = set(case_reading.operations)
            streams = set(case_reading.material_streams)
            for column in places.columns:
                if column.name not in present:
                    continue
                flowsheet = self.lookup("column_flowsheet", column.name)
                reading.columns[column.name] = {
                    "converged": bool(flowsheet.CfsConverged),
                    "degrees_of_freedom": int(flowsheet.DegreesOfFreedom),
                    "active": [str(n) for n in (flowsheet.ActiveSpecifications.Names or ())],
                }
            wanted = set(places.feeds) | set(places.products)
            wanted |= {s for c in places.columns for s in c.products}
            wanted |= {s for h in places.heaters for s in h[2:4] if s}
            wanted |= {s for m in places.movers for s in m[2:4]}
            # B3: both flows of each outlet that D0 added (open point 16)
            wanted |= {s for o in places.outlets for s in (o.outlet, o.drawn)}
            for name in sorted(wanted):
                reading.streams[name] = self._stream(name) if name in streams else _absent_stream()
            for recycle in places.recycles:
                if recycle.name not in present:
                    continue
                op = self.lookup("recycle", recycle.name)
                reading.recycles[recycle.name] = {
                    "state": gate.recycle_state(op.RecycleConvergence),
                    "ignored": bool(op.IsIgnored),
                    "iterations": op.IterationNumberValue,
                    "max_iterations": op.MaximumIterationsValue,
                }
            reading.operations = {n: op.type for n, op in case_reading.operations.items()}
            reading.components = list(case_reading.components)
            reading.package = case_reading.property_package
            reading.product_fraction = self.product_fraction(places, reading)
            if benchmark_reads:
                reading.duties = self.duties(places, reading.read_errors)
                reading.component_flows = self.component_flows(places, reading, reading.read_errors)
            return reading

    @staticmethod
    def _refused(error: BaseException) -> bool:
        """A plain COM refusal of HYSYS (an int HRESULT that names no lost or busy server):
        a benchmark read that ends so is not measured, as a weight is "absent" on the same
        rule; anything else (a lost server, a timeout, an attribute or other error) ends
        the check with no verdict, as before."""
        return isinstance(getattr(error, "hresult", None), int) and not session_failure(error)

    def duties(self, places: Places, errors: dict[str, str] | None = None) -> dict[str, float | None]:
        """M4: each heater's and cooler's duty in kW, read through its one energy stream of
        the D0 record (``energy_stream.HeatFlow.GetValue.call``, verified: P1, P2, P4), or
        None when the record names no single energy stream of the unit, the duty is not
        known, it reads HYSYS's empty value (``gate.is_sentinel``) or no finite number, or
        HYSYS refused the read (:meth:`_refused`; its text into ``errors``)."""
        out: dict[str, float | None] = {}
        for name, *_ in places.heaters:
            energy = places.heater_energy.get(name)
            out[name] = None
            if not energy:
                continue
            try:
                heat = self.lookup("energy_stream", energy).HeatFlow
                raw = heat.GetValue("kW") if bool(heat.IsKnown) else None
            except Exception as error:  # noqa: BLE001 - only a plain COM refusal is "not read"
                if not self._refused(error):
                    raise
                if errors is not None:
                    errors[f"{DUTY_ERROR_PREFIX}{name}"] = f"{type(error).__name__}: {error}"
                continue
            value = _finite(raw)
            if value is not None and not gate.is_sentinel(value):
                out[name] = value
        return out

    def component_flows(
        self, places: Places, reading: Reading, errors: dict[str, str] | None = None
    ) -> dict[str, list[float] | None]:
        """M1: the component molar flows of each feed, product and Recycle stream, in
        :data:`COMPONENT_FLOW_UNIT` (``material_stream.ComponentMolarFlowValue.get``,
        verified: P1, P2; it reads kgmole/s), or None when the stream's flow is not known
        (its vector then reads HYSYS's empty value, -32767), the vector is not one finite
        flow of at least 0 per component of the D0 record's order, or HYSYS refused the read
        (:meth:`_refused`; its text into ``errors``)."""
        names = {*places.feeds, *places.products}
        names |= {s for r in places.recycles for s in (r.inlet, r.outlet) if s}
        out: dict[str, list[float] | None] = {}
        for name in sorted(names):
            out[name] = None
            try:
                stream = self.lookup("stream", name)
                known = ((reading.streams.get(name) or {}).get("MolarFlow") or {}).get("known")
                if known is None:  # not among the streams read for B1 to B5
                    known = bool(stream.MolarFlow.IsKnown)
                raw = list(stream.ComponentMolarFlowValue) if known else None
            except Exception as error:  # noqa: BLE001 - only a plain COM refusal is "not read"
                if not self._refused(error):
                    raise
                if errors is not None:
                    errors[f"{FLOWS_ERROR_PREFIX}{name}"] = f"{type(error).__name__}: {error}"
                continue
            vector = None if raw is None else [_finite(v) for v in raw]
            if (
                vector is not None
                and len(vector) == len(places.component_order)
                and all(v is not None and v >= 0.0 for v in vector)
            ):
                out[name] = [v * 3600.0 for v in vector]  # kgmole/s to kgmole/h
        return out

    def product_fraction(self, places: Places, reading: Reading) -> float | None:
        """The product stream's mole fraction of the product component (M6), or None when the
        stream's flow is not known (its vector then reads HYSYS's empty value, -32767) or the
        entry is no fraction between 0 and 1: M6 then reads ``not measured``."""
        if not places.product_stream or places.product_component not in places.component_order:
            return None
        known = ((reading.streams.get(places.product_stream) or {}).get("MolarFlow") or {}).get("known")
        if known is False:  # not known, or not in the case: no lookup
            return None
        stream = self.lookup("stream", places.product_stream)
        if known is None:  # the stream was not among those read for B1 to B5
            known = bool(stream.MolarFlow.IsKnown)
        if not known:
            return None
        value = float(stream.ComponentMolarFractionValue[places.component_order.index(places.product_component)])
        return value if math.isfinite(value) and 0.0 <= value <= 1.0 else None

    def gate(self, inputs: gate.GateInputs) -> dict[str, Any]:
        return gate.run_gate(
            lookup=self.lookup,
            solver=self.session.case.Solver,
            inputs=inputs,
            read_guard=lambda: self.session.deadline(seconds_left(self.deadline_at, self.read_s)),
        )

    def molecular_weights(self, components: Sequence[str]) -> tuple[dict[str, float], str]:
        """Each component's weight, read through :data:`MOLECULAR_WEIGHT_PATH` by the name
        that the D0 record gives (the name HYSYS stores), under the session's deadline, and
        the registry id of the member. It refuses (exit 2) while the tree's registry lacks a
        verified member of the path. Left out, so that the claim's check names it "not read
        from HYSYS" (:func:`weight_problems`): a component that the package does not hold
        (a COM error of ``Components.Item`` that names no lost server) and a value that is
        not a finite number above 0 (HYSYS's empty value, -32767, among them). Any other
        error (a lost or busy server, a missing member, the deadline) ends the check with
        no verdict."""
        registry = tree_registry()
        unverified = weights_unverified(registry)
        if unverified:
            raise AcceptanceError(f"{MW_NOT_VERIFIED}: " + "; ".join(unverified))
        source = weights_source(registry)
        weights: dict[str, float] = {}
        with self.session.deadline(seconds_left(self.deadline_at, self.read_s)):
            package = self.session.case.BasisManager.FluidPackages.Item(0)
            for name in components:
                try:
                    component = package.Components.Item(name)
                except Exception as error:  # noqa: BLE001 - only a plain COM refusal is "absent"
                    if not isinstance(getattr(error, "hresult", None), int) or session_failure(error):
                        raise
                    continue
                value = component.MolecularWeightValue  # its errors end the check: no verdict
                try:
                    number = float(value)
                except (TypeError, ValueError):
                    continue
                if math.isfinite(number) and number > 0:
                    weights[name] = number
        return weights, source

    def column_energy(self, places: Places, names: Sequence[str]) -> dict[str, list[str]]:
        """R6 (b) (amendment 23, 23.11, item 3): for each claimed energy stream that no
        operation of the D0 record's main flowsheet holds, the columns of the D0 record
        whose own flowsheet holds it, read through ``column_flowsheet.EnergyStreams.Item``
        (a verified member) under the session's deadline. A plain COM refusal is "not
        there": of the column's flowsheet (the case lacks the column; B1 fails on it) or of
        ``Item`` (the flowsheet has no such stream). Any other error (a lost or busy
        server, a missing member, the deadline) ends the check with no verdict. Afterwards
        the lookup serves each name found in exactly one column through that column, as
        the gate then reads it."""
        from sketch2sim.optim import base_lookup

        found: dict[str, list[str]] = {name: [] for name in names}
        with self.session.deadline(seconds_left(self.deadline_at, self.read_s)):
            for column in places.columns:
                try:
                    energy = self.lookup("column_flowsheet", column.name).EnergyStreams
                except Exception as error:  # noqa: BLE001 - only a plain COM refusal is "absent"
                    if not self._refused(error):
                        raise
                    continue
                for name in names:
                    try:
                        energy.Item(name)
                    except Exception as error:  # noqa: BLE001 - only a plain COM refusal is "not there"
                        if not self._refused(error):
                            raise
                        continue
                    found[name].append(column.name)
        own = {name: held[0] for name, held in found.items() if len(held) == 1}
        if own:
            plan = lookup_plan_for(places, list(own), own)
            self.lookup = base_lookup.case_lookup(self.session, plan)
        return found

    def save_reopen(self, path: Path) -> None:
        with self.session.deadline(seconds_left(self.deadline_at, self.read_s)):
            self.session.save_as(path)
            self.session.close()
            self.session.open(path)


# -- one check ---------------------------------------------------------------------------------


def new_run_id(
    now: Callable[[], dt.datetime] = lambda: dt.datetime.now(dt.timezone.utc),
) -> str:
    import secrets

    return f"{now().strftime('%Y%m%dT%H%M%SZ')}-{secrets.token_hex(3)}"


def _write_json(path: Path, data: Any) -> None:
    from sketch2sim.optim.run_folder import write_json_atomic

    write_json_atomic(path, data)


def run_check(
    *,
    inputs: ChainInputs,
    reader: CaseReader,
    out_dir: Path,
    run_id: str,
    bench: bool,
    code_commit: str | None,
    echo: Callable[[str], Any] = print,
    name: str = "acceptance.json",
) -> int:
    """One check with ``reader`` over the open working copy: the claim, the weights, the
    readings before, both gates, the save and reopen (B5), the readings after, the
    verdict; writes the files of ``accept/<run_id>/`` into ``out_dir`` and prints the four
    lines. Returns 0, 13 or 14; a refusal raises :class:`AcceptanceError`."""
    d0_record = _json(inputs.d0_record)
    unit_view, answers = _json(inputs.unit_view), _json(inputs.answers)
    basis_block = _json(inputs.basis_block) if inputs.basis_block is not None else None
    places = places_from(d0_record, unit_view, answers)
    claim, problems = check_claim(inputs.claim, places, bench=bench)
    weights, source = reader.molecular_weights(places.component_order)
    compared = pin_record = None
    if claim is not None:
        problems += weight_problems(claim, weights, bench=bench)
        # R6 (b): the claim's energy streams beyond the D0 record's set, each shown by the
        # read of one column's own flowsheet, before any gate (amendment 23, 23.11, item 3)
        beyond = beyond_main(claim, places)
        if beyond and places.columns:
            problems += column_energy_problems(reader.column_energy(places, beyond))
        compared = weight_comparison(claim, weights)
        pin_record = pin_purity_record(claim, places, bench=bench)
        # the gates take the weights read, never the claim's, and the sheet's purity for
        # the pin, except on the bench, where they take the claim's pin
        claim = checked_claim(claim, weights, places, bench=bench)
    out_dir.mkdir(parents=True, exist_ok=True)
    before = reader.read(places)
    gate_nopin = gate_pin = None
    # a claim with problems runs no gate: the check ends with 13 and
    # gate_inputs_mismatch, its gates recorded as not run (amendment 21A, 21A.6, R7)
    if claim is not None and not problems:
        gate_nopin = reader.gate(claim.model_copy(update={"pin": None}))
        gate_pin = reader.gate(claim)
        gate.write_gate_record(gate_nopin, out_dir / "gate_record_nopin.json")
        gate.write_gate_record(gate_pin, out_dir / "gate_record.json")
        _write_json(out_dir / "gate_inputs.json", claim.model_dump(mode="json"))
    accepted_path = out_dir / "accepted.hsc"
    after, reopen_error = None, None
    try:
        reader.save_reopen(accepted_path)
        after = reader.read(places, benchmark_reads=False)  # B5 compares; the benchmark reads `before`
    except AcceptanceError:
        raise
    except Exception as error:  # noqa: BLE001 - B5's failure is a verdict, with its reason
        if no_verdict(error):
            raise  # a timeout or a lost session says nothing about the case (exit 4 or 8)
        reopen_error = f"save, close and reopen failed: {type(error).__name__}: {error}"
    verdict = judge(
        places=places,
        before=before,
        after=after,
        gate_nopin=gate_nopin,
        gate_pin=gate_pin,
        basis_block=basis_block,
        inputs_problems=problems,
        reopen_error=reopen_error,
    )
    inputs_check: Any = problems if problems else ("bench" if bench else "ok")
    record = acceptance_record(
        run_id=run_id,
        code_commit=code_commit,
        inputs=inputs,
        built_sha256=sha256_file(inputs.built),
        accepted_path=accepted_path if accepted_path.is_file() else None,
        verdict=verdict,
        inputs_check=inputs_check,
        weights_source=source,
        weights_read={c: weights.get(c) for c in places.component_order},
        weights_claim=compared,
        pin_purity=pin_record,
    )
    _write_json(out_dir / name, record)
    for line in render(verdict):
        echo(line)
    return verdict["exit"]


def code_identity() -> tuple[str | None, str]:
    """The commit of the code that runs and where it was loaded from (RULES.md, section
    6: a new driver records ``sketch2sim.__file__`` and its folder's commit)."""
    import subprocess

    import sketch2sim

    folder = Path(sketch2sim.__file__).resolve().parent.parent
    try:
        done = subprocess.run(
            ["git", "-C", str(folder), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            timeout=30,
        )
        commit = done.stdout.strip() or None
    except (OSError, subprocess.SubprocessError):
        commit = None
    return commit, str(Path(sketch2sim.__file__).resolve())


MARKER_NAME = re.compile(r"HYSYS_IN_USE_(?P<stream>[^\\/]+)\.md")
"""The light gate's marker file, ``HYSYS_IN_USE_<stream>.md`` (RULES.md section 5): the
stream that runs the checker is read from it (C-R's request 5; amendment 21A, 21A.5)."""


def marker_stream(marker: Path, given: str | None) -> str:
    """The stream that the checker's marker names: ``given`` (``--stream``) if it agrees
    with the marker's file name, else the name's own stream; a contradiction, or no stream
    at all, is a refusal (exit 2) before any HYSYS start."""
    match = MARKER_NAME.fullmatch(Path(marker).name)
    named = match.group("stream") if match else None
    if given is not None and named is not None and given != named:
        raise AcceptanceError(
            f"--stream {given!r} is not the stream of the marker {Path(marker).name!r} ({named!r})"
        )
    stream = given if given is not None else named
    if not stream:
        raise AcceptanceError(
            f"the marker {Path(marker).name!r} names no stream: give --stream, or a marker "
            "named HYSYS_IN_USE_<stream>.md"
        )
    return stream


def main(
    argv: Sequence[str] | None = None,
    *,
    reader_factory: Callable[..., Any] | None = None,
    make_session: Callable[[], Any] | None = None,
    processes: Any = None,
) -> int:
    """The command of stage ``accept``. ``reader_factory(session, places, plan)`` replaces
    the live reader in tests; the live run starts HYSYS under the light gate. In tests,
    ``make_session`` gives a stand-in session (then the reader gets it) and ``processes`` a
    stand-in process table for the census (the live run reads machine A's own). At the end
    the light gate keeps its marker when a HYSYS of this check is left behind (its own
    process, kept because it could not be ended, or an AspenHysys.exe that did not run
    before the check's start), as the launcher's does (C-R's request 5)."""
    import argparse
    import shutil

    parser = argparse.ArgumentParser(
        prog="python -m sketch2sim.optim.acceptance",
        description="Judge the built case of a chain run folder (ACCEPTANCE.md).",
    )
    parser.add_argument("--run-folder", type=Path, required=True)
    parser.add_argument("--answers", type=Path, required=True)
    parser.add_argument("--marker", type=Path, required=True)
    parser.add_argument("--deadline-min", type=float, required=True)
    parser.add_argument("--bench", action="store_true")
    parser.add_argument("--fork-root", type=Path)
    parser.add_argument("--protected", type=Path, action="append")
    parser.add_argument(
        "--stream",
        help="the stream that runs the check (default: the marker's name, HYSYS_IN_USE_<stream>.md)",
    )
    args = parser.parse_args(argv)
    if not args.deadline_min > 0:
        print("refused: --deadline-min is a number of minutes above 0")
        return EXIT_REFUSED
    try:
        stream = marker_stream(args.marker, args.stream)
    except AcceptanceError as error:
        print(f"refused: {error}")
        return EXIT_REFUSED
    if reader_factory is None:
        try:  # before any HYSYS start (ACCEPTANCE.md 4.3)
            unverified = weights_unverified()
        except AcceptanceError as error:
            print(f"refused: {error}")
            return EXIT_REFUSED
        if unverified:
            print(f"refused: {MW_NOT_VERIFIED}: " + "; ".join(unverified))
            return EXIT_REFUSED
    try:
        inputs = find_inputs(args.run_folder, args.answers, bench=args.bench)
    except AcceptanceError as error:
        print(f"refused: {error}")
        return EXIT_REFUSED
    commit, loaded_from = code_identity()
    run_id = new_run_id()
    out_dir = inputs.run_folder / ACCEPT_DIR / run_id
    print(f"checker {CHECKER_VERSION}; code {loaded_from} at {commit}; run {run_id}")
    from sketch2sim.optim import run_search as rs

    deadline_at = time.monotonic() + args.deadline_min * 60.0
    try:  # every refusal before HYSYS is exit 2 with its reason, never a traceback
        fork = args.fork_root or rs.fork_root()
        protected = tuple(args.protected) if args.protected else rs.default_protected(fork)
        light = rs.LightGate(
            args.marker,
            protected,
            stream=stream,
            command="python -m sketch2sim.optim.acceptance " + " ".join(argv or sys.argv[1:]),
            deadline=f"{args.deadline_min} min",
        )
        held = light.foreign_markers()
        if held:
            raise rs._Refused(EXIT_REFUSED, f"light gate: {', '.join(held)}: another run holds HYSYS")
        light.check()
        work = out_dir / "work"
        work.mkdir(parents=True, exist_ok=False)
        copy = work / "built_copy.hsc"
        shutil.copyfile(inputs.built, copy)
        if sha256_file(copy) != sha256_file(inputs.built):
            raise rs._Refused(EXIT_REFUSED, "the copy of the built case differs from it")
        light.write(run_folder=inputs.run_folder, run_id=run_id, check="acceptance")
    except (rs._Refused, OSError) as refusal:
        print(f"refused: {refusal}")
        return EXIT_REFUSED
    start_refused: tuple[type[BaseException], ...] = ()
    session_errors: tuple[type[BaseException], ...] = ()
    try:
        from sketch2sim.optim.hysys.session import SessionError, StartRefused

        start_refused, session_errors = (StartRefused,), (SessionError,)
    except ImportError:  # pragma: no cover - the session module is part of this tree
        pass
    code, session = EXIT_ERROR, None
    pending = out_dir / PENDING_FILE
    live = reader_factory is None or make_session is not None
    table = processes
    if table is None and live and make_session is None:  # the real check: machine A's table
        from sketch2sim.optim.hysys.processes import WindowsProcessTable

        table = WindowsProcessTable()
    before_start: frozenset[int] | None = None
    if table is not None:  # the census before this check's HYSYS start (the launcher's rule)
        from sketch2sim.optim.hysys.processes import census

        try:
            first = census(table)
            if first.error is None:
                before_start = frozenset(first.running | first.unreadable)
        except Exception:  # noqa: BLE001 - then only the session's own id is checked
            before_start = None
    try:
        places = places_from(
            _json(inputs.d0_record), _json(inputs.unit_view), _json(inputs.answers)
        )
        claimed = _json(inputs.claim).get("energy_streams") or ()
        plan = lookup_plan_for(places, claimed)
        if not live:
            reader = reader_factory(None, places, plan)
        else:  # the live path runs on HYSYS (or on a stand-in session in tests)
            if make_session is None:
                from sketch2sim.optim.hysys import HysysSession

                session = HysysSession(visible=False)
            else:
                session = make_session()
            session.start()
            light.add(hysys_pid=getattr(session, "own_pid", None))
            with session.deadline(seconds_left(deadline_at, session.open_timeout_s)):
                session.open(copy)
            if reader_factory is not None:
                reader = reader_factory(session, places, plan)
            else:
                reader = LiveReader(session, places, plan, deadline_at=deadline_at)
        code = run_check(
            inputs=inputs,
            reader=reader,
            out_dir=out_dir,
            run_id=run_id,
            bench=args.bench,
            code_commit=commit,
            name=PENDING_FILE,
        )
    except CheckDeadline as error:
        print(f"deadline: {error}; no verdict")
        code = EXIT_DEADLINE
    except AcceptanceError as error:
        print(f"refused: {error}")
        code = EXIT_REFUSED
    except start_refused as error:
        print(f"HYSYS start refused: {error}")
        code = EXIT_START
    except session_errors as error:
        print(f"session error: {type(error).__name__}: {error}")
        code = EXIT_SESSION
    except Exception as error:  # noqa: BLE001 - no verdict: named, exit 8
        print(f"error: {type(error).__name__}: {error}")
        code = EXIT_ERROR
    finally:
        if session is not None:
            try:
                session.quit()
            except Exception as error:  # noqa: BLE001 - its own exit code
                print(f"HYSYS left behind: {error}")
                code = EXIT_LEFT_BEHIND
        # the census, then the gate: a HYSYS of this check left behind keeps the marker
        # (its own process id, kept by the session when it could not end it, or an
        # AspenHysys.exe that did not run before the start; RULES.md section 5)
        behind = rs.left_behind(table, before_start, [session] if session is not None else [])
        if behind:
            code = EXIT_LEFT_BEHIND
        changed = light.close(left_behind=behind)
    if changed:
        print(f"STOP: protected file hash changed: {changed}")
        return EXIT_PROTECTED
    return finish_record(pending, out_dir / "acceptance.json", code)


def finish_record(pending: Path, final: Path, code: int) -> int:
    """The check's record becomes ``acceptance.json`` only after HYSYS has quit and the
    light gate has closed, and only with a verdict (exit 0, 13 or 14), and only while
    ``accepted.hsc`` still has the hash the record names; else it stays under its pending
    name, which no stage reads (review of task 2, finding 5)."""
    if code not in (EXIT_ACCEPTED, EXIT_NOT_ACCEPTED, EXIT_NOT_SEARCHABLE) or not pending.is_file():
        return code
    case = _json(pending).get("case") or {}
    if case.get("path") and case.get("sha256") != sha256_file(case["path"]):
        print("error: accepted.hsc changed after the check hashed it; the record stays pending")
        return EXIT_ERROR
    pending.replace(final)
    return code


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
