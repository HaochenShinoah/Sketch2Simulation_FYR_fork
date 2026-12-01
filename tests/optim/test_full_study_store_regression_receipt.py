"""First E1 and full search publish distinct states in their normal C0 transactions."""

from __future__ import annotations

import json
from contextlib import contextmanager
from copy import deepcopy
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from sketch2sim.optim import base_store as store
from sketch2sim.optim import base_store_evidence as reader
from sketch2sim.optim import m2_driver as m2
from sketch2sim.optim import m2_invocation
from sketch2sim.optim.run_folder import RunFolder
from sketch2sim.optim.settings import freeze_settings, load_settings

from . import standin_completed_case as staged
from . import test_capex_evaluator_integration as full
from . import test_m2_driver as synthetic
from .conftest import FIXED_NOW
from .fake_hysys import no_real_hysys  # noqa: F401 -- disable native activation

study_workbook = full.study_workbook


class FixtureInterruption(BaseException):
    """An abrupt stop at the atomic C0 publication boundary."""


def test_historical_science_is_preserved_and_the_one_use_account_stays_ineligible():
    source = (
        Path(__file__).resolve().parents[2] / "runs/cs4_first_e1_run6/run_manifest.json"
    )
    if not source.is_file():
        pytest.skip("archived first-E1 receipt is absent from this checkout")
    [entry] = json.loads(source.read_bytes())["invocations"]
    assert entry["run_id"] == "20261130T211808Z-4b1eff"
    regression = entry["m2"]["regression"]
    assert regression["complete"] and len(regression["rows"]) == 53
    assert not regression["failed"]
    reader._check_m2_receipt({"m2": {"regression": regression}})
    with pytest.raises(ValueError, match="base_case_id"):
        reader._check_m2_receipt(entry)


@pytest.fixture
def cohort(tmp_path, monkeypatch, capsys, study_workbook):
    """Exercise the public M2 entry with the same native-disabled nine-control fixture as X101."""
    from tools.hysys_probes import hysys_cs4_m2_first_e1 as test_port

    rest = full.study_rest()
    monkeypatch.setattr(staged, "filled_rest", lambda: deepcopy(rest))
    save = synthetic.save

    def include_quench(path, payload):
        if path.name == "d1_record.json":
            splits = rest["units"]["TEE_FROM_C-101A/B"]["splits"]
            values = [s["fraction"] for s in splits]
            payload["objects"]["Tee from C-101AB"] = {
                "reads": {},
                "writes": [
                    {
                        "member": "SplitsValue",
                        "value": values,
                        "read_back": values,
                        "products": [
                            rest["streams"][s["to"]]["hysys_name"] for s in splits
                        ],
                        "ok": True,
                    }
                ],
            }
        save(path, payload)

    monkeypatch.setattr(synthetic, "save", include_quench)
    scratch = tmp_path / "logs/codex_work/scratch/case"
    monkeypatch.setattr(m2, "PROJECT", tmp_path)
    loaded = load_settings(study_workbook, now=FIXED_NOW)
    captured = SimpleNamespace(snapshots=[], stop=None, mismatch=False)
    main = test_port.main
    original_lookup = full.standin_lookup

    def provide_read(*args, **kwargs):
        if captured.mismatch:
            kwargs["optional_pressure"] = full.Reading(125.0, "kPa")
        return original_lookup(*args, **kwargs)

    monkeypatch.setattr(full, "standin_lookup", provide_read)

    def launch(argv, *, standin):
        # A permanent-base caller has a SHA-256 key. No physical-store provider is exercised.
        physical = replace(
            standin.physical,
            binding=replace(standin.physical.binding, base_case_id="f" * 64),
        )
        captured.invocation = replace(standin, physical=physical)
        code = main(argv, standin=captured.invocation)
        if captured.mismatch:
            captured.exit_code = code
            raise FixtureInterruption("recorded failed comparison")
        return code

    monkeypatch.setattr(test_port, "main", launch)
    publish = m2_invocation.write_json_atomic

    def observe_publication(path, document):
        if path.name != "run_manifest.json":
            return publish(path, document)
        entry = document["invocations"][-1]
        regression = entry.get("m2", {}).get("regression")
        captured.snapshots.append(deepcopy(entry))
        if regression is not None and captured.stop == "before":
            raise FixtureInterruption("before atomic publication")
        publish(path, document)
        if regression is not None and captured.stop == "after":
            raise FixtureInterruption("after atomic publication")

    monkeypatch.setattr(m2_invocation, "write_json_atomic", observe_publication)
    with synthetic.guarded_m2_imports():
        captured.exercise = lambda: full.exercise_public_first(
            loaded, scratch, monkeypatch, capsys, scoped="full"
        )

        def begin_search():
            folder = RunFolder(scratch / "runs", loaded.run_name)
            folder.begin_invocation(
                inputs={},
                workbook_bytes=loaded.workbook_bytes,
                workbook_sha256=loaded.workbook_sha256,
                loader_version="stand-in",
                run_id="next-search",
            )
            freeze_settings(loaded, folder)
            captured.invocation = replace(captured.invocation, folder=folder)
            return m2.command("search", [], standin=captured.invocation)

        captured.search = begin_search
        yield captured


