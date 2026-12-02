"""Compare the crop's base case (Oracle 2) with the probe-16 oracle record, stream by stream.

Stream B-S1, step 10 (docs/optimization/sprint/briefs/BRIEF_B-S1_spec_loop.md). This is
the one place that reads the oracle record ``tools/hysys_probes/results/probe16_cs4_oracle.json``,
and it reads it only after a run. It writes ``oracle2_comparison.md`` into the run folder:
per stream of the separation section, the temperature, pressure, molar flow and the
product component's mole fraction of the crop's base against the record, with the
relative deviation; duties and the reflux are listed for comparison only. Nothing of the
record goes back into the run, a prompt or the code.

The crop's values come from ``loop/base_snapshot.json`` in the run folder (the shape of
the record's ``snapshot``: ``streams`` by HYSYS name with ``T_C``, ``P_kPa``,
``F_kgmole_h`` and ``flows_kgmole_h``, ``duties_kW``, ``column``). Streams are matched by
equal HYSYS name, or through ``--map`` (a JSON object, crop name to record name).

    .venv\\Scripts\\python.exe tools\\sprint\\compare_oracle2.py runs\\new_oracle2\\<run_id>
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
RECORD = ROOT / "tools" / "hysys_probes" / "results" / "probe16_cs4_oracle.json"
SNAPSHOT = Path("loop") / "base_snapshot.json"
OUT = "oracle2_comparison.md"
STATE = "converged and self-consistent, not proven correct"
QUANTITIES = (("T_C", "T (C)"), ("P_kPa", "P (kPa)"), ("F_kgmole_h", "F (kmol/h)"))


def _load(path: Path) -> dict[str, Any]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise ValueError(f"{path} holds no JSON object")
    return data


def fraction(stream: Mapping[str, Any], component: str) -> float | None:
    flows = stream.get("flows_kgmole_h") or {}
    total = stream.get("F_kgmole_h")
    if not isinstance(total, (int, float)) or total <= 0 or component not in flows:
        return None
    return float(flows[component]) / float(total)


def deviation(crop: float | None, record: float | None) -> float | None:
    if not isinstance(crop, (int, float)) or not isinstance(record, (int, float)):
        return None
    if record == 0:
        return None if crop != 0 else 0.0
    return (float(crop) - float(record)) / abs(float(record))


def _cell(value: float | None, digits: int = 4) -> str:
    if value is None or (isinstance(value, float) and not math.isfinite(value)):
        return "n/a"
    return f"{value:.{digits}g}"


def _pct(value: float | None) -> str:
    return "n/a" if value is None else f"{100.0 * value:+.2f} %"


def compare(
    snapshot: Mapping[str, Any],
    record: Mapping[str, Any],
    *,
    component: str,
    names: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """The matched streams with their values and deviations, the unmatched ones, and the
    duties and the column for comparison only."""
    crop_streams = snapshot.get("streams") or {}
    oracle = record.get("snapshot", record)
    oracle_streams = oracle.get("streams") or {}
    names = dict(names or {})
    rows, unmatched = [], []
    for crop_name in sorted(crop_streams):
        oracle_name = names.get(crop_name, crop_name)
        if oracle_name not in oracle_streams:
            unmatched.append(crop_name)
            continue
        a, b = crop_streams[crop_name], oracle_streams[oracle_name]
        row: dict[str, Any] = {"crop": crop_name, "record": oracle_name}
        for key, _ in QUANTITIES:
            row[key] = (a.get(key), b.get(key), deviation(a.get(key), b.get(key)))
        xa, xb = fraction(a, component), fraction(b, component)
        row["x"] = (xa, xb, deviation(xa, xb))
        rows.append(row)
    return {
        "rows": rows,
        "unmatched": unmatched,
        "duties": (snapshot.get("duties_kW") or {}, oracle.get("duties_kW") or {}),
        "column": (snapshot.get("column") or {}, oracle.get("column") or {}),
    }


def render(
    result: Mapping[str, Any], *, component: str, run_folder: Path, record_path: Path
) -> str:
    lines = [
        "# Oracle 2: the crop's base case against the probe-16 record",
        "",
        f"State of the crop's base case: {STATE}.",
        "",
        f"- run folder: `{run_folder}`",
        f"- record: `{record_path.name}` (read only here, after the run)",
        f"- product component: {component}",
        "",
        f"| Stream (crop) | Stream (record) | T crop | T record | dT rel | P crop | P record | dP rel | F crop | F record | dF rel | x {component} crop | x record | dx rel |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for row in result["rows"]:
        cells = [row["crop"], row["record"]]
        for key in ("T_C", "P_kPa", "F_kgmole_h", "x"):
            a, b, d = row[key]
            cells += [_cell(a), _cell(b), _pct(d)]
        lines.append("| " + " | ".join(cells) + " |")
    if result["unmatched"]:
        lines += [
            "",
            "Crop streams with no stream of the record (give `--map` to match them): "
            + ", ".join(f"`{s}`" for s in result["unmatched"]),
        ]
    crop_duties, record_duties = result["duties"]
    lines += [
        "",
        "## For comparison only: duties (kW)",
        "",
        "| Energy stream | crop | record |",
        "|---|---|---|",
    ]
    for name in sorted(set(crop_duties) | set(record_duties)):
        lines.append(
            f"| {name} | {_cell(crop_duties.get(name))} | {_cell(record_duties.get(name))} |"
        )
    crop_column, record_column = result["column"]
    reflux = (record_column.get("reflux") or {}).get("hysys_reflux_ratio")
    lines += [
        "",
        "## For comparison only: the column",
        "",
        f"- reflux ratio: crop {_cell(crop_column.get('reflux_ratio'))}, record {_cell(reflux)}",
        f"- stages: crop {crop_column.get('trays', 'n/a')}, record {record_column.get('trays', 'n/a')}",
        "",
    ]
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Compare the crop's base case with the probe-16 record."
    )
    parser.add_argument("run_folder", type=Path)
    parser.add_argument("--record", type=Path, default=RECORD)
    parser.add_argument(
        "--map",
        type=Path,
        default=None,
        help="a JSON object: crop stream name to record stream name",
    )
    parser.add_argument("--component", default="Benzene")
    args = parser.parse_args(argv)
    snapshot = _load(args.run_folder / SNAPSHOT)
    record = _load(args.record)
    names = _load(args.map) if args.map else None
    result = compare(snapshot, record, component=args.component, names=names)
    text = render(
        result,
        component=args.component,
        run_folder=args.run_folder,
        record_path=args.record,
    )
    (args.run_folder / OUT).write_text(text, encoding="utf-8", newline="\n")
    print(
        json.dumps(
            {
                "written": str(args.run_folder / OUT),
                "matched": len(result["rows"]),
                "unmatched": len(result["unmatched"]),
            }
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
