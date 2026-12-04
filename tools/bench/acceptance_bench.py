"""The bench script of the acceptance checker's bench test (ACCEPTANCE.md, section 6,
points 2 and 3; brief A-S1, intake, task 2, point 5).

A bench file (STRUCTURE.md, section 10): the chain never imports or runs it. It names no
case: every path is an argument, and every object it edits is chosen by a fixed rule from
the bench base folder's own records.

``python tools/bench/acceptance_bench.py copies --base DIR --out DIR --marker FILE
--deadline-min M [--edit-s S] [--protected FILE ...] [--fork-root DIR]``

copies the base folder's ``base.hsc`` to ``OUT/copy.hsc`` (the unbroken copy of point 1)
and makes three broken copies, each from a fresh copy of ``base.hsc`` in ``OUT/work/``, in
a HYSYS session of its own under the light gate. ``base.hsc`` itself is never opened, and
the protected oracle files are only hashed, by the light gate.

(a) ``a_recycle_ignored.hsc``: one Recycle set to ignored; the checker must fail it on B2.
    The Recycle: the first, by HYSYS name, of the D0 record's ``recycles``.
(b) ``b_purity_spec_off.hsc``: the column's purity specification switched off and another
    specification switched on in its place; B4. The purity specification: the one
    specification of type ``clmcompfracspec`` that the D0 record's ``columns`` lists on the
    claim's product component (at the claim's product stream, or at no named draw), as the
    checker finds it. The other: the first of the column's other specifications in the D0
    record, then of its live ``Specifications.Names`` sorted, that is not active.
(c) ``c_unit_deleted.hsc``: one unit operation deleted; B3. The unit: one at the edge of
    the flowsheet, so that the rest of the case still solves: the first, by unit id, of the
    D0 record's handle table whose entry is one HYSYS object, which is neither a column nor
    a Recycle, none of whose products in the D0 record's ``structure_operations`` is a feed
    of any operation, and none of whose energy streams another operation names; a unit
    that does not make the claim's product stream goes before one that does. B5 repeats B1
    to B4 after the reopen, so it fails beside B3; a unit that makes the product stream also
    leaves that stream without a flow (B4). The choice records the lines expected to fail:
    a prediction, not a pass rule (ACCEPTANCE.md, section 6, point 2, asks for B3).

Each edit runs under the session's deadline: the edit with the solver held, the release,
the wait until ``Solver.IsSolving`` reads False, the edit read back, then ``SaveAs`` with
the solver free and ``Close``. ``OUT/bench_copies.json`` records the code that ran, each
edit (object, member, values before and after, the rule) and the SHA-256 of ``base.hsc``,
of the copy, of each fresh copy before its edit and after the save, and of each saved
copy. Each registry member it uses is in ``EDIT_MEMBERS`` and verified in
``sketch2sim/optim/hysys/hysys_com_facts.json`` (its test checks it).

``python tools/bench/acceptance_bench.py layout --base DIR --copies DIR --fork-files DIR
--into DIR``

lays out one bench run folder per case (``copy``, ``a``, ``b``, ``c``) in the form that
the checker reads with ``--bench``: ``loop/<run_id>/built.hsc`` (the case), its
``loop_result.json`` (``solved`` true, ``bench`` true) and ``export/gate_inputs.json``
(the base folder's claim), ``d0/<run_id>/d0_record.json`` (the base folder's D0 record),
``fork/logs/step7_unit_view.json`` and ``step9_topology.json`` (the stored fork files).
No write log and no basis block: the checker then writes ``inputs_check`` ``"bench"``,
which never passes ``record_check``. It refuses when the unit that copy (c) deleted is not a
unit of the fork record's unit view (B3 checks only those). ``INTO/layout.json`` records
each file's source and SHA-256. No HYSYS.
"""

from __future__ import annotations

import argparse
import json
import shutil
import sys
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_ROOT = Path(__file__).resolve().parents[2]
if str(_ROOT) not in sys.path:  # run by its path: this tree's code, not an installed one
    sys.path.insert(0, str(_ROOT))

