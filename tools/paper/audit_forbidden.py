"""The anti-pre-feed audit of RULES.md rule 20 (sprint stream P-S1, script 1).

Run from the repository with ``python -m tools.paper.audit_forbidden --list LIST PATH ...``.

``LIST`` is a text file kept outside the repository: one forbidden string per line
(blank lines are skipped; each entry is stripped of surrounding white space). The
script reads it into memory only. It never prints, writes or copies an entry: a hit is
printed as the file, the line number and the entry's line number in the list file, and
every printed path has each entry masked as ``***``. The list's SHA-256 is printed, so
that the run can be matched with the hash that FREEZE.md holds.

Three ways to choose what is searched (the PATHs are files or folders):

- the working tree (default): every file under the PATHs, except the folders
  ``.git``, ``.venv``, the caches and any ``--exclude`` pattern;
- ``--ref REF``: the files of a commit or branch (``git ls-tree``, ``git cat-file``),
  read without a checkout, for example every progress note at a stream's branch head;
- ``--diff RANGE``: the lines that the diff ``RANGE`` adds (``git diff -U0``), with
  their line numbers in the new file; ``--include-removed`` also searches the removed
  lines (a removed line still lives in the history).

What counts as text: a file with a UTF-8, UTF-16 or UTF-32 byte-order mark, or one with
no NUL byte (decoded as UTF-8, else as cp1252). A file with a NUL byte is binary and is
skipped and counted, except a zip container (``.xlsx``, ``.docx`` and the like), whose
members are searched as text (a hit names the member). File and folder names are
searched too. Lines are counted at each line feed, as git and editors count them.
Matching is a plain substring search that ignores case by default (it finds every hit
that a case-sensitive search finds); ``--case-sensitive`` turns that off.

Exit codes: 0 no hit; 1 one hit or more; 2 refused (no list, an empty list, a list
inside the repository or inside a searched path, a PATH that does not exist or matches
no file, a git error). The script writes no file.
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

_BOMS: tuple[tuple[bytes, str], ...] = (
    (b"\x00\x00\xfe\xff", "utf-32-be"),
    (b"\xff\xfe\x00\x00", "utf-32-le"),
    (b"\xef\xbb\xbf", "utf-8-sig"),
    (b"\xfe\xff", "utf-16-be"),
    (b"\xff\xfe", "utf-16-le"),
)


class AuditError(Exception):
    """A refusal (exit 2). Its text never holds an entry of the list."""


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
    cp1252: int = 0
    members: int = 0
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


def read_list(path: str | os.PathLike[str]) -> tuple[list[Entry], str]:
    """The entries of the list file and the file's SHA-256 (refused when unreadable or
    empty). No error text holds anything of an entry."""
    file = Path(path)
    if not file.is_file():
        raise AuditError(f"the list file {file} does not exist")
    data = file.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    text, _ = decode_text(data)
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


def decode_text(data: bytes) -> tuple[str | None, str]:
    """``(text, encoding)``; ``(None, "binary")`` for bytes with a NUL byte and no
    byte-order mark."""
    for bom, encoding in _BOMS:
        if data.startswith(bom):
            return data.decode(encoding, errors="replace"), encoding
    if b"\x00" in data:
        return None, "binary"
    try:
        return data.decode("utf-8"), "utf-8"
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace"), "cp1252"


class Matcher:
    """Finds the entries in a text; masks them in a name."""

    def __init__(self, entries: Sequence[Entry], *, case_sensitive: bool) -> None:
        self.entries = list(entries)
        self.case_sensitive = case_sensitive
        self._keys = [e.text if case_sensitive else e.text.casefold() for e in self.entries]
        flags = 0 if case_sensitive else re.IGNORECASE
        self._patterns = [re.compile(re.escape(e.text), flags) for e in self.entries]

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
        for pattern in self._patterns:
            text = pattern.sub(MASK, text)
        return text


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
                member, _ = decode_text(archive.read(info))
                report.members += 1
                if member is None:
                    report.binary.append(inner)
                    continue
                report.add(Hit(inner, n, e, note) for n, e in matcher.in_text(member))
    except (zipfile.BadZipFile, RuntimeError, NotImplementedError, OSError, EOFError):
        return False
    return True


def _scan_bytes(data: bytes, where: str, matcher: Matcher, report: Report, note: str = "") -> None:
    """Search one file's bytes (a zip container's members too)."""
    report.files += 1
    text, encoding = decode_text(data)
    if text is None:
        if zipfile.is_zipfile(io.BytesIO(data)) and _scan_zip(data, where, matcher, report, note):
            return
        report.binary.append(where)
        return
    if encoding == "cp1252":
        report.cp1252 += 1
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


def _walk(path: Path, excludes: Sequence[str]) -> Iterator[Path]:
    if path.is_file():
        yield path
        return
    for root, dirs, files in os.walk(path):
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
        for file in _walk(path, excludes):
            where = matcher.mask(_shown(file))
            relative = file.relative_to(path).as_posix() if path.is_dir() else file.name
            report.add(_name_hits(relative, where, matcher))
            try:
                data = file.read_bytes()
            except OSError as error:
                raise AuditError(f"{where} cannot be read ({type(error).__name__})") from None
            _scan_bytes(data, where, matcher, report)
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
    blobs: list[tuple[str, str]] = []
    for item in entries:
        head, _, name = item.partition(b"\t")
        parts = head.split()
        if len(parts) != 3 or parts[1] != b"blob":
            continue
        path = name.decode("utf-8", errors="replace")
        if not _any_part_excluded(path, excludes):
            blobs.append((parts[2].decode("ascii"), path))
    report = Report()
    if not blobs:
        return report
    data = _git(repo, "cat-file", "--batch", stdin=("\n".join(o for o, _ in blobs) + "\n").encode())
    at = 0
    for oid, path in blobs:
        end = data.index(b"\n", at)
        header = data[at:end].split()
        if len(header) != 3 or header[0].decode("ascii", errors="replace") != oid:
            raise AuditError(f"git cat-file gave an unexpected answer for {matcher.mask(path)}")
        size = int(header[2])
        content = data[end + 1 : end + 1 + size]
        at = end + 1 + size + 1
        where = f"{ref}:{matcher.mask(path)}"
        report.add(_name_hits(path, where, matcher))
        _scan_bytes(content, where, matcher, report)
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


def audit_diff(
    paths: Sequence[str | os.PathLike[str]],
    matcher: Matcher,
    *,
    diff: str,
    repo: Path,
    include_removed: bool = False,
    excludes: Sequence[str] = (),
) -> Report:
    """Search the lines that ``git diff RANGE`` adds (and removes, if asked)."""
    specs = _pathspecs(paths, repo)
    output = _git(
        repo, "diff", "--no-color", "--no-ext-diff", "--unified=0", diff, "--", *specs
    )
    report = Report()
    old_path = new_path = None
    old_line = new_line = 0
    header = False
    pair = ""
    counted: set[str] = set()
    for raw in output.split(b"\n"):
        if raw.startswith(b"diff --git "):
            header, old_path, new_path = True, None, None
            pair = raw[len(b"diff --git ") :].decode("utf-8", errors="replace")
            continue
        if header:
            if raw.startswith(b"--- "):
                old_path = _diff_path(raw[4:])
            elif raw.startswith(b"+++ "):
                new_path = _diff_path(raw[4:])
                if new_path is not None and not _any_part_excluded(new_path, excludes):
                    where = matcher.mask(new_path)
                    report.add(_name_hits(new_path, where, matcher, f"named in {diff}"))
            elif raw.startswith(b"rename to "):
                renamed = raw[len(b"rename to ") :].decode("utf-8", errors="replace")
                if not _any_part_excluded(renamed, excludes):
                    report.add(_name_hits(renamed, matcher.mask(renamed), matcher, f"named in {diff}"))
            elif raw.startswith(b"Binary files "):
                report.binary.append(matcher.mask(new_path or old_path or pair))
            elif _HUNK.match(raw):
                header = False
            if header:
                continue
        match = _HUNK.match(raw)
        if match:
            old_line, new_line = int(match.group(1)), int(match.group(2))
            continue
        if raw.startswith(b"+") and new_path is not None:
            if not _any_part_excluded(new_path, excludes):
                if new_path not in counted:
                    counted.add(new_path)
                    report.files += 1
                line = raw[1:].decode("utf-8", errors="replace")
                where = matcher.mask(new_path)
                report.add(
                    Hit(where, new_line, entry, f"added in {diff}")
                    for _, entry in matcher.in_text(line)
                )
            new_line += 1
        elif raw.startswith(b"-") and old_path is not None:
            if include_removed and not _any_part_excluded(old_path, excludes):
                line = raw[1:].decode("utf-8", errors="replace")
                where = matcher.mask(old_path)
                report.add(
                    Hit(where, old_line, entry, f"removed in {diff}; still in the history")
                    for _, entry in matcher.in_text(line)
                )
            old_line += 1
        elif raw.startswith(b" "):
            old_line += 1
            new_line += 1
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
    mode.add_argument("--diff", metavar="RANGE", help="search the lines this git diff adds")
    parser.add_argument(
        "--include-removed", action="store_true", help="with --diff: also the removed lines"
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
    try:
        repo = _repo_root(args.repo)
        git_mode = bool(args.ref or args.diff)
        if git_mode and repo is None:
            raise AuditError("--ref and --diff need a git repository (give --repo)")
        check_list_place(args.list, [] if git_mode else args.paths, repo)
        entries, digest = read_list(args.list)
        matcher = Matcher(entries, case_sensitive=args.case_sensitive)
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
    except AuditError as error:
        _say(f"audit refused: {error}", sys.stderr)
        return EXIT_REFUSED
    for hit in report.hits:
        _say(hit.text())
    if args.verbose:
        for name in report.binary:
            _say(f"binary, not searched: {name}")
    places = len({h.where for h in report.hits})
    _say(
        f"audit {what}: {len(report.hits)} hit(s) in {places} file(s); "
        f"{report.files} file(s) searched, {report.members} zip member(s), "
        f"{len(report.binary)} binary file(s) skipped, {report.cp1252} read as cp1252; "
        f"{len(entries)} entries; list sha256 {digest}; "
        f"{'case-sensitive' if args.case_sensitive else 'case ignored'}"
    )
    return EXIT_HITS if report.hits else EXIT_CLEAN


if __name__ == "__main__":
    sys.exit(main())
