"""Pydantic model of ``settings_resolved.json`` and its validation rules (C0).

The model is generated from the catalogue, with ``extra='forbid'`` and strict
types at every level, so a key the catalogue does not declare can never enter
the file. After the structure, the root model's validator checks the values
(MANIFEST_SCHEMAS.md section 10):

* ranges: the ``min`` / ``max`` cells of each long-form row and the hard limits
  of the catalogue (0 <= interest_rate < 1, operating_hours <= 8760, ...);
* a unit allow-list per key, and the unit of each utility's price;
* relations: n_dep <= n_life; cobyqa_radius_final < cobyqa_radius_init; the
  weights are not all zero; one region across the prices and the grid
  emission factor; the price method fixed per utility row; a declared
  heating-value basis on every per-GJ fuel quantity, with the fuel's
  ``ncv_over_gcv`` present.

The same model re-validates the file once the Knowledge Agent C1.1 has added
its fills; any problem is raised as :class:`SettingsError` (or
:class:`FillError` for fills) with every problem listed.
"""

from __future__ import annotations

from typing import Any

from pydantic import (
    BaseModel,
    ConfigDict,
    ValidationError,
    ValidationInfo,
    create_model,
    model_validator,
)

from sketch2sim.optim.settings.catalogue import (
    CAPEX_TABLES,
    EMISSION_STREAM_PATTERN,
    HEATING_VALUES,
    KEYS,
    LOADER_VERSION,
    MATERIAL_PATTERN,
    RUN_NAME_PATTERN,
    TABLES_BY_NAME,
    UTILITY_RULES,
    UV_CONSTANTS,
    WINDOWS_RESERVED_NAMES,
    ColumnSpec,
    Kind,
    TableSpec,
    norm,
)
from sketch2sim.optim.settings.errors import Problem, SettingsError

from .capex_inputs import capex_row_path, check_capex_inputs

META_KEYS: tuple[str, ...] = ("workbook", "workbook_sha256", "read_at", "sha256")


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class Setting(_Strict):
    """Every scalar of the file: value, unit, provenance, source, source year."""

    value: float | int | str | None
    unit: str | None
    provenance: str
    source: str | None
    source_year: int | None
    confidence: float | None = None


_KIND_TYPES: dict[Kind, Any] = {
    "number": float | None,
    "integer": int | None,
    "text": str | None,
    "run_name": str | None,
    "date": str | None,
    "flag": bool | None,
}


def _row_model(
    table: TableSpec, *, drop: tuple[str, ...] = (), extra: dict | None = None
):
    fields: dict[str, Any] = {
        c.name: (_KIND_TYPES[c.kind], ...) for c in table.columns if c.name not in drop
    }
    fields["provenance"] = (str, ...)
    fields.update(extra or {})
    model_name = "".join(part.title() for part in table.name.split("_")[1:]) + "Row"
    return create_model(model_name, __base__=_Strict, **fields)


SensitivityRow = _row_model(
    TABLES_BY_NAME["tbl_annualization_sensitivity"], extra={"crf": (float | None, ...)}
)
CarbonPriceRow = _row_model(TABLES_BY_NAME["tbl_reference_carbon_prices"])
UtilityRow = _row_model(TABLES_BY_NAME["tbl_utilities"], drop=("utility",))
PriceRow = _row_model(
    TABLES_BY_NAME["tbl_prices"],
    drop=("material",),
    extra={"confidence": (float | None, None)},
)
EmissionRow = _row_model(TABLES_BY_NAME["tbl_emissions"], drop=("stream",))
HeatingValueRow = _row_model(TABLES_BY_NAME["tbl_heating_values"], drop=("component",))
# The free-text note stays in the workbook (like every long-form note).
CorrelationRow = _row_model(TABLES_BY_NAME["tbl_correlations"], drop=("note",))

_SECTION_EXTRAS: dict[str, dict[str, Any]] = {
    "economics": {
        "crf": (Setting, ...),
        "payback_charge": (Setting, ...),
        "sensitivity": (list[SensitivityRow], ...),
        "reference_carbon_prices": (list[CarbonPriceRow], ...),
    },
    "sizing": {"u_by_service_W_m2K": (dict[str, Setting], ...)},
}


