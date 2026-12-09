"""Compare the basis agent's block with the bench block: a log tool (brief B-S2, task 5).

    python tests/optim/b_s2_basis_diff.py --check-folder DIR [--bench PATH]

It reads the block with the greatest run id under ``DIR/basis/`` (the stage's complete
result, ``STRUCTURE.md`` 3.1) and the bench block (by default
``tests/optim/fixtures/cs4/cs4_completion.json``, the hand-written block of a bench run),
writes ``DIR/basis_diff.json`` and prints one line: the path and the SHA-256 of that file.
It prints no count, no name and no value. The file stays unread by the stream that owns
the agent until the last run of record; the advising session reads it for
``KNOWLEDGE_FLOW.md``. No instruction text of any agent changes because of it.

What it compares (the inner ``block`` of the agent's file against the bench block):
the package (``property_package.to``); ``substitute_units`` by ``unit_id`` (``from``,
``to`` as a list, ``streams``, the number of ``hysys_names``); ``tears`` by
``stream_id``; ``energy_streams`` by ``unit_id``. The agent's ``required`` and
``columns`` have no counterpart in a completion block and are listed as such.

Exit codes: 0 written; 2 refused input (no block, an unreadable file, or a
``basis_diff.json`` that is already there: the tool writes it once per check folder).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

DIFF_FORMAT = "b-s2-basis-diff-1"
DIFF_FILE = "basis_diff.json"
BLOCK_FILE = "basis_block.json"
BENCH_BLOCK = Path(__file__).resolve().parent / "fixtures" / "cs4" / "cs4_completion.json"
NOT_IN_A_COMPLETION_BLOCK = ("required", "columns")


class DiffInputError(ValueError):
    """An input that the tool cannot read: exit 2."""


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read(path: Path, what: str) -> Any:
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise DiffInputError(f"{what}: cannot read {path} ({type(error).__name__})") from error


def latest_block(check_folder: Path) -> Path:
    """``basis/<run id>/basis_block.json`` with the greatest run id (never by folder time)."""
    root = Path(check_folder) / "basis"
    runs = sorted(p.name for p in root.iterdir() if (p / BLOCK_FILE).is_file()) if root.is_dir() else []
    if not runs:
        raise DiffInputError(f"no {BLOCK_FILE} under {root}")
    return root / runs[-1] / BLOCK_FILE


def _as_list(value: Any) -> list[Any] | None:
    if value is None:
        return None
    return [value] if isinstance(value, str) else list(value)


def _by(items: Any, key: str) -> dict[str, Mapping[str, Any]]:
    out: dict[str, Mapping[str, Any]] = {}
    for item in items or []:
        if isinstance(item, Mapping) and item.get(key) is not None:
            out[str(item[key])] = item
    return out


def _sides(agent: Mapping[str, Any], bench: Mapping[str, Any]) -> dict[str, list[str]]:
    a, b = set(agent), set(bench)
    return {"both": sorted(a & b), "agent_only": sorted(a - b), "bench_only": sorted(b - a)}


def compare(agent_file: Mapping[str, Any], bench: Mapping[str, Any]) -> dict[str, Any]:
    """The differences between the agent's inner block and the bench block."""
    inner = agent_file.get("block") if isinstance(agent_file.get("block"), Mapping) else {}
    package_agent = (inner.get("property_package") or {}).get("to")
    package_bench = (bench.get("property_package") or {}).get("to")
    subs_agent = _by(inner.get("substitute_units"), "unit_id")
    subs_bench = _by(bench.get("substitute_units"), "unit_id")
    subs = _sides(subs_agent, subs_bench)
    per_unit: dict[str, Any] = {}
    for unit in subs["both"]:
        a, b = subs_agent[unit], subs_bench[unit]
        per_unit[unit] = {
            "from": {"agent": a.get("from"), "bench": b.get("from"), "same": a.get("from") == b.get("from")},
            "to": {
                "agent": _as_list(a.get("to")),
                "bench": _as_list(b.get("to")),
                "same": _as_list(a.get("to")) == _as_list(b.get("to")),
            },
            "streams": {
                "agent": a.get("streams"),
                "bench": b.get("streams"),
                "same": (a.get("streams") or None) == (b.get("streams") or None),
            },
            "hysys_names": {"agent": len(a.get("hysys_names") or []), "bench": len(b.get("hysys_names") or [])},
        }
    tears = _sides(_by(inner.get("tears"), "stream_id"), _by(bench.get("tears"), "stream_id"))
    energy = _sides(_by(inner.get("energy_streams"), "unit_id"), _by(bench.get("energy_streams"), "unit_id"))
    return {
        "package": {"agent": package_agent, "bench": package_bench, "same": package_agent == package_bench},
        "substitute_units": {**subs, "per_unit": per_unit},
        "tears": tears,
        "energy_streams": energy,
        "not_in_a_completion_block": {k: agent_file.get(k) for k in NOT_IN_A_COMPLETION_BLOCK},
        "counts": {
            "substitutions": {"agent": len(subs_agent), "bench": len(subs_bench), "both": len(subs["both"])},
            "tears": {
                "agent": len(tears["both"]) + len(tears["agent_only"]),
                "bench": len(tears["both"]) + len(tears["bench_only"]),
                "both": len(tears["both"]),
            },
            "energy_streams": {
                "agent": len(energy["both"]) + len(energy["agent_only"]),
                "bench": len(energy["both"]) + len(energy["bench_only"]),
                "both": len(energy["both"]),
            },
        },
    }


def write_diff(check_folder: Path, bench_path: Path = BENCH_BLOCK) -> tuple[Path, str]:
    """Write ``basis_diff.json`` once; return its path and SHA-256."""
    check_folder = Path(check_folder)
    out = check_folder / DIFF_FILE
    if out.exists():
        raise DiffInputError(f"{out} exists: the diff is written once per check folder")
    block_path = latest_block(check_folder)
    agent_file = _read(block_path, "the agent's block")
    bench = _read(bench_path, "the bench block")
    if not isinstance(agent_file, Mapping) or not isinstance(bench, Mapping):
        raise DiffInputError("a block file does not hold a JSON object")
    record = {
        "format": DIFF_FORMAT,
        "agent_block": {"path": str(block_path.relative_to(check_folder)), "sha256": _sha256(block_path)},
        "bench_block": {"path": str(bench_path), "sha256": _sha256(Path(bench_path))},
        "diff": compare(agent_file, bench),
    }
    out.write_text(json.dumps(record, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return out, _sha256(out)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python tests/optim/b_s2_basis_diff.py", description=__doc__.split("\n")[0])
    parser.add_argument("--check-folder", required=True, type=Path)
    parser.add_argument("--bench", type=Path, default=BENCH_BLOCK)
    args = parser.parse_args(argv)
    try:
        path, digest = write_diff(args.check_folder, args.bench)
    except DiffInputError as error:
        print(f"basis diff: refused: {error}", file=sys.stderr)
        return 2
    print(f"basis diff: wrote {path} sha256 {digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
