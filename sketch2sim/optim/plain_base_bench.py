"""Bench: the exporter of an accepted D1 folder into a plain base folder.

Moved out of ``plain_base.py`` by brief A-S1 (intake), task 3, point 5: step D1 and its
folders are bench (STRUCTURE.md, section 10; RULES.md, rule 21). The chain and the search
never import this module. It serves part tests that take run 6's base as bench input, for
example the re-export with base reads of task 3a.

:func:`export_from_d1` writes a plain base folder from an accepted D1 folder and its D0
folder: the gate inputs and the lookup from ``specification.plan_d1`` (or, if it refuses,
from the plan-free functions), the settings sets from the D1 record's recycle writes plus
the column caps (named DEFAULT constants), the bed cross-sections from the manifest's bed
diameters, the void fractions from ``match_report.json`` and the reference flow from the
manifest's fixed fresh feed. CLI: ``python -m sketch2sim.optim.plain_base_bench export-d1``.
"""

from __future__ import annotations

import json
import math
import os
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any

from sketch2sim.optim import gate, spec_manifest
from sketch2sim.optim.evaluator import SETTING_MEMBERS
from sketch2sim.optim.plain_base import (
    BASE_FILE,
    FILES,
    LOOKUP_WORDS,
    PlainBaseError,
    _load_object,
    _number,
    _text,
    check_folder,
    code_identity,
    sha256_file,
    write_plain_base,
)

__all__ = [
    "DEFAULT_TUBES",
    "REPORTING_COLUMN_CAP",
    "RUN6_FLAGS",
    "SEARCH_COLUMN_CAP",
    "export_from_d1",
    "main",
]

DEFAULT_PREFIX = "DEFAULT:"
"""How ``physical.json``'s ``sources`` marks a handbook constant."""

SEARCH_COLUMN_CAP = 1000  # DEFAULT: M1_RUN_PLAN.md:40
"""The column's MaximumIterations in the search settings set: a failed column point is
far cheaper at this cap than at HYSYS's own (M1_RUN_PLAN.md:40)."""

REPORTING_COLUMN_CAP = 10000  # DEFAULT: M1_RUN_PLAN.md:40
"""The column's MaximumIterations in the reporting settings set: HYSYS's own cap, the
one the base case was solved at (M1_RUN_PLAN.md:40; the D1 record writes no cap)."""

DEFAULT_TUBES = 1  # DEFAULT: HYSYS's NumberOfTubes of a new PFR
"""The tubes of a bed whose manifest names none; E1 checks pi/4 x D^2 x N on the case."""

RUN6_FLAGS: Mapping[str, bool] = MappingProxyType(
    {
        "run3_acceptance": True,
        "partial_held_stoichiometry": True,
        "conditioned_cs4": True,
    }
)
"""The three ``plan_d1`` flags run 6 was planned with (brief A-S1, section 3)."""


# -- the D1 exporter (step 2) -------------------------------------------------------------


@dataclass(frozen=True)
class _Source:
    """What the export takes from a D1 plan, or from the plan-free functions."""

    gate_inputs: gate.GateInputs
    lookup_names: Mapping[str, frozenset[str]]
    column: str | None
    beds: tuple[tuple[str, str], ...]  # (hysys_name, outlet)
    recycles: tuple[str, ...]
    inputs: Mapping[str, Any] | None  # the plan's provenance, None on the fallback


def _read_json(path: Path) -> dict[str, Any]:
    problems: list[str] = []
    if not path.is_file():
        raise PlainBaseError(f"{path} is not a file")
    data = _load_object(path, problems)
    if data is None:
        raise PlainBaseError([f"{path}: {p}" for p in problems])
    return data


