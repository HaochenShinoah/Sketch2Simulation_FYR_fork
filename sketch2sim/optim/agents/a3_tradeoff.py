from __future__ import annotations

import csv
import hashlib
import itertools
import json
import math
import numbers
import re
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from sketch2sim.optim.agents._harness import (
    AgentContext,
    AgentOutcome,
    run_agent,
    to_jsonable,
)

AGENT = "A3"
SCHEMA_NAME = "a3_tradeoffs"
OUTPUT_JSON = "a3_tradeoff.json"
OUTPUT_MD = "a3_tradeoff.md"
FORMAT_1 = "b-s2-a3-1"
OUTPUT_FORMAT = "b-s2-a3-2"
FORMATS = (FORMAT_1, OUTPUT_FORMAT)
FRONT_FILE = "pareto_front.json"
HV_FILE = "hv_history.csv"
RELATIVE_TOLERANCE = 0.01

OBJECTIVES = ("capex_MUSD", "opex_MUSD_y", "co2e_kg_t")
METRICS = (*OBJECTIVES, "energy_GJ_t", "purity")
MAXIMIZED = frozenset({"purity"})
DERIVED = ("tac_MUSD_y", "tac_USD_t", "capex_grassroots_MUSD", "implied_carbon_price_USD_tCO2e")
SPEARMAN_NOTE = "Spearman rank correlations on the screening and initial-design rows, not on the front"
STRICT_RANGES = (*METRICS, "tac_MUSD_y")
PRICE_TOLERANCE = 1e-9
STRICT_NOTE = (
    "A point is strict when no other verified point is at least as good in all three objectives "
    "and better in one. The front also keeps points that are not strict: a point leaves it only "
    "when another point is better in all three objectives, each by more than its own tolerance. "
    "The table 'ranges' spans every verified point; the table 'ranges_strict' spans only the "
    "strict points, whose ids are in the table 'strict_front'."
)
STEPS_NOTE = (
    "A point's implied_carbon_price_USD_tCO2e in the table 'front' is measured against the "
    "TAC-minimal point only; never give it for another pair of points. The table 'carbon_steps' "
    "follows the lower convex hull of TAC per tonne against CO2e per tonne, from start_eval_id, "
    "the point with the lowest TAC per tonne: step k gives the carbon price "
    "switch_price_USD_tCO2e at which the cheapest design, by TAC plus the carbon price times "
    "CO2e, changes from from_eval_id to to_eval_id, and how much TAC per tonne rises "
    "(tac_USD_t_increase) and CO2e per tonne falls (co2e_kg_t_decrease) at that step. A verified "
    "point that is neither start_eval_id nor the end of a step is the cheapest design at no "
    "carbon price (a tie at a switch price aside)."
)
NO_STEP_NOTE = " Here the table 'carbon_steps' holds no step."

SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "tradeoffs": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "text": {"type": "string"},
                    "cites": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "table": {"type": "string"},
                                "key": {"type": "string"},
                                "value": {"type": "number"},
                            },
                            "required": ["table", "key", "value"],
                            "additionalProperties": False,
                        },
                    },
                },
                "required": ["text", "cites"],
                "additionalProperties": False,
            },
        },
        "relations": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "a": {"type": "string"},
                    "b": {"type": "string"},
                    "direction": {"type": "string", "enum": ["conflict", "agree"]},
                },
                "required": ["a", "b", "direction"],
                "additionalProperties": False,
            },
        },
        "recommended_eval_id": {"type": "integer"},
        "reason": {"type": "string"},
    },
    "required": ["tradeoffs", "relations", "recommended_eval_id", "reason"],
    "additionalProperties": False,
}

