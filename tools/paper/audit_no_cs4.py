"""The audit ``audit_no_cs4`` of the chain (sprint stream P-S1; STRUCTURE.md section 10;
RULES.md rules 21 and 22).

The chain calls it as ``python tools/paper/audit_no_cs4.py --run-folder DIR`` and it then
writes ``DIR/audit/no_cs4_audit.json``. ``--root DIR`` names the tree to audit (default:
the repository that holds this script); ``--out FILE`` writes the result there instead;
``--tokens FILE`` names another token list (default: ``no_cs4_tokens.txt`` beside this
script; ``record_check`` compares ``token_list_sha256`` with the committed list). Standard
library only: it imports no module of the chain and writes nothing into the audited tree.

What it does:

1. The import audit. From the entry points (every command of STRUCTURE.md 3.1 point 7 and
   3.2, the check command, ``tools/sprint/run_case.py`` and the fork's pipeline that stage
   ``fork`` starts) it walks the source with ``ast`` through every ``import`` and
   ``from ... import`` inside ``sketch2sim`` and ``tools``, at the top of a module, inside a
   function and in a type-checking block alike; a package's ``__init__`` and ``__main__``
   come with it. It follows a dynamic import whose module is a written string
   (``importlib.import_module``, ``__import__``, ``runpy``) and a child command: a module
   or script that a string of code starts, being the whole string (an item of an argument
   list such as ``["-m", "sketch2sim.optim.spec_loop"]``) or written as ``-m <module>`` or
   ``python <script>`` inside a longer string (a command line, also in an f-string); a
   module or script only cited in a longer text is not followed (the string audit reads
   that text). Each is listed with file and line, and a dynamic import whose module is not
   written out is listed only. A module reached that is, or lies under, a bench path of the token list
   is an import hit; the walk stops there (its imports are not followed and its text is not
   searched: what lies behind it goes when the chain's import goes). A name token written
   ``module.function`` is a bench function: a ``from ... import`` of that function from a
   module of that last name is an import hit too. The four parser modules of section 10 are
   listed, never hits. An entry point missing from the tree is listed as missing. With
   ``--run-folder`` every path-like string of the run's records (``run_case_command.json``:
   its ``argv``, a ``--flag=value`` read by its value, and any other key;
   ``run_manifest.json`` of a search run; the ``chain`` block of ``base/handover.json``) is
   listed with its key, and one at or under a bench path is an import hit.
2. The string audit. Every token of the token list is searched in each line of the code of
   every module reached, of every text an agent reads (``agents/instructions/*.md``,
   ``spec_loop/instructions/*.md``, ``defaults.csv``, ``step_defaults.csv``,
   ``handbook_heuristics.csv``, ``verified_calls.csv``) and of the handbook's three card
   files (``handbook_cards.csv``, ``handbook_sources.csv``, ``handbook_left_out.csv``;
   amendment 119), which the audit reads as agents' texts; in the value of every string of
   code (so an escaped ``\\`` or two strings written side by side hide nothing); and in
   every path or text that
   code joins from parts (``a / "b"``, ``Path("a", "b")``, ``os.path.join``, ``joinpath``,
   ``"/".join([...])``, ``"a" + "b"``; a part that is not a written string reads ``*``). A
   token in code (a string of code included: system prompts and schema texts stand there)
   or in an agent's text is a hit. In a new file of STRUCTURE.md section 2 (and in a file of
   the handbook work that amendment 119 names until that section does) a token in a
   comment or a docstring is a hit too; in an older module it is a ``comment_mention``. A
   string that stands alone as a statement (a docstring, also after an assignment) counts
   as a docstring; a comment that names a token hides no hit of the code on its line. The
   user prompts of a run are not searched. The registry ``hysys/hysys_com_facts.json`` is
   searched leaf by leaf of its parsed JSON (escapes undone), each leaf under its own key: a
   token in the evidence fields ``condition`` and ``result`` is listed (point 4), in any
   other field a hit.
3. Allowed, two classes only (STRUCTURE.md section 10). (a) "Hash only": the light gate's
   two protected file names (the list's ``hash-only`` tokens), and only as a string of code
   that is exactly that name; a token inside such a name counts once, with it. Anywhere else
   (in a longer string, an agent's text, a comment of a new file) the name is a hit. (b)
   "The audit's own name": a token inside one of ``OWN_NAMES`` (this tool's, its token
   list's and its output's names, and the format id), wherever a module writes it; an
   agent's text gets no such exception.
4. Listed, not hits (STRUCTURE.md section 10, point 4; amendment 13): ``registry_mentions``,
   the tokens in the registry's evidence fields; ``fork_text_mentions``, the tokens in the
   fork's own instruction and recipe files (``FORK_TEXT_FOLDERS``, ``FORK_TEXT_FILES``; a
   workbook's text members are searched by their text, XML tags removed; UTF-16 and UTF-32
   texts by their byte-order mark; a binary file or member is listed; a module among them
   that the walk reaches, and an agent's text, are left to the string audit). Both are
   counted and printed.

Output fields (STRUCTURE.md section 10): ``format``, ``code_commit`` (``+dirty`` when a
tracked file has changes or git cannot read the status; an untracked file leaves it clean,
the launcher's own rule), ``method``, ``modules``, ``import_hits`` (each: ``file``, ``line``,
``module``, ``place``, ``what``, ``token``, ``class``), ``string_hits`` (each: ``file``,
``line``, ``token``, ``class``, ``place``), ``comment_mentions``, ``listed``, ``allowed``,
``hits`` (a number), ``token_list_sha256``, ``registry_mentions`` (each: ``file``,
``line``, ``token``, ``class``, ``key``), ``fork_text_mentions`` (each: ``file``, ``line``,
``token``, ``class``, and ``member`` in a workbook). One field more, which section 10 does
not name (the advising session's order of 4 December, 2026): ``untracked_code_files`` (a
number: the files that git does not track whose names end in ``.py`` under the packages
that the walk follows; null where git cannot say; it fails nothing). An ``allowed`` entry has ``place``
"hash only" or "the audit's own name" (then ``at``: code, comment or docstring). In the file a token is named by its line number
in the token list and its class; an import hit also names the module or input path that it
reached, which is a bench path. In what is printed every token is masked as
``<token N>``. Exit codes: 0 no hit; 1 one hit or more; 2 refused or an error. The chain
records the code; a hit does not stop the chain.
"""

from __future__ import annotations

import argparse
import ast
import fnmatch
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tokenize
import zipfile
from collections.abc import Iterator, Sequence
from dataclasses import dataclass, field
from decimal import ROUND_HALF_EVEN, Decimal, InvalidOperation
from pathlib import Path
from typing import Any