def _workbook_utilities(workbook: Path) -> dict[str, dict[str, Any]]:
    """The workbook's utilities table as ``plan_d1`` takes it (tag and ``needs_tag``)."""
    from sketch2sim.optim.settings.catalogue import UTILITY_RULES
    from sketch2sim.optim.settings.loader import read_workbook

    entries = read_workbook(workbook).wide["tbl_utilities"]
    return {
        row.get("utility"): {
            "hysys_utility_tag": row.get("hysys_utility_tag"),
            "needs_tag": UTILITY_RULES[row.get("utility")].needs_tag,
        }
        for row in entries
    }


def _from_plan(plan: Any) -> _Source:
    from sketch2sim.optim.specification import _thaw

    return _Source(
        gate_inputs=plan.gate_inputs,
        lookup_names=plan.lookup_names,
        column=plan.column,
        beds=tuple((b.hysys_name, b.outlet) for b in plan.beds),
        recycles=tuple(plan.recycles),
        inputs=_thaw(plan.inputs),
    )


def _plan_free(
    manifest: Mapping[str, Any], d0_record: Mapping[str, Any], product: tuple[str, str]
) -> _Source:
    """The fallback of section 3: ``gate_inputs``, ``_lookup_names``, the reactors'
    beds and the D0 recycles, with no plan."""
    from sketch2sim.optim import specification as spec_module

    spec = spec_manifest.parse_manifest(manifest)
    d0 = spec_module.read_d0_record(d0_record)
    columns = [
        d0.units[uid].hysys_name
        for uid, unit in spec.units.items()
        if isinstance(unit, spec_manifest.Column)
    ]
    if len(columns) > 1:
        raise PlainBaseError("the manifest names more than one column")
    beds = []
    for unit in spec.units.values():
        if isinstance(unit, spec_manifest.Reactor):
            for bed in unit.beds:
                op = d0.operations.get(bed.hysys_name)
                if op is None or len(op.products) != 1:
                    raise PlainBaseError(
                        f"the D0 record holds no one-outlet operation {bed.hysys_name!r}"
                    )
                beds.append((bed.hysys_name, op.products[0]))
    return _Source(
        gate_inputs=spec_module.gate_inputs(spec, d0, product=product),
        lookup_names=spec_module._lookup_names(spec, d0),
        column=columns[0] if columns else None,
        beds=tuple(beds),
        recycles=tuple(r.hysys_name for r in d0.recycles.values()),
        inputs=None,
    )


_STREAM_WRITES = frozenset({"Temperature", "Pressure", "MolarFlow", "ComponentMolarFraction"})
_OPERATION_WRITES = frozenset(
    {
        "VesselPressureDrop",
        "PressureDrop",
        "AdiabaticEfficiencyValue",
        "CompAdiabaticEffValue",
        "SplitsValue",
        "PressureDropValue",
        "TubeDiameterValue",
        "TubeLengthValue",
        "NumberOfSegments",
    }
)


def _against_record(
    source: _Source, d1_record: Mapping[str, Any], gate_record: Mapping[str, Any]
) -> list[str]:
    """Where the export's names differ from the D1 record's objects and gate (brief
    section 10: a reason to stop and ask)."""
    problems = []
    names = source.lookup_names
    hidden = gate_record.get("hidden") or {}
    if set(hidden.get("columns") or {}) != ({source.column} if source.column else set()):
        problems.append(
            f"the gate record's columns {sorted(hidden.get('columns') or {})} are not "
            f"the export's column {source.column!r}"
        )
    if set(hidden.get("recycles") or {}) != set(source.recycles):
        problems.append(
            f"the gate record's recycles {sorted(hidden.get('recycles') or {})} are not "
            f"the export's {sorted(source.recycles)}"
        )
    if source.column is not None and [c.name for c in source.gate_inputs.columns] != [
        source.column
    ]:
        problems.append("the gate inputs' column is not the export's column")
    objects = d1_record.get("objects")
    if not isinstance(objects, Mapping):
        return problems + ["d1_record.json holds no objects"]
    bed_names = {b for b, _ in source.beds}
    for name, entry in objects.items():
        writes = entry.get("writes") if isinstance(entry, Mapping) else None
        members = {w.get("member") for w in writes or () if isinstance(w, Mapping)}
        if members & set(SETTING_MEMBERS["recycle"]):
            if name not in names["recycle"]:
                problems.append(f"the D1 record's recycle {name!r} is not a lookup recycle")
        elif "TopStagePressure" in members:
            if name != source.column:
                problems.append(f"the D1 record's column {name!r} is not the export's")
        elif "TubeLengthValue" in members:
            if name not in bed_names or name not in names["operation"]:
                problems.append(f"the D1 record's bed {name!r} is not an exported bed")
        elif members & _STREAM_WRITES:
            if name not in names["stream"]:
                problems.append(f"the D1 record's stream {name!r} is not a lookup stream")
        elif members & _OPERATION_WRITES:
            if name not in names["operation"]:
                problems.append(
                    f"the D1 record's operation {name!r} is not a lookup operation"
                )
    return problems


