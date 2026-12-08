"""The results page of one run: one self-contained HTML file beside the run folder.

The builder reads the files that a run wrote and changes none of them. In the run folder it
reads ``level.json``, whose key ``evidence.L3.search`` names the search folder relative to the
run folder; in the search folder ``pareto_front.json``, ``a3_tradeoff.json``,
``paper_summary.json`` and ``report.md``. It links ``report.md``, ``hv_history.csv`` and
``plots/fronts.html`` relative to the page. A page needs ``level.json`` with that key and a
``pareto_front.json`` with at least one point (else :class:`NoPage`); every other file or key
may be missing or null, and the part that reads it then says which one is not there.

The page has three parts:

1. The verified epsilon-Pareto front: every point of ``pareto_front.json`` (F1's delivered
   set) on its second-solve readings ``metrics_verified``; three pair charts, a
   parallel-coordinates chart with a switch that hides the designs kept only by epsilon,
   range filters and a table.
2. The plain Pareto front: the delivered points that no other delivered point beats (the rule
   of ``front.counts.strict_front_points`` in ``paper_log.front_counts``); three pair charts in
   which the front of each pair is joined by a line, and a table.
3. The report: only text and numbers that the run wrote (``a3_tradeoff.json``,
   ``paper_summary.json``, ``level.json`` and sections of ``report.md``, the last copied
   verbatim); the builder's own words are headings and source lines.

The page loads nothing from the network and holds no network address: the chart script takes
the SVG namespace from the page's own ``svg`` element, and the colon of an address in a text
of the run is written as a character reference (in the data block as a JSON escape), so that
it reads the same and no address stands in the file. The data block escapes ``<``, ``>`` and
``&``, so that no text of the run can close it.

This module imports the standard library alone, so that a page never waits on the import
chain of the search. The constants of the MAS that the page needs are copies:
:data:`OBJECTIVES`, :data:`METRICS` and the words of :data:`CHAIN_LABELS` from
``chain_report``, :data:`CAPEX_LABEL` from ``paper_log``, and :func:`safe_script_data` from
``chain_report._safe_script_data``; ``tests/optim/test_results_page.py`` pins each copy.
"""

from __future__ import annotations

import hashlib
import html
import itertools
import json
import math
import os
import re
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import quote

from . import markdown_html as md

# ------------------------------------------------------------------------- constants of the MAS
OBJECTIVES: tuple[str, ...] = ("capex_MUSD", "opex_MUSD_y", "co2e_kg_t")
"""A copy of ``chain_report.OBJECTIVES``: the three objectives, each minimized."""
METRICS: tuple[str, ...] = (*OBJECTIVES, "energy_GJ_t", "purity")
"""A copy of ``chain_report.METRICS``: the five readings of a delivered point."""
CHAIN_LABELS: dict[str, str] = {
    "capex_MUSD": "CapEx (MUSD)",
    "opex_MUSD_y": "OpEx (MUSD/y)",
    "co2e_kg_t": "CO\u2082e (kg/t product)",
    "energy_GJ_t": "Energy (GJ/t product)",
    "purity": "Product purity (mole fraction)",
}
"""A copy of the words of ``chain_report.LABELS``."""
CAPEX_LABEL = "CapEx, study estimate"
"""A copy of ``paper_log.CAPEX_LABEL``: the words for the CapEx axis in any report or figure."""

# ------------------------------------------------------------------------- the page's own
LABELS: dict[str, str] = {**CHAIN_LABELS, "capex_MUSD": f"{CAPEX_LABEL} (MUSD)"}
"""The page's words for the five readings: those of ``chain_report.LABELS``, with CapEx in the
words of :data:`CAPEX_LABEL` (amendment 235, 235.2 item 3); the tables of report.md keep theirs."""
SHORT: dict[str, str] = {"capex_MUSD": "CapEx", "opex_MUSD_y": "OpEx", "co2e_kg_t": "CO\u2082e"}
DECIMALS: dict[str, int] = {"capex_MUSD": 3, "opex_MUSD_y": 3, "co2e_kg_t": 2, "energy_GJ_t": 2, "purity": 8}
"""The decimals of a reading in the tables and tooltips; purity shows 8 (235.2 item 3)."""
PAIRS: tuple[tuple[str, str], ...] = (
    ("capex_MUSD", "opex_MUSD_y"),
    ("capex_MUSD", "co2e_kg_t"),
    ("opex_MUSD_y", "co2e_kg_t"),
)
TEMPLATE = Path(__file__).with_name("template.html")
SLOT = re.compile(r"\{\{([A-Z0-9_]+)\}\}")
PAGE_SUFFIX = ".results.html"
"""The page of the run folder ``runs/NAME`` is ``runs/NAME.results.html``."""

