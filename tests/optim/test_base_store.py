"""Permanent-store tests. All physical records and case bytes are stand-ins under tmp_path."""

from __future__ import annotations

import copy
import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from threading import Barrier
from types import SimpleNamespace

import pytest

from sketch2sim.optim import base_store as store
from sketch2sim.optim import base_store_evidence as evidence
from sketch2sim.optim import m2_invocation, spec_manifest
from sketch2sim.optim import m2_run6_evidence as run6
from sketch2sim.optim.run_folder import RunFolder

FIXTURES = Path(__file__).parent / "fixtures"
D0 = "20260101T120000Z-000001"
D1 = "20260102T120000Z-000002"
UUID = "01234567-0000-4000-8000-000000000001"


def put(path, data):
    path.parent.mkdir(exist_ok=True, parents=True)
    if not isinstance(data, bytes):
        data = spec_manifest.canonical_json(data)
    path.write_bytes(data)
    return path


def get(path):
    return json.loads(path.read_bytes())


def fingerprint(path):
    with path.open("rb") as stream:
        return run6.identity(stream)


@pytest.fixture(autouse=True)
def no_native(monkeypatch, tmp_path):
    def forbidden(*args, **kwargs):
        pytest.fail(
            "the permanent-store tests must never enter a real host, audit or COM operation"
        )

    monkeypatch.setattr(subprocess, "Popen", forbidden)
    monkeypatch.setattr(run6, "_native_inputs", forbidden)
    monkeypatch.setattr(run6, "_audit", forbidden)
    monkeypatch.setattr(evidence.m2_driver.HysysSession, "__enter__", forbidden)
    real = m2_invocation.stable_reader

    @contextmanager
    def local(path, **kwargs):
        assert tmp_path in path.absolute().parents, (
            "only the test's disposable sources may be opened"
        )
        with real(path, **kwargs) as stream:
            yield stream

    for module in (m2_invocation, store, evidence, run6):
        monkeypatch.setattr(module, "stable_reader", local)


class Example:
    """One artificial closed producer, its original fork files, and one consuming study."""

    def __init__(self, temp, monkeypatch):
        self.runs = temp / "runs"
        self.study = self.runs / "same-study"
        self.m1 = self.runs / "m1_cs4"
        self.d0 = self.m1 / "d0" / D0
        self.d1 = self.m1 / "d1" / D1
        self.host = temp / "hosts"
        self.batch = self.host / "x2_run6_20260102T120000000"
        self.journal = temp / "original/run2.jsonl"
        self.mp = monkeypatch
        monkeypatch.setattr(evidence, "_RUNS", self.runs)
        monkeypatch.setattr(evidence, "_D0_JOURNAL", self.journal)
        monkeypatch.setattr(run6, "HOST_LOGS", self.host)
        self.manifest = spec_manifest.assemble(
            get(FIXTURES / "cs4_inputs/spec_manifest.json"), {}
        )
        self.units = {
            "units_unit_view": [
                {
                    "unit_id": "U1",
                    "unit_name": "Mixér",
                    "streams_in": [{"id": "S1", "name": "Entrée"}],
                    "streams_out": [{"id": "S2", "name": "SORTIE"}],
                }
            ]
        }
        self.topology = {
            "units": {
                "U1": {"name": "Mixér", "feeds": ["Entrée"], "products": ["SORTIE"]}
            },
            "energy": [],
        }
        self.streams = ["Entrée", "SORTIE"]
        self.fork = b"only a stand-in fork case"
        self.permit = True
        self.audits = 0
        self.plans = 0
        self.native_reader = run6.closed_material
        self.stage_sources()
        self.build_producer()
        self.copy_study()

        @contextmanager
        def closed(m1, hosts):
            assert (m1, hosts) == (self.m1, self.host)
            self.audits += 1
            if not self.permit:
                raise m2_invocation.MissingSource(
                    "stand-in native acceptance did not close"
                )
            yield self.material

        def rebuild(base, **paths):
            self.plans += 1
            assert paths == self.profile.d1_files
            return SimpleNamespace(inputs=copy.deepcopy(self.plan_inputs))

        monkeypatch.setattr(run6, "closed_material", closed)
        monkeypatch.setattr(evidence.m2_driver, "reconstruct_d1_plan", rebuild)

    def stage_sources(self):
        put(self.m1 / evidence._FORK, self.fork)
        put(self.m1 / evidence._UNIT_VIEW, self.units)
        put(self.m1 / evidence._TOPOLOGY, self.topology)

    def copy_study(self):
        for name in (evidence._FORK, evidence._UNIT_VIEW, evidence._TOPOLOGY):
            put(self.study / name, (self.m1 / name).read_bytes())
        put(self.study / "spec_manifest.json", self.manifest)

    def build_producer(self):
        fork = self.m1 / evidence._FORK
        d0_path = self.d0 / "d0_record.json"
        completed_path = put(self.d0 / "completed.hsc", b"stand-in D0 result")
        completed = {
            "path": completed_path.relative_to(self.m1).as_posix(),
            "sha256": fingerprint(completed_path)["sha256"],
            "size": completed_path.stat().st_size,
        }
        hashes = {
            "case": fingerprint(fork)["sha256"],
            "unit_view": fingerprint(self.m1 / evidence._UNIT_VIEW)["sha256"],
            "topology": fingerprint(self.m1 / evidence._TOPOLOGY)["sha256"],
            "completion_block": "a" * 64,
            "design_basis": "b" * 64,
            "arguments": "c" * 64,
        }
        v0, v1 = "stand-in-d0-v1", "stand-in-d1-v1"
        inputs = {
            "case_path": evidence._FORK,
            "hashes": hashes,
            "d0_version": v0,
            "sha256": store._sha(
                spec_manifest.canonical_json({"inputs": hashes, "d0_version": v0})
            ),
        }
        d0 = {
            "run_id": D0,
            "run_name": "m1_cs4",
            "inputs": inputs,
            "completed_case": completed,
            "base_case_id": None,
            "component_order": ["a", "b"],
        }
        put(d0_path, d0)
        journal = [
            {"event": "d0", "step": "inputs", **inputs},
            {"event": "d0", "step": "open", "path": str(fork)},
            {
                "event": "d0",
                "step": "read",
                "reading": {"material_streams": self.streams},
            },
            {
                "event": "d0",
                "step": "read_completed",
                "reading": {"material_streams": ["different after completion"]},
            },
            {
                "event": "d0",
                "step": "record",
                "path": str(d0_path),
                "completed_case": completed,
            },
            {
                "event": "summary",
                "status": "D0 completed",
                "purpose_met": True,
                "exit_code": 0,
            },
        ]
        self.set_journal(journal)
        ms = self.manifest["manifest_sha256"]
        self.plan_inputs = {
            "d0_run_id": D0,
            "manifest_sha256": ms,
            "completed_case_sha256": completed["sha256"],
            "d0_record_sha256": store._sha(spec_manifest.canonical_json(d0)),
            "base_key_inputs": {
                "fork_case_sha256": hashes["case"],
                "manifest_sha256": ms,
                "ir_hashes": {k: hashes[k] for k in ("unit_view", "topology")},
                "d0_version": v0,
                "d1_version": v1,
            },
        }
        gate = {"status": "ok", "failure_label": None, "hidden": {"solver_idle": True}}
        self.record = {
            "run_id": D1,
            "d0_run_id": D0,
            "run_name": "m1_cs4",
            "d1_version": v1,
            "inputs": copy.deepcopy(self.plan_inputs),
            "outcome": {"status": "ok"},
            "gate": copy.deepcopy(gate),
        }
        self.match = {"matched": True, "source": "stand-in"}
        self.base = put(self.d1 / "base.hsc", b"stand-in, not physical HYSYS")
        contents = {
            "gate_record.json": {**gate, "slacks": {}},
            "d1_record.json": self.record,
            "match_report.json": self.match,
            "spec_manifest.json": self.manifest,
        }
        for name, data in contents.items():
            put(self.d1 / name, data)
        put(
            self.host / "x2_run6_attempt.json",
            {"d1_run_id": D1, "registration_uuid": UUID, "log_dir": str(self.batch)},
        )
        for leaf in (
            "registration",
            "verified_closeout",
            "closeout",
            "host_finish",
            "owner_exit",
            "child_claim",
            "consumed_sources",
            "publication_observation",
            "preflight",
            "producer_report",
            "reopened_report",
        ):
            put(
                self.batch / (leaf + ".json"),
                {"fixture": leaf, "registration_uuid": UUID},
            )
        put(self.batch / "run6.jsonl", b'{"stand_in":true}\n')
        reopened = put(
            self.m1 / "run6/persistence/reopen_check.hsc", self.base.read_bytes()
        )
        put(
            self.batch / "measurement.json",
            {
                "d1_outputs": {leaf: fingerprint(self.d1 / leaf) for leaf in contents},
                "reopen_identity": fingerprint(reopened),
            },
        )
        files = {"d0_record": d0_path, "completed": completed_path}
        for role, name in (
            ("design_basis", "design_basis.json"),
            ("registry", "hysys_com_facts.json"),
            ("workbook", "optim_settings.xlsx"),
        ):
            files[role] = put(self.m1 / "registered" / name, b"stand-in inputs")
        self.profile = run6.Run6Profile(
            files,
            self.m1 / "stand-in-register.json",
            {path: fingerprint(path) for path in files.values()},
            fingerprint(self.base),
            "e" * 64,
        )
        self.material = dict(
            path=self.base,
            sha256=fingerprint(self.base)["sha256"],
            size=self.base.stat().st_size,
            manifest=self.manifest,
            record=self.record,
            match=self.match,
            inputs={"d0": fingerprint(d0_path)["sha256"], "case": completed["sha256"]},
            observed_voids={},
            profile=self.profile,
        )

    def set_journal(self, records):
        body = b"\n".join(spec_manifest.canonical_json(row) for row in records) + b"\n"
        put(self.journal, body)
        self.mp.setattr(evidence, "_JOURNAL_DIGESTS", {store._sha(body)})

    def publish(self):
        return evidence.publish_run6_base(self.study.name)

    def lookup(self):
        return evidence.lookup_run6_base(self.study.name)

    def invocation(self, **fields):
        folder = RunFolder(self.runs, self.study.name)
        folder.run_id = "standin-invocation"
        entry = {
            "run_id": folder.run_id,
            "started_at": "2026-01-03",
            "loader_version": "stand-in",
            "workbook_sha256": "0" * 64,
            **fields,
        }
        put(
            folder.manifest_path,
            {"run_name": folder.run_name, "inputs": {}, "invocations": [entry]},
        )
        return folder


