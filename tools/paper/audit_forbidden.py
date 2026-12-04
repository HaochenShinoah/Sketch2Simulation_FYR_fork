"""The anti-pre-feed audit of RULES.md rule 20 (sprint stream P-S1, script 1).

Run from the repository with ``python -m tools.paper.audit_forbidden --list LIST PATH ...``.

``LIST`` is a text file kept outside the repository: one forbidden string per line
(blank lines are skipped; each entry is stripped of surrounding white space). The
script reads it into memory only. It never prints, writes or copies an entry: a hit is
printed as the file, the line number and the entry's line number in the list file, and
every printed path and every refusal text has each entry masked as ``***`` (the mask
ignores case even with ``--case-sensitive``, and a name in which a variant of an entry
is still found is masked whole). The list's SHA-256 is printed, so that the run can be
matched with the hash that FREEZE.md holds.

Three ways to choose what is searched (the PATHs are files or folders):

- the working tree (default): every file under the PATHs, except the folders
  ``.git``, ``.venv``, the caches and any ``--exclude`` pattern; a folder that cannot be
  read is named, and the audit then cannot pass;
- ``--ref REF``: the files of a commit or branch (``git ls-tree``, ``git cat-file``),
  read without a checkout, for example every progress note at a stream's branch head;
- ``--diff RANGE``: the names of every file the diff adds, changes, renames or copies
  (``git diff --raw``, new empty files included), the lines it adds (``git diff -U0``)
  with their line numbers in the new file, and the whole new version of every changed
  file for which git shows no lines (a UTF-16 text, a workbook, any file git treats as
  binary); ``--include-removed`` also searches the removed lines and the old versions
  (a removed line still lives in the history).

What counts as text: a file with a UTF-8, UTF-16 or UTF-32 byte-order mark, or one with
no NUL byte. Bytes that are not valid UTF-8 are searched twice, as UTF-8 (the bad bytes
replaced) and as cp1252, so an entry in either encoding is found. A file with a NUL byte
and no byte-order mark is binary and is skipped and counted, except a zip container
(``.xlsx``, ``.docx`` and the like), whose members are searched as text (a hit names the
member). File and folder names are searched too. Lines are counted at each line feed,
as git and editors count them. Matching is a plain substring search that ignores case by
default (it finds every hit that a case-sensitive search finds); ``--case-sensitive``
turns that off.

Exit codes: 0 no hit; 1 one hit or more; 2 refused or incomplete (no list, an empty
list, a list inside the repository or inside a searched path, a PATH that does not exist
or matches no file, a git error, a folder that could not be read, any unexpected
error). The script writes no file.
"""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import io
import os
import re
import subprocess
import sys
import zipfile
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import TextIO

__all__ = [
    "AuditError",
    "Entry",
    "Hit",
    "Matcher",
    "Report",
    "audit_diff",
    "audit_ref",
    "audit_tree",
    "check_list_place",
    "decode_text",
    "decode_texts",
    "main",
    "read_list",
]

EXIT_CLEAN = 0
EXIT_HITS = 1
EXIT_REFUSED = 2

SKIPPED_DIRS: tuple[str, ...] = (
    ".git",
    ".venv",
    "__pycache__",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    "node_modules",
)
"""Folders never walked in the working-tree mode (``--exclude`` adds more)."""

MASK = "***"
SHORT_ENTRY = 3
"""An entry shorter than this many characters is named (by its line number) in a
warning: it will hit almost everywhere."""
MAX_MEMBER_BYTES = 64 * 1024 * 1024
"""A zip member larger than this is not unpacked (counted as binary)."""
NULL_OID = "0" * 40
SUBMODULE_MODE = "160000"

_BOMS: tuple[tuple[bytes, str], ...] = (
    (b"\x00\x00\xfe\xff", "utf-32-be"),
    (b"\xff\xfe\x00\x00", "utf-32-le"),
    (b"\xef\xbb\xbf", "utf-8-sig"),
    (b"\xfe\xff", "utf-16-be"),
    (b"\xff\xfe", "utf-16-le"),
)


class AuditError(Exception):
    """A refusal (exit 2). Its text is masked before it is printed."""


@dataclass(frozen=True)
class Entry:
    line: int
    """The entry's line number in the list file (1-based)."""
    text: str


