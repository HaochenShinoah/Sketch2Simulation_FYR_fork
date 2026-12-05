"""The aid of the reading of a chain run's prompt audit (amendment 150, 150.3, items 1 and 2;
150.4, item 1 (c); amendment 151, 151.1). It reads a chain run folder, writes nothing into it,
and writes to the file named on its command line a table of the matches that the prompt audit
counts, by digits, place and class, and their contexts with every digit masked. It prints no
value. It is on no run's path: the chain never calls it.

Its matches are the audit's: it calls the audit's own function (prompt_audit of
tools/sprint/run_case.py, beside it, with on_match), which gives each match it finds. Listed
are the matches that bear no mark of the sheet or of the drawing: those that count toward the
result, and those in an error's cause or in the handbook's vector cache, which bear a mark of
their own since amendments 150 and 151 and counted in the audit of an older build, so that the
table can be held against the run's own prompt_audit.txt.

For each match: the hit's name (a line's id; a sheet file and key; a card file's row), the
part, the significant digits of the matched form (how many digits it has without leading and
final zeros; "a text" for a text), its place ("prompt", "card block", "apart", "cause",
"vector") and its class. Classes decided by code (150.3, item 2; 151.1), the first that holds:
  an error's cause: the match stands in the strings of an error's cause (key error_cause of a
    line of a llm_calls.jsonl; 150.4, item 1 (a));
  a record that is no prompt: it stands in the handbook's vector cache (151.1);
  a card block: it stands inside a card block of a prompt, as the audit finds it;
  fixed text: its text line stands word for word in a file of the chain's tree, the commit
    that the run's run_case_command.json names, read from git;
  to read: any other match. A reader reads its context (150.3, items 3 and 4).
Narrower than 150.3, item 2, on purpose, and never wider, so that nothing is left out by code
that a reader would read: no file under docs/optimization/sprint/ (RULES.md, section 3, rule
15: no file of the plan at an older commit) or under tests/ (a fixture may copy a run's lines)
is searched for fixed text, nor a file that is not UTF-8 text or holds more than MAX_BYTES; a
line of fewer than FIXED_LEAST characters, or without a letter, is never fixed text; a line
stands in a file only where no letter, digit, underscore, dot, comma or minus sign joins it
there on a side where the line ends in a letter or digit.

A context is the text around the match, WINDOW characters on each side of it, across line ends
(each shown as a backslash and an n), with every digit masked as "#", the match between "<<" and
">>", each provenance text or citation
of the sheet files and each book title and locator of the card files shown as "[a listed
text]", and the text of a card block shown as "[card block]". The context of a match inside
a card block is not written: no card text is quoted.

Command: python tools/sprint/prompt_audit_aid.py RUN_FOLDER OUT_FILE [--answers PATH]
[--source-sheet PATH] [--reactions PATH] [--repo PATH]. The run folder's run_case_command.json
gives the commit and the input files (key inputs); a file named here takes the place of the
recorded path, and each must hold the SHA-256 that the record gives. --repo is the git
repository that holds the commit (this checkout by default). Exit 0: written; 2: refused, with
its reason (nothing written)."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]


def _load_run_case() -> Any:
    """tools/sprint/run_case.py beside this file, as a module of its own name."""
    spec = importlib.util.spec_from_file_location("prompt_audit_aid_run_case", HERE / "run_case.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


run_case = _load_run_case()

NOT_SEARCHED = ("docs/optimization/sprint/", "tests/")
"""The folders of the chain's tree whose files are never searched for fixed text."""
MAX_BYTES = 2_000_000
"""A file of the tree larger than this is not searched for fixed text."""
FIXED_LEAST = 12
"""The least length of a text line, without its spaces at either end, that can be fixed text."""
WINDOW = 60
"""The characters of a context on each side of the match."""
SHEET_INPUTS = (("answers", "answers.json"), ("source sheet", "source.json"), ("reactions", "reactions.json"))
"""The input files of the record (key inputs) whose texts the audit searches, and their names
in the audit (as the chain gives them to prompt_audit)."""
CLASSES = ("an error's cause", "a record that is no prompt", "a card block", "fixed text", "to read")
PLACES = ("prompt", "card block", "apart", "cause", "vector")
DIGITS = ("1", "2", "3", "4", "5 or more", "a text")


