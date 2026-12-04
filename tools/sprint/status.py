"""The status page: one screen for every stream branch and, with --run, one run folder.

    python tools/sprint/status.py [--no-fetch] [--remote origin] [--run <run folder>]

After ``git fetch <remote>`` (skipped with --no-fetch) it prints, for each branch under
``<remote>/sprint/``: its last commit (hash, time, subject); for the progress notes that
the branch owns (``docs/optimization/sprint/progress/<stream>.md``, read at the head of
the newest branch whose name holds the stream's name and that holds the note), the first
line of the section "Next step"; and every request addressed to a named stream or to the
custodian, from the section "Requests to other streams" of each note and the section
"Requests" of ``REHEARSALS.md``. At the end
it lists the requests again by the stream they are addressed to. With --run it prints the
stage lines of ``<run folder>/status.jsonl`` (stage, start, end, exit code, deadline).

It writes nothing in the working tree (git fetch updates the remote-tracking refs only),
and it reads every note at its branch head only (RULES.md section 3, rule 15).

Exit codes: 0 done; 2 git failed, or --run names a folder without status.jsonl.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
NOTES = "docs/optimization/sprint/progress"
REHEARSALS = "docs/optimization/sprint/REHEARSALS.md"
STREAM = re.compile(r"\b([A-Z]-(?:S\d|R|CB))\b")
"""A stream's name: A-S1, B-S2, C-R, C-CB, P-S1, R-S1 and the like."""
ADDRESSEE = re.compile(r"\b([A-Z]-(?:S\d|R|CB)|[Cc]ustodian)\b")
"""The addressee of a request: a stream's name, or the custodian."""
REQUEST_SECTIONS = ("requests to other streams", "requests")
WIDTH = 200
"""Characters of a request or a next step on the screen (the note holds the whole line)."""
EXIT_OK, EXIT_GIT = 0, 2


class GitFailed(RuntimeError):
    pass


def git(repo: Path, *args: str) -> str:
    try:
        done = subprocess.run(["git", *args], cwd=repo, capture_output=True, timeout=120, check=False)
    except (OSError, subprocess.SubprocessError) as error:
        raise GitFailed(f"git {args[0]}: {type(error).__name__}") from None
    if done.returncode != 0:
        raise GitFailed(f"git {' '.join(args[:2])}: exit {done.returncode}: {done.stderr.decode('utf-8', 'replace').strip()}")
    return done.stdout.decode("utf-8", "replace")


@dataclass
class Branch:
    name: str
    commit: str
    time: str
    subject: str
    unix: int = 0
    notes: dict[str, str] = field(default_factory=dict)


def sections(text: str) -> dict[str, list[str]]:
    """The lines of each ``## `` section of a note, by its lowered title."""
    found: dict[str, list[str]] = {}
    current = None
    for line in text.splitlines():
        if line.startswith("## "):
            current = line[3:].strip().lower()
            found[current] = []
        elif current is not None:
            found[current].append(line)
    return found


def next_step(text: str) -> str:
    for line in sections(text).get("next step", []):
        if line.strip():
            return line.strip()
    return "(no section 'Next step')"


def requests(text: str, sender: str) -> list[tuple[str, str]]:
    """``(addressee, line)`` for each line of a requests section that names a stream
    other than the sender, or the custodian (the first one named)."""
    found = []
    for title, lines in sections(text).items():
        if title not in REQUEST_SECTIONS:
            continue
        for line in lines:
            stripped = line.strip()
            if not stripped or stripped.lower().startswith(("none", "(none")):
                continue
            named = (name.lower() if name.lower() == "custodian" else name for name in ADDRESSEE.findall(stripped))
            names = [name for name in named if name != sender]
            if names:
                found.append((names[0], stripped))
    return found


def branches(repo: Path, remote: str) -> list[Branch]:
    out = git(
        repo,
        "for-each-ref",
        "--sort=refname",
        "--format=%(refname:short)%09%(objectname:short)%09%(committerdate:iso-strict)"
        "%09%(committerdate:unix)%09%(subject)",
        f"refs/remotes/{remote}/sprint/",
    )
    result = []
    for line in out.splitlines():
        parts = line.split("\t", 4)
        if len(parts) == 5:
            name, commit, time, unix, subject = parts
            result.append(Branch(name, commit, time, subject, int(unix) if unix.isdigit() else 0))
    return result


def notes_on(repo: Path, branch: str) -> list[str]:
    out = git(repo, "ls-tree", "--name-only", f"{branch}:{NOTES}") if _has_path(repo, branch, NOTES) else ""
    return sorted(name[:-3] for name in out.splitlines() if name.endswith(".md"))


