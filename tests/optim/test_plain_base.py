"""The plain base folder (sprint brief A-S1, step 1; section 7.1): write one from the fake
backend's synthetic inputs, read it back, and refuse every broken form.

No HYSYS: the folder's ``base.hsc`` is a few synthetic bytes, never opened.
"""

from __future__ import annotations

import copy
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

    BALANCE_ONLY = {
        "status": "failed",
        "failure_label": "balance",
        "hidden": {"balance_rel_error": 3e-4, "purity_spec_met": True, "product_flow_kgmole_h": 4.0},
    }

    def test_a_gate_that_fails_on_balance_alone_is_taken(self, tmp_path):
        # ACCEPTANCE.md, section 3, point 4, option (a) (section 8, entry 5; amendment 18, K7):
        # the writer and the folder check take it; the label stays in the gate record
        folder = h.write_base(tmp_path, gate_record=self.BALANCE_ONLY)
        index = h.read(folder, pb.INDEX)
        assert index["gate_status"] == "failed"
        base = pb.check_folder(folder)
        assert base.gate_record["failure_label"] == "balance"

    @pytest.mark.parametrize(
        ("change", "words"),
        [
            ({"purity_spec_met": False}, "a failed gate is taken only on the label 'balance' alone"),
            ({"product_flow_kgmole_h": 0.0}, "a failed gate is taken only on the label 'balance' alone"),
        ],
        ids=["and-spec-not-met", "and-no-product"],
    )
    def test_a_gate_that_fails_on_balance_and_another_label_is_refused(self, tmp_path, change, words):
        record = copy.deepcopy(self.BALANCE_ONLY)
        record["hidden"].update(change)
        with pytest.raises(pb.PlainBaseError, match=words):
            h.write_base(tmp_path, gate_record=record)

    def test_the_index_names_the_gate_records_status(self, tmp_path):
        folder = h.write_base(tmp_path, gate_record=self.BALANCE_ONLY)
        index = h.read(folder, pb.INDEX)
        index["gate_status"] = "ok"
        h.rewrite(folder, pb.INDEX, index)
        refused(folder, "gate_status is 'ok', but gate_record.json's status is 'failed'")

    @pytest.mark.parametrize(
        ("record", "taken"),
        [
            ({"status": "ok", "failure_label": None}, False),  # not failed: no rule needed
            ({"status": "failed", "failure_label": "balance", "hidden": {}}, True),
            ({"status": "failed", "failure_label": "balance"}, True),
            ({"status": "failed", "failure_label": "sentinel", "hidden": {}}, False),
            ({"status": "failed", "failure_label": "balance", "hidden": {"purity_spec_met": False}}, False),
            ({"status": "failed", "failure_label": "balance", "hidden": {"product_flow_kgmole_h": 0.0}}, False),
            ({"status": "failed", "failure_label": "balance", "hidden": {"product_flow_kgmole_h": 1e-9}}, True),
            (None, False),
        ],
    )
    def test_balance_only(self, record, taken):
        assert pb.balance_only(record) is taken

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
        # amendment 21A, 21A.6, R10: searchable, and the inputs checked ok
        chain_refused(tmp_path / "d", "searchable is not true", acceptance=h.acceptance_json(own, searchable=False))
        chain_refused(tmp_path / "e", "inputs.inputs_check is not 'ok'",
                      acceptance=h.acceptance_json(own, inputs={"inputs_check": "bench"}))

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


# == export-chain (brief A-S1, intake, task 3, point 3; STRUCTURE.md 3.1, 3.3, 4.8) ============


def _w(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, (bytes, bytearray)):
        path.write_bytes(data)
    elif isinstance(data, str):
        path.write_text(data, encoding="utf-8")
    else:
        path.write_text(json.dumps(data), encoding="utf-8")
    return path


