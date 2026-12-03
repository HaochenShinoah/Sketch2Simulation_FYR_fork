"""A3, the trade-off agent (stream B-S2; brief section 4, step 4; amendment 6, item 6).

After F1 and F2, A3 writes the trade-off text of a search and recommends one verified
point of the front. Code builds the tables; the model writes text that cites them and
picks a point; code checks every number.

- **Tables** (``build_tables``): cells ``{table, key, value}`` from ``pareto_front.json``
  (each verified point's objectives, energy, purity and derived costs; the selection's
  ideal, nadir and ids), the front's range per metric (min, max, span, span in percent
  of the min), ``hv_history.csv`` when present (the last hypervolume, the paid rows),
  the Spearman correlations of ``_design_diagnostics``, A3's own copy of the F2
  report's ``design_diagnostics`` (on the screening and initial-design rows, not on the
  front: so labelled), and the counts a text may state (front points, objectives,
  variables, ledger rows, converged rows).
- **The answer**: trade-off statements, each with its cites; relations between metric
  pairs (``conflict`` or ``agree``); ``recommended_eval_id``; a reason.
- **The checks in code**: each cite names a numeric cell and matches it (exact for an
  id, else within 1 % relative); every number written in any text matches a cell (within
  1 %, or the cell value rounds to it at the digits written), or is an eval id of the
  front; the recommended id is a verified point of the front; a relation's pair has a
  Spearman value and its sign gives the direction (for two minimized metrics a negative
  value is a conflict; purity is maximized, which turns the sign); a pair without a value
  may not be stated.
- **The fallback** (labelled): a rules-only text from the tables, the point being
  ``recommended_ids[0]``, else the first knee, else the first TAC-minimal point.

A3 writes ``<search folder>/a3_tradeoff.json`` and ``a3_tradeoff.md``, never
``report.md``; it runs once per search folder. ``recheck`` runs the checks again on the
stored answer (the check command of amendment 6, line 5).
"""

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
OUTPUT_FORMAT = "b-s2-a3-1"
FRONT_FILE = "pareto_front.json"
HV_FILE = "hv_history.csv"
RELATIVE_TOLERANCE = 0.01  # the brief's 1 % (section 4, step 4)

