"""The run folder ``runs/<run_name>/`` (A11d; MANIFEST_SCHEMAS.md section 12).

One folder per ``run_name``; every invocation in it has a ``run_id``. The
folder records the sha256 of the image and of the Descriptor text at first use
and refuses a changed one under the same name. Decided on 2026-11-12 (Haochen):
the folder holds the fork's IR and ``.hsc`` themselves, under ``fork/`` (the
fork's ``--log-dir`` is ``fork/logs`` and its ``--output-dir`` ``fork/outputs``),
built there once or copied in once from an existing build, so nothing outside
the folder can change what the base key hashes.

This module fixes the parts of the layout that C0 writes (milestone M1):

``run_manifest.json``
    ``run_name``, the first-use hashes of the image and the Descriptor text, and
    one entry per invocation (``run_id``, start time, workbook and settings
    sha256, the settings keys that changed and whether they start a new search,
    and how the invocation ended when C0 stopped it). Later stages add their own
    entries. It is the folder's only record of the first-use hashes, so it is
    never removed: a folder whose manifest is lost is refused.
``optim_settings.xlsx``, ``settings_resolved.json``
    The workbook as the latest invocation read it (the same bytes C0 parsed and
    hashed) and the settings as it froze them.
``settings/<sha256>.json``
    Every frozen settings state, written once and never overwritten, so the
    settings sha256 a ledger row records always resolves to its file.

The stage that builds the fork's IR in ``fork/`` (or copies an existing build
in) records the Descriptor text's hash with :meth:`RunFolder.record_input` in
the same invocation; C0 then compares it on every later invocation and refuses
a changed or missing text.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import secrets
import stat
import time
from contextlib import contextmanager
from functools import wraps
from pathlib import Path
from typing import Any

RUNS_ROOT = Path("runs")
MANIFEST_NAME = "run_manifest.json"
WORKBOOK_COPY_NAME = "optim_settings.xlsx"
SETTINGS_NAME = "settings_resolved.json"
SETTINGS_HISTORY_DIR = "settings"
FORK_DIR = "fork"
FORK_LOG_DIR = f"{FORK_DIR}/logs"
FORK_OUTPUT_DIR = f"{FORK_DIR}/outputs"
DESCRIPTOR_TEXT = f"{FORK_LOG_DIR}/step1_descriptor_result.txt"

TRACKED_INPUTS = ("image", "descriptor_text")


class RunFolderError(Exception):
    """The run folder refuses this invocation (A11d), or its records are unreadable."""


def utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def iso(moment: dt.datetime) -> str:
    return moment.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def new_run_id(moment: dt.datetime | None = None) -> str:
    """Id of one invocation: UTC time plus a short random suffix."""
    moment = moment or utc_now()
    stamp = moment.astimezone(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"{stamp}-{secrets.token_hex(3)}"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def rename_open_file(stream, target, *, replace=False):
    """Rename an owned Windows handle. Replacement keeps open snapshot readers on their original generation."""
    import ctypes
    import msvcrt
    from ctypes import wintypes

    filename = str(target)

    class RenameInfo(ctypes.Structure):
        _fields_ = [
            ("replace", wintypes.DWORD),
            ("root", wintypes.HANDLE),
            ("length", wintypes.DWORD),
            ("filename", ctypes.c_wchar * (len(filename.encode("utf-16-le")) // 2 + 1)),
        ]

    info = RenameInfo(
        3 if replace else 0, None, len(filename.encode("utf-16-le")), filename
    )
    setter = ctypes.WinDLL("kernel32", use_last_error=True).SetFileInformationByHandle
    setter.argtypes = (wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD)
    setter.restype = wintypes.BOOL
    if not setter(
        msvcrt.get_osfhandle(stream.fileno()),
        22
        if replace
        else 3,  # FileRenameInfoEx with REPLACE_IF_EXISTS | POSIX_SEMANTICS
        ctypes.byref(info),
        ctypes.sizeof(info),
    ):
        raise ctypes.WinError(ctypes.get_last_error())


def _write_windows_manifest(path: Path, data: bytes) -> None:
    """Write, verify and publish a unique private handle while readers retain their snapshots."""
    import _winapi
    import msvcrt

    target = _private_path(path).absolute()
    temp = target.with_name(f".run-manifest-{secrets.token_hex(12)}.tmp")
    handle = _winapi.CreateFile(
        str(temp), _winapi.GENERIC_READ | _winapi.GENERIC_WRITE | 0x10000, 1, 0, 1, 0, 0
    )  # DELETE access, FILE_SHARE_READ and CREATE_NEW.
    try:
        fd = msvcrt.open_osfhandle(handle, os.O_RDWR | os.O_BINARY)
    except BaseException:
        _winapi.CloseHandle(handle)
        raise
    with os.fdopen(fd, "w+b") as output:
        output.write(data)
        output.flush()
        os.fsync(fd)
        output.seek(0)
        if output.read() != data:
            raise RunFolderError(
                "closed C0 manifest content differs from its publication"
            )
        rename_open_file(output, _private_path(target), replace=True)


def write_bytes_atomic(path: Path, data: bytes) -> None:
    """Write through a temporary file, flushed to disk, then renamed over ``path``."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if os.name == "nt" and path.name == MANIFEST_NAME:
        _write_windows_manifest(path, data)
        return
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, path)


