"""The deterministic settings loader C0 (plan section 5, row C0).

C0 reads the settings workbook once per run, before HYSYS starts, so a bad
workbook costs seconds:

1. :func:`load_settings` reads the workbook's bytes once (:mod:`.workbook`
   refuses every cell that could be read wrongly), checks each row, builds the
   resolved settings and validates them with the pydantic model (:mod:`.model`).
   A blank required row goes to ``blank_required`` for the Knowledge Agent
   C1.1; a blank ``run_name`` is refused (decided 2026-11-12), because no source
   can fill a folder name. A price dated outside the cost year is recorded in
   ``basis_flags``, not refused.
2. :func:`apply_fills` takes C1.1's fills (from M3) and re-validates them with
   the same model; a fill that fails raises :class:`FillError` (C1.1's stop).
3. :func:`freeze_settings` hashes the settings (canonical JSON of every key but
   ``workbook``, ``workbook_sha256``, ``read_at`` and ``sha256``), writes
   ``settings_resolved.json`` into the run folder and reports which settings
   keys changed since the last frozen state and whether they start a new
   search (A11c).

Every list in the file has one canonical order (rows by their key, flags
sorted), so re-sorting a Table in Excel changes neither the hash nor the report.

:func:`run_c0` runs the three steps for one invocation: it resolves the run
folder ``runs/<run_name>/``, refuses a changed image or Descriptor text under
the same name (A11d), copies the workbook into the folder and freezes the
settings.
"""

from __future__ import annotations

import copy
import datetime as dt
import hashlib
import json
import math
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from sketch2sim.optim import economics
from sketch2sim.optim.run_folder import (
    RUNS_ROOT,
    RunFolder,
    RunFolderError,
    iso,
    sha256_bytes,
    utc_now,
)
from sketch2sim.optim.settings.capex_inputs import capex_row_path
from sketch2sim.optim.settings.catalogue import (
    CAPEX_TABLES,
    HISTORICAL_LOADER_VERSION,
    KEYS,
    KEYS_BY_ROW_ID,
    LOADER_VERSION,
    MATERIAL_PATTERN,
    SHEETS_WITHOUT_SOURCES,
    TABLES_BY_NAME,
    UTILITY_RULES,
    KeySpec,
    TableSpec,
    norm,
    norm_unit,
)
from sketch2sim.optim.settings.errors import (
    BlankRequiredRows,
    FillError,
    Problem,
    SettingsError,
)
from sketch2sim.optim.settings.model import META_KEYS, validate_resolved
from sketch2sim.optim.settings.workbook import WideRow, WorkbookContent, read_workbook

TEMPLATE_PATH = Path(__file__).resolve().parent / "optim_settings.xlsx"

# Keys of settings_resolved.json that the search identity leaves out
# (MANIFEST_SCHEMAS.md section 12, A11b): a key is on this list only if it
# cannot change a ledger row. M2 fixes the list in code by that test; C0 uses
# it to say whether a settings change starts a new search (A11c).
SEARCH_IDENTITY_EXCLUDED: tuple[str, ...] = (
    "run.run_name",
    "run.notes",
    "run.answers_file",
    "run.weights",
    "economics.n_payback",
    "economics.payback_charge",
    "economics.sensitivity",
    "economics.reference_carbon_prices",
    "optimizer.solve_budget",
    "optimizer.stopping.hv_plateau_pct",
    "optimizer.stopping.hv_window",
) + META_KEYS

FILL_PROVENANCES = ("lit:", "kb:")
CRF_SOURCE = "plan section 9.3: CRF = i (1 + i)^n / ((1 + i)^n - 1), and 1/n at i = 0"
FILLED_LIST = "blank_rows_filled_by_C11"


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Fill:
    """A value the Knowledge Agent C1.1 supplies for a blank required row or price.

    ``target`` is the workbook row id (``run.purity_min``) or ``prices.<material>``.
    The provenance is C1.1's ``lit:<citation or URL>`` or ``kb:<row>``.
    """

    target: str
    value: float | int | str
    unit: str | None
    provenance: str
    source: str
    source_year: int
    confidence: float | None = None
    role: str | None = None
    heating_value: str | None = None
    basis: str | None = None


@dataclass(frozen=True)
class LoadedSettings:
    """The validated settings of one workbook, before they are frozen."""

    content: WorkbookContent
    workbook_path: Path
    workbook_sha256: str
    read_at: str
    data: dict[str, Any]
    ranges: dict[str, tuple[float | None, float | None]]
    origins: dict[str, str]
    workbook_bytes: bytes = field(repr=False, default=b"")
    fills: tuple[Fill, ...] = ()

    @property
    def run_name(self) -> str:
        return self.data["run"]["run_name"]["value"]

    @property
    def blank_required(self) -> list[str]:
        return list(self.data["blank_required"])

    @property
    def left_out(self) -> list[str]:
        """Rows of the prices and emissions sheets that this run's region leaves out."""
        return left_out_rows(self.content, self.data["run"]["region"]["value"])