def _section_model(section: str):
    """Build the model of one section from the catalogue paths of its keys."""
    tree: dict[str, Any] = {}
    for spec in KEYS:
        if spec.path[0] != section:
            continue
        node = tree
        for part in spec.path[1:-1]:
            node = node.setdefault(part, {})
        node[spec.path[-1]] = Setting

    def build(name: str, node: dict[str, Any], extras: dict[str, Any]):
        fields: dict[str, Any] = {}
        for key, sub in node.items():
            if isinstance(sub, dict):
                fields[key] = (build(f"{name}_{key}", sub, {}), ...)
            else:
                fields[key] = (sub, ...)
        fields.update(extras)
        return create_model(name, __base__=_Strict, **fields)

    return build(section.title() + "Section", tree, _SECTION_EXTRAS.get(section, {}))


RunSection = _section_model("run")
EconomicsSection = _section_model("economics")
SizingSection = _section_model("sizing")
OptimizerSection = _section_model("optimizer")


CapexSection = create_model(
    "CapexSection",
    __base__=_Strict,
    **{
        section: (list[_row_model(TABLES_BY_NAME[name])], ...)
        for name, section in CAPEX_TABLES.items()
    },
)


class _RootChecks(_Strict):
    @model_validator(mode="after")
    def _check_values(self, info: ValidationInfo):
        if "capex_inputs" in self.model_fields_set and self.capex_inputs is None:
            raise ValueError("capex_inputs must contain all three tables when present")
        if self.loader_version == LOADER_VERSION and self.capex_inputs is None:
            raise ValueError(
                "the scoped loader version requires the complete capex_inputs section"
            )
        context = info.context or {}
        problems = check_values(
            self.model_dump(),
            ranges=context.get("ranges", {}),
            origins=context.get("origins", {}),
        )
        if problems:
            raise context.get("error", SettingsError)(problems)
        return self


ResolvedSettingsModel = create_model(
    "ResolvedSettings",
    __base__=_RootChecks,
    workbook=(str, ...),
    workbook_sha256=(str, ...),
    loader_version=(str, ...),
    read_at=(str, ...),
    run=(RunSection, ...),
    economics=(EconomicsSection, ...),
    utilities=(dict[str, UtilityRow], ...),
    prices=(dict[str, PriceRow], ...),
    emissions=(dict[str, EmissionRow], ...),
    heating_values=(dict[str, HeatingValueRow], ...),
    sizing=(SizingSection, ...),
    correlations=(list[CorrelationRow], ...),
    capex_inputs=(CapexSection | None, None),
    optimizer=(OptimizerSection, ...),
    blank_required=(list[str], ...),
    blank_rows_filled_by_C11=(list[str], ...),
    basis_flags=(list[str], ...),
    sha256=(str | None, None),
)


def validate_resolved(
    data: dict,
    *,
    ranges: dict[str, tuple[float | None, float | None]],
    origins: dict[str, str],
    error: type[SettingsError] = SettingsError,
) -> None:
    """Validate the resolved settings (structure, then values); raise on any problem."""
    try:
        ResolvedSettingsModel.model_validate(
            data, context={"ranges": ranges, "origins": origins, "error": error}
        )
    except ValidationError as exc:
        problems = [
            Problem(".".join(str(p) for p in err["loc"]) or "settings", err["msg"])
            for err in exc.errors()
        ]
        raise error(problems) from None


# ---------------------------------------------------------------------------
# Value checks
# ---------------------------------------------------------------------------


def get_path(data: dict, path: tuple[str, ...]) -> Any:
    node: Any = data
    for part in path:
        node = node[part]
    return node