LEVEL_FILE = "level.json"
SEARCH_KEY = "evidence.L3.search"
RUN_ID_KEY = "evidence.run_ids.search"
FRONT_FILE = "pareto_front.json"
A3_FILE = "a3_tradeoff.json"
SUMMARY_FILE = "paper_summary.json"
REPORT_FILE = "report.md"
LINKED = (REPORT_FILE, "hv_history.csv", "plots/fronts.html")
"""The files of the search folder that the page links (relative to the page)."""

# the sections of report.md that part 3 copies verbatim, and how
DESIGNS_SECTION = "Verified designs"
WEIGHTS_SECTION = "Workbook weights and recommendation rule"
CHOICE_SECTION = "Choice and normalization"
OUTCOMES_SECTION = "Verification and outcomes"
EPSILON_SECTION = "Nearest-rank 95th percentile and linear interpolation"
REPORT_ALL = ("Process basis", "Screening and initial-design diagnostics", "Hypervolume and plots")
REPORT_LINES = ("Front counts (the fields of front.counts)", "Changed front membership.")
SHOWN = {
    *REPORT_ALL,
    DESIGNS_SECTION,
    OUTCOMES_SECTION,
    WEIGHTS_SECTION,
    CHOICE_SECTION,
    EPSILON_SECTION,
    "Values by origin",
    "Choices of the agents",
    "Variables",
    "Energy streams removed by D0",
}
"""The headings of report.md that part 3 shows; 3.8 names the others."""

LEVEL_FIELDS = (
    "level",
    "evidence.L3.phases_with_rows",
    "evidence.L3.converged_rows_with_three_objectives",
    "evidence.L3.stop_rule",
    "evidence.L3.exit",
    "evidence.L4.front_verification",
    "evidence.L4.verified_points",
    "evidence.L4.a3_source",
    "written",
)
"""``prompt_audit_result`` is left out: its words "listed above" point into prompt_audit.txt."""
SUMMARY_FIELDS = (
    "arm",
    "seed",
    "budget",
    "rows",
    "checks",
    "feasible",
    "stop_rule",
    "exit",
    "wall_s",
    "restarts",
    "final_hv",
    "front_size",
    "front.verification",
    "front.verified_points",
    "front.finished",
    "front.counts",
    "front.notes",
    "engine_version",
    "costing",
    "launcher_version",
    "code_commit",
    "code_dirty",
)
"""Left out on purpose: the machine paths ``hv_frame``, ``audit`` and ``light_gate``."""

EPS = "&epsilon;"


class NoPage(Exception):
    """No page for this run: a file or a key that every page needs is missing or unreadable.
    ``kind`` is ``missing`` or ``unreadable``; ``what`` names the file or the key, never a value."""

    def __init__(self, kind: str, what: str) -> None:
        super().__init__(f"{kind}: {what}")
        self.kind = kind
        self.what = what


@dataclass(frozen=True)
class Input:
    """One file of the run as the page read it: ``state`` is ``read``, ``missing`` or
    ``unreadable``; ``data`` the JSON object or the text; ``digest`` the SHA-256 of its bytes."""

    name: str
    state: str
    data: Any = None
    digest: str | None = None


@dataclass(frozen=True)
class RunFiles:
    """What the page reads of one run."""

    run: Path
    search: Path
    level: Input
    front: Input
    a3: Input
    summary: Input
    report: Input
    linked: dict[str, bool]
    points: list[dict[str, Any]]


class _Absent:
    def __repr__(self) -> str:
        return "absent"


ABSENT = _Absent()
"""What :func:`dotted` gives for a key that is not there."""


# ------------------------------------------------------------------------- reading
def read_input(path: Path, name: str, *, as_json: bool = True) -> Input:
    """One file, read once: a JSON object (``as_json``) or a UTF-8 text."""
    if not path.is_file():
        return Input(name, "missing")
    try:
        raw = path.read_bytes()
    except OSError:
        return Input(name, "unreadable")
    digest = hashlib.sha256(raw).hexdigest()
    try:
        text = raw.decode("utf-8-sig")
        data = json.loads(text) if as_json else text
    except (UnicodeDecodeError, ValueError, RecursionError):
        return Input(name, "unreadable", digest=digest)
    if as_json and not isinstance(data, Mapping):
        return Input(name, "unreadable", digest=digest)
    return Input(name, "read", data, digest)


def dotted(record: Any, path: str) -> Any:
    node: Any = record
    for part in path.split("."):
        if not isinstance(node, Mapping) or part not in node:
            return ABSENT
        node = node[part]
    return node


