"""The results page of one run: one self-contained HTML file beside the run folder.

The builder reads the files that a run wrote, each as UTF-8, and changes none of them. In the
run folder it reads ``level.json``, whose key ``evidence.L3.search`` names the search folder
relative to the run folder; in the search folder ``pareto_front.json``, ``a3_tradeoff.json``,
``paper_summary.json`` and ``report.md``. It links ``report.md``, ``hv_history.csv`` and
``plots/fronts.html`` relative to the page, each only where it stands. A page needs
``level.json`` with that key and a ``pareto_front.json`` with at least one point that counts
(:func:`front_points`; else :class:`NoPage`). Every other file may be missing, unreadable or of
a wrong type, as a whole or in a part, and the part of the page that reads it then says which
file or key is not there. In the builder's own text and tables a value that is null or not
known shows as a dash; the chart script keeps the template's word ``unavailable``.

The page has three parts:

1. The verified epsilon-Pareto front: the points of ``pareto_front.json`` (F1's delivered set)
   that count, on the readings of their verify solve, ``metrics_verified``; three pair charts,
   a parallel-coordinates chart with a switch that hides the designs that are not plain Pareto,
   range filters and a table.
2. The plain Pareto front: the points that no other point beats (the rule of
   ``front.counts.strict_front_points`` in ``paper_log.front_counts``); three pair charts in
   which the front of each pair among these points is joined by a line, and a table.
3. The report: only text and numbers that the run wrote (``a3_tradeoff.json``,
   ``paper_summary.json``, ``level.json`` and sections of ``report.md``, the last copied
   verbatim), a value of a JSON file under its key; the builder's own words are headings and
   source lines.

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
from pathlib import Path, PureWindowsPath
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
A3_FIELDS = ("source", "fallback_reason", "call_id", "answer.recommended_eval_id")
"""The fields of ``a3_tradeoff.json`` that 3.1 shows under their keys, in the order of
``a3_tradeoff.render_markdown``."""
RELATION_KEYS = ("a", "b", "direction")
LIMIT_KEYS = ("what", "use", "limit", "unit")

EPS = "&epsilon;"
DASH = "\u2014"
"""The mark of a value that is null or not known, as report.md writes it."""
NOT_TEXT = re.compile(r"[\ud800-\udfff\x00]")
"""A lone surrogate, which a JSON text may escape and UTF-8 cannot write, and the character of the
code 0, which no HTML text holds: the page holds U+FFFD in their place."""
SAFE_ID = 2**53 - 1
"""The largest absolute value of an ``eval_id`` that counts: the page's script reads ids as numbers."""

# ------------------------------------------------------------------------- the fixed sentences
# The fixed sentences of parts 1 and 2: the template's sentences with the corrected words of
# amendment 237 (237.6), each with its form for a count of 1 where it has one; part1_lead,
# part2_lead, counted and epsilon_lines choose the forms. A change of their words is a change
# here and in the tests of the fixed sentences in tests/optim/test_results_page.py.
PART1_ALL = "All {n} designs here are the front that F1 delivered ({state})."
PART1_ONE = "The 1 design here is the front that F1 delivered ({state})."
PART1_SOLVE = (
    "{who} was solved once more to verify it, cold from the base case, and is delivered only if this verify "
    "solve converges and breaks no limit by more than its tolerance {eps}<sub>g</sub>."
)
"""The second sentence of part 1: ``{who}`` is ``Each``, or ``It`` where the front has one design."""
PART1_RULE = (
    "A design is not on this front when another delivered design is better in all three objectives, each by "
    "more than that objective's tolerance {eps}."
)
PART1_SOME_PLAIN = (
    "So this is an <strong>{eps}-Pareto front</strong>, not an exact Pareto front: {n_plain} of the {n} designs "
    "{form} the plain Pareto front (part 2), and the other {n_eps} {stay} by the {eps} rule above."
)
"""The last sentence of part 1 where a design is not plain: ``{form}`` is ``forms`` where one design
is plain, else ``form``; ``{stay}`` is ``stays`` where one is not, else ``stay``."""
PART1_ALL_PLAIN = (
    "So this is an <strong>{eps}-Pareto front</strong>; here all {n} designs also form the plain Pareto front "
    "(part 2)."
)
PART1_ONE_PLAIN = (
    "So this is an <strong>{eps}-Pareto front</strong>; here the 1 design is also the plain Pareto front (part 2)."
)
PART1_VALUES = "Values of the verify solve (<code>metrics_verified</code> in <code>{file}</code>)."
PART1_NOT_PLAIN = "Not plain Pareto, kept by the {eps} rule ({n_eps})"
"""The second entry of the legend of part 1; the first is ``Plain Pareto (N)``."""
PART1_SWITCH = "Show the designs that are not plain Pareto (off: the plain Pareto front alone)"
PAIRS_MANY = " of the differences in {k} usable pairs"
PAIRS_ONE = " of the difference in 1 usable pair"
"""The words of the first chip on the one count of the pairs (left out where there is no such count)."""
PART2_SOME = "{n_plain} of the {n} delivered designs"
PART2_ONE = "The 1 delivered design"
PART2_FIRST = (
    "{who}: no other delivered design is at least as good in all three objectives and better in one (values of "
    "the verify solve; the rule of <code>front.counts.strict_front_points</code>)."
)
PART2_CHARTS = (
    "In each chart the filled designs, joined by the line, are those that no other of these {n_plain} designs "
    "beats in the chart's two objectives; a hollow design is beaten in that pair and stays on the front through "
    "the third objective."
)
PART2_CHARTS_ONE = "In each chart this design is filled."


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
    """What the page reads of one run. ``name`` is the run folder's name as the command gave it
    (a link or a junction keeps its own), ``run`` and ``search`` the folders resolved, and
    ``search_link`` the search folder under the run folder as given: the page's links start
    there. ``points`` are the points that count (:func:`front_points`), ``entries`` the number
    of entries of the list ``points`` of ``pareto_front.json``."""

    name: str
    run: Path
    search: Path
    search_link: Path
    level: Input
    front: Input
    a3: Input
    summary: Input
    report: Input
    linked: dict[str, bool]
    points: list[dict[str, Any]]
    entries: int