def _record_settings(
    d1_record: Mapping[str, Any], recycles: Sequence[str]
) -> tuple[list[list[Any]], list[str]]:
    """Each recycle's settings members as D1 left them (the last write read back)."""
    rows: list[list[Any]] = []
    problems = []
    objects = d1_record.get("objects") or {}
    for name in sorted(recycles):
        entry = objects.get(name)
        last: dict[str, Any] = {}
        for write in (entry or {}).get("writes", ()):
            member = write.get("member")
            if member in SETTING_MEMBERS["recycle"] and write.get("ok") is True:
                last[member] = write.get("read_back")
        if not last:
            problems.append(f"the D1 record holds no settings write of recycle {name!r}")
        rows += [["recycle", name, member, value] for member, value in sorted(last.items())]
    return rows, problems


def _manifest_beds(manifest: Mapping[str, Any]) -> dict[str, Mapping[str, Any]]:
    out = {}
    for unit in (manifest.get("units") or {}).values():
        if isinstance(unit, Mapping) and isinstance(unit.get("beds"), list):
            for bed in unit["beds"]:
                out[bed["hysys_name"]] = bed.get("specs") or {}
    return out


def _spec_value(specs: Mapping[str, Any], key: str, unit: str | None) -> float | None:
    entry = specs.get(key)
    if not isinstance(entry, Mapping) or not _number(entry.get("value")):
        return None
    if unit is not None and entry.get("unit") != unit:
        return None
    return float(entry["value"])


def _reference_flows(
    manifest: Mapping[str, Any],
) -> tuple[dict[str, float], dict[str, str]]:
    """A tunable fresh-feed flow (a mark with a ``variable_id``) is written as a ratio
    to the one fixed fresh feed: that feed's ``molar_flow`` in kgmole/h."""
    streams = manifest.get("streams") or {}
    fixed, tunable = [], []
    for stream_id, entry in sorted(streams.items()):
        flow = entry.get("molar_flow") if isinstance(entry, Mapping) else None
        if not isinstance(flow, Mapping):
            continue
        if flow.get("role") == "fixed":
            fixed.append((stream_id, flow))
        elif flow.get("role") == "tunable" and _text(flow.get("variable_id")):
            tunable.append((stream_id, flow))
    if not tunable:
        return {}, {}
    if len(fixed) != 1:
        raise PlainBaseError(
            f"{len(fixed)} fixed fresh feeds: a ratio flow needs exactly one reference"
        )
    reference_id, reference = fixed[0]
    if reference.get("unit") != "kgmole/h" or not (
        _number(reference.get("value")) and reference["value"] > 0
    ):
        raise PlainBaseError(
            f"streams.{reference_id}.molar_flow is not a flow above 0 in kgmole/h"
        )
    flows = {flow["variable_id"]: float(reference["value"]) for _, flow in tunable}
    sources = {
        f"reference_flows_kgmole_h.{flow['variable_id']}": (
            f"spec_manifest.json streams.{reference_id}.molar_flow (the one fixed fresh "
            f"feed); the variable marks streams.{stream_id}.molar_flow"
        )
        for stream_id, flow in tunable
    }
    return flows, sources