FORMAT = "s2s-no-cs4-audit-1"
EXIT_CLEAN, EXIT_HITS, EXIT_REFUSED = 0, 1, 2
TOKENS_NAME = "no_cs4_tokens.txt"
OUTPUT_NAME = "no_cs4_audit.json"
OWN_NAMES: tuple[str, ...] = ("audit_no_cs4", "no_cs4_tokens", "no_cs4_audit", FORMAT)
"""The audit's own names (STRUCTURE.md section 10; amendment 13): wherever a module names
them, a token inside one is "allowed: the audit's own name", never a hit."""
_OWN = re.compile(
    r"(?<![A-Za-z0-9])(?:" + "|".join(re.escape(n) for n in OWN_NAMES) + r")(?![A-Za-z0-9])",
    re.IGNORECASE,
)
REGISTRY = "sketch2sim/optim/hysys/hysys_com_facts.json"
REGISTRY_EVIDENCE_KEYS: tuple[str, ...] = ("condition", "result")
"""The registry's evidence fields: a token there is a ``registry_mentions`` entry, not a hit;
a token in any other field of the registry (code reads kind, member, access, status) is a hit."""
FORK_TEXT_FOLDERS: tuple[str, ...] = ("sketch2sim/instructions", "sketch2sim/RAG")
FORK_TEXT_FILES: tuple[str, ...] = ("sketch2sim/hysys_template_base.py",)
"""The fork's own instruction and recipe files (RULES.md rule 10 freezes them): a token there
is a ``fork_text_mentions`` entry, not a hit. A Python module among them that the walk reaches
is audited as a module instead."""
_ZIP_SUFFIXES: tuple[str, ...] = (".xlsx", ".xlsm", ".docx")

ENTRY_MODULES: tuple[str, ...] = (
    "sketch2sim.optim.spec_loop",
    "sketch2sim.optim.agents.basis_agent",
    "sketch2sim.optim.acceptance",
    "sketch2sim.optim.agents.reviewer",
    "sketch2sim.optim.plain_base",
    "sketch2sim.optim.run_search",
    "sketch2sim.optim.record_check",
    "sketch2sim.pipeline",
)
"""``python -m`` entry points: STRUCTURE.md 3.1 point 7 and 3.2, the check command (stage
S4), and the fork's pipeline (``python -m sketch2sim.pipeline``, started by stage ``fork``)."""
ENTRY_SCRIPTS: tuple[str, ...] = (
    "tools/sprint/run_case.py",
    "tools/paper/audit_no_cs4.py",
    "tools/paper/audit_open_book.py",
)
PARSER_MODULES: tuple[str, ...] = (
    "sketch2sim/optim/spec_manifest.py",
    "sketch2sim/optim/design_basis.py",
    "sketch2sim/optim/register.py",
    "sketch2sim/optim/basis_check.py",
)
"""The four modules that parse hand-written inputs (section 10): listed, not hits."""
NEW_FILES: tuple[str, ...] = (
    "sketch2sim/optim/agents/basis_agent.py",
    "sketch2sim/optim/agents/reviewer.py",
    "sketch2sim/optim/agents/instructions/basis.md",
    "sketch2sim/optim/agents/instructions/reviewer.md",
    "sketch2sim/optim/spec_loop/free_rounds.py",
    "sketch2sim/optim/spec_loop/column_step.py",
    "sketch2sim/optim/spec_loop/instructions/builder.md",
    "sketch2sim/optim/reaction_step.py",
    "sketch2sim/optim/recycle_step.py",
    "sketch2sim/optim/step_defaults.csv",
    "sketch2sim/optim/acceptance.py",
    "sketch2sim/optim/base_lookup.py",
    "sketch2sim/optim/web_wrapper.py",
    "tools/paper/audit_no_cs4.py",
    "tools/paper/audit_open_book.py",
    # the handbook work: named by amendment 119 (the page briefs/HANDBOOK_RAG_2026-12-04.md,
    # section 9, item 2) until STRUCTURE.md section 2 names them
    "sketch2sim/optim/agents/handbook.py",
    "sketch2sim/optim/agents/handbook_cards.csv",
    "sketch2sim/optim/agents/handbook_sources.csv",
    "sketch2sim/optim/agents/handbook_left_out.csv",
    "sketch2sim/optim/agents/instructions/basis_cards.md",
    "sketch2sim/optim/agents/instructions/reviewer_cards.md",
    "sketch2sim/optim/agents/instructions/a1_cards.md",
    "sketch2sim/optim/spec_loop/instructions/builder_cards.md",
    "tools/sprint/check_handbook_cards.py",
)
"""The new files of STRUCTURE.md section 2 (and, until that section names them, the files of the
handbook work that amendment 119 names): a token in their comments and docstrings is a hit. A
text that is no module (a card file, a card instruction file) is an agent's text, where every
token is a hit already; a module is read only when the walk reaches it."""
AGENT_TEXT_GLOBS: tuple[str, ...] = (
    "sketch2sim/optim/agents/instructions/*.md",
    "sketch2sim/optim/spec_loop/instructions/*.md",
)
AGENT_TEXT_NAMES: tuple[str, ...] = (
    "defaults.csv",
    "step_defaults.csv",
    "handbook_heuristics.csv",
    "verified_calls.csv",  # B-S1's extract of verified calls (the advising session, 3 Dec)
    # the handbook's three card files (amendment 119; the page's section 6, items 5 and 6a)
    "handbook_cards.csv",
    "handbook_sources.csv",
    "handbook_left_out.csv",
)
RECORD_FILES: tuple[str, ...] = ("run_case_command.json", "run_manifest.json", "base/handover.json")
"""The run's records whose path-like strings are checked (``--run-folder``): the chain's
command, a search run's manifest, and the ``chain`` block of the handover."""
SKIPPED_KEYS: tuple[str, ...] = ("git_status",)
"""Keys of the records that hold no input (the tree's own state at the run)."""
_PATH_LIKE = re.compile(r"[/\\]|\.[A-Za-z][A-Za-z0-9]{0,4}$")
SEARCHED: tuple[str, ...] = ("sketch2sim", "tools")
"""Top-level packages whose modules the import walk follows (standard and third-party
libraries are not followed)."""
SOURCE_FOLDERS: tuple[str, ...] = ("sketch2sim", "tools", "tests", "docs")
"""Folders of the audited tree that an output must never be written into."""
CLASSES: tuple[str, ...] = ("names", "values and species")
KINDS: tuple[str, ...] = ("name", "path", "hash-only", "species", "number")
MIN_SIG = 4
MAX_HASH_ONLY = 2
DYNAMIC_CALLS: tuple[str, ...] = (
    "import_module",
    "__import__",
    "run_module",
    "run_path",
    "spec_from_file_location",
)
METHOD = (
    "import audit: ast walk from the entry points (STRUCTURE.md 3.1 point 7 and 3.2, "
    "record_check, tools/sprint/run_case.py, the fork's pipeline) through every import and "
    "from-import inside sketch2sim and tools, at module level, inside functions and in "
    "type-checking blocks, with each package's __init__ and __main__; dynamic imports with a "
    "written module, and child commands (a module or script that a string of code starts: "
    "the whole string, or -m <module> / python <script> inside a longer string or an "
    "f-string; one only cited in a longer text is left to the string audit), followed and "
    "listed; a "
    "reached module at or under a bench path token is a hit, and the walk stops there (its "
    "imports are not followed and its text is not searched: it goes when the chain's import "
    "goes); a from-import of a bench function (a name token module.function: that function "
    "imported from a module of that last name) is a hit; every path-like string of the run's "
    "records (run_case_command.json, run_manifest.json, the chain block of "
    "base/handover.json) listed with its key and checked against the bench path tokens. "
    "string audit: every token, by kind (name, path, hash-only and species: case-insensitive "
    "at boundaries; number: equal at the smaller count of significant digits, at least 4), "
    "in each line of the source of every reached module, of the agents' texts and of the "
    "handbook's three card files (read as agents' texts, amendment 119), in the "
    "value of every string of code, and in every path or text that code joins from parts "
    "(a / 'b', Path(...), os.path.join, joinpath, '/'.join, +); a comment or docstring hit "
    "(a string standing alone as a statement is a docstring) in an older module is a "
    "comment_mention, in a new file of STRUCTURE.md section 2 (or of the handbook work that "
    "amendment 119 names) a hit; a hash-only name is "
    "allowed only as a string of code that is exactly that name, and a token inside it "
    "counts once with it; a token inside one of the audit's own names (audit_no_cs4, "
    "no_cs4_tokens, no_cs4_audit, the format id; case-insensitive, no letter or digit beside "
    "it) in a module is allowed as the audit's own name; agents' texts get no such "
    "exception; a comment naming a token hides no code hit on its line. listed, not hits: "
    "registry_mentions, every token in the evidence fields condition and result of "
    "sketch2sim/optim/hysys/hysys_com_facts.json, read leaf by leaf of its parsed JSON under "
    "each leaf's own key (a token in any other field of it is a hit); fork_text_mentions, "
    "every token in the files under sketch2sim/instructions/ and sketch2sim/RAG/ and in "
    "sketch2sim/hysys_template_base.py (a workbook's text members by their text, XML tags "
    "removed; binary files and members listed; a Python module there that the walk reaches, "
    "and an agent's text, are audited as such)"
)