def check_values(data: dict, *, ranges: dict, origins: dict) -> list[Problem]:
    problems: list[Problem] = []

    def where(path: str) -> str:
        ref = origins.get(path)
        return f"{ref} [{path}]" if ref else path

    # Long-form keys: units, hard limits, the workbook's min / max.
    for spec in KEYS:
        dotted = ".".join(spec.path)
        setting = get_path(data, spec.path)
        value, unit = setting["value"], setting["unit"]
        if spec.kind == "run_name":
            problems.extend(_check_run_name(value, where(dotted)))
        if spec.units:
            if unit is not None and unit not in spec.units:
                problems.append(
                    Problem(
                        where(dotted + ".unit"),
                        f"unit '{unit}' is not allowed; use {' or '.join(spec.units)}",
                    )
                )
            elif unit is None and value is not None:
                problems.append(
                    Problem(
                        where(dotted + ".unit"),
                        f"unit missing; use {' or '.join(spec.units)}",
                    )
                )
        elif unit is not None:
            problems.append(
                Problem(
                    where(dotted + ".unit"),
                    "a text key takes no unit; leave the unit cell blank",
                )
            )
        if value is None or spec.kind == "run_name":
            continue
        if spec.is_numeric:
            expected = int if spec.kind == "integer" else float
            if not isinstance(value, expected) or isinstance(value, bool):
                problems.append(
                    Problem(where(dotted), f"{spec.kind} expected, found {value!r}")
                )
                continue
            message = spec.limits.violated_by(value)
            if message:
                problems.append(Problem(where(dotted), f"{value!r} {message}"))
            low, high = ranges.get(dotted, (None, None))
            if low is not None and value < low:
                problems.append(
                    Problem(where(dotted), f"{value!r} is below the row's min {low!r}")
                )
            if high is not None and value > high:
                problems.append(
                    Problem(where(dotted), f"{value!r} is above the row's max {high!r}")
                )
        elif not isinstance(value, str):
            problems.append(Problem(where(dotted), f"text expected, found {value!r}"))

    scoped = data.get("capex_inputs")
    if scoped is not None:
        for table_name, section in CAPEX_TABLES.items():
            table = TABLES_BY_NAME[table_name]
            for row in scoped[section]:
                label = capex_row_path(section, row)
                problems.extend(_check_row_columns(table, row, label, where))
        problems.extend(check_capex_inputs(data, where))
    problems.extend(_check_relations(data, where))
    problems.extend(_check_tables(data, where))
    return problems


def _check_run_name(value: Any, where: str) -> list[Problem]:
    if value is None:
        return [
            Problem(
                where,
                "run_name is blank; name the run (it names the run folder runs/<run_name>/, "
                "so no source can fill it)",
            )
        ]
    if not isinstance(value, str) or not RUN_NAME_PATTERN.match(value):
        return [
            Problem(
                where,
                f"run_name {value!r} cannot name a folder: use letters, digits, '.', '_' and "
                "'-', start with a letter or digit, at most 64 characters",
            )
        ]
    if value.endswith(".") or value.split(".")[0].casefold() in WINDOWS_RESERVED_NAMES:
        return [
            Problem(where, f"run_name {value!r} is not a valid Windows folder name")
        ]
    return []


def _value(data: dict, *path: str) -> Any:
    return get_path(data, path)["value"]


def _check_relations(data: dict, where) -> list[Problem]:
    problems: list[Problem] = []
    n_life, n_dep = (
        _value(data, "economics", "n_life"),
        _value(data, "economics", "n_dep"),
    )
    if n_life is not None and n_dep is not None and n_dep > n_life:
        problems.append(
            Problem(where("economics.n_dep"), f"n_dep {n_dep} exceeds n_life {n_life}")
        )
    r_init = _value(data, "optimizer", "cobyqa_radius_init")
    r_final = _value(data, "optimizer", "cobyqa_radius_final")
    # check_values already reports an invalid type at the affected field.
    if (
        isinstance(r_init, float)
        and isinstance(r_final, float)
        and not r_final < r_init
    ):
        problems.append(
            Problem(
                where("optimizer.cobyqa_radius_final"),
                "cobyqa_radius_final must be below cobyqa_radius_init",
            )
        )
    weights = [
        _value(data, "run", "weights", k)
        for k in ("capex_MUSD", "opex_MUSD_y", "co2e_kg_t")
    ]
    if all(w is not None for w in weights) and not any(weights):
        problems.append(
            Problem(where("run.weights.capex_MUSD"), "the three weights are all zero")
        )
    return problems


def _check_row_columns(
    table: TableSpec,
    row: dict,
    label: str,
    where,
    *,
    skip_required: tuple[str, ...] = (),
) -> list[Problem]:
    problems: list[Problem] = []
    for col in table.columns:
        if col.name not in row:
            continue
        value = row[col.name]
        path = f"{label}.{col.name}"
        if value is None:
            if col.required and col.name not in skip_required:
                problems.append(Problem(where(path), "required cell is blank"))
            continue
        problems.extend(_check_cell(col, value, where(path)))
    return problems