class _Absent:
    def __repr__(self) -> str:
        return "absent"


ABSENT = _Absent()
"""What :func:`dotted` gives for a key that is not there."""


# ------------------------------------------------------------------------- reading
def read_input(path: Path, name: str, *, as_json: bool = True) -> Input:
    """One file, read once as UTF-8 (a byte order mark is allowed): a JSON object (``as_json``)
    or a text."""
    try:
        if not path.exists():
            return Input(name, "missing")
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
    """A finite number that is no bool, else None: the test of every number that the page
    formats, so that none raises."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        return value if math.isfinite(value) else None
    except OverflowError:  # an int too large for a float
        return None


def whole(value: Any) -> int | None:
    """An int that is no bool and that a float holds (:func:`number`), else None."""
    return value if type(value) is int and number(value) is not None else None


def reading(metrics: Mapping[str, Any], key: str) -> int | float | None:
    """A finite number, else None; a purity outside [0, 1] is no physical reading (as in
    chain_report._plots)."""
    value = number(metrics.get(key))
    if key == "purity" and value is not None and not 0 <= value <= 1:
        return None
    return value


def front_points(raw: Any) -> tuple[list[dict[str, Any]], int]:
    """The points of ``pareto_front.json``'s ``points`` that count, each on the readings of its
    verify solve and marked ``plain`` (:func:`plain_front`), and the number of entries of the list.
    A point counts where four things hold: it is an object; its ``eval_id`` is an int and no
    bool, of an absolute value of at most :data:`SAFE_ID`; it is the first entry of the list
    with that id (whether or not that first entry counts); and ``metrics_verified`` holds a
    finite reading of each objective. An entry that does not count is on no chart, in no table
    and not in the data block, so that no id stands twice there. A reading of energy or purity
    that is no finite number (purity also one outside [0, 1]) is None, and so is ``at_limit``
    where it is no list (it is not known); an entry of that list that is no text is written as
    :func:`show` writes a value of a run. :class:`NoPage` where the list is not there or no point
    counts."""
    if raw is None:
        raise NoPage("missing", f"{FRONT_FILE}: points")
    if not isinstance(raw, list):
        raise NoPage("unreadable", f"{FRONT_FILE}: points")
    points: list[dict[str, Any]] = []
    seen: set[int] = set()
    for item in raw:
        if not isinstance(item, Mapping):
            continue
        idx = item.get("eval_id")
        if type(idx) is not int or abs(idx) > SAFE_ID or idx in seen:
            continue
        seen.add(idx)
        metrics = item.get("metrics_verified")
        values = {k: reading(metrics, k) for k in METRICS} if isinstance(metrics, Mapping) else {}
        if any(values.get(k) is None for k in OBJECTIVES):
            continue
        limits = item.get("at_limit")
        named = [show(a) for a in limits] if isinstance(limits, list) else None
        points.append({"id": idx, "v": values, "at_limit": named})
    if not points:
        raise NoPage("missing", f"{FRONT_FILE}: points")
    plain = set(plain_front(points))
    for p in points:
        p["plain"] = p["id"] in plain
    return points, len(raw)


def relative_path(text: str) -> bool:
    """Whether ``text`` is a relative path: no NUL character (no path holds one), no drive, no
    leading ``/`` or ``\\``, and no part ``..``."""
    if "\x00" in text or text.startswith(("/", "\\")) or PureWindowsPath(text).drive:
        return False
    return ".." not in re.split(r"[\\/]", text)


def search_folder(run: Path, level: Mapping[str, Any]) -> Path:
    """The search folder that ``evidence.L3.search`` of ``level.json`` names. The text is checked
    first, before any call of the file system: a relative path (:func:`relative_path`, both
    kinds of slash), so that a value with a drive, a leading slash or a part ``..`` is never
    opened. Then the run folder and the value joined to it are resolved the same way, so that
    a run folder under a junction passes, and the value must name a folder inside the run
    folder, not the run folder itself. :class:`NoPage` names the key, never its value:
    ``unreadable`` for a value that is no such path or where a path call fails, ``missing``
    where no folder stands at that place."""
    where = f"{LEVEL_FILE}: {SEARCH_KEY}"
    named = dotted(level, SEARCH_KEY)
    if named is ABSENT or named is None:
        raise NoPage("missing", where)
    if not isinstance(named, str) or not named.strip() or not relative_path(named):
        raise NoPage("unreadable", where)
    try:
        base = run.resolve()
        search = (base / named).resolve()
        inside = search != base and search.is_relative_to(base)
        there = inside and search.is_dir()
    except (OSError, ValueError):
        raise NoPage("unreadable", where) from None
    if not inside:
        raise NoPage("unreadable", where)
    if not there:
        raise NoPage("missing", f"the search folder of {where}")
    return search


def read_run(run_folder: str | os.PathLike[str]) -> RunFiles:
    """The files of one run, opened for reading alone; :class:`NoPage` where the page cannot be
    made (no ``level.json`` with ``evidence.L3.search``, no front with a point that counts)."""
    given = Path(os.path.abspath(run_folder))
    try:
        run = given.resolve()
    except (OSError, ValueError):
        raise NoPage("missing", "the run folder") from None
    if not run.is_dir():
        raise NoPage("missing", "the run folder")
    level = read_input(run / LEVEL_FILE, LEVEL_FILE)
    if level.state != "read":
        raise NoPage(level.state, LEVEL_FILE)
    search = search_folder(run, level.data)
    front = read_input(search / FRONT_FILE, FRONT_FILE)
    if front.state != "read":
        raise NoPage(front.state, FRONT_FILE)
    points, entries = front_points(front.data.get("points"))
    return RunFiles(
        name=given.name,
        run=run,
        search=search,
        search_link=given / search.relative_to(run),
        level=level,
        front=front,
        a3=read_input(search / A3_FILE, A3_FILE),
        summary=read_input(search / SUMMARY_FILE, SUMMARY_FILE),
        report=read_input(search / REPORT_FILE, REPORT_FILE, as_json=False),
        linked={name: (search / name).is_file() for name in LINKED},
        points=points,
        entries=entries,
    )


# ------------------------------------------------------------------------- fronts
def beats(q: Mapping[str, Any], p: Mapping[str, Any], keys: Sequence[str]) -> bool:
    """Plain Pareto dominance, all minimized: at least as good in every key, better in one."""
    return all(q[k] <= p[k] for k in keys) and any(q[k] < p[k] for k in keys)


def plain_front(points: Sequence[Mapping[str, Any]]) -> list[int]:
    """The ids of the plain Pareto points among ``points`` (points that count): those that no
    other point beats in the three objectives, the rule of ``paper_log.front_counts`` for
    ``strict_front_points``; two equal points both stay."""
    return [p["id"] for p in points if not any(beats(q["v"], p["v"], OBJECTIVES) for q in points)]


def pair_front(points: Sequence[Mapping[str, Any]], kx: str, ky: str) -> list[int]:
    """The ids of ``points`` that no other of ``points`` beats in the two objectives (at least
    as good in both, better in one), ordered along kx; two equal points both stay. The page
    gives it the points of the plain set, as the template does, so that a design that is not
    plain is on no pair front."""
    keys = (kx, ky)
    front = [p for p in points if not any(beats(q["v"], p["v"], keys) for q in points)]
    return [p["id"] for p in sorted(front, key=lambda p: (p["v"][kx], p["v"][ky]))]


# ------------------------------------------------------------------------- html bits
def esc(value: Any) -> str:
    return html.escape(str(value), quote=True)


def show(value: Any) -> str:
    """One value of a run's file as it is, as report.md writes it (the template's ``show()``):
    numbers to 12 significant digits, a boolean as ``true`` or ``false``, lists joined. Null (a
    value that is not known, or a limit that does not apply) shows as a dash, and so does a
    value nested deeper than the interpreter's stack, so that none raises."""
    try:
        return _shown(value)
    except RecursionError:
        return DASH