@dataclass(frozen=True)
class Hit:
    where: str
    """The file as printed (entries already masked), with a ref or a member if any."""
    line: int | None
    """The line number in the file; None for a hit in a file or folder name."""
    entry: int
    """The entry's line number in the list file."""
    note: str = ""

    def text(self) -> str:
        place = (
            f"{self.where}:{self.line}" if self.line is not None else f"{self.where}: (in the name)"
        )
        return f"{place}: entry {self.entry}" + (f" ({self.note})" if self.note else "")


@dataclass
class Report:
    hits: list[Hit] = field(default_factory=list)
    files: int = 0
    binary: list[str] = field(default_factory=list)
    mixed: int = 0
    """Files that are not valid UTF-8, searched in both readings."""
    members: int = 0
    unreadable: list[str] = field(default_factory=list)
    _seen: set[Hit] = field(default_factory=set, repr=False)

    def add(self, hits: Iterable[Hit]) -> None:
        for hit in hits:
            if hit not in self._seen:
                self._seen.add(hit)
                self.hits.append(hit)


# -- the list ------------------------------------------------------------------------------


def _inside(path: Path, folder: Path) -> bool:
    try:
        path.relative_to(folder)
    except ValueError:
        return False
    return True


def _lines(text: str) -> list[str]:
    """Lines as git counts them: split at each line feed, a carriage return dropped."""
    return [line[:-1] if line.endswith("\r") else line for line in text.split("\n")]


def _list_text(data: bytes) -> str | None:
    """The list file's one reading: a byte-order mark, else UTF-8, else cp1252."""
    for bom, encoding in _BOMS:
        if data.startswith(bom):
            return data.decode(encoding, errors="replace")
    if b"\x00" in data:
        return None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace")


def read_list(path: str | os.PathLike[str]) -> tuple[list[Entry], str]:
    """The entries of the list file and the file's SHA-256 (refused when unreadable or
    empty). No error text holds anything of an entry."""
    file = Path(path)
    if not file.is_file():
        raise AuditError(f"the list file {file} does not exist")
    data = file.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    text = _list_text(data)
    if text is None:
        raise AuditError(f"the list file {file} is not a text file")
    entries = [
        Entry(number, line.strip())
        for number, line in enumerate(_lines(text), start=1)
        if line.strip()
    ]
    if not entries:
        raise AuditError(f"the list file {file} holds no entry")
    return entries, digest


def check_list_place(
    list_path: str | os.PathLike[str],
    searched: Sequence[str | os.PathLike[str]],
    repo: str | os.PathLike[str] | None,
) -> None:
    """The list lies outside the repository and outside every searched path."""
    where = Path(list_path).resolve()
    if repo is not None and _inside(where, Path(repo).resolve()):
        raise AuditError(
            f"the list file lies inside the repository {Path(repo).resolve()}: keep it outside"
        )
    for path in searched:
        target = Path(path).resolve()
        if where == target or _inside(where, target):
            raise AuditError(f"the list file lies inside the searched path {path}")


# -- decoding and matching ---------------------------------------------------------------------


def decode_texts(data: bytes) -> tuple[list[str] | None, str]:
    """Every reading of the bytes that is searched, and the encoding: one text for a
    byte-order mark or valid UTF-8; for bytes that are not valid UTF-8 both UTF-8 (bad
    bytes replaced) and cp1252 (``mixed``); None for bytes with a NUL byte and no
    byte-order mark (``binary``)."""
    for bom, encoding in _BOMS:
        if data.startswith(bom):
            return [data.decode(encoding, errors="replace")], encoding
    if b"\x00" in data:
        return None, "binary"
    try:
        return [data.decode("utf-8")], "utf-8"
    except UnicodeDecodeError:
        return [data.decode("utf-8", errors="replace"), data.decode("cp1252", errors="replace")], "mixed"


def decode_text(data: bytes) -> tuple[str | None, str]:
    """The first reading of :func:`decode_texts`."""
    texts, encoding = decode_texts(data)
    return (texts[0] if texts else None), encoding