def number(value: Any) -> int | float | None:
    """A finite number that is no bool, else None."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        return value if math.isfinite(value) else None
    except OverflowError:  # an int too large for a float
        return None


def reading(metrics: Mapping[str, Any], key: str) -> int | float | None:
    """A finite number, else None; a purity outside [0, 1] is no physical reading (as in
    chain_report._plots)."""
    value = number(metrics.get(key))
    if key == "purity" and value is not None and not 0 <= value <= 1:
        return None
    return value


def front_points(raw: Any) -> list[dict[str, Any]]:
    """The delivered points of ``pareto_front.json``'s ``points``, on their second-solve
    readings, each marked ``full`` (all three objectives) and ``plain`` (:func:`plain_front`)."""
    if not isinstance(raw, list) or not raw:
        raise NoPage("missing", f"{FRONT_FILE}: points")
    points: list[dict[str, Any]] = []
    seen: set[int] = set()
    for i, item in enumerate(raw):
        where = f"{FRONT_FILE}: points[{i}]"
        if not isinstance(item, Mapping):
            raise NoPage("unreadable", where)
        idx = item.get("eval_id")
        if type(idx) is not int or idx in seen:
            raise NoPage("unreadable", f"{where}.eval_id")
        seen.add(idx)
        metrics = item.get("metrics_verified")
        values = {k: reading(metrics if isinstance(metrics, Mapping) else {}, k) for k in METRICS}
        limits = item.get("at_limit")
        points.append(
            {
                "id": idx,
                "v": values,
                "at_limit": [str(a) for a in limits] if isinstance(limits, list) else [],
                "full": all(values[k] is not None for k in OBJECTIVES),
            }
        )
    plain = set(plain_front(points))
    for p in points:
        p["plain"] = p["id"] in plain
    return points


def read_run(run_folder: str | os.PathLike[str]) -> RunFiles:
    """The files of one run, opened for reading alone; :class:`NoPage` where the page cannot be
    made (no ``level.json`` with ``evidence.L3.search``, no front with a point)."""
    run = Path(run_folder).resolve()
    if not run.is_dir():
        raise NoPage("missing", "the run folder")
    level = read_input(run / LEVEL_FILE, LEVEL_FILE)
    if level.state != "read":
        raise NoPage(level.state, LEVEL_FILE)
    named = dotted(level.data, SEARCH_KEY)
    if not isinstance(named, str) or not named.strip():
        raise NoPage("missing", f"{LEVEL_FILE}: {SEARCH_KEY}")
    search = (run / named).resolve()
    if not search.is_relative_to(run) or not search.is_dir():
        raise NoPage("missing", f"the search folder of {LEVEL_FILE}: {SEARCH_KEY}")
    front = read_input(search / FRONT_FILE, FRONT_FILE)
    if front.state != "read":
        raise NoPage(front.state, FRONT_FILE)
    points = front_points(front.data.get("points"))
    return RunFiles(
        run=run,
        search=search,
        level=level,
        front=front,
        a3=read_input(search / A3_FILE, A3_FILE),
        summary=read_input(search / SUMMARY_FILE, SUMMARY_FILE),
        report=read_input(search / REPORT_FILE, REPORT_FILE, as_json=False),
        linked={name: (search / name).is_file() for name in LINKED},
        points=points,
    )


# ------------------------------------------------------------------------- fronts
def beats(q: Mapping[str, Any], p: Mapping[str, Any], keys: Sequence[str]) -> bool:
    """Plain Pareto dominance, all minimized: at least as good in every key, better in one."""
    return all(q[k] <= p[k] for k in keys) and any(q[k] < p[k] for k in keys)


def plain_front(points: Sequence[Mapping[str, Any]]) -> list[int]:
    """The ids of the plain Pareto points among ``points`` (the rule of
    ``paper_log.front_counts``, ``strict_front_points``): of the points with all three
    objectives, those that no other such point beats; two equal points both stay."""
    full = [p for p in points if all(p["v"][k] is not None for k in OBJECTIVES)]
    return [p["id"] for p in full if not any(beats(q["v"], p["v"], OBJECTIVES) for q in full)]


def pair_front(points: Sequence[Mapping[str, Any]], kx: str, ky: str) -> list[int]:
    """The ids that no other of ``points`` beats in the two objectives, ordered along kx."""
    keys = (kx, ky)
    front = [p for p in points if not any(beats(q["v"], p["v"], keys) for q in points)]
    return [p["id"] for p in sorted(front, key=lambda p: (p["v"][kx], p["v"][ky]))]


# ------------------------------------------------------------------------- html bits
def esc(value: Any) -> str:
    return html.escape(str(value), quote=True)


def show(value: Any) -> str:
    """One value as report.md writes it: numbers to 12 significant digits, lists joined. Null
    (a value that is not known, or a limit that does not apply) shows as a dash."""
    if value is None:
        return "\u2014"
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return f"{value:.12g}"
    if isinstance(value, list):
        return ", ".join(show(v) for v in value) if value else "none"
    if isinstance(value, Mapping):
        return ", ".join(f"{k} = {show(v)}" for k, v in value.items())
    return str(value)


def cite_texts(values: Sequence[Any]) -> list[str]:
    """The cited values of one A3 item as text. Numbers get 6 significant digits, as
    a3_tradeoff.render_markdown writes them, and more digits where two different numbers of
    the item would otherwise read the same."""
    nums = [(i, v) for i, v in enumerate(values) if number(v) is not None]
    texts: dict[int, str] = {}
    for sig in range(6, 18):
        texts = {i: f"{v:.{sig}g}" for i, v in nums}
        if not any(texts[i] == texts[j] and a != b for (i, a), (j, b) in itertools.combinations(nums, 2)):
            break
    return [texts[i] if i in texts else show(v) for i, v in enumerate(values)]


def fixed(value: Any, decimals: int) -> str:
    return "unavailable" if value is None else f"{value:,.{decimals}f}"


def short_number(value: float) -> str:
    """Three significant figures with fixed decimals: 4.29, 4.20, 817."""
    decimals = max(0, 2 - math.floor(math.log10(abs(value)))) if value else 0
    return f"{value:,.{decimals}f}"


def table(head: Sequence[str], rows: Iterable[Sequence[str]], numeric: Sequence[bool] = ()) -> str:
    """A table of cells that are HTML already."""
    th = "".join(f"<th>{h}</th>" for h in head)
    body = []
    for row in rows:
        cells = []
        for j, cell in enumerate(row):
            cls = ' class="num"' if j < len(numeric) and numeric[j] else ""
            cells.append(f"<td{cls}>{cell}</td>")
        body.append("<tr>" + "".join(cells) + "</tr>")
    return f'<div class="tbl"><table><thead><tr>{th}</tr></thead><tbody>{"".join(body)}</tbody></table></div>'


def field_table(record: Mapping[str, Any], fields: Sequence[str]) -> str:
    rows = []
    for path in fields:
        value = dotted(record, path)
        if path == "front.counts" and isinstance(value, Mapping):
            rows += [(f"<code>front.counts.{esc(k)}</code>", esc(show(v))) for k, v in value.items()]
        elif path == "front.notes" and isinstance(value, list):
            rows += [(f"<code>front.notes[{i}]</code>", esc(show(v))) for i, v in enumerate(value)]
        else:
            rows.append((f"<code>{esc(path)}</code>", esc(value if value is ABSENT else show(value))))
    return table(("Field", "Value"), rows)


def key_svg(kind: str) -> str:
    mark = {
        "plain": '<circle cx="14" cy="7" r="5" class="pt-plain"/>',
        "eps": '<circle cx="14" cy="7" r="4.5" class="pt-eps"/>',
    }[kind]
    return f'<svg viewBox="0 0 28 14" aria-hidden="true">{mark}</svg>'


def safe_script_data(value: Any) -> str:
    """JSON that cannot close its script block: a copy of ``chain_report._safe_script_data``."""
    return (
        json.dumps(value, ensure_ascii=True, allow_nan=False, separators=(",", ":"))
        .replace("<", r"\u003c")
        .replace(">", r"\u003e")
        .replace("&", r"\u0026")
    )


def no_address(page_html: str) -> str:
    """HTML in which no network address stands: the colon of ``://`` as a character reference,
    which a browser reads as the colon."""
    return page_html.replace("://", "&#58;//")


def no_address_json(data: str) -> str:
    """The data block's JSON with the colon of ``://`` as a JSON escape: ``://`` stands only in a
    string of JSON, where the escape reads as the colon."""
    return data.replace("://", "\\u003a//")


def no_record(container: Mapping[str, Any], key: str, path: str) -> str:
    """The words for a key of ``pareto_front.json`` that holds no object: not there, or null."""
    if key not in container:
        return f"<code>{path}</code> is not in <code>{FRONT_FILE}</code>"
    held = "null" if container[key] is None else "not an object"
    return f"<code>{path}</code> in <code>{FRONT_FILE}</code> is {held}"


def not_there(item: Input, where: str = "the search folder") -> str:
    """The source line of an input that the page could not use."""
    if item.state == "missing":
        return f"<code>{esc(item.name)}</code> is not in {where}."
    form = "a JSON object" if item.name.endswith(".json") else "UTF-8 text"
    return f"<code>{esc(item.name)}</code> in {where} could not be read as {form}."


def link_base(search: Path, page: Path) -> str:
    """The search folder relative to the page's folder, as the start of a link ("" where the two
    are one folder); a file URI where no relative path exists (another drive)."""
    try:
        relative = os.path.relpath(search, page.parent)
    except ValueError:
        return search.as_uri() + "/"
    relative = Path(relative).as_posix()
    return "" if relative == "." else quote(relative) + "/"


# ------------------------------------------------------------------------- the parts
def header(files: RunFiles) -> str:
    def item(record: Any, path: str, file: str) -> str:
        value = dotted(record, path)
        if value is ABSENT:
            return f": <code>{esc(path)}</code> is not in <code>{esc(file)}</code>"
        return f" <code>{esc(show(value))}</code>"

    search_id = files.front.data.get("search_id")
    if isinstance(search_id, str) and search_id:
        more = "&hellip;" if len(search_id) > 12 else ""
        search = f' <code title="{esc(search_id)}">{esc(search_id[:12])}{more}</code>'
    else:
        search = f": <code>search_id</code> is not in <code>{FRONT_FILE}</code>"
    return (
        "<header><h1>Search results</h1>"
        f'<p class="sub">Run folder <code>{esc(files.run.name)}</code> &middot; level'
        f"{item(files.level.data, 'level', LEVEL_FILE)} &middot; search run"
        f"{item(files.level.data, RUN_ID_KEY, LEVEL_FILE)} &middot; search{search}</p>"
        f'<nav aria-label="Parts"><a href="#part1">1. {EPS}-Pareto front</a>'
        '<a href="#part2">2. Plain Pareto front</a><a href="#part3">3. Report</a></nav></header>'
    )


def epsilon_lines(selection: Mapping[str, Any]) -> str:
    """The chips of F1's epsilon of each objective (``selection.estimator_disclosure``)."""
    key = "selection.estimator_disclosure"
    disclosure = selection.get("estimator_disclosure")
    if not isinstance(disclosure, Mapping):
        return f'<p class="src">{no_record(selection, "estimator_disclosure", key)}.</p>'
    objectives = dotted(disclosure, "components.objectives")
    objectives = objectives if isinstance(objectives, Mapping) else {}
    counts = {v.get("count") for v in objectives.values() if isinstance(v, Mapping)}
    count = counts.pop() if len(counts) == 1 else None
    pairs = f" of {count} paired solves" if type(count) is int else ""
    chips = [f"<span>{EPS}, nearest-rank 95th percentile{esc(pairs)}:</span>"]
    nulls = []
    for k in OBJECTIVES:
        entry = objectives.get(k)
        width = number(entry.get("nearest_rank")) if isinstance(entry, Mapping) else None
        if width is None:
            nulls.append(f"<code>{key}.components.objectives.{esc(k)}.nearest_rank</code>")
            continue
        unit = LABELS[k].split("(", 1)[1].rstrip(")")
        chips.append(f"<span>{esc(SHORT[k])} {esc(short_number(width))} {esc(unit)}</span>")
    out = [f'<div class="chips">{"".join(chips)}</div>']
    status = disclosure.get("status")
    if status != "complete":
        reason = disclosure.get("reason")
        why = f" (<code>reason</code>: <code>{esc(show(reason))}</code>)" if reason is not None else ""
        out.append(
            f'<p class="src"><code>{key}.status</code> in <code>{FRONT_FILE}</code>: '
            f"<code>{esc(show(status))}</code>{why}.</p>"
        )
    if nulls:
        out.append(f'<p class="src">No number in <code>{FRONT_FILE}</code>: {", ".join(nulls)}.</p>')
    return "".join(out)