class Refused(Exception):
    """The aid writes nothing (exit 2)."""


def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def significant_digits(form: str) -> str:
    """The digits of a matched form without its leading and final zeros: "0.0350" gives "35",
    "1,200" gives "12"."""
    return re.sub(r"\D", "", form).strip("0")


def digits_label(match: Any) -> str:
    """The column "digits" of a match: how many significant digits its form has ("5 or more"
    from five), or "a text"."""
    if match.kind != "number":
        return "a text"
    count = len(significant_digits(match.form or ""))
    return "5 or more" if count >= 5 else str(max(count, 1))


def standing_pattern(line: str) -> re.Pattern[str]:
    """The pattern of a text line standing word for word in a file: where the line begins or
    ends in a letter or digit, no letter, digit, underscore, dot, comma or minus sign joins it
    on that side ("x = 12" does not stand in "max = 120")."""
    head = r"(?<![\w.,-])" if re.match(r"\w", line) else ""
    tail = r"(?![\w.,-])" if re.search(r"\w$", line) else ""
    return re.compile(head + re.escape(line) + tail)


class Tree:
    """The text files of the chain's tree at a commit, read from git (never from a checkout),
    without the folders NOT_SEARCHED, each file that is not UTF-8 text and each larger than
    MAX_BYTES; one text that joins them, for the search of fixed text."""

    def __init__(self, repo: Path, commit: str) -> None:
        self.files = tree_texts(repo, commit)
        self.joined = "\0".join(self.files.values())
        self._known: dict[str, bool] = {}

    def holds(self, line: str) -> bool:
        """Whether the text line, without its spaces at either end, is fixed text: at least
        FIXED_LEAST characters with a letter, standing word for word in a file of the tree."""
        line = line.strip()
        if line not in self._known:
            self._known[line] = (
                len(line) >= FIXED_LEAST
                and re.search(r"[^\W\d_]", line) is not None
                and line in self.joined
                and standing_pattern(line).search(self.joined) is not None
            )
        return self._known[line]


def tree_texts(repo: Path, commit: str) -> dict[str, str]:
    """``{path: text}`` of the files of the tree at ``commit``, as Tree keeps them."""
    listing = _git(repo, "ls-tree", "-r", "-z", "--long", commit)
    wanted: list[tuple[str, str]] = []
    for entry in listing.split(b"\0"):
        if not entry:
            continue
        meta, _, raw_path = entry.partition(b"\t")
        fields = meta.split()
        path = raw_path.decode("utf-8", errors="replace")
        if len(fields) != 4 or fields[1] != b"blob" or not fields[3].isdigit():
            continue
        if int(fields[3]) > MAX_BYTES or path.startswith(NOT_SEARCHED):
            continue
        wanted.append((path, fields[2].decode()))
    out = _git(repo, "cat-file", "--batch", stdin="".join(f"{blob}\n" for _, blob in wanted).encode())
    texts: dict[str, str] = {}
    at = 0
    for path, _ in wanted:
        end = out.index(b"\n", at)
        header = out[at:end].split()
        if len(header) != 3:  # "<blob> missing"
            at = end + 1
            continue
        size = int(header[2])
        data = out[end + 1:end + 1 + size]
        at = end + 1 + size + 1
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError:
            continue
        if "\0" not in text:
            texts[path] = text
    return texts


def _git(repo: Path, *args: str, stdin: bytes | None = None) -> bytes:
    done = subprocess.run(["git", "-C", str(repo), *args], input=stdin, capture_output=True, check=False)
    if done.returncode != 0:
        raise Refused(f"git {args[0]} failed in {repo} (exit {done.returncode})")
    return done.stdout