SYSTEM_PROMPT = """You are agent A3 of a simulator-in-the-loop optimizer of a chemical process flowsheet.
The search is finished and its Pareto front is verified by re-solving each point. You write the trade-off section of the report and recommend one verified point. Code has computed every number; you only read the tables.

Rules, all checked in code:
- Each trade-off statement cites the cells it rests on: table, key and the value as the table gives it. Every number you write in a statement, counts included, must be the value of a cell that the same statement cites (you may round it, keeping fewer digits); write any other number in words ("the first step"). Do no arithmetic of your own: a difference or a percentage may be written only when the tables hold it.
- Write an eval id as "point N", and several as "points N and M" or "points N, M and K", never as a range; write every eval id so, and only eval ids of front points.
- The reason cites no cell: write no number in it except eval ids written as "point N".
- relations: for a pair of metrics in the "spearman" table, "conflict" when improving one goes with worsening the other, "agree" when they improve together. All metrics are minimized except purity, which is maximized. These correlations come from the screening and initial-design rows, not from the front: say so if you use them. Do not state a pair the table does not hold.
- recommended_eval_id: one eval id of the front's verified points. Weigh the selection's recommended, knee and TAC-minimal points, and say why yours.
Write 2 to 5 short trade-off statements in plain sentences, and a reason of 1 to 3 sentences.
Answer with one JSON object that follows the schema."""


class A3InputError(ValueError):
    pass


@dataclass(frozen=True)
class Cell:
    table: str
    key: str
    value: float
    is_id: bool = False


@dataclass(frozen=True)
class A3Tables:
    cells: tuple[Cell, ...]
    front_ids: tuple[int, ...]
    spearman: Mapping[str, float | None]
    selection: Mapping[str, Any]
    flags: Mapping[str, Any]
    sources: Mapping[str, str]
    table_format: str = OUTPUT_FORMAT

    def cell(self, table: str, key: str) -> Cell | None:
        return next((c for c in self.cells if c.table == table and c.key == key), None)

    def as_prompt(self) -> dict[str, Any]:
        out: dict[str, dict[str, Any]] = {}
        for c in self.cells:
            out.setdefault(c.table, {})[c.key] = int(c.value) if c.is_id else c.value
        return out

    @property
    def sha256(self) -> str:
        payload = [(c.table, c.key, c.value, c.is_id) for c in self.cells]
        return hashlib.sha256(json.dumps(payload).encode("utf-8")).hexdigest()


def _number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _pair_key(a: str, b: str) -> str:
    first, second = sorted((a, b), key=METRICS.index)
    return f"{first}|{second}"


def _read_front(folder: Path) -> dict[str, Any]:
    path = folder / FRONT_FILE
    if not path.is_file():
        raise A3InputError(f"{path} is missing: A3 runs after F1 and F2")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
        raise A3InputError(f"{path}: {error}") from error
    if not isinstance(data, Mapping) or not isinstance(data.get("points"), list):
        raise A3InputError(f"{path}: no points")
    return dict(data)


