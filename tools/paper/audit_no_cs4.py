"""The no-cs4 audit of the chain (sprint stream P-S1; STRUCTURE.md section 10; RULES.md
rules 21 and 22).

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
   (``importlib.import_module``, ``__import__``, ``runpy``) and a module or script that a
   string of code names (a child command such as ``-m sketch2sim.optim.spec_loop``); each
   is listed with file and line, and a dynamic import whose module is not written out is
   listed only. A module reached that is, or lies under, a bench path of the token list is
   an import hit; the walk stops there (its imports are not followed and its text is not
   searched: what lies behind it goes when the chain's import goes). The four parser
   modules of section 10 are listed, never hits. An entry
   point missing from the tree is listed as missing. With ``--run-folder`` every input path
   of ``run_case_command.json`` (``--image``, ``--answers``, ``--reactions``,
   ``--source-sheet``, ``--workbook``, ``--fork-from``) is listed, and one under a bench
   path is an import hit.
2. The string audit. Every token of the token list is searched in the code of every module
   reached and in every text an agent reads (``agents/instructions/*.md``,
   ``spec_loop/instructions/*.md``, ``defaults.csv``, ``step_defaults.csv``,
   ``handbook_heuristics.csv``). A token in code (a string of code included: system prompts
   and schema texts stand there) or in an agent's text is a hit. In a new file of
   STRUCTURE.md section 2 a token in a comment or a docstring is a hit too; in an older
   module it is a ``comment_mention``. The user prompts of a run are not searched.
3. Allowed: only the light gate's two protected file names (the list's ``hash-only``
   tokens). A token found inside one of them counts once, as allowed.

Output fields (STRUCTURE.md section 10): ``format``, ``code_commit`` (``+dirty`` when the
tree has changes), ``method``, ``modules``, ``import_hits``, ``string_hits`` (each:
``file``, ``line``, ``token``, ``class``, ``place``), ``comment_mentions``, ``listed``,
``allowed``, ``hits`` (a number), ``token_list_sha256``. A token is named by its line
number in the token list and its class, never by its text, in the file and in what is
printed. Exit codes: 0 no hit; 1 one hit or more; 2 refused or an error. The chain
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
from dataclasses import dataclass, field
from decimal import ROUND_HALF_EVEN, Decimal, InvalidOperation
from pathlib import Path
from typing import Any

FORMAT = "s2s-no-cs4-audit-1"
EXIT_CLEAN, EXIT_HITS, EXIT_REFUSED = 0, 1, 2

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
)
"""The new files of STRUCTURE.md section 2: a token in their comments and docstrings is a hit."""
AGENT_TEXT_GLOBS: tuple[str, ...] = (
    "sketch2sim/optim/agents/instructions/*.md",
    "sketch2sim/optim/spec_loop/instructions/*.md",
)
AGENT_TEXT_NAMES: tuple[str, ...] = ("defaults.csv", "step_defaults.csv", "handbook_heuristics.csv")
INPUT_FLAGS: tuple[str, ...] = (
    "--image",
    "--answers",
    "--reactions",
    "--source-sheet",
    "--workbook",
    "--fork-from",
)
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
    "written module, and modules or scripts named by a string of code (child commands), "
    "followed and listed; a reached module at or under a bench path token is a hit, and the "
    "walk stops there (its imports are not followed and its text is not searched: it goes "
    "when the chain's import goes); input "
    "paths of run_case_command.json checked against the same tokens. string audit: every "
    "token, by kind (name, path, hash-only and species: case-insensitive at boundaries; "
    "number: equal at the smaller count of significant digits, at least 4), in the source "
    "of every reached module and in the agents' texts; a comment or docstring hit in an older "
    "module is a comment_mention, in a new file of STRUCTURE.md section 2 a hit"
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

_NUMBER = re.compile(r"(?<![A-Za-z0-9_.])[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?")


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
    first, last = text[:1], text[-1:]
    before = r"(?<![A-Za-z0-9])" if first.isalpha() else (r"(?<![0-9])" if first.isdigit() else "")
    after = r"(?![A-Za-z0-9])" if last.isalpha() else (r"(?![0-9])" if last.isdigit() else "")
    return re.compile(before + re.escape(text.replace("\\", "/")) + after, re.IGNORECASE)


class Matcher:
    """Finds the tokens in one line of text: ``[(token, start, end)]``."""

    def __init__(self, tokens: list[Token]) -> None:
        self.tokens = tokens
        self._words = [
            (t, _word_pattern(t.text), t.text.replace("\\", "/").lower()) for t in tokens if t.kind != "number"
        ]
        self._numbers = [t for t in tokens if t.kind == "number"]

    def find(self, line: str) -> list[tuple[Token, int, int]]:
        text = line.replace("\\", "/")
        low = text.lower()
        found: list[tuple[Token, int, int]] = []
        for token, pattern, needle in self._words:
            if needle in low:  # a quick test before the pattern
                for match in pattern.finditer(text):
                    found.append((token, match.start(), match.end()))
        if self._numbers:
            for match in _NUMBER.finditer(text):
                for token in self._numbers:
                    if numbers_equal(token.text, match.group(0)):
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
        if token.folder:
            hit = target.startswith(bench) or f"/{bench}" in f"{target}/"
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


def _docstring_lines(tree: ast.Module) -> set[int]:
    lines: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            body = getattr(node, "body", [])
            if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant):
                if isinstance(body[0].value.value, str):
                    lines.update(range(body[0].lineno, (body[0].end_lineno or body[0].lineno) + 1))
    return lines


def _docstring_nodes(tree: ast.Module) -> set[int]:
    ids: set[int] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            body = getattr(node, "body", [])
            if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant):
                ids.add(id(body[0].value))
    return ids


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
                text = node.value.strip()
                if _MODULE_STRING.fullmatch(text) and walk.exists(text) and text.split(".")[0] in SEARCHED:
                    walk.listed.append({"kind": "named in a string", "file": rel, "line": node.lineno, "module": text})
                    reach_module(text, rel, node.lineno, "named in a string")
                elif _SCRIPT_STRING.fullmatch(text) and (root / text.replace("\\", "/")).is_file():
                    target = text.replace("\\", "/")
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


def _code_commit(root: Path) -> str | None:
    def git(*args: str) -> str | None:
        try:  # --no-optional-locks: the audited tree's index is not refreshed (nothing written)
            done = subprocess.run(
                ["git", "--no-optional-locks", "-C", str(root), *args],
                capture_output=True,
                text=True,
                check=False,
            )
        except OSError:
            return None
        return done.stdout.strip() if done.returncode == 0 else None

    head = git("rev-parse", "HEAD")
    if head is None:
        return None
    status = git("status", "--porcelain")
    return f"{head}+dirty" if status else head


def _input_paths(run_folder: Path) -> list[tuple[str, str]]:
    command = run_folder / "run_case_command.json"
    if not command.is_file():
        return []
    try:
        argv = json.loads(command.read_text(encoding="utf-8")).get("argv") or []
    except (OSError, ValueError, AttributeError) as error:
        raise AuditError(f"{command} cannot be read ({type(error).__name__})") from None
    out: list[tuple[str, str]] = []
    argv = [str(a) for a in argv]
    for i, arg in enumerate(argv):
        flag, sep, value = arg.partition("=")
        if flag in INPUT_FLAGS:
            if sep:
                out.append((flag, value))
            elif i + 1 < len(argv):
                out.append((flag, argv[i + 1]))
    return out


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
        if edge.target in PARSER_MODULES:
            listed.append({"kind": "parser module", "file": edge.importer, "line": edge.line, "module": edge.target})
        elif under_bench(edge.target, tokens) is not None:
            import_hits.append({"file": edge.importer, "line": edge.line, "module": edge.target, "place": edge.place})
    if run_folder is not None:
        paths = _input_paths(run_folder)
        if not (run_folder / "run_case_command.json").is_file():
            listed.append({"kind": "no run_case_command.json in the run folder", "file": None, "line": None, "module": None})
        for flag, value in paths:
            listed.append({"kind": "input path", "file": "run_case_command.json", "line": None, "module": value, "flag": flag})
            if under_bench(value, tokens) is not None:
                import_hits.append({"file": "run_case_command.json", "line": None, "module": value, "place": f"input path {flag}"})
    matcher = Matcher(tokens)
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
        doc_lines = _docstring_lines(walk.trees[rel]) if is_py and rel in walk.trees else set()
        comments = _comment_columns(source) if is_py else {}
        new = rel in NEW_FILES
        for number, line in enumerate(source.split("\n"), start=1):
            found = matcher.find(line)
            if not found:
                continue
            shields = [(s, e) for t, s, e in found if t.kind == "hash-only"]
            seen: set[int] = set()
            for token, start, end in found:
                if token.kind != "hash-only" and any(s <= start and end <= e for s, e in shields):
                    continue  # inside an allowed name: counted once, as allowed
                if token.line in seen:
                    continue
                seen.add(token.line)
                if not is_py:
                    place = "agent text"
                elif number in doc_lines:
                    place = "docstring"
                elif number in comments and start >= comments[number]:
                    place = "comment"
                else:
                    place = "code"
                entry = {"file": rel, "line": number, "token": token.line, "class": token.cls, "place": place}
                if token.kind == "hash-only":
                    allowed.append({**entry, "place": "hash only"})
                elif place in ("comment", "docstring") and not new:
                    mentions.append(entry)
                else:
                    string_hits.append(entry)
    return {
        "format": FORMAT,
        "code_commit": _code_commit(root),
        "method": METHOD,
        "modules": sorted(walk.reached),
        "import_hits": import_hits,
        "string_hits": string_hits,
        "comment_mentions": mentions,
        "listed": listed,
        "allowed": allowed,
        "hits": len(import_hits) + len(string_hits),
        "token_list_sha256": token_sha,
    }


# -- the command line ---------------------------------------------------------------------------


def _inside(path: Path, folder: Path) -> bool:
    try:
        path.resolve().relative_to(folder.resolve())
    except ValueError:
        return False
    return True


def _check_out(out: Path, root: Path) -> None:
    """Nothing is written into the audited tree's sources."""
    for name in SOURCE_FOLDERS:
        if _inside(out, root / name):
            raise AuditError(f"the output {out} would lie in the audited tree's folder {name}")


