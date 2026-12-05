"""Stand-in tests of the general stage on a neutral case (B-S1's helper, task H8).

The outside reviewer's finding R14 (amendment 21A, 21A.6, item 10): the general stage's
tests ran only on a development case's section, with its bench sheet. These tests run
the command (``python -m sketch2sim.optim.spec_loop --fake``, stages ``fork``, ``d0``
and ``loop``) on a small case made up here, which belongs to no development case: one
heater Q2 and one distillation column Q1 with a partial condenser; streams W1 to W5
(their HYSYS names N1 to N5); components Alpha and Beta, and Gamma in the variant with
two components heavier than the light key::

    W1 (N1) -> Q2 -> W2 (N2) -> Q1 -> W3 (N3), the distillate: the product
                                   -> W4 (N4), the overhead vapour
                                   -> W5 (N5), the bottoms

Each test names the rule of the stage it shows. Every number is made up here, and every
expected value is worked by hand in a comment (``RULES.md`` rule 18). No HYSYS, no model
call, no web request: D0 runs on ``standin_fork_build.StandinHysys``, the loop stage on
``fake_spec_flowsheet.FakeSpecFlowsheet`` with the agents off (the fallback fill), and
``case_basis`` is a stand-in whose arithmetic is made up (neither Underwood's nor the
Trouton estimate).

Not repeated here: the stop ``product_not_overhead`` (amendment 20, 20.3, R1 (a)) has its
neutral tests in ``test_spec_loop_stage.py`` (B-S1, d70963e), and the empty ref of R21
is B-S1's own (``test_spec_loop_templates.py``).
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from sketch2sim.optim.completion import PREFLIGHT_ITEMS
from sketch2sim.optim.hysys import HysysSession
from sketch2sim.optim.settings import loader
from sketch2sim.optim.spec_loop import __main__ as command
from sketch2sim.optim.spec_loop import answers as fmt
from sketch2sim.optim.spec_loop import d0_driver, start_rule
from sketch2sim.optim.spec_loop import stage as loop_stage
from sketch2sim.optim.spec_loop.status import UnsolvedReport

from .fake_spec_flowsheet import FakeSpecFlowsheet
from .standin_fork_build import (
    TEMPLATE_SPECS,
    StandinHysys,
    no_real_hysys,  # noqa: F401 - the autouse guard
)

CASE = "neutral"
TWO = ("Alpha", "Beta")
THREE = ("Alpha", "Gamma", "Beta")  # Gamma listed before Beta on purpose
Z_TWO = {"Alpha": 0.38, "Beta": 0.62}
Z_THREE = {"Alpha": 0.38, "Gamma": 0.20, "Beta": 0.42}
BOILING_C = {"Alpha": 20.0, "Beta": 70.0, "Gamma": 120.0}  # made up
WEIGHTS = {"Alpha": 50.0, "Beta": 60.0, "Gamma": 70.0}  # made up, kg/kgmole
CONDENSER_GOAL_C = 40.0  # made up: the goal the stand-in's HYSYS holds by itself
BASIS_RUN_ID = "20261202T000000Z-neutral0"

# -- the fork's build, in the template's form (read by d0_driver.read_fork_build) --------

SCRIPT_HEAD = '''"""The neutral stand-in of the fork's generated script (helpers left out)."""
TYPES = {
    "heater": ["heaterop"],
    "column_distillation": ["distillation"],
}


def add_unit(key, name, type_names):
    raise SystemExit("never run")