class AuditError(Exception):
    """A refusal (exit 2)."""


# -- the token list ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Token:
    line: int
    cls: str
    kind: str
    text: str
    excepted: tuple[str, ...] = ()

    @property
    def folder(self) -> bool:
        return self.kind == "path" and self.text.endswith("/")


def _norm_path(text: str) -> str:
    return text.replace("\\", "/").lower()


def read_tokens(path: Path) -> tuple[list[Token], str]:
    """The tokens and the SHA-256 of the list file."""
    if not path.is_file():
        raise AuditError(f"the token list {path} does not exist")
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    tokens: list[Token] = []
    cls = None
    for number, raw in enumerate(data.decode("utf-8").split("\n"), start=1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        heading = re.fullmatch(r"\[class: (.+)\]", line)
        if heading:
            if heading.group(1) not in CLASSES:
                raise AuditError(f"token list line {number}: unknown class")
            cls = heading.group(1)
            continue
        kind, _, rest = line.partition(" ")
        if kind not in KINDS or not rest.strip():
            raise AuditError(f"token list line {number}: not '<kind> <text>' with a known kind")
        if cls is None:
            raise AuditError(f"token list line {number}: a token before any class heading")
        text, excepted = rest.strip(), ()
        if kind == "path" and " except " in text:
            text, _, more = text.partition(" except ")
            excepted = tuple(_norm_path(p.strip()) for p in more.split(" except ") if p.strip())
        if kind == "number":
            try:
                Decimal(text)
            except InvalidOperation:
                raise AuditError(f"token list line {number}: not a number") from None
        if kind == "hash-only" and not text.lower().endswith(".hsc"):
            raise AuditError(f"token list line {number}: a hash-only name must be an .hsc file")
        tokens.append(Token(number, cls, kind, text.strip(), excepted))
    if not tokens:
        raise AuditError(f"the token list {path} holds no token")
    if sum(1 for t in tokens if t.kind == "hash-only") > MAX_HASH_ONLY:
        raise AuditError(f"more than {MAX_HASH_ONLY} hash-only tokens: only the light gate's two names")
    return tokens, digest


# -- matching ---------------------------------------------------------------------------------

_NUMBER = re.compile(r"(?<![A-Za-z0-9_.])[-+]?(?:\d[\d_]*\.[\d_]*|\.\d[\d_]*|\d[\d_]*)(?:[eE][-+]?\d+)?")
"""A number written in a text; Python's digit separators ("_") are read."""


def _sig_digits(text: str) -> int:
    body = text.lstrip("-+").lower()
    if "e" in body:
        body = body.split("e")[0]
    return len(body.replace(".", "").lstrip("0").rstrip("0"))


def _round_sig(value: Decimal, digits: int) -> Decimal:
    if value == 0:
        return value
    quantum = Decimal(1).scaleb(value.adjusted() - digits + 1)
    return value.quantize(quantum, rounding=ROUND_HALF_EVEN)


def numbers_equal(token: str, written: str) -> bool:
    """A written number matches a number token: equal at the smaller count of significant
    digits, which must be at least ``MIN_SIG``; the sign is ignored."""
    k = min(_sig_digits(token), _sig_digits(written))
    if k < MIN_SIG:
        return False
    try:
        a, b = abs(Decimal(token)), abs(Decimal(written))
    except InvalidOperation:
        return False
    return _round_sig(a, k) == _round_sig(b, k)


def _word_pattern(text: str) -> re.Pattern[str]:
    """A token as a pattern. A folder path token also matches without its last "/", when
    no letter, digit or "_" follows."""
    text = text.replace("\\", "/")
    folder = text.endswith("/")
    core = text.rstrip("/") if folder else text
    first, last = core[:1], core[-1:]
    before = r"(?<![A-Za-z0-9])" if first.isalpha() else (r"(?<![0-9])" if first.isdigit() else "")
    if folder:
        after = r"(?:/|(?![A-Za-z0-9_]))"
    else:
        after = r"(?![A-Za-z0-9])" if last.isalpha() else (r"(?![0-9])" if last.isdigit() else "")
    return re.compile(before + re.escape(core) + after, re.IGNORECASE)


def _excepted_at(low: str, start: int, excepted: tuple[str, ...]) -> bool:
    """Whether the text from ``start`` on is one of the excepted paths (at a boundary)."""
    for path in excepted:
        end = start + len(path)
        if low.startswith(path, start) and (end == len(low) or not (low[end].isalnum() or low[end] == "_")):
            return True
    return False


class Matcher:
    """Finds the tokens in one line of text: ``[(token, start, end)]``."""

    def __init__(self, tokens: list[Token]) -> None:
        self.tokens = tokens
        self._words = [
            (t, _word_pattern(t.text), t.text.replace("\\", "/").rstrip("/").lower())
            for t in tokens
            if t.kind != "number"
        ]
        self._numbers = [t for t in tokens if t.kind == "number"]

    def find(self, line: str) -> list[tuple[Token, int, int]]:
        text = line.replace("\\", "/")
        low = text.lower()
        found: list[tuple[Token, int, int]] = []
        for token, pattern, needle in self._words:
            if needle in low:  # a quick test before the pattern
                for match in pattern.finditer(text):
                    if token.excepted and _excepted_at(low, match.start(), token.excepted):
                        continue  # the path that " except " takes out of the folder token
                    found.append((token, match.start(), match.end()))
        if self._numbers:
            for match in _NUMBER.finditer(text):
                written = match.group(0).replace("_", "")
                for token in self._numbers:
                    if numbers_equal(token.text, written):
                        found.append((token, match.start(), match.end()))
        return found

    def mask(self, text: str) -> str:
        """``text`` with every token in it replaced by ``<token N>`` (for what is printed)."""
        spans = sorted(self.find(text), key=lambda f: (f[1], -f[2]))
        out, at = [], 0
        for token, start, end in spans:
            if start < at:
                continue
            out.append(text.replace("\\", "/")[at:start])
            out.append(f"<token {token.line}>")
            at = end
        out.append(text.replace("\\", "/")[at:])
        return "".join(out)


def under_bench(path: str, tokens: list[Token]) -> Token | None:
    """The bench path token that a repository path (or an input path) is, or lies under."""
    target = _norm_path(path).rstrip("/")
    for token in tokens:
        if token.kind != "path":
            continue
        bench = _norm_path(token.text)
        if token.folder:  # the folder itself, or anything under it, relative or absolute
            hit = f"/{bench}" in f"/{target}/"
        else:
            hit = target == bench or target.endswith(f"/{bench}")
        if hit and not any(target == e or target.endswith(f"/{e}") for e in token.excepted):
            return token
    return None


# -- the source tree --------------------------------------------------------------------------


@dataclass
class Edge:
    importer: str
    line: int | None
    target: str
    place: str


@dataclass
class Walk:
    root: Path
    reached: dict[str, str] = field(default_factory=dict)
    """repository path -> how it was first reached"""
    edges: list[Edge] = field(default_factory=list)
    listed: list[dict[str, Any]] = field(default_factory=list)
    trees: dict[str, ast.Module] = field(default_factory=dict)
    from_imports: list[tuple[str, int, str, str, str]] = field(default_factory=list)
    """(importer, line, module, name, place) of every ``from module import name``"""

    def rel(self, path: Path) -> str:
        return path.resolve().relative_to(self.root.resolve()).as_posix()

    def module_files(self, dotted: str) -> list[Path]:
        """The files that importing ``dotted`` loads: each package's ``__init__`` on the
        way, and the module's own file. Empty when it is not in the searched packages."""
        parts = dotted.split(".")
        if not parts or parts[0] not in SEARCHED:
            return []
        files: list[Path] = []
        here = self.root
        for i, part in enumerate(parts):
            here = here / part
            init = here / "__init__.py"
            if init.is_file():
                files.append(init)
            elif here.is_dir() and i < len(parts) - 1:
                continue  # a namespace package
            elif here.with_suffix(".py").is_file() and i == len(parts) - 1:
                files.append(here.with_suffix(".py"))
            elif not here.is_dir():
                return []
        return files

    def exists(self, dotted: str) -> bool:
        parts = dotted.split(".")
        base = self.root.joinpath(*parts)
        return base.with_suffix(".py").is_file() or (base / "__init__.py").is_file() or (
            parts[0] in SEARCHED and base.is_dir()
        )

    def dotted_of(self, rel: str) -> str:
        parts = rel[: -len(".py")].split("/")
        if parts[-1] == "__init__":
            parts = parts[:-1]
        return ".".join(parts)


def _bare_strings(tree: ast.Module) -> list[ast.Expr]:
    """Every string that stands alone as a statement: the docstrings of modules, classes
    and functions, and the attribute docstrings of PEP 257 (a string after an
    assignment). Such a string has no effect when the module runs."""
    return [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)
    ]


