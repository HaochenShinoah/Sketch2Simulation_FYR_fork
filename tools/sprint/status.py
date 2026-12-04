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
stage lines of ``<run folder>/status.jsonl`` (stage, start, end, exit code, deadline), and
whether the folder is an attempt (amendment 96, 96.6, item 1): the key "attempt" of the
end line after the last start line of its ``run_case_log.jsonl``, else the key "attempt"
of its ``level.json``; when that start line has no end line after it, that the command
still runs or ended without its records (an exit 1, or a process ended from outside),
which counts once it has ended so; for a --search-only line, that the folder counts as one
attempt (a search command adds none: amendment 111, 111.5, item 1; 117.6, item 3). It
flags a folder whose ``run_case_log.jsonl`` holds more than one start line where a later one
is not a --search-only line: two commands wrote into one folder (one command per folder:
amendment 117, 117.6, item 2 (d)). It also prints the stop record's stage and class, read
from ``stop_record_public.json`` alone (``stop_record.json`` is only named), and after a
stage line marked INTERRUPTED with exit 0 that the stage stopped (amendment 94, 94.3).

It writes nothing in the working tree (git fetch updates the remote-tracking refs only),
and it reads every note at its branch head only (RULES.md section 3, rule 15).

Exit codes: 0 done; 2 git failed, or --run names a folder with neither status.jsonl nor
run_case_log.jsonl.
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


def _json_lines(path: Path) -> list[dict]:
    """The JSON objects of a JSON-lines file, in order; other lines and a missing file give none."""
    if not path.is_file():
        return []
    items = []
    for raw in path.read_text(encoding="utf-8").splitlines():
        try:
            item = json.loads(raw)
        except ValueError:
            continue
        if isinstance(item, dict):
            items.append(item)
    return items


def attempt_line(folder: Path) -> str:
    """Whether a run folder is an attempt (amendment 96, 96.6, item 1): when the last start
    line of its run_case_log.jsonl has no end line after it, the command still runs (its
    verdict comes with its end line) or it ended without its records (an exit 1, or a process
    ended from outside), which counts as an attempt, or, for a --search-only line, the folder
    counts as one attempt (a search command adds none: 111.5, item 1; worded so by 117.6,
    item 3); else the key "attempt" of that end line, which run_case.py made from the final
    state, else the key "attempt" of its level.json (an end line written before the key
    existed). The exceptions of PLAN.md rule 10 stay Haochen's."""
    folder = Path(folder)
    lines = _json_lines(folder / "run_case_log.jsonl")
    starts = [index for index, item in enumerate(lines) if item.get("event") == "start"]
    ends = [item for item in lines[starts[-1] + 1:] if item.get("event") == "end"] if starts else []
    if starts and not ends and lines[starts[-1]].get("search_only") is True:
        return (
            "attempt: the last start line of run_case_log.jsonl, a --search-only line, has no end line after "
            "it: the command still runs (its verdict comes with its end line), or it ended without its records "
            "(an exit 1, or a process ended from outside); either way the folder counts as one attempt (a "
            "search command adds none: 111.5, item 1; 117.6, item 3; the exceptions of PLAN.md rule 10 are "
            "Haochen's)"
        )
    if starts and not ends:
        return (
            "attempt: the last start line of run_case_log.jsonl has no end line after it: the command "
            "still runs (its verdict comes with its end line), or it ended without its records (an exit 1, "
            "or a process ended from outside), which counts as an attempt (96.6, item 1; the exceptions of "
            "PLAN.md rule 10 are Haochen's)"
        )
    attempt = ends[-1].get("attempt") if ends else None
    source = "the end line"
    if not isinstance(attempt, dict):
        try:
            level = json.loads((folder / "level.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            level = None
        attempt, source = (level.get("attempt") if isinstance(level, dict) else None), "level.json"
    if not isinstance(attempt, dict):
        return "attempt: no verdict (no end line or level.json with the key attempt, and no start line without its end)"
    verdict = {True: "counts", False: "does not count"}.get(attempt.get("counts"), "not known")
    return f"attempt: {verdict} ({attempt.get('why')}; from {source})"


def commands_line(folder: Path) -> str | None:
    """A flag when the run folder's run_case_log.jsonl holds more than one start line and a
    later one is not a --search-only line (its key search_only is not true): two commands
    wrote into one folder, which run_case.py refuses (one command per folder: amendment 117,
    117.6, item 2 (d)); a folder of a build before that rule may show it. None otherwise:
    the later lines of a base-case attempt's folder are its --search-only command and its
    retries."""
    starts = [item for item in _json_lines(Path(folder) / "run_case_log.jsonl") if item.get("event") == "start"]
    others = [
        f"start line {number}, process id {item.get('pid')}"
        for number, item in enumerate(starts, start=1)
        if number > 1 and item.get("search_only") is not True
    ]
    if not others:
        return None
    return (
        f"FLAG: run_case_log.jsonl holds {len(starts)} start lines, and a later one is not a --search-only line "
        f"({'; '.join(others)}): more than one command wrote into this folder (one command per folder: amendment "
        "117, 117.6, item 2 (d))"
    )


def stop_line(folder: Path) -> str:
    """The stop record's stage and class, read from stop_record_public.json alone, which the
    chain writes first; or that none stands (amendment 94, 94.3, item 3: a line that one
    Ctrl+C met may say exit 0, and only the stop record says that it stopped).
    stop_record.json is only named, never read: until Haochen has classified a test's stop,
    its watcher reads only status.jsonl, level.json and stop_record_public.json
    (START_PROMPTS.md)."""
    folder = Path(folder)
    public = folder / "stop_record_public.json"
    try:
        record = json.loads(public.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        record = None
    if isinstance(record, dict):
        return f"stop record: stage {record.get('stage')}, class {record.get('error_class')}"
    if public.exists():
        return "stop record: stop_record_public.json stands but cannot be read (written right now, or cut)"
    if (folder / "stop_record.json").exists():
        return "stop record: stop_record.json only, not read here (no stop_record_public.json)"
    return "stop record: none"


def run_lines(folder: Path) -> list[str]:
    rows = []
    for item in _json_lines(Path(folder) / "status.jsonl"):
        rows.append(
            f"  {item.get('stage', '?'):8s} {item.get('start', '?')} -> {item.get('end', '?')}"
            f"  exit {item.get('exit_code')}  deadline {item.get('deadline_s')} s"
            + ("  TIMED OUT" if item.get("timed_out") else "")
            + ("  INTERRUPTED (Ctrl+C)" if item.get("interrupted") else "")
            + (
                "  (exit 0 was the child's own as the interrupt came: the stage stopped, it did not pass)"
                if item.get("interrupted") and item.get("exit_code") == 0
                else ""
            )
            + ("  REVIEWER INTERRUPTED (Ctrl+C)" if item.get("reviewer_interrupted") else "")
        )
    flag = commands_line(folder)  # 117.6, item 2 (d)
    return [f"run folder {folder}:", *rows, f"  {stop_line(folder)}", f"  {attempt_line(folder)}", *([f"  {flag}"] if flag else [])]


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
        if not ((args.run / "status.jsonl").is_file() or (args.run / "run_case_log.jsonl").is_file()):
            print(f"{args.run} holds neither status.jsonl nor run_case_log.jsonl", file=sys.stderr)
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