@dataclass(frozen=True)
class Change:
    path: str
    old: Any
    new: Any
    in_search_identity: bool


@dataclass(frozen=True)
class ChangeReport:
    """What changed since the folder's last frozen settings (A11c)."""

    run_name: str
    sha256: str
    identity_sha256: str
    previous_sha256: str | None = None
    previous_run_id: str | None = None
    changes: tuple[Change, ...] = ()
    identity_changed: bool | None = None
    returns_to: tuple[str, str] | None = None  # (sha256, run_id) of an earlier state
    unreadable_baseline: bool = False

    @property
    def first(self) -> bool:
        return self.previous_sha256 is None

    @property
    def new_search(self) -> bool | None:
        """Whether the settings alone start a new search (None: no comparison)."""
        if self.first or self.identity_changed is None:
            return None if self.returns_to is None else False
        if not self.identity_changed or self.returns_to is not None:
            return False
        return True

    def text(self) -> str:
        lines = [
            f"C0: settings of run '{self.run_name}' frozen in settings_resolved.json "
            f"(sha256 {self.sha256[:12]})."
        ]
        if self.first:
            lines.append("First frozen settings of this run folder.")
            return "\n".join(lines)
        if self.unreadable_baseline:
            lines.append(
                f"The last frozen state ({self.previous_sha256[:12]}, run_id "
                f"{self.previous_run_id}) cannot be read from settings/, so the changed "
                "keys cannot be listed."
            )
        elif not self.changes:
            lines.append(
                f"No settings key changed since the last frozen state (run_id "
                f"{self.previous_run_id})."
            )
            return "\n".join(lines)
        else:
            lines.append(
                f"Settings keys changed since the last frozen state "
                f"({self.previous_sha256[:12]}, run_id {self.previous_run_id}):"
            )
            for change in self.changes:
                tag = (
                    "search identity"
                    if change.in_search_identity
                    else "not in the search identity"
                )
                lines.append(
                    f"  {change.path}: {_short(change.old)} -> {_short(change.new)}   "
                    f"[{tag}]"
                )
        if self.identity_changed is False:
            lines.append(
                "No changed key is part of the search identity: the settings alone do "
                "not start a new search, and the ledger is kept."
            )
        elif self.returns_to is not None:
            sha, run_id = self.returns_to
            lines.append(
                "The settings part of the search identity equals that of the earlier "
                f"state frozen by run_id {run_id} ({sha[:12]}): its search is re-entered, "
                "not started anew, when the manifest and variables.json are unchanged "
                "(A12)."
            )
        elif self.identity_changed:
            lines.append(
                "A changed key is part of the search identity: a new search starts (a "
                "new search folder beside the old one; nothing is overwritten)."
            )
        lines.append(
            "(A changed manifest or variables.json also changes the search identity; C0 "
            "does not see them.)"
        )
        return "\n".join(lines)


@dataclass(frozen=True)
class FrozenSettings:
    data: dict[str, Any]
    sha256: str
    path: Path
    run_id: str
    report: ChangeReport


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------


def load_settings(
    workbook: str | Path, *, now: dt.datetime | None = None
) -> LoadedSettings:
    """Read, check and validate a settings workbook; refuse it on any problem.

    The file is read once: the same bytes are parsed, hashed and later copied
    into the run folder. Cell problems are listed first, all at once; the row,
    range, unit and relation problems follow once every cell reads.
    """
    path = Path(workbook)
    try:
        raw = path.read_bytes()
    except OSError as exc:
        raise SettingsError([Problem(path.name, f"cannot be read ({exc})")]) from exc
    content = read_workbook(path, data=raw)
    problems = check_rows(content)
    meta = {
        "workbook": path.name,
        "workbook_sha256": sha256_bytes(raw),
        "loader_version": (
            LOADER_VERSION
            if CAPEX_TABLES.keys() <= content.wide.keys()
            else HISTORICAL_LOADER_VERSION
        ),
        "read_at": iso(now or utc_now()),
    }
    data, ranges, origins, resolve_problems = resolve(content, (), meta)
    problems.extend(resolve_problems)
    try:
        validate_resolved(data, ranges=ranges, origins=origins)
    except SettingsError as exc:
        problems.extend(exc.problems)
    if problems:
        raise SettingsError(problems)
    return LoadedSettings(
        content=content,
        workbook_path=path,
        workbook_sha256=meta["workbook_sha256"],
        read_at=meta["read_at"],
        data=data,
        ranges=ranges,
        origins=origins,
        workbook_bytes=raw,
    )


