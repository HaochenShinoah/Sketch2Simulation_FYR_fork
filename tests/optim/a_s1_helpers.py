"""Stand-in inputs of stream A-S1 (the search launcher), shared by its tests.

A plain base folder over the fake backend's synthetic flowsheet
(``tests/optim/fake_hysys.py``): the gate inputs, the settings sets, the bed
cross-sections and the reference flow are the ones ``tests/optim/test_recovery.py`` wires
E1 with (the fake's synthetic boxes); the manifest is a small SYNTHETIC one in the fake's
names, with made-up feed flows. No number typed in this file is a value of a real case,
but :func:`workbook` copies the cs4 bench workbook where the tree has it (its prices,
heating values and scoped CapEx rows are cs4's) and fills conftest's illustrative cs4 run
values: a test that runs on it uses bench input, so it is a bench part test under
RULES.md rule 21 (amendment 23, R52; the list in A-S1's progress note).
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

COST_ENGINE = "sketch2sim.optim.cost_engine"
WITHOUT_COST_ENGINE = (
    "A-S2's sketch2sim/optim/cost_engine.py is not on this tree, and the launcher imports it "
    "(amendment 19, 19.3, D3): this file skips here as a whole and runs in the build"
)
"""The reason of the skip of :func:`require_cost_engine`."""


def require_cost_engine() -> None:
    """Skip the calling test module as a whole where the tree has no A-S2's
    ``sketch2sim/optim/cost_engine.py``, which the launcher imports (amendment 19, 19.3,
    D3; the advising session's ruling of 2 Dec 2026): on ``sprint/a-s1-launcher`` alone the
    files that need the launcher skip, with :data:`WITHOUT_COST_ENGINE`, and the build runs
    them."""
    import importlib.util

    import pytest

    if importlib.util.find_spec(COST_ENGINE) is None:
        pytest.skip(WITHOUT_COST_ENGINE, allow_module_level=True)


def launcher() -> Any:
    """The launcher module ``run_search``, after :func:`require_cost_engine`."""
    require_cost_engine()
    from sketch2sim.optim import run_search

    return run_search

CS4_FILE = Path(__file__).parent / "fixtures" / "cs4_inputs" / "variables.json"
TEE = "Tee from V-102 (overhead)"
BEDS = {"R-101 Bed 1": "R-101 Bed 1 Outlet", "R-101 Bed 2": "Reactor Effluent"}
AREAS = {
    bed: next(v.base for v in fake.CS4_VARIABLES if v.id == variable)
    / fake.BASE_LENGTHS_M[bed]
    for bed, variable in fake.BED_VOLUMES.items()
}
"""The fake's base volume over its base length, m2, from the fake's own constants (as
test_recovery.AREAS, by bed); no number is typed here."""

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
                "molar_flow": {"value": 40.0, "unit": "kgmole/h"},
                "composition": {"Toluene": 1.0},
            },
            "F2": {
                "hysys_name": "Hydrogen",
                "molar_flow": {"value": 50.0, "unit": "kgmole/h"},
                "composition": {"Hydrogen": 0.8, "Methane": 0.2},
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


STRUCTURE_OPERATIONS = {
    TEE: {"type": "teeop", "feeds": [], "products": []},
    **{bed: {"type": "pfreactorop", "feeds": [], "products": [out]} for bed, out in BEDS.items()},
    **{name: {"type": "heaterop", "feeds": [], "products": []} for name in fake.HEATERS},
    fake.COLUMN: {"type": "distillation", "feeds": [], "products": list(fake.COLUMN_PRODUCTS)},
    **{name: {"type": "recycle", "feeds": [], "products": []} for name in fake.RECYCLES},
}
"""The fake's operations by HYSYS name and TypeName, as a D0 record lists them
(``specification.read_d0_record``'s ``structure_operations``): B-S2's A1 checks a tee
split and a bed length against it."""

D0_RECORD = {
    "run_name": "a_s1_standin",
    "run_id": "d0-standin",
    "component_order": list(fake.COMPONENTS),
    "structure_operations": STRUCTURE_OPERATIONS,
}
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
    if stage == pb.CHAIN_STAGE:  # a chain base carries the checker's record and the note
        arguments["acceptance"] = acceptance_json(pb.sha256_file(base_hsc))
        arguments["handover"] = handover_json(kind=kind)
    arguments.update(changes)
    return pb.write_plain_base(tmp_path / name, **arguments)


def acceptance_json(base_sha256: str, **changes: Any) -> dict[str, Any]:
    """A stand-in ``acceptance.json`` of an accepted case (ACCEPTANCE.md, section 5)."""
    data = {
        "format": pb.ACCEPTANCE_FORMAT,
        "run_id": "20261202T060000Z-acc001",
        "time_utc": "2026-12-02T06:00:00+00:00",
        "code_commit": "0" * 40,
        "checker_version": "stand-in",
        "case": {"built_sha256": "1" * 64, "path": "accepted.hsc", "sha256": base_sha256},
        "inputs": {"inputs_check": "ok"},
        "blocking": [],
        "accepted": True,
        "converged_only": False,
        "benchmark": [],
        "gate": {"with_pin": {"status": "ok", "failure_label": None}},
        "searchable": True,
    }
    data.update(changes)
    return data


def handover_json(*, kind: str = "development", **changes: Any) -> dict[str, Any]:
    """A stand-in ``handover.json`` (STRUCTURE.md, 4.8) with made-up hashes and values."""
    data = {
        "format": pb.HANDOVER_FORMAT,
        "book": "closed",
        "label": pb.LABEL_DEVELOPMENT if kind == "development" else None,
        "remark": "a stand-in remark",
        "chain": {
            "chain_run_id": "20261202T050000Z-run001",
            "code_commit": "0" * 40,
            "user_sheet": {"answers_sha256": "2" * 64, "reactions_sha256": None, "workbook_sha256": "3" * 64},
            "fork_input_sha256": "4" * 64,
            "basis_block_sha256": "5" * 64,
            "write_log_sha256": "6" * 64,
            "llm_calls_sha256": "7" * 64,
            "model_pin_sha256": "8" * 64,
            "fork_written_by": "stage",
            "fork_code_commit": "9" * 40,
            "fork_source_folder": None,
        },
        "attempts": {"loop": [{"run_id": "20261202T040000Z-loop01", "exit": 0}]},
        "choices": [{"what": "package", "value": "Pkg", "reason": "stand-in", "call_id": "c-1"}],
        "values": [
            {"object_kind": "stream", "object_name": "Feed", "member": "Temperature", "value": 25.0,
             "unit": "C", "source": "answer", "ref": "a01"}
        ],
        "origin_counts": {"answer": 1},
        "fallbacks": [],
    }
    data.update(changes)
    return data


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


# -- the launcher's stand-ins: session, lookup, workbook ------------------------------------


class BedStandIn:
    """A bed as the fake gives it, plus the three reads the fake does not serve (the
    pattern of test_recovery.BedStandIn), sized from the plain base's cross-section."""

    def __init__(self, pfr, diameter: float, void: float) -> None:
        object.__setattr__(self, "_pfr", pfr)
        object.__setattr__(self, "TubeDiameterValue", diameter)
        object.__setattr__(self, "NumberOfTubes", 1)
        object.__setattr__(self, "VoidFraction", void)

    def __getattr__(self, name):
        return getattr(self._pfr, name)

    def __setattr__(self, name, value) -> None:
        setattr(self._pfr, name, value)


class StandIn:
    """The launcher's two HYSYS seams over one FakeHysys: ``session(copy_path)`` (the
    fake holds the copied case) and ``lookup(session, base)`` (the names of the plain
    base's lookup plan only, as ``case_lookup`` serves them)."""

    def __init__(self, backend: fake.FakeHysys | None = None, *, on_session=None) -> None:
        self.backend = backend or fake.FakeHysys()
        self.sessions: list[Any] = []
        self.on_session = on_session

    def session(self, copy_path: Path):
        self.backend.add_case(str(copy_path))
        session = self.backend.session()
        self.sessions.append(session)
        if self.on_session is not None:
            self.on_session(copy_path)
        return session

    def lookup(self, session, base: pb.PlainBase):
        plan = base.lookup_plan()
        beds = {b.hysys_name: b for b in base.beds}

        def lookup(word: str, name: str):
            if name not in plan.lookup_names.get(word, frozenset()):
                raise LookupError(f"the plain base's lookup serves no {word} {name!r}")
            obj = self.backend.lookup(word, name)
            if word == "operation" and name in beds:
                bed = beds[name]
                return BedStandIn(obj, bed_diameter(bed.area_m2), bed.void_fraction)
            return obj

        return lookup


CS4_BENCH_WORKBOOK = (
    Path(__file__).resolve().parents[2] / "tools" / "bench" / "cs4_settings" / "optim_settings.xlsx"
)
"""The cs4 bench workbook (part P12b; A-S2's switch b94b87c): the template as it stood before
the split, with the rows written for cs4 (the prices of toluene and hydrogen, the four heating
values, the scoped purchases and sizing inputs of the strict CapEx), as A-S2's bench build
writes it (its bytes are not those of the template before the switch; its rows are meant to
be). Since the switch the shipped template is the general one and holds none of them."""


def workbook_source() -> Path:
    """The workbook that :func:`workbook` copies: the cs4 bench workbook, because the
    stand-in bases here are cs4-shaped and the stand-in engine reports the price of toluene
    (as amendment 16B, 16B.7, point 4, gave A-S2's tests their bench workbook). FALLBACK: a
    tree without A-S2's switch b94b87c (this branch before the merge) has no bench workbook,
    and its shipped template still holds those rows, so the shipped template is copied."""
    from sketch2sim.optim.settings import TEMPLATE_PATH

    return CS4_BENCH_WORKBOOK if CS4_BENCH_WORKBOOK.is_file() else Path(TEMPLATE_PATH)


def workbook(
    tmp_path: Path,
    *,
    budget: int = 12,
    morris_r: int = 2,
    sobol_factor: int = 1,
    backbone: int = 5,
    name: str = "search.xlsx",
) -> Path:
    """A copy of :func:`workbook_source` (the cs4 bench workbook where the tree has it) with
    the run sheet filled (conftest's illustrative cs4 run values) and a small optimizer
    block. A test that needs no row written for cs4 copies the shipped template itself."""
    import shutil

    from .conftest import CS4_RUN, WorkbookEditor

    path = Path(tmp_path) / name
    shutil.copyfile(workbook_source(), path)
    with WorkbookEditor(path) as wb:
        for key, value in CS4_RUN.items():
            wb.set("run", key, value)
        wb.set("optimizer", "solve_budget", budget)
        wb.set("optimizer", "morris_r", morris_r)
        wb.set("optimizer", "sobol_factor", sobol_factor)
        wb.set("optimizer", "backbone_evals_per_run", backbone)
    return path


def write_variables(tmp_path: Path, *, held: tuple[str, ...], name="variables.json") -> Path:
    path = Path(tmp_path) / name
    path.write_text(json.dumps(variables_json(held=held), indent=1), encoding="utf-8")
    return path


# -- a plain base with no reactor and no recycle (amendment 3, item 4) ----------------------

FLAT_DROPPED = ("R101_V1", "R101_V2", "H2_to_tol_fresh")
"""The reactor's bed volumes and the ratio to a reference feed: not in a flat case."""


def flat_variables_json(*, held: tuple[str, ...] = ()) -> dict[str, Any]:
    """The fixture's handles without the reactor's variables and limits: stream
    temperatures, the tee split and the column's recovery and pressure remain."""
    data = variables_json(held=held)
    data["variables"] = [v for v in data["variables"] if v["id"] not in FLAT_DROPPED]
    data["constraints"] = [
        c for c in data["constraints"]
        if c.get("id") not in ("reactor_bed1_T_max", "reactor_bed2_T_max", "h2_ratio")
    ]
    return data


def write_flat_base(tmp_path: Path, name: str = "flat_base") -> Path:
    """A plain base folder with ``beds: []``, no recycle in ``lookup.json`` or in the gate
    inputs, and no reference flow: the shape of a new case without reactor or recycle."""
    lookup = lookup_json()
    lookup["names"]["recycle"] = []
    lookup["names"]["operation"] = [TEE, *fake.HEATERS, fake.COLUMN]
    physical = physical_json()
    for which in ("search_settings", "reporting_settings"):
        physical[which] = [r for r in physical[which] if r[0] != "recycle"]
    physical["beds"] = []
    physical["reference_flows_kgmole_h"] = {}
    physical["sources"] = {"search_settings": "a test: the column cap only"}
    manifest = manifest_json()
    del manifest["units"]["R-101"]
    manifest["manifest_sha256"] = spec_manifest.manifest_sha256(
        {k: v for k, v in manifest.items() if k != "manifest_sha256"}
    )
    return write_base(
        tmp_path,
        name,
        gate_inputs=GATE_INPUTS.model_copy(update={"recycles": ()}),
        lookup=lookup,
        physical=physical,
        manifest=manifest,
    )