@pytest.fixture
def case(tmp_path, monkeypatch):
    return Example(tmp_path, monkeypatch)


def test_publish_verify_and_expose_m2_binding(case):
    result = case.publish()
    index = get(result.directory / "custody.json")
    names = {
        "units": [["U1", "Mixér"]],
        "streams": [["S1", "Entrée", "exact"], ["S2", "SORTIE", "exact"]],
        "unclaimed": [],
        "unattached": [],
    }
    import hashlib

    def wire(value):
        return json.dumps(
            value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
        ).encode()

    expected = {
        "key_format": 1,
        "fork_case_sha256": hashlib.sha256(case.fork).hexdigest(),
        "name_map_sha256": hashlib.sha256(wire(names)).hexdigest(),
        "manifest_sha256": case.manifest["manifest_sha256"],
        "build_version": {
            "d0_version": "stand-in-d0-v1",
            "d1_version": "stand-in-d1-v1",
            "d12_mode": "absent",
        },
    }
    assert index["key"] == expected
    assert (
        result.directory
        == case.study / "base" / hashlib.sha256(wire(expected)).hexdigest()
    )
    assert result.base_key == result.binding.base_case_id == result.directory.name
    assert result.binding.d1_run_id == D1
    assert result.binding.manifest_sha256 == expected["manifest_sha256"]
    assert result.binding.base_sha256 == fingerprint(case.base)["sha256"]
    assert (
        index["custody"]["registration_uuid"] == UUID
        and index["custody"]["d0_run_id"] == D0
    )
    assert index["custody"]["resolved_names"] == names
    assert (
        index["custody"]["d12_mode"] == "absent"
        and (result.directory / "spec_edits.jsonl").read_bytes() == b""
    )
    for leaf in ("base.hsc", "spec_manifest.json", "gate_record.json"):
        src = case.d1 / leaf
        assert (result.directory / leaf).read_bytes() == src.read_bytes()
        assert (result.directory / leaf).stat().st_ino != src.stat().st_ino
        custody = index["custody"]["sources"]["d1/" + leaf]
        assert custody == {"path": str(src), **fingerprint(src)}
    for leaf in (
        "host_claim",
        "host/verified_closeout.json",
        "host/producer_report.json",
        "host/reopened_report.json",
        "d1/independent_reopen",
        "opening_journal",
        "d0_completed",
        "unit_view",
        "topology",
        "study/case",
        "study/answered_manifest",
    ):
        assert index["custody"]["sources"][leaf]["file_id"]
    original_store = fingerprint(result.directory / "custody.json")
    assert case.lookup() == case.publish() == result
    assert fingerprint(result.directory / "custody.json") == original_store
    assert case.audits == case.plans == 3


def test_no_native_or_caller_acceptance_bypass(case, monkeypatch):
    case.permit = False
    with pytest.raises(m2_invocation.MissingSource, match="did not close"):
        case.publish()
    assert not (case.study / "base").exists()
    with pytest.raises(TypeError):
        evidence.publish_run6_base(case.study.name, accepted=True)
    monkeypatch.setattr(run6, "closed_material", case.native_reader)
    with pytest.raises(m2_invocation.MissingSource, match="fixed registration"):
        case.publish()


def test_lookup_rechecks_original_acceptance(case):
    stored = case.publish()
    case.permit = False
    with pytest.raises(m2_invocation.MissingSource, match="did not close"):
        case.lookup()
    assert stored.directory.is_dir()


@pytest.mark.parametrize(
    "where",
    [
        "fork",
        "step7",
        "step9",
        "completed",
        "original_record",
        "gate",
        "base",
        "journal",
    ],
)
def test_changed_authentic_original_refuses_reuse(case, where):
    result = case.publish()
    paths = {
        "fork": case.m1 / evidence._FORK,
        "step7": case.m1 / evidence._UNIT_VIEW,
        "step9": case.m1 / evidence._TOPOLOGY,
        "completed": case.d0 / "completed.hsc",
        "original_record": case.d0 / "d0_record.json",
        "gate": case.d1 / "gate_record.json",
        "base": case.base,
        "journal": case.journal,
    }
    path = paths[where]
    put(path, path.read_bytes() + b" ")
    with pytest.raises((ValueError, OSError)):
        case.lookup()
    assert result.directory.is_dir()


@pytest.mark.parametrize(
    "path", [evidence._FORK, evidence._UNIT_VIEW, evidence._TOPOLOGY]
)
def test_receipt_cannot_qualify_another_studys_fork(case, path):
    put(case.study / path, (case.study / path).read_bytes() + b" ")
    with pytest.raises(ValueError, match="study/"):
        case.publish()
    assert not (case.study / "base").exists()


def test_changed_manifest_requires_own_native_result(case):
    result = case.publish()
    changed = copy.deepcopy(case.manifest)
    changed["streams"]["S1"]["T"]["value"] += 1
    changed["manifest_sha256"] = spec_manifest.manifest_sha256(changed)
    put(case.study / "spec_manifest.json", changed)
    for action in (case.lookup, case.publish):
        with pytest.raises(ValueError, match="no native acceptance"):
            action()
    assert list(result.directory.parent.iterdir()) == [result.directory]


def test_reformatted_study_input_requires_custody_review(case):
    result = case.publish()
    path = case.study / "spec_manifest.json"
    put(path, path.read_bytes() + b"\n")
    with pytest.raises(ValueError, match="custody.json"):
        case.lookup()
    assert result.directory.is_dir()


