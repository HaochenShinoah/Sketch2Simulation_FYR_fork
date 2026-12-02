"""The bench exporter of D1 folders (``plain_base_bench``; moved out of ``plain_base.py``
by brief A-S1 (intake), task 3, point 5), on a synthetic D1-shaped folder over the suite's
stand-in D0 record and manifest. No HYSYS.
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from types import SimpleNamespace

import pytest

from sketch2sim.optim import plain_base as pb
from sketch2sim.optim import plain_base_bench as bench
from sketch2sim.optim import spec_manifest, specification, specification_exec
from sketch2sim.optim.settings import TEMPLATE_PATH

from . import a_s1_helpers as h
from . import fake_hysys as fake
from . import standin_completed_case as st
from .fake_hysys import no_real_hysys  # noqa: F401  (the autouse guard)


# == the D1 exporter (step 2) ================================================================

REGISTRY_FILE = Path(pb.__file__).parent / "hysys" / "hysys_com_facts.json"
FEEDS = {"S1": "toluene", "S3": "hydrogen"}


def made_up_writes(sensitivity=2.0, iterations=50.0):
    """SYNTHETIC recycle writes (made-up values), in the D1 record's form."""

    def write(member, value):
        return {"member": member, "value": value, "read_back": value, "ok": True}

    return [
        write("FlowSensitivityValue", sensitivity),
        write("TempSensitivityValue", sensitivity),
        write("MaximumIterationsValue", iterations),
        write("IsIgnored", False),
    ]


def one_write(member, value):
    return {"writes": [{"member": member, "value": value, "read_back": value, "ok": True}]}


def d1_folder(tmp_path, *, voids=None, gate_recycles=("RCY-1", "RCY-2")):
    """A SYNTHETIC D1-shaped folder pair over the test suite's stand-in D0 record and
    manifest (tests/optim/standin_completed_case.py), with made-up writes."""
    d0 = tmp_path / "d0"
    d0.mkdir()
    case = st.write_case(d0)
    (d0 / "d0_record.json").write_text(json.dumps(st.d0_record(case)), encoding="utf-8")
    d1 = tmp_path / "d1"
    d1.mkdir()
    (d1 / "base.hsc").write_bytes(b"SYNTHETIC D1 base bytes")
    (d1 / "spec_manifest.json").write_text(
        json.dumps(st.whole(st.filled_rest())), encoding="utf-8"
    )
    record = {
        "run_id": "d1-standin",
        "run_name": "m1_cs4",
        "inputs": {},
        "objects": {
            "the fluid package": {"writes": [], "reads": {}},
            "RCY-1": {"writes": made_up_writes()},
            "RCY-2": {"writes": made_up_writes(3.0, 40.0)},
            fake.COLUMN: one_write("TopStagePressure", 111.0),
            "R-101 Bed 1": one_write("TubeLengthValue", 1.5),
            "R-101 Bed 2": one_write("TubeLengthValue", 2.5),
            "Heated Feed": one_write("Temperature", 123.0),
        },
    }
    (d1 / "d1_record.json").write_text(json.dumps(record), encoding="utf-8")
    gate_record = {
        "status": "ok",
        "failure_label": None,
        "hidden": {
            "columns": {fake.COLUMN: True},
            "recycles": {r: "Converged" for r in gate_recycles},
        },
    }
    (d1 / "gate_record.json").write_text(json.dumps(gate_record), encoding="utf-8")
    voids = voids or {"R-101 Bed 1": 1.0, "R-101 Bed 2": 1.0}
    (d1 / "match_report.json").write_text(
        json.dumps({"void_fractions": voids}), encoding="utf-8"
    )
    image = tmp_path / "images" / "drawing.png"
    image.parent.mkdir()
    image.write_bytes(b"SYNTHETIC drawing")
    return d1, d0, image


def export(tmp_path, d1, d0, image, dest="exported", **changes):
    arguments = dict(
        image=image,
        product_stream_id="S15",
        product_component="Benzene",
        feeds=FEEDS,
        credited=None,
        design_basis=st.BASIS_FILE,
        registry=REGISTRY_FILE,
        workbook=TEMPLATE_PATH,
        case_name="standin_cs4",
        fork_root=tmp_path,
    )
    arguments.update(changes)
    return bench.export_from_d1(d1, d0, tmp_path / dest, **arguments)


def expected_inputs(d1, d0):
    """The plan-free GateInputs of the same stand-in records (what D1's plan uses)."""
    spec = spec_manifest.parse_manifest(h.read(d1, "spec_manifest.json"))
    d0_record = specification.read_d0_record(h.read(d0, "d0_record.json"))
    return specification.gate_inputs(spec, d0_record, product=("S15", "Benzene"))


def hashes(folder):
    return {p.name: pb.sha256_file(p) for p in sorted(Path(folder).iterdir())}


