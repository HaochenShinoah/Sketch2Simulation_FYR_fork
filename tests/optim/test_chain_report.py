"""A-S1's chain module ``sketch2sim/optim/chain_report.py`` (amendment 28, 28.2, item 2, parts
(i) and (ii); amendment 29, 29.7, items 3 and 5 (a): way (a), the copies). It holds F1's part
of ``pareto_run.finish_nominal_search`` with the 18 names that part reaches, and A-S1's chain
report with the 40 names of ``nominal_report.py`` that it reaches, each a copy line for line,
so that the launcher imports neither of the two modules of F2's bench report.

- Each copied name equals its original by ``ast`` and by its text. These tests read the three
  files by their paths and import none of them (29.7, item 3).
- The module holds the copies and their imports only; every name that a copy uses is a copy,
  an import or a builtin that its original's module does not bind at its top; it imports
  neither module of the bench report.
- Every name that the copies import is the very object that the original's module uses.
- Both copies of F1, then both copies of the chain report, run on one stand-in search (a base
  made by the chain, on the fake backend) and write the same files, byte for byte (28.2,
  item 2).

No HYSYS, no model call.
"""

from __future__ import annotations

import ast
import builtins
import copy
import dataclasses
import json
import shutil
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OPTIM = ROOT / "sketch2sim" / "optim"
CHAIN = OPTIM / "chain_report.py"
SOURCES = {"pareto_run": OPTIM / "pareto_run.py", "nominal_report": OPTIM / "nominal_report.py"}
BENCH_REPORT = frozenset(SOURCES)
"""The two modules of F2's bench report, which the chain module never imports."""

F1_NAMES = (
    "_SHA", "_FINISHED", "StoredRunError", "NominalOutcome", "_pin", "_digest",
    "_selected_snapshot", "_unique_fields", "_EDIT_MEMBERS", "_edit_fields", "_json_equal",
    "_check_repair_guards", "_audit_edit", "_edit_records", "_edit_bindings", "_edits",
    "_report_inputs", "BENCH_REPORT_LEFT_OUT", "finish_nominal_search",
)
"""Copied from ``pareto_run.py``, in its order: F1's part of ``finish_nominal_search`` and the
18 names that this part reaches (A-S1's note, section "Proposal 2's list", point 3)."""
REPORT_NAMES = (
    "LABELS", "PLOT", "ReportError", "ReportFiles", "_mapping", "_plain", "_num", "_number",
    "_show", "_cell", "_table", "_section", "_kv", "_relation", "design_diagnostics",
    "_hv_history", "_design_section", "_front_state", "_front_section", "_constraint_diagnostic",
    "_estimator_section", "_calibration_section", "_engineering_section",
    "_verification_section", "_flags_section", "_safe_script_data", "_CHART_STYLE",
    "_FALLBACK_SCRIPT", "_plots", "_ordinary", "_VIEWS", "_GENERATION", "_OUTPUTS", "_PENDING",
    "_digest_file", "_hash_or_none", "_retire", "_rollback", "_publish", "_source_records",
    "CHAIN_LEFT_OUT", "chain_basis_section", "_removals_section", "write_chain_report",
)
"""Copied from ``nominal_report.py``, in its order: the 40 names that the chain report reaches,
then the chain report's four names (A-S1's note, section "Proposal 2's list", points 1 and 2)."""
F1_ROOT = "finish_nominal_search"
"""Copied up to its statement ``if not bench_report:``, the return of F1 alone: F2's part of
the original, which writes the bench report, is not copied."""


# -- reading the files with ast --------------------------------------------------------------


def _definitions(path: Path) -> tuple[list[str], dict[str, tuple[list[ast.stmt], int, int]]]:
    """The file's lines, and each top-level name with its nodes (a constant with the string
    that follows it), its first line (decorators included) and its last line."""
    text = path.read_text(encoding="utf-8")
    body = ast.parse(text).body
    out: dict[str, tuple[list[ast.stmt], int, int]] = {}
    for i, node in enumerate(body):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            first = min([node.lineno, *(d.lineno for d in node.decorator_list)])
            out[node.name] = ([node], first, node.end_lineno)
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            nodes: list[ast.stmt] = [node]
            following = body[i + 1] if i + 1 < len(body) else None
            if (
                isinstance(following, ast.Expr)
                and isinstance(following.value, ast.Constant)
                and isinstance(following.value.value, str)
            ):
                nodes.append(following)
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                for name in ast.walk(target):
                    if isinstance(name, ast.Name):
                        out[name.id] = (nodes, node.lineno, nodes[-1].end_lineno)
    return text.splitlines(), out