def test_identical_bytes_new_original_file_id_refused(case):
    result = case.publish()
    path = case.m1 / evidence._FORK
    old_id = path.stat().st_ino
    new = put(path.with_suffix(".copy"), path.read_bytes())
    os.replace(new, path)
    assert path.stat().st_ino != old_id
    with pytest.raises(ValueError, match="custody.json"):
        case.lookup()
    assert result.directory.is_dir()


@pytest.mark.parametrize(
    "what", ["missing", "extra", "contents", "self_report", "edit"]
)
def test_conflicting_complete_name_never_overwritten(case, what):
    result = case.publish()
    d = result.directory
    if what == "missing":
        (d / "base.hsc").unlink()
    elif what == "extra":
        put(d / "unexpected.json", {})
    elif what == "contents":
        put(d / "base.hsc", b"wrong science bytes")
    elif what == "self_report":
        index = get(d / "custody.json")
        index["custody"]["registration_uuid"] = "wrong"
        put(d / "custody.json", index)
    else:
        put(d / "spec_edits.jsonl", {"applied": True})
    original = {p.name: p.read_bytes() for p in d.iterdir()}
    for action in (case.lookup, case.publish):
        with pytest.raises(ValueError, match="conflict"):
            action()
    assert {p.name: p.read_bytes() for p in d.iterdir()} == original


def test_interrupted_publication_invisible_retry_succeeds(case, monkeypatch):
    with monkeypatch.context() as m:

        def incomplete(directory, files):
            put(directory / "base.hsc", files["base.hsc"])
            raise InterruptedError("simulated abrupt interruption")

        m.setattr(store, "_write_files", incomplete)
        with pytest.raises(InterruptedError):
            case.publish()
    contents = list((case.study / "base").iterdir())
    assert len(contents) == 1 and contents[0].name.startswith(".")
    with pytest.raises(ValueError, match="has not been published"):
        case.lookup()
    assert case.publish() == case.lookup()


def test_concurrent_publishers_verify_same_exclusive_entry(case, monkeypatch):
    wait = Barrier(2)
    write = store._write_files

    def synchronized(directory, files):
        write(directory, files)
        wait.wait(timeout=10)

    monkeypatch.setattr(store, "_write_files", synchronized)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = [
            f.result(timeout=30)
            for f in [pool.submit(case.publish), pool.submit(case.publish)]
        ]
    assert results[0] == results[1] == case.lookup()
    assert list(results[0].directory.parent.iterdir()) == [results[0].directory]


@pytest.mark.parametrize(
    "name",
    [
        "..",
        "../x",
        r"x\y",
        "C:elsewhere",
        "a/b",
        "con",
        "space.",
        "CS4_FIRST_E1_RUN6",
        "first_e1_host_run6_attempt3",
        "cs4-first-e1-only-fake",
    ],
)
def test_unsafe_or_first_only_study_refused_before_source(case, name):
    with pytest.raises(ValueError):
        evidence.publish_run6_base(name)
    assert case.audits == 0


def test_existing_store_hard_link_refused(case, monkeypatch):
    stored = case.publish()
    leaf = stored.directory / "gate_record.json"
    try:
        os.link(leaf, case.study / "elsewhere")
    except PermissionError as exc:
        # An AppContainer may forbid creating even this test-only NTFS hard link.
        # Exercise the same mandatory production check with its observed stat field.
        assert getattr(exc, "winerror", None) == 5

        original = Path.lstat

        class TwoLinks:
            st_nlink = 2

            def __init__(self, actual):
                self.actual = actual

            def __getattr__(self, name):
                return getattr(self.actual, name)

        def linked(path):
            actual = original(path)
            return TwoLinks(actual) if path == leaf else actual

        monkeypatch.setattr(Path, "lstat", linked)
    with pytest.raises(ValueError, match="aliased"):
        case.lookup()


def test_opening_record_cannot_be_substituted_by_completed_inventory(case):
    records = [json.loads(line) for line in case.journal.read_bytes().splitlines()]
    records[2]["step"] = "read_completed"
    case.set_journal(records)
    with pytest.raises(ValueError, match="ordered"):
        case.publish()


@pytest.mark.parametrize(
    "change",
    ["duplicate_open", "wrong_fork", "other_receipt", "failed_exit", "wrong_d0_hash"],
)
def test_pinned_opening_record_must_match_this_d0(case, change):
    rows = [json.loads(line) for line in case.journal.read_bytes().splitlines()]
    if change == "duplicate_open":
        rows.insert(2, rows[1])
    elif change == "wrong_fork":
        rows[1]["path"] = str(case.study / evidence._FORK)
    elif change == "other_receipt":
        rows[4]["path"] = str(case.study / "d0_record.json")
    elif change == "failed_exit":
        rows[-1]["exit_code"] = 1
    else:
        rows[0]["sha256"] = "0" * 64
    case.set_journal(rows)
    with pytest.raises(ValueError):
        case.publish()


def test_name_map_exact_unicode_case_and_resolution_rule_are_identity(case):
    names = store.resolved_names(case.units, case.topology, case.streams)
    keys = set()
    hashes = (store._sha(case.fork), case.manifest["manifest_sha256"])
    for target, pos in (("units", 1), ("streams", 1), ("streams", 2)):
        changed = copy.deepcopy(names)
        changed[target][0][pos] = changed[target][0][pos].swapcase()
        keys.add(
            store._sha(
                spec_manifest.canonical_json(
                    store._key(hashes[0], changed, hashes[1], "d0", "d1")
                )
            )
        )
    base = store._key(hashes[0], names, hashes[1], "d0", "d1")
    keys.add(store._sha(spec_manifest.canonical_json(base)))
    for args in (
        ("e" * 64, names, hashes[1], "d0", "d1"),
        (hashes[0], names, "e" * 64, "d0", "d1"),
        (hashes[0], names, hashes[1], "changed", "d1"),
        (hashes[0], names, hashes[1], "d0", "changed"),
    ):
        keys.add(store._sha(spec_manifest.canonical_json(store._key(*args))))
    assert len(keys) == 8


def test_name_map_resolves_original_unattached_and_unclaimed_with_order(case):
    units = copy.deepcopy(case.units)
    topology = copy.deepcopy(case.topology)
    units["units_unit_view"][0]["streams_in"].append({"id": "S0", "name": "Loose"})
    topology["units"]["U1"]["products"].extend(["Zulu", "Aardvark"])

    def mapper(inventory):
        return store.resolved_names(units, topology, inventory)

    names = mapper([*case.streams, "Loose", "Zulu", "Aardvark"])
    assert names["unattached"] == ["S0"] and names["unclaimed"] == ["Aardvark", "Zulu"]
    assert [v[0] for v in names["streams"]] == ["S0", "S1", "S2"]
    assert mapper(["Aardvark", "Zulu", "Loose", *reversed(case.streams)]) == names


@pytest.mark.parametrize("collision", ["unit", "unit_case", "stream_case", "inventory"])
def test_collision_rejected(case, collision):
    u, t, streams = (
        copy.deepcopy(case.units),
        copy.deepcopy(case.topology),
        list(case.streams),
    )
    if collision in {"unit", "unit_case"}:
        u["units_unit_view"].append({"unit_id": "U2", "unit_name": "Other"})
        t["units"]["U2"] = {
            "name": "Mixér" if collision == "unit" else "MIXÉR",
            "feeds": [],
            "products": [],
        }
    elif collision == "stream_case":
        u["units_unit_view"][0]["streams_out"][0]["name"] = "ENTRÉE"
        t["units"]["U1"]["products"] = ["ENTRÉE"]
        streams = ["Entrée", "ENTRÉE"]
    else:
        streams.append(streams[0])
    with pytest.raises(ValueError, match="ambiguous"):
        store.resolved_names(u, t, streams)


def test_bind_populates_active_c0_atomically_and_idempotently(case):
    stored = case.publish()
    folder = case.invocation()
    for _ in range(2):
        assert evidence.bind_run6_invocation(folder) == stored
        entry = get(folder.manifest_path)["invocations"][0]
        assert entry["base_key"] == entry["base_case_id"] == stored.base_key
        assert entry["manifest_sha256"] == stored.binding.manifest_sha256