def molar_flows(manifest, role):
    return [
        s
        for s in manifest["streams"].values()
        if (s.get("molar_flow") or {}).get("role") == role
    ]


class TestExportFromD1:
    def test_the_export_through_plan_d1(self, tmp_path):
        d1, d0, image = d1_folder(tmp_path)
        before = hashes(d1), hashes(d0)
        base = pb.check_folder(export(tmp_path, d1, d0, image))
        assert (hashes(d1), hashes(d0)) == before  # the D1 folder is only read
        assert base.gate_inputs == expected_inputs(d1, d0)
        assert (
            '"plan_source": "plan_d1" (run3_acceptance, partial_held_stoichiometry, '
            "conditioned_cs4)"
        ) in base.notes
        assert base.case_name == "standin_cs4" and base.producer["stage"] == "d1"
        assert base.producer["run_id"] == "d1-standin"
        assert base.product == {
            "stream_id": "S15",
            "stream": base.gate_inputs.product.stream,
            "component": "Benzene",
        }
        for name in ("spec_manifest.json", "gate_record.json"):  # byte for byte
            assert (base.folder / name).read_bytes() == (d1 / name).read_bytes()
        assert (base.folder / "d0_record.json").read_bytes() == (
            d0 / "d0_record.json"
        ).read_bytes()
        assert base.base_path.read_bytes() == (d1 / "base.hsc").read_bytes()

    def test_the_physical_inputs(self, tmp_path):
        d1, d0, image = d1_folder(tmp_path)
        base = pb.check_folder(export(tmp_path, d1, d0, image))
        search = base.search_settings()
        cap = ("column_flowsheet", fake.COLUMN, "MaximumIterations")
        assert search[("recycle", "RCY-1", "FlowSensitivityValue")] == 2.0
        assert search[("recycle", "RCY-2", "MaximumIterationsValue")] == 40.0
        assert search[cap] == bench.SEARCH_COLUMN_CAP
        assert base.reporting_settings()[cap] == bench.REPORTING_COLUMN_CAP
        assert set(search) == set(base.reporting_settings())
        assert not any(key[2] == "IsIgnored" for key in search)
        manifest = h.read(d1, "spec_manifest.json")
        diameters = {
            b["hysys_name"]: b["specs"]["diameter"]["value"]
            for b in manifest["units"]["R-101"]["beds"]
        }
        assert {b.hysys_name: b.area_m2 for b in base.beds} == {
            n: pytest.approx(math.pi / 4.0 * d**2) for n, d in diameters.items()
        }
        assert all(b.void_fraction == 1.0 for b in base.beds)
        [fixed] = molar_flows(manifest, "fixed")
        assert base.physical["reference_flows_kgmole_h"] == {
            s["molar_flow"]["variable_id"]: fixed["molar_flow"]["value"]
            for s in molar_flows(manifest, "tunable")
        }
        assert base.feed_materials == FEEDS and base.credited_stream_ids is None
        sources = base.sources
        assert sources["search_settings.column_cap"].startswith(bench.DEFAULT_PREFIX)
        assert sources["beds.R-101 Bed 1.tubes"].startswith(bench.DEFAULT_PREFIX)
        assert base.lookup_plan().column == fake.COLUMN

    def test_a_refusing_plan_falls_back(self, tmp_path):
        d1, d0, image = d1_folder(tmp_path)

        def refusing(*args, **kwargs):
            raise specification.SpecificationError(["a synthetic refusal"])

        base = pb.check_folder(export(tmp_path, d1, d0, image, planner=refusing))
        assert '"plan_source": "fallback"' in base.notes
        assert "plan_d1 refused: a synthetic refusal" in base.notes
        assert base.gate_inputs == expected_inputs(d1, d0)
        through_plan = pb.check_folder(export(tmp_path, d1, d0, image, dest="second"))
        assert base.lookup_plan() == through_plan.lookup_plan()
        assert base.beds == through_plan.beds

    def test_a_record_that_disagrees_writes_nothing(self, tmp_path):
        d1, d0, image = d1_folder(tmp_path, gate_recycles=("RCY-1",))
        with pytest.raises(pb.PlainBaseError, match="stop and ask Haochen"):
            export(tmp_path, d1, d0, image)
        assert not (tmp_path / "exported").exists()

    def test_a_differing_void_fraction_is_noted(self, tmp_path):
        voids = {"R-101 Bed 1": 0.5, "R-101 Bed 2": 0.5}
        d1, d0, image = d1_folder(tmp_path, voids=voids)
        base = pb.check_folder(export(tmp_path, d1, d0, image))
        assert [b.void_fraction for b in base.beds] == [0.5, 0.5]
        assert any("differs from the manifest" in n for n in base.notes)

    def test_feeds_must_be_the_manifest_fresh_feeds(self, tmp_path):
        d1, d0, image = d1_folder(tmp_path)
        with pytest.raises(pb.PlainBaseError, match="fresh feeds"):
            export(tmp_path, d1, d0, image, feeds={"S1": "toluene"})

    def test_the_cli(self, tmp_path, capsys):
        d1, d0, image = d1_folder(tmp_path)
        argv = ["export-d1", "--d1", str(d1), "--d0", str(d0)]
        argv += ["--dest", str(tmp_path / "cli"), "--image", str(image)]
        argv += ["--product-stream", "S15", "--product-component", "Benzene"]
        argv += ["--feed", "S1=toluene", "--feed", "S3=hydrogen"]
        argv += ["--design-basis", str(st.BASIS_FILE), "--registry", str(REGISTRY_FILE)]
        argv += ["--workbook", str(TEMPLATE_PATH), "--fork-root", str(tmp_path)]
        assert bench.main(argv) == 0
        line = json.loads(capsys.readouterr().out)
        assert line["plain_base_sha256"] == pb.check_folder(tmp_path / "cli").index_sha256
        assert bench.main(argv) == 7  # the folder exists: never rewritten
        assert "never rewritten" in capsys.readouterr().err