def _check_cell(col: ColumnSpec, value: Any, where: str) -> list[Problem]:
    if col.choices and value not in col.choices:
        return [Problem(where, f"{value!r} is not one of {', '.join(col.choices)}")]
    if col.kind in ("number", "integer") and not isinstance(value, bool):
        message = col.limits.violated_by(value)
        if message:
            return [Problem(where, f"{value!r} {message}")]
    return []


def _check_tables(data: dict, where) -> list[Problem]:
    problems: list[Problem] = []
    economics = data["economics"]

    table = TABLES_BY_NAME["tbl_annualization_sensitivity"]
    for row in economics["sensitivity"]:
        problems.extend(
            _check_row_columns(
                table, row, f"economics.sensitivity.{row['label']}", where
            )
        )

    table = TABLES_BY_NAME["tbl_reference_carbon_prices"]
    for row in economics["reference_carbon_prices"]:
        label = f"economics.reference_carbon_prices.{row['label']}"
        problems.extend(_check_row_columns(table, row, label, where))
        if row["unit"] == "USD/t CO2e" and row["fx_to_USD"] not in (None, 1.0):
            problems.append(
                Problem(where(label + ".fx_to_USD"), "a USD row takes fx_to_USD = 1")
            )

    problems.extend(_check_utilities(data, where))
    problems.extend(_check_prices_and_emissions(data, where))
    problems.extend(_check_heating_values(data, where))

    table = TABLES_BY_NAME["tbl_u_by_service"]
    for service, setting in data["sizing"]["u_by_service_W_m2K"].items():
        label = f"sizing.u_by_service_W_m2K.{service}"
        if setting["value"] is None:
            problems.append(Problem(where(label), "required cell is blank"))
        else:
            problems.extend(
                _check_cell(table.column("U_W_m2K"), setting["value"], where(label))
            )
        for column in ("source", "source_year"):
            if setting[column] is None:
                problems.append(
                    Problem(where(f"{label}.{column}"), "required cell is blank")
                )

    table = TABLES_BY_NAME["tbl_correlations"]
    for row in data["correlations"]:
        label = f"correlations.{row['equipment_class']}"
        problems.extend(_check_row_columns(table, row, label, where))
        if (
            row["s_min"] is not None
            and row["s_max"] is not None
            and not row["s_min"] < row["s_max"]
        ):
            problems.append(Problem(where(label + ".s_max"), "s_max must exceed s_min"))
        cs = [row["C1"], row["C2"], row["C3"]]
        if any(c is not None for c in cs) and not all(c is not None for c in cs):
            problems.append(
                Problem(where(label + ".C1"), "give all three of C1, C2, C3 or none")
            )
        bs = [row["B1"], row["B2"]]
        if any(b is not None for b in bs) and not all(b is not None for b in bs):
            problems.append(
                Problem(where(label + ".B1"), "give both B1 and B2 or neither")
            )
    return problems


def _check_heating_values(data: dict, where) -> list[Problem]:
    problems: list[Problem] = []
    table = TABLES_BY_NAME["tbl_heating_values"]
    components = set()
    basis_locations = {}
    for component, row in data["heating_values"].items():
        label = f"heating_values.{component}"
        key = norm(component)
        if not key:
            problems.append(Problem(where(label), "a HYSYS component name is required"))
        elif key in components:
            problems.append(Problem(where(label), f"duplicate component '{component}'"))
        components.add(key)
        problems.extend(_check_row_columns(table, row, label, where))
        if isinstance(row["source"], str) and not row["source"].strip():
            problems.append(Problem(where(label + ".source"), "required cell is blank"))
        basis = row["basis"]
        if basis in HEATING_VALUES:
            basis_locations.setdefault(basis, where(label + ".basis"))
    if len(basis_locations) > 1:
        examples = ", ".join(
            f"{basis} at {location}"
            for basis, location in sorted(basis_locations.items())
        )
        problems.append(
            Problem(
                "heating_values",
                f"all components must use one basis, HHV or NCV ({examples})",
            )
        )
    return problems


