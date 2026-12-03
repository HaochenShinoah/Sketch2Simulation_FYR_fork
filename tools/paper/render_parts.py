"""A renderer of PARTS.md with its evidence checked (sprint stream P-S1, task 4).

Run from the repository with ``python -m tools.paper.render_parts [--ref REF]`` (or by its
path). It reads ``docs/optimization/sprint/PARTS.md`` from the working tree, or from a ref
(``--ref origin/sprint/dec7``: ``git show``), and prints each of its tables with one more
column, "evidence checked". For every evidence entry of a row (the columns "Evidence",
"Commit" and "Run folder"; entries are split at ";"):

- a commit id (7 to 40 hex digits, with at least one digit and one letter; or 7 to 12
  digits only, where the entry writes "at <id>" or "commit <id>") must exist:
  ``git cat-file -e <id>^{commit}``;
- a repository path in backticks (under ``docs/``, ``sketch2sim/``, ``tools/``, ``tests/``,
  ``images/`` or ``benchmarks/``) must exist at that ref (or in the working tree without
  ``--ref``);
- a run folder in backticks (``runs/...``) is looked for on this machine, under the main
  checkout's folder (``--runs-root``); when it is absent the entry reads "not on this
  machine", which is not a failure;
- a branch in backticks (``sprint/...``) is looked for among the remote and local branches.

It writes nothing into the repository (``--out`` refuses a path inside it). Exit codes: 0
every commit and repository path found; 1 one of them missing; 2 refused or an error (PARTS.md cannot
be read, not a git repository). Git's output is read as UTF-8 (bad bytes replaced), whatever
the machine's code page.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

__all__ = ["Table", "main", "main_checkout", "parse_tables", "render", "split_cells"]

PARTS = "docs/optimization/sprint/PARTS.md"
EVIDENCE_COLUMNS = ("evidence", "commit", "run folder")
REPO_TOPS = ("docs", "sketch2sim", "tools", "tests", "images", "benchmarks")
_HEX = re.compile(r"(?<![0-9A-Za-z])[0-9a-f]{7,40}(?![0-9A-Za-z])")
_TICKS = re.compile(r"`([^`]+)`")
_BRANCH = re.compile(r"sprint/[A-Za-z0-9._-]+")
_DIGIT_ID = re.compile(r"(?:\bat|\bcommit)\s+`?([0-9]{7,12})(?![0-9A-Za-z])")


class Refused(Exception):
    """PARTS.md or the repository cannot be read (exit 2)."""


@dataclass
class Table:
    heading: str
    header: list[str]
    rows: list[list[str]] = field(default_factory=list)


def _cells(line: str) -> list[str]:
    body = line.strip()
    if body.startswith("|"):
        body = body[1:]
    if body.endswith("|") and not body.endswith("\\|"):
        body = body[:-1]
    cells, current, i = [], "", 0
    while i < len(body):
        if body[i] == "\\" and i + 1 < len(body) and body[i + 1] == "|":
            current += "|"
            i += 2
            continue
        if body[i] == "|":
            cells.append(current.strip())
            current = ""
        else:
            current += body[i]
        i += 1
    cells.append(current.strip())
    return cells


def parse_tables(text: str) -> list[Table]:
    """Every Markdown table of the text, with the heading it stands under."""
    tables: list[Table] = []
    heading = ""
    lines = text.replace("\r\n", "\n").split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        if line.startswith("#"):
            heading = line.lstrip("#").strip()
        if line.lstrip().startswith("|") and i + 1 < len(lines) and re.fullmatch(r"\s*\|?[\s:|-]+\|?\s*", lines[i + 1]):
            table = Table(heading, _cells(line))
            i += 2
            while i < len(lines) and lines[i].lstrip().startswith("|"):
                table.rows.append(_cells(lines[i]))
                i += 1
            tables.append(table)
            continue
        i += 1
    return tables


class Repo:
    def __init__(self, root: Path, ref: str | None, runs_root: Path) -> None:
        self.root, self.ref, self.runs_root = root, ref, runs_root

    def git(self, *args: str) -> tuple[int, str]:
        try:
            done = subprocess.run(
                ["git", "--no-optional-locks", "-C", str(self.root), *args],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
        except OSError as error:
            raise Refused(f"git cannot be started ({type(error).__name__})") from None
        return done.returncode, done.stdout

    def commit_exists(self, sha: str) -> bool:
        return self.git("cat-file", "-e", f"{sha}^{{commit}}")[0] == 0

    def path_exists(self, path: str) -> bool:
        clean = path.rstrip("/")
        if self.ref is None:
            return (self.root / clean).exists()
        return self.git("cat-file", "-e", f"{self.ref}:{clean}")[0] == 0

    def branch_exists(self, branch: str) -> bool:
        for ref in (f"refs/remotes/origin/{branch}", f"refs/heads/{branch}"):
            if self.git("rev-parse", "--verify", "--quiet", ref)[0] == 0:
                return True
        return False

    def read_parts(self, parts: str) -> str:
        if self.ref is None:
            path = self.root / parts
            if not path.is_file():
                raise Refused(f"{path} does not exist")
            return path.read_text(encoding="utf-8")
        code, text = self.git("show", f"{self.ref}:{parts}")
        if code != 0:
            raise Refused(f"{parts} cannot be read at {self.ref}")
        return text


def check_entry(entry: str, repo: Repo) -> tuple[list[str], bool]:
    """``(findings, every commit and repository path found)`` for one evidence entry."""
    findings: list[str] = []
    ok = True
    for span in _TICKS.findall(entry):
        path = span.strip().replace("\\", "/")
        if " " in path or "/" not in path:
            continue
        top = path.split("/", 1)[0]
        if top == "runs":
            found = (repo.runs_root / path).exists()
            findings.append(f"`{path}`: {'run folder found' if found else 'not on this machine'}")
        elif top in REPO_TOPS:
            found = repo.path_exists(path)
            ok = ok and found
            where = f"at {repo.ref}" if repo.ref else "in the working tree"
            findings.append(f"`{path}`: {'found' if found else 'MISSING'} {where}")
        elif _BRANCH.fullmatch(path):
            found = repo.branch_exists(path)
            findings.append(f"`{path}`: {'branch found' if found else 'branch not found'}")
    outside_ticks = _TICKS.sub(" ", entry)
    candidates = _HEX.findall(outside_ticks) + [s.strip() for s in _TICKS.findall(entry) if _HEX.fullmatch(s.strip())]
    digits_only = set(_DIGIT_ID.findall(entry))  # "at 6823309": an id of digits only
    for sha in dict.fromkeys(candidates):
        if not (re.search(r"[0-9]", sha) and (re.search(r"[a-f]", sha) or sha in digits_only)):
            continue
        found = repo.commit_exists(sha)
        ok = ok and found
        findings.append(f"{sha}: {'commit found' if found else 'COMMIT MISSING'}")
    return findings, ok


def render(tables: Sequence[Table], repo: Repo) -> tuple[str, bool]:
    out: list[str] = []
    all_ok = True
    for table in tables:
        columns = [i for i, name in enumerate(table.header) if name.strip().lower() in EVIDENCE_COLUMNS]
        out += ["", f"## {table.heading}", ""]
        header = table.header + (["evidence checked"] if columns else [])
        out.append("| " + " | ".join(header) + " |")
        out.append("|" + "---|" * len(header))
        for row in table.rows:
            cells = row + [""] * (len(table.header) - len(row))
            if columns:
                findings: list[str] = []
                for i in columns:
                    for entry in cells[i].split(";"):
                        found, ok = check_entry(entry, repo)
                        findings += found
                        all_ok = all_ok and ok
                cells = cells + ["; ".join(findings) if findings else "nothing to check"]
            out.append("| " + " | ".join(c.replace("|", "\\|") for c in cells) + " |")
    return "\n".join(out).lstrip("\n") + "\n", all_ok


def _toplevel(start: Path) -> Path | None:
    try:
        done = subprocess.run(
            ["git", "-C", str(start), "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except OSError:
        return None
    return Path(done.stdout.strip()) if done.returncode == 0 else None


def _main_checkout(root: Path) -> Path:
    """The main checkout's folder (where the git-ignored run folders live), also from a
    worktree."""
    try:
        done = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--path-format=absolute", "--git-common-dir"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except OSError:
        return root
    common = Path(done.stdout.strip()) if done.returncode == 0 else None
    return common.parent if common is not None and common.name == ".git" else root


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m tools.paper.render_parts",
        description="Print PARTS.md's tables with every evidence entry checked.",
    )
    parser.add_argument("--ref", help="read PARTS.md and check paths at this ref (for example origin/sprint/dec7)")
    parser.add_argument("--repo", type=Path, help="the repository (default: git's, from here)")
    parser.add_argument("--parts", default=PARTS, help=f"the path of PARTS.md in the repository (default {PARTS})")
    parser.add_argument("--runs-root", type=Path, help="where run folders are looked for (default: the main checkout)")
    parser.add_argument("--out", type=Path, help="also write the rendering here (outside the repository)")
    args = parser.parse_args(argv)
    try:
        root = args.repo or _toplevel(Path.cwd())
        if root is None or not root.is_dir():
            raise Refused("not inside a git repository (give --repo)")
        root = root.resolve()
        if args.out is not None:
            try:
                args.out.resolve().relative_to(root)
                raise Refused(f"the output {args.out} lies inside the repository")
            except ValueError:
                pass
        repo = Repo(root, args.ref, (args.runs_root or _main_checkout(root)).resolve())
        tables = parse_tables(repo.read_parts(args.parts))
        if not tables:
            raise Refused("PARTS.md holds no table")
        text, ok = render(tables, repo)
    except Exception as error:  # noqa: BLE001 - every failure is exit 2
        kind = "" if isinstance(error, Refused) else f"{type(error).__name__}: "
        print(f"render_parts refused: {kind}{error}", file=sys.stderr)
        return 2
    title = f"# PARTS.md rendered ({args.ref or 'working tree'}), evidence checked\n"
    sys.stdout.write(title + "\n" + text)
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(title + "\n" + text, encoding="utf-8")
    return 0 if ok else 1


split_cells = _cells
"""One table line's cells (an escaped pipe kept); public for the paper tables."""
main_checkout = _main_checkout
"""The main checkout of a worktree; public for the paper tables."""


if __name__ == "__main__":
    sys.exit(main())