def check_rows(content: WorkbookContent) -> list[Problem]:
    """Row checks the resolved file cannot express: flags, bounds and sources."""
    problems: list[Problem] = []
    for row_id, row in content.long.items():
        spec = row.spec
        flag = row.get("required")
        if flag is not spec.required:
            problems.append(
                Problem(
                    row.ref("required"),
                    f"{row_id}: the required flag is fixed by the loader's schema "
                    f"({'TRUE' if spec.required else 'FALSE'})",
                )
            )
        low, high = row.get("min"), row.get("max")
        if not spec.is_numeric and (low is not None or high is not None):
            problems.append(
                Problem(row.ref("min"), f"{row_id}: a text key takes no min / max")
            )
        if low is not None and high is not None and low > high:
            problems.append(
                Problem(row.ref("min"), f"{row_id}: min {low!r} exceeds max {high!r}")
            )
        if spec.sheet not in SHEETS_WITHOUT_SOURCES and row.get("value") is not None:
            for column in ("source", "source_year"):
                if row.get(column) is None:
                    problems.append(
                        Problem(
                            row.ref(column), f"{row_id}: every row carries a {column}"
                        )
                    )
    return problems


def apply_fills(
    loaded: LoadedSettings, fills: list[Fill] | tuple[Fill, ...]
) -> LoadedSettings:
    """Add C1.1's fills and re-validate with the same model, or raise FillError."""
    all_fills = tuple(loaded.fills) + tuple(fills)
    problems = check_fills(loaded.content, all_fills)
    if problems:
        raise FillError(problems)
    meta = {
        k: loaded.data[k]
        for k in ("workbook", "workbook_sha256", "loader_version", "read_at")
    }
    data, ranges, origins, resolve_problems = resolve(loaded.content, all_fills, meta)
    if resolve_problems:
        raise FillError(resolve_problems)
    validate_resolved(data, ranges=ranges, origins=origins, error=FillError)
    return replace(loaded, data=data, ranges=ranges, origins=origins, fills=all_fills)


def check_fills(content: WorkbookContent, fills: tuple[Fill, ...]) -> list[Problem]:
    problems: list[Problem] = []
    seen: set[str] = set()
    prices_table = TABLES_BY_NAME["tbl_prices"]
    for fill in fills:
        where = f"fill {fill.target}"
        if fill.target in seen:
            problems.append(Problem(where, "filled twice"))
        seen.add(fill.target)
        if not fill.provenance.startswith(FILL_PROVENANCES):
            problems.append(
                Problem(where, "a C1.1 fill carries a lit: or kb: provenance")
            )
        if not isinstance(fill.source, str) or not fill.source.strip():
            problems.append(Problem(where, "a C1.1 fill carries its source"))
        if not isinstance(fill.source_year, int) or isinstance(fill.source_year, bool):
            problems.append(Problem(where, "a C1.1 fill carries its source_year"))
        if fill.target.startswith("prices."):
            material = fill.target.split(".", 1)[1]
            if not MATERIAL_PATTERN.match(material):
                problems.append(
                    Problem(
                        where,
                        f"material id '{material}': lower-case letters, digits and '_'",
                    )
                )
            if not _is_number(fill.value):
                problems.append(
                    Problem(where, f"a price is a finite number, found {fill.value!r}")
                )
            if fill.unit not in prices_table.column("unit").choices:
                problems.append(
                    Problem(where, f"unit {fill.unit!r}: use USD/t or USD/GJ")
                )
            if (
                fill.role is not None
                and fill.role not in prices_table.column("role").choices
            ):
                problems.append(
                    Problem(
                        where,
                        f"role {fill.role!r} is not raw_material, by_product or fuel",
                    )
                )
            continue
        spec = KEYS_BY_ROW_ID.get(fill.target)
        if spec is None:
            problems.append(
                Problem(
                    where,
                    "not a workbook row; C1.1 fills blank required rows and prices",
                )
            )
            continue
        row = content.long.get(spec.row_id)
        if (
            spec.kind == "run_name"
            or not spec.required
            or row is None
            or row.get("value") is not None
        ):
            problems.append(
                Problem(where, "not a blank required row; C1.1 fills only those")
            )
            continue
        if spec.is_numeric and not _is_number(fill.value):
            problems.append(
                Problem(where, f"a finite number is expected, found {fill.value!r}")
            )
        elif spec.kind == "integer" and float(fill.value) != int(fill.value):
            problems.append(
                Problem(where, f"a whole number is expected, found {fill.value!r}")
            )
        if not spec.is_numeric and not isinstance(fill.value, str):
            problems.append(Problem(where, f"text is expected, found {fill.value!r}"))
    return problems


def _is_number(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
    )


# ---------------------------------------------------------------------------
# Resolving the workbook into settings_resolved.json
# ---------------------------------------------------------------------------