def labels(selection: Mapping[str, Any], points: Sequence[Mapping[str, Any]]) -> tuple[list[int], str]:
    """The labelled designs (``selection.extreme_ids``: the lowest value of each objective) and
    the line that says so; where the key is missing, the lowest values of these designs."""
    known = {p["id"] for p in points}
    full = [p for p in points if p["full"]]
    extremes = selection.get("extreme_ids")
    given = isinstance(extremes, Mapping)
    named: dict[int, list[str]] = {}
    for k in OBJECTIVES:
        if given:
            listed = extremes.get(k)
            ids = [i for i in listed if type(i) is int and i in known] if isinstance(listed, list) else []
        else:
            ids = [min(full, key=lambda p: p["v"][k])["id"]] if full else []
        for i in ids:
            named.setdefault(i, []).append(SHORT[k])
    key = "selection.extreme_ids"
    source = f"(<code>{key}</code>)" if given else f"(computed here: {no_record(selection, 'extreme_ids', key)})"
    if not named:
        return [], f"No design is labelled {source}."
    marks = "; ".join(f"{i} ({esc(', '.join(ks))})" for i, ks in named.items())
    return list(named), f"Labels mark the design of the lowest value of each objective: {marks} {source}."


def part1_intro(files: RunFiles, selection: Mapping[str, Any], labelled_text: str) -> str:
    points = files.points
    n = len(points)
    n_plain = sum(1 for p in points if p["plain"])
    n_eps = sum(1 for p in points if p["full"]) - n_plain
    status = selection.get("status")
    if isinstance(status, str):
        state = f"status <code>{esc(status)}</code>"
    else:
        state = f"<code>selection.status</code> is not in <code>{FRONT_FILE}</code>"
    out = [
        f'<p class="lead">All {n} designs here are the front that F1 delivered ({state}). Each was solved '
        "a second time, cold from the base case, and is delivered when that solve converges and keeps "
        f"every limit within its tolerance {EPS}<sub>g</sub>. A design leaves this front only when another "
        "checked design is better in all three objectives, each by more than that objective's tolerance "
        f"{EPS}. So this is an <strong>{EPS}-Pareto front</strong>, not an exact Pareto front: {n_plain} of "
        f"the {n} designs form the plain Pareto front (part 2), and the other {n_eps} stay because of "
        f"{EPS}.</p>",
        epsilon_lines(selection),
        '<p class="small">Values of the second solve (<code>metrics_verified</code> in '
        f"<code>{FRONT_FILE}</code>). {labelled_text}</p>",
    ]
    lacking = [str(p["id"]) for p in points if not p["full"]]
    if lacking:
        out.append(
            '<p class="small">Not in the pair charts (<code>metrics_verified</code> holds no finite reading of '
            f"each objective): designs {', '.join(lacking)}.</p>"
        )
    return "".join(out)


