"""Pack one run folder of record into an archive outside the repository, and write the list of
its files with sizes and SHA-256 values into a file that can be committed (sprint stream P-S1;
the outside reviewer's finding R31: run folders lie under ``runs/`` and ``logs/``, which git
ignores, so a passed row of PARTS.md can be checked only through such a list).

Pack (list and archive, or the list alone)::

    python tools/paper/pack_run.py RUN_FOLDER --list FILE [--archive-dir DIR] [--hsc whole|hash-only]

Check (an archive, or a folder, against its list)::

    python tools/paper/pack_run.py --check LIST (--archive FILE | --run-folder DIR)

The list (format ``s2s-run-folder-sha256-1``, a superset of R-S1's
``r-s1-run-folder-sha256-1``, which ``--check`` also reads): ``format``; ``run_folder`` (the
folder's absolute path on this machine); ``files`` (each file's path relative to the run
folder, "/" as separator, to its full SHA-256: every file of the folder); ``bytes`` (the same
paths to their sizes); ``archive`` (``name``, ``sha256``, ``bytes``, ``members``; null when no
archive was made); ``left_out`` (the files kept out of the archive, each with ``path`` and
``reason``; they stay in ``files`` and ``bytes``); ``hsc`` (``whole`` or ``hash-only``: with
``hash-only`` the HYSYS cases ``*.hsc`` and their backups ``*.bk<n>`` are left out);
``tool_commit`` (this repository's commit, ``+dirty`` when its tree has changes,
``+status-unknown`` when git cannot say); ``made_utc``.

The archive is ``<DIR>/<run folder name>.zip``: deflated, its members in sorted order, each with
a fixed time stamp and fixed attributes, so that the same folder gives the same bytes with the
same Python and zlib. Each member is hashed while it is written; a file that changed since the
list was made refuses the archive. ``--check`` compares members by their SHA-256; a repeated
member name, a member that cannot be read and a member the list leaves out are differences.
Where archives are kept is Haochen's decision (amendment 21A, 21A.8, item 3): the folder is
always an argument, and this tool names none.

Refused (exit 2; no list and no archive written): a run folder, a list file or an archive folder
whose path has a part that is a test's run folder (``new_test_*``, ``c_test*``, ``a_test*``), a folder named
``test sets`` or a name starting with ``.env``; a run folder that holds such a folder at any
depth, a file whose name starts or ends with ``.env``, a symbolic link or a junction, or a copy
of one of the light gate's two protected cases (the ``hash-only`` names of
``no_cs4_tokens.txt``); an archive folder inside a git repository (a folder with a ``.git``
entry at or above it) or inside the run folder; a list file inside the run folder; an archive,
its temporary file or a list file that exists already. ``--check --run-folder`` applies the same
refusals to the folder it reads. The run folder is read, never written. Exit codes: 0 done or
equal; 1 a difference found by ``--check``; 2 refused or an error. Standard library only.
"""

from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import hashlib
import json
import os
import subprocess
import sys
import zipfile
import zlib
from collections.abc import Sequence
from pathlib import Path
from typing import Any

if __package__ in (None, ""):  # run as a file: make ``tools.paper`` importable
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from tools.paper import audit_no_cs4  # noqa: E402  (its token list names the protected cases)

FORMAT = "s2s-run-folder-sha256-1"
READABLE_FORMATS = (FORMAT, "r-s1-run-folder-sha256-1")
EXIT_DONE, EXIT_DIFFERENT, EXIT_REFUSED = 0, 1, 2
TEST_RUN_PATTERNS = ("new_test_*", "c_test*", "a_test*")
"""The run folders of a test attempt (RULES.md section 4: runs\\new_test_*, runs\\c_test*; and runs\\a_test*, as
rule 15 has it: the advising session's orders of Sat 5 Dec, about 21:40 and 22:52 UTC)."""
TEST_SETS_FOLDER = "test sets"
"""A folder of this name holds test inputs (RULES.md rule 15); nothing under it is packed."""
KEY_PREFIX, KEY_SUFFIX = ".env", ".env"
"""Key files and folders (``.env``, ``.env.local``, ``.envrc``, ``x.env``) are never packed."""
CASE_PATTERNS = ("*.hsc", "*.bk[0-9]*")
"""HYSYS cases and their backups: left out of the archive with ``--hsc hash-only``."""
FIXED_TIME = (1980, 1, 1, 0, 0, 0)
CHUNK = 1 << 20
REPO = Path(__file__).resolve().parents[2]


