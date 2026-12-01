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