def resolve(
    content: WorkbookContent, fills: tuple[Fill, ...], meta: dict[str, Any]
) -> tuple[dict[str, Any], dict, dict, list[Problem]]:
    """Build the resolved settings from the workbook rows and the fills (pure)."""
    problems: list[Problem] = []
    data: dict[str, Any] = dict(meta)
    for section in ("run", "economics", "utilities", "prices", "emissions", "sizing"):
        data[section] = {}
    data["correlations"] = []
    data["optimizer"] = {}
    ranges: dict[str, tuple[float | None, float | None]] = {}
    origins: dict[str, str] = {}
    fills_by_target = {f.target: f for f in fills}
    blank_required: list[str] = []
    filled: list[str] = []

    for spec in KEYS:
        row = content.long[spec.row_id]
        dotted = ".".join(spec.path)
        origins[dotted] = row.ref("value")
        origins[dotted + ".unit"] = row.ref("unit")
        ranges[dotted] = (row.get("min"), row.get("max"))
        unit = row.get("unit")
        setting: dict[str, Any] = {
            "value": row.get("value"),
            "unit": norm_unit(unit) if isinstance(unit, str) else unit,
            "provenance": f"workbook:{spec.row_id}",
            "source": row.get("source"),
            "source_year": row.get("source_year"),
        }
        if setting["value"] is None and spec.required and spec.kind != "run_name":
            fill = fills_by_target.get(spec.row_id)
            if fill is None:
                setting["provenance"] = "missing"
                blank_required.append(spec.row_id)
            else:
                setting = _setting_from_fill(spec, fill)
                filled.append(spec.row_id)
        _set_path(data, spec.path, setting)

    _derive_economics(data["economics"])
    data["economics"]["sensitivity"] = _sorted_rows(
        [
            _sensitivity_row(row, origins)
            for row in content.wide.get("tbl_annualization_sensitivity", [])
        ],
        "label",
    )
    data["economics"]["reference_carbon_prices"] = _sorted_rows(
        [
            _wide_dict(
                row,
                f"economics.reference_carbon_prices.{row.get('label')}",
                origins,
                provenance=f"workbook:economics.reference_carbon_prices.{row.get('label')}",
            )
            for row in content.wide.get("tbl_reference_carbon_prices", [])
        ],
        "label",
    )

    utilities: dict[str, Any] = {}
    for row in content.wide.get("tbl_utilities", []):
        name = _canonical_utility(row.get("utility"))
        utilities[name] = _wide_dict(
            row,
            f"utilities.{name}",
            origins,
            drop=("utility",),
            provenance=f"workbook:utilities.{name}",
        )
    order = list(UTILITY_RULES)
    data["utilities"] = dict(
        sorted(
            utilities.items(),
            key=lambda kv: (
                order.index(kv[0]) if kv[0] in order else len(order),
                kv[0],
            ),
        )
    )

    region = data["run"]["region"]["value"]
    _select_prices(content, fills, region, data, origins, filled, problems)
    _select_emissions(content, region, data, origins, problems)
    data["prices"] = dict(sorted(data["prices"].items()))
    data["emissions"] = dict(sorted(data["emissions"].items()))

    heating_values = {}
    for row in content.wide.get("tbl_heating_values", []):
        component = row.get("component")
        label = f"heating_values.{component}"
        heating_values[component] = _wide_dict(
            row, label, origins, drop=("component",), provenance=f"workbook:{label}"
        )
    data["heating_values"] = dict(sorted(heating_values.items()))

    u_by_service: dict[str, Any] = {}
    for row in content.wide.get("tbl_u_by_service", []):
        service = row.get("service")
        label = f"sizing.u_by_service_W_m2K.{service}"
        origins[label] = row.ref("U_W_m2K")
        origins[label + ".source"] = row.ref("source")
        origins[label + ".source_year"] = row.ref("source_year")
        u_by_service[service] = {
            "value": row.get("U_W_m2K"),
            "unit": "W/m2K",
            "provenance": f"workbook:sizing.u_by_service.{service}",
            "source": row.get("source"),
            "source_year": row.get("source_year"),
        }
    data["sizing"]["u_by_service_W_m2K"] = dict(
        sorted(u_by_service.items(), key=lambda kv: (norm(kv[0]), kv[0]))
    )

    # The correlations' free-text note stays in the workbook, like every long-form
    # note: editing a remark must not change the settings hash or the search.
    data["correlations"] = _sorted_rows(
        [
            _wide_dict(
                row,
                f"correlations.{row.get('equipment_class')}",
                origins,
                drop=("note",),
                provenance=f"workbook:correlations.{row.get('equipment_class')}",
            )
            for row in content.wide.get("tbl_correlations", [])
        ],
        "equipment_class",
    )

    if CAPEX_TABLES.keys() & content.wide.keys():
        if not CAPEX_TABLES.keys() <= content.wide.keys():
            problems.append(
                Problem(
                    "capex_inputs",
                    "all three scoped CapEx tables must be present together",
                )
            )
        else:
            data["capex_inputs"] = {}
            for table_name, section in CAPEX_TABLES.items():
                spec = TABLES_BY_NAME[table_name]
                rows = []
                for row in content.wide[table_name]:
                    label = capex_row_path(section, row)
                    rows.append(
                        _wide_dict(row, label, origins, provenance=f"workbook:{label}")
                    )
                data["capex_inputs"][section] = sorted(
                    rows,
                    key=lambda r: tuple(
                        (norm(str(r[k])), str(r[k])) for k in spec.key_columns
                    ),
                )

    data["blank_required"] = blank_required
    data[FILLED_LIST] = sorted(filled)
    data["basis_flags"] = _basis_flags(data)
    data["sha256"] = None
    _order_sections(data)
    return data, ranges, origins, problems