@pytest.mark.parametrize(
    "fields",
    [
        {"base_key": "another"},
        {"m2": {"base_case_id": "cs4-first-e1-only-existing"}},
        {"ended": "finished"},
    ],
)
def test_c0_conflicts_or_ended_invocation_cannot_be_rewritten(case, fields):
    case.publish()
    folder = case.invocation(**fields)
    before = folder.manifest_path.read_bytes()
    with pytest.raises(ValueError):
        evidence.bind_run6_invocation(folder)
    assert folder.manifest_path.read_bytes() == before


def test_changed_raw_ir_with_same_resolved_map_is_a_conflict(case):
    first = case.publish()
    case.units["fixture_comment"] = "new raw IR, equivalent resolved names"
    case.stage_sources()
    case.build_producer()
    case.copy_study()
    for operation in (case.lookup, case.publish):
        with pytest.raises(ValueError, match="custody.json"):
            operation()
    assert list(first.directory.parent.iterdir()) == [first.directory]


def test_journal_and_blob_locked_until_publication_finishes(case, monkeypatch):
    write = store._write_files
    sources = (
        case.journal,
        case.base,
        case.study / "spec_manifest.json",
        case.m1 / evidence._UNIT_VIEW,
    )

    def inspect(directory, files):
        for source in sources:
            with pytest.raises(PermissionError):
                with source.open("r+b"):
                    pytest.fail("verified source was writable during publication")
        write(directory, files)

    monkeypatch.setattr(store, "_write_files", inspect)
    assert case.publish() == case.lookup()


def test_failed_gate_cannot_be_published_with_a_nominal_standin_profile(case):
    case.record["outcome"]["status"] = "failed"
    case.record["gate"]["status"] = "failed"
    gate = get(case.d1 / "gate_record.json")
    gate["status"] = "failed"
    put(case.d1 / "gate_record.json", gate)
    put(case.d1 / "d1_record.json", case.record)
    measured = get(case.batch / "measurement.json")
    for name in ("d1_record.json", "gate_record.json"):
        measured["d1_outputs"][name] = fingerprint(case.d1 / name)
    put(case.batch / "measurement.json", measured)
    with pytest.raises(ValueError, match="D1 output, gate"):
        case.publish()
    assert not (case.study / "base").exists()


def test_different_reconstructed_plan_and_independent_reopen_refuse(case):
    wrong = copy.deepcopy(case.plan_inputs)
    wrong["d0_run_id"] = D1
    case.plan_inputs = wrong
    with pytest.raises(ValueError, match="reconstructed inputs"):
        case.publish()
    case.plan_inputs = copy.deepcopy(case.record["inputs"])
    put(case.m1 / "run6/persistence/reopen_check.hsc", b"unrelated case")
    with pytest.raises(ValueError, match="independent_reopen"):
        case.publish()
    assert not (case.study / "base").exists()


def test_preexisting_empty_directory_is_never_replaced(case):
    with evidence._qualified(case.study) as bundle:
        target = case.study / "base" / bundle.digest
    target.mkdir(parents=True)
    before = target.stat().st_ino
    with pytest.raises(ValueError, match="incomplete or conflicting"):
        case.publish()
    assert target.stat().st_ino == before and list(target.iterdir()) == []


def test_wrong_c0_root_cannot_bind(case):
    folder = RunFolder(case.study.parent.parent, case.study.name)
    with pytest.raises(ValueError, match="own C0"):
        evidence.bind_run6_invocation(folder)
    assert case.audits == 0


@pytest.mark.parametrize("level", ["invocation", "m2"])
@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("d1_run_id", D0),
        ("base_sha256", "0" * 64),
        ("d1_run_id", None),
        ("base_sha256", None),
        ("base_key", None),
        ("base_case_id", None),
        ("manifest_sha256", None),
    ],
)
def test_declared_c0_identity_must_match_the_verified_run6_binding(
    case, level, key, value
):
    case.publish()
    fields = {key: value}
    folder = case.invocation(**(fields if level == "invocation" else {"m2": fields}))
    before = fingerprint(folder.manifest_path)
    with pytest.raises(m2_invocation.MissingSource, match=key):
        evidence.bind_run6_invocation(folder)
    assert fingerprint(folder.manifest_path) == before


@pytest.mark.parametrize(
    "receipt", [None, False, True, 0, 0.0, 7, "", "wrong", [], [1], {}]
)
def test_existing_m2_entry_must_be_a_nonempty_object(case, receipt):
    case.publish()
    folder = case.invocation(m2=receipt)
    before = fingerprint(folder.manifest_path)
    with pytest.raises(m2_invocation.MissingSource, match="M2"):
        evidence.bind_run6_invocation(folder)
    assert fingerprint(folder.manifest_path) == before


def test_matching_partial_m2_identity_and_unrelated_accounting_are_preserved(case):
    stored = case.publish()
    receipt = {"purpose": "search", "d1_run_id": D1, "paid_this_invocation": 0}
    folder = case.invocation(base_sha256=stored.binding.base_sha256, m2=receipt)
    assert evidence.bind_run6_invocation(folder) == stored
    bound = fingerprint(folder.manifest_path)
    entry = get(folder.manifest_path)["invocations"][0]
    assert entry["m2"] == receipt
    assert entry["base_sha256"] == stored.binding.base_sha256
    assert entry["base_key"] == stored.base_key
    assert evidence.bind_run6_invocation(folder) == stored
    assert fingerprint(folder.manifest_path) == bound


def test_all_stored_bytes_stay_held_through_the_c0_commit(case, monkeypatch):
    stored = case.publish()
    leaves = tuple(
        stored.directory / name
        for name in (
            "base.hsc",
            "gate_record.json",
            "spec_manifest.json",
            "spec_edits.jsonl",
            "custody.json",
        )
    )
    folder = case.invocation()
    replacement = put(case.study / "replacement", b"stand-in replacement")
    write = evidence.write_json_atomic
    commits = []

    def checked_write(path, manifest):
        assert path == folder.manifest_path
        for leaf in leaves:
            with pytest.raises(PermissionError):
                with leaf.open("r+b"):
                    pytest.fail(f"{leaf.name} could be written before the C0 commit")
        write(path, manifest)
        for leaf in leaves:
            with pytest.raises(PermissionError):
                os.replace(replacement, leaf)
        commits.append(get(path)["invocations"][0]["base_key"])

    monkeypatch.setattr(evidence, "write_json_atomic", checked_write)
    assert evidence.bind_run6_invocation(folder) == stored
    assert commits == [stored.base_key]
    for leaf in leaves:
        with leaf.open("r+b"):
            pass


@pytest.mark.parametrize("change", ["resave", "replace", "reformat"])
def test_consuming_manifest_is_write_once_at_every_store_entry_point(case, change):
    path = case.study / "spec_manifest.json"
    first = path.stat()
    # Give the first generation a distinct timestamp, without a wall-clock sleep.
    os.utime(path, ns=(first.st_atime_ns, first.st_mtime_ns - 2_000_000_000))
    stored = case.publish()
    folder = case.invocation()
    receipt = fingerprint(folder.manifest_path)
    baseline = fingerprint(path)
    raw = path.read_bytes()
    if change == "replace":
        replacement = put(path.with_suffix(".tmp"), raw)
        os.utime(replacement, ns=(first.st_atime_ns, baseline["mtime_ns"]))
        os.replace(replacement, path)
    else:
        put(path, raw if change == "resave" else raw + b"\n")
    changed = fingerprint(path)
    if change == "replace":
        assert changed["file_id"] != baseline["file_id"]
        assert changed["mtime_ns"] == baseline["mtime_ns"]
    elif change == "resave":
        assert changed["file_id"] == baseline["file_id"]
        assert changed["mtime_ns"] != baseline["mtime_ns"]
    else:
        assert changed["sha256"] != baseline["sha256"]
    if change != "reformat":
        assert changed["sha256"] == baseline["sha256"]
    for operation in (
        case.lookup,
        case.publish,
        lambda: evidence.bind_run6_invocation(folder),
    ):
        with pytest.raises(m2_invocation.MissingSource, match="custody.json"):
            operation()
    assert fingerprint(folder.manifest_path) == receipt
    assert (stored.directory / "spec_manifest.json").read_bytes() == raw


