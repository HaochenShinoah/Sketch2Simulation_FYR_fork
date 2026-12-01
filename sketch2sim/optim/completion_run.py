"""D0's entry point and its records: D0's executor, stage 2 (milestone M1).

Plan section 5, row D0; ``M1_RUN_PLAN.md`` section 3 (run 2). The renderings follow the
orchestrator's answers to session B's brief of stage 2 (``orch_decisions_b_stage2.md``,
2026-11-28), decided in auto mode under Haochen's delegation of 2026-11-27 and for his
confirmation. Each default they fix stands in one named place: the constants of this
module and of :mod:`~sketch2sim.optim.completion_exec`. The documents record them once
Haochen confirms them.

:func:`run_d0` is D0's entry point (point 10). It takes a started ``HysysSession`` with
no case open, the path of the build's copy, and point 13's plain arguments, and it opens
the case itself. Its steps (point 6):

0. before the case opens: the log, the timeouts and the session checked, an existing
   ``d0/<run_id>/`` refused (point 7), the build's copy required under the run folder's
   ``fork/outputs/``, the block read (:func:`read_block`), the data checks
   (:func:`check_arguments`: check (i) of point 15, the seven utilities of point 3,
   T-101's two specifications and counts, the topology's form), the inputs hashed
   (:func:`input_hashes`);
1. the open, the read and the plan (P1, P2, P4), nothing written: a failed P1, P2 or P4
   is stop (b) at once, with P3 not evaluated (point 14); then the three D0 lists of a
   block that holds them must equal the plan's (point 9), and the write side is planned
   (:func:`~sketch2sim.optim.completion_exec.plan_build`), every name fixed;
2. the basis change (:func:`~sketch2sim.optim.completion_exec.change_basis`);
3. P3 and the verdict; a failure is stop (b);
4. the one structural hold (:func:`~sketch2sim.optim.completion_exec.build_structure`);
5. its release, with the wait for ``IsSolving`` False and the Recycles read
   (:func:`~sketch2sim.optim.completion_exec.release_structure`);
6. the tags (:func:`~sketch2sim.optim.completion_exec.tag_energy_streams`);
7. the columns' stage count and feed
   (:func:`~sketch2sim.optim.completion_exec.resize_column`);
8. the columns' specifications
   (:func:`~sketch2sim.optim.completion_exec.create_column_specs`);
9. the completed case read and compared with the plan, the whole inventory
   (:func:`~sketch2sim.optim.completion_exec.inventory_diff`);
10. the handle table, the save, the wait for the file, the Close, the hash and
    ``d0_record.json`` (:func:`_complete`).

Its files (point 7), below the run folder: ``d0/<run_id>/d0_record.json``
(:func:`completed_record`, written by :func:`write_record`) with the completed case
``d0/<run_id>/completed.hsc``; at stop (b), ``questions.json`` and ``report.md`` at the
folder's root (:func:`write_stop_b`), and nothing under ``d0/``. It deletes nothing and
never writes ``fork/``.

An error exit raises :class:`~sketch2sim.optim.completion.CompletionError` (or
``SessionTimeout`` when a deadline ended HYSYS, or the error a COM call raised) and
writes nothing more: no release, no save, no Close; the driver ends the session's HYSYS
(point 16). Two exits come after a write of D0's own files, and the driver acts on the
error they raise: at stop (b), a Close that raises otherwise is raised after
``questions.json`` and ``report.md`` are written (rendering 13 of task 1); after the
save, an error (no file, a Close that fails or times out) leaves ``completed.hsc`` and
writes no ``d0_record.json``. The record is the commit point: a run is completed only
when ``d0/<run_id>/d0_record.json`` exists.
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
import os
import tempfile
import threading
import time
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from typing import TYPE_CHECKING, Any

from .completion import (
    COLUMN_TYPES,
    PREFLIGHT_ITEMS,
    BuiltCase,
    Check,
    CompletionError,
    CompletionPlan,
    IRGraph,
    NameMap,
    Preflight,
    built_case,
    component_key,
    component_sets,
    d0_record,
    ir_graph,
    name_map,
    plan_completion,
    questions_file,
)
from .completion_exec import (
    SPEC_TYPES,
    BasisResult,
    CaseReading,
    CompletionBuild,
    Log,
    build_structure,
    built_case_data,
    change_basis,
    completed_handle_table,
    create_column_specs,
    d0_resized_columns,
    inventory_diff,
    note_taker,
    plan_build,
    planned_inventory,
    read_case,
    read_spec_names,
    release_structure,
    resize_column,
    structure_operations,
    tag_energy_streams,
)
from .hysys import SessionTimeout
from .run_folder import (
    RunFolder,
    _private_path,
    iso,
    sha256_file,
    utc_now,
    write_bytes_atomic,
    write_json_atomic,
)

if TYPE_CHECKING:
    from .hysys import HysysSession

# -- decided in auto mode (orch_decisions_b_stage2.md), each in one named place ---------

D0_VERSION = "m1-d0-stage2-2"
"""Point 15: the version constant of D0's build code, hashed with D0's inputs. It changes
whenever D0's code changes what it writes."""

D0_DIR = "d0"
COMPLETED_CASE = "completed.hsc"
RECORD_FILE = "d0_record.json"
"""Point 7: D0 writes ``d0/<run_id>/completed.hsc`` and ``d0/<run_id>/d0_record.json``
below the run folder. ``d0_record.json`` is the name session C's register reads
(``register.TERMS_FILE``)."""

QUESTIONS_FILE = "questions.json"
REPORT_FILE = "report.md"
"""Point 7: stop (b)'s files lie at the run folder's root (MANIFEST_SCHEMAS.md section 12,
"written by an invocation that stops")."""

BLOCK_KEYS = (
    "add_components",
    "remove_components",
    "property_package",
    "substitute_units",
    "add_outlets",
    "energy_streams",
    "tears",
    "preflight",
)
"""Point 9: the keys of the manifest's ``completion`` block (MANIFEST_SCHEMAS.md section
2). Any other key is refused, as the error exit."""

D0_LISTS = ("add_components", "remove_components", "add_outlets")
"""Point 9: D0's outputs, not C2's inputs (plan section 5, row C2). The tracked cs4 block
leaves them out; a block that holds one must hold what D0 computes at planning
(:func:`given_lists_problems`), or the run takes the error exit before any write."""

ANSWER_KEYS = ("column_units", "component_names")
"""The completion keys that only a stop (b) answer fills (P1's and P3's targets,
``d0_brief.md`` section 7). D0 applies no answer at M1 (point 8), so a block that holds
one is refused, as the error exit, rather than read without its answer."""

SUBSTITUTION_KEYS = (
    "unit_id",
    "from",
    "to",
    "hysys_names",
    "streams",
    "internal_streams",
    "reason",
    "invariant",
    "fuel_accounting",
    "layout",
    "status",
)
"""The keys of a ``substitute_units`` entry: those the planning core reads, the typed
roles of R-101 (``d0_handback.md`` item 4) and the schemas' prose."""

TEAR_KEYS = ("stream_id", "name", "cuts", "recycle_unit", "estimate")
ENERGY_KEYS = ("unit_id",)
PACKAGE_KEYS = ("fluid_package", "from", "to", "source", "step", "status")
OUTLET_PROSE = ("reason", "status")
"""The keys of the block's other entries (MANIFEST_SCHEMAS.md section 2); an
``add_outlets`` entry's prose is not compared with the plan."""