from sketch2sim.optim import acceptance as acc  # noqa: E402

FORMAT = "a-s1-acceptance-bench-1"
LAYOUT_FORMAT = "a-s1-acceptance-bench-layout-1"
RECORD = "bench_copies.json"
LAYOUT = "layout.json"
COPY = "copy.hsc"
BROKEN: tuple[tuple[str, str, str], ...] = (
    ("a", "B2", "a_recycle_ignored.hsc"),
    ("b", "B4", "b_purity_spec_off.hsc"),
    ("c", "B3", "c_unit_deleted.hsc"),
)
"""Each broken copy: its key, the line of ACCEPTANCE.md on which the checker must fail
it, and its file name."""
CASES: tuple[tuple[str, str], ...] = (("copy", COPY), *((key, name) for key, _, name in BROKEN))
FORK_FILES = ("step7_unit_view.json", "step9_topology.json")
EDIT_MEMBERS: tuple[tuple[str, str, str], ...] = (
    ("application", "SimulationCases.Open", "call"),
    ("simulation_case", "Flowsheet", "get"),
    ("simulation_case", "Solver", "get"),
    ("solver", "CanSolve", "put"),
    ("solver", "IsSolving", "get"),
    ("flowsheet", "Operations.Item", "get"),
    ("flowsheet", "Operations.Remove", "call"),
    ("recycle", "IsIgnored", "get"),
    ("recycle", "IsIgnored", "put"),
    ("column", "ColumnFlowsheet", "get"),
    ("column_flowsheet", "Specifications", "get"),
    ("column_flowsheet", "Specifications.Item", "get"),
    ("column_flowsheet", "Specifications.Names", "get"),
    ("column_flowsheet", "ActiveSpecifications.Names", "get"),
    ("column_specification", "IsActive", "put"),
    ("simulation_case", "SaveAs", "call"),
    ("simulation_case", "Close", "call"),
)
"""The (object kind, member, access) of every COM step of the edits, as the registry lists
them. The operations of (c) are read back with D0's own reader,
``completion_exec.read_case``, as the checker reads them."""
IDLE_POLL_S = 0.25

EXIT_DONE = 0
EXIT_REFUSED = acc.EXIT_REFUSED
EXIT_PROTECTED = acc.EXIT_PROTECTED
EXIT_ERROR = acc.EXIT_ERROR
EXIT_LEFT_BEHIND = acc.EXIT_LEFT_BEHIND
EXIT_START = acc.EXIT_START
EXIT_SESSION = acc.EXIT_SESSION
EXIT_DEADLINE = acc.EXIT_DEADLINE

_sleep: Callable[[float], None] = time.sleep
_clock: Callable[[], float] = time.monotonic


class BenchError(Exception):
    """A refusal or a failed edit, with the reason."""


@dataclass(frozen=True)
class Choice:
    """One object to edit, chosen by its rule from the base folder's records."""

    key: str
    line: str
    file: str
    object_kind: str
    hysys_name: str
    rule: str
    detail: dict[str, Any] = field(default_factory=dict)