def _write(out: Path, result: dict[str, Any]) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    temporary = out.with_name(out.name + ".tmp")
    temporary.write_text(json.dumps(result, indent=1, ensure_ascii=True) + "\n", encoding="utf-8")
    os.replace(temporary, out)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python tools/paper/audit_no_cs4.py",
        description="The no-cs4 audit: bench imports and cs4 tokens in the chain's code and agent texts.",
    )
    parser.add_argument("--run-folder", type=Path, help="write <run folder>/audit/no_cs4_audit.json")
    parser.add_argument("--root", type=Path, help="the tree to audit (default: this script's repository)")
    parser.add_argument("--out", type=Path, help="write the result here instead")
    parser.add_argument("--tokens", type=Path, help="the token list (default: no_cs4_tokens.txt beside this script)")
    args = parser.parse_args(argv)
    here = Path(__file__).resolve()
    root = (args.root or here.parents[2]).resolve()
    tokens: list[Token] = []
    try:
        if not root.is_dir():
            raise AuditError(f"the root {root} is not a folder")
        tokens, token_sha = read_tokens(args.tokens or here.with_name("no_cs4_tokens.txt"))
        out = args.out or (args.run_folder / "audit" / "no_cs4_audit.json" if args.run_folder else None)
        if out is not None:
            _check_out(out, root)
        if args.run_folder is not None and not args.run_folder.is_dir():
            raise AuditError(f"the run folder {args.run_folder} is not a folder")
        result = audit(root, tokens, token_sha, args.run_folder)
        if out is not None:
            _write(out, result)
    except Exception as error:  # noqa: BLE001 - every failure is exit 2
        kind = "" if isinstance(error, AuditError) else f"{type(error).__name__}: "
        text = f"{kind}{error}"
        print(f"no-cs4 audit refused: {Matcher(tokens).mask(text) if tokens else text}", file=sys.stderr)
        return EXIT_REFUSED
    mask = Matcher(tokens).mask  # what is printed names a token by its line, never its text
    print(
        f"no-cs4 audit of {mask(str(root))} at {result['code_commit']}: {result['hits']} hit(s) "
        f"({len(result['import_hits'])} import, {len(result['string_hits'])} string), "
        f"{len(result['comment_mentions'])} comment mention(s), {len(result['listed'])} listed, "
        f"{len(result['allowed'])} allowed; {len(result['modules'])} module(s); token list sha256 {token_sha}"
    )
    for hit in result["import_hits"]:
        where = f"{hit['file']}:{hit['line']}" if hit["line"] is not None else hit["file"]
        bench = under_bench(hit["module"], tokens)
        print(
            f"import hit: {mask(where)} reaches {mask(hit['module'])} "
            f"(bench path, token line {bench.line if bench else '?'}; {hit['place']})"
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
