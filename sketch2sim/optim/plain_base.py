"""The plain base folder: one gated base case and the plain inputs a search needs.

Sprint brief A-S1, section 7.1 (``docs/optimization/sprint/BASE_FOLDER.md``, binding for
every stream once pushed). One folder, never edited after writing:

* ``base.hsc``, the gated, saved base case;
* ``plain_base.json``, the index (:data:`INDEX_KEYS`);
* ``gate_inputs.json``, ``lookup.json``, ``physical.json``, ``spec_manifest.json``,
  ``d0_record.json``, ``gate_record.json`` (:data:`FILES`);
* ``base_reads.json`` (optional).

:func:`write_plain_base` writes one (the spec loop of stream B-S1 calls it; the D1
exporter of step 2 calls it); :func:`check_folder` reads one back and refuses it on any
problem (a changed hash, a missing or unknown key, a gate status other than ``ok``, a
search and a reporting settings set that name different members, the full-study run
name ...). :meth:`PlainBase.lookup_plan` gives the two fields that
``specification_exec.case_lookup`` reads when no log is given (``lookup_names`` and
``column``).

:func:`export_from_d1` (step 2) writes one from an accepted D1 folder and its D0 folder:
the gate inputs and the lookup from ``specification.plan_d1`` (or, if it refuses, from
the plan-free functions), the settings sets from the D1 record's recycle writes plus the
column caps (named DEFAULT constants), the bed cross-sections from the manifest's bed
diameters, the void fractions from ``match_report.json`` and the reference flow from the
manifest's fixed fresh feed. CLI: ``python -m sketch2sim.optim.plain_base export-d1``.

No number of any case is written here: every value comes from the folder's files, except
the named DEFAULT constants.
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import uuid
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath, PureWindowsPath
from types import MappingProxyType
from typing import Any

from pydantic import ValidationError

from sketch2sim.optim import gate
from sketch2sim.optim import spec_manifest
from sketch2sim.optim.evaluator import SETTING_MEMBERS, write_kind
from sketch2sim.optim.settings.loader import canonical_json

__all__ = [
    "BASE_FILE",
    "FILES",
    "FORMAT",
    "FULL_STUDY_NAME",
    "INDEX",
    "Bed",
    "LookupPlan",
    "PlainBase",
    "PlainBaseError",
    "SEARCH_COLUMN_CAP",
    "REPORTING_COLUMN_CAP",
    "check_folder",
    "check_run_name",
    "code_identity",
    "export_from_d1",
    "repo_root",
    "sha256_file",
    "spec_loop_manifest_sha256",
    "write_plain_base",
]

FORMAT = "s2s-plain-base-1"
"""The format id in ``plain_base.json``."""

INDEX = "plain_base.json"
BASE_FILE = "base.hsc"

FILES: Mapping[str, str] = MappingProxyType(
    {
        "gate_inputs": "gate_inputs.json",
        "lookup": "lookup.json",
        "physical": "physical.json",
        "manifest": "spec_manifest.json",
        "d0_record": "d0_record.json",
        "gate_record": "gate_record.json",
    }
)
"""The six files every plain base folder holds, by index key."""

OPTIONAL_FILES: Mapping[str, str] = MappingProxyType({"base_reads": "base_reads.json"})

INDEX_KEYS: tuple[str, ...] = (
    "format",
    "case_name",
    "kind",
    "producer",
    "image",
    "base",
    "manifest_sha256",
    "gate_status",
    "product",
    "files",
    "sha256",
    "optional",
    "notes",
)
KINDS: tuple[str, ...] = ("development", "test")
STAGES: tuple[str, ...] = ("d1", "spec_loop")
PRODUCER_KEYS: tuple[str, ...] = ("stage", "run_id", "code_commit")
IMAGE_KEYS: tuple[str, ...] = ("path", "sha256")
BASE_KEYS: tuple[str, ...] = ("file", "sha256", "size")
PRODUCT_KEYS: tuple[str, ...] = ("stream_id", "stream", "component")
LOOKUP_KEYS: tuple[str, ...] = ("names", "column")
LOOKUP_WORDS: tuple[str, ...] = (
    "stream",
    "energy_stream",
    "column_energy_stream",
    "column_flowsheet",
    "recycle",
    "operation",
)
"""The keys of ``lookup.json``'s ``names``: the gate's lookup words
(``specification.LOOKUP_WORDS``) plus ``column_energy_stream``, the column's energy
streams, reached through the column's own flowsheet."""

PHYSICAL_KEYS: tuple[str, ...] = (
    "search_settings",
    "reporting_settings",
    "beds",
    "reference_flows_kgmole_h",
    "feed_materials",
    "credited_stream_ids",
    "sources",
)
BED_KEYS: tuple[str, ...] = ("hysys_name", "outlet", "area_m2", "void_fraction")

FULL_STUDY_NAME = "cs4_full_study"
"""The run name that switches the metrics engine to the full-study engine
(``metrics_engine.full_study_selected``): no plain base and no launcher run uses it."""