def _f1_part(function: ast.FunctionDef) -> tuple[ast.FunctionDef, int]:
    """``finish_nominal_search`` cut after its statement ``if not bench_report:`` (inside the
    function's last ``with``), and that statement's last line."""
    part = copy.deepcopy(function)
    block = part.body[-1]
    assert isinstance(block, ast.With), ast.dump(block)[:120]
    [at] = [
        i for i, s in enumerate(block.body)
        if isinstance(s, ast.If) and ast.unparse(s.test) == "not bench_report"
    ]
    assert at < len(block.body) - 1, "the original holds no F2 part after F1's return"
    block.body = block.body[: at + 1]
    return part, block.body[at].end_lineno


def _dump(nodes: list[ast.stmt]) -> list[str]:
    return [ast.dump(node, include_attributes=False) for node in nodes]


def _bound(node: ast.AST) -> set[str]:
    """The names bound inside a function or class: parameters, assignments, loop and
    comprehension targets, handlers, imports and inner definitions."""
    out: set[str] = set()
    for n in ast.walk(node):
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            a = n.args
            out.update(x.arg for x in (*a.posonlyargs, *a.args, *a.kwonlyargs, a.vararg, a.kwarg) if x)
            if n is not node and not isinstance(n, ast.Lambda):
                out.add(n.name)
        elif isinstance(n, ast.ClassDef) and n is not node:
            out.add(n.name)
        elif isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)):
            out.add(n.id)
        elif isinstance(n, ast.ExceptHandler) and n.name:
            out.add(n.name)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            out.update((a.asname or a.name).split(".")[0] for a in n.names)
    return out


def _free(nodes: list[ast.stmt]) -> set[str]:
    """The names that the nodes load and do not bind, annotations included."""
    used: set[str] = set()
    for node in nodes:
        local = _bound(node) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) else set()
        used.update(
            n.id for n in ast.walk(node)
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id not in local
        )
    return used


def _top_imports(path: Path) -> set[str]:
    """The names that the file's top-level imports bind."""
    out: set[str] = set()
    for node in ast.parse(path.read_text(encoding="utf-8")).body:
        if isinstance(node, (ast.Import, ast.ImportFrom)) and getattr(node, "module", None) != "__future__":
            out.update((a.asname or a.name).split(".")[0] for a in node.names)
    return out


def _top_bound(path: Path) -> set[str]:
    """The names that a module binds at its top: imports, definitions and assignments, also
    inside an ``if``, a ``try``, a ``with`` or a loop there, but not inside a function, a
    class or a comprehension; and the names that a ``global`` statement declares."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    out = {name for node in ast.walk(tree) if isinstance(node, ast.Global) for name in node.names}
    pending: list[ast.AST] = list(tree.body)
    while pending:
        node = pending.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out.add(node.name)  # its body is a scope of its own
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            out.update((a.asname or a.name).split(".")[0] for a in node.names)
        elif not isinstance(node, (ast.Lambda, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
                out.add(node.id)
            elif isinstance(node, ast.ExceptHandler) and node.name:
                out.add(node.name)
            pending.extend(ast.iter_child_nodes(node))
    return out


def _unknown_uses(chain: Path, sources: dict[Path, tuple[str, ...]]) -> dict[str, list[str]]:
    """Each copy in ``chain`` that uses a name that is not a copy, not a name the chain module
    imports and not a builtin, with those names. ``sources``: each original module's path,
    with the names copied from it. A builtin's name counts as the builtin only where the
    copy's original module does not bind it at its top (A-S3's review of proposal 2, nit 2):
    there it is that module's object, which the copy must import."""
    _lines, copies = _definitions(chain)
    imported = _top_imports(chain)
    out: dict[str, list[str]] = {}
    for path, names in sources.items():
        builtin = set(dir(builtins)) - _top_bound(path)
        for name in names:
            unknown = _free(copies[name][0]) - set(copies) - imported - builtin
            if unknown:
                out[name] = sorted(unknown)
    return out


# -- the copies ------------------------------------------------------------------------------


def test_each_copy_equals_its_original_by_ast_and_by_its_text():
    """29.7, item 3: every copied name stands in the chain module as in its original, by its
    ``ast`` and line for line; ``finish_nominal_search`` up to its return for
    ``bench_report=False``. Read by path, imported by none. Failing first: the module did not
    exist."""
    lines, chain = _definitions(CHAIN)
    for source, names in (("pareto_run", F1_NAMES), ("nominal_report", REPORT_NAMES)):
        source_lines, original = _definitions(SOURCES[source])
        for name in names:
            nodes, first, last = original[name]
            if name == F1_ROOT:
                part, last = _f1_part(nodes[0])
                nodes = [part]
            copied, copy_first, copy_last = chain[name]
            assert _dump(copied) == _dump(nodes), f"{source}.{name}: the copy's ast differs"
            assert lines[copy_first - 1 : copy_last] == source_lines[first - 1 : last], (
                f"{source}.{name}: the copy's text differs"
            )