def _docstring_lines(tree: ast.Module) -> set[int]:
    lines: set[int] = set()
    for node in _bare_strings(tree):
        lines.update(range(node.lineno, (node.end_lineno or node.lineno) + 1))
    return lines


def _docstring_nodes(tree: ast.Module) -> set[int]:
    return {id(node.value) for node in _bare_strings(tree)}


JOINED_PATH = "code (a joined path)"
JOINED_TEXT = "code (joined strings)"
_JOINERS: tuple[str, ...] = ("join", "Path", "PurePath", "PurePosixPath", "PureWindowsPath", "PosixPath", "WindowsPath")


def _text_or_star(node: ast.AST) -> str:
    return node.value if isinstance(node, ast.Constant) and isinstance(node.value, str) else "*"


def _is_path_node(node: ast.AST) -> bool:
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        return True
    if isinstance(node, ast.Call):
        name = _call_name(node)
        return name in _JOINERS or (name == "joinpath" and isinstance(node.func, ast.Attribute))
    return False


def _path_parts(node: ast.AST) -> list[str]:
    """The parts of a path that code builds: ``a / "b"``, ``Path("a", "b")``,
    ``os.path.join("a", "b")``, ``p.joinpath("a")``, ``"/".join(["a", "b"])``; a part that
    is not a written string is ``*``."""
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        return _path_parts(node.left) + _path_parts(node.right)
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return ["".join(_concat_parts(node))]
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return [node.value]
    if isinstance(node, ast.Call):
        name = _call_name(node)
        receiver = node.func.value if isinstance(node.func, ast.Attribute) else None
        if name == "joinpath" and receiver is not None:
            return _path_parts(receiver) + [_text_or_star(a) for a in node.args]
        if (
            name == "join"
            and isinstance(receiver, ast.Constant)
            and isinstance(receiver.value, str)
            and len(node.args) == 1
            and isinstance(node.args[0], (ast.List, ast.Tuple))
        ):
            return [_text_or_star(e) for e in node.args[0].elts]
        if name in _JOINERS:
            return [_text_or_star(a) for a in node.args] or ["*"]
    return ["*"]


def _concat_parts(node: ast.AST) -> list[str]:
    """The parts of a text that code joins with ``+``."""
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return _concat_parts(node.left) + _concat_parts(node.right)
    if _is_path_node(node):
        return ["/".join(p.strip("/\\") for p in _path_parts(node))]
    return [_text_or_star(node)]


def joined_paths(tree: ast.Module) -> list[tuple[int, int, str, str]]:
    """``(first line, last line, text, place)`` of every path or text that code builds from
    parts with at least one written string: ``a / "b" / "c"``, ``Path("a", "b")``,
    ``os.path.join("a", "b")``, ``p.joinpath("a")``, ``"/".join(["a", "b"])``,
    ``"a" + b``. Only the whole expression counts, not each of its parts again."""
    inner: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Div, ast.Add)):
            inner.update((id(node.left), id(node.right)))
        elif isinstance(node, ast.Call) and _call_name(node) == "joinpath" and isinstance(node.func, ast.Attribute):
            inner.add(id(node.func.value))
    out: list[tuple[int, int, str, str]] = []
    for node in ast.walk(tree):
        if id(node) in inner:
            continue
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            parts, place = _concat_parts(node), JOINED_TEXT
            text = "".join(parts)
        elif _is_path_node(node):
            parts, place = _path_parts(node), JOINED_PATH
            text = "/".join(p.strip("/\\") for p in parts)
        else:
            continue
        if len(parts) >= 2 and any(p != "*" for p in parts):
            out.append((node.lineno, node.end_lineno or node.lineno, text, place))
    return out


def _code_texts(tree: ast.Module) -> list[tuple[int, int, str, str]]:
    """``(first line, last line, text, place)`` of the value of every string of code (bare
    string statements left out: they are docstrings) and of every joined path or text."""
    docs = _docstring_nodes(tree)
    out = [
        (node.lineno, node.end_lineno or node.lineno, node.value, "code")
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs
    ]
    return out + joined_paths(tree)


def _standalone_literals(tree: ast.Module, names: Sequence[str]) -> dict[int, set[str]]:
    """Lines that hold a string of code which is exactly one of ``names`` (case ignored)."""
    wanted = {n.lower() for n in names}
    out: dict[int, set[str]] = {}
    docs = _docstring_nodes(tree)
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs:
            if node.value.strip().lower() in wanted:
                out.setdefault(node.lineno, set()).add(node.value.strip().lower())
    return out