def _json(path: Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# -- the choices, from the bench base folder's own records (no HYSYS) ------------------------


def choose(d0_record: Mapping[str, Any], claim: Mapping[str, Any]) -> dict[str, Choice]:
    """The three objects to edit, by the rules of the module's docstring; BenchError names
    every rule that finds nothing."""
    problems: list[str] = []
    out: dict[str, Choice] = {}
    recycles = sorted(
        str(r["hysys_name"])
        for r in (d0_record.get("recycles") or {}).values()
        if isinstance(r, Mapping) and r.get("hysys_name")
    )
    if recycles:
        out["a"] = Choice(
            "a", "B2", BROKEN[0][2], "recycle", recycles[0],
            "the first Recycle of the D0 record's recycles, by HYSYS name",
        )
    else:
        problems.append("(a): the D0 record lists no Recycle")
    columns = {
        str(uid): c for uid, c in (d0_record.get("columns") or {}).items() if isinstance(c, Mapping)
    }
    product = claim.get("product") or {}
    component = product.get("component")
    if len(columns) != 1:
        problems.append(f"(b): the D0 record lists {len(columns)} columns, not one")
    else:
        [(uid, column)] = columns.items()
        specs = [s for s in column.get("specs") or () if isinstance(s, Mapping)]
        purity = [
            str(s.get("name"))
            for s in specs
            if s.get("type") == acc.PURITY_SPEC_TYPE and component in (s.get("component") or ())
        ]
        if len(purity) != 1 or not column.get("hysys_name"):
            problems.append(
                f"(b): {len(purity)} purity specifications of type {acc.PURITY_SPEC_TYPE} on the "
                f"claim's product component in the D0 record's column {uid}, not one"
            )
        else:
            others = [str(s.get("name")) for s in specs if s.get("name") and str(s.get("name")) != purity[0]]
            out["b"] = Choice(
                "b", "B4", BROKEN[1][2], "column", str(column["hysys_name"]),
                "the column's one purity specification of the D0 record (type "
                f"{acc.PURITY_SPEC_TYPE}, on the claim's product component), switched off; the "
                "first inactive one of its other specifications in the D0 record, then of its "
                "live Specifications.Names sorted, switched on",
                {"column_unit_id": uid, "purity_spec": purity[0], "record_specs": others},
            )
    recycle_names = set(recycles)
    units = {str(uid): u for uid, u in ((d0_record.get("handle_table") or {}).get("units") or {}).items()}
    operations = {
        str(name): op
        for name, op in (d0_record.get("structure_operations") or {}).items()
        if isinstance(op, Mapping)
    }
    fed = {str(s) for op in operations.values() for s in op.get("feeds") or ()}
    energy_users: dict[str, set[str]] = {}
    for name, op in operations.items():
        for stream in op.get("energy") or ():
            energy_users.setdefault(str(stream), set()).add(name)

    def outlets(unit: Mapping[str, Any]) -> list[str]:
        return [str(s) for s in (operations.get(str(unit.get("hysys_name"))) or {}).get("products") or ()]

    def shares_energy(unit: Mapping[str, Any]) -> bool:
        """An energy stream that another operation also names links the unit to it (heat
        integration): such a unit is not at the edge (review of a25bf52, nit 3)."""
        own = str(unit.get("hysys_name"))
        return any(
            energy_users.get(str(e), set()) - {own}
            for e in (operations.get(own) or {}).get("energy") or ()
        )

    single = sorted(
        uid
        for uid, unit in units.items()
        if isinstance(unit, Mapping)
        and unit.get("hysys_name")
        and "objects" not in unit
        and uid not in columns
        and str(unit.get("hysys_name")) not in recycle_names
        and str(unit.get("type") or "").lower() != acc.RECYCLE_TYPE
    )
    edge = [
        uid
        for uid in single
        if outlets(units[uid])
        and not fed.intersection(outlets(units[uid]))
        and not shares_energy(units[uid])
    ]
    apart = [uid for uid in edge if product.get("stream") not in outlets(units[uid])]
    if edge:
        uid = (apart or edge)[0]
        unit = units[uid]
        out["c"] = Choice(
            "c", "B3", BROKEN[2][2], "operation", str(unit["hysys_name"]),
            "the first unit at the edge of the flowsheet, by unit id, of the D0 record's handle "
            "table: one HYSYS object, neither a column nor a Recycle, none of whose products "
            "(the D0 record's structure_operations) is a feed of any operation, and none of "
            "whose energy streams another operation names; one that does not make the claim's "
            "product stream before one that does",
            {
                "unit_id": uid,
                "type": unit.get("type"),
                "products": outlets(unit),
                # B5 repeats B1 to B4 after the reopen; a unit that makes the product stream
                # leaves that stream without a flow, so B4 fails beside B3
                "expected_failing_lines": ["B3", "B5"] if apart else ["B3", "B4", "B5"],
            },
        )
    else:
        problems.append(
            "(c): the D0 record's handle table has no unit at the edge of the flowsheet (one "
            "HYSYS object, neither a column nor a Recycle, none of whose products in "
            "structure_operations is a feed of any operation, no energy stream shared)"
        )
    if problems:
        raise BenchError("; ".join(problems))
    return out


# -- the edits, on a fresh copy open in the session ------------------------------------------


def _names(collection: Any) -> list[str]:
    return [str(n) for n in (collection.Names or ())]


def wait_idle(case: Any, seconds: float) -> None:
    """Wait until ``Solver.IsSolving`` reads False; the caller's deadline bounds the wait,
    and so does this clock over the same seconds, should the deadline's kill fail."""
    solver = case.Solver
    end = _clock() + seconds
    while bool(solver.IsSolving):
        if _clock() >= end:
            raise BenchError(f"Solver.IsSolving still reads True {seconds} s after the release")
        _sleep(IDLE_POLL_S)


def operation_types(session: Any) -> dict[str, str]:
    """The operations of the open case with their type names, by D0's own reader."""
    from sketch2sim.optim import completion_exec

    return {name: op.type for name, op in completion_exec.read_case(session).operations.items()}


def edit_recycle(session: Any, choice: Choice, *, idle_s: float, **_: Any) -> dict[str, Any]:
    operations = session.case.Flowsheet.Operations
    before = bool(operations.Item(choice.hysys_name).IsIgnored)
    with session.holding():
        operations.Item(choice.hysys_name).IsIgnored = True
    wait_idle(session.case, idle_s)
    after = bool(session.case.Flowsheet.Operations.Item(choice.hysys_name).IsIgnored)
    if after is not True:
        raise BenchError(f"(a): {choice.hysys_name} does not read IsIgnored True after the edit")
    return {"member": "IsIgnored", "before": before, "after": after}


def edit_purity_spec(session: Any, choice: Choice, *, idle_s: float, **_: Any) -> dict[str, Any]:
    column = session.case.Flowsheet.Operations.Item(choice.hysys_name)
    flowsheet = column.ColumnFlowsheet
    specs = flowsheet.Specifications
    names = _names(specs)
    active_before = [str(n) for n in (flowsheet.ActiveSpecifications.Names or ())]
    purity = choice.detail["purity_spec"]
    if purity not in active_before:
        raise BenchError(f"(b): the purity specification {purity!r} is not active in the copy")
    other = next(
        (
            n
            for n in [*choice.detail.get("record_specs", ()), *sorted(names)]
            if n != purity and n in names and n not in active_before
        ),
        None,
    )
    if other is None:
        raise BenchError(f"(b): the column {choice.hysys_name} has no inactive specification to switch on")
    with session.holding():
        specs.Item(purity).IsActive = False
        specs.Item(other).IsActive = True
    wait_idle(session.case, idle_s)
    column = session.case.Flowsheet.Operations.Item(choice.hysys_name)
    active_after = [str(n) for n in (column.ColumnFlowsheet.ActiveSpecifications.Names or ())]
    if purity in active_after or other not in active_after:
        raise BenchError(
            f"(b): after the edit the active specifications are {active_after}: {purity!r} "
            f"must be off and {other!r} on"
        )
    return {
        "member": "IsActive",
        "switched_off": purity,
        "switched_on": other,
        "active_before": active_before,
        "active_after": active_after,
    }


def edit_unit(
    session: Any,
    choice: Choice,
    *,
    idle_s: float,
    read_operations: Callable[[Any], dict[str, str]] = operation_types,
) -> dict[str, Any]:
    before = read_operations(session)
    if choice.hysys_name not in before:
        raise BenchError(f"(c): the copy has no operation {choice.hysys_name!r}")
    with session.holding():
        session.case.Flowsheet.Operations.Remove(choice.hysys_name)
    wait_idle(session.case, idle_s)
    after = read_operations(session)
    if choice.hysys_name in after:
        raise BenchError(f"(c): {choice.hysys_name!r} is still an operation after Operations.Remove")
    return {
        "member": "Operations.Remove",
        "removed": choice.hysys_name,
        "type": before[choice.hysys_name],
        "operations_before": len(before),
        "operations_after": len(after),
    }


EDITS: dict[str, Callable[..., dict[str, Any]]] = {
    "a": edit_recycle,
    "b": edit_purity_spec,
    "c": edit_unit,
}


def _copy(source: Path, target: Path) -> str:
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)
    digest = acc.sha256_file(target)
    if digest != acc.sha256_file(source):
        raise BenchError(f"the copy {target} differs from {source}")
    return str(digest)