def _shown(value: Any) -> str:
    if value is None:
        return DASH
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return f"{value:.12g}"
    if isinstance(value, list):
        return ", ".join(_shown(v) for v in value) if value else "none"
    if isinstance(value, Mapping):
        return ", ".join(f"{k} = {_shown(v)}" for k, v in value.items())
    return str(value)


def cite_texts(values: Sequence[Any]) -> list[str]:
    """The cited values of one A3 item as text. Numbers get 6 significant digits, as
    a3_tradeoff.render_markdown writes them, and more digits where two different numbers of
    the item would otherwise read the same; a value that :func:`number` refuses (also a bool or
    a text) shows as a dash."""
    nums = [(i, v) for i, v in enumerate(values) if number(v) is not None]
    texts: dict[int, str] = {}
    for sig in range(6, 18):
        texts = {i: f"{v:.{sig}g}" for i, v in nums}
        if not any(texts[i] == texts[j] and a != b for (i, a), (j, b) in itertools.combinations(nums, 2)):
            break
    return [texts.get(i, DASH) for i in range(len(values))]


def fixed(value: Any, decimals: int) -> str:
    """A reading in a table, with fixed decimals; a dash where :func:`number` refuses it."""
    value = number(value)
    return DASH if value is None else f"{value:,.{decimals}f}"