def _lines(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return path


def _edited(where, change):
    """A damage of the stand-in chain: change the JSON file ``where(chain)`` in place."""

    def damage(chain):
        path = where(chain)
        data = json.loads(path.read_text(encoding="utf-8"))
        change(data)
        _w(path, data)

    return damage


class Chain:
    """A synthetic chain run folder (made-up names and values) that export-chain accepts."""

    LOOP, D0, BASIS, ACCEPT = "20261202T040000Z-loop01", "20261202T020000Z-d0rec1", "20261202T010000Z-basis1", "20261202T050000Z-acc001"

    def __init__(self, tmp_path):
        from sketch2sim.optim.completion_run import read_block

        self.root = Path(tmp_path)
        self.run = self.root / "runs" / "chain_1"
        self.image = _w(self.root / "images" / "drawing.png", b"SYNTHETIC drawing")
        self.answers = _w(self.root / "sheet" / "answers.json", {"product": {"stream": "P1", "component": "Benzene"}})
        self.workbook = _w(self.root / "sheet" / "setting.xlsx", b"SYNTHETIC workbook")
        sha = pb.sha256_file
        img, ans, wb = sha(self.image), sha(self.answers), sha(self.workbook)
        run = self.run
        _w(run / "run_case_command.json", {
            "book": "closed", "remark": "a stand-in remark", "fork_from": None,
            "commit": "a" * 40, "git_status": "",
            "inputs": {n: {"path": str(p), "sha256": sha(p)} for n, p in (
                ("image", self.image), ("answers", self.answers), ("workbook", self.workbook))},
        })
        _w(run / "freeze_check.txt", f"image: sha256 {img}: drawing.json\nanswers: sha256 {ans}: FREEZE.md\n")
        _lines(run / "status.jsonl", [
            {"stage": "fork", "run_id": None, "exit_code": 0},
            {"stage": "loop", "run_id": self.LOOP, "exit_code": 0},
            {"stage": "accept", "run_id": self.ACCEPT, "exit_code": 0},
        ])
        _w(run / "fork" / "fork_input.json", {
            "format": "s2s-fork-input-1", "image": {"path": str(self.image), "sha256": img},
            "written_by": "stage", "code_commit": "b" * 40,
        })
        block = {"property_package": {"to": "Pkg"}}
        self.basis = _w(run / "basis" / self.BASIS / "basis_block.json", {
            "format": "s2s-basis-block-1", "package": "Pkg", "block": block, "required": ["Benzene"],
            "columns": {}, "call_id": "call-basis",
            "choices": [{"what": "package", "value": "Pkg", "reason": "stand-in", "source": "llm", "call_id": "call-basis"}],
            "inputs": {"answers_sha256": ans, "reactions_sha256": None},
        })
        d0 = dict(h.D0_RECORD)
        d0["inputs"] = {"hashes": {"completion_block": read_block(block).sha256}}
        self.d0 = _w(run / "d0" / self.D0 / "d0_record.json", d0)
        loop = run / "loop" / self.LOOP
        _w(loop / "loop_result.json", {"solved": True})
        self.write_log = _lines(loop / "write_log.jsonl", [
            {"seq": 1, "object_kind": "stream", "object_name": "Feed", "member": "Temperature", "value": 20.0,
             "unit": "C", "source": "answer", "ref": "a01", "ok": True, "read_back_ok": True},
            {"seq": 2, "object_kind": "stream", "object_name": "Feed", "member": "Temperature", "value": 25.0,
             "unit": "C", "source": "llm", "ref": "call-1", "ok": True, "read_back_ok": True},
            {"seq": 3, "object_kind": "stream", "object_name": "Feed", "member": "Pressure", "value": 9.0,
             "unit": "kPa", "source": "DEFAULT", "ref": "row-1", "ok": False, "read_back_ok": None},
        ])
        _w(loop / "export" / "lookup.json", h.lookup_json())
        _w(loop / "export" / "physical.json", h.physical_json())
        _w(loop / "export" / "spec_manifest.json", h.manifest_json(stage="spec_loop"))
        _w(loop / "steps" / "1_column.json", {"step": "column", "by": "llm", "call_id": "call-2",
                                               "reason": "stand-in", "params": {"condenser_temperature_C": 45.0}})
        accept = run / "accept" / self.ACCEPT
        self.accepted = _w(accept / "accepted.hsc", b"SYNTHETIC accepted case")
        _w(accept / "gate_inputs.json", h.GATE_INPUTS.model_dump(mode="json"))
        _w(accept / "gate_record.json", dict(h.GATE_RECORD))
        self.acceptance = accept / "acceptance.json"
        _w(self.acceptance, h.acceptance_json(
            sha(self.accepted), searchable=True,
            inputs={"build_run_id": self.LOOP, "answers_sha256": ans, "d0_record_sha256": sha(self.d0),
                    "write_log_sha256": sha(self.write_log), "basis_block_sha256": sha(self.basis),
                    "inputs_check": "ok"},
        ))
        _lines(run / "agents" / "llm_calls.jsonl", [{"call_id": "call-basis", "agent": "basis", "try": 1}])
        _w(run / "agents" / "model_pin.json", {"format": "b-s2-pin-1", "agents": {}})
        _w(run / "agents" / "builder_call-9.json", {"agent": "builder", "call_id": "call-9", "source": "fallback",
                                                    "fallback_reason": "rejected_3"})

    def export(self, **changes):
        arguments = dict(case="standin", kind="development", image=self.image, answers=self.answers,
                         workbook=self.workbook, fork_root=self.root)
        arguments.update(changes)
        return pb.export_chain(self.run, **arguments)


class TestExportChain:
    def test_the_chain_base_is_written_and_checked(self, tmp_path):
        chain = Chain(tmp_path)
        base = pb.check_folder(chain.export())
        assert base.folder == chain.run / "base" and base.producer["stage"] == "spec_loop"
        assert base.producer["run_id"] == Chain.LOOP and base.producer["code_commit"] == "a" * 40
        assert (base.folder / "acceptance.json").read_bytes() == chain.acceptance.read_bytes()
        note = base.handover
        assert note["label"] == pb.LABEL_DEVELOPMENT and note["remark"] == "a stand-in remark"
        assert note["chain"]["user_sheet"]["answers_sha256"] == pb.sha256_file(chain.answers)
        assert note["chain"]["fork_written_by"] == "stage" and note["chain"]["fork_source_folder"] is None
        assert note["attempts"]["loop"] == [{"run_id": Chain.LOOP, "exit": 0}]
        assert [v["value"] for v in note["values"]] == [25.0]  # the last good write of each member
        assert note["origin_counts"] == {"llm": 1}
        assert note["fallbacks"] == [{"agent": "builder", "call_id": "call-9", "reason": "rejected_3"}]
        whats = [c["what"] for c in note["choices"]]
        assert whats == ["package", "column: condenser_temperature_C"]

    @pytest.mark.parametrize(
        ("damage", "words"),
        [
            # each check of export_chain its own damage and sentence (amendment 21A, 21A.6, R16)
            (lambda c: _w(c.run / "freeze_check.txt", "image: sha256 0\n"),
             "link 1: the drawing's SHA-256 is not in freeze_check.txt"),
            (_edited(lambda c: c.run / "fork" / "fork_input.json", lambda d: d["image"].update(sha256="0" * 64)),
             "link 1: fork_input.json names another drawing"),
            (_edited(lambda c: c.run / "run_case_command.json",
                     lambda d: d["inputs"]["workbook"].update(sha256="0" * 64)),
             "link 2: run_case_command.json records another workbook"),
            (_edited(lambda c: c.basis, lambda d: d["inputs"].update(answers_sha256="0" * 64)),
             "link 2: the basis block was made from another answers"),
            (_edited(lambda c: c.acceptance, lambda d: d["inputs"].update(answers_sha256="0" * 64)),
             "link 2: the checker judged with another answers file"),
            (_edited(lambda c: c.acceptance, lambda d: d["inputs"].update(d0_record_sha256="0" * 64)),
             "the checker judged another D0 record"),
            (lambda c: _w(c.basis, {**json.loads(c.basis.read_text(encoding="utf-8")),
                                    "block": {"property_package": {"to": "Other"}}}),
             "link 4: the D0 record was made from another basis block"),
            (_edited(lambda c: c.acceptance, lambda d: d["inputs"].update(basis_block_sha256="0" * 64)),
             "link 4: the checker judged another basis block"),
            (lambda c: c.write_log.write_text(c.write_log.read_text(encoding="utf-8") + "\n", encoding="utf-8"),
             "link 6: the write log changed after the check"),
            (lambda c: _w(c.accepted, b"another case"), "link 7: accepted.hsc is not the case the checker saved"),
        ],
    )
    def test_a_recorded_hash_that_differs_refuses_the_export(self, tmp_path, damage, words):
        chain = Chain(tmp_path)
        damage(chain)
        with pytest.raises(pb.PlainBaseError) as caught:
            chain.export()
        assert words in str(caught.value) and not (chain.run / "base").exists()

    @pytest.mark.parametrize(
        ("changes", "words"),
        [
            ({"searchable": False}, "not searchable"),
            ({"accepted": False}, "no accepted result"),
        ],
    )
    def test_export_runs_only_after_the_checkers_exit_0(self, tmp_path, changes, words):
        chain = Chain(tmp_path)
        data = json.loads(chain.acceptance.read_text(encoding="utf-8"))
        data.update(changes)
        _w(chain.acceptance, data)
        with pytest.raises(pb.PlainBaseError, match=words):
            chain.export()

    def test_a_bench_check_is_never_exported_and_a_base_never_rewritten(self, tmp_path):
        chain = Chain(tmp_path)
        data = json.loads(chain.acceptance.read_text(encoding="utf-8"))
        data["inputs"]["inputs_check"] = "bench"
        _w(chain.acceptance, data)
        with pytest.raises(pb.PlainBaseError, match="bench check is never exported"):
            chain.export()
        data["inputs"]["inputs_check"] = "ok"
        _w(chain.acceptance, data)
        chain.export()
        with pytest.raises(pb.PlainBaseError, match="never rewritten"):
            chain.export()

    def test_the_command_line(self, tmp_path, capsys):
        chain = Chain(tmp_path)
        argv = ["export-chain", "--run-folder", str(chain.run), "--case", "standin", "--kind", "development",
                "--image", str(chain.image), "--answers", str(chain.answers), "--workbook", str(chain.workbook),
                "--fork-root", str(tmp_path)]
        assert pb.main(argv) == 0
        line = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
        assert line["folder"] == str(chain.run / "base")
        assert pb.main(argv) == 7  # never rewritten


def test_export_copies_the_checkers_gate_files_byte_for_byte(tmp_path):
    # amendment 21A, 21A.6, R7 (3): base/ holds the accept folder's gate_inputs.json and
    # gate_record.json as byte copies; the checker writes its own form (indent 2), and the
    # export does not write it again
    chain = Chain(tmp_path)
    accept = chain.acceptance.parent
    claim = json.dumps(h.GATE_INPUTS.model_dump(mode="json"), indent=2) + "\n"
    (accept / "gate_inputs.json").write_text(claim, encoding="utf-8")
    base = chain.export()
    for name in ("gate_inputs.json", "gate_record.json"):
        assert (base / name).read_bytes() == (accept / name).read_bytes(), name
    assert pb.check_folder(base).gate_inputs == h.GATE_INPUTS


# -- amendment 23, R40: the export names the energy streams that D0 removed -------------------


def _substitution(unit, to, energy, *, attached):
    """A SYNTHETIC entry of a D0 record's ``completion.substitute_units`` (made-up names)."""
    return {
        "unit_id": unit, "member": "SYNTHETIC member", "from": "SYNTHETIC type", "to": to,
        "removed": {"units": [unit], "operations": [], "streams": [], "energy_streams": energy},
        "invariant": [{"id": f"{unit}:x:energy_stream", "kind": "structure", "form": "energy_stream",
                       "object": "operation", "name": f"{unit} new", "attached": attached}],
    }


def _with_substitutions(chain, entries):
    d0 = json.loads(chain.d0.read_text(encoding="utf-8"))
    d0["completion"] = {"substitute_units": entries}
    _w(chain.d0, d0)
    acceptance = json.loads(chain.acceptance.read_text(encoding="utf-8"))
    acceptance["inputs"]["d0_record_sha256"] = pb.sha256_file(chain.d0)
    _w(chain.acceptance, acceptance)


def test_export_names_each_energy_stream_that_d0_removed(tmp_path):
    # failing first: the note named no removal (a reactor built adiabatic lost its drawn energy
    # stream without a word in F2's report)
    chain = Chain(tmp_path)
    _with_substitutions(chain, [
        _substitution("R-SYNTH", ["pfreactorop"], ["E-SYNTH"], attached=False),
        _substitution("H-SYNTH", ["heaterop"], [], attached=True),  # removed none: no entry
        _substitution("F-SYNTH", ["heaterop"], ["Q-SYNTH"], attached=True),
    ])
    note = pb.check_folder(chain.export()).handover
    assert note[pb.HANDOVER_REMOVED] == [
        {"unit_id": "R-SYNTH", "member": "SYNTHETIC member", "to": ["pfreactorop"],
         "energy_streams": ["E-SYNTH"], "adiabatic": True},
        {"unit_id": "F-SYNTH", "member": "SYNTHETIC member", "to": ["heaterop"],
         "energy_streams": ["Q-SYNTH"], "adiabatic": False},
    ]
    assert pb.check_folder(Chain(tmp_path / "plain").export()).handover[pb.HANDOVER_REMOVED] == []


def test_export_refuses_a_d0_substitution_that_names_no_removed_energy_streams(tmp_path):
    chain = Chain(tmp_path)
    entry = _substitution("R-SYNTH", ["pfreactorop"], ["E-SYNTH"], attached=False)
    del entry["removed"]["energy_streams"]
    _with_substitutions(chain, [entry])
    with pytest.raises(pb.PlainBaseError, match="'R-SYNTH' names no removed.energy_streams list"):
        chain.export()


def test_a_handover_without_the_removals_stays_valid_and_a_malformed_one_is_refused(tmp_path):
    base = pb.check_folder(h.write_base(tmp_path / "older", "older", stage="spec_loop"))
    assert pb.HANDOVER_REMOVED not in base.handover  # a base exported before R40
    with pytest.raises(pb.PlainBaseError, match=pb.HANDOVER_REMOVED):
        pb.check_folder(h.write_base(tmp_path / "bad", "bad", stage="spec_loop",
                                     handover=h.handover_json(**{pb.HANDOVER_REMOVED: [{"unit_id": "R-SYNTH"}]})))
