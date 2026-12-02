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


# == a base made by the chain (brief A-S1, intake, task 3, point 2; STRUCTURE.md 4.8) ==========


def chain_refused(tmp_path, words, **changes):
    with pytest.raises(pb.PlainBaseError) as caught:
        h.write_base(tmp_path, stage="spec_loop", **changes)
    assert words in str(caught.value), str(caught.value)


class TestChainBase:
    def test_a_chain_base_passes_with_its_two_files(self, tmp_path):
        base = pb.check_folder(h.write_base(tmp_path, stage="spec_loop"))
        assert base.acceptance["accepted"] is True and base.handover["format"] == "s2s-handover-1"
        assert base.index["optional"] == {"acceptance": "acceptance.json", "handover": "handover.json"}
        assert set(base.index["sha256"]) >= {"acceptance.json", "handover.json"}

    @pytest.mark.parametrize("missing", ["acceptance", "handover"])
    def test_a_chain_base_needs_both(self, tmp_path, missing):
        chain_refused(tmp_path, "a base made by the chain (stage spec_loop) needs", **{missing: None})

    def test_a_bench_base_needs_neither(self, tmp_path):
        base = pb.check_folder(h.write_base(tmp_path))  # producer.stage d1
        assert base.acceptance is None and base.handover is None

    def test_the_acceptance_is_of_this_case_and_accepted(self, tmp_path):
        chain_refused(tmp_path, "case.sha256 is not", acceptance=h.acceptance_json("0" * 64))
        base_bytes = b"SYNTHETIC stand-in case bytes standin_base"
        import hashlib as _hashlib

        own = _hashlib.sha256(base_bytes).hexdigest()
        chain_refused(tmp_path / "b", "accepted is not true", acceptance=h.acceptance_json(own, accepted=False))
        chain_refused(tmp_path / "c", "format is", acceptance=h.acceptance_json(own, format="other"))

    @pytest.mark.parametrize(
        ("changes", "words"),
        [
            ({"format": "s2s-handover-0"}, "format is"),
            ({"book": "ajar"}, "book is one of"),
            ({"label": "held-out test"}, "label is 'case study developed with access'"),
            ({"remark": ""}, "remark is a text or null"),
            ({"attempts": []}, "attempts is an object"),
            ({"values": [{"object_kind": "stream"}]}, "values[0]: missing key"),
            ({"choices": "none"}, "choices is a list"),
            ({"origin_counts": {"answer": -1}}, "origin_counts maps"),
            ({"extra": 1}, "unknown key(s) extra"),
        ],
    )
    def test_each_broken_field_of_the_note_is_refused(self, tmp_path, changes, words):
        chain_refused(tmp_path, words, handover=h.handover_json(**changes))

    @pytest.mark.parametrize(
        ("key", "value", "words"),
        [
            ("write_log_sha256", "not a hash", "write_log_sha256 is 64 lowercase hex digits"),
            ("fork_written_by", "", "fork_written_by is not blank"),
            ("fork_source_folder", 3, "fork_source_folder is a text or null"),
            ("user_sheet", {"answers_sha256": "2" * 64, "reactions_sha256": "x", "workbook_sha256": "3" * 64},
             "reactions_sha256 is a SHA-256 or null"),
        ],
    )
    def test_the_chain_block_is_checked(self, tmp_path, key, value, words):
        note = h.handover_json()
        note["chain"][key] = value
        chain_refused(tmp_path, words, handover=note)

    def test_the_label_follows_the_book_and_the_kind(self, tmp_path):
        open_note = h.handover_json(book="open", label=pb.LABEL_OPEN)
        assert pb.check_folder(h.write_base(tmp_path, "open", stage="spec_loop", handover=open_note))
        image = tmp_path / "frozen" / "drawing.png"
        image.parent.mkdir()
        image.write_bytes(b"SYNTHETIC frozen drawing")
        test_note = h.handover_json(kind="test")
        assert test_note["label"] is None
        assert pb.check_folder(
            h.write_base(tmp_path, "test", stage="spec_loop", kind="test", image=image, handover=test_note)
        )

    def test_a_bed_may_carry_its_volume(self, tmp_path):
        physical = h.physical_json()
        physical["beds"][0]["volume_m3"] = 12.5
        base = pb.check_folder(h.write_base(tmp_path, physical=physical))
        assert base.beds[0].volume_m3 == 12.5 and base.beds[1].volume_m3 is None
        physical["beds"][0]["volume_m3"] = 0
        with pytest.raises(pb.PlainBaseError, match="volume_m3 is a finite number above 0"):
            h.write_base(tmp_path, "zero", physical=physical)
        physical["beds"][0].pop("volume_m3")
        physical["beds"][0]["volume"] = 1.0
        with pytest.raises(pb.PlainBaseError, match="unknown key"):
            h.write_base(tmp_path, "other", physical=physical)