def short_number(value: float) -> str:
    """Three significant figures, written with fixed decimals (a trailing zero stays); a value
    that :func:`number` lets pass."""
    decimals = max(0, 2 - math.floor(math.log10(abs(value)))) if value else 0
    return f"{value:,.{decimals}f}"


def limits_text(limits: list[str] | None) -> str:
    """A point's ``at_limit`` in a table: the names, ``none`` for an empty list, a dash for no list."""
    return DASH if limits is None else ", ".join(limits) or "none"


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


def key_table(records: Sequence[Mapping[str, Any]], keys: Sequence[str], numeric: Sequence[bool] = ()) -> str:
    """A table of records with their keys as the headings."""
    rows = ([esc(show(r.get(k))) for k in keys] for r in records)
    return table([f"<code>{esc(k)}</code>" for k in keys], rows, numeric)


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


def no_value(container: Any, key: str, path: str, file: str = FRONT_FILE, form: str = "an object") -> str:
    """The words for a key of ``file`` that holds no value of the form that the page needs: not
    there, null, or of another kind."""
    if not isinstance(container, Mapping) or key not in container:
        return f"<code>{path}</code> is not in <code>{file}</code>"
    held = "null" if container[key] is None else f"not {form}"
    return f"<code>{path}</code> in <code>{file}</code> is {held}"


def not_objects(count: int, path: str, file: str) -> list[str]:
    """The line for the entries of a list that are not objects and are left out (none where
    ``count`` is 0)."""
    if not count:
        return []
    return [f'<p class="src">Not shown: {count} of the entries of <code>{path}</code> in <code>{file}</code>, '
            "which are not objects.</p>"]  # fmt: skip


def not_there(item: Input, where: str = "the search folder") -> str:
    """The source line of an input that the page could not use."""
    if item.state == "missing":
        return f"<code>{esc(item.name)}</code> is not in {where}."
    form = "a JSON object" if item.name.endswith(".json") else "UTF-8 text"
    return f"<code>{esc(item.name)}</code> in {where} could not be read as {form}."


def link_base(search: Path, page: Path) -> str | None:
    """The search folder relative to the page's folder, as the start of a link ("" where the two
    are one folder); None where no relative path exists (another drive): the page then names
    the files as text, and no path of the machine stands in it."""
    try:
        relative = os.path.relpath(search, page.parent)
    except ValueError:
        return None
    relative = Path(relative).as_posix()
    return "" if relative == "." else quote(relative) + "/"