class Matcher:
    """Finds the entries in a text; masks them in anything printed."""

    def __init__(self, entries: Sequence[Entry], *, case_sensitive: bool) -> None:
        self.entries = list(entries)
        self.case_sensitive = case_sensitive
        self._keys = [e.text if case_sensitive else e.text.casefold() for e in self.entries]
        self._folded = [e.text.casefold() for e in self.entries]
        self._masks = [re.compile(re.escape(e.text), re.IGNORECASE) for e in self.entries]

    def _fold(self, text: str) -> str:
        return text if self.case_sensitive else text.casefold()

    def in_text(self, text: str) -> list[tuple[int, int]]:
        """``(line number, entry line)`` of every hit, one per entry and line."""
        folded = self._fold(text)
        present = [i for i, key in enumerate(self._keys) if key in folded]
        if not present:
            return []
        out = []
        for number, line in enumerate(_lines(folded), start=1):
            for i in present:
                if self._keys[i] in line:
                    out.append((number, self.entries[i].line))
        return out

    def in_name(self, name: str) -> list[int]:
        folded = self._fold(name)
        return [e.line for e, key in zip(self.entries, self._keys, strict=True) if key in folded]

    def mask(self, text: str) -> str:
        """Every entry masked, whatever its case; a text in which a variant of an entry
        is still found (case folding that changes a letter's length) is masked whole."""
        for pattern in self._masks:
            text = pattern.sub(MASK, text)
        folded = text.casefold()
        return MASK if any(key in folded for key in self._folded) else text


def _scan_zip(data: bytes, where: str, matcher: Matcher, report: Report, note: str) -> bool:
    """Search the members of a zip container; False when the bytes are no usable zip."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            for info in archive.infolist():
                if info.is_dir():
                    continue
                inner = f"{where}[{matcher.mask(info.filename)}]"
                report.add(Hit(inner, None, e, note) for e in matcher.in_name(info.filename))
                if info.file_size > MAX_MEMBER_BYTES:
                    report.binary.append(inner)
                    continue
                texts, _ = decode_texts(archive.read(info))
                report.members += 1
                if texts is None:
                    report.binary.append(inner)
                    continue
                for text in texts:
                    report.add(Hit(inner, n, e, note) for n, e in matcher.in_text(text))
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError, OSError, EOFError):
        return False
    return True


def _scan_bytes(data: bytes, where: str, matcher: Matcher, report: Report, note: str = "") -> None:
    """Search one file's bytes (both readings of bytes that are not UTF-8; a zip
    container's members)."""
    report.files += 1
    texts, encoding = decode_texts(data)
    if texts is None:
        if zipfile.is_zipfile(io.BytesIO(data)) and _scan_zip(data, where, matcher, report, note):
            return
        report.binary.append(where)
        return
    if encoding == "mixed":
        report.mixed += 1
    for text in texts:
        report.add(Hit(where, n, e, note) for n, e in matcher.in_text(text))


def _name_hits(name: str, where: str, matcher: Matcher, note: str = "") -> list[Hit]:
    return [Hit(where, None, e, note) for e in matcher.in_name(name)]


# -- the three modes ------------------------------------------------------------------------------


def _shown(path: Path) -> str:
    try:
        return str(path.resolve().relative_to(Path.cwd().resolve()))
    except ValueError:
        return str(path)


def _excluded(name: str, patterns: Sequence[str]) -> bool:
    return any(fnmatch.fnmatch(name, p) for p in patterns)


def _any_part_excluded(path: str, patterns: Sequence[str]) -> bool:
    return any(_excluded(part, patterns) for part in path.split("/"))


def _walk(path: Path, excludes: Sequence[str], failed: list[str]) -> Iterator[Path]:
    if path.is_file():
        yield path
        return

    def unreadable(error: OSError) -> None:
        failed.append(_shown(Path(error.filename)) if error.filename else str(error))

    for root, dirs, files in os.walk(path, onerror=unreadable):
        dirs[:] = sorted(
            d for d in dirs if d not in SKIPPED_DIRS and not _excluded(d, excludes)
        )
        for name in sorted(files):
            if not _excluded(name, excludes):
                yield Path(root) / name


def audit_tree(
    paths: Sequence[str | os.PathLike[str]],
    matcher: Matcher,
    *,
    excludes: Sequence[str] = (),
) -> Report:
    """Search every file under ``paths`` in the working tree."""
    report = Report()
    for given in paths:
        path = Path(given)
        if not path.exists():
            raise AuditError(f"the path {given} does not exist")
        failed: list[str] = []
        for file in _walk(path, excludes, failed):
            where = matcher.mask(_shown(file))
            relative = file.relative_to(path).as_posix() if path.is_dir() else file.name
            report.add(_name_hits(relative, where, matcher))
            try:
                data = file.read_bytes()
            except OSError as error:
                raise AuditError(f"{where} cannot be read ({type(error).__name__})") from None
            _scan_bytes(data, where, matcher, report)
        report.unreadable += [matcher.mask(name) for name in failed]
    return report


