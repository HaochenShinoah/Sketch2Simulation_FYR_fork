"""The aid of the reading of a chain run's prompt audit (amendment 150, 150.3, items 1 and 2;
150.4, item 1 (c); amendment 151, 151.1; amendment 160, 160.3, items 3 and 4; amendment 169,
169.2, item 2). It reads a chain
run folder, writes nothing into it, and writes to the file named on its command line the
matches that the prompt audit lists, by digits, place and class. It is on no run's path: the
chain never calls it.

Its matches are the audit's: it calls the audit's own function (prompt_audit of
tools/sprint/run_case.py, beside it, with on_match), which gives each match it finds. Listed
are the matches that bear no mark of the sheet or of the drawing: those that count toward the
result, and those in an error's cause or in the handbook's vector cache, which bear a mark of
their own since amendments 150 and 151 and counted in the audit of an older build.

For each match: the hit's name (a line's id; a sheet file and key; a card file's row), the
part, the significant digits of the matched form (how many digits it has without leading and
final zeros; "a text" for a text), its place ("prompt", "card block", "apart", "cause",
"vector") and its class. The classes decided by code, the first that holds (150.3, item 2, as
160.3, item 3 narrows it; 151.1):
  an error's cause: the match stands in the strings of an error's cause (key error_cause of a
    line of a llm_calls.jsonl; 150.4, item 1 (a));
  a record that is no prompt: it stands in the handbook's vector cache (151.1);
  a card block: it stands inside a card block of a prompt, as the audit finds it, and its
    text line is a JSON object with a card_id that equals the line that render_block writes
    for that card (each line without the white space at either end), render_block and
    load_cards being those of the handbook tool's module of the chain's tree, which gives
    the card from the card files of that tree; a match inside a card block whose line is not
    such a line is to read (160.3, item 4 (c));
  fixed text: its whole text line, without the white space at either end, has at least
    FIXED_LEAST characters and equals a whole line, without the white space at either end,
    of a file of the chain's tree under sketch2sim/ with the suffix .py, .md or .txt that is
    UTF-8 text (no other file is searched; the bench files of the development case are among
    them, 169.2, item 2 (c)), and the match does not stand in the drawing
    reader's answer (READER_ANSWER: the answer of its record, the problems of its tries in a
    llm_calls.jsonl, its record's strings outside the transcript), which is the model's text
    and never the tree's (160.3, item 3);
  to read: any other match. A reader reads its context (150.3, items 3 and 4), and the
    contexts of fixed text whose file is a file of one case, a bench or study file (160.3,
    item 3).
The chain's tree is that of the commit that the run's run_case_command.json names, read from
git (never from a checkout). The aid runs the handbook tool's module of that tree, from a copy
in a folder of its own, for its load_cards and render_block; the chain never runs it.

A context is the text around the match, WINDOW characters on each side of it, across line ends
(each shown as a backslash and an n), with every digit masked as "#", the match between "<<"
and ">>", each provenance text or citation of the sheet files and each book title and locator
of the card files shown as "[a listed text]", and each text line that is a JSON object with a
card_id shown as "[a card]". The context of a match whose own text line is such a line is the
word card and the card's id ("card ID"; "card (no id of the card file)" where the card file of
the chain's tree holds no such id): no card text is quoted.

What it prints, in this order. The head: a title; what it prints; the aid's checkout; the time;
the run folder's name (the full output only); the run's kind and the output; the chain's
commit and the number of files searched for fixed text; the SHA-256 of the input files; the
card blocks and the listed texts; the card lines; the run's own prompt_audit.txt, its SHA-256
and its lines that count; this build's audit of the folder, its lines that count; one line
that compares the two, heading by heading (equal, or not equal with both counts); the number of
matches listed; the check, by place, of the matches listed against this build's hit lines.
Then the table by digits, place and class, the counts by class and by digits, and the number
of distinct contexts to read. The counts alone (--counts-only, or by the run's kind) end there
with the matches of fixed text by the file of the chain's tree that holds their line, each
file's path with its count of matches, the list coming from the search itself (169.2, item 2
(c)): no line id, no part name, no context, and no path but those files' (160.3, item 4 (b)).
Of the two audits the counts alone show a line only in a known form, a heading of the audit
with its count or one of its result lines, and count every other line as a line of another
form, never shown, also in the line that compares the two (known_forms; 169.2, item 2 (a)).
The full output goes on with the matches of three or more
significant digits one by one (name, part, digits, class, context, file; 150.3, item 3), the
distinct contexts to read, the distinct contexts of the classes decided by code (each
fixed-text context with the path of one file that holds its line), and the distinct paths of
those files, each with its counts of contexts and matches.

Command: python tools/sprint/prompt_audit_aid.py RUN_FOLDER OUT_FILE [--answers PATH]
[--source-sheet PATH] [--reactions PATH] [--repo PATH] [--counts-only | --full]. The run
folder's run_case_command.json gives the commit, the kind and the input files (key inputs); a
file named here takes the place of the recorded path, and each must hold the SHA-256 that the
record gives. --repo is the git repository that holds the commit (this checkout by default).
The output is full unless --counts-only is given; where the record's kind is test, or not
development (no kind, or another, taken as a test's), it is counts only unless --full is
given, and --full is refused where OUT_FILE lies inside a git working tree or git cannot say
that it does not. Exit 0: written; 2: refused, with its reason (nothing written); 1: failed
with an error that the aid does not expect (nothing written). Until the aid knows that its
output is full, a refusal names each file by its label alone (the run folder, its
run_case_command.json, an input file by its label, the repository) and such an error is shown
by its class alone, so that no path or value of a test's run leaves by them (169.2, item 2
(b)); and where the output is not full, the line of success on the standard output names the
output file by the word OUT_FILE alone, never by its path (172.4, item 2 (a))."""