def export_from_d1(
    d1_dir: str | os.PathLike[str],
    d0_dir: str | os.PathLike[str],
    dest: str | os.PathLike[str],
    *,
    image: str | os.PathLike[str],
    product_stream_id: str,
    product_component: str,
    feeds: Mapping[str, str],
    credited: Sequence[str] | None,
    design_basis: str | os.PathLike[str],
    registry: str | os.PathLike[str],
    workbook: str | os.PathLike[str],
    case_name: str | None = None,
    fork_root: str | os.PathLike[str] | None = None,
    planner: Any = None,
) -> Path:
    """Write a plain base folder at ``dest`` from an accepted D1 folder (``base.hsc``,
    ``d1_record.json``, ``gate_record.json``, ``match_report.json``,
    ``spec_manifest.json``) and its D0 folder (``d0_record.json``, ``completed.hsc``).

    ``base.hsc`` is hashed first, and the copy must have that hash. The plan comes from
    ``specification.plan_d1`` with run 6's flags (``planner`` replaces it in tests);
    if it refuses, from the plan-free functions, with ``"plan_source": "fallback"`` and
    the refusal in ``notes``. Either way the export's names must agree with the D1
    record's objects and gate, or nothing is written. The D1 folder is only read."""
    from sketch2sim.optim import specification as spec_module
    from sketch2sim.optim.design_basis import parse_design_basis
    from sketch2sim.optim.hysys.com_facts import load_registry

    d1_dir, d0_dir = Path(d1_dir), Path(d0_dir)
    base_hsc = d1_dir / BASE_FILE
    if not base_hsc.is_file():
        raise PlainBaseError(f"{base_hsc} is not a file")
    start_sha256 = sha256_file(base_hsc)  # the hash taken at the start
    d1_record = _read_json(d1_dir / "d1_record.json")
    gate_record = _read_json(d1_dir / FILES["gate_record"])
    match_report = _read_json(d1_dir / "match_report.json")
    manifest = _read_json(d1_dir / FILES["manifest"])
    d0_record = _read_json(d0_dir / FILES["d0_record"])
    completed = d0_dir / "completed.hsc"
    product = (product_stream_id, product_component)
    notes: list[str] = []

    planner = planner if planner is not None else spec_module.plan_d1
    try:
        plan = planner(
            manifest,
            d0_record,
            parse_design_basis(_read_json(Path(design_basis))),
            product=product,
            registry=load_registry(Path(registry)),
            utilities=_workbook_utilities(Path(workbook)),
            case_file=completed,
            **RUN6_FLAGS,
        )
    except spec_module.SpecificationError as error:
        refusal = "; ".join(getattr(error, "problems", ()) or (str(error),))
        notes += ['"plan_source": "fallback"', f"plan_d1 refused: {refusal}"]
        try:
            source = _plan_free(manifest, d0_record, product)
        except (spec_module.SpecificationError, spec_manifest.SpecManifestError) as e:
            raise PlainBaseError(f"plan_d1 refused ({refusal}) and so did the plan-free path: {e}") from None
    else:
        source = _from_plan(plan)
        notes.append('"plan_source": "plan_d1" (run3_acceptance, partial_held_stoichiometry, conditioned_cs4)')
        recorded = d1_record.get("inputs") or {}
        differ = sorted(k for k in recorded if source.inputs.get(k) != recorded[k])
        notes.append(
            "plan inputs equal to d1_record.json inputs"
            if not differ
            else "plan inputs differ from d1_record.json inputs in: "
            + "; ".join(
                f"{k} (record {recorded[k]!r:.80}, today {source.inputs.get(k)!r:.80})"
                for k in differ
            )
        )
    problems = _against_record(source, d1_record, gate_record)
    if problems:
        raise PlainBaseError(
            ["the export differs from the D1 record (stop and ask Haochen)", *problems]
        )

    # the physical inputs
    settings_rows, problems = _record_settings(d1_record, source.recycles)
    if problems:
        raise PlainBaseError(problems)
    search = list(settings_rows)
    reporting = list(settings_rows)
    sources: dict[str, str] = {
        "search_settings": "d1_record.json objects: each recycle's settings writes, read back",
        "reporting_settings": "d1_record.json objects: each recycle's settings writes, read back",
    }
    if source.column is not None:
        search.append(["column_flowsheet", source.column, "MaximumIterations", SEARCH_COLUMN_CAP])
        reporting.append(
            ["column_flowsheet", source.column, "MaximumIterations", REPORTING_COLUMN_CAP]
        )
        sources["search_settings.column_cap"] = (
            f"{DEFAULT_PREFIX} SEARCH_COLUMN_CAP {SEARCH_COLUMN_CAP} (M1_RUN_PLAN.md:40)"
        )
        sources["reporting_settings.column_cap"] = (
            f"{DEFAULT_PREFIX} REPORTING_COLUMN_CAP {REPORTING_COLUMN_CAP}, HYSYS's own "
            "cap (M1_RUN_PLAN.md:40)"
        )
    manifest_beds = _manifest_beds(manifest)
    voids = match_report.get("void_fractions") or {}
    beds = []
    for name, outlet in source.beds:
        specs = manifest_beds.get(name)
        diameter = None if specs is None else _spec_value(specs, "diameter", "m")
        if diameter is None or diameter <= 0:
            raise PlainBaseError(f"the manifest gives bed {name!r} no diameter in m")
        tubes = _spec_value(specs, "tubes", None)
        if tubes is None:
            tubes = DEFAULT_TUBES
            sources[f"beds.{name}.tubes"] = (
                f"{DEFAULT_PREFIX} {DEFAULT_TUBES} tube, HYSYS's NumberOfTubes of a new "
                "PFR; E1 checks pi/4 x D^2 x N on the case"
            )
        void = voids.get(name)
        if not _number(void):
            raise PlainBaseError(f"match_report.json gives bed {name!r} no void fraction")
        specified = _spec_value(specs, "void_fraction", None)
        if specified is not None and specified != void:
            notes.append(
                f"bed {name}: match_report.json void fraction {void} differs from the "
                f"manifest's {specified}; the match report's is used"
            )
        beds.append(
            {
                "hysys_name": name,
                "outlet": outlet,
                "area_m2": math.pi / 4.0 * diameter**2 * tubes,
                "void_fraction": float(void),
            }
        )
        sources[f"beds.{name}"] = (
            f"area_m2 = pi/4 x D^2 x tubes with D from spec_manifest.json (bed "
            f"{name}, specs.diameter); void_fraction from match_report.json"
        )
    flows, flow_sources = _reference_flows(manifest)
    sources.update(flow_sources)
    external = {
        sid
        for sid, s in (manifest.get("streams") or {}).items()
        if isinstance(s, Mapping) and s.get("molar_flow") is not None
    }
    if set(feeds) != external:
        raise PlainBaseError(
            f"feeds name {sorted(feeds)}, the manifest's fresh feeds are {sorted(external)}"
        )
    if credited is not None:
        unknown = sorted(set(credited) - set(manifest.get("streams") or {}))
        if unknown:
            raise PlainBaseError(f"credited streams {unknown} are not manifest streams")
    sources["feed_materials"] = "export-d1 --feed (the caller)"
    sources["credited_stream_ids"] = "export-d1 --credited (the caller; null: none named)"
    physical = {
        "search_settings": search,
        "reporting_settings": reporting,
        "beds": beds,
        "reference_flows_kgmole_h": flows,
        "feed_materials": dict(feeds),
        "credited_stream_ids": None if credited is None else list(credited),
        "sources": sources,
    }
    lookup = {
        "names": {word: sorted(source.lookup_names[word]) for word in LOOKUP_WORDS},
        "column": source.column,
    }
    # the gate inputs name the product stream by D0's handle table (gate_inputs())
    stream = source.gate_inputs.product.stream
    if source.gate_inputs.product.component != product_component:
        raise PlainBaseError("the gate inputs' product component is not the one asked for")
    commit, dirty = code_identity()
    notes += [
        f"exported by plain_base.export_from_d1 at commit {commit}"
        + (" (work tree dirty)" if dirty else ""),
        f"source {d1_dir / 'd1_record.json'} sha256 {sha256_file(d1_dir / 'd1_record.json')}",
        f"source {d1_dir / 'match_report.json'} sha256 "
        f"{sha256_file(d1_dir / 'match_report.json')}",
        f"source {completed} sha256 "
        + (sha256_file(completed) if completed.is_file() else "(missing)"),
        f"source base.hsc sha256 {start_sha256} (taken at the start of the export)",
    ]
    return write_plain_base(
        dest,
        base_hsc=base_hsc,
        base_sha256=start_sha256,
        gate_inputs=source.gate_inputs,
        lookup=lookup,
        physical=physical,
        manifest=d1_dir / FILES["manifest"],
        d0_record=d0_dir / FILES["d0_record"],
        gate_record=d1_dir / FILES["gate_record"],
        case_name=case_name or d1_record.get("run_name") or "d1",
        kind="development",
        producer={
            "stage": "d1",
            "run_id": str(d1_record.get("run_id") or "unknown"),
            "code_commit": commit,
        },
        image=image,
        product={
            "stream_id": product_stream_id,
            "stream": stream,
            "component": product_component,
        },
        notes=notes,
        fork_root=fork_root,
    )