def _git(repo: Path, *args: str, stdin: bytes | None = None) -> bytes:
    try:
        done = subprocess.run(
            ["git", "-c", "core.quotepath=off", "-C", str(repo), *args],
            input=stdin,
            capture_output=True,
            check=False,
        )
    except OSError as error:
        raise AuditError(f"git cannot be started ({type(error).__name__})") from None
    if done.returncode != 0:
        message = done.stderr.decode("utf-8", errors="replace").strip().splitlines()
        raise AuditError(f"git {args[0]} failed: {message[-1] if message else done.returncode}")
    return done.stdout


def _pathspecs(paths: Sequence[str | os.PathLike[str]], repo: Path) -> list[str]:
    """Each PATH relative to the repository's top folder (as git takes it)."""
    out = []
    for given in paths:
        path = Path(given)
        absolute = path if path.is_absolute() else Path.cwd() / path
        try:
            relative = absolute.resolve().relative_to(repo.resolve()).as_posix()
        except ValueError:
            raise AuditError(f"the path {given} is not inside the repository {repo}") from None
        out.append(relative or ".")
    return out


def _blobs(repo: Path, oids: Sequence[str]) -> dict[str, bytes]:
    """The contents of these objects, read with one ``git cat-file --batch``."""
    wanted = list(dict.fromkeys(oids))
    if not wanted:
        return {}
    data = _git(repo, "cat-file", "--batch", stdin=("\n".join(wanted) + "\n").encode())
    out: dict[str, bytes] = {}
    at = 0
    for oid in wanted:
        end = data.index(b"\n", at)
        header = data[at:end].split()
        if len(header) != 3 or header[0].decode("ascii", errors="replace") != oid:
            raise AuditError(f"git cat-file gave no object for {oid}")
        size = int(header[2])
        out[oid] = data[end + 1 : end + 1 + size]
        at = end + 1 + size + 1
    return out


def audit_ref(
    paths: Sequence[str | os.PathLike[str]],
    matcher: Matcher,
    *,
    ref: str,
    repo: Path,
    excludes: Sequence[str] = (),
) -> Report:
    """Search the files of ``ref`` under ``paths`` without a checkout."""
    specs = _pathspecs(paths, repo)
    listing = _git(repo, "ls-tree", "-r", "-z", ref, "--", *specs)
    entries = [item for item in listing.split(b"\x00") if item]
    if not entries:
        raise AuditError(f"no file under the given paths at {ref}")
    files: list[tuple[str, str]] = []
    for item in entries:
        head, _, name = item.partition(b"\t")
        parts = head.split()
        if len(parts) != 3 or parts[1] != b"blob":
            continue
        path = name.decode("utf-8", errors="replace")
        if not _any_part_excluded(path, excludes):
            files.append((parts[2].decode("ascii"), path))
    report = Report()
    contents = _blobs(repo, [oid for oid, _ in files])
    for oid, path in files:
        where = f"{ref}:{matcher.mask(path)}"
        report.add(_name_hits(path, where, matcher))
        _scan_bytes(contents[oid], where, matcher, report)
    return report


_HUNK = re.compile(rb"^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@")


def _diff_path(raw: bytes) -> str | None:
    """The path of a ``---``/``+++`` header (None for /dev/null); git's C-style quotes
    and the tab it puts after a name with a space are undone."""
    text = raw.rstrip(b"\r").rstrip(b"\t")
    if text.startswith(b'"') and text.endswith(b'"') and len(text) >= 2:
        text = text[1:-1].decode("unicode_escape").encode("latin-1")
    path = text.decode("utf-8", errors="replace")
    if path == "/dev/null":
        return None
    return path[2:] if path[:2] in ("a/", "b/") else path


def _line_texts(raw: bytes) -> list[str]:
    """The readings of one diff line: UTF-8, or both UTF-8 and cp1252 when it is not."""
    try:
        return [raw.decode("utf-8")]
    except UnicodeDecodeError:
        return [raw.decode("utf-8", errors="replace"), raw.decode("cp1252", errors="replace")]