def _check_utilities(data: dict, where) -> list[Problem]:
    problems: list[Problem] = []
    table = TABLES_BY_NAME["tbl_utilities"]
    utilities = data["utilities"]
    for name in UTILITY_RULES:
        if name not in utilities:
            problems.append(Problem("utilities", f"the row '{name}' is missing"))
    for name, row in utilities.items():
        label = f"utilities.{name}"
        rule = UTILITY_RULES.get(name)
        if rule is None:
            problems.append(
                Problem(
                    where(label),
                    f"unknown utility '{name}'; the rows are {', '.join(UTILITY_RULES)}",
                )
            )
            continue
        problems.extend(_check_row_columns(table, row, label, where))

        def need(*columns: str, why: str) -> None:
            for column in columns:
                if row[column] is None:
                    problems.append(
                        Problem(
                            where(f"{label}.{column}"), f"required on this row ({why})"
                        )
                    )

        def blank(*columns: str, why: str) -> None:
            for column in columns:
                if row[column] is not None:
                    problems.append(
                        Problem(
                            where(f"{label}.{column}"),
                            f"must be blank on this row ({why})",
                        )
                    )

        if rule.family == "steam":
            need("latent_heat_kJ_kg", why="steam duty to mass")
        else:
            blank("latent_heat_kJ_kg", why="only steam uses latent heat")
        if rule.family == "cooling_water":
            need(
                "heat_capacity_kJ_kgK",
                "density_kg_m3",
                why="cooling-water duty to volume",
            )
        else:
            blank(
                "heat_capacity_kJ_kgK",
                "density_kg_m3",
                why="only cooling water uses these properties",
            )
        if row["price_method"] != rule.price_method:
            fixed = rule.price_method or "blank"
            problems.append(
                Problem(
                    where(f"{label}.price_method"),
                    f"the price method of '{name}' is fixed: {fixed} (found {row['price_method'] or 'blank'})",
                )
            )
        if rule.needs_tag:
            need("hysys_utility_tag", why="the HYSYS utility E2 joins on")
        if rule.price_method == "ulrich_vasudevan":
            need(
                *UV_CONSTANTS,
                "x_quantity",
                "x_min",
                "x_max",
                "unit",
                why="Ulrich-Vasudevan price",
            )
            blank("price", why="the price comes from the Ulrich-Vasudevan formula")
            if (
                row["x_min"] is not None
                and row["x_max"] is not None
                and not row["x_min"] < row["x_max"]
            ):
                problems.append(
                    Problem(where(f"{label}.x_max"), "x_max must exceed x_min")
                )
        elif rule.price_method == "market":
            need("price", "unit", why="dated market price")
            blank(*UV_CONSTANTS, "x_quantity", "x_min", "x_max", why="market price")
        else:
            need(
                "efficiency",
                "heating_value",
                why="duty / furnace efficiency at the fuel price",
            )
            blank(
                *UV_CONSTANTS,
                "x_quantity",
                "x_min",
                "x_max",
                "price",
                "unit",
                why="priced at the fuel price",
            )
        if (
            row["unit"] is not None
            and rule.price_units
            and row["unit"] not in rule.price_units
        ):
            problems.append(
                Problem(
                    where(f"{label}.unit"),
                    f"unit '{row['unit']}' is not allowed; use {' or '.join(rule.price_units)}",
                )
            )
        if rule.family == "steam":
            need(
                "pressure_barg",
                "supply_T_C",
                "efficiency",
                "heating_value",
                why="steam level and boiler",
            )
        elif rule.family == "cooling_water":
            need("supply_T_C", "return_T_C", why="cooling-water levels")
            if (
                row["supply_T_C"] is not None
                and row["return_T_C"] is not None
                and not row["return_T_C"] > row["supply_T_C"]
            ):
                problems.append(
                    Problem(
                        where(f"{label}.return_T_C"),
                        "return temperature must exceed supply",
                    )
                )
        elif rule.family == "refrigeration":
            need("supply_T_C", why="T of the Ulrich-Vasudevan formula")
        if row["efficiency"] is not None and row["heating_value"] is None:
            problems.append(
                Problem(
                    where(f"{label}.heating_value"),
                    "declare NCV or HHV for the efficiency",
                )
            )
    return problems


