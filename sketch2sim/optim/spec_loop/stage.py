"""The command's stage ``loop``: from D0's completed case to an accepted, exported base.

Brief B-S1, steps 7, 8 and 10, with amendment 4, items 4, 7 and 10. In order:

1. The inputs: D0's newest record whose completed case exists, the fork's build and its
   IR, the case (:mod:`.case`), the slots the filler fills (without those this stage
   owns: :data:`LOOP_OWNED`) and the answers by slot, kept in ``slots.json``.
2. The build's own writes (amendment 4, item 7), classed by code: one of a dropped class
   goes to ``dropped_drawing_values.json`` with origin ``fork_build`` (its place, class
   and unit, never its value); a column specification among them is switched off with
   the others below, and the column is then reset (logged).
3. A copy of D0's completed case, ``loop/<run_id>/work.hsc``, opened in a session.
4. The column, with the solver free: a total condenser's type (``CondenserType``, never
   under the hold), the start cap from ``defaults.csv``, a partial condenser's
   temperature specification created when it is missing (as D1 does: ``Specifications.
   Add`` with ``clmtempspec``, bound to the condenser's stage); then, under one hold, the
   start pair active and every other specification off.
5. The fill (the reader and A1 when a ``run_agent`` is given; else the fallback from the
   answers and ``defaults.csv``) and a pre-round: every filled value but the column's
   specifications, written under one hold and released, so that the column feed is
   solved; its flow and the light key's fraction are read for the start pair
   (``templates.start_pair``: D = F z / x_D, the reflux ratio from
   ``case_basis.default_reflux`` on ``case_basis.alpha_from_boiling_points``; the
   heavy key is the component that boils next above the light key). The boiling points
   and molecular weights come from ``properties``, a read through members a probe has
   verified (probe 20, part (e)); without it the stage stops by name and asks.
6. The loop (:func:`.loop.run_spec_loop`): the fill with the start pair (source
   ``rule``), the final pair (purity with the reflux ratio) once the start pair has
   solved, then repairs by the chooser (A-S3's when given, else :class:`PlainChooser`).
7. Acceptance (:func:`.accept.accept`), ``loop/base_snapshot.json`` for
   ``tools/sprint/compare_oracle2.py``, the export (:func:`.accept.export_base` through
   A-S1's ``plain_base``) and ``run_search --dry-run`` on the new base folder with its
   output kept (amendment 4, item 10).

The stage returns an outcome word that the command maps to its exit code.
"""

from __future__ import annotations

import base64
import hashlib
import json
import math
import re
import shutil
import subprocess
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..hysys import SessionError, StartRefused
from ..hysys.com_facts import load_registry
from . import d0_driver
from .accept import (
    accept,
    export_base,
    lookup_for,
    manifest_for,
    molecular_weights_for,
    physical_for,
    read_streams,
)
from .answers import AnswerSheet
from .case import CONDENSER_TEMPERATURE, CaseObjects, answers_by_slot, case_from_d0
from .loop import (
    RepairAction,
    SpecLoopResult,
    active_specs,
    every_spec,
    run_spec_loop,
    switch_pair,
    wanted_specs,
)
from .proposals import Proposal, check_proposal
from .status import UnsolvedReport, make_lookup, read_status
from .templates import (
    column_cap,
    load_defaults,
    release_deadline_s,
    slot,
    slot_for,
    start_pair,
)
from .values_agent import (
    SPEC_CLASSES,
    FillResult,
    fallback_fill,
    fill,
    instances_for,
    write_dropped,
)
from .writer import Door, DoorItem

START_PAIR = ("reflux_ratio", "distillate_rate")
FINAL_PAIR = ("purity", "reflux_ratio")
LOOP_OWNED = frozenset(
    {
        "condenser_type",
        "start_reflux_ratio",
        "start_distillate_rate",
        "final_recovery",
        "final_reflux_ratio",
    }
)
"""Column slots this stage fills itself: the condenser type (written with the solver free),
the start pair (a rule), and the final pair's reflux ratio, which is the start pair's
(one specification) and its recovery (not in the final pair)."""
COLUMN_ENERGY_NAMES = ("Q-Condenser", "Q-Reboiler")
"""The energy streams of the fork's distillation template (the cs4 build's base folder
names its condenser's and reboiler's so)."""
OPEN_S = 120.0
COLUMN_S = 120.0
END_RESERVE_S = 420.0
"""Kept from the wall deadline after the loop: acceptance (its gate and its save and
reopen), the export and the quit."""
CONDENSER_TOTAL = 1


class LoopStop(d0_driver.D0DriverStop):
    """A named stop of the loop stage: ``questions.json`` says what it needs."""

    def __init__(
        self, code: str, message: str, questions: Sequence[Mapping[str, Any]] = ()
    ):
        super().__init__(message, questions)
        self.code = code