def _hv_rows(folder: Path) -> list[dict[str, str]]:
    path = folder / HV_FILE
    if not path.is_file():
        return []
    with open(path, encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


class _DiagnosticsError(ValueError):
    pass


def _objective_value(row: Mapping[str, Any], objective_id: str) -> float | None:
    metrics = row.get("metrics") if isinstance(row, Mapping) else None
    if not isinstance(metrics, Mapping):
        return None
    value = metrics.get(objective_id)
    if value is None or isinstance(value, bool) or not isinstance(value, numbers.Real):
        return None
    try:
        value = float(value)
    except (OverflowError, ValueError):
        return None
    return value if math.isfinite(value) else None


def _relation(a, b):
    if a == b:
        return "equal"
    if all(x <= y for x, y in zip(a, b, strict=True)):
        return "left"
    if all(x >= y for x, y in zip(a, b, strict=True)):
        return "right"
    return "incomparable"


def _design_diagnostics(rows: Sequence[Mapping], base_case_id: str) -> dict:
    import numpy as np
    from scipy.stats import rankdata

    cohort, ids, counts = [], [], Counter()
    for row in rows:
        if row.get("base_case_id") != base_case_id or row.get("origin") not in (
            "screening",
            "init",
        ):
            continue
        counts["eligible_origins"] += 1
        if not _converged(row):
            counts["stage1_failed"] += 1
            continue
        values = tuple(_objective_value(row, k) for k in METRICS)
        invalid_purity = values[-1] is not None and not 0 <= values[-1] <= 1
        missing = None in values
        counts["invalid_purity"] += int(invalid_purity)
        counts["missing_metric"] += int(missing)
        if invalid_purity and missing:
            counts["overlap"] += 1
        if invalid_purity or missing:
            continue
        cohort.append(values)
        ids.append(row["eval_id"])
    ranks = [rankdata(column, method="average") for column in zip(*cohort)]
    correlations = {}
    for i, j in itertools.combinations(range(len(METRICS)), 2):
        defined = len(cohort) > 1 and np.ptp(ranks[i]) and np.ptp(ranks[j])
        correlations[METRICS[i], METRICS[j]] = (
            float(np.corrcoef(ranks[i], ranks[j])[0, 1]) if defined else None
        )
    ties = Counter()
    for a, b in itertools.combinations(cohort, 2):
        full = _relation((*a[:-1], -a[-1]), (*b[:-1], -b[-1]))
        small = _relation(a[:3], b[:3])
        if {full, small} == {"left", "right"}:
            raise _DiagnosticsError(
                "opposite directions under a subset of the same objectives"
            )
        ties[full, small] += 1
    return {"ids": ids, "counts": counts, "spearman": correlations, "relations": ties}


def _diagnostics(rows: Sequence[Mapping], base_case_id: str) -> dict[str, Any]:
    try:
        return _design_diagnostics(rows, base_case_id)
    except Exception as error:
        return {"ids": [], "spearman": {}, "error": f"{type(error).__name__}: {error}"}


def _converged(row: Mapping) -> bool:
    gate = row.get("gate") if isinstance(row, Mapping) else None
    return isinstance(gate, Mapping) and gate.get("status") == "ok"


def _metric(point: Mapping, name: str) -> Any:
    return (point.get("metrics_verified") or {}).get(name)


def _derived(point: Mapping, name: str) -> Any:
    return (point.get("derived") or {}).get(name)


def _strict_points(points: Sequence[Mapping]) -> list[Mapping]:
    full = [p for p in points if all(_number(_metric(p, k)) for k in OBJECTIVES)]

    def dominates(q: Mapping, p: Mapping) -> bool:
        return all(_metric(q, k) <= _metric(p, k) for k in OBJECTIVES) and any(
            _metric(q, k) < _metric(p, k) for k in OBJECTIVES
        )

    return [p for p in full if not any(dominates(q, p) for q in full)]


def _carbon_steps(points: Sequence[Mapping]) -> tuple[Mapping | None, list[tuple[Mapping, Mapping, float]]]:
    hull = [p for p in points if _number(_derived(p, "tac_USD_t")) and _number(_metric(p, "co2e_kg_t"))]
    if not hull:
        return None, []

    def tac(p: Mapping) -> float:
        return float(_derived(p, "tac_USD_t"))

    def co2e(p: Mapping) -> float:
        return float(_metric(p, "co2e_kg_t"))

    start = min(hull, key=lambda p: (tac(p), co2e(p), int(p["eval_id"])))
    current, steps = start, []
    while True:
        lower = [q for q in hull if co2e(q) < co2e(current)]
        if not lower:
            return start, steps
        candidates = [((tac(q) - tac(current)) / (co2e(current) - co2e(q)) * 1000.0, q) for q in lower]
        least = min(price for price, _ in candidates)
        price, nxt = min(
            (
                item
                for item in candidates
                if math.isclose(item[0], least, rel_tol=PRICE_TOLERANCE, abs_tol=0.0)
            ),
            key=lambda item: (co2e(item[1]), tac(item[1]), int(item[1]["eval_id"])),
        )
        steps.append((current, nxt, price))
        current = nxt


def build_tables(
    search_folder: Path, rows: Sequence[Mapping], base_case_id: str, *, table_format: str = OUTPUT_FORMAT
) -> A3Tables:
    if table_format not in FORMATS:
        raise A3InputError(f"format {table_format} is not one that A3 knows")
    folder = Path(search_folder)
    front = _read_front(folder)
    cells: list[Cell] = []

    def add(table: str, key: str, value: Any, is_id: bool = False) -> None:
        if _number(value):
            cells.append(Cell(table, key, float(value), is_id))

    def add_range(table: str, name: str, values: list[float]) -> None:
        if values:
            low, high = min(values), max(values)
            add(table, f"{name}.min", low)
            add(table, f"{name}.max", high)
            add(table, f"{name}.span", high - low)
            if low > 0:
                add(table, f"{name}.span_pct_of_min", (high - low) / low * 100.0)

    points = [p for p in front["points"] if isinstance(p, Mapping) and p.get("verified") is True]
    front_ids = tuple(int(p["eval_id"]) for p in points if _number(p.get("eval_id")))
    flags: dict[str, Any] = {}
    for p in points:
        pid = int(p["eval_id"])
        add("front", f"{pid}.eval_id", pid, True)
        for name in METRICS:
            add("front", f"{pid}.{name}", (p.get("metrics_verified") or {}).get(name))
        for name in DERIVED:
            add("front", f"{pid}.{name}", (p.get("derived") or {}).get(name))
        flags[str(pid)] = {
            "knee": bool(p.get("knee")),
            "tac_minimal": bool(p.get("tac_minimal")),
            "at_limit": [str(x) for x in p.get("at_limit") or []],
        }
    for name in METRICS:
        add_range("ranges", name, [float(_metric(p, name)) for p in points if _number(_metric(p, name))])
    selection = dict(front.get("selection") or {})
    for bound in ("ideal", "nadir"):
        for name, value in (selection.get(bound) or {}).items():
            add("selection", f"{bound}.{name}", value)
    for name in ("recommended_ids", "knee_ids", "tac_minimal_ids"):
        for i, value in enumerate(selection.get(name) or []):
            add("selection", f"{name}.{i}", value, True)
    for objective, ids in (selection.get("extreme_ids") or {}).items():
        for i, value in enumerate(ids or []):
            add("selection", f"extreme_ids.{objective}.{i}", value, True)
    diagnostics = _diagnostics(rows, base_case_id)
    spearman: dict[str, float | None] = {}
    for pair, value in (diagnostics.get("spearman") or {}).items():
        a, b = pair if isinstance(pair, (tuple, list)) else str(pair).split("|")
        if a in METRICS and b in METRICS:
            key = _pair_key(a, b)
            spearman[key] = float(value) if _number(value) else None
            add("spearman", key, value)
    add("spearman", "cohort_rows", len(diagnostics.get("ids") or []))
    hv = _hv_rows(folder)
    if hv:
        last = hv[-1]
        try:
            add("hv", "final_hypervolume", float(last.get("hypervolume") or "nan"))
        except ValueError:
            pass
        try:
            add("hv", "paid_search_rows", int(last.get("paid_search_rows") or 0))
        except ValueError:
            pass
    variables = {k for p in points for k in (p.get("x") or {})}
    add("counts", "front_points", len(front_ids))
    add("counts", "objectives", len(OBJECTIVES))
    add("counts", "variables", len(variables))
    mine = [r for r in rows if r.get("base_case_id") == base_case_id]
    add("counts", "ledger_rows", len(mine))
    add("counts", "converged_rows", sum(1 for r in mine if _converged(r)))
    if table_format == OUTPUT_FORMAT:
        strict = _strict_points(points)
        strict_ids = sorted(int(p["eval_id"]) for p in strict)
        for p in points:
            flags[str(int(p["eval_id"]))]["strict"] = int(p["eval_id"]) in strict_ids
        for i, pid in enumerate(strict_ids):
            add("strict_front", f"ids.{i}", pid, True)
        for name in STRICT_RANGES:
            value = _derived if name in DERIVED else _metric
            add_range("ranges_strict", name, [float(value(p, name)) for p in strict if _number(value(p, name))])
        add("counts", "strict_front_points", len(strict))
        start, steps = _carbon_steps(points)
        if start is not None:
            add("carbon_steps", "start_eval_id", int(start["eval_id"]), True)
        for k, (old, new, price) in enumerate(steps):
            add("carbon_steps", f"{k}.from_eval_id", int(old["eval_id"]), True)
            add("carbon_steps", f"{k}.to_eval_id", int(new["eval_id"]), True)
            add("carbon_steps", f"{k}.switch_price_USD_tCO2e", price)
            add("carbon_steps", f"{k}.tac_USD_t_increase",
                float(_derived(new, "tac_USD_t")) - float(_derived(old, "tac_USD_t")))
            add("carbon_steps", f"{k}.co2e_kg_t_decrease",
                float(_metric(old, "co2e_kg_t")) - float(_metric(new, "co2e_kg_t")))
        if steps:
            add("counts", "carbon_steps", len(steps))
    sources = {FRONT_FILE: hashlib.sha256((folder / FRONT_FILE).read_bytes()).hexdigest()}
    if (folder / HV_FILE).is_file():
        sources[HV_FILE] = hashlib.sha256((folder / HV_FILE).read_bytes()).hexdigest()
    return A3Tables(
        cells=tuple(cells),
        front_ids=front_ids,
        spearman=spearman,
        selection={k: selection.get(k) for k in ("recommended_ids", "knee_ids", "tac_minimal_ids", "knee_basis")},
        flags=flags,
        sources=sources,
        table_format=table_format,
    )


_NUMBER = re.compile(
    r"(?<![\w.])(?<![A-Za-z]-)[-−]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:[eE][-+]?\d+)?"
)


def numbers_in(text: str) -> list[str]:
    return _NUMBER.findall(text or "")


def _parse(written: str) -> float:
    return float(written.replace(",", "").replace("−", "-"))


def _decimals(written: str) -> int | None:
    if "e" in written.lower():
        return None
    head = written.replace(",", "")
    return len(head.split(".", 1)[1]) if "." in head else 0


def matches(written: str, value: float) -> bool:
    number = _parse(written)
    if math.isclose(number, value, rel_tol=RELATIVE_TOLERANCE, abs_tol=0.0):
        return True
    places = _decimals(written)
    return places is not None and round(value, places) == number


_ID_WORD = re.compile(r"\b(?P<word>points?|evals?|evaluations?|eval[ _]ids?|ids?)\s*#?\s*$", re.IGNORECASE)
_PLURAL = re.compile(r"points|evals|evaluations|eval[ _]ids|ids", re.IGNORECASE)
_LIST_COMMA = re.compile(r"\s*,\s*#?")
_LIST_LAST = re.compile(r"(?:\s*,)?\s+(?:and|or)\s+#?", re.IGNORECASE)
_FROM_THE_POINT = re.compile(r"(?<![\w.])[-−]?\.\d+")


def _integer(written: str) -> int | None:
    digits = written.replace(",", "")
    return int(digits) if digits.isdigit() else None


def _numbers_and_ids(text: str) -> list[tuple[str, bool, str | None]]:
    text = text or ""
    tokens = sorted([*_NUMBER.finditer(text), *_FROM_THE_POINT.finditer(text)], key=lambda m: m.start())
    as_id = [False] * len(tokens)
    plural: list[str | None] = [None] * len(tokens)
    for i, token in enumerate(tokens):
        head = None if _integer(token.group()) is None else _ID_WORD.search(text[: token.start()])
        if head is None:
            continue
        as_id[i] = True
        if not _PLURAL.fullmatch(head.group("word")):
            continue
        plural[i] = head.group("word")
        end = token.end()
        for j in range(i + 1, len(tokens)):
            gap, item = text[end : tokens[j].start()], tokens[j]
            if _integer(item.group()) is None:
                break
            if _LIST_LAST.fullmatch(gap):
                as_id[i + 1 : j + 1] = [True] * (j - i)
                break
            if not _LIST_COMMA.fullmatch(gap):
                break
            end = item.end()
    return [(token.group(), flag, word) for token, flag, word in zip(tokens, as_id, plural, strict=True)]


WORDS_ROUTE = "; an order or a count may be written in words ('the first step', 'three points')"


def text_problems(
    text: str, tables: A3Tables, where: str, cites: Sequence[Mapping[str, Any]] = ()
) -> list[str]:
    values = [
        cell.value
        for cite in cites
        if isinstance(cite, Mapping)
        and (cell := tables.cell(str(cite.get("table")), str(cite.get("key")))) is not None
        and not cell.is_id
    ]
    front = ", ".join(map(str, tables.front_ids))
    problems = []
    for written, as_id, plural in _numbers_and_ids(text):
        number = _integer(written)
        if as_id:
            if number in tables.front_ids:
                continue
            if plural is None:
                problems.append(f"{where}: point {written} is not a verified point of the front ({front})")
            else:
                word = plural.lower()
                order = f"('{written} {word}', not '{word} {written}')"
                route = (
                    f"cite its cell and write it before the word {order}"
                    if cites
                    else f"write it in a trade-off statement that cites its cell, before the word {order}"
                )
                problems.append(
                    f"{where}: the number {written} right after '{plural}' is read as an eval id, and it is "
                    f"not one of the front's ({front}): an eval id must be one of the front's; if {written} "
                    f"is a count, write it in words, or {route}"
                )
        elif any(matches(written, value) for value in values):
            continue
        elif number in tables.front_ids:
            problems.append(
                f"{where}: the number {written} is written bare, and {number} is an eval id of the front: "
                f"write an eval id as 'point {number}', with the word right before it; if {written} is a "
                "value, not an id, "
                + (
                    "write it as the cited cell gives it, or cite its cell"
                    if cites
                    else "write it only in a trade-off statement that cites its cell"
                )
            )
        else:
            problems.append(
                f"{where}: the number {written} is the value of no cell that it cites"
                + (
                    ": write the value as the cited cell gives it, or cite its cell"
                    if cites
                    else ", and it cites none: write values only in a trade-off statement that cites their cells"
                )
                + WORDS_ROUTE
            )
    return problems


def check_answer(answer: Mapping[str, Any], tables: A3Tables) -> tuple[dict[str, Any] | None, list[str]]:
    problems: list[str] = []
    tradeoffs = list(answer.get("tradeoffs") or [])
    if not tradeoffs:
        problems.append("give at least one trade-off statement")
    for i, item in enumerate(tradeoffs, start=1):
        text = str(item.get("text") or "").strip()
        if not text:
            problems.append(f"trade-off {i}: the text is empty")
        cites = list(item.get("cites") or [])
        if not cites:
            problems.append(f"trade-off {i}: cite the cells it rests on")
        for cite in cites:
            cell = tables.cell(str(cite.get("table")), str(cite.get("key")))
            if cell is None:
                problems.append(f"trade-off {i}: no cell {cite.get('table')}/{cite.get('key')}")
                continue
            given = float(cite.get("value"))
            ok = given == cell.value if cell.is_id else math.isclose(given, cell.value, rel_tol=RELATIVE_TOLERANCE)
            if not ok:
                problems.append(
                    f"trade-off {i}: {cell.table}/{cell.key} is {cell.value:g} in the tables, not {given:g}"
                )
        problems.extend(text_problems(text, tables, f"trade-off {i}", cites))
    for item in answer.get("relations") or []:
        a, b, direction = str(item.get("a")), str(item.get("b")), item.get("direction")
        if a not in METRICS or b not in METRICS or a == b:
            problems.append(f"relation {a}/{b}: two different metrics of {', '.join(METRICS)}")
            continue
        rho = tables.spearman.get(_pair_key(a, b))
        if rho is None:
            problems.append(f"relation {a}/{b}: the tables hold no Spearman value for this pair")
            continue
        sign = rho * (-1.0 if (a in MAXIMIZED) != (b in MAXIMIZED) else 1.0)
        if sign == 0:
            problems.append(f"relation {a}/{b}: the Spearman value is 0; state no direction")
        elif (sign < 0) != (direction == "conflict"):
            problems.append(
                f"relation {a}/{b}: the Spearman value {rho:.3g} makes them "
                f"{'conflict' if sign < 0 else 'agree'}, not {direction}"
            )
    recommended = answer.get("recommended_eval_id")
    if not (_number(recommended) and int(recommended) in tables.front_ids):
        problems.append(
            f"recommended_eval_id {recommended!r} is not a verified point of the front "
            f"({', '.join(map(str, tables.front_ids))})"
        )
    reason = str(answer.get("reason") or "").strip()
    if not reason:
        problems.append("the reason is empty")
    problems.extend(text_problems(reason, tables, "reason"))
    if problems:
        return None, problems
    return {**dict(answer), "recommended_eval_id": int(recommended)}, []


def fallback_answer(tables: A3Tables) -> dict[str, Any]:
    chosen, rule = None, ""
    for name, label in (
        ("recommended_ids", "the selection's recommended point"),
        ("knee_ids", "the first knee point"),
        ("tac_minimal_ids", "the first TAC-minimal point"),
    ):
        ids = [int(i) for i in tables.selection.get(name) or [] if int(i) in tables.front_ids]
        if ids:
            chosen, rule = ids[0], label
            break
    if chosen is None:
        chosen, rule = min(tables.front_ids), "the lowest eval id of the front"
    tradeoffs = []
    for name in OBJECTIVES:
        for table, where in (
            ("ranges_strict", "the strict points of the verified front"),
            ("ranges", "the verified front"),
        ):
            low, high = tables.cell(table, f"{name}.min"), tables.cell(table, f"{name}.max")
            if low and high:
                tradeoffs.append(
                    {
                        "text": f"On {where}, {name} runs from {low.value:.6g} to {high.value:.6g}.",
                        "cites": [
                            {"table": table, "key": low.key, "value": low.value},
                            {"table": table, "key": high.key, "value": high.value},
                        ],
                    }
                )
                break
    steps, cites = [], []
    count = tables.cell("counts", "carbon_steps")
    for k in range(int(count.value) if count else 0):
        old, new, price = (
            tables.cell("carbon_steps", f"{k}.{name}")
            for name in ("from_eval_id", "to_eval_id", "switch_price_USD_tCO2e")
        )
        if old and new and price:
            steps.append(
                f"from point {int(old.value)} to point {int(new.value)} "
                f"at a carbon price of {price.value:.6g} USD/tCO2e"
            )
            cites += [{"table": "carbon_steps", "key": c.key, "value": c.value} for c in (old, new, price)]
    if steps:
        tradeoffs.append(
            {
                "text": "Along the lower convex hull of TAC per tonne against CO2e per tonne, the cheapest "
                "design changes " + "; then ".join(steps) + ".",
                "cites": cites,
            }
        )
    relations = []
    for key, rho in tables.spearman.items():
        a, b = key.split("|")
        if rho:
            sign = rho * (-1.0 if (a in MAXIMIZED) != (b in MAXIMIZED) else 1.0)
            relations.append({"a": a, "b": b, "direction": "conflict" if sign < 0 else "agree"})
    return {
        "tradeoffs": tradeoffs,
        "relations": relations,
        "recommended_eval_id": chosen,
        "reason": f"Rules-only fallback: point {chosen} is {rule}.",
    }


def build_user_prompt(tables: A3Tables) -> str:
    two = tables.table_format == OUTPUT_FORMAT
    notes = []
    if two:
        no_step = tables.cell("counts", "carbon_steps") is None
        notes = [STRICT_NOTE, STEPS_NOTE + (NO_STEP_NOTE if no_step else "")]
    return "\n".join(
        [
            "Objectives (minimized): " + ", ".join(OBJECTIVES) + ". Also reported: energy_GJ_t (minimized), purity (maximized).",
            f"Verified front points (eval ids): {', '.join(map(str, tables.front_ids))}.",
            "Point flags (knee, TAC-minimal, constraints at their limit"
            + (", strict):" if two else "):"),
            json.dumps(tables.flags, ensure_ascii=False),
            "Selection: " + json.dumps(to_jsonable(tables.selection), ensure_ascii=False),
            f"Tables (table -> key -> value). The table 'spearman' holds {SPEARMAN_NOTE}.",
            *notes,
            json.dumps(tables.as_prompt(), ensure_ascii=False, indent=1),
            "Write the trade-offs, the relations you can support, the recommended point and your reason.",
        ]
    )


@dataclass(frozen=True)
class A3Result:
    answer: dict[str, Any]
    outcome: AgentOutcome
    json_path: Path
    md_path: Path


def render_markdown(record: Mapping[str, Any]) -> str:
    source = (
        f"model (call {record['call_id']})"
        if record["source"] == "llm"
        else f"rules-only fallback ({record['fallback_reason']}; call {record['call_id']})"
    )
    answer = record["answer"]
    lines = [
        "# Trade-offs (A3)",
        "",
        f"Source: {source}.",
        "",
        f"Recommended point: eval {answer['recommended_eval_id']}.",
        "",
        "## Trade-offs",
        "",
    ]
    for item in answer["tradeoffs"]:
        cites = "; ".join(f"{c['table']}/{c['key']} = {c['value']:.6g}" for c in item["cites"])
        lines.append(f"- {item['text']} ({cites})")
    if answer["relations"]:
        lines += ["", f"## Relations ({SPEARMAN_NOTE})", ""]
        lines += [f"- {r['a']} and {r['b']}: {r['direction']}" for r in answer["relations"]]
    lines += ["", "## Reason", "", answer["reason"], ""]
    return "\n".join(lines)


def write_tradeoff(
    search_folder: Path, rows: Sequence[Mapping], base_case_id: str, ctx: AgentContext
) -> A3Result:
    folder = Path(search_folder)
    json_path, md_path = folder / OUTPUT_JSON, folder / OUTPUT_MD
    if json_path.exists():
        raise A3InputError(f"{json_path} exists: A3 ran on this search already")
    tables = build_tables(folder, rows, base_case_id)
    if not tables.front_ids:
        raise A3InputError(f"{folder}: the front holds no verified point")
    outcome = run_agent(
        agent=AGENT,
        ctx=ctx,
        system_prompt=SYSTEM_PROMPT,
        user_prompt=build_user_prompt(tables),
        schema=SCHEMA,
        schema_name=SCHEMA_NAME,
        validate=lambda answer: check_answer(answer, tables),
        fallback=lambda reason: fallback_answer(tables),
    )
    record = {
        "format": tables.table_format,
        "agent": AGENT,
        "source": outcome.source,
        "fallback_reason": outcome.fallback_reason,
        "call_id": outcome.call_id,
        "tries": outcome.tries,
        "answer": outcome.value,
        "tables_sha256": tables.sha256,
        "sources_sha256": dict(tables.sources),
        "spearman_note": SPEARMAN_NOTE,
    }
    json_path.write_text(json.dumps(to_jsonable(record), ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    md_path.write_text(render_markdown(record), encoding="utf-8")
    return A3Result(answer=outcome.value, outcome=outcome, json_path=json_path, md_path=md_path)


def recheck(search_folder: Path, rows: Sequence[Mapping], base_case_id: str) -> list[str]:
    folder = Path(search_folder)
    record = json.loads((folder / OUTPUT_JSON).read_text(encoding="utf-8"))
    table_format = record.get("format", FORMAT_1)
    if table_format not in FORMATS:
        return [f"{OUTPUT_JSON}: format {table_format} is not one that A3 knows"]
    tables = build_tables(folder, rows, base_case_id, table_format=table_format)
    problems = []
    if record.get("tables_sha256") != tables.sha256:
        problems.append("the tables changed since A3 answered")
    _, found = check_answer(record.get("answer") or {}, tables)
    return problems + found


__all__ = [
    "A3InputError",
    "A3Result",
    "A3Tables",
    "AGENT",
    "Cell",
    "SCHEMA",
    "SYSTEM_PROMPT",
    "build_tables",
    "build_user_prompt",
    "check_answer",
    "fallback_answer",
    "matches",
    "numbers_in",
    "recheck",
    "render_markdown",
    "text_problems",
    "write_tradeoff",
]
