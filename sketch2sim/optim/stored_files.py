from __future__ import annotations

import os
import stat
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from typing import Any, BinaryIO

__all__ = ["StoredFileError", "plain_path", "single_invocation", "stable_reader"]


class StoredFileError(ValueError):
    """A stored file or manifest that cannot be read as it must be."""


def _require(ok: bool, detail: str) -> None:
    if not ok:
        raise StoredFileError(detail)


def plain_path(path: str | os.PathLike[str]) -> Path:
    """The absolute path, refused when it is redirected: a ``..`` part, a link or a
    reparse point on the way, or a regular file with more than one name."""
    path = Path(path).absolute()
    _require(path.resolve() == path and ".." not in path.parts, f"redirected path: {path}")
    for part in (path, *path.parents):
        try:
            meta = part.lstat()
        except FileNotFoundError:
            continue
        _require(
            not stat.S_ISLNK(meta.st_mode)
            and not (getattr(meta, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)),
            f"reparse point: {part}",
        )
        if stat.S_ISREG(meta.st_mode):
            _require(meta.st_nlink == 1, f"aliased file: {part}")
    return path


def single_invocation(manifest: Any, run_id: str) -> Mapping[str, Any]:
    """The invocation of ``run_manifest.json`` whose ``run_id`` is ``run_id``."""
    _require(
        isinstance(manifest, dict)
        and isinstance(manifest.get("invocations"), list)
        and isinstance(manifest.get("inputs"), dict),
        "missing or malformed C0 manifest",
    )
    entries = manifest["invocations"]
    _require(
        all(isinstance(r, dict) and isinstance(r.get("run_id"), str) for r in entries),
        "malformed C0 invocation",
    )
    ids = [r["run_id"] for r in entries]
    _require(
        len(set(ids)) == len(ids) and ids.count(run_id) == 1,
        "missing or duplicate C0 invocation",
    )
    return entries[ids.index(run_id)]


@contextmanager
def stable_reader(path: str | os.PathLike[str], *, rename: bool = False) -> Iterator[BinaryIO]:
    """Open ``path`` for reading, denying writes and replacement while it is open."""
    path = plain_path(path)
    if os.name != "nt":
        raise StoredFileError("Windows share-read is required for the custody of stored files")
    import _winapi
    import msvcrt

    handle = _winapi.CreateFile(
        str(path),
        _winapi.GENERIC_READ | (0x10000 if rename else 0),
        1,  # FILE_SHARE_READ: others may read, nobody may write or replace
        0,
        _winapi.OPEN_EXISTING,
        0,
        0,
    )
    try:
        descriptor = msvcrt.open_osfhandle(handle, os.O_RDONLY | os.O_BINARY)
    except BaseException:
        _winapi.CloseHandle(handle)
        raise
    with os.fdopen(descriptor, "rb") as stream:
        _require(
            os.path.samestat(os.fstat(descriptor), plain_path(path).stat()),
            f"changed identity: {path}",
        )
        yield stream