def _unshielded(found: list[tuple[Token, int, int]]) -> list[tuple[Token, int, int]]:
    """``(token, start, end)`` of the tokens found, less those inside a hash-only name (a
    token inside such a name counts once, with it)."""
    shields = [(s, e) for t, s, e in found if t.kind == "hash-only"]
    return [
        (t, s, e)
        for t, s, e in found
        if t.kind == "hash-only" or not any(a <= s and e <= b for a, b in shields)
    ]


def _own_spans(text: str) -> list[tuple[int, int]]:
    """Where the audit's own names stand in ``text``."""
    return [m.span() for m in _OWN.finditer(text)]


_NOTE_PLACES = ("comment", "docstring")


def _inside_any(start: int, end: int, spans: list[tuple[int, int]]) -> bool:
    return any(a <= start and end <= b for a, b in spans)


def _comment_columns(source: str) -> dict[int, int]:
    columns: dict[int, int] = {}
    try:
        for tok in tokenize.generate_tokens(io.StringIO(source).readline):
            if tok.type == tokenize.COMMENT:
                columns.setdefault(tok.start[0], tok.start[1])
    except (tokenize.TokenError, SyntaxError, IndentationError):
        pass
    return columns


def _is_type_checking(test: ast.expr) -> bool:
    return (isinstance(test, ast.Name) and test.id == "TYPE_CHECKING") or (
        isinstance(test, ast.Attribute) and test.attr == "TYPE_CHECKING"
    )


def _imports(tree: ast.Module) -> list[tuple[ast.AST, str]]:
    """Every import node with its place: at top, inside a function, type-checking."""
    out: list[tuple[ast.AST, str]] = []

    def visit(node: ast.AST, place: str) -> None:
        for child in ast.iter_child_nodes(node):
            here = place
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
                here = "import inside a function"
            elif isinstance(child, ast.If) and _is_type_checking(child.test):
                for sub in child.body:
                    if isinstance(sub, (ast.Import, ast.ImportFrom)):
                        out.append((sub, "type-checking import"))
                    else:
                        visit(sub, "type-checking import")
                for sub in child.orelse:
                    visit_one(sub, place)
                continue
            if isinstance(child, (ast.Import, ast.ImportFrom)):
                out.append((child, here))
            else:
                visit(child, here)

    def visit_one(node: ast.AST, place: str) -> None:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            out.append((node, place))
        else:
            visit(node, place)

    visit(tree, "import at top")
    return out


def _call_name(node: ast.Call) -> str | None:
    func = node.func
    if isinstance(func, ast.Name):
        return func.id
    if isinstance(func, ast.Attribute):
        return func.attr
    return None


_MODULE_STRING = re.compile(r"(?:sketch2sim|tools)(?:\.[A-Za-z_][A-Za-z0-9_]*)+")
_SCRIPT_STRING = re.compile(r"tools[/\\][A-Za-z0-9_./\\-]+\.py")
_RUN_MODULE = re.compile(r"(?<!\S)-m\s+((?:sketch2sim|tools)(?:\.[A-Za-z_][A-Za-z0-9_]*)+)(?![\w.])")
"""A child command inside a longer string: ``-m <module>``."""
_RUN_SCRIPT = re.compile(
    r"(?<![\w.-])(?:python[0-9.]*(?:\.exe)?|py)[\"']?\s+[\"']?(tools[/\\][A-Za-z0-9_./\\-]+\.py)(?![\w])",
    re.IGNORECASE,
)
"""A child command inside a longer string: ``python <script>`` (``python.exe``, ``py``)."""


def run_targets(text: str) -> tuple[list[str], list[str]]:
    """The modules and scripts that a string of code starts: the whole string when it is
    one (an item of an argument list), else each ``-m <module>`` and ``python <script>``
    inside it (a command line, also in an f-string). A module or script only named in a
    longer text (a citation, a message) is not one; the string audit reads that text."""
    whole = text.strip()
    if _MODULE_STRING.fullmatch(whole):
        return [whole], []
    if _SCRIPT_STRING.fullmatch(whole):
        return [], [whole]
    return [m.group(1) for m in _RUN_MODULE.finditer(text)], [m.group(1) for m in _RUN_SCRIPT.finditer(text)]