def points_table(points: Sequence[Mapping[str, Any]], extra: Sequence[tuple[str, Callable[[Any], str]]] = ()) -> str:
    head = ["Design", *(esc(LABELS[k]) for k in METRICS), *(esc(h) for h, _ in extra), "At limit"]
    rows = []
    for p in sorted(points, key=lambda p: p["id"]):
        cells = [str(p["id"]), *(fixed(p["v"][k], DECIMALS[k]) for k in METRICS)]
        cells += [esc(fn(p)) for _, fn in extra]
        cells.append(esc(", ".join(p["at_limit"]) or "none"))
        rows.append(cells)
    return table(head, rows, [True] * (1 + len(METRICS)))


def count_check(summary: Input, n_plain: int) -> str:
    """The page's count of the plain set beside ``front.counts.strict_front_points``."""
    if summary.state != "read":
        return f'<p class="small">{not_there(summary)}</p>'
    key = "front.counts.strict_front_points"
    value = dotted(summary.data, key)
    if type(value) is not int:
        return f'<p class="small"><code>{SUMMARY_FILE}</code> holds no number at <code>{key}</code>.</p>'
    return (
        f'<p class="small"><code>{SUMMARY_FILE}</code> gives <code>{key}</code> = {value}; '
        f"this page counts {n_plain}.</p>"
    )