def test_editing_a_separate_staged_manifest_does_not_stop_reuse(case):
    stored = case.publish()
    folder = case.invocation()
    original = fingerprint(case.study / "spec_manifest.json")
    staged = put(case.study / "staged" / "spec_manifest.json", case.manifest)
    os.replace(put(staged.with_suffix(".tmp"), b"changed candidate"), staged)
    assert evidence.bind_run6_invocation(folder) == case.lookup() == stored
    assert fingerprint(case.study / "spec_manifest.json") == original


STUDY_HOLD = "base_manifest_hold.json"


@pytest.mark.parametrize("first_check", ["lookup", "publish", "bind"])
@pytest.mark.parametrize("change", ["replace", "reformat", "invalid", "missing"])
def test_durable_hold_remembers_first_observation_after_exact_restoration(
    case, first_check, change
):
    entry = case.publish()
    c0 = case.invocation()
    c0_before = fingerprint(c0.manifest_path)
    original_entry = {p.name: fingerprint(p) for p in entry.directory.iterdir()}
    path = case.study / "spec_manifest.json"
    original = fingerprint(path)
    saved = path.with_name("original-being-preserved.json")
    path.rename(saved)
    if change == "replace":
        put(path, saved.read_bytes())
        os.utime(path, ns=(saved.stat().st_atime_ns, original["mtime_ns"]))
    elif change == "reformat":
        put(path, saved.read_bytes() + b"\n")
    elif change == "invalid":
        put(path, b"invalid JSON")
    observed = fingerprint(path) if change != "missing" else {"state": "missing"}
    actions = {
        "lookup": case.lookup,
        "publish": case.publish,
        "bind": lambda: evidence.bind_run6_invocation(c0),
    }
    with pytest.raises(m2_invocation.MissingSource, match="hold"):
        actions[first_check]()
    hold = case.study / STUDY_HOLD
    first = fingerprint(hold)
    record = get(hold)
    assert record["study"] == case.study.name and record["base_key"] == entry.base_key
    assert record["expected"] == {"path": str(path), **original}
    assert record["observed"] == {"path": str(path), **observed}
    os.replace(saved, path)
    assert fingerprint(path) == original
    audit_count = case.audits
    for action in actions.values():
        with pytest.raises(m2_invocation.MissingSource, match="hold"):
            action()
    assert case.audits == audit_count and fingerprint(hold) == first
    assert fingerprint(c0.manifest_path) == c0_before
    assert {p.name: fingerprint(p) for p in entry.directory.iterdir()} == original_entry


@pytest.mark.parametrize("contents", [b"", b"{", b"{}", None])
def test_durable_hold_presence_blocks_without_parsing_or_rewriting(case, contents):
    hold = case.study / STUDY_HOLD
    if contents is None:
        hold.mkdir()
    else:
        put(hold, contents)
    c0 = case.invocation()
    original = fingerprint(c0.manifest_path)
    for action in (
        case.lookup,
        case.publish,
        lambda: evidence.bind_run6_invocation(c0),
    ):
        with pytest.raises(m2_invocation.MissingSource, match="hold"):
            action()
    assert not (case.study / "base").exists() and case.audits == 0
    assert fingerprint(c0.manifest_path) == original
    if contents is not None:
        assert hold.read_bytes() == contents


def test_durable_hold_concurrent_observers_retain_one_record(case):
    entry = case.publish()
    path = case.study / "spec_manifest.json"
    put(path, path.read_bytes() + b"\n")
    changed = fingerprint(path)
    barrier = Barrier(3)

    def observe():
        barrier.wait(timeout=10)
        with pytest.raises(m2_invocation.MissingSource, match="hold"):
            case.lookup()
        return fingerprint(case.study / STUDY_HOLD)

    with ThreadPoolExecutor(max_workers=3) as pool:
        results = [pool.submit(observe) for _ in range(3)]
        assert len({job.result(timeout=30)["file_id"] for job in results}) == 1
    record = get(case.study / STUDY_HOLD)
    assert record["base_key"] == entry.base_key
    assert record["observed"] == {"path": str(path), **changed}


def test_durable_hold_is_specific_to_consuming_manifest(case):
    stored = case.publish()
    original = case.base.read_bytes()
    put(case.base, original + b"changed")
    with pytest.raises(ValueError):
        case.lookup()
    assert not (case.study / STUDY_HOLD).exists()
    assert (stored.directory / "base.hsc").read_bytes() == original


def test_durable_hold_before_first_publication_does_not_latch_invalid_input(case):
    path = case.study / "spec_manifest.json"
    data = path.read_bytes()
    put(path, b"bad JSON")
    with pytest.raises(ValueError):
        case.publish()
    assert not (case.study / STUDY_HOLD).exists()
    put(path, data)
    assert case.publish() == case.lookup()


def test_durable_hold_write_failure_refuses_and_preserves_partial(case, monkeypatch):
    entry = case.publish()
    path = case.study / "spec_manifest.json"
    saved = path.with_suffix(".saved")
    path.rename(saved)
    put(path, b"new manifest")
    hold = case.study / STUDY_HOLD

    def disk_error(_fd):
        raise OSError("simulated flush error")

    with monkeypatch.context() as patch:
        patch.setattr(os, "fsync", disk_error)
        with pytest.raises(m2_invocation.MissingSource, match="hold"):
            case.lookup()
    assert hold.is_file()
    initial = fingerprint(hold)
    os.replace(saved, path)
    with pytest.raises(m2_invocation.MissingSource, match="hold"):
        case.lookup()
    assert fingerprint(hold) == initial and entry.directory.is_dir()


def test_durable_hold_exclusive_create_refusal_leaves_c0_unchanged(case, monkeypatch):
    case.publish()
    folder = case.invocation()
    receipt = fingerprint(folder.manifest_path)
    path = case.study / "spec_manifest.json"
    put(path, b"incomplete new generation")
    hold = case.study / STUDY_HOLD
    real_open = Path.open

    def cannot_create(subject, mode, *args, **kwargs):
        if subject == hold and mode == "xb":
            raise PermissionError("read-only study directory")
        return real_open(subject, mode, *args, **kwargs)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "open", cannot_create)
        with pytest.raises(
            m2_invocation.MissingSource, match="could not persist"
        ) as err:
            evidence.bind_run6_invocation(folder)
        assert fingerprint(path)["sha256"] in str(err.value)
        assert not hold.exists() and fingerprint(folder.manifest_path) == receipt
    with pytest.raises(m2_invocation.MissingSource, match="hold"):
        case.lookup()
    assert get(hold)["observed"]["sha256"] == fingerprint(path)["sha256"]


@pytest.mark.parametrize("changed", [False, True])
def test_durable_hold_unreadable_file_needs_positive_change_evidence(
    case, monkeypatch, changed
):
    stored = case.publish()
    path = case.study / "spec_manifest.json"
    if changed:
        os.replace(put(path.with_suffix(".new"), b"changed"), path)
    real_reader = evidence.stable_reader

    @contextmanager
    def unavailable(subject):
        if subject == path:
            raise PermissionError("source is temporarily unreadable")
        with real_reader(subject) as stream:
            yield stream

    with monkeypatch.context() as patch:
        patch.setattr(evidence, "stable_reader", unavailable)
        if changed:
            with pytest.raises(m2_invocation.MissingSource, match="hold"):
                case.lookup()
        else:
            with pytest.raises(PermissionError, match="temporarily unreadable"):
                case.lookup()
    hold = case.study / STUDY_HOLD
    if changed:
        observed = get(hold)["observed"]
        assert observed["state"] == "unreadable"
        assert observed["file_id"] == path.stat().st_ino and "sha256" not in observed
    else:
        assert not hold.exists() and case.lookup() == stored