def _sorted_rows(rows: list[dict[str, Any]], key: str) -> list[dict[str, Any]]:
    """Rows in the order of their key column, so Table row order never matters."""
    return sorted(rows, key=lambda r: (norm(str(r[key])), str(r[key])))


def _setting_from_fill(spec: KeySpec, fill: Fill) -> dict[str, Any]:
    value: Any = fill.value
    if spec.kind == "number":
        value = float(value)
    elif spec.kind == "integer":
        value = int(value)
    setting = {
        "value": value,
        "unit": norm_unit(fill.unit) if fill.unit else None,
        "provenance": fill.provenance,
        "source": fill.source,
        "source_year": fill.source_year,
    }
    if fill.confidence is not None:
        setting["confidence"] = float(fill.confidence)
    return setting


def _set_path(data: dict, path: tuple[str, ...], value: Any) -> None:
    node = data
    for part in path[:-1]:
        node = node.setdefault(part, {})
    node[path[-1]] = value


def _derive_economics(section: dict[str, Any]) -> None:
    i = section["interest_rate"]["value"]
    n = section["n_life"]["value"]
    section["crf"] = {
        "value": _safe(economics.crf, i, n),
        "unit": "1/y",
        "provenance": "derived:crf(economics.interest_rate, economics.n_life)",
        "source": CRF_SOURCE,
        "source_year": None,
    }
    section["payback_charge"] = {
        "value": _safe(economics.payback_charge, section["n_payback"]["value"]),
        "unit": "1/y",
        "provenance": "derived:1/economics.n_payback",
        "source": "plan section 9.3: annual capital charge of a simple payback period",
        "source_year": None,
    }


def _safe(function: Callable[..., float], *args: Any) -> float | None:
    if any(a is None for a in args):
        return None
    try:
        result = float(function(*args))
    except (ValueError, ZeroDivisionError, OverflowError):
        return None  # the model refuses the inputs themselves
    return result if math.isfinite(result) else None


def _sensitivity_row(row: WideRow, origins: dict[str, str]) -> dict[str, Any]:
    label = row.get("label")
    out = _wide_dict(
        row,
        f"economics.sensitivity.{label}",
        origins,
        provenance=f"workbook:economics.sensitivity.{label}",
    )
    out["crf"] = _safe(economics.crf, out["interest_rate"], out["n_life"])
    return out


def _wide_dict(
    row: WideRow,
    label: str,
    origins: dict[str, str],
    *,
    drop: tuple[str, ...] = (),
    provenance: str,
) -> dict[str, Any]:
    """One wide row as a dict, with choice cells mapped to their canonical spelling."""
    table: TableSpec = row.table
    out: dict[str, Any] = {}
    for col in table.columns:
        if col.name in drop:
            continue
        value = row.get(col.name)
        if isinstance(value, str):
            if col.choices:
                value = next((c for c in col.choices if norm(c) == norm(value)), value)
            elif col.name == "unit":
                value = norm_unit(value)
        out[col.name] = value
    labels = (label,)
    if table.name in CAPEX_TABLES:
        # Diagnostic checks see canonical choice spellings. A workbook may
        # supply another accepted spelling, which its provenance still identifies.
        resolved_label = capex_row_path(CAPEX_TABLES[table.name], out)
        if resolved_label != label:
            labels = (label, resolved_label)
    for row_label in labels:
        origins[row_label] = row.ref(table.key_columns[0])
        for name in out:
            origins[f"{row_label}.{name}"] = row.ref(name)
    out["provenance"] = provenance
    return out


def _canonical_utility(name: Any) -> str:
    text = str(name)
    return next((u for u in UTILITY_RULES if norm(u) == norm(text)), text)