from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import itertools
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any, NamedTuple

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

FIXED_FOLDER = "sketch2sim/"
"""The folder of the chain's tree whose files are searched for fixed text (160.3, item 3)."""
FIXED_SUFFIXES = (".py", ".md", ".txt")
"""The suffixes of the files searched for fixed text; no other file is searched."""
FIXED_LEAST = 24
"""The least length of a text line, without the white space at either end, that can be fixed
text (160.3, item 3)."""
READER_ANSWER = (", answer", ", the reader's problems", ", outside the transcript")
"""The ends of the names of the parts, reported apart, that hold the drawing reader's answer as
the audit reads it (searched_parts and outside_transcript_parts of run_case.py): the answer of
its record agents/reader_<call_id>.json, the problems of its tries in a llm_calls.jsonl, and
its record's strings outside the transcript, where its answer and value stand too. A match
there is never fixed text (160.3, item 3)."""
CARD_FILE = "handbook_cards.csv"
"""The card file under run_case.CARD_FOLDER whose cards render_block writes (160.3, item 4 (c))."""
WINDOW = 60
"""The characters of a context on each side of the match."""
SHEET_INPUTS = (("answers", "answers.json"), ("source sheet", "source.json"), ("reactions", "reactions.json"))
"""The input files of the record (key inputs) whose texts the audit searches, and their names
in the audit (as the chain gives them to prompt_audit)."""
TEST_KIND = "test"
"""The kind of a test's run in run_case_command.json: its output is counts only unless --full
is given (160.3, item 4 (b))."""
DEVELOPMENT_KIND = "development"
"""The kind of a development case's run: the only kind whose output is full by default; a
record with no kind or another is taken as a test's (counts_only_output)."""
GIT_NOT_A_REPOSITORY = "not a git repository"
"""Git's error, in English, for a folder that lies in no git repository: the one error that
in_git_working_tree takes as outside."""
CLASSES = ("an error's cause", "a record that is no prompt", "a card block", "fixed text", "to read")
PLACES = ("prompt", "card block", "apart", "cause", "vector")
DIGITS = ("1", "2", "3", "4", "5 or more", "a text")
PLACE_HEADINGS = {
    "prompt": "hits in a prompt",
    "card block": "hits inside a card block, listed apart",
    "apart": "hits in the drawing reader's answer or the fork's script, reported apart",
    "cause": "hits in the errors' causes, which are no prompt, listed apart and not counted",
    "vector": "hits in the vector cache, which is no prompt, listed apart and not counted",
}
"""The heading under which the audit (prompt_audit of run_case.py) lists the hit lines of each
place, as it writes it before ": " and its count."""
AUDIT_HEADINGS = frozenset({
    "hits",
    *PLACE_HEADINGS.values(),
    f"hits not {run_case.SHEET_MARK}",
    f"hits not {run_case.SHEET_MARK} and not {run_case.PRINTED_MARK}",
})
"""The headings of the audit's lines that count, each of which it writes with its count: the
headings that the counts alone show (known_forms; 169.2, item 2 (a))."""
AUDIT_MARKS = (run_case.SHEET_MARK, run_case.PRINTED_MARK, run_case.CAUSE_MARK, run_case.VECTOR_MARK)
"""The marks that the audit's result line "no hit that is not ..." may name, in its order."""
AUDIT_RESULTS = frozenset({
    "result: HITS, listed above",
    "result: no hit",
    *(
        f"result: no hit that is not {' or '.join(marks)}"
        for size in range(1, len(AUDIT_MARKS) + 1)
        for marks in itertools.combinations(AUDIT_MARKS, size)
    ),
})
"""The audit's three result lines: hits; no hit that is not of the marks that its hits bear
(of AUDIT_MARKS, in their order); no hit. The result lines that the counts alone show
(known_forms; 169.2, item 2 (a))."""
OTHER_FORM = "lines of another form"
"""The heading of the count of an audit's lines that the counts alone never show (known_forms)."""
HELD_TITLE = "fixed text by the file of the chain's tree that holds its line (169.2, item 2 (c))"
"""The title of the counts alone's last list: each file that holds the line of a match of fixed
text, by its path in the chain's tree, with the count of those matches."""
LISTED_LABEL = "[a listed text]"
CARD_LABEL = "[a card]"
NO_CARD = object()
"""What Cards.card_id gives for a text line that is no JSON object with a card_id."""
TITLE = (
    "prompt audit aid (amendment 150, 150.3, items 1 and 2; 150.4, item 1 (c); amendment 151, 151.1; "
    "amendment 160, 160.3, items 3 and 4): tools/sprint/prompt_audit_aid.py; it prints no value"
)
PRINTS_COUNTS = (
    "counts only (160.3, item 4 (b); 169.2, item 2): the lines of this head, of each audit only its lines of a known "
    "form and the number of its other lines, the table by digits, place and class, the counts by class and by digits, "
    "the number of distinct contexts to read, and the matches of fixed text by the file of the chain's tree that "
    "holds their line; no line id, no part name, no context, and no path but those files'"
)
PRINTS_FULL = (
    "the full output: the lines of this head, the table by digits, place and class, the counts by class and by "
    "digits, the number of distinct contexts to read, the matches of three or more significant digits one by one, "
    "the distinct contexts to read, the distinct contexts of the classes decided by code (each fixed-text context "
    "with the path of one file that holds its line) and the distinct paths of those files; in each context every "
    f"digit masked as \"#\", each listed text shown as \"{LISTED_LABEL}\" and each card line as \"{CARD_LABEL}\", "
    "and for a match on a card line the word card and the card's id"
)
_LOADS = itertools.count(1)


