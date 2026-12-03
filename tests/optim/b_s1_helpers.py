"""Stand-in material of stream B-S1: a crop-shaped fork build, its IR and a case_basis stub.

The fork's generated script is written here in the form the fork's template gives it
(``add_unit(key, name, TYPES[...])``, ``add_stream``, ``connect``,
``connect_column_feed``, ``connect_column_product``), for a small separation train of
the shape of Oracle 2 (the cs4 crop): a cooler, a flash drum and its overhead tee, a
compressor, a second flash drum, a heater, one distillation column with a partial
condenser, a product cooler. Its unit tags and component names are not the stand-in's
own: they are those of that section, as the source and answer sheets of Oracle 2 give
them, and :func:`crop_basis_block` reads that section's bench answer sheet (REVIEW_C's
R14). The script carries no value. The general stage's tests on a made-up neutral case
are in ``test_spec_loop_general_case.py``.
:func:`crop_ir` gives the fork's ``step7_unit_view.json`` and ``step9_topology.json`` of
that build, and :func:`crop_inventory` the inventory of ``standin_fork_build.StandinHysys``.

:data:`STUB_CASE_BASIS` stands in for ``sketch2sim.optim.case_basis`` (stream C-CB, merged
at merge 1) with its signatures as C-CB's note fixes them; its numbers are the stub's.
No copy of ``case_basis`` is made here (amendment 4, item 3).
"""

from __future__ import annotations

from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any

SCRIPT_HEAD = '''"""A stand-in of the fork's generated script (helpers left out)."""
TYPES = {
    "compressor": ["compressor"],
    "valve": ["valveop"],
    "mixer": ["mixerop"],
    "tee": ["teeop"],
    "heater": ["heaterop"],
    "cooler": ["coolerop"],
    "pump": ["pumpop"],
    "fired_heater": ["dynamicfiredheaterop"],
    "separator": ["flashtank"],
    "column_distillation": ["distillation"],
}


def add_unit(key, name, type_names):
    raise SystemExit("never run")
'''

UNITS = (
    ("E-102", "E-102 Effluent Cooler", "cooler"),
    ("V-102", "V-102 HP Separator", "separator"),
    ("TEE_FROM_V-102_OVERHEAD", "Tee from V-102 (overhead)", "tee"),
    ("C-101A/B", "C-101AB Gas Compressor", "compressor"),
    ("V-103", "V-103 LP Separator", "separator"),
    ("E-103", "E-103 Feed Heater", "heater"),
    ("T-101", "T-101 Product Column", "column_distillation"),
    ("E-105", "E-105 Product Cooler", "cooler"),
)
STREAMS = (
    ("S9", "Section Feed"),
    ("S_E-102_OUT", "Cooled Feed"),
    ("S_V-102_OVHD", "V-102 overhead to tee"),
    ("S8", "Separator Gas"),
    ("S16", "Purge Gas"),
    ("S_C-101_OUT", "Compressed Gas"),
    ("S_V-102_LIQ", "Separator Liquid"),
    ("S17", "Flash Gas"),
    ("S18", "Liquid Feed"),
    ("S10", "Column Feed"),
    ("S11", "Column Bottoms"),
    ("S_DIST", "Top Product"),
    ("S19", "Drum Gas"),
    ("S15", "Product"),
)
CONNECTIONS = (
    ("E-102", "S9", "single_in"),
    ("E-102", "S_E-102_OUT", "single_out"),
    ("V-102", "S_E-102_OUT", "multi_in"),
    ("V-102", "S_V-102_LIQ", "liquid_out"),
    ("V-102", "S_V-102_OVHD", "vapour_out"),
    ("TEE_FROM_V-102_OVERHEAD", "S_V-102_OVHD", "tee_in"),
    ("TEE_FROM_V-102_OVERHEAD", "S8", "tee_out"),
    ("TEE_FROM_V-102_OVERHEAD", "S16", "tee_out"),
    ("C-101A/B", "S8", "single_in"),
    ("C-101A/B", "S_C-101_OUT", "single_out"),
    ("V-103", "S_V-102_LIQ", "multi_in"),
    ("V-103", "S18", "liquid_out"),
    ("V-103", "S17", "vapour_out"),
    ("E-103", "S18", "single_in"),
    ("E-103", "S10", "single_out"),
    ("E-105", "S_DIST", "single_in"),
    ("E-105", "S15", "single_out"),
)
COLUMN_FEEDS = (("T-101", "S10"),)
COLUMN_PRODUCTS = (
    ("T-101", "S11", "bottoms"),
    ("T-101", "S_DIST", "distillate"),
    ("T-101", "S19", "overhead_vapour"),
)


