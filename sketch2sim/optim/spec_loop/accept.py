"""The acceptance of a base case and its export as a plain base folder.

Brief B-S1, step 8, with amendment 4, item 7. All four rules must hold:

1. gate stage 1 (``gate.run_gate(..., constraints=None)``) gives ``status: ok``: no
   unknown, no sentinel, the balance within the gate's tolerance, the columns converged
   with 0 degrees of freedom;
2. the product stream's mole fraction of the product component is at or above the
   answer sheet's purity;
3. the case saved with the solver free (``accepted.hsc`` in the loop's folder), closed,
   reopened and its gate streams read again: equal within 1e-6 relative;
4. every written value has an allowed source, and none cites a value of a dropped
   class (a ``drawing`` source must name a kept drawing value).

:func:`export_base` then writes the plain base folder through A-S1's
``plain_base.write_plain_base`` (``docs/optimization/sprint/BASE_FOLDER.md``), which
reaches this branch at merge 1; until then the caller passes the module.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .proposals import SOURCES, Proposal
from .status import CasePlan, Lookup, make_lookup

REL_TOL = 1e-6
STREAM_READS = (("Temperature", "C"), ("Pressure", "kPa"), ("MolarFlow", "kgmole/h"))


@dataclass
class Verdict:
    rule: str
    passed: bool
    detail: dict[str, Any] = field(default_factory=dict)

    def record(self) -> dict[str, Any]:
        return {"rule": self.rule, "passed": self.passed, **self.detail}


@dataclass
class AcceptResult:
    verdicts: list[Verdict]
    gate_record: dict[str, Any] | None
    accepted_case: Path | None

    @property
    def accepted(self) -> bool:
        return bool(self.verdicts) and all(v.passed for v in self.verdicts)

    def record(self) -> dict[str, Any]:
        return {
            "accepted": self.accepted,
            "verdicts": [v.record() for v in self.verdicts],
            "accepted_case": None
            if self.accepted_case is None
            else str(self.accepted_case),
        }


def rule_gate(
    session: Any,
    lookup: Lookup,
    inputs: Any,
    *,
    path: Path,
    read_s: float,
    run_gate: Callable[..., dict],
) -> tuple[Verdict, dict]:
    record = run_gate(
        lookup=lookup,
        solver=session.case.Solver,
        inputs=inputs,
        constraints=None,
        path=path,
        read_guard=lambda: session.deadline(read_s),
    )
    return Verdict(
        "gate_stage_1",
        record.get("status") == "ok",
        {"status": record.get("status"), "failure_label": record.get("failure_label")},
    ), record


def rule_purity(
    lookup: Lookup,
    stream: str,
    component: str,
    component_order: Sequence[str],
    target: float,
) -> Verdict:
    try:
        fractions = list(lookup("stream", stream).ComponentMolarFractionValue)
        value = float(fractions[list(component_order).index(component)])
    except Exception as error:  # noqa: BLE001 - an unreadable purity fails the rule
        return Verdict("purity", False, {"error": f"{type(error).__name__}: {error}"})
    return Verdict(
        "purity",
        value >= target,
        {"stream": stream, "component": component, "read": value, "target": target},
    )


def read_streams(
    lookup: Lookup, streams: Sequence[str]
) -> dict[str, dict[str, float | None]]:
    out: dict[str, dict[str, float | None]] = {}
    for stream in streams:
        obj = lookup("stream", stream)
        out[stream] = {}
        for member, unit in STREAM_READS:
            try:
                out[stream][member] = float(getattr(obj, member).GetValue(unit))
            except Exception:  # noqa: BLE001 - an unreadable value differs from any read
                out[stream][member] = None
    return out


def _equal(a: float | None, b: float | None) -> bool:
    if a is None or b is None:
        return False
    return math.isclose(a, b, rel_tol=REL_TOL, abs_tol=1e-9)


def rule_save_reopen(
    session: Any, streams: Sequence[str], path: Path, *, deadline_s: float = 120.0
) -> Verdict:
    """Save with the solver free, close, reopen, read again (``session.save_as`` refuses
    a held solver)."""
    before = read_streams(make_lookup(session), streams)
    with session.deadline(deadline_s):
        session.save_as(path)
    with session.deadline(deadline_s):
        session.close()
    with session.deadline(deadline_s):
        session.open(path)
    after = read_streams(make_lookup(session), streams)
    differ = [
        f"{s}.{m}"
        for s in streams
        for m, _ in STREAM_READS
        if not _equal(before[s][m], after[s][m])
    ]
    return Verdict(
        "save_reopen",
        not differ,
        {"case": str(path), "streams": len(streams), "differ": differ},
    )


def rule_sources(proposals: Sequence[Proposal], kept_ids: Collection[str]) -> Verdict:
    bad = []
    for p in proposals:
        if p.source not in SOURCES:
            bad.append(f"{p.slot or p.object_name}: source {p.source!r}")
        elif p.source == "drawing" and p.ref not in kept_ids:
            bad.append(
                f"{p.slot or p.object_name}: cites {p.ref!r}, no kept drawing value (a dropped class?)"
            )
        elif not p.ref:
            bad.append(f"{p.slot or p.object_name}: no reference")
    return Verdict("sources", not bad, {"written": len(proposals), "refused": bad})


def accept(
    session: Any,
    *,
    plan: CasePlan,
    gate_inputs: Any,
    product: Mapping[str, Any],
    proposals: Sequence[Proposal],
    kept_ids: Collection[str],
    out_dir: Path,
    run_gate: Callable[..., dict] | None = None,
    read_s: float = 60.0,
) -> AcceptResult:
    """The four rules, in order; the save is made only when rules 1 and 2 hold."""
    if run_gate is None:
        from ..gate import run_gate
    out_dir = Path(out_dir)
    lookup = make_lookup(session)
    verdicts: list[Verdict] = []
    gate_verdict, record = rule_gate(
        session,
        lookup,
        gate_inputs,
        path=out_dir / "gate_record.json",
        read_s=read_s,
        run_gate=run_gate,
    )
    verdicts.append(gate_verdict)
    order = (
        list(gate_inputs.component_order)
        if hasattr(gate_inputs, "component_order")
        else list(gate_inputs["component_order"])
    )
    verdicts.append(
        rule_purity(
            lookup,
            product["stream"],
            product["component"],
            order,
            float(product["purity"]),
        )
    )
    accepted_case = None
    if all(v.passed for v in verdicts):
        accepted_case = out_dir / "accepted.hsc"
        streams = sorted({s for u in plan.units for s in (*u.feeds, *u.products)})
        verdicts.append(rule_save_reopen(session, streams, accepted_case))
    else:
        verdicts.append(
            Verdict("save_reopen", False, {"note": "not made: an earlier rule failed"})
        )
    verdicts.append(rule_sources(proposals, kept_ids))
    return AcceptResult(verdicts, record, accepted_case)


# -- the export ---------------------------------------------------------------------------------


def manifest_for(
    *,
    units: Mapping[str, Mapping[str, Any]],
    streams: Mapping[str, Mapping[str, Any]],
) -> dict[str, Any]:
    """``spec_manifest.json`` with the keys ``metrics_engine.plan_from_manifest`` reads:
    per unit id its ``type``, ``energy_stream`` {hysys_name, utility} or, for a column,
    ``energy_streams`` {condenser, reboiler} and ``stages`` {value}, a compressor's
    ``specs.efficiency`` {value, unit: "%"}; per stream id its ``hysys_name``, and for a
    feed only its ``molar_flow`` and ``composition``. ``manifest_sha256`` is filled by
    ``write_plain_base`` (the canonical rule of BASE_FOLDER.md)."""
    return {
        "format": "b-s1-spec-manifest-1",
        "units": {k: dict(v) for k, v in units.items()},
        "streams": {k: dict(v) for k, v in streams.items()},
    }


def lookup_for(
    plan: CasePlan,
    *,
    energy_streams: Sequence[str],
    column_energy_streams: Sequence[str],
) -> dict[str, Any]:
    columns = list(plan.columns)
    streams = sorted({s for u in plan.units for s in (*u.feeds, *u.products)})
    return {
        "names": {
            "stream": streams,
            "energy_stream": sorted(set(energy_streams) | set(column_energy_streams)),
            "column_energy_stream": sorted(column_energy_streams),
            "column_flowsheet": columns,
            "recycle": [],
            "operation": sorted(u.name for u in plan.units),
        },
        "column": columns[0] if columns else None,
    }


def physical_for(
    plan: CasePlan,
    *,
    feed_materials: Mapping[str, str],
    caps: tuple[int, int],
    sources: Mapping[str, str],
) -> dict[str, Any]:
    """``physical.json``: the column cap while searching and while reporting (the same
    member in both sets), no bed, no reference flow, a material id per feed, no credited
    stream (amendment 4, item 6), and the sources (``DEFAULT:`` for handbook values)."""
    search, report = caps
    return {
        "search_settings": [
            ["column_flowsheet", c, "MaximumIterations", int(search)]
            for c in plan.columns
        ],
        "reporting_settings": [
            ["column_flowsheet", c, "MaximumIterations", int(report)]
            for c in plan.columns
        ],
        "beds": [],
        "reference_flows_kgmole_h": {},
        "feed_materials": dict(feed_materials),
        "credited_stream_ids": [],
        "sources": dict(sources),
    }


def base_reads_key(obj: str, name: str, member: str, unit: str) -> str:
    """B-S2's key (its note at its head): ``<object>|<name>|<member>|<unit>``; a column
    specification's goal is ``column_spec|<column>/<spec>|GoalValue|-`` and a tee's split
    ``operation|<tee>|SplitsValue[<index>]|-``."""
    return f"{obj}|{name}|{member}|{unit}"


def export_base(
    out_dir: Path,
    *,
    plain_base: Any,
    base_hsc: Path,
    gate_inputs: Any,
    lookup: Mapping[str, Any],
    physical: Mapping[str, Any],
    manifest: Mapping[str, Any],
    d0_record: Mapping[str, Any] | Path,
    gate_record: Mapping[str, Any] | Path,
    case_name: str,
    kind: str,
    image: Path,
    product: Mapping[str, Any],
    producer: Mapping[str, Any],
    notes: Sequence[str] = (),
    base_reads: Mapping[str, Any] | None = None,
    fork_root: Path | None = None,
) -> Path:
    """``plain_base.write_plain_base(out_dir / "base", ...)``: nothing else goes into
    ``base\\`` (B-S1's own records stay in ``loop\\``)."""
    if producer.get("stage") != "spec_loop":
        raise ValueError("a spec-loop base names the producer stage spec_loop")
    return plain_base.write_plain_base(
        Path(out_dir) / "base",
        base_hsc=base_hsc,
        gate_inputs=gate_inputs,
        lookup=lookup,
        physical=physical,
        manifest=manifest,
        d0_record=d0_record,
        gate_record=gate_record,
        case_name=case_name,
        kind=kind,
        producer=dict(producer),
        image=image,
        product=dict(product),
        notes=list(notes),
        base_reads=base_reads,
        fork_root=fork_root,
    )


class MissingMolecularWeight(ValueError):
    """A component has neither a probe-verified HYSYS read nor a row of the one published
    table (amendment 4, item 2): a named stop."""


def molecular_weights_for(
    components: Sequence[str],
    *,
    read: Callable[[str], float | None] | None = None,
    read_source: str = "",
    table: Mapping[str, float] | None = None,
    table_source: str = "",
) -> tuple[dict[str, float], dict[str, str]]:
    """Each component's molecular weight with its source: the HYSYS read when a probe has
    verified it (``read_source`` names the probe), else the one whole published table of
    ``case_basis`` (``table_source`` names it, DEFAULT), else :class:`MissingMolecularWeight`."""
    weights: dict[str, float] = {}
    sources: dict[str, str] = {}
    missing = []
    for name in components:
        value = None
        if read is not None:
            try:
                value = read(name)
            except Exception:  # noqa: BLE001 - an unreadable weight falls to the table
                value = None
        if isinstance(value, (int, float)) and math.isfinite(value) and value > 0:
            weights[name], sources[name] = float(value), f"HYSYS read ({read_source})"
            continue
        if table is not None and name in table:
            weights[name], sources[name] = (
                float(table[name]),
                f"DEFAULT: {table_source}",
            )
            continue
        missing.append(name)
    if missing:
        raise MissingMolecularWeight(
            f"no verified read and no table row for {missing}: stop and ask"
        )
    return weights, sources