def run_inputs(folder: Path, given: Mapping[str, Path | None]) -> tuple[str, dict[str, Path]]:
    """The run's commit and the input files of SHEET_INPUTS, each checked against the SHA-256 of
    the run's run_case_command.json (a file in ``given`` takes the place of the recorded path)."""
    record_path = folder / "run_case_command.json"
    try:
        record = json.loads(record_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise Refused(f"{record_path} cannot be read ({type(error).__name__})") from None
    commit = str(record.get("commit") or "")
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise Refused("the run's run_case_command.json names no full commit")
    search = folder / "run_case_command_search.json"
    if search.is_file():
        try:
            other = json.loads(search.read_text(encoding="utf-8")).get("commit")
        except (OSError, ValueError, AttributeError):
            other = None
        if other != commit:
            raise Refused("the search command of the folder names another commit than its chain run, or none")
    inputs = record.get("inputs") or {}
    files: dict[str, Path] = {}
    for label, name in SHEET_INPUTS:
        entry = inputs.get(label)
        if entry is None and label == "reactions":
            continue
        if not isinstance(entry, Mapping) or "sha256" not in entry:
            raise Refused(f"the record names no file '{label}' with its SHA-256")
        path = Path(given.get(label) or entry.get("path") or "")
        if not path.is_file():
            raise Refused(f"the file '{label}' is not at {path}; name it on the command line")
        if sha256(path) != entry["sha256"]:
            raise Refused(f"the file '{label}' at {path} does not hold the SHA-256 of the run's record")
        files[name] = path
    return commit, files


def write_root(tree: Tree, into: Path) -> Path:
    """The handbook tool's module and the card files of the chain's tree, written under
    ``into`` (a folder of the aid's own), for the audit's ``root``."""
    names = [run_case.HANDBOOK_MODULE, *(run_case.CARD_FOLDER / name for name in run_case.CARD_FILES)]
    for rel in names:
        text = tree.files.get(Path(rel).as_posix())
        if text is not None:
            path = into / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="")
    return into


def _hidden(body: str, start: int, end: int, blocks: Sequence[tuple[int, int]], listed: Sequence[str]) -> list[tuple[int, int, str]]:
    """The places of the text line [start, end) of ``body`` that a context never shows, merged:
    a card block's text, and each listed text."""
    found = [(max(a, start), min(b, end), "[card block]") for a, b in blocks if a < end and b > start]
    line = body[start:end]
    for text in listed:
        at = line.find(text)
        while at >= 0:
            found.append((start + at, start + at + len(text), "[a listed text]"))
            at = line.find(text, at + len(text))
    merged: list[tuple[int, int, str]] = []
    for a, b, label in sorted(found):
        if merged and a <= merged[-1][1]:
            last = merged[-1]
            merged[-1] = (last[0], max(last[1], b), "[card block]" if "[card block]" in (last[2], label) else last[2])
        else:
            merged.append((a, b, label))
    return merged


def context(match: Any, blocks: Sequence[tuple[int, int]], listed: Sequence[str]) -> str:
    """The match's masked context (the module's docstring)."""
    body = match.body
    start = max(0, match.start - 3 * WINDOW)
    end = min(len(body), match.end + 3 * WINDOW)
    longest = max((len(text) for text in listed), default=0)
    hidden = [
        (max(a, start), min(b, end), label)
        for a, b, label in _hidden(body, max(0, start - longest), min(len(body), end + longest), blocks, listed)
        if a < end and b > start
    ]
    first, last = match.start, match.end
    token = "".join("#" if c.isdigit() else c for c in body[first:last])
    for a, b, label in hidden:  # a match inside a hidden text shows that text's label
        if a < last and b > first:
            first, last, token = min(first, a), max(last, b), label

    def plain(a: int, b: int) -> str:
        masked = "".join("#" if c.isdigit() else c for c in body[a:b])
        return masked.replace("\t", " ").replace("\r", " ").replace("\n", "\\n")

    def stretch(a: int, b: int, places: Sequence[tuple[int, int, str]]) -> str:
        pieces, at = [], a
        for h0, h1, label in places:
            pieces += [plain(at, h0), label]
            at = h1
        return "".join([*pieces, plain(at, b)])

    left = stretch(start, first, [h for h in hidden if h[1] <= first])
    right = stretch(last, end, [h for h in hidden if h[0] >= last])
    return (
        ("..." if len(left) > WINDOW else "")
        + left[-WINDOW:]
        + f"<<{token}>>"
        + right[:WINDOW]
        + ("..." if len(right) > WINDOW else "")
    )


def match_class(match: Any, tree: Tree | None) -> str:
    """The class of a match by code (the module's docstring)."""
    if match.place == "cause":
        return CLASSES[0]
    if match.place == "vector":
        return CLASSES[1]
    if match.place == "card block":
        return CLASSES[2]
    start = match.body.rfind("\n", 0, match.start) + 1
    end = match.body.find("\n", match.end)
    line = match.body[start:len(match.body) if end < 0 else end]
    return CLASSES[3] if tree is not None and tree.holds(line) else CLASSES[4]