DEFAULT_PREFIX = "DEFAULT:"
"""How ``physical.json``'s ``sources`` marks a handbook constant."""

SEARCH_COLUMN_CAP = 1000  # DEFAULT: M1_RUN_PLAN.md:40
"""The column's MaximumIterations in the search settings set: a failed column point
costs 7.6 s at 1000 against 79 s at HYSYS's own 10,000 (M1_RUN_PLAN.md:40, probe 11)."""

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

_HEX64 = re.compile(r"[0-9a-f]{64}")
_HEX40 = re.compile(r"[0-9a-f]{40}")
_CHUNK = 1 << 20


class PlainBaseError(ValueError):
    """A plain base folder (or the inputs of one) is refused; ``problems`` lists why."""

    def __init__(self, problems: str | Sequence[str]) -> None:
        self.problems: tuple[str, ...] = (
            (problems,) if isinstance(problems, str) else tuple(problems)
        )
        super().__init__("; ".join(self.problems))


# -- small helpers ------------------------------------------------------------------------


def repo_root() -> Path:
    """The repository this code runs from (FORK, or a worktree of it): development images
    are stored relative to it."""
    return Path(__file__).resolve().parents[2]


def sha256_file(path: str | os.PathLike[str]) -> str:
    """The SHA-256 of a file's bytes, read in chunks."""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while chunk := handle.read(_CHUNK):
            digest.update(chunk)
    return digest.hexdigest()


def spec_loop_manifest_sha256(manifest: Mapping[str, Any]) -> str:
    """A spec-loop base's ``manifest_sha256``: the SHA-256 of the canonical JSON of
    ``spec_manifest.json`` without that key (section 7.1)."""
    payload = {k: v for k, v in manifest.items() if k != "manifest_sha256"}
    try:
        return hashlib.sha256(canonical_json(payload)).hexdigest()
    except (TypeError, ValueError) as error:
        raise PlainBaseError(f"spec_manifest.json is not plain JSON: {error}") from None