def crop_script(
    *,
    extra_units: tuple = (),
    extra_feeds: tuple = (),
    overhead_vapour: bool = True,
    extra_lines: tuple[str, ...] = (),
) -> str:
    """The stand-in's generated script, with optional changes for a test."""
    lines = [SCRIPT_HEAD, "units = {}"]
    lines += [
        f"add_unit({k!r}, {n!r}, TYPES[{t!r}])" for k, n, t in (*UNITS, *extra_units)
    ]
    lines.append("streams = {}")
    lines += [f"add_stream({k!r}, {n!r})" for k, n in STREAMS]
    lines += [f"connect({u!r}, {s!r}, {r!r})" for u, s, r in CONNECTIONS]
    lines += [
        f"connect_column_feed({u!r}, {s!r})" for u, s in (*COLUMN_FEEDS, *extra_feeds)
    ]
    for unit, stream, role in COLUMN_PRODUCTS:
        if role == "overhead_vapour" and not overhead_vapour:
            continue
        lines.append(f"connect_column_product({unit!r}, {stream!r}, {role!r})")
    lines += list(extra_lines)
    return "\n".join(lines) + "\n"


NAMES = dict(STREAMS)
UNIT_NAMES = {k: n for k, n, _ in UNITS}
HYSYS_TYPES = {
    "cooler": "coolerop",
    "separator": "flashtank",
    "tee": "teeop",
    "compressor": "compressor",
    "heater": "heaterop",
    "column_distillation": "distillation",
}


def _ends() -> dict[str, dict[str, Any]]:
    ends: dict[str, dict[str, Any]] = {
        k: {"from": None, "to": None} for k, _ in STREAMS
    }
    for unit, stream, role in CONNECTIONS:
        ends[stream]["to" if role.endswith("_in") else "from"] = unit
    for unit, stream in COLUMN_FEEDS:
        ends[stream]["to"] = unit
    for unit, stream, _ in COLUMN_PRODUCTS:
        ends[stream]["from"] = unit
    return ends


def crop_ir() -> tuple[dict, dict]:
    """``step7_unit_view.json`` and ``step9_topology.json`` of the stand-in build."""
    ends = _ends()
    view = []
    topology: dict[str, Any] = {"units": {}, "energy": []}
    for key, name, _ in UNITS:
        ins = [s for s, e in ends.items() if e["to"] == key]
        outs = [s for s, e in ends.items() if e["from"] == key]

        def role(s: str) -> str:
            e = ends[s]
            return (
                "feed"
                if e["from"] is None
                else "product"
                if e["to"] is None
                else "intermediate"
            )

        view.append(
            {
                "unit_id": key,
                "unit_name": name,
                "tags": [key],
                "streams_in": [
                    {
                        "id": s,
                        "name": NAMES[s],
                        "role": role(s),
                        "from_unit": ends[s]["from"],
                        "connect_point": "unknown",
                    }
                    for s in ins
                ],
                "streams_out": [
                    {
                        "id": s,
                        "name": NAMES[s],
                        "role": role(s),
                        "to_unit": ends[s]["to"],
                        "connect_point": "unknown",
                    }
                    for s in outs
                ],
            }
        )
        if key == "T-101":
            _fold_overhead(view[-1])
        topology["units"][key] = {
            "name": name,
            "feeds": [NAMES[s] for s in ins],
            "products": [NAMES[s] for s in outs],
        }
    return {"units_unit_view": view}, topology