def audit_summary(lines: Iterable[str]) -> list[str]:
    """The lines of an audit that count, without its hit lines: from the line of all hits
    ("hits: ") on, each line that is no hit line (the headings, "hits not ..." and the result)."""
    lines = list(lines)
    at = next((k for k, line in enumerate(lines) if line.startswith("hits: ")), len(lines))
    return [line for line in lines[at:] if line and not line.startswith("  ")]


def aid(folder: Path, out: Path, given: Mapping[str, Path | None], repo: Path = REPO) -> list[str]:
    """The aid's lines for the run folder ``folder`` (the module's docstring)."""
    folder = Path(folder).resolve()
    if Path(out).resolve().is_relative_to(folder):
        raise Refused("the output file lies in the run folder, into which the aid writes nothing")
    if not (folder / "run_case_command.json").is_file():
        raise Refused(f"{folder} holds no run_case_command.json: no chain run folder")
    commit, sheet_files = run_inputs(folder, given)
    _git(repo, "cat-file", "-e", f"{commit}^{{commit}}")
    tree = Tree(repo, commit)
    source = run_case._load_json(sheet_files["source.json"])
    matches: list[Any] = []
    with tempfile.TemporaryDirectory(prefix="prompt_audit_aid_") as scratch:
        root = write_root(tree, Path(scratch))
        lines = run_case.prompt_audit(source, folder, sheet_files, root=root, on_match=matches.append)
        block, unread = run_case.card_block_pattern(root)
        book, _ = run_case.card_file_texts(root)
    listed_texts = sorted({text for _, text in run_case.sheet_texts(sheet_files)} | {text for _, text in book}, key=len, reverse=True)
    kept_marks = (None, run_case.CAUSE_MARK, run_case.VECTOR_MARK)
    kept = [m for m in matches if m.mark in kept_marks]
    blocks_of: dict[int, list[tuple[int, int]]] = {}
    rows = []
    for match in kept:
        blocks = blocks_of.setdefault(id(match.body), run_case.card_blocks(match.body, block))
        klass = match_class(match, tree)
        shown = "" if klass == CLASSES[2] else context(match, blocks, listed_texts)
        rows.append((match, digits_label(match), klass, shown))
    # the check: the matches listed, by place, against this build's hit lines of no mark or a record's mark
    by_place = Counter(match.place for match in kept)
    heading_of = {
        "prompt": "hits in a prompt: ",
        "card block": "hits inside a card block, listed apart: ",
        "apart": "hits in the drawing reader's answer or the fork's script, reported apart: ",
        "cause": "hits in the errors' causes, which are no prompt, listed apart and not counted: ",
        "vector": "hits in the vector cache, which is no prompt, listed apart and not counted: ",
    }
    of_lines: Counter[str] = Counter()
    for place, heading in heading_of.items():
        at = next((k for k, line in enumerate(lines) if line.startswith(heading)), None)
        for line in lines[at + 1:] if at is not None else []:
            if not line.startswith("  "):
                break
            found = re.search(r": (\d+)( \((.+)\))?$", line)
            if found and found.group(3) in (None, run_case.CAUSE_MARK, run_case.VECTOR_MARK):
                of_lines[place] += int(found.group(1))
    agrees = all(by_place[place] == of_lines[place] for place in PLACES)
    run_audit = folder / "prompt_audit.txt"
    head = [
        "prompt audit aid (amendment 150, 150.3, items 1 and 2; 150.4, item 1 (c); amendment 151, 151.1): "
        "tools/sprint/prompt_audit_aid.py; it prints no value",
        f"aid's checkout: {_checkout(repo)}",
        f"written: {run_case.utc()}",
        f"run folder: {folder.name}",
        f"the chain's commit (run_case_command.json): {commit}; its tree read from git: {len(tree.files)} text files "
        f"(none under {' or '.join(NOT_SEARCHED)})",
        "input files, each with the SHA-256 of the run's record: " + ", ".join(f"{name} {sha256(path)[:16]}" for name, path in sheet_files.items()),
        f"card blocks of the chain's tree: {'read' if block is not None else 'not read (' + unread + ')'}; "
        f"listed texts shown as \"[a listed text]\": {len(listed_texts)}",
    ]
    if run_audit.is_file():
        head.append(f"the run's prompt_audit.txt: sha256 {sha256(run_audit)}; its lines that count:")
        head += [f"  {line}" for line in audit_summary(run_audit.read_text(encoding="utf-8").splitlines())]
    else:
        head.append("the run's prompt_audit.txt: absent")
    head.append("this build's audit of the folder (prompt_audit of tools/sprint/run_case.py), its lines that count:")
    head += [f"  {line}" for line in audit_summary(lines)]
    head.append(
        f"matches listed: {len(kept)} (each that this build's audit finds with no mark of the sheet or of the drawing: "
        "those that count, and those in an error's cause or in the vector cache)"
    )
    head.append(
        "check, by place, the matches listed against this build's hit lines with no mark or a record's mark: "
        + ("equal" if agrees else "NOT EQUAL")
        + " ("
        + ", ".join(f"{place} {by_place[place]} and {of_lines[place]}" for place in PLACES)
        + ")"
    )
    table = Counter((digits, match.place, klass) for match, digits, klass, _ in rows)
    body = ["", "table: digits | place | class | matches"]
    for digits in DIGITS:
        for place in PLACES:
            for klass in CLASSES:
                if table[(digits, place, klass)]:
                    body.append(f"  {digits} | {place} | {klass} | {table[(digits, place, klass)]}")
    body.append("by class: " + "; ".join(f"{klass} {sum(1 for row in rows if row[2] == klass)}" for klass in CLASSES))
    body.append("by digits: " + "; ".join(f"{digits} {sum(1 for row in rows if row[1] == digits)}" for digits in DIGITS))
    body.append("")
    body.append("the matches of three or more significant digits, one by one (150.3, item 3): name | part | digits | class | context")
    for match, digits, klass, shown in rows:
        if digits in ("3", "4", "5 or more"):
            body.append(f"  {match.name} | {match.where} | {digits} | {klass} | {shown or '(a card block: no context)'}")
    for title, wanted in (
        ("the distinct contexts to read (class \"to read\"; 150.3, items 3 and 4)", (CLASSES[4],)),
        ("the distinct contexts of the classes decided by code (a card block's is not written)", CLASSES[:2] + CLASSES[3:4]),
    ):
        body.append("")
        body.append(f"{title}: matches | names | parts | digits | class | context")
        grouped: dict[tuple[str, str], list[tuple[Any, str]]] = {}
        for match, digits, klass, shown in rows:
            if klass in wanted:
                grouped.setdefault((klass, shown), []).append((match, digits))
        for (klass, shown), group in sorted(grouped.items(), key=lambda item: (CLASSES.index(item[0][0]), item[0][1])):
            names = ", ".join(sorted({m.name for m, _ in group}))
            parts = ", ".join(sorted({m.where for m, _ in group}))
            digits = ", ".join(sorted({d for _, d in group}, key=DIGITS.index))
            body.append(f"  {len(group)} | {names} | {parts} | {digits} | {klass} | {shown}")
    return head + body