class Refused(Exception):
    """The aid writes nothing (exit 2). ``labelled``: its reason with each file named by its label
    alone (the run folder, its run_case_command.json, an input file by its label of
    SHEET_INPUTS, the repository), which main prints until the aid knows that its output is full
    (Output; 169.2, item 2 (b))."""

    def __init__(self, reason: str, labelled: str | None = None) -> None:
        super().__init__(reason)
        self.labelled = reason if labelled is None else labelled


class Output:
    """What main knows of the aid's output: ``full``, set once the aid knows that its output is
    full (counts_only_output). Until then main prints a refusal with each file named by its label
    alone (Refused.labelled) and an error that the aid does not expect by its class alone, so that
    no path or value of a test's run leaves by them (169.2, item 2 (b))."""

    def __init__(self) -> None:
        self.full = False


class RunRecord(NamedTuple):
    """What the run's run_case_command.json gives the aid: the commit, the kind and the input
    files of SHEET_INPUTS by their names in the audit."""

    commit: str
    kind: str
    files: dict[str, Path]


class Row(NamedTuple):
    """One listed match: its digits, its class, its context and, for fixed text, the path of a
    file that holds its line."""

    match: Any
    digits: str
    klass: str
    shown: str
    holder: str | None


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


def searched_for_fixed_text(path: str) -> bool:
    """Whether a file of the chain's tree is searched for fixed text: under FIXED_FOLDER, with a
    suffix of FIXED_SUFFIXES (160.3, item 3)."""
    return path.startswith(FIXED_FOLDER) and path.endswith(FIXED_SUFFIXES)


class Tree:
    """The files of the chain's tree at a commit that the aid reads, from git (never from a
    checkout), each that is UTF-8 text: the files searched for fixed text
    (searched_for_fixed_text) and the card files (run_case.CARD_FILES under
    run_case.CARD_FOLDER), for the audit's root."""

    def __init__(self, repo: Path, commit: str) -> None:
        self.files = tree_texts(repo, commit)
        self.searched = sorted(path for path in self.files if searched_for_fixed_text(path))
        self._fixed: dict[str, str] = {}
        for path in self.searched:
            for raw in self.files[path].split("\n"):
                line = raw.strip()
                if len(line) >= FIXED_LEAST:
                    self._fixed.setdefault(line, path)

    def holder(self, line: str) -> str | None:
        """The path of the first file, by path, that holds the text line as fixed text: a whole
        line of the file, each without the white space at either end, of at least FIXED_LEAST
        characters; None where no file holds it so."""
        line = line.strip()
        return self._fixed.get(line) if len(line) >= FIXED_LEAST else None


def tree_texts(repo: Path, commit: str) -> dict[str, str]:
    """``{path: text}`` of the files of the tree at ``commit`` that Tree keeps."""
    cards = {(run_case.CARD_FOLDER / name).as_posix() for name in run_case.CARD_FILES}
    listing = _git(repo, "ls-tree", "-r", "-z", commit)
    wanted: list[tuple[str, str]] = []
    for entry in listing.split(b"\0"):
        if not entry:
            continue
        meta, _, raw_path = entry.partition(b"\t")
        fields = meta.split()
        path = raw_path.decode("utf-8", errors="replace")
        if len(fields) != 3 or fields[1] != b"blob":
            continue
        if searched_for_fixed_text(path) or path in cards:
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
            texts[path] = data.decode("utf-8")
        except UnicodeDecodeError:
            continue
    return texts