@dataclass
class LoopDeps:
    """What the stage takes that a test replaces or that arrives at merge 1."""

    session_factory: Callable[[Callable[[str, dict], None]], Any]
    image: Path
    settings: Path
    case_name: str
    commit: str | None = None
    run_agent: Callable[..., Any] | None = None
    agent_ctx: Any = None
    case_basis: Any = None
    plain_base: Any = None
    properties: (
        Callable[[Any, Sequence[str]], Mapping[str, Mapping[str, Any]]] | None
    ) = None
    chooser: (
        Callable[[UnsolvedReport, int, Sequence[RepairAction]], RepairAction] | None
    ) = None
    run_gate: Callable[..., dict] | None = None
    dry_run: Callable[[Path, Path], Mapping[str, Any]] | None = None
    fork_root: Path | None = None
    reactions: Path | None = None
    """The user sheet's ``reactions.json`` (``--reactions``), for the reaction step."""


@dataclass
class StageFiller:
    """``loop.ValueFiller`` for the stage: the round-0 fill is fixed before the loop (the
    answers, the defaults, the start pair); repairs go to the chooser."""

    first: FillResult
    chooser: Callable[[UnsolvedReport, int, Sequence[RepairAction]], RepairAction]

    def fill(self, report: Mapping[str, Any] | None) -> FillResult:
        return self.first

    def choose_repair(
        self, report: UnsolvedReport, round_: int, history: Sequence[RepairAction]
    ) -> RepairAction:
        return self.chooser(report, round_, history)


@dataclass
class PlainChooser:
    """The repair chooser of a run without A-S3: reset and run, then raise the cap once,
    then stop."""

    order: tuple[str, ...] = ("reset_and_run", "raise_cap_once", "stop")
    asked: list[int] = field(default_factory=list)

    def __call__(
        self, report: UnsolvedReport, round_: int, history: Sequence[RepairAction]
    ) -> RepairAction:
        self.asked.append(round_)
        kind = self.order[min(round_ - 1, len(self.order) - 1)]
        return RepairAction(kind, reason="the plain chooser's fixed order")


# -- the inputs ------------------------------------------------------------------------------


def completed_case(folder: Any, record: Mapping[str, Any]) -> Path | None:
    """D0's completed case (``completed_case``: its path relative to the run folder, its
    size and SHA-256), when the file is there with that hash."""
    entry = record.get("completed_case")
    if not isinstance(entry, Mapping) or not isinstance(entry.get("path"), str):
        return None
    path = Path(folder.path) / entry["path"]
    if not path.is_file():
        return None
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    return path if digest == entry.get("sha256") else None


def find_d0_record(folder: Any) -> tuple[Path, dict[str, Any]]:
    """D0's newest record in ``d0/`` whose completed case is there, unchanged."""
    found = []
    for path in sorted((Path(folder.path) / "d0").glob("*/d0_record.json")):
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if completed_case(folder, record) is not None:
            found.append((path, record))
    if not found:
        raise LoopStop(
            "no_d0_case",
            "the run folder holds no D0 record with a completed case: run --stage d0 first",
            [
                {
                    "id": "q_d0",
                    "about": "d0",
                    "asked": "a completed D0 stage in this run folder",
                }
            ],
        )
    return found[-1]


_SPEC_ITEM = re.compile(r"Specifications\.Item\(\s*['\"]([^'\"]+)['\"]")


def classify_fork_write(write: Mapping[str, Any]) -> dict[str, Any]:
    """The class of one value the fork's build wrote, read from its code (never its
    value): a column specification by its name, else by the member written."""
    code = str(write.get("code", ""))
    spec = _SPEC_ITEM.search(code)
    unit = next(iter(re.findall(r",\s*['\"]([^'\"]*)['\"]\s*\)", code)), "")
    if spec:
        name = spec.group(1)
        low = name.lower()
        if "reflux" in low:
            cls = "reflux"
        elif "boil" in low:
            cls = "boil_up"
        elif "temp" in low:
            cls = "temperature"
        elif "frac" in low or "purity" in low:
            cls = "purity"
        else:
            cls = (
                "flow" if ("rate" in low or "flow" in low or "draw" in low) else "other"
            )
        return {
            "place": f"specification {name}",
            "spec": name,
            "class": cls,
            "unit": unit,
            "line": write.get("line"),
        }
    member = str(write.get("member", ""))
    text = f"{code} {member}"
    if "HeatFlow" in text or "Duty" in text:
        cls = "duty"
    elif "Power" in text:
        cls = "power"
    elif "PressureDrop" in text:
        cls = "pressure_drop"
    elif "Pressure" in text:
        cls = "pressure"
    elif "Temperature" in text:
        cls = "temperature"
    elif "Flow" in text:
        cls = "flow"
    else:
        cls = "other"
    if " = " in code:  # an assignment: its target only
        place = code.split(" = ", 1)[0]
    elif code.endswith(")") and "(" in code:  # a call: without its arguments
        place = code[: code.rfind("(")]
    else:
        place = member
    place = re.sub(r"[-+]?\b\d+\.\d*(?:[eE][-+]?\d+)?\b", "#", place)
    return {
        "place": place[:120],
        "spec": None,
        "class": cls,
        "unit": unit,
        "line": write.get("line"),
    }