ENERGY_ARGUMENT_KEYS = ("utility", "hysys_utility_tag", "needs_tag", "hysys_name")
COLUMN_ARGUMENT_KEYS = ("specs", "stages", "feed_stage")
SPEC_ARGUMENT_KEYS = ("name", "type", "component", "draw")
"""Point 13, items 3, 4 and 6, in the form of session F's ``d0_arguments``: no pressures
and no segment count. An energy unit's argument carries its utility's HYSYS tag
(``hysys_utility_tag``, the workbook's column; null when the utility needs none) and
``needs_tag`` (decided in auto mode on 2026-11-28, for Haochen's confirmation: point 3's
argument changed so that D0 writes the tag HYSYS knows, not the utility's display
name)."""

FILE_POLL_S = 0.25
"""Point 7: how often D0 looks for the saved file within ``save_wait_s`` ("waits a
bounded time for the file"; probe 11 polled every 0.25 s for up to 10 s,
``hysys_cs4_oracle.py`` lines 285 to 287)."""

P3_NOT_EVALUATED = "not evaluated: the basis change was not made"
"""Point 14: P3's verdict when P1, P2 or P4 has failed before the basis change."""

NO_TARGET = "no target: the IR must be rebuilt"
"""Point 8: a question of report.md that has no target."""


# -- the readers ---------------------------------------------------------------------


def _refuse_constant(name: str) -> Any:
    raise CompletionError(f"the JSON holds {name}, which D0 does not read")


def _finite_float(text: str) -> float:
    value = float(text)
    if not math.isfinite(value):
        raise CompletionError(f"the JSON holds {text}, which is not a finite number")
    return value


def _no_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for key, value in pairs:
        if key in out:
            raise CompletionError(f"the JSON holds the key {key!r} twice")
        out[key] = value
    return out


def load_json(path: str | Path) -> Any:
    """Read a JSON file strictly: UTF-8, no NaN or Infinity (nor a number too large for
    a float), and no key twice."""
    try:
        text = Path(path).read_bytes().decode("utf-8")
        return json.loads(
            text,
            object_pairs_hook=_no_duplicates,
            parse_constant=_refuse_constant,
            parse_float=_finite_float,
        )
    except UnicodeDecodeError as error:
        raise CompletionError(f"{path}: not UTF-8 ({error})") from error
    except json.JSONDecodeError as error:
        raise CompletionError(f"{path}: not JSON ({error})") from error


