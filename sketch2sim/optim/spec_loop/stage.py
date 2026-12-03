"""The command's stage ``loop``: from D0's completed case to ``built.hsc`` and the export parts.

Brief B-S1, steps 7, 8 and 10, with amendment 4, items 4, 7 and 10. In order:

1. The inputs: D0's newest record whose completed case exists, the fork's build and its
   IR, the case (:mod:`.case`), the slots the filler fills (without those this stage
   owns: :data:`LOOP_OWNED`) and the answers by slot, kept in ``slots.json`` (a gauge
   pressure made absolute by ``case_basis.to_kpa_abs``, else listed with why). Checked
   before HYSYS, each a named stop: ``case_basis``, the component read, the workbook's
   utilities (review 3, should-fix 6).
2. The build's own writes (amendment 4, item 7), classed by code: one of a dropped class
   goes to ``dropped_drawing_values.json`` with origin ``fork_build`` (its place, class
   and unit, never its value). A column specification among them is switched off with
   the others below; one on a stream variable is erased through the door once the case
   is open; any other is a named stop before HYSYS (review 3, should-fix 8 (b)).
3. A copy of D0's completed case, ``loop/<run_id>/work.hsc``, opened in a session; the
   boiling points and molecular weights read (``properties``, through members a probe
   has verified; a missing one is a named stop), and a feed given in mass units
   converted to kmol/h and mole fractions with them (``case_basis.mass_to_molar_feed``).
4. The column, with the solver free: a total condenser's type (``CondenserType``, never
   under the hold), the start cap from ``defaults.csv``, a partial condenser's
   temperature specification created when it is missing (as D1 does: ``Specifications.
   Add`` with ``clmtempspec``, bound to the condenser's stage); then, under one hold,
   every specification off, so that no goal of the fork's build or of D0 acts during
   the pre-round (review 3, should-fix 8 (c)).
5. The fill (the reader and A1 when a ``run_agent`` is given; else the fallback from the
   answers and ``defaults.csv``). A D0 record with a Recycle (the long order) or a
   plug-flow bed (the reaction part) is a named stop before HYSYS: neither is wired
   into the stage yet (:func:`stop_on_other_order`); so is a unit of a type the chain
   does not build (``no_template``, REVIEW_C's R26). So is a product that does not
   leave the column at the top (:func:`overhead_draw`, ``product_not_overhead``): the
   start rule below holds for a product at the top only. The working case as opened is
   the checkpoint ``d0``.
6. The parts of ``STRUCTURE.md`` 6.1, short order, on :class:`.free_rounds.FreeRounds`:
   ``round0`` writes every filled value but the column's specifications under one hold
   and one release, so that the column feed is solved (its pass test: each of its
   slots has a write since the last reset and its latest write reads ok,
   :class:`.free_rounds.WriteTally`); ``column`` reads the
   feed's flow and mole fractions for the start pair (``templates.start_pair``: D = F z
   / x_D, with z the light key's fraction, the reflux ratio from
   ``case_basis.default_reflux`` on ``case_basis.alpha_from_boiling_points``; the
   heavy key is the component that boils next above the light key among the components
   present in the column's feed, R35 (:func:`keys_of`); an error of
   ``case_basis`` is a named stop) and runs the column step (:func:`.column_step.run`:
   the column reset through the door, the start pair, then the final pair, purity with
   the reflux ratio, once the start pair has solved), passed when
   :func:`.column_step.column_state` reads it converged with the final pair active;
   ``open_loop`` has no action and passes when the status reads solved. A part that
   fails gets the builder's free rounds (6.3; the drawing goes with them only with
   ``--drawing-to-builder``), or the fixed menu (6.5: the agents off, ``--free-rounds
   off``, or three refused tries): reset to the last checkpoint and run again, the cap
   raised once (the column part: its step again at ``COLUMN-CAP-MAX``), stop. A passed
   part saves ``checkpoints/<part>.hsc``; a limit of 6.4 (the wall deadline less the end
   reserve, 40 calls, a release past its own deadline) ends the build unsolved.
7. When the build has solved: the export parts in ``loop/<run_id>/export/``
   (``gate_inputs.json``, ``lookup.json``, ``physical.json``, ``spec_manifest.json`` and
   ``base_reads.json``: ``STRUCTURE.md`` 4.6, the forms of ``BASE_FOLDER.md``), read from
   the open case, with every value the door wrote; then ``built.hsc`` saved with the
   solver free and hashed after ``Close``. ``loop_result.json`` ends the stage, solved
   or not, with the fields of 4.6 (``rounds.jsonl`` and ``steps/<n>_<step>.json`` hold
   the rounds). Acceptance, the base folder and the dry run are later stages (A-S1);
   ``accept.accept`` stays a bench check off the chain's path.

The stage returns an outcome word that the command maps to its exit code.
"""

from __future__ import annotations