def _select_prices(
    content: WorkbookContent,
    fills: tuple[Fill, ...],
    region: str | None,
    data: dict[str, Any],
    origins: dict[str, str],
    filled: list[str],
    problems: list[Problem],
) -> None:
    """Keep the price rows of the run's region (one region across prices and grid)."""
    prices: dict[str, Any] = data["prices"]
    if region is not None:
        for row in content.wide.get("tbl_prices", []):
            if norm(str(row.get("region"))) != norm(region):
                continue
            material = str(row.get("material")).casefold()
            prices[material] = _wide_dict(
                row,
                f"prices.{material}",
                origins,
                drop=("material",),
                provenance=f"workbook:prices.{material}",
            )
    for fill in fills:
        if not fill.target.startswith("prices."):
            continue
        material = fill.target.split(".", 1)[1]
        existing = prices.get(material)
        if existing is not None and existing["value"] is not None:
            problems.append(
                Problem(
                    f"fill {fill.target}",
                    "the workbook already prices this material; C1.1 fills only blank "
                    "or missing prices",
                )
            )
            continue
        role = fill.role or (existing or {}).get("role")
        prices[material] = {
            "role": role,
            "value": float(fill.value),
            "unit": norm_unit(fill.unit) if fill.unit else None,
            "heating_value": fill.heating_value
            or (existing or {}).get("heating_value"),
            "basis": fill.basis or (existing or {}).get("basis"),
            "source_year": fill.source_year,
            "region": region,
            "source": fill.source,
            "provenance": fill.provenance,
        }
        if fill.confidence is not None:
            prices[material]["confidence"] = float(fill.confidence)
        filled.append(fill.target)


def _select_emissions(
    content: WorkbookContent,
    region: str | None,
    data: dict[str, Any],
    origins: dict[str, str],
    problems: list[Problem],
) -> None:
    """Keep every fuel factor (global) and the grid and vent rows of the run's region."""
    emissions: dict[str, Any] = data["emissions"]
    for row in content.wide.get("tbl_emissions", []):
        stream = str(row.get("stream")).casefold()
        row_region = str(row.get("region"))
        if not stream.endswith("_combustion"):
            if region is None or norm(row_region) != norm(region):
                continue
        if stream in emissions:
            problems.append(
                Problem(
                    row.ref("stream"),
                    f"two rows of '{stream}' apply to this run; keep one",
                )
            )
            continue
        emissions[stream] = _wide_dict(
            row,
            f"emissions.{stream}",
            origins,
            drop=("stream",),
            provenance=f"workbook:emissions.{stream}",
        )


def left_out_rows(content: WorkbookContent, region: str | None) -> list[str]:
    """Price, grid and vent rows of other regions: left out by design, listed so a
    misspelt region is seen rather than silently ignored."""
    out = []
    for row in content.wide.get("tbl_prices", []):
        if region is None or norm(str(row.get("region"))) != norm(region):
            out.append(
                f"prices '{row.get('material')}' of region '{row.get('region')}' "
                f"({row.ref('region')})"
            )
    for row in content.wide.get("tbl_emissions", []):
        if str(row.get("stream")).casefold().endswith("_combustion"):
            continue
        if region is None or norm(str(row.get("region"))) != norm(region):
            out.append(
                f"emissions '{row.get('stream')}' of region '{row.get('region')}' "
                f"({row.ref('region')})"
            )
    return out


def _basis_flags(data: dict[str, Any]) -> list[str]:
    """Every price dated outside the cost year (recorded, never refused), sorted."""
    cost_year = data["economics"]["cost_year"]["value"]
    if cost_year is None:
        return []
    flags = []
    for material, row in data["prices"].items():
        if (
            row["value"] is not None
            and row["source_year"] is not None
            and row["source_year"] != cost_year
        ):
            flags.append(f"prices.{material}")
    for name, row in data["utilities"].items():
        if row.get("price_method") == "market" and row.get("price") is not None:
            if row.get("source_year") is not None and row["source_year"] != cost_year:
                flags.append(f"utilities.{name}")
    return sorted(flags)


_SECTION_ORDER = (
    "workbook",
    "workbook_sha256",
    "loader_version",
    "read_at",
    "run",
    "economics",
    "utilities",
    "prices",
    "emissions",
    "heating_values",
    "sizing",
    "correlations",
    "capex_inputs",
    "optimizer",
    "blank_required",
    FILLED_LIST,
    "basis_flags",
    "sha256",
)


def _order_sections(data: dict[str, Any]) -> None:
    ordered = {k: data[k] for k in _SECTION_ORDER if k != "capex_inputs" or k in data}
    data.clear()
    data.update(ordered)


# ---------------------------------------------------------------------------
# Hashing, the search identity's settings part and the change report
# ---------------------------------------------------------------------------


def canonical_json(obj: Any) -> bytes:
    """Sorted keys, no whitespace, no NaN: the bytes every hash is taken over."""
    return json.dumps(
        obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    ).encode("utf-8")