def _raw_changes(repo: Path, diff: str, specs: Sequence[str]) -> list[dict[str, str]]:
    """``git diff --raw -z``: each changed file's status, modes, objects and paths."""
    output = _git(repo, "diff", "--raw", "-z", "--no-abbrev", "-M", diff, "--", *specs)
    parts = output.split(b"\x00")
    changes = []
    i = 0
    while i < len(parts):
        head = parts[i]
        if not head:
            i += 1
            continue
        fields = head[1:].split() if head.startswith(b":") else []
        if len(fields) != 5:
            raise AuditError("git diff --raw gave a line that is not a change")
        status = fields[4].decode("ascii", errors="replace")
        if status[:1] in ("R", "C"):
            old, new = parts[i + 1], parts[i + 2]
            i += 3
        else:
            old = new = parts[i + 1]
            i += 2
        changes.append(
            {
                "status": status,
                "old_mode": fields[0].decode("ascii"),
                "new_mode": fields[1].decode("ascii"),
                "old": fields[2].decode("ascii"),
                "new": fields[3].decode("ascii"),
                "old_path": old.decode("utf-8", errors="replace"),
                "new_path": new.decode("utf-8", errors="replace"),
            }
        )
    return changes


def audit_diff(
    paths: Sequence[str | os.PathLike[str]],
    matcher: Matcher,
    *,
    diff: str,
    repo: Path,
    include_removed: bool = False,
    excludes: Sequence[str] = (),
) -> Report:
    """Search what ``git diff RANGE`` adds: every changed file's name, the added lines,
    and the whole new version of a changed file whose lines git does not show (and the
    removed lines and old versions, if asked)."""
    specs = _pathspecs(paths, repo)
    report = Report()
    changes = [
        c
        for c in _raw_changes(repo, diff, specs)
        if not _any_part_excluded(c["new_path"], excludes)
        and not _any_part_excluded(c["old_path"], excludes)
    ]
    # the lines git shows
    output = _git(repo, "diff", "--no-color", "--no-ext-diff", "-M", "--unified=0", diff, "--", *specs)
    shown_new: set[str] = set()
    shown_old: set[str] = set()
    old_path = new_path = None
    old_line = new_line = 0
    header = False
    for raw in output.split(b"\n"):
        if raw.startswith(b"diff --git "):
            header, old_path, new_path = True, None, None
            continue
        if header:
            if raw.startswith(b"--- "):
                old_path = _diff_path(raw[4:])
            elif raw.startswith(b"+++ "):
                new_path = _diff_path(raw[4:])
            elif _HUNK.match(raw):
                header = False
                if new_path is not None:
                    shown_new.add(new_path)
                if old_path is not None:
                    shown_old.add(old_path)
            if header:
                continue
        match = _HUNK.match(raw)
        if match:
            old_line, new_line = int(match.group(1)), int(match.group(2))
            continue
        if raw.startswith(b"+") and new_path is not None:
            if not _any_part_excluded(new_path, excludes):
                where = matcher.mask(new_path)
                for text in _line_texts(raw[1:]):
                    report.add(
                        Hit(where, new_line, entry, f"added in {diff}")
                        for _, entry in matcher.in_text(text)
                    )
            new_line += 1
        elif raw.startswith(b"-") and old_path is not None:
            if include_removed and not _any_part_excluded(old_path, excludes):
                where = matcher.mask(old_path)
                for text in _line_texts(raw[1:]):
                    report.add(
                        Hit(where, old_line, entry, f"removed in {diff}; still in the history")
                        for _, entry in matcher.in_text(text)
                    )
            old_line += 1
        elif raw.startswith(b" "):
            old_line += 1
            new_line += 1
    # the names, and the whole versions git shows no lines of
    wanted: list[tuple[str, str, str]] = []
    for c in changes:
        deleted = c["status"].startswith("D")
        if not deleted:
            where = matcher.mask(c["new_path"])
            report.add(_name_hits(c["new_path"], where, matcher, f"named in {diff}"))
            report.files += 1
            if (
                c["new"] not in (NULL_OID, c["old"])
                and c["new_mode"] != SUBMODULE_MODE
                and c["new_path"] not in shown_new
            ):
                wanted.append((c["new"], c["new_path"], f"added in {diff}; git shows no lines, the whole new version was searched"))
        if include_removed and c["old"] not in (NULL_OID, c["new"]) and c["old_mode"] != SUBMODULE_MODE:
            if c["old_path"] not in shown_old:
                wanted.append((c["old"], c["old_path"], f"removed in {diff}; the old version, still in the history"))
    contents = _blobs(repo, [oid for oid, _, _ in wanted])
    for oid, path, note in wanted:
        before = report.files
        _scan_bytes(contents[oid], matcher.mask(path), matcher, report, note)
        report.files = before  # counted above, by its name
    return report


