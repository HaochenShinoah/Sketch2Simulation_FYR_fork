"""Stand-in inputs of stream A-S1 (the search launcher), shared by its tests.

A plain base folder over the fake backend's synthetic flowsheet
(``tests/optim/fake_hysys.py``): the gate inputs, the settings sets, the bed
cross-sections and the reference flow are the ones ``tests/optim/test_recovery.py`` wires
E1 with (the fake's synthetic boxes); the manifest is a small SYNTHETIC one in the fake's
names, with made-up feed flows. No number here is a value of a real case.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from sketch2sim.optim import gate
from sketch2sim.optim import plain_base as pb
from sketch2sim.optim import spec_manifest
from sketch2sim.optim.variables import parse_variables

from . import fake_hysys as fake

CS4_FILE = Path(__file__).parent / "fixtures" / "cs4_inputs" / "variables.json"
TEE = "Tee from V-102 (overhead)"
BEDS = {"R-101 Bed 1": "R-101 Bed 1 Outlet", "R-101 Bed 2": "Reactor Effluent"}
AREAS = {"R-101 Bed 1": 29.82 / 10.0, "R-101 Bed 2": 11.19 / 5.0}
"""The fake's base volume over its base length, m2 (test_recovery.AREAS, by bed)."""

PRODUCT = {"stream_id": "P1", "stream": "Benzene", "component": "Benzene"}
FEED_MATERIALS = {"F1": "toluene", "F2": "hydrogen"}

GATE_INPUTS = gate.GateInputs(
    columns=[
        {
            "name": fake.COLUMN,
            "feeds": ["Column Feed"],
            "products": list(fake.COLUMN_PRODUCTS),
        }
    ],
    recycles=[
        {"name": name, "inlet": inlet, "outlet": outlet}
        for name, (inlet, outlet) in fake.RECYCLE_STREAMS.items()
    ],
    feeds=["Toluene", "Hydrogen"],
    products=["Benzene", "S16"],
    energy_streams=list(fake.ENERGY_STREAMS),
    product={"stream": "Benzene", "component": "Benzene"},
    component_order=list(fake.COMPONENTS),
    molecular_weights=fake.MOLECULAR_WEIGHTS,
)


def lookup_json() -> dict[str, Any]:
    """Every name the fake serves, by the gate's lookup words."""
    return {
        "names": {
            "stream": list(fake.STREAMS),
            "energy_stream": list(fake.ENERGY_STREAMS),
            "column_energy_stream": ["Q-Condenser", "Q-Reboiler"],
            "column_flowsheet": [fake.COLUMN],
            "recycle": list(fake.RECYCLES),
            "operation": [
                TEE,
                *BEDS,
                *fake.HEATERS,
                fake.COLUMN,
                *fake.RECYCLES,
            ],
        },
        "column": fake.COLUMN,
    }


def physical_json(*, search_cap: int = 1000, reporting_cap: int = 10000) -> dict:
    """test_recovery's two settings sets, its bed cross-sections and reference flow."""

    def rows(cap: int) -> list[list[Any]]:
        return [
            ["column_flowsheet", fake.COLUMN, "MaximumIterations", cap],
            ["recycle", "RCY-1", "FlowSensitivityValue", 1.0],
            ["recycle", "RCY-1", "TempSensitivityValue", 1.0],
        ]

    return {
        "search_settings": rows(search_cap),
        "reporting_settings": rows(reporting_cap),
        "beds": [
            {"hysys_name": bed, "outlet": outlet, "area_m2": AREAS[bed], "void_fraction": 1.0}
            for bed, outlet in BEDS.items()
        ],
        "reference_flows_kgmole_h": {"H2_to_tol_fresh": fake.TOLUENE_FEED_KGMOLE_H},
        "feed_materials": dict(FEED_MATERIALS),
        "credited_stream_ids": None,
        "sources": {
            "search_settings": "a test: test_recovery.SEARCH_SET",
            "beds": "a test: the fake's base volume over its base length",
            "void_fraction": "DEFAULT: a test value",
        },
    }