def test_durable_hold_for_different_study_never_uses_another_manifest(case):
    stored = case.publish()
    custody = stored.directory / "custody.json"
    record = get(custody)
    record["custody"]["sources"]["study/answered_manifest"]["path"] = str(
        case.study / "staged" / "spec_manifest.json"
    )
    put(custody, record)
    with pytest.raises(m2_invocation.MissingSource, match="conflicting"):
        case.lookup()
    assert not (case.study / STUDY_HOLD).exists()


def test_durable_hold_uses_same_fingerprint_for_a_relative_c0_root(case, monkeypatch):
    stored = case.publish()
    active = case.invocation()
    monkeypatch.chdir(case.runs.parent)
    relative = RunFolder(Path("runs"), case.study.name)
    relative.run_id = active.run_id
    assert evidence.bind_run6_invocation(relative).base_key == stored.base_key
    assert not (case.study / STUDY_HOLD).exists()


@pytest.mark.parametrize("first_check", ["lookup", "publish", "bind"])
@pytest.mark.parametrize("missing", ["file", "parent"])
def test_first_manifest_open_keeps_native_absence_after_restoration(
    case, monkeypatch, first_check, missing
):
    stored = case.publish()
    folder = case.invocation()
    c0 = fingerprint(folder.manifest_path)
    entries = {p.name: fingerprint(p) for p in stored.directory.iterdir()}
    path = case.study / "spec_manifest.json"
    original = fingerprint(path)
    real_reader = evidence.stable_reader
    errors = []

    @contextmanager
    def restored_before_fallback(subject):
        if subject == path:
            target = path if missing == "file" else case.study
            saved = target.rename(target.with_suffix(".preserved"))
            try:
                with real_reader(path):
                    pytest.fail("the original Windows open succeeded while missing")
            except FileNotFoundError as exc:
                errors.append(exc.winerror)
                raise
            finally:
                saved.rename(target)
        else:
            with real_reader(subject) as stream:
                yield stream

    operations = {
        "lookup": case.lookup,
        "publish": case.publish,
        "bind": lambda: evidence.bind_run6_invocation(folder),
    }
    with monkeypatch.context() as patch:
        patch.setattr(evidence, "stable_reader", restored_before_fallback)
        with pytest.raises(m2_invocation.MissingSource, match="study hold"):
            operations[first_check]()
    code = 2 if missing == "file" else 3
    assert errors == [code] and fingerprint(path) == original
    hold = case.study / STUDY_HOLD
    record = get(hold)
    assert record["observed"] == {"path": str(path), "state": "missing"}
    assert record["read_error"]["winerror"] == code
    hold_identity = fingerprint(hold)
    for operation in operations.values():
        with pytest.raises(m2_invocation.MissingSource, match="study hold"):
            operation()
    assert (
        fingerprint(hold) == hold_identity and fingerprint(folder.manifest_path) == c0
    )
    assert entries == {p.name: fingerprint(p) for p in stored.directory.iterdir()}


def test_first_manifest_open_transient_windows_sharing_failure_does_not_hold(
    case, monkeypatch
):
    import _winapi

    stored = case.publish()
    path = case.study / "spec_manifest.json"
    original = fingerprint(path)
    real_reader = evidence.stable_reader

    @contextmanager
    def sharing_restored_before_fallback(subject):
        if subject == path:
            handle = _winapi.CreateFile(
                str(path), _winapi.GENERIC_READ, 0, 0, _winapi.OPEN_EXISTING, 0, 0
            )
            try:
                with real_reader(path):
                    pytest.fail("exclusive test reader still permitted sharing")
            finally:
                _winapi.CloseHandle(handle)
        else:
            with real_reader(subject) as stream:
                yield stream

    with monkeypatch.context() as patch:
        patch.setattr(evidence, "stable_reader", sharing_restored_before_fallback)
        with pytest.raises(OSError) as err:
            case.lookup()
        assert err.value.winerror == 32
    assert not (case.study / STUDY_HOLD).exists() and fingerprint(path) == original
    assert case.lookup() == stored


@pytest.mark.parametrize("condition", ["aliased file", "changed identity"])
def test_first_manifest_open_retains_identity_or_alias_evidence(
    case, monkeypatch, condition
):
    case.publish()
    path = case.study / "spec_manifest.json"
    original = fingerprint(path)
    real_reader = evidence.stable_reader

    @contextmanager
    def transient_unsafe(subject):
        if subject == path:
            raise m2_invocation.MissingSource(f"{condition}: {path}")
        with real_reader(subject) as stream:
            yield stream

    with monkeypatch.context() as patch:
        patch.setattr(evidence, "stable_reader", transient_unsafe)
        with pytest.raises(m2_invocation.MissingSource, match="study hold"):
            case.lookup()
    assert fingerprint(path) == original
    state = get(case.study / STUDY_HOLD)["observed"]["state"]
    assert state == ("unsafe" if condition == "aliased file" else "identity_changed")


@pytest.mark.parametrize("cause", ["unrelated missing file", "unavailable input"])
def test_first_manifest_open_unrelated_error_does_not_attribute_a_change(
    case, monkeypatch, cause
):
    stored = case.publish()
    path = case.study / "spec_manifest.json"
    real_reader = evidence.stable_reader
    error = (
        FileNotFoundError(2, "missing unrelated input", str(case.study / "other.json"))
        if cause == "unrelated missing file"
        else m2_invocation.MissingSource("stand-in I/O is unavailable")
    )

    @contextmanager
    def unavailable(subject):
        if subject == path:
            raise error
        with real_reader(subject) as stream:
            yield stream

    with monkeypatch.context() as patch:
        patch.setattr(evidence, "stable_reader", unavailable)
        with pytest.raises(type(error)) as exc:
            case.lookup()
        assert exc.value is error
    assert not (case.study / STUDY_HOLD).exists() and case.lookup() == stored


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("purpose", "small-search"),
        ("purpose", []),
        ("paid_this_invocation", []),
        ("paid_this_invocation", True),
        ("paid_before", -1),
        ("paid_after", 1.0),
        ("starts_this_attempt", False),
        ("first_eval_id", 0),
        ("evidence", "unverified"),
        ("disposition", "approximately done"),
        ("failed_during", []),
        ("search_id", False),
        ("variables_sha256", "0" * 63),
        ("settings_sha256", None),
        ("entered", 1),
        ("served", "yes"),
        ("events", [{}, []]),
        ("incomplete_subproblems", False),
        ("first_producer", ""),
        ("regression", []),
        ("gate", None),
        ("metrics", "unknown"),
        ("reference_point", False),
        ("stop_rule", "unrecognised stop"),
        ("prior_first", []),
        ("observed_terminal", {}),
        ("predecessor_terminal", []),
        ("unrecognized", "no M2 account"),
        ("prior_first", {}),
        ("gate", {"status": "nearly OK"}),
        ("regression", {"complete": 1}),
        ("reference_point", {"values": []}),
        ("metrics", {"purity": False}),
    ],
)
def test_declared_m2_account_fields_follow_their_producer_contract(case, key, value):
    case.publish()
    folder = case.invocation(m2={key: value})
    original = fingerprint(folder.manifest_path)
    with pytest.raises(ValueError):
        evidence.bind_run6_invocation(folder)
    assert fingerprint(folder.manifest_path) == original


@pytest.mark.parametrize(
    ("receipt", "c0"),
    [
        ({"purpose": "search", "paid_this_invocation": 0}, {"purpose": "first-e1"}),
        ({"paid_this_invocation": 0}, {"purpose": "small-search"}),
        ({"paid_this_invocation": 0}, {"evidence": "unknown"}),
        ({"paid_this_invocation": 0}, {"settings_sha256": []}),
        ({"settings_sha256": "a" * 64}, {}),
        ({"search_id": "a" * 64}, {"search_id": "b" * 64}),
        ({"paid_after": 1, "paid_this_invocation": 2}, {}),
        ({"paid_before": 2, "paid_after": 1}, {}),
    ],
)
def test_inconsistent_partial_m2_claims_preserve_the_c0_record(case, receipt, c0):
    case.publish()
    folder = case.invocation(m2=receipt, **c0)
    original = fingerprint(folder.manifest_path)
    with pytest.raises(ValueError):
        evidence.bind_run6_invocation(folder)
    assert fingerprint(folder.manifest_path) == original