# -- the command line -----------------------------------------------------------------------------


def _repo_root(given: str | None) -> Path | None:
    if given is not None:
        return Path(given)
    try:
        done = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"], capture_output=True, check=False
        )
    except OSError:
        return None
    if done.returncode != 0:
        return None
    return Path(done.stdout.decode("utf-8", errors="replace").strip())


def _say(text: str, stream: TextIO | None = None) -> None:
    stream = stream or sys.stdout
    try:
        stream.write(text + "\n")
    except UnicodeEncodeError:
        stream.write(text.encode("ascii", errors="backslashreplace").decode("ascii") + "\n")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tools.paper.audit_forbidden",
        description="Search repository files for the entries of a forbidden list "
        "(RULES.md rule 20); prints places and entry numbers, never an entry.",
    )
    parser.add_argument("--list", required=True, help="the list file, outside the repository")
    parser.add_argument("paths", nargs="+", help="files or folders to search")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--ref", help="search the files of this commit or branch (no checkout)")
    mode.add_argument("--diff", metavar="RANGE", help="search what this git diff adds")
    parser.add_argument(
        "--include-removed", action="store_true", help="with --diff: also what it removes"
    )
    parser.add_argument("--case-sensitive", action="store_true")
    parser.add_argument(
        "--exclude",
        action="append",
        default=[],
        metavar="PATTERN",
        help="a file or folder name pattern to leave out (repeatable)",
    )
    parser.add_argument("--repo", help="the repository's top folder (default: git's, from here)")
    parser.add_argument(
        "--verbose", action="store_true", help="also name each binary file that was skipped"
    )
    args = parser.parse_args(argv)
    if args.include_removed and not args.diff:
        parser.error("--include-removed needs --diff")
    held: dict[str, Matcher] = {}
    try:
        repo = _repo_root(args.repo)
        git_mode = bool(args.ref or args.diff)
        if git_mode and repo is None:
            raise AuditError("--ref and --diff need a git repository (give --repo)")
        entries, digest = read_list(args.list)  # read first: every refusal after it is masked
        held["matcher"] = matcher = Matcher(entries, case_sensitive=args.case_sensitive)
        check_list_place(args.list, [] if git_mode else args.paths, repo)
        for entry in entries:
            if len(entry.text) < SHORT_ENTRY:
                _say(
                    f"warning: entry {entry.line} is shorter than {SHORT_ENTRY} characters",
                    sys.stderr,
                )
        if args.ref:
            report = audit_ref(args.paths, matcher, ref=args.ref, repo=repo, excludes=args.exclude)
            what = f"at {args.ref}"
        elif args.diff:
            report = audit_diff(
                args.paths,
                matcher,
                diff=args.diff,
                repo=repo,
                include_removed=args.include_removed,
                excludes=args.exclude,
            )
            what = f"in the diff {args.diff}"
        else:
            report = audit_tree(args.paths, matcher, excludes=args.exclude)
            what = "in the working tree"
    except Exception as error:  # noqa: BLE001 - every failure is a refusal (exit 2), masked
        text = str(error) if isinstance(error, AuditError) else f"unexpected {type(error).__name__}: {error}"
        if "matcher" in held:
            text = held["matcher"].mask(text)
        _say(f"audit refused: {text}", sys.stderr)
        return EXIT_REFUSED
    for hit in report.hits:
        _say(hit.text())
    if args.verbose:
        for name in report.binary:
            _say(f"binary, not searched: {name}")
    for name in report.unreadable:
        _say(f"could not be read, not searched: {name}", sys.stderr)
    places = len({h.where for h in report.hits})
    _say(
        f"audit {what}: {len(report.hits)} hit(s) in {places} file(s); "
        f"{report.files} file(s) searched, {report.members} zip member(s), "
        f"{len(report.binary)} binary file(s) skipped, {report.mixed} not UTF-8 (searched as UTF-8 "
        f"and cp1252), {len(report.unreadable)} folder(s) not readable; "
        f"{len(entries)} entries; list sha256 {digest}; "
        f"{'case-sensitive' if args.case_sensitive else 'case ignored'}"
    )
    if report.hits:
        return EXIT_HITS
    return EXIT_REFUSED if report.unreadable else EXIT_CLEAN


if __name__ == "__main__":
    sys.exit(main())