def _git(repo: Path, *args: str, stdin: bytes | None = None) -> bytes:
    done = subprocess.run(["git", "-C", str(repo), *args], input=stdin, capture_output=True, check=False)
    if done.returncode != 0:
        raise Refused(
            f"git {args[0]} failed in {repo} (exit {done.returncode})",
            f"git {args[0]} failed in the repository (exit {done.returncode})",
        )
    return done.stdout


def run_inputs(folder: Path, given: Mapping[str, Path | None]) -> RunRecord:
    """The run's commit, its kind and the input files of SHEET_INPUTS, each checked against the
    SHA-256 of the run's run_case_command.json (a file in ``given`` takes the place of the
    recorded path)."""
    record_path = folder / "run_case_command.json"
    try:
        record = json.loads(record_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise Refused(
            f"{record_path} cannot be read ({type(error).__name__})",
            f"the run folder's run_case_command.json cannot be read ({type(error).__name__})",
        ) from None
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
            raise Refused(
                f"the file '{label}' is not at {path}; name it on the command line",
                f"the file '{label}' is not at the path that the record or the command line gives; name it on the "
                "command line",
            )
        try:
            digest = sha256(path)
        except OSError as error:
            raise Refused(
                f"the file '{label}' at {path} cannot be read ({type(error).__name__})",
                f"the file '{label}' cannot be read ({type(error).__name__})",
            ) from None
        if digest != entry["sha256"]:
            raise Refused(
                f"the file '{label}' at {path} does not hold the SHA-256 of the run's record",
                f"the file '{label}' does not hold the SHA-256 of the run's record",
            )
        files[name] = path
    return RunRecord(commit, str(record.get("kind") or ""), files)


def in_git_working_tree(path: Path) -> bool:
    """Whether ``path``, a file that need not exist yet, may lie inside a git working tree, as git
    says in the nearest folder of it that exists. Outside only where git answers so: its answer
    "false", or its error that the folder is in no git repository (GIT_NOT_A_REPOSITORY, read
    with git's messages in English). Any other answer or error counts as inside: git missing,
    or a repository that git refuses to read (one of dubious ownership exits as a folder
    outside any repository does), so that the full output of a test's run is refused there."""
    folder = Path(path).resolve().parent
    while not folder.is_dir() and folder.parent != folder:
        folder = folder.parent
    try:
        done = subprocess.run(
            ["git", "-C", str(folder), "rev-parse", "--is-inside-work-tree"],
            capture_output=True,
            text=True,
            check=False,
            env={**os.environ, "LC_ALL": "C", "LANGUAGE": "C"},
        )
    except OSError:
        return True
    if done.returncode == 0:
        return done.stdout.strip() != "false"
    return GIT_NOT_A_REPOSITORY not in (done.stderr or "")


def counts_only_output(kind: str, out: Path, *, counts_only: bool, full: bool) -> bool:
    """Whether the aid prints counts only (160.3, item 4 (b)): with --counts-only; and, unless
    --full is given, for each run whose kind is not DEVELOPMENT_KIND: a test's run (kind
    TEST_KIND), and a record with no kind or another, which the aid takes as a test's, so that
    it prints less, never more. --full is refused for such a run where the output file may lie
    inside a git working tree (in_git_working_tree)."""
    if kind == DEVELOPMENT_KIND or counts_only:
        return counts_only
    if not full:
        return True
    if in_git_working_tree(out):
        raise Refused(
            "--full for a run whose kind is not development (a test's run, or a record with no kind of "
            "run_case_command.json that the aid knows, taken as a test's): the output file lies inside a git working "
            "tree, or git cannot say that it does not; write it outside one, or leave --full out for the counts alone"
        )
    return False


def write_root(tree: Tree, into: Path) -> Path:
    """The handbook tool's module and the card files of the chain's tree, written under
    ``into`` (a folder of the aid's own), for the audit's ``root`` and for card_lines."""
    names = [run_case.HANDBOOK_MODULE, *(run_case.CARD_FOLDER / name for name in run_case.CARD_FILES)]
    for rel in names:
        text = tree.files.get(Path(rel).as_posix())
        if text is not None:
            path = into / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="")
    return into


