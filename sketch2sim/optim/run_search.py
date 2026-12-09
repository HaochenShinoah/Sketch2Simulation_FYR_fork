from __future__ import annotations

import argparse
import copy
import dataclasses
import datetime as dt
import inspect
from dataclasses import dataclass
import json
import math
import os
import shutil
import subprocess
import sys
import time
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

import numpy as np

from sketch2sim.optim import evaluator as e1
from sketch2sim.optim import cost_engine, metrics, monitor, paper_log, recovery
from sketch2sim.optim import plain_base as pb
from sketch2sim.optim import base_lookup
from sketch2sim.optim.chain_report import finish_nominal_search as finish_chain_search
from sketch2sim.optim.chain_report import write_chain_report
from sketch2sim.optim.constraints import ConstraintError, Read, parse_constraint
from sketch2sim.optim.engine.config import E4_OFFER, KEEP_DEFAULT, optimizer_settings
from sketch2sim.optim.engine.loop import STOP_BUDGET
from sketch2sim.optim.engine.loop import run_search as engine_search
from sketch2sim.optim.engine.record import SEARCH_JSON, RecordError, SearchRecord, read_json
from sketch2sim.optim.engine.space import SearchSpec, SpaceError
from sketch2sim.optim.record_check import (
    F1_MIN_PAIRS,
    INIT_RULE_BY,
    INIT_RULE_KEY,
    INIT_RULE_DRILL_ROWS,
    INIT_RULE_LOSS,
    INIT_RULE_PAIRS_NEEDED,
    INIT_RULE_PATH,
    INIT_RULE_PROVENANCE,
    initial_design_factor,
    initial_design_floor,
)
from sketch2sim.optim.run_folder import RunFolder, RunFolderError, write_json_atomic
from sketch2sim.optim.settings import (
    BlankRequiredRows,
    SettingsError,
    freeze_settings,
    load_settings,
)
from sketch2sim.optim.variables import (
    CLASS_OF_KIND,
    ID_FORBIDDEN,
    OUTLET_PREFIX,
    VariablesError,
    check_bounds,
    check_outlets,
    check_ready_for_search,
    outlet_entries,
    parse_variables,
)

__all__ = [
    "ARMS",
    "LAUNCHER_VERSION",
    "SHEET_LIMITS_KEY",
    "SHEET_PREFIX",
    "SIZING_FAILED",
    "A4Hooks",
    "AgentHooks",
    "CARDS_AGENTS",
    "DeadlineReached",
    "LightGate",
    "ScreeningFold",
    "TooManyUnsized",
    "baseline_search",
    "bed_variables_of",
    "command_parser",
    "design_budget_lines",
    "design_lines",
    "design_points",
    "engine_view",
    "fold_screening_units",
    "initial_design",
    "main",
    "parse_cards",
    "read_sheet_limits",
    "run",
    "stored_design_problem",
    "sheet_check",
    "sheet_limits_due",
    "unserved_reads",
    "unsized",
    "with_cards",
    "with_sheet_entries",
]

LAUNCHER_VERSION = "a-s1-7"

DRILL_INIT2 = "init2"

DENSIFY_KEYWORD = "densify_after_unresolved"
DENSIFY_RECORD_KEY = "densify_after_unresolved_backbone"
BACKBONE_RUNS_KEY = "backbone_runs"
PIN_BEFORE_OPT_IN = (
    "holds no {key}: it was written before the launcher pinned the opt-in, so an engine search "
    "in it is resumed only by the build that started it (run_manifest.json names its commit); "
    "or use another run folder"
)

ARMS: tuple[str, ...] = ("engine", "random", "lhs")

EXIT_DONE = 0
EXIT_SETTINGS = 2
EXIT_BLANK = 3
EXIT_RUN_FOLDER = 4
EXIT_ERROR = monitor.EXIT_CODE
EXIT_DEADLINE = 6
EXIT_BASE = 7
EXIT_ASK = 8
EXIT_F1 = 9
EXIT_A4_STOP = 10
EXIT_NOT_OF_RECORD = 11

AGENTS_DIR = "agents"
SUMMARY_FILE = "summary.json"
LLM_TIMEOUT_ENV = "S2S_LLM_TIMEOUT"

SIZING_FAILED = "sizing_failed"

SIZING_STOP_SHARE = 0.1
SIZING_STOP_MIN_ROWS = 10

WORK_DIR = "work"
STOP_DESIGN = "design_exhausted"

PROTECTED_NAMES: tuple[str, ...] = ("probe11_cs4_oracle.hsc", "probe16_cs4_oracle.hsc")
PROTECTED_SHA256: Mapping[str, str] = {
    PROTECTED_NAMES[0]: "e53fc107678c3ff87753acf06b2b65ff5dd0d1a6f9244fba43337fb9245b2b60",
    PROTECTED_NAMES[1]: "9d5ee289261abe28edbc5327f8cddb3e477fe4bc6bd982b27445c8744636d048",
}

MARKER_PREFIX = "HYSYS_IN_USE_"


class DeadlineReached(e1.EvaluatorStop):
    pass


class AskHaochen(e1.EvaluatorStop):
    pass


class TooManyUnsized(AskHaochen):
    pass


class BaseUnsized(AskHaochen):
    pass


SCREENING_BASIS = "screening_basis.json"
A1_RECORD_FILE = "a1_outcome.json"
CARDS_AGENTS: tuple[str, ...] = ("a1",)
A1_CARD_NAME = "a1"
CARDS_KEY = "cards"
A1_SHEET_KEY = "sheet_sha256"
A1_CARDS_SWITCH_KEY = "cards_switch"
A1_CARDS_KEY = "cards"
OUTLET_ENTRIES_KEY = "outlet_entries"
AUDIT_TOOL = Path("tools") / "paper" / "audit_no_cs4.py"
AUDIT_FILE = Path("audit") / "no_cs4_audit.json"
AUDIT_LIMIT_S = 900.0
CODE_TREE = Path(__file__).resolve().parents[2]
WATCHDOG_FILE = "watchdog.txt"
WATCH_TAIL_MIN = 120.0
WATCH_F1_MIN = 375.0
SESSION_LIMITS_S: tuple[int, ...] = (300, 120, 90, 30)
RESTART_KEYWORDS: tuple[str, ...] = (
    "max_restarts_without_solve",
    "restart_wait_step_s",
    "restart_wait_max_s",
)
WATCH_START_MARGIN_S = 120.0


class Watchdog:
    def __init__(
        self,
        record: Path,
        *,
        clock: Callable[[], float] = time.monotonic,
        handler: Any = None,
    ) -> None:
        import faulthandler

        self.record, self.clock = Path(record), clock
        self.handler = handler or faulthandler
        self.until: float | None = None
        self.handle: Any = None
        self.armed: list[tuple[str, float]] = []

    def _set(self, seconds: float, why: str) -> None:
        if self.handle is None:
            self.record.parent.mkdir(parents=True, exist_ok=True)
            self.handle = open(self.record, "a", encoding="utf-8")
        seconds = max(1.0, float(seconds))
        self.handle.write(f"{_now()} armed for {seconds:.0f} s: {why}\n")
        self.handle.flush()
        self.armed.append((why, seconds))
        self.handler.dump_traceback_later(seconds, repeat=False, file=self.handle, exit=True)

    def arm(self, seconds: float, why: str = "the run's limit") -> None:
        self.until = self.clock() + float(seconds)
        self._set(seconds, why)

    def tight(self, seconds: float, why: str) -> Any:
        from contextlib import contextmanager

        @contextmanager
        def bounded():
            left = None if self.until is None else self.until - self.clock()
            self._set(seconds if left is None else min(float(seconds), left), why)
            try:
                yield
            finally:
                if self.until is not None:
                    self._set(self.until - self.clock(), "the run's limit again")
                else:
                    self.cancel()

        return bounded()

    def cancel(self) -> None:
        self.handler.cancel_dump_traceback_later()
        self.until = None
        if self.handle is not None:
            try:
                self.handle.write(f"{_now()} cancelled\n")
                self.handle.close()
            except OSError:
                pass
            self.handle = None


def run_audit(
    run_folder: Path,
    *,
    tree: Path = CODE_TREE,
    output: Path | None = None,
    limit_s: float = AUDIT_LIMIT_S,
    runner: Callable[..., Any] = subprocess.run,
) -> dict[str, Any]:
    tool = Path(tree) / AUDIT_TOOL
    record: dict[str, Any] = {"tool": str(tool), "limit_s": limit_s}
    try:
        if not tool.is_file():
            return {**record, "ran": False, "note": "no audit tool on this tree"}
        record["tool_sha256"] = _sha256(tool)
        env = {**os.environ, "PYTHONPATH": str(tree)}
        begun = time.monotonic()
        try:
            done = runner(
                [sys.executable, str(tool), "--run-folder", str(run_folder)],
                cwd=str(tree), env=env, capture_output=True, text=True,
                encoding="utf-8", errors="replace", timeout=limit_s,
            )
        except subprocess.TimeoutExpired:
            return {**record, "ran": True, "exit": None, "note": f"no result within {limit_s} s"}
        except OSError as error:
            return {**record, "ran": False, "note": f"not started: {type(error).__name__}: {error}"}
        if output is not None:
            try:
                Path(output).write_text(f"{done.stdout or ''}{done.stderr or ''}", encoding="utf-8")
            except OSError:
                pass
        audit = Path(run_folder) / AUDIT_FILE
        return {
            **record,
            "ran": True,
            "exit": done.returncode,
            "seconds": round(time.monotonic() - begun, 1),
            "file": str(audit) if audit.is_file() else None,
            "sha256": _sha256(audit) if audit.is_file() else None,
            "output": str(output) if output is not None else None,
        }
    except Exception as error:  # noqa: BLE001 - it never raises (review of the launcher, S3)
        return {**record, "note": f"audit failed: {type(error).__name__}: {error}"}


FRAME_FILE = "hv_frame.json"


def unsized(row: Mapping[str, Any]) -> bool:
    gate_record = row.get("gate") if isinstance(row, Mapping) else None
    if not isinstance(gate_record, Mapping) or gate_record.get("status") != "ok":
        return False
    metrics = row.get("metrics")
    value = metrics.get("capex_MUSD") if isinstance(metrics, Mapping) else None
    return value is None or isinstance(value, bool) or not isinstance(value, (int, float))


def sizing_reasons(row: Mapping[str, Any]) -> list[str]:
    reasons: list[str] = []
    breakdown = row.get("e2_breakdown")
    if isinstance(breakdown, Mapping):
        for key in ("capex_gaps", "capex_missing", "gaps", "missing"):
            value = breakdown.get(key)
            if isinstance(value, Mapping):
                reasons += [f"{k}: {v}" for k, v in value.items()]
            elif isinstance(value, (list, tuple)):
                reasons += [str(v) for v in value]
            elif isinstance(value, str) and value.strip():
                reasons.append(value)
    flags = row.get("e2_flags")
    if isinstance(flags, Mapping):
        for text in flags.get("capex_MUSD") or ():
            if isinstance(text, str) and text.startswith("missing:"):
                reasons.append(text)
    elif isinstance(flags, (list, tuple)):
        for flag in flags:
            reasons.append(flag if isinstance(flag, str) else json.dumps(flag, sort_keys=True))
    return reasons or ["the metrics engine gave no CapEx and no reason"]


def engine_view(row: Mapping[str, Any]) -> Mapping[str, Any]:
    if not unsized(row):
        return row
    view = copy.deepcopy(dict(row))
    view["gate"] = {**view["gate"], "status": "failed", "failure_label": SIZING_FAILED}
    view["costing_failure"] = {
        "failure_class": SIZING_FAILED,
        "e1_gate_status": row["gate"]["status"],
        "reasons": sizing_reasons(row),
        "rule": "a point the estimate cannot size counts as a failed point "
        "(Haochen, 1 Dec 2026 20:12)",
    }
    return view


def unsized_share(rows: Sequence[Mapping[str, Any]]) -> tuple[int, int]:
    search = [r for r in rows if r.get("origin") in e1.SEARCH_ORIGINS]
    failed = sum(
        1
        for r in search
        if isinstance(r.get("gate"), Mapping) and r["gate"].get("failure_label") == SIZING_FAILED
    )
    return failed, len(search)


class _Refused(Exception):
    def __init__(self, code: int, message: str) -> None:
        super().__init__(message)
        self.code = code