def settings_sha256(data: dict[str, Any]) -> str:
    """sha256 of every key except workbook, workbook_sha256, read_at and sha256."""
    payload = {k: v for k, v in data.items() if k not in META_KEYS}
    return hashlib.sha256(canonical_json(payload)).hexdigest()


def setting_path_of_row(row_id: str) -> str:
    """The settings path a workbook row id (or ``prices.<material>``) lands on."""
    spec = KEYS_BY_ROW_ID.get(row_id)
    return ".".join(spec.path) if spec is not None else row_id


def in_search_identity(path: str) -> bool:
    """Whether a settings path (a flattened leaf) is part of the search identity.

    An entry of ``blank_rows_filled_by_C11`` counts as the row it names: whether
    C1.1 filled a key the identity leaves out cannot change a row either.
    """
    prefix = FILLED_LIST + "["
    if path.startswith(prefix):
        return in_search_identity(
            setting_path_of_row(path[len(prefix) :].split("]")[0])
        )
    return not any(
        path == key or path.startswith(key + ".") or path.startswith(key + "[")
        for key in SEARCH_IDENTITY_EXCLUDED
    )


def settings_identity_payload(data: dict[str, Any]) -> dict[str, Any]:
    """The settings part of the search identity (MANIFEST_SCHEMAS.md section 12):
    the file without the keys that cannot change a row. M2 hashes it together with
    the gated manifest, variables.json and the evaluation code's version."""
    payload = copy.deepcopy({k: v for k, v in data.items() if k not in META_KEYS})
    for key in SEARCH_IDENTITY_EXCLUDED:
        if key in META_KEYS:
            continue
        *parents, leaf = key.split(".")
        node: Any = payload
        for part in parents:
            node = node.get(part, {}) if isinstance(node, dict) else {}
        if isinstance(node, dict):
            node.pop(leaf, None)
    payload[FILLED_LIST] = [
        row
        for row in payload.get(FILLED_LIST, [])
        if in_search_identity(setting_path_of_row(row))
    ]
    return payload


def settings_identity_sha256(data: dict[str, Any]) -> str:
    return hashlib.sha256(canonical_json(settings_identity_payload(data))).hexdigest()


class _Absent:
    def __repr__(self) -> str:
        return "(absent)"


_ABSENT = _Absent()
_CAPEX_CHANGE_KEYS = {
    f"capex_inputs.{section}": TABLES_BY_NAME[name].key_columns
    for name, section in CAPEX_TABLES.items()
}


def _flatten(obj: Any, prefix: str = "") -> dict[str, Any]:
    """Leaves by path; list items by their key column or, for strings, by value."""
    out: dict[str, Any] = {}
    if isinstance(obj, dict):
        for key, value in obj.items():
            out.update(_flatten(value, f"{prefix}.{key}" if prefix else str(key)))
    elif isinstance(obj, list):
        columns = _CAPEX_CHANGE_KEYS.get(prefix)
        for index, value in enumerate(obj):
            if columns and isinstance(value, dict) and all(k in value for k in columns):
                key = canonical_json([value[k] for k in columns]).decode("utf-8")
                out.update(_flatten(value, prefix + key))
                continue
            if isinstance(value, dict):
                tag = value.get("label", value.get("equipment_class", index))
            elif isinstance(value, str):
                tag = value
            else:
                tag = index
            out.update(_flatten(value, f"{prefix}[{tag}]"))
    else:
        out[prefix] = obj
    return out


def compare_settings(previous: dict[str, Any], current: dict[str, Any]) -> list[Change]:
    """Every leaf that differs between two settings states, with its identity class."""
    old = _flatten({k: v for k, v in previous.items() if k not in META_KEYS})
    new = _flatten({k: v for k, v in current.items() if k not in META_KEYS})
    changes = []
    for path in sorted(set(old) | set(new)):
        before, after = old.get(path, _ABSENT), new.get(path, _ABSENT)
        if before != after or type(before) is not type(after):
            shown = path[: -len(".value")] if path.endswith(".value") else path
            changes.append(Change(shown, before, after, in_search_identity(path)))
    return changes


def _short(value: Any) -> str:
    text = repr(value)
    return text if len(text) <= 60 else text[:57] + "..."


def _verified_state(folder: RunFolder, digest: str) -> dict[str, Any] | None:
    """A frozen state from settings/<sha256>.json whose content matches its name."""
    state = folder.read_state(digest)
    if state is None:
        return None
    try:
        return state if settings_sha256(state) == digest else None
    except (TypeError, ValueError):
        return None