class Cards:
    """The card lines of the chain's tree (card_lines): ``ids``, the card ids of its card file;
    ``lines``, the line that render_block writes for each card that load_cards gives, by the
    card's id; ``note``, what the head says of them."""

    def __init__(self, ids: frozenset[str], lines: Mapping[str, str], note: str) -> None:
        self.ids = ids
        self.lines = dict(lines)
        self.note = note
        self._read: dict[str, Any] = {}

    def card_id(self, line: str) -> Any:
        """The value of the key card_id where the text line, without the white space at either
        end, is a JSON object with that key; NO_CARD for any other line."""
        line = line.strip()
        if not (line.startswith("{") and line.endswith("}")):
            return NO_CARD
        if line not in self._read:
            try:
                data = json.loads(line)
            except (ValueError, RecursionError):
                data = None
            self._read[line] = data["card_id"] if isinstance(data, dict) and "card_id" in data else NO_CARD
        return self._read[line]

    def label(self, card_id: Any) -> str:
        """The context of a match on a card line: the word card and the card's id, where the card
        file holds that id (so no value of a prompt is shown as an id)."""
        if isinstance(card_id, str) and card_id in self.ids:
            return f"card {card_id}"
        return "card (no id of the card file)"

    def rendered(self, line: str) -> bool:
        """Whether the text line, without the white space at either end, is the line that
        render_block writes for the card whose id it names."""
        card_id = self.card_id(line)
        return isinstance(card_id, str) and self.lines.get(card_id) == line.strip()


def card_file_ids(path: Path) -> frozenset[str]:
    """The card ids of the card file (column card_id, each of the shape of an id by which the
    audit names a row), read with csv; none where it is missing or cannot be read."""
    try:
        with open(path, encoding="utf-8-sig", newline="") as handle:
            rows = list(csv.DictReader(handle))
    except (OSError, ValueError, csv.Error):
        return frozenset()
    cells = (str(row.get("card_id") or "").strip() for row in rows)
    return frozenset(cell for cell in cells if run_case.CARD_ROW_ID.fullmatch(cell))


def card_lines(root: Path) -> Cards:
    """The card lines of the tree at ``root`` (written by write_root): for each card that the
    handbook tool's module gives with its load_cards from the card files of that tree, the line
    that its render_block writes for the card between the block's first and last lines. The
    module is run here, from that copy, as a module of its own name; where it is missing or
    gives no card, no card line is known, and no match is a card block."""
    folder = Path(root) / run_case.CARD_FOLDER
    ids = card_file_ids(folder / CARD_FILE)
    path = Path(root) / run_case.HANDBOOK_MODULE
    if not path.is_file():
        return Cards(ids, {}, "none: the handbook tool's module is not in the chain's tree")
    name = f"prompt_audit_aid_handbook_{next(_LOADS)}"
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        return Cards(ids, {}, "none: the handbook tool's module cannot be loaded")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    lines: dict[str, str] = {}
    try:
        spec.loader.exec_module(module)
        loaded = module.load_cards(folder / CARD_FILE, folder / "handbook_sources.csv", folder / "handbook_left_out.csv")
        head, tail = f"{module.BLOCK_HEADING}\n", f"\n{module.BLOCK_END}"
        for card in loaded.cards:
            text = module.render_block([card.as_prompt()])
            if len(text) > len(head) + len(tail) and text.startswith(head) and text.endswith(tail):
                middle = text[len(head):len(text) - len(tail)]
                if "\n" not in middle:
                    lines[str(card.card_id)] = middle.strip()
    except (Exception, SystemExit) as error:  # the module of the chain's tree, of any commit
        return Cards(ids, {}, f"none: the handbook tool's module gave no card line ({type(error).__name__})")
    finally:
        sys.modules.pop(name, None)
    refused = "; its load_cards refused the card files as a whole" if getattr(loaded, "error", None) else ""
    return Cards(ids, lines, f"{len(lines)} (the card file holds {len(ids)} card ids){refused}")


def text_line(match: Any) -> str:
    """The text line of the part that holds the match: from the line end before it to the line
    end after it."""
    body = match.body
    start = body.rfind("\n", 0, match.start) + 1
    end = body.find("\n", match.end)
    return body[start:len(body) if end < 0 else end]


def in_reader_answer(match: Any) -> bool:
    """Whether the match stands in the drawing reader's answer, as the audit reads it
    (READER_ANSWER)."""
    return match.place == "apart" and match.where.endswith(READER_ANSWER)


def match_class(match: Any, tree: Tree, cards: Cards) -> tuple[str, str | None]:
    """The class of a match by code (the module's docstring) and, for fixed text, the path of
    the file that holds its line."""
    if match.place == "cause":
        return CLASSES[0], None
    if match.place == "vector":
        return CLASSES[1], None
    line = text_line(match)
    if match.place == "card block":
        return (CLASSES[2] if cards.rendered(line) else CLASSES[4]), None
    holder = None if in_reader_answer(match) else tree.holder(line)
    return (CLASSES[3], holder) if holder is not None else (CLASSES[4], None)