import base64
import hashlib
import json
import math
import re
import shutil
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from ..hysys import SessionError, SessionTimeout, StartRefused
from ..hysys.com_facts import load_registry
from . import column_step, d0_driver
from .accept import (
    MissingMolecularWeight,
    base_reads_key,
    lookup_for,
    manifest_for,
    molecular_weights_for,
    physical_for,
    read_streams,
)
from .answers import AnswerSheet
from .case import CONDENSER_TEMPERATURE, CaseObjects, answers_by_slot, case_from_d0
from .free_rounds import (
    FreeRounds,
    Part,
    Slots,
    WriteTally,
    pass_column,
    pass_open_loop,
)
from .loop import (
    RepairAction,
    active_specs,
    every_spec,
    switch_pair,
    wanted_specs,
)
from .proposals import Proposal
from .status import UnsolvedReport, make_lookup, read_status
from .templates import (
    TEMPLATES,
    column_cap,
    load_defaults,
    release_deadline_s,
    slot_for,
    start_pair,
)
from .values_agent import (
    SPEC_CLASSES,
    answer_entries,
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
"""The energy streams of the condenser and the reboiler of the fork's distillation
template."""
OPEN_S = 120.0
COLUMN_S = 120.0
EXPORT_MEASURED_S = 0.311
"""What runs after the save of ``built.hsc`` with no deadline of its own, as measured in
B-S1's task 7 (``B-S1.md``, section "Budgets and caps"): 0.311 s from the event
``save_as`` (t 107.597 s) to the event ``built`` (t 107.908 s) of loop run
20261202T234216Z-9b8344 in ``runs/new_p5_20261202T2313Z/spec_loop_log.jsonl`` (machine
B). The span holds the lookup, the export parts, the done read, the close and the hash of
``built.hsc``; the close is counted again under its own deadline, on the safe side."""
END_RESERVE_S = 480.0
"""Kept from the wall deadline after the loop (amendment 22, 22.4, item 5): at least the
deadlines it covers plus :data:`EXPORT_MEASURED_S`. They are the save of ``built.hsc``
and the close, each under :data:`OPEN_S` (120 s), and a worst quit of the session (210 s:
``Quit`` up to ``quit_wait_s``, 90 s, then up to 90 s more for the process to leave, then a
kill and ``kill_wait_s``, 30 s); 450.311 s in all. The 29.7 s above that are for the
process table's commands inside the quit (up to 60 s each) and a larger flowsheet's
export."""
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
    run_agent: Callable[..., Any] | None = None
    agent_ctx: Any = None
    case_basis: Any = None
    properties: (
        Callable[[Any, Sequence[str]], Mapping[str, Mapping[str, Any]]] | None
    ) = None
    reactions: Path | None = None
    """The user sheet's ``reactions.json`` (``--reactions``), for the reaction step."""
    free_rounds: str = "on"
    """``--free-rounds``: ``"on"``, the builder's free rounds when a part fails its pass
    test (with ``run_agent``); ``"off"``, the fixed menu (``STRUCTURE.md`` 6.5)."""
    book: str = "closed"
    """``"open"`` in an open-book run (``--drawing-to-builder`` or ``--web``; section 9)."""
    drawing_to_builder: bool = False
    """``--drawing-to-builder``: the builder's calls carry the drawing (open book)."""
    builder_try_s: float | None = None
    """The free rounds' try length (s), when given (``__main__.agent_seam`` gives the
    harness pin's with ``--agents on``). None: the stage asks :func:`builder_try_s` when
    the agents are on (R39; :func:`loop_try_s`)."""


@dataclass
class PlainChooser:
    """The repair chooser of a run without A-S3: reset and run, then raise the cap once,
    then stop. Its order is the fixed menu of the parts (``STRUCTURE.md`` 6.5): the
    stage gives it to :class:`.free_rounds.FreeRounds` as ``fixed_order``."""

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


def _d0_folded(record: Mapping[str, Any]) -> bool:
    """Whether D0 ran on a folded copy: its record's case lies in a fold folder of
    ``fork/outputs`` (amendment 20, 20.2.2, point 7)."""
    case_path = (record.get("inputs") or {}).get("case_path")
    if not isinstance(case_path, str):
        return False
    return Path(case_path).parent.name.startswith(d0_driver.FOLD_PREFIX)


def fork_record(
    folder: Any, record: Mapping[str, Any], sheet: AnswerSheet
) -> tuple[d0_driver.ForkBuild, dict[str, Any] | None]:
    """The fork's build and step 7 as stage ``d0`` gave them to D0 (amendment 20, 20.2.2,
    point 9): read through ``d0_driver.fork_fold``, the function stage ``d0`` reads it
    through, so that the case, the slots and the product's stream agree with D0's record.
    D0's record must name the same fold: its case in a fold folder exactly when the fold
    folds something, and then the folded step 7's and step 9's SHA-256 in its
    ``inputs.hashes``; else the named stop ``fold_disagrees``. A return that the fold does
    not take is its named stop, as in stage ``d0``. Without the fork's step 9 (a run folder
    with step 7 only), step 7 is read as it is, and only a D0 record without a fold is
    taken."""
    from ..completion_run import IR_FILES
    from . import reflux_fold

    build = d0_driver.read_fork_build(
        Path(folder.fork_output_dir) / d0_driver.SCRIPT_NAME
    )
    view_path, topology_path = (Path(folder.fork_log_dir) / n for n in IR_FILES)
    folded_in_d0 = _d0_folded(record)

    def disagrees(why: str) -> LoopStop:
        return LoopStop(
            "fold_disagrees",
            f"the fork's record, read through the fold, does not agree with D0's record: {why}",
            [
                {
                    "id": "q_fold",
                    "about": "fold",
                    "asked": "a D0 run on the fork's record as stage d0 folds it",
                    "why": why,
                    "d0_case": (record.get("inputs") or {}).get("case_path"),
                }
            ],
        )

    if not (view_path.is_file() and topology_path.is_file()):
        if folded_in_d0:
            raise disagrees(
                "D0 ran on a folded case, and the fork's step 7 or step 9 is missing"
            )
        view = (
            json.loads(view_path.read_text(encoding="utf-8"))
            if view_path.is_file()
            else None
        )
        return build, view
    view = json.loads(view_path.read_text(encoding="utf-8"))
    topology = json.loads(topology_path.read_text(encoding="utf-8"))
    fold = d0_driver.fork_fold(build, sheet, view, topology)
    if fold.folds and not folded_in_d0:
        raise disagrees("the fold folds a return, and D0 ran on the fork's own case")
    if folded_in_d0 and not fold.folds:
        raise disagrees("D0 ran on a folded case, and the fold folds nothing")
    if fold.folds:
        hashes = (record.get("inputs") or {}).get("hashes") or {}
        for key, data in (("unit_view", fold.unit_view), ("topology", fold.topology)):
            digest = hashlib.sha256(reflux_fold.dump_json(data)).hexdigest()
            if hashes.get(key) != digest:
                raise disagrees(
                    f"D0's {key} is not the folded file's (SHA-256 {hashes.get(key)!r},"
                    f" the fold gives {digest!r})"
                )
    return fold.build, fold.unit_view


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
_ERASABLE = re.compile(
    r"\b(MaterialStreams|EnergyStreams)\.Item\(\s*['\"]([^'\"]+)['\"]\s*\)"
    r"\.(\w+)\.(?:SetValue\s*\(|Value\s*=)"
)
_STREAM_WORDS = {"MaterialStreams": "stream", "EnergyStreams": "energy_stream"}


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
            "target": None,
        }
    member = str(write.get("member", ""))
    text = f"{code} {member}"
    named = _ERASABLE.search(code)
    target = (
        {
            "word": _STREAM_WORDS[named.group(1)],
            "name": named.group(2),
            "variable": named.group(3),
        }
        if named
        else None
    )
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
        "target": target,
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


class HarnessMissing(RuntimeError):
    """The agents are on and B-S2's harness (``agents._harness``) cannot be imported, so
    the builder's try length has no pin to come from (R39). It is the command's error
    exit, before HYSYS starts: the try length is never 0 with the agents on (the
    advising session's ruling of 2 Dec, about 23:59 UTC: 0.0 in no tree)."""


def builder_try_s() -> float:
    """The longest one try of the builder's call may take: the harness pin's
    ``deadline_s`` for ``builder`` (B-S2's ``agents._harness``, on the int-gen builds),
    so that no free round starts that would run into the end reserve (review T9-r,
    finding 6). :class:`HarnessMissing` where the harness cannot be imported (R39)."""
    try:
        from ..agents._harness import pin_entry_for
    except ImportError as error:
        raise HarnessMissing(
            "the agents are on and B-S2's harness (sketch2sim.optim.agents._harness)"
            f" cannot be imported, so the builder's try length has no pin: {error}"
        ) from error
    return float(pin_entry_for("builder").deadline_s)


def loop_try_s(deps: LoopDeps) -> float:
    """The free rounds' try length (R39): 0 with the agents off, and the harness is not
    read; else the deps' ``builder_try_s`` when given; else :func:`builder_try_s`, which
    raises :class:`HarnessMissing` where the harness cannot be imported."""
    if deps.run_agent is None:
        return 0.0
    if deps.builder_try_s is not None:
        return float(deps.builder_try_s)
    return builder_try_s()


def prepare_column(
    session: Any,
    lookup: Callable[[str, str], Any],
    case: CaseObjects,
    *,
    cap: int,
    switch_off: Sequence[str],
    release_s: float,
    log: Callable[[str, dict], None],
    door: Door,
    pair: tuple[str, str] = START_PAIR,
    part: str = "column",
    round_: int = 0,
    by: str = "rule",
    call_id: str | None = None,
) -> tuple[list[Proposal], tuple[str, ...]]:
    """The column before the pre-round (see the module's text, item 4); returns the
    switch proposals written and every specification of the column. Every name of
    ``Specifications.Names`` (the template's other specifications among them: review 3,
    blocker 1) is switched off, so that no goal of the fork's build or of D0 acts
    during the pre-round (review 3, should-fix 8 (c)); ``ActiveSpecifications.Names`` is
    read back and must be empty. :func:`start_column` switches the start pair on after
    the pre-round."""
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
    prepared = door.write(
        [
            DoorItem(p, slot_for(p.object_kind, p.member, p.access, p.slot))
            for p in free
        ],
        part=part,
        round_=round_,
        by=by,
        call_id=call_id,
        held=False,
    )
    stop_on_failed(prepared, "column_prepare", "the column's cap or condenser type")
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
            part=part,
            round_=round_,
            by=by,
            call_id=call_id,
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
                    # the stage is written as an object and named by its name; the
                    # door reads it back through SpecifiedStage (verified) after the
                    # block (amendment 12, 12.2, item 1)
                    "value": "Condenser",
                    "read": lambda: str(spec.SpecifiedStage.name),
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
    wanted = wanted_specs(pair, case.spec_names, keep)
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
    offs = [
        Proposal(
            "column_specification",
            f"{column}/{name}",
            "IsActive",
            "put",
            False,
            "",
            "repair",
            "pre-round: every specification off",
            "switch",
        )
        for name in sorted(set(every) | set(case.spec_names.values()) | set(keep))
    ]
    result = door.write(
        [DoorItem(p) for p in offs], part=part, round_=round_, by=by, call_id=call_id
    )
    if result.failed or result.refused:
        raise LoopStop(
            "spec_off_switch",
            "the column's specifications could not be switched off: "
            + "; ".join(
                [
                    f"{x['object_name']}: {x['error'] or 'read back differs'}"
                    for x in result.failed
                ]
                + [f"{i.proposal.object_name}: {p}" for i, p in result.refused]
            ),
        )
    back = set(active_specs(lookup, column))
    log("active_specs", {"column": column, "read": sorted(back), "wanted": []})
    if back:
        raise LoopStop(
            "spec_switch_mismatch",
            f"after the switch the active specifications of {column!r} are"
            f" {sorted(back)}, not none",
        )
    return offs, every


