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