def _check_prices_and_emissions(data: dict, where) -> list[Problem]:
    problems: list[Problem] = []
    region = data["run"]["region"]["value"]
    prices_table = TABLES_BY_NAME["tbl_prices"]
    emissions_table = TABLES_BY_NAME["tbl_emissions"]
    prices, emissions = data["prices"], data["emissions"]

    fuels = []
    for material, row in prices.items():
        label = f"prices.{material}"
        if not MATERIAL_PATTERN.match(material):
            problems.append(
                Problem(
                    where(label),
                    f"material id '{material}': lower-case letters, digits and '_' only",
                )
            )
        problems.extend(_check_row_columns(prices_table, row, label, where))
        if region is not None and norm(row["region"] or "") != norm(region):
            problems.append(
                Problem(
                    where(label + ".region"),
                    f"region '{row['region']}' differs from run.region '{region}'",
                )
            )
        if row["unit"] == "USD/GJ" and row["heating_value"] is None:
            problems.append(
                Problem(
                    where(label + ".heating_value"),
                    "a USD/GJ price declares its heating value (HHV or NCV)",
                )
            )
        if row["value"] is not None:
            for column in ("basis", "source", "source_year"):
                if row[column] is None:
                    problems.append(
                        Problem(
                            where(f"{label}.{column}"), "required on a row with a price"
                        )
                    )
        if row["role"] == "fuel":
            fuels.append(material)
    if len(fuels) > 1:
        problems.append(
            Problem(
                "prices",
                f"more than one fuel row for region '{region}': {', '.join(fuels)}",
            )
        )

    grid_rows = 0
    for stream, row in emissions.items():
        label = f"emissions.{stream}"
        if not EMISSION_STREAM_PATTERN.match(stream):
            problems.append(
                Problem(
                    where(label),
                    f"stream '{stream}': use <fuel>_combustion, grid_electricity or process_vent",
                )
            )
            continue
        problems.extend(_check_row_columns(emissions_table, row, label, where))
        if stream.endswith("_combustion"):
            if row["unit"] != "kg CO2e/GJ":
                problems.append(
                    Problem(where(label + ".unit"), "a fuel factor is in kg CO2e/GJ")
                )
            if row["basis"] not in HEATING_VALUES:
                problems.append(
                    Problem(
                        where(label + ".basis"),
                        "a fuel factor declares its heating value (NCV or HHV)",
                    )
                )
            if row["ncv_over_gcv"] is None:
                problems.append(
                    Problem(where(label + ".ncv_over_gcv"), "required on a fuel factor")
                )
            if norm(row["region"] or "") != "global":
                problems.append(
                    Problem(where(label + ".region"), "fuel factors are global")
                )
        elif stream == "grid_electricity":
            grid_rows += 1
            if row["unit"] != "kg CO2e/kWh":
                problems.append(
                    Problem(where(label + ".unit"), "the grid factor is in kg CO2e/kWh")
                )
            if row["basis"] != "location-based":
                problems.append(
                    Problem(
                        where(label + ".basis"), "the grid factor is location-based"
                    )
                )
    if region is not None and grid_rows != 1:
        problems.append(
            Problem(
                "emissions",
                f"no grid_electricity row for region '{region}' (one region across prices and grid factors)",
            )
        )

    # The fuel prices fired duty (duty / furnace efficiency) and the b term of the
    # Ulrich-Vasudevan utilities per GJ, and its combustion factor gives scope 1:
    # a per-GJ quantity with a declared basis, and the fuel's ncv_over_gcv present.
    for material in fuels:
        row = prices[material]
        if row["unit"] != "USD/GJ":
            problems.append(
                Problem(
                    where(f"prices.{material}.unit"),
                    f"the fuel '{material}' is priced per GJ (fired duty and the "
                    "Ulrich-Vasudevan b term use the fuel price per GJ); give its price "
                    "in USD/GJ with its heating value",
                )
            )
        factor = emissions.get(f"{material}_combustion")
        if factor is None or factor["ncv_over_gcv"] is None:
            problems.append(
                Problem(
                    where(f"prices.{material}"),
                    f"the fuel '{material}' needs '{material}_combustion' in the emissions "
                    "sheet (region global) with its ncv_over_gcv",
                )
            )
    return problems