def walk_tree(root: Path, is_bench: Any = lambda rel: False) -> Walk:
    """Every module that the entry points load. The walk stops at a bench module: it is
    reached (and its import is a hit), but its own imports are not followed, so that
    what lies behind it is not counted twice; it goes when the chain's import goes."""
    walk = Walk(root)
    queue: list[str] = []

    def reach(path: Path, how: str) -> None:
        rel = walk.rel(path)
        if rel not in walk.reached:
            walk.reached[rel] = how
            if not is_bench(rel):
                queue.append(rel)

    def reach_module(dotted: str, importer: str, line: int | None, place: str) -> bool:
        files = walk.module_files(dotted)
        for file in files:
            rel = walk.rel(file)
            walk.edges.append(Edge(importer, line, rel, place))
            reach(file, place)
        if files and place in ("entry point", "named in a string"):  # run with python -m
            main = root.joinpath(*dotted.split(".")) / "__main__.py"
            if main.is_file():
                walk.edges.append(Edge(importer, line, walk.rel(main), place))
                reach(main, place)
        return bool(files)

    for dotted in ENTRY_MODULES:
        if not walk.exists(dotted):
            walk.listed.append({"kind": "missing entry point", "file": None, "line": None, "module": dotted})
            continue
        reach_module(dotted, "(entry point)", None, "entry point")
    for script in ENTRY_SCRIPTS:
        path = root / script
        if path.is_file():
            walk.edges.append(Edge("(entry point)", None, script, "entry point"))
            reach(path, "entry point")
        else:
            walk.listed.append({"kind": "missing entry point", "file": None, "line": None, "module": script})

    while queue:
        rel = queue.pop(0)
        path = root / rel
        if path.suffix != ".py":
            continue
        source = path.read_text(encoding="utf-8", errors="replace")
        try:
            tree = ast.parse(source, filename=rel)
        except SyntaxError as error:
            raise AuditError(f"{rel} cannot be parsed ({error.msg}, line {error.lineno})") from None
        walk.trees[rel] = tree
        module = walk.dotted_of(rel)
        package = module if rel.endswith("__init__.py") else module.rpartition(".")[0]
        for node, place in _imports(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    reach_module(alias.name, rel, node.lineno, place)
                continue
            base = node.module or ""
            if node.level:
                anchor = package.split(".")
                anchor = anchor[: len(anchor) - (node.level - 1)] if node.level > 1 else anchor
                base = ".".join([*anchor, *([base] if base else [])])
            if base:
                reach_module(base, rel, node.lineno, place)
            for alias in node.names:
                name = f"{base}.{alias.name}" if base else alias.name
                walk.from_imports.append((rel, node.lineno, base, alias.name, place))
                if alias.name != "*" and walk.exists(name):
                    reach_module(name, rel, node.lineno, place)
        docstrings = _docstring_nodes(tree)
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and _call_name(node) in DYNAMIC_CALLS:
                position = 1 if _call_name(node) == "spec_from_file_location" else 0
                arg = node.args[position] if len(node.args) > position else None
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    target = arg.value
                    entry = {"kind": "dynamic import", "file": rel, "line": node.lineno, "module": target}
                    walk.listed.append(entry)
                    if target.endswith(".py") and (root / target.replace("\\", "/")).is_file():
                        walk.edges.append(Edge(rel, node.lineno, target.replace("\\", "/"), "dynamic import"))
                        reach(root / target.replace("\\", "/"), "dynamic import")
                    else:
                        reach_module(target, rel, node.lineno, "dynamic import")
                else:
                    walk.listed.append(
                        {"kind": "dynamic import, module not written out", "file": rel, "line": node.lineno, "module": None}
                    )
            elif isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docstrings:
                # a child command: a module or script that a string of code starts (the
                # whole string, or "-m <module>" / "python <script>" inside a longer one)
                modules, scripts = run_targets(node.value)
                for dotted in modules:
                    while dotted.count(".") and not walk.exists(dotted):
                        dotted = dotted.rpartition(".")[0]  # an attribute after the module
                    if dotted.split(".")[0] in SEARCHED and "." in dotted and walk.exists(dotted):
                        walk.listed.append({"kind": "named in a string", "file": rel, "line": node.lineno, "module": dotted})
                        reach_module(dotted, rel, node.lineno, "named in a string")
                for script in scripts:
                    target = script.replace("\\", "/")
                    if (root / target).is_file():
                        walk.listed.append({"kind": "named in a string", "file": rel, "line": node.lineno, "module": target})
                        walk.edges.append(Edge(rel, node.lineno, target, "named in a string"))
                        reach(root / target, "named in a string")
    return walk


def agent_texts(root: Path) -> list[str]:
    found: set[str] = set()
    for pattern in AGENT_TEXT_GLOBS:
        found.update(p.relative_to(root).as_posix() for p in root.glob(pattern) if p.is_file())
    base = root / "sketch2sim"
    if base.is_dir():
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = [d for d in dirnames if d not in ("__pycache__", ".git")]
            for name in filenames:
                if name in AGENT_TEXT_NAMES:
                    found.add((Path(dirpath) / name).relative_to(root).as_posix())
    return sorted(found)


# -- the audit ----------------------------------------------------------------------------------


GIT_TIMEOUT_S = 30
"""The most seconds one git call may take, as the launcher allows (``plain_base.code_identity``)."""


def _git(root: Path, *args: str) -> str | None:
    """What ``git -C <root> <args>`` prints, or None when git cannot say (no repository, no
    git, no answer within ``GIT_TIMEOUT_S``). Read as UTF-8, so that a file's name never
    stops the audit."""
    try:  # --no-optional-locks: the audited tree's index is not refreshed (nothing written)
        done = subprocess.run(
            ["git", "--no-optional-locks", "-C", str(root), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=GIT_TIMEOUT_S,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    return done.stdout if done.returncode == 0 else None


def _code_commit(root: Path) -> str | None:
    """The audited tree's commit, with ``+dirty`` when a tracked file differs from it or git
    cannot read the status: the launcher's own rule (``plain_base.code_identity``, ``git
    status --porcelain --untracked-files=no``). An untracked file, such as the protected
    copy that a main checkout keeps, leaves it clean; ``_untracked_code_files`` counts the
    untracked code. None when git cannot say."""
    head = (_git(root, "rev-parse", "HEAD") or "").strip()
    if not head:
        return None
    status = _git(root, "status", "--porcelain", "--untracked-files=no")
    return f"{head}+dirty" if status is None or status.strip() else head


def _untracked_code_files(root: Path) -> int | None:
    """How many files that git does not track, with names that end in ``.py``, lie under the
    packages that the walk follows (``SEARCHED``: ``sketch2sim/`` and ``tools/``): code that
    could be imported, which ``code_commit`` does not mark (a staged file marks it). Git's
    own ignore rules apply, as in ``git status``. None when git cannot say. The audit fails
    nothing on this number."""
    names = _git(root, "ls-files", "--others", "--exclude-standard", "-z", "--", *SEARCHED)
    if names is None:
        return None
    return sum(1 for name in names.split("\0") if name.endswith(".py"))


def _strings(value: Any, key: str) -> Iterator[tuple[str, str]]:
    """``(key path, text)`` of every string in a JSON value."""
    if isinstance(value, dict):
        for name, item in value.items():
            if str(name) not in SKIPPED_KEYS:
                yield from _strings(item, f"{key}.{name}" if key else str(name))
    elif isinstance(value, list):
        for i, item in enumerate(value):
            yield from _strings(item, f"{key}[{i}]")
    elif isinstance(value, str):
        yield key, value


def record_paths(run_folder: Path) -> list[tuple[str, str, str]]:
    """``(record, key path, path)`` of every path-like string of the run's records
    (``RECORD_FILES``). A ``--flag=value`` string is read by its value, so that neither an
    abbreviated flag nor a flag that this audit does not know hides an input."""
    out: list[tuple[str, str, str]] = []
    for name in RECORD_FILES:
        path = run_folder / name
        if not path.is_file():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            raise AuditError(f"{name} of the run folder cannot be read ({type(error).__name__})") from None
        prefix = ""
        if name == "base/handover.json":
            data, prefix = (data.get("chain") if isinstance(data, dict) else None), "chain"
        for key, text in _strings(data, prefix):
            value = text.partition("=")[2] if text.startswith("-") and "=" in text else text
            value = value.strip()
            if value and _PATH_LIKE.search(value):
                out.append((name, key, value))
    return out


def _import_hit(file: str, line: int | None, module: str, place: str, what: str, token: Token) -> dict[str, Any]:
    return {
        "file": file,
        "line": line,
        "module": module,
        "place": place,
        "what": what,
        "token": token.line,
        "class": token.cls,
    }


def audit(root: Path, tokens: list[Token], token_sha: str, run_folder: Path | None = None) -> dict[str, Any]:
    """The audit of the tree ``root`` (and of ``run_folder``'s input paths)."""
    def is_bench(rel: str) -> bool:
        return under_bench(rel, tokens) is not None

    walk = walk_tree(root, is_bench)
    import_hits: list[dict[str, Any]] = []
    listed = list(walk.listed)
    seen_edges: set[tuple[str, int | None, str]] = set()
    for edge in walk.edges:
        key = (edge.importer, edge.line, edge.target)
        if key in seen_edges:
            continue
        seen_edges.add(key)
        bench = under_bench(edge.target, tokens)
        if edge.target in PARSER_MODULES:
            listed.append({"kind": "parser module", "file": edge.importer, "line": edge.line, "module": edge.target})
        elif bench is not None:
            import_hits.append(_import_hit(edge.importer, edge.line, edge.target, edge.place, "bench module", bench))
    # a bench function: a name token "module.function", imported by name from that module
    functions = [t for t in tokens if t.kind == "name" and "." in t.text.strip(".")]
    hit_lines = {(h["file"], h["line"]) for h in import_hits}
    for importer, line, base, name, place in walk.from_imports:
        for token in functions:
            module_last, _, function = token.text.lower().rpartition(".")
            if name.lower() == function and base.rpartition(".")[2].lower() == module_last:
                if (importer, line) not in hit_lines:  # one import line, one hit
                    hit_lines.add((importer, line))
                    import_hits.append(_import_hit(importer, line, f"{base}.{name}", place, "bench function", token))
    if run_folder is not None:
        if not any((run_folder / name).is_file() for name in RECORD_FILES[:2]):
            listed.append(
                {"kind": "no run record (run_case_command.json, run_manifest.json) in the run folder", "file": None, "line": None, "module": None}
            )
        for name, key, value in record_paths(run_folder):
            listed.append({"kind": "input path", "file": name, "line": None, "module": value, "key": key})
            bench = under_bench(value, tokens)
            if bench is not None:
                import_hits.append(_import_hit(name, None, value, f"input path {key}", "input path", bench))
    matcher = Matcher(tokens)
    hash_names = [t.text for t in tokens if t.kind == "hash-only"]
    string_hits: list[dict[str, Any]] = []
    mentions: list[dict[str, Any]] = []
    allowed: list[dict[str, Any]] = []
    texts = agent_texts(root)
    for rel in sorted(set(walk.reached) | set(texts)):
        path = root / rel
        if not path.is_file() or is_bench(rel):
            continue  # a bench module reached is an import hit; its own text is bench
        source = path.read_text(encoding="utf-8", errors="replace")
        is_py = rel.endswith(".py")
        tree = walk.trees.get(rel) if is_py else None
        doc_lines = _docstring_lines(tree) if tree is not None else set()
        comments = _comment_columns(source) if is_py else {}
        standalone = _standalone_literals(tree, hash_names) if tree is not None else {}
        new = rel in NEW_FILES
        # (token, place, own): own is True for a token inside one of the audit's own names,
        # which a module may write anywhere (agents' texts get no such exception)
        by_line: dict[int, list[tuple[Token, str, bool]]] = {}
        for number, line in enumerate(source.split("\n"), start=1):
            own_spans = _own_spans(line) if is_py else []
            for token, start, end in _unshielded(matcher.find(line)):
                if not is_py:
                    place = "agent text"
                elif number in doc_lines:
                    place = "docstring"
                elif number in comments and start >= comments[number]:
                    place = "comment"
                else:
                    place = "code"
                by_line.setdefault(number, []).append((token, place, _inside_any(start, end, own_spans)))
        if tree is not None:  # what a line of source does not show: string values, joined paths
            for first, last, text, place in _code_texts(tree):
                own_spans = _own_spans(text)
                for token, start, end in _unshielded(matcher.find(text)):
                    own = _inside_any(start, end, own_spans)
                    # skipped only when the source line already shows this token as code; a
                    # comment or docstring that names it on the same line hides no code hit
                    if any(
                        t.line == token.line and o == own and p not in _NOTE_PLACES
                        for n in range(first, last + 1)
                        for t, p, o in by_line.get(n, [])
                    ):
                        continue
                    by_line.setdefault(first, []).append((token, place, own))
        for number in sorted(by_line):
            seen: set[tuple[int, bool, bool]] = set()
            for token, place, own in by_line[number]:
                key = (token.line, own, place in _NOTE_PLACES)
                if key in seen:
                    continue
                seen.add(key)
                entry = {"file": rel, "line": number, "token": token.line, "class": token.cls, "place": place}
                if own:
                    allowed.append({**entry, "place": "the audit's own name", "at": place})
                elif token.kind == "hash-only" and place == "code" and token.text.lower() in standalone.get(number, set()):
                    allowed.append({**entry, "place": "hash only"})
                elif place in ("comment", "docstring") and not new:
                    mentions.append(entry)
                else:
                    string_hits.append(entry)
    registry_mentions, registry_hits, registry_listed = registry_scan(root, matcher)
    string_hits.extend(registry_hits)
    listed.extend(registry_listed)
    fork_mentions, fork_listed = fork_text_scan(root, matcher, set(walk.reached) | set(texts))
    listed.extend(fork_listed)
    return {
        "format": FORMAT,
        "code_commit": _code_commit(root),
        "untracked_code_files": _untracked_code_files(root),
        "method": METHOD,
        "modules": sorted(walk.reached),
        "import_hits": import_hits,
        "string_hits": string_hits,
        "comment_mentions": mentions,
        "listed": listed,
        "allowed": allowed,
        "hits": len(import_hits) + len(string_hits),
        "token_list_sha256": token_sha,
        "registry_mentions": registry_mentions,
        "fork_text_mentions": fork_mentions,
    }


def _json_leaves(text: str) -> list[tuple[str, str, int]]:
    """``(key, text, offset)`` of every leaf of a JSON text: a string by its decoded value, a
    number, true, false or null by its written text; a list's items under the list's key; the
    offset is where the leaf is written. The text must be valid JSON."""
    decoder = json.JSONDecoder()
    out: list[tuple[str, str, int]] = []
    ws = re.compile(r"[ \t\n\r]*")

    def skip(i: int) -> int:
        return ws.match(text, i).end()  # type: ignore[union-attr]

    def value(i: int, key: str) -> int:
        i = skip(i)
        ch = text[i]
        if ch == "{":
            i = skip(i + 1)
            if text[i] == "}":
                return i + 1
            while True:
                name, i = json.decoder.scanstring(text, skip(i) + 1)
                i = skip(i) + 1  # the ":"
                i = skip(value(i, name))
                if text[i] == "}":
                    return i + 1
                i += 1  # the ","
        if ch == "[":
            i = skip(i + 1)
            if text[i] == "]":
                return i + 1
            while True:
                i = skip(value(i, key))
                if text[i] == "]":
                    return i + 1
                i += 1
        if ch == '"':
            string, end = json.decoder.scanstring(text, i + 1)
            out.append((key, string, i))
            return end
        _, end = decoder.raw_decode(text, i)
        out.append((key, text[i:end], i))
        return end

    value(0, "")
    return out


def registry_scan(
    root: Path, matcher: Matcher
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """The registry ``REGISTRY``, by the key of each leaf of its parsed JSON (escapes undone):
    a token in an evidence field (``condition``, ``result``) is a mention; a token in any other
    field is a string hit. The line is where the leaf is written. A registry missing from the
    tree is listed; one that is not UTF-8 or not JSON is refused."""
    path = root / REGISTRY
    if not path.is_file():
        return [], [], [{"kind": "registry not in the tree", "file": REGISTRY, "line": None, "module": None}]
    try:
        text = path.read_bytes().decode("utf-8-sig")
        json.loads(text)
    except ValueError:  # UnicodeDecodeError and JSONDecodeError are both ValueErrors
        raise AuditError(f"the registry {REGISTRY} is not valid UTF-8 JSON") from None
    mentions: list[dict[str, Any]] = []
    hits: list[dict[str, Any]] = []
    seen: set[tuple[int, int, str]] = set()
    for key, leaf, offset in _json_leaves(text):
        number = text.count("\n", 0, offset) + 1
        for token, _, _ in _unshielded(matcher.find(leaf)):
            if (number, token.line, key) in seen:
                continue
            seen.add((number, token.line, key))
            entry = {"file": REGISTRY, "line": number, "token": token.line, "class": token.cls}
            if key in REGISTRY_EVIDENCE_KEYS:
                mentions.append({**entry, "key": key})
            else:
                hits.append({**entry, "place": f"registry field {key or '(none)'}"})
    return mentions, hits, []


def _fork_files(root: Path) -> list[str]:
    found: set[str] = set()
    for folder in FORK_TEXT_FOLDERS:
        base = root / folder
        if not base.is_dir():
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = [d for d in dirnames if d not in ("__pycache__", ".git")]
            for name in filenames:
                found.add((Path(dirpath) / name).relative_to(root).as_posix())
    found.update(rel for rel in FORK_TEXT_FILES if (root / rel).is_file())
    return sorted(found)


_XML_BREAK = re.compile(r"</(?:[A-Za-z0-9_]+:)?(?:si|c|row|p|tr|tc)>|<br\s*/?>", re.IGNORECASE)
_XML_TAG = re.compile(r"<[^>]*>")


def _xml_text(xml: str) -> str:
    """The text of an XML member: one line per shared string, cell, row or paragraph, with the
    runs of one string joined (a word split into runs is found whole) and entities undone."""
    import html

    return html.unescape(_XML_TAG.sub("", _XML_BREAK.sub("\n", xml)))


def _decode(data: bytes) -> str | None:
    """A text file's text (UTF-8, or UTF-16/32 by its byte-order mark), or None if binary."""
    for bom, codec in ((b"\xef\xbb\xbf", "utf-8-sig"), (b"\xff\xfe\x00\x00", "utf-32"), (b"\x00\x00\xfe\xff", "utf-32"),
                       (b"\xff\xfe", "utf-16"), (b"\xfe\xff", "utf-16")):
        if data.startswith(bom):
            return data.decode(codec, errors="replace")
    if b"\x00" in data[:8192]:
        return None
    return data.decode("utf-8", errors="replace")


def fork_text_scan(
    root: Path, matcher: Matcher, skipped: set[str]
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Every token in the fork's own instruction and recipe files: ``fork_text_mentions``
    (never hits). A workbook's text members are searched by their text (XML tags removed); a
    member or a file that is not text is listed, not searched; a module that the walk reaches
    and an agent's text are left to the string audit (``skipped``)."""
    mentions: list[dict[str, Any]] = []
    listed: list[dict[str, Any]] = []

    def scan(rel: str, text: str, member: str | None) -> None:
        for number, line in enumerate(text.split("\n"), start=1):
            seen: set[int] = set()
            for token, _, _ in _unshielded(matcher.find(line)):
                if token.line in seen:
                    continue
                seen.add(token.line)
                entry = {"file": rel, "line": number, "token": token.line, "class": token.cls}
                mentions.append({**entry, "member": member} if member else entry)

    def note(kind: str, rel: str, member: str | None = None) -> None:
        listed.append({"kind": kind, "file": rel, "line": None, "module": member})

    for rel in _fork_files(root):
        if rel in skipped:
            continue
        path = root / rel
        if rel.lower().endswith(_ZIP_SUFFIXES):
            try:
                with zipfile.ZipFile(path) as book:
                    for info in book.infolist():
                        if info.is_dir():
                            continue
                        text = _decode(book.read(info))
                        if text is None:
                            note("fork workbook member not searched (binary)", rel, info.filename)
                        elif info.filename.lower().endswith((".xml", ".rels", ".vml")):
                            scan(rel, _xml_text(text), info.filename)
                        else:
                            scan(rel, text, info.filename)
            except (OSError, zipfile.BadZipFile):
                note("fork file not searched (not a readable workbook)", rel)
            continue
        text = _decode(path.read_bytes())
        if text is None:
            note("fork file not searched (binary)", rel)
            continue
        scan(rel, text, None)
    return mentions, listed


# -- the command line ---------------------------------------------------------------------------


def _inside(path: Path, folder: Path) -> bool:
    try:
        path.resolve().relative_to(folder.resolve())
    except ValueError:
        return False
    return True


def _check_out(out: Path, root: Path, run_folder: Path | None) -> None:
    """Nothing is written into the audited tree, except under its ``runs/`` or ``logs/``
    folder or the run folder given (never into its sources)."""
    if not _inside(out, root):
        return
    for name in SOURCE_FOLDERS:
        if _inside(out, root / name):
            raise AuditError(f"the output {out} would lie in the audited tree's folder {name}")
    places = [root / "runs", root / "logs", *([run_folder] if run_folder is not None else [])]
    if not any(_inside(out, place) for place in places):
        raise AuditError(f"the output {out} would lie in the audited tree outside runs/, logs/ and the run folder")


def _write(out: Path, result: dict[str, Any]) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    temporary = out.with_name(out.name + ".tmp")
    temporary.write_text(json.dumps(result, indent=1, ensure_ascii=True) + "\n", encoding="utf-8")
    os.replace(temporary, out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python tools/paper/audit_no_cs4.py",
        description="audit_no_cs4: bench imports and the case's tokens in the chain's code and agent texts.",
    )
    parser.add_argument("--run-folder", type=Path, help=f"write <run folder>/audit/{OUTPUT_NAME}")
    parser.add_argument("--root", type=Path, help="the tree to audit (default: this script's repository)")
    parser.add_argument("--out", type=Path, help="write the result here instead")
    parser.add_argument("--tokens", type=Path, help=f"the token list (default: {TOKENS_NAME} beside this script)")
    args = parser.parse_args(argv)
    here = Path(__file__).resolve()
    root = (args.root or here.parents[2]).resolve()
    tokens: list[Token] = []
    try:
        if not root.is_dir():
            raise AuditError(f"the root {root} is not a folder")
        tokens, token_sha = read_tokens(args.tokens or here.with_name(TOKENS_NAME))
        out = args.out or (args.run_folder / "audit" / OUTPUT_NAME if args.run_folder else None)
        if out is not None:
            _check_out(out, root, args.run_folder)
        if args.run_folder is not None and not args.run_folder.is_dir():
            raise AuditError(f"the run folder {args.run_folder} is not a folder")
        result = audit(root, tokens, token_sha, args.run_folder)
        if out is not None:
            _write(out, result)
    except Exception as error:  # noqa: BLE001 - every failure is exit 2
        kind = "" if isinstance(error, AuditError) else f"{type(error).__name__}: "
        text = f"{kind}{error}"
        print(f"audit_no_cs4 refused: {Matcher(tokens).mask(text) if tokens else text}", file=sys.stderr)
        return EXIT_REFUSED
    mask = Matcher(tokens).mask  # what is printed names a token by its line, never its text
    print(
        f"audit_no_cs4 of {mask(str(root))} at {result['code_commit']}: {result['hits']} hit(s) "
        f"({len(result['import_hits'])} import, {len(result['string_hits'])} string), "
        f"{len(result['comment_mentions'])} comment mention(s), {len(result['listed'])} listed, "
        f"{len(result['allowed'])} allowed; {len(result['modules'])} module(s); token list sha256 {token_sha}"
    )
    own = sum(1 for a in result["allowed"] if a["place"] == "the audit's own name")
    print(
        f"allowed: {len(result['allowed']) - own} hash only, {own} the audit's own name; listed, not hits: "
        f"{len(result['registry_mentions'])} registry mention(s), "
        f"{len(result['fork_text_mentions'])} fork text mention(s)"
    )
    untracked = result["untracked_code_files"]
    folders = " and ".join(f"{name}/" for name in SEARCHED)
    print(
        f"untracked code files (names ending in .py under {folders}): "
        f"{'not known (git cannot say)' if untracked is None else untracked}"
    )
    for hit in result["import_hits"]:
        where = f"{hit['file']}:{hit['line']}" if hit["line"] is not None else hit["file"]
        print(
            f"import hit: {mask(where)} reaches {mask(hit['module'])} "
            f"({hit['what']}, token line {hit['token']} ({hit['class']}); {mask(hit['place'])})"
        )
    for hit in result["string_hits"]:
        print(
            f"string hit: {mask(hit['file'])}:{hit['line']}: token line {hit['token']} "
            f"({hit['class']}), {hit['place']}"
        )
    if out is not None:
        print(f"written: {mask(str(out))}")
    return EXIT_HITS if result["hits"] else EXIT_CLEAN


if __name__ == "__main__":
    sys.exit(main())