def stop_on_failed(result: Any, code: str, what: str) -> None:
    """A named stop when a write of the door failed (raised or read back different) or
    was refused (review 4, item 3): the run never goes on past a value that did not
    land."""
    if not (result.failed or result.refused):
        return
    raise LoopStop(
        code,
        f"{what}: {len(result.failed)} write(s) failed and {len(result.refused)} were"
        " refused",
        [
            {
                "id": f"q_{code}_{x['seq']}",
                "about": f"{x['object_name']} {x['member']}",
                "asked": "why the write did not land",
                "error": x.get("error"),
                "read_back_ok": x.get("read_back_ok"),
            }
            for x in result.failed
        ]
        + [
            {
                "id": f"q_{code}_refused_{n}",
                "about": f"{i.proposal.object_name} {i.proposal.member}",
                "asked": "a value that passes its checks",
                "problems": list(problems),
            }
            for n, (i, problems) in enumerate(result.refused, start=1)
        ],
    )


def _gate_inputs(model: Any, **fields: Any) -> Any:
    """The gate inputs' model, its validation error a named stop (review 4, item 4)."""
    try:
        return model(**fields)
    except ValueError as error:
        raise LoopStop(
            "gate_inputs_invalid", f"the gate inputs do not validate: {error}"
        ) from error


def start_column(
    session: Any,
    lookup: Callable[[str, str], Any],
    case: CaseObjects,
    *,
    starts: Sequence[Proposal],
    every: Sequence[str],
    door: Door,
    log: Callable[[str, dict], None],
    pair: tuple[str, str] = START_PAIR,
    reset: bool = True,
    part: str = "column",
    round_: int = 0,
    by: str = "rule",
    call_id: str | None = None,
) -> list[Proposal]:
    """The column after the pre-round (review 3, should-fix 8 (c)): reset through the
    door's block (``column_flowsheet.Reset``), then, under one hold, the start pair (and a
    partial condenser's temperature) switched on with the start goals and every other
    specification off; ``ActiveSpecifications.Names`` read back must equal the wanted
    set, else a named stop."""
    column = case.column
    keep = [CONDENSER_TEMPERATURE] if case.partial else []
    cf = lookup("column_flowsheet", column)
    if reset:
        with session.deadline(COLUMN_S):
            with door.block(
                "reset after the pre-round",
                part=part,
                round_=round_,
                by=by,
                call_id=call_id,
            ) as block:
                block.call(
                    "reset",
                    cf.Reset,
                    {
                        "object_kind": "column_flowsheet",
                        "object_name": column,
                        "member": "Reset",
                        "access": "call",
                        "source": "rule",
                        "ref": "after the pre-round",
                    },
                )
        log("column_reset", {"column": column, "reason": "after the pre-round"})
    switches = switch_pair(column, pair, case.spec_names, keep, every)
    result = door.write(
        [DoorItem(p) for p in switches]
        + [
            DoorItem(p, slot_for(p.object_kind, p.member, p.access, p.slot))
            for p in starts
        ],
        part=part,
        round_=round_,
        by=by,
        call_id=call_id,
    )
    if result.failed or result.refused:
        raise LoopStop(
            "start_pair_switch",
            "the start pair could not be switched on with its goals: "
            + "; ".join(
                [
                    f"{x['object_name']}: {x['error'] or 'read back differs'}"
                    for x in result.failed
                ]
                + [f"{i.proposal.object_name}: {p}" for i, p in result.refused]
            ),
        )
    wanted = wanted_specs(pair, case.spec_names, keep)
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
    return switches


def erase_dropped(
    door: Door,
    lookup: Callable[[str, str], Any],
    dropped: Sequence[Mapping[str, Any]],
    log: Callable[[str, dict], None],
    *,
    part: str = "round0",
    round_: int = 0,
) -> int:
    """Each value of a dropped class that the fork's build wrote on a stream variable,
    freed with ``Erase`` (``real_variable.Erase``, verified) under one hold through the
    door's block (review 3, should-fix 8 (b)); the run stopped by name before HYSYS on any
    other (:func:`run_loop_stage`). Returns the count."""
    targets = [d for d in dropped if d.get("spec") is None and d.get("target")]
    if not targets:
        return 0
    with door.block(
        "erase the fork build's dropped writes",
        part=part,
        round_=round_,
        by="rule",
        held=True,
    ) as block:
        for item in targets:
            t = item["target"]
            block.call(
                f"erase line {item['line']}",
                lambda t=t: getattr(
                    lookup(t["word"], t["name"]), t["variable"]
                ).Erase(),
                {
                    "object_kind": "real_variable",
                    "object_name": f"{t['name']}/{t['variable']}",
                    "member": "Erase",
                    "access": "call",
                    "source": "rule",
                    "ref": f"fork_build line {item['line']}",
                },
            )
    log(
        "fork_build_erased",
        {"count": len(targets), "lines": [d["line"] for d in targets]},
    )
    return len(targets)


def basis_errors(case_basis: Any) -> tuple[type[BaseException], ...]:
    """``case_basis``'s named errors (``CaseBasisError`` and its kinds), when it has them."""
    error = getattr(case_basis, "CaseBasisError", None)
    return (error,) if isinstance(error, type) and issubclass(error, Exception) else ()


def needs_conversion(case: CaseObjects, by_slot: Mapping[str, Any]) -> bool:
    """Whether a feed's answered flow is a mass flow or its composition is on a mass
    basis (:func:`molar_feeds` converts them)."""
    for label in set(case.feeds.values()):
        flow = by_slot.get(f"{label}:molar_flow")
        comp = by_slot.get(f"{label}:composition")
        if flow is not None and flow.get("unit") != "kmol/h":
            return True
        if comp is not None and comp.get("basis", "mole") != "mole":
            return True
    return False


def molar_feeds(
    case: CaseObjects,
    by_slot: dict[str, Any],
    weights: Mapping[str, float],
    case_basis: Any,
    log: Callable[[str, dict], None],
) -> list[str]:
    """Each feed whose answered flow is a mass flow, or whose composition is on a mass
    basis, in kmol/h and mole fractions by ``case_basis.mass_to_molar_feed`` with the
    molecular weights just read (review 3, should-fix 9): its two entries in ``by_slot``
    replaced by converted ones that keep their ids. Returns the feeds converted."""
    done = []
    for label in sorted(set(case.feeds.values())):
        flow = by_slot.get(f"{label}:molar_flow")
        comp = by_slot.get(f"{label}:composition")
        mass_flow = flow is not None and flow.get("unit") != "kmol/h"
        mass_comp = comp is not None and comp.get("basis", "mole") != "mole"
        if not (mass_flow or mass_comp):
            continue
        if comp is None:
            raise LoopStop(
                "feed_conversion",
                f"the feed {label!r} has a mass flow but no composition to convert it",
                [
                    {
                        "id": f"q_{label}_composition",
                        "about": label,
                        "asked": "its composition",
                    }
                ],
            )
        try:
            converted = case_basis.mass_to_molar_feed(
                float(flow["value"]) if flow is not None else 1.0,
                str(flow["unit"]) if flow is not None else "kg/h",
                dict(comp["value"]),
                str(comp.get("basis", "mole")),
                dict(weights),
            )
        except basis_errors(case_basis) as error:
            raise LoopStop(
                "feed_conversion",
                f"the feed {label!r} cannot be converted to kmol/h and mole fractions:"
                f" {type(error).__name__}: {error}",
            ) from error
        how = "case_basis.mass_to_molar_feed with the molecular weights read"
        if flow is not None:
            by_slot[f"{label}:molar_flow"] = {
                **flow,
                "value": float(converted.flow_kmol_h),
                "unit": "kmol/h",
                "converted": how,
            }
        by_slot[f"{label}:composition"] = {
            **comp,
            "value": dict(converted.mole_fractions),
            "basis": "mole",
            "converted": how,
        }
        done.append(label)
    if done:
        log(
            "feeds_converted",
            {
                "feeds": done,
                "entries": {
                    key: {"value": by_slot[key]["value"], "unit": by_slot[key]["unit"]}
                    for label in done
                    for key in (f"{label}:molar_flow", f"{label}:composition")
                    if key in by_slot
                },
            },
        )
    return done