FOLDED = {"S19": ("overhead", "V-104"), "S_DIST": ("unknown", "P-102A/B")}
"""The column's outlets the fork leads through its folded overhead system, as in the
cs4 build's IR (``tests/optim/fixtures/cs4/step7_unit_view.json``): the drum gas leaves
by the reflux drum, the top product by the reflux pump."""


def _fold_overhead(entry: dict[str, Any]) -> None:
    """The fork's ``hysys_overrides`` on the column, in the shape of the cs4 build's IR."""
    for stream in entry["streams_out"]:
        if stream["id"] in FOLDED:
            stream["connect_point"], stream["integrated_via"] = FOLDED[stream["id"]]
    entry["hysys_overrides"] = {
        "integrated_reboiler": {
            "unit_id": "E-106",
            "evidence_streams": ["Reboiler feed"],
        },
        "integrated_overhead_system": {
            "unit_ids": ["E-104", "V-104", "P-102A/B"],
            "evidence_streams": ["S13", "Condenser discharge", "S14", "S12"],
        },
        "skip_unit_ids": ["E-106", "E-104", "V-104", "P-102A/B"],
    }


PORT_MEMBERS = {
    "single_in": "FeedStream",
    "single_out": "ProductStream",
    "multi_in": "Feeds",
    "vapour_out": "VapourProduct",
    "liquid_out": "LiquidProduct",
    "tee_in": "FeedStream",
    "tee_out": "Products",
}
COLUMN_PORTS = {
    "bottoms": "BtmLiquidProduct",
    "distillate": "TopLiquidProduct",
    "overhead_vapour": "TopVapourProduct",
}


def crop_inventory(
    package: str = "Peng-Robinson", components=("Benzene", "Toluene", "Ethane")
) -> dict:
    """The stand-in build as ``StandinHysys`` holds it (``standin_fork_case.json``'s form)."""
    operations = []
    for key, name, kind in UNITS:
        feeds = [NAMES[s] for u, s, r in CONNECTIONS if u == key and r.endswith("_in")]
        products = [
            NAMES[s] for u, s, r in CONNECTIONS if u == key and not r.endswith("_in")
        ]
        ports: dict[str, Any] = {}
        for u, s, r in CONNECTIONS:
            if u != key:
                continue
            member = PORT_MEMBERS[r]
            if member in ("Feeds", "Products"):
                ports.setdefault(member, []).append(NAMES[s])
            else:
                ports[member] = NAMES[s]
        if kind == "separator":
            ports.setdefault("VapourProduct", None)
        if kind == "column_distillation":
            feeds = [NAMES[s] for u, s in COLUMN_FEEDS if u == key]
            products = [NAMES[s] for u, s, _ in COLUMN_PRODUCTS if u == key]
            ports = {"Feeds": feeds}
            for u, s, role in COLUMN_PRODUCTS:
                ports[COLUMN_PORTS[role]] = NAMES[s]
            ports["TopWaterProduct"] = None
        operations.append(
            {
                "name": name,
                "type": HYSYS_TYPES[kind],
                "attached_feeds": feeds,
                "attached_products": products,
                "ports": ports,
            }
        )
    return {
        "_fixture": "B-S1's crop-shaped stand-in build (tests/optim/b_s1_helpers.py)",
        "operations": operations,
        "material_streams": [n for _, n in STREAMS],
        "energy_streams": [],
        "fluid_packages": [
            {"property_package": package, "components": list(components)}
        ],
    }