@pytest.mark.parametrize(
    "receipt",
    [
        {"purpose": "first-e1", "paid_this_invocation": 0, "prior_first": None},
        {"purpose": "search", "evidence": "stand-in", "entered": False},
        {"disposition": "incomplete", "stop_rule": None, "reference_point": None},
        {"paid_before": 1, "paid_after": 1, "events": [], "incomplete_subproblems": []},
        {"first_producer": "earlier-owner", "metrics": None, "served": True},
        {
            "metrics": {"purity": 0.99},
            "gate": {"status": "ok"},
            "regression": {"complete": False},
        },
        {"purpose": "search", "legacy_extension": "retained"},
        {
            "prior_first": {
                "run_id": "check",
                "producer": "first",
                "search_id": "a" * 64,
                "eval_id": 1,
                "row_sha256": "b" * 64,
            }
        },
        {
            "reference_point": {
                "values": {"cost": 10.0},
                "rule": "converged",
                "n_rows": 1,
            }
        },
    ],
)
def test_valid_partial_legacy_receipts_bind_without_rewriting_the_receipt(
    case, receipt
):
    stored = case.publish()
    folder = case.invocation(m2=receipt)
    assert evidence.bind_run6_invocation(folder) == stored
    assert get(folder.manifest_path)["invocations"][0]["m2"] == receipt


@pytest.mark.parametrize(
    "location", ["entry", "receipt", "m2", "unrelated", "identical"]
)
def test_duplicate_c0_members_at_the_transaction_boundary_refuse_without_rewrite(
    case, monkeypatch, location
):
    case.publish()
    fields = {"d1_run_id": D1} if location == "entry" else {"m2": {"d1_run_id": D1}}
    folder = case.invocation(**fields)
    raw = folder.manifest_path.read_bytes()
    if location == "m2":
        key, first = b'"m2":', b'"m2":false,'
    elif location == "unrelated":
        key, first = b'"inputs":', b'"inputs":{"lost":"first value"},'
    else:
        key = b'"d1_run_id":'
        first = key + json.dumps(D1 if location == "identical" else D0).encode() + b","
    assert raw.count(key) == 1
    duplicate = raw.replace(key, first + key)
    transaction = m2_invocation.OwnedFolder.manifest_transaction

    @contextmanager
    def insert_before_read(active):
        with transaction(active):
            put(active.manifest_path, duplicate)
            yield

    monkeypatch.setattr(
        m2_invocation.OwnedFolder, "manifest_transaction", insert_before_read
    )
    with pytest.raises(ValueError, match="twice|duplicate"):
        evidence.bind_run6_invocation(folder)
    assert folder.manifest_path.read_bytes() == duplicate


@pytest.mark.parametrize(
    "receipt",
    [
        {"gate": {"status": "ok", "failure_label": "timeout"}},
        {"gate": {"status": "failed", "failure_label": "invented"}},
        {"gate": {"status": "failed", "failure_label": "timeout", "slacks": {"t": 0}}},
        {"gate": {"status": "ok", "hidden": {"solver_idle": "true"}}},
        {"gate": {"status": "ok", "hidden": {"sentinels": 1, "unknown": []}}},
        {"gate": {"status": "ok", "slacks": {"t": 1}, "scaled_slacks": {"t": None}}},
        {"regression": {"complete": True, "rows": "duty_kW:C1"}},
        {"regression": {"complete": True, "missing": 7}},
        {"regression": {"complete": True, "rows": {"duty_kW:C1": {"unit": []}}}},
        {"regression": {"complete": True, "rows": {"duty_kW:C1": {"unit": "kPa"}}}},
        {
            "regression": {
                "complete": False,
                "rows": {"stream:S1:flow:X": {"within": 1}},
            }
        },
        {"regression": {"complete": False, "solver_settings": {"e1_search": 3}}},
        {
            "regression": {
                "complete": False,
                "utility_costs": {"C1": {"scaled_kW": "zero"}},
            }
        },
        {"metrics": {"capex_kg": 2}},
        {"paid_before": 1, "paid_after": 2, "paid_this_invocation": 0},
        {
            "purpose": "search",
            "events": [{"backbone_run": 1, "reason": "call_limit", "solver_status": 3}],
        },
        {"events": [{"backbone_run": 1, "reason": "solve_budget", "new_rows": -1}]},
        {
            "observed_terminal": {
                "source_run_ids": ["earlier"],
                "generation_sha256": "a" * 64,
                "stop_rule": "invented",
            }
        },
        {"incomplete_subproblems": [{"reason": [], "new_rows": -1}]},
        {"incomplete_subproblems": [{"reason": "solve_budget", "new_rows": -1}]},
        {"incomplete_subproblems": [{"reason": "solve_budget", "solver_status": True}]},
        {
            "events": [{"backbone_run": 1, "reason": "solve_budget", "new_rows": 0}],
            "incomplete_subproblems": [{"reason": "solve_budget", "new_rows": 1}],
        },
    ],
)
def test_invalid_nested_m2_evidence_preserves_original_bytes(case, receipt):
    case.publish()
    folder = case.invocation(m2=receipt)
    original = folder.manifest_path.read_bytes()
    original_identity = fingerprint(folder.manifest_path)
    with pytest.raises(ValueError):
        evidence.bind_run6_invocation(folder)
    assert folder.manifest_path.read_bytes() == original
    assert fingerprint(folder.manifest_path) == original_identity


@pytest.fixture
def unfinished_search_receipt():
    from sketch2sim.optim.engine import backbone

    run = backbone.BackboneRun("cap", {"cost": -1}, 3, (0.5, 0.1), (0.5, 0.1))
    run.reason = "unsupported_nonpositive_cap"
    result = SimpleNamespace(
        backbone=backbone.BackboneResult(runs=[run]), stop_rule=None
    )
    partial, closed = evidence.m2_driver._search_control(result, {}, 0, None)
    assert not closed
    return {
        "purpose": "search",
        "disposition": "incomplete",
        "events": [
            run.report(1),
            {
                "backbone": "incomplete",
                "blocking_runs": [
                    {
                        "subproblem": 1,
                        "name": run.name,
                        "reason": run.reason,
                        "unsupported_caps": run.unsupported_caps,
                        "awaiting_review": "Haochen",
                    }
                ],
            },
        ],
        "incomplete_subproblems": partial,
    }


def test_backbone_producer_reports_an_authentic_unfinished_run(
    case, unfinished_search_receipt
):
    stored = case.publish()
    folder = case.invocation(m2=unfinished_search_receipt)
    assert evidence.bind_run6_invocation(folder) == stored
    assert (
        get(folder.manifest_path)["invocations"][0]["m2"] == unfinished_search_receipt
    )


@pytest.mark.parametrize(
    "changes,remove",
    [
        ({"reason": "solver_finished"}, ()),
        ({"reason": "invented-reason"}, ()),
        (
            {"reason": "no_eligible_converged_start"},
            ("unsupported_caps", "awaiting_review"),
        ),
        ({"subproblem": 2}, ()),
        ({"name": "different run"}, ()),
        ({}, ("reason",)),
        ({}, ("subproblem",)),
        ({}, ("name",)),
        ({"unsupported_caps": {"cost": -2}}, ()),
        ({"unsupported_caps": {"cost": 1}}, ()),
        ({"unsupported_caps": {}}, ()),
        ({}, ("unsupported_caps",)),
        ({}, ("awaiting_review",)),
    ],
)
def test_changed_blocking_run_preserves_c0(
    case, unfinished_search_receipt, changes, remove
):
    block = unfinished_search_receipt["events"][-1]["blocking_runs"][0]
    block.update(changes)
    for key in remove:
        del block[key]
    assert_existing_c0_refuses(case, unfinished_search_receipt)


def assert_existing_c0_refuses(case, receipt):
    case.publish()
    folder = case.invocation(m2=receipt)
    raw = folder.manifest_path.read_bytes()
    identity = fingerprint(folder.manifest_path)
    with pytest.raises(ValueError):
        evidence.bind_run6_invocation(folder)
    assert folder.manifest_path.read_bytes() == raw
    assert fingerprint(folder.manifest_path) == identity