def files_line(files: RunFiles, base: str) -> str:
    """The links to the files of the search folder, or the line that says which is not there."""
    links = [
        f'<a href="{esc(base + quote(name))}"><code>{esc(name)}</code></a>' for name in LINKED if files.linked[name]
    ]
    parts = [f"Files of the search folder: {', '.join(links)}."] if links else []
    parts += [f"<code>{esc(name)}</code> is not in the search folder." for name in LINKED if not files.linked[name]]
    return '<p class="src">' + " ".join(parts) + "</p>"


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _records(value: Any) -> list[Mapping[str, Any]]:
    return [v for v in value if isinstance(v, Mapping)] if isinstance(value, list) else []


def a3_lines(a3: Input) -> list[str]:
    """3.1: the trade-off text of A3, laid out as ``a3_tradeoff.render_markdown`` writes it."""
    out = ["<h3>3.1 Trade-offs (A3)</h3>"]
    if a3.state != "read":
        return [*out, f'<p class="src">{not_there(a3)}</p>']
    record = a3.data
    answer = _mapping(record.get("answer"))
    call = show(record.get("call_id"))
    if record.get("source") == "llm":
        source = f"model (call {call})"
    else:
        source = f"rules-only fallback ({show(record.get('fallback_reason'))}; call {call})"
    out.append(f'<p class="src">From <code>{A3_FILE}</code>, as in <code>a3_tradeoff.md</code>.</p>')
    out.append(f"<p>Source: {esc(source)}.</p>")
    out.append(f"<p>Recommended point: eval {esc(show(answer.get('recommended_eval_id')))}.</p>")
    out.append("<h4>Trade-offs</h4><ul>")
    for item in _records(answer.get("tradeoffs")):
        listed = _records(item.get("cites"))
        texts = cite_texts([c.get("value") for c in listed])
        cites = "; ".join(
            f"{show(c.get('table'))}/{show(c.get('key'))} = {text}" for c, text in zip(listed, texts)
        )
        out.append(f'<li>{esc(show(item.get("text")))}<span class="cites">({esc(cites)})</span></li>')
    out.append("</ul>")
    relations = _records(answer.get("relations"))
    if relations:
        out.append(f"<h4>Relations ({esc(show(record.get('spearman_note')))})</h4><ul>")
        out += [
            f"<li>{esc(show(r.get('a')))} and {esc(show(r.get('b')))}: {esc(show(r.get('direction')))}</li>"
            for r in relations
        ]
        out.append("</ul>")
    out.append(f"<h4>Reason</h4><p>{esc(show(answer.get('reason')))}</p>")
    return out