# ------------------------------------------------------------------------- the parts
def header(files: RunFiles) -> str:
    """The run folder's name, the level of ``level.json``, and ``base_case_id`` and ``search_id``
    of ``pareto_front.json``; each that is not a text that is not empty shows as a dash."""

    def text(value: Any) -> str | None:
        return value if isinstance(value, str) and value.strip() else None

    def code(value: str | None) -> str:
        return DASH if value is None else f"<code>{esc(value)}</code>"

    search_id = text(files.front.data.get("search_id"))
    if search_id is None:
        search = DASH
    else:
        more = "&hellip;" if len(search_id) > 12 else ""
        search = f'<code title="{esc(search_id)}">{esc(search_id[:12])}{more}</code>'
    level = text(dotted(files.level.data, "level"))
    base = text(files.front.data.get("base_case_id"))
    return (
        "<header><h1>Sketch2Solve: search results</h1>"
        f'<p class="sub">Run folder {code(text(files.name))} &middot; level {code(level)} &middot; '
        f"base case {code(base)} &middot; search {search}</p>"
        f'<nav aria-label="Parts"><a href="#part1">1. {EPS}-Pareto front</a>'
        '<a href="#part2">2. Plain Pareto front</a><a href="#part3">3. Report</a></nav></header>'
    )


def epsilon_lines(selection: Mapping[str, Any]) -> str:
    """The chips of F1's epsilon of each objective (``selection.estimator_disclosure``). The first
    chip names the count of the pairs only where every objective gives one and the same int count
    that is no bool (:func:`whole`), as the template leaves the words out where the counts differ."""
    key = "selection.estimator_disclosure"
    disclosure = selection.get("estimator_disclosure")
    if not isinstance(disclosure, Mapping):
        return f'<p class="src">{no_value(selection, "estimator_disclosure", key)}.</p>'
    objectives = dotted(disclosure, "components.objectives")
    objectives = objectives if isinstance(objectives, Mapping) else {}
    counts = [v.get("count") for v in objectives.values() if isinstance(v, Mapping)]
    same = bool(counts) and all(whole(c) is not None for c in counts) and len(set(counts)) == 1
    pairs = "" if not same else PAIRS_ONE if counts[0] == 1 else PAIRS_MANY.format(k=counts[0])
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


def lowest(points: Sequence[Mapping[str, Any]], key: str) -> list[int]:
    """The page's own designs of the lowest value of ``key``, by the rule of ``pareto_delivery``
    where it fills ``extreme_ids``: among ``points`` the lowest reading of ``key``, among equal
    ones the lowest readings of the other two objectives in the order of :data:`OBJECTIVES`;
    every point with exactly that lowest triple, in the order of the ids."""
    order = [key, *(k for k in OBJECTIVES if k != key)]
    triples = {p["id"]: tuple(p["v"][k] for k in order) for p in points}
    least = min(triples.values())
    return sorted(i for i, triple in triples.items() if triple == least)


def labels(selection: Mapping[str, Any], points: Sequence[Mapping[str, Any]]) -> tuple[list[int], str]:
    """The labelled designs and the line that says so. The usable ids of an objective are the
    entries of its list in ``selection.extreme_ids`` that are ints, no bools, and ids of points
    that count; where at least one is left they are its labels, else the page marks its own
    designs (:func:`lowest`), as the template does. An id is named once, also where a list names
    it twice. The words in brackets name the source that was used (amendment 237, 237.2 item 4)."""
    known = {p["id"] for p in points}
    extremes = _mapping(selection.get("extreme_ids"))
    named: dict[int, list[str]] = {}
    own: list[str] = []
    for k in OBJECTIVES:
        listed = extremes.get(k)
        ids = [i for i in listed if type(i) is int and i in known] if isinstance(listed, list) else []
        if not ids:
            ids = lowest(points, k)
            own.append(SHORT[k])
        for i in dict.fromkeys(ids):
            named.setdefault(i, []).append(SHORT[k])
    key = "<code>selection.extreme_ids</code>"
    if not own:
        source = f" ({key})."
    elif len(own) < len(OBJECTIVES):
        names = esc(", ".join(own))
        source = (
            f" ({key}; for {names} the page's own lowest value, because the key names no design of this page there)."
        )
    else:
        source = f" (the page's own lowest values, because {key} names no design of this page)."
    marks = "; ".join(f"{i} ({esc(', '.join(ks))})" for i, ks in named.items())
    return list(named), f"Labels mark the design of the lowest value of each objective: {marks}{source}"