def _pairs(values: Sequence[str] | None, what: str) -> dict[str, str]:
    out = {}
    for value in values or ():
        key, sep, item = value.partition("=")
        if not sep or not key or not item:
            raise PlainBaseError(f"{what} is <stream id>=<material id>, not {value!r}")
        out[key] = item
    return out


def main(argv: Sequence[str] | None = None) -> int:
    """``python -m sketch2sim.optim.plain_base_bench export-d1 --d1 D --d0 D --dest D
    --image P --product-stream S --product-component C --feed S=M [--feed ...]
    [--credited S ...] --design-basis P --registry P --workbook P [--case-name N]
    [--fork-root R]``: write a plain base folder from a D1 folder, then check it as
    ``plain_base check`` does (its summary line, exit 0; or the problems, exit 7)."""
    import argparse
    import sys

    parser = argparse.ArgumentParser(prog="python -m sketch2sim.optim.plain_base_bench")
    commands = parser.add_subparsers(dest="command", required=True)
    export = commands.add_parser("export-d1", help="write a plain base from a D1 folder")
    for flag in (
        "--d1",
        "--d0",
        "--dest",
        "--image",
        "--design-basis",
        "--registry",
        "--workbook",
    ):
        export.add_argument(flag, type=Path, required=True)
    export.add_argument("--product-stream", required=True)
    export.add_argument("--product-component", required=True)
    export.add_argument("--feed", action="append", required=True)
    export.add_argument("--credited", action="append")
    export.add_argument("--case-name")
    export.add_argument("--fork-root", type=Path)
    args = parser.parse_args(argv)
    try:
        folder = export_from_d1(
            args.d1,
            args.d0,
            args.dest,
            image=args.image,
            product_stream_id=args.product_stream,
            product_component=args.product_component,
            feeds=_pairs(args.feed, "--feed"),
            credited=args.credited,
            design_basis=args.design_basis,
            registry=args.registry,
            workbook=args.workbook,
            case_name=args.case_name,
            fork_root=args.fork_root,
        )
        base = check_folder(folder)
    except PlainBaseError as error:
        for problem in error.problems:
            print(f"refused: {problem}", file=sys.stderr)
        return 7
    print(
        json.dumps(
            {
                "folder": str(base.folder),
                "case_name": base.case_name,
                "kind": base.kind,
                "base_sha256": base.base_sha256,
                "manifest_sha256": base.manifest_sha256,
                "plain_base_sha256": base.index_sha256,
            }
        )
    )
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