OBJECTIVES = ("capex_MUSD", "opex_MUSD_y", "co2e_kg_t")
METRICS = (*OBJECTIVES, "energy_GJ_t", "purity")  # pareto_verification.PRESENTATION_METRICS
MAXIMIZED = frozenset({"purity"})
DERIVED = ("tac_MUSD_y", "tac_USD_t", "capex_grassroots_MUSD", "implied_carbon_price_USD_tCO2e")
SPEARMAN_NOTE = "Spearman rank correlations on the screening and initial-design rows, not on the front"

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
- Every number you write in any text must be a value of the tables (you may round it, keeping fewer digits) or an eval id of a front point. Do no arithmetic of your own: a difference or a percentage may be written only when the tables hold it.
- Each trade-off statement cites the cells it rests on: table, key and the value as the table gives it.
- relations: for a pair of metrics in the "spearman" table, "conflict" when improving one goes with worsening the other, "agree" when they improve together. All metrics are minimized except purity, which is maximized. These correlations come from the screening and initial-design rows, not from the front: say so if you use them. Do not state a pair the table does not hold.
- recommended_eval_id: one eval id of the front's verified points. Weigh the selection's recommended, knee and TAC-minimal points, and say why yours.
Write 2 to 5 short trade-off statements in plain sentences, and a reason of 1 to 3 sentences.
Answer with one JSON object that follows the schema."""


class A3InputError(ValueError):
    """Inputs A3 refuses before any model call."""


# -- tables --------------------------------------------------------------------------


@dataclass(frozen=True)
class Cell:
    table: str
    key: str
    value: float
    is_id: bool = False


@dataclass(frozen=True)
class A3Tables:
    cells: tuple[Cell, ...]
    front_ids: tuple[int, ...]  # the verified points of the front
    spearman: Mapping[str, float | None]  # "a|b" in METRICS order -> value or None
    selection: Mapping[str, Any]
    flags: Mapping[str, Any]  # per point: knee, tac_minimal, at_limit (no number)
    sources: Mapping[str, str]  # file name -> SHA-256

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
    """What :func:`_design_diagnostics` raises where the report's own function raises its
    ``ReportError``."""


def _objective_value(row: Mapping[str, Any], objective_id: str) -> float | None:
    """A row's value of one objective from its ``metrics`` block, or ``None``: a copy of
    ``engine.reference.objective_value``, for :func:`_design_diagnostics`."""
    metrics = row.get("metrics") if isinstance(row, Mapping) else None
    if not isinstance(metrics, Mapping):
        return None
    value = metrics.get(objective_id)
    if value is None or isinstance(value, bool) or not isinstance(value, numbers.Real):
        return None
    try:
        value = float(value)
    except (OverflowError, ValueError):  # an int too large for a float
        return None
    return value if math.isfinite(value) else None


def _relation(a, b):
    """How two tuples compare, each value smaller being better: a copy of the F2 report's
    private helper of the same name, for :func:`_design_diagnostics`."""
    if a == b:
        return "equal"
    if all(x <= y for x, y in zip(a, b, strict=True)):
        return "left"
    if all(x >= y for x, y in zip(a, b, strict=True)):
        return "right"
    return "incomparable"


def _design_diagnostics(rows: Sequence[Mapping], base_case_id: str) -> dict:
    """Correlations and the five-to-three dominance relation on the same measured cohort.

    A3's own copy of the F2 report's ``design_diagnostics`` (amendment 28, 28.2, item 3), so
    that no module that the chain reaches imports the report. It is the original (the
    report module's lines 214 to 259 at 748bc54) line for line; only the helpers' names
    differ (:func:`_converged`, :func:`_objective_value`, :func:`_relation`,
    :data:`METRICS`, which equals ``pareto_verification.PRESENTATION_METRICS``, and
    :class:`_DiagnosticsError`). A stand-in test holds the two equal on the same rows."""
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
    except Exception as error:  # no cohort: the tables then hold no Spearman value
        return {"ids": [], "spearman": {}, "error": f"{type(error).__name__}: {error}"}


def _converged(row: Mapping) -> bool:
    """Stage 1 ok (``evaluator.converged``'s rule: the gate record's status)."""
    gate = row.get("gate") if isinstance(row, Mapping) else None
    return isinstance(gate, Mapping) and gate.get("status") == "ok"


def build_tables(search_folder: Path, rows: Sequence[Mapping], base_case_id: str) -> A3Tables:
    """The tables A3 cites, flattened into cells (module docstring)."""
    folder = Path(search_folder)
    front = _read_front(folder)
    cells: list[Cell] = []

    def add(table: str, key: str, value: Any, is_id: bool = False) -> None:
        if _number(value):
            cells.append(Cell(table, key, float(value), is_id))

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
        values = [
            float((p.get("metrics_verified") or {}).get(name))
            for p in points
            if _number((p.get("metrics_verified") or {}).get(name))
        ]
        if values:
            low, high = min(values), max(values)
            add("ranges", f"{name}.min", low)
            add("ranges", f"{name}.max", high)
            add("ranges", f"{name}.span", high - low)
            if low > 0:
                add("ranges", f"{name}.span_pct_of_min", (high - low) / low * 100.0)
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
    )


# -- the number check ----------------------------------------------------------------

_NUMBER = re.compile(
    r"(?<![\w.])(?<![A-Za-z]-)[-−]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:[eE][-+]?\d+)?"
)
"""A number written in a text: not part of a word or a tag (``CO2e``, ``X-201``)."""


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
    """Whether a written number stands for ``value``: within 1 % relative, or the value
    rounded at the digits written (amendment 6, B-S2 item 6)."""
    number = _parse(written)
    if math.isclose(number, value, rel_tol=RELATIVE_TOLERANCE, abs_tol=0.0):
        return True
    places = _decimals(written)
    return places is not None and round(value, places) == number


def text_problems(text: str, tables: A3Tables, where: str) -> list[str]:
    values = [c.value for c in tables.cells]
    problems = []
    for written in numbers_in(text):
        number = _parse(written)
        if number.is_integer() and int(number) in tables.front_ids:
            continue
        if not any(matches(written, v) for v in values):
            problems.append(f"{where}: the number {written} is not a value of the tables (or an eval id of the front)")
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
        problems.extend(text_problems(text, tables, f"trade-off {i}"))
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


# -- fallback, prompt, output --------------------------------------------------------


def fallback_answer(tables: A3Tables) -> dict[str, Any]:
    """The rules-only text: only table numbers, the point by the selection's rules."""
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
        low, high = tables.cell("ranges", f"{name}.min"), tables.cell("ranges", f"{name}.max")
        if low and high:
            tradeoffs.append(
                {
                    "text": f"On the verified front, {name} runs from {low.value:.6g} to {high.value:.6g}.",
                    "cites": [
                        {"table": "ranges", "key": low.key, "value": low.value},
                        {"table": "ranges", "key": high.key, "value": high.value},
                    ],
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
    return "\n".join(
        [
            "Objectives (minimized): " + ", ".join(OBJECTIVES) + ". Also reported: energy_GJ_t (minimized), purity (maximized).",
            f"Verified front points (eval ids): {', '.join(map(str, tables.front_ids))}.",
            "Point flags (knee, TAC-minimal, constraints at their limit):",
            json.dumps(tables.flags, ensure_ascii=False),
            "Selection: " + json.dumps(to_jsonable(tables.selection), ensure_ascii=False),
            f"Tables (table -> key -> value). The table 'spearman' holds {SPEARMAN_NOTE}.",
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
    """One A3 call on a finished search folder; writes ``a3_tradeoff.json`` and
    ``a3_tradeoff.md`` there (never ``report.md``). Refuses a folder that holds an A3
    output already."""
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
        "format": OUTPUT_FORMAT,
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
    """The checks again on the stored answer (the check command's line 5)."""
    folder = Path(search_folder)
    record = json.loads((folder / OUTPUT_JSON).read_text(encoding="utf-8"))
    tables = build_tables(folder, rows, base_case_id)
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