def block_row(reason="no_eligible_converged_start", name="second", index=2):
    return {"subproblem": index, "name": name, "reason": reason}


def blocking_event(*runs):
    return {"backbone": "incomplete", "blocking_runs": list(runs)}


@pytest.mark.parametrize(
    "receipt",
    [
        {"events": [blocking_event()]},
        {"events": [blocking_event({})]},
        {"events": [blocking_event(block_row("solve_budget"))]},
        {"events": [blocking_event(block_row(index=6))]},
        {"events": [blocking_event(block_row(), block_row())]},
        {"events": [blocking_event(block_row(), block_row(name="first", index=1))]},
        {"events": [blocking_event(block_row()), blocking_event(block_row())]},
        {"events": [{"blocking_runs": [block_row()]}]},
        {
            "events": [
                blocking_event(block_row()),
                {"backbone_run": 2, "reason": "no_eligible_converged_start"},
            ]
        },
        {
            "events": [blocking_event(block_row())],
            "incomplete_subproblems": [
                {"name": "else", "reason": "no_eligible_converged_start"}
            ],
        },
        {
            "events": [blocking_event(block_row())],
            "incomplete_subproblems": [
                {"name": "second", "reason": "solver_unsuccessful"}
            ],
        },
        {
            "events": [
                {"backbone_run": 2, "name": "second", "reason": "solver_finished"},
                blocking_event(block_row()),
            ]
        },
        {
            "events": [
                {"backbone_run": 2, "name": "second", "reason": "solver_unsuccessful"},
                blocking_event(block_row()),
            ]
        },
        {"events": [blocking_event(block_row())], "stop_rule": "solve_budget"},
        {"events": [blocking_event(block_row())], "entered": False},
        {
            "events": [
                blocking_event(
                    {
                        **block_row(),
                        "awaiting_review": "Haochen",
                        "unsupported_caps": {"cost": -1},
                    },
                )
            ]
        },
    ],
)
def test_inconsistent_blocking_journal_preserves_c0(case, receipt):
    assert_existing_c0_refuses(case, receipt)


@pytest.mark.parametrize("field", ["caps", "unsupported_caps"])
def test_blocking_run_must_use_the_same_caps_as_the_native_report(
    case, unfinished_search_receipt, field
):
    unfinished_search_receipt["events"][0][field] = {"cost": -2}
    assert_existing_c0_refuses(case, unfinished_search_receipt)


@pytest.mark.parametrize(
    "receipt",
    [
        {"incomplete_subproblems": [{"reason": "no_eligible_converged_start"}]},
        {"events": [{"backbone": "incomplete"}]},
        {"events": [blocking_event(block_row())]},
        {
            "events": [
                {"backbone_run": 2, "reason": "solver_unsuccessful"},
                blocking_event(block_row("solver_unsuccessful")),
            ]
        },
        {
            "events": [blocking_event(block_row())],
            "incomplete_subproblems": [{"reason": "no_eligible_converged_start"}],
        },
        {
            "events": [
                {"backbone_run": 2, "reason": "solve_budget", "solver_status": None}
            ],
            "incomplete_subproblems": [
                {"reason": "solve_budget", "solver_status": None}
            ],
            "stop_rule": "solve_budget",
        },
        {
            "events": [
                {"backbone_run": 1, "reason": "solver_finished", "solver_status": 0},
                {
                    "backbone_run": 2,
                    "reason": "solver_unsuccessful",
                    "solver_status": 3,
                },
                {
                    "backbone_run": 3,
                    "reason": "numerical_identity_unresolved",
                    "name": "third",
                },
                blocking_event(
                    block_row("solver_unsuccessful"),
                    block_row("numerical_identity_unresolved", "third", 3),
                ),
            ],
            "incomplete_subproblems": [
                {"reason": "solver_unsuccessful", "name": "second", "solver_status": 3},
                {"reason": "numerical_identity_unresolved"},
            ],
        },
    ],
)
def test_consistent_partial_blocking_receipt_binds(case, receipt):
    stored = case.publish()
    folder = case.invocation(m2=receipt)
    assert evidence.bind_run6_invocation(folder) == stored
    assert get(folder.manifest_path)["invocations"][0]["m2"] == receipt


def test_gate_and_regression_emitted_by_their_producers_bind(case):
    from sketch2sim.optim import gate, m2_regression, metrics_engine

    hidden = gate._empty_hidden(SimpleNamespace(columns=[], recycles=[]))
    hidden.update(solver_idle=True, sentinels=0, unknown=[], product_flow_kgmole_h=1.0)
    gate_result = gate.gate_record(
        gate.Stage1("ok", None, hidden), gate.Slacks({"limit": -1.0}, {"limit": -0.5})
    )
    plan = SimpleNamespace(
        recycles=[],
        d0=SimpleNamespace(streams={"S1": "Feed"}),
        gate_inputs=SimpleNamespace(product=SimpleNamespace(stream="Product")),
    )
    base = SimpleNamespace(
        match={
            "snapshot": {"streams": {"Feed": {"F_kgmole_h": 3.0}}},
            "readings": [
                {
                    "reading": "duty_kW:Duty",
                    "d1": 10.0,
                    "oracle": 10.0,
                    "tolerance": 1.0,
                }
            ],
        }
    )
    energy = SimpleNamespace(energy_streams=[], feeds=[], credited_streams=[])
    row = {
        "gate": gate_result,
        "scale_factor": 1.0,
        "raw": {"duties_kW": {"Duty": 10.0}},
        "metrics": None,
    }
    reads = [
        {
            "group": "duties_kW",
            "name": "Duty",
            "key": "Duty",
            "class": "extensive",
            "unit": "kW",
        }
    ]
    regression = m2_regression.comparison(
        row,
        base,
        plan,
        energy,
        reads,
        {},
        {("recycle", "RCY", "MaximumIterationsValue"): 1000},
    )
    assert regression["complete"] is False and regression["missing"]
    assert regression["rows"]["duty_kW:Duty"]["within"] is True
    receipt = {
        "purpose": "first-e1",
        "gate": gate_result,
        "regression": regression,
        "metrics": dict.fromkeys(metrics_engine.METRIC_KEYS),
    }
    stored = case.publish()
    folder = case.invocation(m2=receipt)
    assert evidence.bind_run6_invocation(folder) == stored
    assert get(folder.manifest_path)["invocations"][0]["m2"] == receipt


def test_paid_count_in_a_resumed_invocation_includes_its_prior_rows(case):
    from sketch2sim.optim import search_evidence

    receipt = {
        "purpose": "search",
        "paid_before": 2,
        "paid_after": 3,
        "paid_this_invocation": 2,
    }
    stored = case.publish()
    folder = case.invocation(m2=receipt)
    ordered = [folder.run_id, "another-invocation", folder.run_id]
    assert search_evidence._at_paid_extent(receipt, folder.run_id, ordered)
    assert evidence.bind_run6_invocation(folder) == stored


@pytest.mark.parametrize(
    "receipt",
    [
        {
            "gate": {
                "status": "failed",
                "failure_label": "balance",
                "hidden": {"timeout": True},
            }
        },
        {"gate": {"status": "ok", "hidden": {"recycles": {"RCY": "Ignored"}}}},
        {"purpose": "search", "events": [{"backbone_run": 1, "reason": "imaginary"}]},
        {
            "purpose": "search",
            "incomplete_subproblems": [{"reason": "solver_finished"}],
        },
        {
            "purpose": "search",
            "disposition": "incomplete",
            "observed_terminal": {
                "source_run_ids": ["previous"],
                "generation_sha256": "a" * 64,
                "stop_rule": "solve_budget",
            },
        },
    ],
)
def test_incompatible_declared_m2_dispositions_refuse_before_c0_commit(case, receipt):
    case.publish()
    folder = case.invocation(m2=receipt)
    old = fingerprint(folder.manifest_path)
    with pytest.raises(ValueError):
        evidence.bind_run6_invocation(folder)
    assert fingerprint(folder.manifest_path) == old