def read_feed(
    lookup: Callable[[str, str], Any],
    stream: str,
    component: str,
    order: Sequence[str],
) -> tuple[float | None, float | None, dict[str, float | None]]:
    """The stream's flow (kgmole/h) and the component's mole fraction, None when unknown;
    and the stream's mole fractions by component (``order``), each None when it is not a
    number, and empty when the read does not give one value per component. R35 takes
    the heavy key among the components whose fraction is above 0 (:func:`keys_of`)."""
    obj = lookup("stream", stream)
    try:
        flow = float(obj.MolarFlow.GetValue("kgmole/h"))
    except Exception:  # noqa: BLE001 - unknown
        flow = None
    try:
        read = list(obj.ComponentMolarFractionValue)
    except Exception:  # noqa: BLE001 - unknown
        read = []
    try:
        z = float(read[list(order).index(component)])
    except Exception:  # noqa: BLE001 - unknown
        z = None
    fractions: dict[str, float | None] = {}
    if len(read) == len(order):
        for name, value in zip(order, read):
            try:
                fractions[str(name)] = float(value)
            except (TypeError, ValueError):
                fractions[str(name)] = None
    good = lambda v: v is not None and math.isfinite(v) and v > 0  # noqa: E731
    return (flow if good(flow) else None), (z if good(z) else None), fractions


def overhead_draw(
    build: d0_driver.ForkBuild, column: str, product: Mapping[str, Any]
) -> str:
    """The role of the column product that the sheet's product is drawn from, when that
    product leaves at the top. The draw is traced as D0 traces it
    (``d0_driver._column_draw``: upstream through single-inlet units that are not
    columns; an untraced product is D0's stop ``UntracedProduct``). The column's start
    rule, ``templates.start_pair`` (D = F z / x_D, the product as the light key), holds
    for a product at the top only, so any other role (``bottoms``, ``side_draw``,
    ``water_draw``) is the named stop ``product_not_overhead``, before HYSYS opens, with
    one question for the start goals (amendment 20, 20.3, R1 (a); amendment 21A, 21A.1,
    point 2). The rule for a product at the bottom (``start_rule``, H6) is not wired."""
    label = str(product["stream"])
    key = d0_driver.match_stream(build, label)
    draw = d0_driver._column_draw(build, column, key, label)
    roles = {
        build.streams.get(stream, stream): role
        for role, stream in build.column_products.get(column, {}).items()
    }
    role = roles[draw]
    if role in d0_driver.TOP_PRODUCT_ROLES:
        return role
    component = str(product["component"])
    raise LoopStop(
        "product_not_overhead",
        f"the product {component!r} in {label!r} is drawn from the {role} of {column!r}"
        f" ({draw!r}); the column's start rule takes a product that leaves at the top"
        " (D = F z / x_D), and this build has no rule for a product drawn elsewhere",
        [
            {
                "id": f"q_product_side_{column}",
                "about": column,
                "asked": "the column's start goals: the distillate rate and the reflux"
                " ratio to start from",
                "why": f"the product leaves the column as its {role}",
                "product_stream": label,
                "draw": draw,
                "role": role,
                "component": component,
                "start_goals": ["distillate_rate", "reflux_ratio"],
            }
        ],
    )


def keys_of(
    component: str, boiling: Mapping[str, float], feed_z: Mapping[str, Any]
) -> tuple[str, str]:
    """The light key (the product component) and the heavy key: the component that boils
    next above it among the components present in the column's feed (R35). ``feed_z``
    holds the column feed's mole fractions by component, as the stage reads them before
    the start pair (:func:`read_feed`). A component is present when its fraction is a
    number above 0, as ``start_rule.bottom_keys`` takes its keys, so a component of the
    case that is absent from the feed (a fraction of 0, or none given) is never the
    heavy key. The named stop ``no_heavy_key`` when no component of the feed boils
    above the product."""
    tb = boiling[component]
    present = {str(c) for c, x in feed_z.items() if _in_feed(x)}
    heavier = sorted((t, c) for c, t in boiling.items() if t > tb and c in present)
    if not heavier:
        raise LoopStop(
            "no_heavy_key",
            f"no component of the column's feed boils above {component}: the start pair"
            " has no heavy key",
        )
    return component, heavier[0][1]


def _in_feed(fraction: Any) -> bool:
    """A mole fraction that is a finite number above 0: the component is in the feed."""
    if isinstance(fraction, bool):
        return False
    try:
        x = float(fraction)
    except (TypeError, ValueError):
        return False
    return math.isfinite(x) and x > 0.0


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


PLUG_FLOW_TYPES = frozenset({"pfreactorop"})


WIRED_TYPES = frozenset({"recycle"})
"""Unit types of a D0 record that need no template of their own. A Recycle that D0
inserted is listed in the record's ``recycles`` and stops ``long_order`` first; once the
long order is wired, its step (R-S1's ``recycle_step``) closes it. So this set decides
only for a Recycle that the fork's build made itself (the fork's ``TYPES`` hold one) and
D0 did not list: the short order gives it no slot and closes nothing, and HYSYS's own
iteration is left to converge it. Whether such a Recycle should stop ``long_order`` too
is open (``B-S1.md``, row R24-26)."""


def built_type(type_: Any) -> bool:
    """Whether the chain builds a unit of this type: a template of ``templates.TEMPLATES``
    (``feed`` names a stream, never a unit), a plug-flow bed (the reaction part) or a
    Recycle (the long order)."""
    return isinstance(type_, str) and (
        (type_ in TEMPLATES and type_ != "feed")
        or type_ in PLUG_FLOW_TYPES
        or type_ in WIRED_TYPES
    )


def stop_on_other_order(record: Mapping[str, Any]) -> None:
    """The stage builds the short order of ``STRUCTURE.md`` 6.1 without its reaction part:
    ``round0``, ``column``, ``open_loop``, ``done``. A D0 record with a Recycle needs the
    long order, and one with a plug-flow bed needs the reaction part (R-S1's step through
    ``step_calls``); neither is wired into the stage yet, so each is a named stop before
    HYSYS. Then a unit whose type the chain does not build (``built_type``) is the named
    stop ``no_template``, with one question per such unit, sorted by the unit's name
    (REVIEW_C's R26; amendment 21A)."""
    if record.get("recycles"):
        raise LoopStop(
            "long_order",
            "the D0 record holds a Recycle: the long order of STRUCTURE.md 6.1 is not"
            " wired into the stage yet",
        )
    beds = sorted(
        name
        for name, op in (record.get("structure_operations") or {}).items()
        if (op or {}).get("type") in PLUG_FLOW_TYPES
    )
    if beds:
        raise LoopStop(
            "reaction_part",
            f"the D0 record holds plug-flow beds {beds}: the reaction part of STRUCTURE.md"
            " 6.1 is not wired into the stage yet",
        )
    others = sorted(
        (str(name), (op or {}).get("type"))
        for name, op in (record.get("structure_operations") or {}).items()
        if not built_type((op or {}).get("type"))
    )
    if others:
        listed = ", ".join(f"{name} ({type_})" for name, type_ in others)
        raise LoopStop(
            "no_template",
            f"the D0 record holds units of a type the chain does not build: {listed}",
            [
                {
                    "id": f"q_template_{name}",
                    "about": name,
                    "asked": (
                        f"unit {name} is of type {type_!r}, for which the chain has no"
                        " template and no step: which unit of a type the chain builds"
                        " does its work, or may it leave the drawing?"
                    ),
                    "type": type_,
                }
                for name, type_ in others
            ],
        )


