"""The plain base folder (sprint brief A-S1, step 1; section 7.1): write one from the fake
backend's synthetic inputs, read it back, and refuse every broken form.

No HYSYS: the folder's ``base.hsc`` is a few synthetic bytes, never opened.
"""

from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path
from types import SimpleNamespace

import pytest

from sketch2sim.optim import plain_base as pb
from sketch2sim.optim import spec_manifest, specification, specification_exec
from sketch2sim.optim.settings import TEMPLATE_PATH

from . import a_s1_helpers as h
from . import fake_hysys as fake
from . import standin_completed_case as st
from .fake_hysys import no_real_hysys  # noqa: F401  (the autouse guard)


def refused(folder, *words):
    with pytest.raises(pb.PlainBaseError) as caught:
        pb.check_folder(folder)
    text = str(caught.value)
    for word in words:
        assert word in text, text
    return caught.value


class TestRoundTrip:
    def test_written_folder_reads_back(self, tmp_path):
        folder = h.write_base(tmp_path)
        base = pb.check_folder(folder)
        assert sorted(p.name for p in folder.iterdir()) == sorted(
            [pb.INDEX, pb.BASE_FILE, *pb.FILES.values()]
        )
        assert base.gate_inputs == h.GATE_INPUTS
        assert base.case_name == "standin" and base.kind == "development"
        assert base.product == h.PRODUCT
        assert base.manifest_sha256 == h.manifest_json()["manifest_sha256"]
        assert base.base_path.read_bytes() == (
            tmp_path / "standin_base_sources" / "base.hsc"
        ).read_bytes()
        assert base.base_sha256 == pb.sha256_file(base.base_path)
        assert base.index_sha256 == hashlib.sha256(
            (folder / pb.INDEX).read_bytes()
        ).hexdigest()
        assert base.feed_materials == h.FEED_MATERIALS
        assert base.credited_stream_ids is None
        assert base.base_reads is None
        index = base.index
        assert index["format"] == pb.FORMAT and index["gate_status"] == "ok"
        assert index["image"]["path"] == "standin_base_sources/drawing.png"
        assert index["optional"] == {}

    def test_settings_sets_beds_and_flows(self, tmp_path):
        base = pb.check_folder(h.write_base(tmp_path))
        assert base.search_settings() == {
            ("column_flowsheet", fake.COLUMN, "MaximumIterations"): 1000,
            ("recycle", "RCY-1", "FlowSensitivityValue"): 1.0,
            ("recycle", "RCY-1", "TempSensitivityValue"): 1.0,
        }
        assert set(base.reporting_settings()) == set(base.search_settings())
        assert base.reporting_settings()[
            ("column_flowsheet", fake.COLUMN, "MaximumIterations")
        ] == 10000
        variables = h.variables()
        # mapped onto the variable ids by the handle's name (section 7.1)
        assert base.bed_areas_m2(variables) == {
            "R101_V1": h.AREAS["R-101 Bed 1"],
            "R101_V2": h.AREAS["R-101 Bed 2"],
        }
        assert base.bed_void_fractions(variables) == {"R101_V1": 1.0, "R101_V2": 1.0}
        assert base.reference_flows_kgmole_h(variables) == {
            "H2_to_tol_fresh": fake.TOLUENE_FEED_KGMOLE_H
        }
        assert [b.outlet for b in base.beds] == list(h.BEDS.values())

    def test_accessors_return_copies(self, tmp_path):
        base = pb.check_folder(h.write_base(tmp_path))
        base.physical["beds"].clear()
        base.manifest["units"].clear()
        base.index["notes"].append("x")
        assert len(base.physical["beds"]) == 2 and base.manifest["units"]
        assert base.notes == ("a test folder over the fake's synthetic flowsheet",)

    def test_lookup_plan_serves_case_lookup(self, tmp_path):
        """The plan has exactly what case_lookup reads with no log."""
        base = pb.check_folder(h.write_base(tmp_path))
        plan = base.lookup_plan()
        assert plan.column == fake.COLUMN
        assert plan.lookup_names["stream"] == frozenset(fake.STREAMS)
        opened = []

        def item(kind):
            return SimpleNamespace(Item=lambda name: opened.append((kind, name)) or name)

        column = SimpleNamespace(
            ColumnFlowsheet=SimpleNamespace(EnergyStreams=item("column energy"))
        )
        flowsheet = SimpleNamespace(
            MaterialStreams=item("stream"),
            EnergyStreams=item("energy"),
            Operations=SimpleNamespace(
                Item=lambda name: column if name == fake.COLUMN else name
            ),
        )
        session = SimpleNamespace(case=SimpleNamespace(Flowsheet=flowsheet))
        lookup = specification_exec.case_lookup(session, plan)
        assert lookup("stream", "Benzene") == "Benzene"
        assert lookup("energy_stream", "Q-Condenser") == "Q-Condenser"
        assert lookup("energy_stream", "Q-H-101") == "Q-H-101"
        assert opened == [
            ("stream", "Benzene"),
            ("column energy", "Q-Condenser"),
            ("energy", "Q-H-101"),
        ]
        with pytest.raises(LookupError):
            lookup("stream", "a stream the base does not name")

    def test_cli_check(self, tmp_path, capsys):
        folder = h.write_base(tmp_path)
        assert pb.main(["check", str(folder)]) == 0
        line = json.loads(capsys.readouterr().out)
        assert line["plain_base_sha256"] == pb.check_folder(folder).index_sha256
        (folder / "physical.json").write_bytes(b"{}\n")
        assert pb.main(["check", str(folder)]) == 7
        assert "physical.json: SHA-256" in capsys.readouterr().err

    def test_verify_sees_a_later_change(self, tmp_path):
        base = pb.check_folder(h.write_base(tmp_path))
        base.verify()
        with open(base.base_path, "ab") as handle:
            handle.write(b"!")
        with pytest.raises(pb.PlainBaseError, match="base.hsc"):
            base.verify()

    def test_check_image(self, tmp_path):
        base = pb.check_folder(h.write_base(tmp_path))
        assert base.check_image(tmp_path) == tmp_path / "standin_base_sources" / "drawing.png"
        (tmp_path / "standin_base_sources" / "drawing.png").write_bytes(b"changed")
        with pytest.raises(pb.PlainBaseError, match="SHA-256"):
            base.check_image(tmp_path)