class Refused(Exception):
    """A refusal (exit 2)."""


def _inside(path: Path, folder: Path) -> bool:
    try:
        path.resolve().relative_to(folder.resolve())
    except ValueError:
        return False
    return True


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(CHUNK), b""):
            digest.update(block)
    return digest.hexdigest()


def _protected_names() -> set[str]:
    tokens, _ = audit_no_cs4.read_tokens(Path(audit_no_cs4.__file__).with_name(audit_no_cs4.TOKENS_NAME))
    return {t.text.lower() for t in tokens if t.kind == "hash-only"}


def _is_link(path: Path) -> bool:
    return path.is_symlink() or bool(getattr(os.path, "isjunction", lambda _p: False)(path))


def _forbidden_name(name: str) -> str | None:
    """Why a folder of this name is never packed or written into, or None."""
    low = name.lower()
    if low == TEST_SETS_FOLDER:
        return f"a folder named '{TEST_SETS_FOLDER}' (test inputs)"
    if any(fnmatch.fnmatch(low, pattern) for pattern in TEST_RUN_PATTERNS):
        return "a test's run folder"
    if low.startswith(KEY_PREFIX):
        return "a key folder (.env)"
    return None


def check_place(path: Path, what: str) -> None:
    """Refuse a path that lies in a forbidden place (any part of its absolute path)."""
    for part in path.resolve().parts:
        reason = _forbidden_name(part)
        if reason:
            raise Refused(f"the {what} {path} lies in {reason} ({part})")


def _in_git_repository(path: Path) -> Path | None:
    """The folder at or above ``path`` that holds a ``.git`` entry, or None."""
    for folder in [path.resolve(), *path.resolve().parents]:
        if (folder / ".git").exists():
            return folder
    return None


def check_folder(run: Path) -> None:
    """Refuse a run folder that must never be read for packing (see the module's docstring)."""
    if not run.is_dir():
        raise Refused(f"the run folder {run} is not a folder")
    if _is_link(run):
        raise Refused(f"the run folder {run} is a link")
    check_place(run, "run folder")


def folder_files(run: Path, protected: set[str]) -> list[str]:
    """Every file of the run folder, relative, "/" as separator, sorted. Refuses a link, a
    forbidden folder at any depth, a key file and a copy of a protected case."""
    found: list[str] = []
    for dirpath, dirnames, filenames in os.walk(run, followlinks=False):
        here = Path(dirpath)
        for name in sorted(dirnames):
            rel = (here / name).relative_to(run).as_posix()
            if _is_link(here / name):
                raise Refused(f"{rel} is a link")
            reason = _forbidden_name(name)
            if reason:
                raise Refused(f"{rel} is {reason}; it is never packed")
        for name in filenames:
            path = here / name
            rel = path.relative_to(run).as_posix()
            low = name.lower()
            if _is_link(path):
                raise Refused(f"{rel} is a link")
            if low.startswith(KEY_PREFIX) or low.endswith(KEY_SUFFIX):
                raise Refused(f"{rel} is a key file (.env); it is never packed")
            if low in protected:
                raise Refused(f"{rel} has the name of a protected oracle case; it is never packed")
            found.append(rel)
    return sorted(found)


def _hash_and_size(path: Path) -> tuple[str, int]:
    digest, size = hashlib.sha256(), 0
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(CHUNK), b""):
            digest.update(block)
            size += len(block)
    return digest.hexdigest(), size


def _tool_commit() -> str | None:
    def git(*args: str) -> str | None:
        try:
            done = subprocess.run(["git", "--no-optional-locks", "-C", str(REPO), *args], capture_output=True, text=True, check=False)
        except OSError:
            return None
        return done.stdout.strip() if done.returncode == 0 else None

    head = git("rev-parse", "HEAD")
    if head is None:
        return None
    status = git("status", "--porcelain")
    if status is None:
        return f"{head}+status-unknown"
    return f"{head}+dirty" if status else head


def _member(rel: str) -> zipfile.ZipInfo:
    info = zipfile.ZipInfo(rel, date_time=FIXED_TIME)
    info.compress_type = zipfile.ZIP_DEFLATED
    info.create_system = 3
    info.external_attr = 0o644 << 16
    return info