# == the base reads of a bench base (brief A-S1, intake, task 3a; B-S2's request) ==============

MADE_UP_D0 = {
    "structure_operations": {
        "HX-1": {"type": "heaterop", "feeds": ["a"], "products": ["hot"]},
        "CL-1": {"type": "coolerop", "feeds": ["b"], "products": ["cold"]},
        "P-1": {"type": "pumpop", "feeds": ["c"], "products": ["pumped"]},
        "K-1": {"type": "compressor", "feeds": ["d"], "products": ["squeezed"]},
        "TEE-1": {"type": "teeop", "feeds": ["e"], "products": ["e1", "e2"]},
        "TEE-3": {"type": "teeop", "feeds": ["f"], "products": ["f1", "f2", "f3"]},
        "HX-R": {"type": "heaterop", "feeds": ["g"], "products": ["to loop"]},
        "RCY-X": {"type": "recycle", "feeds": ["to loop"], "products": ["from loop"]},
        "HX-2": {"type": "heaterop", "feeds": ["h"], "products": ["i1", "i2"]},
    },
    "columns": {"C-1": {"hysys_name": "COL-1", "tray_section": "Section"}},
    "handle_table": {
        "units": {
            "C-1": {
                "hysys_name": "COL-1",
                "specs": [
                    {"name": "Top Purity", "type": "clmcompfracspec"},
                    {"name": "Top Recovery", "type": "clmcomprecoveryspec"},
                    {"name": "Reflux", "type": "clmrefluxspec"},
                ],
            }
        }
    },
}
MADE_UP_KEYS = [
    "stream|cold|Temperature|C",
    "stream|hot|Temperature|C",
    "stream|squeezed|Pressure|kPa",
    "stream|pumped|Pressure|kPa",
    "operation|TEE-1|SplitsValue[0]|-",
    "tray_section|COL-1/Section|TopStagePressure|kPa",
    "column_spec|COL-1/Top Recovery|GoalValue|-",
    "column_spec|COL-1/Reflux|GoalValue|-",
]


def read_back(member, value, unit=None, **extra):
    return {"member": member, "value": value, "unit": unit, "read_back": value, "ok": True, **extra}


def made_up_d1(**changes):
    objects = {
        "hot": {"writes": [read_back("Temperature", 90.0, "C"), read_back("Temperature", 95.0, "C")]},
        "cold": {"writes": [read_back("Temperature", 30.0, "C")]},
        "pumped": {"writes": [read_back("Pressure", 500.0, "kPa")]},
        "squeezed": {"writes": [read_back("Pressure", 800.0, "kPa")]},
        "TEE-1": {"writes": [read_back("SplitsValue", [0.25, 0.75], products=["e1", "e2"])]},
        "COL-1": {
            "writes": [
                read_back("TopStagePressure", 140.0, "kPa"),
                {"member": "Top Recovery.goal", "value": 0.9, "read_back": "after the column's first run"},
                read_back("Top Recovery.goal (read back)", 0.9),
                read_back("Reflux.goal (read back)", 1.5),
            ]
        },
        "BED-1": {"writes": [read_back("TubeLengthValue", 2.0, volume=8.0, tubes=1.0)]},
    }
    objects.update(changes)
    return {"objects": objects}