def crop_columns(trays: int = 10, feed_stage: int = 5) -> dict:
    """``StandinHysys``'s ``columns`` for the stand-in column (the template's specs)."""
    from .standin_fork_build import TEMPLATE_SPECS

    return {
        UNIT_NAMES["T-101"]: {
            "tray_section": "Main Tower",
            "trays": trays,
            "feed_stage": feed_stage,
            "internal_streams": [
                "Column Feed",
                "Drum Gas",
                "Top Product",
                "Column Bottoms",
            ],
            "specs": TEMPLATE_SPECS,
            "pressures_kPa": [None, None],
        }
    }


# -- the stub of case_basis (signatures of C-CB's note; numbers of the stub) -------------------


@dataclass(frozen=True)
class StubStages:
    n_min: float
    n_from_multiple: float
    n_stages: int
    clipped: str | None
    kirkbride_ratio: float
    n_above_feed: int
    feed_stage: int
    rule: str = "case_basis.default_stages"


@dataclass(frozen=True)
class StubFeed:
    flow_kmol_h: float
    mole_fractions: dict
    mean_molecular_weight: float
    composition_sum: float


def _stub_default_stages(
    alpha: float, x_distillate: float, x_bottoms: float, x_feed: float
) -> StubStages:
    _STUB_CALLS.append(("default_stages", alpha, x_distillate, x_bottoms, x_feed))
    return StubStages(5.0, 10.0, 20, None, 1.0, 9, 10)


def _stub_mass_to_molar_feed(
    flow, unit, composition, basis, molecular_weights
) -> StubFeed:
    _STUB_CALLS.append(
        (
            "mass_to_molar_feed",
            flow,
            unit,
            dict(composition),
            basis,
            dict(molecular_weights),
        )
    )
    kg_h = flow * (1000.0 if unit == "t/h" else 1.0)
    if basis == "mass":
        kmol = {c: kg_h * x / molecular_weights[c] for c, x in composition.items()}
        total = sum(kmol.values())
        return StubFeed(
            total,
            {c: v / total for c, v in kmol.items()},
            kg_h / total,
            sum(composition.values()),
        )
    mean = sum(x * molecular_weights[c] for c, x in composition.items())
    return StubFeed(kg_h / mean, dict(composition), mean, sum(composition.values()))


_STUB_CALLS: list[tuple] = []


@dataclass(frozen=True)
class StubReflux:
    theta: float
    r_min: float
    reflux_ratio: float
    rule: str = "stub.default_reflux"


def _stub_default_reflux(
    alpha: float, x_feed: float, x_distillate: float
) -> StubReflux:
    """Made-up arithmetic with C-CB's signature (not Underwood's)."""
    _STUB_CALLS.append(("default_reflux", alpha, x_feed, x_distillate))
    r_min = 1.0 / (alpha - 1.0)
    return StubReflux(alpha / 2.0, r_min, 1.3 * r_min)


def _stub_alpha(tb_light: float, tb_heavy: float, pressure: float) -> float:
    """Made-up arithmetic with C-CB's signature (not the Trouton estimate)."""
    _STUB_CALLS.append(("alpha_from_boiling_points", tb_light, tb_heavy, pressure))
    return 1.0 + (tb_heavy - tb_light) / 50.0


STUB_CASE_BASIS = SimpleNamespace(
    default_stages=_stub_default_stages,
    mass_to_molar_feed=_stub_mass_to_molar_feed,
    default_reflux=_stub_default_reflux,
    alpha_from_boiling_points=_stub_alpha,
    calls=_STUB_CALLS,
)


# -- the command's stand-in (``spec_loop.__main__.Hooks``) -----------------------------------