def test_the_chain_module_holds_the_copies_and_their_imports_only():
    """The chain module's top level is its docstring, its imports and the copied names (a
    constant with its string); every name a copy uses is a copy, a name the module imports
    or a builtin that its original's module does not bind at its top; and no import in the
    file, at its top, inside a function or by a written name, reaches ``nominal_report`` or
    ``pareto_run``. Failing first: no module."""
    tree = ast.parse(CHAIN.read_text(encoding="utf-8"))
    _lines, chain = _definitions(CHAIN)
    copied = set(F1_NAMES) | set(REPORT_NAMES)
    assert set(chain) == copied and len(copied) == len(F1_NAMES) + len(REPORT_NAMES) == 63
    held = {(type(node), node.lineno) for nodes, _first, _last in chain.values() for node in nodes}
    for i, node in enumerate(tree.body):
        if i == 0:
            assert isinstance(node, ast.Expr) and isinstance(node.value.value, str)  # the docstring
        elif not isinstance(node, (ast.Import, ast.ImportFrom)):
            assert (type(node), node.lineno) in held, f"line {node.lineno}: not a copy, an import or the docstring"
    assert _unknown_uses(CHAIN, {SOURCES["pareto_run"]: F1_NAMES, SOURCES["nominal_report"]: REPORT_NAMES}) == {}
    reached = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules = [a.name for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            modules = [node.module or "", *(a.name for a in node.names)]
        elif isinstance(node, ast.Call) and (
            getattr(node.func, "id", None) == "__import__" or getattr(node.func, "attr", None) == "import_module"
        ):
            modules = [a.value for a in node.args if isinstance(a, ast.Constant) and isinstance(a.value, str)]
        else:
            continue
        reached += [(node.lineno, m) for m in modules if BENCH_REPORT & set(m.split("."))]
    assert reached == []


def test_a_builtin_name_bound_at_the_top_of_an_original_is_not_a_builtin_for_its_copy(tmp_path):
    """A-S3's review of proposal 2, nit 2: a name that an original's module binds at its top
    (an import, a definition or an assignment, also inside an ``if`` or a ``try`` there) is
    that module's object, even where a builtin has the same name, so a copy that uses it is
    held to import it (the next test then holds the import to the original's object). A name
    bound inside a function stays local to it. Failing first: every builtin name was
    subtracted, so a copy that used ``pow`` without the original's ``from math import pow``
    passed."""
    functions = (
        "def square(x):\n    return pow(x, 2)\n\n\n"
        "def shown(x):\n    return repr(abs(x))\n\n\n"
        "def largest(x):\n    max = 1\n    return max + len(x)\n\n\n"
        "def biggest(x):\n    return max(x)\n"
    )
    original, chain = tmp_path / "original.py", tmp_path / "chain.py"
    imports = "from math import pow\n\ntry:\n    from json import dumps as repr\nexcept ImportError:\n    pass\n"
    original.write_text(imports + "\n\n" + functions, encoding="utf-8")
    copied = {original: ("square", "shown", "largest", "biggest")}
    chain.write_text('"""A chain module."""\n\n\n' + functions, encoding="utf-8")
    assert _unknown_uses(chain, copied) == {"square": ["pow"], "shown": ["repr"]}
    imports = "from json import dumps as repr\nfrom math import pow\n"
    chain.write_text('"""A chain module."""\n\n' + imports + "\n\n" + functions, encoding="utf-8")
    assert _unknown_uses(chain, copied) == {}  # imported: the next test holds them to the original's


def test_each_name_the_copies_import_is_the_object_their_originals_use():
    """A copy behaves as its original only where the names it imports are the same objects
    (E1's ledger, F1's verification and delivery, the run folder's records ...): each name
    the chain module imports for a copy is the very object of that copy's source module.
    Failing first: no module."""
    from sketch2sim.optim import chain_report, nominal_report, pareto_run

    modules = {"pareto_run": pareto_run, "nominal_report": nominal_report}
    _lines, chain = _definitions(CHAIN)
    imported = _top_imports(CHAIN)
    checked = set()
    for source, names in (("pareto_run", F1_NAMES), ("nominal_report", REPORT_NAMES)):
        for name in names:
            for used in sorted(_free(chain[name][0]) & imported):
                assert getattr(chain_report, used) is getattr(modules[source], used), (
                    f"{name} uses {used}, which is not {source}'s"
                )
                checked.add(used)
    assert checked == imported, sorted(imported - checked)  # and no import is left unused


def _files(root: Path) -> dict[str, bytes]:
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def test_both_copies_of_f1_and_of_the_chain_report_write_the_same_files(tmp_path, monkeypatch):
    """28.2, item 2: one stand-in search on a base made by the chain (F1 left out of the
    launcher's run), copied twice; on one copy ``pareto_run``'s F1 and ``nominal_report``'s
    chain report, on the other the chain module's, both with ``bench_report=False``. Every
    file that F1 and the report write, and every file they change, is the same in both
    copies, byte for byte: no field differs, as these files hold no time and no absolute
    path. On the stand-in F1 verifies no point ("insufficient_calibration"), so F1 runs its
    zero-solve path: its verification, the front's delivery (``pareto_front.json``) and
    its notes; the cold verification's evaluator passes only through names that the test
    above holds to the same objects. Failing first: the launcher had no
    ``finish_chain_search``, and there was no chain module."""
    from sketch2sim.optim import chain_report, nominal_report, pareto_run
    from sketch2sim.optim import plain_base as pb
    from sketch2sim.optim.run_folder import RunFolder

    from . import a_s1_helpers as h
    from .test_run_search import Case

    rs = h.launcher()
    seen: dict = {}

    def no_f1(search_dir, *, run_id, evaluator=None, bench_report=True):
        seen.update(search_dir=Path(search_dir), run_id=run_id, bench_report=bench_report)
        return types.SimpleNamespace(
            report="F1 left out", delivery=None, finished=True, source_notes=[],
            verification=types.SimpleNamespace(status="F1 left out", front=[]),
        )

    monkeypatch.setattr(rs, "finish_chain_search", no_f1)  # the search alone: F1 runs below
    case = Case(tmp_path / "case", budget=12)
    case.base = h.write_base(tmp_path / "case", "chain_base", stage="spec_loop")
    assert case.run(arm="engine") == 0, case.output
    assert seen["bench_report"] is False
    run_folder = seen["search_dir"].parents[1]
    before = _files(run_folder)
    basis = rs.chain_basis(pb.check_folder(case.base))
    sides = {}
    for side, f1, report in (("bench", pareto_run, nominal_report), ("chain", chain_report, chain_report)):
        folder = tmp_path / side / "runs" / run_folder.name
        shutil.copytree(run_folder, folder)
        search = folder / "search" / seen["search_dir"].name
        outcome = f1.finish_nominal_search(search, run_id=seen["run_id"], bench_report=False)
        manifest = json.loads((folder / "run_manifest.json").read_text(encoding="utf-8"))
        [invocation] = [i for i in manifest["invocations"] if i["run_id"] == seen["run_id"]]
        settings = RunFolder(folder.parent, folder.name).read_state(invocation["settings_sha256"])
        files = report.write_chain_report(
            search, outcome.verification, outcome.delivery, settings=settings,
            variables=json.loads((search / "variables.json").read_text(encoding="utf-8")),
            basis=basis,
        )
        after = _files(folder)
        assert set(before) <= set(after)  # neither removes a file of the search
        written = {k: v for k, v in after.items() if before.get(k) != v}
        sides[side] = (written, outcome, files, search)
    (bench_written, bench, bench_files, bench_search), (chain_written, chain, chain_files, chain_search) = (
        sides["bench"], sides["chain"],
    )
    assert chain_written == bench_written
    names = {Path(k).name for k in chain_written}
    assert {"pareto_front.json", "report.md", "basis_sheet.md", "hv_history.csv", "fronts.html"} <= names, names
    assert type(bench).__module__ == "sketch2sim.optim.pareto_run"
    assert type(chain).__module__ == "sketch2sim.optim.chain_report"
    for outcome in (bench, chain):
        assert outcome.delivery is not None and outcome.report is None
    assert (chain.invocation_id, chain.verification.status, len(chain.verification.front), chain.finished) == (
        bench.invocation_id, bench.verification.status, len(bench.verification.front), bench.finished,
    )
    assert tuple(chain.source_notes) == tuple(bench.source_notes)
    assert chain.source_notes[-1] == chain_report.BENCH_REPORT_LEFT_OUT == pareto_run.BENCH_REPORT_LEFT_OUT
    assert type(chain_files).__module__ == "sketch2sim.optim.chain_report"

    def relative(files, search):
        return {k: v.relative_to(search) if isinstance(v, Path) else v for k, v in dataclasses.asdict(files).items()}

    assert relative(chain_files, chain_search) == relative(bench_files, bench_search)