'''
UNITS = (("Q2", "N-Q2", "heater"), ("Q1", "N-Q1", "column_distillation"))
STREAMS = tuple((f"W{i}", f"N{i}") for i in range(1, 6))
NAMES = dict(STREAMS)
CONNECTIONS = (("Q2", "W1", "single_in"), ("Q2", "W2", "single_out"))
COLUMN_FEEDS = (("Q1", "W2"),)
COLUMN_PRODUCTS = (
    ("Q1", "W3", "distillate"),
    ("Q1", "W4", "overhead_vapour"),
    ("Q1", "W5", "bottoms"),
)
HYSYS_TYPES = {"heater": "heaterop", "column_distillation": "distillation"}
PORT_MEMBERS = {"single_in": "FeedStream", "single_out": "ProductStream"}
COLUMN_PORTS = {
    "bottoms": "BtmLiquidProduct",
    "distillate": "TopLiquidProduct",
    "overhead_vapour": "TopVapourProduct",
}
WIRING = {"feed": "N2", "distillate": "N3", "bottoms": "N5", "vapour": "N4"}


def neutral_script() -> str:
    lines = [SCRIPT_HEAD, "units = {}"]
    lines += [f"add_unit({k!r}, {n!r}, TYPES[{t!r}])" for k, n, t in UNITS]
    lines.append("streams = {}")
    lines += [f"add_stream({k!r}, {n!r})" for k, n in STREAMS]
    lines += [f"connect({u!r}, {s!r}, {r!r})" for u, s, r in CONNECTIONS]
    lines += [f"connect_column_feed({u!r}, {s!r})" for u, s in COLUMN_FEEDS]
    lines += [
        f"connect_column_product({u!r}, {s!r}, {r!r})" for u, s, r in COLUMN_PRODUCTS
    ]
    return "\n".join(lines) + "\n"


def neutral_ir() -> tuple[dict, dict]:
    """The fork's ``step7_unit_view.json`` and ``step9_topology.json`` of the build (no
    unit folded into the column)."""
    ends: dict[str, dict[str, Any]] = {
        k: {"from": None, "to": None} for k, _ in STREAMS
    }
    for unit, stream, role in CONNECTIONS:
        ends[stream]["to" if role.endswith("_in") else "from"] = unit
    for unit, stream in COLUMN_FEEDS:
        ends[stream]["to"] = unit
    for unit, stream, _ in COLUMN_PRODUCTS:
        ends[stream]["from"] = unit

    def role(stream: str) -> str:
        end = ends[stream]
        if end["from"] is None:
            return "feed"
        return "product" if end["to"] is None else "intermediate"

    view = []
    topology: dict[str, Any] = {"units": {}, "energy": []}
    for key, name, _ in UNITS:
        ins = [s for s, e in ends.items() if e["to"] == key]
        outs = [s for s, e in ends.items() if e["from"] == key]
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
        topology["units"][key] = {
            "name": name,
            "feeds": [NAMES[s] for s in ins],
            "products": [NAMES[s] for s in outs],
        }
    return {"units_unit_view": view}, topology


def neutral_inventory(components: tuple[str, ...]) -> dict:
    """The build as ``StandinHysys`` holds it (D0's stand-in HYSYS)."""
    operations = []
    for key, name, kind in UNITS:
        if kind == "column_distillation":
            feeds = [NAMES[s] for u, s in COLUMN_FEEDS if u == key]
            products = [NAMES[s] for u, s, _ in COLUMN_PRODUCTS if u == key]
            ports: dict[str, Any] = {"Feeds": feeds}
            for u, s, r in COLUMN_PRODUCTS:
                if u == key:
                    ports[COLUMN_PORTS[r]] = NAMES[s]
            ports["TopWaterProduct"] = None
        else:
            feeds = [
                NAMES[s] for u, s, r in CONNECTIONS if u == key and r.endswith("_in")
            ]
            products = [
                NAMES[s]
                for u, s, r in CONNECTIONS
                if u == key and not r.endswith("_in")
            ]
            ports = {PORT_MEMBERS[r]: NAMES[s] for u, s, r in CONNECTIONS if u == key}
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
        "_fixture": "H8's neutral stand-in build (test_spec_loop_general_case.py)",
        "operations": operations,
        "material_streams": [n for _, n in STREAMS],
        "energy_streams": [],
        "fluid_packages": [
            {"property_package": "Peng-Robinson", "components": list(components)}
        ],
    }


def neutral_columns() -> dict:
    """``StandinHysys``'s column: the fork built 8 trays fed on tray 4 (made up)."""
    return {
        "N-Q1": {
            "tray_section": "Main Tower",
            "trays": 8,
            "feed_stage": 4,
            "internal_streams": ["N2", "N4", "N3", "N5"],
            "specs": TEMPLATE_SPECS,
            "pressures_kPa": [None, None],
        }
    }


def neutral_basis(components: tuple[str, ...]) -> dict:
    """The basis block (``STRUCTURE.md`` 4.3), in place of stage basis: the package SRK,
    the heater's energy stream, 12 stages fed on stage 6 (made up)."""
    return {
        "format": "s2s-basis-block-1",
        "package": "SRK",
        "block": {
            "property_package": {"fluid_package": "Basis-1", "to": "SRK"},
            "substitute_units": [],
            "energy_streams": [{"unit_id": "Q2"}],
            "tears": [],
            "preflight": [item["schemas"] for item in PREFLIGHT_ITEMS.values()],
        },
        "required": list(components),
        "columns": {
            "Q1": {
                "stages": 12,
                "feed_stage": 6,
                "stages_basis": "trays",
                "reason": "made up for the neutral case",
                "hysys_stages": 12,
                "hysys_feed_stage": 6,
            }
        },
        "choices": [],
        "call_id": None,
        "inputs": {},
    }


def neutral_sheet(
    components: tuple[str, ...] = TWO,
    z: dict[str, float] | None = None,
    *,
    product: str = "Alpha",
    heater_outlet_C: float | None = 85.0,
) -> dict:
    """The answer sheet (``s2s-answers-1``). The feed W1: 30 C, 300 kPa absolute,
    100 kmol/h, the mole fractions ``z``; the heater's outlet 85 C; the overhead vapour
    W4 at 250 kPa absolute; the column's pressure drop 15 kPa; the product ``product`` in
    W3 at 0.95 (mole). All made up."""
    z = dict(Z_TWO if z is None else z)
    here = {"kind": "case", "label": CASE}
    feed = {"kind": "stream", "label": "W1", "role": "feed"}

    def entry(id_, quantity, location, value, unit, **extra):
        return {
            "id": id_,
            "quantity": quantity,
            "location": location,
            "value": value,
            "unit": unit,
            **extra,
            "source": "answer",
            "source_ref": "p" + id_[1:],
        }

    values = [
        entry("a11", "temperature", feed, 30.0, "C"),
        entry("a12", "pressure", feed, 300.0, "kPa", pressure_basis="absolute"),
        entry("a13", "flow", feed, 100.0, "kmol/h"),
        entry("a14", "composition", feed, z, "fraction", basis="mole"),
        entry(
            "a15",
            "pressure",
            {"kind": "stream", "label": "W4", "role": "product"},
            250.0,
            "kPa",
            pressure_basis="absolute",
        ),
        entry("a16", "pressure_drop", {"kind": "column", "label": "Q1"}, 15.0, "kPa"),
    ]
    if heater_outlet_C is not None:
        values.append(
            entry(
                "a17",
                "temperature",
                {"kind": "unit", "label": "Q2", "port": "outlet"},
                heater_outlet_C,
                "C",
            )
        )
    sheet = {
        "format": "s2s-answers-1",
        "case": CASE,
        "version": 1,
        "status": "draft",
        "source_sheet_sha256": "0" * 64,
        "property_package": entry("a01", "property_package", here, "SRK", ""),
        "components": [
            entry(f"a0{i + 2}", "component_name", here, c, "")
            for i, c in enumerate(components)
        ],
        "product": {
            "stream": "W3",
            "component": product,
            "purity": entry(
                "a10",
                "purity",
                {"kind": "stream", "label": "W3", "role": "product"},
                0.95,
                "fraction",
                basis="mole",
            ),
        },
        "values": values,
        "columns": [
            {
                "label": "Q1",
                "stages": "not given",
                "feed_stage": "not given",
                "condenser_type": "not given",
            }
        ],
    }
    assert fmt.check_answers(sheet) == [], fmt.check_answers(sheet)
    return sheet


# -- the stand-ins of the command ------------------------------------------------------------


def fork_build(components: tuple[str, ...]):
    """The fork stage of the stand-in: the generated script, the built case, the IR and,
    in place of stage basis, the basis block."""

    def build(folder, image, log) -> None:
        folder.fork_output_dir.mkdir(parents=True, exist_ok=True)
        folder.fork_log_dir.mkdir(parents=True, exist_ok=True)
        (folder.fork_output_dir / d0_driver.SCRIPT_NAME).write_text(
            neutral_script(), encoding="utf-8"
        )
        (folder.fork_output_dir / "Q.hsc").write_bytes(b"the neutral built case")
        view, topology = neutral_ir()
        (folder.fork_log_dir / "step7_unit_view.json").write_text(
            json.dumps(view), encoding="utf-8"
        )
        (folder.fork_log_dir / "step9_topology.json").write_text(
            json.dumps(topology), encoding="utf-8"
        )
        path = folder.path / "basis" / BASIS_RUN_ID / d0_driver.BASIS_FILE
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(neutral_basis(components), indent=2), "utf-8")
        log("the neutral stand-in's fork build", {"image": str(image)})

    return build


def d0_world(components: tuple[str, ...]):
    """D0's stand-in HYSYS holding the neutral build, and a session factory on it."""
    world = StandinHysys(neutral_inventory(components), columns=neutral_columns())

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


@dataclass(frozen=True)
class Reflux:
    r_min: float
    reflux_ratio: float
    rule: str = "the H8 stand-in's default_reflux"


class CaseBasisStandIn:
    """Stands in for ``case_basis`` with the signatures the stage calls and made-up
    arithmetic: alpha = 1 + (Tb_heavy - Tb_light) / 50 K; r_min = 1 / (alpha - 1); the
    reflux ratio 1.5 r_min. It records each call."""

    def __init__(self) -> None:
        self.calls: list[tuple] = []

    def alpha_from_boiling_points(self, tb_light, tb_heavy, pressure):
        self.calls.append(("alpha_from_boiling_points", tb_light, tb_heavy, pressure))
        return 1.0 + (tb_heavy - tb_light) / 50.0

    def default_reflux(self, alpha, x_feed, x_distillate):
        self.calls.append(("default_reflux", alpha, x_feed, x_distillate))
        r_min = 1.0 / (alpha - 1.0)
        return Reflux(r_min, 1.5 * r_min)


def seed_from(record: dict[str, Any]):
    """Build D0's operations in the loop's stand-in (the column is the stand-in's own)."""

    def seed(fake: FakeSpecFlowsheet) -> None:
        for name, op in record["structure_operations"].items():
            for streams in op["ports"].values():
                for stream in streams:
                    fake.streams.setdefault(stream, {})
            if op["type"] == "distillation":
                continue
            puts: dict[str, Any] = {}
            ports: dict[str, list[str]] = {}
            for port, streams in op["ports"].items():
                if port in ("Feeds", "Products"):
                    ports[port] = list(streams)
                elif streams:
                    puts[port] = streams[0]
            for energy in op.get("energy") or []:
                fake.energy.setdefault(energy, {})
                puts["EnergyStream"] = energy
            fake.units[name] = {"type": op["type"], "puts": puts, "ports": ports}

    return seed


def loop_specs(record: dict[str, Any], condenser_goal_C: float | None) -> tuple:
    """The column's specifications in the loop's stand-in (name, type, goal, active,
    unit): the template's start-up set on, with its overhead vapour rate (the template of
    a partial condenser), D0's two specifications off, by the names D0's record gives,
    and the condenser temperature off, holding ``condenser_goal_C`` as its own goal."""
    d0_specs = record["columns"]["Q1"]["specs"]
    return (
        ("Reflux Ratio", "clmrefluxspec", None, True, ""),
        ("Distillate Rate", "clmdrawspec", None, True, "kgmole/h"),
        ("Ovhd Vap Rate", "clmdrawspec", None, True, "kgmole/h"),
        ("Reflux Rate", "clmrefluxratespec", None, False, "kgmole/h"),
        ("Btms Prod Rate", "clmdrawspec", None, False, "kgmole/h"),
        *((s["name"], s["type"], None, False, "") for s in d0_specs),
        ("Condenser Temperature", "clmtempspec", condenser_goal_C, False, "C"),
    )


def neutral_chain(
    tmp_path: Path,
    components: tuple[str, ...] = TWO,
    z: dict[str, float] | None = None,
    *,
    product: str = "Alpha",
    condenser_goal_C: float | None = CONDENSER_GOAL_C,
) -> SimpleNamespace:
    """Stages ``fork`` and ``d0`` run on the neutral case; the loop's stand-ins ready."""
    protected_dir = tmp_path / "protected"
    protected_dir.mkdir()
    protected = {}
    for name in command.PROTECTED:
        data = f"made-up {name}".encode()
        (protected_dir / name).write_bytes(data)
        protected[name] = hashlib.sha256(data).hexdigest()
    world, factory = d0_world(components)
    hooks = command.Hooks(
        fork_build=fork_build(components),
        session_factory=factory,
        process_table=world.table,
        protected_dir=protected_dir,
        protected=protected,
        timeouts={k: 60.0 for k in command.D0_TIMEOUTS},
    )
    sheet = tmp_path / "answers_neutral.json"
    sheet.write_text(
        json.dumps(neutral_sheet(components, z, product=product), indent=1),
        encoding="utf-8",
    )
    image = tmp_path / "drawing.png"
    image.write_bytes(b"a made-up drawing")
    folder = tmp_path / "runs" / f"new_{CASE}" / "r1"
    marker = tmp_path / "logs" / "notes_B" / "HYSYS_IN_USE_H8.md"
    argv = [
        "--case",
        CASE,
        "--image",
        str(image),
        "--answers",
        str(sheet),
        "--settings",
        str(loader.TEMPLATE_PATH),
        "--run-folder",
        str(folder),
        "--marker",
        str(marker),
        "--deadline-min",
        # round 0 holds five writes under the release deadline of 240 s (the row
        # RELEASE-S: amendment 127, 127.3, item 5 (b)), 1620 s with its save: more
        # than the 1500 s that 40 minutes leave after the end reserve
        "60",
        "--fake",
    ]
    for stage in ("fork", "d0"):
        assert command.main([*argv, "--stage", stage], hooks=hooks) == 0, _log(folder)[
            -4:
        ]
    record_path = next((folder / "d0").glob("*/d0_record.json"))
    record = json.loads(record_path.read_text(encoding="utf-8"))
    fake = FakeSpecFlowsheet(
        components=record["component_order"],
        column=record["columns"]["Q1"]["hysys_name"],
        specs=loop_specs(record, condenser_goal_C),
        column_streams=WIRING,
        product_component=product,
        seed=seed_from(record),
    )
    basis = CaseBasisStandIn()
    hooks.loop = {
        # no run_agent: the agents are off, and the fill is the fallback's
        "session_factory": lambda log: fake.session(log=log),
        "case_basis": basis,
        "properties": lambda session, names: {
            c: {"tb_C": BOILING_C[c], "mw": WEIGHTS[c], "source": "H8's made-up table"}
            for c in names
        },
    }
    return SimpleNamespace(
        hooks=hooks,
        argv=argv,
        folder=folder,
        marker=marker,
        fake=fake,
        record=record,
        record_path=record_path,
        basis=basis,
    )


def _log(folder: Path) -> list[dict]:
    path = folder / "spec_loop_log.jsonl"
    if not path.is_file():
        return []
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]


def _events(chain, name: str) -> list[dict]:
    return [e for e in _log(chain.folder) if e["event"] == name]


def _jsonl(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]


def _run_loop(chain) -> tuple[int, Path]:
    code = command.main([*chain.argv, "--stage", "loop"], hooks=chain.hooks)
    (out,) = (chain.folder / "loop").iterdir()
    return code, out


@pytest.fixture
def chain(tmp_path):
    return neutral_chain(tmp_path)


# -- the tests ----------------------------------------------------------------------------


def test_the_stage_builds_the_neutral_case_to_built_hsc_and_the_export(chain):
    """Rule: the short order of ``STRUCTURE.md`` 6.1 without a reaction part (``round0``,
    ``column``, ``open_loop``, ``done``; ``stage.stop_on_other_order``), each passed
    part saving its checkpoint, the build ending at ``built.hsc``, ``export/`` and
    ``loop_result.json`` (4.6), here on a case of one heater and one column."""
    code, out = _run_loop(chain)
    assert code == command.EXIT["ok"], _log(chain.folder)[-6:]
    result = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))
    assert result["solved"] and result["active_pair"] == ["purity", "reflux_ratio"]
    # the agents off: no call, and the fixed menu (STRUCTURE.md 6.5, case (a))
    assert result["free_rounds"] == "off" and result["calls_used"] == 0
    assert result["rounds"] == 0
    rounds = _jsonl(out / "rounds.jsonl")
    assert [(r["part"], r["action"]) for r in rounds] == [
        ("round0", "fixed"),
        ("round0", "passed"),
        ("column", "fixed"),
        ("column", "passed"),
        ("open_loop", "fixed"),
        ("open_loop", "passed"),
        ("done", "fixed"),
    ]
    (end,) = _events(chain, "loop_end")
    assert end["last_part"] == "open_loop"
    assert set(end["checkpoints"]) == {"d0", "round0", "column", "open_loop"}
    assert (out / "built.hsc").is_file()
    assert {f.name for f in (out / "export").iterdir()} == {
        "gate_inputs.json",
        "lookup.json",
        "physical.json",
        "spec_manifest.json",
        "base_reads.json",
    }
    gate_inputs = json.loads((out / "export" / "gate_inputs.json").read_text("utf-8"))
    # the product as the sheet gives it: W3 (N3), Alpha at 0.95
    assert gate_inputs["product"]["stream"] == "N3"
    assert gate_inputs["pin"]["value"] == pytest.approx(0.95)
    assert gate_inputs["recycles"] == []
    assert not chain.marker.exists()


def test_round_0_fills_the_slots_from_the_sheet_and_defaults_csv(chain):
    """Rule: the fill without the agents (``values_agent.fallback_fill``): each slot
    takes its answer (``case.answers_by_slot``), else its DEFAULT row of
    ``defaults.csv``; one slot of each group; a slot left with neither is a question.
    Round 0 writes every filled value but the column's specifications
    (``STRUCTURE.md`` 6.1), after the column's preparation: its start cap, and every
    specification off, so that the column runs none during the pre-round. Round 0's
    action writes the preparation under part ``column``, round 0, by rule, as on
    Wednesday's run (B-S1's request 4, option (a))."""
    code, out = _run_loop(chain)
    assert code == command.EXIT["ok"]
    proposals = _jsonl(out / "proposals.jsonl")
    round0 = [w for w in proposals if w["part"] == "round0"]
    assert round0 and all(w["source"] != "repair" for w in round0)
    # the preparation comes before round 0's values; the column step's own comes after
    first_value = min(w["written_seq"] for w in round0)
    prepared = [
        w
        for w in proposals
        if w["part"] == "column"
        and w["source"] == "repair"
        and w["written_seq"] < first_value
    ]
    assert {(w["round"], w["by"], w["call_id"]) for w in prepared} == {
        (0, "rule", None)
    }
    # the cap: the row COLUMN-CAP-START, 1000 iterations
    (cap,) = [w for w in prepared if w["slot"] == "cap"]
    assert (cap["object_name"], cap["member"], cap["value"]) == (
        "N-Q1",
        "MaximumIterations",
        1000,
    )
    assert cap["ref"] == "COLUMN-CAP-START"
    # every specification off: the template's five, D0's two and the condenser
    # temperature, 5 + 2 + 1 = 8
    switched = {w["object_name"]: w["value"] for w in prepared if w["slot"] == "switch"}
    assert switched == {
        f"N-Q1/{name}": False
        for name in (
            "Reflux Ratio",
            "Distillate Rate",
            "Ovhd Vap Rate",
            "Reflux Rate",
            "Btms Prod Rate",
            "Alpha Purity",
            "Alpha Recovery",
            "Condenser Temperature",
        )
    }
    assert len(prepared) == 1 + 8
    written = [w for w in round0 if w["source"] != "repair"]
    got = {w["slot"]: (w["value"], w["source"], w["ref"]) for w in written}
    assert got == {
        # the feed W1, each from its answer
        "W1:temperature": (30.0, "answer", "a11"),
        "W1:pressure": (300.0, "answer", "a12"),
        "W1:molar_flow": (100.0, "answer", "a13"),
        # in the order of D0's components, Alpha then Beta
        "W1:composition": ([0.38, 0.62], "answer", "a14"),
        # the heater: its pressure drop not answered, so the row HX-DP (41 kPa); its
        # outlet temperature answered, so the duty of its group is left
        "Q2:pressure_drop": (41.0, "DEFAULT", "HX-DP"),
        "Q2:outlet_temperature": (85.0, "answer", "a17"),
        # the column: the top from the overhead vapour's pressure; the bottom derived,
        # top + the column's drop = 250 + 15 = 265 kPa; the condenser's and the
        # reboiler's drops from their rows (0 kPa each)
        "Q1:top_pressure": (250.0, "answer", "a15"),
        "Q1:bottom_pressure": (265.0, "answer", "a15+a16"),
        "Q1:condenser_pressure_drop": (0.0, "DEFAULT", "CONDENSER-DP"),
        "Q1:reboiler_pressure_drop": (0.0, "DEFAULT", "REBOILER-DP"),
    }
    assert all(w["problems"] == [] for w in written)
    # each under the fill's caller: without the agents the fallback, under no call
    assert {(w["by"], w["call_id"]) for w in written} == {("fallback", None)}
    # the partial condenser's temperature has no answer (no reflux drum was folded into
    # the column) and no row: the one question of the fill
    (fill,) = _events(chain, "fill")
    assert fill["agents"] == "off"
    assert [q["slot"] for q in fill["questions"]] == ["Q1:condenser_temperature"]


def test_the_start_pair_is_d_equal_f_z_over_x_d_and_the_reflux_of_the_two_keys(chain):
    """Rule: the column part's start (``stage`` column action, ``templates.start_pair``):
    the column feed's flow F and the light key's fraction z read after round 0; the
    light key is the product's component and the heavy key the component that boils next
    above it (``stage.keys_of``); alpha from ``case_basis.alpha_from_boiling_points``
    on the two keys' boiling points at the top pressure; D = F z / x_D; the reflux ratio
    from ``case_basis.default_reflux(alpha, z, x_D)``."""
    code, out = _run_loop(chain)
    assert code == command.EXIT["ok"]
    start = json.loads((out / "start_pair.json").read_text(encoding="utf-8"))
    # F: the heater passes W1's 100 kgmole/h to N2; z: Alpha's 0.38; x_D: the purity 0.95
    assert start["feed"] == "N2"
    assert start["flow_kgmole_h"] == pytest.approx(100.0)
    assert start["z_light"] == pytest.approx(0.38)
    assert start["x_distillate"] == pytest.approx(0.95)
    # Alpha boils at 20 C and Beta, the only other, at 70 C: Beta is the heavy key
    assert start["keys"] == ["Alpha", "Beta"]
    assert start["boiling_points_C"] == {"Alpha": 20.0, "Beta": 70.0}
    assert start["top_kPa"] == pytest.approx(250.0)
    # the stand-in: alpha = 1 + (70 - 20) / 50 = 2; r_min = 1 / (2 - 1) = 1; R = 1.5
    assert start["alpha"] == pytest.approx(2.0)
    assert start["reflux_ratio"] == pytest.approx(1.5)
    # D = F z / x_D = 100 * 0.38 / 0.95 = 38 / 0.95 = 40 kgmole/h
    assert start["distillate_kgmole_h"] == pytest.approx(40.0)
    assert start["rules"] == {
        "distillate_rate": "D = F z / x_D",
        "reflux_ratio": "the H8 stand-in's default_reflux",
    }
    calls = chain.basis.calls
    assert ("alpha_from_boiling_points", 20.0, 70.0, 250.0) in calls
    reflux = [c for c in calls if c[0] == "default_reflux"]
    assert reflux and all(c[1:] == pytest.approx((2.0, 0.38, 0.95)) for c in reflux), (
        reflux
    )
    # the two start goals go through the door with the rule as their origin
    goals = {
        w["slot"]: (w["value"], w["source"], w["ref"])
        for w in _jsonl(out / "proposals.jsonl")
        if w["slot"] in ("Q1:start_reflux_ratio", "Q1:start_distillate_rate")
    }
    assert goals["Q1:start_reflux_ratio"][0] == pytest.approx(1.5)
    assert goals["Q1:start_distillate_rate"][0] == pytest.approx(40.0)
    assert {source for _, source, _ in goals.values()} == {"rule"}


def test_a_partial_condenser_without_an_answer_keeps_hysys_own_temperature(chain):
    """Rule: ``keep_hysys_default`` (``STRUCTURE.md`` section 8; ``column_step``): a
    partial condenser whose temperature is neither answered nor derived keeps the goal
    HYSYS holds; the step reads it, logs it and writes no goal. The condenser
    temperature is on with each pair: a partial condenser takes three specifications
    (the stand-in's ``COLUMN_DOF``)."""
    code, out = _run_loop(chain)
    assert code == command.EXIT["ok"]
    (kept,) = _events(chain, "keep_hysys_default")
    assert kept == {
        **kept,
        "spec": "Condenser Temperature",
        "goal_C": CONDENSER_GOAL_C,  # the stand-in's own 40 C
    }
    written = _jsonl(out / "proposals.jsonl")
    condenser = [w for w in written if w["object_name"] == "N-Q1/Condenser Temperature"]
    # only switched (off for the pre-round, on with each pair), never given a goal
    assert condenser and {w["member"] for w in condenser} == {"IsActive"}
    on = {
        pair: sorted(
            w["object_name"].split("/", 1)[1]
            for w in written
            if w["ref"] == pair and w["member"] == "IsActive" and w["value"] is True
        )
        for pair in ("pair:reflux_ratio+distillate_rate", "pair:purity+reflux_ratio")
    }
    assert on == {
        # the start pair and the condenser temperature: 2 + 1 = 3
        "pair:reflux_ratio+distillate_rate": [
            "Condenser Temperature",
            "Distillate Rate",
            "Reflux Ratio",
        ],
        # the final pair (purity with the reflux ratio) and the condenser temperature
        "pair:purity+reflux_ratio": [
            "Alpha Purity",
            "Condenser Temperature",
            "Reflux Ratio",
        ],
    }
    spec = chain.fake.specs["Condenser Temperature"]
    assert spec["goal"] == CONDENSER_GOAL_C and spec["active"]


def test_a_condenser_goal_hysys_does_not_know_ends_the_build_unsolved(tmp_path):
    """Rule: under ``keep_hysys_default`` a goal that HYSYS does not know is the step's
    stop ``condenser_temperature_unknown``; the column part fails, and with the agents
    off the fixed menu runs (``STRUCTURE.md`` 6.5: reset and run, raise the cap once,
    stop): the build ends unsolved, with no ``built.hsc``."""
    chain = neutral_chain(tmp_path, condenser_goal_C=None)
    code, out = _run_loop(chain)
    assert code == command.EXIT["unsolved"]
    result = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))
    assert not result["solved"] and not (out / "built.hsc").exists()
    steps = [
        json.loads(p.read_text("utf-8")) for p in sorted((out / "steps").iterdir())
    ]
    assert steps and all(
        s["error"]["class"] == "stop"
        and s["error"]["code"] == "condenser_temperature_unknown"
        for s in steps
    )
    rounds = _jsonl(out / "rounds.jsonl")
    assert [r["action"] for r in rounds if r["part"] == "column"] == [
        "fixed",
        "reset_and_run",
        "raise_cap_once",
        "stop",
    ]
    assert result["stop_reason"] == "the fixed menu ended on part column"


def test_a_product_with_nothing_boiling_above_it_is_the_stop_no_heavy_key(tmp_path):
    """Rule: ``stage.keys_of``: the heavy key is the component that boils next above the
    product's; when none boils above it, the start pair has no heavy key and the column
    part fails with a step record named ``no_heavy_key`` (amendment 76, 76.4, item
    2 (a); the stage once stopped by name). Here the product of W3 is Beta, the heavier
    of the two (70 C against Alpha's 20 C)."""
    chain = neutral_chain(tmp_path, product="Beta")
    code, out = _run_loop(chain)
    assert code == command.EXIT["unsolved"]
    assert not (chain.folder / "questions.json").exists()
    steps = [
        json.loads(p.read_text("utf-8")) for p in sorted((out / "steps").iterdir())
    ]
    column = [s for s in steps if s["step"] == "column"]
    assert column and {s["error"]["code"] for s in column} == {"no_heavy_key"}
    # the stop comes in the column part, after round 0 and before the start pair
    assert not (out / "start_pair.json").exists()
    assert chain.basis.calls == []
    assert not (out / "built.hsc").exists()


def test_with_two_components_heavier_than_the_light_key_the_next_one_is_the_heavy_key(
    tmp_path,
):
    """Rule: ``stage.keys_of`` takes as the heavy key the component that boils NEXT above
    the light key, by boiling point, not by the components' order nor the heaviest. Of
    the three, Alpha (20 C) is the product; Beta (70 C) and Gamma (120 C) both boil above
    it, and Gamma comes first in the sheet's list. The rest of the start is as with two
    components (``templates.start_pair``)."""
    chain = neutral_chain(tmp_path, THREE, Z_THREE)
    code, out = _run_loop(chain)
    assert code == command.EXIT["ok"], _log(chain.folder)[-6:]
    start = json.loads((out / "start_pair.json").read_text(encoding="utf-8"))
    assert start["keys"] == ["Alpha", "Beta"]
    assert start["boiling_points_C"] == {"Alpha": 20.0, "Beta": 70.0}
    # alpha = 1 + (70 - 20) / 50 = 2, so R = 1.5 / (2 - 1) = 1.5; with Gamma taken
    # instead it would be 1 + (120 - 20) / 50 = 3, and R = 1.5 / 2 = 0.75
    assert start["alpha"] == pytest.approx(2.0)
    assert start["reflux_ratio"] == pytest.approx(1.5)
    # z is Alpha's fraction of the whole feed, 0.38 (not of the two keys alone, which
    # would be 0.38 / 0.80 = 0.475): D = 100 * 0.38 / 0.95 = 40 kgmole/h
    assert start["z_light"] == pytest.approx(0.38)
    assert start["distillate_kgmole_h"] == pytest.approx(40.0)
    assert ("alpha_from_boiling_points", 20.0, 70.0, 250.0) in chain.basis.calls
    # the composition written in round 0 follows D0's component order
    order = chain.record["component_order"]
    assert sorted(order) == ["Alpha", "Beta", "Gamma"]
    (comp,) = [
        w
        for w in _jsonl(out / "proposals.jsonl")
        if w["slot"] == "W1:composition" and w["part"] == "round0"
    ]
    assert comp["value"] == pytest.approx([Z_THREE[c] for c in order])


def test_d0_arguments_on_the_neutral_sheet_and_basis_block(chain):
    """Rule: ``d0_driver.d0_arguments`` (``STRUCTURE.md`` 4.3), as stage d0 records it in
    ``d0_driver_<run_id>.json``: the package, the components and the column's stages
    come from the basis block, never from the sheet; the column's two specifications
    name the product's component and are drawn on the column product it leaves by; the
    heater's energy stream takes its utility by ``utility_by_temperature`` from the
    answered outlet."""
    run_id = chain.record_path.parent.name
    record = json.loads(
        (chain.folder / f"d0_driver_{run_id}.json").read_text(encoding="utf-8")
    )
    assert record["package"] == "SRK"
    assert record["required"] == ["Alpha", "Beta"]
    assert record["block"] == neutral_basis(TWO)["block"]
    assert record["columns"] == {
        "Q1": {
            "specs": [
                {
                    "name": "Alpha Purity",
                    "type": "clmcompfracspec",
                    "component": "Alpha",
                    "draw": "N3",
                },
                {
                    "name": "Alpha Recovery",
                    "type": "clmcomprecoveryspec",
                    "component": "Alpha",
                    "draw": "N3",
                },
            ],
            # the basis block's 12 stages fed on stage 6, not the fork's 8 and 4
            "stages": 12,
            "feed_stage": 6,
        }
    }
    # the outlet 85 C + dT_min 10 K = 95 C; the lowest steam of the settings template
    # with its supply at or above 95 C is LP Steam (160 C)
    assert record["energy_streams"] == {
        "Q2": {
            "utility": "LP Steam",
            "hysys_utility_tag": "LP Steam",
            "needs_tag": True,
            "hysys_name": "Q-Q2",
        }
    }
    [default] = record["defaults"]
    assert (default["rule"], default["unit"], default["utility"]) == (
        "utility_by_temperature",
        "Q2",
        "LP Steam",
    )
    assert "provisional" not in default
    assert record["fork_writes"] == []
    assert record["inputs"]["basis"]["run_id"] == BASIS_RUN_ID


@pytest.mark.parametrize(
    ("outlet_C", "utility", "rule"),
    [
        # 85 + 10 = 95 <= 160, LP Steam's supply: the lowest steam that reaches it
        (85.0, "LP Steam", "utility_by_temperature"),
        # 180 + 10 = 190: above LP's 160 and MP's 184, at or below HP's 254
        (180.0, "HP Steam", "utility_by_temperature"),
        # 250 + 10 = 260: above every steam (HP's 254), so Fired Heat
        (250.0, "Fired Heat", "utility_by_temperature"),
        # no outlet answered: the heating utility that serves any outlet, Fired Heat,
        # provisional (utility_without_outlet)
        (None, "Fired Heat", "utility_without_outlet"),
    ],
)
def test_d0_arguments_choose_the_heaters_utility_by_its_outlet(
    tmp_path, outlet_C, utility, rule
):
    """Rule: ``d0_driver.utility_for`` (``utility_by_temperature``): a heater takes the
    steam of the lowest supply temperature at least dT_min above its outlet, else Fired
    Heat; a heater with no outlet answered takes ``utility_without_outlet``,
    provisional. The steam rows and dT_min (10 K) are the settings template's; the
    outlets are made up. Called directly on the neutral build, sheet and basis block."""
    script = tmp_path / d0_driver.SCRIPT_NAME
    script.write_text(neutral_script(), encoding="utf-8")
    build = d0_driver.read_fork_build(script)
    path = tmp_path / "answers_neutral.json"
    path.write_text(
        json.dumps(neutral_sheet(heater_outlet_C=outlet_C)), encoding="utf-8"
    )
    sheet = fmt.load_answers(path)
    block = tmp_path / "basis" / BASIS_RUN_ID / d0_driver.BASIS_FILE
    block.parent.mkdir(parents=True)
    block.write_text(json.dumps(neutral_basis(TWO)), encoding="utf-8")
    basis = d0_driver.load_basis_block(tmp_path)
    utilities, dT_min = d0_driver.utilities_from_workbook(
        loader.read_workbook(loader.TEMPLATE_PATH)
    )
    assert dT_min == 10.0
    arguments = d0_driver.d0_arguments(
        build, sheet, basis=basis, utilities=utilities, dT_min=dT_min
    )
    assert arguments.energy_streams["Q2"]["utility"] == utility
    [default] = arguments.defaults
    assert (default["rule"], default["unit"], default["utility"]) == (
        rule,
        "Q2",
        utility,
    )
    assert default.get("provisional", False) is (outlet_C is None)
    # the specifications and stages do not depend on the outlet
    column = arguments.columns["Q1"]
    assert [s["name"] for s in column["specs"]] == ["Alpha Purity", "Alpha Recovery"]
    assert (column["stages"], column["feed_stage"]) == (12, 6)


def test_a_build_whose_status_does_not_read_solved_at_the_end_is_not_saved(
    chain, monkeypatch
):
    """Rule (amendment 74, 74.6, item 1): every part passed, but the case's own status,
    read just before the save, does not read solved: the build ends unsolved, with the
    stop ``not_solved_at_save`` and what the status read, and no ``built.hsc``; the
    event ``loop_end`` logs that end (amendment 82, 82.4, item 8)."""
    seen = []

    def not_solved(lookup, plan):
        seen.append(plan)
        return {"unknown_streams": ["a made-up stream"]}

    monkeypatch.setattr(loop_stage, "unsolved_at_save", not_solved)
    code, out = _run_loop(chain)
    assert code == command.EXIT["unsolved"] and len(seen) == 1
    result = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))
    assert (
        not result["solved"] and result["stop_reason"] == loop_stage.NOT_SOLVED_AT_SAVE
    )
    assert result["unsolved"] == {"unknown_streams": ["a made-up stream"]}
    assert not (out / "built.hsc").exists()
    (end,) = _events(chain, "loop_end")
    assert end["solved"] is False
    assert end["stop_reason"] == loop_stage.NOT_SOLVED_AT_SAVE


def test_the_status_at_the_save_is_none_when_solved_else_what_it_read(monkeypatch):
    """``stage.unsolved_at_save``: None on a status that reads solved; else the status's
    record; a read that raises gives its error."""
    solved = UnsolvedReport(
        streams={"S1": {"temperature": True}},
        columns={"C-1": {"converged": True, "degrees_of_freedom": 0}},
    )
    unknown = UnsolvedReport(streams={"S1": {"temperature": False}})
    unconverged = UnsolvedReport(columns={"C-1": {"converged": False}})
    for report, want in (
        (solved, None),
        (unknown, unknown.record()),
        (unconverged, unconverged.record()),
    ):
        monkeypatch.setattr(loop_stage, "read_status", lambda lookup, plan, r=report: r)
        assert loop_stage.unsolved_at_save(None, None) == want

    def gone(lookup, plan):
        raise RuntimeError("the server is gone")

    monkeypatch.setattr(loop_stage, "read_status", gone)
    assert loop_stage.unsolved_at_save(None, None) == {
        "read_error": "RuntimeError: the server is gone"
    }


def test_a_column_feed_not_known_fails_the_column_part_by_its_name(chain, monkeypatch):
    """Rule (amendment 74, 74.6, item 1): a column feed that is not known as the column
    part starts no longer ends the stage with a named stop; the part fails with a step
    record named ``column_feed_unknown``, which says what the status read, and the fixed
    menu (the agents off) takes the part: the build ends unsolved."""
    monkeypatch.setattr(
        loop_stage, "read_feed", lambda *args, **kwargs: (None, None, {})
    )
    code, out = _run_loop(chain)
    assert code == command.EXIT["unsolved"], _log(chain.folder)[-6:]
    assert not (chain.folder / "questions.json").exists()
    steps = [
        json.loads(p.read_text("utf-8")) for p in sorted((out / "steps").iterdir())
    ]
    column = [s for s in steps if s["step"] == "column"]
    assert column and all(
        not s["ok"]
        and s["error"]["class"] == "stop"
        and s["error"]["code"] == loop_stage.COLUMN_FEED_UNKNOWN
        and "unsolved" in s["result"]
        for s in column
    )
    rounds = _jsonl(out / "rounds.jsonl")
    assert [r["action"] for r in rounds if r["part"] == "column"] == [
        "fixed",
        "reset_and_run",
        "raise_cap_once",
        "stop",
    ]
    result = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))
    assert not result["solved"] and not (out / "built.hsc").exists()
    # the start rule's named stop is the column step's first in the part where the run
    # ended (82.4, item 8; the review of (p4) to (p7), should-fix 4)
    stop = result["unsolved"]["first_column_stop"]
    assert (stop["code"], stop["part"]) == (loop_stage.COLUMN_FEED_UNKNOWN, "column")


def _raises(error: Exception):
    def call(*args, **kwargs):
        raise error

    return call


# each stop of the column's start rule, made by one stand-in: (its code, the name stood
# in, the stand-in, the id of the question its step record keeps, or None)
RULE_STOPS = {
    # the feed holds the product's component alone: no component boils above it
    "no_heavy_key": (
        "read_feed",
        lambda *args, **kwargs: (100.0, 1.0, {"Alpha": 1.0, "Beta": 0.0}),
        None,
    ),
    "no_top_pressure": ("filled_top_pressure", lambda *args, **kwargs: None, None),
    "start_pair_basis": (
        "start_pair",
        _raises(ValueError("a stand-in's error of the start pair")),
        "q_start_pair",
    ),
    # a stop of the rule for a product at the bottom, raised where the keys are taken
    "pure_distillate": (
        "keys_of",
        _raises(start_rule.StartRuleError("pure_distillate", "a stand-in's stop")),
        "q_bottom_start_Q1",
    ),
}


@pytest.mark.parametrize("code", sorted(RULE_STOPS))
def test_a_stop_of_the_column_start_rule_fails_the_column_part_by_its_name(
    chain, monkeypatch, code
):
    """Rule (amendment 76, 76.4, item 2 (a)): a stop of the column's start rule (no heavy
    key in the feed, no filled top pressure, a start pair that cannot be computed, a stop
    of the rule for a product at the bottom) no longer ends the stage: the part fails with
    a step record named by the stop's code, which says what the status read and keeps
    the stop's question, and the fixed menu (the agents off) takes the part; the build
    ends unsolved. The builder's own call of the step needs no rule (its flat form gives
    the start pair and its goals)."""
    name, stand_in, question = RULE_STOPS[code]
    monkeypatch.setattr(loop_stage, name, stand_in)
    out_code, out = _run_loop(chain)
    assert out_code == command.EXIT["unsolved"], _log(chain.folder)[-6:]
    assert not (chain.folder / "questions.json").exists()
    steps = [
        json.loads(p.read_text("utf-8")) for p in sorted((out / "steps").iterdir())
    ]
    column = [s for s in steps if s["step"] == "column"]
    assert column and all(
        not s["ok"]
        and s["error"]["class"] == "stop"
        and s["error"]["code"] == code
        and "unsolved" in s["result"]
        for s in column
    )
    asked = [[q["id"] for q in s["result"].get("questions", [])] for s in column]
    assert asked == [[question] if question else []] * len(column)
    rounds = _jsonl(out / "rounds.jsonl")
    assert [r["action"] for r in rounds if r["part"] == "column"] == [
        "fixed",
        "reset_and_run",
        "raise_cap_once",
        "stop",
    ]
    result = json.loads((out / "loop_result.json").read_text(encoding="utf-8"))
    assert not result["solved"] and not (out / "built.hsc").exists()
    assert not (out / "start_pair.json").exists()


def test_the_fills_top_pressure_is_read_by_the_columns_slot():
    proposals = [
        SimpleNamespace(slot="Q1:bottom_pressure", value=265.0),
        SimpleNamespace(slot="Q1:top_pressure", value="250"),
    ]
    assert loop_stage.filled_top_pressure(proposals, "Q1") == 250.0
    assert loop_stage.filled_top_pressure(proposals, "Q2") is None
    assert loop_stage.filled_top_pressure([], "Q1") is None