class TestRefusals:
    def test_a_changed_file_hash(self, tmp_path):
        folder = h.write_base(tmp_path)
        data = h.read(folder, "physical.json")
        data["sources"]["extra"] = "a later edit"
        h.rewrite(folder, "physical.json", data, rehash=False)
        refused(folder, "physical.json: SHA-256")

    def test_a_changed_base(self, tmp_path):
        folder = h.write_base(tmp_path)
        (folder / pb.BASE_FILE).write_bytes(b"SYNTHETIC other bytes 1234567890")
        refused(folder, "base.hsc")

    def test_a_missing_index_key(self, tmp_path):
        folder = h.write_base(tmp_path)
        index = h.read(folder, pb.INDEX)
        del index["notes"]
        h.rewrite(folder, pb.INDEX, index)
        refused(folder, "missing key(s) notes")

    def test_an_unknown_index_key(self, tmp_path):
        folder = h.write_base(tmp_path)
        index = h.read(folder, pb.INDEX)
        index["extra"] = 1
        h.rewrite(folder, pb.INDEX, index)
        refused(folder, "unknown key(s) extra")

    @pytest.mark.parametrize(
        "name, key",
        [
            ("physical.json", "beds"),
            ("lookup.json", "column"),
            ("gate_inputs.json", "feeds"),
        ],
    )
    def test_a_missing_key_in_a_file(self, tmp_path, name, key):
        folder = h.write_base(tmp_path)
        data = h.read(folder, name)
        del data[key]
        h.rewrite(folder, name, data)
        refused(folder, name)

    def test_a_gate_status_other_than_ok_in_the_index(self, tmp_path):
        folder = h.write_base(tmp_path)
        index = h.read(folder, pb.INDEX)
        index["gate_status"] = "failed"
        h.rewrite(folder, pb.INDEX, index)
        refused(folder, "gate_status is 'failed'")

    def test_a_gate_record_other_than_ok(self, tmp_path):
        folder = h.write_base(tmp_path)
        h.rewrite(folder, "gate_record.json", {"status": "failed", "failure_label": "x"})
        refused(folder, "gate_record.json: status is 'failed'")

    def test_the_writer_refuses_a_failed_gate_and_leaves_nothing(self, tmp_path):
        with pytest.raises(pb.PlainBaseError, match="not 'ok'"):
            h.write_base(tmp_path, gate_record={"status": "failed"})
        assert not (tmp_path / "standin_base").exists()
        assert not [p for p in tmp_path.iterdir() if p.name.startswith(".standin_base")]

    def test_search_and_reporting_sets_naming_different_members(self, tmp_path):
        physical = h.physical_json()
        physical["reporting_settings"] = physical["reporting_settings"][:2]
        with pytest.raises(pb.PlainBaseError, match="name different members"):
            h.write_base(tmp_path, physical=physical)
        folder = h.write_base(tmp_path, "second")
        data = h.read(folder, "physical.json")
        data["search_settings"].append(["recycle", "RCY-2", "FlowSensitivityValue", 1.0])
        h.rewrite(folder, "physical.json", data)
        refused(folder, "name different members")

    def test_a_settings_member_that_is_no_settings_member(self, tmp_path):
        physical = h.physical_json()
        for rows in (physical["search_settings"], physical["reporting_settings"]):
            rows.append(["recycle", "RCY-1", "Temperature", 1.0])
        with pytest.raises(pb.PlainBaseError, match="not a settings member"):
            h.write_base(tmp_path, physical=physical)

    def test_the_full_study_run_name(self, tmp_path):
        with pytest.raises(pb.PlainBaseError, match="cs4_full_study"):
            h.write_base(tmp_path, "cs4_full_study")
        with pytest.raises(pb.PlainBaseError, match="cs4_full_study"):
            h.write_base(tmp_path, "a", case_name="cs4_full_study")
        with pytest.raises(pb.PlainBaseError, match="cs4_full_study"):
            h.write_base(
                tmp_path, "b", d0_record={**h.D0_RECORD, "run_name": "cs4_full_study"}
            )
        folder = h.write_base(tmp_path, "c")
        renamed = folder.rename(tmp_path / "cs4_full_study")
        refused(renamed, "cs4_full_study")
        with pytest.raises(pb.PlainBaseError, match="full-study"):
            pb.check_run_name("cs4_full_study")
        assert pb.check_run_name("cs4_s1_e1") == "cs4_s1_e1"

    def test_a_file_that_does_not_belong(self, tmp_path):
        folder = h.write_base(tmp_path)
        (folder / "notes.txt").write_text("x", encoding="utf-8")
        refused(folder, "do not belong: notes.txt")

    def test_a_missing_file(self, tmp_path):
        folder = h.write_base(tmp_path)
        (folder / "d0_record.json").unlink()
        refused(folder, "files missing: d0_record.json")

    def test_an_existing_destination(self, tmp_path):
        folder = h.write_base(tmp_path)
        with pytest.raises(pb.PlainBaseError, match="never rewritten"):
            h.write_base(tmp_path)
        assert pb.check_folder(folder)

    def test_a_changed_source_base(self, tmp_path):
        with pytest.raises(pb.PlainBaseError, match="not the expected"):
            h.write_base(tmp_path, base_sha256="0" * 64)
        assert not (tmp_path / "standin_base").exists()

    def test_a_lookup_that_does_not_serve_the_gate(self, tmp_path):
        lookup = h.lookup_json()
        lookup["names"]["stream"].remove("Hydrogen")
        with pytest.raises(pb.PlainBaseError, match="'Hydrogen' is not a lookup stream"):
            h.write_base(tmp_path, lookup=lookup)

    def test_two_columns(self, tmp_path):
        lookup = h.lookup_json()
        lookup["names"]["column_flowsheet"].append("T-102")
        with pytest.raises(pb.PlainBaseError, match="at most one column"):
            h.write_base(tmp_path, lookup=lookup)

    def test_a_bed_outside_the_lookup(self, tmp_path):
        physical = h.physical_json()
        physical["beds"][0]["outlet"] = "no such stream"
        with pytest.raises(pb.PlainBaseError, match="not a lookup stream"):
            h.write_base(tmp_path, physical=physical)

    def test_a_product_that_is_not_the_gate_product(self, tmp_path):
        with pytest.raises(pb.PlainBaseError, match="product"):
            h.write_base(tmp_path, product={**h.PRODUCT, "component": "Toluene"})

    def test_a_d1_manifest_whose_own_hash_is_wrong(self, tmp_path):
        manifest = h.manifest_json()
        manifest["units"]["H-101"]["type"] = "changed after hashing"
        with pytest.raises(pb.PlainBaseError, match="own hash"):
            h.write_base(tmp_path, manifest=manifest)

    def test_a_bed_variable_without_a_bed(self, tmp_path):
        physical = h.physical_json()
        physical["beds"] = physical["beds"][:1]
        base = pb.check_folder(h.write_base(tmp_path, physical=physical))
        with pytest.raises(pb.PlainBaseError, match="R101_V2"):
            base.bed_areas_m2(h.variables())

    def test_a_ratio_variable_without_a_reference_flow(self, tmp_path):
        physical = h.physical_json()
        physical["reference_flows_kgmole_h"] = {}
        base = pb.check_folder(h.write_base(tmp_path, physical=physical))
        with pytest.raises(pb.PlainBaseError, match="H2_to_tol_fresh"):
            base.reference_flows_kgmole_h(h.variables())