def _dump(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, indent=2, default=str) + "\n", encoding="utf-8", newline="\n"
    )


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
    ``start_refused`` or ``session``."""
    started = time.monotonic()
    watchdog.stage = "loop"
    out = Path(folder.path) / "loop" / run_id
    out.mkdir(parents=True, exist_ok=True)
    try:
        record_path, record = find_d0_record(folder)
        # the fork's record through the fold, as stage d0 gave it to D0 (20.2.2, point 9)
        build, view = fork_record(folder, record, sheet)
        case = case_from_d0(record, build, sheet, unit_view=view)
        if case.column is None:
            raise LoopStop("no_column", "D0's record holds no column for the spec loop")
        stop_on_other_order(record)
        defaults = load_defaults()
        registry = load_registry()
        case_basis = deps.case_basis
        if case_basis is None:
            try:
                from .. import case_basis as case_basis  # noqa: PLC0415 - merge 1
            except ImportError:
                case_basis = None  # a named stop where it is needed (the start pair)
        if deps.properties is None:
            raise LoopStop(
                "properties_unverified",
                "the boiling points and molecular weights are read from HYSYS only through"
                " members a probe has verified; this run was given no such read",
                [
                    {
                        "id": "q_properties",
                        "about": "component properties",
                        "asked": "the read of components.read_properties (probe 20, registry"
                        " section 31)",
                    }
                ],
            )
        from ..settings import loader  # noqa: PLC0415 - the workbook's reader

        # NoUtility (D0's stop) before HYSYS: review 3, should-fix 6
        utilities, dT_min = d0_driver.utilities_from_workbook(
            loader.read_workbook(deps.settings)
        )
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
            to_kpa_abs=getattr(case_basis, "to_kpa_abs", None),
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
        stuck = [d for d in dropped if d["spec"] is None and d["target"] is None]
        if stuck:
            raise LoopStop(
                "dropped_fork_write",
                f"the fork's build wrote {len(stuck)} value(s) of a dropped class that"
                " the stage cannot free (lines"
                f" {', '.join(str(d['line']) for d in stuck)})",
                [
                    {
                        "id": f"q_fork_write_line_{d['line']}",
                        "about": d["place"],
                        "class": d["class"],
                        "asked": "a build without this write, or the value in the user sheet",
                    }
                    for d in stuck
                ],
            )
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
        # the start rule takes a product at the top: else a named stop before HYSYS
        overhead_draw(build, str(case.column_label), product)
        # the free rounds' try length, before HYSYS and any model call: with the agents
        # on and none in the deps, the harness pin's, else HarnessMissing (R39)
        try_s = loop_try_s(deps)
    except d0_driver.D0DriverStop as stop:  # LoopStop, and D0's own (NoUtility)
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
    # the checkpoint d0: the working copy of D0's case at the start (STRUCTURE.md 6.1)
    d0_checkpoint = out / "checkpoints" / "d0.hsc"
    d0_checkpoint.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, d0_checkpoint)
    log("checkpoint", {"name": "d0", "path": str(d0_checkpoint)})
    session = deps.session_factory(log)
    watchdog.session = session
    calls_made: list[str] = []  # this run's harness calls so far
    looping = False  # the loop handles its own deadlines (STRUCTURE.md 6.4)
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
        # the component reads first, so that a missing one stops before any write
        # (review 3, should-fix 6)
        props = deps.properties(session, case.component_order)
        try:
            weights, weight_sources = molecular_weights_for(
                case.component_order,
                read=lambda c: (props.get(c) or {}).get("mw"),
                read_source=str(
                    next(iter(props.values()), {}).get("source", "") if props else ""
                ),
            )
        except MissingMolecularWeight as error:
            raise LoopStop(
                "molecular_weights",
                str(error),
                [
                    {
                        "id": "q_molecular_weights",
                        "about": "component properties",
                        "asked": "a verified read or a published table of the weights",
                    }
                ],
            ) from error
        try:
            boiling = {c: float(props[c]["tb_C"]) for c in case.component_order}
        except (KeyError, TypeError, ValueError) as error:
            raise LoopStop(
                "boiling_points",
                f"a normal boiling point is not read: {type(error).__name__}: {error}",
            ) from error
        if case_basis is None and needs_conversion(case, mapped.by_slot):
            raise LoopStop(
                "case_basis_missing",
                "a feed in mass units needs case_basis.mass_to_molar_feed; case_basis.py"
                " arrives at merge 1",
            )
        molar_feeds(case, mapped.by_slot, weights, case_basis, log)
        trays = (record.get("columns") or {}).get(case.column_label, {}).get("trays")
        release_s = release_deadline_s(int(trays or 0), defaults)
        door = Door(
            session,
            lookup,
            out,
            registry=registry,
            defaults=defaults,
            log=log,
            book=deps.book,
            release_deadline_s=release_s,
        )
        image_b64 = base64.b64encode(Path(deps.image).read_bytes()).decode("ascii")
        if deps.run_agent is not None:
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
                # derived and converted entries, citable by their ids (review 4)
                extra_answers={**mapped.converted_entries(), **mapped.derived},
                # an open-book run: the values call is a builder call too (section 9)
                drawing_to_builder=bool(deps.drawing_to_builder),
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
        calls_made = list(first.call_ids)
        label = case.column_label
        # round 0 writes every value but the column's specifications (STRUCTURE.md 6.1);
        # those are the column step's first call (6.2): its condenser temperature and
        # its purity, each with the origin the fill gave it
        pre = [p for p in first.proposals if p.object_kind != "column_specification"]
        given = {
            p.slot: p
            for p in first.proposals
            if p.object_kind == "column_specification"
        }
        condenser_t = given.get(f"{label}:condenser_temperature")
        purity_given = given.get(f"{label}:final_purity")
        # round 0's pass test counts its own slots only: after a reset to d0 each one
        # needs its write again (review T9-r, finding 2)
        tally = WriteTally(frozenset(p.slot for p in pre))
        column_params: dict[str, Any] = {}
        rule_refs: dict[str, str] = {}
        mode = "on" if deps.free_rounds == "on" else "off"

        def round0_action() -> Any:
            # the case is D0's (at the start, or after a reset to the checkpoint d0)
            erase_dropped(door, lookup, dropped, log, round_=rounds.round_)
            prepare_column(
                session,
                lookup,
                case,
                cap=column_cap(defaults),
                switch_off=sorted({d["spec"] for d in dropped if d["spec"]}),
                release_s=release_s,
                log=log,
                door=door,
                part="round0",
                round_=rounds.round_,
            )
            return door.write(
                [
                    DoorItem(p, slot_for(p.object_kind, p.member, p.access, p.slot))
                    for p in pre
                ],
                part="round0",
                round_=rounds.round_,
                by="builder" if first.source == "llm" else "fallback",
                call_id=first.call_id,
            )

        def column_action() -> Any:
            feed = case.plan.unit(case.column).feeds
            flow, z, feed_z = (
                read_feed(lookup, feed[0], component, case.component_order)
                if feed
                else (None, None, {})
            )
            log(
                "column_feed",
                {
                    "stream": feed[0] if feed else None,
                    "flow_kgmole_h": flow,
                    "z": z,
                    "feed_z": feed_z,
                },
            )
            # the heavy key is taken among the feed's components (R35), so the feed's
            # fractions, one per component, are needed as much as its flow and z
            if flow is None or z is None or not feed_z:
                report = read_status(lookup, case.plan)
                raise LoopStop(
                    "column_feed_unknown",
                    "the column feed is not solved after round 0",
                    [
                        {
                            "id": "q_column_feed",
                            "about": label,
                            "asked": "what leaves the upstream units unsolved",
                            "unsolved": report.record(),
                        }
                    ],
                )
            light, heavy = keys_of(component, boiling, feed_z)
            top = next(
                (
                    float(p.value)
                    for p in first.proposals
                    if p.slot == f"{label}:top_pressure"
                ),
                None,
            )
            if top is None:
                raise LoopStop(
                    "no_top_pressure", "the column's top pressure is not filled"
                )
            if case_basis is None:
                # after round 0, written and read back: the start pair needs it
                raise LoopStop(
                    "case_basis_missing",
                    "case_basis.py arrives at merge 1; the start pair needs it",
                )
            try:
                alpha = case_basis.alpha_from_boiling_points(
                    boiling[light], boiling[heavy], top
                )
                pair = start_pair(flow, z, purity, alpha=alpha, case_basis=case_basis)
                params = column_step.fallback_params(
                    flow=flow,
                    z=z,
                    purity=purity,
                    alpha=alpha,
                    case_basis=case_basis,
                    defaults=defaults,
                    condenser_temperature_C=(
                        float(condenser_t.value)
                        if case.partial and condenser_t is not None
                        else None
                    ),
                )
            except (*basis_errors(case_basis), ValueError) as error:
                # SeparationError, VolatilityError and their kind: review 3, should-fix 6
                raise LoopStop(
                    "start_pair_basis",
                    f"the start pair cannot be computed: {type(error).__name__}: {error}",
                    [
                        {
                            "id": "q_start_pair",
                            "about": label,
                            "asked": "the column's separation (keys, purity, pressure)",
                        }
                    ],
                ) from error
            _dump(
                out / "start_pair.json",
                {
                    "feed": feed[0],
                    "flow_kgmole_h": flow,
                    "z_light": z,
                    "feed_z": feed_z,
                    "x_distillate": purity,
                    "keys": [light, heavy],
                    "boiling_points_C": {light: boiling[light], heavy: boiling[heavy]},
                    "top_kPa": top,
                    "alpha": alpha,
                    **pair,
                },
            )
            column_params.clear()
            column_params.update(params)
            rule_refs.clear()
            rule_refs.update({k: str(v) for k, v in pair["rules"].items()})
            return rounds.call_step("column", params, "column", by="rule", call_id=None)

        def column_call(params: Mapping[str, Any]) -> tuple[dict[str, Any], bool, Any]:
            # the step's writes take the origin of who calls it: the rule (the part's
            # fixed action, the fixed menu) or the builder's call (a free round)
            by_rule = rounds.calling.get("by") in ("rule", "fallback")
            call_id = rounds.calling.get("call_id")
            record = column_step.run(
                door,
                session,
                lookup,
                case,
                params,
                purity=purity,
                source="rule" if by_rule else "llm",
                ref="column step" if by_rule else str(call_id or ""),
                purity_ref=(
                    purity_given.ref if purity_given is not None else "product.purity"
                ),
                condenser_origin=(
                    (condenser_t.source, condenser_t.ref)
                    if by_rule and condenser_t is not None
                    else None
                ),
                goal_refs=dict(rule_refs) if by_rule else None,
                by=str(rounds.calling.get("by") or "rule"),
                call_id=call_id,
                # the column's estimates from D0 cleared after round 0, as before the
                # column step (review 3, should-fix 8 (c); P8's first run)
                reset=True,
                round_=rounds.round_,
                log=log,
            )
            error = record.get("error")
            if isinstance(error, Mapping) and error.get("fatal"):
                timeout = error.get("class") == SessionTimeout.__name__
                raise (SessionTimeout if timeout else SessionError)(
                    str(error.get("text"))
                )
            return dict(record.get("result") or {}), bool(record.get("ok")), error

        def column_check(params: Mapping[str, Any]) -> list[str]:
            return column_step.check_params(
                params, case=case, registry=registry, defaults=defaults, purity=purity
            )

        def column_raise_cap() -> Any:
            # the fixed menu's one raise: the step again, the cap at COLUMN-CAP-FINAL
            if not column_params:
                return None
            raised = {
                **column_params,
                "iteration_cap": column_cap(defaults, final=True),
            }
            return rounds.call_step(
                "column", raised, "column", by="fallback", call_id=None
            )

        def column_passed(last: Any) -> tuple[bool, dict[str, Any]]:
            # read from HYSYS after any action: a write or a reset changes the column too
            return pass_column(column_step.column_state(lookup, case))

        def open_loop_passed(last: Any) -> tuple[bool, dict[str, Any]]:
            return pass_open_loop(read_status(lookup, case.plan), [])

        cap_lo = int(defaults["COLUMN-CAP-MIN"].value)
        cap_hi = int(defaults["COLUMN-CAP-MAX"].value)

        def cap_range(obj: str) -> tuple[int, int] | None:
            return (cap_lo, cap_hi) if obj == case.column else None

        rounds = FreeRounds(
            session=session,
            door=door,
            out_dir=out,
            work_case=work,
            # a free round's cited value equals its line, as in round 0 (review T9-r,
            # finding 3): the sheet's entries with the converted and derived ones, and
            # the reader's kept drawing values; no web or added answer is citable yet
            slots=Slots(
                {i.id: i for i in instances},
                cited={
                    "answer": {
                        **answer_entries(sheet),
                        **mapped.converted_entries(),
                        **mapped.derived,
                    },
                    "drawing": dict(first.kept),
                },
                composition_order=case.component_order,
            ),
            read_status=lambda: read_status(lookup, case.plan),
            steps={"column": column_call},
            step_checks={"column": column_check},
            # the builder's call_step gives scalars: column_step's flat form
            step_forms={"column": column_step.from_flat},
            step_help={"column": column_step.flat_help(case, defaults)},
            cap_range=cap_range,
            deadline_at=time.monotonic() + watchdog.remaining() - END_RESERVE_S,
            log=log,
            run_agent=deps.run_agent if mode == "on" else None,
            agent_ctx=deps.agent_ctx,
            mode=mode,
            call_ids=list(first.call_ids),
            checkpoints={"d0": d0_checkpoint},
            columns=(case.column,),
            images_b64=(image_b64,) if deps.drawing_to_builder else (),
            fixed_order=PlainChooser().order,
            io_s=OPEN_S,
            try_s=try_s,
        )
        parts = [
            Part("round0", round0_action, lambda last: tally.test(last, rounds.resets)),
            Part("column", column_action, column_passed, raise_cap=column_raise_cap),
            Part("open_loop", None, open_loop_passed),
        ]
        looping = True
        free = rounds.run(parts)
        calls_made = list(rounds.call_ids)
        state = column_step.column_state(lookup, case)
        loop_result = {
            "solved": free.solved,
            "rounds": free.rounds,
            "stop_reason": free.stop_reason,
            "unsolved": None,
            "active_pair": state.get("active_pair"),
            "calls_used": len(calls_made),
            "call_ids": calls_made,
            "seconds": None,
            "free_rounds": free.free_rounds,
            "book": deps.book,
            "inputs": stage_inputs(folder, record_path, record, sheet, deps),
        }
        # the last part and the checkpoints go to the event log: loop_result.json holds
        # only the fields that STRUCTURE.md 4.6 names (review T9-r, finding 5)
        log(
            "loop_end",
            {
                "solved": free.solved,
                "stop_reason": free.stop_reason,
                "last_part": free.last_part,
                "checkpoints": free.checkpoints,
            },
        )
        if not free.solved:
            try:
                loop_result["unsolved"] = read_status(lookup, case.plan).record()
            except Exception as error:  # noqa: BLE001 - HYSYS may be gone: recorded
                loop_result["unsolved"] = {
                    "read_error": f"{type(error).__name__}: {error}"
                }
            loop_result["seconds"] = round(time.monotonic() - started, 3)
            _dump(out / "loop_result.json", loop_result)
            log(
                "loop_unsolved",
                {"stop_reason": free.stop_reason, "last_part": free.last_part},
            )
            return "unsolved"
        built = out / "built.hsc"
        with session.deadline(OPEN_S):
            session.save_as(
                built
            )  # with the solver free: the session refuses a held save
        lookup = make_lookup(session, column_energy_streams=column_energy)
        export_parts(
            out / "export",
            lookup=lookup,
            registry=registry,
            folder=folder,
            deps=deps,
            case=case,
            record=record,
            product_stream=product_stream,
            product_key=product_key,
            component=component,
            purity=purity,
            weights=weights,
            weight_sources=weight_sources,
            utilities=utilities,
            dT_min=dT_min,
            proposals=door.written,
            trays=trays,
            log=log,
        )
        rounds.note(
            "done",
            "fixed",
            "code",
            read_status(lookup, case.plan),
            passed=True,
            detail={"built": str(built)},
        )
        with session.deadline(OPEN_S):
            session.close()
        log(
            "built",
            {
                "path": str(built),
                "sha256": hashlib.sha256(built.read_bytes()).hexdigest(),
            },
        )
        loop_result["seconds"] = round(time.monotonic() - started, 3)
        _dump(out / "loop_result.json", loop_result)
        return "ok"
    except d0_driver.D0DriverStop as stop:  # LoopStop, and D0's own (NoUtility)
        path = d0_driver.write_questions(
            Path(folder.path), stop, run_id=run_id, stage="loop"
        )
        log(
            "named_stop",
            {"stop": stop.code, "message": str(stop), "questions": str(path)},
        )
        return "named_stop"
    except SessionTimeout as error:
        if looping:  # after the loop's end (the save, the export, the close)
            log(
                "loop_session_error",
                {"class": type(error).__name__, "error": str(error)},
            )
            return "session"
        # a call past its deadline before the parts (the case's open): a limit of 6.4, so
        # the stage ends unsolved with the reason (inside the parts, FreeRounds does this)
        log("loop_deadline", {"class": type(error).__name__, "error": str(error)})
        log(
            "loop_end",
            {
                "solved": False,
                "stop_reason": f"deadline before the parts: {error}",
                "last_part": None,
                "checkpoints": {},
            },
        )
        _dump(
            out / "loop_result.json",
            {
                "solved": False,
                "rounds": 0,
                "stop_reason": f"deadline before the parts: {error}",
                "unsolved": None,
                "active_pair": None,
                "calls_used": len(calls_made),
                "call_ids": calls_made,
                "seconds": round(time.monotonic() - started, 3),
                "free_rounds": "on"
                if deps.free_rounds == "on" and deps.run_agent is not None
                else "off",
                "book": deps.book,
                "inputs": stage_inputs(folder, record_path, record, sheet, deps),
            },
        )
        return "unsolved"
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


def stage_inputs(
    folder: Any,
    record_path: Path,
    record: Mapping[str, Any],
    sheet: AnswerSheet,
    deps: LoopDeps,
) -> dict[str, Any]:
    """The run id and SHA-256 of every result that this stage read, and of every
    user-sheet file (``STRUCTURE.md`` 3.1)."""

    def sha(path: Any) -> str | None:
        return (
            hashlib.sha256(Path(path).read_bytes()).hexdigest()
            if path is not None and Path(path).is_file()
            else None
        )

    fork = Path(folder.path) / "fork"
    return {
        "d0": {
            "run_id": record.get("run_id") or record_path.parent.name,
            "sha256": sha(record_path),
            "driver_sha256": sha(d0_driver_record(folder, record, record_path)),
        },
        "fork": {
            "fork_input_sha256": sha(fork / "fork_input.json"),
            "script_sha256": sha(Path(folder.fork_output_dir) / d0_driver.SCRIPT_NAME),
            "step7_sha256": sha(Path(folder.fork_log_dir) / "step7_unit_view.json"),
            "step9_sha256": sha(Path(folder.fork_log_dir) / "step9_topology.json"),
        },
        "answers_sha256": getattr(sheet, "sha256", None),
        "image_sha256": sha(deps.image),
        "reactions_sha256": sha(deps.reactions),
        "workbook_sha256": sha(deps.settings),
    }


def d0_driver_record(
    folder: Any, record: Mapping[str, Any], record_path: Path | None = None
) -> Path | None:
    """The command's ``d0_driver_<run_id>.json`` of the run that made this D0 record (the
    same run id as its folder ``d0/<run_id>/``; review 4), never the newest by name."""
    run_id = record.get("run_id") or (
        record_path.parent.name if record_path is not None else None
    )
    if not run_id:
        found = sorted(Path(folder.path).glob("d0/*/d0_record.json"))
        run_id = found[-1].parent.name if found else None
    path = Path(folder.path) / f"d0_driver_{run_id}.json"
    return path if run_id and path.is_file() else None


def recycles_of(record: Mapping[str, Any]) -> list[dict[str, str]]:
    """Each Recycle of the D0 record with the stream it takes in and the estimate it
    puts out (its operation's feed and product)."""
    operations = record.get("structure_operations") or {}
    out = []
    for name, entry in (record.get("recycles") or {}).items():
        hysys_name = (entry or {}).get("hysys_name") or name
        op = operations.get(hysys_name) or {}
        feeds, products = op.get("feeds") or [], op.get("products") or []
        if len(feeds) != 1 or len(products) != 1:
            raise LoopStop(
                "recycle_ports",
                f"the Recycle {hysys_name!r} has {len(feeds)} inlets and {len(products)}"
                " outlets in the D0 record, not one of each",
            )
        out.append({"name": hysys_name, "inlet": feeds[0], "outlet": products[0]})
    return out


def beds_from_steps(out: Path, record: Mapping[str, Any]) -> list[dict[str, Any]]:
    """The beds of the last reaction step's record (``steps/<n>_reaction.json``), in the
    form of ``physical.json``: ``hysys_name``, ``outlet`` (the bed's product in the D0
    record, else the step record's), ``area_m2`` (the flow area from the tube diameter and
    the tube count as read back), ``void_fraction``, and ``volume_m3`` (the volume of the
    read-back geometry, as the step records it) only when it is a finite number above 0:
    ``plain_base``'s folder check refuses any other value of that optional key, and a bed
    without it is unsized in the cost estimate unless a search variable moves it (A-S2's
    request of 2 Dec, 15:03)."""
    operations = record.get("structure_operations") or {}
    records = sorted(
        Path(out, "steps").glob("*_reaction.json"),
        key=lambda path: int(path.name.split("_", 1)[0]),
    )
    if not records:
        return []
    result = json.loads(records[-1].read_text(encoding="utf-8")).get("result") or {}
    beds = []
    for bed in result.get("beds") or []:
        name = bed.get("hysys_name") or bed.get("name")
        products = (operations.get(name) or {}).get("products") or []
        d, tubes = bed.get("diameter_m"), bed.get("tubes")
        area = (
            math.pi * float(d) ** 2 / 4.0 * float(tubes)
            if isinstance(d, (int, float)) and isinstance(tubes, (int, float))
            else None
        )
        entry = {
            "hysys_name": name,
            "outlet": products[0] if len(products) == 1 else bed.get("outlet"),
            "area_m2": area,
            "void_fraction": bed.get("void_fraction"),
        }
        volume = bed.get("volume_m3")
        if (
            isinstance(volume, (int, float))
            and not isinstance(volume, bool)
            and math.isfinite(volume)
            and volume > 0
        ):
            entry["volume_m3"] = float(volume)
        beds.append(entry)
    return beds


_STREAM_KEYS = {
    "Temperature.SetValue": ("Temperature", "C"),
    "Pressure.SetValue": ("Pressure", "kPa"),
    "MolarFlow.SetValue": ("MolarFlow", "kgmole/h"),
}
_DROP_KEYS = {
    "heater": ("PressureDrop", "kPa"),
    "cooler": ("PressureDrop", "kPa"),
    "vessel": ("VesselPressureDrop", "kPa"),
}


def base_reads_for(
    lookup: Callable[[str, str], Any],
    proposals: Sequence[Proposal],
    registry: Any,
    *,
    tray_section: str | None = None,
) -> tuple[dict[str, float], list[dict[str, str]]]:
    """``base_reads.json``: the base values of the written slots in B-S2's keys (A1's
    ``base_read_keys``: ``<object>|<name>|<member>|<unit>``, a column specification's goal
    as ``column_spec|<column>/<spec>|GoalValue|-``, a tee's split as
    ``operation|<tee>|SplitsValue[<i>]|-``), each read from the open case through a member
    that the registry verifies for the read; a key without one is left out and listed."""
    out: dict[str, float] = {}
    left: list[dict[str, str]] = []

    def read(key: str, verified: bool, fn: Callable[[], Any]) -> None:
        if not verified:
            left.append({"key": key, "why": "no verified read"})
            return
        try:
            value = float(fn())
        except Exception as error:  # noqa: BLE001 - left out, listed
            left.append({"key": key, "why": f"{type(error).__name__}: {error}"})
            return
        if not math.isfinite(value) or value <= -32766:
            left.append({"key": key, "why": "unknown"})
            return
        out[key] = value

    seen = set()
    for p in proposals:
        kind, member, name = p.object_kind, p.member, p.object_name
        if (kind, member, name) in seen:
            continue
        seen.add((kind, member, name))
        if kind == "material_stream" and member in _STREAM_KEYS:
            head, unit = _STREAM_KEYS[member]
            read(
                base_reads_key("stream", name, head, unit),
                registry.is_verified("material_stream", f"{head}.GetValue", "call"),
                lambda h=head, u=unit, n=name: getattr(lookup("stream", n), h).GetValue(
                    u
                ),
            )
        elif kind == "tee" and member == "SplitsValue":
            if not registry.is_verified("tee", "SplitsValue", "get"):
                left.append(
                    {
                        "key": f"operation|{name}|SplitsValue|-",
                        "why": "no verified read",
                    }
                )
                continue
            try:
                values = [float(v) for v in lookup("operation", name).SplitsValue]
            except Exception as error:  # noqa: BLE001 - left out, listed
                left.append(
                    {"key": f"operation|{name}|SplitsValue|-", "why": str(error)}
                )
                continue
            for i, v in enumerate(values):
                out[base_reads_key("operation", name, f"SplitsValue[{i}]", "-")] = v
        elif kind == "column_specification" and member == "GoalValue":
            read(
                base_reads_key("column_spec", name, "GoalValue", "-"),
                registry.is_verified("column_specification", "GoalValue", "get"),
                lambda n=name: lookup("column_specification", n).GoalValue,
            )
        elif kind in _DROP_KEYS and member.endswith(".SetValue"):
            head, unit = _DROP_KEYS[kind]
            read(
                base_reads_key("operation", name, head, unit),
                registry.is_verified(kind, f"{head}.GetValue", "call"),
                lambda h=head, u=unit, n=name: getattr(
                    lookup("operation", n), h
                ).GetValue(u),
            )
        elif kind == "tray_section" and member in (
            "TopStagePressure.SetValue",
            "BottomStagePressure.SetValue",
        ):
            head = member.split(".")[0]
            read(
                base_reads_key("tray_section", name, head, "kPa"),
                registry.is_verified("tray_section", head, "get"),
                lambda h=head, n=name: getattr(lookup("tray_section", n), h).GetValue(
                    "kPa"
                ),
            )
    if tray_section is not None:
        # the stage count, which A1 reads first from base_reads.json (B-S2's
        # a1_slots: "tray_section|<section>|NumberOfTrays|stages")
        read(
            base_reads_key("tray_section", tray_section, "NumberOfTrays", "stages"),
            registry.is_verified("tray_section", "NumberOfTrays", "get"),
            lambda: lookup("tray_section", tray_section).NumberOfTrays,
        )
    return out, left


def energy_stream_entry(
    hysys_name: str,
    given: Mapping[str, Any],
    rule: Mapping[str, Any] | None,
    outlet_temperatures: Sequence[float | None],
    *,
    utilities: Mapping[str, Any],
    dT_min: float,
) -> dict[str, Any]:
    """A unit's ``energy_stream`` in ``spec_manifest.json``: the utility that D0 tagged
    (``given``, from the command's ``d0_driver_<run_id>.json``). For a heater or cooler
    whose utility D0 took by the provisional rule ``utility_without_outlet`` (no outlet
    temperature was answered before round 0), the rule ``utility_for`` on its solved
    outlet temperature, the highest for heating and the lowest for cooling (R-S1's
    request 13 (a)). The OpEx reads this entry (``metrics_engine.plan_from_manifest``).
    The D0 record still holds the provisional tag, which A-S2's screening CapEx reads
    for the unit's class, so the entry names it in ``d0_tag`` (``provisional`` true):
    a reader of D0's tags takes this entry's utility instead (request to A-S1 and A-S2,
    the review of request 13, item 1).

    A provisional utility is never kept unchosen (the review's item 5): an outlet that
    cannot be read stops the export (``outlet_not_read``), and an outlet that no
    utility of the workbook reaches stops it as D0 stopped with an answered outlet
    (:class:`d0_driver.NoUtility`, ``no_utility``)."""
    entry: dict[str, Any] = {"hysys_name": hysys_name, "utility": given["utility"]}
    if not (rule and rule.get("provisional")):
        return entry
    kind, unit = str(rule["kind"]), rule.get("unit")
    temperatures = [t for t in outlet_temperatures if t is not None]
    if not temperatures:
        raise LoopStop(
            "outlet_not_read",
            f"{unit}: the solved outlet temperature could not be read, so the {kind}"
            f" utility that D0 took provisionally ({given['utility']}) cannot be"
            " chosen again",
            [
                {
                    "id": f"q_outlet_{unit}",
                    "about": unit,
                    "kind": kind,
                    "asked": "the solved outlet temperature (its product's Temperature)",
                }
            ],
        )
    outlet = max(temperatures) if kind == d0_driver.HEATING else min(temperatures)
    utility, why = d0_driver.utility_for(kind, outlet, utilities, dT_min, unit=unit)
    entry.update(
        utility=utility,
        rule=f"{why}; on the solved outlet",
        d0_tag={
            "utility": given["utility"],
            "rule": rule.get("rule"),
            "provisional": True,
        },
    )
    return entry


def export_parts(
    dest: Path,
    *,
    lookup: Callable[[str, str], Any],
    registry: Any,
    folder: Any,
    deps: LoopDeps,
    case: CaseObjects,
    record: Mapping[str, Any],
    product_stream: str,
    product_key: str | None,
    component: str,
    purity: float,
    weights: Mapping[str, float],
    weight_sources: Mapping[str, str],
    utilities: Mapping[str, Any],
    dT_min: float,
    proposals: Sequence[Proposal],
    trays: Any,
    log: Callable[[str, dict], None],
) -> dict[str, Path]:
    """The five export parts of ``STRUCTURE.md`` 4.6, read from the open case, in the
    forms of ``BASE_FOLDER.md``. ``gate_inputs.json`` is a claim: the acceptance checker
    compares it with the D0 record and the user sheet before it uses it."""
    from ..gate import Column, GateInputs, Pin, Product, Recycle

    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    recycles = recycles_of(record)
    column_unit = case.plan.unit(case.column)
    energy = [u.energy for u in case.units if u.energy]
    gate_inputs = _gate_inputs(
        GateInputs,
        columns=[
            Column(
                name=case.column,
                feeds=list(column_unit.feeds),
                products=list(column_unit.products),
            )
        ],
        recycles=[Recycle(**r) for r in recycles],
        feeds=list(case.plan.feeds),
        products=list(case.plan.products),
        energy_streams=energy,
        product=Product(stream=product_stream, component=component),
        pin=Pin(stream=product_stream, component=component, value=purity),
        component_order=list(case.component_order),
        molecular_weights=weights,
    )
    lookup_json = lookup_for(
        case.plan,
        energy_streams=energy,
        column_energy_streams=list(COLUMN_ENERGY_NAMES),
    )
    lookup_json["names"]["recycle"] = [r["name"] for r in recycles]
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
    physical["beds"] = beds_from_steps(dest.parent, record)
    driver_path = d0_driver_record(folder, record)
    driver = (
        json.loads(driver_path.read_text(encoding="utf-8"))
        if driver_path is not None
        else {}
    )
    rules = {
        str(d.get("unit")): d
        for d in driver.get("defaults") or []
        if isinstance(d, Mapping) and d.get("unit") is not None
    }
    # the outlets of the units whose utility D0 took provisionally (request 13 (a))
    outlets = {
        s
        for u in case.units
        if u.energy and (rules.get(u.label) or {}).get("provisional")
        for s in u.products
    }
    reads = read_streams(lookup, sorted({*column_unit.products, *case.feeds, *outlets}))
    units: dict[str, dict[str, Any]] = {}
    for unit in case.units:
        entry: dict[str, Any] = {"type": unit.hysys_type}
        given = (driver.get("energy_streams") or {}).get(unit.label)
        if unit.energy and given:
            entry["energy_stream"] = energy_stream_entry(
                unit.energy,
                given,
                rules.get(unit.label),
                [reads.get(s, {}).get("Temperature") for s in unit.products],
                utilities=utilities,
                dT_min=dT_min,
            )
        if unit.name == case.column:
            temps = [
                reads[s]["Temperature"]
                for s in unit.products
                if reads.get(s, {}).get("Temperature") is not None
            ]
            reboiler, why_r = d0_driver.utility_for(
                "heating", max(temps, default=None), utilities, dT_min
            )
            condenser, why_c = d0_driver.utility_for(
                "cooling", min(temps, default=None), utilities, dT_min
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
    streams: dict[str, dict[str, Any]] = {}
    for stream, label in case.feeds.items():
        flow = reads.get(stream, {}).get("MolarFlow")
        try:
            x = [float(v) for v in lookup("stream", stream).ComponentMolarFractionValue]
        except Exception:  # noqa: BLE001 - an unreadable composition is left empty
            x = []
        streams[label] = {
            "hysys_name": stream,
            "molar_flow": {"value": flow, "unit": "kgmole/h"},
            "composition": dict(zip(case.component_order, x)),
        }
    streams[product_key or product_stream] = {"hysys_name": product_stream}
    base_reads, left = base_reads_for(
        lookup, proposals, registry, tray_section=f"{case.column}/Main Tower"
    )
    files = {
        "gate_inputs": (dest / "gate_inputs.json", gate_inputs.model_dump(mode="json")),
        "lookup": (dest / "lookup.json", lookup_json),
        "physical": (dest / "physical.json", physical),
        "spec_manifest": (
            dest / "spec_manifest.json",
            manifest_for(units=units, streams=streams),
        ),
        "base_reads": (dest / "base_reads.json", base_reads),
    }
    for path, data in files.values():
        _dump(path, data)
    log(
        "export_parts",
        {
            "folder": str(dest),
            "base_reads": len(base_reads),
            "left_out": left,
            "beds_without_volume": [
                b["hysys_name"] for b in physical["beds"] if "volume_m3" not in b
            ],
        },
    )
    return {k: v[0] for k, v in files.items()}