def _write_archive(run: Path, members: list[str], hashes: dict[str, str], archive: Path) -> None:
    """Write the archive through a temporary file; each member is hashed while it is written
    and must equal the list's hash (a file that changed since it was listed refuses)."""
    temporary = archive.with_name(archive.name + ".tmp")
    if temporary.exists():
        raise Refused(f"the temporary file {temporary} exists already (an earlier run stopped?)")
    try:
        with zipfile.ZipFile(temporary, "w", allowZip64=True) as book:
            for rel in members:
                digest = hashlib.sha256()
                with open(run / rel, "rb") as source, book.open(_member(rel), "w", force_zip64=True) as target:
                    for block in iter(lambda: source.read(CHUNK), b""):
                        digest.update(block)
                        target.write(block)
                if digest.hexdigest() != hashes[rel]:
                    raise Refused(f"{rel} changed while it was packed (is the run still writing?)")
        os.replace(temporary, archive)
    finally:
        if temporary.exists():
            temporary.unlink()


def pack(run: Path, list_path: Path, archive_dir: Path | None = None, hsc: str = "whole") -> dict[str, Any]:
    """Write the list (and the archive when ``archive_dir`` is given); return the list."""
    check_folder(run)
    check_place(list_path, "list")
    if _inside(list_path, run):
        raise Refused(f"the list {list_path} would lie inside the run folder")
    if list_path.exists():
        raise Refused(f"the list {list_path} exists already")
    archive = None
    if archive_dir is not None:
        check_place(archive_dir, "archive folder")
        if _inside(archive_dir, REPO):
            raise Refused(f"the archive folder {archive_dir} lies inside the repository")
        repository = _in_git_repository(archive_dir)
        if repository is not None:
            raise Refused(f"the archive folder {archive_dir} lies inside the repository {repository}")
        if _inside(archive_dir, run):
            raise Refused(f"the archive folder {archive_dir} lies inside the run folder")
        archive = archive_dir / f"{run.resolve().name}.zip"
        if archive.exists():
            raise Refused(f"the archive {archive} exists already")
    files = folder_files(run, _protected_names())
    hashes: dict[str, str] = {}
    sizes: dict[str, int] = {}
    for rel in files:
        hashes[rel], sizes[rel] = _hash_and_size(run / rel)
    left_out = []
    if hsc == "hash-only":
        left_out = [
            {"path": rel, "reason": "a HYSYS case or its backup, kept by hash and size only (--hsc hash-only)"}
            for rel in files
            if any(fnmatch.fnmatch(rel.rsplit("/", 1)[-1].lower(), p) for p in CASE_PATTERNS)
        ]
    record: dict[str, Any] = {
        "format": FORMAT,
        "run_folder": str(run.resolve()),
        "files": hashes,
        "bytes": sizes,
        "archive": None,
        "left_out": left_out,
        "hsc": hsc,
        "tool_commit": _tool_commit(),
        "made_utc": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }
    if archive is not None:
        skipped = {entry["path"] for entry in left_out}
        members = [rel for rel in files if rel not in skipped]
        made_folder = not archive.parent.exists()
        archive.parent.mkdir(parents=True, exist_ok=True)
        try:
            _write_archive(run, members, hashes, archive)
        except BaseException:
            if made_folder and not any(archive.parent.iterdir()):
                archive.parent.rmdir()
            raise
        record["archive"] = {"name": archive.name, "sha256": sha256_file(archive), "bytes": archive.stat().st_size, "members": len(members)}
    list_path.parent.mkdir(parents=True, exist_ok=True)
    list_path.write_text(json.dumps(record, indent=1, ensure_ascii=True) + "\n", encoding="utf-8", newline="\n")
    return record