class TestBaseReads:
    def test_the_keys_follow_b_s2s_rules(self):
        # one product each; a tee of two; not a Recycle's stream; specs by "recovery" or "reflux"
        assert sorted(bench.base_read_keys(MADE_UP_D0)) == sorted(MADE_UP_KEYS)

    def test_each_value_is_d1s_last_read_back_in_the_keys_unit(self):
        values, volumes, sources, missing = bench.base_reads_from_d1(MADE_UP_KEYS, made_up_d1(), ["BED-1"])
        assert missing == []
        assert values["stream|hot|Temperature|C"] == 95.0  # the last write
        assert values["operation|TEE-1|SplitsValue[0]|-"] == 0.25
        assert values["tray_section|COL-1/Section|TopStagePressure|kPa"] == 140.0
        assert values["column_spec|COL-1/Top Recovery|GoalValue|-"] == 0.9
        assert volumes == {"BED-1": 8.0}
        assert sources["stream|hot|Temperature|C"] == "d1_record.json objects['hot'].writes[1] (Temperature): read_back"
        assert "beds.BED-1.volume_m3" in sources

    @pytest.mark.parametrize(
        ("change", "lost"),
        [
            ({"hot": {"writes": [read_back("Temperature", 95.0, "K")]}}, "stream|hot|Temperature|C"),
            ({"cold": {"writes": [{**read_back("Temperature", 30.0, "C"), "ok": False}]}}, "stream|cold|Temperature|C"),
            ({"COL-1": {"writes": [read_back("TopStagePressure", 140.0, "kPa")]}}, "column_spec|COL-1/Top Recovery|GoalValue|-"),
            ({"BED-1": {"writes": [read_back("TubeLengthValue", 2.0)]}}, "bed BED-1"),
        ],
    )
    def test_a_value_the_record_does_not_hold_is_missing(self, change, lost):
        _, _, _, missing = bench.base_reads_from_d1(MADE_UP_KEYS, made_up_d1(**change), ["BED-1"])
        assert lost in missing

    def _with_reads(self, d1):
        """The synthetic D1 record with a read-back for every key of the stand-in's D0 record."""
        record = json.loads((d1 / "d1_record.json").read_text(encoding="utf-8"))
        add = {
            "C-101A/B outlet to tee": [read_back("Pressure", 1000.0, "kPa")],
            "Preheated Feed": [read_back("Temperature", 100.0, "C")],
            "Cooled Reactor Effluent": [read_back("Temperature", 40.0, "C")],
            "Column Feed": [read_back("Temperature", 80.0, "C")],
            "Benzene": [read_back("Temperature", 35.0, "C")],
            "Heated Feed": [read_back("Temperature", 123.0, "C")],
            "Toluene Feed": [read_back("Pressure", 900.0, "kPa")],
            "Tee from C-101AB": [read_back("SplitsValue", [0.9, 0.1])],
            "Tee from V-102 (overhead)": [read_back("SplitsValue", [0.7, 0.3])],
            fake.COLUMN: [read_back("TopStagePressure", 111.0, "kPa"), read_back("Benzene Recovery.goal (read back)", 0.98)],
            "R-101 Bed 1": [read_back("TubeLengthValue", 1.5, volume=6.0, tubes=1.0)],
            "R-101 Bed 2": [read_back("TubeLengthValue", 2.5, volume=10.0, tubes=1.0)],
        }
        for name, writes in add.items():
            record["objects"].setdefault(name, {"reads": {}, "writes": []}).setdefault("writes", []).extend(writes)
        (d1 / "d1_record.json").write_text(json.dumps(record), encoding="utf-8")

    def test_the_export_writes_base_reads_and_the_beds_volumes(self, tmp_path):
        d1, d0, image = d1_folder(tmp_path)
        self._with_reads(d1)
        base = pb.check_folder(export(tmp_path, d1, d0, image, with_base_reads=True))
        reads = base.base_reads
        assert len(reads) == 11 and reads["operation|Tee from V-102 (overhead)|SplitsValue[0]|-"] == 0.7
        assert reads[f"column_spec|{fake.COLUMN}/Benzene Recovery|GoalValue|-"] == 0.98
        assert {b.hysys_name: b.volume_m3 for b in base.beds} == {"R-101 Bed 1": 6.0, "R-101 Bed 2": 10.0}
        physical = json.loads((base.folder / "physical.json").read_text(encoding="utf-8"))
        assert physical["sources"]["base_reads.stream|Heated Feed|Temperature|C"].startswith("d1_record.json")
        assert any(n.startswith("base_reads.json: 11 keys") for n in base.notes)

    def test_the_export_refuses_a_key_without_a_read_back(self, tmp_path):
        d1, d0, image = d1_folder(tmp_path)  # its Heated Feed write has no unit
        with pytest.raises(pb.PlainBaseError) as caught:
            export(tmp_path, d1, d0, image, with_base_reads=True)
        text = "; ".join(caught.value.problems)
        assert "no read-back for stream|Heated Feed|Temperature|C" in text and "a HYSYS read" in text
        assert not (tmp_path / "exported").exists()