def write_crop_build(folder, image, log, **changes) -> None:
    """The fork stage of the stand-in: the generated script, the built case and the IR;
    and, in place of stage basis, the crop's bench basis block."""
    import json as _json

    folder.fork_output_dir.mkdir(parents=True, exist_ok=True)
    folder.fork_log_dir.mkdir(parents=True, exist_ok=True)
    (folder.fork_output_dir / "hysys_combined_latest.py").write_text(
        crop_script(**changes), encoding="utf-8"
    )
    (folder.fork_output_dir / "Crop.hsc").write_bytes(b"the stand-in's built case")
    (folder.fork_output_dir / "Crop_attempt1.hsc").write_bytes(b"an attempt's copy")
    view, topology = crop_ir()
    (folder.fork_log_dir / "step7_unit_view.json").write_text(
        _json.dumps(view), encoding="utf-8"
    )
    (folder.fork_log_dir / "step9_topology.json").write_text(
        _json.dumps(topology), encoding="utf-8"
    )
    write_crop_basis(folder)  # the stand-in chain has no stage basis: its bench block
    log("stand-in fork build", {"image": str(image)})


def crop_world(**options):
    """D0's stand-in HYSYS holding the crop-shaped build, and a session factory on it
    that hands the command an unstarted session."""
    from sketch2sim.optim.hysys import HysysSession

    from .standin_fork_build import StandinHysys

    world = StandinHysys(crop_inventory(), columns=crop_columns(), **options)

    def factory(log):
        return HysysSession(
            world.table,
            world.dispatch,
            sleep=world.clock.sleep,
            clock=world.clock,
            timer=world.timers,
            poll_s=1.0,
            log=log,
        )

    return world, factory


BENCH_BASIS_RUN_ID = "20261202T000000Z-bench0"


def crop_basis_block(sheet_path=None) -> dict:
    """A bench basis block of the crop, in the form of ``STRUCTURE.md`` 4.3, made from the
    hand sheet ``oracle2/answers.json`` (bench: ``STRUCTURE.md`` section 10). It stands in
    for stage ``basis`` (B-S2) in the stand-in chain; the chain never reads it."""
    from pathlib import Path as _Path

    from sketch2sim.optim.completion_exec import ENERGY_PORT_TYPES
    from sketch2sim.optim.spec_loop import answers as _fmt

    root = _Path(__file__).resolve().parents[2]
    sheet = _fmt.load_answers(
        sheet_path
        or root / "docs" / "optimization" / "sprint" / "oracle2" / "answers.json"
    )
    columns = {}
    for column in sheet.data["columns"]:
        stages = int(column["stages"]["value"])
        feed = int(column["feed_stage"]["value"])
        columns[column["label"]] = {
            "stages": stages,
            "feed_stage": feed,
            "stages_basis": "trays",
            "reason": "bench: the hand sheet's counts",
            "hysys_stages": stages,
            "hysys_feed_stage": feed,
        }
    return {
        "format": "s2s-basis-block-1",
        "package": sheet.package,
        "block": {
            "property_package": {"fluid_package": "Basis-1", "to": sheet.package},
            "substitute_units": [],
            # code's part (STRUCTURE.md 4.3), as B-S2's basis agent makes it: each unit
            # whose type after substitution takes an energy stream, in the build's order
            "energy_streams": [
                {"unit_id": key}
                for key, _, kind in UNITS
                if HYSYS_TYPES.get(kind) in ENERGY_PORT_TYPES
            ],
            "tears": [],
            "preflight": [
                "no column with external condenser or reboiler units",
                "no unattached streams",
                "every product and reaction species in the package",
                "every tear cuts a cycle of the IR graph",
            ],
        },
        "required": list(sheet.components),
        "columns": columns,
        "choices": [],
        "call_id": None,
        "inputs": {},
    }


def write_crop_basis(folder, block=None, run_id=BENCH_BASIS_RUN_ID):
    """``basis/<run_id>/basis_block.json`` in a run folder (the stand-in of stage basis)."""
    import json as _json

    path = folder.path / "basis" / run_id / "basis_block.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        _json.dumps(block or crop_basis_block(), indent=2), encoding="utf-8"
    )
    return path