def canonical_sha256(value: Any) -> str:
    """The sha256 of a JSON value in canonical form: keys sorted, no spaces, UTF-8."""
    try:
        text = json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        )
    except (TypeError, ValueError) as error:
        raise CompletionError(
            f"a value D0 hashes is not plain JSON ({error})"
        ) from error
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _text(value: Any, what: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise CompletionError(f"{what} must be a non-empty string, not {value!r}")
    return value


def _entries(block: Mapping[str, Any], key: str, allowed: Sequence[str]) -> list[dict]:
    value = block.get(key, [])
    if not isinstance(value, list):
        raise CompletionError(f"completion.{key} must be a list")
    out = []
    for i, entry in enumerate(value):
        if not isinstance(entry, Mapping):
            raise CompletionError(f"completion.{key}[{i}] must be an object")
        extra = sorted(str(k) for k in entry if k not in allowed)
        if extra:
            raise CompletionError(
                f"completion.{key}[{i}] holds the unknown keys {extra}"
            )
        out.append(dict(entry))
    return out


def _given_lists(data: Mapping[str, Any]) -> dict[str, Any]:
    """The D0 lists a block holds, checked for their form (point 9 compares their
    values with the plan's, :func:`given_lists_problems`)."""
    given = {k: copy.deepcopy(data[k]) for k in D0_LISTS if k in data}
    for key in ("add_components", "remove_components"):
        held = given.get(key, [])
        if not isinstance(held, list) or not all(
            isinstance(s, str) and s.strip() for s in held
        ):
            raise CompletionError(f"completion.{key} must be a list of names")
    for i, entry in enumerate(given.get("add_outlets", [])):
        if not isinstance(entry, Mapping):
            raise CompletionError(f"completion.add_outlets[{i}] must be an object")
        _text(entry.get("unit_id"), f"completion.add_outlets[{i}].unit_id")
        _text(entry.get("outlet"), f"completion.add_outlets[{i}].outlet")
    if not isinstance(given.get("add_outlets", []), list):
        raise CompletionError("completion.add_outlets must be a list")
    return given


@dataclass(frozen=True)
class CompletionBlock:
    """The manifest's ``completion`` block, read and checked (point 9).

    ``data`` is the block as given (a deep copy), the planning core's input;
    ``energy_units`` the units of ``energy_streams`` and ``tears`` the (stream id,
    ``recycle_unit``) pairs, both in the block's order; ``package`` the package the
    block names (``property_package.to``); ``given_lists`` the D0 lists the block holds.
    """

    data: Mapping[str, Any]
    energy_units: tuple[str, ...]
    tears: tuple[tuple[str, str], ...]
    package: str
    given_lists: Mapping[str, Any]

    def mapping(self) -> dict[str, Any]:
        """The block as given, as a mapping: the input of session F's ``assemble``."""
        return copy.deepcopy(dict(self.data))

    @property
    def sha256(self) -> str:
        return canonical_sha256(self.data)

    @property
    def beds(self) -> dict[str, list[str]]:
        """Each unit replaced by several objects, with their names: session F's
        ``check_completion(beds=...)``."""
        out = {}
        for entry in self.data.get("substitute_units", []):
            to = entry.get("to")
            if isinstance(to, list) and len(to) > 1:
                out[str(entry["unit_id"])] = list(entry.get("hysys_names") or [])
        return out

    @property
    def recycles(self) -> dict[str, str]:
        """Each Recycle with its tear stream: session F's
        ``check_completion(tears=...)``."""
        return {recycle: stream for stream, recycle in self.tears}


def read_block(block: Mapping[str, Any]) -> CompletionBlock:
    """Read the manifest's ``completion`` block, given as a mapping (point 9).

    This is the only code that reads the block's entries; session F's module keeps it
    opaque. It refuses, as :class:`CompletionError` (D0's error exit): a key outside
    :data:`BLOCK_KEYS`; a stop (b) answer key (:data:`ANSWER_KEYS`); an entry with an
    unknown key, or a ``substitute_units`` entry with no ``unit_id``; an
    ``energy_streams`` unit or a tear listed twice; a ``recycle_unit`` named twice
    (compared without case); a ``property_package`` with no ``to``; and a D0 list of
    the wrong form.

    The tracked cs4 block is ``tests/optim/fixtures/cs4/cs4_completion.json``: the
    schemas' section 2 block (MANIFEST_SCHEMAS.md v0.9, read on 2026-11-28) with its
    prose, without the three D0 lists, and with R-101's typed roles ``streams`` and
    ``internal_streams`` (approved: ``d0_handback.md`` item 4).
    """
    if not isinstance(block, Mapping):
        raise CompletionError("the completion block must be an object")
    answers = sorted(k for k in block if k in ANSWER_KEYS)
    if answers:
        raise CompletionError(
            f"completion holds the stop (b) answer keys {answers}: D0 applies no answer"
            " at M1"
        )
    extra = sorted(str(k) for k in block if k not in BLOCK_KEYS)
    if extra:
        raise CompletionError(f"completion holds the unknown keys {extra}")
    data = copy.deepcopy(dict(block))
    for i, entry in enumerate(_entries(data, "substitute_units", SUBSTITUTION_KEYS)):
        _text(entry.get("unit_id"), f"completion.substitute_units[{i}].unit_id")
    energy = _entries(data, "energy_streams", ENERGY_KEYS)
    units = [_text(e.get("unit_id"), "an energy_streams unit_id") for e in energy]
    if len(set(units)) != len(units):
        raise CompletionError(f"completion.energy_streams lists a unit twice: {units}")
    tears = []
    for entry in _entries(data, "tears", TEAR_KEYS):
        tears.append(
            (
                _text(entry.get("stream_id"), "a tear's stream_id"),
                _text(entry.get("recycle_unit"), "a tear's recycle_unit"),
            )
        )
    streams = [t[0] for t in tears]
    recycles = [t[1].casefold() for t in tears]
    if len(set(streams)) != len(streams):
        raise CompletionError(f"completion.tears names a stream twice: {streams}")
    if len(set(recycles)) != len(recycles):
        raise CompletionError(
            f"completion.tears names a recycle_unit twice: {[t[1] for t in tears]}"
        )
    package = data.get("property_package")
    if not isinstance(package, Mapping):
        raise CompletionError("completion.property_package must be an object")
    extra = sorted(str(k) for k in package if k not in PACKAGE_KEYS)
    if extra:
        raise CompletionError(
            f"completion.property_package holds the unknown keys {extra}"
        )
    preflight = data.get("preflight", [])
    if not isinstance(preflight, list) or not all(
        isinstance(p, str) for p in preflight
    ):
        raise CompletionError("completion.preflight must be a list of strings")
    return CompletionBlock(
        data,
        tuple(units),
        tuple(tears),
        _text(package.get("to"), "completion.property_package.to"),
        _given_lists(data),
    )


def load_block(path: str | Path) -> CompletionBlock:
    """Read the completion block from its file, strictly (:func:`load_json`)."""
    return read_block(load_json(path))


IR_FILES = ("step7_unit_view.json", "step9_topology.json")


@dataclass(frozen=True)
class ForkIR:
    """The fork's two IR files of the run folder's ``fork/`` copy, as mappings (point 13,
    item 1), with the sha256 of each file's bytes (the approved shape of
    ``d0_record.json``: "inputs (the sha256 of the .hsc and of the IR files)")."""

    unit_view: Mapping[str, Any]
    topology: Mapping[str, Any]
    files: Mapping[str, str]


def load_ir(folder: RunFolder) -> ForkIR:
    """Read ``fork/logs/step7_unit_view.json`` and ``step9_topology.json`` strictly,
    with their files' sha256."""
    paths = [folder.fork_log_dir / name for name in IR_FILES]
    unit_view, topology = (load_json(p) for p in paths)
    return ForkIR(unit_view, topology, {p.name: sha256_file(p) for p in paths})


def topology_energy(topology: Mapping[str, Any]) -> list[str]:
    """Check the form of step 9's topology (``units``: each IR unit's ``name``, ``feeds``
    and ``products``; ``energy``: ``[unit, name]`` pairs) and give its energy streams'
    names, which :func:`~sketch2sim.optim.completion.name_map` leaves out of the feeds
    and products."""
    units = topology.get("units") if isinstance(topology, Mapping) else None
    if not isinstance(units, Mapping):
        raise CompletionError("step 9's topology holds no 'units' object")
    for unit_id, record in units.items():
        if not isinstance(record, Mapping) or not isinstance(record.get("name"), str):
            raise CompletionError(f"step 9's unit {unit_id!r} has no name")
        for key in ("feeds", "products"):
            value = record.get(key) or []  # null is empty, as name_map reads it
            if not isinstance(value, list) or not all(
                isinstance(n, str) for n in value
            ):
                raise CompletionError(f"step 9's unit {unit_id!r}: {key} is no list")
    energy = topology.get("energy", [])
    if not isinstance(energy, list) or not all(
        isinstance(p, list) and len(p) == 2 and all(isinstance(x, str) for x in p)
        for p in energy
    ):
        raise CompletionError("step 9's 'energy' must be a list of [unit, name] pairs")
    return [name for _, name in energy]


# -- the arguments and the checks before the case opens --------------------------------


@dataclass(frozen=True)
class D0Timeouts:
    """Every deadline of D0, in seconds (point 6; the answers' general rule: each a
    required argument with no default). Run 2's row sets each value (point 17).
    ``read_s`` bounds each of the two reads (after the open, with the columns'
    specification names, and the inventory read); ``save_wait_s`` bounds the wait for
    the saved file, which is a file check, not a COM call."""

    open_s: float
    read_s: float
    change_s: float
    basis_release_s: float
    structure_s: float
    structure_release_s: float
    tags_s: float
    column_s: float
    specs_s: float
    save_s: float
    save_wait_s: float
    close_s: float

    def __post_init__(self) -> None:
        for item in fields(self):
            value = getattr(self, item.name)
            number = isinstance(value, (int, float)) and not isinstance(value, bool)
            if not number or not math.isfinite(value) or value <= 0:
                raise ValueError(
                    f"{item.name} must be a positive number of seconds, not {value!r}"
                )
            if value > threading.TIMEOUT_MAX:  # a longer timer never arms
                raise ValueError(
                    f"{item.name} must be at most {threading.TIMEOUT_MAX} s, not {value!r}"
                )

    def total(self, columns: int = 1) -> float:
        """The sum of D0's deadlines for a case with ``columns`` columns (the column and
        specification blocks run once per column; cs4 has one), both reads counted, and
        the bounded wait for the saved file. It is a lower bound of what run 2's
        watchdog must allow, not the whole: a deadline that fires waits for the killed
        process up to twice the session's ``kill_wait_s`` (``HysysSession.
        _after_timeout``), and the session's polls, its process-table commands, the
        start, the open and the driver's own Quit take time of their own (review of
        task 2, F3)."""
        if not isinstance(columns, int) or isinstance(columns, bool) or columns < 1:
            raise ValueError(
                f"columns must be a whole number of at least 1, not {columns!r}"
            )
        per_column = self.column_s + self.specs_s
        return sum(asdict(self).values()) + self.read_s + (columns - 1) * per_column

    def record(self) -> dict[str, float]:
        return asdict(self)


def check_arguments(
    block: CompletionBlock,
    graph: IRGraph,
    *,
    required: Sequence[str],
    package: str,
    columns: Mapping[str, Mapping[str, Any]],
    energy_streams: Mapping[str, Mapping[str, Any]],
) -> None:
    """The data checks of step 0, before the case opens. Every problem is listed in
    one :class:`CompletionError`, D0's error exit:

    - check (i) of point 15: the block's ``property_package.to`` must be the design
      basis's package, the one D0 writes;
    - ``components.required``: a list of names, none twice (compared on the component
      key);
    - point 3: an argument for each unit of ``energy_streams`` and for no other, each
      exactly ``{utility, hysys_utility_tag, needs_tag, hysys_name}``: the utility a
      non-empty string; ``needs_tag`` true or false; ``hysys_utility_tag`` a non-empty
      string when the utility needs a tag (never an untagged stream) and null when it
      needs none; ``hysys_name`` a non-empty string or null (point 5), no name given
      twice (compared without case); and no unit the block replaces by several
      objects;
    - point 13: each column's argument is ``{specs, stages, feed_stage}`` (no pressures,
      no segment count); ``specs`` holds one item of each type of
      :data:`~sketch2sim.optim.completion_exec.SPEC_TYPES`, with distinct names
      (compared without case) and a component among the required species; ``stages`` is
      a whole number of at least 1 and ``feed_stage`` one of them;
    - point 11: no ``recycle_unit`` equal to an IR unit id; every unit named is an IR
      unit.

    A tear that is no IR stream is not refused here: P4 stops (b) on it (stage 1's
    approved ``check_tears``).
    """
    problems: list[str] = []
    if not isinstance(package, str) or not package.strip():
        problems.append(f"the design basis's package must be a name, not {package!r}")
    elif block.package != package:
        problems.append(
            f"completion.property_package.to is {block.package!r}, and the design basis"
            f" names {package!r}: D0 writes the design basis's package (check (i))"
        )
    if not isinstance(required, (list, tuple)) or not all(
        isinstance(s, str) and s.strip() for s in required
    ):
        problems.append("components.required must be a list of names")
        required = []
    else:
        try:
            component_sets(required, ())
        except CompletionError as error:
            problems.append(f"components.required: {error}")
    keys = {component_key(s) for s in required}
    if not isinstance(energy_streams, Mapping):
        problems.append("the energy streams' arguments must be a mapping")
        energy_streams = {}
    missing = [u for u in block.energy_units if u not in energy_streams]
    extra = sorted(str(u) for u in energy_streams if u not in block.energy_units)
    if missing:
        problems.append(
            f"no utility is given for {missing} (point 3: all are required)"
        )
    if extra:
        problems.append(f"utilities are given for {extra}, which energy_streams lacks")
    given_names: dict[str, str] = {}
    for unit_id in block.energy_units:
        if unit_id not in graph.units:
            problems.append(f"energy_streams names {unit_id!r}, which is no IR unit")
        if unit_id in block.beds:
            problems.append(
                f"energy_streams names {unit_id!r}, which the block replaces by"
                " several objects"
            )
        if unit_id not in energy_streams:
            continue
        given = energy_streams[unit_id]
        if not isinstance(given, Mapping) or set(given) != set(ENERGY_ARGUMENT_KEYS):
            problems.append(
                f"{unit_id!r}: the argument must be {{utility, hysys_utility_tag,"
                " needs_tag, hysys_name}"
            )
            continue
        utility, name = given["utility"], given["hysys_name"]
        tag, needs = given["hysys_utility_tag"], given["needs_tag"]
        if not isinstance(utility, str) or not utility.strip():
            problems.append(f"{unit_id!r}: no utility (point 3: all are required)")
        if not isinstance(needs, bool):
            problems.append(
                f"{unit_id!r}: needs_tag must be true or false, not {needs!r}"
            )
        elif needs and (not isinstance(tag, str) or not tag.strip()):
            problems.append(
                f"{unit_id!r}: its utility needs a HYSYS tag, and hysys_utility_tag is"
                f" {tag!r} (point 3: never an untagged stream)"
            )
        elif not needs and tag is not None:
            problems.append(
                f"{unit_id!r}: hysys_utility_tag {tag!r} is given for a utility that"
                " needs no tag"
            )
        if name is not None and (not isinstance(name, str) or not name.strip()):
            problems.append(f"{unit_id!r}: hysys_name must be a name or null")
        elif name is not None:
            if name.casefold() in given_names:
                problems.append(
                    f"the energy stream name {name!r} is given for"
                    f" {given_names[name.casefold()]!r} and {unit_id!r}"
                )
            given_names[name.casefold()] = unit_id
    for _, recycle in block.tears:
        if recycle in graph.units:
            problems.append(f"the Recycle {recycle!r} has the id of an IR unit")
    if not isinstance(columns, Mapping):
        problems.append("the columns' arguments must be a mapping")
        columns = {}
    for unit_id, given in columns.items():
        where = f"column {unit_id!r}"
        if unit_id not in graph.units:
            problems.append(f"{where} is no IR unit")
        if not isinstance(given, Mapping) or set(given) != set(COLUMN_ARGUMENT_KEYS):
            problems.append(
                f"{where}: the argument must be {{specs, stages, feed_stage}}"
            )
            continue
        stages, feed = given["stages"], given["feed_stage"]
        whole = all(
            isinstance(v, int) and not isinstance(v, bool) for v in (stages, feed)
        )
        if not whole or stages < 1 or not 1 <= feed <= stages:
            problems.append(
                f"{where}: stages {stages!r} and feed_stage {feed!r} must be whole"
                " numbers, the feed stage one of the stages"
            )
        specs = given["specs"]
        if not isinstance(specs, list):
            problems.append(f"{where}: specs must be a list")
            continue
        seen: set[str] = set()
        types = []
        for i, spec in enumerate(specs):
            if not isinstance(spec, Mapping) or set(spec) != set(SPEC_ARGUMENT_KEYS):
                problems.append(
                    f"{where}: specs[{i}] must be {{name, type, component, draw}}"
                )
                continue
            if not all(isinstance(spec[k], str) and spec[k].strip() for k in spec):
                problems.append(f"{where}: specs[{i}] holds an empty or non-text value")
                continue
            types.append(spec["type"])
            if spec["type"] not in SPEC_TYPES:
                problems.append(
                    f"{where}: specs[{i}] is a {spec['type']!r}; D0 binds only {SPEC_TYPES}"
                )
            if spec["name"].casefold() in seen:
                problems.append(
                    f"{where}: the specification {spec['name']!r} is named twice"
                )
            seen.add(spec["name"].casefold())
            if component_key(spec["component"]) not in keys:
                problems.append(
                    f"{where}: specs[{i}]'s component {spec['component']!r} is not a"
                    " required species"
                )
        if sorted(types) != sorted(SPEC_TYPES):
            problems.append(
                f"{where}: specs hold the types {types}; D0 binds one of each of"
                f" {list(SPEC_TYPES)} (point 13, item 3)"
            )
    if problems:
        raise CompletionError("; ".join(problems))


def input_hashes(
    *,
    case_path: Path,
    case_name: str,
    ir: ForkIR,
    block: CompletionBlock,
    required: Sequence[str],
    package: str,
    columns: Mapping[str, Mapping[str, Any]],
    energy_streams: Mapping[str, Mapping[str, Any]],
    timeouts: D0Timeouts,
) -> dict[str, Any]:
    """D0's inputs, hashed before the case opens (point 15; hashing a case HYSYS holds
    open is not recorded): the build's copy and the two IR files by their bytes, the
    block, the design basis's two values and the other arguments by
    :func:`canonical_sha256`, and ``sha256`` over them all with :data:`D0_VERSION`, the
    key a stored stage's output would be kept under (MANIFEST_SCHEMAS.md section 12).
    ``case_name`` is the copy's path as recorded (relative to the run folder). The run's
    identity, the copy's path and the timeouts are recorded and not hashed: they do not
    change what D0 builds."""
    design_basis = {"components_required": list(required), "property_package": package}
    arguments = {
        "columns": copy.deepcopy(dict(columns)),
        "energy_streams": copy.deepcopy(dict(energy_streams)),
    }
    hashes = {
        "case": sha256_file(case_path),
        "unit_view": ir.files["step7_unit_view.json"],
        "topology": ir.files["step9_topology.json"],
        "completion_block": block.sha256,
        "design_basis": canonical_sha256(design_basis),
        "arguments": canonical_sha256(arguments),
    }
    return {
        "case_path": case_name,
        "sha256": canonical_sha256({"inputs": hashes, "d0_version": D0_VERSION}),
        "hashes": hashes,
        "d0_version": D0_VERSION,
        "design_basis": design_basis,
        "arguments": arguments,
        "timeouts": timeouts.record(),
    }


# -- the plan's checks before any write ------------------------------------------------


def given_lists_problems(given: Mapping[str, Any], plan: CompletionPlan) -> list[str]:
    """Point 9: the D0 lists a block holds against what D0 computes at planning.
    ``add_components`` and ``remove_components`` must hold the same names as sets (W16.3
    defines them as sets), none twice; ``add_components`` is compared on the component
    key, since the block may hold the names HYSYS stored. Each ``add_outlets`` entry must
    name a planned outlet by its ``unit_id`` and ``outlet``, every planned outlet once,
    and each value an entry holds besides its prose (:data:`OUTLET_PROSE`) must equal the
    plan's entry (``AddedOutlet.entry``)."""
    problems: list[str] = []
    for key, value, fold in (
        ("add_components", plan.components.add, component_key),
        ("remove_components", plan.components.remove, str),
    ):
        if key not in given:
            continue
        held = [fold(s) for s in given[key]]
        if len(set(held)) != len(held):
            problems.append(f"completion.{key} names a component twice: {given[key]}")
        elif set(held) != {fold(s) for s in value}:
            problems.append(
                f"completion.{key} is {given[key]}, and D0 computes {list(value)}"
            )
    if "add_outlets" in given:
        planned = {(o.unit_id, o.outlet): o.entry() for o in plan.outlets}
        named = []
        for entry in given["add_outlets"]:
            key = (entry["unit_id"], entry["outlet"])
            if key in named:
                problems.append(f"completion.add_outlets names {key} twice")
            named.append(key)
            if key not in planned:
                problems.append(
                    f"completion.add_outlets names {key}, which D0 does not add"
                )
                continue
            for slot, value in entry.items():
                if slot in OUTLET_PROSE:
                    continue
                if planned[key].get(slot, object()) != value:
                    problems.append(
                        f"completion.add_outlets {key}: {slot} is {value!r}, and D0"
                        f" computes {planned[key].get(slot)!r}"
                    )
        missing = sorted(k for k in planned if k not in named)
        if missing:
            problems.append(f"completion.add_outlets lacks {missing}, which D0 adds")
    return problems


# -- the records ----------------------------------------------------------------------


def completion_copy_in(record: Mapping[str, Any]) -> dict[str, Any]:
    """D0's records in the manifest's own form (point 4): what a later copy into the
    manifest would take, if Haochen settles the reading that way; D0 itself writes
    nothing into any ``spec_manifest.json``. ``completion`` holds the block's keys in the
    block's form, which D0's reader and point 9's check take back: ``add_components``
    with the names HYSYS stored, ``remove_components``, ``add_outlets`` as entries with
    ``"invariant": "no_flow"`` (the terms stay in ``d0_record.json``,
    ``b_invariant_term_form.md`` section 1) and ``property_package`` as executed (its
    ``from`` and ``to`` read back by the basis change, its prose as given).
    ``component_order`` and ``handle_table`` sit beside it: the manifest's
    ``component_order`` is a key of its own (MANIFEST_SCHEMAS.md section 2)."""
    completion = record["completion"]
    change = record["basis_change"]
    package = {
        **copy.deepcopy(dict(completion.get("property_package") or {})),
        "from": change["package_before"],
        "to": change["package_after"],
    }
    outlets = [
        {**{k: v for k, v in o.items() if k != "invariant"}, "invariant": "no_flow"}
        for o in completion["add_outlets"]
    ]
    return copy.deepcopy(
        {
            "completion": {
                "add_components": completion["add_components"],
                "remove_components": completion["remove_components"],
                "add_outlets": outlets,
                "property_package": package,
            },
            "component_order": record["component_order"],
            "handle_table": record["handle_table"],
        }
    )


def completed_record(
    *,
    folder: RunFolder,
    run_id: str,
    inputs: Mapping[str, Any],
    preflight: Preflight,
    plan: CompletionPlan,
    basis: BasisResult,
    handle_table: Mapping[str, Any],
    structure_operations: Mapping[str, Any],
    recycles: Mapping[str, Any],
    tags: Mapping[str, Any],
    columns: Mapping[str, Any],
    completed_case: Mapping[str, Any],
) -> dict[str, Any]:
    """``d0_record.json`` (point 15, option (a)): the approved shape of
    :func:`~sketch2sim.optim.completion.d0_record` (``run_name``, ``run_id``, ``inputs``,
    ``preflight``, ``completion``, ``handle_table``, ``component_order``, ``base_case_id``),
    plus ``basis_change`` (``BasisChange.record()``), ``structure_operations`` (the
    completed case's operations read back, the input of C3.1's structure terms),
    ``recycles`` (``RecycleConvergence`` and ``IsIgnored`` after the release), ``tags``
    (each utility tag read back), ``columns`` (the column read-backs of point 2) and
    ``completed_case`` (path, size and sha256, taken after the Close). ``inputs`` holds
    the hashes of :func:`input_hashes` with the other plain arguments."""
    if basis.component_order is None:
        raise CompletionError("P3 failed: there is no completed case to record")
    data = d0_record(
        run_name=folder.run_name,
        run_id=run_id,
        inputs=inputs,
        preflight=preflight,
        completion=plan.completion_record(basis.added),
        handle_table=handle_table,
        component_order=basis.component_order,
        base_case_id=None,
    )
    data.update(
        {
            "basis_change": basis.change.record(),
            "structure_operations": copy.deepcopy(dict(structure_operations)),
            "recycles": copy.deepcopy(dict(recycles)),
            "tags": copy.deepcopy(dict(tags)),
            "columns": copy.deepcopy(dict(columns)),
            "completed_case": copy.deepcopy(dict(completed_case)),
        }
    )
    return data


def write_record(folder: RunFolder, run_id: str, record: Mapping[str, Any]) -> Path:
    """Write ``d0/<run_id>/d0_record.json`` below the run folder (point 7), through a
    temporary file, as indented JSON with no NaN (the factor 1e-6 prints ``1e-06``). An
    existing record is refused: D0 overwrites nothing."""
    path = folder.path / D0_DIR / _run_id(run_id) / RECORD_FILE
    if path.exists():
        raise CompletionError(f"{path} exists: D0 overwrites nothing (point 7)")
    write_json_atomic(path, record)
    return path


def _cell(text: Any) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


def stop_report(
    *,
    run_name: str,
    run_id: str,
    preflight: Preflight,
    done: Mapping[str, Any],
    written: str,
    questions_path: Path | None = None,
) -> str:
    """Report the D0 preflight stop and the partial inputs and observations frozen at that stop."""
    failed = [check.id for check in preflight.checks if check.passed is False]
    if not failed:
        raise CompletionError("a D0 stop report requires a failed preflight check")
    questions_match = False
    if questions_path is not None and questions_path.name == QUESTIONS_FILE:
        try:
            questions_match = (
                questions_path.is_file()
                and questions_path.resolve(strict=True) == questions_path.absolute()
                and questions_path.stat().st_nlink == 1
                and canonical_sha256(load_json(questions_path))
                == canonical_sha256(questions_file(run_name, run_id, preflight))
            )
        except (OSError, ValueError, RecursionError):
            pass
    inputs = done["inputs"]
    hashes = inputs["hashes"]
    basis = inputs.get("design_basis")
    bound = isinstance(basis, Mapping) and canonical_sha256(basis) == hashes.get(
        "design_basis"
    )
    arguments = inputs.get("arguments")
    frozen_arguments = []
    if isinstance(arguments, Mapping) and canonical_sha256(arguments) == hashes.get(
        "arguments"
    ):
        for group, name in (
            ("columns", "Column inputs"),
            ("energy_streams", "Utility inputs"),
        ):
            for unit, values in arguments.get(group, {}).items():
                frozen_arguments.append(
                    f"| {name} for {_cell(unit)} | {_cell(json.dumps(values, sort_keys=True, ensure_ascii=False))} "
                    "| Partial evidence frozen by D0 |"
                )
    lines = [
        "# D0 stopped: stop (b)",
        "",
        f"Stage D0 stopped under rule (b). The preflight reported a failure for {', '.join(failed)}.",
        (
            f"Questions for this invocation are in [{QUESTIONS_FILE}]({QUESTIONS_FILE})."
            if questions_match
            else "The available stage record does not confirm a published questions file for this invocation."
        ),
        "",
        f"- run_name: `{run_name}`",
        f"- run_id: `{run_id}`",
        f"- written (UTC): {written}",
        "",
        "## Partial basis and limitations",
        "",
        "| Item | Evidence | Status |",
        "|---|---|---|",
        "| Required components | "
        + (
            _cell(", ".join(basis["components_required"]))
            if bound
            and isinstance(basis.get("components_required"), list)
            and all(isinstance(x, str) for x in basis["components_required"])
            else "Frozen input unavailable"
        )
        + " | Partial evidence frozen by D0 |",
        "| Property package requested | "
        + (
            _cell(basis["property_package"])
            if bound and basis.get("property_package")
            else "Frozen input unavailable"
        )
        + " | Partial evidence frozen by D0 |",
        "| SHA256 of the required components and requested package | "
        + _cell(hashes.get("design_basis", "Unavailable"))
        + " | Partial evidence frozen by D0 |",
        *frozen_arguments,
        "| Modelling register | D0 did not freeze a register path or SHA-256 at this stop. | Partial evidence frozen by D0 |",
        "| Scope | No verified design or economic comparison was available at this preflight stop. "
        "The requested package identifies an input. Any read-back is recorded below. | Partial evidence frozen by D0 |",
        "",
        "## Done so far",
        "",
        "Partial evidence frozen by D0. The stage recorded its input hashes, any basis read-back and the outcome of closing the case.",
        "",
        "- The inputs were read, with their sha256:",
    ]
    lines.append(f"  - the build's copy `{inputs['case_path']}`: `{hashes['case']}`")
    lines.append(f"  - `step7_unit_view.json`: `{hashes['unit_view']}`")
    lines.append(f"  - `step9_topology.json`: `{hashes['topology']}`")
    for key in ("completion_block", "design_basis", "arguments"):
        lines.append(f"  - {key} (canonical JSON): `{hashes[key]}`")
    lines.append(f"- The case was opened: `{inputs['case_path']}`.")
    change = done.get("basis_change")
    if change is None:
        lines.append("- The basis change was not made.")
    else:
        lines.append(
            "- The basis change was made: the components "
            f"{change['components_before']} became {change['components_after']}, and"
            f" the package `{change['package_before']}` was written"
            f" `{change['package_written']}` and read back `{change['package_after']}`"
            f" (each write: {change['writes']})."
        )
    lines.append("- Nothing else was written into the case, and nothing was saved.")
    lines.append(f"- The case's `Close(False)`: {done['close']}.")
    lines += [
        "",
        "## Why it stopped",
        "",
        "Partial evidence frozen by D0. Each verdict records the state of that check when the stage stopped.",
        "",
        "| item | the plan's wording | the schemas' wording | verdict | IR objects |",
        "|---|---|---|---|---|",
    ]
    for check in preflight.checks:
        item = PREFLIGHT_ITEMS[check.id]
        if check.passed is None:
            verdict = check.detail.get("note", "not evaluated")
        else:
            verdict = "passed" if check.passed else "failed"
        objects = ", ".join(check.objects) if check.passed is False else ""
        lines.append(
            f"| {check.id} | {_cell(item['plan'])} | {_cell(item['schemas'])} |"
            f" {_cell(verdict)} | {_cell(objects)} |"
        )
    lines += ["", "## Questions", ""]
    lines.append("The following questions give their targets and candidates.")
    lines.append("")
    for n, question in enumerate(preflight.questions(), 1):
        targets = question["targets"]
        if targets:
            where = "; ".join(
                f"target `{t['key']}` ({t['type']}, current {json.dumps(t['current'])})"
                for t in targets
            )
        else:
            where = NO_TARGET
        why = question["why"].rstrip(".")
        lines.append(
            f"{n}. `{question['id']}` ({question['preflight']}): {why}; {where}."
        )
    return "\n".join(lines) + "\n"


_STOP_PENDING = ".d0-stop-publication"


def _stop_digest(path: Path) -> str | None:
    _private_path(path)
    if not path.exists():
        return None
    if not path.is_file():
        raise CompletionError(f"expected a regular stopped-report file at {path}")
    return sha256_file(path)


def _settle_stop_pair(root: Path, pending: Path, retired: Path) -> None:
    """Restore questions before exposing the old report, or retire a finished pair."""
    _private_path(pending)
    if not pending.exists():
        return
    names = (QUESTIONS_FILE, REPORT_FILE)
    allowed = {"publication.json", *names, *(name + ".old" for name in names)}
    if not pending.is_dir() or any(
        item.name not in allowed for item in pending.iterdir()
    ):
        raise CompletionError(f"unrecognized stopped-report publication at {pending}")
    changes = load_json(_private_path(pending / "publication.json"))
    if not isinstance(changes, dict) or set(changes) != set(names):
        raise CompletionError("invalid stopped-report publication journal")
    # The final rename removes the staged report and commits the pair.
    committed = _stop_digest(pending / REPORT_FILE) is None
    restore = []
    for name in names:
        versions = changes[name]
        if not isinstance(versions, list) or len(versions) != 2:
            raise CompletionError("invalid stopped-report publication versions")
        old, new = versions
        digests = (new,) if old is None else (old, new)
        if any(
            not isinstance(pin, str)
            or len(pin) != 64
            or any(c not in "0123456789abcdef" for c in pin)
            for pin in digests
        ):
            raise CompletionError(
                "invalid SHA256 in stopped-report publication journal"
            )
        target = root / name
        current = _stop_digest(target)
        if committed:
            if current != new:
                raise CompletionError(
                    f"committed stopped-report file changed: {target}"
                )
        elif current != old:
            backup = pending / (name + ".old")
            if current not in (None, new) or _stop_digest(backup) != old:
                raise CompletionError(
                    f"cannot restore the original stopped-report file: {target}"
                )
            restore.append((target, backup, old))
    for target, backup, old in restore:
        if old is None:
            target.unlink()
        else:
            os.replace(backup, target)
    # A process exit during cleanup must not leave a half-deleted live journal.
    os.replace(pending, retired)


def write_stop_b(
    folder: RunFolder,
    run_id: str,
    preflight: Preflight,
    *,
    done: Mapping[str, Any],
) -> tuple[Path, Path]:
    """Publish the root questions and report for the same stopped invocation."""
    root = folder.path
    pending = root / _STOP_PENDING
    with (
        folder.manifest_transaction(),
        tempfile.TemporaryDirectory(dir=root, prefix=".d0-stop-") as work,
    ):
        staging = Path(work)
        _settle_stop_pair(root, pending, staging / "recovered")
        incoming = staging / "incoming"
        incoming.mkdir()
        write_json_atomic(
            incoming / QUESTIONS_FILE,
            questions_file(folder.run_name, run_id, preflight),
        )
        report = stop_report(
            run_name=folder.run_name,
            run_id=run_id,
            preflight=preflight,
            done=done,
            written=iso(utc_now()),
            questions_path=incoming / QUESTIONS_FILE,
        )
        write_bytes_atomic(incoming / REPORT_FILE, report.encode("utf-8"))
        changes = {
            name: [_stop_digest(root / name), _stop_digest(incoming / name)]
            for name in (REPORT_FILE, QUESTIONS_FILE)
        }
        write_json_atomic(incoming / "publication.json", changes)
        os.replace(incoming, pending)
        try:
            # An open old report will refuse its own withdrawal on Windows,
            # before the writer changes the questions it links to.
            for name in (REPORT_FILE, QUESTIONS_FILE):
                target = root / name
                if _stop_digest(target) != changes[name][0]:
                    raise CompletionError(
                        f"stopped-report file changed before withdrawal: {target}"
                    )
                if changes[name][0] is not None:
                    os.replace(target, pending / (name + ".old"))
            for name in (QUESTIONS_FILE, REPORT_FILE):
                target = root / name
                if (
                    _stop_digest(target) is not None
                    or _stop_digest(pending / name) != changes[name][1]
                ):
                    raise CompletionError(
                        f"stopped-report file changed during publication: {target}"
                    )
                os.replace(pending / name, target)
        except BaseException:
            _settle_stop_pair(root, pending, staging / "rolled-back")
            raise
        _settle_stop_pair(root, pending, staging / "published")
    return root / QUESTIONS_FILE, root / REPORT_FILE


# -- the entry point ----------------------------------------------------------------------


@dataclass(frozen=True)
class D0Result:
    """How D0 ended without an error exit: ``completed`` (the case saved, the record
    written) or ``stop_b`` (questions.json and report.md written). ``close`` is the
    observed outcome of the case's Close."""

    outcome: str
    preflight: Preflight
    close: str
    questions: Path | None = None
    report: Path | None = None
    record: Path | None = None
    case: Path | None = None


def _close_unsaved(
    session: HysysSession, timeout_s: float, note: Any
) -> tuple[str, BaseException | None]:
    """Close the case unsaved under a deadline and say what happened. A timeout is an
    outcome, recorded (the session has ended its HYSYS); any other error is kept for
    the caller to raise once stop (b)'s files are written."""
    try:
        with session.deadline(timeout_s):
            session.close()
    except SessionTimeout as error:
        outcome, kept = f"did not return: SessionTimeout ({error})", None
    except Exception as error:  # noqa: BLE001 - recorded, then raised by the caller
        outcome, kept = f"raised {type(error).__name__} ({error})", error
    else:
        outcome, kept = "returned", None
    note(step="close", outcome=outcome)
    return outcome, kept


def _stop_b(
    session: HysysSession,
    folder: RunFolder,
    run_id: str,
    preflight: Preflight,
    *,
    inputs: Mapping[str, Any],
    basis: BasisResult | None,
    timeouts: D0Timeouts,
    note: Any,
) -> D0Result:
    close, kept = _close_unsaved(session, timeouts.close_s, note)
    done = {
        "inputs": inputs,
        "basis_change": None if basis is None else basis.change.record(),
        "close": close,
    }
    questions, report = write_stop_b(folder, run_id, preflight, done=done)
    note(step="stop_b", questions=str(questions), report=str(report))
    if kept is not None:
        raise kept
    return D0Result("stop_b", preflight, close, questions=questions, report=report)


def _run_id(run_id: Any) -> str:
    text = _text(run_id, "run_id")
    if (
        text in (".", "..")
        or text != text.strip()
        or text.endswith(".")
        or any(c in text for c in '/\\:*?"<>|')
    ):
        raise CompletionError(f"run_id {run_id!r} cannot name a folder")
    return text


def _case_name(folder: RunFolder, case_path: Path) -> str:
    """The build's copy as recorded: its path below the run folder, which must hold it
    under ``fork/outputs/`` (point 17: the driver copies the build in; ``fork/`` is
    never written)."""
    if not case_path.is_file():
        raise CompletionError(f"the build's copy {case_path} is not a file")
    full = case_path.resolve()
    try:
        full.relative_to(folder.fork_output_dir.resolve())
    except ValueError as error:
        raise CompletionError(
            f"the build's copy {case_path} lies outside the run folder's"
            f" {folder.fork_output_dir}: D0 opens only the copy in its run folder"
        ) from error
    return full.relative_to(folder.path.resolve()).as_posix()


def run_d0(
    session: HysysSession,
    *,
    folder: RunFolder,
    run_id: str,
    case_path: str | Path,
    ir: ForkIR,
    block: Mapping[str, Any],
    required: Sequence[str],
    package: str,
    columns: Mapping[str, Mapping[str, Any]],
    energy_streams: Mapping[str, Mapping[str, Any]],
    timeouts: D0Timeouts,
    log: Log,
) -> D0Result:
    """D0's entry point (points 10 and 13): complete the build's copy, or stop (b).

    ``session`` is started by run 2's driver, with no case open; ``case_path`` is the
    build's copy in the run folder (``fork/outputs/...``), which D0 opens itself. ``ir``
    holds the fork's ``step7_unit_view.json`` and ``step9_topology.json`` as mappings,
    with their files' sha256 (:func:`load_ir`); ``block`` is the completion block as a
    mapping (:func:`load_block`); ``required`` and ``package`` the design basis's
    ``components.required`` and ``property_package`` name; ``columns`` and
    ``energy_streams`` point 13's items 3, 4 and 6, as session F's ``d0_arguments``
    hands them; ``log`` the driver's log, which receives each call's result as soon as
    it returns. Nothing has a default."""
    if not callable(log):
        raise TypeError("log must be the driver's log(event, record) callable")
    if not isinstance(timeouts, D0Timeouts):
        raise TypeError("timeouts must be a D0Timeouts")
    if not isinstance(ir, ForkIR):
        raise TypeError("ir must be a ForkIR (load_ir)")
    if session.case is not None:
        raise CompletionError(
            "a case is open in the session: D0 opens the build's copy itself (point 10)"
        )
    note = note_taker(log, "d0")
    run_id = _run_id(run_id)
    out = folder.path / D0_DIR / run_id
    if out.exists():
        raise CompletionError(
            f"{out} exists: D0 overwrites nothing and deletes nothing (point 7)"
        )
    case_path = Path(case_path)
    case_name = _case_name(folder, case_path)
    reading_block = read_block(block)
    graph = ir_graph(ir.unit_view)
    energy_names = topology_energy(ir.topology)
    check_arguments(
        reading_block,
        graph,
        required=required,
        package=package,
        columns=columns,
        energy_streams=energy_streams,
    )
    inputs = input_hashes(
        case_path=case_path,
        case_name=case_name,
        ir=ir,
        block=reading_block,
        required=required,
        package=package,
        columns=columns,
        energy_streams=energy_streams,
        timeouts=timeouts,
    )
    note(step="inputs", **inputs)
    return _from_open(
        session,
        folder=folder,
        run_id=run_id,
        case_path=case_path,
        graph=graph,
        topology=ir.topology,
        energy_names=energy_names,
        block=reading_block,
        required=required,
        package=package,
        columns=columns,
        energy_streams=energy_streams,
        timeouts=timeouts,
        inputs=inputs,
        log=log,
    )


def _from_open(
    session: HysysSession,
    *,
    folder: RunFolder,
    run_id: str,
    case_path: Path,
    graph: IRGraph,
    topology: Mapping[str, Any],
    energy_names: Sequence[str],
    block: CompletionBlock,
    required: Sequence[str],
    package: str,
    columns: Mapping[str, Mapping[str, Any]],
    energy_streams: Mapping[str, Mapping[str, Any]],
    timeouts: D0Timeouts,
    inputs: Mapping[str, Any],
    log: Log,
) -> D0Result:
    """Steps 1 to 10, from the open of the case (point 6)."""
    note = note_taker(log, "d0")
    with session.deadline(timeouts.open_s):
        session.open(case_path)
    note(step="open", path=str(case_path))
    with session.deadline(timeouts.read_s):
        reading = read_case(session, log=log)
        note(step="read", reading=reading.data())
        names = name_map(
            graph,
            topology["units"],
            energy_names,
            material_streams=reading.material_streams,
        )
        built = built_case(built_case_data(reading, names.units))
        column_units = {
            u: unit.name for u, unit in built.units.items() if unit.type in COLUMN_TYPES
        }
        column_specs = read_spec_names(session, column_units, log=log)
        note(step="read_specs", specs=column_specs)
    plan = plan_completion(
        graph, names, built, block.data, required, reading.components
    )
    pending = Check(
        "P3",
        None,
        detail={"note": P3_NOT_EVALUATED, "to_add": list(plan.components.add)},
    )
    early = plan.preflight(pending)
    note(step="plan", preflight=early.record())
    if early.stopped:
        return _stop_b(
            session,
            folder,
            run_id,
            early,
            inputs=inputs,
            basis=None,
            timeouts=timeouts,
            note=note,
        )
    problems = given_lists_problems(block.given_lists, plan)
    if problems:  # after the early stop: stop (b) "at once" (point 6), before any write
        raise CompletionError("; ".join(problems))
    build = plan_build(
        reading,
        names,
        built,
        plan,
        energy_units=block.energy_units,
        tears=block.tears,
        energy_streams=energy_streams,
        columns=columns,
        column_specs=column_specs,
    )
    note(step="build", build=asdict(build))
    basis = change_basis(
        session,
        required=required,
        package=package,
        change_timeout_s=timeouts.change_s,
        release_timeout_s=timeouts.basis_release_s,
        log=log,
    )
    preflight = plan.preflight(basis.species)
    note(step="verdict", preflight=preflight.record())
    if preflight.stopped:
        return _stop_b(
            session,
            folder,
            run_id,
            preflight,
            inputs=inputs,
            basis=basis,
            timeouts=timeouts,
            note=note,
        )
    return _complete(
        session,
        folder=folder,
        run_id=run_id,
        inputs=inputs,
        reading=reading,
        names=names,
        built=built,
        plan=plan,
        build=build,
        basis=basis,
        preflight=preflight,
        package=package,
        timeouts=timeouts,
        log=log,
    )


_clock = time.monotonic
_pause = time.sleep
"""The clock and the pause of the wait for the saved file; a test replaces them."""


def _logged_call(note: Any, step: str, call: Any, **record: Any) -> None:
    """Make one COM call of the entry point (the save, the Close) and log its outcome as
    soon as it is known, ``returned`` or the error, which then propagates (the answers'
    general rule; point 16)."""
    try:
        call()
    except Exception as error:
        note(step=step, **record, outcome=f"raised {type(error).__name__}: {error}")
        raise
    note(step=step, **record, outcome="returned")


def _wait_for_file(path: Path, seconds: float) -> float | None:
    """Wait until ``path`` is a file, at most ``seconds`` (point 7): the seconds waited,
    or None when no file appeared. A file check, not a COM call; like probe 11's wait it
    checks that the file exists, not that its size has settled."""
    start = _clock()
    while True:
        waited = _clock() - start
        if path.is_file():
            return round(waited, 3)
        if waited >= seconds:
            return None
        _pause(min(FILE_POLL_S, seconds - waited))


def _complete(
    session: HysysSession,
    *,
    folder: RunFolder,
    run_id: str,
    inputs: Mapping[str, Any],
    reading: CaseReading,
    names: NameMap,
    built: BuiltCase,
    plan: CompletionPlan,
    build: CompletionBuild,
    basis: BasisResult,
    preflight: Preflight,
    package: str,
    timeouts: D0Timeouts,
    log: Log,
) -> D0Result:
    """Steps 4 to 10 of point 6, after P3 passed. Each COM block runs under its own
    deadline, and each call's result is logged as it returns. Anything that raises is
    the error exit at once (point 16): no release after a raise in the structural hold,
    and no save and no Close after a raise in any block; an error after the save (no
    file, a Close that fails) writes no ``d0_record.json``, and the saved file stays
    (D0 deletes nothing). ``reading`` is the case as read before any write, from which
    :func:`~sketch2sim.optim.completion_exec.planned_inventory` derives the completed
    inventory."""
    note = note_taker(log, "d0")
    build_structure(session, plan, build, timeout_s=timeouts.structure_s, log=log)
    note(step="structure")
    recycles = release_structure(
        session, build, timeout_s=timeouts.structure_release_s, log=log
    )
    note(step="release", recycles=recycles)
    tags = tag_energy_streams(session, build, timeout_s=timeouts.tags_s, log=log)
    note(step="tags", tags=tags)
    columns: dict[str, dict[str, Any]] = {}
    for column in d0_resized_columns(build):
        columns[column.unit_id] = resize_column(
            session,
            column=column.hysys_name,
            tray_section=column.tray_section,
            stages=column.stages,
            feed=column.feed,
            feed_stage=column.feed_stage,
            feeder=column.feeder,
            feeder_port=column.feeder_port,
            timeout_s=timeouts.column_s,
            log=log,
        )
        note(step="column", unit_id=column.unit_id, column=columns[column.unit_id])
    specs: dict[str, list[dict[str, str]]] = {}
    for column in build.columns:
        handles, read = create_column_specs(
            session,
            column,
            basis.component_order or (),
            timeout_s=timeouts.specs_s,
            log=log,
        )
        specs[column.unit_id] = handles
        entry = columns.setdefault(column.unit_id, {"hysys_name": column.hysys_name})
        entry["specs"] = read
        note(step="specs", unit_id=column.unit_id, specs=read)
    with session.deadline(timeouts.read_s):
        final = read_case(session, log=log)
    note(step="read_completed", reading=final.data())
    planned = planned_inventory(
        reading, plan, build, package=package, components=basis.change.names_after
    )
    problems = inventory_diff(planned, final)
    note(step="inventory", problems=problems)
    if problems:
        raise CompletionError(
            "the completed case is not the planned one (point 6, step 9): "
            + "; ".join(problems)
        )
    table = completed_handle_table(names, plan, built, final, build, specs=specs)
    out = folder.path / D0_DIR / run_id
    out.mkdir(parents=True)
    case = out / COMPLETED_CASE
    with session.deadline(timeouts.save_s):
        _logged_call(note, "save_as", lambda: session.save_as(case), path=str(case))
    waited = _wait_for_file(case, timeouts.save_wait_s)
    if waited is None:
        raise CompletionError(
            f"SaveAs returned and no file {case} appeared within"
            f" {timeouts.save_wait_s} s (registry simulation_case.SaveAs.call.4)"
        )
    note(step="saved", waited_s=waited)
    with session.deadline(timeouts.close_s):
        _logged_call(note, "close", session.close)
    completed_case = {
        "path": f"{D0_DIR}/{run_id}/{COMPLETED_CASE}",
        "size": case.stat().st_size,
        "sha256": sha256_file(case),
    }
    record = completed_record(
        folder=folder,
        run_id=run_id,
        inputs=inputs,
        preflight=preflight,
        plan=plan,
        basis=basis,
        handle_table=table,
        structure_operations=structure_operations(final),
        recycles=recycles,
        tags=tags,
        columns=columns,
        completed_case=completed_case,
    )
    path = write_record(folder, run_id, record)
    note(step="record", path=str(path), completed_case=completed_case)
    return D0Result("completed", preflight, "returned", record=path, case=case)