def write_json_atomic(path: Path, data: Any) -> None:
    text = json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
    write_bytes_atomic(path, text.encode("utf-8"))


def _private_path(path: Path) -> Path:
    """C0 writes only through regular, unaliased paths under its selected root."""
    absolute = path.absolute()
    for part in (absolute, *absolute.parents):
        try:
            info = part.lstat()
        except FileNotFoundError:
            continue
        if (
            stat.S_ISLNK(info.st_mode)
            or getattr(info, "st_file_attributes", 0)
            & stat.FILE_ATTRIBUTE_REPARSE_POINT
            or stat.S_ISREG(info.st_mode)
            and info.st_nlink != 1
        ):
            raise RunFolderError(f"redirected or aliased C0 path: {part}")
    if absolute != absolute.resolve():
        raise RunFolderError(f"redirected C0 path: {path}")
    return path


def _manifest_writer(method):
    @wraps(method)
    def write(self, *args, **kwargs):
        with self.manifest_transaction():
            return method(self, *args, **kwargs)

    return write


class RunFolder:
    """``runs/<run_name>/``: its manifest, the input hashes and the settings files."""

    def __init__(self, runs_root: str | Path, run_name: str):
        self.run_name = run_name
        self.path = Path(runs_root) / run_name
        self.manifest_path = self.path / MANIFEST_NAME
        self.workbook_copy = self.path / WORKBOOK_COPY_NAME
        self.settings_path = self.path / SETTINGS_NAME
        self.settings_history = self.path / SETTINGS_HISTORY_DIR
        self.fork_log_dir = self.path / FORK_LOG_DIR
        self.fork_output_dir = self.path / FORK_OUTPUT_DIR
        self.descriptor_text = self.path / DESCRIPTOR_TEXT
        self.run_id: str | None = None

    # -- manifest --------------------------------------------------------

    @contextmanager
    def manifest_transaction(self):
        """Serialize ordinary C0 and M2 read/modify/replace transactions across processes."""
        _private_path(self.path).mkdir(parents=True, exist_ok=True)
        path = _private_path(self.path / ".m2-manifest.lock")
        with path.open("a+b") as handle:
            if not os.path.samestat(
                os.fstat(handle.fileno()), _private_path(path).stat()
            ):
                raise RunFolderError(f"changed C0 manifest lock: {path}")
            deadline = time.monotonic() + 10
            while True:
                try:
                    if os.name == "nt":
                        import msvcrt

                        handle.seek(0)
                        msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
                    else:
                        import fcntl

                        fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except OSError as exc:
                    if time.monotonic() >= deadline:
                        raise RunFolderError(
                            f"another owner holds {path.name}"
                        ) from exc
                    time.sleep(0.02)
            # Closing the same handle releases this OS lock, including on an exception.
            for leaf in (
                self.manifest_path,
                self.manifest_path.with_suffix(".json.tmp"),
            ):
                _private_path(leaf)
            yield

    def _manifest_bytes(self) -> bytes:
        """Read an immutable opened generation. Windows writers may replace its directory entry."""
        path = _private_path(self.manifest_path)
        if os.name != "nt":
            return path.read_bytes()
        import _winapi
        import msvcrt

        handle = _winapi.CreateFile(
            str(path), _winapi.GENERIC_READ, 1 | 4, 0, _winapi.OPEN_EXISTING, 0, 0
        )
        try:
            fd = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
        except BaseException:
            _winapi.CloseHandle(handle)
            raise
        with os.fdopen(fd, "rb") as stream:
            return stream.read()

    def read_manifest(self) -> dict[str, Any] | None:
        if not self.manifest_path.exists():
            if self.settings_path.exists() or self.settings_history.exists():
                raise RunFolderError(
                    f"{self.path} holds frozen settings but no {MANIFEST_NAME}, the only "
                    "record of the image and Descriptor-text hashes that guard this "
                    "folder: restore it from a copy, or use a new run_name"
                )
            return None
        try:
            manifest = json.loads(self._manifest_bytes().decode("utf-8"))
        except (OSError, ValueError) as exc:  # bad JSON or bytes that are not UTF-8
            raise RunFolderError(
                f"{self.manifest_path} is unreadable ({exc}). Restore it from a copy, or "
                "use a new run_name: removing it would discard the first-use hashes "
                "that guard this folder"
            ) from exc
        if not isinstance(manifest, dict) or manifest.get("run_name") != self.run_name:
            found = manifest.get("run_name") if isinstance(manifest, dict) else None
            raise RunFolderError(
                f"{self.manifest_path} belongs to run_name {found!r}, not {self.run_name!r}"
            )
        manifest.setdefault("inputs", {})
        manifest.setdefault("invocations", [])
        return manifest

    def _manifest(self) -> dict[str, Any]:
        manifest = self.read_manifest()
        if manifest is None:
            manifest = {"run_name": self.run_name, "inputs": {}, "invocations": []}
        return manifest

    # -- inputs (A11d) ---------------------------------------------------

    def check_inputs(self, image: str | Path) -> dict[str, tuple[Path, str]]:
        """Compare the image and the Descriptor text with their first-use hashes.

        Reads only, and refuses a changed input, a missing image, and a Descriptor
        text that the folder recorded but that is now missing. Returns the path and
        sha256 of every input present, for :meth:`begin_invocation` to record the
        ones seen for the first time.
        """
        manifest = self.read_manifest() or {"inputs": {}}
        recorded = manifest["inputs"]
        image = Path(image)
        if not image.is_file():
            raise RunFolderError(f"the image {image} does not exist")
        found = {"image": (image, sha256_file(image))}
        if self.descriptor_text.is_file():
            found["descriptor_text"] = (
                self.descriptor_text,
                sha256_file(self.descriptor_text),
            )
        elif "descriptor_text" in recorded:
            raise RunFolderError(
                f"run_name {self.run_name!r} recorded its Descriptor text at first use, "
                f"but {self.descriptor_text} is missing: restore it, or use a new "
                "run_name (a rebuilt description would be a different run)"
            )
        changed = [
            f"the {name.replace('_', ' ')} differs from the one this folder recorded at "
            f"first use ({recorded[name].get('file_name')}, run_id "
            f"{recorded[name].get('run_id')})"
            for name, (_, digest) in found.items()
            if name in recorded and recorded[name]["sha256"] != digest
        ]
        if changed:
            raise RunFolderError(
                f"run_name {self.run_name!r} refuses this invocation (A11d): "
                + "; ".join(changed)
                + ". A new image or description is a new run: give the workbook a new "
                "run_name."
            )
        return found

    def record_input(
        self,
        name: str,
        file: str | Path,
        *,
        run_id: str | None = None,
        now: dt.datetime | None = None,
    ) -> str:
        """Record a tracked input's sha256 at first use; refuse a different one.

        For the stage that writes the fork's IR into ``fork/`` (or copies a build
        in): it records the Descriptor text in the invocation that produced it.
        """
        if name not in TRACKED_INPUTS:
            raise ValueError(f"unknown tracked input {name!r}")
        digest = sha256_file(file)
        with self.manifest_transaction():
            manifest = self._manifest()
            recorded = manifest["inputs"].get(name)
            if recorded is not None:
                if recorded["sha256"] != digest:
                    raise RunFolderError(
                        f"run_name {self.run_name!r} recorded a different "
                        f"{name.replace('_', ' ')} at first use (run_id {recorded.get('run_id')})"
                    )
                return digest
            manifest["inputs"][name] = {
                "sha256": digest,
                "file_name": Path(file).name,
                "run_id": run_id or self.run_id,
                "recorded_at": iso(now or utc_now()),
            }
            write_json_atomic(self.manifest_path, manifest)
        return digest

    @_manifest_writer
    def begin_invocation(
        self,
        *,
        inputs: dict[str, tuple[Path, str]],
        workbook_bytes: bytes,
        workbook_sha256: str,
        loader_version: str,
        run_id: str | None = None,
        now: dt.datetime | None = None,
    ) -> str:
        """Create the folder if new, record first-use hashes, copy the workbook."""
        now = now or utc_now()
        self.run_id = run_id or new_run_id(now)
        self.path.mkdir(parents=True, exist_ok=True)
        manifest = self._manifest()
        manifest.setdefault("created_at", iso(now))
        for name, (file, digest) in inputs.items():
            if name not in manifest["inputs"]:
                manifest["inputs"][name] = {
                    "sha256": digest,
                    "file_name": Path(file).name,
                    "run_id": self.run_id,
                    "recorded_at": iso(now),
                }
        manifest["invocations"].append(
            {
                "run_id": self.run_id,
                "started_at": iso(now),
                "loader_version": loader_version,
                "workbook_sha256": workbook_sha256,
                "settings_sha256": None,
            }
        )
        write_json_atomic(self.manifest_path, manifest)
        write_bytes_atomic(self.workbook_copy, workbook_bytes)
        return self.run_id

    @_manifest_writer
    def update_invocation(self, **fields: Any) -> None:
        manifest = self._manifest()
        for entry in reversed(manifest["invocations"]):
            if entry["run_id"] == self.run_id:
                entry.update(fields)
                break
        else:
            raise RunFolderError(
                f"no invocation {self.run_id!r} in {self.manifest_path}"
            )
        write_json_atomic(self.manifest_path, manifest)

    # -- settings ----------------------------------------------------------

    def frozen_states(self) -> list[tuple[str, str]]:
        """``(settings sha256, run_id)`` of every invocation that froze settings,
        oldest first, as the manifest records them."""
        manifest = self.read_manifest()
        if manifest is None:
            return []
        return [
            (entry["settings_sha256"], entry["run_id"])
            for entry in manifest["invocations"]
            if entry.get("settings_sha256")
        ]

    def state_path(self, digest: str) -> Path:
        return self.settings_history / f"{digest}.json"

    def read_state(self, digest: str) -> dict[str, Any] | None:
        """A frozen state by its sha256 (the caller checks the content's hash)."""
        path = self.state_path(digest)
        if not path.is_file():
            return None
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None

    def write_settings(
        self, data: dict[str, Any], *, history_intact: bool | None = None
    ) -> Path:
        """Write the frozen settings and keep the state under its sha256 (write once).

        A history file is never overwritten with other content; a damaged one
        (``history_intact`` False, as the caller checked it) is written again with
        the content its name stands for.
        """
        history = self.state_path(data["sha256"])
        if not history.exists() or history_intact is False:
            write_json_atomic(history, data)
        write_json_atomic(self.settings_path, data)
        return self.settings_path