def counted(count: int, noun: str) -> str:
    """``1 design`` or ``N designs`` (237.6 item 8): the noun takes an ``s`` unless the count is 1."""
    return f"{count} {noun}" if count == 1 else f"{count} {noun}s"


def part1_lead(n: int, n_plain: int, state: str) -> str:
    """The lead of part 1 (237.6 item 1): four sentences, each in the form for the counts. ``n``
    is the number of the points that count and ``n_plain`` that of the plain ones; where ``n``
    is at least 1, so is ``n_plain``."""
    n_eps = n - n_plain
    if n == 1:
        first, who, last = PART1_ONE, "It", PART1_ONE_PLAIN
    else:
        first, who, last = PART1_ALL, "Each", PART1_SOME_PLAIN if n_eps else PART1_ALL_PLAIN
    words = {
        "n": n,
        "n_plain": n_plain,
        "n_eps": n_eps,
        "state": state,
        "eps": EPS,
        "who": who,
        "form": "forms" if n_plain == 1 else "form",
        "stay": "stays" if n_eps == 1 else "stay",
    }
    return " ".join(sentence.format(**words) for sentence in (first, PART1_SOLVE, PART1_RULE, last))


def part2_lead(n: int, n_plain: int) -> str:
    """The lead of part 2 (237.6 item 3): its first sentence, then the sentence on the charts."""
    who = PART2_ONE if n == 1 else PART2_SOME.format(n_plain=n_plain, n=n)
    charts = PART2_CHARTS_ONE if n_plain == 1 else PART2_CHARTS.format(n_plain=n_plain)
    return f"{PART2_FIRST.format(who=who)} {charts}"


def part1_intro(files: RunFiles, selection: Mapping[str, Any], labelled_text: str) -> str:
    points = files.points
    n = len(points)
    n_plain = sum(1 for p in points if p["plain"])
    status = selection.get("status")
    if isinstance(status, str) and status:
        state = f"status <code>{esc(status)}</code>"
    else:
        state = no_value(selection, "status", "selection.status", form="a text")
    out = [f'<p class="lead">{part1_lead(n, n_plain, state)}</p>']
    if files.entries > n:
        out.append(
            f'<p class="small">Not on this page: {files.entries - n} of the {files.entries} entries of '
            f"<code>points</code> in <code>{FRONT_FILE}</code>. An entry is shown where it is an object with "
            "an integer <code>eval_id</code> that no earlier entry holds and a finite reading of each "
            "objective in <code>metrics_verified</code>.</p>"
        )
    out += [epsilon_lines(selection), f'<p class="small">{PART1_VALUES.format(file=FRONT_FILE)} {labelled_text}</p>']
    return "".join(out)


def points_table(points: Sequence[Mapping[str, Any]], extra: Sequence[tuple[str, Callable[[Any], str]]] = ()) -> str:
    head = ["Design", *(esc(LABELS[k]) for k in METRICS), *(esc(h) for h, _ in extra), "At limit"]
    rows = []
    for p in sorted(points, key=lambda p: p["id"]):
        cells = [str(p["id"]), *(fixed(p["v"][k], DECIMALS[k]) for k in METRICS)]
        cells += [esc(fn(p)) for _, fn in extra]
        cells.append(esc(limits_text(p["at_limit"])))
        rows.append(cells)
    return table(head, rows, [True] * (1 + len(METRICS)))


def count_check(summary: Input, n_plain: int, entries: int, n: int) -> str:
    """The page's count of the plain set beside ``front.counts.strict_front_points``, compared
    only where that value is an int and no bool (:func:`whole`); where the page left entries of
    ``points`` out (:func:`front_points`), it gives their number too."""
    if summary.state != "read":
        return f'<p class="small">{not_there(summary)}</p>'
    key = "front.counts.strict_front_points"
    value = whole(dotted(summary.data, key))
    if value is None:
        return f'<p class="small"><code>{SUMMARY_FILE}</code> holds no number at <code>{key}</code>.</p>'
    left = f" and leaves out {entries - n} of the {entries} entries of <code>points</code>" if entries > n else ""
    return (
        f'<p class="small"><code>{SUMMARY_FILE}</code> gives <code>{key}</code> = {value}; '
        f"this page counts {n_plain}{left}.</p>"
    )


