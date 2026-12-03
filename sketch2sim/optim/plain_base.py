"""The plain base folder: one gated base case and the plain inputs a search needs.

Sprint brief A-S1, section 7.1 (``docs/optimization/sprint/BASE_FOLDER.md``, binding for
every stream once pushed). One folder, never edited after writing:

* ``base.hsc``, the gated, saved base case;
* ``plain_base.json``, the index (:data:`INDEX_KEYS`);
* ``gate_inputs.json``, ``lookup.json``, ``physical.json``, ``spec_manifest.json``,
  ``d0_record.json``, ``gate_record.json`` (:data:`FILES`);
* ``base_reads.json`` (optional).

:func:`write_plain_base` writes one (the spec loop of stream B-S1 calls it; the bench
exporter of D1 folders calls it); :func:`check_folder` reads one back and refuses it on any
problem (a changed hash, a missing or unknown key, a gate status other than ``ok``, a
search and a reporting settings set that name different members, the full-study run
name ...). :meth:`PlainBase.lookup_plan` gives the two fields that
``base_lookup.case_lookup`` reads (``lookup_names`` and ``column``).

The exporter of accepted D1 folders (bench) is ``plain_base_bench.export_from_d1``.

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
from dataclasses import dataclass, field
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
    "check_folder",
    "export_chain",
    "check_run_name",
    "code_identity",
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

OPTIONAL_FILES: Mapping[str, str] = MappingProxyType(
    {
        "base_reads": "base_reads.json",
        "acceptance": "acceptance.json",
        "handover": "handover.json",
    }
)
"""The optional entries of ``plain_base.json`` and their fixed file names. A base made
by the chain (``producer.stage`` ``"spec_loop"``) needs ``acceptance`` and ``handover``
(STRUCTURE.md, 4.8, change 2)."""

CHAIN_STAGE = "spec_loop"
CHAIN_FILES: tuple[str, ...] = ("acceptance", "handover")
ACCEPTANCE_FORMAT = "s2s-acceptance-1"
HANDOVER_FORMAT = "s2s-handover-1"
HANDOVER_KEYS: tuple[str, ...] = (
    "format",
    "book",
    "label",
    "remark",
    "chain",
    "attempts",
    "choices",
    "values",
    "origin_counts",
    "fallbacks",
)
HANDOVER_REMOVED = "d0_removed_energy_streams"
"""The key of ``handover.json`` that names each energy stream D0 removed with a
substitution of its closed list (amendment 23, R40): a list of ``{unit_id, member, to,
energy_streams, adiabatic}``, one per substitution of the D0 record's
``completion.substitute_units`` whose ``removed.energy_streams`` is not empty, in the
record's order; ``adiabatic`` is true when every energy-stream term of the substitution's
invariant says that no energy stream is attached (a reactor built as adiabatic beds).
Optional to the check, so that a base exported before it stays valid; every export
writes it."""

HANDOVER_CHAIN_KEYS: tuple[str, ...] = (
    "chain_run_id",
    "code_commit",
    "user_sheet",
    "fork_input_sha256",
    "basis_block_sha256",
    "write_log_sha256",
    "llm_calls_sha256",
    "model_pin_sha256",
    "fork_written_by",
    "fork_code_commit",
    "fork_source_folder",
)
HANDOVER_SHEET_KEYS: tuple[str, ...] = ("answers_sha256", "reactions_sha256", "workbook_sha256")
CHOICE_KEYS: tuple[str, ...] = ("what", "value", "reason", "call_id")
VALUE_KEYS: tuple[str, ...] = (
    "object_kind",
    "object_name",
    "member",
    "value",
    "unit",
    "source",
    "ref",
)
FALLBACK_KEYS: tuple[str, ...] = ("agent", "call_id", "reason")
BOOKS: tuple[str, ...] = ("closed", "open")
LABEL_OPEN = "open-book run"
LABEL_DEVELOPMENT = "case study developed with access"
"""The labels that code gives a chain base (STRUCTURE.md, 4.8): "open-book run" when the
book is open; else this one for a development case; none for a test case."""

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
BED_OPTIONAL_KEYS: tuple[str, ...] = ("volume_m3",)
"""``volume_m3``: the bed volume as the chain's reaction step wrote and read it back
(STRUCTURE.md, 4.6 and 4.8, change 4); the cost estimate reads it."""

FULL_STUDY_NAME = "cs4_full_study"
"""The run name that switches the metrics engine to the full-study engine
(``metrics_engine.full_study_selected``): no plain base and no launcher run uses it."""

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
    volume_m3: float | None = None


@dataclass(frozen=True)
class LookupPlan:
    """What ``base_lookup.case_lookup`` reads of a base folder: the names it serves by
    object word, and the column (for the column's energy streams)."""

    lookup_names: Mapping[str, frozenset[str]]
    column: str | None
    energy_columns: Mapping[str, str] = field(default_factory=dict)
    """each column energy stream's own column, where it is not ``column``: only the
    acceptance checker's plan names it, after its read of each column's flowsheet
    (amendment 23, 23.11, item 3, R6 (b)); a base folder's ``lookup.json`` holds one
    column and no such map"""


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
        if not isinstance(bed, Mapping):
            problems.append(f"{at}: not a JSON object")
            continue
        listed = {k: bed[k] for k in bed if k not in BED_OPTIONAL_KEYS}
        if not _exact_keys(listed, BED_KEYS, at, problems):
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
        volume = bed.get("volume_m3")
        if "volume_m3" in bed and not (_number(volume) and volume > 0):
            problems.append(f"{at}: volume_m3 is a finite number above 0")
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
                    float(volume) if volume is not None else None,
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


def _check_acceptance(data: Any, base_sha256: str, problems: list[str]) -> None:
    """``acceptance.json``, the checker's byte copy: accepted and searchable, its inputs
    checked ``ok`` (amendment 21A, 21A.6, R10), and of this ``base.hsc``."""
    where = OPTIONAL_FILES["acceptance"]
    if not isinstance(data, Mapping):
        problems.append(f"{where}: a JSON object")
        return
    if data.get("format") != ACCEPTANCE_FORMAT:
        problems.append(f"{where}: format is {ACCEPTANCE_FORMAT!r}")
    if data.get("accepted") is not True:
        problems.append(f"{where}: accepted is not true")
    # amendment 21A, 21A.6, R10: a base is the checker's exit 0 on the chain's own inputs
    if data.get("searchable") is not True:
        problems.append(f"{where}: searchable is not true")
    if (data.get("inputs") or {}).get("inputs_check") != "ok":
        problems.append(f"{where}: inputs.inputs_check is not 'ok'")
    case = data.get("case")
    if not isinstance(case, Mapping) or case.get("sha256") != base_sha256:
        problems.append(f"{where}: case.sha256 is not the SHA-256 of {BASE_FILE}")


def _hex64(value: Any) -> bool:
    return isinstance(value, str) and _HEX64.fullmatch(value) is not None


def _removals(value: Any) -> bool:
    """Whether ``value`` has the form of :data:`HANDOVER_REMOVED`."""
    return isinstance(value, list) and all(
        isinstance(e, Mapping)
        and set(e) == {"unit_id", "member", "to", "energy_streams", "adiabatic"}
        and _text(e["unit_id"])
        and (e["member"] is None or _text(e["member"]))
        and isinstance(e["to"], list)
        and all(_text(t) for t in e["to"])
        and isinstance(e["energy_streams"], list)
        and bool(e["energy_streams"])
        and all(_text(s) for s in e["energy_streams"])
        and isinstance(e["adiabatic"], bool)
        for e in value
    )


def removed_energy_streams(
    d0_record: Any, problems: list[str] | None = None
) -> list[dict[str, Any]]:
    """Each substitution of the D0 record that removed an energy stream, in the form of
    :data:`HANDOVER_REMOVED`. A record with no ``completion.substitute_units`` asked for no
    substitution. A substitution whose record names no ``removed.energy_streams`` list is a
    problem (appended to ``problems``, else refused): the note would otherwise say that D0
    removed none."""
    completion = d0_record.get("completion") if isinstance(d0_record, Mapping) else None
    entries = completion.get("substitute_units") if isinstance(completion, Mapping) else None
    out: list[dict[str, Any]] = []
    missing: list[str] = []
    for entry in entries if isinstance(entries, list) else ():
        removed = entry.get("removed") if isinstance(entry, Mapping) else None
        streams = removed.get("energy_streams") if isinstance(removed, Mapping) else None
        if not isinstance(streams, list):
            unit = entry.get("unit_id") if isinstance(entry, Mapping) else None
            missing.append(
                f"the D0 record's substitution of {unit!r} names no removed.energy_streams list"
            )
            continue
        if not streams:
            continue
        terms = [
            t
            for t in entry.get("invariant") or ()
            if isinstance(t, Mapping)
            and t.get("kind") == "structure"
            and t.get("form") == "energy_stream"
        ]
        out.append(
            {
                "unit_id": str(entry.get("unit_id")),
                "member": entry.get("member"),
                "to": [str(t) for t in entry.get("to") or ()],
                "energy_streams": [str(s) for s in streams],
                "adiabatic": bool(terms) and not any(t.get("attached") for t in terms),
            }
        )
    if missing:
        if problems is None:
            raise PlainBaseError(missing)
        problems.extend(missing)
    return out


def _check_handover(data: Any, kind: Any, problems: list[str]) -> None:
    """``handover.json`` against STRUCTURE.md, 4.8: every field, its type, and the label
    that code gives from ``book`` and the case's kind."""
    where = OPTIONAL_FILES["handover"]
    # the removals of D0 (amendment 23, R40) are optional: a base exported before them
    core = (
        {k: v for k, v in data.items() if k != HANDOVER_REMOVED}
        if isinstance(data, Mapping)
        else data
    )
    if not _exact_keys(core, HANDOVER_KEYS, where, problems):
        return
    if HANDOVER_REMOVED in data and not _removals(data[HANDOVER_REMOVED]):
        problems.append(
            f"{where}: {HANDOVER_REMOVED} is not a list of "
            "{unit_id, member, to, energy_streams, adiabatic}"
        )
    if data["format"] != HANDOVER_FORMAT:
        problems.append(f"{where}: format is {HANDOVER_FORMAT!r}")
    if data["book"] not in BOOKS:
        problems.append(f"{where}: book is one of {', '.join(BOOKS)}")
    if data["book"] == "open":
        want = LABEL_OPEN
    elif kind == "development":
        want = LABEL_DEVELOPMENT
    else:
        want = None
    if data["label"] != want:
        problems.append(
            f"{where}: label is {want!r} for book {data['book']!r} and kind {kind!r}"
        )
    if data["remark"] is not None and not _text(data["remark"]):
        problems.append(f"{where}: remark is a text or null")
    chain = data["chain"]
    if _exact_keys(chain, HANDOVER_CHAIN_KEYS, f"{where} chain", problems):
        for key in ("chain_run_id", "code_commit", "fork_written_by"):
            if not _text(chain[key]):
                problems.append(f"{where} chain: {key} is not blank")
        for key in (
            "fork_input_sha256",
            "basis_block_sha256",
            "write_log_sha256",
            "llm_calls_sha256",
            "model_pin_sha256",
        ):
            if not _hex64(chain[key]):
                problems.append(f"{where} chain: {key} is 64 lowercase hex digits")
        for key in ("fork_code_commit", "fork_source_folder"):
            if chain[key] is not None and not _text(chain[key]):
                problems.append(f"{where} chain: {key} is a text or null")
        sheet = chain["user_sheet"]
        if _exact_keys(sheet, HANDOVER_SHEET_KEYS, f"{where} chain.user_sheet", problems):
            for key in ("answers_sha256", "workbook_sha256"):
                if not _hex64(sheet[key]):
                    problems.append(
                        f"{where} chain.user_sheet: {key} is 64 lowercase hex digits"
                    )
            if sheet["reactions_sha256"] is not None and not _hex64(sheet["reactions_sha256"]):
                problems.append(
                    f"{where} chain.user_sheet: reactions_sha256 is a SHA-256 or null"
                )
    if not isinstance(data["attempts"], Mapping):
        problems.append(f"{where}: attempts is an object")
    for key, keys in (
        ("choices", CHOICE_KEYS),
        ("values", VALUE_KEYS),
        ("fallbacks", FALLBACK_KEYS),
    ):
        entries = data[key]
        if not isinstance(entries, list):
            problems.append(f"{where}: {key} is a list")
            continue
        for index, entry in enumerate(entries):
            _exact_keys(entry, keys, f"{where} {key}[{index}]", problems)
    counts = data["origin_counts"]
    if not isinstance(counts, Mapping) or not all(
        _text(k) and isinstance(v, int) and not isinstance(v, bool) and v >= 0
        for k, v in counts.items()
    ):
        problems.append(f"{where}: origin_counts maps an origin to a whole number")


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
    def acceptance(self) -> dict[str, Any] | None:
        """The checker's ``acceptance.json`` (a chain base), or None (a bench base)."""
        data = self._files.get("acceptance")
        return None if data is None else copy.deepcopy(data)

    @property
    def handover(self) -> dict[str, Any] | None:
        """The hand-over note ``handover.json`` (a chain base), or None (a bench base)."""
        data = self._files.get("handover")
        return None if data is None else copy.deepcopy(data)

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
        """The ``lookup_names`` / ``column`` plan for ``base_lookup.case_lookup``."""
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


def balance_only(record: Any) -> bool:
    """Whether a gate record fails on the label ``balance`` alone (``ACCEPTANCE.md``,
    section 3, point 4, and section 8, entry 5: Haochen's word of 2 Dec, about 16:50, option
    (a); amendment 18, K7). Its status is ``failed`` and its label ``balance``, so by the
    gate's precedence (``gate.LABEL_PRECEDENCE``) no label before ``balance`` applies; and
    neither label after it does: the pin's purity is not read as unmet
    (``hidden.purity_spec_met`` is not False: ``spec_not_met``) and the product flow is not
    ``gate.no_product`` (``no_product``). Such a base is taken by :func:`check_folder`, by
    ``export`` and by the search; the label stays in its records, to be counted."""
    if not isinstance(record, Mapping):
        return False
    if record.get("status") != "failed" or record.get("failure_label") != "balance":
        return False
    hidden = record.get("hidden") if isinstance(record.get("hidden"), Mapping) else {}
    if hidden.get("purity_spec_met") is False:
        return False
    flow = hidden.get("product_flow_kgmole_h")
    if isinstance(flow, (int, float)) and not isinstance(flow, bool) and gate.no_product(flow):
        return False
    return True


def check_folder(path: str | os.PathLike[str]) -> PlainBase:
    """Read a plain base folder and check all of it; raise :class:`PlainBaseError` with
    every problem found. Its gate record reads ``ok``, or fails on the label ``balance``
    alone (:func:`balance_only`), and the index's ``gate_status`` is that record's status."""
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
    if index["gate_status"] not in ("ok", "failed"):
        problems.append(f"{INDEX}: gate_status is {index['gate_status']!r}, not 'ok'")
    # "failed" is decided with the gate record below: only a gate that fails on the label
    # "balance" alone is taken (balance_only; ACCEPTANCE.md, section 3, point 4)
    _exact_keys(index["product"], PRODUCT_KEYS, f"{INDEX} product", problems)
    if index["files"] != dict(FILES):
        problems.append(f"{INDEX}: files is exactly {dict(FILES)}")
    optional = index["optional"]
    if not isinstance(optional, Mapping) or any(
        OPTIONAL_FILES.get(key) != name for key, name in optional.items()
    ):
        problems.append(
            f"{INDEX}: optional maps some of {', '.join(OPTIONAL_FILES)} to their names "
            f"{dict(OPTIONAL_FILES)}"
        )
        optional = {}
    elif isinstance(producer, Mapping) and producer.get("stage") == CHAIN_STAGE:
        lacking = [key for key in CHAIN_FILES if key not in optional]
        if lacking:
            problems.append(
                f"{INDEX}: a base made by the chain (stage {CHAIN_STAGE}) needs "
                + " and ".join(OPTIONAL_FILES[k] for k in lacking)
            )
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
    record = files["gate_record"]
    if record.get("status") != "ok" and not balance_only(record):
        problems.append(
            f"gate_record.json: status is {record.get('status')!r}, not 'ok'"
            + (
                f" (its label {record.get('failure_label')!r}: a failed gate is taken only on "
                "the label 'balance' alone)"
                if record.get("status") == "failed"
                else ""
            )
        )
    if index["gate_status"] != record.get("status"):
        problems.append(
            f"{INDEX}: gate_status is {index['gate_status']!r}, but gate_record.json's "
            f"status is {record.get('status')!r}"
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
    if "acceptance" in files:
        _check_acceptance(files["acceptance"], base["sha256"], problems)
    if "handover" in files:
        _check_handover(files["handover"], index["kind"], problems)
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
    gate_inputs: gate.GateInputs | Mapping[str, Any] | str | os.PathLike[str],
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
    acceptance: Mapping[str, Any] | str | os.PathLike[str] | None = None,
    handover: Mapping[str, Any] | str | os.PathLike[str] | None = None,
) -> Path:
    """Write a plain base folder at ``dest`` (which must not exist) and return it.

    The folder is written beside ``dest`` under a temporary name, checked with
    :func:`check_folder`, and only then renamed to ``dest``; on any problem nothing is
    left behind. ``base_hsc`` is hashed before the copy (and must equal ``base_sha256``
    when that is given), and the copy and the source after the copy must have the same
    hash. ``manifest``, ``d0_record``, ``gate_record`` and ``gate_inputs`` may be paths:
    their bytes are then copied unchanged (``gate_inputs`` after its check as
    ``gate.GateInputs``; amendment 21A, 21A.6, R7 (3)). A ``spec_loop`` manifest without ``manifest_sha256`` gets it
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
    gate_inputs_bytes = None
    if isinstance(gate_inputs, (str, os.PathLike)):  # copied byte for byte
        gate_inputs_bytes, gate_inputs = _json_source(gate_inputs, "gate_inputs")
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
        FILES["gate_inputs"]: gate_inputs_bytes
        if gate_inputs_bytes is not None
        else _dump(gate_inputs.model_dump(mode="json")),
        FILES["lookup"]: _json_source(lookup, "lookup")[0],
        FILES["physical"]: _json_source(physical, "physical")[0],
        FILES["manifest"]: manifest_bytes,
        FILES["d0_record"]: _json_source(d0_record, "d0_record")[0],
        FILES["gate_record"]: _json_source(gate_record, "gate_record")[0],
    }
    optional: dict[str, str] = {}
    for key, value in (
        ("base_reads", base_reads),
        ("acceptance", acceptance),
        ("handover", handover),
    ):
        if value is not None:
            sources[OPTIONAL_FILES[key]] = _json_source(value, key)[0]
            optional[key] = OPTIONAL_FILES[key]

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


# -- the general exporter of a chain run (STRUCTURE.md, 3.1 point 7, 3.3 and 4.8) -------------


BASE_DIR = "base"
"""The base folder inside a chain run folder."""


def _greatest(stage_dir: Path, complete: Any) -> Path | None:
    """The complete result with the greatest run id (a run id begins with a UTC time
    stamp; folder times are never used)."""
    if not stage_dir.is_dir():
        return None
    runs = sorted((p for p in stage_dir.iterdir() if p.is_dir()), key=lambda p: p.name, reverse=True)
    return next((p for p in runs if complete(p)), None)


def _json_or_none(path: Path) -> Any:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    out = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        if raw.strip():
            item = json.loads(raw)
            if isinstance(item, dict):
                out.append(item)
    return out


def _accepted(folder: Path) -> bool:
    data = _json_or_none(folder / OPTIONAL_FILES["acceptance"])
    return isinstance(data, dict) and data.get("accepted") is True


def _label(book: str, kind: str) -> str | None:
    if book == "open":
        return LABEL_OPEN
    return LABEL_DEVELOPMENT if kind == "development" else None


def _values_of(write_log: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Per (object_kind, object_name, member): the last write-log line with ``ok`` and
    ``read_back_ok`` true (STRUCTURE.md 4.8, ``values``)."""
    last: dict[tuple[Any, Any, Any], dict[str, Any]] = {}
    for line in write_log:
        if line.get("ok") is True and line.get("read_back_ok") is True:
            key = (line.get("object_kind"), line.get("object_name"), line.get("member"))
            last[key] = {k: line.get(k) for k in VALUE_KEYS}
    return list(last.values())


def _choices_of(basis_block: Mapping[str, Any], loop: Path) -> list[dict[str, Any]]:
    """The reported agent choices: the basis block's, then the parameters of each general
    step that the build's step records hold (the condenser temperature, the first bed
    volume ...)."""
    choices = [
        {k: c.get(k) for k in CHOICE_KEYS}
        for c in basis_block.get("choices") or ()
        if isinstance(c, Mapping)
    ]
    steps = loop / "steps"
    for path in sorted(steps.glob("*.json")) if steps.is_dir() else ():
        record = _json_or_none(path)
        if not isinstance(record, dict) or record.get("by") not in ("llm", "builder"):
            continue
        for name, value in (record.get("params") or {}).items():
            choices.append(
                {
                    "what": f"{record.get('step')}: {name}",
                    "value": value,
                    "reason": record.get("reason"),
                    "call_id": record.get("call_id"),
                }
            )
    return choices


def _fallbacks_of(agents: Path) -> list[dict[str, Any]]:
    """Every agent call of the chain run that took its labelled fallback (the harness's
    records ``<agent>_<call_id>.json``)."""
    out = []
    for path in sorted(agents.glob("*.json")) if agents.is_dir() else ():
        record = _json_or_none(path)
        if isinstance(record, dict) and record.get("call_id") and record.get("source") == "fallback":
            out.append(
                {
                    "agent": record.get("agent"),
                    "call_id": record.get("call_id"),
                    "reason": record.get("fallback_reason"),
                }
            )
    return out


def export_chain(
    run_folder: str | os.PathLike[str],
    *,
    case: str,
    kind: str,
    image: str | os.PathLike[str],
    answers: str | os.PathLike[str],
    workbook: str | os.PathLike[str],
    reactions: str | os.PathLike[str] | None = None,
    fork_root: str | os.PathLike[str] | None = None,
) -> Path:
    """Write ``<run folder>/base/`` from the chain's accepted result (stage ``export``).

    It runs only after the checker's exit 0: the newest ``accept/<run_id>/`` whose
    ``acceptance.json`` reads accepted and searchable. It takes ``gate_inputs.json`` and
    ``gate_record.json`` from there, never the builder's, and the other parts from the
    export folder of the build result that the checker judged. Before it writes, it hashes
    the files of links 1, 2, 4, 6, 7 and 12 again and refuses when one differs from what
    the earlier stages recorded (STRUCTURE.md, 3.3); it takes no hash from a file that only
    its own flags name. It writes ``handover.json`` (4.8): ``book`` and ``remark`` from
    ``run_case_command.json``, ``label`` by code, ``chain``, ``attempts`` from
    ``status.jsonl``, ``choices``, ``values`` from the write log, ``origin_counts``,
    ``fallbacks`` from the agents' records."""
    run = Path(run_folder)
    dest = run / BASE_DIR
    problems: list[str] = []
    if dest.exists():
        raise PlainBaseError(f"{dest} exists: a base folder is never rewritten")
    if kind not in KINDS:
        raise PlainBaseError(f"--kind is one of {', '.join(KINDS)}")
    accept = _greatest(run / "accept", _accepted)
    if accept is None:
        raise PlainBaseError(f"{run / 'accept'}: no accepted result: export runs only after the checker's exit 0")
    acceptance = _json_or_none(accept / OPTIONAL_FILES["acceptance"])
    if acceptance.get("searchable") is not True:
        raise PlainBaseError(
            f"{accept}: accepted, not searchable (the gate with the pin did not pass): no export"
        )
    acc_inputs = acceptance.get("inputs") or {}
    if acc_inputs.get("inputs_check") == "bench":
        raise PlainBaseError(f"{accept}: a bench check is never exported")
    loop = run / "loop" / str(acc_inputs.get("build_run_id"))
    export = loop / "export"
    for path in (
        accept / "accepted.hsc",
        accept / "gate_inputs.json",
        accept / "gate_record.json",
        export / FILES["lookup"],
        export / FILES["physical"],
        export / FILES["manifest"],
        loop / "write_log.jsonl",
        run / "fork" / "fork_input.json",
        run / "run_case_command.json",
        run / "status.jsonl",
        run / "freeze_check.txt",
        run / "agents" / "llm_calls.jsonl",
        run / "agents" / "model_pin.json",
    ):
        if not path.is_file():
            problems.append(f"missing: {path}")
    d0_dir = _greatest(run / "d0", lambda p: (p / "d0_record.json").is_file())
    basis_dir = _greatest(run / "basis", lambda p: (p / "basis_block.json").is_file())
    if d0_dir is None:
        problems.append(f"{run / 'd0'}: no D0 record")
    if basis_dir is None:
        problems.append(f"{run / 'basis'}: no basis block")
    if problems:
        raise PlainBaseError(problems)
    d0_path, basis_path = d0_dir / "d0_record.json", basis_dir / "basis_block.json"
    d0_record, basis_block = _json_or_none(d0_path) or {}, _json_or_none(basis_path) or {}
    fork_input = _json_or_none(run / "fork" / "fork_input.json") or {}
    command = _json_or_none(run / "run_case_command.json") or {}
    command_inputs = command.get("inputs") or {}
    # link 1: the drawing
    image_sha = sha256_file(image)
    freeze = (run / "freeze_check.txt").read_text(encoding="utf-8")
    if f"sha256 {image_sha}" not in freeze:
        problems.append("link 1: the drawing's SHA-256 is not in freeze_check.txt")
    if (fork_input.get("image") or {}).get("sha256") != image_sha:
        problems.append("link 1: fork_input.json names another drawing")
    # link 2: the user sheet, against run_case_command.json, the basis block and the checker
    sheet = {
        "answers": sha256_file(answers),
        "workbook": sha256_file(workbook),
        "reactions": sha256_file(reactions) if reactions is not None else None,
    }
    for name, digest in (("image", image_sha), *sheet.items()):
        recorded = (command_inputs.get(name) or {}).get("sha256")
        if digest is not None and recorded != digest:
            problems.append(f"link 2: run_case_command.json records another {name}")
    basis_inputs = basis_block.get("inputs") or {}
    for name in ("answers", "reactions"):  # the block's names (B-S2): <name>_sha256, null when absent
        if basis_inputs.get(f"{name}_sha256") != sheet[name]:
            problems.append(f"link 2: the basis block was made from another {name}")
    if acc_inputs.get("answers_sha256") != sheet["answers"]:
        problems.append("link 2: the checker judged with another answers file")
    if acc_inputs.get("d0_record_sha256") != sha256_file(d0_path):
        problems.append("the checker judged another D0 record")
    # link 4: the basis block, as D0 read it
    try:
        from sketch2sim.optim.completion_run import read_block

        canonical = read_block(basis_block.get("block") or {}).sha256
    except Exception as error:  # noqa: BLE001 - named, then refused
        canonical = f"unreadable ({type(error).__name__}: {error})"
    recorded_block = ((d0_record.get("inputs") or {}).get("hashes") or {}).get("completion_block")
    if canonical != recorded_block:
        problems.append("link 4: the D0 record was made from another basis block")
    if acc_inputs.get("basis_block_sha256") != sha256_file(basis_path):
        problems.append("link 4: the checker judged another basis block")
    # link 6: the write log; link 7: the accepted case
    write_log_path = loop / "write_log.jsonl"
    if acc_inputs.get("write_log_sha256") != sha256_file(write_log_path):
        problems.append("link 6: the write log changed after the check")
    case_sha = (acceptance.get("case") or {}).get("sha256")
    if case_sha != sha256_file(accept / "accepted.hsc"):
        problems.append("link 7: accepted.hsc is not the case the checker saved")
    # the energy streams that D0 removed (amendment 23, R40)
    removals = removed_energy_streams(d0_record, problems)
    if problems:
        raise PlainBaseError(problems)
    # the hand-over note
    book = command.get("book") or "closed"
    write_log = _jsonl(write_log_path)
    values = _values_of(write_log)
    counts: dict[str, int] = {}
    for value in values:
        counts[str(value.get("source"))] = counts.get(str(value.get("source")), 0) + 1
    attempts: dict[str, list[dict[str, Any]]] = {}
    for line in _jsonl(run / "status.jsonl"):
        attempts.setdefault(str(line.get("stage")), []).append(
            {"run_id": line.get("run_id"), "exit": line.get("exit_code")}
        )
    gate_inputs = _json_or_none(accept / "gate_inputs.json") or {}
    product_entry = (_json_or_none(Path(answers)) or {}).get("product") or {}
    handover = {
        "format": HANDOVER_FORMAT,
        "book": book,
        "label": _label(book, kind),
        "remark": command.get("remark"),
        "chain": {
            "chain_run_id": run.name,
            "code_commit": command.get("commit"),
            "user_sheet": {
                "answers_sha256": sheet["answers"],
                "reactions_sha256": sheet["reactions"],
                "workbook_sha256": sheet["workbook"],
            },
            "fork_input_sha256": sha256_file(run / "fork" / "fork_input.json"),
            "basis_block_sha256": sha256_file(basis_path),
            "write_log_sha256": sha256_file(write_log_path),
            "llm_calls_sha256": sha256_file(run / "agents" / "llm_calls.jsonl"),
            "model_pin_sha256": sha256_file(run / "agents" / "model_pin.json"),
            "fork_written_by": fork_input.get("written_by"),
            "fork_code_commit": fork_input.get("code_commit"),
            "fork_source_folder": command.get("fork_from"),
        },
        "attempts": attempts,
        "choices": _choices_of(basis_block, loop),
        "values": values,
        "origin_counts": counts,
        "fallbacks": _fallbacks_of(run / "agents"),
        HANDOVER_REMOVED: removals,
    }
    reads = export / OPTIONAL_FILES["base_reads"]
    return write_plain_base(
        dest,
        base_hsc=accept / "accepted.hsc",
        base_sha256=case_sha,
        gate_inputs=accept / "gate_inputs.json",
        lookup=export / FILES["lookup"],
        physical=export / FILES["physical"],
        manifest=export / FILES["manifest"],
        d0_record=d0_path,
        gate_record=accept / "gate_record.json",
        case_name=case,
        kind=kind,
        producer={
            "stage": CHAIN_STAGE,
            "run_id": loop.name,
            "code_commit": command.get("commit") or "",
        },
        image=image,
        product={
            "stream_id": product_entry.get("stream"),
            "stream": (gate_inputs.get("product") or {}).get("stream"),
            "component": (gate_inputs.get("product") or {}).get("component"),
        },
        notes=[f"exported by export-chain from {accept.name} (checker) and {loop.name} (build)"],
        base_reads=reads if reads.is_file() else None,
        acceptance=accept / OPTIONAL_FILES["acceptance"],
        handover=handover,
        fork_root=fork_root,
    )


# -- the command line -------------------------------------------------------------------


def main(argv: Sequence[str] | None = None) -> int:
    """``python -m sketch2sim.optim.plain_base check <folder>``: print the folder's
    summary as one JSON line and exit 0, or the problems and exit 7.
    ``... export-chain --run-folder DIR --case LABEL --kind development --image PNG
    --answers JSON --workbook XLSX [--reactions JSON] [--fork-root R]``: write the chain's
    base folder ``<run folder>/base`` (:func:`export_chain`), then check it the same way.
    The bench exporter of D1 folders is ``python -m sketch2sim.optim.plain_base_bench
    export-d1``."""
    import argparse
    import sys

    parser = argparse.ArgumentParser(prog="python -m sketch2sim.optim.plain_base")
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check", help="check a plain base folder")
    check.add_argument("folder", type=Path)
    export = commands.add_parser("export-chain", help="write a chain run's base folder")
    export.add_argument("--run-folder", type=Path, required=True)
    export.add_argument("--case", required=True)
    export.add_argument("--kind", choices=KINDS, required=True)
    for flag in ("--image", "--answers", "--workbook"):
        export.add_argument(flag, type=Path, required=True)
    export.add_argument("--reactions", type=Path)
    export.add_argument("--fork-root", type=Path)
    args = parser.parse_args(argv)
    if args.command == "export-chain":
        try:
            folder = export_chain(
                args.run_folder,
                case=args.case,
                kind=args.kind,
                image=args.image,
                answers=args.answers,
                workbook=args.workbook,
                reactions=args.reactions,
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