def no_section(title: str) -> str:
    return f'<p class="src"><code>{REPORT_FILE}</code> has no section "{esc(title)}".</p>'


def report_part(files: RunFiles, base: str) -> str:
    out = [files_line(files, base), *a3_lines(files.a3)]
    report_md = files.report.data if files.report.state == "read" else None

    # 3.2 the pick of the workbook weights, verbatim from report.md
    out.append("<h3>3.2 Recommendation by the workbook weights</h3>")
    if report_md is None:
        out.append(f'<p class="src">{not_there(files.report)}</p>')
    else:
        out.append(
            f'<p class="src">From <code>{REPORT_FILE}</code>: the opening of "{DESIGNS_SECTION}", '
            f'"{esc(WEIGHTS_SECTION)}" and "{esc(CHOICE_SECTION)}".</p>'
        )
        designs = md.md_section(report_md, DESIGNS_SECTION)
        out.append(no_section(DESIGNS_SECTION) if designs is None else md.md_to_html(md.md_opening(designs), base))
        weights = md.md_section(report_md, WEIGHTS_SECTION)
        out.append(no_section(WEIGHTS_SECTION) if weights is None else md.md_to_html(weights, base))
        choice = md.md_section(report_md, CHOICE_SECTION)
        if choice is None:
            out.append(no_section(CHOICE_SECTION))
        else:
            out.append(f"<details><summary>{esc(CHOICE_SECTION)}</summary>{md.md_to_html(choice, base)}</details>")

    # 3.3 how the run ended
    out.append("<h3>3.3 Run outcome</h3>")
    out.append(f'<p class="src">From <code>{LEVEL_FILE}</code> of the run folder.</p>')
    out.append(field_table(files.level.data, LEVEL_FIELDS))
    summary = files.summary
    if summary.state != "read":
        out.append(f'<p class="src">{not_there(summary)}</p>')
    else:
        out.append(f'<p class="src">From <code>{SUMMARY_FILE}</code>.</p>')
        out.append(field_table(summary.data, SUMMARY_FIELDS))
        limits = _records(summary.data.get("use_beside_limits"))
        if limits:
            out.append(
                f'<h4>Use beside limits</h4><p class="src">From <code>{SUMMARY_FILE}</code>, key '
                "<code>use_beside_limits</code>.</p>"
            )
            rows = (
                (esc(show(u.get("what"))), esc(show(u.get("use"))), esc(show(u.get("limit"))), esc(show(u.get("unit"))))
                for u in limits
            )
            out.append(table(("What", "Use", "Limit", "Unit"), rows, (False, True, True, False)))

    if report_md is None:
        return "\n".join(out)

    # 3.4 verification and outcomes, verbatim from report.md
    out.append("<h3>3.4 Verification and outcomes</h3>")
    out.append(
        f'<p class="src">From <code>{REPORT_FILE}</code>, section "{OUTCOMES_SECTION}": its opening, the front '
        f'counts, and the first table of "{esc(EPSILON_SECTION)}".</p>'
    )
    outcomes = md.md_section(report_md, OUTCOMES_SECTION)
    out.append(no_section(OUTCOMES_SECTION) if outcomes is None else md.md_to_html(md.md_opening(outcomes), base))
    out.append(md.md_to_html(md.md_lines(report_md, REPORT_LINES), base))
    eps = md.md_section(report_md, EPSILON_SECTION)
    if eps is None:
        out.append(no_section(EPSILON_SECTION))
    else:
        out.append(f"<h4>{esc(EPSILON_SECTION)}</h4>" + md.md_to_html(md.md_through_first_table(eps), base))

    # 3.5 to 3.7 whole sections, verbatim
    for n, title in enumerate(REPORT_ALL, 5):
        out.append(f"<h3>3.{n} {esc(title)}</h3>")
        body = md.md_section(report_md, title)
        if body is None:
            out.append(no_section(title))
        else:
            out.append(f'<p class="src">From <code>{REPORT_FILE}</code>, section "{esc(title)}".</p>')
            out.append(md.md_to_html(body, base))

    # 3.8 what else report.md holds
    rest = [h for h in md.md_headings(report_md) if h not in SHOWN]
    if rest:
        out.append(f"<h3>3.{5 + len(REPORT_ALL)} Further sections of {REPORT_FILE}</h3>")
        out.append(f'<p class="src">In <a href="{esc(base)}{REPORT_FILE}"><code>{REPORT_FILE}</code></a>:</p>')
        out.append("<ul>" + "".join(f"<li>{esc(h)}</li>" for h in rest) + "</ul>")
    return "\n".join(out)