def make_copies(
    base_folder: Path,
    out: Path,
    session: Any,
    *,
    edit_s: float,
    record: dict[str, Any],
    read_operations: Callable[[Any], dict[str, str]] = operation_types,
    echo: Callable[[str], Any] = print,
    deadline_at: float | None = None,
) -> dict[str, Any]:
    """The copy and the three broken copies, written into ``record`` as they are made, so
    that a failed edit leaves the record of everything before it (the caller writes it)."""
    base = base_folder / "base.hsc"
    choices = choose(_json(base_folder / "d0_record.json"), _json(base_folder / "gate_inputs.json"))
    base_sha = acc.sha256_file(base)
    record["base"] = {"folder": str(base_folder), "path": str(base), "sha256": base_sha}
    record["copy"] = {"path": str(out / COPY), "sha256": _copy(base, out / COPY)}
    record["broken"] = []
    for key, line, name in BROKEN:
        choice = choices[key]
        fresh = out / "work" / f"{key}_fresh.hsc"
        entry: dict[str, Any] = {
            "key": key,
            "line": line,
            "choice": asdict(choice),
            "fresh": {"path": str(fresh), "sha256_before": _copy(base, fresh)},
        }
        record["broken"].append(entry)
        target = out / name
        with session.deadline(acc.seconds_left(deadline_at, edit_s)):  # the wall deadline too
            session.open(fresh)
            entry["edit"] = EDITS[key](session, choice, idle_s=edit_s, read_operations=read_operations)
            session.save_as(target)
            session.close()
        entry["fresh"]["sha256_after"] = acc.sha256_file(fresh)
        entry["saved"] = {"path": str(target), "sha256": acc.sha256_file(target)}
        echo(f"({key}) {name}: {choice.object_kind} {choice.hysys_name}: {json.dumps(entry['edit'])}; "
             f"SHA-256 {entry['saved']['sha256']}; the checker must fail it on {line}")
    record["base"]["sha256_after"] = acc.sha256_file(base)
    if record["base"]["sha256_after"] != base_sha:
        raise BenchError("base.hsc changed during the run")
    return record