def _has_path(repo: Path, branch: str, path: str) -> bool:
    try:
        git(repo, "cat-file", "-e", f"{branch}:{path}")
    except GitFailed:
        return False
    return True


def owner(stream: str, candidates: list[Branch], holds: dict[str, set[str]] | None = None) -> Branch | None:
    """The newest branch whose name holds the stream's name (``C-R`` in
    ``sprint/c-r-rehearsal``) and that holds the stream's note (``holds``: the streams
    whose note each branch holds)."""
    key = stream.lower()
    mine = [
        b
        for b in candidates
        if re.search(rf"/sprint/{re.escape(key)}(?:-|$)", b.name) and (holds is None or stream in holds.get(b.name, ()))
    ]
    return max(mine, key=lambda b: b.unix) if mine else None


def short(text: str, limit: int) -> str:
    text = " ".join(text.split())
    return text if len(text) <= limit else text[: limit - 3] + "..."


def render(repo: Path, remote: str, fetched: bool) -> list[str]:
    found = branches(repo, remote)
    lines = [f"status of {remote}/sprint/* ({'after git fetch' if fetched else 'without git fetch'})", ""]
    by_stream: dict[str, list[tuple[str, str]]] = {}
    holds = {b.name: set(notes_on(repo, b.name)) for b in found}
    streams = sorted({s for names in holds.values() for s in names})
    owned = {s: owner(s, found, holds) for s in streams}
    for branch in found:
        lines.append(f"{branch.name}  {branch.commit}  {branch.time}  {branch.subject}")
        for stream, home in owned.items():
            if home is not branch:
                continue
            text = git(repo, "show", f"{branch.name}:{NOTES}/{stream}.md")
            lines.append(f"  {stream} next step: {short(next_step(text), WIDTH)}")
            for addressee, request in requests(text, stream):
                lines.append(f"  {stream} -> {addressee}: {short(request, WIDTH)}")
                by_stream.setdefault(addressee, []).append((stream, request))
        if _has_path(repo, branch.name, REHEARSALS) and any(home is branch for s, home in owned.items() if s == "C-R"):
            text = git(repo, "show", f"{branch.name}:{REHEARSALS}")
            for addressee, request in requests(text, "C-R"):
                lines.append(f"  REHEARSALS.md -> {addressee}: {short(request, WIDTH)}")
                by_stream.setdefault(addressee, []).append(("C-R (REHEARSALS.md)", request))
    lines += ["", "requests by the stream they are addressed to:"]
    if not by_stream:
        lines.append("  (none)")
    for addressee in sorted(by_stream):
        lines.append(f"  {addressee}:")
        for sender, request in by_stream[addressee]:
            lines.append(f"    from {sender}: {short(request, WIDTH)}")
    return lines


def run_lines(folder: Path) -> list[str]:
    path = Path(folder) / "status.jsonl"
    rows = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        try:
            item = json.loads(raw)
        except ValueError:
            continue
        rows.append(
            f"  {item.get('stage', '?'):8s} {item.get('start', '?')} -> {item.get('end', '?')}"
            f"  exit {item.get('exit_code')}  deadline {item.get('deadline_s')} s"
            + ("  TIMED OUT" if item.get("timed_out") else "")
            + ("  INTERRUPTED (Ctrl+C)" if item.get("interrupted") else "")
            + ("  REVIEWER INTERRUPTED (Ctrl+C)" if item.get("reviewer_interrupted") else "")
        )
    return [f"run folder {folder}:", *rows]


def main(argv: Sequence[str] | None = None, *, repo: Path | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python tools/sprint/status.py",
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--no-fetch", action="store_true", help="do not run git fetch first")
    parser.add_argument("--remote", default="origin")
    parser.add_argument("--run", type=Path, default=None, help="a run folder of tools/sprint/run_case.py")
    args = parser.parse_args(argv)
    repo = Path(repo) if repo is not None else REPO
    try:
        if not args.no_fetch:
            git(repo, "fetch", "--quiet", args.remote)
        lines = render(repo, args.remote, not args.no_fetch)
    except GitFailed as error:
        print(f"git failed: {error}", file=sys.stderr)
        return EXIT_GIT
    if args.run is not None:
        if not (args.run / "status.jsonl").is_file():
            print(f"{args.run} holds no status.jsonl", file=sys.stderr)
            return EXIT_GIT
        lines += ["", *run_lines(args.run)]
    for stream in (sys.stdout,):
        try:
            stream.reconfigure(errors="replace")
        except Exception:  # noqa: BLE001 - a captured stream
            pass
    print("\n".join(lines))
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