def check_store_bind(folder, binding, monkeypatch, *, ended):
    # The provider already admitted synthetic evidence. Isolate the unmodified public C0 binder.
    stored = store.StoredBase(folder.path / "standin-base", binding)
    placeholder = object()

    @contextmanager
    def standin_qualified(study):
        assert study == folder.path
        yield placeholder

    def admit(study, bundle, *, publish, held):
        assert study == folder.path and bundle is placeholder and not publish
        return stored

    monkeypatch.setattr(reader, "_qualified", standin_qualified)
    monkeypatch.setattr(reader, "_RUNS", folder.path.parent)
    monkeypatch.setattr(store, "_use", admit)
    if ended:
        before = folder.manifest_path.read_bytes()
        with pytest.raises(
            ValueError, match="already ended|after the C0 invocation ended"
        ):
            reader.bind_run6_invocation(folder)
        assert folder.manifest_path.read_bytes() == before
    else:
        assert reader.bind_run6_invocation(folder) == stored
        once = folder.manifest_path.read_bytes()
        assert reader.bind_run6_invocation(folder) == stored
        assert folder.manifest_path.read_bytes() == once


@pytest.mark.parametrize("cut", ("before", "after"))
def test_first_e1_interruption_at_atomic_publication(cohort, monkeypatch, cut):
    cohort.stop = cut
    with pytest.raises(FixtureInterruption, match="atomic publication"):
        cohort.exercise()
    folder = cohort.invocation.folder
    entry = folder.read_manifest()["invocations"][-1]
    [ledger] = (folder.path / "search").glob("*/evaluations.jsonl")
    row_bytes = ledger.read_bytes()
    row = json.loads(row_bytes)
    assert (
        row["origin"] == "base"
        and row["run_id"] == entry["run_id"]
        and row["n_solves"] == 1
    )
    # Both cases actually reached the terminal write with the complete new shape.
    terminal = cohort.snapshots[-1]
    assert terminal["ended"] and terminal["m2"]["disposition"] == "complete"
    regression = terminal["m2"]["regression"]
    assert (
        len(regression["rows"]) == 58
        and len(regression["additional_observations"]) == 3
    )
    assert all("regression" not in e.get("m2", {}) for e in cohort.snapshots[:-1])
    if cut == "before":
        assert not entry.get("ended") and entry["m2"]["disposition"] == "measuring"
        assert (
            not {"regression", "first_row_sha256", "first_eval_id"} & entry["m2"].keys()
        )
    else:
        assert entry == terminal
    check_store_bind(
        folder, cohort.invocation.physical.binding, monkeypatch, ended=cut == "after"
    )
    if cut == "before":
        # Resume exactly the still-open invocation at the normal public M2 port.
        cohort.stop = None
        paid_solves = len(cohort.invocation.world.solves())
        assert m2.command("first-e1", [], standin=cohort.invocation) == 0
        closed = folder.read_manifest()["invocations"][-1]
        assert closed["ended"] and closed["m2"]["served"]
        assert closed["m2"]["regression"] == regression
        assert len(cohort.invocation.world.solves()) == paid_solves
        check_store_bind(
            folder, cohort.invocation.physical.binding, monkeypatch, ended=True
        )
    assert ledger.read_bytes() == row_bytes


def test_incomplete_first_e1_closes_its_failed_regression_in_the_same_write(
    cohort, monkeypatch
):
    cohort.mismatch = True
    with pytest.raises(FixtureInterruption, match="recorded failed comparison"):
        cohort.exercise()
    folder = cohort.invocation.folder
    entry = folder.read_manifest()["invocations"][-1]
    reg = entry["m2"]["regression"]
    assert (
        cohort.exit_code != 0
        and entry["ended"]
        and entry["m2"]["disposition"] == "incomplete"
    )
    assert not reg["complete"] and "stream:Liquid Feed:P_kPa" in reg["failed"]
    assert [
        (e.get("ended"), e["m2"]["disposition"])
        for e in cohort.snapshots
        if "regression" in e.get("m2", {})
    ] == [(entry["ended"], "incomplete")]
    check_store_bind(
        folder, cohort.invocation.physical.binding, monkeypatch, ended=True
    )


def test_search_reads_the_first_receipt_and_keeps_its_own_account_separate(
    cohort, monkeypatch
):
    cohort.exercise()
    folder = cohort.invocation.folder
    [ledger] = (folder.path / "search").glob("*/evaluations.jsonl")
    before = ledger.read_bytes()
    calls = []

    def short_search(evaluate, rows, **kwargs):
        # Exercise M2's search return and accounting. This fixture spends no new call.
        calls.append([r["eval_id"] for r in rows()])
        return SimpleNamespace(entered=True, stop_rule=None, events=[], backbone=None)

    monkeypatch.setattr(m2, "run_search", short_search)
    assert (
        cohort.search() != 0
    )  # Deliberately shortened E3 with no registered terminal.
    assert calls == [[1]]
    manifest = cohort.invocation.folder.read_manifest()
    first, served, search = manifest["invocations"]
    assert first["m2"]["regression"]["complete"] and served["m2"]["served"]
    assert search["ended"] and search["m2"]["purpose"] == "search"
    observed = search["m2"]["prior_first"]
    assert observed["producer"] == first["run_id"] and observed["eval_id"] == 1
    assert observed["row_sha256"] == first["m2"]["first_row_sha256"]
    attempts = [e for e in cohort.snapshots if e["run_id"] == search["run_id"]]
    assert any(
        not e.get("ended") and e["m2"]["disposition"] == "measuring" for e in attempts
    )
    assert all("regression" not in e["m2"] for e in attempts)
    assert ledger.read_bytes() == before