# -- the layout for the checker's --bench run (no HYSYS) --------------------------------------


def layout(base_folder: Path, copies: Path, fork_files: Path, into: Path) -> dict[str, Any]:
    """One bench run folder per case, as the module's docstring says; refuses a folder
    that exists and a copy whose hash differs from ``bench_copies.json``."""
    made = _json(copies / RECORD)
    if made.get("exit") != EXIT_DONE:
        raise BenchError(f"{copies / RECORD}: the copies run ended with exit {made.get('exit')!r}, not 0")
    want = {"copy": made["copy"]["sha256"], **{b["key"]: b["saved"]["sha256"] for b in made["broken"]}}
    if into.exists():
        raise BenchError(f"{into} exists: a layout is never rewritten")
    if acc.sha256_file(base_folder / "base.hsc") != (made.get("base") or {}).get("sha256"):
        raise BenchError(f"{base_folder / 'base.hsc'} does not hash to {RECORD}'s base")
    sources = {
        "claim": base_folder / "gate_inputs.json",
        "d0_record": base_folder / "d0_record.json",
        **{name: fork_files / name for name in FORK_FILES},
    }
    missing = [str(p) for p in sources.values() if not p.is_file()]
    missing += [str(copies / name) for _, name in CASES if not (copies / name).is_file()]
    if missing:
        raise BenchError(f"missing: {missing}")
    deleted = next(
        (((b.get("choice") or {}).get("detail") or {}).get("unit_id") for b in made["broken"] if b.get("key") == "c"),
        None,
    )
    viewed = {
        str(u.get("unit_id"))
        for u in _json(sources["step7_unit_view.json"]).get("units_unit_view") or ()
        if isinstance(u, Mapping)
    }
    if str(deleted) not in viewed:  # B3 checks the units of the fork record's unit view only
        raise BenchError(
            f"(c): the deleted unit {deleted!r} is not a unit of the fork record's unit view, "
            "so B3 would not see it missing"
        )
    for key, name in CASES:
        if acc.sha256_file(copies / name) != want.get(key):
            raise BenchError(f"{copies / name} does not hash to {RECORD}'s entry")
    record: dict[str, Any] = {"format": LAYOUT_FORMAT, "time_utc": _now(), "copies": str(copies), "cases": {}}
    for key, name in CASES:
        folder = into / key
        loop_id, d0_id = acc.new_run_id(), acc.new_run_id()
        loop = folder / acc.LOOP_DIR / loop_id
        files = {
            loop / "built.hsc": copies / name,
            loop / "export" / "gate_inputs.json": sources["claim"],
            folder / acc.D0_DIR / d0_id / "d0_record.json": sources["d0_record"],
            **{folder / acc.FORK_DIR / "logs" / n: sources[n] for n in FORK_FILES},
        }
        entry: dict[str, Any] = {"folder": str(folder), "files": {}}
        for target, source in files.items():
            entry["files"][str(target.relative_to(folder))] = {"source": str(source), "sha256": _copy(source, target)}
        result = loop / "loop_result.json"
        result.write_text(json.dumps({"solved": True, "bench": True}, indent=1), encoding="utf-8")
        entry["files"][str(result.relative_to(folder))] = {"source": None, "sha256": acc.sha256_file(result)}
        record["cases"][key] = entry
    (into / LAYOUT).write_text(json.dumps(record, indent=1), encoding="utf-8")
    return record