def files_line(files: RunFiles, base: str | None) -> str:
    """The links to the files of the search folder (their names as text where no relative path
    exists), and the line that says which is not there."""
    shown = [name for name in LINKED if files.linked[name]]
    if base is None:
        names = [f"<code>{esc(name)}</code>" for name in shown]
    else:
        names = [f'<a href="{esc(base + quote(name))}"><code>{esc(name)}</code></a>' for name in shown]
    parts = [f"Files of the search folder: {', '.join(names)}."] if names else []
    parts += [f"<code>{esc(name)}</code> is not in the search folder." for name in LINKED if not files.linked[name]]
    return '<p class="src">' + " ".join(parts) + "</p>"


def _mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _records(value: Any) -> list[Mapping[str, Any]]:
    return [v for v in value if isinstance(v, Mapping)] if isinstance(value, list) else []


def src(words: str) -> str:
    return f'<p class="src">{words}.</p>'


def tradeoff_item(item: Mapping[str, Any]) -> str:
    """One trade-off of A3 as ``a3_tradeoff.render_markdown`` writes it: the text, then each
    cited value as ``table/key = value``."""
    listed = _records(item.get("cites"))
    texts = cite_texts([c.get("value") for c in listed])
    cites = "; ".join(f"{show(c.get('table'))}/{show(c.get('key'))} = {text}" for c, text in zip(listed, texts))
    return f'<li>{esc(show(item.get("text")))}<span class="cites">({esc(cites)})</span></li>'


def a3_lines(a3: Input) -> list[str]:
    """3.1: the trade-off text of A3 in the order of ``a3_tradeoff.render_markdown``, each value
    of the record under its key."""
    out = ["<h3>3.1 Trade-offs (A3)</h3>"]
    if a3.state != "read":
        return [*out, f'<p class="src">{not_there(a3)}</p>']
    record = a3.data
    out.append(f'<p class="src">From <code>{A3_FILE}</code>.</p>')
    out.append(field_table(record, A3_FIELDS))
    answer = record.get("answer")
    if not isinstance(answer, Mapping):
        return [*out, src(no_value(record, "answer", "answer", A3_FILE))]
    out.append("<h4>Trade-offs</h4>")
    tradeoffs = answer.get("tradeoffs")
    if isinstance(tradeoffs, list):
        items = _records(tradeoffs)
        if items:
            out.append("<ul>" + "".join(tradeoff_item(t) for t in items) + "</ul>")
        out += not_objects(len(tradeoffs) - len(items), "answer.tradeoffs", A3_FILE)
    else:
        out.append(src(no_value(answer, "tradeoffs", "answer.tradeoffs", A3_FILE, "a list")))
    relations = answer.get("relations")
    if relations != []:  # a3_tradeoff.render_markdown shows no relations where the list is empty
        note = record.get("spearman_note")
        out.append(f"<h4>Relations ({esc(note)})</h4>" if isinstance(note, str) and note else "<h4>Relations</h4>")
        if isinstance(relations, list):
            rows = _records(relations)
            if rows:
                out.append(key_table(rows, RELATION_KEYS))
            out += not_objects(len(relations) - len(rows), "answer.relations", A3_FILE)
        else:
            out.append(src(no_value(answer, "relations", "answer.relations", A3_FILE, "a list")))
    out.append("<h4>Reason</h4>")
    reason = answer.get("reason")
    if reason is None:
        out.append(src(no_value(answer, "reason", "answer.reason", A3_FILE, "a text")))
    else:
        out.append(f"<p>{esc(show(reason))}</p>")
    return out


def no_section(title: str) -> str:
    return f'<p class="src"><code>{REPORT_FILE}</code> has no section "{esc(title)}".</p>'


def summary_lines(summary: Input) -> list[str]:
    """3.3, the part of ``paper_summary.json``: its fields, and the uses beside their limits."""
    if summary.state != "read":
        return [f'<p class="src">{not_there(summary)}</p>']
    out = [f'<p class="src">From <code>{SUMMARY_FILE}</code>.</p>', field_table(summary.data, SUMMARY_FIELDS)]
    limits = summary.data.get("use_beside_limits")
    if limits == []:
        return out
    out.append("<h4>Use beside limits</h4>")
    if not isinstance(limits, list):
        return [*out, src(no_value(summary.data, "use_beside_limits", "use_beside_limits", SUMMARY_FILE, "a list"))]
    out.append(f'<p class="src">From <code>{SUMMARY_FILE}</code>, key <code>use_beside_limits</code>.</p>')
    rows = _records(limits)
    if rows:
        out.append(key_table(rows, LIMIT_KEYS, (False, True, True, False)))
    return out + not_objects(len(limits) - len(rows), "use_beside_limits", SUMMARY_FILE)