def _hidden(body: str, start: int, end: int, listed: Sequence[str], cards: Cards) -> list[tuple[int, int, str]]:
    """The places of ``body`` in [start, end) that a context never shows, merged: each listed
    text, and each text line that is a JSON object with a card_id (whose label wins where the
    two meet)."""
    found: list[tuple[int, int, str]] = []
    window = body[start:end]
    for text in listed:
        at = window.find(text)
        while at >= 0:
            found.append((start + at, start + at + len(text), LISTED_LABEL))
            at = window.find(text, at + len(text))
    at = body.rfind("\n", 0, start) + 1
    while at < end:
        stop = body.find("\n", at)
        stop = len(body) if stop < 0 else stop
        if cards.card_id(body[at:stop]) is not NO_CARD:
            found.append((at, stop, CARD_LABEL))
        at = stop + 1
    merged: list[tuple[int, int, str]] = []
    for a, b, label in sorted(found):
        if merged and a <= merged[-1][1]:
            last = merged[-1]
            merged[-1] = (last[0], max(last[1], b), CARD_LABEL if CARD_LABEL in (last[2], label) else last[2])
        else:
            merged.append((a, b, label))
    return merged


def context(match: Any, listed: Sequence[str], cards: Cards) -> str:
    """The match's masked context (the module's docstring)."""
    body = match.body
    own = cards.card_id(text_line(match))
    if own is not NO_CARD:
        return cards.label(own)
    start = max(0, match.start - 3 * WINDOW)
    end = min(len(body), match.end + 3 * WINDOW)
    longest = max((len(text) for text in listed), default=0)
    hidden = [
        (max(a, start), min(b, end), label)
        for a, b, label in _hidden(body, max(0, start - longest), min(len(body), end + longest), listed, cards)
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


def audit_summary(lines: Iterable[str]) -> list[str]:
    """The lines of an audit that count, without its hit lines: from the line of all hits
    ("hits: ") on, each line that is no hit line (the headings, "hits not ..." and the result)."""
    lines = list(lines)
    at = next((k for k, line in enumerate(lines) if line.startswith("hits: ")), len(lines))
    return [line for line in lines[at:] if line and not line.startswith("  ")]


def known_forms(lines: Iterable[str]) -> tuple[list[str], int]:
    """The lines of an audit that count (audit_summary) that the counts alone show, and the number
    of its other lines (169.2, item 2 (a)). A line is shown where it is a heading of
    AUDIT_HEADINGS with its count (the digits 0 to 9 alone) and no other of these lines has that
    heading, or a result line of AUDIT_RESULTS and the one line of them that begins with
    "result: ". Every other line is of another form, counted and never shown: a line id or a
    value may stand in it (an id that holds a line separator breaks its hit line in two, and the
    second piece stands unindented), and so in a heading or a result line that stands twice."""
    summary = audit_summary(lines)
    headings = Counter(line.rpartition(": ")[0] for line in summary)
    results = sum(1 for line in summary if line.startswith("result: "))
    shown = []
    for line in summary:
        heading, _, count = line.rpartition(": ")
        if heading in AUDIT_HEADINGS and re.fullmatch(r"[0-9]+", count) and headings[heading] == 1:
            shown.append(line)
        elif line in AUDIT_RESULTS and results == 1:
            shown.append(line)
    return shown, len(summary) - len(shown)


def audit_lines(lines: Iterable[str], counts_only: bool) -> list[str]:
    """The lines of an audit that count as the head shows them, each indented: all of them in the
    full output; in the counts alone those of a known form and the number of the others
    (known_forms; 169.2, item 2 (a))."""
    if not counts_only:
        return [f"  {line}" for line in audit_summary(lines)]
    shown, other = known_forms(lines)
    return [*(f"  {line}" for line in shown), f"  {OTHER_FORM}: {other}"]


def headings_of(summary: Iterable[str]) -> dict[str, str]:
    """Lines of an audit that count, by heading: a line "<heading>: <count>" gives its count, the
    result line its words in quotes, any other line itself and no count."""
    found: dict[str, str] = {}
    for line in summary:
        heading, _, count = line.rpartition(": ")
        if line.startswith("result: "):
            found["result"] = f"\"{line[len('result: '):]}\""
        elif heading and count.isdigit():
            found[heading] = count
        else:
            found[line] = ""
    return found


def audit_headings(lines: Iterable[str]) -> dict[str, str]:
    """The lines of an audit that count (audit_summary), by heading (headings_of)."""
    return headings_of(audit_summary(lines))


def compare_audits(run_lines: Sequence[str] | None, build_lines: Sequence[str], *, counts_only: bool = False) -> str:
    """One line that compares the run's own prompt_audit.txt with this build's audit, heading by
    heading: equal, or not equal with both counts (160.3, item 4 (d)). In the counts alone only
    the lines of a known form are compared by heading, and then the numbers of the lines of
    another form, none of which is shown (known_forms; 169.2, item 2 (a))."""
    said = "the run's prompt_audit.txt beside this build's audit, heading by heading: "
    if run_lines is None:
        return said + "the run folder holds no prompt_audit.txt"
    run_other = build_other = 0
    if counts_only:
        (run_shown, run_other), (build_shown, build_other) = known_forms(run_lines), known_forms(build_lines)
        run, build = headings_of(run_shown), headings_of(build_shown)
    else:
        run, build = audit_headings(run_lines), audit_headings(build_lines)

    def shown(count: str | None) -> str:
        return "absent" if count is None else count or "no count"

    parts = []
    for heading in [*build, *(heading for heading in run if heading not in build)]:
        ours, theirs = build.get(heading), run.get(heading)
        if ours == theirs:
            parts.append(f"{heading}: equal")
        else:
            parts.append(f"{heading}: not equal (the run's {shown(theirs)}, this build's {shown(ours)})")
    if counts_only:
        parts.append(
            f"{OTHER_FORM}: "
            + ("equal" if run_other == build_other else f"not equal (the run's {run_other}, this build's {build_other})")
        )
    return said + "; ".join(parts)


def aid(
    folder: Path,
    out: Path,
    given: Mapping[str, Path | None],
    repo: Path = REPO,
    *,
    counts_only: bool = False,
    full: bool = False,
    output: Output | None = None,
) -> list[str]:
    """The aid's lines for the run folder ``folder`` (the module's docstring); ``output`` learns
    when the aid knows that its output is full (Output)."""
    folder = Path(folder).resolve()
    if Path(out).resolve().is_relative_to(folder):
        raise Refused("the output file lies in the run folder, into which the aid writes nothing")
    if not (folder / "run_case_command.json").is_file():
        raise Refused(
            f"{folder} holds no run_case_command.json: no chain run folder",
            "the run folder holds no run_case_command.json: no chain run folder",
        )
    record = run_inputs(folder, given)
    only_counts = counts_only_output(record.kind, out, counts_only=counts_only, full=full)
    if output is not None:
        output.full = not only_counts
    _git(repo, "cat-file", "-e", f"{record.commit}^{{commit}}")
    tree = Tree(repo, record.commit)
    try:
        source = run_case._load_json(record.files["source.json"])
    except run_case.Refused as error:  # its reason names the file by its path
        found = re.search(r" \(\w+\)$", str(error))
        label = {name: label for label, name in SHEET_INPUTS}["source.json"]
        raise Refused(str(error), f"the file '{label}' is not a readable JSON file{found.group(0) if found else ''}") from None
    matches: list[Any] = []
    with tempfile.TemporaryDirectory(prefix="prompt_audit_aid_") as scratch:
        root = write_root(tree, Path(scratch))
        lines = run_case.prompt_audit(source, folder, record.files, root=root, on_match=matches.append)
        block, unread = run_case.card_block_pattern(root)
        book, _ = run_case.card_file_texts(root)
        cards = card_lines(root)
    listed_texts = sorted({text for _, text in run_case.sheet_texts(record.files)} | {text for _, text in book}, key=len, reverse=True)
    kept_marks = (None, run_case.CAUSE_MARK, run_case.VECTOR_MARK)
    kept = [m for m in matches if m.mark in kept_marks]
    rows: list[Row] = []
    for match in kept:
        klass, holder = match_class(match, tree, cards)
        rows.append(Row(match, digits_label(match), klass, context(match, listed_texts, cards), holder))
    # the check: the matches listed, by place, against this build's hit lines of no mark or a record's mark
    by_place = Counter(match.place for match in kept)
    heading_of = {place: f"{heading}: " for place, heading in PLACE_HEADINGS.items()}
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
    run_lines = run_audit.read_text(encoding="utf-8", errors="replace").splitlines() if run_audit.is_file() else None
    kind = record.kind if record.kind in run_case.KINDS else "(none of " + ", ".join(run_case.KINDS) + ")"
    head = [
        TITLE,
        "what it prints: " + (PRINTS_COUNTS if only_counts else PRINTS_FULL),
        f"aid's checkout: {_checkout(repo)}",
        f"written: {run_case.utc()}",
        *([] if only_counts else [f"run folder: {folder.name}"]),
        f"the run's kind (run_case_command.json): {kind}; the output: {'counts only' if only_counts else 'full'}",
        f"the chain's commit (run_case_command.json): {record.commit}; read from git: {len(tree.searched)} text files "
        f"searched for fixed text (under {FIXED_FOLDER}, with the suffix {', '.join(FIXED_SUFFIXES[:-1])} or "
        f"{FIXED_SUFFIXES[-1]}; lines of at least {FIXED_LEAST} characters), and the card files",
        "input files, each with the SHA-256 of the run's record: "
        + ", ".join(f"{name} {sha256(path)[:16]}" for name, path in record.files.items()),
        f"card blocks of the chain's tree: {'read' if block is not None else 'not read' + ('' if only_counts else f' ({unread})')}; "
        f"listed texts shown as \"{LISTED_LABEL}\": {len(listed_texts)}",
        "card lines of the chain's tree (render_block of the handbook tool's module for each card that its "
        f"load_cards gives): {cards.note}",
    ]
    if run_lines is not None:
        head.append(f"the run's prompt_audit.txt: sha256 {sha256(run_audit)}; its lines that count:")
        head += audit_lines(run_lines, only_counts)
    else:
        head.append("the run's prompt_audit.txt: absent")
    head.append("this build's audit of the folder (prompt_audit of tools/sprint/run_case.py), its lines that count:")
    head += audit_lines(lines, only_counts)
    head.append(compare_audits(run_lines, lines, counts_only=only_counts))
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
    table = Counter((row.digits, row.match.place, row.klass) for row in rows)
    body = ["", "table: digits | place | class | matches"]
    for digits in DIGITS:
        for place in PLACES:
            for klass in CLASSES:
                if table[(digits, place, klass)]:
                    body.append(f"  {digits} | {place} | {klass} | {table[(digits, place, klass)]}")
    body.append("by class: " + "; ".join(f"{klass} {sum(1 for row in rows if row.klass == klass)}" for klass in CLASSES))
    body.append("by digits: " + "; ".join(f"{digits} {sum(1 for row in rows if row.digits == digits)}" for digits in DIGITS))
    body.append(f"distinct contexts to read: {len({row.shown for row in rows if row.klass == CLASSES[4]})}")
    if only_counts:
        held_by = Counter(row.holder for row in rows if row.holder is not None)
        body.append(f"{HELD_TITLE}: {len(held_by)}: file | matches")
        body += [f"  {path} | {held_by[path]}" for path in sorted(held_by)]
        return head + body
    body.append("")
    body.append("the matches of three or more significant digits, one by one (150.3, item 3): name | part | digits | class | context | file")
    for row in rows:
        if row.digits in ("3", "4", "5 or more"):
            body.append(f"  {row.match.name} | {row.match.where} | {row.digits} | {row.klass} | {row.shown} | {row.holder or '-'}")
    for title, wanted, with_file in (
        ("the distinct contexts to read (class \"to read\"; 150.3, items 3 and 4): matches | names | parts | digits | class | context", CLASSES[4:], False),
        (
            "the distinct contexts of the classes decided by code (a fixed-text context with the path of one file that holds its line; "
            "160.3, item 3): matches | names | parts | digits | class | context | file",
            CLASSES[:4],
            True,
        ),
    ):
        body.append("")
        body.append(title)
        grouped: dict[tuple[str, str, str], list[Row]] = {}
        for row in rows:
            if row.klass in wanted:
                grouped.setdefault((row.klass, row.shown, row.holder or "-"), []).append(row)
        for (klass, shown, holder), group in sorted(grouped.items(), key=lambda item: (CLASSES.index(item[0][0]), item[0][1], item[0][2])):
            names = ", ".join(sorted({row.match.name for row in group}))
            parts = ", ".join(sorted({row.match.where for row in group}))
            digits = ", ".join(sorted({row.digits for row in group}, key=DIGITS.index))
            body.append(f"  {len(group)} | {names} | {parts} | {digits} | {klass} | {shown}" + (f" | {holder}" if with_file else ""))
    held: dict[str, tuple[set[str], int]] = {}
    for row in rows:
        if row.holder is not None:
            shown, count = held.get(row.holder, (set(), 0))
            held[row.holder] = (shown | {row.shown}, count + 1)
    body.append("")
    body.append(
        f"the distinct files named for the fixed-text contexts above (160.3, item 3): {len(held)}: "
        "file | contexts | matches"
    )
    body += [f"  {path} | {len(held[path][0])} | {held[path][1]}" for path in sorted(held)]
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
    output = parser.add_mutually_exclusive_group()
    output.add_argument(
        "--counts-only",
        action="store_true",
        help="print the head, the table and the counts alone: no line id, no part name, no context, no path",
    )
    output.add_argument(
        "--full",
        action="store_true",
        help=(
            "the full output also for a run whose kind is not development (kind test, or none), refused where OUT_FILE "
            "lies inside a git working tree or git cannot say that it does not"
        ),
    )
    args = parser.parse_args(argv)
    given = {"answers": args.answers, "source sheet": args.source_sheet, "reactions": args.reactions}
    output = Output()
    try:
        lines = aid(
            args.run_folder, args.out_file, given, repo=args.repo, counts_only=args.counts_only, full=args.full, output=output
        )
        args.out_file.parent.mkdir(parents=True, exist_ok=True)
        args.out_file.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    except Refused as error:
        print(f"refused: {error if output.full else error.labelled}", file=sys.stderr)
        return 2
    except run_case.Refused as error:
        print(f"refused: {error if output.full else 'by run_case.py; its reason is not shown, for it may name a file'}", file=sys.stderr)
        return 2
    except Exception as error:  # 169.2, item 2 (b): by its class alone until the aid knows that its output is full
        if output.full:
            raise
        print(f"failed: {type(error).__name__}", file=sys.stderr)
        return 1
    print(f"written: {args.out_file if output.full else 'OUT_FILE'} ({len(lines)} lines)")  # 172.4, item 2 (a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