def fork_root() -> Path:
    here = pb.repo_root()
    try:
        common = subprocess.run(
            ["git", "-C", str(here), "rev-parse", "--path-format=absolute", "--git-common-dir"],
            capture_output=True,
            text=True,
            timeout=30,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        common = ""
    if not common:
        raise _Refused(EXIT_SETTINGS, "FORK cannot be found through git: pass --fork-root")
    return Path(common).parent


def default_protected(root: Path | None = None) -> tuple[Path, ...]:
    root = Path(root) if root is not None else fork_root()
    found = []
    for name in PROTECTED_NAMES:
        paths = sorted((root / "tools").glob(f"*/results/{name}"))
        if len(paths) != 1:
            raise _Refused(
                EXIT_ERROR,
                f"light gate: {name} found {len(paths)} times under {root / 'tools'}, "
                "not once: pass --protected",
            )
        found += paths
    return tuple(found)


def default_marker(root: Path | None = None) -> Path:
    root = Path(root) if root is not None else fork_root()
    return root / "logs" / "notes_A" / f"{MARKER_PREFIX}A-S1.md"


def _sha256(path: Path) -> str:
    return pb.sha256_file(path)


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def _override(data: dict, block: str, key: str, value: Any, provenance: str) -> dict:
    node: Any = data.get(block, {})
    parts = key.split(".")
    for part in parts[:-1]:
        node = node.get(part) if isinstance(node, dict) else None
    entry = node.get(parts[-1]) if isinstance(node, dict) else None
    if not isinstance(entry, dict) or "value" not in entry:
        raise _Refused(EXIT_SETTINGS, f"the settings have no {block}.{key} to override")
    before = entry["value"]
    entry["value"] = value
    entry["provenance"] = provenance
    return {"path": f"{block}.{key}", "workbook": before, "launcher": value, "provenance": provenance}


def _optimizer_override(
    data: dict, ranges: Mapping[str, Any], key: str, text: Any
) -> dict:
    if key == "seed":
        raise _Refused(EXIT_SETTINGS, "the seed is set with --seed, not --optimizer")
    node: Any = data.get("optimizer", {})
    for part in key.split("."):
        node = node.get(part) if isinstance(node, dict) else None
    if not isinstance(node, dict) or "value" not in node:
        raise _Refused(EXIT_SETTINGS, f"--optimizer: the settings have no optimizer.{key}")
    current = node["value"]
    try:
        if isinstance(current, int) and not isinstance(current, bool):
            number = float(text)
            if not number.is_integer():
                raise ValueError(f"{text!r} is not a whole number")
            value: Any = int(number)
        else:
            value = float(text)
            if not math.isfinite(value):
                raise ValueError(f"{text!r} is not finite")
    except (TypeError, ValueError) as error:
        raise _Refused(EXIT_SETTINGS, f"--optimizer {key}: {error}") from None
    low, high = ranges.get(f"optimizer.{key}", (None, None))
    if key != "solve_budget" and (
        (low is not None and value < low) or (high is not None and value > high)
    ):
        raise _Refused(
            EXIT_SETTINGS,
            f"--optimizer {key}={value} lies outside the workbook row's range [{low}, {high}]",
        )
    return _override(data, "optimizer", key, value, f"launcher:--optimizer {key}")


DESIGN_BY_OPTIMIZER = "--optimizer sobol_factor"
DESIGN_BY_EARLIER = "a run folder whose earlier invocations ran before the rule"


def _earlier_design(run_folder: Path) -> tuple[bool, Mapping[str, Any] | None]:
    try:
        manifest = RunFolder(run_folder.parent, run_folder.name).read_manifest() or {}
    except RunFolderError as error:
        raise _Refused(EXIT_RUN_FOLDER, f"run folder: {error}") from None
    launchers = [
        e["launcher"]
        for e in manifest.get("invocations") or []
        if isinstance(e, Mapping) and isinstance(e.get("launcher"), Mapping)
    ]
    stored = next(
        (r[INIT_RULE_KEY] for r in launchers if isinstance(r.get(INIT_RULE_KEY), Mapping)),
        None,
    )
    return bool(launchers), stored


BACKBONE_RUNS = 5


def stored_design_problem(stored: Mapping[str, Any], searched: int, start: int) -> str | None:
    if stored.get("by") != INIT_RULE_BY:
        return None
    want = initial_design_factor(searched, start)
    value, needed = stored.get("value"), stored.get("pairs_needed")
    if needed == INIT_RULE_PAIRS_NEEDED and value == want:
        return None
    return (
        "the run folder's first record of the initial design was made by the rule with other "
        f"constants: sobol_factor {value!r} for {searched} searched variables (pairs "
        f"{stored.get('pairs_floor')!r} of {needed!r}), where this build's rule gives "
        f"sobol_factor {want} (pairs {initial_design_floor(searched, want)} of "
        f"{INIT_RULE_PAIRS_NEEDED}): start a fresh run folder with a dry run on this build"
    )


def design_budget_lines(
    record: Mapping[str, Any], *, budget: int, morris_r: int, evals_per_run: int
) -> list[str]:
    n, factor = record["searched"], record["value"]
    kept = range(min(n, KEEP_DEFAULT), min(n, E4_OFFER) + 1)
    morris = morris_r * (n + 1)
    before = {k: 1 + morris + factor * (k + 1) for k in kept}
    backbone = BACKBONE_RUNS * evals_per_run
    left = {k: max(0, budget - rows - backbone) for k, rows in before.items()}
    low, high = kept[0], kept[-1]

    def span(a: int, b: int) -> str:
        return str(a) if a == b else f"{a} to {b}"

    if low == high:
        sobol, over = f"{factor} x ({low} + 1)", f"the {n} searched variables"
    else:
        sobol = f"{factor} x ({low} + 1) to {factor} x ({high} + 1)"
        over = f"the {low} to {high} variables that A2 may keep" + (
            " (more if it keeps under-sampled ones)" if n > E4_OFFER else ""
        )
    lines = [
        f"initial design: {span(before[low], before[high])} rows before the backbone of the "
        f"budget of {budget} (the base row, {morris_r} x ({n} + 1) Morris rows and {sobol} "
        f"Sobol rows for {over}); {span(left[high], left[low])} rows remain for the last "
        f"phase after {BACKBONE_RUNS} full backbone runs of {evals_per_run} rows"
    ]

    def where(failing: list[int]) -> str:
        return "" if failing[0] == low else f" if A2 keeps {failing[0]} or more variables"

    inside = [k for k in kept if budget <= before[k]]
    empty = [k for k in kept if left[k] == 0]
    if inside:
        lines.append(
            f"initial design: WARNING: the budget of {budget} does not exceed the rows before "
            f"the backbone{where(inside)}: the search ends inside the initial design with no eps "
            "pair, no backbone and no front"
        )
    elif empty:
        lines.append(
            f"initial design: WARNING: no row may remain for the last phase after "
            f"{BACKBONE_RUNS} full backbone runs{where(empty)}: item 7 of record_check (the "
            "search and the front) then finds no rows in the phase densify"
        )
    return lines


def initial_design(
    run_folder: Path,
    data: dict,
    searched: int,
    *,
    start: int,
    explicit: bool,
    ranges: Mapping[str, Any],
    try_of_record: bool = False,
) -> tuple[dict[str, Any], dict | None, list[str]]:
    earlier, stored = _earlier_design(run_folder)
    cautions: list[str] = []
    if stored is not None:
        value = stored.get("value")
        if (
            (stored.get("searched"), stored.get("start")) != (searched, start)
            or isinstance(value, bool)
            or not isinstance(value, int)
            or value < start
        ):
            raise _Refused(
                EXIT_RUN_FOLDER,
                "the run folder's first record of the initial design holds sobol_factor "
                f"{value!r} for {stored.get('searched')!r} searched variables and the start "
                f"{stored.get('start')!r}, and this invocation has {searched} and {start}: "
                "use another run folder",
            )
        if explicit and value != start:
            raise _Refused(
                EXIT_RUN_FOLDER,
                f"--optimizer sobol_factor={start} is not the run folder's stored sobol_factor "
                f"{value}: use another run folder",
            )
        problem = stored_design_problem(stored, searched, start)
        if problem is not None:
            if try_of_record:
                raise _Refused(EXIT_RUN_FOLDER, problem)
            cautions.append(f"initial design: WARNING: {problem}")
        by, read = stored.get("by"), True
    elif earlier:
        value, by, read = start, DESIGN_BY_EARLIER, False
    elif explicit:
        value, by, read = start, DESIGN_BY_OPTIMIZER, False
    else:
        value, by, read = initial_design_factor(searched, start), INIT_RULE_BY, False
        low, high = ranges.get(INIT_RULE_PATH, (None, None))
        if (low is not None and value < low) or (high is not None and value > high):
            raise _Refused(
                EXIT_SETTINGS,
                f"the initial design rule gives sobol_factor {value} for {searched} searched "
                f"variables, outside the workbook row's range [{low}, {high}]",
            )
    override = (
        _override(data, "optimizer", "sobol_factor", value, INIT_RULE_PROVENANCE)
        if value != start
        else None
    )
    record = {
        "searched": searched,
        "start": start,
        "value": value,
        "by": by,
        "stored": read,
        "pairs_needed": INIT_RULE_PAIRS_NEEDED,
        "pairs_floor": initial_design_floor(searched, value),
    }
    return record, override, cautions


def design_lines(record: Mapping[str, Any]) -> list[str]:
    n, start, value = record["searched"], record["start"], record["value"]
    needed, floor = record["pairs_needed"], record["pairs_floor"]

    def sobol(factor: int) -> str:
        kept = min(n, KEEP_DEFAULT) + 1
        return f"{factor} x {kept}" + ("" if n <= KEEP_DEFAULT else " or more")

    if record["stored"]:
        source = "as the run folder's first record holds it (read, not computed again)"
    elif record["by"] == INIT_RULE_BY:
        source = f"by the launcher's initial design rule (the workbook gives {start})"
    else:
        source = f"as given: {record['by']} (the launcher's rule does not act)"
    lines = [f"initial design: sobol_factor {value} for {n} searched variables, {source}"]
    reason = (
        f"F1 needs {F1_MIN_PAIRS} usable eps pairs, kept when {INIT_RULE_LOSS.numerator} in "
        f"{INIT_RULE_LOSS.denominator} of the base, Morris and Sobol rows give no pair and the "
        f"drill takes {INIT_RULE_DRILL_ROWS} more ({needed}), one pair per distinct converged "
        "base, Morris or Sobol row"
    )
    if value > start:
        lines.append(
            f"initial design enlarged from {sobol(start)} to {sobol(value)} Sobol points: "
            f"{reason}; the base row with one Morris trajectory (at least {n + 1} distinct rows, "
            "as the base can repeat one Morris point) and the Sobol points guarantee "
            f"{initial_design_floor(n, start)} at {start} and {floor} at {value}"
        )
    else:
        lines.append(
            f"initial design not enlarged: the base row with one Morris trajectory (at least "
            f"{n + 1} distinct rows) and {sobol(value)} Sobol points guarantee {floor}; {reason}"
            + ("" if floor >= needed else f"; {floor} lies below the {needed}")
        )
    return lines


def design_points(kind: str, spec: SearchSpec, n: int, seed: int) -> list[dict[str, float]]:
    if kind not in ("random", "lhs"):
        raise ValueError(f"no design {kind!r}")
    searched = [c for c in spec.candidates if c.searched]
    rng = np.random.Generator(np.random.PCG64(seed))
    if n <= 0:
        return []
    if kind == "random":
        unit = rng.random((n, len(searched)))
    else:
        unit = np.empty((n, len(searched)))
        for j in range(len(searched)):
            unit[:, j] = (rng.permutation(n) + rng.random(n)) / n
    points = []
    for i in range(n):
        x = {c.id: float(c.initial) for c in spec.candidates}
        for j, c in enumerate(searched):
            x[c.id] = float(c.lower + unit[i, j] * (c.upper - c.lower))
        points.append(x)
    return points


def baseline_search(
    evaluate: Callable[[e1.Request], Any],
    rows: Callable[[], Sequence[Mapping[str, Any]]],
    *,
    kind: str,
    spec: SearchSpec,
    base_request: e1.Request,
    budget: int,
    seed: int,
) -> str:
    def count() -> int:
        return sum(1 for r in rows() if r.get("origin") in e1.SEARCH_ORIGINS)

    try:
        evaluate(base_request)
        for x in design_points(kind, spec, budget - 1, seed):
            if count() >= budget:
                break
            evaluate(e1.Request(x=x, origin="init"))
    except e1.BudgetSpent:
        pass
    return STOP_BUDGET if count() >= budget else STOP_DESIGN


class LightGate:
    def __init__(
        self,
        marker: Path,
        protected: Sequence[Path],
        *,
        stream: str,
        command: str,
        deadline: str,
        echo: Callable[[str], Any] = print,
        progress_note: Path | None = None,
    ) -> None:
        self.marker = Path(marker)
        self.protected = tuple(Path(p) for p in protected)
        self.stream = stream
        self.command = command
        self.deadline = deadline
        self.echo = echo
        self.progress_note = progress_note
        self.before: dict[str, str] = {}
        self.written = False

    def foreign_markers(self) -> list[str]:
        folder = self.marker.parent
        folders = {folder}
        if folder.parent.is_dir():
            folders |= {p for p in folder.parent.glob("notes_*") if p.is_dir()}
        return sorted(
            str(p) for f in folders if f.is_dir() for p in f.glob(f"{MARKER_PREFIX}*.md")
        )

    def check(self) -> None:
        held = self.foreign_markers()
        if held:
            raise _Refused(
                EXIT_ERROR, f"light gate: {', '.join(held)}: another run holds HYSYS"
            )
        if not self.protected:
            raise _Refused(EXIT_ERROR, "light gate: no protected file named")
        missing = [str(p) for p in self.protected if not p.is_file()]
        if missing:
            raise _Refused(EXIT_ERROR, f"light gate: protected file(s) missing: {missing}")
        self.before = {str(p): _sha256(p) for p in self.protected}
        wrong = [
            f"{p}: {h}, not {PROTECTED_SHA256[Path(p).name]}"
            for p, h in self.before.items()
            if Path(p).name in PROTECTED_SHA256 and h != PROTECTED_SHA256[Path(p).name]
        ]
        if wrong:
            raise _Refused(
                EXIT_ERROR,
                "light gate: a protected file is not the one RULES.md section 5 names "
                "(stop and ask Haochen): " + "; ".join(wrong),
            )

    def write(self, **extra: Any) -> None:
        self.marker.parent.mkdir(parents=True, exist_ok=True)
        lines = [
            f"# HYSYS in use: {self.stream}",
            "",
            f"- stream: {self.stream}",
            f"- account: {os.environ.get('USERNAME', 'unknown')}",
            f"- command: {self.command}",
            f"- start: {_now()}",
            f"- deadline: {self.deadline}",
            f"- launcher pid: {os.getpid()}",
            *(f"- {k}: {v}" for k, v in extra.items()),
            "",
            "Protected files, SHA-256 before:",
            *(f"- {p}: {h}" for p, h in self.before.items()),
            "",
        ]
        try:
            with open(self.marker, "x", encoding="utf-8") as handle:
                handle.write("\n".join(lines))
        except FileExistsError:
            raise _Refused(
                EXIT_ERROR, f"light gate: {self.marker} appeared: another run holds HYSYS"
            ) from None
        self.written = True

    def add(self, **extra: Any) -> None:
        if self.written and self.marker.is_file():
            with open(self.marker, "a", encoding="utf-8") as handle:
                for k, v in extra.items():
                    handle.write(f"- {k}: {v}\n")

    def close(self, left_behind: Sequence[Any] = ()) -> list[str]:
        changed: list[str] = []
        if left_behind and self.written:
            line = (
                f"HYSYS LEFT BEHIND ({_now()}, launcher): {list(left_behind)}; the marker "
                "stays: end that HYSYS in the Task Manager, then remove this marker"
            )
            try:
                self.add(left_behind=line)
            except OSError as error:
                self.echo(f"the left-behind line could not be written: {error}")
            self.echo(line)
        try:
            after = {}
            for p in self.before:
                try:
                    after[p] = _sha256(Path(p))
                except OSError as error:
                    after[p] = f"unreadable ({type(error).__name__})"
            changed = [p for p in self.before if after[p] != self.before[p]]
            for p in self.before:
                state = "unchanged" if p not in changed else "CHANGED"
                self.echo(f"protected {p}: before {self.before[p]} after {after[p]} ({state})")
            if changed:
                line = (
                    f"STOP ({_now()}, launcher): protected file hash changed: {changed}; "
                    "stop all work and tell Haochen."
                )
                self.echo(line)
                if self.progress_note is not None:
                    try:
                        with open(self.progress_note, "a", encoding="utf-8") as handle:
                            handle.write(f"\n{line}\n")
                    except OSError as error:
                        self.echo(f"the STOP line could not be written: {error}")
        finally:
            if self.written and not left_behind:
                try:
                    self.marker.unlink()
                except FileNotFoundError:
                    pass
                self.written = False
                self.echo(f"marker removed: {self.marker}")
            elif self.written:
                self.echo(f"marker kept: {self.marker}")
        return changed


def screening_basis_step(
    *, costing: str, basis_path: Path, served: bool, failed: bool, write: Callable[[], Any]
) -> None:
    if costing != "screening" or Path(basis_path).exists():
        return
    if served:
        raise AskHaochen(
            f"the base row is stored, but this run folder has no {SCREENING_BASIS}: the "
            "screening estimate cannot be rebuilt from a stored row; start a new run "
            "folder, or ask Haochen"
        )
    try:
        write()
    except Exception:  # noqa: BLE001 - only an unsized base row may decide no basis
        if not failed:
            raise


def left_behind(table: Any, before: frozenset[int] | None, sessions: Sequence[Any]) -> list[Any]:
    found: set[Any] = {
        s.own_pid for s in sessions if isinstance(getattr(s, "own_pid", None), int)
    }
    if table is not None:
        from sketch2sim.optim.hysys.processes import census

        try:
            now = census(table)
        except Exception as error:  # noqa: BLE001 - fail-safe, named
            now, problem = None, f"the HYSYS processes could not be listed ({type(error).__name__})"
        else:
            problem = None if now.error is None else f"the HYSYS processes could not be listed ({now.error})"
        if problem is not None:
            found.add(problem)
        elif before is not None:
            found |= set((now.running | now.unreadable) - before)
    return sorted(found, key=str)


F2_HAND_FILES: tuple[str, ...] = ("design_basis.json", "modelling_register.json")
BENCH_MODULE = "the bench launcher, the module run_search_strict of the repository's bench tools folder"
BENCH_F2_REFUSAL = (
    "this run folder holds F2's two hand-written files ({files}), and no bench costing is "
    "registered in this process: E1 would label the search with the chain's label, and F2's "
    "bench report, which loads the bench costing, would refuse the search's identity; start "
    "a bench run with " + BENCH_MODULE + ", which registers the bench costing first "
    "(amendment 19, 19.3, D3; ruling (a) of 2 Dec)"
)
BENCH_BASE_REFUSAL = (
    "this plain base holds no hand-over note (handover.json), so it is a bench base, and no "
    "bench costing is registered in this process: E1 would label a search with the chain's "
    "label, and at the engine arm F2's bench report, which loads the bench costing, would "
    "refuse the search's identity after the whole search; start every run on a bench base, "
    "at any arm and a dry run too, with " + BENCH_MODULE + ", which registers the bench "
    "costing first (amendment 38, 38.2 (i))"
)
BENCH_HOOK_REFUSAL = (
    "this plain base holds no hand-over note (handover.json), so it is a bench base, whose F1 "
    "and F2 at the engine arm write the bench report; the launcher loads no module of the "
    "bench report, and no caller handed over F1 and F2 of a bench base (finish_bench); start "
    "every run on a bench base, at any arm and a dry run too, with " + BENCH_MODULE + ", "
    "which hands them over (amendment 28, 28.2, item 2 (iii))"
)
F1_NO_OUTCOME = (
    "F1 and F2 returned no outcome, so there is no front and no report (for a bench base, the "
    "finish_bench handed over is not F1 and F2 of a bench base)"
)


def _require_outcome(outcome: Any) -> None:
    if outcome is None:
        raise ValueError(F1_NO_OUTCOME)


def _front_counts(outcome: Any) -> dict[str, Any] | None:
    try:
        delivery = outcome.delivery
        if delivery is None:
            return None
        verification = outcome.verification
        return paper_log.front_counts(
            delivery.points,
            verification.rows,
            verification.dispositions,
            verification.epsilon,
            verification.base_case_id,
        )
    except Exception as error:  # noqa: BLE001 - a count never ends a run (157.3, item 2)
        return {"error": f"{type(error).__name__}: {error}"}


def _takes_step_9s_call(hook: Any, verify_front: bool) -> bool:
    if not callable(hook):
        return False
    evaluator = {"evaluator": None} if verify_front else {}
    try:
        inspect.signature(hook).bind(Path(), run_id="", **evaluator, bench_report=True)
    except (TypeError, ValueError):
        return False
    return True

COSTINGS: tuple[str, ...] = ("screening",)


FOLD_SIZED_FROM_OWN_READS: tuple[str, ...] = (
    "heater",
    "cooler",
    "fired_heater",
    "pump",
    "compressor",
    "column",
)


@dataclass(frozen=True)
class ScreeningFold:
    plan: Any
    folded: Mapping[str, tuple[str, ...]]
    unnamed: tuple[str, ...]
    unpriced: tuple[tuple[str, str], ...]
    lines: tuple[str, ...]
    fold_map: Mapping[str, str] = dataclasses.field(default_factory=dict)


def fold_screening_units(
    plan: Any,
    d0_record: Any,
    table: Any,
    *,
    beds: Sequence[tuple[str, str]] = (),
    provisional: Mapping[str, Any] | None = None,
) -> ScreeningFold:
    if not isinstance(plan, cost_engine.EnginePlan) or not isinstance(table, Mapping):
        return ScreeningFold(plan, {}, (), (), ())
    handles = d0_record.get("handle_table") if isinstance(d0_record, Mapping) else None
    entries = handles.get("units") if isinstance(handles, Mapping) else None
    stands: dict[str, list[str]] = {}
    owner: dict[str, str] = {}
    substituted: dict[str, Any] = {}
    for unit_id, entry in sorted(entries.items()) if isinstance(entries, Mapping) else ():
        if not isinstance(entry, Mapping):
            continue
        objects = entry.get("objects")
        if isinstance(objects, Sequence) and not isinstance(objects, (str, bytes)):
            substituted[str(unit_id)] = entry.get("substituted_by")
            names = [o.get("hysys_name") if isinstance(o, Mapping) else None for o in objects]
            for name in names:
                if isinstance(name, str):
                    owner.setdefault(name, str(unit_id))
        else:
            names = [entry.get("hysys_name")]
        for name in names:
            if isinstance(name, str):
                stands.setdefault(name, []).append(str(unit_id))
    problems = [
        f"the operation {name!r} stands under D0's units {units}"
        for name, units in sorted(stands.items())
        if len(units) > 1
    ]
    rows: dict[str, list[str]] = {}
    for unit in plan.units:
        home = owner.get(unit)
        if unit in table and home not in (None, unit):
            problems.append(
                f"the manifest's unit {unit!r} is D0's unit {unit!r} and also an object of "
                f"D0's unit {home!r}"
            )
        elif unit in table:
            rows.setdefault(unit, []).append(unit)
        elif home is not None and home in table:
            rows.setdefault(home, []).append(unit)
        else:
            problems.append(
                f"the manifest's unit {unit!r} is no unit of D0's handle table and no object "
                "of a substituted unit"
            )
    for row, units in sorted(rows.items()):
        if row in units and len(units) > 1:
            problems.append(
                f"D0's unit {row!r} stands in the manifest under its id and as its objects "
                f"{sorted(u for u in units if u != row)}, so it would be costed twice"
            )
    if problems:
        raise _Refused(
            EXIT_SETTINGS,
            "the screening cost needs each unit of the manifest on exactly one row of its "
            f"table (a unit of D0's handle table): {'; '.join(problems)}",
        )
    folded = {
        row: tuple(sorted(units)) for row, units in sorted(rows.items()) if units != [row]
    }
    fold_map = {unit: row for row, units in folded.items() for unit in units}
    for row, units in folded.items():
        specs = table[row]
        kinds = (
            []
            if isinstance(specs, str)
            else sorted({getattr(s, "kind", "") for s in specs} & set(FOLD_SIZED_FROM_OWN_READS))
        )
        if kinds:
            problems.append(
                f"the manifest's units {list(units)} would fold into D0's unit {row!r}, whose "
                f"row ({', '.join(kinds)}) is sized from a duty, a power or a stage count read "
                "under the unit's own key, and the manifest keys them by the objects"
            )
    for unit, row in sorted(fold_map.items()):
        carries = []
        if unit in plan.columns:
            carries.append("a stage count")
        if any(s.unit == unit and s.key != unit for s in plan.energy_streams):
            carries.append("a column's condenser or reboiler")
        if unit in plan.compressor_efficiency:
            carries.append("a compressor's efficiency")
        if carries:
            problems.append(
                f"the manifest's unit {unit!r} would fold into D0's unit {row!r} but carries "
                f"{', '.join(carries)}, which the cost table reads under D0's unit only"
            )
    unnamed = tuple(sorted(set(table) - set(rows)))
    priced = [u for u in unnamed if not isinstance(table[u], str)]
    if priced:
        problems.append(
            f"the rows {priced} of the cost table are priced and no unit of the manifest "
            "reaches them, so the engine would leave their CapEx out"
        )
    if problems:
        raise _Refused(
            EXIT_SETTINGS,
            f"the screening cost cannot hold the manifest's units: {'; '.join(problems)} (a "
            "fold holds a row sized by volume or a unit without a cost item, and units of the "
            "manifest that carry no stage count, column duty or efficiency)",
        )
    written: dict[str, list[str]] = {}
    for variable_id, bed in beds:
        written.setdefault(bed, []).append(variable_id)
    tags = provisional or {}
    lines = []
    for row, units in folded.items():
        specs = table[row]
        if isinstance(specs, str):
            how, operations = specs, []
        else:
            how = "; ".join(
                f"a plug-flow reactor sized by the sum of the bed volumes of {list(s.operations)}"
                if s.kind == "pfr"
                else f"{s.key} ({s.kind}) over {list(s.operations)}"
                for s in specs
            )
            operations = [name for s in specs for name in s.operations]
        variables = sorted(v for name in operations for v in written.get(name, ()))
        energy = [
            f"{s.key!r} ({s.utility}"
            + (f"; D0's provisional tag {tags[s.key]!r}" if s.key in tags else "")
            + ")"
            for s in plan.energy_streams
            if s.unit in units
        ]
        lines.append(
            f"the screening cost folds the manifest's units {list(units)} into D0's unit "
            f"{row!r} (substituted_by {substituted.get(row)!r}): one row, {how}; the bed "
            f"variables that write it: {variables or 'none'}; energy streams kept under their "
            "own keys (E1 reads them, OpEx and CO2e price them; the row's CapEx reads no duty, "
            f"power or utility): {', '.join(energy) or 'none'}"
        )
    if fold_map:
        lines.append(
            "the screening cost's fold map (a unit of the manifest -> its row, a unit of D0's "
            f"handle table): {dict(sorted(fold_map.items()))}"
        )
    if unnamed:
        lines.append(
            f"the screening cost table's rows {list(unnamed)} hold no cost item and no unit "
            "of the manifest names them: the engine leaves them out"
        )
    priced_beds = {
        name
        for row in rows
        if not isinstance(table[row], str)
        for s in table[row]
        if getattr(s, "kind", None) == "pfr"
        for name in s.operations
    }
    unpriced = tuple((v, bed) for v, bed in beds if bed not in priced_beds)
    kept = dataclasses.replace(plan, units=tuple(sorted(rows))) if folded else plan
    return ScreeningFold(kept, folded, unnamed, unpriced, tuple(lines), fold_map)


def bed_variables_of(parsed: Any) -> tuple[tuple[str, str], ...]:
    found = []
    for variable in getattr(parsed, "variables", None) or ():
        try:
            kind = e1.write_kind(variable)
        except e1.EvaluatorError:
            continue
        if kind == "bed_length":
            found.append((variable.id, variable.hysys_handle.name))
    return tuple(found)


def _default_engine(
    settings: Mapping[str, Any],
    energy_plan: Any,
    base: pb.PlainBase,
    *,
    costing: str = "screening",
    basis_path: Path | None = None,
    bed_variables: Sequence[tuple[str, str]] | None = None,
    echo: Callable[[str], Any] | None = None,
) -> Any:
    if costing not in COSTINGS:
        raise _Refused(EXIT_SETTINGS, f"--costing is one of {', '.join(COSTINGS)}, not {costing!r}")
    try:
        from sketch2sim.optim import screening_sizing
    except ImportError:
        raise _Refused(
            EXIT_SETTINGS,
            "the screening CapEx estimate (A-S2's screening_sizing) is not on this "
            "tree: merge it",
        ) from None
    reader = getattr(screening_sizing, "utilities_from_manifest", None)
    if reader is None:
        raise _Refused(
            EXIT_SETTINGS,
            "the screening estimate on this tree reads no utility from the manifest "
            "(A-S2's utilities_from_manifest, amendment 19, 19.2, point 3): merge it",
        )
    utilities, provisional = reader(base.manifest)
    table = screening_sizing.build_cost_table(
        screening_sizing.units_from_d0(base.d0_record),
        utilities=utilities,
        provisional=provisional,
    )
    fold = fold_screening_units(
        energy_plan, base.d0_record, table, beds=bed_variables or (), provisional=provisional
    )
    for line in fold.lines:
        if echo is not None:
            echo(line)
    if fold.unpriced:
        raise _Refused(
            EXIT_SETTINGS,
            f"a bed variable costs nothing: {[v for v, _ in fold.unpriced]} write the beds "
            f"{[b for _, b in fold.unpriced]}, which no plug-flow row of the screening cost "
            f"prices (its rows: {list(fold.plan.units)})",
        )
    resumed: dict[str, Any] = {}
    if basis_path is not None and Path(basis_path).is_file():
        stored = json.loads(Path(basis_path).read_text(encoding="utf-8"))
        resumed["material_classes"] = stored["material_classes"]
    held = _held_bed_volumes(screening_sizing, base)
    if held:
        resumed["base_bed_volumes_m3"] = held
    return cost_engine.MetricsEngine(
        settings=settings,
        plan=fold.plan,
        cost_table=table,
        costing_scope="screening",
        **resumed,
    )


def _launcher_engine(costing: str, basis_path: Path) -> Callable[..., Any]:
    def make(settings: Any, plan: Any, base: Any, **more: Any) -> Any:
        target = _default_engine
        given = {k: v for k, v in more.items() if _accepts_keyword(target, k)}
        return target(settings, plan, base, costing=costing, basis_path=basis_path, **given)

    return make


def _accepts_keyword(target: Any, name: str) -> bool:
    try:
        parameters = inspect.signature(target).parameters
    except (TypeError, ValueError):
        return False
    return name in parameters or any(
        p.kind is inspect.Parameter.VAR_KEYWORD for p in parameters.values()
    )


def _held_bed_volumes(screening_sizing: Any, base: pb.PlainBase) -> dict[str, float]:
    beds = (base.physical or {}).get("beds") or ()
    if not any(isinstance(b, Mapping) and pb.BED_OPTIONAL_KEYS[0] in b for b in beds):
        return {}
    reader = getattr(screening_sizing, "base_bed_volumes", None)
    if reader is None or not _accepts_keyword(cost_engine.MetricsEngine, "base_bed_volumes_m3"):
        raise _Refused(
            EXIT_SETTINGS,
            "the base folder holds bed volumes (physical.json volume_m3), and this tree's "
            "screening estimate cannot take them (A-S2's base_bed_volumes and "
            "MetricsEngine(base_bed_volumes_m3=...))",
        )
    try:
        return dict(reader(base.physical))
    except Exception as error:  # noqa: BLE001 - A-S2's reader names a bad volume
        raise _Refused(EXIT_SETTINGS, f"the base folder's bed volumes: {error}") from None


def session_restart_defaults() -> tuple[bool, int, float, float]:
    try:
        from sketch2sim.optim.hysys import HysysSession
    except ImportError:
        return False, 3, 0.0, 0.0
    parameters = inspect.signature(HysysSession.__init__).parameters
    if not all(k in parameters for k in RESTART_KEYWORDS):
        return False, 3, 0.0, 0.0
    limit, step, most = (parameters[k].default for k in RESTART_KEYWORDS)
    return True, int(limit), float(step), float(most)


def overrun_s(timeout_s: float, restart_limit: int, wait_step_s: float, wait_max_s: float) -> float:
    waits = sum(min(wait_step_s * (n - 1), wait_max_s) for n in range(2, restart_limit + 1))
    return 2.0 * timeout_s + restart_limit * sum(SESSION_LIMITS_S) + waits


def copy_session(
    copy_path: Path,
    sha256: str,
    log_path: Path | None = None,
    *,
    on_pid: Callable[[Any], Any] | None = None,
    watchdog: Watchdog | None = None,
    **options: Any,
) -> Any:
    import threading

    from sketch2sim.optim.hysys import HysysSession, SessionError

    copy_path = Path(copy_path).resolve()
    lock = threading.Lock()

    def log(event: str, fields: dict) -> None:
        if log_path is not None:
            line = json.dumps({"at": _now(), "event": event, **fields}, default=str)
            with lock, open(log_path, "a", encoding="utf-8") as handle:
                handle.write(line + "\n")
        if event == "start" and on_pid is not None:
            try:
                on_pid(fields.get("pid"))
            except Exception:  # noqa: BLE001 - noting the id must never break a start;
                pass

    class CopySession(HysysSession):
        def start(self) -> None:
            if watchdog is None:
                return super().start()
            bound = float(self.start_timeout_s) + float(self.pid_wait_s) + WATCH_START_MARGIN_S
            with watchdog.tight(bound, "a HYSYS start"):
                return super().start()

        def open(self, path: Any) -> Any:
            if Path(path).resolve() != copy_path:
                raise SessionError(f"asked to open {path}, not the working copy {copy_path}")
            if pb.sha256_file(copy_path) != sha256:
                raise SessionError(f"the working copy {copy_path} changed before its open")
            return super().open(path)

    return CopySession(**{"visible": False, "log": log, **options})


def _default_lookup(session: Any, base: pb.PlainBase) -> Any:
    return base_lookup.case_lookup(session, base.lookup_plan())


def _check_engine(engine: Any) -> None:
    if not callable(engine):
        raise _Refused(EXIT_SETTINGS, "the metrics engine is not callable")
    version = getattr(engine, "version", None)
    if not isinstance(version, str) or not version.strip():
        raise _Refused(EXIT_SETTINGS, "the metrics engine declares no version")
    registered = (getattr(metrics, "registered_costing", None) or (lambda: None))()
    registered = registered if isinstance(registered, Mapping) else {}
    scoped = {*(registered.get("scoped_versions") or ()), registered.get("full_study_version")}
    if version in scoped - {None}:
        raise _Refused(
            EXIT_SETTINGS,
            f"the metrics engine is the scoped version {version!r}, which E1 admits only "
            "with an authenticated costing plan of its own; the launcher takes the "
            "screening engine, or on the bench the engine of a bench module",
        )
    for name in ("read_plan", "missing_by_objective"):
        if not hasattr(engine, name):
            raise _Refused(EXIT_SETTINGS, f"the metrics engine has no {name}")


def chain_basis(base: pb.PlainBase) -> dict[str, Any]:
    note = base.handover or {}
    choices = [c for c in note.get("choices") or () if isinstance(c, Mapping)]
    package = next((c.get("value") for c in choices if c.get("what") == "package"), None)
    return {
        "label": note.get("label"),
        "remark": note.get("remark"),
        "book": note.get("book"),
        "package": package,
        "components": list(base.gate_inputs.component_order),
        "origin_counts": dict(note.get("origin_counts") or {}),
        "choices": choices,
        pb.HANDOVER_REMOVED: (
            [dict(e) for e in note[pb.HANDOVER_REMOVED] if isinstance(e, Mapping)]
            if isinstance(note.get(pb.HANDOVER_REMOVED), list)
            else None
        ),
    }


def science_reads(engine: Any, base: pb.PlainBase) -> dict[str, dict[str, Read]]:
    plan: dict[str, dict[str, Read]] = {}
    for entry in engine.read_plan():
        group, key = entry["group"], entry["key"]
        if key in plan.setdefault(group, {}):
            raise _Refused(EXIT_SETTINGS, f"the engine reads {group}.{key} twice")
        plan[group][key] = Read.model_validate(
            {f: entry[f] for f in ("object", "name", "member", "unit", "components")}
        )
    if base.beds:
        plan["bed_T_out_C"] = {
            bed.hysys_name: Read(object="stream", name=bed.outlet, member="Temperature", unit="C")
            for bed in base.beds
        }
    return plan


class NotOfRecord(e1.EvaluatorStop):
    pass


@dataclass(frozen=True)
class AgentHooks:
    context: Callable[[Path, bool], Any]
    propose_variables: Callable[[Path, Path | None, Any], tuple[Mapping[str, Any], Any]]
    make_e4_chooser: Callable[[Any], Callable[..., Any]]
    write_tradeoff: Callable[[Path, Sequence[Mapping[str, Any]], str, Any], Any]
    summarize: Callable[[Path], Mapping[str, Any]]
    llm_timeout_s: float
    pin_deadlines_s: Mapping[str, float]
    a3_input_error: type[BaseException] = ValueError
    wired_card_agents: tuple[str, ...] | None = None
    find_record: Callable[[Path, str], Path] | None = None


@dataclass(frozen=True)
class A4Hooks:
    make_observer: Callable[..., Any]
    make_drill: Callable[[int], Any]
    make_decider: Callable[[Any], Any]
    stop_type: type
    events_file: str = "a4_events.jsonl"
    summary_file: str = "a4_summary.json"


A4_COUNTS: tuple[str, ...] = (
    "triggers",
    "calls",
    "a4_wall_s",
    "decisions_by_source",
    "decisions_by_action",
    "fallbacks_by_kind_and_reason",
    "errors_by_kind",
    "not_asked",
    "not_decided",
    "withheld",
    "restarts_by_a4",
    "restarts_by_g1",
    "drill",
)

A4_COUNTS_ABSENT: dict[str, Any] = {"withheld": {}}


def default_a4_hooks() -> A4Hooks:
    names = ("A4Observer", "CrashDrill", "A4Stop")
    missing = [n for n in names if not hasattr(monitor, n)]
    if missing:
        raise _Refused(
            EXIT_SETTINGS,
            f"A-S3's A4 observer is not on this tree (monitor lacks {', '.join(missing)}): "
            "--agents on and --crash-drill-after need it",
        )
    try:
        from sketch2sim.optim.agents import a4_correction
    except ImportError as error:
        raise _Refused(
            EXIT_SETTINGS, f"A-S3's a4_correction is not on this tree ({error})"
        ) from None
    return A4Hooks(
        make_observer=monitor.A4Observer,
        make_drill=monitor.CrashDrill,
        make_decider=a4_correction.make_decider,
        stop_type=monitor.A4Stop,
        events_file=a4_correction.EVENTS_FILE,
        summary_file=a4_correction.SUMMARY_FILE,
    )


def a4_counts(search_dir: Path, summary_file: str) -> dict[str, Any] | None:
    path = Path(search_dir) / summary_file
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return {"unreadable": f"{type(error).__name__}: {error}"}
    counts = {k: data.get(k, copy.deepcopy(A4_COUNTS_ABSENT.get(k))) for k in A4_COUNTS}
    counts["format"] = data.get("format")
    counts["file_sha256"] = paper_log.sha256_of(path)
    return counts


def _json_value(value: Any) -> Any:
    if isinstance(value, np.ndarray):
        value = value.tolist()
    elif isinstance(value, np.generic):
        value = value.item()
    if isinstance(value, float) and not math.isfinite(value):
        return str(value)
    if isinstance(value, Mapping):
        return {str(k): _json_value(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_value(v) for v in value]
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    return str(value)


def backbone_runs(events: Any) -> list[dict[str, Any]]:
    runs: list[dict[str, Any]] = []
    for event in events or ():
        if not isinstance(event, Mapping) or "backbone_run" not in event:
            continue
        run = _json_value(event)
        n = next(
            (len(run[k]) for k in ("first_unit", "selected_start_unit") if isinstance(run.get(k), list)),
            None,
        )
        calls = run.get("objective_calls")
        known = n is not None and isinstance(calls, int) and not isinstance(calls, bool)
        run["n"] = n
        run["model_steps"] = max(0, calls - (2 * n + 1)) if known else None
        runs.append(run)
    return runs


def session_log_events(path: Path) -> list[dict[str, Any]]:
    path = Path(path)
    if not path.is_file():
        return []
    events = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            value = json.loads(line)
        except ValueError:
            continue
        if isinstance(value, dict):
            events.append(value)
    return events


def use_beside_limits(
    *,
    rows: Sequence[Mapping[str, Any]],
    budget: Any,
    wall_s: float,
    deadline_min: float,
    session_events: Sequence[Mapping[str, Any]],
    restart_limit: Any,
    a4: Mapping[str, Any] | None,
    a4_caps: Mapping[str, Any] | None,
    backbone_runs: Sequence[Mapping[str, Any]] | None,
    calls_per_run: Any,
) -> list[dict[str, Any]]:
    def entry(what: str, use: Any, limit: Any, unit: str) -> dict[str, Any]:
        return {"what": what, "use": use, "limit": limit, "unit": unit}

    origins: dict[str, int] = {}
    for row in rows:
        origin = row.get("origin")
        if origin in e1.SEARCH_ORIGINS:
            origins[origin] = origins.get(origin, 0) + 1
    out = [entry(f"search rows: {o}", origins.get(o, 0), None, "rows") for o in e1.SEARCH_ORIGINS]
    out.append(entry("search rows in all", sum(origins.values()), budget, "rows"))
    out.append(entry("minutes of this invocation", round(wall_s / 60.0, 1), deadline_min, "min"))
    restarts = [e for e in session_events if e.get("event") == "restart"]
    places = [
        e["count"]
        for e in restarts
        if isinstance(e.get("count"), int) and not isinstance(e.get("count"), bool)
    ]
    out.append(entry("HYSYS restarts of this invocation", len(restarts), None, "restarts"))
    out.append(entry("most HYSYS restarts in a row", max(places, default=0), restart_limit, "restarts"))
    if a4 is not None:
        caps = a4_caps or {}
        out.append(entry("A4 calls", a4.get("calls"), caps.get("max_calls"), "calls"))
        out.append(entry("A4 seconds", a4.get("a4_wall_s"), caps.get("a4_wall_cap_s"), "s"))
        out.append(entry("A4 restarts", a4.get("restarts_by_a4"), caps.get("max_restarts_by_a4"), "restarts"))
    for run in backbone_runs or ():
        out.append(
            entry(f"backbone run {run.get('backbone_run')}: calls", run.get("objective_calls"), calls_per_run, "calls")
        )
    return out


def g1_restart_pids(row: Mapping[str, Any]) -> list[int]:
    events = row.get("g1_events")
    pids = []
    for event in events if isinstance(events, list) else ():
        if not isinstance(event, Mapping):
            continue
        pid = event.get("pid")
        if (
            event.get("event") == "restart"
            and event.get("outcome") == "reopened"
            and isinstance(pid, int)
            and not isinstance(pid, bool)
        ):
            pids.append(pid)
    return pids


def default_agent_hooks() -> AgentHooks:
    try:
        from sketch2sim.optim.agents import _harness, a1_variables, a2_strategy, a3_tradeoff
    except ImportError as error:
        raise _Refused(
            EXIT_SETTINGS,
            f"--agents on: B-S2's agents are not on this tree ({error}); they arrive "
            "with merge 1",
        ) from None
    from sketch2sim import config

    def propose(base_folder: Path, skeleton: Path | None, ctx: Any) -> tuple[Mapping, Any]:
        inputs = a1_variables.load_base_inputs(base_folder, skeleton)
        result = a1_variables.propose(inputs, ctx, reader=None)
        return result.variables_json, result.outcome

    def tradeoff(folder: Path, rows: Sequence[Mapping], base_case_id: str, ctx: Any) -> Any:
        return a3_tradeoff.write_tradeoff(folder, rows, base_case_id, ctx).outcome

    return AgentHooks(
        context=lambda log_dir, live: _harness.AgentContext(log_dir=log_dir, live=live),
        propose_variables=propose,
        make_e4_chooser=a2_strategy.make_e4_chooser,
        write_tradeoff=tradeoff,
        summarize=_harness.summarize,
        llm_timeout_s=float(config.LLM_TIMEOUT),
        pin_deadlines_s={k: float(v.deadline_s) for k, v in _harness.AGENT_PIN.items()},
        a3_input_error=getattr(a3_tradeoff, "A3InputError", ValueError),
        wired_card_agents=wired_agents(getattr(_harness, "WIRED_CARD_AGENTS", None)),
        find_record=getattr(_harness, "find_record", None),
    )


def wired_agents(value: Any) -> tuple[str, ...] | None:
    if isinstance(value, (tuple, list, set, frozenset)) and all(isinstance(n, str) for n in value):
        return tuple(value)
    return None


def unwired_cards(cards: tuple[str, ...], wired: tuple[str, ...] | None) -> str | None:
    missing = [n for n in cards if wired is None or n not in wired]
    if not missing:
        return None
    reason = (
        "the harness has no WIRED_CARD_AGENTS"
        if wired is None
        else f"the harness's WIRED_CARD_AGENTS names {', '.join(wired) or 'none'}"
    )
    return (
        f"--cards {','.join(cards)}: the cards of {', '.join(missing)} are not wired in this "
        f"commit ({reason}); leave --cards out, or use a build that wires them"
    )


def parse_cards(value: str | Sequence[str] | None) -> tuple[str, ...] | None:
    if value is None:
        return None
    given = value.split(",") if isinstance(value, str) else list(value)
    names = [str(n).strip() for n in given]
    if not names or not all(names):
        raise ValueError(
            f"--cards is a comma-separated list of agents ({', '.join(CARDS_AGENTS)}), not {value!r}"
        )
    unknown = [n for n in names if n not in CARDS_AGENTS]
    if unknown:
        raise ValueError(
            f"--cards on the search command takes only {', '.join(CARDS_AGENTS)}, not "
            f"{', '.join(unknown)} (the chain command passes each child its own agents)"
        )
    if len(set(names)) != len(names):
        raise ValueError(f"--cards names an agent twice: {value!r}")
    return tuple(sorted(names))


def with_cards(ctx: Any, cards: tuple[str, ...] | None) -> Any:
    if cards is None:
        return ctx
    try:
        return dataclasses.replace(ctx, **{CARDS_KEY: frozenset(cards)})
    except Exception as error:  # noqa: BLE001 - TypeError without the field, the harness's own refusal
        raise _Refused(
            EXIT_SETTINGS,
            f"--cards: the agents' context on this tree takes no cards ({type(error).__name__}: "
            f"{error}); B-S2's hook in agents/_harness.py gives AgentContext the field",
        ) from None


def stored_switches(
    kept: Mapping[str, Any], run_folder: Path
) -> tuple[str | None, list[str] | None]:
    if A1_SHEET_KEY in kept:
        return kept.get(A1_SHEET_KEY), kept.get(A1_CARDS_SWITCH_KEY)
    try:
        manifest = RunFolder(run_folder.parent, run_folder.name).read_manifest() or {}
    except RunFolderError as error:
        raise _Refused(EXIT_RUN_FOLDER, f"run folder: {error}") from None
    writer = next(
        (
            e["launcher"]
            for e in manifest.get("invocations") or []
            if isinstance(e, Mapping)
            and isinstance(e.get("launcher"), Mapping)
            and _asked_a1(e["launcher"])
        ),
        None,
    )
    if writer is None:
        raise _Refused(
            EXIT_SETTINGS,
            "this run folder holds no launcher record of the invocation that asked A1, so the "
            "sheet and the switch that A1's answer was written with are unknown: start a new run "
            "folder",
        )
    record = writer.get(SHEET_LIMITS_KEY)
    return (record.get("sha256") if isinstance(record, Mapping) else None), writer.get(CARDS_KEY)


def _asked_a1(launcher: Mapping[str, Any]) -> bool:
    outcomes = launcher.get("agent_outcomes")
    a1 = outcomes.get("A1") if isinstance(outcomes, Mapping) else None
    return isinstance(a1, Mapping) and not a1.get("reused")


def a1_cards_of(
    find: Callable[[Path, str], Path] | None, log_dir: Path, outcome: Any
) -> tuple[dict[str, list[str]] | None, str | None]:
    call_id = getattr(outcome, "call_id", None)
    if find is None:
        return None, "the harness has no find_record"
    if not isinstance(call_id, str) or not call_id:
        return None, "A1's outcome has no call id"
    try:
        record = json.loads(Path(find(Path(log_dir), call_id)).read_text(encoding="utf-8"))
    except Exception as error:  # noqa: BLE001 - the search goes on
        return None, f"{type(error).__name__}: {error}"
    if not isinstance(record, Mapping):
        return None, "A1's call record is not a JSON object"
    if record.get("source") != "llm":
        return {}, None
    answer = record.get("answer")
    variables = answer.get("variables") if isinstance(answer, Mapping) else None
    if not isinstance(variables, list):
        return None, "A1's call record holds no answer with a list of variables"
    out: dict[str, list[str]] = {}
    for item in variables:
        if isinstance(item, Mapping) and isinstance(item.get("id"), str):
            given = item.get("cards")
            out[item["id"]] = (
                list(dict.fromkeys(c for c in given if isinstance(c, str)))
                if isinstance(given, list)
                else []
            )
    return out, None


def sheet_ids_in(path: Path | None) -> list[str]:
    if path is None:
        return []
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    constraints = data.get("constraints") if isinstance(data, Mapping) else None
    if not isinstance(constraints, list):
        return []
    return [
        str(c["id"])
        for c in constraints
        if isinstance(c, Mapping) and str(c.get("id") or "").startswith(SHEET_PREFIX)
    ]


OUTLET_FLOW = ("stream", "MolarFlow", "kgmole/h")


def outlet_items(base: Any) -> list[Any]:
    completion = base.d0_record.get("completion")
    items = completion.get("add_outlets") if isinstance(completion, Mapping) else None
    return list(items) if isinstance(items, list) else []


def b3_outlet_reader(acceptance: Mapping[str, Any] | None) -> Callable[[Read], Any] | None:
    if acceptance is None:
        return None
    blocking = acceptance.get("blocking") if isinstance(acceptance, Mapping) else None
    b3 = next(
        (b for b in blocking or () if isinstance(b, Mapping) and b.get("id") == "B3"), None
    )
    read = b3.get("read") if isinstance(b3, Mapping) else None
    outlets = read.get("outlets") if isinstance(read, Mapping) else None
    flows = {
        o["drawn"]: o.get("drawn_flow")
        for o in (outlets if isinstance(outlets, list) else ())
        if isinstance(o, Mapping) and isinstance(o.get("drawn"), str)
    }

    def reader(read: Read) -> Any:
        if (read.object, read.member, read.unit) != OUTLET_FLOW or read.components:
            return None
        return flows.get(read.name)

    return reader


def outlet_entries_due(base: Any, skeleton: Path | None) -> list[dict[str, Any]]:
    items = outlet_items(base)
    reader = b3_outlet_reader(base.acceptance)
    if not items or reader is None:
        return []
    try:
        entries = outlet_entries(items, reader)
    except VariablesError as error:
        raise _Refused(
            EXIT_BASE,
            f"the outlets that D0 added: {error} (tau comes from check B3's record in "
            f"{Path(base.folder) / 'acceptance.json'})",
        ) from None
    served = base.lookup_plan().lookup_names.get("stream", frozenset())
    problems = [
        f"{e['id']}: the plain base's lookup does not serve the stream {e['read'].get('name')!r}"
        for e in entries
        if e["read"].get("name") not in served
    ]
    try:
        given = json.loads(Path(skeleton).read_text(encoding="utf-8")) if skeleton else {}
    except (OSError, ValueError):
        given = {}
    held = given.get("constraints") if isinstance(given, Mapping) else None
    written = {e["id"]: json.loads(json.dumps(e)) for e in entries}
    problems += [
        f"the skeleton {skeleton} holds {c.get('id')!r}, which is not the entry that check "
        "B3's record gives at this base"
        for c in (held if isinstance(held, list) else ())
        if isinstance(c, Mapping)
        and str(c.get("id", "")).startswith(OUTLET_PREFIX)
        and written.get(c.get("id")) != c
    ]
    if problems:
        raise _Refused(
            EXIT_SETTINGS, "variables: the outlets that D0 added: " + "; ".join(problems)
        )
    return entries


def with_outlet_entries(
    proposed: Mapping[str, Any], entries: Sequence[Mapping[str, Any]]
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    data = dict(proposed)
    if not entries:
        return data, []
    constraints = data.get("constraints")
    held = list(constraints) if isinstance(constraints, list) else []
    present = {c.get("id") for c in held if isinstance(c, Mapping)}
    added = [e for e in entries if e["id"] not in present]
    if added:
        data["constraints"] = [*held, *added]
    return data, added


def outlet_check(parsed: Any, base: Any) -> dict[str, Any] | None:
    items = outlet_items(base)
    reader = b3_outlet_reader(base.acceptance)
    if not items or reader is None:
        return None
    entries = [e for e in parsed.outcome_entries() if e.id.startswith(OUTLET_PREFIX)]
    if not entries:
        return {
            "items": len(items),
            "entries": [],
            "note": "the file holds no outlet entry: no point is judged on the flow of an "
            "outlet that D0 added",
        }
    try:
        problems = list(check_outlets(parsed, items, reader))
    except VariablesError as error:
        problems = list(error.problems)
    if not problems:
        served = base.lookup_plan().lookup_names.get("stream", frozenset())
        problems = [
            f"{e.id}: the plain base's lookup does not serve the stream "
            f"{e.constraint.read.name!r}"
            for e in entries
            if e.constraint.read.name not in served
        ]
    if problems:
        raise _Refused(
            EXIT_SETTINGS, "variables: the outlets that D0 added: " + "; ".join(problems)
        )
    return {
        "items": len(items),
        "entries": [e.id for e in entries],
        "tau": {e.id: e.constraint.limit.value for e in entries},
    }


SHEET_PREFIX = "sheet_limit_"
SHEET_LIMITS_KEY = "sheet_limits"
SHEET_ENTRIES_KEY = "sheet_entries"
SHEET_FORMAT = "s2s-reactions-1"
SHEET_BED_TYPE = "pfreactorop"
SHEET_JUDGED_AT = "bed_outlets"
SHEET_NOT_JUDGED = (
    "the beds' inlets: a limit that the sheet places at a reactor unit is judged at each bed's "
    "outlet only, where the base's build applies it"
)
SHEET_READ: Mapping[str, str] = {
    "object": "stream",
    "member": "Temperature",
    "unit": "C",
}
SHEET_SCALE_FROM = (
    "settings sizing.dT_min_C: the scale of a temperature margin is the minimum approach "
    "temperature (plan section 7.1)"
)
SHEET_UNJUDGED = {
    "agents_off": "the agents off: the --variables file is used as it is and holds no entry on "
    "this bed outlet's temperature at least as tight (119.5, point 5)",
    "resumed": "A1's stored answer, which this resume reuses, holds no entry on this bed "
    "outlet's temperature at least as tight (it was written without the sheet)",
    "fresh": "the file holds no entry on this bed outlet's temperature at least as tight",
}


@dataclass(frozen=True)
class SheetLimit:
    index: int
    id: str
    quantity: str
    unit_id: str
    bound: str
    value: float
    unit: str

    def record(self) -> dict[str, Any]:
        return {
            "limit": self.id,
            "quantity": self.quantity,
            "unit_id": self.unit_id,
            "bound": self.bound,
            "value": self.value,
            "unit": self.unit,
        }


@dataclass(frozen=True)
class SheetBed:
    limit: SheetLimit
    bed: str
    outlet: str
    entry: Mapping[str, Any]


@dataclass(frozen=True)
class SheetPlan:
    file: str | None
    sha256: str | None
    against: str
    beds: tuple[SheetBed, ...]
    not_applied: tuple[Mapping[str, Any], ...]


def read_sheet_limits(path: str | os.PathLike[str]) -> tuple[SheetLimit, ...]:
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ValueError(
            f"{path} cannot be read as JSON ({type(error).__name__}: {error})"
        ) from None
    if not isinstance(data, Mapping) or data.get("format") != SHEET_FORMAT:
        raise ValueError(f"{path} is not a reactions file of format {SHEET_FORMAT!r}")
    given = data.get("limits") or []
    if not isinstance(given, list):
        raise ValueError(f"{path}: limits is a list")
    problems: list[str] = []
    limits: list[SheetLimit] = []
    for i, entry in enumerate(given):
        where = f"limits[{i}]"
        if not isinstance(entry, Mapping):
            problems.append(f"{where}: not a JSON object")
            continue
        location = entry.get("location")
        try:
            limit = SheetLimit(
                i,
                str(entry["id"]),
                str(entry["quantity"]),
                str(location["label"]),  # type: ignore[index]
                str(entry["bound"]),
                float(entry["value"]),
                str(entry["unit"]),
            )
        except (KeyError, TypeError, ValueError) as error:
            problems.append(f"{where}: {type(error).__name__}: {error}")
            continue
        if not isinstance(location, Mapping) or location.get("kind") != "unit":
            problems.append(f"{where}: a limit is placed at a unit")
        if limit.quantity not in ("temperature", "pressure"):
            problems.append(f"{where}: quantity {limit.quantity!r}")
        if limit.bound not in ("max", "min"):
            problems.append(f"{where}: bound {limit.bound!r}")
        if not math.isfinite(limit.value):
            problems.append(f"{where}: value {limit.value!r} is not a finite number")
        if any(other.id == limit.id for other in limits):
            problems.append(f"{where}: the id {limit.id!r} is given twice")
        limits.append(limit)
    if problems:
        raise ValueError(f"{path}: " + "; ".join(problems))
    return tuple(limits)


def sheet_beds(base: Any, units: set[str]) -> dict[str, list[tuple[str, str]]]:
    completion = base.d0_record.get("completion")
    subs = (
        completion.get("substitute_units") if isinstance(completion, Mapping) else None
    )
    held = {b.hysys_name: b.outlet for b in base.beds}
    served = base.lookup_plan().lookup_names.get("stream", frozenset())
    out: dict[str, list[tuple[str, str]]] = {}
    problems: list[str] = []
    for sub in subs if isinstance(subs, list) else ():
        if not isinstance(sub, Mapping) or str(sub.get("unit_id")) not in units:
            continue
        unit = str(sub.get("unit_id"))
        objects = sub.get("objects")
        for item in objects if isinstance(objects, list) else ():
            if not isinstance(item, Mapping) or item.get("type") != SHEET_BED_TYPE:
                continue
            name = item.get("hysys_name")
            products = item.get("products")
            outlet = products[0] if isinstance(products, list) and products else None
            where = f"the D0 record's bed {name!r} of {unit}"
            if not isinstance(name, str) or name not in held:
                problems.append(f"{where} is not a bed of physical.json")
            elif held[name] != outlet:
                problems.append(
                    f"{where} has the outlet {outlet!r}, physical.json {held[name]!r}"
                )
            elif outlet not in served:
                problems.append(
                    f"{where}: the plain base's lookup does not serve the stream {outlet!r}"
                )
            else:
                out.setdefault(unit, []).append((name, outlet))
    if problems:
        raise _Refused(EXIT_BASE, "the user sheet's limits: " + "; ".join(problems))
    return out


def sheet_entry_id(limit_id: str, bed: str) -> str:
    raw = f"{SHEET_PREFIX}{limit_id}_{bed}"
    return "".join("_" if c in ID_FORBIDDEN else c for c in raw)


def sheet_entry(
    limit: SheetLimit, bed: str, outlet: str, scale: float, sha256: str
) -> dict[str, Any]:
    entry = {
        "id": sheet_entry_id(limit.id, bed),
        "kind": "outcome",
        "type": "upper_limit" if limit.bound == "max" else "lower_limit",
        "class": CLASS_OF_KIND["outcome"],
        "read": {
            "object": SHEET_READ["object"],
            "name": outlet,
            "member": SHEET_READ["member"],
            "unit": SHEET_READ["unit"],
        },
        "limit": {
            "value": limit.value,
            "unit": limit.unit,
            "note": (
                f"the user sheet's limit {limit.id}: {limit.quantity} {limit.bound} "
                f"{limit.value:g} {limit.unit} at the unit {limit.unit_id}, judged at the outlet "
                f"of its bed {bed} (amendment 119, 119.5)"
            ),
        },
        "source": (
            f"user sheet reactions.json (SHA-256 {sha256}), limits[{limit.index}], id "
            f"{limit.id}: written by code (amendment 119, 119.5)"
        ),
        "slack_scale": {"value": float(scale), "unit": "K", "from": SHEET_SCALE_FROM},
    }
    parse_constraint(
        {k: entry[k] for k in ("type", "read", "limit", "source", "slack_scale")}
    )
    return entry


def _sheet_reserved_problems(
    constraints: Any, written: Mapping[str, Mapping[str, Any]], where: str
) -> list[str]:
    problems = []
    for c in constraints if isinstance(constraints, list) else ():
        if not isinstance(c, Mapping) or not str(c.get("id", "")).startswith(
            SHEET_PREFIX
        ):
            continue
        want = written.get(c.get("id"))
        if want is None:
            problems.append(
                f"{where} holds {c.get('id')!r}, which stands for no bed limit of the sheet given"
            )
        elif json.loads(json.dumps(c)) != json.loads(json.dumps(want)):
            problems.append(
                f"{where} holds {c.get('id')!r}, which is not the entry that code writes from the sheet"
            )
    return problems


def sheet_limits_due(
    base: Any,
    reactions: Path | None,
    skeleton: Path | None,
    settings: Mapping[str, Any],
) -> SheetPlan | None:
    note = base.handover
    chain = note.get("chain") if isinstance(note, Mapping) else None
    sheet = chain.get("user_sheet") if isinstance(chain, Mapping) else None
    named = sheet.get("reactions_sha256") if isinstance(sheet, Mapping) else None
    if reactions is None:
        if note is None or named is None:
            return None
        raise _Refused(
            EXIT_BASE,
            "no sheet given to the search: --reactions is missing, and the hand-over note names "
            f"a reactions sheet (SHA-256 {named}): give --reactions with that sheet (amendment "
            "121, push 2; 126.7, item 6)",
        )
    try:
        digest = _sha256(Path(reactions))
    except OSError as error:
        raise _Refused(
            EXIT_SETTINGS, f"--reactions: {reactions} cannot be read ({error})"
        ) from None
    if note is not None:
        if named is None:
            raise _Refused(
                EXIT_BASE,
                f"--reactions {reactions}: the plain base's hand-over note names no reactions "
                "sheet (chain.user_sheet.reactions_sha256 is null): the chain built this base "
                "without one",
            )
        if named != digest:
            raise _Refused(
                EXIT_BASE,
                f"--reactions {reactions}: its SHA-256 {digest} is not the one that the plain "
                f"base's hand-over note names ({named}): not the sheet this base was built from",
            )
        against = "equal to the hand-over note's chain.user_sheet.reactions_sha256"
    else:
        against = "not checked: a bench base holds no handover.json"
    try:
        limits = read_sheet_limits(reactions)
    except ValueError as error:
        raise _Refused(EXIT_SETTINGS, f"--reactions: {error}") from None
    not_applied: list[Mapping[str, Any]] = []
    judged: list[SheetLimit] = []
    for limit in limits:
        if limit.quantity != "temperature":
            why = f"a {limit.quantity} limit: the search judges the sheet's temperature limits only (119.5)"
        elif limit.unit != "C":
            why = (
                f"a temperature limit in {limit.unit!r}: the search reads the beds' outlets in C, "
                "as the base's build does"
            )
        else:
            judged.append(limit)
            continue
        not_applied.append({**limit.record(), "why": why})
    beds = sheet_beds(base, {limit.unit_id for limit in judged}) if judged else {}
    scale = None
    if judged:
        node = (settings.get("sizing") or {}).get("dT_min_C")
        scale = node.get("value") if isinstance(node, Mapping) else None
        if (
            isinstance(scale, bool)
            or not isinstance(scale, (int, float))
            or not scale > 0
        ):
            raise _Refused(
                EXIT_SETTINGS,
                f"the user sheet's limits: the settings' sizing.dT_min_C is {scale!r}, not a "
                "number above 0 (the scale of a temperature margin, plan section 7.1)",
            )
    planned: list[SheetBed] = []
    for limit in judged:
        at = beds.get(limit.unit_id)
        if not at:
            why = (
                f"{limit.unit_id} has no plug-flow bed in the D0 record's "
                "completion.substitute_units: no outlet to judge the limit at"
            )
            not_applied.append({**limit.record(), "why": why})
            continue
        for bed, outlet in at:
            try:
                entry = sheet_entry(limit, bed, outlet, float(scale), digest)  # type: ignore[arg-type]
            except ConstraintError as error:
                raise _Refused(
                    EXIT_SETTINGS,
                    f"the user sheet's limit {limit.id} at {bed}: {error}",
                ) from None
            planned.append(SheetBed(limit, bed, outlet, entry))
    ids = [b.entry["id"] for b in planned]
    twice = sorted({i for i in ids if ids.count(i) > 1})
    if twice:
        raise _Refused(
            EXIT_SETTINGS, f"the user sheet's limits give the entry id(s) {twice} twice"
        )
    written = {b.entry["id"]: b.entry for b in planned}
    try:
        given = (
            json.loads(Path(skeleton).read_text(encoding="utf-8")) if skeleton else {}
        )
    except (OSError, ValueError):
        given = {}
    problems = _sheet_reserved_problems(
        given.get("constraints") if isinstance(given, Mapping) else None,
        written,
        f"the file {skeleton}",
    )
    if problems:
        raise _Refused(
            EXIT_SETTINGS, "variables: the user sheet's limits: " + "; ".join(problems)
        )
    return SheetPlan(
        str(reactions), digest, against, tuple(planned), tuple(not_applied)
    )


def _bed_entries(constraints: Sequence[Any], bed: SheetBed) -> list[tuple[str, float]]:
    out = []
    for c in constraints:
        if (
            not isinstance(c, Mapping)
            or c.get("kind") != "outcome"
            or c.get("type") != bed.entry["type"]
            or str(c.get("id", "")).startswith(SHEET_PREFIX)
        ):
            continue
        read, limit = c.get("read"), c.get("limit")
        if not (isinstance(read, Mapping) and isinstance(limit, Mapping)):
            continue
        if {**SHEET_READ, "name": bed.outlet} != {
            k: read.get(k) for k in ("object", "name", "member", "unit")
        }:
            continue
        value = limit.get("value")
        if (
            read.get("components")
            or limit.get("unit") != "C"
            or isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
        ):
            continue
        out.append((str(c.get("id")), float(value)))
    return out


def _as_tight(value: float, limit: SheetLimit) -> bool:
    return value <= limit.value if limit.bound == "max" else value >= limit.value


def with_sheet_entries(
    proposed: Mapping[str, Any], plan: SheetPlan | None
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    data = dict(proposed)
    if plan is None or not plan.beds:
        return data, []
    constraints = data.get("constraints")
    held = list(constraints) if isinstance(constraints, list) else []
    present = {c.get("id") for c in held if isinstance(c, Mapping)}
    added = [
        json.loads(json.dumps(b.entry))
        for b in plan.beds
        if b.entry["id"] not in present
        and not any(_as_tight(v, b.limit) for _, v in _bed_entries(held, b))
    ]
    if added:
        data["constraints"] = [*held, *added]
    return data, added


def sheet_check(
    variables_json: Mapping[str, Any], plan: SheetPlan | None, *, source: str
) -> dict[str, Any] | None:
    if plan is None:
        return None
    constraints = variables_json.get("constraints")
    held = list(constraints) if isinstance(constraints, list) else []
    if plan.file is not None:
        written = {b.entry["id"]: b.entry for b in plan.beds}
        problems = _sheet_reserved_problems(held, written, "variables.json")
        if problems:
            raise _Refused(
                EXIT_SETTINGS,
                "variables: the user sheet's limits: " + "; ".join(problems),
            )
    present = {c.get("id") for c in held if isinstance(c, Mapping)}
    applied: dict[str, dict[str, Any]] = {}
    unjudged: dict[str, tuple[SheetLimit, list[str]]] = {}
    for b in plan.beds:
        others = _bed_entries(held, b)
        tight = [i for i, v in others if _as_tight(v, b.limit)]
        if b.entry["id"] in present:
            by = [b.entry["id"], *tight]
            pairs = [
                {"bed": b.bed, "entry": i, "limit": v, "sheet_entry": b.entry["id"]}
                for i, v in others
                if not _as_tight(v, b.limit)
            ]
        elif tight:
            by, pairs = tight, []
        else:
            unjudged.setdefault(b.limit.id, (b.limit, []))[1].append(b.bed)
            continue
        item = applied.setdefault(
            b.limit.id,
            {
                **b.limit.record(),
                "judged_at": SHEET_JUDGED_AT,
                "entries": [],
                "beds": {},
                "pairs": [],
            },
        )
        item["entries"] = list(dict.fromkeys([*item["entries"], *by]))
        item["beds"][b.bed] = by
        item["pairs"].extend(pairs)
    not_applied = [dict(n) for n in plan.not_applied]
    for limit, beds in unjudged.values():
        not_applied.append(
            {**limit.record(), "beds": beds, "why": SHEET_UNJUDGED.get(source, source)}
        )
    return {
        "file": plan.file,
        "sha256": plan.sha256,
        "against": plan.against,
        "applied": list(applied.values()),
        "not_applied": not_applied,
        "not_judged": SHEET_NOT_JUDGED,
    }


def sheet_line(record: Mapping[str, Any]) -> str:
    applied = [
        f"{a['limit']} ({a['quantity']} {a['bound']} {a['value']:g} {a['unit']} at "
        f"{a['unit_id']}) at {len(a['beds'])} bed outlet(s) by {', '.join(a['entries'])}"
        for a in record.get("applied") or ()
    ]
    missing = [
        f"{n.get('limit') or 'the sheet'}: {n.get('why')}"
        for n in record.get("not_applied") or ()
    ]
    return (
        f"the user sheet's limits ({record.get('file') or 'no file given'}, SHA-256 "
        f"{record.get('sha256')}; {record.get('against')}): applied {'; '.join(applied) or 'none'}; "
        f"NOT APPLIED {'; '.join(missing) or 'none'}"
    )


def sheet_base_slacks(
    record: Mapping[str, Any] | None, row: Mapping[str, Any]
) -> tuple[Mapping[str, Any] | None, list[str]]:
    if not isinstance(record, Mapping) or not record.get("applied"):
        return record, []
    gate = row.get("gate") if isinstance(row.get("gate"), Mapping) else {}
    slacks = gate.get("slacks") if isinstance(gate.get("slacks"), Mapping) else {}
    out = copy.deepcopy(dict(record))
    lines = []
    for item in out["applied"]:
        values: dict[str, float | None] = {}
        for entry_id in item["entries"]:
            value = slacks.get(entry_id)
            good = (
                isinstance(value, (int, float))
                and not isinstance(value, bool)
                and math.isfinite(value)
            )
            values[entry_id] = float(value) if good else None
        item["base_row_slack"] = values
        past = [
            f"{i} by {-v:.4g} K" for i, v in values.items() if v is not None and v < 0
        ]
        if past:
            lines.append(
                f"the base row is past the user sheet's limit {item['limit']} ({item['quantity']} "
                f"{item['bound']} {item['value']:g} {item['unit']} at {item['unit_id']}): "
                + ", ".join(past)
                + "; the sheet's value is kept exactly, with no allowance, and the search goes on"
            )
    return out, lines


def _outcome_record(outcome: Any) -> dict[str, Any]:
    return {
        "source": getattr(outcome, "source", None),
        "call_id": getattr(outcome, "call_id", None),
        "fallback_reason": getattr(outcome, "fallback_reason", None),
        "tries": getattr(outcome, "tries", None),
    }


def _bench_costing_registered() -> bool:
    return (getattr(metrics, "registered_costing", None) or (lambda: None))() is not None


def _takes_opt_in() -> bool:
    return DENSIFY_KEYWORD in inspect.signature(engine_search).parameters


def _search_record(search_dir: Path) -> Mapping[str, Any]:
    try:
        data = read_json(search_dir / SEARCH_JSON)
    except RecordError:
        return {}
    return data if isinstance(data, Mapping) else {}


def _summary_line(**fields: Any) -> str:
    return json.dumps(fields, ensure_ascii=True, default=str)


def run(
    *,
    base: str | os.PathLike[str],
    variables: str | os.PathLike[str] | None,
    workbook: str | os.PathLike[str],
    run_folder: str | os.PathLike[str],
    arm: str,
    seed: int,
    deadline_min: float,
    verify_front: bool = False,
    make_session: Callable[[Path], Any] | None = None,
    make_engine: Callable[[Mapping[str, Any], Any, pb.PlainBase], Any] | None = None,
    finish_bench: Callable[..., Any] | None = None,
    make_lookup: Callable[[Any, pb.PlainBase], Any] | None = None,
    clock: Callable[[], float] | None = None,
    sleep: Callable[[float], None] | None = None,
    wall: Callable[[], float] | None = None,
    marker: str | os.PathLike[str] | None = None,
    protected: Sequence[str | os.PathLike[str]] | None = None,
    dry_run: bool = False,
    solve_budget: int | None = None,
    optimizer: Mapping[str, Any] | None = None,
    init_rule: bool = True,
    costing: str = "screening",
    hv_frame: str | os.PathLike[str] | None = None,
    frame_module: Any = None,
    fork: str | os.PathLike[str] | None = None,
    progress_note: str | os.PathLike[str] | None = None,
    agents: bool = False,
    live_llm: bool = False,
    try_of_record: bool = False,
    cards: str | Sequence[str] | None = None,
    reactions: str | os.PathLike[str] | None = None,
    agent_hooks: AgentHooks | None = None,
    crash_drill_after: int | str | None = None,
    restart_limit: int | None = None,
    restart_wait_step_s: float | None = None,
    a4_max_calls: int | None = None,
    a4_wall_cap_s: float | None = None,
    a4_hooks: A4Hooks | None = None,
    processes: Any = None,
    audit: Callable[[Path], Mapping[str, Any]] | None = None,
    watchdog: Watchdog | None = None,
    stream: str = "A-S1",
    command: str = "run_search.run",
    echo: Callable[[str], Any] = print,
) -> int:
    clock = clock or time.monotonic
    sleep = sleep or time.sleep
    wall = wall or time.monotonic
    run_folder = Path(run_folder)
    started = wall()
    state: dict[str, Any] = {"run_id": None, "search_id": None, "stop_rule": None, "rows": 0}

    def finish(code: int, message: str | None = None) -> int:
        if message:
            echo(message)
        echo(
            _summary_line(
                run_id=state["run_id"],
                arm=arm,
                seed=seed,
                search_id=state["search_id"],
                stop_rule=state["stop_rule"],
                rows=state["rows"],
                front=state.get("front"),
                densify_after_unresolved_backbone=state.get(DENSIFY_RECORD_KEY),
                exit=code,
            )
        )
        return code

    try:
        return _run(
            base=Path(base),
            variables=None if variables is None else Path(variables),
            workbook=Path(workbook),
            run_folder=run_folder,
            arm=arm,
            seed=seed,
            deadline_min=deadline_min,
            verify_front=verify_front,
            make_session=make_session,
            make_engine=make_engine or _launcher_engine(costing, run_folder / SCREENING_BASIS),
            costing=costing if make_engine is None else "injected",
            finish_bench=finish_bench,
            make_lookup=make_lookup or _default_lookup,
            clock=clock,
            sleep=sleep,
            wall=wall,
            started=started,
            marker=Path(marker) if marker is not None else None,
            protected=protected,
            dry_run=dry_run,
            solve_budget=solve_budget,
            optimizer=dict(optimizer or {}),
            init_rule=init_rule,
            hv_frame=Path(hv_frame) if hv_frame is not None else None,
            frame_module=frame_module,
            fork=Path(fork) if fork is not None else None,
            progress_note=Path(progress_note) if progress_note is not None else None,
            agents=agents,
            live_llm=live_llm,
            try_of_record=try_of_record,
            cards=cards,
            reactions=Path(reactions) if reactions is not None else None,
            agent_hooks=agent_hooks,
            crash_drill_after=crash_drill_after,
            restart_limit=restart_limit,
            restart_wait_step_s=restart_wait_step_s,
            a4_max_calls=a4_max_calls,
            a4_wall_cap_s=a4_wall_cap_s,
            a4_hooks=a4_hooks,
            processes=processes,
            audit=audit,
            watchdog=watchdog,
            stream=stream,
            command=command,
            echo=echo,
            state=state,
            finish=finish,
        )
    except _Refused as refusal:
        return finish(refusal.code, f"refused: {refusal}")
    except Exception as error:  # noqa: BLE001 - every exit records its end and its line
        text = f"error exit: launcher: {type(error).__name__}: {error}"
        folder = state.get("folder")
        if folder is not None:
            try:
                manifest = folder.read_manifest() or {}
                entry = next(
                    (e for e in manifest.get("invocations", []) if e.get("run_id") == folder.run_id),
                    {},
                )
                if entry.get("ended") is None:
                    folder.update_invocation(ended=text)
            except Exception as problem:  # noqa: BLE001 - the original error is reported
                echo(f"ended could not be written: {problem}")
        return finish(EXIT_ERROR, text)


def _lookup_serves(plan: pb.LookupPlan, word: str, name: str) -> bool:
    if word in plan.lookup_names:
        return word in base_lookup.GATE_WORDS and name in plan.lookup_names[word]
    if word == "tray_section":
        return plan.column is not None and name.rpartition("/")[0] == plan.column
    if word == "column_spec":
        return plan.column is not None and name == plan.column
    return False


def _handle_problems(parsed: Any, plan: pb.LookupPlan) -> list[str]:
    problems = []
    for variable in parsed.all_variables():
        handle = variable.hysys_handle
        if not _lookup_serves(plan, handle.object, handle.name):
            problems.append(f"{variable.id} ({handle.object} {handle.name!r})")
    return problems


def unserved_reads(reads: Mapping[str, Mapping[str, Any]], plan: pb.LookupPlan) -> list[str]:
    problems = []
    for group, entries in sorted(reads.items()):
        for key, read in sorted(entries.items()):
            word, name = getattr(read, "object", None), getattr(read, "name", None)
            if (
                not (isinstance(word, str) and isinstance(name, str))
                or word == "column_spec"
                or not _lookup_serves(plan, word, name)
            ):
                problems.append(f"{group}.{key} ({word} {name!r})")
    return problems


def _run(**a: Any) -> int:  # noqa: C901 - one straight sequence, as the brief lists it
    echo, state, finish = a["echo"], a["state"], a["finish"]
    arm, seed = a["arm"], a["seed"]
    if arm not in ARMS:
        raise _Refused(EXIT_SETTINGS, f"--arm is one of {', '.join(ARMS)}, not {arm!r}")
    if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
        raise _Refused(EXIT_SETTINGS, f"--seed is a whole number of at least 0, not {seed!r}")
    deadline_min = a["deadline_min"]
    if not (isinstance(deadline_min, (int, float)) and math.isfinite(deadline_min) and deadline_min > 0):
        raise _Refused(EXIT_SETTINGS, "--deadline-min is a number of minutes above 0")
    if a["costing"] not in (*COSTINGS, "injected"):
        raise _Refused(EXIT_SETTINGS, f"--costing is one of {', '.join(COSTINGS)}")
    held = [n for n in F2_HAND_FILES if (Path(a["run_folder"]) / n).is_file()]
    if len(held) == len(F2_HAND_FILES) and not _bench_costing_registered():
        raise _Refused(EXIT_SETTINGS, BENCH_F2_REFUSAL.format(files=", ".join(held)))
    agents = bool(a["agents"])
    if a["live_llm"] and not agents:
        raise _Refused(EXIT_SETTINGS, "--live-llm needs --agents on")
    if a["try_of_record"] and not agents:
        raise _Refused(EXIT_SETTINGS, "--try-of-record needs --agents on")
    if a["variables"] is None and not agents:
        raise _Refused(EXIT_SETTINGS, "--variables is required with --agents off")
    try:
        cards = parse_cards(a["cards"])
    except ValueError as error:
        raise _Refused(EXIT_SETTINGS, str(error)) from None
    if cards is not None and not (agents and a["live_llm"]):
        raise _Refused(
            EXIT_SETTINGS, "--cards needs --agents on and --live-llm, as on the chain command"
        )
    hooks: AgentHooks | None = None
    if agents:
        hooks = a["agent_hooks"] or default_agent_hooks()
        if a["live_llm"]:
            longest = max(hooks.pin_deadlines_s.values())
            if hooks.llm_timeout_s > longest:
                raise _Refused(
                    EXIT_SETTINGS,
                    f"--live-llm: the client's time limit ({hooks.llm_timeout_s:g} s) is "
                    f"longer than the pin's longest deadline ({longest:g} s): set "
                    f"{LLM_TIMEOUT_ENV}={longest:g} in the shell and start again",
                )
        if cards is not None:
            refusal = unwired_cards(cards, hooks.wired_card_agents)
            if refusal is not None:
                raise _Refused(EXIT_SETTINGS, refusal)
            with_cards(hooks.context(Path(a["run_folder"]) / AGENTS_DIR, bool(a["live_llm"])), cards)
        if a["arm"] == "engine" and "e4_chooser" not in inspect.signature(engine_search).parameters:
            raise _Refused(
                EXIT_SETTINGS,
                "--agents on: the engine on this tree takes no e4_chooser (A-S3's hook "
                "arrives with merge 1)",
            )
    drill_given = a["crash_drill_after"]
    if drill_given is not None and drill_given != DRILL_INIT2 and (
        isinstance(drill_given, bool) or not isinstance(drill_given, int) or drill_given < 1
    ):
        raise _Refused(
            EXIT_SETTINGS,
            f"--crash-drill-after is a whole number of at least 1 or the word {DRILL_INIT2}, "
            f"not {drill_given!r}",
        )
    if drill_given == DRILL_INIT2 and arm != "engine":
        raise _Refused(
            EXIT_SETTINGS,
            f"--crash-drill-after {DRILL_INIT2}: the initial design's rows are the engine arm's "
            f"alone, not the {arm} arm's",
        )
    drill_after: int | None = drill_given if isinstance(drill_given, int) else None
    a4: A4Hooks | None = None
    if agents or drill_given is not None:
        a4 = a["a4_hooks"] or default_a4_hooks()
        if "observer" not in inspect.signature(monitor.guarded_search).parameters:
            raise _Refused(
                EXIT_SETTINGS,
                "monitor.guarded_search on this tree takes no observer (A-S3's A4 "
                "observer is not on this tree)",
            )
    takes_restarts, restart_n, restart_step_s, restart_most_s = session_restart_defaults()
    session_options: dict[str, Any] = {}
    for flag, keyword, value, rule in (
        ("--restart-limit", RESTART_KEYWORDS[0], a["restart_limit"], "a whole number of at least 1"),
        ("--restart-wait-step-s", RESTART_KEYWORDS[1], a["restart_wait_step_s"], "a number of seconds of at least 0"),
    ):
        if value is None:
            continue
        whole = isinstance(value, int) and not isinstance(value, bool)
        good = (
            whole and value >= 1
            if keyword == RESTART_KEYWORDS[0]
            else (whole or isinstance(value, float)) and math.isfinite(value) and value >= 0
        )
        if not good:
            raise _Refused(EXIT_SETTINGS, f"{flag} is {rule}, not {value!r}")
        if not takes_restarts:
            raise _Refused(
                EXIT_SETTINGS,
                f"{flag}: the HYSYS session on this tree takes no {keyword} (A-S3's cdeb7c2)",
            )
        session_options[keyword] = value
    restart_n = session_options.get(RESTART_KEYWORDS[0], restart_n)
    restart_step_s = float(session_options.get(RESTART_KEYWORDS[1], restart_step_s))
    a4_caps = {
        key: value
        for key, value in (("max_calls", a["a4_max_calls"]), ("a4_wall_cap_s", a["a4_wall_cap_s"]))
        if value is not None
    }
    a4_settings = None
    if a4_caps:
        if a4 is None:
            raise _Refused(
                EXIT_SETTINGS,
                "--a4-max-calls and --a4-wall-cap-s are A4's caps: they need A4's observer "
                "(--agents on or --crash-drill-after)",
            )
        settings_type = getattr(monitor, "A4Settings", None)
        if settings_type is None:
            raise _Refused(EXIT_SETTINGS, "A4's caps: monitor on this tree has no A4Settings (A-S3's)")
        try:
            a4_settings = settings_type(**a4_caps)
        except (TypeError, ValueError) as error:
            raise _Refused(EXIT_SETTINGS, f"A4's caps: {error}") from None
    fork = a["fork"] or fork_root()
    marker = a["marker"] or default_marker(fork)
    held = LightGate(marker, (), stream="", command="", deadline="").foreign_markers()
    if held:
        raise _Refused(EXIT_ERROR, f"light gate: {', '.join(held)}: another run holds HYSYS")

    try:
        base = pb.check_folder(a["base"])
        image = base.check_image(fork)
    except pb.PlainBaseError as error:
        raise _Refused(EXIT_BASE, f"plain base: {error}") from None
    if base.handover is None and not _bench_costing_registered():
        raise _Refused(EXIT_SETTINGS, BENCH_BASE_REFUSAL)
    if base.handover is None and not _takes_step_9s_call(a["finish_bench"], a["verify_front"]):
        raise _Refused(EXIT_SETTINGS, BENCH_HOOK_REFUSAL)
    if drill_given is not None and base.kind == "test":
        raise _Refused(
            EXIT_SETTINGS,
            "--crash-drill-after: the crash drill is never part of a test's run (the "
            "plain base is of kind test)",
        )
    run_folder: Path = a["run_folder"]

    try:
        loaded = load_settings(a["workbook"])
    except SettingsError as error:
        raise _Refused(EXIT_SETTINGS, f"settings: {error}") from None
    data = copy.deepcopy(loaded.data)
    overrides = [
        _override(data, "run", "run_name", run_folder.name, "launcher:--run-folder"),
        _override(data, "optimizer", "seed", seed, "launcher:--seed"),
    ]
    budget = a["solve_budget"]
    if budget is not None:
        if isinstance(budget, bool) or not isinstance(budget, int) or budget < 1:
            raise _Refused(EXIT_SETTINGS, f"--solve-budget is a whole number of at least 1, not {budget!r}")
        overrides.append(
            _override(data, "optimizer", "solve_budget", budget, "launcher:--solve-budget")
        )
    for key, text in (a["optimizer"] or {}).items():
        if key == "solve_budget" and budget is not None:
            raise _Refused(EXIT_SETTINGS, "solve_budget given by --solve-budget and --optimizer")
        overrides.append(_optimizer_override(data, loaded.ranges, key, text))
    try:
        early = optimizer_settings(data)
    except ValueError as error:
        raise _Refused(EXIT_SETTINGS, f"optimizer settings: {error}") from None
    if drill_after is not None and drill_after >= early.solve_budget:
        raise _Refused(
            EXIT_SETTINGS,
            f"--crash-drill-after {drill_after}: at or past the solve budget "
            f"({early.solve_budget}), so the drill would never run",
        )

    sheet = sheet_limits_due(base, a["reactions"], a["variables"], data)
    if sheet is None or sheet.file is None:
        held = sheet_ids_in(a["variables"])
        if held:
            raise _Refused(
                EXIT_SETTINGS,
                f"{a['variables']} holds entries of the user sheet ({', '.join(held)}) but no "
                "sheet is given: give --reactions",
            )

    ctx = None
    if hooks is not None:
        ctx = with_cards(hooks.context(run_folder / AGENTS_DIR, bool(a["live_llm"])), cards)
        written = run_folder / "variables.json"
        a1_file = run_folder / AGENTS_DIR / A1_RECORD_FILE
        if written.exists():
            try:
                kept = json.loads(a1_file.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                kept = None
            if not isinstance(kept, Mapping) or kept.get("variables_sha256") != _sha256(written):
                raise _Refused(
                    EXIT_SETTINGS,
                    f"{written} has no record of A1 that matches it ({a1_file}): it was not "
                    "written by A1 through this launcher; start a new run folder",
                )
            stored_sheet, stored_switch = stored_switches(kept, run_folder)
            given_sheet = None if sheet is None else sheet.sha256
            if stored_sheet != given_sheet:
                raise _Refused(
                    EXIT_SETTINGS,
                    f"this run folder's A1 answer was written with user sheet {stored_sheet}, "
                    f"and this resume gives {given_sheet}: give --reactions as at the start, "
                    "or start a new run folder",
                )
            given_switch = list(cards) if cards is not None else None
            if stored_switch != given_switch:
                raise _Refused(
                    EXIT_SETTINGS,
                    f"this run folder's A1 answer was written with --cards {stored_switch}, and "
                    f"this resume gives {given_switch}: give --cards as at the start, or start a "
                    "new run folder",
                )
            state["agents"] = {"A1": {**kept, "reused": True, "file": str(written)}}
            if a["try_of_record"] and kept.get("source") != "llm":
                raise _Refused(
                    EXIT_NOT_OF_RECORD,
                    "try of record: A1's stored answer is not from the model "
                    f"({kept.get('fallback_reason')}); the run is a step",
                )
        else:
            due = outlet_entries_due(base, a["variables"])
            (run_folder / AGENTS_DIR).mkdir(parents=True, exist_ok=True)
            try:
                proposed, outcome = hooks.propose_variables(base.folder, a["variables"], ctx)
            except ValueError as error:
                raise _Refused(EXIT_SETTINGS, f"A1: {error}") from None
            proposed, added = with_outlet_entries(proposed, due)
            proposed, sheet_added = with_sheet_entries(proposed, sheet)
            write_json_atomic(written, proposed)
            skeleton = a["variables"]
            a1_on = cards is not None and A1_CARD_NAME in cards
            a1_cards = None
            if a1_on:
                a1_cards, why = a1_cards_of(hooks.find_record, run_folder / AGENTS_DIR, outcome)
                if why is not None:
                    echo(
                        f"A1's cards per variable could not be read from its call record ({why}): "
                        f"the key {A1_CARDS_KEY} of {A1_RECORD_FILE} is null; the search goes on"
                    )
            a1_record = {
                **_outcome_record(outcome),
                "skeleton": None if skeleton is None else str(skeleton),
                "skeleton_sha256": None if skeleton is None else _sha256(skeleton),
                "variables_sha256": _sha256(written),
                OUTLET_ENTRIES_KEY: added,
                **({SHEET_ENTRIES_KEY: sheet_added} if sheet is not None else {}),
                A1_SHEET_KEY: None if sheet is None else sheet.sha256,
                **({A1_CARDS_SWITCH_KEY: list(cards)} if cards is not None else {}),
                **({A1_CARDS_KEY: a1_cards} if a1_on else {}),
            }
            write_json_atomic(a1_file, a1_record)
            state["agents"] = {"A1": a1_record}
            if a["try_of_record"] and getattr(outcome, "source", None) != "llm":
                raise _Refused(
                    EXIT_NOT_OF_RECORD,
                    "try of record: A1 took its fallback "
                    f"({getattr(outcome, 'fallback_reason', None)}); the run is a step",
                )
        a["variables"] = written

    try:
        variables_bytes = a["variables"].read_bytes()
        variables_json = json.loads(variables_bytes.decode("utf-8"))
        parsed = parse_variables(variables_json)
        check_ready_for_search(parsed)
        problems = check_bounds(parsed)
        if problems:
            raise VariablesError(list(problems))
        spec = SearchSpec.from_variables(parsed)
    except (OSError, ValueError, VariablesError, SpaceError) as error:
        raise _Refused(EXIT_SETTINGS, f"variables: {error}") from None
    try:
        areas = base.bed_areas_m2(parsed)
        voids = base.bed_void_fractions(parsed)
        flows = base.reference_flows_kgmole_h(parsed)
    except pb.PlainBaseError as error:
        raise _Refused(EXIT_BASE, f"plain base against the variables: {error}") from None
    unserved = _handle_problems(parsed, base.lookup_plan())
    if unserved:
        raise _Refused(
            EXIT_SETTINGS,
            "variables whose handle the plain base's lookup does not serve: "
            + ", ".join(unserved),
        )
    outlets = outlet_check(parsed, base)
    if outlets is not None:
        if outlets["entries"]:
            echo(
                f"outlets that D0 added: {len(outlets['entries'])} upper_limit entries, tau "
                "from check B3's record: "
                + ", ".join(f"{k} {v!r} kgmole/h" for k, v in outlets["tau"].items())
            )
        else:
            echo(f"outlets that D0 added: {outlets['items']}; {outlets['note']}")
    if not agents:
        sheet_source = "agents_off"
    elif (state.get("agents") or {}).get("A1", {}).get("reused"):
        sheet_source = "resumed"
    else:
        sheet_source = "fresh"
    sheet_record = sheet_check(variables_json, sheet, source=sheet_source)
    if sheet_record is not None:
        echo(sheet_line(sheet_record))

    design = None
    if a["init_rule"] and arm == "engine":
        design, design_override, design_warnings = initial_design(
            run_folder,
            data,
            len(spec.searched),
            start=early.sobol_factor,
            explicit="sobol_factor" in (a["optimizer"] or {}),
            ranges=loaded.ranges,
            try_of_record=bool(a["try_of_record"]),
        )
        if design_override is not None:
            overrides.append(design_override)
        budget_lines = design_budget_lines(
            design,
            budget=early.solve_budget,
            morris_r=early.morris_r,
            evals_per_run=early.backbone_evals_per_run,
        )
        for line in design_lines(design) + design_warnings + budget_lines:
            echo(line)

    drill_plan = None
    if drill_given is not None:
        searched_n = len(spec.searched)
        morris = early.morris_r * (searched_n + 1) if arm == "engine" else 0
        worked = ""
        if drill_given == DRILL_INIT2:
            worked = f" ({DRILL_INIT2}: 2 + {early.morris_r} x ({searched_n} + 1))"
            if 2 + morris >= early.solve_budget:
                raise _Refused(
                    EXIT_SETTINGS,
                    f"--crash-drill-after {DRILL_INIT2}: row {2 + morris}{worked} is at or past "
                    f"the solve budget ({early.solve_budget}), so the drill would never run",
                )
        drill_after = 2 + morris if drill_given == DRILL_INIT2 else int(drill_given)
        drill_plan = {
            "after_rows": drill_after,
            "given": drill_given,
            "budget": early.solve_budget,
            "base_rows": 1,
            "morris_rows": morris,
            "after_base_and_morris": drill_after > 1 + morris,
        }
        echo(
            f"crash drill: after search row {drill_after} of a budget of "
            f"{early.solve_budget}{worked}; the base row is row 1 and the Morris rows end at "
            f"row {1 + morris}; the drill's crash falls on row {drill_after + 1}"
        )
    state["overrides"] = overrides
    loaded = dataclasses.replace(loaded, data=data)
    folder = RunFolder(run_folder.parent, run_folder.name)
    try:
        inputs = folder.check_inputs(image)
        folder.begin_invocation(
            inputs=inputs,
            workbook_bytes=loaded.workbook_bytes,
            workbook_sha256=loaded.workbook_sha256,
            loader_version=loaded.data["loader_version"],
        )
    except RunFolderError as error:
        raise _Refused(EXIT_RUN_FOLDER, f"run folder: {error}") from None
    state["run_id"] = run_id = folder.run_id
    state["folder"] = folder
    if loaded.blank_required:
        folder.update_invocation(
            ended="stop: blank required workbook rows", blank_required=loaded.blank_required
        )
        raise _Refused(EXIT_BLANK, f"blank required rows: {loaded.blank_required}")
    try:
        frozen = freeze_settings(loaded, folder)
    except BlankRequiredRows as error:
        folder.update_invocation(ended=f"stop: {error}")
        raise _Refused(EXIT_BLANK, str(error)) from None
    except RunFolderError as error:
        raise _Refused(EXIT_RUN_FOLDER, f"run folder: {error}") from None
    settings = frozen.data
    commit, dirty = pb.code_identity()

    def stop(code: int, message: str) -> int:
        folder.update_invocation(ended=f"stop: {message}")
        return finish(code, f"refused: {message}")

    variables_sha256 = _sha256(a["variables"])
    folder.update_invocation(
        launcher={
            "arm": arm,
            "seed": seed,
            "overrides": overrides,
            **({INIT_RULE_KEY: design} if design is not None else {}),
            "code_commit": commit,
            "code_dirty": dirty,
            "launcher_version": LAUNCHER_VERSION,
            "plain_base": str(base.folder),
            "plain_base_sha256": base.index_sha256,
            "base_sha256": base.base_sha256,
            "workbook": str(a["workbook"]),
            "workbook_sha256": loaded.workbook_sha256,
            "variables": str(a["variables"]),
            "variables_sha256": variables_sha256,
            "deadline_min": deadline_min,
            "verify_front": a["verify_front"],
            "costing": a["costing"],
            "dry_run": a["dry_run"],
            "agents": agents,
            "live_llm": bool(a["live_llm"]),
            "try_of_record": bool(a["try_of_record"]),
            CARDS_KEY: list(cards) if cards is not None else None,
            SHEET_LIMITS_KEY: sheet_record,
            "agent_outcomes": state.get("agents"),
            "outlet_check": outlets,
            "a4_observer": a4 is not None,
            "crash_drill": drill_plan,
            "restart_limit": a["restart_limit"],
            "restart_wait_step_s": a["restart_wait_step_s"],
            "a4_max_calls": a["a4_max_calls"],
            "a4_wall_cap_s": a["a4_wall_cap_s"],
            "command": a["command"],
            "marker": str(marker),
        }
    )

    work = folder.path / WORK_DIR / run_id
    work.mkdir(parents=True, exist_ok=False)
    copy_path = work / pb.BASE_FILE
    before = _sha256(base.base_path)
    shutil.copyfile(base.base_path, copy_path)
    copied, after = _sha256(copy_path), _sha256(base.base_path)
    if not before == copied == after == base.base_sha256:
        return stop(EXIT_BASE, f"base.hsc changed around its copy ({before}, {copied}, {after})")

    gate_inputs = base.gate_inputs
    try:
        energy_plan = cost_engine.plan_from_manifest(
            base.manifest,
            product=gate_inputs.product.component,
            components=gate_inputs.component_order,
            molecular_weights=gate_inputs.molecular_weights,
            feeds=base.feed_materials,
            credited_streams=base.credited_stream_ids,
        )
        if a["costing"] in COSTINGS:
            engine = a["make_engine"](
                settings, energy_plan, base, bed_variables=bed_variables_of(parsed), echo=echo
            )
        else:
            engine = a["make_engine"](settings, energy_plan, base)
        _check_engine(engine)
        reads = science_reads(engine, base)
        unserved = unserved_reads(reads, base.lookup_plan())
        if unserved:
            raise _Refused(
                EXIT_SETTINGS,
                "the metrics engine reads objects that the plain base's lookup does not "
                f"serve, so E1 would stop at the first row: {', '.join(unserved)}",
            )
    except _Refused as refusal:
        return stop(refusal.code, str(refusal))
    except Exception as error:  # noqa: BLE001 - recorded, then refused
        return stop(EXIT_SETTINGS, f"the metrics engine: {error}")

    identity = e1.search_identity(base.manifest_sha256, parsed, settings)
    state["search_id"] = search_id = identity.search_id
    search_dir = folder.path / "search" / search_id
    search_dir.mkdir(parents=True, exist_ok=True)
    stored = search_dir / "variables.json"
    if stored.exists():
        earlier = json.loads(stored.read_text(encoding="utf-8"))
        if e1.search_identity(base.manifest_sha256, earlier, settings) != identity:
            return stop(EXIT_RUN_FOLDER, f"{stored} is not this search's variables")
    else:
        write_json_atomic(stored, parsed.as_json())
    opts = optimizer_settings(settings)
    pin = {
        "arm": arm,
        "seed": seed,
        "base_sha256": base.base_sha256,
        "plain_base_sha256": base.index_sha256,
        "lhs_budget": opts.solve_budget if arm == "lhs" else None,
        DENSIFY_KEYWORD: True if arm == "engine" and _takes_opt_in() else None,
    }
    pinned = search_dir / "launcher_search.json"
    if pinned.exists():
        earlier = json.loads(pinned.read_text(encoding="utf-8"))
        if DENSIFY_KEYWORD not in earlier:
            if arm == "engine":
                return stop(
                    EXIT_RUN_FOLDER,
                    f"{pinned} " + PIN_BEFORE_OPT_IN.format(key=DENSIFY_KEYWORD),
                )
            earlier = {**earlier, DENSIFY_KEYWORD: None}
        if earlier != pin:
            return stop(
                EXIT_RUN_FOLDER,
                f"this search folder was run with {earlier}, not {pin}: use another run folder",
            )
    else:
        write_json_atomic(pinned, pin)
    if hooks is not None and arm == "engine":
        try:
            record_data = json.loads((search_dir / "search.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            record_data = None
        stored_e4 = record_data.get("e4") if isinstance(record_data, Mapping) else None
        if isinstance(stored_e4, Mapping):
            source = stored_e4.get("source")
            state.setdefault("agents", {})["A2"] = {
                "stored": True,
                "source": source,
                "rules": dict(stored_e4.get("rules") or {}),
            }
            if a["try_of_record"] and source != "llm":
                return stop(
                    EXIT_NOT_OF_RECORD,
                    f"try of record: A2's stored choice is not from the model (source {source!r}); "
                    "the run is a step",
                )
    base_case_id = f"{base.case_name}-{base.base_sha256[:16]}"
    folder.update_invocation(
        base_case_id=base_case_id,
        search_id=search_id,
        manifest_sha256=identity.manifest_sha256,
        settings_identity_sha256=identity.settings_identity_sha256,
    )
    deadline_at = a["started"] + 60.0 * deadline_min
    deadline_text = (
        dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=deadline_min)
    ).isoformat(timespec="seconds")
    timeout_s = float(settings["optimizer"]["eval_timeout_s"]["value"])
    overrun_min = overrun_s(timeout_s, restart_n, restart_step_s, restart_most_s) / 60.0

    missing = engine.missing_by_objective
    named = [k for k in paper_log.OBJECTIVES if isinstance(missing, Mapping) and missing.get(k)]
    if arm == "engine" and named:
        text = "; ".join(f"{k}: {', '.join(map(str, missing[k]))}" for k in named)
        folder.update_invocation(
            ended=f"error exit: objective_missing: ObjectiveMissing before any solve: {text}"
        )
        return finish(EXIT_ERROR, f"error exit: ObjectiveMissing before any solve: {text}")

    try:
        protected = (
            tuple(Path(p) for p in a["protected"])
            if a["protected"] is not None
            else default_protected(fork)
        )
        light = LightGate(
            marker,
            protected,
            stream=a["stream"],
            command=a["command"],
            deadline=f"{deadline_text} (one evaluation may overrun it by up to about "
            f"{overrun_min:.0f} min: E1's own limits)",
            echo=echo,
            progress_note=a["progress_note"],
        )
        light.check()
    except _Refused as refusal:
        return stop(refusal.code, str(refusal))
    if a["dry_run"]:
        light.write(run_folder=folder.path, run_id=run_id, arm=arm, seed=seed, dry_run=True)
        echo(f"marker written: {light.marker}")
        if light.close():
            return stop(EXIT_ERROR, "STOP: a protected file changed during the dry run")
        folder.update_invocation(ended="dry run: every check passed; no HYSYS started")
        return finish(EXIT_DONE, "dry run: every check passed; no HYSYS started")

    facts = paper_log.RunFacts(
        seed=seed,
        arm=arm,
        code_commit=commit,
        code_dirty=dirty,
        settings_sha256=settings["sha256"],
        settings_identity_sha256=identity.settings_identity_sha256,
        variables_sha256=variables_sha256,
        base_sha256=base.base_sha256,
        plain_base_sha256=base.index_sha256,
        launcher_version=LAUNCHER_VERSION,
    )
    wall = a["wall"]
    papers: dict[str, paper_log.PaperLedger] = {}

    def paper_ledger() -> paper_log.PaperLedger:
        if "paper" not in papers:
            papers["paper"] = paper_log.PaperLedger(
                search_dir, facts, spec.required_slacks or (), wall=wall
            )
        return papers["paper"]

    make_session = a["make_session"] or (
        lambda path: copy_session(
            path,
            base.base_sha256,
            work / "session_log.jsonl",
            on_pid=note_pid,
            watchdog=watch,
            **session_options,
        )
    )
    views: dict[int, Mapping[str, Any]] = {}
    noted_pids: set[int] = set()

    def note_pid(pid: Any) -> None:
        if isinstance(pid, int) and not isinstance(pid, bool) and pid not in noted_pids:
            light.add(hysys_pid=pid)
            noted_pids.add(pid)

    def view(row: Mapping[str, Any]) -> Mapping[str, Any]:
        if not unsized(row):
            return row
        if row["eval_id"] not in views:
            views[row["eval_id"]] = engine_view(row)
        return views[row["eval_id"]]

    module = a["frame_module"] if a["frame_module"] is not None else paper_log.load_frame_module()
    frame_path = a["hv_frame"] if a["hv_frame"] is not None else folder.path / FRAME_FILE
    basis_path = folder.path / SCREENING_BASIS
    based: dict[str, bool] = {}

    def record_base_slacks(row: Mapping[str, Any]) -> None:
        try:
            updated, lines = sheet_base_slacks(sheet_record, row)
            for line in lines:
                echo(line)
            manifest = folder.read_manifest() or {}
            entry = next(
                (
                    e
                    for e in manifest.get("invocations") or []
                    if isinstance(e, Mapping) and e.get("run_id") == folder.run_id
                ),
                None,
            )
            launcher = entry.get("launcher") if isinstance(entry, Mapping) else None
            if isinstance(launcher, Mapping):
                folder.update_invocation(
                    launcher={**launcher, SHEET_LIMITS_KEY: updated}
                )
        except Exception as error:  # noqa: BLE001 - the search goes on whatever happens here
            echo(
                f"the base row's slack at the sheet's limits could not be recorded: "
                f"{type(error).__name__}: {error}"
            )

    def after_base(row: Mapping[str, Any], *, served: bool = False) -> None:
        if based:
            return
        based["done"] = True
        failed = isinstance(row.get("gate"), Mapping) and (
            row["gate"].get("failure_label") == SIZING_FAILED
        )
        def write_basis() -> None:
            from sketch2sim.optim import screening_sizing

            screening_sizing.write_screening_basis(basis_path, engine)

        screening_basis_step(
            costing=a["costing"], basis_path=basis_path, served=served, failed=failed,
            write=write_basis,
        )
        if a["hv_frame"] is None and failed:
            raise BaseUnsized(
                "the base row could not be costed, so no hypervolume frame can be made "
                "from it: ask Haochen"
            )
        if a["hv_frame"] is None and not frame_path.exists() and module is not None:
            try:
                module.write_frame(frame_path, module.fixed_frame(row["metrics"]))
            except ValueError as error:
                raise BaseUnsized(
                    f"no hypervolume frame from the base row ({error}): ask Haochen"
                ) from None
        if sheet_record is not None and sheet_record.get("applied"):
            record_base_slacks(row)

    def a2_chooser(inner: Callable[..., Any]) -> Callable[..., Any]:
        def chooser(result: Any, chosen_spec: Any) -> Any:
            e4 = inner(result, chosen_spec)
            source = getattr(e4, "source", None)
            state.setdefault("agents", {})["A2"] = {
                "source": source,
                "rules": dict(getattr(e4, "rules", None) or {}),
            }
            if a["try_of_record"] and source != "llm":
                raise NotOfRecord(
                    f"try of record: A2 took its fallback (source {source!r}); the run is a step"
                )
            return e4

        return chooser

    def with_paper(search: Callable[..., Any]) -> Callable[..., Any]:
        def call(evaluate: Callable[[e1.Request], Any], rows: Callable[[], Any], **kwargs: Any) -> Any:
            def seen() -> list[Mapping[str, Any]]:
                return [view(r) for r in rows()]

            def timed(request: e1.Request) -> Any:
                if wall() >= deadline_at:
                    raise DeadlineReached(
                        f"the wall deadline of {deadline_min} min is reached"
                    )
                t0 = wall()
                result = evaluate(request)
                row = view(result.row)
                if not result.served:
                    for pid in g1_restart_pids(result.row):
                        note_pid(pid)
                    paper_ledger().record(row, seen(), wall_s=wall() - t0)
                if request.origin == "base":
                    after_base(row, served=bool(result.served))
                failed, total = unsized_share(seen())
                if total >= SIZING_STOP_MIN_ROWS and failed > SIZING_STOP_SHARE * total:
                    raise TooManyUnsized(
                        f"{failed} of {total} search rows could not be costed (more "
                        "than one in ten): ask Haochen"
                    )
                return result if row is result.row else dataclasses.replace(result, row=row)

            return search(timed, seen, **kwargs)

        return call

    def build(session: Any) -> e1.Evaluator:
        return e1.Evaluator(
            session=session,
            lookup=a["make_lookup"](session, base),
            base_case_path=copy_path,
            search_folder=search_dir,
            variables=parsed,
            inputs=gate_inputs,
            settings=settings,
            run_id=run_id,
            base_case_id=base_case_id,
            manifest_sha256=base.manifest_sha256,
            search_settings=base.search_settings(),
            reporting_settings=base.reporting_settings(),
            bed_areas_m2=areas,
            bed_void_fractions=voids,
            reference_flows_kgmole_h=flows,
            raw_reads=reads,
            utilities={s.key: s.utility for s in energy_plan.energy_streams},
            metrics_engine=engine,
            ladder=recovery.Ladder(hysys_gone=lambda: session.app is None, clock=a["clock"]),
            clock=a["clock"],
            sleep=a["sleep"],
        )

    sessions: list[Any] = []

    def start(guard: monitor.Guard) -> Any:
        session = make_session(copy_path)
        sessions.append(session)
        guard.register(session=session)
        session.start()
        note_pid(getattr(session, "own_pid", None))
        return session

    def observe(session: Any, evaluator: Any) -> dict[str, Any]:
        if a4 is None:
            return {}
        observer = a4.make_observer(
            session=session,
            evaluator=evaluator,
            events_path=search_dir / a4.events_file,
            decide=a4.make_decider(ctx) if hooks is not None else None,
            view=view,
            drill=a4.make_drill(drill_after) if drill_after is not None else None,
            on_restart=note_pid,
            stop_on_fallback=bool(a["try_of_record"]),
            variables=parsed,
            solve_budget=opts.solve_budget,
            **({"settings": a4_settings} if a4_settings is not None else {}),
        )
        return {"observer": observer}

    def a3_step(code: int, message: str | None) -> tuple[int, str | None]:
        stored = search_dir / "a3_tradeoff.json"
        record: dict[str, Any]
        if stored.exists():
            try:
                kept = json.loads(stored.read_text(encoding="utf-8"))
            except (OSError, ValueError) as error:
                kept = {"error": f"unreadable: {type(error).__name__}: {error}"}
            record = {
                "stored": True,
                "source": kept.get("source") if isinstance(kept, Mapping) else None,
                "call_id": kept.get("call_id") if isinstance(kept, Mapping) else None,
                "fallback_reason": kept.get("fallback_reason") if isinstance(kept, Mapping) else None,
            }
        else:
            try:
                a3 = hooks.write_tradeoff(search_dir, e1.Ledger(search_dir).rows, base_case_id, ctx)
            except getattr(hooks, "a3_input_error", ValueError) as error:
                state.setdefault("agents", {})["A3"] = {"not_run": str(error)}
                return code, message
            except Exception as error:  # noqa: BLE001 - recorded, never an error exit
                record = {"source": None, "error": f"{type(error).__name__}: {error}"}
            else:
                record = _outcome_record(a3)
        state.setdefault("agents", {})["A3"] = record
        if a["try_of_record"] and record.get("source") != "llm":
            why = (
                f"A3 failed ({record['error']})"
                if record.get("error")
                else f"A3 took its fallback ({record.get('fallback_reason')}"
                + ("; stored" if record.get("stored") else "")
                + ")"
            )
            message = f"stop: try of record: {why}; the run is a step"
            folder.update_invocation(ended=message)
            return EXIT_NOT_OF_RECORD, message
        return code, message

    table = a["processes"]
    if table is None and a["make_session"] is None:
        from sketch2sim.optim.hysys.processes import WindowsProcessTable

        table = WindowsProcessTable()
    before_start: frozenset[int] | None = None
    if table is not None:
        from sketch2sim.optim.hysys.processes import census

        try:
            first = census(table)
            if first.error is None:
                before_start = frozenset(first.running | first.unreadable)
        except Exception:  # noqa: BLE001 - then only the sessions' own ids are checked
            before_start = None
    light.write(run_folder=folder.path, run_id=run_id, arm=arm, seed=seed)
    a4_stop: tuple[type, ...] = (a4.stop_type,) if a4 is not None else ()
    code, message = EXIT_DONE, None
    watch = a["watchdog"] or Watchdog(work / WATCHDOG_FILE)
    f1_ran, f1_error, outcome = False, None, None
    behind: list[Any] = []
    changed: list[str] = []
    try:
        watch.arm(60.0 * (deadline_min + overrun_min + WATCH_TAIL_MIN))
        try:
            with monitor.error_exit(folder) as guard:
                session = start(guard)
                evaluator = build(session)
                guard.register(evaluator=evaluator)
                paper_ledger()
                if evaluator.search_identity != identity:
                    raise e1.EvaluatorError("E1 verified a different search identity")
                observed = observe(session, evaluator)
                if arm == "engine":
                    chooser_kwargs: dict[str, Any] = {}
                    if hooks is not None:
                        chooser_kwargs["e4_chooser"] = a2_chooser(hooks.make_e4_chooser(ctx))
                    if pin[DENSIFY_KEYWORD]:
                        chooser_kwargs[DENSIFY_KEYWORD] = True
                        state[DENSIFY_KEYWORD] = True
                    result = monitor.guarded_search(
                        guard,
                        evaluator,
                        with_paper(engine_search),
                        **observed,
                        base_case_id=base_case_id,
                        spec=spec,
                        settings=opts,
                        record=SearchRecord(search_dir),
                        search_id=search_id,
                        search_identity=identity,
                        settings_sha256=settings["sha256"],
                        missing=engine.missing_by_objective,
                        **chooser_kwargs,
                    )
                    state["stop_rule"] = result.stop_rule
                    if getattr(result, "entered", True):
                        state["backbone_runs"] = backbone_runs(getattr(result, "events", None))
                        SearchRecord(search_dir).set(BACKBONE_RUNS_KEY, state["backbone_runs"])
                    else:
                        stored = _search_record(search_dir).get(BACKBONE_RUNS_KEY)
                        state["backbone_runs"] = list(stored) if isinstance(stored, list) else []
                else:
                    state["stop_rule"] = monitor.guarded_search(
                        guard,
                        evaluator,
                        with_paper(baseline_search),
                        **observed,
                        kind=arm,
                        spec=spec,
                        base_request=evaluator.base_request(),
                        budget=opts.solve_budget,
                        seed=seed,
                    )
        except DeadlineReached as reached:
            code, message = EXIT_DEADLINE, f"deadline: {reached} (resumable: run the same command)"
            folder.update_invocation(ended=f"stop: wall deadline reached ({deadline_min} min); resumable")
        except AskHaochen as stopped:
            code, message = EXIT_ASK, f"stop: {stopped}"
            folder.update_invocation(ended=f"stop: {stopped}")
        except NotOfRecord as stopped:
            code, message = EXIT_NOT_OF_RECORD, f"stop: {stopped}"
            folder.update_invocation(ended=f"stop: {stopped}")
        except a4_stop as stopped:
            reason = getattr(stopped, "reason", None) or str(stopped)
            code, message = EXIT_A4_STOP, f"stop: A4: {reason}; resumable"
            folder.update_invocation(ended=message)
        except monitor.ErrorExit as error:
            code, message = EXIT_ERROR, f"error exit: {error.kind}: {error.message}"
        if code == EXIT_DONE and arm == "engine":
            finish_nominal_search = (
                finish_chain_search if base.handover is not None else a["finish_bench"]
            )
            f1_ran = True
            try:
                if a["verify_front"] and wall() >= deadline_at:
                    code = EXIT_DEADLINE
                    message = (
                        "deadline: the cold verification was not started (the wall "
                        "deadline is reached; rerun the same command)"
                    )
                    folder.update_invocation(
                        ended="stop: wall deadline reached before the cold verification; resumable"
                    )
                elif a["verify_front"]:
                    watch.arm(60.0 * (WATCH_F1_MIN + overrun_min), "F1's cold verification")
                    with monitor.error_exit(folder) as guard:
                        checker = build(start(guard))
                        guard.register(evaluator=checker)
                        try:
                            outcome = finish_nominal_search(
                                search_dir, run_id=run_id, evaluator=checker,
                                bench_report=base.handover is None,
                            )
                            _require_outcome(outcome)
                        except (ValueError, OSError, RunFolderError) as error:
                            f1_error = error
                else:
                    outcome = finish_nominal_search(
                        search_dir, run_id=run_id, bench_report=base.handover is None
                    )
                    _require_outcome(outcome)
            except monitor.ErrorExit as error:
                code, message = EXIT_ERROR, f"error exit in F1: {error.kind}: {error.message}"
            except (ValueError, OSError, RunFolderError) as error:
                f1_error = error
    finally:
        try:
            behind = left_behind(table, before_start, sessions)
            changed = light.close(left_behind=behind)
        finally:
            watch.cancel()
    if behind:
        code = EXIT_ERROR
        message = (
            f"error exit: a HYSYS of this run is left behind ({behind}); the marker stays: "
            "end that HYSYS in the Task Manager, then remove the marker"
        )
        folder.update_invocation(ended=message)
    if changed:
        code, message = EXIT_ERROR, f"STOP: protected file hash changed: {changed}"
        folder.update_invocation(ended=message)
    if f1_ran and not changed and not behind:
        chain_report = chain_error = None
        if (
            outcome is not None
            and outcome.report is None
            and outcome.delivery is not None
            and base.handover is not None
        ):
            try:
                chain_report = write_chain_report(
                    search_dir,
                    outcome.verification,
                    outcome.delivery,
                    settings=settings,
                    variables=json.loads(
                        (search_dir / "variables.json").read_text(encoding="utf-8")
                    ),
                    basis=chain_basis(base),
                )
                outcome = dataclasses.replace(outcome, report=chain_report)
            except Exception as error:  # noqa: BLE001 - named in the JSON line (review, S3)
                chain_error = f"{type(error).__name__}: {error}"
        if outcome is not None:
            state["front"] = {
                "verification": outcome.verification.status,
                "verified_points": len(outcome.verification.front),
                "finished": outcome.finished,
                "notes": list(outcome.source_notes),
                "counts": _front_counts(outcome),
            }
            if chain_report is not None or chain_error is not None:
                state["front"]["report"] = (
                    "chain" if chain_report is not None else f"chain report failed: {chain_error}"
                )
        if f1_error is not None and code != EXIT_ERROR:
            state["front"] = {"verification": None, "error": str(f1_error)}
            code = EXIT_F1
            message = f"the search is stored; F1/F2 did not finish: {f1_error}"
            folder.update_invocation(ended=f"stop: F1/F2 failed: {f1_error}")
        if hooks is not None and outcome is not None and code == EXIT_DONE:
            code, message = a3_step(code, message)
    if changed:
        audit = {"ran": False, "note": "not run: a protected file changed (STOP)"}
    elif behind:
        audit = {"ran": False, "note": "not run: a HYSYS of this run is left behind"}
    else:
        audit = (a["audit"] or (lambda path: run_audit(path, output=work / "audit_output.txt")))(
            folder.path
        )
    folder.update_invocation(audit=audit)
    state["audit"] = audit

    rows = [view(r) for r in e1.Ledger(search_dir).rows]
    state["rows"] = sum(1 for r in rows if r.get("origin") in e1.SEARCH_ORIGINS)
    paper = paper_ledger()
    paper.reconcile(rows)
    lines = paper.ordered(rows)
    hv_note = None
    try:
        drawn = paper_log.hv_curve(search_dir, lines, frame_path, module)
    except Exception as error:  # noqa: BLE001 - FrameError and the like: recorded, never patched
        drawn, hv_note = None, f"hv_frame refused: {error}"
    curve, frame_sha256 = drawn if drawn is not None else (None, None)
    if drawn is None and hv_note is None:
        hv_note = (
            "no hv_frame module on this branch"
            if module is None
            else f"no frame file at {frame_path}"
        )
    search_lines = [x for x in lines if x.get("eval_index") is not None]
    feasible = sum(1 for x in search_lines if x["feasible"] and x["converged"])
    unsized_rows = sum(1 for x in search_lines if x["failure_class"] == SIZING_FAILED)
    state[DENSIFY_RECORD_KEY] = _search_record(search_dir).get(DENSIFY_RECORD_KEY)
    summary = {
        "arm": arm,
        "seed": seed,
        "run_id": run_id,
        "search_id": search_id,
        "budget": opts.solve_budget,
        "rows": state["rows"],
        "checks": sum(1 for r in rows if r.get("origin") in e1.CHECK_ORIGINS),
        "stop_rule": state["stop_rule"],
        "wall_s": wall() - a["started"],
        "restarts": sum(x["restarts"] for x in lines),
        "feasible": feasible,
        "feasible_share": (feasible / len(search_lines)) if search_lines else None,
        "sizing_failed": unsized_rows,
        "sizing_failed_share": (unsized_rows / len(search_lines)) if search_lines else None,
        "energy_bound": e1.energy_bound_record(rows, base_case_id),
        "final_hv": curve[-1][1] if curve else None,
        "front_size": paper_log.front_size(lines),
        "front": state.get("front"),
        DENSIFY_KEYWORD: state.get(DENSIFY_KEYWORD),
        DENSIFY_RECORD_KEY: state[DENSIFY_RECORD_KEY],
        "objective_labels": dict(paper_log.OBJECTIVE_LABELS),
        "overrides": state.get("overrides"),
        "costing": a["costing"],
        "engine_version": engine.version,
        "engine_configuration_sha256": getattr(engine, "configuration_sha256", None),
        "hv_frame": str(frame_path) if frame_path.is_file() else None,
        "hv_frame_written_by_this_run_folder": a["hv_frame"] is None,
        "hv_frame_sha256": frame_sha256,
        "hv_frame_file_sha256": paper_log.sha256_of(frame_path),
        "screening_basis_sha256": paper_log.sha256_of(basis_path),
        "hv_note": hv_note,
        "audit": state.get("audit"),
        "exit": code,
        "launcher_version": LAUNCHER_VERSION,
        "code_commit": commit,
        "code_dirty": dirty,
    }
    if hooks is not None:
        try:
            counts = hooks.summarize(run_folder / AGENTS_DIR)
            write_json_atomic(run_folder / AGENTS_DIR / SUMMARY_FILE, counts)
        except Exception as error:  # noqa: BLE001 - recorded; the exit code stays (review, S3)
            counts = {"error": f"{type(error).__name__}: {error}"}
        summary["agents"] = {"outcomes": state.get("agents"), "summary": counts}
    if cards is not None:
        summary[paper_log.HANDBOOK_KEY] = {
            CARDS_KEY: list(cards),
            **paper_log.handbook_counts(run_folder / AGENTS_DIR / paper_log.HANDBOOK_LOG),
        }
    summary["crash_drill"] = drill_plan
    summary["light_gate"] = {
        "marker": str(light.marker),
        "marker_removed": not light.marker.exists(),
        "protected_before": dict(light.before),
        "changed": list(changed),
    }
    if a4 is not None:
        summary["a4"] = a4_counts(search_dir, a4.summary_file)
    caps_from = a4_settings
    if caps_from is None and a4 is not None and getattr(monitor, "A4Settings", None) is not None:
        caps_from = monitor.A4Settings()
    summary[paper_log.USE_KEY] = use_beside_limits(
        rows=rows,
        budget=opts.solve_budget,
        wall_s=summary["wall_s"],
        deadline_min=deadline_min,
        session_events=session_log_events(work / "session_log.jsonl"),
        restart_limit=restart_n,
        a4=summary.get("a4"),
        a4_caps=None
        if caps_from is None
        else {
            "max_calls": caps_from.max_calls,
            "a4_wall_cap_s": caps_from.a4_wall_cap_s,
            "max_restarts_by_a4": getattr(caps_from, "max_restarts_by_a4", None),
        },
        backbone_runs=state.get("backbone_runs"),
        calls_per_run=getattr(opts, "backbone_evals_per_run", None),
    )
    paper_log.write_summary(search_dir, summary)
    if code == EXIT_DONE:
        folder.update_invocation(ended=f"done: {arm} search, stop {state['stop_rule']}")
    return finish(code, message)


def command_parser(prog: str = "python -m sketch2sim.optim.run_search") -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=prog,
        description="Run one search from a plain base folder (sprint brief A-S1).",
    )
    parser.add_argument("--base", type=Path, required=True, help="the plain base folder")
    parser.add_argument(
        "--variables", type=Path, help="required with --agents off; with --agents on A1 proposes"
    )
    parser.add_argument("--workbook", type=Path, required=True)
    parser.add_argument("--run-folder", type=Path, required=True, help="runs/<name>")
    parser.add_argument("--arm", choices=ARMS, required=True)
    parser.add_argument(
        "--costing",
        choices=COSTINGS,
        default="screening",
        help="CapEx: A-S2's screening estimate (the only one; a bench run with the strict "
        "engine goes through " + BENCH_MODULE + ")",
    )
    parser.add_argument("--seed", type=int, required=True)
    parser.add_argument("--deadline-min", type=float, required=True)
    parser.add_argument("--verify-front", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument(
        "--solve-budget", type=int, help="override optimizer.solve_budget (recorded)"
    )
    parser.add_argument(
        "--optimizer",
        action="append",
        metavar="KEY=VALUE",
        help="override one optimizer setting (morris_r=4, stopping.hv_window=20 ...), "
        "inside the workbook row's range, recorded like --seed; repeatable",
    )
    parser.add_argument(
        "--morris-r", type=int, help="the same as --optimizer morris_r=N"
    )
    parser.add_argument(
        "--backbone-evals",
        type=int,
        help="the same as --optimizer backbone_evals_per_run=N",
    )
    parser.add_argument("--protected", type=Path, action="append")
    parser.add_argument("--marker", type=Path)
    parser.add_argument("--hv-frame", type=Path)
    parser.add_argument("--progress-note", type=Path)
    parser.add_argument("--stream", default="A-S1")
    parser.add_argument(
        "--fork-root", type=Path, help="FORK (default: the main checkout of this code)"
    )
    parser.add_argument("--agents", choices=("off", "on"), default="off")
    parser.add_argument("--live-llm", action="store_true")
    parser.add_argument(
        "--cards",
        metavar="AGENTS",
        help="the agents that get the handbook's cards, a comma-separated list: here only "
        "a1 (left out: no agent); needs --agents on and --live-llm",
    )
    parser.add_argument(
        "--reactions",
        type=Path,
        metavar="PATH",
        help="the user sheet's reactions.json: each temperature limit at a reactor unit is "
        "judged at its beds' outlets (one entry per bed); on a base made by the chain its "
        "SHA-256 must be the hand-over note's",
    )
    parser.add_argument(
        "--try-of-record",
        action="store_true",
        help="end the run at once when A1, A2 or A3 takes its fallback (or A4 at the "
        "drill's crash trigger): no HYSYS time on a run that cannot count",
    )
    parser.add_argument(
        "--crash-drill-after",
        type=_drill_row,
        metavar="K|init2",
        help="end the run's own HYSYS once, after search row K, or with init2 after the "
        "initial design's first row (worked out once the variables are known: 2 + morris_r x "
        "(searched + 1)); a development case only, never a test; also with --agents off: the "
        "crash-only smoke",
    )
    parser.add_argument(
        "--restart-limit",
        type=int,
        metavar="N",
        help="HYSYS restarts in a row before the session stops (the session's own default "
        "when absent; amendment 22, 22.3, item 9)",
    )
    parser.add_argument(
        "--restart-wait-step-s",
        type=float,
        metavar="S",
        help="the wait before each restart after the first in a row: S times (n - 1) s, "
        "at most the session's longest wait",
    )
    parser.add_argument(
        "--a4-max-calls", type=int, metavar="N", help="A4's calls per run (with A4's observer)"
    )
    parser.add_argument(
        "--a4-wall-cap-s", type=float, metavar="S", help="A4's time per run, s (with A4's observer)"
    )
    return parser


def _drill_row(text: str) -> int | str:
    try:
        return int(text)
    except ValueError:
        return text


def main(
    argv: Sequence[str] | None = None,
    *,
    make_engine: Callable[[Mapping[str, Any], Any, pb.PlainBase], Any] | None = None,
    finish_bench: Callable[..., Any] | None = None,
    prog: str = "python -m sketch2sim.optim.run_search",
) -> int:
    args = command_parser(prog).parse_args(argv)
    optimizer: dict[str, str] = {}
    for item in args.optimizer or ():
        key, sep, value = item.partition("=")
        if not sep or not key.strip() or key.strip() in optimizer:
            print(f"refused: --optimizer is KEY=VALUE, once per key, not {item!r}")
            return EXIT_SETTINGS
        optimizer[key.strip()] = value.strip()
    for key, value in (
        ("morris_r", args.morris_r),
        ("backbone_evals_per_run", args.backbone_evals),
    ):
        if value is not None:
            if key in optimizer:
                print(f"refused: {key} given twice (an alias and --optimizer)")
                return EXIT_SETTINGS
            optimizer[key] = str(value)
    return run(
        base=args.base,
        variables=args.variables,
        workbook=args.workbook,
        run_folder=args.run_folder,
        arm=args.arm,
        seed=args.seed,
        deadline_min=args.deadline_min,
        verify_front=args.verify_front,
        dry_run=args.dry_run,
        solve_budget=args.solve_budget,
        optimizer=optimizer,
        costing="injected" if make_engine is not None else args.costing,
        make_engine=make_engine,
        finish_bench=finish_bench,
        protected=args.protected,
        marker=args.marker,
        hv_frame=args.hv_frame,
        progress_note=args.progress_note,
        fork=args.fork_root,
        stream=args.stream,
        agents=args.agents == "on",
        live_llm=args.live_llm,
        try_of_record=args.try_of_record,
        cards=args.cards,
        reactions=args.reactions,
        crash_drill_after=args.crash_drill_after,
        restart_limit=args.restart_limit,
        restart_wait_step_s=args.restart_wait_step_s,
        a4_max_calls=args.a4_max_calls,
        a4_wall_cap_s=args.a4_wall_cap_s,
        command=" ".join([prog, *(argv or sys.argv[1:])]),
    )


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