def code_identity(root: str | os.PathLike[str] | None = None) -> tuple[str, bool]:
    """The git commit the code runs at and whether the work tree differs from it
    (``unknown`` and True when git cannot say)."""
    where = str(root if root is not None else repo_root())
    try:
        commit = subprocess.run(
            ["git", "-C", where, "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            timeout=30,
            check=True,
        ).stdout.strip()
        status = subprocess.run(
            ["git", "-C", where, "status", "--porcelain", "--untracked-files=no"],
            capture_output=True,
            text=True,
            timeout=30,
            check=True,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return "unknown", True
    if not _HEX40.fullmatch(commit):
        return "unknown", True
    return commit, bool(status.strip())


def check_run_name(name: str, what: str = "the run name") -> str:
    """Refuse :data:`FULL_STUDY_NAME`: that name switches E2 to the full-study engine."""
    if name == FULL_STUDY_NAME:
        raise PlainBaseError(
            f"{what} is {FULL_STUDY_NAME!r}, which switches the metrics engine to the "
            "full-study engine (metrics_engine.full_study_selected): choose another name"
        )
    return name


def _dump(data: Any) -> bytes:
    """UTF-8 JSON with LF line ends, the folder's one serialisation."""
    return (
        json.dumps(data, indent=1, ensure_ascii=False, allow_nan=False) + "\n"
    ).encode("utf-8")


def _load_object(path: Path, problems: list[str]) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_bytes().decode("utf-8"))
    except (OSError, UnicodeDecodeError, ValueError) as error:
        problems.append(f"{path.name}: not readable JSON ({error})")
        return None
    if not isinstance(data, dict):
        problems.append(f"{path.name}: not a JSON object")
        return None
    return data


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _number(value: Any) -> bool:
    return (
        not isinstance(value, bool)
        and isinstance(value, (int, float))
        and math.isfinite(value)
    )


def _exact_keys(
    data: Any, keys: Sequence[str], where: str, problems: list[str]
) -> bool:
    if not isinstance(data, Mapping):
        problems.append(f"{where}: not a JSON object")
        return False
    missing = [k for k in keys if k not in data]
    extra = sorted(k for k in data if k not in keys)
    if missing:
        problems.append(f"{where}: missing key(s) {', '.join(missing)}")
    if extra:
        problems.append(f"{where}: unknown key(s) {', '.join(extra)}")
    return not missing and not extra


def _names(value: Any, where: str, problems: list[str]) -> list[str]:
    if not isinstance(value, list) or not all(_text(v) for v in value):
        problems.append(f"{where}: a list of names that are not blank")
        return []
    repeated = sorted({v for v in value if value.count(v) > 1})
    if repeated:
        problems.append(f"{where}: {', '.join(repeated)} more than once")
    return list(value)


# -- the parts --------------------------------------------------------------------------


@dataclass(frozen=True)
class Bed:
    """A catalyst bed: its operation, its outlet stream, its cross-section (m2) and its
    void fraction, as ``physical.json`` holds them."""

    hysys_name: str
    outlet: str
    area_m2: float
    void_fraction: float


@dataclass(frozen=True)
class LookupPlan:
    """What ``specification_exec.case_lookup`` reads of a plan when no log is given:
    the names it serves by object word, and the column (for the column's energy
    streams)."""

    lookup_names: Mapping[str, frozenset[str]]
    column: str | None


def _check_lookup(lookup: Any, problems: list[str]) -> LookupPlan | None:
    where = "lookup.json"
    if not _exact_keys(lookup, LOOKUP_KEYS, where, problems):
        return None
    names = lookup["names"]
    if not _exact_keys(names, LOOKUP_WORDS, f"{where} names", problems):
        return None
    sets = {
        word: frozenset(_names(names[word], f"{where} names.{word}", problems))
        for word in LOOKUP_WORDS
    }
    column = lookup["column"]
    if column is not None and not _text(column):
        problems.append(f"{where}: column is a name or null")
        return None
    if len(sets["column_flowsheet"]) > 1:
        problems.append(f"{where}: at most one column in this sprint")
    if column is None:
        if sets["column_flowsheet"] or sets["column_energy_stream"]:
            problems.append(
                f"{where}: column is null but column_flowsheet or column_energy_stream "
                "names a column's objects"
            )
    elif sets["column_flowsheet"] != {column}:
        problems.append(f"{where}: column {column!r} is not the one column_flowsheet")
    if not sets["column_energy_stream"] <= sets["energy_stream"]:
        problems.append(
            f"{where}: column_energy_stream names streams energy_stream does not serve"
        )
    return LookupPlan(MappingProxyType(sets), column)


def _check_gate_inputs(data: Any, problems: list[str]) -> gate.GateInputs | None:
    try:
        return gate.GateInputs.model_validate(data)
    except ValidationError as error:
        problems.append(f"gate_inputs.json: not gate.GateInputs ({error})")
    except ValueError as error:
        problems.append(f"gate_inputs.json: not gate.GateInputs ({error})")
    return None


def _check_served(
    inputs: gate.GateInputs, plan: LookupPlan, problems: list[str]
) -> None:
    """Every object the gate reaches through the lookup is a name the lookup serves."""
    names = plan.lookup_names

    def need(word: str, name: str, what: str) -> None:
        if name not in names[word]:
            problems.append(f"gate_inputs.json: {what} {name!r} is not a lookup {word}")

    if len(inputs.columns) > 1:
        problems.append("gate_inputs.json: at most one column in this sprint")
    for column in inputs.columns:
        if column.name != plan.column:
            problems.append(
                f"gate_inputs.json: column {column.name!r} is not lookup.json's column"
            )
        for stream in (*column.feeds, *column.products):
            need("stream", stream, f"column {column.name} stream")
    if not inputs.columns and plan.column is not None:
        problems.append("gate_inputs.json names no column, lookup.json names one")
    for recycle in inputs.recycles:
        need("recycle", recycle.name, "recycle")
        need("stream", recycle.inlet, f"recycle {recycle.name} inlet")
        need("stream", recycle.outlet, f"recycle {recycle.name} outlet")
    for stream in (*inputs.feeds, *inputs.products):
        need("stream", stream, "boundary stream")
    for stream in inputs.energy_streams:
        need("energy_stream", stream, "energy stream")
    need("stream", inputs.product.stream, "product stream")
    if inputs.pin is not None:
        need("stream", inputs.pin.stream, "pin stream")
    for read in inputs.extra_reads:
        if read.object in names:
            need(read.object, read.name, f"extra read {read.member}")


def _settings_rows(
    rows: Any, which: str, plan: LookupPlan | None, problems: list[str]
) -> dict[tuple[str, str, str], Any]:
    where = f"physical.json {which}"
    out: dict[tuple[str, str, str], Any] = {}
    if not isinstance(rows, list):
        problems.append(f"{where}: a list of [kind, name, member, value]")
        return out
    for index, row in enumerate(rows):
        at = f"{where}[{index}]"
        if not (isinstance(row, list) and len(row) == 4 and all(map(_text, row[:3]))):
            problems.append(f"{at}: [kind, name, member, value] with three names")
            continue
        kind, name, member, value = row
        if member not in SETTING_MEMBERS.get(kind, ()):
            problems.append(f"{at}: {kind} {member} is not a settings member")
            continue
        if member == "MaximumIterations":
            if isinstance(value, bool) or not isinstance(value, int) or value < 1:
                problems.append(f"{at}: a column cap is a whole number of at least 1")
                continue
        elif not _number(value):
            problems.append(f"{at}: the value is a finite number")
            continue
        key = (kind, name, member)
        if key in out:
            problems.append(f"{at}: {kind} {name!r} {member} more than once")
            continue
        if plan is not None and name not in plan.lookup_names[kind]:
            problems.append(f"{at}: {name!r} is not a lookup {kind}")
        out[key] = value
    return out


def _check_physical(
    physical: Any, plan: LookupPlan | None, problems: list[str]
) -> tuple[Bed, ...]:
    where = "physical.json"
    if not _exact_keys(physical, PHYSICAL_KEYS, where, problems):
        return ()
    search = _settings_rows(physical["search_settings"], "search_settings", plan, problems)
    reporting = _settings_rows(
        physical["reporting_settings"], "reporting_settings", plan, problems
    )
    if set(search) != set(reporting):
        problems.append(
            f"{where}: the search and the reporting settings sets name different "
            "members: a member written by one set would stay on the case under the other"
        )
    beds: list[Bed] = []
    given = physical["beds"]
    if not isinstance(given, list):
        problems.append(f"{where} beds: a list")
        given = []
    for index, bed in enumerate(given):
        at = f"{where} beds[{index}]"
        if not _exact_keys(bed, BED_KEYS, at, problems):
            continue
        ok = True
        if not (_text(bed["hysys_name"]) and _text(bed["outlet"])):
            problems.append(f"{at}: hysys_name and outlet are names")
            ok = False
        if not (_number(bed["area_m2"]) and bed["area_m2"] > 0):
            problems.append(f"{at}: area_m2 is a finite number above 0")
            ok = False
        if not (_number(bed["void_fraction"]) and 0 < bed["void_fraction"] <= 1):
            problems.append(f"{at}: void_fraction lies in (0, 1]")
            ok = False
        if ok and plan is not None:
            if bed["hysys_name"] not in plan.lookup_names["operation"]:
                problems.append(f"{at}: {bed['hysys_name']!r} is not a lookup operation")
            if bed["outlet"] not in plan.lookup_names["stream"]:
                problems.append(f"{at}: {bed['outlet']!r} is not a lookup stream")
        if ok:
            beds.append(
                Bed(
                    bed["hysys_name"],
                    bed["outlet"],
                    float(bed["area_m2"]),
                    float(bed["void_fraction"]),
                )
            )
    seen = [b.hysys_name for b in beds]
    repeated = sorted({n for n in seen if seen.count(n) > 1})
    if repeated:
        problems.append(f"{where} beds: {', '.join(repeated)} more than once")
    flows = physical["reference_flows_kgmole_h"]
    if not isinstance(flows, Mapping) or not all(
        _text(k) and _number(v) and v > 0 for k, v in flows.items()
    ):
        problems.append(
            f"{where} reference_flows_kgmole_h: variable id to a finite number above 0"
        )
    feeds = physical["feed_materials"]
    if not isinstance(feeds, Mapping) or not all(
        _text(k) and _text(v) for k, v in feeds.items()
    ):
        problems.append(f"{where} feed_materials: stream id to material id")
    credited = physical["credited_stream_ids"]
    if credited is not None:
        _names(credited, f"{where} credited_stream_ids", problems)
    sources = physical["sources"]
    if not isinstance(sources, Mapping) or not all(
        _text(k) and _text(v) for k, v in sources.items()
    ):
        problems.append(f"{where} sources: key to a text that is not blank")
    return tuple(beds)


def _check_base_reads(data: Any, problems: list[str]) -> None:
    where = OPTIONAL_FILES["base_reads"]
    if not isinstance(data, Mapping):
        problems.append(f"{where}: a JSON object")
        return
    for key, value in data.items():
        parts = key.split("|") if isinstance(key, str) else []
        if len(parts) != 4 or not all(_text(p) for p in parts):
            problems.append(f"{where}: key {key!r} is not <object>|<name>|<member>|<unit>")
        if not (
            _number(value)
            or (isinstance(value, list) and value and all(map(_number, value)))
        ):
            problems.append(f"{where}: {key!r} is a finite number or a list of them")


def _check_image_record(image: Any, kind: Any, problems: list[str]) -> None:
    if not _exact_keys(image, IMAGE_KEYS, "plain_base.json image", problems):
        return
    path = image["path"]
    if not _text(path):
        problems.append("plain_base.json image: path is not blank")
        return
    if not (isinstance(image["sha256"], str) and _HEX64.fullmatch(image["sha256"])):
        problems.append("plain_base.json image: sha256 is 64 lowercase hex digits")
    absolute = PureWindowsPath(path).is_absolute() or PurePosixPath(path).is_absolute()
    if kind == "development":
        if absolute or ".." in PurePosixPath(path.replace("\\", "/")).parts:
            problems.append(
                "plain_base.json image: a development image path is relative to FORK"
            )
    elif kind == "test" and not absolute:
        problems.append(
            "plain_base.json image: a test image path is absolute (test files stay "
            "where they are)"
        )


# -- the folder -------------------------------------------------------------------------


@dataclass(frozen=True)
class PlainBase:
    """A plain base folder that :func:`check_folder` accepted. Every accessor returns a
    copy, so no caller changes what was checked."""

    folder: Path
    index_sha256: str
    _index: Mapping[str, Any]
    _files: Mapping[str, Any]
    gate_inputs: gate.GateInputs
    plan: LookupPlan
    beds: tuple[Bed, ...]

    # the index
    @property
    def index(self) -> dict[str, Any]:
        return copy.deepcopy(dict(self._index))

    @property
    def case_name(self) -> str:
        return self._index["case_name"]

    @property
    def kind(self) -> str:
        return self._index["kind"]

    @property
    def producer(self) -> dict[str, str]:
        return dict(self._index["producer"])

    @property
    def product(self) -> dict[str, str]:
        return dict(self._index["product"])

    @property
    def notes(self) -> tuple[str, ...]:
        return tuple(self._index["notes"])

    @property
    def manifest_sha256(self) -> str:
        return self._index["manifest_sha256"]

    @property
    def base_path(self) -> Path:
        return self.folder / BASE_FILE

    @property
    def base_sha256(self) -> str:
        return self._index["base"]["sha256"]

    @property
    def base_size(self) -> int:
        return self._index["base"]["size"]

    # the files
    @property
    def lookup(self) -> dict[str, Any]:
        return copy.deepcopy(self._files["lookup"])

    @property
    def physical(self) -> dict[str, Any]:
        return copy.deepcopy(self._files["physical"])

    @property
    def manifest(self) -> dict[str, Any]:
        return copy.deepcopy(self._files["manifest"])

    @property
    def d0_record(self) -> dict[str, Any]:
        return copy.deepcopy(self._files["d0_record"])

    @property
    def gate_record(self) -> dict[str, Any]:
        return copy.deepcopy(self._files["gate_record"])

    @property
    def base_reads(self) -> dict[str, Any] | None:
        reads = self._files.get("base_reads")
        return None if reads is None else copy.deepcopy(reads)

    @property
    def feed_materials(self) -> dict[str, str]:
        return dict(self._files["physical"]["feed_materials"])

    @property
    def credited_stream_ids(self) -> list[str] | None:
        ids = self._files["physical"]["credited_stream_ids"]
        return None if ids is None else list(ids)

    @property
    def sources(self) -> dict[str, str]:
        return dict(self._files["physical"]["sources"])

    def lookup_plan(self) -> LookupPlan:
        """The ``lookup_names`` / ``column`` plan for ``specification_exec.case_lookup``
        (call it with no log)."""
        return self.plan

    def search_settings(self) -> dict[tuple[str, str, str], Any]:
        return {
            (k, n, m): v for k, n, m, v in self._files["physical"]["search_settings"]
        }

    def reporting_settings(self) -> dict[tuple[str, str, str], Any]:
        return {
            (k, n, m): v
            for k, n, m, v in self._files["physical"]["reporting_settings"]
        }

    # mapped onto the variables (section 7.1: by the handle's name)
    def _bed_variables(self, variables: Any) -> dict[str, Bed]:
        by_name = {bed.hysys_name: bed for bed in self.beds}
        out: dict[str, Bed] = {}
        missing = []
        for variable in variables.variables:
            if write_kind(variable) != "bed_length":
                continue
            bed = by_name.get(variable.hysys_handle.name)
            if bed is None:
                missing.append(f"{variable.id} ({variable.hysys_handle.name!r})")
            else:
                out[variable.id] = bed
        if missing:
            raise PlainBaseError(
                f"physical.json has no bed for the bed variable(s) {', '.join(missing)}"
            )
        return out

    def bed_areas_m2(self, variables: Any) -> dict[str, float]:
        """The cross-section of each bed-volume variable's bed, by variable id."""
        return {vid: bed.area_m2 for vid, bed in self._bed_variables(variables).items()}

    def bed_void_fractions(self, variables: Any) -> dict[str, float]:
        """The void fraction of each bed-volume variable's bed, by variable id."""
        return {
            vid: bed.void_fraction for vid, bed in self._bed_variables(variables).items()
        }

    def reference_flows_kgmole_h(self, variables: Any) -> dict[str, float]:
        """The reference flow of each ratio-flow variable, by variable id."""
        given = self._files["physical"]["reference_flows_kgmole_h"]
        needed = [
            v.id for v in variables.variables if write_kind(v) == "ratio_flow"
        ]
        missing = [vid for vid in needed if vid not in given]
        if missing:
            raise PlainBaseError(
                "physical.json has no reference flow for the ratio variable(s) "
                + ", ".join(missing)
            )
        return {vid: float(given[vid]) for vid in needed}

    # the image and the files, again
    def image_path(self, root: str | os.PathLike[str] | None = None) -> Path:
        path = self._index["image"]["path"]
        if self.kind == "test":
            return Path(path)
        return Path(root if root is not None else repo_root()) / PurePosixPath(
            path.replace("\\", "/")
        )

    def check_image(self, root: str | os.PathLike[str] | None = None) -> Path:
        """The image file, after checking its SHA-256 against the index."""
        path = self.image_path(root)
        if not path.is_file():
            raise PlainBaseError(f"the image {path} is not a file")
        digest = sha256_file(path)
        if digest != self._index["image"]["sha256"]:
            raise PlainBaseError(
                f"the image {path} has SHA-256 {digest}, the index names "
                f"{self._index['image']['sha256']}"
            )
        return path

    def verify(self) -> None:
        """Hash every file of the folder again: the same as when it was checked."""
        again = check_folder(self.folder)
        if again.index_sha256 != self.index_sha256:
            raise PlainBaseError(f"{self.folder / INDEX} changed since it was checked")


def check_folder(path: str | os.PathLike[str]) -> PlainBase:
    """Read a plain base folder and check all of it; raise :class:`PlainBaseError` with
    every problem found."""
    folder = Path(path)
    if not folder.is_dir():
        raise PlainBaseError(f"{folder} is not a folder")
    problems: list[str] = []
    if folder.name == FULL_STUDY_NAME:
        problems.append(f"the folder is named {FULL_STUDY_NAME!r}")
    index_path = folder / INDEX
    if not index_path.is_file():
        raise PlainBaseError(f"{folder} holds no {INDEX}")
    index_bytes = index_path.read_bytes()
    index = _load_object(index_path, problems)
    if index is None:
        raise PlainBaseError(problems)
    if not _exact_keys(index, INDEX_KEYS, INDEX, problems):
        raise PlainBaseError(problems)
    if index["format"] != FORMAT:
        problems.append(f"{INDEX}: format is {index['format']!r}, not {FORMAT!r}")
    if not _text(index["case_name"]):
        problems.append(f"{INDEX}: case_name is not blank")
    elif index["case_name"] == FULL_STUDY_NAME:
        problems.append(f"{INDEX}: case_name is {FULL_STUDY_NAME!r}")
    if index["kind"] not in KINDS:
        problems.append(f"{INDEX}: kind is one of {', '.join(KINDS)}")
    producer = index["producer"]
    if _exact_keys(producer, PRODUCER_KEYS, f"{INDEX} producer", problems):
        if producer["stage"] not in STAGES:
            problems.append(f"{INDEX} producer: stage is one of {', '.join(STAGES)}")
        if not (_text(producer["run_id"]) and _text(producer["code_commit"])):
            problems.append(f"{INDEX} producer: run_id and code_commit are not blank")
    _check_image_record(index["image"], index["kind"], problems)
    base = index["base"]
    if _exact_keys(base, BASE_KEYS, f"{INDEX} base", problems):
        if base["file"] != BASE_FILE:
            problems.append(f"{INDEX} base: file is {BASE_FILE!r}")
        if not (isinstance(base["sha256"], str) and _HEX64.fullmatch(base["sha256"])):
            problems.append(f"{INDEX} base: sha256 is 64 lowercase hex digits")
        if isinstance(base["size"], bool) or not isinstance(base["size"], int):
            problems.append(f"{INDEX} base: size is a whole number")
    if not (
        isinstance(index["manifest_sha256"], str)
        and _HEX64.fullmatch(index["manifest_sha256"])
    ):
        problems.append(f"{INDEX}: manifest_sha256 is 64 lowercase hex digits")
    if index["gate_status"] != "ok":
        problems.append(f"{INDEX}: gate_status is {index['gate_status']!r}, not 'ok'")
    _exact_keys(index["product"], PRODUCT_KEYS, f"{INDEX} product", problems)
    if index["files"] != dict(FILES):
        problems.append(f"{INDEX}: files is exactly {dict(FILES)}")
    optional = index["optional"]
    if optional not in ({}, dict(OPTIONAL_FILES)):
        problems.append(f"{INDEX}: optional is {{}} or {dict(OPTIONAL_FILES)}")
        optional = {}
    if not (isinstance(index["notes"], list) and all(isinstance(n, str) for n in index["notes"])):
        problems.append(f"{INDEX}: notes is a list of texts")
    expected = {*FILES.values(), *(optional or {}).values()}
    hashes = index["sha256"]
    if not isinstance(hashes, Mapping) or set(hashes) != expected:
        problems.append(f"{INDEX}: sha256 names exactly {sorted(expected)}")
    if problems:
        raise PlainBaseError(problems)

    # the folder holds exactly its files, with their hashes
    present = {p.name for p in folder.iterdir()}
    allowed = {INDEX, BASE_FILE, *expected}
    if present - allowed:
        problems.append(f"files that do not belong: {', '.join(sorted(present - allowed))}")
    if allowed - present:
        problems.append(f"files missing: {', '.join(sorted(allowed - present))}")
    if problems:
        raise PlainBaseError(problems)
    base_path = folder / BASE_FILE
    if not base_path.is_file():
        raise PlainBaseError(f"{BASE_FILE} is not a file")
    if base_path.stat().st_size != base["size"]:
        problems.append(f"{BASE_FILE}: size {base_path.stat().st_size}, the index names {base['size']}")
    digest = sha256_file(base_path)
    if digest != base["sha256"]:
        problems.append(f"{BASE_FILE}: SHA-256 {digest}, the index names {base['sha256']}")
    for name in sorted(expected):
        digest = sha256_file(folder / name)
        if digest != hashes[name]:
            problems.append(f"{name}: SHA-256 {digest}, the index names {hashes[name]}")
    if problems:
        raise PlainBaseError(problems)

    # the files themselves
    files: dict[str, Any] = {}
    for key, name in (*FILES.items(), *(optional or {}).items()):
        files[key] = _load_object(folder / name, problems)
    if problems:
        raise PlainBaseError(problems)
    inputs = _check_gate_inputs(files["gate_inputs"], problems)
    plan = _check_lookup(files["lookup"], problems)
    beds = _check_physical(files["physical"], plan, problems)
    if inputs is not None and plan is not None:
        _check_served(inputs, plan, problems)
    if inputs is not None and isinstance(index["product"], Mapping):
        product = index["product"]
        if (product.get("stream"), product.get("component")) != (
            inputs.product.stream,
            inputs.product.component,
        ):
            problems.append(
                f"{INDEX} product: stream and component are gate_inputs.json's product"
            )
    if files["gate_record"].get("status") != "ok":
        problems.append(
            f"gate_record.json: status is {files['gate_record'].get('status')!r}, not 'ok'"
        )
    if files["d0_record"].get("run_name") == FULL_STUDY_NAME:
        problems.append(f"d0_record.json: run_name is {FULL_STUDY_NAME!r}")
    manifest = files["manifest"]
    own = manifest.get("manifest_sha256")
    if own != index["manifest_sha256"]:
        problems.append(
            "spec_manifest.json: its manifest_sha256 is not the index's manifest_sha256"
        )
    elif producer["stage"] == "d1":
        try:
            computed = spec_manifest.manifest_sha256(manifest)
        except spec_manifest.SpecManifestError as error:
            computed = f"not computable ({error})"
        if computed != own:
            problems.append(
                f"spec_manifest.json: a D1 manifest's own hash is {computed}, not {own}"
            )
    elif spec_loop_manifest_sha256(manifest) != own:
        problems.append(
            "spec_manifest.json: a spec-loop manifest_sha256 is the SHA-256 of the "
            "canonical JSON without that key"
        )
    if "base_reads" in files:
        _check_base_reads(files["base_reads"], problems)
    if problems:
        raise PlainBaseError(problems)
    assert inputs is not None and plan is not None
    return PlainBase(
        folder=folder,
        index_sha256=hashlib.sha256(index_bytes).hexdigest(),
        _index=MappingProxyType(index),
        _files=MappingProxyType(files),
        gate_inputs=inputs,
        plan=plan,
        beds=beds,
    )


# -- the writer -------------------------------------------------------------------------


def _json_source(value: Any, what: str) -> tuple[bytes, dict[str, Any]]:
    """The bytes to write for one of the copied records: a path is copied byte for byte
    (after a check that it holds one JSON object); a mapping is written as JSON."""
    if isinstance(value, (str, os.PathLike)):
        path = Path(value)
        data = path.read_bytes()
        try:
            parsed = json.loads(data.decode("utf-8"))
        except (UnicodeDecodeError, ValueError) as error:
            raise PlainBaseError(f"{what} {path}: not JSON ({error})") from None
        if not isinstance(parsed, dict):
            raise PlainBaseError(f"{what} {path}: not a JSON object")
        return data, parsed
    if not isinstance(value, Mapping):
        raise PlainBaseError(f"{what}: a mapping or the path of a JSON file")
    try:
        data = _dump(value)
    except (TypeError, ValueError) as error:
        raise PlainBaseError(f"{what}: not plain JSON ({error})") from None
    return data, json.loads(data.decode("utf-8"))


def write_plain_base(
    dest: str | os.PathLike[str],
    *,
    base_hsc: str | os.PathLike[str],
    gate_inputs: gate.GateInputs | Mapping[str, Any],
    lookup: Mapping[str, Any],
    physical: Mapping[str, Any],
    manifest: Mapping[str, Any] | str | os.PathLike[str],
    d0_record: Mapping[str, Any] | str | os.PathLike[str],
    gate_record: Mapping[str, Any] | str | os.PathLike[str],
    case_name: str,
    kind: str,
    producer: Mapping[str, Any],
    image: str | os.PathLike[str],
    product: Mapping[str, Any],
    notes: Sequence[str] = (),
    base_reads: Mapping[str, Any] | None = None,
    base_sha256: str | None = None,
    fork_root: str | os.PathLike[str] | None = None,
) -> Path:
    """Write a plain base folder at ``dest`` (which must not exist) and return it.

    The folder is written beside ``dest`` under a temporary name, checked with
    :func:`check_folder`, and only then renamed to ``dest``; on any problem nothing is
    left behind. ``base_hsc`` is hashed before the copy (and must equal ``base_sha256``
    when that is given), and the copy and the source after the copy must have the same
    hash. ``manifest``, ``d0_record`` and ``gate_record`` may be paths: their bytes are
    then copied unchanged. A ``spec_loop`` manifest without ``manifest_sha256`` gets it
    filled (the canonical rule of section 7.1). ``image`` is stored relative to
    ``fork_root`` (default: this repository) for a development case and absolute for a
    test case."""
    dest = Path(dest)
    if dest.exists():
        raise PlainBaseError(f"{dest} exists: a plain base folder is never rewritten")
    check_run_name(dest.name, "the folder name")
    if not isinstance(producer, Mapping):
        raise PlainBaseError("producer is a mapping {stage, run_id, code_commit}")
    stage = producer.get("stage")
    if not isinstance(gate_inputs, gate.GateInputs):
        problems: list[str] = []
        gate_inputs = _check_gate_inputs(gate_inputs, problems)
        if gate_inputs is None:
            raise PlainBaseError(problems)
    base_hsc = Path(base_hsc)
    image = Path(image)
    if not base_hsc.is_file():
        raise PlainBaseError(f"base_hsc {base_hsc} is not a file")
    if not image.is_file():
        raise PlainBaseError(f"image {image} is not a file")
    if kind == "development":
        root = Path(fork_root if fork_root is not None else repo_root()).resolve()
        try:
            image_text = image.resolve().relative_to(root).as_posix()
        except ValueError:
            raise PlainBaseError(
                f"the development image {image} is not inside FORK ({root})"
            ) from None
    else:
        image_text = str(image.resolve())

    manifest_bytes, manifest_data = _json_source(manifest, "manifest")
    if stage == "spec_loop" and "manifest_sha256" not in manifest_data:
        manifest_data["manifest_sha256"] = spec_loop_manifest_sha256(manifest_data)
        manifest_bytes = _dump(manifest_data)
    sources = {
        FILES["gate_inputs"]: _dump(gate_inputs.model_dump(mode="json")),
        FILES["lookup"]: _json_source(lookup, "lookup")[0],
        FILES["physical"]: _json_source(physical, "physical")[0],
        FILES["manifest"]: manifest_bytes,
        FILES["d0_record"]: _json_source(d0_record, "d0_record")[0],
        FILES["gate_record"]: _json_source(gate_record, "gate_record")[0],
    }
    optional: dict[str, str] = {}
    if base_reads is not None:
        sources[OPTIONAL_FILES["base_reads"]] = _json_source(base_reads, "base_reads")[0]
        optional = dict(OPTIONAL_FILES)

    dest.parent.mkdir(parents=True, exist_ok=True)
    temporary = dest.parent / f".{dest.name}.partial-{uuid.uuid4().hex[:12]}"
    temporary.mkdir()
    try:
        before = sha256_file(base_hsc)
        if base_sha256 is not None and before != base_sha256:
            raise PlainBaseError(
                f"base_hsc {base_hsc} has SHA-256 {before}, not the expected {base_sha256}"
            )
        shutil.copyfile(base_hsc, temporary / BASE_FILE)
        copied = sha256_file(temporary / BASE_FILE)
        after = sha256_file(base_hsc)
        if not before == copied == after:
            raise PlainBaseError(
                f"base_hsc {base_hsc} changed during the copy ({before}, copy {copied}, "
                f"after {after})"
            )
        for name, data in sources.items():
            (temporary / name).write_bytes(data)
        index = {
            "format": FORMAT,
            "case_name": case_name,
            "kind": kind,
            "producer": dict(producer),
            "image": {"path": image_text, "sha256": sha256_file(image)},
            "base": {
                "file": BASE_FILE,
                "sha256": copied,
                "size": (temporary / BASE_FILE).stat().st_size,
            },
            "manifest_sha256": manifest_data.get("manifest_sha256"),
            "gate_status": json.loads(sources[FILES["gate_record"]]).get("status"),
            "product": dict(product),
            "files": dict(FILES),
            "sha256": {name: sha256_file(temporary / name) for name in sources},
            "optional": optional,
            "notes": list(notes),
        }
        try:
            (temporary / INDEX).write_bytes(_dump(index))
        except (TypeError, ValueError) as error:
            raise PlainBaseError(f"the index is not plain JSON: {error}") from None
        check_folder(temporary)
        os.rename(temporary, dest)
    except BaseException:
        shutil.rmtree(temporary, ignore_errors=True)
        raise
    check_folder(dest)
    return dest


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


# -- the command line -------------------------------------------------------------------


def _pairs(values: Sequence[str] | None, what: str) -> dict[str, str]:
    out = {}
    for value in values or ():
        key, sep, item = value.partition("=")
        if not sep or not key or not item:
            raise PlainBaseError(f"{what} is <stream id>=<material id>, not {value!r}")
        out[key] = item
    return out


def main(argv: Sequence[str] | None = None) -> int:
    """``python -m sketch2sim.optim.plain_base check <folder>``: print the folder's
    summary as one JSON line and exit 0, or the problems and exit 7.
    ``... export-d1 --d1 D --d0 D --dest D --image P --product-stream S --product-component
    C --feed S=M [--feed ...] [--credited S ...] --design-basis P --registry P --workbook
    P [--case-name N] [--fork-root R]``: write a plain base folder from a D1 folder."""
    import argparse
    import sys

    parser = argparse.ArgumentParser(prog="python -m sketch2sim.optim.plain_base")
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check", help="check a plain base folder")
    check.add_argument("folder", type=Path)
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
    if args.command == "export-d1":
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
        except PlainBaseError as error:
            for problem in error.problems:
                print(f"refused: {problem}", file=sys.stderr)
            return 7
        args = argparse.Namespace(command="check", folder=folder)
    if args.command == "check":
        try:
            base = check_folder(args.folder)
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
    return 2  # pragma: no cover - argparse refuses any other command


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
