"""Versioned D0–D1.2 identity and exclusive storage of a verified base-case bundle."""

from __future__ import annotations

import hashlib
import ntpath
import os
import re
import tempfile
from contextlib import ExitStack, contextmanager
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path, PureWindowsPath

from . import completion, completion_run
from .m2_driver import BaseBinding
from .m2_invocation import MissingSource, require, safe, stable_reader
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


_HOLD_FILE = "base_manifest_hold.json"


def _refuse_hold(study):
    path = safe(study / _HOLD_FILE)
    try:
        path.lstat()
    except FileNotFoundError:
        return
    # An empty or partial first report also stops reuse. No reader clears it.
    raise MissingSource(
        f"study hold: no native acceptance may be reused before Haochen inspects "
        f"the consuming manifest and its custody.json: {path}"
    )


@contextmanager
def _manifest_observation(study):
    """Serialize observations, including a missing file that cannot itself be held."""
    require(os.name == "nt", "Windows share-read is required for D1 file custody")
    import win32event

    # The study's filesystem identity covers path aliases. A kernel mutex leaves
    # no file on a normal lookup and is released if the observing process exits.
    info = safe(study).stat()
    name = f"Global\\Sketch2Sim-base-manifest-{info.st_dev:x}-{info.st_ino:x}"
    mutex = win32event.CreateMutex(None, False, name)
    try:
        result = win32event.WaitForSingleObject(mutex, 10_000)
        require(
            result in (win32event.WAIT_OBJECT_0, win32event.WAIT_ABANDONED),
            "another caller is checking the study manifest",
        )
        try:
            _refuse_hold(study)
            yield
        finally:
            win32event.ReleaseMutex(mutex)
    finally:
        mutex.Close()


def _record_manifest_hold(study, base_key, expected, observed, read_error=None):
    path = safe(study / _HOLD_FILE)
    record = {
        "format_version": 1,
        "study": study.name,
        "base_key": base_key,
        "observed_at": datetime.now(timezone.utc).isoformat(),
        "expected": expected,
        "observed": observed,
    }
    if read_error is not None:
        record["read_error"] = {
            "type": type(read_error).__name__,
            "message": str(read_error),
            "errno": getattr(read_error, "errno", None),
            "winerror": getattr(read_error, "winerror", None),
        }
    # Reserve the final name first. Interruption or a failed flush leaves the
    # same name in place; a later caller never replaces the first observation.
    try:
        with path.open("xb") as out:
            out.write(canonical_json(record) + b"\n")
            out.flush()
            os.fsync(out.fileno())
    except FileExistsError:
        pass
    except OSError as exc:
        raise MissingSource(
            f"consuming manifest differs from custody.json; could not persist the "
            f"study hold at {path}: {exc}. Stop reuse and preserve the evidence "
            f"for Haochen: {canonical_json(record).decode('utf-8')}"
        ) from exc
    _refuse_hold(study)
    raise MissingSource(f"study hold disappeared during publication: {path}")


def _verified(directory, expected, held):
    """Hold every verified file against writes and replacement for the caller."""
    safe(directory)
    require(directory.is_dir(), "permanent base has not been published")
    require(
        {item.name for item in directory.iterdir()} == set(expected),
        "incomplete or conflicting permanent base contents",
    )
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
    with ExitStack() as held:
        _verified(staged, files, held)
    try:
        os.rename(safe(staged), safe(directory))
    except OSError:
        if not directory.exists():
            raise
        # A competitor won. Only discard our identical and now closed staging files.
        with ExitStack() as held:
            _verified(staged, files, held)
        for name in files:
            safe(staged / name).unlink()
        safe(staged).rmdir()


def _use(study, bundle, *, publish, held):
    _refuse_hold(study)
    directory = safe(study / "base" / bundle.digest)
    wanted = bundle.files()
    if publish:
        _publish(directory, wanted)
    _verified(directory, wanted, held)
    return StoredBase(
        directory,
        BaseBinding(
            base_case_id=bundle.digest,
            d1_run_id=bundle.custody["d1_run_id"],
            base_sha256=_sha(bundle.outputs["base.hsc"]),
            manifest_sha256=bundle.key["manifest_sha256"],
        ),
    )