def report_part(files: RunFiles, base: str | None) -> str:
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
    out += summary_lines(files.summary)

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
    for prefix in REPORT_LINES:
        lines = md.md_lines(report_md, (prefix,))
        if lines:
            out.append(md.md_to_html(lines, base))
        else:
            out.append(f'<p class="src"><code>{REPORT_FILE}</code> has no line that begins "{esc(prefix)}".</p>')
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
        name = f"<code>{REPORT_FILE}</code>"
        where = name if base is None else f'<a href="{esc(base + REPORT_FILE)}">{name}</a>'
        out.append(f"<h3>3.{5 + len(REPORT_ALL)} Further sections of {REPORT_FILE}</h3>")
        out.append(f'<p class="src">In {where}:</p>')
        out.append("<ul>" + "".join(f"<li>{esc(h)}</li>" for h in rest) + "</ul>")
    return "\n".join(out)


def footer(files: RunFiles) -> str:
    """The first 12 hex digits of the SHA-256 of each input that stands, read or not."""
    inputs = [i for i in (files.level, files.front, files.a3, files.summary, files.report) if i.digest]
    return (
        "<footer>Built by Sketch2Solve (<code>sketch2sim.optim.results_page</code>) from these files of the run (SHA-256, "
        "first 12 hex digits): " + "; ".join(f"{esc(i.name)} {i.digest[:12]}" for i in inputs) + ".</footer>"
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
    n_eps = n - n_plain
    pairs = [{"kx": kx, "ky": ky, "front": pair_front(plain_points, kx, ky)} for kx, ky in PAIRS]
    labelled, labelled_text = labels(selection, points)
    base = link_base(files.search_link, page)
    complete = sum(1 for p in points if all(p["v"][k] is not None for k in METRICS))
    pair_titles = [f"({'abc'[i]}) {SHORT[kx]} vs {SHORT[ky]}" for i, (kx, ky) in enumerate(PAIRS)]

    def member(front: list[int]) -> Callable[[Any], str]:
        return lambda p: "yes" if p["id"] in front else "no"

    p2_extra = tuple((f"Front of {title}", member(pair["front"])) for title, pair in zip(pair_titles, pairs))
    slots = {
        "HEADER": header(files),
        "P1_BADGE": counted(n, "design"),
        "P1_INTRO": part1_intro(files, selection, labelled_text),
        "P1_LEGEND": (
            f'<span class="key">{key_svg("plain")}Plain Pareto ({n_plain})</span>'
            f'<span class="key">{key_svg("eps")}{PART1_NOT_PLAIN.format(eps=EPS, n_eps=n_eps)}</span>'
        ),
        "P1_COVERAGE": (
            f"<p>{complete} of {n} verified subjects have all five finite, physically valid readings for "
            "parallel coordinates.</p>"
        ),
        "P1_SWITCH": PART1_SWITCH,
        "P1_TABLE": (
            f"<details><summary>Table of the {counted(n, 'delivered design')}</summary>"
            + points_table(points, (("Plain Pareto", lambda p: "yes" if p["plain"] else "no"),))
            + "</details>"
        ),
        "P2_BADGE": counted(n_plain, "design"),
        "P2_INTRO": (
            f'<p class="lead">{part2_lead(n, n_plain)}</p>' + count_check(files.summary, n_plain, files.entries, n)
        ),
        "P2_TABLE": (
            f"<details><summary>Table of the {counted(n_plain, 'plain Pareto design')}</summary>"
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
    page_text = SLOT.sub(lambda m: data if m.group(1) == "DATA" else filled[m.group(1)], template)
    return NOT_TEXT.sub("\ufffd", page_text)


def build_page(run_folder: str | os.PathLike[str], page: str | os.PathLike[str]) -> str:
    """The text of the page of ``run_folder`` for its place ``page`` (the links start there, both
    taken as absolute paths without following a link); :class:`NoPage` where the run gives no
    page. Writes nothing."""
    files = read_run(run_folder)
    return render(files, Path(os.path.abspath(page)), TEMPLATE.read_text(encoding="utf-8"))