def footer(files: RunFiles) -> str:
    read = [i for i in (files.level, files.front, files.a3, files.summary, files.report) if i.state == "read"]
    return (
        "<footer>Built by <code>sketch2sim.optim.results_page</code> from these files of the run (SHA-256, "
        "first 12 hex digits): " + "; ".join(f"{esc(i.name)} {i.digest[:12]}" for i in read if i.digest) + ".</footer>"
    )


# ------------------------------------------------------------------------- the page
def page_data(points: Sequence[Mapping[str, Any]], pairs: Sequence[Mapping[str, Any]], labelled: Sequence[int]) -> dict:
    """The object of the data block that the chart script draws."""
    return {
        "objectives": OBJECTIVES,
        "metrics": METRICS,
        "labels_plain": LABELS,
        "short": SHORT,
        "decimals": DECIMALS,
        "points": list(points),
        "pairs": list(pairs),
        "labelled": list(labelled),
    }


def render(files: RunFiles, page: Path, template: str) -> str:
    """The page's text: the template with every slot filled."""
    points = files.points
    selection = _mapping(files.front.data.get("selection"))
    n = len(points)
    plain_points = [p for p in points if p["plain"]]
    n_plain = len(plain_points)
    n_eps = sum(1 for p in points if p["full"]) - n_plain
    pairs = [{"kx": kx, "ky": ky, "front": pair_front(plain_points, kx, ky)} for kx, ky in PAIRS]
    labelled, labelled_text = labels(selection, points)
    base = link_base(files.search, page)
    complete = sum(1 for p in points if all(p["v"][k] is not None for k in METRICS))
    pair_titles = [f"({'abc'[i]}) {SHORT[kx]} vs {SHORT[ky]}" for i, (kx, ky) in enumerate(PAIRS)]

    def member(front: list[int]) -> Callable[[Any], str]:
        return lambda p: "yes" if p["id"] in front else "no"

    p2_extra = tuple((f"Front of {title}", member(pair["front"])) for title, pair in zip(pair_titles, pairs))
    slots = {
        "HEADER": header(files),
        "P1_BADGE": f"{n} designs",
        "P1_INTRO": part1_intro(files, selection, labelled_text),
        "P1_LEGEND": (
            f'<span class="key">{key_svg("plain")}Plain Pareto ({n_plain})</span>'
            f'<span class="key">{key_svg("eps")}Kept only by {EPS} ({n_eps})</span>'
        ),
        "P1_COVERAGE": (
            f"<p>{complete} of {n} verified subjects have all five finite, physically valid readings for "
            "parallel coordinates.</p>"
        ),
        "P1_SWITCH": f"Show the {n_eps} designs kept only by {EPS} (off: the plain Pareto front alone)",
        "P1_TABLE": (
            f"<details><summary>Table of the {n} delivered designs</summary>"
            + points_table(points, (("Plain Pareto", lambda p: "yes" if p["plain"] else "no"),))
            + "</details>"
        ),
        "P2_BADGE": f"{n_plain} designs",
        "P2_INTRO": (
            f'<p class="lead">{n_plain} of the {n} delivered designs: no other delivered design is at least '
            "as good in all three objectives and better in one (values of the second solve; the rule of "
            "<code>front.counts.strict_front_points</code>). In each chart the filled designs, joined by "
            f"the line, are those that no other of these {n_plain} designs beats in the chart's two "
            "objectives; a hollow design is beaten in that pair and stays on the front through the third "
            "objective.</p>" + count_check(files.summary, n_plain)
        ),
        "P2_TABLE": (
            f"<details><summary>Table of the {n_plain} plain Pareto designs</summary>"
            + points_table(plain_points, p2_extra)
            + "</details>"
        ),
        "REPORT": report_part(files, base),
        "FOOTER": footer(files),
    }
    wanted = set(SLOT.findall(template))
    if wanted != {*slots, "DATA"}:
        raise ValueError("the template's slots and the builder's differ")
    data = no_address_json(safe_script_data(page_data(points, pairs, labelled)))
    filled = {name: no_address(text) for name, text in slots.items()}
    return SLOT.sub(lambda m: data if m.group(1) == "DATA" else filled[m.group(1)], template)


def build_page(run_folder: str | os.PathLike[str], page: str | os.PathLike[str]) -> str:
    """The text of the page of ``run_folder`` for its place ``page`` (the links start there);
    :class:`NoPage` where the run gives no page. Writes nothing."""
    files = read_run(run_folder)
    return render(files, Path(page).resolve(), TEMPLATE.read_text(encoding="utf-8"))