def change_report(folder: RunFolder, data: dict[str, Any]) -> ChangeReport:
    """Compare frozen settings with the folder's last frozen state (A11c).

    The baseline is the state the manifest last froze, read from the write-once
    history and checked against its hash, not whatever settings_resolved.json
    holds. When the settings part of the search identity changed, the earlier
    states are searched for the same identity: settings that return to one of
    them re-enter its search rather than start a new one.
    """
    run_name = data["run"]["run_name"]["value"]
    identity = settings_identity_sha256(data)
    states = folder.frozen_states()
    report = ChangeReport(run_name, data["sha256"], identity)
    if not states:
        return report
    last_sha, last_run = states[-1]
    if data["sha256"] == last_sha:  # the same state: nothing changed, even if its
        return replace(  # history file was damaged since (the freeze repairs it)
            report,
            previous_sha256=last_sha,
            previous_run_id=last_run,
            identity_changed=False,
        )
    previous = _verified_state(folder, last_sha)
    if previous is None:
        report = replace(
            report,
            previous_sha256=last_sha,
            previous_run_id=last_run,
            unreadable_baseline=True,
        )
        earlier = states
    else:
        changed = settings_identity_sha256(previous) != identity
        report = replace(
            report,
            previous_sha256=last_sha,
            previous_run_id=last_run,
            changes=tuple(compare_settings(previous, data)),
            identity_changed=changed,
        )
        if not changed:
            return report
        earlier = states[:-1]
    for digest, run_id in reversed(earlier):
        state = _verified_state(folder, digest)
        if state is not None and settings_identity_sha256(state) == identity:
            return replace(report, returns_to=(digest, run_id))
    return report


def freeze_settings(loaded: LoadedSettings, folder: RunFolder) -> FrozenSettings:
    """Hash and write settings_resolved.json; report the changed keys (A11c)."""
    if loaded.blank_required:
        cells = {
            r: loaded.origins.get(".".join(KEYS_BY_ROW_ID[r].path), r)
            for r in loaded.blank_required
        }
        raise BlankRequiredRows(loaded.blank_required, cells)
    if folder.run_id is None:
        raise RunFolderError(
            "freeze_settings needs an invocation: call RunFolder.begin_invocation first"
        )
    data = copy.deepcopy(loaded.data)
    data["sha256"] = settings_sha256(data)
    report = change_report(folder, data)
    intact = _verified_state(folder, data["sha256"]) is not None
    path = folder.write_settings(
        data,
        history_intact=intact if folder.state_path(data["sha256"]).exists() else None,
    )
    record: dict[str, Any] = {
        "settings_sha256": data["sha256"],
        "settings_identity_sha256": report.identity_sha256,
        "settings_changed": [c.path for c in report.changes],
        "new_search_from_settings": report.new_search,
    }
    if report.returns_to is not None:
        record["settings_return_to"] = report.returns_to[0]
    folder.update_invocation(**record)
    return FrozenSettings(
        data=data, sha256=data["sha256"], path=path, run_id=folder.run_id, report=report
    )


def run_c0(
    image: str | Path,
    workbook: str | Path,
    runs_root: str | Path = RUNS_ROOT,
    *,
    fills: tuple[Fill, ...] = (),
    now: dt.datetime | None = None,
    run_id: str | None = None,
    echo: Callable[[str], Any] | None = print,
) -> FrozenSettings:
    """C0 for one invocation: load, resolve the run folder, copy, freeze.

    Refusals (a bad workbook, a blank run name, a changed or missing image or
    Descriptor text under the same run name) are raised before anything is
    written.
    """
    loaded = load_settings(workbook, now=now)
    folder = RunFolder(runs_root, loaded.run_name)
    inputs = folder.check_inputs(image)
    folder.begin_invocation(
        inputs=inputs,
        workbook_bytes=loaded.workbook_bytes,
        workbook_sha256=loaded.workbook_sha256,
        loader_version=loaded.data["loader_version"],
        run_id=run_id,
        now=now,
    )
    if fills:
        try:
            loaded = apply_fills(loaded, fills)
        except FillError:
            folder.update_invocation(ended="stop (a): a C1.1 fill failed re-validation")
            raise
    if loaded.blank_required:
        folder.update_invocation(
            ended="stop: blank required workbook rows (C1.1 is built at M3)",
            blank_required=loaded.blank_required,
        )
    frozen = freeze_settings(loaded, folder)
    if echo is not None:
        echo(frozen.report.text())
        if loaded.left_out:
            echo(
                "Rows of other regions, not used by this run: "
                + "; ".join(loaded.left_out)
            )
    return frozen


__all__ = [
    "SEARCH_IDENTITY_EXCLUDED",
    "TEMPLATE_PATH",
    "Change",
    "ChangeReport",
    "Fill",
    "FrozenSettings",
    "LoadedSettings",
    "apply_fills",
    "canonical_json",
    "change_report",
    "compare_settings",
    "freeze_settings",
    "in_search_identity",
    "load_settings",
    "run_c0",
    "settings_identity_payload",
    "settings_identity_sha256",
    "settings_sha256",
]
