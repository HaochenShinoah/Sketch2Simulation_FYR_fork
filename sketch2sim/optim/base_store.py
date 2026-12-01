"""Versioned D0–D1.2 identity and exclusive storage of a verified base-case bundle."""

from __future__ import annotations

import hashlib
import ntpath
import os
import re
import tempfile
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath

from . import completion, completion_run
from .m2_driver import BaseBinding
from .m2_invocation import require, safe, stable_reader
from .spec_manifest import canonical_json


def _sha(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _name(value):
    require(
        isinstance(value, str) and value.strip(), "missing equipment or stream name"
    )
    return value


def _distinct(names, what):
    values = [_name(value).casefold() for value in names]
    require(len(values) == len(set(values)), f"ambiguous {what}")


def resolved_names(unit_view: dict, topology: dict, material_streams: list) -> dict:
    """Resolve the original fork's names with D0's rules before physical completion."""
    for unit in unit_view["units_unit_view"]:
        _name(unit["unit_id"])
        _name(unit.get("unit_name", unit["unit_id"]))
        for stream in (
            *(unit.get("streams_in") or []),
            *(unit.get("streams_out") or []),
        ):
            _name(stream["id"])
            _name(stream.get("name", stream["id"]))
    graph = completion.ir_graph(unit_view)
    energy = completion_run.topology_energy(topology)
    require(isinstance(material_streams, list), "missing opening material-stream list")
    _distinct(material_streams, "opening stream names")
    _distinct(graph.units, "unit IDs")
    _distinct(graph.streams, "stream IDs")
    names = completion.name_map(graph, topology["units"], energy, material_streams)
    _distinct(names.units.values(), "resolved equipment names")
    _distinct(
        [value.hysys_name for value in names.streams.values()] + list(names.unclaimed),
        "resolved stream names",
    )
    require(
        set(names.units) == set(topology["units"])
        and all(
            value.hysys_name in material_streams for value in names.streams.values()
        ),
        "resolved equipment/stream inventory differs from the opening sources",
    )
    return {
        "units": [[key, names.units[key]] for key in sorted(names.units)],
        "streams": [
            [key, names.streams[key].hysys_name, names.streams[key].rule]
            for key in sorted(names.streams)
        ],
        "unattached": sorted(names.unattached),
        "unclaimed": sorted(names.unclaimed),
    }


def _key(fork_sha, names, manifest_sha, d0_version, d1_version):
    require(
        all(
            isinstance(s, str) and re.fullmatch(r"[0-9a-f]{64}", s)
            for s in (fork_sha, manifest_sha)
        )
        and all(isinstance(v, str) and v.strip() for v in (d0_version, d1_version)),
        "missing base-key digest or build version",
    )
    return {
        "key_format": 1,
        "fork_case_sha256": fork_sha,
        "name_map_sha256": _sha(canonical_json(names)),
        "manifest_sha256": manifest_sha,
        "build_version": {
            "d0_version": d0_version,
            "d1_version": d1_version,
            "d12_mode": "absent",
        },
    }


@dataclass(frozen=True)
class StoredBase:
    """Location of the verified copies and the M2 binding to their actual producer."""

    directory: Path
    binding: BaseBinding

    @property
    def base_key(self) -> str:
        return self.binding.base_case_id


@dataclass(frozen=True)
class _Bundle:
    key: dict
    custody: dict
    outputs: dict[str, bytes]

    @property
    def digest(self):
        return _sha(canonical_json(self.key))

    def files(self):
        index = {
            "base_case_id": self.digest,
            "key": self.key,
            "custody": self.custody,
            "outputs": {
                name: {"size": len(data), "sha256": _sha(data)}
                for name, data in self.outputs.items()
            },
        }
        return {**self.outputs, "custody.json": canonical_json(index) + b"\n"}


def _study(runs_root, run_name):
    require(
        isinstance(run_name, str)
        and run_name.strip() == run_name
        and run_name
        and run_name not in (".", "..")
        and not re.search(r'[<>:"/\\|?*\x00-\x1f]', run_name)
        and not run_name.endswith(".")
        and not (
            ntpath.isreserved(run_name)
            if hasattr(ntpath, "isreserved")
            else PureWindowsPath(run_name).is_reserved()
        ),
        "unsafe study name",
    )
    lower = run_name.casefold()
    require(
        lower != "cs4_first_e1_run6"
        and not lower.startswith(("first_e1_host_run6", "cs4-first-e1-only-")),
        "first-E1-only evidence cannot be bound to a permanent study",
    )
    study = safe(runs_root / run_name)
    require(study.is_dir(), "the named C0 study directory must exist")
    return study


def _verified(directory, expected):
    safe(directory)
    require(directory.is_dir(), "permanent base has not been published")
    require(
        {item.name for item in directory.iterdir()} == set(expected),
        "incomplete or conflicting permanent base contents",
    )
    with ExitStack() as held:
        for name, wanted in expected.items():
            stream = held.enter_context(stable_reader(directory / name))
            require(stream.read() == wanted, f"conflicting permanent base file: {name}")


def _write_files(directory, files):
    for name, data in files.items():
        with safe(directory / name).open("xb") as out:
            out.write(data)
            out.flush()
            os.fsync(out.fileno())


def _publish(directory, files):
    root = safe(directory.parent)
    root.mkdir(exist_ok=True)
    require(root.is_dir(), "base store root is not a directory")
    if directory.exists():
        return
    # Windows rename refuses an existing directory, including an empty directory.
    # A killed writer leaves only its own hidden staging directory before the rename.
    require(os.name == "nt", "exclusive Windows directory publication is required")
    staged = Path(tempfile.mkdtemp(prefix="." + directory.name + "-", dir=root))
    _write_files(staged, files)
    _verified(staged, files)
    try:
        os.rename(safe(staged), safe(directory))
    except OSError:
        if not directory.exists():
            raise
        # A competitor won. Only discard our identical and now closed staging files.
        _verified(staged, files)
        for name in files:
            safe(staged / name).unlink()
        safe(staged).rmdir()


def _use(study, bundle, *, publish):
    directory = safe(study / "base" / bundle.digest)
    wanted = bundle.files()
    if publish:
        _publish(directory, wanted)
    _verified(directory, wanted)
    return StoredBase(
        directory,
        BaseBinding(
            base_case_id=bundle.digest,
            d1_run_id=bundle.custody["d1_run_id"],
            base_sha256=_sha(bundle.outputs["base.hsc"]),
            manifest_sha256=bundle.key["manifest_sha256"],
        ),
    )