# -- the command --------------------------------------------------------------------------------


def main(
    argv: Sequence[str] | None = None,
    *,
    session_factory: Callable[[], Any] | None = None,
    read_operations: Callable[[Any], dict[str, str]] = operation_types,
) -> int:
    """The two commands; ``session_factory`` and ``read_operations`` replace the HYSYS
    session and D0's reader in tests."""
    parser = argparse.ArgumentParser(
        prog="python tools/bench/acceptance_bench.py",
        description="The broken copies and the layout of the checker's bench test (ACCEPTANCE.md, section 6).",
    )
    sub = parser.add_subparsers(dest="command", required=True)
    copies = sub.add_parser("copies", help="the copy and the three broken copies (HYSYS, light gate)")
    copies.add_argument("--base", type=Path, required=True)
    copies.add_argument("--out", type=Path, required=True)
    copies.add_argument("--marker", type=Path, required=True)
    copies.add_argument("--deadline-min", type=float, required=True)
    copies.add_argument("--edit-s", type=float, default=600.0, help="the deadline of one edit, its save and close")
    copies.add_argument("--protected", type=Path, action="append")
    copies.add_argument("--fork-root", type=Path)
    lay = sub.add_parser("layout", help="one bench run folder per case for the checker's --bench (no HYSYS)")
    lay.add_argument("--base", type=Path, required=True)
    lay.add_argument("--copies", type=Path, required=True)
    lay.add_argument("--fork-files", type=Path, required=True)
    lay.add_argument("--into", type=Path, required=True)
    args = parser.parse_args(argv)
    commit, loaded_from = acc.code_identity()
    print(f"acceptance bench {FORMAT}; code {loaded_from} at {commit}")
    if args.command == "layout":
        try:
            record = layout(args.base, args.copies, args.fork_files, args.into)
        except (BenchError, OSError, ValueError, KeyError) as error:
            print(f"refused: {error}")
            return EXIT_REFUSED
        for key, entry in record["cases"].items():
            print(f"{key}: {entry['folder']}")
        return EXIT_DONE
    return _copies(args, argv, session_factory, read_operations, commit, loaded_from)


