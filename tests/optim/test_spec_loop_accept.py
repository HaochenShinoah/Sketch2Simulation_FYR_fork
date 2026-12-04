"""Stand-in tests of ``spec_loop.loop`` and ``spec_loop.accept`` (stream B-S1, step 8).

A crop-like stand-in flowsheet on :class:`fake_spec_flowsheet.FakeSpecFlowsheet` (cooler,
flash, tee, compressor, flash, heater, product cooler, and one column): accepted in round
0; one seeded failure fixed in round 1; a failure that persists stops after round 3 with
``accepted: false``. The export goes through a test-only stub of A-S1's
``plain_base.write_plain_base`` and ``check_folder`` that follows BASE_FOLDER.md's
section 7.1 (A-S1's module reaches this branch at merge 1). Every number is made up.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest

from sketch2sim.optim.hysys.com_facts import load_registry
from sketch2sim.optim.metrics_engine import plan_from_manifest
from sketch2sim.optim.spec_loop import accept as acc
from sketch2sim.optim.spec_loop import loop as lp
from sketch2sim.optim.spec_loop import status as st
from sketch2sim.optim.spec_loop.proposals import Proposal
from sketch2sim.optim.spec_loop.values_agent import FillResult

from .fake_hysys import no_real_hysys  # noqa: F401 - the autouse guard
from .fake_spec_flowsheet import COLUMN, COMPONENTS, FakeSpecFlowsheet

UNITS = [
    # name, type, feeds, products, energy
    ("E-102", "coolerop", ["S9"], ["S9b"], "Q-E-102"),
    ("V-102", "flashtank", ["S9b"], ["S8v", "S8l"], None),
    ("TEE-1", "teeop", ["S8v"], ["S8", "S16"], None),
    ("C-101", "compressor", ["S8"], ["S5"], "Q-C-101"),
    ("V-103", "flashtank", ["S8l"], ["S17", "S18"], None),
    ("E-103", "heaterop", ["S18"], ["S10"], "Q-E-103"),
    ("E-105", "coolerop", ["S10"], ["S15"], "Q-E-105"),
]
X_FEED = [0.5, 0.3, 0.1, 0.1]


def _open(tmp_path):
    fake = FakeSpecFlowsheet()
    session = fake.session()
    session.start()
    case = tmp_path / "d0_completed.hsc"
    case.write_bytes(b"a stand-in case")
    session.open(case)
    fs = session.case.Flowsheet
    session.hold()
    for name, type_, feeds, products, energy in UNITS:
        for s in (*feeds, *products):
            if s not in fs.MaterialStreams.Names:
                fs.MaterialStreams.Add(s)
        unit = fs.Operations.Add(name, type_)
        if type_ == "flashtank":
            unit.Feeds.Add(fs.MaterialStreams.Item(feeds[0]))
            unit.VapourProduct = fs.MaterialStreams.Item(products[0])
            unit.LiquidProduct = fs.MaterialStreams.Item(products[1])
        elif type_ == "teeop":
            unit.FeedStream = fs.MaterialStreams.Item(feeds[0])
            for s in products:
                unit.Products.Add(fs.MaterialStreams.Item(s))
        else:
            unit.FeedStream = fs.MaterialStreams.Item(feeds[0])
            unit.ProductStream = fs.MaterialStreams.Item(products[0])
            if energy:
                unit.EnergyStream = fs.EnergyStreams.Add(energy)
    session.release()
    return fake, session, case


def _plan():
    units = [
        {"name": n, "type": t, "feeds": f, "products": p, "energy": e}
        for n, t, f, p, e in UNITS
    ]
    units.append({"name": COLUMN, "type": "distillation", "feeds": [], "products": []})
    return st.plan_from_units(units, feeds=["S9"], products=["S5", "S16", "S17", "S15"])


def P(kind, name, member, access, value, unit, source="llm", ref="c1", slot=""):
    return Proposal(
        kind, name, member, access, value, unit, source, ref, slot or f"{name}:{member}"
    )


FULL = [
    P(
        "material_stream",
        "S9",
        "Temperature.SetValue",
        "call",
        200.0,
        "C",
        "answer",
        "a1",
    ),
    P(
        "material_stream",
        "S9",
        "Pressure.SetValue",
        "call",
        2400.0,
        "kPa",
        "answer",
        "a2",
    ),
    P(
        "material_stream",
        "S9",
        "MolarFlow.SetValue",
        "call",
        100.0,
        "kgmole/h",
        "answer",
        "a3",
    ),
    P(
        "material_stream",
        "S9",
        "ComponentMolarFraction.SetValues",
        "call",
        X_FEED,
        "",
        "answer",
        "a4",
    ),
    P(
        "cooler",
        "E-102",
        "PressureDrop.SetValue",
        "call",
        41.0,
        "kPa",
        "DEFAULT",
        "HX-DP",
    ),
    P(
        "material_stream",
        "S9b",
        "Temperature.SetValue",
        "call",
        40.0,
        "C",
        "answer",
        "a5",
    ),
    P(
        "vessel",
        "V-102",
        "VesselPressureDrop.SetValue",
        "call",
        0.0,
        "kPa",
        "DEFAULT",
        "VESSEL-DP",
    ),
    P("tee", "TEE-1", "SplitsValue", "put", [0.9, 0.1], ""),
    P(
        "material_stream",
        "S5",
        "Pressure.SetValue",
        "call",
        2600.0,
        "kPa",
        "answer",
        "a6",
    ),
    P("vessel", "V-103", "VesselPressureDrop.SetValue", "call", 2000.0, "kPa"),
    P(
        "heater",
        "E-103",
        "PressureDrop.SetValue",
        "call",
        41.0,
        "kPa",
        "DEFAULT",
        "HX-DP",
    ),
    P(
        "material_stream",
        "S10",
        "Temperature.SetValue",
        "call",
        90.0,
        "C",
        "answer",
        "a7",
    ),
    P(
        "cooler",
        "E-105",
        "PressureDrop.SetValue",
        "call",
        41.0,
        "kPa",
        "DEFAULT",
        "HX-DP",
    ),
    P(
        "material_stream",
        "S15",
        "Temperature.SetValue",
        "call",
        38.0,
        "C",
        "answer",
        "a8",
    ),
]
COMPRESSOR_P = FULL[8]


class Filler:
    """The stand-in filler: a fixed fill, then scripted repairs."""

    def __init__(self, proposals, repairs=()):
        self.proposals, self.repairs, self.asked = list(proposals), list(repairs), []

    def fill(self, report):
        # the call id that its llm values name as their ref (26.5, item 6 (a))
        return FillResult(list(self.proposals), [], "llm", "c1")

    def choose_repair(self, report, round_, history):
        self.asked.append((round_, report.unknown_streams))
        return self.repairs[min(round_ - 1, len(self.repairs) - 1)]


def _loop(tmp_path, fake, session, case, filler, **kwargs):
    events = []
    result = lp.run_spec_loop(
        session,
        case_path=case,
        plan=_plan(),
        answers={},
        filler=filler,
        registry=load_registry(),
        out_dir=tmp_path / "loop",
        log=lambda e, r: events.append((e, r)),
        clock=fake.clock,
        sleep=fake.clock.sleep,
        **kwargs,
    )
    return result, events


def test_a_crop_like_flowsheet_is_accepted_in_round_0(tmp_path):
    fake, session, case = _open(tmp_path)
    result, events = _loop(tmp_path, fake, session, case, Filler(FULL))
    assert result.accepted and result.rounds == 0 and result.stop_reason is None
    rounds = [
        json.loads(x)
        for x in (tmp_path / "loop" / "rounds.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    assert len(rounds) == 1 and rounds[0]["report"]["solved"]
    written = (
        (tmp_path / "loop" / "proposals.jsonl").read_text(encoding="utf-8").splitlines()
    )
    assert len(written) == len(FULL)
    assert ("column_run", {"column": COLUMN}) in events


def test_one_seeded_failure_is_fixed_in_round_1(tmp_path):
    fake, session, case = _open(tmp_path)
    seeded = [p for p in FULL if p is not COMPRESSOR_P]
    filler = Filler(
        seeded,
        [
            lp.RepairAction(
                "change_one_value", (COMPRESSOR_P,), reason="the compressor's outlet"
            )
        ],
    )
    result, _ = _loop(tmp_path, fake, session, case, filler)
    assert result.accepted and result.rounds == 1
    assert filler.asked == [(1, ["S5"])]


def test_a_failure_that_persists_stops_after_round_3(tmp_path):
    fake, session, case = _open(tmp_path)
    seeded = [p for p in FULL if p is not COMPRESSOR_P]
    useless = lp.RepairAction(
        "change_one_value",
        (
            P(
                "material_stream",
                "S9b",
                "Temperature.SetValue",
                "call",
                41.0,
                "C",
                "repair",
                "r1",
            ),
        ),
    )
    result, _ = _loop(tmp_path, fake, session, case, Filler(seeded, [useless]))
    assert not result.accepted and result.rounds == 3
    assert result.stop_reason == "unsolved after 3 repair rounds"
    assert result.unsolved.unknown_streams == ["S5"]
    assert (
        len(
            (tmp_path / "loop" / "rounds.jsonl")
            .read_text(encoding="utf-8")
            .splitlines()
        )
        == 4
    )


def test_the_repair_menu_is_closed_and_the_cap_raised_once(tmp_path):
    with pytest.raises(ValueError):
        lp.RepairAction("rewire_the_flowsheet")
    fake, session, case = _open(tmp_path)
    seeded = [p for p in FULL if p is not COMPRESSOR_P]
    filler = Filler(
        seeded, [lp.RepairAction("raise_cap_once"), lp.RepairAction("raise_cap_once")]
    )
    result, events = _loop(tmp_path, fake, session, case, filler)
    assert (
        not result.accepted and result.stop_reason == "the cap was raised once already"
    )
    assert (
        fake.column["cap"] == 10000 and [e for e, _ in events].count("column_cap") == 1
    )


def test_a_stop_ends_the_loop_and_a_pair_switch_writes_is_active(tmp_path):
    fake, session, case = _open(tmp_path)
    seeded = [p for p in FULL if p is not COMPRESSOR_P]
    names = {
        "reflux_ratio": "Reflux Ratio",
        "distillate_rate": "Distillate Rate",
        "purity": "Comp Fraction",
        "recovery": "Comp Recovery",
    }
    filler = Filler(
        seeded,
        [
            lp.RepairAction(
                "switch_spec_pair", pair=("reflux_ratio", "distillate_rate")
            ),
            lp.RepairAction("stop", reason="no menu item fits"),
        ],
    )
    result, _ = _loop(
        tmp_path,
        fake,
        session,
        case,
        filler,
        spec_names=names,
        keep_specs=("Condenser Temperature",),
    )
    assert (
        result.stop_reason == "repair: stop (no menu item fits)" and result.rounds == 2
    )
    active = sorted(n for n, s in fake.specs.items() if s["active"])
    assert active == ["Condenser Temperature", "Distillate Rate", "Reflux Ratio"]


def _gate_ok(**kwargs):
    Path(kwargs["path"]).write_text(json.dumps({"status": "ok"}), encoding="utf-8")
    return {"status": "ok", "failure_label": None}


def _accept(tmp_path, fake, session, proposals, kept=()):
    inputs = SimpleNamespace(component_order=list(COMPONENTS))
    product = {"stream": "S15", "component": "Benzene", "purity": 0.05}
    (tmp_path / "loop").mkdir(exist_ok=True)
    return acc.accept(
        session,
        plan=_plan(),
        gate_inputs=inputs,
        product=product,
        proposals=proposals,
        kept_ids=set(kept),
        out_dir=tmp_path / "loop",
        run_gate=_gate_ok,
    )


def test_the_four_rules_accept_the_solved_case(tmp_path):
    fake, session, case = _open(tmp_path)
    result, _ = _loop(tmp_path, fake, session, case, Filler(FULL))
    verdict = _accept(tmp_path, fake, session, result.proposals)
    assert verdict.accepted, verdict.record()
    assert [v.rule for v in verdict.verdicts] == [
        "gate_stage_1",
        "purity",
        "save_reopen",
        "sources",
    ]
    assert (
        verdict.accepted_case == tmp_path / "loop" / "accepted.hsc"
        and verdict.accepted_case.is_file()
    )


def test_a_value_citing_a_dropped_class_is_refused(tmp_path):
    fake, session, case = _open(tmp_path)
    result, _ = _loop(tmp_path, fake, session, case, Filler(FULL))
    cited = [
        *result.proposals,
        P(
            "material_stream",
            "S10",
            "Temperature.SetValue",
            "call",
            90.0,
            "C",
            "drawing",
            "d07",
        ),
    ]
    verdict = _accept(tmp_path, fake, session, cited, kept=("d01",))
    sources = next(v for v in verdict.verdicts if v.rule == "sources")
    assert not sources.passed and "d07" in sources.detail["refused"][0]
    assert not verdict.accepted


def test_a_purity_below_the_target_fails(tmp_path):
    fake, session, case = _open(tmp_path)
    result, _ = _loop(tmp_path, fake, session, case, Filler(FULL))
    inputs = SimpleNamespace(component_order=list(COMPONENTS))
    verdict = acc.accept(
        session,
        plan=_plan(),
        gate_inputs=inputs,
        product={"stream": "S15", "component": "Benzene", "purity": 0.5},
        proposals=result.proposals,
        kept_ids=set(),
        out_dir=tmp_path / "loop",
        run_gate=_gate_ok,
    )
    assert [v.passed for v in verdict.verdicts][:3] == [True, False, False]


def test_molecular_weights_carry_their_source_or_stop():
    weights, sources = acc.molecular_weights_for(
        ["A", "B"],
        read=lambda c: {"A": 10.0}.get(c),
        read_source="probe 20 part (e)",
        table={"B": 20.0},
        table_source="case_basis table",
    )
    assert weights == {"A": 10.0, "B": 20.0}
    assert sources == {
        "A": "HYSYS read (probe 20 part (e))",
        "B": "DEFAULT: case_basis table",
    }
    with pytest.raises(acc.MissingMolecularWeight):
        acc.molecular_weights_for(["A", "C"], read=lambda c: None, table={"A": 1.0})


# -- the export through a stub of A-S1's plain_base (BASE_FOLDER.md, section 7.1) ------------

FILES = {
    "gate_inputs": "gate_inputs.json",
    "lookup": "lookup.json",
    "physical": "physical.json",
    "manifest": "spec_manifest.json",
    "d0_record": "d0_record.json",
    "gate_record": "gate_record.json",
}


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class StubPlainBase:
    """``write_plain_base`` and ``check_folder`` as section 7.1 gives them (test only)."""

    @staticmethod
    def write_plain_base(
        dest,
        *,
        base_hsc,
        gate_inputs,
        lookup,
        physical,
        manifest,
        d0_record,
        gate_record,
        case_name,
        kind,
        producer,
        image,
        product,
        notes=(),
        base_reads=None,
        base_sha256=None,
        fork_root=None,
    ):
        dest = Path(dest)
        assert not dest.exists()
        dest.mkdir(parents=True)
        shutil.copyfile(base_hsc, dest / "base.hsc")
        # as A-S1's writer: manifest, d0_record and gate_record may be paths
        manifest, d0_record, gate_record = (
            json.loads(Path(v).read_text(encoding="utf-8"))
            if isinstance(v, (str, Path))
            else v
            for v in (manifest, d0_record, gate_record)
        )
        data = {
            "gate_inputs": gate_inputs,
            "lookup": lookup,
            "physical": physical,
            "manifest": manifest,
            "d0_record": d0_record,
            "gate_record": gate_record,
        }
        for key, value in data.items():
            (dest / FILES[key]).write_text(
                json.dumps(value, indent=1, default=str), encoding="utf-8"
            )
        optional = {}
        if base_reads is not None:
            (dest / "base_reads.json").write_text(
                json.dumps(base_reads), encoding="utf-8"
            )
            optional = {"base_reads": "base_reads.json"}
        index = {
            "format": "s2s-plain-base-1",
            "case_name": case_name,
            "kind": kind,
            "producer": dict(producer),
            "image": {"path": str(image), "sha256": _sha(Path(image))},
            "base": {
                "file": "base.hsc",
                "sha256": _sha(dest / "base.hsc"),
                "size": (dest / "base.hsc").stat().st_size,
            },
            "manifest_sha256": "filled by the real writer",
            "gate_status": gate_record.get("status"),
            "product": dict(product),
            "files": dict(FILES),
            "sha256": {
                name: _sha(dest / name)
                for name in [*FILES.values(), *optional.values()]
            },
            "optional": optional,
            "notes": list(notes),
        }
        (dest / "plain_base.json").write_text(
            json.dumps(index, indent=1), encoding="utf-8"
        )
        StubPlainBase.check_folder(dest)
        return dest

    @staticmethod
    def check_folder(path):
        path = Path(path)
        index = json.loads((path / "plain_base.json").read_text(encoding="utf-8"))
        assert index["format"] == "s2s-plain-base-1" and index["gate_status"] == "ok"
        assert index["producer"]["stage"] == "spec_loop"
        allowed = {
            "plain_base.json",
            "base.hsc",
            *FILES.values(),
            *index["optional"].values(),
        }
        assert {p.name for p in path.iterdir()} == allowed
        for name, digest in index["sha256"].items():
            assert _sha(path / name) == digest, name
        lookup = json.loads((path / "lookup.json").read_text(encoding="utf-8"))
        assert set(lookup["names"]) == {
            "stream",
            "energy_stream",
            "column_energy_stream",
            "column_flowsheet",
            "recycle",
            "operation",
        }
        physical = json.loads((path / "physical.json").read_text(encoding="utf-8"))
        assert set(physical) == {
            "search_settings",
            "reporting_settings",
            "beds",
            "reference_flows_kgmole_h",
            "feed_materials",
            "credited_stream_ids",
            "sources",
        }
        keys = lambda rows: {tuple(r[:3]) for r in rows}  # noqa: E731
        assert keys(physical["search_settings"]) == keys(physical["reporting_settings"])
        return index


def test_the_export_writes_a_plain_base_folder_the_launcher_can_read(tmp_path):
    fake, session, case = _open(tmp_path)
    result, _ = _loop(tmp_path, fake, session, case, Filler(FULL))
    verdict = _accept(tmp_path, fake, session, result.proposals)
    plan = _plan()
    weights, sources = acc.molecular_weights_for(
        list(COMPONENTS),
        table={c: 10.0 * (i + 1) for i, c in enumerate(COMPONENTS)},
        table_source="a made-up table",
    )
    units = {
        "E-102": {
            "type": "coolerop",
            "energy_stream": {"hysys_name": "Q-E-102", "utility": "Cooling Water"},
        },
        "C-101": {
            "type": "compressor",
            "energy_stream": {"hysys_name": "Q-C-101", "utility": "Electricity"},
            "specs": {"efficiency": {"value": 75.0, "unit": "%"}},
        },
        "T-101": {
            "type": "distillation",
            "energy_streams": {
                "condenser": {"hysys_name": "Q-Condenser", "utility": "Cooling Water"},
                "reboiler": {"hysys_name": "Q-Reboiler", "utility": "LP Steam"},
            },
            "stages": {"value": 25},
        },
    }
    streams = {
        "S9": {
            "hysys_name": "S9",
            "molar_flow": {"value": 100.0, "unit": "kgmole/h"},
            "composition": dict(zip(COMPONENTS, X_FEED)),
        },
        "S15": {"hysys_name": "S15"},
    }
    manifest = acc.manifest_for(units=units, streams=streams)
    engine_plan = plan_from_manifest(
        manifest,
        product="S15",
        components=list(COMPONENTS),
        molecular_weights=weights,
        feeds={"S9": "feed_9"},
        credited_streams=[],
    )
    assert engine_plan.columns == {
        "T-101": (25, True)
    } and engine_plan.compressor_efficiency == {"C-101": 0.75}
    physical = acc.physical_for(
        plan,
        feed_materials={"S9": "feed_9"},
        caps=(1000, 10000),
        sources={
            "molecular_weights": "; ".join(f"{k}: {v}" for k, v in sources.items())
        },
    )
    lookup = acc.lookup_for(
        plan,
        energy_streams=["Q-E-102", "Q-C-101"],
        column_energy_streams=["Q-Condenser", "Q-Reboiler"],
    )
    image = tmp_path / "drawing.png"
    image.write_bytes(b"a drawing")
    gate_inputs = {
        "feeds": ["S9"],
        "products": ["S15"],
        "component_order": list(COMPONENTS),
        "molecular_weights": weights,
    }
    folder = acc.export_base(
        tmp_path / "run",
        plain_base=StubPlainBase,
        base_hsc=verdict.accepted_case,
        gate_inputs=gate_inputs,
        lookup=lookup,
        physical=physical,
        manifest=manifest,
        d0_record={"run_name": "stand-in"},
        gate_record=verdict.gate_record,
        case_name="stand-in",
        kind="development",
        image=image,
        product={"stream_id": "S15", "stream": "S15", "component": "Benzene"},
        producer={"stage": "spec_loop", "run_id": "r1", "code_commit": "0" * 40},
        base_reads={
            acc.base_reads_key(
                "column_spec", f"{COLUMN}/Reflux Ratio", "GoalValue", "-"
            ): 2.0
        },
    )
    index = StubPlainBase.check_folder(folder)
    assert folder == tmp_path / "run" / "base"
    stored = json.loads((folder / "physical.json").read_text(encoding="utf-8"))
    assert stored["credited_stream_ids"] == [] and stored["feed_materials"] == {
        "S9": "feed_9"
    }
    assert "DEFAULT: a made-up table" in stored["sources"]["molecular_weights"]
    assert index["optional"] == {"base_reads": "base_reads.json"}
    assert lookup["column"] == COLUMN
    with pytest.raises(ValueError):
        acc.export_base(
            tmp_path / "other",
            plain_base=StubPlainBase,
            base_hsc=verdict.accepted_case,
            gate_inputs=gate_inputs,
            lookup=lookup,
            physical=physical,
            manifest=manifest,
            d0_record={},
            gate_record={},
            case_name="x",
            kind="development",
            image=image,
            product={},
            producer={"stage": "d1"},
        )