class TestProducers:
    def test_a_spec_loop_manifest_gets_its_hash(self, tmp_path):
        manifest = h.manifest_json(stage="spec_loop")
        del manifest["manifest_sha256"]
        folder = h.write_base(tmp_path, stage="spec_loop", manifest=manifest)
        base = pb.check_folder(folder)
        assert base.manifest_sha256 == pb.spec_loop_manifest_sha256(manifest)
        assert base.manifest["manifest_sha256"] == base.manifest_sha256

    def test_a_spec_loop_manifest_with_a_wrong_hash(self, tmp_path):
        manifest = h.manifest_json(stage="spec_loop")
        manifest["manifest_sha256"] = "1" * 64
        with pytest.raises(pb.PlainBaseError, match="canonical JSON"):
            h.write_base(tmp_path, stage="spec_loop", manifest=manifest)

    def test_records_given_as_paths_are_copied_byte_for_byte(self, tmp_path):
        source = tmp_path / "d0_record_source.json"
        source.write_bytes(b'{"run_name": "x",   "kept": "as written"}')
        folder = h.write_base(tmp_path, d0_record=source)
        assert (folder / "d0_record.json").read_bytes() == source.read_bytes()

    def test_a_test_case_keeps_its_absolute_image_path(self, tmp_path):
        image = tmp_path / "frozen" / "drawing.png"
        image.parent.mkdir()
        image.write_bytes(b"SYNTHETIC frozen drawing")
        base = pb.check_folder(h.write_base(tmp_path, kind="test", image=image))
        assert Path(base.index["image"]["path"]) == image.resolve()
        assert base.check_image() == image.resolve()

    def test_a_development_image_outside_fork(self, tmp_path):
        image = tmp_path / "elsewhere.png"
        image.write_bytes(b"x")
        with pytest.raises(pb.PlainBaseError, match="not inside FORK"):
            h.write_base(tmp_path, image=image, fork_root=tmp_path / "fork")

    def test_base_reads_are_optional_and_checked(self, tmp_path):
        reads = {"stream|Heated Feed|Temperature|C": 123.4}
        base = pb.check_folder(h.write_base(tmp_path, base_reads=reads))
        assert base.base_reads == reads
        assert base.index["optional"] == {"base_reads": "base_reads.json"}
        with pytest.raises(pb.PlainBaseError, match="base_reads.json"):
            h.write_base(tmp_path, "second", base_reads={"no bars": 1.0})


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
    return pb.export_from_d1(d1, d0, tmp_path / dest, **arguments)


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
        assert search[cap] == pb.SEARCH_COLUMN_CAP
        assert base.reporting_settings()[cap] == pb.REPORTING_COLUMN_CAP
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
        assert sources["search_settings.column_cap"].startswith(pb.DEFAULT_PREFIX)
        assert sources["beds.R-101 Bed 1.tubes"].startswith(pb.DEFAULT_PREFIX)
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
        assert pb.main(argv) == 0
        line = json.loads(capsys.readouterr().out)
        assert line["plain_base_sha256"] == pb.check_folder(tmp_path / "cli").index_sha256
        assert pb.main(argv) == 7  # the folder exists: never rewritten
        assert "never rewritten" in capsys.readouterr().err