def manifest_json(*, stage: str = "d1") -> dict[str, Any]:
    """A SYNTHETIC manifest in the fake's names with the keys ``plan_from_manifest``
    reads; its ``manifest_sha256`` follows the producer's rule."""
    rest = {
        "streams": {
            "F1": {
                "hysys_name": "Toluene",
                "molar_flow": {"value": 100.0, "unit": "kgmole/h"},
                "composition": {"Toluene": 1.0},
            },
            "F2": {
                "hysys_name": "Hydrogen",
                "molar_flow": {"value": 300.0, "unit": "kgmole/h"},
                "composition": {"Hydrogen": 0.95, "Methane": 0.05},
            },
            "P1": {"hysys_name": "Benzene"},
            "P2": {"hysys_name": "S16"},
        },
        "units": {
            "H-101": {
                "type": "heaterop",
                "energy_stream": {"hysys_name": "Q-H-101", "utility": "Fired Heat"},
            },
            "E-102": {
                "type": "coolerop",
                "energy_stream": {"hysys_name": "Q-E-102", "utility": "Cooling Water"},
            },
            "R-101": {
                "type": "pfreactorop",
                "beds": [{"hysys_name": b} for b in BEDS],
            },
            "T-101": {
                "type": "distillation",
                "stages": {"value": fake.BASE_TRAYS},
                "energy_streams": {
                    "condenser": {"hysys_name": "Q-Condenser", "utility": "Cooling Water"},
                    "reboiler": {"hysys_name": "Q-Reboiler", "utility": "HP Steam"},
                },
            },
        },
    }
    if stage == "d1":
        rest["manifest_sha256"] = spec_manifest.manifest_sha256(rest)
    else:
        rest["manifest_sha256"] = pb.spec_loop_manifest_sha256(rest)
    return rest


D0_RECORD = {"run_name": "a_s1_standin", "run_id": "d0-standin", "component_order": list(fake.COMPONENTS)}
GATE_RECORD = {"status": "ok", "failure_label": None}


def write_base(
    tmp_path: Path,
    name: str = "standin_base",
    *,
    stage: str = "d1",
    kind: str = "development",
    image: Path | None = None,
    **changes: Any,
) -> Path:
    """Write the stand-in plain base folder under ``tmp_path``; ``changes`` replace any
    keyword of :func:`plain_base.write_plain_base`."""
    tmp_path = Path(tmp_path)
    sources = tmp_path / f"{name}_sources"
    sources.mkdir(parents=True, exist_ok=True)
    base_hsc = sources / "base.hsc"
    base_hsc.write_bytes(b"SYNTHETIC stand-in case bytes " + name.encode("ascii"))
    if image is None:
        image = sources / "drawing.png"
        image.write_bytes(b"SYNTHETIC drawing bytes")
    arguments: dict[str, Any] = dict(
        base_hsc=base_hsc,
        gate_inputs=GATE_INPUTS,
        lookup=lookup_json(),
        physical=physical_json(),
        manifest=manifest_json(stage=stage),
        d0_record=dict(D0_RECORD),
        gate_record=dict(GATE_RECORD),
        case_name="standin",
        kind=kind,
        producer={"stage": stage, "run_id": "standin-run", "code_commit": "0" * 40},
        image=image,
        product=dict(PRODUCT),
        notes=["a test folder over the fake's synthetic flowsheet"],
        fork_root=tmp_path if kind == "development" else None,
    )
    arguments.update(changes)
    return pb.write_plain_base(tmp_path / name, **arguments)


def rewrite(folder: Path, name: str, data: Any, *, rehash: bool = True) -> None:
    """Replace one file of a written folder, and (``rehash``) its hash in the index, so
    that a check reaches the content."""
    folder = Path(folder)
    (folder / name).write_bytes(
        (json.dumps(data, indent=1, ensure_ascii=False) + "\n").encode("utf-8")
    )
    if rehash and name != pb.INDEX:
        index = json.loads((folder / pb.INDEX).read_text(encoding="utf-8"))
        index["sha256"][name] = pb.sha256_file(folder / name)
        (folder / pb.INDEX).write_text(
            json.dumps(index, indent=1, ensure_ascii=False) + "\n", encoding="utf-8"
        )


def read(folder: Path, name: str) -> Any:
    return json.loads((Path(folder) / name).read_text(encoding="utf-8"))


# -- variables (test_recovery's pattern: the fixture's handles, the fake's boxes) ---------

BOXES = {v.id: v for v in fake.CS4_VARIABLES}


def variables_json(*, held: tuple[str, ...] = ()) -> dict[str, Any]:
    """The cs4 fixture's handles with the fake's test boxes as bounds and its base values
    as initial; ``held`` ids get an empty ``opposed_by`` (held at initial)."""
    data = json.loads(CS4_FILE.read_text(encoding="utf-8"))
    for v in data["variables"]:
        box = BOXES[v["id"]]
        v.update(
            lower=box.lower,
            upper=box.upper,
            initial=box.base,
            provenance="derived:the fake backend's test box (fake_hysys.CS4_VARIABLES)",
            confidence=0.5,
            justification="a test box",
            opposed_by=[] if v["id"] in held else ["a test"],
        )
        v["class"] = "heuristic"
    for v in data["structural_tier"]:
        v.update(lower=15, upper=45, initial=25)  # the schemas example (section 3)
    return data


def variables(**kwargs: Any):
    return parse_variables(variables_json(**kwargs))


def bed_diameter(area_m2: float) -> float:
    """The tube diameter whose pi/4 x D^2 is ``area_m2`` (one tube)."""
    return math.sqrt(4.0 * area_m2 / math.pi)