def read_list(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise Refused(f"the list {path} cannot be read ({type(error).__name__})") from None
    if not isinstance(data, dict) or data.get("format") not in READABLE_FORMATS or not isinstance(data.get("files"), dict):
        raise Refused(f"the list {path} is not of the formats {', '.join(READABLE_FORMATS)}")
    return data


def check_archive(record: dict[str, Any], archive: Path) -> list[str]:
    """The differences between an archive and its list (empty when equal)."""
    problems: list[str] = []
    if not archive.is_file():
        raise Refused(f"the archive {archive} does not exist")
    stated = record.get("archive")
    actual = sha256_file(archive)
    if isinstance(stated, dict) and stated.get("sha256") not in (None, actual):
        problems.append(f"the archive hashes to {actual}, the list says {stated.get('sha256')}")
    expected = dict(record["files"])
    left = {entry.get("path") for entry in record.get("left_out") or [] if isinstance(entry, dict)}
    seen: set[str] = set()
    try:
        with zipfile.ZipFile(archive) as book:
            for info in book.infolist():
                if info.is_dir():
                    continue
                name = info.filename
                if name in seen:
                    problems.append(f"{name}: in the archive more than once")
                    continue
                seen.add(name)
                if name not in expected:
                    problems.append(f"{name}: in the archive, not in the list")
                    continue
                if name in left:
                    problems.append(f"{name}: in the archive, though the list leaves it out")
                digest = hashlib.sha256()
                try:
                    with book.open(info) as handle:
                        for block in iter(lambda: handle.read(CHUNK), b""):
                            digest.update(block)
                except (zipfile.BadZipFile, zlib.error, EOFError) as error:
                    problems.append(f"{name}: cannot be read from the archive ({type(error).__name__})")
                    continue
                if digest.hexdigest() != expected[name]:
                    problems.append(f"{name}: SHA-256 {digest.hexdigest()}, the list says {expected[name]}")
    except (OSError, zipfile.BadZipFile) as error:
        raise Refused(f"the archive {archive} cannot be read ({type(error).__name__})") from None
    for rel in sorted(set(expected) - seen - left):
        problems.append(f"{rel}: in the list, not in the archive")
    return problems


def check_run_folder(record: dict[str, Any], run: Path) -> list[str]:
    """The differences between a folder on this machine and its list (empty when equal); the
    folder passes the same refusals as one that is packed."""
    check_folder(run)
    present = set(folder_files(run, _protected_names()))
    expected = record["files"]
    problems: list[str] = []
    for rel in sorted(present - set(expected)):
        problems.append(f"{rel}: in the folder, not in the list")
    for rel in sorted(set(expected) - present):
        problems.append(f"{rel}: in the list, not in the folder")
    for rel in sorted(present & set(expected)):
        digest = sha256_file(run / rel)
        if digest != expected[rel]:
            problems.append(f"{rel}: SHA-256 {digest}, the list says {expected[rel]}")
    return problems


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python tools/paper/pack_run.py",
        description="Pack a run folder of record outside the repository and list its files with SHA-256; or check them.",
    )
    parser.add_argument("run_folder", nargs="?", type=Path, help="the run folder to pack")
    parser.add_argument("--list", type=Path, help="the list file to write (it may be committed)")
    parser.add_argument("--archive-dir", type=Path, help="the folder for the archive, outside any repository (none: the list alone)")
    parser.add_argument("--hsc", choices=("whole", "hash-only"), help="HYSYS cases into the archive whole (default), or by hash only")
    parser.add_argument("--check", type=Path, help="a list to check against --archive or --run-folder")
    parser.add_argument("--archive", type=Path, help="with --check: the archive to check")
    parser.add_argument("--run-folder", dest="check_folder", type=Path, help="with --check: the folder to check")
    args = parser.parse_args(argv)
    try:
        if args.check is not None:
            packing = (args.run_folder, args.list, args.archive_dir, args.hsc)
            if any(x is not None for x in packing) or (args.archive is None) == (args.check_folder is None):
                raise Refused("--check takes exactly one of --archive and --run-folder, and nothing else")
            record = read_list(args.check)
            problems = check_archive(record, args.archive) if args.archive is not None else check_run_folder(record, args.check_folder)
            for line in problems:
                print(f"difference: {line}")
            print(f"{'EQUAL' if not problems else 'DIFFERENT'}: {len(record['files'])} file(s) in the list, {len(problems)} difference(s)")
            return EXIT_DONE if not problems else EXIT_DIFFERENT
        if args.run_folder is None or args.list is None or args.archive is not None or args.check_folder is not None:
            raise Refused("give a run folder and --list (with --archive-dir and --hsc), or --check")
        record = pack(args.run_folder, args.list, args.archive_dir, args.hsc or "whole")
    except Exception as error:  # noqa: BLE001 - every failure is exit 2
        kind = "" if isinstance(error, Refused) else f"{type(error).__name__}: "
        print(f"pack_run refused: {kind}{error}", file=sys.stderr)
        return EXIT_REFUSED
    archive = record["archive"]
    print(
        f"listed {len(record['files'])} file(s), {sum(record['bytes'].values())} bytes, into {args.list}"
        + (f"; archive {archive['name']}: {archive['members']} member(s), sha256 {archive['sha256']}" if archive else "; no archive")
        + (f"; {len(record['left_out'])} left out of the archive" if record["left_out"] else "")
    )
    return EXIT_DONE


if __name__ == "__main__":
    sys.exit(main())