def _checkout(repo: Path) -> str:
    """The commit of the checkout that holds this file, and whether its two files are as
    committed there."""
    try:
        head = _git(REPO, "rev-parse", "HEAD").decode().strip()
        changed = _git(REPO, "status", "--porcelain", "--", "tools/sprint/prompt_audit_aid.py", "tools/sprint/run_case.py").decode().strip()
    except Refused:
        return "not a git checkout"
    return f"{head}" + ("" if not changed else " (its prompt_audit_aid.py or run_case.py changed in the working tree)")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0], formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("run_folder", type=Path)
    parser.add_argument("out_file", type=Path)
    parser.add_argument("--answers", type=Path)
    parser.add_argument("--source-sheet", type=Path)
    parser.add_argument("--reactions", type=Path)
    parser.add_argument("--repo", type=Path, default=REPO)
    args = parser.parse_args(argv)
    given = {"answers": args.answers, "source sheet": args.source_sheet, "reactions": args.reactions}
    try:
        lines = aid(args.run_folder, args.out_file, given, repo=args.repo)
    except (Refused, run_case.Refused) as error:
        print(f"refused: {error}", file=sys.stderr)
        return 2
    args.out_file.parent.mkdir(parents=True, exist_ok=True)
    args.out_file.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"written: {args.out_file} ({len(lines)} lines)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