def fork_build_writes(
    writes: Sequence[Mapping[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """(dropped, kept): a write of a class FREEZE.md rule 5 does not name is dropped."""
    dropped, kept = [], []
    for write in writes:
        item = classify_fork_write(write)
        (kept if item["class"] in SPEC_CLASSES else dropped).append(item)
    return dropped, kept


# -- the column, the pre-round and the start pair -------------------------------------------


def prepare_column(
    session: Any,
    lookup: Callable[[str, str], Any],
    case: CaseObjects,
    *,
    cap: int,
    switch_off: Sequence[str],
    reset: bool,
    release_s: float,
    log: Callable[[str, dict], None],
    door: Door,
) -> tuple[list[Proposal], tuple[str, ...]]:
    """The column before the loop (see the module's text, item 4); returns the switch
    proposals written and every specification of the column. The switch writes
    ``IsActive`` on every name of ``Specifications.Names`` (the template's other
    specifications among them) and reads ``ActiveSpecifications.Names`` back: a
    difference from the wanted set is a named stop (review 3, blocker 1; as D1's
    ``activate``)."""
    column = case.column
    keep = [CONDENSER_TEMPERATURE] if case.partial else []
    cf = lookup("column_flowsheet", column)
    free = []  # written with the solver free, through the door
    if not case.partial:
        free.append(
            Proposal(
                "condenser",
                f"{column}/Condenser",
                "CondenserType",
                "put",
                CONDENSER_TOTAL,
                "",
                "rule",
                "d0_driver.condenser_type",
                f"{case.column_label}:condenser_type",
            )
        )
    free.append(
        Proposal(
            "column_flowsheet",
            column,
            "MaximumIterations",
            "put",
            int(cap),
            "",
            "repair",
            "COLUMN-CAP-START",
            "cap",
        )
    )
    door.write(
        [
            DoorItem(p, slot_for(p.object_kind, p.member, p.access, p.slot))
            for p in free
        ],
        part="column",
        round_=0,
        by="rule",
        held=False,
    )
    log("column_cap", {"column": column, "cap": int(cap)})
    if not case.partial:
        log("condenser_type", {"column": column, "type": "total"})
    if case.partial and CONDENSER_TEMPERATURE not in every_spec(lookup, column):
        # made as D1 makes it, each call through the door's block
        record = {
            "object_kind": "column_flowsheet",
            "object_name": column,
            "source": "rule",
            "ref": "condenser_temperature_spec",
        }
        spec_name = f"{column}/{CONDENSER_TEMPERATURE}"
        with door.block(
            "condenser temperature specification",
            part="column",
            round_=0,
            by="rule",
        ) as block:
            spec = block.call(
                "add",
                lambda: cf.Specifications.Add(CONDENSER_TEMPERATURE, "clmtempspec"),
                {
                    **record,
                    "member": "Specifications.Add",
                    "access": "call",
                    "value": CONDENSER_TEMPERATURE,
                },
            )
            condenser = block.call(
                "condenser",
                lambda: cf.Operations.Item("Condenser"),
                {
                    **record,
                    "member": "Operations.Item",
                    "access": "get",
                    "value": "Condenser",
                },
            )
            stage = block.call(
                "its stage",
                lambda: condenser.SeparationStage,
                {
                    **record,
                    "object_kind": "condenser",
                    "object_name": f"{column}/Condenser",
                    "member": "SeparationStage",
                    "access": "get",
                },
            )
            block.call(
                "bind",
                lambda: setattr(spec, "SpecifiedStage", stage),
                {
                    **record,
                    "object_kind": "column_specification",
                    "object_name": spec_name,
                    "member": "SpecifiedStage",
                    "access": "put",
                },
            )
            bound = str(
                block.call(
                    "read the binding",
                    lambda: spec.SpecifiedStage.name,
                    {
                        **record,
                        "object_kind": "column_specification",
                        "object_name": spec_name,
                        "member": "SpecifiedStage",
                        "access": "get",
                    },
                )
            )
        if bound != "Condenser":
            raise LoopStop(
                "condenser_spec",
                f"{CONDENSER_TEMPERATURE} is bound to {bound!r}, not the condenser",
            )
        log("condenser_temperature_spec", {"column": column, "made": True})
    elif case.partial:
        log("condenser_temperature_spec", {"column": column, "made": False})
    every = every_spec(lookup, column)  # read again: the block may have made one
    wanted = wanted_specs(START_PAIR, case.spec_names, keep)
    missing = sorted(wanted - set(every))
    if missing:
        raise LoopStop(
            "spec_missing",
            f"the column {column!r} has no specification {missing}",
            [
                {
                    "id": "q_specs",
                    "about": column,
                    "asked": "the column's specifications",
                    "every": list(every),
                }
            ],
        )
    log(
        "column_specs",
        {
            "column": column,
            "every": list(every),
            "wanted": sorted(wanted),
            "fork_build_off": list(switch_off),
        },
    )
    switches = switch_pair(column, START_PAIR, case.spec_names, keep, every)
    result = door.write(
        [DoorItem(p) for p in switches], part="column", round_=0, by="rule"
    )
    if result.failed or result.refused:
        raise LoopStop(
            "start_pair_switch",
            "the start pair could not be switched on: "
            + "; ".join(
                [
                    f"{x['object_name']}: {x['error'] or 'read back differs'}"
                    for x in result.failed
                ]
                + [f"{i.proposal.object_name}: {p}" for i, p in result.refused]
            ),
        )
    back = set(active_specs(lookup, column))
    log(
        "active_specs",
        {"column": column, "read": sorted(back), "wanted": sorted(wanted)},
    )
    if back != wanted:
        raise LoopStop(
            "spec_switch_mismatch",
            f"after the switch the active specifications of {column!r} are"
            f" {sorted(back)}, not {sorted(wanted)}",
        )
    if reset:
        with session.deadline(COLUMN_S):
            cf.Reset()
        log("column_reset", {"column": column, "reason": "fork_build"})
    return switches, every


def read_feed(
    lookup: Callable[[str, str], Any],
    stream: str,
    component: str,
    order: Sequence[str],
) -> tuple[float | None, float | None]:
    """The stream's flow (kgmole/h) and the component's mole fraction; None when unknown."""
    obj = lookup("stream", stream)
    try:
        flow = float(obj.MolarFlow.GetValue("kgmole/h"))
    except Exception:  # noqa: BLE001 - unknown
        flow = None
    try:
        z = float(list(obj.ComponentMolarFractionValue)[list(order).index(component)])
    except Exception:  # noqa: BLE001 - unknown
        z = None
    good = lambda v: v is not None and math.isfinite(v) and v > 0  # noqa: E731
    return (flow if good(flow) else None), (z if good(z) else None)


def keys_of(component: str, boiling: Mapping[str, float]) -> tuple[str, str]:
    """The light key (the product component) and the heavy key: the component that boils
    next above it."""
    tb = boiling[component]
    heavier = sorted((t, c) for c, t in boiling.items() if t > tb)
    if not heavier:
        raise LoopStop(
            "no_heavy_key",
            f"no component boils above {component}: the start pair has no heavy key",
        )
    return component, heavier[0][1]


def start_proposals(
    case: CaseObjects,
    *,
    flow: float,
    z: float,
    x_distillate: float,
    alpha: float,
    case_basis: Any,
) -> tuple[list[Proposal], dict[str, Any]]:
    pair = start_pair(flow, z, x_distillate, alpha=alpha, case_basis=case_basis)
    column, label = case.column, case.column_label
    proposals = [
        Proposal(
            "column_specification",
            f"{column}/{case.spec_names['reflux_ratio']}",
            "GoalValue",
            "put",
            float(pair["reflux_ratio"]),
            "",
            "rule",
            str(pair["rules"]["reflux_ratio"]),
            f"{label}:start_reflux_ratio",
        ),
        Proposal(
            "column_specification",
            f"{column}/{case.spec_names['distillate_rate']}",
            "Goal.SetValue",
            "call",
            float(pair["distillate_kgmole_h"]),
            "kgmole/h",
            "rule",
            str(pair["rules"]["distillate_rate"]),
            f"{label}:start_distillate_rate",
        ),
    ]
    return proposals, pair


# -- the base -----------------------------------------------------------------------------------


def snapshot_for(
    lookup: Callable[[str, str], Any],
    case: CaseObjects,
    order: Sequence[str],
    *,
    energy: Sequence[str],
    trays: Any,
    reflux_ratio: float | None,
) -> dict[str, Any]:
    """``base_snapshot.json`` in the shape of the probe-16 record's ``snapshot``."""
    streams = sorted({s for u in case.plan.units for s in (*u.feeds, *u.products)})
    reads = read_streams(lookup, streams)
    out: dict[str, Any] = {"streams": {}, "duties_kW": {}, "column": {}}
    for name in streams:
        r = reads[name]
        try:
            x = [float(v) for v in lookup("stream", name).ComponentMolarFractionValue]
        except Exception:  # noqa: BLE001 - unknown fractions
            x = []
        flow = r.get("MolarFlow")
        out["streams"][name] = {
            "T_C": r.get("Temperature"),
            "P_kPa": r.get("Pressure"),
            "F_kgmole_h": flow,
            "flows_kgmole_h": {
                c: flow * f for c, f in zip(order, x) if flow is not None
            },
        }
    for name in energy:
        try:
            out["duties_kW"][name] = float(
                lookup("energy_stream", name).HeatFlow.GetValue("kW")
            )
        except Exception:  # noqa: BLE001 - unknown duty
            out["duties_kW"][name] = None
    out["column"] = {"trays": trays, "reflux_ratio": reflux_ratio}
    return out


def _dump(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, indent=2, default=str) + "\n", encoding="utf-8", newline="\n"
    )


def default_dry_run(base: Path, settings: Path, run_folder: Path) -> dict[str, Any]:
    """``run_search --dry-run`` on the new base folder (A-S1's launcher, at merge 1)."""
    try:
        import importlib.util

        if importlib.util.find_spec("sketch2sim.optim.run_search") is None:
            return {
                "ran": False,
                "why": "run_search is not on this branch before merge 1",
            }
    except (ImportError, ValueError):
        return {"ran": False, "why": "run_search cannot be found"}
    command = [
        sys.executable,
        "-m",
        "sketch2sim.optim.run_search",
        "--base",
        str(base),
        "--workbook",
        str(settings),
        "--run-folder",
        str(run_folder),
        "--arm",
        "engine",
        "--seed",
        "1",
        "--deadline-min",
        "10",
        "--dry-run",
    ]
    try:
        done = subprocess.run(command, capture_output=True, text=True, timeout=600)
    except (OSError, subprocess.SubprocessError) as error:
        return {
            "ran": False,
            "command": command,
            "why": f"{type(error).__name__}: {error}",
        }
    return {
        "ran": True,
        "command": command,
        "returncode": done.returncode,
        "stdout": done.stdout[-4000:],
        "stderr": done.stderr[-4000:],
    }


# -- the stage ----------------------------------------------------------------------------------


def run_loop_stage(
    folder: Any,
    sheet: AnswerSheet,
    log: Callable[[str, dict], None],
    *,
    run_id: str,
    deps: LoopDeps,
    watchdog: Any,
    on_left: Callable[[Mapping[str, Any], str], None],
) -> str:
    """The stage (see the module's text). Returns ``ok``, ``named_stop``, ``unsolved``,
    ``not_accepted``, ``start_refused``, ``session``, ``error`` or ``hysys_left``."""
    watchdog.stage = "loop"
    out = Path(folder.path) / "loop" / run_id
    out.mkdir(parents=True, exist_ok=True)
    try:
        record_path, record = find_d0_record(folder)
        build = d0_driver.read_fork_build(
            Path(folder.fork_output_dir) / d0_driver.SCRIPT_NAME
        )
        view_path = Path(folder.fork_log_dir) / "step7_unit_view.json"
        view = (
            json.loads(view_path.read_text(encoding="utf-8"))
            if view_path.is_file()
            else None
        )
        case = case_from_d0(record, build, sheet, unit_view=view)
        if case.column is None:
            raise LoopStop("no_column", "D0's record holds no column for the spec loop")
        defaults = load_defaults()
        registry = load_registry()
        instances = [
            i
            for i in instances_for(
                case.units,
                case.feeds,
                partial_condenser=case.partial,
                spec_names=case.spec_names,
            )
            if i.slot.name not in LOOP_OWNED
        ]
        dp = defaults["CONDENSER-DP"]
        mapped = answers_by_slot(
            case,
            sheet,
            build,
            slot_ids={i.id for i in instances},
            condenser_drop=(dp.id, float(dp.value or 0.0)),
        )
        _dump(
            out / "slots.json",
            {
                "d0_record": str(record_path),
                "slots": sorted(i.id for i in instances),
                **mapped.record(),
            },
        )
        log(
            "slots",
            {
                "slots": len(instances),
                "answered": len(mapped.by_slot),
                "unmapped": [u["id"] for u in mapped.unmapped],
            },
        )
        dropped, kept = fork_build_writes(build.writes)
        if dropped:
            write_dropped(
                Path(folder.path),
                [
                    {
                        "place": d["place"],
                        "class": d["class"],
                        "unit": d["unit"],
                        "origin": "fork_build",
                        "line": d["line"],
                    }
                    for d in dropped
                ],
            )
        log("fork_build_writes", {"dropped": len(dropped), "kept": len(kept)})
        product = sheet.product
        component = str(product["component"])
        purity = float(product["purity"]["value"])
        product_key = d0_driver.match_stream(build, str(product["stream"]))
        product_stream = build.streams.get(product_key or "", None)
        if product_stream is None:
            raise LoopStop(
                "product_stream",
                f"the product stream {product['stream']!r} is not a stream of the build",
            )
        case_basis = deps.case_basis
        if case_basis is None:
            try:
                from .. import case_basis as case_basis  # noqa: PLC0415 - merge 1
            except ImportError:
                raise LoopStop(
                    "case_basis_missing",
                    "case_basis.py arrives at merge 1; the start pair needs it",
                ) from None
        if deps.properties is None:
            raise LoopStop(
                "properties_unverified",
                "the boiling points and molecular weights are read from HYSYS only through"
                " members a probe has verified (probe 20, part (e)); none is wired yet",
                [
                    {
                        "id": "q_properties",
                        "about": "component properties",
                        "asked": "run probe 20 and add its registry entries; then wire the read",
                    }
                ],
            )
    except LoopStop as stop:
        path = d0_driver.write_questions(
            Path(folder.path), stop, run_id=run_id, stage="loop"
        )
        log(
            "named_stop",
            {"stop": stop.code, "message": str(stop), "questions": str(path)},
        )
        return "named_stop"

    work = out / "work.hsc"
    source = completed_case(folder, record)
    shutil.copy2(source, work)
    log("work_copy", {"from": str(source), "to": str(work)})
    session = deps.session_factory(log)
    watchdog.session = session
    try:
        watchdog.starting = True
        try:
            session.start()
        except StartRefused as error:
            log("start_refused", {"reason": str(error)})
            return "start_refused"
        finally:
            watchdog.starting = False
        with session.deadline(OPEN_S):
            session.open(work)
        column_energy = {name: case.column for name in COLUMN_ENERGY_NAMES}
        lookup = make_lookup(session, column_energy_streams=column_energy)
        trays = (record.get("columns") or {}).get(case.column_label, {}).get("trays")
        release_s = release_deadline_s(int(trays or 0), defaults)
        door = Door(
            session,
            lookup,
            out,
            registry=registry,
            defaults=defaults,
            log=log,
            book="closed",
            release_deadline_s=release_s,
        )
        _, every = prepare_column(
            session,
            lookup,
            case,
            cap=column_cap(defaults),
            switch_off=sorted({d["spec"] for d in dropped if d["spec"]}),
            reset=bool(dropped),
            release_s=release_s,
            log=log,
            door=door,
        )
        if deps.run_agent is not None:
            image_b64 = base64.b64encode(Path(deps.image).read_bytes()).decode("ascii")
            first = fill(
                run_agent=deps.run_agent,
                ctx=deps.agent_ctx,
                run_folder=Path(folder.path),
                image_b64=image_b64,
                instances=instances,
                sheet=sheet,
                answers_by_slot=mapped.by_slot,
                registry=registry,
                defaults=defaults,
                composition_order=case.component_order,
                log=log,
                extra_answers=mapped.derived,
            )
        else:
            first = fallback_fill(
                instances,
                mapped.by_slot,
                defaults,
                composition_order=case.component_order,
            )
            log(
                "fill",
                {"source": "fallback", "agents": "off", "questions": first.questions},
            )
        pre = [p for p in first.proposals if p.object_kind != "column_specification"]
        door.write(
            [
                DoorItem(p, slot_for(p.object_kind, p.member, p.access, p.slot))
                for p in pre
            ],
            part="round0",
            round_=0,
            by="builder" if first.source == "llm" else "fallback",
            call_id=first.call_id,
        )
        feed = case.plan.unit(case.column).feeds
        flow, z = (
            read_feed(lookup, feed[0], component, case.component_order)
            if feed
            else (None, None)
        )
        log(
            "column_feed",
            {"stream": feed[0] if feed else None, "flow_kgmole_h": flow, "z": z},
        )
        if flow is None or z is None:
            report = read_status(lookup, case.plan)
            raise LoopStop(
                "column_feed_unknown",
                "the column feed is not solved after the pre-round",
                [
                    {
                        "id": "q_column_feed",
                        "about": case.column_label,
                        "asked": "what leaves the upstream units unsolved",
                        "unsolved": report.record(),
                    }
                ],
            )
        props = deps.properties(session, case.component_order)
        boiling = {c: float(props[c]["tb_C"]) for c in case.component_order}
        light, heavy = keys_of(component, boiling)
        top = next(
            (
                float(p.value)
                for p in first.proposals
                if p.slot == f"{case.column_label}:top_pressure"
            ),
            None,
        )
        if top is None:
            raise LoopStop("no_top_pressure", "the column's top pressure is not filled")
        alpha = case_basis.alpha_from_boiling_points(
            boiling[light], boiling[heavy], top
        )
        starts, pair = start_proposals(
            case,
            flow=flow,
            z=z,
            x_distillate=purity,
            alpha=alpha,
            case_basis=case_basis,
        )
        problems = [
            f"{p.slot}: {problem}"
            for p in starts
            for problem in check_proposal(
                p, registry, slot("distillation", p.slot.split(":")[1]), defaults
            )
        ]
        if problems:
            raise LoopStop("start_pair", "; ".join(problems))
        _dump(
            out / "start_pair.json",
            {
                "feed": feed[0],
                "flow_kgmole_h": flow,
                "z_light": z,
                "x_distillate": purity,
                "keys": [light, heavy],
                "boiling_points_C": {light: boiling[light], heavy: boiling[heavy]},
                "top_kPa": top,
                "alpha": alpha,
                **pair,
            },
        )
        filler = StageFiller(
            FillResult(
                [*first.proposals, *starts],
                list(first.questions),
                first.source,
                first.call_id,
            ),
            deps.chooser or PlainChooser(),
        )
        keep = [CONDENSER_TEMPERATURE] if case.partial else []
        result: SpecLoopResult = run_spec_loop(
            session,
            case_path=work,
            plan=case.plan,
            answers=mapped.by_slot,
            filler=filler,
            registry=registry,
            out_dir=out,
            release_deadline_s=release_s,
            wall_deadline_s=max(60.0, watchdog.remaining() - END_RESERVE_S),
            log=log,
            spec_names=case.spec_names,
            keep_specs=keep,
            start_pair=START_PAIR,
            final_pair=FINAL_PAIR,
            every={case.column: every},
            door=door,
        )
        _dump(out / "loop_result.json", result.record())
        if not result.accepted:
            log("loop_unsolved", {"stop_reason": result.stop_reason})
            return "unsolved"
        from ..gate import Column, GateInputs, Pin, Product

        weights, weight_sources = molecular_weights_for(
            case.component_order,
            read=lambda c: props[c].get("mw"),
            read_source=str(next(iter(props.values())).get("source", "")),
        )
        column_unit = case.plan.unit(case.column)
        energy = [u.energy for u in case.units if u.energy]
        gate_inputs = GateInputs(
            columns=[
                Column(
                    name=case.column,
                    feeds=list(column_unit.feeds),
                    products=list(column_unit.products),
                )
            ],
            feeds=list(case.plan.feeds),
            products=list(case.plan.products),
            energy_streams=energy,
            product=Product(stream=product_stream, component=component),
            pin=Pin(stream=product_stream, component=component, value=purity),
            component_order=list(case.component_order),
            molecular_weights=weights,
        )
        verdict = accept(
            session,
            plan=case.plan,
            gate_inputs=gate_inputs,
            product={
                "stream": product_stream,
                "component": component,
                "purity": purity,
            },
            proposals=result.proposals,
            kept_ids=set(first.kept_ids),
            out_dir=out,
            run_gate=deps.run_gate,
        )
        _dump(out / "accept.json", verdict.record())
        if not verdict.accepted:
            log("not_accepted", verdict.record())
            return "not_accepted"
        lookup = make_lookup(session, column_energy_streams=column_energy)
        snapshot = snapshot_for(
            lookup,
            case,
            case.component_order,
            energy=[*energy, *COLUMN_ENERGY_NAMES],
            trays=trays,
            reflux_ratio=float(pair["reflux_ratio"]),
        )
        _dump(Path(folder.path) / "loop" / "base_snapshot.json", snapshot)
        _dump(out / "base_snapshot.json", snapshot)
        log("snapshot", {"streams": len(snapshot["streams"])})
        base = export(
            folder,
            out,
            deps,
            case=case,
            record_path=record_path,
            gate_inputs=gate_inputs,
            accepted_case=verdict.accepted_case,
            gate_record=out / "gate_record.json",
            product_stream=product_stream,
            product_key=product_key,
            component=component,
            weights=weights,
            weight_sources=weight_sources,
            snapshot=snapshot,
            trays=trays,
            run_id=run_id,
            log=log,
        )
        if base is None:
            return "named_stop"
        dry = (deps.dry_run or default_dry_run)(
            base, Path(deps.settings), Path(folder.path) / "dry_run"
        )
        _dump(out / "dry_run.json", dict(dry))
        log(
            "dry_run",
            {k: v for k, v in dict(dry).items() if k in ("ran", "returncode", "why")},
        )
        return "ok"
    except LoopStop as stop:
        path = d0_driver.write_questions(
            Path(folder.path), stop, run_id=run_id, stage="loop"
        )
        log(
            "named_stop",
            {"stop": stop.code, "message": str(stop), "questions": str(path)},
        )
        return "named_stop"
    except SessionError as error:
        log("loop_session_error", {"class": type(error).__name__, "error": str(error)})
        return "session"
    finally:
        try:
            session.quit()
        except Exception as error:  # noqa: BLE001 - outranks the stage's outcome
            log("quit_failed", {"class": type(error).__name__, "error": str(error)})
            on_left(
                {
                    "by": "quit",
                    "pid": getattr(session, "own_pid", None),
                    "started": getattr(session, "own_started", None),
                    "error": f"{type(error).__name__}: {error}",
                },
                "the session's quit failed and its HYSYS may run: see hysys_left.json",
            )


def export(
    folder: Any,
    out: Path,
    deps: LoopDeps,
    *,
    case: CaseObjects,
    record_path: Path,
    gate_inputs: Any,
    accepted_case: Path,
    gate_record: Path,
    product_stream: str,
    product_key: str | None,
    component: str,
    weights: Mapping[str, float],
    weight_sources: Mapping[str, str],
    snapshot: Mapping[str, Any],
    trays: Any,
    run_id: str,
    log: Callable[[str, dict], None],
) -> Path | None:
    """The plain base folder through A-S1's ``plain_base`` (a named stop before merge 1)."""
    plain_base = deps.plain_base
    if plain_base is None:
        try:
            from .. import plain_base as plain_base  # noqa: PLC0415 - merge 1
        except ImportError:
            stop = LoopStop(
                "plain_base_missing",
                "the export waits for A-S1's plain_base.py (merge 1); the accepted case is"
                f" {accepted_case}",
            )
            d0_driver.write_questions(
                Path(folder.path), stop, run_id=run_id, stage="loop"
            )
            log("named_stop", {"stop": stop.code, "message": str(stop)})
            return None
    from ..settings import loader

    utilities, dT_min = d0_driver.utilities_from_workbook(
        loader.read_workbook(deps.settings)
    )
    arguments = {}
    driver_records = sorted(Path(folder.path).glob("d0_driver_*.json"))
    if driver_records:
        arguments = json.loads(driver_records[-1].read_text(encoding="utf-8"))
    units: dict[str, dict[str, Any]] = {}
    for unit in case.units:
        entry: dict[str, Any] = {"type": unit.hysys_type}
        given = (arguments.get("energy_streams") or {}).get(unit.label)
        if unit.energy and given:
            entry["energy_stream"] = {
                "hysys_name": unit.energy,
                "utility": given["utility"],
            }
        if unit.name == case.column:
            streams = snapshot["streams"]
            tops = [s for s in unit.products if s in streams]
            bottoms_t = max(
                (streams[s]["T_C"] for s in tops if streams[s]["T_C"] is not None),
                default=None,
            )
            condenser_t = min(
                (streams[s]["T_C"] for s in tops if streams[s]["T_C"] is not None),
                default=None,
            )
            reboiler, why_r = d0_driver.utility_for(
                "heating", bottoms_t, utilities, dT_min
            )
            condenser, why_c = d0_driver.utility_for(
                "cooling", condenser_t, utilities, dT_min
            )
            entry["energy_streams"] = {
                "condenser": {
                    "hysys_name": COLUMN_ENERGY_NAMES[0],
                    "utility": condenser,
                    "rule": why_c,
                },
                "reboiler": {
                    "hysys_name": COLUMN_ENERGY_NAMES[1],
                    "utility": reboiler,
                    "rule": why_r,
                },
            }
            entry["stages"] = {"value": trays}
        units[unit.label] = entry
    streams_out: dict[str, dict[str, Any]] = {}
    for stream, label in case.feeds.items():
        s = snapshot["streams"].get(stream) or {}
        flow = s.get("F_kgmole_h")
        flows = s.get("flows_kgmole_h") or {}
        streams_out[label] = {
            "hysys_name": stream,
            "molar_flow": {"value": flow, "unit": "kgmole/h"},
            "composition": {
                c: (flows.get(c, 0.0) / flow if flow else 0.0)
                for c in case.component_order
            },
        }
    product_id = product_key or product_stream
    streams_out[product_id] = {"hysys_name": product_stream}
    manifest = manifest_for(units=units, streams=streams_out)
    defaults = load_defaults()
    physical = physical_for(
        case.plan,
        feed_materials={label: f"feed_{label}" for label in case.feeds.values()},
        caps=(column_cap(defaults), column_cap(defaults, final=True)),
        sources={
            "molecular_weights": "; ".join(
                f"{k}: {v}" for k, v in weight_sources.items()
            )
        },
    )
    lookup = lookup_for(
        case.plan,
        energy_streams=[u.energy for u in case.units if u.energy],
        column_energy_streams=list(COLUMN_ENERGY_NAMES),
    )
    base = export_base(
        Path(folder.path),
        plain_base=plain_base,
        base_hsc=accepted_case,
        gate_inputs=gate_inputs.model_dump()
        if hasattr(gate_inputs, "model_dump")
        else gate_inputs,
        lookup=lookup,
        physical=physical,
        manifest=manifest,
        d0_record=record_path,
        gate_record=gate_record,
        case_name=deps.case_name,
        kind="development",
        image=Path(deps.image),
        product={
            "stream_id": product_id,
            "stream": product_stream,
            "component": component,
        },
        producer={"stage": "spec_loop", "run_id": run_id, "code_commit": deps.commit},
        notes=[f"loop run {run_id}"],
        fork_root=deps.fork_root,
    )
    log("export", {"base": str(base)})
    return base