def _copies(
    args: Any,
    argv: Sequence[str] | None,
    session_factory: Any,
    read_operations: Callable[[Any], dict[str, str]],
    commit: Any,
    loaded_from: str,
) -> int:
    from sketch2sim.optim import run_search as rs

    if not args.deadline_min > 0 or not args.edit_s > 0:
        print("refused: --deadline-min and --edit-s are above 0")
        return EXIT_REFUSED
    try:  # every rule finds its object before HYSYS starts
        choose(_json(args.base / "d0_record.json"), _json(args.base / "gate_inputs.json"))
        if not (args.base / "base.hsc").is_file():
            raise BenchError(f"{args.base / 'base.hsc'} is missing")
    except (BenchError, OSError, ValueError) as error:
        print(f"refused: {error}")
        return EXIT_REFUSED
    if args.out.exists():
        print(f"refused: {args.out} exists: the copies are never rewritten")
        return EXIT_REFUSED
    deadline_at = time.monotonic() + args.deadline_min * 60.0
    try:  # every refusal before HYSYS is exit 2 with its reason, never a traceback
        fork = args.fork_root or rs.fork_root()
        protected = tuple(args.protected) if args.protected else rs.default_protected(fork)
        light = rs.LightGate(
            args.marker,
            protected,
            stream="A-S1",
            command="python tools/bench/acceptance_bench.py " + " ".join(argv or sys.argv[1:]),
            deadline=f"{args.deadline_min} min",
        )
        light.check()
        light.write(check="acceptance bench copies", out=str(args.out))
    except (rs._Refused, OSError) as refusal:
        print(f"refused: {refusal}")
        return EXIT_REFUSED
    from sketch2sim.optim.hysys.session import SessionError, StartRefused

    record: dict[str, Any] = {
        "format": FORMAT,
        "time_utc": _now(),
        "code": {"commit": commit, "loaded_from": loaded_from, "script": str(Path(__file__).resolve())},
        "command": light.command,
    }
    code, session, changed = EXIT_ERROR, None, []
    try:
        args.out.mkdir(parents=True)
        if session_factory is not None:
            session = session_factory()
        else:  # the live path runs on HYSYS only
            from sketch2sim.optim.hysys import HysysSession

            session = HysysSession(visible=False)
        session.start()
        light.add(hysys_pid=getattr(session, "own_pid", None))
        make_copies(
            args.base,
            args.out,
            session,
            edit_s=args.edit_s,
            record=record,
            read_operations=read_operations,
            deadline_at=deadline_at,
        )
        code = EXIT_DONE
    except acc.CheckDeadline as error:
        print(f"deadline: {error}")
        record["error"] = str(error)
        code = EXIT_DEADLINE
    except BenchError as error:
        print(f"refused: {error}")
        record["error"] = str(error)
        code = EXIT_REFUSED
    except StartRefused as error:
        print(f"HYSYS start refused: {error}")
        record["error"] = f"StartRefused: {error}"
        code = EXIT_START
    except SessionError as error:
        print(f"session error: {type(error).__name__}: {error}")
        record["error"] = f"{type(error).__name__}: {error}"
        code = EXIT_SESSION
    except Exception as error:  # noqa: BLE001 - no copies: named, exit 8
        print(f"error: {type(error).__name__}: {error}")
        record["error"] = f"{type(error).__name__}: {error}"
        code = EXIT_ERROR
    finally:
        if session is not None:
            try:
                session.quit()
            except Exception as error:  # noqa: BLE001 - its own exit code
                print(f"HYSYS left behind: {error}")
                code = EXIT_LEFT_BEHIND
        changed = light.close()
        record["light_gate"] = {"protected_before": light.before, "changed": changed}
        record["exit"] = EXIT_PROTECTED if changed else code
        if args.out.is_dir():
            (args.out / RECORD).write_text(json.dumps(record, indent=1), encoding="utf-8")
    if changed:
        print(f"STOP: protected file hash changed: {changed}")
        return EXIT_PROTECTED
    return code


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
